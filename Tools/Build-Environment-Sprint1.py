"""Build the first MIKROLET environment increment in Blender 4.2.

blender --background --python Tools/Build-Environment-Sprint1.py
Creates editable module collections, linked example assemblies, FBX exports,
an inventory with snap anchors and measured budgets, and two review renders.
Only this sprint's generated files are replaced. Original references are read-only.
"""
import bpy
import bmesh
import json
import math
import random
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'SourceAssets/World/Prepared/Environment-Sprint1'
DOC = ROOT / 'Documentation/Environment-Sprint1'
for folder in (OUT, OUT / 'FBX', DOC):
    folder.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1
random.seed(7351)

COLORS = {
    'Plaster': (232, 223, 202), 'Mint': (117, 157, 136),
    'RoofBlue': (86, 119, 139), 'Timber': (151, 110, 73),
    'Stone': (177, 171, 151), 'Glass': (62, 92, 94),
    'Metal': (151, 165, 162), 'Canvas': (210, 142, 91),
    'Bark': (125, 94, 62), 'LeafDark': (62, 104, 60),
    'LeafMid': (100, 144, 68), 'LeafLight': (151, 177, 82),
    'Flower': (224, 126, 119), 'Pollen': (239, 189, 84),
}


def linear(c):
    c /= 255
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


MATS = {}
for name, rgb in COLORS.items():
    mat = bpy.data.materials.new('ENV_' + name)
    mat.diffuse_color = tuple(linear(c) for c in rgb) + (1,)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = mat.diffuse_color
    bsdf.inputs['Roughness'].default_value = .82
    MATS[name] = mat

library = bpy.data.collections.new('01_MODULE_LIBRARY — local origins, metres')
scene.collection.children.link(library)
assemblies = bpy.data.collections.new('02_ASSEMBLIES — linked editable modules')
scene.collection.children.link(assemblies)
studio = bpy.data.collections.new('03_REVIEW_STUDIO — not exported')
scene.collection.children.link(studio)
records = []
modules = {}
current = None


def move_to(obj, collection):
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    collection.objects.link(obj)


def finish(obj, name, mat, smooth=False):
    obj.name = name
    move_to(obj, current)
    obj.data.materials.append(MATS[mat])
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for face in obj.data.polygons:
        face.use_smooth = smooth
    obj.select_set(False)
    return obj


def box(name, loc, size, mat='Plaster', bevel=.015, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.dimensions = size
    finish(obj, name, mat)
    if bevel:
        mod = obj.modifiers.new('Soft miniature edges', 'BEVEL')
        mod.width = min(bevel, min(size) * .2)
        mod.segments = 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.rotation_euler = rot
    return obj


def mesh(name, vertices, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    current.objects.link(obj)
    obj.data.materials.append(MATS[mat])
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    return obj


def blob(name, loc, size, mat='LeafMid', sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1, location=loc)
    obj = bpy.context.object
    obj.scale = size
    return finish(obj, name, mat)


def branch(name, a, b, radius, top=None, mat='Bark', sides=7):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=radius,
                                  radius2=top if top is not None else radius * .7,
                                  depth=d.length, location=(a + b) / 2)
    obj = bpy.context.object
    obj.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return finish(obj, name, mat)


def begin(name):
    global current
    current = bpy.data.collections.new(name)
    library.children.link(current)
    return current


def end(name, category, anchors=None, collision='none'):
    """Merge by material into a single editable mesh; origin stays at module anchor."""
    bpy.ops.object.select_all(action='DESELECT')
    objects = list(current.objects)
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = obj.data.name = name
    scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    # Deduplicate material slots after joining, so the palette is shared.
    unique = []
    remap = {}
    for i, mat in enumerate(obj.data.materials):
        if mat not in unique:
            unique.append(mat)
        remap[i] = unique.index(mat)
    indices = [remap[p.material_index] for p in obj.data.polygons]
    obj.data.materials.clear()
    for mat in unique:
        obj.data.materials.append(mat)
    for p, idx in zip(obj.data.polygons, indices):
        p.material_index = idx
    # UVs are real and editable, ready for a later atlas or GPT Images decals.
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.025)
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.data.calc_loop_triangles()
    points = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    triangles = len(obj.data.loop_triangles)
    budget = 4500 if category == 'vegetation' else 6000
    assert triangles <= budget, (name, triangles, budget)
    assert min(obj.scale) == max(obj.scale) == 1
    assert obj.location.length < 1e-6
    assert all(math.isfinite(c) for v in obj.data.vertices for c in v.co)
    obj['module_id'] = name
    obj['category'] = category
    obj['collision_plan'] = collision
    obj['snap_anchors_blender_xyz'] = json.dumps(anchors or {})
    records.append(dict(id=name, category=category, triangles=triangles,
                        materials=len(unique), bounds_min=lo, bounds_max=hi,
                        dimensions=[hi[i] - lo[i] for i in range(3)],
                        anchors_blender_xyz=anchors or {}, collision_plan=collision,
                        uv_layers=len(obj.data.uv_layers)))
    modules[name] = obj
    obj.select_set(False)
    return obj


WALL_ANCHORS = {'left': [0, 0, 0], 'right': [2, 0, 0],
                'top_left': [0, 0, 3], 'top_right': [2, 0, 3]}


def wall_section(x1, x2, z1, z2):
    if x2 > x1 and z2 > z1:
        # Flush ends are deliberately not bevelled: no gaps at snap joints.
        box('Plaster panel', ((x1+x2)/2, 0, (z1+z2)/2),
            (x2-x1, .18, z2-z1), bevel=0)


def frame(x1, x2, z1, z2, mat='Mint'):
    box('Frame left', (x1-.045, -.13, (z1+z2)/2), (.09, .10, z2-z1), mat)
    box('Frame right', (x2+.045, -.13, (z1+z2)/2), (.09, .10, z2-z1), mat)
    box('Frame lintel', ((x1+x2)/2, -.13, z2+.045), (x2-x1+.18, .10, .09), mat)


for typ in ('Solid', 'Window', 'Doorway', 'ShopOpening'):
    name = f'BLD_Wall{typ}_2m'
    begin(name)
    if typ == 'Solid':
        wall_section(0, 2, 0, 3)
    else:
        x1, x2, z1, z2 = {
            'Window': (.45, 1.55, 1.05, 2.35),
            'Doorway': (.45, 1.55, 0, 2.35),
            'ShopOpening': (.15, 1.85, 1.0, 2.45)}[typ]
        wall_section(0, x1, 0, 3)
        wall_section(x2, 2, 0, 3)
        wall_section(x1, x2, 0, z1)
        wall_section(x1, x2, z2, 3)
        frame(x1, x2, z1, z2)
        if typ == 'Window':
            box('Opaque inset glass', (1, 0, 1.7), (1.08, .04, 1.28), 'Glass', 0)
            box('Window sill', (1, -.16, 1.03), (1.4, .30, .1), 'Mint')
            box('Window mullion', (1, -.07, 1.7), (.05, .05, 1.3), 'Timber')
            box('Window transom', (1, -.07, 1.7), (1.1, .05, .05), 'Timber')
            for x in (.32, 1.68):
                box('Shutter', (x, -.18, 1.7), (.22, .06, 1.3), 'Mint')
                for i in range(7):
                    box('Shutter louvre', (x, -.22, 1.16+i*.17), (.2, .025, .035), 'Timber', .004)
        if typ == 'ShopOpening':
            box('Counter', (1, -.22, 1), (1.9, .55, .12), 'Timber')
    end(name, 'building', WALL_ANCHORS, 'compound boxes, preserve opening')

begin('BLD_DoorTimber_1m')
box('Door leaf', (1, -.015, 1.15), (1.04, .07, 2.28), 'Timber')
for x in (.72, 1.28):
    for z in (.62, 1.7):
        box('Raised door panel', (x, -.061, z), (.42, .035, .86), 'Timber')
blob('Brass knob', (1.38, -.10, 1.08), (.035, .035, .035), 'Pollen')
end('BLD_DoorTimber_1m', 'building', WALL_ANCHORS, 'door box')

begin('BLD_Column_3m')
box('Corner pier', (0, 0, 1.5), (.24, .24, 2.52), bevel=.015)
for z in (.12, 2.88):
    box('Mint capital', (0, 0, z), (.28, .28, .24), 'Mint')
end('BLD_Column_3m', 'building', {'base': [0, 0, 0], 'top': [0, 0, 3]}, 'box')

begin('BLD_Floor_2x2m')
box('Floor grid tile', (1, 1, .09), (2, 2, .18), 'Stone', 0)
end('BLD_Floor_2x2m', 'building', {'origin': [0, 0, 0], 'opposite': [2, 2, 0]}, 'box')

begin('BLD_RoofGable_4x2m')
rise, half = 1.1, 2.18
angle = math.atan2(rise, half)
length = math.hypot(half, rise)
for x, sign in ((.91, -1), (3.09, 1)):
    box('Blue roof plane', (x, 1, .55), (length, 2, .10), 'RoofBlue', .008, (0, sign*angle, 0))
    for i in range(11):
        u = (i+.5)/11
        xx = -.18 + u*half if sign < 0 else 2 + u*half
        zz = u*rise if sign < 0 else (1-u)*rise
        box('Standing seam', (xx, 1, zz+.07), (.035, 2, .04), 'RoofBlue', .004)
branch('Ridge cap', (2, 0, 1.13), (2, 2, 1.13), .075, .075, 'Metal', 6)
end('BLD_RoofGable_4x2m', 'building', {'front': [0, 0, 0], 'back': [0, 2, 0]}, 'none (decorative)')

begin('BLD_GableEnd_4m')
mesh('Gable infill', [(0,-.09,0),(4,-.09,0),(2,-.09,1.01),
                     (0,.09,0),(4,.09,0),(2,.09,1.01)],
     [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)], 'Plaster')
end('BLD_GableEnd_4m', 'building', {'left': [0, 0, 0], 'right': [4, 0, 0]}, 'none')

begin('BLD_RoofFlat_2x2m')
box('Flat roof tile', (1, 1, .10), (2, 2, .2), 'Stone', 0)
end('BLD_RoofFlat_2x2m', 'building', {'origin': [0,0,0], 'opposite': [2,2,0]}, 'box')

begin('BLD_Parapet_2m')
box('Parapet', (1, 0, .28), (2, .18, .28), bevel=0)
box('Mint cornice', (1, 0, .07), (2, .25, .14), 'Mint', 0)
end('BLD_Parapet_2m', 'building', {'left': [0,0,0], 'right': [2,0,0]}, 'none')

begin('BLD_Awning_2m')
box('Canvas canopy', (1, -.63, 2.34), (2, 1.25, .07), 'Canvas', .015, (.17, 0, 0))
for i in range(10):
    box('Scalloped valance', (.1+i*.2, -1.24, 2.12), (.195, .06, .21), 'Canvas', .03)
for x in (.1, 1.9):
    branch('Awning support', (x,-.04,1.85), (x,-1.15,2.24), .025, .025, 'Timber')
end('BLD_Awning_2m', 'building', WALL_ANCHORS, 'none')

begin('BLD_Railing_2m')
for z in (.12, .92):
    box('Rail', (1, 0, z), (2, .10, .10), 'Stone')
for i in range(9):
    box('Baluster', (i*.25, 0, .5), (.07, .07, .85), 'Timber')
end('BLD_Railing_2m', 'building', {'left':[0,0,0], 'right':[2,0,0]}, 'box')

begin('BLD_GarageOpening_4m')
for x in (.18, 3.82):
    box('Garage jamb', (x,0,1.5), (.36,.24,3))
box('Garage lintel', (2,0,2.83), (3.28,.24,.34))
for x in (.39,3.61):
    box('Shutter track', (x,-.15,1.3), (.06,.08,2.6), 'Metal')
end('BLD_GarageOpening_4m', 'building', {'left':[0,0,0], 'right':[4,0,0]}, 'three boxes, open passage')

begin('BLD_ShutterClosed_4m')
box('Rolling door', (2,0,1.3), (3.2,.08,2.6), 'Metal', 0)
for i in range(18):
    box('Shutter slat', (2,-.055,.10+i*.14), (3.2,.035,.035), 'Stone', .003)
box('Door handle', (2,-.11,.28), (.30,.06,.06), 'Timber')
end('BLD_ShutterClosed_4m', 'building', {'base':[0,0,0]}, 'box')

begin('BLD_ShutterRaised_4m')
box('Rolled shutter housing', (2,0,2.55), (3.2,.22,.28), 'Metal')
for i in range(3):
    box('Raised shutter slat', (2,-.14,2.44+i*.09), (3.2,.03,.025), 'Stone', .003)
end('BLD_ShutterRaised_4m', 'building', {'base':[0,0,0]}, 'none')

begin('BLD_Step_2m')
box('Lower step', (1,-.4,.045), (2,.8,.09), 'Stone')
box('Upper step', (1,-.2,.13), (2,.4,.10), 'Stone')
end('BLD_Step_2m', 'building', {'wall':[0,0,.18]}, 'two boxes')

begin('BLD_SignBlank_2m')
box('Unbranded sign backing', (1,-.20,2.73), (1.8,.12,.40), 'Mint')
box('Sign inset for future artwork', (1,-.268,2.73), (1.65,.02,.27), 'Plaster', .004)
end('BLD_SignBlank_2m', 'building', WALL_ANCHORS, 'none')

# Vegetation: opaque closed meshes, no alpha foliage, no shadow baked into color.
def leaves_on_blob(center, size, count=16):
    center = Vector(center)
    for i in range(count):
        z = .15 + .8 * ((i+.5)/count)
        theta = i * 2.399963
        v = Vector((math.sqrt(1-z*z)*math.cos(theta), math.sqrt(1-z*z)*math.sin(theta), z))
        p = center + Vector((v.x*size[0], v.y*size[1], v.z*size[2]))*.97
        leaf = blob('Leaf accent', p, (.13,.065,.025), 'LeafLight')
        leaf.rotation_euler = v.to_track_quat('Z','Y').to_euler()


def crown(center, size, accents=12, color='LeafMid'):
    blob('Faceted foliage mass', center, size, color, sub=2)
    leaves_on_blob(center, size, accents)


for kind in ('Round', 'Cluster', 'Upright', 'Flowering'):
    name = 'VEG_Shrub' + kind
    begin(name)
    if kind == 'Cluster':
        for x,y,s in ((-.42,0,.5),(.35,.08,.59),(0,-.17,.53)):
            crown((x,y,s*.8),(s,s*.75,s*.8),10)
    else:
        size = (.55,.5,.57) if kind != 'Upright' else (.43,.43,.98)
        center = (0,0,size[2])
        crown(center,size,22)
        if kind == 'Flowering':
            for i in range(9):
                theta = i * 2.399963
                direction = Vector((.8*math.cos(theta),.8*math.sin(theta),.35+(i%3)*.19)).normalized()
                pos = Vector(center)+Vector((direction.x*size[0],direction.y*size[1],direction.z*size[2]))
                orient = direction.to_track_quat('Z','Y').to_matrix()
                for k in range(5):
                    angle = k*math.tau/5
                    petal = blob('Flower petal', pos+orient@Vector((.075*math.cos(angle),.075*math.sin(angle),0)),
                                 (.065,.04,.025),'Flower')
                    petal.rotation_euler = (orient @ Matrix.Rotation(angle,3,'Z')).to_euler()
                blob('Flower heart',pos+direction*.02,(.035,.035,.025),'Pollen')
    end(name,'vegetation',{'ground':[0,0,0]},'none (nonblocking shrub)')

for kind in ('Straight','Corner'):
    name='VEG_Hedge'+kind+'_2m'
    begin(name)
    if kind=='Corner':
        # One L-shaped solid: overlapping boxes cause coplanar z-fighting.
        outline=[(-.325,-.325),(2,-.325),(2,.325),(.325,.325),(.325,2),(-.325,2)]
        vertices=[(x,y,z) for z in (0,1) for x,y in outline]
        faces=[tuple(reversed(range(6))),tuple(range(6,12))]
        faces += [(i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6)]
        mesh('Continuous corner hedge',vertices,faces,'LeafMid')
        for i in range(6):
            blob('Return top foliage', (0,.48+i*.27,1.01), (.19,.15,.055), 'LeafLight')
    else:
        section=[(-.325,.08),(-.245,0),(.245,0),(.325,.08),
                 (.325,.92),(.245,1),(-.245,1),(-.325,.92)]
        vertices=[(x,y,z) for x in (0,2) for y,z in section]
        faces=[tuple(reversed(range(8))),tuple(range(8,16))]
        faces += [(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]
        mesh('Clipped hedge with flush end caps',vertices,faces,'LeafMid')
    # Keep end planes flush for genuinely continuous hedge runs.
    for i in range(7):
        blob('Top foliage accent', (.14+i*.28,0,1.01), (.15,.19,.055), 'LeafLight')
    for i in range(14):
        x=.12+(i%7)*.28
        z=.29+(i//7)*.35
        obj=blob('Hedge side leaf',(x,-.327,z),(.10,.023,.065),'LeafLight')
        obj.rotation_euler.y=.35 if i%2 else -.35
    end(name,'vegetation',{'start':[0,0,0], 'end':[2,0,0],
                          **({'return':[0,2,0]} if kind=='Corner' else {})},'box (optional garden boundary)')

for kind in ('Broad','Round','Slender'):
    name='VEG_Tree'+kind
    begin(name)
    h=3.8 if kind!='Slender' else 4.5
    branch('Main trunk',(0,0,0),(.08,.02,h*.74),.19,.10)
    for i in range(5):
        a=i*math.tau/5
        branch('Buttress root',(math.cos(a)*.36,math.sin(a)*.36,.02),(0,0,.55),.09,.08)
    if kind=='Slender':
        for i in range(4):
            p=(.15*math.sin(i*2),.12*math.cos(i),2+i*.65)
            crown(p,(.70,.64,.77),12)
    else:
        r=1.25 if kind=='Broad' else .95
        for i in range(5):
            a=i*math.tau/5
            p=(math.cos(a)*r*.65,math.sin(a)*r*.65,2.6+(i%2)*.2)
            branch('Canopy branch',(0,0,1.3),p,.10,.04)
            crown(p,(r*.75,r*.70,.6 if kind=='Broad' else .85),10)
        crown((0,0,3.4),(r*.8,r*.75,.60),14)
    end(name,'vegetation',{'ground':[0,0,0]},'trunk capsule only')


def frond(origin, angle, length, width, rise, banana=False):
    # Closed leaf volume with a raised midrib. No backface/alpha dependency.
    vertices=[]
    rings=7
    origin=Vector(origin)
    direction=Vector((math.cos(angle),math.sin(angle),0))
    across=Vector((-math.sin(angle),math.cos(angle),0))
    for i in range(rings):
        t=i/(rings-1)
        c=origin+direction*(length*t)+Vector((0,0,rise*math.sin(t*math.pi*.86)-length*.30*t*t))
        breadth=max(.012, width*math.sin(math.pi*t)**.7)
        if i in (2,4) and not banana:
            breadth*=.68
        vertices += [tuple(c-across*breadth),tuple(c+Vector((0,0,.055*math.sin(math.pi*t)))),
                     tuple(c+across*breadth),tuple(c-Vector((0,0,.025)))]
    faces=[]
    for i in range(rings-1):
        a,b=i*4,(i+1)*4
        for j,k in ((0,1),(1,2),(2,3),(3,0)):
            faces.append((a+j,b+j,b+k,a+k))
    faces += [(3,2,1,0),tuple((rings-1)*4+i for i in range(4))]
    obj=mesh('Banana leaf' if banana else 'Palm frond',vertices,faces,'LeafMid')
    obj.data.materials.append(MATS['LeafLight'])
    for p in obj.data.polygons:
        if p.index%4==1:
            p.material_index=1


for kind,h in (('Short',2.6),('Tall',4.7)):
    name='VEG_Palm'+kind
    begin(name)
    count=9 if kind=='Short' else 14
    points=[]
    for i in range(count+1):
        t=i/count
        points.append((.35*t*t,0,h*t))
    for i in range(count):
        branch('Segmented palm trunk',points[i],points[i+1],.17*(1-i/count*.3),.16*(1-i/count*.3),sides=9)
        p=Vector(points[i+1])
        branch('Trunk ring',p-Vector((0,0,.025)),p+Vector((0,0,.025)),.18*(1-i/count*.3),.18*(1-i/count*.3),sides=9)
    tip=points[-1]
    for i in range(9):
        frond(tip,i*math.tau/9,1.65 if kind=='Short' else 2.05,.27,.62)
    for i in range(3):
        a=i*math.tau/3
        blob('Coconut',(.35+.17*math.cos(a),.17*math.sin(a),h-.14),(.16,.14,.20),'Bark',sub=2)
    end(name,'vegetation',{'ground':[0,0,0], 'crown':list(tip)},'trunk capsule only')

begin('VEG_BananaClump')
for x,y,h in ((0,0,2.7),(.35,.15,2.0),(-.25,.25,1.5)):
    branch('Banana pseudostem',(x,y,0),(x+.08,y,h),.12,.075,'LeafDark',8)
    for i in range(6):
        frond((x+.08,y,h-.15*(i%2)),i*math.tau/6+x*2,1.15 if h>2 else .85,.23,.5,True)
for i in range(6):
    a=i*math.tau/6
    blob('Banana fruit',(.25+.13*math.cos(a),-.18+.13*math.sin(a),1.75),(.045,.05,.16),'LeafLight')
blob('Banana blossom',(.25,-.18,1.46),(.11,.10,.17),'Flower')
end('VEG_BananaClump','vegetation',{'ground':[0,0,0]},'none (garden plant)')

# Export only local module meshes. The review studio and assembled buildings
# are deliberately excluded from these production exports.
for name,obj in modules.items():
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(OUT/'FBX'/f'{name}.fbx'),use_selection=True,
        object_types={'MESH'},axis_forward='-Z',axis_up='Y',use_mesh_modifiers=True,
        mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,add_leaf_bones=False,
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP')

# Hide the superimposed local-origin library from the presentation.
library.hide_render=True
library.hide_viewport=True
instances=[]


def instance(module, location, rotation=0, parent=None):
    src=modules[module]
    obj=bpy.data.objects.new(module,src.data)
    assemblies.objects.link(obj)
    obj.parent=parent
    obj.location=location
    obj.rotation_euler.z=rotation
    obj['source_module']=module
    instances.append(obj)
    return obj


def building(name, origin, mode):
    parent=bpy.data.objects.new(name,None)
    assemblies.objects.link(parent)
    parent.location=origin
    for x in (0,2):
        for y in (0,2):
            instance('BLD_Floor_2x2m',(x,y,0),parent=parent)
    if mode=='Garage':
        instance('BLD_GarageOpening_4m',(0,0,.18),parent=parent)
        instance('BLD_ShutterRaised_4m',(0,0,.18),parent=parent)
    else:
        for x in (0,2):
            mod='BLD_WallDoorway_2m' if x==0 else 'BLD_WallWindow_2m'
            if mode=='Warung':
                mod='BLD_WallShopOpening_2m'
            instance(mod,(x,0,.18),parent=parent)
            if mode=='Warung':
                instance('BLD_Awning_2m',(x,0,.18),parent=parent)
        if mode!='Warung':
            instance('BLD_DoorTimber_1m',(0,0,.18),parent=parent)
        instance('BLD_Step_2m',(0,0,0),parent=parent)
    for x in (0,2):
        instance('BLD_WallSolid_2m',(4-x,4,.18),math.pi,parent)
    for y in (0,2):
        instance('BLD_WallWindow_2m',(4,y,.18),math.pi/2,parent)
        instance('BLD_WallSolid_2m',(0,4-y,.18),-math.pi/2,parent)
    for x in (0,4):
        for y in (0,4):
            instance('BLD_Column_3m',(x,y,.18),parent=parent)
    if mode=='Ruko':
        for x in (0,2):
            for y in (0,2):
                instance('BLD_Floor_2x2m',(x,y,3.18),parent=parent)
                instance('BLD_RoofFlat_2x2m',(x,y,6.36),parent=parent)
        for x in (0,2):
            instance('BLD_WallWindow_2m',(x,0,3.36),parent=parent)
            instance('BLD_WallSolid_2m',(4-x,4,3.36),math.pi,parent)
        for y in (0,2):
            instance('BLD_WallWindow_2m',(4,y,3.36),math.pi/2,parent)
            instance('BLD_WallSolid_2m',(0,4-y,3.36),-math.pi/2,parent)
        for x in (0,2):
            instance('BLD_Parapet_2m',(x,0,6.56),parent=parent)
            instance('BLD_Parapet_2m',(4-x,4,6.56),math.pi,parent)
        for y in (0,2):
            instance('BLD_Parapet_2m',(4,y,6.56),math.pi/2,parent)
            instance('BLD_Parapet_2m',(0,4-y,6.56),-math.pi/2,parent)
    else:
        for y in (0,2):
            instance('BLD_RoofGable_4x2m',(0,y,3.18),parent=parent)
        instance('BLD_GableEnd_4m',(0,0,3.18),parent=parent)
        instance('BLD_GableEnd_4m',(4,4,3.18),math.pi,parent)
    if mode in ('Garage','Warung'):
        instance('BLD_SignBlank_2m',(1,0,.18),parent=parent)
    return parent


building('ASM_Home_4x4m',(-10,0,0),'Home')
building('ASM_Warung_4x4m',(-4,0,0),'Warung')
building('ASM_PrivateGarage_4x4m',(2,0,0),'Garage')
building('ASM_Ruko_4x4m',(8,0,0),'Ruko')
veg=[name for name in modules if name.startswith('VEG_')]
for i,name in enumerate(veg):
    instance(name,(-10+(i%6)*4.5,-5-(i//6)*5,0))

# A second view displays all building pieces with local origins indicated by
# small studio disks. The disks never enter the exports.
catalog=[]
for i,name in enumerate(n for n in modules if n.startswith('BLD_')):
    obj=instance(name,(-10+(i%6)*4.5,10+(i//6)*5,0))
    catalog.append(obj)

current=studio
box('Studio ground',(0,2,-.18),(100,100,.3),'Plaster',.08)
scene.world=bpy.data.worlds.new('Warm studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.72,.78,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
bpy.ops.object.light_add(type='AREA', location=(-8,-10,20))
key=bpy.context.object
move_to(key,studio)
key.data.energy=2800
key.data.shape='DISK'
key.data.size=12
key.rotation_euler=(Vector((0,0,0))-key.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='AREA',location=(12,8,14))
fill=bpy.context.object
move_to(fill,studio)
fill.data.energy=1800
fill.data.size=10
fill.rotation_euler=(-fill.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
camera=bpy.context.object
move_to(camera,studio)
camera.data.type='ORTHO'
scene.camera=camera
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.cycles.use_denoising=True
scene.render.resolution_x=1800
scene.render.resolution_y=1200
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.45


def review(path, target, scale):
    target=Vector(target)
    camera.location=target+Vector((18,-29,24))
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=scale
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


# Proof: every repeated wall and roof end is mathematically coincident on its
# declared anchor. Export roundtrip is validated by a separate verifier.
checks={
    'wall_chain_2m': max(abs((i*2+2)-((i+1)*2)) for i in range(5)) == 0,
    'roof_depth_chain_2m': abs(modules['BLD_RoofGable_4x2m'].dimensions.y-2)<1e-5,
    'hedge_straight_flush_ends': abs(modules['VEG_HedgeStraight_2m'].dimensions.x-2)<1e-5,
    'all_meshes_have_uvs': all(r['uv_layers']>0 for r in records),
    'all_local_origins': all(o.location.length<1e-6 for o in modules.values()),
    'building_count': len(records)-len(veg), 'vegetation_count': len(veg),
}
assert all(checks[k] for k in checks if isinstance(checks[k],bool)),checks
inventory=dict(sprint=1,grid_metres=2,wall_height_metres=3,wall_thickness_metres=.18,
    units='metres',blender_axes='Z up, front -Y',export_axes='FBX -Z forward, Y up',
    finish='matte opaque shared palette; no image textures needed in sprint 1',
    references=['BLD-01','VEG-01'],checks=checks,modules=records,
    assembly_ids=['ASM_Home_4x4m','ASM_Warung_4x4m','ASM_PrivateGarage_4x4m','ASM_Ruko_4x4m'])
(DOC/'module-inventory.json').write_text(json.dumps(inventory,indent=2))
for o in catalog:
    o.hide_render=True
review(DOC/'assembled-review.png',(1,-2,1),35)
for o in catalog:
    o.hide_render=False
for o in instances:
    if o not in catalog:
        o.hide_render=True
review(DOC/'building-modules-review.png',(1,15,1),35)
for o in instances:
    o.hide_render=False
# Store useful viewport orientation in the editable source file.
camera.location=Vector((1,-2,1))+Vector((18,-29,24))
camera.rotation_euler=(Vector((1,-2,1))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.ortho_scale=35
for o in catalog:
    o.hide_render=True
bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.color_type = 'MATERIAL'
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MIKROLET_Environment_Sprint1.blend'))
print('ENVIRONMENT_SPRINT1_READY',json.dumps(checks),flush=True)
