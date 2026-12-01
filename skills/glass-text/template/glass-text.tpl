<template>
  <style>
{{FONT_FACES}}
    /* names every family the Font variable can pick, so each one is loaded for the render */
    {{FONT_BANK}}
    #root {
      position: absolute;
      inset: 0;
    }
    #{{ID}}-probe {
      position: absolute;
      width: 0;
      height: 0;
      color: var(--{{ID}}-tint, {{TINT}});
      background-color: var(--{{ID}}-shimmer, {{SHIMMER}});
      border-top-color: var(--{{ID}}-light, {{LIGHT}});
      border-bottom-color: var(--{{ID}}-shade, {{SHADE}});
      opacity: var(--{{ID}}-opacity, {{OPACITY}});
      flex-grow: var(--{{ID}}-depth, {{DEPTH}});
    }
    #{{ID}}-place {
      position: absolute;
      left: 0;
      right: 0;
      top: {{Y}}%;
      height: 0;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    #{{ID}}-stage {
      position: relative;
      flex: none;
      display: flex;
      flex-direction: column;
      align-items: center;
      font-family: var(--{{ID}}-font, {{FONT}}), serif;
      font-weight: {{WEIGHT}};
      color: transparent;
    }
    .{{ID}}-line {
      display: flex;
      align-items: baseline;
      white-space: nowrap;
    }
    .{{ID}}-line {
      letter-spacing: -0.016em;
      gap: 0.24em;
    }
    .{{ID}}-accent {
      font-style: italic;
      font-weight: {{ACCENT_WEIGHT}};
    }
    .{{ID}}-word {
      position: relative;
      display: inline-block;
      line-height: 1;
    }
    .{{ID}}-ghost {
      display: inline-block;
      line-height: 1;
    }
    .{{ID}}-lens,
    .{{ID}}-glass {
      position: absolute;
      display: block;
      pointer-events: none;
    }
    .{{ID}}-lens {
      --p: 150%;
      --q: 0%;
      -webkit-mask-composite: source-in;
      mask-composite: intersect;
    }
  </style>

  <div id="root" data-composition-id="{{ID}}" data-width="{{W}}" data-height="{{H}}">
    <svg width="0" height="0" style="position: absolute" aria-hidden="true">
      <defs id="{{ID}}-defs"></defs>
    </svg>
    <i id="{{ID}}-probe" aria-hidden="true"></i>
    <div id="{{ID}}-place">
      <div id="{{ID}}-stage">
{{LINES}}
      </div>
    </div>
  </div>

  <script>
    (function () {
      const ID = "{{ID}}";
      const host = document.querySelector('[data-composition-id="' + ID + '"][data-duration]');
      const at0 = (n) => (host ? parseFloat(host.getAttribute(n)) || 0 : 0);
      const DUR = at0("data-duration") + at0("data-playback-start") || 5; // follows the clip when it is stretched or trimmed
      const HOLD = !!host && host.getAttribute("data-glass-hold") === "true"; // stay on screen to the end, no exit
      const FW = {{W}}; // frame width
      const SIZE = {{SIZE}}; // type size of the biggest line
      const MAXW = FW * 0.82; // longer wording shrinks to this
      // colours, opacity and depth are the film's own variables, resolved by the browser
      const probe = getComputedStyle(document.getElementById("{{ID}}-probe"));
      const rgb = (v) => (v.match(/[\d.]+/g) || [1, 1, 1]).slice(0, 3).map((x) => x / 255);
      const C = { tint: rgb(probe.color), shimmer: rgb(probe.backgroundColor), light: rgb(probe.borderTopColor), shade: rgb(probe.borderBottomColor) };
      const OPACITY = Math.min(1, Math.max(0, parseFloat(probe.opacity)));
      const DEPTH = Math.min(1, Math.max(0, parseFloat(probe.flexGrow) || 0));
      const SS = SIZE > 200 ? 1.5 : 2; // glass is drawn above screen size so the tilt stays crisp

      /* ---------- shader ---------- */
      const VERT = `#version 300 es
      in vec2 p; out vec2 uv;
      void main(){ uv = vec2(p.x*.5+.5, .5-p.y*.5); gl_Position = vec4(p,0.,1.); }`;
      const FRAG = `#version 300 es
      precision highp float;
      in vec2 uv; out vec4 o;
      uniform sampler2D uN, uB;
      uniform vec2 uOrigin, uSize, uTilt;
      uniform float uT, uIn, uOut, uSweep, uShadow, uLive, uDepth, uRef;
      uniform float uOpacity, uPx;
      uniform vec3 uGold, uShim, uLight, uShade;

      float hash(vec2 q){ q = fract(q*vec2(123.34,345.45)); q += dot(q,q+34.345); return fract(q.x*q.y); }
      float vn(vec2 q){ vec2 i=floor(q), f=fract(q); f=f*f*f*(f*(f*6.-15.)+10.);
        return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
      float flow(vec2 q){ return .62*vn(q) + .38*vn(q*2.1+7.3); }

      // A jewellery-counter light set: two long softboxes over a warm room.
      float softbox(float a, float c, float w){ return smoothstep(w, w*.35, abs(a-c)); }
      vec3 room(vec3 R, float t){
        float up = R.y*.5+.5;
        vec3 c = mix(uShade*.45, mix(uGold,uShade,.4), smoothstep(.12,.62,up));
        vec3 sky = mix(uLight,uGold,.2);
        c = mix(c, sky, smoothstep(.55,.95,up));
        float a = R.x*.82 + R.y*.56;
        c += sky*1.05*softbox(a, .62+.10*sin(t*.8), .17);
        c += min(uGold*1.02,1.)*.55*softbox(a, -.42+.12*sin(t*.6+1.), .22);
        return c;
      }
      vec4 over(vec4 a, vec4 b){ return a + b*(1.-a.a); } // premultiplied

      void main(){
        vec4 n = texture(uN, uv);
        vec4 b = texture(uB, uv);
        vec2 px = uOrigin + uv*uSize;
        vec2 P = px/uRef; P.y = -P.y;

        // pour in and drain out, left to right inside the word
        float x = uv.x;
        float rev = smoothstep(uIn, uIn-.45, x) * smoothstep(uOut-.45, uOut, x);
        float edge = smoothstep(uIn-.50, uIn-.22, x)*step(x, uIn)*step(uIn, 1.40)
                   + smoothstep(uOut+.04, uOut-.20, x)*step(uOut-.45, x)*step(.001, uOut);

        vec3 N = normalize(vec3(n.r, -n.g, 1.));
        float cy=cos(uTilt.y), sy=sin(uTilt.y), cx=cos(uTilt.x), sx=sin(uTilt.x);
        N = vec3(cy*N.x+sy*N.z, N.y, -sy*N.x+cy*N.z);
        N = vec3(N.x, cx*N.y-sx*N.z, sx*N.y+cx*N.z);
        vec3 V = normalize(vec3(-P*.45, 1.));
        vec3 R = reflect(-V, N);
        float ndv = clamp(dot(N,V),0.,1.);
        float fres = pow(1.-ndv, 2.2);
        float cov = n.a;
        float rim = smoothstep(.55, .0, b.b);      // 1 at the edge of a stroke, 0 in its heart

        // clouds of light seen through the glass: they slide as the piece turns
        float turn = uTilt.y*3.2 - uT*.16;
        vec2 q = P*vec2(2.4,3.0) + N.xy*.45 + vec2(turn, uT*.07);
        float f  = flow(q);
        float f2 = flow(q*1.6 + vec2(11.2 + uT*.10, 4.7));
        // soft diagonal window reflections, the same light for the whole line
        float dg = P.x*1.15 + P.y*.62 + turn*.55 + (f-.5)*.30;
        float win = smoothstep(.16,.02, abs(fract(dg*1.15)-.5)) ;

        // thin film: champagne to rose to pearl, never leaving the gold family
        float ph = 1.1*ndv + .9*f + P.x*.55 - uT*.13 + uTilt.y*1.8;
        float s1 = .5+.5*sin(6.2831*ph), s2 = .5+.5*sin(6.2831*(ph*.83+.37));
        vec3 film = mix(mix(uGold*1.06, uShim, s1*.80), vec3(.92,.94,1.), s2*s2*.55);
        vec3 pale = mix(uGold, uLight, .60 - .35*uDepth);
        vec3 deep = uShade;
        vec3 stain = clamp(uShade/max(uGold,vec3(.08)), .15, 1.);

        // body: light gold, thin enough to see through
        float lum = smoothstep(.28,.74,f);
        vec3 bodyC = mix(mix(uGold, deep, .62*smoothstep(.58,.22,f)), pale, lum);
        bodyC = mix(bodyC, film, .42);
        bodyC = mix(bodyC, uLight, win*.60);
        float bodyA = mix(.42, .66, lum) + .08*smoothstep(.45,.8,f2) + win*.16;
        bodyC = mix(bodyC, bodyC*stain, uDepth*.75);
        bodyA *= mix(1., mix(.58, .78, uDepth), uLive);
        // Opacity: 0 leaves the lens and the polished lip, .5 is the glass, 1 is solid
        bodyA = uOpacity < .5 ? bodyA*uOpacity*2. : mix(bodyA, 1., uOpacity*2.-1.);
        vec4 c = vec4(bodyC*bodyA, bodyA);

        // shaded lip away from the light keeps the letter readable on white
        vec2 L = normalize(vec2(-.55,.83));
        float side = dot(normalize(N.xy+1e-4), L);
        float steep = smoothstep(.10,.85,length(n.rg));
        float dk = steep*smoothstep(.20,-.9,side)*mix(.46,.72,uDepth);
        c = over(vec4(deep*.70*dk, dk), c);

        // reflections
        vec3 env = room(R, uT + uTilt.y*4.);
        env = mix(env, env*film*1.15, .5);
        float ea = clamp(.06 + .80*fres + .30*steep*smoothstep(-.2,.9,side), 0., .85);
        ea *= mix(.55, 1., f2);
        c = over(vec4(min(env,1.)*ea, ea), c);

        // crisp highlight on the lit lip
        float lip = smoothstep(.06,.55,length(n.rg))*smoothstep(.35,.95,side)*smoothstep(.0,.35,cov);
        float spark = pow(clamp(dot(R, normalize(vec3(-.34+uTilt.y*2.2,.62,.71))),0.,1.), 30.);
        float hi = clamp(lip*.95 + spark*.80, 0., 1.);
        c = over(vec4(mix(uLight,vec3(1.),.6)*hi, hi), c);

        // a bar of light crossing the line
        float d = P.x + P.y*.42 - uSweep;
        float bar = exp(-d*d/.0060)*(.26+.60*steep) + exp(-d*d/.045)*.13;
        bar = clamp(bar + edge*(.20+.45*steep), 0., .95);
        c = over(vec4(mix(uLight,vec3(1.),.3)*bar, bar), c);

        c *= cov*rev;

        // soft contact shadow and the warm light the glass throws
        vec2 so = vec2(.033,.086)*uPx/uSize;
        float sh = texture(uB, uv-so).g*.30 + texture(uB, uv-so*.35).r*.16;
        vec3 shC = mix(uShade*.12, uGold*.55, .16);
        c = over(c, vec4(shC*sh, sh)*(1.-cov*.85)*rev*uShadow);
        o = c;
      }`;

      /* ---------- glyph → relief ---------- */
      function edt(mask, w, h) {
        const INF = 1e9;
        const g = new Float32Array(w * h);
        for (let i = 0; i < g.length; i++) g[i] = mask[i] ? INF : 0;
        const n = Math.max(w, h);
        const f = new Float32Array(n), d = new Float32Array(n), z = new Float32Array(n + 1), v = new Int32Array(n);
        function pass(len) {
          let k = 0;
          v[0] = 0; z[0] = -INF; z[1] = INF;
          for (let q = 1; q < len; q++) {
            let s;
            do {
              const r = v[k];
              s = (f[q] + q * q - f[r] - r * r) / (2 * q - 2 * r);
            } while (s <= z[k] && --k > -1);
            k++;
            v[k] = q; z[k] = s; z[k + 1] = INF;
          }
          k = 0;
          for (let q = 0; q < len; q++) {
            while (z[k + 1] < q) k++;
            d[q] = (q - v[k]) * (q - v[k]) + f[v[k]];
          }
        }
        for (let x = 0; x < w; x++) {
          for (let y = 0; y < h; y++) f[y] = g[y * w + x];
          pass(h);
          for (let y = 0; y < h; y++) g[y * w + x] = d[y];
        }
        for (let y = 0; y < h; y++) {
          for (let x = 0; x < w; x++) f[x] = g[y * w + x];
          pass(w);
          for (let x = 0; x < w; x++) g[y * w + x] = Math.sqrt(d[x]);
        }
        return g;
      }
      function blur(src, w, h, r) {
        let a = src.slice(), b = new Float32Array(w * h);
        r = Math.max(1, Math.round(r));
        const k = 1 / (2 * r + 1);
        for (let pass = 0; pass < 3; pass++) {
          for (let y = 0; y < h; y++) {
            let s = 0, o = y * w;
            for (let x = -r; x <= r; x++) s += a[o + Math.min(w - 1, Math.max(0, x))];
            for (let x = 0; x < w; x++) {
              b[o + x] = s * k;
              s += a[o + Math.min(w - 1, x + r + 1)] - a[o + Math.max(0, x - r)];
            }
          }
          for (let x = 0; x < w; x++) {
            let s = 0;
            for (let y = -r; y <= r; y++) s += b[Math.min(h - 1, Math.max(0, y)) * w + x];
            for (let y = 0; y < h; y++) {
              a[y * w + x] = s * k;
              s += b[Math.min(h - 1, y + r + 1) * w + x] - b[Math.max(0, y - r) * w + x];
            }
          }
        }
        return a;
      }

      const glCanvas = document.createElement("canvas");
      const gl = glCanvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false, preserveDrawingBuffer: true });
      let prog, U;
      function initGL() {
        const mk = (t, s) => {
          const sh = gl.createShader(t);
          gl.shaderSource(sh, s);
          gl.compileShader(sh);
          if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
          return sh;
        };
        prog = gl.createProgram();
        gl.attachShader(prog, mk(gl.VERTEX_SHADER, VERT));
        gl.attachShader(prog, mk(gl.FRAGMENT_SHADER, FRAG));
        gl.linkProgram(prog);
        gl.useProgram(prog);
        const buf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, buf);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
        const loc = gl.getAttribLocation(prog, "p");
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
        U = {};
        ["uN", "uB", "uOrigin", "uSize", "uTilt", "uT", "uIn", "uOut", "uSweep", "uShadow", "uLive", "uDepth", "uRef", "uOpacity", "uPx", "uGold", "uShim", "uLight", "uShade"].forEach((n) => (U[n] = gl.getUniformLocation(prog, n)));
        gl.uniform1i(U.uN, 0);
        gl.uniform1i(U.uB, 1);
        gl.disable(gl.BLEND);
      }
      function tex(w, h, internal, type, data) {
        const t = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, t);
        gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
        gl.texImage2D(gl.TEXTURE_2D, 0, internal, w, h, 0, gl.RGBA, type, data);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        return t;
      }

      const stage = document.getElementById("{{ID}}-stage");
      const defs = document.getElementById("{{ID}}-defs");
      const SVGNS = "http://www.w3.org/2000/svg";
      const pending = [];

      function lensFilter(id, href, w, h, k) {
        const el = (tag, at, parent) => {
          const e = document.createElementNS(SVGNS, tag);
          for (const key in at) e.setAttribute(key, at[key]);
          parent.appendChild(e);
          return e;
        };
        const f = el("filter", { id, x: 0, y: 0, width: w, height: h, filterUnits: "userSpaceOnUse", primitiveUnits: "userSpaceOnUse", "color-interpolation-filters": "sRGB" }, defs);
        el("feImage", { href, x: 0, y: 0, width: w, height: h, preserveAspectRatio: "none", result: "map" }, f);
        const slide = el("feOffset", { in: "SourceGraphic", dx: 0, dy: 0, result: "src" }, f);
        [["r", 0.86, "1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0"],
         ["g", 1.0, "0 0 0 0 0  0 1 0 0 0  0 0 0 0 0  0 0 0 1 0"],
         ["b", 1.14, "0 0 0 0 0  0 0 0 0 0  0 0 1 0 0  0 0 0 1 0"]].forEach(([c, m, mat]) => {
          el("feDisplacementMap", { in: "src", in2: "map", scale: k * m, xChannelSelector: "R", yChannelSelector: "G", result: "d" + c }, f);
          el("feColorMatrix", { in: "d" + c, type: "matrix", values: mat, result: "c" + c }, f);
        });
        el("feBlend", { in: "cr", in2: "cg", mode: "screen", result: "rg" }, f);
        el("feBlend", { in: "rg", in2: "cb", mode: "screen" }, f);
        return slide;
      }

      function buildWord(el, i) {
        const ghost = el.querySelector(".{{ID}}-ghost");
        const cs = getComputedStyle(ghost);
        const size = parseFloat(cs.fontSize);
        const pad = Math.round(size * 0.34);
        const cw = ghost.offsetWidth + pad * 2;
        const ch = Math.round(size * 1.0) + pad * 2;
        const w = Math.round(cw * SS), h = Math.round(ch * SS);

        const c = document.createElement("canvas");
        c.width = w; c.height = h;
        const ctx = c.getContext("2d", { willReadFrequently: true });
        ctx.scale(SS, SS);
        ctx.font = `${cs.fontStyle} ${cs.fontWeight} ${size}px ${cs.fontFamily}`;
        ctx.letterSpacing = cs.letterSpacing;
        ctx.textBaseline = "alphabetic";
        const m = ctx.measureText(ghost.textContent);
        const asc = m.fontBoundingBoxAscent, desc = m.fontBoundingBoxDescent;
        const base = pad + (size - (asc + desc)) / 2 + asc;
        ctx.fillStyle = "#fff";
        ctx.fillText(ghost.textContent, pad, base);
        const img = ctx.getImageData(0, 0, w, h).data;

        const n = w * h;
        const cov = new Float32Array(n), mask = new Uint8Array(n);
        for (let j = 0; j < n; j++) { cov[j] = img[j * 4 + 3] / 255; mask[j] = cov[j] > 0.5 ? 1 : 0; }
        const dist = edt(mask, w, h);
        const bevel = size * 0.034 * SS;
        const relief = new Float32Array(n);
        for (let j = 0; j < n; j++) {
          const t = Math.min(1, dist[j] / bevel);
          relief[j] = 0.72 * bevel * Math.sqrt(1 - (1 - t) * (1 - t));
        }
        const hgt = blur(relief, w, h, size * 0.0046 * SS);
        const soft = blur(cov, w, h, size * 0.033 * SS);
        const wide = blur(cov, w, h, size * 0.1 * SS);

        const nrm = new Float32Array(n * 4), aux = new Uint8Array(n * 4);
        const map = new ImageData(w, h);
        for (let y = 0; y < h; y++) {
          for (let x = 0; x < w; x++) {
            const j = y * w + x;
            const gx = (hgt[y * w + Math.min(w - 1, x + 1)] - hgt[y * w + Math.max(0, x - 1)]) / 2;
            const gy = (hgt[Math.min(h - 1, y + 1) * w + x] - hgt[Math.max(0, y - 1) * w + x]) / 2;
            nrm[j * 4] = -gx; nrm[j * 4 + 1] = -gy; nrm[j * 4 + 2] = hgt[j] / bevel; nrm[j * 4 + 3] = cov[j];
            aux[j * 4] = soft[j] * 255; aux[j * 4 + 1] = wide[j] * 255;
            aux[j * 4 + 2] = Math.min(1, dist[j] / bevel) * 255; aux[j * 4 + 3] = 255;
            const len = Math.hypot(gx, gy), q = len > 1 ? 1 / len : 1;
            // the rim bends hardest; the flat heart still shifts the picture sideways
            map.data[j * 4] = 128 + Math.round(118 * gx * q);
            map.data[j * 4 + 1] = 128 + Math.round(118 * gy * q);
            map.data[j * 4 + 2] = 128; map.data[j * 4 + 3] = 255;
          }
        }
        const tN = tex(w, h, gl.RGBA16F, gl.FLOAT, nrm);
        const tB = tex(w, h, gl.RGBA8, gl.UNSIGNED_BYTE, aux);

        const maskURL = c.toDataURL("image/png");
        const mc = document.createElement("canvas");
        mc.width = w; mc.height = h;
        mc.getContext("2d").putImageData(map, 0, 0);
        const mapURL = mc.toDataURL("image/png");

        const lens = document.createElement("div");
        lens.className = "{{ID}}-lens";
        const glass = document.createElement("canvas");
        glass.className = "{{ID}}-glass";
        glass.width = w; glass.height = h;
        const oy = ghost.offsetTop - pad, ox = ghost.offsetLeft - pad;
        [lens, glass].forEach((e) => {
          e.style.left = ox + "px"; e.style.top = oy + "px";
          e.style.width = cw + "px"; e.style.height = ch + "px";
          e.setAttribute("data-layout-ignore", "");
        });
        const slide = lensFilter("{{ID}}-lens-" + i, mapURL, cw, ch, size * 0.5);
        const bf = `url(#{{ID}}-lens-${i}) blur(0.8px) saturate(${1.35 + DEPTH * 0.5}) contrast(1.06) brightness(${1.1 - DEPTH * 0.42}) hue-rotate(var(--hue, 0deg))`;
        lens.style.backdropFilter = bf;
        const mi = `url(${maskURL}), linear-gradient(90deg, #000 calc(var(--p) - 45%), transparent var(--p)), linear-gradient(90deg, transparent calc(var(--q) - 45%), #000 var(--q))`;
        lens.style.webkitMaskImage = mi;
        lens.style.maskImage = mi;
        lens.style.maskSize = "100% 100%";
        lens.style.maskRepeat = "no-repeat";
        el.appendChild(lens);
        el.appendChild(glass);
        [maskURL, mapURL].forEach((u) => { const im = new Image(); im.src = u; pending.push(im.decode().catch(() => {})); });

        let X = ox, Y = oy;
        for (let e = el; e && e !== stage; e = e.offsetParent) { X += e.offsetLeft; Y += e.offsetTop; }
        return { el, big: el.parentNode.dataset.big === "1", lens, slide, size, g2d: glass.getContext("2d"), w, h, cw, ch, X, Y, tN, tB, a: { in: 0, out: 0, y: 0 } };
      }

      const look = { t: 0, sweep: -1.3, tx: 0, ty: 0, x: 0 };
      let words = [], midX = 0, midY = 0;
      // a picture or video on the film's own timeline: the lens shows it bent, so the body can be clearer
      const live = [...document.querySelectorAll("video, img")].some((e) => !e.closest('[data-composition-id="' + ID + '"]')) ? 1 : 0;
      function paint() {
        const rad = Math.PI / 180;
        words.forEach((k) => {
          const pIn = k.a.in * 1.45, pOut = k.a.out * 1.45;
          k.lens.style.setProperty("--p", (pIn * 100).toFixed(2) + "%");
          k.lens.style.setProperty("--q", (pOut * 100).toFixed(2) + "%");
          k.lens.style.setProperty("--hue", (Math.sin(look.t * 1.25 + k.X * 0.0016) * 13 - 3).toFixed(2) + "deg");
          k.slide.setAttribute("dx", (k.size * (0.13 + look.ty * 0.011)).toFixed(2));
          k.slide.setAttribute("dy", (k.size * (-0.1 + look.tx * 0.014)).toFixed(2));
          gl.viewport(0, 0, k.w, k.h);
          gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, k.tN);
          gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, k.tB);
          gl.uniform2f(U.uOrigin, k.X - midX + look.x, k.Y - midY + k.a.y);
          gl.uniform1f(U.uRef, SIZE * 4.6);
          gl.uniform1f(U.uOpacity, OPACITY);
          gl.uniform1f(U.uPx, k.size);
          gl.uniform2f(U.uSize, k.cw, k.ch);
          gl.uniform2f(U.uTilt, look.tx * rad, look.ty * rad);
          gl.uniform1f(U.uT, look.t);
          gl.uniform1f(U.uIn, pIn);
          gl.uniform1f(U.uOut, pOut);
          gl.uniform1f(U.uSweep, look.sweep);
          gl.uniform1f(U.uShadow, 1);
          gl.uniform1f(U.uLive, live);
          gl.uniform1f(U.uDepth, DEPTH);
          gl.uniform3fv(U.uGold, C.tint);
          gl.uniform3fv(U.uShim, C.shimmer);
          gl.uniform3fv(U.uLight, C.light);
          gl.uniform3fv(U.uShade, C.shade);
          gl.clearColor(0, 0, 0, 0);
          gl.clear(gl.COLOR_BUFFER_BIT);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
          k.g2d.clearRect(0, 0, k.w, k.h);
          k.g2d.drawImage(glCanvas, 0, glCanvas.height - k.h, k.w, k.h, 0, 0, k.w, k.h);
        });
      }

      const lines = [...stage.querySelectorAll(".{{ID}}-line")];
      const family = getComputedStyle(stage).fontFamily;
      const build = Promise.all([
        document.fonts.load(`{{WEIGHT}} ${SIZE}px ${family}`),
        document.fonts.load(`italic {{ACCENT_WEIGHT}} ${SIZE}px ${family}`),
      ]).then(() => {
        lines.forEach((line) => {
          const size = SIZE * (line.dataset.big === "1" ? 1 : 0.737);
          line.style.fontSize = size + "px";
          if (line.offsetWidth > MAXW) line.style.fontSize = size * (MAXW / line.offsetWidth) + "px";
        });
        initGL();
        words = [...stage.querySelectorAll(".{{ID}}-word")].map(buildWord);
        midX = stage.offsetWidth / 2; // the light is centred on the text, not on the frame
        midY = stage.offsetHeight / 2;
        glCanvas.width = Math.max(...words.map((k) => k.w));
        glCanvas.height = Math.max(...words.map((k) => k.h));
        return Promise.all(pending);
      }).then(() => {
        const tl = gsap.timeline({ paused: true });
        // the pane turns slowly in the light for the whole shot
        tl.fromTo("#{{ID}}-stage", { transformPerspective: 2400, rotationY: -7, rotationX: 2.2, x: -SIZE * 0.07 }, { rotationY: 7, rotationX: -1.4, x: SIZE * 0.07, duration: DUR, ease: "sine.inOut" }, 0);
        tl.fromTo(look, { ty: -7, tx: 2.2, x: -SIZE * 0.07 }, { ty: 7, tx: -1.4, x: SIZE * 0.07, duration: DUR, ease: "sine.inOut" }, 0);
        // each word rises and fills with glass; a short clip pours faster
        const k5 = Math.min(1, Math.max(0.5, DUR / 4));
        words.forEach((k, i) => {
          const big = k.big, rise = k.size * 0.3, at = (0.1 + i * 0.165) * k5;
          tl.fromTo(k.el, { y: rise }, { y: 0, duration: (big ? 1.15 : 0.95) * k5, ease: "power3.out" }, at);
          tl.fromTo(k.a, { in: 0, y: rise }, { in: 1, y: 0, duration: (big ? 1.05 : 0.8) * k5, ease: "power2.out" }, at);
          if (!HOLD) tl.fromTo(k.a, { out: 0 }, { out: 1, duration: 0.5, ease: "power2.in", immediateRender: false }, DUR - 0.8 + i * 0.05);
        });
        tl.fromTo(look, { sweep: -1.3 }, { sweep: 1.3, duration: DUR * 0.46, ease: "sine.inOut" }, DUR * 0.48);
        tl.fromTo(look, { t: 0 }, { t: 5, duration: DUR, ease: "none", onUpdate: paint }, 0);
        tl.eventCallback("onUpdate", paint);
        paint();
        window.__timelines[ID] = tl;
      });
      window.__hf = window.__hf || {};
      window.__hf.buildReady = window.__hf.buildReady || {};
      window.__hf.buildReady[ID] = build;
    })();
  </script>
</template>
