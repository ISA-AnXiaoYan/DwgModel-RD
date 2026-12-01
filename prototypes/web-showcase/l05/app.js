(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const professional = { structure: "结构", architecture: "建筑" };
  const regressions = {
    structure: {
      revision: "L01-R4",
      name: "一层结构 R4",
      hash: "00a1241be2632b7937cdce0931d1089eb4a11fcd8c46efff39b622013fdd1f97",
      info: "R4 回读 411 个原生对象，结构模型含 364 个本层实体。",
      links: [
        ["打开一层结构 R2 展示样本", "../index.html"],
      ],
    },
    architecture: {
      revision: "FULL-B01-L01-20261202-004552",
      name: "一层建筑整层",
      hash: "3185aa9a86ec4c667d057c035c2b77f9c354387b1812f5197223a33509fb955b",
      info: "一层建筑整层采用固定结构 R3 参照，建筑整层人工核定单独记录。",
      links: [
        [
          "打开建筑整层模型",
          "../architecture/index.html",
        ],
      ],
    },
  };
  const cache = new Map();
  let scene = null,
    evidence = null,
    selected = null,
    entry = null,
    batch = null,
    epoch = 0,
    issuesOpen = false,
    shownLayers = new Set(),
    fieldsByGuid = new Map();
  const name = () => professional[$("discipline").value],
    floor = () => $("floor").value;
  function node(tag, text) {
    const e = document.createElement(tag);
    if (text != null) e.textContent = text;
    return e;
  }
  function link(label, href) {
    const a = node("a", label);
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener";
    return a;
  }
  function action(label, cmd) {
    const b = node("button", label);
    b.type = "button";
    b.dataset.action = cmd;
    return b;
  }
  function option(value, text) {
    const opt = node("option", text);
    opt.value = value;
    return opt;
  }
  function listFields(fields) {
    const dl = node("dl");
    dl.className = "meta-list";
    for (const [k, v] of fields) {
      if (v == null || v === "") continue;
      const row = node("div");
      row.append(
        node("dt", k),
        node(
          "dd",
          typeof v === "object" ? JSON.stringify(v, null, 2) : String(v),
        ),
      );
      dl.append(row);
    }
    return dl;
  }
  function stableScript(path) {
    if (
      typeof path !== "string" ||
      !path.toLowerCase().endsWith(".js") ||
      !/^data\/[a-z0-9._/-]+$/i.test(path) ||
      path.split("/").includes("..")
    )
      throw Error("交付脚本路径无效");
    if (cache.has(path)) return cache.get(path);
    const job = new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = path;
      s.onload = () => Promise.resolve(s.ready).then(resolve, (error) => {
        cache.delete(path);
        s.remove();
        reject(error);
      });
      s.onerror = () => {
        s.remove();
        cache.delete(path);
        reject(Error("无法读取交付文件 " + path));
      };
      document.head.append(s);
    });
    cache.set(path, job);
    return job;
  }
  function catalogue() {
    const sealed = Array.isArray(window.L05Sealed) ? window.L05Sealed : [];
    const formal = Array.isArray(window.L05Catalog) ? window.L05Catalog : [];
    const same = (s, f) =>
      f.discipline === s.discipline &&
      f.runId === s.runId &&
      f.sha256 === s.sha256;
    const remaining = sealed.filter((s) => !formal.some((f) => same(s, f)));
    const delivered = formal.map((f) => {
      const s = sealed.find((record) => same(record, f));
      if (!s) return f;
      return {
        ...f,
        channel: "contract",
        sealSha256: s.sealSha256,
        nativeReadback: s.nativeReadback,
        producerReadbackPassed: s.producerReadbackPassed,
        readback: s.readback,
        reason: s.producerReadbackPassed === false ? s.reason : f.reason,
        humanAcceptance: s.humanAcceptance || f.humanAcceptance,
      };
    });
    return [...remaining, ...delivered]
      .map((item) => {
        const checks = (window.L05Admissions || []).filter(
          (check) =>
            same(check, item) &&
            (!item.contractSha256 ||
              check.contractSha256 === item.contractSha256),
        );
        return { ...item, admission: checks.at(-1) };
      })
      .sort(
        (a, b) =>
          (a.iteration ?? 0) - (b.iteration ?? 0) ||
          a.runId.localeCompare(b.runId, "zh-CN", { numeric: true }),
      );
  }
  function stages(s) {
    return (
      { first: "首跑", revised: "修订", revision: "修订", first_run: "首跑" }[
        s
      ] ||
      s ||
      "未注明"
    );
  }
  function setVersions(wanted) {
    const v = $("version");
    v.replaceChildren();
    if (floor() === "L01") {
      const r = regressions[$("discipline").value];
      v.append(option(r.revision, r.revision));
    } else {
      const choices = catalogue().filter(
        (e) => e.floor === "L05" && e.discipline === $("discipline").value,
      );
      if (!choices.length) v.append(option("", "待接入"));
      for (const e of choices)
        v.append(
          option(
            e.key,
            stages(e.stage) +
              " · " +
              (e.revision === e.runId ? e.runId : e.runId + " / " + e.revision) +
              (e.firstGeometry ? " · 首份几何" : "") +
              (e.modelReferences?.some(r=>r.kind==="support-surface-data")?" · 支承面参照":"") +
              (e.status === "no-model" ? " · 无模型" : ""),
          ),
        );
      if (wanted && choices.some((e) => e.key === wanted)) v.value = wanted;
      else if (choices.length)
        v.value = (
          choices.filter(e=>e.sha256 && e.sha256===window.L05Current?.[$("discipline").value]?.sha256).at(-1) ||
          choices.filter((e) => e.status !== "no-model").at(-1) ||
          choices.at(-1)
        ).key;
    }
    v.disabled = v.options.length < 2;
  }
  function empty(code, title, description, links = []) {
    $("empty").hidden = false;
    $("emptyCode").textContent = code;
    $("emptyTitle").textContent = title;
    $("emptyText").textContent = description;
    $("emptyLinks").replaceChildren(
      ...links.map(([text, href]) => link(text, href)),
    );
  }
  function resetPage() {
    scene?.destroy();
    evidence?.destroy();
    scene = null;
    evidence = null;
    selected = null;
    batch = null;
    issuesOpen = false;
    $("canvasSlot").replaceChildren();
    $("runWarning").hidden = true;
    $("details").hidden =
      $("objects").hidden =
      $("paper").hidden =
      $("camera").hidden =
        true;
    $("unitTag").textContent = $("cameraStatus").textContent = "";
    $("search").value = "";
    $("fieldFilter").value = "all";
    fieldsByGuid.clear();
    for (const b of document.querySelectorAll(".bar button")) {
      b.disabled = true;
      b.setAttribute("aria-expanded", "false");
    }
  }
  function versionLink(key, label) {
    const path = entry?.[key];
    if (!path || typeof path !== "string" || /^([a-z]+:|\/|\\\\)/i.test(path))
      return null;
    return link(label, path);
  }
  function info() {
    const p = $("infoContent");
    p.replaceChildren(node("h3", "本次网页查阅范围"));
    if (floor() === "L01") {
      const r = regressions[$("discipline").value];
      p.append(
        listFields([
          ["楼层与专业", r.name],
          ["冻结版本", r.revision],
          ["模型 SHA-256", r.hash],
          ["参照说明", r.info],
          ...($("discipline").value === "architecture"
            ? [
                [
                  "结构 R3 指纹",
                  "1e7709ffeba556894d890c9937a7bb4c160955c26b1ea79cf8f4f0871c980e2b",
                ],
              ]
            : []),
        ]),
      );
    } else if (entry) {
      p.append(
        listFields([
          ["专业 / 楼层", name() + " / L05"],
          ["阶段", stages(entry.stage)],
          ["版次", entry.revision],
          ["运行 ID", entry.runId],
          [
            entry.channel==="sealed"?"封存运行结果":"生成结果",
            {
              complete: "完成",
              partial: "部分完成",
              failed: "失败",
              unknown: "未知",
            }[entry.outcome] || entry.outcome,
          ],
          ["父运行", entry.parentRunId],
          ["契约声明的结果",entry.admission?.runOutcome],
          [
            "接入依据",
            entry.channel === "sealed"
              ? (entry.modelAbsent?"已封存无模型运行记录":"封存运行及模型独立读回")
              : "已核验交付契约",
          ],
          [
            "本版契约校验",
            entry.admission
              ? (entry.admission.status === "fail" ? "未通过" : "通过") +
                " · " +
                entry.admission.errorCount +
                " 个错误，" +
                entry.admission.warningCount +
                " 个警告"
              : null,
          ],
          ["封存指纹", entry.sealSha256 || entry.sealedSha256],
          ["与前版对照",entry.admission?.previousComparison?entry.admission.previousComparison.previousRunId+" · "+entry.admission.previousComparison.errorCount+" 个错误，"+entry.admission.previousComparison.warningCount+" 个警告，其中 GUID 变化 "+entry.admission.previousComparison.changedGuidsWarningCount+" 条":null],
          ["专业线读回说明", entry.reason],
          [
            "工程师验收",
            entry.humanAcceptance === "NOT_ASSESSED"
              ? "尚未核定"
              : entry.humanAcceptance,
          ],
          ["模型 SHA-256", entry.sha256 || "本次未产出模型"],
          ["契约 SHA-256", entry.contractSha256],
          [
            "待修契约 SHA-256",
            entry.admission?.status === "fail"
              ? entry.admission.contractSha256
              : null,
          ],
          ["输入指纹", entry.inputFingerprint],
          ["程序指纹", entry.programFingerprint],
          ["配置指纹", entry.configFingerprint],
          ["对象读回", batch?.counts],
        ]),
      );
      for (const [caption, value] of [
        ["实际输入及指纹", entry.inputs],
        [
          "程序与配置明细",
          [...(entry.programs || []), ...(entry.configs || [])],
        ],
        ["首跑与修订", entry.firstRun],
        ["人工干预记录", entry.interventions],
        ["引用模型", entry.modelReferences],
        ["独立审查引用", entry.reviews],
      ]) {
        if (value == null || (Array.isArray(value) && !value.length)) continue;
        const d = node("details");
        d.append(
          node("summary", caption),
          node("pre", JSON.stringify(value, null, 2)),
        );
        p.append(d);
      }
      for (const [key, label] of [
        ["receipt", "打开首跑或交付记录"],
        ["readback", "打开专业线读回"],
        ["nativeReadback", "打开网页独立读回记录"],
        ["contract", "打开交付契约"],
        ["model", "打开对应模型"],
      ]) {
        const a = versionLink(key, label);
        if (a) p.append(a, node("br"));
      }
      if (entry.admission?.report)
        p.append(link("查看本版契约校验报告", entry.admission.report));
      if(entry.admission?.previousComparison?.report)p.append(node("br"),link("查看含前版差异的校验报告",entry.admission.previousComparison.report));
    } else {
      p.append(
        node(
          "p",
          "当前专业未登记已读回的五层模型版本。生成与工程师独立核定分别交接。",
        ),
      );
    }
    p.append(
      node("h3", "冻结输入"),
      node(
        "p",
        "网页线先核对 R1 的 39 个冻结来源，随后核对 R2 的 63 个来源。每次生成实际使用的输入和程序指纹以该批次的交付记录为准。",
      ),
      listFields([
        [
          "manifest-R2.json",
          "af1151391a031da074b2725fbee210321c49916025351e9122eae054de603a04",
        ],
        [
          "manifest-R1.json",
          "7d98db46a4216ee1f66af1297901cd3ec0e67d8ddb246b5cf800dd1030ab3a81",
        ],
        [
          "freeze-receipt.json",
          "38a2b4f9d8101ca409f7f317e6fe47d1410f2ef39dfe5bc40fffe85f5f9becd2",
        ],
      ]),
      link("查看本页所收录的版本与读回统计", "versions.json"),
    );
    $("info").showModal();
  }
  function menuState() {
    for (const [which, id] of [
      ["layers", "objects"],
      ["issues", "details"],
      ["paper", "paper"],
    ]) {
      const b = document.querySelector('.bar [data-action="' + which + '"]');
      b.setAttribute(
        "aria-expanded",
        String(
          which === "issues" ? issuesOpen && !$(id).hidden : !$(id).hidden,
        ),
      );
    }
  }
  function mobileScroll(el) {
    if (matchMedia("(max-width:760px)").matches && !el.hidden)
      el.scrollIntoView({ block: "start" });
  }
  function pick(o, preserveRoute = false) {
    if (!preserveRoute) {
      const url = new URL(location.href);
      if (o) url.searchParams.set("object", o.guid);
      else url.searchParams.delete("object");
      url.searchParams.delete("source");
      url.searchParams.delete("field");
      try { history.replaceState(null, "", url); } catch {}
    }
    selected = o;
    issuesOpen = false;
    scene?.select(o?.guid || null);
    evidence?.showObject(o);
    $("details").hidden = !o;
    $("detailActions").replaceChildren();
    $("detailsTitle").textContent = "对象属性";
    if (o) {
      const prefix = node("section");
      prefix.className = "native-identity";
      prefix.append(
        node("h3", o.name || o.id || o.guid),
        listFields([
          ["构件 ID", (o.componentIds || []).join("、") || "未绑定"],
          ["原记录编号", o.legacyId],
          ["Rhino GUID", o.guid],
          ["图层", o.layer],
          ["原生几何", o.geometryType],
          ["显示类型", kind(o)],
        ]),
      );
      $("detailContent").prepend(prefix);
      if (o.kind !== "other")
        $("detailActions").append(action("定位当前对象", "frame"));
      $("detailActions").append(action("查看对应图纸", "show-paper"));
      mobileScroll($("details"));
    }
    menuState();
  }
  function kind(o) {
    return (
      {
        mesh: o.solid ? "闭合几何" : "网格 / 开放面",
        curve: "定位或原生曲线",
        point: "点",
        other: "仅对象记录",
      }[o.kind] || o.kind
    );
  }
  function renderObjects() {
    if (!batch) return;
    const term = $("search").value.trim().toLowerCase(),
      filter = $("fieldFilter").value;
    const list = batch.objects.filter((o) => {
      const fields = fieldsByGuid.get(o.guid) || [];
      if (
        filter === "inferred" &&
        !fields.some(
          (f) => f.sourceStatus === "inferred" || f.status === "INFERRED",
        )
      )
        return false;
      if (
        filter === "read" &&
        !fields.some(
          (f) => f.readBack === true || f.status === "本对象字段已读回",
        )
      )
        return false;
      if (filter === "xy" && !["curve", "point"].includes(o.kind)) return false;
      if (!term) return true;
      return [
        o.id,
        o.guid,
        o.name,
        o.layer,
        ...(o.componentIds || []),
        ...Object.entries(o.attributes || {}).flat(),
        JSON.stringify(fields),
      ].some((v) =>
        String(v ?? "")
          .toLowerCase()
          .includes(term),
      );
    });
    $("matches").textContent = list.length + " 个匹配对象";
    const rows = list.map((o) => {
      const b = node("button", o.name || o.id || o.guid);
      b.type = "button";
      b.dataset.guid = o.guid;
      b.append(node("small", (o.id || "未给出构件编号") + " · " + kind(o)));
      return b;
    });
    $("results").replaceChildren(...rows);
  }
  function modelLayers() {
    const el = $("layers");
    el.replaceChildren();
    shownLayers = new Set(scene.layers);
    for (const l of scene.layers) {
      const lab = node("label"),
        box = node("input");
      box.type = "checkbox";
      box.checked = true;
      box.onchange = () => {
        scene.setLayer(l, box.checked);
        if (box.checked) shownLayers.add(l);
        else shownLayers.delete(l);
      };
      lab.append(
        box,
        document.createTextNode(l),
        node(
          "span",
          batch.objects.filter((o) => (o.layer || "未记录图层") === l).length,
        ),
      );
      el.append(lab);
    }
    renderObjects();
  }
  function paper(show) {
    $("paper").hidden = !show;
    if (show) $("objects").hidden = true;
    evidence?.showPaper(show ? $("paperContent") : null);
    menuState();
    if (show) mobileScroll($("paper"));
  }
  function chooseGuid(guid, preserveRoute = false) {
    const o =
      batch?.objects.find((x) => x.guid === guid) ||
      batch?.objects.find((x) => x.id === guid);
    if (!o) return;
    const l = o.layer || "未记录图层";
    if (!shownLayers.has(l)) {
      scene.setLayer(l, true);
      shownLayers.add(l);
      for (const box of $("layers").querySelectorAll("input"))
        if (box.parentElement.childNodes[1].textContent === l)
          box.checked = true;
    }
    pick(o, preserveRoute);
    scene.frame(o);
  }
  async function selectBatch(focus) {
    const target = focus?.object ? focus : null;
    const ticket = ++epoch;
    resetPage();
    entry = null;
    $("title").textContent =
      floor() === "L05" ? "五层成果阅览" : "一层回归样本";
    $("floorTag").textContent = floor();
    $("viewTag").textContent = floor() + " / " + name();
    $("workspaceName").textContent = name() + "模型";
    const url = new URL(location.href);
    for (const key of ["object","field","source"]) {
      if (target?.[key]) url.searchParams.set(key, target[key]);
      else url.searchParams.delete(key);
    }
    url.searchParams.set("floor", floor());
    url.searchParams.set("discipline", $("discipline").value);
    const chosen = catalogue().find((record) => record.key === $("version").value);
    if (floor() === "L05" && chosen) url.searchParams.set("run", chosen.runId);
    else url.searchParams.delete("run");
    if ($("version").value) url.searchParams.set("version", $("version").value);
    else url.searchParams.delete("version");
    try {
      history.replaceState(null, "", url);
    } catch {}
    if (floor() === "L01") {
      const r = regressions[$("discipline").value];
      empty("REGRESSION · L01", r.name, r.info, r.links);
      $("stageStatus").textContent = "已核对回归入口";
      $("batchLabel").textContent =
        r.revision + " · 原模型 SHA-256 " + r.hash.slice(0, 12);
      return;
    }
    entry =
      catalogue().find(
        (e) =>
          e.key === $("version").value &&
          e.discipline === $("discipline").value &&
          e.floor === "L05",
      ) || null;
    if (!entry) {
      const good = Array.isArray(window.L05Catalog);
      empty(
        "L05 / " + $("discipline").value.toUpperCase(),
        good ? "五层" + name() + "模型待接入" : "交付索引读取失败",
        good
          ? "收到本专业的模型、交付契约和独立读回后，此处显示对应版次。"
          : "请检查同目录下的 data/catalog.js。",
      );
      $("stageStatus").textContent = good
        ? "尚无可选的模型版次"
        : "索引读取失败";
      $("batchLabel").textContent = "1# 楼 · 五层独立验证";
      return;
    }
    $("batchLabel").textContent = [
      entry.runId,
      entry.revision,
      stages(entry.stage),
    ]
      .filter(Boolean)
      .join("　/　");
    const announced=window.L05Current?.[entry.discipline]?.inProgress;
    if(announced&&!catalogue().some(e=>e.discipline===entry.discipline&&e.runId===announced)){
      $("batchLabel").textContent+="　·　"+announced+" 在制，待接入";
    }
    const surfaces=entry.modelReferences?.filter(r=>r.kind==="support-surface-data")||[];
    if(surfaces.length)$("batchLabel").textContent+="　·　结构支承面 "+surfaces.map(r=>r.version).join("、");
    const latest = catalogue()
      .filter(
        (e) => e.floor === entry.floor && e.discipline === entry.discipline,
      )
      .at(-1);
    if (latest && latest.key !== entry.key && latest.status === "no-model") {
      $("batchLabel").textContent +=
        "　·　另有 " + latest.runId + " 无模型记录，可切换查看";
    }
    if (
      entry.producerReadbackPassed === false ||
      (entry.reason && entry.outcome === "partial") ||
      entry.admission?.status === "fail"
    ) {
      $("runWarning").hidden = false;
      $("runWarning").textContent = [
        entry.reason ||
          (entry.producerReadbackPassed === false ? "专业线复核未通过。" : ""),
        entry.admission?.status === "fail"
          ? "契约校验未通过（" +
            entry.admission.errorCount +
            " 个错误），保留封存实读。"
          : "",
      ]
        .filter(Boolean)
        .join(" ");
    }
    empty("L05 / READBACK", "正在读取模型", entry.revision);
    $("stageStatus").textContent = "加载中";
    try {
      if (entry.status !== "no-model") {
        await Promise.all([stableScript(entry.script),stableScript("data/printed-sheets.js")]);
      }
      let evidenceState = "";
      if (entry.evidenceScript) {
        try {
          await stableScript(entry.evidenceScript);
        } catch {
          evidenceState = " · 图据包待接";
        }
      }
      if (ticket !== epoch) return;
      if (entry.status === "no-model") {
        if (
          !entry.modelAbsent ||
          entry.sha256 ||
          !/^[0-9a-f]{64}$/i.test(
            entry.channel === "sealed"
              ? entry.sealSha256 || entry.sealedSha256
              : entry.contractSha256,
          )
        )
          throw Error("无模型记录与契约身份不一致");
        evidence = window.L05Evidence.mount($("detailContent"), {
          batch: entry,
          onPick: () => {},
          onSource:()=>paper(true),
        });
        empty(
          "L05 / " + stages(entry.stage),
          "本批次未交付模型",
          entry.reason ||
            "此次运行未产出可读回的 .3dm。首次结果及原因见交付记录。",
        );
        for (const asset of entry.resultEvidence || [])
          if (asset.path)
            $("emptyLinks").append(link("查看 " + asset.id, asset.path));
        $("stageStatus").textContent =
          "已记录该次运行 · 无可显示模型" + evidenceState;
        for (const cmd of ["issues", "paper"])
          document.querySelector('.bar [data-action="' + cmd + '"]').disabled =
            false;
        return;
      }
      const b = window.L05Models?.[entry.key];
      if (
        !b ||
        b.floor !== "L05" ||
        b.discipline !== entry.discipline ||
        b.revision !== entry.revision ||
        b.runId !== entry.runId ||
        b.stage !== entry.stage ||
        !Array.isArray(b.objects) ||
        !/^[0-9a-f]{64}$/i.test(entry.sha256) ||
        b.sha256?.toLowerCase() !== entry.sha256.toLowerCase()
      )
        throw Error("模型指纹或专业、楼层、版本字段与交付索引不一致");
      if (
        b.objects.some((o) => !o.guid) ||
        new Set(b.objects.map((o) => o.guid.toLowerCase())).size !==
          b.objects.length
      )
        throw Error("读回对象缺少 GUID 或 GUID 重复");
      batch = b;
      const bundle = window.L05Evidence.forDiscipline(b.discipline).find(
        (p) =>
          p.runId === b.runId &&
          p.stage === b.stage &&
          (p.modelSha256 || p.sha256) === b.sha256 &&
          (!p.contractSha256 || p.contractSha256 === entry.contractSha256),
      );
      fieldsByGuid = new Map(
        (bundle?.objects || []).map((r) => [r.guid, r.fields || []]),
      );
      const canvas = node("canvas");
      canvas.id = "model";
      canvas.tabIndex = 0;
      canvas.setAttribute(
        "aria-label",
        "三维模型。拖动旋转，Shift 拖动平移，滚轮缩放，点击查看对象。",
      );
      $("canvasSlot").replaceChildren(canvas);
      evidence = window.L05Evidence.mount($("detailContent"), {
        batch: b,
        onPick: chooseGuid,
        onSource:()=>paper(true),
      });
      scene = new FloorScene(canvas, b, pick, ({ visible, zoom, focused }) => {
        $("cameraStatus").textContent =
          visible +
          " 个对象可见　·　" +
          (focused ? "构件邻域 " : "整层 ") +
          Math.round(100 * zoom) +
          "%";
      });
      modelLayers();
      $("unitTag").textContent = b.units || "单位未记录";
      $("empty").hidden = !!scene.drawable;
      $("camera").hidden = !scene.drawable;
      if (!scene.drawable)
        empty(
          "L05 / " + stages(entry.stage),
          "本版本无可显示几何",
          "可在对象索引和待核与缺项中查看实际读回记录。",
        );
      $("stageStatus").textContent =
        stages(entry.stage) +
        " · " +
        b.objects.length +
        " 个原生对象 · " +
        scene.drawable +
        " 个可绘" +
        (entry.channel === "sealed"
          ? entry.admission?.status === "fail"
            ? " · 封存实读，契约未通过"
            : " · 封存实读，待契约核对"
          : " · 契约已比对") +
        (entry.outcome === "partial"
          ? " · 部分生成"
          : entry.outcome === "failed"
            ? " · 上游运行失败"
            : "") +
        evidenceState;
      for (const btn of document.querySelectorAll(".bar button"))
        btn.disabled = false;
      if (target) {
        const matches = batch.objects.filter(o => o.guid === target.object || o.id === target.object);
        if (matches.length === 1) {
          chooseGuid(matches[0].guid, true);
          if (target.field) {
            const rows = [...$("detailContent").querySelectorAll("details[data-field-name]")];
            const field = target.field.replace(/^parameter\./, "");
            const row = rows.find(r => r.dataset.fieldName === target.field) ||
                        rows.find(r => r.dataset.fieldName === field && r.dataset.fieldKind === "parameter") ||
                        rows.find(r => r.dataset.fieldName === "parameter." + field);
            if (row) row.open = true;
          }
          if (target.source) evidence.focusReference(target.source);
        } else {
          $("objects").hidden = false;
          $("search").value = target.object;
          renderObjects(); menuState();
          $("stageStatus").textContent += matches.length ? " · 此编号有多个对象，请选择" : " · 此版无唯一匹配，请核对编号";
        }
      }
    } catch (err) {
      if (ticket !== epoch) return;
      resetPage();
      empty("L05 / ERROR", "这一版未能载入", err.message);
      $("stageStatus").textContent = "加载失败 · 保留版本记录";
    }
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.guid) {
      chooseGuid(b.dataset.guid);
      return;
    }
    switch (b.dataset.action) {
      case "layers":
        $("objects").hidden = !$("objects").hidden;
        if (!$("objects").hidden) {
          if (!$("paper").hidden) paper(false);
          $("search").focus();
        }
        menuState();
        break;
      case "issues":
        if (issuesOpen) {
          pick(null);
        } else {
          selected = null;
          scene?.select(null);
          issuesOpen = true;
          $("detailsTitle").textContent = "待核与缺项";
          $("detailActions").replaceChildren();
          $("details").hidden = false;
          evidence?.showIssues();
          menuState();
          mobileScroll($("details"));
        }
        break;
      case "clear":
        pick(null);
        break;
      case "paper":
        paper($("paper").hidden);
        break;
      case "show-paper":
        paper(true);
        break;
      case "frame":
        if (selected) scene?.frame(selected);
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
    }
  });
  $("search").addEventListener("input", renderObjects);
  $("fieldFilter").onchange = renderObjects;
  for (const id of ["floor", "discipline"])
    $(id).onchange = () => {
      setVersions();
      selectBatch();
    };
  $("version").onchange = selectBatch;
  $("about").onclick = info;
  $("refresh").onclick = () => location.reload();
  const params = new URL(location.href).searchParams;
  $("floor").value = params.get("floor") === "L01" ? "L01" : "L05";
  const directRun = catalogue().find((record) => record.runId === params.get("run"));
  const requested = directRun?.discipline || params.get("discipline");
  const available = catalogue().filter(
    (e) => e.floor === "L05" && e.status !== "no-model",
  );
  $("discipline").value =
    requested in professional
      ? requested
      : floor() === "L05" &&
          !available.some((e) => e.discipline === "structure") &&
          available.some((e) => e.discipline === "architecture")
        ? "architecture"
        : "structure";
  setVersions(directRun?.key || params.get("version"));
  const focus = directRun && params.get("object") ? Object.fromEntries(
    ["object","field","source"].map(key=>[key,params.get(key)])) : null;
  selectBatch(focus);
})();
