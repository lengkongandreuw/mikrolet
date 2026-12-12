using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;

namespace Mikrolet.Editor
{
    public static class RemainingAssetChecks
    {
        [Serializable] class Result
        {
            public string result="passed";
            public int parkedVehicles,uniqueVehiclePrefabs,roadCorridorSamples,violations,actors;
            public int sourceTriangles,combinedTriangles;
            public bool roadCorridorsClear,passengerRoutesClear,garageApproachesClear,allModulesPlaced;
        }
        [MenuItem("MIKROLET/Main Map/Check Remaining Asset Access")]
        public static void Run()
        {
            var root=GameObject.Find("MasterMap / Previously Unused Assets");if(root==null)throw new Exception("Extra asset root missing.");
            var report=JsonUtility.FromJson<RemainingAssetPlacement.Report>(File.ReadAllText("Documentation/RemainingAssets/placements.json"));
            var result=new Result();var map=MapData.Load();var game=UnityEngine.Object.FindAnyObjectByType<PrototypeGame>();
            var errors=new List<string>();Physics.SyncTransforms();
            Func<Vector3,Vector3,Quaternion,bool> blocked=(p,h,q)=>Physics.OverlapBox(p,h,q,1<<8,QueryTriggerInteraction.Ignore).Any(c=>c.transform.IsChildOf(root.transform));
            // Sample vehicle-sized swept corridors, not the placement algorithm's AABBs.
            foreach(var road in map.roads)
            {
                int n=road.points.Length/2;
                for(int i=0;i<(road.closed?n:n-1);i++)
                {
                    int j=(i+1)%n;var a=new Vector3(road.points[i*2],0,road.points[i*2+1]);var b=new Vector3(road.points[j*2],0,road.points[j*2+1]);
                    var delta=b-a;if(delta.magnitude<.001f)continue;var rotation=Quaternion.LookRotation(delta);
                    int steps=Mathf.Max(1,Mathf.CeilToInt(delta.magnitude/2));
                    for(int s=0;s<=steps;s++)foreach(float lane in new[]{-1f,0f,1f})
                    {
                        var p=Vector3.Lerp(a,b,s/(float)steps)+rotation*Vector3.right*(lane*Mathf.Min(1.5f,road.width/4))+Vector3.up*1.1f;
                        result.roadCorridorSamples++;
                        if(blocked(p,new Vector3(.9f,.78f,1.65f),rotation))errors.Add(road.id+" at "+p);
                    }
                }
            }
            result.roadCorridorsClear=errors.Count==0;
            result.passengerRoutesClear=true;
            foreach(var z in game.zones)
            {
                var delta=z.waitingPoint-z.position;delta.y=0;
                for(int i=0;i<=12;i++)
                {var p=Vector3.Lerp(z.position,z.waitingPoint,i/12f);p.y=1;
                    if(blocked(p,new Vector3(.55f,.8f,.55f),Quaternion.identity))result.passengerRoutesClear=false;}
            }
            result.garageApproachesClear=true;
            foreach(var g in game.career.garages)
                foreach(var d in new[]{Vector3.forward,Vector3.back,Vector3.left,Vector3.right})
                    for(int i=0;i<=8;i++)
                        if(blocked(g.position+d*i+Vector3.up*1.1f,new Vector3(.9f,.78f,1.65f),Quaternion.LookRotation(d)))result.garageApproachesClear=false;
            var vehicles=report.placements.Where(p=>p.category=="vehicle").ToArray();result.parkedVehicles=vehicles.Length;
            result.uniqueVehiclePrefabs=vehicles.Select(p=>p.asset).Distinct().Count();result.actors=game.passengerVisuals.Length;
            foreach(var v in vehicles)
            {
                var o=root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name==v.id);
                if(o==null||o.GetComponent<BoxCollider>()==null||o.gameObject.layer!=8||o.GetComponent<Rigidbody>()!=null)errors.Add("Invalid static vehicle: "+v.asset);
            }
            var names=root.GetComponentsInChildren<Transform>(true).Select(t=>t.name).ToArray();
            if(root.GetComponentsInChildren<MeshRenderer>().Any(r=>!r.gameObject.isStatic))errors.Add("Unbatched static environment renderer");
            if(root.GetComponentsInChildren<MeshRenderer>().Count(r=>r.enabled)!=report.combinedRenderers)errors.Add("Missing combined renderer");
            foreach(var f in root.GetComponentsInChildren<MeshFilter>())
            {
                int triangles=0;for(int s=0;s<f.sharedMesh.subMeshCount;s++)triangles+=(int)f.sharedMesh.GetIndexCount(s)/3;
                if(f.GetComponent<MeshRenderer>().enabled)result.combinedTriangles+=triangles;else result.sourceTriangles+=triangles;
            }
            if(result.sourceTriangles!=result.combinedTriangles)errors.Add("Combined geometry differs from source triangle total");
            result.allModulesPlaced=report.modulesUsed.All(m=>names.Any(n=>n.StartsWith(m,StringComparison.Ordinal)));
            result.violations=errors.Count;
            if(result.violations>0||result.parkedVehicles!=12||result.uniqueVehiclePrefabs!=12||result.actors!=21||!result.allModulesPlaced||!result.roadCorridorsClear||!result.passengerRoutesClear||!result.garageApproachesClear)
                result.result="failed";
            File.WriteAllText("Documentation/RemainingAssets/access-checks.json",JsonUtility.ToJson(result,true));
            if(result.result!="passed")throw new Exception("Remaining asset safety failed: "+string.Join(";",errors.Take(8)));
            Debug.Log("MIKROLET_REMAINING_ACCESS_PASSED "+result.roadCorridorSamples+" road samples");
        }
    }
}
