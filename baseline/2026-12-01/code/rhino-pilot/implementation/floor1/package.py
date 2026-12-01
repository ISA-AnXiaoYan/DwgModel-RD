from data import *
import shutil, hashlib, html,zipfile
from html.parser import HTMLParser
from urllib.parse import unquote
from collections import Counter,defaultdict
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
spec=read(out/'components.json');bs={b['id']:b for b in spec['bodies']};led=read(out/'candidate-ledger.json')
q=read(out/'qa/readback.json');Q=q['objects'];made=read(out/'logs/build.json');trace=read(out/'qa/source-trace.json')
assert made['saved'] and not made['errors'] and not made.get('fatal') and not q['failures'] and not q.get('fatal') and q['screens']
assert len(bs)==len(Q)==364 and all(o['passed'] for o in Q.values()) and all(q['locator_check'].values()) and len(set(o['guid'] for o in Q.values()))==len(Q)
assert all(v['passed'] for v in q['openings'].values()) and len(q['openings'])==12
assert all(v['same_geometry'] and v['same_volume'] and abs(v['z'][0]-3400)<.01 and abs(v['z'][1]-3500)<.01 for v in q['reference'].values()) and len(q['reference'])==4
baseline=read(out/'evidence/sources-before.json')
for row in baseline:
    p=pathlib.Path(row['Path']);row['after_sha256']=sha(p);row['read_only']=not(os.stat(p).st_mode&0o200);assert row['read_only'] and row['after_sha256']==row['Hash'].lower()
save(out/'evidence/sources-after.json',baseline)
assert sha(old/'P1-review/model.3dm')==spec['prior_hash']==read(old/'P1-review/qa/acceptance.json')['model_sha256']
prior=read(old/'P1-review/components.json')
save(out/'evidence/P1-reference-spec.json',dict(source_sha256=spec['prior_hash'],bodies=[b for b in prior['bodies'] if b['id'] in q['reference']],zones=prior['zones'],opening_readback=read(old/'P1-review/qa/model-readback.json')['opening_checks']))
oldsrc=read(out/'evidence/P1-sources.json');used=read(out/'evidence/used-sources.json')
for b in bs.values():assert all(k in used and used[k] for k in b['refs']) and b['raw']==[txt(used[k]) for k in b['bars']]
R=read(out/'evidence/raw-text.json');assert all(hashlib.sha256(x['raw'].encode()).hexdigest()==x['sha256'] for x in R)
original=read(run/'02_evidence/native-original.json')
hatchproof={}
for source,rs in [('t3',rows),('original',original['rows'])]:
    hatchproof[source]=[dict(path=key(e),pattern=e['shape']['pattern'],bbox_wcs=e['bb']) for e in rs if 'A230/full' in e['groups'] and e['kind']=='Hatch' and e['shape'].get('pattern') in ['GRASS','STARS']]
save(out/'evidence/two-dwg-hatches.json',hatchproof)
# Current native line measurements against independently named axis intersections.
grid={}
for sid,top in {'A200':'2719','A20C':'271A','A230':'359','A234':'1CE6','A258':'88C4','1798':'FD5','A22C':'391'}.items():
    ox,oy=orig[sid];cc=[]
    for xh,yh,x,y in [('364','362',0,0),('36A','362',23400,0),('364','366',0,19400),('36A','366',23400,19400),('36B','367',31200,27200)]:
        rawx=idx[top+'/'+xh]['shape']['points'][0][0];rawy=idx[top+'/'+yh]['shape']['points'][0][1]
        cc.append(dict(refs=[top+'/'+xh,top+'/'+yh],dwg=[rawx,rawy],engineering=[x,y],residual=math.hypot(rawx-ox-x,rawy-oy-y)))
    grid[sid]=cc
assert max(p['residual'] for v in grid.values() for p in v)<1
save(out/'qa/axis-readback.json',grid)
issue=read(out/'issues.json')
for o in q['overlaps']:
    msg='交集计算待查' if 'mm3' not in o else f"相交毛体积 {o['mm3']/1e9:.6f} m³；独立构件保留净边或支座搭接，复核接合与扣量。"
    issue.append(dict(id=' / '.join(o['ids']),code='接合复核',description=msg))
for k,desc in [('BASEMENT','基础图含“详地下室”及 4# 参考块。仅纳入 1# 有明确轮廓和楼层关系的对象，外部地下室和整片抗水板另需关联图。'),('DAMPER','一层图 1C4E 与阻尼器块 1C29 已保留。设备、节点及力学构造另需设计资料。'),('FACADE','出入口雨棚索引 C7F1、墙身大样内含钢结构雨棚，外围构造与建筑图衔接待核。'),('RAW','当前模型对象关联已核对的文字，未能确认宿主的配筋、原位标注仍可按句柄检索。图纸总说明／变更版次待补。'),('SOURCEFONT','本机 CAD 出图部分专用字体缺失。几何对照以原生线和实际剖切为据，文字按原始字符串复核。')]:
    issue.append(dict(id=k,code='资料与边界',description=desc))
save(out/'qa/review-issues.json',issue)
for e in led:
    k=e['id'];bodyids=[n for n,b in bs.items() if b.get('parent_id',n)==k]
    e['model_objects']=[{'id':n,'guid':Q[n]['guid']} for n in bodyids]
    e['locator_guid']=made['placeholders'].get(k)
    if bodyids: assert e['state'] not in ['PENDING','EXCLUDED']
    elif e['state']=='PENDING':assert e['locator_guid']
    else:assert e['state']=='EXCLUDED'
    e['result']='EXCLUDED' if e['state']=='EXCLUDED' else 'SUCCESS' if e['state']=='DRAWING' else 'PENDING'
save(out/'qa/candidate-results.json',led)
count=Counter(e['result'] for e in led);models=Counter(b['state'] for b in bs.values());loc=sum(e['state']=='PENDING' for e in led)
metrics=dict(story='1#楼完整一层审查范围',model_sha256=sha(out/'model.3dm'),cad='AutoCAD 2025 / 25.0.58',rhino='Rhino 8.9.24163.15301',
             candidates=dict(input=len(led),success=count['SUCCESS'],pending=count['PENDING'],excluded=count['EXCLUDED'],failed=0),
             model_breps=len(bs),based_on_drawings=models['DRAWING'],review_breps=len(bs)-models['DRAWING'],locator_only=loc,
             L02_reference_count=4,opening_checks=len(q['openings']),positive_intersection_pairs=len(q['overlaps']),
             source_spotchecks=len(trace),max_spotcheck_mm=max(x['max_mm'] for x in trace),crosschecked_axes=grid.keys().__len__(),
             max_volume_difference_ratio=max(abs(o['volume_mm3']/bs[k]['expected_mm3']-1) for k,o in Q.items()),raw_text_count=len(R),raw_unique_bound=len({ref for b in bs.values() for ref in b['bars']}),
             raw_rows_with_geometry_link=sum(r0['bound'] for r0 in R),original_spatial_exceptions=len(original['errors']),scope_status='一层审查件；问题表未关闭')
save(out/'qa/acceptance.json',metrics)
# Supplemental plot of identified open floor regions and the four separately
# retained L02 objects (different elevations and different source drawings).
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib import font_manager
font_manager.fontManager.addfont(r'C:\Windows\Fonts\msyh.ttc');plt.rcParams['font.family']='Microsoft YaHei';plt.rcParams['axes.unicode_minus']=False
fig,axs=plt.subplots(2,1,figsize=(12,9),layout='constrained')
for ax,sh in zip(axs,['A230','A22C']):
    gs=sh+('/full' if sh=='A230' else '/context')
    for e in sel(gs):
        if layer(e) not in ('S-WALL','S-BEAM-CONCRETE') or e['kind'] not in ('Polyline','Line'):continue
        p=pts(e,sh)
        if e['shape'].get('closed'):p=ring(p)
        if len(p)>1:ax.plot(*zip(*p),c='#a1abad',lw=.45)
    ax.set_aspect('equal');ax.grid(alpha=.15);ax.set_xlabel('X / mm');ax.set_ylabel('Y / mm')
for o in spec['openings']:
    p=o['points'];axs[0].add_patch(Polygon(p,fc='#f2c78b',ec='#a44d2e',lw=1));x,y=poly(p).inside;axs[0].text(x,y,o['id'].split('-')[-1],fontsize=7)
axs[0].set_title('一层 10 个源孔洞轮廓、2 个楼梯井 · 深色编号为源句柄末段')
for b in prior['bodies']:
    if b['id'] in q['reference']:
        axs[1].add_patch(Polygon(b['points'],fc='#ddb16e',ec='#946d36'));o=b['holes'][0];axs[1].add_patch(Polygon(o['points'],fc='white',ec='#9f4b31',lw=.8))
axs[1].set(xlim=(7200,23800),ylim=(4000,9700),title='二层 P1 对照 · 四块原件 3500 / 3400 mm · 框内为原有板边缺口')
fig.savefig(out/'compare/openings-reference.png',dpi=140);plt.close(fig)
def E(x):return html.escape(str(x))
def L(p,t):return f'<a href="{E(p)}">{E(t)}</a>'
def F(p,t):return f'<figure><a href="{E(p)}"><img src="{E(p)}" loading="lazy" alt="{E(t)}"></a><figcaption>{E(t)}</figcaption></figure>'
def T(head,rows0):return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+E(c)+'</th>' for c in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+E(c)+'</td>' for c in row)+'</tr>' for row in rows0)+'</tbody></table></div>'
styles='''*{box-sizing:border-box}body{margin:0;background:#eff3f2;color:#1d3436;font:16px/1.75 "Microsoft YaHei",sans-serif}main{max-width:1280px;margin:auto;padding:24px 32px 50px}header,section{border:1px solid #d9e2df;background:#fff;border-radius:10px;padding:22px 28px;margin-bottom:18px}header{border-top:6px solid #247572}h1{font-size:32px;line-height:1.4;margin:7px 0}h2{font-size:22px;margin:0 0 10px}h3{font-size:17px}p{margin:7px 0 14px}a{color:#03645e}nav,.links{display:flex;gap:9px 18px;flex-wrap:wrap;margin:12px 0 18px}.links a{padding:5px 12px;background:#e9f3f0;border-radius:5px;text-decoration:none}.note{padding:12px 16px;background:#fff3db;border-left:4px solid #bc8035}.two{display:grid;grid-template-columns:1fr 1.1fr;gap:12px}figure{margin:9px 0}img{max-width:100%;display:block;border:1px solid #d5ddda}figure img{width:100%;object-fit:contain}figcaption,small{font-size:13px;color:#526969}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;vertical-align:top;padding:7px 9px;border-bottom:1px solid #dce4e1}th{background:#eaf1ee}details{margin:12px 0}summary{cursor:pointer;font-weight:bold}code{overflow-wrap:anywhere}section:target{outline:2px solid #6eaf99}@media(max-width:760px){main{padding:10px}section,header{padding:16px}.two{grid-template-columns:1fr}h1{font-size:24px}}@media print{body{background:white}main{padding:0}nav{display:none}figure,tr{break-inside:avoid}}'''
def page(title,b):return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+E(title)+'</title><style>'+styles+'</style></head><body><main>'+b+'</main></body></html>'
def pair(view,overlay):return '<div class="two">'+F('sources/'+view+'.png','AutoCAD 2025 从冻结 DWG 副本出图，点击放大')+F('compare/'+overlay+'.png','上图为实体和定位轮廓，下图为同工程坐标的 DWG 原生线与重开模型投影')+'</div>'+L('sources/'+view+'.pdf','打开该窗的 CAD 矢量出图')
groups=defaultdict(list)
for j in issue:groups[j['code']].append(j)
body='<header><small>仁寿县普惠型养老项目（一期）／1#楼　·　2026-12-01</small><h1>完整一层 · Rhino 结构审查模型</h1><p>主轴网 58,400 × 27,200 mm。以一层结构平面 A230 为中心，包含一层梁板、基顶至一层支承、一层至二层墙柱、可归属的 1# 基础及 LT-1、LT-2 楼梯。</p><div class="links">'+L('model.3dm','打开 .3dm')+L('issues.html','审查问题表')+L('qa/candidate-results.json','候选与 GUID 对账')+'</div></header>'
body+='<nav>'+''.join(L('#'+a,b) for a,b in [('model','模型'),('deck','一层结构'),('beams','梁与配筋'),('support','竖向构件'),('base','基础'),('stairs','楼梯'),('holes','洞口与二层对照'),('qa','检验记录')])+'</nav>'
body+='<section id="model"><h2>打开模型后</h2>'+F('compare/overview.png','由最终 .3dm 重开后的实体生成。橙色为待复核几何。')+f'<p>本次实体 {len(bs)} 个，其中 {models["DRAWING"]} 个按当前图纸依据建形，{len(bs)-models["DRAWING"]} 个因标高、截面或编号归属待复核。另有 {loc} 个候选只保留定位。实体检查与设计疑义在台账中分别记录。</p><p>Rhino 单位为 mm，坐标原点是 1/A 轴交点、设计 ±0.000，对应绝对高程 406.600 m。图层 10、12、20、21、30、31 可分别显隐一层梁板、一层墙柱、两座楼梯、基础和基顶支承。90 为定位轮廓。选择对象可查构件 ID、源图哈希、块实例路径、顶底标高及配筋原文。</p>'
body+='<p class="note">二层 P1 的四块低板以原 Brep 保存在默认隐藏的 80 图层。板面 3500 mm、板底 3400 mm 和原有缺口已逐一与 P1 复核。一层同位置另据 A230 处理。一层 22 处 GRASS 与 DOTS 图例对应关系仍待确认，相关板件在默认层基准 −50 mm 定位显示，并进入待复核图层。</p></section>'
body+='<section id="deck"><h2>一层结构与板厚分区</h2><p>局部 STARS 区的板面按 405.300−406.600 = −1.300 m；普通板按一层图注、原位 h 值和封闭范围定厚。150 mm 局部范围与板区相交时按原生界线分段，截面数字冲突单列。叠合板按总厚度建模。</p>'+pair('L01','L01')+'<p>'+L('compare/deck.png','查看梁板轴测图')+'</p></section>'
body+='<section id="beams"><h2>一层梁平法与板配筋</h2><p>梁截面由 120 个梁名及引线候选与实际边线对应。多跨传递、双梁双标高、缺少净跨或宽度不符的构件分别标出。WKL2 标注 450×800，实绘斜边宽约 400 mm，保留定位轮廓。</p>'+pair('Beams','Beams')+pair('FloorRebar','Slabs')+'</section>'
body+='<section id="support"><h2>分别核对两段竖向构件</h2><p>基顶至一层使用 A200／A204；一层至二层使用 A20C／A208。异形墙柱采用闭合截面，边缘配筋区挂在对应混凝土构件上。缺地下室资料且无法确定起点的支承保留定位线。</p>'+pair('Below','Below')+pair('Above','Above')+'</section>'
body+='<section id="base"><h2>基础平面与相接支承</h2><p>1# 专用基础轮廓、标高和引线用于识别基础。板式基础优先采用局部基顶；适用图内默认值的对象在备注中写明。独基缺剖面、变标高大样及部分基础梁的顶标高问题分别列项。</p>'+pair('Footings','Footings')+'<p>'+L('compare/base.png','基础与下部支承轴测图')+'</p></section>'
body+='<section id="stairs"><h2>LT-1 与 LT-2 单项审查</h2><p>两座楼梯按详图平面定位，以原生剖面建立 −0.050→1.750→3.550 m 梯段及相接平台。一层入口与相应板件共用。楼梯独立分层，实际剖面与板厚文字存在差异的梯段保留待核。地下室其余楼梯段和二层以上重复梯段在本次一层范围以外。</p><div class="two">'+F('sources/LT1.png','LT-1 原 DWG 大样窗口')+F('sources/LT2.png','LT-2 原 DWG 大样窗口')+'</div><div class="two">'+F('compare/stairs.png','两座楼梯实际实体，保留其建筑位置')+F('compare/stair-plans.png','两座楼梯的模型平面投影')+'</div>'+L('sources/LT1.pdf','LT-1 原生矢量详图')+'　'+L('sources/LT2.pdf','LT-2 原生矢量详图')+'</section>'
body+='<section id="holes"><h2>一层开口与二层四块对照板</h2>'+F('compare/openings-reference.png','上下是不同楼层，编号对应各层各自的源图元。')+'<p>一层 10 条闭合孔轮廓与 2 个楼梯井分别登记。关联合理的板边开口由板净轮廓实际形成，整梁跨开口则在该处留空。Rhino 从孔内多个 XY 位置检验各楼板的上、中、下部，12 处均未检出封堵楼板。楼梯井内的梯段和平台按独立类别核对。</p><p>'+L('sources/L02-reference.pdf','二层结构图对照窗')+'　'+L('evidence/P1-reference-spec.json','四块原板、批准标高及开口依据')+'</p></section>'
body+='<section id="qa"><h2>剖切与读回</h2>'+F('compare/sections.png','从最终模型实际剖切。标准区及低区竖向放大，楼梯剖切按相同比例。')+T(['检查','结果'],[
 ('实体与体积',f'{len(Q)} 个本层范围 Brep 均有效、闭合、朝外且流形，体积逐件与剖面复算核对。另 4 个二层参考 Brep 与 P1 源件几何相同。'),
 ('定位与引用',f'7 个相关平面复核轴网。{len(trace)} 个实体的实剖轮廓或侧边执行针对性源图量测，所检部位最大差 {metrics["max_spotcheck_mm"]:.3f} mm。楼梯另做源剖面及踏步检查。'),
 ('候选守恒',f'{len(led)} = {count["SUCCESS"]} 个图据建模候选 + {count["PENDING"]} 个待核 + {count["EXCLUDED"]} 个明确排除。待核中 {loc} 个只有定位，其余已按可复核的形状展示。板厚分区后一个候选可对应多个实体。'),
 ('连接与重复',f'{len(q["overlaps"])} 对实体存在正体积交集，逐项记录双方 ID 与交集体积；构件使用独立毛体积。'),
 ('配筋',f'保留 {len(R)} 条所选视图的原生文字记录，含说明、编号和配筋。{metrics["raw_unique_bound"]} 条不同的原文记录已绑定到实体，读取后逐串核对；未分配的文字保留原图位置。'),
 ('源图','两份源 DWG 哈希与只读属性复核通过。AutoCAD 2025 原生出图可能因缺少专用字体漏显文字；原文和几何来源可按句柄回查。')
])+'<p>'+L('qa/acceptance.json','验收指标')+'　'+L('qa/readback.json','Rhino 读回、开口与接合记录')+'　'+L('qa/source-trace.json','源图量测')+'　'+L('compare/Rhino-overview.png','Rhino 实际打开截图')+'　'+L('evidence/raw-text.json','原文与哈希')+'</p></section>'
css='''*{box-sizing:border-box}body{margin:0;background:#eff3f2;color:#1d3436;font:16px/1.75 "Microsoft YaHei",sans-serif}main{max-width:1320px;margin:auto;padding:24px 30px 55px}header,section{border:1px solid #d8e2de;background:#fff;border-radius:9px;padding:22px 28px;margin-bottom:17px}header{border-top:6px solid #24746a}h1{font-size:31px;line-height:1.45;margin:6px 0}h2{font-size:22px;margin:0 0 10px}h3{font-size:17px}p{margin:8px 0 14px}a{color:#08685f}.links,nav{display:flex;gap:9px 18px;flex-wrap:wrap;margin:12px 0 18px}.links a{padding:5px 12px;background:#e9f3ef;border-radius:4px;text-decoration:none}.note{padding:12px 16px;background:#fff3db;border-left:4px solid #b97931}.two{display:grid;grid-template-columns:1fr 1.2fr;gap:12px}figure{margin:12px 0}img{width:100%;height:auto;display:block;border:1px solid #d5ddda}figcaption,small{color:#546b68;font-size:13px}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:8px 10px;text-align:left;vertical-align:top;border-bottom:1px solid #dce4df}th{background:#eaf2ed}code{overflow-wrap:anywhere}@media(max-width:790px){main{padding:10px}header,section{padding:16px}.two{grid-template-columns:1fr}h1{font-size:24px}}@media print{body{background:white}main{padding:0}nav,.links{display:none}tr,figure{break-inside:avoid}}'''
def page(title,body):return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+E(title)+'</title><style>'+css+'</style></head><body><main>'+body+'</main></body></html>'
(out/'index.html').write_text(page('1#楼完整一层 · 模型与原图审查',body),'utf-8')
issuebody='<header><small>仁寿县普惠型养老项目（一期）／1#楼</small><h1>一层模型问题表</h1><p>按问题类别列出候选 ID、已有事实和复核原因。可在 Rhino 对象名称和 UserText 中按 ID 定位。多条问题可能涉及同一个构件。</p>'+L('index.html','返回模型与原图对照')+'　'+L('qa/review-issues.json','完整问题 JSON')+'</header>'
issuebody+='<nav>'+''.join(L('#g'+str(i),f'{k}（{len(v)}）') for i,(k,v) in enumerate(groups.items()))+'</nav>'
for i,(k,items) in enumerate(groups.items()):
    issuebody+='<section id="g'+str(i)+'"><h2>'+E(k)+'</h2>'+T(['构件／证据 ID','状态与复核事项'],[(j['id'],j['description']) for j in items])+'</section>'
(out/'issues.html').write_text(page('一层问题表',issuebody),'utf-8')
# Full evidence behind the source-comparison and interactive layer claims.
shutil.copyfile(run/'02_evidence/native-original.json',out/'evidence/native-original.json')
for n in ['t3-console.json','original-console.json']:shutil.copyfile(run/'logs'/n,out/'logs'/n)
shutil.copyfile(run/'windows.json',out/'evidence/selection-windows.json')
class Check(HTMLParser):
    def handle_starttag(self,t,a):
        for k,v in a:
            if k in ('href','src') and not v.startswith('#'):assert (out/unquote(v.split('#')[0])).is_file(),v
for p in ['index.html','issues.html']:Check().feed((out/p).read_text('utf8'))
files=sorted(p for p in out.rglob('*') if p.is_file() and p.name!='manifest.json')
save(out/'manifest.json',{'model_sha256':metrics['model_sha256'],'files':{p.relative_to(out).as_posix():sha(p) for p in files}})
zp=run/'1号楼_完整一层_Rhino审查包.zip'
with zipfile.ZipFile(zp,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as f:
    for p in files+[out/'manifest.json']:f.write(p,p.relative_to(out).as_posix())
with zipfile.ZipFile(zp) as f:assert f.testzip() is None and hashlib.sha256(f.read('model.3dm')).hexdigest()==metrics['model_sha256']
print(json.dumps(metrics,ensure_ascii=False,default=str));print(zp.stat().st_size)

