import bpy
import json
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
source = root / 'SourceAssets/Vehicles/UserDrop-2026-12-10'
out = root / 'Logs/VehicleInspection'
out.mkdir(parents=True, exist_ok=True)
report = []

def bounds(points):
    return {'min': [min(p[i] for p in points) for i in range(3)],
            'max': [max(p[i] for p in points) for i in range(3)]}

for idx, file in enumerate(sorted(source.glob('*.fbx'))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(file), use_image_search=True)
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    item = {'file': file.name, 'objects': [], 'images': [], 'triangles': 0, 'vertices': 0}
    all_points = []
    for obj in objects:
        mesh = obj.data
        mesh.calc_loop_triangles()
        points = [obj.matrix_world @ v.co for v in mesh.vertices]
        all_points.extend(points)
        adjacency = [[] for _ in mesh.vertices]
        for edge in mesh.edges:
            a,b = edge.vertices
            adjacency[a].append(b)
            adjacency[b].append(a)
        seen = set()
        components = []
        for v in range(len(mesh.vertices)):
            if v in seen: continue
            stack = [v]
            seen.add(v)
            group = []
            while stack:
                cur = stack.pop()
                group.append(cur)
                for other in adjacency[cur]:
                    if other not in seen: seen.add(other); stack.append(other)
            components.append({'vertices': len(group), 'bounds': bounds([points[i] for i in group])})
        components.sort(key=lambda c:c['vertices'], reverse=True)
        item['objects'].append({'name':obj.name,'vertices':len(mesh.vertices),'triangles':len(mesh.loop_triangles),
            'materials':[m.name if m else None for m in mesh.materials], 'has_uv':len(mesh.uv_layers)>0,
            'bounds':bounds(points),'components':components,'transform_scale':list(obj.scale)})
        item['triangles'] += len(mesh.loop_triangles)
        item['vertices'] += len(mesh.vertices)
    for image in bpy.data.images:
        if image.name in ('Render Result','Viewer Node'): continue
        image_path = Path(bpy.path.abspath(image.filepath))
        item['images'].append({'name':image.name,'file':str(image_path),'exists':image_path.exists(),'size':list(image.size),'packed':bool(image.packed_file)})
    item['bounds'] = bounds(all_points)
    lo,hi = Vector(item['bounds']['min']),Vector(item['bounds']['max'])
    item['dimensions'] = list(hi-lo)
    report.append(item)
    # Inspection renders share a normalized bounding box and neutral lighting.
    center = (lo+hi)/2
    span = max(hi-lo)
    for obj in objects:
        world = obj.matrix_world.copy()
        world.translation -= center
        obj.matrix_world = world
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 750
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (0.5,0.55,0.6,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.7
    bpy.ops.object.camera_add(location=(span*1.1, -span*1.4, span*0.85))
    camera = bpy.context.object
    camera.rotation_euler = (-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = span*1.4
    scene.camera = camera
    bpy.ops.object.light_add(type='AREA',location=(span,-span,span*2))
    bpy.context.object.data.energy = 800 * span * span
    bpy.context.object.data.shape = 'DISK'
    bpy.context.object.data.size = span*2
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(out / f'candidate-{idx}.png')
    bpy.ops.render.render(write_still=True)
    item['preview'] = scene.render.filepath
    print('MODEL_INSPECTED', file.name, item['triangles'], item['dimensions'], flush=True)
    (out/'inspection.json').write_text(json.dumps(report,indent=2))
print('INSPECTION_COMPLETE',str(out/'inspection.json'),flush=True)
