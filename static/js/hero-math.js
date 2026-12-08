// Pure layout and animation maths for the RentRideNow hero. No DOM access.
// Same file runs in the browser (window.HeroMath) and in node (module.exports).
(function (root) {
  const SIDE = 740 / 1240;              // side vehicle scale
  const WORD = { x: 22.5, top: 159, w: 1357, cap: 198.5 };
  const BIKE = { cx: 710, cy: 427, w: 860, ground: 628 };
  const STEP = 776;
  const ARROW = { left: 229, right: 1197.5, y: 433, d: 36 };
  const TEX = { w: 2048, h: 1024, ground: 960, drawW: 1780 };
  TEX.centreY = TEX.ground - (BIKE.ground - BIKE.cy) * TEX.drawW / BIKE.w;   // 490.5

  function tier(W, H) {
    const r = W / H;
    if (r < 1.2) return "tall";
    if (H <= 500 || W < 900) return "short";
    return "wide";
  }
  function classes(t, W, H) {
    return {
      cols3: (t === "tall" && W >= 560) || (t === "short" && W < 840),
      narrow: t === "tall" && W < 360,
      roomy: t === "tall" && W < 560 && H >= 720,
      tablet: t === "tall" && W >= 580 && H >= 900,
    };
  }

  // panelTop is measured from the DOM after the tier classes are applied.
  function layout(W, H, panelTop) {
    const t = tier(W, H), c = classes(t, W, H);
    let u = 1, ox = 0, oy = 0, L;
    if (t === "wide") {
      u = Math.min(W / 1440, H / 810);
      ox = W / 2 - 720 * u; oy = (H - 810 * u) * 0.5;
      const room = panelTop - 8 - (oy + 628 * u);
      if (room < 0) oy += room;
    } else if (t === "short") {
      const nav = 46, band = panelTop - nav;
      u = Math.min(W / 1440, (band - 10) / 478);
      ox = W / 2 - 720 * u; oy = nav + (band - 478 * u) / 2 - 150 * u;
    }
    if (t !== "tall") {
      const d = t === "wide" ? Math.max(28, 36 * u) : 36 * u;
      L = {
        word: { x: ox + WORD.x * u, top: oy + WORD.top * u, w: WORD.w * u, cap: WORD.cap * u },
        bike: { cx: ox + BIKE.cx * u, cy: oy + BIKE.cy * u, w: BIKE.w * u, ground: oy + BIKE.ground * u },
        step: STEP * u,
        arrows: [{ x: ox + ARROW.left * u, y: oy + ARROW.y * u, d }, { x: ox + ARROW.right * u, y: oy + ARROW.y * u, d }],
      };
    } else {
      const nav = c.tablet ? 84 : 58, band = panelTop - nav;
      const wordK = (W - 14) / 1357, bikeW = 0.92 * W;
      const overlap = 0.34 * 198.5 * wordK, bikeH = 0.46 * bikeW;
      const d = c.tablet ? 54 : H >= 720 ? 44 : 38, gap = 12 + d;
      const k = Math.min(1, (band - 16 - gap) / (overlap + bikeH));
      const top = nav + (band - (overlap + bikeH) * k - gap) / 2;
      const bw = bikeW * k, ground = top + (overlap + bikeH) * k;
      L = {
        word: { x: (W - 1357 * wordK * k) / 2, top, w: 1357 * wordK * k, cap: 198.5 * wordK * k },
        bike: { cx: W / 2, cy: top + overlap * k + bikeH * k / 2, w: bw, ground },
        step: W / 2 - 0.022 * W + bw * SIDE / 2,
        arrows: [{ x: W / 2 - 0.85 * d, y: ground + 12 + d / 2, d }, { x: W / 2 + 0.85 * d, y: ground + 12 + d / 2, d }],
      };
      u = 1;
    }
    return Object.assign({ tier: t, cls: c, u, nav: t === "wide" ? 72 * u : t === "short" ? 46 : (c.tablet ? 84 : 58) }, L);
  }

  // Row -> pixel anchors for the background gradient
  const ROWS = [0, 70, 120, 200, 248, 300, 380, 450, 530, 610, 700, 810];
  const AMT = [-0.34, -0.26, -0.20, -0.08, 0, 0.08, 0.21, 0.36, 0.53, 0.66, 0.755, 0.82];
  function rowToPx(row, wordTop, ground, H) {
    const a = [[0, 0], [159, wordTop], [628, ground], [810, H]];
    for (let i = 0; i < 3; i++) {
      if (row <= a[i + 1][0]) { const f = (row - a[i][0]) / (a[i + 1][0] - a[i][0]); return a[i][1] + f * (a[i + 1][1] - a[i][1]); }
    }
    return H;
  }
  function mixHex(c1, c2, f) { return c1.map((v, i) => Math.round(v + (c2[i] - v) * f)); }
  function currentColour(colours, pos) {      // colours: array of [r,g,b]
    const n = colours.length, i = Math.floor(pos), f = pos - i;
    const a = colours[((i % n) + n) % n], b = colours[(((i + 1) % n) + n) % n];
    return mixHex(a, b, f);
  }
  function gradientStops(rgb, wordTop, ground, H) {
    return ROWS.map((row, i) => {
      const t = AMT[i];
      const c = t < 0 ? rgb.map(v => Math.round(v * (1 + t))) : mixHex(rgb, [255, 255, 255], t);
      return { px: Math.min(H, Math.max(0, rowToPx(row, wordTop, ground, H))), rgb: c };
    });
  }

  // cubic-bezier(0.51, 0, 0, 0.98)
  const P = [0.51, 0, 0, 0.98];
  function bez(a, b, t) { const s = 1 - t; return 3 * a * s * s * t + 3 * b * s * t * t + t * t * t; }
  function ease(x) {
    if (x <= 0) return 0; if (x >= 1) return 1;
    let lo = 0, hi = 1;
    for (let i = 0; i < 24; i++) { const m = (lo + hi) / 2; if (bez(P[0], P[2], m) < x) lo = m; else hi = m; }
    return bez(P[1], P[3], (lo + hi) / 2);
  }
  function easeInverse(y) {
    if (y <= 0) return 0; if (y >= 1) return 1;
    let lo = 0, hi = 1;
    for (let i = 0; i < 24; i++) { const m = (lo + hi) / 2; if (bez(P[1], P[3], m) < y) lo = m; else hi = m; }
    return bez(P[0], P[2], (lo + hi) / 2);
  }

  // Where each vehicle is drawn for a given pos
  function quads(pos, L, W, texScale) {          // texScale[i]: drawW of that slide / 1780
    const n = texScale.length, out = [];
    const reach = Math.ceil((W / 2 + 0.4 * L.bike.w) / L.step) + 1, c = Math.round(pos);
    for (let i = c - reach; i <= c + reach; i++) {
      const o = i - pos, t = Math.min(1, Math.abs(o)), s = 1 + (SIDE - 1) * t;
      const cx = L.bike.cx + o * L.step, q = (L.bike.w * s / TEX.drawW);
      const sigma = 4.5 * (L.bike.w / BIKE.w) * t;
      const left = cx - 1024 * q, top = L.bike.cy - TEX.centreY * q;
      if (left + 2048 * q < -20 || left > W + 20) continue;
      out.push({ i, slide: ((i % n) + n) % n, left, top, w: 2048 * q, h: 1024 * q, sigma, o });
    }
    return out.sort((a, b) => Math.abs(b.o) - Math.abs(a.o));
  }

  root.HeroMath = { SIDE, WORD, BIKE, STEP, ARROW, TEX, tier, classes, layout, rowToPx, currentColour, gradientStops, ease, easeInverse, quads };
  if (typeof module !== "undefined") module.exports = root.HeroMath;
})(typeof window !== "undefined" ? window : globalThis);
