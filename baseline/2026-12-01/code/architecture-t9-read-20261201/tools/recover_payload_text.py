import pathlib,sys,json,re,collections
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
import ezdxf
from ezdxf.tools.binarydata import BitStream
R=pathlib.Path(__file__).resolve().parents[1];doc=ezdxf.readfile(R/'architecture.dxf');native=json.loads((R/'native_inventory.json').read_text())
allow=re.compile(r'^[\x09\x0a\x0d\x20-\x7e\u3000-\u303f\u3400-\u9fff\uff01-\uffef\u00b0\u00b1\u00b2\u00b3\u00d7\u00f7\u2010-\u203b\u2100-\u22ff]+$')
def segments(e):
 out=[];cur=bytearray()
 for t in e.acdb_proxy_entity:
  if isinstance(t.value,bytes):cur.extend(t.value)
  elif cur:out.append(bytes(cur));cur.clear()
 if cur:out.append(bytes(cur))
 return out
records=[]
for src in native['entities']:
 if src.get('original_class') not in ['TDbMText','TDbSheet','TDbText']:continue
 if src.get('original_class')=='TDbText' and src['handle'] not in ['5D4','6988','D3F4']:continue
 h=src['handle'];ss=segments(doc.entitydb[h]);found=[]
 for si,b in enumerate(ss[1:2],1):
  bs=BitStream(b)
  for idx in range(len(b)*8-20):
   bs.bit_index=idx
   try:
    n=bs.read_bit_short()
    if n<1 or n>10000 or bs.bit_index+n*16>len(b)*8:continue
    vals=bytes(bs.read_unsigned_byte() for _ in range(n*2));s=vals.decode('utf-16-le')
    if not allow.fullmatch(s) or not s.strip():continue
    if len(s)<3 and not s.isascii():continue
    if len(s)>5 and not re.search(r'[A-Za-z0-9\s，。；：、（）《》]',s):continue
    if not any(c.isascii() and c.isalnum() or '\u4e00'<=c<='\u9fff' for c in s):continue
    found.append({'segment':si,'start_bit':idx,'end_bit':bs.bit_index,'length_chars':n,'text':s})
   except (Exception,):pass
 # Keep non-overlapping candidates, prioritising longer strings. No cell mapping is inferred.
 keep=[]
 for z in sorted(found,key=lambda z:-z['length_chars']):
  if any(z['segment']==q['segment'] and z['start_bit']<q['end_bit'] and q['start_bit']<z['end_bit'] for q in keep):continue
  keep.append(z)
 keep.sort(key=lambda z:(z['segment'],z['start_bit']))
 records.append({'handle':h,'block':src['block'],'class':src['original_class'],'candidates':keep,'status':'BINARY_STRING_CANDIDATE_NOT_UI_VERIFIED'})
 print(h,src['original_class'],'strings',len(keep),'sample',repr(max(keep,key=lambda z:len(z['text']))['text'][:110]) if keep else '',flush=True)
(R/'payload_text_candidates.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
