"""Editable modular fuel-station kit, Blender 4.2; reference FUEL-01.
Uses the established district mesh builder and matte material workflow.
"""
import bpy, bmesh, math, json, sys
from pathlib import Path
from mathutils import Vector, Matrix
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib.util
spec=importlib.util.spec_from_file_location('district_builder',Path(__file__).with_name('Build-District-Buildings.py'))
kit=importlib.util.module_from_spec(spec);spec.loader.exec_module(kit)
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/World/Prepared/Fuel-Stations'
DOC=ROOT/'Documentation/Fuel-Stations'
MOD={};RECORDS=[]

def tube(b,points,r=.025,mat='Rubber',sides=8):
    points=[Vector(p) for p in points];vs=[]
    for i,p in enumerate(points):
        tangent=points[min(i+1,len(points)-1)]-points[max(0,i-1)]
        rot=tangent.to_track_quat('Z','Y').to_matrix()
        vs.extend(p+rot@Vector((r*math.cos(j*math.tau/sides),r*math.sin(j*math.tau/sides),0)) for j in range(sides))
    fs=[tuple(reversed(range(sides))),tuple(range((len(points)-1)*sides,len(points)*sides))]
    fs += [(i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j)
           for i in range(len(points)-1) for j in range(sides)]
    b.add(vs,fs,mat)

def text_mesh(b,text,position,size,mat='Navy'):
    curve=bpy.data.curves.new('temporary lettering','FONT');curve.body=text;curve.size=size
    curve.align_x='CENTER';curve.align_y='CENTER';curve.extrude=.0015;curve.resolution_u=2
    obj=bpy.data.objects.new('temporary lettering',curve);bpy.context.scene.collection.objects.link(obj)
    obj.location=position;obj.rotation_euler=(math.pi/2,0,0)
    bpy.context.view_layer.update();mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    b.add([obj.matrix_world@v.co for v in mesh.vertices],[tuple(p.vertices) for p in mesh.polygons],mat)
    bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh);bpy.data.curves.remove(curve)

def finish(b,name,description,anchors=None):
    bmesh.ops.triangulate(b.bm,faces=list(b.bm.faces))
    # Font conversion can emit zero-area cap polygons at touching glyph contours.
    dead=[f for f in b.bm.faces if f.calc_area()<=1e-7]
    if dead:bmesh.ops.delete(b.bm,geom=dead,context='FACES')
    o=b.finish('FUEL_'+name,'FUEL-01',description,anchors)
    MOD[name]=o;RECORDS.append(kit._RECORDS[-1]);return o

def bottle(b,x,y,z,color='BottleGreen'):
    b.cylinder((x,y,z+.16),.075,.32,color,10)
    b.cylinder((x,y,z+.345),.050,.05,color,10)
    b.cylinder((x,y,z+.39),.025,.05,color,10)
    b.cylinder((x,y,z+.425),.03,.025,'BlueRoof',10)
    b.cylinder((x,y,z+.14),.076,.07,'Cream',10)

def pump(name,dual=False,mini=False):
    b=kit.Builder();w=1.2 if dual else .7;h=2.45 if dual else 1.85
    b.box((0,0,.065),(w+.16,.72,.13),'Navy')
    b.box((0,0,.65),(w,.58,1.15),'White',.03)
    b.box((0,-.3,.43),(w-.08,.035,.64),'Red',.01)
    b.box((0,0,1.29),(w,.58,.67),'White',.025)
    b.box((0,-.306,1.43),(w-.14,.025,.23),'Glass',.007)
    text_mesh(b,'00.00' if not mini else '0  5  10',(0,-.326,1.44),.10,'Cream')
    for x in (-.18,.18):b.box((x,-.318,1.19),(.1,.025,.05),'Steel',.003)
    if dual:
        for x in (-w/2+.07,w/2-.07):b.box((x,0,1.99),(.09,.48,.68),'Steel')
    else:
        for x in (-w/2+.055,w/2-.055):b.box((x,.12,1.7),(.07,.24,.18),'Steel')
    b.box((0,0,h-.12),(w+.18,.75,.24),'Red',.025)
    text_mesh(b,'FUEL' if not mini else 'MINI',(0,-.387,h-.12),.13,'White')
    sides=(-1,1) if dual else (-1,)
    for sign in sides:
        x=sign*(w/2+.045)
        tube(b,[(x,0,h-.25),(x+sign*.13,-.03,h-.55),(x+sign*.2,-.12,.5),
                (x+sign*.15,-.22,.25),(x,-.37,.24),(x-sign*.08,-.4,.65),(x-sign*.07,-.39,.92)],.025)
        b.box((x-sign*.06,-.41,.97),(.105,.08,.24),'BlueRoof' if sign<0 else 'Red',.015)
        b.beam((x-sign*.07,-.4,1.07),(x-sign*.13,-.4,1.22),.035,'Steel')
        b.box((x-sign*.055,-.455,.97),(.045,.025,.1),'Rubber',.004)
    for i in range(4):b.box((w/2-.13,-.314,.16+i*.055),(.13,.015,.016),'Navy',0)
    finish(b,name,'Fuel dispenser with modeled screen, nozzles, hoses and shared matte materials',
           {'origin':[0,0,0],'service_front':[0,-1.2,0]})

def modules():
    # Bottle rack and roof are independent, allowing a roadside seller without a shelter.
    b=kit.Builder()
    for x in (-.95,.95):
        b.box((x,0,.78),(.09,.15,1.56),'Wood')
        b.box((x,0,.04),(.13,.8,.08),'Wood')
        b.beam((x,-.33,.08),(x,0,.65),.06,'Wood')
    for z in (.35,.99):
        b.box((0,0,z),(2.08,.45,.08),'Wood')
        b.box((0,-.24,z+.19),(2.1,.045,.065),'Wood')
        for i in range(8):bottle(b,-.80+i*.225,0,z+.04,'BottleGreen' if i%2 else 'BottleOlive')
    finish(b,'BottleRack_2m','Two-tier timber rack with sixteen opaque stylized bottled-fuel containers')
    b=kit.Builder()
    for x in (-1.2,1.2):
        for y in (-.45,.45):
            b.box((x,y,1.1),(.1,.1,2.2),'Wood');b.beam((x,y,1.7),(x*.65,y,2.16),.065,'Wood')
    for y in (-.55,.55):
        b.beam((-1.35,y,2.14),(0,y,2.65),.09,'Wood');b.beam((0,y,2.65),(1.35,y,2.14),.09,'Wood')
    for side in (-1,1):
        vs=[]
        for y in (-.7,.7):
            for i in range(41):
                x=i/40*1.5;vs.append((side*x,y,2.65-.38*x+.025*math.sin(i*math.pi)))
        b.add(vs,[(i,i+1,42+i,41+i) for i in range(40)],'Steel')
        for j in range(14):
            x=side*(j+.5)*.105
            b.beam((x,-.71,2.65-.38*abs(x)+.018),(x,.71,2.65-.38*abs(x)+.018),.028,'Rust' if j%5==0 else 'Steel')
    b.box((0,-.52,1.93),(1.7,.065,.30),'Ochre')
    text_mesh(b,'BOTTLED FUEL',(0,-.56,1.93),.17)
    finish(b,'SellerShelter_3m','Timber shelter, diagonal braces and corrugated patched sheet roof')
    pump('MiniDispenser',mini=True);pump('StandardDispenser');pump('TwinDispenser',dual=True)
    b=kit.Builder()
    b.box((0,0,.10),(1.1,1.1,.20),'Stone')
    b.box((0,0,2.30),(.32,.32,4.4),'Navy')
    b.box((0,0,4.55),(.55,.55,.14),'BlueRoof')
    for y in (-.38,.38):
        tube(b,[(-.42,y,.12),(-.42,y,.92),(-.35,y,1.02),(.35,y,1.02),(.42,y,.92),(.42,y,.12)],.045,'White')
        for x in (-.42,.42):b.cylinder((x,y,.56),.047,.19,'Red',10)
    finish(b,'CanopyColumn_4m','Blue structural support with separate protective low rail',{'origin':[0,0,0],'roof':[0,0,4.6]})
    b=kit.Builder();b.box((0,0,.08),(4,4,.16),'White')
    for x in (-1.2,1.2):
        b.box((x,0,-.018),(.27,1.6,.025),'Navy',.004)
        b.box((x,0,-.034),(.19,1.46,.012),'Cream',.003)
    finish(b,'CanopyTile_4m','4 m roof bay; underside light strips; roof surface sits on 4.6 m column anchor',
           {'origin':[0,0,0],'west':[-2,0,0],'east':[2,0,0],'north':[0,2,0],'south':[0,-2,0]})
    b=kit.Builder();b.box((0,0,.24),(4,.14,.38),'Red',.015)
    finish(b,'CanopyFascia_4m','Separate red perimeter fascia; omit on interior tile seams')
    # Small kiosk is open at the front; no mesh panel across its service opening.
    b=kit.Builder();b.box((0,0,.10),(3,2.5,.20),'Navy')
    b.box((0,1.12,1.32),(2.9,.16,2.45),'Red')
    for x in (-1.4,1.4):
        b.box((x,0,1.32),(.16,2.4,2.45),'White');b.box((x,-1.12,1.32),(.18,.18,2.45),'Red')
    b.box((0,0,2.62),(3.22,2.7,.24),'White');b.box((0,-1.35,2.68),(3.25,.16,.42),'Red')
    text_mesh(b,'FUEL STOP',(0,-1.442,2.68),.29,'White')
    b.box((0,-1.47,2.27),(3.18,.85,.08),'Red')
    for x in (-1.15,1.15):b.beam((x,-1.13,1.88),(x,-1.8,2.24),.055,'Steel')
    finish(b,'KioskShell_3x2m','Open-front small fuel kiosk; dispenser remains a separate module')
    b=kit.Builder();b.box((0,0,.10),(6,4,.20),'Stone')
    b.box((0,1.92,1.7),(6,.16,3.2),'White')
    for x in (-2.92,2.92):b.box((x,0,1.7),(.16,4,3.2),'White')
    for x in (-2.15,2.15):
        b.box((x,-1.97,1.72),(1.5,.09,2.8),'Glass')
        for xx in (x-.77,x+.77):b.box((xx,-2.04,1.7),(.055,.055,2.95),'Steel',0)
    b.box((0,-2,1.68),(1.16,.07,2.96),'Glass')
    for x in (-.65,.65):b.box((x,-2.04,1.7),(.065,.09,3.04),'Steel')
    b.box((.4,-2.08,1.5),(.035,.05,.45),'Cream')
    b.box((0,0,3.4),(6.3,4.25,.26),'White');b.box((0,-2.15,3.4),(6.3,.14,.45),'Red')
    text_mesh(b,'FUEL & MART',(0,-2.23,3.4),.35,'White')
    finish(b,'Shop_6x4m','Large station convenience-store shell; opaque toy glass, geometric lettering')
    b=kit.Builder();b.box((0,0,.13),(1.2,.65,.26),'Stone');b.box((0,0,2.25),(.95,.25,4.2),'White')
    b.box((0,-.16,2.2),(1.18,.18,1.8),'Red')
    for i in range(4):
        z=1.55+i*.42;b.box((.27,-.265,z),(.45,.025,.23),'Glass',.003)
        text_mesh(b,str(90+i*2),(-.3,-.27,z),.16,'White')
    text_mesh(b,'FUEL',(0,-.145,3.8),.24)
    finish(b,'PricePylon_4m','Freestanding price board; geometric placeholder grade labels, no real branding')
    b=kit.Builder();b.box((0,0,.15),(1,.32,.3),'Stone');b.box((0,0,.95),(.78,.15,1.4),'White')
    b.box((0,-.085,.72),(.78,.02,.35),'BlueRoof',0);text_mesh(b,'ENTRY',(0,-.104,.72),.16,'White')
    tube(b,[(.20,-.1,1.28),(-.2,-.1,1.28)],.025,'BlueRoof')
    b.beam((-.2,-.1,1.28),(-.03,-.1,1.45),.055,'BlueRoof');b.beam((-.2,-.1,1.28),(-.03,-.1,1.11),.055,'BlueRoof')
    finish(b,'EntrySign','Small entry wayfinding sign')
    b=kit.Builder();b.box((0,0,.08),(.5,.5,.16),'Stone');b.box((0,0,.71),(.17,.17,1.25),'Steel')
    b.box((0,0,1.47),(.48,.2,.62),'Steel');b.cylinder((0,-.12,1.5),.18,.025,'Cream',16,Matrix.Rotation(math.pi/2,3,'X'))
    b.beam((0,-.143,1.5),(.095,-.143,1.61),.018,'Navy')
    tube(b,[(.1,-.1,1.2),(.45,-.12,.9),(.52,-.12,.28),(.2,-.14,.20),(.06,-.16,.50),(.3,-.15,.75),(.42,-.15,.4)],.022)
    tube(b,[(-.1,0,.85),(-.4,0,.85),(-.4,-.15,.85)],.025,'Steel')
    finish(b,'AirWaterPoint','Tyre pressure gauge, coiled hose and water tap')
    b=kit.Builder();b.box((0,.12,.55),(.48,.20,1.1),'Red')
    b.cylinder((0,-.10,.4),.12,.55,'Red',14);b.cylinder((0,-.10,.4),.122,.18,'Cream',14)
    b.box((0,-.1,.74),(.24,.055,.05),'Rubber');tube(b,[(.1,-.1,.71),(.22,-.1,.65),(.22,-.1,.29)],.02)
    finish(b,'ExtinguisherCabinet','Open safety cabinet with extinguisher and discharge hose')
    b=kit.Builder();b.cylinder((0,0,.28),.18,.5,'Red',14);b.cylinder((0,0,.54),.16,.025,'Ochre',14)
    tube(b,[(-.16,0,.5),(-.16,0,.76),(.16,0,.76),(.16,0,.5)],.014,'Steel')
    finish(b,'SandBucket','Safety sand bucket with modeled handle')
    b=kit.Builder();b.cylinder((0,0,.5),.075,1,'White',12)
    for z in (.25,.55,.85):b.cylinder((0,0,z),.077,.14,'Red',12)
    finish(b,'Bollard_1m','Striped pump island protection bollard')
    b=kit.Builder()
    for i in range(4):b.box((-.75+i*.5,0,.12),(.5,.3,.24),'Red' if i%2==0 else 'White',.03)
    finish(b,'CurbStraight_2m','Two-metre alternating red and white curb',{'origin':[0,0,0],'start':[-1,0,0],'end':[1,0,0]})
    b=kit.Builder()
    for i in range(6):
        a=i*math.pi/12;b.box((.8*math.cos(a),.8*math.sin(a),.12),(.3,.23,.24),'Red' if i%2 else 'White',.025,Matrix.Rotation(a+math.pi/2,3,'Z'))
    finish(b,'CurbCorner_90deg','Rounded quarter-turn curb; pairs with straight curb modules')
    b=kit.Builder()
    for i in range(8):b.box((-1.75+i*.5,0,.07),(.49,.48,.14),'Ochre' if i%2==0 else 'Rubber',.045)
    finish(b,'SpeedHump_4m','Low yellow and black forecourt speed hump')
    b=kit.Builder();b.box((0,0,.10),(3.4,1.3,.20),'Stone',.09)
    for x in (-1.55,1.55):b.box((x,0,.12),(.25,1.31,.24),'Red',.035)
    for y in (-.58,.58):
        for i in range(6):b.box((-1.25+i*.5,y,.12),(.5,.16,.24),'Red' if i%2 else 'White',.015)
    finish(b,'PumpIsland_3m','Raised pump island with striped border; dispenser and bollards are separate')
    b=kit.Builder();b.box((0,0,-.08),(4,4,.16),'Stone',0)
    finish(b,'ForecourtTile_4m','Four-metre ground tile; top at zero, flush shared-grid edges',{'origin':[0,0,0],'east':[4,0,0],'north':[0,4,0]})

def place(collection,parent,key,pos=(0,0,0),angle=0):
    src=MOD[key];obj=bpy.data.objects.new(key,src.data);collection.objects.link(obj)
    obj.parent=parent;obj.location=pos;obj.rotation_euler.z=angle;obj['module_id']=src.name
    return obj

def assembly(name,grade,offset):
    c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c)
    root=bpy.data.objects.new(name,None);c.objects.link(root);root['grade']=grade;root['units']='metres'
    p=lambda key,pos=(0,0,0),angle=0:place(c,root,key,pos,angle)
    if grade=='retail':
        p('SellerShelter_3m');p('BottleRack_2m',(0,-.02,0));p('SandBucket',(1.5,.1,0));p('ExtinguisherCabinet',(-1.4,.2,0))
    elif grade=='small':
        p('KioskShell_3x2m',(0,1,0));p('MiniDispenser',(0,.85,.20));p('PumpIsland_3m',(0,-2,0))
        p('StandardDispenser',(0,-2,.20));p('PricePylon_4m',(3,.5,0));p('EntrySign',(-3,-3,0))
        p('ExtinguisherCabinet',(-1.1,.7,.20));p('SandBucket',(1.1,.7,.20))
        for x in (-4,0,4):
            for y in (-2,2):p('ForecourtTile_4m',(x,y,-.01))
    else:
        for x in (-4,0,4):
            for y in (-2,2):p('CanopyTile_4m',(x,y,4.6))
            for y in (-4,4):p('CanopyFascia_4m',(x,y,4.6))
        for x in (-6,6):
            for y in (-2,2):p('CanopyFascia_4m',(x,y,4.6),math.pi/2)
        for x in (-4,4):
            p('CanopyColumn_4m',(x,0,0));p('PumpIsland_3m',(x,0,0));p('TwinDispenser',(x,0,.20))
            for xx in (x-1.35,x+1.35):p('Bollard_1m',(xx,0,.20))
        p('Shop_6x4m',(0,8,0));p('PricePylon_4m',(-8,-4,0));p('EntrySign',(8,-4,0))
        p('AirWaterPoint',(7,5,0));p('ExtinguisherCabinet',(-7,5,0));p('SandBucket',(-7.7,5,0))
        p('SpeedHump_4m',(4,-6,0));p('SpeedHump_4m',(-4,-6,0))
        for x in range(-8,9,4):
            for y in range(-4,9,4):p('ForecourtTile_4m',(x,y,-.01))
        for x in range(-7,8,2):p('CurbStraight_2m',(x,10.1,0))
    root.location=offset;return c,root

def export(objects,path):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:obj.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH','EMPTY'},
        axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,
        bake_anim=False,add_leaf_bones=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP')

def main():
    for p in (OUT,OUT/'FBX',OUT/'Assemblies',DOC):p.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    kit.PALETTE.update({'Rubber':(48,53,56),'Cream':(240,235,205),'BottleGreen':(83,148,95),'BottleOlive':(127,158,83)})
    kit.init_materials();kit._LIB=bpy.data.collections.new('LIBRARY — Fuel modules at origin');scene.collection.children.link(kit._LIB)
    modules()
    for key,obj in MOD.items():export([obj],OUT/'FBX'/f'{obj.name}.fbx')
    examples=[];assembly_collections={}
    for name,grade,offset in [('ASM_Fuel_Retail','retail',(-15,-5,0)),('ASM_Fuel_Small','small',(-7,-5,0)),('ASM_Fuel_Large','large',(12,2,0))]:
        c,root=assembly(name,grade,offset);assembly_collections[grade]=c;root.location=(0,0,0)
        bpy.context.view_layer.update();export(list(c.objects),OUT/'Assemblies'/f'{name}.fbx')
        points=[obj.matrix_world@Vector(v) for obj in c.objects if obj.type=='MESH' for v in obj.bound_box]
        lo=[min(v[i] for v in points) for i in range(3)];hi=[max(v[i] for v in points) for i in range(3)]
        examples.append(dict(id=name,grade=grade,bounds_min=lo,bounds_max=hi,modules=len(c.objects)-1))
        root.location=offset
    kit._LIB.hide_render=True;kit._LIB.hide_viewport=True
    studio=bpy.data.collections.new('REVIEW — excluded from exports');scene.collection.children.link(studio)
    b=kit.Builder();b.box((0,0,-.24),(100,100,.3),'Cream',0)
    ground=b.finish('Studio ground','review','Review only');kit._LIB.objects.unlink(ground);studio.objects.link(ground)
    kit._RECORDS.pop()
    scene.world=bpy.data.worlds.new('Fuel studio');scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.73,.81,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.65
    bpy.ops.object.light_add(type='SUN',location=(0,0,20));sun=bpy.context.object;sun.data.energy=2.4;sun.data.angle=.12;sun.rotation_euler=(.6,-.35,-.4)
    bpy.ops.object.camera_add();camera=bpy.context.object;scene.camera=camera;camera.data.type='ORTHO'
    scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True
    scene.render.resolution_x=1500;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX'
    def camera_at(target,scale):
        camera.location=Vector(target)+Vector((23,-36,29));camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale
    camera_at((3,1,1),53)
    bpy.ops.object.select_all(action='DESELECT')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':area.spaces.active.shading.color_type='MATERIAL';area.spaces.active.region_3d.view_perspective='CAMERA'
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MIKROLET_Fuel_Stations.blend'))
    for name,target,scale in [('fuel-kit-overview',(3,1,1),53),('retail-detail',(-15,-5,1.2),5.2),('small-detail',(-7,-5,1.8),16),('large-detail',(12,4,1.5),32)]:
        for grade,c in assembly_collections.items():c.hide_render=name!='fuel-kit-overview' and not name.startswith(grade)
        camera_at(target,scale);scene.render.filepath=str(DOC/f'{name}.png');bpy.ops.render.render(write_still=True)
    (DOC/'module-inventory.json').write_text(json.dumps(dict(reference='FUEL-01 user image',units='metres',module_count=len(RECORDS),modules=RECORDS,assemblies=examples,
        finish='Matte shared palette; opaque bottles and glass; modeled detail and generic English text; no final brand logo',
        anchors='Blender XYZ, metres; +Z up, -Y service front; export FBX -Z forward +Y up'),indent=2))
    print('FUEL_STATION_KIT_READY',len(RECORDS),flush=True)

if __name__=='__main__':main()
