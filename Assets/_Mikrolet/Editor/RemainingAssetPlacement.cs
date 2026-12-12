using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;

namespace Mikrolet.Editor
{
    public static class RemainingAssetPlacement
    {
        const string Art="Assets/_Mikrolet/Art/Environment/RemainingAssets";
        const string Docs="Documentation/RemainingAssets";
        const string RootName="MasterMap / Previously Unused Assets";
        [Serializable] class ColorEntry { public string name;public float[] color; }
        [Serializable] class Palette { public ColorEntry[] materials; }
        [Serializable] class Plant { public string module;public float[] position;public float radius; }
        [Serializable] class Layout { public Plant[] vegetation,new_vegetation; }
        [Serializable] class Module { public string id;public float[] bounds_min,bounds_max; }
        [Serializable] class Inventory { public Module[] modules; }
        [Serializable] public class Placement
        {
            public string id,asset,category,district;
            public float[] position,center,size,rect;
            public float yaw,roadClearance;
        }
        [Serializable] public class Report
        {
            public string result="passed"; public int parkedVehicles,structures,curbCorners;
            public bool spawnClear,baysClear,garagesClear;
            public string[] modulesUsed;
            public Placement[] placements;
            public int originalRenderers,combinedRenderers;
        }
        class BakeGroup
        {
            public string name;public Material material;public Vector3 origin;
            public readonly List<CombineInstance> pieces=new List<CombineInstance>();
        }
        static Mesh ReadableCopy(Mesh source)
        {
            if(source.isReadable)return source;
            var mesh=new Mesh{name=source.name+"_EditorCopy",indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};
            using(var data=MeshUtility.AcquireReadOnlyMeshData(source))
            {
                var d=data[0];
                using(var vertices=new Unity.Collections.NativeArray<Vector3>(d.vertexCount,Unity.Collections.Allocator.Temp))
                {d.GetVertices(vertices);mesh.vertices=vertices.ToArray();}
                using(var normals=new Unity.Collections.NativeArray<Vector3>(d.vertexCount,Unity.Collections.Allocator.Temp))
                {d.GetNormals(normals);mesh.normals=normals.ToArray();}
                using(var uv=new Unity.Collections.NativeArray<Vector2>(d.vertexCount,Unity.Collections.Allocator.Temp))
                {d.GetUVs(0,uv);mesh.uv=uv.ToArray();}
                mesh.subMeshCount=d.subMeshCount;
                for(int s=0;s<d.subMeshCount;s++)using(var indices=new Unity.Collections.NativeArray<int>(d.GetSubMesh(s).indexCount,Unity.Collections.Allocator.Temp))
                {d.GetIndices(indices,s,true);mesh.SetIndices(indices.ToArray(),MeshTopology.Triangles,s);}
            }
            return mesh;
        }
        static int BakeStaticRenderers(GameObject root)
        {
            var groups=new Dictionary<(string,Material),BakeGroup>();var parts=new Dictionary<(Mesh,int),Mesh>();
            var readable=new Dictionary<Mesh,Mesh>();
            var extract=typeof(MasterMapBuild).GetMethod("ExtractSubmesh",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static);
            var save=typeof(MasterMapBuild).GetMethod("SaveBinaryMesh",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static);
            var sources=new List<MeshRenderer>();
            foreach(var p in placed)
            {
                var wrapper=root.GetComponentsInChildren<Transform>(true).First(t=>t.name==p.id);
                foreach(var f in wrapper.GetComponentsInChildren<MeshFilter>())
                {
                    var r=f.GetComponent<MeshRenderer>();if(r==null||!r.enabled)continue;sources.Add(r);
                    for(int sub=0;sub<f.sharedMesh.subMeshCount;sub++)
                    {
                        var mat=r.sharedMaterials[sub];var key=(p.district,mat);
                        if(!groups.TryGetValue(key,out var group))
                        {
                            group=new BakeGroup{name=p.district+"_"+mat.name,material=mat,origin=new Vector3(p.center[0],0,p.center[2])};groups.Add(key,group);
                        }
                        var mk=(f.sharedMesh,sub);
                        if(!parts.TryGetValue(mk,out var mesh))
                        {
                            if(!readable.TryGetValue(f.sharedMesh,out var copy)){copy=ReadableCopy(f.sharedMesh);readable.Add(f.sharedMesh,copy);}
                            mesh=(Mesh)extract.Invoke(null,new object[]{copy,sub});parts.Add(mk,mesh);
                        }
                        group.pieces.Add(new CombineInstance{mesh=mesh,transform=Matrix4x4.Translate(-group.origin)*f.transform.localToWorldMatrix});
                    }
                }
            }
            string folder=Art+"/Generated";Directory.CreateDirectory(folder);
            foreach(var g in groups.Values)
            {
                var mesh=new Mesh{name=g.name,indexFormat=UnityEngine.Rendering.IndexFormat.UInt32};mesh.CombineMeshes(g.pieces.ToArray(),true,true);mesh.RecalculateBounds();
                string path=folder+"/"+System.Text.RegularExpressions.Regex.Replace(g.name,"[^a-zA-Z0-9_-]","_")+".asset";
                save.Invoke(null,new object[]{mesh,path});Object.DestroyImmediate(mesh);
                var o=new GameObject("Baked / "+g.name,typeof(MeshFilter),typeof(MeshRenderer));o.transform.SetParent(root.transform,false);o.transform.position=g.origin;
                o.GetComponent<MeshFilter>().sharedMesh=AssetDatabase.LoadAssetAtPath<Mesh>(path);o.GetComponent<MeshRenderer>().sharedMaterial=g.material;o.isStatic=true;
            }
            foreach(var mesh in parts.Values)Object.DestroyImmediate(mesh);
            foreach(var p in readable)if(p.Key!=p.Value)Object.DestroyImmediate(p.Value);
            foreach(var r in sources){r.enabled=false;PrefabUtility.RecordPrefabInstancePropertyModifications(r);}
            return groups.Count;
        }
        static MapData map;
        static PrototypeGame game;
        static readonly List<Placement> placed=new List<Placement>();
        static readonly List<(Vector2 p,float r)> plants=new List<(Vector2,float)>();
        static Bounds BoundsOf(GameObject o)
        {
            var rs=o.GetComponentsInChildren<Renderer>();if(rs.Length==0)throw new Exception("No renderers: "+o.name);
            var b=rs[0].bounds;foreach(var r in rs.Skip(1))b.Encapsulate(r.bounds);return b;
        }
        static float[] Rect(Bounds b,float pad=0)=>new[]{b.min.x-pad,b.max.x+pad,b.min.z-pad,b.max.z+pad};
        static Vector2 XZ(Vector3 p)=>new Vector2(p.x,p.z);
        static float PointRect(Vector2 p,float[] r)=>new Vector2(Mathf.Max(r[0]-p.x,0,p.x-r[1]),Mathf.Max(r[2]-p.y,0,p.y-r[3])).magnitude;
        static bool Overlap(float[] a,float[] b)=>a[0]<b[1]&&a[1]>b[0]&&a[2]<b[3]&&a[3]>b[2];
        static float PointSegment(Vector2 p,Vector2 a,Vector2 b)
        {var d=b-a;return Vector2.Distance(p,a+d*Mathf.Clamp01(Vector2.Dot(p-a,d)/Mathf.Max(.00001f,d.sqrMagnitude)));}
        static float SegmentRect(Vector2 a,Vector2 b,float[] r)
        {
            var d=b-a;float lo=0,hi=1;var ps=new[]{-d.x,d.x,-d.y,d.y};var qs=new[]{a.x-r[0],r[1]-a.x,a.y-r[2],r[3]-a.y};
            bool separated=false;
            for(int i=0;i<4;i++)
            {if(Mathf.Abs(ps[i])<.00001f){if(qs[i]<0){separated=true;break;}}else{float t=qs[i]/ps[i];if(ps[i]<0)lo=Mathf.Max(lo,t);else hi=Mathf.Min(hi,t);}}
            if(!separated&&lo<=hi)return 0;
            return Mathf.Min(PointRect(a,r),PointRect(b,r),PointSegment(new Vector2(r[0],r[2]),a,b),PointSegment(new Vector2(r[0],r[3]),a,b),PointSegment(new Vector2(r[1],r[2]),a,b),PointSegment(new Vector2(r[1],r[3]),a,b));
        }
        static float RoadClearance(float[] rect)
        {
            float result=float.MaxValue;
            foreach(var road in map.roads)
            {int n=road.points.Length/2;for(int i=0;i<(road.closed?n:n-1);i++)
                {int j=(i+1)%n;result=Mathf.Min(result,SegmentRect(new Vector2(road.points[i*2],road.points[i*2+1]),new Vector2(road.points[j*2],road.points[j*2+1]),rect)-road.width/2);}}
            return result;
        }
        static void LoadPlants()
        {
            plants.Clear();var l=JsonUtility.FromJson<Layout>(File.ReadAllText("Documentation/MasterMap-v3/layout.json"));
            var inv=JsonUtility.FromJson<Inventory>(File.ReadAllText("Documentation/Environment-Sprint1/module-inventory.json"));
            foreach(var p in l.vegetation.Concat(l.new_vegetation))
            {
                var m=inv.modules.First(v=>v.id==p.module);float r=p.radius;
                if(r<=0)r=new Vector2(Mathf.Max(Mathf.Abs(m.bounds_min[0]),Mathf.Abs(m.bounds_max[0])),Mathf.Max(Mathf.Abs(m.bounds_min[1]),Mathf.Abs(m.bounds_max[1]))).magnitude;
                plants.Add((new Vector2(-p.position[0],-p.position[1]),r));
            }
        }
        static bool Clear(Bounds b,bool furniture=false)
        {
            var rect=Rect(b,.3f);if(RoadClearance(rect)<1)return false;
            if(PointRect(XZ(game.vehicle.respawnPosition),rect)<8||PointRect(XZ(game.vehicle.transform.position),rect)<8)return false;
            foreach(var z in game.zones)
                if(PointRect(XZ(z.position),rect)<7||SegmentRect(XZ(z.position),XZ(z.waitingPoint),rect)<4)return false;
            if(game.career.garages.Any(g=>PointRect(XZ(g.position),rect)<10))return false;
            if(plants.Any(p=>PointRect(p.p,rect)<p.r+.2f))return false;
            if(!furniture)
            {
                // The runtime map may already contain this kiosk on repeat setup.
                foreach(var v in map.buildings.Take(108))
                    if(Overlap(rect,new[]{v.rect[0],v.rect[2],v.rect[1],v.rect[3]}))return false;
            }
            if(placed.Any(p=>Overlap(rect,p.rect)))return false;
            return !Physics.CheckBox(b.center,b.extents+new Vector3(.25f,.02f,.25f),Quaternion.identity,1<<8,QueryTriggerInteraction.Ignore);
        }
        static void CenterAt(GameObject o,Vector2 p)
        {
            o.transform.position=Vector3.zero;var b=BoundsOf(o);float y=.055f;
            if(Physics.Raycast(new Vector3(p.x,8,p.y),Vector3.down,out var hit,16,1<<9))y=hit.point.y+.01f;
            o.transform.position=new Vector3(p.x-b.center.x,y-b.min.y,p.y-b.center.z);
        }
        static void Record(GameObject o,string asset,string category,string district,bool collider)
        {
            var b=BoundsOf(o);var r=Rect(b);var p=o.transform.position;
            placed.Add(new Placement{id=o.name,asset=asset,category=category,district=district,position=new[]{p.x,p.y,p.z},
                center=new[]{b.center.x,b.center.y,b.center.z},size=new[]{b.size.x,b.size.y,b.size.z},rect=r,yaw=0,roadClearance=RoadClearance(r)});
            if(collider)
            {o.layer=8;var c=o.AddComponent<BoxCollider>();c.center=o.transform.InverseTransformPoint(b.center);c.size=b.size;}
            // All parked-asset meshes are immobile. Baking below combines them
            // independently of the project's global static-batching setting.
            foreach(var t in o.GetComponentsInChildren<Transform>(true))
            {t.gameObject.isStatic=true;PrefabUtility.RecordPrefabInstancePropertyModifications(t.gameObject);}
            Physics.SyncTransforms();
        }
        static GameObject Wrapper(Transform parent,string name,GameObject model)
        {
            var w=new GameObject(name);w.transform.SetParent(parent,false);
            var p=(GameObject)PrefabUtility.InstantiatePrefab(model);p.transform.SetParent(w.transform,false);return w;
        }
        static GameObject Park(Transform root,string asset,string district,Vector2 preferred)
        {
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/_Mikrolet/Art/Vehicles/Traffic/Prefabs/"+asset+".prefab");
            var w=Wrapper(root,"Parked / "+asset,prefab);
            var offsets=new[]{Vector2.zero,new Vector2(1,0),new Vector2(-1,0),new Vector2(0,1),new Vector2(0,-1),new Vector2(2,0),new Vector2(-2,0)};
            foreach(var offset in offsets)
            {CenterAt(w,preferred+offset);if(!Clear(BoundsOf(w)))continue;Record(w,asset,"vehicle",district,true);return w;}
            Object.DestroyImmediate(w);throw new Exception("No safe parking for "+asset);
        }
        static GameObject Calibrated(GameObject model,Transform parent,string name)
        {
            var w=Wrapper(parent,name,model);var m=w.transform.GetChild(0);var ts=m.GetComponentsInChildren<Transform>(true);
            Func<string,Transform> find=n=>ts.First(t=>t.name.StartsWith("CAL_"+n,StringComparison.Ordinal));
            var s=find("ORIGIN").position;var e=find("EAST").position;var n=find("NORTH").position;
            Func<Vector3,Vector3,Quaternion> frame=(a,b)=>Quaternion.LookRotation(b.normalized,Vector3.Cross(b,a).normalized);
            m.rotation=frame(Vector3.left,Vector3.back)*Quaternion.Inverse(frame(e-s,n-s))*m.rotation;
            m.localScale*=10/(e-s).magnitude;m.position-=find("ORIGIN").position;
            // Keep harmless calibration empties; the imported model remains a prefab instance.
            return w;
        }
        static void ImportAssemblies()
        {
            Directory.CreateDirectory(Art+"/Materials");
            if(AssetDatabase.LoadAssetAtPath<GameObject>(Art+"/ASM_WorkshopSupplyKiosk.fbx")==null)AssetDatabase.Refresh();
            var palette=JsonUtility.FromJson<Palette>(File.ReadAllText(Art+"/Materials.json"));
            var mats=new Dictionary<string,Material>();
            foreach(var e in palette.materials)
            {
                var path=Art+"/Materials/"+e.name+".mat";var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
                if(mat==null){mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));AssetDatabase.CreateAsset(mat,path);}
                var color=new Color(e.color[0],e.color[1],e.color[2],1);
                if(mat.GetColor("_BaseColor")!=color||Mathf.Abs(mat.GetFloat("_Smoothness")-.1f)>.001f)
                {mat.SetColor("_BaseColor",color);mat.SetFloat("_Smoothness",.1f);EditorUtility.SetDirty(mat);}mats.Add(e.name,mat);
            }
            foreach(var name in new[]{"ASM_WorkshopSupplyKiosk","ASM_FuelCurbCorner"})
            {
                var im=(ModelImporter)AssetImporter.GetAtPath(Art+"/"+name+".fbx");
                bool changed=im.importAnimation||im.importLights||im.importCameras||!im.isReadable||im.materialImportMode!=ModelImporterMaterialImportMode.ImportStandard;
                im.importAnimation=false;im.importLights=false;im.importCameras=false;im.isReadable=true;
                im.materialImportMode=ModelImporterMaterialImportMode.ImportStandard;
                var remaps=im.GetExternalObjectMap();
                foreach(var p in mats)
                {var id=new AssetImporter.SourceAssetIdentifier(typeof(Material),p.Key);if(!remaps.TryGetValue(id,out var current)||current!=p.Value){im.AddRemap(id,p.Value);changed=true;}}
                if(changed)im.SaveAndReimport();
            }
        }
        [MenuItem("MIKROLET/Main Map/Place Remaining Assets")]
        public static void Apply()
        {
            if(!File.Exists(Art+"/ASM_WorkshopSupplyKiosk.fbx"))return;
            if(EditorApplication.isPlaying||EditorSceneManager.GetActiveScene().path!=MasterMapBuild.ScenePath)throw new Exception("Open MasterMap in Edit mode.");
            game=Object.FindAnyObjectByType<PrototypeGame>();map=MapData.Load();placed.Clear();LoadPlants();ImportAssemblies();
            var old=GameObject.Find(RootName);if(old!=null)Object.DestroyImmediate(old);Physics.SyncTransforms();
            var root=new GameObject(RootName);
            Park(root.transform,"TRF_Bus_Mint","terminal",new Vector2(74,10));Park(root.transform,"TRF_Bus_Cream","terminal",new Vector2(81,10));Park(root.transform,"TRF_Bus_Rose","terminal",new Vector2(88,10));
            Park(root.transform,"TRF_BoxTruck_Mint","market",new Vector2(73,139));Park(root.transform,"TRF_BoxTruck_Sand","market",new Vector2(80,139));Park(root.transform,"TRF_BoxTruck_Coral","market",new Vector2(87,139));
            Park(root.transform,"TRF_SUV_Mint","civic",new Vector2(-146,-104));Park(root.transform,"TRF_SUV_Sand","civic",new Vector2(-146,-111));Park(root.transform,"TRF_SUV_Rose","civic",new Vector2(-118,-109));
            Park(root.transform,"TRF_Hatchback_Mint","shopping",new Vector2(-123,-14));Park(root.transform,"TRF_Hatchback_Sand","shopping",new Vector2(-123,-5));Park(root.transform,"TRF_Hatchback_Coral","shopping",new Vector2(-123,10));
            var kiosk=Calibrated(AssetDatabase.LoadAssetAtPath<GameObject>(Art+"/ASM_WorkshopSupplyKiosk.fbx"),root.transform,"Workshop supply kiosk");
            bool found=false;
            var kioskCandidates=new List<Vector2>{new Vector2(-20,145),new Vector2(-21,145),new Vector2(-23,145),new Vector2(-20,143),new Vector2(12,119),new Vector2(-60,118)};
            var search=new List<Vector2>();for(int x=-60;x<=12;x+=2)for(int z=118;z<=146;z+=2)search.Add(new Vector2(x,z));
            kioskCandidates.AddRange(search.OrderBy(p=>Vector2.Distance(p,new Vector2(-20,140))));
            foreach(var p in kioskCandidates)
            {CenterAt(kiosk,p);if(!Clear(BoundsOf(kiosk)))continue;Record(kiosk,"ASM_WorkshopSupplyKiosk","structure","workshop",true);found=true;break;}
            if(!found)throw new Exception("No safe kiosk parcel; inspect source keepouts.");
            var curb=Calibrated(AssetDatabase.LoadAssetAtPath<GameObject>(Art+"/ASM_FuelCurbCorner.fbx"),root.transform,"Fuel forecourt corner");
            found=false;
            foreach(var p in new[]{new Vector2(71.3f,-23.8f),new Vector2(88.7f,-23.8f),new Vector2(70.6f,-22.8f),new Vector2(89.4f,-22.8f)})
            {CenterAt(curb,p);if(!Clear(BoundsOf(curb),true))continue;Record(curb,"ASM_FuelCurbCorner","curb","terminal-fuel",true);found=true;break;}
            if(!found)throw new Exception("No safe fuel curb corner.");
            var report=new Report{parkedVehicles=12,structures=1,curbCorners=1,placements=placed.ToArray(),
                modulesUsed=new[]{"BLD_WallDoorway_2m","BLD_WallShopOpening_2m","BLD_DoorTimber_1m","BLD_RoofFlat_2x2m","BLD_Parapet_2m","BLD_Awning_2m","BLD_Railing_2m","BLD_ShutterClosed_4m","BLD_Step_2m","BLD_SignBlank_2m","FUEL_CurbCorner_90deg"}};
            report.originalRenderers=root.GetComponentsInChildren<MeshRenderer>().Length;
            report.combinedRenderers=BakeStaticRenderers(root);
            report.spawnClear=!Physics.CheckBox(game.vehicle.respawnPosition+Vector3.up*1.1f,new Vector3(.9f,.78f,1.65f),Quaternion.identity,1<<8);
            report.baysClear=game.zones.All(z=>!Physics.CheckBox(z.position+Vector3.up*1.1f,new Vector3(.9f,.78f,1.65f),Quaternion.identity,1<<8));
            // Workshop's existing display van intentionally occupies its preview pad.
            // Assert no newly added collider enters a garage interaction area.
            report.garagesClear=game.career.garages.All(g=>!Physics.OverlapBox(g.position+Vector3.up*1.1f,new Vector3(.9f,.78f,1.65f),Quaternion.identity,1<<8)
                .Any(c=>c.transform.IsChildOf(root.transform)));
            if(!report.spawnClear||!report.baysClear||!report.garagesClear)throw new Exception("Gameplay access obstructed: spawn="+report.spawnClear+", bays="+report.baysClear+", garages="+report.garagesClear);
            Directory.CreateDirectory(Docs);File.WriteAllText(Docs+"/placements.json",JsonUtility.ToJson(report,true));
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());AssetDatabase.SaveAssets();
            Debug.Log("MIKROLET_REMAINING_ASSETS_PLACED 12 vehicles / 11 formerly unused module types");
        }
    }
}
