"""Geometry/UV/pivot validation for the saved hatchback, then FBX round-trip."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'SourceAssets/Vehicles/Prepared/Traffic'
DOC=ROOT/'Documentation/Phase4-Assets/Traffic'
ART=ROOT/'Assets/_Mikrolet/Art/Vehicles/Traffic'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'TRF_Hatchback.blend'))
rows=[];materials=set()
for style in ('Mint','Sand','Coral'):
    root=bpy.data.objects['TRF_Hatchback_'+style];meshes=[o for o in root.children if o.type=='MESH']
    assert len(meshes)==5,(style,len(meshes))
    body=[o for o in meshes if 'Body' in o.name];assert len(body)==1
    wheels=[o for o in meshes if 'Wheel' in o.name];assert len(wheels)==4
    triangles=0
    for o in meshes:
        assert len(o.data.materials)==1,o.name;materials.add(o.data.materials[0])
        assert len(o.data.uv_layers)==1,o.name
        assert all(abs(s-1)<1e-6 for s in o.scale),o.name
        assert all(math.isfinite(c) for v in o.data.vertices for c in v.co),o.name
        assert all(p.area>1e-10 for p in o.data.polygons),(o.name,'degenerate face')
        o.data.calc_loop_triangles();triangles+=len(o.data.loop_triangles)
    assert triangles<=2500,(style,triangles)
    for o in wheels:
        yy=[v.co.y for v in o.data.vertices];zz=[v.co.z for v in o.data.vertices]
        assert abs(max(yy)+min(yy))<1e-5 and abs(max(zz)+min(zz))<1e-5,(o.name,'off-center axle')
        assert abs(max(yy)-.27)<1e-5 and abs(max(zz)-.27)<1e-5,(o.name,'non-circular wheel')
        assert abs(o.location.z-.27)<1e-5,o.name
        assert o.location.x>0 if '_FL' in o.name or '_RL' in o.name else o.location.x<0
    # The production scene is not the active review scene; avoid stale depsgraph matrices.
    pts=[root.matrix_basis@o.matrix_basis@v.co for o in meshes for v in o.data.vertices]
    lo=[min(p[i] for p in pts) for i in range(3)];hi=[max(p[i] for p in pts) for i in range(3)]
    assert abs((hi[1]-lo[1])-3.4)<.001,(style,'length')
    assert abs(lo[2])<1e-5,(style,'ground contact')
    driver=next(o for o in root.children if o.name.startswith('TRF_Driver_RHD'));assert driver.location.x<0
    # Only the six large external window decals; mirror boxes are closed components.
    uv=body[0].data.uv_layers.active.data
    window_faces=[]
    for f in body[0].data.polygons:
        if (uv[f.loop_start].uv-Vector((.4375,.0625))).length<.001 and f.area>.05:
            c=f.center;n=f.normal;facing=c.x*n.x if abs(c.x)>.5 else c.y*n.y
            assert facing>0,(style,'inward glass normal');window_faces.append(f.index)
    assert len(window_faces)==6,(style,len(window_faces))
    rows.append(dict(style=style,triangles=triangles,meshes=5,wheels=4,ground_height=lo[2],
                     dimensions=[hi[i]-lo[i] for i in range(3)],outward_window_faces=len(window_faces)))
assert len(materials)==1
image=bpy.data.images['Traffic_Palette_512'];assert tuple(image.size)==(512,512)
roundtrips=[]
for style in ('Mint','Sand','Coral'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(ART/('TRF_Hatchback_'+style+'.fbx')),use_anim=False)
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(meshes)==5
    count=0
    for o in meshes:o.data.calc_loop_triangles();count+=len(o.data.loop_triangles)
    assert count==rows[0]['triangles'],(style,'FBX triangulation')
    roundtrips.append(dict(style=style,mesh_count=len(meshes),triangles=count))
report=dict(result='passed',variants=rows,shared_material_count=len(materials),palette=[512,512],fbx_roundtrip=roundtrips,
    checks=['five meshes','one shared material','2500 triangle budget','unit scale','UV','finite vertices','positive face area',
            'circular wheels','axles centered','ground contact','3.4 m length','RHD authoring anchors','outward window normals'])
(DOC/'hatchback-blender-validation.json').write_text(json.dumps(report,indent=2))
print('TRF_HATCHBACK_BLENDER_VALIDATION_PASSED',rows[0]['triangles'],flush=True)
