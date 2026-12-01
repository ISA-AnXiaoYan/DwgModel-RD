# -*- coding: utf-8 -*-
import io,os,json,math,traceback
from itertools import combinations
import Rhino as R, Rhino.Geometry as G
from Rhino.Geometry.Intersect import Intersection
import scriptcontext as sc
from System.Drawing import Size
from System.Drawing.Imaging import ImageFormat

root=os.environ['P1_ROOT'];doc=sc.doc
def load(p):
    with io.open(os.path.join(root,p),encoding='utf-8-sig') as f:return json.load(f)
def save(p,data):
    with io.open(os.path.join(root,p),'w',encoding='utf-8') as f:f.write(unicode(json.dumps(data,ensure_ascii=True,indent=2)))
spec=load('components.json')
sources=load('evidence/object-sources.json')
report={'objects':{},'errors':{},'opening_checks':{},'overlaps':[],'screens':[]}
def coords(p):return [float(p.X),float(p.Y),float(p.Z)]
def bb(b):return coords(b.Min)+coords(b.Max)
def section(body,plane):
    ok,curves,points=Intersection.BrepPlane(body,plane,.01)
    if not ok or not curves:return []
    loops=[]
    for crv in G.Curve.JoinCurves(curves,.01):
        ok,poly=crv.TryGetPolyline()
        if not ok:raise ValueError('non-polyline section')
        loops.append([coords(v) for v in poly])
    return loops
def check():
    report['opened_path']=doc.Path
    report['units']=str(doc.ModelUnitSystem);report['tolerance_mm']=doc.ModelAbsoluteTolerance
    bodies=doc.Objects.GetObjectList(R.DocObjects.ObjectType.Brep)
    index={}
    for obj in bodies:
        cid=obj.Attributes.GetUserString('component_id')
        if cid in index:raise ValueError('Duplicate ID '+cid)
        index[cid]=obj
    report['read_breps']=len(index)
    report['named_views']=[v.Name for v in doc.NamedViews]
    display_mesh={}
    built=load('logs/build-rhino.json')
    for b in spec['bodies']:
        k=b['id']
        try:
            obj=index[k];g=obj.Geometry;a=obj.Attributes;box=g.GetBoundingBox(True)
            expected=b['expected_volume_mm3']
            vol=G.VolumeMassProperties.Compute(g).Volume
            z=(box.Min.Z+box.Max.Z)/2
            plane=G.Plane(G.Point3d(0,0,z),G.Vector3d.ZAxis)
            if b['axis']=='x':plane=G.Plane(G.Point3d((box.Min.X+box.Max.X)/2,0,0),G.Vector3d.XAxis)
            loops=section(g,plane)
            rtxt=json.loads(a.GetUserString('rebar_raw'))
            keys=json.loads(a.GetUserString('rebar_refs'))
            refs=json.loads(a.GetUserString('source_instance_paths'))
            expected_box=[min(p[0] for p in b['points']),min(p[1] for p in b['points']),b['z_bottom'],max(p[0] for p in b['points'])+(b['extrusion'][0] if b['axis']=='x' else 0),max(p[1] for p in b['points']),b['z_top']]
            checks=dict(valid=g.IsValid,solid=g.IsSolid,manifold=g.IsManifold,outward=str(g.SolidOrientation)=='Outward',closed_edges=all(str(edge.Valence)=='Interior' for edge in g.Edges),
                        volume=abs(vol-expected)<max(3.0,expected*.000001),guid=str(obj.Id)==built['created'][k]['guid'],
                        source=refs==b['refs'] and all(v in sources for v in refs) and a.GetUserString('source_sha256')==spec['source_hash'],
                        raw=keys==b['bars'] and rtxt==[s['raw'] for s in b['rebar_raw']] and rtxt==[sources[i]['shape']['raw'] for i in keys],
                        attrs=a.GetUserString('review_status')==b['status'] and a.GetUserString('candidate_id')==b['owner'],
                        bbox=max(abs(j-i) for j,i in zip(expected_box,bb(box)))<=.1, section=bool(loops))
            report['objects'][k]=dict(guid=str(obj.Id),layer=doc.Layers[a.LayerIndex].FullPath,volume_mm3=vol,expected_volume_mm3=expected,bbox=bb(box),checks=checks,
                                       section_loops=loops,bar_refs=keys,passed=all(checks.values()))
            polys=[]
            for mesh in G.Mesh.CreateFromBrep(g,G.MeshingParameters.FastRenderMesh):
                for face in mesh.Faces:
                    ids=[face.A,face.B,face.C]+([face.D] if face.IsQuad else [])
                    polys.append([coords(mesh.Vertices[i]) for i in ids])
            display_mesh[k]=polys
            for h in b['holes']:
                x0=min(p[0] for p in h['points']);x1=max(p[0] for p in h['points']);y0=min(p[1] for p in h['points']);y1=max(p[1] for p in h['points'])
                probes=[]
                for zz in (b['z_bottom']+1,z,b['z_top']-1):
                    for x in (x0+1,(x0+x1)/2,x1-1):
                        for y in (y0+1,(y0+y1)/2,y1-1):probes.append(not g.IsPointInside(G.Point3d(x,y,zz),.01,True))
                material=g.IsPointInside(G.Point3d((x0+x1)/2,y0-2,z),.01,True)
                measured=(x1-x0)*(y1-y0)*(b['z_top']-b['z_bottom'])
                cut=built['holes'][h['id']]['cut_mm3']
                report['opening_checks'][h['id']]=dict(host=k,profile=[x0,y0,x1,y1],z=[b['z_bottom'],b['z_top']],void_probes=sum(probes),total_probes=len(probes),material=material,delta_mm3=cut,passed=all(probes) and material and abs(measured-cut)<1 and abs(measured-20000000)<1)
        except:report['errors'][k]=traceback.format_exc()
    for ka,kb in combinations(sorted(index),2):
        a=index[ka].Geometry;b=index[kb].Geometry
        aa=a.GetBoundingBox(True);bbb=b.GetBoundingBox(True)
        lo=coords(aa.Min);hi=coords(aa.Max);l2=coords(bbb.Min);h2=coords(bbb.Max)
        if min(min(x,y)-max(t,w) for x,y,t,w in zip(hi,h2,lo,l2))<=.02:continue
        intersected=G.Brep.CreateBooleanIntersection(a,b,.01)
        if intersected:
            v=sum(abs(part.GetVolume()) for part in intersected)
            if v>1:report['overlaps'].append(dict(ids=[ka,kb],mm3=v))
    # Actual slices through the stair bay. Keep the partial host relationship visible in QA.
    probe=G.Point3d(1950,15100,3490)
    report['stairwell_probe']={'point':coords(probe),'solids_containing':[k for k,obj in index.items() if obj.Geometry.IsPointInside(probe,.01,True)]}
    report['saved_geometry_checks_ok']=(len(index)==len(spec['bodies']) and not report['errors'] and all(e['passed'] for e in report['objects'].values()) and len(report['opening_checks'])==4 and all(v['passed'] for v in report['opening_checks'].values()))
    save('qa/display-mesh.json',display_mesh)
    save('qa/model-readback.json',report)
    view=next((v for v in doc.Views if not v.ActiveViewport.IsParallelProjection),doc.Views.ActiveView)
    for name,select in [('Rhino-all',list(index)),('Rhino-L02',[k for k in index if k.startswith('M-')]),('Rhino-LT1',[k for k in index if k.startswith(('O-','S-LT1'))])]:
        frame=G.BoundingBox.Empty
        for k in select:frame.Union(index[k].Geometry.GetBoundingBox(True))
        frame.Inflate(250)
        view.ActiveViewport.ZoomBoundingBox(frame)
        view.Redraw()
        img=view.CaptureToBitmap(Size(1280,800))
        img.Save(os.path.join(root,'compare',name+'.png'),ImageFormat.Png);img.Dispose()
        report['screens'].append(name)
try:check()
except:report['fatal']=traceback.format_exc()
finally:
    save('qa/model-readback.json',report)
    doc.Modified=False

