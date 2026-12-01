# -*- coding: utf-8 -*-
import io, json, os, traceback
import Rhino as R
import scriptcontext as sc
from System.Drawing import Size
from System.Drawing.Imaging import ImageFormat

root=os.path.join(os.environ["PILOT_RUN"],"01_p0","smoke")
out=os.path.join(root,"rhino-open.json")
result={}
def save():
    with io.open(out,"w",encoding="utf-8") as f:
        f.write(unicode(json.dumps(result,ensure_ascii=True,indent=2)))
try:
    items=[obj for obj in sc.doc.Objects.GetObjectList(R.DocObjects.ObjectType.Brep)]
    result.update(path=sc.doc.Path,count=len(items),raw=items[0].Attributes.GetUserString("rebar_raw"),phase="opened")
    save()
    view=next((v for v in sc.doc.Views if not v.ActiveViewport.IsParallelProjection),sc.doc.Views.ActiveView)
    frame=items[0].Geometry.GetBoundingBox(True)
    frame.Inflate(150)
    vp=view.ActiveViewport
    vp.ZoomBoundingBox(frame)
    vp.DisplayMode=R.Display.DisplayModeDescription.GetDisplayMode(R.Display.DisplayModeDescription.ShadedId)
    view.Redraw()
    img=view.CaptureToBitmap(Size(1050,760))
    img.Save(os.path.join(root,"smoke-view.png"),ImageFormat.Png)
    img.Dispose()
    result.update(phase="captured")
except:
    result["error"]=traceback.format_exc()
finally:
    save()
    sc.doc.Modified=False

