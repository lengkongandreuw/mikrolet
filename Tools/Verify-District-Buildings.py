"""Verify module FBX roundtrips and reference-building placement in map v2."""
import bpy
import json
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'Documentation/District-Buildings'
OUT=ROOT/'SourceAssets/World/Prepared/District-Buildings'
inventory=json.loads((DOC/'module-inventory.json').read_text())
results=[]
for record in inventory['modules']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(OUT/'FBX'/(record['id']+'.fbx')),use_image_search=False)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(meshes)==1,(record['id'],len(meshes))
    obj=meshes[0];obj.data.calc_loop_triangles()
    assert len(obj.data.loop_triangles)==record['triangles'],record['id']
    assert obj.matrix_world.translation.length<.001,record['id']
    assert len(obj.data.uv_layers)>0,record['id']
    assert all(len(p.vertices)==3 and p.area>1e-10 for p in obj.data.polygons),record['id']
    points=[obj.matrix_world@v.co for v in obj.data.vertices]
    lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
    error=max(abs(record[key][i]-v) for key,values in [('bounds_min',lo),('bounds_max',hi)] for i,v in enumerate(values))
    assert error<.001,(record['id'],error)
    results.append(dict(id=record['id'],passed=True,triangles=record['triangles'],max_bounds_error_metres=error))
assert len(results)==43
report=dict(result='passed',module_count=len(results),reference_families=inventory['references'],
            method='FBX export/reimport in fresh Blender scenes',modules=results)
(DOC/'fbx-validation.json').write_text(json.dumps(report,indent=2))
print('DISTRICT_MODULES_VALIDATED',len(results),flush=True)

# Verify that placement actually exists in the editable map, not just in JSON.
mapdoc=ROOT/'Documentation/MasterMap-v2'
mapout=ROOT/'SourceAssets/World/Prepared/MasterMap-v2'
layout=json.loads((mapdoc/'layout.json').read_text())
baseline=json.loads((ROOT/'Documentation/MasterMap-v1/layout.json').read_text())
checks=layout['checks']
assert checks['buildings']==52 and checks['upgraded_existing_buildings']==47
assert not checks['building_road_conflicts'] and not checks['building_pair_overlaps']
for key in ('roads','stops','anchors'):assert layout[key]==baseline[key],key
bpy.ops.wm.open_mainfile(filepath=str(mapout/'MIKROLET_MasterMap_400m.blend'))
references=set();instances=0
for item in layout['buildings']:
    parent=bpy.data.objects[item['parent_name']]
    assert len(parent.children)>0,item['id']
    if item.get('kit_source')=='District-Buildings':
        assert parent.get('building_style')==item['style'],item['id']
        references.update(item['references'])
        assert any(o.get('source_module','').startswith('DK_') for o in parent.children),item['id']
for obj in bpy.context.scene.objects:
    if obj.get('source_module','').startswith('DK_') and obj.parent:
        instances+=1
assert references=={'BLD-02','BLD-03','BLD-04','BLD-05','BLD-06'},references
assert instances>100

# Independently import the whole static map and check scale and key anchors.
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(mapout/'MIKROLET_MasterMap_400m.fbx'),use_image_search=True)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len([o for o in bpy.context.scene.objects if o.name.startswith('DISTRICT_')])==10
for anchor in layout['anchors']:assert bpy.data.objects.get(anchor['id']) is not None,anchor['id']
for item in layout['buildings']:assert bpy.data.objects.get(item['parent_name']) is not None,item['id']
points=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
assert abs(hi[0]-lo[0]-400)<.01 and abs(hi[1]-lo[1]-400)<.01,(lo,hi)
vehicle=bpy.data.objects['VEH01_ScaleReference_at_Spawn']
points=[o.matrix_world@Vector(c) for o in vehicle.children if o.type=='MESH' for c in o.bound_box]
length=max(p.y for p in points)-min(p.y for p in points)
assert abs(length-3.6)<.01,length
triangles=0
for obj in meshes:
    obj.data.calc_loop_triangles();triangles+=len(obj.data.loop_triangles)
    assert all(m is not None for m in obj.data.materials),obj.name
report=dict(result='passed',method='Editable Blender placement inspection plus whole-map FBX reimport',
    new_modules=43,reference_families=sorted(references),upgraded_existing_buildings=47,new_buildings=2,
    total_buildings=52,placed_district_module_instances=instances,exported_mesh_objects=len(meshes),
    placed_triangles=triangles,world_dimensions_metres=[hi[i]-lo[i] for i in range(3)],
    vehicle_length_metres=length,roads_bays_anchors_preserved=True,placement_checks=checks,
    limitations=['Static model validation only; no Unity/browser or interior navigation test.'])
(mapdoc/'fbx-validation.json').write_text(json.dumps(report,indent=2))
print('DISTRICT_BUILDINGS_MAP_VALIDATED',instances,len(meshes),triangles,flush=True)
