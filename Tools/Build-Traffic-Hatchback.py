"""Model through Blender MCP. Export/render via separate background invocation.
No player source, Unity scene, gameplay script or existing prefab is modified.
"""
import bpy, bmesh, math, json, sys
from pathlib import Path
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/Vehicles/Prepared/Traffic'
ART=ROOT/'Assets/_Mikrolet/Art/Vehicles/Traffic'
DOC=ROOT/'Documentation/Phase4-Assets/Traffic'
BLEND=OUT/'TRF_Hatchback.blend'
COLORS={'Paint_Mint':(163,193,163),'Paint_Sand':(215,188,143),'Paint_Coral':(211,148,131),
        'Glass':(47,66,72),'Rubber':(43,47,48),'Rim':(176,182,174),'Ink':(57,67,69),
        'Cream':(239,229,204),'Headlamp':(247,229,174),'Tail':(184,73,65),'Amber':(225,161,73),
        'Reserved_SUV_Mint':(161,183,153),'Reserved_SUV_Sand':(197,180,154),'Reserved_SUV_Rose':(192,147,142),
        'Reserved_Truck_Mint':(165,197,179),'Reserved_Truck_Sand':(216,203,164),'Reserved_Truck_Coral':(205,153,128),
        'Reserved_Bus_Mint':(166,193,167),'Reserved_Bus_Cream':(230,211,166),'Reserved_Bus_Rose':(202,156,158)}
KEYS=list(COLORS)
MAT=None;COL=None

def uv_point(key):
    i=KEYS.index(key);return ((i%8+.5)/8,(i//8+.5)/8)

class Builder:
    def __init__(self):self.bm=bmesh.new()
    def add(self,vs,fs,color,transform=None):
        transform=transform or Matrix.Identity(4);verts=[self.bm.verts.new(transform@Vector(v)) for v in vs]
        for f in fs:self.bm.faces.new([verts[i] for i in f]).material_index=KEYS.index(color)
    def box(self,pos,size,color,bevel=.018,segments=1,rotation=None):
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=size,verts=list(bm.verts))
        if bevel:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(bevel,min(size)*.45),segments=segments,affect='EDGES')
        mat=Matrix.Translation(Vector(pos))
        if rotation is not None:mat=mat@rotation.to_4x4()
        bm.verts.ensure_lookup_table();bm.verts.index_update()
        self.add([v.co for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],color,mat);bm.free()
    def beam(self,a,b,width,color):
        a,b=Vector(a),Vector(b);d=b-a
        self.box((a+b)/2,(width,width,d.length),color,0,rotation=d.to_track_quat('Z','Y').to_matrix())
    def cyl(self,pos,r,depth,color,sides=12):
        # All wheel cylinders use local X as their axle.
        vs=[(x,r*math.cos(j*math.tau/sides),r*math.sin(j*math.tau/sides)) for x in (-depth/2,depth/2) for j in range(sides)]
        fs=[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
        fs += [(j,(j+1)%sides,(j+1)%sides+sides,j+sides) for j in range(sides)]
        self.add(vs,fs,color,Matrix.Translation(Vector(pos)))
    def finish(self,name):
        bmesh.ops.recalc_face_normals(self.bm,faces=list(self.bm.faces))
        # Disconnected window decals and arch lips must face outward under backface culling.
        for f in self.bm.faces:
            c=f.calc_center_median()
            window=f.material_index==KEYS.index('Glass') and f.calc_area()>.05
            lip=abs(abs(c.x)-.741)<.0001 and max(v.co.x for v in f.verts)-min(v.co.x for v in f.verts)<.00001
            if window or lip:
                facing=c.x*f.normal.x if abs(c.x)>.5 else c.y*f.normal.y
                if facing<0:f.normal_flip()
        uv=self.bm.loops.layers.uv.new('PaletteUV')
        for face in self.bm.faces:
            i=face.material_index;point=((i%8+.5)/8,(i//8+.5)/8)
            for loop in face.loops:loop[uv].uv=point
            face.material_index=0
        mesh=bpy.data.meshes.new(name);self.bm.to_mesh(mesh);self.bm.free();mesh.materials.append(MAT)
        obj=bpy.data.objects.new(name,mesh);COL.objects.link(obj);return obj

def make_palette():
    global MAT
    image=bpy.data.images.new('Traffic_Palette_512',width=512,height=512,alpha=False)
    px=[]
    for y in range(512):
        for x in range(512):
            i=(y//64)*8+x//64;rgb=list(COLORS.values())[i] if i<len(KEYS) else (199,191,175)
            px.extend([c/255 for c in rgb]+[1])
    image.pixels=px;image.filepath_raw=str(ART/'Traffic_Palette_512.png');image.file_format='PNG';image.save();image.pack()
    MAT=bpy.data.materials.new('Traffic_Palette');MAT.use_nodes=True
    bs=MAT.node_tree.nodes['Principled BSDF'];bs.inputs['Roughness'].default_value=.78
    tex=MAT.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest'
    MAT.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])

def lower_shell():
    # Rounded nose/shoulders, with actual wheel-arch cut-outs rather than wheel intersections.
    sections=[(-1.61,.63,.66),(-1.4,.71,.77),(-.60,.735,.82),(.72,.735,.81),(1.36,.71,.76),(1.60,.64,.69)]
    vs=[]
    for y,w,z in sections:
        vs += [(x,y,zz) for x,zz in [(-w+.07,.25),(w-.07,.25),(w,.32),(w,z-.07),(w-.07,z),(-w+.07,z),(-w,z-.07),(-w,.32)]]
    fs=[tuple(reversed(range(8))),tuple(range((len(sections)-1)*8,len(sections)*8))]
    fs += [(k*8+j,k*8+(j+1)%8,(k+1)*8+(j+1)%8,(k+1)*8+j) for k in range(len(sections)-1) for j in range(8)]
    b=Builder();b.add(vs,fs,'Paint_Mint');o=b.finish('Lower shell construction')
    for y in (-1.03,1.02):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.325,depth=2.2,location=(0,y,.27),rotation=(0,math.pi/2,0))
        cutter=bpy.context.object;mod=o.modifiers.new('Wheel arch','BOOLEAN');mod.object=cutter;mod.operation='DIFFERENCE';mod.solver='EXACT'
        bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
    return o

def body():
    shell=lower_shell();b=Builder()
    b.add([v.co for v in shell.data.vertices],[list(p.vertices) for p in shell.data.polygons],'Paint_Mint')
    bpy.data.objects.remove(shell,do_unlink=True)
    # The cabin is closed. Opaque window inserts need no interior geometry.
    cab=[(-.70,-.80,.77),(.70,-.80,.77),(.68,1.35,.77),(-.68,1.35,.77),
         (-.57,-.34,1.38),(.57,-.34,1.38),(.59,.72,1.40),(-.59,.72,1.40)]
    # A continuous rounded cabin avoids a separate floating roof-cap silhouette.
    bm=bmesh.new();verts=[bm.verts.new(Vector(v)) for v in cab]
    for f in [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)]:bm.faces.new([verts[i] for i in f])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bmesh.ops.bevel(bm,geom=list(bm.edges),offset=.055,segments=2,affect='EDGES')
    bm.verts.index_update();b.add([v.co for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],'Paint_Mint');bm.free()
    def fy(z):return -.80+(z-.77)*.46/.61-.008
    def ry(z):return 1.35-(z-.77)*.63/.63+.008
    b.add([(-.55,fy(.87),.87),(.55,fy(.87),.87),(.46,fy(1.29),1.29),(-.46,fy(1.29),1.29)],[(0,1,2,3)],'Glass')
    b.add([(-.53,ry(.88),.88),(.53,ry(.88),.88),(.48,ry(1.29),1.29),(-.48,ry(1.29),1.29)],[(0,3,2,1)],'Glass')
    for sign in (-1,1):
        def side(points):
            return [(sign*(.707-(z-.77)*.122/.63),y,z) for y,z in points]
        b.add(side([(-.65,.86),(.16,.86),(.16,1.30),(-.28,1.30)]),[(0,1,2,3)],'Glass')
        b.add(side([(.28,.86),(1.17,.86),(.70,1.30),(.28,1.30)]),[(0,1,2,3)],'Glass')
        # Door gaps and handles remain modeled, simple and broad from the game camera.
        for y in (.22,1.26):b.beam((sign*.74,y,.34),(sign*.74,y,.77),.012,'Ink')
        b.beam((sign*.74,-.60,.34),(sign*.74,1.25,.34),.012,'Ink')
        for y in (.02,.94):b.box((sign*.747,y,.745),(.025,.16,.038),'Rim',.009)
        b.box((sign*.755,-.53,1.00),(.09,.18,.12),'Paint_Mint',.025)
        b.box((sign*.755,-.43,1.00),(.067,.018,.075),'Glass',.008)
        # Thin dark arch lip, on the body, independent of rotating wheel meshes.
        for y in (-1.03,1.02):
            vs=[]
            for radius in (.325,.351):
                vs += [(sign*.741,y+radius*math.cos(i*math.pi/12),.27+radius*math.sin(i*math.pi/12)) for i in range(13)]
            b.add(vs,[(i,i+1,i+14,i+13) for i in range(12)],'Ink')
    for sign in (-1,1):
        b.box((sign*.46,-1.615,.60),(.29,.065,.155),'Headlamp',.042)
        b.box((sign*.51,1.605,.60),(.21,.065,.20),'Tail',.04)
        b.box((sign*.61,-1.59,.53),(.08,.055,.065),'Amber',.015)
    b.box((0,-1.63,.36),(1.19,.14,.17),'Paint_Mint',.055)
    b.box((0,1.63,.36),(1.19,.14,.17),'Paint_Mint',.055)
    b.box((0,-1.704,.43),(.62,.018,.105),'Ink',.025)
    b.box((0,-1.717,.32),(.30,.014,.095),'Cream',.015)
    b.box((0,1.624,.51),(.31,.018,.12),'Cream',.015)
    b.box((0,ry(.81)+.005,.81),(.16,.025,.035),'Rim',.008)
    # Short front wiper parks toward the right-hand driver's side.
    b.beam((-.10,fy(.90)-.012,.90),(-.45,fy(.96)-.012,.96),.016,'Ink')
    return b.finish('TRF_Hatchback_Body_Mint')

def wheel(side,label):
    b=Builder();vs=[];segments=12
    profile=[(-.10,.215),(-.075,.27),(.075,.27),(.10,.215)]
    for x,r in profile:vs.extend((x,r*math.cos(j*math.tau/segments),r*math.sin(j*math.tau/segments)) for j in range(segments))
    fs=[tuple(reversed(range(segments))),tuple(range(36,48))]
    fs += [(k*12+j,k*12+(j+1)%12,(k+1)*12+(j+1)%12,(k+1)*12+j) for k in range(3) for j in range(12)]
    b.add(vs,fs,'Rubber');b.cyl((side*.103,0,0),.164,.015,'Rim',12)
    b.cyl((side*.115,0,0),.055,.025,'Ink',10)
    for j in range(5):
        a=j*math.tau/5;b.beam((side*.114,.065*math.cos(a),.065*math.sin(a)),(side*.114,.14*math.cos(a),.14*math.sin(a)),.025,'Cream')
    return b.finish('TRF_Hatchback_Wheel_'+label)

def bounds(objects):
    pts=[o.matrix_world@v.co for o in objects for v in o.data.vertices]
    lo=[min(v[i] for v in pts) for i in range(3)];hi=[max(v[i] for v in pts) for i in range(3)]
    return lo,hi,[hi[i]-lo[i] for i in range(3)]

def build():
    global COL
    for p in (OUT,ART,DOC):p.mkdir(parents=True,exist_ok=True)
    # Rebuild only our own isolated asset/review data, never a user/player file.
    holding=None
    if bpy.data.filepath and Path(bpy.data.filepath)==BLEND:
        holding=bpy.data.scenes.new('_Traffic_Rebuild');bpy.context.window.scene=holding
        old=[s for s in bpy.data.scenes if s.name.startswith('TRF_Hatchback_')]
        objects={o for s in old for o in s.objects}
        for o in objects:bpy.data.objects.remove(o,do_unlink=True)
        for s in old:bpy.data.scenes.remove(s)
        bpy.data.orphans_purge(do_recursive=True)
    scene=bpy.data.scenes.new('TRF_Hatchback_Asset');bpy.context.window.scene=scene
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
    COL=bpy.data.collections.new('TRF_Hatchback_Production');scene.collection.children.link(COL)
    make_palette();car_body=body();parts=[car_body]
    # This project's FBX importer maps Blender X to Unity -X. RHD is Blender -X.
    for label,x,y in [('FL',.69,-1.03),('FR',-.69,-1.03),('RL',.69,1.02),('RR',-.69,1.02)]:
        obj=wheel(-1 if x<0 else 1,label);obj.location=(x,y,.27);parts.append(obj)
    root=bpy.data.objects.new('TRF_Hatchback_Mint',None);COL.objects.link(root)
    for o in parts:o.parent=root
    root['asset_id']='TRF_Hatchback';root['handedness']='RHD';root['blender_forward']='-Y';root['wheel_spin_axis']='local X'
    for name,pos in [('FrontReference',(0,-1.7,.5)),('RearReference',(0,1.7,.5)),('Steering_RHD',(-.32,-.34,1.0)),('Driver_RHD',(-.32,0,.72))]:
        a=bpy.data.objects.new('TRF_'+name,None);COL.objects.link(a);a.parent=root;a.location=pos
    bpy.context.view_layer.update();triangles=0
    for o in parts:o.data.calc_loop_triangles();triangles+=len(o.data.loop_triangles)
    assert triangles<=2500,('Triangle budget',triangles)
    # Exactly 3.4 m overall, while keeping wheel pivot coordinates consistent.
    lo,hi,dim=bounds(parts);scale=3.4/dim[1]
    for o in parts:
        if o==car_body:
            for v in o.data.vertices:v.co.y*=scale
        o.location.y*=scale
    for o in root.children:
        if o.type=='EMPTY':o.location.y*=scale
    variants=[root]
    for style in ('Sand','Coral'):
        vroot=bpy.data.objects.new('TRF_Hatchback_'+style,None);COL.objects.link(vroot)
        for o in root.children:
            clone=o.copy()
            if o.type=='MESH' and o==car_body:
                clone.data=o.data.copy();clone.name='TRF_Hatchback_Body_'+style
                a=uv_point('Paint_Mint');b=uv_point('Paint_'+style)
                for uv in clone.data.uv_layers.active.data:
                    if (uv.uv-Vector(a)).length<.001:uv.uv=b
            COL.objects.link(clone);clone.parent=vroot
        for k in root.keys():vroot[k]=root[k]
        vroot.hide_render=True;vroot.hide_viewport=True;variants.append(vroot)
    review=bpy.data.scenes.new('TRF_Hatchback_Review');review.unit_settings.system='METRIC'
    for idx,variant in enumerate(variants):
        copy=bpy.data.objects.new('REVIEW_'+variant.name,None);review.collection.objects.link(copy);copy.location=(-4.2+idx*2.8,0,0)
        for obj in variant.children:
            c=obj.copy();review.collection.objects.link(c);c.parent=copy;c.hide_render=False;c.hide_viewport=False
    # Append only stock meshes from the prepared player source, never alter the source file.
    stock=['Body_Atlas','Roof_Stock','FrontBumper_Stock','RearBumper_Stock','Wheel_FL','Wheel_FR','Wheel_RL','Wheel_RR']
    with bpy.data.libraries.load(str(ROOT/'SourceAssets/Vehicles/Prepared/VEH-01/Mikrolet_VEH01.blend'),link=False) as (src,dst):dst.objects=[n for n in stock if n in src.objects]
    player=bpy.data.objects.new('REFERENCE_Player_VEH01',None);review.collection.objects.link(player);player.location=(4.2,0,0)
    for o in dst.objects:
        matrix=o.matrix_basis.copy();review.collection.objects.link(o);o.parent=player;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=matrix
        o.hide_render=False;o.hide_viewport=False
    for image in bpy.data.images:
        if image.source=='FILE' and not image.packed_file:
            try:image.pack()
            except RuntimeError:pass
    studio=bpy.data.materials.new('REVIEW_Ground');studio.diffuse_color=(.61,.64,.59,1)
    mesh=bpy.data.meshes.new('REVIEW_ground');mesh.from_pydata([(-30,-30,-.006),(30,-30,-.006),(30,30,-.006),(-30,30,-.006)],[],[(0,1,2,3)])
    plane=bpy.data.objects.new('REVIEW_ground',mesh);review.collection.objects.link(plane);mesh.materials.append(studio)
    world=bpy.data.worlds.new('Traffic review world');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.7,.76,.81,1);world.node_tree.nodes['Background'].inputs[1].default_value=.65
    review.world=world
    light=bpy.data.lights.new('Traffic studio sun','SUN');light.energy=2.5;light.angle=.15
    sun=bpy.data.objects.new('Traffic studio sun',light);review.collection.objects.link(sun);sun.rotation_euler=(.5,-.4,-.5)
    camera=bpy.data.objects.new('Traffic review camera',bpy.data.cameras.new('Traffic review camera'));review.collection.objects.link(camera)
    review.camera=camera;camera.data.type='ORTHO';camera.data.ortho_scale=16
    camera.location=(9,-13,9);camera.rotation_euler=(Vector((0,0,.7))-camera.location).to_track_quat('-Z','Y').to_euler()
    review.render.engine='CYCLES';review.cycles.samples=16;review.cycles.use_denoising=True
    review.render.resolution_x=1600;review.render.resolution_y=1000;review.render.resolution_percentage=100
    review.view_settings.view_transform='AgX';review.render.image_settings.file_format='PNG'
    bpy.context.window.scene=review
    if holding:bpy.data.scenes.remove(holding)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':area.spaces.active.shading.color_type='MATERIAL';area.spaces.active.region_3d.view_perspective='CAMERA'
    scene['triangle_budget']=2500;scene['reference']='kendaraan umum / lower-left hatchback';scene['authoring']='Blender MCP mesh modeling'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    lo,hi,dim=bounds(parts)
    report=dict(asset='TRF_Hatchback',status='modeled; export/import pending',triangles=triangles,dimensions_blender_xyz=dim,
        variants=['Mint','Sand','Coral'],material_count=1,palette_size=[512,512],forward_blender='-Y',up_blender='+Z',
        origin=[0,0,0],wheel_spin_axis='local X',opaque_glass=True,interior=False,
        blender_right='-X',expected_unity_forward='+Z',expected_unity_right='+X',
        steering='RHD: right-side driver/steering anchors and right-side parked wiper; no interior steering geometry',
        meshes=[dict(name=o.name,triangles=len(o.data.loop_triangles),pivot=list(o.location)) for o in parts],
        palette={k:dict(rgb=list(rgb),uv=list(uv_point(k))) for k,rgb in COLORS.items()})
    (DOC/'hatchback-model.json').write_text(json.dumps(report,indent=2))
    print('TRF_HATCHBACK_MODELED',triangles,dim,flush=True)

def export_and_render():
    assert bpy.app.background,'Export must use background Blender, never the live MCP session.'
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    asset=bpy.data.scenes['TRF_Hatchback_Asset'];bpy.context.window.scene=asset
    for style in ('Mint','Sand','Coral'):
        root=bpy.data.objects['TRF_Hatchback_'+style];root.hide_viewport=False;root.hide_render=False
        bpy.ops.object.select_all(action='DESELECT')
        for obj in [root]+list(root.children):obj.hide_viewport=False;obj.hide_set(False);obj.select_set(True)
        bpy.context.view_layer.objects.active=root
        bpy.ops.export_scene.fbx(filepath=str(ART/('TRF_Hatchback_'+style+'.fbx')),use_selection=True,object_types={'MESH','EMPTY'},
            axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,
            add_leaf_bones=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP')
    if '--export-only' in sys.argv:
        print('TRF_HATCHBACK_EXPORTED',flush=True);return
    scene=bpy.data.scenes['TRF_Hatchback_Review'];bpy.context.window.scene=scene;cam=scene.camera
    def render(name,pos,target,scale):
        cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
        scene.render.filepath=str(DOC/(name+'.png'));bpy.ops.render.render(write_still=True)
    render('hatchback-player-comparison',(9,-13,9),(0,0,.7),16)
    # Isolate the mint sample for direction views, keeping the original comparison file intact.
    for obj in scene.objects:
        if obj.parent and obj.parent.name not in ('REVIEW_TRF_Hatchback_Mint',):obj.hide_render=True
    render('hatchback-front',(-4.2,-6,1.05),(-4.2,0,.7),3.2)
    render('hatchback-side',(2,0,1.2),(-4.2,0,.7),4.6)
    render('hatchback-rear',(-4.2,6,1.05),(-4.2,0,.7),3.2)
    print('TRF_HATCHBACK_EXPORTED_RENDERED',flush=True)

if __name__=='__main__':
    if '--export-render' in sys.argv or '--export-only' in sys.argv:export_and_render()
    else:build()
