import json,pathlib,sys,time,collections,pythoncom,win32com.client
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
R=pathlib.Path(__file__).resolve().parents[1]
inventory=json.loads((R/'native_inventory.json').read_text())
app=win32com.client.GetActiveObject('AutoCAD.Application.23.1')
db=app.GetInterfaceObject('ObjectDBX.AxDbDocument.23');db.Open(str(R/'staging'/'architecture.dwg'))
cache={};schemas={};results=[];errors=[];skipped=[];started=time.time()
skip={'Application','Database','Document','Hyperlinks','TrueColor','ObjectID','OwnerID'}
def plain(v):
 if v is None or isinstance(v,(str,int,float,bool)):return v
 if isinstance(v,(tuple,list)):return [plain(x) for x in v]
 if isinstance(v,bytes):return {'binary_hex':v.hex()}
 return {'unexpanded_com_value':str(type(v))}
targets=[e for e in inventory['entities'] if e['type']=='ProxyEntity']
with (R/'tangent_properties.jsonl').open('w',encoding='utf-8') as f:
 for i,src in enumerate(targets):
  h=src['handle'];row={k:src[k] for k in ['handle','block','layer','original_class']};row['properties']={};row['property_errors']={}
  try:
   e=db.HandleToObject(h);typ=e.ObjectName;row['resolved_type']=typ
   if typ not in cache:
    ti=e._oleobj_.GetTypeInfo();props=[];methods=[]
    for j in range(ti.GetTypeAttr().cFuncs):
     fd=ti.GetFuncDesc(j);name=ti.GetNames(fd.memid)[0]
     if fd.invkind==pythoncom.DISPATCH_PROPERTYGET and not fd.args and name not in skip:props.append((name,fd.memid))
     elif fd.invkind==pythoncom.DISPATCH_METHOD:methods.append(name)
    cache[typ]=props;schemas[typ]={'property_getters':props,'methods_not_called':methods,'excluded_object_reference_getters':list(skip)}
   for name,mid in cache[typ]:
    try:row['properties'][name]=plain(e._oleobj_.Invoke(mid,0,pythoncom.DISPATCH_PROPERTYGET,True))
    except Exception as ex:row['property_errors'][name]=str(ex)
   try:row['bbox']=plain(e.GetBoundingBox())
   except Exception as ex:row['bbox_error']=str(ex)
  except Exception as ex:row['error']=str(ex)
  results.append(row);f.write(json.dumps(row,ensure_ascii=False)+'\n')
  if (i+1)%250==0:f.flush();print('read',i+1,'/',len(targets),'seconds',round(time.time()-started,1),flush=True)
(R/'tangent_schema.json').write_text(json.dumps(schemas,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'target_count':len(targets),'read_rows':len(results),'types':dict(collections.Counter(x.get('resolved_type','ERROR') for x in results)),'object_errors':sum('error' in x for x in results),'property_errors':sum(len(x['property_errors']) for x in results),'bbox_errors':sum('bbox_error' in x for x in results),'elapsed_seconds':round(time.time()-started,1),'environment':'AutoCAD 2020 + installed T20-Arch V10; independent ObjectDBX document; source copy opened; no save or mutation called'}
(R/'tangent_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False),flush=True)
