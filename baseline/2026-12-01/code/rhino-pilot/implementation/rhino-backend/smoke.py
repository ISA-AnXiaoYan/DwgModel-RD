# -*- coding: utf-8 -*-
import os, json, traceback, io, hashlib
import Rhino as R
from Rhino import Geometry as G
import scriptcontext as sc
from System import Guid
from System.Drawing.Imaging import ImageFormat

root = os.path.join(os.environ["PILOT_RUN"], "01_p0", "smoke")
path = os.path.join(root, "smoke.3dm")
raw = u"合成测试：%%132／%%133／\ue532"
report = {"phase": "entered", "version": str(R.RhinoApp.Version), "expected_mm3": 234000000.0}

def receipt():
    with io.open(os.path.join(root, "smoke-readback.json"), "w", encoding="utf-8") as f:
        f.write(unicode(json.dumps(report, ensure_ascii=True, indent=2)))

def box(a,b):
    return G.Brep.CreateFromBox(G.BoundingBox(G.Point3d(*a),G.Point3d(*b)))

try:
    receipt()
    sc.doc.AdjustModelUnitSystem(R.UnitSystem.Millimeters, False)
    sc.doc.ModelAbsoluteTolerance = 0.01
    outer = box((0,0,0),(1000,800,300))
    cutter = box((400,300,-20),(600,400,320))
    result = G.Brep.CreateBooleanDifference(outer,cutter,0.01)
    assert result and len(result)==1
    attributes = R.DocObjects.ObjectAttributes()
    attributes.SetUserString("component_id","SYNTHETIC-SMOKE")
    attributes.SetUserString("rebar_raw",raw)
    obj = sc.doc.Objects.AddBrep(result[0],attributes)
    assert obj != Guid.Empty
    assert sc.doc.Write3dmFile(path,R.FileIO.FileWriteOptions())
    # Reopen from disk into a different document and select the saved GUID.
    reopened = R.RhinoDoc.OpenHeadless(path)
    try:
        item = reopened.Objects.FindId(obj)
        body = item.Geometry
        vol = G.VolumeMassProperties.Compute(body).Volume
        checks = dict(valid=body.IsValid,solid=body.IsSolid, outward=str(body.SolidOrientation)=="Outward",
                      bore_clear=not body.IsPointInside(G.Point3d(500,350,150),0.01,True),
                      material=body.IsPointInside(G.Point3d(100,100,150),0.01,True),
                      units=str(reopened.ModelUnitSystem)=="Millimeters",
                      raw_equal=item.Attributes.GetUserString("rebar_raw")==raw,
                      volume_ok=abs(vol-234000000.0)<1.0)
        report.update(checks=checks,actual_mm3=vol,guid=str(obj),phase="readback",passed=all(checks.values()))
    finally:
        reopened.Dispose()
    receipt()
    R.RhinoApp.RunScript("_Zoom _Extents",False)
    sc.doc.Views.Redraw()
    bitmap=sc.doc.Views.ActiveView.CaptureToBitmap()
    bitmap.Save(os.path.join(root,"smoke-view.png"),ImageFormat.Png)
    bitmap.Dispose()
except:
    report["error"] = traceback.format_exc()
finally:
    receipt()
    sc.doc.Modified=False

