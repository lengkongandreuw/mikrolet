"""Validate the new traffic models, shared palette and nine FBX round trips."""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];ART=ROOT/'Assets/_Mikrolet/Art/Vehicles/Traffic';DOC=ROOT/'Documentation/Phase4-Assets/Traffic'
report_src=json.loads((DOC/'fleet-models.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'SourceAssets/Vehicles/Prepared/Traffic/TRF_Traffic_Fleet.blend'))
rows=[];materials=set()
for model in report_src['models']:
 for style in model['colors']:
  root=bpy.data.objects[model['id']+'_'+style];meshes=[o for o in root.children if o.type=='MESH']
  assert len(meshes)==5,(root.name,'five meshes');assert len([o for o in meshes if '_Body_' in o.name])==1
  wheels=[o for o in meshes if '_Wheel_' in o.name];assert len(wheels)==4
  count=0;windows=0
  for o in meshes:
   m=o.data;m.calc_loop_triangles();count+=len(m.loop_triangles);assert len(m.materials)==1;materials.add(m.materials[0])
   assert len(m.uv_layers)==1;assert all(math.isfinite(c) for v in m.vertices for c in v.co)
   assert all(f.area>1e-10 for f in m.polygons),(o.name,'degenerate face');assert all(abs(s-1)<1e-6 for s in o.scale)
   for f in m.polygons:
    uv=m.uv_layers.active.data[f.loop_start].uv
    assert all(0<=c<=1 for c in uv)
    if (uv-Vector((.4375,.0625))).length<.001 and f.area>.05:
     c=f.center;n=f.normal;assert (c.x*n.x if abs(c.x)>.5 else c.y*n.y)>0,(o.name,'window normal');windows+=1
  assert count==model['triangles'] and count<=3000,(root.name,count)
  for o in wheels:
   yy=[v.co.y for v in o.data.vertices];zz=[v.co.z for v in o.data.vertices];r=model['radius']
   assert abs(max(yy)+min(yy))<1e-5 and abs(max(zz)+min(zz))<1e-5,'axle center'
   assert abs(max(yy)-r)<1e-5 and abs(max(zz)-r)<1e-5,'circular wheels'
   assert abs(o.location.z-r)<1e-5
   left='_FL' in o.name or '_RL' in o.name;front='_FL' in o.name or '_FR' in o.name
   assert (o.location.x>0 if left else o.location.x<0) and (o.location.y<0 if front else o.location.y>0)
  pts=[root.matrix_basis@o.matrix_basis@v.co for o in meshes for v in o.data.vertices]
  lo=[min(p[i] for p in pts) for i in range(3)];hi=[max(p[i] for p in pts) for i in range(3)]
  expected={'TRF_SUV':3.8,'TRF_BoxTruck':4.8,'TRF_Bus':5.8}[model['id']]
  assert abs(hi[1]-lo[1]-expected)<.001 and abs(lo[2])<1e-5
  assert abs((hi[1]+lo[1])/2)<1e-4,'centered length origin'
  driver=next(o for o in root.children if '_Driver_RHD' in o.name);assert driver.location.x<0
  rows.append(dict(model=model['id'],style=style,triangles=count,mesh_count=5,windows_outward=windows,dimensions=[hi[i]-lo[i] for i in range(3)],ground=lo[2]))
assert len(materials)==1
sha=hashlib.sha256((ART/'Traffic_Palette_512.png').read_bytes()).hexdigest()
assert sha==report_src['palette_sha256']=='72f2c11eacaa15d9ae840db893ec76589760f8de58fab461d2ba855dcb1a755b'
roundtrips=[]
for row in rows:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 path=ART/(row['model']+'_'+row['style']+'.fbx');bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False)
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(meshes)==5
 count=0
 for o in meshes:o.data.calc_loop_triangles();count+=len(o.data.loop_triangles)
 assert count==row['triangles'],path.name
 roundtrips.append(dict(file=path.name,triangles=count))
out=dict(result='passed',variant_count=len(rows),shared_material_count=1,palette=[512,512],palette_sha256=sha,models=rows,roundtrips=roundtrips,
 checks=['five meshes','triangle budget','positive face area','finite vertices','UV','unit scale','round wheels','centered wheel axles','ground contact','target length','centered origin','RHD markers','outward glass normals','palette unchanged','nine FBX imports'])
(DOC/'fleet-blender-validation.json').write_text(json.dumps(out,indent=2));print('TRAFFIC_FLEET_BLENDER_VALIDATION_PASSED',len(rows),flush=True)
