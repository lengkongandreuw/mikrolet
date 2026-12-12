"""Repair UVs in an existing v3 source without regenerating placements."""
import bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
file=ROOT/'SourceAssets/World/Prepared/MasterMap-v3/MIKROLET_MasterMap_400m_v3.blend'
bpy.ops.wm.open_mainfile(filepath=str(file));bpy.context.preferences.filepaths.save_version=0
col=bpy.data.collections['14_World_Completion_v3']
for mesh in {o.data for o in col.objects if o.type=='MESH'}:
    if mesh.uv_layers:continue
    uv=mesh.uv_layers.new(name='UVMap')
    for face in mesh.polygons:
        axis=max(range(3),key=lambda i:abs(face.normal[i]));axes=[i for i in range(3) if i!=axis]
        for loop in face.loop_indices:
            v=mesh.vertices[mesh.loops[loop].vertex_index].co;uv.data[loop].uv=(v[axes[0]],v[axes[1]])
bpy.ops.object.select_all(action='DESELECT')
for o in col.objects:o.select_set(True)
bpy.context.view_layer.objects.active=bpy.data.objects['MIKROLET_WorldCompletion_v3']
bpy.ops.export_scene.fbx(filepath=str(ROOT/'Assets/_Mikrolet/Art/Environment/WorldCompletion/WorldCompletion.fbx'),
    use_selection=True,object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False,
    mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,add_leaf_bones=False,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP')
bpy.ops.object.select_all(action='DESELECT');bpy.ops.wm.save_as_mainfile(filepath=str(file))
print('WORLD_COMPLETION_UVS_FINALIZED',flush=True)
