"""Run with Blender 4.2 --background --factory-startup --python this_file.py."""
import bpy
import json
from pathlib import Path
from mathutils import Vector, Matrix

project = Path(__file__).resolve().parents[1]
source = project / 'SourceAssets/Vehicles/UserDrop-2026-12-10'
prepared = project / 'SourceAssets/Vehicles/Prepared/VEH-01'
assets = project / 'Assets/_Mikrolet/Art/Vehicles/VEH01'
prepared.mkdir(parents=True, exist_ok=True)
assets.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(source / 'microlet_1.fbx'), use_image_search=True)
original = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
bpy.context.view_layer.objects.active = original
original.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
original.data.calc_loop_triangles()
source_triangles = len(original.data.loop_triangles)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.separate(type='LOOSE')
bpy.ops.object.mode_set(mode='OBJECT')
parts = [o for o in bpy.context.scene.objects if o.type == 'MESH']

def extent(obj):
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    return lo,hi

wheel_parts, rear_parts, roof_parts, body_parts = [],[],[],[]
for obj in parts:
    lo,hi = extent(obj)
    if len(obj.data.vertices)>250 and hi.z<0.22 and (hi.y-lo.y)<0.1:
        wheel_parts.append(obj)
    elif lo.x>0.4 and hi.z<0.2 and hi.y-lo.y>0.4:
        rear_parts.append(obj)
    elif lo.z>0.5 and hi.x-lo.x>0.3:
        roof_parts.append(obj)
    else: body_parts.append(obj)
assert len(wheel_parts)==4, f'Expected 4 disconnected wheel components, got {len(wheel_parts)}'
assert len(rear_parts)==1 and len(roof_parts)==1

bpy.ops.object.select_all(action='DESELECT')
for obj in body_parts: obj.select_set(True)
bpy.context.view_layer.objects.active = max(body_parts,key=lambda o:len(o.data.vertices))
bpy.ops.object.join()
body=bpy.context.object
body.name='Body_Atlas'
rear_parts[0].name='RearBumper_Stock'
roof_parts[0].name='Roof_Stock'
vehicle_parts=[body]+rear_parts+roof_parts+wheel_parts
root=bpy.data.objects.new('MikroletVisual_VEH01',None)
bpy.context.collection.objects.link(root)
for obj in vehicle_parts:
    # Source front is -X and source up is +Z. Canonical Blender front is -Y.
    for vertex in obj.data.vertices:
        p=vertex.co.copy()
        vertex.co=Vector((-p.y,p.x,max(0,p.z)))*3.6
    obj.data.update()
    if obj in wheel_parts:
        lo,hi=extent(obj)
        center=(lo+hi)/2
        obj.data.transform(Matrix.Translation(-center))
        obj.location=center
        obj.name='Wheel_'+('F' if center.y<0 else 'R')+('L' if center.x<0 else 'R')
    obj.parent=root

for name,location in {
    'FrontReference':(0,-1.8,0.4),'RearReference':(0,1.8,0.4),
    'FrontBumper_Anchor':(0,-1.76,0.48),'RearBumper_Anchor':(0,1.76,0.48),
    'Roof_Anchor':(0,0,2.11),'SideSkirtL_Anchor':(-0.83,0,0.42),'SideSkirtR_Anchor':(0.83,0,0.42)
}.items():
    anchor=bpy.data.objects.new(name,None)
    bpy.context.collection.objects.link(anchor)
    anchor.parent=root
    anchor.location=location

triangles=0
for obj in vehicle_parts:
    obj.data.calc_loop_triangles()
    triangles+=len(obj.data.loop_triangles)
assert triangles==source_triangles, 'Geometry must be preserved exactly during loose-part separation'
for image in bpy.data.images:
    if image.source=='FILE': image.pack()
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.scene.unit_settings.scale_length=1
bpy.ops.wm.save_as_mainfile(filepath=str(prepared/'Mikrolet_VEH01.blend'))
bpy.ops.object.select_all(action='DESELECT')
root.select_set(True)
for obj in root.children: obj.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.fbx(filepath=str(assets/'Mikrolet_VEH01.fbx'),use_selection=True,
    object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',use_mesh_modifiers=True,
    mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,add_leaf_bones=False,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP',embed_textures=False)
report={'source':'microlet_1.fbx','sourceTriangles':source_triangles,'preparedTriangles':triangles,
    'canonicalBlenderForward':'-Y','canonicalBlenderUp':'+Z','targetLengthMeters':3.6,
    'materialSlots':1,'parts':[], 'notes':[
        'Disconnected wheel components separated without changing triangles or UVs.',
        'Rear bumper and roof separated as existing loose parts.',
        'Front bumper remains part of the body; anchor is provided for subsequent modular work.',
        'No alternate wheel or bumper variants produced by this integration task.'
    ]}
for obj in vehicle_parts:
    lo,hi=extent(obj)
    report['parts'].append({'name':obj.name,'triangles':len(obj.data.loop_triangles),
        'origin':list(obj.location),'min':list(lo),'max':list(hi)})
(project/'Documentation/phase2-preparation.json').write_text(json.dumps(report,indent=2))
print('MIKROLET_VEH01_PREPARED',triangles,flush=True)
