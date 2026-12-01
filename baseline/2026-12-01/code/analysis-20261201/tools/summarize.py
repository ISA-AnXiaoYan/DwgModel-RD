import json,collections,pathlib,re,sys
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
root=pathlib.Path(__file__).resolve().parents[1]
for key in ['t3','original']:
 d=json.loads((root/(key+'.json')).read_text(encoding='utf-8'))
 ents=d['entities']; ms=[e for e in ents if e['block']=='*Model_Space']
 stats={k:v for k,v in d.items() if k not in ['entities','layers','blocks']}
 stats['model_count']=len(ms);stats['all_entities_count']=len(ents)
 stats['model_types']=collections.Counter(e['type'] for e in ms)
 stats['model_layers']=collections.Counter(e['layer'] for e in ms)
 stats['proxies']=collections.Counter(e.get('originalClass') for e in ents if e['type']=='ProxyEntity')
 stats['xrefs']=[b for b in d['blocks'] if b['xref']]
 stats['model_text_count']=sum('text' in e for e in ms)
 stats['inserts']=collections.Counter(e.get('ref') for e in ms if e['type']=='BlockReference')
 (root/(key+'-summary.json')).write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
 texts=[e for e in ents if 'text' in e]
 (root/(key+'-texts.json')).write_text(json.dumps(texts,ensure_ascii=False,indent=2),encoding='utf-8')
 print(key,json.dumps(stats,ensure_ascii=False))
 print('TITLE/N OTES')
 for e in texts:
  if (e['block']=='*Model_Space' and (e['layer']=='S-MBAN-TEXT' or re.search(r'结构类型|工程名称|项目名称|层高|H=|强度|结构体系',e['text']))):
   print(json.dumps({k:e[k] for k in ['handle','block','layer','text','pos','height'] if k in e},ensure_ascii=False))
