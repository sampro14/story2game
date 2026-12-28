// Path-traced stage: HDR-lit renders with depth maps, moved by a real camera in WebGL.
// Same interface as Renderer2D. It is used when a game ships a stage.json next to
// game.json (see art/README.md). Without WebGL 2 the same art is drawn on a plain
// canvas: everything works except the depth effect and the flickering lights.

import { Renderer2D, el } from "./render2d.js";

const VERT = `#version 300 es
in vec2 p; out vec2 uv;
void main() { uv = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }`;

// Each pixel looks up the point the moved camera would see. `d` is inverse depth
// (1 = near), refined in a few steps so near edges slide over far ones.
const FRAG = `#version 300 es
precision highp float;
in vec2 uv; out vec4 o;
uniform sampler2D aImg, aDep, bImg, bDep;
uniform vec2 pan, fit; uniform float zoom, mixAB, t, flicker, grain;
float hash(vec2 q) { return fract(sin(dot(q, vec2(127.1, 311.7))) * 43758.5453); }
float noise(float x) { float i = floor(x), f = fract(x); return mix(hash(vec2(i, 3.)), hash(vec2(i + 1., 3.)), f * f * (3. - 2. * f)); }
vec3 look(sampler2D img, sampler2D dep) {
  vec2 c = (uv - .5) * fit, s = c;
  for (int i = 0; i < 5; i++) {
    float d = texture(dep, vec2(s.x + .5, .5 - s.y)).r;
    s = c / (1.04 + zoom * (.35 + d)) - pan * (d - .30);
  }
  s = clamp(s, -.497, .497);
  vec3 col = texture(img, vec2(s.x + .5, .5 - s.y)).rgb;
  float hot = smoothstep(.86, 1., col.g) * step(col.b, col.r + .02);
  float cell = .5 + .5 * sin(s.x * 61. + sin(s.y * 47.) * 2.); // neighbours differ, without edges
  return col * (1. + flicker * hot * (noise(t * (2. + cell * 5.) + cell * 90.) - .45));
}
void main() {
  vec3 col = look(aImg, aDep);
  if (mixAB > 0.) col = mix(col, look(bImg, bDep), mixAB);
  col += (hash(uv * 913. + fract(t)) - .5) * grain;
  o = vec4(col, 1.);
}`;

// Camera presets: how far in, how high, how much the background softens.
const CAMS = {
  wide: { zoom: 0.0, actor: 0.88, y: 1, soft: 0 },
  two_shot: { zoom: 0.02, actor: 1.0, y: 1, soft: 0.6 },
  closeup: { zoom: 0.09, actor: 1.12, y: 6, soft: 1.6 },
  dolly_in: { zoom: 0.16, actor: 1.1, y: 4, soft: 1, slow: true },
};
// Where each actor stands: [centre %, width %], by how many share the scene.
const MARKS = {
  1: [[50, 104]],
  2: [[24, 98], [77, 98]],
  3: [[17, 84], [84, 84], [51, 80]],
};
const SPRITES = {
  petals: { n: 26, fall: 26, size: [3, 6.5], colors: ["#f59a1b", "#e2571a", "#c81f3a"], petal: true },
  embers: { n: 46, fall: -46, size: [0.8, 2.1], colors: ["#ffb14a", "#ff7a2a"], glow: true },
  dust: { n: 34, fall: 3, size: [0.6, 1.7], colors: ["#ffe6c2"], glow: true, dim: 0.4 },
  fireflies: { n: 18, fall: -4, size: [1.2, 2.4], colors: ["#ffd27a"], glow: true },
};

function program(gl) {
  const make = (type, src) => {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  const p = gl.createProgram();
  gl.attachShader(p, make(gl.VERTEX_SHADER, VERT));
  gl.attachShader(p, make(gl.FRAGMENT_SHADER, FRAG));
  gl.linkProgram(p);
  gl.useProgram(p);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(p, "p");
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const names = ["aImg", "aDep", "bImg", "bDep", "pan", "fit", "zoom", "mixAB", "t", "flicker", "grain"];
  return Object.fromEntries(names.map((n) => [n, gl.getUniformLocation(p, n)]));
}

export class Renderer3D extends Renderer2D {
  constructor(root, options) {
    super(root, options);
    this.art = options.stage;
    this.still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.stage.classList.add("stage3d");
    this.canvas = el("canvas", "world");
    this.fx = el("canvas", "particles");
    this.bg.replaceWith(this.canvas);
    this.camera.insertBefore(this.fx, this.cast); // behind the actors, never across a face
    this.gl = this.canvas.getContext("webgl2", { antialias: false, alpha: false });
    if (this.gl) this.u = program(this.gl);
    else this.flat = this.canvas.getContext("2d");
    this.images = new Map();
    this.textures = new Map();
    this.cur = this.next = null;
    this.mix = 0;
    this.now = { zoom: 0, actor: 0.88, y: 1, soft: 0, px: 0, py: 0 };
    this.aim = { ...CAMS.wide };
    this.look = { x: 0, y: 0 };
    this.stage.addEventListener("pointermove", (e) => {
      const r = this.stage.getBoundingClientRect();
      this.look = { x: (e.clientX - r.left) / r.width - 0.5, y: (e.clientY - r.top) / r.height - 0.5 };
    });
    this.last = performance.now();
    this.blinkAt = this.last + 2500;
    this.showWorld(this.art.opening ?? this.game.scenes[0].bg);
    requestAnimationFrame((t) => this.frame(t));
  }

  image(file) {
    if (!this.images.has(file)) {
      const img = new Image();
      img.src = this.asset(file);
      this.images.set(file, img.decode().then(() => img));
    }
    return this.images.get(file);
  }

  async texture(file) {
    if (this.textures.has(file)) return this.textures.get(file);
    const img = await this.image(file);
    if (this.flat) return img;
    const gl = this.gl;
    const tex = gl.createTexture();
    gl.activeTexture(gl.TEXTURE4);
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
    for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR);
    this.textures.set(file, tex);
    return tex;
  }

  async showWorld(id) {
    const w = this.art.worlds[id];
    if (!w || this.worldId === id) return;
    this.worldId = id;
    const [img, dep] = await Promise.all([this.texture(w.file), this.flat ? null : this.texture(w.depth)]);
    if (this.worldId !== id) return;
    const world = { ...w, img, dep };
    if (!this.cur) this.cur = world;
    else {
      if (this.next) this.cur = this.next;
      this.next = world;
      this.mix = 0.0001;
    }
    this.seed(w.particles);
  }

  setScene(scene) {
    this.scene = scene;
    this.hud.querySelector(".place").textContent = scene.place;
    this.light = this.art.worlds[scene.bg]?.light ?? "warm";
    this.showWorld(scene.bg);
    this.cast.innerHTML = "";
    const ids = scene.cast ?? [];
    ids.forEach((id, i) => {
      const [x, w] = (MARKS[ids.length] ?? MARKS[3])[i] ?? [50, 80];
      const slot = el("div", "actor entering");
      slot.dataset.char = id;
      slot.style.left = `${x}%`;
      slot.style.width = `${w}%`;
      slot.style.setProperty("--breath", `${3.6 + i * 0.7}s`);
      slot.append(el("div", "faces"));
      this.cast.append(slot);
      this.drawPortrait(id, "neutral");
      requestAnimationFrame(() => requestAnimationFrame(() => slot.classList.remove("entering")));
    });
    this.setCam("wide");
    this.preload(scene);
  }

  face(id, emotion) {
    const c = this.art.cast;
    return c[`${id}:${emotion}:${this.light}`] ?? c[`${id}:neutral:${this.light}`]
      ?? c[`${id}:${emotion}:warm`] ?? c[`${id}:neutral:warm`];
  }

  // Fetch this scene's other faces and the next location before they are needed.
  preload(scene) {
    const beats = [...scene.beats, ...(scene.choices ?? []).flatMap((c) => c.reply ?? [])];
    for (const b of beats) {
      const f = b.emotion && this.face(b.s, b.emotion);
      if (f) this.image(f.file).catch(() => {});
    }
    const next = this.game.scenes[this.game.scenes.indexOf(scene) + 1];
    const w = next && this.art.worlds[next.bg];
    if (w) for (const f of [w.file, w.depth]) this.image(f).catch(() => {});
  }

  drawPortrait(id, emotion) {
    const box = this.cast.querySelector(`[data-char="${id}"] .faces`);
    const f = box && this.face(id, emotion);
    if (!f || box.dataset.file === f.file) return;
    box.dataset.file = f.file;
    this.image(f.file).then((loaded) => {
      if (box.dataset.file !== f.file) return;
      const face = el("div", "face");
      const img = loaded.cloneNode();
      img.alt = this.names[id] ?? id;
      face.append(img);
      if (f.blink) {
        const lid = el("img", "lid");
        lid.alt = "";
        lid.src = this.asset(f.blink.file);
        const [x, y, w] = f.blink.at;
        Object.assign(lid.style, { left: `${x * 100}%`, top: `${y * 100}%`, width: `${w * 100}%` });
        face.append(lid);
      }
      const old = [...box.children];
      box.append(face);
      setTimeout(() => old.forEach((n) => n.remove()), 420);
    }).catch(() => {});
  }

  setCam(cam) {
    this.aim = { ...(CAMS[cam] ?? CAMS.wide) };
    this.cast.dataset.cam = cam || "wide";
  }

  showBeat(beat) {
    const speaking = !!this.names[beat.s] && !!this.cast.querySelector(`[data-char="${beat.s}"]`);
    this.cast.classList.toggle("listening", !speaking);
    return super.showBeat(beat);
  }

  seed(kinds) {
    this.sprites = this.still ? [] : (kinds ?? []).flatMap((kind) => {
      const k = SPRITES[kind];
      return Array.from({ length: k.n }, () => ({
        k, x: Math.random(), y: Math.random(), z: 0.4 + Math.random() * 0.9, a: Math.random() * 6.3,
        s: k.size[0] + Math.random() * (k.size[1] - k.size[0]), c: k.colors[Math.floor(Math.random() * k.colors.length)],
      }));
    });
  }

  resize() {
    const r = this.stage.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(r.width * dpr);
    const h = Math.round(r.height * dpr);
    if (!w || (this.canvas.width === w && this.canvas.height === h)) return;
    for (const c of [this.canvas, this.fx]) Object.assign(c, { width: w, height: h });
    this.gl?.viewport(0, 0, w, h);
    const a = w / h / (9 / 16);
    this.fit = a > 1 ? [1, 1 / a] : [a, 1];
    this.dpr = dpr;
  }

  frame(time) {
    if (!this.stage.isConnected) return;
    const dt = Math.min(0.05, (time - this.last) / 1000);
    this.last = time;
    this.resize();
    const t = time / 1000;
    const n = this.now;
    const k = 1 - Math.exp(-dt * (this.aim.slow ? 0.55 : 2.6));
    for (const key of ["zoom", "actor", "y", "soft"]) n[key] += (this.aim[key] - n[key]) * k;
    const drift = this.still ? 0 : 1;
    const tx = (Math.sin(t * 0.23) * 0.35 + this.look.x * 0.9) * drift;
    const ty = (Math.cos(t * 0.19) * 0.25 + this.look.y * 0.5) * drift;
    n.px += (tx - n.px) * Math.min(1, dt * 3);
    n.py += (ty - n.py) * Math.min(1, dt * 3);
    if (this.cur) this.draw(t, dt);
    this.canvas.style.filter = n.soft > 0.15 ? `blur(${n.soft.toFixed(2)}px)` : "";
    this.cast.style.transform = `translate(${(-n.px * 2.6).toFixed(3)}%, ${(n.y - n.py * 0.8).toFixed(3)}%) scale(${n.actor.toFixed(4)})`;
    this.drawSprites(dt, t);
    if (time > this.blinkAt) this.blink(time);
    requestAnimationFrame((x) => this.frame(x));
  }

  draw(t, dt) {
    const { gl, u, now: n } = this;
    if (this.next) {
      this.mix = Math.min(1, this.mix + dt / 0.9);
      if (this.mix >= 1) {
        this.cur = this.next;
        this.next = null;
        this.mix = 0;
      }
    }
    const b = this.next ?? this.cur;
    if (this.flat) {
      this.drawFlat(this.cur.img, 1);
      if (this.next) this.drawFlat(b.img, this.mix);
      return;
    }
    [this.cur.img, this.cur.dep, b.img, b.dep].forEach((tex, i) => {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, tex);
    });
    ["aImg", "aDep", "bImg", "bDep"].forEach((name, i) => gl.uniform1i(u[name], i));
    gl.uniform2f(u.pan, n.px * 0.055, -n.py * 0.03);
    gl.uniform2f(u.fit, ...this.fit);
    gl.uniform1f(u.zoom, n.zoom);
    gl.uniform1f(u.mixAB, this.mix * this.mix * (3 - 2 * this.mix));
    gl.uniform1f(u.t, t % 1000);
    gl.uniform1f(u.flicker, this.still ? 0 : (b.flicker ?? 0.25));
    gl.uniform1f(u.grain, 0.022);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  drawFlat(img, alpha) {
    const { width: w, height: h } = this.canvas;
    const n = this.now;
    const s = Math.max(w / img.naturalWidth, h / img.naturalHeight) * (1.05 + n.zoom * 0.8);
    const [iw, ih] = [img.naturalWidth * s, img.naturalHeight * s];
    this.flat.globalAlpha = alpha;
    this.flat.drawImage(img, (w - iw) / 2 + n.px * w * 0.02, (h - ih) / 2 + n.py * h * 0.01, iw, ih);
  }

  drawSprites(dt, t) {
    const c = this.fx.getContext("2d");
    const { width: w, height: h } = this.fx;
    c.clearRect(0, 0, w, h);
    for (const s of this.sprites ?? []) {
      s.y += (s.k.fall * s.z * dt) / 640;
      s.x += Math.sin(t * 0.7 + s.a) * 0.018 * dt * s.z;
      if (s.y > 1.05) s.y = -0.05;
      if (s.y < -0.05) s.y = 1.05;
      const r = s.s * s.z * this.dpr * (h / this.dpr / 760);
      const x = (((s.x - this.now.px * 0.05 * s.z) % 1) + 1) % 1 * w;
      c.save();
      c.translate(x, s.y * h);
      c.fillStyle = s.c;
      if (s.k.petal) {
        c.rotate(s.a + t * 0.8 * s.z);
        c.scale(1, 0.35 + 0.65 * Math.abs(Math.sin(t * 1.3 + s.a)));
        c.globalAlpha = 0.85;
        c.beginPath();
        c.ellipse(0, 0, r * 1.5, r, 0, 0, 7);
        c.fill();
      } else {
        const pulse = 0.55 + 0.45 * Math.sin(t * 2.1 * s.z + s.a * 3);
        c.globalCompositeOperation = "lighter";
        for (const [rr, a] of [[r * 3.2, 0.16], [r, 0.85]]) {
          c.globalAlpha = a * pulse * (s.k.dim ?? 1);
          c.beginPath();
          c.arc(0, 0, rr, 0, 7);
          c.fill();
        }
      }
      c.restore();
    }
  }

  blink(time) {
    const actors = [...this.cast.children];
    const one = actors[Math.floor(Math.random() * actors.length)];
    one?.classList.add("blink");
    setTimeout(() => one?.classList.remove("blink"), 130);
    this.blinkAt = time + (1800 + Math.random() * 3400) / Math.max(1, actors.length);
  }
}
