"""Package the web line's frozen native-geometry/field bundles without upstream working files."""
import argparse
import base64
import gzip
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

WRITTEN=set()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def save(path, raw):
    WRITTEN.add(path.resolve())
    path.parent.mkdir(parents=True,exist_ok=True)
    if isinstance(raw,str):
        raw=raw.encode("utf-8")
    if not path.exists() or path.read_bytes()!=raw:
        tmp=path.with_name(path.name+".publishing")
        tmp.write_bytes(raw)
        tmp.replace(path)


def emit(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":"))


def inside(root,relative):
    f=(root/relative).resolve()
    if not f.is_relative_to(root) or not f.is_file():
        raise ValueError("Missing or out-of-scope portable asset: "+relative)
    return f


def load_discipline(source,name):
    raw=inside(source,"data/"+name+".js").read_text(encoding="utf-8-sig")
    return json.loads(raw.split(f"B01Disciplines.{name} =",1)[1].strip().rstrip(";"))


def checked_payload(raw):
    match=re.search(rb'"([a-f0-9]{64})","([A-Za-z0-9+/=]+)"\);?\s*$', raw)
    if not match: raise ValueError("Unknown payload encoding")
    decoded=gzip.decompress(base64.b64decode(match[2]))
    if sha(decoded)!=match[1].decode():
        raise ValueError("Decoded evidence content hash mismatch")
    return json.loads(decoded)


def exact(text, old, new):
    if text.count(old)==1:
        return text.replace(old,new)
    # Final handoffs may be pretty-printed. Preserve the original file everywhere
    # except the single verified insertion point, including other string literals.
    tokens=re.findall(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[\w$]+|[^\s]''',old)
    pieces=[]
    for i,token in enumerate(tokens):
        if i and token==')' and tokens[i-1] not in ('(',',',';'):
            pieces.append(r',?\s*')
        pieces.append(re.escape(token))
    pattern=re.compile(r'\s*'.join(pieces))
    matches=list(pattern.finditer(text))
    if len(matches)!=1:raise ValueError("Web UI changed. Check the adapter for "+old[:90])
    hit=matches[0]
    return text[:hit.start()]+new+text[hit.end():]


def producer_selections(project,catalog):
    result={}
    for discipline,c in catalog.items():
        producer=project/discipline
        release=producer/"DELIVERY.json"
        if not release.is_file():continue
        raw=release.read_bytes()
        delivery=json.loads(raw.decode("utf-8-sig"))
        if discipline=="architecture":
            selected=delivery.get("selected_versions") or {}
            if not selected.get("path"):continue
            file=producer/selected["path"]
            selection=file.read_bytes()
            if sha(selection)!=selected["sha256"]:raise ValueError("Architecture selection identity mismatch")
            units=json.loads(selection.decode("utf-8-sig"))["models"]
            expected={u:m.get("sha256") for u,m in units.items() if m and m.get("sha256")}
        else:
            expected={r["unit_id"]:r["model_sha256"] for r in delivery.get("units",[]) if r.get("model_sha256")}
        actual={r.get("ownerUnit"):r["sha256"] for r in c.get("models",[]) if r.get("current") and r.get("classification") not in ("legacy_reference","reference")}
        federation=delivery.get("federation") or {}
        expected_federation=delivery.get("model_sha256") or (federation.get("model") or {}).get("sha256") or federation.get("sha256")
        shown_federation=(c.get("federatedModel") or {}).get("sha256")
        result[discipline]={"deliverySha256":sha(raw),"matched":bool(expected) and expected==actual and bool(expected_federation) and expected_federation==shown_federation,
                            "expected":expected,"displayed":actual,"expectedFederation":expected_federation,
                            "displayedFederation":shown_federation}
    return result


def package(source,target,check_final):
    source=source.resolve()
    if source==target or not (source/"building-data.js").is_file():
        raise ValueError("Select the shared whole-building web delivery")
    catalog={d:load_discipline(source,d) for d in ("structure","architecture")}
    official=json.loads(inside(source,"data/index.json").read_text(encoding="utf8"))
    models=[m for c in catalog.values() for m in c.get("models",[])]
    federated={}
    for c in catalog.values():
        candidates=[c.get("federatedModel")]+[r.get("entry") for r in c.get("federationVersions",[])]
        for record in candidates:
            if record and record.get("pack"):federated[record["key"]]=record
    keys=lambda rows:{(r["key"],r["sha256"],r.get("evidencePack")) for r in rows}
    synchronized=keys(official["models"])==keys(models)
    selections=producer_selections(source.parent,catalog)
    if check_final and (not synchronized or not (source/"DELIVERY.json").is_file()):
        raise ValueError("Official final index does not match the selected source catalogs")
    if check_final and (len(selections)!=2 or not all(p["matched"] for p in selections.values())):
        raise ValueError("Current building models differ from the two producer releases: "+emit(selections))
    assets=set()
    for m in [*models,*federated.values()]:
        original=Path(m["modelFile"])
        if not original.is_absolute():original=source/original
        if sha(original.read_bytes())!=m["sha256"]:raise ValueError("Native model hash: "+m["key"])
        raw=inside(source,m["pack"]).read_bytes()
        if sha(raw)!=m["packSha256"]:raise ValueError("Geometry pack hash: "+m["key"])
        save(target/m["pack"],raw)
        if not m.get("evidencePack"):continue
        pack=m["evidencePack"];raw=inside(source,pack).read_bytes()
        b=checked_payload(raw)
        if (b["runId"],b["modelSha256"])!=(m["runId"],m["sha256"]):
            raise ValueError("Evidence model identity: "+m["key"])
        save(target/pack,raw)
        for src in b.get("sources",{}).values():
            for asset in (src.get("assets") or {}).values():
                assets.update(asset[k] for k in ("image","pdf") if asset.get(k))
            if src.get("evidence") and not src["evidence"].startswith(".."):
                assets.add(src["evidence"])
    files={}
    chunk={};size=0
    def save_chunk():
        if not chunk: return
        compressed=gzip.compress(emit(chunk).encode(),compresslevel=6,mtime=0)
        path="data/pictures/"+sha(compressed)[:24]+".js"
        save(target/path,'document.currentScript.ready=B01Media.unpack("'+base64.b64encode(compressed).decode()+'");\n')
        for key in chunk:files[key]=path
    for asset in sorted(assets):
        f=inside(source,asset)
        if not (asset.startswith("data/") and f.suffix.lower() in (".svg",".pdf",".png",".jpg",".json",".html")):
            raise ValueError("Unrecognized drawing type: "+asset)
        if f.suffix.lower()!=".svg":save(target/asset,f.read_bytes());continue
        raw=f.read_bytes()
        if size+len(raw)>3200000 and chunk:save_chunk();chunk={};size=0
        chunk[asset]=raw.decode("utf-8-sig");size+=len(raw)
    save_chunk()
    save(target/"data/drawings-map.js","window.B01DrawingMap="+emit(files)+";\n")
    for disc,value in catalog.items():
        save(target/("data/"+disc+".js"),"window.B01Disciplines ||= {};\nwindow.B01Disciplines."+disc+" = "+emit(value)+";\n")
    if (source/"data/scope-evidence.js").is_file():
        save(target/"data/scope-evidence.js",inside(source,"data/scope-evidence.js").read_bytes())
        for file in (source/"data/scope-evidence").glob("*.json"):
            save(target/file.relative_to(source),file.read_bytes())
    for f in ("building-data.js","scene.js","model-io.js","whole-evidence.css","building.css"):
        raw=inside(source,f).read_bytes()
        if f=="building.css":raw=raw.rstrip(b"\r\n")+b"\n"
        save(target/f,raw)
    html=inside(source,"index.html").read_text(encoding="utf-8")
    html=exact(html,'<script defer src="building-data.js">','<script defer src="data/drawings-map.js"></script><script defer src="offline-media.js"></script><script defer src="building-data.js">')
    html=exact(html,"<nav><button type=", '<nav><a class="portable-entry" href="../index.html">成果主页</a><a class="portable-entry" href="review.html">独立审查</a><button type=')
    html=exact(html,"</head>",'<link rel="stylesheet" href="portable.css"></head>')
    html=exact(html,'<div id="coverageNotice" role="status"></div>','''<div id="coverageNotice" role="status"></div>
 <div class="portable-counts"><span id="portableCounts" role="status"></span>
 <button type="button" data-cmd="only-references">查看只读参照</button>
 <button type="button" data-cmd="portable-unknown">查看待归属记录</button></div>''')
    html=exact(html,'<option value="unknown">另列待归属记录</option>','''<option value="unknown">另列待归属记录</option><option value="reference">只读参照</option>''')
    js=inside(source,"building.js").read_text(encoding="utf-8")
    js=exact(js,'const pars=new URL(location.href).searchParams;', '''const pars=new URL(location.href).searchParams;
    const alias={foundation:"FOUNDATION",B1:"B01"};
    if(!pars.has("unit") && pars.has("level"))pars.set("unit",alias[pars.get("level")] || pars.get("level"));''')
    js=exact(js,'u.searchParams.set("unit",scope);','u.searchParams.set("unit",scope);u.searchParams.set("level",scope);')
    js=exact(js,'if(compact.matches)rail=null;','''if(compact.matches)rail=null;
    const requestedList=pars.get("list");
    if(["unknown","reference"].includes(requestedList)){
      $("objectMode").value=requestedList;rail="layers";
      if(requestedList==="reference"){refs=true;$("refs").checked=true;}
    }''')
    js=exact(js,'function init(){','let initialObject=new URL(location.href).searchParams.get("object");\n  function init(){')
    js=exact(js,'$("workspace").dataset.ready="true";drawLayers();search();','''$("workspace").dataset.ready="true";drawLayers();search();
    const nativeCount=active.reduce((n,[e,p])=>n+p.objects.length,0);
    const noun=active.length && active.every(([e])=>e.classification==="federated")?"合栋原件":"已加载版本";
    const visibleRefs=[...sourceMap.values()].filter(r=>r.ref).length;
    $("portableCounts").textContent=noun+" "+nativeCount.toLocaleString("zh-CN")+" 个原生对象 · 视口 "+instances.length.toLocaleString("zh-CN")+" 个 · 只读参照 "+(visibleRefs+filtered).toLocaleString("zh-CN")+" 个（显示 "+visibleRefs+"） · 另列待归属 "+attribution.size.toLocaleString("zh-CN")+" 个。物理构件数待工程核定。";
    document.querySelector('[data-cmd="only-references"]').disabled=!visibleRefs&&!filtered;
    document.querySelector('[data-cmd="portable-unknown"]').disabled=!attribution.size;
    if(initialObject){
      const wanted=initialObject;initialObject=null;
      const actual=db.entries.find(e=>e.key===version);
      if(actual){
        const batch=await window.B01ModelIO.load(actual);
        if(generation!==ticket)return;
        const matches=batch.objects.filter(o=>o.guid===wanted||o.id===wanted);
        if(matches.length===1){await locate(actual.key,matches[0].guid);return;}
      }
      const rows=[...new Map([...attribution,...sourceMap]).values()].filter(r=>r.object.guid===wanted||r.object.id===wanted);
      if(rows.length===1)select(rows[0],true);
      else $("viewStatus").textContent+=" · 指定对象未唯一匹配，请核对版次和楼层。";
    }''')
    js=exact(js,'safeLink("一层结构 R4 复审","../../workbench-B-L01-R4/dist/qa/review.html")','safeLink("一层结构 R2 展示样本","../index.html#B")')
    js=exact(js,'../../web-showcase-style-prototype/architecture/index.html','../architecture/index.html')
    js=exact(js,'safeLink("五层 A10 / I1 联合历史基线","../../web-showcase-style-prototype/index.html")','safeLink("五层独立核查与已知问题","../l05/review.html")')
    js=exact(js,'../../L05-validation-20261202/web/index.html','../l05/index.html')
    js=exact(js,'function safeLink(title,href){',r'''function safeLink(title,href){
    if(typeof href!=="string" || /\.3dm(?:[?#]|$)/i.test(href))return n("span");
    if(href.startsWith("../") && !/^(?:\.\.\/index\.html|\.\.\/architecture\/index\.html|\.\.\/l05\/(?:index|review)\.html)(?:[?#]|$)/.test(href))return n("span");''')
    js=exact(js,'case "unknown-list":','''case "only-references":
        refs=true;$("refs").checked=true;$("objectMode").value="reference";rail="layers";layout();refresh();break;
      case "portable-unknown":
        $("objectMode").value="unknown";rail="layers";showN=65;layout();search();break;
      case "unknown-list":''')
    js=exact(js,'rows=[...index.values()].filter(', 'rows=[...index.values()].filter(r=>$("objectMode").value!=="reference"||r.ref).filter(')
    js=exact(js,'$("objectMode").onchange=()=>{showN=65;search();};','''$("objectMode").onchange=()=>{
      showN=65;if($("objectMode").value==="reference" && !refs){refs=true;$("refs").checked=true;refresh();}else search();
    };''')
    ev=inside(source,"whole-evidence.js").read_text(encoding="utf-8")
    ev=exact(ev,'img.setAttribute("href",local(asset.image));','''window.B01Media.image(asset.image).then(url=>img.setAttribute("href",url)).catch(error=>{zone.textContent="图纸加载失败："+error.message;});''')
    save(target/"index.html",html.rstrip()+"\n");save(target/"building.js",js.rstrip()+"\n");save(target/"whole-evidence.js",ev)
    coverage={}
    for d,c in catalog.items():
        owners={m['ownerUnit'] for m in c.get("models",[]) if m.get("current") is not False and not m.get("superseded") and m.get("classification") not in ("reference","legacy_reference") and m.get("identity")!="legacy_reference" and not m.get("referenceOnly") and m.get("ownerUnit") and (m.get("counts",{}).get("solids",0)+m.get("counts",{}).get("openMeshes",0)>0)}
        coverage[d]=dict(unitsWithOwnedGeometry=sorted(owners), modelVersions=len(c.get("models",[])))
    published=dict(schema=official["schema"],buildingId="B01",sourceIndexUpdatedAt=official.get("updatedAt"),
        sourceIndexMatched=synchronized,calls=official["calls"],coverage=coverage,
        disciplines={d:{k:v for k,v in c.items() if k!="models"} for d,c in catalog.items()},models=models,
        interfaces=[i for c in catalog.values() for i in c.get("interfaces",[])],engineeringAcceptance=False)
    save(target/"data/index.json",json.dumps(published,ensure_ascii=False,indent=2)+"\n")
    receipt={"modelVersions":len(models),"models":{r["key"]:r["sha256"] for r in models},
             "producerSelections":selections,
             "federations":{r["key"]:r["sha256"] for r in federated.values()},
             "sourceIndexMatched":synchronized,"sourceDrawings":len(assets),"packedSVG":len(files),
             "coverage":coverage,"engineeringAcceptance":False}
    save(target/"package.json",json.dumps(receipt,ensure_ascii=False,indent=2)+"\n")
    # Only discard superseded, generated payloads from an earlier publication.
    for directory in ("data/packs","data/evidence","data/pictures"):
        for f in (target/directory).glob("*.js"):
            if f.resolve() not in WRITTEN and f.resolve().is_relative_to((target/directory).resolve()):
                f.unlink()
    print(emit({k:v for k,v in receipt.items() if k!="models"}))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("--final",action="store_true")
    args=parser.parse_args()
    destination=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="dwg-whole-publish-") as scratch:
        stage=Path(scratch)
        package(args.source,stage,args.final)
        files=sorted((f for f in stage.rglob("*") if f.is_file()),key=lambda f:
                     (f.name in {"architecture.js","structure.js","index.json","index.html","package.json"}, f.as_posix()))
        wanted={f.relative_to(stage) for f in files}
        for f in files:save(destination/f.relative_to(stage),f.read_bytes())
        for d in ("data/packs","data/evidence","data/pictures"):
            for f in (destination/d).glob("*.js"):
                if f.relative_to(destination) not in wanted and f.resolve().is_relative_to((destination/d).resolve()):
                    f.unlink()
