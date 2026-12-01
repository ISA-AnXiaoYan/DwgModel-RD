"""Write the offline review pack only after model, metadata and source checks pass."""
import collections,hashlib,html,json,math,os,sys,zipfile
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote
run=Path(sys.argv[1]);root=run/'P1-review'
def get(p):return json.loads((root/p).read_text('utf-8-sig'))
def put(p,d):(root/p).write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def esc(s):return html.escape(str(s))
def link(p,t):return '<a href="'+esc(p)+'">'+esc(t)+'</a>'
qa=get('qa/model-readback.json');spec=get('components.json');br=get('logs/build-rhino.json');trace=get('qa/source-trace.json')
assert qa['saved_geometry_checks_ok'] and not qa.get('fatal') and br['saved'] and not br.get('fatal') and not br['errors'] and set(qa['screens'])=={'Rhino-all','Rhino-L02','Rhino-LT1'}
assert qa['units']=='Millimeters' and len(qa['objects'])==len(trace)==54 and len(qa['named_views'])==5
assert len(qa['opening_checks'])==4 and all(h['passed'] for h in qa['opening_checks'].values())
assert not get('qa/vertical-sections.json').get('error')
baseline=json.loads((run.parents[1]/'计划只读核查.json').read_text('utf-8-sig'))
for entry in baseline['source_and_baseline_checks']:assert sha(entry['file'])==entry['sha256'].lower()
hashes=get('evidence/hashes-before.json')
for row in hashes:
    row['after_sha256']=sha(row['Path'])
    row['still_read_only']=not(os.stat(row['Path']).st_mode & 0o200)
    assert row['after_sha256']==row['Hash'].lower() and row['still_read_only']
put('evidence/hashes-after.json',hashes)
issues=[
 ('Z-01','采用用户口径，保留复审','M-S-05、08、09、12；M-O-1～4','四处 h=100 板面 3500 mm、板底 3400 mm。两版 DWG 实例均为 GRASS，图例以 DOTS 表示 H−0.050，括号注记解释为梁顶。','本次按用户指示生成四个实体宿主和四个贯通缺口。正式标高可按设计答复逐项更新。','666/83F、841、843、845；F9C、F9D、F9F、FA1'),
 ('XY-01','局部边界复审','M-S-08 / M-O-2','841 填充两条边分别位于 X=13960、15510；梁墙净边为 X=13950、15500。','已采用梁墙净边，保留原填充位置及 10 mm 差值。','666/841；666/764、714 及相邻边'),
 ('OPEN-01','开口几何通过，建筑用途待核','M-O-1～4','按源闭合图形切除四个 400×500×100 mm 板边缺口。单孔为 0.020 m³。','图注 FA5 指部分烟道、排气孔详建施。保留用途和设计复核项。','666/80A、816、818、81A；FA5'),
 ('WKL2-W','截面待核，保留轮廓','Z-B-WKL2','WKL2(1) 标注 450×800；两条斜边的法向间距 400 mm。','明确设计宽度和定位边后生成该梁。','A5D6、A5D9；42D/622、626、629'),
 ('L9-Z','梁顶待核，保留轮廓','Z-B-L9','L9(1) 为 400×650，处在局部错层。已定位截面与支承边，尚缺这根梁与局部梁顶标高的明确对应。','核定梁顶。图中橙色轮廓所在 Z 仅作定位。','A5CE、A5D1；42D/626、627'),
 ('Z-BASE','竖向起点待核','Z-V-10F、Z-V-110','北侧两个 500×500 支承位于基础图的地下室关联区，柱顶、基顶与分段界面需逐根对应。','当前保留两条结构轮廓。补地下室关联图或起止标高后实建。','D4/10F、110；相关基础标注'),
 ('DJ01','基础截面待核','F2','已定位 2100×2100 mm、基顶 −5200 mm 和 DJ01,600 原文。独基竖向剖面、台阶或坡面未取得充分证据。','以单独橙色轮廓交付。KZ1 柱的 600×600 截面与起止标高有依据，已生成。','169D/16C6；10B1、10B2、780F；2716/10D'),
 ('LT-THICK','楼梯单项待核，已建实绘剖面','S-LT1-FLIGHT','AT2 平面标 h=160 mm。剖面踏步内角至斜板底线的法向距离约 150 mm，相差约 10 mm。','梯段保留实际剖面和原始厚度标注，独立待核图层。需核定采用的斜板厚度及量取定义。','7E2E、7A4C/7A54、798C、798D'),
 ('LT-XY','详图定位已采用，保留复审','S-LT1、O-HOST、O-EDGE','楼层端梁北边在结构平面 Y=13100 mm，梯详图约 Y=13089.79 mm。','按“定位详楼梯”采用梯详图位置，上端平台共用一个实体。','1C7E/1CA8；666/6C0、6C1；7977、7978'),
 ('O-LT1','井区可见，整井宿主待核','O-LT1','在 Z=3490 mm 的井区检查点无实体。上端平台、相接边梁、中间平台和梯段已建立。','选区内未证实连续绕井的单一宿主板，井区范围保留在待核层；第五个洞口未计作已布尔切除。','666/832、7CBF、798C、798D'),
 ('JOINT-01','梁交叉重复体积已量测','M-B-11700 / M-B-I1；M-B-19500 / M-B-I2','重开模型中两处梁交叉各有 0.0275 m³ 交集。','保持独立梁的完整截面和 ID；各对象体积为毛体积。','qa/model-readback.json → overlaps'),
 ('REBAR-01','已保存原文，部分归属待核','试点各类别','对象内保存有依据的集中标注、部分原位／默认板筋、墙柱详表及梯板原文。其余提取文字按块实例在证据库可检索。','配筋引用仍区分默认、实配和未绑定文字。复审完整引线关联与缺失的总说明。','evidence/raw-text.json、object-sources.json'),
 ('DOC-01','资料缺口','错层区、基础、阻尼器接口、原图区','保留后浇带图元。一层板为成型整体几何；地下室做法、后浇施工阶段、阻尼器连接及变更有效性待补资料。CAD 出图日志提示本机缺部分专用字体。','原生出图用于几何对照，配筋、文字与尺寸以原串及证据位置复核。','1BE1/1BE4、1BE5；evidence/native.json；logs/plot2-out.txt')
]
put('issues.json',[dict(id=a,status=b,objects=c,evidence=d,handling=f,source=g) for a,b,c,d,f,g in issues])
P=json.loads((run/'03_spec/candidate-ledger.json').read_text('utf-8-sig'))
model_hash=sha(root/'model.3dm');B={x['id']:x for x in spec['bodies']};Q=qa['objects']
def owner_guids(k):
    return [dict(component=i,guid=Q[i]['guid']) for i,b in B.items() if b['owner']==k]
for item in P['physical']+P['openings']:
    cid=item['id'];item['stage']='P1';item['rhino_objects']=owner_guids(cid)
    if cid in spec['pending']:
        item.update(state='PENDING',reason=spec['pending'][cid]['reason'],geometry='定位曲线和问题标签')
    elif cid=='S-LT1':
        item.update(state='PENDING',reason='LT-THICK；已生成实绘梯段和中间平台，上端平台共用 O-HOST，厚度单项留审。',geometry='建模完成，语义待核',shared_upper_platform=Q['O-HOST']['guid'])
    elif cid in qa['opening_checks']:
        item.update(state='SUCCESS',geometry='宿主中的实际缺口',host_guid=Q[qa['opening_checks'][cid]['host']]['guid'],reason='用户口径 Z-01；实际截面及扣除体积通过')
    else:
        assert item['rhino_objects'];item.update(state='SUCCESS',reason='按本次试点规格通过几何读回；详见条目状态与问题表')
def tally(items):
    c=collections.Counter(x['state'] for x in items)
    return dict(input=len(items),**{k:c[k] for k in ['SUCCESS','EXCLUDED','FAILED','PENDING']})
P.update(version='P1-R1',physical_count=tally(P['physical']),opening_count=tally(P['openings']),model_sha256=model_hash)
put('candidate-ledger.json',P)
maxtrace=max(v['max_mm'] for v in trace);maxvol=max(abs(v['volume_mm3']/v['expected_volume_mm3']-1) for v in Q.values())
R=get('evidence/raw-text.json');native_strings={e['ref']:e for e in R}
for b in B.values():
    for v in b['rebar_raw']:
        assert native_strings[v['ref']]['raw']==v['raw'] and v['sha256']==hashlib.sha256(v['raw'].encode('utf-8')).hexdigest()
for i,row in enumerate(R):assert row['sha256']==hashlib.sha256(row['raw'].encode('utf-8')).hexdigest()
metrics=dict(model_sha256=model_hash,status='PARTIAL / 待用户审查',physical=P['physical_count'],openings=P['opening_count'],breps=len(Q),unique_guids=len({v['guid'] for v in Q.values()}),checked_source_traces=len(trace),max_selected_source_error_mm=maxtrace,max_relative_volume_error=maxvol,linked_raw_records=len({v['ref'] for b in B.values() for v in b['rebar_raw']}),archived_text_rows=len(R),authorised_scope='P0/P1 only',runtime='Rhino 8.9.24163.15301 / AutoCAD 25.0.58',manual_review_time='人工匹配与复核未单独计时；不外推全栋人日',geometry_algorithm='CAD 原生路径、闭环提取、试点逐项对应、RhinoCommon Brep 拉伸/布尔差、独立 Rhino GUI 重开核验',initial_run='首次模型构建因空属性及折线挤出拓扑问题未通过。保留首轮失败日志，修复后按同一候选清单重建。未将最终通过率解释为自动识别率。')
put('qa/acceptance.json',metrics)
assert metrics['unique_guids']==54 and P['physical_count']['PENDING']==6 and P['opening_count']['PENDING']==1
style='''*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f0f3f2;color:#203638;font:16px/1.75 "Microsoft YaHei","Segoe UI",sans-serif}main{max-width:1280px;margin:auto;padding:30px 35px 60px}header,section{background:white;border:1px solid #dce3e2;border-radius:12px;margin:0 0 18px;padding:24px 30px}h1{font-size:32px;line-height:1.45;margin:8px 0}h2{font-size:22px;margin:0 0 12px}h3{font-size:18px}small,figcaption{color:#526769}a{color:#006558}nav,.actions{display:flex;gap:16px;flex-wrap:wrap;margin:12px 0}.actions a{padding:7px 12px;background:#eaf3ef;border-radius:5px;text-decoration:none}.notice{padding:12px 16px;background:#fff5dd;border-left:3px solid #bd843c}.row{display:grid;grid-template-columns:1fr 1.25fr;gap:12px}.row img{width:100%;object-fit:contain}.large{width:100%;max-height:550px;object-fit:contain}figure{margin:12px 0}figure img{background:#f8f8f8;border:1px solid #d7dedc}figcaption{font-size:13px}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:8px 10px;vertical-align:top;border-bottom:1px solid #cad8d4;text-align:left}th{background:#e9f1ee}code{font:13px Consolas,monospace;overflow-wrap:anywhere}details{margin-top:18px}summary{cursor:pointer;font-weight:bold}tr:target{background:#fff0cf}p{margin:8px 0 14px}@media(max-width:780px){main{padding:10px}.row{grid-template-columns:1fr}header,section{padding:18px}h1{font-size:24px}}@media print{body{background:white}main{padding:0}nav,.actions{display:none}tr,figure{break-inside:avoid}}'''
def page(title,body):return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(title)+'</title><style>'+style+'</style></head><body><main>'+body+'</main></body></html>'
def table(head,body):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+esc(k)+'</th>' for k in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(k)+'</td>' for k in row)+'</tr>' for row in body)+'</tbody></table></div>'
def fig(path,cap,big=False):
    return '<figure><a href="'+path+'"><img '+('class="large" ' if big else '')+'src="'+path+'" alt="'+esc(cap)+'"></a><figcaption>'+esc(cap)+'</figcaption></figure>'
issue_body='<header><small>仁寿县普惠型养老项目（一期）／1#楼</small><h1>P1 问题表</h1><p>四块低板已按用户口径交付。下表列明实体、参考轮廓和待核依据。</p>'+link('index.html','回到样本对照')+'　'+link('issues.json','机器可读问题表')+'</header>'
for a,b,c,d,f,g in issues:issue_body+='<section id="'+a+'"><h2>'+esc(a)+'　'+esc(b)+'</h2><p><b>'+esc(c)+'</b></p><p>'+esc(d)+'</p><p>'+esc(f)+'</p><small>来源　'+esc(g)+'</small></section>'
(root/'issues.html').write_text(page('P1 问题表',issue_body),'utf-8')
body='<header><small>仁寿县普惠型养老项目（一期）／1#楼　·　2026-12-01</small><h1>P1 结构模型与原图对照</h1><p>二层 3–5／A–D 主样本，一层局部错层、基础及 LT-1 挑战样本。54 个 Rhino 实体已重开核验。四块低板执行用户指定标高，楼梯厚度与部分构件仍待复核。</p><div class="actions">'+link('model.3dm','打开 Rhino 模型')+link('issues.html','查看问题表')+link('candidate-ledger.json','查看候选台账')+'</div></header>'
body+='<nav>'+''.join(link('#'+i,t) for i,t in [('overview','模型'),('M','二层与开口'),('Z','一层错层'),('F','基础'),('LT','楼梯'),('qa','验收'),('objects','构件索引')])+'</nav>'
body+='<section id="overview"><h2>模型、单位与图层</h2>'+fig('compare/solids-overview.png','由最终 .3dm 重开后的 Brep 生成。各样本保留 1/A 工程坐标，构件之间的空白对应试点边界。',True)
body+='<p>单位 mm，设计 ±0.000 对应 406.600 m。Rhino 命名视图提供 L02-main、L01-local、Footings、LT-1 和 P1-overview。10_CHECKED 为依图生成的实体，11_USER_Z_REVIEW 中的四块板采用试点标高。楼梯在 20_STAIRS，90_PENDING 内为定位线和问题标签。选中实体可查 ID、源图哈希、句柄路径、顶底、配筋原文及审查状态。</p></section>'
def pair(source,overlay,caption):
    return '<div class="row">'+fig('sources/'+source+'.png','AutoCAD 2025 从 t3 DWG 副本按窗口出图。点击放大。')+fig('compare/'+overlay+'.png',caption)+'</div><small>'+link('sources/'+source+'.pdf','打开该窗口的 CAD 矢量出图')+'</small>'
body+='<section id="M"><h2>二层主区与四个板边开口</h2><p>9 段异形混凝土墙、20 个梁跨及 14 个板区。4 个 100 mm 板区采用 Z=3500／3400 mm，其余板区按对应图例及图注建模。橙色为用户指定标高的板。</p>'+pair('L02','L02-overlay','左侧为重开模型投影，右侧为同坐标 DWG 线与模型轮廓。')+'<p>'+link('sources/L02beam.pdf','二层梁平法原图窗口')+'　'+link('compare/solids-main.png','查看二层实体预览')+'</p><div class="row">'+fig('compare/openings.png','重开实体在 Z=3450 mm 的水平剖切。青点为孔内取样位置。')+fig('compare/opening-vertical.png','四处各取一条竖向剖面，剖切位置通过孔中心。')+'</div>'+table(['洞口','宿主','开口几何','扣除体积','贯通检查'],[[k,v['host'],'400 × 500 × 100 mm',f"{v['delta_mm3']/1e9:.3f} m³",f"{v['void_probes']}/{v['total_probes']} 孔内点为空，邻侧混凝土点为实"] for k,v in sorted(qa['opening_checks'].items())])+'<p>'+link('issues.html#Z-01','标高复审 Z-01')+'　'+link('issues.html#XY-01','841 填充与梁边相差 10 mm')+'</p></section>'
body+='<section id="Z"><h2>一层 5–6／F–H 局部错层</h2><p>两块板分别重建斜边，板顶 −1300 mm、板底 −1550 mm。405.300 m 的 STARS 区与 406.600 m 基准共同确定该高程。WKL1 和 WKL4 选区梁跨已生成。WKL2 和 L9 保留定位轮廓。</p>'+pair('L01','L01-overlay','橙色点线标示待核构件，实心部分为 Rhino 实体。')+'</section>'
body+='<section id="F"><h2>基础与基顶支承</h2><p>3/A 的 BPB14 尺寸 2000×3000×700 mm，基顶 −5200、底 −5900 mm，实体体积 4.200 m³，墙段由基顶接至一层。8/A 的 KZ1 柱已生成；DJ01 的 2100×2100 mm 基顶轮廓单列待核。</p>'+pair('F1','F1-overlay','3/A 基础与支承墙的读回投影。')+pair('F2','F2-overlay','8/A 已建 KZ1，DJ01 的点线仅表示有证据的平面轮廓。')+fig('compare/Z-F-sections.png','错层区与两处基础的 Rhino 实际剖面。虚线为源图标高，F2 只显示已生成的柱。',True)+'</section>'
body+='<section id="LT"><h2>LT-1 楼梯单项</h2><p>梯段按原生剖面 7A54 成型，1.750→3.550 m，水平投影 4160 mm、宽 1800 mm。中间平台与下挂边一并建模，上端平台在台账中与 O-HOST 共用一个 GUID。楼层端定位按“定位详楼梯”处理。</p><div class="notice">阶梯内角至实绘斜底线的法向距离约 150 mm，平面 AT2 标注 160 mm。模型保留实绘剖面，LT-THICK 待核。井区的完整宿主归属另见 O-LT1。</div>'+pair('LTplan','LTplan-overlay','LT-1 平面按 1、2、D、G 轴配准。')+pair('LTsection','LTsection-overlay','原图剖面与从最终实体切得的踏步线和斜底线。')+'<p>'+link('compare/solids-stair.png','楼梯实体预览')+'　'+link('compare/Rhino-LT1.png','Rhino 独立打开截图')+'　'+link('sources/L02stair.pdf','二层结构图楼梯井窗口')+'</p></section>'
body+='<section id="qa"><h2>验收记录</h2>'+table(['项目','实测结果'],[
 ('候选守恒','58 个物理候选 = 52 个成功 + 0 个明确排除 + 0 个失败 + 6 个待核。洞口单列 5 = 4 个成功 + 1 个待核。'),
 ('实体计数','54 个有效闭合、朝外的流形 Brep；GUID 与构件 ID 均唯一。待核的楼梯组已经生成梯段及中间平台，故实体数和通过候选数不同。'),
 ('图面检查',f'54 个实体各有源图量测检查，所选轮廓／侧边／剖面实测最大偏差 {maxtrace:.4f} mm。已采用的 10 mm 级图间差异按问题表单列。该数值适用于列明检查部位。'),
 ('毛体积与重叠',f'截面面积与长度独立复算，对应的最大相对体积差 {maxvol:.2e}。两处梁交叉分别重叠 0.0275 m³。'),
 ('配筋原文',f'{metrics["linked_raw_records"]} 条不同来源记录已绑定到实体，重开后逐串相等。另提供 {len(R)} 条含配筋或控制符的原生文字记录及其绑定状态，保留私有码点。'),
 ('源与读回','两份 DWG 执行前后 SHA-256 一致。AutoCAD 2025 原生出图因本机字体缺失有部分注记未显示，复核文字可按句柄读原串。Rhino 8 实际打开、平剖切和截屏通过。'),
 ('执行范围','样本按冻结候选逐项复核后生成；本次未单独计量人工校核工时，暂无全栋工作量或自动识别率实测值。')
])+'<p>'+link('qa/acceptance.json','验收指标')+'　'+link('qa/source-trace.json','54 项源图量测')+'　'+link('qa/model-readback.json','Rhino 重开记录')+'　'+link('evidence/hashes-after.json','源图哈希')+'　'+link('compare/Rhino-all.png','Rhino 窗口截图')+'</p></section>'
body+='<section id="objects"><h2>构件与证据索引</h2><p>可在浏览器中按构件 ID 搜索，再在 Rhino 对象属性中核对同名 ID。每条实例路径由外层块参照句柄起，至叶图元句柄止。源坐标和各级变换矩阵保存在原生证据文件中。</p>'+table(['构件 ID','类别','来源图签','主要实例／证据','Z 底／顶 mm','毛体积 m³'],[[k,b['category'],b['sheet'],'、'.join(b['refs'][:3]),f"{b['z_bottom']:.2f} / {b['z_top']:.2f}",f"{Q[k]['volume_mm3']/1e9:.4f}"] for k,b in B.items()])+'<p>'+link('components.json','逐对象规格与配筋')+'　'+link('evidence/object-sources.json','对象引用的源记录')+'　'+link('evidence/raw-text.json','原生文字库')+'　'+link('evidence/transforms.json','配准矩阵及检查点')+'　'+link('issues.html','问题表')+'</p></section>'
(root/'index.html').write_text(page('1#楼 P1 模型与原图对照',body),'utf-8')
class Links(HTMLParser):
    def handle_starttag(self,t,attrs):
        for k,v in attrs:
            if k in ('href','src') and not v.startswith('#'):
                path=unquote(v.split('#')[0]);assert (root/path).is_file(),v
for name in ['index.html','issues.html']:Links().feed((root/name).read_text('utf-8'))
files=sorted(p for p in root.rglob('*') if p.is_file() and p.name!='output-manifest.json')
put('output-manifest.json',{'model_sha256':model_hash,'files':{p.relative_to(root).as_posix():sha(p) for p in files}})
archive=run/'1号楼_P1_Rhino审查包.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files+[root/'output-manifest.json']:z.write(p,p.relative_to(root).as_posix())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and hashlib.sha256(z.read('model.3dm')).hexdigest()==model_hash
print(json.dumps(metrics,ensure_ascii=False));print(archive,archive.stat().st_size)

