import pathlib,sys,json,re,collections
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
import ezdxf
R=pathlib.Path(__file__).resolve().parents[1];d=ezdxf.readfile(R/'architecture.dxf')
out=[]
for h in ['C982','743C','E6B3','11AC','5D4','6871']:
 e=d.entitydb[h];tags=e.acdb_proxy_entity;segments=[];current=bytearray()
 for tag in tags:
  if isinstance(tag.value,bytes):current.extend(tag.value)
  elif current:segments.append(bytes(current));current=bytearray()
 if current:segments.append(bytes(current))
 obj={'handle':h,'tags':[(t.code,t.value.hex()[:50] if isinstance(t.value,bytes) else t.value) for t in tags if t.code!=310],'segments':[]}
 for i,b in enumerate(segments):
  (R/('payload-'+h+'-'+str(i)+'.bin')).write_bytes(b)
  u=b.decode('utf-16-le',errors='replace');a=b.decode('utf-8',errors='replace')
  obj['segments'].append({'length':len(b),'utf16':u,'utf8':a})
  print(h,i,'length',len(b),'UTF16',repr(u[:400]),'UTF8',repr(a[:150]))
 out.append(obj)
(R/'payload-probe.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
