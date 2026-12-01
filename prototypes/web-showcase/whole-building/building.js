(() => {
  "use strict";
  const D = window.BuildingData;
  const db = D.read(window.B01Disciplines);
  const segments = D.segments(db),
    input = window.B01ScopeEvidence || {
      coverage: [],
      families: [],
      interfaces: [],
      sourceFiles: [],
      registrationNotes: [],
    };
  const $ = (id) => document.getElementById(id);
  const q = (s, r = document) => Array.from(r.querySelectorAll(s));
  const n = (tag, text, cls) => {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
  const opt = (v, t) => {
    const x = n("option", t);
    x.value = v;
    return x;
  };
  const cmd = (c, t) => {
    const b = n("button", t);
    b.type = "button";
    b.dataset.cmd = c;
    return b;
  };
  const pretty = (v) =>
    typeof v === "string" ? v : JSON.stringify(v, null, 2);
  const base = new URL(".", document.currentScript.src);
  function safeLink(title,href){
    if(typeof href!=="string" || /\.3dm(?:[?#]|$)/i.test(href))return n("span");
    if(href.startsWith("../") && !/^(?:\.\.\/index\.html|\.\.\/architecture\/index\.html|\.\.\/l05\/(?:index|review)\.html)(?:[?#]|$)/.test(href))return n("span");
    const a = n("a", title);
    if (
      typeof href !== "string" ||
      href.includes("\\") ||
      /^(?:\w+:|\/)/.test(href)
    )
      return n("span", title);
    a.href = new URL(href, base).href;
    a.target = "_blank";
    a.rel = "noopener";
    return a;
  }
  function fieldList(rows) {
    const dl = n("dl");
    for (const [key, v] of rows) {
      if (v == null || v === "") continue;
      const row = n("div");
      row.append(n("dt", key), n("dd", pretty(v)));
      dl.append(row);
    }
    return dl;
  }
  function details(title, body) {
    const d = n("details");
    d.append(n("summary", title), n("pre", pretty(body)));
    return d;
  }
  let disc = "all",
    scope = "all",
    version = "current",
    refs = false,
    rail = "coverage",
    paper = false,
    mode = "empty",
    issueDisc = "structure";
  let ticket = 0,
    svc,
    scene = null,
    selected = null,
    instances = [],
    entries = [],
    displayEntries = [],
    relations = [],
    rows = [],
    warnings = [];
  let visible = new Set(),
    layerRows = new Map(),
    sourceMap = new Map(),
    filtered = 0,
    excludedForeign = 0,
    repeats = 0,
    aliases = 0,
    unattributed = 0,
    showN = 65;
  const attribution = new Map();
  const rerouted = new Map();
  const packs = new Map(),
    hidden = new Set();
  const attemptOptions = new Map();
  const federations = (c) => [
    ...new Map(
      [c.federatedModel, ...D.arr(c.federationVersions || c.federatedHistory)]
        .map((v) => v?.entry || v)
        .filter((e) => e?.pack)
        .map((e) => [e.key, e]),
    ).values(),
  ];
  const compact = matchMedia("(max-width:760px)");
  function stateLabel(s) {
    return D.states[s] || s || "未知";
  }
  function scopeLabel() {
    if (D.levels[scope]) return D.levels[scope] + " · " + scope;
    if (scope.startsWith("cross:"))
      return (
        segments.get(scope.slice(6))?.label ||
        relations[0]?.label ||
        relations[0]?.id ||
        "跨层段"
      );
    return D.cross(scope) ? "全部跨层接口" : "整栋 · 八个范围单元";
  }
  function activeDiscs() {
    return disc === "all" ? Object.keys(D.professions) : [disc];
  }
  function optionSetup(want) {
    const selector = $("version"),
      available = D.choices(db, disc, scope);
    attemptOptions.clear();
    selector.replaceChildren(
      opt("current", "当前交付"),
      opt("first", "各单元首跑"),
    );
    for (const e of available)
      selector.append(
        opt(
          e.key,
          (e.ownerUnit || D.scopes(e).join("/")) +
            " · " +
            D.professions[e.discipline] +
            " · " +
            (e.revision || e.runId || e.key) +
            (D.reference(e) ? "（参照）" : ""),
        ),
      );
    if (scope === "all")
      for (const d of activeDiscs()) {
        const c = db.catalogs[d];
        for (const fed of federations(c))
          selector.append(
            opt(
              fed.key,
              D.professions[d] +
                "合栋原件 · " +
                (fed.revision || fed.runId) +
                (fed.key === c.federatedModel?.key ? "（选定）" : "（历史）"),
            ),
          );
      }
    for (const u of D.activeUnits(db, disc, scope)) {
      if (!D.levels[scope]) continue;
      for (const f of [u.firstRun || u.first_run, ...(u.attempts || [])].filter(
        Boolean,
      )) {
        const id = f.runId || f.run_id || f.id,
          key = "empty:" + u.discipline + ":" + id;
        if (
          !id ||
          attemptOptions.has(key) ||
          available.some((e) => e.runId === id && e.discipline === u.discipline)
        )
          continue;
        selector.append(
          opt(key, D.professions[u.discipline] + " · " + id + "（运行记录）"),
        );
        attemptOptions.set(key, { u, f, id });
      }
    }
    version = q("option", selector).some((o) => o.value === want)
      ? want
      : "current";
    selector.value = version;
  }
  let initialObject=new URL(location.href).searchParams.get("object");
  function init(){
    $("scope").replaceChildren(
      opt("all", "整栋"),
      ...Object.entries(D.levels).map(([k, v]) => opt(k, v + " · " + k)),
      opt("cross", "跨层接口 · 全部"),
    );
    for (const r of segments.values())
      $("scope").append(opt("cross:" + r.id, r.label + " · 接口"));
    const pars=new URL(location.href).searchParams;
    const alias={foundation:"FOUNDATION",B1:"B01"};
    if(!pars.has("unit") && pars.has("level"))pars.set("unit",alias[pars.get("level")] || pars.get("level"));
    disc = Object.hasOwn(D.professions, pars.get("discipline"))
      ? pars.get("discipline")
      : "all";
    scope = q("option", $("scope")).some((o) => o.value === pars.get("unit"))
      ? pars.get("unit")
      : "all";
    $("disc").value = disc;
    $("scope").value = scope;
    refs = pars.get("references") === "1";
    $("refs").checked = refs;
    optionSetup(pars.get("version") || "current");
    svc = window.WholeEvidence.create({
      detailHost: $("detailHost"),
      paperHost: $("paperHost"),
      onPick: locate,
      onPaper: (v) => showPaper(v, false),
      onMode: (next) => {
        mode = next;
        layout();
      },
    });
    const m = $("metrics");
    for (const d of ["structure", "architecture"]) {
      const c = D.regionCoverage(db, d),
        x = n("div");
      x.append(
        n("small", D.professions[d] + "有归属几何"),
        n("strong", c.geometry.length + " / 8"),
      );
      m.append(x);
    }
    if(compact.matches)rail=null;
    const requestedList=pars.get("list");
    if(["unknown","reference"].includes(requestedList)){
      $("objectMode").value=requestedList;rail="layers";
      if(requestedList==="reference"){refs=true;$("refs").checked=true;}
    }
    refresh();
  }
  function layout() {
    $("rail").hidden = !rail;
    $("railTitle").textContent = rail === "layers" ? "图层与对象" : "范围台账";
    $("coverageMode").hidden = rail !== "coverage";
    $("layersMode").hidden = rail !== "layers";
    $("inspector").hidden = mode === "empty";
    $("detailTitle").textContent =
      mode === "object" ? "构件属性" : "缺项与证据";
    $("paper").hidden = !paper;
    $("workspace").classList.toggle("with-paper", paper);
    for (const b of q(".tabs [data-cmd]"))
      b.setAttribute(
        "aria-expanded",
        String(
          b.dataset.cmd === rail ||
            (b.dataset.cmd === "paper" && paper) ||
            (b.dataset.cmd === "issues" && mode === "issues"),
        ),
      );
  }
  function updateURL() {
    const u = new URL(location.href);
    u.searchParams.set("discipline", disc);
    u.searchParams.set("unit",scope);u.searchParams.set("level",scope);
    u.searchParams.set("version", version);
    if (refs) u.searchParams.set("references", "1");
    else u.searchParams.delete("references");
    try {
      history.replaceState(null, "", u);
    } catch {}
  }
  function empty(title, text) {
    $("empty").hidden = false;
    $("emptyTitle").textContent = title;
    $("emptyText").textContent = text;
  }
  function go(s) {
    scope = s;
    $("scope").value = s;
    optionSetup("current");
    refresh();
  }
  function rowInfo(host, u) {
    const block = n("section", null, "block");
    block.append(
      n(
        "h3",
        D.professions[u.discipline] +
          " · " +
          (D.levels[u.unitId] || u.unitId) +
          " · " +
          D.state(u),
      ),
      n("p", u.reason || "专业线未另附处置说明。"),
    );
    if (u.coverage?.length)
      block.append(
        details("模块范围（" + u.coverage.length + "）", u.coverage),
      );
    if (u.unknowns?.length)
      block.append(
        details("尚待确定（" + u.unknowns.length + "）", u.unknowns),
      );
    if (u.firstRun || u.first_run)
      block.append(details("首次运行", u.firstRun || u.first_run));
    if (u.attempts?.length > 1)
      block.append(
        details("运行沿革（" + u.attempts.length + "）", u.attempts),
      );
    if (u.evidence?.length) block.append(details("来源索引", u.evidence));
    const inputs = input.coverage.find((x) => x.unit_id === u.unitId)?.[
      u.discipline
    ];
    if (inputs) {
      const families = input.families.filter((f) =>
        inputs.families?.includes(f.family_id),
      );
      const box = n("details");
      box.append(n("summary", "输入图族与适用范围"));
      for (const f of families) {
        const s = n("p");
        s.textContent =
          (f.observed_title_labels || []).join("、") +
          " · " +
          (f.observed_unit_labels || []).join(" / ");
        box.append(s);
      }
      for (const gap of inputs.gaps || []) box.append(n("p", gap));
      box.append(
        safeLink("图族与来源登记", "data/scope-evidence/drawing-families.json"),
      );
      block.append(box);
    }
    host.append(block);
  }
  function coverage() {
    const host = $("floorMatrix"),
      head = n("div", null, "matrixRow heading");
    head.append(n("span", "范围单元"), n("span", "结构"), n("span", "建筑"));
    host.replaceChildren(head);
    for (const [id, label] of Object.entries(D.levels)) {
      const b = n("button", null, "matrixRow");
      b.type = "button";
      b.dataset.unit = id;
      b.setAttribute("aria-pressed", String(scope === id));
      const name = n("span", label);
      name.append(n("small", id));
      b.append(name);
      for (const d of ["structure", "architecture"]) {
        const u = db.units.find((x) => x.discipline === d && x.unitId === id);
        const mark = n("span", D.state(u), "state " + u.state.toLowerCase());
        mark.title = u.reason || D.state(u);
        b.append(mark);
      }
      host.append(b);
    }
    $("interfaceCount").textContent = db.interfaces.length + " 项";
    const info = $("unitInfo");
    info.replaceChildren();
    if (D.levels[scope])
      for (const u of D.activeUnits(db, disc, scope)) rowInfo(info, u);
    else if (D.cross(scope)) {
      info.append(n("h3", "接口记录"));
      const evidence = segments.get(scope.slice(6))?.input;
      if (evidence) info.append(details("该层段的已有图据", evidence));
      if (!relations.length) info.append(n("p", "尚无本范围的跨层交付记录。"));
      for (const r of relations) {
        const block = n("div", null, "block");
        block.append(
          n("h3", r.label || r.id || r.webId),
          n(
            "p",
            [
              D.professions[r.discipline],
              D.spans
                ? D.spans(r).join(" / ")
                : (r.units || r.scopeUnits || []).join(" / "),
              r.status || r.state || "未知",
            ]
              .filter(Boolean)
              .join(" · "),
          ),
          n("p", r.reason || r.detail || ""),
        );
        block.append(details("接口与定位证据", r));
        info.append(block);
      }
    } else
      for (const d of activeDiscs()) {
        const c = D.regionCoverage(db, d);
        const block = n("section", null, "block");
        block.append(
          n("h3", D.professions[d]),
          n(
            "p",
            "已评估 " +
              c.evaluated +
              " / 8 单元；已读回归属单元的实体或开放面 " +
              c.geometry.length +
              " / 8。",
          ),
        );
        info.append(block);
      }
    const parts = activeDiscs().map((d) => {
      const c = D.regionCoverage(db, d),
        p = db.catalogs[d];
      const specialist =
        d === "structure" &&
        p.unitsWithDedicatedStoreyDeck?.length &&
        !p.unitsWithDedicatedStoreyDeck.includes("B01") &&
        c.geometry.includes("B01");
      return (
        D.professions[d] +
        "：" +
        (c.missing.length
          ? "尚无本单元实体或开放面 " +
            c.missing.map((i) => D.levels[i]).join("、")
          : "各适用单元均有几何记录") +
        (specialist ? "；基础为专项重算，负一层仅下部支承" : "")
      );
    });
    $("coverageNotice").textContent = parts.join("　｜　");
  }
  function frameAllowed(entry) {
    return entry.frameVerified === true || entry.frameVerified === "verified";
  }
  function roleRef(e, o) {
    return (
      D.reference(e) ||
      ["reference", "REFERENCE", "参照"].includes(o.role) ||
      o.referenceOnly === true
    );
  }
  function unknownOwner(o) {
    return [
      "UNKNOWN",
      "UNASSIGNED",
      "UNKNOWN_BUILDING",
      "UNASSIGNED_BUILDING",
      "外围楼栋归属待核",
    ].includes(o.ownership);
  }
  function groupOf(e, o) {
    if (roleRef(e, o)) return "只读参照";
    if (["point", "curve"].includes(o.kind)) return "二维与定位";
    return D.professions[e.discipline];
  }
  function assemble(batches) {
    const seen = new Set(),
      result = [];
    sourceMap = new Map();
    layerRows = new Map();
    filtered = 0;
    excludedForeign = 0;
    repeats = 0;
    aliases = 0;
    unattributed = 0;
    rerouted.clear();
    attribution.clear();
    const loaded = new Map(
      batches.map(([e, p]) => [
        e.key,
        {
          entry: e,
          objects: new Map(p.objects.map((o) => [o.guid.toLowerCase(), o])),
        },
      ]),
    );
    const aliasIndex = new Map(
      Object.values(db.catalogs)
        .flatMap((c) => D.arr(c.instanceAliases))
        .map((a) => [a.modelKey + "|" + String(a.guid).toLowerCase(), a]),
    );
    for (const [entry, pack] of batches) {
      const order = [...pack.objects];
      for (const o of order) {
        if (!D.scopeObject(entry, o, scope, relations)) continue;
        const key = entry.sha256 + ":" + String(o.guid).toLowerCase();
        if (seen.has(key)) {
          repeats++;
          continue;
        }
        seen.add(key);
        if (entry.classification === "federated")
          for (const original of o.sourceInstances || [])
            rerouted.set(
              original.modelKey + "|" + original.guid.toLowerCase(),
              key,
            );
        if (["OTHER", "OTHER_BUILDING"].includes(o.ownership)) {
          excludedForeign++;
          continue;
        }
        const unknown = unknownOwner(o);
        if (unknown) {
          unattributed++;
          attribution.set(key, { entry, pack, object: o, key, unplaced: true });
          const lower = [
            entry.publicationUnit,
            entry.ownerUnit,
            o.sourceUnit,
            ...D.scopes(o),
          ].some((u) => u === "B01" || u === "FOUNDATION");
          if (!$("uncertain").checked || lower) continue;
        }
        const alias = aliasIndex.get(entry.key + "|" + o.guid.toLowerCase());
        const original = alias && loaded.get(alias.ownerKey),
          owner = original?.objects.get(String(alias?.ownerGuid).toLowerCase());
        if (
          owner &&
          D.scopeObject(original.entry, owner, scope, relations) &&
          (!roleRef(original.entry, owner) || refs)
        ) {
          aliases++;
          rerouted.set(
            entry.key + "|" + o.guid.toLowerCase(),
            original.entry.sha256 + ":" + owner.guid.toLowerCase(),
          );
          continue;
        }
        const ref = roleRef(entry, o);
        if (ref && !alias && !refs) {
          filtered++;
          continue;
        }
        const group = unknown
            ? "待归属对照"
            : alias && !owner
              ? "本段同源对象"
              : groupOf(entry, o),
          layer =
            entry.discipline +
            " / " +
            group +
            " / " +
            (o.layer || "未记录图层");
        const record = { entry, pack, object: o, key, layer, group, ref };
        sourceMap.set(key, record);
        if (!layerRows.has(layer))
          layerRows.set(layer, {
            group,
            n: 0,
            label: o.layer || "未记录图层",
            discipline: entry.discipline,
          });
        layerRows.get(layer).n++;
        result.push({
          ...o,
          guid: key,
          layer,
          displayColor: unknown
            ? "#be966f"
            : group === "只读参照"
              ? "#73818a"
              : group === "二维与定位"
                ? "#dfa278"
                : entry.discipline === "structure"
                  ? "#9dbbb9"
                  : "#d0bda5",
        });
      }
    }
    return result;
  }
  function refresh() {
    return refreshView().catch((error) => {
      empty("视口载入失败", error.message);
      $("workspace").dataset.ready = "error";
      $("viewStatus").textContent = error.message;
    });
  }
  async function refreshView() {
    const generation = ++ticket;
    $("workspace").dataset.ready = "loading";
    if (scene) scene.destroy();
    scene = null;
    selected = null;
    instances = [];
    sourceMap.clear();
    layerRows.clear();
    packs.clear();
    $("identity").replaceChildren();
    $("detailNav").replaceChildren();
    svc.close();
    mode = "empty";
    paper = false;
    svc.showPaper(false);
    $("canvasSlot").replaceChildren();
    $("camera").hidden = true;
    $("viewStats").textContent = "";
    $("search").value = "";
    showN = 65;
    entries = D.choose(db, disc, scope, version, refs);
    relations = D.relevantInterfaces(db, disc, scope);
    warnings = [];
    layout();
    coverage();
    $("viewScope").textContent = scopeLabel();
    updateURL();
    empty("正在读取模型", scopeLabel());
    $("viewStatus").textContent = "核对本地发布包";
    let candidates = entries.filter((e) => e.pack && e.sha256);
    if (scope === "all") {
      const federated = activeDiscs().flatMap((d) =>
        federations(db.catalogs[d]),
      );
      const specified = federated.find((e) => e.key === version);
      if (specified) {
        candidates = [specified];
        entries = db.entries.filter(
          (e) => e.discipline === specified.discipline && D.current(e),
        );
      } else if (version === "current")
        for (const d of activeDiscs()) {
          const fed = db.catalogs[d].federatedModel;
          if (fed?.pack && fed.frameVerified === true) {
            candidates = [
              ...candidates.filter(
                (e) => e.discipline !== d || (refs && D.reference(e)),
              ),
              fed,
            ];
          }
        }
    }
    displayEntries = candidates;
    const verified = candidates.filter(frameAllowed);
    const frame = (e) =>
      typeof e.coordinateFrame === "string"
        ? e.coordinateFrame.trim().toLowerCase()
        : JSON.stringify(e.coordinateFrame || null);
    const frames = new Set(verified.map(frame));
    const eligible =
      candidates.length <= 1 ? candidates : frames.size <= 1 ? verified : [];
    const suppressed = candidates.filter((e) => !eligible.includes(e));
    if (suppressed.length)
      warnings.push(
        suppressed.length +
          " 个模型缺少可用于联合显示的坐标依据，可选单版独立查看。",
      );
    const loaded = await Promise.allSettled(
      eligible.map((e) => window.B01ModelIO.load(e)),
    );
    if (generation !== ticket) return;
    const active = [];
    loaded.forEach((v, i) => {
      if (v.status === "fulfilled") {
        const e = eligible[i];
        packs.set(e.key, v.value);
        active.push([e, v.value]);
      } else
        warnings.push(
          (eligible[i].runId || eligible[i].key) +
            " 载入失败：" +
            v.reason.message,
        );
    });
    instances = assemble(active);
    const drawable = instances.some(
      (o) =>
        o.faces?.length ||
        o.paths?.length ||
        (o.kind === "point" && o.vertices?.length),
    );
    if (drawable) {
      const canvas = n("canvas");
      canvas.id = "model";
      canvas.tabIndex = 0;
      canvas.setAttribute(
        "aria-label",
        "整栋实验模型，可点选、拖动旋转、滚轮缩放。",
      );
      $("canvasSlot").append(canvas);
      scene = window.FloorScene(
        canvas,
        { objects: instances },
        (o) => select(o ? sourceMap.get(o.guid) : null, false),
        (view) => {
          if (generation !== ticket) return;
          $("zoom").textContent = Math.round(view.zoom * 100) + "%";
          $("viewStats").textContent =
            view.visible + " 个对象可见" + (view.focused ? " · 构件邻域" : "");
          if (!view.visible) {
            empty("所有可绘图层均已隐藏", "可在图层与对象中重新显示。");
          } else $("empty").hidden = true;
        },
      );
      for (const o of instances) scene.colors.set(o.layer, o.displayColor);
      for (const k of layerRows.keys())
        if (hidden.has(k)) scene.setLayer(k, false);
      $("empty").hidden = true;
      $("camera").hidden = false;
    } else {
      const blocked = D.activeUnits(db, disc, scope).filter((u) =>
        ["FAILED", "BLOCKED", "NOT_APPLICABLE"].includes(u.state),
      );
      const isFirst = version === "first" || attemptOptions.has(version),
        attempt = attemptOptions.get(version);
      const desc =
        warnings.join(" ") ||
        (attempt
          ? [
              attempt.id,
              attempt.f.state || attempt.f.status,
              attempt.f.reason || attempt.f.error || attempt.u.reason,
            ]
              .map((v) => (v == null ? "" : pretty(v)))
              .filter(Boolean)
              .join(" · ")
          : D.cross(scope)
            ? "请查看接口清单。只有具有可核实对象绑定的接口才在此绘制。"
            : isFirst
              ? "首次运行、错误与来源可在范围台账及版本记录中核对。"
              : D.levels[scope] && blocked.length
                ? blocked
                    .map((u) => D.professions[u.discipline] + "：" + u.reason)
                    .join("；")
                : "可在范围台账查看各专业单元的运行状态与可用资料。");
      empty(
        D.cross(scope)
          ? "本段没有可直接定位的接口几何"
          : isFirst
            ? "本次运行没有可绘几何"
            : "当前范围没有已载入几何",
        desc,
      );
    }
    $("viewStatus").textContent = warnings.length
      ? warnings.join(" ")
      : [
          scopeLabel(),
          active.length + " 个模型包",
          instances.length + " 个显示对象",
        ].join(" · ");
    $("workspace").dataset.ready="true";drawLayers();search();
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
    }
  }
  function drawLayers() {
    const host = $("layers");
    host.replaceChildren();
    visible = new Set([...layerRows.keys()].filter((k) => !hidden.has(k)));
    const groups = [...new Set([...layerRows.values()].map((x) => x.group))];
    for (const g of groups) {
      const d = n("details");
      d.open = true;
      d.append(n("summary", g));
      for (const [key, layer] of layerRows)
        if (layer.group === g) {
          const lab = n("label"),
            box = n("input");
          box.type = "checkbox";
          box.checked = !hidden.has(key);
          box.dataset.layer = key;
          box.onchange = () => {
            if (box.checked) hidden.delete(key);
            else hidden.add(key);
            scene?.setLayer(key, box.checked);
          };
          lab.append(
            box,
            document.createTextNode(layer.label),
            n("small", layer.n),
          );
          d.append(lab);
        }
      host.append(d);
    }
    if (!groups.length)
      host.append(n("p", "当前范围尚无可列出的原生图层。", "empty-note"));
  }
  function search() {
    const needle = $("search").value.trim().toLowerCase();
    const index = $("objectMode").value === "unknown" ? attribution : sourceMap;
    rows=[...index.values()].filter(r=>$("objectMode").value!=="reference"||r.ref).filter(
      ({ object: o, entry: e }) =>
        !needle ||
        [
          o.id,
          o.name,
          o.guid,
          o.physicalId,
          o.layer,
          e.runId,
          ...Object.values(o.attributes || {}),
        ].some((v) =>
          String(v ?? "")
            .toLowerCase()
            .includes(needle),
        ),
    );
    $("matches").textContent = rows.length + " 个匹配对象";
    const list = $("objectList");
    list.replaceChildren();
    for (const rec of rows.slice(0, showN)) {
      const b = n(
        "button",
        rec.object.id || rec.object.name || rec.object.guid,
      );
      b.type = "button";
      if (rec.unplaced) b.dataset.attribution = rec.key;
      else b.dataset.object = rec.key;
      b.append(
        n(
          "small",
          D.professions[rec.entry.discipline] +
            " · " +
            rec.entry.runId +
            " · " +
            (rec.group || "归属待核，仅查依据"),
        ),
      );
      list.append(b);
    }
    if (rows.length > showN) list.append(cmd("more", "显示更多对象"));
  }
  async function locate(modelKey, guid) {
    const nativeKey = modelKey + "|" + String(guid).toLowerCase();
    const routed = rerouted.get(nativeKey);
    const match =
      sourceMap.get(routed) ||
      attribution.get(routed) ||
      [...sourceMap.values(), ...attribution.values()].find(
        (r) =>
          r.entry.key === modelKey &&
          String(r.object.guid).toLowerCase() === String(guid).toLowerCase(),
      );
    if (match) {
      select(match, true);
      return;
    }
    const e = db.entries.find((x) => x.key === modelKey);
    if (!e) return;
    const generation = ticket,
      p = await window.B01ModelIO.load(e);
    if (generation !== ticket) return;
    const o = p.objects.find(
      (x) => String(x.guid).toLowerCase() === String(guid).toLowerCase(),
    );
    if (o)
      select(
        {
          entry: e,
          pack: p,
          object: o,
          key: e.sha256 + ":" + o.guid,
          unplaced: true,
          unplacedReason:
            "该源对象未进入当前视口范围或处于关闭的参照层。可核对其属性与原图。",
        },
        false,
      );
  }
  async function select(record, focus) {
    selected = record || null;
    $("detailNav").replaceChildren();
    $("identity").replaceChildren();
    if (!record) {
      scene?.select(null);
      svc.close();
      mode = "empty";
      layout();
      return;
    }
    const { entry: e, object: o } = record;
    if (hidden.has(record.layer)) {
      hidden.delete(record.layer);
      scene?.setLayer(record.layer, true);
      drawLayers();
    }
    svc.close();
    scene?.select(record.unplaced ? null : record.key);
    if (focus && !record.unplaced) scene?.frame({ guid: record.key });
    issueDisc = e.discipline;
    mode = "object";
    const box = n("div", null, "identity");
    box.append(
      n("strong", o.id || o.name || o.guid),
      n(
        "p",
        D.professions[e.discipline] +
          " · " +
          (e.revision || e.runId) +
          " · " +
          D.scopes(o).join(" / "),
      ),
      n("code", o.guid),
    );
    box.append(
      fieldList([
        ["几何 / 图层", o.geometryType + " / " + o.layer],
        ["归属单元", o.ownerUnit || "未确定"],
        ["物理 ID", o.physicalId || "未登记"],
        ["计量贡献", o.countContribution ?? "未确定"],
      ]),
    );
    if (record.unplaced)
      box.append(
        n(
          "p",
          record.unplacedReason ||
            "本记录的楼栋归属待核，保留原生身份及二维来源。",
        ),
      );
    else box.append(cmd("frame", "定位对象"));
    box.append(cmd("show-paper", "查看图纸"));
    $("identity").append(box);
    layout();
    if (o.sourceInstances?.length) {
      const choices = o.sourceInstances.filter((s) =>
        db.entries.some(
          (e) => e.key === s.modelKey && e.sha256 === s.modelSha256,
        ),
      );
      if (choices.length) {
        box.append(details("构成这一合栋对象的原始实例", choices));
        const label = n("label", "属性来源 "),
          selectSource = n("select");
        selectSource.setAttribute("aria-label", "源模型实例");
        for (const item of choices)
          selectSource.append(
            opt(item.modelKey + "|" + item.guid, item.unitId + " · " + item.id),
          );
        label.append(selectSource);
        box.append(label);
        const renderSource = async () => {
          const key = selectSource.value,
            item = choices.find((x) => x.modelKey + "|" + x.guid === key);
          const e = db.entries.find((x) => x.key === item.modelKey);
          try {
            const p = await window.B01ModelIO.load(e);
            if (selected !== record || selectSource.value !== key) return;
            const original = p.objects.find(
              (x) => x.guid.toLowerCase() === item.guid.toLowerCase(),
            );
            if (!original)
              throw Error("合栋来源 GUID 没有在对应指纹模型内读回");
            await svc.select({ entry: e, pack: p, object: original });
          } catch (error) {
            if (selected === record)
              $("detailHost").textContent = error.message;
          }
        };
        selectSource.onchange = renderSource;
        await renderSource();
      } else await svc.select(record);
    } else await svc.select(record);
    if (compact.matches) $("inspector").scrollIntoView({ block: "start" });
  }
  function showIssues(d = issueDisc) {
    issueDisc = disc === "all" ? d : disc;
    selected = null;
    scene?.select(null);
    $("identity").replaceChildren();
    mode = "issues";
    const nav = $("detailNav");
    nav.replaceChildren();
    if (disc === "all")
      for (const [k, l] of Object.entries(D.professions)) {
        const b = n("button", l);
        b.dataset.issueDisc = k;
        b.classList.toggle("active", k === issueDisc);
        nav.append(b);
      }
    layout();
    const unitRows = D.activeUnits(db, issueDisc, scope);
    svc.showIssues({
      discipline: issueDisc,
      unitId: scope,
      entries: entries.filter((e) => e.discipline === issueDisc),
      units: unitRows,
      interfaces: relations.filter((r) => r.discipline === issueDisc),
    });
    if (compact.matches) $("inspector").scrollIntoView({ block: "start" });
  }
  function showPaper(open, render = true) {
    paper = open;
    if (open && rail) rail = null;
    layout();
    if (render) svc.showPaper(open);
    if (open && compact.matches) $("paper").scrollIntoView({ block: "center" });
  }
  function modal(kind) {
    const host = $("modalBody");
    host.replaceChildren();
    $("modalTitle").textContent = {
      history: "历史基线",
      counts: "计数与归属",
      provenance: "版本与指纹",
    }[kind];
    if (kind === "history") {
      host.append(
        n(
          "p",
          "以下为本机既有回归与五层展示。整栋实验的几何和状态以本页新批次为准。",
        ),
        safeLink("一层结构 R2 展示样本","../index.html#B"),
        safeLink(
          "一层建筑整层 · 固定结构 R3",
          "../architecture/index.html",
        ),
        safeLink("五层独立核查与已知问题","../l05/review.html"),
        safeLink(
          "五层全部运行记录",
          "../l05/index.html",
        ),
      );
    } else if (kind === "counts") {
      host.append(
        n(
          "p",
          "显示对象按原生模型 SHA-256 与 GUID 识别。重复加载同一原件只绘一次。构件计量使用专业线登记的物理 ID、唯一拥有者和计量贡献。共用一张图的不同层实例保留各自的楼层、模型和对象身份。",
        ),
      );
      host.append(
        fieldList([
          ["当前选取模型", entries.length],
          ["视口对象", instances.length],
          [
            "本次显示的参照",
            Array.from(sourceMap.values()).filter((r) => r.ref).length,
          ],
          ["关闭的只读参照对象", filtered],
          ["同一文件及 GUID 的重复引用", repeats],
          ["据拥有者台账合并的跨模型同件", aliases],
          ["排除的他楼对象", excludedForeign],
          ["另列楼栋归属待核", unattributed],
        ]),
      );
      if (attribution.size) {
        host.append(
          cmd("unknown-list", "查询 " + attribution.size + " 条待归属记录"),
        );
      }
      for (const d of activeDiscs()) {
        const c = db.catalogs[d],
          f = c.federatedModel,
          dd = c.deduplication || {};
        const block = n("section", null, "block");
        block.append(
          n("h3", D.professions[d] + " · 合栋与计量"),
          fieldList([
            ["独立读回的合栋版本", f?.revision || "待交付"],
            ["合栋原生对象", f?.counts?.objects ?? "待读回"],
            ["合栋闭合实体", f?.counts?.solids],
            ["已核跨模型重复映射", c.instanceAliases?.length ?? "未登记"],
            [
              "物理件数",
              dd.physical_total ?? dd.physicalTotal ?? "未知，按原台账保留",
            ],
            [
              "单元实例",
              c.units.filter((x) => x.models?.length).length +
                " 个单元有模型记录",
            ],
          ]),
        );
        if (f?.modelFile)
          block.append(
            safeLink(
              "打开共享目录中的合栋 3dm",
              typeof f.modelFile === "string" ? f.modelFile : f.modelFile.path,
            ),
          );
        if (c.aliasSummary)
          block.append(details("重复视图对账", c.aliasSummary));
        block.append(details("归属与数量原记录", dd));
        host.append(block);
      }
    } else {
      host.append(
        n(
          "p",
          "本页按封存文件身份读取模型并比对原生 GUID，工程师独立判断单独查阅。",
        ),
      );
      for (const d of activeDiscs()) {
        const c = db.catalogs[d];
        host.append(
          n("h3", D.professions[d]),
          fieldList([
            ["批次", c.batchId || "待交付"],
            ["冻结语义", d === "structure" ? "L05-I1 / GEN-F1" : "L05-A10"],
            ["整栋交付状态", c.producerStatus || c.ownerStatus || "待交付"],
          ]),
        );
      }
      for (const e of [
        ...new Map(
          [...displayEntries, ...entries].map((x) => [x.key, x]),
        ).values(),
      ]) {
        const b = n("section", null, "block");
        b.append(
          n("h3", (e.runId || e.key) + " · " + e.revision),
          fieldList([
            ["楼层范围", D.scopes(e).join(" / ")],
            ["实物类别", e.classification],
            ["模型 SHA-256", e.sha256],
            ["输入指纹", e.inputFingerprint || e.inputHash],
            ["程序指纹", e.programFingerprint || e.programHash],
            ["坐标", e.coordinateFrame],
            ["首次或修订", e.stage || e.kind],
            ["源文件", e.modelFile || e.source],
          ]),
        );
        if (e.modelFile)
          b.append(
            safeLink(
              "打开共享目录中的原生模型",
              typeof e.modelFile === "string" ? e.modelFile : e.modelFile.path,
            ),
          );
        host.append(b);
      }
      for (const u of D.activeUnits(db, disc, scope))
        if (u.firstRun || u.first_run)
          host.append(
            details(
              D.professions[u.discipline] + " · " + u.label + "首跑",
              u.firstRun || u.first_run,
            ),
          );
      if (attemptOptions.has(version))
        host.append(details("选定的封存运行", attemptOptions.get(version).f));
      host.append(safeLink("打开可消费数据索引", "data/index.json"));
    }
    $("modal").showModal();
  }
  $("disc").onchange = () => {
    disc = $("disc").value;
    issueDisc = disc === "all" ? "structure" : disc;
    optionSetup("current");
    refresh();
  };
  $("scope").onchange = () => go($("scope").value);
  $("version").onchange = () => {
    version = $("version").value;
    refresh();
  };
  $("refs").onchange = () => {
    refs = $("refs").checked;
    refresh();
  };
  $("uncertain").onchange = refresh;
  $("objectMode").onchange=()=>{
      showN=65;if($("objectMode").value==="reference" && !refs){refs=true;$("refs").checked=true;refresh();}else search();
    };
  $("search").oninput = () => {
    showN = 65;
    search();
  };
  document.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.unit) {
      go(b.dataset.unit);
      return;
    }
    if (b.dataset.issueDisc) {
      showIssues(b.dataset.issueDisc);
      return;
    }
    if (b.dataset.attribution) {
      if ($("modal").open) $("modal").close();
      select(attribution.get(b.dataset.attribution), false);
      return;
    }
    if (b.dataset.object) {
      select(sourceMap.get(b.dataset.object), true);
      return;
    }
    const c = b.dataset.cmd;
    if (!c) return;
    if (["history", "counts", "provenance"].includes(c)) {
      modal(c);
      return;
    }
    switch (c) {
      case "coverage":
      case "layers":
        rail = rail === c ? null : c;
        layout();
        if (rail && compact.matches)
          $("rail").scrollIntoView({ block: "start" });
        break;
      case "only-references":
        refs=true;$("refs").checked=true;$("objectMode").value="reference";rail="layers";layout();refresh();break;
      case "portable-unknown":
        $("objectMode").value="unknown";rail="layers";showN=65;layout();search();break;
      case "unknown-list":
        $("modal").close();
        $("objectMode").value = "unknown";
        showN = 65;
        rail = "layers";
        layout();
        search();
        $("search").focus();
        break;
      case "close-rail":
        rail = null;
        layout();
        break;
      case "interfaces":
        go("cross");
        break;
      case "issues":
        if (mode === "issues") {
          select(null, false);
        } else showIssues();
        break;
      case "clear":
        select(null, false);
        break;
      case "paper":
        showPaper(!paper);
        break;
      case "show-paper":
        showPaper(true);
        break;
      case "reset":
        scene?.reset();
        break;
      case "plan":
        scene?.plan();
        break;
      case "plus":
        scene?.zoom(1.25);
        break;
      case "minus":
        scene?.zoom(0.8);
        break;
      case "frame":
        if (selected) scene?.frame({ guid: selected.key });
        break;
      case "more":
        showN += 65;
        search();
        break;
      case "refresh":
        location.reload();
        break;
    }
  });
  try {
    init();
  } catch (error) {
    empty("网页初始化未完成", error.message);
    $("workspace").dataset.ready = "error";
    $("viewStatus").textContent = "索引或组件加载失败";
  }
})();
