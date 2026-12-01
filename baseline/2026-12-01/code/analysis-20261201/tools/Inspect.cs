using System;
using System.IO;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Runtime;
public class Inspect {
 [CommandMethod("DWGINSPECT", CommandFlags.Session)]
 public void Run() {
  string root=Environment.GetEnvironmentVariable("DWG_ANALYSIS_ROOT");
  foreach(string p in Directory.GetFiles(Path.Combine(root,"staging"),"*.dwg")) {
   var report=new Dictionary<string,object>(); var entities=new List<object>(); var layers=new List<object>(); var blocks=new List<object>(); var errors=new List<string>();
   report["file"]=Path.GetFileName(p);
   try { using(var db=new Database(false,true)) {
    db.ReadDwgFile(p,FileOpenMode.OpenForReadAndAllShare,false,null);
    report["insunits"]=db.Insunits.ToString(); report["measurement"]=db.Measurement.ToString(); report["originalVersion"]=db.OriginalFileVersion.ToString();
    using(var tx=db.TransactionManager.StartTransaction()) {
     foreach(ObjectId id in (LayerTable)tx.GetObject(db.LayerTableId,OpenMode.ForRead)) { var l=(LayerTableRecord)tx.GetObject(id,OpenMode.ForRead); layers.Add(new {name=l.Name,locked=l.IsLocked,off=l.IsOff,frozen=l.IsFrozen,color=l.Color.ColorIndex}); }
     foreach(ObjectId bid in (BlockTable)tx.GetObject(db.BlockTableId,OpenMode.ForRead)) {
      var b=(BlockTableRecord)tx.GetObject(bid,OpenMode.ForRead); int count=0;
      foreach(ObjectId eid in b) { count++; try {
       var e=tx.GetObject(eid,OpenMode.ForRead) as Entity; if(e==null)continue;
       var row=new Dictionary<string,object>(); row["handle"]=e.Handle.ToString(); row["type"]=e.GetType().Name; row["dxf"]=e.GetRXClass().DxfName; row["layer"]=e.Layer; row["block"]=b.Name; row["visible"]=e.Visible;
       try { var ex=e.GeometricExtents; row["bbox"]=new double[]{ex.MinPoint.X,ex.MinPoint.Y,ex.MinPoint.Z,ex.MaxPoint.X,ex.MaxPoint.Y,ex.MaxPoint.Z}; } catch{}
       var d=e as DBText; if(d!=null){row["text"]=d.TextString;row["pos"]=new double[]{d.Position.X,d.Position.Y,d.Position.Z};row["height"]=d.Height;}
       var m=e as MText; if(m!=null){row["text"]=m.Text;row["raw"]=m.Contents;row["pos"]=new double[]{m.Location.X,m.Location.Y,m.Location.Z};row["height"]=m.TextHeight;}
       var dim=e as Dimension; if(dim!=null){row["measurement"]=dim.Measurement;row["dimtext"]=dim.DimensionText;}
       var br=e as BlockReference; if(br!=null){row["ref"]=((BlockTableRecord)tx.GetObject(br.BlockTableRecord,OpenMode.ForRead)).Name;row["pos"]=new double[]{br.Position.X,br.Position.Y,br.Position.Z};row["scale"]=new double[]{br.ScaleFactors.X,br.ScaleFactors.Y,br.ScaleFactors.Z};row["rotation"]=br.Rotation;}
       var px=e as ProxyEntity; if(px!=null){row["originalClass"]=px.OriginalClassName;row["originalDxf"]=px.OriginalDxfName;}
       entities.Add(row);
      }catch(System.Exception ex){errors.Add(eid.Handle+":"+ex.Message);} }
      blocks.Add(new {name=b.Name,count=count,layout=b.IsLayout,xref=b.IsFromExternalReference,path=b.PathName});
     }
    }
    db.DxfOut(Path.Combine(root,Path.GetFileNameWithoutExtension(p)+".dxf"),16,DwgVersion.AC1027);
   }} catch(System.Exception ex){report["fatal"]=ex.ToString();}
   report["entities"]=entities;report["layers"]=layers;report["blocks"]=blocks;report["errors"]=errors;
   var serializer=new JavaScriptSerializer();serializer.MaxJsonLength=int.MaxValue;
   File.WriteAllText(Path.Combine(root,Path.GetFileNameWithoutExtension(p)+".json"),serializer.Serialize(report));
  }
  Environment.Exit(0);
 }
}
