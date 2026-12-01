# -*- coding: utf-8 -*-
import Rhino as R,Rhino.Geometry as G,scriptcontext as sc
from Rhino.Geometry.Intersect import Intersection
from System import Guid
from System.Drawing import Size
from System.Drawing.Imaging import ImageFormat
import os,io,json,traceback,math
root=os.environ['P1_ROOT'];doc=sc.doc
def read(p):
    with io.open(os.path.join(root,p),encoding='utf-8-sig') as f:return json.load(f)
def save(p,data):
    with io.open(os.path.join(root,p),'w',encoding='utf-8') as f:f.write(unicode(json.dumps(data,ensure_ascii=True,separators=(',',':'))))
spec=read('components.json');made=read('logs/build.json');source=read('evidence/used-sources.json');qa={'objects':{},'failures':{},'openings':{},'reference':{},'screens':[]};meshdata={}
def xyz(p):return [float(p.X),float(p.Y),float(p.Z)]
def section(g,plane):
    ok,curves,pts=Intersection.BrepPlane(g,plane,.01)
    if not ok or not curves:return []
    loops=[]
    for crv in G.Curve.JoinCurves(curves,.01):
        ok,p=crv.TryGetPolyline()
        if ok:loops.append([xyz(a) for a in p])
    return loops
def inside(x,y,pp):
    val=False
    for (a,b),(c,d) in zip(pp,pp[1:]+pp[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:val=not val
    return val
def run():
    qa.update(path=doc.Path,units=str(doc.ModelUnitSystem),tolerance=doc.ModelAbsoluteTolerance,named_views=[v.Name for v in doc.NamedViews])
    boxes={}; solids={}; sb={}
    for b in spec['bodies']:
        k=b['id']
        try:
            ob=doc.Objects.FindId(Guid(made['bodies'][k]));g=ob.Geometry;att=ob.Attributes;box=g.GetBoundingBox(True)
            corners=xyz(box.Min)+xyz(box.Max);boxes[k]=corners;solids[k]=g;sb[k]=b
            plane=G.Plane(G.Point3d(0,0,(box.Min.Z+box.Max.Z)/2),G.Vector3d.ZAxis)
            if b['sweep']:
                ax=next(i for i,t in enumerate(b['sweep']) if t);center=box.Center
                plane=G.Plane(center,(G.Vector3d.XAxis,G.Vector3d.YAxis,G.Vector3d.ZAxis)[ax])
            raw=json.loads(att.GetUserString('rebar_raw'));refs=json.loads(att.GetUserString('source_instance_paths'))
            pp=b['points'];exp=[min(p[0] for p in pp),min(p[1] for p in pp),b['bottom'],max(p[0] for p in pp)+(b['sweep'][0] if b['sweep'] else 0),max(p[1] for p in pp)+(b['sweep'][1] if b['sweep'] else 0),b['top']]
            vol=g.GetVolume();loops=section(g,plane);err=max(abs(a-t) for a,t in zip(corners,exp))
            checks=dict(valid=g.IsValid,closed=g.IsSolid,manifold=g.IsManifold,orientation=str(g.SolidOrientation)=='Outward',edges=all(str(e.Valence)=='Interior' for e in g.Edges),volume=abs(vol-b['expected_mm3'])<max(4,b['expected_mm3']*.000001),size_mm=err<=.1,section=bool(loops),identity=att.GetUserString('component_id')==k,refs=refs==b['refs'] and all(ref in source and source[ref] is not None for ref in refs),raw=raw==b['raw'] and raw==[source[t]['shape']['raw'] for t in b['bars']],status=att.GetUserString('review_status')==b['state'])
            qa['objects'][k]=dict(checks=checks,passed=all(checks.values()),bbox=corners,bbox_error_mm=err,section=loops,volume_mm3=vol,guid=str(ob.Id),layer=doc.Layers[att.LayerIndex].FullPath)
            meshdata[k]=[]
            for m in G.Mesh.CreateFromBrep(g,G.MeshingParameters.FastRenderMesh):
                for f in m.Faces:meshdata[k].append([xyz(m.Vertices[i]) for i in [f.A,f.B,f.C]+([f.D] if f.IsQuad else [])])
        except:qa['failures'][k]=traceback.format_exc()
    for h in spec['openings']:
        pp=h['points'];xx=[p[0] for p in pp];yy=[p[1] for p in pp];samples=[]
        for u in [.18,.50,.82]:
            for v in [.18,.50,.82]:
                x=min(xx)+(max(xx)-min(xx))*u;y=min(yy)+(max(yy)-min(yy))*v
                if inside(x,y,pp):samples.append((x,y))
        hit=[];tested=0
        for k,b in sb.items():
            if b['category']!=u'板':continue
            x0,y0,z0,x1,y1,z1=boxes[k]
            for x,y in samples:
                for z in [z0+1,(z0+z1)/2,z1-1]:
                    tested+=1
                    if x0<x<x1 and y0<y<y1 and solids[k].IsPointInside(G.Point3d(x,y,z),.01,True):hit.append(k)
        qa['openings'][h['id']]=dict(xy_samples=samples,slab_id_hits=sorted(set(hit)),checks=tested,passed=bool(samples) and not hit)
    previous=R.RhinoDoc.OpenHeadless(spec['source_model'])
    try:
        for ref in spec['reference']:
            k=ref['id'];ob=doc.Objects.FindId(Guid(made['reference'][k]));old=previous.Objects.FindId(Guid(ref['guid']))
            g=ob.Geometry;bb=g.GetBoundingBox(True);a=ob.Attributes
            same=R.Geometry.GeometryBase.GeometryEquals(g,old.Geometry)
            qa['reference'][k]=dict(same_geometry=same,z=[bb.Min.Z,bb.Max.Z],same_volume=abs(g.GetVolume()-old.Geometry.GetVolume())<1,refguid=ref['guid'],hidden=not doc.Layers[a.LayerIndex].IsVisible)
    finally:previous.Dispose()
    qa['locator_check']={k:(doc.Objects.FindId(Guid(v)) is not None) for k,v in made['placeholders'].items()}
    qa['overlaps']=[];qa['join_candidates_checked']=0
    for i,k in enumerate(sorted(solids)):
        a=boxes[k]
        for j in sorted(solids)[i+1:]:
            b=boxes[j];delta=[min(a[ii+3],b[ii+3])-max(a[ii],b[ii]) for ii in (0,1,2)]
            if min(delta)<.1:continue
            qa['join_candidates_checked']+=1
            try:
                result=G.Brep.CreateBooleanIntersection(solids[k],solids[j],.01)
                if result:
                    vol=sum(abs(g.GetVolume()) for g in result)
                    if vol>100:qa['overlaps'].append(dict(ids=[k,j],mm3=vol))
            except:qa['overlaps'].append(dict(ids=[k,j],error='intersection incomplete'))
    qa['vertical_slices']={}
    for group,x in [('typical',11700),('low',27000),('foundation',7800),('LT1',2900),('LT2',38200)]:
        plane=G.Plane(G.Point3d(x,0,0),G.Vector3d.XAxis);vv={}
        for k,g in solids.items():
            bb=boxes[k]
            if bb[0]<x<bb[3]:
                loops=section(g,plane)
                if loops:vv[k]=loops
        qa['vertical_slices'][group]=dict(x=x,by_id=vv)
    save('qa/display-mesh.json',meshdata);save('qa/readback.json',qa)
    view=next(v for v in doc.Views if not v.ActiveViewport.IsParallelProjection)
    view.Redraw()
    bmp=view.CaptureToBitmap(Size(1280,820));bmp.Save(os.path.join(root,'compare','Rhino-overview.png'),ImageFormat.Png);bmp.Dispose()
    qa['screens'].append('Rhino-overview')
try:run()
except:qa['fatal']=traceback.format_exc()
finally:save('qa/readback.json',qa);doc.Modified=False

