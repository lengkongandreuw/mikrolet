"""Start the installed Blender MCP addon in an isolated GUI Blender session."""
import bpy
bpy.ops.preferences.addon_enable(module='addon')
bpy.context.scene.blendermcp_port=9876
bpy.ops.blendermcp.start_server()
print('TRAFFIC_REVIEW_MCP_READY',flush=True)
