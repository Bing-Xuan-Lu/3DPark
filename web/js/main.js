// 全景轉頭網頁：讀等距柱狀全景圖，WebGL2 依視線方向取色，加上樹葉晃動、水波、鴨子、鳥與雨。
(() => {
  const LON = 68 * Math.PI / 180, LAT0 = -28 * Math.PI / 180, LAT1 = 22 * Math.PI / 180;
  const PITCH = (LAT0 + LAT1) / 2;
  const CAM = [0.18, -5.2, 1.5], WATER_Z = -0.12;
  const FADE_SEC = 0.8;
  const FALLBACK = { day: "day_overcast", night: "night_sunny" };
  const PRIORITY = [
    { id: "day_overcast", url: "images/pano_day_overcast.webp", size: 947000 },
    { id: "night_sunny", url: "images/pano_night_sunny.webp", size: 280000 },
    { id: "water", url: "images/water_mask.webp", size: 114000 },
    { id: "foliage", url: "images/foliage_mask.webp", size: 228000, optional: true },
    { id: "duck", url: "images/duck.png", size: 58000 },
  ];
  const BACKGROUND = ["day_sunny", "day_rainy", "night_overcast", "night_rainy"];

  const view = document.getElementById("view");
  const birdsCv = document.getElementById("birds");
  const bctx = birdsCv.getContext("2d");
  const gl = view.getContext("webgl2", { antialias: false, premultipliedAlpha: false });
  const bar = document.querySelector("#bar i"), pct = document.getElementById("pct");

  async function fetchBitmap(url, onChunk) {
    try {
      const res = await fetch(url);
      if (!res.ok) return null;
      const reader = res.body.getReader();
      const parts = [];
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        parts.push(value);
        if (onChunk) onChunk(value.length, Number(res.headers.get("Content-Length")) || 0);
      }
      return await createImageBitmap(new Blob(parts), { premultiplyAlpha: "none", colorSpaceConversion: "none" });
    } catch (e) { return null; }
  }

  function fitTexture(bmp) {
    const max = gl.getParameter(gl.MAX_TEXTURE_SIZE);
    if (bmp.width <= max) return bmp;
    const c = document.createElement("canvas");
    c.width = max; c.height = Math.round(bmp.height * max / bmp.width);
    c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
    return c;
  }

  function makeTex(img, mip) {
    const t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE7);
    gl.bindTexture(gl.TEXTURE_2D, t);
    if (img) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, fitTexture(img));
    else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    if (mip) { gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); }
    else gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    if (img && img.close) img.close();
    return t;
  }

  const VS = `#version 300 es
  in vec2 p; out vec2 vNdc;
  void main() { vNdc = p; gl_Position = vec4(p, 0.0, 1.0); }`;

  const FS = `#version 300 es
  precision highp float;
  in vec2 vNdc; out vec4 o;
  uniform sampler2D uP0, uP1, uP2, uC0, uC1, uC2, uMask, uDuck, uFol;
  uniform vec3 uW;
  uniform float uTanH, uTanV, uYaw, uPitch, uTime, uNight, uRain, uPx;
  uniform int uN;
  uniform vec4 uDuckP[4];
  uniform vec4 uRip[4];
  const float LON = ${LON.toFixed(6)}, LAT0 = ${LAT0.toFixed(6)}, LAT1 = ${LAT1.toFixed(6)};
  const vec3 CAM = vec3(${CAM.join(",")});
  const float WZ = ${WATER_Z.toFixed(3)};
  vec3 rayDir(vec2 n) {
    float x = n.x * uTanH, z = n.y * uTanV;
    float cp = cos(uPitch), sp = sin(uPitch);
    float f1 = cp - z * sp, z1 = sp + z * cp;
    float cy = cos(uYaw), sy = sin(uYaw);
    return normalize(vec3(x * cy + f1 * sy, -x * sy + f1 * cy, z1));
  }
  vec2 dirUV(vec3 d) {
    float lon = atan(d.x, d.y), lat = atan(d.z, length(d.xy));
    return vec2((lon + LON) / (2.0 * LON), (LAT1 - lat) / (LAT1 - LAT0));
  }
  vec3 scene(vec2 uv) {
    vec3 c = vec3(0.0);
    if (uW.x > 0.001) c += texture(uP0, uv).rgb * uW.x;
    if (uW.y > 0.001) c += texture(uP1, uv).rgb * uW.y;
    if (uW.z > 0.001) c += texture(uP2, uv).rgb * uW.z;
    return c;
  }
  vec3 clean(vec2 uv) {
    vec3 c = vec3(0.0);
    if (uW.x > 0.001) c += texture(uC0, uv).rgb * uW.x;
    if (uW.y > 0.001) c += texture(uC1, uv).rgb * uW.y;
    if (uW.z > 0.001) c += texture(uC2, uv).rgb * uW.z;
    return c;
  }
  vec2 hash22(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.xx + q.yz) * q.zy);
  }
  float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash22(i).x, hash22(i + vec2(1.0, 0.0)).x, f.x), mix(hash22(i + vec2(0.0, 1.0)).x, hash22(i + 1.0).x, f.x), f.y);
  }
  vec2 windPx(vec2 uv, float t) {
    float gust = smoothstep(0.3, 0.85, vnoise(vec2(uv.x * 2.5 - t * 0.35, t * 0.11)));
    float amp = (0.3 + gust) * mix(1.4, 0.5, smoothstep(0.42, 0.62, uv.y)) * (1.0 + 0.5 * uRain);
    float ph = vnoise(uv * vec2(14.0, 9.0)) * 6.2832;
    vec2 sw = vec2(1.6 * sin(t * 1.1 + ph) + 1.2 * gust, 0.7 * sin(t * 1.5 + ph * 1.7));
    vec2 fl = vec2(vnoise(uv * vec2(160.0, 120.0) + t * vec2(2.1, 1.7)), vnoise(uv * vec2(140.0, 170.0) - t * vec2(1.9, 2.3))) - 0.5;
    return sw * amp + fl * 2.0 * (0.4 + gust);
  }
  vec4 rainField(vec2 P, float tm, vec2 fp) {
    vec2 g = vec2(0.0);
    float spl = 0.0, e = 0.0;
    float fa = fp.x * fp.y;
    for (int L = 0; L < 3; L++) {
      float cs = L == 0 ? 0.3 : (L == 1 ? 0.43 : 0.61);
      float lam = L == 0 ? 0.035 : (L == 1 ? 0.05 : 0.07);
      vec2 ci = floor(P / cs);
      for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
        vec2 c = ci + vec2(float(i), float(j));
        vec2 h = hash22(c + float(L) * 37.7);
        float T = 0.7 + h.x * 1.1;
        float tt = tm + h.y * T * 7.0;
        float n = floor(tt / T);
        float age = tt - n * T;
        if (age > 0.9) continue;
        vec2 h2 = hash22(c * 1.37 + vec2(n * 7.13, n * 3.71) + float(L) * 11.0);
        vec2 pc = (c + 0.1 + 0.8 * h2) * cs;
        vec2 v = P - pc;
        float dist = length(v);
        float x = dist - age * 0.32;
        float k = 1.0 - age / 0.9;
        float env = exp(-x * x / (2.2 * lam * lam)) * k * k;
        vec2 nd = v / max(dist, 1e-4);
        float aa = smoothstep(1.2, 3.0, lam / max(length(nd * fp), 1e-4));
        g += nd * cos(x * 6.2832 / lam) * env * aa;
        e += env;
        if (age < 0.08) spl += exp(-dist * dist / (0.0004 + fa)) * (1.0 - age / 0.08) * (0.0004 / (0.0004 + fa));
      }
    }
    return vec4(g, spl, e);
  }
  void main() {
    vec3 d = rayDir(vNdc);
    vec2 uv = dirUV(d);
    float m = textureLod(uMask, uv, 0.0).r;

    vec2 uvF = uv;
    vec2 uvw = uv - windPx(uv, uTime) / vec2(textureSize(uP0, 0));
    float f0 = textureLod(uFol, uv, 0.0).r;
    float fw = textureLod(uFol, uvw, 0.0).r;

    vec2 off = vec2(0.0);
    float rip = 0.0;
    vec2 Pw = vec2(0.0);
    float tw = 1000.0, fp = 0.0;
    if (m > 0.01 && d.z < 0.0) {
      float t = (WZ - CAM.z) / d.z;
      vec2 P = CAM.xy + d.xy * t;
      Pw = P; tw = t; fp = t * uPx / max(-d.z, 0.03);
      float w = sin(P.x * 2.3 + P.y * 0.7 + uTime * 1.1) * 0.6
              + sin(-P.x * 1.3 + P.y * 3.1 + uTime * 1.7) * 0.4
              + sin(P.x * 5.7 + P.y * 2.9 - uTime * 2.3) * 0.25;
      for (int i = 0; i < 4; i++) {
        if (i >= uN) break;
        float rr = distance(P, uRip[i].xy);
        rip += uRip[i].z * sin(rr * 26.0 - uTime * 4.5) * exp(-rr * 1.4) * smoothstep(0.2, 0.4, rr);
      }
      off = vec2(w * 0.004 + rip * 0.006, w * 0.016 + rip * 0.03) / t;
    }
    float rrf = (1.0 - smoothstep(18.0, 30.0, tw)) * uRain * m;
    vec4 rf = vec4(0.0);
    if (rrf > 0.001) {
      rf = rainField(Pw, uTime, vec2(tw * uPx, fp));
      off += vec2(rf.x * 0.06, rf.y * 0.2) * rrf / tw;
    }
    vec2 uv2 = uvF + off * m;
    if (textureLod(uMask, uv2, 0.0).r < 0.5) uv2 = uvF;
    vec3 col = f0 > 0.01 ? clean(uv) : scene(uv2) * (1.0 + rip * 0.08 * m);
    if (rrf > 0.001) {
      float sm = 0.1 * min(rf.w, 1.5) * rrf / tw;
      vec2 ua = uv2 + vec2(0.0, sm), ub = uv2 - vec2(0.0, sm);
      vec3 ca = textureLod(uMask, ua, 0.0).r < 0.5 ? col : scene(ua);
      vec3 cb = textureLod(uMask, ub, 0.0).r < 0.5 ? col : scene(ub);
      col = mix(col, (ca + cb) * 0.5, 0.8 * min(rf.w, 1.0) * rrf);
    }

    if (rrf > 0.001) {
      float tilt = clamp(-rf.y * 0.9 + rf.x * 0.25, -1.0, 1.0);
      vec3 sky = vec3(0.05, 0.06, 0.06) * (1.0 - 0.85 * uNight);
      col *= 1.0 + tilt * 0.35 * rrf;
      col += (col * 0.6 + sky) * max(tilt, 0.0) * 0.5 * rrf + (col * 0.8 + sky) * rf.z * 1.5 * rrf;
      col = min(col, max(scene(uvF), vec3(0.8)));
    }

    for (int i = 0; i < 4; i++) {
      if (i >= uN) break;
      vec4 D = uDuckP[i];
      vec3 toD = vec3(D.xy, WZ) - CAM;
      vec2 hz = normalize(toD.xy);
      float den = dot(d.xy, hz);
      if (den <= 0.0) continue;
      float t = dot(toD.xy, hz) / den;
      vec3 Q = CAM + d * t;
      float s = dot(Q.xy - D.xy, vec2(hz.y, -hz.x)) * sign(D.w);
      float h = Q.z - WZ;
      float refl = 0.0;
      if (h < 0.0) { h = -h * 1.1; refl = 1.0; s += sin(h * 90.0 + uTime * 3.0) * 0.006; }
      vec2 suv = vec2(s / 0.7 + 0.5, (0.29 - h) / 0.35);
      if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) continue;
      suv.x = (suv.x + abs(D.w) - 1.0) / 3.0;
      vec2 tx = 0.7 / vec2(textureSize(uDuck, 0));
      vec4 c0 = texture(uDuck, suv), c1 = texture(uDuck, suv + vec2(tx.x, 0.0)), c2 = texture(uDuck, suv - vec2(tx.x, 0.0)),
           c3 = texture(uDuck, suv + vec2(0.0, tx.y)), c4 = texture(uDuck, suv - vec2(0.0, tx.y));
      float sa = c0.a * 0.4 + (c1.a + c2.a + c3.a + c4.a) * 0.15;
      if (sa < 0.004) continue;
      vec3 dc = (c0.rgb * c0.a * 0.4 + (c1.rgb * c1.a + c2.rgb * c2.a + c3.rgb * c3.a + c4.rgb * c4.a) * 0.15) / sa;
      vec4 c = vec4(dc, sa);
      float lum = dot(dc, vec3(0.299, 0.587, 0.114));
      dc = mix(vec3(lum), dc, 0.7);
      dc = mix(vec3(0.12), dc, 0.85);
      dc *= mix(0.8, 0.08, uNight) * (refl > 0.5 ? 0.6 : 1.0);
      dc = mix(dc, col, 0.2);
      float a = smoothstep(0.08, 0.9, c.a) * m;
      if (refl > 0.5) a *= 0.28 * exp(-h * 9.0);
      else a *= mix(0.55, 1.0, smoothstep(0.0, 0.018, h));
      col = mix(col, dc, a);
    }
    if (fw > 0.01) col = mix(col, scene(uvw), fw);
    o = vec4(col, 1.0);
  }`;

  function program() {
    const mk = (type, src) => {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    const p = gl.createProgram();
    gl.attachShader(p, mk(gl.VERTEX_SHADER, VS));
    gl.attachShader(p, mk(gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    return p;
  }

  let tanH = 1, tanV = 1, yawMax = 0;
  function cornerLon(th, tv) {
    let best = 0;
    for (const sy of [-1, 1]) {
      const x = th, z = sy * tv;
      const f1 = Math.cos(PITCH) - z * Math.sin(PITCH);
      best = Math.max(best, Math.atan2(x, f1));
    }
    return best;
  }
  let dpr = 1;
  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(innerWidth * dpr), h = Math.round(innerHeight * dpr);
    view.width = birdsCv.width = w; view.height = birdsCv.height = h;
    let vfov = 48;
    for (;;) {
      tanV = Math.tan(vfov / 2 * Math.PI / 180);
      tanH = tanV * w / h;
      yawMax = LON - cornerLon(tanH, tanV);
      if (yawMax >= 28 * Math.PI / 180 || vfov <= 20) break;
      vfov -= 1;
    }
    yawMax = Math.min(yawMax, 55 * Math.PI / 180);
    if (window.syncRangeMax) syncRangeMax();
    gl.viewport(0, 0, w, h);
  }

  function project(px, py, pz, yaw) {
    const dx = px - CAM[0], dy = py - CAM[1], dz = pz - CAM[2];
    const x = dx * Math.cos(yaw) - dy * Math.sin(yaw);
    const f1 = dx * Math.sin(yaw) + dy * Math.cos(yaw);
    const f = f1 * Math.cos(PITCH) + dz * Math.sin(PITCH);
    const z = -f1 * Math.sin(PITCH) + dz * Math.cos(PITCH);
    if (f <= 0.1) return null;
    return { x: (x / f / tanH * 0.5 + 0.5) * birdsCv.width, y: (0.5 - z / f / tanV * 0.5) * birdsCv.height, f };
  }

  const ducks = [
    { x: -9, y: 9.4, x0: -13, x1: -3, v: 0.13, dir: 1 },
    { x: 13, y: 10.2, x0: 9, x1: 17, v: 0.1, dir: -1 },
    { x: -20, y: 10.8, x0: -24, x1: -16, v: 0.11, dir: 1 },
  ].map((d, i) => ({ ...d, dab: 0, nextDab: 6 + i * 5, rip: 0.3 }));

  function stepDucks(dt, t) {
    for (const d of ducks) {
      if (d.dab > 0) {
        d.dab -= dt;
        d.rip = Math.min(1, d.rip + dt * 2);
      } else {
        d.x += d.dir * d.v * dt;
        if (d.x > d.x1) d.dir = -1;
        if (d.x < d.x0) d.dir = 1;
        d.rip += (0.35 - d.rip) * Math.min(1, dt);
        if (t > d.nextDab) { d.dab = 2.6; d.nextDab = t + 9 + Math.random() * 10; }
      }
    }
  }

  let flock = null, nextFlock = 3;
  function stepBirds(t, yaw, ok, alpha) {
    if (!ok && alpha < 0.01) { flock = null; return; }
    if (!flock && ok && t > nextFlock) {
      const dir = Math.random() < 0.5 ? 1 : -1;
      const y = 22 + Math.random() * 14, z = 9 + Math.random() * 5;
      flock = { t0: t, dir, birds: Array.from({ length: 3 + Math.floor(Math.random() * 3) }, (_, i) => ({
        dx: -i * (1.2 + Math.random()), dy: (Math.random() - 0.5) * 3, dz: (Math.random() - 0.5) * 1.5, ph: Math.random() * 6, y, z })) };
    }
    if (!flock) return;
    const age = t - flock.t0, span = 70;
    const xs = flock.dir > 0 ? -60 : 35;
    let alive = false;
    bctx.save();
    bctx.globalAlpha = alpha;
    bctx.fillStyle = "rgba(35,35,38,0.85)";
    for (const b of flock.birds) {
      const bx = xs + flock.dir * (age * 7 + b.dx);
      if (Math.abs(bx - xs) > span) continue;
      alive = true;
      const p = project(bx, b.y + b.dy, b.z + b.dz + Math.sin(age * 0.8 + b.ph) * 0.3, yaw);
      if (!p) continue;
      const s = (birdsCv.height / 2) / tanV * 0.32 / p.f;
      const flap = Math.sin(age * 11 + b.ph);
      bctx.save();
      bctx.translate(p.x, p.y);
      bctx.scale(flock.dir, 1);
      bctx.beginPath();
      bctx.moveTo(-s, -flap * s * 0.7);
      bctx.quadraticCurveTo(-s * 0.4, -s * 0.15 - flap * s * 0.2, 0, 0);
      bctx.quadraticCurveTo(s * 0.4, -s * 0.15 - flap * s * 0.2, s, -flap * s * 0.7);
      bctx.quadraticCurveTo(s * 0.4, s * 0.05, 0, s * 0.18);
      bctx.quadraticCurveTo(-s * 0.4, s * 0.05, -s, -flap * s * 0.7);
      bctx.fill();
      bctx.beginPath();
      bctx.ellipse(s * 0.12, s * 0.06, s * 0.34, s * 0.11, 0, 0, Math.PI * 2);
      bctx.fill();
      bctx.restore();
    }
    bctx.restore();
    if (!alive) { flock = null; nextFlock = t + 10 + Math.random() * 12; }
  }

  const RAIN_LAYERS = [
    { n: 40, r0: 1.5, r1: 3, v: 9, len: 0.22, w: 1.6, a: 0.12, top: 4.5 },
    { n: 75, r0: 4, r1: 8, v: 7.5, len: 0.16, w: 1.1, a: 0.24, top: 7 },
    { n: 150, r0: 9, r1: 20, v: 6, len: 0.12, w: 0.8, a: 0.32, top: 9 },
  ];
  const RAIN_DRIFT = 1.2, AZ = 75 * Math.PI / 180;
  function respawn(L, s, z) {
    const az = (Math.random() * 2 - 1) * AZ, r = L.r0 + Math.random() * (L.r1 - L.r0);
    s.x = CAM[0] + r * Math.sin(az); s.y = CAM[1] + r * Math.cos(az); s.z = z;
  }
  RAIN_LAYERS.forEach(L => { L.s = Array.from({ length: L.n }, () => { const s = {}; respawn(L, s, Math.random() * L.top); return s; }); });

  const DRIP_G = 9.8;
  const drips = [[-0.67, -2.37, 3.0], [-0.26, -2.8, 2.75], [0.03, -2.42, 3.35], [0.41, -3.0, 3.2], [1.29, -2.79, 3.78]].map(([x, y, z0], i) => ({
    x, y, z0, gz: (x >= -0.68 && x <= 0.68 && y >= -2.6 && y <= -2.14) ? 0.45 : 0, fall: false, next: 0.6 + i * 0.7 + Math.random() * 1.5, t0: 0 }));
  const splashes = [];

  function rainColor(night) {
    const k = night;
    return [Math.round(150 - 20 * k), Math.round(172 - 27 * k), Math.round(160 - 5 * k)];
  }

  function stepRain(t, dt, yaw, rain, night) {
    const c = rainColor(night), dim = 1 - 0.55 * night;
    const dropDim = dim * (1 - 0.38 * night);
    const rgba = a => `rgba(${c[0]},${c[1]},${c[2]},${a.toFixed(3)})`;
    bctx.lineCap = "round";
    if (rain > 0.01) {
      for (const L of RAIN_LAYERS) {
        const vx = RAIN_DRIFT, vz = -L.v, vl = Math.hypot(vx, vz);
        const cnt = Math.ceil(L.n * rain);
        bctx.beginPath();
        for (let i = 0; i < L.n; i++) {
          const s = L.s[i];
          s.z += vz * dt; s.x += vx * dt;
          if (s.z < 0) respawn(L, s, L.top * (0.9 + Math.random() * 0.1));
          if (i >= cnt) continue;
          const h = project(s.x, s.y, s.z, yaw);
          if (!h) continue;
          const tl = project(s.x - vx / vl * L.len, s.y, s.z - vz / vl * L.len, yaw);
          if (!tl) continue;
          if (h.x < -40 || h.x > birdsCv.width + 40) continue;
          bctx.moveTo(tl.x, tl.y); bctx.lineTo(h.x, h.y);
        }
        bctx.strokeStyle = rgba(L.a * dim * Math.min(1, rain * 1.2));
        bctx.lineWidth = L.w * dpr;
        bctx.stroke();
      }
    }
    for (const d of drips) {
      if (!d.fall) {
        if (t >= d.next) {
          if (rain > 0.3) { d.fall = true; d.t0 = t; }
          else d.next = t + 0.5 + Math.random() * 2;
        }
        continue;
      }
      const tau = t - d.t0, z = d.z0 - 0.5 * DRIP_G * tau * tau;
      if (z <= d.gz) {
        d.fall = false; d.next = t + 1.5 + Math.random() * 3.5;
        const n = 2 + Math.floor(Math.random() * 2);
        for (let i = 0; i < n; i++) {
          const a = Math.random() * Math.PI * 2, sp = 0.25 + Math.random() * 0.35;
          splashes.push({ x: d.x, y: d.y, z: d.gz + 0.01, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, vz: 0.8 + Math.random() * 0.6, age: 0, gz: d.gz, r: 1 + Math.random() * 0.6 });
        }
        continue;
      }
      const v = DRIP_G * tau, len = 0.02 + v * 0.006;
      const h = project(d.x, d.y, z, yaw), tl = project(d.x, d.y, z + len, yaw);
      if (!h || !tl) continue;
      bctx.strokeStyle = rgba(0.6 * dropDim);
      bctx.lineWidth = 1.6 * dpr;
      bctx.beginPath(); bctx.moveTo(tl.x, tl.y); bctx.lineTo(h.x, h.y); bctx.stroke();
    }
    for (let i = splashes.length - 1; i >= 0; i--) {
      const s = splashes[i];
      s.age += dt; s.vz -= DRIP_G * dt;
      s.x += s.vx * dt; s.y += s.vy * dt; s.z += s.vz * dt;
      if (s.age > 0.25 || s.z < s.gz) { splashes.splice(i, 1); continue; }
      const p = project(s.x, s.y, s.z, yaw);
      if (!p) continue;
      bctx.fillStyle = rgba(0.75 * dropDim * (1 - s.age / 0.25));
      bctx.beginPath(); bctx.arc(p.x, p.y, s.r * dpr, 0, Math.PI * 2); bctx.fill();
    }
  }

  async function start() {
    const label = document.querySelector("#loading div");
    if (!gl) { label.textContent = "這個瀏覽器不支援 WebGL2"; return; }
    const total = PRIORITY.reduce((s, f) => s + f.size, 0);
    const got = PRIORITY.map(() => 0);
    const show = () => {
      const p = Math.min(99, Math.round(got.reduce((a, b) => a + b, 0) / total * 100));
      bar.style.width = p + "%"; pct.textContent = p + "%";
    };
    const bmps = await Promise.all(PRIORITY.map((f, i) => fetchBitmap(f.url, (n, len) => {
      if (len) f.size = len;
      got[i] += n; show();
    })));
    const missing = PRIORITY.filter((f, i) => !bmps[i] && !f.optional);
    if (missing.length) {
      label.textContent = "載入失敗，請用網頁伺服器開啟（node server.js）";
      console.error("載入失敗：" + missing.map(f => f.url).join(", "));
      return;
    }
    bar.style.width = "100%"; pct.textContent = "100%";
    const bm = Object.fromEntries(PRIORITY.map((f, i) => [f.id, bmps[i]]));

    const prog = program();
    gl.useProgram(prog);
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, "p");
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);

    const staticTex = [[3, makeTex(bm.water, false)], [4, makeTex(bm.duck, false)], [5, makeTex(bm.foliage, false)]];
    for (const [u, t] of staticTex) { gl.activeTexture(gl.TEXTURE0 + u); gl.bindTexture(gl.TEXTURE_2D, t); }

    const panos = {};
    const fromBitmap = (key, b) => { panos[key] = { ready: true, res: { key, tex: makeTex(b, true), clean: null } }; panos[key].promise = Promise.resolve(panos[key].res); };
    fromBitmap("day_overcast", bm.day_overcast);
    fromBitmap("night_sunny", bm.night_sunny);
    const loadClean = res => res.clean || res.cleanTried ? Promise.resolve() :
      (res.cleanTried = true, fetchBitmap(`images/clean_${res.key}.webp`).then(b => { if (b) res.clean = makeTex(b, true); }));
    function panoEntry(key) {
      if (panos[key]) return panos[key];
      const e = panos[key] = { ready: false, res: null };
      e.promise = fetchBitmap(`images/pano_${key}.webp`).then(b => {
        if (b) { e.res = { key, tex: makeTex(b, true), clean: null }; e.ready = true; return e.res; }
        const fb = FALLBACK[key.split("_")[0]];
        return panoEntry(fb).promise.then(r => { e.res = r; e.ready = true; return r; });
      });
      return e;
    }
    (async () => {
      await loadClean(panos.day_overcast.res);
      await loadClean(panos.night_sunny.res);
      for (const key of BACKGROUND) {
        await loadClean(await panoEntry(key).promise);
        await new Promise(r => setTimeout(r, 400));
      }
    })();

    const U = n => gl.getUniformLocation(prog, n);
    gl.uniform1i(U("uP0"), 0); gl.uniform1i(U("uP1"), 1); gl.uniform1i(U("uP2"), 2);
    gl.uniform1i(U("uMask"), 3); gl.uniform1i(U("uDuck"), 4); gl.uniform1i(U("uFol"), 5);
    gl.uniform1i(U("uC0"), 8); gl.uniform1i(U("uC1"), 9); gl.uniform1i(U("uC2"), 10);
    const uTanH = U("uTanH"), uTanV = U("uTanV"), uYaw = U("uYaw"), uPitch = U("uPitch"), uTime = U("uTime"),
          uNight = U("uNight"), uRain = U("uRain"), uPx = U("uPx"), uW = U("uW"),
          uN = U("uN"), uDuckP = U("uDuckP"), uRip = U("uRip");
    resize();
    addEventListener("resize", resize);

    const slots = [{ res: panos.day_overcast.res, w: 1 }, { res: null, w: 0 }, { res: null, w: 0 }];
    let targetSlot = 0;
    function setTarget(res) {
      let i = slots.findIndex(s => s.res === res);
      if (i < 0) {
        const free = slots.map((s, k) => k).filter(k => k !== targetSlot);
        i = free.reduce((a, b) => (slots[b].w < slots[a].w ? b : a));
        slots[i].res = res;
      }
      targetSlot = i;
    }

    let yaw = 0, yawVel = 0, target = 0;
    let nightV = 0, rainV = 0, birdA = 1;
    const cur = { night: false, weather: "overcast" };
    const want = { night: false, weather: "overcast" };
    const ui = document.getElementById("ui"), sw = document.getElementById("tgNight"), seg = document.getElementById("seg");
    const swLabel = sw.querySelector(".lbl");
    let reqId = 0;
    function request() {
      const id = ++reqId, w = { ...want };
      const e = panoEntry(`${w.night ? "night" : "day"}_${w.weather}`);
      ui.classList.toggle("busy", !e.ready);
      e.promise.then(res => {
        if (id !== reqId) return;
        ui.classList.remove("busy");
        if (!res) return;
        setTarget(res);
        cur.night = w.night; cur.weather = w.weather;
      });
    }
    sw.addEventListener("click", () => {
      want.night = !want.night;
      sw.setAttribute("aria-checked", String(want.night));
      swLabel.textContent = want.night ? "夜晚" : "白天";
      document.body.classList.toggle("night", want.night);
      request();
    });
    seg.addEventListener("click", e => {
      const b = e.target.closest("button[data-w]");
      if (!b || b.dataset.w === want.weather) return;
      want.weather = b.dataset.w;
      for (const x of seg.querySelectorAll("button")) x.setAttribute("aria-checked", String(x === b));
      request();
    });
    ui.addEventListener("touchstart", e => e.stopPropagation(), { passive: true });

    const DEG = Math.PI / 180;
    const cfgRange = document.getElementById("cfgRange"), cfgSpeed = document.getElementById("cfgSpeed");
    const cfgRangeV = document.getElementById("cfgRangeV"), cfgSpeedV = document.getElementById("cfgSpeedV");
    const tgCfg = document.getElementById("tgCfg"), cfgBox = document.getElementById("cfg");
    let turnDeg = 15, speedDeg = 12;
    try {
      const s = JSON.parse(localStorage.getItem("pg_turn") || "{}");
      if (s.range >= 5) turnDeg = s.range;
      if (s.speed >= 4) speedDeg = s.speed;
    } catch (e) {}
    const lim = () => Math.min(turnDeg * DEG, yawMax);
    function showCfg() {
      cfgRange.value = turnDeg; cfgSpeed.value = speedDeg;
      cfgRangeV.textContent = `±${Math.round(Math.min(turnDeg, yawMax / DEG))}°`;
      cfgSpeedV.textContent = `${speedDeg}°/秒`;
    }
    window.syncRangeMax = () => { cfgRange.max = Math.max(5, Math.floor(yawMax / DEG)); showCfg(); };
    syncRangeMax();
    function saveCfg() {
      turnDeg = +cfgRange.value; speedDeg = +cfgSpeed.value; showCfg();
      try { localStorage.setItem("pg_turn", JSON.stringify({ range: turnDeg, speed: speedDeg })); } catch (e) {}
    }
    cfgRange.addEventListener("input", saveCfg);
    cfgSpeed.addEventListener("input", saveCfg);
    tgCfg.addEventListener("click", () => {
      const open = !cfgBox.classList.contains("open");
      cfgBox.classList.toggle("open", open);
      tgCfg.setAttribute("aria-expanded", String(open));
    });

    const moved = () => document.body.classList.add("moved");
    addEventListener("mousemove", e => { if (e.target instanceof Node && ui.contains(e.target)) return; target = (e.clientX / innerWidth * 2 - 1) * lim(); moved(); });
    let drag = null;
    addEventListener("touchstart", e => { drag = { x: e.touches[0].clientX, yaw: target }; }, { passive: true });
    addEventListener("touchmove", e => {
      if (!drag) return;
      target = Math.max(-lim(), Math.min(lim(), drag.yaw - (e.touches[0].clientX - drag.x) / innerWidth * 2 * tanH * 0.9));
      moved();
    }, { passive: true });
    addEventListener("touchend", () => { drag = null; });
    addEventListener("keydown", e => {
      if (e.key === "ArrowLeft") { target = Math.max(-lim(), target - 0.1); moved(); }
      if (e.key === "ArrowRight") { target = Math.min(lim(), target + 0.1); moved(); }
    });

    const dp = new Float32Array(16), rp = new Float32Array(16);
    let last = performance.now();
    const t0 = last;
    function frame(now) {
      const dt = Math.min(0.1, (now - last) / 1000); last = now;
      const t = (now - t0) / 1000;
      target = Math.max(-lim(), Math.min(lim(), target));
      const w = 1.0, k = w * dt, ex = 1 / (1 + k + 0.48 * k * k + 0.235 * k * k * k);
      const prevYaw = yaw;
      const ch = yaw - target, tmp = (yawVel + w * ch) * dt;
      yawVel = (yawVel - w * tmp) * ex;
      yaw = target + (ch + tmp) * ex;
      const vMax = speedDeg * DEG;
      if (Math.abs(yawVel) > vMax) { yaw = prevYaw + Math.sign(yawVel) * vMax * dt; yawVel = Math.sign(yawVel) * vMax; }

      const sp = dt / FADE_SEC;
      const approach = (v, tg) => v + Math.max(-sp, Math.min(sp, tg - v));
      const birdOk = !cur.night && cur.weather !== "rainy";
      nightV = approach(nightV, cur.night ? 1 : 0);
      rainV = approach(rainV, cur.weather === "rainy" ? 1 : 0);
      birdA = approach(birdA, birdOk ? 1 : 0);
      slots.forEach((s, i) => { s.w = approach(s.w, i === targetSlot ? 1 : 0); });
      const sum = slots[0].w + slots[1].w + slots[2].w || 1;

      stepDucks(dt, t);
      ducks.forEach((d, i) => {
        const fr = d.dab > 0 ? 3 : (Math.sin(t * 5 + i) > 0 ? 2 : 1);
        dp.set([d.x, d.y, 0, d.dir * fr], i * 4);
        rp.set([d.x, d.y, d.rip, 0], i * 4);
      });
      slots.forEach((s, i) => {
        const r = s.res || slots[0].res;
        gl.activeTexture(gl.TEXTURE0 + i);
        gl.bindTexture(gl.TEXTURE_2D, r.tex);
        gl.activeTexture(gl.TEXTURE8 + i);
        gl.bindTexture(gl.TEXTURE_2D, r.clean || r.tex);
      });
      gl.uniform3f(uW, slots[0].w / sum, slots[1].w / sum, slots[2].w / sum);
      gl.uniform1f(uTanH, tanH); gl.uniform1f(uTanV, tanV); gl.uniform1f(uYaw, yaw); gl.uniform1f(uPitch, PITCH);
      gl.uniform1f(uTime, t); gl.uniform1f(uNight, nightV); gl.uniform1f(uRain, rainV);
      gl.uniform1f(uPx, 2 * tanV / view.height); gl.uniform1i(uN, ducks.length);
      gl.uniform4fv(uDuckP, dp); gl.uniform4fv(uRip, rp);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      bctx.clearRect(0, 0, birdsCv.width, birdsCv.height);
      stepBirds(t, yaw, birdOk, birdA);
      stepRain(t, dt, yaw, rainV, nightV);
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
    document.body.classList.add("ready");
  }
  start();
})();
