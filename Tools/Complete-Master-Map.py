"""Blender authoring: additive, deterministic MasterMap-v3 environment completion.
Keeps v2 and gameplay anchors intact; exports only additions for safe Unity merge.
"""
import bpy, bmesh, math, json, random, hashlib, importlib.util
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/World/Prepared/MasterMap-v3'
DOC=ROOT/'Documentation/MasterMap-v3'
UNITY=ROOT/'Assets/_Mikrolet/Art/Environment/WorldCompletion'
for p in (OUT,DOC,UNITY):p.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('kit',ROOT/'Tools/Build-District-Buildings.py')
kit=importlib.util.module_from_spec(spec);spec.loader.exec_module(kit)
layout=json.loads((ROOT/'Documentation/MasterMap-v2/layout.json').read_text())
baseline=json.loads(json.dumps(layout));random.seed(73129)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'SourceAssets/World/Prepared/MasterMap-v2/MIKROLET_MasterMap_400m.blend'))
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
col=bpy.data.collections.new('14_World_Completion_v3');scene.collection.children.link(col)
root=bpy.data.objects.new('MIKROLET_WorldCompletion_v3',None);col.objects.link(root)
lib=bpy.data.collections['99_SOURCE_LIBRARY — hidden, shared geometry']
modules={o.name:o for o in lib.objects if o.type=='MESH'}
added=[];plants=[];props=[];colliders=[];reserved=[]

def children(p):
    return [o for o in p.children_recursive if o.type=='MESH']

def bounds(p):
    objects=children(p) if p.type!='MESH' else [p]
    points=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
    return [min(v.x for v in points),max(v.x for v in points),min(v.y for v in points),max(v.y for v in points)]

def overlap(a,b,pad=0):
    return a[0]<b[1]+pad and a[1]>b[0]-pad and a[2]<b[3]+pad and a[3]>b[2]-pad

def distance(p,a,b):
    p,a,b=Vector(p),Vector(a),Vector(b);d=b-a
    return (p-(a+d*max(0,min(1,(p-a).dot(d)/d.length_squared)))).length

segments=[(a,b,r['width']/2) for r in layout['roads'] for a,b in
          zip(r['points'],r['points'][1:]+([r['points'][0]] if r['closed'] else []))]
for bay in layout['stops']:
    t=Vector((math.cos(bay['angle']),math.sin(bay['angle'])));c=Vector(bay['center'])
    segments.append((c-t*10,c+t*10,bay['width']/2+3))

def rect_segment_distance(rect,a,b):
    x1,x2,y1,y2=rect;a,b=Vector(a),Vector(b);d=b-a;lo,hi=0.,1.
    for p,q in ((-d.x,a.x-x1),(d.x,x2-a.x),(-d.y,a.y-y1),(d.y,y2-a.y)):
        if abs(p)<1e-10:
            if q<0:break
        else:
            t=q/p
            if p<0:lo=max(lo,t)
            else:hi=min(hi,t)
    else:
        if lo<=hi:return 0.
    def point(p):return math.hypot(max(x1-p.x,0,p.x-x2),max(y1-p.y,0,p.y-y2))
    return min(point(a),point(b),*(distance(p,a,b) for p in ((x1,y1),(x1,y2),(x2,y1),(x2,y2))))

def clearance(rect):return min(rect_segment_distance(rect,a,b)-w for a,b,w in segments)

# Preserve play areas, delivery approach, courts, parks and building access.
keepouts=[[-94,-68,-19,-1],[-94,-68,-149,-129],[-150,-122,-32,-9],
          [-119,-89,103,149],[55,73,-11,21],[9,55,-12,33],
          [112,128,-20,22],[112,152,93,117],[9,47,-98,-80],[38,57,-144,-125]]
for a in layout['anchors']:
    if not a['id'].startswith('BAY'):
        x,y=a['position'][:2];r=9 if 'Workshop' in a['id'] else 7
        keepouts.append([x-r,x+r,y-r,y+r])
for b in layout['buildings']:
    reserved.append(b['world_bounds_xy'])
    if b['kind']=='Garage':
        x,y=b['position'][:2];keepouts.append([x-2,x+b['width']+2,y-10,y])
for o in bpy.data.collections['11_Shared_Vegetation'].objects:
    if o.type=='MESH':reserved.append(bounds(o))

def clear(rect,pad=1):
    return clearance(rect)>2 and not any(overlap(rect,r,pad) for r in reserved+keepouts)

def parent(name,pos,angle=0):
    p=bpy.data.objects.new(name,None);col.objects.link(p);p.parent=root;p.location=pos;p.rotation_euler.z=angle
    return p

def box_record(name,center,size,angle=0):
    colliders.append(dict(name=name,center=list(center),size=list(size),rotation=angle))

def material(name,rgb):
    m=bpy.data.materials.new('V3_'+name);m.use_nodes=True
    def lin(v):v/=255;return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    m.diffuse_color=tuple(lin(c) for c in rgb)+(1,)
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=m.diffuse_color
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.85
    return m

palettes=[material(n,c) for n,c in [('Terracotta',(169,95,74)),('Sage',(137,165,135)),
          ('Butter',(226,196,135)),('Chalk',(222,218,201)),('Teal',(78,129,132))]]
kit._MATS={n:m for n,m in zip(('Rust','Mint','Ochre','Plaster','Navy'),palettes)}
# Props use existing matte materials, modeled in Blender rather than Unity primitives.
for n in ('Wood','Steel','Stone','Leaf','White','BlueRoof','Glass'):
    kit._MATS[n]=bpy.data.materials.get('DK_'+n) or palettes[3]
kit._LIB=lib

def new_module(name,b):
    o=b.finish('V3_'+name,'MAP-01','World-completion street furnishing')
    modules[o.name]=o
    return o.name

b=kit.Builder()
for y in (-.22,.22):
    for z in (.42,.50):b.box((0,y,z),(1.8,.12,.06),'Wood',.008)
for x in (-.65,.65):
    b.box((x,0,.23),(.08,.5,.46),'Steel',.008)
    b.box((x,.27,.74),(.06,.06,.55),'Steel',.004)
for z in (.66,.82):b.box((0,.29,z),(1.8,.06,.12),'Wood',.008)
bench=new_module('ParkBench',b)
b=kit.Builder();b.cylinder((0,0,2.7),.055,5.4,'Steel',10)
b.box((0,-.42,5.35),(.13,.9,.10),'Steel',.01);b.box((0,-.77,5.27),(.32,.48,.10),'White',.01)
b.box((0,0,.12),(.40,.40,.24),'Stone',.015)
lamp=new_module('StreetLamp',b)
b=kit.Builder();b.cylinder((0,0,.43),.25,.86,'Steel',12)
b.cylinder((0,0,.89),.29,.08,'Navy',12);b.box((0,-.258,.67),(.29,.03,.16),'Glass',.004)
binmod=new_module('StreetBin',b)

# Load all three fuel grades, preserving kit sources and assembly-local coordinates.
fuelpath=ROOT/'SourceAssets/World/Prepared/Fuel-Stations/MIKROLET_Fuel_Stations.blend'
with bpy.data.libraries.load(str(fuelpath),link=False) as (src,dst):
    dst.collections=[n for n in src.collections if n.startswith('ASM_Fuel_')]
fuelcols={c.name:c for c in dst.collections}
for c in fuelcols.values():
    # Loaded assemblies are kept outside the scene, copied only when placed.
    pass

def fuel(grade,positions):
    source=fuelcols['ASM_Fuel_'+grade]
    srcroot=next(o for o in source.objects if o.type=='EMPTY')
    if grade=='Small':positions+= [(x,y) for x in range(-148,-54,6) for y in range(-152,-70,6)]
    if grade=='Retail':positions+= [(x,y) for x in range(-18,76,8) for y in range(76,160,8)]
    for x,y in positions:
        p=parent('V3_Fuel_'+grade,(x,y,.06))
        for s in source.objects:
            if s.type!='MESH':continue
            o=bpy.data.objects.new('V3_Fuel_'+s.name,s.data);col.objects.link(o);o.parent=p
            # Unlinked library objects do not have evaluated matrix_local values.
            o.location=s.location.copy();o.rotation_euler=s.rotation_euler.copy();o.scale=s.scale.copy()
            o['source_module']=s.get('module_id',s.name)
        bpy.context.view_layer.update();rect=bounds(p)
        if clear(rect,.5):
            reserved.append(rect);rec=dict(id=p.name,grade=grade,position=[x,y,.06],world_bounds_xy=rect)
            added.append(dict(rec,district='support',style='Fuel'+grade,kind='Fuel',width=rect[1]-rect[0],depth=rect[3]-rect[2],floors=1))
            for o in children(p):
                mod=o.get('source_module','')
                if any(n in mod for n in ('Dispenser','BottleRack','Shop_','KioskShell','CanopyColumn','PricePylon','AirWater','Extinguisher','SandBucket','Bollard')):
                    if 'Shop_' in mod:
                        c=o.matrix_world@Vector((0,0,1.7));box_record('V3 fuel store',c,[6,4,3.2]);continue
                    if 'KioskShell' in mod:
                        for cx,cy,sx,sy in ((0,1.12,2.9,.16),(-1.4,0,.16,2.4),(1.4,0,.16,2.4)):
                            c=o.matrix_world@Vector((cx,cy,1.32));box_record('V3 fuel kiosk wall',c,[sx,sy,2.45])
                        continue
                    rr=bounds(o);zz=[(o.matrix_world@Vector(v)).z for v in o.bound_box]
                    box_record(o.name,[(rr[0]+rr[1])/2,(rr[2]+rr[3])/2,(min(zz)+max(zz))/2],[rr[1]-rr[0],rr[3]-rr[2],max(zz)-min(zz)])
            return
        for o in children(p):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.objects.remove(p,do_unlink=True)
    raise RuntimeError('No clear parcel for fuel grade '+grade)

fuel('Large',[(-80,16.5),(60,-151),(57,-150),(-68,-76),(63,-77)])
fuel('Small',[(-148,-79),(-146,-82),(-68,-78),(-66,-151),(66,-77)])
fuel('Retail',[(65,114),(-11,121),(74,123),(-145,25),(-12,-25)])

specs={1:(8,['ModernRetail','VernacularShop'],[(8,4,1),(6,4,1),(4,4,1)]),
       2:(10,['VernacularShop','MarketDry','CornerShop'],[(8,4,1),(6,4,1),(4,4,2)]),
       3:(5,['PublicSchool','EliteAcademic'],[(12,4,1),(8,4,1),(4,4,2)]),
       4:(14,['VernacularHome','VernacularShop'],[(8,4,1),(6,4,1),(4,4,2)]),
       5:(7,['ModernOffice','ModernRetail'],[(8,8,3),(8,4,2),(4,4,2)]),
       6:(7,['ModernRetail','ModernCafe'],[(8,4,2),(6,4,1),(4,4,2)]),
       7:(7,['ModernHotel','VernacularHome','ModernCafe'],[(8,4,3),(6,4,2),(4,4,1)]),
       8:(7,['VernacularShop','ModernRetail'],[(8,4,1),(6,4,2),(4,4,1)]),
       9:(3,['VernacularHome'],[(6,4,1),(4,4,1)]),
       10:(3,['VernacularShop','ModernCafe'],[(6,4,1),(4,4,1)])}
tint_cache={}
def tint(p,index):
    for o in children(p):
        if not any(m and m.name.startswith(('DK_Ochre','DK_Plaster','DK_BlueRoof')) for m in o.data.materials):continue
        key=(o.data.name,index%5)
        if key not in tint_cache:
            data=o.data.copy()
            for i,m in enumerate(data.materials):
                if m and m.name.startswith(('DK_Ochre','DK_Plaster')):data.materials[i]=palettes[index%5]
                elif m and m.name.startswith('DK_BlueRoof'):data.materials[i]=palettes[(index+3)%5]
            tint_cache[key]=data
        o.data=tint_cache[key]

for district in layout['districts']:
    n=district['id'];goal,styles,sizes=specs[n];x1,x2,y1,y2=district['bounds'];count=0
    candidates=[(x,y) for x in range(math.ceil(x1+4),math.floor(x2-3),4) for y in range(math.ceil(y1+4),math.floor(y2-3),4)]
    random.shuffle(candidates)
    # Favor street frontage over filling the middle of established courts.
    candidates.sort(key=lambda p:abs(min(distance(p,a,b)-w for a,b,w in segments)-13))
    for x,y in candidates:
        if count>=goal:break
        for w,d,floors in sizes:
            accepted=False
            style=styles[count%len(styles)]
            for angle in (0,math.pi,math.pi/2,-math.pi/2):
                # Cheap prefilter before assembling detailed geometry.
                rr=[x-w/2-2,x+w/2+2,y-d/2-2,y+d/2+2] if angle in (0,math.pi) else [x-d/2-2,x+d/2+2,y-w/2-2,y+w/2+2]
                if not clear(rr,.8):continue
                origin=Vector((x,y,0))-Matrix.Rotation(angle,3,'Z')@Vector((w/2,d/2,0))
                p=parent('V3_D%02d_%02d_%s'%(n,count+1,style),origin,angle)
                kit.assemble(p,col,modules,style,w,d,floors);bpy.context.view_layer.update();rect=bounds(p)
                if rect[0]<x1+1 or rect[1]>x2-1 or rect[2]<y1+1 or rect[3]>y2-1 or not clear(rect,1.2):
                    for o in children(p):bpy.data.objects.remove(o,do_unlink=True)
                    bpy.data.objects.remove(p,do_unlink=True);continue
                tint(p,n+count);p['district']=n;p['style']=style;p['reference_kit']='District-Buildings'
                rec=dict(id=p.name,district=n,style=style,kind=style,position=list(origin),width=w,depth=d,floors=floors,
                         rotation_radians=angle,world_bounds_xy=rect,road_clearance_metres=clearance(rect))
                added.append(rec);reserved.append(rect)
                c=p.matrix_world@Vector((w/2,d/2,floors*3.18/2))
                # Open market pavilions retain passage; solid buildings get body box.
                if not style.startswith('Market'):box_record(p.name,c,[w,d,floors*3.18],angle)
                else:
                    for o in children(p):
                        if 'Truss' in o.get('source_module',''):
                            for xx in (0,4):
                                cc=o.matrix_world@Vector((xx,0,1.5));box_record('V3 market post',cc,[.32,.32,3])
                count+=1;accepted=True;break
            if accepted:break
    print('DISTRICT_ADDITIONS',n,count,flush=True)

# Planting zones form avenues, boundary hedges and clusters, not a uniform scatter.
veg={n:o for n,o in modules.items() if n.startswith('VEG_') and '.' not in n}
plant_counts={n:0 for n in veg};occupied=[]
for v in layout['vegetation']:
    occupied.append((v['position'][0],v['position'][1],1.6))

def plant(name,x,y,scale=1):
    src=veg[name];radius=max(math.hypot(v.co.x,v.co.y) for v in src.data.vertices)*scale
    rect=[x-radius,x+radius,y-radius,y+radius]
    if min(distance((x,y),a,b)-w for a,b,w in segments)<radius+1.4:return False
    if any(overlap(rect,r,.5) for r in reserved+keepouts):return False
    if any(math.hypot(x-a,y-b)<(radius+r)*.75+.2 for a,b,r in occupied):return False
    if not(-194<x-radius and x+radius<194 and -186<y-radius and y+radius<194):return False
    # Keep the waterfront water polygon untouched.
    if x>85 and y<-145:return False
    o=bpy.data.objects.new('V3_'+name,src.data);col.objects.link(o);o.parent=root
    o.location=(x,y,.05);o.scale=(scale,)*3;o.rotation_euler.z=random.uniform(0,math.tau)
    o['source_module']=name;plants.append(dict(module=name,position=[x,y,.05],scale=scale,radius=radius))
    occupied.append((x,y,radius));plant_counts[name]+=1
    if name.startswith(('VEG_Tree','VEG_Palm')):box_record('V3 tree trunk',[x,y,1.45*scale],[.48*scale,.48*scale,2.8*scale])
    return True

# Deliberate street tree bands, with full crown clearance from roads and stops.
trees=['VEG_TreeBroad','VEG_TreeRound','VEG_TreeSlender','VEG_PalmShort','VEG_PalmTall']
for i,(a,b,w) in enumerate(segments[:sum(len(r['points']) if r['closed'] else len(r['points'])-1 for r in layout['roads'])]):
    a,b=Vector(a),Vector(b);delta=b-a
    if delta.length<9:continue
    tangent=delta.normalized();normal=Vector((-tangent.y,tangent.x))
    for step in range(6,int(delta.length),13):
        for sign in (-1,1):
            p=a+tangent*step+normal*sign*(w+7)
            plant(trees[(i+step//13)%len(trees)],p.x,p.y,random.uniform(.85,1.12))

# Pocket gardens around each district, including every planned vegetation module.
for district in layout['districts']:
    x1,x2,y1,y2=district['bounds']
    for i in range(260):
        x,y=random.uniform(x1+2,x2-2),random.uniform(y1+2,y2-2)
        names=list(veg)
        name=names[i%len(names)]
        plant(name,x,y,random.uniform(.8,1.15))
for x in range(-184,185,9):
    for y in (-187,187):plant('VEG_TreeBroad',x,y,.9)
for y in range(-162,175,8):plant('VEG_TreeSlender',-188,y,.9)

# Detail props at safe road setbacks, spaced to avoid clutter and passenger bays.
def prop(name,x,y,angle=0):
    if min(distance((x,y),a,b)-w for a,b,w in segments)<1.5:return
    rect=[x-.9,x+.9,y-.6,y+.6]
    if any(overlap(rect,r,.4) for r in reserved+keepouts):return
    if any(math.hypot(x-a,y-b)<r+1 for a,b,r in occupied):return
    o=kit.put(name,(x,y,.06),modules,col,root,angle);props.append(dict(module=name,position=[x,y,.06]))
    if name==lamp:box_record('V3 lamp post',[x,y,2.76],[.22,.22,5.4])

for a,b,w in segments[:35]:
    a,b=Vector(a),Vector(b);delta=b-a
    if delta.length<12:continue
    t=delta.normalized();normal=Vector((-t.y,t.x))
    for step in range(10,int(delta.length),24):
        p=a+t*step+normal*(w+3.3);prop(lamp,p.x,p.y,math.atan2(t.y,t.x))
for district in layout['districts']:
    x1,x2,y1,y2=district['bounds']
    for i in range(18):
        x,y=random.uniform(x1+4,x2-4),random.uniform(y1+4,y2-4)
        prop(bench if i%3 else binmod,x,y)

# Export calibration anchors independent of importer orientation.
for a in baseline['anchors'][:3]:parent('V3_'+a['id'],a['position'])
bpy.context.view_layer.update()
assert all(plant_counts.values()),plant_counts
assert len(added)>=35,len(added)
assert len(plants)>=250,len(plants)
assert len({b['district'] for b in added if isinstance(b['district'],int)})==10
allnew=[o for o in col.objects if o.type=='MESH']
for mesh in {o.data for o in allnew}:
    if mesh.uv_layers:continue
    uv=mesh.uv_layers.new(name='UVMap')
    for face in mesh.polygons:
        axis=max(range(3),key=lambda i:abs(face.normal[i]));axes=[i for i in range(3) if i!=axis]
        for loop in face.loop_indices:
            v=mesh.vertices[mesh.loops[loop].vertex_index].co;uv.data[loop].uv=(v[axes[0]],v[axes[1]])
for o in allnew:o.data.calc_loop_triangles()
triangles=sum(len(o.data.loop_triangles) for o in allnew)
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()
checks=dict(result='passed',existing_buildings=52,new_buildings=len(added),total_buildings=52+len(added),
    existing_vegetation=len(baseline['vegetation']),new_vegetation=len(plants),total_vegetation=len(baseline['vegetation'])+len(plants),
    vegetation_variants=plant_counts,props=len(props),new_triangles=triangles,
    roads_unchanged=digest(layout['roads'])==digest(baseline['roads']),
    stops_unchanged=digest(layout['stops'])==digest(baseline['stops']),anchors_unchanged=digest(layout['anchors'])==digest(baseline['anchors']),
    fuel_grades=[b['grade'] for b in added if 'grade' in b])
layout.update(version=3,new_buildings=added,new_vegetation=plants,new_props=props,completion_checks=checks)
(DOC/'layout.json').write_text(json.dumps(layout,indent=2))
materials=[]
used={m.name:m for o in allnew for m in o.data.materials if m}
for n,m in used.items():
    def srgb(c):return c*12.92 if c<=.0031308 else 1.055*c**(1/2.4)-.055
    rgba=[srgb(c) for c in m.diffuse_color[:3]]+[1]
    materials.append(dict(name=n,color=rgba))
manifest=dict(mapId='MasterMap-v3',materialColorSpace='sRGB',materials=materials,colliders=colliders,anchors=baseline['anchors'][:3],checks=checks)
(UNITY/'WorldCompletion.json').write_text(json.dumps(manifest,indent=2))
(DOC/'validation.json').write_text(json.dumps(checks,indent=2))
bpy.ops.object.select_all(action='DESELECT')
for o in col.objects:o.select_set(True)
bpy.context.view_layer.objects.active=root
bpy.ops.export_scene.fbx(filepath=str(UNITY/'WorldCompletion.fbx'),use_selection=True,object_types={'MESH','EMPTY'},
    axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,
    bake_anim=False,add_leaf_bones=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP')
bpy.ops.object.select_all(action='DESELECT')
scene.camera.location=(310,-430,420);scene.camera.rotation_euler=(Vector((0,0,0))-scene.camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera.data.ortho_scale=620
bpy.data.collections['REVIEW_ONLY_Labels'].hide_render=True
scene.render.resolution_x=1800;scene.render.resolution_y=1350;scene.cycles.samples=12
scene.render.filepath=str(DOC/'map-diorama.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MIKROLET_MasterMap_400m_v3.blend'))
print('WORLD_COMPLETION_READY',json.dumps(checks),flush=True)
bpy.ops.render.render(write_still=True)
for name,pos,target,scale in [('terminal-detail.png',(-25,-65,62),(-80,4,0),115),
    ('residential-detail.png',(85,45,72),(26,118,0),132),('civic-detail.png',(200,72,70),(133,131,0),115),
    ('workshop-detail.png',(110,-205,70),(25,-122,0),145)]:
    scene.camera.location=pos;scene.camera.rotation_euler=(Vector(target)-scene.camera.location).to_track_quat('-Z','Y').to_euler()
    scene.camera.data.ortho_scale=scale;scene.render.resolution_x=1400;scene.render.resolution_y=1000
    scene.render.filepath=str(DOC/name);bpy.ops.render.render(write_still=True)
scene.camera.location=(0,0,600);scene.camera.rotation_euler=(0,0,0);scene.camera.rotation_euler=(Vector((0,0,0))-scene.camera.location).to_track_quat('-Z','Y').to_euler()
scene.camera.data.ortho_scale=430;scene.render.resolution_x=1800;scene.render.resolution_y=1800
scene.render.filepath=str(DOC/'map-topdown.png');bpy.ops.render.render(write_still=True)
