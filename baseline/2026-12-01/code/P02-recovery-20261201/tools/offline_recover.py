import pathlib,json,sys,collections,math,re,logging
sys.stdout.reconfigure(encoding='utf-8',errors='replace');logging.getLogger('ezdxf').setLevel(logging.ERROR)
import numpy as np
import ezdxf
from ezdxf.math import Matrix44,Vec3
from ezdxf import transform
from ezdxf.addons import Importer
from ezdxf.entities.attrib import copy_attrib_as_text
R=pathlib.Path(__file__).resolve().parents[1];A=R.parent/'architecture-t9-read-20261201';O=R/'offline-output';O.mkdir(exist_ok=True)
src=ezdxf.readfile(A/'architecture.dxf');doc=ezdxf.new('R2013');ms=doc.modelspace();imp=Importer(src,doc)
inv=json.loads((A/'native_inventory.json').read_text());native={e['handle']:e for e in inv['entities']};custom={e['handle']:e for e in [json.loads(s)for s in (A/'tangent_properties.jsonl').read_text(encoding='utf-8').splitlines()]};recovered={e['handle']:e for e in json.loads((A/'recovered_mtext.json').read_text(encoding='utf-8'))}
journal=json.loads((R/'native_recovery_pass1.json').read_text(encoding='utf-8'));limits=(259654.6509258228,11818.24454550739,364754.6509258228,76553.44007623364)
records=[];failures=[];text_samples=[];proxy_instances=[]
def within(b):return b and not(b[3]<limits[0]or b[0]>limits[2]or b[4]<limits[1]or b[1]>limits[3])
def worldbb(b,m):
 pts=[m.transform((x,y,z))for x in [b[0],b[3]]for y in [b[1],b[4]]for z in [b[2],b[5]]]
 return [min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts),max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)]
def ensure_layer(name,color=7):
 if name not in doc.layers:doc.layers.new(name,dxfattribs={'color':color})
def import_copy(e,m,layer,path,method):
 log,copies=transform.copies([e],m)
 if not copies:raise ValueError(str(list(log)))
 for cp in copies:
  cp.dxf.layer=layer;imp.import_entity(cp,ms)
 records.append({'path':path,'method':method,'type':e.dxftype(),'layer':layer,'count':len(copies)})
def walk(entities,m,path,parents,inherited='0'):
 for e in entities:
  h=e.dxf.get('handle','?');p=path+[h];n=native.get(h,{});layer=e.dxf.get('layer','0');layer=inherited if layer=='0'else layer
  if n.get('visible') is False or e.dxf.get('invisible',0):continue
  if e.dxftype()=='INSERT':
   if e.dxf.name in parents:continue
   try:walk(src.blocks[e.dxf.name],Matrix44.chain(e.matrix44(),m),p,parents+[e.dxf.name],layer)
   except Exception as ex:failures.append({'path':'/'.join(p),'stage':'native_block','error':str(ex)})
   for at in e.attribs:
    try:
     bb=native.get(at.dxf.handle,{}).get('bbox')
     if bb and not within(worldbb(bb,m)):continue
     # Attribute placement is in the insert's owner coordinate system.
     if at.is_invisible:continue
     pt=m.transform(at.dxf.insert)
     if not(limits[0]<=pt.x<=limits[2] and limits[1]<=pt.y<=limits[3]):continue
     import_copy(copy_attrib_as_text(at),m,layer if at.dxf.layer=='0'else at.dxf.layer,'/'.join(p+[at.dxf.handle]),'original_attribute_as_text')
    except Exception:pass
   continue
  if h in custom:
   x=custom[h];b=x.get('bbox')
   if not b:continue
   bb=worldbb(b[0]+b[1],m)
   if within(bb):proxy_instances.append({'path':'/'.join(p),'handle':h,'type':x['resolved_type'],'bbox':bb,'matrix':list(m),'layer':layer})
   continue
  bb=n.get('bbox')
  if bb and not within(worldbb(bb,m)):continue
  if e.dxftype() in ['ATTDEF','VIEWPORT']:continue
  try:import_copy(e,m,layer,'/'.join(p),'original_native_geometry')
  except Exception as ex:failures.append({'path':'/'.join(p),'stage':'native_geometry','error':str(ex),'bbox':worldbb(bb,m)if bb else None})
walk(src.modelspace(),Matrix44(),[],[])
print('native imported',len(records),'proxy instances',len(proxy_instances),flush=True)
# Infer an exact affine instance transform only from 3+ non-collinear native
# primitive centres, then verify all four bounding corners against the native
# extractor's recorded transform. No drawing-level object boxes become walls.
groups=collections.defaultdict(list)
for r in journal:
 if '#'not in r['path']or not r.get('bbox'):continue
 leaf=r['path'].split('/')[-1];s=native.get(leaf)
 if s and s.get('bbox') and s.get('type') in ['Line','Polyline','Arc','Circle','Ellipse']:
  groups[r['path'].rsplit('/',1)[0]].append((r,s))
fits={}
for key,pairs in groups.items():
 if len(pairs)<3:continue
 X=np.array([[(s['bbox'][0]+s['bbox'][3])/2,(s['bbox'][1]+s['bbox'][4])/2,1]for r,s in pairs]);Y=np.array([[(r['bbox'][0]+r['bbox'][3])/2,(r['bbox'][1]+r['bbox'][4])/2]for r,s in pairs])
 if np.linalg.matrix_rank(X-X.mean(axis=0)+np.array([0,0,1]))<3:continue
 # Centre before fitting for numerical stability at large sheet coordinates.
 origin=X[:,:2].mean(axis=0);Z=X.copy();Z[:,:2]-=origin
 coef,_,rank,_=np.linalg.lstsq(Z,Y,rcond=None)
 if rank<3:continue
 coef[2,:]-=origin@coef[:2,:]
 m=Matrix44([coef[0,0],coef[0,1],0,0,coef[1,0],coef[1,1],0,0,0,0,1,0,coef[2,0],coef[2,1],0,1])
 err=max(np.max(np.abs(np.array(worldbb(s['bbox'],m))[[0,1,3,4]]-np.array(r['bbox'])[[0,1,3,4]]))for r,s in pairs)
 if err<0.02:fits[key]=(m,float(err),len(pairs))
print('validated affine groups',len(fits),flush=True)
proxy_by_path={q['path']:q for q in proxy_instances}
def axis_preserving_circle_transform(path):
 if path.count('/#')!=1:return False
 q=proxy_by_path.get(path.split('/#')[0])
 if not q:return False
 m=q['matrix'];aligned=(abs(m[1])+abs(m[4])<1e-9)or(abs(m[0])+abs(m[5])<1e-9)
 sx=math.hypot(m[0],m[1]);sy=math.hypot(m[4],m[5])
 return aligned and abs(sx-sy)<1e-9 and sx>1e-12
for r in journal:
 if r['status']not in ['EMITTED','COPY_FAILED']or '#'not in r['path']:continue
 if any(native.get(h,{}).get('visible') is False for h in r['path'].split('/')if '#'not in h):continue
 bb=r.get('bbox');layer=r.get('layer','0');typ=r.get('leafClass',r.get('originClass'));ok=False
 if not within(bb):continue
 leaf=r['path'].split('/')[-1];key=r['path'].rsplit('/',1)[0]
 if leaf in src.entitydb and key in fits:
  try:import_copy(src.entitydb[leaf],fits[key][0],layer,r['path'],'native_block_affine_verified');ok=True
  except Exception:pass
 if not ok and typ=='AcDbLine' and abs(bb[5]-bb[2])<1e-5 and abs(bb[2])<1e-5:
  dx=bb[3]-bb[0];dy=bb[4]-bb[1]
  if abs(dx)<1e-5 or abs(dy)<1e-5:
   ensure_layer(layer);ms.add_line((bb[0],bb[1]),(bb[3],bb[4]),dxfattribs={'layer':layer});records.append({'path':r['path'],'method':'exact_axis_aligned_native_line','type':'LINE','layer':layer,'count':1});ok=True
 if not ok and typ=='AcDbCircle' and axis_preserving_circle_transform(r['path']) and abs(bb[5]-bb[2])<1e-5 and abs((bb[3]-bb[0])-(bb[4]-bb[1]))<.01:
  ensure_layer(layer);ms.add_circle(((bb[0]+bb[3])/2,(bb[1]+bb[4])/2),(bb[3]-bb[0])/2,dxfattribs={'layer':layer});records.append({'path':r['path'],'method':'exact_planar_circle','type':'CIRCLE','layer':layer,'count':1});ok=True
 if not ok:failures.append({'path':r['path'],'originClass':r.get('originClass'),'leafClass':typ,'bbox':bb,'stage':'generated_geometry_unrecovered','error':'落盘记录不足以唯一确定该几何，未按包围框补画'})
imp.finalize()
for layer in doc.layers:
 if layer.dxf.name in src.layers:
  original=src.layers.get(layer.dxf.name)
  layer.dxf.color=original.dxf.color;layer.dxf.flags=original.dxf.flags;layer.dxf.plot=original.dxf.get('plot',1)
ensure_layer('RECOVERY_TEXT_APPROX',7);doc.styles.new('RECOVERY_CN',dxfattribs={'font':'msyh.ttc'})
for q in proxy_instances:
 x=custom[q['handle']];p=x['properties'];t=x['resolved_type'];parts=[]
 if p.get('Visible') is False:continue
 if t in ['TDbText','TDbSymbElevation']:parts=[p.get('Text','')]
 elif t=='TDbDrawingName':parts=[p.get('NameText',''),p.get('ScaleText','')]
 elif t=='TDbMText'and q['handle']in recovered:parts=[s['text']for s in recovered[q['handle']]['strings']]
 elif t=='TDbSymbMultiLeader':parts=[p.get('UpText',''),p.get('DownText','')]
 if not any(parts):continue
 content='\n'.join(str(s)for s in parts if s).replace('\r\n','\n')
 # Text is deliberately put on a separate approximate-layout layer.
 b=q['bbox'];height=(b[4]-b[1])/max(1,len(content.split('\n')))*.75
 try:height=float(p.get('Height',p.get('NameHeight',p.get('TextHeight',3.5))))*float(p.get('Scale',100))
 except Exception:pass
 height=max(60,min(height,900));width=max(b[3]-b[0],height*2)
 mt=ms.add_mtext(content.replace('\n','\\P'),dxfattribs={'layer':'RECOVERY_TEXT_APPROX','style':'RECOVERY_CN','char_height':height,'width':width,'insert':(b[0],b[4]),'attachment_point':1})
 # Multiple fragments and text metrics were not persisted by the extractor;
 # do not claim the reconstructed text has native insertion/alignment accuracy.
 text_samples.append(dict(q,text=content,height=height,status='内容已读取；字形、位置与换行重排，未还原原生排版'))
# Mark unresolved parent locations, not every missing hatch edge.
badgroups={}
for f in failures:
 bb=f.get('bbox')
 if not within(bb):continue
 key=f['path'].split('/#')[0]
 g=badgroups.setdefault(key,{'path':key,'bbox':bb,'count':0,'classes':set()});g['count']+=1;g['classes'].add(f.get('leafClass',f.get('originClass',f['stage'])))
for q in proxy_instances:
 if q['type']in ['TDbDimension2','TDbAxisLabelSet']:
  key=q['path'];g=badgroups.setdefault(key,{'path':key,'bbox':q['bbox'],'count':0,'classes':set()});g['classes'].add(q['type']);g['count']+=1
ensure_layer('RECOVERY_MISSING',1);ensure_layer('RECOVERY_NOTES',7)
markers=[]
for i,(key,g)in enumerate(badgroups.items(),1):
 g['id']='F'+str(i).zfill(3);g['classes']=sorted(g['classes']);b=g['bbox'];x=(b[0]+b[3])/2;y=(b[1]+b[4])/2
 # Keep a separate switchable marker layer, no substitute wall/window boxes.
 ms.add_circle((x,y),100,dxfattribs={'layer':'RECOVERY_MISSING'});ms.add_text(g['id'],dxfattribs={'layer':'RECOVERY_MISSING','style':'RECOVERY_CN','height':140,'insert':(x+120,y+120)});markers.append({'x':x,'y':y,'id':g['id'],'path':key})
doc.header['$INSUNITS']=4;doc.set_modelspace_vport(67000,center=(312200,44200))
notice=['P02 一层平面 - 离线部分恢复（未经原图对照验收）','黑色：原生几何或可唯一确定的线/圆；没有按墙/门窗对象包围框补画。','文字：内容已读取，位置/换行重排；见 RECOVERY_TEXT_APPROX 图层。','红色F：尚有未恢复图形，见缺项清单；可关闭 RECOVERY_MISSING 图层。','原始毫米排版坐标保留。当前恢复不完整；不能作为设计或施工依据。']
for i,s in enumerate(notice):ms.add_text(s,dxfattribs={'layer':'RECOVERY_NOTES','style':'RECOVERY_CN','height':300,'insert':(366000,74000-i*600)})
target=O/'P02_二维部分恢复_含缺项.dxf';doc.saveas(target);rd=ezdxf.readfile(target);audit=rd.audit();initial_fixes=len(audit.fixes)
if audit.fixes:rd.saveas(target);rd=ezdxf.readfile(target);audit=rd.audit()
summary={'mode':'offline_only_after_user_stopped_CAD_operations','source_frame':list(limits),'entity_counts':dict(collections.Counter(e.dxftype()for e in rd.modelspace())),'recovery_methods':dict(collections.Counter(r['method']for r in records)),'affine_groups_verified':len(fits),'text_instances_relaid_out':len(text_samples),'unrecovered_records':len(failures),'unrecovered_parent_locations':len(badgroups),'markers':markers,'audit_errors':len(audit.errors),'audit_fixes':len(audit.fixes),'initial_audit_fixes':initial_fixes,'proxies_in_output':len(rd.modelspace().query('ACAD_PROXY_ENTITY')),'cad2025_open_validation':'未执行：用户要求停止CAD操作','complete_restoration':False}
for name,v in [('recovery_summary.json',summary),('P02_恢复缺项.json',list(badgroups.values())),('unrecovered_records.json',failures),('recovered_entities.json',records),('text_layout_limits.json',text_samples)]: (O/name).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items()if k!='markers'},ensure_ascii=False,indent=2))
