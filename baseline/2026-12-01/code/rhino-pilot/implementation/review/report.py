"""Assemble the P0 evidence package. Refuse publication on stale or changed inputs."""
import sys, json, hashlib, html, collections, os
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote
r=Path(sys.argv[1]); base=r.parents[1]; analysis=base.parent/'analysis-20261201'
def read(p):return json.loads((r/p).read_text('utf-8-sig'))
def write(p,d):(r/p).write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def e(s):return html.escape(str(s))
manifest=read('00_input/source-manifest.json')
for row in manifest:
    row['end_source_sha256']=sha(row['source'])
    row['end_copy_sha256']=sha(row['copy'])
    row['end_readonly']=not os.stat(row['source']).st_mode & 0o200
    assert row['end_readonly'] and row['end_source_sha256']==row['end_copy_sha256']==row['source_sha256'].lower()
write('00_input/source-manifest.json',manifest)
before=json.loads((base/'计划只读核查.json').read_text('utf-8-sig'))
for item in before['source_and_baseline_checks']:assert sha(item['file'])==item['sha256']
assert sha(base/'P0-P1试点计划_待审查.html')==before['plan_sha256']
smoke=read('01_p0/smoke/smoke-readback.json'); visual=read('01_p0/smoke/rhino-open.json')
assert smoke['passed'] and visual['phase']=='captured' and visual['count']==1
ledger=read('03_spec/candidate-ledger.json');zcheck=read('02_evidence/slab-elevation-check.json')
status=read('02_evidence/evidence.json')
tforms=read('01_p0/transforms.json')
env={'AutoCAD':{'exe':r'D:\cad2025\AutoCAD 2025\accoreconsole.exe','version':'25.0.58.0.0','result':'PASS for isolated native DWG read','receipts':[read('logs/t3-console.json'),read('logs/original-console.json')],'warnings':'缺少字体；原始文本按 DBText.TextString、MText.Contents 提取。首轮构建有三条引用版本警告，最终宿主加载与双源读取均成功。'},
     'Rhino':{'exe':r'C:\Program Files\Rhino 8\System\Rhino.exe','version':smoke['version'],'result':'PASS for synthetic booleans, serialization, headless readback and separate GUI file open','readback':smoke,'normal_open':visual,'startup_notes':['第一次隐藏启动因宏参数引号未正确传递，未得到回执；仅清理本任务 PID。','第二次隐藏启动取得有效实体与体积读回，视图截图未返回。','第三次专属 GUI 打开落盘文件并截取透视图，进程正常退出。']},
     'authorization_evidence':'当前 Windows 会话能完成所列产品操作。未读取账户、密钥或许可期限。',
     'dotnet':{'sdk':'9.0.314','target_pack':'8.0.27','target':'net8.0-windows/x64'},
     'source_hashes_ok':True,'initial_user_acad2020_pid':28328,'reused_project_head':'c7abcd6bee9c1709965a2022cd2f4598c6d56f53'}
for p in [env['AutoCAD']['exe'],r'D:\cad2025\AutoCAD 2025\AcDbMgd.dll',r'D:\cad2025\AutoCAD 2025\AcCoreMgd.dll',env['Rhino']['exe'],r'C:\Program Files\Rhino 8\System\RhinoCommon.dll']:
    env.setdefault('binary_sha256',{})[p]=sha(p)
write('01_p0/environment.json',env)
# Record authoring windows against the origins from measured native grid lines.
reg=read('01_p0/sheet-register.json')
search_boxes={'M':[6200,-1500,25100,12600],'OS':[-1000,9600,5200,20500],'Z':[21900,15000,32600,28300],'F1':[4600,-3300,11000,6000],'F2':[33000,-3000,38800,5400]}
absolute={'968E/detail':[1180000,264000,1229000,298000],'A208/detail':[550000,344000,656500,398500],'A204/detail':[550000,266000,656500,325000],
          'A22C/legend':[739000,347500,751500,354300],'A230/legend':[739000,270000,751500,277500],'A238/legend':[866000,347000,884000,356000],
          'A234/legend':[866000,269000,884000,279000],'A254/continuations':[1010000,354000,1079000,392000],'A258/Z-leaders':[1033500,297000,1051500,313000],
          '1798/notes':[340000,309000,379000,325000]}
for sh in reg:
    sid=sh['handle']
    sh['reading_windows_wcs_mm']={}
    for g in sh['native_selection_groups']:
        local=search_boxes.get(g.split('/')[1]); v=absolute.get(g)
        if v is None and local:
            x,y=tforms[sid]['origin'];v=[x+local[0],y+local[1],x+local[2],y+local[3]]
        if v is not None:sh['reading_windows_wcs_mm'][g]=v
    sh['window_policy']='检索窗口带邻接余量；建模范围按 scope.json 和实际完整构件归属。'
write('01_p0/sheet-register.json',reg)
issues=read('06_qa/issues.json')
accept={'P0':'HOLD_MAIN_SAMPLE_ELEVATION','P1':'NOT_STARTED','official_model_created':False,'resumption':'用户确认板面标高，或批准将四处板及其宿主关联开口保留待核后继续其他样本。','source_freeze':'PASS','cad_native_read':'PASS','rhino_boolean_readback':'PASS','rhino_real_open':'PASS','grid_registration':'PASS (9 plans + 1 detail plan)','candidate_inventory':'INITIAL_P0_FREEZE','counts':{'physical':ledger['physical_count'],'opening':ledger['opening_count']},'blocking_ids':['Z-01'],'local_exceptions':['XY-01','OPEN-01'],'P1_geometry_acceptance':'NOT_RUN'}
write('06_qa/acceptance.json',accept)
def link(p,name):return '<a href="'+p+'">'+e(name)+'</a>'
def table(headers,entries):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+e(i)+'</th>' for i in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+e(x)+'</td>' for x in row)+'</tr>' for row in entries)+'</tbody></table></div>'
style='''*{box-sizing:border-box}body{margin:0;background:#f3f5f4;color:#172f39;font:16px/1.8 "Microsoft YaHei",sans-serif}main{max-width:1130px;margin:auto;background:white;padding:32px 5vw 70px}h1,h2{line-height:1.45}h1{font-size:32px}h2{margin-top:34px;font-size:22px}a{color:#006560}img{display:block;width:100%;height:auto}figure{margin:18px 0}figcaption,small{color:#536772;font-size:14px}.note{background:#fff3d7;border-left:4px solid #ae6d12;padding:14px 20px}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;border:1px solid #d6e0df;padding:8px 12px;vertical-align:top}th{background:#edf5f3}summary{cursor:pointer}code{overflow-wrap:anywhere}li{margin:6px 0}'''
def page(title,body):return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+e(title)+'</title><style>'+style+'</style></head><body><main>'+body+'</main></body></html>'
zones=zcheck['zones']; rows=[[z['t3'],z['original'],z['thickness_ref'],z['opening'],z['host_candidate'],f"{z['max_bound_delta_mm']:.3f} mm"] for z in zones]
p='<small>仁寿县普惠型养老项目（一期）／1#楼　·　'+e(r.name)+'</small><h1>P0 实测记录与板面标高核定单</h1><p class="note"><b>P0 尚待一项主样本标高确认。</b> AutoCAD 2025 的原生读取、Rhino 8 的合成开孔及重开、主轴网配准均已通过。P1 正式模型待主样本标高处理方式确定后生成。</p>'
p+='<h2>需要核定的四处板</h2><p>二层 3–5／A–D 有 14 个由梁墙净边围定的板区候选。下图橙色四处均有 h=100 标注和闭合的 400 × 500 mm 孔洞图形。两版 DWG 中这四处填充均为 GRASS。二层结构图图例用 DOTS 表示 H−0.050，用“纤维材料”表示 H+0.950。三个平面引用同一梁块，不能把三次出现当作三条独立标高证据。</p>'
p+='<figure><a href="板区定位.png"><img src="板区定位.png" alt="四个板区与四个孔洞的原生几何定位"></a><figcaption>AutoCAD 2025 读取的二层梁墙轮廓、填充范围及孔边。颜色为复核标记。</figcaption></figure>'
p+=table(['t3 结构图路径','原版结构图路径','h=100 原文路径','洞口图元路径','宿主候选 ID','填充与净边最大差'],rows)
p+='<p>说明 F9C 给出未注板面标高 H，二层 H=3.550 m。F9D 将括号中的标高差限定为梁顶。F9F 与 FA1 是降 50 mm 图例，FD2 与 FD4 是升 950 mm 图例。板配筋图的 1E0C 要求板厚详结构平面。已查的标注不足以说明 GRASS 四处是否降板。选 3500 或 3550 mm 会同时改变板底、开口贯穿段及梁板接合。</p>'
p+='<p><b>可确认的处理方式</b>　给出四处板面的统一或逐处标高及依据。如果暂缺设计说明，可指定本次工程假设，或批准先将四处板及其四个洞口列为待核、继续其余样本。台账将区分设计原文、用户指定假设与几何验证结果。</p>'
p+='<details><summary>查看 841 板区的 10 mm 平面差异</summary><img src="841边界差异.png" alt="填充边与梁内侧相差 10 mm"><p>工程 X 方向两个填充边为 13960、15510 mm，结构净边为 13950、15500 mm，宽度相同。建议用梁墙净边定义实体，填充保留为标高证据。5 mm 为试点开发验收值；该项记录为图元间差异。</p></details>'
p+='<h2>环境与源图</h2>'+table(['检查','实测结果'],[
 ('AutoCAD 2025','25.0.58.0.0。独立 Core Console 加载 net8.0-windows/x64 插件，对 t3 与原版分别输出原生结果。两次退出码均为 0。'),
 ('t3／原版','主输入本次提取 9809 条选区、轴网或补充标注记录。对照输入 7905 条记录，另有 841 条实例访问无法取得空间范围，完整异常保留。'),
 ('Rhino 8','8.9.24163.15301。1000×800×300 mm 合成方体切除 200×100 mm 贯通孔，读回 233999999.99999997 mm³，检查点在孔内为空、在材料内为实，Brep 有效、闭合、朝外。'),
 ('独立打开','专属 Rhino GUI 打开落盘 smoke.3dm，返回 1 个 Brep，%%132、%%133 和私有码点逐字一致。'),
 ('源文件','两个 DWG 及两份隔离副本哈希逐一匹配。历史分析与已批准计划的内容哈希亦通过校验。'),
 ('范围','用户原 AutoCAD 2020 窗口未用于执行。Rhino 首次宏引号失败，重试后完成保存、读回及专属 GUI 打开。')
])+'<p>'+link('smoke/smoke.3dm','下载 Rhino 合成测试件')+'　'+link('smoke/smoke-view.png','查看 Rhino 实际打开截图')+'　'+link('environment.json','环境与进程记录')+'　'+link('../00_input/source-manifest.json','源与副本哈希')+'</p>'
p+='<h2>轴网与样本范围</h2><p>9 个平面通过 1/A、5/A、1/G 的定位，另用 5/G、6/H 及全轴网尺寸检查。LT-1 典型平面另以 1、2、D、G 轴核对。10 个视图的最大坐标残差小于 0.001 mm；反映 DWG 轴网的一致性。详图截面仍按其局部尺寸采用。模型采用 1/A、设计零点和毫米。</p>'
p+=table(['图／视图','原点 WCS X, Y（mm）','检查最大残差（mm）'],[[k,f"{v['origin'][0]:.3f}, {v['origin'][1]:.3f}",f"{v['max_mm']:.8f}"] for k,v in tforms.items()])
p+='<p>'+link('transforms.json','完整矩阵、控制点与独立检查点')+'　'+link('sheet-register.json','28 张图签和选区窗口')+'　'+link('levels-zones.json','楼层与局部标高依据')+'</p>'
p+='<h2>候选对账</h2><p>本次 P0 登记 58 个物理候选及 5 个洞口候选，均保留 PENDING。尚未生成的实体不会记为 SUCCESS。后续合并、拆分或排除须留下旧 ID 的去向。</p>'
groups=collections.Counter((v['sample'],v['category']) for v in ledger['physical'])
p+=table(['样本','物理候选类别','数量'],[[g,t,c] for (g,t),c in groups.items()])
p+='<p>基础 F1：BPB14 的原生轮廓 2000×3000 mm，F2：DJ01 为 2100×2100 mm。两处有局部基顶 −5.200 m 线索。一层错层区已定位两处 h=250 板及 405.300 m 证据。楼梯典型平面有 AT2,h=160mm、1800/14 与 320 mm 踏面间距，端部和平台需对应剖面。上述为候选核查结果。</p>'
p+='<p>'+link('../03_spec/candidate-ledger.json','逐项候选与完整轮廓')+'　'+link('../02_evidence/evidence.json','原生证据索引')+'　'+link('../02_evidence/slab-elevation-check.json','两版 DWG 的标高核对')+'　'+link('../06_qa/问题表.html','问题表')+'　'+link('../06_qa/acceptance.json','阶段验收记录')+'</p>'
(r/'01_p0/P0验收记录.html').write_text(page('P0 实测与板面标高核定单',p),'utf-8')
sub='<h1>试点问题表</h1>'+table(['问题','状态','影响与定位','处理'],[[i['id'],i['status'],i['scope'],i['decision']] for i in issues])+'<p>'+link('../01_p0/P0验收记录.html','查看主记录与定位图')+'</p>'
(r/'06_qa/问题表.html').write_text(page('试点问题表',sub),'utf-8')
class Links(HTMLParser):
    def handle_starttag(self,t,attrs):
        for k,v in attrs:
            if k in ['href','src']: assert (self.path.parent/unquote(v)).exists(),v
for path in [r/'01_p0/P0验收记录.html',r/'06_qa/问题表.html']:
    parser=Links();parser.path=path;parser.feed(path.read_text('utf-8'))
allfiles=[p for root in ['00_input','01_p0','02_evidence','03_spec','06_qa','logs'] for p in (r/root).rglob('*') if p.is_file() and p.name!='output-manifest.json']
write('06_qa/output-manifest.json',{str(p.relative_to(r)):sha(p) for p in allfiles})
print(accept)

