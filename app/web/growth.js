/* Archivio: una crescita ramificata. Ogni punto si lega al vicino più interno che devia meno;
   lo spessore di un ramo dipende da quanti altri rami porta, come nei fiumi e nelle nervature. */
"use strict";
(function () {
  function grow(seed, gap) {
    const R = seededRandom(seed), P = [[0, 0]];
    for (let j = -1; j <= 1; j += gap * 0.87) for (let i = -1 + (Math.round(j / gap) % 2 ? gap / 2 : 0); i <= 1; i += gap) {
      const x = i + (R() - 0.5) * gap * 0.75, y = j + (R() - 0.5) * gap * 0.75, r = Math.hypot(x, y), a = Math.atan2(y, x);
      if (r < 0.97 * (0.93 + 0.07 * Math.cos(a * 8)) - R() * 0.05 && r > 0.10) P.push([x, y]);
    }
    P.sort((a, b) => Math.hypot(...a) - Math.hypot(...b));
    const cell = gap * 2.4, grid = new Map(), key = (x, y) => Math.floor(x / cell) + "," + Math.floor(y / cell);
    const parent = [-1], load = new Float32Array(P.length).fill(1), kids = new Uint8Array(P.length);
    const put = i => { const k = key(...P[i]); grid.has(k) ? grid.get(k).push(i) : grid.set(k, [i]); }; put(0);
    for (let i = 1; i < P.length; i++) {
      const [x, y] = P[i]; let best = 0, score = 1e9;
      if (Math.hypot(x, y) > 0.10 + gap) for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const j of grid.get(key(x + a * cell, y + b * cell)) || []) {
        const dx = x - P[j][0], dy = y - P[j][1], l = Math.hypot(dx, dy) || 1, q = parent[j] < 0 ? [0, 0] : P[parent[j]];
        const ox = P[j][0] - q[0], oy = P[j][1] - q[1], ol = Math.hypot(ox, oy) || 1;
        const turn = 1 - (dx * ox + dy * oy) / (l * ol), out = 1 - (dx * x + dy * y) / (l * (Math.hypot(x, y) || 1));
        const s = l / gap + turn * 1.1 + out * 1.5 + kids[j] * 0.45; if (s < score) { score = s; best = j; }
      }
      parent[i] = best; if (best) kids[best]++; put(i);
    }
    for (let i = P.length - 1; i > 0; i--) load[parent[i]] += load[i];
    const tips = []; for (let i = 1; i < P.length; i++) if (!kids[i] && Math.hypot(...P[i]) > 0.62) tips.push(i);
    return { P, parent, load, tips };
  }
  /** Disegna l'albero in rilievo; reach da 0 a 1 lo fa crescere dal centro. */
  function draw(c, t, size, reach) {
    const s = size / 2, L = [[1.6, "rgba(0,0,0,.75)", 1.5], [0, "#8d6d40", 1], [-0.45, "#e4c58d", 0.42]];
    c.lineCap = "round"; c.lineJoin = "round";
    for (const [off, col, k] of L) {
      c.strokeStyle = col;
      for (let i = 1; i < t.P.length; i++) {
        const [x, y] = t.P[i], r = Math.hypot(x, y); if (r > reach) break;
        if (!t.parent[i]) continue;
        const [px, py] = t.P[t.parent[i]]; c.globalAlpha = Math.min(1, (reach - r) * 8) * (1 - 0.72 * Math.pow(r, 5));
        c.lineWidth = Math.max(0.35, Math.min(size / 170, 0.62 * Math.pow(t.load[i], 0.36)) * size / 620 * k);
        c.beginPath(); c.moveTo(s + px * s + off, s + py * s + off); c.lineTo(s + x * s + off, s + y * s + off); c.stroke();
      }
    }
    c.globalAlpha = 1;
  }
  window.Growth = { grow, draw };
})();
