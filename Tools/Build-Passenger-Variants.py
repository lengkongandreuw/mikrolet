"""Three passenger variants built in Blender MCP, exported in background only.
All use the accepted skeleton datablock, bind poses, UV layout and action datablocks.
Do not overwrite the accepted casual character or any UserDrop.
"""
import bpy,bmesh,math,json,sys,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/Characters/Prepared'
ART=ROOT/'Assets/_Mikrolet/Art/Characters'
DOC=ROOT/'Documentation/Phase4-Assets/Characters/Variants'
BLEND=OUT/'CHR_Passenger_Variants.blend'
SPEC={
 'CHR_Student_01':dict(role='Pelajar',shirt=(.77,.79,.73),pants=(.36,.045,.035),hair=(.026,.021,.018),bag=(.035,.20,.17)),
 'CHR_Office_01':dict(role='Pekerja kantor',shirt=(.32,.51,.58),pants=(.055,.075,.10),hair=(.055,.028,.017),bag=(.18,.085,.035)),
 'CHR_Market_01':dict(role='Ibu ke pasar',shirt=(.52,.23,.14),pants=(.13,.19,.17),hair=(.035,.018,.012),bag=(.48,.28,.10))}
spec=importlib.util.spec_from_file_location('passenger_base',ROOT/'Tools/Build-Passenger-01.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)

def signature(rig):
 return [{'name':b.name,'parent':b.parent.name if b.parent else None,'matrix':[[round(v,7) for v in row] for row in b.matrix_local]} for b in rig.data.bones]

def sample(image,uv):
 x=min(511,max(0,int(uv.x*512)));y=min(511,max(0,int(uv.y*512)));k=(y*512+x)*4
 return tuple(image[k:k+3])

class Details:
 def __init__(self):self.v=[];self.f=[];self.color=[];self.bones=[]
 def add(self,verts,faces,color,bone='Head',transform=None):
  off=len(self.v);self.v.extend([tuple(transform@Vector(p) if transform else p) for p in verts]);self.f.extend([tuple(off+i for i in f) for f in faces]);self.color.extend([color]*len(faces));self.bones.extend([bone]*len(verts))
 def box(self,center,size,color,bone='Spine',bevel=.004,transform=None):
  bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
  for v in bm.verts:v.co=Vector(center)+Vector(tuple(v.co[i]*size[i] for i in range(3)))
  if bevel:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=1,affect='EDGES')
  bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.verts.index_update()
  self.add([v.co for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],color,bone,transform);bm.free()
 def ellipsoid(self,center,radii,color,bone='Head',segments=8,rings=4,transform=None):
  bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=segments,v_segments=rings,radius=1)
  for v in bm.verts:v.co=Vector(center)+Vector(tuple(v.co[i]*radii[i] for i in range(3)))
  bm.verts.index_update();self.add([v.co for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],color,bone,transform);bm.free()
 def ribbon(self,points,width,color,bone='Spine',transform=None):
  vs=[]
  for p in points:vs.extend([(p[0]-width/2,p[1],p[2]),(p[0]+width/2,p[1],p[2])])
  self.add(vs,[(i*2,i*2+1,i*2+3,i*2+2) for i in range(len(points)-1)],color,bone,transform)
 def finish(self,name,rig,material,scene):
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f);mesh.update();uv=mesh.uv_layers.new(name='Passenger_Atlas')
  for p,c in zip(mesh.polygons,self.color):
   for li in p.loop_indices:uv.data[li].uv=(.93,(c+.5)/16)
   p.use_smooth=self.bones[p.vertices[0]]=='Head' or self.bones[p.vertices[0]].startswith('Foot_')
  # Blender shows both sides by default; Unity Lit culls the back. Orient open
  # garment panels/straps toward the character's front before FBX export.
  bm=bmesh.new();bm.from_mesh(mesh)
  for face in bm.faces:
   if any(e.is_boundary for e in face.edges) and face.calc_center_median().y<-.08 and face.normal.y>0:face.normal_flip()
  bm.to_mesh(mesh);bm.free()
  obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj);obj.data.materials.append(material);obj.parent=rig
  for bone in set(self.bones):
   group=obj.vertex_groups.new(name=bone);group.add([i for i,b in enumerate(self.bones) if b==bone],1,'REPLACE')
  arm=obj.modifiers.new('Shared Passenger Skin','ARMATURE');arm.object=rig
  return obj

def hair_cap(d,kind):
 # A rounded cut with a high forehead line leaves the original face/ears visible.
 n=16;rings=4;vs=[(0,.008,1.300)];fs=[]
 for r in range(1,rings+1):
  for j in range(n):
   angle=math.tau*j/n;front=(1+math.cos(angle))/2
   bottom=1.025+.153*front**2
   if kind=='CHR_Student_01':bottom+=.012*(1-front)
   if kind=='CHR_Market_01':bottom-=.018*(1-front)
   end=math.acos(max(-1,min(1,(bottom-1.12)/.18)));phi=end*r/rings
   x=.178*math.sin(phi)*math.sin(angle);y=.010-.154*math.sin(phi)*math.cos(angle);z=1.12+.18*math.cos(phi)
   if kind=='CHR_Office_01':z+=.014*max(0,math.sin(angle))*math.sin(phi)
   vs.append((x,y,z))
 for j in range(n):fs.append((0,1+j,1+(j+1)%n))
 for r in range(rings-1):
  for j in range(n):fs.append((1+r*n+j,1+(r+1)*n+j,1+(r+1)*n+(j+1)%n,1+r*n+(j+1)%n))
 d.add(vs,fs,0)
 if kind=='CHR_Student_01':
  # Three compact fringe points change the outline, rather than recolouring a quiff.
  for x in (-.066,0,.066):d.add([(x-.034,-.138,1.215),(x+.034,-.138,1.215),(x+.012,-.149,1.171),(x,-.123,1.218)],[(0,2,1),(0,3,2),(1,2,3),(0,1,3)],0)
 elif kind=='CHR_Office_01':
  d.ellipsoid((.055,-.092,1.253),(.103,.066,.043),1,segments=10,rings=4)
  d.ribbon([(-.063,-.113,1.236),(-.069,-.062,1.286),(-.061,.012,1.298)],.006,0)
 else:
  d.ellipsoid((0,.151,1.143),(.095,.067,.080),0,segments=10,rings=4)
  d.ellipsoid((-.09,-.112,1.20),(.057,.035,.035),1,segments=8,rings=3)
  for sign in (-1,1):d.ellipsoid((sign*.137,-.038,1.115),(.032,.055,.085),0,segments=8,rings=3)

def ankle_liners(d):
 # The source trouser retopology leaves small irregular edges above the shoes.
 # An inner skin sleeve closes that joint without changing soles or shoe shape.
 for side,sign in [('L',1),('R',-1)]:
  vs=[(sign*.137+.018*math.cos(j*math.tau/8),.012+.020*math.sin(j*math.tau/8),z) for z in (.102,.145) for j in range(8)]
  d.add(vs,[(j,(j+1)%8,(j+1)%8+8,j+8) for j in range(8)],6,'Foot_'+side)

def recolour(name,source):
 cfg=SPEC[name];img=source.copy();img.name=name+'_512';pixels=list(source.pixels[:])
 for y in range(512):
  for x in range(448):
   u=x/512;v=y/512;k=(y*512+x)*4;rgb=pixels[k:k+3]
   if max(rgb)<.003:continue
   clothing=(.44<=u<=.84 and .59<=v<=.98) or (.43<=u<=.82 and .36<=v<=.56)
   trousers=.02<=u<=.39 and .20<=v<=.56
   skin=rgb[0]>rgb[1]*1.3 and rgb[0]>rgb[2]*1.5
   if (clothing or trousers) and not skin:
    tint=cfg['shirt'] if clothing else cfg['pants'];lum=sum(rgb)/3;shade=min(1.25,.55+1.1*lum)
    pixels[k:k+3]=[min(1,c*shade) for c in tint]
 palette=[cfg['hair'],tuple(min(1,c*1.7+.012) for c in cfg['hair']),cfg['shirt'],cfg['pants'],cfg['bag'],(.67,.45,.13),(.912,.683,.565),(.76,.75,.65),(.12,.30,.055),(.66,.19,.025),(.24,.12,.045),(.36,.48,.30),(.025,.045,.065),(.64,.52,.31),(.38,.055,.035),(.08,.15,.19)]
 for y in range(512):
  col=palette[y//32]
  for x in range(448,512):k=(y*512+x)*4;pixels[k:k+4]=[*col,1]
 img.pixels[:]=pixels;img.filepath_raw=str(ART/(name+'_512.png'));img.file_format='PNG';img.save();img.pack()
 return img

def make_variant(name,reference,reference_body,image):
 cfg=SPEC[name];scene=bpy.data.scenes.new(name+'_Asset');bpy.context.window.scene=scene;scene.render.fps=30
 rig=reference.copy();rig.name=name;scene.collection.objects.link(rig);rig.animation_data.action=bpy.data.actions['Idle']
 body=reference_body.copy();body.data=reference_body.data.copy();body.name=name+'_Body';scene.collection.objects.link(body);body.parent=rig
 for mod in body.modifiers:
  if mod.type=='ARMATURE':mod.object=rig
 # Remove only grey hair surface; retain the painted face, eyebrows, ears, neck.
 pixels=list(image.pixels[:]);uv=body.data.uv_layers.active.data;remove=[]
 for p in body.data.polygons:
  c=p.center
  if c.z<.99:continue
  cols=[sample(pixels,uv[li].uv) for li in p.loop_indices];col=[sum(c[i] for c in cols)/len(cols) for i in range(3)];sat=(max(col)-min(col))/max(.001,max(col))
  if c.z>1.185 or (sat<.30 and c.z>1.0 and c.y>-.035) or (sat<.40 and c.z>1.155 and abs(c.x)>.13) or (sat<.30 and c.z>1.17 and abs(c.x)>.10):remove.append(p.index)
 bm=bmesh.new();bm.from_mesh(body.data);bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[bm.faces[i] for i in remove],context='FACES');bm.to_mesh(body.data);bm.free()
 texture=recolour(name,image);material=bpy.data.materials.new(name+'_Material');material.use_nodes=True;nt=material.node_tree;shader=nt.nodes.get('Principled BSDF');shader.inputs['Roughness'].default_value=.88
 tex=nt.nodes.new('ShaderNodeTexImage');tex.image=texture;nt.links.new(tex.outputs['Color'],shader.inputs['Base Color']);body.data.materials.clear();body.data.materials.append(material)
 # Anatomical changes keep all leg joints, soles, weights and bind matrices intact.
 if name=='CHR_Student_01':
  bm=bmesh.new();bm.from_mesh(body.data)
  for x in (-.34,.34):bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,plane_co=(x,0,0),plane_no=(1,0,0),clear_inner=False,clear_outer=False)
  bm.to_mesh(body.data);bm.free()
  for v in body.data.vertices:
   if .345<abs(v.co.x)<.535 and .80<v.co.z<.96:v.co.y*=.84;v.co.z=.884+(v.co.z-.884)*.84
  body.data.update()
  for p in body.data.polygons:
   center=sum((body.data.vertices[i].co for i in p.vertices),Vector())/len(p.vertices)
   if .34<abs(center.x)<.535 and .78<center.z<.98:
    for li in p.loop_indices:body.data.uv_layers.active.data[li].uv=(.93,6.5/16)
 elif name=='CHR_Market_01':
  for v in body.data.vertices:
   if .548<v.co.z<.68 and abs(v.co.x)<.17:
    factor=1-base.smooth(.548,.68,v.co.z);v.co.x*=1+.08*factor;v.co.z-=.025*factor
 body.data.update();scene.frame_set(1);bpy.context.view_layer.update()
 d=Details();hair_cap(d,name);ankle_liners(d)
 if name=='CHR_Student_01':
  d.box((0,.131,.75),(.235,.105,.25),4);d.box((0,.192,.705),(.155,.035,.10),15)
  for sign in (-1,1):d.ribbon([(sign*.10,-.098,.90),(sign*.113,-.132,.78),(sign*.106,-.125,.635)],.024,4,'Chest')
  d.add([(-.017,-.121,.912),(.017,-.121,.912),(.013,-.137,.865),(0,-.139,.847),(-.013,-.137,.865)],[(0,1,2,3,4)],14,'Chest')
 elif name=='CHR_Office_01':
  for sign in (-1,1):
   d.add([(sign*.024,-.118,.905),(sign*.125,-.113,.85),(sign*.126,-.140,.62),(sign*.022,-.140,.61)],[(0,1,2,3)],12,'Spine')
  d.add([(-.015,-.130,.908),(.015,-.130,.908),(.020,-.146,.76),(0,-.150,.73),(-.02,-.146,.76)],[(0,1,2,3,4)],4,'Chest')
  hand=rig.pose.bones['Hand_R'];transform=hand.bone.matrix_local@hand.matrix.inverted()
  d.box((-.242,-.015,.365),(.05,.21,.15),4,'Hand_R',transform=transform)
  for cy in (-.057,.027):d.box((-.242,cy,.46),(.010,.009,.037),10,'Hand_R',bevel=0,transform=transform)
  d.box((-.242,-.015,.48),(.012,.09,.010),10,'Hand_R',bevel=0,transform=transform)
  d.box((-.269,-.015,.405),(.004,.035,.014),5,'Hand_R',bevel=0,transform=transform)
 else:
  d.add([(-.08,-.126,.87),(.08,-.126,.87),(.115,-.145,.63),(-.115,-.145,.63)],[(0,1,2,3)],11,'Spine')
  d.box((0,-.15,.69),(.13,.006,.065),13,'Spine',bevel=0)
  hand=rig.pose.bones['Hand_L'];transform=hand.bone.matrix_local@hand.matrix.inverted()
  # An eight-sided basket, rim, handle and two pieces of produce.
  vs=[]
  for z,rx,ry in [(.29,.027,.078),(.43,.043,.10),(.442,.045,.103)]:
   vs.extend([(.255+rx*math.cos(j*math.tau/8),-.015+ry*math.sin(j*math.tau/8),z) for j in range(8)])
  fs=[tuple(reversed(range(8)))]+[(r*8+j,r*8+(j+1)%8,(r+1)*8+(j+1)%8,(r+1)*8+j) for r in range(2) for j in range(8)]
  d.add(vs,fs,4,'Hand_L',transform)
  for cy in (-.085,.055):d.box((.255,cy,.46),(.008,.009,.047),13,'Hand_L',bevel=0,transform=transform)
  d.box((.255,-.015,.485),(.009,.15,.008),13,'Hand_L',bevel=0,transform=transform)
  d.ellipsoid((.255,-.055,.445),(.032,.035,.031),8,'Hand_L',segments=8,rings=3,transform=transform)
  d.ellipsoid((.254,.025,.448),(.025,.048,.019),9,'Hand_L',segments=6,rings=3,transform=transform)
 details=d.finish(name+'_Details',rig,material,scene)
 rig['body_name']=body.name;rig['details_name']=details.name;rig['role']=cfg['role'];rig['shared_animation_source']='CHR_Casual_01: Idle, Walk, Sit';rig['export_armature_name']='CHR_Casual_01'
 rig['skeleton_signature']=hashlib.sha256(json.dumps(signature(rig),sort_keys=True).encode()).hexdigest()
 tris=0
 for obj in (body,details):obj.data.calc_loop_triangles();tris+=len(obj.data.loop_triangles)
 return {'name':name,'role':cfg['role'],'triangles':tris,'bones':len(rig.data.bones),'texture':[512,512],'materials':1,'removed_original_hair_faces':len(remove),'skeleton_signature':rig['skeleton_signature']}

def build():
 DOC.mkdir(parents=True,exist_ok=True)
 reference=bpy.data.objects['CHR_Casual_01'];reference_body=bpy.data.objects['Passenger_Body'];image=reference_body.data.materials[0].node_tree.nodes['BAKE_TARGET'].image
 bpy.context.scene.name='Reference_Casual_Asset';baseline=signature(reference);report=[]
 for name in SPEC:
  report.append(make_variant(name,reference,reference_body,image));assert signature(bpy.data.objects[name])==baseline
 for row in report:assert row['triangles']<=3000,row
 # Remove the bake-only source from this new file; keep the casual reference untouched on disk.
 hi=bpy.data.objects.get('SOURCE_HIGH_BAKE_ONLY')
 if hi:bpy.data.objects.remove(hi,do_unlink=True)
 bpy.context.window.scene=bpy.data.scenes['CHR_Student_01_Asset'];bpy.context.scene.frame_set(1)
 bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=False,do_recursive=True)
 for img in bpy.data.images:
  if img.type=='IMAGE' and img.users:
   if not img.has_data:img.reload()
   img.pack()
 (DOC/'inventory.json').write_text(json.dumps(report,indent=2))
 bpy.ops.wm.save_as_mainfile(filepath=str(BLEND));print(json.dumps(report))

def export_validate():
 bpy.ops.wm.open_mainfile(filepath=str(BLEND));reports=[]
 baseline=signature(bpy.data.objects['CHR_Casual_01'])
 for name in SPEC:
  rig=bpy.data.objects[name];body=bpy.data.objects[rig['body_name']];details=bpy.data.objects[rig['details_name']]
  bpy.context.window.scene=bpy.data.scenes[name+'_Asset'];bpy.context.scene.render.fps=30
  assert signature(rig)==baseline
  # Generic animation paths must exactly match the accepted model's armature name.
  original=bpy.data.objects['CHR_Casual_01'];original.name='REFERENCE_Casual'
  rig.name='CHR_Casual_01';base.activate(rig);body.select_set(True);details.select_set(True)
  bpy.ops.export_scene.fbx(filepath=str(ART/(name+'.fbx')),use_selection=True,object_types={'ARMATURE','MESH'},axis_forward='-Z',axis_up='Y',add_leaf_bones=False,use_armature_deform_only=True,bake_anim=False,use_mesh_modifiers=True,path_mode='STRIP')
  rig.name=name;original.name='CHR_Casual_01'
  dest=DOC/name;dest.mkdir(parents=True,exist_ok=True)
  # Reuse the accepted per-frame skin checks on the actual variant body and details.
  old_body=bpy.data.objects['Passenger_Body'];old_bag=bpy.data.objects['Casual_Satchel']
  old_body.name='REFERENCE_Body';old_bag.name='REFERENCE_Bag';body_name=body.name;details_name=details.name
  body.name='Passenger_Body';details.name='Casual_Satchel'
  base.NAME=name;base.DOC=dest;base.validate()
  result=json.loads((dest/'blender-validation.json').read_text());result['skeleton_matches_accepted']=True;result['shared_action_datablocks']=True
  (dest/'blender-validation.json').write_text(json.dumps(result,indent=2));reports.append(result)
  body.name=body_name;details.name=details_name;old_body.name='Passenger_Body';old_bag.name='Casual_Satchel'
 (DOC/'blender-validation.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports))

if __name__=='__main__':
 if '--export-validate' in sys.argv:export_validate()
 else:build()
