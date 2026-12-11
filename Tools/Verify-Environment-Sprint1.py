"""Blender FBX roundtrip validation for the environment increment.

Run in a separate background Blender process; does not edit source models.
"""
import bpy
import json
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
folder = root / 'SourceAssets/World/Prepared/Environment-Sprint1'
docs = root / 'Documentation/Environment-Sprint1'
inventory = json.loads((docs / 'module-inventory.json').read_text())
results = []
for expected in inventory['modules']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = folder / 'FBX' / (expected['id'] + '.fbx')
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False)
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    assert len(objects) == 1, (path.name, 'expected one mesh')
    obj = objects[0]
    mesh = obj.data
    mesh.calc_loop_triangles()
    points = [obj.matrix_world @ v.co for v in mesh.vertices]
    lo = [min(p[i] for p in points) for i in range(3)]
    hi = [max(p[i] for p in points) for i in range(3)]
    error = max(abs(v - expected[key][i])
                for key, values in [('bounds_min', lo), ('bounds_max', hi)]
                for i, v in enumerate(values))
    assert error < .001, (path.name, 'bounds mismatch', error)
    assert obj.matrix_world.translation.length < .001, (path.name, 'pivot moved')
    assert len(mesh.loop_triangles) == expected['triangles'], (path.name, 'triangles changed')
    assert len(mesh.uv_layers) > 0, (path.name, 'missing UV')
    assert all(len(p.vertices) == 3 for p in mesh.polygons), (path.name, 'not triangulated')
    assert all(p.area > 1e-10 for p in mesh.polygons), (path.name, 'degenerate face')
    assert all(m is not None for m in mesh.materials), (path.name, 'missing material')
    results.append(dict(id=expected['id'], triangles=len(mesh.loop_triangles),
                        max_bounds_error_metres=error, pivot_error_metres=obj.matrix_world.translation.length,
                        uv_layers=len(mesh.uv_layers), passed=True))
bpy.ops.wm.open_mainfile(filepath=str(folder / 'MIKROLET_Environment_Sprint1.blend'))
assert bpy.context.scene.unit_settings.scale_length == 1
for expected in inventory['modules']:
    obj = bpy.data.objects[expected['id']]
    obj.data.calc_loop_triangles()
    assert len(obj.data.loop_triangles) == expected['triangles'], (obj.name, 'blend/export mismatch')
for name in inventory['assembly_ids']:
    parent = bpy.data.objects[name]
    assert parent.type == 'EMPTY' and len(parent.children) > 0, (name, 'missing assembly')
    for child in parent.children:
        source = bpy.data.objects[child['source_module']]
        assert child.data == source.data, (child.name, 'not a linked module')
report = dict(result='passed', method='Blender 4.2 FBX export/reimport in fresh scene per module',
              source_blend_validated=True, linked_assemblies_validated=len(inventory['assembly_ids']),
              module_count=len(results), total_triangles=sum(r['triangles'] for r in results),
              snap_checks=inventory['checks'], modules=results,
              limitations=['No Unity prefab/collider/LOD or browser performance certification in sprint 1.'])
(docs / 'fbx-validation.json').write_text(json.dumps(report, indent=2))
print('ENVIRONMENT_FBX_VALIDATED', len(results), flush=True)
