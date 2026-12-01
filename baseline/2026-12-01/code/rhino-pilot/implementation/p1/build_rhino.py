# -*- coding: utf-8 -*-
"""Run inside a dedicated Rhino 8 IronPython host."""
import Rhino as R, Rhino.Geometry as G
import scriptcontext as sc
import io, json, os, traceback, math
from System import Guid
from System.Drawing import Color
root=os.environ['P1_ROOT']
def read(name):
    with io.open(os.path.join(root,name),encoding='utf-8-sig') as f:return json.load(f)
def write(name,v):
    with io.open(os.path.join(root,name),'w',encoding='utf-8') as f:f.write(unicode(json.dumps(v,ensure_ascii=True,indent=2)))
spec=read('components.json')
doc=sc.doc
layers={}
def layer(names,color):
    parent=Guid.Empty
    for j in range(len(names)):
        full='::'.join(names[:j+1])
        if full not in layers:
            obj=R.DocObjects.Layer()
            obj.Name=names[j];obj.Color=Color.FromArgb(*color);obj.ParentLayerId=parent
            ix=doc.Layers.Add(obj)
            if ix<0:raise ValueError(full)
            layers[full]=doc.Layers[ix]
        parent=layers[full].Id
    return layers[full].Index
colors={u'梁':(30,113,135),u'墙':(125,106,144),u'柱':(125,106,144),u'板':(136,160,167),u'基础':(133,122,101)}
def solid(points,vec):
    pts=[]
    for row in points:
        p=G.Point3d(*row)
        if not pts or p.DistanceTo(pts[-1])>0.00001:pts.append(p)
    if pts[0].DistanceTo(pts[-1])<=0.00001:pts.pop()
    for _ in range(len(pts)):
        for i in range(len(pts)):
            previous,point,following=pts[i-1],pts[i],pts[(i+1)%len(pts)]
            line=G.Line(previous,following)
            if line.IsValid and line.DistanceTo(point,True)<0.00001:
                pts.pop(i)
                break
        else:break
    pts.append(pts[0])
    crv=G.PolylineCurve(pts)
    surf=G.Surface.CreateExtrusion(crv,G.Vector3d(*vec))
    open_b=surf.ToBrep()
    open_b.Faces.SplitKinkyFaces(.0001,True)
    b=open_b.CapPlanarHoles(.01)
    if b.SolidOrientation==G.BrepSolidOrientation.Inward:b.Flip()
    if not b.IsValid or not b.IsSolid:raise ValueError("invalid extrusion")
    return b
def prism(points,bot,top):
    return solid([[x,y,bot] for x,y in points],[0,0,top-bot])
def attrs(ly,name,data):
    a=R.DocObjects.ObjectAttributes();a.LayerIndex=ly;a.Name=name
    for k,v in data.items():
        if not isinstance(v,basestring):v=json.dumps(v,ensure_ascii=False,separators=(',',':'))
        if not a.SetUserString(k,v):raise ValueError('attribute '+k)
    return a
def label_reason(ident,p,reason):
    a=attrs(layer(['90_PENDING',u'定位与问题'],(184,91,33)),ident,{'candidate_id':ident,'status':'PENDING','reason':reason,'source_sha256':spec['source_hash'],'source_instance_paths':spec['pending'][ident]['refs'],'issue_register':'issues.html'})
    return doc.Objects.AddTextDot(G.TextDot(ident,G.Point3d(*p)),a)
report={'created':{},'errors':{},'pending':{},'holes':{}}
def build():
    if doc.Objects.Count!=0:raise RuntimeError('Expected a new empty document')
    doc.AdjustModelUnitSystem(R.UnitSystem.Millimeters,False)
    doc.ModelAbsoluteTolerance=.01;doc.ModelAngleToleranceRadians=math.pi/180
    doc.Strings.SetString('pilot','origin',spec['datum']);doc.Strings.SetString('pilot','source_sha256',spec['source_hash'])
    doc.Strings.SetString('pilot','decision',spec['decision'])
    for b in spec['bodies']:
        ident=b['id']
        try:
            bot,top=b['z_bottom'],b['z_top']
            shape=prism(b['points'],bot,top) if b['axis']=='z' else solid(b['points'],b['extrusion'])
            for h in b['holes']:
                pp=h['points']; box=shape.GetBoundingBox(True)
                def exterior(v,lo,hi):
                    if abs(v-lo)<.01:return v-1
                    if abs(v-hi)<.01:return v+1
                    return v
                cut=prism([[exterior(x,box.Min.X,box.Max.X),exterior(y,box.Min.Y,box.Max.Y)] for x,y in pp],bot-1,top+1)
                before=shape.GetVolume()
                cutout=G.Brep.CreateBooleanDifference(shape,cut,.01)
                if not cutout or len(cutout)!=1:raise ValueError('opening Boolean failed')
                shape=cutout[0]
                delta=before-shape.GetVolume()
                if abs(delta-20000000)>5:raise ValueError('opening volume mismatch '+str(delta))
                report['holes'][h['id']]=dict(host=ident,cut_mm3=delta)
            if shape.SolidOrientation==G.BrepSolidOrientation.Inward:shape.Flip()
            volume=shape.GetVolume()
            if not (shape.IsSolid and shape.IsValid and abs(volume-b['expected_volume_mm3'])<max(3,b['expected_volume_mm3']*.000001)):
                raise ValueError('solid QA or independent volume failed '+str(volume))
            cat=b['category']; sample=b['sample'];special=b['status']=='USER_Z_REVIEW'
            floor={'M':'L02','Z':'L01_LOCAL','F1':'FOUNDATION','F2':'FOUNDATION','S':'LT01','O':'LT01'}[sample]
            prefix='20_STAIRS' if sample in ['S','O'] else '11_USER_Z_REVIEW' if special else '10_CHECKED'
            col=(187,142,76) if special else colors.get(cat,(89,141,103))
            src=b['refs'];bars=b['rebar_raw']
            layer_name=u'梯段_剖面厚度待核' if b['status']=='SECTION_REVIEW' else cat
            a=attrs(layer([prefix,floor,layer_name],col),ident,{'component_id':ident,'candidate_id':b['owner'],'sample':sample,'category':cat,
               'floor':floor,'sheet_handle':b['sheet'],'source_sha256':spec['source_hash'],'source_dwg':u'S-1#楼_t3.dwg',
               'source_instance_paths':src,'transform_index':'evidence/transforms.json','section':b['section'],'z_bottom_mm':bot,'z_top_mm':top,
               'level_from':('L01' if sample=='M' and cat==u'墙' else 'FOUNDATION' if ident in ['F1-V','F2-V'] else str(bot)+' mm'),
               'level_to':('L02' if sample=='M' and cat==u'墙' else 'L01' if ident in ['F1-V','F2-V'] else str(top)+' mm'),
               'evidence':'evidence/native.json','spec':'components.json','geometry_status':'VALIDATED_ON_CREATION','review_status':b['status'],
               'rebar_raw':[v['raw'] for v in bars],'rebar_refs':[v['ref'] for v in bars],'rebar_link_status':'PARTIAL_OR_DEFAULT' if bars else 'UNKNOWN',
               'opening_ids':[h['id'] for h in b['holes']],'related_stair':'S-LT1' if sample in ['S','O'] else 'N/A',
               'review_note':b['note'],'issue_ids':(['Z-01','OPEN-01']+(['XY-01'] if any(z['host_candidate']==ident and z['max_bound_delta_mm']>5 for z in spec['zones']) else []) if special else ['LT-XY','LT-THICK'] if ident=='S-LT1-FLIGHT' else ['LT-XY'] if sample in ['S','O'] else [])})
            guid=doc.Objects.AddBrep(shape,a)
            if guid==Guid.Empty:raise ValueError('AddBrep failed')
            doc.Objects.FindId(guid).CreateMeshes(G.MeshType.Render,G.MeshingParameters.Default,False)
            report['created'][ident]={'guid':str(guid),'volume_mm3':volume}
        except:report['errors'][ident]=traceback.format_exc()
    for ident,p in spec['pending'].items():
        poly=p['points'];z=p['z']
        if poly and z is not None:
            points=[G.Point3d(x,y,z) for x,y in poly]
            a=attrs(layer(['90_PENDING',u'定位轮廓'],(184,91,33)),ident,{'candidate_id':ident,'review_status':'PENDING','reason':p['reason'],'source_sha256':spec['source_hash'],'source_instance_paths':p['refs'],'z_display_only':'true'})
            guid=doc.Objects.AddPolyline(points+[points[0]],a)
            label_reason(ident,[points[0].X,points[0].Y,z],p['reason'])
            report['pending'][ident]=str(guid)
    # Set useful orthographic and perspective extents before saving.
    bbox=G.BoundingBox.Empty
    for v in report['created'].values():bbox.Union(doc.Objects.FindId(Guid(v['guid'])).Geometry.GetBoundingBox(True))
    bbox.Inflate(550)
    for view in doc.Views:
        view.ActiveViewport.ZoomBoundingBox(bbox)
        if not view.ActiveViewport.IsParallelProjection:
            view.ActiveViewport.DisplayMode=R.Display.DisplayModeDescription.GetDisplayMode(R.Display.DisplayModeDescription.ShadedId)
            doc.Views.ActiveView=view
    current=doc.Views.ActiveView.ActiveViewport
    for name,groups in [('L02-main',['M']),('L01-local',['Z']),('Footings',['F1','F2']),('LT-1',['O','S'])]:
        part_box=G.BoundingBox.Empty
        for body in spec['bodies']:
            if body['sample'] in groups and body['id'] in report['created']:
                part_box.Union(doc.Objects.FindId(Guid(report['created'][body['id']]['guid'])).Geometry.GetBoundingBox(True))
        part_box.Inflate(250)
        current.ZoomBoundingBox(part_box)
        doc.NamedViews.Add(name,current.Id)
    current.ZoomBoundingBox(bbox)
    doc.NamedViews.Add('P1-overview',current.Id)
    doc.Views.Redraw()
    report['saved']=doc.Write3dmFile(os.path.join(root,'model.3dm'),R.FileIO.FileWriteOptions())
try:build()
except:report['fatal']=traceback.format_exc()
finally:
    write('logs/build-rhino.json',report)
    doc.Modified=False

