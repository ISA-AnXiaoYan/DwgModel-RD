import json,pathlib,sys,win32com.client
sys.stdout.reconfigure(encoding='utf-8',errors='replace');R=pathlib.Path(__file__).resolve().parents[1]
app=win32com.client.GetActiveObject('AutoCAD.Application.23.1');print('APP',app.FullName,flush=True)
db=app.GetInterfaceObject('ObjectDBX.AxDbDocument.23');db.Open(str(R/'staging'/'architecture.dwg'))
xs=[json.loads(l) for l in (R/'tangent_properties.jsonl').read_text(encoding='utf-8').splitlines()]
tables=[]
for x in xs:
 if x['resolved_type']!='TDbSheet':continue
 p=x['properties'];e=db.HandleToObject(x['handle']);rows=int(p['RowNum']);cols=int(p['ColNum']);cells=[];errors=[]
 for ri in range(1,rows+1):
  for ci in range(1,cols+1):
   try:
    e.CellRowIndex=ri;e.CellColIndex=ci
    cells.append({'row':ri,'col':ci,'text':e.CellText})
   except Exception as ex:errors.append({'row':ri,'col':ci,'error':str(ex)})
 tables.append({'handle':x['handle'],'block':x['block'],'title':p.get('Title'),'rows':rows,'columns':cols,'cells':cells,'errors':errors})
 print('TABLE',x['handle'],rows,cols,'cells',len(cells),'errors',len(errors),flush=True)
(R/'tangent_tables.json').write_text(json.dumps(tables,ensure_ascii=False,indent=2),encoding='utf-8')
