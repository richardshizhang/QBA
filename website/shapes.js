// Point clouds for the homepage. Each shape is a list of primitives (spheres, tubes, curves) sampled evenly
// by area. Positions are in object units (about 1 = the edge of the stage), y up, z toward the viewer.
// A point is: a = [x, y, z, size], b = [normal x, y, z, colour index]. A zero normal means "a line, don't shade".
(function () {
  "use strict";
  const TAU = Math.PI * 2;
  const COLOUR = { main: 0, gold: 1, ink: 2, wire: 3, blue: 4, orange: 5, aqua: 6, yellow: 7, magenta: 8, green: 9, violet: 10, red: 11 };

  // Small seeded generator, so every visit draws the same sculptures.
  let state = 1;
  const seed = (s) => { state = s; };
  const rnd = () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };

  const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const len = (a) => Math.hypot(a[0], a[1], a[2]);
  const unit = (a) => mul(a, 1 / (len(a) || 1));
  const lerp = (a, b, t) => add(mul(a, 1 - t), b, t);
  const onSphere = () => {
    const z = rnd() * 2 - 1, a = rnd() * TAU, r = Math.sqrt(1 - z * z);
    return [r * Math.cos(a), r * Math.sin(a), z];
  };

  /* ---------- primitives: { w: share of the points, f: () => [position, normal, colour, size] } ---------- */
  const sphere = (c, r, col, o = {}) => ({
    w: (o.density ?? 1) * 4 * Math.PI * r * r,
    f: () => {
      let n = onSphere();
      if (o.dome && n[0] * o.dome[0] + n[1] * o.dome[1] + n[2] * o.dome[2] < 0) n = mul(n, -1); // outward half only
      return [add(c, n, r), o.normal ? o.normal(n) : n, col, o.size ?? 1];
    },
  });
  // A tube around curve(u), u from 0 to 1.
  const tube = (curve, r, length, col, o = {}) => ({
    w: (o.density ?? 1) * TAU * r * length,
    f: () => {
      const u = rnd(), p = curve(u), t = unit(sub(curve(u + 1e-3), curve(u - 1e-3)));
      const e = unit(cross(t, Math.abs(t[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0])), g = cross(t, e), a = rnd() * TAU;
      const n = add(mul(e, Math.cos(a)), g, Math.sin(a));
      return [add(p, n, r), n, col, o.size ?? 1];
    },
  });
  const rod = (a, b, r, col, o) => tube((u) => lerp(a, b, u), r, len(sub(b, a)), col, o);
  // An unshaded thread: w is its share directly.
  const thread = (curve, w, col, size = 0.8, spread = 0) => ({
    w,
    f: () => [add(curve(rnd()), onSphere(), spread * rnd()), [0, 0, 0], col, size],
  });

  // What the cursor can name: a ball at p with radius r. Options: ring = outline it when hovered,
  // front = only when it faces the viewer, thin = gives way to solid parts, low = only if nothing else is under the cursor.
  let parts = [];
  const mark = (p, r, name, detail = "", o = {}) => parts.push({ p, r, name, detail, ...o });
  const markAlong = (curve, n, r, name, detail, o) => { for (let i = 0; i <= n; i++) mark(curve(i / n), r, name, detail, o); };

  function sample(prims, n) {
    const total = prims.reduce((s, p) => s + p.w, 0);
    const pts = [];
    let acc = 0;
    for (const p of prims) {
      acc += p.w;
      const upto = Math.round((acc / total) * n);
      while (pts.length < upto) pts.push(p.f());
    }
    // Loosely sort by height, so a morph flows from one shape to the next instead of exploding.
    const key = pts.map((p) => p[0][1] + (rnd() - 0.5) * 0.7);
    const order = key.map((_, i) => i).sort((i, j) => key[i] - key[j]);
    const a = new Float32Array(n * 4), b = new Float32Array(n * 4);
    order.forEach((i, k) => {
      const [p, nn, c, s] = pts[i];
      a.set([p[0], p[1], p[2], s], k * 4);
      b.set([nn[0], nn[1], nn[2], c], k * 4);
    });
    return { a, b };
  }

  /* ---------- the five scales ---------- */

  // Beta-D-ribose, posed as the logo's Q: ring oxygen (O4') upper right, C4' lower right with C5' as the tail.
  // The other oxygens keep their real sides: O1' and C5' on one face, O2' and O3' on the other. All oxygens are gold.
  function ribose() {
    const R = 0.62, at = (deg, z) => [R * Math.cos(deg * TAU / 360), R * Math.sin(deg * TAU / 360) + 0.06, z];
    const O4 = at(18, 0.02), C1 = at(90, -0.05), C2 = at(162, 0.12), C3 = at(234, -0.1), C4 = at(306, 0.05);
    const ring = [O4, C1, C2, C3, C4];
    const out = (p, z, k) => add(p, mul(unit([p[0], p[1] - 0.06, z * R]), k));
    const C5 = add(C4, [0.36, -0.28, -0.1]), O5 = add(C5, [0.33, 0.03, -0.16]);
    const O1 = out(C1, -1.15, 0.4), O2 = out(C2, 1.3, 0.4), O3 = out(C3, 1.3, 0.4);
    const C = COLOUR.main, O = COLOUR.gold, bond = 0.06, prims = [];
    const atom = (p, r, label) => mark(p, r, label[0] === "C" ? "Carbon" : "Oxygen", label, { ring: true });
    [C1, C2, C3, C4].forEach((p, i) => atom(p, 0.15, `C${i + 1}′`)); atom(C5, 0.14, "C5′");
    atom(O4, 0.19, "O4′, the ring oxygen");
    [[O1, 1], [O2, 2], [O3, 3], [O5, 5]].forEach(([p, i]) => atom(p, 0.12, `O${i}′, in a hydroxyl group`));
    ring.forEach((p, i) => prims.push(rod(p, ring[(i + 1) % 5], bond, C, { density: 1.2 })));
    for (const [p, q] of [[C4, C5], [C5, O5], [C1, O1], [C2, O2], [C3, O3]]) prims.push(rod(p, q, bond * 0.8, C));
    for (const p of [C1, C2, C3, C4]) prims.push(sphere(p, 0.15, C));
    prims.push(sphere(C5, 0.14, C), sphere(O4, 0.19, O, { density: 1.2, size: 1.1 }));
    for (const p of [O1, O2, O3, O5]) prims.push(sphere(p, 0.12, O));
    return prims;
  }

  // B-DNA: right-handed, 10.5 base pairs a turn, 0.34 nm a step, 2 nm across, with a wide and a narrow groove.
  const GROOVE = 2.4; // angle between the two backbones, in radians
  function dna() {
    const nm = 0.42, bp = 26, r = nm, rise = 0.34 * nm, turn = TAU / 10.5, prims = [];
    const at = (k, off, rr = r) => [rr * Math.sin(k * turn + off), (k - (bp - 1) / 2) * rise, rr * Math.cos(k * turn + off)];
    const L = Math.hypot((bp + 1) * rise, (bp + 1) * turn * r);
    for (const off of [0, GROOVE]) {
      const side = (u) => at(u * (bp + 1) - 1, off);
      prims.push(tube(side, 0.05, L, COLOUR.main, { density: 1.5 }));
      markAlong(side, 110, 0.06, "Backbone", "Sugars and phosphates");
    }
    for (let k = 0; k < bp; k++) {
      const p = at(k, 0), q = at(k, GROOVE), m = lerp(p, q, k % 3 ? 0.56 : 0.44);
      markAlong((u) => lerp(p, q, 0.12 + u * 0.76), 9, 0.035, "Base pair", "One of 10.5 in each turn");
      prims.push(rod(p, m, 0.022, COLOUR.main, { density: 1.1 }), rod(m, q, 0.022, k % 2 ? COLOUR.gold : COLOUR.main, { density: 1.1 }));
    }
    return prims;
  }

  // Nucleosome: 147 base pairs wrapped 1.65 left-handed turns around eight histones.
  function nucleosome() {
    const nm = 1 / 5.9, R = 4.18, turns = 1.65, pitch = 2.6, bp = 147, link = 14, prims = [];
    const span = turns * TAU;
    const axis = (k) => {
      const f = Math.min(1, Math.max(0, k / bp)), th = (f - 0.5) * span + TAU / 4;
      const p = [R * Math.cos(th), R * Math.sin(th), -pitch * turns * (f - 0.5)];
      const t = unit([-R * Math.sin(th), R * Math.cos(th), -pitch / TAU]);
      const e = [Math.cos(th), Math.sin(th), 0];
      const over = k < 0 ? k : k > bp ? k - bp : 0; // linker DNA runs off straight at both ends
      return { p: add(add(p, t, over * 0.34), e, Math.abs(over) * 0.07), t, e };
    };
    const strand = (k, off) => {
      const { p, t, e } = axis(k), g = cross(t, e), a = k * TAU / 10.2 + off;
      return mul(add(add(p, e, Math.cos(a)), g, Math.sin(a)), nm);
    };
    const n = bp + 2 * link, L = n * Math.hypot(0.34, TAU / 10.2) * nm;
    for (const off of [0, GROOVE]) prims.push(tube((u) => strand(u * n - link, off), 0.027, L, COLOUR.main, { density: 1.7 }));
    for (let k = -link; k <= bp + link; k += 0.5) {
      const linker = k < 0 || k > bp;
      for (const off of [0, GROOVE]) mark(strand(k, off), 0.035, linker ? "Linker DNA" : "DNA", linker ? "Leads to the next nucleosome" : "147 base pairs, wrapped 1.65 times");
    }
    for (let k = -link; k <= bp + link; k += 1) prims.push(rod(strand(k, 0), strand(k, GROOVE), 0.008, COLOUR.main, { density: 0.5 }));
    const histone = ["H2A", "H2B", "H4", "H3", "H3", "H4", "H2B", "H2A"]; // in order along the DNA
    for (let i = 0; i < 8; i++) {
      const th = (i / 8) * span * 0.93 - span * 0.465 + TAU / 4, z = -pitch * turns * ((i + 0.5) / 8 - 0.5) * 0.8;
      const c = mul([2.05 * Math.cos(th), 2.05 * Math.sin(th), z], nm);
      mark(c, 1.4 * nm, `Histone ${histone[i]}`, "One of eight in the core", { ring: true });
      prims.push(sphere(c, 1.4 * nm, COLOUR.gold, { density: 1.15 }));
    }
    return prims;
  }

  // Adenovirus capsid: 240 hexons and 12 pentons on a T = 25 icosahedron, with a fibre at each corner.
  function virus() {
    const g = (1 + Math.sqrt(5)) / 2, v = [];
    for (const s of [-1, 1]) for (const t of [-g, g]) v.push([0, s, t], [s, t, 0], [t, 0, s]);
    const V = v.map(unit), edge = Math.min(...V.slice(1).map((p) => len(sub(p, V[0])))), seen = new Map();
    for (let i = 0; i < 12; i++) for (let j = i + 1; j < 12; j++) for (let k = j + 1; k < 12; k++) {
      if ([[i, j], [j, k], [i, k]].some(([p, q]) => len(sub(V[p], V[q])) > edge * 1.01)) continue;
      for (let a = 0; a <= 5; a++) for (let b = 0; a + b <= 5; b++) {
        const p = mul(add(add(mul(V[i], a), V[j], b), V[k], 5 - a - b), 0.2);
        seen.set(p.map((x) => (Math.round(x * 1e4) / 1e4 + 0).toFixed(3)).join(), [p, Math.max(a, b, 5 - a - b) === 5]);
      }
    }
    const k = 0.78, prims = [];
    for (const [p, corner] of seen.values()) {
      const o = unit(p), c = mul(lerp(p, o, 0.12), k);
      mark(c, corner ? 0.088 : 0.08, corner ? "Penton" : "Hexon", corner ? "One of 12, at the corners" : "One of 240", { ring: true, front: true });
      // Normals lean outward, so the far side of the shell fades and the near side reads as solid.
      prims.push(sphere(c, corner ? 0.088 : 0.074, corner ? COLOUR.gold : COLOUR.main, { dome: o, normal: (n) => unit(add(mul(o, 0.45), n, 1)) }));
      if (corner) {
        const tip = mul(o, 1.12);
        markAlong((u) => lerp(mul(o, 0.9), tip, u), 7, 0.03, "Fiber", "Grips the cell it infects");
        prims.push(rod(c, tip, 0.011, COLOUR.main, { density: 1.6 }), sphere(tip, 0.036, COLOUR.gold, { density: 1.8 }));
      }
    }
    return prims;
  }

  // A human cell in metaphase: 46 chromosomes lined up between two spindle poles.
  function cell() {
    const prims = [], poles = [[-0.6, 0, 0], [0.6, 0, 0]], R = 0.98;
    mark([0, 0, 0], R * 1.03, "Cell membrane", "", { low: true, rim: 0.9 });
    mark([0, 0, 0], R * 0.9, "Cytoplasm", "", { low: true });
    prims.push({ w: 3.4, f: () => {
      const n = onSphere(), r = R * (1 + 0.012 * Math.sin(n[0] * 9 + n[1] * 7) + 0.01 * Math.sin(n[2] * 13));
      return [mul(n, r), n, COLOUR.main, 0.85];
    } });
    for (let i = 0; i < 46; i++) {
      const rr = 0.44 * Math.sqrt((i + 0.6) / 46), a = i * 2.39996;
      const c = [(rnd() - 0.5) * 0.05, rr * Math.cos(a), rr * Math.sin(a)];
      const dir = unit([(rnd() - 0.5) * 0.5, rnd() - 0.5, rnd() - 0.5]), L = 0.045 + rnd() * 0.05;
      mark(c, 0.06, "Chromosome", "One of 46, copied and ready to split");
      for (const s of [-1, 1]) {
        const bend = (u) => { const t = u * 2 - 1; return add(add(c, dir, t * L), [1, 0, 0], s * (0.016 + 0.022 * t * t)); };
        prims.push(tube(bend, 0.015, L * 2, COLOUR.gold, { density: 4, size: 1.05 }));
        const fiber = (u) => {
          const p = lerp(poles[s < 0 ? 0 : 1], c, u), bow = Math.sin(u * Math.PI) * 0.22;
          return [p[0], p[1] * (1 + bow), p[2] * (1 + bow)];
        };
        markAlong((u) => fiber(0.08 + u * 0.8), 8, 0.02, "Spindle microtubule", "Pulls the chromosome copies apart", { thin: true });
        prims.push(thread(fiber, 0.03, COLOUR.main, 0.75));
      }
    }
    for (const p of poles) {
      mark(p, 0.05, "Spindle pole", "Where the microtubules start", { ring: true });
      prims.push(sphere(p, 0.04, COLOUR.ink, { density: 8 }));
      for (let i = 0; i < 34; i++) {
        const d = onSphere(); if (d[0] * p[0] < -0.1) d[0] *= -1;
        const L = 0.2 + rnd() * 0.16;
        prims.push(thread((u) => add(p, d, u * L), 0.012, COLOUR.main, 0.7));
      }
    }
    return prims;
  }

  /* ---------- the two tools, from their own data ---------- */
  const CAT = { core: COLOUR.blue, computing: COLOUR.aqua, specialization: COLOUR.violet, capstone: COLOUR.red, research: COLOUR.yellow, outside: COLOUR.green };
  const NODE = { w: 0.43, h: 0.1 };
  const courseCode = (id) => id.replace(/([A-Z])$/, (c) => c.toLowerCase());
  function coursePos(data) {
    const mid = (data.columns - 1) / 2;
    return data.nodes.map((n) => [(n.step - mid) * 0.71, -n.y * 1.95, 0.16 * Math.sin(n.step * 1.7 + 0.6) + 0.05 * Math.sin(n.y * 9)]);
  }
  function courses(data) {
    const pos = coursePos(data), prims = [], { w, h } = NODE;
    data.nodes.forEach((n, i) => {
      const c = pos[i], col = CAT[n.cat], per = 2 * (w + h);
      mark(c, 0, courseCode(n.id), n.title, { box: [w / 2, h / 2] });
      prims.push({ w: 0.075, f: () => {
        let d = rnd() * per, x, y; // along the card's outline
        if (d < w) [x, y] = [d - w / 2, h / 2]; else if ((d -= w) < h) [x, y] = [w / 2, d - h / 2];
        else if ((d -= h) < w) [x, y] = [d - w / 2, -h / 2]; else [x, y] = [-w / 2, d - w - h / 2];
        const q = 0.022; // round the corners
        const ix = Math.max(-w / 2 + q, Math.min(w / 2 - q, x)), iy = Math.max(-h / 2 + q, Math.min(h / 2 - q, y));
        const o = [x - ix, y - iy], m = Math.hypot(o[0], o[1]) || 1;
        return [add(c, [ix + o[0] / m * q, iy + o[1] / m * q, (rnd() - 0.5) * 0.03]), [0, 0, 0], col, 0.95];
      } });
    });
    for (const [a, b] of data.edges) {
      const p = add(pos[a], [w / 2, 0, 0]), q = add(pos[b], [-w / 2, 0, 0]), k = (q[0] - p[0]) * 0.5;
      const c1 = add(p, [k, 0, 0]), c2 = add(q, [-k, 0, 0]);
      prims.push(thread((t) => {
        const s = 1 - t, f = [s * s * s, 3 * s * s * t, 3 * s * t * t, t * t * t];
        return [0, 1, 2].map((i) => f[0] * p[i] + f[1] * c1[i] + f[2] * c2[i] + f[3] * q[i]);
      }, 0.055 * len(sub(q, p)), COLOUR.wire, 0.8));
    }
    return prims;
  }
  const radius = (lab) => 0.036 + 0.0135 * Math.sqrt(Math.min(lab, 60));
  function faculty(data) {
    const prims = [], N = data.nodes;
    for (const n of N) mark(n.p, radius(n.lab), n.name, data.clusters[n.c].name, { ring: true });
    for (const n of N) prims.push(sphere(n.p, radius(n.lab), COLOUR[data.clusters[n.c].color], { density: 1.5, size: 1.15 }));
    for (const [a, b] of data.edges) {
      const p = N[a].p, q = N[b].p, lift = 0.25 * len(sub(q, p));
      prims.push(thread((t) => { const m = lerp(p, q, t); return add(m, unit(m), lift * Math.sin(t * Math.PI)); }, 0.014 + 0.03 * len(sub(q, p)), COLOUR.wire, 0.8));
    }
    prims.push({ w: 0.12, f: () => { const n = onSphere(); return [mul(n, 1.08), n, COLOUR.wire, 0.7]; } });
    return prims;
  }
  const clusterPos = (data) => data.clusters.map((_, c) => {
    const m = data.nodes.filter((n) => n.c === c);
    return mul(m.reduce((s, n) => add(s, n.p), [0, 0, 0]), 1 / m.length);
  });

  // A loose cloud the first shape gathers from.
  const dust = () => [{ w: 1, f: () => { const n = onSphere(); return [mul(n, 0.7 + 1.5 * Math.cbrt(rnd())), [0, 0, 0], COLOUR.main, 0.8]; } }];

  const make = { dust, ribose, dna, nucleosome, virus, cell, courses, faculty };
  window.QBAShapes = {
    build(name, n, data) { seed(name.length * 7919 + n); parts = []; const prims = make[name](data); return { ...sample(prims, n), parts }; },
    coursePos, clusterPos, courseCode,
  };
})();
