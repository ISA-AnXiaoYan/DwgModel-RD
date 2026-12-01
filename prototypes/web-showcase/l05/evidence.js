(() => {
  "use strict";
  const rootURL = new URL(".", document.currentScript.src);
  const catalogs = new Map();
  const mounted = new Set();
  const getFirst = (obj, names) => names.map(key => obj?.[key]).find(v => v !== undefined && v !== null && v !== "");
  const modelHash = v => String(getFirst(v, ["modelSha256","model_sha256","sha256"]) || "").toLowerCase();
  const runId = v => String(getFirst(v, ["runId","run_id"]) || "");
  function key(v) {
    const hash=modelHash(v);
    if(!v?.discipline || !v.stage || !runId(v)) return null;
    if(v.channel==="sealed"){
      if(!/^[0-9a-f]{64}$/.test(v.sealSha256)||(!/^[0-9a-f]{64}$/.test(hash)&&!(v.modelAbsent===true&&!hash)))return null;
      return ["sealed",v.discipline,v.stage,runId(v),v.sealSha256,hash||"no-model"].join("|");
    }
    const noModel=v.modelAbsent===true && !hash && /^[0-9a-f]{64}$/.test(v.contractSha256);
    const identity=noModel ? 'no-model:'+v.contractSha256 : [hash,v.contractSha256||v.revision||''].join(':');
    return noModel||/^[0-9a-f]{64}$/.test(hash)?[v.discipline,v.stage,runId(v),identity].join('|'):null;
  }
  function pretty(value) {
    return typeof value==="string" ? value : value==null ? "" : JSON.stringify(value,null,2);
  }
  function node(tag,cls,value) {
    const el=document.createElement(tag);
    if(cls)el.className=cls;
    if(value!==undefined)el.textContent=pretty(value);
    return el;
  }
  function button(label,fn){
    const b=node("button","l5ev-btn",label);b.type="button";b.onclick=fn;return b;
  }
  function safeURL(path){
    if(typeof path!=="string" || !path || path.includes("\\") || /^(?:[a-z]+:|\/|#)/i.test(path))return null;
    const embedded = window.L05Portable.pictureURL(path);
    if (embedded) return embedded;
    try{
      const u=new URL(path,rootURL);
      return u.href.startsWith(rootURL.href)?u.href:null;
    }catch{return null;}
  }
  function link(label,href) {
    const url=safeURL(href);if(!url)return null;
    const a=node("a","l5ev-link",label);a.href=url;a.target="_blank";a.rel="noopener";return a;
  }
  const empty = text => node("p","l5ev-empty",text);
  function line(label,value) {
    if(value===null || value===undefined || value==="")return null;
    const dl=node("div","l5ev-line");dl.append(node("dt","",label),node("dd","",value));return dl;
  }
  function add(parent,...els){for(const e of els)if(e)parent.append(e);}
  const statusLabels={READ:"实读",DRAWING:"图据采用",DIRECT:"直接读取",INFERRED:"推测采用",ASSUMED:"暂取",PENDING:"待核",UNKNOWN:"未知",MISSING:"缺资料",EXCLUDED:"排除",FAILED:"失败",UNBOUND:"未归属",CONFLICT:"冲突"};
  const fieldLabels={rebar_raw:"配筋原文",raw_rebar:"配筋原文",reinforcement:"配筋",concrete_grade:"混凝土等级",concrete_grade_basis:"混凝土等级图据",concrete_grade_status:"混凝土等级状态",steel_grade:"钢筋牌号",category:"构件类别",component_id:"构件编号",candidate_id:"候选编号",floor_group:"楼层组别",material:"材料",material_source_refs:"材质来源",width:"宽度",width_mm:"宽度",thickness:"厚度",thickness_mm:"厚度",height:"高度",height_mm:"高度",top:"顶标高",bottom:"底标高",top_mm:"顶标高",bottom_mm:"底标高",source_refs:"来源引用",section:"截面",quantity:"工程量",raw:"图纸原文",host:"宿主",state:"建模状态",status:"取值状态",level:"楼层"};
  Object.assign(fieldLabels,{rebar_source_pairs:"配筋与原文句柄",applicable_part:"适用部位",plan_view:"平面图来源",category_view:"专业图来源",reinforcement_scope:"配筋适用范围",quantity_basis:"计量依据",floor:"楼层",steel_symbol_map:"钢筋符号释义",plan_projection:"平面投影",section_width_mm:"截面宽度",section_height_mm:"截面高度",beam_name:"梁编号",slab_type:"楼板类型",designation:"图注编号",z_bottom:"底标高",z_top:"顶标高",z_bottom_mm:"底标高",z_top_mm:"顶标高",concrete:"混凝土",rebar:"钢筋",rebar_symbol_legend:"配筋符号图例",z_role:"标高用途",issue:"待核事项",spec:"关联规格记录"});
  function status(value){return statusLabels[value]||value;}
  function indexed(bundle) {
    const refs=new Map(),guids=new Map(),ids=new Map();
    function addMap(m,k,r){if(!m.has(k))m.set(k,[]);m.get(k).push(r);}
    for(const r of bundle.objects||[]){
      if(r.guid)addMap(guids,String(r.guid).toLowerCase(),r);
      if(r.id)addMap(ids,String(r.id),r);
    }
    for(const src of bundle.sources||[])if(src.id)refs.set(src.id,src);
    return {bundle,refs,guids,ids};
  }
  function register(bundle){
    const k=key(bundle);if(!k)return false;
    catalogs.set(k,indexed(bundle));
    for(const pane of mounted)pane.refresh();
    return true;
  }
  function findObject(cat,obj){
    if(!cat||!obj)return null;
    const guid=String(obj.guid||"").toLowerCase(),id=String(obj.id||"");
    if(guid){
      const byGuid=(cat.guids.get(guid)||[]).filter(x=>!id||!x.id||String(x.id).toLowerCase()===guid||String(x.id)===id);
      if(byGuid.length===1)return byGuid[0];
    }
    const byId=(cat.ids.get(id)||[]).filter(x=>!guid||!x.guid||String(x.guid).toLowerCase()===guid);
    return byId.length===1?byId[0]:null;
  }
  function sourceIds(rec){
    return Array.from(new Set([...(rec?.sources||[]),...(rec?.fields||[]).flatMap(f=>f.sources||[])])).filter(v=>typeof v==="string");
  }
  function mount(host,{batch,onPick,onSource}={}){
    let object=null,selectedIssue=null,paperHost=null,showList=false,focusSource=null,scope="crop";
    let query="",filter="",listOffset=0;
    host.classList.add("l5ev");
    const cat=()=>catalogs.get(key(batch));
    const rec=()=>selectedIssue||findObject(cat(),object);
    const records=()=>cat()?.bundle.issues||[];
    function references(parent,ids) {
      let more,stack;
      for(const [i,id] of (ids||[]).entries()){
        const ref=cat()?.refs.get(id),label=ref?.name||String(id);
        const b=button(label,()=>{focusSource=id;scope="crop";if(!paperHost)onSource?.();paintPaper();if(paperHost?.isConnected)paperHost.scrollIntoView({block:"nearest"});});
        b.title=ref ? [ref.file,ref.sheet,ref.handle].filter(Boolean).join(" · ") : "来源标识";
        if(!ref)b.disabled=true;
        if(i<6){parent.append(b);continue;}
        if(!more){more=node("details","l5ev-more");more.append(node("summary","","其余 "+(ids.length-6)+" 个来源"));stack=node("div","l5ev-refs");more.append(stack);parent.append(more);}
        stack.append(b);
      }
    }
    function evidenceCard(f) {
      const details=node("details","l5ev-field");
      details.dataset.fieldName=f.name||f.id||"";
      details.dataset.fieldKind=f.kind||"";
      const summary=node("summary","");
      summary.append(node("span","",fieldLabels[f.name]||f.name||f.id||"字段"),node("small","",status(f.status)||"状态未登记"));details.append(summary);
      const dl=node("dl","l5ev-dl");
      add(dl,line("原始字段名",fieldLabels[f.name]?f.name:null),line("图纸原文",f.raw),line("采用值",f.noAdoptedValue?"待逐件核定":f.value),line("单位",f.unit),line("解释",f.interpretation),line("适用范围",f.applicability),line("推导与依据",f.basis),line("所用参照",f.references?.length?f.references:null),line("备选值",f.alternatives),line("待核点",f.pending),line("运行记录",f.record));
      if(f.structureRefs?.length)add(dl,line("结构参照来源",f.structureRefs.join("\n")));
      details.append(dl);
      if(f.sources?.length){const refs=node("div","l5ev-refs");references(refs,f.sources);details.append(refs);}
      return details;
    }
    function rawAttributes(){
      const raw=Object.entries(object?.attributes||{}).filter(([,v])=>v!==undefined&&v!==null);
      if(!raw.length)return null;
      const details=node("details","l5ev-raw"),dl=node("dl","l5ev-dl");
      details.append(node("summary","",'模型对象原始字段 · '+raw.length));
      for(const [k,v] of raw)add(dl,line(k,v));details.append(dl);return details;
    }
    function paint() {
      host.replaceChildren();
      if(showList){
        const list=records();host.append(node("h3","l5ev-heading","独立记录"));
        if(!list.length){host.append(empty(cat()?"本批次未登记独立记录。":"当前版本尚未接入来源对账。"));return;}
        const tools=node("div","l5ev-search"),input=node("input",""),select=node("select","l5ev-picker"),count=node("output","l5ev-meta"),results=node("div","l5ev-results");
        input.type="search";input.placeholder="搜索编号、原因或来源";input.setAttribute("aria-label","搜索独立记录");input.value=query;
        select.setAttribute("aria-label","按记录状态筛选");const all=node("option","","全部状态");all.value="";select.append(all);
        for(const s of [...new Set(list.map(r=>r.status).filter(Boolean))].sort()){
          const op=node("option","",status(s));op.value=s;select.append(op);
        }
        select.value=filter;tools.append(input,select);host.append(tools,count,results);
        const indexed=list.map(r=>[r,[r.id,r.title,r.detail,pretty(r.needed),...(r.objectIds||[]),...(r.fields||[]).flatMap(f=>[f.record,pretty(f.references),f.basis]),...sourceIds(r).flatMap(id=>{const s=cat()?.refs.get(id);return [id,s?.name,s?.asset_id,s?.file,s?.sourceDWGName,s?.matchedPath,s?.pointer,s?.handle,s?.sheet,s?.sheetTitle];})].filter(Boolean).join(" ").toLowerCase()]);
        function render(){
          const words=query.trim().toLowerCase().split(/\s+/).filter(Boolean);const matches=indexed.filter(([r,s])=>(!filter||r.status===filter)&&words.every(w=>s.includes(w)));
          count.textContent=matches.length+" / "+list.length+" 项";results.replaceChildren();
          for(const [issue] of matches){
            const b=button(issue.title||issue.id,()=>{listOffset=results.scrollTop;showIssue(issue);});b.classList.add("l5ev-issue");b.prepend(node("small","",status(issue.status)||"待核"));results.append(b);
          }
          if(!matches.length)results.append(empty("当前条件没有匹配记录。"));results.scrollTop=listOffset;
        }
        input.oninput=()=>{query=input.value;listOffset=0;render();};select.onchange=()=>{filter=select.value;listOffset=0;render();};render();
        return;
      }
      const r=rec();
      if(!selectedIssue&&!object){host.append(empty("选择模型对象，查看实读字段、逐参数依据与图纸来源。"));return;}
      if(selectedIssue){
        host.append(button("返回记录",()=>{selectedIssue=null;showList=true;focusSource=null;scope="crop";refresh();}));
        host.append(node("h3","l5ev-heading",r.title||r.id),node("p","l5ev-meta",status(r.status)||"待核"));
        if(r.detail)host.append(node("p","l5ev-text",r.detail));
        if(r.needed)host.append(line("待补依据",r.needed));
        const ids=Array.isArray(r.objectIds)?r.objectIds:[];
        if(onPick&&ids.length>3){
          const picker=node("select","l5ev-picker");picker.setAttribute("aria-label","选择关联模型对象");
          let placeholder=node("option","","查看关联对象（"+ids.length+"）");placeholder.value="";picker.append(placeholder);
          for(const id of ids){const o=node("option","",cat()?.guids.get(String(id).toLowerCase())?.[0]?.id||id);o.value=id;picker.append(o);}
          picker.onchange=()=>{if(picker.value)onPick(picker.value);};host.append(picker);
        }else if(onPick)for(const id of ids){host.append(button("查看模型对象 "+(cat()?.guids.get(String(id).toLowerCase())?.[0]?.id||id),()=>onPick(id)));}
      }else{
        host.append(node("h3","l5ev-heading","属性依据"));
      }
      if(r?.fields?.length){
        const order=f=>f.kind==="parameter" && ["inferred","unknown"].includes(f.sourceStatus)?0:f.kind==="parameter"?1:fieldLabels[f.name]&&!["candidate_id","component_id","category","source_refs"].includes(f.name)?2:3;
        for(const f of [...r.fields].sort((a,b)=>order(a)-order(b)))host.append(evidenceCard(f));
      }
      else if(!selectedIssue) host.append(empty(cat()?"该对象尚无逐参数来源记录。":"尚未收到与本模型哈希一致的逐参数记录。"));
      if(sourceIds(r).length){
        const refs=node("div","l5ev-refs");references(refs,sourceIds(r));host.append(refs);
      }
      add(host,rawAttributes());
    }
    function paintPaper(){
      if(!paperHost)return;
      paperHost.replaceChildren();paperHost.classList.add("l5ev-paper");
      const r=rec(),catalog=cat();
      const ids=sourceIds(r);
      const visual=id=>Object.values(catalog?.refs.get(id)?.assets||{}).some(a=>safeURL(a.image)||safeURL(a.pdf));
      const firstVisual=(r?.sources||[]).find(id=>safeURL(catalog?.refs.get(id)?.assets?.sheet?.image))||(r?.sources||[]).find(visual)||ids.find(visual);
      const requested=focusSource&&ids.includes(focusSource)?focusSource:(firstVisual||ids[0]);
      const source=catalog?.refs.get(requested);
      if(!source){
        const reason=selectedIssue ? "该条记录来自本次封存或交付，未登记可独立定位的 DWG 图源。" : r ? "该对象尚无可打开的图源资料。" : object ? "该对象尚无同批次图源绑定。" : "选择对象或独立记录后可查看对应图源。";
        paperHost.append(empty(reason));return;
      }
      const head=node("div","l5ev-phead");head.append(node("h3","l5ev-heading",source.sheetTitle||source.name||source.id),node("small","l5ev-meta",[source.sourceDWGName||source.file,source.sheet&&"图号 "+source.sheet,source.handle&&"句柄 "+source.handle].filter(Boolean).join(" · ")));paperHost.append(head);
      if(ids.length>1){
        const select=node("select","l5ev-picker");select.setAttribute("aria-label","对象的图纸来源");
        for(const id of ids){const o=node("option","",catalog.refs.get(id)?.name||id);o.value=id;select.append(o);}
        select.value=requested;select.onchange=()=>{scope="crop";focusSource=select.value;paintPaper();};paperHost.append(select);
      }
      const assets=source.assets||{};
      const has=mode=>safeURL(assets[mode]?.image)||safeURL(assets[mode]?.pdf);
      const available=["crop","sheet","frame","linework","document","diagram"].filter(has);
      if(available.length&&!available.includes(scope))scope=available[0];
      const modes=node("div","l5ev-modes");
      for(const mode of available){
        const b=button(mode==="sheet"?"整张图纸":mode==="frame"?"整幅读取线稿":mode==="document"?"来源文档":mode==="diagram"?"专业线冲突定位图":mode==="linework"?"原生线稿":assets[mode]?.kind==="nativeLinework"?"DWG 读取线稿截窗":"原图截窗",()=>{scope=mode;paintPaper();});b.setAttribute("aria-pressed",String(scope===mode));modes.append(b);
      }
      if(available.length)paperHost.append(modes);
      const asset=assets[scope]||{},image=safeURL(asset.image);
      if(image){
        const viewport=node("div","l5ev-image"),img=node("img",""),controls=node("div","l5ev-zoom");
        viewport.tabIndex=0;viewport.setAttribute("aria-label","图纸图像，可拖动平移、滚轮缩放");
        const layer=node("div","l5ev-layer");img.draggable=false;img.alt=(source.name||"图纸")+(scope==="sheet"?"整张":"截窗");img.src=image;layer.append(img);viewport.append(layer);
        if(asset.mark?.points?.length && asset.width>0 && asset.height>0){
          const ns="http://www.w3.org/2000/svg", overlay=document.createElementNS(ns,"svg"),path=document.createElementNS(ns,"path");
          overlay.setAttribute("viewBox",asset.viewport?asset.viewport.join(" "):"0 0 "+asset.width+" "+asset.height);overlay.setAttribute("aria-hidden","true");
          if(asset.viewport){
            img.remove();
            const nested=document.createElementNS(ns,"svg"),pdfImage=document.createElementNS(ns,"image");
            ["x","y","width","height"].forEach((k,i)=>nested.setAttribute(k,asset.viewport[i]));nested.setAttribute("viewBox",asset.viewport.join(" "));nested.setAttribute("overflow","hidden");
            pdfImage.setAttribute("href",image);pdfImage.setAttribute("width",asset.width);pdfImage.setAttribute("height",asset.height);nested.append(pdfImage);overlay.append(nested);
          }
          const target=asset.mark,points=target.points;
          const geometry=target.kind==="point" ? "M"+(points[0][0]-9)+" "+points[0][1]+"h18M"+points[0][0]+" "+(points[0][1]-9)+"v18" : points.map(([x,y],i)=>(i?"L":"M")+x+" "+y).join(" ");
          path.setAttribute("d",geometry);path.setAttribute("fill","none");path.setAttribute("stroke","#bd4c15");path.setAttribute("stroke-linejoin","round");path.setAttribute("stroke-width","2.4");path.setAttribute("vector-effect","non-scaling-stroke");
          if(target.kind==="bbox")path.setAttribute("stroke-dasharray","5 3");
          overlay.append(path);layer.append(overlay);
        }
        const output=node("output","","1×");let zoom=1,tx=0,ty=0,drag=null;
        const draw=()=>{layer.style.transform='translate('+tx+'px,'+ty+'px) scale('+zoom+')';output.textContent=Number(zoom.toFixed(1))+'×';};
        function scale(f,dx=0,dy=0){
          const z=Math.min(32,Math.max(1,zoom*f));tx=dx-(dx-tx)*(z/zoom);ty=dy-(dy-ty)*(z/zoom);zoom=z;if(z===1){tx=0;ty=0;}draw();
        }
        viewport.onwheel=e=>{e.preventDefault();const box=viewport.getBoundingClientRect();scale(Math.exp(-Math.max(-120,Math.min(e.deltaY,120))*.003),e.clientX-box.left-box.width/2,e.clientY-box.top-box.height/2);};
        viewport.onpointerdown=e=>{if(e.button!==0)return;viewport.setPointerCapture(e.pointerId);drag=[e.pointerId,e.clientX,e.clientY];};
        viewport.onpointermove=e=>{if(!drag||drag[0]!==e.pointerId)return;tx+=e.clientX-drag[1];ty+=e.clientY-drag[2];drag=[drag[0],e.clientX,e.clientY];draw();};
        viewport.onpointerup=viewport.onpointercancel=()=>{drag=null;};
        viewport.onkeydown=e=>{if(!["=","+","-","Home"].includes(e.key))return;e.preventDefault();e.key==="Home"?scale(1/zoom):scale(e.key==="-"?1/1.6:1.6);};
        controls.append(button("−",()=>scale(1/1.6)),output,button("＋",()=>scale(1.6)),button("适应",()=>scale(1/zoom)));
        paperHost.append(viewport,controls);
      }else if(source.tableCells?.length){
        const table=node("table","l5ev-table");table.setAttribute("aria-label","原始表格单元格");
        const head=table.createTHead().insertRow();head.append(node("th","","原表列"),node("th","","单元格原文"));
        const body=table.createTBody();
        for(const c of source.tableCells){const row=body.insertRow();row.append(node("th","",c.span>1?c.col+"–"+(c.col+c.span-1):c.col),node("td","",c.text));}
        paperHost.append(table);
      }else if(source.tableStream?.length){
        const d=node("dl","l5ev-dl");
        source.tableStream.forEach(s=>add(d,line("位偏移 "+s.start_bit+"—"+s.end_bit,s.text)));
        paperHost.append(d);
      }else if(!available.length)paperHost.append(empty("已登记来源索引，尚未随本版本交付可浏览的图像。"));
      const note=node("p","l5ev-meta",scope==="frame"?"按原生图框范围汇集已读直线与直线段；天正代理符号、文字和打印线宽未完整呈现。":source.registrationNote||"本来源尚未提供可验证的构件落点。");
      paperHost.append(note);
      add(paperHost,link(scope==="sheet"||asset.kind==="printedWindow"?"打开整图 PDF":scope==="document"?"打开来源 PDF":"打开截窗 PDF",asset.pdf),link(source.tableCells?"单独打开原表摘录":"查看来源记录",source.evidence),link("打开原始 DOCX",source.sourceDocument));
      if(source.raw)paperHost.append(line("原图文字",source.raw));
      const trace=node("details","l5ev-raw"), fields=node("dl","l5ev-dl");
      trace.append(node("summary","","追溯信息"));
      add(fields,line("来源文件",source.file),line("源文件 SHA-256",source.asset_sha256),line("记录位置",source.pointer),line("原生句柄",source.native_handle),line("块实例路径",source.instancePath?.length?source.instancePath:null),line("已定位的完整实例",source.matchedPath),line("图纸标题",source.sheetTitle),line("图框句柄",source.frameHandle),line("矢量出图 SHA-256",source.paperSha256),line("原图 DWG SHA-256",source.sourceDWGSha256),line("线稿截窗世界坐标",source.wcsWindow),line("变换链",source.transformChain?.length?source.transformChain:null));
      trace.append(fields);paperHost.append(trace);
    }
    function refresh(){paint();paintPaper();}
    function showObject(value){object=value||null;selectedIssue=null;showList=false;focusSource=null;scope="crop";refresh();}
    function showIssue(value){
      selectedIssue=typeof value==="string"?records().find(r=>r.id===value):records().find(r=>r===value||r.id===value?.id);
      if(!selectedIssue)return false;
      object=null;showList=false;focusSource=null;scope="crop";refresh();return true;
    }
    function focusReference(reference) {
      const catalog=cat();
      const matches=sourceIds(rec()).filter(id=>{
        const source=catalog?.refs.get(id);
        return source && [id,source.handle,source.matchedPath].includes(reference);
      });
      if(matches.length!==1) return false;
      focusSource=matches[0]; scope="crop"; onSource?.(); paintPaper();
      return true;
    }
    const pane={showObject,showIssue,focusReference,showIssues(){object=null;selectedIssue=null;showList=true;refresh();},showPaper(target){paperHost=target||null;paintPaper();},records,refresh,
      destroy(){mounted.delete(pane);host.replaceChildren();host.classList.remove("l5ev");if(paperHost){paperHost.replaceChildren();paperHost.classList.remove("l5ev-paper");}}
    };
    mounted.add(pane);refresh();return pane;
  }
  function forObject(discipline,id,run){
    const matches=Array.from(catalogs.values()).filter(c=>c.bundle.discipline===discipline&&(!run||runId(c.bundle)===run));
    return matches.length===1?findObject(matches[0],{id}):null;
  }
  const pending=window.L05EvidencePackages||[];
  for(const bundle of pending)register(bundle);
  window.L05Evidence={mount,register,forObject,forDiscipline(d){return Array.from(catalogs.values()).filter(c=>c.bundle.discipline===d).map(c=>c.bundle);}};
})();
