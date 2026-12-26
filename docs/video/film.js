/* The film, drawn on one canvas. draw(T) paints the picture at second T, always the same for the same T.
   Every number on screen comes from the measured data, every photo from the satellite, every website
   picture from the running website (clips.py). `t` is the time since the voice of a scene began, as in
   score.json: the word times for which the pictures were drawn. With another voice every movement still
   lands on its word, because the clock of each scene is stretched to fit. */

const W = 1920, H = 1080;
const canvas = document.querySelector("#c");
const main = canvas.getContext("2d", { alpha: false });
let g = main;
const INK = "#14171c", YELLOW = "#ffc20e", BLUE = "#2f7bff", ORANGE = "#ff6a1f", GREEN = "#39c25d", RED = "#ff4a3d", WHITE = "#fff", GREY = "#aeb5bf";

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lin = (t, a, b) => clamp((t - a) / (b - a));
const mix = (a, b, k) => a + (b - a) * k;
const out = (x) => 1 - (1 - x) ** 3;
const out5 = (x) => 1 - (1 - x) ** 5;
const inout = (x) => (x < 0.5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2);
const back = (x) => 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2;
const pop = (t, at, long = 0.28) => (t < at ? 0 : back(lin(t, at, at + long)));
const rand = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// ---- pictures and data

const BASE = "/docs/video/work/";
const images = new Map();
async function load(src) {
  if (images.has(src)) return images.get(src);
  let img;
  for (let tries = 0; ; tries++) {
    img = new Image();
    img.src = tries ? `${src}?${tries}` : src;
    try { await img.decode(); break; } catch (error) { if (tries > 4) throw new Error(`${src}: ${error}`); await new Promise((r) => setTimeout(r, 150)); }
  }
  if (images.size > 60) for (const [key] of images) if (key.includes("/clips/") && !key.includes("/stills/")) { images.delete(key); break; }
  images.set(src, img);
  return img;
}
const pic = (src) => images.get(src);
const data = {};

// ---- drawing

function type(text, x, y, size, { colour = WHITE, weight = 600, wide = false, align = "left", alpha = 1, base = "alphabetic", ctx = g } = {}) {
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.font = `${weight} ${size}px Bahnschrift, sans-serif`;
  ctx.fontStretch = wide ? "normal" : "condensed";
  ctx.textAlign = align; ctx.textBaseline = base; ctx.fillStyle = colour;
  ctx.fillText(text, x, y);
  const w = ctx.measureText(text).width;
  ctx.restore();
  return w;
}
function measure(text, size, wide = false, weight = 600) {
  g.save(); g.font = `${weight} ${size}px Bahnschrift, sans-serif`; g.fontStretch = wide ? "normal" : "condensed";
  const w = g.measureText(text).width; g.restore(); return w;
}
/** Words that jump in one after the other, each at its own moment. */
function words(list, x, y, size, t, opt = {}) {
  const gap = size * 0.24, total = list.reduce((s, [w]) => s + measure(w, size) + gap, -gap);
  let at = opt.align === "center" ? x - total / 2 : x;
  for (const [w, when, colour] of list) {
    const wide = measure(w, size), k = pop(t, when, 0.22);
    if (k > 0) {
      g.save(); g.translate(at + wide / 2, y - size * 0.35); g.scale(mix(1.5, 1, k), mix(1.5, 1, k)); g.globalAlpha *= clamp(k * 2);
      type(w, 0, size * 0.35, size, { colour: colour ?? opt.colour ?? WHITE, align: "center" }); g.restore();
    }
    at += wide + gap;
  }
  return total;
}
const fill = (colour) => { g.fillStyle = colour; g.fillRect(0, 0, W, H); };
function box(x, y, w, h, r, colour) { g.fillStyle = colour; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }
function line(x1, y1, x2, y2, colour, width, dash) { g.save(); g.strokeStyle = colour; g.lineWidth = width; g.lineCap = "round"; if (dash) { g.setLineDash(dash); g.lineCap = "butt"; } g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); g.restore(); }
function dot(x, y, r, colour) { g.fillStyle = colour; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
/** A photo that fills the screen, `zoom` times enlarged around the point (cx, cy) of the photo. */
function cover(img, cx, cy, zoom, dim = 0, ctx = g) {
  const s = Math.max(W / img.width, H / img.height) * zoom, w = W / s, h = H / s;
  const x = clamp(cx - w / 2, 0, img.width - w), y = clamp(cy - h / 2, 0, img.height - h);
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
  ctx.drawImage(img, x, y, w, h, 0, 0, W, H);
  if (dim) { ctx.fillStyle = `rgba(13,16,20,${dim})`; ctx.fillRect(0, 0, W, H); }
  return (px, py) => [(px - x) * s, (py - y) * s];
}
function shade(from, to, a, b) { const s = g.createLinearGradient(0, from, 0, to); s.addColorStop(0, `rgba(10,12,15,${a})`); s.addColorStop(1, `rgba(10,12,15,${b})`); g.fillStyle = s; g.fillRect(0, Math.min(from, to), W, Math.abs(to - from)); }
/** FLYOVER, with the three photos of one truck as its O. */
function logo(x, y, size, colour = WHITE) {
  const a = type("FLY", x, y, size, { colour });
  g.lineWidth = size * 0.085;
  [RED, GREEN, BLUE].forEach((c, i) => { g.strokeStyle = c; g.beginPath(); g.arc(x + a + size * (0.33 + i * 0.14), y - size * 0.35, size * 0.29, 0, 7); g.stroke(); });
  return a + size * 0.95 + type("VER", x + a + size * 0.95, y, size, { colour });
}
/** Asphalt from above, with its dashes running past. */
function asphalt(shift, y = 0, h = H) {
  g.fillStyle = "#23272e"; g.fillRect(0, y, W, h);
  g.fillStyle = "rgba(255,255,255,.035)";
  for (let i = 0; i < 260; i++) g.fillRect((rand(i) * (W + 60) - shift * 1) % (W + 60) + (rand(i) * (W + 60) - shift < 0 ? W + 60 : 0) - 30, y + rand(i + 900) * h, 3, 3);
}

/** A truck from above, `colour` when one photo caught it. */
function truck(x, y, s, colour, alpha = 1) {
  g.save(); g.translate(x, y); g.scale(s, s); g.globalAlpha *= alpha;
  if (colour) { g.fillStyle = colour; g.beginPath(); g.roundRect(-120, -34, 172, 68, 6); g.roundRect(60, -31, 58, 62, 12); g.fill(); } else {
    g.fillStyle = "rgba(0,0,0,.35)"; g.fillRect(-116, -26, 240, 72);
    g.fillStyle = "#eef1f4"; g.beginPath(); g.roundRect(-120, -34, 172, 68, 6); g.fill();
    g.fillStyle = "#cfd5dc"; for (let i = 0; i < 7; i++) g.fillRect(-108 + i * 24, -34, 3, 68);
    g.fillStyle = "#e8b93a"; g.beginPath(); g.roundRect(60, -31, 58, 62, 12); g.fill();
    g.fillStyle = "#2b3440"; g.beginPath(); g.roundRect(92, -25, 14, 50, 5); g.fill();
  }
  g.restore();
}

// ---- the flight from space down to one truck

/** The real photo, `metres` wide on the screen, around the truck. The sharp part is laid over the wide one. */
function ground(metres) {
  const f = data.flight, far = pic(BASE + "far.jpg"), near = pic(BASE + "near.jpg");
  const hm = (metres * H) / W, size = far.width * f.far.metres;
  const x = clamp(f.far.x * f.far.metres, metres / 2, size - metres / 2), y = clamp(f.far.y * f.far.metres, hm / 2, size - hm / 2);
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high";
  g.drawImage(far, (x - metres / 2) / 40, (y - hm / 2) / 40, metres / 40, hm / 40, 0, 0, W, H);
  if (metres > 60000) return;
  const s = W / metres; // screen pixels for one metre
  const left = W / 2 + (f.far.x * 40 - x) * s - (f.near.x + 0.5) * 10 * s, top = H / 2 + (f.far.y * 40 - y) * s - (f.near.y + 0.5) * 10 * s;
  g.save(); g.globalAlpha = lin(metres, 60000, 34000) || (metres < 34000 ? 1 : 0);
  g.imageSmoothingEnabled = metres > 2600;
  const px = 10 * s, sx = clamp(-left / px, 0, near.width), sy = clamp(-top / px, 0, near.height), ex = clamp((W - left) / px, 0, near.width), ey = clamp((H - top) / px, 0, near.height);
  const ax = Math.floor(sx), ay = Math.floor(sy), bx = Math.ceil(ex), by = Math.ceil(ey);
  if (bx > ax && by > ay) g.drawImage(near, ax, ay, bx - ax, by - ay, left + ax * px, top + ay * px, (bx - ax) * px, (by - ay) * px);
  g.restore();
}
/** The same place with the ground dimmed, so that the truck's own light stands out. */
function lit(metres, alpha) {
  if (alpha <= 0) return;
  const s = W / metres, px = 10 * s, n = data.truck.pixels.length, half = Math.ceil(W / px / 2) + 1;
  g.save(); g.globalAlpha = alpha; g.fillStyle = "#1d2025"; g.fillRect(0, 0, W, H);
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
    const [a, b, d] = data.truck.pixels[r][c];
    g.fillStyle = `rgb(${a},${b},${d})`; g.fillRect(Math.floor(W / 2 + (c - 9.5) * px), Math.floor(H / 2 + (r - 9.5) * px), Math.ceil(px) + 1, Math.ceil(px) + 1);
  }
  g.restore(); return half;
}
function reticle(size, alpha, colour = YELLOW) {
  g.save(); g.globalAlpha = alpha; g.strokeStyle = colour; g.lineWidth = 5;
  for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const x = W / 2 + a * size, y = H / 2 + b * size, l = size * 0.4; g.beginPath(); g.moveTo(x - a * l, y); g.lineTo(x, y); g.lineTo(x, y - b * l); g.stroke(); }
  g.restore();
}

/** Earth below, the satellite above it. `fly` moves the ground, `beams` are the three colours. */
function orbit(fly, { rise = 0, beams = 1, x = 1240, y = 300 } = {}) {
  const near = pic(BASE + "near.jpg"), horizon = 430 + rise;
  const sky = g.createLinearGradient(0, 0, 0, horizon); sky.addColorStop(0, "#04060a"); sky.addColorStop(0.72, "#07111f"); sky.addColorStop(1, "#2a6bb8"); g.fillStyle = sky; g.fillRect(0, 0, W, horizon + 2);
  for (let i = 0; i < 150; i++) { g.fillStyle = `rgba(255,255,255,${0.25 + rand(i + 5) * 0.6})`; const r = rand(i + 77) * 1.6 + 0.6; g.fillRect((rand(i) * W + fly * 6) % W, rand(i + 300) * (horizon - 90), r, r); }
  g.fillStyle = "#8d97a0"; g.fillRect(0, horizon, W, H - horizon);
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high";
  const deep = H - horizon;
  for (let sy = horizon + Math.ceil(deep / 8); sy < H; sy += 2) {
    const z = deep / (sy - horizon), w = 330 * z, row = 2140 - 235 * z - fly * 26, tall = Math.max(0.6, (235 * z * z * 2) / deep);
    g.drawImage(near, 1360 - w / 2, clamp(row, 0, near.height - tall - 1), w, tall, 0, sy, W, 2.6);
  }
  const haze = g.createLinearGradient(0, horizon - 8, 0, horizon + 330); haze.addColorStop(0, "rgba(206,230,255,1)"); haze.addColorStop(0.035, "rgba(150,196,244,1)"); haze.addColorStop(0.27, "rgba(118,160,208,1)"); haze.addColorStop(0.4, "rgba(116,150,188,.8)"); haze.addColorStop(0.62, "rgba(110,140,172,.42)"); haze.addColorStop(1, "rgba(80,110,150,0)"); g.fillStyle = haze; g.fillRect(0, horizon - 8, W, 340);
  // The three colours look at the ground one behind the other
  g.save(); g.globalCompositeOperation = "screen";
  [[BLUE, 95], [GREEN, 0], [RED, -95]].forEach(([c, dx], i) => {
    const k = clamp(beams * 3 - i); if (k <= 0) return;
    const b = g.createLinearGradient(x, y, x - 330, 900); b.addColorStop(0, c + "cc"); b.addColorStop(1, c + "22"); g.fillStyle = b; g.globalAlpha = k * 0.85;
    g.beginPath(); g.moveTo(x - 8, y + 46); g.lineTo(x + 8, y + 46); g.lineTo(x - 215 + dx, 905); g.lineTo(x - 445 + dx, 905); g.closePath(); g.fill();
  });
  g.restore();
  satellite(x, y, 1);
}
function satellite(x, y, s) {
  g.save(); g.translate(x, y); g.scale(s, s); g.rotate(-0.09);
  g.fillStyle = "#c9a227"; g.beginPath(); g.roundRect(-62, -46, 124, 92, 8); g.fill();
  g.fillStyle = "#e9c95a"; g.fillRect(-62, -46, 40, 92); g.fillStyle = "#8f7417"; g.fillRect(34, -46, 28, 92);
  g.fillStyle = "#2b3038"; g.beginPath(); g.roundRect(-30, 40, 60, 30, 6); g.fill();
  g.strokeStyle = "#aab2bd"; g.lineWidth = 7; g.beginPath(); g.moveTo(62, -6); g.lineTo(112, -10); g.stroke();
  g.fillStyle = "#17376e"; g.beginPath(); g.roundRect(108, -52, 300, 84, 4); g.fill();
  g.strokeStyle = "#5d8fd8"; g.lineWidth = 2; for (let i = 1; i < 9; i++) { g.beginPath(); g.moveTo(108 + i * 33, -52); g.lineTo(108 + i * 33, 32); g.stroke(); } g.beginPath(); g.moveTo(108, -10); g.lineTo(408, -10); g.stroke();
  g.fillStyle = "#dfe4ea"; g.fillRect(-90, -30, 30, 12); g.restore();
}

function speed72(scale, alpha) {
  g.save(); g.translate(1180, 640); g.scale(scale, scale); g.globalAlpha = alpha;
  const w = type("72", 0, 0, 400); type("km/h", w + 24, 0, 150, { colour: YELLOW }); g.restore();
}
function hook(t) {
  if (t < 1.98) {
    const e = lin(t, -0.12, 1.0), k = e < 0.5 ? 8 * e ** 4 : 1 - (-2 * e + 2) ** 4 / 2;
    const metres = Math.exp(mix(Math.log(64000), Math.log(250), k)) * mix(1, 0.8, lin(t, 1, 2));
    const shake = t > 0.98 ? 16 * Math.exp(-(t - 0.98) * 9) : 0;
    g.save(); g.translate(Math.sin(t * 90) * shake, Math.cos(t * 77) * shake);
    ground(metres); lit(metres, lin(t, 0.86, 1.12) * 0.93);
    g.restore();
    if (t > 0.55) reticle(mix(430, 175, out(lin(t, 0.55, 1.0))), lin(t, 0.55, 0.75));
    const p = pop(t, 0.97, 0.2);
    if (p > 0) {
      speed72(mix(1.7, 1, p), clamp(p * 1.6));
      type("A real truck on NH-52 near Solapur", 1184, 712, 36, { wide: true, weight: 400, colour: "#dfe4ea", alpha: lin(t, 1.2, 1.4) });
      type("30 May 2024, 10:46 in the morning", 1184, 760, 36, { wide: true, weight: 400, colour: GREY, alpha: lin(t, 1.3, 1.5) });
    }
    return;
  }
  const u = t - 1.98;
  orbit(u * 1.6, { rise: mix(260, 0, out(lin(u, 0, 0.7))), beams: lin(t, 2.9, 3.6), x: mix(1500, 1180, out(lin(u, 0, 1))), y: mix(-120, 270, out(lin(u, 0.05, 0.8))) });
  if (t > 4.0) {
    const n = Math.round(786 * out(lin(t, 4.2, 5.35)));
    const k = pop(t, 4.0, 0.25);
    g.save(); g.globalAlpha = clamp(k * 1.5); line(700, 880, 700, mix(880, 285, out(lin(t, 4.05, 5.2))), WHITE, 5); for (let i = 0; i <= 8; i++) if (880 - i * 74 > mix(880, 285, out(lin(t, 4.05, 5.2)))) line(684, 880 - i * 74, 700, 880 - i * 74, WHITE, 3);
    type(String(n), 640, 560, 380, { align: "right" }); type("km up", 640, 690, 130, { colour: YELLOW, align: "right" }); g.restore();
  }
}

// ---- the problem

const PERSON = new Path2D("M12 1.5a4.6 4.6 0 1 1 0 9.2a4.6 4.6 0 0 1 0-9.2zM7 13h10a4 4 0 0 1 4 4v11.2a1.6 1.6 0 0 1-3.2 0V18.6h-.6V43a1.8 1.8 0 0 1-3.6 0V29.5h-3.2V43a1.8 1.8 0 0 1-3.6 0V18.6h-.6v9.6a1.6 1.6 0 0 1-3.2 0V17a4 4 0 0 1 4-4z");
const ROAD = [[215, 330], [228, 520], [380, 553], [520, 510], [672, 461], [835, 432], [1041, 393], [1190, 360], [1262, 385], [1300, 470], [1308, 540]];
function along(k) { // a point of the expressway in the cover photo, k from 0 to 1
  const n = (ROAD.length - 1) * clamp(k), i = Math.min(Math.floor(n), ROAD.length - 2);
  return [mix(ROAD[i][0], ROAD[i + 1][0], n - i), mix(ROAD[i][1], ROAD[i + 1][1], n - i)];
}
function sign(text, x, y, size, k) { // the blue board of an Indian expressway
  if (k <= 0) return;
  const w = measure(text, size) + size * 1.1, h = size * 1.75;
  g.save(); g.translate(mix(-w - 80, x, out5(k)), y); box(0, 0, w, h, 14, "#1552b8"); g.strokeStyle = WHITE; g.lineWidth = 5; g.beginPath(); g.roundRect(10, 10, w - 20, h - 20, 8); g.stroke();
  type(text, size * 0.55, h * 0.67, size); g.restore();
}
function speedCamera(x, y, k, flash) {
  if (k <= 0) return;
  g.save(); g.translate(x, y); g.scale(k, k);
  line(0, 0, 0, -92, WHITE, 7); box(-34, -142, 68, 50, 9, YELLOW); dot(0, -117, 15, INK); dot(4, -121, 5, WHITE); dot(0, 0, 9, WHITE);
  if (flash > 0) { g.globalAlpha = flash; g.globalCompositeOperation = "screen"; const f = g.createRadialGradient(0, -117, 4, 0, -117, 250); f.addColorStop(0, "#fff"); f.addColorStop(0.25, "rgba(255,240,200,.75)"); f.addColorStop(1, "rgba(255,230,180,0)"); g.fillStyle = f; g.fillRect(-260, -380, 520, 520); }
  g.restore();
}
function problem(t) {
  if (t < 3.16) {
    fill(INK);
    const grow = mix(1, 1.05, lin(t, 0, 3.2));
    g.save(); g.translate(W / 2, 430); g.scale(grow, grow); g.translate(-W / 2, -430);
    for (let i = 0; i < 10; i++) {
      const k = pop(t, -0.1 + i * 0.055, 0.25), hit = i < 7 ? lin(t, 1.02 + i * 0.09, 1.1 + i * 0.09) : 0;
      if (k <= 0) continue;
      const jump = i < 7 ? Math.sin(lin(t, 1.02 + i * 0.09, 1.3 + i * 0.09) * Math.PI) * 26 : 0;
      g.save(); g.translate(285 + i * 150, 540 - jump); g.scale(6.2 * k, 6.2 * k); g.translate(-12, -46); g.fillStyle = hit > 0.5 ? ORANGE : "#59616d"; g.fill(PERSON); g.restore();
    }
    g.restore();
    words([["7", 1.05, ORANGE], ["in", 1.45, ORANGE], ["10", 1.65, ORANGE], ["road", 1.94], ["deaths", 2.21]], W / 2, 800, 190, t, { align: "center" });
    type("are linked to speeding. India, 2025", W / 2, 880, 48, { wide: true, weight: 400, colour: GREY, align: "center", alpha: lin(t, 2.4, 2.7) });
    return;
  }
  if (t < 5.94) {
    fill(INK);
    const total = 1301, seen = Math.floor(total * out(lin(t, 3.2, 4.9)));
    g.fillStyle = "rgba(255,106,31,.42)";
    for (let i = 0; i < seen; i++) { const c = (i * 37) % 61, r = Math.floor(((i * 37) % 1342) / 61); g.fillRect(24 + c * 31.2, 18 + r * 47.6, 15, 15); }
    const k = pop(t, 3.2, 0.3), n = Math.round(130134 * out(lin(t, 3.25, 4.7)));
    g.save(); g.translate(W / 2, 560); const s = mix(1.35, 1, k) * mix(1, 1.05, lin(t, 3.5, 6)); g.scale(s, s); g.globalAlpha = clamp(k * 1.5);
    g.shadowColor = INK; g.shadowBlur = 60; const text = n.toLocaleString("en-IN"); type(text, 0, 70, 460, { align: "center" }); type(text, 0, 70, 460, { align: "center" }); g.restore();
    g.save(); g.shadowColor = INK; g.shadowBlur = 40; for (let i = 0; i < 3; i++) type("people, in a single year", W / 2, 790, 88, { align: "center", colour: YELLOW, alpha: lin(t, 4.55, 4.75) }); g.restore();
    type("one square stands for 100 people", W - 40, H - 30, 30, { wide: true, weight: 400, colour: GREY, align: "right", alpha: lin(t, 4.8, 5.1) });
    return;
  }
  if (t < 10.93) {
    const img = pic("/docs/deck/cover-plain.jpg"), s = img.width / 1920;
    const [x, y] = along(mix(0.2, 0.78, inout(lin(t, 5.7, 11.2))));
    const to = cover(img, x * s, (y + 30) * s, mix(2.5, 1.55, inout(lin(t, 5.9, 9.6))), 0.12);
    shade(0, 330, 0.75, 0); shade(H, 640, 0.85, 0);
    sign("Mumbai\u2013Pune Expressway", 70, 66, 84, lin(t, 6.3, 6.75));
    for (let i = 0; i < 6; i++) { const at = 8.0 + i * 0.13, [a, b] = to(...along(0.3 + i * 0.105).map((v) => v * s)); speedCamera(a, b, pop(t, at, 0.24), Math.exp(-Math.max(0, t - at - 0.12) * 7) * (t > at + 0.12 ? 1 : 0)); }
    words([["\u20b9100", 9.55, YELLOW], ["crore", 9.94, YELLOW], ["and more", 10.2, WHITE]], 76, 905, 190, t);
    return;
  }
  if (t < 12.5) {
    fill(YELLOW);
    words([["Did", 10.95], ["the", 11.12], ["trucks", 11.27]], 130, 430, 300, t, { colour: INK });
    words([["slow", 11.64], ["down?", 11.88]], 130, 770, 300, t, { colour: INK });
    g.fillStyle = INK; g.fillRect(0, 880, W, 200); for (let i = 0; i < 9; i++) { g.fillStyle = "#e9ecef"; g.fillRect(i * 260 - ((t * 500) % 260), 1058, 140, 8); }
    truck(mix(-300, 1500, lin(t, 10.9, 12.6)), 968, 1.5, null);
    return;
  }
  if (t < 13.72) {
    fill(INK);
    type("?", W / 2, 960, 1150, { align: "center", colour: "#232830", alpha: out(lin(t, 12.5, 12.7)) });
    words([["Nobody", 12.52], ["could", 13.0], ["say.", 13.2]], W / 2, 620, 260, t, { align: "center" });
    return;
  }
  fill(INK);
  const a = 150, fix = 1230, b = W - 150, k = out(lin(t, 13.75, 14.6));
  g.save(); g.beginPath(); g.rect(a - 10, 300, (fix - a) * k + 10, 400); g.clip(); g.strokeStyle = GREY; g.lineWidth = 5; g.setLineDash([26, 18]); g.strokeRect(a, 400, fix - a - 14, 190); g.restore();
  g.fillStyle = ORANGE; g.fillRect(fix + 14, 400, (b - fix - 14) * out(lin(t, 14.0, 14.7)), 190);
  line(fix, 330, fix, 660, WHITE, 6);
  type("speed cameras, July 2024", fix, 300, 52, { align: "center", wide: true });
  type("after", (fix + b) / 2, 522, 84, { align: "center", alpha: lin(t, 14.3, 14.6) });
  words([["no", 14.0], ["published", 14.28], ["speeds", 14.82]], (a + fix) / 2, 528, 112, t, { align: "center" });
  type("before", a, 380, 60, { colour: GREY });
}

// ---- how it works

function flash(t, at, colour) { const k = t < at ? 0 : Math.exp(-(t - at) * 8); if (k > 0.02) { g.save(); g.globalAlpha = k * 0.75; g.globalCompositeOperation = "screen"; fill(colour); g.restore(); } }
const SHOTS = [[BLUE, "Blue photo", "0 s"], [GREEN, "Green photo", "0.53 s later"], [RED, "Red photo", "1.01 s later"]];
function road(shift) { asphalt(shift, 300, 480); g.fillStyle = "#3a4a34"; g.fillRect(0, 0, W, 300); g.fillRect(0, 780, W, 300); g.fillStyle = "rgba(0,0,0,.18)"; for (let i = 0; i < 90; i++) { const x = ((rand(i) * (W + 200) - shift) % (W + 200) + W + 200) % (W + 200) - 100; g.beginPath(); g.arc(x, i % 2 ? 40 + rand(i + 50) * 210 : 830 + rand(i + 50) * 220, 16 + rand(i + 9) * 34, 0, 7); g.fill(); } line(0, 318, W, 318, "#e9ecef", 6); line(0, 762, W, 762, "#e9ecef", 6); for (let x = -((shift) % 220); x < W; x += 220) { g.fillStyle = "#e9ecef"; g.fillRect(x, 536, 120, 8); } }
function how(t) {
  if (t < 1.0) { orbit(6 + t * 2, { x: mix(1700, 1180, out(lin(t, -0.12, 0.8))), y: 270, beams: lin(t, 0.1, 0.9) }); words([["The", 0.0], ["satellite", 0.1], ["could.", 0.5, YELLOW]], 110, 860, 230, t); return; }
  const at = [1.68, 2.16, 2.8], where = (s) => 420 + (s - 1.68) * 640;
  if (t < 4.42) {
    road(0);
    at.forEach((a, i) => { if (t < a) return; truck(where(a), 650, 1.02, SHOTS[i][0], 0.95); const k = pop(t, a, 0.2), x = where(a), y = 470; g.save(); g.globalAlpha = clamp(k * 2); line(x, 585, x, y + 34, SHOTS[i][0], 5); type(SHOTS[i][1], x, y - 46, 62, { align: "center" }); type(SHOTS[i][2], x, y + 8, 42, { align: "center", wide: true, weight: 400, colour: "#dfe4ea" }); g.restore(); });
    if (t < 3.35) truck(where(t), 650, 1.02, null, t > 2.8 ? 1 - lin(t, 2.95, 3.35) : 1);
    at.forEach((a, i) => flash(t, a, SHOTS[i][0]));
    // the eye of the camera
    g.save(); g.strokeStyle = WHITE; g.lineWidth = 8; for (const [a, b] of [[60, 60], [W - 60, 60], [W - 60, H - 60], [60, H - 60]]) { const sx = a < W / 2 ? 1 : -1, sy = b < H / 2 ? 1 : -1; g.beginPath(); g.moveTo(a + sx * 90, b); g.lineTo(a, b); g.lineTo(a, b + sy * 90); g.stroke(); } g.restore();
    return;
  }
  const parked = t < 6.22, u = parked ? 0 : out(lin(t, 6.32, 7.35)), gap = 340 * u;
  road(parked ? 0 : (t - 6.22) * 420);
  if (parked) {
    const k = out(lin(t, 4.45, 5.2)), far = (1 - k) * 420;
    g.save(); g.globalCompositeOperation = "screen"; truck(960 - far, 650, 1.9, BLUE); truck(960, 650, 1.9, GREEN, 0.95); truck(960 + far, 650, 1.9, RED); g.restore();
    truck(960, 650, 1.9, null, lin(t, 5.1, 5.35));
    words([["Parked:", 4.5], ["looks", 5.2], ["normal", 5.5]], W / 2, 210, 170, t, { align: "center" });
    return;
  }
  if (t < 9.36) {
    const m = out(lin(t, 7.35, 7.75)); // trucks become dots
    SHOTS.forEach(([c], i) => { const x = 960 + (i - 1) * gap; truck(x, 650, mix(1.9, 1.2, u), c, 1 - m); if (m > 0) { g.save(); g.globalAlpha = m; dot(x, 650, mix(120, 74, m), c); g.restore(); } });
    words([["Moving:", 6.3], ["three", 7.33, YELLOW], ["dots", 7.6, YELLOW]], W / 2, 210, 170, t, { align: "center" });
    const k = out(lin(t, 8.42, 8.95));
    if (k > 0) { const a = 960 - gap, b = mix(a, 960 + gap, k); line(a, 800, a, 880, WHITE, 6); line(a, 840, b, 840, WHITE, 6); line(b, 800, b, 880, WHITE, 6); type("20 m in one second", 960, 990, 110, { align: "center", alpha: lin(t, 8.7, 8.9) }); }
    return;
  }
  const metres = mix(230, 200, lin(t, 9.36, 10.8));
  lit(metres, 1); reticle(150, 1);
  const p = pop(t, 9.62, 0.2); speed72(mix(1.5, 1, p), clamp(p * 1.6));
  type("The same truck, as the satellite saw it", 1184, 712, 36, { wide: true, weight: 400, colour: "#dfe4ea" });
}

// ---- the verdict

const nice = (iso) => new Date(iso + "T12:00:00Z").toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
function clip(name, n) { return `${BASE}clips/${name}/${String(Math.max(0, Math.round(n))).padStart(4, "0")}.jpg`; }
const swarmTime = (t) => (t < 6.9 ? mix(0, 1.3, lin(t, 3.75, 6.6)) : t < 8.7 ? mix(1.3, 2.6, lin(t, 6.95, 8.5)) : mix(2.6, 4.5, lin(t, 8.7, 10.4)));
function verdict(t) {
  const days = data.back;
  if (t < 3.66) {
    const n = clamp(Math.floor(days.length * inout(lin(t, 0.25, 3.45))), 0, days.length - 1), img = pic(`${BASE}back/${String(n).padStart(2, "0")}.jpg`);
    cover(img, img.width / 2, img.height / 2, 1.06 + 0.06 * lin(t, 0, 3.6));
    shade(H, 480, 0.94, 0);
    type(nice(days[n]), 90, 800, 190); type("\u25c0\u25c0", W - 90, 790, 120, { align: "right", colour: YELLOW, alpha: 0.6 + 0.4 * Math.sin(t * 22) });
    const at = (iso) => { const [y, m, d] = iso.split("-").map(Number); return 90 + ((y + (m - 1 + d / 31) / 12 - 2022.7) / 3.75) * (W - 180); };
    line(90, 985, W - 90, 985, "rgba(255,255,255,.35)", 6); const x = at(days[n]), fix = at("2024-07-19"); line(fix, 955, fix, 1015, ORANGE, 6); type("cameras", fix, 1052, 34, { align: "center", wide: true, colour: ORANGE }); line(x, 985, at(days[0]), 985, YELLOW, 10); dot(x, 985, 17, YELLOW);
    return;
  }
  if (t < 11.38) {
    const img = pic(clip("swarm", swarmTime(t) * 30)); fill("#0b0d10");
    if (img) { const z = t < 6.95 ? mix(1.55, 1.42, lin(t, 3.66, 6.95)) : mix(1.5, 1.06, inout(lin(t, 7.9, 9.2))); const cx = t < 6.95 ? 0.33 : mix(mix(0.33, 0.68, inout(lin(t, 6.9, 7.35))), 0.5, inout(lin(t, 7.9, 9.0))); cover(img, img.width * cx, img.height * mix(0.5, 0.52, lin(t, 8, 9)), z); }
    shade(H, 780, 0.92, 0);
    if (t > 8.2) { g.fillStyle = `rgba(11,13,16,${0.97 * lin(t, 8.2, 8.5)})`; g.fillRect(0, 838, W, H - 838); }
    const b = pop(t, 5.26, 0.25) * (1 - lin(t, 8.0, 8.2)), a = pop(t, 7.16, 0.25) * (1 - lin(t, 8.0, 8.2));
    if (t < 6.95) type("before", 100, 200, 220, { colour: "#6ea3ff", alpha: clamp(b * 1.5) }); else if (a > 0) type("after", W - 100, 200, 220, { colour: "#ff8d55", align: "right", alpha: clamp(a * 1.5) });
    if (t > 8.36) { const n = Math.round(mix(0, data.seen, out(lin(t, 8.38, 9.6)))); type(`${n.toLocaleString("en-IN")} trucks and buses`, 90, 965, 130, { alpha: lin(t, 8.36, 8.5) }); type("52 km in three parts, 2,020 of them shown", 92, 1022, 34, { wide: true, weight: 400, colour: GREY, alpha: lin(t, 9.3, 9.5) }); }
    for (let i = 0; i < 6; i++) { const k = pop(t, 10.4 + i * 0.09, 0.2); if (k <= 0) continue; const x = W - 560 + i * 96; g.save(); g.translate(x, 922); g.scale(k, k); dot(0, 0, 40, GREEN); g.strokeStyle = WHITE; g.lineWidth = 9; g.lineCap = "round"; g.lineJoin = "round"; g.beginPath(); g.moveTo(-16, 1); g.lineTo(-4, 14); g.lineTo(18, -13); g.stroke(); g.restore(); }
    type("no slow-down, measured six ways", W - 80, 1022, 34, { align: "right", wide: true, weight: 400, colour: GREY, alpha: lin(t, 10.9, 11.05) });
    return;
  }
  const no = t < 12.1;
  fill(no ? ORANGE : INK);
  if (no) { const k = pop(t, 11.62, 0.2); g.save(); g.translate(W / 2, H / 2); g.scale(mix(2, 1, k), mix(2, 1, k)); g.globalAlpha = clamp(k * 1.5); type("No.", 0, 250, 720, { align: "center" }); g.restore(); return; }
  words([["They", 12.1], ["did", 12.24], ["not", 12.42, ORANGE], ["slow", 12.68], ["down.", 12.95]], W / 2, 470, 188, t, { align: "center" });
  const bar = (x, v, colour, name, at) => { const k = out(lin(t, at, at + 0.35)), h = 270 * k * (v / 70); g.fillStyle = colour; g.fillRect(x, 960 - h, 330, h); type(`${Math.round(v)} km/h`, x + 165, 960 - h + 92, 88, { align: "center", alpha: k }); type(name, x + 165, 1025, 44, { align: "center", wide: true, weight: 400, colour: GREY, alpha: k }); };
  bar(570, data.before, BLUE, "before the cameras", 12.5); bar(1020, data.after, ORANGE, "after the cameras", 12.85);
}

// ---- try any highway

function india(t, x, y, size, alpha = 1) {
  const m = data.map, k = size / m.height; g.save(); g.globalAlpha = alpha; g.translate(x, y); g.scale(k, k);
  g.fillStyle = "#262c35"; g.strokeStyle = "#5b6470"; g.lineWidth = 1.4 / k; for (const p of data.land) { g.fill(p); g.stroke(p); }
  g.lineWidth = 3.2 / k; g.strokeStyle = YELLOW; g.lineCap = "round"; g.lineJoin = "round";
  for (const [p, long] of data.roads) { g.setLineDash([long * out(lin(t, 0.15, 1.5)), 9999]); g.stroke(p); }
  g.restore();
}
function plate(text, y, alpha = 1) { g.save(); g.globalAlpha = alpha; const w = measure(text, 40, true, 500) + 76; box(W / 2 - w / 2, y, w, 66, 33, "rgba(255,255,255,.96)"); type(text, W / 2, y + 47, 40, { align: "center", colour: INK, wide: true, weight: 500 }); g.restore(); }
function shotAt(kind, k) { const list = data.live.shots.map((s, i) => [s, i]).filter(([s]) => s.kind === kind); return list[clamp(Math.floor(k * list.length), 0, list.length - 1)][1]; }
function runAt(sec) { let best = 0; data.live.shots.forEach((s, i) => { if (s.kind === "run" && s.at <= sec) best = i; }); return best || shotAt("run", 0); }
function liveShot(t) {
  if (t < 2.55) return shotAt("type", lin(t, 1.62, 2.4));
  if (t < 3.12) return shotAt("chosen", 0);
  if (t < 5.5) return runAt(lin(t, 3.12, 5.5) * data.live.seconds);
  if (t < 6.8) return shotAt("result", 0);
  return shotAt("chart", lin(t, 6.8, 8.7) * 0.98);
}
function live(t) {
  if (t < 1.56) {
    fill(INK); const s = mix(1.12, 1, out(lin(t, -0.12, 1.5))); g.save(); g.translate(1530, 540); g.scale(s, s); g.translate(-1530, -540); india(t, 1150, 100, 880); g.restore();
    words([["Now", 0.0], ["try", 0.3]], 100, 460, 215, t); words([["any", 0.63, YELLOW], ["highway", 0.9, YELLOW]], 100, 680, 215, t); return;
  }
  const img = pic(clip("live", liveShot(t))); fill("#0b0d10"); if (!img) return;
  const b = data.live.button, sx = img.width / 1280, bx = (b.x + b.width / 2) * sx, by = (b.y + b.height / 2) * sx;
  const z = t < 3.12 ? mix(1.45, 1.75, inout(lin(t, 1.56, 3))) : t < 5.5 ? 1.0 : mix(1.0, 1.05, lin(t, 5.5, 8.7));
  const cx = t < 3.12 ? 0.7 : 0.5, cy = t < 3.12 ? 0.45 : 0.5;
  const to = cover(img, img.width * cx, img.height * cy, z);
  if (t > 2.35 && t < 3.3) { const [x, y] = to(bx, by), press = Math.max(0, 1 - Math.abs(t - 2.98) / 0.12), k = lin(t, 2.35, 2.8); const px = mix(x + 420, x, out(k)), py = mix(y + 330, y, out(k)); if (press > 0) { g.strokeStyle = `rgba(255,255,255,${press})`; g.lineWidth = 6; g.beginPath(); g.arc(x, y, 60 * (1.4 - press), 0, 7); g.stroke(); } g.save(); g.translate(px, py); g.scale(2.1 - press * 0.3, 2.1 - press * 0.3); g.fillStyle = WHITE; g.strokeStyle = INK; g.lineWidth = 1.6; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, 22); g.lineTo(6, 16.5); g.lineTo(10, 25); g.lineTo(14, 23); g.lineTo(10, 15); g.lineTo(18, 15); g.closePath(); g.fill(); g.stroke(); g.restore(); }
  plate("flyover-india.vercel.app", 34);
  if (t > 3.12 && t < 5.5) type(`speeded up ${Math.round(data.live.seconds / 2.38)} times`, W - 50, H - 170, 36, { align: "right", wide: true, weight: 400, colour: GREY });
  if (t > 6.85) {
    const k = out5(lin(t, 6.9, 7.3)); shade(H, 480, 0.95 * k, 0);
    g.save(); g.translate(mix(-900, 0, k), 0); box(80, 690, measure(`${data.live.speed} km/h`, 230) + 90, 300, 22, YELLOW); type(`${data.live.speed} km/h`, 120, 880, 230, { colour: INK }); type("trucks and buses, NH-50 near Vanageri", 124, 946, 36, { wide: true, weight: 500, colour: INK }); g.restore();
  }
  if (t > 5.5 && t < 6.85) { const k = pop(t, 5.52, 0.22); g.save(); g.translate(W / 2, 880); g.scale(k, k); box(-270, -85, 540, 150, 20, YELLOW); type(`${Math.round(data.live.seconds)} seconds`, 0, 32, 116, { align: "center", colour: INK }); g.restore(); }
}

// ---- the next fix

function next(t) {
  if (t < 7.62) {
    const n = lin(t, -0.12, 5.0) * 154, img = pic(clip("unroll", n)); fill("#0b0d10"); if (!img) return;
    cover(img, img.width * mix(0.5, 0.8, inout(lin(t, 5.35, 6.15))), img.height * mix(0.42, 0.34, inout(lin(t, 1.6, 2.6))), mix(1.0, 1.32, inout(lin(t, 1.5, 3.2))));
    shade(H, 560, 0.97, 0); g.fillStyle = "rgba(10,12,15,.93)"; g.fillRect(0, 720, W, 360);
    if (t < 1.75) words([["Every", 0.7], ["kilometre", 0.96, YELLOW]], 90, 930, 190, t);
    else if (t < 5.52) {
      const a = pop(t, 2.3, 0.22), b = pop(t, 4.32, 0.22);
      g.save(); g.globalAlpha = clamp(a * 1.5); type(String(data.inside), 90, 965, mix(400, 270, a), { colour: ORANGE }); type("km/h between", 390, 870, 78); type("the houses", 390, 955, 78); g.restore();
      g.save(); g.globalAlpha = clamp(b * 1.5); type(String(data.outside), 1010, 965, mix(400, 270, b)); type("km/h on", 1310, 870, 78); type("open road", 1310, 955, 78); g.restore();
    } else {
      const k = pop(t, 6.2, 0.3), pulse = 1 + 0.05 * Math.sin((t - 6.2) * 9);
      if (k > 0) { g.save(); g.globalAlpha = clamp(k * 1.5); g.strokeStyle = YELLOW; g.lineWidth = 12; g.beginPath(); g.ellipse(1480, 575, 235 * k * pulse, 122 * k * pulse, 0, 0, 7); g.stroke(); const w = measure("Tamalwadi", 74) + 60; box(1590 - w / 2, 318, w, 104, 16, YELLOW); type("Tamalwadi", 1590, 396, 74, { align: "center", colour: INK }); g.restore(); }
      words([["The", 5.6], ["next", 6.2, YELLOW], ["fix", 6.55, YELLOW], ["belongs", 6.8], ["here", 7.05]], 90, 930, 168, t);
    }
    return;
  }
  fill(YELLOW);
  const img = pic(`${BASE}clips/stills/brief.jpg`), k = out5(lin(t, 7.62, 8.35)), w = 860, h = (w * img.height) / img.width;
  g.save(); g.translate(1420, mix(1900, 640 - 60 * lin(t, 8.3, 10.2), k)); g.rotate(mix(0.22, 0.035, k)); g.shadowColor = "rgba(0,0,0,.35)"; g.shadowBlur = 60; g.shadowOffsetY = 26; g.drawImage(img, -w / 2, -470, w, h); g.restore();
  words([["One", 7.66], ["click.", 8.0]], 100, 480, 215, t, { colour: INK }); words([["One", 8.3], ["page.", 8.68]], 100, 700, 215, t, { colour: INK });
  type("for the District Highway Safety Task Force", 104, 790, 38, { wide: true, weight: 500, colour: INK, alpha: lin(t, 9.15, 9.4) });
}

// ---- can you trust it?

function trust(t) {
  if (t < 1.02) { fill(YELLOW); words([["Can", 0], ["you", 0.17], ["trust", 0.32], ["it?", 0.66]], W / 2, 640, 268, t, { align: "center", colour: INK }); return; }
  if (t < 5.58) {
    road((1 - Math.exp(-(t - 1) * 0.9)) * 1100);
    const slow = lin(t, 1.3, 3.2); for (let i = 0; i < 5; i++) { const lane = i % 2 ? 650 : 430, x = ((i * 470 + (t - 1) * mix(620, 260, slow) * 1) % 2500) - 250; truck(x, lane, 1.15, null); }
    g.fillStyle = "rgba(13,16,20,.74)"; g.fillRect(0, 0, W, H);
    type("real traffic, made slower by", 150, 330, 56, { wide: true, weight: 400, alpha: lin(t, 1.6, 1.9) });
    const a = pop(t, 3.12, 0.2); if (a > 0) { g.save(); g.globalAlpha = clamp(a * 1.6); type("5.0", 150, 640, mix(480, 330, a)); type("km/h", 590, 640, 110, { colour: GREY }); g.restore(); }
    type("FLYOVER measured", 1050, 330, 56, { wide: true, weight: 400, alpha: lin(t, 3.8, 4.0) });
    const b = pop(t, 4.33, 0.2); if (b > 0) { g.save(); g.globalAlpha = clamp(b * 1.6); type(data.five, 1050, 640, mix(480, 330, b), { colour: YELLOW }); type("km/h", 1470, 640, 110, { colour: GREY }); g.restore(); }
    type("average of 6 Indian roads, 360 tries. Never once \u201cfaster\u201d", 150, 790, 46, { wide: true, weight: 400, colour: "#dfe4ea", alpha: lin(t, 4.9, 5.1) });
    return;
  }
  fill(INK);
  type("trucks and buses on the same mornings, average", 150, 190, 54, { wide: true, weight: 400, colour: GREY, alpha: lin(t, 5.6, 5.9) });
  const bar = (y, v, colour, name, at, start) => { type(name, 150, y - 26, 70, { alpha: lin(t, start, start + 0.2) }); const k = out(lin(t, at - 0.1, at + 0.35)); g.fillStyle = "#262c35"; g.fillRect(150, y, 1620, 170); g.fillStyle = colour; g.fillRect(150, y, (1620 * v * k) / 100, 170); if (k > 0.35) type(`${Math.round(v * k)} km/h`, 150 + (1620 * v * k) / 100 - 34, y + 122, 130, { align: "right" }); };
  bar(380, data.sensor, BLUE, "Road sensors in Finland", 7.5, 5.62); bar(730, data.satellite, ORANGE, "The satellite", 9.3, 8.5);
}

// ---- what it is worth, and what comes next

function impact(t) {
  if (t < 4.36) {
    fill(INK);
    const now = data.now, target = data.target, x = (v) => 1010 + ((v - 40) / 30) * 820, y = (v) => 850 - ((v / now) ** 4 / 2.2) * 640, speed = mix(now, target, inout(lin(t, 0.35, 1.75)));
    g.save(); g.beginPath(); g.moveTo(x(40), 850); for (let v = 40; v <= speed; v += 0.5) g.lineTo(x(v), y(v)); g.lineTo(x(speed), y(speed)); g.lineTo(x(speed), 850); g.closePath(); g.fillStyle = "rgba(255,106,31,.28)"; g.fill();
    g.strokeStyle = WHITE; g.lineWidth = 9; g.lineCap = "round"; g.beginPath(); for (let v = 40; v <= 70; v += 0.5) v === 40 ? g.moveTo(x(v), y(v)) : g.lineTo(x(v), y(v)); g.stroke(); g.restore();
    line(1000, 850, 1840, 850, GREY, 4); for (const v of [40, 50, 60, 70]) type(String(v), x(v), 905, 40, { align: "center", wide: true, weight: 400, colour: GREY });
    type("average speed, km/h", 1840, 955, 34, { align: "right", wide: true, weight: 400, colour: GREY }); type("risk of a deadly crash", 1010, 200, 46, { wide: true, weight: 400, colour: GREY });
    line(x(speed), y(speed), x(speed), 850, ORANGE, 5, [14, 12]); dot(x(speed), y(speed), 24, ORANGE); type(`${Math.round(speed)}`, x(speed), y(speed) - 48, 84, { align: "center" });
    words([["5", 0.0, YELLOW], ["km/h", 0.35, YELLOW], ["less", 1.15]], 110, 420, 190, t);
    const k = pop(t, 1.8, 0.22); if (k > 0) { g.save(); g.globalAlpha = clamp(k * 1.5); type(`\u2212${data.less}%`, 100, 760, mix(520, 380, k), { colour: ORANGE }); type("risk of a deadly crash", 110, 870, 86, { alpha: lin(t, 2.8, 3.0) }); g.restore(); }
    return;
  }
  if (t < 5.42) { fill(YELLOW); words([["What", 4.4], ["comes", 4.64], ["next?", 4.98]], W / 2, 640, 268, t, { align: "center", colour: INK }); return; }
  const img = pic("/docs/deck/cover-plain.jpg"); cover(img, img.width * mix(0.42, 0.58, lin(t, 5.4, 11.4)), img.height * 0.42, mix(1.5, 1.25, lin(t, 5.4, 11.4)), 0.62);
  [["1 hour", "with a speed gun", 5.46], ["90 days", "on one corridor", 7.56], ["\u20b91 lakh", "for the whole pilot", 9.5]].forEach(([big, small, at], i) => {
    const k = out5(lin(t, at, at + 0.4)); if (k <= 0) return; const y = 130 + i * 290;
    g.save(); g.translate(mix(-W, 0, k), 0); box(110, y, 1700, 246, 18, i === 0 ? YELLOW : i === 1 ? WHITE : ORANGE); const tone = i === 2 ? WHITE : INK; type(big, 170, y + 190, 200, { colour: tone }); type(small, 900, y + 172, 108, { colour: tone }); g.restore();
  });
}

function end(t) {
  const img = pic("/docs/deck/cover-plain.jpg"), s = img.width / 1920, z = mix(3.2, 1, out(lin(t, -0.12, 3.2)));
  const to = cover(img, mix(1041, 960, lin(z, 3.2, 1)) * s, mix(393, 540, lin(z, 3.2, 1)) * s, z);
  shade(H, 380, 0.94, 0); shade(0, 200, 0.5, 0);
  const last = lin(t, 5.0, 5.35);
  data.cover.trucks.forEach((m, i) => { const [x, y] = to(m.x * s, m.y * s), k = pop(t, 0.5 + i * 0.12, 0.2) * (1 - last); if (k <= 0) return; g.save(); g.globalAlpha = clamp(k); g.strokeStyle = WHITE; g.lineWidth = 4; g.beginPath(); g.arc(x, y, 14, 0, 7); g.stroke(); const d = m.up ? -1 : 1; line(x, y + d * 14, x, y + d * 52, WHITE, 3); type(`${m.speed}${i === 0 ? " km/h" : ""}`, x, y + (m.up ? -62 : 92), 40, { align: "center", wide: true }); g.restore(); });
  g.save(); g.globalAlpha = 1 - last;
  words([["India", 0.0], ["has", 0.3], ["thousands", 0.5], ["of", 0.95], ["flyovers.", 1.08]], 100, 810, 142, t);
  words([["This", 2.02], ["one", 2.32], ["is", 2.52], ["786", 2.66, YELLOW], ["km", 4.02, YELLOW], ["up.", 4.66, YELLOW]], 100, 975, 142, t);
  g.restore();
  if (last <= 0) return;
  g.save(); g.globalAlpha = last; g.fillStyle = "rgba(10,12,15,.8)"; g.fillRect(0, 0, W, H); g.restore();
  const k = pop(t, 5.05, 0.3); g.save(); g.translate(W / 2, 470); g.scale(mix(1.25, 1, k), mix(1.25, 1, k)); g.globalAlpha = clamp(k * 1.5); const w = measure("FLY", 250) + 250 * 0.95 + measure("VER", 250); logo(-w / 2, 40, 250); g.restore();
  plate("flyover-india.vercel.app", 590, lin(t, 5.35, 5.6));
  type("Tanmay Agarwal, Masters\u2019 Union University. Road Safety Hackathon 2027", W / 2, 760, 42, { align: "center", wide: true, weight: 400, alpha: lin(t, 5.5, 5.8) });
  type("Contains modified Copernicus Sentinel data 2022 to 2026. Music: Close Up, Mixkit. The voice is computer generated.", W / 2, 1020, 27, { align: "center", wide: true, weight: 400, colour: GREY, alpha: lin(t, 5.6, 5.9) });
}

// ---- words at the bottom

const SILENT = { hook: [[-1, 1.9]], problem: [[-1, 5.95], [9.0, 99]], how: [[-1, 1.0], [8.1, 9.36]], verdict: [[8.2, 99]], live: [[-1, 1.55], [5.5, 99]], next: [[-1, 99]], trust: [[-1, 1.05]], impact: [[-1, 99]], end: [[-1, 99]] };
function groups(scene) {
  const tokens = scene.text.split(/\s+/), list = []; let line = [], k = 0;
  for (const w of scene.words) {
    const clean = (s) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
    while (k < tokens.length && clean(tokens[k]) !== clean(w.word)) k++;
    line.push({ ...w, text: (tokens[k] ?? w.word).replace(/[.,?!]$/, "") });
    const stop = /[.,?!]$/.test(tokens[k] ?? ""); k++;
    if (stop || line.map((x) => x.text).join(" ").length > 27) { list.push(line); line = []; }
  }
  if (line.length) list.push(line);
  return list;
}
function captions(scene, t, score) {
  if ((SILENT[scene.id] ?? []).some(([a, b]) => score >= a && score < b)) return;
  const now = scene.groups.findIndex((l, i) => t >= l[0].at - 0.06 && t < (scene.groups[i + 1]?.[0].at ?? l.at(-1).end + 0.25) - 0.06); if (now < 0) return;
  const l = scene.groups[now], size = 58, gap = 15, wide = l.reduce((s, w) => s + measure(w.text, size, true) + gap, -gap);
  let x = W / 2 - wide / 2; const y = scene.id === "verdict" && score < 3.66 ? 915 : 1010; box(x - 30, y - 62, wide + 60, 88, 16, "rgba(10,12,15,.86)");
  for (const w of l) x += type(w.text, x, y, size, { wide: true, colour: t >= w.at - 0.04 ? (t < w.end + 0.1 ? YELLOW : WHITE) : "rgba(255,255,255,.55)" }) + gap;
}

// ---- the film as a whole

/** From the time in the real voice to the time in the score, and back. Straight lines between the words. */
function stretch(list, x, from, to) {
  if (x <= list[0][from]) return list[0][to] + (x - list[0][from]);
  for (let i = 1; i < list.length; i++) if (x < list[i][from]) { const [a, b] = [list[i - 1], list[i]]; return mix(a[to], b[to], (x - a[from]) / Math.max(b[from] - a[from], 1e-6)); }
  return list.at(-1)[to] + (x - list.at(-1)[from]);
}

const SCENES = { hook, problem, how, verdict, live, next, trust, impact, end };
const CUTS = { hook: [1.98], problem: [3.16, 5.94, 10.93, 12.5, 13.72], how: [1.0, 4.42, 6.22, 9.36], verdict: [3.66, 11.38, 12.1], live: [1.56, 3.12, 5.5], next: [7.62], trust: [1.02, 5.58], impact: [4.36, 5.42], end: [] };
let plan;

/** The sounds: second, name, loudness. */
function cues() {
  const list = [], add = (id, at, name, loud = 1) => { const s = plan.find((q) => q.id === id); list.push([s.start + stretch(s.pairs, at, 0, 1), name, loud]); };
  add("hook", -0.12, "dive"); add("hook", 0.97, "boom"); add("hook", 1.9, "whoosh"); add("hook", 4.2, "rise", 0.7);
  for (let i = 0; i < 7; i++) add("problem", 1.02 + i * 0.09, "pop", 0.8); add("problem", 3.2, "boom", 0.7); add("problem", 5.85, "whoosh"); for (let i = 0; i < 6; i++) add("problem", 8.12 + i * 0.13, "shutter", 0.55); add("problem", 9.55, "boom", 0.5); add("problem", 10.93, "hit"); add("problem", 11.64, "hit", 0.8); add("problem", 12.5, "boom", 0.8); add("problem", 13.72, "swish");
  add("how", -0.1, "whoosh"); [1.68, 2.16, 2.8].forEach((a, i) => add("how", a, `shutter${i}`)); add("how", 4.42, "swish"); add("how", 6.22, "whoosh", 0.7); add("how", 7.33, "pop"); add("how", 7.45, "pop"); add("how", 7.6, "pop"); add("how", 9.36, "hit"); add("how", 9.62, "boom", 0.8);
  add("verdict", 0.1, "rewind"); add("verdict", 3.6, "whoosh"); add("verdict", 3.9, "rain", 0.8); add("verdict", 7.0, "swish"); for (let i = 0; i < 6; i++) add("verdict", 10.4 + i * 0.09, "pop", 0.8); add("verdict", 11.38, "hit"); add("verdict", 11.62, "boom"); add("verdict", 12.1, "hit", 0.8);
  add("live", -0.1, "whoosh"); add("live", 1.6, "type", 0.9); add("live", 2.98, "click"); add("live", 3.12, "rise", 0.7); add("live", 5.5, "boom", 0.7); add("live", 6.75, "swish"); add("live", 7.0, "rain", 0.6);
  add("next", -0.1, "whoosh"); add("next", 2.3, "hit", 0.6); add("next", 4.32, "hit", 0.6); add("next", 6.2, "pop"); add("next", 7.62, "whoosh"); add("next", 8.0, "click");
  add("trust", -0.1, "hit"); add("trust", 1.0, "brake", 0.8); add("trust", 3.12, "boom", 0.6); add("trust", 4.33, "boom", 0.8); add("trust", 5.55, "swish"); add("trust", 7.45, "hit", 0.6); add("trust", 9.25, "hit", 0.6);
  add("impact", -0.1, "whoosh"); add("impact", 1.8, "boom"); add("impact", 4.36, "hit"); add("impact", 5.46, "whoosh"); add("impact", 7.56, "whoosh"); add("impact", 9.5, "whoosh");
  add("end", -0.1, "whoosh"); add("end", 2.66, "hit", 0.7); add("end", 5.05, "boom");
  return list;
}

const spare = new OffscreenCanvas(W, H), other = spare.getContext("2d", { alpha: false });
async function need(scene, t) {
  const id = scene.id, list = [];
  if (id === "verdict" && t >= 3.6 && t < 11.45) list.push(clip("swarm", swarmTime(t) * 30));
  if (id === "live" && t >= 1.5) list.push(clip("live", liveShot(t)));
  if (id === "next" && t < 7.7) list.push(clip("unroll", lin(t, -0.12, 5.0) * 154));
  await Promise.all(list.map(load));
}
/** Paint the film at second T. */
window.draw = async (T) => {
  const i = Math.max(0, plan.findIndex((s) => T < s.until)), scene = plan[i], real = T - scene.start, t = stretch(scene.pairs, real, 1, 0);
  await need(scene, t);
  g = main; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1;
  SCENES[scene.id](t);
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1;
  // Each cut lands with a small push: the new picture is a little too large and settles at once.
  const since = Math.min(t + plan0.lead, ...CUTS[scene.id].map((c) => (t >= c ? t - c : 99)));
  if (since < 0.2 && T > 0.2) { const z = 1 + 0.07 * (1 - out(since / 0.2)); other.drawImage(canvas, 0, 0); main.drawImage(spare, (W - W * z) / 2, (H - H * z) / 2, W * z, H * z); }
  captions(scene, real, t);
  const over = plan0.seconds - T; if (over < 0.5) { g.fillStyle = `rgba(0,0,0,${1 - over / 0.5})`; g.fillRect(0, 0, W, H); }
  return true;
};
window.frame = async (T, quality = 0.94) => { await draw(T); return canvas.toDataURL("image/jpeg", quality).slice(23); };

let plan0;
window.ready = (async () => {
  const json = async (p) => (await fetch(p)).json();
  const [score, p, flight, truckData, days, coverData, map, camera, homes, proof, liveData] = await Promise.all(["score.json", "work/plan.json", "work/flight.json", "/docs/deck/truck.json", "work/back.json", "/docs/deck/cover.json", "/web/public/data/map.json", "/web/public/data/roads/mumbai-pune.json", "/web/public/data/villages.json", "/web/public/data/proof.json", "work/clips/live/live.json"].map(json));
  plan0 = p; plan = p.scenes; plan.forEach((s) => { s.groups = groups(s); s.pairs = s.words.map((w, i) => [score[s.id][i][1], w.at]); });
  const five = proof.brakes.filter((r) => r.slowed === 5), who = proof.sensors.who, now = Math.round(homes.between_houses.average);
  Object.assign(data, { flight, truck: truckData, back: days, cover: coverData, map, live: liveData, before: camera.settled.before, after: camera.settled.after, seen: camera.settled.places.reduce((n, q) => n + q.vehicles_before + q.vehicles_after, 0),
    inside: now, outside: Math.round(homes.open_road.average), five: (-five.reduce((n, r) => n + r.measured, 0) / five.length).toFixed(1), sensor: who.sensor, satellite: who.satellite, now, target: now - 5, less: Math.round((1 - ((now - 5) / now) ** 4) * 100) });
  data.live.speed = data.live.facts.match(/average (\d+)/)[1];
  data.land = map.land.filter((d) => d.length > 200).map((d) => new Path2D(d));
  data.roads = Object.values(map.roads).map((d) => { const s = document.createElementNS("http://www.w3.org/2000/svg", "path"); s.setAttribute("d", d); return [new Path2D(d), s.getTotalLength()]; });
  await Promise.all([BASE + "far.jpg", BASE + "near.jpg", "/docs/deck/cover-plain.jpg", BASE + "clips/stills/brief.jpg", ...days.map((_, i) => `${BASE}back/${String(i).padStart(2, "0")}.jpg`)].map(load));
  for (const stretch of ["condensed", "normal"]) { main.font = "600 40px Bahnschrift"; main.fontStretch = stretch; main.fillText("a", 0, 0); }
  return { seconds: p.seconds, cues: cues() };
})();
