"""Render actual variants and the accepted character. Never saves review scene changes."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'Documentation/Phase4-Assets/Characters/Variants'
NAMES=['CHR_Student_01','CHR_Office_01','CHR_Market_01']
template=(ROOT/'Tools/Render-Passenger-01.py').read_text(encoding='utf-8-sig')
for name in NAMES:
 (DOC/name).mkdir(parents=True,exist_ok=True)
 code=template.replace("DOC=ROOT/'Documentation/Phase4-Assets/Characters'","DOC=ROOT/'Documentation/Phase4-Assets/Characters/Variants/"+name+"'")
 code=code.replace('CHR_Casual_01.blend','CHR_Passenger_Variants.blend').replace("'Passenger_01_Asset'","'"+name+"_Asset'").replace("bpy.data.objects['CHR_Casual_01']","bpy.data.objects['"+name+"']")
 code=code.replace("s.render.engine='BLENDER_EEVEE_NEXT'","s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=16")
 # Resume only complete PNGs from this exact saved source revision.
 code=code.replace(" rig.animation_data.action=bpy.data.actions[clip];s.frame_set(frame)"," target_file=DOC/(name+'.png')\n source_file=ROOT/'SourceAssets/Characters/Prepared/CHR_Passenger_Variants.blend'\n if target_file.exists() and target_file.stat().st_mtime>source_file.stat().st_mtime and target_file.read_bytes()[-12:]==bytes([0,0,0,0,73,69,78,68,174,66,96,130]):return\n rig.animation_data.action=bpy.data.actions[clip];s.frame_set(frame)")
 # Six Walk storyboard frames are shared with the accepted clip; per-variant foot
 # closeups and a seated full shot still come from each variant's actual skin.
 code=code.replace("for index,frame in enumerate([1,11,21,31,41,51]):","for index,frame in enumerate([]):")
 exec(compile(code,'Render-Passenger-01.py','exec'),{'__name__':'variant_render','__file__':str(ROOT/'Tools/Render-Passenger-01.py')})

# The last rendered scene supplies lighting and camera for a four-character lineup.
s=bpy.context.scene;camera=s.camera
for obj in list(s.objects):
 if obj.type in {'ARMATURE','MESH'} and not obj.name.startswith('REVIEW_'):obj.hide_render=True
roots=[]
for name,x in zip(['CHR_Casual_01']+NAMES,[-1.35,-.45,.45,1.35]):
 source=bpy.data.objects[name];root=source.copy();root.name='REVIEW_'+name;s.collection.objects.link(root);root.location=(x,0,0);root.animation_data.action=bpy.data.actions['Idle'];root.hide_render=False;roots.append(root)
 for child in source.children:
  if child.type!='MESH':continue
  obj=child.copy();obj.name='REVIEW_'+child.name;s.collection.objects.link(obj);obj.parent=root;obj.hide_render=False
  for mod in obj.modifiers:
   if mod.type=='ARMATURE':mod.object=root
camera.location=(2,-7,2.1);camera.rotation_euler=(Vector((0,0,.65))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=4.05
s.render.resolution_x=1800;s.render.resolution_y=850
for clip,frame in [('Idle',1),('Walk',16),('Sit',1)]:
 for root in roots:root.animation_data.action=bpy.data.actions[clip]
 s.frame_set(frame);s.render.filepath=str(DOC/('lineup-'+clip.lower()+'.png'));bpy.ops.render.render(write_still=True)
print('Variant render evidence complete')
