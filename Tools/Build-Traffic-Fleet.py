"""Blender MCP modeling for SUV/box truck/small bus; background-only exports.
Reuses the accepted hatchback's palette and mesh primitives without editing it.
"""
import bpy,bmesh,math,json,sys,importlib.util
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('hatch_helpers',Path(__file__).with_name('Build-Traffic-Hatchback.py'))
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
OUT=ROOT/'SourceAssets/Vehicles/Prepared/Traffic'
ART=ROOT/'Assets/_Mikrolet/Art/Vehicles/Traffic'
DOC=ROOT/'Documentation/Phase4-Assets/Traffic'
BLEND=OUT/'TRF_Traffic_Fleet.blend'
SPECS={
 'TRF_SUV':dict(length=3.8,width=1.7,radius=.31,axle_x=.715,axles=[-1.15,1.10],colors=['Mint','Sand','Rose'],keys=['Reserved_SUV_Mint','Reserved_SUV_Sand','Reserved_SUV_Rose'],driver=[-.34,-.2,1.13]),
 'TRF_BoxTruck':dict(length=4.8,width=1.8,radius=.32,axle_x=.77,axles=[-1.55,1.45],colors=['Mint','Sand','Coral'],keys=['Reserved_Truck_Mint','Reserved_Truck_Sand','Reserved_Truck_Coral'],driver=[-.36,-1.45,1.28]),
 'TRF_Bus':dict(length=5.8,width=2.0,radius=.34,axle_x=.85,axles=[-1.65,1.70],colors=['Mint','Cream','Rose'],keys=['Reserved_Bus_Mint','Reserved_Bus_Cream','Reserved_Bus_Rose'],driver=[-.40,-2.0,1.2])}

class Parts(h.Builder):
 def cylinder(self,pos,r,depth,color,sides=12,axis='X'):
  vs=[(x,r*math.cos(j*math.tau/sides),r*math.sin(j*math.tau/sides)) for x in (-depth/2,depth/2) for j in range(sides)]
  fs=[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]+[(j,(j+1)%sides,(j+1)%sides+sides,j+sides) for j in range(sides)]
  rot=Matrix.Rotation(math.pi/2,4,'Z') if axis=='Y' else Matrix.Identity(4)
  self.add(vs,fs,color,Matrix.Translation(Vector(pos))@rot)
 def rounded_poly(self,vs,fs,color,bevel=.055,segments=2):
  bm=bmesh.new();verts=[bm.verts.new(Vector(v)) for v in vs]
  for f in fs:bm.faces.new([verts[i] for i in f])
  bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=segments,affect='EDGES')
  bm.verts.index_update();self.add([v.co for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],color);bm.free()
 def finish(self,name):
  obj=super().finish(name);bm=bmesh.new();bm.from_mesh(obj.data)
  # Only open decorative faces need an outward-side rule; closed boxes stay closed.
  for f in bm.faces:
   if any(e.is_boundary for e in f.edges):
    c=f.calc_center_median();facing=c.x*f.normal.x if abs(c.x)>.5 else c.y*f.normal.y
    if facing<0:f.normal_flip()
  bm.to_mesh(obj.data);bm.free();return obj

FACES=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)]

def cut_arches(obj,axles,radius,z):
 for y in axles:
  bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=radius,depth=3,location=(0,y,z),rotation=(0,math.pi/2,0))
  cutter=bpy.context.object;m=obj.modifiers.new('Wheel arch','BOOLEAN');m.object=cutter;m.operation='DIFFERENCE';m.solver='EXACT'
  bpy.context.view_layer.objects.active=obj;bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(cutter,do_unlink=True)

def append_mesh(b,obj,color):
 b.add([v.co for v in obj.data.vertices],[list(p.vertices) for p in obj.data.polygons],color);bpy.data.objects.remove(obj,do_unlink=True)

def arch_lips(b,x,axles,radius,z):
 for sign in (-1,1):
  for y in axles:
   vs=[(sign*x,y+r*math.cos(i*math.pi/12),z+r*math.sin(i*math.pi/12)) for r in (radius,radius+.028) for i in range(13)]
   b.add(vs,[(i,i+1,i+14,i+13) for i in range(12)],'Ink')

def side_glass(b,sign,points,x):
 b.add([(sign*(x(z) if callable(x) else x),y,z) for y,z in points],[(0,1,2,3)],'Glass')

def make_suv(key):
 b=Parts();stations=[(-1.80,.70,.91),(-1.56,.78,1.00),(-.75,.78,1.02),(1.40,.78,1.00),(1.73,.72,.93)]
 vs=[]
 for y,w,top in stations:vs.extend((x,y,z) for x,z in [(-w+.07,.34),(w-.07,.34),(w,.41),(w,top-.07),(w-.07,top),(-w+.07,top),(-w,top-.07),(-w,.41)])
 fs=[tuple(reversed(range(8))),tuple(range(32,40))]+[(k*8+j,k*8+(j+1)%8,(k+1)*8+(j+1)%8,(k+1)*8+j) for k in range(4) for j in range(8)]
 b.add(vs,fs,key);shell=b.finish('SUV construction');cut_arches(shell,[-1.15,1.10],.365,.31)
 b=Parts();append_mesh(b,shell,key)
 cab=[(-.78,-.85,.95),(.78,-.85,.95),(.78,1.62,.95),(-.78,1.62,.95),(-.70,-.45,1.72),(.70,-.45,1.72),(.70,1.30,1.74),(-.70,1.30,1.74)]
 b.rounded_poly(cab,FACES,key,.06,2)
 fy=lambda z:-.85+(z-.95)*.40/.77-.01
 ry=lambda z:1.62-(z-.95)*.32/.79+.01
 b.add([(-.64,fy(1.08),1.08),(.64,fy(1.08),1.08),(.59,fy(1.61),1.61),(-.59,fy(1.61),1.61)],[(0,1,2,3)],'Glass')
 b.add([(-.62,ry(1.08),1.08),(.62,ry(1.08),1.08),(.58,ry(1.61),1.61),(-.58,ry(1.61),1.61)],[(0,1,2,3)],'Glass')
 for sign in (-1,1):
  x=lambda z:.790-(z-.95)*.08/.79
  side_glass(b,sign,[(-.68,1.07),(.20,1.07),(.20,1.61),(-.40,1.61)],x)
  side_glass(b,sign,[(.32,1.07),(1.47,1.07),(1.20,1.61),(.32,1.61)],x)
  for y in (.25,1.52):b.beam((sign*.787,y,.43),(sign*.787,y,1.0),.014,'Ink')
  for y in (.02,1.10):b.box((sign*.791,y,.97),(.025,.18,.04),'Rim',.009)
  b.box((sign*.80,-.60,1.20),(.10,.20,.13),key,.025)
  b.box((sign*.80,-.491,1.20),(.075,.02,.08),'Glass',.008)
  b.beam((sign*.59,-.22,1.81),(sign*.59,1.12,1.83),.045,'Ink')
  for y in (-.17,1.05):b.box((sign*.59,y,1.77),(.07,.10,.08),'Ink',.009)
  b.box((sign*.52,-1.84,.82),(.30,.06,.18),'Headlamp',.045)
  b.box((sign*.58,1.755,.84),(.22,.065,.24),'Tail',.04)
 b.box((0,-1.84,.44),(1.43,.16,.20),'Ink',.06)
 b.box((0,1.85,.44),(1.43,.14,.20),'Ink',.055)
 b.box((0,-1.931,.43),(.32,.014,.12),'Cream',.01)
 b.box((0,-1.816,.71),(.55,.04,.15),'Ink',.02)
 b.cylinder((0,1.78,1.03),.28,.14,'Rubber',16,'Y');b.cylinder((0,1.858,1.03),.17,.018,'Rim',12,'Y')
 b.beam((-.10,fy(1.11)-.01,1.11),(-.52,fy(1.18)-.01,1.18),.018,'Ink')
 arch_lips(b,.788,[-1.15,1.10],.365,.31)
 return b.finish('TRF_SUV_Body_Mint')

def make_truck(key):
 b=Parts();b.box((0,-1.65,1.16),(1.64,1.40,1.48),key,.09,2)
 cab=b.finish('Truck cabin construction');cut_arches(cab,[-1.55],.38,.32)
 b=Parts();append_mesh(b,cab,key)
 b.box((0,.15,.46),(1.30,4.36,.18),'Ink',.035)
 b.box((0,.76,1.62),(1.70,3.10,1.75),'Cream',.045)
 b.box((0,.76,.82),(1.73,3.13,.15),key,.025)
 b.add([(-.66,-2.361,1.25),(.66,-2.361,1.25),(.66,-2.361,1.75),(-.66,-2.361,1.75)],[(0,1,2,3)],'Glass')
 for sign in (-1,1):
  side_glass(b,sign,[(-2.19,1.24),(-1.10,1.24),(-1.10,1.75),(-2.19,1.75)],.831)
  b.box((sign*.836,-1.25,1.06),(.025,.18,.04),'Ink',.009)
  b.box((sign*.85,-2.08,1.47),(.10,.20,.17),key,.025)
  b.box((sign*.85,-1.97,1.47),(.08,.018,.12),'Glass',.007)
  b.box((sign*.62,-2.366,.91),(.29,.055,.19),'Headlamp',.04)
  b.box((sign*.64,2.35,.62),(.19,.065,.13),'Tail',.025)
  b.box((sign*.86,.76,1.03),(.025,2.98,.14),key,.007)
  # Rear double doors, corner protectors and hinges share the body mesh.
  for x in (-.82,0,.82):b.box((x,2.324,1.66),(.026,.026,1.57),'Rim',.004)
  for z in (1.04,2.25):b.box((0,2.325,z),(1.64,.025,.035),'Rim',.005)
  for x in (-.70,.70):
   for z in (1.2,2.08):b.box((x,2.35,z),(.11,.045,.065),'Ink',.009)
  b.box((sign*.12,2.347,1.58),(.025,.035,.40),'Ink',.005)
 b.box((0,-2.32,.54),(1.60,.16,.19),'Ink',.04)
 b.box((0,2.32,.49),(1.66,.16,.13),'Ink',.025)
 b.box((0,-2.411,.52),(.34,.014,.12),'Cream',.009)
 b.box((0,-2.365,.74),(.72,.03,.14),'Ink',.018)
 b.beam((-.08,-2.38,1.29),(-.57,-2.38,1.35),.018,'Ink')
 arch_lips(b,.834,[-1.55],.38,.32)
 return b.finish('TRF_BoxTruck_Body_Mint')

def make_bus(key):
 b=Parts();b.box((0,0,1.36),(1.85,5.60,1.92),key,.10,2)
 shell=b.finish('Bus construction');cut_arches(shell,[-1.65,1.70],.40,.34)
 b=Parts();append_mesh(b,shell,key)
 b.add([(-.76,-2.811,1.23),(.76,-2.811,1.23),(.76,-2.811,2.08),(-.76,-2.811,2.08)],[(0,1,2,3)],'Glass')
 b.add([(-.72,2.811,1.30),(.72,2.811,1.30),(.72,2.811,2.08),(-.72,2.811,2.08)],[(0,1,2,3)],'Glass')
 for sign in (-1,1):
  for y in (-.92,-.02,.88,1.78):side_glass(b,sign,[(y-.35,1.30),(y+.35,1.30),(y+.35,2.08),(y-.35,2.08)],.936)
  side_glass(b,sign,[(-2.55,1.36),(-1.42,1.36),(-1.42,2.08),(-2.55,2.08)],.936)
  b.box((sign*.975,-2.45,1.75),(.10,.24,.18),'Ink',.025)
  b.box((sign*.975,-2.319,1.75),(.07,.018,.13),'Glass',.008)
  b.box((sign*.64,-2.812,.91),(.30,.065,.20),'Headlamp',.04)
  b.box((sign*.67,-2.817,1.10),(.14,.04,.07),'Amber',.012)
  b.box((sign*.69,2.812,.89),(.22,.06,.27),'Tail',.035)
  b.box((sign*.938,.20,1.13),(.025,4.98,.10),'Cream',.006)
 # Curb-side passenger door: Blender +X becomes Unity -X (left-side traffic).
 for y in (-2.61,-2.06):b.box((.947,y,1.37),(.024,.025,1.40),'Ink',.004)
 b.box((.947,-2.335,1.30),(.024,.55,.035),'Ink',.004)
 side_glass(b,1,[(-2.55,.83),(-2.13,.83),(-2.13,1.23),(-2.55,1.23)],.951)
 b.box((.965,-2.11,1.15),(.024,.035,.16),'Rim',.005)
 for y in (-1.0,1.0):b.box((0,y,2.34),(.62,.58,.09),'Cream',.045)
 b.box((0,-2.802,2.19),(1.22,.035,.12),'Ink',.015)
 b.box((0,-2.82,.54),(1.76,.16,.18),'Ink',.04)
 b.box((0,2.82,.54),(1.76,.16,.18),'Ink',.04)
 b.box((0,-2.91,.53),(.35,.014,.12),'Cream',.009)
 b.box((0,2.91,.74),(.35,.014,.12),'Cream',.009)
 b.box((0,-2.813,.73),(.80,.035,.14),'Ink',.018)
 b.beam((-.08,-2.835,1.30),(-.62,-2.835,1.40),.020,'Ink')
 arch_lips(b,.940,[-1.65,1.70],.40,.34)
 return b.finish('TRF_Bus_Body_Mint')

def wheel(model,side,label,r):
 b=Parts();n=12;vs=[]
 for x,rr in [(-.10,r*.8),(-.075,r),(.075,r),(.10,r*.8)]:
  vs.extend((x,rr*math.cos(j*math.tau/n),rr*math.sin(j*math.tau/n)) for j in range(n))
 fs=[tuple(reversed(range(12))),tuple(range(36,48))]+[(k*12+j,k*12+(j+1)%12,(k+1)*12+(j+1)%12,(k+1)*12+j) for k in range(3) for j in range(12)]
 b.add(vs,fs,'Rubber');b.cylinder((side*.104,0,0),r*.61,.016,'Rim',12)
 b.cylinder((side*.118,0,0),r*.20,.024,'Ink',10)
 for j in range(3):
  a=j*math.tau/3;b.beam((side*.115,r*.25*math.cos(a),r*.25*math.sin(a)),(side*.115,r*.50*math.cos(a),r*.50*math.sin(a)),.03,'Cream')
 return b.finish(model+'_Wheel_'+label)

def geometry_bounds(root):
 pts=[root.matrix_basis@o.matrix_basis@v.co for o in root.children if o.type=='MESH' for v in o.data.vertices]
 lo=[min(v[i] for v in pts) for i in range(3)];hi=[max(v[i] for v in pts) for i in range(3)]
 return lo,hi,[hi[i]-lo[i] for i in range(3)]

def clone_variant(root,style,basekey,key):
 out=bpy.data.objects.new(root['asset_id']+'_'+style,None);h.COL.objects.link(out)
 for o in root.children:
  c=o.copy()
  if o.type=='MESH' and '_Body_' in o.name:
   c.data=o.data.copy();c.name=root['asset_id']+'_Body_'+style
   for uv in c.data.uv_layers.active.data:
    if (uv.uv-Vector(h.uv_point(basekey))).length<.001:uv.uv=h.uv_point(key)
  h.COL.objects.link(c);c.parent=out
 for k in root.keys():out[k]=root[k]
 out['color']=style;out.hide_render=True;out.hide_viewport=True;return out

def build():
 if bpy.data.filepath and Path(bpy.data.filepath)!=BLEND and bpy.data.is_dirty:
  backup=ROOT/'Logs/BlenderSession/before-traffic-fleet.blend';backup.parent.mkdir(parents=True,exist_ok=True)
  bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True)
 holding=bpy.data.scenes.new('_Fleet_Holding');bpy.context.window.scene=holding
 for scene in list(bpy.data.scenes):
  if scene.name.startswith('TRF_Fleet_'):
   for o in list(scene.objects):bpy.data.objects.remove(o,do_unlink=True)
   bpy.data.scenes.remove(scene)
 bpy.data.orphans_purge(do_recursive=True)
 h.MAT=bpy.data.materials.get('Traffic_Palette')
 if h.MAT is None:
  with bpy.data.libraries.load(str(OUT/'TRF_Hatchback.blend'),link=False) as (src,dst):dst.materials=['Traffic_Palette']
  h.MAT=dst.materials[0]
 asset=bpy.data.scenes.new('TRF_Fleet_Asset');bpy.context.window.scene=asset;asset.unit_settings.system='METRIC'
 h.COL=bpy.data.collections.new('TRF_Fleet_Production');asset.collection.children.link(h.COL)
 roots={};records=[]
 for model,maker in [('TRF_SUV',make_suv),('TRF_BoxTruck',make_truck),('TRF_Bus',make_bus)]:
  s=SPECS[model];body=maker(s['keys'][0]);root=bpy.data.objects.new(model+'_Mint',None);h.COL.objects.link(root);body.parent=root
  for label,x,y in [('FL',s['axle_x'],s['axles'][0]),('FR',-s['axle_x'],s['axles'][0]),('RL',s['axle_x'],s['axles'][1]),('RR',-s['axle_x'],s['axles'][1])]:
   o=wheel(model,1 if x>0 else -1,label,s['radius']);o.parent=root;o.location=(x,y,s['radius'])
  root['asset_id']=model;root['handedness']='RHD';root['color']='Mint';root['blender_forward']='-Y';root['wheel_spin_axis']='local X'
  lo,hi,dim=geometry_bounds(root);scale=s['length']/dim[1];mid=(hi[1]+lo[1])/2
  for v in body.data.vertices:v.co.y=(v.co.y-mid)*scale
  for o in root.children:
   if o!=body:o.location.y=(o.location.y-mid)*scale
  for name,p in [('FrontReference',[0,-s['length']/2,.7]),('RearReference',[0,s['length']/2,.7]),('Driver_RHD',s['driver']),('Steering_RHD',[s['driver'][0],s['driver'][1]-.22,s['driver'][2]+.25])]:
   a=bpy.data.objects.new(model+'_'+name,None);h.COL.objects.link(a);a.parent=root;a.location=p
  variants=[root]+[clone_variant(root,style,s['keys'][0],key) for style,key in zip(s['colors'][1:],s['keys'][1:])]
  roots[model]=variants
  count=0
  for o in root.children:
   if o.type=='MESH':o.data.calc_loop_triangles();count+=len(o.data.loop_triangles)
  assert count<=3000,(model,count)
  lo,hi,dim=geometry_bounds(root);records.append(dict(id=model,triangles=count,dimensions_blender_xyz=dim,colors=s['colors'],radius=s['radius'],material_count=1,texture=[512,512]))
 review=bpy.data.scenes.new('TRF_Fleet_Review');review.unit_settings.system='METRIC'
 # Mint lineup gives an immediate length/height comparison against both established cars.
 references=[bpy.data.objects.get('TRF_Hatchback_Mint'),roots['TRF_SUV'][0],roots['TRF_BoxTruck'][0],roots['TRF_Bus'][0]]
 for idx,src in enumerate(references):
  if src is None:continue
  r=bpy.data.objects.new('REVIEW_'+src.name,None);review.collection.objects.link(r);r.location=(-6+idx*3.1,0,0)
  for o in src.children:
   c=o.copy();review.collection.objects.link(c);c.parent=r;c.hide_render=False;c.hide_viewport=False
 player_src=bpy.data.objects.get('REFERENCE_Player_VEH01')
 if player_src:
  r=bpy.data.objects.new('FLEET_REFERENCE_Player_VEH01',None);review.collection.objects.link(r);r.location=(6.4,0,0)
  for o in player_src.children:
   c=o.copy();review.collection.objects.link(c);c.parent=r;c.hide_render=False;c.hide_viewport=False
 groundmat=bpy.data.materials.get('REVIEW_Ground') or bpy.data.materials.new('REVIEW_Ground');groundmat.diffuse_color=(.61,.64,.59,1)
 mesh=bpy.data.meshes.new('Fleet ground');mesh.from_pydata([(-40,-40,-.008),(40,-40,-.008),(40,40,-.008),(-40,40,-.008)],[],[(0,1,2,3)])
 plane=bpy.data.objects.new('Fleet ground',mesh);review.collection.objects.link(plane);mesh.materials.append(groundmat)
 world=bpy.data.worlds.new('Fleet studio');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.7,.76,.81,1);world.node_tree.nodes['Background'].inputs[1].default_value=.65;review.world=world
 light=bpy.data.lights.new('Fleet sun','SUN');light.energy=2.5;light.angle=.15
 sun=bpy.data.objects.new('Fleet sun',light);review.collection.objects.link(sun);sun.rotation_euler=(.5,-.4,-.5)
 cam=bpy.data.objects.new('Fleet camera',bpy.data.cameras.new('Fleet camera'));review.collection.objects.link(cam);review.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=21
 cam.location=(12,-18,12);cam.rotation_euler=(Vector((0,0,1))-cam.location).to_track_quat('-Z','Y').to_euler()
 review.render.engine='CYCLES';review.cycles.samples=12;review.cycles.use_denoising=True;review.render.resolution_x=1800;review.render.resolution_y=1100;review.render.resolution_percentage=100;review.render.image_settings.file_format='PNG';review.view_settings.view_transform='AgX'
 bpy.context.window.scene=review;bpy.data.scenes.remove(holding)
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':area.spaces.active.shading.type='MATERIAL';area.spaces.active.region_3d.view_perspective='CAMERA'
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
 report=dict(status='modeled; awaiting export/import',models=records,palette_sha256=__import__('hashlib').sha256((ART/'Traffic_Palette_512.png').read_bytes()).hexdigest(),material='Traffic_Palette',steering='RHD anchors; opaque windows, no interior',blender_forward='-Y',unity_forward='+Z')
 (DOC/'fleet-models.json').write_text(json.dumps(report,indent=2))
 print('TRAFFIC_FLEET_MODELED',json.dumps(records),flush=True)

def export_render():
 assert bpy.app.background,'FBX export is background-only.'
 bpy.ops.wm.open_mainfile(filepath=str(BLEND));asset=bpy.data.scenes['TRF_Fleet_Asset'];bpy.context.window.scene=asset
 for model,s in SPECS.items():
  for style in s['colors']:
   root=bpy.data.objects[model+'_'+style];root.hide_viewport=False;root.hide_render=False;bpy.ops.object.select_all(action='DESELECT')
   for o in [root]+list(root.children):o.hide_viewport=False;o.hide_set(False);o.select_set(True)
   bpy.context.view_layer.objects.active=root
   bpy.ops.export_scene.fbx(filepath=str(ART/(model+'_'+style+'.fbx')),use_selection=True,object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',use_mesh_modifiers=False,mesh_smooth_type='FACE',use_triangles=True,bake_anim=False,add_leaf_bones=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP')
 if '--export-only' in sys.argv:return
 scene=bpy.data.scenes['TRF_Fleet_Review'];bpy.context.window.scene=scene;cam=scene.camera
 def render(name,pos,target,scale):
  cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;scene.render.filepath=str(DOC/(name+'.png'));bpy.ops.render.render(write_still=True)
 render('fleet-blender-comparison',(12,-18,12),(0,0,1),21)
 scene.render.resolution_x=1280;scene.render.resolution_y=800;scene.cycles.samples=8
 # Nine directional views, reused studio; no player or other type leaks into detail images.
 for idx,(model,s) in enumerate(SPECS.items()):
  root=bpy.data.objects['REVIEW_'+model+'_Mint'];x=root.location.x
  for o in scene.objects:
   if o.parent:o.hide_render=o.parent!=root
  length=s['length'];height=next(r['dimensions_blender_xyz'][2] for r in json.loads((DOC/'fleet-models.json').read_text())['models'] if r['id']==model)
  render(model+'-front',(x,-10,height*.65),(x,0,height*.5),max(3.6,height*1.8))
  render(model+'-side',(x+10,0,height*.65),(x,0,height*.5),length+1.1)
  render(model+'-rear',(x,10,height*.65),(x,0,height*.5),max(3.6,height*1.8))
 print('TRAFFIC_FLEET_EXPORTED_AND_RENDERED',flush=True)

if __name__=='__main__':
 if '--export-render' in sys.argv or '--export-only' in sys.argv:export_render()
 else:build()
