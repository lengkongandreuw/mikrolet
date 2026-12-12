"""Lower review angle to expose dispenser hoses and the shop behind the canopy."""
import bpy
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'SourceAssets/World/Prepared/Fuel-Stations/MIKROLET_Fuel_Stations.blend'))
for c in bpy.data.collections:
    if c.name.startswith('ASM_Fuel_'):c.hide_render=c.name!='ASM_Fuel_Large'
scene=bpy.context.scene;camera=scene.camera
target=Vector((12,3,1.8));camera.location=target+Vector((17,-36,14))
camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=27
scene.render.filepath=str(ROOT/'Documentation/Fuel-Stations/large-front-detail.png')
bpy.ops.render.render(write_still=True)
