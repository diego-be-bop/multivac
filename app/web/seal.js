/* Il sigillo: otto nodi intorno a un nucleo, come gli otto tentativi di Gold.
   Il testo della domanda decide quali nodi si fondono; la stessa domanda dà sempre lo stesso sigillo.
   Due rese dello stesso disegno: a punti mentre Gold lavora, pieno quando la risposta c'è. */
"use strict";
(function () {
  function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }

  // "cutie" is only the seed of the logo: app/gold.ico shows the same mark
  function genome(text) {
    const R = seededRandom(hash(text || "cutie")), g = { spoke: [], arc: [], rad: [], node: [] };
    const mirror = R() < 0.8, core = R();                    // quasi sempre simmetrico
    for (let i = 0; i < 8; i++) {
      const j = mirror && i > 4 ? 8 - i : -1;
      if (j >= 0) { g.spoke[i] = g.spoke[j]; g.rad[i] = g.rad[j]; g.node[i] = g.node[j]; continue; }
      g.spoke[i] = R() < 0.56 ? 1 : 0; g.rad[i] = R() < 0.3 ? 0.50 : 0.70; g.node[i] = 0.105 + R() * 0.055;
    }
    for (let i = 0; i < 8; i++) g.arc[i] = mirror && i > 3 ? g.arc[7 - i] : (R() < 0.42 ? 1 : 0);
    if (!g.spoke.some(Boolean)) g.spoke[0] = g.spoke[4] = 1;
    g.core = 0.13 + core * 0.13; g.hole = core > 0.45 ? 0.07 + core * 0.05 : 0;
    return g;
  }
  const mix = (a, b, t) => a + (b - a) * t;
  function blend(a, b, t) {
    const o = { core: mix(a.core, b.core, t), hole: mix(a.hole, b.hole, t) };
    for (const k of ["spoke", "arc", "rad", "node"]) o[k] = a[k].map((v, i) => mix(v, b[k][i], t));
    return o;
  }
  function smin(a, b, k) { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25; }
  function capsule(x, y, ax, ay, bx, by, r) {
    const px = x - ax, py = y - ay, dx = bx - ax, dy = by - ay, h = Math.max(0, Math.min(1, (px * dx + py * dy) / (dx * dx + dy * dy + 1e-9)));
    return Math.hypot(px - dx * h, py - dy * h) - r;
  }
  const DIR = [...Array(8)].map((_, i) => [Math.sin(i * Math.PI / 4), -Math.cos(i * Math.PI / 4)]);
  /** Distanza con segno dal bordo del sigillo; negativa dentro. Coordinate in [-1, 1]. */
  function field(g, x, y) {
    let d = Math.hypot(x, y) - g.core;
    for (let i = 0; i < 8; i++) {
      const ax = DIR[i][0] * g.rad[i], ay = DIR[i][1] * g.rad[i];
      d = smin(d, Math.hypot(x - ax, y - ay) - g.node[i], 0.10);
      if (g.spoke[i] > 0.02) d = smin(d, capsule(x, y, 0, 0, ax, ay, 0.055 * g.spoke[i] - 0.03 * (1 - g.spoke[i])), 0.12);
      const j = (i + 1) % 8;
      if (g.arc[i] > 0.02) d = smin(d, capsule(x, y, ax, ay, DIR[j][0] * g.rad[j], DIR[j][1] * g.rad[j], 0.05 * g.arc[i] - 0.03 * (1 - g.arc[i])), 0.10);
    }
    return g.hole > 0.01 ? Math.max(d, g.hole - Math.hypot(x, y)) : d;
  }

  /** Sigillo pieno. kind: pass = pieno; run = solo contorno; unrun e stopped = contorno tratteggiato; fail = spezzato; text = a righe. */
  function solid(canvas, g, kind, size, dpr) {
    if (!["pass", "run", "fail", "text", "stopped"].includes(kind)) kind = "unrun";   // un esito sconosciuto non sembra mai verificato
    const n = Math.round(size * dpr), c = canvas.getContext("2d"), im = c.createImageData(n, n), px = 2 / n;
    canvas.width = canvas.height = n; canvas.style.width = canvas.style.height = size + "px";
    const line = 1.7 * dpr * px;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      let x = (i + 0.5) * px - 1, y = (j + 0.5) * px - 1;
      if (kind === "fail") { const k = x * 0.5 + y; x += (k > 0.02 ? 0.09 : -0.09); }
      let d = field(g, x, y), a;
      if (kind === "fail") d = Math.max(d, 0.045 - Math.abs(((i + 0.5) * px - 1) * 0.5 + y - 0.02));
      if (kind === "run" || kind === "unrun" || kind === "stopped") a = 0.5 - (Math.abs(d + line * 0.5) - line * 0.5) / px;
      else a = 0.5 - d / px;   // pieno: solo "pass" e il logo
      a = Math.max(0, Math.min(1, a));
      if (kind === "unrun" || kind === "stopped") a *= ((Math.atan2(y, x) * 11 + Math.hypot(x, y) * 9) % 2 + 2) % 2 < 1.15 ? 1 : 0;   // contorno tratteggiato
      if (kind === "text" && d < -line) { const f = (j / dpr) % 4; a *= f < 1.6 ? 1 : 0.10; }
      const t = Math.max(0, Math.min(1, 0.5 - (x * 0.4 + y * 0.8) * 0.6)), o = (j * n + i) * 4;   // luce dall'alto
      im.data[o] = 176 + 70 * t; im.data[o + 1] = 138 + 88 * t; im.data[o + 2] = 86 + 98 * t; im.data[o + 3] = a * 255;
    }
    c.putImageData(im, 0, 0);
  }

  /** Sigillo a punti: 23 × 23 celle con memoria, così ogni punto si accende di scatto e si spegne piano. */
  class Matrix {
    constructor() { this.n = 23; this.v = new Float32Array(this.n * this.n); this.next = 0; this.step = 0; }
    draw(c, g, cx, cy, size, now, phase, p, alpha) {
      const n = this.n, cell = size / n, tick = now > this.next;
      if (tick) { this.next = now + 110; this.step++; }
      for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
        const x = (i - (n - 1) / 2) / (n / 2) * 1.02, y = (j - (n - 1) / 2) / (n / 2) * 1.02, k = j * n + i, d = field(g, x, y);
        if (d > 0.035) { this.v[k] = 0; continue; }
        if (tick) {
          let on = 0; const s = this.step, h = Math.abs(Math.sin(i * 127.1 + j * 311.7 + Math.floor(s / 2) * 74.7) * 43758.5) % 1;
          if (phase === "load") on = (1 - j / n) < p ? 0.55 + 0.45 * (h > 0.6) : 0;              // si riempie dal basso
          else if (phase === "check") on = Math.abs(((i + j) - (s * 2) % (2 * n + 8))) < 2 ? 1 : 0; // una riga di controllo lo attraversa
          else if (phase === "done") on = 1;
          else if (phase === "still") on = (i + j) % 2;
          else { const r = Math.hypot(x, y), a = Math.atan2(y, x); on = (Math.sin(r * 9 - s * 0.55) + Math.sin(a * 4 + s * 0.31) > 1.05 || h > 0.965) ? 1 : 0; }
          this.v[k] = Math.max(on, this.v[k] * 0.74);
        }
        const b = this.v[k], w = cell * (0.30 + 0.30 * b);
        c.fillStyle = b > 0.5 ? "#fff0cf" : "#cda671"; c.globalAlpha = alpha * (0.20 + 0.80 * b);
        c.fillRect(cx + (i - (n - 1) / 2) * cell - w / 2, cy + (j - (n - 1) / 2) * cell - w / 2, w, w);
      }
      c.globalAlpha = 1;
    }
  }
  window.Seal = { genome, blend, field, solid, Matrix, hash };
})();
