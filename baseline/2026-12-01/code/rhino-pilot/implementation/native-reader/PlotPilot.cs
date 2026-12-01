using Autodesk.AutoCAD.ApplicationServices.Core;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.PlottingServices;
using Autodesk.AutoCAD.Runtime;
using System.Text.Json;

public class PlotPilot
{
    [CommandMethod("PILOTPLOT")]
    public void Plot()
    {
        var root=Environment.GetEnvironmentVariable("P1_ROOT")!;
        var folder=Path.Combine(root,"sources");
        var report = new Dictionary<string,string>();
        var doc=Application.DocumentManager.MdiActiveDocument;
        Application.SetSystemVariable("BACKGROUNDPLOT",0);
        LayoutManager.Current.CurrentLayout="Model";
        using var view=doc.Editor.GetCurrentView();
        var toDcs=(Matrix3d.Rotation(-view.ViewTwist,view.ViewDirection,view.Target) *
            Matrix3d.Displacement(view.Target-Point3d.Origin) * Matrix3d.PlaneToWorld(view.ViewDirection)).Inverse();
        File.WriteAllText(Path.Combine(folder,"view.json"),JsonSerializer.Serialize(new{target=view.Target.ToArray(),direction=view.ViewDirection.ToArray(),twist=view.ViewTwist,wcs_to_dcs=toDcs.ToArray()}));
        using var tr=doc.Database.TransactionManager.StartTransaction();
        var layout=(Layout)tr.GetObject(LayoutManager.Current.GetLayoutId(LayoutManager.Current.CurrentLayout),OpenMode.ForRead);
        foreach(var item in JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"plot-windows.json"))).RootElement.EnumerateObject())
        {
            try{
                var b=item.Value.EnumerateArray().Select(v=>v.GetDouble()).ToArray();
                using var cfg=new PlotSettings(layout.ModelType);
                cfg.CopyFrom(layout);
                var p=PlotSettingsValidator.Current;
                p.SetPlotConfigurationName(cfg,"DWG To PDF.pc3",null);
                p.RefreshLists(cfg);
                var media=p.GetCanonicalMediaNameList(cfg).Cast<string>().ToList();
                var name=media.First(x=>x.Contains("A3")&&x.Contains("420")&&x.IndexOf("420")<x.IndexOf("297"));
                p.SetCanonicalMediaName(cfg,name);
                var lo=new Point3d(b[0],b[1],0).TransformBy(toDcs);
                var hi=new Point3d(b[2],b[3],0).TransformBy(toDcs);
                p.SetPlotWindowArea(cfg,new Extents2d(Math.Min(lo.X,hi.X),Math.Min(lo.Y,hi.Y),Math.Max(lo.X,hi.X),Math.Max(lo.Y,hi.Y)));
                p.SetPlotType(cfg,Autodesk.AutoCAD.DatabaseServices.PlotType.Window);
                p.SetUseStandardScale(cfg,true);
                p.SetStdScaleType(cfg,StdScaleType.ScaleToFit);
                p.SetPlotCentered(cfg,true);
                p.SetPlotRotation(cfg,PlotRotation.Degrees000);
                using var info=new PlotInfo {Layout=layout.ObjectId, OverrideSettings=cfg};
                using var validator=new PlotInfoValidator{MediaMatchingPolicy=MatchingPolicy.MatchEnabled};
                validator.Validate(info);
                using var engine=PlotFactory.CreatePublishEngine();
                engine.BeginPlot(null,null);
                engine.BeginDocument(info,doc.Name,null,1,true,Path.Combine(folder,item.Name+".pdf"));
                using var pi=new PlotPageInfo();
                engine.BeginPage(pi,info,true,null);
                engine.BeginGenerateGraphics(null);engine.EndGenerateGraphics(null);
                engine.EndPage(null);engine.EndDocument(null);engine.EndPlot(null);
                report[item.Name]=name;
            } catch(System.Exception ex){report[item.Name]=ex.ToString();}
            File.WriteAllText(Path.Combine(folder,"plot-receipt.json"),JsonSerializer.Serialize(report));
        }
    }
}
