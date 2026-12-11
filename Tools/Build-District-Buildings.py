"""Reference-based modular architecture for MIKROLET, Blender 4.2.

BLD-02 vernacular, BLD-03 market, BLD-04 modern, BLD-05 public school,
BLD-06 elite school. Importing this module only defines helpers; main builds
the editable kit, individual FBX meshes, assembly examples and review renders.
"""
import bpy
import bmesh
import math
import json
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/World/Prepared/District-Buildings'
DOC=ROOT/'Documentation/District-Buildings'
PALETTE={
    'Plaster':(234,227,208),'Mint':(115,154,132),'Ochre':(220,188,120),
    'BlueRoof':(83,116,137),'Rust':(163,116,86),'Wood':(139,102,66),
    'Canvas':(63,111,146),'Glass':(66,100,111),'Steel':(111,125,127),
    'Navy':(62,82,106),'Stone':(176,173,155),'Leaf':(104,143,76),
    'ProduceRed':(197,102,75),'White':(242,235,214),'Red':(198,64,58),
}
_MATS={};_LIB=None;_RECORDS=[];_MODULES={}


def init_materials():
    for name,rgb in PALETTE.items():
        def linear(c):
            c/=255
            return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
        m=bpy.data.materials.new('DK_'+name)
        m.diffuse_color=tuple(linear(c) for c in rgb)+(1,)
        m.use_nodes=True
        bsdf=m.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value=m.diffuse_color
        bsdf.inputs['Roughness'].default_value=.83
        _MATS[name]=m


class Builder:
    def __init__(self):
        self.bm=bmesh.new();self.slots=[]

    def slot(self,name):
        if name not in self.slots:self.slots.append(name)
        return self.slots.index(name)

    def add(self,vertices,faces,material,transform=None):
        transform=transform or Matrix.Identity(4)
        vs=[self.bm.verts.new(transform@Vector(p)) for p in vertices]
        for face in faces:
            f=self.bm.faces.new([vs[i] for i in face]);f.material_index=self.slot(material)

    def box(self,center,size,material='Plaster',bevel=.012,rotation=None):
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
        bmesh.ops.scale(bm,vec=size,verts=list(bm.verts))
        if bevel:
            bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(bevel,min(size)*.18),segments=1,affect='EDGES')
        matrix=Matrix.Translation(Vector(center))
        if rotation is not None:
            matrix=matrix@(rotation.to_4x4() if len(rotation)==3 else rotation)
        mapping={v:self.bm.verts.new(matrix@v.co) for v in bm.verts}
        for f in bm.faces:
            face=self.bm.faces.new([mapping[v] for v in f.verts]);face.material_index=self.slot(material)
        bm.free()

    def beam(self,a,b,width,material='Wood'):
        a,b=Vector(a),Vector(b);delta=b-a
        self.box((a+b)/2,(width,width,delta.length),material,.008,
                 delta.to_track_quat('Z','Y').to_matrix())

    def cylinder(self,center,radius,depth,material='Steel',sides=16,rotation=None):
        vs=[(radius*math.cos(i*math.tau/sides),radius*math.sin(i*math.tau/sides),z)
            for z in (-depth/2,depth/2) for i in range(sides)]
        faces=[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
        faces += [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
        matrix=Matrix.Translation(Vector(center))
        if rotation is not None:matrix=matrix@rotation.to_4x4()
        self.add(vs,faces,material,matrix)

    def blob(self,center,size,material='Leaf'):
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1)
        bmesh.ops.scale(bm,vec=size,verts=list(bm.verts))
        mapping={v:self.bm.verts.new(v.co+Vector(center)) for v in bm.verts}
        for f in bm.faces:
            face=self.bm.faces.new([mapping[v] for v in f.verts]);face.material_index=self.slot(material)
        bm.free()

    def finish(self,name,reference,description,anchors=None):
        bmesh.ops.recalc_face_normals(self.bm,faces=list(self.bm.faces))
        data=bpy.data.meshes.new(name);self.bm.to_mesh(data);self.bm.free()
        for m in self.slots:data.materials.append(_MATS[m])
        obj=bpy.data.objects.new(name,data);_LIB.objects.link(obj)
        obj['module_id']=name;obj['reference_id']=reference;obj['description']=description
        obj['anchors_blender_xyz']=json.dumps(anchors or {'origin':[0,0,0]})
        bpy.ops.object.select_all(action='DESELECT');obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.025)
        bpy.ops.object.mode_set(mode='OBJECT');obj.select_set(False)
        data.calc_loop_triangles()
        assert len(data.loop_triangles)<=6000,(name,len(data.loop_triangles))
        assert all(p.area>1e-10 for p in data.polygons),(name,'degenerate face')
        lo=[min(v.co[i] for v in data.vertices) for i in range(3)]
        hi=[max(v.co[i] for v in data.vertices) for i in range(3)]
        _RECORDS.append(dict(id=name,reference=reference,description=description,
            triangles=len(data.loop_triangles),materials=len(self.slots),bounds_min=lo,bounds_max=hi,
            anchors_blender_xyz=anchors or {'origin':[0,0,0]},uv_layers=len(data.uv_layers)))
        _MODULES[name]=obj
        return obj


WALL={'left':[0,0,0],'right':[2,0,0],'top_left':[0,0,3],'top_right':[2,0,3]}


def panel(builder,x1,x2,z1,z2,material='Plaster'):
    if x2>x1 and z2>z1:builder.box(((x1+x2)/2,0,(z1+z2)/2),(x2-x1,.18,z2-z1),material,0)


def wall(opening=None,base='Plaster',band=None):
    b=Builder()
    if opening:
        x1,x2,z1,z2=opening
        panel(b,0,x1,0,3,base);panel(b,x2,2,0,3,base)
        panel(b,x1,x2,0,z1,base);panel(b,x1,x2,z2,3,base)
    else:panel(b,0,2,0,3,base)
    if band:
        # Separate skirt in front of plaster, without coplanar top/bottom faces.
        height=.72
        if opening and opening[2]==0:
            for x1,x2 in ((0,opening[0]),(opening[1],2)):
                b.box(((x1+x2)/2,-.105,height/2),(x2-x1,.035,height),band,0)
        else:b.box((1,-.105,height/2),(2,.035,height),band,0)
    return b


def frame(b,x1,x2,z1,z2,color='Mint'):
    for x in (x1-.04,x2+.04):b.box((x,-.125,(z1+z2)/2),(.08,.08,z2-z1),color)
    for z in (z1-.04,z2+.04):b.box(((x1+x2)/2,-.125,z),(x2-x1+.16,.08,.08),color)


def window(style):
    x1,x2,z1,z2=.28,1.72,.94,2.52
    trim={'VER':'Wood','SCH':'Mint','ELT':'Navy','MOD':'Steel'}[style]
    b=wall((x1,x2,z1,z2),band='Mint' if style=='SCH' else None)
    frame(b,x1,x2,z1,z2,trim)
    b.box((1,0,(z1+z2)/2),(x2-x1-.02,.04,z2-z1-.02),'Glass',0)
    for x in (.76,1.24):b.box((x,-.06,1.73),(.045,.06,1.55),trim,.003)
    b.box((1,-.06,2.2),(1.44,.06,.045),trim,.003)
    if style=='VER':
        for x in (.14,1.86):
            b.box((x,-.20,1.73),(.21,.075,1.66),'Wood')
            for i in range(8):b.box((x,-.247,1.03+i*.19),(.18,.025,.04),'Rust',.003)
        for z in (.82,2.65):b.box((1,-.17,z),(1.75,.17,.10),'Mint')
    return b


def door(style):
    opening=(.4,1.6,0,2.45);trim='Mint' if style=='SCH' else 'Navy' if style=='ELT' else 'Wood'
    b=wall(opening,base='Ochre' if style=='VER' else 'Plaster',band='Mint' if style in ('SCH','VER') else None)
    frame(b,*opening,trim)
    if style in ('VER','SCH'):
        b.box((1,0,1.21),(1.16,.07,2.4),'Wood')
        for x in (.7,1.3):
            for z in (.65,1.72):b.box((x,-.05,z),(.43,.025,.8),'Rust',.008)
    else:
        for x in (.7,1.3):b.box((x,0,1.21),(.56,.045,2.4),'Glass',0)
        b.box((1,-.04,1.2),(.045,.05,2.4),trim,.002)
    for x in (.92,1.08):b.box((x,-.095,1.15),(.028,.06,.32),'Steel',.004)
    return b


def roof(patched=False):
    b=Builder()
    # Wave cross-section strips follow pitch; ends remain exactly at Y=0/2.
    for side in (0,1):
        for patch in range(4):
            for row in range(2):
                x0=-.18+patch*.545 if side==0 else 2+patch*.545
                verts=[]
                for y in (row,row+1):
                    for i in range(13):
                        t=i/12;x=x0+t*.545
                        z=(x+.18)/2.18*1.1 if side==0 else (4.18-x)/2.18*1.1
                        z+=.022*math.sin(t*math.pi*6)
                        verts.append((x,y,z))
                # A closed thin plate, separately colored but sharing edges.
                n=len(verts);verts += [(x,y,z-.045) for x,y,z in verts]
                faces=[]
                for i in range(12):
                    faces += [(i,i+1,14+i,13+i),(26+i,39+i,40+i,27+i)]
                faces += [(0,13,39,26),(12,38,51,25)]
                for i in range(12):
                    faces += [(i,26+i,27+i,i+1),(13+i,14+i,40+i,39+i)]
                color='Rust' if patched and (patch+row+side*2)%5==1 else 'Steel' if patched and (patch+row)%4==2 else 'BlueRoof'
                b.add(verts,faces,color)
    b.beam((2,0,1.12),(2,2,1.12),.09,'Steel')
    for x in (-.18,4.18):b.beam((x,0,.015),(x,2,.015),.10,'Wood' if patched else 'Navy')
    return b


def railing(b,width=2,projection=1,glass=False,style='Wood'):
    b.box((width/2,-projection/2,.08),(width,projection,.16),'Stone',0)
    if glass:
        b.box((width/2,-projection+.07,.65),(width-.12,.045,.9),'Glass',.004)
        for x in (.08,width-.08):b.box((x,-projection+.07,.65),(.06,.06,1),style)
    else:
        for i in range(9):b.box((i*width/8,-projection+.06,.63),(.055,.065,.9),style,.004)
    b.box((width/2,-projection+.06,1.1),(width,.09,.08),style)
    for x in (.06,width-.06):b.box((x,-projection/2,.63),(.06,projection,.06),style,.004)


def make_modules():
    global _LIB
    _LIB=bpy.data.collections.new('DK_SOURCE_MODULES — local origin')
    bpy.context.scene.collection.children.link(_LIB)
    init_materials()
    def done(b,name,ref,desc,anchors=None):return b.finish('DK_'+name,ref,desc,anchors)
    for style,ref in [('VER','BLD-02'),('SCH','BLD-05'),('ELT','BLD-06')]:
        done(window(style),style+'_Window_2m',ref,'Distinctive shutter/classroom/academic window bay',WALL)
        done(door(style),style+'_Door_2m',ref,'Door bay with real wall opening and separate door geometry',WALL)
    done(wall(base='Ochre',band='Mint'),'VER_OchreWall_2m','BLD-02','Ochre plaster with teal skirt',WALL)
    b=wall((.12,1.88,0,2.5),base='Ochre',band='Mint')
    frame(b,.12,1.88,0,2.5,'Mint')
    for x in (.28,1.72):
        for i in range(3):b.box((x,-.1-i*.045,1.2),(.12,.08,2.4),'Steel')
    done(b,'VER_FoldingFront_2m','BLD-02','Folded shop-door stacks; central opening stays clear',WALL)
    b=Builder();railing(b,projection=.8)
    done(b,'VER_Balcony_2m','BLD-02','Projecting timber balcony',WALL)
    b=Builder()
    # Diagonal corner from (0,2) to (2,0), compatible with two removed wall bays.
    b.beam((0,2,0),(0,2,3),.20,'Plaster');b.beam((2,0,0),(2,0,3),.20,'Plaster')
    b.beam((0,2,2.75),(2,0,2.75),.24,'Mint')
    b.box((1,1,1.34),(2.6,.05,2.63),'Glass',0,Matrix.Rotation(-math.pi/4,3,'Z'))
    b.beam((1,1,0),(1,1,2.65),.06,'Wood')
    done(b,'VER_CornerChamfer_2m','BLD-02','45-degree corner storefront, not a rectangular pasted facade',
         {'left':[0,2,0],'right':[2,0,0]})
    b=Builder();b.beam((0,2,.24),(2,0,.24),.32,'Plaster');b.beam((0,2,.06),(2,0,.06),.12,'Mint')
    done(b,'VER_CornerParapet_2m','BLD-02','Diagonal cornice over the chamfer',{'left':[0,2,0],'right':[2,0,0]})
    b=Builder()
    b.add([(0,2,0),(2,0,0),(2,2,0),(0,2,.18),(2,0,.18),(2,2,.18)],
          [(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],'Stone')
    done(b,'VER_CornerFloor_2m','BLD-02','Triangular slab matching the chamfered storefront and roof')

    b=Builder()
    for x in (0,4):
        b.box((x,0,.18),(.32,.32,.36),'Stone')
        b.box((x,0,1.64),(.17,.17,2.56),'Wood')
        b.beam((x,0,2.3),(x+(.6 if x==0 else -.6),0,3),.10)
    b.beam((0,0,3),(4,0,3),.18)
    b.beam((0,0,3),(2,0,4.03),.14);b.beam((2,0,4.03),(4,0,3),.14)
    b.beam((2,0,3),(2,0,4.03),.10)
    done(b,'MKT_TrussFrame_4m','BLD-03','Braced timber truss and stone-foot posts',{'left':[0,0,0],'right':[4,0,0]})
    done(roof(True),'MKT_PatchedRoof_4x2m','BLD-03','Corrugated geometry with blue, grey and rust-colored metal patches',
         {'front':[0,0,0],'back':[0,2,0]})
    b=Builder();b.box((1,0,.42),(2,.68,.84),'Steel',0)
    for i in range(8):
        for j in range(3):b.box((.125+i*.25,-.35,.14+j*.25),(.23,.035,.23),'Plaster',.003)
    b.box((1,0,.88),(2.06,.76,.10),'Stone')
    for x in (.08,1.92):b.box((x,0,.99),(.12,.76,.12),'Stone')
    for y in (-.32,.32):b.box((1,y,.99),(1.74,.12,.12),'Stone')
    done(b,'MKT_TiledCounter_2m','BLD-03','Wet-market counter with tile grid and recessed tray')
    b=Builder()
    for x in (.1,1.9):
        for y in (-.3,.3):b.box((x,y,.4),(.09,.09,.8),'Wood')
    b.box((1,0,.84),(2,.8,.10),'Wood')
    for i in range(3):
        xx=.34+i*.66;b.box((xx,0,.94),(.59,.62,.12),'Rust')
        for yy in (-.25,.25):b.box((xx,yy,1.06),(.59,.055,.18),'Wood')
        for j in range(5):b.blob((xx-.18+(j%3)*.18,-.12+(j//3)*.23,1.1),(.095,.09,.09),'ProduceRed' if i%2 else 'Leaf')
    done(b,'MKT_ProduceTable_2m','BLD-03','Raised produce crates, timber table and low-poly goods')
    b=Builder()
    for x in (.08,1.92):
        for y in (-.22,.22):b.box((x,y,1),(.055,.055,2),'Steel',.003)
    for z in (.25,.95,1.65):
        b.box((1,0,z),(1.9,.5,.06),'Steel',.004)
        for x in (.4,1,1.6):b.box((x,0,z+.16),(.48,.38,.26),'Wood')
    done(b,'MKT_Rack_2m','BLD-03','Three-shelf metal rack with crates')
    b=Builder();b.box((1,-.55,2.55),(2,1.1,.055),'Canvas',.008,Matrix.Rotation(.13,3,'X'))
    for i in range(10):b.box((.1+i*.2,-1.08,2.38),(.19,.05,.20),'Canvas',.025)
    for x in (.1,1.9):b.beam((x,0,2.1),(x,-1.05,2.48),.04)
    done(b,'MKT_BlueAwning_2m','BLD-03','Blue fabric canopy and scalloped valance',WALL)
    b=Builder()
    for x in (.2,1.8):b.box((x,0,.25),(.12,.4,.5),'Wood')
    for y in (-.16,0,.16):b.box((1,y,.54),(2,.14,.075),'Wood')
    done(b,'MKT_Bench_2m','BLD-03','Three-plank market bench')

    b=Builder();b.box((1,-.7,.08),(2,1.4,.16),'Stone',0)
    b.box((0,-1.3,1.5),(.16,.16,3),'Plaster')
    b.box((0,-1.3,.32),(.22,.22,.64),'Mint')
    b.box((1,-1.3,2.97),(2,.18,.18),'Plaster',0)
    b.box((1,-.7,3.12),(2,1.52,.07),'BlueRoof',0,Matrix.Rotation(.10,3,'X'))
    done(b,'SCH_Corridor_2m','BLD-05','Covered school corridor with mint-foot column; 1.4m projection',WALL)
    b=Builder()
    for x in (0,6):
        b.box((x,0,1.8),(.44,.44,3.6),'Plaster')
        for z in (.35,3.5):b.box((x,0,z),(.53,.53,.25),'Mint')
    # Segmented curved lintel, all parts follow the same continuous arch.
    for i in range(20):
        x1=i*.3;x2=(i+1)*.3
        z1=3.35+.45*math.sin(math.pi*x1/6);z2=3.35+.45*math.sin(math.pi*x2/6)
        b.beam((x1,0,z1),(x2,0,z2),.28,'Mint')
        b.beam((x1,0,z1-.19),(x2,0,z2-.19),.22,'Plaster')
    done(b,'SCH_GateArch_6m','BLD-05','Open mint-and-white arched school gate; clear vehicle entry',
         {'left':[0,0,0],'right':[6,0,0]})
    b=Builder();b.box((1,0,.35),(2,.14,.7),'Plaster',0)
    b.box((1,0,.8),(2,.15,.10),'Mint',0)
    for i in range(9):b.box((i*.25,0,1.25),(.045,.055,.85),'Steel',.003)
    b.box((1,0,1.63),(2,.06,.055),'Steel',0)
    done(b,'SCH_Fence_2m','BLD-05','Low wall and metal-bar school fence',{'left':[0,0,0],'right':[2,0,0]})
    b=Builder()
    for x in (.15,1.85):b.box((x,0,.95),(.09,.10,1.9),'Wood')
    b.box((1,0,1.65),(2,.10,1.05),'Wood')
    b.box((1,-.065,1.65),(1.82,.025,.88),'Stone',0)
    for x,z in ((.5,1.7),(1.1,1.8),(1.55,1.5)):b.box((x,-.084,z),(.35,.012,.32),'White',0)
    done(b,'SCH_NoticeBoard_2m','BLD-05','Timber noticeboard with neutral paper geometry')
    b=Builder();b.box((0,0,.16),(.65,.65,.32),'Stone')
    b.cylinder((0,0,2.65),.035,5,'Steel',10)
    for half,color in ((0,'Red'),(1,'White')):
        verts=[]
        for z in (4.8-half*.42,4.38-half*.42):
            for i in range(9):
                t=i/8;verts.append((t*1.3,.10*math.sin(t*math.pi*2),z-.08*t))
        b.add(verts,[(i,i+1,10+i,9+i) for i in range(8)],color)
    done(b,'SCH_FlagPole_5m','BLD-05','Static red-white Indonesian flag and ground plinth')

    done(wall(),'MOD_SolidWall_2m','BLD-04','White modern wall bay',WALL)
    b=Builder();b.box((1,0,1.5),(1.94,.045,2.94),'Glass',0)
    for x in (0,1,2):b.box((x,-.05,1.5),(.07,.10,3),'Steel',0)
    for z in (0,.9,2.1,3):b.box((1,-.05,z),(2,.10,.07),'Steel',0)
    done(b,'MOD_CurtainGlass_2m','BLD-04','Full-height opaque stylized curtain glazing',WALL)
    b=Builder();b.box((1,0,1.5),(1.94,.045,2.94),'Glass',0)
    for x in (0,1,2):b.box((x,-.05,1.5),(.07,.10,3),'Steel',0)
    for z in (0,2.4,3):b.box((1,-.05,z),(2,.10,.07),'Steel',0)
    for x in (.9,1.1):b.box((x,-.13,1.25),(.035,.09,.42),'Steel')
    done(b,'MOD_GlassDoor_2m','BLD-04','Double glazed entry and transom',WALL)
    b=window('MOD')
    for i in range(9):b.box((1,-.18,1.03+i*.17),(1.4,.13,.045),'Steel',.003,Matrix.Rotation(.2,3,'X'))
    done(b,'MOD_LouvreWindow_2m','BLD-04','Ventilation louvre bay',WALL)
    b=Builder()
    for i in range(13):b.box((.07+i*.155,-.16,1.5),(.065,.16,3),'Wood',.005)
    done(b,'MOD_TimberScreen_2m','BLD-04','Vertical timber sun-screen overlay',WALL)
    b=Builder();railing(b,glass=True,style='Steel')
    done(b,'MOD_GlassBalcony_2m','BLD-04','Projecting glass-guard balcony, opaque miniature glass',WALL)
    b=Builder()
    for x in (0,4):b.box((x,-1.8,1.5),(.22,.22,3),'Plaster')
    b.box((2,-.95,3.15),(4.3,2.1,.24),'Plaster')
    b.box((2,-1,3.29),(4,1.8,.025),'Glass',0)
    for x in (1,2,3):b.box((x,-1,3.32),(.05,1.8,.045),'Steel',0)
    done(b,'MOD_EntryPortal_4m','BLD-04','Two-column entry and framed glass canopy')
    b=Builder()
    for x in (0,4):
        for y in (0,-2):b.box((x,y,1.45),(.13,.13,2.9),'Wood')
    for y in (0,-2):b.box((2,y,2.9),(4.2,.15,.16),'Wood')
    for i in range(11):b.box((i*.4,-1,3.03),(.12,2.2,.15),'Wood')
    done(b,'MOD_Pergola_4x2m','BLD-04','Open timber cafe pergola')
    b=Builder();b.box((1,0,.25),(2,.55,.5),'Stone')
    b.box((1,0,.52),(1.85,.4,.06),'Wood')
    for x in (.3,.75,1.2,1.65):b.blob((x,0,.69),(.28,.23,.22),'Leaf')
    done(b,'MOD_Planter_2m','BLD-04','Low facade planter with modeled foliage')
    b=Builder();b.box((1,0,.38),(1.7,1,.76),'Steel')
    for i in range(7):b.box((1,-.515,.14+i*.08),(1.45,.025,.025),'Navy',.002)
    b.cylinder((1,0,.78),.34,.04,'Navy',24)
    for i in range(4):
        a=i*math.pi/2
        b.box((1,0,.81),(.48,.055,.03),'Steel',.003,Matrix.Rotation(a,3,'Z'))
    done(b,'MOD_RooftopHVAC_2m','BLD-04','Roof plant with grille and fan')
    b=Builder();b.box((1,0,.12),(2,.20,.24),'Navy',0);b.box((1,0,.34),(2,.18,.20),'Plaster',0)
    done(b,'MOD_Parapet_2m','BLD-04','White parapet and navy fascia',{'left':[0,0,0],'right':[2,0,0]})
    b=Builder();b.box((1,1,.08),(2,2,.16),'Stone',0)
    done(b,'MOD_RoofTile_2x2m','BLD-04','Flush grey roof-deck tile',{'origin':[0,0,0],'opposite':[2,2,0]})
    b=Builder()
    rotation=Matrix.Rotation(.15,3,'X')
    b.box((1,.5,.16),(1.9,1,.065),'Steel',.004,rotation)
    for x in (.53,1.47):
        for y in (.27,.73):b.box((x,y,.21),( .89,.43,.02),'Navy',.002,rotation)
    done(b,'MOD_SolarPanel_2m','BLD-06','Framed rooftop solar panel set')
    b=Builder();b.box((1,0,.78),(1.35,.7,.08),'Wood')
    for x in (.5,1.5):
        b.box((x,0,.39),(.06,.06,.78),'Steel')
        for y in (-.62,.62):
            b.box((x,y,.43),(.4,.4,.055),'Wood')
            b.box((x,y,.22),(.07,.07,.44),'Steel')
    done(b,'MOD_CafeSet_2m','BLD-04','Table and four stools for cafe terraces')

    b=Builder();railing(b,projection=1.2,style='Steel')
    b.box((0,-1.1,1.6),(.18,.18,2.85),'Plaster')
    b.box((1,-1.1,3),(2,.20,.16),'Plaster',0)
    done(b,'ELT_Corridor_2m','BLD-06','Upper academic corridor with metal rails and white columns',WALL)
    b=Builder()
    for x in (0,6):
        b.box((x,0,1.9),(.58,.5,3.8),'Stone')
        for z in (.25,3.55):b.box((x,0,z),(.68,.62,.3),'Plaster')
    b.box((3,0,3.7),(6,.44,.32),'Navy')
    b.box((3,0,3.99),(6.75,.75,.26),'Plaster')
    done(b,'ELT_GatePortal_6m','BLD-06','Open modern school portal, stone piers and navy lintel')
    done(roof(False),'ELT_MetalRoof_4x2m','BLD-06','Clean blue standing-seam roof, 4m span, 2m repeat',
         {'front':[0,0,0],'back':[0,2,0]})
    b=Builder()
    for i in range(18):
        height=(i+1)*3.18/18
        b.box((.75,.125+i*.25,height/2),(1.5,.25,height),'Stone',0)
    for x in (0,1.5):
        b.beam((x,0,1),(x,4.5,4.18),.055,'Steel')
        for i in range(5):
            y=i*1.125;z=y/4.5*3.18
            b.box((x,y,z+.5),(.045,.045,1),'Steel',.002)
    done(b,'ELT_StairFlight_3m','BLD-06','18-step external stair: 3.18m rise and 4.5m run',
         {'bottom':[0,0,0],'top':[0,4.5,3.18]})
    b=Builder();b.box((1,1,1.1),(1.7,1.7,2.2),'Plaster')
    b.box((1,1,.16),(2,2,.32),'Navy');b.box((1,1,2.2),(2.05,2.05,.22),'Navy')
    b.cylinder((1,.12,1.2),.60,.045,'White',32,Matrix.Rotation(math.pi/2,3,'X'))
    for i in range(12):
        a=i*math.tau/12
        b.box((1+.47*math.sin(a),.08,1.2+.47*math.cos(a)),(.04,.025,.10),'Navy',.001,Matrix.Rotation(a,3,'Y'))
    b.beam((1,.04,1.2),(1,.04,1.57),.035,'Navy')
    b.beam((1,.03,1.2),(1.26,.03,1.08),.045,'Navy')
    # Small hip roof is actual geometry, not a raster logo or icon.
    b.add([(0,0,2.32),(2,0,2.32),(2,2,2.32),(0,2,2.32),(1,1,3.12)],
          [(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],'BlueRoof')
    done(b,'ELT_ClockTower_2m','BLD-06','Academic clock-tower landmark with modeled dial and hands')
    return _MODULES


def put(module,position,modules,col,parent,rotation=0):
    obj=bpy.data.objects.new(module,modules[module].data);col.objects.link(obj)
    obj.parent=parent;obj.location=position;obj.rotation_euler.z=rotation
    obj['source_module']=module
    return obj


def assemble(parent,col,modules,style,w,d,floors=1):
    """All positions local to existing footprint; adds style-specific architecture."""
    def p(name,pos,rot=0):return put(name,pos,modules,col,parent,rot)
    corner=style in ('CornerShop','MarketCorner')
    market=style in ('MarketDry','MarketWet')
    school=style=='PublicSchool'
    elite=style in ('EliteAdmin','EliteAcademic','CivicHall')
    modern=style in ('ModernOffice','ModernRetail','ModernHotel','ModernCafe') or elite
    ver=not(market or school or modern)
    for floor in range(floors):
        z=floor*3.18
        for x in range(0,w,2):
            for y in range(0,d,2):
                p('DK_VER_CornerFloor_2m' if corner and x==0 and y==0 else 'BLD_Floor_2x2m',(x,y,z))
        if market:
            for x in range(0,w+1,4):p('DK_MKT_TrussFrame_4m',(x,0,z+.18),math.pi/2)
            for x in range(0,w,2):
                p('DK_MKT_TiledCounter_2m' if style=='MarketWet' else 'DK_MKT_ProduceTable_2m',(x,.6,z+.18))
                if x%4==0:p('DK_MKT_BlueAwning_2m',(x,0,z+.18))
            for x in range(1,w,6):p('DK_MKT_Rack_2m',(x,d-.45,z+.18))
            continue
        for x in range(0,w,2):
            if corner and x==0:continue
            if school:front='DK_SCH_Door_2m' if x%8==0 else 'DK_SCH_Window_2m'
            elif elite:front='DK_ELT_Door_2m' if x%8==0 else 'DK_ELT_Window_2m'
            elif modern:front='DK_MOD_GlassDoor_2m' if floor==0 and x%8==0 else 'DK_MOD_CurtainGlass_2m'
            else:front='DK_VER_FoldingFront_2m' if floor==0 and style in ('VernacularShop','CornerShop','MarketCorner') else 'DK_VER_Door_2m' if floor==0 and x==0 else 'DK_VER_Window_2m'
            p(front,(x,0,z+.18))
            if school:p('DK_SCH_Corridor_2m',(x,0,z+.18))
            if style=='EliteAcademic':p('DK_ELT_Corridor_2m',(x,0,z+.18))
            if modern and not elite and floor>0:
                if x%6==2:p('DK_MOD_TimberScreen_2m',(x,0,z+.18))
                if style=='ModernHotel' or x%6==0:p('DK_MOD_GlassBalcony_2m',(x,0,z))
            if ver and floor>0 and x%4==0:p('DK_VER_Balcony_2m',(x,0,z))
            if ver and floor==0 and style in ('VernacularShop','MarketCorner'):p('DK_MKT_BlueAwning_2m',(x,0,z+.18))
        if corner:p('DK_VER_CornerChamfer_2m',(0,0,z+.18))
        for x in range(0,w,2):p('DK_MOD_SolidWall_2m' if modern else 'DK_VER_OchreWall_2m' if ver else 'BLD_WallSolid_2m',(w-x,d,z+.18),math.pi)
        for y in range(0,d,2):
            mod='DK_ELT_Window_2m' if elite else 'DK_SCH_Window_2m' if school else 'DK_MOD_LouvreWindow_2m' if modern else 'DK_VER_Window_2m'
            p(mod,(w,y,z+.18),math.pi/2)
            if not(corner and y==d-2):p(mod,(0,d-y,z+.18),-math.pi/2)
            if school and d>w:p('DK_SCH_Corridor_2m',(w,y,z+.18),math.pi/2)
        for x,y in ((0,0),(w,0),(w,d),(0,d)):
            if not(corner and x==0 and y==0):p('BLD_Column_3m',(x,y,z+.18))
    top=floors*3.18
    gable=market or school or style in ('VernacularHome','VernacularShop','EliteAcademic')
    if gable:
        roof_id='DK_ELT_MetalRoof_4x2m' if style=='EliteAcademic' else 'DK_MKT_PatchedRoof_4x2m'
        if w==4:
            for y in range(0,d,2):p(roof_id,(0,y,top))
            if not market:
                p('BLD_GableEnd_4m',(0,0,top));p('BLD_GableEnd_4m',(4,d,top),math.pi)
        else:
            for y in range(0,d,4):
                for x in range(0,w,2):p(roof_id,(x+2,y,top),math.pi/2)
                if not market:
                    p('BLD_GableEnd_4m',(w,y,top),math.pi/2);p('BLD_GableEnd_4m',(0,y+4,top),-math.pi/2)
    else:
        for x in range(0,w,2):
            for y in range(0,d,2):
                p('DK_VER_CornerFloor_2m' if corner and x==0 and y==0 else 'DK_MOD_RoofTile_2x2m',(x,y,top))
            if not(corner and x==0):p('DK_MOD_Parapet_2m',(x,0,top+.16))
            p('DK_MOD_Parapet_2m',(w-x,d,top+.16),math.pi)
        for y in range(0,d,2):
            p('DK_MOD_Parapet_2m',(w,y,top+.16),math.pi/2)
            if not(corner and y==d-2):p('DK_MOD_Parapet_2m',(0,d-y,top+.16),-math.pi/2)
        if corner:p('DK_VER_CornerParapet_2m',(0,0,top+.16))
    if modern:
        if style!='EliteAcademic':p('DK_MOD_RooftopHVAC_2m',(w-3,d-1.5,top+.16))
        if style in ('EliteAdmin','CivicHall'):
            p('DK_ELT_ClockTower_2m',(w/2-1,d/2-1,top+.16))
        if style=='EliteAdmin':
            for x in (2,5):p('DK_MOD_SolarPanel_2m',(x,d-2,top+.17))
        if style in ('ModernOffice','ModernRetail','ModernHotel','EliteAdmin','CivicHall'):
            p('DK_MOD_EntryPortal_4m',(0,0,.18))
            if w>=12:p('DK_MOD_Planter_2m',(w-3,-.45,.18))
        if style=='ModernCafe':
            for x in range(0,w,4):
                p('DK_MOD_Pergola_4x2m',(x,0,.18));p('DK_MOD_CafeSet_2m',(x+1,-1,.18))
        if style=='EliteAcademic':
            for floor in range(floors-1):p('DK_ELT_StairFlight_3m',(w+.15,0,.18+floor*3.18))
    if market:
        for x in range(1,w,6):p('DK_MKT_Bench_2m',(x,-.8,.18))


def load_base():
    path=ROOT/'SourceAssets/World/Prepared/Environment-Sprint1/MIKROLET_Environment_Sprint1.blend'
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.objects=[n for n in src.objects if n.startswith('BLD_') and '.' not in n]
    for obj in dst.objects:_LIB.objects.link(obj)
    return {o.name:o for o in dst.objects}


def main():
    for p in (OUT,OUT/'FBX',DOC):p.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    modules=make_modules()
    for name,obj in modules.items():
        bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
        bpy.ops.export_scene.fbx(filepath=str(OUT/'FBX'/f'{name}.fbx'),use_selection=True,
            object_types={'MESH'},axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False,
            mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,add_leaf_bones=False,
            apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP')
    modules.update(load_base())
    assemblies=bpy.data.collections.new('ASSEMBLIES — linked modular examples');scene.collection.children.link(assemblies)
    examples=[('Market dry pavilion','MarketDry',8,4,1),('Wet market','MarketWet',8,4,1),
              ('Kampung corner shop','CornerShop',8,4,2),('Vernacular ruko','VernacularShop',8,4,2),
              ('Public school','PublicSchool',12,4,1),('Elite administration','EliteAdmin',12,8,2),
              ('Modern retail','ModernRetail',12,8,2),('Modern cafe','ModernCafe',8,4,1)]
    for i,(name,style,w,d,floors) in enumerate(examples):
        parent=bpy.data.objects.new('ASM_'+name,None);assemblies.objects.link(parent)
        parent.location=(-24+(i%4)*16,(-12 if i<4 else 9),0)
        parent['reference_style']=style
        assemble(parent,assemblies,modules,style,w,d,floors)
    _LIB.hide_render=True;_LIB.hide_viewport=True
    # Pure review studio; it is excluded from individual module exports.
    b=Builder();b.box((0,0,-.16),(100,100,.25),'Plaster',0)
    ground=b.finish('REVIEW_Ground','review','Studio only')
    _LIB.objects.unlink(ground);scene.collection.objects.link(ground)
    _RECORDS.pop();_MODULES.pop('REVIEW_Ground')
    scene.world=bpy.data.worlds.new('District studio');scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.7,.76,.81,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.6
    bpy.ops.object.light_add(type='SUN',location=(0,0,30));sun=bpy.context.object
    sun.data.energy=2.2;sun.data.angle=.15;sun.rotation_euler=(.5,-.35,-.5)
    bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';scene.camera=camera
    camera.location=(35,-58,48);target=Vector((3,3,1))
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=77
    scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
    scene.render.resolution_x=1800;scene.render.resolution_y=1350;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.filepath=str(DOC/'district-buildings-review.png')
    scene.view_settings.view_transform='AgX';scene.view_settings.exposure=.3
    bpy.ops.object.select_all(action='DESELECT')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.shading.color_type='MATERIAL';area.spaces.active.region_3d.view_perspective='CAMERA'
    (DOC/'module-inventory.json').write_text(json.dumps(dict(modules=_RECORDS,examples=examples,
        references=['BLD-02','BLD-03','BLD-04','BLD-05','BLD-06'],module_count=len(_RECORDS),
        grid_metres=2,wall_height_metres=3,units='metres',finish='matte palette, modeled details; no image textures'),indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MIKROLET_District_Buildings.blend'))
    bpy.ops.render.render(write_still=True)
    print('DISTRICT_BUILDING_KIT_READY',len(_RECORDS),flush=True)


if __name__=='__main__':main()
