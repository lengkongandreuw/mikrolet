"""Validate saved Blender geometry and round-trip each assembled FBX."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/World/Prepared/Fuel-Stations'
DOC=ROOT/'Documentation/Fuel-Stations'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'MIKROLET_Fuel_Stations.blend'))
modules=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('FUEL_')]
assert len(modules)==21,len(modules)
records=[]
for obj in modules:
    mesh=obj.data;mesh.calc_loop_triangles()
    assert mesh.uv_layers,obj.name
    assert all(math.isfinite(c) for v in mesh.vertices for c in v.co),obj.name
    assert all(p.area>1e-10 for p in mesh.polygons),obj.name
    assert len(mesh.loop_triangles)<=6000,obj.name
    assert obj.location.length<1e-6 and all(abs(s-1)<1e-6 for s in obj.scale),obj.name
    assert obj.get('reference_id')=='FUEL-01',obj.name
    assert (OUT/'FBX'/f'{obj.name}.fbx').exists(),obj.name
    records.append(dict(id=obj.name,triangles=len(mesh.loop_triangles),vertices=len(mesh.vertices),uv=True))
assembly_records=[]
for path in sorted((OUT/'Assemblies').glob('*.fbx')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert meshes,path
    points=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    size=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
    assert max(size)<35 and min(size)>1,path
    for o in meshes:assert len(o.data.uv_layers)>0,o.name
    assembly_records.append(dict(file=path.name,mesh_count=len(meshes),dimensions_metres=size))
assert len(assembly_records)==3
report=dict(result='passed',module_count=len(records),total_library_triangles=sum(r['triangles'] for r in records),
            maximum_module_triangles=max(r['triangles'] for r in records),modules=records,fbx_roundtrip=assembly_records,
            checks=['finite vertices','positive face area','UV per module','unit scale / local origin',
                    'maximum 6000 triangles per module','all individual exports exist','three assembly FBX imports'])
(DOC/'validation.json').write_text(json.dumps(report,indent=2))
print('FUEL_KIT_VALIDATION_PASSED',report['total_library_triangles'],flush=True)
