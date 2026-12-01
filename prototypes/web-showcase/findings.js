(() => {
  "use strict";

  const labels = {
    review: "待核事项",
    assumed: "推测建模",
    missing: "缺资料未建模",
  };
  const palettes = { review: "#eeb861", assumed: "#ad97e2" };
  const scopes = {
    structure: "结构全层 R2",
    architecture: "建筑墙体 R2 · 代表区",
  };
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
  const scopeOf = (records, scope) =>
    records.map((record) => ({ ...record, scope }));
  const records = [
    ...scopeOf(window.StructuralFindings.records, "structure"),
    ...scopeOf(window.ArchitectureFindings.records, "architecture"),
  ];
  const recordMap = new Map(records.map((r) => [r.id, r]));
  const objectRecords = new Map();
  for (const record of records) {
    for (const id of new Set([
      ...(record.objectIds || []),
      ...(record.relatedObjectIds || []),
    ])) {
      if (!objectRecords.has(id)) objectRecords.set(id, []);
      objectRecords.get(id).push(record);
    }
  }
  const overview = Object.keys(labels).map((kind) => ({
    kind,
    label: labels[kind],
    count: records.filter((r) => r.kind === kind).length,
  }));
  function objectColors() {
    const colors = {};
    for (const kind of ["review", "assumed"]) {
      for (const r of records.filter((rec) => rec.kind === kind)) {
        for (const id of r.objectIds || []) colors[id] = palettes[kind];
      }
    }
    return colors;
  }
  const marker = (kind) =>
    '<i class="finding-mark ' + escape(kind) + '" aria-hidden="true"></i>';
  const tag = (kind) =>
    '<span class="finding-tag">' +
    marker(kind) +
    escape(labels[kind]) +
    "</span>";
  function create(host, callbacks) {
    const state = {
      kind: "all",
      scope: "all",
      query: "",
      active: null,
      scroll: 0,
    };
    const el = (selector) => host.querySelector(selector);
    const matches = (record) =>
      (state.kind === "all" || state.kind === record.kind) &&
      (state.scope === "all" || state.scope === record.scope) &&
      (!state.query ||
        [
          record.id,
          record.title,
          record.detail,
          record.reference,
          record.basis,
          record.handle,
          record.area,
          ...(record.objectIds || []),
          ...(record.targetIds || []),
          ...(record.relatedObjectIds || []),
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase()
          .includes(state.query.trim().toLowerCase()));
    function renderList() {
      const list = records.filter(matches);
      el(".finding-results").textContent = list.length + " 条记录";
      el(".finding-list").innerHTML = list.length
        ? list
            .map(
              (r) =>
                '<button type="button" class="finding-row" data-finding-id="' +
                escape(r.id) +
                '"><span class="finding-row-meta">' +
                tag(r.kind) +
                "<code>" +
                escape(r.id) +
                "</code></span><strong>" +
                escape(r.title) +
                "</strong><small>" +
                escape(scopes[r.scope]) +
                "</small></button>",
            )
            .join("")
        : '<p class="finding-empty">没有匹配的记录。</p><button class="desk-command" data-desk="reset">重置筛选</button>';
    }
    function head(title) {
      return (
        '<div class="desk-heading"><h2>' +
        title +
        '</h2><button type="button" class="desk-x" data-desk="close" aria-label="收起问题排查" title="收起问题排查">×</button></div>'
      );
    }
    function listView() {
      state.active = null;
      host.innerHTML =
        head("问题排查") +
        '<div class="desk-search"><input type="search" placeholder="搜索编号、构件或问题" aria-label="搜索问题记录" autocomplete="off"></div>' +
        '<div class="desk-filter">' +
        ["all", ...Object.keys(labels)]
          .map(
            (k) =>
              '<button type="button" data-kind="' +
              k +
              '" aria-pressed="' +
              (state.kind === k) +
              '">' +
              (k === "all" ? "全部" : marker(k) + labels[k]) +
              "</button>",
          )
          .join("") +
        "</div>" +
        '<div class="desk-scope"><select aria-label="问题样本范围"><option value="all">全部样本</option><option value="structure">结构全层 R2</option><option value="architecture">建筑墙体 R2 · 代表区</option></select><span class="finding-results" role="status"></span></div><div class="finding-list"></div>' +
        '<details class="coverage"><summary>收录范围与计数口径</summary><p>按当前事项的主要处置计数。暂定取值归入推测建模，缺依据而暂缓的对象或局部归入缺资料未建模。记录数和实体数分别统计。</p><p>' +
        escape(window.StructuralFindings.coverage) +
        "</p><p>" +
        escape(window.ArchitectureFindings.coverage) +
        "</p></details>";
      el("input").value = state.query;
      el("select").value = state.scope;
      renderList();
      el(".finding-list").scrollTop = state.scroll;
      callbacks.onList();
    }
    function targets(r, ids, related = false) {
      const valid = (ids || []).filter((id) => window.R2Model.objects[id]);
      if (!valid.length) return "";
      return (
        '<section class="finding-targets"><h3>' +
        (related ? "周边或参照实体" : "对应模型实体") +
        "</h3><div>" +
        valid
          .map(
            (id) =>
              '<button type="button" data-finding-object="' +
              escape(id) +
              '" title="在模型中选中 ' +
              escape(id) +
              '">' +
              escape(id) +
              "</button>",
          )
          .join("") +
        "</div></section>"
      );
    }
    function detail(id, notify = true) {
      const r = recordMap.get(id);
      if (!r) return;
      if (!state.active) state.scroll = el(".finding-list")?.scrollTop || 0;
      state.active = id;
      const evidenceLinks = Array.isArray(r.evidence)
        ? r.evidence.filter((item) => item.href && item.href !== r.href)
        : [];
      const section = (title, content) =>
        content
          ? "<section><h3>" +
            title +
            "</h3><p>" +
            escape(content) +
            "</p></section>"
          : "";
      host.innerHTML =
        head("问题排查") +
        '<div class="finding-detail"><button type="button" class="desk-back" data-desk="back">‹ 返回清单</button><div class="finding-detail-meta">' +
        tag(r.kind) +
        "<code>" +
        escape(r.id) +
        "</code></div><h2>" +
        escape(r.title) +
        '</h2><p class="finding-scope">' +
        escape(scopes[r.scope]) +
        "</p>" +
        section("问题与当前处理", r.detail) +
        section("建模依据", r.basis) +
        section("需要补充或核对", r.needed) +
        targets(r, r.objectIds) +
        targets(r, r.relatedObjectIds, true) +
        (r.kind === "missing" && !r.objectIds?.length
          ? '<p class="no-body">所缺部分没有可选三维实体，可在图纸中核对位置。</p>'
          : "") +
        (r.locatorPaths?.length
          ? '<button type="button" class="desk-locate" data-desk="locate">定位二维轮廓</button>'
          : "") +
        '<section class="finding-citation"><h3>证据来源</h3><p>' +
        escape(r.reference) +
        "</p>" +
        (evidenceLinks.length
          ? "<details><summary>查看原始记录</summary>" +
            evidenceLinks
              .map(
                (item) =>
                  '<a href="' +
                  escape(item.href) +
                  '" target="_blank" rel="noopener">' +
                  escape(item.label) +
                  " · " +
                  escape(item.locator) +
                  "</a>",
              )
              .join("") +
            "</details>"
          : typeof r.evidence === "string"
            ? '<a class="evidence-link" href="' +
              escape(r.evidence) +
              '" target="_blank" rel="noopener">查看本项原始记录</a>'
            : "") +
        "</section>" +
        (r.embedHref || r.sheet || r.objectIds?.length
          ? '<button type="button" class="finding-source" data-desk="compare">' +
            (r.embedHref || r.windowWcs
              ? "打开原图对照"
              : r.objectIds?.length
                ? "查看构件定位参考"
                : "查看相关整图") +
            "</button>"
          : "") +
        (r.href
          ? '<a class="evidence-link" target="_blank" rel="noopener" href="' +
            escape(r.href) +
            '">' +
            (r.embedHref
              ? "独立查看证据页"
              : r.href.toLowerCase().includes(".pdf")
                ? "打开原始截窗 PDF"
                : "打开来源记录") +
            "</a>"
          : "") +
        "</div>";
      if (notify) callbacks.onRecord(r);
    }
    host.addEventListener("input", (e) => {
      if (e.target.matches('input[type="search"]')) {
        state.query = e.target.value;
        state.scroll = 0;
        renderList();
      }
    });
    host.addEventListener("change", (e) => {
      if (e.target.matches("select")) {
        state.scope = e.target.value;
        state.scroll = 0;
        renderList();
      }
    });
    host.addEventListener("click", (e) => {
      const button = e.target.closest("button");
      if (!button) return;
      if (button.dataset.kind) {
        state.kind = button.dataset.kind;
        state.scroll = 0;
        listView();
        return;
      }
      if (button.dataset.findingId) {
        detail(button.dataset.findingId);
        return;
      }
      if (button.dataset.findingObject) {
        callbacks.onPick(button.dataset.findingObject);
        return;
      }
      switch (button.dataset.desk) {
        case "close":
          callbacks.onClose();
          break;
        case "back":
          listView();
          break;
        case "reset":
          state.kind = state.scope = "all";
          state.query = "";
          state.scroll = 0;
          listView();
          break;
        case "compare":
          callbacks.onCompare(recordMap.get(state.active));
          break;
        case "locate":
          callbacks.onLocate(recordMap.get(state.active));
          break;
      }
    });
    return {
      open(kind) {
        if (kind) {
          state.kind = kind;
          state.query = "";
          state.scope = "all";
          state.scroll = 0;
        }
        if (kind || !host.firstChild) listView();
      },
      show: detail,
      active: () => recordMap.get(state.active),
      back: listView,
    };
  }
  window.FindingDesk = {
    records,
    overview,
    marker,
    tag,
    create,
    objectColors,
    forObject: (id) => objectRecords.get(id) || [],
  };
})();
