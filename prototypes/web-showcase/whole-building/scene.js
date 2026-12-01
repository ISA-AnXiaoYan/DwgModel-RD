/* Orthographic viewer for records read back from a single Rhino file. */
window.FloorScene = function createFloorScene(canvas, batch, onPick, onView) {
  "use strict";
  const palette = [
    "#b6c9ce",
    "#abbba6",
    "#b3c3d7",
    "#c3ad9b",
    "#9ab9ab",
    "#c7c2af",
    "#9eb3ba",
  ];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const clamp = (v, min, max) => Math.max(min, Math.min(max, v));
  const finite = (p) =>
    Array.isArray(p) && p.length >= 3 && p.slice(0, 3).every(Number.isFinite);
  const layers = [
    ...new Set(batch.objects.map((o) => o.layer || "未记录图层")),
  ].sort();
  const colors = new Map(
    layers.map((l, i) => [l, palette[i % palette.length]]),
  );
  const visible = new Set(layers);
  const shapes = [];
  let bounds = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
  for (const o of batch.objects) {
    const verts = o.vertices || [],
      paths = o.paths || [];
    const layer = o.layer || "未记录图层";
    const triangles = [],
      lines = [],
      points = [];
    if (o.kind === "mesh")
      for (const face of o.faces || []) {
        for (let i = 1; i + 1 < face.length; i++) {
          const p = [verts[face[0]], verts[face[i]], verts[face[i + 1]]];
          if (!p.every(finite)) continue;
          const [a, b, c] = p;
          const ux = b[0] - a[0],
            uy = b[1] - a[1],
            uz = b[2] - a[2],
            vx = c[0] - a[0],
            vy = c[1] - a[1],
            vz = c[2] - a[2];
          const n = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx];
          const light =
            0.61 +
            0.39 *
              Math.abs(dot(n, [-0.28, -0.4, 0.87]) / (Math.hypot(...n) || 1));
          triangles.push({ p, light });
        }
      }
    for (const path of paths) {
      if (path.length === 1 && finite(path[0])) points.push(path[0]);
      for (let i = 1; i < path.length; i++)
        if (finite(path[i - 1]) && finite(path[i]))
          lines.push([path[i - 1], path[i]]);
    }
    if (o.kind === "point" && !points.length)
      points.push(...verts.filter(finite));
    const box = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
    function bound(p) {
      if (finite(p))
        for (let i = 0; i < 3; i++) {
          box[i] = Math.min(box[i], p[i]);
          box[i + 3] = Math.max(box[i + 3], p[i]);
        }
    }
    for (const p of verts) bound(p);
    for (const path of paths) for (const p of path) bound(p);
    if (
      !box.every(Number.isFinite) ||
      !(triangles.length || lines.length || points.length)
    )
      continue;
    for (let i = 0; i < 3; i++) {
      bounds[i] = Math.min(bounds[i], box[i]);
      bounds[i + 3] = Math.max(bounds[i + 3], box[i + 3]);
    }
    shapes.push({ o, layer, box, triangles, lines, points });
  }
  if (!shapes.length) bounds = [0, 0, 0, 1, 1, 1];
  let target = bounds,
    yaw = 0.5,
    pitch = 0.52,
    zoom = 1,
    pan = [0, 0],
    selection = null;
  let queued = 0,
    disposed = false,
    camera = null,
    pointer = null;
  const gl = canvas.getContext("webgl", { alpha: true, antialias: true });
  const ctx = gl ? null : canvas.getContext("2d");
  const listeners = [];
  function listen(event, fn, opts) {
    canvas.addEventListener(event, fn, opts);
    listeners.push(() => canvas.removeEventListener(event, fn, opts));
  }
  const rgb = (s) =>
    [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16) / 255);
  const colorOf = (s) =>
    s.o.guid === selection
      ? "#dafa79"
      : s.o.kind === "curve" || s.o.kind === "point"
        ? "#ecab82"
        : colors.get(s.layer);
  const origin = [0, 1, 2].map((i) => (bounds[i] + bounds[i + 3]) / 2);
  let program, buffer, uniforms;
  if (gl) {
    program = gl.createProgram();
    const shader = (type, source) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS))
        throw Error(gl.getShaderInfoLog(s));
      gl.attachShader(program, s);
      gl.deleteShader(s);
    };
    shader(
      gl.VERTEX_SHADER,
      "attribute vec3 p;attribute float light;uniform vec3 centre,right,up,front,scale;varying float l;void main(){vec3 q=p-centre;gl_Position=vec4(dot(q,right)*scale.x,dot(q,up)*scale.y,-dot(q,front)*scale.z,1.);gl_PointSize=6.;l=light;}",
    );
    shader(
      gl.FRAGMENT_SHADER,
      "precision mediump float;uniform vec3 color;varying float l;void main(){gl_FragColor=vec4(color*l,1.);}",
    );
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS))
      throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    const v = [];
    for (const s of shapes) {
      s.start = v.length / 4;
      function add(p, l) {
        v.push(p[0] - origin[0], p[1] - origin[1], p[2] - origin[2], l);
      }
      for (const t of s.triangles) for (const p of t.p) add(p, t.light);
      for (const line of s.lines) for (const p of line) add(p, 1);
      for (const p of s.points) add(p, 1);
    }
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
    for (const [key, n, offset] of [
      ["p", 3, 0],
      ["light", 1, 12],
    ]) {
      const a = gl.getAttribLocation(program, key);
      gl.enableVertexAttribArray(a);
      gl.vertexAttribPointer(a, n, gl.FLOAT, false, 16, offset);
    }
    uniforms = Object.fromEntries(
      ["centre", "right", "up", "front", "scale", "color"].map((k) => [
        k,
        gl.getUniformLocation(program, k),
      ]),
    );
  }
  function projected() {
    const w = Math.max(1, canvas.clientWidth),
      h = Math.max(1, canvas.clientHeight);
    const right = [Math.cos(yaw), -Math.sin(yaw), 0],
      up = [
        Math.sin(yaw) * Math.sin(pitch),
        Math.cos(yaw) * Math.sin(pitch),
        Math.cos(pitch),
      ],
      front = [
        -Math.sin(yaw) * Math.cos(pitch),
        -Math.cos(yaw) * Math.cos(pitch),
        Math.sin(pitch),
      ];
    const span = [0, 1, 2].map((i) => target[i + 3] - target[i]);
    const maxSpan = Math.max(1, ...span);
    const extent = (d) =>
      Math.max(
        maxSpan * 0.04,
        span.reduce((n, v, i) => n + Math.abs(v * d[i]), 0),
      );
    const s =
      Math.min((w * 0.88) / extent(right), (h * 0.82) / extent(up)) * zoom;
    const centre = [0, 1, 2].map(
      (i) =>
        (target[i] + target[i + 3]) / 2 - right[i] * pan[0] + up[i] * pan[1],
    );
    const project = (p) => {
      const d = [p[0] - centre[0], p[1] - centre[1], p[2] - centre[2]];
      return [w / 2 + s * dot(d, right), h / 2 - s * dot(d, up), dot(d, front)];
    };
    return { w, h, s, right, up, front, centre, project };
  }
  function draw() {
    queued = 0;
    if (disposed) return;
    const v = (camera = projected()),
      dpr = Math.min(devicePixelRatio || 1, 2);
    const width = Math.max(1, Math.round(v.w * dpr)),
      height = Math.max(1, Math.round(v.h * dpr));
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;
    if (gl) {
      gl.viewport(0, 0, width, height);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      gl.useProgram(program);
      for (const k of ["right", "up", "front"])
        gl.uniform3fv(uniforms[k], v[k]);
      gl.uniform3fv(
        uniforms.centre,
        v.centre.map((n, i) => n - origin[i]),
      );
      const depth = Math.max(
        1,
        Math.hypot(...origin.map((_, i) => bounds[i + 3] - bounds[i])),
      );
      gl.uniform3f(uniforms.scale, (2 * v.s) / v.w, (2 * v.s) / v.h, 1 / depth);
      for (const s of shapes) {
        if (!visible.has(s.layer)) continue;
        gl.uniform3fv(uniforms.color, rgb(colorOf(s)));
        let index = s.start;
        for (const [type, count] of [
          [gl.TRIANGLES, s.triangles.length * 3],
          [gl.LINES, s.lines.length * 2],
          [gl.POINTS, s.points.length],
        ]) {
          if (count) gl.drawArrays(type, index, count);
          index += count;
        }
      }
    } else {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, v.w, v.h);
      const polys = [];
      for (const s of shapes)
        if (visible.has(s.layer)) {
          const color = rgb(colorOf(s));
          function add(p, light) {
            const points = p.map(v.project);
            polys.push({
              points,
              z: points.reduce((n, p) => n + p[2], 0) / points.length,
              color:
                "rgb(" +
                color.map((v) => Math.round(v * light * 255)).join(",") +
                ")",
            });
          }
          for (const t of s.triangles) add(t.p, t.light);
          for (const l of s.lines) add(l, 1);
          for (const p of s.points) add([p], 1);
        }
      polys.sort((a, b) => a.z - b.z);
      for (const p of polys) {
        ctx.fillStyle = p.color;
        ctx.strokeStyle = p.color;
        ctx.beginPath();
        p.points.forEach(([x, y], i) =>
          i ? ctx.lineTo(x, y) : ctx.moveTo(x, y),
        );
        if (p.points.length === 1)
          ctx.fillRect(p.points[0][0] - 2, p.points[0][1] - 2, 4, 4);
        else if (p.points.length === 2) ctx.stroke();
        else {
          ctx.closePath();
          ctx.fill();
        }
      }
    }
    onView?.({
      visible: shapes.filter((s) => visible.has(s.layer)).length,
      focused: target !== bounds,
      zoom,
    });
  }
  function invalidate() {
    if (!queued && !disposed) queued = requestAnimationFrame(draw);
  }
  function pick(x, y) {
    const v = projected();
    let best = -Infinity,
      picked = null;
    for (const s of shapes) {
      if (!visible.has(s.layer)) continue;
      for (const t of s.triangles) {
        const [a, b, c] = t.p.map(v.project),
          bx = b[0] - a[0],
          by = b[1] - a[1],
          cx = c[0] - a[0],
          cy = c[1] - a[1],
          ux = x - a[0],
          uy = y - a[1],
          area = bx * cy - by * cx;
        if (Math.abs(area) < 0.0001) continue;
        const u = (ux * cy - uy * cx) / area,
          f = (bx * uy - by * ux) / area;
        if (u < 0 || f < 0 || u + f > 1) continue;
        const z = a[2] + (b[2] - a[2]) * u + (c[2] - a[2]) * f;
        if (z > best) {
          best = z;
          picked = s.o;
        }
      }
      for (const segment of [...s.lines, ...s.points.map((p) => [p, p])]) {
        const [a, b] = segment.map(v.project),
          dx = b[0] - a[0],
          dy = b[1] - a[1],
          t = clamp(
            ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1),
            0,
            1,
          ),
          z = a[2] + t * (b[2] - a[2]);
        if (z >= best && Math.hypot(x - a[0] - t * dx, y - a[1] - t * dy) < 5) {
          best = z;
          picked = s.o;
        }
      }
    }
    onPick(picked);
  }
  listen("pointerdown", (e) => {
    if (pointer || e.button > 2) return;
    pointer = {
      id: e.pointerId,
      x: e.clientX,
      y: e.clientY,
      startX: e.clientX,
      startY: e.clientY,
      pan: e.shiftKey || e.button > 0,
      moved: false,
    };
    canvas.setPointerCapture(e.pointerId);
    canvas.focus({ preventScroll: true });
  });
  listen("pointermove", (e) => {
    if (!pointer || pointer.id !== e.pointerId) return;
    const dx = e.clientX - pointer.x,
      dy = e.clientY - pointer.y;
    pointer.moved ||=
      Math.hypot(e.clientX - pointer.startX, e.clientY - pointer.startY) > 3;
    if (pointer.moved) {
      if (pointer.pan || e.shiftKey) {
        const s = projected().s;
        pan[0] += dx / s;
        pan[1] += dy / s;
      } else {
        yaw += dx * 0.006;
        pitch = clamp(pitch + dy * 0.006, -1.56, 1.56);
      }
      invalidate();
    }
    pointer.x = e.clientX;
    pointer.y = e.clientY;
  });
  listen("pointerup", (e) => {
    if (pointer?.id !== e.pointerId) return;
    if (!pointer.moved && e.button === 0) {
      const r = canvas.getBoundingClientRect();
      pick(e.clientX - r.left, e.clientY - r.top);
    }
    pointer = null;
  });
  listen("lostpointercapture", () => {
    pointer = null;
  });
  listen("contextmenu", (e) => e.preventDefault());
  listen(
    "wheel",
    (e) => {
      e.preventDefault();
      zoom = clamp(
        zoom * Math.exp(-clamp(e.deltaY, -150, 150) * 0.003),
        0.1,
        60,
      );
      invalidate();
    },
    { passive: false },
  );
  function reset() {
    target = bounds;
    yaw = 0.5;
    pitch = 0.52;
    zoom = 1;
    pan = [0, 0];
    invalidate();
  }
  listen("keydown", (e) => {
    if (e.key === "Home") reset();
    else if (e.key === "Escape") onPick(null);
    else if (e.key === "+" || e.key === "=") zoom = clamp(zoom * 1.25, 0.1, 60);
    else if (e.key === "-") zoom = clamp(zoom / 1.25, 0.1, 60);
    else if (e.key === "ArrowLeft") yaw -= 0.13;
    else if (e.key === "ArrowRight") yaw += 0.13;
    else if (e.key === "ArrowUp") pitch = clamp(pitch + 0.1, -1.56, 1.56);
    else if (e.key === "ArrowDown") pitch = clamp(pitch - 0.1, -1.56, 1.56);
    else return;
    e.preventDefault();
    invalidate();
  });
  const observer = new ResizeObserver(invalidate);
  observer.observe(canvas);
  invalidate();
  return {
    layers,
    colors,
    drawable: shapes.length,
    setLayer(l, show) {
      if (show) visible.add(l);
      else visible.delete(l);
      if (!show && shapes.find((s) => s.o.guid === selection)?.layer === l)
        onPick(null);
      invalidate();
    },
    select(id) {
      selection = id;
      invalidate();
    },
    frame(o) {
      const s = shapes.find((s) => s.o.guid === o.guid);
      if (s) {
        // Include a neighbourhood around the item even for zero-size point locators.
        const centre = [0, 1, 2].map((i) => (s.box[i] + s.box[i + 3]) / 2);
        const minSpan =
          Math.max(1, ...[0, 1, 2].map((i) => bounds[i + 3] - bounds[i])) / 9;
        const half = [0, 1, 2].map((i) =>
          Math.max(minSpan * 0.5, (s.box[i + 3] - s.box[i]) * 0.92),
        );
        target = [
          ...centre.map((v, i) => v - half[i]),
          ...centre.map((v, i) => v + half[i]),
        ];
        zoom = 1;
        pan = [0, 0];
        invalidate();
      }
    },
    zoom(f) {
      zoom = clamp(zoom * f, 0.1, 60);
      invalidate();
    },
    plan() {
      pitch = Math.PI / 2;
      yaw = 0;
      invalidate();
    },
    reset,
    destroy() {
      disposed = true;
      cancelAnimationFrame(queued);
      observer.disconnect();
      listeners.forEach((f) => f());
      if (gl) {
        gl.deleteBuffer(buffer);
        gl.deleteProgram(program);
        gl.getExtension("WEBGL_lose_context")?.loseContext();
      }
    },
  };
};
