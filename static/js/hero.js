/* RentRideNow interactive fleet carousel hero */
(function () {
  "use strict";

  var hero = document.getElementById("hero-carousel");
  var dataEl = document.getElementById("hero-data");
  if (!hero || !dataEl || typeof window.HeroMath === "undefined") return;

  var slides = [];
  try {
    slides = JSON.parse(dataEl.textContent || "[]");
  } catch (_e) {
    return;
  }
  if (!slides.length) return;

  var M = window.HeroMath;
  var staticBase = window.HERO_STATIC_BASE || "/static/";
  var MOVE_MS = 1400;
  var AUTOPLAY_MS = 2000;
  var FIRST_WAIT_MS = 1000;
  var FLICK_SPEED = 0.45;
  var TRAIL_MS = 90;
  var LETTERS = [
    { ch: "R", left: 22.5 },
    { ch: "I", left: 212.3 },
    { ch: "D", left: 292.1 },
    { ch: "E", left: 490.3 },
    { ch: "N", left: 710.8 },
    { ch: "O", left: 903.1 },
    { ch: "W", left: 1109.0 }
  ];
  var LETTER_SX = 1.0123644321303233;

  var canvas = hero.querySelector(".hero-canvas");
  var dragEl = hero.querySelector(".hero-drag");
  var wordSvg = hero.querySelector(".hero-word");
  var titleEl = hero.querySelector(".hero-title");
  var navEl = hero.querySelector(".hero-nav");
  var arrowsWrap = hero.querySelector(".hero-arrows");
  var prevBtn = hero.querySelector(".hero-arrow--prev");
  var nextBtn = hero.querySelector(".hero-arrow--next");
  var panel = hero.querySelector(".hero-panel");
  var panelBody = hero.querySelector(".hero-panel-body");
  var liveEl = document.getElementById("hero-live");

  var menuBtn = hero.querySelector(".hero-menu-btn");
  var menuEl = document.getElementById("hero-menu");

  var hpTitle = document.getElementById("hp-title");
  var hpBook = document.getElementById("hp-book");
  var hpPrice = document.getElementById("hp-price");
  var hpFuel = document.getElementById("hp-fuel");
  var hpGear = document.getElementById("hp-gear");
  var hpSeats = document.getElementById("hp-seats");
  var hpKm = document.getElementById("hp-km");
  var hpRating = document.getElementById("hp-rating");

  var reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (window.matchMedia) {
    var rmQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (rmQuery.addEventListener) {
      rmQuery.addEventListener("change", function (e) {
        reducedMotion = e.matches;
        if (reducedMotion) clearAutoplay();
        else if (settled) scheduleAutoplay(AUTOPLAY_MS);
      });
    }
  }

  // ---------------------------------------------------------------- colour helpers
  function hexToRgb(hex) {
    var clean = String(hex || "#2b2e33").replace("#", "");
    if (clean.length === 3) {
      clean = clean[0] + clean[0] + clean[1] + clean[1] + clean[2] + clean[2];
    }
    if (!/^[0-9a-fA-F]{6}$/.test(clean)) return [43, 46, 51];
    return [
      parseInt(clean.slice(0, 2), 16),
      parseInt(clean.slice(2, 4), 16),
      parseInt(clean.slice(4, 6), 16)
    ];
  }

  function pageColour(rgb) {
    function lum(c) {
      var f = function (v) {
        var s = v / 255;
        return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
      };
      return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
    }
    var k = 1;
    while (lum([rgb[0] * k, rgb[1] * k, rgb[2] * k]) > 0.09 && k > 0) {
      k -= 0.02;
    }
    return [Math.round(rgb[0] * k), Math.round(rgb[1] * k), Math.round(rgb[2] * k)];
  }

  var pageColours = slides.map(function (s) {
    return s.hero_colour ? hexToRgb(s.hero_colour) : pageColour(hexToRgb(s.colour));
  });

  // ---------------------------------------------------------------- SVG word builder
  function buildWordLetters() {
    if (!wordSvg) return;
    var probe = document.createElement("canvas");
    var pctx = probe.getContext("2d");
    var ns = "http://www.w3.org/2000/svg";
    var frag = document.createDocumentFragment();
    if (pctx) pctx.font = "800 275.7px Manrope, sans-serif";

    for (var i = 0; i < LETTERS.length; i++) {
      var item = LETTERS[i];
      var inkLeft = 0;
      if (pctx) {
        var m = pctx.measureText(item.ch);
        if (typeof m.actualBoundingBoxLeft === "number") {
          inkLeft = -m.actualBoundingBoxLeft;
        }
      }
      var tx = item.left - inkLeft * LETTER_SX;
      var t = document.createElementNS(ns, "text");
      t.setAttribute("x", "0");
      t.setAttribute("y", "0");
      t.setAttribute("font-family", "Manrope, sans-serif");
      t.setAttribute("font-weight", "800");
      t.setAttribute("font-size", "275.7");
      t.setAttribute("fill", "#ffffff");
      t.setAttribute("transform", "translate(" + tx.toFixed(2) + ", 198.5) scale(" + LETTER_SX + ", 1)");
      t.textContent = item.ch;
      frag.appendChild(t);
    }
    wordSvg.textContent = "";
    wordSvg.appendChild(frag);
  }

  // ---------------------------------------------------------------- texture builder
  function loadImage(src) {
    return new Promise(function (resolve, reject) {
      var img = new Image();
      img.decoding = "async";
      img.onload = function () {
        if (img.decode) {
          img.decode().then(function () { resolve(img); }, function () { resolve(img); });
        } else {
          resolve(img);
        }
      };
      img.onerror = reject;
      img.src = src;
    });
  }

  function paintShadow(ctx, cx, cy, rx, ry, alpha) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(rx, ry);
    var g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, "rgba(10,7,10," + alpha + ")");
    g.addColorStop(0.45, "rgba(10,7,10," + (alpha * 0.55).toFixed(4) + ")");
    g.addColorStop(1, "rgba(10,7,10,0)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(0, 0, 1, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function alphaBBox(ctx, w, h) {
    var data = ctx.getImageData(0, 0, w, h).data;
    var minX = w, minY = h, maxX = -1, maxY = -1;
    for (var y = 0; y < h; y++) {
      var row = y * w * 4;
      for (var x = 0; x < w; x++) {
        if (data[row + x * 4 + 3] > 8) {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      }
    }
    if (maxX < minX) return [0, 0, w, h];
    return [minX, minY, maxX + 1, maxY + 1];
  }

  function buildSlideTexture(slide, img) {
    var tex = document.createElement("canvas");
    tex.width = 2048;
    tex.height = 1024;
    var tctx = tex.getContext("2d");

    var isSvg = /\.svg(?:$|\?)/i.test(slide.hero_image || "");
    var vehCanvas = document.createElement("canvas");
    var drawX, drawY, drawW, drawH;

    if (isSvg) {
      var scale = slide.vtype === "Car" ? 4.4 : 6.0;
      var rw = Math.round(400 * scale);
      var rh = Math.round(240 * scale);
      vehCanvas.width = rw;
      vehCanvas.height = rh;
      var vctx = vehCanvas.getContext("2d");
      vctx.drawImage(img, 0, 0, rw, rh);
      drawX = Math.round(1024 - 200 * scale);
      drawY = Math.round(960 - 198 * scale);
      drawW = rw;
      drawH = rh;
    } else {
      var nw = img.naturalWidth || img.width || 1200;
      var nh = img.naturalHeight || img.height || 600;
      var probe = document.createElement("canvas");
      probe.width = nw;
      probe.height = nh;
      var pctx = probe.getContext("2d");
      pctx.drawImage(img, 0, 0, nw, nh);
      var pbb = alphaBBox(pctx, nw, nh);
      var cropW = Math.max(1, pbb[2] - pbb[0]);
      var cropH = Math.max(1, pbb[3] - pbb[1]);
      var targetW = slide.vtype === "Car" ? 1632 : 1500;
      var s = Math.min(targetW / cropW, 820 / cropH);
      drawW = Math.round(cropW * s);
      drawH = Math.round(cropH * s);
      vehCanvas.width = drawW;
      vehCanvas.height = drawH;
      var vctx2 = vehCanvas.getContext("2d");
      vctx2.drawImage(probe, pbb[0], pbb[1], cropW, cropH, 0, 0, drawW, drawH);
      drawX = Math.round(1024 - drawW / 2);
      drawY = 960 - drawH;
    }

    // Measure bbox of the rasterised vehicle in texture coordinates
    var bb = alphaBBox(vehCanvas.getContext("2d"), vehCanvas.width, vehCanvas.height);
    var bl = bb[0] + drawX;
    var br = bb[2] + drawX;
    var bw = Math.max(1, br - bl);

    paintShadow(tctx, 1024, 954, 1010, 58, 0.30);
    paintShadow(tctx, 1024, 956, 720, 34, 0.26);
    paintShadow(tctx, bl + 0.158 * bw, 957, 300, 26, 0.85);
    paintShadow(tctx, bl + 0.843 * bw, 957, 300, 26, 0.85);

    tctx.drawImage(vehCanvas, drawX, drawY, drawW, drawH);
    return tex;
  }

  // ---------------------------------------------------------------- WebGL & 2D renderers
  var gl = null;
  var glProg = null;
  var glPosBuf = null;
  var glUvBuf = null;
  var glTexs = [];
  var glLocs = {};
  var ctx2d = null;
  var use2d = false;
  var contextLost = false;
  var textures = [];

  var VS_SRC = [
    "attribute vec2 a_pos;",
    "attribute vec2 a_uv;",
    "uniform vec2 u_res;",
    "varying vec2 v_uv;",
    "void main() {",
    "  vec2 clip = (a_pos / u_res) * 2.0 - 1.0;",
    "  gl_Position = vec4(clip.x, -clip.y, 0.0, 1.0);",
    "  v_uv = a_uv;",
    "}"
  ].join("\n");

  var FS_SRC = [
    "precision mediump float;",
    "uniform sampler2D u_tex;",
    "uniform float u_sigma;",
    "uniform vec2 u_radius;",
    "uniform float u_bias;",
    "varying vec2 v_uv;",
    "vec4 sampleSafe(vec2 uv, float bias) {",
    "  if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) return vec4(0.0);",
    "  return texture2D(u_tex, uv, bias);",
    "}",
    "void main() {",
    "  if (u_sigma <= 0.06) {",
    "    gl_FragColor = sampleSafe(v_uv, -0.35);",
    "    return;",
    "  }",
    "  vec4 sum = vec4(0.0);",
    "  float wsum = 0.0;",
    "  for (int i = 0; i < 28; i++) {",
    "    float f = float(i) + 0.5;",
    "    float r = sqrt(f / 28.0);",
    "    float ang = f * 2.399963;",
    "    float w = exp(-2.0 * r * r);",
    "    vec2 off = vec2(cos(ang), sin(ang)) * r * u_radius;",
    "    sum += sampleSafe(v_uv + off, u_bias) * w;",
    "    wsum += w;",
    "  }",
    "  gl_FragColor = sum / wsum;",
    "}"
  ].join("\n");

  function compileShader(g, type, src) {
    var sh = g.createShader(type);
    g.shaderSource(sh, src);
    g.compileShader(sh);
    if (!g.getShaderParameter(sh, g.COMPILE_STATUS)) {
      g.deleteShader(sh);
      return null;
    }
    return sh;
  }

  function initWebGL() {
    if (!canvas) return false;
    var g = canvas.getContext("webgl", { alpha: true, premultipliedAlpha: true, antialias: false });
    if (!g) return false;

    var vs = compileShader(g, g.VERTEX_SHADER, VS_SRC);
    var fs = compileShader(g, g.FRAGMENT_SHADER, FS_SRC);
    if (!vs || !fs) return false;

    var prog = g.createProgram();
    g.attachShader(prog, vs);
    g.attachShader(prog, fs);
    g.linkProgram(prog);
    if (!g.getProgramParameter(prog, g.LINK_STATUS)) return false;

    gl = g;
    glProg = prog;
    glPosBuf = g.createBuffer();
    glUvBuf = g.createBuffer();
    glLocs = {
      a_pos: g.getAttribLocation(prog, "a_pos"),
      a_uv: g.getAttribLocation(prog, "a_uv"),
      u_res: g.getUniformLocation(prog, "u_res"),
      u_tex: g.getUniformLocation(prog, "u_tex"),
      u_sigma: g.getUniformLocation(prog, "u_sigma"),
      u_radius: g.getUniformLocation(prog, "u_radius"),
      u_bias: g.getUniformLocation(prog, "u_bias")
    };

    g.enable(g.BLEND);
    g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA);
    g.clearColor(0, 0, 0, 0);
    return true;
  }

  function uploadTexturesToGL() {
    if (!gl || !textures.length) return;
    var aniso = gl.getExtension("EXT_texture_filter_anisotropic") ||
                gl.getExtension("WEBKIT_EXT_texture_filter_anisotropic") ||
                gl.getExtension("MOZ_EXT_texture_filter_anisotropic");
    var maxAniso = aniso ? Math.min(4, gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT) || 1) : 1;

    glTexs = textures.map(function (texCanvas) {
      var t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, texCanvas);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.generateMipmap(gl.TEXTURE_2D);
      if (aniso && maxAniso > 1) {
        gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, maxAniso);
      }
      return t;
    });
  }

  function initRenderer() {
    if (initWebGL()) {
      use2d = false;
      uploadTexturesToGL();
      return true;
    }
    ctx2d = canvas ? canvas.getContext("2d") : null;
    if (ctx2d) {
      use2d = true;
      return true;
    }
    hero.classList.add("is-static");
    return false;
  }

  // ---------------------------------------------------------------- state & layout
  var W = 1440, H = 810, dpr = 1;
  var L = null;
  var pos = 0;
  var anim = null;
  var queuedStep = 0;
  var settled = true;
  var autoplayTimer = null;
  var drag = null;
  var rafId = 0;
  var texScales = slides.map(function () { return 1; });
  var lastPanelSlide = 0;
  var fadeTimer = null;

  function slideIndex(p) {
    var n = slides.length;
    return ((Math.round(p) % n) + n) % n;
  }

  function formatNumber(val) {
    return Number(val || 0).toLocaleString("en-IN");
  }

  function applyPanelContent(idx) {
    var s = slides[idx];
    if (!s) return;
    hpTitle.textContent = s.brand + " " + s.model;
    hpBook.href = "/vehicle/" + s.id;
    hpPrice.textContent = "\u20B9" + formatNumber(s.price_per_day);
    hpFuel.textContent = s.fuel;
    hpGear.textContent = s.transmission;
    hpSeats.textContent = s.seats;
    hpKm.textContent = formatNumber(s.mileage) + " km";
    hpRating.textContent = s.avg_rating ? (s.avg_rating + " / 5") : "No reviews yet";
  }

  function updatePanelIfNeeded(p) {
    var idx = slideIndex(p);
    if (idx === lastPanelSlide) return;
    lastPanelSlide = idx;
    if (fadeTimer) {
      clearTimeout(fadeTimer);
      fadeTimer = null;
    }
    if (reducedMotion || !panelBody) {
      applyPanelContent(idx);
      return;
    }
    panelBody.classList.add("is-fading");
    fadeTimer = setTimeout(function () {
      applyPanelContent(idx);
      panelBody.classList.remove("is-fading");
      fadeTimer = null;
    }, 100);
  }

  function announceSlide(idx) {
    if (!liveEl || !slides[idx]) return;
    liveEl.textContent = slides[idx].brand + " " + slides[idx].model;
  }

  function measureAndLayout() {
    W = hero.clientWidth || window.innerWidth;
    H = hero.clientHeight || window.innerHeight;
    dpr = Math.min(window.devicePixelRatio || 1, 2);

    var t = M.tier(W, H);
    var c = M.classes(t, W, H);

    hero.classList.toggle("hero--wide", t === "wide");
    hero.classList.toggle("hero--short", t === "short");
    hero.classList.toggle("hero--tall", t === "tall");
    hero.classList.toggle("is-cols3", !!c.cols3);
    hero.classList.toggle("is-narrow", !!c.narrow);
    hero.classList.toggle("is-roomy", !!c.roomy);
    hero.classList.toggle("is-tablet", !!c.tablet);

    var preU = t === "wide" ? Math.min(W / 1440, H / 810) : 1;
    hero.style.setProperty("--u", preU.toFixed(6));

    var heroRect = hero.getBoundingClientRect();
    var panelTop = panel ? (panel.getBoundingClientRect().top - heroRect.top) : (H - 160);
    L = M.layout(W, H, panelTop);

    hero.style.setProperty("--u", L.u.toFixed(6));
    hero.style.setProperty("--nav-h", L.nav.toFixed(2) + "px");
    hero.style.setProperty("--word-x", L.word.x.toFixed(2) + "px");
    hero.style.setProperty("--word-top", L.word.top.toFixed(2) + "px");
    hero.style.setProperty("--word-w", L.word.w.toFixed(2) + "px");
    hero.style.setProperty("--word-cap", L.word.cap.toFixed(2) + "px");

    var s = L.bike.w / 860;
    var tw = Math.max(22, 45.4 * s);
    var th = Math.max(20, 41 * s);
    var r = Math.min(1.75, Math.max(1.15, 1.45 * s));
    var ox = ((W / 2 - tw / 2) % tw + tw) % tw;
    var oy = ((31 * s - th / 2) % th + th) % th;
    var dotH = Math.max(0, L.word.top + 0.75 * L.word.cap);

    hero.style.setProperty("--dot-r", r.toFixed(2) + "px");
    hero.style.setProperty("--dot-tw", tw.toFixed(2) + "px");
    hero.style.setProperty("--dot-th", th.toFixed(2) + "px");
    hero.style.setProperty("--dot-ox", ox.toFixed(2) + "px");
    hero.style.setProperty("--dot-oy", oy.toFixed(2) + "px");
    hero.style.setProperty("--dot-h", dotH.toFixed(2) + "px");

    if (prevBtn && L.arrows[0]) {
      prevBtn.style.left = L.arrows[0].x.toFixed(2) + "px";
      prevBtn.style.top = L.arrows[0].y.toFixed(2) + "px";
      prevBtn.style.setProperty("--arrow-d", L.arrows[0].d.toFixed(2) + "px");
    }
    if (nextBtn && L.arrows[1]) {
      nextBtn.style.left = L.arrows[1].x.toFixed(2) + "px";
      nextBtn.style.top = L.arrows[1].y.toFixed(2) + "px";
      nextBtn.style.setProperty("--arrow-d", L.arrows[1].d.toFixed(2) + "px");
    }

    if (canvas) {
      var bw = Math.max(1, Math.round(W * dpr));
      var bh = Math.max(1, Math.round(H * dpr));
      if (canvas.width !== bw || canvas.height !== bh) {
        canvas.width = bw;
        canvas.height = bh;
      }
    }
    draw();
  }

  function paintBackground() {
    if (!L) return;
    var col = M.currentColour(pageColours, pos);
    var stops = M.gradientStops(col, L.word.top, L.bike.ground, H);
    var parts = [];
    for (var i = 0; i < stops.length; i++) {
      parts.push("rgb(" + stops[i].rgb[0] + "," + stops[i].rgb[1] + "," + stops[i].rgb[2] + ") " + stops[i].px.toFixed(1) + "px");
    }
    hero.style.background = "linear-gradient(to bottom, " + parts.join(", ") + ")";
  }

  function draw() {
    if (!L) return;
    paintBackground();

    if (contextLost || hero.classList.contains("is-static") || !textures.length) return;
    var qs = M.quads(pos, L, W, texScales);

    if (gl && !use2d && glTexs.length === textures.length) {
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(glProg);
      gl.uniform2f(glLocs.u_res, W, H);
      gl.uniform1i(glLocs.u_tex, 0);

      for (var i = 0; i < qs.length; i++) {
        var q = qs[i];
        var pad = q.sigma > 0.06 ? 2.2 * q.sigma : 0;
        var x0 = q.left - pad;
        var y0 = q.top - pad;
        var x1 = q.left + q.w + pad;
        var y1 = q.top + q.h + pad;
        var u0 = -pad / q.w;
        var v0 = -pad / q.h;
        var u1 = 1 + pad / q.w;
        var v1 = 1 + pad / q.h;

        gl.bindBuffer(gl.ARRAY_BUFFER, glPosBuf);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([x0, y0, x1, y0, x0, y1, x1, y1]), gl.STREAM_DRAW);
        gl.enableVertexAttribArray(glLocs.a_pos);
        gl.vertexAttribPointer(glLocs.a_pos, 2, gl.FLOAT, false, 0, 0);

        gl.bindBuffer(gl.ARRAY_BUFFER, glUvBuf);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([u0, v0, u1, v0, u0, v1, u1, v1]), gl.STREAM_DRAW);
        gl.enableVertexAttribArray(glLocs.a_uv);
        gl.vertexAttribPointer(glLocs.a_uv, 2, gl.FLOAT, false, 0, 0);

        gl.activeTexture(gl.TEXTURE0);
        gl.bindTexture(gl.TEXTURE_2D, glTexs[q.slide]);
        gl.uniform1f(glLocs.u_sigma, q.sigma);
        gl.uniform2f(glLocs.u_radius, (2.0 * q.sigma) / q.w, (2.0 * q.sigma) / q.h);
        gl.uniform1f(glLocs.u_bias, Math.log2(Math.max(1.0, q.sigma * dpr * 0.55)));
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      }
      return;
    }

    if (ctx2d) {
      ctx2d.setTransform(1, 0, 0, 1, 0, 0);
      ctx2d.clearRect(0, 0, canvas.width, canvas.height);
      ctx2d.setTransform(dpr, 0, 0, dpr, 0, 0);
      for (var j = 0; j < qs.length; j++) {
        var item = qs[j];
        var tex = textures[item.slide];
        ctx2d.save();
        ctx2d.filter = item.sigma > 0.06 ? ("blur(" + (item.sigma * dpr).toFixed(2) + "px)") : "none";
        ctx2d.drawImage(tex, item.left, item.top, item.w, item.h);
        ctx2d.restore();
      }
    }
  }

  // ---------------------------------------------------------------- animation & autoplay
  function isFocusInsideHero() {
    var active = document.activeElement;
    if (!active || !hero.contains(active)) return false;
    return active.matches("button:focus-visible, a:focus-visible");
  }

  function isPaused() {
    return drag !== null || document.hidden || reducedMotion || contextLost || isFocusInsideHero();
  }

  function clearAutoplay() {
    if (autoplayTimer) {
      clearTimeout(autoplayTimer);
      autoplayTimer = null;
    }
  }

  function scheduleAutoplay(delay) {
    clearAutoplay();
    if (!settled || isPaused()) return;
    autoplayTimer = setTimeout(function () {
      autoplayTimer = null;
      if (!settled || isPaused()) return;
      startMove(Math.round(pos) + 1, false);
    }, delay);
  }

  function stopRaf() {
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = 0;
    }
  }

  function startMove(target, userDriven, customStartTime) {
    clearAutoplay();
    var targetWhole = Math.round(target);

    if (reducedMotion) {
      anim = null;
      settled = true;
      queuedStep = 0;
      pos = targetWhole;
      updatePanelIfNeeded(pos);
      if (userDriven) announceSlide(slideIndex(pos));
      draw();
      return;
    }

    var from = customStartTime !== undefined ? (targetWhole - Math.sign(targetWhole - pos || 1)) : Math.round(pos);
    if (customStartTime === undefined && Math.abs(pos - from) > 1e-4) {
      from = pos;
    }
    if (from === targetWhole) {
      settled = true;
      pos = targetWhole;
      updatePanelIfNeeded(pos);
      draw();
      scheduleAutoplay(AUTOPLAY_MS);
      return;
    }

    settled = false;
    anim = {
      from: from,
      to: targetWhole,
      start: customStartTime !== undefined ? customStartTime : performance.now(),
      userDriven: !!userDriven
    };
    if (userDriven) announceSlide(slideIndex(targetWhole));
    tick();
  }

  function tick() {
    stopRaf();
    if (!anim) return;
    var now = performance.now();
    var x = Math.min(1, Math.max(0, (now - anim.start) / MOVE_MS));
    var e = M.ease(x);
    pos = anim.from + (anim.to - anim.from) * e;
    updatePanelIfNeeded(pos);
    draw();

    if (x >= 1) {
      pos = anim.to;
      anim = null;
      settled = true;
      updatePanelIfNeeded(pos);
      draw();
      if (queuedStep !== 0) {
        var step = queuedStep;
        queuedStep = 0;
        startMove(Math.round(pos) + step, true);
      } else {
        scheduleAutoplay(AUTOPLAY_MS);
      }
      return;
    }
    rafId = requestAnimationFrame(tick);
  }

  function stepBy(dir) {
    if (drag) return;
    if (!settled && anim) {
      queuedStep = dir;
      return;
    }
    startMove(Math.round(pos) + dir, true);
  }

  // ---------------------------------------------------------------- pointer drag & flick
  function onPointerDown(e) {
    if (!e.isPrimary) return;
    if (e.pointerType === "mouse" && e.button !== 0) return;

    var interruptedTo = anim ? anim.to : null;
    stopRaf();
    anim = null;
    queuedStep = 0;
    clearAutoplay();
    settled = false;

    try {
      dragEl.setPointerCapture(e.pointerId);
    } catch (_err) {}

    drag = {
      id: e.pointerId,
      startX: e.clientX,
      startY: e.clientY,
      startPos: pos,
      active: false,
      interruptedTo: interruptedTo,
      trail: [{ t: performance.now(), x: e.clientX }]
    };
  }

  function onPointerMove(e) {
    if (!drag || e.pointerId !== drag.id || !L) return;
    var dx = e.clientX - drag.startX;
    var dy = e.clientY - drag.startY;
    var now = performance.now();

    if (!drag.active) {
      if (Math.hypot(dx, dy) < 5) return;
      if (Math.abs(dy) >= Math.abs(dx)) {
        // Vertical scroll gesture; cancel horizontal drag cleanly
        onPointerEnd(e, true);
        return;
      }
      drag.active = true;
      dragEl.classList.add("is-dragging");
    }

    drag.trail.push({ t: now, x: e.clientX });
    var cutoff = now - TRAIL_MS;
    while (drag.trail.length > 2 && drag.trail[1].t < cutoff) {
      drag.trail.shift();
    }

    pos = drag.startPos - dx / L.step;
    updatePanelIfNeeded(pos);
    draw();
  }

  function onPointerEnd(e, cancelled) {
    if (!drag || e.pointerId !== drag.id) return;
    var d = drag;
    drag = null;
    dragEl.classList.remove("is-dragging");
    try {
      if (dragEl.hasPointerCapture && dragEl.hasPointerCapture(e.pointerId)) {
        dragEl.releasePointerCapture(e.pointerId);
      }
    } catch (_err) {}

    if (!d.active) {
      // Tap: resume interrupted destination if any, otherwise stay settled
      if (d.interruptedTo !== null && Math.abs(d.interruptedTo - pos) > 1e-4) {
        var tapRem = Math.min(1, Math.abs(d.interruptedTo - pos));
        var tapStart = performance.now() - M.easeInverse(1 - tapRem) * MOVE_MS;
        startMove(d.interruptedTo, false, tapStart);
      } else {
        pos = Math.round(pos);
        settled = true;
        draw();
        scheduleAutoplay(AUTOPLAY_MS);
      }
      return;
    }

    var now = performance.now();
    var speed = 0;
    var last = d.trail[d.trail.length - 1];
    if (last && (now - last.t) < TRAIL_MS && d.trail.length >= 2) {
      var first = d.trail[0];
      var dt = last.t - first.t;
      if (dt > 0) speed = (last.x - first.x) / dt; // px/ms
    }

    var target = Math.round(pos);
    if (!cancelled && Math.abs(speed) > FLICK_SPEED) {
      // Dragging left (speed < 0) advances forward (+1); dragging right (speed > 0) goes back (-1)
      target = speed < 0 ? Math.floor(pos) + 1 : Math.ceil(pos) - 1;
    }

    var remaining = Math.min(1, Math.abs(target - pos));
    if (remaining < 1e-4 || reducedMotion) {
      pos = target;
      settled = true;
      updatePanelIfNeeded(pos);
      announceSlide(slideIndex(pos));
      draw();
      scheduleAutoplay(AUTOPLAY_MS);
      return;
    }

    var startTime = now - M.easeInverse(1 - remaining) * MOVE_MS;
    startMove(target, true, startTime);
  }

  // ---------------------------------------------------------------- UI events
  if (prevBtn) prevBtn.addEventListener("click", function () { stepBy(-1); });
  if (nextBtn) nextBtn.addEventListener("click", function () { stepBy(1); });

  if (dragEl) {
    dragEl.addEventListener("pointerdown", onPointerDown);
    dragEl.addEventListener("pointermove", onPointerMove);
    dragEl.addEventListener("pointerup", function (e) { onPointerEnd(e, e.type === "pointercancel"); });
    dragEl.addEventListener("pointercancel", function (e) { onPointerEnd(e, true); });
    dragEl.addEventListener("lostpointercapture", function (e) { onPointerEnd(e, true); });
    dragEl.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") {
        e.preventDefault();
        stepBy(-1);
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        stepBy(1);
      }
    });
  }

  if (menuBtn && menuEl) {
    function setMenuOpen(open) {
      menuEl.hidden = !open;
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    }
    menuBtn.addEventListener("click", function (e) {
      e.stopPropagation();
      setMenuOpen(menuEl.hidden);
    });
    document.addEventListener("click", function (e) {
      if (!menuEl.hidden && !menuEl.contains(e.target) && e.target !== menuBtn) {
        setMenuOpen(false);
      }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !menuEl.hidden) {
        setMenuOpen(false);
        menuBtn.focus();
      }
    });
  }

  hero.addEventListener("focusin", function () {
    if (isFocusInsideHero()) clearAutoplay();
  });
  hero.addEventListener("focusout", function () {
    setTimeout(function () {
      if (settled && !isPaused()) scheduleAutoplay(AUTOPLAY_MS);
    }, 0);
  });

  document.addEventListener("visibilitychange", function () {
    if (document.hidden) clearAutoplay();
    else if (settled) scheduleAutoplay(AUTOPLAY_MS);
  });

  if (canvas) {
    canvas.addEventListener("webglcontextlost", function (e) {
      e.preventDefault();
      contextLost = true;
      stopRaf();
      clearAutoplay();
    });
    canvas.addEventListener("webglcontextrestored", function () {
      contextLost = false;
      if (initWebGL()) {
        uploadTexturesToGL();
        draw();
        if (settled) scheduleAutoplay(AUTOPLAY_MS);
      }
    });
  }

  // ---------------------------------------------------------------- load & reveal sequence
  var revealed = false;
  function revealHero() {
    if (revealed) return;
    revealed = true;
    measureAndLayout();

    requestAnimationFrame(function () {
      hero.classList.remove("is-pending");
      if (!reducedMotion && Element.prototype.animate) {
        var seq = [
          [titleEl, 0],
          [canvas, 60],
          [navEl, 120],
          [arrowsWrap, 150],
          [panel, 150]
        ];
        for (var i = 0; i < seq.length; i++) {
          var el = seq[i][0], delay = seq[i][1];
          if (!el) continue;
          el.animate(
            [
              { opacity: 0, translate: "0 16px" },
              { opacity: 1, translate: "0 0" }
            ],
            {
              duration: 850,
              easing: "cubic-bezier(.22,1,.36,1)",
              fill: "backwards",
              delay: delay
            }
          );
        }
      }
      scheduleAutoplay(FIRST_WAIT_MS);
    });
  }

  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(measureAndLayout).observe(hero);
  } else {
    window.addEventListener("resize", measureAndLayout);
  }

  var fontPromise = ((document.fonts && document.fonts.load)
    ? document.fonts.load("800 100px Manrope").catch(function () {})
    : Promise.resolve()).then(buildWordLetters);

  var imagePromises = Promise.all(slides.map(function (s) {
    return loadImage(staticBase + s.hero_image).then(function (img) {
      return buildSlideTexture(s, img);
    });
  })).then(function (built) {
    textures = built;
    initRenderer();
  }).catch(function () {
    hero.classList.add("is-static");
  });

  var failsafe = setTimeout(revealHero, 6000);
  Promise.all([fontPromise, imagePromises]).then(function () {
    clearTimeout(failsafe);
    revealHero();
  });
})();
