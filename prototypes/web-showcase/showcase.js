(() => {
  "use strict";

  const root = document.getElementById("app");
  const names = { A: "建筑作品集", B: "深色模型台", C: "图纸阅览室" };
  const project = "仁寿县普惠型养老项目（一期）";
  const icons = {
    logo: '<path d="M2 17 13 5l9 5v10l-9-5-5 5z" fill="currentColor" stroke="none"/><path d="m2 13 10-11 10 5M2 20v2l6 1 5-5 9 5" fill="none" stroke-width="1.5"/>',
    cube: '<path d="m3 7 9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10"/>',
    layers: '<path d="m3 8 9-5 9 5-9 5zM3 12l9 5 9-5M3 16l9 5 9-5"/>',
    compare:
      '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16M6 8h3M6 11h3"/>',
    index:
      '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7 8h2m3 0h5M7 12h2m3 0h5M7 16h2m3 0h5"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-11v1"/>',
    eye: '<path d="M2 12s3.4-6 10-6 10 6 10 6-3.4 6-10 6-10-6-10-6z"/><circle cx="12" cy="12" r="2.4"/>',
    hidden:
      '<path d="M3 3l18 18M10 6c6-1 10 4 12 6-1 2-2 3-4 4M6 7c-2 1-3 3-4 5 3 4 7 7 13 6"/>',
    close: '<path d="m6 6 12 12M18 6 6 18"/>',
    down: '<path d="m6 9 6 6 6-6"/>',
    rotate:
      '<ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(-35 12 12)"/><ellipse cx="12" cy="12" rx="4" ry="9" transform="rotate(-35 12 12)"/>',
    hand: '<path d="M8 12V6a1.4 1.4 0 0 1 3 0v5-7a1.4 1.4 0 0 1 3 0v7-5a1.4 1.4 0 0 1 3 0v6-3a1.4 1.4 0 0 1 3 0v6c0 4-3 7-7 7-3 0-5-2-7-5l-3-5c-1-2 1-3 3-2z"/>',
    plus: '<path d="M5 12h14M12 5v14"/>',
    minus: '<path d="M5 12h14"/>',
    fit: '<path d="M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5"/><path d="m8 10 4-2 4 2v5l-4 2-4-2z"/>',
    plan: '<path d="M3 4h18v16H3zM3 10h9V4m0 6v6h9m-10 0v4"/>',
    front: '<path d="M3 7h18v13H3zM3 11h18m-13 0v9m8-9v9"/>',
    mouse:
      '<rect x="6" y="2" width="12" height="20" rx="6"/><path d="M12 6v4"/>',
    panel:
      '<rect x="3" y="4" width="18" height="16" rx="1.5"/><path d="M9 4v16"/>',
    sheet: '<path d="M5 2h10l4 4v16H5zM14 2v5h5M8 12h8M8 16h6"/>',
    flag: '<path d="M5 21V3m0 1c4-3 8 3 14 0v9c-6 3-10-3-14 0"/>',
    tint: '<path d="m12 3 9 16H3z"/><path d="m12 3-3 16h12z" fill="currentColor" stroke="none" opacity=".55"/>',
    inspect: '<path d="m4 3 5 16 3-6 7-2z"/>',
    search: '<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',
    book: '<path d="M3 5c3-1 6-1 9 1 3-2 6-2 9-1v14c-3-1-6-1-9 1-3-2-6-2-9-1zM12 6v14"/>',
  };
  const icon = (key, cls = "") =>
    '<svg class="icon ' +
    cls +
    '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    icons[key] +
    "</svg>";
  const escape = (value) =>
    String(value ?? "").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
  const $ = (selector) => root.querySelector(selector);
  const $$ = (selector) => [...root.querySelectorAll(selector)];
  const initialTheme = () =>
    names[location.hash.slice(1).toUpperCase()]
      ? location.hash.slice(1).toUpperCase()
      : "B";
  const viewNames = { iso: "轴测", plan: "俯视", front: "正视", free: "自由" };
  const viewEn = {
    iso: "AXONOMETRIC",
    plan: "PLAN",
    front: "ELEVATION",
    free: "ORBIT",
  };
  const statuses = {
    DRAWING: "按图建模",
    LINK_REVIEW: "连接待核",
    SECTION_REVIEW: "截面待核",
    Z_REVIEW: "标高待核",
  };
  const b = (act, key, label, options = "") =>
    '<button type="button" data-action="' +
    act +
    '" ' +
    options +
    ">" +
    icon(key) +
    "<span>" +
    label +
    "</span></button>";
  const ib = (act, key, label) =>
    '<button type="button" class="icon-btn" data-action="' +
    act +
    '" title="' +
    label +
    '" aria-label="' +
    label +
    '">' +
    icon(key) +
    "</button>";
  const total = Object.keys(R2Model.objects).length;
  const objects = Object.values(R2Model.objects);
  let theme,
    model,
    source,
    selected = null,
    comparing = false,
    showLayers,
    mode = "orbit";
  let singleViewLayers;
  let shown = new Set();
  let opener;
  let desk,
    deskOpen = false,
    tint = false,
    evidence = null,
    findingSelection = false;
  let locatorResize,
    locatorFrame = 0,
    projectedLocators = [];

  function header() {
    if (theme === "B")
      return (
        '<header class="mast model-mast"><div class="brand"><span class="brand-mark">' +
        icon("logo") +
        '</span><span>建筑图集<small>MODEL ATLAS</small></span></div><span class="mast-divider"></span><span class="model-project">' +
        project +
        '</span><nav class="model-switch" aria-label="专业模型"><a class="whole-building-link" href="whole-building/index.html">整栋实验</a><span aria-current="page">结构 · 一层 R2</span><a href="architecture/index.html">建筑 · 基础至一层</a><a href="l05/index.html?run=L05-I1">结构 · 五层</a><a href="l05/index.html?run=L05-A10">建筑 · 五层</a></nav>' +
        '<nav class="desk-nav" aria-label="项目导航"><a href="选型对照.html">首轮样张</a>' +
        b("guide", "info", "样本说明") +
        "</nav></header>"
      );
    return (
      '<header class="mast"><div class="brand"><span class="brand-mark">' +
      icon("logo") +
      '</span><span>建筑图集<small>MODEL ATLAS</small></span></div><span class="mast-divider"></span><span class="mast-project">项目成果展示</span><nav class="styles" aria-label="展示样式"><span class="style-label">样式选型</span>' +
      Object.entries(names)
        .map(
          ([key, name]) =>
            '<a href="#' +
            key +
            '" data-style="' +
            key +
            '" ' +
            (key === theme ? 'aria-current="page"' : "") +
            "><b>" +
            key +
            "</b><span>" +
            name +
            "</span></a>",
        )
        .join("") +
      "</nav>" +
      ib("guide", "info", "样本说明") +
      "</header>"
    );
  }
  function heading() {
    if (theme === "C")
      return (
        '<section class="sheet-title"><div class="sheet-name"><div class="kicker"><i></i>结构专业图集</div><h1>一层结构模型阅览</h1></div><dl class="title-fields"><div><dt>项目名称</dt><dd>' +
        project +
        '</dd></div><div><dt>楼栋 / 楼层</dt><dd>1# 楼 / L01</dd></div><div><dt>模型范围</dt><dd>结构全层</dd></div></dl><div class="revision"><small>版次</small><strong>R2</strong></div></section>'
      );
    if (theme === "B")
      return (
        '<section class="console-title console-intro"><div><div class="kicker"><i></i>1# 楼<span>/</span>L01<span>/</span>结构专业</div><div class="console-heading"><h1>一层结构模型</h1><span class="version">R2</span></div></div><div class="issue-overview"><div class="overview-caption">问题排查 <span>结构全层 · 建筑代表区</span></div><div class="overview-tiles">' +
        FindingDesk.overview
          .map(
            (item) =>
              '<button type="button" data-open-kind="' +
              item.kind +
              '" title="查看' +
              item.label +
              '">' +
              FindingDesk.marker(item.kind) +
              "<span>" +
              item.label +
              "</span><strong>" +
              item.count +
              "</strong></button>",
          )
          .join("") +
        "</div></div></section>"
      );
    return (
      '<section class="atlas-title"><div><div class="kicker"><i></i>' +
      project +
      '</div><h1>一层结构模型<span class="title-stop">.</span></h1><p>1# 楼<span class="slash">/</span>结构专业<span class="slash">/</span>基础至一层</p></div><div class="numbers"><div><small>模型实体</small><strong>' +
      total +
      "</strong></div><div><small>楼层编号</small><strong>L01</strong></div><div><small>模型版次</small><strong>R2</strong></div></div></section>"
    );
  }
  function tabs() {
    return (
      '<div class="display-tabs" aria-label="展示模式">' +
      b("model", "cube", "三维模型", 'aria-pressed="true"') +
      b("compare", "compare", "图模对照", 'aria-pressed="false"') +
      "</div>"
    );
  }
  function toolbar() {
    const title =
      theme === "C" ? "阅览工具" : theme === "B" ? "模型视口" : "模型展厅";
    return (
      '<div class="workbar"><div class="work-label">' +
      icon(theme === "C" ? "sheet" : "cube") +
      "<strong>" +
      title +
      "</strong><small>" +
      { A: "MODEL GALLERY", B: "VIEWPORT", C: "SHEET VIEW" }[theme] +
      '</small></div><div class="work-actions">' +
      tabs() +
      (theme === "B"
        ? b("tint", "tint", "问题着色", 'aria-pressed="false"') +
          b(
            "findings",
            "flag",
            "问题排查",
            'aria-controls="findingsPane" aria-expanded="false"',
          )
        : "") +
      (theme === "C" ? b("layers", "layers", "构件图层") : "") +
      b("catalog", "index", "构件索引", 'class="catalog-tool" aria-label="构件索引"') +
      "</div></div>"
    );
  }
  function layerPane() {
    return (
      '<aside class="layer-pane" id="layerPane"><div class="side-top"><h2>' +
      icon("layers") +
      (theme === "B" ? "图层管理" : "构件图例") +
      "</h2>" +
      ib("layers", "panel", "收起构件图例") +
      '</div><div class="layer-meta"><span>构件类型</span><span>实体数</span></div><div id="layerRows"></div><div class="layer-foot"><span class="status-dot"></span><span id="layerCount"></span></div><div class="plan-slot"><button class="plan-card" data-action="plan" title="切换模型至俯视"><canvas id="planPreview" aria-hidden="true"></canvas><span>平面预览 <small>L01</small></span></button></div></aside>'
    );
  }
  function navTools() {
    return (
      '<div class="camera-tools" aria-label="相机工具">' +
      ib("orbit", "rotate", "旋转模型") +
      ib("pan", "hand", "平移模型") +
      "<i></i>" +
      ib("zoomOut", "minus", "缩小模型") +
      ib("zoomIn", "plus", "放大模型") +
      "<i></i>" +
      ib("reset", "fit", "恢复初始视角") +
      "</div>"
    );
  }
  function stage() {
    return (
      '<section class="model-stage" aria-label="三维模型"><canvas id="model" tabindex="0" aria-label="可旋转的 R2 结构模型，拖动旋转、滚轮缩放、点击选取实体"></canvas><div class="viewport-top"><button class="layer-reopen" type="button" data-action="layers" title="展开构件图例">' +
      icon("layers") +
      '<span>图例</span></button><div class="angle-control">' +
      icon("cube") +
      '<select id="angle" aria-label="模型视角"><option value="iso">轴测视图</option><option value="plan">俯视图</option><option value="front">正视图</option><option value="free" hidden>自由视角</option></select>' +
      icon("down") +
      '</div></div><div class="view-code"><span class="view-cross">⌖</span><span id="viewEn"></span></div>' +
      (theme === "B"
        ? '<canvas id="locatorLayer" aria-hidden="true"></canvas><div class="risk-key" role="status">' +
          FindingDesk.tag("review") +
          FindingDesk.tag("assumed") +
          '<span class="finding-tag">' +
          FindingDesk.marker("missing") +
          '候选定位线</span></div><span class="locator-caption" hidden></span>'
        : "") +
      navTools() +
      '<div class="zoom-meter"><span id="zoomValue">100%</span></div><svg id="triad" viewBox="0 0 72 68" aria-label="随模型旋转的坐标轴"></svg></section>'
    );
  }
  function stageFooter() {
    return (
      '<div class="stage-footer"><span><i class="status-dot"></i><b id="visibleCount"></b> 个实体可见</span><span>' +
      icon("mouse") +
      '拖动旋转<span class="sep">·</span>Shift 拖动平移<span class="sep">·</span>滚轮缩放</span><span class="unit">工程坐标 <b>mm</b></span></div>'
    );
  }
  function footer() {
    return (
      '<footer><span><i></i>1# 楼<span class="sep">/</span>结构全层 R2</span><button type="button" data-action="guide">' +
      icon("book") +
      "样本与来源</button></footer>"
    );
  }
  function mount() {
    const canvas = $("#model"),
      drawing = source ? $("#sourcePane") : null;
    if (evidence) {
      source?.select(selected?.id ?? null);
      evidence = null;
      comparing = false;
    }
    locatorResize?.disconnect();
    projectedLocators = [];
    theme = initialTheme();
    singleViewLayers = theme === "A";
    desk = null;
    deskOpen = false;
    tint = false;
    showLayers = !comparing && singleViewLayers;
    if (!model) shown = new Set(R2Model.layers.map((l) => l.key));
    document.body.dataset.theme = theme;
    document.title = names[theme] + " · 1# 楼一层结构";
    root.innerHTML =
      header() +
      "<main>" +
      heading() +
      '<article class="workspace">' +
      toolbar() +
      '<div class="scene-wrap"><div class="scene-layout">' +
      (theme === "B"
        ? '<aside id="findingsPane" aria-label="问题排查" hidden></aside>'
        : "") +
      layerPane() +
      '<div class="view-pair">' +
      stage() +
      '<section id="sourcePane" aria-label="原图来源对照" hidden></section><section id="findingSourcePane" aria-label="建筑代表区证据" hidden></section></div><aside id="inspector" tabindex="-1" hidden></aside></div></div>' +
      stageFooter() +
      "</article>" +
      footer() +
      '</main><dialog id="dialog"><div id="dialogBody"></div></dialog>';
    layers();
    if (canvas) {
      $("#model").replaceWith(canvas);
      if (drawing) $("#sourcePane").replaceWith(drawing);
      model.setTheme(theme);
      model.setObjectColors();
    } else {
      model = R2Model.create($("#model"), {
        theme,
        onSelect: pick,
        onCamera: updateCamera,
        onOverlayPick: pickLocator,
      });
    }
    if (theme === "B") {
      desk = FindingDesk.create($("#findingsPane"), {
        onClose: () => openDesk(false),
        onList: updateControls,
        onRecord: (r) => {
          findingSelection = true;
          try {
            model.select(null);
          } finally {
            findingSelection = false;
          }
          model.fitScene();
          if (comparing) {
            if (r.embedHref || r.sheet || r.objectIds?.length)
              showFindingSource(r);
            else setCompare(false);
          }
        },
        onPick: (id) => {
          findingSelection = true;
          try {
            selectById(id);
            model.frameObject(id);
          } finally {
            findingSelection = false;
          }
        },
        onLocate: (r) =>
          model.framePath(r.locatorPaths.flatMap((path) => path.points)),
        onCompare: showFindingSource,
      });
      locatorResize = new ResizeObserver(refreshLocators);
      locatorResize.observe($("#model"));
    }
    updateCamera(model.getCamera());
    $("#angle").addEventListener("change", (e) => model.view(e.target.value));
    $("#dialog").addEventListener("click", (e) => {
      if (e.target === $("#dialog")) closeDialog();
    });
    $("#dialog").addEventListener(
      "close",
      () => opener?.isConnected && opener.focus(),
    );
    pick(selected, false);
    drawPlan();
  }
  function updateControls() {
    $(".workspace").classList.toggle("layers-open", showLayers);
    $(".workspace").classList.toggle("comparing", comparing);
    $(".workspace").classList.toggle("has-selection", !!selected);
    $(".workspace").classList.toggle("desk-open", deskOpen);
    $(".workspace").classList.toggle("tinted", tint);
    if (desk) {
      $("#findingsPane").hidden = !deskOpen;
      $('[data-action="findings"]').setAttribute(
        "aria-expanded",
        String(deskOpen),
      );
      $('[data-action="tint"]').setAttribute("aria-pressed", String(tint));
      const active = deskOpen ? desk.active() : null;
      const canCompare =
        !active || active.embedHref || active.sheet || active.objectIds?.length;
      const compare = $('[data-action="compare"]');
      compare.disabled = !canCompare;
      compare.title = canCompare ? "展开图模对照" : "此资料事项请查看来源记录";
    }
    $$(
      "#layerPane button[data-action=layers],.layer-reopen,.workbar button[data-action=layers]",
    ).forEach((el) => el.setAttribute("aria-expanded", String(showLayers)));
    $('[data-action="model"]').setAttribute("aria-pressed", String(!comparing));
    $('[data-action="compare"]').setAttribute(
      "aria-pressed",
      String(comparing),
    );
    $('[data-action="orbit"]').setAttribute(
      "aria-pressed",
      String(mode === "orbit"),
    );
    $('[data-action="pan"]').setAttribute(
      "aria-pressed",
      String(mode === "pan"),
    );
    $("#sourcePane").hidden = !comparing || !!evidence?.embedHref;
    $("#findingSourcePane").hidden = !comparing || !evidence?.embedHref;
    $("#inspector").hidden = !selected;
    refreshLocators();
  }
  function refreshLocators() {
    if (locatorFrame) return;
    locatorFrame = requestAnimationFrame(() => {
      locatorFrame = 0;
      const canvas = $("#locatorLayer");
      if (!canvas || !model) return;
      const width = canvas.clientWidth,
        height = canvas.clientHeight;
      if (!width || !height) return;
      const dpr = Math.min(2.5, window.devicePixelRatio || 1);
      if (canvas.width !== Math.round(width * dpr))
        canvas.width = Math.round(width * dpr);
      if (canvas.height !== Math.round(height * dpr))
        canvas.height = Math.round(height * dpr);
      const ctx = canvas.getContext("2d");
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, width, height);
      const active = deskOpen ? desk?.active() : null;
      const records = tint
        ? FindingDesk.records.filter((r) => r.locatorPaths?.length)
        : active?.locatorPaths?.length
          ? [active]
          : [];
      projectedLocators = [];
      for (const r of records) {
        const isActive = active?.id === r.id;
        for (const path of r.locatorPaths) {
          const points = model.projectPath(path.points);
          if (points.length < 2) continue;
          projectedLocators.push({ id: r.id, points });
          ctx.beginPath();
          points.forEach(([x, y], i) =>
            i ? ctx.lineTo(x, y) : ctx.moveTo(x, y),
          );
          ctx.setLineDash([]);
          ctx.strokeStyle = isActive ? "#392523" : "#302521";
          ctx.lineWidth = isActive ? 4.4 : 2.9;
          ctx.stroke();
          ctx.setLineDash([5, 3]);
          ctx.strokeStyle = isActive ? "#ffd3b6" : "#e99585";
          ctx.lineWidth = isActive ? 2.8 : 1.7;
          ctx.stroke();
        }
      }
      const caption = $(".locator-caption");
      caption.hidden = !active?.locatorPaths?.length;
      caption.textContent = caption.hidden
        ? ""
        : active.id + " · 候选定位线（非实体）";
    });
  }
  function pickLocator(x, y) {
    if (theme !== "B" || !projectedLocators.length) return false;
    let nearest = null,
      distance = 5;
    for (const entry of projectedLocators) {
      for (let i = 1; i < entry.points.length; i++) {
        const [a, b] = entry.points[i - 1],
          [c, d] = entry.points[i];
        const dx = c - a,
          dy = d - b,
          t = Math.min(
            1,
            Math.max(
              0,
              ((x - a) * dx + (y - b) * dy) / (dx * dx + dy * dy || 1),
            ),
          );
        const dist = Math.hypot(x - a - t * dx, y - b - t * dy);
        if (dist < distance) {
          nearest = entry.id;
          distance = dist;
        }
      }
    }
    if (!nearest) return false;
    openDesk(true);
    desk.show(nearest);
    return true;
  }
  function updateCamera(c) {
    if (!c) return;
    refreshLocators();
    $("#angle").value = c.view;
    $("#viewEn").textContent = viewEn[c.view] || "ORBIT";
    $("#zoomValue").textContent = Math.round(c.zoom * 100) + "%";
    if (c.axes) {
      const colors =
        theme === "B"
          ? ["#df8d77", "#a8c590", "#88a7d0"]
          : ["#af6b53", "#76845c", "#637d9a"];
      $("#triad").innerHTML =
        Object.entries(c.axes)
          .map(([key, v], i) => {
            const x = 34 + v[0] * 21,
              y = 35 + v[1] * 21;
            return (
              '<path d="M34 35L' +
              x +
              " " +
              y +
              '" stroke="' +
              colors[i] +
              '" stroke-width="1.5"/><text x="' +
              (34 + v[0] * 30) +
              '" y="' +
              (38 + v[1] * 29) +
              '" fill="' +
              colors[i] +
              '" font-size="10" font-family="Consolas, monospace" text-anchor="middle">' +
              key.toUpperCase() +
              "</text>"
            );
          })
          .join("") + '<circle cx="34" cy="35" r="2.1" fill="currentColor"/>';
    }
  }
  function layers() {
    $("#layerRows").innerHTML = R2Model.layers
      .map((l) => {
        const on = shown.has(l.key);
        return (
          '<button type="button" data-layer="' +
          l.key +
          '" aria-label="' +
          (on ? "隐藏" : "显示") +
          l.label +
          '" aria-pressed="' +
          on +
          '" title="' +
          (on ? "隐藏" : "显示") +
          l.label +
          '"><i class="swatch" style="--swatch:' +
          l.colors[theme] +
          '"></i><span>' +
          l.label +
          "</span><small>" +
          l.count +
          "</small>" +
          icon(on ? "eye" : "hidden") +
          "</button>"
        );
      })
      .join("");
    $("#layerCount").textContent =
      shown.size + " / " + R2Model.layers.length + " 类已显示";
    $("#visibleCount").textContent = R2Model.layers.reduce(
      (n, l) => n + (shown.has(l.key) ? l.count : 0),
      0,
    );
  }
  function pick(o, syncDrawing = true) {
    selected = o;
    if (o) {
      const row = (a, b) =>
        "<div><dt>" + a + "</dt><dd>" + escape(b) + "</dd></div>";
      const state = statuses[o.state] || o.state;
      const z = (n) =>
        n == null ? "未记录" : Number(n).toLocaleString("zh-CN") + " mm";
      const pending = o.state !== "DRAWING";
      $("#inspector").innerHTML =
        '<div class="side-top"><h2>' +
        icon("inspect") +
        "构件属性</h2>" +
        ib("clear", "close", "取消选中") +
        '</div><div class="part-body"><h3>' +
        escape(o.id) +
        '</h3><div class="part-flags"><span>' +
        escape(o.category) +
        '</span><span class="' +
        (pending ? "pending" : "") +
        '">' +
        escape(state) +
        '</span></div><dl class="summary-rows">' +
        row("建模顶标高", z(o.top)) +
        row("建模底标高", z(o.bottom)) +
        '</dl><p class="part-note">' +
        escape(o.note || "源记录未附说明") +
        '</p><details><summary>原生来源</summary><dl class="summary-rows source-details">' +
        row("模型文件", "model.3dm") +
        row("Rhino GUID", o.guid) +
        row("源图文件", "S-1#楼_t3.dwg") +
        row("DWG 引用", (o.refs || []).join("、") || "未记录") +
        "</dl></details>" +
        b("show-source", "compare", "查看对应图源", 'class="part-source"') +
        "</div>";
    }
    if (o) {
      const notes = theme === "B" ? null : window.R2ReviewNotes[o.id];
      if (notes?.length) {
        const details = document.createElement("details");
        details.className = "review-notes";
        details.innerHTML =
          "<summary>关联待核项（" +
          notes.length +
          "）</summary>" +
          notes
            .map(
              (n) =>
                "<div><strong>" +
                escape(n.number) +
                " · " +
                escape(n.category) +
                "</strong><p>" +
                escape(n.question) +
                "</p><small>" +
                escape(n.status) +
                "</small></div>",
            )
            .join("");
        $(".part-source").before(details);
      }
    }
    if (o && theme === "B") {
      const records = FindingDesk.forObject(o.id);
      if (records.length) {
        const related = document.createElement("section");
        related.className = "inspector-findings";
        related.innerHTML =
          "<h3>关联排查记录</h3>" +
          records
            .map(
              (r) =>
                '<button type="button" data-related-finding="' +
                escape(r.id) +
                '">' +
                FindingDesk.tag(r.kind) +
                "<span>" +
                (!r.objectIds?.includes(o.id) ? "参照对象 · " : "") +
                escape(r.title) +
                "</span></button>",
            )
            .join("");
        $(".part-source").before(related);
      }
      $(".part-source").insertAdjacentHTML(
        "afterend",
        b("frame", "fit", "定位当前构件", 'class="frame-part"'),
      );
    }
    if (syncDrawing && !findingSelection) {
      const active = desk?.active();
      if (
        o &&
        active &&
        ![
          ...(active.objectIds || []),
          ...(active.relatedObjectIds || []),
        ].includes(o.id)
      )
        desk.back();
      evidence = null;
      $(".evidence-context")?.remove();
      source?.select(o?.id ?? null);
    }
    updateControls();
  }
  function openDesk(open, kind) {
    if (!desk) return;
    deskOpen = open;
    if (open) {
      desk.open(kind);
      showLayers = false;
    }
    updateControls();
    if (open && window.matchMedia("(max-width:740px)").matches)
      $("#findingsPane").scrollIntoView({ block: "start" });
  }
  function ensureSource() {
    if (!source)
      source = ShowcaseSources.mount($("#sourcePane"), {
        onPick: (id) => selectById(id),
        onClose: () => setCompare(false),
      });
    return source;
  }
  function showFindingSource(r) {
    if (!r) return;
    evidence = r;
    setCompare(true, true);
    if (r.embedHref) {
      const pane = $("#findingSourcePane");
      pane.innerHTML =
        '<div class="embedded-head"><strong>建筑代表区 · 图纸证据</strong>' +
        ib("model", "close", "收起图纸对照") +
        "</div>";
      const frame = document.createElement("iframe");
      frame.title = r.title + "的二维图纸证据";
      frame.src = r.embedHref;
      pane.appendChild(frame);
    } else {
      const paper = ensureSource();
      $(".evidence-context")?.remove();
      if (!paper.openFinding(r)) {
        const entity = r.objectIds?.[0];
        if (entity) paper.select(entity);
        else if (!paper.openSheet(r.sheet)) {
          setCompare(false);
          return;
        }
        const label = document.createElement("small");
        label.className = "evidence-context";
        label.textContent = entity
          ? "构件定位参考，本事项依据见来源记录"
          : "相关整图，本事项未给出单独定位窗";
        $("#sourcePane .src-title").append(label);
      }
    }
    if (window.matchMedia("(max-width:740px)").matches)
      (r.embedHref ? $("#findingSourcePane") : $("#sourcePane")).scrollIntoView(
        { block: "center" },
      );
  }
  function setCompare(open, retainFinding = false) {
    if (open !== comparing) {
      if (open) {
        singleViewLayers = showLayers;
        showLayers = false;
      } else showLayers = singleViewLayers;
    }
    comparing = open;
    if (!retainFinding) {
      evidence = null;
      $(".evidence-context")?.remove();
    }
    updateControls();
    if (open && !retainFinding) ensureSource().select(selected?.id ?? null);
  }
  function selectById(id) {
    const obj = R2Model.objects[id];
    if (!obj) return;
    if (!shown.has(obj.layer)) {
      shown.add(obj.layer);
      model.setLayer(obj.layer, true);
      layers();
    }
    model.select(id);
  }
  function drawPlan() {
    const canvas = $("#planPreview");
    const ctx = canvas.getContext("2d");
    const polygons = objects.filter(
      (o) => o.group === "L01" && o.plan?.length >= 3,
    );
    if (!polygons.length) return;
    canvas.width = 460;
    canvas.height = 180;
    const all = polygons.flatMap((o) => o.plan),
      xs = all.map((p) => p[0]),
      ys = all.map((p) => p[1]);
    const minX = Math.min(...xs),
      maxX = Math.max(...xs),
      minY = Math.min(...ys),
      maxY = Math.max(...ys);
    const scale = Math.min(410 / (maxX - minX), 143 / (maxY - minY));
    const x = (v) => 230 + (v - (minX + maxX) / 2) * scale;
    const y = (v) => 90 - (v - (minY + maxY) / 2) * scale;
    ctx.strokeStyle = theme === "B" ? "#9eaf9c" : "#788670";
    ctx.fillStyle = theme === "B" ? "#35413a" : "#e0e6d6";
    ctx.lineWidth = 1.1;
    for (const o of polygons) {
      ctx.beginPath();
      o.plan.forEach((p, i) =>
        i ? ctx.lineTo(x(p[0]), y(p[1])) : ctx.moveTo(x(p[0]), y(p[1])),
      );
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
  }
  function openDialog(kind, trigger) {
    opener = trigger;
    const catalog = kind === "catalog";
    $("#dialogBody").innerHTML =
      '<div class="dialog-head"><div class="kicker"><i></i>1# 楼 · L01 · R2</div>' +
      ib("dialog-close", "close", "关闭弹窗") +
      '</div><h2 id="dialogTitle">' +
      (catalog ? "构件索引" : "样本与来源") +
      "</h2>" +
      (catalog
        ? '<label class="find-part">' +
          icon("search") +
          '<input id="searchPart" type="search" placeholder="搜索构件编号或类别" aria-label="搜索构件编号或类别"></label><div class="list-summary" id="resultCount"></div><div class="part-list" id="partList"></div>'
        : '<div class="guide-copy"><h3>结构全层</h3><p>本次展示仁寿县普惠型养老项目（一期）1# 楼结构一层 R2，包含基础、上下支承、一层主体和楼梯。364 个实体取自同一份 Rhino 模型。</p><h3>审查进度</h3><p>391 个候选中，313 个已通过图据复核，77 个待核，1 个排除。候选数与实体数分别统计。构件属性保留建模采用的标高、待核状态及原始说明。</p><h3>建筑专业范围</h3><p>本页问题清单保留了建筑墙体 R2 代表区的 8 条缺资料记录。查看整层建筑墙体及其结构参考，请打开<a href="architecture/index.html">建筑 · 基础至一层</a>。</p><h3>来源记录</h3><p class="mono">L01-20261201-R2 / review / model.3dm</p><p>源图为 S-1#楼_t3.dwg。构件编号可回查 Rhino GUID，图纸对照保留工程图号、标题句柄和定位依据。</p><details><summary>模型 SHA-256</summary><code>' +
          escape(window.R2Snapshot?.hash || "") +
          "</code></details></div>");
    $("#dialog").setAttribute("aria-labelledby", "dialogTitle");
    $("#dialog").showModal();
    if (catalog) {
      const input = $("#searchPart");
      input.addEventListener("input", () => listParts(input.value));
      listParts("");
      input.focus();
    }
  }
  function listParts(str) {
    const q = str.trim().toLowerCase();
    const found = objects.filter((o) =>
      (o.id + " " + o.category).toLowerCase().includes(q),
    );
    $("#resultCount").textContent = found.length + " 个匹配实体";
    $("#partList").innerHTML =
      found
        .map(
          (o) =>
            '<button type="button" data-object="' +
            escape(o.id) +
            '"><strong>' +
            escape(o.id) +
            "</strong><span>" +
            escape(o.category) +
            "</span><small>" +
            escape(statuses[o.state] || o.state) +
            "</small></button>",
        )
        .join("") || "<p>没有匹配的构件。</p>";
  }
  function closeDialog() {
    if ($("#dialog").open) $("#dialog").close();
  }
  root.addEventListener("click", (e) => {
    const target = e.target.closest("button");
    if (!target) return;
    if (target.dataset.openKind) {
      openDesk(true, target.dataset.openKind);
      return;
    }
    if (target.dataset.relatedFinding) {
      openDesk(true);
      desk.show(target.dataset.relatedFinding, false);
      if (comparing)
        showFindingSource(
          FindingDesk.records.find(
            (r) => r.id === target.dataset.relatedFinding,
          ),
        );
      return;
    }
    if (target.dataset.layer) {
      const key = target.dataset.layer,
        enabled = !shown.has(key);
      if (enabled) shown.add(key);
      else shown.delete(key);
      model.setLayer(key, enabled);
      if (!enabled && selected?.layer === key) model.select(null);
      layers();
      return;
    }
    if (target.dataset.object) {
      closeDialog();
      selectById(target.dataset.object);
      return;
    }
    switch (target.dataset.action) {
      case "compare":
        if (deskOpen && desk?.active()) {
          showFindingSource(desk.active());
          break;
        }
        if (evidence) {
          showFindingSource(evidence);
          break;
        }
        setCompare(true);
        break;
      case "show-source":
        setCompare(true);
        break;
      case "model":
        setCompare(false);
        break;
      case "layers":
        showLayers = !showLayers;
        updateControls();
        break;
      case "findings":
        openDesk(!deskOpen);
        break;
      case "tint":
        tint = !tint;
        model.setObjectColors(tint ? FindingDesk.objectColors() : {});
        updateControls();
        break;
      case "frame":
        if (selected) model.frameObject(selected.id);
        break;
      case "pan":
      case "orbit":
        mode = target.dataset.action;
        model.setMode(mode);
        updateControls();
        break;
      case "plan":
        model.view("plan");
        break;
      case "zoomIn":
        model.zoom(1.22);
        break;
      case "zoomOut":
        model.zoom(1 / 1.22);
        break;
      case "reset":
        model.reset();
        mode = "orbit";
        model.setMode(mode);
        updateControls();
        break;
      case "clear":
        model.select(null);
        break;
      case "guide":
      case "catalog":
        openDialog(target.dataset.action, target);
        break;
      case "dialog-close":
        closeDialog();
        break;
    }
  });
  window.addEventListener("hashchange", mount);
  mount();
})();
