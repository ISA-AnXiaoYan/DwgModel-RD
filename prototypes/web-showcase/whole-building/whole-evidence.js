(() => {
  "use strict";
  const base = new URL(".", document.currentScript.src);
  const libraries = new Map(),
    scripts = new Map();
  const prof = { architecture: "建筑", structure: "结构" };
  const status = {
    COMPLETE: "已完成",
    PARTIAL: "部分完成",
    FAILED: "失败",
    BLOCKED: "受阻",
    NOT_APPLICABLE: "不适用",
    NOT_STARTED: "未开始",
    RUNNING: "运行中",
    UNKNOWN: "未知",
    PENDING: "待核",
    INFERRED: "推测",
    REVIEW: "待核",
    CONFLICT: "冲突",
    READ: "实读",
    DERIVED: "推导",
  };
  const nameOf = (s) => status[s] || s;
  const hash = (e) => String(e?.sha256 || e?.modelSha256 || "").toLowerCase();
  const key = (e) => [e?.discipline, e?.runId, hash(e)].join("|");
  const escText = (x) =>
    typeof x === "string" ? x : x == null ? "" : JSON.stringify(x, null, 2);
  const list = (x) => (Array.isArray(x) ? x : x == null ? [] : [x]);
  function local(path) {
    if (
      typeof path !== "string" ||
      !path ||
      path.includes("\\") ||
      /^(?:[a-z]+:|\/|#)/i.test(path)
    )
      return null;
    const url = new URL(path, base);
    return url.href.startsWith(base.href) ? url.href : null;
  }
  async function unpack(digest, encoded) {
    const bytes = Uint8Array.from(atob(encoded), (x) => x.charCodeAt(0));
    const buffer = await new Response(
      new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")),
    ).arrayBuffer();
    const actual = Array.from(
      new Uint8Array(await crypto.subtle.digest("SHA-256", buffer)),
      (b) => b.toString(16).padStart(2, "0"),
    ).join("");
    if (actual !== digest) throw Error("证据文件指纹校验失败");
    const b = JSON.parse(new TextDecoder().decode(buffer));
    if (
      !prof[b.discipline] ||
      !b.runId ||
      !/^[a-f0-9]{64}$/.test(b.modelSha256)
    )
      throw Error("证据版本缺少身份记录");
    libraries.set(key(b), b);
    return b;
  }
  async function load(entry) {
    if (!entry) return null;
    const id = key(entry);
    if (libraries.has(id)) return libraries.get(id);
    if (!entry.evidencePack) return null;
    const href = local(entry.evidencePack);
    if (!href || !href.split("?")[0].endsWith(".js"))
      throw Error("证据文件路径无效");
    if (!scripts.has(href)) {
      const job = new Promise((resolve, reject) => {
        const s = document.createElement("script");
        s.src = href;
        s.onload = () => Promise.resolve(s.ready).then(resolve, reject);
        s.onerror = () => {
          s.remove();
          reject(Error("无法打开证据包 " + entry.evidencePack));
        };
        document.head.append(s);
      }).catch((e) => {
        scripts.delete(href);
        throw e;
      });
      scripts.set(href, job);
    }
    await scripts.get(href);
    const b = libraries.get(id);
    if (!b) throw Error("图源与当前模型批次的指纹不一致");
    return b;
  }
  function el(parent, tag, cls, text) {
    const o = document.createElement(tag);
    if (cls) o.className = cls;
    if (text != null) o.textContent = escText(text);
    if (parent) parent.append(o);
    return o;
  }
  function btn(parent, label, fn) {
    const o = el(parent, "button", "be-button", label);
    o.type = "button";
    o.onclick = fn;
    return o;
  }
  function line(parent, label, value) {
    if (
      value == null ||
      value === "" ||
      (Array.isArray(value) && !value.length)
    )
      return;
    const row = el(parent, "div", "be-line");
    el(row, "dt", "", label);
    el(
      row,
      "dd",
      "",
      nameOf(typeof value === "string" ? value : null) || value,
    );
  }
  function link(parent, label, path) {
    const href = local(path);
    if (!href) return;
    const a = el(parent, "a", "be-link", label);
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener";
  }
  function activeIds(record) {
    return [
      ...new Set([
        ...list(record?.refs || record?.sources),
        ...list(record?.fields).flatMap((f) => list(f.refs || f.sources)),
      ]),
    ].filter((x) => typeof x === "string");
  }
  function makeImage(parent, asset, label) {
    const zone = el(parent, "div", "be-image");
    zone.tabIndex = 0;
    zone.setAttribute("aria-label", "图纸，可拖动平移，滚轮或加减键缩放");
    const layer = el(zone, "div", "be-image-layer"),
      ns = "http://www.w3.org/2000/svg",
      svg = document.createElementNS(ns, "svg");
    const img = document.createElementNS(ns, "image");
    const w = asset.width || 1200,
      h = asset.height || 800;
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", label);
    svg.setAttribute("viewBox", list(asset.viewport || [0, 0, w, h]).join(" "));
    window.B01Media.image(asset.image).then(url=>img.setAttribute("href",url)).catch(error=>{zone.textContent="图纸加载失败："+error.message;});
    img.setAttribute("width", w);
    img.setAttribute("height", h);
    if (asset.viewport) {
      const crop = document.createElementNS(ns, "svg");
      ["x", "y", "width", "height"].forEach((v, i) =>
        crop.setAttribute(v, asset.viewport[i]),
      );
      crop.setAttribute("viewBox", asset.viewport.join(" "));
      crop.setAttribute("overflow", "hidden");
      crop.append(img);
      svg.append(crop);
    } else svg.append(img);
    if (Array.isArray(asset.mark?.points) && asset.mark.points.length) {
      const p = document.createElementNS(ns, "path");
      const pts = asset.mark.points;
      const geom =
        asset.mark.kind === "point"
          ? "M" +
            (pts[0][0] - 8) +
            " " +
            pts[0][1] +
            "h16M" +
            pts[0][0] +
            " " +
            (pts[0][1] - 8) +
            "v16"
          : pts.map(([x, y], i) => (i ? "L" : "M") + x + " " + y).join(" ");
      p.setAttribute("d", geom);
      p.setAttribute("fill", "none");
      p.setAttribute("stroke", "#b54d1f");
      p.setAttribute("stroke-width", "2.3");
      p.setAttribute("vector-effect", "non-scaling-stroke");
      if (asset.mark.kind === "bbox") p.setAttribute("stroke-dasharray", "5 3");
      svg.append(p);
    }
    layer.append(svg);
    const controls = el(parent, "div", "be-zoom");
    let scale = 1,
      x = 0,
      y = 0,
      drag = null;
    btn(controls, "−", () => magnify(1 / 1.6));
    const amount = el(controls, "output", "", "1×");
    btn(controls, "＋", () => magnify(1.6));
    btn(controls, "适应", () => magnify(1 / scale));
    function draw() {
      layer.style.transform =
        "translate(" + x + "px," + y + "px) scale(" + scale + ")";
      amount.value = Number(scale.toFixed(1)) + "×";
    }
    function magnify(f, dx = 0, dy = 0) {
      const n = Math.min(48, Math.max(1, scale * f));
      x = dx - ((dx - x) * n) / scale;
      y = dy - ((dy - y) * n) / scale;
      scale = n;
      if (n === 1) x = y = 0;
      draw();
    }
    zone.onwheel = (e) => {
      e.preventDefault();
      const r = zone.getBoundingClientRect();
      magnify(
        Math.exp(-Math.min(120, Math.max(-120, e.deltaY)) * 0.003),
        e.clientX - r.left - r.width / 2,
        e.clientY - r.top - r.height / 2,
      );
    };
    zone.onpointerdown = (e) => {
      if (e.button !== 0 || drag) return;
      zone.setPointerCapture(e.pointerId);
      drag = [e.pointerId, e.clientX, e.clientY];
    };
    zone.onpointermove = (e) => {
      if (drag?.[0] !== e.pointerId) return;
      x += e.clientX - drag[1];
      y += e.clientY - drag[2];
      drag = [e.pointerId, e.clientX, e.clientY];
      draw();
    };
    zone.onpointerup = zone.onpointercancel = () => {
      drag = null;
    };
    zone.onkeydown = (e) => {
      if (["+", "=", "-", "Home"].includes(e.key)) {
        e.preventDefault();
        magnify(e.key === "Home" ? 1 / scale : e.key === "-" ? 1 / 1.6 : 1.6);
      }
    };
  }
  function create({ detailHost, paperHost, onPick, onPaper, onMode } = {}) {
    if (!detailHost || !paperHost) throw Error("整栋证据面板缺少页面容器");
    detailHost.classList.add("be-host");
    paperHost.classList.add("be-paper");
    let generation = 0,
      mode = "empty",
      entry = null,
      bundle = null,
      record = null,
      focus = null,
      scope = null,
      paperOpen = false,
      context = null,
      back = null,
      pending = false;
    const memories = new Map();
    const tell = () => onMode?.(mode);
    const comment = (host, text) => el(host, "p", "be-empty", text);
    function sources() {
      return bundle?.sources || {};
    }
    function updatePaper() {
      paperHost.replaceChildren();
      if (!paperOpen) return;
      const ids = activeIds(record),
        refs = sources();
      const id =
        focus && ids.includes(focus)
          ? focus
          : ids.find((k) => Object.keys(refs[k]?.assets || {}).length) ||
            ids.find((k) => refs[k]) ||
            ids[0];
      const src = refs[id];
      if (!src) {
        comment(
          paperHost,
          pending
            ? "正在读取同版图据。"
            : record
              ? "该条记录尚无可独立定位的图源。"
              : "选择模型对象或待核记录后可查看图源。",
        );
        return;
      }
      const head = el(paperHost, "div", "be-paper-head");
      el(head, "strong", "", src.title || src.name || id);
      el(
        head,
        "small",
        "",
        [
          src.file,
          src.sheet && "图号 " + src.sheet,
          src.instancePath && list(src.instancePath).join("/"),
          src.unitId,
        ]
          .filter(Boolean)
          .join(" · "),
      );
      if (ids.length > 1) {
        const pick = el(paperHost, "select", "be-select");
        pick.setAttribute("aria-label", "切换当前记录的图源");
        for (const k of ids) {
          const op = el(
            pick,
            "option",
            "",
            refs[k]?.title || refs[k]?.name || k,
          );
          op.value = k;
        }
        pick.value = id;
        pick.onchange = () => {
          focus = pick.value;
          scope = null;
          updatePaper();
        };
      }
      const assets = src.assets || {},
        modes = Object.keys(assets).filter(
          (k) => local(assets[k]?.image) || local(assets[k]?.pdf),
        );
      if (!modes.includes(scope)) scope = modes[0] || null;
      if (modes.length) {
        const nav = el(paperHost, "div", "be-refs");
        for (const k of modes) {
          const b = btn(
            nav,
            assets[k].label ||
              {
                crop: "原图截窗",
                sheet: "整张原图",
                linework: "原生读取线稿",
                diagram: "示意范围",
              }[k] ||
              k,
            () => {
              scope = k;
              updatePaper();
            },
          );
          b.setAttribute("aria-pressed", String(k === scope));
        }
      }
      const a = assets[scope];
      if (a && local(a.image))
        makeImage(paperHost, a, src.title || src.name || id);
      if (a) link(paperHost, a.pdfLabel || "打开源 PDF", a.pdf);
      if (a?.note || src.note)
        el(paperHost, "p", "be-note", a?.note || src.note);
      if (!a && !src.note)
        comment(paperHost, "仅有文件或原生记录索引，尚未提供已核验的图窗。");
      const dl = el(paperHost, "dl", "be-dl");
      line(dl, "资料性质", src.kind);
      line(dl, "图纸原文", src.raw);
      line(dl, "原生定位", src.pointer || src.handle);
      line(dl, "图源 SHA-256", src.sourceHash);
      line(dl, "来源范围", src.scope);
      link(paperHost, "查看原始记录摘录", src.evidence);
      link(paperHost, "打开同指纹原始文档", src.documentUrl);
    }
    function openSource(id) {
      focus = id;
      scope = null;
      paperOpen = true;
      updatePaper();
      onPaper?.(true);
    }
    function refsButtons(parent, ids) {
      let more = null;
      list(ids).forEach((k, i) => {
        let target = parent;
        if (i >= 5) {
          if (!more) {
            const d = el(parent, "details", "be-more");
            el(d, "summary", "", "其余 " + (ids.length - 5) + " 个来源");
            more = el(d, "div", "be-refs");
          }
          target = more;
        }
        const s = sources()[k];
        const b = btn(target, s?.title || s?.name || k, () => openSource(k));
        b.disabled = !s;
      });
    }
    function renderFields(fields) {
      const ordered = list(fields)
        .map((f, i) => ({ f, i }))
        .sort(
          (a, b) =>
            Number(
              ![
                "INFERRED",
                "UNKNOWN",
                "CONFLICT",
                "REVIEW",
                "PENDING",
              ].includes(a.f.status),
            ) -
              Number(
                ![
                  "INFERRED",
                  "UNKNOWN",
                  "CONFLICT",
                  "REVIEW",
                  "PENDING",
                ].includes(b.f.status),
              ) || a.i - b.i,
        );
      for (const { f } of ordered) {
        const d = el(detailHost, "details", "be-field");
        d.dataset.fieldName = f.name || f.id || "";
        const h = el(d, "summary", "");
        el(h, "span", "", f.name || f.id || "字段");
        if (f.status) el(h, "small", "", nameOf(f.status));
        const dl = el(d, "dl", "be-dl");
        line(dl, "原文", f.raw);
        line(dl, "采用值", f.value);
        line(dl, "单位", f.unit);
        line(dl, "解释", f.interpretation);
        line(dl, "依据", f.basis);
        line(dl, "参照", f.references);
        line(dl, "适用范围", f.applicability);
        line(dl, "待核点", f.pending);
        line(
          dl,
          "读回",
          f.readBack === true ? "与原生对象字段一致" : f.readbackNote,
        );
        line(dl, "记录", f.pointer);
        line(dl, "支承来源", f.supports);
        if (list(f.refs || f.sources).length)
          refsButtons(el(d, "div", "be-refs"), f.refs || f.sources);
      }
    }
    function resetView(next, options = {}) {
      generation++;
      mode = next;
      entry = options.entry || null;
      bundle = null;
      record = null;
      focus = null;
      scope = null;
      pending = false;
      detailHost.replaceChildren();
      updatePaper();
      tell();
      return generation;
    }
    async function select(selection) {
      const o = selection?.object || selection?.nativeObject;
      if (!o || !selection.entry) {
        close();
        return;
      }
      const turn = resetView("object", selection);
      pending = true;
      const stamp = entry;
      el(
        detailHost,
        "p",
        "be-caption",
        prof[stamp.discipline] + " · " + stamp.runId + " · " + stamp.revision,
      );
      el(detailHost, "h3", "be-title", o.id || o.name || o.guid);
      const dl = el(detailHost, "dl", "be-dl");
      line(dl, "原生 GUID", o.guid);
      line(dl, "类别", o.category || o.attributes?.category || o.geometryType);
      line(dl, "模型图层", o.layer);
      line(dl, "物理归属", o.ownerUnit || "未登记");
      line(dl, "适用单元", o.scopeUnits || stamp.scopeUnits);
      const raw = Object.entries(o.attributes || {});
      if (raw.length) {
        const d = el(detailHost, "details", "be-raw");
        el(d, "summary", "", "原生对象字段 · " + raw.length);
        const dd = el(d, "dl", "be-dl");
        for (const [k, v] of raw) line(dd, k, v);
      }
      try {
        const evidence = await load(stamp);
        if (generation !== turn) return;
        bundle = evidence;
        record = evidence?.objects?.[String(o.guid).toLowerCase()] || null;
        pending = false;
        if (record?.fields?.length) renderFields(record.fields);
        else comment(detailHost, "本对象尚未提供可独立核对的逐参数表。");
        if (activeIds(record).length)
          refsButtons(
            el(detailHost, "div", "be-refs"),
            record.refs || record.sources || [],
          );
      } catch (error) {
        if (generation === turn) {
          pending = false;
          comment(detailHost, error.message);
        }
      }
      if (generation === turn) updatePaper();
    }
    async function selectIssue(item, ctx = {}) {
      const selected =
        ctx.entry ||
        list(ctx.entries || context?.entries).find(
          (e) => e.key === item?.modelKey,
        );
      const turn = resetView("issues", { entry: selected });
      if (!item) {
        comment(detailHost, "尚未选择记录。");
        return;
      }
      if (context) btn(detailHost, "返回清单", () => showIssues(context));
      el(detailHost, "h3", "be-title", item.title || item.id);
      const info = el(detailHost, "dl", "be-dl");
      line(info, "状态", nameOf(item.status || item.state));
      line(info, "所属单元", item.unitId || item.scopeUnits);
      line(info, "详情", item.detail || item.reason);
      line(info, "待补依据", item.needed);
      try {
        const evidence = await load(selected);
        if (generation !== turn) return;
        bundle = evidence;
        record = item;
        if (list(item.guids || item.objectIds).length && selected && onPick) {
          const actions = el(detailHost, "div", "be-refs");
          for (const guid of item.guids || item.objectIds)
            btn(
              actions,
              "查看模型对象 " +
                (evidence?.objects?.[String(guid).toLowerCase()]?.id || guid),
              () => onPick(selected.key, guid),
            );
        }
        renderFields(item.fields);
        if (activeIds(item).length)
          refsButtons(
            el(detailHost, "div", "be-refs"),
            item.refs || item.sources || [],
          );
        updatePaper();
      } catch (error) {
        if (generation === turn) comment(detailHost, error.message);
      }
    }
    async function showIssues(ctx = {}) {
      context = ctx;
      const turn = resetView("issues");
      const profKey = ctx.discipline,
        uid = ctx.unitId;
      const cross =
        typeof uid === "string" &&
        (uid === "cross" || uid.startsWith("cross:"));
      const all = !uid || cross || ["ALL", "all", "*", "WHOLE"].includes(uid);
      const inScope = (units) => all || list(units).includes(uid);
      const rows = [];
      const seen = new Set();
      const include = (it, units, modelKey) => {
        if (!it || !inScope(units)) return;
        const item = typeof it === "string" ? { id: it, title: it } : it;
        const id = [
          modelKey || "",
          item.id || item.title,
          units?.join?.("|") || units,
        ].join("::");
        if (seen.has(id)) return;
        seen.add(id);
        rows.push({
          ...item,
          modelKey: modelKey || item.modelKey,
          unitId: item.unitId || (!all ? uid : null),
          scopeUnits: item.scopeUnits || units,
        });
      };
      for (const u of cross ? [] : list(ctx.units)) {
        if (!inScope(u.unitId)) continue;
        if (!["COMPLETE", "NOT_APPLICABLE"].includes(u.state))
          include(
            {
              id: "unit-" + u.unitId,
              title: (u.label || u.unitId) + " · 单元状态",
              status: u.state,
              detail: u.reason || u.note || "本次交付仍有未完成范围。",
              unitId: u.unitId,
            },
            [u.unitId],
          );
        for (const x of list(u.unknowns)) include(x, [u.unitId], x?.modelKey);
      }
      for (const it of list(ctx.interfaces))
        if (!profKey || !it.discipline || it.discipline === profKey)
          include(
            it,
            it.scopeUnits ||
              it.units ||
              [it.fromUnit, it.toUnit].filter(Boolean),
            it.modelKey,
          );
      const entries = list(ctx.entries).filter(
        (e) => (!profKey || e.discipline === profKey) && inScope(e.scopeUnits),
      );
      const arrivals = await Promise.all(
        entries.map(async (e) => {
          try {
            return [e, await load(e), null];
          } catch (err) {
            return [e, null, err.message];
          }
        }),
      );
      if (turn !== generation) return;
      for (const [e, b, error] of arrivals) {
        if (error)
          include(
            {
              id: e.key + "-evidence",
              title: "证据文件未就绪",
              status: "FAILED",
              detail: error,
            },
            e.scopeUnits,
            e.key,
          );
        else if (!cross)
          for (const it of b?.issues || [])
            include(
              it,
              it.scopeUnits || [it.unitId || e.ownerUnit].filter(Boolean),
              e.key,
            );
      }
      const ident = [profKey || "all", uid || "all"].join("|");
      if (!memories.has(ident))
        memories.set(ident, { q: "", filter: "", y: 0 });
      const state = memories.get(ident);
      const inputs = el(detailHost, "div", "be-filters"),
        search = el(inputs, "input", "be-input");
      search.type = "search";
      search.placeholder = "搜索编号、事项或来源";
      search.setAttribute("aria-label", "搜索待核记录");
      search.value = state.q;
      const filter = el(inputs, "select", "be-select");
      filter.setAttribute("aria-label", "记录状态");
      const allOpt = el(filter, "option", "", "全部状态");
      allOpt.value = "";
      for (const k of [
        ...new Set(rows.map((r) => r.status || r.state).filter(Boolean)),
      ].sort()) {
        const o = el(filter, "option", "", nameOf(k));
        o.value = k;
      }
      filter.value = state.filter;
      const count = el(detailHost, "output", "be-caption"),
        listHost = el(detailHost, "div", "be-results");
      function draw() {
        const words = state.q.toLowerCase().trim().split(/\s+/).filter(Boolean);
        const matches = rows.filter(
          (r) =>
            (!state.filter || (r.status || r.state) === state.filter) &&
            words.every((w) =>
              [r.id, r.title, r.detail, r.unitId, ...activeIds(r)]
                .filter(Boolean)
                .join(" ")
                .toLowerCase()
                .includes(w),
            ),
        );
        count.textContent = matches.length + " / " + rows.length + " 条";
        listHost.replaceChildren();
        for (const r of matches) {
          const b = btn(
            listHost,
            (r.title || r.id) + " · " + (nameOf(r.status) || "待核"),
            () => {
              state.y = listHost.scrollTop;
              selectIssue(r, {
                entry: entries.find((e) => e.key === r.modelKey),
              });
            },
          );
          b.dataset.recordId = r.id || "";
        }
        if (!matches.length) comment(listHost, "当前范围没有匹配的登记事项。");
        listHost.scrollTop = state.y;
      }
      search.oninput = () => {
        state.q = search.value;
        state.y = 0;
        draw();
      };
      filter.onchange = () => {
        state.filter = filter.value;
        state.y = 0;
        draw();
      };
      draw();
    }
    function showPaper(open = true) {
      paperOpen = !!open;
      updatePaper();
    }
    function close() {
      context = null;
      resetView("empty");
      comment(detailHost, "选择已加载的模型对象以查看属性和图源。");
    }
    function destroy() {
      generation++;
      paperOpen = false;
      detailHost.replaceChildren();
      paperHost.replaceChildren();
      detailHost.classList.remove("be-host");
      paperHost.classList.remove("be-paper");
    }
    return { select, showIssues, selectIssue, showPaper, close, destroy };
  }
  window.WholeEvidence = { create, unpack, load };
})();
