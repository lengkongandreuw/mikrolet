"""Separate the VEH-01 front bumper and model the swappable parts.

Run after Prepare-Vehicle-VEH01.py, inside Blender 4.2:
  blender --background --python Tools/Make-Parts-VEH01.py
or exec() it from a live session with __file__ set. Safe to run repeatedly.
"""
import bpy
import bmesh
import math
import numpy as np
from pathlib import Path
from mathutils import Vector

project = Path(__file__).resolve().parents[1]
blend = project / 'SourceAssets/Vehicles/Prepared/VEH-01/Mikrolet_VEH01.blend'
assets = project / 'Assets/_Mikrolet/Art/Vehicles/VEH01'
bpy.ops.wm.open_mainfile(filepath=str(blend))
root = bpy.data.objects['MikroletVisual_VEH01']


def separate_front_bumper():
    if 'FrontBumper_Stock' in bpy.data.objects:
        return
    body = bpy.data.objects['Body_Atlas']
    image = next(n.image for n in body.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
    w, h = image.size
    pixels = np.array(image.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bm = bmesh.new()
    bm.from_mesh(body.data)
    uv_layer = bm.loops.layers.uv.active
    selected = set()
    for face in bm.faces:
        c = body.matrix_world @ face.calc_center_median()
        if not (c.y < -1.45 and 0.30 < c.z < 0.725 and abs(c.x) < 0.87):
            continue
        u = sum(l[uv_layer].uv.x for l in face.loops) / len(face.loops)
        v = sum(l[uv_layer].uv.y for l in face.loops) / len(face.loops)
        r, g, b = pixels[int(v % 1 * (h - 1)), int(u % 1 * (w - 1))][:3]
        if b <= r + 0.08:  # keep blue body paint on the body
            selected.add(face.index)
    bm.free()
    assert selected, 'Front bumper faces not found'
    # bmesh instead of edit-mode operators, so this also works inside a live Blender session.
    bumper = body.copy()
    bumper.data = body.data.copy()
    bumper.name = bumper.data.name = 'FrontBumper_Stock'
    bpy.context.collection.objects.link(bumper)
    for obj, keep_selected in ((body, False), (bumper, True)):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        doomed = [f for f in bm.faces if (f.index in selected) != keep_selected]
        bmesh.ops.delete(bm, geom=doomed, context='FACES')
        bm.to_mesh(obj.data)
        bm.free()


def srgb(r, g, b):
    lin = lambda c: (c / 255) / 12.92 if c / 255 <= 0.04045 else (((c / 255) + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), 1)


COLORS = {'MK_Rubber': (38, 40, 44), 'MK_Silver': (190, 196, 202), 'MK_Cream': (232, 221, 188),
          'MK_Dark': (58, 62, 68), 'MK_Blue': (52, 94, 134), 'MK_Amber': (236, 164, 62)}


def material(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = srgb(*COLORS[name])
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = srgb(*COLORS[name])
    return m


class Builder:
    def __init__(self):
        self.bm = bmesh.new()
        self.materials = []

    def slot(self, name):
        if name not in self.materials:
            self.materials.append(name)
        return self.materials.index(name)

    def face(self, verts, mat):
        f = self.bm.faces.new(verts)
        f.material_index = self.slot(mat)

    def lathe(self, profile, mat, segments=24):
        """Revolve (x, radius) points around the X axis."""
        rings = []
        for x, r in profile:
            if r < 1e-5:
                rings.append([self.bm.verts.new((x, 0, 0))] * segments)
            else:
                rings.append([self.bm.verts.new((x, r * math.cos(2 * math.pi * i / segments),
                                                 r * math.sin(2 * math.pi * i / segments))) for i in range(segments)])
        for a, b in zip(rings, rings[1:]):
            for i in range(segments):
                j = (i + 1) % segments
                quad = [a[i], a[j], b[j], b[i]]
                unique = list(dict.fromkeys(quad))
                self.face(unique, mat)

    def box(self, center, size, mat, bevel=0.0, rotate_x=0.0):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1)
        bmesh.ops.scale(tmp, vec=size, verts=tmp.verts)
        if bevel:
            bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=bevel, segments=2, affect='EDGES', profile=0.6)
        c, s = math.cos(rotate_x), math.sin(rotate_x)
        mapping = {}
        for v in tmp.verts:
            p = v.co
            q = Vector((p.x, p.y * c - p.z * s, p.y * s + p.z * c)) + Vector(center)
            mapping[v] = self.bm.verts.new(q)
        for f in tmp.faces:
            self.face([mapping[v] for v in f.verts], mat)
        tmp.free()

    def sweep(self, path, section, mat):
        """Sweep a closed (outward, z) section along an (x, y) path across the vehicle nose."""
        rings = []
        for i, (x, y) in enumerate(path):
            a = Vector(path[max(i - 1, 0)])
            b = Vector(path[min(i + 1, len(path) - 1)])
            t = (b - a).normalized()
            n = Vector((t.y, -t.x))
            if n.dot(Vector((x, y)) - Vector((0, -1.2))) < 0:
                n = -n
            rings.append([self.bm.verts.new((x + n.x * o, y + n.y * o, z)) for o, z in section])
        count = len(section)
        for a, b in zip(rings, rings[1:]):
            for i in range(count):
                j = (i + 1) % count
                self.face([a[i], a[j], b[j], b[i]], mat)
        self.face(list(reversed(rings[0])), mat)
        self.face(rings[-1], mat)

    def finish(self, name, location, mirror_x=False):
        if mirror_x:  # wheel authored facing +X, turn it around for the other side
            for v in self.bm.verts:
                v.co.x, v.co.y = -v.co.x, -v.co.y
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in self.materials:
            mesh.materials.append(material(m))
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.location = location
        return obj


R, W = 0.333, 0.106  # matches the stock wheel radius and half width


def tire(b):
    b.lathe([(-W * .8, R * .64), (-W, R * .74), (-W, R * .90), (-W * .72, R), (W * .72, R),
             (W, R * .90), (W, R * .74), (W * .8, R * .64), (-W * .8, R * .64)], 'MK_Rubber', 28)
    b.lathe([(-W * .55, 0), (-W * .55, R * .65)], 'MK_Dark')  # inner backing


def wheel_sport(b):
    tire(b)
    b.lathe([(W * .82, R * .65), (W * 1.02, R * .62), (W * 1.02, R * .55), (W * .45, R * .52), (W * .35, 0)], 'MK_Dark')
    b.lathe([(W * .84, R * .66), (W * 1.08, R * .62), (W * 1.08, R * .56), (W * .80, R * .55)], 'MK_Silver')
    for i in range(5):
        a = 2 * math.pi * i / 5
        mid = R * .33
        b.box((W * .88, -math.sin(a) * mid, math.cos(a) * mid), (W * .26, R * .15, R * .50), 'MK_Silver', .008, a)
    b.lathe([(W * .5, R * .20), (W * 1.12, R * .18), (W * 1.2, R * .08), (W * 1.2, 0)], 'MK_Silver')
    b.lathe([(W * 1.22, R * .07), (W * 1.24, 0)], 'MK_Amber', 12)


def wheel_retro(b):
    tire(b)
    b.lathe([(W * 1.025, R * .86), (W * 1.04, R * .80), (W * 1.025, R * .73)], 'MK_Cream', 28)  # whitewall
    b.lathe([(W * .82, R * .66), (W * 1.08, R * .61), (W * .75, R * .52), (W * .62, R * .40), (W * .85, R * .33)], 'MK_Cream')
    b.lathe([(W * .85, R * .33), (W * 1.12, R * .30), (W * 1.30, R * .18), (W * 1.36, 0)], 'MK_Silver')
    for i in range(6):
        a = 2 * math.pi * i / 6
        mid = R * .46
        b.box((W * .78, -math.sin(a) * mid, math.cos(a) * mid), (W * .12, R * .09, R * .09), 'MK_Dark', .006, a)


def nose_path(front, half, back):
    """U-shaped path around the nose: left end, rounded corner, front, rounded corner, right end."""
    corner = .13
    pts = [(-half, back)]
    for i in range(6):
        a = math.pi / 2 * i / 5
        pts.append((-half + corner - corner * math.cos(a), front + corner - corner * math.sin(a)))
    pts += [(-.35, front - .012), (0, front - .018), (.35, front - .012)]
    for i in range(6):
        a = math.pi / 2 * (5 - i) / 5
        pts.append((half - corner + corner * math.cos(a), front + corner - corner * math.sin(a)))
    pts.append((half, back))
    return pts


def rounded(inner, outer, low, high, r):
    return [(inner, low), (outer - r, low), (outer, low + r), (outer, high - r), (outer - r, high), (inner, high)]


def bumper_classic(b):
    path = nose_path(-1.72, .83, -1.50)
    b.sweep(path, rounded(-.05, .01, .39, .715, .02), 'MK_Dark')           # apron covering the mount
    b.sweep(path, rounded(0, .085, .535, .665, .045), 'MK_Silver')         # chrome bar
    b.sweep(path, rounded(0, .035, .41, .465, .02), 'MK_Silver')           # lower trim
    for x in (-.40, .40):
        b.box((x, -1.80, .575), (.085, .09, .22), 'MK_Silver', .03)        # overriders
        b.box((x, -1.845, .575), (.05, .02, .15), 'MK_Rubber', .008)
    b.box((0, -1.765, .50), (.36, .025, .10), 'MK_Cream', .008)            # blank plate


def bumper_sport(b):
    path = nose_path(-1.73, .845, -1.50)
    b.sweep(path, rounded(-.05, .065, .43, .715, .055), 'MK_Blue')         # painted shell
    b.sweep(path, rounded(-.04, .105, .345, .43, .025), 'MK_Rubber')       # splitter lip
    b.box((0, -1.808, .525), (.70, .035, .13), 'MK_Rubber', .02)           # intake
    for z in (.50, .55):
        b.box((0, -1.83, z), (.62, .012, .014), 'MK_Silver')
    for x in (-.57, .57):
        b.box((x, -1.80, .535), (.17, .04, .11), 'MK_Rubber', .018)
        b.box((x, -1.825, .535), (.12, .02, .07), 'MK_Cream', .012)        # fog lamps


separate_front_bumper()
anchor = Vector((0, -1.76, .48))

# Give the stock bumper the same pivot as the variants.
stock = bpy.data.objects['FrontBumper_Stock']
if stock.location.length < 1e-4:
    from mathutils import Matrix
    stock.data.transform(Matrix.Translation(-anchor))
    stock.location = anchor
stock.parent = root

for old in [o for o in bpy.data.objects if o.name.startswith('Part_') or o.name in ('MikroletParts_VEH01',)]:
    bpy.data.objects.remove(old, do_unlink=True)

parts = []
for style, build in (('Sport', wheel_sport), ('Retro', wheel_retro)):
    for pos in ('FL', 'FR', 'RL', 'RR'):
        center = bpy.data.objects['Wheel_' + pos].location.copy()
        b = Builder()
        build(b)
        parts.append(b.finish(f'Part_Wheel_{style}_{pos}', center, mirror_x=center.x < 0))
for style, build in (('Classic', bumper_classic), ('Sport', bumper_sport)):
    b = Builder()
    build(b)
    for v in b.bm.verts:
        v.co -= anchor
    parts.append(b.finish(f'Part_FrontBumper_{style}', anchor))

parts_root = bpy.data.objects.new('MikroletParts_VEH01', None)
bpy.context.collection.objects.link(parts_root)
for p in parts:
    p.parent = parts_root
    p.hide_set(True)
    p.hide_render = True
bpy.ops.wm.save_as_mainfile(filepath=str(blend))


def export(objects, path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True,
        object_types={'MESH', 'EMPTY'}, axis_forward='-Z', axis_up='Y', use_mesh_modifiers=True,
        mesh_smooth_type='FACE', use_triangles=True, bake_anim=False, add_leaf_bones=False,
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', path_mode='STRIP', embed_textures=False)


export([root] + list(root.children), assets / 'Mikrolet_VEH01.fbx')
export([parts_root] + parts, assets / 'Mikrolet_VEH01_Parts.fbx')
for p in parts:
    p.hide_set(True)
for p in parts:
    p.data.calc_loop_triangles()
    print(p.name, len(p.data.loop_triangles))
print('MIKROLET_VEH01_PARTS_READY')
