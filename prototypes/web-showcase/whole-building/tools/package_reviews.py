"""Create a readable, offline review index from actual independent readback receipts."""
from pathlib import Path
import argparse
import hashlib
import html
import json
from html.parser import HTMLParser
from urllib.parse import urlencode

HERE=Path(__file__).resolve().parents[1]
LEVELS={"FOUNDATION":"基础","B01":"负一层","L01":"一层","L02":"二层","L03":"三层","L04":"四层","L05":"五层","RF":"屋面"}
NAMES={"structure":"结构","architecture":"建筑"}

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def esc(value):
    return html.escape(str(value))

def viewer(model,caption,guid=None):
    params={"discipline":model["discipline"],"unit":model["ownerUnit"],"version":model["key"]}
    if guid: params["object"]=guid
    return '<a href="index.html?'+esc(urlencode(params))+'">'+esc(caption)+'</a>'

class ReportText(HTMLParser):
    """Keep the audit author's text and tables; map original model links to matching viewer revisions."""
    def __init__(self,models):
        super().__init__(convert_charrefs=False)
        self.models=models;self.parts=[];self.in_body=False;self.skip=False;self.anchor=None
    def handle_starttag(self,tag,attrs):
        if tag=="body":self.in_body=True;return
        if not self.in_body:return
        if tag in ("script","style"):self.skip=True;return
        if self.skip:return
        attr=dict(attrs)
        if tag=="a":
            href=(attr.get("href") or "").replace("\\","/")
            model=next((m for m in self.models if str(m.get('modelFile','')).replace('\\','/')==href),None)
            if model:
                self.parts.append(viewer(model,'查看 '+model['runId']+' 模型'))
                self.anchor="model"
            else:
                self.parts.append('<span title="'+esc(href)+'">')
                self.anchor="text"
        elif tag in ("h1","h2","h3","h4","p","ul","ol","li","strong","em","code","pre","div","dl","dt","dd","details","summary","section","article","thead","tbody","tr","th","td","br","small"):
            self.parts.append('<'+tag+'>')
        elif tag=="table":self.parts.append('<div class="scroll"><table>')
    def handle_endtag(self,tag):
        if tag=="body":self.in_body=False;return
        if tag in ("script","style"):self.skip=False;return
        if not self.in_body or self.skip:return
        if tag=="a":
            if self.anchor=="text":self.parts.append('</span>')
            self.anchor=None
        elif tag=="table":self.parts.append('</table></div>')
        elif tag in ("h1","h2","h3","h4","p","ul","ol","li","strong","em","code","pre","div","dl","dt","dd","details","summary","section","article","thead","tbody","tr","th","td","small"):
            self.parts.append('</'+tag+'>')
    def handle_data(self,data):
        if self.in_body and not self.skip and self.anchor!="model":self.parts.append(esc(data))
    def handle_entityref(self,name):self.handle_data(html.unescape('&'+name+';'))
    def handle_charref(self,name):self.handle_data(html.unescape('&#'+name+';'))

def build(project):
    data=load(HERE/"data/index.json")
    models={m['sha256']:m for m in data['models']}
    rows=[];cases=[];sources={};reports=[];conclusions=[]
    def source(path):
        raw=path.read_bytes();sources[path.relative_to(project).as_posix()]=hashlib.sha256(raw).hexdigest()
        return json.loads(raw.decode("utf-8-sig"))
    for disc in NAMES:
        f=project/disc/"DELIVERY.json"
        if not f.exists():continue
        delivery=source(f)
        if disc=="architecture":
            for u in ("FOUNDATION","RF"):
                row=(delivery.get("units") or {}).get(u,{})
                if row.get("state") not in ("FAILED","BLOCKED"):continue
                cases.append((LEVELS[u]+" · 建筑无完整模型",row.get("reason","此范围未生成建筑主体模型。"),
                    '<a href="index.html?unit='+u+'&amp;discipline=architecture&amp;version=first">查首跑记录与图源</a>'))
        else:
            for row in delivery.get("units",[]):
                u=row.get("unit_id");m=models.get(row.get('model_sha256'))
                if not m or u not in ("FOUNDATION","B01","RF"):continue
                cases.append((LEVELS[u]+" · 结构专项交付",row.get("coverage") or row["state"],
                    viewer(m,'打开本版结构模型')+'　<a href="index.html?unit='+u+'&amp;discipline=structure&amp;version=first">对照首跑记录</a>'))
    for f in sorted((project/'review-structure/readbacks').glob('*/*/unit-audit.json')):
        r=source(f);m=models.get(r['model_sha256'])
        if not m:continue
        rows.append((r['unit'],'结构',viewer(m,m['runId']),f"{r['n_objects']} 个对象，{r['n_breps']} 个 Brep，{r['n_locators']} 个定位对象",r['model_sha256']))
        wrong=[x for x in r.get('grade_LL',[]) if x.get('mode')=='LL' and x.get('wrong_basis') is True]
        if wrong:
            e=wrong[0];cases.append((LEVELS.get(r['unit'],r['unit'])+' · 结构材料条文',
                f"独审记录中有 {len(wrong)} 个 LL 连梁的材料引用列待纠正。{e['id']}（{e['designation']}）读取等级 {e['grade']}，原字段来源包括 "+'、'.join(map(str,e.get('grade_sources',[])))+"。",
                viewer(m,'定位 '+e['id'],e['guid'])))
        if r['unit']=='L05':
            for s in r.get('slab_steel',[]):
                if s.get('ref') not in ('B7B6','B7AB'):continue
                targets=s.get('intersections_mm') or {}
                cuts='、'.join(f'{o} 内 {v:g} mm' for o,v in targets.items())
                hosts=s.get('hosts') or []
                actions=[viewer(m,'定位挂载板 '+o,o) for o in hosts]+[viewer(m,'定位布筋线经过的板 '+o,o) for o in targets if o not in hosts]
                cases.append(("五层 · 板筋 "+s['ref'],f"原文 {s.get('raw','')}。"+("模型挂到 "+'、'.join(hosts)+"。" if hosts else "模型没有挂载板。")+f"独立比对布筋线 {s.get('line_ref','')}，相交范围为 {cuts}。尺寸 {s.get('dimension_ref','')} 标注 {s.get('dimension_raw','')} mm。","　".join(actions)))
    arch_folder=project/'review-architecture'
    for f in sorted((arch_folder/'run-receipts').glob('*.json')):
        receipt=source(f); native=receipt.get('model_sha256')
        m=models.get(native)
        if native and not m:continue
        if not receipt.get('run_id') or not receipt.get('unit'):continue
        if m:detail=("实物已独立重开" if receipt.get("independent_geometry") else "尚无独立几何读回")+'，'+str(m['counts']['objects'])+' 个原生对象'
        else:detail="未产出模型；独立核对的过程状态为 "+str(receipt.get("producer_status","未知"))
        rows.append((receipt['unit'],'建筑',viewer(m,receipt['run_id']) if m else esc(receipt['run_id']),detail,native or '无模型'))
    for f in sorted((project/'review-structure/no-model').glob('*/*/facts.json')):
        failure=source(f)
        if failure.get('model_present') is False:
            rows.append((failure['unit'],'结构',esc(failure['attempt']),f"无模型；独立核对的运行回执记为 {failure['outcome']}。","无模型"))
    f=project/'review-architecture/standard-storeys.json'
    if f.exists():
        for group,family in source(f).get('evidence',{}).items():
            comp=(family.get('comparisons') or [{}])[0]; a=models.get(comp.get('sha_a')); b=models.get(comp.get('sha_b'))
            if a and b:
                cases.append(("标准层共图 · "+family['runs'][0]+" / "+family['runs'][1],
                    f"独立对齐 {comp['common_source_paths']} 条共同来源路径。两层相对基准相差 {comp['height_shift_mm']:g} mm，扣除标高差后有 {comp['same_relative_vertex_set_and_volume']} 个对象的顶点集合及体积一致。同一图源按物理楼层分别追踪。",
                    viewer(a,'查看 '+a['runId'])+'　'+viewer(b,'查看 '+b['runId'])))
    for m in (m for m in models.values() if m['discipline']=='architecture' and m.get('current')):
        unit=m['ownerUnit']
        measure=project/'review-architecture/geometry/runs'/unit/m['runId']/m['sha256'][:16]/'measurements.json'
        if not measure.exists():continue
        audited=source(measure)
        if audited["summary"].get("model_sha256")!=m["sha256"]:continue
        wanted='569E/5E02' if unit in ('L02','L03','L04') else '5E77/67AA' if unit=='L05' else None
        if not wanted:continue
        found=next((x for x in audited.get('measured_openings',[]) if wanted in x.get('source_paths',[]) and x.get('positive_hits')),None)
        if found:
            h=found['positive_hits'][0];volume=found.get('boolean_occupied_mm3')
            if volume is None or found.get('boolean_failures'):continue
            cases.append((LEVELS[unit]+' · 窗洞与邻墙',
                f"独立实体求交在源 {wanted} 的已建洞腔内测得 {volume/1e9:.6f} m³ 占体。"+("二、三、四层共用 P03 图族，按各层实物分别计影响。" if unit in ('L02','L03','L04') else ""),
                viewer(m,'定位洞口 '+found['opening_id'],found['opening_id'])+'　'+viewer(m,'定位相交墙 '+h['name'],h['guid'])))
    for discipline,label in NAMES.items():
        folder=project/('review-'+discipline)
        if (folder/'DELIVERY.json').is_file():
            delivery=source(folder/'DELIVERY.json')
            if discipline=='structure':
                finding=delivery.get('findings',{});instances=finding.get('steel_host_counts',{});unique=finding.get('steel_unique_source_counts',{})
                if 'WRONG_HOST' in instances and 'WRONG_HOST' in unique:
                    conclusions.append('结构独审在 '+str(instances['WRONG_HOST'])+' 次板筋楼层实例中确认错绑，涉及 '+str(unique['WRONG_HOST'])+' 个不同来源；另有 '+str(instances['MISSING_HOST'])+' 次漏绑，涉及 '+str(unique['MISSING_HOST'])+' 个不同来源。'+str(finding['LL_wrong_basis'])+' 件 LL 连梁的材料引用列有误，来自 '+str(len(finding['LL_families']))+' 个梁图族。工程师签认待完成。')
        primary=next((folder/name for name in ('REPORT.html','index.html','review.html','preview.html') if (folder/name).is_file()),None)
        if discipline=='structure' and not primary and (folder/'DELIVERY.json').is_file() and conclusions:
            route='review-structure.html'
            text=''.join('<p>'+esc(c)+'</p>' for c in conclusions)
            (HERE/route).write_text('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>结构独审交付摘要</title><link rel="stylesheet" href="review.css"></head><body><header><nav><a href="review.html">返回独立审查</a><a href="index.html?discipline=structure">查看结构模型</a></nav></header><main><h1>结构独审交付摘要</h1>'+text+'<p>本页根据审查方正式 DELIVERY.json 整理。逐单元读回及失败记录可在<a href="review.html">总表</a>查看。</p><p><a href="review.html#rebar-b7b6">核对 B7B6 的挂载与相邻板</a></p><footer>交付记录 SHA-256 '+sources[(folder/'DELIVERY.json').relative_to(project).as_posix()]+'</footer></main></body></html>',encoding='utf8')
            reports.append('<a href="'+route+'">结构独审交付摘要</a>')
        for source_doc,name,suffix in ((primary,'独立审查原文',''),(folder/'review-priorities.html','审查优先项','-priorities')):
            if not source_doc or not source_doc.is_file():continue
            raw=source_doc.read_bytes()
            sources[source_doc.relative_to(project).as_posix()]=hashlib.sha256(raw).hexdigest()
            parser=ReportText([m for m in models.values() if m['discipline']==discipline])
            parser.feed(source_doc.read_text(encoding='utf-8-sig'));parser.close()
            route='review-'+discipline+suffix+'.html'
            (HERE/route).write_text('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+label+name+'</title><link rel="stylesheet" href="review.css"></head><body><header><nav><a href="review.html">返回整栋独立审查</a><a href="index.html">整栋模型</a></nav></header><main>'+''.join(parser.parts)+'<footer>核查原文指纹 '+hashlib.sha256(raw).hexdigest()+'</footer></main></body></html>',encoding='utf8')
            reports.append('<a href="'+route+'">'+label+name+('（阶段版）' if source_doc.name=='preview.html' else '')+'</a>')
    table=''.join(f'<tr><th>{esc(LEVELS.get(unit,unit))}</th><td>{esc(disc)}</td><td>{run}</td><td>{esc(detail)}</td><td><code>{esc(h[:16])}</code></td></tr>' for unit,disc,run,detail,h in sorted(rows,key=lambda x:(list(LEVELS).index(x[0]) if x[0] in LEVELS else 99,x[1],x[2])))
    anchors={"基础 · 建筑无完整模型":"architecture-foundation","屋面 · 建筑无完整模型":"architecture-roof",
             "基础 · 结构专项交付":"structure-foundation","负一层 · 结构专项交付":"structure-basement","屋面 · 结构专项交付":"structure-roof",
             "五层 · 板筋 B7B6":"rebar-b7b6","五层 · 板筋 B7AB":"rebar-b7ab",
             "二层 · 窗洞与邻墙":"opening-l02","三层 · 窗洞与邻墙":"opening-l03","四层 · 窗洞与邻墙":"opening-l04","五层 · 窗洞与邻墙":"opening-l05"}
    findings=''.join('<section id="'+esc(anchors.get(title,'case-'+str(i+1)))+'"><h3>'+esc(title)+'</h3><p>'+esc(detail)+'</p><p>'+href+'</p></section>' for i,(title,detail,href) in enumerate(cases))
    doc='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><title>1# 楼整栋独立审查</title><link rel="stylesheet" href="review.css"></head><body><header><nav><a href="index.html">返回整栋模型台</a><a href="../index.html">成果主页</a></nav></header><main><p class="eyebrow">1# 楼 / 整栋实验</p><h1>独立审查</h1><p>逐版按模型指纹对应独立重开与无模型回执。实物重开和字段复查不代表工程师已签认。</p><h2>可定位的检查</h2>'''+(findings or '<p>待匹配独立核查实例。</p>')+'''<h2>已登记的读回与失败记录</h2><div class="scroll"><table><thead><tr><th>范围</th><th>专业</th><th>运行／版次</th><th>独立核对</th><th>模型指纹前缀</th></tr></thead><tbody>'''+table+'''</tbody></table></div><footer>如需与既有五层试点对照，可打开<a href="../l05/review.html">五层独立核查页</a>。该页使用单独的模型版本。</footer></main></body></html>'''
    doc=doc.replace('<h2>可定位的检查</h2>','<nav class="links">'+'　'.join(reports)+'</nav>'+''.join('<p>'+esc(x)+'</p>' for x in conclusions)+'<h2>可定位的检查</h2>')
    (HERE/'review.html').write_text(doc,encoding='utf8')
    (HERE/'review-sources.json').write_text(json.dumps({"rows":len(rows),"linkedCases":len(cases),"sourceSha256":sources,"engineeringAcceptance":False},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(len(rows),"receipt rows,",len(cases),"review cases")

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('project',type=Path);build(ap.parse_args().project.resolve())
