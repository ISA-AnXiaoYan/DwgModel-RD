import pathlib,json,sys,logging
sys.stdout.reconfigure(encoding='utf-8');logging.getLogger('ezdxf').setLevel(logging.ERROR)
import ezdxf
from ezdxf.math import Matrix44,Vec3
R=pathlib.Path(__file__).resolve().parents[1];out=R/'manual-review';out.mkdir(exist_ok=True)
doc=ezdxf.readfile(R/'architecture.dxf');custom={r['handle']:r for r in [json.loads(s) for s in (R/'tangent_properties.jsonl').read_text(encoding='utf-8').splitlines()]};frames=json.loads((R/'drawing_sheet_catalog.json').read_text(encoding='utf-8'))
focus={'11AC','743C','7444','E6B3','C982'};wanted={'TDbWall','TDbOpening','TDbGroupOpening','TDbRectStair'};instances=[];errors=[]
def sheetof(bb):
 x=(bb[0]+bb[3])/2;y=(bb[1]+bb[4])/2
 for s in frames:
  b=s['bbox']
  if b[0]<=x<=b[3] and b[1]<=y<=b[4]:
   ts=[t['text']for t in s['titles']];code=next((t for t in ts if len(t)==3 and t[0]in 'PDEU' and t[1:].isdigit()),s['frame_handle'])
   return {'code':code,'frame_handle':s['frame_handle'],'titles':ts}
 return None
def walk(entities,matrix,path,stack):
 for e in entities:
  h=e.dxf.get('handle','?');t=e.dxftype()
  if t=='INSERT':
   name=e.dxf.name
   if name in stack:errors.append({'handle':h,'cycle':name});continue
   try:walk(doc.blocks[name],Matrix44.chain(e.matrix44(),matrix),path+[h],stack+[name])
   except Exception as ex:errors.append({'handle':h,'error':str(ex)})
  elif h in custom and (h in focus or custom[h]['resolved_type']in wanted):
   c=custom[h]
   if not c.get('bbox'):continue
   lo,hi=c['bbox'];pts=[matrix.transform((x,y,z))for x in [lo[0],hi[0]] for y in [lo[1],hi[1]]for z in [lo[2],hi[2]]]
   bb=[min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts),max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)]
   instances.append({'source_handle':h,'block':c['block'],'type':c['resolved_type'],'path':path+[h],'world_bbox':bb,'source_bbox':c['bbox'],'sheet':sheetof(bb),'transform':list(matrix)})
walk(doc.modelspace(),Matrix44(),[],[])
(out/'object_locations.json').write_text(json.dumps({'instances':instances,'errors':errors},ensure_ascii=False,indent=2),encoding='utf-8')
for h in focus:print('FOCUS',h,[(x['path'],x['sheet'],[round(v,1)for v in x['world_bbox']])for x in instances if x['source_handle']==h])
for typ in wanted:
 rows=[x for x in instances if x['type']==typ and x['sheet'] and x['sheet']['code']=='P02']
 print('P02',typ,len(rows),[(x['source_handle'],custom[x['source_handle']]['properties'].get('Label'),[round(v,1)for v in x['world_bbox']])for x in rows[:8]])
print('TOTAL',len(instances),'errors',len(errors))
