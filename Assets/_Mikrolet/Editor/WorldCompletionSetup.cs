using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Mikrolet.Editor
{
    /// <summary>Adds Blender-authored environment without resetting gameplay or HUD.</summary>
    public static class WorldCompletionSetup
    {
        const string Folder = "Assets/_Mikrolet/Art/Environment/WorldCompletion";
        const string RootName = "MasterMap v3 / Environment Completion";
        [Serializable] class MaterialData { public string name; public float[] color; }
        [Serializable] class BoxData { public string name; public float[] center, size; public float rotation; }
        [Serializable] class Anchor { public string id; public float[] position; }
        [Serializable] class Counts { public int new_buildings,total_buildings,new_vegetation,total_vegetation,props,new_triangles; }
        [Serializable] class Manifest { public string mapId; public MaterialData[] materials; public BoxData[] colliders; public Anchor[] anchors; public Counts checks; }
        class Group
        {
            public Vector3 origin; public Material material;
            public List<CombineInstance> pieces = new List<CombineInstance>();
            public string path;
        }
        static Vector3 P(float[] p) => new Vector3(-p[0],p[2],-p[1]);
        static string Safe(string n) => System.Text.RegularExpressions.Regex.Replace(n,"[^a-zA-Z0-9_-]","_");
        static string Fingerprint()
        {
            using(var sha=System.Security.Cryptography.SHA256.Create())
            using(var stream=File.OpenRead(Folder+"/WorldCompletion.fbx"))
                return Convert.ToBase64String(sha.ComputeHash(stream))+Convert.ToBase64String(sha.ComputeHash(
                    System.Text.Encoding.UTF8.GetBytes(File.ReadAllText(Folder+"/WorldCompletion.json").Replace("\r\n","\n"))));
        }

        [MenuItem("MIKROLET/Main Map/Apply World Completion v3")]
        public static void Apply()
        {
            if (!File.Exists(Folder+"/WorldCompletion.json")) return;
            if (EditorApplication.isPlaying) throw new InvalidOperationException("Stop Play mode before applying environment.");
            if (EditorSceneManager.GetActiveScene().path != MasterMapBuild.ScenePath)
                throw new InvalidOperationException("Open MasterMap before applying environment.");
            var game=Object.FindAnyObjectByType<PrototypeGame>();
            if (game==null || game.passengerVisuals.Length!=21) throw new InvalidOperationException("Gameplay configuration missing.");
            string fingerprint=Fingerprint();string stamp=Folder+"/Generated/SourceFingerprint.txt";
            var cached=GameObject.Find(RootName);
            if(cached!=null && File.Exists(stamp) && File.ReadAllText(stamp)==fingerprint &&
                cached.GetComponentsInChildren<MeshFilter>().All(f=>f.sharedMesh!=null))
            {
                game.mapId="MasterMap-v3";EditorUtility.SetDirty(game);
                EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());
                Debug.Log("MIKROLET_WORLD_V3_REUSED validated source fingerprint");return;
            }
            var data=JsonUtility.FromJson<Manifest>(File.ReadAllText(Folder+"/WorldCompletion.json"));
            Directory.CreateDirectory(Folder+"/Materials"); Directory.CreateDirectory(Folder+"/Generated");
            AssetDatabase.Refresh();
            var importer=(ModelImporter)AssetImporter.GetAtPath(Folder+"/WorldCompletion.fbx");
            importer.importAnimation=false;importer.importCameras=false;importer.importLights=false;
            importer.importBlendShapes=false;importer.addCollider=false;importer.isReadable=true;
            importer.globalScale=1;importer.preserveHierarchy=true;
            importer.materialImportMode=ModelImporterMaterialImportMode.ImportStandard;
            var shader=Shader.Find("Universal Render Pipeline/Lit");
            foreach(var m in data.materials)
            {
                string path=Folder+"/Materials/"+Safe(m.name)+".mat";
                var mat=AssetDatabase.LoadAssetAtPath<Material>(path);
                if(mat==null){mat=new Material(shader);AssetDatabase.CreateAsset(mat,path);}
                mat.shader=shader;mat.SetColor("_BaseColor",new Color(m.color[0],m.color[1],m.color[2],1));
                mat.SetFloat("_Smoothness",.12f);mat.SetFloat("_Cull",0);
                EditorUtility.SetDirty(mat);
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material),m.name),mat);
            }
            importer.SaveAndReimport();
            var model=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"/WorldCompletion.fbx"));
            model.name="World Completion import staging";
            var ts=model.GetComponentsInChildren<Transform>();
            Func<string,Transform> find=id=>ts.First(t=>t.name=="V3_"+id);
            var a=data.anchors.Select(x=>P(x.position)).ToArray();
            var s=find(data.anchors[0].id).position;var r=find(data.anchors[1].id).position;var w=find(data.anchors[2].id).position;
            Func<Vector3,Vector3,Quaternion> frame=(e,f)=>{e.Normalize();f=Vector3.ProjectOnPlane(f,e).normalized;return Quaternion.LookRotation(f,Vector3.Cross(f,e).normalized);};
            model.transform.rotation=frame(a[1]-a[0],a[2]-a[0])*Quaternion.Inverse(frame(r-s,w-s))*model.transform.rotation;
            model.transform.localScale*=(a[1]-a[0]).magnitude/(r-s).magnitude;
            model.transform.position+=a[0]-find(data.anchors[0].id).position;
            float error=data.anchors.Select((x,i)=>Vector3.Distance(find(x.id).position,a[i])).Max();
            if(error>.02f){Object.DestroyImmediate(model);throw new InvalidOperationException("v3 calibration error "+error);}
            var old=GameObject.Find(RootName); if(old!=null)Object.DestroyImmediate(old);
            var root=new GameObject(RootName);var graphics=new GameObject("Render Chunks");graphics.transform.SetParent(root.transform,false);
            var physics=new GameObject("Collision");physics.transform.SetParent(root.transform,false);
            var groups=new Dictionary<string,Group>();var parts=new Dictionary<(Mesh,int),Mesh>();
            var extract=typeof(MasterMapBuild).GetMethod("ExtractSubmesh",BindingFlags.NonPublic|BindingFlags.Static);
            var save=typeof(MasterMapBuild).GetMethod("SaveBinaryMesh",BindingFlags.NonPublic|BindingFlags.Static);
            foreach(var f in model.GetComponentsInChildren<MeshFilter>())
            {
                var renderer=f.GetComponent<MeshRenderer>();if(renderer==null)continue;
                var c=renderer.bounds.center;int x=Mathf.FloorToInt(c.x/64),z=Mathf.FloorToInt(c.z/64);
                for(int i=0;i<f.sharedMesh.subMeshCount;i++)
                {
                    var mat=renderer.sharedMaterials[i];if(mat==null || mat.shader!=shader)throw new InvalidOperationException("Unmapped material "+f.name);
                    string key=x+"_"+z+"_"+Safe(mat.name);
                    if(!groups.TryGetValue(key,out var g)){g=new Group{origin=new Vector3(x*64,0,z*64),material=mat,path=Folder+"/Generated/Chunk_"+key+".asset"};groups.Add(key,g);}
                    var mk=(f.sharedMesh,i);
                    if(!parts.TryGetValue(mk,out var part)){part=(Mesh)extract.Invoke(null,new object[]{f.sharedMesh,i});parts.Add(mk,part);}
                    g.pieces.Add(new CombineInstance{mesh=part,transform=Matrix4x4.Translate(-g.origin)*f.transform.localToWorldMatrix});
                }
            }
            long triangles=0;
            foreach(var pair in groups)
            {
                var g=pair.Value;var mesh=new Mesh{name=pair.Key,indexFormat=IndexFormat.UInt32};
                mesh.CombineMeshes(g.pieces.ToArray(),true,true);mesh.RecalculateBounds();triangles+=mesh.triangles.Length/3;
                save.Invoke(null,new object[]{mesh,g.path});Object.DestroyImmediate(mesh);
                var go=new GameObject(pair.Key,typeof(MeshFilter),typeof(MeshRenderer));go.transform.SetParent(graphics.transform,false);go.transform.position=g.origin;
                go.GetComponent<MeshFilter>().sharedMesh=AssetDatabase.LoadAssetAtPath<Mesh>(g.path);
                go.GetComponent<MeshRenderer>().sharedMaterial=g.material;go.isStatic=true;
            }
            foreach(var mesh in parts.Values)Object.DestroyImmediate(mesh);
            Object.DestroyImmediate(model);
            foreach(var b in data.colliders)
            {
                var go=new GameObject(b.name,typeof(BoxCollider));go.layer=8;go.transform.SetParent(physics.transform,false);
                go.transform.position=P(b.center);go.transform.rotation=Quaternion.Euler(0,-b.rotation*Mathf.Rad2Deg,0);
                go.GetComponent<BoxCollider>().size=new Vector3(b.size[0],b.size[2],b.size[1]);
            }
            game.mapId="MasterMap-v3";EditorUtility.SetDirty(game);
            Physics.SyncTransforms();
            bool spawnClear=!Physics.CheckBox(game.vehicle.transform.position+Vector3.up*1.1f,new Vector3(.9f,.78f,1.65f),game.vehicle.transform.rotation,1<<8);
            bool baysClear=game.zones.All(q=>!Physics.CheckBox(q.position+Vector3.up*1.1f,new Vector3(.9f,.78f,1.65f),Quaternion.identity,1<<8));
            if(!spawnClear||!baysClear)throw new InvalidOperationException("Environment obstructs spawn/bay.");
            // Anonymous objects are not supported by JsonUtility; emit explicit audit fields.
            Directory.CreateDirectory("Documentation/MasterMap-v3");
            File.WriteAllText("Documentation/MasterMap-v3/unity-validation.json","{\"result\":\"passed\",\"mapId\":\"MasterMap-v3\",\"renderChunks\":"+groups.Count+",\"triangles\":"+triangles+",\"colliders\":"+data.colliders.Length+",\"spawnClear\":true,\"baysClear\":true,\"passengerActors\":21,\"buildings\":"+data.checks.total_buildings+",\"vegetation\":"+data.checks.total_vegetation+"}");
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene());AssetDatabase.SaveAssets();
            File.WriteAllText(stamp,fingerprint);
            Debug.Log("MIKROLET_WORLD_V3_READY "+groups.Count+" chunks / "+triangles+" new triangles");
        }
    }
}
