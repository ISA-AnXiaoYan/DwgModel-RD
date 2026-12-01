# -*- coding: utf-8 -*-
import io,json,os,traceback
import Rhino as R, Rhino.Geometry as G, scriptcontext as sc
from Rhino.Geometry.Intersect import Intersection
root=os.environ['P1_ROOT']
with io.open(os.path.join(root,'components.json'),encoding='utf-8') as f: spec=json.load(f)
report={'path':sc.doc.Path,'slices':{}}
try:
    samples={s['id']:s['sample'] for s in spec['bodies']}
    cuts=[('Z',27000,['Z']),('F1',7800,['F1','M']),('F2',36000,['F2']),('LT',2900,['S','O'])]
    cuts += [(h['id'],sum(p[0] for p in h['points'])/len(h['points']),['M']) for b in spec['bodies'] for h in b['holes']]
    for name,x,groups in cuts:
        plane=G.Plane(G.Point3d(x,0,0),G.Vector3d.XAxis)
        data={}
        for obj in sc.doc.Objects.GetObjectList(R.DocObjects.ObjectType.Brep):
            cid=obj.Attributes.GetUserString('component_id')
            if samples[cid] not in groups:continue
            ok,curves,pts=Intersection.BrepPlane(obj.Geometry,plane,.01)
            if not ok or not curves:continue
            data[cid]=[]
            for crv in G.Curve.JoinCurves(curves,.01):
                good,p=crv.TryGetPolyline()
                if not good:raise ValueError('linear slice expected')
                data[cid].append([[float(v.Y),float(v.Z)] for v in p])
        report['slices'][name]={'x_mm':x,'by_id':data}
except:report['error']=traceback.format_exc()
finally:
    with io.open(os.path.join(root,'qa','vertical-sections.json'),'w',encoding='utf-8') as f:f.write(unicode(json.dumps(report)))
    sc.doc.Modified=False

