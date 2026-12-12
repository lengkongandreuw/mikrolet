"""Mirror validated Unity placements into a new editable full-map Blender file."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'Documentation/RemainingAssets'
report=json.loads((DOC/'placements.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'SourceAssets/World/Prepared/MasterMap-v3/MIKROLET_MasterMap_400m_v3.blend'))
bpy.context.preferences.filepaths.save_version=0;scene=bpy.context.scene
col=bpy.data.collections.new('15_Previously_Unused_Assets');scene.collection.children.link(col)
root=bpy.data.objects.new('Previously_Unused_Assets',None);col.objects.link(root)
def clone_tree(old,parent):
    o=old.copy();o.name='PLACED_'+old.name;col.objects.link(o);o.parent=parent
    o.location=old.location.copy();o.rotation_euler=old.rotation_euler.copy();o.scale=old.scale.copy()
    o.hide_viewport=False;o.hide_render=False;o.hide_set(False)
    for child in old.children:clone_tree(child,o)
    return o
sources={}
for file,scene_name in [('TRF_Traffic_Fleet.blend','TRF_Fleet_Asset'),('TRF_Hatchback.blend','TRF_Hatchback_Asset')]:
    path=ROOT/'SourceAssets/Vehicles/Prepared/Traffic'/file
    with bpy.data.libraries.load(str(path),link=False) as (s,d):
        # Loading objects preserves hierarchy, without depending on an authoring scene name.
        names=tuple(n for n in s.objects if n.startswith('TRF_'));d.objects=list(names)
    # Append may rename objects already present from the fleet's review snapshots.
    sources[file]={name:o for name,o in zip(names,d.objects) if o}
with bpy.data.libraries.load(str(ROOT/'SourceAssets/World/Prepared/RemainingAssets/MIKROLET_Remaining_Modules.blend'),link=False) as (s,d):
    d.collections=[n for n in s.collections if n.startswith('ASM_')]
assemblies={c.name:c for c in d.collections}
for p in report['placements']:
    asset=p['asset']
    if p['category']=='vehicle':
        pool=sources['TRF_Hatchback.blend' if 'Hatchback' in asset else 'TRF_Traffic_Fleet.blend']
        source=next((o for n,o in pool.items() if n==asset),None)
        assert source is not None,asset
    else:source=next(o for o in assemblies[asset].objects if o.parent is None)
    obj=clone_tree(source,root);obj.name='PLACED_'+asset
    u=p['position'];obj.location=(-u[0],-u[2],u[1]);obj.rotation_euler.z=-math.radians(p['yaw'])
    obj['placement_id']=p['id'];obj['category']=p['category'];obj['district']=p['district']
    # Calibration empties are useful only during interchange, not in the map review.
    for child in list(obj.children_recursive):
        if 'CAL_' in child.name:bpy.data.objects.remove(child,do_unlink=True)
bpy.context.view_layer.update()
validation=[]
for p in report['placements']:
    o=bpy.data.objects['PLACED_'+p['asset']]
    pts=[m.matrix_world@Vector(v) for m in o.children_recursive if m.type=='MESH' for v in m.bound_box]
    lo=[min(v[i] for v in pts) for i in range(3)];hi=[max(v[i] for v in pts) for i in range(3)]
    center=[(lo[i]+hi[i])/2 for i in range(3)];size=[hi[i]-lo[i] for i in range(3)]
    expected=[-p['center'][0],-p['center'][2],p['center'][1]];expected_size=[p['size'][0],p['size'][2],p['size'][1]]
    error=max(abs(a-b) for a,b in zip(center+size,expected+expected_size))
    validation.append(dict(asset=p['asset'],max_bounds_error_metres=error))
    assert error<.03,(p['asset'],center,size,expected,expected_size,error)
(DOC/'blender-placement-validation.json').write_text(json.dumps(dict(result='passed',placements=validation),indent=2))
for image in bpy.data.images:
    if image.source=='FILE' and image.size[0] and not image.packed_file:
        try:image.pack()
        except RuntimeError:pass
scene.camera.location=(310,-430,420);scene.camera.rotation_euler=(Vector((0,0,0))-scene.camera.location).to_track_quat('-Z','Y').to_euler();scene.camera.data.ortho_scale=620
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SourceAssets/World/Prepared/MasterMap-v3/MIKROLET_MasterMap_AllAssets.blend'))
print('ALL_ASSETS_MIRRORED_AND_VALIDATED',flush=True)
for name,pos,target,scale,w,h in [('map-diorama.png',(310,-430,420),(0,0,0),620,1800,1350),
    ('terminal-parking.png',(-28,-57,48),(-81,-6,0),94,1400,1000),
    ('market-loading.png',(-32,-185,46),(-85,-130,0),100,1400,1000),
    ('civic-parking.png',(198,65,47),(132,107,0),90,1400,1000),
    ('shopping-parking.png',(193,-61,42),(123,0,0),90,1400,1000),
    ('workshop-kiosk.png',(36,-165,22),(8,-134,1),35,1200,900)]:
    scene.camera.location=pos;scene.camera.rotation_euler=(Vector(target)-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale=scale;scene.render.resolution_x=w;scene.render.resolution_y=h
    scene.cycles.samples=12;scene.render.filepath=str(DOC/name);bpy.ops.render.render(write_still=True)
