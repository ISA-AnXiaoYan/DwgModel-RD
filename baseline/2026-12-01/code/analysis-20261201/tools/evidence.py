import json,pathlib,collections,re,sys
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
root=pathlib.Path(__file__).resolve().parents[1]
d=json.loads((root/'t3.json').read_text(encoding='utf-8'));es=d['entities'];ms=[e for e in es if e['block']=='*Model_Space']
for key in ['t3','original']:
 s=json.loads((root/(key+'-summary.json')).read_text(encoding='utf-8'))
 print('SUMMARY',key,{k:v for k,v in s.items() if k not in ['model_layers','inserts']})
print('LAYERS',len(d['layers']),'BLOCKS',len(d['blocks']))
print('TITLES',[(e['handle'],e['text']) for e in ms if e['layer']=='TITLE-TEXT'])
print('PROJECT',[(e['handle'],e['block'],e['text']) for e in es if 'text' in e and re.search(r'仁寿|养老|层高表|结构总|设计总|工程概况|基础设计|抗震设防|剪力墙结构|框架结构|结构体系|C[23456]0',e['text'])][:65])
print('ELEVATION TEXTS',[(e['handle'],e['text'],e.get('pos')) for e in ms if 'text' in e and e['layer'] in ['层高表','BG_标高','DIM_ELEV']][:85])
print('TITLEBLOCKS',[(e['handle'],e.get('ref'),e.get('pos'),e.get('bbox')) for e in ms if e.get('ref','').startswith('yct')])
print('LARGE TEXTS',[(e['handle'],e['text']) for e in ms if e.get('height',0)>=700 and not e['text'].startswith('1:')])
print('ZMAX',max(abs(v) for e in ms if 'bbox' in e for v in [e['bbox'][2],e['bbox'][5]]))
