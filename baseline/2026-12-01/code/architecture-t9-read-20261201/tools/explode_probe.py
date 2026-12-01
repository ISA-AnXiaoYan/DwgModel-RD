import json,pathlib,sys,collections,win32com.client
sys.stdout.reconfigure(encoding='utf-8',errors='replace');R=pathlib.Path(__file__).resolve().parents[1]
app=win32com.client.GetActiveObject('AutoCAD.Application.23.1');db=app.GetInterfaceObject('ObjectDBX.AxDbDocument.23');db.Open(str(R/'staging'/'architecture.dwg'))
d=json.loads((R/'native_inventory.json').read_text());seen=set();out=[]
for row in d['entities']:
 typ=row.get('original_class')
 if not typ or typ in seen:continue
 seen.add(typ);e=db.HandleToObject(row['handle']);r={'handle':row['handle'],'type':typ}
 try:
  ch=e.Explode();r['children_count']=len(ch);r['types']=dict(collections.Counter(x.ObjectName for x in ch));r['first']={}
  if ch:
   x=ch[0]
   for k in ['Coordinates','StartPoint','EndPoint','TextString','InsertionPoint','Height','Name','Closed','Normal']:
    try:
     v=getattr(x,k)
     if isinstance(v,(str,int,float,bool,list,tuple)):r['first'][k]=v
    except Exception:pass
 except Exception as ex:r['error']=str(ex)
 out.append(r);print(json.dumps(r,ensure_ascii=False),flush=True)
(R/'explode_probe.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
try:
 cfg=db.HandleToObject('11F03');print('DBCONFIG',cfg.ObjectName,str(cfg._oleobj_.GetTypeInfo().GetDocumentation(-1)))
except Exception as ex:print('DBCONFIG ERROR',ex)
