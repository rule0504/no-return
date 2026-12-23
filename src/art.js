/* ============================================================
   돌이킬 수 없는 길 (NO RETURN) — art.js
   Bold ink outline + 2D cel-shaded procedural art
   ============================================================ */
'use strict';
const INK = '#0a0709';

function _ink(ctx, w) { ctx.strokeStyle = INK; ctx.lineWidth = w; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; }
function _poly(ctx, pts, fill, lw) {
  ctx.beginPath();
  ctx.moveTo(pts[0], pts[1]);
  for (let i = 2; i < pts.length; i += 2) ctx.lineTo(pts[i], pts[i + 1]);
  ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (lw !== 0) { _ink(ctx, lw == null ? 3 : lw); ctx.stroke(); }
}
function _circ(ctx, x, y, r, fill, lw) {
  ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (lw !== 0) { _ink(ctx, lw == null ? 3 : lw); ctx.stroke(); }
}
function _ell(ctx, x, y, rx, ry, fill, lw) {
  ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (lw !== 0) { _ink(ctx, lw == null ? 3 : lw); ctx.stroke(); }
}
function _rr(ctx, x, y, w, h, r, fill, lw) {
  ctx.beginPath();
  ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r); ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h); ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (lw !== 0) { _ink(ctx, lw == null ? 3 : lw); ctx.stroke(); }
}
function _seed(n) { let s = n >>> 0 || 1; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
function _glow(ctx, col, blur) { ctx.shadowColor = col; ctx.shadowBlur = blur; }
function _noGlow(ctx) { ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; }

/* ============================================================
   RASTER SPRITES (high-quality keyed art packed into assets.js)
   ============================================================ */
const GFX = {};
let GFX_READY = false;
function loadGfx(done) {
  const keys = (typeof ASSET_URI !== 'undefined') ? Object.keys(ASSET_URI) : [];
  if (!keys.length) { GFX_READY = true; if (done) done(); return; }
  let left = keys.length;
  const fin = () => { if (--left <= 0) { GFX_READY = true; if (done) done(); } };
  keys.forEach(k => { const im = new Image(); im.onload = () => { GFX[k] = im; fin(); }; im.onerror = fin; im.src = ASSET_URI[k]; });
}
/* draw sprite anchored at feet center (x,y); h = display height in current ctx units */
function drawSprite(ctx, key, x, y, h, dir, o) {
  const img = GFX[key]; if (!img) return false;
  o = o || {};
  const w = h * img.width / img.height;
  ctx.save();
  ctx.translate(x, y);
  if (o.rot) ctx.rotate(o.rot);
  ctx.scale((dir || 1) * (o.sx || 1), (o.sy || 1));
  if (o.alpha != null) ctx.globalAlpha *= o.alpha;
  ctx.drawImage(img, -w / 2, -h + (o.yOff || 0), w, h);
  ctx.restore();
  return true;
}
function sprImg(key) { return GFX[key] || null; }
/* tinted silhouette cache (ghost afterimages, rim glow, hit flash) */
const _tintCache = {};
function tintSprite(key, col) {
  const k = key + '|' + col;
  if (_tintCache[k] !== undefined) return _tintCache[k];
  const img = GFX[key]; if (!img) return (_tintCache[k] = null);
  const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
  const c = cv.getContext('2d');
  c.drawImage(img, 0, 0);
  c.globalCompositeOperation = 'source-in'; c.fillStyle = col; c.fillRect(0, 0, cv.width, cv.height);
  return (_tintCache[k] = cv);
}
/* draw a tinted silhouette of a sprite anchored at feet center */
function drawTinted(ctx, key, col, x, y, h, dir, o) {
  const img = tintSprite(key, col); if (!img) return false;
  o = o || {};
  const w = h * img.width / img.height;
  ctx.save(); ctx.translate(x, y);
  if (o.rot) ctx.rotate(o.rot);
  ctx.scale((dir || 1) * (o.sx || 1), (o.sy || 1));
  if (o.alpha != null) ctx.globalAlpha *= o.alpha;
  if (o.add) ctx.globalCompositeOperation = 'lighter';
  ctx.drawImage(img, -w / 2, -h + (o.yOff || 0), w, h);
  ctx.restore(); return true;
}
/* procedural texture pattern helper (cached) */
const _patCache = {};
function texPattern(c, key, scale) {
  const img = GFX[key]; if (!img) return null;
  const k = key + '@' + scale;
  if (!_patCache[k]) _patCache[k] = c.createPattern(img, 'repeat');
  const p = _patCache[k];
  if (p.setTransform) { try { p.setTransform(new DOMMatrix([scale, 0, 0, scale, 0, 0])); } catch (e) { } }
  return p;
}

/* ============================================================
   SURVIVOR (2등신 SD) — feet at (0,0), height ≈ 62
   ============================================================ */
function drawSurvivor(ctx, cls, o) {
  o = o || {};
  const t = o.t || 0, pal = cls.pal;
  const moving = !!o.moving;
  const bob = moving ? Math.abs(Math.sin(t * 11)) * -2.2 : Math.sin(t * 2.2) * 0.8;
  const step = moving ? Math.sin(t * 11) : 0;
  const dir = o.dir || 1; // 1 right, -1 left

  ctx.save();
  if (o.scale) ctx.scale(o.scale, o.scale);
  ctx.translate(0, bob);
  // shadow is drawn by caller (world) — no here

  // ---- legs / boots ----
  const legL = step * 3.2, legR = -step * 3.2;
  _rr(ctx, -10 + legL * .5, -11 - Math.max(0, legL), 9, 11, 3, pal.cloak2, 3.2);
  _rr(ctx, 2 + legR * .5, -11 - Math.max(0, legR), 9, 11, 3, pal.cloak2, 3.2);

  // ---- cloak bell ----
  const cloak = () => {
    ctx.beginPath();
    ctx.moveTo(-11, -38);
    ctx.quadraticCurveTo(-19, -22, -18, -5);
    ctx.lineTo(-6, -2); ctx.lineTo(0, -5); ctx.lineTo(6, -2); ctx.lineTo(18, -5);
    ctx.quadraticCurveTo(19, -22, 11, -38);
    ctx.closePath();
  };
  cloak(); ctx.fillStyle = pal.cloak; ctx.fill();
  // cel shade (right side)
  ctx.save(); cloak(); ctx.clip();
  ctx.fillStyle = pal.cloak2;
  ctx.beginPath(); ctx.moveTo(2, -42); ctx.lineTo(24, -42); ctx.lineTo(24, 2); ctx.lineTo(-1, 2);
  ctx.quadraticCurveTo(3, -20, 2, -42); ctx.closePath(); ctx.fill();
  // highlight rim
  ctx.fillStyle = '#ffffff1c';
  ctx.beginPath(); ctx.moveTo(-15, -34); ctx.quadraticCurveTo(-19, -18, -16, -6); ctx.lineTo(-11, -7); ctx.quadraticCurveTo(-13, -20, -10, -34); ctx.closePath(); ctx.fill();
  // blood hem
  ctx.fillStyle = '#6d1016aa';
  ctx.beginPath(); ctx.moveTo(-18, -9); ctx.lineTo(18, -9); ctx.lineTo(18, -3); ctx.lineTo(-18, -3); ctx.closePath(); ctx.fill();
  ctx.restore();
  cloak(); _ink(ctx, 3.4); ctx.stroke();

  // ---- belt ----
  _rr(ctx, -14, -22, 28, 5, 2, '#2a1a12', 2.4);
  _rr(ctx, -3, -23, 7, 7, 1.5, pal.trim, 2);
  // strap across chest
  ctx.beginPath(); ctx.moveTo(-11, -36); ctx.lineTo(8, -22); _ink(ctx, 2.4); ctx.stroke();

  // ---- arms ----
  const armSw = moving ? -step * 3 : 0;
  _circ(ctx, -15 + (-dir) * 0, -29 + armSw, 5.4, pal.cloak, 3);
  _rr(ctx, 9, -31 - armSw * .6, 8, 12, 3.5, pal.cloak, 3);

  // ---- head / hood ----
  ctx.save();
  ctx.translate(0, -45);
  // hood silhouette
  ctx.beginPath();
  ctx.moveTo(-19, 2);
  ctx.quadraticCurveTo(-22, -15, -8, -20);
  ctx.quadraticCurveTo(0, -25, 8, -20);
  ctx.quadraticCurveTo(22, -15, 19, 2);
  ctx.quadraticCurveTo(17, 15, 0, 16);
  ctx.quadraticCurveTo(-17, 15, -19, 2);
  ctx.closePath();
  ctx.fillStyle = pal.hood; ctx.fill();
  // hood shade right
  ctx.save(); ctx.clip();
  ctx.fillStyle = pal.cloak2;
  ctx.beginPath(); ctx.moveTo(3, -24); ctx.lineTo(24, -24); ctx.lineTo(24, 18); ctx.lineTo(-2, 18); ctx.quadraticCurveTo(5, -4, 3, -24); ctx.fill();
  ctx.restore();
  _ink(ctx, 3.4); ctx.stroke();
  // hood peak
  ctx.beginPath(); ctx.moveTo(-6, -19); ctx.quadraticCurveTo(-2, -29, 6, -23); ctx.quadraticCurveTo(1, -22, 0, -18); ctx.closePath();
  ctx.fillStyle = pal.hood; ctx.fill(); _ink(ctx, 3); ctx.stroke();

  // face void
  _ell(ctx, 0, 2, 12.5, 11.5, '#120b10', 2.6);
  // eyes (glowing)
  ctx.save();
  _glow(ctx, pal.glow, 8);
  ctx.fillStyle = pal.eye;
  const blink = (Math.sin(t * 1.3 + (o.seed || 0)) > 0.985) ? 0.25 : 1;
  ctx.beginPath(); ctx.ellipse(-5, 1.5, 2.9, 3.1 * blink, 0.25, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.ellipse(5, 1.5, 2.9, 3.1 * blink, -0.25, 0, Math.PI * 2); ctx.fill();
  ctx.restore();

  // head accessories per class
  drawHeadAccessory(ctx, cls, pal, t);
  ctx.restore();
  ctx.restore();
}

function drawHeadAccessory(ctx, cls, pal, t) {
  switch (cls.head) {
    case 'hat': // wide-brim gunslinger hat
      _poly(ctx, [-25, -14, 0, -22, 25, -14, 21, -9, 0, -14, -21, -9], '#241d29', 3);
      _rr(ctx, -12, -32, 24, 16, 5, '#2d2536', 3);
      _rr(ctx, -12, -20, 24, 5, 2, pal.trim, 2.2);
      break;
    case 'bandage': // flagellant wraps
      _rr(ctx, -17, -14, 34, 5, 2, '#d9cdb8', 2.2);
      ctx.beginPath(); ctx.moveTo(-15, -5); ctx.lineTo(16, -8); _ink(ctx, 2.2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-14, -7); ctx.lineTo(15, -10); _ink(ctx, 1.6); ctx.stroke();
      // iron halo spikes
      _poly(ctx, [-2, -22, 2, -22, 3, -33, 0, -28, -3, -33], '#8d8a92', 2);
      break;
    case 'beak': // plague doctor mask
      _poly(ctx, [2, 0, 4, -7, 30, 6, 6, 8], '#e6dcc2', 2.8);
      _circ(ctx, -5, 0, 4.5, '#1a2622', 2); _circ(ctx, -5, 0, 1.8, '#9be27a', 1.4);
      _circ(ctx, 5, 0, 4.5, '#1a2622', 2); _circ(ctx, 5, 0, 1.8, '#9be27a', 1.4);
      break;
    case 'tentacle': // abyss hood tendrils
      ctx.strokeStyle = '#6a4bb0'; ctx.lineWidth = 4; ctx.lineCap = 'round';
      for (let i = -1; i <= 1; i++) {
        ctx.beginPath(); ctx.moveTo(i * 8, 14);
        ctx.quadraticCurveTo(i * 10 + Math.sin(t * 3 + i) * 5, 24, i * 6 + Math.sin(t * 2 + i) * 7, 30);
        ctx.stroke();
      }
      _circ(ctx, 0, -21, 4, pal.trim, 2.2); _glow(ctx, pal.glow, 8); _circ(ctx, 0, -21, 2, pal.eye, 0); _noGlow(ctx);
      break;
    case 'bandana':
      _poly(ctx, [-18, -8, 18, -8, 15, 1, -15, 1], '#3b4d3e', 2.6);
      _poly(ctx, [14, -5, 25, 2, 20, 8, 13, 2], '#3b4d3e', 2.4);
      break;
    case 'crown': // inquisition mitre/crown
      _poly(ctx, [-13, -15, -10, -27, -4, -20, 0, -31, 4, -20, 10, -27, 13, -15], pal.trim, 2.8);
      _circ(ctx, 0, -26, 2.4, '#fff0b0', 1.4);
      break;
    case 'mask': // iron mask
      _rr(ctx, -14, -10, 28, 22, 7, '#5d6068', 3);
      ctx.fillStyle = '#14161a';
      _rr(ctx, -9, -3, 7, 3.5, 1, '#14161a', 0); _rr(ctx, 2, -3, 7, 3.5, 1, '#14161a', 0);
      for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(-3, 5 + i * 3); ctx.lineTo(3, 5 + i * 3); _ink(ctx, 1.5); ctx.stroke(); }
      _rr(ctx, -3, -18, 6, 12, 2, pal.trim, 2);
      break;
    case 'veil':
      _poly(ctx, [-19, 2, -22, 18, -14, 22, 0, 18, 14, 22, 22, 18, 19, 2], '#3a2545', 2.8);
      _circ(ctx, 0, -20, 3, pal.trim, 1.8); _glow(ctx, pal.glow, 7); _circ(ctx, 0, -20, 1.6, pal.glow, 0); _noGlow(ctx);
      break;
    case 'fur':
      for (let i = -2; i <= 2; i++) _poly(ctx, [i * 7 - 3, -14, i * 7, -25, i * 7 + 3, -14], '#5a4330', 2);
      _circ(ctx, 12, -20, 4.5, '#5a4330', 2);
      break;
    case 'tophat':
      _rr(ctx, -13, -38, 26, 22, 3, '#1c1619', 3);
      _rr(ctx, -17, -17, 34, 5, 2, '#1c1619', 2.6);
      _rr(ctx, -13, -21, 26, 4, 1, pal.trim, 1.8);
      break;
    case 'goggles':
      _rr(ctx, -13, -6, 26, 9, 3, '#2a2016', 2.4);
      _circ(ctx, -6, -1.5, 4.4, '#ffb44a', 2); _circ(ctx, 6, -1.5, 4.4, '#ffb44a', 2);
      _circ(ctx, -6, -1.5, 1.6, '#fff2c4', 0); _circ(ctx, 6, -1.5, 1.6, '#fff2c4', 0);
      break;
    default: // plain hood little peak charm
      _circ(ctx, 0, -20, 2.6, pal.trim, 1.8);
  }
}

/* ============================================================
   WEAPONS — origin at grip, pointing +x; rarity visuals evolve
   ============================================================ */
const WMETAL = [
  { base: '#4c4640', hi: '#786f63', lo: '#171514', edge: '#978d7d', wood: '#221711', woodHi: '#39291d', blood: '#420a0e', rust: '#683c20' },
  { base: '#4b5967', hi: '#7f93a5', lo: '#181e24', edge: '#a6b5c3', wood: '#261b13', woodHi: '#3c2d1f', blood: '#450b10', rust: '#5a3c26' },
  { base: '#611e1c', hi: '#95392f', lo: '#260a0d', edge: '#b97464', wood: '#2c1a12', woodHi: '#442819', blood: '#50070a', rust: '#4b2011' },
  { base: '#342852', hi: '#674e9a', lo: '#130c22', edge: '#997ecb', wood: '#1e1726', woodHi: '#342846', blood: '#380b1e', rust: '#352a20' }
];
function _wGrad(ctx, M, a, b) {
  const g = ctx.createLinearGradient(0, a, 0, b);
  g.addColorStop(0, M.hi); g.addColorStop(0.3, M.base); g.addColorStop(0.68, M.lo); g.addColorStop(1, M.base);
  return g;
}
function _wWood(ctx, M, a, b) {
  const g = ctx.createLinearGradient(0, a, 0, b);
  g.addColorStop(0, M.woodHi); g.addColorStop(0.45, M.wood); g.addColorStop(1, '#120d0b');
  return g;
}
/* 거친 먹선 균열 */
function _wCrack(ctx, pts, lw) {
  ctx.save();
  ctx.beginPath(); ctx.moveTo(pts[0], pts[1]);
  for (let i = 2; i < pts.length; i += 2) ctx.lineTo(pts[i], pts[i + 1]);
  ctx.strokeStyle = 'rgba(8,6,7,0.82)'; ctx.lineWidth = lw || 0.9; ctx.lineJoin = 'miter'; ctx.lineCap = 'round'; ctx.stroke();
  ctx.beginPath(); ctx.moveTo(pts[0] + 0.6, pts[1] - 0.5);
  for (let i = 2; i < pts.length; i += 2) ctx.lineTo(pts[i] + 0.6, pts[i + 1] - 0.5);
  ctx.strokeStyle = 'rgba(235,225,208,0.14)'; ctx.lineWidth = (lw || 0.9) * 0.55; ctx.stroke();
  ctx.restore();
}
/* 굳은 핏자국 — 어둡고 건조한 반점 + 얇은 먹 테두리 */
function _wBlood(ctx, M, x, y, rx, ry, rot) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot || 0);
  ctx.fillStyle = M.blood; ctx.globalAlpha = 0.78;
  ctx.beginPath(); ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2); ctx.fill();
  ctx.globalAlpha = 0.55; ctx.fillStyle = '#1c0507';
  ctx.beginPath(); ctx.ellipse(rx * 0.3, ry * 0.25, rx * 0.55, ry * 0.5, 0, 0, Math.PI * 2); ctx.fill();
  ctx.globalAlpha = 1; ctx.strokeStyle = 'rgba(8,6,7,0.8)'; ctx.lineWidth = 1.1; ctx.stroke();
  ctx.restore();
}
/* 녹슨 철 반점 */
function _wRust(ctx, M, x, y, r, seed) {
  const sd = _seed(seed || 1);
  ctx.save(); ctx.fillStyle = M.rust;
  for (let i = 0; i < 4; i++) {
    ctx.globalAlpha = 0.35 + sd() * 0.3;
    ctx.beginPath(); ctx.arc(x + (sd() - 0.5) * r * 2.2, y + (sd() - 0.5) * r * 1.4, r * (0.35 + sd() * 0.55), 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}
function _wEtch(ctx, pts, lw, col) {
  ctx.save(); ctx.beginPath(); ctx.moveTo(pts[0], pts[1]);
  for (let i = 2; i < pts.length; i += 2) ctx.lineTo(pts[i], pts[i + 1]);
  ctx.strokeStyle = col || 'rgba(8,6,7,0.72)'; ctx.lineWidth = lw || 1.1; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();
  ctx.restore();
}
/* v2.3.1 고퀄 무기 스프라이트 — GFX['w_<type>'] (먹선·셀음영 WebP) + WEAPON_SPRITE 그립/길이 메타 */
function weaponSpriteInfo(type) {
  const sp = (typeof WEAPON_SPRITE !== 'undefined') ? WEAPON_SPRITE[type] : null;
  const img = (sp && typeof GFX !== 'undefined') ? GFX[sp.key] : null;
  if (!sp || !img) return null;
  return { sp: sp, img: img, k: sp.len / (sp.w * 0.86) };
}
/* v2.3.2 '손+무기' 일체형 파츠 — GFX['hw_<type>'] (손·장갑이 자루를 감싼 한 그림) + HAND_WEAPON_SPRITE 피벗 메타.
   k = (w_ 무기 배율) / s — 파츠는 손이 붙은 만큼 캔버스가 커져서 무기 화면 크기를 w_ 와 똑같이 맞춘다. */
function handWeaponSpriteInfo(type) {
  const sp = (typeof HAND_WEAPON_SPRITE !== 'undefined') ? HAND_WEAPON_SPRITE[type] : null;
  const img = (sp && typeof GFX !== 'undefined') ? GFX[sp.key] : null;
  if (!sp || !img) return null;
  const w0 = (typeof WEAPON_SPRITE !== 'undefined') ? WEAPON_SPRITE[type] : null;
  const kw = w0 ? (w0.len / (w0.w * 0.86)) : (sp.len / (sp.w * 0.86));
  return { sp: sp, img: img, k: kw / (sp.s || 1) };
}
function _weaponSpriteFx(ctx, sp, rarity, t, opt) {
  // 등급별 잔불/파편 (어둡고 절제된 이펙트) — grip 원점, 길이 L 기준 비례 위치 (투사체 center 모드에서는 판정 원 안에 들어오게 축소)
  const L = sp.len * (opt.k || 1) * (opt.center ? 0.42 : 1);
  ctx.save();
  if (rarity === 1) { ctx.shadowColor = '#7f97b0'; ctx.shadowBlur = 5; _circ(ctx, L * 0.34, -L * 0.12, 1.3, '#a9bdd0', 0); }
  else if (rarity === 2) {
    ctx.shadowColor = '#7a1616'; ctx.shadowBlur = 7;
    _circ(ctx, L * 0.26 + Math.sin(t * 4) * 2.5, -L * 0.16, 1.6, '#c2544a', 0);
    _circ(ctx, L * 0.56 + Math.cos(t * 3) * 2.5, L * 0.1, 1.3, '#a83a32', 0);
  } else if (rarity === 3) {
    ctx.shadowColor = '#5a3a9a'; ctx.shadowBlur = 8;
    for (let i = 0; i < 3; i++) {
      const a = t * 1.6 + i * 2.1, rr = L * 0.34;
      _poly(ctx, [L * 0.44 + Math.cos(a) * rr, L * 0.06 + Math.sin(a) * rr * 0.6, L * 0.44 + Math.cos(a) * rr + 3, L * 0.06 + Math.sin(a) * rr * 0.6 - 5, L * 0.44 + Math.cos(a) * rr + 6, L * 0.06 + Math.sin(a) * rr * 0.6 + 2], '#8468bc', 1.2);
    }
  }
  ctx.restore();
}
/* v2.6.2 서약의 강철검 4단계 연마 시각 구분 — 스프라이트 톤 보정(2: 은빛 광택 / 3: 다마스커스 물결 / 4: 백은 극한의 명검) */
const _oathTierCache = {};
function oathTierImg(key, img, tier) {
  if (!img || !tier || tier <= 1) return img;
  const ck = key + '@t' + tier;
  if (_oathTierCache[ck]) return _oathTierCache[ck];
  try {
    const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
    const c = cv.getContext('2d'); c.drawImage(img, 0, 0);
    c.globalCompositeOperation = 'source-atop';
    if (tier === 2) { c.fillStyle = 'rgba(190,212,232,0.15)'; c.fillRect(0, 0, cv.width, cv.height); }
    else if (tier === 3) {
      c.fillStyle = 'rgba(150,184,216,0.26)'; c.fillRect(0, 0, cv.width, cv.height);
      c.globalAlpha = 0.38; c.strokeStyle = '#dbe9f6'; c.lineWidth = 1.4;
      for (let y = 8; y < cv.height; y += 9) { c.beginPath(); for (let x = 0; x <= cv.width; x += 8) { const yy = y + Math.sin(x * 0.16 + y * 0.7) * 2.2; if (x === 0) c.moveTo(x, yy); else c.lineTo(x, yy); } c.stroke(); }
      c.globalAlpha = 1;
    } else if (tier >= 4) {
      c.fillStyle = 'rgba(232,244,255,0.38)'; c.fillRect(0, 0, cv.width, cv.height);
      c.globalAlpha = 0.5; c.strokeStyle = '#ffffff'; c.lineWidth = 1.5;
      for (let y = 10; y < cv.height; y += 11) { c.beginPath(); for (let x = 0; x <= cv.width; x += 8) { const yy = y + Math.sin(x * 0.18 + y * 0.7) * 2.4; if (x === 0) c.moveTo(x, yy); else c.lineTo(x, yy); } c.stroke(); }
      c.globalAlpha = 1;
    }
    c.globalCompositeOperation = 'source-over';
    return (_oathTierCache[ck] = cv);
  } catch (e) { return img; }
}
function drawWeaponSprite(ctx, type, rarity, t, opt) {
  const info = weaponSpriteInfo(type);
  if (!info) return false;
  const sp = info.sp, img = ((type === 'oath_steel_sword' && opt && opt.tier >= 2) ? oathTierImg(sp.key, info.img, opt.tier) : info.img), k = info.k;
  opt = opt || {};
  t = t || 0;
  ctx.save();
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  if (rarity >= 2) { ctx.shadowColor = rarity === 3 ? '#5a3a9a' : '#7a1616'; ctx.shadowBlur = rarity === 3 ? 10 : 7; }
  else if (rarity === 1) { ctx.shadowColor = '#2c3c4c'; ctx.shadowBlur = 4; }
  if (opt.icon) {
    const s = opt.scale || 0.2;
    ctx.scale(s, s);
    ctx.drawImage(img, -sp.w / 2, -sp.h / 2, sp.w, sp.h);
    ctx.restore();
    return true;
  }
  if (opt.center) {
    const kc = k * (opt.k || 1);
    ctx.drawImage(img, -sp.w * kc / 2, -sp.h * kc / 2, sp.w * kc, sp.h * kc);
  } else {
    const kk = k * (opt.k || 1);
    ctx.drawImage(img, -sp.grip[0] * kk, -sp.grip[1] * kk, sp.w * kk, sp.h * kk);
  }
  ctx.restore();
  _weaponSpriteFx(ctx, sp, rarity, t, opt);
  return true;
}
/* v2.3.2 '손+무기' 일체형 파츠 렌더 — 주 손 파지 피벗(grip)을 원점에 두고 파츠 전체(손·장갑·무기)를 한 번에 그린다.
   인게임 들기 무기 전용(opt.hw) — 아이콘·바닥 드롭·투척 투사체는 손 없는 w_<type> 를 쓴다. */
function drawHandWeaponSprite(ctx, type, rarity, t, opt) {
  const info = handWeaponSpriteInfo(type);
  if (!info) return false;
  const sp = info.sp, img = ((type === 'oath_steel_sword' && opt && opt.tier >= 2) ? oathTierImg(sp.key, info.img, opt.tier) : info.img), k = info.k;
  opt = opt || {};
  t = t || 0;
  ctx.save();
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  if (rarity >= 2) { ctx.shadowColor = rarity === 3 ? '#5a3a9a' : '#7a1616'; ctx.shadowBlur = rarity === 3 ? 10 : 7; }
  else if (rarity === 1) { ctx.shadowColor = '#2c3c4c'; ctx.shadowBlur = 4; }
  const kk = k * (opt.k || 1);
  ctx.drawImage(img, -sp.grip[0] * kk, -sp.grip[1] * kk, sp.w * kk, sp.h * kk);
  ctx.restore();
  _weaponSpriteFx(ctx, sp, rarity, t, opt);
  return true;
}
function drawWeaponShape(ctx, type, rarity, t, opt) {
  const R = RARITY[rarity], M = WMETAL[rarity] || WMETAL[0];
  const solo = !!(opt && opt.solo);   // 쌍단검을 한 손에 하나씩 따로 그릴 때(들고 있는 손) 한 자루만 그린다
  t = t || 0;
  /* v2.3.2 들고 있는 무기(opt.hw)는 '손+무기' 일체형 파츠 우선 — 파츠 미로드 시 아래 v2.3.1 순수 무기로 폴백 */
  if (opt && opt.hw && typeof drawHandWeaponSprite === 'function' && drawHandWeaponSprite(ctx, type, rarity, t, opt)) return;
  /* v2.3.1 고퀄 스프라이트 우선 — 미로드(초기 프레임)일 때만 아래 절차적 도형 폴백 */
  if (typeof drawWeaponSprite === 'function' && drawWeaponSprite(ctx, type, rarity, t, opt)) return;
  const metal = _wGrad(ctx, M, -14, 14), wood = _wWood(ctx, M, -6, 8);
  const dark = M.lo, W = 3.2, sd = _seed(type.length * 131 + rarity * 977 + 7);
  ctx.save();
  if (rarity >= 2) { ctx.shadowColor = rarity === 3 ? '#5a3a9a' : '#7a1616'; ctx.shadowBlur = rarity === 3 ? 10 : 7; }
  switch (type) {
    case 'greatsword': {
      const L = 60, g = _wGrad(ctx, M, -11, 11);
      if (rarity === 3) _poly(ctx, [14, -8, 26, -12, 40, -9, 54, -11, L + 6, 0, L - 2, 8, 34, 9, 16, 8], g, W);
      else if (rarity === 2) _poly(ctx, [12, -8, 20, -13, 30, -8, 38, -12, 48, -7, L, -1, L - 4, 7, 34, 8, 12, 7], g, W);
      else _poly(ctx, [12, -7, L - 4, -6, L + 2, 0, L - 4, 6, 12, 7], g, W);
      // fuller / dark shade + worn edge highlight
      ctx.save(); ctx.globalAlpha = 0.85; ctx.fillStyle = dark; ctx.beginPath(); ctx.moveTo(14, 0); ctx.lineTo(L - 4, 0); ctx.lineTo(L - 4, 5); ctx.lineTo(14, 6); ctx.closePath(); ctx.fill(); ctx.restore();
      ctx.save(); ctx.globalAlpha = 0.38; ctx.fillStyle = M.edge; ctx.beginPath(); ctx.moveTo(15, -5.6); ctx.lineTo(L - 6, -4.8); ctx.lineTo(L - 6, -3.4); ctx.lineTo(15, -4.2); ctx.closePath(); ctx.fill(); ctx.restore();
      // nicks + cracks + dried blood
      _wCrack(ctx, [30, -5, 34, -2, 33, 1, 38, 4], 0.9); _wCrack(ctx, [46, -4, 49, -1, 47, 2], 0.8);
      ctx.save(); ctx.fillStyle = '#0a0709'; ctx.beginPath(); ctx.moveTo(L - 6, -6); ctx.lineTo(L - 2, -3.2); ctx.lineTo(L - 8, -4.2); ctx.closePath(); ctx.fill(); ctx.restore();
      _wBlood(ctx, M, 40, 2.4, 8.5, 2.3, -0.12); _wBlood(ctx, M, 24, 3.8, 4.2, 1.7, 0.08);
      _wRust(ctx, M, 22, -1, 2.2, 11 + rarity);
      _wEtch(ctx, [20, -3, 26, -3, 30, -1.5], 1.0, 'rgba(8,6,7,0.55)');
      if (rarity === 2) { for (let i = 0; i < 3; i++) _poly(ctx, [20 + i * 11, -8, 24 + i * 11, -15, 28 + i * 11, -7], M.base, 2.2); }
      if (rarity === 3) { _circ(ctx, 34, 0, 4.5, '#160d28', 2); ctx.save(); ctx.shadowColor = '#8a6cc0'; ctx.shadowBlur = 8; _circ(ctx, 34, 0, 2.0, '#b79ae0', 0); ctx.restore(); }
      // guard + wrapped grip + pommel
      _rr(ctx, 7, -10, 6, 20, 2, _wGrad(ctx, M, -10, 10), W);
      _rr(ctx, -9, -3, 16, 6, 2, wood, 2.6);
      for (let i = 0; i < 3; i++) _wEtch(ctx, [-6 + i * 4.5, -3, -4.5 + i * 4.5, 3], 1.0, 'rgba(8,6,7,0.65)');
      _circ(ctx, -10, 0, 3.6, M.base, 2.4);
      if (rarity >= 1) _circ(ctx, 10, 0, 2.4, rarity === 1 ? '#7f97b0' : rarity === 2 ? '#b8862c' : '#8468bc', 1.6);
      break;
    }
    case 'cleaver': {
      _poly(ctx, [10, -12, 30, -15, 52, -10, 55, 2, 34, 8, 12, 8], _wGrad(ctx, M, -15, 9), W);
      ctx.save(); ctx.globalAlpha = 0.82; ctx.fillStyle = dark; ctx.beginPath(); ctx.moveTo(12, 1); ctx.lineTo(54, -1); ctx.lineTo(52, 3); ctx.lineTo(34, 7); ctx.lineTo(12, 7); ctx.closePath(); ctx.fill(); ctx.restore();
      _circ(ctx, 28, -4, 5, '#120b0f', 2.4);
      _wBlood(ctx, M, 40, -3.2, 10, 3.2, -0.02); _wBlood(ctx, M, 18, 3.4, 5, 1.9, 0.12);
      _wCrack(ctx, [34, -13, 37, -8, 35, -4], 0.9); _wCrack(ctx, [46, -9, 48, -5, 46, -1], 0.8);
      ctx.save(); ctx.fillStyle = '#0a0709'; ctx.beginPath(); ctx.moveTo(50, -13); ctx.lineTo(53, -9); ctx.lineTo(47, -9.5); ctx.closePath(); ctx.fill(); ctx.restore();
      _rr(ctx, -8, -3, 18, 6, 2, wood, 2.6); _rr(ctx, 8, -12, 5, 22, 2, _wGrad(ctx, M, -12, 10), W);
      if (rarity >= 2) { for (let i = 0; i < 3; i++) _poly(ctx, [22 + i * 10, -14, 25 + i * 10, -21, 29 + i * 10, -13], M.base, 2.2); }
      if (rarity === 3) _circ(ctx, 42, -4, 2.8, '#b99de6', 0);
      break;
    }
    case 'twin_daggers': {
      for (const dy of (solo ? [0] : [-5, 5])) {
        const g = _wGrad(ctx, M, dy - 4, dy + 4);
        _poly(ctx, [8, dy - 3.5, 34, dy - 2, 42, dy, 34, dy + 2, 8, dy + 3.5], g, 2.8);
        _wEtch(ctx, [14, dy, 36, dy - 0.4], 0.9, 'rgba(8,6,7,0.6)');
        _wBlood(ctx, M, 34 + (dy > 0 ? 3 : 0), dy + 0.4, 4.5, 1.3, 0.02);
        _rr(ctx, -7, dy - 2, 15, 4, 1.5, wood, 2.2); _rr(ctx, 6, dy - 5, 4, 10, 1.5, M.base, 2.2);
      }
      _wCrack(ctx, [24, solo ? -2.4 : -6.4, 27, solo ? -1 : -5, 26, solo ? 0.6 : -3.4], 0.8);
      if (rarity >= 2 && !solo) { _poly(ctx, [18, -9, 22, -13, 24, -8], M.base, 2); _poly(ctx, [18, 9, 22, 13, 24, 8], M.base, 2); }
      if (rarity >= 2 && solo) { _poly(ctx, [18, -3, 22, -7, 24, -2], M.base, 2); }
      if (rarity === 3) _circ(ctx, 20, solo ? 0 : -5, 1.8, '#b99de6', 0);
      break;
    }
    case 'mace': {
      _rr(ctx, -8, -2.5, 40, 5, 2, wood, 2.6);
      for (let i = 0; i < 4; i++) _wEtch(ctx, [-2 + i * 8, -2.5, 0 + i * 8, 2.5], 0.9, 'rgba(8,6,7,0.6)');
      const hg = ctx.createRadialGradient(39, -4, 1, 42, 0, 14); hg.addColorStop(0, M.hi); hg.addColorStop(0.5, M.base); hg.addColorStop(1, M.lo);
      _circ(ctx, 42, 0, 10, hg, W);
      for (let i = 0; i < 8; i++) {
        const a = i * Math.PI / 4 + 0.2;
        _poly(ctx, [42 + Math.cos(a) * 9, Math.sin(a) * 9, 42 + Math.cos(a) * 17, Math.sin(a) * 17, 42 + Math.cos(a + .38) * 9, Math.sin(a + .38) * 9], M.base, 2.4);
      }
      ctx.save(); ctx.fillStyle = dark; _circ(ctx, 42, 0, 5, dark, 0); ctx.restore();
      _circ(ctx, 42, 0, 2, rarity >= 1 ? '#b8862c' : '#1a1316', 1.6);
      _wBlood(ctx, M, 39, 4.5, 5, 2.4, 0.4); _wRust(ctx, M, 44, -3, 1.8, 31 + rarity);
      _wCrack(ctx, [38, -2, 41, 0, 45, -1], 0.8);
      if (rarity === 3) { ctx.save(); ctx.shadowColor = '#8468bc'; ctx.shadowBlur = 10; _circ(ctx, 42, 0, 2.2, '#b99de6', 0); ctx.restore(); }
      break;
    }
    case 'axe': {
      _rr(ctx, -8, -2.8, 56, 5.6, 2, wood, 2.6);
      for (let i = 0; i < 3; i++) _wEtch(ctx, [2 + i * 8, -2.8, 4 + i * 8, 2.8], 0.9, 'rgba(8,6,7,0.6)');
      const ag = ctx.createLinearGradient(34, -22, 58, 14); ag.addColorStop(0, M.hi); ag.addColorStop(0.45, M.base); ag.addColorStop(1, M.lo);
      ctx.beginPath(); ctx.moveTo(36, -4); ctx.quadraticCurveTo(46, -24, 62, -16); ctx.quadraticCurveTo(54, -5, 60, 2);
      ctx.quadraticCurveTo(48, 16, 36, 5); ctx.closePath(); ctx.fillStyle = ag; ctx.fill(); _ink(ctx, W); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(44, -12); ctx.quadraticCurveTo(52, -6, 52, 2); _ink(ctx, 2); ctx.stroke();
      _wBlood(ctx, M, 50, -2, 9, 3.4, -0.5); _wCrack(ctx, [44, -16, 47, -10, 45, -6], 0.9); _wRust(ctx, M, 46, 6, 2.0, 41 + rarity);
      if (rarity >= 2) { _poly(ctx, [46, -20, 50, -27, 54, -18], M.base, 2.2); _poly(ctx, [48, 9, 52, 17, 55, 7], M.base, 2.2); }
      if (rarity === 3) _circ(ctx, 46, -4, 2.8, '#b99de6', 0);
      break;
    }
    case 'rapier': {
      _poly(ctx, [8, -2.6, 62, -1, 70, 0, 62, 1.4, 8, 2.8], _wGrad(ctx, M, -3, 3), 2.8);
      _wEtch(ctx, [12, 0, 62, 0], 0.8, 'rgba(8,6,7,0.5)');
      ctx.beginPath(); ctx.arc(9, 0, 10, -1.25, 1.25); ctx.strokeStyle = M.lo; ctx.lineWidth = 4; ctx.stroke(); _ink(ctx, 2); ctx.stroke();
      _rr(ctx, -8, -2.4, 16, 4.8, 2, wood, 2.4); _circ(ctx, -9, 0, 3, M.base, 2);
      _wBlood(ctx, M, 48, 0.6, 8, 1.2, 0.02); _wCrack(ctx, [56, -1, 58, 0, 61, -0.6], 0.7);
      if (rarity >= 2) { _poly(ctx, [30, -3, 36, -7, 38, -2], M.base, 1.8); }
      if (rarity === 3) _circ(ctx, 14, 0, 2.4, '#b99de6', 0);
      break;
    }
    case 'shotgun': {
      _rr(ctx, -10, -2, 18, 12, 3, wood, 2.6); // stock
      _rr(ctx, 6, -6, 42, 6, 2, _wGrad(ctx, M, -6, 0), W); _rr(ctx, 6, 1, 42, 6, 2, _wGrad(ctx, M, 1, 7), W);
      _rr(ctx, 42, -7, 6, 15, 2, M.base, 2.4);
      ctx.save(); ctx.globalAlpha = 0.8; _rr(ctx, 12, -4, 26, 8, 2, dark, 0); ctx.restore();
      _rr(ctx, 8, 7, 20, 4, 2, wood, 2.2);
      for (let i = 0; i < 3; i++) _wEtch(ctx, [16 + i * 7, -5.5, 16 + i * 7, 5.5], 1.0, 'rgba(8,6,7,0.55)');
      _wBlood(ctx, M, 30, -3.5, 8, 1.8, -0.1); _wRust(ctx, M, 40, 4, 1.6, 51 + rarity);
      _wCrack(ctx, [26, -4, 29, -1, 27, 2], 0.75);
      if (rarity >= 2) { _poly(ctx, [30, -7, 34, -13, 38, -7], M.base, 2); ctx.save(); ctx.shadowColor = '#b8862c'; ctx.shadowBlur = 6; _circ(ctx, 48, 0, 1.8, '#d9ae5a', 0); ctx.restore(); }
      if (rarity === 3) { _poly(ctx, [16, 4, 22, 12, 28, 4], M.base, 2); _circ(ctx, 24, -1, 2.4, '#b99de6', 0); }
      break;
    }
    case 'whip': {
      ctx.strokeStyle = wood; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(-8, 0); ctx.lineTo(8, 0); ctx.stroke(); _ink(ctx, 2); ctx.stroke();
      for (let i = 0; i < 9; i++) {
        const x = 12 + i * 5.4, y = Math.sin(i * .9 + t * 2) * 4;
        _circ(ctx, x, y, 3.6, i % 3 === 1 ? M.base : '#4a423c', 1.8);
        if (i % 3 === 2) _wEtch(ctx, [x - 2, y - 2, x + 2, y + 2], 0.8, 'rgba(8,6,7,0.7)');
      }
      _poly(ctx, [60, -6, 70, 0, 60, 6], _wGrad(ctx, M, -6, 6), 2.2);
      _wBlood(ctx, M, 64, 1.5, 4.2, 1.7, 0.5);
      if (rarity >= 2) { ctx.save(); ctx.shadowColor = '#8a6a3a'; ctx.shadowBlur = 8; _circ(ctx, 66, 0, 2.0, '#c9a25c', 0); ctx.restore(); }
      break;
    }
    case 'harpoon': {
      _rr(ctx, -10, -2.4, 58, 4.8, 2, wood, 2.4);
      _poly(ctx, [46, 0, 62, -7, 56, 0, 62, 7], _wGrad(ctx, M, -7, 7), 2.8);
      _poly(ctx, [40, -3, 45, -9, 47, -2], M.base, 2); _poly(ctx, [40, 3, 45, 9, 47, 2], M.base, 2);
      _wCrack(ctx, [22, -1, 26, 0.5, 30, -0.6], 0.8); _wBlood(ctx, M, 52, 1.4, 5.5, 1.8, 0.1); _wRust(ctx, M, 34, 1, 1.6, 61 + rarity);
      if (rarity >= 2) _circ(ctx, 52, 0, 2.2, '#b8862c', 1.4);
      if (rarity === 3) { ctx.save(); ctx.shadowColor = '#8468bc'; ctx.shadowBlur = 8; _circ(ctx, 58, 0, 2.2, '#b99de6', 0); ctx.restore(); }
      break;
    }
    case 'halberd': {
      _rr(ctx, -10, -2.4, 68, 4.8, 2, wood, 2.4);
      for (let i = 0; i < 4; i++) _wEtch(ctx, [4 + i * 9, -2.4, 6 + i * 9, 2.4], 0.9, 'rgba(8,6,7,0.6)');
      ctx.beginPath(); ctx.moveTo(40, -3); ctx.quadraticCurveTo(50, -22, 66, -18); ctx.quadraticCurveTo(58, -8, 62, -2); ctx.closePath();
      ctx.fillStyle = _wGrad(ctx, M, -22, 0); ctx.fill(); _ink(ctx, W); ctx.stroke();
      _poly(ctx, [56, 0, 64, -6, 64, 6], M.base, 2.2);
      _wBlood(ctx, M, 54, -10, 7.5, 2.6, -0.7); _wCrack(ctx, [48, -14, 51, -9, 49, -5], 0.9); _wRust(ctx, M, 60, -12, 1.8, 71 + rarity);
      if (rarity >= 2) { for (let i = 0; i < 3; i++) _poly(ctx, [44 + i * 6, -12 - i, 46 + i * 6, -18 - i, 50 + i * 6, -11 - i], M.base, 1.8); }
      if (rarity === 3) _circ(ctx, 48, -4, 2.8, '#b99de6', 0);
      break;
    }
    case 'flamer': {
      _rr(ctx, -8, -4, 20, 12, 4, '#3e2018', 2.6);
      ctx.save(); ctx.shadowColor = rarity >= 2 ? R.col : '#0000'; ctx.shadowBlur = rarity >= 2 ? 6 : 0;
      _circ(ctx, 4, -8, 7, _wGrad(ctx, M, -15, -1), 2.8); ctx.restore();
      _rr(ctx, 10, -2, 30, 6, 2, dark, 2.8);
      _poly(ctx, [40, -5, 50, -2, 50, 2, 40, 5], _wGrad(ctx, M, -5, 5), 2.4);
      _wBlood(ctx, M, 30, -0.5, 8, 1.7, 0.05); _wRust(ctx, M, 18, 1, 1.8, 81 + rarity);
      _wEtch(ctx, [-4, -6, 16, -6, 16, 8, -6, 8], 0.9, 'rgba(8,6,7,0.55)');
      if (rarity >= 2) { _poly(ctx, [50, -3, 62, 0, 50, 3], '#b8862c', 1.5); }
      break;
    }
    case 'throwing_axes': {
      _rr(ctx, -6, -2, 34, 4, 2, wood, 2.2);
      ctx.beginPath(); ctx.moveTo(20, -4); ctx.quadraticCurveTo(28, -17, 40, -11); ctx.quadraticCurveTo(33, -3, 37, 2); ctx.quadraticCurveTo(28, 11, 20, 4); ctx.closePath();
      ctx.fillStyle = _wGrad(ctx, M, -17, 10); ctx.fill(); _ink(ctx, 2.8); ctx.stroke();
      _wBlood(ctx, M, 33, -2, 6, 2.2, -0.4); _wCrack(ctx, [28, -12, 30, -7, 28, -4], 0.8); _wRust(ctx, M, 26, 3, 1.6, 91 + rarity);
      if (rarity >= 2) _poly(ctx, [27, -12, 30, -18, 33, -11], M.base, 1.8);
      if (rarity === 3) _circ(ctx, 30, 0, 2.2, '#b99de6', 0);
      break;
    }
    case 'revolver': {
      _rr(ctx, -8, 0, 9, 15, 3, wood, 2.4); // grip
      _rr(ctx, 2, -5, 30, 7, 2, _wGrad(ctx, M, -5, 2), 2.8); // barrel
      _circ(ctx, 8, 0, 7, _wGrad(ctx, M, -7, 7), 2.8); _circ(ctx, 8, 0, 3, '#7a746c', 1.6);
      for (let i = 0; i < 5; i++) { const a = i * Math.PI * 2 / 5 + 0.3; _circ(ctx, 8 + Math.cos(a) * 4.5, Math.sin(a) * 4.5, 0.9, '#15100f', 0); }
      ctx.beginPath(); ctx.arc(2, 6, 6, 0, Math.PI); _ink(ctx, 2.2); ctx.stroke();
      _rr(ctx, 30, -6, 4, 9, 1.5, dark, 2);
      _wBlood(ctx, M, 22, 0.5, 6.5, 1.6, 0.03); _wCrack(ctx, [14, -3, 16, 0, 14.5, 2], 0.7); _wRust(ctx, M, 34, -1, 1.5, 101 + rarity);
      if (rarity >= 2) { _poly(ctx, [14, -5, 17, -10, 21, -5], M.base, 1.8); _poly(ctx, [22, -5, 25, -10, 29, -5], M.base, 1.8); }
      if (rarity === 3) { ctx.save(); ctx.shadowColor = '#8468bc'; ctx.shadowBlur = 8; _circ(ctx, 12, 0, 2.2, '#b99de6', 0); ctx.restore(); }
      break;
    }
    case 'musket': {
      _rr(ctx, -12, -2, 26, 11, 4, wood, 2.6);
      _rr(ctx, 10, -4, 54, 6, 2, _wGrad(ctx, M, -4, 2), 2.8);
      _rr(ctx, 26, -5, 10, 8, 2, M.base, 2.2);
      _circ(ctx, 18, 4, 3, M.lo, 1.8);
      for (let i = 0; i < 2; i++) _wEtch(ctx, [34 + i * 12, -4, 34 + i * 12, 2], 0.9, 'rgba(8,6,7,0.55)');
      _wBlood(ctx, M, 54, -1, 7, 1.6, 0.02); _wCrack(ctx, [42, -3, 45, -0.5, 43, 1.5], 0.75); _wRust(ctx, M, 24, 1, 1.6, 111 + rarity);
      if (rarity >= 2) _poly(ctx, [48, -4, 52, -11, 56, -4], M.base, 2);
      if (rarity === 3) _circ(ctx, 40, -1, 2.2, '#b99de6', 0);
      break;
    }
    case 'bone_staff': {
      _rr(ctx, -8, -2, 58, 4, 2, _wGrad(ctx, { hi: '#b9ad96', base: '#8a806c', lo: '#332f28' }, -2, 2), 2.6);
      for (let i = 0; i < 4; i++) _wEtch(ctx, [2 + i * 8, -2, 4 + i * 8, 2], 0.9, 'rgba(10,8,8,0.6)');
      _circ(ctx, 56, -3, 8, _wGrad(ctx, { hi: '#c9bda2', base: '#9c9078', lo: '#2c2820' }, -11, 5), 2.8); // skull
      ctx.fillStyle = '#120b10'; _circ(ctx, 53.5, -4, 2, '#120b10', 0); _circ(ctx, 58.5, -4, 2, '#120b10', 0);
      _rr(ctx, 53, 3, 6, 4, 1, '#9c9078', 1.6);
      _wCrack(ctx, [52, -9, 55, -6, 57, -8], 0.8); _wBlood(ctx, M, 62, 2.4, 3.8, 2.0, 0.4);
      ctx.save(); ctx.shadowColor = rarity >= 2 ? '#b48bff' : '#8a6cc0'; ctx.shadowBlur = rarity >= 1 ? 9 : 3;
      _circ(ctx, 53.5, -4, 1.1, rarity === 1 ? '#9fb6cc' : rarity === 2 ? '#d9584a' : rarity === 3 ? '#c9b0f0' : '#d9584a', 0); ctx.restore();
      if (rarity >= 2) { _poly(ctx, [38, -3, 42, -10, 46, -3], M.base, 1.8); _poly(ctx, [50, -11, 56, -18, 60, -10], M.base, 1.8); }
      break;
    }
    case 'grimoire': {
      ctx.save(); ctx.translate(20, -2); ctx.rotate(-0.18);
      _poly(ctx, [-14, -10, 14, -12, 14, 12, -14, 10], '#3d171c', 3);
      _poly(ctx, [-11, -8, 12, -10, 12, 10, -11, 8], '#b9a67e', 2);
      ctx.beginPath(); ctx.moveTo(0, -10); ctx.lineTo(0, 10); _ink(ctx, 1.8); ctx.stroke();
      for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(-8, -4 + i * 4); ctx.lineTo(-2, -4 + i * 4); _ink(ctx, 1.2); ctx.stroke(); ctx.beginPath(); ctx.moveTo(3, -5 + i * 4); ctx.lineTo(9, -5 + i * 4); _ink(ctx, 1.2); ctx.stroke(); }
      _circ(ctx, 0, 0, 2.2, rarity >= 2 ? '#d9584a' : '#8a6cc0', 1.4);
      _wBlood(ctx, M, 22, 8, 4, 2.2, 0.3);
      _wCrack(ctx, [-9, -8, -6, -2, -8, 4], 0.8);
      ctx.restore();
      ctx.save(); ctx.shadowColor = rarity >= 2 ? '#8a6cc0' : '#3a2a5a'; ctx.shadowBlur = rarity >= 2 ? 9 : 3;
      _circ(ctx, 22, -8 + Math.sin(t * 3) * 2, 1.9, rarity === 3 ? '#b99de6' : '#7a5ab0', 0); ctx.restore();
      break;
    }
    case 'crossbow': {
      _rr(ctx, -8, -2.5, 44, 5, 2, wood, 2.4);
      ctx.beginPath(); ctx.arc(28, 0, 22, -1.25, 1.25); ctx.strokeStyle = M.base; ctx.lineWidth = 5; ctx.stroke(); _ink(ctx, 2.6); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(28 + Math.cos(-1.25) * 22, Math.sin(-1.25) * 22); ctx.lineTo(8, 0); ctx.lineTo(28 + Math.cos(1.25) * 22, Math.sin(1.25) * 22); _ink(ctx, 1.6); ctx.stroke();
      _rr(ctx, 8, -1.5, 42, 3, 1.5, _wGrad(ctx, M, -2, 2), 2);
      _wBlood(ctx, M, 36, 0.4, 8, 1.4, 0.02); _wCrack(ctx, [18, -1, 21, 0.5, 24, -0.8], 0.75); _wRust(ctx, M, 28, 2, 1.5, 121 + rarity);
      if (rarity >= 2) _circ(ctx, 30, 0, 2.8, '#b8862c', 1.6);
      if (rarity === 3) { ctx.save(); ctx.shadowColor = '#8468bc'; ctx.shadowBlur = 8; _circ(ctx, 46, 0, 2.2, '#b99de6', 0); ctx.restore(); }
      break;
    }
    case 'tarot': {
      for (let i = 0; i < 3; i++) {
        ctx.save(); ctx.translate(4 + i * 3, 0); ctx.rotate(-0.3 + i * 0.3 + Math.sin(t * 2 + i) * 0.05);
        _rr(ctx, 0, -12, 17, 24, 2, i === 1 ? '#b9a67e' : M.lo, 2.2);
        _circ(ctx, 8.5, 0, 3.4, i === 1 ? '#7a151c' : M.base, 1.4);
        _wEtch(ctx, [4, -8, 13, -8], 0.7, 'rgba(20,14,10,0.6)'); _wEtch(ctx, [4, 8, 13, 8], 0.7, 'rgba(20,14,10,0.6)');
        ctx.restore();
      }
      _wBlood(ctx, M, 15, 9, 4.5, 1.8, 0.3);
      if (rarity >= 2) { ctx.save(); ctx.shadowColor = '#c95a8a'; ctx.shadowBlur = 8; _circ(ctx, 14, -14, 1.9, '#c95a8a', 0); ctx.restore(); }
      break;
    }
  }
  ctx.restore();
  // rarity extras — 어둡고 절제된 잔불/파편 (밝은 네온 제거)
  if (rarity === 1) { ctx.save(); ctx.shadowColor = '#7f97b0'; ctx.shadowBlur = 5; _circ(ctx, 24, -10, 1.4, '#a9bdd0', 0); ctx.restore(); }
  if (rarity === 2) { ctx.save(); ctx.shadowColor = '#7a1616'; ctx.shadowBlur = 7; _circ(ctx, 18 + Math.sin(t * 4) * 3, -14, 1.6, '#c2544a', 0); _circ(ctx, 38 + Math.cos(t * 3) * 3, 10, 1.3, '#a83a32', 0); ctx.restore(); }
  if (rarity === 3) {
    ctx.save(); ctx.shadowColor = '#5a3a9a'; ctx.shadowBlur = 8;
    for (let i = 0; i < 3; i++) {
      const a = t * 1.6 + i * 2.1;
      _poly(ctx, [30 + Math.cos(a) * 22, Math.sin(a) * 13, 34 + Math.cos(a) * 22, Math.sin(a) * 13 - 5, 37 + Math.cos(a) * 22, Math.sin(a) * 13 + 2], '#8468bc', 1.4);
    }
    ctx.restore();
  }
}

/* ============================================================
   MONSTERS
   ============================================================ */
function enemyBob(t, seed) { return Math.sin(t * 3.2 + (seed || 0)) * 1.6; }

function drawSkeleton(ctx, t, o) {
  o = o || {}; const mv = o.moving ? 1 : 0;
  const sw = mv ? Math.sin(t * 9 + (o.seed || 0)) * 3 : 0;
  const bone = o.elite ? '#d8d2c4' : '#cfc5aa', bone2 = '#8e8470';
  // legs
  ctx.beginPath(); ctx.moveTo(-5, -16); ctx.lineTo(-6 + sw, -1); ctx.moveTo(5, -16); ctx.lineTo(6 - sw, -1); _ink(ctx, 4.2); ctx.stroke();
  _ink(ctx, 2.2); ctx.strokeStyle = bone; ctx.stroke();
  // pelvis & ribcage
  _rr(ctx, -8, -24, 16, 8, 3, bone, 2.6);
  _poly(ctx, [-10, -42, 10, -42, 12, -24, -12, -24], bone2, 2.6);
  ctx.strokeStyle = bone; ctx.lineWidth = 2.2;
  for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(-8, -38 + i * 5); ctx.lineTo(8, -38 + i * 5); ctx.stroke(); }
  // shoulder & arm with blade
  _circ(ctx, -13, -40, 4, bone, 2.4); _circ(ctx, 13, -40, 4, bone, 2.4);
  const ar = o.atk || 0;
  ctx.save(); ctx.translate(13, -38); ctx.rotate(-0.5 - ar * 1.6);
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(14, 8); _ink(ctx, 4); ctx.stroke();
  // rusted blade
  _poly(ctx, [12, 4, 38, 0, 48, 6, 36, 11, 12, 10], o.elite ? '#8f2a2a' : '#8b8f96', 2.6);
  ctx.restore();
  // skull
  ctx.save(); ctx.translate(0, -54 + enemyBob(t, o.seed) * .6);
  _circ(ctx, 0, 0, 11.5, bone, 3);
  _rr(ctx, -6, 6, 12, 7, 2.5, bone, 2.4);
  ctx.fillStyle = '#0d090c'; _circ(ctx, -4.4, -1.5, 3.1, '#0d090c', 0); _circ(ctx, 4.4, -1.5, 3.1, '#0d090c', 0);
  _glow(ctx, '#ff2a2a', 10); ctx.fillStyle = o.elite ? '#ff7a4a' : '#ff3b33';
  _circ(ctx, -4.4, -1.5, 1.5, o.elite ? '#ff9a5a' : '#ff4a3a', 0); _circ(ctx, 4.4, -1.5, 1.5, o.elite ? '#ff9a5a' : '#ff4a3a', 0); _noGlow(ctx);
  ctx.strokeStyle = INK; ctx.lineWidth = 1.6;
  for (let i = -1; i <= 1; i++) { ctx.beginPath(); ctx.moveTo(i * 3.2, 6); ctx.lineTo(i * 3.2, 12); ctx.stroke(); }
  ctx.restore();
  if (o.elite) { ctx.save(); _glow(ctx, '#ff5a2a', 12); ctx.strokeStyle = '#ff7a4a'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(0, -28, 38, 0, Math.PI * 2); ctx.stroke(); ctx.restore(); }
}

function drawGhoul(ctx, t, o) {
  o = o || {}; const sw = o.moving ? Math.sin(t * 12 + (o.seed || 0)) * 4 : 0;
  const skin = '#6e7a66', skin2 = '#3c4536';
  // legs (crouched)
  ctx.beginPath(); ctx.moveTo(-9, -16); ctx.lineTo(-12 + sw, -1); ctx.moveTo(9, -16); ctx.lineTo(12 - sw, -1); _ink(ctx, 6); ctx.stroke();
  // hunched body
  ctx.beginPath(); ctx.moveTo(-16, -20); ctx.quadraticCurveTo(-22, -42, -6, -48); ctx.quadraticCurveTo(10, -52, 16, -36); ctx.quadraticCurveTo(20, -22, 12, -16); ctx.closePath();
  ctx.fillStyle = skin; ctx.fill(); _ink(ctx, 3.2); ctx.stroke();
  ctx.save(); ctx.clip(); ctx.fillStyle = skin2; ctx.beginPath(); ctx.moveTo(2, -52); ctx.lineTo(24, -52); ctx.lineTo(24, -12); ctx.lineTo(4, -12); ctx.closePath(); ctx.fill(); ctx.restore();
  // claw arm
  const sw2 = o.atk ? 1 : 0;
  ctx.save(); ctx.translate(14, -36); ctx.rotate(0.3 - sw2 * 1.4 + sw * .04);
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(16, 10); _ink(ctx, 7); ctx.stroke(); _ink(ctx, 4); ctx.strokeStyle = skin; ctx.stroke();
  for (let i = 0; i < 3; i++) _poly(ctx, [16, 8 + i * 3, 27, 6 + i * 8, 19, 12 + i * 3], '#e6dcc2', 1.8);
  ctx.restore();
  // head
  ctx.save(); ctx.translate(-4, -56 + enemyBob(t, o.seed) * .7);
  _poly(ctx, [-12, -2, -8, -13, 6, -14, 14, -4, 10, 10, -4, 12], skin, 3);
  ctx.fillStyle = '#1a0d0f'; ctx.beginPath(); ctx.ellipse(2, 5, 8, 4.5, 0.1, 0, Math.PI * 2); ctx.fill();
  _glow(ctx, '#ff2a2a', 9); ctx.fillStyle = '#ff4038'; _circ(ctx, -4, -3, 2.1, '#ff4038', 0); _circ(ctx, 5, -4, 2.1, '#ff4038', 0); _noGlow(ctx);
  for (let i = 0; i < 4; i++) _poly(ctx, [-4 + i * 3.6, 2, -2.5 + i * 3.6, 6, -1 + i * 3.6, 2], '#e6dcc2', 1.2);
  ctx.restore();
}

function drawCultist(ctx, t, o) {
  o = o || {}; const sw = o.moving ? Math.sin(t * 7 + (o.seed || 0)) * 2.4 : 0;
  const robe = '#3a2246', robe2 = '#1d1026';
  ctx.beginPath(); ctx.moveTo(-15, 0); ctx.quadraticCurveTo(-18, -26, -10, -42); ctx.lineTo(10, -42); ctx.quadraticCurveTo(18, -26, 15, 0); ctx.closePath();
  ctx.fillStyle = robe; ctx.fill(); _ink(ctx, 3.2); ctx.stroke();
  ctx.save(); ctx.clip(); ctx.fillStyle = robe2; ctx.beginPath(); ctx.moveTo(2, -44); ctx.lineTo(20, -44); ctx.lineTo(20, 2); ctx.lineTo(2, 2); ctx.closePath(); ctx.fill(); ctx.restore();
  // hood
  ctx.beginPath(); ctx.moveTo(-13, -40); ctx.quadraticCurveTo(-16, -60, 0, -64); ctx.quadraticCurveTo(16, -60, 13, -40); ctx.closePath();
  ctx.fillStyle = robe; ctx.fill(); _ink(ctx, 3.2); ctx.stroke();
  _ell(ctx, 0, -49, 8, 8.5, '#0d0812', 2.2);
  _glow(ctx, '#ff4a8a', 9); ctx.fillStyle = '#ff6a9a'; _circ(ctx, -3.4, -49, 1.8, '#ff6a9a', 0); _circ(ctx, 3.4, -49, 1.8, '#ff6a9a', 0); _noGlow(ctx);
  // staff orb (charged when atk)
  const charge = o.atk ? 1 : 0;
  ctx.beginPath(); ctx.moveTo(16, -40); ctx.lineTo(22, -2); _ink(ctx, 3.6); ctx.stroke(); ctx.strokeStyle = '#5a3a30'; ctx.lineWidth = 2; ctx.stroke();
  _glow(ctx, charge ? '#ff5a9a' : '#9a6bff', charge ? 18 : 8);
  _circ(ctx, 16, -45, charge ? 6.5 : 4.5 + Math.sin(t * 4 + (o.seed || 0)) * .8, charge ? '#ff8ab0' : '#b48bff', 2); _noGlow(ctx);
}

function drawStalker(ctx, t, o) {
  o = o || {};
  const sway = Math.sin(t * 3 + (o.seed || 0)) * 5;
  ctx.save();
  _glow(ctx, '#7a4ad8', 16);
  ctx.fillStyle = '#0d0714'; ctx.strokeStyle = '#4a2e86'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(-12, 0);
  ctx.quadraticCurveTo(-16 + sway, -30, -10, -52);
  ctx.quadraticCurveTo(-8, -72, 0, -76);
  ctx.quadraticCurveTo(8, -72, 10, -52);
  ctx.quadraticCurveTo(16 - sway, -30, 12, 0);
  ctx.quadraticCurveTo(6, 6, 0, 0); ctx.quadraticCurveTo(-6, 6, -12, 0);
  ctx.closePath(); ctx.fill(); ctx.stroke();
  // long claws
  ctx.strokeStyle = '#2a1848'; ctx.lineWidth = 4; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(-10, -46); ctx.quadraticCurveTo(-24, -34 + sway, -26, -14); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(10, -46); ctx.quadraticCurveTo(24, -34 - sway, 26, -14); ctx.stroke();
  ctx.restore();
  // eyes
  _glow(ctx, '#c9a0ff', 14); ctx.fillStyle = '#f0e2ff';
  ctx.beginPath(); ctx.ellipse(-5, -62, 3, 4.4, .2, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.ellipse(5, -62, 3, 4.4, -.2, 0, Math.PI * 2); ctx.fill(); _noGlow(ctx);
  _ink(ctx, 1.8); ctx.stroke();
}

function drawBossChain(ctx, t, o) {
  o = o || {}; const mv = o.moving ? Math.sin(t * 5) * 3 : 0;
  const iron = '#4a4c56', iron2 = '#26282e', trim = '#b03a2e';
  // legs
  _rr(ctx, -24 + mv, -38, 20, 40, 6, iron2, 4); _rr(ctx, 4 - mv, -38, 20, 40, 6, iron2, 4);
  _rr(ctx, -28 + mv, -8, 28, 12, 4, iron, 3.6); _rr(ctx, 0 - mv, -8, 28, 12, 4, iron, 3.6);
  // torso
  _poly(ctx, [-32, -92, 32, -92, 40, -36, -40, -36], iron, 4);
  ctx.fillStyle = iron2; ctx.beginPath(); ctx.moveTo(6, -94); ctx.lineTo(44, -94); ctx.lineTo(44, -34); ctx.lineTo(8, -34); ctx.closePath(); ctx.fill();
  // chest plate ribs
  for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.moveTo(-26, -82 + i * 11); ctx.lineTo(26, -82 + i * 11); _ink(ctx, 2.6); ctx.stroke(); }
  // chains across chest
  ctx.strokeStyle = '#9a9daa'; ctx.lineWidth = 3; ctx.setLineDash([5, 4]);
  ctx.beginPath(); ctx.moveTo(-34, -86); ctx.lineTo(34, -46); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-30, -50); ctx.lineTo(30, -86); ctx.stroke(); ctx.setLineDash([]);
  // pauldrons
  _circ(ctx, -36, -88, 15, iron, 4); _circ(ctx, 36, -88, 15, iron, 4);
  _poly(ctx, [-46, -98, -42, -108, -34, -100], trim, 2.6); _poly(ctx, [46, -98, 42, -108, 34, -100], trim, 2.6);
  // arm + giant cleaver (swings with atk)
  const sw = o.atk || 0;
  ctx.save(); ctx.translate(42, -80); ctx.rotate(-0.2 - sw * 2.1);
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(22, 26); _ink(ctx, 13); ctx.stroke(); ctx.strokeStyle = iron; ctx.lineWidth = 8; ctx.stroke();
  _rr(ctx, 20, 22, 10, 16, 3, '#3a2a20', 3);
  _poly(ctx, [24, 32, 78, 26, 96, 50, 86, 86, 60, 92, 24, 74], '#8f929c', 4.2);
  ctx.fillStyle = '#5a5d68'; ctx.beginPath(); ctx.moveTo(28, 72); ctx.lineTo(86, 84); ctx.lineTo(84, 70); ctx.lineTo(32, 58); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#a41c26'; ctx.beginPath(); ctx.moveTo(40, 88); ctx.lineTo(66, 94); ctx.lineTo(60, 100); ctx.lineTo(52, 96); ctx.lineTo(48, 102); ctx.closePath(); ctx.fill();
  ctx.restore();
  // helm
  ctx.save(); ctx.translate(0, -108 + enemyBob(t, o.seed) * .4);
  _rr(ctx, -22, -20, 44, 42, 12, iron, 4);
  _rr(ctx, -16, -7, 32, 8, 3, '#0a0709', 2);
  _glow(ctx, '#ff2a2a', 14); ctx.fillStyle = '#ff4a3a'; _rr(ctx, -11, -4.5, 9, 4, 1.5, '#ff4a3a', 0); _rr(ctx, 2, -4.5, 9, 4, 1.5, '#ff4a3a', 0); _noGlow(ctx);
  for (let i = 0; i < 3; i++) _rr(ctx, -8 + i * 8, 8, 4, 10, 1.5, '#14161a', 1.4);
  _poly(ctx, [-20, -18, -30, -32, -14, -24], trim, 3); _poly(ctx, [20, -18, 30, -32, 14, -24], trim, 3);
  ctx.restore();
}

function drawBossFlesh(ctx, t, o) {
  o = o || {}; const pulse = 1 + Math.sin(t * 2.6) * .035;
  ctx.save(); ctx.scale(pulse, pulse);
  const flesh = '#7c8a4a', flesh2 = '#3e4a22', sore = '#a43a4a';
  // lumps
  ctx.beginPath();
  ctx.moveTo(-62, -6); ctx.quadraticCurveTo(-78, -52, -48, -76); ctx.quadraticCurveTo(-30, -108, 4, -100);
  ctx.quadraticCurveTo(44, -110, 62, -74); ctx.quadraticCurveTo(84, -46, 62, -6);
  ctx.quadraticCurveTo(30, 6, 0, 0); ctx.quadraticCurveTo(-34, 8, -62, -6); ctx.closePath();
  ctx.fillStyle = flesh; ctx.fill(); _ink(ctx, 4.4); ctx.stroke();
  ctx.save(); ctx.clip();
  ctx.fillStyle = flesh2; ctx.beginPath(); ctx.moveTo(14, -110); ctx.lineTo(90, -110); ctx.lineTo(90, 10); ctx.lineTo(10, 10); ctx.closePath(); ctx.fill();
  // boils
  for (let i = 0; i < 6; i++) { const a = i * 1.2 + .4; const bx = Math.cos(a) * 46, by = -52 + Math.sin(a) * 32; _circ(ctx, bx, by, 7 + (i % 3) * 3, '#b0c25a', 2.4); _circ(ctx, bx - 2, by - 2, 2, '#e2f0a0', 0); }
  ctx.restore();
  // mouths
  const mouths = [[-30, -34, 15, 9], [26, -60, 13, 8], [4, -20, 18, 10]];
  for (const [mx, my, mr, mry] of mouths) {
    const open = 0.7 + Math.sin(t * 3 + mx) * .3 + (o.atk ? .5 : 0);
    _ell(ctx, mx, my, mr, mry * open, '#2a0910', 3);
    for (let k = -2; k <= 2; k++) _poly(ctx, [mx + k * 5 - 2, my - mry * open * .6, mx + k * 5, my - mry * open * .1, mx + k * 5 + 2, my - mry * open * .6], '#e6dcc2', 1.3);
  }
  // eyes cluster
  const eyes = [[-42, -74], [-12, -84], [16, -86], [44, -72], [0, -56]];
  for (const [ex, ey] of eyes) {
    _ell(ctx, ex, ey, 8.5, 7, '#e6e0b8', 2.8);
    const look = Math.sin(t * 1.7 + ex) * 2;
    _circ(ctx, ex + look, ey + 1, 3.6, '#a41c26', 0); _circ(ctx, ex + look, ey + 1, 1.6, '#1a0508', 0);
  }
  // crown of bones
  for (let i = -3; i <= 3; i++) _poly(ctx, [i * 13 - 5, -96 - Math.abs(i) * -0.8, i * 13, -112 - (3 - Math.abs(i)) * 4, i * 13 + 5, -96], '#cdbf9e', 3);
  ctx.restore();
  if (o.atk) { ctx.save(); _glow(ctx, '#a0e04a', 24); ctx.strokeStyle = '#c2f05a'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(0, -52, 74, 0, Math.PI * 2); ctx.stroke(); ctx.restore(); }
}

const SPR_H = { skeleton: 68, ghoul: 62, cultist: 88, stalker: 88, brute: 96, boss_chain: 188, boss_flesh: 168, boss_eye: 236, boss_void: 248,
  /* v2.0 1~8층 층별 몹·엘리트·심연 보스 */
  grave_wraith: 70, coffin_bearer: 104, maggot: 66, pus_abomination: 104, zealot: 74, flesh_hound: 92, coin_specter: 92, gold_exec: 106,
  drowned_crawler: 70, barnacle_leech: 74, abyss_diver: 108, boss_drowned: 190,
  blood_leech: 68, flayed_torso: 68, meat_choir: 106, boss_choir: 204, bone_warlock: 92,
  iron_penitent: 76, saw_puppet: 78, iron_maiden: 106, boss_seraph: 232,
  void_shade: 74, rift_stalker: 76, bell_herald: 110, boss_unmaker: 244,
  /* v2.2 중간보스 16종 */
  mb_iron_maiden: 124, mb_bone_necro: 124, mb_plague_pus: 128, mb_rat_chimera: 118,
  mb_blood_zealot: 124, mb_flayed_cerb: 122, mb_gold_exec: 128, mb_vault_gargoyle: 124,
  mb_anchor_diver: 130, mb_kraken_jailer: 126, mb_bone_weaver: 124, mb_leech_queen: 128,
  mb_iron_torturer: 130, mb_brazier_golem: 130, mb_void_exec: 130, mb_eye_herald: 128 };
function enemySprKey(e) { if (e.type === 'brute') return GFX['flesh_giant'] ? 'flesh_giant' : 'skeleton'; return e.type; }
function enemySprH(e) { const h = SPR_H[e.type] || 68; if (e.miniboss) return h; return e.cursed ? h * 1.35 : (e.elite && !e.boss && e.type !== 'brute' ? h * 1.13 : h); }
/* ============================================================
   v2.6.0 몹·중간보스·보스 모션 — 걷기 8프레임(walk8_<key>) · 공격 8프레임(atk8_<key>) 4×2 정규화 셀 시트
   · 걷기: 이동 중에만 e.walkT(초) 누적 → MOB_MOTION[key].wf(프레임/초) 로 8프레임 루프 · 정지 시 0번(중립) 프레임
   · 공격: e.atkAnim 이 줄어드는 선딜 동안 0→4번(자세 → 젖히기 → 정점 → 휘두르기 시작),
           atkAnim 이 0 이 된(타격) 뒤 e.atkHold 동안 5→7번(충격 → 후속 → 회수) — 체급별로 느린 묵직한 템포
   · 시트가 없으면 기존 단일 정지 스프라이트 경로로 그대로 폴백 */
function enemyMotionInfo(e) {
  const key = enemySprKey(e);
  const wk = GFX['walk8_' + key], ak = GFX['atk8_' + key];
  const M = (typeof MOB_MOTION !== 'undefined') ? MOB_MOTION[key] : null;
  if (!wk || !ak || !M) return null;
  return { key: key, wk: wk, ak: ak, M: M };
}
function enemyMotionFrame(e) {
  const info = enemyMotionInfo(e);
  if (!info) return null;
  const M = info.M, a = e.atkAnim || 0;
  if (a > 0) {
    const dur = e.atkDur || (e.def && e.def.windup) || 0.45;
    const p = clamp(1 - a / dur, 0, 1);
    return { sheet: 'atk', idx: Math.min(4, Math.floor(p * 5)), img: info.ak, M: M, key: info.key };
  }
  if ((e.atkHold || 0) > 0) {
    const hold = (e.atkHoldDur && e.atkHoldDur > 0) ? e.atkHoldDur : (M.ah || 0.3);
    const q = clamp(1 - e.atkHold / hold, 0, 1);
    return { sheet: 'atk', idx: 5 + Math.min(2, Math.floor(q * 3)), img: info.ak, M: M, key: info.key };
  }
  if (e.moving) {
    const fps = M.wf || 6;
    return { sheet: 'walk', idx: ((Math.floor((e.walkT || 0) * fps) % 8) + 8) % 8, img: info.wk, M: M, key: info.key };
  }
  return { sheet: 'walk', idx: 0, img: info.wk, M: M, key: info.key };
}
/* v2.6.0 모션 위상 갱신 — updateRun 에서 매 틱 호출(호스트·게스트 공통). 새 공격 시작·종료를 감지해 묵직한 타임라인을 만든다 */
function updateEnemyAnim(dt) {
  if (typeof enemies === 'undefined' || !enemies) return;
  for (const e of enemies) {
    if (!e || e.dead) continue;
    const a = e.atkAnim || 0, prev = e._atkPrev || 0;
    if (a > prev + 1e-6) {
      e.atkDur = a; e.atkHold = 0; e.atkHoldDur = 0;
    } else {
      if (prev > 0 && a <= 0) {
        const key = enemySprKey(e), M = (typeof MOB_MOTION !== 'undefined') ? MOB_MOTION[key] : null;
        e.atkHoldDur = e.atkHold = (M && M.ah) ? M.ah : 0.3;
      } else if (e.atkHold > 0) {
        e.atkHold = Math.max(0, e.atkHold - dt);
      }
    }
    e._atkPrev = a;
    if (e.moving && a <= 0 && !(e.atkHold > 0)) e.walkT = (e.walkT || 0) + dt;
  }
}
/* 혼란 표시용 소용돌이 */
function c_arc_spiral(ctx) { ctx.beginPath(); for (let i = 0; i < 22; i++) { const a = i * 0.52, r = 1.5 + i * 0.42; const x = Math.cos(a) * r, y = Math.sin(a) * r * 0.7; if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y); } }

function drawEnemy(ctx, e, t) {
  const dir = (e.face || 1) < 0 ? -1 : 1;
  const key = enemySprKey(e), img = GFX[key];
  const o = { t, seed: e.seed, moving: e.moving, atk: e.atkAnim > 0 ? Math.min(1, e.atkAnim / (e.def.windup || .4)) : 0, elite: e.elite };
  if (img) {
    const h = enemySprH(e), w = h * img.width / img.height;
    const seed = e.seed || 0;
    /* v2.6.0 모션 시트(4×2) — 절차적 통통 튀는 bob·돌진 lunge 제거, 무게감은 시트 프레임이 담당 */
    const mf = (typeof enemyMotionFrame === 'function') ? enemyMotionFrame(e) : null;
    const mimg = mf ? mf.img : null;
    const mfw = mimg ? mimg.width / 4 : 0, mfh = mimg ? mimg.height / 2 : 0;
    const mHe = mimg ? h * mfh / ((mf.M && mf.M.ch) || mfh) : 0, mWe = mimg ? mHe * mfw / mfh : 0;
    const bob = mf ? 0 : (e.moving ? -Math.abs(Math.sin(t * 8 + seed)) * 2.4 : Math.sin(t * 2.6 + seed) * 1.1);
    const lunge = mf ? 0 : o.atk * (e.def.kind === 'melee' ? 6 : 2.5);
    const spawnK = e.spawnT > 0 ? clamp(e.spawnT / 0.4, 0, 1) : 0;
    const flash = e.hitFlash > 0 ? Math.min(1, e.hitFlash / 0.12) : 0;
    // v1.3 저주받은 엘리트 — 붉은/보라 먹선 오라 (일반 엘리트·보스 오라보다 먼저, 더 진하게)
    if (e.cursed) {
      ctx.save(); ctx.translate(e.x, e.y);
      const pulse = 0.5 + 0.5 * Math.sin(t * 4.2 + e.uid);
      ctx.globalAlpha = 0.4 + pulse * 0.16;
      const g2 = ctx.createRadialGradient(0, -h * 0.46, h * 0.12, 0, -h * 0.46, h * 0.85);
      g2.addColorStop(0, '#ff2a6a'); g2.addColorStop(0.55, '#7a1ac8'); g2.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g2; ctx.beginPath(); ctx.ellipse(0, -h * 0.46, w * 0.8, h * 0.7, 0, 0, TAU); ctx.fill();
      ctx.globalAlpha = 0.6 + pulse * 0.3; ctx.strokeStyle = '#ff4a7a'; ctx.lineWidth = 3; _glow(ctx, '#c030ff', 10);
      ctx.beginPath(); ctx.ellipse(0, -8, w * 0.5 + pulse * 4, 11 + pulse * 2, 0, 0, TAU); ctx.stroke();
      ctx.globalAlpha = 0.5 + pulse * 0.25; ctx.strokeStyle = '#b050ff'; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.ellipse(0, -8, w * 0.62 + pulse * 5, 15 + pulse * 3, 0, 0, TAU); ctx.stroke();
      _noGlow(ctx); ctx.restore();
    }
    // v2.3.4 보스 2페이즈 각성 — 보스 컨셉 색의 타오르는 각성 오라 + 회전 룬 링 (붉은/역병 녹색/보라·금빛 등)
    if (e.p2) {
      const PC = (typeof bossP2Cols === 'function') ? bossP2Cols(e.type) : ['#ff3a3a', '#c2282f', '#ff7a5a'];
      ctx.save(); ctx.translate(e.x, e.y);
      const pulse = 0.5 + 0.5 * Math.sin(t * 5.2 + (e.uid || 0));
      ctx.globalAlpha = 0.42 + pulse * 0.20;
      const g3 = ctx.createRadialGradient(0, -h * 0.46, h * 0.10, 0, -h * 0.46, h * 0.95);
      g3.addColorStop(0, PC[0]); g3.addColorStop(0.5, PC[1]); g3.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g3; ctx.beginPath(); ctx.ellipse(0, -h * 0.46, w * 0.86, h * 0.76, 0, 0, TAU); ctx.fill();
      ctx.globalAlpha = 0.72 + pulse * 0.24; ctx.strokeStyle = PC[0]; ctx.lineWidth = 3.2; _glow(ctx, PC[0], 14);
      ctx.beginPath(); ctx.ellipse(0, -8, w * 0.56 + pulse * 5, 12 + pulse * 2.5, 0, 0, TAU); ctx.stroke();
      ctx.rotate(t * 0.9);
      ctx.strokeStyle = PC[2]; ctx.lineWidth = 2.0; ctx.setLineDash([7, 6]);
      ctx.beginPath(); ctx.ellipse(0, 0, w * 0.72 + pulse * 4, 16 + pulse * 3, 0, 0, TAU); ctx.stroke();
      ctx.setLineDash([]);
      _noGlow(ctx); ctx.restore();
    }
    // elite / boss aura ring
    if (e.elite || e.boss || e.miniboss) {
      ctx.save(); ctx.translate(e.x, e.y);
      const col = e.cursed ? '#ff3a8a' : (e.miniboss && e.def.col) ? e.def.col : (e.type === 'boss_flesh' ? '#b6e04a' : e.type === 'boss_eye' ? '#9a5cff' : e.type === 'boss_void' ? '#ffcf4a'
        : e.type === 'boss_drowned' ? '#5ad6e0' : e.type === 'boss_choir' ? '#e0503a' : e.type === 'boss_seraph' ? '#ffcf5a' : e.type === 'boss_unmaker' ? '#b48bff' : e.boss ? '#ff3a2a' : '#ff7a3a');
      ctx.globalAlpha = 0.26 + Math.sin(t * 4 + e.uid) * 0.07;
      const g = ctx.createRadialGradient(0, -h * 0.46, h * 0.1, 0, -h * 0.46, h * 0.7);
      g.addColorStop(0, col); g.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(0, -h * 0.46, w * 0.68, h * 0.6, 0, 0, TAU); ctx.fill();
      ctx.restore();
      if (!e.boss) {
        ctx.save(); ctx.translate(e.x, e.y); _glow(ctx, col, 12); ctx.strokeStyle = col; ctx.lineWidth = e.miniboss ? 3 : 2; ctx.globalAlpha = .8;
        ctx.beginPath(); ctx.ellipse(0, -6, w * (e.miniboss ? 0.52 : 0.42), e.miniboss ? 11 : 8, 0, 0, TAU); ctx.stroke(); ctx.restore(); _noGlow(ctx);
      }
    }
    // v2.2 공격 직전 발광 — 어둠 속에서도 예비 동작(눈빛·무기 발광)이 뚜렷이 보인다
    if (e.atkAnim > 0 || e.chargeT > 0) {
      const wk = e.chargeT > 0 ? 1 : clamp(1 - e.atkAnim / (e.def.windup || 0.4), 0, 1);
      ctx.save(); ctx.translate(e.x, e.y);
      _glow(ctx, '#ff3a2a', 16 + wk * 10);
      ctx.globalAlpha = 0.5 + wk * 0.4;
      ctx.strokeStyle = '#ff4a3a'; ctx.lineWidth = e.miniboss || e.boss ? 4 : 2.6;
      ctx.beginPath(); ctx.ellipse(0, -h * 0.62, w * 0.4, h * 0.1, 0, 0, TAU); ctx.stroke();
      ctx.fillStyle = '#ff5a4a';
      ctx.beginPath(); ctx.arc(-w * 0.12, -h * 0.72, 2.6 + wk * 2.2, 0, TAU); ctx.fill();
      ctx.beginPath(); ctx.arc(w * 0.12, -h * 0.72, 2.6 + wk * 2.2, 0, TAU); ctx.fill();
      ctx.restore(); _noGlow(ctx);
    }
    // ground shadow
    ctx.save(); ctx.translate(e.x, e.y + 1);
    ctx.fillStyle = 'rgba(0,0,0,0.55)'; ctx.beginPath(); ctx.ellipse(0, 0, w * 0.36, Math.max(5, w * 0.10), 0, 0, TAU); ctx.fill(); ctx.restore();
    ctx.save();
    ctx.translate(e.x + dir * lunge, e.y);
    ctx.scale(dir, 1);
    if (spawnK > 0) ctx.globalAlpha *= 1 - spawnK * 0.75;
    const dy = bob + spawnK * 10;
    if (mimg) {
      const Msx = (mf.idx % 4) * mfw, Msy = Math.floor(mf.idx / 4) * mfh;
      ctx.drawImage(mimg, Msx, Msy, mfw, mfh, -mWe / 2, -mHe + dy, mWe, mHe);
      if (flash > 0) { ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = 0.5 * flash; ctx.drawImage(mimg, Msx, Msy, mfw, mfh, -mWe / 2, -mHe + dy, mWe, mHe); ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1; }
    } else {
      ctx.drawImage(img, -w / 2, -h + dy, w, h);
      if (flash > 0) { ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = 0.5 * flash; ctx.drawImage(img, -w / 2, -h + dy, w, h); ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1; }
    }
    ctx.restore();
    // windup telegraph arc
    if (e.atkAnim > 0 && e.def.windup) {
      const k = Math.min(1, e.atkAnim / e.def.windup);
      ctx.save(); ctx.translate(e.x, e.y); ctx.strokeStyle = 'rgba(255,70,50,' + (0.35 + k * 0.5) + ')'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(0, -e.r, e.r + 10, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * k); ctx.stroke(); ctx.restore();
    }
    /* v2.4.0 상태이상 시각 표시 — 혼란 소용돌이 · 출혈 핏방울 · 피거머리 부착 */
    ctx.save(); ctx.translate(e.x, e.y);
    if (e.confuse > 0) {
      ctx.save(); ctx.translate(0, -h - 14); ctx.rotate(t * 3.2); ctx.strokeStyle = '#ffd76b'; ctx.lineWidth = 2.2; ctx.beginPath(); c_arc_spiral(ctx); ctx.stroke(); ctx.restore();
    }
    if ((e.bleedT || 0) > 0) {
      for (let i = 0; i < 3; i++) { const bx = Math.sin(t * 4 + i * 2.1 + (e.uid || 0)) * e.r * 0.55, by = -h * 0.42 + ((t * 26 + i * 13) % (h * 0.5)); ctx.globalAlpha = 0.75; ctx.fillStyle = '#d6242e'; ctx.beginPath(); ctx.ellipse(bx, by, 2.2, 3.6, 0, 0, TAU); ctx.fill(); ctx.strokeStyle = '#0a0709'; ctx.lineWidth = 1; ctx.stroke(); }
    }
    if (e.leeches && e.leeches.length) {
      for (let i = 0; i < e.leeches.length; i++) {
        const lx = Math.sin(t * 5 + i * 2.4) * e.r * 0.5, ly = -h * (0.38 + i * 0.16) + Math.sin(t * 7 + i) * 3;
        ctx.save(); ctx.translate(lx, ly); ctx.rotate(Math.sin(t * 6 + i) * 0.5);
        ctx.fillStyle = '#0a0709'; ctx.beginPath(); ctx.ellipse(0, 0, 8.5, 5.2, 0, 0, TAU); ctx.fill();
        ctx.fillStyle = '#c2282f'; ctx.beginPath(); ctx.ellipse(0, 0, 6.6, 3.6, 0, 0, TAU); ctx.fill();
        ctx.fillStyle = '#ff8a8a'; ctx.beginPath(); ctx.arc(3.4, -0.8, 1.3, 0, TAU); ctx.fill(); ctx.restore();
      }
    }
    ctx.restore();
    return;
  }
  ctx.save();
  ctx.translate(e.x, e.y);
  const es = e.boss ? 1 : 1.12;
  ctx.scale(dir * es, es);
  ctx.save(); ctx.translate(0, -30); // bob applies around center
  switch (e.type) {
    case 'skeleton': drawSkeleton(ctx, t, o); break;
    case 'ghoul': drawGhoul(ctx, t, o); break;
    case 'cultist': drawCultist(ctx, t, o); break;
    case 'stalker': drawStalker(ctx, t, o); break;
    case 'boss_chain': drawBossChain(ctx, t, o); break;
    case 'boss_flesh': drawBossFlesh(ctx, t, o); break;
    case 'brute': ctx.scale(1.25, 1.25); drawSkeleton(ctx, t, { ...o, elite: true }); break;
    default: drawSkeleton(ctx, t, o);
  }
  ctx.restore();
  // windup telegraph
  if (e.atkAnim > 0 && e.def.windup) {
    const k = Math.min(1, e.atkAnim / e.def.windup);
    ctx.save(); ctx.strokeStyle = 'rgba(255,70,50,' + (0.35 + k * 0.5) + ')'; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.arc(0, -e.r, e.r + 10, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * k); ctx.stroke();
    ctx.restore();
  }
  ctx.restore();
}

/* ============================================================
   PROPS & PICKUPS  (origin at base center)
   ============================================================ */
function drawChest(ctx, t, open) {
  if (GFX[open ? 'chest_open' : 'chest_closed']) {
    // 손그림 보물상자 스프라이트 (닫힘/열림)
    const pulse = open ? 0.82 + Math.sin(t * 5) * 0.18 : 0.6 + Math.sin(t * 2.4) * 0.12;
    if (open) {
      ctx.save(); ctx.globalCompositeOperation = 'lighter';
      const g = ctx.createRadialGradient(0, -22, 2, 0, -22, 56);
      g.addColorStop(0, 'rgba(255,214,110,' + (0.55 * pulse).toFixed(3) + ')'); g.addColorStop(0.55, 'rgba(255,150,50,' + (0.22 * pulse).toFixed(3) + ')'); g.addColorStop(1, 'rgba(255,120,30,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, -22, 56, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    }
    drawSprite(ctx, open ? 'chest_open' : 'chest_closed', 0, 7, open ? 70 : 58, 1);
    return;
  }
  ctx.save();
  if (open) {
    ctx.translate(0, -6);
    _poly(ctx, [-26, -8, 26, -8, 22, 4, -22, 4], '#3a2a20', 3.4);
    _rr(ctx, -26, -34, 52, 24, 5, '#4a3220', 3.4);
    _rr(ctx, -26, -10, 52, 16, 4, '#5a3a22', 3.4);
    _glow(ctx, '#ffb44a', 18); _rr(ctx, -20, -8, 40, 6, 2, '#ffd76b', 0); _noGlow(ctx);
    _rr(ctx, -5, -22, 10, 12, 2, '#b08a3a', 2.4);
  } else {
    _rr(ctx, -26, -32, 52, 36, 5, '#5a3a22', 3.4);
    _rr(ctx, -26, -40, 52, 16, 6, '#6a4428', 3.4);
    _rr(ctx, -28, -30, 56, 5, 2, '#8b8f96', 2.4);
    _rr(ctx, -6, -26, 12, 14, 2, '#b08a3a', 2.4); _circ(ctx, 0, -19, 2.4, '#1a1316', 1.6);
    _rr(ctx, -30, -40, 6, 42, 2, '#8b8f96', 2.4); _rr(ctx, 24, -40, 6, 42, 2, '#8b8f96', 2.4);
  }
  ctx.restore();
}

function drawCampfire(ctx, t) {
  if (GFX.campfire_a) {
    // 두 프레임 손그림 모닥불을 번갈아 그려 불길이 살아 있게
    const frame = (Math.sin(t * 11) + Math.sin(t * 7.3) > 0) ? 'campfire_a' : 'campfire_b';
    const wob = 1 + Math.sin(t * 13) * 0.025;
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(0, -26, 4, 0, -26, 96 + Math.sin(t * 8) * 8);
    g.addColorStop(0, 'rgba(255,186,84,0.52)'); g.addColorStop(0.45, 'rgba(255,120,40,0.20)'); g.addColorStop(1, 'rgba(255,100,30,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, -26, 100, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    ctx.save(); ctx.scale(wob, 2 - wob);
    drawSprite(ctx, frame, 0, 8, 82, 1);
    ctx.restore();
    return;
  }
  // stones
  for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2; _circ(ctx, Math.cos(a) * 26, -4 + Math.sin(a) * 9, 6.5, i % 2 ? '#4a4448' : '#3a3438', 2.4); }
  // logs
  _rr(ctx, -18, -14, 36, 7, 3, '#4a3220', 2.6); ctx.save(); ctx.translate(0, -10); ctx.rotate(.5); _rr(ctx, -18, -3, 36, 7, 3, '#5a3a24', 2.6); ctx.restore();
  // flames
  ctx.save(); _glow(ctx, '#ff9a2e', 26);
  for (let i = 0; i < 3; i++) {
    const h = 34 + Math.sin(t * 9 + i * 2.1) * 8, w = 12 - i * 2;
    ctx.beginPath(); ctx.moveTo(-w + i * 2, -14);
    ctx.quadraticCurveTo(-w * 1.3, -14 - h * .5, Math.sin(t * 7 + i) * 4, -14 - h);
    ctx.quadraticCurveTo(w * 1.3, -14 - h * .5, w - i * 2, -14); ctx.closePath();
    ctx.fillStyle = i === 0 ? '#e2411f' : i === 1 ? '#ff8a2a' : '#ffe08a'; ctx.fill();
  }
  _noGlow(ctx); ctx.restore();
}

function drawAltar(ctx, t) {
  if (GFX.altar) {
    const bob = Math.sin(t * 2.4) * 2.2;
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(0, -62, 2, 0, -62, 58 + Math.sin(t * 3) * 6);
    g.addColorStop(0, 'rgba(180,120,255,0.50)'); g.addColorStop(0.5, 'rgba(140,80,255,0.18)'); g.addColorStop(1, 'rgba(120,60,255,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, -62, 64, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    ctx.save(); ctx.translate(0, bob * 0.35); drawSprite(ctx, 'altar', 0, 8, 96, 1); ctx.restore();
    return;
  }
  // stone table
  _poly(ctx, [-38, -8, 38, -8, 32, -40, -32, -40], '#4a4448', 3.6);
  _rr(ctx, -42, -46, 84, 10, 2, '#6a6258', 3.4);
  ctx.fillStyle = '#2a2428'; ctx.beginPath(); ctx.moveTo(-16, -40); ctx.lineTo(16, -40); ctx.lineTo(12, -8); ctx.lineTo(-12, -8); ctx.closePath(); ctx.fill();
  // gem floating
  ctx.save(); ctx.translate(0, -78 + Math.sin(t * 2.4) * 5);
  _glow(ctx, '#9a6bff', 22);
  _poly(ctx, [0, -18, 13, -4, 8, 18, -8, 18, -13, -4], '#b48bff', 3);
  _poly(ctx, [0, -18, 13, -4, 0, 2, -13, -4], '#e0ceff', 0);
  ctx.restore(); _noGlow(ctx);
  // coins on table
  for (let i = 0; i < 4; i++) _circ(ctx, -24 + i * 9, -44, 4, '#e6b84c', 1.8);
}

function drawConfessional(ctx, t) {
  if (GFX.confessional) {
    const pulse = 0.72 + Math.sin(t * 4) * 0.24;
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(0, -58, 4, 0, -58, 78);
    g.addColorStop(0, 'rgba(255,60,80,' + (0.34 * pulse).toFixed(3) + ')'); g.addColorStop(0.55, 'rgba(190,30,70,' + (0.14 * pulse).toFixed(3) + ')'); g.addColorStop(1, 'rgba(120,20,60,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, -58, 82, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    drawSprite(ctx, 'confessional', 0, 8, 112, 1);
    return;
  }
  // crimson booth with curtain
  _poly(ctx, [-36, 0, 36, 0, 34, -78, 0, -92, -34, -78], '#3a1c2a', 3.6);
  ctx.beginPath(); ctx.moveTo(-20, -68); ctx.quadraticCurveTo(0, -76, 20, -68); ctx.lineTo(20, -8); ctx.quadraticCurveTo(0, -2, -20, -8); ctx.closePath();
  ctx.fillStyle = '#7c1424'; ctx.fill(); _ink(ctx, 2.6); ctx.stroke();
  for (let i = -1; i <= 1; i++) { ctx.beginPath(); ctx.moveTo(i * 10, -70); ctx.lineTo(i * 10, -6); _ink(ctx, 1.6); ctx.stroke(); }
  // blood cross
  _rr(ctx, -3, -88, 6, 18, 1, '#ff5a4a', 2); _rr(ctx, -9, -82, 18, 6, 1, '#ff5a4a', 2);
  ctx.save(); _glow(ctx, '#ff3b4a', 14 + Math.sin(t * 4) * 6); ctx.strokeStyle = '#ff5a5a'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(0, -46, 30, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
}

function drawRift(ctx, t) {
  if (GFX.rift) {
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(0, -42, 4, 0, -42, 88 + Math.sin(t * 3.4) * 8);
    g.addColorStop(0, 'rgba(150,100,255,0.46)'); g.addColorStop(0.5, 'rgba(100,50,220,0.18)'); g.addColorStop(1, 'rgba(80,40,200,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, -42, 94, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    ctx.save(); ctx.translate(0, -40 + Math.sin(t * 1.8) * 2.5); ctx.rotate(Math.sin(t * 0.9) * 0.08); ctx.scale(1 + Math.sin(t * 2.6) * 0.03, 1 - Math.sin(t * 2.6) * 0.03);
    drawSprite(ctx, 'rift', 0, 40, 86, 1); ctx.restore();
    return;
  }
  ctx.save(); ctx.translate(0, -46);
  _glow(ctx, '#9a6bff', 28);
  ctx.fillStyle = '#160a2e'; ctx.strokeStyle = '#c59bff'; ctx.lineWidth = 3;
  ctx.beginPath();
  for (let i = 0; i <= 24; i++) {
    const a = i / 24 * Math.PI * 2, r = 36 + Math.sin(a * 3 + t * 3) * 7 + (i % 2 ? 5 : -5);
    const x = Math.cos(a) * r * .8, y = Math.sin(a) * r * 1.25;
    i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
  }
  ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.strokeStyle = '#e0ceff'; ctx.lineWidth = 1.8;
  for (let i = 0; i < 4; i++) { const a = t * 2 + i * 1.57; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * 22, Math.sin(a) * 30); ctx.stroke(); }
  ctx.restore(); _noGlow(ctx);
}

function drawRemains(ctx, t) {
  if (GFX.remains) {
    drawSprite(ctx, 'remains', 0, 8, 56, 1);
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(26, -12, 1, 26, -12, 26 + Math.sin(t * 5) * 3);
    g.addColorStop(0, 'rgba(255,190,90,0.45)'); g.addColorStop(1, 'rgba(255,150,50,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(26, -12, 30, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    return;
  }
  // fallen survivor skeleton with lantern
  _ell(ctx, 0, -2, 34, 12, '#120c10', 0);
  ctx.save(); ctx.rotate(-.25);
  ctx.beginPath(); ctx.moveTo(-22, -8); ctx.lineTo(22, -10); _ink(ctx, 6); ctx.stroke();
  _ink(ctx, 4); ctx.strokeStyle = '#cfc5aa'; ctx.beginPath(); ctx.moveTo(-18, -12); ctx.lineTo(16, -14); ctx.stroke();
  _circ(ctx, -28, -14, 9, '#cfc5aa', 2.6);
  ctx.fillStyle = '#110b0e'; _circ(ctx, -31, -15, 2.2, '#110b0e', 0); _circ(ctx, -26, -16, 2.2, '#110b0e', 0);
  for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(-8 + i * 9, -14); ctx.lineTo(-4 + i * 9, -4); _ink(ctx, 2.6); ctx.stroke(); }
  ctx.restore();
  // lantern
  ctx.save(); ctx.translate(26, -12); _glow(ctx, '#ffb44a', 18); _rr(ctx, -7, -12, 14, 16, 3, '#ffd76b', 2.4); _noGlow(ctx);
  ctx.beginPath(); ctx.arc(0, -12, 8, Math.PI, 0); _ink(ctx, 2); ctx.stroke(); ctx.restore();
}

function drawPickup(ctx, p, t) {
  const bob = Math.sin(t * 3 + p.seed) * 2.4;
  ctx.save(); ctx.translate(p.x, p.y);
  _ell(ctx, 0, 2, p.kind === 'weapon' || p.kind === 'relic' ? 18 : 11, 5.5, '#00000088', 0);
  ctx.translate(0, -8 + bob);
  if (p.kind === 'coin') {
    _circ(ctx, 0, 0, 6.5, '#e6b84c', 2); _circ(ctx, 0, 0, 3.4, '#9c6c1c', 1.4);
    ctx.fillStyle = '#fff0b0'; _circ(ctx, -2, -2, 1.6, '#fff0b0', 0);
  } else if (p.kind === 'heart') {
    if (GFX.heart) {
      // 손그림 심장 플라스크
      ctx.save(); _glow(ctx, '#ff4a5a', 12); drawSprite(ctx, 'heart', 0, 12, 30, 1); _noGlow(ctx); ctx.restore();
      ctx.restore(); return;
    }
    // heart flask
    _circ(ctx, 0, -2, 10, '#1a1316', 2.6); _circ(ctx, 0, -2, 7, '#d22a30', 1.4); _circ(ctx, -2.5, -4.5, 2.2, '#ff9a90', 0);
    _rr(ctx, -3, -16, 6, 7, 1.5, '#8b8f96', 2);
    _glow(ctx, '#ff4a5a', 12); _circ(ctx, 0, -2, 7, null, 0); _noGlow(ctx);
  } else if (p.kind === 'rune') {
    if (GFX.rune) {
      // 손그림 룬 방어막 석
      ctx.save(); ctx.rotate(Math.sin(t * 1.6 + p.seed) * 0.12); _glow(ctx, '#5ad1e8', 16); drawSprite(ctx, 'rune', 0, 14, 32, 1); _noGlow(ctx); ctx.restore();
      ctx.restore(); return;
    }
    // rune shield stone
    ctx.save(); ctx.rotate(t * 1.2);
    _poly(ctx, [0, -15, 12, 0, 0, 15, -12, 0], '#1d5a66', 2.6);
    _glow(ctx, '#5ad1e8', 14); _circ(ctx, 0, 0, 4.5, '#bdf2ff', 1.6); _noGlow(ctx);
    ctx.restore();
  } else if (p.kind === 'weapon') {
    // 바닥 드랍 무기 — 어두운 핏자국·먹빛 웅덩이 위에 놓인 녹슨 무기
    ctx.save(); ctx.globalAlpha = 0.75;
    _ell(ctx, 0, 21, 25, 8, '#070507', 0);
    _ell(ctx, -5, 22, 14, 4.4, '#3a0a0e', 0);
    _circ(ctx, 13, 24, 2.6, '#4a0c10', 0); _circ(ctx, -15, 20, 1.8, '#4a0c10', 0);
    ctx.restore();
    ctx.save(); _glow(ctx, RARITY[p.weapon.rarity].glow, 12);
    ctx.rotate(-Math.PI / 4 + Math.sin(t * 2 + p.seed) * .08); ctx.scale(1.12, 1.12);
    drawWeaponShape(ctx, p.weapon.type, p.weapon.rarity, t, { k: 0.78 }); ctx.restore();
    // pedestal ring — 은은한 잔불 테두리
    ctx.save(); ctx.globalAlpha = .38; ctx.strokeStyle = RARITY[p.weapon.rarity].col; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.ellipse(0, 24, 20, 7, 0, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
  } else if (p.kind === 'relic') {
    if (GFX.relic) {
      // 손그림 유물(미확인 — 검은 실루엣 위에 ?)
      ctx.save(); _glow(ctx, '#9a6bff', 16);
      ctx.drawImage(tintSprite('relic', '#2c1f45') || GFX.relic, -16, -18, 32, 32);
      _noGlow(ctx);
      ctx.globalCompositeOperation = 'source-over';
      ctx.fillStyle = '#cdb6ff'; ctx.font = 'bold 13px Georgia'; ctx.textAlign = 'center'; ctx.fillText('?', 0, 5);
      ctx.restore(); ctx.restore(); return;
    }
    ctx.save(); _glow(ctx, '#9a6bff', 16);
    _poly(ctx, [0, -15, 11, -7, 11, 7, 0, 16, -11, 7, -11, -7], '#2c1f45', 2.6);
    ctx.fillStyle = '#cdb6ff'; ctx.font = 'bold 15px Georgia'; ctx.textAlign = 'center'; ctx.fillText('?', 0, 5); ctx.restore();
  } else if (p.kind === 'torch') {
    _rr(ctx, -3, -4, 6, 22, 2, '#4a3220', 2); _glow(ctx, '#ffb44a', 16); _circ(ctx, 0, -10, 7, '#ffb44a', 2); _noGlow(ctx);
  }
  ctx.restore();
}

/* ============================================================
   ROOM BACKGROUND (baked)
   ============================================================ */
/* v2.5.0 파티 인원별 대형 방 — 기준 좌표(960×600)를 방 배율(1.0x / 1.8x / 2.4x)만큼 월드 좌표로 확장한다.
   ROOM.W/H/F 는 현재 run.partySize 의 배율이 적용된 월드 좌표(읽기 전용 getter), ROOM.BW/BH/BF 는 기준 좌표. */
const ROOM = {
  BW: 960, BH: 600, BF: { x1: 58, y1: 136, x2: 902, y2: 566 },
  _s: 0, _w: 960, _h: 600, _f: null,
  sync() {
    const s = (typeof partyRoomScale === 'function') ? partyRoomScale() : 1;
    if (s !== this._s || !this._f) {
      this._s = s; this._w = 960 * s; this._h = 600 * s;
      this._f = { x1: 58 * s, y1: 136 * s, x2: 902 * s, y2: 566 * s };
    }
  },
  get S() { this.sync(); return this._s; },
  get W() { this.sync(); return this._w; },
  get H() { this.sync(); return this._h; },
  get F() { this.sync(); return this._f; }
};
const DOOR_X = [230, 480, 730];
const DOOR_X4 = [150, 370, 590, 810];   // v2.4.0 찢어진 지도 조각 — 4갈래 문 배치
const DOOR_Y = 136;
const TORCH_X = [161, 404, 556, 799];
const PILLAR_X = [120, 355, 605, 840];
/* v2.5.0 현재 방 배율이 반영된 문·횃불·기둥 월드 좌표(기준 배율 1.0 이면 기존 배열 그대로) */
const _roomScaleCache = { s: 0, d3: null, d4: null, torches: null, pillars: null };
function roomScaleCache() {
  const s = ROOM.S;
  if (_roomScaleCache.s !== s) {
    _roomScaleCache.s = s;
    _roomScaleCache.d3 = s === 1 ? DOOR_X : DOOR_X.map(x => x * s);
    _roomScaleCache.d4 = s === 1 ? DOOR_X4 : DOOR_X4.map(x => x * s);
    _roomScaleCache.torches = s === 1 ? TORCH_X : TORCH_X.map(x => x * s);
    _roomScaleCache.pillars = s === 1 ? PILLAR_X : PILLAR_X.map(x => x * s);
  }
  return _roomScaleCache;
}
function doorXs3() { return roomScaleCache().d3; }
function doorXs4() { return roomScaleCache().d4; }
function doorXsForCount(n) { return (n >= 4) ? roomScaleCache().d4 : roomScaleCache().d3; }
function torchXs() { return roomScaleCache().torches; }
function pillarXs() { return roomScaleCache().pillars; }
function doorYNow() { return DOOR_Y * ROOM.S; }

function paintRoomBg(cv, floor, seed, doorCount) {
  const c = cv.getContext('2d');
  const rnd = _seed(seed * 7919 + floor * 31);
  const W = ROOM.BW, H = ROOM.BH, F = ROOM.BF;   // v2.5.0 배경은 항상 기준 960×600 좌표로 굽고, 월드에서 방 배율만큼 확대해 그린다
  const SC = cv.width / ROOM.BW;
  c.setTransform(1, 0, 0, 1, 0, 0);
  c.clearRect(0, 0, cv.width, cv.height);
  c.setTransform(SC, 0, 0, SC, 0, 0);
  c.fillStyle = '#080607'; c.fillRect(0, 0, W, H);
  const texFloor = GFX['tex_floor'], texWall = GFX['tex_wall'];
  const imgFloor = GFX['floor'], imgWall = GFX['wall'];

  /* ---------- FLOOR ---------- */
  const FW = F.x2 - F.x1, FH = F.y2 - F.y1;
  c.save(); c.beginPath(); c.rect(F.x1, F.y1, FW, FH); c.clip();
  if (imgFloor) {
    // 2.0:1 고밀도 손그림 석조 바닥(균열·핏자국·뼈)을 방 바닥에 cover로 깔고 방별 음영을 얹는다
    const ia = imgFloor.width / imgFloor.height, fa = FW / FH;
    let sw, sh, sx0, sy0;
    if (ia > fa) { sh = imgFloor.height; sw = sh * fa; sx0 = (imgFloor.width - sw) / 2; sy0 = 0; }
    else { sw = imgFloor.width; sh = sw / fa; sx0 = 0; sy0 = (imgFloor.height - sh) / 2; }
    c.drawImage(imgFloor, sx0, sy0, sw, sh, F.x1, F.y1, FW, FH);
    c.save(); c.globalCompositeOperation = 'multiply'; c.fillStyle = floor === 1 ? '#f0dac4' : (floor === 2 ? '#9cbfa4' : floor === 3 ? '#c4a0a0' : floor === 4 ? '#c8b48a' : floor === 5 ? '#7fb8b8' : floor === 6 ? '#c88a82' : floor === 7 ? '#c8a880' : '#8c7ab8'); c.fillRect(F.x1, F.y1, FW, FH); c.restore();
    if (floor === 2) { c.fillStyle = 'rgba(40,86,50,0.20)'; c.fillRect(F.x1, F.y1, FW, FH); }
    if (floor === 5) { c.fillStyle = 'rgba(20,66,74,0.30)'; c.fillRect(F.x1, F.y1, FW, FH); }
    if (floor === 6) { c.fillStyle = 'rgba(84,20,18,0.24)'; c.fillRect(F.x1, F.y1, FW, FH); }
    if (floor === 7) { c.fillStyle = 'rgba(74,48,14,0.20)'; c.fillRect(F.x1, F.y1, FW, FH); }
    if (floor === 8) { c.fillStyle = 'rgba(34,18,64,0.34)'; c.fillRect(F.x1, F.y1, FW, FH); }
    /* v2.0 층별 환경 바닥 연출 — 5층 얕은 물결, 6층 핏줄, 7층 쇠재·톱니 자국, 8층 공허 부식 */
    if (floor === 5) {
      for (let i = 0; i < 12; i++) { const wx = F.x1 + rnd() * FW, wy = F.y1 + rnd() * FH; c.strokeStyle = 'rgba(140,220,225,0.16)'; c.lineWidth = 1.6; c.beginPath(); c.ellipse(wx, wy, 24 + rnd() * 36, 7 + rnd() * 8, 0, 0, 6.28); c.stroke(); }
    } else if (floor === 6) {
      for (let i = 0; i < 8; i++) { const vx = F.x1 + rnd() * FW, vy = F.y1 + rnd() * FH; c.strokeStyle = 'rgba(150,24,26,0.34)'; c.lineWidth = 2.4; c.beginPath(); c.moveTo(vx, vy); c.quadraticCurveTo(vx + 30, vy + (rnd() - .5) * 40, vx + 70, vy + (rnd() - .5) * 20); c.stroke(); }
    } else if (floor === 7) {
      for (let i = 0; i < 10; i++) { const sx = F.x1 + rnd() * FW, sy = F.y1 + rnd() * FH; c.fillStyle = 'rgba(40,28,12,0.35)'; c.beginPath(); c.ellipse(sx, sy, 18 + rnd() * 22, 5, rnd(), 0, 6.28); c.fill(); }
    } else if (floor === 8) {
      for (let i = 0; i < 10; i++) { const vx = F.x1 + rnd() * FW, vy = F.y1 + rnd() * FH; c.strokeStyle = 'rgba(150,110,255,0.22)'; c.lineWidth = 1.8; c.beginPath(); c.ellipse(vx, vy, 14 + rnd() * 30, 6 + rnd() * 10, rnd() * 3, 0, 6.28); c.stroke(); }
    }
    // 방마다 다른 어둠·횃불빛 얼룩으로 단조로움을 없앤다
    for (let i = 0; i < 6; i++) {
      const x = F.x1 + rnd() * FW, y = F.y1 + rnd() * FH, r = 110 + rnd() * 170;
      const g = c.createRadialGradient(x, y, 0, x, y, r);
      const dark = rnd() < 0.55;
      g.addColorStop(0, dark ? 'rgba(8,5,8,0.28)' : 'rgba(255,205,150,0.08)'); g.addColorStop(1, 'rgba(0,0,0,0)');
      c.fillStyle = g; c.fillRect(x - r, y - r, r * 2, r * 2);
    }
  } else if (texFloor) {
    // hand-painted cracked flagstone texture, tiled
    const pat = texPattern(c, 'tex_floor', 1.12);
    c.fillStyle = pat || '#3c3337'; c.fillRect(F.x1, F.y1, FW, FH);
    // subtle per-room mottling so each room feels different
    for (let i = 0; i < 9; i++) {
      const x = F.x1 + rnd() * FW, y = F.y1 + rnd() * FH, r = 90 + rnd() * 150;
      const g = c.createRadialGradient(x, y, 0, x, y, r);
      const dark = rnd() < 0.55;
      g.addColorStop(0, dark ? 'rgba(8,5,8,0.24)' : 'rgba(255,215,170,0.07)'); g.addColorStop(1, 'rgba(0,0,0,0)');
      c.fillStyle = g; c.fillRect(x - r, y - r, r * 2, r * 2);
    }
    // floor palette: 1F dusty warm stone, 2F sickly plague green
    c.save(); c.globalCompositeOperation = 'multiply';
    c.fillStyle = floor === 1 ? '#d2c0b6' : '#8fb09a'; c.fillRect(F.x1, F.y1, FW, FH);
    c.restore();
    c.fillStyle = floor === 1 ? 'rgba(34,20,16,0.16)' : 'rgba(18,44,28,0.26)'; c.fillRect(F.x1, F.y1, FW, FH);
    // grime rings & cracked joints on top
    for (let i = 0; i < 26; i++) {
      const x = F.x1 + rnd() * FW, y = F.y1 + rnd() * FH, s = 6 + rnd() * 22;
      c.fillStyle = floor === 1 ? 'rgba(12,8,9,0.22)' : 'rgba(10,26,16,0.3)';
      c.beginPath(); c.ellipse(x, y, s, s * (0.45 + rnd() * 0.4), rnd() * 3, 0, 6.28); c.fill();
    }
  } else {
    const floorCols = floor === 1 ? ['#473d41', '#3f363a', '#51464a', '#383034'] : ['#35433f', '#2f3b37', '#3e4e48', '#29332f'];
    const T = 62;
    for (let gy = F.y1; gy < F.y2; gy += T) for (let gx = F.x1; gx < F.x2; gx += T) {
      const k = Math.floor(rnd() * floorCols.length);
      c.fillStyle = floorCols[k]; c.fillRect(gx, gy, T, T);
      c.strokeStyle = '#120d10'; c.lineWidth = 2; c.strokeRect(gx + 1, gy + 1, T - 2, T - 2);
    }
  }
  // blood pools & splats (layered wet ink-red)
  const splat = (x, y, s, col) => {
    c.fillStyle = col;
    c.beginPath();
    const n = 11;
    for (let i = 0; i <= n; i++) { const a = i / n * Math.PI * 2, r = s * (0.55 + rnd() * .6); i ? c.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r * .62) : c.moveTo(x + Math.cos(a) * r, y + Math.sin(a) * r * .62); }
    c.closePath(); c.fill();
    for (let i = 0; i < 8; i++) { const a = rnd() * 6.28, d = s * (1.1 + rnd() * 1.2); c.beginPath(); c.arc(x + Math.cos(a) * d, y + Math.sin(a) * d * .62, 1.2 + rnd() * 3.2, 0, 6.28); c.fill(); }
  };
  const nS = 5 + Math.floor(rnd() * 4);
  for (let i = 0; i < nS; i++) {
    const sx = F.x1 + 40 + rnd() * (FW - 80), sy = F.y1 + 34 + rnd() * (FH - 68), ss = 11 + rnd() * 26;
    splat(sx, sy, ss, '#2a070bb8'); splat(sx - 1, sy - 1, ss * 0.7, '#5a0f17a8');
    c.fillStyle = 'rgba(255,120,110,0.10)'; c.beginPath(); c.ellipse(sx - ss * 0.2, sy - ss * 0.16, ss * 0.3, ss * 0.12, -0.4, 0, 6.28); c.fill();
  }
  for (let i = 0; i < 5; i++) splat(F.x1 + 40 + rnd() * (FW - 80), F.y1 + 40 + rnd() * (FH - 80), 4 + rnd() * 8, '#6a121ccc');
  // bone fragments & skulls
  for (let i = 0; i < 12; i++) {
    const bx = F.x1 + 30 + rnd() * (FW - 60), by = F.y1 + 30 + rnd() * (FH - 60), a = rnd() * 3.14, l = 8 + rnd() * 9;
    c.save(); c.translate(bx, by); c.rotate(a); c.fillStyle = 'rgba(0,0,0,0.35)'; c.beginPath(); c.ellipse(1, 3, l * 0.62, 3.6, 0, 0, 6.28); c.fill();
    c.strokeStyle = '#b3a98d'; c.lineWidth = 3; c.lineCap = 'round';
    c.beginPath(); c.moveTo(-l / 2, 0); c.lineTo(l / 2, 0); c.stroke();
    c.fillStyle = '#b3a98d'; c.beginPath(); c.arc(-l / 2, 0, 2.7, 0, 6.28); c.arc(l / 2, 0, 2.7, 0, 6.28); c.fill();
    c.strokeStyle = '#0a0709'; c.lineWidth = 1; c.beginPath(); c.moveTo(-l / 2, -1.6); c.lineTo(l / 2, -1.6); c.stroke(); c.restore();
  }
  for (let i = 0; i < 3; i++) {
    const bx = F.x1 + 60 + rnd() * (FW - 120), by = F.y1 + 50 + rnd() * (FH - 100);
    c.save(); c.translate(bx, by); c.rotate((rnd() - 0.5) * 1.2); c.scale(0.72, 0.72);
    c.fillStyle = 'rgba(0,0,0,0.4)'; c.beginPath(); c.ellipse(2, 8, 14, 7, 0, 0, 6.28); c.fill();
    c.fillStyle = '#c9bfa4'; c.strokeStyle = '#0a0709'; c.lineWidth = 2.4;
    c.beginPath(); c.moveTo(-11, -3); c.quadraticCurveTo(-12, -14, 0, -14); c.quadraticCurveTo(12, -14, 11, -3); c.quadraticCurveTo(11, 4, 6, 6); c.lineTo(5, 11); c.lineTo(-5, 11); c.lineTo(-6, 6); c.quadraticCurveTo(-11, 4, -11, -3); c.closePath(); c.fill(); c.stroke();
    c.fillStyle = '#0d090c'; c.beginPath(); c.ellipse(-4.5, -4, 3.2, 3.6, -0.2, 0, 6.28); c.ellipse(4.5, -4, 3.2, 3.6, 0.2, 0, 6.28); c.fill();
    c.fillStyle = '#8e8470'; c.beginPath(); c.moveTo(0, -1); c.lineTo(-2, 3); c.lineTo(2, 3); c.fill();
    c.restore();
  }
  // ambient occlusion: wall shadow at top, edges darker
  let sg = c.createLinearGradient(0, F.y1, 0, F.y1 + 92);
  sg.addColorStop(0, 'rgba(0,0,0,0.62)'); sg.addColorStop(0.45, 'rgba(0,0,0,0.2)'); sg.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = sg; c.fillRect(F.x1, F.y1, FW, 92);
  sg = c.createLinearGradient(0, F.y2, 0, F.y2 - 70);
  sg.addColorStop(0, 'rgba(0,0,0,0.42)'); sg.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = sg; c.fillRect(F.x1, F.y2 - 70, FW, 70);
  sg = c.createLinearGradient(F.x1, 0, F.x1 + 64, 0);
  sg.addColorStop(0, 'rgba(0,0,0,0.45)'); sg.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = sg; c.fillRect(F.x1, F.y1, 64, FH);
  sg = c.createLinearGradient(F.x2, 0, F.x2 - 64, 0);
  sg.addColorStop(0, 'rgba(0,0,0,0.45)'); sg.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = sg; c.fillRect(F.x2 - 64, F.y1, 64, FH);
  c.restore();
  // floor edge ink
  c.strokeStyle = '#070506'; c.lineWidth = 5; c.strokeRect(F.x1, F.y1, FW, FH);
  c.strokeStyle = '#5a4c50'; c.lineWidth = 1.5; c.strokeRect(F.x1 - 3, F.y1 - 3, FW + 6, FH + 6);

  /* ---------- NORTH WALL ---------- */
  c.save(); c.beginPath(); c.rect(0, 0, W, F.y1); c.clip();
  if (imgWall) {
    // 7:1 손그림 석조 돌벽(쇠사슬·거미줄·핏자국)
    c.drawImage(imgWall, 0, 0, W, F.y1);
    c.save(); c.globalCompositeOperation = 'multiply'; c.fillStyle = floor === 1 ? '#c4ad9c' : '#98b4a2'; c.fillRect(0, 0, W, F.y1); c.restore();
    let wg0 = c.createLinearGradient(0, 0, 0, F.y1); wg0.addColorStop(0, 'rgba(0,0,0,0.74)'); wg0.addColorStop(0.36, 'rgba(0,0,0,0.16)'); wg0.addColorStop(0.8, 'rgba(0,0,0,0.10)'); wg0.addColorStop(1, 'rgba(0,0,0,0.42)');
    c.fillStyle = wg0; c.fillRect(0, 0, W, F.y1);
  } else if (texWall) {
    const pat = texPattern(c, 'tex_wall', 1.02);
    c.fillStyle = pat || '#3d3237'; c.fillRect(0, 0, W, F.y1);
    c.save(); c.globalCompositeOperation = 'multiply';
    c.fillStyle = floor === 1 ? '#b8a6a0' : '#9ab2a4'; c.fillRect(0, 0, W, F.y1);
    c.restore();
    c.fillStyle = 'rgba(16,10,12,0.20)'; c.fillRect(0, 0, W, F.y1);
  } else {
    const wallCol = floor === 1 ? '#40353a' : '#33423d';
    const wallHi = floor === 1 ? '#56484d' : '#45564f';
    c.fillStyle = wallCol; c.fillRect(0, 0, W, F.y1);
    for (let r = 0; r < 5; r++) {
      const by = r * 28 - 4, off = (r % 2) * 40;
      for (let bx = -40 + off; bx < W; bx += 80) { c.fillStyle = rnd() < .5 ? wallHi : wallCol; c.fillRect(bx + 2, by + 2, 76, 24); c.strokeStyle = '#120d10'; c.lineWidth = 2; c.strokeRect(bx + 2, by + 2, 76, 24); }
    }
  }
  // top cornice shadow band
  let wg = c.createLinearGradient(0, 0, 0, 44); wg.addColorStop(0, 'rgba(0,0,0,0.82)'); wg.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = wg; c.fillRect(0, 0, W, 44);
  c.fillStyle = '#0d090b'; c.fillRect(0, 0, W, 9);
  c.fillStyle = 'rgba(130,110,95,0.35)'; c.fillRect(0, 9, W, 2);
  // hanging chains
  for (const chx of [64, 300, 540, 900 - 120]) {
    c.strokeStyle = '#0a0709'; c.lineWidth = 5; c.setLineDash([7, 5]);
    c.beginPath(); c.moveTo(chx, 9); c.lineTo(chx, 42 + (chx % 17)); c.stroke(); c.setLineDash([]);
    c.strokeStyle = '#6b6e7a'; c.lineWidth = 2; c.setLineDash([7, 5]);
    c.beginPath(); c.moveTo(chx, 9); c.lineTo(chx, 42 + (chx % 17)); c.stroke(); c.setLineDash([]);
  }
  // wall grime & moss streaks
  for (let i = 0; i < 16; i++) {
    const gx = rnd() * W, gw = 10 + rnd() * 40, gy = 20 + rnd() * 40;
    const gg = c.createLinearGradient(0, gy, 0, F.y1);
    gg.addColorStop(0, 'rgba(8,6,8,0.34)'); gg.addColorStop(1, 'rgba(8,6,8,0)');
    c.fillStyle = gg; c.fillRect(gx, gy, gw, F.y1 - gy);
  }
  for (let i = 0; i < 8; i++) {
    c.fillStyle = floor === 1 ? 'rgba(64,78,44,0.32)' : 'rgba(80,112,60,0.4)';
    const mx = rnd() * W, my = 96 + rnd() * 34;
    c.beginPath(); c.ellipse(mx, my, 12 + rnd() * 22, 4 + rnd() * 5, 0, 0, 6.28); c.fill();
  }
  c.restore();

  // ---- carved arches / door frames at DOOR_X ----
  const arch = (cx, w) => {
    const top = 34, hw = w / 2, cy = top + hw;
    if (GFX.arch) {
      // 어두운 통로를 먼저 채우고, 가운데가 투명한 손그림 석조 아치 스프라이트를 덧씌운다
      c.save();
      c.beginPath(); c.moveTo(cx - 32, F.y1 + 2); c.lineTo(cx - 32, cy); c.arc(cx, cy, 32, Math.PI, 0); c.lineTo(cx + 32, F.y1 + 2); c.closePath();
      const og = c.createLinearGradient(0, top, 0, F.y1);
      og.addColorStop(0, '#030203'); og.addColorStop(0.62, '#0b0709'); og.addColorStop(1, '#1e1316');
      c.fillStyle = og; c.fill();
      c.restore();
      const dh = 140, dw = dh * GFX.arch.width / GFX.arch.height;
      c.save(); c.shadowColor = 'rgba(0,0,0,0.8)'; c.shadowBlur = 9; c.shadowOffsetY = 2;
      c.drawImage(GFX.arch, cx - dw / 2, F.y1 + 4 - dh, dw, dh);
      c.restore();
      return;
    }
    c.save();
    // frame stone ring (textured)
    const framePath = () => { c.beginPath(); c.moveTo(cx - hw - 13, F.y1); c.lineTo(cx - hw - 13, cy); c.arc(cx, cy, hw + 13, Math.PI, 0); c.lineTo(cx + hw + 13, F.y1); c.closePath(); };
    framePath();
    if (texWall) {
      const pat = texPattern(c, 'tex_wall', 0.62);
      c.fillStyle = pat || '#6d5a4a'; c.fill();
      c.save(); c.globalCompositeOperation = 'multiply'; c.fillStyle = '#c7b3a6'; c.fill(); c.restore();
      c.fillStyle = 'rgba(10,6,8,0.28)'; c.fill();
    } else { c.fillStyle = '#6d5a4a'; c.fill(); }
    // voussoir joints (radial)
    c.strokeStyle = '#0a0709'; c.lineWidth = 2.2;
    for (let i = 0; i <= 10; i++) {
      const a = Math.PI + i / 10 * Math.PI;
      c.beginPath(); c.moveTo(cx + Math.cos(a) * hw, cy + Math.sin(a) * hw); c.lineTo(cx + Math.cos(a) * (hw + 13), cy + Math.sin(a) * (hw + 13)); c.stroke();
    }
    for (const sy of [cy + 10, cy + 34]) {
      c.beginPath(); c.moveTo(cx - hw - 13, sy); c.lineTo(cx - hw, sy); c.moveTo(cx + hw, sy); c.lineTo(cx + hw + 13, sy); c.stroke();
    }
    // highlight arc
    c.strokeStyle = 'rgba(230,205,170,0.35)'; c.lineWidth = 2.5;
    c.beginPath(); c.arc(cx, cy, hw + 12, Math.PI + 0.15, -0.15); c.stroke();
    // ink outline
    c.strokeStyle = '#0a0709'; c.lineWidth = 3; framePath(); c.stroke();
    // dark opening
    c.beginPath(); c.moveTo(cx - hw, F.y1); c.lineTo(cx - hw, cy); c.arc(cx, cy, hw, Math.PI, 0); c.lineTo(cx + hw, F.y1); c.closePath();
    const og = c.createLinearGradient(0, top, 0, F.y1);
    og.addColorStop(0, '#030203'); og.addColorStop(0.65, '#0b0709'); og.addColorStop(1, '#1a1114');
    c.fillStyle = og; c.fill();
    // inner arch depth line
    c.strokeStyle = 'rgba(110,90,80,0.35)'; c.lineWidth = 2;
    c.beginPath(); c.moveTo(cx - hw + 7, F.y1 - 2); c.lineTo(cx - hw + 7, cy + 4); c.arc(cx, cy + 4, hw - 7, Math.PI, 0); c.lineTo(cx + hw - 7, F.y1 - 2); c.stroke();
    c.strokeStyle = '#0a0709'; c.lineWidth = 4;
    c.beginPath(); c.moveTo(cx - hw, F.y1); c.lineTo(cx - hw, cy); c.arc(cx, cy, hw, Math.PI, 0); c.lineTo(cx + hw, F.y1); c.stroke();
    // keystone
    _poly(c, [cx - 10, top - 12, cx, top - 25, cx + 10, top - 12, cx + 7, top + 2, cx - 7, top + 2], '#8a7663', 2.8);
    _poly(c, [cx - 4, top - 12, cx, top - 19, cx + 4, top - 12, cx + 3, top - 2, cx - 3, top - 2], '#5c4e42', 1.6);
    c.restore();
  };
  /* v2.4.0 찢어진 지도 조각 — 4갈래 문 방은 아치 4개를 그린다 */
  const _archXs = (doorCount >= 4 && typeof DOOR_X4 !== 'undefined') ? DOOR_X4 : DOOR_X;
  _archXs.forEach(x => arch(x, 96));

  // ---- side pillars (textured stone columns) ----
  for (const px of PILLAR_X) {
    if (GFX.pillar) {
      const ph = 139, pw = ph * GFX.pillar.width / GFX.pillar.height;
      c.save(); c.shadowColor = 'rgba(0,0,0,0.8)'; c.shadowBlur = 8; c.shadowOffsetX = 3;
      c.drawImage(GFX.pillar, px - pw / 2, F.y1 + 3 - ph, pw, ph);
      c.restore();
      continue;
    }
    c.save();
    c.fillStyle = '#0a0709'; c.fillRect(px - 15, 0, 30, F.y1);
    if (texWall) {
      c.save(); c.beginPath(); c.rect(px - 13, 0, 26, F.y1); c.clip();
      const pat = texPattern(c, 'tex_wall', 0.5);
      c.fillStyle = pat || '#4a3f43'; c.fillRect(px - 13, 0, 26, F.y1);
      c.save(); c.globalCompositeOperation = 'multiply'; c.fillStyle = '#c2b0a4'; c.fillRect(px - 13, 0, 26, F.y1); c.restore();
      // cylinder shading
      let cg = c.createLinearGradient(px - 13, 0, px + 13, 0);
      cg.addColorStop(0, 'rgba(0,0,0,0.55)'); cg.addColorStop(0.32, 'rgba(255,225,190,0.16)'); cg.addColorStop(0.62, 'rgba(0,0,0,0.05)'); cg.addColorStop(1, 'rgba(0,0,0,0.62)');
      c.fillStyle = cg; c.fillRect(px - 13, 0, 26, F.y1);
      c.restore();
    } else {
      c.fillStyle = '#44393d'; c.fillRect(px - 13, 0, 26, F.y1); c.fillStyle = '#5a4c50'; c.fillRect(px - 13, 0, 8, F.y1);
    }
    c.strokeStyle = '#0a0709'; c.lineWidth = 3; c.strokeRect(px - 13, 0, 26, F.y1);
    // block joints
    c.strokeStyle = 'rgba(10,7,9,0.75)'; c.lineWidth = 2;
    for (let jy = 22; jy < F.y1 - 10; jy += 30) { c.beginPath(); c.moveTo(px - 13, jy); c.lineTo(px + 13, jy); c.stroke(); }
    // capital & base
    for (const by of [16, F.y1 - 26]) {
      c.fillStyle = '#0a0709'; c.fillRect(px - 19, by - 2, 38, 14);
      c.fillStyle = '#6b5a50'; c.fillRect(px - 18, by, 36, 10);
      c.fillStyle = 'rgba(235,210,180,0.28)'; c.fillRect(px - 18, by, 36, 2.5);
      c.strokeStyle = '#0a0709'; c.lineWidth = 2; c.strokeRect(px - 18, by, 36, 10);
    }
    c.restore();
  }

  // ---- torch brackets (baked iron sconce; flames animated in above-dark pass) ----
  for (const tx of TORCH_X) {
    if (GFX.torch) break; // 손그림 횃불 스프라이트는 drawWallTorches에서 그린다
    c.save();
    c.fillStyle = '#0a0709'; c.fillRect(tx - 6, 86, 12, 26);
    c.fillStyle = '#3a2a22'; c.fillRect(tx - 4, 88, 8, 22);
    c.fillStyle = '#6b4a2e'; c.fillRect(tx - 2.5, 88, 3, 20);
    // iron cage
    c.fillStyle = '#26262c'; c.fillRect(tx - 11, 78, 22, 9);
    c.fillStyle = '#5c606c'; c.fillRect(tx - 11, 78, 22, 2.5);
    c.strokeStyle = '#0a0709'; c.lineWidth = 2.4; c.strokeRect(tx - 11, 78, 22, 9);
    c.restore();
  }

  /* ---------- SIDE & BOTTOM WALLS ---------- */
  const drawOuter = (x, y, w, h) => {
    c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip();
    if (texWall) {
      const pat = texPattern(c, 'tex_wall', 1.0);
      c.fillStyle = pat || '#171114'; c.fillRect(x, y, w, h);
      c.save(); c.globalCompositeOperation = 'multiply'; c.fillStyle = '#6f6068'; c.fillRect(x, y, w, h); c.restore();
      c.fillStyle = 'rgba(6,4,6,0.52)'; c.fillRect(x, y, w, h);
    } else {
      c.fillStyle = '#171114'; c.fillRect(x, y, w, h);
    }
    c.restore();
  };
  drawOuter(0, 0, F.x1 - 3, H);
  drawOuter(F.x2 + 3, 0, W - F.x2 - 3, H);
  drawOuter(0, F.y2 + 3, W, H - F.y2 - 3);
  // side wall darkening toward screen edges
  let eg = c.createLinearGradient(0, 0, 46, 0); eg.addColorStop(0, 'rgba(0,0,0,0.85)'); eg.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = eg; c.fillRect(0, 0, 46, H);
  eg = c.createLinearGradient(W, 0, W - 46, 0); eg.addColorStop(0, 'rgba(0,0,0,0.85)'); eg.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = eg; c.fillRect(W - 46, 0, 46, H);
  // bottom wall ledge (south) with stone lip
  c.fillStyle = '#3a3036'; c.fillRect(F.x1 - 6, F.y2 + 3, FW + 12, 12);
  c.fillStyle = 'rgba(235,210,180,0.22)'; c.fillRect(F.x1 - 6, F.y2 + 3, FW + 12, 2.5);
  c.strokeStyle = '#0a0709'; c.lineWidth = 3; c.strokeRect(F.x1 - 6, F.y2 + 3, FW + 12, 12);
  c.fillStyle = 'rgba(0,0,0,0.55)'; c.fillRect(F.x1 - 6, F.y2 + 15, FW + 12, 12);
  // wall baseboard ledge along north wall
  c.fillStyle = '#0a0709'; c.fillRect(-2, F.y1 - 15, W + 4, 17);
  if (texWall) {
    c.save(); c.beginPath(); c.rect(0, F.y1 - 13, W, 13); c.clip();
    const pat = texPattern(c, 'tex_wall', 0.55);
    c.fillStyle = pat || '#4a3f43'; c.fillRect(0, F.y1 - 13, W, 13);
    c.save(); c.globalCompositeOperation = 'multiply'; c.fillStyle = '#d0beb0'; c.fillRect(0, F.y1 - 13, W, 13); c.restore();
    c.restore();
  }
  c.fillStyle = 'rgba(240,215,185,0.24)'; c.fillRect(0, F.y1 - 13, W, 2.5);
  c.fillStyle = 'rgba(0,0,0,0.4)'; c.fillRect(0, F.y1 - 3, W, 3);
  c.strokeStyle = '#0a0709'; c.lineWidth = 2.5; c.strokeRect(-2, F.y1 - 14, W + 4, 14);

  /* ---------- v1.0.0 : 암울한 저채도·저명도 컬러 그레이딩 (차갑고 어두운 석조) ---------- */
  try {
    const tmpCv = document.createElement('canvas'); tmpCv.width = cv.width; tmpCv.height = cv.height;
    tmpCv.getContext('2d').drawImage(cv, 0, 0);
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.clearRect(0, 0, cv.width, cv.height);
    c.filter = 'saturate(0.42) brightness(0.66) contrast(1.16)';
    c.drawImage(tmpCv, 0, 0);
    c.filter = 'none';
    c.setTransform(SC, 0, 0, SC, 0, 0);
  } catch (e) { /* filter unsupported fallback below still darkens */ }
  // 층별 어두운 톤 (1층 암갈·흑회, 2층 독흑녹, 3층 피흑, 4층 흑금, 5층 심해 청록, 6층 검붉은 크림슨, 7층 녹슨 쇠·호박, 8층 칠흑·자줏빛)
  const tone = floor === 1 ? { ov: 'rgba(16,13,13,0.30)', mul: '#948a86' }
    : floor === 2 ? { ov: 'rgba(7,17,13,0.38)', mul: '#7c9086' }
    : floor === 3 ? { ov: 'rgba(20,5,8,0.42)', mul: '#8a6a70' }
    : floor === 4 ? { ov: 'rgba(18,13,6,0.38)', mul: '#92846a' }
    : floor === 5 ? { ov: 'rgba(4,18,22,0.46)', mul: '#6a8a96' }
    : floor === 6 ? { ov: 'rgba(24,4,6,0.44)', mul: '#8a5a58' }
    : floor === 7 ? { ov: 'rgba(20,13,4,0.40)', mul: '#8a7658' }
    : { ov: 'rgba(10,5,22,0.50)', mul: '#6e5c96' };
  const toneF = FLOORS[floor] || FLOORS[4];
  c.save(); c.fillStyle = tone.ov; c.fillRect(0, 0, W, H); c.restore();
  c.save(); c.globalCompositeOperation = 'multiply'; c.fillStyle = tone.mul; c.fillRect(0, 0, W, H); c.restore();
  // 방 외곽으로 갈수록 짙어지는 암전 (칠흑의 구석)
  const edgeG = c.createRadialGradient(W * 0.5, H * 0.56, 120, W * 0.5, H * 0.56, 620);
  edgeG.addColorStop(0, 'rgba(0,0,0,0)'); edgeG.addColorStop(0.55, 'rgba(0,0,0,0.22)'); edgeG.addColorStop(1, 'rgba(0,0,0,0.72)');
  c.fillStyle = edgeG; c.fillRect(0, 0, W, H);
}

/* ============================================================
   v2.0 층별 환경 함정 (바닥 가시 · 산성 웅덩이 · 저주 룬 · 공허 균열 · 철창 · 진자 도끼 · 톱니 · 중력 소용돌이)
   ============================================================ */
function drawTrap(c, tr, t) {
  const r = tr.r, k = tr.k || 0, stt = tr.state || 'idle';
  c.save(); c.translate(tr.x, tr.y);
  const active = stt === 'active', warn = stt === 'warn';
  const pulse = active ? 1 : (warn ? (0.35 + k * 0.65) : 0.12);
  const col = tr.col || '#c2282f';
  // 바닥 홈 · 베이스 원 (잉크 외곽)
  c.save(); c.scale(1, 0.64);
  c.globalAlpha = 0.5 + pulse * 0.35;
  c.fillStyle = '#08060a'; c.beginPath(); c.arc(0, 0, r * 0.98, 0, TAU); c.fill();
  c.fillStyle = 'rgba(20,16,20,0.9)'; c.beginPath(); c.arc(0, 0, r * 0.84, 0, TAU); c.fill();
  c.lineWidth = 4.5; c.strokeStyle = '#0a0709'; c.beginPath(); c.arc(0, 0, r * 0.98, 0, TAU); c.stroke();
  c.lineWidth = 2.4; c.globalAlpha = 0.35 + pulse * 0.65; c.strokeStyle = col; c.beginPath(); c.arc(0, 0, r * (0.64 + pulse * 0.26), 0, TAU); c.stroke();
  c.restore();
  if (warn || active) { c.save(); _glow(c, col, active ? 22 : 10); c.globalAlpha = active ? 0.85 : (0.4 + k * 0.4); c.strokeStyle = col; c.lineWidth = 2.6; c.beginPath(); c.ellipse(0, 0, r * (0.45 + k * 0.55), r * (0.45 + k * 0.55) * 0.62, 0, 0, TAU); c.stroke(); c.restore(); }
  if (tr.kind === 'spike') {
    // 1층 · 바닥 가시 함정 — 철판과 솟아오르는 가시
    c.save(); c.scale(1, 0.72); c.fillStyle = '#2e2c30'; c.strokeStyle = '#0a0709'; c.lineWidth = 3; c.beginPath(); c.arc(0, 0, r * 0.72, 0, TAU); c.fill(); c.stroke();
    for (let i = 0; i < 8; i++) { const a = i / 8 * TAU + 0.2; c.fillStyle = '#4a4748'; c.beginPath(); c.arc(Math.cos(a) * r * 0.36, Math.sin(a) * r * 0.36, 3.4, 0, TAU); c.fill(); }
    c.restore();
    const h = active ? 26 : (warn ? 4 + k * 8 : 0);
    for (let i = 0; i < 5; i++) { const a = i * 1.26, bx = Math.cos(a) * r * 0.42, by = Math.sin(a) * r * 0.42 * 0.64;
      _poly(c, [bx - 4, by, bx, by - h, bx + 4, by], '#c9c2b0', 2.2); _poly(c, [bx - 1.4, by, bx, by - h * 0.86, bx + 1.2, by], '#fff0d8', 0); }
  } else if (tr.kind === 'acid') {
    // 2층 · 산성 독웅덩이 — 끓는 녹색 웅덩이
    c.save(); c.globalAlpha = 0.72 + pulse * 0.2; const g = c.createRadialGradient(0, 0, 4, 0, 0, r); g.addColorStop(0, '#d2ff8a'); g.addColorStop(.55, '#7bc03a'); g.addColorStop(1, '#2a4a16'); c.fillStyle = g; c.beginPath(); c.ellipse(0, 0, r * 0.86, r * 0.56, 0, 0, TAU); c.fill(); c.restore();
    for (let i = 0; i < 5; i++) { const a = i * 1.5 + t * 0.8, bx = Math.cos(a) * r * 0.46, by = Math.sin(a) * r * 0.3 - (active ? 6 + (i % 3) * 5 : 0); const bs = (active ? 9 : 5) + (i % 2) * 3 + Math.sin(t * 5 + i) * 2; _circ(c, bx, by, bs, '#a8e04a', 2.4); _circ(c, bx - bs * .3, by - bs * .3, bs * .3, '#e6ffb8', 0); }
  } else if (tr.kind === 'rune') {
    // 3층 · 저주 핏빛 룬
    if (GFX.fx_rune_blood) { const D = r * 2 / 0.99; c.save(); c.scale(1, 0.64); c.rotate(t * 0.4); c.globalAlpha = 0.35 + pulse * 0.6; c.drawImage(GFX.fx_rune_blood, -D / 2, -D / 2, D, D); c.restore(); }
    if (active) { for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; const bx = Math.cos(a) * r * 0.5, by = Math.sin(a) * r * 0.3; _poly(c, [bx - 4, by, bx + Math.sin(t * 20 + i) * 3, by - 34 - (i % 2) * 10, bx + 4, by], '#c2282f', 2.2); } }
  } else if (tr.kind === 'voidrift') {
    // 4층 · 공허 균열
    if (GFX.fx_crack) { const D = r * 2 / 1.112; c.save(); c.scale(1, 0.7); c.globalAlpha = 0.4 + pulse * 0.55; c.drawImage(GFX.fx_crack, -D / 2, -D / 2, D, D); c.restore(); }
    c.save(); c.scale(1, 0.62); const vg = c.createRadialGradient(0, 0, 2, 0, 0, r * (warn ? 0.25 + k * 0.45 : (active ? 0.72 : 0.2))); vg.addColorStop(0, '#1a0c30'); vg.addColorStop(.7, '#7a4ad8'); vg.addColorStop(1, '#b48bff00'); c.fillStyle = vg; c.globalAlpha = 0.55 + pulse * 0.4; c.beginPath(); c.arc(0, 0, r * (warn ? 0.3 + k * 0.5 : (active ? 0.78 : 0.2)), 0, TAU); c.fill(); c.restore();
    if (warn || active) { for (let i = 0; i < 4; i++) { const a = i * 1.57 + t * 2; _poly(c, [Math.cos(a) * r * 0.7, Math.sin(a) * r * 0.44, Math.cos(a + .2) * (r + 6), Math.sin(a + .2) * (r + 6) * 0.62, Math.cos(a - .08) * r * 0.72, Math.sin(a - .08) * r * 0.46], '#b48bff', 1.6); } }
  } else if (tr.kind === 'cage') {
    // 5층 · 물속 가시 철창 — 물결 위로 솟는 쇠창살
    c.save(); c.globalAlpha = 0.6; c.strokeStyle = '#7fd6d0'; c.lineWidth = 2; c.beginPath(); c.ellipse(0, 2, r * 0.8, r * 0.46, 0, 0, TAU); c.stroke(); c.restore();
    const h = active ? 40 : (warn ? 6 + k * 14 : 6);
    c.save(); _glow(c, '#6fd6c8', active ? 16 : 4);
    for (let i = -2; i <= 2; i++) { const bx = i * r * 0.26; c.strokeStyle = '#0a0709'; c.lineWidth = 7; c.beginPath(); c.moveTo(bx, 4); c.lineTo(bx, -h); c.stroke(); c.strokeStyle = '#8aa4a8'; c.lineWidth = 3.4; c.beginPath(); c.moveTo(bx, 4); c.lineTo(bx, -h + 2); c.stroke(); _poly(c, [bx - 4, -h + 4, bx, -h - 10, bx + 4, -h + 4], '#b9d8dc', 1.8); }
    c.strokeStyle = '#8aa4a8'; c.lineWidth = 4; c.beginPath(); c.moveTo(-r * 0.62, -h * 0.5); c.lineTo(r * 0.62, -h * 0.5); c.stroke(); c.restore();
  } else if (tr.kind === 'pendulum') {
    // 6층 · 진자 도끼 & 잡아끄는 피구덩이
    c.save(); c.globalAlpha = 0.65 + pulse * 0.25; const pg = c.createRadialGradient(0, 0, 3, 0, 0, r); pg.addColorStop(0, '#a41c26'); pg.addColorStop(.7, '#4a0a10'); pg.addColorStop(1, '#14050700'); c.fillStyle = pg; c.beginPath(); c.ellipse(0, 0, r * 0.85, r * 0.54, 0, 0, TAU); c.fill(); c.restore();
    for (let i = 0; i < 3; i++) { const a = i * 1.3 + t * 0.5, bx = Math.cos(a) * r * 0.34, by = Math.sin(a) * r * 0.2; c.strokeStyle = 'rgba(210,60,50,0.6)'; c.lineWidth = 2; c.beginPath(); c.ellipse(bx, by, 8 + (i % 2) * 6, 3, 0, 0, TAU); c.stroke(); }
    // 진자 도끼: 위 매달린 쇠사슬과 반원 궤도
    const sw = active ? (k - 0.5) * 2.2 : (-0.9 + k * 1.8) * (warn ? 0.6 : 0.25);
    const ax = Math.sin(sw) * r * 0.9, ay = -Math.cos(sw) * r * 1.55;
    c.strokeStyle = '#0a0709'; c.lineWidth = 4; c.beginPath(); c.moveTo(0, -r * 1.7); c.lineTo(ax, ay - r * 0.3); c.stroke(); c.strokeStyle = '#8a8f96'; c.lineWidth = 1.8; c.beginPath(); c.moveTo(0, -r * 1.7); c.lineTo(ax, ay - r * 0.3); c.stroke();
    c.save(); c.translate(ax, ay); c.rotate(sw * 1.4 + 1.2); _poly(c, [-16, -3, 12, -14, 20, 0, 12, 14, -16, 3], '#8f929c', 2.6); _poly(c, [-4, -3, 10, -10, 14, 0, 10, 10, -4, 3], '#c2282f', 0); c.restore();
  } else if (tr.kind === 'sawfloor') {
    // 7층 · 고문 가시 & 톱니 바닥
    for (let i = 0; i < 3; i++) { const a = i / 3 * TAU + t * (active ? 2.6 : 0.4); const bx = Math.cos(a) * r * 0.34, by = Math.sin(a) * r * 0.34 * 0.64; c.save(); c.translate(bx, by); c.scale(1, 0.72); c.rotate(a * 2); c.fillStyle = '#6a6258'; c.strokeStyle = '#0a0709'; c.lineWidth = 2.2; c.beginPath(); for (let s = 0; s < 12; s++) { const sa = s / 12 * TAU, rr = s % 2 ? 0.72 : 1; c.lineTo(Math.cos(sa) * r * 0.24 * rr, Math.sin(sa) * r * 0.24 * rr); } c.closePath(); c.fill(); c.stroke(); _circ(c, 0, 0, r * 0.07, '#2a2420', 1.4); c.restore(); }
    const h = active ? 20 : (warn ? 4 + k * 9 : 0);
    for (let i = 0; i < 6; i++) { const a = i / 6 * TAU + 0.3, bx = Math.cos(a) * r * 0.72, by = Math.sin(a) * r * 0.72 * 0.64; _poly(c, [bx - 3.5, by, bx, by - h, bx + 3.5, by], '#d99a4a', 2); }
  } else if (tr.kind === 'vortex') {
    // 8층 · 심연 소용돌이 중력 균열
    for (let ring = 0; ring < 3; ring++) {
      const rr = r * (0.3 + ring * 0.24) * (1 + (active ? 0.12 * Math.sin(t * 9 + ring) : 0));
      c.save(); c.scale(1, 0.62); c.rotate(t * (1.6 + ring * 0.5) * (active ? 2.2 : 0.7));
      c.strokeStyle = '#0a0709'; c.lineWidth = 6; c.beginPath(); c.arc(0, 0, rr, 0, 2.2); c.stroke();
      c.strokeStyle = ring === 1 ? '#d9c2ff' : '#b48bff'; c.lineWidth = 2.8; c.beginPath(); c.arc(0, 0, rr, 0, 2.2); c.stroke(); c.restore();
    }
    c.save(); c.scale(1, 0.62); _glow(c, '#9a6bff', active ? 26 : 10); _circ(c, 0, 0, r * (active ? 0.24 : 0.14), '#12081f', 3); _circ(c, 0, 0, r * 0.07, '#e0ceff', 0); c.restore();
  }
  if (active) { c.save(); c.globalAlpha = 0.45; c.strokeStyle = col; c.lineWidth = 5; c.beginPath(); c.ellipse(0, 0, r, r * 0.64, 0, 0, TAU); c.stroke(); c.restore(); }
  c.restore();
}

/* animated wall torch flames — called in the above-dark pass */
/* v2.1 보스 방 벽 등불 — 보스전 중에는 소등(0), 보스 격파 순간 점화(0→1, 약 0.9초) 후 점등 유지 */
function torchLitK() {
  if (typeof App === 'undefined' || App.mode !== 'run' || typeof run === 'undefined' || !run || !run.room) return 1;
  if (run.room.type !== 'boss') return 1;
  if (!run.room.cleared) return 0;
  return Math.max(0, Math.min(1, run.room.igniteT == null ? 1 : run.room.igniteT));
}
let _torchDarkCv = null;
function torchDarkSprite() {
  if (_torchDarkCv) return _torchDarkCv;
  if (!GFX.torch) return null;
  const cv = document.createElement('canvas'); cv.width = GFX.torch.width; cv.height = GFX.torch.height;
  const x = cv.getContext('2d'); x.drawImage(GFX.torch, 0, 0);
  x.globalCompositeOperation = 'source-atop'; x.fillStyle = 'rgba(7,5,9,0.88)'; x.fillRect(0, 0, cv.width, cv.height);
  return (_torchDarkCv = cv);
}
function drawWallTorches(c, t) {
  const lit = torchLitK();
  /* v2.5.0 대형 방 — 횃불은 기준 좌표(960×600)로 그린 뒤 방 배율만큼 확대해 벽 등잔 위치를 맞춘다 */
  const _rs = ROOM.S;
  if (_rs !== 1) { c.save(); c.scale(_rs, _rs); drawWallTorchesInner(c, t, lit); c.restore(); }
  else drawWallTorchesInner(c, t, lit);
}
function drawWallTorchesInner(c, t, lit) {
  for (const tx of TORCH_X) {
    if (lit <= 0.001) {
      // 소등 상태 — 불꽃·빛무리 없이 그을린 쇠등잔 실루엣만 조용히 남는다
      const dm = torchDarkSprite();
      if (dm) {
        const h = 68, w = h * dm.width / dm.height;
        c.save(); c.translate(tx, 106); c.shadowColor = 'rgba(0,0,0,0.85)'; c.shadowBlur = 6; c.shadowOffsetX = 2; c.shadowOffsetY = 3;
        c.drawImage(dm, -w / 2, -h, w, h); c.restore();
      }
      continue;
    }
    const ig = Math.min(1, lit * 1.5);   // 점화 초반 빠르게 번지는 불
    // v2.1 벽 횃불 안정화 — 빠른 고주파 흔들림 제거, 아주 미세하고 느린 숨쉬기만
    const fl = Math.sin(t * 1.2 + tx * 0.7) * 0.5 + Math.sin(t * 1.9 + tx) * 0.5;
    c.save();
    c.globalCompositeOperation = 'lighter';
    const gr = (46 + fl * 1.2) * (0.84 + 0.16 * ig);
    const g = c.createRadialGradient(tx, 74, 2, tx, 74, gr);
    g.addColorStop(0, `rgba(255,150,60,${(0.34 * ig).toFixed(3)})`); g.addColorStop(0.4, `rgba(220,100,36,${(0.12 * ig).toFixed(3)})`); g.addColorStop(1, 'rgba(180,80,26,0)');
    c.fillStyle = g; c.beginPath(); c.arc(tx, 74, gr + 2, 0, TAU); c.fill();
    c.restore();
    const hh = (68 + fl * 0.7) * (0.88 + 0.12 * ig);
    if (GFX.torch) {
      // 손그림 철제 횃불 스프라이트 (미세한 느린 회전·스케일만 — 좌표·크기 흔들림 최소화)
      const h = hh, w = h * GFX.torch.width / GFX.torch.height;
      c.save(); c.translate(tx, 106); c.rotate(Math.sin(t * 1.4 + tx) * 0.011); c.scale(1 + fl * 0.005, 1 + fl * 0.008);
      c.globalAlpha = Math.min(1, 0.4 + ig * 0.6);
      c.shadowColor = 'rgba(0,0,0,0.85)'; c.shadowBlur = 6; c.shadowOffsetX = 2; c.shadowOffsetY = 3;
      c.drawImage(GFX.torch, -w / 2, -h, w, h); c.restore();
    } else {
      c.save();
      c.translate(tx, 0);
      const h = (26 + fl * 1.4) * (0.7 + 0.3 * ig);
      _glow(c, '#ff8a2a', 14);
      c.fillStyle = '#e2461c';
      c.beginPath(); c.moveTo(-8, 80); c.quadraticCurveTo(-11, 80 - h * 0.55, Math.sin(t * 1.6 + tx) * 1.1, 80 - h);
      c.quadraticCurveTo(11, 80 - h * 0.55, 8, 80); c.closePath(); c.fill();
      c.fillStyle = '#ff9a2e';
      c.beginPath(); c.moveTo(-5, 80); c.quadraticCurveTo(-7, 80 - h * 0.45, Math.sin(t * 2.0 + tx) * 0.8, 80 - h * 0.72);
      c.quadraticCurveTo(7, 80 - h * 0.45, 5, 80); c.closePath(); c.fill();
      c.fillStyle = '#ffe9a8';
      c.beginPath(); c.ellipse(0, 78 - h * 0.16, 3.2, 5.5 + fl * 0.5, 0, 0, TAU); c.fill();
      _noGlow(c);
      c.restore();
    }
    // 점화 순간 사방으로 튀는 불티 (igniteT 0 → 0.8 구간)
    if (lit < 0.8) {
      const ik = lit / 0.8;
      c.save(); c.globalCompositeOperation = 'lighter';
      for (let i = 0; i < 9; i++) {
        const a = (i / 9) * Math.PI * 2 + tx;
        const rr = 6 + ik * (26 + (i % 3) * 7);
        c.fillStyle = `rgba(255,${170 + (i % 3) * 20},90,${(0.9 * (1 - ik)).toFixed(3)})`;
        c.beginPath(); c.arc(tx + Math.cos(a) * rr, 74 + Math.sin(a) * rr * 0.8 - ik * 18, 2.2 * (1 - ik * 0.5), 0, TAU); c.fill();
      }
      c.restore();
    }
    // floating embers — 천천히 가볍게 떠오르는 불티
    for (let i = 0; i < 3; i++) {
      const k = ((t * (0.28 + i * 0.09) + i * 0.37 + tx * 0.01) % 1);
      c.fillStyle = `rgba(255,${150 + i * 30},60,${(1 - k) * 0.7 * ig})`;
      c.beginPath(); c.arc(tx + Math.sin(t * 1.0 + i * 2 + tx) * 4 * k, 72 - k * 38, 1.4 * (1 - k * 0.5), 0, TAU); c.fill();
    }
  }
}

/* v2.1 보스 방 클리어 후 열리는 둥근 룬 나선형 돌계단 — 생성 시안 스프라이트(굵은 먹선·셀 음영) + 개방/소환 연출 */
function drawStairs(ctx, t, o) {
  const ab = o && o.mode === 'abyss';
  const key = ab ? 'stairs_abyss' : 'stairs';
  const openT = o && o.t != null ? clamp01(o.t / 0.55) : 1;
  const e = openT < 1 ? 1 - Math.pow(1 - openT, 3) : 1;
  const pulse = 0.5 + 0.5 * Math.sin(t * 1.5);
  const H = 178 * (0.7 + 0.3 * e);   // 원형 계단 지름 ≈ 178px
  const rgb = ab ? '180,120,255' : '255,176,84';
  ctx.save();
  ctx.globalAlpha = e;
  // 바닥에 번지는 빛무리 (열려 있음을 알린다)
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  const gr = ctx.createRadialGradient(0, 0, 8, 0, 0, 128 + pulse * 8);
  gr.addColorStop(0, `rgba(${rgb},${(0.34 + pulse * 0.1).toFixed(3)})`);
  gr.addColorStop(0.55, `rgba(${rgb},${(0.13 + pulse * 0.05).toFixed(3)})`);
  gr.addColorStop(1, `rgba(${rgb},0)`);
  ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(0, 0, 138, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
  // 시안 스프라이트 — 계단 구멍 중심을 오브젝트 좌표에 맞춘다
  const img = GFX[key];
  if (img) {
    const w = H * img.width / img.height;
    ctx.drawImage(img, -w / 2, -H / 2, w, H);
  } else {
    _glow(ctx, ab ? '#b08cff' : '#ffb14a', 16); ctx.strokeStyle = ab ? '#d9c2ff' : '#ffd98a'; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.ellipse(0, 0, 74, 62, 0, 0, Math.PI * 2); ctx.stroke(); _noGlow(ctx);
  }
  // 회전하며 떠오르는 룬 불티 (개방 순간 밝게, 이후 잔잔히)
  for (let i = 0; i < 7; i++) {
    const k = ((t * (0.22 + i * 0.03) + i / 7) % 1);
    const a = i / 7 * Math.PI * 2 + t * 0.25;
    const rr = 62 + i * 5;
    const px = Math.cos(a) * rr, py = Math.sin(a) * rr * 0.78 - k * 32;
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    ctx.fillStyle = `rgba(${rgb},${((1 - k) * (0.34 + e * 0.42)).toFixed(3)})`;
    ctx.beginPath(); ctx.arc(px, py, 1.6 + (1 - k) * 1.4, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
  ctx.restore();
}

/* v2.1 4층 [진·심연] 해금 이후 — 안전 귀환용 고딕 출구 (성역 빛이 새어 나오는 철창 아치) */
function drawExitGate(ctx, t, o) {
  const openT = o && o.t != null ? clamp01(o.t / 0.55) : 1;
  const e = openT < 1 ? 1 - Math.pow(1 - openT, 3) : 1;
  const pulse = 0.5 + 0.5 * Math.sin(t * 1.4);
  const H = 166 * (0.72 + 0.28 * e);
  ctx.save();
  ctx.globalAlpha = e;
  // 따뜻한 성역 빛
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  const gr = ctx.createRadialGradient(0, -86, 6, 0, -86, 108 + pulse * 8);
  gr.addColorStop(0, `rgba(255,216,144,${(0.30 + pulse * 0.1).toFixed(3)})`);
  gr.addColorStop(0.55, `rgba(226,170,90,${(0.11 + pulse * 0.04).toFixed(3)})`);
  gr.addColorStop(1, 'rgba(180,120,60,0)');
  ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(0, -86, 116, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
  if (!drawSprite(ctx, 'exit_gate', 0, 4, H, 1)) {
    _glow(ctx, '#ffd98a', 14); ctx.strokeStyle = '#ffe6a8'; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(0, -70, 52, Math.PI, 0); ctx.stroke(); _noGlow(ctx);
  }
  // 문틈에서 떠오르는 촛불 불티
  for (let i = 0; i < 5; i++) {
    const k = ((t * (0.2 + i * 0.04) + i * 0.21) % 1);
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    ctx.fillStyle = `rgba(255,226,160,${((1 - k) * (0.3 + e * 0.4)).toFixed(3)})`;
    ctx.beginPath(); ctx.arc(Math.sin(t * 0.8 + i * 1.9) * 24, -40 - k * 88, 1.5 + (1 - k) * 1.3, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
  ctx.restore();
}

/* door in north wall */
const DOOR_COL = { battle: '#c6403a', treasure: '#d9ae4a', camp: '#e0913e', confession: '#b150a6', altar: '#5a8fd6', rift: '#9a6bff', boss: '#ff3a30', miniboss: '#ff8a4a' };
function doorColOf(type) { return DOOR_COL[type] || '#c6403a'; }
const _doorIconCache = {};
function doorIconCanvas(type) {
  const key = type + (GFX_READY ? ':g' : ':p');
  if (!_doorIconCache[key]) {
    const cv = document.createElement('canvas'); cv.width = 96; cv.height = 96;
    paintDoorIcon(cv, type);
    _doorIconCache[key] = cv;
  }
  return _doorIconCache[key];
}
function drawDoor(ctx, cx, type, state, t, floor, opts) {
  /* v2.5.0 대형 방 — 문은 기준 좌표(중심 cx/S, y 40..136)로 그린 뒤 방 배율만큼 확대해 벽 아치와 맞춘다 */
  const S = ROOM.S;
  if (S !== 1) {
    const cb = cx / S;
    ctx.save(); ctx.translate(cx, 0); ctx.scale(S, S); ctx.translate(-cb, 0);
    drawDoorInner(ctx, cb, type, state, t, floor, opts);
    ctx.restore();
    return;
  }
  drawDoorInner(ctx, cx, type, state, t, floor, opts);
}
function drawDoorInner(ctx, cx, type, state, t, floor, opts) {
  opts = opts || {};
  const w = 92, h = 96, x = cx - w / 2, y = 40;
  ctx.save();
  if (GFX.arch) {
    // 손그림 석조 아치 개구부(약 48×90)에 맞게 문을 축소해 그린다
    ctx.translate(cx, DOOR_Y + 4); ctx.scale(0.66, 0.66); ctx.translate(-cx, -(DOOR_Y + 4));
  }
  if (state === 'sealed' || state === 'closed') {
    // iron portcullis gate
    ctx.fillStyle = '#070506'; ctx.beginPath(); ctx.moveTo(x + 8, y + h); ctx.lineTo(x + 8, y + h * .42); ctx.arc(cx, y + h * .42, 38, Math.PI, 0); ctx.lineTo(x + w - 8, y + h); ctx.closePath(); ctx.fill();
    const bg = ctx.createLinearGradient(0, y, 0, y + h);
    bg.addColorStop(0, 'rgba(40,28,30,0.5)'); bg.addColorStop(1, 'rgba(4,3,4,0.9)');
    ctx.fillStyle = bg; ctx.fillRect(x + 8, y, w - 16, h);
    if (GFX.gate) {
      // 손그림 철문(격자) 스프라이트
      const gh = h, gw = gh * GFX.gate.width / GFX.gate.height;
      ctx.drawImage(GFX.gate, cx - gw / 2, y, gw, gh);
    } else {
      // vertical bars (iron with highlight)
      for (let i = 0; i <= 6; i++) {
        const bx = x + i * w / 6;
        ctx.strokeStyle = '#0a0709'; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(bx, y); ctx.lineTo(bx, y + h); ctx.stroke();
        ctx.strokeStyle = '#4a4046'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(bx, y); ctx.lineTo(bx, y + h); ctx.stroke();
        ctx.strokeStyle = 'rgba(190,170,150,0.40)'; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(bx - 1.2, y); ctx.lineTo(bx - 1.2, y + h); ctx.stroke();
      }
      // horizontal bands
      for (let j = 0; j < 3; j++) {
        const by = y + 16 + j * 30;
        ctx.strokeStyle = '#0a0709'; ctx.lineWidth = 6.5; ctx.beginPath(); ctx.moveTo(x, by); ctx.lineTo(x + w, by); ctx.stroke();
        ctx.strokeStyle = '#3c3338'; ctx.lineWidth = 3.5; ctx.beginPath(); ctx.moveTo(x, by); ctx.lineTo(x + w, by); ctx.stroke();
        ctx.strokeStyle = 'rgba(190,170,150,0.32)'; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(x, by - 1.2); ctx.lineTo(x + w, by - 1.2); ctx.stroke();
        for (let i = 0; i <= 6; i++) { ctx.fillStyle = '#6b6068'; ctx.beginPath(); ctx.arc(x + i * w / 6, by, 2.4, 0, 6.283); ctx.fill(); }
      }
    }
    if (state === 'sealed') {
      // red X chains seal
      ctx.save(); _glow(ctx, '#ff2a2a', 16);
      ctx.strokeStyle = '#0a0709'; ctx.lineWidth = 12; ctx.beginPath(); ctx.moveTo(x + 8, y + 10); ctx.lineTo(x + w - 8, y + h - 8); ctx.moveTo(x + w - 8, y + 10); ctx.lineTo(x + 8, y + h - 8); ctx.stroke();
      ctx.strokeStyle = '#a41c26'; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(x + 8, y + 10); ctx.lineTo(x + w - 8, y + h - 8); ctx.moveTo(x + w - 8, y + 10); ctx.lineTo(x + 8, y + h - 8); ctx.stroke();
      ctx.strokeStyle = '#ff6a5c'; ctx.lineWidth = 2; ctx.setLineDash([6, 5]); ctx.beginPath(); ctx.moveTo(x + 8, y + 10); ctx.lineTo(x + w - 8, y + h - 8); ctx.moveTo(x + w - 8, y + 10); ctx.lineTo(x + 8, y + h - 8); ctx.stroke(); ctx.setLineDash([]);
      _noGlow(ctx); ctx.restore();
      ctx.strokeStyle = '#ff6a5c'; ctx.lineWidth = 2.5; ctx.strokeRect(x + 4, y + 4, w - 8, h - 8);
      ctx.fillStyle = '#0a0709'; ctx.fillRect(cx - 16, y + h / 2 - 10, 32, 18);
      ctx.fillStyle = '#ff5a4c'; ctx.font = 'bold 12px Georgia'; ctx.textAlign = 'center'; ctx.fillText('봉쇄', cx, y + h / 2 + 3);
    } else {
      // heavy padlock
      ctx.save(); ctx.translate(cx, y + h / 2);
      ctx.strokeStyle = '#0a0709'; ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(0, -8, 8, Math.PI, 0); ctx.stroke();
      ctx.strokeStyle = '#6b6e7a'; ctx.lineWidth = 3.4; ctx.beginPath(); ctx.arc(0, -8, 8, Math.PI, 0); ctx.stroke();
      _rr(ctx, -10, -8, 20, 17, 3, '#5a4d42', 2.6);
      _rr(ctx, -7, -5, 14, 4, 1.5, 'rgba(230,205,170,0.25)', 0);
      _circ(ctx, 0, 0.5, 2.2, '#0a0709', 0);
      ctx.restore();
    }
  } else if (state === 'open') {
    const info = ROOMS[type] || ROOMS.battle;
    const col = doorColOf(type);
    const hot = !!opts.hot;
    // portal glow
    const g = ctx.createRadialGradient(cx, y + h * .6, 4, cx, y + h * .6, w * (hot ? .86 : .74));
    g.addColorStop(0, col + 'ee'); g.addColorStop(.45, col + (hot ? '77' : '66')); g.addColorStop(1, '#00000000');
    ctx.fillStyle = g; ctx.fillRect(x - 30, y - 24, w + 60, h + 50);
    ctx.save(); _glow(ctx, col, hot ? 28 : 20);
    // thick ink arch frame around the opening
    ctx.fillStyle = '#050305'; ctx.beginPath(); ctx.moveTo(cx - 38, y + h); ctx.lineTo(cx - 38, y + h * .46);
    ctx.arc(cx, y + h * .46, 38, Math.PI, 0); ctx.lineTo(cx + 38, y + h); ctx.closePath(); ctx.fill();
    if (hot) { ctx.strokeStyle = '#f4dcae'; ctx.lineWidth = 2.2; ctx.globalAlpha = .85; ctx.stroke(); ctx.globalAlpha = 1; }
    // swirling portal vortex
    for (let k = 0; k < 3; k++) {
      ctx.strokeStyle = col; ctx.globalAlpha = 0.45 + k * 0.2; ctx.lineWidth = 4 - k;
      ctx.beginPath(); ctx.arc(cx, y + h * .55, 31 - k * 7 + Math.sin(t * 3 + k * 1.3) * 2.5, t * (1.4 + k * 0.5), t * (1.4 + k * 0.5) + Math.PI * (1.1 + k * 0.3)); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    ctx.lineWidth = 3.5; ctx.beginPath(); ctx.arc(cx, y + h * .55, 32, 0, Math.PI * 2); ctx.stroke();
    ctx.restore();
    // floating room emblem (the full room info panel appears only when the player approaches)
    drawDoorEmblem(ctx, cx, type, t, { hot: hot, ey: y + h * .56 + Math.sin(t * 2.4 + cx) * 1.8 });
    // pulsing chevron
    ctx.fillStyle = col; ctx.globalAlpha = hot ? (.9 + Math.sin(t * 9) * .1) : (.5 + Math.sin(t * 5) * .3);
    ctx.beginPath(); ctx.moveTo(cx - 12, y + 12); ctx.lineTo(cx, y - 2); ctx.lineTo(cx + 12, y + 12); ctx.lineTo(cx, y + 6); ctx.closePath(); ctx.fill();
    ctx.globalAlpha = 1;
  }
  ctx.restore();
}

/* v2.2.2 — 열린 문 위의 방 문양(원형 엠블럼 + 방 아이콘). 어둠 오버레이 위에서도 다시 그려 문 문양이 늘 선명하게 보인다 */
function drawDoorEmblem(ctx, cx, type, t, opts) {
  opts = opts || {};
  const col = doorColOf(type), hot = !!opts.hot;
  const ey = (opts.ey != null) ? opts.ey : (40 + 96 * .56 + Math.sin(t * 2.4 + cx) * 1.8);
  ctx.save();
  ctx.translate(cx, ey);
  _glow(ctx, col, hot ? 18 : 12);
  _circ(ctx, 0, 0, 24, '#120c10f2', 3);
  _circ(ctx, 0, 0, 20.5, col + '44', 1.8);
  _noGlow(ctx);
  const ico = doorIconCanvas(type);
  if (ico) ctx.drawImage(ico, -17, -17, 34, 34);
  ctx.restore();
}

/* 인월드 문 안내 패널 — 플레이어가 문 앞에 다가가면 문 위에 뜬다 */
function drawDoorPanel(c, d, t, idx) {
  const info = ROOMS[d.type] || ROOMS.battle;
  const col = doorColor(d.type);
  const r = doorPanelRect(d);
  const bob = Math.sin(t * 3.2) * 2.2;
  const px = r.x, py = r.y + bob, pw = r.w, ph = r.h;
  c.save();
  // drop shadow
  c.fillStyle = 'rgba(0,0,0,0.55)'; c.beginPath(); c.roundRect(px + 4, py + 6, pw, ph, 8); c.fill();
  // plate
  const g = c.createLinearGradient(0, py, 0, py + ph);
  g.addColorStop(0, '#3a2e31f2'); g.addColorStop(.45, '#241b1ff2'); g.addColorStop(1, '#120c0ff5');
  c.fillStyle = g; c.beginPath(); c.roundRect(px, py, pw, ph, 7); c.fill();
  const pat = (typeof texPattern === 'function') ? texPattern(c, 'tex_iron', 0.45) : null;
  if (pat) { c.save(); c.globalAlpha = .28; c.fillStyle = pat; c.beginPath(); c.roundRect(px, py, pw, ph, 7); c.fill(); c.restore(); }
  // ink outline + gilded inner line + type-color glow edge
  c.lineJoin = 'round';
  c.strokeStyle = '#070508'; c.lineWidth = 5.5; c.beginPath(); c.roundRect(px, py, pw, ph, 7); c.stroke();
  c.save(); _glow(c, col, 14); c.strokeStyle = col; c.lineWidth = 2; c.beginPath(); c.roundRect(px + 2.4, py + 2.4, pw - 4.8, ph - 4.8, 5); c.stroke(); c.restore();
  c.strokeStyle = '#b9965c88'; c.lineWidth = 1; c.beginPath(); c.roundRect(px + 5.5, py + 5.5, pw - 11, ph - 11, 4); c.stroke();
  // corner rivets
  for (const [rx, ry] of [[px + 9, py + 9], [px + pw - 9, py + 9], [px + 9, py + ph - 9], [px + pw - 9, py + ph - 9]]) {
    _circ(c, rx, ry, 2.2, '#8d7a63', 1.2); c.fillStyle = '#e8d6b8aa'; c.beginPath(); c.arc(rx - .7, ry - .7, .8, 0, TAU); c.fill();
  }
  // pointer triangle pointing down toward the door
  const tx = clamp(d.x, px + 24, px + pw - 24);
  c.fillStyle = '#120c0f'; c.beginPath(); c.moveTo(tx - 9, py + ph - 1); c.lineTo(tx, py + ph + 11); c.lineTo(tx + 9, py + ph - 1); c.closePath(); c.fill();
  c.strokeStyle = col; c.lineWidth = 2; c.beginPath(); c.moveTo(tx - 9, py + ph - 1); c.lineTo(tx, py + ph + 11); c.lineTo(tx + 9, py + ph - 1); c.stroke();
  // dashed lead line to the door when the panel had to shift away from it
  if (Math.abs(d.x - tx) > 30) {
    c.save(); c.strokeStyle = col; c.globalAlpha = .55; c.lineWidth = 1.8; c.setLineDash([5, 5]);
    c.beginPath(); c.moveTo(tx, py + ph + 11); c.lineTo(d.x, 142); c.stroke(); c.restore();
  }
  // room icon medallion
  const ix = px + 40, iy = py + ph * .5;
  c.save(); c.translate(ix, iy);
  _glow(c, col, 12);
  _circ(c, 0, 0, 29, '#0d080b', 3);
  _circ(c, 0, 0, 26, col + '26', 1.6);
  _noGlow(c);
  const ico = doorIconCanvas(d.type);
  if (ico) c.drawImage(ico, -23, -23, 46, 46);
  c.restore();
  // room name / en / description
  const tx0 = px + 78, maxW = pw - 78 - 12;
  c.textAlign = 'left'; c.textBaseline = 'alphabetic';
  c.font = 'bold 21px "Noto Serif CJK KR",Georgia,serif';
  c.lineWidth = 4; c.strokeStyle = '#070508'; c.strokeText(info.ko, tx0, py + 36);
  c.fillStyle = '#f6e7c9'; c.fillText(info.ko, tx0, py + 36);
  c.font = 'bold 9.5px Georgia,serif'; c.fillStyle = col;
  c.fillText(info.en + ' ROOM', tx0 + 1, py + 50);
  // description (2-line wrap)
  c.font = '11.5px "Noto Serif CJK KR",sans-serif'; c.fillStyle = '#cdbb9d';
  const words = info.desc.split(' '); let line = '', ly = py + 68;
  for (const wd of words) {
    const test = line ? line + ' ' + wd : wd;
    if (c.measureText(test).width > maxW && line) { c.fillText(line, tx0, ly); ly += 14; line = wd; if (ly > py + 84) break; }
    else line = test;
  }
  if (line && ly <= py + 86) c.fillText(line, tx0, ly);
  // prompt pill
  const touch = !!App.touchMode;
  const label = touch ? '탭하여 진입' : '문을 열고 진입';
  const pillY = py + ph - 25, pillX = tx0, pillW = maxW, pillH = 19;
  c.fillStyle = '#0a0608d8'; c.beginPath(); c.roundRect(pillX, pillY, pillW, pillH, 4); c.fill();
  c.save(); _glow(c, '#ffb648', 8); c.strokeStyle = '#d9ae6a'; c.lineWidth = 1.4; c.beginPath(); c.roundRect(pillX, pillY, pillW, pillH, 4); c.stroke(); c.restore();
  if (!touch) {
    c.fillStyle = '#e3caa0'; c.beginPath(); c.roundRect(pillX + 4, pillY + 2.5, 17, 14, 2.5); c.fill();
    c.fillStyle = '#1a0f08'; c.font = 'bold 11px Georgia,serif'; c.textAlign = 'center'; c.fillText('E', pillX + 12.5, pillY + 13.2);
    c.textAlign = 'left';
    c.fillStyle = '#ffe6a8'; c.font = 'bold 11.5px "Noto Serif CJK KR",serif';
    c.fillText(label, pillX + 27, pillY + 13.8);
    c.fillStyle = '#9a8469'; c.font = '9.5px "Noto Serif CJK KR",serif'; c.textAlign = 'right';
    c.fillText('되돌릴 수 없다', pillX + pillW - 6, pillY + 13.5);
    c.textAlign = 'left';
  } else {
    c.fillStyle = '#ffe6a8'; c.font = 'bold 11.5px "Noto Serif CJK KR",serif'; c.textAlign = 'center';
    c.fillText(label + ' — 되돌릴 수 없다', pillX + pillW / 2, pillY + 13.8);
    c.textAlign = 'left';
  }
  c.restore();
}

/* south (entrance) gate — sealed behind */
function drawBackGate(ctx, t, sealed) {
  const S = ROOM.S;
  if (S !== 1) { ctx.save(); ctx.scale(S, S); drawBackGateInner(ctx, t, sealed); ctx.restore(); return; }
  drawBackGateInner(ctx, t, sealed);
}
function drawBackGateInner(ctx, t, sealed) {
  const cx = 480, w = 110, h = 30, y = ROOM.BF.y2 - 12;
  ctx.save();
  ctx.fillStyle = '#0b0709'; ctx.fillRect(cx - w / 2, y, w, h);
  ctx.strokeStyle = sealed ? '#a41c26' : '#4a3e42'; ctx.lineWidth = sealed ? 5 : 4;
  for (let i = 0; i <= 5; i++) { ctx.beginPath(); ctx.moveTo(cx - w / 2 + i * w / 5, y); ctx.lineTo(cx - w / 2 + i * w / 5, y + h); ctx.stroke(); }
  if (sealed) {
    _glow(ctx, '#ff2a2a', 10);
    ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(cx - w / 2 + 6, y + 3); ctx.lineTo(cx + w / 2 - 6, y + h - 3); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(cx + w / 2 - 6, y + 3); ctx.lineTo(cx - w / 2 + 6, y + h - 3); ctx.stroke(); _noGlow(ctx);
    ctx.fillStyle = '#ff8a80'; ctx.font = 'bold 11px "Noto Serif CJK KR",serif'; ctx.textAlign = 'center'; ctx.fillText('뒤쪽 문 봉쇄됨', cx, y - 10);
  }
  ctx.restore();
}

/* ============================================================
   SKULL VIAL / HUD / MINIMAP / ICONS
   ============================================================ */
function paintSkullVial(cv, frac, t) {
  const c = cv.getContext('2d'); const W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  c.save(); c.scale(W / 120, H / 120);
  const bodyPath = () => {
    c.beginPath();
    c.moveTo(48, 17); c.lineTo(48, 30);
    c.bezierCurveTo(48, 40, 13, 43, 13, 76);
    c.bezierCurveTo(13, 105, 33, 115, 60, 115);
    c.bezierCurveTo(87, 115, 107, 105, 107, 76);
    c.bezierCurveTo(107, 43, 72, 40, 72, 30);
    c.lineTo(72, 17); c.closePath();
  };
  // metal mounting ring behind the flask
  c.save(); _glow(c, '#000', 6);
  c.beginPath(); c.arc(60, 72, 52, 0, Math.PI * 2); c.fillStyle = '#120c0f'; c.fill(); _ink(c, 3); c.stroke();
  c.restore();
  c.strokeStyle = '#5a4a42'; c.lineWidth = 2.2; c.beginPath(); c.arc(60, 72, 48, 0, Math.PI * 2); c.stroke();
  for (let i = 0; i < 8; i++) { const a = i / 8 * TAU + 0.39; _circ(c, 60 + Math.cos(a) * 50, 72 + Math.sin(a) * 50, 2.2, '#b79c7a', 1.2); }
  // glass back
  bodyPath(); c.fillStyle = '#180f13'; c.fill();
  // liquid (clipped inside flask)
  c.save(); bodyPath(); c.clip();
  const f = clamp01(frac);
  const surface = 110 - 84 * f;
  const lg = c.createLinearGradient(0, surface, 0, 118);
  lg.addColorStop(0, '#ff6a5c'); lg.addColorStop(.3, '#d0242c'); lg.addColorStop(.72, '#8a0e18'); lg.addColorStop(1, '#48060c');
  c.fillStyle = lg;
  c.beginPath(); c.moveTo(6, 122);
  for (let x = 6; x <= 114; x += 4) {
    const y = surface + Math.sin(x * 0.11 + t * 3.1) * 2.6 + Math.sin(x * 0.29 - t * 2.1) * 1.2;
    c.lineTo(x, y);
  }
  c.lineTo(114, 122); c.closePath(); c.fill();
  // liquid top surface highlight
  c.strokeStyle = '#ffb0a4'; c.lineWidth = 2.2; c.beginPath();
  for (let x = 8; x <= 112; x += 4) {
    const y = surface + Math.sin(x * 0.11 + t * 3.1) * 2.6 + Math.sin(x * 0.29 - t * 2.1) * 1.2;
    x === 8 ? c.moveTo(x, y) : c.lineTo(x, y);
  }
  c.stroke();
  // rising bubbles
  for (let i = 0; i < 6; i++) {
    const bx = 24 + ((i * 37) % 70);
    const bt = (t * (0.28 + i * 0.05) + i * 0.23) % 1;
    const by = 110 - bt * (110 - surface - 4);
    c.globalAlpha = 0.6 * (1 - bt) * (bt < 0.1 ? bt * 10 : 1);
    c.beginPath(); c.arc(bx + Math.sin(t * 3 + i * 2) * 3.5, by, 2 + (i % 3) * 0.9, 0, TAU);
    c.fillStyle = '#ffc4b8'; c.fill();
  }
  c.globalAlpha = 1;
  // ---- skull submerged in the flask ----
  c.save(); c.translate(60, 79);
  const bone = '#ecdfcb', bone2 = '#b3a288', bone3 = '#8a7a64';
  c.beginPath();
  c.moveTo(-27, -1); c.bezierCurveTo(-29, -27, -13, -33, 0, -33);
  c.bezierCurveTo(13, -33, 29, -27, 27, -1);
  c.bezierCurveTo(27, 11, 19, 15, 16, 19); c.lineTo(15, 28); c.lineTo(-15, 28); c.lineTo(-16, 19);
  c.bezierCurveTo(-19, 15, -27, 11, -27, -1); c.closePath();
  c.fillStyle = bone; c.fill(); _ink(c, 3.8); c.stroke();
  // cel shading right + bottom
  c.save(); c.clip();
  c.fillStyle = bone2; c.beginPath(); c.moveTo(5, -36); c.lineTo(32, -36); c.lineTo(32, 30); c.lineTo(5, 30); c.closePath(); c.fill();
  c.fillStyle = bone3; c.beginPath(); c.ellipse(-2, 30, 26, 7, 0, 0, TAU); c.fill();
  c.fillStyle = '#fff6e2'; c.beginPath(); c.ellipse(-13, -24, 9, 4, -0.5, 0, TAU); c.fill();
  c.restore();
  // eye sockets
  c.fillStyle = '#140c10';
  c.beginPath(); c.ellipse(-11.5, -5, 9, 9.4, -0.16, 0, TAU); c.fill();
  c.beginPath(); c.ellipse(11.5, -5, 9, 9.4, 0.16, 0, TAU); c.fill();
  // ember pupils pulsing with HP fraction
  const glowK = 0.55 + Math.sin(t * 4) * 0.2 + (1 - f) * 0.25;
  _glow(c, '#ff3b33', 11);
  c.fillStyle = 'rgba(255,80,60,' + Math.min(1, glowK).toFixed(2) + ')';
  c.beginPath(); c.arc(-11.5, -4.4, 3.2, 0, TAU); c.fill();
  c.beginPath(); c.arc(11.5, -4.4, 3.2, 0, TAU); c.fill();
  c.fillStyle = '#ffe0b0'; c.beginPath(); c.arc(-12.4, -5.4, 1.1, 0, TAU); c.fill(); c.beginPath(); c.arc(10.6, -5.4, 1.1, 0, TAU); c.fill();
  _noGlow(c);
  // nose cavity
  c.fillStyle = '#140c10'; c.beginPath(); c.moveTo(0, 3.6); c.lineTo(-4.8, 12); c.quadraticCurveTo(0, 14, 4.8, 12); c.closePath(); c.fill();
  // teeth
  c.strokeStyle = '#140c10'; c.lineWidth = 2.2; c.lineCap = 'round';
  for (let i = -2; i <= 2; i++) { c.beginPath(); c.moveTo(i * 5.5, 17); c.lineTo(i * 5.5, 28); c.stroke(); }
  c.beginPath(); c.moveTo(-15, 16.4); c.quadraticCurveTo(0, 19.6, 15, 16.4); c.stroke();
  // cracks on the cranium
  c.strokeStyle = '#85735c'; c.lineWidth = 1.5;
  c.beginPath(); c.moveTo(-21, -18); c.lineTo(-15, -12.5); c.lineTo(-18, -7); c.stroke();
  c.beginPath(); c.moveTo(20, -22); c.lineTo(15, -16); c.lineTo(19, -11); c.stroke();
  c.restore();
  // glass specular reflections over the flask
  c.globalAlpha = 0.34; c.fillStyle = '#ffffff';
  c.beginPath(); c.ellipse(29, 66, 6.5, 27, 0.32, 0, TAU); c.fill();
  c.globalAlpha = 0.16; c.beginPath(); c.ellipse(95, 86, 4, 15, 0.25, 0, TAU); c.fill();
  c.globalAlpha = 0.5; c.strokeStyle = '#ffffff'; c.lineWidth = 2.4; c.lineCap = 'round';
  c.beginPath(); c.arc(60, 72, 44, -2.55, -2.0); c.stroke();
  c.globalAlpha = 1;
  c.restore(); // clip end
  // glass bottle outline (ink + rim)
  bodyPath(); _ink(c, 8); c.stroke();
  bodyPath(); c.strokeStyle = '#6a5c60'; c.lineWidth = 3.6; c.stroke();
  bodyPath(); c.strokeStyle = 'rgba(232,216,190,0.32)'; c.lineWidth = 1.3; c.stroke();
  // neck + wax-sealed cork + metal collar
  _rr(c, 44, 6, 32, 17, 5, '#5a4634', 3.6);
  _rr(c, 47, 1, 26, 10, 4, '#9a7a52', 3.2);
  c.fillStyle = '#c2282f'; c.beginPath(); c.ellipse(60, 1.4, 13, 4, 0, 0, TAU); c.fill(); _ink(c, 2); c.stroke();
  _rr(c, 40, 22, 40, 10, 4.5, '#4a4046', 3.4);
  _rr(c, 43, 24, 34, 2.4, 1.2, 'rgba(240,224,192,0.5)', 0);
  _circ(c, 60, 27, 2.2, '#c9a25c', 1.4);
  // conduit pipe to the bars
  _rr(c, 102, 60, 16, 12, 4, '#3a3034', 3.2);
  _rr(c, 105, 62.5, 10, 2.4, 1.2, 'rgba(240,224,192,0.4)', 0);
  c.restore();
}
function clamp01(v) { return Math.max(0, Math.min(1, v)); }

function paintWeaponIcon(cv, weapon) {
  const c = cv.getContext('2d'); const W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  if (!weapon) return;
  // 다크 던전 아이콘 접지 — 먹빛 웅덩이 + 굳은 핏자국 위에 무기를 얹는다
  c.save();
  _ell(c, W * 0.46, H * 0.74, W * 0.36, H * 0.11, 'rgba(7,5,7,0.72)', 0);
  _ell(c, W * 0.36, H * 0.77, W * 0.2, H * 0.06, 'rgba(58,10,14,0.8)', 0);
  _circ(c, W * 0.68, H * 0.8, W * 0.035, 'rgba(74,12,16,0.85)', 0);
  c.restore();
  const sp = (typeof WEAPON_SPRITE !== 'undefined') ? WEAPON_SPRITE[weapon.type] : null;
  const img = (sp && typeof GFX !== 'undefined') ? GFX[sp.key] : null;
  if (img) {
    // v2.3.1 고퀄 무기 스프라이트 아이콘 — 회전(-PI/4.4) 외곽 상자에 맞춰 대각선 배치
    c.save(); c.translate(W * 0.5, H * 0.47); c.rotate(-Math.PI / 4.4);
    const ca = Math.abs(Math.cos(Math.PI / 4.4)), sa = Math.abs(Math.sin(Math.PI / 4.4));
    const rw = sp.w * ca + sp.h * sa, rh = sp.w * sa + sp.h * ca;
    const fit = Math.min(W * 0.86 / rw, H * 0.78 / rh);
    const _tier = (weapon.type === 'oath_steel_sword' && typeof player !== 'undefined' && player && player.cls === 'nameless_knight' && typeof oathSwordTier === 'function') ? oathSwordTier() : 0;
    drawWeaponShape(c, weapon.type, weapon.rarity, 0.6, { icon: true, scale: fit, tier: _tier });
    c.restore();
    // 등급별 각인 — 차가운 금속 광(1) · 핏빛 잔불(2) · 심연 파편(3)
    if (weapon.rarity === 1) {
      c.save(); _glow(c, '#8fb0cc', 5); _circ(c, W * 0.76, H * 0.22, W * 0.03, '#b9d2e6', 0); _circ(c, W * 0.22, H * 0.5, W * 0.022, '#9fbdd6', 0); c.restore();
    } else if (weapon.rarity === 2) {
      c.save(); _glow(c, '#a81c24', 7); _circ(c, W * 0.8, H * 0.24, W * 0.035, '#c2544a', 0); _circ(c, W * 0.18, H * 0.56, W * 0.026, '#a83a32', 0); _circ(c, W * 0.7, H * 0.8, W * 0.024, '#b1483e', 0); c.restore();
    } else if (weapon.rarity === 3) {
      c.save(); _glow(c, '#8468bc', 8);
      for (let i = 0; i < 3; i++) {
        const a = i * 2.1 + 0.4, rx = W * 0.36, ry = H * 0.28;
        const px = W * 0.5 + Math.cos(a) * rx, py = H * 0.46 + Math.sin(a) * ry;
        _poly(c, [px - W * 0.035, py, px, py - W * 0.05, px + W * 0.035, py, px, py + W * 0.035], '#b99de6', 1.2);
      }
      c.restore();
    }
    return;
  }
  c.save(); c.translate(W * .3, H * .62); c.rotate(-Math.PI / 4.4); c.scale(W / 78, W / 78);
  drawWeaponShape(c, weapon.type, weapon.rarity, 0.6);
  c.restore();
}

function paintClassSprite(cv, cls, mode) {
  // mode: 'tile' | 'hero'
  const c = cv.getContext('2d'); const W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  const img = GFX[cls.id];
  if (img) {
    // high-quality generated raster sprite (fallback below stays procedural)
    c.save();
    const baseH = mode === 'tile' ? H * 0.93 : H * 0.95;
    let w = baseH * img.width / img.height, h = baseH;
    const sc = Math.min(1, (W * 0.98) / w);
    w *= sc; h *= sc;
    const bx = W / 2, by = H * 0.975;
    // ground shadow + class-colored rim glow
    const g = c.createRadialGradient(bx, by - 4, 2, bx, by - 4, w * 0.62);
    g.addColorStop(0, 'rgba(0,0,0,0.62)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    c.fillStyle = g; c.beginPath(); c.ellipse(bx, by - 2, w * 0.56, h * 0.075, 0, 0, 6.28); c.fill();
    if (mode === 'hero') {
      const rg = c.createRadialGradient(bx, H * 0.52, 4, bx, H * 0.52, H * 0.56);
      rg.addColorStop(0, (cls.pal && cls.pal.trim || '#ff9a2e') + '33'); rg.addColorStop(1, 'rgba(0,0,0,0)');
      c.fillStyle = rg; c.fillRect(0, 0, W, H);
    }
    c.drawImage(img, bx - w / 2, by - h, w, h);
    c.restore();
    return;
  }
  c.save();
  if (mode === 'tile') {
    c.translate(W / 2, H * .99); c.scale(W / 62, W / 62);
    drawSurvivor(c, cls, { t: 0.4, seed: cls.id.length, dir: 1 });
  } else {
    c.translate(W / 2, H * .93); c.scale(H / 86, H / 86);
    // warm ground glow
    const g = c.createRadialGradient(0, 0, 4, 0, -4, 52); g.addColorStop(0, '#ff9a2e44'); g.addColorStop(1, '#0000');
    c.fillStyle = g; c.beginPath(); c.ellipse(0, 0, 52, 16, 0, 0, 6.28); c.fill();
    drawSurvivor(c, cls, { t: 0.4, seed: 1, dir: 1 });
    // signature weapon at side (big)
    c.save(); c.translate(30, -24); c.rotate(-0.35); c.scale(1.08, 1.08);
    drawWeaponShape(c, cls.weapon, 2, 0.6); c.restore();
  }
  c.restore();
}

/* relic icons */
const RELIC_SHAPE = {
  chalice: '#c2464e', plate: '#9fb0c8', lantern: '#ffb44a', dice: '#e0c07a', seal: '#d06a7a',
  mask: '#b48bff', eye: '#8e6bff', claw: '#ff6a5a', bone: '#d9cdb2', candle: '#ffe08a',
  coin: '#e6b84c', gear: '#a9adb5', hand: '#c9a45c', ring: '#ff4a6a', shroud: '#e0d8ff',
  mirror: '#9fd6e8', hunter: '#e0b44a', fang: '#f0e0c8',
  nail: '#b8b0a8', scope: '#8fb6c8', hourglass: '#d9b86a', wick: '#ff9a3a', skull: '#e6dcc2', feather: '#5a4a6a',
  emblem: '#d9ae4a', censer: '#8a7a5a', ledger: '#c9a45c', viper: '#7fc06a', bulwark: '#8a8f96', bloodmoon: '#c2282f', moth: '#c9b8d8',
  /* v2.4.0 신규 유물 6종 */
  torn_map: '#d9c08a', pack: '#b08a5c', rigged_dice: '#e0c07a', clotted_vial: '#c2282f', clock_spring: '#a9adb5', brimstone_ember: '#ff8a3a'
};
function drawRelicGlyph(c, id, col) {
  c.save(); c.translate(0, 0); c.strokeStyle = INK; c.lineWidth = 2.4; c.lineJoin = 'round'; c.lineCap = 'round';
  const F = (fill) => { c.fillStyle = fill || col; c.fill(); c.stroke(); };
  switch (id) {
    case 'chalice': c.beginPath(); c.moveTo(-11, -12); c.lineTo(11, -12); c.quadraticCurveTo(10, 4, 0, 5); c.quadraticCurveTo(-10, 4, -11, -12); c.closePath(); F();
      c.beginPath(); c.moveTo(0, 5); c.lineTo(0, 13); c.moveTo(-7, 14); c.lineTo(7, 14); c.stroke(); break;
    case 'plate': c.beginPath(); c.moveTo(0, -14); c.lineTo(12, -9); c.lineTo(11, 5); c.quadraticCurveTo(4, 12, 0, 15); c.quadraticCurveTo(-4, 12, -11, 5); c.lineTo(-12, -9); c.closePath(); F();
      c.beginPath(); c.moveTo(0, -8); c.lineTo(0, 9); c.moveTo(-7, -3); c.lineTo(7, -3); c.stroke(); break;
    case 'lantern': c.beginPath(); c.roundRect(-8, -7, 16, 20, 3); F('#ffb44a'); c.beginPath(); c.arc(0, -10, 7, Math.PI, 0); c.stroke(); c.beginPath(); c.moveTo(-6, 15); c.lineTo(6, 15); c.stroke(); break;
    case 'dice': c.beginPath(); c.roundRect(-11, -11, 22, 22, 4); F('#e0c07a'); c.fillStyle = INK; for (const [x, y] of [[-5, -5], [5, 5], [0, 0], [5, -5], [-5, 5]]) { c.beginPath(); c.arc(x, y, 2, 0, 6.28); c.fill(); } break;
    case 'seal': c.beginPath(); c.roundRect(-10, -12, 20, 24, 4); F('#8a2a34'); c.beginPath(); c.moveTo(0, -7); c.lineTo(0, 7); c.moveTo(-6, 0); c.lineTo(6, 0); c.stroke(); break;
    case 'mask': c.beginPath(); c.moveTo(-12, -9); c.quadraticCurveTo(0, -17, 12, -9); c.lineTo(9, 9); c.quadraticCurveTo(0, 15, -9, 9); c.closePath(); F('#b48bff');
      c.fillStyle = INK; c.beginPath(); c.ellipse(-5, -2, 3, 2.2, .2, 0, 6.28); c.ellipse(5, -2, 3, 2.2, -.2, 0, 6.28); c.fill(); break;
    case 'eye': c.beginPath(); c.moveTo(-15, 0); c.quadraticCurveTo(0, -14, 15, 0); c.quadraticCurveTo(0, 14, -15, 0); c.closePath(); F('#e2d6ff');
      c.fillStyle = '#5a3ab0'; c.beginPath(); c.arc(0, 0, 5, 0, 6.28); c.fill(); c.fillStyle = INK; c.beginPath(); c.arc(0, 0, 2.2, 0, 6.28); c.fill(); break;
    case 'claw': for (let i = -1; i <= 1; i++) { c.beginPath(); c.moveTo(i * 7 - 2, -13); c.quadraticCurveTo(i * 8 + 2, 0, i * 7 - 3, 13); c.stroke(); } break;
    case 'bone': c.save(); c.rotate(-.6); c.beginPath(); c.moveTo(-9, -3); c.lineTo(9, -3); c.lineTo(9, 3); c.lineTo(-9, 3); c.closePath(); F('#d9cdb2');
      c.beginPath(); c.arc(-10, -4, 3.4, 0, 6.28); c.arc(-10, 4, 3.4, 0, 6.28); c.arc(10, -4, 3.4, 0, 6.28); c.arc(10, 4, 3.4, 0, 6.28); c.fillStyle = '#d9cdb2'; c.fill(); c.restore(); break;
    case 'candle': c.beginPath(); c.roundRect(-5, -4, 10, 18, 2); F('#e6dcc2'); c.beginPath(); c.moveTo(0, -5); c.quadraticCurveTo(7, -10, 0, -17); c.quadraticCurveTo(-7, -10, 0, -5); c.closePath(); F('#ffe08a'); break;
    case 'coin': c.beginPath(); c.arc(0, 0, 13, 0, 6.28); F('#e6b84c'); c.beginPath(); c.arc(0, 0, 7, 0, 6.28); c.stroke(); c.beginPath(); c.moveTo(-4, 0); c.lineTo(4, 0); c.stroke(); break;
    case 'gear': c.beginPath(); for (let i = 0; i < 16; i++) { const a = i / 16 * 6.283, r = i % 2 ? 9 : 14; i ? c.lineTo(Math.cos(a) * r, Math.sin(a) * r) : c.moveTo(Math.cos(a) * r, Math.sin(a) * r); } c.closePath(); F('#a9adb5'); c.beginPath(); c.arc(0, 0, 4, 0, 6.28); c.stroke(); break;
    case 'hand': c.beginPath(); c.moveTo(-12, -8); c.lineTo(12, -8); c.lineTo(10, 12); c.lineTo(-8, 12); c.closePath(); F('#c9a45c'); for (let i = -1; i <= 1; i++) { c.beginPath(); c.moveTo(i * 7, -8); c.lineTo(i * 7, 3); c.stroke(); } break;
    case 'ring': c.beginPath(); c.arc(0, 3, 9, 0, 6.28); c.stroke(); c.beginPath(); c.moveTo(0, -6); c.lineTo(6, -14); c.lineTo(0, -19); c.lineTo(-6, -14); c.closePath(); F('#ff4a6a'); break;
    case 'shroud': c.beginPath(); c.moveTo(0, -18); c.quadraticCurveTo(14, -12, 12, 6); c.quadraticCurveTo(9, 13, 4, 10); c.quadraticCurveTo(0, 17, -4, 10); c.quadraticCurveTo(-9, 13, -12, 6); c.quadraticCurveTo(-14, -12, 0, -18); c.closePath(); F('#e0d8ff'); c.fillStyle = INK; c.beginPath(); c.ellipse(-4, -4, 2.2, 3, 0, 0, 6.28); c.ellipse(4, -4, 2.2, 3, 0, 0, 6.28); c.fill(); break;
    case 'mirror': c.beginPath(); c.ellipse(0, 0, 10, 14, 0, 0, 6.28); F('#9fd6e8'); c.beginPath(); c.moveTo(-2, -10); c.lineTo(5, -2); c.moveTo(-4, 2); c.lineTo(3, 10); c.stroke(); break;
    case 'hunter': c.beginPath(); c.moveTo(-13, 10); c.lineTo(13, -10); c.moveTo(13, -10); c.lineTo(4, -10); c.moveTo(13, -10); c.lineTo(13, -1); c.stroke(); c.beginPath(); c.arc(-2, -1, 5, 0, 6.28); F('#e0b44a'); break;
    case 'fang': c.beginPath(); c.moveTo(-10, -10); c.quadraticCurveTo(0, -14, 10, -10); c.lineTo(6, 14); c.lineTo(0, 4); c.lineTo(-6, 14); c.closePath(); F('#f0e0c8'); break;
    case 'nail': c.beginPath(); c.moveTo(-8, -14); c.lineTo(8, -14); c.lineTo(8, -10); c.lineTo(2.4, -10); c.lineTo(0, 15); c.lineTo(-2.4, -10); c.lineTo(-8, -10); c.closePath(); F('#b8b0a8');
      c.fillStyle = '#7a1418'; c.beginPath(); c.arc(-7, -6, 3, 0, 6.28); c.fill(); break;
    case 'scope': c.beginPath(); c.arc(0, 0, 12, 0, 6.28); F('#8fb6c8'); c.fillStyle = INK; c.beginPath(); c.arc(0, 0, 6, 0, 6.28); c.fill();
      c.strokeStyle = '#e6f4ff'; c.lineWidth = 1.6; c.beginPath(); c.moveTo(-12, 0); c.lineTo(12, 0); c.moveTo(0, -12); c.lineTo(0, 12); c.stroke(); break;
    case 'hourglass': c.beginPath(); c.moveTo(-9, -14); c.lineTo(9, -14); c.lineTo(2, 0); c.lineTo(9, 14); c.lineTo(-9, 14); c.lineTo(-2, 0); c.closePath(); F('#d9b86a');
      c.fillStyle = '#3a2a1a'; c.beginPath(); c.moveTo(-5, -11); c.lineTo(5, -11); c.lineTo(0, -1); c.closePath(); c.fill(); c.beginPath(); c.moveTo(-5, 11); c.lineTo(5, 11); c.lineTo(0, 4); c.closePath(); c.fill(); break;
    case 'wick': c.beginPath(); c.roundRect(-3, -2, 6, 16, 2); F('#cdbf9e'); c.beginPath(); c.moveTo(0, -3); c.quadraticCurveTo(8, -9, 0, -17); c.quadraticCurveTo(-8, -9, 0, -3); c.closePath(); F('#ff9a3a'); break;
    case 'skull': c.beginPath(); c.moveTo(-11, -4); c.quadraticCurveTo(-11, -15, 0, -15); c.quadraticCurveTo(11, -15, 11, -4); c.lineTo(7, 2); c.lineTo(7, 11); c.lineTo(-7, 11); c.lineTo(-7, 2); c.closePath(); F('#e6dcc2');
      c.fillStyle = INK; c.beginPath(); c.arc(-4.5, -5, 3, 0, 6.28); c.arc(4.5, -5, 3, 0, 6.28); c.fill(); c.fillRect(-2.4, 3, 1.8, 7); c.fillRect(0.6, 3, 1.8, 7); break;
    case 'feather': c.beginPath(); c.moveTo(-11, 13); c.quadraticCurveTo(-12, -6, 9, -14); c.quadraticCurveTo(12, 4, -4, 9); c.closePath(); F('#5a4a6a');
      c.beginPath(); c.moveTo(-11, 13); c.lineTo(6, -8); c.stroke(); break;
    case 'emblem': c.beginPath(); c.moveTo(0, -15); c.lineTo(12, -9); c.lineTo(10, 4); c.lineTo(0, 15); c.lineTo(-10, 4); c.lineTo(-12, -9); c.closePath(); F('#d9ae4a');
      c.fillStyle = '#5a0f17'; c.beginPath(); c.moveTo(0, -8); c.lineTo(0, 8); c.moveTo(-5, 0); c.lineTo(5, 0); c.stroke(); break;
    case 'censer': c.beginPath(); c.arc(0, 2, 10, 0, 6.28); F('#8a7a5a'); c.beginPath(); c.moveTo(0, -8); c.lineTo(0, -16); c.arc(0, -16, 4, 0, 6.28); c.stroke();
      c.fillStyle = '#ff9a3a'; c.beginPath(); c.arc(0, -16, 2, 0, 6.28); c.fill(); c.fillStyle = INK; c.beginPath(); c.arc(-4, 0, 1.6, 0, 6.28); c.arc(4, 0, 1.6, 0, 6.28); c.fill(); break;
    case 'ledger': c.beginPath(); c.roundRect(-11, -13, 22, 26, 2.5); F('#c9a45c'); c.beginPath(); c.moveTo(0, -13); c.lineTo(0, 13); c.stroke();
      c.fillStyle = INK; c.beginPath(); c.arc(-5, 0, 2.4, 0, 6.28); c.fill(); break;
    case 'viper': c.beginPath(); c.moveTo(-10, 10); c.quadraticCurveTo(-12, -4, 2, -8); c.quadraticCurveTo(12, -10, 10, -2); c.quadraticCurveTo(4, -2, 2, 4); c.quadraticCurveTo(0, 12, -10, 10); c.closePath(); F('#7fc06a');
      c.fillStyle = INK; c.beginPath(); c.arc(7, -4, 1.6, 0, 6.28); c.fill(); break;
    case 'bulwark': c.beginPath(); c.moveTo(0, -14); c.lineTo(11, -9); c.lineTo(10, 5); c.quadraticCurveTo(4, 12, 0, 15); c.quadraticCurveTo(-4, 12, -10, 5); c.lineTo(-11, -9); c.closePath(); F('#8a8f96');
      for (let i = -1; i <= 1; i++) { c.save(); c.rotate(i * 0.7 + Math.PI); c.beginPath(); c.moveTo(-4, 0); c.lineTo(0, -13); c.lineTo(4, 0); c.closePath(); F('#c2282f'); c.restore(); } break;
    case 'bloodmoon': c.beginPath(); c.arc(0, 0, 12, 0, 6.28); F('#c2282f'); c.fillStyle = '#1a0b10'; c.beginPath(); c.arc(5, -4, 10, 0, 6.28); c.fill(); break;
    case 'moth': for (const sx of [-1, 1]) { c.beginPath(); c.moveTo(0, 2); c.quadraticCurveTo(sx * 15, -14, sx * 14, 0); c.quadraticCurveTo(sx * 12, 10, 0, 4); c.closePath(); F('#c9b8d8'); }
      c.fillStyle = INK; c.beginPath(); c.ellipse(0, 2, 2.2, 9, 0, 0, 6.28); c.fill(); break;
    /* v2.4.0 신규 유물 6종 */
    case 'torn_map': c.beginPath(); c.moveTo(-14, -11); c.lineTo(-3, -14); c.lineTo(-1, -6); c.lineTo(5, -5); c.lineTo(4, 4); c.lineTo(14, 9); c.lineTo(11, 14); c.lineTo(1, 10); c.lineTo(-2, 14); c.lineTo(-14, 9); c.closePath(); F('#d9c08a');
      c.beginPath(); c.moveTo(-8, -3); c.lineTo(-2, 2); c.lineTo(-6, 6); c.moveTo(1, -2); c.lineTo(7, 1); c.stroke(); c.fillStyle = '#c2282f'; c.beginPath(); c.arc(6, -8, 2.6, 0, 6.28); c.fill(); break;
    case 'pack': c.beginPath(); c.roundRect(-11, -8, 22, 21, 5); F('#b08a5c'); c.beginPath(); c.moveTo(-7, -8); c.quadraticCurveTo(-7, -15, 0, -15); c.quadraticCurveTo(7, -15, 7, -8); c.stroke();
      c.beginPath(); c.roundRect(-8, 0, 16, 8, 2.5); F('#7a5a34'); c.fillStyle = '#e0b44a'; c.beginPath(); c.arc(0, 4, 1.8, 0, 6.28); c.fill(); break;
    case 'rigged_dice': c.save(); c.rotate(-0.25); c.beginPath(); c.roundRect(-11, -11, 22, 22, 4); F('#e0c07a');
      c.fillStyle = INK; for (const [x, y] of [[-5, -5], [5, 5], [0, 0]]) { c.beginPath(); c.arc(x, y, 2, 0, 6.28); c.fill(); }
      c.restore(); c.fillStyle = '#d6453a'; c.beginPath(); c.arc(10, -9, 3.2, 0, 6.28); c.fill(); break;
    case 'clotted_vial': c.beginPath(); c.roundRect(-7, -5, 14, 18, 4); F('#8a1a22'); c.beginPath(); c.roundRect(-3.5, -12, 7, 8, 2); F('#cdbf9e');
      c.beginPath(); c.roundRect(-6, 3, 12, 8, 3); F('#c2282f'); c.fillStyle = '#ff9a9a'; c.beginPath(); c.ellipse(-2.5, 5, 2, 1.4, -0.5, 0, 6.28); c.fill(); break;
    case 'clock_spring': c.beginPath(); for (let i = 0; i < 5; i++) { const a = i * 1.35, r = 12 - i * 1.9; i ? c.lineTo(Math.cos(a) * r, Math.sin(a) * r) : c.moveTo(Math.cos(a) * r, Math.sin(a) * r); } c.lineWidth = 3.6; c.strokeStyle = INK; c.stroke(); c.lineWidth = 2.2; c.strokeStyle = '#a9adb5'; c.stroke();
      c.beginPath(); c.moveTo(-12, 10); c.lineTo(12, 10); c.strokeStyle = INK; c.lineWidth = 3; c.stroke(); c.strokeStyle = '#8a8f96'; c.lineWidth = 1.6; c.stroke(); break;
    case 'brimstone_ember': c.beginPath(); c.moveTo(0, -15); c.quadraticCurveTo(11, -4, 8, 6); c.quadraticCurveTo(4, 14, 0, 13); c.quadraticCurveTo(-8, 13, -10, 3); c.quadraticCurveTo(-11, -5, -4, -8); c.quadraticCurveTo(-2, -11, 0, -15); c.closePath(); F('#ff8a3a');
      c.beginPath(); c.moveTo(0, -4); c.quadraticCurveTo(5, 2, 3, 8); c.quadraticCurveTo(0, 12, -3, 8); c.quadraticCurveTo(-6, 2, 0, -4); c.closePath(); F('#ffe08a'); break;
    default: c.beginPath(); c.arc(0, 0, 12, 0, 6.28); F(col);
  }
  c.restore();
}
function paintRelicIcon(cv, id, locked) {
  const c = cv.getContext('2d'); const W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  c.save(); c.translate(W / 2, H / 2); c.scale(W / 46, W / 46);
  if (locked) { c.globalAlpha = 1; c.filter = 'brightness(0)'; }
  drawRelicGlyph(c, id, RELIC_SHAPE[id] || '#a9adb5');
  c.restore();
  if (locked) { c.fillStyle = '#857a70'; c.font = 'bold ' + Math.round(W * .42) + 'px "Noto Serif CJK KR",serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('?', W / 2, H / 2 + 1); }
}

function paintSkillIcon(cv, cls) {
  const c = cv.getContext('2d'); const W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  c.save(); c.translate(W / 2, H / 2); c.scale(W / 56, W / 56);
  const g = c.createRadialGradient(0, 0, 2, 0, 0, 26); g.addColorStop(0, cls.pal.trim + 'cc'); g.addColorStop(1, '#1a1216');
  _circ(c, 0, 0, 24, '#1a1216', 2.6);
  c.fillStyle = g; c.beginPath(); c.arc(0, 0, 21, 0, 6.28); c.fill();
  c.strokeStyle = '#ead9b8'; c.fillStyle = '#ead9b8'; c.lineWidth = 2.6; c.lineCap = 'round';
  switch (cls.id) {
    case 'exec': c.beginPath(); c.moveTo(-11, 11); c.lineTo(7, -9); c.stroke(); c.beginPath(); c.moveTo(2, -12); c.quadraticCurveTo(14, -4, 8, 6); c.quadraticCurveTo(4, -3, -2, -3); c.closePath(); c.fill(); break;
    case 'powder': _circ(c, 0, 2, 9, '#ffb44a', 2.4); c.beginPath(); c.moveTo(0, -12); c.lineTo(3, -6); c.stroke(); break;
    case 'flag': for (let i = -1; i <= 1; i++) { c.beginPath(); c.moveTo(i * 7, -13); c.lineTo(i * 5, 13); c.stroke(); } break;
    case 'plague': c.beginPath(); c.moveTo(-8, 12); c.lineTo(-3, -6); c.lineTo(3, -6); c.lineTo(8, 12); c.closePath(); c.fill(); c.beginPath(); c.arc(0, -9, 4, 0, 6.28); c.fill(); break;
    case 'abyss': for (let i = -1; i <= 1; i++) { c.beginPath(); c.moveTo(i * 8, 13); c.quadraticCurveTo(i * 11, 0, i * 4, -12); c.stroke(); } break;
    case 'grave': c.beginPath(); c.moveTo(-12, 10); c.quadraticCurveTo(-2, -2, 12, -10); c.stroke(); c.beginPath(); c.arc(-12, 10, 4, 0, 6.28); c.fill(); break;
    case 'wraith': for (let i = -1; i <= 1; i++) { c.beginPath(); c.moveTo(-12, -8 + i * 7); c.lineTo(13, i * 2); c.stroke(); } break;
    case 'inq': c.beginPath(); c.moveTo(0, -14); c.quadraticCurveTo(10, 0, 5, 13); c.lineTo(-5, 13); c.quadraticCurveTo(-10, 0, 0, -14); c.closePath(); c.fill(); break;
    case 'iron': c.beginPath(); c.moveTo(-12, 8); c.lineTo(12, -8); c.moveTo(-8, -8); c.lineTo(1, 1); c.stroke(); break;
    case 'fortune': for (let i = -1; i <= 1; i++) { c.save(); c.rotate(i * .5); c.strokeRect(-5, -12, 10, 22); c.restore(); } break;
    case 'hound': c.beginPath(); c.moveTo(-12, 1); c.quadraticCurveTo(0, -12, 12, 1); c.stroke(); c.beginPath(); c.moveTo(0, -9); c.lineTo(0, 12); c.stroke(); break;
    case 'bank': _circ(c, 0, 0, 10, '#ffd76b', 2.4); c.beginPath(); c.moveTo(-4, 0); c.lineTo(4, 0); c.stroke(); break;
    /* v2.4.0 신규 5직업 스킬 아이콘 */
    case 'tormentor': _circ(c, 0, 0, 9, '#ffd76b', 2.2); for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; c.beginPath(); c.moveTo(Math.cos(a) * 12, Math.sin(a) * 12); c.lineTo(Math.cos(a) * 16, Math.sin(a) * 16); c.stroke(); } c.beginPath(); c.arc(0, 0, 4, 0, 6.28); c.stroke(); break;
    case 'violinist': for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(-6 + i * 6, 0, 9 - i * 2, -1.1, 1.1); c.stroke(); } c.beginPath(); c.moveTo(-12, 0); c.lineTo(13, 0); c.stroke(); break;
    case 'mirror_witch': _poly(c, [0, -14, 11, -3, 6, 12, -6, 12, -11, -3], '#bfeaff', 2.4); c.beginPath(); c.moveTo(0, -14); c.lineTo(0, 12); c.moveTo(-11, -3); c.lineTo(11, -3); c.stroke(); break;
    case 'leech_host': c.beginPath(); c.moveTo(-12, 6); c.quadraticCurveTo(-8, -14, 8, -9); c.quadraticCurveTo(15, -7, 11, 2); c.quadraticCurveTo(2, -1, 0, 8); c.quadraticCurveTo(-1, 13, -12, 6); c.closePath(); c.fill(); _circ(c, 8, -4, 2, '#1a1216', 1); break;
    case 'jester': c.beginPath(); c.arc(2, 2, 14, -2.5, 0.65); c.stroke(); c.beginPath(); c.moveTo(-9, -9); c.lineTo(-14, 4); c.lineTo(-1, 1); c.closePath(); c.fill(); c.beginPath(); c.moveTo(-6, 2); c.lineTo(8, -6); c.stroke(); break;
    /* v2.5.3 신규 5직업 스킬 아이콘 */
    case 'bloodmoon': c.beginPath(); c.arc(0, 0, 13, 0.35, 5.93); c.stroke(); for (let i = 0; i < 7; i++) { const a = 0.6 + i * 0.72; c.beginPath(); c.moveTo(Math.cos(a) * 12, Math.sin(a) * 12); c.lineTo(Math.cos(a + 0.1) * 18, Math.sin(a + 0.1) * 18); c.lineTo(Math.cos(a + 0.3) * 12, Math.sin(a + 0.3) * 12); c.closePath(); c.fill(); } _circ(c, 0, 0, 4, '#ff4a5a', 2); break;
    case 'ash_keeper': c.beginPath(); c.moveTo(0, -15); c.quadraticCurveTo(9, -4, 5, 6); c.quadraticCurveTo(1, 12, -5, 6); c.quadraticCurveTo(-9, -3, 0, -15); c.closePath(); c.fill(); c.beginPath(); c.moveTo(-8, 11); c.lineTo(8, 11); c.moveTo(-5, -11); c.lineTo(5, -11); c.stroke(); break;
    case 'chain_warden': for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(0, 0, 5 + i * 4.6, i * 2.1, i * 2.1 + 4.6); c.stroke(); } _circ(c, 0, 0, 4, '#d9a45c', 2); break;
    case 'bone_collector': _circ(c, 0, -3, 9, '#e6dcc2', 2.2); _circ(c, -3.4, -3, 2.2, '#1a1216', 0); _circ(c, 3.4, -3, 2.2, '#1a1216', 0); for (let i = -1; i <= 1; i++) { c.beginPath(); c.moveTo(i * 5, 6); c.lineTo(i * 6, 16); c.lineTo(i * 5 + 3, 6); c.closePath(); c.fill(); } break;
    case 'thorn_chainer': c.beginPath(); for (let i = 0; i <= 5; i++) { const a = -Math.PI / 2 + i * 4 * Math.PI / 5; if (i === 0) c.moveTo(Math.cos(a) * 15, Math.sin(a) * 15); else c.lineTo(Math.cos(a) * 15, Math.sin(a) * 15); } c.stroke(); c.beginPath(); c.arc(0, 0, 15, 0, 6.28); c.stroke(); break;
    /* v2.5.4 신규 23번째 직업 스킬 아이콘 — 고딕 대가위 두 날 + 붉은 실 매듭 */
    case 'cursed_tailor': c.save(); c.rotate(-0.62); for (const dy of [-4.2, 4.2]) { c.beginPath(); c.moveTo(-9, dy); c.lineTo(14, dy * 0.3); c.stroke(); } _circ(c, -12, -5, 3.8, '#1a1216', 2.2); _circ(c, -12, 5, 3.8, '#1a1216', 2.2); c.restore(); _circ(c, 1, -1, 2.6, '#ead9b8', 0); c.save(); c.strokeStyle = '#ff4a5a'; c.lineWidth = 2.2; c.beginPath(); c.moveTo(2, 1); c.quadraticCurveTo(14, 5, 10, 14); c.quadraticCurveTo(6, 18, -1, 14); c.stroke(); c.restore(); break;
    /* v2.5.6 신규 6직업 스킬 아이콘 */
    case 'blood_knight': c.save(); c.rotate(0.78); c.beginPath(); c.moveTo(-15, 0); c.lineTo(5, 0); c.stroke(); _poly(c, [4, -6, 16, 0, 4, 6], '#ff4a5a', 2); c.restore(); c.save(); c.strokeStyle = '#ff4a5a'; c.lineWidth = 2.2; c.beginPath(); c.arc(-5, 5, 7.5, 0.3, 2.7); c.stroke(); c.restore(); break;
    case 'horn_halberdier': c.beginPath(); c.moveTo(0, -15); c.lineTo(0, 15); c.stroke(); for (const s of [-1, 1]) { c.beginPath(); c.moveTo(0, -8); c.quadraticCurveTo(s * 16, -1, 0, 8); c.quadraticCurveTo(s * 8, 0, 0, -8); c.closePath(); c.fill(); } _poly(c, [-3, 13, 0, 18, 3, 13], '#ffb14a', 1.6); break;
    case 'blind_iaido': c.beginPath(); c.moveTo(-14, 11); c.lineTo(13, -12); c.stroke(); c.beginPath(); c.moveTo(-14, 11); c.lineTo(-8, 13); c.stroke(); c.save(); c.strokeStyle = '#ff4a5a'; c.lineWidth = 2.8; c.beginPath(); c.moveTo(-13, -7); c.quadraticCurveTo(0, -12, 13, -7); c.stroke(); c.restore(); _circ(c, 0, -3, 2.4, '#ffe6a8', 0); break;
    case 'monster_butcher': for (const s of [-1, 1]) { c.save(); c.rotate(s * 0.62); c.beginPath(); c.rect(-3, -12, 10, 11); c.stroke(); c.beginPath(); c.moveTo(0, -1); c.lineTo(0, 13); c.stroke(); c.restore(); } break;
    case 'blood_brawler': _circ(c, 0, 0, 9, '#ff7a5a', 2.4); for (let i = -1; i <= 1; i++) { c.beginPath(); c.moveTo(i * 4.5, -5); c.lineTo(i * 4.5, 3); c.stroke(); } for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; c.beginPath(); c.moveTo(Math.cos(a) * 13, Math.sin(a) * 13); c.lineTo(Math.cos(a) * 17, Math.sin(a) * 17); c.stroke(); } break;
    case 'mask_duelist': c.save(); c.strokeStyle = '#ff4a6a'; c.lineWidth = 2.4; for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(0, 0, 4 + i * 4, i * 1.2, i * 1.2 + 4.4); c.stroke(); } c.restore(); c.beginPath(); c.moveTo(-14, 13); c.lineTo(13, -13); c.stroke(); break;
    /* v2.5.7 2차 신규 5직업 스킬 아이콘 */
    case 'sulfur_pyro': c.beginPath(); c.arc(0, 3, 13, 0, 6.28); c.stroke(); for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; c.beginPath(); c.moveTo(Math.cos(a) * 12, 3 + Math.sin(a) * 12); c.lineTo(Math.cos(a) * 17, 3 + Math.sin(a) * 17); c.stroke(); } c.beginPath(); c.moveTo(0, -13); c.quadraticCurveTo(8, -2, 4, 7); c.quadraticCurveTo(0, 12, -5, 7); c.quadraticCurveTo(-8, -2, 0, -13); c.closePath(); c.fill(); break;
    case 'forbidden_scribe': c.beginPath(); c.moveTo(-14, -3); c.quadraticCurveTo(-7, -8, 0, -3); c.quadraticCurveTo(7, -8, 14, -3); c.lineTo(14, 6); c.quadraticCurveTo(7, 1, 0, 6); c.quadraticCurveTo(-7, 1, -14, 6); c.closePath(); c.stroke(); c.beginPath(); c.moveTo(0, -3); c.lineTo(0, 6); c.stroke(); _circ(c, 0, -6, 3, '#ff4a6a', 0); for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 10, 8); c.quadraticCurveTo(s * 16, 13, s * 8, 16); c.stroke(); } break;
    case 'citadel_arbalist': c.save(); c.rotate(-0.78); c.beginPath(); c.moveTo(-15, 0); c.lineTo(8, 0); c.stroke(); _poly(c, [6, -6, 18, 0, 6, 6, 9, 0], '#c59bff', 2); c.restore(); for (let i = 0; i < 3; i++) { const a = 2.5 + i * 0.5; c.beginPath(); c.moveTo(Math.cos(a) * 11, Math.sin(a) * 11); c.lineTo(Math.cos(a) * 17, Math.sin(a) * 17); c.stroke(); } break;
    case 'freischutz': c.beginPath(); c.moveTo(-15, 7); c.lineTo(-5, -7); c.lineTo(3, 5); c.lineTo(11, -6); c.stroke(); _circ(c, 12, -8, 3.4, '#66c8ff', 1.8); for (let i = 0; i < 5; i++) { const a = i * 1.256; c.beginPath(); c.moveTo(12 + Math.cos(a) * 4, -8 + Math.sin(a) * 4); c.lineTo(12 + Math.cos(a) * 8, -8 + Math.sin(a) * 8); c.stroke(); } break;
    case 'heavy_gunner': _circ(c, 0, 0, 11, '#ffd76b', 2.4); for (let i = 0; i < 6; i++) { const a = i / 6 * 6.283; _circ(c, Math.cos(a) * 5.4, Math.sin(a) * 5.4, 2.4, '#1a1216', 1.6); } _circ(c, 0, 0, 2.6, '#ffd76b', 0); for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 14, -9); c.lineTo(s * 19, -14); c.stroke(); } break    /* v2.5.9 5대 극단 화신 스킬 아이콘 */
    case 'ruin_avatar': c.save(); c.strokeStyle = '#ffb14a'; c.lineWidth = 3; c.beginPath(); c.moveTo(0, -15); c.lineTo(0, 3); c.stroke(); _poly(c, [-13, 2, 13, 2, 11, 13, -11, 13], '#ff7a3a', 2.4); c.restore(); for (let i = -1; i <= 1; i++) { c.beginPath(); c.moveTo(i * 5, 17); c.lineTo(i * 10, 23); c.stroke(); } break;
    case 'gale_avatar': for (let i = -1; i <= 1; i++) { c.save(); c.strokeStyle = i === 0 ? '#c8fff8' : '#5af0e6'; c.lineWidth = 2.6; c.beginPath(); c.moveTo(-14, 10 + i * 3); c.quadraticCurveTo(-2, -14, 14, -8 + i * 4); c.stroke(); c.restore(); } break;
    case 'immortal_avatar': _poly(c, [-11, -13, 11, -13, 13, 2, 0, 15, -13, 2], '#c2282f', 2.6); _poly(c, [0, -11, 3, -5, 0, 1, -3, -5], '#ff6a6a', 1.8); c.beginPath(); c.arc(0, -4, 15, -2.2, -0.9); c.stroke(); break;
    case 'desire_avatar': c.beginPath(); c.roundRect(-13, -10, 26, 23, 3); c.stroke(); for (let i = -1; i <= 1; i++) { _circ(c, i * 8, 0, 4.2, i === 1 ? '#ffe08a' : i === 0 ? '#ff6a6a' : '#c9a45c', 1.8); } _poly(c, [-6, -16, -2, -21, 0, -17, 2, -21, 6, -16], '#ffd76b', 1.8); break;
    case 'mind_avatar': c.beginPath(); c.arc(0, 0, 11, 0, 6.28); c.stroke(); for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; c.beginPath(); c.moveTo(Math.cos(a) * 13, Math.sin(a) * 13); c.lineTo(Math.cos(a) * 18, Math.sin(a) * 18); c.stroke(); } c.beginPath(); c.moveTo(0, -8); c.lineTo(0, 16); c.stroke(); break;
    /* v2.6.2 무명의 노기사 스킬 아이콘 — 교차하는 백철 검선 호 + 한 자루 강철검(마법·오라 없음) */
    case 'nameless_knight': c.save(); c.strokeStyle = '#eef5ff'; c.lineWidth = 2.4; c.beginPath(); c.arc(2, 2, 15, Math.PI * 0.95, Math.PI * 1.88); c.stroke(); c.beginPath(); c.arc(0, 0, 11, Math.PI * 0.08, Math.PI * 0.95); c.stroke(); c.restore(); c.beginPath(); c.moveTo(-12, 12); c.lineTo(12, -12); c.stroke(); c.beginPath(); c.moveTo(-13, 6); c.lineTo(-6, 13); c.stroke(); break;
    /* v2.6.4 불탄 대장간 견습공 스킬 아이콘 — 달궈진 쐐기 망치 + 붉은 쇳가루 불티 파문 (마법 오라 없음) */
    case 'burnt_blacksmith': c.save(); c.strokeStyle = '#ffb14a'; c.lineWidth = 2.6; c.beginPath(); c.arc(0, 3, 15, Math.PI * 0.08, Math.PI * 0.92); c.stroke(); c.restore(); c.beginPath(); c.moveTo(-13, 14); c.lineTo(7, -6); c.stroke(); _poly(c, [2, -14, 14, -8, 10, 1, -2, -5], '#ff7a3a', 2.2); _poly(c, [14, -8, 20, -11, 14, -4], '#ffd76b', 1.6); for (const p of [[-11, -7], [7, 11], [-5, 15]]) _circ(c, p[0], p[1], 1.8, '#ffd76b', 0); break;
    /* v2.6.4 성당 시계탑 시계지기 스킬 아이콘 — 12눈금 시계판 + 황동 시계바늘 12방향 자국 */
    case 'clock_keeper': c.beginPath(); c.arc(0, 0, 13, 0, 6.28); c.stroke(); for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; c.beginPath(); c.moveTo(Math.cos(a) * 15, Math.sin(a) * 15); c.lineTo(Math.cos(a) * 19, Math.sin(a) * 19); c.stroke(); } c.beginPath(); c.moveTo(0, 0); c.lineTo(8, -8); c.stroke(); _poly(c, [8, -8, 16, -16, 5, -13], '#f0d68a', 2); _circ(c, 0, 0, 2.4, '#f0d68a', 0); break;
    /* v2.6.5 탈영한 성벽 궁수 스킬 아이콘 — 장궁 활대·시위 + 수직 낙하하는 붉은/강철 화살 3발 (마법·오라 없음) */
    case 'longbow_archer': c.save(); c.strokeStyle = '#e8c66a'; c.lineWidth = 2.8; c.beginPath(); c.arc(-16, 0, 16, -Math.PI * 0.40, Math.PI * 0.40); c.stroke(); c.restore(); c.save(); c.strokeStyle = '#cfd4da'; c.lineWidth = 1.3; c.beginPath(); c.moveTo(-16 + 16 * Math.cos(-Math.PI * 0.40), 16 * Math.sin(-Math.PI * 0.40)); c.lineTo(-16 + 16 * Math.cos(Math.PI * 0.40), 16 * Math.sin(Math.PI * 0.40)); c.stroke(); c.restore(); for (let i = 0; i < 3; i++) { const ax = 0 + i * 7, ay = -17 + i * 5; c.beginPath(); c.moveTo(ax, ay); c.lineTo(ax, ay + 13); c.stroke(); _poly(c, [ax - 3.2, ay + 11, ax, ay + 19, ax + 3.2, ay + 11], i === 0 ? '#c83a32' : '#e6e9ee', 1.5); _poly(c, [ax - 3, ay, ax - 5.4, ay + 5, ax - 1.6, ay + 5], i === 0 ? '#c83a32' : '#d6dae0', 1.1); } break;
  }
  c.restore();
}

function paintRollIcon(cv) {
  const c = cv.getContext('2d'); const W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  c.save(); c.translate(W / 2, H / 2); c.scale(W / 56, W / 56);
  _circ(c, 0, 0, 24, '#1a1216', 2.6);
  c.strokeStyle = '#ead9b8'; c.lineWidth = 3; c.lineCap = 'round';
  c.beginPath(); c.arc(2, 2, 11, -2.6, 0.6); c.stroke();
  c.beginPath(); c.moveTo(-14, -4); c.lineTo(-5, -2); c.lineTo(-12, 5); c.stroke();
  c.beginPath(); c.arc(-8, -9, 3, 0, 6.28); c.fillStyle = '#ead9b8'; c.fill();
  c.restore();
}

function paintRoomIcon(cv, type) {
  const c = cv.getContext('2d'); const W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  c.save(); c.translate(W / 2, H / 2 + 6); c.scale(W / 90, W / 90);
  switch (type) {
    case 'battle': drawSkeleton(c, 0.5, { seed: 2 }); break;
    case 'treasure': drawChest(c, 0, false); break;
    case 'camp': c.scale(1.5, 1.5); drawCampfire(c, 0.6); break;
    case 'confession': c.scale(.9, .9); drawConfessional(c, 0.6); break;
    case 'altar': c.scale(.9, .9); drawAltar(c, 0.6); break;
    case 'rift': c.scale(.95, .95); drawRift(c, 0.6); break;
    case 'boss': c.scale(.55, .55); c.translate(0, -40); drawBossChain(c, 0.5, {}); break;
    default: c.beginPath(); c.arc(0, -20, 16, 0, 6.28); c.stroke();
  }
  c.restore();
}

function paintDoorIcon(cv, type) {
  // small canvas for door card: just room icon on dark arch
  const c = cv.getContext('2d'); const W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  const col = doorColOf(type);
  c.save();
  c.beginPath(); c.moveTo(W * .14, H); c.lineTo(W * .14, H * .42); c.arc(W / 2, H * .42, W * .36, Math.PI, 0); c.lineTo(W * .86, H); c.closePath();
  const g = c.createRadialGradient(W / 2, H * .55, 2, W / 2, H * .55, W * .5); g.addColorStop(0, col + 'aa'); g.addColorStop(1, '#0d080a');
  c.fillStyle = g; c.fill(); c.strokeStyle = col; c.lineWidth = 3; c.stroke();
  c.restore();
  // raster sprite icons inside the arch (procedural fallback below)
  if (type === 'battle' && GFX['skeleton']) { drawSprite(c, 'skeleton', W / 2, H * 0.93, H * 0.7, 1); return; }
  if (type === 'boss' && GFX['boss_chain']) { drawSprite(c, 'boss_chain', W / 2, H * 0.93, H * 0.84, 1); return; }
  c.save(); c.translate(W / 2, H * .62); c.scale(W / 110, W / 110);
  switch (type) {
    case 'battle': c.scale(.85, .85); drawSkeleton(c, 0.5, { seed: 1 }); break;
    case 'treasure': c.scale(.8, .8); drawChest(c, 0, false); break;
    case 'camp': c.scale(1.25, 1.25); drawCampfire(c, 0.6); break;
    case 'confession': c.scale(.72, .72); drawConfessional(c, 0.6); break;
    case 'altar': c.scale(.72, .72); drawAltar(c, 0.6); break;
    case 'rift': c.scale(.78, .78); drawRift(c, 0.6); break;
    case 'boss': c.scale(.4, .4); c.translate(0, -30); drawBossChain(c, 0.5, {}); break;
    case 'miniboss': {
      // v2.2.2 — 중간보스 문양(비어 있던 자리): 교차한 칼날 + 뿔 달린 해골 (주황)
      c.save();
      c.lineCap = 'round';
      c.strokeStyle = '#0a0709'; c.lineWidth = 8;
      c.beginPath(); c.moveTo(-27, 19); c.lineTo(25, -21); c.moveTo(27, 19); c.lineTo(-25, -21); c.stroke();
      c.strokeStyle = '#d8dee8'; c.lineWidth = 3.2;
      c.beginPath(); c.moveTo(-27, 19); c.lineTo(25, -21); c.moveTo(27, 19); c.lineTo(-25, -21); c.stroke();
      // 뿔
      c.fillStyle = '#f2e6d0'; c.strokeStyle = '#0a0709'; c.lineWidth = 3; c.lineJoin = 'round';
      c.beginPath(); c.moveTo(-11, -14); c.quadraticCurveTo(-27, -24, -21, -36); c.quadraticCurveTo(-14, -28, -5, -20); c.closePath(); c.fill(); c.stroke();
      c.beginPath(); c.moveTo(11, -14); c.quadraticCurveTo(27, -24, 21, -36); c.quadraticCurveTo(14, -28, 5, -20); c.closePath(); c.fill(); c.stroke();
      // 해골
      c.fillStyle = '#f4ead6'; c.beginPath(); c.arc(0, -8, 15, 0, Math.PI * 2); c.fill(); c.stroke();
      c.fillRect(-7, 2, 14, 13); c.strokeRect(-7, 2, 14, 13);
      // 눈(주황 발광) · 이빨 틈
      c.fillStyle = '#ff5a2a'; c.beginPath(); c.arc(-6, -9, 3.6, 0, Math.PI * 2); c.fill(); c.beginPath(); c.arc(6, -9, 3.6, 0, Math.PI * 2); c.fill();
      c.fillStyle = '#1a0f0a'; c.beginPath(); c.moveTo(0, -4); c.lineTo(2.4, 0); c.lineTo(-2.4, 0); c.closePath(); c.fill();
      c.fillRect(-4.5, 8, 1.6, 6); c.fillRect(-0.8, 8, 1.6, 6); c.fillRect(2.9, 8, 1.6, 6);
      c.restore();
      break;
    }
  }
  c.restore();
}

/* ============================================================
   v2.2 — 보스의 축복 아이콘 · 기묘 이벤트 오브젝트
   ============================================================ */
function paintBlessIcon(cv, id) {
  if (!cv) return;
  const b = (typeof BLESSING_MAP !== 'undefined') ? BLESSING_MAP[id] : null;
  const c = cv.getContext('2d'), W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  c.save();
  // iron backing
  c.fillStyle = '#120d10'; c.beginPath(); c.roundRect(0, 0, W, H, 10); c.fill();
  const img = b ? GFX[b.icon] : null;
  if (img) {
    // cover-crop into the rounded frame
    const ir = img.width / img.height, r = W / H;
    let sw = img.width, sh = img.height, sx = 0, sy = 0;
    if (ir > r) { sw = img.height * r; sx = (img.width - sw) / 2; } else { sh = img.width / r; sy = (img.height - sh) / 2; }
    c.save(); c.beginPath(); c.roundRect(2, 2, W - 4, H - 4, 8); c.clip();
    c.drawImage(img, sx, sy, sw, sh, 0, 0, W, H);
    c.restore();
  } else if (b) {
    c.fillStyle = b.col + '44'; c.fillRect(2, 2, W - 4, H - 4);
    c.fillStyle = b.col; c.font = `bold ${Math.round(H * 0.5)}px Georgia`; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillText('✦', W / 2, H / 2); c.textBaseline = 'alphabetic';
  }
  c.strokeStyle = '#070508'; c.lineWidth = Math.max(2, W * 0.035); c.beginPath(); c.roundRect(1.5, 1.5, W - 3, H - 3, 9); c.stroke();
  if (b) { c.save(); _glow(c, b.col, 6); c.strokeStyle = b.col; c.globalAlpha = 0.75; c.lineWidth = 1.4; c.beginPath(); c.roundRect(3.5, 3.5, W - 7, H - 7, 7); c.stroke(); c.restore(); }
  c.restore();
}

/* 기묘 이벤트 오브젝트 — 비전투·탐험 방에 가끔 등장하는 선택지 (원점 = 바닥 중심) */
function drawEventObj(c, o, t) {
  if (!o || o.used) return;
  const ev = (typeof EVENTS !== 'undefined') ? EVENTS.find(e => e.id === o.evId) : null;
  const col = ev ? ev.col : '#b48bff';
  const pulse = 0.5 + 0.5 * Math.sin(t * 3.2 + (o.seed || 0));
  c.save(); c.translate(o.x, o.y);
  // ground shadow + pulsing ritual ring
  _ell(c, 0, 4, 34, 11, '#000000aa', 0);
  c.save(); _glow(c, col, 14 + pulse * 10); c.globalAlpha = 0.55 + pulse * 0.3; c.strokeStyle = col; c.lineWidth = 2.4;
  c.beginPath(); c.ellipse(0, 2, 30 + pulse * 4, 12 + pulse * 2, 0, 0, TAU); c.stroke(); c.restore();
  // little stone pedestal
  _rr(c, -22, -8, 44, 14, 3, '#2c2628', 3.2);
  _rr(c, -17, -13, 34, 6, 2, '#4a4246', 2.4);
  const bob = Math.sin(t * 2.2 + (o.seed || 0)) * 2;
  c.translate(0, -30 + bob);
  c.save(); _glow(c, col, 16);
  switch (o.evId) {
    case 'blood_pact':
      _rr(c, -17, -24, 34, 42, 3, '#d8c8a0', 3.2); _rr(c, -12, -19, 24, 32, 2, '#b9a47c', 0);
      c.strokeStyle = '#8c1418'; c.lineWidth = 3; c.beginPath(); c.moveTo(-6, -10); c.lineTo(6, 10); c.moveTo(6, -10); c.lineTo(-6, 10); c.stroke();
      _circ(c, 0, 0, 4.2, '#c2282f', 1.8); break;
    case 'dark_candle':
      _rr(c, -9, -6, 18, 34, 4, '#d9d0b8', 3.2); _rr(c, -9, 22, 18, 8, 3, '#8a7a5a', 2);
      _glow(c, '#ffb14a', 20); _poly(c, [0, -30, 9, -14, 0, -8, -9, -14], '#ff8a2a', 2.6); _poly(c, [0, -23, 4, -14, 0, -11, -4, -14], '#fff2c4', 0); break;
    case 'cursed_chalice':
      _poly(c, [-17, -20, 17, -20, 11, -4, 5, 0, -5, 0, -11, -4], '#8a8f96', 3); _ell(c, 0, -18, 15, 4, '#c2282f', 2);
      _rr(c, -3.5, 0, 7, 16, 2, '#6a6e78', 2.4); _rr(c, -12, 15, 24, 7, 3, '#8a8f96', 2.8);
      _ell(c, 0, 22, 14, 4, '#3a0a10', 2); break;
    case 'whispering_mirror':
      c.save(); c.rotate(Math.sin(t * 1.3) * 0.06);
      _rr(c, -17, -26, 34, 48, 16, '#3a3448', 3.4); _rr(c, -11, -20, 22, 36, 11, '#9a8fd0', 2);
      c.strokeStyle = '#120c18'; c.lineWidth = 2.4; c.beginPath(); c.moveTo(-4, -18); c.lineTo(3, -6); c.lineTo(-3, 2); c.lineTo(4, 12); c.stroke();
      _circ(c, 0, 16, 4, '#b48bff', 1.4); c.restore(); break;
    case 'greed_scale':
      _rr(c, -2.5, -24, 5, 44, 2, '#c9a45c', 2.6); _rr(c, -22, -26, 44, 5, 2, '#e0b44a', 2.8);
      c.strokeStyle = '#e0b44a'; c.lineWidth = 2.4; c.beginPath(); c.moveTo(-20, -22); c.lineTo(-29, -4); c.moveTo(-20, -22); c.lineTo(-11, -4); c.stroke();
      _ell(c, -20, -3, 11, 4, '#ffd76b', 2.6);
      c.beginPath(); c.moveTo(20, -22); c.lineTo(12, -10); c.moveTo(20, -22); c.lineTo(28, -10); c.stroke(); _ell(c, 20, -9, 9, 3.4, '#9c6c1c', 2.4);
      _rr(c, -14, 18, 28, 6, 3, '#8a6a2c', 2.6); break;
    case 'bleeding_altar':
    default:
      _rr(c, -24, -6, 48, 16, 3, '#3a3236', 3.2); _rr(c, -17, -20, 34, 16, 3, '#5a4e52', 2.8);
      _poly(c, [0, -30, 8, -18, 0, -12, -8, -18], '#ff5a5a', 2.4); _circ(c, 0, -18, 3.2, '#fff0e8', 0);
      _circ(c, 0, 2, 5, '#c2282f', 1.8); break;
  }
  c.restore();
  // glyph badge above
  c.save(); _glow(c, col, 10); _circ(c, 0, -56, 13, '#120c10ee', 2.6);
  c.fillStyle = '#ffe6a8'; c.font = 'bold 15px "Noto Serif CJK KR",Georgia,serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
  c.fillText('?', 0, -55); c.textBaseline = 'alphabetic'; c.restore(); _noGlow(c);
  c.restore();
}
