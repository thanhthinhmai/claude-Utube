"""Inside Blender (specs/086): blender -b --factory-startup -P sets/stage.py -- request.json. Stands flat drawn figures
in a real set and draws every frame with EEVEE on the GPU. A figure is a card that faces the camera and shines with its
own drawn colours, times the shade of the figures' own key light; a twin that only casts shadows faces the lamp; arms
that hold something before the body are a second card nearer to the camera. Lines of log.txt as sets/entry.py writes them.

A stage set script: build(k, variant) makes the place; props(k, variant) → {name: function} makes each moving thing at
the origin; PROPS, SURFACES, SPOTS, LIGHT are plain data (read by remotion stage without Blender)."""
import json
import math
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import entry  # noqa: E402
from diorama import Diorama, rgb  # noqa: E402

FAR = (0, 0, -60)
LIGHT = {"kind": "SUN", "pos": [3, -6, 8], "normal": None, "power": 95, "shade": "#c2bfec", "range": [.45, .85], "rim": None}


class Stage(Diorama):
    """The kit of specs/085 plus what a set drawn by EEVEE needs: hundreds of balls on one mesh, see-through glass."""

    def __init__(self):
        super().__init__()
        self.gamma, self.saturation = 1.0, 1.0            # the figures keep their drawn colours
        self._shared = {}

    def ball(self, c, r, m, sc=(1, 1, 1), rot=(0, 0, 0)):
        if m.name not in self._shared:
            import bmesh
            me = bpy.data.meshes.new("ball")
            b = bmesh.new()
            bmesh.ops.create_icosphere(b, subdivisions=4, radius=1)
            b.to_mesh(me)
            b.free()
            me.materials.append(m)
            for p in me.polygons:
                p.use_smooth = True
            self._shared[m.name] = me
        o = bpy.data.objects.new("ball", self._shared[m.name])
        self.scene.collection.objects.link(o)
        o.location, o.rotation_euler, o.scale = c, rot, [r * v for v in sc]
        return o

    def glass(self, h="#dcf8f2", edge=.62, rough=.12):
        """Clear where one looks through it, shining at its edges."""
        key = ("glass", h, edge, rough)
        if key not in self._mats:
            m, n, link = nodes("glass", True)
            t, g, w, r, x, o = (n.new("ShaderNode" + k) for k in ("BsdfTransparent", "BsdfGlossy", "LayerWeight", "MapRange", "MixShader", "OutputMaterial"))
            t.inputs[0].default_value = rgb(h)
            g.inputs["Roughness"].default_value, w.inputs[0].default_value = rough, .35
            r.inputs[3].default_value, r.inputs[4].default_value = .05, edge
            link.new(w.outputs["Facing"], r.inputs[0])
            for a, b in ((r.outputs[0], x.inputs[0]), (t.outputs[0], x.inputs[1]), (g.outputs[0], x.inputs[2]), (x.outputs[0], o.inputs[0])):
                link.new(a, b)
            self._mats[key] = m
        return self._mats[key]


def nodes(name, blended=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED" if blended else "DITHERED"
    if hasattr(m, "use_transparent_shadow"):
        m.use_transparent_shadow = True
    return m, t.nodes, t.links


class Cards:
    """The figures' cards, one picture each, made when first needed and moved out of the way when not."""

    def __init__(self, scene, folder, light, exposure):
        self.scene, self.folder, self.light, self.exposure = scene, folder, light, exposure
        self.own, self.touch = {}, {}
        self.seen = bpy.data.collections.new("cards")

    def _card(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(0, 0, -1), (1, 0, -1), (1, 0, 0), (0, 0, 0)], [], [(0, 1, 2, 3)])     # x right, z up, from the top left corner
        uv = me.uv_layers.new()
        for i, q in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
            uv.data[i].uv = q
        m, N, K = nodes(name)
        im = N.new("ShaderNodeTexImage")
        im.extension = "CLIP"
        em, tr, mx, o = (N.new("ShaderNode" + k) for k in ("Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
        em.inputs["Strength"].default_value = 2 ** -self.exposure
        L = self.light
        d = Vector(L["normal"] or L["pos"]).normalized()     # every card is lit as if it faced the lamp: no jump when it turns to us
        df, nr, sr, bw, mr = (N.new("ShaderNode" + k) for k in ("BsdfDiffuse", "CombineXYZ", "ShaderToRGB", "RGBToBW", "MapRange"))
        for q in range(3):
            nr.inputs[q].default_value = d[q]
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs[1].default_value, mr.inputs[2].default_value = L["range"]
        sh, mu = N.new("ShaderNodeMix"), N.new("ShaderNodeMix")
        sh.data_type = mu.data_type = "RGBA"
        sh.inputs[6].default_value, sh.inputs[7].default_value = rgb(L["shade"]), (1, 1, 1, 1)
        mu.blend_type = "MULTIPLY"
        mu.inputs[0].default_value = 1
        for a, b in ((nr.outputs[0], df.inputs["Normal"]), (df.outputs[0], sr.inputs[0]), (sr.outputs[0], bw.inputs[0]),
                     (bw.outputs[0], mr.inputs[0]), (mr.outputs[0], sh.inputs[0]), (im.outputs["Color"], mu.inputs[6]),
                     (sh.outputs[2], mu.inputs[7]), (mu.outputs[2], em.inputs["Color"]), (im.outputs["Alpha"], mx.inputs[0]),
                     (tr.outputs[0], mx.inputs[1]), (em.outputs[0], mx.inputs[2]), (mx.outputs[0], o.inputs[0])):
            K.new(a, b)
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        self.scene.collection.objects.link(ob)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        self.seen.objects.link(ob)
        return ob, im

    def _contact(self):
        """The dark touch under the feet."""
        me = bpy.data.meshes.new("contact")
        me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
        m, N, K = nodes("contact", True)
        t, v, mr, em, tr, mx, o = (N.new("ShaderNode" + k) for k in ("TexCoord", "VectorMath", "MapRange", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
        v.operation, mr.interpolation_type = "LENGTH", "SMOOTHSTEP"
        for q, x in zip((1, 2, 3, 4), (.25, 1, .62, 0)):
            mr.inputs[q].default_value = x
        em.inputs[0].default_value = (.012, .012, .04, 1)
        for a, b in ((t.outputs["Object"], v.inputs[0]), (v.outputs["Value"], mr.inputs[0]), (mr.outputs[0], mx.inputs[0]),
                     (tr.outputs[0], mx.inputs[1]), (em.outputs[0], mx.inputs[2]), (mx.outputs[0], o.inputs[0])):
            K.new(a, b)
        me.materials.append(m)
        ob = bpy.data.objects.new("contact", me)
        self.scene.collection.objects.link(ob)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        return ob

    def _shape(self, name, pic):
        """What stops the lamp: the outline of the picture cut out of a plain sheet, row by row, in the 0–1 box of a card. A
        see-through picture would do, but then EEVEE draws every shadow again for every sample: twice the time of a frame."""
        import numpy as np
        if name not in self.own:
            ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
            self.scene.collection.objects.link(ob)
            ob.visible_camera = ob.visible_diffuse = ob.visible_glossy = False
            self.own[name] = ob, None
        ob = self.own[name][0]
        if ob.get("file") == pic["file"]:
            return ob
        im = bpy.data.images.load(os.path.join(self.folder, pic["file"]))
        w, h = im.size
        px = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(px)
        bpy.data.images.remove(im)
        n = max(1, round(max(w, h) / 500))
        on = np.pad(px.reshape(h, w, 4)[n // 2::n, n // 2::n, 3] > .5, ((0, 0), (1, 1))).astype(np.int8)     # the bottom row first
        H, W, d = on.shape[0], on.shape[1] - 2, np.diff(on, axis=1)
        (y, a), (_, b) = np.nonzero(d == 1), np.nonzero(d == -1)
        x0, x1, z0, z1 = a / W, b / W, y / H - 1, (y + 1) / H - 1
        o = np.zeros_like(x0)
        co = np.stack([np.stack(q, 1) for q in ((x0, o, z0), (x1, o, z0), (x1, o, z1), (x0, o, z1))], 1).reshape(-1, 3)
        me = ob.data
        me.clear_geometry()
        me.from_pydata(co.tolist(), [], np.arange(len(co)).reshape(-1, 4).tolist())
        me.update()
        ob["file"] = pic["file"]
        return ob

    def _put(self, name, shadow, pic, pos, k, turn, u):
        """The picture `pic` {file, region [x, y, w, h]} on a card whose origin (the figure's feet) is at pos."""
        if shadow:
            ob = self._shape(name, pic)
        else:
            if name not in self.own:
                self.own[name] = self._card(name)
            ob, im = self.own[name]
            f = os.path.join(self.folder, pic["file"])
            if im.image is None:
                im.image = bpy.data.images.load(f)
            elif im.image.filepath != f:
                im.image.filepath = f
                im.image.reload()
        x, y, w, h = (v * u * k for v in pic["region"])
        c, s = math.cos(turn), math.sin(turn)
        ob.location = (pos[0] + x * c, pos[1] + x * s, pos[2] - y)
        ob.scale, ob.rotation_euler = (w, 1, h), (0, 0, turn)

    def show(self, row, u):
        L = Vector(row["cam"]["pos"])
        for ob, _ in self.own.values():
            ob.location = FAR
        for ob in self.touch.values():
            ob.location = FAR
        n = 0
        face = lambda a, p: math.atan2(a[1] - p[1], a[0] - p[0]) + math.pi / 2  # noqa: E731
        for c in row["cards"]:
            p = Vector(c["pos"])
            if c.get("pic"):
                q = 1 - c["push"] / (L.xy - p.xy).length
                self._put(c["name"], False, c["pic"], L + (p - L) * q, q, face(L, p), u)
            if c.get("shade"):
                key = self.light["pos"]
                self._put(c["name"] + "~", True, c["shade"], p, 1, face(key, (0, 0) if self.light["kind"] == "SUN" else p), u)
            for ft in c["feet"]:
                if n not in self.touch:
                    self.touch[n] = self._contact()
                o = self.touch[n]
                o.location = (ft["at"][0], ft["at"][1], ft["at"][2] + .02 * (1 if n % 2 else .8))
                o.scale, o.rotation_euler = (.27 * ft["sc"], .13 * ft["sc"], 1), (0, 0, face(L, ft["at"]))
                n += 1

    def clear(self):
        for ob, im in self.own.values():
            if im and im.image:
                bpy.data.images.remove(im.image)
            bpy.data.objects.remove(ob)
        for ob in self.touch.values():
            bpy.data.objects.remove(ob)
        self.own, self.touch = {}, {}


def eevee(scene, samples):
    scene.render.engine = "BLENDER_EEVEE"
    e = scene.eevee
    e.taa_render_samples = samples
    for k, v in (("use_raytracing", True), ("use_shadows", True), ("use_fast_gi", True), ("shadow_ray_count", 2), ("shadow_step_count", 8)):
        if hasattr(e, k):
            setattr(e, k, v)


def join_still(place, moving, k, env):
    """What never moves and is the only one of its shape, one mesh a material: fewer things to hand to the GPU for every
    frame, the same picture (the kit's materials read the place in the world, not the object)."""
    keep = {o for r in moving.values() for o in r.children_recursive}
    if "tick" in env:                                      # what the set itself moves or hides stays apart
        at = lambda t: (env["tick"](k, t), bpy.context.view_layer.update(), {o: (o.matrix_world.copy(), o.hide_render) for o in place.objects})[2]  # noqa: E731
        a, b, c = at(0), at(.37), at(1.9)
        keep |= {o for o in a if not a[o] == b[o] == c[o]}
        at(0)
    dg, groups = bpy.context.evaluated_depsgraph_get(), {}
    for o in place.objects:
        if o.type == "MESH" and o not in keep and o.data.users == 1 and o.visible_camera and o.visible_shadow and not o.hide_render and not o.children and not o.parent:
            groups.setdefault(tuple(m.name if m else "" for m in o.data.materials), []).append(o)
    groups = [g for g in groups.values() if len(g) > 1]
    for o, me in [(o, bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)) for g in groups for o in g]:
        o.modifiers.clear()
        o.data = me
    for g in groups:
        bpy.ops.object.select_all(action="DESELECT")
        for o in g:
            o.select_set(True)
        bpy.context.view_layer.objects.active = g[0]
        bpy.ops.object.join()
        for o in g[1:]:                                    # taken out of the scene by the join, not out of this collection
            bpy.data.objects.remove(o)


def build(env, s, light):
    """The place, its moving things under one empty each, and the figures' own lamp, which the set stops."""
    scene = bpy.context.scene
    k = Stage()
    env["build"](k, s.get("variant"))
    moving = {}
    for name, fn in (env["props"](k, s.get("variant")) if "props" in env else {}).items():
        before = set(bpy.data.objects)
        fn()
        root = bpy.data.objects.new(name, None)
        scene.collection.objects.link(root)
        for o in set(bpy.data.objects) - before - {root}:
            if o.parent is None:
                o.parent = root
        root.location = FAR
        moving[name] = root
    place = bpy.data.collections.new("place")
    for o in list(scene.collection.all_objects):
        if o.type in ("MESH", "CURVE"):
            place.objects.link(o)
    join_still(place, moving, k, env)
    for o in list(scene.collection.all_objects):
        if o.type == "LIGHT":
            o.light_linking.receiver_collection = place
    cards = Cards(scene, "", light, k.exposure)
    fk = k.lamp(light["kind"], light["pos"], 3.14 if light["kind"] == "SUN" else light["power"], (1, 1, 1), look=(0, 0, 0),
                size=.12, ang=.35)
    fk.light_linking.receiver_collection, fk.light_linking.blocker_collection = cards.seen, place
    scene.view_settings.view_transform, scene.view_settings.look = "Standard", "None"
    scene.view_settings.exposure = k.exposure
    return k, moving, cards


def main():
    path = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
    entry.RUN = run = os.path.dirname(path)
    log, fail = entry.log, entry.fail
    log("START")
    with open(path, encoding="utf-8") as f:
        req = json.load(f)
    root = os.path.normpath(os.path.join(run, req.get("root", ".")))
    prefs = bpy.context.preferences.addons.get("cycles")
    if prefs:                                              # the same question entry.py asks: is there a GPU at all
        kind, dev = entry.gpu(bpy.context.scene)
        log(f"GPU {kind} {dev}")
    env, last, made = None, None, None
    for s in req["scenes"]:
        name = s["set"] + (f".{s['variant']}" if s.get("variant") else "")
        script = os.path.join(run, "scripts", s["set"] + ".py")
        if name != last:
            t0 = time.time()
            bpy.ops.wm.read_factory_settings(use_empty=True)
            try:
                with open(script, encoding="utf-8") as f:
                    env = {"__name__": "set", "__file__": script}
                    exec(compile(f.read(), script, "exec"), env)
                made = build(env, s, {**LIGHT, **s.get("light", {})})
            except Exception as e:  # noqa: BLE001
                line = next((f" line {fr.lineno}" for fr in reversed(traceback.extract_tb(e.__traceback__)) if fr.filename == script), "")
                fail("script", f"{name}: {type(e).__name__}: {e}{line}")
            last = name
            log(f"set {name} {len(bpy.data.objects)} objects {time.time() - t0:.1f} s")
        k, moving, cards = made
        scene = bpy.context.scene
        eevee(scene, req["samples"])
        r = scene.render
        r.resolution_x, r.resolution_y, r.resolution_percentage = *req["size"], req["percent"]
        r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.compression = "PNG", "RGB", 5
        r.use_persistent_data = True
        cd = bpy.data.cameras.new("cam")
        cam = bpy.data.objects.new("cam", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
        cd.sensor_width, cd.sensor_fit, cd.clip_start, cd.clip_end = 36, "AUTO", .05, 600
        folder = os.path.join(root, "scenes", s["id"])
        out = os.path.join(root, "out", s["id"])
        os.makedirs(out, exist_ok=True)
        cards.folder = folder
        with open(os.path.join(folder, "scene.json"), encoding="utf-8") as f:
            data = json.load(f)
        rows = {x["i"]: x for x in data["rows"]}
        try:
            for n, i in enumerate(s["frames"]):
                row, to = rows[i], os.path.join(out, f"{i:04d}.png")
                if not os.path.isfile(to):
                    c = row["cam"]
                    cam.location = c["pos"]
                    cam.rotation_euler = (Vector(c["look"]) - Vector(c["pos"])).to_track_quat("-Z", "Y").to_euler()
                    cd.lens = c["lens"]
                    cd.dof.use_dof = c["focus"] is not None
                    if c["focus"] is not None:
                        cd.dof.focus_distance, cd.dof.aperture_fstop = c["focus"], c["fstop"]
                    for q, o in moving.items():
                        p = row["props"].get(q)
                        o.location = p["at"] if p else FAR
                        o.rotation_euler = (0, p["tip"], p["turn"]) if p else (0, 0, 0)
                    if "tick" in env:                       # a fire, a clock, rain: the set moves by itself
                        env["tick"](k, row["t"])
                    cards.show(row, data["U"])
                    r.filepath = to + ".part.png"
                    bpy.ops.render.render(write_still=True)
                    os.replace(to + ".part.png", to)
                log(f"frame {s['id']} {n + 1}/{len(s['frames'])}")
        except Exception as e:  # noqa: BLE001
            fail("script", f"{s['id']}: {type(e).__name__}: {e}")
        cards.clear()
        with open(os.path.join(out, "scene.done.json"), "w", encoding="utf-8") as f:
            json.dump({"gamma": k.gamma, "saturation": k.saturation}, f)
        bpy.data.objects.remove(cam, do_unlink=True)
        log(f"scene {s['id']}")
    log("DONE")


if __name__ == "__main__":
    main()
