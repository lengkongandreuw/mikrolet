"""First review passenger. Build through Blender MCP; bake/export/render in background.
Original UserDrop is read only. Units metres, front -Y. No gameplay files touched.
"""
import bpy, bmesh, math, json, sys, csv, heapq
from pathlib import Path
from mathutils import Vector, Matrix

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/Characters/Prepared'
ART=ROOT/'Assets/_Mikrolet/Art/Characters'
DOC=ROOT/'Documentation/Phase4-Assets/Characters'
BLEND=OUT/'CHR_Casual_01.blend'
NAME='CHR_Casual_01'
FPS=30
def activate(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def matrix_at(rest,head,tail=None):
 rot=(rest.tail_local-rest.head_local).rotation_difference(Vector(tail)-Vector(head)).to_matrix().to_4x4() if tail is not None else Matrix.Identity(4)
 return Matrix.Translation(Vector(head))@rot@rest.matrix_local.to_3x3().to_4x4()

def retopo_pants(low,source):
 """Regular knee/hip loops replace AI triangles that collapse in a seated pose."""
 if low.get('pants_retopology'):return
 bm=bmesh.new();bm.from_mesh(low.data)
 remove=[v for v in bm.verts if .14<v.co.z<.548]
 bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(low.data);bm.free()
 verts=[tuple(v.co) for v in low.data.vertices];faces=[tuple(p.vertices) for p in low.data.polygons]
 levels=[.142,.158,.177,.245,.284,.312,.340,.39,.44,.48,.515,.551]
 for sign in (1,-1):
  start=len(verts)
  for z in levels:
   points=[v.co for v in source.data.vertices if abs(v.co.z-z)<.018 and v.co.x*sign>.002]
   # Sample source silhouette, with a regular ring topology for predictable bends.
   xmin=min(p.x*sign for p in points);xmax=max(p.x*sign for p in points)
   cx=(xmin+xmax)*.5;rx=(xmax-xmin)*.5
   ymin=min(p.y for p in points);ymax=max(p.y for p in points);cy=(ymin+ymax)*.5;ry=(ymax-ymin)*.5
   for j in range(12):
    theta=math.tau*j/12;verts.append((sign*(cx+rx*math.cos(theta)),cy+ry*math.sin(theta),z))
  for ring in range(len(levels)-1):
   for j in range(12):
    f=(start+ring*12+j,start+ring*12+(j+1)%12,start+(ring+1)*12+(j+1)%12,start+(ring+1)*12+j)
    faces.append(f if sign>0 else tuple(reversed(f)))
  faces.append(tuple(start+(len(levels)-1)*12+j for j in (range(12) if sign>0 else reversed(range(12)))))
 mesh=bpy.data.meshes.new('Passenger_Clean_Knee_Loops');mesh.from_pydata(verts,[],faces);mesh.update()
 for mat in low.data.materials:mesh.materials.append(mat)
 low.data=mesh;low['pants_retopology']=True
 for p in mesh.polygons:p.use_smooth=True
 # Existing upper body and shoe indices retain their original vertex groups.
 # Reassign all weights below the shirt after the replacement.
 for v in mesh.vertices:
  if v.co.z<.552:
   side='L' if v.co.x>=0 else 'R';z=v.co.z
   if z>.44:
    t=1-smooth(.475,.551,z);weights={f'Thigh_{side}':t,'Pelvis':1-t}
   elif z>.17:
    t=smooth(.275,.35,z);weights={f'Shin_{side}':1-t,f'Thigh_{side}':t}
   else:
    t=smooth(.108,.15,z);weights={f'Foot_{side}':1-t,f'Shin_{side}':t}
   for name,w in weights.items():
    group=low.vertex_groups.get(name) or low.vertex_groups.new(name=name)
    if w:group.add([v.index],w,'REPLACE')
 # BMesh deletion renumbers old vertices: restore upper-body weights geometrically.
 for v in mesh.vertices:
  if v.co.z>=.552:
   x,y,z=v.co;ax=abs(x);side='L' if x>=0 else 'R'
   if z>.94:
    t=smooth(.94,.98,z);weights={'Neck':1-t,'Head':t}
   elif z>.80 and ax>.155:
    if ax<.377:
     t=smooth(.32,.42,ax);weights={f'UpperArm_{side}':1-t,f'Forearm_{side}':t}
     if ax<.21:
      t=smooth(.155,.21,ax);weights={'Chest':1-t,f'UpperArm_{side}':t}
    else:
     t=smooth(.51,.55,ax);weights={f'Forearm_{side}':1-t,f'Hand_{side}':t}
   elif z>.86:
    t=smooth(.90,.96,z);weights={'Chest':1-t,'Neck':t}
   elif z>.68:
    t=smooth(.68,.80,z);weights={'Spine':1-t,'Chest':t}
   else:
    t=smooth(.53,.67,z);weights={'Pelvis':1-t,'Spine':t}
   for name,w in weights.items():
    group=low.vertex_groups.get(name) or low.vertex_groups.new(name=name)
    if w:group.add([v.index],w,'REPLACE')

def layout_uv(low):
 """Twelve anatomical atlas panels instead of the source's scattered patches.
 Cylindrical seams sit behind the head/body and inside limbs; shoes have sole panels.
 """
 rects={'head':(.02,.59,.41,.98),'body':(.44,.59,.84,.98),
 'legL':(.02,.20,.19,.56),'legR':(.22,.20,.39,.56),
 'armL':(.43,.36,.61,.56),'armR':(.64,.36,.82,.56),
 'handL':(.43,.21,.61,.33),'handR':(.64,.21,.82,.33),
 'shoeL':(.02,.02,.19,.17),'shoeR':(.22,.02,.39,.17),
 'soleL':(.43,.02,.61,.17),'soleR':(.64,.02,.82,.17)}
 uv=low.data.uv_layers.active;regions={}
 for poly in low.data.polygons:
  center=sum((low.data.vertices[i].co for i in poly.vertices),Vector())/len(poly.vertices)
  x,y,z=center;side='L' if x>=0 else 'R';sign=1 if x>=0 else -1
  if z>.955:region='head';axis='Z';cx=0;lo=.955;hi=1.3
  elif z>.8 and abs(x)>.18:
   region=('hand' if abs(x)>.535 else 'arm')+side;axis='X';cx=0;lo=.535 if abs(x)>.535 else .155;hi=.61 if abs(x)>.535 else .535
  elif z>.54:region='body';axis='Z';cx=0;lo=.54;hi=.955
  elif z>.112:region='leg'+side;axis='Z';cx=sign*.137;lo=.112;hi=.54
  else:region=('sole' if poly.normal.z<-.65 and z<.025 else 'shoe')+side;axis='Z';cx=sign*.153;lo=0;hi=.112
  regions.setdefault(region,[]).append(poly.index)
 # Unwrap disconnected anatomical panels with an actual edge seam, rather than
 # projecting and overlapping concave collars, pockets, fingers or the crotch.
 for region,indices in regions.items():
  oldverts=sorted({i for pi in indices for i in low.data.polygons[pi].vertices});mapping={v:i for i,v in enumerate(oldverts)}
  points=[low.data.vertices[i].co.copy() for i in oldverts]
  mesh=bpy.data.meshes.new('UV panel');mesh.from_pydata(points,[],[[mapping[i] for i in low.data.polygons[pi].vertices] for pi in indices]);mesh.update();mesh.uv_layers.new()
  obj=bpy.data.objects.new('UV temporary',mesh);bpy.context.scene.collection.objects.link(obj);activate(obj)
  axis=0 if region.startswith(('arm','hand')) else 2
  lo=min(p[axis] for p in points);hi=max(p[axis] for p in points)
  ends=[i for i,p in enumerate(points) if p[axis]<lo+(hi-lo)*.12]
  starts=[i for i,p in enumerate(points) if p[axis]>hi-(hi-lo)*.12]
  cx=sum(p.x for p in points)/len(points)
  def cost(p):return abs(p.x-cx)+(max(0,-p.y)*3) if axis==2 else abs(p.z-.884)+max(0,-p.y)*3
  start=min(starts,key=lambda i:cost(points[i]));end=min(ends,key=lambda i:cost(points[i]))
  graph={i:[] for i in range(len(points))}
  edges={}
  for e in mesh.edges:
   a,b=e.vertices;weight=(points[a]-points[b]).length*(1+30*cost((points[a]+points[b])*.5));graph[a].append((b,weight));graph[b].append((a,weight));edges[frozenset((a,b))]=e
  queue=[(0,start)];dist={start:0};prev={}
  while queue:
   d,i=heapq.heappop(queue)
   if i==end:break
   if d>dist[i]:continue
   for j,w in graph[i]:
    if d+w<dist.get(j,1e10):dist[j]=d+w;prev[j]=i;heapq.heappush(queue,(d+w,j))
  i=end
  while i in prev:
   j=prev[i];edges[frozenset((i,j))].use_seam=True;i=j
  bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.unwrap(method='ANGLE_BASED',margin=.02);bpy.ops.uv.pack_islands(rotate=False,margin=.025);bpy.ops.object.mode_set(mode='OBJECT')
  values=mesh.uv_layers.active.data;umin=min(v.uv.x for v in values);umax=max(v.uv.x for v in values);vmin=min(v.uv.y for v in values);vmax=max(v.uv.y for v in values)
  a,b,c,d=rects[region]
  for target,source in zip(indices,mesh.polygons):
   for li,si in zip(low.data.polygons[target].loop_indices,source.loop_indices):
    u,v=values[si].uv;uv.data[li].uv=(a+(c-a)*(u-umin)/max(.00001,umax-umin),b+(d-b)*(v-vmin)/max(.00001,vmax-vmin))
  bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
 activate(low)

def build():
 OUT.mkdir(parents=True,exist_ok=True);ART.mkdir(parents=True,exist_ok=True);DOC.mkdir(parents=True,exist_ok=True)
 s=bpy.data.scenes.new('Passenger_01_Asset');bpy.context.window.scene=s;s.render.fps=FPS
 bpy.ops.import_scene.fbx(filepath=str(ROOT/'SourceAssets/World/UserDrop-2026-12-10/karakter/karakter_dasar.fbx'))
 s.render.fps=FPS;s.render.fps_base=1
 hi=next(o for o in s.objects if o.type=='MESH');hi.name='SOURCE_HIGH_BAKE_ONLY'
 activate(hi);bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 for v in hi.data.vertices:v.co*=1.3
 hi.data.update()
 # Save original texture explicitly; it must not depend on temporary FBX image paths.
 for m in hi.data.materials:
  for n in m.node_tree.nodes:
   if n.type=='TEX_IMAGE' and n.image:
    n.image.filepath=str(ROOT/'SourceAssets/World/UserDrop-2026-12-10/karakter/karakter_dasar.fbm/karakter_dasar_basecolor.jpg')
    n.image.reload()
 low=hi.copy();low.data=hi.data.copy();s.collection.objects.link(low);low.name='Passenger_Body'
 activate(low);mod=low.modifiers.new('Reduce original surface','DECIMATE');mod.ratio=2670/19122
 bpy.ops.object.modifier_apply(modifier=mod.name)
 # Physical soles: trim only the bottom 6 mm into a single ground plane.
 for v in low.data.vertices:
  if v.co.z<.006:v.co.z=0
 low.data.update()
 for uv in list(low.data.uv_layers):low.data.uv_layers.remove(uv)
 low.data.uv_layers.new(name='Passenger_Atlas')
 layout_uv(low)
 image=bpy.data.images.new('Passenger_Casual_512',512,512,alpha=False)
 mat=bpy.data.materials.new('Passenger_Casual');mat.use_nodes=True
 nodes=mat.node_tree.nodes;nodes.clear();tex=nodes.new('ShaderNodeTexImage');tex.image=image;tex.name='BAKE_TARGET';nodes.active=tex
 shader=nodes.new('ShaderNodeBsdfPrincipled');shader.inputs['Roughness'].default_value=.85
 out=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(tex.outputs['Color'],shader.inputs['Base Color']);mat.node_tree.links.new(shader.outputs[0],out.inputs[0])
 low.data.materials.clear();low.data.materials.append(mat)
 for p in low.data.polygons:p.use_smooth=True
 # 18 deform bones; no fingers or auxiliary control skeleton exported.
 data=bpy.data.armatures.new('Passenger_Shared_Skeleton');rig=bpy.data.objects.new(NAME,data);s.collection.objects.link(rig)
 activate(rig);bpy.ops.object.mode_set(mode='EDIT')
 specs=[('Root',(0,0,0),(0,0,.08),None),('Pelvis',(0,0,.54),(0,0,.64),'Root'),('Spine',(0,0,.64),(0,0,.77),'Pelvis'),('Chest',(0,0,.77),(0,0,.91),'Spine'),('Neck',(0,0,.91),(0,0,.99),'Chest'),('Head',(0,0,.99),(0,0,1.26),'Neck')]
 for side,sign in [('L',1),('R',-1)]:
  specs.extend([(f'UpperArm_{side}',(sign*.156,0,.884),(sign*.377,0,.884),'Chest'),(f'Forearm_{side}',(sign*.377,0,.884),(sign*.533,0,.877),f'UpperArm_{side}'),(f'Hand_{side}',(sign*.533,0,.877),(sign*.604,0,.877),f'Forearm_{side}'),(f'Thigh_{side}',(sign*.098,0,.54),(sign*.133,-.013,.312),'Pelvis'),(f'Shin_{side}',(sign*.133,-.013,.312),(sign*.153,.009,.1105),f'Thigh_{side}'),(f'Foot_{side}',(sign*.153,.009,.1105),(sign*.153,-.125,.045),f'Shin_{side}')])
 for name,head,tail,parent in specs:
  b=data.edit_bones.new(name);b.head=head;b.tail=tail
  if parent:b.parent=data.edit_bones[parent]
 bpy.ops.object.mode_set(mode='OBJECT');rig.show_in_front=True;data.display_type='OCTAHEDRAL'
 groups={b.name:low.vertex_groups.new(name=b.name) for b in data.bones}
 for v in low.data.vertices:
  x,y,z=v.co;side='L' if x>=0 else 'R';ax=abs(x)
  if z>.94:
   t=smooth(.94,.98,z);weights={'Neck':1-t,'Head':t}
  elif z>.80 and ax>.155:
   if ax<.377:
    t=smooth(.32,.42,ax);weights={f'UpperArm_{side}':1-t,f'Forearm_{side}':t}
    if ax<.21:
     t=smooth(.155,.21,ax);weights={'Chest':1-t,f'UpperArm_{side}':t}
   else:
    t=smooth(.51,.55,ax);weights={f'Forearm_{side}':1-t,f'Hand_{side}':t}
  elif z>.53:
   if z>.86:
    t=smooth(.90,.96,z);weights={'Chest':1-t,'Neck':t}
   elif z>.68:
    t=smooth(.68,.80,z);weights={'Spine':1-t,'Chest':t}
   else:
    t=smooth(.53,.67,z);weights={'Pelvis':1-t,'Spine':t}
  elif z>.41:
   t=(1-smooth(.43,.54,z))*smooth(.015,.095,ax);weights={f'Thigh_{side}':t,'Pelvis':1-t}
  elif z>.15:
   t=smooth(.275,.35,z);weights={f'Shin_{side}':1-t,f'Thigh_{side}':t}
  else:
   t=smooth(.108,.15,z);weights={f'Foot_{side}':1-t,f'Shin_{side}':t}
  for name,w in weights.items():
   if w>0:groups[name].add([v.index],w,'REPLACE')
 low.parent=rig;arm=low.modifiers.new('Passenger Skin','ARMATURE');arm.object=rig
 # Small ochre crossbody bag. Atlas palette strip is reserved outside baked body UVs.
 verts=[];faces=[];uvs=[]
 def box(center,size,color):
  bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
  for v in bm.verts:v.co=Vector(center)+Vector(tuple(v.co[i]*size[i] for i in range(3)))
  bmesh.ops.bevel(bm,geom=list(bm.edges),offset=.006,segments=1,affect='EDGES');bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.verts.index_update();off=len(verts)
  verts.extend([tuple(v.co) for v in bm.verts]);faces.extend([tuple(off+v.index for v in f.verts) for f in bm.faces]);uvs.extend([(.93,color)]*len(bm.faces));bm.free()
 box((.13,-.115,.60),(.13,.055,.13),.30);box((.13,-.146,.64),(.135,.01,.035),.45)
 # Narrow diagonal strap, four corner mesh, thick enough to read at game scale.
 a=Vector((-.12,-.112,.89));b=Vector((.13,-.112,.62));perp=Vector((.012,0,.011));off=len(verts);verts.extend([a-perp,a+perp,b+perp,b-perp]);faces.append((off,off+1,off+2,off+3));uvs.append((.93,.6))
 mesh=bpy.data.meshes.new('SatchelMesh');mesh.from_pydata(verts,[],faces);mesh.update();bag=bpy.data.objects.new('Casual_Satchel',mesh);s.collection.objects.link(bag);bag.data.materials.append(mat)
 uv=mesh.uv_layers.new(name='Passenger_Atlas')
 for p,col in zip(mesh.polygons,uvs):
  for i in p.loop_indices:uv.data[i].uv=col
 g=bag.vertex_groups.new(name='Spine');g.add(list(range(len(mesh.vertices))),1,'REPLACE');bag.parent=rig;mod=bag.modifiers.new('Passenger Skin','ARMATURE');mod.object=rig
 hi.hide_render=True;hi.hide_set(True)
 rig['asset_contract']='1.3 metres; front -Y; 18 bones; root stays stationary; Walk stride speed 0.20 m/s'
 animate(rig)
 s.frame_set(1);rig.animation_data.action=bpy.data.actions['Idle']
 bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
 print(json.dumps({'file':str(BLEND),'bones':len(data.bones),'meshes':[(o.name,len(o.data.polygons)) for o in (low,bag)]}))

def leg(rig,side,hip,ankle):
 thigh=rig.data.bones['Thigh_'+side];shin=rig.data.bones['Shin_'+side]
 l1=thigh.length;l2=shin.length;d=ankle-hip;dist=d.length;direction=d.normalized()
 assert dist<l1+l2-.0001, ('Leg overextension',dist,l1+l2)
 along=(l1*l1-l2*l2+dist*dist)/(2*dist)
 pole=Vector((0,-1,0));pole=(pole-direction*pole.dot(direction)).normalized()
 knee=hip+direction*along+pole*math.sqrt(max(0,l1*l1-along*along))
 return {thigh.name:matrix_at(thigh,hip,knee),shin.name:matrix_at(shin,knee,ankle),'Foot_'+side:matrix_at(rig.data.bones['Foot_'+side],ankle)}

def targets(rig,clip,frame):
 phase=(frame-1)/60;rest=rig.data.bones
 pelvis=Vector((0,0,.54));rotChest=0;armangle=math.radians(78)
 if clip=='Walk':pelvis.z=.512+.006*math.cos(phase*math.tau*2)
 if clip=='Idle':pelvis.z=.535+.002*math.sin(phase*math.tau)
 if clip=='Sit':pelvis=Vector((0,.10,.285+.0015*math.sin(phase*math.tau)));armangle=math.radians(80)
 delta=pelvis-rest['Pelvis'].head_local
 matrices={b.name:Matrix.Translation(delta)@b.matrix_local for b in rest};matrices['Root']=rest['Root'].matrix_local.copy()
 for side,sign,offset in [('L',1,0),('R',-1,.5)]:
  f=(phase+offset)%1
  ankle=Vector((sign*.159,.009,.1105))
  if clip=='Walk':
   # Stance 0..0.6: linear backward travel at .20 m/s, zero vertical motion.
   # Swing: smooth return, flat foot with 70mm toe clearance. Root motion is external.
   if f<.6:ankle.y+=-.12+.4*f
   else:
    u=(f-.6)/.4;t=u*u*(3-2*u);ankle.y+=.12-.24*t;ankle.z+=.07*math.sin(math.pi*u)**2
  elif clip=='Sit':ankle.y=-.19
  hip=rest['Thigh_'+side].head_local+delta
  hip.x+=sign*.006
  matrices.update(leg(rig,side,hip,ankle))
  shoulder=rest['UpperArm_'+side].head_local+delta
  swing=.18*math.sin(phase*math.tau+offset*math.tau) if clip=='Walk' else .015*math.sin(phase*math.tau)
  if clip=='Sit':
   elbow=shoulder+Vector((sign*.04,-.04,-.215));hand=elbow+Vector((sign*.01,-.14,-.06))
  else:
   elbow=shoulder+Vector((sign*.055,swing*.45,-.214));hand=elbow+Vector((sign*.015,swing*.35,-.154))
  matrices['UpperArm_'+side]=matrix_at(rest['UpperArm_'+side],shoulder,elbow)
  matrices['Forearm_'+side]=matrix_at(rest['Forearm_'+side],elbow,hand)
  handtail=hand+Vector((sign*.003,0,-.071))
  matrices['Hand_'+side]=matrix_at(rest['Hand_'+side],hand,handtail)
 return matrices

def animate(rig):
 rig.animation_data_create()
 for clip in ('Idle','Walk','Sit'):
  old=bpy.data.actions.get(clip)
  if old:bpy.data.actions.remove(old)
  action=bpy.data.actions.new(clip);rig.animation_data.action=action
  prev={}
  for frame in range(1,62):
   desired=targets(rig,clip,frame)
   for p in rig.pose.bones:
    b=p.bone;local=b.matrix_local if not b.parent else b.parent.matrix_local.inverted()@b.matrix_local
    basis=local.inverted()@(desired[b.parent.name].inverted()@desired[b.name] if b.parent else desired[b.name])
    loc,q,scale=basis.decompose()
    if p.name in prev and prev[p.name].dot(q)<0:q.negate()
    prev[p.name]=q.copy();p.rotation_mode='QUATERNION';p.location=loc;p.rotation_quaternion=q;p.scale=scale
    p.keyframe_insert('location',frame=frame,group=p.name);p.keyframe_insert('rotation_quaternion',frame=frame,group=p.name);p.keyframe_insert('scale',frame=frame,group=p.name)
   for fc in action.fcurves:
    for key in fc.keyframe_points:key.interpolation='LINEAR'
  action.use_fake_user=True

def bake_export():
 bpy.ops.wm.open_mainfile(filepath=str(BLEND));s=bpy.data.scenes['Passenger_01_Asset'];bpy.context.window.scene=s
 s.render.fps=FPS;s.render.fps_base=1
 # Save an isolated character source file, without copied traffic-review scenes.
 for other in list(bpy.data.scenes):
  if other!=s:bpy.data.scenes.remove(other)
 for obj in list(bpy.data.objects):
  if obj.name not in s.objects:bpy.data.objects.remove(obj,do_unlink=True)
 rig=bpy.data.objects[NAME];low=bpy.data.objects['Passenger_Body'];hi=bpy.data.objects['SOURCE_HIGH_BAKE_ONLY']
 animate(rig)
 retopo_pants(low,hi)
 if not low.data.uv_layers:low.data.uv_layers.new(name='Passenger_Atlas')
 layout_uv(low)
 for v in low.data.vertices:
  x,y,z=v.co
  if .41<z<=.53 and not low.get('pants_retopology'):
   for group in low.vertex_groups:group.remove([v.index])
   t=(1-smooth(.43,.54,z))*smooth(.015,.095,abs(x));side='L' if x>=0 else 'R'
   low.vertex_groups['Thigh_'+side].add([v.index],t,'REPLACE');low.vertex_groups['Pelvis'].add([v.index],1-t,'REPLACE')
 rig.animation_data.action=None
 for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
 bpy.context.view_layer.update();hi.hide_set(False);hi.hide_render=False
 # Bake original painted base colour without lights into the new compact UV layout.
 for mat in hi.data.materials:
  nt=mat.node_tree;tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE');out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
  emission=nt.nodes.new('ShaderNodeEmission');nt.links.new(tex.outputs['Color'],emission.inputs['Color']);nt.links.new(emission.outputs[0],out.inputs['Surface'])
 activate(low);hi.select_set(True);s.render.engine='CYCLES';s.cycles.samples=1;s.cycles.device='CPU';s.render.bake.use_selected_to_active=True;s.render.bake.max_ray_distance=.055;s.render.bake.cage_extrusion=.035;s.render.bake.margin=4;s.render.bake.use_clear=True
 bpy.ops.object.bake(type='EMIT')
 image=low.data.materials[0].node_tree.nodes['BAKE_TARGET'].image
 pixels=list(image.pixels[:]);palette=[(.55,.29,.105),(.70,.43,.19),(.20,.12,.065)]
 for y in range(512):
  color=palette[0 if y<200 else 1 if y<270 else 2]
  for x in range(450,512):
   k=(y*512+x)*4;pixels[k:k+4]=[*color,1]
 image.pixels[:]=pixels;image.filepath_raw=str(ART/'Passenger_Casual_512.png');image.file_format='PNG';image.save();image.pack()
 hi.hide_render=True;hi.hide_set(True)
 rig.animation_data.action=bpy.data.actions['Idle'];s.frame_set(1)
 bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=False,do_recursive=True)
 for img in bpy.data.images:
  if img.type=='IMAGE' and img.users:
   if not img.has_data:img.reload()
   img.pack();img.filepath=bpy.path.relpath(img.filepath)
 bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
 activate(rig)
 for o in rig.children:o.select_set(True)
 bpy.ops.export_scene.fbx(filepath=str(ART/(NAME+'.fbx')),use_selection=True,object_types={'ARMATURE','MESH'},axis_forward='-Z',axis_up='Y',add_leaf_bones=False,use_armature_deform_only=True,bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=True,bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0,path_mode='STRIP',use_mesh_modifiers=True)
 validate()

def validate():
 s=bpy.context.scene;rig=bpy.data.objects[NAME];body=bpy.data.objects['Passenger_Body'];meshes=[body,bpy.data.objects['Casual_Satchel']]
 tris=0
 for o in meshes:o.data.calc_loop_triangles();tris+=len(o.data.loop_triangles)
 soles={side:[v.index for v in body.data.vertices if v.co.z<.0001 and v.co.x*(1 if side=='L' else -1)>0] for side in ('L','R')}
 rows=[];max_error=0;max_slide=0;last={};min_gap=100;max_foot_angle=0;min_knee_forward=100
 for clip in ('Idle','Walk','Sit'):
  rig.animation_data.action=bpy.data.actions[clip]
  for frame in range(1,62):
   s.frame_set(frame);dep=bpy.context.evaluated_depsgraph_get();ev=body.evaluated_get(dep);mesh=ev.to_mesh()
   for side,off in [('L',0),('R',.5)]:
    foot=rig.pose.bones['Foot_'+side]
    angle=foot.matrix.to_quaternion().rotation_difference(foot.bone.matrix_local.to_quaternion()).angle
    max_foot_angle=max(max_foot_angle,math.degrees(angle))
    hip=rig.pose.bones['Thigh_'+side].head;ankle=foot.head;knee=rig.pose.bones['Shin_'+side].head
    direction=(ankle-hip).normalized();pole=Vector((0,-1,0));pole=(pole-direction*pole.dot(direction)).normalized()
    min_knee_forward=min(min_knee_forward,(knee-hip).dot(pole))
    phase=((frame-1)/60+off)%1;stance=clip!='Walk' or phase<.6
    points=[mesh.vertices[i].co.copy() for i in soles[side]]
    err=max(abs(p.z) for p in points);center=sum(points,Vector())/len(points)
    if stance:max_error=max(max_error,err)
    slip=None
    # Treadmill stance: subtract the known 0.20m/s backward foot movement.
    key=(clip,side);prev=last.get(key)
    if clip=='Walk' and stance and prev and prev[0] and phase>prev[1]:
     slip=abs((center.y-prev[2])-.20/FPS);max_slide=max(max_slide,slip)
    last[key]=(stance,phase,center.y)
    rows.append(dict(clip=clip,frame=frame,side=side,stance=stance,sole_min=min(p.z for p in points),sole_max=max(p.z for p in points),sole_error=err,stance_slide_residual=slip))
   # Below the crotch; the joined pelvis deliberately spans the centreline.
   left=[mesh.vertices[v.index].co.x for v in body.data.vertices if 0<v.co.x and v.co.z<.40]
   right=[mesh.vertices[v.index].co.x for v in body.data.vertices if v.co.x<0 and v.co.z<.40]
   min_gap=min(min_gap,min(left)-max(right));ev.to_mesh_clear()
 with (DOC/'foot-frames.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 result=dict(asset=NAME,triangles=tris,bones=len(rig.data.bones),height=1.3,texture=[512,512],materials=1,clips=['Idle','Walk','Sit'],fps=FPS,frames_per_clip=61,sole_vertices={k:len(v) for k,v in soles.items()},max_stance_sole_error_m=max_error,max_stance_slide_residual_per_frame_m=max_slide,minimum_lower_limb_x_gap_m=min_gap,walk_external_speed_mps=.20,walk_in_place=True)
 result['max_foot_rotation_from_flat_rest_degrees']=max_foot_angle;result['minimum_knee_forward_bend_m']=min_knee_forward
 result['passed']=tris<=3000 and len(rig.data.bones)<=25 and max_error<=.01 and max_slide<.001 and min_gap>0 and max_foot_angle<.5 and min_knee_forward>0
 (DOC/'blender-validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result));assert result['passed'],result
 rig.animation_data.action=bpy.data.actions['Idle'];s.frame_set(1)

if __name__=='__main__':
 if '--bake-export' in sys.argv:bake_export()
 elif '--validate' in sys.argv:
  bpy.ops.wm.open_mainfile(filepath=str(BLEND));bpy.context.window.scene=bpy.data.scenes['Passenger_01_Asset'];validate()
 else:build()
