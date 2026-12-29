"""Inside Blender (specs/089): blender -b --factory-startup -P sets/probe.py -- request.json. Looks at each set through a few of
the cameras its scenes use, before any scene is drawn: a small picture without figures, and rays that tell where one sees past
everything into the sky. It only measures; what is wrong is said by tools/remotion/setprobe.py.

request.json  {"root", "size", "samples", "grid": [w, h], "probes": [{"id", "key", "set", "variant", "light", "cams": [cam]}]}
  cam         {"pos", "look", "lens", "t", "props": [[name, x, y, z, tip, turn]]}
→ <root>/out/<key>/0.png …, rays.json  [{"sky": ["0100…", one string a row, the top first], "around": [m or null × 24], "up": m or null}]"""
import json
import math
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import entry  # noqa: E402
import stage  # noqa: E402

AROUND = 24


def cast(scene, dg, at, way):
    """How far the first thing the camera can see lies that way; None: nothing, the sky."""
    at, gone = Vector(at), 0.0
    for _ in range(12):
        hit, loc, _, _, ob, _ = scene.ray_cast(dg, at, way)
        if not hit:
            return None
        gone += (loc - at).length
        if ob.visible_camera and not ob.hide_render:
            return gone
        at, gone = loc + way * 1e-3, gone + 1e-3
    return gone


def rays(scene, c, turn, size, grid):
    dg = bpy.context.evaluated_depsgraph_get()
    (W, H), (gw, gh), F = size, grid, c["lens"] / 36 * max(size)
    sky = []
    for j in range(gh):
        row = ""
        for i in range(gw):
            d = turn @ Vector((((i + .5) / gw - .5) * W / F, (.5 - (j + .5) / gh) * H / F, -1))
            row += "1" if cast(scene, dg, c["pos"], d.normalized()) is None else "0"
        sky.append(row)
    way = [Vector((math.cos(a), math.sin(a), 0)) for a in (2 * math.pi * n / AROUND for n in range(AROUND))]
    r = lambda v: None if v is None else round(v, 2)  # noqa: E731
    return {"sky": sky, "around": [r(cast(scene, dg, c["pos"], d)) for d in way], "up": r(cast(scene, dg, c["pos"], Vector((0, 0, 1))))}


def main():
    path = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
    entry.RUN = run = os.path.dirname(path)
    log, fail = entry.log, entry.fail
    log("START")
    with open(path, encoding="utf-8") as f:
        req = json.load(f)
    root = os.path.normpath(os.path.join(run, req["root"]))
    if bpy.context.preferences.addons.get("cycles"):
        kind, dev = entry.gpu(bpy.context.scene)
        log(f"GPU {kind} {dev}")
    for s in req["probes"]:
        script, t0 = os.path.join(run, "scripts", s["set"] + ".py"), time.time()
        name = s["set"] + (f".{s['variant']}" if s.get("variant") else "")
        out = os.path.join(root, "out", s["key"])
        os.makedirs(out, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        try:
            with open(script, encoding="utf-8") as f:
                env = {"__name__": "set", "__file__": script}
                exec(compile(f.read(), script, "exec"), env)
            k, moving, _ = stage.build(env, s, {**stage.LIGHT, **s.get("light", {})})
        except Exception as e:  # noqa: BLE001
            line = next((f" line {fr.lineno}" for fr in reversed(traceback.extract_tb(e.__traceback__)) if fr.filename == script), "")
            fail("script", f"{name}: {type(e).__name__}: {e}{line}")
        log(f"set {name} {len(bpy.data.objects)} objects {time.time() - t0:.1f} s")
        scene, r = bpy.context.scene, bpy.context.scene.render
        stage.eevee(scene, req["samples"])
        r.resolution_x, r.resolution_y, r.resolution_percentage = *req["size"], 100
        r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
        cd = bpy.data.cameras.new("cam")
        cam = bpy.data.objects.new("cam", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
        cd.sensor_width, cd.sensor_fit, cd.clip_start, cd.clip_end = 36, "AUTO", .05, 600
        got = []
        try:
            for n, c in enumerate(s["cams"]):
                turn = (Vector(c["look"]) - Vector(c["pos"])).to_track_quat("-Z", "Y")
                cam.location, cam.rotation_euler, cd.lens = c["pos"], turn.to_euler(), c["lens"]
                there = {p[0]: p[1:] for p in c["props"]}
                for q, o in moving.items():
                    p = there.get(q)
                    o.location = p[:3] if p else stage.FAR
                    o.rotation_euler = (0, p[3], p[4]) if p else (0, 0, 0)
                if "tick" in env:
                    env["tick"](k, c["t"])
                bpy.context.view_layer.update()
                got.append(rays(scene, c, turn, req["size"], req["grid"]))
                r.filepath = os.path.join(out, f"{n}.png")
                bpy.ops.render.render(write_still=True)
                log(f"frame {s['id']} {n + 1}/{len(s['cams'])}")
        except Exception as e:  # noqa: BLE001
            fail("script", f"{name}: {type(e).__name__}: {e}")
        with open(os.path.join(out, "rays.json"), "w", encoding="utf-8") as f:
            json.dump(got, f)
    log("DONE")


if __name__ == "__main__":
    main()
