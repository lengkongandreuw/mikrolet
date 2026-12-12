"""Migrate v3 library transforms to explicit local TRS; retain other authored work."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'Documentation/MasterMap-v3'
file=ROOT/'SourceAssets/World/Prepared/MasterMap-v3/MIKROLET_MasterMap_400m_v3.blend'
bpy.ops.wm.open_mainfile(filepath=str(file));bpy.context.preferences.filepaths.save_version=0
col=bpy.data.collections['14_World_Completion_v3'];root=bpy.data.objects['MIKROLET_WorldCompletion_v3']
layout=json.loads((DOC/'layout.json').read_text());mpath=ROOT/'Assets/_Mikrolet/Art/Environment/WorldCompletion/WorldCompletion.json'
manifest=json.loads(mpath.read_text())
with bpy.data.libraries.load(str(ROOT/'SourceAssets/World/Prepared/Fuel-Stations/MIKROLET_Fuel_Stations.blend'),link=False) as (src,dst):
    dst.collections=[n for n in src.collections if n.startswith('ASM_Fuel_')]
sources={c.name:c for c in dst.collections}
def bounds(p):
    objs=[p] if p.type=='MESH' else [o for o in p.children_recursive if o.type=='MESH']
    points=[o.matrix_world@Vector(v) for o in objs for v in o.bound_box]
    return [min(v.x for v in points),max(v.x for v in points),min(v.y for v in points),max(v.y for v in points)]
def overlap(a,b,pad=0):return a[0]<b[1]+pad and a[1]>b[0]-pad and a[2]<b[3]+pad and a[3]>b[2]-pad
def box(name,center,size):manifest['colliders'].append(dict(name=name,center=list(center),size=list(size),rotation=0))
manifest['colliders']=[c for c in manifest['colliders'] if not c['name'].startswith(('V3_Fuel_','V3 fuel'))]
fuelrects=[]
for b in layout['new_buildings']:
    if 'grade' not in b:continue
    p=bpy.data.objects[b['id']]
    for o in list(p.children):bpy.data.objects.remove(o,do_unlink=True)
    if b['grade']=='Large':p.location=(-80,16.5,.06);b['position']=list(p.location)
    for s in sources['ASM_Fuel_'+b['grade']].objects:
        if s.type!='MESH':continue
        o=bpy.data.objects.new('V3_Fuel_'+s.name,s.data);col.objects.link(o);o.parent=p
        o.location=s.location.copy();o.rotation_euler=s.rotation_euler.copy();o.scale=s.scale.copy()
        o['source_module']=s.get('module_id',s.name)
    bpy.context.view_layer.update();rect=bounds(p);b['world_bounds_xy']=rect;b['width']=rect[1]-rect[0];b['depth']=rect[3]-rect[2];fuelrects.append(rect)
    for o in p.children:
        name=o.get('source_module','')
        if 'Shop_' in name:box('V3 fuel store',o.matrix_world@Vector((0,0,1.7)),[6,4,3.2]);continue
        if 'KioskShell' in name:
            for x,y,w,d in ((0,1.12,2.9,.16),(-1.4,0,.16,2.4),(1.4,0,.16,2.4)):
                box('V3 fuel kiosk wall',o.matrix_world@Vector((x,y,1.32)),[w,d,2.45])
            continue
        if any(k in name for k in ('Dispenser','BottleRack','CanopyColumn','PricePylon','AirWater','Extinguisher','SandBucket','Bollard')):
            rr=bounds(o);zz=[(o.matrix_world@Vector(v)).z for v in o.bound_box]
            box(o.name,[(rr[0]+rr[1])/2,(rr[2]+rr[3])/2,(min(zz)+max(zz))/2],[rr[1]-rr[0],rr[3]-rr[2],max(zz)-min(zz)])
removed=[]
for b in list(layout['new_buildings']):
    if 'grade' in b:continue
    if any(overlap(b['world_bounds_xy'],r,.25) for r in fuelrects):
        p=bpy.data.objects[b['id']]
        for o in list(p.children_recursive):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.objects.remove(p,do_unlink=True);layout['new_buildings'].remove(b);removed.append(b['id'])
manifest['colliders']=[c for c in manifest['colliders'] if c['name'] not in removed]
deletedplants=[]
for o in list(col.objects):
    if not o.get('source_module','').startswith('VEG_'):continue
    r=bounds(o)
    if any(overlap(r,b,.8) for b in fuelrects):
        pos=list(o.location);deletedplants.append(pos);bpy.data.objects.remove(o,do_unlink=True)
layout['new_vegetation']=[v for v in layout['new_vegetation'] if not any(sum((a-b)**2 for a,b in zip(v['position'],p))<1e-5 for p in deletedplants)]
manifest['colliders']=[c for c in manifest['colliders'] if not(c['name']=='V3 tree trunk' and any(math.hypot(c['center'][0]-p[0],c['center'][1]-p[1])<.001 for p in deletedplants))]
for o in list(col.objects):
    if o.get('source_module','').startswith('V3_') and any(overlap(bounds(o),r,.4) for r in fuelrects):
        pos=list(o.location);name=o.get('source_module');bpy.data.objects.remove(o,do_unlink=True)
        layout['new_props']=[v for v in layout['new_props'] if not(v['module']==name and math.hypot(v['position'][0]-pos[0],v['position'][1]-pos[1])<.001)]
checks=layout['completion_checks'];checks['new_buildings']=len(layout['new_buildings']);checks['total_buildings']=52+len(layout['new_buildings'])
checks['new_vegetation']=len(layout['new_vegetation']);checks['total_vegetation']=123+len(layout['new_vegetation']);checks['props']=len(layout['new_props'])
checks['vegetation_variants']={name:sum(v['module']==name for v in layout['new_vegetation']) for name in checks['vegetation_variants']}
checks['new_triangles']=0
for o in col.objects:
    if o.type=='MESH':o.data.calc_loop_triangles();checks['new_triangles']+=len(o.data.loop_triangles)
manifest['checks']=checks
# Rebuild material table after library reloading gives fuel materials fresh names.
used={m.name:m for o in col.objects if o.type=='MESH' for m in o.data.materials if m}
def srgb(c):return c*12.92 if c<=.0031308 else 1.055*c**(1/2.4)-.055
manifest['materials']=[dict(name=n,color=[srgb(c) for c in m.diffuse_color[:3]]+[1]) for n,m in used.items()]
manifest['materialColorSpace']='sRGB'
(DOC/'layout.json').write_text(json.dumps(layout,indent=2));(DOC/'validation.json').write_text(json.dumps(checks,indent=2));mpath.write_text(json.dumps(manifest,indent=2))
bpy.ops.object.select_all(action='DESELECT')
for o in col.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.fbx(filepath=str(mpath.with_suffix('.fbx')),use_selection=True,object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',
    use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,add_leaf_bones=False,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP')
bpy.ops.object.select_all(action='DESELECT');bpy.ops.wm.save_as_mainfile(filepath=str(file))
print('FUEL_PLACEMENT_REPAIRED',json.dumps(dict(removed_buildings=removed,removed_plants=len(deletedplants),counts=checks)),flush=True)
scene=bpy.context.scene
for name,pos,target,scale,w,h in [('map-diorama.png',(310,-430,420),(0,0,0),620,1800,1350),
    ('terminal-detail.png',(-25,-65,62),(-80,4,0),115,1400,1000),('map-topdown.png',(0,0,600),(0,0,0),430,1800,1800)]:
    scene.camera.location=pos;scene.camera.rotation_euler=(Vector(target)-scene.camera.location).to_track_quat('-Z','Y').to_euler();scene.camera.data.ortho_scale=scale
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.filepath=str(DOC/name);bpy.ops.render.render(write_still=True)
