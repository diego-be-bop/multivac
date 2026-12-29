/* La creatura: un corpo tubolare disegnato a tratti, come un'incisione.
   Nessuna libreria e nessuna immagine: la geometria nasce qui, in WebGL2.
   1. una superficie scura scrive la profondità, così i tratti dietro restano nascosti;
   2. decine di migliaia di tratti corti seguono il corpo; la luce decide quali si vedono. */
"use strict";
(function () {
  const SAMPLES = 256, THROAT = 0.11;
  const FOV = 34 * Math.PI / 180, DIST = 9;

  // x, y, z, raggio. Il primo punto è la bocca; il corpo si avvolge dietro e svanisce.
  const SPINE = [
    [0, 0, 0, 1.0], [0.10, 0.10, -1.2, 1.02], [0.75, 0.65, -2.5, 1.0], [2.2, 1.0, -3.3, 0.98],
    [3.7, 0.0, -3.4, 0.95], [3.7, -2.0, -3.0, 0.92], [1.9, -3.2, -2.7, 0.88], [-0.7, -3.0, -3.1, 0.82],
    [-2.6, -1.5, -4.0, 0.74], [-2.9, 0.9, -5.0, 0.65], [-1.3, 2.9, -6.0, 0.56], [1.6, 3.7, -7.0, 0.47],
    [4.8, 3.2, -8.2, 0.38], [7.5, 1.6, -9.5, 0.26], [10, 1.5, -11, 0.12]];

  const COMMON = `#version 300 es
  precision highp float; precision highp sampler2D;
  uniform sampler2D uSpine; uniform mat4 uView, uProj; uniform float uTime;
  const float TH = ${THROAT.toFixed(3)};
  vec4 row(float u, int r){ float x = clamp(u,0.,1.)*${(SAMPLES - 1).toFixed(1)}; int i = int(x);
    return mix(texelFetch(uSpine, ivec2(i,r),0), texelFetch(uSpine, ivec2(min(i+1,${SAMPLES - 1}),r),0), fract(x)); }
  // u < 0 è la gola: la superficie si ripiega dentro il corpo
  void surf(float u, float phi, out vec3 p, out vec3 n){
    float v = abs(u); vec4 c = row(v,0); vec3 N = row(v,1).xyz, B = row(v,2).xyz;
    vec3 T = normalize(cross(N,B)), d = cos(phi)*N + sin(phi)*B;
    float r = c.w;
    if(u < 0.){ float k = clamp(v/TH,0.,1.); r *= mix(.90,.16,pow(k,.62)); n = normalize(-d*.8 - T*.45); }
    else { float lip = exp(-u*70.); r *= 1. - .10*lip + .012*sin(u*620.); n = normalize(d - T*lip*1.1); }
    p = c.xyz + d*r;
  }`;

  const BODY_VS = COMMON + `
  layout(location=0) in vec2 a; out vec3 vN; out vec3 vP;
  void main(){ vec3 p,n; surf(a.x,a.y,p,n); vec4 q = uView*vec4(p,1.); vP=q.xyz; vN=mat3(uView)*n; gl_Position=uProj*q; }`;
  const BODY_FS = `#version 300 es
  precision highp float; in vec3 vN; in vec3 vP; uniform float uDim; out vec4 o;
  void main(){ vec3 n=normalize(vN); float l=max(dot(n,normalize(vec3(-.55,.75,.45))),0.);
    float fog=smoothstep(-17.,-8.,vP.z); vec3 bg=vec3(.027,.025,.024);
    o=vec4(bg+vec3(.060,.046,.030)*l*l*fog*uDim,1.); }`;

  // Ogni tratto è una striscia di 4 segmenti con spessore in pixel.
  const LINE_VS = COMMON + `
  layout(location=0) in vec2 a;              // s lungo il tratto, lato
  layout(location=1) in vec4 i0;             // w, phi, du, dphi
  layout(location=2) in vec2 i1;             // seme, spessore
  uniform vec2 uRes; uniform float uFlow, uDim, uPx, uGlow; out vec4 vC; out float vSide;
  float warp(float w){ return -TH + (1.+TH)*pow(w,1.9); }
  void main(){
    float w = fract(i0.x - uFlow), u = warp(w);
    float s = a.x, e = .04;
    float du = i0.z*(.35+w), dp = i0.w;
    vec3 p,n,p2,n2; surf(u+du*s, i0.y+dp*s, p, n); surf(u+du*(s+e), i0.y+dp*(s+e), p2, n2);
    vec4 q=uView*vec4(p+n*.012,1.), q2=uView*vec4(p2+n2*.012,1.);
    vec4 c=uProj*q, c2=uProj*q2;
    vec2 dir=normalize((c2.xy/c2.w-c.xy/c.w)*uRes+1e-5), nn=vec2(-dir.y,dir.x);
    vec3 N=normalize(mat3(uView)*n), V=normalize(-q.xyz);
    float lam=max(dot(N,normalize(vec3(-.55,.75,.45))),0.);
    float back=max(dot(N,normalize(vec3(.8,-.35,.1))),0.);
    float facing=max(dot(N,V),0.), rim=pow(1.-facing,3.)*step(.001,dot(N,V));
    float lip=exp(-abs(u)*42.);
    float inner=u<0.?mix(.95,.02,smoothstep(.0,TH*.85,-u)):1.;
    float tone=(pow(lam,1.5)*1.05+rim*.55+pow(back,3.)*.30+lip*.75+.05+uGlow*lip*.35)*inner;
    float show=smoothstep(i1.x*.95-.10,i1.x*.95+.14,tone);
    float fog=smoothstep(-19.,-8.5,q.z);
    float taper=smoothstep(0.,.18,s)*smoothstep(1.,.72,s);
    float ends=smoothstep(0.,.02,w)*smoothstep(1.,.93,w);
    vec3 col=mix(vec3(.36,.25,.15),vec3(.80,.62,.37),smoothstep(.05,.55,tone));
    col=mix(col,vec3(1.,.93,.76),smoothstep(.62,1.35,tone));
    vC=vec4(col,show*taper*ends*fog*uDim*(.30+.70*min(tone,1.)));
    float px=i1.y*uPx*mix(.65,1.25,min(tone,1.))*clamp(9./-q.z,.5,1.5);
    vSide=a.y; c.xy+=nn*a.y*(px+uPx*.6)/uRes*c.w; gl_Position=c;
  }`;
  const LINE_FS = `#version 300 es
  precision highp float; in vec4 vC; in float vSide; out vec4 o;
  void main(){ float a=vC.a*smoothstep(1.,.35,abs(vSide)); if(a<.004) discard; o=vec4(vC.rgb*a,a); }`;

  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = a => { const l = Math.hypot(...a) || 1; return a.map(x => x / l); };
  function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

  function spineAt(u, time) {
    const x = Math.min(u, 0.99999) * (SPINE.length - 1), i = Math.floor(x), f = x - i;
    const g = k => SPINE[Math.max(0, Math.min(SPINE.length - 1, k))];
    const a = i ? g(i - 1) : SPINE[1].map((v, k) => k < 3 ? 2 * SPINE[0][k] - v : v), b = g(i), c = g(i + 1), d = g(i + 2);
    const o = [0, 1, 2, 3].map(k => 0.5 * (2 * b[k] + (c[k] - a[k]) * f + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * f * f + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * f * f * f));
    const m = Math.min(1, u * 5);                       // la bocca resta ferma, il corpo respira
    o[0] += Math.sin(time * 0.21 + u * 9) * 0.16 * m; o[1] += Math.cos(time * 0.17 + u * 11) * 0.16 * m;
    o[3] *= 1 + 0.018 * Math.sin(time * 0.6 - u * 26);
    return o;
  }

  class Creature {
    constructor(canvas, strokes = 42000) {
      this.canvas = canvas; this.n = strokes; this.time = 40; this.flow = 0;
      this.pose = { x: 0.42, y: 0, s: 1, rx: 0, ry: 0, dim: 1, glow: 0 }; this.ok = false; this.data = new Float32Array(SAMPLES * 3 * 4);
      const gl = this.gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "low-power" });
      if (!gl) return;
      try { this.setup(); this.ok = true; } catch (e) { console.warn("Creature not drawn:", e); return; }   // l'app funziona anche senza
      canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); this.ok = false; });
      canvas.addEventListener("webglcontextrestored", () => { this.setup(); this.ok = true; });
    }
    program(vs, fs) {
      const gl = this.gl, p = gl.createProgram();
      for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
        const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh);
        if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
        gl.attachShader(p, sh);
      }
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
      const loc = {}; for (const u of ["uSpine", "uView", "uProj", "uTime", "uRes", "uFlow", "uDim", "uPx", "uGlow"]) loc[u] = gl.getUniformLocation(p, u);
      return { p, loc };
    }
    setup() {
      const gl = this.gl, R = rng(7);
      this.body = this.program(BODY_VS, BODY_FS); this.line = this.program(LINE_VS, LINE_FS);
      // superficie
      const NU = 300, NP = 56, v = [], ix = [];
      for (let i = 0; i <= NU; i++) { const k = i / NU, u = -THROAT + (1 + THROAT) * Math.pow(k, 1.6); for (let j = 0; j <= NP; j++) v.push(u, j / NP * 2 * Math.PI); }
      for (let i = 0; i < NU; i++) for (let j = 0; j < NP; j++) { const a = i * (NP + 1) + j, b = a + NP + 1; ix.push(a, b, a + 1, b, b + 1, a + 1); }
      this.bodyVao = gl.createVertexArray(); gl.bindVertexArray(this.bodyVao);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW);
      this.bodyCount = ix.length;
      // tratti: anelli del corpo (97%) e fibre nel senso della lunghezza (3%)
      const inst = new Float32Array(this.n * 6);
      for (let i = 0; i < this.n; i++) {
        const ring = R() < 0.97; let w = R(); if (ring) w = (Math.floor(w * 420) + Math.pow(R(), 1.6) * 1.0) / 420;
        inst.set([w, R() * 6.2832, ring ? (R() - 0.5) * 0.004 : 0.006 + R() * 0.022, ring ? 0.22 + R() * 0.75 : (R() - 0.5) * 0.10,
          R(), (ring ? 0.55 : 0.4) + Math.pow(R(), 7) * 0.95], i * 6);
      }
      const strip = []; for (let s = 0; s <= 4; s++) strip.push(s / 4, -1, s / 4, 1);
      this.lineVao = gl.createVertexArray(); gl.bindVertexArray(this.lineVao);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(strip), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, inst, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 24, 0); gl.vertexAttribDivisor(1, 1);
      gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 24, 16); gl.vertexAttribDivisor(2, 1);
      gl.bindVertexArray(null);
      this.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.tex);
      for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST);
    }
    spine() {
      const P = [], D = this.data; for (let i = 0; i < SAMPLES; i++) P.push(spineAt(i / (SAMPLES - 1), this.time));
      let N = [1, 0, 0];
      for (let i = 0; i < SAMPLES; i++) {
        const T = norm(sub(P[Math.min(i + 1, SAMPLES - 1)], P[Math.max(i - 1, 0)]));
        const k = dot(N, T); N = norm([N[0] - T[0] * k, N[1] - T[1] * k, N[2] - T[2] * k]);
        const B = cross(T, N);
        D.set(P[i], i * 4); D.set([...N, 0], (SAMPLES + i) * 4); D.set([...B, 0], (2 * SAMPLES + i) * 4);
        if (!i) this.mouth = { c: P[0].slice(0, 3), N, B, r: P[0][3] };
      }
    }
    matrices() {
      const a = this.w / this.h, f = 1 / Math.tan(FOV / 2), hw = Math.tan(FOV / 2) * DIST * a, q = this.pose;
      const cx = Math.cos(q.rx), sx = Math.sin(q.rx), cy = Math.cos(q.ry), sy = Math.sin(q.ry), s = q.s;
      const tx = q.x * hw, ty = q.y * Math.tan(FOV / 2) * DIST;
      this.view = new Float32Array([cy * s, sx * sy * s, -cx * sy * s, 0, 0, cx * s, sx * s, 0, sy * s, -sx * cy * s, cx * cy * s, 0, tx, ty, -DIST, 1]);
      const n = 1, fa = 40; this.proj = new Float32Array([f / a, 0, 0, 0, 0, f, 0, 0, 0, 0, (fa + n) / (n - fa), -1, 0, 0, 2 * fa * n / (n - fa), 0]);
    }
    /** Punto dell'anello intorno alla bocca, in pixel CSS. k = multiplo del raggio. */
    ring(angle, k) {
      const m = this.mouth, c = Math.cos(angle) * m.r * k, s = Math.sin(angle) * m.r * k;
      return this.project([0, 1, 2].map(i => m.c[i] + m.N[i] * c + m.B[i] * s));
    }
    project(p) {
      const v = this.view, x = v[0] * p[0] + v[4] * p[1] + v[8] * p[2] + v[12], y = v[1] * p[0] + v[5] * p[1] + v[9] * p[2] + v[13], z = v[2] * p[0] + v[6] * p[1] + v[10] * p[2] + v[14];
      return [(this.proj[0] * x / -z * 0.5 + 0.5) * this.w, (0.5 - this.proj[5] * y / -z * 0.5) * this.h];
    }
    resize(w, h, dpr) { this.w = w; this.h = h; this.dpr = dpr; this.canvas.width = Math.round(w * dpr); this.canvas.height = Math.round(h * dpr); }
    draw() {
      this.spine(); this.matrices(); if (!this.ok) return;
      const gl = this.gl, W = this.canvas.width, H = this.canvas.height, q = this.pose;
      gl.viewport(0, 0, W, H); gl.clearColor(.027, .025, .024, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      if (q.dim < 0.01) return;
      gl.bindTexture(gl.TEXTURE_2D, this.tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, SAMPLES, 3, 0, gl.RGBA, gl.FLOAT, this.data);
      const use = g => { gl.useProgram(g.p); gl.uniform1i(g.loc.uSpine, 0); gl.uniformMatrix4fv(g.loc.uView, false, this.view); gl.uniformMatrix4fv(g.loc.uProj, false, this.proj); gl.uniform1f(g.loc.uDim, q.dim); };
      gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 2);
      use(this.body); gl.bindVertexArray(this.bodyVao); gl.drawElements(gl.TRIANGLES, this.bodyCount, gl.UNSIGNED_SHORT, 0);
      gl.depthMask(false); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      use(this.line); gl.uniform2f(this.line.loc.uRes, W, H); gl.uniform1f(this.line.loc.uFlow, this.flow); gl.uniform1f(this.line.loc.uPx, this.dpr); gl.uniform1f(this.line.loc.uGlow, q.glow);
      gl.bindVertexArray(this.lineVao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 10, this.n); gl.bindVertexArray(null);
    }
  }
  window.Creature = Creature; window.seededRandom = rng;
})();
