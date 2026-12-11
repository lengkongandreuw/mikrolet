"""Assemble MAP-01 from existing Blender kit meshes. Blender 4.2 background.

Output: editable .blend, full static FBX + vehicle atlas, layout/validation JSON,
and renders. No original asset or Unity gameplay scene is modified.
"""
import bpy
import bmesh
import json
import math
import random
import heapq
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'SourceAssets/World/Prepared/MasterMap-v1'
DOC = ROOT / 'Documentation/MasterMap-v1'
for p in (OUT, DOC):
    p.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1
random.seed(11073)

world = bpy.data.objects.new('MIKROLET_MasterMap_400m', None)
scene.collection.objects.link(world)
export_objects = [world]


def collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


infrastructure = collection('00_Ground_Roads_Water')
vegetation = collection('11_Shared_Vegetation')
markers = collection('12_Anchors_Bays_Interactions')
library = collection('99_SOURCE_LIBRARY — hidden, shared geometry')
annotations = collection('REVIEW_ONLY_Labels')
studio = collection('REVIEW_ONLY_Studio')
library.hide_render = True
library.hide_viewport = True
materials = {}


def mat(name, rgb):
    m = bpy.data.materials.new('MAP_' + name)
    def lin(x):
        x /= 255
        return x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4
    m.diffuse_color = tuple(lin(x) for x in rgb) + (1,)
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = m.diffuse_color
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .88
    materials[name] = m
    return m


for name, rgb in {
    'Grass': (161,179,127), 'Earth': (162,140,107), 'Asphalt': (91,101,106),
    'Sidewalk': (207,202,182), 'Paving': (219,210,188), 'LanePaint': (238,226,187),
    'BayBlue': (98,162,183), 'WorkshopAmber': (218,156,85), 'HomeLilac': (166,139,181),
    'Water': (117,175,182), 'Pitch': (122,151,114), 'Ink': (50,64,67),
    'White': (239,235,215), 'Court': (185,150,109), 'Garden': (148,169,113),
}.items():
    mat(name, rgb)


def link_obj(obj, col, parent=world, production=True):
    col.objects.link(obj)
    obj.parent = parent
    if production:
        export_objects.append(obj)
    elif col == annotations:
        obj.visible_shadow = False
    return obj


def mesh_obj(name, vertices, faces, material, col=infrastructure):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    obj = link_obj(bpy.data.objects.new(name, data), col)
    data.materials.append(materials[material])
    return obj


cube_meshes = {}


def box(name, center, size, material, col=infrastructure, rotation=0, production=True):
    # Meshes are shared for repeated markings/props of the same dimensions.
    key = (tuple(size), material)
    if key not in cube_meshes:
        x,y,z = (s/2 for s in size)
        verts = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
                 (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
        faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        data = bpy.data.meshes.new(name)
        data.from_pydata(verts, [], faces)
        data.materials.append(materials[material])
        cube_meshes[key] = data
    obj = link_obj(bpy.data.objects.new(name, cube_meshes[key]), col, production=production)
    obj.location = center
    obj.rotation_euler.z = rotation
    return obj


def extrude_polygon(name, outline, low, high, material):
    n = len(outline)
    vertices = [(x,y,z) for z in (low,high) for x,y in outline]
    faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh_obj(name, vertices, faces, material)


def rounded(points, cut=12, closed=False):
    pts = [Vector(p) for p in points]
    result = []
    for i,p in enumerate(pts):
        if not closed and i in (0,len(pts)-1):
            result.append(tuple(p))
            continue
        prev,nxt = pts[(i-1)%len(pts)],pts[(i+1)%len(pts)]
        d = min(cut,(prev-p).length*.4,(nxt-p).length*.4)
        a,b = p+(prev-p).normalized()*d,p+(nxt-p).normalized()*d
        for j in range(9):
            t=j/8
            q=(1-t)**2*a+2*(1-t)*t*p+t*t*b
            if not result or (q-Vector(result[-1])).length>.001:
                result.append(tuple(q))
    return result


roads = []


def road(name, points, width=10, closed=False, cut=0):
    points = rounded(points,cut,closed) if cut else points
    roads.append(dict(id=name,points=[list(p) for p in points],width=width,closed=closed))


ring = [(-150,-178),(35,-178),(72,-163),(112,-139),(151,-106),
        (173,-76),(178,-40),(178,150),(150,178),(-150,178),(-178,150),(-178,-150)]
road('Outer Ring Road',ring,12,True,24)
road('Merdeka Boulevard',[(-178,56),(178,56)],12)
road('Central Boulevard',[(-178,-44),(178,-44)],12)
road('Northern Bypass',[(-110,56),(-110,90),(-40,90),(-40,56)],10,False,12)
road('North Connector',[(-40,65),(-40,178)],10)
road('Terminal Link Road',[(-40,56),(-40,-178)],10)
road('Raya Utara / Selatan Avenue',[(91,178),(91,-44)],10)
road('Waterfront Road',[(91,-44),(91,-149),(72,-163)],9,False,12)
road('Residential Loop',[(-9,94),(70,94),(70,144),(-9,144)],7,True,9)
road('Residential North Entry',[(-9,125),(-9,178)],7)
road('Residential South Entry',[(70,110),(70,56)],7)
road('Residential Cross Street',[(-9,119),(70,119)],7)
road('Terminal Circulation',[(-103,-25),(-58,-25),(-58,30),(-103,30)],7,True,10)
road('Terminal Entry',[(-103,0),(-103,-44)],7)
road('Terminal Exit',[(-58,0),(-58,-44)],7)
road('Terminal North Link',[(-103,0),(-103,56)],7)
road('School Access',[(-126,56),(-126,83)],7)
road('Civic Access',[(132,56),(132,104)],7)
road('Shopping Access',[(115,-44),(115,1)],7)
road('Home Driveway',[(-136,-44),(-136,-16)],6)
road('Community Access',[(0,-44),(0,-27)],7)
road('Market Loop',[(-150,-153),(-62,-153),(-62,-77),(-150,-77)],8,True,10)
road('Market Entry',[(-130,-178),(-130,-153)],8)
road('Market East Access',[(-62,-90),(-40,-90)],8)
road('Workshop Loop',[(-17,-154),(65,-154),(65,-80),(-17,-80)],8,True,11)
road('Workshop West Entry',[(-40,-100),(-17,-100)],8)
road('Workshop South Entry',[(-17,-178),(-17,-130)],8)
road('Workshop East Exit',[(65,-130),(72,-163)],8)
road('Hotel Entrance',[(91,-102),(135,-102)],7)
road('Fuel Access',[(-178,-132),(-164,-132),(-164,-109),(-178,-109)],6,False,5)


def segments(r):
    pts = r['points']
    return list(zip(pts,pts[1:]+([pts[0]] if r['closed'] else [])))


def projection(p,a,b):
    p,a,b = Vector(p),Vector(a),Vector(b)
    d=b-a
    t=max(0,min(1,(p-a).dot(d)/d.length_squared))
    q=a+t*d
    return (p-q).length, tuple(q), t


def nearest(p):
    candidates=[]
    for r in roads:
        for a,b in segments(r):
            dist,q,t=projection(p,a,b)
            candidates.append((dist,r['id'],q,a,b,r['width']))
    return min(candidates,key=lambda c:c[0])


# Attach two southeast links to the sampled ring, whose corner is rounded.
for r in roads:
    if r['id'] in ('Waterfront Road','Workshop East Exit'):
        q=min((projection(r['points'][-1],a,b) for a,b in segments(roads[0])),key=lambda c:c[0])[1]
        r['points'][-1]=list(q)


coast=[(200,-55),(190,-92),(160,-133),(118,-168),(69,-193),(48,-200)]
land=[(-200,-200),(48,-200)]+list(reversed(coast[:-1]))+[(200,200),(-200,200)]
extrude_polygon('Land — 400m survey boundary',land,-3,0,'Grass')
extrude_polygon('Waterfront water',coast+[(200,-200)],-2,-.08,'Water')


def stroke(name, pts, width, closed, low=-.16, high=.045, material='Asphalt'):
    pts=[Vector(p) for p in pts]
    left,right=[],[]
    for i,p in enumerate(pts):
        if not closed and i==0:
            tangent=(pts[1]-p).normalized()
            n=Vector((-tangent.y,tangent.x)); offset=n*(width/2)
        elif not closed and i==len(pts)-1:
            tangent=(p-pts[i-1]).normalized()
            n=Vector((-tangent.y,tangent.x)); offset=n*(width/2)
        else:
            a=(p-pts[(i-1)%len(pts)]).normalized()
            b=(pts[(i+1)%len(pts)]-p).normalized()
            n1,n2=Vector((-a.y,a.x)),Vector((-b.y,b.x))
            m=(n1+n2).normalized()
            offset=m*(width/2/max(.3,m.dot(n1)))
        left.append(tuple(p+offset));right.append(tuple(p-offset))
    if not closed:
        return extrude_polygon(name,left+list(reversed(right)),low,high,material)
    n=len(pts)
    vertices=[(x,y,z) for z in (low,high) for side in (left,right) for x,y in side]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces += [(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                  (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)]
    return mesh_obj(name,vertices,faces,material)


def boolean(target,operand,operation):
    bpy.context.view_layer.objects.active=target
    mod=target.modifiers.new('Unified road junction','BOOLEAN')
    mod.operation=operation;mod.solver='EXACT';mod.object=operand
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if operand in export_objects:
        export_objects.remove(operand)
    bpy.data.objects.remove(operand,do_unlink=True)


stops=[]


def stop(num,name,point,road_id=None,side=1):
    # All bay centers are derived from actual road geometry, not hand-drawn gaps.
    rlist=[r for r in roads if r['id']==road_id] if road_id else roads
    candidates=[]
    for r in rlist:
        for a,b in segments(r):
            dist,q,t=projection(point,a,b)
            candidates.append((dist,r,q,a,b))
    _,r,q,a,b=min(candidates,key=lambda c:c[0])
    tangent=(Vector(b)-Vector(a)).normalized()
    normal=Vector((-tangent.y,tangent.x))*side
    center=Vector(q)+normal*(r['width']/2+1.5)
    angle=math.atan2(tangent.y,tangent.x)
    stops.append(dict(id=f'BAY-{num:02}',name=name,center=list(center),
                      road=r['id'],road_point=list(q),angle=angle,length=14,width=3.3))


stop(1,'Terminal Bay A',(-80,30),'Terminal Circulation',-1)
stop(2,'Terminal Bay B',(-80,-25),'Terminal Circulation',-1)
stop(3,'Market Passenger Bay',(-100,-178),'Outer Ring Road',1)
stop(4,'School Drop-off Bay',(-140,56),'Merdeka Boulevard',1)
stop(5,'North Residential Stop',(30,144),'Residential Loop',-1)
stop(6,'Kampung Community Stop',(40,94),'Residential Loop',-1)
stop(7,'Civic & Office Passenger Bay',(147,56),'Merdeka Boulevard',1)
stop(8,'Shopping Center Drop-off',(132,-44),'Central Boulevard',1)
stop(9,'Hotel Entrance Stop',(122,-102),'Hotel Entrance',1)
stop(10,'Waterfront Passenger Bay',(114,-140),'Outer Ring Road',1)
stop(11,'Workshop Roadside Bay',(20,-178),'Outer Ring Road',1)
stop(12,'Neighborhood Stop — Player Home',(-141,56),'Merdeka Boulevard',-1)
stop(13,'Town Center / Alun-alun Stop',(32,-44),'Central Boulevard',1)

asphalt=None
shoulder=None
for r in roads:
    obj=stroke(r['id'],r['points'],r['width'],r['closed'])
    if asphalt is None: asphalt=obj
    else: boolean(asphalt,obj,'UNION')
    obj=stroke('Walk '+r['id'],r['points'],r['width']+4,r['closed'],high=.12,material='Sidewalk')
    if shoulder is None: shoulder=obj
    else: boolean(shoulder,obj,'UNION')
for bay in stops:
    c=Vector(bay['center']);t=Vector((math.cos(bay['angle']),math.sin(bay['angle'])))
    pts=[tuple(c-t*7),tuple(c+t*7)]
    boolean(asphalt,stroke(bay['id'],pts,3.3,False),'UNION')
    boolean(shoulder,stroke('Bay footpath',pts,7.3,False,high=.12,material='Sidewalk'),'UNION')
    box(bay['id']+' blue paving',(*c,.053),(14,3.3,.014),'BayBlue',markers,bay['angle'])
asphalt.name='ROAD_Unified_Asphalt'
shoulder.name='WALK_Unified_Sidewalks'
cutter=asphalt.copy();cutter.data=asphalt.data.copy()
link_obj(cutter,infrastructure)
for v in cutter.data.vertices: v.co.z*=10
boolean(shoulder,cutter,'DIFFERENCE')
for obj in (asphalt,shoulder):
    bm=bmesh.new();bm.from_mesh(obj.data)
    bmesh.ops.dissolve_degenerate(bm,dist=1e-7,edges=list(bm.edges))
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(obj.data);bm.free()
print('ROAD_NETWORK_GEOMETRY_READY',flush=True)

# Load existing modules as shared data. No source geometry is regenerated.
source=ROOT/'SourceAssets/World/Prepared/Environment-Sprint1/MIKROLET_Environment_Sprint1.blend'
with bpy.data.libraries.load(str(source),link=False) as (src,dst):
    dst.objects=[n for n in src.objects if n.startswith(('BLD_','VEG_')) and '.' not in n]
modules={o.name:o for o in dst.objects}
assert len(modules)==30,len(modules)
for obj in modules.values():
    for col in list(obj.users_collection): col.objects.unlink(obj)
    library.objects.link(obj)
    obj.parent=None
    obj.location=(0,0,0)

districts=[]
buildings=[]
veg_instances=[]
vegetation_skipped=[]
plant_radii={name:max(math.hypot(v.co.x,v.co.y) for v in obj.data.vertices)
             for name,obj in modules.items() if name.startswith('VEG_')}
current_col=None
current_parent=None


def district(num,name,bounds,access,proxy=False):
    global current_col,current_parent
    col=collection(f'{num:02}_{name}')
    parent=link_obj(bpy.data.objects.new(f'DISTRICT_{num:02}_{name}',None),col)
    current_col,current_parent=col,parent
    x1,x2,y1,y2=bounds
    box(f'{name} district paving',((x1+x2)/2,(y1+y2)/2,.009),
        (x2-x1,y2-y1,.018),'Garden' if num in (3,4,10) else 'Paving',col)
    parent['district_id']=num
    parent['status']='existing kit proxy; district-specific art pending' if proxy else 'existing modular kit assembly'
    districts.append(dict(id=num,name=name,bounds=list(bounds),access=list(access),
                          art_status=parent['status']))
    return col,parent


def inst(name,pos,angle=0,parent=None,col=None):
    src=modules[name]
    obj=link_obj(bpy.data.objects.new(name,src.data),col or current_col,
                 parent=parent or current_parent)
    obj.location=pos;obj.rotation_euler.z=angle
    obj['source_module']=name
    return obj


def building(name,x,y,w=8,d=4,floors=1,kind='Home',angle=0):
    assert w%4==0 and d%2==0
    parent=link_obj(bpy.data.objects.new(name,None),current_col,parent=current_parent)
    parent.location=(x,y,0);parent.rotation_euler.z=angle
    parent['kit_source']='Environment-Sprint1'
    for floor in range(floors):
        z=floor*3.18
        for xx in range(0,w,2):
            for yy in range(0,d,2): inst('BLD_Floor_2x2m',(xx,yy,z),parent=parent)
        for xx in range(0,w,2):
            mod='BLD_WallWindow_2m'
            if floor==0 and kind in ('Warung','Shop'): mod='BLD_WallShopOpening_2m'
            elif floor==0 and xx==0: mod='BLD_WallDoorway_2m'
            if kind=='Garage' and floor==0: continue
            inst(mod,(xx,0,z+.18),parent=parent)
            if mod=='BLD_WallDoorway_2m': inst('BLD_DoorTimber_1m',(xx,0,z+.18),parent=parent)
            if kind=='Warung' and floor==0: inst('BLD_Awning_2m',(xx,0,z+.18),parent=parent)
        if kind=='Garage' and floor==0:
            for xx in range(0,w,4):
                inst('BLD_GarageOpening_4m',(xx,0,.18),parent=parent)
                inst('BLD_ShutterRaised_4m',(xx,0,.18),parent=parent)
        for xx in range(0,w,2): inst('BLD_WallSolid_2m',(w-xx,d,z+.18),math.pi,parent)
        for yy in range(0,d,2):
            inst('BLD_WallWindow_2m',(w,yy,z+.18),math.pi/2,parent)
            inst('BLD_WallSolid_2m',(0,d-yy,z+.18),-math.pi/2,parent)
        for xx in (0,w):
            for yy in (0,d): inst('BLD_Column_3m',(xx,yy,z+.18),parent=parent)
    z=(floors-1)*3.18+3.18
    if floors>1:
        for xx in range(0,w,2):
            for yy in range(0,d,2): inst('BLD_RoofFlat_2x2m',(xx,yy,z),parent=parent)
            inst('BLD_Parapet_2m',(xx,0,z+.2),parent=parent)
            inst('BLD_Parapet_2m',(w-xx,d,z+.2),math.pi,parent)
        for yy in range(0,d,2):
            inst('BLD_Parapet_2m',(w,yy,z+.2),math.pi/2,parent)
            inst('BLD_Parapet_2m',(0,d-yy,z+.2),-math.pi/2,parent)
    elif d%4==0 and w>4:
        for yy in range(0,d,4):
            for xx in range(0,w,2): inst('BLD_RoofGable_4x2m',(xx+2,yy,z),math.pi/2,parent)
            inst('BLD_GableEnd_4m',(w,yy,z),math.pi/2,parent)
            inst('BLD_GableEnd_4m',(0,yy+4,z),-math.pi/2,parent)
    else:
        for xx in range(0,w,4):
            for yy in range(0,d,2): inst('BLD_RoofGable_4x2m',(xx,yy,z),parent=parent)
            inst('BLD_GableEnd_4m',(xx,0,z),parent=parent)
            inst('BLD_GableEnd_4m',(xx+4,d,z),math.pi,parent)
    buildings.append(dict(id=name,district=districts[-1]['id'],position=[x,y,0],
                          width=w,depth=d,floors=floors,rotation_radians=angle,kind=kind,
                          parent_name=parent.name))
    return parent


def plant(name,x,y,angle=None):
    # Conservative circular footprint protects the full foliage, not just trunk.
    clearance=min(projection((x,y),a,b)[0]-r['width']/2
                  for r in roads for a,b in segments(r))-plant_radii[name]
    for bay in stops:
        tangent=Vector((math.cos(bay['angle']),math.sin(bay['angle'])))
        c=Vector(bay['center']);a=c-tangent*7;b=c+tangent*7
        clearance=min(clearance,projection((x,y),a,b)[0]-bay['width']/2-plant_radii[name])
    if clearance<.25:
        vegetation_skipped.append(dict(module=name,position=[x,y],clearance=clearance))
        return None
    obj=inst(name,(x,y,0),angle if angle is not None else random.uniform(0,math.tau),
             parent=world,col=vegetation)
    veg_instances.append(dict(module=name,position=[x,y,0],rotation_radians=obj.rotation_euler.z,
                              road_clearance_metres=clearance))
    return obj


def parking(name,cx,cy,w,d,col=None):
    col=col or current_col
    box(name,(cx,cy,.0125),(w,d,.025),'Sidewalk',col)
    for side in (-1,1):
        for i in range(max(2,int(d/3))):
            box('Parking stripe',(cx+side*(w/2-2.5),cy-d/2+1+i*3,.054),(4,.10,.015),'White',col)


district(1,'Central Terminal',(-112,-46,-36,42),(-103,-44))
building('Terminal dispatch',-91,3,12,4,1,'Shop')
parking('Terminal queue court',-81,-10,22,14)
for x in (-95,-67):
    for y in (-15,0,18): plant('VEG_TreeBroad',x,y)

district(2,'Market District',(-158,-53,-162,-68),(-130,-178),True)
for x in (-140,-103):
    for y in (-102,-126): building(f'Market stall row {x} {y}',x,y,24,4,1,'Warung')
building('Market stores',-140,-146,20,4,1,'Shop')
parking('Market loading yard',-80,-139,22,16)
for x,y in [(-154,-98),(-154,-127),(-55,-113),(-113,-70)]: plant('VEG_TreeRound',x,y)

district(3,'School Complex',(-164,-57,85,166),(-126,83),True)
building('School classroom north wing',-154,155,48,4,1,'School')
building('School classroom west wing',-154,103,4,48,1,'School')
building('School administration',-154,88,20,4,2,'School')
for x in (-129,-123): inst('BLD_Column_3m',(x,85,0))
for x in (-129,-127,-125): inst('BLD_SignBlank_2m',(x,85,.18))
box('School sports field',(-104,126,.03),(28,42,.045),'Pitch',current_col)
for x in (-117,-91): box('Field sideline',(x,126,.06),(.12,40,.012),'White',current_col)
for y in (106,126,146): box('Field end and halfway line',(-104,y,.06),(26,.12,.012),'White',current_col)
for x,y in [(-159,96),(-159,126),(-159,155),(-81,103),(-81,150),(-64,126)]: plant('VEG_TreeBroad',x,y)

district(4,'Residential Neighborhood',(-23,81,70,165),(70,56))
for row,y in enumerate((78,101,131,154)):
    for i,x in enumerate((1,15,29,43,57)):
        building(f'Residential home {row+1}-{i+1}',x,y,8,4,1 if (i+row)%4 else 2)
for x in (4,24,44,64):
    for y in (88,110,138,161):
        if nearest((x,y))[0]>7: plant('VEG_TreeRound',x,y)
for x,y in ((-18,78),(76,79),(-18,157),(76,157)):
    plant('VEG_BananaClump',x,y)

district(5,'Office and Civic Complex',(103,165,84,165),(132,104),True)
building('Civic hall proxy',134,122,16,8,2,'Office')
building('Office west block proxy',108,137,16,8,3,'Office')
building('Office east block proxy',146,148,12,8,3,'Office')
parking('Civic public parking',132,105,36,20)
for x,y in [(108,91),(157,93),(107,157),(135,155)]: plant('VEG_TreeSlender',x,y)

district(6,'Shopping Complex',(103,166,-33,43),(115,1),True)
building('Shopping north frontage proxy',128,16,24,8,2,'Shop')
building('Shopping south frontage proxy',128,-21,24,4,1,'Warung')
building('Shopping east frontage proxy',156,-12,4,24,2,'Shop')
parking('Shopping parking',116,1,18,36)
for x,y in ((107,33),(159,34),(160,-29),(106,-27)): plant('VEG_TreeRound',x,y)

district(7,'Hotel and Waterfront',(101,156,-135,-68),(91,-102),True)
building('Hotel main proxy',112,-89,16,8,3,'Hotel')
building('Hotel east wing proxy',132,-89,12,8,2,'Hotel')
for x,y in ((103,-119),(108,-125),(100,-130)):
    building(f'Waterfront guesthouse {x}',x,y,4,8)
for x,y in [(103,-76),(146,-77),(145,-102),(127,-119),(102,-129)]:
    plant('VEG_PalmTall',x,y)

district(8,'Workshop and Parts',(-27,76,-162,-67),(-17,-178))
building('Upgrade workshop — six open bays',-5,-112,24,12,1,'Garage')
building('Paint and repair — two bays',35,-112,8,12,1,'Garage')
building('Parts store',-3,-142,16,4,1,'Shop')
box('Vehicle preview and upgrade zone',(47,-135,.06),(16,14,.04),'WorkshopAmber',markers)
parking('Workshop staging',28,-89,34,12)
for x,y in [(-22,-141),(-23,-73),(72,-94),(71,-144)]: plant('VEG_PalmShort',x,y)

district(9,'Player Home and Private Garage',(-166,-119,-32,40),(-136,-44))
building('Player home',-159,-9,8,8,1,'Home')
building('Player private garage',-140,-9,8,12,1,'Garage')
box('Private garage turnaround court',(-136,-21,.015),(16,16,.03),'Sidewalk',current_col)
box('Private garage interaction zone',(-136,-21,.06),(8,8,.04),'HomeLilac',markers)
mesh_obj('Garage apron ramp',[(-139,-16,.07),(-133,-16,.07),(-133,-9,.18),(-139,-9,.18)],[(0,1,2,3)],'Sidewalk')
for x,y in [(-161,22),(-151,20),(-125,18),(-161,-21)]: plant('VEG_TreeRound',x,y)
for x in range(-160,-142,2): plant('VEG_HedgeStraight_2m',x,7,0)

district(10,'Community and Recreation',(-25,79,-33,43),(0,-27))
building('Community hall proxy',-17,12,16,8,1,'Hall')
for x in (22,34,46): building(f'Town center warung {x}',x,-22,8,4,1,'Warung')
box('Community court',(64,5,.025),(14,28,.035),'Court',current_col)
for x in (57.5,70.5): box('Court line',(x,5,.05),(.10,26,.012),'White',current_col)
for y in (-8,5,18): box('Court line',(64,y,.05),(13,.10,.012),'White',current_col)
box('Park east-west walk',(32,10,.035),(44,2,.025),'Paving',current_col)
box('Park north-south walk',(32,10,.035),(2,44,.025),'Paving',current_col)
for x,y in [(13,28),(40,30),(50,30),(14,3),(24,0),(47,6),(12,-14)]: plant('VEG_TreeBroad',x,y)
for x,y in ((26,4),(38,4),(26,16),(38,16)): plant('VEG_ShrubFlowering',x,y)
outline=[(32+3*math.cos(i*math.tau/32),10+3*math.sin(i*math.tau/32)) for i in range(32)]
extrude_polygon('Community fountain stone basin',outline,.02,.48,'Sidewalk')
outline=[(32+2.5*math.cos(i*math.tau/32),10+2.5*math.sin(i*math.tau/32)) for i in range(32)]
extrude_polygon('Community fountain water',outline,.48,.50,'Water')

# Fuel station and promenade are supporting facilities, not an 11th district.
fuel_col=collection('13_Fuel_and_Promenade')
current_col=fuel_col;current_parent=world
building('Fuel service kiosk',-159,-124,4,8,1,'Shop')
buildings[-1]['district']='support'
box('Fuel interaction pad',(-164,-122,.055),(4,10,.035),'WorkshopAmber',markers)
prom=[p for p in roads[0]['points'] if p[0]>55 and p[1]<-65]
if len(prom)>1:
    # Ring runs counterclockwise; right-hand offset faces the water.
    shifted=[]
    for i,p in enumerate(prom):
        a=Vector(prom[max(i-1,0)]);b=Vector(prom[min(i+1,len(prom)-1)])
        tangent=(b-a).normalized()
        shifted.append(tuple(Vector(p)+Vector((tangent.y,-tangent.x))*11))
    walk=stroke('Waterfront promenade',shifted,4,False,high=.14,material='Paving')
    for i,p in enumerate(shifted):
        if i%8==0:
            # Palm inside the ring instead of blocking the promenade.
            q=Vector(prom[i]); plant('VEG_PalmShort',q.x-7,q.y+6)

# Perimeter greenery, with road clearance filtering. No large plant on a road.
for x in range(-164,165,18):
    for y in (-190,189):
        if nearest((x,y))[0]>8 and not (y<0 and x>40): plant('VEG_TreeBroad',x,y)
for y in range(-147,162,20):
    if nearest((-190,y))[0]>8: plant('VEG_TreeSlender',-190,y)
for x in (-84,-68,-53):
    for y in (111,133,156):
        if nearest((x,y))[0]>9: plant('VEG_TreeRound',x,y)
# Ensure every supplied vegetation family is represented in the map.
for i,name in enumerate(['VEG_ShrubRound','VEG_ShrubCluster','VEG_ShrubUpright','VEG_HedgeCorner_2m']):
    plant(name,-155+i*4,30,0)

# Lane markings follow the centerline. Avoid intersections and small access roads.
for r in roads[:8]:
    carry=0
    for a,b in segments(r):
        a,b=Vector(a),Vector(b);d=b-a;length=d.length;tangent=d.normalized()
        while carry<length:
            p=a+tangent*carry
            # Leave a 9m clear junction box around other centerlines.
            other=min((projection(p,c,e)[0] for s in roads if s is not r for c,e in segments(s)),default=99)
            if other>8:
                box('Centerline dash',(*p,.057),(2.4,.12,.012),'LanePaint',rotation=math.atan2(d.y,d.x))
            carry+=6
        carry-=length

# Readable top-down bay numbers and district labels are review overlays only.
def text(name,body,pos,size,col=annotations,production=False):
    data=bpy.data.curves.new(name,'FONT');data.body=body;data.size=size
    data.align_x='CENTER';data.align_y='CENTER';data.extrude=0
    data.materials.append(materials['Ink'])
    obj=link_obj(bpy.data.objects.new(name,data),col,parent=None,production=production)
    obj.location=pos
    return obj


for d in districts:
    x1,x2,y1,y2=d['bounds'];cx=(x1+x2)/2
    label_y=y2-1 if d['id']==1 else y2-5
    short={1:'CENTRAL TERMINAL',2:'MARKET',3:'SCHOOL',4:'RESIDENTIAL',5:'OFFICE & CIVIC',
           6:'SHOPPING',7:'HOTEL / WATERFRONT',8:'WORKSHOP & PARTS',9:'HOME / GARAGE',10:'COMMUNITY PARK'}[d['id']]
    box('District label plate',(cx,label_y,22),(min(x2-x1-2,66),7,.02),'White',annotations,production=False)
    text('District label',f'{d["id"]:02}  {short}',(cx,label_y,22.02),2.8)
for bay in stops:
    text(bay['id']+' label',bay['id'][-2:],(*bay['center'],.075),1.5)

anchor_records=[]


def anchor(name,point,kind,rotation=0):
    obj=link_obj(bpy.data.objects.new(name,None),markers)
    obj.empty_display_type='ARROWS';obj.empty_display_size=2
    obj.location=point;obj.rotation_euler.z=rotation
    obj['role']=kind
    anchor_records.append(dict(id=name,position=list(point),role=kind,rotation_radians=rotation))


anchor('SPAWN_Terminal',(-103,-10,.06),'player spawn',math.pi)
anchor('RECOVERY_Terminal',(-58,-10,.06),'vehicle recovery',math.pi)
anchor('INTERACT_Workshop',(47,-135,.08),'upgrade and vehicle preview')
anchor('INTERACT_PrivateGarage',(-136,-21,.08),'private garage')
anchor('INTERACT_Fuel',(-164,-122,.08),'fuel service')
for bay in stops: anchor(bay['id'],(*bay['center'],.065),'passenger bay',bay['angle'])

# Append the already-prepared VEH-01 (stock parts only), preserving its true scale.
vehfile=ROOT/'SourceAssets/Vehicles/Prepared/VEH-01/Mikrolet_VEH01.blend'
vehicle_names=['MikroletVisual_VEH01','Body_Atlas','Roof_Stock','RearBumper_Stock',
               'FrontBumper_Stock','Wheel_FL','Wheel_FR','Wheel_RL','Wheel_RR']
with bpy.data.libraries.load(str(vehfile),link=False) as (src,dst):
    assert all(n in src.objects for n in vehicle_names)
    dst.objects=vehicle_names
vehicle_objects=dst.objects
vehicle_col=collection('14_Existing_VEH01_Static_References')
for obj in vehicle_objects:
    for col in list(obj.users_collection): col.objects.unlink(obj)
    vehicle_col.objects.link(obj)
    export_objects.append(obj)
vehicle_root=next(o for o in vehicle_objects if o.name=='MikroletVisual_VEH01')
vehicle_root.parent=world
vehicle_root.location=(-103,-10,.06);vehicle_root.rotation_euler.z=math.pi
vehicle_root.name='VEH01_ScaleReference_at_Spawn'
vehicle_tris=0
for obj in vehicle_objects:
    if obj.type=='MESH':
        obj.data.calc_loop_triangles();vehicle_tris+=len(obj.data.loop_triangles)
        for material in obj.data.materials:
            if material and material.use_nodes:
                for node in material.node_tree.nodes:
                    if node.type=='TEX_IMAGE' and node.image:
                        image=node.image
                        if max(image.size)>1024: image.scale(1024,1024)
                        image.filepath_raw=str(OUT/'VEH01_Map_BaseColor.png')
                        image.file_format='PNG';image.save();image.pack()
assert vehicle_tris==10057,vehicle_tris
preview_root=link_obj(bpy.data.objects.new('VEH01_Workshop_Preview_Static',None),vehicle_col)
preview_root.location=(47,-135,.08)
for obj in vehicle_objects:
    if obj.type=='MESH':
        clone=link_obj(bpy.data.objects.new(obj.name+'_preview',obj.data),vehicle_col,parent=preview_root)
        clone.matrix_basis=obj.matrix_basis.copy()

bpy.context.view_layer.update()

# Physical placement checks and graph connectivity are independent of the render.
def segment_rect_distance(a,b,bounds):
    x1,x2,y1,y2=bounds
    a,b=Vector(a),Vector(b);delta=b-a
    t0,t1=0.,1.
    for p,q in ((-delta.x,a.x-x1),(delta.x,x2-a.x),(-delta.y,a.y-y1),(delta.y,y2-a.y)):
        if abs(p)<1e-10:
            if q<0: break
        else:
            t=q/p
            if p<0: t0=max(t0,t)
            else: t1=min(t1,t)
    else:
        if t0<=t1: return 0.
    point_dist=lambda p:math.hypot(max(x1-p.x,0,p.x-x2),max(y1-p.y,0,p.y-y2))
    return min(point_dist(a),point_dist(b),*(projection(p,a,b)[0] for p in ((x1,y1),(x1,y2),(x2,y1),(x2,y2))))


placement_errors=[]
for item in buildings:
    parent=bpy.data.objects[item['parent_name']]
    pts=[o.matrix_world@Vector(c) for o in parent.children if o.type=='MESH' for c in o.bound_box]
    bounds=[min(p.x for p in pts),max(p.x for p in pts),min(p.y for p in pts),max(p.y for p in pts)]
    item['world_bounds_xy']=bounds
    clearance=min(segment_rect_distance(a,b,bounds)-r['width']/2 for r in roads for a,b in segments(r))
    item['road_clearance_metres']=clearance
    if clearance<.25: placement_errors.append(dict(building=item['id'],clearance=clearance))
    bay_clearance=float('inf')
    for bay in stops:
        c=Vector(bay['center']);t=Vector((math.cos(bay['angle']),math.sin(bay['angle'])))
        bay_clearance=min(bay_clearance,segment_rect_distance(c-t*7,c+t*7,bounds)-bay['width']/2)
    item['passenger_bay_clearance_metres']=bay_clearance
    if bay_clearance<.25: placement_errors.append(dict(building=item['id'],bay_clearance=bay_clearance))

# Segment intersections split the road graph at true T/cross junctions.
all_segments=[(a,b,r['id']) for r in roads for a,b in segments(r)]
splits=[[0.,1.] for _ in all_segments]
def cross(a,b): return a[0]*b[1]-a[1]*b[0]
for i,(a,b,_) in enumerate(all_segments):
    av,bv=Vector(a),Vector(b);r=bv-av
    for j in range(i+1,len(all_segments)):
        c,d,_=all_segments[j];cv,dv=Vector(c),Vector(d);s=dv-cv
        denom=cross(r,s)
        if abs(denom)>1e-8:
            t=cross(cv-av,s)/denom;u=cross(cv-av,r)/denom
            if -1e-7<=t<=1+1e-7 and -1e-7<=u<=1+1e-7:
                splits[i].append(max(0,min(1,t)));splits[j].append(max(0,min(1,u)))
        else:
            for p in (cv,dv):
                dist,_,t=projection(p,av,bv)
                if dist<.001: splits[i].append(t)
            for p in (av,bv):
                dist,_,t=projection(p,cv,dv)
                if dist<.001: splits[j].append(t)
graph={}
def key(p): return (round(p[0],3),round(p[1],3))
for (a,b,_),ts in zip(all_segments,splits):
    a,b=Vector(a),Vector(b)
    ts=sorted(set(round(t,8) for t in ts))
    for t,u in zip(ts,ts[1:]):
        if u-t<1e-7: continue
        p,q=key(a+(b-a)*t),key(a+(b-a)*u)
        if p==q: continue
        dist=(Vector(p)-Vector(q)).length
        graph.setdefault(p,{})[q]=dist;graph.setdefault(q,{})[p]=dist
start=min(graph,key=lambda p:(Vector(p)-Vector((-103,-10))).length)
distances={start:0};queue=[(0,start)]
while queue:
    cost,p=heapq.heappop(queue)
    if cost>distances[p]+1e-8: continue
    for q,w in graph[p].items():
        if cost+w<distances.get(q,float('inf')):
            distances[q]=cost+w;heapq.heappush(queue,(cost+w,q))
for bay in stops:
    node=min(graph,key=lambda p:(Vector(p)-Vector(bay['road_point'])).length)
    bay['reachable_from_terminal']=node in distances
    bay['route_length_estimate_metres']=distances.get(node)
for district_info in districts:
    dist,road_id,q,a,b,width=nearest(district_info['access'])
    district_info['access_road']=road_id
    district_info['access_offset_metres']=dist

bm=bmesh.new();bm.from_mesh(asphalt.data)
nonmanifold=sum(not e.is_manifold for e in bm.edges);bm.free()
checks=dict(districts=len(districts),bays=len(stops),road_graph_nodes=len(graph),
    reachable_nodes=len(distances),road_graph_connected=len(graph)==len(distances),
    all_bays_reachable=all(b['reachable_from_terminal'] for b in stops),
    all_district_accesses_on_roads=all(d['access_offset_metres']<.05 for d in districts),
    asphalt_nonmanifold_edges=nonmanifold,buildings=len(buildings),vegetation_instances=len(veg_instances),
    building_road_conflicts=placement_errors,vehicle_triangles=vehicle_tris)
checks['vegetation_road_clearance_passed']=all(v['road_clearance_metres']>=.25 for v in veg_instances)
checks['vegetation_candidates_skipped_near_roads']=len(vegetation_skipped)
layout=dict(version=1,reference='MAP-01',world_size_metres=[400,400],
    axes='Blender X east, Y north, Z up; metres',traffic='left-hand traffic intent; no traffic AI installed',
    districts=districts,roads=roads,stops=stops,anchors=anchor_records,
    buildings=buildings,vegetation=veg_instances,checks=checks,
    limitations=['Specialized market, school, office, shopping and hotel art still uses existing-kit proxies.',
                'Static Blender assembly; Unity gameplay/colliders, stop triggers, purchases and save are not wired.',
                'Graph and clearance validation do not replace a real vehicle drive test.'])
(DOC/'layout.json').write_text(json.dumps(layout,indent=2))
print('MAP_PLACEMENT_CHECKS',json.dumps(checks),flush=True)
assert checks['road_graph_connected'],'Disconnected road graph'
assert checks['all_bays_reachable'] and checks['all_district_accesses_on_roads']
assert not placement_errors,placement_errors
assert nonmanifold==0,nonmanifold

# Static full-map export. Preserve instance-shared meshes and the editable source.
bpy.ops.object.select_all(action='DESELECT')
for obj in export_objects: obj.select_set(True)
bpy.context.view_layer.objects.active=world
bpy.ops.export_scene.fbx(filepath=str(OUT/'MIKROLET_MasterMap_400m.fbx'),use_selection=True,
    object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False,
    mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,add_leaf_bones=False,
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='RELATIVE',embed_textures=False)

# Studio and review-only overlays never enter the static FBX export.
scene.world=bpy.data.worlds.new('Map studio')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.78,.82,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.6
light_data=bpy.data.lights.new('Soft tropical sun','SUN');light_data.energy=2.2;light_data.angle=.13
sun=link_obj(bpy.data.objects.new('Soft tropical sun',light_data),studio,parent=None,production=False)
sun.rotation_euler=(math.radians(30),math.radians(-20),math.radians(-35))
camera_data=bpy.data.cameras.new('Review camera');camera_data.type='ORTHO';camera_data.clip_end=2000
camera=link_obj(bpy.data.objects.new('Review camera',camera_data),studio,parent=None,production=False)
scene.camera=camera
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.image_settings.file_format='PNG'
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX';scene.view_settings.exposure=.3


def view(position,target,scale,width,height,path):
    camera.location=position
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera_data.ortho_scale=scale
    scene.render.resolution_x=width;scene.render.resolution_y=height
    scene.render.filepath=str(path)


annotations.hide_render=True
view((310,-430,420),(0,0,0),620,1800,1350,DOC/'map-diorama.png')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.shading.color_type='MATERIAL'
            area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MIKROLET_MasterMap_400m.blend'))
bpy.ops.render.render(write_still=True)
annotations.hide_render=False
view((0,0,600),(0,0,0),430,1800,1800,DOC/'map-topdown.png')
bpy.ops.render.render(write_still=True)
annotations.hide_render=True
view((56,-180,52),(18,-118,0),105,1600,1100,DOC/'workshop-detail.png')
bpy.ops.render.render(write_still=True)
view((310,-430,420),(0,0,0),620,1800,1350,DOC/'map-diorama.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MIKROLET_MasterMap_400m.blend'))
print('MIKROLET_MASTER_MAP_READY',flush=True)
