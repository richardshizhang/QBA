// The homepage's particle scenes: one fixed WebGL canvas behind the page. Each [data-stage] element is a
// place for the particles to gather, so they follow the layout at any width. When another stage takes the
// middle of the screen, the same particles fly there and become its shape.
(function () {
  "use strict";
  const canvas = document.getElementById("field");
  const stages = [...document.querySelectorAll("[data-stage]")];
  const S = window.QBAShapes, DATA = window.QBA_HOME;
  const gl = canvas.getContext("webgl", { alpha: true, antialias: false, premultipliedAlpha: true, powerPreference: "low-power" });
  if (!gl || !S) { document.documentElement.classList.add("no-gl"); return; }

  const small = Math.min(innerWidth, innerHeight) < 600;
  const N = small ? 16000 : 36000;
  const CAMERA = 14;         // distance in object units; smaller means stronger perspective
  const MORPH = 1900, SPREAD = 0.55; // ms, and how far the last point trails the first
  const calm = matchMedia("(prefers-reduced-motion: reduce)");

  // How each shape sits: fit = size against its stage, pitch and roll fixed, spin in radians a second,
  // sway = swing back and forth instead of turning all the way round.
  const POSE = {
    dust: { fit: 1, pitch: 0, roll: 0, yaw: 0, spin: 0.05 },
    ribose: { fit: 0.8, pitch: 0.12, roll: 0, yaw: -0.35, sway: 0.75, rate: 0.35, cx: -0.12 },
    dna: { fit: 0.68, pitch: 0.1, roll: -0.55, yaw: 0, spin: 0.32, cx: -0.05, cy: -0.2 },
    nucleosome: { fit: 0.9, pitch: 0.42, roll: 0.1, yaw: 0.1, sway: 0.55, rate: 0.35 },
    virus: { fit: 0.84, pitch: 0.35, roll: 0.15, yaw: 0, spin: 0.2 },
    cell: { fit: 0.9, pitch: 0.28, roll: 0.16, yaw: 0.35, sway: 0.6, rate: 0.28 },
    courses: { fit: 0.54, pitch: 0.06, roll: 0, yaw: -0.08, sway: 0.16, rate: 0.4 },
    faculty: { fit: 1.0, pitch: 0.3, roll: 0, yaw: 0.4, spin: 0.14 },
  };

  /* ---------- shaders ---------- */
  const VERT = `
    precision highp float;
    attribute vec4 a0, n0, a1, n1; attribute vec2 seed;
    uniform mat3 R0, R1; uniform vec3 C0, C1; uniform vec2 P; uniform vec2 view; uniform float dpr, T, dark, point, flat0, time;
    uniform vec3 palette[12];
    varying vec4 tint;
    vec4 place(vec3 p, mat3 R, vec3 C, float isFlat) { // screen pixels, depth, perspective
      vec3 v = R * p; float k = mix(${CAMERA.toFixed(1)} / (${CAMERA.toFixed(1)} - v.z), 1.0, isFlat);
      return vec4(C.x + v.x * C.z * k, C.y - v.y * C.z * k, v.z, k);
    }
    float shade(vec3 n, mat3 R, float z) {
      float fog = mix(0.42, 1.0, smoothstep(-1.1, 0.9, z));
      if (dot(n, n) < 0.01) return 0.8 * fog;
      vec3 m = R * n;
      float lit = max(0.0, dot(m, normalize(vec3(-0.5, 0.65, 0.6))));
      float rim = pow(1.0 - abs(m.z), 1.5);
      // Ink stipple on light grounds is dense in shadow; on dark grounds the points are the light.
      float ink = mix(0.34 + 0.75 * (1.0 - lit), 0.22 + 0.95 * lit, dark) + 0.3 * rim;
      return ink * mix(0.1, 1.0, smoothstep(-0.25, 0.3, m.z)) * fog;
    }
    vec3 pick(float i) { // some GPUs need a loop here: no free indexing into uniforms
      vec3 c = palette[0];
      for (int k = 1; k < 12; k++) if (abs(i - float(k)) < 0.5) c = palette[k];
      return c;
    }
    void main() {
      float t = clamp(T * ${(1 + SPREAD).toFixed(2)} - seed.x * ${SPREAD.toFixed(2)}, 0.0, 1.0);
      t = t * t * t * (t * (6.0 * t - 15.0) + 10.0);
      vec4 p0 = place(a0.xyz, R0, C0, flat0), p1 = place(a1.xyz, R1, C1, 0.0);
      vec4 p = mix(p0, p1, t);
      float mid = sin(t * 3.14159);
      float a = seed.y * 6.28318 + t * 2.0;
      p.xy += vec2(cos(a), sin(a)) * mid * C1.z * 0.2 * (0.3 + seed.x);
      p.xy += vec2(cos(a * 3.0 + time), sin(a * 5.0 + time * 1.3)) * 0.35; // a slight shimmer
      gl_Position = vec4(p.x / view.x * 2.0 - 1.0, 1.0 - p.y / view.y * 2.0, 0.0, 1.0);
      gl_PointSize = max(1.0, point * mix(a0.w, a1.w, t) * p.w * dpr);
      float alpha = mix(shade(n0.xyz, R0, p0.z), shade(n1.xyz, R1, p1.z), t);
      tint = vec4(mix(pick(n0.w), pick(n1.w), t), clamp(alpha, 0.0, 1.0));
    }`;
  const FRAG = `
    precision mediump float; varying vec4 tint;
    void main() {
      float d = length(gl_PointCoord - 0.5);
      float a = tint.a * (1.0 - smoothstep(0.32, 0.5, d));
      gl_FragColor = vec4(tint.rgb * a, a);
    }`;
  const compile = (type, src) => {
    const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  const makeBuffer = (data) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW); return b; };

  const seeds = new Float32Array(N * 2);
  for (let i = 0; i < N * 2; i++) seeds[i] = Math.random();
  let prog, U, A, seedBuf;
  const cpu = {}, gpu = {}; // shape name -> arrays, and buffers
  function setup() {
    prog = gl.createProgram();
    gl.attachShader(prog, compile(gl.VERTEX_SHADER, VERT)); gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(prog); gl.useProgram(prog);
    U = new Proxy({}, { get: (o, k) => (k in o ? o[k] : (o[k] = gl.getUniformLocation(prog, k))) });
    A = Object.fromEntries(["a0", "n0", "a1", "n1", "seed"].map((k) => [k, gl.getAttribLocation(prog, k)]));
    seedBuf = makeBuffer(seeds);
    for (const k in gpu) delete gpu[k];
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  }
  const shape = (name) => (cpu[name] ??= S.build(name, N, DATA[name]));
  function buffers(name) {
    return (gpu[name] ??= { a: makeBuffer(shape(name).a), b: makeBuffer(shape(name).b) });
  }
  function bind(loc, buf, size) {
    gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
  }

  /* ---------- layout ---------- */
  let W = 0, H = 0, dpr = 1, boxes = [];
  function measure() {
    W = document.documentElement.clientWidth; H = innerHeight;
    dpr = Math.min(devicePixelRatio || 1, 2);
    // The canvas is sized in CSS to the large viewport, so a phone's collapsing toolbar doesn't rescale it.
    const ch = canvas.clientHeight || H;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(ch * dpr); canvas.cssH = ch;
    boxes = stages.map((el) => { const r = el.getBoundingClientRect(); return { x: r.left, y: r.top + scrollY, w: r.width, h: r.height }; });
    wake();
  }
  function frameOf(name, stage) { // centre in page pixels, and pixels per object unit
    const b = boxes[stage], pose = POSE[name], half = Math.min(b.w, b.h) / 2;
    if (name === "courses") { // wider than tall; on a phone it runs off the right edge so the codes stay readable
      const phone = b.w < 520, s = phone ? b.w / 2.6 : Math.min(b.w / 3.5, b.h / 2.25);
      return { x: b.x + b.w / 2 + (phone ? 0.4 * s : 0), y: b.y + b.h / 2, s };
    }
    const s = half * pose.fit;
    return { x: b.x + b.w / 2 + (pose.cx || 0) * s, y: b.y + b.h / 2 + (pose.cy || 0) * s, s };
  }

  /* ---------- state ---------- */
  const turn = { yaw: 0, pitch: 0, vy: 0, vp: 0 };
  const ptr = { x: 0, y: 0, on: false }; // on = over a stage
  let clock = 0, paused = false, dragging = false;
  let from = { name: "dust", stage: 0 }, to = { name: "dust", stage: 0 }, T = 1;
  let heroShape = "ribose", active = 0, raf = 0, last = 0, visible = true;
  let palette = new Float32Array(36), dark = 0;
  const listeners = [];

  function rotation(name) {
    const p = POSE[name];
    const yaw = p.yaw + turn.yaw + (p.sway ? p.sway * Math.sin(clock * p.rate) : p.spin * clock), pitch = p.pitch + turn.pitch;
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cx = Math.cos(pitch), sx = Math.sin(pitch), cz = Math.cos(p.roll), sz = Math.sin(p.roll);
    // pitch * roll * yaw, as rows
    const m = [cz * cy, -sz, cz * sy, sz * cy, cz, sz * sy, -sy, 0, cy];
    return [m[0], m[1], m[2], cx * m[3] - sx * m[6], cx * m[4] - sx * m[7], cx * m[5] - sx * m[8], sx * m[3] + cx * m[6], sx * m[4] + cx * m[7], sx * m[5] + cx * m[8]];
  }
  const IDENTITY = [1, 0, 0, 0, 1, 0, 0, 0, 1];
  const columns = (m) => [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]];
  function project(p, m, f, out = {}) { // object point to page pixels; must match place() in the shader
    const x = m[0] * p[0] + m[1] * p[1] + m[2] * p[2], y = m[3] * p[0] + m[4] * p[1] + m[5] * p[2], z = m[6] * p[0] + m[7] * p[1] + m[8] * p[2];
    const k = CAMERA / (CAMERA - z);
    out.x = f.x + x * f.s * k; out.y = f.y - y * f.s * k; out.z = z; out.k = k;
    return out;
  }
  const ease = (T, seed) => { const t = Math.min(1, Math.max(0, T * (1 + SPREAD) - seed * SPREAD)); return t * t * t * (t * (6 * t - 15) + 10); };

  // Interrupted mid-flight: freeze every point where it is (in page pixels), and start the new flight from there.
  function freeze() {
    const A0 = shape(from.name), A1 = shape(to.name), flat = from.name === "frozen";
    const m0 = flat ? IDENTITY : rotation(from.name), m1 = rotation(to.name);
    const f0 = flat ? null : frameOf(from.name, from.stage), f1 = frameOf(to.name, to.stage);
    const a = new Float32Array(N * 4), b = new Float32Array(N * 4), u = {}, v = {};
    for (let i = 0; i < N; i++) {
      const j = i * 4, t = ease(T, seeds[i * 2]);
      if (flat) { u.x = A0.a[j]; u.y = -A0.a[j + 1]; } else project(A0.a.subarray(j, j + 3), m0, f0, u);
      project(A1.a.subarray(j, j + 3), m1, f1, v);
      const mid = Math.sin(t * Math.PI) * f1.s * 0.2 * (0.3 + seeds[i * 2]), an = seeds[i * 2 + 1] * 6.28318 + t * 2;
      a[j] = u.x + (v.x - u.x) * t + Math.cos(an) * mid;
      a[j + 1] = -(u.y + (v.y - u.y) * t + Math.sin(an) * mid);
      a[j + 3] = A0.a[j + 3] + (A1.a[j + 3] - A0.a[j + 3]) * t;
      b[j + 3] = t > 0.5 ? A1.b[j + 3] : A0.b[j + 3];
    }
    if (gpu.frozen) { gl.deleteBuffer(gpu.frozen.a); gl.deleteBuffer(gpu.frozen.b); delete gpu.frozen; }
    cpu.frozen = { a, b };
    return { name: "frozen", stage: to.stage };
  }
  function go(name, stage) {
    if (to.name === name && to.stage === stage) return;
    const still = calm.matches;
    from = still || T >= 1 ? to : freeze();
    to = { name, stage };
    T = still ? 1 : 0;
    turn.vy = turn.vp = 0;
    listeners.forEach((f) => f(name, stage));
    wake();
  }

  function pickStage() { // the stage nearest the middle of the screen; ties go to the current one
    const mid = scrollY + H / 2;
    let best = active, dist = Infinity, seen = false;
    boxes.forEach((b, i) => {
      if (b.y < scrollY + H && b.y + b.h > scrollY) seen = true;
      const d = Math.abs(b.y + b.h / 2 - mid) - (i === active ? 40 : 0);
      if (d < dist) { dist = d; best = i; }
    });
    visible = seen;
    active = best;
    const want = stages[active].dataset.stage;
    go(want === "hero" ? heroShape : want, active);
  }

  /* ---------- labels: real text laid over the course and faculty shapes ---------- */
  const labels = stages.map((el) => {
    const kind = el.dataset.stage;
    if (kind === "hero") return null;
    const box = el.querySelector(".labels"), pts = kind === "courses" ? S.coursePos(DATA.courses) : S.clusterPos(DATA.faculty);
    const texts = kind === "courses"
      ? DATA.courses.nodes.map((n) => S.courseCode(n.id))
      : DATA.faculty.clusters.map((c) => c.name);
    const els = texts.map((t, i) => {
      const s = document.createElement("span"); s.textContent = t;
      if (kind === "faculty") s.dataset.hue = DATA.faculty.clusters[i].color;
      box.append(s); return s;
    });
    return { kind, box, pts, els };
  });
  function drawLabels() {
    labels.forEach((l, i) => {
      if (!l) return;
      const on = to.stage === i && to.name === l.kind && T > 0.72;
      l.box.style.opacity = on ? Math.min(1, (T - 0.72) / 0.24) : 0;
      if (!on) return;
      const f = frameOf(l.kind, i), m = rotation(l.kind), b = boxes[i], q = {};
      if (l.kind === "courses") l.box.style.fontSize = `${Math.min(13, f.s * 0.063)}px`;
      const taken = [];
      const room = document.documentElement.clientWidth;
      l.els.map((el, k) => [el, k, project(l.pts[k], m, f, {})]).sort((a, c) => c[2].z - a[2].z).forEach(([el, , q]) => {
        let x = q.x - b.x; const y = q.y - b.y - (l.kind === "faculty" ? f.s * 0.19 * q.k : 0); // cluster names sit above their spheres
        if (l.kind === "faculty") { // keep names on the screen
          el.wide ??= el.offsetWidth;
          x = Math.max(el.wide / 2 + 4 - b.x, Math.min(room - b.x - el.wide / 2 - 4, x));
        }
        el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -50%)`;
        if (l.kind !== "faculty") return;
        // Only clusters facing the viewer get a name, and never two names on top of each other.
        const clash = taken.some((r) => Math.abs(r.x - x) < (r.w + el.wide) / 2 + 6 && Math.abs(r.y - y) < 24);
        const show = q.z > 0.05 && !clash;
        if (show) taken.push({ x, y, w: el.wide });
        el.classList.toggle("on", show);
      });
    });
  }

  /* ---------- the name of whatever is under the cursor ---------- */
  const tip = document.createElement("div"), ring = document.createElement("div");
  tip.className = "tip"; ring.className = "tip-ring"; tip.setAttribute("aria-hidden", "true"); ring.setAttribute("aria-hidden", "true");
  const tipName = document.createElement("b"), tipDetail = document.createElement("span");
  tip.append(tipName, tipDetail); document.body.append(ring, tip);
  function partUnder() {
    if (!ptr.on || dragging || T < 1 || !visible || to.name === "dust") return null;
    const f = frameOf(to.name, to.stage), m = rotation(to.name), q = {}, py = ptr.y + scrollY;
    let best = null, top = -Infinity;
    for (const part of shape(to.name).parts) {
      project(part.p, m, f, q);
      if (part.front && q.z < 0) continue;
      const dx = ptr.x - q.x, dy = py - q.y, s = f.s * q.k;
      let z = q.z;
      if (part.box) { if (Math.abs(dx) > part.box[0] * s || Math.abs(dy) > part.box[1] * s) continue; }
      else {
        const r = Math.max(part.r * s, 6), d = Math.hypot(dx, dy); // thin parts get at least 6px to aim at
        if (d > r || (part.rim && d < r * part.rim)) continue;
        z += part.r * Math.sqrt(1 - (d / r) ** 2); // the surface nearest the viewer wins
      }
      if (part.low) z -= 10; else if (part.thin) z -= 5;
      if (z > top) { top = z; best = { part, x: q.x, y: q.y - scrollY, r: part.r * s }; }
    }
    return best;
  }
  function drawTip() {
    const hit = partUnder();
    tip.classList.toggle("on", !!hit); ring.classList.toggle("on", !!hit?.part.ring);
    if (!hit) return;
    if (tip.part !== hit.part) {
      tip.part = hit.part; tipName.textContent = hit.part.name; tipDetail.textContent = hit.part.detail;
      tip.w = tip.offsetWidth; tip.h = tip.offsetHeight;
    }
    const x = ptr.x + 16 + tip.w > W - 8 ? ptr.x - 16 - tip.w : ptr.x + 16; // flips at the right edge
    const y = ptr.y + 18 + tip.h > H - 8 ? ptr.y - 14 - tip.h : ptr.y + 18;
    tip.style.transform = `translate(${Math.max(8, x).toFixed(1)}px, ${y.toFixed(1)}px)`;
    if (hit.part.ring) {
      const d = hit.r * 2 + 8;
      ring.style.width = ring.style.height = `${d.toFixed(1)}px`;
      ring.style.transform = `translate(${(hit.x - d / 2).toFixed(1)}px, ${(hit.y - d / 2).toFixed(1)}px)`;
    }
  }

  /* ---------- drawing ---------- */
  function setFrame(i, at, isFlat) {
    const m = isFlat ? IDENTITY : rotation(at.name), f = isFlat ? { x: 0, y: 0, s: 1 } : frameOf(at.name, at.stage);
    gl.uniformMatrix3fv(U[`R${i}`], false, columns(m));
    gl.uniform3f(U[`C${i}`], f.x, f.y - scrollY, f.s);
  }
  function draw() {
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    if (!visible) return;
    const g0 = buffers(from.name), g1 = buffers(to.name);
    bind(A.a0, g0.a, 4); bind(A.n0, g0.b, 4); bind(A.a1, g1.a, 4); bind(A.n1, g1.b, 4); bind(A.seed, seedBuf, 2);
    const flat = from.name === "frozen";
    setFrame(0, from, flat); setFrame(1, to, false);
    gl.uniform1f(U.flat0, flat ? 1 : 0);
    gl.uniform2f(U.view, W, canvas.cssH); gl.uniform1f(U.dpr, dpr); gl.uniform1f(U.T, T); gl.uniform1f(U.time, clock * 1.5);
    gl.uniform1f(U.dark, dark); gl.uniform1f(U.point, small ? 1.5 : 1.8);
    gl.uniform3fv(U["palette[0]"], palette);
    gl.drawArrays(gl.POINTS, 0, N);
    drawLabels(); drawTip();
  }
  function tick(now) {
    raf = 0;
    const dt = Math.min(50, now - last || 16); last = now;
    const moving = !paused && !calm.matches;
    if (moving && !dragging) clock += dt / 1000;
    if (T < 1) T = Math.min(1, T + dt / MORPH);
    if (!dragging) { turn.yaw += turn.vy * dt; turn.pitch = turn.pitch * Math.exp(-dt / 900) + turn.vp * dt; if (POSE[to.name].sway) turn.yaw = Math.atan2(Math.sin(turn.yaw), Math.cos(turn.yaw)) * Math.exp(-dt / 1400); turn.vy *= Math.exp(-dt / 400); turn.vp *= Math.exp(-dt / 400); }
    draw();
    const settling = Math.abs(turn.vy) > 1e-5 || Math.abs(turn.pitch) > 0.002 || (POSE[to.name].sway && Math.abs(turn.yaw) > 0.002);
    if (visible && (moving || T < 1 || dragging || settling)) wake();
  }
  function wake() { if (!raf && !document.hidden) raf = requestAnimationFrame(tick); }

  /* ---------- colour ---------- */
  function readPalette() {
    const css = getComputedStyle(document.documentElement);
    const names = ["--p-main", "--p-gold", "--p-ink", "--p-wire", "--s-blue", "--s-orange", "--s-aqua", "--s-yellow", "--s-magenta", "--s-green", "--s-violet", "--s-red"];
    names.forEach((n, i) => {
      const h = css.getPropertyValue(n).trim().slice(1);
      for (let k = 0; k < 3; k++) palette[i * 3 + k] = parseInt(h.slice(k * 2, k * 2 + 2), 16) / 255;
    });
    dark = css.getPropertyValue("--is-dark").trim() === "1" ? 1 : 0;
    wake();
  }

  /* ---------- input ---------- */
  const overStage = () => { ptr.on = !!document.elementFromPoint(ptr.x, ptr.y)?.closest("[data-stage]"); };
  addEventListener("scroll", () => { pickStage(); if (ptr.on) overStage(); if (ptr.touch) ptr.on = ptr.touch = false; wake(); }, { passive: true });
  new ResizeObserver(() => { measure(); pickStage(); }).observe(document.body);
  addEventListener("resize", measure);
  document.addEventListener("visibilitychange", () => { last = 0; wake(); });
  calm.addEventListener("change", wake);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", readPalette);
  addEventListener("pointermove", (e) => {
    if (e.pointerType === "touch") return;
    ptr.x = e.clientX; ptr.y = e.clientY; overStage(); wake();
  }, { passive: true });
  document.documentElement.addEventListener("pointerleave", (e) => { if (e.pointerType !== "touch") { ptr.on = false; wake(); } });
  stages.forEach((el, i) => {
    let x = 0, y = 0, moved = 0, t = 0;
    el.addEventListener("pointerdown", (e) => {
      if (e.button) return;
      x = e.clientX; y = e.clientY; moved = 0; t = e.timeStamp; dragging = true; el.setPointerCapture(e.pointerId); wake();
    });
    el.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      const dx = e.clientX - x, dy = e.clientY - y, dt = Math.max(8, e.timeStamp - t);
      x = e.clientX; y = e.clientY; t = e.timeStamp; moved += Math.abs(dx) + Math.abs(dy);
      const g = el.dataset.stage === "courses" ? 0.0022 : 0.007;
      turn.yaw += dx * g; turn.pitch = Math.max(-1.2, Math.min(1.2, turn.pitch + dy * g));
      turn.vy = dx * g / dt; turn.vp = 0; wake();
    });
    const end = (e) => {
      if (!dragging) return;
      dragging = false;
      if (e.type === "pointerup" && moved < 6) {
        el.dispatchEvent(new CustomEvent("tap"));
        // No hovering on a touch screen, so a tap names a course or a professor. (In the hero it changes the shape.)
        if (e.pointerType === "touch" && el.dataset.stage !== "hero") { ptr.x = e.clientX; ptr.y = e.clientY; ptr.on = ptr.touch = true; }
      }
      wake();
    };
    el.addEventListener("pointerup", end); el.addEventListener("pointercancel", end);
  });

  canvas.addEventListener("webglcontextlost", (e) => { e.preventDefault(); cancelAnimationFrame(raf); raf = 0; });
  canvas.addEventListener("webglcontextrestored", () => { setup(); wake(); });

  /* ---------- start ---------- */
  setup(); readPalette(); measure();
  window.QBAScene = {
    show(name) { heroShape = name; if (stages[active].dataset.stage === "hero") go(name, active); },
    setPaused(v) { paused = v; wake(); },
    onShape(f) { listeners.push(f); },
    get hero() { return stages[active].dataset.stage === "hero"; },
    get hovering() { return tip.classList.contains("on"); },
    readPalette,
    still(on, at = 0) { paused = on; clock = at; T = 1; wake(); }, // for screenshots
  };
  pickStage();
  // Build the rest while the first shape gathers, so later flights start without a hitch.
  const rest = Object.keys(POSE).filter((n) => n !== "dust");
  const idle = window.requestIdleCallback || ((f) => setTimeout(f, 60));
  (function next() { const n = rest.shift(); if (n) idle(() => { shape(n); next(); }); })();
})();
