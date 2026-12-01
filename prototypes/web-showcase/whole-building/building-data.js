(() => {
  "use strict";
  const levels = {
    FOUNDATION: "基础",
    B01: "负一层",
    L01: "一层",
    L02: "二层",
    L03: "三层",
    L04: "四层",
    L05: "五层",
    RF: "屋面",
  };
  const professions = { architecture: "建筑", structure: "结构" };
  const states = {
    NOT_STARTED: "未开始",
    RUNNING: "运行中",
    COMPLETE: "已完成",
    PARTIAL: "部分",
    FAILED: "失败",
    BLOCKED: "受阻",
    NOT_APPLICABLE: "不适用",
    AWAITING: "待交付",
    UNKNOWN: "未定",
  };
  const terminal = new Set([
    "COMPLETE",
    "PARTIAL",
    "FAILED",
    "BLOCKED",
    "NOT_APPLICABLE",
  ]);
  const arr = (x) => (Array.isArray(x) ? x : x == null ? [] : [x]);
  const reference = (e) =>
    e?.classification === "legacy_reference" ||
    e?.classification === "reference" ||
    e?.identity === "legacy_reference" ||
    e?.referenceOnly === true;
  const current = (e) => e.current !== false && !e.superseded;
  const scopes = (e) =>
    arr(e.scopeUnits || e.scope_units || e.unitId || e.ownerUnit);
  const modelSource = (e) => e?.sha256 || e?.modelSha256 || "";
  function read(raw) {
    const catalogs = {},
      entries = [],
      interfaces = [],
      units = [];
    for (const disc of Object.keys(professions)) {
      const c = raw?.[disc] || {};
      catalogs[disc] = c;
      entries.push(...arr(c.models).map((e) => ({ ...e, discipline: disc })));
      interfaces.push(
        ...arr(c.interfaces).map((r, i) => ({
          ...r,
          discipline: disc,
          webId: disc + ":" + (r.id || r.interface_id || i),
        })),
      );
      for (const [unitId, label] of Object.entries(levels)) {
        const u = arr(c.units).find((x) => (x.unitId || x.unit_id) === unitId);
        units.push({
          state: "AWAITING",
          reason: "等待本专业的整栋批次记录。",
          coverage: [],
          models: [],
          unknowns: [],
          evidence: [],
          ...u,
          unitId,
          label,
          discipline: disc,
        });
      }
    }
    const keys = entries.map((e) => e.key);
    if (
      keys.some((k) => typeof k !== "string" || !k) ||
      new Set(keys).size !== keys.length
    )
      throw Error("交付目录包含缺少或重复的模型键。");
    return { catalogs, entries, interfaces, units };
  }
  function activeUnits(data, disc, scope) {
    return data.units.filter(
      (u) =>
        (disc === "all" || u.discipline === disc) &&
        (!levels[scope] || u.unitId === scope),
    );
  }
  function spans(r) {
    return [
      ...new Set(
        [
          ...arr(r.scopeUnits || r.scope_units),
          ...arr(r.units),
          ...arr(r.fromUnit || r.from_unit),
          ...arr(r.toUnit || r.to_unit),
        ].filter((x) => levels[x]),
      ),
    ];
  }
  function relationKeys(r) {
    return arr(r.modelKeys || r.model_keys || r.modelKey || r.models)
      .map((m) => (typeof m === "string" ? m : m.key || m.model_id))
      .filter(Boolean);
  }
  function relationIds(r) {
    return arr(
      r.guids || r.objectGuids || r.object_guids || r.guid || r.objects,
    )
      .map((o) => (typeof o === "string" ? o : o.guid))
      .filter(Boolean)
      .map((k) => k.toLowerCase());
  }
  function cross(scope) {
    return scope === "cross" || scope.startsWith("cross:");
  }
  function segment(r) {
    const us = spans(r);
    return Object.keys(levels)
      .filter((s) => us.includes(s))
      .join("__");
  }
  function segments(data) {
    const options = new Map();
    for (const r of window.B01ScopeEvidence?.interfaces || []) {
      const id = r.interface_id;
      options.set(id, {
        id,
        label:
          (levels[r.from_unit] || r.from_unit) +
          " → " +
          (levels[r.to_unit] || "顶部"),
        units: spans(r),
        input: r,
      });
    }
    for (const r of data.interfaces) {
      const id = segment(r);
      if (id && !options.has(id))
        options.set(id, {
          id,
          label: spans(r)
            .map((u) => levels[u])
            .join(" ↔ "),
          units: spans(r),
        });
    }
    return options;
  }
  function relevantInterfaces(data, disc, scope) {
    return data.interfaces.filter(
      (r) =>
        (disc === "all" || r.discipline === disc) &&
        (scope.startsWith("cross:")
          ? r.webId === scope.slice(6) ||
            segment(r) === scope.slice(6) ||
            r.id === scope.slice(6)
          : !levels[scope] || spans(r).includes(scope)),
    );
  }
  function entryForScope(data, e, scope, connections) {
    if (levels[scope]) return scopes(e).includes(scope);
    if (!cross(scope)) return true;
    return (
      connections.some(
        (r) => r.discipline === e.discipline && relationKeys(r).includes(e.key),
      ) ||
      (!scope.startsWith("cross:") &&
        (e.isInterface === true || e.crossLayer === true))
    );
  }
  function choices(data, disc, scope) {
    const connections = relevantInterfaces(data, disc, scope);
    return data.entries.filter(
      (e) =>
        (disc === "all" || e.discipline === disc) &&
        entryForScope(data, e, scope, connections),
    );
  }
  function first(e, data) {
    if (
      e.stage === "first" ||
      e.kind === "first_run" ||
      e.firstAttempt === true
    )
      return true;
    return data.units.some(
      (u) =>
        u.discipline === e.discipline &&
        scopes(e).includes(u.unitId) &&
        (u.firstRun?.run_id || u.firstRun?.runId || u.first_run?.run_id) ===
          e.runId,
    );
  }
  function choose(data, disc, scope, version, refs) {
    return choices(data, disc, scope).filter(
      (e) =>
        (refs || !reference(e)) &&
        (version === "current"
          ? current(e) && ownsSelection(e)
          : version === "first"
            ? first(e, data) && ownsSelection(e)
            : e.key === version),
    );
    function ownsSelection(e) {
      if (!levels[scope]) return true;
      const u = data.units.find(
        (row) => row.discipline === e.discipline && row.unitId === scope,
      );
      return (
        e.ownerUnit === scope ||
        e.publicationUnit === scope ||
        u?.models?.some((x) => (typeof x === "string" ? x : x.key) === e.key) ||
        (!e.ownerUnit && scopes(e).length === 1 && scopes(e)[0] === scope)
      );
    }
  }
  function scopeObject(e, o, scope, connections) {
    if (!levels[scope] && !cross(scope)) return true;
    if (levels[scope]) {
      const own = arr(o.scopeUnits || o.scope_units || o.ownerUnit);
      return own.length
        ? own.includes(scope)
        : scopes(e).length === 1 && scopes(e)[0] === scope;
    }
    return (
      connections.some(
        (r) =>
          r.discipline === e.discipline &&
          relationKeys(r).includes(e.key) &&
          ((r.objectRefs?.[e.key] || relationIds(r)).includes(
            String(o.guid).toLowerCase(),
          ) ||
            r.wholeModel === true ||
            r.whole_model === true),
      ) ||
      (scope === "cross" &&
        (o.isInterface === true ||
          o.crossLayer === true ||
          e.isInterface === true ||
          e.crossLayer === true))
    );
  }
  function state(u) {
    return states[u?.state] || String(u?.state || "待交付");
  }
  function regionCoverage(data, disc) {
    const us = activeUnits(data, disc, "all");
    const geos = new Set();
    for (const e of data.entries)
      if (
        e.discipline === disc &&
        current(e) &&
        !reference(e) &&
        e.pack &&
        ((e.counts?.solids || 0) > 0 || (e.counts?.openMeshes || 0) > 0)
      ) {
        // A shared or floor-spanning file does not prove a whole model for each unit it touches.
        const owner =
          e.ownerUnit || (scopes(e).length === 1 ? scopes(e)[0] : null);
        if (owner) geos.add(owner);
      }
    return {
      applicable: us.filter((u) => u.state !== "NOT_APPLICABLE").length,
      evaluated: us.filter((u) => terminal.has(u.state)).length,
      geometry: [...geos],
      missing: us
        .filter((u) => u.state !== "NOT_APPLICABLE" && !geos.has(u.unitId))
        .map((u) => u.unitId),
    };
  }
  window.BuildingData = {
    levels,
    professions,
    states,
    terminal,
    arr,
    read,
    state,
    scopes,
    spans,
    segments,
    reference,
    current,
    cross,
    activeUnits,
    regionCoverage,
    choices,
    first,
    choose,
    relevantInterfaces,
    scopeObject,
    relationKeys,
    relationIds,
    modelSource,
  };
})();
