import pathlib,sys,json,hashlib
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
import ezdxf
from ezdxf.tools.binarydata import BitStream
R=pathlib.Path(__file__).resolve().parents[1];doc=ezdxf.readfile(R/'architecture.dxf')
native=json.loads((R/'native_inventory.json').read_text());com={x['handle']:x for x in [json.loads(l) for l in (R/'tangent_properties.jsonl').read_text(encoding='utf-8').splitlines()]}
def segments(e):
 out=[];cur=bytearray()
 for t in e.acdb_proxy_entity:
  if isinstance(t.value,bytes):cur.extend(t.value)
  elif cur:out.append(bytes(cur));cur.clear()
 if cur:out.append(bytes(cur))
 return out
out=[]
for src in native['entities']:
 if src.get('type')!='ProxyEntity':continue
 h=src['handle'];ss=segments(doc.entitydb[h]);b=ss[1];bs=BitStream(b);strings=[];err=None
 try:
  while bs.bit_index+2 <len(b)*8:
   start=bs.bit_index;n=bs.read_bit_short()
   if n<0 or bs.bit_index+n*16>len(b)*8:break
   value=bytes(bs.read_unsigned_byte() for _ in range(n*2)).decode('utf-16-le')
   strings.append({'start_bit':start,'end_bit':bs.bit_index,'length':n,'text':value})
 except Exception as ex:err=str(ex)
 header_ok=len(strings)>=3 and strings[0]['text']=='TDBXDATAMAP_BLOCK_BEGIN_' and strings[1]['text']=='TDBXDATAMAP_BLOCK_END_'
 body=strings[3:] if header_ok else []
 text_match=None
 if src['original_class']=='TDbText':text_match=bool(body) and body[0]['text']==com[h]['properties'].get('Text')
 rec={'handle':h,'class':src['original_class'],'block':src['block'],'header_valid':header_ok,'strings':body,'decoded_bits':bs.bit_index,'payload_bits':len(b)*8,'parse_tail_error':err,'com_text_match':text_match,'status':'DECODED_STRING_STREAM_NOT_FULL_PROPRIETARY_SCHEMA'}
 out.append(rec)
 if len(out)%1000==0:print('decoded',len(out),flush=True)
(R/'recovered_string_streams.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print('complete',len(out),'valid_headers',sum(x['header_valid'] for x in out),'text_matches',sum(x['com_text_match'] is True for x in out),'text_mismatches',sum(x['com_text_match'] is False for x in out))
