"use strict";
/* L'interfaccia di Gold. Parla con il motore in due modi: chiama api.* (app/bridge.py) e riceve
   gli eventi in fromGold(). */
const $ = s => document.querySelector(s), B = document.body;
let api = null;
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const creature = new Creature($("#scene")), over = $("#over"), ctx = over.getContext("2d"), matrix = new Seal.Matrix();
const q = $("#q"), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), ease = t => 1 - Math.pow(1 - t, 4);

/* ---------- composizione: dove sta la creatura in ogni vista ---------- */
const POSES = {
  ask:     () => narrow() ? { x: .25, y: .34, s: .80, rx: .05, ry: -.12, dim: 1, glow: 0 } : { x: .42, y: .02, s: 1.12, rx: .05, ry: -.12, dim: 1, glow: 0 },
  wait:    () => ({ x: 0, y: .10, s: narrow() ? .95 : 1.36, rx: 0, ry: 0, dim: 1, glow: 1 }),
  answer:  () => narrow() ? { x: 1.9, y: .55, s: 1, rx: .1, ry: -.5, dim: .16, glow: 0 } : { x: Math.max(1.02, 2 * (Math.min(innerWidth * .06, 96) + 770 + innerHeight * .35) / innerWidth - 1), y: .10, s: 1.75, rx: .08, ry: -.42, dim: .8, glow: 0 },
  archive: () => ({ x: 1.9, y: .2, s: 1.3, rx: 0, ry: -.7, dim: 0, glow: 0 }),
};
const NARROW = matchMedia("(max-width: 760px), (max-aspect-ratio: 1/1)"), narrow = () => NARROW.matches;
let view = "ask", from = { ...POSES.ask() }, to = { ...from }, t0 = 0, D = 1;
Object.assign(creature.pose, to);

/* ---------- sigillo vivo ---------- */
let markDirty = true, markKind = "pass";   // accanto a una risposta il logo ne porta l'esito
let gA = Seal.genome(""), gB = gA, gT = 1;
const nowGenome = () => gT >= 1 ? gB : Seal.blend(gA, gB, ease(gT));
function setGenome(text) { gA = nowGenome(); gB = Seal.genome(text); gT = still ? 1 : 0; markDirty = true; }

/* ---------- archivio ---------- */
let tree = null, treeAt = 0; const treeCanvas = document.createElement("canvas"); let treeKey = "";
let recent = [];                     // le ultime risposte di questa sessione, anche non salvate
let store = [];                      // le risposte salvate, dalla più recente
let hovered = -1;

function resize() {
  D = Math.min(devicePixelRatio || 1, 1.5); creature.resize(innerWidth, innerHeight, D);
  setBox(null);
  to = { ...POSES[view]() }; from = { ...to }; Object.assign(creature.pose, to); markDirty = true; treeKey = ""; frame(performance.now(), true);
}

/* ---------- strato sopra la creatura ---------- */
function constellation(a) {
  // linee che partono dalla bocca, con quattro dischi: composizione pura, non indicano niente
  const c = creature.ring(0, 0), W = innerWidth, H = innerHeight;
  const rays = [[2.62, .60], [2.90, .86], [3.34, .72], [3.72, .50], [-.72, .8], [.42, .7]];
  ctx.lineWidth = 1;
  rays.forEach(([ang, k], i) => {
    const r0 = Math.hypot(creature.ring(ang, 1.3)[0] - c[0], creature.ring(ang, 1.3)[1] - c[1]), L = Math.hypot(W, H), x = Math.cos(ang), y = Math.sin(ang);
    const g = ctx.createLinearGradient(c[0] + x * r0, c[1] + y * r0, c[0] + x * L, c[1] + y * L);
    g.addColorStop(0, "rgba(205,166,113,0)"); g.addColorStop(.18, `rgba(205,166,113,${.26 * a})`); g.addColorStop(.7, "rgba(205,166,113,0)");
    ctx.strokeStyle = g; ctx.beginPath(); ctx.moveTo(c[0] + x * r0, c[1] + y * r0); ctx.lineTo(c[0] + x * L, c[1] + y * L); ctx.stroke();
    if (i >= 4) return;
    const d = L * k * .52, px = c[0] + x * d, py = c[1] + y * d, r = [7, 3.5, 5, 2.5][i], s = ctx.createRadialGradient(px - r * .4, py - r * .5, 0, px, py, r);
    s.addColorStop(0, "#fff1d2"); s.addColorStop(1, "#b8915a"); ctx.globalAlpha = a; ctx.fillStyle = s; ctx.beginPath(); ctx.arc(px, py, r, 0, 7); ctx.fill(); ctx.globalAlpha = 1;
  });
}
function dial(a, sec, marks) {
  // il tempo gira intorno alla bocca: 180 tacche, una al secondo; ogni tentativo lascia il suo segno
  const top = dialTop(), P = (i, k) => creature.ring(top + i / 180 * 2 * Math.PI, k);
  for (let i = 0; i < 180; i++) {
    const on = i <= sec, big = i % 30 === 0, p = P(i, 1.24), q = P(i, big ? 1.35 : 1.285);
    ctx.globalAlpha = a * (on ? 1 : .30); ctx.strokeStyle = on ? "#ffe9bf" : "#cda671"; ctx.lineWidth = big ? 1.4 : 1;
    ctx.beginPath(); ctx.moveTo(...p); ctx.lineTo(...q); ctx.stroke();
    if (big) { const t = P(i, 1.45); ctx.fillStyle = "#cda671"; ctx.globalAlpha = a * .85; ctx.font = '15px "Goudy", serif'; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(i || 180, ...t); }
  }
  for (const m of marks) {
    const p = P(m.at, 1.33); ctx.globalAlpha = a; ctx.lineWidth = 1.5; ctx.strokeStyle = ctx.fillStyle = m.ok ? "#ffe9bf" : "#e58a63";
    ctx.beginPath();
    if (m.ok) { ctx.arc(...p, 6, 0, 7); if (!m.full) ctx.fillStyle = "#070606"; ctx.fill(); ctx.stroke(); }   // disco pieno solo se passa gli esempi
    else { ctx.save(); ctx.translate(...p); ctx.rotate(Math.PI / 4); ctx.fillStyle = "#070606"; ctx.rect(-5, -5, 10, 10); ctx.fill(); ctx.stroke(); ctx.restore(); }
  }
  ctx.globalAlpha = 1;
}
// l'angolo dell'anello che sullo schermo sta in alto, così lo zero è sempre a mezzogiorno
function dialTop() {
  let best = 0, y = 1e9; for (let i = 0; i < 72; i++) { const a = i / 72 * 2 * Math.PI, p = creature.ring(a, 1.3); if (p[1] < y) { y = p[1]; best = a; } }
  return best;
}

/** Ogni risposta salvata occupa la punta di un ramo; due risposte non si sovrappongono. */
function plant() {
  const taken = new Set(), n = tree.tips.length;
  for (const d of [...store].reverse()) { let k = (Seal.hash(d.q) >>> 3) % n, step = 0; while (taken.has(k) && step++ < n) k = (k + 1) % n; taken.add(k); d.tip = tree.tips[k]; }
}
function drawTree(now) {
  const size = narrow() ? Math.min(innerWidth * 1.05, innerHeight * .5) : Math.min(innerHeight * 1.02, innerWidth * .62), k = `${size}|${D}`;
  if (!tree) tree = Growth.grow(11, .028);
  if (store.length && store[0].tip === undefined) plant();
  const reach = still ? 1.1 : clamp((now - treeAt) / 2200, 0, 1) ** .8 * 1.1;
  if (treeKey !== k || reach < 1.1 || !treeCanvas.done) {
    treeCanvas.width = treeCanvas.height = Math.round(size * D); const c = treeCanvas.getContext("2d"); c.scale(D, D); Growth.draw(c, tree, size, reach);
    treeKey = k; treeCanvas.done = reach >= 1.1;
  }
  const x = narrow() ? innerWidth / 2 - size / 2 : innerWidth * .67 - size / 2, y = narrow() ? 64 : innerHeight / 2 - size / 2;
  ctx.drawImage(treeCanvas, x, y, size, size);
  const R = clamp((reach - .9) / .2, 0, 1);
  store.forEach((d, i) => {
    const tip = d.tip, on = hovered === i; let n = tip;
    if (on) { ctx.strokeStyle = "#fff0cf"; ctx.lineWidth = 2.2; ctx.beginPath(); ctx.moveTo(x + (tree.P[n][0] + 1) * size / 2, y + (tree.P[n][1] + 1) * size / 2); while (tree.parent[n] > 0) { n = tree.parent[n]; ctx.lineTo(x + (tree.P[n][0] + 1) * size / 2, y + (tree.P[n][1] + 1) * size / 2); } ctx.stroke(); }
    ctx.globalAlpha = R; ctx.fillStyle = on ? "#fff0cf" : "#e4c58d"; ctx.beginPath(); ctx.arc(x + (tree.P[tip][0] + 1) * size / 2, y + (tree.P[tip][1] + 1) * size / 2, on ? 9 : 6, 0, 7); ctx.fill(); ctx.globalAlpha = 1;
  });
}

/* Lo strato sopra copre tutta la finestra; mentre il modello genera si riduce a un riquadro intorno
   alla bocca, perché ridisegnare superfici grandi toglie memoria e banda al modello. */
let box = null;
function setBox(b) {
  box = b; const [x, y, w, h] = b || [0, 0, innerWidth, innerHeight];
  over.width = Math.round(w * D); over.height = Math.round(h * D); over.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${h}px;right:auto;bottom:auto`;
}
function mouthBox() {
  const c = creature.ring(0, 0), r = Math.hypot(creature.ring(0, 1.62)[0] - c[0], creature.ring(0, 1.62)[1] - c[1]);
  return [Math.floor(c[0] - r), Math.floor(c[1] - r), Math.ceil(r * 2), Math.ceil(r * 2)];
}
/* ---------- ciclo di disegno: 30 fotogrammi a riposo; mentre il modello genera la creatura è ferma ---------- */
let arrived = false, last = 0, lastInput = 0, run = null, alphaDial = 0, alphaStars = 1;
function frame(now, force) {
  const settling = now - t0 < 1900 || (run && now < run.pulse), moving = settling || gT < 1 || (view === "archive" && !treeCanvas.done);
  const idle = now - lastInput > 45000, gap = moving ? 0 : view === "wait" ? (run && run.phase === "load" ? 40 : 125) : view === "ask" && !idle ? 31 : Infinity;
  if (!force && (now - last < gap || (still && !moving && !markDirty && view !== "wait"))) return;
  const dt = Math.min(.1, (now - last) / 1000); last = now;
  const k = still ? 1 : ease(clamp((now - t0) / 1900, 0, 1)); for (const f in to) creature.pose[f] = from[f] + (to[f] - from[f]) * k;
  if (!still && (view !== "wait" || moving || (run && run.phase === "load"))) { creature.time += dt * (view === "wait" ? 1.6 : .8); creature.flow += dt * (view === "wait" ? .012 : .0016); }
  const busy = arrived && view === "wait" && !moving && !force && run && run.phase !== "load";
  if (busy !== !!box) setBox(busy ? mouthBox() : null);
  if (!busy) { creature.draw(); arrived = k >= 1; }   // si ferma solo dopo aver disegnato la posa finale
  ctx.setTransform(D, 0, 0, D, box ? -box[0] * D : 0, box ? -box[1] * D : 0); ctx.clearRect(0, 0, innerWidth, innerHeight);
  alphaStars = still ? +(view === "ask" && !q.value) : clamp(alphaStars + (view === "ask" && !q.value ? dt : -dt * 2.5), 0, 1); alphaDial = still ? +(view === "wait") : clamp(alphaDial + (view === "wait" && k > .5 ? dt * 1.6 : -dt * 4), 0, 1);
  if (alphaStars > .01) constellation(alphaStars);
  if (gT < 1) { gT = Math.min(1, gT + dt * 2.6); markDirty = true; }
  if (markDirty) { Seal.solid($("#mark"), nowGenome(), markKind, 34, 2); markDirty = false; }
  if (run) tick(now);
  if (alphaDial > .01 && run) {
    dial(alphaDial, run.sec, run.marks);
    const c = creature.ring(0, 0), r = Math.hypot(creature.ring(0, 1)[0] - c[0], creature.ring(0, 1)[1] - c[1]);
    matrix.draw(ctx, nowGenome(), c[0], c[1], r * 1.02, now, still ? "still" : run.phase, run.p, alphaDial);
  }
  if (view === "archive") drawTree(now);
}
function loop(now) { if (!document.hidden) frame(now); requestAnimationFrame(loop); }

function show(v) {
  if (v !== "answer" && markKind !== "pass") { markKind = "pass"; markDirty = true; }
  view = v; arrived = false; B.dataset.view = v; from = { ...creature.pose }; to = { ...POSES[v]() }; t0 = performance.now(); lastInput = t0;
  if (still) Object.assign(creature.pose, to);
  if (v === "archive") { treeAt = t0 + 250; treeCanvas.done = false; }
  $("#toArchive").textContent = v === "archive" ? "Close" : "Archive"; $("#toArchive").hidden = v === "wait";
  for (const s of document.querySelectorAll(".view")) s.inert = s.id !== v;
}

/* ---------- attesa: i passi arrivano dal motore ---------- */
let rid = 0;
function ask(question) {
  setGenome(question);
  run = { id: ++rid, q: question, t0: 0, sec: 0, marks: [], phase: "load", p: 0, pulse: 0, i: 0, since: performance.now() };
  $("#phase").textContent = ""; show("wait"); $("#stop").disabled = false; $("#stop").focus({ preventScroll: true });
  api.ask(run.id, question);
}
/** Il testo cambia ogni secondo; il lettore di schermo sente solo i cambi di fase. */
function say(t, spoken = t) { if ($("#phase").textContent !== t) $("#phase").textContent = t; if ($("#spoken").textContent !== spoken) $("#spoken").textContent = spoken; }
function tick(now) {
  const r = run; if (r.done) return;
  if (r.stopping) return say("Stopping");
  if (!r.t0) { r.p = 1 - Math.exp(-(now - r.since) / 2500); if (waking) say("Gold is waking up"); else if (now - r.since > 1500) say("Wrapping up the previous question"); return; }
  r.sec = Math.min(180, (now - r.t0) / 1000); const s = Math.floor((now - r.t0) / 1000);
  if (r.branch === "text") say(`Gold is answering, ${s} s`, "Gold is answering");
  else if (r.phase === "check") say(`Testing the code, attempt ${r.i} of 8`);
  else say(`Attempt ${r.i || 1} of 8, ${s} s`, `Attempt ${r.i || 1} of 8`);
}
let waking = false;
window.fromGold = e => {
  if (e.kind === "loading") waking = true; else if (e.kind === "ready" || e.kind === "error") waking = false;
  if (e.kind === "error" && e.id === null) return trouble(e.message);
  const r = run; if (!r || e.id !== r.id) return;
  if (e.kind === "start") { r.t0 = performance.now(); r.phase = "think"; r.branch = e.branch; }
  else if (e.kind === "attempt") { r.i = e.i; r.phase = "think"; if (e.i > 1 && !still) r.pulse = performance.now() + 1100; }   // a ogni nuovo tentativo il corpo avanza
  else if (e.kind === "check") r.phase = "check";
  else if (e.kind === "failed") r.marks.push({ at: Math.min(180, e.elapsed), ok: false });
  else if (e.kind === "error") { const v = r.q; run = null; back(v); trouble(e.message); }
  else if (e.kind === "answer") {
    const a = e.answer; if (a.interrupted && !a.n) { run = null; return back(a.q); }
    if (a.kind !== "fail" && a.kind !== "stopped") r.marks.push({ at: Math.min(180, a.s), ok: true, full: a.kind === "pass" });
    if (a.kind === "pass") r.phase = "done";
    r.done = true; say(""); recent = [a, ...recent].slice(0, 10);
    // un timer, non il disegno: la risposta arriva anche a finestra ridotta a icona
    setTimeout(() => { if (run === r) { run = null; reply(a); } }, still || document.hidden ? 0 : 900);
  }
};
function trouble(message) {   // resta finché la domanda non cambia
  clearTimeout(probing); probing = 0; foreseen++; q.setAttribute("aria-invalid", "true"); $("#hint").textContent = "Gold is not responding. " + message; }
function stop() {
  if (!run || run.done || run.stopping) return;
  api.stop(run.id);
  if (run.marks.length || run.phase === "check") { run.stopping = true; $("#stop").disabled = true; }   // c'è già un tentativo da mostrare
  else { const v = run.q; run = null; back(v); }
}
/** Torna alla domanda, con il testo ancora lì da modificare. */
function back(text) { q.value = text; closePair(); show("ask"); fit(); q.focus({ preventScroll: true }); }

/* ---------- risposta ---------- */
const NOTE = {
  pass: () => "Verified on these cases only.",
  run: () => "The function itself was never called.",
  fail: d => `${d.n < 8 && d.s > 60 ? "Another attempt would have gone past 3 minutes. " : ""}${d.n === 1 ? "One attempt" : d.n + " attempts"} in ${Math.round(d.s)} seconds. Below is the first one: a starting point, not a solution.`,
  text: () => "Neither the explanation nor any code in it has been checked.",
  unrun: () => "This code was never tested: read it before you use it.",
  stopped: () => "You stopped Gold. Below is the first attempt, which had not passed verification.",
};
const esc = s => s.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
function paint(src) {
  return src.replace(/("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|(#.*)|\b(def|return|if|elif|else|for|while|in|import|from|as|class|not|and|or|is|None|True|False|with|try|except|raise|lambda|yield|break|continue|pass)\b|\b(\d+(?:\.\d+)?)\b|([&<>])|((?<=def )\w+)/g,
    (m, s, c, k, n, e, f) => s ? `<span class="s">${esc(s)}</span>` : c ? `<span class="c">${esc(c)}</span>` : k ? `<span class="k">${k}</span>` : n ? `<span class="n">${n}</span>` : e ? esc(e) : `<span class="f">${f}</span>`);
}
// il codice in linea si mette da parte prima: *args e **kwargs non sono corsivo
const inline = s => s.split(/(`[^`]+`)/).map(p => /^`[^`]+`$/.test(p) ? `<code>${esc(p.slice(1, -1))}</code>`
  : esc(p).replace(/(^|[\s(])\*\*(?=\S)([^*\n]*[^\s*])\*\*(?!\w)/g, "$1<b>$2</b>").replace(/(^|[\s(])\*(?=\S)([^*\n]*[^\s*])\*(?![\w*])/g, "$1<em>$2</em>")).join("");
function prose(t) {
  let out = "", list = false;
  for (const l of t.trim().split(/\n+/).filter(l => l.trim())) {
    const item = l.match(/^\s*[-*•]\s+(.*)/), head = l.match(/^#{1,6}\s+(.*)/);
    if (!!item !== list) { out += item ? "<ul>" : "</ul>"; list = !!item; }
    out += item ? `<li>${inline(item[1])}</li>` : head ? `<h2>${inline(head[1])}</h2>` : `<p>${inline(l.trim())}</p>`;
  }
  return out + (list ? "</ul>" : "");
}
function render(a) {   // un blocco lasciato aperto (risposta troncata) resta comunque codice
  return a.split(/(```[\s\S]*?(?:```|$))/).map(p => {
    const m = p.match(/^```[ \t]*([\w+-]*)[^\n]*\n([\s\S]*?)\s*(?:```|$)$/); if (!m) return prose(p);
    const py = !m[1] || /^py/i.test(m[1]);
    return `<div class="codehead"><button class="act copy">Copy code</button></div><pre tabindex="0" aria-label="Code"><code>${py ? paint(m[2]) : esc(m[2])}</code></pre>`;
  }).join("");
}
let current = null;
function reply(d) {
  current = d; const a = $("#answer"); a.dataset.kind = d.kind; setGenome(d.q); gT = 1; markKind = d.kind; markDirty = true;
  $("#label").textContent = d.label.replace(/^[✓✗·]\s*/, "").replace(/^./, c => c.toUpperCase());
  $("#note").textContent = (NOTE[d.kind] || NOTE.unrun)(d) + (d.cut ? " The answer was too long and got cut off." : "");
  Seal.solid($("#seal"), Seal.genome(d.q), d.kind, 108, Math.max(1.5, D)); $("#seal").style.cssText = "";
  const asked = $("#asked"); asked.textContent = d.q; asked.classList.remove("open");
  $("#why").hidden = !d.detail; $("#why pre").textContent = d.detail || ""; $("#why").open = d.kind === "fail" || d.kind === "stopped";
  $("#body").innerHTML = render(d.a); $("#more").hidden = d.kind !== "run"; $("#moreIn").value = $("#moreOut").value = $("#moreHint").textContent = "";
  keepLabel(); a.scrollTop = 0; show("answer"); a.focus({ preventScroll: true });
  $("#whole").hidden = asked.scrollHeight <= asked.clientHeight + 2; $("#whole").textContent = "Show full question";
}
const keepLabel = () => $("#keep").textContent = current.saved ? "Remove from archive" : "Save to archive";
$("#whole").onclick = e => { const open = $("#asked").classList.toggle("open"); e.target.textContent = open ? "Show less" : "Show full question"; };

// un esempio aggiunto dopo la risposta: si rifà subito la domanda, questa volta con un controllo
const UNREADABLE = "I can't read that example. Use Python values, such as [3, 1] or \"ciao\".";
$("#more").addEventListener("submit", async e => {
  e.preventDefault(); const empty = [$("#moreIn"), $("#moreOut")].find(i => !i.value.trim()); if (empty) return empty.focus();
  const text = current.q + withExample($("#moreIn").value, $("#moreOut").value);
  if (!(await api.probe(text)).examples) { $("#moreHint").textContent = UNREADABLE; return $("#moreIn").focus(); }
  ask(text);
});

/* ---------- archivio ---------- */
const STATE = { pass: "passes the examples", run: "not tested", fail: "failed", text: "text, not verified", unrun: "not run", stopped: "stopped" };
const day = iso => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: new Date(iso).getFullYear() === new Date().getFullYear() ? undefined : "numeric" });
let cameFrom = null;
function leaveArchive() { cameFrom ? reply(cameFrom) : view === "archive" && back(q.value); }
async function openArchive() { cameFrom = view === "answer" ? current : null; store = await api.archive_list(); hovered = -1; $("#find").value = ""; listSaved(); show("archive"); }
function listSaved() {
  const want = $("#find").value.trim().toLowerCase(), ul = $("#saved"); ul.innerHTML = "";
  $("#find").hidden = store.length < 6;
  const loose = recent.filter(a => !a.saved && !store.some(d => d.saved === a.saved));
  [...loose, ...store].forEach(d => {
    const i = store.indexOf(d);
    if (want && !(d.q + d.a).toLowerCase().includes(want)) return;
    const li = document.createElement("li"), b = document.createElement("button"), c = document.createElement("canvas"), t = document.createElement("div");
    Seal.solid(c, Seal.genome(d.q), d.kind, 54, 2); c.setAttribute("aria-hidden", "true"); const text = d.q.replace(/\s+/g, " ").replace(/`/g, "");
    t.innerHTML = `<b></b><span></span>`; t.firstChild.textContent = text.length > 62 ? text.slice(0, 60).trimEnd() + "…" : text; t.lastChild.textContent = `${STATE[d.kind] || STATE.unrun}, ${d.saved ? day(d.date) : "not saved"}`;
    b.append(c, t); b.onclick = () => reply(d); const h = v => () => { hovered = v; if (view === "archive") frame(performance.now(), true); };
    b.onmouseenter = b.onfocus = h(i); b.onmouseleave = b.onblur = h(-1); li.append(b); ul.append(li);
  });
  $("#none").textContent = !store.length && !loose.length ? "Nothing here yet. Answers you save grow here, each on its own branch." : ul.children.length ? "" : "No answer contains these words.";
}
$("#find").oninput = listSaved;

/* ---------- comandi ---------- */
const withExample = (i, o) => `\nInput: ${i.trim()}\nOutput: ${o.trim()}`;
const pairOpen = () => $("#pair").classList.contains("on");
function closePair() { $("#pair").classList.remove("on"); $("#exIn").value = $("#exOut").value = ""; }
// senza input il motore proverebbe una chiamata senza argomenti e boccerebbe codice giusto
const pairDone = () => pairOpen() && $("#exIn").value.trim() && $("#exOut").value.trim();
const fullText = () => q.value.trim() + (pairDone() ? withExample($("#exIn").value, $("#exOut").value) : "");
/* Il motore dice in anticipo quanto potrà controllare questa domanda. */
let probing, foreseen = 0;
function foresee() {
  clearTimeout(probing); const mine = ++foreseen, text = fullText();
  if (!q.value.trim()) { $("#hint").textContent = ""; $("#addEx").hidden = true; closePair(); return; }
  probing = setTimeout(async () => {
    const p = await api.probe(text); if (mine !== foreseen) return;
    const bare = p.branch === "code" && !p.examples; $("#addEx").hidden = !bare || pairOpen();
    $("#hint").textContent = p.examples ? `Will be checked on ${p.examples === 1 ? "one example" : p.examples + " examples"}.${p.skipped ? " I can't read the others." : ""}` : bare ? (p.skipped || pairDone() ? UNREADABLE : pairOpen() ? "Enter the input and the expected output." : "Without an example the function won't be tested.") : "Answered in words, not verified.";
  }, 220);
}
function fit() {
  const v = q.value; q.classList.toggle("long", v.length > 110); q.classList.toggle("code", /```|\n\s{2,}|^def /m.test(v)); q.style.height = "auto"; q.style.height = q.scrollHeight + 1 + "px"; q.style.overflowY = q.scrollHeight > q.clientHeight + 2 ? "auto" : "hidden";
  q.removeAttribute("aria-invalid"); lastInput = performance.now(); setGenome(v.trim()); foresee();
}
q.addEventListener("input", () => { fit(); if (q.value.length === 1) api.wake(); });
$("#pair").addEventListener("input", foresee);
q.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); } });
$("#pair").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); submit(); } });
$("#addEx").onclick = () => { $("#pair").classList.add("on"); $("#addEx").hidden = true; foresee(); $("#exIn").focus(); };
function submit() { if (!q.value.trim()) return q.focus();
  if (pairOpen() && !pairDone() && ($("#exIn").value + $("#exOut").value).trim()) return ($("#exIn").value.trim() ? $("#exOut") : $("#exIn")).focus();
  ask(fullText()); }
$("#form").onsubmit = e => { e.preventDefault(); submit(); };
const fresh = () => back("");
$("#home").onclick = () => { if (run) stop(); else if (view !== "ask") fresh(); };
$("#again").onclick = fresh;
$("#edit").onclick = () => back(current.q);
$("#stop").onclick = stop;
$("#toArchive").onclick = () => view === "archive" ? leaveArchive() : openArchive();
$("#keep").onclick = async () => {
  $("#keep").disabled = true;
  try {
  if (current.saved) { await api.archive_remove(current.saved); current.saved = 0; }
  else { const { tip, ...plain } = current; current.saved = await api.archive_save(plain); }
  keepLabel();
  } catch { $("#keep").textContent = "Archive not available"; }
  $("#keep").disabled = false;
};
$("#body").addEventListener("click", async e => { if (!e.target.matches(".copy")) return; try { await navigator.clipboard.writeText(e.target.parentNode.nextElementSibling.textContent); e.target.textContent = "Copied"; $("#spoken").textContent = "Code copied"; } catch { e.target.textContent = "Select and copy by hand"; } setTimeout(() => e.target.textContent = "Copy code", 1800); });
addEventListener("keydown", e => { if (e.key === "Escape") { if (view === "wait") stop(); else if (view === "archive") leaveArchive(); else if (view !== "ask") fresh(); } });
addEventListener("pointermove", () => { lastInput = performance.now(); }, { passive: true });
let rs; addEventListener("resize", () => { clearTimeout(rs); rs = setTimeout(resize, 80); });

/* ---------- avvio ---------- */
const bridge = new Promise(ok => { if (window.pywebview && window.pywebview.api && window.pywebview.api.ask) ok(); else addEventListener("pywebviewready", ok); });
Promise.all([document.fonts.ready, bridge]).then(() => { api = window.pywebview.api; resize(); show("ask"); fit(); q.focus({ preventScroll: true }); api.wake(); requestAnimationFrame(loop); });
