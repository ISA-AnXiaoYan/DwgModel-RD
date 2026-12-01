using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using System.Text.Json;
using System.Reflection;
public class Reader {
 static object? Value(object? v) => v switch {
  null=>null, ObjectId id=>id.IsNull?null:id.Handle.ToString(), Point3d p=>new[]{p.X,p.Y,p.Z}, Point2d p=>new[]{p.X,p.Y}, Vector3d p=>new[]{p.X,p.Y,p.Z},
  byte[] b=>Convert.ToBase64String(b), _=>v.GetType().IsPrimitive||v is string||v is decimal?v:v.ToString()
 };
 static object[]? Typed(ResultBuffer? rb){if(rb==null)return null;using(rb)return rb.AsArray().Select(x=>(object)new{code=x.TypeCode,value=Value(x.Value)}).ToArray();}
 [CommandMethod("ARCHREAD",CommandFlags.Session)] public void Run(){
  var root=Environment.GetEnvironmentVariable("ARCH_READ_ROOT")!;
  var result=new Dictionary<string,object?>();var es=new List<object>();var bs=new List<object>();var ls=new List<object>();var styles=new List<object>();var dictionaries=new List<object>();var errs=new List<object>();
  try{
   using var db=new Database(false,true);db.ReadDwgFile(Path.Combine(root,"staging","architecture.dwg"),FileOpenMode.OpenForReadAndAllShare,false,null);
   result["units"]=db.Insunits.ToString();result["measurement"]=db.Measurement.ToString();result["version"]=db.OriginalFileVersion.ToString();
   using(var tx=db.TransactionManager.StartTransaction()){
    var visited=new HashSet<ObjectId>();
    void Dict(ObjectId id,string path){if(id.IsNull||!visited.Add(id))return;try {var obj=tx.GetObject(id,OpenMode.ForRead);if(obj is DBDictionary dict){foreach(DBDictionaryEntry kv in dict)Dict(kv.Value,path+"/"+kv.Key);}else if(obj is Xrecord xr)dictionaries.Add(new{path,handle=id.Handle.ToString(),type=obj.GetType().Name,data=Typed(xr.Data)});else dictionaries.Add(new{path,handle=id.Handle.ToString(),type=obj.GetType().Name,dxf=obj.GetRXClass().DxfName,xdata=Typed(obj.XData)});}catch(System.Exception ex){errs.Add(new{stage="dictionary",path,error=ex.Message});}}
    Dict(db.NamedObjectsDictionaryId,"NOD");
    foreach(ObjectId lid in (LayerTable)tx.GetObject(db.LayerTableId,OpenMode.ForRead)){var l=(LayerTableRecord)tx.GetObject(lid,OpenMode.ForRead);ls.Add(new{handle=l.Handle.ToString(),name=l.Name,locked=l.IsLocked,off=l.IsOff,frozen=l.IsFrozen,color=l.Color.ColorIndex,linetype=Value(l.LinetypeObjectId)});}
    foreach(ObjectId sid in (TextStyleTable)tx.GetObject(db.TextStyleTableId,OpenMode.ForRead)){var s=(TextStyleTableRecord)tx.GetObject(sid,OpenMode.ForRead);styles.Add(new{handle=s.Handle.ToString(),name=s.Name,file=s.FileName,bigfont=s.BigFontFileName,height=s.TextSize,width=s.XScale,vertical=s.IsVertical});}
    foreach(ObjectId bid in (BlockTable)tx.GetObject(db.BlockTableId,OpenMode.ForRead)){
     var b=(BlockTableRecord)tx.GetObject(bid,OpenMode.ForRead);int n=0;var ids=b.Cast<ObjectId>().ToList();
     foreach(var eid in ids){n++;try{
      var e=tx.GetObject(eid,OpenMode.ForRead) as Entity;if(e==null)continue;
      var row=new Dictionary<string,object?>{{"handle",e.Handle.ToString()},{"type",e.GetType().Name},{"dxf",e.GetRXClass().DxfName},{"class",e.GetRXClass().Name},{"layer",e.Layer},{"block",b.Name},{"visible",e.Visible},{"color",e.ColorIndex}};
      try{var bb=e.GeometricExtents;row["bbox"]=new[]{bb.MinPoint.X,bb.MinPoint.Y,bb.MinPoint.Z,bb.MaxPoint.X,bb.MaxPoint.Y,bb.MaxPoint.Z};}catch(System.Exception ex){row["bbox_error"]=ex.Message;}
      row["xdata"]=Typed(e.XData);Dict(e.ExtensionDictionary,"entity/"+e.Handle);
      if(e is DBText t){row["text"]=t.TextString;row["pos"]=Value(t.Position);row["height"]=t.Height;row["rotation"]=t.Rotation;row["style"]=Value(t.TextStyleId);}
      if(e is MText mt){row["text"]=mt.Text;row["raw"]=mt.Contents;row["pos"]=Value(mt.Location);row["height"]=mt.TextHeight;row["style"]=Value(mt.TextStyleId);}
      if(e is MLeader ml&&ml.ContentType==ContentType.MTextContent){using var text=ml.MText;row["text"]=text?.Text;row["raw"]=text?.Contents;}
      if(e is Dimension dm){row["measurement"]=dm.Measurement;row["dimtext"]=dm.DimensionText;}
      if(e is BlockReference br){row["ref"]=((BlockTableRecord)tx.GetObject(br.BlockTableRecord,OpenMode.ForRead)).Name;row["transform"]=br.BlockTransform.ToArray();row["pos"]=Value(br.Position);row["scale"]=new[]{br.ScaleFactors.X,br.ScaleFactors.Y,br.ScaleFactors.Z};var attrs=new List<object>();foreach(ObjectId aid in br.AttributeCollection){if(tx.GetObject(aid,OpenMode.ForRead) is AttributeReference a)attrs.Add(new{handle=a.Handle.ToString(),tag=a.Tag,text=a.TextString,position=Value(a.Position),invisible=a.Invisible});}row["attributes"]=attrs;}
      if(e is Table tab){var cells=new List<object>();for(int r=0;r<tab.Rows.Count;r++)for(int c=0;c<tab.Columns.Count;c++){try{var ce=tab.Cells[r,c];for(int z=0;z<ce.Contents.Count;z++)cells.Add(new{r,c,z,text=ce.Contents[z].TextString,formula=ce.Contents[z].HasFormula});}catch(System.Exception ex){errs.Add(new{stage="cell",handle=e.Handle.ToString(),r,c,error=ex.Message});}}row["cells"]=cells;}
      if(e is RasterImage im){var def=im.ImageDefId.IsNull?null:tx.GetObject(im.ImageDefId,OpenMode.ForRead) as RasterImageDef;row["image_path"]=def?.SourceFileName;}
      if(e is ProxyEntity pe){row["original_class"]=pe.OriginalClassName;row["original_dxf"]=pe.OriginalDxfName;var props=new Dictionary<string,object?>();foreach(var pi in typeof(ProxyEntity).GetProperties(BindingFlags.Instance|BindingFlags.Public|BindingFlags.DeclaredOnly)){if(pi.CanRead&&pi.GetIndexParameters().Length==0)try{props[pi.Name]=Value(pi.GetValue(pe));}catch(System.Exception ex){props[pi.Name]="ERROR:"+ex.GetBaseException().Message;}}row["proxy_properties"]=props;}
      es.Add(row);
     }catch(System.Exception ex){errs.Add(new{stage="entity",handle=eid.Handle.ToString(),error=ex.ToString()});}}
     bs.Add(new{handle=b.Handle.ToString(),name=b.Name,count=n,layout=b.IsLayout,xref=b.IsFromExternalReference,dependent=b.IsDependent,path=b.PathName,origin=Value(b.Origin)});
    }
   }
   result["dxf_export_started"]=true;
   db.DxfOut(Path.Combine(root,"architecture.dxf"),16,DwgVersion.AC1032);result["dxf_export_complete"]=true;
  }catch(System.Exception ex){result["fatal"]=ex.ToString();}
  result["entities"]=es;result["blocks"]=bs;result["layers"]=ls;result["styles"]=styles;result["dictionaries"]=dictionaries;result["errors"]=errs;
  File.WriteAllText(Path.Combine(root,"native_inventory.json"),JsonSerializer.Serialize(result,new JsonSerializerOptions{WriteIndented=false}));Environment.Exit(0);
 }
}
