using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using System.Text.Json;

public class Reader
{
    record Window(string Id, double X0, double Y0, double X1, double Y1);
    static double[] P(Point3d p) => new[]{p.X,p.Y,p.Z};

    [CommandMethod("PILOTREAD", CommandFlags.Session)]
    public void Read()
    {
        var root = Environment.GetEnvironmentVariable("PILOT_RUN")!;
        var windows = new List<Window>();
        void Add(string name,double x,double y,double xmin,double ymin,double xmax,double ymax)
            => windows.Add(new Window(name,x+xmin,y+ymin,x+xmax,y+ymax));
        foreach(var (name,x) in new[]{("A22C",754694.699),("A238",887491.210),("A254",1015397.569),("A20C",466170.367)})
        {
            Add(name+"/M",x,360486.709,6200,-1500,25100,12600);
            Add(name+"/OS",x,360486.709,-1000,9600,5200,20500);
        }
        foreach(var (name,x) in new[]{("A230",754694.699),("A234",887491.210),("A258",1015397.569),("A200",466170.367)})
            Add(name+"/Z",x,283455.845,21900,15000,32600,28300);
        foreach(var (name,x) in new[]{("1798",269900.631),("A200",466170.367)})
        {
            Add(name+"/F1",x,283455.845,4600,-3300,11000,6000);
            Add(name+"/F2",x,283455.845,33000,-3000,38800,5400);
        }
        Add("968E/detail",0,0,1180000,264000,1229000,298000);
        Add("A208/detail",0,0,550000,344000,656500,398500);
        Add("A204/detail",0,0,550000,266000,656500,325000);
        Add("A22C/legend",0,0,739000,347500,751500,354300);
        Add("A230/legend",0,0,739000,270000,751500,277500);
        Add("A238/legend",0,0,866000,347000,884000,356000);
        Add("A234/legend",0,0,866000,269000,884000,279000);
        Add("A254/continuations",0,0,1010000,354000,1079000,392000);
        Add("A258/Z-leaders",0,0,1033500,297000,1051500,313000);
        Add("1798/notes",0,0,340000,309000,379000,325000);
        var windowPath=Environment.GetEnvironmentVariable("DWG_SELECTION_WINDOWS");
        if (!string.IsNullOrEmpty(windowPath))
        {
            windows.Clear();
            foreach (var view in JsonDocument.Parse(File.ReadAllText(windowPath)).RootElement.EnumerateObject())
            {
                var coords=view.Value.EnumerateArray().Select(x=>x.GetDouble()).ToArray();
                windows.Add(new Window(view.Name,coords[0],coords[1],coords[2],coords[3]));
            }
        }
        var grids = new HashSet<string>{"391","359","FD5","2719","271A","1CE6","1CE7","88C4","88C5"};
        var landmarkHandles = new HashSet<string>{"A22C","A238","A254","A20C","A208","A204","A200","A230","A258","A234","1798","968E","F9C","F9D","FA6","FA5","F95","9D75","F8A","F8B","F94","1C73","1C76","1C77"};
        var original=Environment.GetEnvironmentVariable("PILOT_VARIANT")=="original";
        var output=Path.Combine(root,"02_evidence",original?"native-original.json":"native.json");
        var rows=new List<object>();
        var errors=new List<object>();
        int exit=1;
        try
        {
            using var db=new Database(false,true);
            db.ReadDwgFile(Path.Combine(root,"00_input",original?"original.dwg":"t3.dwg"),FileOpenMode.OpenForReadAndAllShare,false,null);
            using var tx=db.TransactionManager.StartTransaction();
            var bt=(BlockTable)tx.GetObject(db.BlockTableId,OpenMode.ForRead);
            string units=db.Insunits.ToString();
            void Walk(ObjectId id,Matrix3d mat,List<object> chain,string top,bool axis,int depth)
            {
                if(depth>32) throw new InvalidDataException("Maximum depth exceeded");
                var b=(BlockTableRecord)tx.GetObject(id,OpenMode.ForRead);
                foreach(ObjectId eid in b)
                {
                    var e=tx.GetObject(eid,OpenMode.ForRead) as Entity;
                    if(e==null || !e.Visible) continue;
                    var h=e.Handle.ToString();
                    bool grid=axis || (depth==0 && grids.Contains(h));
                    // Instances can lack extents. Descend before applying the geometric filter.
                    if(e is BlockReference br)
                    {
                        var child=(BlockTableRecord)tx.GetObject(br.BlockTableRecord,OpenMode.ForRead);
                        var next=new List<object>(chain){new{handle=h,name=child.Name,origin=P(child.Origin),matrix=br.BlockTransform.ToArray()}};
                        Walk(br.BlockTableRecord,mat*br.BlockTransform,next,depth==0?h:top,grid,depth+1);
                        continue;
                    }
                    string[] groups=Array.Empty<string>();
                    double[] bb=Array.Empty<double>();
                    try
                    {
                        var ex=e.GeometricExtents;
                        ex.TransformBy(mat);
                        bb=new[]{ex.MinPoint.X,ex.MinPoint.Y,ex.MaxPoint.X,ex.MaxPoint.Y};
                        groups=windows.Where(w=>bb[0]<=w.X1 && bb[2]>=w.X0 && bb[1]<=w.Y1 && bb[3]>=w.Y0).Select(w=>w.Id).ToArray();
                    }
                    catch(Autodesk.AutoCAD.Runtime.Exception)
                    {
                        if(e is DBText t){
                            var p=t.Position.TransformBy(mat);
                            groups=windows.Where(w=>p.X>=w.X0 && p.X<=w.X1 && p.Y>=w.Y0 && p.Y<=w.Y1).Select(w=>w.Id).ToArray();
                        } else if(!grid && !landmarkHandles.Contains(h)){
                            errors.Add(new{handle=h,top,reason="no extents, spatial membership unknown"});continue;
                        }
                    }
                    if(!grid && groups.Length==0 && !landmarkHandles.Contains(h)) continue;
                    double[] World(Point3d point)=>P(point.TransformBy(mat));
                    object shape=e switch
                    {
                        Line l => new{points=new[]{World(l.StartPoint),World(l.EndPoint)}},
                        Polyline l => new{points=Enumerable.Range(0,l.NumberOfVertices).Select(i=>World(l.GetPoint3dAt(i))).ToArray(),
                            closed=l.Closed,bulges=Enumerable.Range(0,l.NumberOfVertices).Select(l.GetBulgeAt).ToArray(),normal=l.Normal.ToArray()},
                        DBText t=>new{raw=t.TextString,position=World(t.Position),alignment=t.Justify.ToString(), style=t.TextStyleName,rotation=t.Rotation},
                        MText t=>new{raw=t.Contents,position=World(t.Location),style=t.TextStyleName},
                        Hatch h1=>new{pattern=h1.PatternName,scale=h1.PatternScale,angle=h1.PatternAngle,loops=h1.NumberOfLoops,associative=h1.Associative},
                        Dimension d=>new{measurement=d.Measurement,raw=d.DimensionText},
                        Circle c=>new{center=World(c.Center),radius_local=c.Radius,normal=c.Normal.ToArray()},
                        Arc a=>new{start=World(a.StartPoint),end=World(a.EndPoint),center=World(a.Center),radius_local=a.Radius},
                        _=>new{representation="index_only"}
                    };
                    rows.Add(new{handle=h,owner=b.Name,top,chain,world_matrix=mat.ToArray(),kind=e.GetType().Name,layer=e.Layer,groups,bb,shape});
                }
            }
            Walk(bt[BlockTableRecord.ModelSpace],Matrix3d.Identity,new List<object>(),"",false,0);
            File.WriteAllText(output,JsonSerializer.Serialize(new{units,variant=original?"original":"t3",rows,errors,matrix_order="row-major; WCS=outer * inner * point; vertices already WCS"}));
            exit=0;
        }
        catch(System.Exception ex){File.WriteAllText(Path.Combine(root,"logs","native-fatal.txt"),ex.ToString());}
        Environment.Exit(exit);
    }
}
