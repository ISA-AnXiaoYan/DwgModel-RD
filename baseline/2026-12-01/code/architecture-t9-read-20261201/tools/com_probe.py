import sys,json,pathlib,pythoncom,win32com.client
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
root=pathlib.Path(__file__).resolve().parents[1]
app=win32com.client.GetActiveObject('AutoCAD.Application.23.1')
print('APP',app.Version,app.FullName,flush=True)
print('DOCUMENTS',[(x.Name,x.ReadOnly) for x in app.Documents],flush=True)
db=app.GetInterfaceObject('ObjectDBX.AxDbDocument.23')
db.Open(str(root/'staging'/'architecture.dwg'))
print('DBX_MODEL_COUNT',db.ModelSpace.Count,flush=True)
sample=[];seen=set()
for i in range(db.ModelSpace.Count):
 e=db.ModelSpace.Item(i);typ=e.ObjectName
 if typ in seen:continue
 seen.add(typ);item={'handle':e.Handle,'type':typ,'layer':e.Layer};props=[]
 try:
  ti=e._oleobj_.GetTypeInfo();ta=ti.GetTypeAttr();item['typeattr']=str(ta)
  for j in range(ta.cFuncs):
   fd=ti.GetFuncDesc(j);names=ti.GetNames(fd[0]);props.append({'names':names,'funcdesc':str(fd)})
 except Exception as ex:item['typeinfo_error']=str(ex)
 item['properties']=props
 for name in ['TextString','Text','Contents','Width','Height','Length','Thickness','Area','Position','InsertionPoint','Elevation','Number','Name']:
  try:
   v=getattr(e,name)
   if isinstance(v,(str,int,float,bool,list,tuple)):item[name]=v
  except Exception:pass
 sample.append(item);print('SAMPLE',json.dumps({k:v for k,v in item.items() if k not in ['properties','typeattr']},ensure_ascii=False),flush=True)
 if len(seen)>=16:break
(root/'com_probe.json').write_text(json.dumps(sample,ensure_ascii=False,indent=2),encoding='utf-8')
