"""The kit of a Blender set for Remotion films (specs/085), inside Blender: rounded shapes, materials with a painted
tone, bricks, lamps, sky. A set script gets it as `k` in build(k, variant); metres, z up. Not tools/blender/kit/: that
folder is part of the version of every AE film's Blender shot."""
import math
import random

import bpy
from mathutils import Vector


def _lin(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def rgb(h):
    """"#rrggbb" as linear RGBA."""
    return [_lin(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5)] + [1]


class Diorama:
    math = math

    def __init__(self):
        self.scene = bpy.context.scene
        self.exposure = 0.0                  # stops, of the whole set
        self.gamma, self.saturation = 1.2, .96     # the grade, done when the pictures are written
        self._mats = {}

    @staticmethod
    def rng(seed):
        """Random numbers that are the same on every build."""
        return random.Random(seed)

    rgb = staticmethod(rgb)

    # ---- materials
    def _new(self, name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        t = m.node_tree
        return m, next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), t.nodes, t.links

    def mat(self, h, rough=.6, metal=0, emit=0, var=0):
        """A plain colour; emit: it glows; var: a slow painted drift of the tone (0.1 = ±10 %)."""
        key = (h, rough, metal, emit, var)
        if key in self._mats:
            return self._mats[key]
        m, b, N, L = self._new(h)
        c = rgb(h)
        b.inputs["Base Color"].default_value = c
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if emit:
            b.inputs["Emission Color"].default_value = c
            b.inputs["Emission Strength"].default_value = emit
        if var:
            t = N.new("ShaderNodeTexNoise")
            t.inputs["Scale"].default_value = 1.6
            t.inputs["Detail"].default_value = 3
            g = N.new("ShaderNodeNewGeometry")
            L.new(g.outputs["Position"], t.inputs["Vector"])
            r = N.new("ShaderNodeValToRGB")
            L.new(t.outputs[0], r.inputs[0])
            e = r.color_ramp.elements
            e[0].position, e[1].position = .3, .7
            e[0].color = [x * (1 - var) for x in c[:3]] + [1]
            e[1].color = [min(1, x * (1 + var)) for x in c[:3]] + [1]
            L.new(r.outputs[0], b.inputs["Base Color"])
        self._mats[key] = m
        return m

    def brick(self, c1, c2, mortar, axes="xz", w=.24, h=.085, gap=.009, bump=.35, rough=.85):
        """Bricks, setts or tiles laid in the plane `axes`; w, h, gap in metres."""
        key = (c1, c2, mortar, axes, w, h, gap, bump, rough)
        if key in self._mats:
            return self._mats[key]
        m, b, N, L = self._new("brick")
        g = N.new("ShaderNodeNewGeometry")
        s = N.new("ShaderNodeSeparateXYZ")
        c = N.new("ShaderNodeCombineXYZ")
        L.new(g.outputs["Position"], s.inputs[0])
        for i, ax in enumerate(axes):
            L.new(s.outputs["xyz".index(ax)], c.inputs[i])
        t = N.new("ShaderNodeTexBrick")
        L.new(c.outputs[0], t.inputs["Vector"])
        for n, v in (("Scale", 1), ("Brick Width", w), ("Row Height", h), ("Mortar Size", gap), ("Mortar Smooth", .3), ("Bias", -.1),
                     ("Color1", rgb(c1)), ("Color2", rgb(c2)), ("Mortar", rgb(mortar))):
            t.inputs[n].default_value = v
        L.new(t.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        u = N.new("ShaderNodeBump")
        u.invert = True
        u.inputs["Strength"].default_value = bump
        u.inputs["Distance"].default_value = .02
        L.new(t.outputs["Fac"], u.inputs["Height"])
        L.new(u.outputs[0], b.inputs["Normal"])
        self._mats[key] = m
        return m

    # ---- shapes
    @staticmethod
    def _fin(o, m, bev=0, smooth=False):
        o.data.materials.append(m)
        if bev:
            d = o.modifiers.new("b", "BEVEL")
            d.width, d.segments, d.limit_method = bev, 3, "ANGLE"
        if smooth or bev:
            for p in o.data.polygons:
                p.use_smooth = True
            if bev:
                o.modifiers.new("n", "WEIGHTED_NORMAL")
        return o

    def _mesh(self, verts, faces):
        me = bpy.data.meshes.new("m")
        me.from_pydata(verts, [], faces)
        o = bpy.data.objects.new("m", me)
        self.scene.collection.objects.link(o)
        return o

    def box(self, c, s, m, bev=.012, rot=(0, 0, 0)):
        """Centre, size, material, rounding of the edges."""
        x, y, z = [v / 2 for v in s]
        o = self._mesh([(a, b, d) for a in (-x, x) for b in (-y, y) for d in (-z, z)],
                       [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        o.location, o.rotation_euler = c, rot
        return self._fin(o, m, min(bev, min(s) * .45))

    def poly(self, v, f, m, bev=0):
        return self._fin(self._mesh(v, f), m, bev)

    def cyl(self, c, r, h, m, bev=.008, rot=(0, 0, 0), r2=None, v=40):
        """A cylinder, or a cone when r2 (the top radius) is given."""
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r if r2 is None else r2, depth=h, location=c, rotation=rot)
        return self._fin(bpy.context.object, m, bev)

    def tor(self, c, R, r, m, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, location=c, rotation=rot)
        return self._fin(bpy.context.object, m, smooth=True)

    def ball(self, c, r, m, sc=(1, 1, 1), rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=c, rotation=rot, segments=32, ring_count=16)
        o = bpy.context.object
        o.scale = sc
        return self._fin(o, m, smooth=True)

    def soft(self, c, s, m, amp=.03, rot=(0, 0, 0)):
        """A padded cloth block: a box, subdivided, with soft lumps."""
        o = self.box(c, s, m, 0, rot)
        o.modifiers.clear()
        q = o.modifiers.new("s", "SUBSURF")
        q.levels = q.render_levels = 2
        q.subdivision_type = "SIMPLE"
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = min(s) * .42, 5, "ANGLE"
        q = o.modifiers.new("s2", "SUBSURF")
        q.levels = q.render_levels = 2
        t = bpy.data.textures.new("c", "CLOUDS")
        t.noise_scale = .35
        d = o.modifiers.new("d", "DISPLACE")
        d.texture, d.strength, d.texture_coords = t, amp, "GLOBAL"
        for p in o.data.polygons:
            p.use_smooth = True
        return o

    # ---- light
    def lamp(self, kind, loc, e, col, look=(0, 0, 0), size=1, ang=.02):
        """SUN, AREA or POINT; the lamp itself is never seen."""
        d = bpy.data.lights.new("l", kind)
        d.energy, d.color = e, col
        o = bpy.data.objects.new("l", d)
        self.scene.collection.objects.link(o)
        o.location = loc
        if kind == "AREA":
            d.size = size
        if kind == "SUN":
            d.angle = ang
        if kind == "POINT":
            d.shadow_soft_size = size
        o.visible_camera = o.visible_glossy = False
        o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o

    def sky(self, stops, strength):
        """stops: [(height 0..1, "#rrggbb")], horizon first."""
        W = bpy.data.worlds.new("w")
        self.scene.world = W
        W.use_nodes = True
        N, L = W.node_tree.nodes, W.node_tree.links
        bg = next(n for n in N if n.type == "BACKGROUND")
        t, s, r = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
        L.new(t.outputs["Generated"], s.inputs[0])
        L.new(s.outputs[2], r.inputs[0])
        L.new(r.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = strength
        e = r.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for q, (p, c) in zip(e, stops):
            q.position, q.color = p, rgb(c)
