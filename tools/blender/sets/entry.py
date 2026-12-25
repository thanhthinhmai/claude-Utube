"""Inside Blender (specs/085): blender -b --factory-startup -P sets/entry.py -- request.json. Builds every set of the
request once and draws its views with Cycles on the GPU; no GPU → "ERR gpu_software", nothing drawn. Lines of log.txt:
START, "frame <view> <i>/<n>", DONE or "ERR <code> <message>" (read by local.wait_log). A picture already in the run
folder is kept, so a run cut off goes on. Each view leaves <folder>/view.json: its cameras and the grade."""
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

RUN = ""


def log(line):
    with open(os.path.join(RUN, "log.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")
        f.flush()


def fail(code, msg, rc=1):
    log(f"ERR {code} " + " ".join(str(msg).split()))
    sys.stdout.flush()
    os._exit(rc)


def gpu(scene):
    import bpy
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            p.compute_device_type = kind
        except TypeError:                                  # not in this build of Blender
            continue
        p.get_devices()
        if any(d.type == kind for d in p.devices):
            for d in p.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            return kind, next(d.name for d in p.devices if d.type == kind)
    fail("gpu_software", "Cycles found no GPU; backgrounds are only drawn on the GPU", 3)


def ease(kind, t):
    return t * t * (3 - 2 * t) if kind == "inout" else t


def draw(scene, k, view, size, folder):
    import bpy
    from mathutils import Vector
    W, H = size
    os.makedirs(folder, exist_ok=True)
    cd = bpy.data.cameras.new(view["id"])
    cam = bpy.data.objects.new(view["id"], cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cd.sensor_width, cd.sensor_fit = 36, "AUTO"
    cd.lens = view["lens"] / view["over"]
    cd.clip_end = 1000
    if view.get("focus"):
        cd.dof.use_dof = True
        cd.dof.focus_distance, cd.dof.aperture_fstop = view["focus"], view["fstop"]
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = round(W * view["over"]), round(H * view["over"]), 100
    r.film_transparent = bool(view.get("alpha"))
    r.image_settings.file_format, r.image_settings.color_depth = "PNG", "8"
    r.image_settings.color_mode = "RGBA" if view.get("alpha") else "RGB"
    scene.cycles.samples = view["samples"]
    n, move, cams = view["frames"], view.get("move") or {}, []
    mix = lambda a, b, t: [p + (q - p) * t for p, q in zip(a, b)]  # noqa: E731
    for i in range(n):
        t = ease(move.get("ease", "inout"), i / (n - 1)) if n > 1 else 0
        loc = mix(view["loc"], move.get("loc") or view["loc"], t)
        look = mix(view["look"], move.get("look") or view["look"], t)
        q = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y")
        cam.location, cam.rotation_euler = loc, q.to_euler()
        bpy.context.view_layer.update()
        cams.append({"loc": loc, "R": [list(row) for row in q.to_matrix().transposed()], "F": view["lens"] / 36 * max(W, H)})
        out = os.path.join(folder, f"{i:04d}.png")
        if not os.path.isfile(out):
            r.filepath = out + ".part.png"
            bpy.ops.render.render(write_still=True)
            os.replace(out + ".part.png", out)
        log(f"frame {view['id']} {i + 1}/{n}")
    with open(os.path.join(folder, "view.json"), "w", encoding="utf-8") as f:
        json.dump({"cams": cams, "gamma": k.gamma, "saturation": k.saturation}, f)
    bpy.data.objects.remove(cam, do_unlink=True)


def main():
    global RUN
    path = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
    RUN = os.path.dirname(path)
    log("START")
    import bpy
    with open(path, encoding="utf-8") as f:
        req = json.load(f)
    for s in req["sets"]:
        name = s["set"] + (f".{s['variant']}" if s.get("variant") else "")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        kind, dev = gpu(scene)
        log(f"GPU {kind} {dev}")
        c = scene.cycles
        c.use_denoising, c.max_bounces, c.seed = True, 5, 0
        c.denoiser = "OPTIX" if kind == "OPTIX" else "OPENIMAGEDENOISE"
        scene.render.use_persistent_data = True
        from diorama import Diorama
        k = Diorama()
        script = os.path.join(RUN, s["script"])
        try:
            with open(script, encoding="utf-8") as f:
                env = {"__name__": "set", "__file__": script}
                exec(compile(f.read(), script, "exec"), env)
            env["build"](k, s.get("variant"))
        except Exception as e:  # noqa: BLE001 — any error of a set script is reported with its line
            line = next((f" line {fr.lineno}" for fr in reversed(traceback.extract_tb(e.__traceback__)) if fr.filename == script), "")
            fail("script", f"{name}: {type(e).__name__}: {e}{line}")
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        scene.view_settings.exposure = k.exposure
        for v in s["views"]:
            try:
                draw(scene, k, v, req["size"], os.path.join(RUN, "out", v["key"]))
            except Exception as e:  # noqa: BLE001
                fail("script", f"{v['id']}: {type(e).__name__}: {e}")
    log("DONE")


if __name__ == "__main__":
    main()
