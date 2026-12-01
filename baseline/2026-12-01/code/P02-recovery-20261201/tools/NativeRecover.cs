using System;
using System.IO;
using System.Collections.Generic;
using System.Diagnostics;
using System.Web.Script.Serialization;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
public class NativeRecover {
 const string Root="E:/00DWG/P02-recovery-20261201";
 double xmin=259654.6509258228,ymin=11818.24454550739,xmax=364754.6509258228,ymax=76553.44007623364;
 List<object> records=new List<object>();ObjectIdCollection output=new ObjectIdCollection();Transaction tx;BlockTableRecord ms;Database db;
 JavaScriptSerializer json=new JavaScriptSerializer{MaxJsonLength=int.MaxValue,RecursionLimit=100};
 void Log(string s){File.AppendAllText(Root+"/progress.log",DateTime.Now.ToString("O")+" "+s+"\n");}
 bool Outside(Entity e,Matrix3d mat,out double[] bb){bb=null;try{var b=e.GeometricExtents;b.TransformBy(mat);bb=new[]{b.MinPoint.X,b.MinPoint.Y,b.MinPoint.Z,b.MaxPoint.X,b.MaxPoint.Y,b.MaxPoint.Z};return b.MaxPoint.X<xmin||b.MinPoint.X>xmax||b.MaxPoint.Y<ymin||b.MinPoint.Y>ymax;}catch{return false;}}
 void Emit(Entity source,Matrix3d mat,string path,string originClass,string sourceLayer,int depth){
  if(depth>12){records.Add(new{path,originClass,status="DEPTH_LIMIT"});return;}
  double[] bb;if(Outside(source,mat,out bb))return;
  string type=source.GetRXClass().Name;
  string layer=source.Layer=="0"?sourceLayer:source.Layer;
  var br=source as BlockReference;
  if(br!=null){
   var block=(BlockTableRecord)tx.GetObject(br.BlockTableRecord,OpenMode.ForRead);var ids=new List<ObjectId>();foreach(ObjectId id in block)ids.Add(id);
   foreach(var id in ids){var child=tx.GetObject(id,OpenMode.ForRead) as Entity;if(child!=null)Emit(child,mat*br.BlockTransform,path+"/"+child.Handle,originClass==""?type:originClass,layer,depth+1);}
   foreach(ObjectId id in br.AttributeCollection){var a=tx.GetObject(id,OpenMode.ForRead) as Entity;if(a!=null)Emit(a,mat,path+"/@"+a.Handle,originClass,layer,depth+1);}return;
  }
  bool custom=type.StartsWith("TDb")||source is ProxyEntity;
  bool expand=custom||source is Dimension||source is MLeader||source is Table;
  if(expand){
   var children=new DBObjectCollection();
   try{
    if(source is Dimension && source.ObjectId.IsNull){var temp=(Dimension)source.Clone();ms.AppendEntity(temp);tx.AddNewlyCreatedDBObject(temp,true);temp.RecomputeDimensionBlock(true);temp.Explode(children);temp.Erase();}
    else source.Explode(children);
    records.Add(new{path,originClass=type,layer,bbox=bb,status=children.Count>0?"EXPLODED":"EMPTY_EXPLODE",children=children.Count});
    for(int i=0;i<children.Count;i++){var ce=children[i] as Entity;if(ce!=null)try{Emit(ce,mat,path+"/#"+i,type,layer,depth+1);}finally{ce.Dispose();}else children[i].Dispose();}
   }catch(System.Exception ex){records.Add(new{path,originClass=type,layer,bbox=bb,status="EXPLODE_FAILED",error=ex.Message});}
   return;
  }
  if(source is AttributeDefinition){records.Add(new{path,originClass=type,status="ATTRIBUTE_DEFINITION_NOT_RENDERED"});return;}
  try{
   Entity copy;
   var attr=source as AttributeReference;
   if(attr!=null){var t=new DBText{TextString=attr.TextString,Position=attr.Position,Height=attr.Height,Rotation=attr.Rotation,TextStyleId=attr.TextStyleId};copy=t;copy.TransformBy(mat);}else copy=source.GetTransformedCopy(mat);
   copy.Layer=layer;
   ms.AppendEntity(copy);tx.AddNewlyCreatedDBObject(copy,true);copy.XData=new ResultBuffer(new TypedValue(1001,"P02RECOVERY"),new TypedValue(1000,path),new TypedValue(1000,originClass==""?type:originClass));output.Add(copy.ObjectId);
   records.Add(new{path,originClass=originClass==""?type:originClass,leafClass=type,layer,bbox=bb,status="EMITTED",outputHandle=copy.Handle.ToString()});
  }catch(System.Exception ex){
   if(ex.Message=="eExplodeBeforeTransform"){
    try{var pieces=new DBObjectCollection();source.Explode(pieces);records.Add(new{path,originClass=type,layer,bbox=bb,status="EXPLODED_FOR_TRANSFORM",children=pieces.Count});for(int i=0;i<pieces.Count;i++){var ce=pieces[i] as Entity;if(ce!=null)try{Emit(ce,mat,path+"/segment"+i,originClass,layer,depth+1);}finally{ce.Dispose();}else pieces[i].Dispose();}return;}catch(System.Exception ex2){ex=ex2;}
   }
   records.Add(new{path,originClass=type,layer,bbox=bb,status="COPY_FAILED",error=ex.Message});
  }
 }
 [CommandMethod("P02RECOVER",CommandFlags.Session)] public void Run(){
  int pid=Process.GetCurrentProcess().Id;
  // Refuse to run in the user's existing AutoCAD process or an unexpected document.
  var doc=Application.DocumentManager.MdiActiveDocument;
  if(pid==28328||doc==null||!doc.Name.Replace('\\','/').EndsWith("/P02-recovery-20261201/staging/input.dwg",StringComparison.OrdinalIgnoreCase))throw new System.Exception("Isolated staging document required");
  Log("START pid="+pid+" doc="+doc.Name);
  try{
   db=doc.Database;
   using(doc.LockDocument())using(tx=db.TransactionManager.StartTransaction()){
    var rat=(RegAppTable)tx.GetObject(db.RegAppTableId,OpenMode.ForWrite);if(!rat.Has("P02RECOVERY")){var ar=new RegAppTableRecord{Name="P02RECOVERY"};rat.Add(ar);tx.AddNewlyCreatedDBObject(ar,true);}
    ms=(BlockTableRecord)tx.GetObject(SymbolUtilityServices.GetBlockModelSpaceId(db),OpenMode.ForWrite);
    var originals=new List<ObjectId>();foreach(ObjectId id in ms)originals.Add(id);int done=0;
    foreach(var id in originals){var e=tx.GetObject(id,OpenMode.ForRead) as Entity;if(e!=null)Emit(e,Matrix3d.Identity,e.Handle.ToString(),"",e.Layer,0);done++;if(done%100==0)Log("TOP "+done+"/"+originals.Count+" out="+output.Count);}
    tx.Commit();
   }
   File.WriteAllText(Root+"/native_recovery.json",json.Serialize(records));Log("EXPORT "+output.Count);
   using(doc.LockDocument())using(var outdb=db.Wblock(output,Point3d.Origin)){outdb.DxfOut(Root+"/native_P02.dxf",16,DwgVersion.AC1027);outdb.SaveAs(Root+"/native_P02.dwg",DwgVersion.AC1027);}
   File.WriteAllText(Root+"/native_complete.json",json.Serialize(new{pid,output=output.Count,records=records.Count,success=true}));Log("COMPLETE");
  }catch(System.Exception ex){File.WriteAllText(Root+"/native_failure.txt",ex.ToString());Log("FAIL "+ex.Message);}
  // Only this isolated process, started for the staging copy, exits without saving its host.
  Process.GetCurrentProcess().Kill();
 }
}
