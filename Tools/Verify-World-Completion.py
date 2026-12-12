"""Independent checks against saved Blender geometry and baseline masterplan."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
doc=ROOT/'Documentation/MasterMap-v3'
data=json.loads((doc/'layout.json').read_text())
base=json.loads((ROOT/'Documentation/MasterMap-v2/layout.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'SourceAssets/World/Prepared/MasterMap-v3/MIKROLET_MasterMap_400m_v3.blend'))
checks={}
for key in ('roads','stops','anchors'):checks[key+'_unchanged']=data[key]==base[key]
def rect(o):
    objects=[o] if o.type=='MESH' else [c for c in o.children_recursive if c.type=='MESH']
    points=[c.matrix_world@Vector(v) for c in objects for v in c.bound_box]
    return [min(v.x for v in points),max(v.x for v in points),min(v.y for v in points),max(v.y for v in points)]
def overlap(a,b,pad=0):return a[0]<b[1]+pad and a[1]>b[0]-pad and a[2]<b[3]+pad and a[3]>b[2]-pad
def dist(p,a,b):
    p,a,b=Vector(p),Vector(a),Vector(b);d=b-a
    return (p-(a+d*max(0,min(1,(p-a).dot(d)/d.length_squared)))).length
buildings=data['new_buildings'];actual=[rect(bpy.data.objects[b['id']]) for b in buildings]
checks['building_bounds_match']=all(max(abs(x-y) for x,y in zip(r,b['world_bounds_xy']))<.01 for r,b in zip(actual,buildings))
conflicts=[]
for i,a in enumerate(actual):
    for b in actual[i+1:]+[v['world_bounds_xy'] for v in base['buildings']]:
        if overlap(a,b):conflicts.append([a,b])
checks['no_building_overlap']=not conflicts
checks['all_districts_improved']=set(b['district'] for b in buildings if isinstance(b['district'],int))==set(range(1,11))
plants=[o for o in bpy.data.collections['14_World_Completion_v3'].objects if o.get('source_module','').startswith('VEG_')]
checks['plant_count_matches']=len(plants)==len(data['new_vegetation'])
checks['all_12_plant_variants']=len({o['source_module'] for o in plants})==12
segments=[(a,b,r['width']/2) for r in base['roads'] for a,b in zip(r['points'],r['points'][1:]+([r['points'][0]] if r['closed'] else []))]
for s in base['stops']:
    t=Vector((math.cos(s['angle']),math.sin(s['angle'])));c=Vector(s['center'])
    segments.append((c-t*10,c+t*10,s['width']/2+3))
badplants=[]
for o in plants:
    points=[o.matrix_world@v.co for v in o.data.vertices]
    radius=max(math.hypot(v.x-o.location.x,v.y-o.location.y) for v in points)
    # Use actual vertices: rotating an object's local AABB adds empty corners
    # outside its canopy and can incorrectly flag otherwise clear palms.
    r=[min(v.x for v in points),max(v.x for v in points),min(v.y for v in points),max(v.y for v in points)]
    if any(overlap(r,b) for b in actual+[b['world_bounds_xy'] for b in base['buildings']]):badplants.append(dict(name=o.name,reason='building',position=list(o.location)))
    if min(dist(o.location[:2],a,b)-w for a,b,w in segments)<radius+1.3:badplants.append(dict(name=o.name,reason='road',position=list(o.location)))
checks['plants_clear_buildings_roads_bays']=not badplants
checks['all_fuel_grades']={b['grade'] for b in buildings if 'grade' in b}=={'Large','Small','Retail'}
fuel_sizes={b['grade']:(b['width'],b['depth']) for b in buildings if 'grade' in b}
checks['fuel_assemblies_not_collapsed']=fuel_sizes['Large'][0]>=19 and fuel_sizes['Large'][1]>=15 and fuel_sizes['Small'][0]>=10
col=bpy.data.collections['14_World_Completion_v3']
meshes={o.data for o in col.objects if o.type=='MESH'}
checks['meshes_have_materials']=all(m.materials and all(s for s in m.materials) for m in meshes)
checks['meshes_have_uv']=all(len(m.uv_layers)>0 for m in meshes)
checks['finite_geometry']=all(math.isfinite(c) for m in meshes for v in m.vertices for c in v.co)
report=dict(result='passed' if all(checks.values()) else 'failed',checks=checks,
            new_buildings=len(buildings),new_plants=len(plants),unique_meshes=len(meshes),
            building_conflicts=conflicts,plant_conflicts=badplants,missing_uv=[m.name for m in meshes if not m.uv_layers])
(doc/'independent-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
assert all(checks.values()),report
