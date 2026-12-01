import pathlib,json,collections,sys,hashlib,logging,math
sys.stdout.reconfigure(encoding='utf-8',errors='replace');logging.getLogger('ezdxf').setLevel(logging.ERROR)
import ezdxf
from ezdxf import bbox
from ezdxf.math import Vec3
R=pathlib.Path(__file__).resolve().parents[1];O=R/'output';O.mkdir(exist_ok=True)
doc=ezdxf.readfile(R/'native_P02.dxf');ms=doc.modelspace();journal=json.loads((R/'native_recovery.json').read_text(encoding='utf-8'))
audit=doc.audit();base_counts=collections.Counter(e.dxftype() for e in ms)
failures=[x for x in journal if x['status']in ['EXPLODE_FAILED','COPY_FAILED','DEPTH_LIMIT']]
empty=[x for x in journal if x['status']=='EMPTY_EXPLODE']
issues=[]
for i,r in enumerate(failures+empty,1):
 r=dict(r);r['id']=('F' if i<=len(failures) else 'E')+str(i).zfill(3);r['severity']='无法恢复' if i<=len(failures) else '分解返回空，待核';issues.append(r)
doc.layers.new('RECOVERY_MISSING',dxfattribs={'color':1,'lineweight':35})
doc.layers.new('RECOVERY_EMPTY',dxfattribs={'color':30,'lineweight':25})
doc.layers.new('RECOVERY_NOTES',dxfattribs={'color':7})
doc.styles.new('RECOVERY_CN',dxfattribs={'font':'msyh.ttc'})
grouped={};unlocated=[]
for r in issues:
 b=r.get('bbox')
 if not b:unlocated.append(r['id']);continue
 x=(b[0]+b[3])/2;y=(b[1]+b[4])/2
 if not (259654<=x<=364755 and 11818<=y<=76554):continue
 key=(round(x/250),round(y/250),r['severity']);g=grouped.setdefault(key,{'x':x,'y':y,'ids':[],'status':r['severity']});g['ids'].append(r['id'])
for g in grouped.values():
 layer='RECOVERY_MISSING' if g['status']=='无法恢复' else 'RECOVERY_EMPTY';x=g['x'];y=g['y'];tag=g['ids'][0]+('+'+str(len(g['ids'])-1) if len(g['ids'])>1 else '')
 ms.add_circle((x,y),160,dxfattribs={'layer':layer});ms.add_line((x-110,y-110),(x+110,y+110),dxfattribs={'layer':layer});ms.add_line((x-110,y+110),(x+110,y-110),dxfattribs={'layer':layer});ms.add_text(tag,dxfattribs={'layer':layer,'height':180,'style':'RECOVERY_CN','insert':(x+180,y+180)})
notes=['P02 一层平面 - 原生二维恢复核查图','恢复方式：天正实体原生分解，保留实际线、弧、文字。','红色 F：恢复失败；橙色 E：分解返回空，需核对。',f'失败记录 {len(failures)}；空结果记录 {len(empty)}；标记位置 {len(grouped)}。','可关闭 RECOVERY_MISSING / RECOVERY_EMPTY 图层看纯恢复图。','原始排版坐标与毫米单位保留；未用定位框代替墙门窗图形。','文字保留原文、字高与位置；字体缺失及渲染替代详报告。','完整缺项及源路径见 P02_恢复缺项.json。']
for i,s in enumerate(notes):ms.add_text(s,dxfattribs={'layer':'RECOVERY_NOTES','height':450 if i==0 else 280,'style':'RECOVERY_CN','insert':(366500,74400-i*650)})
doc.header['$INSUNITS']=4
doc.set_modelspace_vport(68000,center=(314000,44200))
target=O/'P02_二维恢复_含缺项标记.dxf';doc.saveas(target)
# Validate reopening independently from the writer and keep the source evidence immutable.
check=ezdxf.readfile(target);a2=check.audit();summary={
 'source':'E:/00DWG/1#楼_t9.dwg','source_sha256':hashlib.sha256(pathlib.Path('E:/00DWG/1#楼_t9.dwg').read_bytes()).hexdigest().upper(),
 'native_output_counts':base_counts,'recovery_record_status':collections.Counter(x['status']for x in journal),'native_exploded_types':collections.Counter(x['originClass']for x in journal if x['status']=='EXPLODED'),
 'failure_count':len(failures),'empty_count':len(empty),'markers':list(grouped.values()),'unlocated_ids':unlocated,
 'failure_types':dict(collections.Counter(x.get('originClass')for x in failures)),'empty_types':dict(collections.Counter(x.get('originClass')for x in empty)),
 'input_audit_errors':len(audit.errors),'input_audit_fixes':len(audit.fixes),'final_audit_errors':len(a2.errors),'final_audit_fixes':len(a2.fixes),
 'proxies_in_final':len(check.modelspace().query('ACAD_PROXY_ENTITY')),
 'text_count':len(check.modelspace().query('TEXT MTEXT')),
 'source_frame':[259654.6509258228,11818.24454550739,364754.6509258228,76553.44007623364],
 'z_nonzero_records':sum(bool(x.get('bbox'))and(abs(x['bbox'][2])>1e-5 or abs(x['bbox'][5])>1e-5) for x in journal if x['status']=='EMITTED')}
for name,value in [('P02_恢复缺项.json',issues),('recovery_summary.json',summary)]: (O/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k not in ['markers','unlocated_ids']},ensure_ascii=False,indent=2));print('FINAL',target)
