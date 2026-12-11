"""Replace temporary architecture with reference-built modular buildings.

Reads MasterMap-v1 without overwriting it; writes an editable MasterMap-v2,
static FBX, placement provenance, full-map and district close-up renders.
"""
import bpy
import bmesh
import math
import json
import hashlib
import importlib.util
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/World/Prepared/MasterMap-v2'
DOC=ROOT/'Documentation/MasterMap-v2'
for p in (OUT,DOC):p.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('district_kit',ROOT/'Tools/Build-District-Buildings.py')
kit=importlib.util.module_from_spec(spec);spec.loader.exec_module(kit)
layout=json.loads((ROOT/'Documentation/MasterMap-v1/layout.json').read_text())
baseline=json.loads(json.dumps(layout))
source=ROOT/'SourceAssets/World/Prepared/MasterMap-v1/MIKROLET_MasterMap_400m.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
world=bpy.data.objects['MIKROLET_MasterMap_400m']
library=bpy.data.collections.get('99_SOURCE_LIBRARY — hidden, shared geometry')
assert library
kitfile=ROOT/'SourceAssets/World/Prepared/District-Buildings/MIKROLET_District_Buildings.blend'
with bpy.data.libraries.load(str(kitfile),link=False) as (src,dst):
    dst.objects=[n for n in src.objects if n.startswith('DK_') and '.' not in n]
modules={o.name:o for o in dst.objects}
assert len(modules)>=43,len(modules)
for obj in modules.values():library.objects.link(obj)
for name in ('BLD_Floor_2x2m','BLD_GableEnd_4m','BLD_WallSolid_2m','BLD_Column_3m'):
    modules[name]=bpy.data.objects[name]


def descendants(parent):
    result=[]
    for child in parent.children:
        result.append(child);result.extend(descendants(child))
    return result


def style_for(item):
    district=item['district'];name=item['id'].lower()
    if item['kind']=='Garage':return None
    if district==2:return ('MarketDry' if item['position'][1]==-102 else 'MarketWet') if 'stall row' in name else 'VernacularShop'
    if district==3:return 'EliteAdmin' if 'administration' in name else 'PublicSchool'
    if district==4:
        if item['floors']>1:return 'CornerShop' if name.endswith(('1-1','1-5')) else 'VernacularShop'
        return 'VernacularHome'
    if district==5:return 'CivicHall' if 'civic hall' in name else 'ModernOffice'
    if district==6:return 'ModernCafe' if 'south frontage' in name else 'ModernRetail'
    if district==7:return 'VernacularHome' if 'guesthouse' in name else 'ModernHotel'
    if district in (8,'support'):return 'VernacularShop'
    if district==1:return 'ModernRetail'
    if district==10:return 'VernacularHome' if 'hall' in name else 'VernacularShop'
    return 'VernacularHome'


def reference_for(style):
    if style.startswith('Market') and style!='MarketCorner':return ['BLD-03']
    if style=='MarketCorner':return ['BLD-02','BLD-03']
    if style=='PublicSchool':return ['BLD-05']
    if style.startswith('Elite'):return ['BLD-06']
    if style=='CivicHall':return ['BLD-04','BLD-06']
    if style.startswith('Modern'):return ['BLD-04']
    return ['BLD-02']


replaced=[]
for item in layout['buildings']:
    style=style_for(item)
    if style is None:
        item['architecture_status']='existing garage kit retained'
        continue
    parent=bpy.data.objects[item['parent_name']]
    col=parent.users_collection[0]
    for obj in reversed(descendants(parent)):bpy.data.objects.remove(obj,do_unlink=True)
    old_id=item['id']
    parent.name=old_id.replace(' proxy','')
    parent['kit_source']='District-Buildings'
    parent['building_style']=style
    parent['reference_ids']=json.dumps(reference_for(style))
    kit.assemble(parent,col,modules,style,item['width'],item['depth'],item['floors'])
    item.update(id=parent.name,parent_name=parent.name,style=style,
                architecture_status='reference-based modeled architecture, iteration 1',
                references=reference_for(style),kit_source='District-Buildings')
    replaced.append(dict(previous_id=old_id,id=parent.name,style=style,references=reference_for(style)))


def add_building(name,district,style,position,w,d,floors):
    district_root=next(o for o in bpy.data.objects if o.name.startswith(f'DISTRICT_{district:02}_'))
    col=district_root.users_collection[0]
    parent=bpy.data.objects.new(name,None);col.objects.link(parent)
    parent.parent=district_root;parent.location=position
    parent['kit_source']='District-Buildings';parent['building_style']=style
    parent['reference_ids']=json.dumps(reference_for(style))
    kit.assemble(parent,col,modules,style,w,d,floors)
    layout['buildings'].append(dict(id=name,parent_name=name,district=district,position=list(position),
        width=w,depth=d,floors=floors,rotation_radians=0,kind=style,style=style,
        architecture_status='reference-based modeled architecture, iteration 1',
        references=reference_for(style),kit_source='District-Buildings',new_in_v2=True))
    return parent


add_building('Elite academic wing',3,'EliteAcademic',(-82,126,0),16,8,3)
add_building('Market corner provisions',2,'MarketCorner',(-115,-145,0),8,8,2)

# Replace the old placeholder school gate, not the new architecture's columns.
school_root=next(o for o in bpy.data.objects if o.name.startswith('DISTRICT_03_'))
school_col=school_root.users_collection[0]
removed_gate=0
for obj in list(school_col.objects):
    if obj.parent==school_root and obj.get('source_module') in ('BLD_Column_3m','BLD_SignBlank_2m'):
        bpy.data.objects.remove(obj,do_unlink=True);removed_gate+=1
assert removed_gate==5,removed_gate
kit.put('DK_SCH_GateArch_6m',(-129,85,0),modules,school_col,school_root)
kit.put('DK_ELT_GatePortal_6m',(-82,118,0),modules,school_col,school_root)
for x in range(-160,-131,2):kit.put('DK_SCH_Fence_2m',(x,84,0),modules,school_col,school_root)
kit.put('DK_SCH_FlagPole_5m',(-131,104,0),modules,school_col,school_root)
kit.put('DK_SCH_NoticeBoard_2m',(-132,88,0),modules,school_col,school_root)

bpy.context.view_layer.update()


def bounds_of(parent):
    points=[obj.matrix_world@Vector(c) for obj in descendants(parent) if obj.type=='MESH' for c in obj.bound_box]
    return [min(v.x for v in points),max(v.x for v in points),min(v.y for v in points),max(v.y for v in points)]


def project(p,a,b):
    p,a,b=Vector(p),Vector(a),Vector(b);delta=b-a
    t=max(0,min(1,(p-a).dot(delta)/delta.length_squared))
    return (p-(a+t*delta)).length


def segment_rect_distance(a,b,rect):
    x1,x2,y1,y2=rect;a,b=Vector(a),Vector(b);delta=b-a;t0,t1=0.,1.
    for p,q in ((-delta.x,a.x-x1),(delta.x,x2-a.x),(-delta.y,a.y-y1),(delta.y,y2-a.y)):
        if abs(p)<1e-10:
            if q<0:break
        else:
            t=q/p
            if p<0:t0=max(t0,t)
            else:t1=min(t1,t)
    else:
        if t0<=t1:return 0.
    point_dist=lambda p:math.hypot(max(x1-p.x,0,p.x-x2),max(y1-p.y,0,p.y-y2))
    return min(point_dist(a),point_dist(b),*(project(p,a,b) for p in ((x1,y1),(x1,y2),(x2,y1),(x2,y2))))


def road_segments(r):
    pts=r['points'];return zip(pts,pts[1:]+([pts[0]] if r['closed'] else []))


def overlaps(a,b,padding=0):
    return min(a[1],b[1])-max(a[0],b[0])>padding and min(a[3],b[3])-max(a[2],b[2])>padding


errors=[]
for item in layout['buildings']:
    rect=bounds_of(bpy.data.objects[item['parent_name']]);item['world_bounds_xy']=rect
    item['road_clearance_metres']=min(segment_rect_distance(a,b,rect)-r['width']/2
        for r in layout['roads'] for a,b in road_segments(r))
    bay_clearance=float('inf')
    for bay in layout['stops']:
        center=Vector(bay['center']);t=Vector((math.cos(bay['angle']),math.sin(bay['angle'])))
        bay_clearance=min(bay_clearance,segment_rect_distance(center-t*7,center+t*7,rect)-bay['width']/2)
    item['passenger_bay_clearance_metres']=bay_clearance
    if min(item['road_clearance_metres'],bay_clearance)<.25:
        errors.append(dict(id=item['id'],road=item['road_clearance_metres'],bay=bay_clearance))
building_overlaps=[]
for i,a in enumerate(layout['buildings']):
    for b in layout['buildings'][i+1:]:
        if overlaps(a['world_bounds_xy'],b['world_bounds_xy'],.02):building_overlaps.append([a['id'],b['id']])

# Remove only vegetation whose expanded bounds meet the new architecture.
# Existing source assets remain untouched; all removed placements are recorded.
removed_plants=[]
vegetation=bpy.data.collections['11_Shared_Vegetation']
for obj in list(vegetation.objects):
    points=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    rect=[min(v.x for v in points),max(v.x for v in points),min(v.y for v in points),max(v.y for v in points)]
    conflict=next((b['id'] for b in layout['buildings'] if overlaps(rect,b['world_bounds_xy'])),None)
    if conflict:
        removed_plants.append(dict(module=obj.get('source_module'),position=list(obj.location),building=conflict))
        bpy.data.objects.remove(obj,do_unlink=True)
positions={tuple(round(v,4) for v in o.location) for o in vegetation.objects}
layout['vegetation']=[v for v in layout['vegetation'] if tuple(round(n,4) for n in v['position']) in positions]
for district in layout['districts']:
    styles=sorted(set(b.get('style','ExistingGarage') for b in layout['buildings'] if b['district']==district['id']))
    district['architecture_styles']=styles
    district['art_status']='reference-based district kit placed; detailed textures and production optimization pending'
    root=next(o for o in bpy.data.objects if o.name.startswith(f'DISTRICT_{district["id"]:02}_'))
    root['status']=district['art_status']

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


checks=layout['checks']
checks.update(buildings=len(layout['buildings']),vegetation_instances=len(layout['vegetation']),
    upgraded_existing_buildings=len(replaced),new_buildings=2,new_module_count=len(dst.objects),
    building_road_conflicts=errors,building_pair_overlaps=building_overlaps,
    removed_vegetation_for_architecture=len(removed_plants),
    road_layout_unchanged=digest(baseline['roads'])==digest(layout['roads']),
    passenger_bay_positions_unchanged=digest(baseline['stops'])==digest(layout['stops']),
    gameplay_anchors_unchanged=digest(baseline['anchors'])==digest(layout['anchors']))
layout.update(version=2,previous_version='MasterMap-v1',
    architecture_increment=dict(source_kit='District-Buildings',replaced=replaced,removed_plants=removed_plants),
    limitations=['Static Blender map; Unity gameplay, colliders, NPC and save remain unwired.',
                'Reference-based architecture iteration, not a claim of completed interiors or texture polish.',
                'Clock/cafe/office/hotel adaptations use BLD-04 and BLD-06; no dedicated hotel reference was supplied.'])
(DOC/'layout.json').write_text(json.dumps(layout,indent=2))
print('DISTRICT_MAP_PLACEMENT_CHECKS',json.dumps(checks),flush=True)
assert not errors,errors
assert not building_overlaps,building_overlaps
assert checks['road_layout_unchanged'] and checks['passenger_bay_positions_unchanged'] and checks['gameplay_anchors_unchanged']

# Place the vehicle atlas beside the new map; keep it packed in the editable file.
for image in bpy.data.images:
    if image.source=='FILE' and image.size[0]>0:
        if max(image.size)>1024:image.scale(1024,1024)
        image.filepath_raw=str(OUT/'VEH01_Map_BaseColor.png');image.file_format='PNG';image.save();image.pack()

# Exclude only authoring-only library, overlays and the studio.
excluded=set()
for col in bpy.data.collections:
    if col.name.startswith(('99_SOURCE_LIBRARY','REVIEW_ONLY')):excluded.update(col.all_objects)
bpy.ops.object.select_all(action='DESELECT')
production=[o for o in scene.objects if o not in excluded and o.type in ('MESH','EMPTY')]
for obj in production:obj.select_set(True)
bpy.context.view_layer.objects.active=world
bpy.ops.export_scene.fbx(filepath=str(OUT/'MIKROLET_MasterMap_400m.fbx'),use_selection=True,
    object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False,
    mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,add_leaf_bones=False,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='RELATIVE',embed_textures=False)
bpy.ops.object.select_all(action='DESELECT')
camera=scene.camera
annotations=bpy.data.collections['REVIEW_ONLY_Labels']
scene.cycles.samples=16


def view(position,target,scale,width,height,name,labels=False):
    annotations.hide_render=not labels
    camera.location=position;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=scale;scene.render.resolution_x=width;scene.render.resolution_y=height
    scene.render.filepath=str(DOC/name)


view((310,-430,420),(0,0,0),620,1800,1350,'map-diorama.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MIKROLET_MasterMap_400m.blend'))
bpy.ops.render.render(write_still=True)
view((0,0,600),(0,0,0),430,1800,1800,'map-topdown.png',True);bpy.ops.render.render(write_still=True)
view((-65,-200,75),(-106,-119,0),135,1600,1100,'market-detail.png');bpy.ops.render.render(write_still=True)
view((-38,58,70),(-105,126,1),145,1600,1100,'school-detail.png');bpy.ops.render.render(write_still=True)
view((188,-62,60),(132,3,1),105,1600,1100,'shopping-detail.png');bpy.ops.render.render(write_still=True)
view((310,-430,420),(0,0,0),620,1800,1350,'map-diorama.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MIKROLET_MasterMap_400m.blend'))
print('REFERENCE_BUILDINGS_PLACED_IN_MASTER_MAP',len(replaced),len(layout['buildings']),flush=True)
