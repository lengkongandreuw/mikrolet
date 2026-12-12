"""Review renders from the actual rig, not concept art. Background Blender only."""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'Documentation/Phase4-Assets/Characters'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'SourceAssets/Characters/Prepared/CHR_Casual_01.blend'))
s=bpy.data.scenes['Passenger_01_Asset'];bpy.context.window.scene=s
rig=bpy.data.objects['CHR_Casual_01']
s.render.engine='BLENDER_EEVEE_NEXT'
s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
s.world=bpy.data.worlds.new('Passenger Review World');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.68,.73,.75,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.65
s.view_settings.view_transform='AgX'
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002));ground=bpy.context.object;ground.name='REVIEW_Ground'
mat=bpy.data.materials.new('Review Ground');mat.diffuse_color=(.40,.47,.46,1);ground.data.materials.append(mat)
for loc,power,size in [((2,-3,4),180,4),((-3,-1,2),100,3)]:
 bpy.ops.object.light_add(type='AREA',location=loc);light=bpy.context.object;light.data.energy=power;light.data.shape='DISK';light.data.size=size;light.rotation_euler=(Vector((0,0,.6))-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();camera=bpy.context.object;s.camera=camera;camera.data.type='ORTHO';camera.data.lens=50
grid=bpy.data.curves.new('Review 10cm Ground Grid','CURVE');grid.dimensions='3D';grid.bevel_depth=.0006;grid.resolution_u=1
for i in range(-6,7):
 for a,b in [((i*.1,-.6,-.001),(i*.1,.6,-.001)),((-.6,i*.1,-.001),(.6,i*.1,-.001))]:
  spline=grid.splines.new('POLY');spline.points.add(1);spline.points[0].co=(*a,1);spline.points[1].co=(*b,1)
gridobj=bpy.data.objects.new('REVIEW_Ground_Grid',grid);s.collection.objects.link(gridobj);gridobj.hide_render=True
gridmat=bpy.data.materials.new('Review Grid Ink');gridmat.diffuse_color=(.20,.28,.27,1);grid.materials.append(gridmat)
def render(name,clip,frame,pos,target,scale,width=1000,height=1000):
 rig.animation_data.action=bpy.data.actions[clip];s.frame_set(frame)
 camera.location=pos;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale
 s.render.resolution_x=width;s.render.resolution_y=height;s.render.filepath=str(DOC/(name+'.png'));bpy.ops.render.render(write_still=True)
if '--sit-only' in sys.argv:
 render('sit-debug','Sit',1,(1.6,-3,1.35),(0,-.04,.52),1.4);sys.exit(0)
render('character-front','Idle',1,(0,-3,.85),(0,0,.65),1.52)
if '--first-only' not in sys.argv:
 render('character-side','Idle',1,(3,0,.85),(0,0,.65),1.52)
 render('character-back','Idle',1,(0,3,.85),(0,0,.65),1.52)
 for clip,frame in [('Idle',1),('Walk',16),('Sit',1)]:
  if clip=='Sit':
   bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.15,.268));seat=bpy.context.object;seat.name='REVIEW_Seat';seat.scale=(.40,.34,.035)
   seatmat=bpy.data.materials.new('Review Seat');seatmat.diffuse_color=(.22,.36,.38,1);seat.data.materials.append(seatmat)
   render('sit-full','Sit',1,(1.6,-3,1.35),(0,-.04,.52),1.4)
  for angle,pos in [('front',(0,-3,.43)),('side',(3,-.02,.42)),('back',(0,3,.43))]:
   gridobj.hide_render=False
   render('feet-'+clip.lower()+'-'+angle,clip,frame,pos,(0,-.03,.20),.67,1000,750)
   gridobj.hide_render=True
  if clip=='Sit':bpy.data.objects.remove(seat,do_unlink=True)
 for index,frame in enumerate([1,11,21,31,41,51]):
  render('walk-'+str(index+1),'Walk',frame,(1.6,-3,1.25),(0,0,.65),1.52,700,850)
print('Passenger review renders complete')
