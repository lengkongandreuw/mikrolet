"""Export authoring metadata and simple collision boxes, not new artwork.
Run in Blender 4.2 background. Reads the validated MasterMap-v2 source.
"""
import bpy
import json
import math
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Assets/_Mikrolet/Art/Environment/MasterMap'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'SourceAssets/World/Prepared/MasterMap-v2/MIKROLET_MasterMap_400m.blend'))
layout=json.loads((ROOT/'Documentation/MasterMap-v2/layout.json').read_text())
colors=[]
for material in bpy.data.materials:
    rgb=list(material.diffuse_color[:3])
    image=False
    if material.use_nodes:
        node=material.node_tree.nodes.get('Principled BSDF')
        if node:rgb=list(node.inputs['Base Color'].default_value[:3])
        image=any(n.type=='TEX_IMAGE' and n.image for n in material.node_tree.nodes)
    def srgb(c):return c*12.92 if c<=.0031308 else 1.055*c**(1/2.4)-.055
    colors.append(dict(name=material.name,color=[srgb(c) for c in rgb]+[1],vehicleTexture=image))

boxes=[]
def box(name,center,size,rotation=0):
    boxes.append(dict(name=name,center=list(center),size=list(size),rotation=rotation))


def local_box(obj,name,center,size):
    box(name,obj.matrix_world@Vector(center),size,obj.matrix_world.to_euler().z)


def mesh_bounds_box(obj,name):
    points=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    lo=[min(v[i] for v in points) for i in range(3)]
    hi=[max(v[i] for v in points) for i in range(3)]
    box(name,[(lo[i]+hi[i])/2 for i in range(3)],[hi[i]-lo[i] for i in range(3)])


floor_boxes=[]
for building in layout['buildings']:
    obj=bpy.data.objects[building['parent_name']]
    w,d=building['width'],building['depth'];h=building['floors']*3.18
    style=building.get('style','')
    garage=building['kind']=='Garage'
    market=style in ('MarketDry','MarketWet')
    if garage:
        floor_boxes.append(dict(name=building['id'],center=list(obj.matrix_world@Vector((w/2,d/2,.09))),
                                size=[w,d,.18],rotation=obj.matrix_world.to_euler().z))
    elif not market:
        if style in ('CornerShop','MarketCorner'):
            local_box(obj,building['id']+' body A',((w+2)/2,d/2,h/2),(w-2,d,h))
            local_box(obj,building['id']+' body B',(1,(d+2)/2,h/2),(2,d-2,h))
            # Diagonal storefront; preserve the actual chamfered corner setback.
            c=obj.matrix_world@Vector((1,1,h/2))
            box(building['id']+' diagonal front',c,(2.828,.18,h),obj.matrix_world.to_euler().z-math.pi/4)
        else:local_box(obj,building['id'],(w/2,d/2,h/2),(w,d,h))
    for child in obj.children:
        module=child.get('source_module','')
        if garage:
            if module=='BLD_GarageOpening_4m':
                for x in (.18,3.82):local_box(child,'Garage jamb',(x,0,1.5),(.36,.24,3))
                local_box(child,'Garage lintel',(2,0,2.83),(3.28,.24,.34))
            elif module.startswith('BLD_Wall') or module=='BLD_Column_3m':mesh_bounds_box(child,'Garage wall')
        if market:
            if module=='DK_MKT_TrussFrame_4m':
                for x in (0,4):local_box(child,'Market timber post',(x,0,1.5),(.32,.32,3))
            elif module in ('DK_MKT_TiledCounter_2m','DK_MKT_ProduceTable_2m','DK_MKT_Rack_2m','DK_MKT_Bench_2m'):
                mesh_bounds_box(child,'Market furniture')
        if module=='DK_SCH_Corridor_2m':local_box(child,'School corridor post',(0,-1.3,1.5),(.22,.22,3))
        elif module=='DK_ELT_Corridor_2m':
            local_box(child,'Academic corridor post',(0,-1.1,1.6),(.18,.18,2.85))
            local_box(child,'Academic railing',(1,-1.14,.65),(2,.10,1.05))
        elif module=='DK_ELT_StairFlight_3m':mesh_bounds_box(child,'External stairs')
        elif module=='DK_MOD_EntryPortal_4m':
            for x in (0,4):local_box(child,'Entry portal post',(x,-1.8,1.5),(.22,.22,3))
        elif module=='DK_MOD_Pergola_4x2m':
            for x in (0,4):
                for y in (0,-2):local_box(child,'Cafe pergola post',(x,y,1.45),(.13,.13,2.9))

for obj in bpy.context.scene.objects:
    module=obj.get('source_module','')
    if module.startswith(('VEG_Tree','VEG_Palm')) and obj.parent is not None:
        local_box(obj,'Tree trunk',(0,0,1.4),(.55,.55,2.8))
    elif module in ('DK_SCH_GateArch_6m','DK_ELT_GatePortal_6m') and obj.parent is not None:
        for x in (0,6):local_box(obj,'School gate pier',(x,0,1.8),(.58,.50,3.6))
        local_box(obj,'School gate overhead lintel',(3,0,3.8),(6,.5,.35))
    elif module=='DK_SCH_Fence_2m' and obj.parent is not None:mesh_bounds_box(obj,'School fence')

preview=bpy.data.objects['VEH01_Workshop_Preview_Static']
points=[c.matrix_world@Vector(v) for c in preview.children if c.type=='MESH' for v in c.bound_box]
lo=[min(v[i] for v in points) for i in range(3)];hi=[max(v[i] for v in points) for i in range(3)]
box('Static workshop display vehicle',[(lo[i]+hi[i])/2 for i in range(3)],[hi[i]-lo[i] for i in range(3)])

land=bpy.data.objects['Land — 400m survey boundary']
face=max(land.data.polygons,key=lambda p:p.area*p.normal.z)
boundary=[list(land.matrix_world@land.data.vertices[i].co) for i in face.vertices]

aliases={1:'terminal',2:'terminal-b',3:'market',4:'school',5:'residential-north',6:'kampung',
         7:'civic',8:'shopping',9:'hotel',10:'waterfront',11:'workshop',12:'home',13:'community'}
stops=[]
for s in layout['stops']:
    normal=(Vector(s['center'])-Vector(s['road_point'])).normalized()
    waiting=Vector(s['center'])+normal*2.4
    n=int(s['id'][-2:])
    stops.append(dict(id=aliases[n],bayId=s['id'],title=s['name'].upper(),
        position=[s['center'][0],s['center'][1],.08],waiting=[waiting.x,waiting.y,.9],
        tangent=[math.cos(s['angle']),math.sin(s['angle']),0],normal=[normal.x,normal.y,0]))

manifest=dict(mapId='MasterMap-v2',materials=colors,colliders=boxes,surfaceBoxes=floor_boxes,
              boundary=[dict(point=p) for p in boundary],stops=stops,anchors=layout['anchors'],districts=10,buildings=52,
              surfaceMeshNames=['Land — 400m survey boundary','ROAD_Unified_Asphalt','WALK_Unified_Sidewalks','Garage apron ramp'])
(OUT/'UnityWorld.json').write_text(json.dumps(manifest,indent=2))
print('UNITY_WORLD_METADATA_READY',len(boxes),len(colors),len(stops),flush=True)
