"""Assemble existing unused modules; does not regenerate or change their meshes."""
import bpy,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'Assets/_Mikrolet/Art/Environment/RemainingAssets'
SRC=ROOT/'SourceAssets/World/Prepared/RemainingAssets'
for p in (OUT,SRC):p.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
lib=bpy.data.collections.new('SOURCE_LIBRARY');scene.collection.children.link(lib)
mods={}
for folder,file,prefix in [('Environment-Sprint1','MIKROLET_Environment_Sprint1.blend','BLD_'),('Fuel-Stations','MIKROLET_Fuel_Stations.blend','FUEL_CurbCorner')]:
 with bpy.data.libraries.load(str(ROOT/'SourceAssets/World/Prepared'/folder/file),link=False) as (s,d):
  d.objects=[n for n in s.objects if n.startswith(prefix) and '.' not in n]
 for o in d.objects:lib.objects.link(o);mods[o.name]=o
def collection(name):
 c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
def put(c,p,name,pos,rot=0):
 o=bpy.data.objects.new(name,mods[name].data);c.objects.link(o);o.parent=p;o.location=pos;o.rotation_euler.z=rot;o['source_module']=name;return o
def assembly(name):
 c=collection(name);p=bpy.data.objects.new(name,None);c.objects.link(p)
 # Import calibration: three non-collinear reference points.
 for n,pos in [('ORIGIN',(0,0,0)),('EAST',(10,0,0)),('NORTH',(0,10,0))]:
  o=bpy.data.objects.new('CAL_'+n,None);c.objects.link(o);o.parent=p;o.location=pos
 return c,p
c,p=assembly('ASM_WorkshopSupplyKiosk')
for x in (0,2):
 for y in (0,2):
  put(c,p,'BLD_Floor_2x2m',(x,y,0));put(c,p,'BLD_RoofFlat_2x2m',(x,y,3.18))
put(c,p,'BLD_WallDoorway_2m',(0,0,.18));put(c,p,'BLD_DoorTimber_1m',(0,0,.18))
put(c,p,'BLD_WallShopOpening_2m',(2,0,.18));put(c,p,'BLD_Awning_2m',(2,0,.18))
put(c,p,'BLD_GarageOpening_4m',(4,4,.18),math.pi);put(c,p,'BLD_ShutterClosed_4m',(4,4,.18),math.pi)
for y in (0,2):
 put(c,p,'BLD_WallWindow_2m',(4,y,.18),math.pi/2);put(c,p,'BLD_WallSolid_2m',(0,4-y,.18),-math.pi/2)
for x,y in ((0,0),(4,0),(4,4),(0,4)):put(c,p,'BLD_Column_3m',(x,y,.18))
for x in (0,2):
 put(c,p,'BLD_Parapet_2m',(4-x,4,3.38),math.pi);put(c,p,'BLD_Railing_2m',(x,0,3.38))
for y in (0,2):
 put(c,p,'BLD_Parapet_2m',(4,y,3.38),math.pi/2);put(c,p,'BLD_Parapet_2m',(0,4-y,3.38),-math.pi/2)
put(c,p,'BLD_Step_2m',(0,0,0));put(c,p,'BLD_SignBlank_2m',(2,0,.18))
curb,cp=assembly('ASM_FuelCurbCorner');put(curb,cp,'FUEL_CurbCorner_90deg',(0,0,0))
lib.hide_render=True;lib.hide_viewport=True
materials={m.name:m for co in (c,curb) for o in co.objects if o.type=='MESH' for m in o.data.materials if m}
def srgb(v):return v*12.92 if v<=.0031308 else 1.055*v**(1/2.4)-.055
(OUT/'Materials.json').write_text(json.dumps(dict(materials=[dict(name=n,color=[srgb(v) for v in m.diffuse_color[:3]]+[1]) for n,m in materials.items()]),indent=2))
for co in (c,curb):
 bpy.ops.object.select_all(action='DESELECT')
 for o in co.objects:o.select_set(True)
 bpy.context.view_layer.objects.active=next(o for o in co.objects if o.parent is None)
 bpy.ops.export_scene.fbx(filepath=str(OUT/(co.name+'.fbx')),use_selection=True,object_types={'MESH','EMPTY'},axis_forward='-Z',axis_up='Y',
  use_mesh_modifiers=False,use_triangles=True,bake_anim=False,add_leaf_bones=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',path_mode='STRIP')
bpy.ops.object.select_all(action='DESELECT');bpy.ops.wm.save_as_mainfile(filepath=str(SRC/'MIKROLET_Remaining_Modules.blend'))
print('EXISTING_MODULE_ASSEMBLIES_READY',flush=True)
