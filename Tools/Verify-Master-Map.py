"""Validate the exported static master map with Blender 4.2, independently."""
import bpy
import json
from pathlib import Path
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
folder=root/'SourceAssets/World/Prepared/MasterMap-v1'
docs=root/'Documentation/MasterMap-v1'
layout=json.loads((docs/'layout.json').read_text())
checks=layout['checks']
assert checks['districts']==10 and checks['bays']==13
assert checks['road_graph_connected'] and checks['all_bays_reachable']
assert checks['all_district_accesses_on_roads']
assert not checks['building_road_conflicts']
assert checks['asphalt_nonmanifold_edges']==0
assert checks['vegetation_road_clearance_passed']
assert len(set(v['module'] for v in layout['vegetation']))==12
assert all(b['passenger_bay_clearance_metres']>=.25 for b in layout['buildings'])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(folder/'MIKROLET_MasterMap_400m.fbx'),use_image_search=True)
objects=list(bpy.context.scene.objects)
meshes=[o for o in objects if o.type=='MESH']
assert not any(o.type in ('CAMERA','LIGHT','FONT') for o in objects)
districts=[o for o in objects if o.name.startswith('DISTRICT_')]
assert len(districts)==10,len(districts)
assert all(bpy.data.objects.get(b['id']) is not None for b in layout['stops'])
assert all(bpy.data.objects.get(a['id']) is not None for a in layout['anchors'])
points=[obj.matrix_world@Vector(c) for obj in meshes for c in obj.bound_box]
lo=[min(p[i] for p in points) for i in range(3)]
hi=[max(p[i] for p in points) for i in range(3)]
assert abs((hi[0]-lo[0])-400)<.01,(lo,hi)
assert abs((hi[1]-lo[1])-400)<.01,(lo,hi)
vehicle=bpy.data.objects['VEH01_ScaleReference_at_Spawn']
vp=[o.matrix_world@Vector(c) for o in vehicle.children if o.type=='MESH' for c in o.bound_box]
vehicle_length=max(p.y for p in vp)-min(p.y for p in vp)
assert abs(vehicle_length-3.6)<.01,vehicle_length
assert bpy.data.objects.get('ROAD_Unified_Asphalt') is not None
assert bpy.data.objects.get('WALK_Unified_Sidewalks') is not None
triangles=0
textures={}
for obj in meshes:
    obj.data.calc_loop_triangles()
    triangles+=len(obj.data.loop_triangles)
    assert all(m is not None for m in obj.data.materials),obj.name
    for material in obj.data.materials:
        if material.use_nodes:
            for node in material.node_tree.nodes:
                if node.type=='TEX_IMAGE' and node.image:
                    image=node.image
                    assert image.packed_file or Path(bpy.path.abspath(image.filepath)).exists(),image.filepath
                    assert max(image.size)<=1024,(image.name,list(image.size))
                    textures[image.name]=list(image.size)
assert textures,'Vehicle texture was not recovered from FBX'
report=dict(result='passed',method='Full static FBX reimport in a fresh Blender scene',
            district_roots=len(districts),passenger_bays=13,imported_mesh_objects=len(meshes),
            placed_triangles=triangles,map_bounds_min=lo,map_bounds_max=hi,
            map_width_metres=hi[0]-lo[0],map_depth_metres=hi[1]-lo[1],
            vehicle_reference_length_metres=vehicle_length,
            recovered_textures=textures,
            graph_checks=checks,
            limitations=['No Unity browser drive test, traffic AI or gameplay integration in this Blender map increment.'])
(docs/'fbx-validation.json').write_text(json.dumps(report,indent=2))
print('MASTER_MAP_FBX_VALIDATED',len(meshes),triangles,flush=True)
