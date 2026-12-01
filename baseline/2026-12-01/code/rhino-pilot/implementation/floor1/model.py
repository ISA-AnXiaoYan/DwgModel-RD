# -*- coding: utf-8 -*-
import os,io,json,traceback,math
import Rhino as R,Rhino.Geometry as G,scriptcontext as sc
from System import Guid
from System.Drawing import Color
root=os.environ['P1_ROOT'];doc=sc.doc
def load(p):
    with io.open(os.path.join(root,p),encoding='utf-8-sig') as f:return json.load(f)
def write(p,d):
    with io.open(os.path.join(root,p),'w',encoding='utf-8') as f:f.write(unicode(json.dumps(d,ensure_ascii=True,indent=2)))
d=load('components.json');ledger=load('candidate-ledger.json')
rep={'bodies':{},'errors':{},'reference':{},'placeholders':{}}
groups={'L01':u'10_一层梁板','BASE':u'30_基础','BELOW':u'31_基顶至一层','STOREY':u'12_一层至二层墙柱','STAIR-LT1':u'20_楼梯_LT1','STAIR-LT2':u'21_楼梯_LT2'}
colors={u'板':(114,164,165),u'墙':(131,115,146),u'梁':(48,112,134),u'基础':(156,127,102),u'柱':(115,107,134)}
layers={}
def layer(names,col):
    parent=Guid.Empty
    for i in range(len(names)):
        full='::'.join(names[:i+1])
        if full not in layers:
            L=R.DocObjects.Layer();L.Name=names[i];L.Color=Color.FromArgb(*col);L.ParentLayerId=parent;ix=doc.Layers.Add(L)
            if ix<0:raise ValueError(full)
            layers[full]=doc.Layers[ix]
        parent=layers[full].Id
    return layers[full].Index
def attrs(k,ly,values):
    a=R.DocObjects.ObjectAttributes();a.LayerIndex=ly;a.Name=k
    for n,v in values.items():
        if not isinstance(v,basestring):v=json.dumps(v,ensure_ascii=False,separators=(',',':'))
        if not a.SetUserString(n,v or 'N/A'):raise ValueError(n)
    return a
def extr(profile,vec):
    pp=[]
    for item in profile:
        p=G.Point3d(*item)
        if not pp or pp[-1].DistanceTo(p)>.0001:pp.append(p)
    if pp[-1].DistanceTo(pp[0])<.0001:pp.pop()
    for _ in range(len(pp)):
        for i in range(len(pp)):
            l=G.Line(pp[i-1],pp[(i+1)%len(pp)])
            if l.IsValid and l.DistanceTo(pp[i],True)<.0001:pp.pop(i);break
        else:break
    pp.append(pp[0]);curve=G.PolylineCurve(pp)
    s=G.Surface.CreateExtrusion(curve,G.Vector3d(*vec)).ToBrep();s.Faces.SplitKinkyFaces(.0001,True);g=s.CapPlanarHoles(.01)
    if g is None:raise ValueError('cap failed')
    if g.SolidOrientation==G.BrepSolidOrientation.Inward:g.Flip()
    return g
def build():
    if doc.Objects.Count:raise ValueError('Expected isolated new Rhino document')
    doc.AdjustModelUnitSystem(R.UnitSystem.Millimeters,False);doc.ModelAbsoluteTolerance=.01
    doc.Strings.SetString('L01','datum',u'1/A → X数字轴增、Y字母轴增，±0.000 = 406.600 m；单位 mm')
    doc.Strings.SetString('L01','review',u'一层按 A230，二层四块沿用 P1 3500/3400。复审状态见 issues.html。')
    for b in d['bodies']:
        k=b['id']
        try:
            lo,hi=b['bottom'],b['top'];pp=b['points']
            g=extr(pp,b['sweep']) if b['sweep'] else extr([[x,y,lo] for x,y in pp],[0,0,hi-lo])
            for ring0 in b['inner']:
                c=extr([[x,y,lo-1] for x,y in ring0],[0,0,hi-lo+2]);v=G.Brep.CreateBooleanDifference(g,c,.01)
                if not v or len(v)!=1:raise ValueError('inner loop trim failed')
                g=v[0]
            vol=g.GetVolume()
            if not (g.IsValid and g.IsSolid and abs(vol-b['expected_mm3'])<max(4,.000001*b['expected_mm3'])):raise ValueError('solid/volume '+str(vol))
            name=groups[b['group']];state=b['state'];col=colors.get(b['category'],(93,151,117))
            path=[name,u'图据几何' if state=='DRAWING' else u'待复核几何',b['category']]
            a=attrs(k,layer(path,col if state=='DRAWING' else (201,142,68)),{'component_id':k,'candidate_id':b.get('parent_id',k),'category':b['category'],'floor_group':name,'unit':'mm','source_sha256':d['dwg_hash'],'source_dwg':u'S-1#楼_t3.dwg','source_instance_paths':b['refs'],'source_records':'evidence/used-sources.json','z_bottom_mm':lo,'z_top_mm':hi,'section':b['note'] or u'精确截面见 components.json','review_status':state,'rebar_raw':b['raw'],'rebar_refs':b['bars'],'rebar_binding':'HAS_SOURCE' if b['raw'] else 'UNKNOWN','review_note':b['note'] or u'见构件规格'})
            gid=doc.Objects.AddBrep(g,a)
            if gid==Guid.Empty:raise ValueError('AddBrep')
            doc.Objects.FindId(gid).CreateMeshes(G.MeshType.Render,G.MeshingParameters.FastRenderMesh,False)
            rep['bodies'][k]=str(gid)
        except:rep['errors'][k]=traceback.format_exc()
    for l in ledger:
        if 'ref_z' not in l or not l.get('points'):continue
        z=l['ref_z'];pts0=[]
        for pt in l['points']:
            p=G.Point3d(pt[0],pt[1],z)
            if not pts0 or p.DistanceTo(pts0[-1])>.01:pts0.append(p)
        a=attrs(l['id'],layer([u'90_缺图或冲突',groups.get(l['group'],l['group']),l['category']],(181,96,40)),{'candidate_id':l['id'],'review_status':'PENDING','source_sha256':d['dwg_hash'],'source_instance_paths':l['refs'],'review_note':l['note'],'ref_z_mm':z,'geometry_role':'locator_only'})
        gid=doc.Objects.AddPoint(pts0[0],a) if len(pts0)==1 else doc.Objects.AddPolyline(pts0 if l.get('open_curve') else pts0+[pts0[0]],a)
        if gid==Guid.Empty:raise ValueError('Could not add locator '+l['id'])
        rep['placeholders'][l['id']]=str(gid)
    src=R.RhinoDoc.OpenHeadless(d['source_model'])
    try:
        ly=layer([u'80_二层P1对照_四块低板'],(179,114,52))
        for ref in d['reference']:
            obj=src.Objects.FindId(Guid(ref['guid']));aa=obj.Attributes.Duplicate();aa.LayerIndex=ly;aa.Name='P1-L02-'+ref['id'];aa.SetUserString('floor_group','L02_REFERENCE');aa.SetUserString('source_model_guid',ref['guid']);aa.SetUserString('source_model_sha256',d['prior_hash']);aa.SetUserString('source_records','evidence/P1-sources.json')
            aa.SetUserString('evidence','evidence/P1-sources.json');aa.SetUserString('spec','evidence/P1-reference-spec.json')
            gid=doc.Objects.AddBrep(obj.Geometry.DuplicateBrep(),aa);rep['reference'][ref['id']]=str(gid)
        L=doc.Layers[ly];L.IsVisible=False;doc.Layers.Modify(L,ly,True)
    finally:src.Dispose()
    box=G.BoundingBox.Empty
    for v in rep['bodies'].values():box.Union(doc.Objects.FindId(Guid(v)).Geometry.GetBoundingBox(True))
    box.Inflate(800)
    for view in doc.Views:
        view.ActiveViewport.ZoomBoundingBox(box)
        if not view.ActiveViewport.IsParallelProjection:
            view.ActiveViewport.DisplayMode=R.Display.DisplayModeDescription.GetDisplayMode(R.Display.DisplayModeDescription.ShadedId)
            doc.Views.ActiveView=view
    cur=doc.Views.ActiveView.ActiveViewport
    for name,grp in [('LT-1','STAIR-LT1'),('LT-2','STAIR-LT2'),('FOUNDATION','BASE')]:
        b0=G.BoundingBox.Empty
        for b in d['bodies']:
            if b['group']==grp and b['id'] in rep['bodies']:b0.Union(doc.Objects.FindId(Guid(rep['bodies'][b['id']])).Geometry.GetBoundingBox(True))
        b0.Inflate(450);cur.ZoomBoundingBox(b0);doc.NamedViews.Add(name,cur.Id)
    cur.ZoomBoundingBox(box);doc.NamedViews.Add('L01-overview',cur.Id)
    doc.Views.Redraw();rep['saved']=doc.Write3dmFile(os.path.join(root,'model.3dm'),R.FileIO.FileWriteOptions())
try:build()
except:rep['fatal']=traceback.format_exc()
finally:write('logs/build.json',rep);doc.Modified=False

