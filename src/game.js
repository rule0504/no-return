/* ============================================================
   돌이킬 수 없는 길 (NO RETURN) — game.js
   Core state / loop / combat / rooms / fear & madness / save
   ============================================================ */
'use strict';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;
const TAU = Math.PI * 2;
function angDiff(a, b) { let d = (a - b) % TAU; if (d > Math.PI) d -= TAU; if (d < -Math.PI) d += TAU; return d; }
function rand(a, b) { return a + Math.random() * (b - a); }
function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }
const $ = (id) => document.getElementById(id);

/* ============================================================
   v2.5.0 파티 — 인원별 방 크기 · 몹 체력 배율
   1인(솔로) 1.0x / 2~3인 1.8x / 4인 2.4x 방 · 체력 1.0 / 1.8 / 2.5 / 3.2
   ============================================================ */
const PARTY_ROOM_SCALE = { 1: 1.0, 2: 1.8, 3: 1.8, 4: 2.4 };
const PARTY_HP_SCALE = { 1: 1.0, 2: 1.8, 3: 2.5, 4: 3.2 };
const PARTY_MAX = 4;
function curPartySize() { return (typeof run !== 'undefined' && run && run.partySize) ? run.partySize : 1; }
function partyRoomScale() { return PARTY_ROOM_SCALE[curPartySize()] || 1; }
function partyRoomScaleFor(n) { return PARTY_ROOM_SCALE[n] || 1; }
function partyHpMul() { return PARTY_HP_SCALE[curPartySize()] || 1; }
function partyHpMulFor(n) { return PARTY_HP_SCALE[n] || 1; }
/* 기준 좌표 -> 현재 방 배율 월드 좌표 */
function RX(v) { return v * partyRoomScale(); }
function isPartyRun() { return !!(run && run.partySize && run.partySize > 1); }
function isPartyGuest() { return !!(run && run.party && run.partySize > 1 && !run.partyHost); }

/* ============================================================
   v1.3 Web Audio 다크 절차적 효과음 (외부 파일 0 — 오실레이터·노이즈 합성)
   ============================================================ */
const SFX = (() => {
  const LS_KEY = 'no-return-mute-v1';
  let ac = null, master = null, nb = null, enabled = true;
  try { if (localStorage.getItem(LS_KEY) === '1') enabled = false; } catch (e) { }
  const st = { count: 0, last: '', log: [] };
  function ensure() {
    if (ac) return ac;
    const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return null;
    try { ac = new AC(); } catch (e) { return null; }
    master = ac.createGain(); master.gain.value = enabled ? 0.5 : 0; master.connect(ac.destination);
    const len = Math.floor(ac.sampleRate * 1.2); nb = ac.createBuffer(1, len, ac.sampleRate);
    const d = nb.getChannelData(0); let lp = 0;
    for (let i = 0; i < len; i++) { const w = Math.random() * 2 - 1; lp = (lp + 0.04 * w) / 1.04; d[i] = w * 0.62 + lp * 2.6; }
    return ac;
  }
  function resume() { const a = ensure(); if (a && a.state === 'suspended') { try { const p = a.resume(); if (p && p.catch) p.catch(() => { }); } catch (e) { } } }
  function setEnabled(v) { enabled = !!v; try { localStorage.setItem(LS_KEY, enabled ? '0' : '1'); } catch (e) { } if (master) master.gain.value = enabled ? 0.5 : 0; if (typeof updateMuteBtns === 'function') updateMuteBtns(); }
  function tone(type, f0, f1, dur, vol, delay) {
    if (!ac) return; const t0 = ac.currentTime + (delay || 0);
    const o = ac.createOscillator(), g = ac.createGain();
    o.type = type || 'sine'; o.frequency.setValueAtTime(Math.max(20, f0), t0);
    if (f1 && f1 !== f0) o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t0 + dur);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0003, vol || 0.2), t0 + Math.min(0.018, dur * 0.25));
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    o.connect(g); g.connect(master); o.start(t0); o.stop(t0 + dur + 0.03);
  }
  function noise(dur, vol, f0, f1, q, delay, ftype) {
    if (!ac || !nb) return; const t0 = ac.currentTime + (delay || 0);
    const s = ac.createBufferSource(); s.buffer = nb; s.loop = true;
    const f = ac.createBiquadFilter(); f.type = ftype || 'bandpass'; f.Q.value = q || 1;
    f.frequency.setValueAtTime(Math.max(30, f0 || 800), t0);
    if (f1 && f1 !== f0) f.frequency.exponentialRampToValueAtTime(Math.max(30, f1), t0 + dur);
    const g = ac.createGain(); g.gain.setValueAtTime(0.0001, t0);
    g.gain.exponentialRampToValueAtTime(Math.max(0.0003, vol || 0.2), t0 + Math.min(0.014, dur * 0.2));
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    s.connect(f); f.connect(g); g.connect(master); s.start(t0, Math.random() * 0.5); s.stop(t0 + dur + 0.03);
  }
  const LIB = {
    click() { tone('square', 520, 300, 0.045, 0.07); },
    swing() { noise(0.15, 0.34, 420, 1900, 1.3); tone('sine', 130, 60, 0.12, 0.12); },
    slam() { tone('sine', 125, 38, 0.26, 0.5); noise(0.2, 0.42, 240, 70, 0.8, 0, 'lowpass'); },
    gun() { noise(0.13, 0.5, 2400, 300, 0.7, 0, 'lowpass'); tone('sine', 150, 42, 0.18, 0.38); },
    crossbow() { tone('triangle', 520, 140, 0.11, 0.22); noise(0.06, 0.24, 2400, 900, 2); },
    /* v2.6.5 성벽의 장궁 — 활시위 팽기 + 화살 이탈 */
    bow() { tone('triangle', 470, 150, 0.09, 0.2); noise(0.07, 0.22, 1800, 700, 1.8); },
    flame() { noise(0.16, 0.24, 700, 320, 0.9); },
    cast() { tone('sine', 340, 620, 0.12, 0.12); tone('triangle', 510, 300, 0.14, 0.08, 0.02); },
    throw() { noise(0.1, 0.24, 900, 1600, 2.2); },
    hit() { tone('sine', 155, 62, 0.11, 0.32); noise(0.07, 0.28, 900, 300, 1.0, 0, 'lowpass'); },
    hurt() { tone('sine', 82, 34, 0.24, 0.5); tone('sawtooth', 190, 70, 0.14, 0.14); noise(0.16, 0.36, 420, 120, 0.8, 0, 'lowpass'); },
    roll() { noise(0.2, 0.24, 260, 820, 1.1); },
    coin() { tone('sine', 1250, 1250, 0.07, 0.13); tone('sine', 1720, 1720, 0.09, 0.11, 0.055); },
    gem() { tone('triangle', 880, 880, 0.1, 0.15); tone('triangle', 1320, 1320, 0.12, 0.13, 0.08); tone('sine', 1760, 1760, 0.18, 0.09, 0.16); },
    potion() { tone('sine', 240, 420, 0.1, 0.2); tone('sine', 300, 520, 0.12, 0.17, 0.11); },
    relic() { [523, 659, 784, 1047].forEach((f, i) => tone('sine', f, f, 0.24, 0.12, i * 0.07)); },
    chest() { noise(0.16, 0.28, 420, 180, 0.9, 0, 'lowpass'); tone('sawtooth', 180, 120, 0.18, 0.07, 0.04); },
    door() { noise(0.5, 0.34, 150, 70, 0.9, 0, 'lowpass'); tone('sine', 68, 46, 0.5, 0.3, 0.02); noise(0.16, 0.18, 1200, 500, 1.4, 0.08); },
    fear() { tone('sine', 62, 40, 0.22, 0.5); tone('sine', 58, 38, 0.26, 0.42, 0.24); tone('triangle', 420, 380, 0.7, 0.055, 0.05); },
    madness() { tone('sine', 72, 46, 0.28, 0.5); tone('sine', 66, 42, 0.3, 0.42, 0.3); tone('sawtooth', 310, 290, 0.9, 0.055, 0.1); tone('sawtooth', 466, 440, 0.9, 0.04, 0.1); },
    frenzy() { tone('sawtooth', 110, 55, 0.5, 0.28); tone('sine', 220, 110, 0.4, 0.24, 0.02); noise(0.35, 0.28, 900, 300, 1.2); },
    collapse() { tone('sine', 140, 52, 0.8, 0.3); noise(0.6, 0.24, 260, 90, 0.8, 0.05, 'lowpass'); },
    bell() { [98, 147, 196, 294].forEach((f, i) => { tone('sine', f, f * 0.995, 2.2 - i * 0.35, 0.28 / (1 + i * 0.5), i * 0.01); tone('triangle', f * 2.02, f * 2, 1.1, 0.045); }); noise(0.4, 0.15, 180, 60, 0.8, 0, 'lowpass'); },
    elite() { tone('sawtooth', 82, 58, 0.5, 0.22); tone('sine', 124, 92, 0.45, 0.24, 0.05); noise(0.3, 0.18, 300, 120, 0.9, 0, 'lowpass'); },
    parry() { tone('triangle', 1500, 920, 0.09, 0.2); tone('square', 2200, 1600, 0.05, 0.09, 0.01); noise(0.06, 0.18, 4200, 2600, 2.4); }
  };
  function sfx(name, opt) {
    if (!enabled) return;
    st.count++; st.last = name; st.log.push(name); if (st.log.length > 80) st.log.shift();
    const a = ensure(); if (!a) return;
    if (a.state === 'suspended') resume();
    try { const fn = LIB[name]; if (fn) fn(opt || {}); } catch (e) { }
  }
  function toggle() { setEnabled(!enabled); if (enabled) { ensure(); sfx('click'); } return enabled; }
  return { ensure, resume, sfx, toggle, setEnabled, names: Object.keys(LIB), get enabled() { return enabled; }, get state() { return st; }, get ctxState() { const a = ensure(); return a ? a.state : 'none'; }, get volume() { return master ? master.gain.value : 0; } };
})();
function sfx(name, opt) { SFX.sfx(name, opt); }


/* ---------------- App / runtime ---------------- */
const App = {
  mode: 'lobby', modal: null, modalStack: [],
  time: 0, last: 0, dt: 0,
  W: 0, H: 0, dpr: 1, zoom: 1, cam: { x: 480, y: 340 }, camT: { x: 480, y: 340 },
  keys: {}, mouse: { x: 0, y: 0, down: false }, joy: { x: 0, y: 0, active: false, pid: null },
  touchMode: false, shake: 0, curClass: 'exec', hoverDoor: -1, hitstop: 0, nearDoorIdx: -1,
  deathT: 0, paused: false, autoEndure: false
};
let save = null;
let run = null;
let player = null;
let enemies = [], projectiles = [], pickups = [], fx = [], zones = [], objects = [], texts = [], hounds = [], skulls = [], mines = [], telegraphs = [], parts = [], beams = [], bossRings = [], traps = [];
let uid = 0;
let bgCv = null, darkCv = null, darkCtx = null;
let ctx = null, cv = null;

/* ---------------- Save ---------------- */
function defaultSave() {
  const classes = {};
  CLASSES.forEach(c => classes[c.id] = { unlocked: c.id === 'exec', level: 1, alloc: { STR: 0, SPD: 0, VIT: 0, GREED: 0, SANITY: 0 } });
  return { v: 1, gems: 0, totalGems: 0, classes, codex: [], synergies: [], bestFloor: 0, bestDepth: 0, runs: 0, kills: 0, remains: [], abyssUnlocked: false, blessings: [], rankings: [] };
}
/* v2.1 저장값 호환 — 직업 레벨(MAX 10)과 자유 포인트 예산(2 + 레벨-1), 스탯 상한 10에 맞게 정리 */
function normClassState(clsId, cs) {
  const c = CLASS_MAP[clsId];
  if (!cs) return;
  cs.level = clamp(parseInt(cs.level, 10) || 1, 1, MAX_LEVEL);
  if (!cs.alloc || typeof cs.alloc !== 'object') cs.alloc = { STR: 0, SPD: 0, VIT: 0, GREED: 0, SANITY: 0 };
  ST.forEach(k => { cs.alloc[k] = Math.max(0, Math.min(STAT_MAX - c.base[k], parseInt(cs.alloc[k], 10) || 0)); });
  let cap = FREE_PTS_BASE + (cs.level - 1), used = ST.reduce((a, k) => a + cs.alloc[k], 0), over = used - cap;
  for (let i = ST.length - 1; i >= 0 && over > 0; i--) { const k = ST[i], cut = Math.min(cs.alloc[k], over); cs.alloc[k] -= cut; over -= cut; }
}
function loadSave() {
  try {
    const raw = localStorage.getItem(SAVE_KEY);
    if (raw) {
      const s = JSON.parse(raw);
      if (s && s.v === 1) {
        const d = defaultSave();
        s.classes = Object.assign(d.classes, s.classes || {});
        CLASSES.forEach(c => { if (!s.classes[c.id]) s.classes[c.id] = { unlocked: c.id === 'exec', level: 1, alloc: { STR: 0, SPD: 0, VIT: 0, GREED: 0, SANITY: 0 } };
          if (!s.classes[c.id].alloc) s.classes[c.id].alloc = { STR: 0, SPD: 0, VIT: 0, GREED: 0, SANITY: 0 };
          normClassState(c.id, s.classes[c.id]); });
        s.codex = Array.isArray(s.codex) ? s.codex : [];
        s.synergies = Array.isArray(s.synergies) ? s.synergies : [];
        s.blessings = Array.isArray(s.blessings) ? s.blessings : [];   // v2.2 보스의 축복 도감
        s.remains = Array.isArray(s.remains) ? s.remains : [];
        s.gems = s.gems || 0; s.totalGems = s.totalGems || 0; s.bestFloor = s.bestFloor || 0; s.bestDepth = s.bestDepth || 0;
        s.runs = s.runs || 0; s.kills = s.kills || 0;
        s.abyssUnlocked = !!s.abyssUnlocked;   // v2.0 [진·심연] 영구 해금
        s.rankings = Array.isArray(s.rankings) ? s.rankings : [];   // v2.5.0 모드별 랭킹 미러(party_size 포함)
        return s;
      }
    }
  } catch (e) { /* ignore corrupt */ }
  return defaultSave();
}
function persist() { try { localStorage.setItem(SAVE_KEY, JSON.stringify(save)); } catch (e) { }
  if (typeof cloudTouch === 'function') cloudTouch();   // 로그인 상태면 디바운스 클라우드 저장 예약
}

/* ---------------- Lobby logic ---------------- */
function classStats(clsId) {
  const c = CLASS_MAP[clsId], cs = save.classes[clsId], t = {};
  ST.forEach(k => t[k] = c.base[k] + (cs.alloc[k] || 0));
  return t;
}
function freePoints(clsId) {
  const cs = save.classes[clsId];
  const used = ST.reduce((a, k) => a + (cs.alloc[k] || 0), 0);
  return FREE_PTS_BASE + (cs.level - 1) - used;
}
function levelCost(level) { return level >= MAX_LEVEL ? null : LV_COST[level - 1]; }
/* v2.1 레벨업 고유 스킬(Q) 성장 — 피해 계수 상승 · 쿨타임 감소 */
function skillDmgMul(level) { return 1 + (clamp(parseInt(level, 10) || 1, 1, MAX_LEVEL) - 1) * SKILL_LV_CFG.dmgPer; }
function skillCdMul(level) { return Math.max(SKILL_LV_CFG.cdMin, 1 - (clamp(parseInt(level, 10) || 1, 1, MAX_LEVEL) - 1) * SKILL_LV_CFG.cdPer); }
/* v2.5.9 정신(SANITY) 스탯 Q 스킬 특화 — 로비 포인트당 Q 피해 +4% · Q 쿨타임 -2%, 인런 '정신 집중'(UPG_DESC.SANITY)은 절반 효율(+2% · -1%). 쿨타임 감소는 SANITY_Q_CFG.cdMin(0.45) 하한. */
function sanitySkillDmgMul() {
  const c = (typeof SANITY_Q_CFG !== 'undefined') ? SANITY_Q_CFG : { dmgPer: 0.04, upgDmgPer: 0.02 };
  if (!player || !player.stats) return 1;
  return 1 + (player.stats.SANITY || 0) * c.dmgPer + ((run && run.upg) ? (run.upg.SANITY || 0) : 0) * c.upgDmgPer;
}
function sanitySkillCdMul() {
  const c = (typeof SANITY_Q_CFG !== 'undefined') ? SANITY_Q_CFG : { cdPer: 0.02, upgCdPer: 0.01, cdMin: 0.45 };
  if (!player || !player.stats) return 1;
  const red = (player.stats.SANITY || 0) * c.cdPer + ((run && run.upg) ? (run.upg.SANITY || 0) : 0) * c.upgCdPer;
  return Math.max(c.cdMin, 1 - red);
}
function skillCdMax(clsId, level) { const c = CLASS_MAP[clsId] || CLASS_MAP.exec; const lv = level != null ? level : ((save && save.classes[clsId]) ? save.classes[clsId].level : 1); let v = c.skill.cd * skillCdMul(lv); if (run && player && player.cls === clsId) { if (hasBlessing('twin_hourglass')) v *= (1 - Math.min(0.54, 0.18 * blessLv('twin_hourglass'))); if (hasRelic('clock_spring')) v *= 0.85; if (hasSynergy('clockwork_rush') && player.torch <= 50) v *= 0.85; v *= sanitySkillCdMul(); } return +v.toFixed(2); }
function canLevelUp(clsId) { const cs = save.classes[clsId]; const c = levelCost(cs.level); return c != null && save.gems >= c; }
function doLevelUp(clsId) {
  const cs = save.classes[clsId]; const c = levelCost(cs.level);
  if (c == null) { toast('이미 최대 레벨이다', 'red'); return false; }
  if (save.gems < c) { toast('GEM이 부족하다', 'red'); return false; }
  save.gems -= c; cs.level++; persist(); return true;
}
function statAlloc(clsId, key, delta) {
  const cs = save.classes[clsId], c = CLASS_MAP[clsId];
  if (delta > 0) {
    if (freePoints(clsId) <= 0) { toast('남은 포인트가 없다', 'red'); return false; }
    if (c.base[key] + (cs.alloc[key] || 0) >= STAT_MAX) { toast(`${ST_KO[key]}은(는) 최대 ${STAT_MAX}`, 'red'); return false; }
    cs.alloc[key] = (cs.alloc[key] || 0) + 1;
  } else {
    if ((cs.alloc[key] || 0) <= 0) return false;
    cs.alloc[key]--;
  }
  persist(); return true;
}
function resetStats(clsId) {
  const cs = save.classes[clsId]; ST.forEach(k => cs.alloc[k] = 0); persist();
}
function unlockClass(clsId) {
  const cs = save.classes[clsId];
  if (cs.unlocked) return true;
  if (save.gems < CLASS_COST) { toast(`GEM이 부족하다 (${CLASS_COST} 필요)`, 'red'); return false; }
  save.gems -= CLASS_COST; cs.unlocked = true; persist(); sfx('relic'); return true;
}

/* ---------------- Weapons ---------------- */
function mkWeapon(type, rarity, curse) { return { type, rarity: rarity || 0, curse: curse || null, uid: ++uid }; }
/* v2.6.2 서약의 강철검(oath_steel_sword) 4단계 자체 연마 — run.swordTier 1~4 */
function oathSwordTier() { return (typeof run !== 'undefined' && run && run.swordTier) ? clamp(run.swordTier | 0, 1, 4) : 1; }
function oathNextXpNeed() { const C = OATH_SWORD_CFG, t = oathSwordTier(); return t >= 4 ? null : C.xpNeed[t]; }
function oathTierName(t) { const C = OATH_SWORD_CFG; return C.tierNames[clamp((t || oathSwordTier()) - 1, 0, 3)]; }
function wStats(w) {
  const d = WTYPES[w.type], R = RARITY[w.rarity], cs = w.curse ? CURSES[w.curse] : null;
  const mag = d.mag ? Math.max(1, d.mag - (cs && cs.magSub ? cs.magSub : 0)) : null;
  const out = Object.assign({}, d, { type: w.type, dmg: Math.round(d.dmg * R.dmg * (cs ? cs.dmgMul : 1) * 10) / 10, cd: +(d.cd * R.cd * (cs && cs.cdMul ? cs.cdMul : 1)).toFixed(3), mag, reload: d.reload || 0 });
  if (w.type === 'oath_steel_sword' && typeof OATH_SWORD_CFG !== 'undefined' && typeof run !== 'undefined' && run && run.swordTier) {
    const C = OATH_SWORD_CFG, ti = clamp(run.swordTier | 0, 1, 4) - 1;
    out.dmg = Math.round(d.dmg * R.dmg * (cs ? cs.dmgMul : 1) * C.dmgMul[ti] * 10) / 10;
    out.cd = +(d.cd * R.cd * (cs && cs.cdMul ? cs.cdMul : 1) / (1 + C.spdAdd[ti])).toFixed(3);
    out.range = d.range + C.rangeAdd[ti];
    out.critBonus = (d.critBonus || 0) + C.critAdd[ti];
    out.tier = ti + 1; out.tierName = C.tierNames[ti];
  }
  return out;
}
function wName(w) { return WTYPES[w.type].ko; }
function wFullName(w) { return `${RARITY[w.rarity].ko} ${WTYPES[w.type].ko}`; }
function wMag(w) { const s = wStats(w); return s.mag || 0; }
function rollWeapon(bonus) {
  const f = run ? run.floor : 1;
  let r = Math.random() + (bonus ? 0.16 : 0) + (f - 1) * 0.04;
  let rarity = r < 0.48 ? 0 : r < 0.8 ? 1 : r < 0.95 ? 2 : 3;
  if (bonus) rarity = Math.max(rarity, Math.random() < 0.35 ? 1 : 0);
  /* v2.6.2 서약의 강철검(전용 무기)은 드롭 풀에서 제외 — 다른 직업·일반 상자에 나오지 않는다 */
  const type = pick(DROP_WEAPON_POOL);
  const curse = (Math.random() < (rarity >= 1 ? CURSE_CHANCE.rare : CURSE_CHANCE.common)) ? pick(CURSE_IDS) : null;
  return mkWeapon(type, rarity, curse);
}
function activeCurse() { const w = player.weapons[player.slot]; return w ? w.curse : null; }
/* v2.2 보스의 축복 도우미 — v2.4.0: 최대 3종류 · 교체 불가 · 종류당 최대 Lv.3 중첩 */
function hasBlessing(id) { return !!(run && run.blessings && run.blessings.indexOf(id) >= 0); }
function blessingCount() { return (run && run.blessings) ? run.blessings.length : 0; }
function blessLv(id) {
  if (!run || !run.blessings || run.blessings.indexOf(id) < 0) return 0;
  const st = (run.blessStacks && run.blessStacks[id]) ? run.blessStacks[id] : 1;
  return clamp(st, 1, (typeof BLESS_MAX_STACK !== 'undefined') ? BLESS_MAX_STACK : 3);
}
function blessMul(id) { return blessLv(id) || 1; }
/* 현재 레벨 기준 축복 효과 문구 */
function blessingEffectText(id, lv) {
  lv = lv || blessLv(id) || 1;
  switch (id) {
    case 'blood_butcher': return `근력 +${2 * lv} · 근접/원거리 피해 +${8 * lv}%`;
    case 'gale_step': return `공속 +${2 * lv} · 이동속도 +${8 * lv}% · 구르기 쿨 -${12 * lv}%`;
    case 'iron_heart': return `생명 +${2 * lv} (최대 HP +${25 * lv} & 즉시 회복) · 보호막 +${15 * lv}`;
    case 'gold_grace': return `탐욕 +${2 * lv} · 치명타 +${6 * lv}% · 코인 획득 +${20 * lv}%`;
    case 'third_eye': return `정신 +${2 * lv} · 공포/광기 상승량 -${Math.min(60, 18 * lv)}% · 극복/광폭 보정↑`;
    case 'blood_chalice': return `적 처치 시 HP +${2 * lv} 흡혈 (보스·엘리트 +${12 * lv})`;
    case 'chain_bulwark': return `피격 시 1회성 무적 방어막(쿨 ${Math.max(8, 18 - 3 * (lv - 1))}초 · 무적 ${(1.2 + 0.2 * (lv - 1)).toFixed(1)}초) · 받는 피해 -${10 * lv}%`;
    case 'undying_lamp': return `횃불 소모 속도 -${Math.min(75, 35 * lv)}% · 어둠 속 피해 +${15 * lv}%`;
    case 'twin_hourglass': return `Q 고유 스킬 쿨타임 -${Math.min(54, 18 * lv)}% · 재장전 속도 +${20 * lv}%`;
    case 'thorn_crown': return `피격 시 주변 적에게 가시 피해(${18 * lv}) 반사 · 광기 10%마다 피해 +${4 * lv}%`;
    case 'cursed_dice': return `치명타 피해 배율 ${(1.8 + 0.45 * lv).toFixed(2)}× (Lv.1 최대 HP -10%)`;
    case 'abyss_gauntlet': return `보스·엘리트 대상 피해 +${18 * lv}% · 투사체 관통 +${lv}`;
  }
  const b = BLESSING_MAP[id]; return b ? b.effect : '';
}

/* ---------------- v2.4.0 보스의 축복 적용 (3슬롯 · 교체 불가 · 최대 Lv.3 중첩) ----------------
   · 처음 얻으면 빈 슬롯(최대 3종류)에 Lv.1로 장착 — 한 번 고른 축복은 영구 고정(교체 불가).
   · 이미 보유한 축복이 또 나오면 Lv.1→Lv.2→Lv.3 으로 중첩되어 효과가 배율 상승한다.
   · 어떤 경우에도 모달이 영구 잠기지 않도록 방어(기록 누락 복구 · 예외에도 성공 반환). */
function applyBlessing(id) {
  const b = BLESSING_MAP[id];
  if (!b || !run || !player) return false;
  if (!Array.isArray(run.blessings)) run.blessings = [];
  if (!run.blessStacks || typeof run.blessStacks !== 'object') {
    run.blessStacks = {};
    run.blessings.forEach(k => { if (!run.blessStacks[k]) run.blessStacks[k] = 1; });
  }
  const maxN = (typeof BLESS_MAX !== 'undefined') ? BLESS_MAX : 3, maxS = (typeof BLESS_MAX_STACK !== 'undefined') ? BLESS_MAX_STACK : 3;
  let cur = run.blessings.indexOf(id) >= 0 ? (run.blessStacks[id] || 1) : 0;
  if (!cur) {
    if (run.blessings.length >= maxN) return false;   // 3슬롯 가득 — 교체 불가, 장착 불가
    run.blessings.push(id); run.blessStacks[id] = 1;
  } else if (cur < maxS) {
    run.blessStacks[id] = cur + 1;
  } else {
    return true;   // 이미 Lv.3 풀중첩 — 중복 효과 없음
  }
  const lv = run.blessStacks[id];
  try {
    if (!Array.isArray(save.blessings)) save.blessings = [];
    if (save.blessings.indexOf(id) < 0) save.blessings.push(id);   // 도감 영구 기록
  } catch (e) { }
  try {
    // 중첩 1단계마다 기본 효과(스탯·최대 HP·보호막)를 누적 적용 (최대 HP % 페널티는 첫 장착 1회만)
    if (b.stat) { for (const k in b.stat) player.stats[k] = (player.stats[k] || 0) + b.stat[k]; }
    if (b.maxHp) { player.maxHp += b.maxHp; healPlayer(b.maxHp); }
    if (b.shield) {
      const before = player.rune ? player.rune.hp : 0, after = Math.min(SHIELD_MAX, before + b.shield);
      player.rune = { hp: after, max: SHIELD_MAX, t: 0 };
      addText(player.x, player.y - 84, `보호막 +${after - before}`, '#5ad1e8', true);
    }
    if (b.maxHpPct && lv === 1) {
      const cut = Math.round(player.maxHp * Math.abs(b.maxHpPct));
      player.maxHp = Math.max(1, player.maxHp - cut); player.hp = Math.min(player.hp, player.maxHp);
    }
    if (b.barrier) player.blessBarrierCd = 0;
    if (b.ko) {
      toast(`보스의 축복 — ${b.ko} Lv.${lv}/${maxS}: ${blessingEffectText(id, lv)}`, 'gold');
      addText(player.x, player.y - 100, `축복 · ${b.ko} Lv.${lv}`, b.col, true);
    }
    fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.8, r0: 18, r1: 190, col: b.col });
    sfx('relic');
    persist(); updateHud();
  } catch (err) {
    if (typeof console !== 'undefined' && console.warn) console.warn('applyBlessing effect error', err);
  }
  return true;
}
/* v2.4.0 축복 후보 뽑기 —
   · 장착 슬롯이 남아 있으면(3종류 미만): 아직 Lv.3에 이르지 않은 모든 축복(새 축복 + 중첩 가능한 기존 축복)에서 n개.
   · 3슬롯이 가득 찬 뒤: 이미 보유한 3종 중 Lv.3 미만인 것들에서만 n개(새 축복 불가 · 교체 불가).
   · 모두 Lv.3 풀중첩이면 후보 0 → offerBossBlessing 이 대체 보상(코인·젬·HP 회복)을 준다. */
function rollBlessingChoices(n) {
  const maxN = (typeof BLESS_MAX !== 'undefined') ? BLESS_MAX : 3, maxS = (typeof BLESS_MAX_STACK !== 'undefined') ? BLESS_MAX_STACK : 3;
  const owned = (run && run.blessings) ? run.blessings : [];
  const stacks = (run && run.blessStacks) || {};
  let pool;
  if (owned.length >= maxN) pool = owned.filter(id => (stacks[id] || 1) < maxS);
  else pool = BLESSINGS.filter(b => !(owned.indexOf(b.id) >= 0 && (stacks[b.id] || 1) >= maxS)).map(b => b.id);
  const cand = pool.slice();
  const out = [];
  while (out.length < (n || 3) && cand.length) out.push(cand.splice(Math.floor(Math.random() * cand.length), 1)[0]);
  return out;
}

/* ---------------- v2.2 보스·중간보스 노히트/속전 보너스 ---------------- */
function startFightTracking(kind, name) {
  if (!run) return;
  run.fight = { kind, name: name || '', t: 0, hits: 0, active: true };
}
function trackFightHit() {
  if (run && run.fight && run.fight.active) run.fight.hits++;
}
function fightClearBonus(e) {
  const f = run && run.fight;
  if (!f || !f.active) return null;
  f.active = false;
  const nohit = f.hits === 0, speed = f.t <= BONUS_CFG.speedSec;
  if (!nohit && !speed) return null;
  const cfg = BONUS_CFG[e && e.boss ? 'boss' : 'miniboss'];
  let gem = 0, coin = 0;
  if (nohit) { gem += cfg.nohit; coin += cfg.nohitCoin; }
  if (speed) { gem += cfg.speed; coin += cfg.speedCoin; }
  grantGems(gem, 'bonus');
  run.coins += coin; run.bonusGems += gem;
  if (nohit) run.noHitWins++; if (speed) run.speedWins++;
  const title = (nohit && speed) ? '무피격 · 속전!' : (nohit ? '무피격!' : '속전!');
  const sub = (nohit ? 'NO HIT — 단 한 대도 맞지 않았다' : 'SPEED CLEAR — 30초 이내 격파') + ` · +${gem} GEM · +${coin} 코인`;
  showBanner(title, sub, '#ffd76b');
  toast(`${title} 보너스 — +${gem} GEM · +${coin} 코인`, 'gold');
  addText(player.x, player.y - 116, `${title} +${gem} GEM`, '#ffd76b', true);
  f.result = { gem, coin, nohit, speed, time: +f.t.toFixed(2) };
  updateHud();
  return f.result;
}

/* ---------------- v2.2 기묘 이벤트 ---------------- */
function spawnRoomEvent(type) {
  if (!EVENT_CFG.rooms.includes(type)) return null;
  if (Math.random() > EVENT_CFG.chance) return null;
  const ev = pick(EVENTS);
  // 상자·모닥불 등 기존 오브젝트와 겹치지 않게 좌우 중 빈 쪽에 배치
  const occupied = objects.some(o => Math.abs(o.x - RX(250)) < RX(90));
  const x = occupied ? RX(710) : RX(250);
  const o = { kind: 'event', evId: ev.id, x, y: RX(330), r: 26, used: false, seed: rand(0, 9), t: 0 };
  objects.push(o);
  return o;
}
function applyEvent(evId, o) {
  const ev = EVENT_MAP[evId]; if (!ev || !player) return { ok: false };
  let msg = '', kind = 'gold';
  if (evId === 'blood_pact') {
    const cost = Math.round(player.maxHp * 0.15);
    player.maxHp = Math.max(1, player.maxHp - cost); player.hp = Math.max(1, player.hp - cost);
    run.eventMods.dmg += 0.15; msg = `피의 계약 — 최대 HP -${cost}, 이번 판 피해 +15%`; kind = 'red';
  } else if (evId === 'dark_candle') {
    player.torch = Math.min(100, player.torch + 45); player.buffs.lightT = Math.max(player.buffs.lightT || 0, 6);
    addFear(12); msg = '어둠의 촛불 — 횃불 +45 · 광휘 6초 (공포 +12%)'; kind = 'gold';
  } else if (evId === 'cursed_chalice') {
    healPlayer(Math.round(player.maxHp * 0.30)); run.coins += 30; addMadness(18);
    msg = '저주받은 성배 — HP 회복 · 코인 +30 (광기 +18%)'; kind = 'red';
  } else if (evId === 'whispering_mirror') {
    const rid = rollRelicForDrop();
    if (rid) {
      const r = RELIC_MAP[rid]; player.relics.push(rid);
      if (save.codex.indexOf(rid) < 0) { save.codex.push(rid); run.newCodex.push(r.ko); toast(`유물 도감 해금: ${r.ko}`, 'violet'); }
      msg = `속삭이는 거울 — 유물 「${r.ko}」 획득 (공포 +20%)`;
      syncSynergies();
    } else { run.coins += 30; msg = '속삭이는 거울 — 유물은 없다. 코인 +30'; }
    addFear(20); kind = 'violet';
  } else if (evId === 'greed_scale') {
    const bet = 50;
    if (Math.random() < 0.5) { run.coins += bet; msg = `탐욕의 저울 — 성공! +${bet} 코인`; kind = 'gold'; }
    else { run.coins -= Math.min(run.coins, bet); addMadness(10); msg = `탐욕의 저울 — 실패… -${bet} 코인 (광기 +10%)`; kind = 'red'; }
  } else if (evId === 'bleeding_altar') {
    run.coins -= 90; const loss = Math.round(player.maxHp * 0.08); player.hp = Math.max(1, player.hp - loss);
    grantGems(3, 'event'); msg = `피 흘리는 제단 — +3 GEM (HP -${loss})`; kind = 'violet';
  }
  if (o) o.used = true;
  run.eventsDone++;
  fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.7, r0: 16, r1: 150, col: ev.col });
  persist(); updateHud();
  return { ok: true, msg, kind };
}

function randRoomsForFloor(f) { const r = (FLOORS[f] && FLOORS[f].rooms) || [6, 7]; return Math.floor(rand(r[0], r[1] + 1)); }
function rollCdMax() { let v = hasRelic('feather') ? 1.05 * 0.8 : 1.05; if (hasSynergy('light_gear')) v *= 1.1; if (hasBlessing('gale_step')) v *= (1 - Math.min(0.4, 0.12 * blessLv('gale_step'))); return v; }
function minibossDepth() { return Math.max(2, Math.floor(((run && run.roomsPerFloor) || 6) / 2)); }

/* ---------------- Run start / end ---------------- */
function startRun(partyOpts) {
  const clsId = App.curClass, cls = CLASS_MAP[clsId], cs = save.classes[clsId];
  const stats = classStats(clsId);
  const maxHp = PLAYER_BASE_HP + stats.VIT * 20;   // v2.6.1 기본 체력 150 + 생명(VIT)×20 (기존 ×10에서 상향)
  const nRooms = randRoomsForFloor(1);
  const psize = (partyOpts && partyOpts.partySize) ? clamp(partyOpts.partySize | 0, 1, PARTY_MAX) : 1;
  run = {
    partySize: psize, party: !!(partyOpts && partyOpts.party), partyCode: (partyOpts && partyOpts.code) || null, partyHost: !!(partyOpts && partyOpts.host),
    floor: 1, depth: 1, roomsPerFloor: nRooms, path: [], room: null, doors: null, coins: 0,
    gemsEarned: 0, gemLog: { boss: 0, rift: 0, altar: 0, coins: 0, miniboss: 0, bonus: 0, event: 0 }, upg: { STR: 0, SPD: 0, VIT: 0, GREED: 0, SANITY: 0 },
    kills: 0, newCodex: [], newSynergies: [], fearBranches: [], madBranches: [], startTime: App.time, roomsCleared: 0, stalkerCd: 6, prevSealed: false, victory: false,
    abyssChosen: null, synergyMax: 0, clearedCause: null,
    /* v2.2 — 보스의 축복 · 기묘 이벤트 · 중간보스 · 노히트/속전 보너스 */
    blessings: [], blessStacks: {}, rerolls: { blessingFloor: -1, eventFloor: -1 }, doorCount: 3,
    eventMods: { dmg: 0 }, eventsDone: 0, mbKills: 0, bonusGems: 0, noHitWins: 0, speedWins: 0, fight: null, mbType: null,
    /* v2.6.2 무명의 노기사 — 전용 무기 서약의 강철검 4단계 자체 연마 (run.swordTier 1~4 · run.swordXp) */
    swordTier: clsId === 'nameless_knight' ? 1 : 0, swordXp: 0
  };
  save.runs++; persist();
  const startW = mkWeapon(cls.weapon, 0, null);
  player = {
    cls: clsId, x: RX(480), y: RX(505), r: 15, hp: maxHp, maxHp, stats, level: cs.level,
    aim: -Math.PI / 2, fear: 0, madness: 0, torch: 100, slot: 0,
    weapons: [startW, null, null], relics: [], atkCd: 0, skillCd: 0, rollCd: 0, rollT: 0, rollDir: { x: 0, y: -1 },
    invuln: 0, swingT: 0, swingDur: 0.16, swingAim: 0, swingArc: 0, swingDir: -1, swingCol: '#fff', hitFlash: 0, moving: false, rune: null,
    buffs: { panic: 0, overcome: 0, frenzy: 0, collapse: 0, dr: 0, dmgUp: 0, dmgUpMul: 1, lightT: 0, veil: 0, gearBoost: 0, overclock: 0, carnivalT: 0, carnivalCrit: 0, carnivalSpd: 0, gatlingSpin: 0, oathGuard: 0, oathWard: 0 },
    leechSkillLeft: 0, leechWinT: 0, leechWinHeal: 0, mirrorWall: null, coagCd: 0, synBloodPressureApplied: false, bloodCrusadeKills: 0, mothFlameCd: 0,
    killStreak: 0, killStreakT: 0, killsSinceHeal: 0, slotState: [{ ammo: wMag(startW), reloadT: 0, reloadMax: 0 }, { ammo: 0, reloadT: 0, reloadMax: 0 }, { ammo: 0, reloadT: 0, reloadMax: 0 }], shroudUsed: false,
    attackCount: 0, fearLock: false, madLock: false, madGrace: 0, synKills: 0, synShroudFloor: 0, houndCd: 0, hitsTaken: 0, noHitT: 0, skillUses: 0, swaps: 0,
    ghosts: [], ghostAcc: 0, stepT: 0, recoilT: 0, recoilDur: 0.16, rollStart: null,
    /* v2.0 묵직한 3박자 보행 + 무게감 있는 관절 공격 모션 상태 */
    gait: { phase: 0, beat: 0, moving: false, stepCount: 0, liftL: 0, liftR: 0, strideL: 0, strideR: 0, bob: 0, sway: 0, lastBeat: -1 },
    atkAnim: null, faceDir: 1
  };
  /* v2.1 무기 스왑 뒤에서 이어 장전 — 슬롯 1·2가 각자 독립된 탄창/장전 상태를 갖는다.
     player.ammo / reloadT / reloadMax 는 현재 슬롯의 상태를 가리키는 접근자(기존 로직·QA 호환). */
  Object.defineProperties(player, {
    ammo: { get() { return this.slotState[this.slot].ammo; }, set(v) { this.slotState[this.slot].ammo = v; }, enumerable: true, configurable: true },
    reloadT: { get() { return this.slotState[this.slot].reloadT; }, set(v) { this.slotState[this.slot].reloadT = v; }, enumerable: true, configurable: true },
    reloadMax: { get() { return this.slotState[this.slot].reloadMax; }, set(v) { this.slotState[this.slot].reloadMax = v; }, enumerable: true, configurable: true }
  });
  App.mode = 'run'; App.paused = false; App.modal = null; App.modalStack = [];
  enterRoom('battle');
}

function grantGems(n, src) {
  n = Math.round(n);
  sfx('gem');
  save.gems += n; save.totalGems = (save.totalGems || 0) + n; run.gemsEarned += n; run.gemLog[src] = (run.gemLog[src] || 0) + n; persist();
  const srcKo = { boss: '층 보스', rift: '공허 균열', altar: '젬 제단', miniboss: '중간보스', bonus: '무피격·속전 보너스', event: '기묘 이벤트' }[src] || '환전';
  toast(`+${n} GEM (${srcKo})`, 'violet');
}

/* ---------------- Room content ---------------- */
function spawnPosAway(minDist) {
  for (let i = 0; i < 40; i++) {
    const x = rand(ROOM.F.x1 + 55, ROOM.F.x2 - 55), y = rand(ROOM.F.y1 + 70, ROOM.F.y2 - 110);
    if (Math.hypot(x - player.x, y - player.y) > RX(minDist || 180)) return { x, y };
  }
  return { x: ROOM.W / 2, y: RX(260) };
}
/* v2.1.3 캠프 방 자동 휴식 — 방에 들어서는 순간 1회 자동 발동: 공포 0 정화 · 횃불 100% · HP 12% 회복 → 3갈래 문 자동 오픈 */
function autoCampRest() {
  player.fear = 0; player.fearLock = false; player.torch = 100; player.buffs.panic = 0;
  healPlayer(Math.round(player.maxHp * HEAL_CFG.campPct * candleMul()));
  sfx('potion');
  const cf = objects.find(o => o.kind === 'campfire'); if (cf) cf.used = true;
  toast('캠프에서 공포를 정화하고 횃불을 지폈다', 'gold');
  updateHud(); afterClear();
}
function enterRoom(type, opts) {
  opts = opts || {};
  const guest = isPartyGuest() && !opts.hostLocal;
  if (opts.floor != null) run.floor = opts.floor;
  if (opts.depth != null) run.depth = opts.depth;
  if (opts.roomsPerFloor != null) run.roomsPerFloor = opts.roomsPerFloor;
  if (opts.mbType) run.mbType = opts.mbType;
  const rm = run.room = { type, cleared: !!opts.cleared, resolved: !!opts.cleared, seed: opts.seed != null ? opts.seed : ((Math.random() * 1e9) | 0), depth: run.depth, floor: run.floor, looted: false, igniteT: opts.igniteT || 0 };
  run.doors = null; run.prevSealed = true; run.fight = null;
  enemies.length = 0; projectiles.length = 0; pickups.length = 0; fx.length = 0; zones.length = 0; objects.length = 0; texts.length = 0; hounds.length = 0; skulls.length = 0; mines.length = 0; telegraphs.length = 0; parts.length = 0; beams.length = 0; bossRings.length = 0; traps.length = 0;
  player.x = ROOM.W / 2; player.y = RX(505); player.invuln = 0.8; player.rollT = 0; player.swingT = 0; player.buffs.lightT = 0;
  if (hasRelic('censer')) player.torch = Math.min(100, player.torch + 4);
  /* v2.5.0 다음 방 진입 시 빈사(다운) 소생 — HP 30% */
  if (player.down && typeof partyReviveSelf === 'function') partyReviveSelf('다음 방 진입');
  App.cam.x = App.camT.x = ROOM.W / 2; App.cam.y = App.camT.y = ROOM.H / 2;
  App.hitstop = 0; App.nearDoorFlash = 0;
  /* v2.4.0 찢어진 지도 조각 — 일반 방 선택지가 4갈래로 늘어난다 (보스·중간보스 단일 문은 그대로) */
  if (opts.doorCount != null) run.doorCount = opts.doorCount;
  else run.doorCount = (hasRelic('torn_map') && type !== 'boss' && type !== 'miniboss') ? 4 : 3;
  /* v2.5.0 방 배율에 맞춰 배경 캔버스 해상도를 키우고 다시 굽는다 (1.0x는 기존 1200×800 그대로) */
  if (bgCv) { const bw = Math.round(1200 * ROOM.S), bh = Math.round(800 * ROOM.S); if (bgCv.width !== bw || bgCv.height !== bh) { bgCv.width = bw; bgCv.height = bh; } }
  paintRoomBg(bgCv, run.floor, rm.seed, run.doorCount);
  if (guest) {
    if (typeof partyGuestEnterRoom === 'function') partyGuestEnterRoom(type, opts);   // 게스트: 호스트가 보낸 방 정보·오브젝트·문 대로
  } else {
    spawnRoomContent(type);
    if (run.depth === 1) spawnRemains();
    if (type === 'treasure') {
      rm.cleared = true;
      /* v2.5.3 — 보물방에서도 afterClear 와 동일하게 다음 방이 보스/중간보스면 단일 문을 만든다 (torn_map doorCount=4 여도 단일 문) */
      if (run.depth >= run.roomsPerFloor) run.doors = [{ type: 'boss', idx: 0, x: doorXs3()[1], sealed: false }];
      else if (run.depth + 1 === minibossDepth()) run.doors = [{ type: 'miniboss', idx: 0, x: doorXs3()[1], sealed: false }];
      else run.doors = rollDoors();
    }
  }
  closeModals(); App.modal = null;
  refreshHudWeapons(); updateHud(); renderMini();
  const flDef = FLOORS[run.floor] || FLOORS[1];
  showBanner(run.floor + '층 ' + flDef.ko + ' · ' + ROOMS[type].ko, run.floor + '-' + run.depth + ' · ' + flDef.en + ' · ' + ROOMS[type].en, type === 'boss' ? '#ff5a50' : type === 'miniboss' ? '#ff8a4a' : type === 'rift' ? '#c59bff' : flDef.tag);
  if (!guest) {
    if (type === 'camp') autoCampRest();
    else if (type === 'confession') openConfessionModal();
    else if (type === 'altar') openAltarModal();
  }
  // 출정(1-1)·방 이동 시 즉시 클라우드 저장
  if (typeof cloudEvent === 'function' && App.mode === 'run') cloudEvent('room');
  /* v2.5.0 파티 호스트 — 새 방(시드·타입·문·오브젝트)을 게스트에게 전파 */
  if (isPartyRun() && run.partyHost && !opts.silent && typeof partyHostAnnounceRoom === 'function') partyHostAnnounceRoom();
}

function spawnRoomContent(type) {
  const f = run.floor, d = run.depth;
  if (type === 'battle') {
    const n = Math.min(3 + Math.floor(d * 0.62) + (f - 1) * 2 + (Math.random() < 0.5 ? 1 : 0), f >= 4 ? 10 : 9);
    const pool = FLOOR_ENEMY_POOLS[f] || FLOOR_ENEMY_POOLS[1];
    for (let i = 0; i < n; i++) {
      let t = pickPoolType(pool);
      spawnEnemy(t, spawnPosAway(190));
    }
    // v2.0 층 전용 엘리트 1종 난입 (1~8층 고유)
    const eliteId = FLOOR_ELITES[f];
    if (eliteId && ENEMIES[eliteId] && Math.random() < Math.min(ELITE_CFG.maxChance, ELITE_CFG.baseChance + Math.max(0, f - 1) * ELITE_CFG.perFloor + (d - 1) * 0.02)) {
      spawnEnemy(eliteId, spawnPosAway(250), { elite: true });
      sfx('elite');
    }
    // v1.3 저주받은 엘리트 몹 난입 — 층이 올라갈수록 확률↑, 방당 최대 1~2마리
    const cc = cursedChanceForFloor(f);
    let cursedN = 0;
    if (cursedN < 1 && Math.random() < cc) cursedN = 1;
    if (cursedN > 0 && f >= 3 && Math.random() < cc * 0.4) cursedN = 2;
    for (let ci = 0; ci < cursedN; ci++) {
      let ct = pickPoolType(pool); if (ct === 'stalker') ct = 'cultist';
      spawnEnemy(ct, spawnPosAway(260), { cursed: true });
    }
    if (cursedN > 0) sfx('elite');
    // v2.0 층별 환경 함정 2~5개
    spawnTraps('battle');
    // ambient pickups
    if (Math.random() < 0.28) pickups.push({ kind: 'rune', x: rand(RX(110), RX(850)), y: rand(RX(200), RX(330)), r: 16, seed: rand(0, 9) });
    if (Math.random() < 0.16) pickups.push({ kind: 'heart', x: rand(RX(110), RX(850)), y: rand(RX(200), RX(330)), r: 14, seed: rand(0, 9) });
  } else if (type === 'rift') {
    const n = 4 + Math.max(0, f - 1) + (Math.random() < 0.4 ? 1 : 0);
    const pool = FLOOR_ENEMY_POOLS[f] || FLOOR_ENEMY_POOLS[1];
    for (let i = 0; i < n; i++) {
      const t = i === 0 ? (FLOOR_ELITES[f] || 'brute') : pickPoolType(pool);
      const e = spawnEnemy(t, spawnPosAway(210));
      e.elite = true; e.maxHp = Math.round(e.maxHp * 1.3); e.hp = e.maxHp; e.dmg = Math.round(e.dmg * 1.12);
    }
    objects.push({ kind: 'rift', x: ROOM.W / 2, y: RX(250), r: 30 });
  } else if (type === 'boss') {
    const b = BOSSES[f];
    spawnEnemy(b.id, { x: ROOM.W / 2, y: RX(230) });
    startFightTracking('boss', b.ko);
    setTimeout(() => sfx('bell'), 320);
  } else if (type === 'miniboss') {
    // v2.2 층 절반 지점 고정 중간보스 — 층마다 2종 중 1종 랜덤 출몰
    const ids = MINIBOSS_BY_FLOOR[f] || MINIBOSS_BY_FLOOR[1];
    const id = pick(ids); run.mbType = id;
    const mb = spawnEnemy(id, { x: ROOM.W / 2, y: RX(230) }); mb.atkCd = 1.1;
    startFightTracking('miniboss', mb.def.ko);
    setTimeout(() => sfx('bell'), 320);
  } else if (type === 'treasure') {
    objects.push({ kind: 'chest', x: RX(400), y: RX(310), r: 30, opened: false, seed: 1 });
    if (d >= 3 || Math.random() < 0.45) objects.push({ kind: 'chest', x: RX(575), y: RX(310), r: 30, opened: false, seed: 2 });
  } else if (type === 'camp') {
    objects.push({ kind: 'campfire', x: ROOM.W / 2, y: RX(320), r: 42 });
  } else if (type === 'confession') {
    objects.push({ kind: 'confession', x: ROOM.W / 2, y: RX(320), r: 42 });
  } else if (type === 'altar') {
    objects.push({ kind: 'altar', x: ROOM.W / 2, y: RX(330), r: 42 });
  }
  // v2.2 기묘 이벤트 — 비전투/탐험 방에 가끔 등장
  if (type === 'treasure' || type === 'camp' || type === 'altar' || type === 'confession') spawnRoomEvent(type);
}

/* v2.0 층별 환경 함정 배치 — 전투 방마다 2~5개, 시작 위치·다른 함정과 겹치지 않게 */
function spawnTraps(roomType) {
  const cfg = FLOOR_TRAPS[run.floor];
  if (!cfg || roomType !== 'battle') return;
  const n = Math.floor(rand(cfg.count[0], cfg.count[1] + 1));
  for (let i = 0; i < n; i++) {
    let x = ROOM.W / 2, y = RX(330), ok = false;
    for (let tries = 0; tries < 40; tries++) {
      x = rand(ROOM.F.x1 + 82, ROOM.F.x2 - 82); y = rand(ROOM.F.y1 + 118, ROOM.F.y2 - 108);
      if (Math.hypot(x - ROOM.W / 2, y - RX(505)) < RX(118)) continue;
      if (traps.some(t => Math.hypot(t.x - x, t.y - y) < t.r + cfg.r + 34)) continue;
      ok = true; break;
    }
    if (!ok) continue;
    traps.push({ id: ++uid, kind: cfg.kind, ko: cfg.ko, x, y, r: cfg.r, dmg: cfg.dmg + (run.floor - 1) * 2, col: cfg.col,
      floor: run.floor, cycle: cfg.cycle, warn: cfg.warn, activeDur: cfg.active, fear: cfg.fear || 0, pull: cfg.pull || 0,
      t: rand(0, cfg.cycle), state: 'idle', k: 0, hitDone: false, seed: rand(0, 9) });
  }
}
function spawnRemains() {
  if (!save.remains || !save.remains.length) return;
  const idx = save.remains.findIndex(r => r.floor === run.floor);
  if (idx < 0) return;
  const r = save.remains[idx];
  pickups.push({ kind: 'remains', x: RX(220), y: RX(300), r: 34, seed: 3, coins: r.coins, remainIdx: idx });
}

function spawnEnemy(type, pos, opts) {
  const def = ENEMIES[type];
  const f = run.floor, d = run.depth;
  /* v2.3.4 1·2층 난이도 상향 — 보스·중간보스 제외, 입문 구간 몹 체력 +27% · 공격력 +2.5 (3층 이후 기존 밸런스 유지) */
  const early = (typeof EARLY_FLOOR_BOOST !== 'undefined' && f <= EARLY_FLOOR_BOOST.maxFloor && !def.boss && !def.miniboss) ? EARLY_FLOOR_BOOST : null;
  const hpMul = (def.boss || def.miniboss) ? 1 : (1 + (f - 1) * 0.55 + (d - 1) * 0.05) * (early ? early.hpMul : 1);
  const dmgMul = (def.boss || def.miniboss) ? 1 : (1 + (f - 1) * 0.3 + (d - 1) * 0.02);
  /* v2.5.0 파티 인원별 몹 체력 배율 — 1인 1.0 / 2인 1.8 / 3인 2.5 / 4인 3.2 (일반·엘리트·중간보스·보스 전부) */
  const pMul = partyHpMul();
  const e = {
    uid: ++uid, type, def, x: pos.x, y: pos.y, r: def.r, hp: Math.round(def.hp * hpMul * pMul), maxHp: Math.round(def.hp * hpMul * pMul), partyMul: pMul,
    dmg: def.dmg * dmgMul + (early ? early.dmgAdd : 0), spd: def.spd, atkCd: rand(0.4, 1.2), atkAnim: 0, face: 1, seed: rand(0, 9), moving: false,
    p2: false, p2T: 0, p2Msg: null,
    elite: !!def.elite, boss: !!def.boss, miniboss: !!def.miniboss, hitFlash: 0, kbx: 0, kby: 0, slow: 0, poison: 0, poisonT: 0, burn: 0, burnT: 0, burnAcc: 0, burnFx: 0, root: 0, stun: 0, weak: 0, marked: 0,
    bleed: 0, bleedT: 0, bleedAcc: 0, confuse: 0, leeches: [],
    dead: false, patternT: rand(1.5, 3), pattern: 0, chargeT: 0, chargeDir: { x: 0, y: 0 }, summonDone: false, spawnT: 0.4
  };
  if (opts && opts.elite) e.elite = true;
  if (opts && opts.cursed) applyCursedElite(e);
  enemies.push(e); return e;
}
/* ---------------- v1.3 저주받은 엘리트(중간보스급) ---------------- */
const CURSED_PREFIX = ['저주받은', '피에 굶주린', '썩어가는', '심연에 물든'];
const CURSED_CFG = { rMul: 1.35, hpMul: 2.6, dmgMul: 1.35, spdMul: 1.08, coinMul: 3.2, weaponDrop: 0.75, relicDrop: 0.55, minFloorChance: 0.18, perFloor: 0.12, maxChance: 0.55 };
function cursedChanceForFloor(f) { return Math.min(CURSED_CFG.maxChance, CURSED_CFG.minFloorChance + (Math.max(1, f) - 1) * CURSED_CFG.perFloor); }
function pickPoolType(pool) { let r = Math.random(), acc = 0; for (const [tid, wgt] of pool) { acc += wgt; if (r <= acc) return tid; } return pool[0][0]; }
function applyCursedElite(e) {
  e.cursed = true; e.elite = true;
  e.prefix = pick(CURSED_PREFIX);
  e.name = `[${e.prefix}] ${e.def.ko}`;
  e.r = Math.round(e.r * CURSED_CFG.rMul);
  e.maxHp = Math.round(e.maxHp * CURSED_CFG.hpMul); e.hp = e.maxHp;
  e.dmg = Math.round(e.dmg * CURSED_CFG.dmgMul * 10) / 10;
  e.spd = Math.round(e.spd * CURSED_CFG.spdMul);
  e.cursedKind = e.def.kind === 'ranged' ? 'fan' : (Math.random() < 0.5 ? 'dash' : 'fan');
  e.specialT = rand(1.8, 3.2); e.fanT = 0;
  return e;
}
function aliveEnemies() { return enemies.filter(e => !e.dead); }

/* ---------------- Player helpers ---------------- */
function resist() {
  const s = Math.min(0.55, player.stats.SANITY * 0.06 + run.upg.SANITY * 0.02 + (player.buffs.overcome > 0 ? 0.3 : 0));
  return s;
}
function hasRelic(id) { return player && player.relics.indexOf(id) >= 0; }
/* ---------------- v1.3 유물 시너지 (특정 유물 2종 보유 시 자동 발동) ---------------- */
/* v2.4.0 시너지 판정 — 유물 조합 + 장비 조건(특정 무기 1종 장착 / 저주 무기 1개↑ / 3슬롯 가득) 지원 */
function synergyActive(s) {
  if (!s || !player) return false;
  if (!s.relics.every(id => player.relics.indexOf(id) >= 0)) return false;
  if (s.weapons && s.weapons.length) {
    if (!(player.weapons || []).some(w => w && s.weapons.indexOf(w.type) >= 0)) return false;
  }
  if (s.curseWeapon) {
    if (!(player.weapons || []).some(w => w && w.curse)) return false;
  }
  if (s.minWeapons) {
    if ((player.weapons || []).filter(Boolean).length < s.minWeapons) return false;
  }
  return true;
}
function activeSynergies() { if (!player) return []; return SYNERGIES.filter(synergyActive); }
function hasSynergy(id) { if (!player) return false; return synergyActive(SYNERGY_MAP[id]); }
function synergyReqText(s) {
  if (!s) return '';
  let t = s.relics.map(id => (RELIC_MAP[id] || {}).ko || id).join(' + ');
  if (s.weapons && s.weapons.length) t += ' + ' + s.weapons.map(id => (WTYPES[id] || {}).ko || id).join('/') + ' 중 1종 장착';
  if (s.curseWeapon) t += ' + 저주 무기 1개 이상 장착';
  if (s.minWeapons) t += ' + 무기 ' + s.minWeapons + '슬롯 가득 장착';
  return t;
}
function candleMul() { let m = hasRelic('candle') ? HEAL_CFG.candleMul : 1; if (hasSynergy('silent_sanctuary')) m *= 1.15; return m; }
function syncSynergies(silent) {
  // 보유 유물 조합으로 발동한 시너지를 save.synergies에 영구 기록 + 발동 알림
  if (!run || !player) return [];
  if (!Array.isArray(save.synergies)) save.synergies = [];
  /* v2.4.0 혈압 과부하 — 시너지 발동 시 최대 HP +15 추가 (판당 1회) */
  if (hasSynergy('blood_pressure') && !player.synBloodPressureApplied) {
    player.synBloodPressureApplied = true; player.maxHp += 15; healPlayer(15);
    if (!silent) addText(player.x, player.y - 90, '혈압 과부하 · 최대 HP +15', '#ff8a8a', false);
  }
  const fired = [];
  for (const s of activeSynergies()) {
    if (save.synergies.indexOf(s.id) < 0) {
      save.synergies.push(s.id); fired.push(s.id);
      if (run.newSynergies) run.newSynergies.push(s.id);
      if (!silent) {
        toast(`${s.icon || '✦'} 시너지 발동 — ${s.ko}: ${s.desc}`, 'violet');
        fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.7, r0: 16, r1: 150, col: '#c59bff' });
        addText(player.x, player.y - 96, '시너지 · ' + s.ko, '#e0c8ff', true);
        sfx('relic');
      }
    }
  }
  if (fired.length) persist();
  return fired;
}
/* ---------------- v1.3 공포·광기 · 회복 밸런스 설정 ---------------- */
const MAD_CFG = {
  curseAttack: 0.5,      // 저주 무기 '광기 각인' — 공격마다
  killStreak: 0.5,       // 연속 처치 1마리 추가당
  killStreakCap: 2.0,    // 연속 처치 1회 최대 상승
  guillotineKill: 2,     // 단두대 처형 처치당
  coinHurt: 1,           // 저주받은 동전 — 피격마다
  tarotFear: 2,          // 피의 타로 '공포' 카드
  frenzyDur: 14, collapseDur: 10,
  grace: 6               // 광폭/무너짐 종료 후 안정 유예(초) — 광기 축적 차단
};
const FEAR_DUR = 12, PANIC_DUR = 14;
const HEAL_CFG = {
  heartPct: 0.15,        // 심장 플라스크(물약) — 최대 HP의 15% (기존 28%)
  campPct: 0.12,         // 캠프 휴식 — 최대 HP의 12% (기존 25%)
  candleMul: 1.35,       // 성스러운 양초 배율
  chaliceKills: 10, chaliceHeal: 2,   // 핏빛 성배 — 10처치당 HP 2 (기존 8처치당 3)
  guillotineKill: 2,     // 단두대 처형 처치 회복 (기존 4)
  confessionPurifyPct: 0.08,          // v2.1.3 피의 고해소 1번 [광기를 씻어낸다] — 최대 HP의 8% 회복 (양초·침묵의 성소 보정은 candleMul)
  confessionBloodHpPct: 0.10,         // v2.1.3 피의 고해소 2번 [피의 대가로 치환] — 최대 HP의 10% 희생 (최소 1 HP)
  confessionBloodFear: 10,            // v2.1.3 피의 고해소 2번 — 공포 +10%
  shroudRevivePct: 0.30, // 부러진 수의 부활 HP (기존 40%)
  sealMaxHp: 12, sealHeal: 12          // 살점 인장 최대 HP (기존 18)
};
function fearBuffActive() { return !!(player && (player.buffs.panic > 0 || player.buffs.overcome > 0)); }
function madnessLocked() { return !!(player && (player.buffs.frenzy > 0 || player.buffs.collapse > 0 || (player.madGrace || 0) > 0)); }
function addFear(v) {
  if (App.mode !== 'run' || !player) return;
  // 공황·극복 지속 중에는 공포가 다시 차오르지 않는다
  if (fearBuffActive()) return;
  if (!(v > 0)) return;
  if (hasBlessing('third_eye')) v *= (1 - Math.min(0.6, 0.18 * blessLv('third_eye')));   // v2.4 제3의 눈 — 중첩 배율
  if (activeCurse() === 'terror') v *= 1.2;  // v2.2 공포의 속삭임 저주 — 공포 상승량 +20%
  const lock = player.fearLock;
  player.fear = clamp(player.fear + v, 0, 100);
  if (!lock && player.fear >= 100) { player.fear = 100; triggerFearThreshold(); }
  if (player.fear < 70) player.fearLock = false;
}
function addMadness(v) {
  if (App.mode !== 'run' || !player) return;
  // 광폭·무너짐 지속 중과 안정 유예 중에는 광기가 다시 차오르지 않는다
  if (madnessLocked()) return;
  if (!(v > 0)) return;
  if (hasBlessing('third_eye')) v *= (1 - Math.min(0.6, 0.18 * blessLv('third_eye')));   // v2.4 제3의 눈 — 중첩 배율
  if (player.fearLock || player.madLock) { player.madness = clamp(player.madness + v, 0, 99); return; }
  player.madness = clamp(player.madness + v, 0, 100);
  if (player.madness >= 100) { player.madness = 100; resolveMadness(); return; }
  if (player.madness < 70) player.madLock = false;
}
function triggerFearThreshold() {
  /* v2.1 공포 100% — 광기와 똑같이 골드로 해결 불가, 도달 순간 즉시 0% 초기화 + 75% 공황 / 25% 극복 자동 발동 */
  if (player.fearLock) return;
  resolveFear();
}
function endFearState(kind) {
  // 공황/극복 종료 — 공포 0% 유지 + 잠금 해제
  player.fear = 0; player.fearLock = false;
  if (kind) toast(kind === 'overcome' ? '극복의 여운이 가라앉았다' : '공황에서 벗어났다', kind === 'overcome' ? 'gold' : 'violet');
  updateHud();
}
function endMadnessState(kind) {
  // 광폭/무너짐 종료 — 광기 0% 확실히 초기화 + 안정 유예(추가 축적 차단)
  player.madness = 0; player.madLock = false; player.madGrace = MAD_CFG.grace;
  toast(kind === 'frenzy' ? '광폭이 가라앉았다 — 광기 0% · 안정' : '무너짐에서 벗어났다 — 광기 0% · 안정', kind === 'frenzy' ? 'red' : 'violet');
  updateHud();
}
function resolveFear() {
  player.fearLock = true;
  const overcomeChance = Math.min(0.85, 0.25 + player.stats.SANITY * 0.02 + (hasRelic('emblem') ? 0.15 : 0) + (hasBlessing('third_eye') ? 0.12 * blessLv('third_eye') : 0));
  const roll = Math.random();
  player.fear = 0; // 임계점 발동 순간 즉시 0% 초기화
  sfx('fear');
  if (roll < overcomeChance) {
    player.buffs.overcome = FEAR_DUR; player.torch = Math.min(100, player.torch + 40);
    run.fearBranches.push('overcome');
    showBanner('극 복', 'OVERCOME — 공포를 삼켰다. 잠시 모든 것이 강해진다', '#ffe08a');
    fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.8, r0: 20, r1: 220, col: '#ffe08a' });
  } else {
    player.buffs.panic = PANIC_DUR;
    run.fearBranches.push('panic');
    showBanner('공 황', 'PANIC — 시야가 좁아지고 손이 떨린다', '#c3a8ff');
  }
  updateHud();
}
function resolveMadness() {
  player.madLock = true;
  player.madness = 0; // 임계점(100%) 발동 순간 즉시 0% 초기화
  sfx('madness');
  /* v2.1 광기 임계점 기본 확률 50:50 (광폭 50% / 무너짐 50%) — 정신(SANITY) 스탯이 높을수록 무너짐 확률이 내려간다 */
  const collapseChance = Math.max(0.1, 0.50 - player.stats.SANITY * 0.015 - (hasBlessing('third_eye') ? 0.10 * blessLv('third_eye') : 0));
  if (Math.random() < collapseChance) {
    player.buffs.collapse = MAD_CFG.collapseDur;
    sfx('collapse');
    const dmg = Math.round(player.maxHp * 0.12);
    player.hp = Math.max(1, player.hp - dmg);
    run.madBranches.push('collapse');
    showBanner('무 너 짐', 'COLLAPSE — 광기가 몸을 갉아먹었다', '#c9c9c9');
  } else {
    player.buffs.frenzy = MAD_CFG.frenzyDur + (hasSynergy('mad_vow') ? 1.5 : 0) + (hasBlessing('third_eye') ? 3 * blessLv('third_eye') : 0) + (hasSynergy('crimson_banquet') ? 2 : 0);
    sfx('frenzy');
    run.madBranches.push('frenzy');
    showBanner('광 폭', 'FRENZY — 폭발적인 힘, 대신 살이 찢긴다', '#ff5a4a');
    App.shake = 12;
  }
  updateHud();
}
function healPlayer(n) {
  const before = player.hp; player.hp = Math.min(player.maxHp, player.hp + n);
  if (player.hp > before) addText(player.x, player.y - 74, '+' + Math.round(player.hp - before), '#7dff9a', false);
}
function addText(x, y, txt, col, big) { texts.push({ x, y, txt: String(txt), col: col || '#fff', big: !!big, t: 0, dur: 0.9, vy: -36 - Math.random() * 14 }); }

/* ---------------- VFX particles (blood / sparks / smoke / debris / embers) ---------------- */
function spawnParticle(o) {
  parts.push(Object.assign({ x: 0, y: 0, vx: 0, vy: 0, g: 0, t: 0, dur: 0.5, size: 3, col: '#c2282f', col2: '#4a0a10', kind: 'blood', rot: rand(0, TAU), spin: rand(-9, 9), drag: 2.4 }, o));
  if (parts.length > 420) parts.splice(0, parts.length - 420);
}
function bloodBurst(x, y, n, ang, col, power) {
  col = col || '#c2282f'; power = power || 1;
  for (let i = 0; i < n; i++) {
    const a = (ang != null ? ang + rand(-0.85, 0.85) : rand(0, TAU));
    const sp = rand(70, 230) * power;
    spawnParticle({ x: x + rand(-6, 6), y: y + rand(-7, 7), vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - rand(30, 110) * power, g: 520, dur: rand(0.32, 0.62), size: rand(1.8, 4.2) * (power > 1.1 ? 1.25 : 1), col, col2: '#3a080e', kind: 'blood' });
  }
  // dark ink splat drops
  for (let i = 0; i < Math.max(1, Math.round(n / 4)); i++) {
    const a = ang != null ? ang + rand(-1, 1) : rand(0, TAU);
    spawnParticle({ x, y, vx: Math.cos(a) * rand(40, 110) * power, vy: Math.sin(a) * rand(40, 110) * power - 40, g: 420, dur: rand(0.4, 0.7), size: rand(5, 10), col: '#8c0e16', col2: '#2a0508', kind: 'splat' });
  }
}
function sparks(x, y, n, col, ang, spread, power) {
  col = col || '#ffd76b'; power = power || 1;
  for (let i = 0; i < n; i++) {
    const a = (ang != null ? ang + rand(-(spread || 0.7), spread || 0.7) : rand(0, TAU));
    const sp = rand(140, 420) * power;
    spawnParticle({ x: x + rand(-4, 4), y: y + rand(-4, 4), vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, g: 140, dur: rand(0.16, 0.34), size: rand(1.4, 2.6), col, col2: '#fff6d8', kind: 'spark', drag: 3.2 });
  }
}
function smokePuff(x, y, n, col, size) {
  for (let i = 0; i < n; i++) {
    spawnParticle({ x: x + rand(-10, 10), y: y + rand(-10, 6), vx: rand(-36, 36), vy: rand(-52, -10), g: -18, dur: rand(0.45, 0.9), size: (size || 12) * rand(0.7, 1.3), col: col || '#3a3238', col2: '#141014', kind: 'smoke', drag: 1.8 });
  }
}
/* 고딕 먹선 먼지 구름(구르기 시작·착지·발걸음·근접 디딤) */
function dustPuff(x, y, n, o) {
  o = o || {};
  for (let i = 0; i < (n || 3); i++) {
    const a = o.ang != null ? o.ang + rand(-0.95, 0.95) : rand(0, TAU), sp = rand(22, 86) * (o.power || 1);
    spawnParticle({ x: x + rand(-6, 6), y: y + rand(-3, 3), vx: Math.cos(a) * sp, vy: Math.sin(a) * sp * 0.55 - rand(8, 30), g: -22, dur: rand(0.34, 0.58), size: (o.size || 9) * rand(0.72, 1.3), col: o.col || '#6e605a', col2: o.col2 || '#241c20', kind: 'dust', drag: 2.6 });
  }
}
/* 탄피 이탈 */
function shellEject(x, y, aim) {
  const side = Math.random() < 0.5 ? 1 : -1;
  const a = aim + side * 1.75 + rand(-0.35, 0.35);
  spawnParticle({ x, y, vx: Math.cos(a) * rand(95, 165), vy: Math.sin(a) * rand(95, 165) - rand(60, 120), g: 700, dur: rand(0.55, 0.85), size: 3.1, col: '#e6b84c', col2: '#8a6a1c', kind: 'shell', drag: 0.5 });
}
function embers(x, y, n, col, spread) {
  for (let i = 0; i < n; i++) {
    spawnParticle({ x: x + rand(-(spread || 20), spread || 20), y: y + rand(-10, 10), vx: rand(-30, 30), vy: rand(-90, -30), g: -30, dur: rand(0.35, 0.8), size: rand(1.4, 3), col: col || '#ffb14a', col2: '#fff2c4', kind: 'ember', drag: 1.2 });
  }
}
function updateParts(dt) {
  for (let i = parts.length - 1; i >= 0; i--) {
    const p = parts[i]; p.t += dt;
    if (p.t >= p.dur) { parts.splice(i, 1); continue; }
    p.vy += p.g * dt;
    const dg = Math.pow(0.06, dt * (p.drag || 2));
    p.vx *= dg; p.vy *= dg;
    p.x += p.vx * dt; p.y += p.vy * dt; p.rot += p.spin * dt;
  }
}
function drawParticle(c, p) {
  const k = clamp(p.t / p.dur, 0, 1);
  c.save(); c.translate(p.x, p.y);
  if (p.kind === 'blood') {
    const ang = Math.atan2(p.vy, p.vx);
    c.rotate(ang); c.globalAlpha = k > 0.72 ? (1 - k) / 0.28 : 1;
    const len = p.size * 2.1 * (1 - k * 0.35), wid = p.size * (1 - k * 0.3);
    c.beginPath(); c.moveTo(-len, 0); c.quadraticCurveTo(0, -wid * 1.5, len, 0); c.quadraticCurveTo(0, wid * 1.5, -len, 0); c.closePath();
    c.fillStyle = p.col; c.fill(); _ink(c, 1.5); c.stroke();
    c.fillStyle = 'rgba(255,220,210,0.5)'; c.beginPath(); c.ellipse(len * 0.15, -wid * 0.35, len * 0.35, wid * 0.22, 0, 0, TAU); c.fill();
  } else if (p.kind === 'splat') {
    c.globalAlpha = (1 - k) * 0.85; c.rotate(p.rot);
    const s = p.size * (0.6 + k * 0.8);
    c.beginPath(); c.moveTo(-s, 0); c.quadraticCurveTo(-s * 0.2, -s * 0.9, s, -s * 0.2); c.quadraticCurveTo(s * 0.4, s * 0.8, -s, 0); c.closePath();
    c.fillStyle = p.col; c.fill(); _ink(c, 1.8); c.stroke();
  } else if (p.kind === 'spark') {
    const ang = Math.atan2(p.vy, p.vx); c.rotate(ang); c.globalAlpha = 1 - k;
    const len = p.size * 4.5 * (1 - k * 0.3);
    c.save(); _glow(c, p.col, 8);
    c.strokeStyle = '#0a0709'; c.lineWidth = 4.2; c.lineCap = 'round'; c.beginPath(); c.moveTo(-len, 0); c.lineTo(len * 0.5, 0); c.stroke();
    c.strokeStyle = p.col; c.lineWidth = 2.2; c.beginPath(); c.moveTo(-len, 0); c.lineTo(len * 0.5, 0); c.stroke();
    c.strokeStyle = '#fff8e0'; c.lineWidth = 0.9; c.beginPath(); c.moveTo(-len * 0.5, 0); c.lineTo(len * 0.4, 0); c.stroke();
    c.restore();
  } else if (p.kind === 'smoke') {
    const s = p.size * (0.8 + k * 1.3); c.globalAlpha = (1 - k) * 0.5;
    const g = c.createRadialGradient(0, 0, 1, 0, 0, s); g.addColorStop(0, p.col); g.addColorStop(1, p.col2 + '00');
    c.fillStyle = g; c.beginPath(); c.arc(0, 0, s, 0, TAU); c.fill();
  } else if (p.kind === 'dust') {
    // gothic ink-outlined dust cloud puff (구르기·발걸음·디딤)
    const s = p.size * (0.55 + k * 1.35); c.globalAlpha = (1 - k) * (1 - k) * 0.9;
    c.beginPath(); c.arc(0, 0, s, 0, TAU); c.fillStyle = p.col; c.fill();
    c.strokeStyle = 'rgba(10,7,9,' + (0.8 * (1 - k)).toFixed(3) + ')'; c.lineWidth = Math.max(1.1, 2.4 * (1 - k)); c.stroke();
    c.globalAlpha = (1 - k) * 0.55; c.fillStyle = p.col2; c.beginPath(); c.arc(s * 0.24, s * 0.22, s * 0.62, 0, TAU); c.fill();
    c.globalAlpha = (1 - k) * 0.4; c.fillStyle = '#d9c8b8'; c.beginPath(); c.arc(-s * 0.3, -s * 0.34, s * 0.34, 0, TAU); c.fill();
  } else if (p.kind === 'shell') {
    c.globalAlpha = k > 0.8 ? (1 - k) / 0.2 : 1; c.rotate(p.rot);
    c.fillStyle = p.col; c.strokeStyle = '#0a0709'; c.lineWidth = 1.4;
    c.beginPath(); c.roundRect(-p.size * 1.6, -p.size * 0.7, p.size * 3.2, p.size * 1.4, p.size * 0.5); c.fill(); c.stroke();
    c.fillStyle = '#fff2c4'; c.fillRect(-p.size * 1.2, -p.size * 0.45, p.size * 0.9, p.size * 0.5);
  } else if (p.kind === 'ember') {
    c.globalAlpha = 1 - k * k; c.save(); _glow(c, p.col, 10);
    c.fillStyle = p.col; c.beginPath(); c.arc(0, 0, p.size * (1 - k * 0.5), 0, TAU); c.fill();
    c.fillStyle = p.col2; c.beginPath(); c.arc(0, 0, p.size * 0.45 * (1 - k * 0.5), 0, TAU); c.fill(); c.restore();
  } else if (p.kind === 'ash') {
    // v2.0 층별 핏빛 재·금빛 재 — 흔날리는 잿조각
    c.globalAlpha = (k < 0.15 ? k / 0.15 : 1 - (k - 0.15) / 0.85) * 0.85; c.rotate(p.rot + k * 3.2);
    const s = p.size * (1 - k * 0.25); c.fillStyle = p.col;
    c.beginPath(); c.ellipse(0, 0, s * 1.7, s * 0.62, 0, 0, TAU); c.fill();
    c.strokeStyle = 'rgba(10,7,9,0.75)'; c.lineWidth = 1; c.stroke();
  } else if (p.kind === 'mote') {
    // v2.0 1층 납골당 먼지 티끌
    c.globalAlpha = Math.sin(k * Math.PI) * 0.55; c.fillStyle = p.col; c.beginPath(); c.arc(0, 0, p.size, 0, TAU); c.fill();
  } else if (p.kind === 'ripple') {
    // v2.0 5층 침수 감옥·2층 하수구 물결/산성 잔물결
    c.globalAlpha = (1 - k) * 0.7; c.strokeStyle = p.col; c.lineWidth = 1.8;
    c.beginPath(); c.ellipse(0, 0, p.size * (0.4 + k * 1.4), p.size * (0.24 + k * 0.84), 0, 0, TAU); c.stroke();
    c.globalAlpha = (1 - k) * 0.4; c.strokeStyle = p.col2; c.lineWidth = 2.4;
    c.beginPath(); c.ellipse(0, 0, p.size * (0.25 + k * 0.9), p.size * (0.15 + k * 0.55), 0, 0, TAU); c.stroke();
  }
  c.restore();
}
function particleColorFor(e) {
  if (!e || !e.type) return '#c2282f';
  if (e.type === 'skeleton' || e.type === 'brute') return '#cfc5aa';
  if (e.type === 'ghoul') return '#7a8a66';
  if (e.type === 'boss_flesh') return '#9bc04a';
  if (e.type === 'boss_eye') return '#9a5cff';
  if (e.type === 'boss_void') return '#e6b84c';
  if (e.type === 'cultist' || e.type === 'stalker') return '#a02a52';
  return '#c2282f';
}

/* ============================================================
   v1.2 GEOMETRY — 타격 판정 도형 (이펙트와 1:1 공유하는 단일 진실)
   ============================================================ */
function enemyHit(e) { return { x: e.x, y: e.y - e.r * 0.55, r: e.r }; }
function sectorHitsCircle(ox, oy, aim, range, arc, cx, cy, cr) {
  const dx = cx - ox, dy = cy - oy, d = Math.hypot(dx, dy);
  if (d > range + cr) return false;
  if (d <= cr) return true;
  const A = arc / 2;
  const da = Math.abs(angDiff(Math.atan2(dy, dx), aim));
  if (da <= A) return true;
  for (let s = -1; s <= 1; s += 2) {
    const ea = aim + s * A, ex = Math.cos(ea), ey = Math.sin(ea);
    const t = clamp(dx * ex + dy * ey, 0, range);
    if (Math.hypot(ex * t - dx, ey * t - dy) <= cr) return true;
  }
  return false;
}
function projHitsCircle(p, cx, cy, cr) {
  const sh = PROJ_SHAPE[p.type] || { k: 'circle', r: p.r || 7 };
  if (sh.k === 'circle') return Math.hypot(cx - p.x, cy - p.y) < (p.r || sh.r) + cr;   // v2.4: 확장 탄(horn_cannon)은 진행 중 p.r 갱신
  const ca = Math.cos(p.ang), sa = Math.sin(p.ang);
  const rx = cx - p.x, ry = cy - p.y;
  const lx = rx * ca + ry * sa, ly = -rx * sa + ry * ca;
  const qx = clamp(lx, -sh.back, sh.fwd), qy = clamp(ly, -sh.hw, sh.hw);
  return Math.hypot(lx - qx, ly - qy) < cr;
}
/* ---- 무기별 참격 섹터 스프라이트(먹선 브러시 재매핑, 판정 섹터와 동일 외곽) ---- */
const SLASH_PALS = {
  blood:   [[10, 7, 9], [54, 10, 14], [138, 20, 24], [214, 58, 50]],
  cleaver: [[9, 7, 6], [48, 20, 14], [112, 46, 28], [178, 112, 76]],
  axe:     [[8, 6, 8], [44, 12, 14], [118, 26, 24], [196, 74, 52]],
  steel:   [[9, 10, 12], [48, 54, 62], [104, 114, 126], [196, 206, 216]],
  bone:    [[10, 9, 8], [56, 52, 46], [128, 120, 106], [222, 212, 188]],
  iron:    [[8, 8, 9], [40, 42, 46], [92, 98, 106], [162, 170, 178]],
  blunt:   [[11, 8, 7], [44, 32, 22], [94, 68, 44], [164, 126, 84]],
  /* v2.5.4 저주 재단사 Q — 청빙 초승달 궤적 */
  frost:   [[8, 12, 18], [22, 66, 100], [72, 158, 212], [190, 240, 255]],
  /* v2.5.9 탐욕의 황금 대저울 — 탐욕 황금 초승달 궤적 */
  gold:    [[20, 13, 5], [92, 62, 12], [196, 148, 34], [255, 232, 150]],
  /* v2.6.4 달궈진 쐐기 망치 — 붉게 달궈진 쇳가루·불티 내려찍기 팔레트 */
  ember:   [[16, 6, 4], [86, 20, 8], [196, 66, 18], [255, 206, 96]],
  /* v2.6.4 성당 대분침 — 황동 시계바늘 초승달 궤적 */
  brass:   [[12, 10, 4], [60, 48, 16], [150, 118, 42], [246, 222, 130]]
};
const SLASH_STYLE = {
  greatsword: { pal: 'blood',   crescent: 1 },
  cleaver:    { pal: 'cleaver', crescent: 1, drops: 5 },
  axe:        { pal: 'axe',     crescent: 1 },
  twin:       { pal: 'steel',   crescent: 1, cross: 'bone' },
  rapier:     { pal: 'steel',   crescent: 1, needle: 1 },
  whip:       { pal: 'iron',    crescent: 1, chain: 1 },
  halberd:    { pal: 'steel',   crescent: 1, sheen: 1 },
  /* v2.4.0 신규 검기 스타일 */
  chainsaw:   { pal: 'iron',    crescent: 1 },
  jester:     { pal: 'blood',   crescent: 1, drops: 6 },
  katana:     { pal: 'blood',   crescent: 1, sheen: 1 },
  /* v2.5.4 고딕 대가위 전용 X자 가위질 궤적 — 강철(백금) 빗살 호 + 핏방울 · Q 청·홍 초승달 스타일 */
  shears:     { pal: 'steel',   crescent: 1, drops: 3 },
  shears_ice: { pal: 'frost',   crescent: 1, drops: 2 },
  shears_blood: { pal: 'blood', crescent: 1, drops: 4 },
  /* v2.5.6 신규 무기 2종 전용 검기 스타일 */
  lance:      { pal: 'blood',   crescent: 1, needle: 1, sheen: 1, drops: 2 },
  moonhalberd:{ pal: 'steel',   crescent: 1, sheen: 1, drops: 4 },
  /* v2.5.9 탐욕의 황금 대저울 전용 검기 — 황금 초승달 호 + 금화 방울 */
  scales:     { pal: 'gold',    crescent: 1, sheen: 1, drops: 4 },
  /* v2.6.2 서약의 강철검 — 마법·오라 없는 순수 백철/은빛 강철 검선 */
  oath:       { pal: 'steel',   crescent: 1, sheen: 1, drops: 2 },
  /* v2.6.4 달궈진 쐐기 망치 — 붉은 쇳가루 불티 충격파(둔기 내려찍기·균열) · 성당 대분침 — 황동 시계바늘 초승달 찌르기 선 */
  forge:      { pal: 'ember',   passes: 1, rIn: 0.07, slam: 1, cracks: 1 },
  clock:      { pal: 'brass',   crescent: 1, needle: 1, sheen: 1 },
  /* v2.5.9 흑요석 파쇄 망치 전용 내려찍기 — 핏빛 균열 충격파 */
  maul:       { pal: 'blood',   passes: 1, rIn: 0.07, slam: 1, cracks: 1 },
  blunt:      { pal: 'blunt',   passes: 1, rIn: 0.07, slam: 1, cracks: 1 }
};
const _slashCache = {};
let _brushProf = null;
function _brushProfile() {
  if (_brushProf) return _brushProf;
  const img = GFX.fx_brush_slash; if (!img || !img.width) return null;
  const w = img.width, h = img.height, cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const c = cv.getContext('2d'); c.drawImage(img, 0, 0);
  let dat; try { dat = c.getImageData(0, 0, w, h).data; } catch (e) { return null; }
  const sx = w / 679, sy = h / 520, cx = 326 * sx, cy = 260 * sy;
  const PHI = 135 * Math.PI / 180, NB = 64, rmin = new Array(NB).fill(1e9), rmax = new Array(NB).fill(0);
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (dat[(y * w + x) * 4 + 3] < 46) continue;
      const dx = x - cx, dy = y - cy, r = Math.hypot(dx, dy);
      if (r > 392 * Math.max(sx, sy)) continue;
      const an = Math.atan2(dy, dx); if (an < -PHI || an > PHI) continue;
      const bi = Math.min(NB - 1, Math.floor((an + PHI) / (2 * PHI) * NB));
      if (r < rmin[bi]) rmin[bi] = r; if (r > rmax[bi]) rmax[bi] = r;
    }
  }
  for (let i = 0; i < NB; i++) { if (rmin[i] > 1e8) rmin[i] = 90 * sx; if (rmax[i] < 1) rmax[i] = 350 * sx; }
  _brushProf = { w, h, dat, cx, cy, PHI, NB, rmin, rmax };
  return _brushProf;
}
/* 결정론적 1D 밸류 노이즈 — 붓결·빗살 결 */
function _fhash(i) { const v = Math.sin(i * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); }
function _fnoise(x) { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return _fhash(i) * (1 - u) + _fhash(i + 1) * u; }
/* 초승달 검기 호 두께(정규화) — t=-1(휘두름 시작) → +1(끝). 중앙이 가장 두껍고 양끝은 뾰족하게, 앞쪽(+t)이 조금 더 묵직 */
function slashBandW(t, Wmax) {
  const base = Math.pow(Math.max(0, 1 - t * t), 0.55);
  const lead = 0.74 + 0.26 * clamp((t + 0.85) / 1.5, 0, 1);
  const tear = 0.52 * _fnoise(t * 6.7 + 1.3) + 0.48 * _fnoise(t * 17.3 + 4.2);
  return 0.022 + Wmax * base * lead * (0.82 + 0.18 * tear);
}
function slashSpriteFor(style, arc) {
  const key = style + '|' + (+arc).toFixed(3);
  if (_slashCache[key]) return _slashCache[key];
  const st = SLASH_STYLE[style] || SLASH_STYLE.greatsword, prof = _brushProfile();
  const A = Math.max(0.05, arc / 2), Rp = 192, PAD = 2;
  const halfH = Math.max(4, Math.ceil(Rp * Math.sin(Math.min(A, Math.PI / 2))) + PAD);
  const w = Rp + PAD * 2, h = halfH * 2, ox = PAD, oy = halfH;
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const c2 = cv.getContext('2d'); const out = c2.createImageData(w, h), od = out.data;
  if (!prof) { _slashCache[key] = { canvas: cv, w, h, ox, oy, Rp, arc, style, fallback: true }; return _slashCache[key]; }
  const pal = SLASH_PALS[st.pal] || SLASH_PALS.blood, pal2 = SLASH_PALS[st.cross || st.pal] || pal;
  const src = prof.dat, SW = prof.w, SH = prof.h;
  const ramp = (p, u) => {
    let a, b, t;
    if (u < 0.34) { a = p[0]; b = p[1]; t = u / 0.34; }
    else if (u < 0.7) { a = p[1]; b = p[2]; t = (u - 0.34) / 0.36; }
    else { a = p[2]; b = p[3]; t = (u - 0.7) / 0.3; }
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  };
  const samp = (sx, sy, res) => {
    if (sx < 0 || sy < 0 || sx >= SW - 1 || sy >= SH - 1) { res[3] = 0; return res; }
    const x0 = sx | 0, y0 = sy | 0, fx = sx - x0, fy = sy - y0, i00 = (y0 * SW + x0) * 4, i10 = i00 + 4, i01 = i00 + SW * 4, i11 = i01 + 4;
    for (let k = 0; k < 4; k++) {
      const top = src[i00 + k] * (1 - fx) + src[i10 + k] * fx, bot = src[i01 + k] * (1 - fx) + src[i11 + k] * fx;
      res[k] = top * (1 - fy) + bot * fy;
    }
    return res;
  };
  /* 원본 브러시(fx_brush_slash) 텍스처를 (각도 t, 두께 u) 좌표로 4탭 샘플 → 팔레트 램프 색 평균 + 원본 알파/휘도 */
  const brushAt = (t, u, palUse) => {
    const ph = t * prof.PHI;
    const bi = clamp(Math.floor((ph + prof.PHI) / (2 * prof.PHI) * prof.NB), 0, prof.NB - 1);
    const rs = prof.rmin[bi] + (prof.rmax[bi] - prof.rmin[bi]) * clamp(u, 0, 1);
    const sx = prof.cx + Math.cos(ph) * rs, sy = prof.cy + Math.sin(ph) * rs;
    let r = 0, g = 0, b = 0, a = 0, lumA = 0; const tmp = [0, 0, 0, 0];
    for (let j = 0; j < 4; j++) {
      const jx = (j & 1) ? 0.35 : -0.35, jy = (j & 2) ? 0.35 : -0.35;
      samp(sx + jx, sy + jy, tmp);
      const al = tmp[3] / 255; if (al <= 0.02) continue;
      const lum = (0.299 * tmp[0] + 0.587 * tmp[1] + 0.114 * tmp[2]) / 255;
      const col = ramp(palUse, clamp((lum - 0.04) / 0.38, 0, 1));
      r += col[0] * al; g += col[1] * al; b += col[2] * al; a += al; lumA += lum * al;
    }
    if (a <= 0.01) return null;
    return [r / a, g / a, b / a, a / 4, lumA / a];
  };
  const sampleAt = (rho, th, A2, rIn2, palUse) => {
    const px4 = brushAt(clamp(th / A2, -1, 1), clamp((rho - rIn2) / (1 - rIn2), 0, 1), palUse);
    if (!px4) return null;
    return [px4[0], px4[1], px4[2], Math.min(255, px4[3] * 255)];
  };
  if (st.crescent) {
    /* v1.3 스윙 검기 호 — 무기를 휘두는 궤적을 따라 판정 섹터 외곽(반지름 Rp, ±A)에 붙은 초승달 브러시.
       안쪽 경계가 두꺼웠다가 양끝으로 뾰족해지고, 빗살 문채·먹선 외곽·핏빛 절단면을 가진다. */
    const Wmax = clamp(0.10 + 0.19 * arc, 0.16, 0.44);
    for (let py = 0; py < h; py++) {
      for (let px = 0; px < w; px++) {
        const tx = (px + 0.5 - ox) / Rp, ty = (py + 0.5 - oy) / Rp;
        const rho = Math.hypot(tx, ty); if (rho > 1.004 || rho < 0.05) continue;
        const th = Math.atan2(ty, tx); if (Math.abs(th) > A) continue;
        const t = th / A;
        const W = slashBandW(t, Wmax), rin = 1 - W;
        const u = (rho - rin) / Math.max(1e-5, W); if (u < 0) continue;
        // 안쪽 절반의 빗살 갈라짐(건식 브러시 결)
        if (u < 0.55) {
          const comb = _fnoise(u * 19.0 + 9.7 + 2.2 * _fnoise(t * 2.6));
          if (comb < 0.34 * (1 - u / 0.55)) continue;
        }
        const aa = clamp((Math.min(u, 1 - u) * W * Rp + 0.7) / 1.5, 0, 1);
        const b4 = brushAt(t, u, pal); if (!b4) continue;
        let cr = b4[0], cg = b4[1], cb = b4[2]; const srcA = Math.min(1, b4[3] * 1.15), srcLum = b4[4];
        if (st.cross && u >= 0.06 && u <= 0.62) {
          const b2 = brushAt(t * 0.86, (u - 0.06) / 0.56, pal2);
          if (b2) { const a2 = 0.58 * Math.min(1, b2[3] * 1.3); cr = cr * (1 - a2) + b2[0] * a2; cg = cg * (1 - a2) + b2[1] * a2; cb = cb * (1 - a2) + b2[2] * a2; }
        }
        // 절단면(u~0.72) 밝은 코어 · 원본 브러시 휘도 결 · 앞쪽(+t)이 더 진하게
        const core = Math.exp(-Math.pow((u - 0.72) / 0.20, 2));
        const boost = 0.78 + 0.42 * core + 0.10 * t + (srcLum - 0.35) * 0.55;
        cr *= boost; cg *= boost; cb *= boost;
        if (st.sheen) {
          const sh = Math.exp(-Math.pow((u - 0.80) / 0.10, 2)) * Math.max(0, 1 - Math.abs(t) / 0.9);
          if (sh > 0.05) { const k = Math.min(0.72, sh * 0.75); cr += (224 - cr) * k; cg += (232 - cg) * k; cb += (240 - cb) * k; }
        }
        // 바깥 먹선 외곽(u>0.91) · 안쪽 먹빛 그림자(u<0.14)
        if (u > 0.91) { const k = (u - 0.91) / 0.09; cr = cr * (1 - 0.78 * k) + 9 * 0.78 * k; cg = cg * (1 - 0.78 * k) + 8 * 0.78 * k; cb = cb * (1 - 0.78 * k) + 10 * 0.78 * k; }
        if (u < 0.14) { const k = (1 - u / 0.14) * 0.55; cr = cr * (1 - k) + 12 * k; cg = cg * (1 - k) + 9 * k; cb = cb * (1 - k) + 10 * k; }
        let alpha = aa * (0.68 + 0.32 * srcA);
        if (st.sheen) alpha = Math.max(alpha, aa * (0.65 + 0.35 * Math.exp(-Math.pow((u - 0.80) / 0.10, 2))));
        // 휘두름 시작 쪽(-t)은 끌리며 마르는 붓끝
        if (t < -0.25) { const f = (-t - 0.25) / 0.75; alpha *= (1 - 0.5 * f * (0.35 + 0.65 * _fnoise(t * 29 + 2.3))); }
        const i = (py * w + px) * 4; od[i] = clamp(cr, 0, 255); od[i + 1] = clamp(cg, 0, 255); od[i + 2] = clamp(cb, 0, 255); od[i + 3] = clamp(alpha, 0, 1) * 255;
      }
    }
  } else {
    /* 둔기(blunt) 등 내려찍기/충격파 계열 — 중심에서 터지는 방사형 브러시 + 균열 유지 */
    for (let py = 0; py < h; py++) {
      for (let px = 0; px < w; px++) {
        const tx = (px + 0.5 - ox) / Rp, ty = (py + 0.5 - oy) / Rp;
        const rho = Math.hypot(tx, ty); if (rho > 1.001 || rho < 0.03) continue;
        const th = Math.atan2(ty, tx); if (Math.abs(th) > A + 0.001) continue;
        let px4 = sampleAt(rho, th, A, st.rIn, pal);
        if (!px4) continue;
        if (st.cracks) {
          const cr = Math.abs(Math.sin(th * 9.5 + Math.sin(rho * 7.0) * 1.7 + 0.6));
          if (cr < 0.09) { const k = 0.45 + cr * 4; px4[0] *= k; px4[1] *= k; px4[2] *= k; }
          const hash = Math.abs(Math.sin((px * 12.9898 + py * 78.233) * 0.0173)) % 1;
          if (hash > 0.988 && rho > 0.4) { px4[0] = 42; px4[1] = 30; px4[2] = 20; px4[3] = Math.max(px4[3], 180); }
        }
        const i = (py * w + px) * 4; od[i] = px4[0]; od[i + 1] = px4[1]; od[i + 2] = px4[2]; od[i + 3] = px4[3];
      }
    }
  }
  c2.putImageData(out, 0, 0);
  // 스타일 후처리 — 모두 판정 섹터(반지름 Rp, ±A) 안쪽에만 그린다.
  c2.save(); c2.translate(ox, oy); c2.beginPath(); c2.moveTo(0, 0); c2.arc(0, 0, Rp, -A, A); c2.closePath(); c2.clip();
  c2.lineJoin = 'round'; c2.lineCap = 'round';
  const WmaxC = clamp(0.10 + 0.19 * arc, 0.16, 0.44);
  if (st.needle) {
    if (st.crescent) {
      // 레이피어 — 호 한가운데를 길게 가르는 흰 강철 찌르기 선
      c2.strokeStyle = 'rgba(240,246,252,0.86)'; c2.lineWidth = Math.max(2, Rp * 0.026);
      c2.beginPath();
      for (let i = 0; i <= 40; i++) { const t = -0.9 + 1.8 * i / 40, th = t * A, rr = (1 - slashBandW(t, WmaxC) * 0.55) * Rp; const x = Math.cos(th) * rr, y = Math.sin(th) * rr; if (i === 0) c2.moveTo(x, y); else c2.lineTo(x, y); }
      c2.stroke();
    } else {
      c2.strokeStyle = 'rgba(238,244,250,0.82)'; c2.lineWidth = Math.max(2, Rp * 0.028);
      c2.beginPath(); c2.moveTo(Rp * 0.1, 0); c2.lineTo(Rp * 0.985, 0); c2.stroke();
      c2.strokeStyle = 'rgba(20,22,26,0.55)'; c2.lineWidth = Math.max(1, Rp * 0.01);
      c2.beginPath(); c2.moveTo(Rp * 0.14, Rp * 0.035); c2.lineTo(Rp * 0.9, Rp * 0.012); c2.stroke();
    }
  }
  if (st.chain) {
    const n = 10;
    for (let i = 0; i < n; i++) {
      let an, rr;
      if (st.crescent) { const t = -0.84 + (i / (n - 1)) * 1.68; an = t * A; rr = (1 - slashBandW(t, WmaxC) * 0.5) * Rp; }
      else { an = -A * 0.86 + (i / (n - 1)) * A * 1.72; rr = Rp * 0.62; }
      const lx = Math.cos(an) * rr, ly = Math.sin(an) * rr;
      c2.save(); c2.translate(lx, ly); c2.rotate(an + Math.PI / 2);
      c2.fillStyle = i % 2 ? '#5a6068' : '#3a4046'; c2.strokeStyle = '#080709'; c2.lineWidth = 2.2;
      c2.beginPath(); c2.ellipse(0, 0, Rp * (st.crescent ? 0.06 : 0.075), Rp * (st.crescent ? 0.04 : 0.05), 0, 0, Math.PI * 2); c2.fill(); c2.stroke();
      c2.fillStyle = '#0b090a'; c2.beginPath(); c2.ellipse(0, 0, Rp * 0.034, Rp * 0.022, 0, 0, Math.PI * 2); c2.fill();
      c2.restore();
    }
  }
  if (st.drops) {
    const seed = _seed(77 + Math.round(arc * 100));
    for (let i = 0; i < st.drops; i++) {
      const t = (seed() * 2 - 1) * 0.8, W = st.crescent ? slashBandW(t, WmaxC) : 0.5;
      const an = t * A, rr = Rp * (st.crescent ? (1 - W * (0.35 + seed() * 0.3)) : (0.45 + seed() * 0.48)), sz = Rp * (0.018 + seed() * 0.025);
      const x = Math.cos(an) * rr, y = Math.sin(an) * rr;
      if (Math.hypot(x, y) + sz * 2.4 > Rp || Math.abs(Math.atan2(y, x)) + sz * 2.4 / Math.max(1, rr) > A) continue;
      c2.fillStyle = 'rgba(86,12,16,0.9)'; c2.strokeStyle = '#090607'; c2.lineWidth = 1.6;
      c2.beginPath(); c2.ellipse(x, y, sz, sz * 1.35, an, 0, Math.PI * 2); c2.fill(); c2.stroke();
    }
  }
  c2.restore();
  _slashCache[key] = { canvas: cv, w, h, ox, oy, Rp, arc, style };
  return _slashCache[key];
}
function slashInkExtent(style, arc) {
  const s = slashSpriteFor(style, arc); if (!s || s.fallback) return null;
  const c = s.canvas.getContext('2d'), dat = c.getImageData(0, 0, s.w, s.h).data;
  /* v2.4.0 넓은 호(>π: 광대 대낫 286°·대낫 원무 240°)는 반평면 스프라이트를 ±wrot 회전시켜 3겹으로 덮는다 —
     실측도 같은 3겹 회전합집합으로 계산한다. */
  const A = arc / 2, wide = arc > Math.PI * 1.02, wrot = wide ? Math.max(0, A - Math.PI / 2 - 0.06) : 0;
  const rots = wide ? [-wrot, 0, wrot] : [0];
  let maxR = 0, maxAng = 0, ink = 0; const nb = 24, bins = new Array(nb).fill(0);
  for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) {
    if (dat[(y * s.w + x) * 4 + 3] < 46) continue;
    const dx0 = x + 0.5 - s.ox, dy0 = y + 0.5 - s.oy, r = Math.hypot(dx0, dy0) / s.Rp;
    ink++;
    for (const rr of rots) {
      const cr = Math.cos(rr), sr = Math.sin(rr), dx = dx0 * cr - dy0 * sr, dy = dx0 * sr + dy0 * cr;
      const an = Math.atan2(dy, dx);
      if (r > maxR) maxR = r; if (Math.abs(an) > maxAng) maxAng = Math.abs(an);
      if (r > 0.85) { const bi = clamp(Math.floor((an + A) / (2 * A) * nb), 0, nb - 1); bins[bi]++; }
    }
  }
  const covered = bins.filter(v => v > 0).length;
  return { maxR: +maxR.toFixed(3), maxAng: +maxAng.toFixed(3), halfArc: +A.toFixed(3), ink, rimCoverage: +(covered / nb).toFixed(3) };
}

function calcDamage(base) {
  let m = 1 + player.stats.STR * 0.06 + run.upg.STR * 0.03;   // v2.1 인런 코인 강화 = 로비의 1/2 효율
  if (player.buffs.frenzy > 0) m *= 1.5;
  if (player.buffs.overcome > 0) m *= 1.3;
  if (player.buffs.panic > 0) m *= 0.8;
  if (player.buffs.collapse > 0) m *= 0.7;
  if (player.buffs.dmgUp > 0) m *= player.buffs.dmgUpMul;
  if (hasRelic('mask') && player.madness >= 25) m *= 1.18;
  if (hasRelic('ring') && player.hp / player.maxHp <= 0.3) m *= 1.25;
  const cw = player.weapons && player.weapons[player.slot];
  if (cw) { const cat = WTYPES[cw.type].cat; if (cat === 'melee' && hasRelic('nail')) m *= 1.15; if (cat !== 'melee' && hasRelic('scope')) m *= 1.15; }
  if (hasRelic('wick') && player.torch <= 20) m *= 1.25;
  /* v2.2 보스의 축복 · 기묘 이벤트 · 신규 저주 */
  if (hasBlessing('blood_butcher')) m *= 1 + 0.08 * blessLv('blood_butcher');
  if (hasBlessing('thorn_crown')) m *= 1 + 0.04 * blessLv('thorn_crown') * Math.floor(player.madness / 10);
  if (run.eventMods && run.eventMods.dmg) m *= 1 + run.eventMods.dmg;
  if (activeCurse() === 'terror') m *= 1 + 0.0035 * clamp(player.fear, 0, 100);
  /* v2.4.0 시너지 — 피의 대성전 피해 +20% · 죽음의 수집가(3슬롯 가득) 보유 코인 100당 +4% */
  if (hasSynergy('blood_crusade')) m *= 1.20;
  if (hasSynergy('grim_collector')) m *= 1 + 0.04 * Math.floor((run.coins || 0) / 100);
  /* v2.6.1 욕망의 화신 고유 패시브 「탐욕의 저울」 — 보유 코인 50개당 피해 +6% (최대 8스택 = +48%, 곱연산) */
  if (player.cls === 'desire_avatar') m *= 1 + desireGreedStacks() * 0.06;
  return base * m;
}
/* v2.6.1 탐욕의 저울 스택 — run.coins 50개당 1스택 (최대 8스택) */
function desireGreedStacks() {
  const cfg = (typeof DESIRE_PASSIVE_CFG !== 'undefined') ? DESIRE_PASSIVE_CFG : { coinStep: 50, pct: 0.06, maxStacks: 8 };
  return Math.min(cfg.maxStacks, Math.floor(((run && run.coins) || 0) / cfg.coinStep));
}
function critChance() {
  /* v2.4.0 핏빛 광기의 연회 — 광기 50% 이상이면 치명타 확률 100% */
  if (hasSynergy('crimson_banquet') && player.madness >= 50) return 1.0;
  let c = 0.05 + player.stats.GREED * 0.03 + run.upg.GREED * 0.015 + (player.cls === 'fortune' ? 0.08 : 0) + ((hasRelic('bloodmoon') && player.madness >= 60) ? 0.12 : 0) + (hasBlessing('gold_grace') ? 0.06 * blessLv('gold_grace') : 0);
  /* v2.4.0 광대의 대낫 원무 — 적중 수만큼 3초간 치명타 보너스 */
  if (player.buffs && player.buffs.carnivalT > 0) c += (player.buffs.carnivalCrit || 0);
  /* v2.6.2 무명의 노기사 고유 패시브 「이뤄지지 못한 기사도」 — 발동 중 치명타 확률 +15% */
  if (player.cls === 'nameless_knight' && oathPassiveActive()) c += OATH_PASSIVE_CFG.critAdd;
  return Math.min(player.cls === 'nameless_knight' && oathPassiveActive() ? 0.65 + OATH_PASSIVE_CFG.critAdd : 0.65, c);
}
/* v2.6.2 무명의 노기사 고유 패시브 「이뤄지지 못한 기사도」 —
   체력 50% 이하이거나 반경 220px 이내에 생존한 파티원이 있으면 발동 (받는 피해 -10% · 치명타 +15%) */
function oathPartyNear() {
  if (!player || typeof OATH_PASSIVE_CFG === 'undefined') return false;
  if (!(typeof isPartyRun === 'function' && isPartyRun() && typeof Party !== 'undefined' && Party.members)) return false;
  const C = OATH_PASSIVE_CFG;
  for (const m of Party.members) {
    if (!m || m.isMe) continue;
    if (m.connected === false || m.down || (m.hp || 0) <= 0) continue;
    const mx = (m.rx != null ? m.rx : m.x), my = (m.ry != null ? m.ry : m.y);
    if (Math.hypot(mx - player.x, my - player.y) <= C.partyR) return true;
  }
  return false;
}
function oathPassiveActive() {
  if (!player || player.cls !== 'nameless_knight') return false;
  const C = (typeof OATH_PASSIVE_CFG !== 'undefined') ? OATH_PASSIVE_CFG : { hpFrac: 0.50, partyR: 220, dmgCut: 0.10, critAdd: 0.15 };
  if (player.maxHp > 0 && player.hp / player.maxHp <= C.hpFrac) return true;
  return oathPartyNear();
}
/* v2.6.2 서약의 강철검 연마 XP — 처치·분해로 누적, 임계값 [0,100,260,480] 에서 1~4단계 승급 */
function oathKnightAddXp(amount) {
  if (!run || !player || player.cls !== 'nameless_knight' || !(amount > 0)) return false;
  const C = OATH_SWORD_CFG;
  run.swordXp = (run.swordXp || 0) + amount;
  let tier = clamp(run.swordTier || 1, 1, 4), leveled = false;
  while (tier < 4 && run.swordXp >= C.xpNeed[tier]) { tier++; leveled = true; }
  if (run.swordTier !== tier) run.swordTier = tier;
  if (leveled) {
    addText(player.x, player.y - 106, `연마 승급 — ${tier}단계 ${C.tierNames[tier - 1]}!`, '#e6eef5', true);
    fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.6, r0: 14, r1: 112, col: '#dfe9f2' });
    sparks(player.x, player.y - 30, 14, '#eef5ff', null, 1.6, 1.2);
    sfx('relic');
    toast(`서약의 강철검 ${tier}단계 승급 — ${C.tierNames[tier - 1]}`, 'gold');
    if (typeof updateSlotIcons === 'function') updateSlotIcons(true);
  }
  if (typeof updateHud === 'function') updateHud();
  return leveled;
}
/* v2.6.2 무명의 노기사 — 바닥/상자 무기 분해(연마 흡수): 무기 등급별 연마 XP + 소량 코인. 무기 교체 불가 */
function oathDismantleWeapon(p) {
  if (!p || !p.weapon || !player || player.cls !== 'nameless_knight') return false;
  const C = OATH_SWORD_CFG, r = clamp(p.weapon.rarity | 0, 0, 3);
  const xp = C.dismantleXp[r], coin = C.dismantleCoin[r];
  run.coins += coin;
  removePickup(p);
  addText(player.x, player.y - 92, `연마 흡수 +${xp} XP · +${coin} 코인`, '#dfe9f2', true);
  fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.4, r0: 10, r1: 74, col: '#dfe9f2' });
  sparks(player.x, player.y - 30, 8, '#eef5ff', null, 1.2, 1.0);
  sfx('relic');
  oathKnightAddXp(xp);
  if (typeof updateSlotIcons === 'function') updateSlotIcons(true);
  updateHud();
  return true;
}
function moveSpeed() {
  let s = 205 * (1 + player.stats.SPD * 0.02 + run.upg.SPD * 0.01);
  if (player.buffs.panic > 0) s *= 0.75;
  if (player.buffs.collapse > 0) s *= 0.85;
  if (player.buffs.frenzy > 0) s *= 1.15;
  if (hasRelic('eye') && player.fear <= 40) s *= 1.1;
  if (hasRelic('hourglass') && player.torch <= 50) s *= 1.12;
  if (hasSynergy('silent_sanctuary') && player.fear >= 50) s *= 1.1;
  if (hasSynergy('clockwork_rush') && player.torch <= 50) s *= 1.08;
  if (hasBlessing('gale_step')) s *= 1 + 0.08 * blessLv('gale_step');
  /* v2.4.0 태엽 개틀링 — 연사 중 이동속도 소폭 감소 */
  const cw0 = player.weapons && player.weapons[player.slot];
  if (cw0 && cw0.type === 'gatling' && player.buffs && player.buffs.gatlingSpin > 0) s *= (typeof GATLING_CFG !== 'undefined' ? GATLING_CFG.moveMul : 0.78);
  return s;
}
function atkInterval(W) {
  let mul = 1 + player.stats.SPD * 0.05 + run.upg.SPD * 0.025;
  if (hasRelic('gear')) mul *= 1.12;
  if (hasSynergy('mad_vow')) mul *= 1.15;
  if (player.buffs.gearBoost > 0) mul *= 1.25;
  if (player.buffs.frenzy > 0) mul *= 1.3;
  if (player.buffs.overcome > 0) mul *= 1.25;
  if (player.buffs.collapse > 0) mul *= 0.65;
  if (player.buffs.panic > 0) mul *= 0.9;
  /* v2.4.0 과열 태엽(태엽 고문관 Q) 공속 +35% · 광대 원무 공속 보너스 */
  if (player.buffs.overclock > 0) mul *= 1.35;
  if (player.buffs.carnivalT > 0) mul *= 1 + (player.buffs.carnivalSpd || 0);
  const floorCd = (W && W.type === 'gatling') ? ((typeof GATLING_CFG !== 'undefined') ? GATLING_CFG.minCd : 0.06) : 0.16;
  return Math.max(floorCd, W.cd / mul);   // v2.1 공속 하한선(개틀링만 초고속 연사 예외) — 스탯·버프를 모두 쌓아도 무한 연타가 나오지 않게
}
function torchDrainRate() {
  let r = 0.52 + (run.floor - 1) * 0.12 + (run.depth - 1) * 0.015;
  if (hasRelic('lantern')) r *= 0.8;
  if (hasSynergy('dark_lantern')) r *= 1.1;
  if (activeCurse() === 'torch') r *= 2;
  if (hasBlessing('undying_lamp')) r *= Math.max(0.25, 1 - 0.35 * blessLv('undying_lamp'));
  r *= 1 - Math.min(0.55, player.stats.SANITY * 0.06 + run.upg.SANITY * 0.03);
  return r;
}
function lightRadius() {
  // v1.0.0: 좁고 짙은 황금빛 횃불 광원 (발밑 주변만 은은하게)
  let r = 132 + 150 * (player.torch / 100);
  if (hasRelic('lantern')) r *= 1.12;
  if (player.buffs.overcome > 0) r *= 1.2;
  if (player.buffs.panic > 0) r *= 0.7;
  if (player.buffs.lightT > 0) r *= 1.28;
  if (player.buffs.veil > 0) r *= 0.5;
  return r;
}

/* ---------------- Combat: player attacks ---------------- */
function startReload() {
  const w = player.weapons[player.slot]; if (!w) return; const W = wStats(w); if (W.mag == null) return;
  if (player.reloadT > 0 || player.ammo > 0) return;
  player.reloadT = W.reload / ((1 + player.stats.SPD * 0.02) * (hasBlessing('twin_hourglass') ? (1 + 0.20 * blessLv('twin_hourglass')) : 1)); player.reloadMax = player.reloadT;
}
function muzzleFx(kind, x, y, ang, extra) {
  const base = { type: 'muzzle', kind, x, y, ang, t: 0 };
  if (kind === 'shotgun') return Object.assign(base, { dur: 0.14, col: '#ffd76b', big: true }, extra || {});
  if (kind === 'musket') return Object.assign(base, { dur: 0.18, col: '#ffe08a', big: true }, extra || {});
  if (kind === 'revolver') return Object.assign(base, { dur: 0.11, col: '#ffd76b' }, extra || {});
  if (kind === 'grimoire') return Object.assign(base, { dur: 0.14, col: '#ff5a5a' }, extra || {});
  if (kind === 'tarot') return Object.assign(base, { dur: 0.13, col: '#ff8ac0' }, extra || {});
  if (kind === 'bone') return Object.assign(base, { dur: 0.16, col: '#b48bff' }, extra || {});
  if (kind === 'crossbow') return Object.assign(base, { dur: 0.1, col: '#c59bff', small: true }, extra || {});
  if (kind === 'bow') return Object.assign(base, { dur: 0.12, col: '#e8c66a', small: true }, extra || {});
  /* v2.4.0 신규 무기 총구 이펙트 */
  if (kind === 'horn') return Object.assign(base, { dur: 0.22, col: '#ff3a5a', big: true }, extra || {});
  if (kind === 'kaleido') return Object.assign(base, { dur: 0.14, col: '#8fe8ff', small: true }, extra || {});
  if (kind === 'leech') return Object.assign(base, { dur: 0.12, col: '#e04a5a', small: true }, extra || {});
  if (kind === 'gatling') return Object.assign(base, { dur: 0.06, col: '#ffd76b', small: true }, extra || {});
  if (kind === 'halo') return Object.assign(base, { dur: 0.16, col: '#ffe08a' }, extra || {});
  return Object.assign(base, { dur: 0.12, col: '#ffd76b' }, extra || {});
}
/* ---------------- v2.4.0 상태이상 헬퍼 — 출혈(bleed) · 연소(burn) · 피거머리 흡혈 ---------------- */
function applyBleed(e, dps, dur) { if (!e || e.dead) return; e.bleed = Math.max(e.bleed || 0, dps); e.bleedT = Math.max(e.bleedT || 0, dur); }
function applyBurn(e, dps, dur) {
  if (!e || e.dead) return;
  let d = dps, t = dur;
  if (hasRelic('brimstone_ember')) { d *= 1.40; t += 1.0; }   // 유황 불씨 — 연소 피해 +40% · 지속 +1초
  e.burn = Math.max(e.burn || 0, d); e.burnT = Math.max(e.burnT || 0, t);
}
/* 피거머리 흡혈 — 무기: 내부 쿨 1.0초 + 8초 창당 최대 4HP / 스킬: 틱당 2 · 1회당 상한(최대 12HP 또는 최대 HP 8%) */
function leechHeal(src) {
  if (!player || !(typeof LEECH_CFG !== 'undefined')) return 0;
  if (src === 'skill') {
    if ((player.leechSkillLeft || 0) <= 0) return 0;
    const amt = Math.min(LEECH_CFG.skillTickHeal, player.leechSkillLeft);
    player.leechSkillLeft -= amt; healPlayer(amt);
    addText(player.x, player.y - 86, '+' + amt, '#ff8a8a', false);
    return amt;
  }
  if ((player.leechHealCd || 0) > 0) return 0;
  if ((player.leechWinT || 0) <= 0) { player.leechWinT = LEECH_CFG.weaponWindow; player.leechWinHeal = 0; }
  if ((player.leechWinHeal || 0) >= LEECH_CFG.weaponWindowMax) return 0;
  const amt = LEECH_CFG.weaponTickHeal;
  player.leechWinHeal = (player.leechWinHeal || 0) + amt;
  player.leechHealCd = LEECH_CFG.weaponHealCd;
  healPlayer(amt);
  return amt;
}
function doAttack() {
  if (!player || player.down) return;   // v2.5.0 빈사 중 공격 불가
  const w = player.weapons[player.slot]; if (!w) return;
  const W = wStats(w), R = RARITY[w.rarity];
  if (player.reloadT > 0) return;
  if (W.mag != null && player.ammo <= 0) { startReload(); return; }
  const aim = player.aim, fxDef = WEAPON_FX[w.type] || {};
  const pc = { x: player.x + Math.cos(aim) * 4, y: player.y - 28 + Math.sin(aim) * 4 };
  const crit = Math.random() < critChance() + (W.critBonus || 0);   // v2.5.2 — 무기 고유 치명타 보정(쌍단검 +0.20) 지원
  /* v2.2 저주받은 주사위(치명 배율 2.25×) · 잔혹한 계약(치명 피해 +30%) · 쌍둥이 칼날(25% 2연타) */
  const critMul = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const dmgMul = crit ? critMul * (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1) : 1;
  const isDoubleRoll = activeCurse() === 'double' && Math.random() < 0.25;
  player.atkCd = atkInterval(W);
  player.swingT = player.swingDur = clamp(W.cd * 0.6, 0.1, 0.2);
  player.swingAim = aim; player.swingCol = R.col;
  player.attackCount++;
  /* v2.0 무게감 있는 공격 관절 모션 — 무기 유형별 그립/자세 + 뒤로 젖혔다 묵직하게 휘두르고 회수 */
  {
    const wp = (typeof WEAPON_POSE !== 'undefined' && WEAPON_POSE[w.type]) || { pose: 'heavy', twoHand: true };
    const _fam = (typeof weaponFamily === 'function') ? weaponFamily(w.type) : 'heavy';
    const _FM = (typeof familyMotion === 'function' && familyMotion(_fam)) || { durMul: 1, minDur: 0.34, maxDur: 0.48, impactK: 0.43, step: 'slam' };
    player.atkAnim = { t: 0, dur: clamp(W.cd * 0.95 * (_FM.durMul || 1), _FM.minDur || 0.34, _FM.maxDur || 0.48), wtype: w.type, fam: _fam, pose: wp.pose, twoHand: !!wp.twoHand, dir: player.swingDir || 1, arc: W.arc || 0, aim, impactK: _FM.impactK || 0.43 };
    if (_FM.step === 'slam' && player.gait) { player.gait.bob = Math.min(player.gait.bob + 1.1, 2.6); dustPuff(player.x + Math.cos(aim) * 6, player.y + 1, 2, { ang: aim + Math.PI, power: 0.65, size: 5.5 }); }
  }
  if (W.mag != null) player.ammo--;
  if (w.curse === 'madness') { addMadness(MAD_CFG.curseAttack); }
  const dmgBase = calcDamage(W.dmg) * dmgMul;
  const col = fxDef.col || R.col;
  /* v2.6.5 성벽의 장궁 — 단발 호출(doAttack)은 속사(k=0). 꾹 누르면 updateRun 의 차지 상태가 releaseBowCharge 로 쏜다 */
  if (w.type === 'wall_longbow') { bowShot(aim, crit, 0, dmgBase, w, W, R, col); return; }
  const isArc = ['greatsword', 'cleaver', 'twin_daggers', 'mace', 'axe', 'rapier', 'whip', 'halberd',
    'chainsaw', 'gauntlet', 'jester_scythe', 'parry_katana', 'brazier_flail', 'meteor_hammer', 'kusarigama', 'giant_shears', 'spiral_lance', 'double_halberd',
    'ruin_maul', 'wind_claws', 'blood_tower_shield', 'avarice_scales', 'oath_steel_sword', 'cross_peen_hammer', 'cathedral_clock_hand'].indexOf(w.type) >= 0;
  /* v2.4.0 권갑 — 3타째 강한 넉백 강타 */
  const smash = (w.type === 'gauntlet' && W.smashEvery && (player.attackCount % W.smashEvery === 0));
  const hOpt = (a, extra) => Object.assign({ crit, kb: W.kb, kbA: a, col, wfx: fxDef, wtype: w.type }, extra || {});
  if (isArc) {
    player.swingArc = W.arc;
    // 좌→우 / 우→좌 교대 스윙 — 검기 호도 같은 방향으로 쓸려 나간다
    player.swingDir = -(player.swingDir || -1);
    const swingDir = player.swingDir;
    if (player.atkAnim) player.atkAnim.dir = swingDir;
    const heavy = W.dmg >= 20 || smash;
    if (heavy && Math.random() < 0.5) dustPuff(player.x - Math.cos(aim) * 10, player.y - 1, 1, { ang: aim + Math.PI, power: 0.55, size: 5 });
    const style = fxDef.style || 'greatsword';
    sfx((style === 'blunt' || style === 'maul') ? 'slam' : 'swing');
    const slashDur = (w.type === 'twin_daggers' || w.type === 'rapier' || w.type === 'cathedral_clock_hand') ? 0.17 : (w.type === 'wind_claws' ? 0.14 : (w.type === 'chainsaw' ? 0.11 : (w.type === 'gauntlet' ? 0.13 : (w.type === 'jester_scythe' || w.type === 'parry_katana' || w.type === 'brazier_flail' ? 0.30 : (w.type === 'meteor_hammer' || w.type === 'ruin_maul' ? 0.28 : (w.type === 'kusarigama' ? 0.20 : (w.type === 'giant_shears' || w.type === 'double_halberd' ? 0.28 : (w.type === 'spiral_lance' ? 0.22 : 0.25))))))));
    /* v2.5.6 쌍월 방천화극(comboStep: 3) — 1타 횡베기 → 2타 역베기 → 3타 장거리 직선 관통 찌르기(range 165 · arc 0.45 · 피해 1.35배) */
    let atkRange = W.range, atkArc = W.arc, atkMul = 1, thrustStep = false;
    if (w.type === 'double_halberd' && W.comboStep) {
      player.comboStep = ((player.comboStep || 0) % W.comboStep) + 1;
      if (player.comboStep >= W.comboStep && W.comboThrust) {
        thrustStep = true; atkRange = W.comboThrust.range; atkArc = W.comboThrust.arc; atkMul = W.comboThrust.mul;
      }
    }
    if (thrustStep) { player.swingArc = atkArc; if (player.atkAnim) player.atkAnim.arc = atkArc; }
    // v2.1.1: 한 번 휘두르면 검기 호는 항상 1개(등급별 중복 echo 호 제거 — 겹쳐 보이던 이중 참격 정리)
    fx.push({ type: 'slash', style: thrustStep ? 'lance' : style, x: pc.x, y: pc.y, aim, range: atkRange, arc: atkArc, t: 0, dur: slashDur, col: smash ? '#ffd76b' : (thrustStep ? '#ffd6c2' : col), col2: R.col2, r: w.rarity, wtype: w.type, heavy, crit, dir: swingDir, swingDur: player.swingDur });
    /* v2.5.4 고딕 대가위 — X자 가위질 궤적: 메인 강철 호 + 반대 방향 교차 호 */
    if (w.type === 'giant_shears') fx.push({ type: 'slash', style: 'shears', x: pc.x, y: pc.y, aim, range: W.range, arc: +(W.arc * 0.58).toFixed(3), t: -0.025, dur: slashDur * 0.92, col: '#ff8a92', col2: '#7a1018', r: w.rarity, wtype: w.type, heavy: true, crit, dir: -swingDir, swingDur: player.swingDur });
    /* v2.5.6 나선 랜스 — 송곳 나선 찌르기 궤적(반대 교차 나선 호) + 소닉 충격파 고리 2겹 */
    if (w.type === 'spiral_lance') {
      fx.push({ type: 'slash', style: 'lance', x: pc.x, y: pc.y, aim, range: W.range * 0.92, arc: +(W.arc * 0.62).toFixed(3), t: -0.03, dur: slashDur * 0.86, col: '#ffd0d6', col2: '#7a1018', r: w.rarity, wtype: w.type, heavy: false, crit, dir: -swingDir, swingDur: player.swingDur });
      for (let k = 0; k < 2; k++) fx.push({ type: 'ring', x: pc.x + Math.cos(aim) * W.range * (0.46 + k * 0.24), y: pc.y + Math.sin(aim) * W.range * (0.46 + k * 0.24), t: -k * 0.03, dur: 0.26, r0: 10, r1: 46 - k * 6, col: '#ff5a6a', flat: 1 });
    }
    /* v2.5.6 쌍월 방천화극 3타 — 장거리 직선 관통 찌르기 궤적 + 충격 고리 */
    if (thrustStep) fx.push({ type: 'ring', x: pc.x + Math.cos(aim) * atkRange * 0.8, y: pc.y + Math.sin(aim) * atkRange * 0.8, t: 0.02, dur: 0.24, r0: 8, r1: 38, col: '#ff8a7a', flat: 1 });
    App.shake = Math.max(App.shake, heavy ? 2.0 : 1.0);   // v2.3.4 절제된 타격감 — 과한 화면 흔들림 제거
    if (w.type === 'chainsaw') { /* v2.5.2 — 길어진 톱날 리치(range 118)에 맞춰 절삭 불티를 전방 끝까지 연장 */ sparks(pc.x + Math.cos(aim) * W.range * 0.72, pc.y + Math.sin(aim) * W.range * 0.72, 3, '#ffcf6e', aim + rand(-0.6, 0.6), 0.9, 0.9); sparks(pc.x + Math.cos(aim) * W.range * 0.94, pc.y + Math.sin(aim) * W.range * 0.94, 3, '#ffcf6e', aim + rand(-0.45, 0.45), 1.0, 1.0); }
    /* v2.5.2 쌍단검 — 공격 시 살짝 앞으로 미끄러지는 전진 스텝 (벽·적 몸통을 뚫지 않도록 전방 적/경계에서 정지) */
    if (w.type === 'twin_daggers') {
      const sdx = Math.cos(aim), sdy = Math.sin(aim);
      let stStep = (W.step != null ? W.step : 15);
      for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); const ex = hp.x - player.x, ey = hp.y - player.y; const along = ex * sdx + ey * sdy; if (along > 0 && along < stStep + hp.r + 16) { const perp = Math.abs(ex * sdy - ey * sdx); if (perp < hp.r + 10) stStep = Math.min(stStep, Math.max(0, along - hp.r - 10)); } }
      stStep = clamp(stStep, 0, W.step != null ? W.step : 15);
      player.x = clamp(player.x + sdx * stStep, ROOM.F.x1 + 14, ROOM.F.x2 - 14); player.y = clamp(player.y + sdy * stStep, ROOM.F.y1 + 14, ROOM.F.y2 - 14);
    }
    /* v2.4.0 사슬 고문 화로 — 휘두를 때마다 바닥에 2초 불티 장판 설치 */
    /* v2.5.3 철제 유성추 — 사슬 궤적(사슬이 휘둘러 나가는 이펙트) + 충격 먼지 */
    if (w.type === 'meteor_hammer') {
      fx.push({ type: 'ring', x: pc.x + Math.cos(aim) * W.range * 0.72, y: pc.y + Math.sin(aim) * W.range * 0.72, t: 0.04, dur: 0.26, r0: 8, r1: 44, col: '#d9a45c', flat: 1 });
      sparks(pc.x + Math.cos(aim) * W.range * 0.8, pc.y + Math.sin(aim) * W.range * 0.8, 4, '#ffcf6e', aim, 0.9, 1.0);
    }
    /* v2.5.3 눈알 룬 사슬낫 — 1단 낫 베기 후 2단 사슬 연장 타격 예약 (중거리 · 출혈) */
    if (w.type === 'kusarigama' && W.chainStage) {
      player.chainQ = player.chainQ || [];
      player.chainQ.push({ t: 0.10, wtype: 'kusarigama', dmg: dmgBase * 0.62, aim: aim, range: W.range * 1.28, arc: 0.55 });
    }
    if (w.type === 'brazier_flail' && typeof EMBER_CFG !== 'undefined') {
      const ex = clamp(pc.x + Math.cos(aim) * 72, ROOM.F.x1 + 40, ROOM.F.x2 - 40), ey = clamp(pc.y + Math.sin(aim) * 72 + 8, ROOM.F.y1 + 40, ROOM.F.y2 - 30);
      zones.push({ type: 'ember', x: ex, y: ey, r: EMBER_CFG.r, t: 0, dur: EMBER_CFG.dur, dmg: calcDamage(EMBER_CFG.dmg), tick: 0, col: '#ff8a3a' });
      embers(ex, ey, 12, '#ff9a2e', 30);
      fx.push({ type: 'ring', x: ex, y: ey, t: 0, dur: 0.4, r0: 10, r1: EMBER_CFG.r, col: '#ff8a3a', flat: 1 });
    }
    const hitList = [];
    let anyHit = false, sweetFxDone = false;
    for (const e of enemies) {
      if (e.dead) continue;
      const hp = enemyHit(e);
      if (sectorHitsCircle(pc.x, pc.y, aim, atkRange, atkArc, hp.x, hp.y, hp.r)) {
        /* 상태이상은 피해 계산 전에 부여 — 출혈 적 추가 피해(혈액 응고 +18%)가 이번 타격에도 적용된다 */
        if (W.bleed) applyBleed(e, W.bleed[0], W.bleed[1]);
        /* v2.5.3 철제 유성추 — 확률 기절(보스 제외 · 엘리트는 절반) */
        if (w.type === 'meteor_hammer' && !e.boss && Math.random() < (W.stunChance != null ? W.stunChance : 0.55)) {
          const stn = (W.stun != null ? W.stun : 0.45) * (e.elite ? 0.5 : 1);
          e.stun = Math.max(e.stun || 0, stn);
          addText(e.x, e.y - e.r - 34, '기절!', '#ffe08a', false);
          sparks(e.x, e.y - e.r * 0.6, 5, '#ffe6a8', null, 1.1, 0.9);
        }
        if (w.type === 'parry_katana') applyBleed(e, W.bleed ? W.bleed[0] : 4, W.bleed ? W.bleed[1] : 2.6);
        if (hasSynergy('blood_crusade') && WTYPES[w.type].cat === 'melee') applyBleed(e, 3, 2.4);
        if (W.burn) { if (Array.isArray(W.burn)) applyBurn(e, W.burn[0], W.burn[1]); else applyBurn(e, 4, 2.6); }
        let d = dmgBase * atkMul * (smash ? (W.smashMul || 2.4) : 1);
        if (w.curse === 'torch' && isInDark(e)) d *= 2;
        const ka = Math.atan2(hp.y - pc.y, hp.x - pc.x);
        /* v2.5.4 고딕 대가위 — 중앙선(스위트스팟) 핵심 판정: |angleDiff| <= 0.34rad(±20°) 적중 시 피해 +35%(×1.35) · 치명타 시 치명타 데미지 +50%(critMul + 0.50) + 진홍 X자 섬광 */
        let sweet = false;
        if (w.type === 'giant_shears') {
          const ad = Math.abs(Math.atan2(Math.sin(ka - aim), Math.cos(ka - aim)));
          if (ad <= (W.sweetArc != null ? W.sweetArc : 0.34)) {
            sweet = true;
            d *= (W.sweetMul != null ? W.sweetMul : 1.35);
            if (crit) d *= (critMul + (W.sweetCritAdd != null ? W.sweetCritAdd : 0.50)) / critMul;
          }
        }
        damageEnemy(e, d, hOpt(ka, Object.assign(smash ? { kb: W.smashKb || 230 } : {}, sweet ? { sweet: true } : null)));
        if (sweet) { addText(e.x + rand(-6, 6), e.y - e.r - 38, '중앙선!', '#ff8a92', false); if (!sweetFxDone) { sweetFxDone = true; shearsSweetFx(hp.x, hp.y - hp.r * 0.5, aim, false); App.shake = Math.max(App.shake, crit ? 4.2 : 3.0); } }
        hitList.push(e); anyHit = true;
        /* v2.5.6 맹인 납도 검객 — 발도 태세 중 베어낸 적에게 발도 표식 각인 */
        if (player.cls === 'blind_iaido' && player.iaidoStance) iaidoMark(e);
        if (W.pull) { /* no */ }
        if (w.type === 'mace' && Math.random() < 0.5) e.root = Math.max(e.root, 0.7);
      }
    }
    if (anyHit) {
      App.hitstop = Math.max(App.hitstop, crit ? 0.06 : (smash ? 0.05 : (heavy ? 0.038 : 0.02)));
      App.shake = Math.max(App.shake, crit ? 4.0 : (smash ? 6.0 : (heavy ? 2.8 : 1.5)));
      if (w.type === 'mace') { const tg0 = hitList[0]; if (tg0) { sparks(tg0.x, tg0.y - tg0.r * .6, 6, '#ffe6a8', aim, 1.2, 1.0); dustPuff(tg0.x, tg0.y - 6, 2, { ang: aim, power: 0.6, size: 7 }); } }
      /* v2.6.4 달궈진 쐐기 망치 — 평타 적중 시 붉은 불티·쇳가루 소폭 비산 (화상 불씨 틱은 위 applyBurn) */
      if (w.type === 'cross_peen_hammer') { const tg0 = hitList[0]; if (tg0) { embers(tg0.x, tg0.y - tg0.r * 0.55, 6, '#ff8a2e', 22); sparks(tg0.x, tg0.y - tg0.r * 0.55, 4, '#ffcf6e', aim, 1.0, 1.0); } }
      if (smash) {
        fx.push({ type: 'shockwave', x: pc.x + Math.cos(aim) * 34, y: pc.y + Math.sin(aim) * 34, r0: 12, r1: 86, t: 0, dur: 0.34, col: '#ffd76b', flat: 1 });
        const tg1 = hitList[0]; if (tg1) { sparks(tg1.x, tg1.y - tg1.r * 0.5, 12, '#ffe6a8', aim, 1.4, 1.3); addText(tg1.x, tg1.y - tg1.r - 30, '강타!', '#ffd76b', true); }
        dustPuff(pc.x + Math.cos(aim) * 26, pc.y + 2, 4, { ang: aim, power: 1.0, size: 9 });
      }
    }
    /* v2.1 A안 — 근접 스윙이 적 원거리 투사체를 베어낸다.
       스윙 판정 섹터 안의 상쇄 가능 탄을 가까운 순으로 최대 pp.max 발까지: 무거운 무기 3발·내구도 2씩, 중거리 2발, 빠른 무기 1발.
       보스 탄막·광선(beam)·보스 거대 탄은 parryable=false 라 상쇄되지 않는다 (구르기 회피 필수).
       v2.6.2 서약의 강철검 4단계 — 평타 휘두를 때 궤적 안 적 투사체를 전부 베어 떨어뜨린다(개수 제한 없음). */
    const oathT4 = (w.type === 'oath_steel_sword' && player.cls === 'nameless_knight' && oathSwordTier() >= 4);
    const pp = oathT4 ? { kind: 'oath4', max: PARRY_CFG.oath4.max, power: PARRY_CFG.oath4.power } : ((typeof parryProfile === 'function') ? parryProfile(w.type) : null);
    if (pp && pp.max > 0) {
      const cands = [];
      for (const pj of projectiles) {
        if (pj.team !== 'e') continue;
        /* v2.4.0 패링 카타나 — 보스 탄막(parryable:false)까지 발도참 호 안의 적 탄을 개수 제한 없이 전부 썰어낸다 / v2.6.2 서약의 강철검 4단계도 궤적 안 탄 전부 상쇄 */
        if (pj.parryable === false && w.type !== 'parry_katana' && !oathT4) continue;
        if (sectorHitsCircle(pc.x, pc.y, aim, W.range, W.arc, pj.x, pj.y, pj.r || 9)) cands.push(pj);
      }
      cands.sort((a, b) => Math.hypot(a.x - pc.x, a.y - pc.y) - Math.hypot(b.x - pc.x, b.y - pc.y));
      let parried = 0;
      for (const pj of cands) {
        if (parried >= pp.max) break;
        parried++;
        const before = pj.durability != null ? pj.durability : 1;
        const after = before - pp.power;
        sparks(pj.x, pj.y, 7, '#fff2c4', aim, 1.25, 1.15);
        sparks(pj.x, pj.y, 4, '#ffd76b', null, 0, 0.9);
        fx.push({ type: 'ring', x: pj.x, y: pj.y, t: 0, dur: 0.22, r0: 6, r1: 26, col: '#ffe6a8' });
        sfx('parry');
        if (after <= 0) {
          const pi = projectiles.indexOf(pj); if (pi >= 0) projectiles.splice(pi, 1);
          fx.push({ type: 'hit', x: pj.x, y: pj.y, t: 0, dur: 0.2, col: '#ffe6a8', s: 0.95, k: 'slash' });
          smokePuff(pj.x, pj.y, 1, '#5a4c40', 7);
          addText(pj.x, pj.y - 18, 'PARRY!', '#ffe6a8', true);
        } else {
          pj.durability = after; pj.cracked = true;
          addText(pj.x, pj.y - 16, '상쇄', '#ffe6a8', false);
        }
      }
      if (parried > 0) { App.hitstop = Math.max(App.hitstop, 0.02); App.shake = Math.max(App.shake, 2.6); }
      /* v2.5.6 맹인 납도 검객 — 발도 태세 중 패링 성공 지점 기록(납도 시 패링 자리 참격 폭발 · 피해 대폭 증가) */
      if (parried > 0 && player.cls === 'blind_iaido' && player.iaidoStance) iaidoParry(cands.slice(0, parried));
    }
    if (w.curse === 'madness' && player.attackCount % 3 === 0) {
      // 세 번째 공격마다 추가 참격 — 대상 위치에 같은 판정 섹터(참격 반경 78·각 2.4)로 적중
      const tgt = nearestEnemy(pc.x, pc.y, 420);
      if (tgt) {
        const pa = rand(0, 6.28), tx = tgt.x, ty = tgt.y - 18;
        fx.push({ type: 'slash', style: 'greatsword', x: tx, y: ty, aim: pa, range: 78, arc: 2.4, t: 0, dur: 0.24, col: '#c59bff', r: 3, dir: swingDir, swingDur: 0.12 });
        for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); if (sectorHitsCircle(tx, ty, pa, 78, 2.4, hp.x, hp.y, hp.r)) damageEnemy(e, calcDamage(W.dmg) * 0.8, { crit: false, kb: 40, kbA: pa, col: '#c59bff' }); }
      }
    }
  } else if (w.type === 'shotgun') {
    const n = W.pellets;
    const barrel = 26;
    const ox = pc.x + Math.cos(aim) * barrel, oy = pc.y + Math.sin(aim) * barrel;
    for (let i = 0; i < n; i++) {
      const a = aim + (i - (n - 1) / 2) * (W.spread / n) + rand(-.03, .03);
      shoot({ x: ox, y: oy, ang: a, spd: W.pspd * rand(.9, 1.08), dmg: dmgBase, type: 'pellet', range: W.range, crit, kb: W.kb, col, rarity: w.rarity });
    }
    player.swingArc = 0;
    sfx('gun');
    fx.push(muzzleFx('shotgun', ox, oy, aim));
    smokePuff(ox + Math.cos(aim) * 8, oy + Math.sin(aim) * 8, 2, '#4a4038', 8);
    sparks(ox + Math.cos(aim) * 8, oy + Math.sin(aim) * 8, 4, '#ffd76b', aim, 0.5, 1.0);
    App.shake = Math.max(App.shake, 1.6);
    player.recoilT = player.recoilDur = 0.17;
    shellEject(pc.x, pc.y, aim);
  } else if (w.type === 'flamer') {
    player.swingArc = 0;
    sfx('flame');
    fx.push({ type: 'flamecone', x: pc.x, y: pc.y, aim, range: W.range, arc: W.arc, t: 0, dur: 0.24, col: '#ff8a3a', seed: (uid * 13) % 100 });
    if (Math.random() < 0.6) embers(pc.x + Math.cos(aim) * rand(40, 120), pc.y + Math.sin(aim) * rand(40, 120), 2, '#ff9a2e', 16);
    for (const e of enemies) {
      if (e.dead) continue;
      const hp = enemyHit(e);
      if (sectorHitsCircle(pc.x, pc.y, aim, W.range, W.arc, hp.x, hp.y, hp.r)) damageEnemy(e, dmgBase, hOpt(Math.atan2(hp.y - pc.y, hp.x - pc.x), { kb: 6 }));
    }
  } else {
    // projectile weapons — 무기별 시작점·총구 이펙트·탄 형태가 모두 분리된다
    player.swingArc = 0;
    sfx({ revolver: 'gun', musket: 'gun', crossbow: 'crossbow', harpoon: 'throw', throwing_axes: 'throw', bone_staff: 'cast', grimoire: 'cast', tarot: 'cast',
      horn_cannon: 'gun', kaleidoscope: 'cast', leech_hive: 'throw', gatling: 'gun', chakram: 'throw', bone_boomerang: 'throw', halo_wheel: 'cast' }[w.type] || 'gun');
    player.recoilT = player.recoilDur = w.type === 'musket' ? 0.22 : (w.type === 'revolver' ? 0.15 : (w.type === 'gatling' ? 0.05 : 0.12));
    const barrel = { revolver: 22, musket: 34, crossbow: 24, harpoon: 12, throwing_axes: 10, bone_staff: 24, grimoire: 18, tarot: 18,
      horn_cannon: 28, kaleidoscope: 18, leech_hive: 16, gatling: 30, chakram: 14, bone_boomerang: 12, halo_wheel: 26 }[w.type] || 20;
    const mk = (a, extra) => {
      const bx = pc.x + Math.cos(a) * barrel, by = pc.y + Math.sin(a) * barrel;
      shoot(Object.assign({ x: bx, y: by, ang: a, spd: W.pspd, dmg: dmgBase, type: w.type, range: W.range, crit, kb: W.kb || 20, col, homing: W.homing || 0, bounce: W.bounce || 0, pull: W.pull || 0, rarity: w.rarity, curse: w.curse || null, pierce: W.pierce || 1,
        grow: W.grow ? 54 : 0, maxR: W.grow ? 56 : 0, leech: W.leech ? 1 : 0, chain: W.chain || 0,
        boomerang: W.boomerang ? 1 : 0, spinBack: W.spinBack || 0, curve: W.curve ? 1 : 0, curveDir: (player.swingDir || 1) }, extra || {}));
    };
    if (w.type === 'grimoire') {
      for (let i = 0; i < W.bolts; i++) { const a = aim + (i - 1) * W.spread; mk(a); }
      fx.push(muzzleFx('grimoire', pc.x + Math.cos(aim) * barrel, pc.y + Math.sin(aim) * barrel, aim));
    } else if (w.type === 'tarot') {
      const ta = aim + rand(-.06, .06); mk(ta);
      fx.push(muzzleFx('tarot', pc.x + Math.cos(ta) * barrel, pc.y + Math.sin(ta) * barrel, ta));
    } else if (w.type === 'bone_staff') {
      mk(aim);
      const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel;
      fx.push(muzzleFx('bone', bx, by, aim));
      sparks(bx, by, 3, '#c59bff', aim, 0.6, 0.9);
    } else if (w.type === 'musket') {
      const ma = aim + rand(-.012, .012); mk(ma); App.shake = Math.max(App.shake, 2.6); App.hitstop = Math.max(App.hitstop, 0.016);
      const bx = pc.x + Math.cos(ma) * barrel, by = pc.y + Math.sin(ma) * barrel;
      fx.push(muzzleFx('musket', bx, by, ma));
      smokePuff(bx + Math.cos(ma) * 6, by + Math.sin(ma) * 6, 4, '#6a5a48', 11);
      sparks(bx + Math.cos(ma) * 6, by + Math.sin(ma) * 6, 7, '#ffe6a8', ma, 0.45, 1.3);
      shellEject(pc.x, pc.y, ma);
    } else if (w.type === 'crossbow') {
      const ca = aim + rand(-.015, .015); mk(ca);
      App.shake = Math.max(App.shake, 0.5);
      const bx = pc.x + Math.cos(ca) * barrel, by = pc.y + Math.sin(ca) * barrel;
      fx.push(muzzleFx('crossbow', bx, by, ca));
      sparks(bx, by, 2, '#c59bff', ca, 0.35, 0.7);
    } else if (w.type === 'revolver') {
      const ra = aim + rand(-.025, .025); mk(ra);
      App.shake = Math.max(App.shake, 0.7);
      const bx = pc.x + Math.cos(ra) * barrel, by = pc.y + Math.sin(ra) * barrel;
      fx.push(muzzleFx('revolver', bx, by, ra));
      smokePuff(bx + Math.cos(ra) * 4, by + Math.sin(ra) * 4, 1, '#5a4c40', 6);
      shellEject(pc.x, pc.y, ra);
    } else if (w.type === 'harpoon') {
      mk(aim);
      sparks(pc.x + Math.cos(aim) * barrel, pc.y + Math.sin(aim) * barrel, 3, col, aim, 0.3, 0.8);
      dustPuff(pc.x - Math.cos(aim) * 6, pc.y - 1, 1, { ang: aim + Math.PI, power: 0.45, size: 4 });
    } else if (w.type === 'throwing_axes') {
      mk(aim + rand(-.02, .02));
      dustPuff(pc.x - Math.cos(aim) * 4, pc.y - 1, 1, { ang: aim + Math.PI, power: 0.5, size: 4 });
    } else if (w.type === 'horn_cannon') {
      /* v2.4.0 비명의 나팔포 — 점점 넓어지며 관통하는 붉은 음파 고리 */
      mk(aim);
      const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel;
      fx.push(muzzleFx('horn', bx, by, aim));
      fx.push({ type: 'ring', x: bx, y: by, t: 0, dur: 0.32, r0: 8, r1: 52, col: '#ff3a5a' });
      sparks(bx, by, 7, '#ff8a7a', aim, 0.5, 1.1);
      App.shake = Math.max(App.shake, 1.6);
    } else if (w.type === 'kaleidoscope') {
      /* v2.4.0 굴절 만화경 — 프리즘 구체 발사 */
      mk(aim + rand(-.012, .012));
      const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel;
      fx.push(muzzleFx('kaleido', bx, by, aim));
      sparks(bx, by, 5, '#8fe8ff', aim, 0.7, 1.0);
      App.shake = Math.max(App.shake, 0.8);
    } else if (w.type === 'leech_hive') {
      /* v2.4.0 기생 혈포대 — 살아있는 피거머리 발사 */
      mk(aim + rand(-.025, .025));
      const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel;
      fx.push(muzzleFx('leech', bx, by, aim));
      bloodBurst(bx, by, 3, aim, '#c2282f', 0.5);
      App.shake = Math.max(App.shake, 0.9);
    } else if (w.type === 'chakram') {
      /* v2.5.3 혈월 차크람 — 일직선 관통 → 최대 사거리에서 0.3초 회전 → 회수 (왕복 2타 + 출혈) */
      mk(aim);
      const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel;
      fx.push(muzzleFx('chakram', bx, by, aim));
      sparks(bx, by, 6, '#ff5a5a', aim, 0.8, 1.0);
      App.shake = Math.max(App.shake, 1.2);
    } else if (w.type === 'bone_boomerang') {
      /* v2.5.3 뼈톱 부메랑 — 곡선 궤적으로 다수 적을 훑고 돌아오는 부메랑 + 출혈 */
      mk(aim + rand(-.02, .02));
      const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel;
      fx.push(muzzleFx('boomerang', bx, by, aim));
      dustPuff(pc.x - Math.cos(aim) * 4, pc.y - 1, 1, { ang: aim + Math.PI, power: 0.5, size: 4 });
      App.shake = Math.max(App.shake, 0.9);
    } else if (w.type === 'halo_wheel') {
      /* v2.5.9 성흔의 만다라 광륜 — 회전하는 황금 성흔 고리 발사체 */
      mk(aim + rand(-.015, .015));
      const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel;
      fx.push(muzzleFx('halo', bx, by, aim));
      fx.push({ type: 'ring', x: bx, y: by, t: 0, dur: 0.3, r0: 6, r1: 34, col: '#ffe08a', flat: 1 });
      sparks(bx, by, 5, '#fff2b4', aim, 0.6, 1.0);
      App.shake = Math.max(App.shake, 0.8);
    } else if (w.type === 'gatling') {
      /* v2.4.0 태엽 개틀링 — 초고속 연사 (연사 중 이동속도 감소) */
      mk(aim + rand(-.055, .055));
      const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel;
      fx.push(muzzleFx('gatling', bx, by, aim));
      sparks(bx, by, 2, '#ffe6a8', aim, 0.45, 0.8);
      App.shake = Math.max(App.shake, 0.45);
      player.buffs.gatlingSpin = (typeof GATLING_CFG !== 'undefined') ? GATLING_CFG.spinKeep : 0.35;
      if (Math.random() < 0.3) { smokePuff(bx + Math.cos(aim) * 4, by + Math.sin(aim) * 4, 1, '#5a4c40', 5); shellEject(pc.x, pc.y, aim); }
    } else {
      mk(aim + rand(-.025, .025));
      fx.push(muzzleFx('revolver', pc.x + Math.cos(aim) * 20, pc.y + Math.sin(aim) * 20, aim));
    }
  }
  if (isDoubleRoll) {
    // 쌍둥이 칼날 — 0.09초 뒤 같은 공격을 62% 위력으로 한 번 더 (탄약·쿨 소모 없음)
    player.echoQ = player.echoQ || [];
    player.echoQ.push({ t: 0.09, wtype: w.type, dmg: dmgBase * 0.62, crit, aim: aim, arc: W.arc || 0, range: W.range });
  }
  if (W.mag != null && player.ammo <= 0) startReload();
  updateSlotAmmo();
  /* v2.5.2 파티 — 내 공격(무기·각도·스윙 방향)을 이벤트성으로 알려 원격 파티원 화면에 공격 모션·검기·탄환을 재생시킨다 (판정은 각자 로컬/기존 dmg 로만 — 중복 피해 없음) */
  if (typeof partyOnAttack === 'function') partyOnAttack(w, aim, { crit: crit, dir: player.swingDir || 1 });
}
/* v2.2 쌍둥이 칼날 저주 후속타 — 같은 자세·방향으로 한 번 더 타격 */
function applyCurseEcho(q) {
  if (!player || !q) return;
  const aim = q.aim != null ? q.aim : player.aim;
  const pc = { x: player.x + Math.cos(aim) * 4, y: player.y - 28 + Math.sin(aim) * 4 };
  const wdef = WTYPES[q.wtype] || {};
  addText(player.x, player.y - 104, '2연타!', '#d9c2ff', false);
  if (wdef.cat === 'melee' || q.wtype === 'whip' || q.wtype === 'halberd' || q.wtype === 'flamer') {
    const range = q.range || wdef.range || 90, arc = q.arc || wdef.arc || 1.2;
    fx.push({ type: 'slash', style: (WEAPON_FX[q.wtype] || {}).style || 'greatsword', x: pc.x, y: pc.y, aim, range, arc, t: 0, dur: 0.2, col: (WEAPON_FX[q.wtype] || {}).col || '#d9c2ff', col2: '#5a3a8a', r: 2, wtype: q.wtype, dir: -player.swingDir || 1, swingDur: 0.12 });
    for (const e of enemies) {
      if (e.dead) continue;
      const hp = enemyHit(e);
      if (sectorHitsCircle(pc.x, pc.y, aim, range, arc, hp.x, hp.y, hp.r)) damageEnemy(e, q.dmg, { crit: q.crit, kb: 20, kbA: Math.atan2(hp.y - pc.y, hp.x - pc.x), col: '#d9c2ff', wfx: WEAPON_FX[q.wtype], wtype: q.wtype });
    }
    App.shake = Math.max(App.shake, 2.2);
  } else {
    const bx = pc.x + Math.cos(aim) * 16, by = pc.y + Math.sin(aim) * 16;
    const ptype = q.wtype === 'shotgun' ? 'pellet' : q.wtype;
    shoot({ x: bx, y: by, ang: aim, spd: wdef.pspd || 820, dmg: q.dmg, type: ptype, range: (q.range || wdef.range || 300), crit: q.crit, kb: wdef.kb || 20, col: (WEAPON_FX[q.wtype] || {}).col || '#d9c2ff' });
    fx.push({ type: 'muzzle', kind: 'revolver', x: bx, y: by, ang: aim, t: 0, dur: 0.1, col: (WEAPON_FX[q.wtype] || {}).col || '#d9c2ff' });
  }
}
/* v2.5.3 눈알 룬 사슬낫 2단 — 낫 베기 직후 이어지는 중거리 사슬 연장 궤적 타격 (출혈) */
function applyChainStage(q) {
  if (!player || !q) return;
  const aim = q.aim != null ? q.aim : player.aim;
  const pc = { x: player.x + Math.cos(aim) * 4, y: player.y - 28 + Math.sin(aim) * 4 };
  const range = q.range, arc = q.arc;
  fx.push({ type: 'slash', style: 'whip', x: pc.x, y: pc.y, aim: aim, range: range, arc: arc, t: 0, dur: 0.22, col: '#ff5a5a', col2: '#7a1018', r: 2, wtype: 'kusarigama', dir: -(player.swingDir || -1), swingDur: 0.12 });
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (sectorHitsCircle(pc.x, pc.y, aim, range, arc, hp.x, hp.y, hp.r)) {
      applyBleed(e, 2.5, 2.2);
      damageEnemy(e, q.dmg, { crit: false, kb: 40, kbA: aim, col: '#ff5a5a', wfx: WEAPON_FX.kusarigama, wtype: 'kusarigama' });
    }
  }
  sparks(pc.x + Math.cos(aim) * range * 0.8, pc.y + Math.sin(aim) * range * 0.8, 4, '#ff8a8a', aim, 1.0, 1.0);
}
/* ---------------- v2.5.4 고딕 대가위 중앙선 X자 섬광 · 저주 재단사 Q 「싹둑 난도질」 ---------------- */
/* 중앙선(스위트스팟) 적중 순간 진홍 X자 섬광 (big = Q 마지막 4타 거대 백금-진홍 X자 일섬 폭발) */
function shearsSweetFx(x, y, aim, big) {
  const R = big ? 86 : 40, arc = big ? 0.62 : 0.5, dur = big ? 0.42 : 0.26;
  const c0 = big ? [['#fff2e8', '#ff8a8a'], ['#ff2a3a', '#5a0a14']] : [['#ff2a3a', '#5a0a14'], ['#ffd0d6', '#7a1018']];
  /* big = 백금(shears: steel 팔레트) + 진홍(katana: blood 팔레트) X자 일섬 · 일반 중앙선 섬광 = 진홍 X자 */
  const st0 = big ? ['shears', 'katana'] : ['katana', 'katana'];
  for (let i = 0; i < 2; i++) {
    fx.push({ type: 'slash', style: st0[i], x: x, y: y, aim: aim + (i === 0 ? Math.PI * 0.25 : -Math.PI * 0.25), range: R, arc: arc, t: -i * 0.03, dur: dur, col: c0[i][0], col2: c0[i][1], r: 3, wtype: 'giant_shears', heavy: true, dir: i ? -1 : 1, swingDur: dur * 0.5 });
  }
  fx.push({ type: 'ring', x: x, y: y, t: 0, dur: dur * 0.9, r0: big ? 10 : 5, r1: big ? R * 1.15 : R * 0.9, col: big ? '#ff2a3a' : '#ff4a5a', flat: 1 });
  sparks(x, y, big ? 16 : 6, big ? '#ffd0d0' : '#ff6a7a', aim, big ? 1.5 : 1.0, big ? 1.3 : 0.95);
  if (big) { fx.push({ type: 'shockwave', x: x, y: y, t: 0, dur: 0.5, r0: 14, r1: R * 1.2, col: '#ff3a4a', flat: 1 }); bloodBurst(x, y, 16, aim, '#c2282f', 1.25); }
}
/* Q 1타 판정 — 전방 부채꼴 R124·1.35rad, 청·홍 초승달 교대 가위질, 피격 적 붉은 실 꿰매 둔화(2.5초), 중앙선 스위트스팟. idx 3(마지막 4타)은 거대 X자 일섬 폭발 */
function shearsQHit(idx) {
  const q = player && player.shearsQ; if (!q) return;
  const C = (typeof SHEARS_CFG !== 'undefined') ? SHEARS_CFG : { sweetArc: 0.34, sweetMul: 1.35, sweetCritAdd: 0.50, qHits: 4, qInterval: 0.10, qRange: 124, qArc: 1.35, qMul: 0.42, qAdd: 3, qSlow: 2.5, bleed: [2.5, 2.2] };
  const aim = q.aim, pc = { x: player.x + Math.cos(aim) * 4, y: player.y - 28 + Math.sin(aim) * 4 };
  const R = q.R, ARC = q.ARC, last = idx >= C.qHits - 1;
  const col = idx % 2 ? '#ff3a4a' : '#8fe6ff', col2 = idx % 2 ? '#5a0a14' : '#123a5a', dir = idx % 2 ? -1 : 1;
  /* 청·홍 초승달 궤적 — 짝수 타 청빙(shears_ice: frost 팔레트) · 홀수 타 진홍(shears_blood: blood 팔레트) 메인 호 + 반대 방향 교차 호(가위질) */
  const qStyle = idx % 2 ? 'shears_blood' : 'shears_ice';
  fx.push({ type: 'slash', style: qStyle, x: pc.x, y: pc.y, aim: aim, range: R, arc: ARC, t: 0, dur: last ? 0.30 : 0.20, col: col, col2: col2, r: 3, wtype: 'giant_shears', heavy: true, dir: dir, swingDur: last ? 0.16 : 0.08 });
  fx.push({ type: 'slash', style: qStyle, x: pc.x, y: pc.y, aim: aim, range: R, arc: +(ARC * 0.56).toFixed(3), t: -0.02, dur: last ? 0.28 : 0.18, col: idx % 2 ? '#ffd0d6' : '#e6f6ff', col2: col2, r: 3, wtype: 'giant_shears', heavy: true, dir: -dir, swingDur: last ? 0.14 : 0.07 });
  const cm = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const critExtra = (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1);
  const base = calcDamage(q.dmgV * C.qMul + C.qAdd);
  const strands = [];
  let hits = 0, sweetHit = null;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (!sectorHitsCircle(pc.x, pc.y, aim, R, ARC, hp.x, hp.y, hp.r)) continue;
    const ka = Math.atan2(hp.y - pc.y, hp.x - pc.x);
    const ad = Math.abs(Math.atan2(Math.sin(ka - aim), Math.cos(ka - aim)));
    const sweet = ad <= C.sweetArc;
    const crit = Math.random() < critChance();
    let d = base * (crit ? cm * critExtra : 1);
    if (sweet) { d *= C.sweetMul; if (crit) d *= (cm + C.sweetCritAdd) / cm; }
    applyBleed(e, C.bleed[0], C.bleed[1]);
    /* 붉은 실로 꿰매 둔화 — 피격 적 2.5초 둔화 */
    e.slow = Math.max(e.slow || 0, C.qSlow);
    damageEnemy(e, d, { crit: crit, kb: 30, kbA: aim, col: col, wfx: WEAPON_FX.giant_shears, wtype: 'giant_shears', sweet: sweet });
    strands.push([hp.x, hp.y - hp.r * 0.5]);
    addText(e.x + rand(-8, 8), e.y - e.r - 34, '꿰매짐 · 둔화', '#ff8aa0', false);
    if (sweet) { addText(e.x + rand(-6, 6), e.y - e.r - 48, '중앙선!', '#ff8a92', false); if (!sweetHit) sweetHit = [hp.x, hp.y - hp.r * 0.5]; }
    hits++;
  }
  /* 붉은 실 꿰매기 — 피격 적마다 핏빛 실가닥이 뻗어 묶는다 */
  if (strands.length) fx.push({ type: 'thread', x: pc.x, y: pc.y, strands: strands, t: 0, dur: 0.42, col: '#ff2a3a' });
  if (sweetHit) shearsSweetFx(sweetHit[0], sweetHit[1], aim, false);
  if (last) {
    /* 마지막 4타 — 중앙선을 가르는 거대 백금-진홍 X자 일섬 폭발 */
    const ex = clamp(pc.x + Math.cos(aim) * (R * 0.62), ROOM.F.x1 + 30, ROOM.F.x2 - 30), ey = clamp(pc.y + Math.sin(aim) * (R * 0.62) + 4, ROOM.F.y1 + 30, ROOM.F.y2 - 30);
    shearsSweetFx(ex, ey, aim, true);
    fx.push({ type: 'explosion', x: ex, y: ey, t: 0, dur: 0.4, r: 118, col: '#ff3a4a' });
    App.shake = Math.max(App.shake, 10); App.hitstop = Math.max(App.hitstop, 0.045);
  }
  if (hits > 0) App.shake = Math.max(App.shake, 2.4);
}
/* ============================================================
   v2.5.6 신규 6직업 Q 스킬 — 참상의 서약 기사 · 검은 뿔 폴암 기사 · 맹인 납도 검객 · 괴물 도축자 · 핏빛 광투사 · 가면 무도회 결투사
   ============================================================ */
/* ① 참상의 서약 기사 — 피의 성창 투창: 착탄 지점 핏빛 충격파 + 창가시 솟구침 + 범위 내 적 3초간 붉은 사슬 속박(이동 정지) & 출혈 */
function lanceQImpact(q) {
  const C = (typeof LANCE_CFG !== 'undefined') ? LANCE_CFG : { r: 108, dmgMul: 1.55, add: 12, root: 3.0, bleed: [4.0, 3.2], kb: 130 };
  const tx = q.tx, ty = q.ty, R = C.r;
  fx.push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.5, r0: 16, r1: R, col: '#ff3a4a', flat: 1 });
  fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.46, r0: 12, r1: R, col: '#ff5a6a', flat: 1 });
  fx.push({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.42, r: R, col: '#ff3a4a' });
  fx.push({ type: 'crack', x: tx, y: ty, r: Math.round(R * 0.92), t: 0, dur: 0.8, col: '#ff3a4a', seed: (uid * 29) % 1000 });
  fx.push({ type: 'thornring', x: tx, y: ty, t: 0, dur: 0.52, r0: 14, r1: R * 0.96 });
  dustPuff(tx, ty, 8, { power: 1.2, size: 12 }); bloodBurst(tx, ty, 22, null, '#c2282f', 1.5); sparks(tx, ty, 14, '#ff8a8a', null, 1.6, 1.25);
  const strands = []; let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - tx, hp.y - ty) < R + hp.r) {
      applyBleed(e, C.bleed[0], C.bleed[1]);
      e.root = Math.max(e.root || 0, C.root);   // 3초간 붉은 사슬 속박 — 이동 정지
      damageEnemy(e, calcDamage(q.dmgV * C.dmgMul + C.add), { crit: Math.random() < critChance(), kb: C.kb, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: '#ff4a5a', hit: 'pierce', wtype: 'spiral_lance' });
      strands.push({ x: hp.x, y: hp.y - hp.r * 0.5 });
      if (!e.dead) addText(e.x + rand(-6, 6), e.y - e.r - 36, '사슬 속박 3초', '#ff8a92', false);
      hits++;
    }
  }
  if (strands.length) fx.push({ type: 'thread', x: tx, y: ty, strands: strands, t: 0, dur: 0.55, col: '#ff2a3a' });
  addText(tx, ty - R * 0.7, '피의 성창' + (hits ? ' · ' + hits + '명 속박' : ''), '#ff6a6a', true);
  if (hits) { App.shake = Math.max(App.shake, 9); App.hitstop = Math.max(App.hitstop, 0.045); }
}
/* ② 검은 뿔 폴암 기사 — 쌍월 파천참: 360° 회전 베기 후 전방 지면에 거대 초승달 파쇄 폭발(광역 넉백 + 강출혈) */
function cleaveQImpact(q) {
  const C = (typeof CLEAVE_CFG !== 'undefined') ? CLEAVE_CFG : { R: 146, arc: 1.25, mul: 1.35, add: 10, bleed: [4.5, 3.4], kb: 300 };
  const ex = q.ex, ey = q.ey, aim = q.aim, R = C.R, ARC = C.arc;
  fx.push({ type: 'shockwave', x: ex, y: ey, t: 0, dur: 0.48, r0: 16, r1: R, col: '#ffb14a', flat: 1 });
  fx.push({ type: 'ring', x: ex, y: ey, t: 0, dur: 0.42, r0: 14, r1: R, col: '#ff8a4a', flat: 1 });
  fx.push({ type: 'crack', x: ex, y: ey, r: Math.round(R * 0.95), t: 0, dur: 0.85, col: '#ffb14a', seed: (uid * 41) % 1000 });
  dustPuff(ex, ey, 9, { power: 1.35, size: 13 });
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (sectorHitsCircle(ex, ey, aim, R, ARC, hp.x, hp.y, hp.r)) {
      applyBleed(e, C.bleed[0], C.bleed[1]);
      damageEnemy(e, calcDamage(q.dmgV * C.mul + C.add), { crit: Math.random() < critChance(), kb: C.kb, kbA: aim, col: '#ff8a4a', hit: 'slash', wtype: 'double_halberd' });
      bloodBurst(hp.x, hp.y, 8, aim, '#c2282f', 1.2);
      hits++;
    }
  }
  addText(ex, ey - 60, '파천참!' + (hits ? ' · ' + hits + '명' : ''), '#ffb14a', true);
  App.shake = Math.max(App.shake, 11); App.hitstop = Math.max(App.hitstop, 0.05);
}
/* ③ 맹인 납도 검객 — 심안 발도 · 납도: 발도 태세 중 벤 적 표식·패링 지점 기록 → 납도 시 참격 일제 폭발(패링 성공 시 피해 대폭 증가) → 납도 후 쿨 시작 */
function iaidoMark(e) {
  const st = player && player.iaidoStance; if (!st || !e || e.dead) return;
  if (st.marks.indexOf(e.uid) < 0) { st.marks.push(e.uid); st.list.push(e); addText(e.x + rand(-6, 6), e.y - e.r - 34, '발도 표식', '#ff8a8a', false); }
}
function iaidoParry(list) {
  const st = player && player.iaidoStance; if (!st) return;
  for (const pj of list) { if (pj && st.parries.length < 8) st.parries.push({ x: pj.x, y: pj.y }); }
}
function iaidoSheath() {
  const st = player && player.iaidoStance; if (!st) return;
  player.iaidoStance = null;
  const C = (typeof IAIDO_CFG !== 'undefined') ? IAIDO_CFG : { mul: 1.25, add: 10, parryBase: 1.5, parryPer: 0.5, parryMax: 3.0, parryFxR: 66, bleed: [3.5, 2.8], burstR: 74 };
  const lv = st.lv != null ? st.lv : (player.level || 1);
  player.skillCd = skillCdMax('blind_iaido', lv);   // 납도 후 쿨타임 시작
  const nP = Math.min(8, st.parries.length);
  const pmul = nP > 0 ? Math.min(C.parryMax, C.parryBase + C.parryPer * nP) : 1;   // 패링 성공 시 피해 대폭 증가 (1회 2.0× → 3회↑ 3.0×)
  sfx('parry'); sparks(player.x, player.y - 30, 10, '#fff2c4', null, 1.3, 1.0);
  fx.push({ type: 'ring', x: player.x, y: player.y - 26, t: 0, dur: 0.3, r0: 8, r1: 62, col: '#ffe6a8', flat: 1 });
  addText(player.x, player.y - 100, '찰컥 — 납도!' + (nP ? ' · 패링 ' + nP + '발 (' + pmul.toFixed(1) + '×)' : ''), '#ffe6a8', true);
  let hits = 0, parries = 0;
  for (const e of st.list) {
    if (!e || e.dead) continue;
    const hp = enemyHit(e);
    const a = Math.atan2(hp.y - (player.y - 28), hp.x - player.x) + rand(-0.3, 0.3);
    fx.push({ type: 'slash', style: 'katana', x: hp.x, y: hp.y, aim: a, range: C.burstR, arc: 1.05, t: 0, dur: 0.26, col: '#ff3a4a', col2: '#5a0a14', r: 3, wtype: 'parry_katana', heavy: true, dir: 1, swingDur: 0.14 });
    fx.push({ type: 'slash', style: 'katana', x: hp.x, y: hp.y, aim: a + Math.PI * 0.72, range: C.burstR * 0.8, arc: 0.85, t: -0.03, dur: 0.24, col: '#ffd0d6', col2: '#7a1018', r: 3, wtype: 'parry_katana', heavy: true, dir: -1, swingDur: 0.12 });
    fx.push({ type: 'ring', x: hp.x, y: hp.y, t: 0, dur: 0.26, r0: 6, r1: C.burstR * 0.8, col: '#ff3a4a', flat: 1 });
    applyBleed(e, C.bleed[0], C.bleed[1]);
    damageEnemy(e, calcDamage(st.dmgV * C.mul * pmul + C.add), { crit: Math.random() < critChance(), kb: 70, kbA: a, col: '#ff3a4a', hit: 'slash', wtype: 'parry_katana' });
    bloodBurst(hp.x, hp.y, 8, a, '#c2282f', 1.1);
    hits++;
  }
  for (const p of st.parries) {
    fx.push({ type: 'slash', style: 'katana', x: p.x, y: p.y, aim: rand(0, 6.28), range: C.parryFxR, arc: 1.25, t: 0, dur: 0.28, col: '#ffe6a8', col2: '#7a1018', r: 3, wtype: 'parry_katana', heavy: true, dir: 1, swingDur: 0.12 });
    fx.push({ type: 'ring', x: p.x, y: p.y, t: 0, dur: 0.24, r0: 6, r1: C.parryFxR * 0.8, col: '#ffe6a8', flat: 1 });
    sparks(p.x, p.y, 6, '#fff2c4', null, 1.1, 0.9);
    parries++;
  }
  if (hits || parries) { App.shake = Math.max(App.shake, nP ? 9 : 6); App.hitstop = Math.max(App.hitstop, nP ? 0.05 : 0.03); }

  if (typeof updateHud === 'function') updateHud();
}
/* ④ 괴물 도축자 — 광란의 도축 난도질: 전방 8연속 초고속 교차 난도질(0.06초 간격) + 광역 출혈 + 처치 시 HP 회복 */
function butcherQHit(idx) {
  const q = player && player.butcherQ; if (!q) return;
  const C = (typeof BUTCHER_CFG !== 'undefined') ? BUTCHER_CFG : { hits: 8, interval: 0.06, R: 112, arc: 1.6, mul: 0.30, add: 2, bleed: [3.0, 2.6], heal: 4, kb: 26 };
  const aim = q.aim, pc = { x: player.x + Math.cos(aim) * 4, y: player.y - 28 + Math.sin(aim) * 4 };
  const dir = idx % 2 ? -1 : 1, off = idx % 2 ? 0.16 : -0.16;
  const R = C.R, ARC = C.arc, col = idx % 2 ? '#ff3a4a' : '#ffd0d0', col2 = idx % 2 ? '#5a0a14' : '#7a1018';
  fx.push({ type: 'slash', style: 'cleaver', x: pc.x, y: pc.y, aim: aim + off, range: R, arc: ARC, t: 0, dur: 0.16, col: col, col2: col2, r: 3, wtype: 'cleaver', heavy: true, dir: dir, swingDur: 0.06 });
  fx.push({ type: 'slash', style: 'cleaver', x: pc.x, y: pc.y, aim: aim - off, range: R * 0.86, arc: +(ARC * 0.72).toFixed(3), t: -0.02, dur: 0.14, col: '#fff0e0', col2: '#7a1018', r: 3, wtype: 'cleaver', heavy: true, dir: -dir, swingDur: 0.05 });
  const base = calcDamage(q.dmgV * C.mul + C.add);
  const cm = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const critExtra = (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1);
  let kills = 0, hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (!sectorHitsCircle(pc.x, pc.y, aim, R, ARC, hp.x, hp.y, hp.r)) continue;
    applyBleed(e, C.bleed[0], C.bleed[1]);
    const crit = Math.random() < critChance();
    damageEnemy(e, base * (crit ? cm * critExtra : 1), { crit: crit, kb: C.kb, kbA: aim, col: col, hit: 'slash', wtype: 'cleaver' });
    if (e.dead) kills++;
    hits++;
  }
  if (kills > 0) {
    const heal = C.heal * kills;
    healPlayer(heal);
    addText(player.x, player.y - 96, '도축 흡혈 +' + heal + ' HP', '#9be27a', true);
  }
  if (hits) App.shake = Math.max(App.shake, 2.2);
  if (idx >= C.hits - 1) { addText(player.x, player.y - 104, '광란의 도축 난도질!', '#ff5a5a', true); App.shake = Math.max(App.shake, 7); App.hitstop = Math.max(App.hitstop, 0.035); }
}
/* ⑤ 핏빛 광투사 — 철혈 연타 · 파쇄권: 전방 6연속 주먹 잔상 러시 후 마지막 정권 충격파 폭발(강한 넉백 + 1.2초 기절) */
function brawlerQHit(idx) {
  const q = player && player.brawlerQ; if (!q) return;
  const C = (typeof BRAWLER_CFG !== 'undefined') ? BRAWLER_CFG : { hits: 6, interval: 0.05, R: 90, arc: 0.92, mul: 0.34, add: 2, kb: 8 };
  const aim = q.aim, pc = { x: player.x + Math.cos(aim) * 4, y: player.y - 28 + Math.sin(aim) * 4 };
  const fwd = 28 + (idx % 3) * 10, side = -12 + (idx % 2) * 24;
  const txx = pc.x + Math.cos(aim) * (fwd + 22) - Math.sin(aim) * side, tyy = pc.y + Math.sin(aim) * (fwd + 22) + Math.cos(aim) * side;
  fx.push({ type: 'q_fist', x: txx, y: tyy, ang: aim, t: 0, dur: 0.16, col: idx % 2 ? '#ff8a6a' : '#ff5a4a', s: idx === C.hits - 1 ? 1.25 : 0.95 });
  const base = calcDamage(q.dmgV * C.mul + C.add);
  const cm = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (sectorHitsCircle(pc.x, pc.y, aim, C.R, C.arc, hp.x, hp.y, hp.r)) {
      const crit = Math.random() < critChance();
      damageEnemy(e, base * (crit ? cm : 1), { crit: crit, kb: C.kb, kbA: aim, col: '#ff7a5a', hit: 'blunt', wtype: 'gauntlet' });
    }
  }
  if (idx < C.hits - 1) App.shake = Math.max(App.shake, 1.8);
}
function brawlerQFinal(q) {
  const C = (typeof BRAWLER_CFG !== 'undefined') ? BRAWLER_CFG : { finalR: 118, finalArc: 0.95, finalMul: 1.25, finalAdd: 8, finalKb: 320, stun: 1.2 };
  const aim = q.aim, pc = { x: player.x + Math.cos(aim) * 4, y: player.y - 28 + Math.sin(aim) * 4 };
  const ex = clamp(pc.x + Math.cos(aim) * 64, ROOM.F.x1 + 30, ROOM.F.x2 - 30), ey = clamp(pc.y + Math.sin(aim) * 64, ROOM.F.y1 + 30, ROOM.F.y2 - 30);
  fx.push({ type: 'q_fist', x: ex + Math.cos(aim) * 16, y: ey, ang: aim, t: 0, dur: 0.24, col: '#ff3a3a', s: 1.7 });
  fx.push({ type: 'explosion', x: ex, y: ey, t: 0, dur: 0.4, r: C.finalR, col: '#ff5a4a' });
  fx.push({ type: 'shockwave', x: ex, y: ey, t: 0, dur: 0.46, r0: 14, r1: C.finalR + 14, col: '#ff7a5a', flat: 1 });
  fx.push({ type: 'ring', x: ex, y: ey, t: 0, dur: 0.36, r0: 12, r1: C.finalR, col: '#ffb14a', flat: 1 });
  fx.push({ type: 'crack', x: ex, y: ey, r: Math.round(C.finalR * 0.85), t: 0, dur: 0.7, col: '#ffb14a', seed: (uid * 53) % 1000 });
  dustPuff(ex, ey, 8, { power: 1.3, size: 13 }); sparks(ex, ey, 16, '#ffe6a8', aim, 1.6, 1.3);
  const cm = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const critExtra = (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1);
  const base = calcDamage(q.dmgV * C.finalMul + C.finalAdd);
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (sectorHitsCircle(pc.x, pc.y, aim, C.finalR, C.finalArc, hp.x, hp.y, hp.r)) {
      if (!e.boss) e.stun = Math.max(e.stun || 0, C.stun * (e.elite ? 0.5 : 1));
      const crit = Math.random() < critChance();
      damageEnemy(e, base * (crit ? cm * critExtra : 1), { crit: crit, kb: C.finalKb, kbA: aim, col: '#ff5a4a', hit: 'blunt', wtype: 'gauntlet' });
      addText(e.x + rand(-6, 6), e.y - e.r - 36, e.boss ? '파쇄권!' : '파쇄권 · 기절!', '#ffb14a', false);
    }
  }
  addText(ex, ey - 70, '철혈 연타 · 파쇄권!', '#ffb14a', true);
  App.shake = Math.max(App.shake, 12); App.hitstop = Math.max(App.hitstop, 0.06);
}
/* ⑥ 가면 무도회 결투사 — 심홍 결투 인장: 0.4초 뒤 각인된 모든 적의 심장에 관통 폭발 + 강출혈 */
function roseExplode(e) {
  const C = (typeof ROSE_CFG !== 'undefined') ? ROSE_CFG : { mul: 1.35, add: 10, bleed: [4.0, 3.4], kb: 110 };
  if (!e) return;
  const dmgV = e.roseDmg != null ? e.roseDmg : 20;
  e.roseT = 0; e.roseDmg = null;
  if (e.dead) return;
  const hp = enemyHit(e);
  const crit = Math.random() < critChance();
  const cm = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const critExtra = (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1);
  const a = Math.atan2(hp.y - (player.y - 28), hp.x - player.x);
  applyBleed(e, C.bleed[0], C.bleed[1]);
  damageEnemy(e, calcDamage(dmgV * C.mul + C.add) * (crit ? cm * critExtra : 1), { crit: crit, kb: C.kb, kbA: a, col: '#ff2a5a', hit: 'pierce', wtype: 'rapier' });
  for (let k = 0; k < 2; k++) fx.push({ type: 'slash', style: 'rapier', x: hp.x, y: hp.y, aim: a + (k ? Math.PI * 0.5 : 0) + rand(-0.2, 0.2), range: 72, arc: 0.62, t: -k * 0.02, dur: 0.26, col: k ? '#ff5a8a' : '#ff2a3a', col2: '#5a0a14', r: 3, wtype: 'rapier', heavy: false, dir: k ? -1 : 1, swingDur: 0.1 });
  fx.push({ type: 'ring', x: hp.x, y: hp.y, t: 0, dur: 0.28, r0: 6, r1: 62, col: '#ff2a5a', flat: 1 });
  fx.push({ type: 'hit', x: hp.x, y: hp.y, t: 0, dur: 0.22, col: '#ff5a8a', s: 1.1, k: 'pierce' });
  sparks(hp.x, hp.y, 8, '#ff8ab0', null, 1.2, 1.0); bloodBurst(hp.x, hp.y, 10, a, '#c2282f', 1.2);
}
/* ============================================================
   v2.5.7 2차 신규 5직업 Q 스킬 — 유황 방화광 · 금서 서기관 · 성채 석궁병 · 마탄의 사수 · 중갑 탄약수
   ============================================================ */
/* ⑦ 유황 방화광 — 유황 용광로 폭발: 360° 유황 화염 고리 폭발 + 3초 유황 불장판(0.4초마다 지속 피해·화상·둔화) */
function pyroQCast(aim, dmgV) {
  const C = (typeof PYRO_CFG !== 'undefined') ? PYRO_CFG : { R: 168, mul: 1.35, add: 10, kb: 190, burn: [4.0, 2.8], zoneR: 150, zoneDur: 3.0, zoneTick: 0.4, zoneMul: 0.30, zoneAdd: 2, zoneBurn: [3.2, 2.4], slow: 1.2 };
  const pcx = player.x, pcy = player.y - 28, R = C.R;
  fx.push({ type: 'shockwave', x: pcx, y: pcy, t: 0, dur: 0.5, r0: 22, r1: R, col: '#ffb43a', flat: 1 });
  fx.push({ type: 'ring', x: pcx, y: pcy, t: 0, dur: 0.44, r0: 18, r1: R, col: '#ff8a2a', flat: 1 });
  fx.push({ type: 'q_sulfuring', x: pcx, y: pcy, t: 0, dur: 0.55, r: R });
  fx.push({ type: 'explosion', x: pcx, y: pcy, t: 0, dur: 0.42, r: R * 0.86, col: '#ff9a2e' });
  embers(pcx, pcy, 26, '#ff9a2e', R * 0.6); smokePuff(pcx, pcy, 10, '#4a3a24', 24); sparks(pcx, pcy, 14, '#ffe08a', null, 1.8, 1.3);
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - pcx, hp.y - pcy) < R + hp.r) {
      applyBurn(e, C.burn[0], C.burn[1]);
      damageEnemy(e, calcDamage(dmgV * C.mul + C.add), { crit: Math.random() < critChance(), kb: C.kb, kbA: Math.atan2(hp.y - pcy, hp.x - pcx), col: '#ffb43a', hit: 'flame' });
      hits++;
    }
  }
  zones.push({ x: pcx, y: pcy + 12, r: C.zoneR, t: 0, dur: C.zoneDur, dmg: calcDamage(dmgV * C.zoneMul + C.zoneAdd), tick: 0, iv: C.zoneTick, type: 'sulfurfire', col: '#ff9a2e', burn: C.zoneBurn, slow: C.slow });
  addText(player.x, player.y - 100, '유황 용광로 폭발!' + (hits ? ' · ' + hits + '명' : ''), '#ffb43a', true);

  App.shake = Math.max(App.shake, 11); App.hitstop = Math.max(App.hitstop, 0.05);
}
/* ⑧ 금서 서기관 — 금서 해방 · 심연 촉수: 거대 금서 환영 + 여러 갈래 심연 촉수 강타·출혈·1.8초 속박 */
function scribeQCast(aim, dmgV) {
  const C = (typeof SCRIBE_CFG !== 'undefined') ? SCRIBE_CFG : { R: 172, dist: 92, mul: 1.50, add: 12, bleed: [4.0, 3.2], root: 1.8, kb: 120, tentacles: 7, dur: 1.1 };
  const tx = clamp(player.x + Math.cos(aim) * C.dist, ROOM.F.x1 + 70, ROOM.F.x2 - 70), ty = clamp(player.y + Math.sin(aim) * C.dist, ROOM.F.y1 + 60, ROOM.F.y2 - 50);
  const R = C.R;
  fx.push({ type: 'rune', x: tx, y: ty, r: R * 0.95, t: 0, dur: 1.2, col: '#ff3a5a' });
  fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.5, r0: 20, r1: R, col: '#ff3a5a', flat: 1 });
  fx.push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.5, r0: 18, r1: R, col: '#b14aff', flat: 1 });
  fx.push({ type: 'q_tentacles', x: tx, y: ty, t: 0, dur: C.dur, r: R, n: C.tentacles, seed: (uid * 17) % 1000 });
  fx.push({ type: 'q_tome', x: tx, y: ty - 88, t: 0, dur: 1.1, r: 78 });   /* v2.5.8 — 촉수 다발 위로 떠오르도록 뒤에 push */
  fx.push({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.42, r: R * 0.8, col: '#ff3a6a' });
  bloodBurst(tx, ty, 22, null, '#c2282f', 1.45); smokePuff(tx, ty, 8, '#3a1a4a', 22); sparks(tx, ty, 14, '#ff8ab0', null, 1.7, 1.2);
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - tx, hp.y - ty) < R + hp.r) {
      applyBleed(e, C.bleed[0], C.bleed[1]);
      e.root = Math.max(e.root || 0, C.root);
      damageEnemy(e, calcDamage(dmgV * C.mul + C.add), { crit: Math.random() < critChance(), kb: C.kb, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: '#ff3a6a', hit: 'pierce' });
      if (!e.dead) addText(e.x + rand(-6, 6), e.y - e.r - 36, '촉수 속박 1.8초', '#ff8ab0', false);
      hits++;
    }
  }
  addText(player.x, player.y - 100, '금서 해방 · 심연 촉수!' + (hits ? ' · ' + hits + '명' : ''), '#ff6a8a', true);

  App.shake = Math.max(App.shake, 9); App.hitstop = Math.max(App.hitstop, 0.045);
}
/* ⑨ 성채 석궁병 — 공성 철창포: 거대 공성 철창 직선 관통·강넉백 + 벽/사거리 끝 착탄 시 충격파 파편 광역 폭발 */
function arbalistQCast(aim, dmgV) {
  const C = (typeof ARBALIST_CFG !== 'undefined') ? ARBALIST_CFG : { maxDist: 520, fly: 0.22, pathR: 34, mul: 1.55, add: 12, kb: 320, r: 118, endMul: 1.15, endAdd: 8, endKb: 260 };
  const sx = player.x, sy = player.y - 28, dx = Math.cos(aim), dy = Math.sin(aim);
  const ROOMB = { x1: ROOM.F.x1 + 10, x2: ROOM.F.x2 - 10, y1: ROOM.F.y1 + 12, y2: ROOM.F.y2 - 12 };
  let maxT = C.maxDist;
  if (dx > 1e-4) maxT = Math.min(maxT, (ROOMB.x2 - sx) / dx); else if (dx < -1e-4) maxT = Math.min(maxT, (ROOMB.x1 - sx) / dx);
  if (dy > 1e-4) maxT = Math.min(maxT, (ROOMB.y2 - sy) / dy); else if (dy < -1e-4) maxT = Math.min(maxT, (ROOMB.y1 - sy) / dy);
  maxT = Math.max(40, maxT);
  const ex = clamp(sx + dx * maxT, ROOMB.x1, ROOMB.x2), ey = clamp(sy + dy * maxT, ROOMB.y1, ROOMB.y2);
  const hitWall = maxT < C.maxDist - 0.5;
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    const rx = hp.x - sx, ry = hp.y - sy;
    const t = clamp(rx * dx + ry * dy, 0, maxT);
    const px = sx + dx * t, py = sy + dy * t;
    if (Math.hypot(hp.x - px, hp.y - py) <= C.pathR + hp.r) {
      damageEnemy(e, calcDamage(dmgV * C.mul + C.add), { crit: Math.random() < critChance(), kb: C.kb, kbA: aim, col: '#c59bff', hit: 'pierce' });
      hits++;
    }
  }
  fx.push({ type: 'q_siege', x: sx, y: sy, tx: ex, ty: ey, t: 0, dur: C.fly, col: '#c59bff', wall: hitWall });
  fx.push({ type: 'rune', x: ex, y: ey, r: C.r * 0.8, t: -C.fly, dur: C.fly + 0.4, col: '#9a6bff' });
  player.arbalistQ = { t: C.fly, ex: ex, ey: ey, aim: aim, dmgV: dmgV, wall: hitWall };
  addText(player.x, player.y - 98, '공성 철창포!' + (hits ? ' · ' + hits + '명 관통' : ''), '#c59bff', true);

  App.shake = Math.max(App.shake, 8); App.hitstop = Math.max(App.hitstop, 0.035);
}
function arbalistQImpact(q) {
  const C = (typeof ARBALIST_CFG !== 'undefined') ? ARBALIST_CFG : { r: 118, endMul: 1.15, endAdd: 8, endKb: 260 };
  const ex = q.ex, ey = q.ey, R = C.r;
  fx.push({ type: 'shockwave', x: ex, y: ey, t: 0, dur: 0.48, r0: 16, r1: R, col: '#c59bff', flat: 1 });
  fx.push({ type: 'ring', x: ex, y: ey, t: 0, dur: 0.42, r0: 14, r1: R, col: '#9a6bff', flat: 1 });
  fx.push({ type: 'explosion', x: ex, y: ey, t: 0, dur: 0.4, r: R * 0.86, col: '#c59bff' });
  fx.push({ type: 'crack', x: ex, y: ey, r: Math.round(R * 0.9), t: 0, dur: 0.8, col: '#c59bff', seed: (uid * 47) % 1000 });
  dustPuff(ex, ey, 9, { power: 1.3, size: 13 }); sparks(ex, ey, 18, '#e6d9ff', null, 1.7, 1.35);
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - ex, hp.y - ey) < R + hp.r) {
      damageEnemy(e, calcDamage(q.dmgV * C.endMul + C.endAdd), { crit: Math.random() < critChance(), kb: C.endKb, kbA: q.aim, col: '#9a6bff', hit: 'blunt' });
      hits++;
    }
  }
  addText(ex, ey - 56, '충격파 파편 폭발!' + (hits ? ' · ' + hits + '명' : ''), '#c59bff', true);
  App.shake = Math.max(App.shake, 10); App.hitstop = Math.max(App.hitstop, 0.045);
}
/* ⑩ 마탄의 사수 — 일곱 번째 마탄: 방 안의 적들 사이를 최대 7번 자동 도탄 연쇄 추적 관통, 7번째 타격은 악마 불꽃 광역 폭발 */
function freischutzQCast(aim, dmgV) {
  const C = (typeof FREISCHUTZ_CFG !== 'undefined') ? FREISCHUTZ_CFG : { hits: 7, interval: 0.10, seekR: 460, mul: 0.62, add: 4, finalR: 138, finalMul: 1.45, finalAdd: 14, finalKb: 160 };
  const bx = player.x + Math.cos(aim) * 26, by = player.y - 28 + Math.sin(aim) * 26;
  let tgt = null, bs = 1e9;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    const dx = hp.x - bx, dy = hp.y - by, d = Math.hypot(dx, dy);
    if (d > C.seekR) continue;
    const ad = Math.abs(Math.atan2(Math.sin(Math.atan2(dy, dx) - aim), Math.cos(Math.atan2(dy, dx) - aim)));
    const sc = d + ad * 160;
    if (sc < bs) { bs = sc; tgt = e; }
  }
  fx.push({ type: 'muzzle', x: bx, y: by, ang: aim, t: 0, dur: 0.18, col: '#66c8ff', big: true });
  sparks(bx, by, 10, '#66c8ff', aim, 0.5, 1.3);
  if (!tgt) {
    const tx = clamp(bx + Math.cos(aim) * 300, ROOM.F.x1 + 20, ROOM.F.x2 - 20), ty = clamp(by + Math.sin(aim) * 300, ROOM.F.y1 + 20, ROOM.F.y2 - 20);
    fx.push({ type: 'q_chain', x1: bx, y1: by, x2: tx, y2: ty, t: 0, dur: 0.26, colA: '#66c8ff', colB: '#ff3a4a', idx: 0 });
    addText(player.x, player.y - 98, '일곱 번째 마탄', '#66c8ff', true);

    return;
  }
  player.freischutzQ = { left: C.hits, idx: 0, t: 0.02, px: bx, py: by, dmgV: dmgV, last: null, aim0: aim };
  addText(player.x, player.y - 98, '일곱 번째 마탄!', '#66c8ff', true);

  App.shake = Math.max(App.shake, 7); App.hitstop = Math.max(App.hitstop, 0.03);
}
function freischutzQHit() {
  const q = player && player.freischutzQ; if (!q) return;
  const C = (typeof FREISCHUTZ_CFG !== 'undefined') ? FREISCHUTZ_CFG : { hits: 7, interval: 0.10, seekR: 460, mul: 0.62, add: 4, finalR: 138, finalMul: 1.45, finalAdd: 14, finalKb: 160 };
  const alive = enemies.filter(e => !e.dead);
  let tgt = null, bd = 1e9;
  for (const e of alive) { if (e === q.last) continue; const hp = enemyHit(e); const d = Math.hypot(hp.x - q.px, hp.y - q.py); if (d < bd) { bd = d; tgt = e; } }
  if (!tgt && alive.length) tgt = alive[0];
  if (!tgt) { player.freischutzQ = null; return; }
  const hp = enemyHit(tgt);
  const lastHit = q.idx >= C.hits - 1;
  const colA = q.idx % 2 ? '#ff3a4a' : '#66c8ff', colB = q.idx % 2 ? '#66c8ff' : '#ff3a4a';
  fx.push({ type: 'q_chain', x1: q.px, y1: q.py, x2: hp.x, y2: hp.y, t: 0, dur: 0.24, colA: colA, colB: colB, idx: q.idx, final: lastHit });
  fx.push({ type: 'ring', x: hp.x, y: hp.y, t: 0, dur: 0.26, r0: 6, r1: lastHit ? 60 : 34, col: colA, flat: 1 });
  sparks(hp.x, hp.y, lastHit ? 16 : 7, colA, null, 1.3, 1.15);
  if (lastHit) {
    const R = C.finalR, ex = tgt.x, ey = tgt.y - tgt.r * 0.35;
    fx.push({ type: 'q_devilburst', x: ex, y: ey, t: 0, dur: 0.58, r: R });
    fx.push({ type: 'explosion', x: ex, y: ey, t: 0, dur: 0.42, r: R, col: '#ff3a4a' });
    fx.push({ type: 'shockwave', x: ex, y: ey, t: 0, dur: 0.5, r0: 16, r1: R + 12, col: '#66c8ff', flat: 1 });
    fx.push({ type: 'ring', x: ex, y: ey, t: 0, dur: 0.44, r0: 12, r1: R, col: '#ff3a4a', flat: 1 });
    sparks(ex, ey, 22, '#bfe6ff', null, 1.9, 1.5); smokePuff(ex, ey, 8, '#3a1a2a', 22);
    for (const e of enemies) {
      if (e.dead) continue;
      const eh = enemyHit(e);
      if (Math.hypot(eh.x - ex, eh.y - ey) < R + eh.r) {
        damageEnemy(e, calcDamage(q.dmgV * C.finalMul + C.finalAdd), { crit: Math.random() < critChance(), kb: C.finalKb, kbA: Math.atan2(eh.y - ey, eh.x - ex), col: '#ff3a4a', hit: 'arcane' });
      }
    }
    addText(tgt.x, tgt.y - tgt.r - 52, '일곱 번째 마탄 — 악마 불꽃 폭발!', '#bfe6ff', true);
    App.shake = Math.max(App.shake, 12); App.hitstop = Math.max(App.hitstop, 0.055);
  } else {
    damageEnemy(tgt, calcDamage(q.dmgV * C.mul + C.add), { crit: Math.random() < critChance(), kb: 40, kbA: Math.atan2(hp.y - q.py, hp.x - q.px), col: colA, hit: 'pierce' });
  }
  q.last = tgt; q.px = hp.x; q.py = hp.y; q.idx++; q.left--;
  if (q.left <= 0) player.freischutzQ = null;
}
/* ⑪ 중갑 탄약수 — 과열 탄막 폭풍: 3초간 회전 총열 풀가동 전방 부채꼴 초고속 황동 탄환·붉은 예광탄 난사(탄피·넉백·화상) + 시전 중 피해 35% 감소 */
function heavyGunnerStart(aim, dmgV) {
  const C = (typeof GUNNER_CFG !== 'undefined') ? GUNNER_CFG : { dur: 3.0, iv: 0.055, R: 420, spd: 960, arc: 0.66, mul: 0.20, add: 1, kb: 24, burn: [3.0, 2.0], dr: 0.35 };
  player.gunnerQ = { t: C.dur, dur: C.dur, acc: C.iv, shot: 0, dmgV: dmgV };
  player.buffs.gunnerGuard = C.dur;
  fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.34, r0: 10, r1: 78, col: '#ffd76b', flat: 1 });
  addText(player.x, player.y - 98, '과열 탄막 폭풍! (3초)', '#ffd76b', true);

  App.shake = Math.max(App.shake, 5); App.hitstop = Math.max(App.hitstop, 0.025);
}
function heavyGunnerTick(q, dt) {
  const C = (typeof GUNNER_CFG !== 'undefined') ? GUNNER_CFG : { dur: 3.0, iv: 0.055, R: 420, spd: 960, arc: 0.66, mul: 0.20, add: 1, kb: 24, burn: [3.0, 2.0], dr: 0.35 };
  q.t -= dt; q.acc += dt;
  while (q.acc >= C.iv && q.t > 0) {
    q.acc -= C.iv; q.shot++;
    const aim = player.aim;
    const a = aim + (Math.random() - 0.5) * C.arc;
    const mx = player.x + Math.cos(a) * 30, my = player.y - 28 + Math.sin(a) * 30;
    const hot = q.shot % 3 === 0;
    const pd = calcDamage(q.dmgV * C.mul + C.add);
    const life = C.R / C.spd;
    projectiles.push({ uid: ++uid, x: mx, y: my, ox: mx, oy: my, vx: Math.cos(a) * C.spd, vy: Math.sin(a) * C.spd, ang: a, r: 8, range: C.R, dmg: pd, team: 'p', type: 'gatling', life: life, maxLife: life, pierce: 1, crit: Math.random() < critChance(), kb: C.kb, kbA: a, col: hot ? '#ff5a3a' : '#ffd76b', homing: 0, bounce: 0, pull: 0, rarity: hot ? 2 : 0, curse: null, spin: 0, hitIds: [], seed: rand(0, 9), cardEffect: null, grow: 0, maxR: 0, leech: 0, chain: 0, boom: 0, boomPhase: null, spinBack: 0, curve: 0, curDir: 1, trav: 0, rspd: C.spd, aim0: a, qMoon: 0, qChild: 0, qBurn: C.burn, qTracer: hot ? 1 : 0 });
    fx.push(Object.assign(muzzleFx('gatling', mx, my, a), { col: hot ? '#ff5a3a' : '#ffd76b', t: 0, dur: 0.12, big: q.shot % 6 === 0 }));
    if (q.shot % 2 === 0) shellEject(player.x + Math.cos(a) * 18, player.y - 30, a);
    sparks(mx, my, 2, hot ? '#ff8a6a' : '#ffe6a8', a, 0.28, 0.7);
  }
}

/* ============================================================
   v2.5.9 5대 극단 화신 Q 스킬 — 파괴 · 질풍 · 불멸 · 욕망 · 깨달음
   ============================================================ */
/* ⑫ 파괴의 화신(ruin_avatar) — 대지 붕괴 · 단죄의 일격: 전방 지면 내려찍기 → 거대 붉은 용암 균열·바위 파편 광역 초고딜 + 강넉백 */
function ruinAvatarQCast(aim, dmgV) {
  const C = (typeof RUIN_Q_CFG !== 'undefined') ? RUIN_Q_CFG : { dist: 96, R: 150, mul: 2.0, add: 16, kb: 320, bleed: [3.5, 2.8], riftR: 124 };
  const pcx = player.x, pcy = player.y - 28;
  const tx = clamp(pcx + Math.cos(aim) * C.dist, ROOM.F.x1 + 70, ROOM.F.x2 - 70), ty = clamp(pcy + Math.sin(aim) * C.dist, ROOM.F.y1 + 56, ROOM.F.y2 - 44);
  const R = C.R;
  fx.push({ type: 'q_ruin_slam', x: tx, y: ty, r: R, riftR: C.riftR, t: 0, dur: 1.0, seed: (uid * 23) % 1000 });
  fx.push({ type: 'crack', x: tx, y: ty, r: Math.round(C.riftR), t: 0, dur: 1.0, col: '#ff6a2a', seed: (uid * 37) % 1000 });
  fx.push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.52, r0: 22, r1: R, col: '#ff7a3a', flat: 1 });
  fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.46, r0: 16, r1: R, col: '#ffb14a', flat: 1 });
  fx.push({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.44, r: R * 0.86, col: '#ff6a2a' });
  fx.push({ type: 'slash', style: 'greatsword', x: tx - Math.cos(aim) * 12, y: ty - 26, aim: aim, range: R * 0.8, arc: 1.7, t: 0, dur: 0.30, col: '#ffb14a', col2: '#7a1c10', r: 3, wtype: 'ruin_maul', heavy: true, dir: 1, swingDur: 0.16 });
  embers(tx, ty, 26, '#ff8a2e', R * 0.62); dustPuff(tx, ty + 10, 12, { power: 1.5, size: 14 }); sparks(tx, ty, 18, '#ffe08a', null, 1.8, 1.35);
  smokePuff(tx, ty, 10, '#3a2420', 26);
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    const d = Math.hypot(hp.x - tx, hp.y - ty);
    if (d < R + hp.r) {
      const close = d < C.riftR + hp.r;
      applyBleed(e, C.bleed[0], C.bleed[1]);
      damageEnemy(e, calcDamage((dmgV * C.mul + C.add) * (close ? 1.15 : 1.0)), { crit: Math.random() < critChance(), kb: C.kb, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: '#ff8a3a', hit: 'blunt', wtype: 'ruin_maul' });
      hits++;
    }
  }
  addText(player.x, player.y - 100, '대지 붕괴 · 단죄의 일격!' + (hits ? ' · ' + hits + '명' : ''), '#ffb14a', true);

  App.shake = Math.max(App.shake, 13); App.hitstop = Math.max(App.hitstop, 0.055);
}
/* ⑬ 질풍의 화신(gale_avatar) — 무한 잔영 난무: 5방향 청록 잔영을 남기며 초고속 왕복 횡단, 범위 내 적 5단 베기 + 출혈 */
function galeQHit(idx) {
  const q = player && player.galeQ; if (!q) return;
  const C = (typeof GALE_Q_CFG !== 'undefined') ? GALE_Q_CFG : { R: 138, dirs: 5, hits: 5, interval: 0.055, mul: 0.46, add: 3, bleed: [3.2, 2.6] };
  const pcx = player.x, pcy = player.y - 28, R = q.R || C.R;
  const dirA = q.aim + idx * (Math.PI * 2 / C.dirs);
  fx.push({ type: 'slash', style: 'twin', x: pcx, y: pcy, aim: dirA, range: R, arc: 2.05, t: 0, dur: 0.16, col: idx % 2 ? '#7ff0e6' : '#c8fff8', col2: '#0e5a5e', r: 3, wtype: 'wind_claws', heavy: false, dir: idx % 2 ? 1 : -1, swingDur: 0.07 });
  fx.push({ type: 'q_gale', x: pcx + Math.cos(dirA) * R * 0.56, y: pcy + Math.sin(dirA) * R * 0.56, aim: dirA, t: 0, dur: 0.32, r: R * 0.7, cls: player.cls, idx: idx, h: 96 });
  sparks(pcx + Math.cos(dirA) * R * 0.7, pcy + Math.sin(dirA) * R * 0.7, 4, '#aefcf4', dirA, 0.9, 0.95);
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - pcx, hp.y - pcy) < R + hp.r) {
      applyBleed(e, C.bleed[0], C.bleed[1]);
      damageEnemy(e, calcDamage(q.dmgV * C.mul + C.add), { crit: Math.random() < critChance(), kb: 16, kbA: dirA, col: '#7ff0e6', hit: 'slash', wtype: 'wind_claws' });
    }
  }
}
function galeAvatarQCast(aim, dmgV) {
  const C = (typeof GALE_Q_CFG !== 'undefined') ? GALE_Q_CFG : { R: 138, dirs: 5, hits: 5, interval: 0.055, mul: 0.46, add: 3, bleed: [3.2, 2.6], dash: 54, dashT: 0.10, backT: 0.16 };
  const pcx = player.x, pcy = player.y - 28, R = C.R;
  const dx = Math.cos(aim), dy = Math.sin(aim);
  const x1 = clamp(player.x + dx * C.dash, ROOM.F.x1 + 16, ROOM.F.x2 - 16), y1 = clamp(player.y + dy * C.dash, ROOM.F.y1 + 16, ROOM.F.y2 - 16);
  player.invuln = Math.max(player.invuln || 0, C.dashT + C.backT + 0.12);
  player.galeDash = { phase: 0, t: C.dashT, T: C.dashT, backT: C.backT, x0: player.x, y0: player.y, x1: x1, y1: y1 };
  fx.push({ type: 'ring', x: pcx, y: pcy, t: 0, dur: 0.34, r0: 12, r1: R, col: '#5af0e6', flat: 1 });
  fx.push({ type: 'shockwave', x: pcx, y: pcy, t: 0, dur: 0.42, r0: 18, r1: R + 10, col: '#3ad6d0', flat: 1 });
  for (let i = 0; i < 4; i++) smokePuff(pcx - dx * i * 14, pcy + 4 - dy * i * 8, 1, '#1e4a52', 14);
  player.galeQ = { left: C.hits - 1, t: C.interval, idx: 1, aim: aim, dmgV: dmgV, R: R };
  galeQHit(0);
  addText(player.x, player.y - 98, '무한 잔영 난무!', '#7ff0e6', true);

  App.shake = Math.max(App.shake, 7); App.hitstop = Math.max(App.hitstop, 0.03);
}
/* ⑭ 불멸의 화신(immortal_avatar) — 피의 요새 · 불멸의 포효: 최대 HP 비례 보호막 + 주변 적 강넉백 + 잃은 HP 비례 피의 가시 충격파 폭발 */
function immortalAvatarQCast(aim, dmgV) {
  const C = (typeof IMMORTAL_Q_CFG !== 'undefined') ? IMMORTAL_Q_CFG : { R: 142, shieldPct: 0.30, mul: 1.15, add: 8, lostMul: 1.25, kb: 340, bleed: [3.5, 2.8] };
  const pcx = player.x, pcy = player.y - 28, R = C.R;
  const gain = Math.max(0, Math.round(player.maxHp * C.shieldPct));
  const before = player.rune ? player.rune.hp : 0, after = Math.min(SHIELD_MAX, before + gain);
  if (after > before) player.rune = { hp: after, max: SHIELD_MAX, t: 0 };
  const lost = Math.max(0, player.maxHp - player.hp);
  fx.push({ type: 'thornring', x: pcx, y: pcy, t: 0, dur: 0.56, r0: 22, r1: R, col: '#ff4a4a', clipX: pcx, clipY: pcy, clipR: R });
  fx.push({ type: 'shockwave', x: pcx, y: pcy, t: 0, dur: 0.52, r0: 20, r1: R, col: '#ff3a3a', flat: 1 });
  fx.push({ type: 'ring', x: pcx, y: pcy, t: 0, dur: 0.46, r0: 16, r1: R, col: '#c2282f', flat: 1 });
  fx.push({ type: 'explosion', x: pcx, y: pcy, t: 0, dur: 0.42, r: R * 0.8, col: '#c2282f' });
  bloodBurst(pcx, pcy, 22, null, '#c2282f', 1.45); smokePuff(pcx, pcy, 8, '#3a2020', 22); sparks(pcx, pcy, 14, '#ff9a8a', null, 1.7, 1.2);
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - pcx, hp.y - pcy) < R + hp.r) {
      applyBleed(e, C.bleed[0], C.bleed[1]);
      damageEnemy(e, calcDamage(dmgV * C.mul + C.add + lost * C.lostMul), { crit: Math.random() < critChance(), kb: C.kb, kbA: Math.atan2(hp.y - pcy, hp.x - pcx), col: '#ff4a3a', hit: 'blunt', wtype: 'blood_tower_shield' });
      hits++;
    }
  }
  addText(player.x, player.y - 100, '피의 요새 · 불멸의 포효! 보호막 +' + (after - before), '#ff6a6a', true);

  App.shake = Math.max(App.shake, 11); App.hitstop = Math.max(App.hitstop, 0.045);
}
/* ⑮ 욕망의 화신(desire_avatar) — 욕망의 태엽 슬롯: 1타(즉시) 제단 강림 낙하 충격파 + 2타(0.5초 회전 후) 3릴 멈춤 판정 후속 폭발 */
function desireSlotResult(reels) {
  const C = (typeof DESIRE_Q_CFG !== 'undefined') ? DESIRE_Q_CFG : {};
  const c3 = reels[0] === 'crown' && reels[1] === 'crown' && reels[2] === 'crown';
  const h3 = reels[0] === 'chalice' && reels[1] === 'chalice' && reels[2] === 'chalice';
  const s3 = reels[0] === 'skull' && reels[1] === 'skull' && reels[2] === 'skull';
  const s2 = reels.filter(x => x === 'skull').length === 2 && !s3;
  if (c3) return { kind: 'crown3', mul: C.crownMul != null ? C.crownMul : 2.6, crit: true, coins: C.coins != null ? C.coins : 14, label: '트리플 왕관 잭팟!', col: '#ffe08a', bleed: null, heal: 0, fearCut: 0, mad: 0 };
  if (h3) return { kind: 'chalice3', mul: C.chaliceMul != null ? C.chaliceMul : 1.85, crit: false, coins: 0, label: '트리플 성배!', col: '#ff6a6a', bleed: null, heal: 1, fearCut: C.fearCut != null ? C.fearCut : 10, mad: 0 };
  if (s3) return { kind: 'skull3', mul: C.skull3Mul != null ? C.skull3Mul : 1.65, crit: false, coins: 0, label: '트리플 해골!', col: '#e6dcc2', bleed: C.bleed || [5.0, 3.6], heal: 0, fearCut: 0, mad: 0 };
  if (s2) return { kind: 'skull2', mul: C.skull2Mul != null ? C.skull2Mul : 1.85, crit: false, coins: 0, label: '해골 2일치!', col: '#e6dcc2', bleed: C.bleed || [5.0, 3.6], heal: 0, fearCut: 0, mad: 0 };
  return { kind: 'mismatch', mul: C.mismatchMul != null ? C.mismatchMul : 1.35, crit: false, coins: 0, label: '릴 불일치…', col: '#c9a45c', bleed: null, heal: 0, fearCut: 0, mad: C.madAdd != null ? C.madAdd : 3 };
}
function desireSlotResolve(q) {
  const C = (typeof DESIRE_Q_CFG !== 'undefined') ? DESIRE_Q_CFG : { R2: 150, add2: 10, kb2: 150, healPct: 0.08 };
  if (!q) return;
  const res = desireSlotResult(q.reels || ['crown', 'chalice', 'skull']);
  const tx = q.tx, ty = q.ty, R = q.R || C.R2 || 150, col = res.col;
  fx.push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.5, r0: 18, r1: R, col: col, flat: 1 });
  fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.44, r0: 14, r1: R, col: col, flat: 1 });
  fx.push({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.44, r: R * 0.86, col: col });
  fx.push({ type: 'burst', x: tx, y: ty, r: R, col: col, t: 0, dur: 0.46 });
  if (res.kind === 'crown3') { for (let i = 0; i < 3; i++) fx.push({ type: 'ring', x: tx, y: ty, t: -i * 0.05, dur: 0.5, r0: 20, r1: R * (0.7 + 0.15 * i), col: '#ffe08a', flat: 1 }); embers(tx, ty, 30, '#ffe08a', R * 0.6); }
  if (res.bleed) { fx.push({ type: 'thornring', x: tx, y: ty, t: 0, dur: 0.5, r0: 18, r1: R * 0.92, col: '#e6dcc2', clipX: tx, clipY: ty, clipR: R }); bloodBurst(tx, ty, 18, null, '#c2282f', 1.3); }
  if (res.kind === 'chalice3') sparks(tx, ty, 16, '#ff9a9a', null, 1.6, 1.2);
  let hits = 0;
  const cm = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const critExtra = (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1);
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - tx, hp.y - ty) < R + hp.r) {
      if (res.bleed) applyBleed(e, res.bleed[0], res.bleed[1]);
      let raw = calcDamage(q.dmgV * res.mul + C.add2);
      if (res.crit) raw *= cm * critExtra;
      damageEnemy(e, raw, { crit: res.crit, kb: C.kb2, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: col, hit: 'blunt', wtype: 'avarice_scales' });
      hits++;
    }
  }
  if (res.coins) dropCoins(tx, ty, res.coins);
  if (res.heal) healPlayer(Math.max(1, Math.round(player.maxHp * (C.healPct || 0.08))));
  if (res.fearCut) player.fear = Math.max(0, player.fear - res.fearCut);
  if (res.mad) addMadness(res.mad);
  addText(tx, ty - 84, res.label + ' ×' + res.mul + (res.crit ? ' · 확정 치명!' : ''), col, true);
  addText(player.x, player.y - 100, '욕망의 태엽 슬롯 · ' + res.label, col, true);

  App.shake = Math.max(App.shake, res.crit ? 14 : 9); App.hitstop = Math.max(App.hitstop, res.crit ? 0.06 : 0.03);
}
function desireAvatarQCast(aim, dmgV) {
  const C = (typeof DESIRE_Q_CFG !== 'undefined') ? DESIRE_Q_CFG : { dist: 132, R1: 132, mul1: 1.55, add1: 14, kb1: 50, spin: 0.5, R2: 180, mul2: 1.0, add2: 10, kb2: 150 };
  const pcx = player.x, pcy = player.y - 28;
  const tx = clamp(pcx + Math.cos(aim) * C.dist, ROOM.F.x1 + 70, ROOM.F.x2 - 70), ty = clamp(pcy + Math.sin(aim) * C.dist + 10, ROOM.F.y1 + 90, ROOM.F.y2 - 44);
  const syms = ['crown', 'chalice', 'skull'];
  const reels = [pick(syms), pick(syms), pick(syms)];
  /* 1타(즉시) — 고딕 흑철 태엽 슬롯 제단 강림 낙하 충격파 광역 피해 + 넉백 (v2.6.0: dist 132·제단 r 82 — 지붕까지 화면 안에 다 들어오도록 축소) */
  fx.push({ type: 'q_slot', x: tx, y: ty, t: 0, dur: C.spin + 1.05, r: 82, reels: reels, seed: (uid * 29) % 1000 });
  fx.push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.5, r0: 20, r1: C.R1, col: '#e0b44a', flat: 1 });
  fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.44, r0: 16, r1: C.R1, col: '#ffd76b', flat: 1 });
  fx.push({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.42, r: C.R1 * 0.86, col: '#ffd76b' });
  fx.push({ type: 'crack', x: tx, y: ty, r: Math.round(C.R1 * 0.82), t: 0, dur: 0.85, col: '#e0b44a', seed: (uid * 43) % 1000 });
  dustPuff(tx, ty + 8, 10, { power: 1.3, size: 13 }); sparks(tx, ty, 16, '#ffe08a', null, 1.7, 1.25); smokePuff(tx, ty, 8, '#3a2c1a', 22);
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - tx, hp.y - ty) < C.R1 + hp.r) {
      damageEnemy(e, calcDamage(dmgV * C.mul1 + C.add1), { crit: false, kb: C.kb1, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: '#e0b44a', hit: 'blunt', wtype: 'avarice_scales' });
      hits++;
    }
  }
  player.slotQ = { t: C.spin, tx: tx, ty: ty, dmgV: dmgV, reels: reels, R: C.R2 };
  addText(player.x, player.y - 100, '욕망의 태엽 슬롯!' + (hits ? ' · ' + hits + '명' : ''), '#ffd76b', true);

  App.shake = Math.max(App.shake, 10); App.hitstop = Math.max(App.hitstop, 0.04);
}
/* ⑯ 깨달음의 화신(mind_avatar) — 정화의 천벌: 하늘에서 순백·황금빛 정화 빛기둥·마법진 강림 → 광역 피해·1.5초 기절 + 공포·광기 -15% + 횃불 +35% 회복 */
function mindAvatarQCast(aim, dmgV) {
  const C = (typeof MIND_Q_CFG !== 'undefined') ? MIND_Q_CFG : { dist: 70, R: 140, mul: 1.65, add: 14, stun: 1.5, purity: 15, torchGain: 35 };
  const pcx = player.x, pcy = player.y - 28;
  const tx = clamp(pcx + Math.cos(aim) * C.dist, ROOM.F.x1 + 70, ROOM.F.x2 - 70), ty = clamp(pcy + Math.sin(aim) * C.dist, ROOM.F.y1 + 56, ROOM.F.y2 - 44);
  const R = C.R;
  fx.push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 1.35, col: '#ffe08a', holy: true });
  fx.push({ type: 'q_purify', x: tx, y: ty, r: R, t: 0, dur: 0.95 });
  fx.push({ type: 'pillar', x: tx, y: ty, t: 0, dur: 0.85, w: R * 0.7, col: '#ffe08a' });
  fx.push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.52, r0: 18, r1: R, col: '#ffe08a', flat: 1 });
  fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.46, r0: 14, r1: R, col: '#fff4c8', flat: 1 });
  embers(tx, ty, 24, '#ffe9a0', R * 0.62); sparks(tx, ty, 18, '#fff8e0', null, 1.8, 1.4);
  let hits = 0, stuns = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - tx, hp.y - ty) < R + hp.r) {
      damageEnemy(e, calcDamage(dmgV * C.mul + C.add), { crit: Math.random() < critChance(), kb: 90, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: '#ffe08a', hit: 'arcane', wtype: 'halo_wheel' });
      if (!e.dead && !e.boss) { e.stun = Math.max(e.stun || 0, C.stun * (e.elite ? 0.5 : 1)); stuns++; addText(e.x, e.y - e.r - 34, '기절!', '#ffe9a0', false); }
      hits++;
    }
  }
  const cutF = Math.min(player.fear || 0, C.purity), cutM = Math.min(player.madness || 0, C.purity);
  player.fear = Math.max(0, (player.fear || 0) - cutF); player.madness = Math.max(0, (player.madness || 0) - cutM);
  const beforeTorch = player.torch;
  player.torch = Math.min(100, player.torch + C.torchGain); player.buffs.lightT = Math.max(player.buffs.lightT || 0, 4);
  for (const e of enemies) if (!e.dead && isInDark(e)) e.revealed = 4;
  addText(player.x, player.y - 100, '정화의 천벌!' + (hits ? ' · ' + hits + '명' + (stuns ? ' · 기절 ' + stuns : '') : ''), '#ffe9a0', true);

  App.shake = Math.max(App.shake, 10); App.hitstop = Math.max(App.hitstop, 0.04);
}

/* ============================================================
   v2.6.2 무명의 노기사(nameless_knight) Q 「백전노장의 검무 · 호위 일섬」 — 순수 강철 검술(마법·오라·둥근 돔 금지)
   ① 시전 즉시 반경 150px 적 투사체를 전부 베어 떨어뜨림(상쇄) — 다수의 백철/은빛 검선 호 + 스파크
   ② 조준 방향 짧은 파고들기 + 고속 정밀 연참 (1~2단계 2연참 / 3~4단계 3연속 난무 + 출혈·경직)
   ③ 4초간 호위 태세 — 본인 받는 피해 -35% · 반경 220px 파티원 받는 피해 -25% (파티 동기화는 party.js)
   ============================================================ */
function oathKnightQHit(idx) {
  const q = player && player.oathQ; if (!q) return;
  const C = (typeof OATH_Q_CFG !== 'undefined') ? OATH_Q_CFG : { range: 132, arc: 1.25, mul: 0.62, add: 5, bleed: [3.2, 2.6], stagger: 0.30, kb: 70 };
  const aim = q.aim, pc = { x: player.x + Math.cos(aim) * 4, y: player.y - 28 + Math.sin(aim) * 4 };
  const R = q.R, ARC = q.ARC, dir = idx % 2 ? -1 : 1, last = idx >= q.total - 1;
  const col = idx % 2 ? '#c9d6e2' : '#f4f9ff', col2 = idx % 2 ? '#6f7c88' : '#8a97a4';
  const off = idx % 2 ? 0.14 : -0.14;
  fx.push({ type: 'slash', style: 'oath', x: pc.x, y: pc.y, aim: aim + off, range: R, arc: ARC, t: 0, dur: last ? 0.22 : 0.16, col: col, col2: col2, r: 2, wtype: 'oath_steel_sword', heavy: true, dir: dir, swingDur: last ? 0.10 : 0.07 });
  fx.push({ type: 'slash', style: 'oath', x: pc.x, y: pc.y, aim: aim - off, range: +(R * 0.9).toFixed(1), arc: +(ARC * 0.72).toFixed(3), t: -0.02, dur: last ? 0.20 : 0.14, col: '#ffffff', col2: col2, r: 2, wtype: 'oath_steel_sword', heavy: false, dir: -dir, swingDur: 0.06 });
  const base = calcDamage(q.dmgV * C.mul + C.add);
  const cm = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const critExtra = (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1);
  const heavyHit = q.tier >= 3, bleed = heavyHit;
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (!sectorHitsCircle(pc.x, pc.y, aim, R, ARC, hp.x, hp.y, hp.r)) continue;
    if (bleed) applyBleed(e, C.bleed[0], C.bleed[1]);
    const crit = Math.random() < critChance();
    let d = base * (crit ? cm * critExtra : 1);
    if (heavyHit && last) d *= 1.25;   // 3~4단계 마지막 난무 일격 강화 + 경직
    damageEnemy(e, d, { crit: crit, kb: C.kb, kbA: aim, col: col, hit: 'slash', wtype: 'oath_steel_sword' });
    if (!e.dead && heavyHit && last && !e.boss) { e.stun = Math.max(e.stun || 0, C.stagger * (e.elite ? 0.5 : 1)); addText(e.x + rand(-6, 6), e.y - e.r - 36, '경직!', '#eef5ff', false); }
    hits++;
  }
  if (hits) { App.shake = Math.max(App.shake, last ? 6 : 2.4); if (last) App.hitstop = Math.max(App.hitstop, 0.03); }
  if (last) addText(player.x, player.y - 104, '호위 일섬!' + (hits ? ' · ' + hits + '명' : ''), '#eef5ff', true);
}
function oathKnightQCast(aim, dmgV) {
  const C = (typeof OATH_Q_CFG !== 'undefined') ? OATH_Q_CFG : { deflectR: 150, dash: 62, range: 132, arc: 1.25, hits12: 2, hits34: 3, interval: 0.09, mul: 0.62, add: 5, bleed: [3.2, 2.6], stagger: 0.30, kb: 70, guardDur: 4.0, selfDr: 0.35, wardR: 220, partyDr: 0.25 };
  const pcx = player.x, pcy = player.y - 28, R = C.deflectR;
  /* ① 반경 150px 적 투사체를 전부 베어 떨어뜨린다 — 순수 강철 검선 호(작은 호 여러 개) + 스파크, 둥근 마법 돔 없음 */
  let cut = 0;
  for (let i = projectiles.length - 1; i >= 0; i--) {
    const pj = projectiles[i];
    if (pj.team !== 'e') continue;
    const dd = Math.hypot(pj.x - pcx, pj.y - pcy);
    if (dd > R + (pj.r || 8)) continue;
    const a = Math.atan2(pj.y - pcy, pj.x - pcx);
    sparks(pj.x, pj.y, 8, '#eef5ff', a, 1.3, 1.2);
    sparks(pj.x, pj.y, 4, '#ffd76b', null, 0, 0.9);
    fx.push({ type: 'hit', x: pj.x, y: pj.y, t: 0, dur: 0.2, col: '#dfe9f2', s: 0.95, k: 'slash' });
    fx.push({ type: 'slash', style: 'oath', x: pcx, y: pcy, aim: a, range: clamp(dd + 20, 46, R), arc: 0.5, t: 0, dur: 0.18, col: (cut % 2 ? '#c9d6e2' : '#f4f9ff'), col2: '#6f7c88', r: 2, wtype: 'oath_steel_sword', heavy: false, dir: (cut % 2 ? -1 : 1), swingDur: 0.07 });
    projectiles.splice(i, 1); cut++;
  }
  /* 백철/은빛 검선 궤적 여러 가닥 — 사방으로 빠르게 스치는 직선 호 (원형 돔 아님) */
  for (let k = 0; k < 4; k++) {
    const a = aim + (k - 1.5) * 0.62 + (k % 2 ? 0.18 : -0.12);
    fx.push({ type: 'slash', style: 'oath', x: pcx, y: pcy, aim: a, range: R * (0.72 + 0.07 * k), arc: 0.62, t: -k * 0.018, dur: 0.2, col: (k % 2 ? '#c9d6e2' : '#f4f9ff'), col2: '#6f7c88', r: 2, wtype: 'oath_steel_sword', heavy: false, dir: (k % 2 ? -1 : 1), swingDur: 0.09 });
  }
  sparks(pcx, pcy, cut ? 16 : 7, '#eef5ff', aim, 1.6, 1.25);
  if (cut) { addText(player.x, player.y - 118, '검무 — 적 탄 ' + cut + '발 상쇄!', '#eef5ff', true); App.hitstop = Math.max(App.hitstop, 0.02); }
  /* ② 조준 방향으로 짧게 파고들며 고속 정밀 강철 연참 */
  const tier = oathSwordTier(), dx = Math.cos(aim), dy = Math.sin(aim);
  const ox = player.x, oy = player.y;
  player.x = clamp(player.x + dx * C.dash, ROOM.F.x1 + 16, ROOM.F.x2 - 16);
  player.y = clamp(player.y + dy * C.dash, ROOM.F.y1 + 16, ROOM.F.y2 - 16);
  player.invuln = Math.max(player.invuln || 0, 0.22);
  for (let i = 0; i < 3; i++) smokePuff(lerp(ox, player.x, i / 3), lerp(oy, player.y, i / 3) - 10, 1, '#3a3832', 12);
  const hits = tier >= 3 ? C.hits34 : C.hits12;
  player.oathQ = { left: hits - 1, t: C.interval, idx: 1, total: hits, aim: aim, dmgV: dmgV, R: C.range, ARC: C.arc, tier: tier };
  oathKnightQHit(0);
  /* ③ 4초간 호위 태세 — 본인 받는 피해 -35% (파티원 -25% 는 party.js 'skl' 수신 시 반경 220px 적용) */
  player.buffs.oathGuard = C.guardDur;
  addText(player.x, player.y - 104, '호위 태세 4초 — 받는 피해 -35%', '#eef5ff', true);
  App.shake = Math.max(App.shake, 7); App.hitstop = Math.max(App.hitstop, 0.035);
  if (typeof updateHud === 'function') updateHud();
}

/* ============================================================
   v2.6.4 41번째 직업 불탄 대장간 견습공(burnt_blacksmith) Q 「화덕 불티 강타」 — 마법 오라 없는 순수 붉은 쇳가루 불꽃·불티 충격파
   조준 방향으로 80px 짧게 도약해 바닥을 강하게 내리찍어 반경 140px 광역 피해 + 화상 + 1.4초 기절 + 강한 넉백
   ============================================================ */
function blacksmithQCast(aim, dmgV) {
  const C = (typeof BLACKSMITH_Q_CFG !== 'undefined') ? BLACKSMITH_Q_CFG : { dash: 80, R: 140, mul: 1.55, add: 12, burn: [4.5, 3.0], stun: 1.4, kb: 320 };
  const dx = Math.cos(aim), dy = Math.sin(aim);
  const ox = player.x, oy = player.y;
  player.x = clamp(player.x + dx * C.dash, ROOM.F.x1 + 16, ROOM.F.x2 - 16);
  player.y = clamp(player.y + dy * C.dash, ROOM.F.y1 + 16, ROOM.F.y2 - 16);
  player.invuln = Math.max(player.invuln || 0, 0.20);
  for (let i = 0; i < 3; i++) smokePuff(lerp(ox, player.x, i / 3), lerp(oy, player.y, i / 3) - 10, 1, '#3a2a22', 12);
  const tx = player.x, ty = player.y - 26, R = C.R;
  /* 순수 불티·쇳가루 충격파 — 마법진·룬·오라 없음: 붉은 균열 + 불티 파문 + 쐐기형 내려찍기 궤적 */
  fx.push({ type: 'crack', x: tx, y: ty, r: Math.round(R * 0.82), t: 0, dur: 0.9, col: '#ff5a2a', seed: (uid * 37) % 1000 });
  fx.push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.42, r0: 18, r1: R, col: '#ff7a3a', flat: 1 });
  fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.34, r0: 14, r1: R, col: '#ffb14a', flat: 1 });
  fx.push({ type: 'slash', style: 'forge', x: tx, y: ty - 6, aim: aim, range: R * 0.9, arc: 1.9, t: 0, dur: 0.34, col: '#ff8a3a', col2: '#5a1a0c', r: 3, wtype: 'cross_peen_hammer', heavy: true, dir: 1, swingDur: 0.16 });
  embers(tx, ty, 30, '#ff8a2e', R * 0.72);
  embers(tx, ty, 14, '#ffd76b', R * 0.45);
  sparks(tx, ty, 20, '#ffcf6e', null, 1.9, 1.4);
  sparks(tx, ty, 10, '#ff6a2a', aim, 1.4, 1.1);
  dustPuff(tx, ty + 10, 12, { power: 1.5, size: 14 }); smokePuff(tx, ty, 8, '#3a2420', 24);
  let hits = 0, stuns = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    const d = Math.hypot(hp.x - tx, hp.y - ty);
    if (d < R + hp.r) {
      applyBurn(e, C.burn[0], C.burn[1]);
      if (!e.boss) { e.stun = Math.max(e.stun || 0, C.stun * (e.elite ? 0.5 : 1)); stuns++; addText(e.x, e.y - e.r - 34, '기절!', '#ffd76b', false); }
      damageEnemy(e, calcDamage(dmgV * C.mul + C.add), { crit: Math.random() < critChance(), kb: C.kb, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: '#ff8a3a', hit: 'blunt', wtype: 'cross_peen_hammer' });
      hits++;
    }
  }
  addText(player.x, player.y - 100, '화덕 불티 강타!' + (hits ? ' · ' + hits + '명' + (stuns ? ' · 기절 ' + stuns : '') : ''), '#ffb14a', true);
  App.shake = Math.max(App.shake, 13); App.hitstop = Math.max(App.hitstop, 0.05);
}

/* ============================================================
   v2.6.4 42번째 직업 성당 시계탑 시계지기(clock_keeper) Q 「자정의 12연타」 — 순수 물리 12연속 시계방향 초고속 찌르기·베기 난타
   반경 155px 내 적들을 12틱에 걸쳐 고속 연타(±30° 간격 시계방향 12방향) + 출혈
   마법 원반·룬 없음: 바닥에 칼끝이 긁힌 선 12가닥과 황동·강철 스파크만 남긴다
   ============================================================ */
function clockQHit(idx) {
  const q = player && player.clockQ; if (!q) return;
  const C = (typeof CLOCK_Q_CFG !== 'undefined') ? CLOCK_Q_CFG : { R: 155, hits: 12, mul: 0.32, add: 2, bleed: [3.2, 2.6], kb: 36, arc: 0.62 };
  const a = q.a0 + idx * (TAU / C.hits);
  const R = q.R, pcx = player.x, pcy = player.y - 28;
  const col = idx % 2 ? '#e6edf5' : '#f0d68a', col2 = idx % 2 ? '#6f7c88' : '#5a4a22';
  fx.push({ type: 'slash', style: 'clock', x: pcx, y: pcy, aim: a, range: R, arc: C.arc, t: 0, dur: 0.15, col: col, col2: col2, r: 2, wtype: 'cathedral_clock_hand', heavy: false, dir: 1, swingDur: 0.05 });
  fx.push({ type: 'scratch', x: pcx, y: pcy, aim: a, r0: 58, r1: R - 5, t: 0, dur: 0.62, col: col, w: 2.4 });
  sparks(pcx + Math.cos(a) * R * 0.82, pcy + Math.sin(a) * R * 0.82, 4, col, a, 0.9, 1.0);
  sparks(pcx + Math.cos(a) * R * 0.6, pcy + Math.sin(a) * R * 0.6, 2, '#bfe0ff', a + 0.4, 0.6, 0.8);
  const base = calcDamage(q.dmgV * C.mul + C.add);
  const cm = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const critExtra = (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1);
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - pcx, hp.y - pcy) > R + hp.r) continue;
    applyBleed(e, C.bleed[0], C.bleed[1]);
    const crit = Math.random() < critChance();
    damageEnemy(e, base * (crit ? cm * critExtra : 1), { crit: crit, kb: C.kb, kbA: a, col: col, hit: 'slash', wtype: 'cathedral_clock_hand' });
    hits++;
  }
  const last = idx >= C.hits - 1;
  if (hits) { App.shake = Math.max(App.shake, last ? 5 : 1.6); if (last) App.hitstop = Math.max(App.hitstop, 0.025); }
  if (last) addText(player.x, player.y - 104, '자정의 12연타!' + (hits ? ' · 적중' : ''), '#f0d68a', true);
}
function clockKeeperQCast(aim, dmgV) {
  const C = (typeof CLOCK_Q_CFG !== 'undefined') ? CLOCK_Q_CFG : { R: 155, hits: 12, interval: 0.05, mul: 0.32, add: 2, bleed: [3.2, 2.6], kb: 36, arc: 0.62 };
  /* 12방향 = 조준 뒤쪽(~-135°)에서 시작해 시계방향(+, 화면 기준)으로 30°씩 회전 */
  player.clockQ = { left: C.hits - 1, t: C.interval, idx: 1, total: C.hits, a0: aim - Math.PI * 0.75, dmgV: dmgV, R: C.R };
  clockQHit(0);
  addText(player.x, player.y - 104, '자정의 12연타!', '#f0d68a', true);
  App.shake = Math.max(App.shake, 5); App.hitstop = Math.max(App.hitstop, 0.025);
}

/* ============================================================
   v2.6.5 43번째 직업 탈영한 성벽 궁수(longbow_archer) · 무기 성벽의 장궁(wall_longbow)
   — 활(장궁) 차지 사격 시스템 —
   짧은 탭/클릭(tapK 0.12초 미만)은 빠른 속사(k=0: 공 19 · 관통 없음).
   꾹 누르면 시위가 당겨지며(차지 게이지) k(0..1) 만큼 피해 최대 2.1배(공 40 상당) · 속도 ×1.5 · 사거리 ×1.35,
   풀차지(k>=0.92) 화살은 적 3체까지 일직선 관통(중간 차지 k>=0.5 는 2체).
   ============================================================ */
function bowChargeK(t) {
  const C = (typeof WALL_LONGBOW_CFG !== 'undefined') ? WALL_LONGBOW_CFG : { maxT: 0.7, tapK: 0.12 };
  return clamp((t - C.tapK) / Math.max(0.01, C.maxT - C.tapK), 0, 1);
}
function bowShot(aim, crit, k, dmgBase, w, W, R, col) {
  const C = (typeof WALL_LONGBOW_CFG !== 'undefined') ? WALL_LONGBOW_CFG : { dmgMul: 2.1, spdMul: 1.5, rangeMul: 1.35, pierceMidK: 0.5, pierceFullK: 0.92, pierceMid: 2, pierceFull: 3 };
  k = clamp(k || 0, 0, 1);
  const dmgMul = 1 + (C.dmgMul - 1) * k;
  const spd = (W.pspd || 1080) * (1 + (C.spdMul - 1) * k);
  const range = (W.range || 470) * (1 + (C.rangeMul - 1) * k);
  const pierce = k >= C.pierceFullK ? C.pierceFull : (k >= C.pierceMidK ? C.pierceMid : 1);
  const pc = { x: player.x + Math.cos(aim) * 4, y: player.y - 28 + Math.sin(aim) * 4 };
  const barrel = 18;
  const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel;
  shoot({ x: bx, y: by, ang: aim, spd: spd, dmg: dmgBase * dmgMul, type: 'wall_longbow', range: range, crit: crit, kb: W.kb || 36, col: col, rarity: w.rarity, pierce: pierce, chargeK: k });
  player.swingArc = 0;
  sfx('bow');
  player.recoilT = player.recoilDur = 0.12;
  fx.push(muzzleFx('bow', bx, by, aim, { chargeK: k }));
  sparks(bx, by, 2 + Math.round(k * 4), k >= 0.5 ? '#ffd27a' : '#d6dae0', aim, 0.5 + k * 0.5, 0.9);
  if (k >= C.pierceFullK) {
    fx.push({ type: 'ring', x: bx, y: by, t: 0, dur: 0.26, r0: 8, r1: 46, col: '#ffd27a', flat: 0 });
    App.shake = Math.max(App.shake, 2.6); App.hitstop = Math.max(App.hitstop, 0.012);
    addText(player.x, player.y - 104, '풀차지 관통!', '#ffd27a', true);
  } else if (k >= C.pierceMidK) { App.shake = Math.max(App.shake, 1.3); }
  /* 파티 동기화 — 차지 정도 k 를 함께 전송 (원격 파티원 화면에 같은 화살·궤적 재생) */
  if (typeof partyOnAttack === 'function') partyOnAttack(w, aim, { crit: crit, dir: 1, charge: k });
}
/* 시위를 놓는 순간 — 현재 차지 시간으로 k 를 계산해 발사하고 쿨타임을 건다 */
function releaseBowCharge() {
  const bc = player && player.bowCharge; player.bowCharge = null;
  const w = player.weapons[player.slot]; if (!w || w.type !== 'wall_longbow') return;
  const W = wStats(w), R = RARITY[w.rarity], fxDef = WEAPON_FX[w.type] || {};
  const k = bowChargeK(bc ? bc.t : 0);
  const crit = Math.random() < critChance() + (W.critBonus || 0);
  const critMul = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const dmgMul = crit ? critMul * (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1) : 1;
  const dmgBase = calcDamage(W.dmg) * dmgMul;
  player.atkCd = atkInterval(W);
  player.swingT = player.swingDur = clamp(W.cd * 0.6, 0.1, 0.2);
  player.swingAim = player.aim; player.swingCol = R.col;
  player.attackCount++;
  {
    const wp = (typeof WEAPON_POSE !== 'undefined' && WEAPON_POSE[w.type]) || { pose: 'gun', twoHand: false };
    const _fam = (typeof weaponFamily === 'function') ? weaponFamily(w.type) : 'gun';
    const _FM = (typeof familyMotion === 'function' && familyMotion(_fam)) || { durMul: 1, minDur: 0.3, maxDur: 0.4, impactK: 0.36, step: 'recoil' };
    player.atkAnim = { t: 0, dur: clamp(W.cd * 0.95 * (_FM.durMul || 1), _FM.minDur || 0.3, _FM.maxDur || 0.42), wtype: w.type, fam: _fam, pose: wp.pose, twoHand: !!wp.twoHand, dir: 1, arc: 0, aim: player.aim, impactK: _FM.impactK || 0.36 };
  }
  if (w.curse === 'madness') { addMadness(MAD_CFG.curseAttack); }
  bowShot(player.aim, crit, k, dmgBase, w, W, R, fxDef.col || R.col);
}
/* 활 차지 게이지 — 시위를 당기는 동안 캐릭터 몸통 둘레에 강철→금빛 원호 게이지(풀차지 시 번쩍임) */
function drawBowCharge(c) {
  if (!player || !player.bowCharge) return;
  const w = player.weapons[player.slot]; if (!w || w.type !== 'wall_longbow') return;
  const k = bowChargeK(player.bowCharge.t || 0);
  if (k <= 0.001) return;
  const C = (typeof WALL_LONGBOW_CFG !== 'undefined') ? WALL_LONGBOW_CFG : { pierceFullK: 0.92 };
  const cx = player.x, cy = player.y - 34, full = k >= 0.999;
  c.save();
  c.lineCap = 'round';
  /* 먹 테두리 트랙 */
  c.strokeStyle = 'rgba(8,6,7,0.82)'; c.lineWidth = 6.6; c.beginPath(); c.arc(cx, cy, 30, 0, TAU); c.stroke();
  c.strokeStyle = 'rgba(120,104,72,0.55)'; c.lineWidth = 2.2; c.beginPath(); c.arc(cx, cy, 30, 0, TAU); c.stroke();
  /* 차지 게이지 호 — 강철(#d6dae0) → 놋쇠(#f0c25a) → 풀차지 금빛(#ffe07a) */
  const col = full ? '#ffe07a' : (k >= C.pierceFullK ? '#ffd27a' : (k >= 0.5 ? '#f0c25a' : '#d6dae0'));
  c.strokeStyle = col; c.lineWidth = 4.2;
  if (full || k >= C.pierceFullK) { c.shadowColor = '#ffd27a'; c.shadowBlur = full ? 12 + Math.sin(App.time * 30) * 4 : 8; }
  c.beginPath(); c.arc(cx, cy, 30, -Math.PI / 2, -Math.PI / 2 + TAU * k); c.stroke();
  c.shadowBlur = 0;
  /* 풀차지 알림 — 게이지 끝 화살촉 번쩍임 + 작은 '풀차지' 표식 */
  if (full) {
    const ga = App.time * 8.5, gx = cx + Math.cos(ga) * 30, gy = cy + Math.sin(ga) * 30;
    _glow(c, '#ffe6a0', 12);
    _poly(c, [gx, gy - 6, gx + 2.4, gy, gx, gy + 6, gx - 2.4, gy], '#fff2c4', 1.2);
    _noGlow(c);
  }
  c.restore();
}

/* ============================================================
   v2.6.5 43번째 직업 탈영한 성벽 궁수(longbow_archer) Q 「성벽의 화살비」
   조준 방향 전방 190px 지점 반경 120px 구역에 붉은·강철 화살이 대량으로 수직 낙하 (8틱 다단히트 + 출혈·둔화).
   마법 룬·오라 없음 — 순수 강철·붉은 화살과 먹선뿐.
   ============================================================ */
function arrowRainHit(idx) {
  const q = player && player.arrowRain; if (!q) return;
  const C = (typeof LONGBOW_Q_CFG !== 'undefined') ? LONGBOW_Q_CFG : { R: 120, ticks: 8, interval: 0.24, mul: 0.38, add: 4, bleed: [3.0, 2.4], slow: 1.5, kb: 16, arrows: 26, fallT: 0.24, stickT: 0.54 };
  const R = q.R, tx = q.x, ty = q.y;
  const base = calcDamage(q.dmgV * C.mul + C.add);
  const cm = hasBlessing('cursed_dice') ? (1.8 + 0.45 * blessLv('cursed_dice')) : 1.8;
  const critExtra = (hasRelic('claw') ? 1.45 : 1) * (activeCurse() === 'cruel' ? 1.3 : 1);
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - tx, hp.y - ty) > R + hp.r) continue;
    applyBleed(e, C.bleed[0], C.bleed[1]);
    if (!e.dead) e.slow = Math.max(e.slow || 0, C.slow);
    const crit = Math.random() < critChance();
    damageEnemy(e, base * (crit ? cm * critExtra : 1), { crit: crit, kb: C.kb, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: '#d6dae0', hit: 'bolt', wtype: 'wall_longbow' });
    hits++;
  }
  if (hits) { sparks(tx + rand(-R * 0.55, R * 0.55), ty + rand(-R * 0.45, R * 0.45), 4, '#d6dae0', Math.PI / 2, 0.8, 0.9); if (idx % 2 === 0) App.shake = Math.max(App.shake, 1.4); }
  q.hitAny = q.hitAny || (hits > 0 ? 1 : 0);
  const last = idx >= q.total - 1;
  if (last) { addText(player.x, player.y - 104, '성벽의 화살비!' + (q.hitAny ? ' · 다단히트' : ''), '#ffd27a', true); App.hitstop = Math.max(App.hitstop, 0.02); }
}
function longbowQCast(aim, dmgV) {
  const C = (typeof LONGBOW_Q_CFG !== 'undefined') ? LONGBOW_Q_CFG : { dist: 190, R: 120, ticks: 8, interval: 0.24, mul: 0.38, add: 4, bleed: [3.0, 2.4], slow: 1.5, kb: 16, arrows: 26, fallT: 0.24, stickT: 0.54 };
  const pcx0 = player.x, pcy0 = player.y - 26;
  let cx = pcx0 + Math.cos(aim) * C.dist, cy = pcy0 + Math.sin(aim) * C.dist;
  /* 자동 조준 보정 — 조준선 앞쪽(±0.55rad)에 적이 있으면 그 적을 구역 중심으로 삼는다(모바일 터치 자동조준에서 특히 정확) */
  const _tg = (typeof nearestEnemy === 'function') ? nearestEnemy(pcx0, pcy0, C.dist + C.R + 60) : null;
  if (_tg) {
    const _tx = _tg.x, _ty = _tg.y - _tg.r * 0.5, _ta = Math.atan2(_ty - pcy0, _tx - pcx0);
    const _da = Math.abs(Math.atan2(Math.sin(_ta - aim), Math.cos(_ta - aim)));
    if (_da <= 0.55) { cx = _tx; cy = _ty; }
  }
  cx = clamp(cx, ROOM.F.x1 + 70, ROOM.F.x2 - 70);
  cy = clamp(cy, ROOM.F.y1 + 70, ROOM.F.y2 - 70);
  /* 바닥 강철 표식 고리(수직 낙하 구역) — 마법 룬 아님: 납작한 강철·핏빛 파동 고리만 */
  fx.push({ type: 'ring', x: cx, y: cy, t: 0, dur: 0.55, r0: 14, r1: C.R, col: '#d6dae0', flat: 1 });
  fx.push({ type: 'ring', x: cx, y: cy, t: 0, dur: C.ticks * C.interval + 0.2, r0: C.R - 2, r1: C.R, col: '#c83a32', flat: 1 });
  /* 수직 낙하 화살 32발(틱당 4발 · 0.06초 간격) — 붉은 화살 1/4 · 강철 화살 3/4, 구역 전체에 고르게 떨어져 바닥에 꽂힌다.
     t 가 음수인 만큼 늦게 나타난다(지연 배치) — 8틱 지연 큐의 타격 타이밍과 맞물려 1.9초 내내 화살이 쏟아진다. */
  {
    const per = Math.max(1, Math.round(C.arrows / C.ticks));
    for (let ti = 0; ti < C.ticks; ti++) for (let i = 0; i < per; i++) {
      const a = rand(0, TAU), rr = Math.sqrt(Math.random()) * C.R * 0.94;
      const t0 = ti * C.interval + (i / per) * C.interval + rand(0, 0.02);
      fx.push({ type: 'arrowFall', x: clamp(cx + Math.cos(a) * rr, ROOM.F.x1 + 12, ROOM.F.x2 - 12), y: clamp(cy + Math.sin(a) * rr * 0.82, ROOM.F.y1 + 12, ROOM.F.y2 - 12),
        t: -t0, dur: C.fallT + C.stickT, fallT: C.fallT, col: (i + ti) % 4 === 0 ? '#c83a32' : '#d6dae0', seed: (uid * 17 + i * 7 + ti * 3) % 1000, len: 32 + rand(-3, 6) });
    }
  }
  /* 활을 위로 치켜올려 쏟아붓는 소리·먼지 — 화살은 바로 위에서 수직으로 떨어진다 */
  fx.push({ type: 'muzzle', kind: 'bow', x: cx, y: cy - 4, ang: Math.PI / 2, t: 0, dur: 0.14, col: '#e8c66a', small: true });
  sparks(player.x + Math.cos(aim) * 14, player.y - 46, 6, '#d6dae0', -Math.PI / 2, 0.9, 1.0);
  dustPuff(player.x, player.y - 2, 4, { power: 0.9, size: 8 });
  player.arrowRain = { left: C.ticks - 1, t: C.interval, idx: 1, total: C.ticks, x: cx, y: cy, R: C.R, dmgV: dmgV, hitAny: 0 };
  arrowRainHit(0);
  addText(player.x, player.y - 104, '성벽의 화살비!', '#ffd27a', true);
  App.shake = Math.max(App.shake, 4); App.hitstop = Math.max(App.hitstop, 0.02);
}
function isInDark(e) {
  const d = Math.hypot(e.x - player.x, e.y - player.y);
  return d > lightRadius();
}
function shoot(o) {
  const rangedList = ['revolver', 'musket', 'crossbow', 'bone_staff', 'grimoire', 'tarot', 'throwing_axes', 'harpoon', 'shotgun', 'chakram', 'bone_boomerang', 'halo_wheel'];
  const baseSpd = o.spd;
  let spd = baseSpd * (hasRelic('hunter') && rangedList.indexOf(o.type) >= 0 ? 1.18 : 1);
  if (hasSynergy('hunter_barrel')) spd *= 1.15;
  // 사거리 = 총구부터 탄 '선단'이 닿는 최대 거리 (시각 실루엣 외곽과 판정이 같은 거리에서 끝난다)
  const range = (o.range != null ? o.range : baseSpd * (o.life || 0.6)) * (hasRelic('hunter') && o.type !== 'pellet' ? 1.08 : 1);
  const sh = PROJ_SHAPE[o.type];
  const tipLen = sh ? (sh.k === 'box' ? sh.fwd : sh.r) : (o.r || 7);
  const boom = o.boomerang ? 1 : 0;
  const outT = Math.max(0.01, range - tipLen) / spd;
  /* v2.5.3 부메랑 — 비행(최대 사거리) + 회전 대기(spinBack) + 회수 비행까지 수명 연장 */
  const life = boom ? (outT * 2 + (o.spinBack || 0) + 0.6) : outT;
  const rr = sh ? (sh.k === 'circle' ? sh.r : (sh.fwd + sh.back) / 2) : (o.r || 7);
  projectiles.push({ uid: ++uid, x: o.x, y: o.y, ox: o.x, oy: o.y, vx: Math.cos(o.ang) * spd, vy: Math.sin(o.ang) * spd, ang: o.ang, r: rr, range: range, dmg: o.dmg, team: o.team || 'p', type: o.type || 'bolt', life: life, maxLife: life, pierce: (o.pierce || 1) + (((o.team || 'p') === 'p') ? blessLv('abyss_gauntlet') : 0), crit: !!o.crit, kb: o.kb || 0, kbA: o.ang, col: o.col || '#ffe0a0', homing: o.homing || 0, bounce: o.bounce || 0, pull: o.pull || 0, rarity: o.rarity || 0, curse: o.curse || null, spin: 0, hitIds: [], seed: rand(0, 9), cardEffect: o.cardEffect || null, grow: o.grow || 0, maxR: o.maxR || 0, leech: o.leech ? 1 : 0, chain: o.chain || 0,
    boom: boom, boomPhase: boom ? 'out' : null, spinBack: o.spinBack || 0, curve: o.curve ? 1 : 0, curDir: o.curveDir || 1, trav: 0, rspd: spd * 1.12, aim0: o.ang, qMoon: 0, qChild: 0, chargeK: o.chargeK || 0 });
}
function shootEnemy(e, ang, spd, dmg, type, r) {
  const rr = r || 9;
  const col = type === 'acid' ? '#a0e04a' : type === 'gold' ? '#ffd76b' : type === 'brine' ? '#5ad6e0' : type === 'blade' ? '#ff5a4a' : type === 'voidorb' ? '#b48bff' : '#ff5a8a';
  /* v2.1 A안 탄 내구도 — 잡몹 일반 탄 1~2타(기본 1타, 저주 동전 2타), 엘리트·저주받은 자 탄 2~3타, 보스 탄막은 상쇄 불가 */
  let parryable = true, durability = 1;
  if (e && e.boss) { parryable = false; durability = 0; }
  else if (e && e.miniboss) { parryable = false; durability = 0; }
  else if (e && (e.elite || e.cursed)) { durability = (type === 'voidorb' || type === 'chain') ? 3 : (type === 'acid' || type === 'brine' ? 2 : 3); }
  else { durability = (type === 'gold') ? 2 : 1; }
  projectiles.push({ uid: ++uid, x: e.x, y: e.y - e.r - 6, ox: e.x, oy: e.y - e.r - 6, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, ang, r: rr, range: spd * 3.4, dmg, team: 'e', type: type || 'ebolt', life: 3.4, maxLife: 3.4, pierce: 1, crit: false, kb: 0, col, hitIds: [], from: e.uid, seed: rand(0, 9), parryable, durability, maxDurability: durability });
  /* v2.5.0 파티 호스트 — 적 탄발사 이벤트를 게스트에게도 브로드캐스트 */
  if (typeof partyOnEnemyShot === 'function') partyOnEnemyShot(projectiles[projectiles.length - 1]);
}
function nearestEnemy(x, y, maxD) {
  let best = null, bd = maxD || 1e9;
  for (const e of enemies) { if (e.dead) continue; const d = Math.hypot(e.x - x, e.y - y); if (d < bd) { bd = d; best = e; } }
  return best;
}

function damageEnemy(e, amount, opts) {
  opts = opts || {};
  if (e.dead) return;
  let dmg = amount;
  if (e.weak > 0) dmg *= 1.2;
  if (e.slow && false) { }
  dmg = Math.max(1, Math.round(dmg));
  // 보스 단발 피해 상한 — 풀강화 스킬·치명타 한 방으로 체력이 뭉텅이로 빠지지 않게
  if (hasSynergy('dark_lantern') && !opts.fromDot && !opts.noSyn && isInDark(e)) dmg *= 1.2; // 꺼지지 않는 등불: 어둠 속 적 피해 +20%
  if (hasBlessing('undying_lamp') && !opts.fromDot && isInDark(e)) dmg *= 1 + 0.15 * blessLv('undying_lamp');   // 꺼지지 않는 등불 축복(중첩 배율)
  if (hasBlessing('abyss_gauntlet') && (e.boss || e.elite || e.miniboss)) dmg *= 1 + 0.18 * blessLv('abyss_gauntlet');   // 심연의 건틀릿(중첩 배율)
  /* v2.4.0 시너지 혈액 응고 — 출혈 적 피해 +18% · 출혈 적 타격 시 보호막 +2 */
  if (hasSynergy('blood_coagulate') && !opts.fromDot && (e.bleedT || 0) > 0) {
    dmg *= 1.18;
    if (!opts.fromSyn && (player.coagCd || 0) <= 0) {
      player.coagCd = 0.25;
      const before = player.rune ? player.rune.hp : 0, after = Math.min(SHIELD_MAX, before + 2);
      if (after > before) { player.rune = { hp: after, max: SHIELD_MAX, t: 0 }; addText(player.x, player.y - 82, '응고 +2', '#5ad1e8', false); }
    }
  }
  if (e.boss) { const cap = Math.max(1, Math.round(e.maxHp * BOSS_HIT_CAP)); if (dmg > cap) dmg = cap; }
  e.hp -= dmg; e.hitFlash = 0.12;
  /* v2.3.4 보스 2페이즈 각성 — 체력 30% 이하로 떨어지는 순간 즉시 발동(처치 전) */
  if (e.boss && e.hp > 0 && !e.p2 && typeof checkBossP2 === 'function') checkBossP2(e);
  if (!opts.fromDot) sfx('hit');
  addText(e.x + rand(-8, 8), e.y - e.r - 22, dmg, opts.crit ? '#ffd76b' : (opts.dotCol || '#fff3e0'), opts.crit);
  const hk = (opts.wfx && opts.wfx.hit) || opts.hit || 'slash';
  fx.push({ type: 'hit', x: e.x + rand(-6, 6), y: e.y - e.r - 8 + rand(-6, 6), t: 0, dur: opts.crit ? 0.26 : 0.2, col: opts.col || '#ffd0c0', s: opts.crit ? 1.45 : 0.9, crit: !!opts.crit, k: hk });
  // blood / ichor splatter + ink-rimmed sparks
  const pcol = particleColorFor(e);
  bloodBurst(e.x, e.y - e.r * 0.65, opts.crit ? 9 : 5, opts.kbA != null ? opts.kbA : null, pcol, opts.crit ? 1.25 : 0.85);
  if (opts.crit) { sparks(e.x, e.y - e.r * 0.6, 7, '#ffd76b', null, 1.4, 1.25); App.hitstop = Math.max(App.hitstop, 0.035); App.shake = Math.max(App.shake, 3.5); }
  else if ((opts.kb || 0) >= 60 || opts.heavy) { sparks(e.x, e.y - e.r * 0.6, 3, '#ffd0a0', opts.kbA != null ? opts.kbA : null, 1.0, 0.9); }
  // v2.1.1: 보스는 일반 무기·스킬·작살 어느 것으로도 밀려나거나 끌려오지 않는다 (elite만 50% 저항)
  if (opts.kb && !e.boss) {
    const a = opts.kbA != null ? opts.kbA : Math.atan2(e.y - player.y, e.x - player.x);
    const res = e.elite ? 0.5 : 1;
    e.kbx += Math.cos(a) * opts.kb * res; e.kby += Math.sin(a) * opts.kb * res;
  }
  if (!opts.fromDot && hasRelic('viper') && !e.boss && Math.random() < 0.15) { e.poison = Math.max(e.poison || 0, 2); e.poisonT = Math.max(e.poisonT || 0, 3); }
  /* v2.3.3 유황 화염방사기 — 적중 시 연소(burn) 부여·갱신: 0.5초마다 BURN_DOT.dps 피해, 지속 BURN_DOT.dur
     v2.4.0: applyBurn 헬퍼로 통합 — 유황 불씨(+40% 피해 · +1초) 반영 · 사슬 고문 화로/불티 장판도 연소 부여 */
  if (!opts.fromDot && opts.wtype === 'flamer' && typeof BURN_DOT !== 'undefined') applyBurn(e, BURN_DOT.dps, BURN_DOT.dur);
  if (!opts.fromDot && (opts.wtype === 'brazier_flail' || (opts.wfx && opts.wfx.burn))) applyBurn(e, 4, 2.6);
  /* v2.2 잔혹한 계약(치명타 시 광기 +2) · 굶주린 대가(적중 시 10% HP -1) */
  if (opts.crit && !opts.fromDot && activeCurse() === 'cruel') addMadness(2);
  if (!opts.fromDot && !opts.fromSyn && activeCurse() === 'hunger' && Math.random() < 0.10) {
    player.hp = Math.max(1, player.hp - 1); addText(player.x, player.y - 78, '굶주림 -1', '#ff8a80', false);
  }
  // 시너지: 처형인의 대못 — 근접 치명타 시 1.5초 출혈 / 사냥꾼의 눈과 총열 — 치명타 시 주변 25% 핏빛 파열
  if (opts.crit && hasSynergy('exec_nail') && !opts.fromDot && opts.wtype) {
    const wd = WTYPES[opts.wtype];
    if (wd && (wd.cat === 'melee' || opts.wtype === 'whip' || opts.wtype === 'halberd')) { e.poison = Math.max(e.poison || 0, 4); e.poisonT = Math.max(e.poisonT || 0, 1.5); }
  }
  /* v2.5.9 탐욕의 황금 대저울 — 치명타 적중 시 추가 코인 드롭 보너스 */
  if (opts.crit && !opts.fromDot && !opts.fromSyn && opts.wtype === 'avarice_scales' && WTYPES.avarice_scales && WTYPES.avarice_scales.critCoin) {
    dropCoins(e.x, e.y - 6, WTYPES.avarice_scales.critCoin * 3);
    addText(e.x, e.y - e.r - 40, '탐욕 +' + WTYPES.avarice_scales.critCoin + ' 코인', '#ffd76b', false);
  }
  if (opts.crit && hasSynergy('hunter_barrel') && !opts.fromSyn && !opts.fromDot) {
    const sx0 = e.x, sy0 = e.y - e.r * 0.5, sr = 70, sd = Math.max(1, Math.round(dmg * 0.25));
    fx.push({ type: 'ring', x: sx0, y: sy0, t: 0, dur: 0.3, r0: 14, r1: sr, col: '#c2282f' });
    bloodBurst(sx0, sy0, 6, null, '#c2282f', 0.9);
    for (const o of enemies) { if (o === e || o.dead) continue; const hp = enemyHit(o); if (Math.hypot(hp.x - sx0, hp.y - sy0) < sr + hp.r) damageEnemy(o, sd, { crit: false, col: '#c2282f', fromSyn: true, kb: 20, kbA: Math.atan2(hp.y - sy0, hp.x - sx0) }); }
  }
  if (e.hp <= 0) killEnemy(e);
  /* v2.5.0 파티 게스트 — 내 타격 피해를 호스트에 보고 (직접 피해만 · 도트 제외) */
  if (typeof partyOnEnemyDamaged === 'function') partyOnEnemyDamaged(e, dmg, opts);
}
function aoeDamage(x, y, r, rawDmg, kb, opts) {
  opts = opts || {};
  const dmg = calcDamage(rawDmg);
  let hits = 0;
  for (const e of enemies) {
    if (e.dead) continue;
    const hp = enemyHit(e);
    if (Math.hypot(hp.x - x, hp.y - y) < r + hp.r) { damageEnemy(e, dmg, { crit: false, kb: kb || 0, kbA: Math.atan2(hp.y - y, hp.x - x), col: opts.col, hit: opts.hit }); hits++; }
  }
  return hits;
}

function killEnemy(e) {
  if (e.dead) return;
  e.dead = true;
  run.kills++; save.kills++;
  /* v2.6.2 무명의 노기사 — 적 처치로도 서약의 강철검 연마 XP (일반 +6 · 엘리트/중간보스 +25 · 보스 +60) */
  if (player && player.cls === 'nameless_knight' && typeof OATH_SWORD_CFG !== 'undefined') {
    const kx = OATH_SWORD_CFG.killXp; oathKnightAddXp(e.boss ? kx.boss : ((e.elite || e.miniboss) ? kx.elite : kx.normal));
  }
  /* v2.5.0 파티 호스트 — 몹 처치를 게스트에 알려 각자 보상·연출 처리 */
  if (typeof partyOnEnemyKilled === 'function') partyOnEnemyKilled(e);
  const def = e.def;
  // coin drop
  let coins = Math.round(rand(def.coins[0], def.coins[1]) *
    (1 + player.stats.GREED * 0.06 + run.upg.GREED * 0.03) *
    (hasRelic('dice') ? 1.25 : 1) * (hasRelic('coin') ? 1.15 : 1) * (activeCurse() === 'greed' ? 1.3 : 1) * (e.marked > 0 ? 1.5 : 1) * (hasSynergy('dead_gold') ? 1.15 : 1) * (hasBlessing('gold_grace') ? (1 + 0.20 * blessLv('gold_grace')) : 1));
  if (e.cursed) coins = Math.round(coins * CURSED_CFG.coinMul);
  dropCoins(e.x, e.y, coins);
  // v1.3 저주받은 엘리트 처치 보상 — 대량 코인 + 높은 확률의 무기·유물·심장 드랍
  if (e.cursed) {
    sfx('relic');
    addText(e.x, e.y - e.r - 48, '저주받은 자 처치!', '#ffd76b', true);
    fx.push({ type: 'ring', x: e.x, y: e.y - 20, t: 0, dur: 0.55, r0: 16, r1: 140, col: '#ff4a8a' });
    if (Math.random() < CURSED_CFG.weaponDrop) { const cw = rollWeapon(true); spawnFloorWeapon(e.x + 32, e.y + 4, cw); }
    if (Math.random() < CURSED_CFG.relicDrop) { const cid = rollRelicForDrop(); if (cid) pickups.push({ kind: 'relic', x: e.x - 32, y: e.y + 6, r: 20, id: cid, seed: rand(0, 9) }); }
    if (Math.random() < 0.8) pickups.push({ kind: 'heart', x: e.x, y: e.y + 18, r: 14, seed: rand(0, 9) });
  }
  // heart drop
  if (e.boss || Math.random() < 0.09) pickups.push({ kind: 'heart', x: e.x + rand(-14, 14), y: e.y + rand(-8, 8), r: 14, seed: rand(0, 9) });
  if (e.elite && Math.random() < 0.5) pickups.push({ kind: 'rune', x: e.x + 18, y: e.y + 10, r: 16, seed: rand(0, 9) });
  if (hasRelic('skull') && Math.random() < 0.2) { run.coins += 2; addText(e.x, e.y - e.r - 30, '+2 코인', '#ffd76b', false); }
  // kill streak madness
  player.killStreak = player.killStreakT > 0 ? player.killStreak + 1 : 1;
  player.killStreakT = 3.2;
  if (player.killStreak >= 2 && !e.boss) addMadness(Math.min(MAD_CFG.killStreakCap, MAD_CFG.killStreak * (player.killStreak - 1)));
  // relic: chalice
  if (hasRelic('chalice')) { player.killsSinceHeal++; if (player.killsSinceHeal >= HEAL_CFG.chaliceKills) { player.killsSinceHeal = 0; healPlayer(HEAL_CFG.chaliceHeal); } }
  /* v2.2 피의 성배 축복 — 처치 시 HP +2 (보스·엘리트·중간보스 +12) · 흡혈의 갈증 저주 — 처치 시 HP +2 */
  if (hasBlessing('blood_chalice')) { const clv = blessLv('blood_chalice'); healPlayer(((e.boss || e.elite || e.miniboss) ? 12 : 2) * clv); }
  if (activeCurse() === 'leech') healPlayer(2);
  /* v2.4.0 시너지 피의 대성전 — 5킬마다 HP +2 */
  if (hasSynergy('blood_crusade')) { player.bloodCrusadeKills = (player.bloodCrusadeKills || 0) + 1; if (player.bloodCrusadeKills >= 5) { player.bloodCrusadeKills = 0; healPlayer(2); addText(player.x, player.y - 84, '대성전 +2', '#ff8a8a', false); } }
  /* v2.4.0 시너지 유황 지옥불 — 연소+독 겹친 적 처치 시 주변 적에게 연소·독 전이 */
  if (hasSynergy('brimstone_hell') && (e.burnT || 0) > 0 && (e.poisonT || 0) > 0) {
    fx.push({ type: 'ring', x: e.x, y: e.y - 16, t: 0, dur: 0.45, r0: 14, r1: 120, col: '#ff8a3a' });
    embers(e.x, e.y - 14, 10, '#ff9a2e', 34);
    for (const o of enemies) { if (o === e || o.dead) continue; const hp = enemyHit(o); if (Math.hypot(hp.x - e.x, hp.y - (e.y - 16)) < 120 + hp.r) { applyBurn(o, 4, 2.6); o.poison = Math.max(o.poison || 0, 3); o.poisonT = Math.max(o.poisonT || 0, 3); } }
  }
  if (hasRelic('hand') && Math.random() < 0.15) { const hr = hasSynergy('ghost_mirror') ? 100 : 80; fx.push({ type: 'explosion', x: e.x, y: e.y - 16, t: 0, dur: 0.32, r: hr, col: '#d9a0ff' }); aoeDamage(e.x, e.y - 10, hr, 12, 90, { col: '#d9a0ff' }); }
  // 시너지: 피의 성배 의식 — 8킬마다 HP +1 추가 회복 / 처형인의 대못 — 처치 시 구르기 쿨 -0.4초
  if (hasSynergy('blood_rite')) { player.synKills = (player.synKills || 0) + 1; if (player.synKills >= 8) { player.synKills = 0; healPlayer(1); } }
  if (hasSynergy('exec_nail') && player.rollCd > 0) { player.rollCd = Math.max(0, player.rollCd - 0.4); }
  // Exec skill: guillotine kill heal
  if (player.cls === 'exec' && player.guillotineMark > 0) { healPlayer(HEAL_CFG.guillotineKill); addMadness(MAD_CFG.guillotineKill); player.guillotineMark--; }
  fx.push({ type: 'death', x: e.x, y: e.y - 20, t: 0, dur: 0.5, col: e.cursed ? '#ff3a8a' : ((e.elite || e.miniboss) ? '#ff7a4a' : (e.type === 'boss_flesh' ? '#a8d84a' : '#c2282f')), r: e.r + (e.boss ? 34 : 0) });
  bloodBurst(e.x, e.y - e.r * 0.55, e.boss ? 24 : ((e.elite || e.miniboss) ? 12 : 8), null, particleColorFor(e), e.boss ? 1.5 : 1);
  if (Math.random() < 0.5) smokePuff(e.x, e.y - e.r * 0.4, 2, '#2a2226', 12);
  App.shake = Math.max(App.shake, e.boss ? 20 : (e.miniboss ? 12 : 4));
  if (e.boss) App.hitstop = Math.max(App.hitstop, 0.09);
  if (e.boss) { onBossKilled(e); return; }
  if (e.miniboss) { onMinibossKilled(e); return; }
  if ((run.room.type === 'battle' || run.room.type === 'rift') && enemies.every(x => x.dead) && App.mode === 'run') {
    afterClear();
  }
}

function dropCoins(x, y, total) {
  const n = Math.max(1, Math.min(10, Math.round(total / 3)));
  let left = total;
  for (let i = 0; i < n; i++) {
    const v = i === n - 1 ? left : Math.max(1, Math.round(total / n + rand(-1, 1)));
    left -= v; if (left < 0) { /* adjust */ }
    const a = rand(0, TAU), sp = rand(30, 110);
    pickups.push({ kind: 'coin', x, y: y - 8, r: 9, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, val: v, seed: rand(0, 9), t: 0 });
  }
}

/* ---------------- Player damage ---------------- */
/* v2.6.1 생명(VIT) 받는 피해 감쇄율 — 로비 VIT 1당 -2% · 인런 생명 연마(upg.VIT) 1당 -1% (최대 35%) */
function vitDamageCut() {
  if (!player || !player.stats) return 0;
  const c = (typeof VIT_DMG_CUT !== 'undefined') ? VIT_DMG_CUT : { perLob: 0.02, perUpg: 0.01, cap: 0.35 };
  return Math.min(c.cap, (player.stats.VIT || 0) * c.perLob + ((run && run.upg) ? (run.upg.VIT || 0) : 0) * c.perUpg);
}
function hurtPlayer(amount, source) {
  if (App.mode !== 'run' || !player) return;
  if (player.god) return;
  if (player.down) return;   // v2.5.0 빈사 중에는 추가 피해 없음
  if (player.invuln > 0 || player.rollT > 0) return;
  /* v2.2 사슬 철벽 축복 — 피격 시 1회성 무적 방어막(쿨 18초): 첫 피격을 완전히 막아낸다 */
  if (hasBlessing('chain_bulwark') && (player.blessBarrierCd || 0) <= 0) {
    const blv = blessLv('chain_bulwark');
    player.blessBarrierCd = Math.max(8, 18 - 3 * (blv - 1)); player.invuln = 1.2 + 0.2 * (blv - 1);
    addText(player.x, player.y - 92, '사슬 철벽!', '#e6dcc4', true);
    fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.5, r0: 24, r1: 112, col: '#c9c2b0' });
    sparks(player.x, player.y - 30, 10, '#e6dcc4', null, 1.5, 1.2);
    sfx('parry'); toast('사슬 철벽 — 무적 방어막이 공격을 막아냈다 (쿨 18초)', 'gold');
    updateHud(); return;
  }
  let dmg = amount;
  if (player.buffs.dr > 0) dmg *= 0.4;
  if (player.buffs.gunnerGuard > 0) dmg *= 0.65;   // v2.5.7 중갑 탄약수 Q — 시전 중 받는 피해 35% 감소
  if (player.buffs.frenzy > 0) dmg *= 1.25;
  if (hasRelic('plate')) dmg *= 0.88;
  if (hasSynergy('mad_vow')) dmg *= 1.15;
  if (activeCurse() === 'greed') dmg *= 1.15;
  if (hasBlessing('chain_bulwark')) dmg *= Math.max(0.3, 1 - 0.10 * blessLv('chain_bulwark'));   // 사슬 철벽 — 중첩 배율(-10%×Lv)
  if (activeCurse() === 'brittle') dmg *= 1.15;    // v2.2 유리 심장 저주 — 받는 피해 +15%
  /* v2.6.1 생명(VIT) 상향 — VIT 1당 받는 피해 -2% · 인런 생명 연마(upg.VIT) 1당 -1%, 합산 감쇄율 최대 35% */
  dmg *= 1 - vitDamageCut();
  /* v2.6.2 무명의 노기사 — 호위 태세(본인 -35% · 주변 파티원 -25%) + 고유 패시브 「이뤄지지 못한 기사도」(-10%, VIT 감쇄와 별도 곱연산) */
  {
    const _Q = (typeof OATH_Q_CFG !== 'undefined') ? OATH_Q_CFG : { selfDr: 0.35, partyDr: 0.25 };
    /* 호위 태세: 시전자 본인 -35%(nameless_knight) · 반경 220px 파티원(다른 직업 포함) -25% */
    if (player.cls === 'nameless_knight' && player.buffs.oathGuard > 0) dmg *= 1 - _Q.selfDr;
    else if (player.buffs.oathWard > 0) dmg *= 1 - _Q.partyDr;
    /* 고유 패시브 「이뤄지지 못한 기사도」 — VIT 감쇄·호위 태세와 별도 곱연산 -10% */
    if (player.cls === 'nameless_knight' && oathPassiveActive()) dmg *= 1 - OATH_PASSIVE_CFG.dmgCut;
  }
  // 강철의 수의 (plate + shroud): 층당 1회 피격 피해 50% 감쇠
  if (hasSynergy('steel_shroud') && player.synShroudFloor !== run.floor) {
    player.synShroudFloor = run.floor; dmg *= 0.5;
    addText(player.x, player.y - 90, '강철의 수의!', '#dbe6f5', false);
    fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.4, r0: 22, r1: 84, col: '#dbe6f5' });
  }
  dmg = Math.max(1, Math.round(dmg));
  if (player.rune && player.rune.hp > 0) {
    const absorbed = Math.min(player.rune.hp, dmg); player.rune.hp -= absorbed; dmg -= absorbed;
    fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.35, r0: 34, r1: 64, col: '#5ad1e8' });
    if (player.rune.hp <= 0) { player.rune = null; toast('보호막이 부서졌다', 'violet'); }
    if (dmg <= 0) { player.invuln = 0.3; addText(player.x, player.y - 70, '방어!', '#5ad1e8', false); updateHud(); return; }
  }
  player.hp -= dmg; player.invuln = 0.55; player.hitFlash = 0.25; App.shake = Math.max(App.shake, 8); player.hitsTaken++;
  trackFightHit();   // v2.2 보스·중간보스 노히트 판정
  sfx('hurt');
  addText(player.x, player.y - 72, '-' + dmg, '#ff5a4a', true);
  const srcName = typeof source === 'string' ? source : (source && source.def ? source.def.ko : '알 수 없는 것');
  const boneMul = hasRelic('bone') ? 0.75 : 1;
  if (source === 'stalker' || (source && source.type === 'stalker')) addFear(12 * (1 - resist()) * boneMul); else addFear(7 * (1 - resist()) * boneMul);
  if (hasRelic('moth') && Math.random() < 0.25) { player.fear = Math.max(0, player.fear - 10); addText(player.x, player.y - 86, '공포 -10', '#cdb6ff', false); }
  if (hasRelic('coin')) addMadness(MAD_CFG.coinHurt);
  /* 거울 조각 반사 — v2.4.0 저주 반사경 시너지: 반사 피해 3배 + 피격 시 30% 확률로 적 탄막 반사 */
  if (hasRelic('mirror')) { fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.3, r0: 20, r1: 110, col: '#9fd6e8' }); aoeDamage(player.x, player.y - 24, 110, (hasSynergy('ghost_mirror') ? 16 : 10) * (hasSynergy('cursed_reflector') ? 3 : 1), 60, { col: '#9fd6e8' }); }
  if (hasSynergy('cursed_reflector') && Math.random() < 0.30) {
    let rf = 0;
    for (const pj of projectiles) {
      if (pj.team !== 'e') continue;
      if (Math.hypot(pj.x - player.x, pj.y - (player.y - 24)) > 320) continue;
      const tgt = nearestEnemy(pj.x, pj.y, 600);
      const a = tgt ? Math.atan2((tgt.y - tgt.r * 0.5) - pj.y, tgt.x - pj.x) : Math.atan2(-pj.vy, -pj.vx);
      const sp = Math.max(240, Math.hypot(pj.vx, pj.vy) * 1.15);
      pj.team = 'p'; pj.vx = Math.cos(a) * sp; pj.vy = Math.sin(a) * sp; pj.ang = a; pj.kbA = a;
      pj.dmg = Math.max(8, Math.round((pj.dmg || 10) * 3)); pj.col = '#bfe6ff'; pj.type = 'revolver'; pj.parryable = true;
      pj.life = Math.max(pj.life, 1.3); pj.maxLife = Math.max(pj.maxLife, 1.3); pj.hitIds = []; pj.pierce = 2; pj.rarity = 2; pj.crit = false;
      rf++;
    }
    if (rf > 0) { fx.push({ type: 'ring', x: player.x, y: player.y - 24, t: 0, dur: 0.45, r0: 26, r1: 140, col: '#bfe6ff' }); sparks(player.x, player.y - 24, 8, '#bfe6ff', null, 1.4, 1.1); addText(player.x, player.y - 90, '반사! ×' + rf, '#bfe6ff', true); }
  }
  /* v2.4.0 시너지 혈압 과부하 — 피격 시 주변 적 2초 출혈 반격 */
  if (hasSynergy('blood_pressure')) {
    fx.push({ type: 'ring', x: player.x, y: player.y - 24, t: 0, dur: 0.35, r0: 18, r1: 112, col: '#ff4a5a', flat: 1 });
    for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); if (Math.hypot(hp.x - player.x, hp.y - (player.y - 24)) < 112 + hp.r) applyBleed(e, 3, 2.0); }
  }
  /* v2.2 가시 면류관 축복 — 피격 시 주변 적에게 가시 피해 18 반사 (정확히 18 고정) */
  if (hasBlessing('thorn_crown')) {
    fx.push({ type: 'thornring', x: player.x, y: player.y - 24, t: 0, dur: 0.42, r0: 22, r1: 120, col: '#ffcf5a', clipX: player.x, clipY: player.y - 24, clipR: 120 });
    for (const e of enemies) {
      if (e.dead) continue;
      const hp = enemyHit(e);
      if (Math.hypot(hp.x - player.x, hp.y - (player.y - 24)) < 120 + hp.r) damageEnemy(e, 18 * blessLv('thorn_crown'), { crit: false, kb: 50, kbA: Math.atan2(hp.y - (player.y - 24), hp.x - player.x), col: '#ffcf5a' });
    }
  }
  updateHud();
  if (player.hp <= 0) {
    if (hasRelic('shroud') && !player.shroudUsed) {
      player.shroudUsed = true; player.hp = Math.round(player.maxHp * HEAL_CFG.shroudRevivePct); player.invuln = 2.2;
      toast('부러진 수의가 죽음을 대신 받았다!', 'violet');
      fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.9, r0: 20, r1: 200, col: '#e0d8ff' });
      updateHud();
    }
    /* v2.5.0 파티 — HP 0 이면 바로 사망하지 않고 빈사(다운) 상태로: v2.5.2 시간 제한 없이 아군 부활(또는 다음 방 자동 소생) 대기 OR 전원 다운 시 전멸 */
    else if (isPartyRun() && typeof partyDownPlayer === 'function') partyDownPlayer(srcName);
    else die(srcName);
  }
}
function die(causeText) {
  if (App.mode !== 'run') return;
  App.mode = 'dead';
  const coinGems = Math.floor(run.coins / 100);
  if (coinGems > 0) { save.gems += coinGems; save.totalGems = (save.totalGems || 0) + coinGems; run.gemsEarned += coinGems; run.gemLog.coins = coinGems; }
  const remainCoins = Math.floor(run.coins * 0.5);
  if (remainCoins >= 20) save.remains.push({ floor: run.floor, coins: remainCoins });
  save.bestFloor = Math.max(save.bestFloor || 0, run.floor);
  save.bestDepth = Math.max(save.bestDepth || 0, run.depth);
  persist();
  if (typeof cloudEvent === 'function') cloudEvent('death');   // 사망 정산 즉시 저장
  const sum = {
    victory: false, floor: run.floor, depth: run.depth, roomType: run.room ? run.room.type : 'battle',
    cause: causeText || '어둠', gems: run.gemsEarned, gemLog: Object.assign({}, run.gemLog), coins: run.coins, coinGems,
    kills: run.kills, roomsCleared: run.roomsCleared, newCodex: run.newCodex.slice(), remains: coinGems >= 0 ? remainCoins : 0,
    hadRemains: remainCoins >= 20, time: Math.max(0, Math.round(App.time - run.startTime)),
    fearBranches: run.fearBranches.slice(), madBranches: run.madBranches.slice(), totalGems: save.gems, cls: player.cls,
    synergies: typeof activeSynergies === 'function' ? activeSynergies().length : 0, cleared: false, partySize: run.partySize || 1
  };
  run.summary = sum;
  if (typeof recordRunResult === 'function') recordRunResult(sum);   // v2.0 생존 랭킹 기록
  if (typeof partyOnPlayerDead === 'function') partyOnPlayerDead(causeText);
  openDeathModal(sum);
}

/* ---------------- Skills ---------------- */
function useSkill() {
  if (App.mode !== 'run' || App.modal || !player) return;
  if (player.down) return;
  /* v2.5.6 맹인 납도 검객 — 발도 태세 중 Q 재입력 = 즉시 납도(찰컥) → 참격 일제 폭발 후 쿨 시작 */
  if (player.cls === 'blind_iaido' && player.iaidoStance) { iaidoSheath(); return; }
  if (player.skillCd > 0) return;
  const cls = CLASS_MAP[player.cls];
  /* v2.1 레벨업 고유 스킬(Q) 성장 — 레벨에 따라 쿨타임 감소(레벨당 -3.5%) · 피해/효과 계수 상승(레벨당 +7%) */
  const lv = player.level || (save.classes[player.cls] ? save.classes[player.cls].level : 1);
  /* v2.5.6 맹인 납도 검객 Q — 발도 태세 진입 시에는 쿨타임을 걸지 않고 '납도 후' 쿨타임 시작 */
  const _deferCd = (player.cls === 'blind_iaido');
  if (!_deferCd) player.skillCd = skillCdMax(player.cls, lv);
  player.skillUses++;
  const aim = player.aim, pc = { x: player.x, y: player.y - 28 };
  const W = player.weapons[player.slot]; const dmgV = (W ? wStats(W).dmg : 20) * skillDmgMul(lv) * sanitySkillDmgMul();
  const C = {
    exec() {
      // 단두대 처형 — 판정: (tx,ty) 중심 반지름 150 원. 모든 이펙트는 이 원 안으로 클립된다.
      const R = 150, tx = pc.x + Math.cos(aim) * 84, ty = pc.y + Math.sin(aim) * 84;
      const cl = { clipX: tx, clipY: ty, clipR: R };
      fx.push(Object.assign({ type: 'execSlam', x: tx, y: ty, ang: aim, t: 0, dur: 0.6 }, cl));
      fx.push(Object.assign({ type: 'slash', style: 'greatsword', x: pc.x, y: pc.y, aim, range: R, arc: 2.05, t: 0, dur: 0.38, col: '#ff6a5a', col2: '#7a1018', r: 3, wtype: 'exec_axe', heavy: true }, cl));
      fx.push(Object.assign({ type: 'crack', x: tx, y: ty, r: 112, t: 0, dur: 0.9, col: '#ff3a2a', seed: (uid * 37) % 1000 }, cl));
      fx.push(Object.assign({ type: 'shockwave', x: tx, y: ty, r0: 22, r1: R, t: 0, dur: 0.46, col: '#ff4a3a' }, cl));
      fx.push(Object.assign({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.42, r: R, col: '#ff5a4a' }, cl));
      dustPuff(tx, ty, 6, { power: 1.1, size: 13 }); smokePuff(tx, ty, 5, '#3a3034', 16); bloodBurst(tx, ty, 20, null, '#c2282f', 1.45); sparks(tx, ty, 10, '#ffb14a', null, 1.6, 1.1);
      aoeDamage(tx, ty, R, dmgV * 1.6 + 12, 290, { col: '#ff5a4a', hit: 'blunt' });
      player.guillotineMark = 3; App.shake = 15; App.hitstop = Math.max(App.hitstop, 0.06);
    },
    powder() {
      for (let i = -1; i <= 1; i++) {
        const a = aim + i * 0.55, mx = pc.x + Math.cos(a) * 80, my = pc.y + Math.sin(a) * 80;
        mines.push({ x: mx, y: my, r: 26, t: 0, arm: 0.35, dmg: calcDamage(dmgV * 0.95 + 6), light: 0.5, seed: rand(0, 9) });
        fx.push({ type: 'ring', x: mx, y: my, t: 0, dur: 0.4, r0: 6, r1: 26, col: '#ffb14a' });
        smokePuff(mx, my - 4, 2, '#5a4a3a', 8);
      }
player.buffs.lightT = 3;
    },
    flag() {
      const R = 135, self = Math.round(player.maxHp * 0.05);
      player.hp = Math.max(1, player.hp - self);
      // 속죄의 가시 — 판정 반지름 135 원 = 가시 고리 외곽
      fx.push({ type: 'thornring', x: pc.x, y: pc.y, t: 0, dur: 0.5, r0: 22, r1: R, col: '#ff6a6a', clipX: pc.x, clipY: pc.y, clipR: R });
      fx.push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.36, r0: 20, r1: R, col: '#ff6a6a', clipX: pc.x, clipY: pc.y, clipR: R });
      bloodBurst(player.x, player.y - 36, 8, -Math.PI / 2, '#c2282f', 0.8);
      const hits = aoeDamage(pc.x, pc.y, R, dmgV * 1.3 + 10, 120, { col: '#ff8a80' });
      if (hits >= 2) { healPlayer(self); player.fear = Math.max(0, player.fear - 5 * (hasRelic('candle') ? 1.35 : 1)); addText(player.x, player.y - 92, '흡수!', '#ffd0c0', true); enemies.forEach(e => { if (!e.dead) { const hp = enemyHit(e); if (Math.hypot(hp.x - pc.x, hp.y - pc.y) < R + hp.r) { for (let i = 0; i < 3; i++) spawnParticle({ x: e.x + rand(-8, 8), y: e.y - e.r * .6, vx: (pc.x - e.x) * 1.2 + rand(-30, 30), vy: (pc.y - e.y) * 1.2 + rand(-30, 30), g: 0, dur: 0.42, size: rand(2, 4), col: '#ff8a80', col2: '#7a1018', kind: 'blood', drag: 0.6 }); } } }); }
      else addText(player.x, player.y - 88, '자해 ' + self, '#ff6a6a', false);
      App.shake = 6; App.hitstop = Math.max(App.hitstop, 0.03);
    },
    plague() {
      // 역병 플라스크 — 독안개 반지름 118 = 링/구덩이 외곽
      const R = 118, tx = pc.x + Math.cos(aim) * 90, ty = pc.y + Math.sin(aim) * 90;
      zones.push({ x: tx, y: ty, r: R, t: 0, dur: 5, dmg: calcDamage(dmgV * 0.22 + 2), tick: 0, type: 'poison', col: '#9be27a' });
      fx.push({ type: 'flask', x: pc.x, y: pc.y, x2: tx, y2: ty, t: 0, dur: 0.42, col: '#9be27a' });
      fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.6, r0: 10, r1: R, col: '#9be27a' });
      smokePuff(tx, ty - 6, 10, '#5a8a3a', 22);
    },
    abyss() {
      // 공허 촉수 — 판정 반지름 165 = 룬진/링 외곽
      const R = 165, tx = pc.x + Math.cos(aim) * 70, ty = pc.y + Math.sin(aim) * 70;
      zones.push({ x: tx, y: ty, r: R, t: 0, dur: 3.2, dmg: calcDamage(dmgV * 0.42 + 4) * (1 + player.fear * 0.01), tick: 0, type: 'tentacle', col: '#b48bff', root: true });
      fx.push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 3.2, col: '#b48bff' });
      fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.55, r0: 20, r1: R, col: '#b48bff' });
      smokePuff(tx, ty - 4, 6, '#4a2a7a', 20);
      App.shake = 6;
    },
    grave() {
      // 연막 도약 — 착지 충격 반지름 90 = 링 외곽
      const R = 90, dx = Math.cos(aim), dy = Math.sin(aim);
      player.rollT = 0.24; player.invuln = Math.max(player.invuln, 0.34); player.rollDir = { x: dx, y: dy }; player.skillRoll = true;
      for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); if (Math.hypot(hp.x - pc.x, hp.y - pc.y) < R + hp.r) { damageEnemy(e, calcDamage(dmgV * 1.1 + 8), { crit: false, kb: 60, col: '#ffe08a' }); e.marked = 8; fx.push({ type: 'ring', x: e.x, y: e.y - e.r * .6, t: 0, dur: 0.4, r0: 8, r1: 52, col: '#ffe08a' }); } }
      for (let i = 0; i < 8; i++) smokePuff(player.x + dx * i * 12, player.y - 12 + dy * i * 12, 1, '#3a3a42', 16);
      fx.push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.45, r0: 14, r1: R, col: '#c9c9c9' });
      sparks(pc.x, pc.y, 6, '#ffe08a', aim, 0.9, 1.1);
      App.shake = 4;
    },
    wraith() {
      const n = 6, Wp = wStats(W), RANGE = 600;
      for (let i = 0; i < n; i++) {
        const a = aim + (i - (n - 1) / 2) * 0.13;
        const crit = Math.random() < critChance() + 0.15;
        const bx = pc.x + Math.cos(a) * 24, by = pc.y + Math.sin(a) * 24;
        shoot({ x: bx, y: by, ang: a, spd: 1000, range: RANGE, dmg: calcDamage(dmgV * 0.45 + 3) * (crit ? 1.8 : 1), type: 'revolver', crit, kb: 30, col: '#bfe0ff', rarity: 1, pierce: 2 });
        fx.push(Object.assign(muzzleFx('revolver', bx, by, a), { col: '#bfe0ff', big: i === 2, t: -i * 0.012, dur: 0.14 }));
        if (crit && Wp.mag != null) { player.ammo = Wp.mag; player.reloadT = 0; }
      }
      smokePuff(pc.x + Math.cos(aim) * 34, pc.y + Math.sin(aim) * 34, 4, '#4a4c5a', 10);
      App.shake = 7; App.hitstop = Math.max(App.hitstop, 0.03);
    },
    inq() {
      // 심판의 성화 — 성역 반지름 110 = 룬진 외곽
      const R = 110, tx = pc.x + Math.cos(aim) * 80, ty = pc.y + Math.sin(aim) * 80;
      zones.push({ x: tx, y: ty, r: R, t: 0, dur: 1.1, dmg: calcDamage(dmgV * 1.8 + 16), tick: 0, type: 'holy', col: '#ffe08a', once: true });
      fx.push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 1.1, col: '#ffe08a', holy: true });
      fx.push({ type: 'pillar', x: tx, y: ty, t: 0, dur: 0.75, w: 92, col: '#ffe08a' });
      embers(tx, ty, 16, '#ffcf5a', 46);
      sparks(tx, ty, 10, '#fff2b8', -Math.PI / 2, 1.1, 1.4);
      player.torch = Math.min(100, player.torch + 25); player.buffs.lightT = 4;
      for (const e of enemies) if (!e.dead && isInDark(e)) e.revealed = 4;
      App.shake = 9; App.hitstop = Math.max(App.hitstop, 0.035);
    },
    iron() {
      // 쇠사슬 돌진 — 판정: 전방 부채꼴(반지름 190 · 각 1.4rad) = 참격 섹터와 동일
      const R = 190, ARC = 1.4, dx = Math.cos(aim), dy = Math.sin(aim);
      player.rollT = 0.26; player.invuln = Math.max(player.invuln, 0.4); player.rollDir = { x: dx, y: dy }; player.skillRoll = true;
      player.buffs.dr = 3;
      for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); if (sectorHitsCircle(pc.x, pc.y, aim, R, ARC, hp.x, hp.y, hp.r)) damageEnemy(e, calcDamage(dmgV * 1.5 + 12), { crit: false, kb: 300, kbA: aim, col: '#d6dae0' }); }
      fx.push({ type: 'slash', style: 'halberd', x: pc.x, y: pc.y, aim, range: R, arc: ARC, t: 0, dur: 0.34, col: '#d6dae0', col2: '#5a5f68', r: 2, wtype: 'shield', heavy: true, after: 2 });
      fx.push({ type: 'shockwave', x: pc.x + dx * 60, y: pc.y + dy * 60, r0: 16, r1: 120, t: 0, dur: 0.4, col: '#d6dae0', dir: aim, clipSec: { x: pc.x, y: pc.y, aim, range: R, arc: ARC } });
      for (let i = 0; i < 6; i++) smokePuff(player.x + dx * i * 14, player.y - 8 + dy * i * 14, 1, '#4a4448', 14);
      sparks(pc.x + dx * 40, pc.y + dy * 40, 8, '#d6dae0', aim, 0.8, 1.2);
      App.shake = 8; App.hitstop = Math.max(App.hitstop, 0.035);
    },
    fortune() {
      for (let i = -1; i <= 1; i++) {
        const a = aim + i * 0.35, kind = pick(['bleed', 'fear', 'weak']);
        const bx = pc.x + Math.cos(a) * 18, by = pc.y + Math.sin(a) * 18;
        shoot({ x: bx, y: by, ang: a, spd: 660, range: 660 * 1.6, dmg: calcDamage(dmgV * 0.85 + 6), type: 'tarot', pierce: 1, crit: false, kb: 20, col: '#ff8ac0', homing: 3.6, rarity: 2, cardEffect: kind });
        fx.push(muzzleFx('tarot', bx, by, a, { t: -i * 0.02, dur: 0.16 }));
      }
      App.shake = 4;
    },
    hound() {
      const hd = calcDamage(dmgV * 0.22 + 3);
      for (let i = 0; i < 2; i++) {
        const hx = player.x + (i ? 30 : -30), hy = player.y + 10;
        hounds.push({ x: hx, y: hy, r: 12, t: 0, dur: 10, atkCd: 0.3, target: null, ang: rand(0, 6.28), biteT: 0, trail: [], dmg: hd });
        fx.push({ type: 'rune', x: hx, y: hy, r: 44, t: 0, dur: 1.0, col: '#ff4a3a', small: true });
        bloodBurst(hx, hy - 12, 7, -Math.PI / 2, '#c2282f', 0.9);
      }
      smokePuff(player.x, player.y, 5, '#4a1a1e', 18);

    },
    bank() {
      const spend = Math.min(run.coins, 25);
      run.coins -= spend;
      const mul = 1 + spend * 0.025;
      const dirs = [];
      for (let i = 0; i < 7; i++) dirs.push(aim + (i - 3) * 0.14 + rand(-.04, .04));
      for (let i = 0; i < 7; i++) {
        const a = dirs[i];
        const bx = pc.x + Math.cos(a) * 24, by = pc.y + Math.sin(a) * 24;
        shoot({ x: bx, y: by, ang: a, spd: 850, range: 850 * 0.62, dmg: calcDamage((dmgV * 0.42 + 3) * mul), type: 'coin', pierce: 2, crit: Math.random() < critChance(), kb: 40, col: '#ffd76b' });
      }
      const ma = dirs[3];
      fx.push(muzzleFx('revolver', pc.x + Math.cos(ma) * 24, pc.y + Math.sin(ma) * 24, ma, { col: '#ffd76b', big: true, dur: 0.16 }));
      sparks(pc.x + Math.cos(aim) * 30, pc.y + Math.sin(aim) * 30, 8, '#ffe6a8', aim, 0.6, 1.2);
      addText(player.x, player.y - 86, spend ? `-${spend} 코인` : '빈주머니!', '#ffd76b', true);
      App.shake = 5;
      updateHud();
    },
    /* ===== v2.4.0 신규 5직업 고유 스킬(Q) ===== */
    tormentor() {
      /* 과열 태엽 폭발 — 주변 360° 밀쳐내기 + 2.5초 둔화 + 5초간 내 공속 +35% 가속 (제자리) */
      const R = 162;
      fx.push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.52, r0: 20, r1: R, col: '#ffb44a', flat: 1 });
      fx.push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.46, r0: 16, r1: R, col: '#ffcf6e', flat: 1 });
      sparks(pc.x, pc.y, 16, '#ffb44a', null, 1.8, 1.25);
      smokePuff(pc.x, pc.y, 9, '#4a4038', 20);
      embers(pc.x, pc.y, 14, '#ff9a2e', 44);
      for (const e of enemies) {
        if (e.dead) continue;
        const hp = enemyHit(e);
        if (Math.hypot(hp.x - pc.x, hp.y - pc.y) < R + hp.r) {
          damageEnemy(e, calcDamage(dmgV * 1.25 + 10), { crit: false, kb: 290, kbA: Math.atan2(hp.y - pc.y, hp.x - pc.x), col: '#ffb44a' });
          if (!e.dead) e.slow = Math.max(e.slow || 0, 2.5);
        }
      }
      player.buffs.overclock = 5;
      addText(player.x, player.y - 98, '과열 태엽! 공속 +35% (5초)', '#ffd76b', true);

      App.shake = 10; App.hitstop = Math.max(App.hitstop, 0.04);
    },
    violinist() {
      /* 광기의 진혼곡 — 광역 음파: 2초 혼란·둔화 + 공포/광기 중 높은 게이지 12% 진정 */
      const R = 176;
      fx.push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.72, r0: 24, r1: R + 18, col: '#c2282f', flat: 1 });
      for (let i = 0; i < 3; i++) fx.push({ type: 'ring', x: pc.x, y: pc.y, t: -i * 0.09, dur: 0.52, r0: 14, r1: R * (0.72 + 0.14 * i), col: i === 1 ? '#ff8ac0' : '#ff5a7a' });
      sparks(pc.x, pc.y, 14, '#ff8ac0', null, 1.6, 1.1);
      for (const e of enemies) {
        if (e.dead) continue;
        const hp = enemyHit(e);
        if (Math.hypot(hp.x - pc.x, hp.y - pc.y) < R + hp.r) {
          damageEnemy(e, calcDamage(dmgV * 1.15 + 8), { crit: false, kb: 30, col: '#ff6a8a' });
          if (!e.dead) { e.slow = Math.max(e.slow || 0, 2.0); e.confuse = Math.max(e.confuse || 0, 2.0); addText(e.x, e.y - e.r - 26, '혼란·둔화', '#ffb0d8', false); }
        }
      }
      /* 공포·광기 중 높은 게이지 12% 진정 (12 포인트 감소) */
      const hiFear = (player.fear || 0) >= (player.madness || 0);
      const before = hiFear ? player.fear : player.madness;
      const cut = Math.min(before, 12);
      if (hiFear) player.fear = Math.max(0, player.fear - cut); else player.madness = Math.max(0, player.madness - cut);
      addText(player.x, player.y - 98, cut > 0 ? `${hiFear ? '공포' : '광기'} -${Math.round(cut)}% 진정` : '광기의 진혼곡', '#ffd0e6', true);

      App.shake = 7; App.hitstop = Math.max(App.hitstop, 0.03);
    },
    mirror_witch() {
      /* 거울 프리즘 방벽 — 3.5초 회전하는 거울 파편 방벽: 적 원거리 탄막 반사 + 스친 적 파편 피해 */
      player.mirrorWall = { t: 3.5, dur: 3.5, ang: 0, tick: 0 };
      fx.push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.55, r0: 14, r1: 100, col: '#9fd6e8' });
      sparks(player.x, player.y - 28, 16, '#bfeaff', null, 1.6, 1.15);
      addText(player.x, player.y - 98, '거울 프리즘 방벽 (3.5초)', '#bfeaff', true);

      player.buffs.lightT = Math.max(player.buffs.lightT || 0, 3.5);
      App.shake = 4;
    },
    leech_host() {
      /* 피거머리 대발생 — 4초간 주변 적에게 달라붙어 지속 출혈 피해. 회복은 틱당 2 · 1회당 상한(최대 12, 최대 HP 8%) */
      const L = (typeof LEECH_CFG !== 'undefined') ? LEECH_CFG : { tick: 0.5, skillDur: 4.0, skillR: 170, skillTickHeal: 2, skillMaxHpPct: 0.08, skillMaxCap: 12 };
      const cap = Math.max(0, Math.min(L.skillMaxCap, Math.round(player.maxHp * L.skillMaxHpPct)));
      player.leechSkillLeft = cap;
      zones.push({ x: player.x, y: player.y - 16, r: L.skillR, t: 0, dur: L.skillDur, dmg: calcDamage(dmgV * 0.30 + 2), tick: 0, type: 'leechswarm', col: '#e04a5a', follow: true });
      fx.push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.6, r0: 16, r1: L.skillR, col: '#ff4a5a', flat: 1 });
      bloodBurst(player.x, player.y - 30, 16, null, '#c2282f', 1.15);
      smokePuff(player.x, player.y, 7, '#4a1a1e', 20);
      addText(player.x, player.y - 98, `피거머리 대발생 · 회복 상한 ${cap}HP`, '#ff8a8a', true);

      App.shake = 5;
    },
    jester() {
      /* 광기의 대낫 원무 — 제자리 전방 240° 거대한 핏빛 초승달 호 + 출혈 + 적중 수만큼 3초 치명/공속 보너스 (광기 +4) */
      const R = 190, ARC = 240 * Math.PI / 180;
      fx.push({ type: 'slash', style: 'jester', x: pc.x, y: pc.y, aim, range: R, arc: ARC, t: 0, dur: 0.44, col: '#ff2a4a', col2: '#5a0a14', r: 3, wtype: 'jester_scythe', heavy: true, dir: 1, swingDur: 0.26 });
      fx.push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.52, r0: 26, r1: R, col: '#ff3a4a', flat: 1 });
      fx.push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.5, r0: 20, r1: R, col: '#ff2a4a', flat: 1 });
      bloodBurst(pc.x + Math.cos(aim) * 70, pc.y + Math.sin(aim) * 70, 18, aim, '#c2282f', 1.35);
      sparks(pc.x, pc.y, 12, '#ff5a6a', aim, 1.6, 1.2);
      let hits = 0;
      for (const e of enemies) {
        if (e.dead) continue;
        const hp = enemyHit(e);
        if (sectorHitsCircle(pc.x, pc.y, aim, R, ARC, hp.x, hp.y, hp.r)) {
          applyBleed(e, 4, 3.0);
          damageEnemy(e, calcDamage(dmgV * 1.55 + 12), { crit: Math.random() < critChance(), kb: 140, kbA: aim, col: '#ff3a4a' });
          hits++;
        }
      }
      if (hits > 0) {
        player.buffs.carnivalT = 3;
        player.buffs.carnivalCrit = Math.min(0.45, 0.08 * hits);
        player.buffs.carnivalSpd = Math.min(0.36, 0.06 * hits);
        addText(player.x, player.y - 100, `적중 ${hits} — 3초간 치명 +${Math.round(player.buffs.carnivalCrit * 100)}% · 공속 +${Math.round(player.buffs.carnivalSpd * 100)}%`, '#ffd0a0', true);
      }
      addMadness(4);

      App.shake = 9; App.hitstop = Math.max(App.hitstop, 0.045);
    },
    /* ===== v2.5.3 신규 5직업 고유 스킬(Q) ===== */
    bloodmoon() {
      /* 혈월 분열 난무 — 전방에 거대 혈월 차크람 투척 → 5갈래 분열 → 던전 벽에서 최대 2회 바운스 → 전부 플레이어에게 일괄 회수 (관통 + 출혈) */
      const bx = pc.x + Math.cos(aim) * 20, by = pc.y + Math.sin(aim) * 20, sp = 820;
      const qd = calcDamage(dmgV * 0.75 + 5);
      projectiles.push({
        uid: ++uid, x: bx, y: by, ox: bx, oy: by, vx: Math.cos(aim) * sp, vy: Math.sin(aim) * sp, ang: aim, r: 22, range: 150, dmg: qd,
        team: 'p', type: 'chakram', life: 0.6, maxLife: 0.6, pierce: 99, crit: false, kb: 40, kbA: aim, col: '#ff4a5a', homing: 0, bounce: 0, pull: 0,
        rarity: 3, curse: null, spin: 0, hitIds: [], seed: rand(0, 9), cardEffect: null, grow: 0, maxR: 0, leech: 0, chain: 0,
        boom: 1, boomPhase: 'out', spinBack: 0, curve: 0, curDir: 1, trav: 0, rspd: sp, aim0: aim, qMoon: 1, splitAt: 110, qChild: 0, bleedQ: [3.2, 2.8]
      });
      fx.push({ type: 'ring', x: bx, y: by, t: 0, dur: 0.24, r0: 6, r1: 40, col: '#ff3a4a' });
      fx.push({ type: 'slash', style: 'greatsword', x: pc.x, y: pc.y, aim, range: 76, arc: 1.1, t: 0, dur: 0.22, col: '#ff2a3a', col2: '#5a0a14', r: 3, wtype: 'chakram', heavy: true, dir: 1, swingDur: 0.14 });
      sparks(bx, by, 8, '#ff6a6a', aim, 1.0, 1.1);
      addText(player.x, player.y - 98, '혈월 분열 난무!', '#ff5a5a', true);

      App.shake = 7; App.hitstop = Math.max(App.hitstop, 0.03);
    },
    ash_keeper() {
      /* 꺼지지 않는 업화 — 등불을 꽂아 어둠을 밝히고 횃불 +20% · 공포 -12% 정화 + 불꽃 고리 파동 피해·화상 */
      const R = 158, tx = clamp(pc.x + Math.cos(aim) * 60, ROOM.F.x1 + 40, ROOM.F.x2 - 40), ty = clamp(pc.y + Math.sin(aim) * 60 + 6, ROOM.F.y1 + 50, ROOM.F.y2 - 40);
      fx.push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.52, r0: 18, r1: R, col: '#ffcf6e', flat: 1 });
      fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.55, r0: 16, r1: R, col: '#ffb14a', flat: 1 });
      fx.push({ type: 'pillar', x: tx, y: ty, t: 0, dur: 0.72, w: 46, col: '#ffb14a' });
      fx.push({ type: 'ring', x: tx, y: ty, t: -0.09, dur: 0.6, r0: 20, r1: R * 0.72, col: '#ff7a3a', flat: 1 });
      fx.push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 1.0, col: '#ffb14a' });
      embers(tx, ty, 22, '#ffb14a', 52); sparks(tx, ty, 12, '#fff2b8', -Math.PI / 2, 1.2, 1.3);
      player.torch = Math.min(100, player.torch + 20);
      player.fear = Math.max(0, player.fear - 12 * (hasRelic('candle') ? 1.35 : 1));
      player.buffs.lightT = Math.max(player.buffs.lightT || 0, 6);
      for (const e of enemies) {
        if (e.dead) continue;
        const hp = enemyHit(e);
        if (Math.hypot(hp.x - tx, hp.y - ty) < R + hp.r) {
          applyBurn(e, 4, 2.6);
          damageEnemy(e, calcDamage(dmgV * 1.25 + 10), { crit: false, kb: 70, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: '#ffb14a', hit: 'flame' });
        }
      }
      addText(player.x, player.y - 98, '횃불 +20% · 공포 -12% · 시야 확장', '#ffd76b', true);

      App.shake = 6; App.hitstop = Math.max(App.hitstop, 0.03);
    },
    chain_warden() {
      /* 사슬 지옥 회오리 — 360° 사슬 철구 회오리로 주변 적을 중앙으로 끌어당긴 뒤(보스 제외) 강타 + 기절 */
      const R = 190, RS = 150;
      fx.push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.6, r0: 24, r1: R, col: '#d9a45c', flat: 1 });
      fx.push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.5, r0: 20, r1: R, col: '#ffcf6e', flat: 1 });
      fx.push({ type: 'slash', style: 'greatsword', x: pc.x, y: pc.y, aim, range: RS, arc: 6.28, t: -0.2, dur: 0.36, col: '#e6b46a', col2: '#6a4210', r: 3, wtype: 'meteor_hammer', heavy: true, dir: 1, swingDur: 0.2 });
      fx.push({ type: 'ring', x: pc.x, y: pc.y, t: -0.2, dur: 0.42, r0: 30, r1: RS, col: '#ffb14a', flat: 1 });
      sparks(pc.x, pc.y, 18, '#ffcf6e', null, 1.8, 1.3); dustPuff(pc.x, pc.y + 4, 6, { power: 1.2, size: 12 });
      let pulled = 0;
      for (const e of enemies) {
        if (e.dead) continue;
        const hp = enemyHit(e); const d = Math.hypot(hp.x - pc.x, hp.y - pc.y);
        if (d < R + hp.r) {
          let d2 = d;
          if (!e.boss && d > 46) { /* 보스 제외 그랩 — 중앙으로 끌어당김 */
            const a = Math.atan2(pc.y - hp.y, pc.x - hp.x), res = e.elite ? 0.5 : 1, mv = Math.max(0, d - 46) * res;
            e.x += Math.cos(a) * mv; e.y += Math.sin(a) * mv; d2 = d - mv; pulled++;
          }
          if (d < RS + hp.r * 0.5 || d2 < RS + hp.r * 0.5) {
            if (!e.boss) e.stun = Math.max(e.stun || 0, e.elite ? 0.7 : 1.15);
            damageEnemy(e, calcDamage(dmgV * 1.55 + 12), { crit: false, kb: 120, kbA: Math.atan2(hp.y - pc.y, hp.x - pc.x), col: '#e6b46a', hit: 'blunt' });
          }
        }
      }
      addText(player.x, player.y - 98, '사슬 지옥 회오리' + (pulled ? ' · ' + pulled + '명 끌어당김' : ''), '#ffd0a0', true);

      App.shake = 11; App.hitstop = Math.max(App.hitstop, 0.05);
    },
    bone_collector() {
      /* 해골 뼈무덤 — 뼈가시 덫(지속 피해·둔화) + 영혼불 자폭 해골 3마리 소환 */
      const R = 118, tx = clamp(pc.x + Math.cos(aim) * 84, ROOM.F.x1 + 40, ROOM.F.x2 - 40), ty = clamp(pc.y + Math.sin(aim) * 84 + 8, ROOM.F.y1 + 50, ROOM.F.y2 - 40);
      zones.push({ x: tx, y: ty, r: R, t: 0, dur: 5.0, dmg: calcDamage(dmgV * 0.24 + 2), tick: 0, type: 'bonetrap', col: '#e6dcc2' });
      fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.5, r0: 12, r1: R, col: '#e6dcc2', flat: 1 });
      fx.push({ type: 'crack', x: tx, y: ty, r: Math.round(R * 0.9), t: 0, dur: 0.8, col: '#e6dcc2', seed: (uid * 31) % 1000 });
      dustPuff(tx, ty, 6, { power: 1.0, size: 11 });
      const sd = calcDamage(dmgV * 0.95 + 8);
      for (let k = 0; k < 3; k++) {
        const a = aim + (k - 1) * 0.6, sx = player.x + Math.cos(a) * 34, sy = player.y + 12 + Math.sin(a) * 16;
        skulls.push({ x: sx, y: sy, r: 11, t: 0, dur: 6.0, spd: 190 + k * 16, target: null, dmg: sd, seed: rand(0, 6.28), boomR: 74, bob: rand(0, 6.28) });
        fx.push({ type: 'ring', x: sx, y: sy - 14, t: 0, dur: 0.4, r0: 6, r1: 30, col: '#9be27a' });
      }
      addText(player.x, player.y - 98, '해골 뼈무덤 · 영혼불 해골 3', '#9be27a', true);

      App.shake = 5;
    },
    thorn_chainer() {
      /* 혈사슬 오망진 — 거대한 핏빛 사슬 오망성 결계 → 범위 내 모든 적 X자 교차 절단 + 강한 출혈 */
      const R = 172, tx = clamp(pc.x + Math.cos(aim) * 96, ROOM.F.x1 + R * 0.45, ROOM.F.x2 - R * 0.45), ty = clamp(pc.y + Math.sin(aim) * 92 + 4, ROOM.F.y1 + R * 0.4, ROOM.F.y2 - R * 0.34);
      fx.push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 1.0, col: '#ff2a3a' });
      fx.push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.5, r0: 22, r1: R, col: '#ff3a4a', flat: 1 });
      for (let k = 0; k < 4; k++) {
        const a = [Math.PI * 0.25, Math.PI * 0.75, -Math.PI * 0.25, -Math.PI * 0.75][k];
        fx.push({ type: 'slash', style: 'katana', x: tx, y: ty, aim: a, range: R, arc: 0.46, t: -k * 0.06, dur: 0.34, col: '#ff2a3a', col2: '#5a0a14', r: 3, wtype: 'kusarigama', heavy: true, dir: k % 2 ? -1 : 1, swingDur: 0.16 });
      }
      bloodBurst(tx, ty, 22, null, '#c2282f', 1.5);
      sparks(tx, ty, 12, '#ff5a6a', null, 1.6, 1.2);
      let hits = 0;
      for (const e of enemies) {
        if (e.dead) continue;
        const hp = enemyHit(e);
        if (Math.hypot(hp.x - tx, hp.y - ty) < R + hp.r) {
          applyBleed(e, 4.0, 3.4);
          damageEnemy(e, calcDamage(dmgV * 1.55 + 12), { crit: Math.random() < critChance(), kb: 90, kbA: Math.atan2(hp.y - ty, hp.x - tx), col: '#ff2a3a', hit: 'slash' });
          hits++;
        }
      }
      addText(player.x, player.y - 100, '혈사슬 오망진' + (hits ? ' · ' + hits + '명 절단' : ''), '#ff6a6a', true);

      App.shake = 9; App.hitstop = Math.max(App.hitstop, 0.04);
    },
    /* ===== v2.5.4 신규 23번째 직업 고유 스킬(Q) ===== */
    cursed_tailor() {
      /* 싹둑 난도질 — 전방 부채꼴 초고속 4연속 가위질(0.10초 간격 4타, 청·홍 초승달 궤적) + 피격 적 붉은 실 꿰매 2.5초 둔화
         중앙선(|angleDiff| <= 0.34rad) 적중 시 피해 +35% · 치명타 데미지 +50%, 마지막 4타에 중앙을 가르는 거대 백금-진홍 X자 일섬 폭발 */
      const C = (typeof SHEARS_CFG !== 'undefined') ? SHEARS_CFG : { sweetArc: 0.34, sweetMul: 1.35, sweetCritAdd: 0.50, qHits: 4, qInterval: 0.10, qRange: 124, qArc: 1.35 };
      player.shearsQ = { left: C.qHits - 1, t: C.qInterval, idx: 1, aim: aim, dmgV: dmgV, R: C.qRange, ARC: C.qArc };
      shearsQHit(0);
      addText(player.x, player.y - 98, '싹둑 난도질!', '#ff8a92', true);

      App.shake = Math.max(App.shake, 6); App.hitstop = Math.max(App.hitstop, 0.03);
    },
    /* ===== v2.5.6 신규 6직업 고유 스킬(Q) ===== */
    blood_knight() {
      /* 피의 성창 투창 — 전방 목표 지점으로 거대 성창 투척 비행 → 착탄 시 핏빛 충격파 + 창가시 + 3초 사슬 속박 & 출혈 */
      const C = (typeof LANCE_CFG !== 'undefined') ? LANCE_CFG : { dist: 190, fly: 0.26, r: 108 };
      const tx = clamp(player.x + Math.cos(aim) * C.dist, ROOM.F.x1 + 44, ROOM.F.x2 - 44), ty = clamp(player.y + Math.sin(aim) * C.dist, ROOM.F.y1 + 44, ROOM.F.y2 - 40);
      player.lanceQ = { t: C.fly, tx: tx, ty: ty, dmgV: dmgV };
      fx.push({ type: 'q_lance', x: player.x, y: player.y - 26, tx: tx, ty: ty, t: 0, dur: C.fly, col: '#ff3a4a' });
      fx.push({ type: 'rune', x: tx, y: ty, r: C.r * 0.9, t: -C.fly, dur: C.fly + 0.5, col: '#ff3a4a' });
      fx.push({ type: 'ring', x: tx, y: ty, t: -C.fly, dur: C.fly, r0: C.r, r1: C.r * 0.2, col: '#ff3a4a', flat: 1 });
      addText(player.x, player.y - 98, '피의 성창 투창!', '#ff6a6a', true);

      App.shake = Math.max(App.shake, 5); App.hitstop = Math.max(App.hitstop, 0.02);
    },
    horn_halberdier() {
      /* 쌍월 파천참 — 360° 거대 쌍월 회전 베기 후 전방 지면에 거대 초승달 파쇄 폭발(광역 넉백 + 강출혈) */
      const C = (typeof CLEAVE_CFG !== 'undefined') ? CLEAVE_CFG : { spinR: 156, spinMul: 1.05, spinAdd: 8, spinBleed: [3.0, 2.6], spinKb: 90, delay: 0.20, dist: 130, R: 146, arc: 1.25, mul: 1.35, add: 10, bleed: [4.5, 3.4], kb: 300 };
      const pcx = player.x, pcy = player.y - 28, R = C.spinR;
      fx.push({ type: 'shockwave', x: pcx, y: pcy, t: 0, dur: 0.5, r0: 22, r1: R, col: '#ff8a4a', flat: 1 });
      fx.push({ type: 'slash', style: 'moonhalberd', x: pcx, y: pcy, aim: aim, range: R, arc: 6.28, t: 0, dur: 0.36, col: '#ffd6c2', col2: '#7a2a14', r: 3, wtype: 'double_halberd', heavy: true, dir: 1, swingDur: 0.2 });
      fx.push({ type: 'slash', style: 'moonhalberd', x: pcx, y: pcy, aim: aim, range: R * 0.86, arc: 6.28, t: -0.05, dur: 0.34, col: '#ff5a3a', col2: '#5a0a14', r: 3, wtype: 'double_halberd', heavy: true, dir: -1, swingDur: 0.2 });
      sparks(pcx, pcy, 16, '#ffcf6e', null, 1.7, 1.25); dustPuff(pcx, pcy + 26, 5, { power: 1.1, size: 11 });
      let hits = 0;
      for (const e of enemies) {
        if (e.dead) continue;
        const hp = enemyHit(e);
        if (Math.hypot(hp.x - pcx, hp.y - pcy) < R + hp.r) {
          applyBleed(e, C.spinBleed[0], C.spinBleed[1]);
          damageEnemy(e, calcDamage(dmgV * C.spinMul + C.spinAdd), { crit: Math.random() < critChance(), kb: C.spinKb, kbA: Math.atan2(hp.y - pcy, hp.x - pcx), col: '#ffb14a', hit: 'slash', wtype: 'double_halberd' });
          hits++;
        }
      }
      const ex = clamp(pcx + Math.cos(aim) * C.dist, ROOM.F.x1 + 40, ROOM.F.x2 - 40), ey = clamp(player.y + Math.sin(aim) * C.dist + 4, ROOM.F.y1 + 44, ROOM.F.y2 - 36);
      player.cleaveQ = { t: C.delay, ex: ex, ey: ey, aim: aim, dmgV: dmgV };
      fx.push({ type: 'slash', style: 'moonhalberd', x: ex, y: ey, aim: aim, range: C.R, arc: C.arc, t: -C.delay, dur: 0.42, col: '#ffb14a', col2: '#7a2a14', r: 3, wtype: 'double_halberd', heavy: true, dir: 1, swingDur: 0.2 });
      fx.push({ type: 'shockwave', x: ex, y: ey, t: -C.delay, dur: 0.46, r0: 14, r1: C.R, col: '#ffb14a', flat: 1 });
      fx.push({ type: 'ring', x: ex, y: ey, t: -C.delay, dur: 0.4, r0: 10, r1: C.R, col: '#ff7a3a', flat: 1 });
      fx.push({ type: 'explosion', x: ex, y: ey, t: -C.delay, dur: 0.4, r: C.R * 0.82, col: '#ff7a3a' });
      fx.push({ type: 'crack', x: ex, y: ey, r: Math.round(C.R * 0.9), t: -C.delay, dur: 0.85, col: '#ffb14a', seed: (uid * 41) % 1000 });
      addText(player.x, player.y - 98, '쌍월 파천참!', '#ffb14a', true);

      App.shake = Math.max(App.shake, 8); App.hitstop = Math.max(App.hitstop, 0.04);
    },
    blind_iaido() {
      /* 심안 발도 · 납도 — 1.5초 발도 태세(이동·평타·패링 가능 · 발도 표식) → Q 재입력/만료 시 납도 → 참격 일제 폭발 후 쿨 시작 */
      const C = (typeof IAIDO_CFG !== 'undefined') ? IAIDO_CFG : { stance: 1.5 };
      const lv0 = player.level || (save.classes[player.cls] ? save.classes[player.cls].level : 1);
      player.iaidoStance = { t: C.stance, max: C.stance, lv: lv0, dmgV: dmgV, marks: [], list: [], parries: [] };
      fx.push({ type: 'ring', x: player.x, y: player.y - 26, t: 0, dur: 0.36, r0: 10, r1: 84, col: '#ffe6a8', flat: 1 });
      fx.push({ type: 'slash', style: 'katana', x: pc.x, y: pc.y, aim: aim, range: 64, arc: 2.4, t: 0, dur: 0.26, col: '#ffd6c2', col2: '#7a1018', r: 3, wtype: 'parry_katana', heavy: false, dir: 1, swingDur: 0.14 });
      sparks(player.x, player.y - 30, 10, '#fff2c4', null, 1.2, 1.0);
      addText(player.x, player.y - 100, '심안 발도 · 발도 태세 (1.5초)', '#ffe6a8', true);

      App.shake = Math.max(App.shake, 3);
    },
    monster_butcher() {
      /* 광란의 도축 난도질 — 왼손 보조 도축칼 + 오른손 도살도 전방 8연속 초고속 교차 난도질(0.06초 간격) + 광역 출혈 + 처치 시 HP 회복 */
      const C = (typeof BUTCHER_CFG !== 'undefined') ? BUTCHER_CFG : { hits: 8, interval: 0.06, arc: 1.6, heal: 4 };
      player.butcherQ = { left: C.hits - 1, t: C.interval, idx: 1, aim: aim, dmgV: dmgV };
      butcherQHit(0);
      addText(player.x, player.y - 98, '광란의 도축 난도질!', '#ff5a5a', true);

      App.shake = Math.max(App.shake, 5); App.hitstop = Math.max(App.hitstop, 0.025);
    },
    blood_brawler() {
      /* 철혈 연타 · 파쇄권 — 전방 6연속 주먹 잔상 러시 후 마지막 정권 충격파 폭발(강한 넉백 + 1.2초 기절) */
      const C = (typeof BRAWLER_CFG !== 'undefined') ? BRAWLER_CFG : { hits: 6, interval: 0.05 };
      player.brawlerQ = { left: C.hits - 1, t: C.interval, idx: 1, aim: aim, dmgV: dmgV };
      brawlerQHit(0);
      addText(player.x, player.y - 98, '철혈 연타!', '#ff8a5a', true);

      App.shake = Math.max(App.shake, 5); App.hitstop = Math.max(App.hitstop, 0.025);
    },
    mask_duelist() {
      /* 심홍 결투 인장 — 원형 스텝으로 전방/주변 적을 스치며 장미 인장 각인 → 0.4초 뒤 모든 인장 동시 관통 폭발 + 강출혈 */
      const C = (typeof ROSE_CFG !== 'undefined') ? ROSE_CFG : { R: 148, delay: 0.4, step: 46, maxTargets: 12 };
      const pcx = player.x, pcy = player.y - 28;
      const nx = clamp(player.x + Math.cos(aim) * C.step, ROOM.F.x1 + 16, ROOM.F.x2 - 16), ny = clamp(player.y + Math.sin(aim) * C.step, ROOM.F.y1 + 16, ROOM.F.y2 - 16);
      player.x = nx; player.y = ny;
      fx.push({ type: 'slash', style: 'rapier', x: pcx, y: pcy, aim: aim, range: C.R * 0.62, arc: 6.28, t: 0, dur: 0.32, col: '#ff2a4a', col2: '#5a0a14', r: 3, wtype: 'rapier', heavy: false, dir: 1, swingDur: 0.16 });
      fx.push({ type: 'ring', x: pcx, y: pcy, t: 0, dur: 0.36, r0: 12, r1: C.R * 0.62, col: '#ff3a5a', flat: 1 });
      fx.push({ type: 'ring', x: nx, y: ny - 28, t: -0.05, dur: 0.34, r0: 10, r1: C.R * 0.54, col: '#ff8ab0', flat: 1 });
      sparks(pcx, pcy, 12, '#ff8ab0', aim, 1.3, 1.0);
      let marks = 0;
      for (const e of enemies) {
        if (e.dead || marks >= C.maxTargets) continue;
        const hp = enemyHit(e);
        if (Math.hypot(hp.x - pcx, hp.y - pcy) < C.R + hp.r || Math.hypot(hp.x - nx, hp.y - (ny - 28)) < C.R * 0.8 + hp.r) {
          e.roseT = C.delay; e.roseDmg = dmgV;
          fx.push({ type: 'rose', x: hp.x, y: hp.y, r: 24 + hp.r * 0.3, t: 0, dur: C.delay, col: '#ff2a4a' });
          addText(e.x + rand(-6, 6), e.y - e.r - 34, '장미 인장 각인', '#ff8ab0', false);
          marks++;
        }
      }
      addText(player.x, player.y - 98, '심홍 결투 인장' + (marks ? ' · ' + marks + '명 각인' : ''), '#ff6a8a', true);

      App.shake = Math.max(App.shake, 6); App.hitstop = Math.max(App.hitstop, 0.03);
    },
    /* ===== v2.5.7 2차 신규 5직업 고유 스킬(Q) ===== */
    sulfur_pyro() {
      /* 유황 용광로 폭발 — 360° 유황 화염 고리 폭발 + 3초 유황 불장판(0.4초마다 지속 피해·화상·둔화) */
      pyroQCast(aim, dmgV);
    },
    forbidden_scribe() {
      /* 금서 해방 · 심연 촉수 — 거대 금서 환영 + 여러 갈래 심연 촉수 강타·출혈·1.8초 속박 */
      scribeQCast(aim, dmgV);
    },
    citadel_arbalist() {
      /* 공성 철창포 — 거대 공성 철창 직선 관통·강넉백 + 벽/사거리 끝 착탄 시 충격파 파편 광역 폭발 */
      arbalistQCast(aim, dmgV);
    },
    freischutz() {
      /* 일곱 번째 마탄 — 방 안 적들 사이 최대 7번 자동 도탄 연쇄 추적 관통, 7번째 타격은 푸른·진홍 악마 불꽃 광역 폭발 */
      freischutzQCast(aim, dmgV);
    },
    heavy_gunner() {
      /* 과열 탄막 폭풍 — 3초간 회전 총열 풀가동 전방 부채꼴 초고속 황동 탄환·붉은 예광탄 난사 + 시전 중 피해 35% 감소 */
      heavyGunnerStart(aim, dmgV);
    },
    /* ===== v2.5.9 5대 극단 화신 고유 스킬(Q) ===== */
    ruin_avatar() {
      /* 대지 붕괴 · 단죄의 일격 — 전방 지면 내려찍기 → 거대 붉은 용암 균열·바위 파편 광역 초고딜 + 강넉백 */
      ruinAvatarQCast(aim, dmgV);
    },
    gale_avatar() {
      /* 무한 잔영 난무 — 5방향 청록 잔영을 남기며 초고속 왕복 횡단, 범위 내 적 5단 베기 + 출혈 */
      galeAvatarQCast(aim, dmgV);
    },
    immortal_avatar() {
      /* 피의 요새 · 불멸의 포효 — 최대 HP 비례 보호막 + 주변 적 강넉백 + 잃은 HP 비례 피의 가시 충격파 폭발 */
      immortalAvatarQCast(aim, dmgV);
    },
    desire_avatar() {
      /* 욕망의 태엽 슬롯 — 1타 제단 낙하 충격파 + 2타(0.5초 뒤) 3릴 멈춤 판정 후속 폭발 */
      desireAvatarQCast(aim, dmgV);
    },
    mind_avatar() {
      /* 정화의 천벌 — 하늘에서 순백·황금빛 정화 빛기둥·마법진 강림 → 광역 피해·1.5초 기절 + 공포·광기 -15% + 횃불 +35% 회복 */
      mindAvatarQCast(aim, dmgV);
    },
    /* ===== v2.6.2 40번째 신입 직업 고유 스킬(Q) ===== */
    nameless_knight() {
      /* 백전노장의 검무 · 호위 일섬 — 반경 150px 적 투사체 전부 상쇄 → 짧은 파고들기 + 정밀 연참(2~3연속) → 4초간 호위 태세 */
      oathKnightQCast(aim, dmgV);
    },
    /* ===== v2.6.4 41·42번째 신입 직업 고유 스킬(Q) ===== */
    burnt_blacksmith() {
      /* 화덕 불티 강타 — 80px 도약 후 바닥 강타: 반경 140px 붉은 쇳가루 불티 충격파 + 화상 + 1.4초 기절 + 강한 넉백 */
      blacksmithQCast(aim, dmgV);
    },
    clock_keeper() {
      /* 자정의 12연타 — 반경 155px 12틱 시계방향 초고속 물리 연타 + 출혈 (마법 원반·룬 없음) */
      clockKeeperQCast(aim, dmgV);
    },
    /* ===== v2.6.5 43번째 신입 직업 고유 스킬(Q) ===== */
    longbow_archer() {
      /* 성벽의 화살비 — 전방 190px 반경 120px에 붉은·강철 화살 수직 낙하 8틱 다단히트 + 출혈·둔화 (마법 룬 0) */
      longbowQCast(aim, dmgV);
    }
  };
  if (C[player.cls]) C[player.cls]();
  /* v2.5.2 파티 — 내 Q 스킬 발동을 알려 원격 파티원 화면에 같은 직업의 Q 시각 이펙트를 재생 (시각 연출만 — 중복 피해 없음) */
  if (typeof partyOnSkill === 'function') partyOnSkill(player.cls, aim);
  updateHud();
}

/* ---------------- Roll / Swap / Reload ---------------- */
function tryRoll() {
  if (App.mode !== 'run' || App.modal || !player) return;
  if (player.down) return;
  if (player.rollCd > 0 || player.rollT > 0) return;
  let dx = 0, dy = 0;
  const mv = getMoveVec();
  if (mv.x || mv.y) { dx = mv.x; dy = mv.y; } else { dx = Math.cos(player.aim); dy = Math.sin(player.aim); }
  const len = Math.hypot(dx, dy) || 1;
  player.rollDir = { x: dx / len, y: dy / len }; player.rollT = 0.22; player.rollCd = rollCdMax(); player.invuln = Math.max(player.invuln, 0.3); player.skillRoll = false;
  if (hasSynergy('light_gear')) player.buffs.gearBoost = 1.5; // 구르기 직후 1.5초 공속 +25%
  player.ghosts = []; player.ghostAcc = 0; player.rollStart = { x: player.x, y: player.y };
  // 구르기 시작: 낮게 숙여 미끄러지는 묵직한 대쉬 — 옅은 먼지 구름만 절제해서
  const backA = Math.atan2(-dy / len, -dx / len);
  sfx('roll');
  dustPuff(player.x - dx / len * 8, player.y - 2, 2, { ang: backA, power: 0.75, size: 8 });
  /* v2.4.0 시너지 태엽 방패 돌격 — 구르기 충돌 피해 2배(28) + 적중 시 Q 쿨 -0.8초 */
  if (hasRelic('bulwark')) {
    const spring = hasSynergy('spring_charge');
    const hits = aoeDamage(player.x, player.y - 10, 62, spring ? 28 : 14, 90, { col: '#c2282f' });
    if (spring && hits > 0) { player.skillCd = Math.max(0, player.skillCd - 0.8); addText(player.x, player.y - 88, '태엽 돌격 · Q 쿨 -0.8s', '#ffd76b', false); }
  }
}
/* v2.4.0 도굴꾼의 등짐(pack) — 무기 스왑 슬롯 2칸 → 3칸 확장 */
function slotCount() { return hasRelic('pack') ? 3 : 2; }
function swapWeapon(idx) {
  if (App.mode !== 'run' || App.modal || !player) return;
  /* v2.6.2 무명의 노기사 — 전용 무기 고정(교체 불가 · 슬롯 1 고정, 도굴꾼의 등짐을 들어도 교체 불가) */
  if (player.cls === 'nameless_knight') { addText(player.x, player.y - 84, '서약의 강철검 — 교체 불가', '#dfe9f2', false); return; }
  const sc = slotCount();
  if (idx == null) idx = (player.slot + 1) % sc;
  if (idx >= sc) { toast('🎒 도굴꾼의 등짐이 있어야 3번 슬롯을 쓸 수 있다', 'red'); return; }
  if (!player.weapons[idx]) { toast('빈 슬롯이다', 'red'); return; }
  if (idx === player.slot) return;
  /* v2.1 스왑해도 원래 무기의 장전이 계속 진행된다 — player.ammo/reloadT 는 slotState[idx] 를 그대로 가리킨다 */
  player.slot = idx; player.swaps++; player.atkCd = Math.max(player.atkCd, 0.12); player.bowCharge = null;   // v2.6.5 활 차지 중 무기 교체 시 해제
  player.swingT = 0;
  const w = player.weapons[idx];
  refreshHudWeapons(true); updateHud();
  if (typeof syncSynergies === 'function') syncSynergies();   // 장비 조건 시너지 재판정
  addText(player.x, player.y - 80, WTYPES[w.type].ko, RARITY[w.rarity].col, false);
}
function refreshHudWeapons(rerender) { if (typeof updateSlotIcons === 'function') updateSlotIcons(rerender); }
function updateSlotAmmo() { if (typeof updateSlotText === 'function') updateSlotText(); }

/* ---------------- Interact ---------------- */
function nearestInteractable() {
  let best = null, bd = 1e9;
  const px = player.x, py = player.y - 20;
  for (const p of pickups) {
    if (p.kind === 'weapon' && (p.lockT || 0) > 0) continue;   // v2.5.2 교체 드롭 직후 0.4초 줍기 유예
    if (p.kind === 'weapon' || p.kind === 'relic' || p.kind === 'remains') {
      const d = Math.hypot(p.x - px, p.y - py); if (d < 80 && d < bd) { bd = d; best = { kind: p.kind, ref: p }; }
    }
  }
  for (const o of objects) {
    if (o.kind === 'chest' && !o.opened) { const d = Math.hypot(o.x - px, o.y - py); if (d < 86 && d < bd) { bd = d; best = { kind: 'chest', ref: o }; } }
  }
  return best;
}
/* 상호작용 가능한 대상 통합 판정 — 아이템/상자 → 캠프 모닥불·고해소·제단 → 문 */
/* v2.5.2 전투 중 판정 — 방이 클리어되지 않았고 적이 살아 있거나 전투형 방(전투·보스·중간보스·균열)이면 전투 중으로 본다 */
function inCombatNow() {
  if (!run || !run.room || run.room.cleared) return false;
  for (const e of enemies) { if (!e.dead) return true; }
  const ty = run.room.type;
  return ty === 'battle' || ty === 'boss' || ty === 'miniboss' || ty === 'rift';
}
function nearestInteractTarget() {
  if (!run || !player || App.mode !== 'run' || !run.room) return null;
  /* v2.5.0 파티 — 주변에 빈사 상태의 아군이 있으면 최우선 상호작용 대상: E 로 부활 */
  if (isPartyRun() && typeof partyNearestDowned === 'function') {
    const dm = partyNearestDowned();
    if (dm) return { kind: 'revive', ref: dm, label: '쓰러진 아군 부활' };
  }
  /* v2.5.2 — 전투 중(전투 방이 아직 클리어되지 않아 적이 살아 있는 동안)에는 바닥 무기·상자·비전투 오브젝트와의 상호작용을 막는다.
     전투 중 상호작용은 아군 빈사 부활(revive)만 허용 — 터치 공격 버튼이 [상호작용]으로 바뀌어 공격이 끊기지 않는다.
     제단·고해소·보물방처럼 적이 없는 비전투 방(클리어 전이어도 적 없음)은 정상적으로 상호작용 가능. */
  if (typeof inCombatNow === 'function' ? inCombatNow() : !run.room.cleared) return null;
  const it = nearestInteractable();
  if (it) return it;
  const px = player.x, py = player.y - 20;
  let best = null, bd = 1e9;
  for (const o of objects) {
    if (o.kind === 'stairs' || o.kind === 'exit_gate') {
      const d = Math.hypot(o.x - px, o.y - py);
      if (d < 108 && d < bd) { bd = d; best = { kind: o.kind, ref: o, label: o.kind === 'exit_gate' ? '안전 귀환 출구' : (o.mode === 'abyss' ? '5층 진·심연 하강 계단' : '다음 층으로 내려가기') }; }
    }
  }
  if (best) return best;
  for (const o of objects) {
    /* v2.1.3 캠프 모닥불은 자동 휴식 뒤에도 연출·코인 강화 안내용으로 상호작용 유지 (고해소·제단은 1회용) */
    if (o.kind === 'campfire' || ((o.kind === 'confession' || o.kind === 'altar') && !o.used) || (o.kind === 'event' && !o.used)) {
      const d = Math.hypot(o.x - px, o.y - py);
      if (d < (o.kind === 'event' ? 92 : 98)) return { kind: o.kind, ref: o, label: o.kind === 'campfire' ? '캠프 모닥불' : o.kind === 'confession' ? '피의 고해소' : o.kind === 'event' ? '기묘한 이벤트 — ' + ((EVENT_MAP[o.evId] || {}).ko || '?') : '젬 추출 제단' };
    }
  }
  const dr = nearestDoor();
  if (dr) return { kind: 'door', ref: dr, idx: dr.idx, label: (ROOMS[dr.type] ? ROOMS[dr.type].ko : '문') + ' 문' };
  return null;
}
function interact() {
  if (App.mode !== 'run' || App.modal || !player) return;
  if (player.down) return;
  const it = nearestInteractTarget();
  if (!it) return;
  if (it.kind === 'revive') { if (typeof partyStartRevive === 'function') partyStartRevive(it.ref); return; }
  /* v2.5.0 파티 게스트 — 문·계단·귀환 출구는 방장이 확정한다 */
  if (isPartyGuest() && (it.kind === 'door' || it.kind === 'stairs' || it.kind === 'exit_gate')) {
    toast(it.kind === 'door' ? '방장이 문을 선택하면 함께 이동한다' : '방장이 다음 층으로 이동하면 함께 내려간다', 'violet');
    addText(player.x, player.y - 80, it.kind === 'door' ? '방장이 문을 고르는 중…' : '방장의 이동을 기다리는 중…', '#ffe6a8', false);
    return;
  }
  if (it.kind === 'door') { chooseDoor(it.idx); return; }
  if (it.kind === 'campfire') { openCampModal(); return; }
  if (it.kind === 'confession') { openConfessionModal(); return; }
  if (it.kind === 'altar') { openAltarModal(); return; }
  if (it.kind === 'event') { if (typeof openEventModal === 'function') openEventModal(it.ref); return; }
  if (it.kind === 'stairs') {
    if (it.ref && it.ref.mode === 'abyss') openAbyssStairsModal();
    else openStairsModal(it.ref);
    return;
  }
  if (it.kind === 'exit_gate') { openExitGateModal(); return; }
  if (it.kind === 'chest') openChest(it.ref);
  else if (it.kind === 'weapon') openWeaponModal(it.ref);
  else if (it.kind === 'relic') openRelicModal(it.ref);
  else if (it.kind === 'remains') {
    const p = it.ref;
    run.coins += p.coins; addText(player.x, player.y - 80, `+${p.coins} 코인`, '#ffd76b', true);
    if (hasSynergy('dead_gold')) { player.fear = Math.max(0, player.fear - 5); addText(player.x, player.y - 98, '공포 -5', '#cdb6ff', false); }
    save.remains.splice(p.remainIdx, 1); persist();
    removePickup(p); toast('선배의 유해에서 코인을 회수했다', 'gold'); updateHud();
  }
}
function removePickup(p) {
  const i = pickups.indexOf(p); if (i >= 0) pickups.splice(i, 1);
  /* v2.5.2 파티 — 누군가 바닥 무기를 주우면 pickup 이벤트로 모든 파티원 화면에서 같은 dropId 가 사라진다 */
  if (p && p.kind === 'weapon' && p.dropId && typeof partyOnWeaponPickup === 'function') partyOnWeaponPickup(p);
}

/* ---------------- v2.5.2 바닥 무기 드롭(호스트 권위) · 무기 교체 드롭 ---------------- */
function weaponDropWire(w) { return [w.type, w.rarity | 0, w.curse || '']; }
function weaponDropFromWire(a) { return mkWeapon(a[0], a[1] | 0, a[2] || null); }
/* 바닥 무기 생성 — 파티에서는 호스트가 dropId 를 붙여 'drop' 이벤트로 전원에게 같은 무기를 띄운다. 게스트는 호스트 이벤트로만 받는다. */
function spawnFloorWeapon(x, y, w, opts) {
  opts = opts || {};
  if (!w) return null;
  if (isPartyRun() && isPartyGuest()) return null;
  const p = { kind: 'weapon', x: x, y: y, r: 20, weapon: w, seed: opts.seed != null ? opts.seed : rand(0, 9), t: 0, lockT: opts.lockT || 0 };
  if (isPartyRun() && Party.host) p.dropId = (typeof partyNextDropId === 'function') ? partyNextDropId() : ('d' + (++uid));
  pickups.push(p);
  if (p.dropId && typeof partyHostSendDrop === 'function') partyHostSendDrop(p);
  return p;
}
/* v2.5.2 — 무기 교체로 빼낸 기존 무기를 등급·저주 그대로 발밑 옆에 떨어뜨린다 (0.4초 줍기 유예로 즉시 재줍기 방지) */
function dropWeaponAtFeet(w) {
  if (!w || !player || !run || !run.room) return null;
  const dir = (player.faceDir === -1 ? -1 : 1);
  const x = clamp(player.x + dir * 46 + rand(-5, 5), ROOM.F.x1 + 26, ROOM.F.x2 - 26);
  const y = clamp(player.y + rand(-4, 10), ROOM.F.y1 + 18, ROOM.F.y2 - 18);
  if (isPartyRun() && isPartyGuest()) {
    if (typeof partyGuestRequestDrop === 'function') partyGuestRequestDrop(x, y, w, { lockT: 0.4 });
    return null;
  }
  const p = spawnFloorWeapon(x, y, w, { lockT: 0.4 });
  if (p) fx.push({ type: 'ring', x: p.x, y: p.y - 10, t: 0, dur: 0.35, r0: 8, r1: 34, col: RARITY[w.rarity].col });
  return p;
}

function openChest(o) {
  if (o.opened) return;
  o.opened = true;
  sfx('chest');
  const coinAmt = Math.round((16 + run.depth * 4 + rand(0, 16)) * (hasRelic('fang') ? 1.3 : 1) * (1 + player.stats.GREED * 0.08) * (hasSynergy('dead_gold') ? 1.15 : 1));
  dropCoins(o.x, o.y - 10, coinAmt);
  const w = rollWeapon(true);
  spawnFloorWeapon(o.x - 46, o.y - 30, w);
  if (isPartyRun() && isPartyGuest() && typeof partyGuestRequestChest === 'function') partyGuestRequestChest(o);   // v2.5.2 — 게스트가 연 상자는 호스트도 열어 같은 무기를 드롭
  if (Math.random() < 0.45) pickups.push({ kind: 'rune', x: o.x + 44, y: o.y + 10, r: 16, seed: rand(0, 9) });
  if (Math.random() < 0.3) pickups.push({ kind: 'heart', x: o.x + 48, y: o.y - 14, r: 14, seed: rand(0, 9) });
  const rid = rollRelicForDrop();
  if (rid && Math.random() < 0.3) pickups.push({ kind: 'relic', x: o.x, y: o.y - 56, r: 20, id: rid, seed: rand(0, 9) });
  fx.push({ type: 'ring', x: o.x, y: o.y - 20, t: 0, dur: 0.5, r0: 10, r1: 90, col: '#ffd76b' });
  run.room.looted = true;
  toast(`상자 발견: ${wFullName(w)}${w.curse ? ' [' + CURSES[w.curse].ko + ']' : ''}`, 'gold');
}

/* ---------------- Relics ---------------- */
/* v2.4.0 특수 유물 획득 효과 — 찢어진 지도 조각(4갈래 문) · 도굴꾼의 등짐(3슬롯) · 속임수 주사위(리롤) */
function applyRelicAcquire(id) {
  if (!run || !player) return;
  if (id === 'seal') { player.maxHp += HEAL_CFG.sealMaxHp; player.hp += HEAL_CFG.sealHeal; }
  if (id === 'torn_map') {
    run.doorCount = 4;
    if (run.room && run.room.cleared && run.doors && run.doors.length === 3 && run.room.type !== 'boss' && run.room.type !== 'miniboss' && run.depth < run.roomsPerFloor) {
      const pool = (FLOOR_ROOM_POOLS[run.floor] || ROOM_DOOR_POOL).slice();
      const picks = run.doors.map(d => d.type);
      const extra = rollDoorType(pool, picks) || 'battle';
      picks.push(extra);
      const xs = doorXsFor(4);
      run.doors = picks.map((t, i) => ({ type: t, idx: i, x: xs[i], sealed: false }));
      if (typeof paintRoomBg === 'function' && bgCv) paintRoomBg(bgCv, run.floor, run.room.seed, 4);
      if (typeof renderMini === 'function') renderMini();
      toast('🧭 찢어진 지도 조각 — 다음 방 선택지가 4갈래로 늘어났다', 'violet');
    } else {
      toast('🧭 찢어진 지도 조각 — 다음 방부터 선택지가 4갈래가 된다', 'violet');
    }
  }
  if (id === 'pack') {
    refreshHudWeapons(true);
    toast('🎒 도굴꾼의 등짐 — 무기 스왑 슬롯이 3칸으로 확장되었다', 'violet');
  }
  if (id === 'rigged_dice') toast('🎲 속임수 주사위 — 축복 3택·기묘 이벤트를 층당 1회 리롤할 수 있다', 'violet');
}
function onTakeRelic(p) {
  const r = RELIC_MAP[p.id];
  sfx('relic');
  player.relics.push(p.id);
  if (save.codex.indexOf(p.id) < 0) { save.codex.push(p.id); run.newCodex.push(r.ko); toast(`유물 도감 해금: ${r.ko}`, 'violet'); }
  else toast(`유물: ${r.ko}`, 'gold');
  applyRelicAcquire(p.id);
  removePickup(p); persist(); updateHud(); closeModals();
  fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.5, r0: 14, r1: 90, col: '#9a6bff' });
  syncSynergies();
}
function rollRelicForDrop() {
  const owned = player.relics;
  const cand = RELICS.filter(r => owned.indexOf(r.id) < 0).map(r => r.id);
  if (!cand.length) return null;
  const unseen = cand.filter(id => save.codex.indexOf(id) < 0);
  return (unseen.length && Math.random() < 0.6) ? pick(unseen) : pick(cand);
}

/* ---------------- Coin upgrade (in-run) ---------------- */
function coinUpgradeLocked() { return !run || !run.room || aliveEnemies().length > 0 || (!run.room.cleared && run.room.type !== 'camp'); }
function upgCost(lv) { return Math.round(UPG_COST[lv] * (hasRelic('ledger') ? 0.88 : 1)); }
function buyUpgrade(key) {
  if (coinUpgradeLocked()) { toast('COMBAT LOCKED — 전투 중에는 강화할 수 없다', 'red'); return false; }
  const lv = run.upg[key]; if (lv >= UPG_MAX) return false;
  const cost = upgCost(lv);
  if (run.coins < cost) { toast('코인이 부족하다', 'red'); return false; }
  run.coins -= cost; run.upg[key]++;
  if (key === 'VIT') { player.maxHp += 10; player.hp += 10; }
  /* v2.4.0 시너지 혈액 할인 — 15% 확률로 무료 1회 추가 상승 */
  if (hasSynergy('blood_discount') && run.upg[key] < UPG_MAX && Math.random() < 0.15) {
    run.upg[key]++;
    if (key === 'VIT') { player.maxHp += 10; player.hp += 10; }
    toast(`🪙 피의 할인 — ${UPG_KO[key]} 무료 1회 추가 상승! (Lv.${run.upg[key]}/${UPG_MAX})`, 'gold');
    addText(player.x, player.y - 96, '피의 할인 +1', '#ff8a8a', true);
  }
  sfx('coin');
  persist(); updateHud(); return true;
}

/* ---------------- Room clear / doors ---------------- */
function doorXsFor(n) { return (typeof doorXsForCount === 'function') ? doorXsForCount(n) : ((n >= 4 && typeof DOOR_X4 !== 'undefined') ? DOOR_X4 : DOOR_X); }
function rollDoorType(pool, picks) {
  for (let guard = 0; guard < 80; guard++) { const t = pool[Math.floor(Math.random() * pool.length)]; if (picks.indexOf(t) < 0 && ROOMS[t]) return t; }
  return null;
}
function rollDoors() {
  const n = hasRelic('torn_map') ? 4 : 3;
  const pool = (FLOOR_ROOM_POOLS[run.floor] || ROOM_DOOR_POOL).slice();
  const picks = [];
  while (picks.length < n) { const t = rollDoorType(pool, picks); if (!t) break; picks.push(t); }
  if (picks.indexOf('battle') < 0) picks[Math.floor(Math.random() * picks.length)] = 'battle';
  while (picks.length < n) picks.push('battle');
  if (picks.every(p => p === 'battle')) picks[n - 1] = 'treasure';
  if (picks.some(p => !ROOMS[p])) picks = picks.map(p => ROOMS[p] ? p : 'battle');
  const xs = doorXsFor(n);
  return picks.map((t, i) => ({ type: t, idx: i, x: xs[i], sealed: false }));
}
function afterClear() {
  if (!run.room || run.room.cleared) return;
  run.room.cleared = true; run.room.resolved = true; run.roomsCleared++;
  const type = run.room.type;
  /* v2.5.0 파티 게스트 — 문·보상은 호스트가 정한다. 호스트의 'clear' 이벤트를 기다린다 */
  if (isPartyGuest()) { renderMini(); updateHud(); return; }
  if (type === 'rift') {
    const g = Math.floor(rand(8, 16)); grantGems(g, 'rift');
    run.room.gemReward = g;
  }
  if (type === 'battle' && Math.random() < 0.16) {
    const id = rollRelicForDrop();
    if (id) pickups.push({ kind: 'relic', x: ROOM.W / 2, y: RX(360), r: 20, id, seed: rand(0, 9) });
  }
  if (run.depth >= run.roomsPerFloor) {
    run.doors = [{ type: 'boss', idx: 0, x: doorXs3()[1], sealed: false }];
  } else if (run.depth + 1 === minibossDepth()) {
    // v2.2 각 층 절반 지점 — 고정 중간보스 방으로 이어지는 단일 문
    run.doors = [{ type: 'miniboss', idx: 0, x: doorXs3()[1], sealed: false }];
  } else {
    run.doorCount = hasRelic('torn_map') ? 4 : 3;
    run.doors = rollDoors();
  }
  // 문은 자동으로 모달을 띄우지 않는다 — 문 앞으로 다가가면 인월드 안내 패널이 뜬다.
  for (const d of run.doors) fx.push({ type: 'ring', x: d.x, y: RX(96), t: 0, dur: 0.7, r0: 10, r1: RX(96), col: doorColor(d.type), flat: 1 });
  renderMini(); updateHud();
  if (isPartyRun() && run.partyHost && typeof partyHostAnnounceClear === 'function') partyHostAnnounceClear();
}
function doorColor(type) {
  return { battle: '#c6403a', treasure: '#d9ae4a', camp: '#e0913e', confession: '#b150a6', altar: '#5a8fd6', rift: '#9a6bff', boss: '#ff3a30', miniboss: '#ff8a4a' }[type] || '#c6403a';
}
/* 지금 플레이어가 문 앞(근접 거리)에 서 있는지 판정 — 열린 문이 있을 때만 */
function nearestDoor() {
  if (!run || !run.room || !run.room.cleared || !run.doors || !run.doors.length || !player) return null;
  let best = null, bd = 1e9;
  for (const d of run.doors) {
    const dx = player.x - d.x, dy = player.y - RX(172);
    const dist = Math.hypot(dx * 0.85, dy * 1.2);
    if (dist < RX(72) && dist < bd) { bd = dist; best = d; }
  }
  return best;
}
function doorPanelRect(d) {
  const w = 296, h = 116;
  const Z = App.zoom || 1;
  const pw = w * Z;
  const compact = App.compact;
  // top HUD safe zone (left HP plate, right minimap/coin button)
  const safeL = compact ? 292 : 342, safeR = App.W - (compact ? 148 : 212);
  const scrX = (d.x - App.cam.x) * Z + App.W / 2;
  let sx = scrX - pw / 2;
  if (sx + pw > safeR) sx = safeR - pw;
  if (sx < safeL) sx = safeL;
  const wx = (sx - App.W / 2) / Z + App.cam.x;
  return { x: wx, y: 22, w, h };
}
/* 모바일 탭/클릭 판정: 문 영역 또는 인월드 문 안내 패널 */
function doorHitTest(sx, sy) {
  if (!run || !run.room || !run.room.cleared || !run.doors || App.modal) return null;
  const w = screenToWorld(sx, sy);
  for (const d of run.doors) {
    if (Math.abs(w.x - d.x) < RX(58) && w.y > RX(24) && w.y < RX(200)) return d;
  }
  const nd = nearestDoor();
  if (nd) {
    const r = doorPanelRect(nd);
    if (w.x >= r.x && w.x <= r.x + r.w && w.y >= r.y && w.y <= r.y + r.h) return nd;
  }
  return null;
}
function chooseDoor(idx) {
  const d = run.doors && run.doors[idx]; if (!d) return;
  openWarnModal(d);
}
function confirmDoor(idx) {
  /* v2.5.0 파티 — 문 선택은 방장 확정 */
  if (isPartyGuest()) { toast('방장이 문을 선택하면 함께 이동한다', 'violet'); return; }
  const d = run.doors && run.doors[idx]; if (!d) return;
  closeModals(); App.modal = null;
  run.path.push({ floor: run.floor, depth: run.depth, type: run.room.type });
  run.prevSealed = true;
  sfx('door');
  run.depth++;
  if (d.type === 'boss') enterRoom('boss');
  else if (d.type === 'miniboss') enterRoom('miniboss');   // v2.2 층 절반 고정 중간보스 문
  else enterRoom(d.type);
}
function nextFloor() {
  if (isPartyGuest()) return;   // v2.5.0 파티 — 층 이동은 방장이 확정
  closeModals(); App.modal = null;
  run.path.push({ floor: run.floor, depth: 'boss', type: 'boss' });
  run.floor++; run.depth = 1; run.roomsPerFloor = randRoomsForFloor(run.floor);
  enterRoom('battle');
}
/* v2.1 보스 방 클리어 — 바로 다음 층으로 넘기지 않고, 방 안에 아래로 내려가는 돌계단을 연다.
   플레이어가 보상을 다 챙긴 뒤 계단 앞에서 E(상호작용)로 내려간다. mode: 'next' | 'abyss'(4층 선택지) */
function spawnStairs(mode) {
  const ab = mode === 'abyss';
  objects = objects.filter(o => o.kind !== 'stairs' && o.kind !== 'exit_gate');
  run.room.igniteT = 0;   // 벽 등불 점화 시작 (보스 방 소등 → 점화)
  // 점화 불티 + 계단 개방 충격파
  sfx('flame');
  for (const tx of torchXs()) { sparks(tx, RX(74), 12, '#ffb14a', -Math.PI / 2, 1.4, 1.6); fx.push({ type: 'ring', x: tx, y: RX(74), t: 0, dur: 0.6, r0: 6, r1: RX(62), col: '#ffcf7a' }); }
  if (ab) {
    // 4층 [공허의 왕좌] 심연 해금 이후 — [안전 귀환 출구](왼쪽) 와 [5층 진·심연 하강 계단](오른쪽) 2개가 열린다
    objects.push({ kind: 'exit_gate', x: RX(296), y: RX(262), r: 46, opened: true, t: 0 });
    objects.push({ kind: 'stairs', x: RX(664), y: RX(246), r: 46, opened: true, mode: 'abyss', t: 0 });
    fx.push({ type: 'ring', x: RX(296), y: RX(240), t: 0, dur: 0.9, r0: 18, r1: RX(150), col: '#ffe6a8' });
    fx.push({ type: 'ring', x: RX(664), y: RX(246), t: 0, dur: 0.9, r0: 18, r1: RX(160), col: '#c59bff' });
    addText(ROOM.W / 2, RX(196), '안전 귀환 출구와 심연의 계단이 열렸다', '#ffe6a8', true);
    toast('출구와 계단이 열렸다 — 보상을 챙긴 뒤 직접 걸어가 E(상호작용)로 선택하라', 'gold');
  } else {
    objects.push({ kind: 'stairs', x: ROOM.W / 2, y: RX(246), r: 46, opened: true, mode: 'next', t: 0 });
    fx.push({ type: 'ring', x: ROOM.W / 2, y: RX(246), t: 0, dur: 0.9, r0: 18, r1: RX(170), col: '#ffd76b' });
    addText(ROOM.W / 2, RX(200), '아래층으로 내려가는 계단이 열렸다', '#ffe6a8', true);
    toast('벽 등불이 켜지고 계단이 열렸다 — 보상을 챙긴 뒤 계단 앞에서 E(상호작용)로 내려가라', 'gold');
  }
}
/* v2.2 보스의 축복 3택 모달 호출 — 선택을 마치면 then()이 계단을 연다 (계단 열림과 충돌 없음) */
function offerBossBlessing(then) {
  const choices = rollBlessingChoices(3);
  if (!choices.length) {
    /* v2.4.0 3슬롯 모두 Lv.3 풀중첩이면 축복 대신 대체 보상 */
    if (run && run.blessings && run.blessings.length >= BLESS_MAX) {
      const coin = 60, heal = Math.round(player.maxHp * 0.15);
      run.coins += coin; grantGems(1, 'bonus'); healPlayer(heal);
      toast(`축복 3슬롯 모두 최대 중첩 — 대체 보상: 코인 +${coin} · GEM +1 · HP +${heal}`, 'gold');
      addText(player.x, player.y - 100, `대체 보상 +${coin}코인 · +1 GEM · HP +${heal}`, '#ffd76b', true);
      fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.8, r0: 18, r1: 190, col: '#ffd76b' });
      sfx('relic'); persist(); updateHud();
    }
    then(); return;
  }
  if (typeof openBlessingModal === 'function') openBlessingModal(choices, then);
  else then();
}
/* v2.0 4층 보스 첫 처치 이후: [안전 귀환(정산)] 또는 [5층 진·심연 강행] */
function onBossKilled(e) {
  const fl = run.floor; const b = BOSSES[fl];
  grantGems(b.gem + (hasSynergy('dead_gold') ? 1 : 0) + (hasSynergy('grim_collector') ? 2 : 0), 'boss');
  run.room.cleared = true; run.room.resolved = true; run.roomsCleared++;
  // clear remaining adds & boss hazards
  enemies.forEach(x => { if (x !== e && !x.dead) x.dead = true; });
  projectiles = projectiles.filter(p => p.team !== 'e'); telegraphs.length = 0; beams.length = 0; bossRings.length = 0; zones = zones.filter(z => z.type === 'poison' ? false : true);
  traps.length = 0;
  player.buffs.veil = 0;
  const bonus = fightClearBonus(e);   // v2.2 무피격 · 30초 이내 속전 보너스
  // 보스 처치 사실은 축복 선택을 기다리지 않고 즉시 저장 (bestFloor는 선택 후 확정 저장)
  persist();
  if (typeof cloudEvent === 'function') cloudEvent('boss');
  const wasUnlocked = !!save.abyssUnlocked;
  const nextMode = fl === 4 ? 'abyss' : 'next';
  const finish = () => {
    if (fl < 4) {
      save.bestFloor = Math.max(save.bestFloor || 0, fl + 1);
      spawnStairs('next');
    } else if (fl === 4) {
      spawnStairs('abyss');
    } else if (fl < 8) {
      save.bestFloor = Math.max(save.bestFloor || 0, fl + 1);
      spawnStairs('next');
    }
    persist(); renderMini();
    if (typeof cloudEvent === 'function') cloudEvent('boss');   // 보스 처치 즉시 저장
    if (bonus && run.fight && run.fight.result) replayBonusBanner();
  };
  if (fl < 4) {
    run.doors = null;
    offerBossBlessing(finish);
  } else if (fl === 4) {
    // 4층 [공허의 왕좌] — 첫 처치 시 엔딩 우선([진·심연] 영구 해금). 이미 해금된 이후 판부터는 축복 3택 후 선택지
    run.doors = null;
    if (!wasUnlocked) {
      save.abyssUnlocked = true;
      save.bestFloor = Math.max(save.bestFloor || 0, 4); persist(); renderMini();
      if (typeof cloudEvent === 'function') cloudEvent('unlock_abyss');
      run.victory = true;
      run.clearedCause = '동전의 공허왕 처치 · [진·심연] 해금';
      setTimeout(() => openVictoryModal({ abyssUnlocked: true }), 500);
    } else {
      persist(); renderMini();
      offerBossBlessing(finish);
    }
  } else if (fl < 8) {
    run.doors = null;
    offerBossBlessing(finish);
  } else {
    // 8층 [공허의 밑바닥] 최종 보스 — 진 엔딩 우선 (축복 없음)
    run.victory = true; run.clearedCause = '공허의 소멸자 처치 — 진·심연 정복';
    save.bestFloor = Math.max(save.bestFloor || 0, 8); persist();
    if (typeof cloudEvent === 'function') cloudEvent('victory_abyss');
    setTimeout(() => openVictoryModal({ abyss: true }), 700);
  }
}
/* v2.2 축복 선택 뒤 보너스 배너를 다시 띄운다 (모달이 열리며 가려졌을 수 있어서) */
function replayBonusBanner() {
  const r = run && run.fight && run.fight.result;
  if (!r) return;
  const title = (r.nohit && r.speed) ? '무피격 · 속전!' : (r.nohit ? '무피격!' : '속전!');
  const sub = (r.nohit ? 'NO HIT — 단 한 대도 맞지 않았다' : 'SPEED CLEAR — 30초 이내 격파') + ` · +${r.gem} GEM · +${r.coin} 코인`;
  showBanner(title, sub, '#ffd76b');
}
/* v2.2 중간보스 처치 — 미확인 유물 + 고등급(영웅·심연) 무기 확정 드랍 + 코인 + +3~5 GEM + 노히트/속전 보너스 */
function onMinibossKilled(e) {
  run.mbKills++;
  enemies.forEach(x => { if (x !== e && !x.dead) x.dead = true; });
  projectiles = projectiles.filter(p => p.team !== 'e'); telegraphs.length = 0; beams.length = 0; bossRings.length = 0; zones = zones.filter(z => !z.enemy); traps.length = 0;
  const g = Math.floor(rand(MINIBOSS_CFG.gemMin, MINIBOSS_CFG.gemMax + 1));
  grantGems(g, 'miniboss'); run.room.mbGem = g;
  // 확정 드랍: 미확인 유물 1종 + 고등급(영웅/심연) 무기 1정 + 심장 + 추가 코인
  const rid = rollRelicForDrop();
  if (rid) pickups.push({ kind: 'relic', x: e.x - 46, y: e.y + 10, r: 20, id: rid, seed: rand(0, 9) });
  const rar = Math.random() < 0.35 ? 3 : MINIBOSS_CFG.weaponMinRarity;
  const w = mkWeapon(pick(WT_IDS), rar, Math.random() < MINIBOSS_CFG.curseChance ? pick(CURSE_IDS) : null);
  spawnFloorWeapon(e.x + 46, e.y + 10, w);
  pickups.push({ kind: 'heart', x: e.x, y: e.y + 30, r: 14, seed: rand(0, 9) });
  const extraCoins = Math.round(30 + run.floor * 12);
  run.coins += extraCoins;
  run.room.mbDrop = { gem: g, relic: rid || null, weapon: { type: w.type, rarity: w.rarity, curse: w.curse }, coins: extraCoins };
  const bonus = fightClearBonus(e);
  sfx('relic');
  addText(e.x, e.y - e.r - 48, '중간보스 격파!', '#ffd76b', true);
  fx.push({ type: 'ring', x: e.x, y: e.y - 20, t: 0, dur: 0.6, r0: 16, r1: 180, col: '#ff8a4a' });
  showBanner('중간보스 격파', `${e.def.ko} — +${g} GEM · 유물·고등급 무기 확정`, '#ff8a4a');
  persist();
  if (typeof cloudEvent === 'function') cloudEvent('miniboss');
  afterClear();
  if (bonus && run.fight && run.fight.result) replayBonusBanner();
}

/* ---------------- Pickups / objects update ---------------- */
function updatePickups(dt) {
  const pc = { x: player.x, y: player.y - 16 };
  for (let i = pickups.length - 1; i >= 0; i--) {
    const p = pickups[i]; p.t = (p.t || 0) + dt;
    if (p.lockT > 0) p.lockT = Math.max(0, p.lockT - dt);   // v2.5.2 교체 드롭 줍기 유예 타이머
    if (p.kind === 'coin') {
      p.x += p.vx * dt; p.y += p.vy * dt; p.vx *= Math.pow(0.05, dt); p.vy *= Math.pow(0.05, dt);
      const d = Math.hypot(pc.x - p.x, pc.y - p.y);
      if (d < 110) { const s = 420 * dt; p.x += (pc.x - p.x) / (d || 1) * s; p.y += (pc.y - p.y) / (d || 1) * s; }
      if (d < 26) { run.coins += p.val; pickups.splice(i, 1); sfx('coin'); continue; }
    } else if (p.kind === 'heart') {
      const d = Math.hypot(pc.x - p.x, pc.y - p.y);
      if (d < 30) {
        if (player.hp < player.maxHp) { healPlayer(Math.round(player.maxHp * HEAL_CFG.heartPct)); toast('심장 플라스크 — HP 소량 회복', 'red'); }
        else { run.coins += 12; toast('심장 플라스크 → 코인 +12', 'gold'); }
        sfx('potion');
        pickups.splice(i, 1); continue;
      }
    } else if (p.kind === 'rune') {
      /* v2.1 보호막 성물(소모품) — 1개당 보호막 +10 충전, 최대 90 (SHIELD_MAX / SHIELD_CHARGE) */
      const d = Math.hypot(pc.x - p.x, pc.y - p.y);
      if (d < 32) {
        const before = player.rune ? player.rune.hp : 0;
        const after = Math.min(SHIELD_MAX, before + SHIELD_CHARGE);
        player.rune = { hp: after, max: SHIELD_MAX, t: 0 };
        fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.5, r0: 14, r1: 100, col: '#5ad1e8' });
        const full = after >= SHIELD_MAX;
        toast(`보호막 +${after - before} 충전 (${after}/${SHIELD_MAX})${full ? ' — 최대!' : ''}`, 'violet');
        addText(player.x, player.y - 88, `보호막 +${after - before} (${after}/${SHIELD_MAX})`, '#5ad1e8', true);
        sfx('relic');
        pickups.splice(i, 1); continue;
      }
    }
  }
}
function updateObjects(dt) { /* draw-only for now */ }

/* ---------------- Main update ---------------- */
function getMoveVec() {
  let x = 0, y = 0;
  if (App.keys.KeyA || App.keys.ArrowLeft) x -= 1;
  if (App.keys.KeyD || App.keys.ArrowRight) x += 1;
  if (App.keys.KeyW || App.keys.ArrowUp) y -= 1;
  if (App.keys.KeyS || App.keys.ArrowDown) y += 1;
  if (App.joy.active) { x += App.joy.x; y += App.joy.y; }
  const len = Math.hypot(x, y);
  if (len > 1) { x /= len; y /= len; }
  return { x, y };
}

function updateRun(dt) {
  if (!player || App.mode !== 'run') return;
  /* v2.5.0 파티 — 빈사(다운) 타이머 · 부활 채널(상호작용 유지) */
  if (player.down) { if (typeof partyDownTick === 'function') partyDownTick(dt); if (App.mode !== 'run') return; }
  else if (player.reviveT > 0 && typeof partyReviveTick === 'function') partyReviveTick(dt);
  const _down = !!player.down;
  // timers
  const cds = ['atkCd', 'skillCd', 'rollCd', 'invuln', 'swingT', 'hitFlash', 'recoilT'];
  cds.forEach(k => { if (player[k] > 0) player[k] = Math.max(0, player[k] - dt); });
  if (player.madGrace > 0) player.madGrace = Math.max(0, player.madGrace - dt);
  if (player.atkAnim) {
    player.atkAnim.t += dt;
    /* v2.3.0 무기 7계열 타격 순간(impactK) — 계열마다 다른 히트스톱·화면 흔들림·지면 반응(내려찍기/활주/잔발/스냅/굳게 딛기/체중 이동) */
    const _FM = (typeof playerAtkFamily === 'function' && playerAtkFamily(player)) || { impactK: 0.43, hitstop: 0.018, shake: 2.2, step: 'slam' };
    if (!player.atkAnim.impact && player.atkAnim.t / player.atkAnim.dur >= (_FM.impactK || 0.43)) {
      player.atkAnim.impact = true;
      const _ax = Math.cos(player.atkAnim.aim), _ay = Math.sin(player.atkAnim.aim);
      /* v2.3.3 화염방사기(연속 분사)는 발마다 화면 흔들림·히트스톱을 넣지 않는다 — 누적 진동으로 찌그러지지 않게 */
      const _held = player.atkAnim.wtype === 'flamer';
      if (!_held) {
        App.shake = Math.max(App.shake, (_FM.shake || 2.2) * 0.6);
        App.hitstop = Math.max(App.hitstop, _FM.hitstop || 0.018);
      }
      if (_FM.step === 'slam') {
        App.shake = Math.max(App.shake, _FM.shake || 2.2);
        dustPuff(player.x + _ax * 12, player.y + 1, 3, { ang: player.atkAnim.aim + Math.PI, power: 0.85, size: 6.5 });
      } else if (_FM.step === 'skid') {
        dustPuff(player.x + _ax * 10, player.y + 1, 2, { ang: player.atkAnim.aim + Math.PI, power: 0.8, size: 5.5 });
        spawnFootstep(player.faceDir || 1);
      } else if (_FM.step === 'dash') {
        dustPuff(player.x + _ax * 6, player.y + 1, 1, { ang: player.atkAnim.aim + Math.PI, power: 0.55, size: 4.5 });
      } else if (_FM.step === 'whip') {
        dustPuff(player.x + _ax * 16, player.y - 14, 1, { ang: player.atkAnim.aim, power: 0.6, size: 4.2 });
      } else if (_FM.step === 'plant') {
        dustPuff(player.x, player.y + 1, 2, { ang: Math.PI / 2, power: 0.45, size: 5 });
      } else if (_FM.step === 'shift') {
        dustPuff(player.x + _ax * 7, player.y + 1, 1, { ang: player.atkAnim.aim + Math.PI, power: 0.55, size: 4.6 });
      }
    }
    if (player.atkAnim.t >= player.atkAnim.dur) player.atkAnim = null;
  }
  if (player.buffs.panic > 0) { player.buffs.panic = Math.max(0, player.buffs.panic - dt); if (player.buffs.panic <= 0) endFearState('panic'); }
  if (player.buffs.overcome > 0) { player.buffs.overcome = Math.max(0, player.buffs.overcome - dt); if (player.buffs.overcome <= 0) endFearState('overcome'); }
  if (player.buffs.frenzy > 0) { player.buffs.frenzy = Math.max(0, player.buffs.frenzy - dt); if (player.buffs.frenzy <= 0) endMadnessState('frenzy'); }
  if (player.buffs.collapse > 0) { player.buffs.collapse = Math.max(0, player.buffs.collapse - dt); if (player.buffs.collapse <= 0) endMadnessState('collapse'); }
  if (player.buffs.dr > 0) player.buffs.dr = Math.max(0, player.buffs.dr - dt);
  if (player.buffs.dmgUp > 0) player.buffs.dmgUp = Math.max(0, player.buffs.dmgUp - dt);
  if (player.buffs.lightT > 0) player.buffs.lightT = Math.max(0, player.buffs.lightT - dt);
  if (player.buffs.veil > 0) player.buffs.veil = Math.max(0, player.buffs.veil - dt);
  if (player.buffs.gearBoost > 0) player.buffs.gearBoost = Math.max(0, player.buffs.gearBoost - dt);
  /* v2.4.0 신규 타이머 — 과열 태엽 · 광대 원무 · 개틀링 연사 · 응고/나방불/피거머리 쿨 · 거울 방벽 */
  if (player.buffs.overclock > 0) player.buffs.overclock = Math.max(0, player.buffs.overclock - dt);
  if (player.buffs.carnivalT > 0) { player.buffs.carnivalT = Math.max(0, player.buffs.carnivalT - dt); if (player.buffs.carnivalT <= 0) { player.buffs.carnivalCrit = 0; player.buffs.carnivalSpd = 0; } }
  if (player.buffs.gatlingSpin > 0) player.buffs.gatlingSpin = Math.max(0, player.buffs.gatlingSpin - dt);
  if (player.coagCd > 0) player.coagCd = Math.max(0, player.coagCd - dt);
  if (player.mothFlameCd > 0) player.mothFlameCd = Math.max(0, player.mothFlameCd - dt);
  if (player.leechHealCd > 0) player.leechHealCd = Math.max(0, player.leechHealCd - dt);
  if (player.leechWinT > 0) { player.leechWinT = Math.max(0, player.leechWinT - dt); if (player.leechWinT <= 0) player.leechWinHeal = 0; }
  if (player.mirrorWall) {
    const mw = player.mirrorWall; mw.t -= dt; mw.ang = (mw.ang || 0) + dt * 2.8; mw.tick = (mw.tick || 0) + dt;
    if (mw.t > 0 && mw.tick >= 0.35) {
      mw.tick = 0;
      const mcx = player.x, mcy = player.y - 24, md = calcDamage(14 * skillDmgMul(player.level || 1));
      for (const e of enemies) {
        if (e.dead) continue;
        const hp = enemyHit(e), dd = Math.hypot(hp.x - mcx, hp.y - mcy);
        if (dd > 44 && dd < 102 + hp.r) { damageEnemy(e, md, { crit: false, kb: 45, kbA: Math.atan2(hp.y - mcy, hp.x - mcx), col: '#bfeaff' }); sparks(hp.x, hp.y, 3, '#bfeaff', null, 0.8, 0.8); }
      }
    }
    if (mw.t <= 0) player.mirrorWall = null;
  }
  /* v2.2 — 사슬 철벽 쿨 · 전투 시간 · 쌍둥이 칼날 후속타 · 흡혈의 갈증 주기 */
  if (player.blessBarrierCd > 0) player.blessBarrierCd = Math.max(0, player.blessBarrierCd - dt);
  if (run.fight && run.fight.active && run.room && (run.room.type === 'boss' || run.room.type === 'miniboss') && aliveEnemies().some(e => e.boss || e.miniboss)) run.fight.t += dt;
  if (player.echoQ && player.echoQ.length) {
    for (let i = player.echoQ.length - 1; i >= 0; i--) {
      const q = player.echoQ[i]; q.t -= dt;
      if (q.t <= 0) { player.echoQ.splice(i, 1); applyCurseEcho(q); }
    }
  }
  /* v2.5.3 눈알 룬 사슬낫 — 2단 사슬 연장 타격 지연 큐 */
  if (player.chainQ && player.chainQ.length) {
    for (let i = player.chainQ.length - 1; i >= 0; i--) {
      const q = player.chainQ[i]; q.t -= dt;
      if (q.t <= 0) { player.chainQ.splice(i, 1); applyChainStage(q); }
    }
  }
  /* v2.5.4 저주 재단사 Q — 싹둑 난도질 4연속 가위질 지연 큐(0.10초 간격) */
  if (player.shearsQ) {
    const q = player.shearsQ; q.t -= dt; const iv = (typeof SHEARS_CFG !== 'undefined') ? SHEARS_CFG.qInterval : 0.10;
    while (q.t <= 0 && q.left > 0) { const idx = q.idx; q.idx++; q.left--; q.t += iv; shearsQHit(idx); }
    if (q.left <= 0) player.shearsQ = null;
  }
  /* v2.5.6 신규 6직업 Q 타이머/큐 — 발도 태세 · 성창 착탄 · 파천참 폭발 · 도축 난도질 · 철혈 연타/파쇄권 · 결투 인장 폭발 */
  if (player.iaidoStance) { const st = player.iaidoStance; st.t -= dt; if (st.t <= 0) iaidoSheath(); }
  if (player.lanceQ) { const q = player.lanceQ; q.t -= dt; if (q.t <= 0) { player.lanceQ = null; lanceQImpact(q); } }
  if (player.cleaveQ) { const q = player.cleaveQ; q.t -= dt; if (q.t <= 0) { player.cleaveQ = null; cleaveQImpact(q); } }
  if (player.butcherQ) {
    const q = player.butcherQ; q.t -= dt; const iv = (typeof BUTCHER_CFG !== 'undefined') ? BUTCHER_CFG.interval : 0.06;
    while (q.t <= 0 && q.left > 0) { const idx = q.idx; q.idx++; q.left--; q.t += iv; butcherQHit(idx); }
    if (q.left <= 0) player.butcherQ = null;
  }
  if (player.brawlerQ) {
    const q = player.brawlerQ; q.t -= dt; const iv = (typeof BRAWLER_CFG !== 'undefined') ? BRAWLER_CFG.interval : 0.05;
    while (q.t <= 0 && q.left > 0) { const idx = q.idx; q.idx++; q.left--; q.t += iv; brawlerQHit(idx); }
    if (q.left <= 0) { player.brawlerQ = null; brawlerQFinal(q); }
  }
  for (const e of enemies) { if ((e.roseT || 0) > 0) { if (e.dead) { e.roseT = 0; continue; } e.roseT -= dt; if (e.roseT <= 0) roseExplode(e); } }
  /* v2.5.9 5대 극단 화신 Q 타이머 — 질풍 5단 잔영 난무·왕복 횡단 · 욕망 태엽 슬롯 0.5초 뒤 3릴 후속 폭발 */
  if (player.galeQ) {
    const q = player.galeQ; q.t -= dt; const iv = (typeof GALE_Q_CFG !== 'undefined') ? GALE_Q_CFG.interval : 0.055;
    while (q.t <= 0 && q.left > 0) { const idx = q.idx; q.idx++; q.left--; q.t += iv; galeQHit(idx); }
    if (q.left <= 0) player.galeQ = null;
  }
  if (player.galeDash) {
    const gd = player.galeDash; gd.t -= dt; const u = clamp(1 - gd.t / Math.max(0.001, gd.T), 0, 1);
    if (gd.phase === 0) { player.x = lerp(gd.x0, gd.x1, u); player.y = lerp(gd.y0, gd.y1, u); if (gd.t <= 0) { gd.phase = 1; gd.T = gd.backT; gd.t = gd.backT; } }
    else { player.x = lerp(gd.x1, gd.x0, u); player.y = lerp(gd.y1, gd.y0, u); if (gd.t <= 0) player.galeDash = null; }
  }
  if (player.slotQ) { const q = player.slotQ; q.t -= dt; if (q.t <= 0) { player.slotQ = null; desireSlotResolve(q); } }
  /* v2.6.2 무명의 노기사 Q — 정밀 연참 지연 큐 + 호위 태세/호위 경감 타이머 */
  if (player.oathQ) {
    const q = player.oathQ; q.t -= dt; const iv = (typeof OATH_Q_CFG !== 'undefined') ? OATH_Q_CFG.interval : 0.09;
    while (q.t <= 0 && q.left > 0) { const idx = q.idx; q.idx++; q.left--; q.t += iv; oathKnightQHit(idx); }
    if (q.left <= 0) player.oathQ = null;
  }
  /* v2.6.4 성당 시계탑 시계지기 Q — 12틱 시계방향 초고속 연타 지연 큐 */
  if (player.clockQ) {
    const q = player.clockQ; q.t -= dt; const iv = (typeof CLOCK_Q_CFG !== 'undefined') ? CLOCK_Q_CFG.interval : 0.05;
    while (q.t <= 0 && q.left > 0) { const idx = q.idx; q.idx++; q.left--; q.t += iv; clockQHit(idx); }
    if (q.left <= 0) player.clockQ = null;
  }
  /* v2.6.5 탈영한 성벽 궁수 Q — 성벽의 화살비 8틱 다단히트 큐 */
  if (player.arrowRain) {
    const q = player.arrowRain; q.t -= dt; const iv = (typeof LONGBOW_Q_CFG !== 'undefined') ? LONGBOW_Q_CFG.interval : 0.24;
    while (q.t <= 0 && q.left > 0) { const idx = q.idx; q.idx++; q.left--; q.t += iv; arrowRainHit(idx); }
    if (q.left <= 0) player.arrowRain = null;
  }
  if (player.buffs.oathGuard > 0) player.buffs.oathGuard = Math.max(0, player.buffs.oathGuard - dt);
  if (player.buffs.oathWard > 0) player.buffs.oathWard = Math.max(0, player.buffs.oathWard - dt);
  /* v2.5.7 2차 신규 5직업 Q 타이머/큐 — 성채 철창 착탄 · 마탄 연쇄 도탄 · 중갑 탄막 폭풍 + 시전 중 피해 감소 */
  if (player.arbalistQ) { const q = player.arbalistQ; q.t -= dt; if (q.t <= 0) { player.arbalistQ = null; arbalistQImpact(q); } }
  if (player.freischutzQ) {
    const q = player.freischutzQ; q.t -= dt; const iv = (typeof FREISCHUTZ_CFG !== 'undefined') ? FREISCHUTZ_CFG.interval : 0.10;
    while (q.t <= 0 && q.left > 0) { q.t += iv; freischutzQHit(); if (player.freischutzQ !== q) break; }
    if (player.freischutzQ === q && q.left <= 0) player.freischutzQ = null;
  }
  if (player.buffs.gunnerGuard > 0) player.buffs.gunnerGuard = Math.max(0, player.buffs.gunnerGuard - dt);
  if (player.gunnerQ) {
    const q = player.gunnerQ; heavyGunnerTick(q, dt);
    if (q.t <= 0) {
      player.gunnerQ = null;
      addText(player.x, player.y - 100, '과열 탄막 폭풍 종료', '#ffb14a', false);
      embers(player.x + Math.cos(player.aim) * 40, player.y - 30, 8, '#ffb14a', 18); smokePuff(player.x + Math.cos(player.aim) * 34, player.y - 30, 4, '#4a4038', 10);
    } else App.shake = Math.max(App.shake, 1.6);
  }
  if (activeCurse() === 'leech') {
    player.leechT = (player.leechT || 0) + dt;
    if (player.leechT >= 5) { player.leechT = 0; if (player.hp > 1) { player.hp -= 1; addText(player.x, player.y - 80, '-1', '#ff8a80', false); updateHud(); } }
  } else player.leechT = 0;
  if (player.killStreakT > 0) { player.killStreakT -= dt; if (player.killStreakT <= 0) player.killStreak = 0; }
  if (player.rune && player.rune.hp <= 0) player.rune = null;

  // v2.1 보스 방 벽 등불 — 보스 격파 순간 점화(0→1, 약 0.9초) + 계단·출구 등장 연출 나이
  if (run.room && run.room.type === 'boss' && run.room.cleared && (run.room.igniteT || 0) < 1) {
    run.room.igniteT = Math.min(1, (run.room.igniteT || 0) + dt / 0.9);
    if (run.room.igniteT >= 1) run.room.igniteT = 1;
  }
  for (const o of objects) if (o.kind === 'stairs' || o.kind === 'exit_gate') o.t = (o.t || 0) + dt;

  // v2.1 장전 — 슬롯 1·2 각자 독립적으로 진행. 스왑해도 비활성 슬롯의 장전은 백그라운드에서 계속된다 (스왑 캔슬 불가)
  for (let si = 0; si < player.slotState.length; si++) {
    const st = player.slotState[si];
    if (!st || st.reloadT <= 0) continue;
    st.reloadT = Math.max(0, st.reloadT - dt);
    if (st.reloadT <= 0) {
      st.reloadT = 0;
      const w = player.weapons[si];
      st.ammo = w ? wMag(w) : 0;
      if (si === player.slot) updateSlotAmmo();
      else updateSlotText();
    }
  }

  // torch drain & fear decay
  player.torch = Math.max(0, player.torch - torchDrainRate() * dt);
  if (player.torch < 30 && run.room.type !== 'camp') addFear(((30 - player.torch) / 30) * 4.2 * dt * (1 - resist()));
  if (player.torch > 60 && aliveEnemies().length === 0 && player.fear > 0) player.fear = Math.max(0, player.fear - 2.4 * dt);
  if (player.madness > 0 && aliveEnemies().length === 0 && run.room.type !== 'confession') player.madness = Math.max(0, player.madness - 0.35 * dt);

  // movement
  const mv = _down ? { x: 0, y: 0 } : getMoveVec();
  const spd = moveSpeed();
  if (_down) { player.moving = false; } else if (player.rollT > 0) {
    player.rollT -= dt;
    const rs = spd * (player.skillRoll ? 2.9 : 2.5);
    player.x += player.rollDir.x * rs * dt; player.y += player.rollDir.y * rs * dt;
    player.moving = true;
    // 절제된 어두운 잔상 2~3겹만 기록
    player.ghostAcc = (player.ghostAcc || 0) + dt;
    if (player.ghostAcc >= 0.06 && (player.ghosts || []).length < 3) {
      player.ghostAcc = 0;
      player.ghosts.push({ x: player.x, y: player.y, dir: Math.cos(player.aim) >= 0 ? 1 : -1, t: 0 });
    }
    if (player.rollT <= 0) {
      player.rollT = 0;
      // 구르기 착지: 옅은 먼지 구름만
      dustPuff(player.x, player.y - 1, 3, { ang: Math.atan2(player.rollDir.y, player.rollDir.x), power: 0.8, size: 9 });
    }
  } else if (mv.x || mv.y) {
    player.x += mv.x * spd * dt; player.y += mv.y * spd * dt; player.moving = true;
    // 묵직한 보폭 — 먼지는 아주 드물게 옅게
    player.stepT = (player.stepT || 0) + dt * (0.9 + spd / 190);
    if (player.stepT >= 0.46) {
      player.stepT = 0;
      const a = Math.atan2(-mv.y, -mv.x) + (Math.random() < 0.5 ? 0.5 : -0.5);
      dustPuff(player.x, player.y - 1, 1, { ang: a, power: 0.4, size: 4.5 });
    }
  } else { player.moving = false; player.stepT = 0; }
  updatePlayerGait(dt, mv, spd);   // v2.0 묵직한 3박자 걸음(왼발 딛기 → 체중 이동 → 오른발 끌며 내딛기) + 발자국
  updateTraps(dt);
  updateAmbient(dt);
  if (player.ghosts && player.ghosts.length) {
    for (const g of player.ghosts) g.t += dt;
    player.ghosts = player.ghosts.filter(g => g.t < 0.26);
  }
  player.x = clamp(player.x, ROOM.F.x1 + player.r, ROOM.F.x2 - player.r);
  player.y = clamp(player.y, ROOM.F.y1 + 14 + player.r, ROOM.F.y2 - player.r);

  // aim
  let aim = player.aim;
  if (App.touchMode) {
    const ne = nearestEnemy(player.x, player.y - 24, 460);
    if (ne) aim = Math.atan2((ne.y - ne.r * 0.5) - (player.y - 28), ne.x - player.x);
    else if (mv.x || mv.y) aim = Math.atan2(mv.y, mv.x);
  } else {
    const ps = worldToScreen(player.x, player.y - 28);
    aim = Math.atan2(App.mouse.y - ps.y, App.mouse.x - ps.x);
  }
  player.aim = aim;

  // attack — 상호작용 대상 근처에서는 터치 공격 버튼이 [상호작용]으로 바뀌므로 자동 연사되지 않는다
  const nearInteractNow = (typeof nearestInteractTarget === 'function') ? !!nearestInteractTarget() : false;
  const _fireHeld = !!(App.mouse.down || App.keys.KeyF || (App.touchFire && !nearInteractNow));
  const _cw0 = player.weapons ? player.weapons[player.slot] : null;
  /* v2.6.5 성벽의 장궁 — 누르고 있으면 시위를 당겨 차지(최대 0.7초) · 떼는 순간 발사(차지한 만큼 강해짐).
     짧은 탭은 releaseBowCharge 가 k=0 속사로 처리한다. */
  if (_cw0 && _cw0.type === 'wall_longbow') {
    if (!_fireHeld || App.modal || _down) {
      if (player.bowCharge) releaseBowCharge();
    } else if (!player.bowCharge) {
      if (player.atkCd <= 0 && player.reloadT <= 0) player.bowCharge = { t: 0 };
    } else {
      const _mx = (typeof WALL_LONGBOW_CFG !== 'undefined') ? WALL_LONGBOW_CFG.maxT : 0.7;
      player.bowCharge.t = Math.min(_mx, player.bowCharge.t + dt);
    }
  } else {
    if (player.bowCharge) player.bowCharge = null;
    if (_fireHeld && !App.modal && !_down && player.atkCd <= 0 && player.reloadT <= 0) doAttack();
  }

  // stalker spawn logic
  run.stalkerCd -= dt;
  const inCombatRoom = run.room.type === 'battle' || run.room.type === 'rift';
  // 꺼지지 않는 등불 시너지: 추적자 출현 조건(횃불/공포 임계)이 더 낮아져 늦게 온다
  const stT = hasSynergy('dark_lantern') ? 20 : 30, stF = hasSynergy('dark_lantern') ? 68 : 55;
  if (inCombatRoom && run.stalkerCd <= 0 && (player.torch < stT || player.fear >= stF) && !enemies.some(e => e.type === 'stalker' && !e.dead)) {
    const sp = spawnPosAway(300); const s = spawnEnemy('stalker', sp); s.atkCd = 1.5; run.stalkerCd = 17;
    toast('어둠 속에서 추적자가 다가온다…', 'violet');
  }

  updateEnemies(dt);
  if (typeof updateEnemyAnim === 'function') updateEnemyAnim(dt);   // v2.6.0 몹·보스 걷기/공격 모션 위상 갱신
  updateProjectiles(dt);
  updateZones(dt);
  updateMines(dt);
  updateHounds(dt);
  updateSkulls(dt);
  updateTelegraphs(dt);
  updateBeams(dt);
  updateBossRings(dt);
  updatePickups(dt);
  updateFx(dt);
  updateParts(dt);

  /* v2.4.0 시너지 어둠의 나방불 — 공포 감소 발동 시 주변 적에게 화염 폭발(14) + 연소 */
  if (hasSynergy('moth_flame') && player._lastFear != null && player.fear < player._lastFear - 0.5 && (player.mothFlameCd || 0) <= 0) {
    player.mothFlameCd = 1.2;
    const MR = 116;
    fx.push({ type: 'ring', x: player.x, y: player.y - 24, t: 0, dur: 0.42, r0: 14, r1: MR, col: '#ff8a3a', flat: 1 });
    fx.push({ type: 'explosion', x: player.x, y: player.y - 24, t: 0, dur: 0.3, r: MR * 0.7, col: '#ff8a3a' });
    embers(player.x, player.y - 24, 10, '#ff9a2e', 36);
    for (const e of enemies) {
      if (e.dead) continue;
      const hp = enemyHit(e);
      if (Math.hypot(hp.x - player.x, hp.y - (player.y - 24)) < MR + hp.r) { damageEnemy(e, calcDamage(14), { crit: false, kb: 40, col: '#ff8a3a' }); applyBurn(e, 3, 2.6); }
    }
    addText(player.x, player.y - 96, '나방불 폭발!', '#ffb06a', true);
  }
  player._lastFear = player.fear;

  // cleanup dead enemies (keep boss for summary handled at kill)
  enemies = enemies.filter(e => !e.dead);
  App.shake = Math.max(0, App.shake - dt * 30);

  // camera
  App.zoom = clamp(Math.min(App.W / 760, App.H / 600), App.compact ? 0.82 : 0.66, 1.18);
  const vw = App.W / App.zoom, vh = App.H / App.zoom;
  let tx = player.x, ty = player.y - 26;
  if (vw >= ROOM.W) tx = ROOM.W / 2; else tx = clamp(tx, vw / 2, ROOM.W - vw / 2);
  if (vh >= ROOM.H) ty = ROOM.H / 2; else ty = clamp(ty, vh / 2, ROOM.H - vh / 2);
  App.camT.x = tx; App.camT.y = ty;
  const k = 1 - Math.exp(-9 * dt);
  App.cam.x = lerp(App.cam.x, App.camT.x, k); App.cam.y = lerp(App.cam.y, App.camT.y, k);

  // delayed victory modal etc handled by timeouts
}

/* v2.0 묵직한 3박자 보행(왼발 딛기 → 체중 이동 → 오른발 끌며 내딛기) + 발자국/발소리 */
function updatePlayerGait(dt, mv, spd) {
  const g = player.gait;
  if (player.rollT > 0) { g.phase = 0; g.beat = 0; g.lastBeat = -1; g.moving = false; g.liftL = g.liftR = g.strideL = g.strideR = g.bob = g.sway = 0; return; }
  const moving = !!(mv.x || mv.y);
  if (!moving) { g.phase = 0; g.beat = 0; g.lastBeat = -1; g.moving = false; g.liftL = g.liftR = g.strideL = g.strideR = g.bob = g.sway = 0; return; }
  g.moving = true;
  if (mv.x) player.faceDir = mv.x >= 0 ? 1 : -1;
  // v2.1 걷기 톤다운 — 기본 속도에서 1사이클 ≈ 1.08초. 낮고 절제된 보폭 + 미세한 상체 흔들림(경박함 제거)
  g.phase += dt * (spd / 150) / 1.08;
  if (g.phase >= 1) g.phase -= Math.floor(g.phase);
  const beat = Math.min(2, Math.floor(g.phase * 3));
  let liftL = 0, liftR = 0, strideL = 0, strideR = 0, bob = 0, sway = 0;
  if (g.phase < 1 / 3) {
    const k = g.phase * 3;
    liftL = Math.sin(k * Math.PI) * 2.1; strideL = lerp(-0.55, 0.55, k); strideR = lerp(0.55, -0.3, k);
    bob = lerp(-1.4, 0.3, k); sway = lerp(-0.9, 0.15, k);
  } else if (g.phase < 2 / 3) {
    const k = (g.phase - 1 / 3) * 3;
    liftL = 0; liftR = 0; strideL = lerp(0.55, 0.3, k); strideR = lerp(-0.3, 0.08, k);
    bob = lerp(0.3, 2.0, k); sway = lerp(0.15, 0.0, k);
  } else {
    const k = (g.phase - 2 / 3) * 3;
    liftR = Math.sin(k * Math.PI) * 1.7; strideL = lerp(0.3, -0.55, k); strideR = lerp(0.08, 0.55, k);
    bob = lerp(2.0, -1.4, k); sway = lerp(0.0, -0.9, k);
  }
  g.beat = beat; g.liftL = liftL; g.liftR = liftR; g.strideL = strideL; g.strideR = strideR; g.bob = bob; g.sway = sway;
  if (beat !== g.lastBeat) {
    g.lastBeat = beat;
    if (beat === 0) { g.stepCount++; spawnFootstep(-1); App.shake = Math.max(App.shake, 0.4); }
    else if (beat === 2) { g.stepCount++; spawnFootstep(1); App.shake = Math.max(App.shake, 0.4); }
  }
}
function spawnFootstep(side) {
  const amb = FLOOR_AMB[run.floor] || FLOOR_AMB[1];
  const dir = player.faceDir || 1;
  const fx0 = player.x + dir * (side * 7 + (Math.random() - 0.5) * 3), fy = player.y + 1;
  // 바닥 발자국 자국 — 층별 먼지·물결·핏자국·재·공허 자국
  fx.push({ type: 'footprint', x: fx0, y: fy, side, col: amb.foot, floor: run.floor, t: 0, dur: 2.8, rot: (Math.random() - 0.5) * 0.35 });
  const fl = run.floor;
  if (fl === 5 || fl === 2) spawnParticle({ x: fx0, y: fy, vx: 0, vy: 0, g: 0, dur: 0.75, size: fl === 5 ? 18 : 14, col: amb.col, col2: amb.col2, kind: 'ripple', drag: 0 });
  if (fl === 3 || fl === 6) bloodBurst(fx0, fy - 2, 2, Math.PI / 2, '#8c0e16', 0.45);
  dustPuff(fx0, fy - 1, 1, { ang: Math.PI + side * 0.5, power: 0.5, size: 4.6,
    col: fl === 5 ? '#4a8088' : (fl === 6 ? '#7a1a18' : (fl === 8 ? '#3a2a5a' : (fl === 3 ? '#6a1a1a' : (fl === 2 ? '#4a6a3a' : '#6e625a')))), col2: amb.col2 });
}
/* v2.0 층별 환경 함정 — 주기(잠김 → 예고 → 발동)마다 예고 후 범위 내 플레이어 타격 */
function updateTraps(dt) {
  if (!traps.length || !player) return;
  for (const tr of traps) {
    tr.t = (tr.t + dt) % tr.cycle;
    const warnStart = tr.cycle - tr.warn - tr.activeDur;
    if (tr.t < warnStart) { tr.state = 'idle'; tr.k = 0; tr.hitDone = false; }
    else if (tr.t < warnStart + tr.warn) {
      tr.state = 'warn'; tr.k = (tr.t - warnStart) / tr.warn; tr.hitDone = false;
      if (tr.pull) { const dx = tr.x - player.x, dy = tr.y - (player.y - 10), d = Math.hypot(dx, dy) || 1; if (d < tr.r * 2.4 && d > 8) { player.x += dx / d * tr.pull * 0.4 * dt; player.y += dy / d * tr.pull * 0.4 * dt; } }
    } else {
      tr.state = 'active'; tr.k = clamp((tr.t - warnStart - tr.warn) / tr.activeDur, 0, 1);
      if (tr.pull) { const dx = tr.x - player.x, dy = tr.y - (player.y - 10), d = Math.hypot(dx, dy) || 1; if (d < tr.r * 2.2 && d > 8) { player.x += dx / d * tr.pull * dt; player.y += dy / d * tr.pull * dt; } }
      if (!tr.hitDone) {
        const d = Math.hypot(tr.x - player.x, tr.y - (player.y - 10));
        if (d < tr.r + player.r * 0.5 && player.rollT <= 0 && player.invuln <= 0 && !player.god) {
          tr.hitDone = true;
          addText(tr.x, tr.y - tr.r - 10, tr.ko + '!', tr.col, false);
          sfx('hit'); App.shake = Math.max(App.shake, 4);
          if (tr.fear) addFear(tr.fear * (1 - resist()));
          hurtPlayer(tr.dmg, tr.ko);
        }
      }
    }
  }
}
/* v2.0 층별 앰비언트 파티클 — 2층 독안개, 3층 핏빛 재, 5층 물방울·물결, 7층 불티, 8층 공허 안개 등 */
function updateAmbient(dt) {
  const amb = FLOOR_AMB[run.floor]; if (!amb) return;
  App.ambT = (App.ambT || 0) + dt;
  if (App.ambT < amb.rate) return;
  App.ambT = 0;
  const x = rand(ROOM.F.x1 + 24, ROOM.F.x2 - 24), y = rand(ROOM.F.y1 + 50, ROOM.F.y2 - 30);
  if (amb.kind === 'fog') spawnParticle({ x, y: rand(ROOM.F.y1 + 70, ROOM.F.y2 - 40), vx: rand(-14, 14), vy: rand(-9, -2), g: 0, dur: rand(2.4, 4.2), size: rand(24, 40), col: amb.col, col2: amb.col2, kind: 'smoke', drag: 0.4 });
  else if (amb.kind === 'ash') spawnParticle({ x, y: rand(ROOM.F.y1 + 40, ROOM.F.y2 - 40), vx: rand(-10, 10), vy: rand(10, 28), g: 2, dur: rand(1.8, 3.2), size: rand(1.6, 3.2), col: amb.col, col2: amb.col2, kind: 'ash', drag: 0.3 });
  else if (amb.kind === 'ember') spawnParticle({ x, y: rand(ROOM.F.y1 + 90, ROOM.F.y2 - 20), vx: rand(-12, 12), vy: rand(-32, -14), g: -10, dur: rand(1.2, 2.2), size: rand(1.5, 2.6), col: amb.col, col2: amb.col2, kind: 'ember', drag: 0.5 });
  else if (amb.kind === 'dust') spawnParticle({ x, y: rand(ROOM.F.y1 + 80, ROOM.F.y2 - 20), vx: rand(-8, 8), vy: rand(-7, 5), g: 0, dur: rand(2.0, 3.4), size: rand(1.4, 2.6), col: amb.col, col2: amb.col2, kind: 'mote', drag: 0.2 });
  else if (amb.kind === 'water') spawnParticle({ x, y: rand(ROOM.F.y1 + 90, ROOM.F.y2 - 20), vx: 0, vy: rand(-4, -1), g: 0, dur: rand(0.9, 1.5), size: rand(7, 13), col: amb.col, col2: amb.col2, kind: 'ripple', drag: 0 });
  else if (amb.kind === 'void') spawnParticle({ x, y: rand(ROOM.F.y1 + 90, ROOM.F.y2 - 20), vx: rand(-6, 6), vy: rand(-16, -5), g: -6, dur: rand(1.6, 2.8), size: rand(10, 18), col: amb.col, col2: amb.col2, kind: 'smoke', drag: 0.5 });
}

function updateEnemies(dt) {
  /* v2.5.0 파티 게스트 — 몹 AI는 호스트가 주도, 게스트는 스냅샷 보간만 */
  if (isPartyGuest() && typeof partyGuestUpdateEnemies === 'function') { partyGuestUpdateEnemies(dt); return; }
  const pc = { x: player.x, y: player.y - 24 };
  for (const e of enemies) {
    if (e.dead) continue;
    if (e.hitFlash > 0) e.hitFlash -= dt;
    if (e.spawnT > 0) { e.spawnT -= dt; }
    if (e.slow > 0) e.slow -= dt;
    if (e.confuse > 0) e.confuse -= dt;
    if (e.root > 0) e.root -= dt;
    if (e.stun > 0) e.stun -= dt;   // v2.5.3 철제 유성추 기절 — 기절 중에는 이동·공격 모두 멈춘다
    if (e.weak > 0) e.weak -= dt;
    if (e.marked > 0) e.marked -= dt;
    if (e.revealed > 0) e.revealed -= dt;
    if (e.poisonT > 0) { e.poisonT -= dt; e.poisonAcc = (e.poisonAcc || 0) + dt; if (e.poisonAcc >= 0.5) { e.poisonAcc = 0; damageEnemy(e, e.poison * (hasSynergy('blood_rite') ? 1.35 : 1), { crit: false, col: '#9be27a', dotCol: '#9be27a', fromDot: true }); if (e.dead) continue; } }
    /* v2.4.0 출혈(bleed) 도트 — 0.5초마다 붉은 피해 틱 · 굳은 피의 병(+35%) · 피의 성배 의식(+35%) */
    if (e.bleedT > 0) {
      e.bleedT -= dt; e.bleedAcc = (e.bleedAcc || 0) + dt;
      if (e.bleedAcc >= ((typeof BLEED_DOT !== 'undefined') ? BLEED_DOT.tick : 0.5)) {
        e.bleedAcc = 0;
        let bd = e.bleed || 0;
        if (hasRelic('clotted_vial')) bd *= 1.35;
        if (hasSynergy('blood_rite')) bd *= 1.35;
        if (bd > 0) { damageEnemy(e, bd, { crit: false, col: '#ff4a5a', dotCol: '#ff7a86', hit: 'slash', fromDot: true }); bloodBurst(e.x, e.y - e.r * 0.6, 2, null, '#c2282f', 0.45); if (e.dead) continue; }
      }
      if (e.bleedT <= 0) { e.bleedT = 0; e.bleed = 0; e.bleedAcc = 0; }
    }
    /* v2.4.0 피거머리(부착) 도트 — 0.5초마다 지속 피해 + 무기 흡혈(내부 쿨 1.0s · 8초 창당 최대 4HP) */
    if (e.leeches && e.leeches.length) {
      for (let li = e.leeches.length - 1; li >= 0; li--) {
        const l = e.leeches[li]; l.t -= dt; l.acc = (l.acc || 0) + dt;
        if (l.acc >= 0.5) { l.acc = 0; damageEnemy(e, l.dmg || 2, { crit: false, col: '#e04a5a', dotCol: '#ff7a86', hit: 'pierce', fromDot: true }); leechHeal('weapon'); if (e.dead) break; }
        if (l.t <= 0) e.leeches.splice(li, 1);
      }
      if (e.dead) continue;
    }
    /* v2.3.3 연소(burn) 도트 — 0.5초마다 불길 틱 피해 + 불티 이펙트 (보스 단발 7% 상한은 damageEnemy 가 그대로 적용) */
    if (e.burnT > 0) {
      e.burnT -= dt; e.burnAcc = (e.burnAcc || 0) + dt;
      e.burnFx = (e.burnFx || 0) + dt;
      if (e.burnFx >= 0.11) { e.burnFx = 0; embers(e.x + rand(-e.r * 0.55, e.r * 0.55), e.y - e.r * 0.7 - rand(0, e.r * 0.7), 1, '#ff9a2e', 14); }
      if (e.burnAcc >= (BURN_DOT.tick || 0.5)) {
        e.burnAcc = 0;
        damageEnemy(e, e.burn || BURN_DOT.dps, { crit: false, col: BURN_DOT.col, dotCol: BURN_DOT.col, hit: 'flame', fromDot: true });
        /* v2.4.0 시너지 유황 지옥불 — 연소+독 겹친 적 매 틱 폭발(8) */
        if (hasSynergy('brimstone_hell') && (e.poisonT || 0) > 0 && !e.dead) {
          fx.push({ type: 'explosion', x: e.x, y: e.y - e.r * 0.5, t: 0, dur: 0.24, r: 46, col: '#ff8a3a' });
          embers(e.x, e.y - e.r * 0.5, 5, '#ff9a2e', 26);
          damageEnemy(e, 8, { crit: false, col: '#ff8a3a', dotCol: '#ff9a2e', hit: 'flame', fromSyn: true, fromDot: true });
        }
        if (e.dead) continue;
      }
      if (e.burnT <= 0) { e.burnT = 0; e.burn = 0; e.burnAcc = 0; }
    }
    // knockback — 보스는 넉백 속도를 항상 0으로 고정해 어떤 경로로도 밀리지 않는다
    if (e.boss) { e.kbx = 0; e.kby = 0; }
    else { e.x += e.kbx * dt; e.y += e.kby * dt; e.kbx *= Math.pow(0.002, dt); e.kby *= Math.pow(0.002, dt); }
    e.x = clamp(e.x, ROOM.F.x1 + e.r, ROOM.F.x2 - e.r);
    e.y = clamp(e.y, ROOM.F.y1 + e.r + 10, ROOM.F.y2 - e.r);
    /* v2.5.0 파티 호스트 — 가장 가까운 파티원(원격 포함)을 노린다 */
    const _tg = (isPartyRun() && typeof partyPickEnemyTarget === 'function') ? partyPickEnemyTarget(e) : null;
    const _hurt = (d, src) => { if (_tg) partyHitRemote(_tg.id, d, src); else hurtPlayer(d, src); };
    const dx = (_tg ? _tg.x : pc.x) - e.x, dy = (_tg ? _tg.y - 24 : pc.y) - (e.y - e.r * 0.8), dist = Math.hypot(dx, dy) || 1;
    const ang = Math.atan2(dy, dx);
    e.face = dx >= 0 ? 1 : -1;
    const spd = e.spd * (e.slow > 0 ? 0.55 : 1) * (e.root > 0 ? 0 : 1) * (e.chargeT > 0 ? 4.2 : 1);
    let moving = false;
    const def = e.def;

    /* v2.5.3 기절(stun) — 보스 제외, 기절 중인 적은 이동도 공격도 하지 못한다 */
    if (e.stun > 0 && !e.boss) { e.moving = false; continue; }
    if (e.type === 'boss_chain') { updateBossChain(e, dt, dx, dy, dist, ang, spd); continue; }
    if (e.type === 'boss_flesh') { updateBossFlesh(e, dt, dx, dy, dist, ang, spd); continue; }
    if (e.type === 'boss_eye') { updateBossEye(e, dt, dx, dy, dist, ang, spd); continue; }
    if (e.type === 'boss_void') { updateBossVoid(e, dt, dx, dy, dist, ang, spd); continue; }
    /* v2.0 [진·심연] 보스 5~8층 */
    if (e.type === 'boss_drowned') { updateBossDrowned(e, dt, dx, dy, dist, ang, spd); continue; }
    if (e.type === 'boss_choir') { updateBossChoir(e, dt, dx, dy, dist, ang, spd); continue; }
    if (e.type === 'boss_seraph') { updateBossSeraph(e, dt, dx, dy, dist, ang, spd); continue; }
    if (e.type === 'boss_unmaker') { updateBossUnmaker(e, dt, dx, dy, dist, ang, spd); continue; }
    /* v2.2 중간보스 16종 전용 패턴 */
    if (e.miniboss) { updateMiniboss(e, dt, dx, dy, dist, ang, spd); continue; }

    // v1.3 저주받은 엘리트 특수 패턴 — 저주 돌진 / 5갈래 저주 탄막
    if (e.cursed && e.spawnT <= 0) {
      if (e.fanT > 0) {
        e.fanT -= dt;
        if (e.fanT <= 0) {
          const n = 5, ba = Math.atan2(dy, dx);
          for (let i = 0; i < n; i++) shootEnemy(e, ba + (i - (n - 1) / 2) * 0.17, 238, Math.round(e.dmg * 0.62 * 10) / 10, 'ebolt');
          sfx('cast');
        }
      }
      if (e.chargeT <= 0 && e.fanT <= 0) {
        e.specialT -= dt;
        if (e.specialT <= 0 && dist < 430) {
          if (e.cursedKind === 'dash') {
            e.chargeDir = { x: dx / dist, y: dy / dist }; e.chargeT = 0.42; e.specialT = rand(3.8, 5.4);
            fx.push({ type: 'ring', x: e.x, y: e.y - e.r * 0.5, t: 0, dur: 0.34, r0: e.r * 0.5, r1: e.r * 2.4, col: '#ff3a6a' });
            addText(e.x, e.y - enemySprH(e) - 24, '저주 돌진!', '#ff6a8a', false);
            sfx('elite');
          } else {
            e.fanT = 0.42; e.specialT = rand(3.2, 4.6);
            fx.push({ type: 'ring', x: e.x, y: e.y - e.r * 0.5, t: 0, dur: 0.34, r0: e.r * 0.5, r1: e.r * 2.4, col: '#c030ff' });
            addText(e.x, e.y - enemySprH(e) - 24, '저주 탄막!', '#c59bff', false);
            sfx('elite');
          }
        }
      }
    }

    if (e.chargeT > 0) {
      e.chargeT -= dt; e.x += e.chargeDir.x * spd * dt; e.y += e.chargeDir.y * spd * dt; moving = true;
      if (dist < e.r + (_tg ? _tg.r : player.r) + 8) { _hurt(e.dmg, e); e.chargeT = 0; }
    } else if (e.type === 'stalker') {
      if (dist > 44) { e.x += (dx / dist) * spd * dt; e.y += (dy / dist) * spd * dt; moving = true; }
      if (dist < 78) { addFear(11 * dt * (1 - resist())); }
      if (e.atkAnim > 0) { e.atkAnim -= dt; if (e.atkAnim <= 0 && dist < def.reach + 20) _hurt(e.dmg, e); }
      else if (dist < def.reach && e.atkCd <= 0) { e.atkAnim = def.windup; e.atkCd = def.atkCd; }
      e.atkCd -= dt;
    } else if (def.kind === 'ranged') {
      // kite
      let vx = 0, vy = 0;
      if (dist < 150) { vx = -dx / dist; vy = -dy / dist; }
      else if (dist > 290) { vx = dx / dist; vy = dy / dist; }
      else { vx = -dy / dist * 0.5 * Math.sin(e.seed + App.time * .4); vy = dx / dist * 0.5 * Math.sin(e.seed + App.time * .4); }
      e.x += vx * spd * dt; e.y += vy * spd * dt; moving = !!(vx || vy);
      if (e.atkAnim > 0) {
        e.atkAnim -= dt;
        if (e.atkAnim <= 0) {
          const fa = (e.confuse > 0) ? rand(0, TAU) : Math.atan2(dy, dx), fan = def.fan || ((e.type === 'cultist' && run.floor >= 2) ? 3 : 1), pj = def.proj || 'ebolt';
          for (let fi = 0; fi < fan; fi++) shootEnemy(e, fa + (fi - (fan - 1) / 2) * 0.17, def.bspd, e.dmg, pj);
        }
      } else if (e.atkCd <= 0 && dist < 460 && !(e.fanT > 0)) { e.atkAnim = def.windup; e.atkCd = def.atkCd; }
      e.atkCd -= dt;
    } else {
      // melee chase
      if (e.confuse > 0) {
        const ca = (e.seed || 0) + App.time * 2.2, sp = spd * 0.55;
        e.x += Math.cos(ca) * sp * dt; e.y += Math.sin(ca) * sp * dt; moving = true;
      } else if (dist > def.reach * 0.85) {
        const sp = spd * (e.type === 'ghoul' && dist < 220 ? 1.25 : 1);
        e.x += (dx / dist) * sp * dt; e.y += (dy / dist) * sp * dt; moving = true;
      }
      if (e.atkAnim > 0) {
        e.atkAnim -= dt;
        if (e.atkAnim <= 0) { if (dist < def.reach + 16) _hurt(e.dmg, e); }
      } else if (e.atkCd <= 0 && dist < def.reach + 6) { e.atkAnim = def.windup; e.atkCd = def.atkCd; }
      e.atkCd -= dt;
    }
    e.moving = moving;
    // separation from other enemies & player
    for (const o of enemies) {
      if (o === e || o.dead) continue;
      const ox = e.x - o.x, oy = e.y - o.y, od = Math.hypot(ox, oy) || 1, min = e.r + o.r;
      if (od < min) { const push = (min - od) * 0.5; e.x += ox / od * push; e.y += oy / od * push; }
    }
    if (dist < e.r + player.r - 4) { e.x -= dx / dist * (e.r + player.r - dist) * 0.5; e.y -= dy / dist * (e.r + player.r - dist) * 0.5; }
  }
}

/* ---------------- v2.3.4 1~8층 전 보스 2페이즈 각성 ----------------
   체력 30% 이하(hp <= maxHp * 0.30) 진입 시 1회: e.p2 = true · 각성 파동(보스 컨셉 색) · 경고 문구 · 즉시 가속.
   이후 각 보스 AI 는 e.p2 일 때 패턴 주기 ×0.82 · 공격 쿨다운 ×0.78 · 탄막/돌진/장판 밀도 강화를 적용한다. */
function bossP2Cols(type) {
  const C = (typeof BOSS_P2 !== 'undefined' && BOSS_P2.cols && BOSS_P2.cols[type]) || ['#ff3a3a', '#c2282f', '#ff7a5a'];
  return C;
}
function checkBossP2(e) {
  if (!e || !e.boss || e.p2 || e.dead) return false;
  const P = (typeof BOSS_P2 !== 'undefined') ? BOSS_P2 : { hpFrac: 0.30, cdMul: 0.78, patternMul: 0.82, msg: '⚠️ {ko} 2페이즈 각성!' };
  if (e.hp <= 0 || e.hp > e.maxHp * P.hpFrac) return false;
  e.p2 = true; e.p2T = 0; e.p2Flash = 1.0;
  const C = bossP2Cols(e.type);
  const msg = (P.msg || '⚠️ {ko} 2페이즈 각성!').replace('{ko}', e.def.ko);
  e.p2Msg = msg;
  toast(msg, 'red');
  addText(e.x, e.y - enemySprH(e) - 30, msg, C[0], true);
  /* 각성 파동 — 보스 컨셉 색의 물결 고리 + 충격파 + 바닥 룬 + 불티·연기 */
  fx.push({ type: 'ring', x: e.x, y: e.y - 16, t: 0, dur: 0.80, r0: 26, r1: 190, col: C[0], flat: 1 });
  fx.push({ type: 'shockwave', x: e.x, y: e.y - 10, t: 0, dur: 0.95, r0: 20, r1: 260, col: C[1], flat: 1 });
  fx.push({ type: 'ring', x: e.x, y: e.y - 16, t: 0, dur: 0.62, r0: 18, r1: 122, col: C[2], tint: true, flat: 1 });
  fx.push({ type: 'rune', x: e.x, y: e.y - 4, r: 152, t: 0, dur: 1.10, col: C[0] });
  sparks(e.x, e.y - 30, 26, C[0], null, 0, 1.5);
  smokePuff(e.x, e.y - 30, 8, C[1], 24);
  App.shake = Math.max(App.shake, 5); App.hitstop = Math.max(App.hitstop, 0.05);
  sfx('elite');
  /* 즉시 가속 — 다음 패턴을 곧바로 예약하고 공격 쿨다운을 단축 */
  e.patternT = Math.min(e.patternT != null ? e.patternT : 0.4, 0.35);
  e.atkCd = Math.min(e.atkCd || 0, (e.def.atkCd || 1) * P.cdMul);
  return true;
}
function bossP2Mul(e) { return e && e.p2 && typeof BOSS_P2 !== 'undefined' ? BOSS_P2.patternMul : 1; }
function bossP2Cd(e) { return e && e.p2 && typeof BOSS_P2 !== 'undefined' ? BOSS_P2.cdMul : 1; }

function updateBossChain(e, dt, dx, dy, dist, ang, spd) {
  if (!e.p2) checkBossP2(e);
  e.patternT -= dt; e.atkCd -= dt;
  const p2 = !!e.p2;
  const rage = p2 || e.hp < e.maxHp * 0.5;
  if (e.chargeT > 0) {
    e.chargeT -= dt; const cs = 560 * (p2 ? 1.18 : 1); e.x += e.chargeDir.x * cs * dt; e.y += e.chargeDir.y * cs * dt;
    e.x = clamp(e.x, ROOM.F.x1 + e.r, ROOM.F.x2 - e.r); e.y = clamp(e.y, ROOM.F.y1 + e.r + 10, ROOM.F.y2 - e.r);
    if (dist < e.r + player.r + 10) { hurtPlayer(e.dmg * 1.25, e); e.chargeT = 0; }
    e.moving = true; return;
  }
  if (e.atkAnim > 0) { e.atkAnim -= dt; e.moving = false; return; }
  if (e.patternT <= 0) {
    e.pattern = (e.pattern + 1) % 3;
    e.patternT = (rage ? 1.6 : 2.4) * bossP2Mul(e);
    e.atkAnim = 0.4;
    if (e.pattern === 0) {
      // slam at player position — 예고 0.82s, 반지름 120
      telegraphs.push({ x: player.x, y: player.y - 10, r: 120, t: 0, dur: 0.82, dmg: e.dmg * 1.35, kind: 'slam', from: e.uid, name: '사슬 집행자의 강타' });
      e.atkAnim = 0.82; e.face = dx >= 0 ? 1 : -1;
    } else if (e.pattern === 1) {
      // chain fan — 10~12발 부채꼴 사슬 갈고리
      const n = p2 ? 16 : (rage ? 12 : 10), base = ang;
      for (let i = 0; i < n; i++) shootEnemy(e, base + (i - (n - 1) / 2) * 0.22, 265, e.dmg * 0.62, 'chain', 11);
      if (p2) for (let i = 0; i < 8; i++) shootEnemy(e, base + Math.PI + (i - 3.5) * 0.30, 230, e.dmg * 0.5, 'chain', 10);
      fx.push({ type: 'ring', x: e.x, y: e.y - 40, t: 0, dur: 0.4, r0: 30, r1: 120, col: '#ff5a4a' });
    } else {
      // charge
      e.chargeDir = { x: dx / dist, y: dy / dist }; e.chargeT = p2 ? 0.64 : 0.55;
    }
    if (e.hp < e.maxHp * 0.5 && !e.summonDone) {
      e.summonDone = true;
      toast('사슬 집행자가 뼈 병사를 불러낸다!', 'red');
      spawnEnemy('skeleton', { x: e.x - 70, y: e.y + 40 }); spawnEnemy('skeleton', { x: e.x + 70, y: e.y + 40 });
    }
    if (e.hp < e.maxHp * 0.25 && !e.summonDone2) {
      e.summonDone2 = true;
      toast('사슬 집행자가 광신도를 불러낸다!', 'red');
      spawnEnemy('cultist', { x: e.x - 90, y: e.y + 55 }); spawnEnemy('cultist', { x: e.x + 90, y: e.y + 55 });
    }
    return;
  }
  // walk toward player
  if (dist > 100) { e.x += dx / dist * spd * dt; e.y += dy / dist * spd * dt; e.moving = true; }
  // close slam
  if (dist < 112 && e.atkCd <= 0) { const srr = p2 ? 132 : 120, sdd = p2 ? 0.70 : 0.78; telegraphs.push({ x: player.x, y: player.y - 10, r: srr, t: 0, dur: sdd, dmg: e.dmg * 1.35, kind: 'slam', from: e.uid, name: '사슬 집행자의 강타' }); e.atkAnim = sdd; e.atkCd = e.def.atkCd * bossP2Cd(e); }
  if (dist < e.r + player.r) { e.x -= dx / dist * (e.r + player.r - dist) * 0.6; e.y -= dy / dist * (e.r + player.r - dist) * 0.6; }
}

function updateBossFlesh(e, dt, dx, dy, dist, ang, spd) {
  if (!e.p2) checkBossP2(e);
  e.patternT -= dt; e.atkCd -= dt;
  const p2 = !!e.p2;
  const rage = p2 || e.hp < e.maxHp * 0.5;
  if (e.atkAnim > 0) { e.atkAnim -= dt; e.moving = false; return; }
  if (e.patternT <= 0) {
    e.pattern = (e.pattern + 1) % 4;
    e.patternT = (rage ? 1.5 : 2.1) * bossP2Mul(e);
    if (e.pattern === 0) {
      // acid ring — 18방향 역병 탄막
      const n = p2 ? 24 : 18, off = rand(0, 6.28);
      for (let i = 0; i < n; i++) shootEnemy(e, off + i / n * TAU, 215, e.dmg * 0.62, 'acid', 11);
      if (p2) for (let i = 0; i < 12; i++) shootEnemy(e, off + (i + 0.5) / 12 * TAU, 160, e.dmg * 0.5, 'acid', 11);
      e.atkAnim = 0.4;
    } else if (e.pattern === 1) {
      // plague pools around player — 4개 웅덩이(반지름 76)
      const pn = p2 ? 6 : 4;
      for (let i = 0; i < pn; i++) {
        const a = rand(0, TAU), d = rand(0, 130);
        const px = clamp(player.x + Math.cos(a) * d, ROOM.F.x1 + 40, ROOM.F.x2 - 40), py = clamp(player.y + Math.sin(a) * d, ROOM.F.y1 + 50, ROOM.F.y2 - 40);
        zones.push({ x: px, y: py, r: 76, t: 0, dur: 5, dmg: e.dmg * 0.4, tick: 0, type: 'plague', col: '#a0e04a', enemy: true });
        e.atkAnim = 0.5; e.moving = false;
      }
    } else if (e.pattern === 2) {
      // spawn ghouls — 최대 10마리
      if (enemies.filter(x => !x.dead).length < 10) {
        const gn = p2 ? 4 : 3; for (let k = 0; k < gn; k++) spawnEnemy('ghoul', { x: e.x + (k - (gn - 1) / 2) * 64, y: e.y + 50 });
        toast('살덩이 군주가 시체를 토해낸다!', 'red');
      }
      e.atkAnim = 0.4;
    } else {
      // slam — 반지름 132
      const fsd = p2 ? 0.76 : 0.85;
      telegraphs.push({ x: player.x, y: player.y - 10, r: p2 ? 148 : 132, t: 0, dur: fsd, dmg: e.dmg * 1.35, kind: 'slam', from: e.uid, name: '역병 살덩이 군주의 강타' });
      e.atkAnim = fsd;
    }
    return;
  }
  if (dist > 125) { e.x += dx / dist * spd * dt; e.y += dy / dist * spd * dt; e.moving = true; }
  if (dist < e.r + player.r) { e.x -= dx / dist * (e.r + player.r - dist) * 0.6; e.y -= dy / dist * (e.r + player.r - dist) * 0.6; }
}

function updateBossEye(e, dt, dx, dy, dist, ang, spd) {
  if (!e.p2) checkBossP2(e);
  e.patternT -= dt; e.atkCd -= dt;
  const p2 = !!e.p2;
  const rage = p2 || e.hp < e.maxHp * 0.5;
  if (e.atkAnim > 0) { e.atkAnim -= dt; e.moving = false; return; }
  if (e.patternT <= 0) {
    e.pattern = (e.pattern + 1) % 3;
    e.patternT = (rage ? 1.35 : 2.0) * bossP2Mul(e);
    if (e.pattern === 0) {
      // 다중 눈알 탄막 — 18방향 눈알 링 + 나선 추적 탄
      const n = p2 ? 24 : 18, off = rand(0, 6.28);
      for (let i = 0; i < n; i++) shootEnemy(e, off + i / n * TAU, 205, e.dmg * 0.55, 'eye', 11);
      if (p2) for (let i = 0; i < 10; i++) shootEnemy(e, off + (i + 0.5) / 10 * TAU, 150, e.dmg * 0.45, 'eye', 11);
      e.spiralT = p2 ? 2.4 : (rage ? 1.8 : 1.5); e.spiralA = off; e.spiralDir = Math.random() < 0.5 ? 1 : -1; e.spiralAcc = 0;
      e.atkAnim = 0.4;
      fx.push({ type: 'ring', x: e.x, y: e.y - 20, t: 0, dur: 0.5, r0: 46, r1: 168, col: '#9a5cff', flat: 1 });
    } else if (e.pattern === 1) {
      // 암흑 장막 — 횃불을 꺼뜨리고 시야를 삼킨다
      player.torch = Math.max(0, player.torch - 28);
      player.buffs.veil = 7;
      addFear(12 * (1 - resist()));
      e.veilT = 3.2;
      toast('심연의 눈알 거수가 암흑 장막으로 횃불을 삼킨다!', 'violet');
      fx.push({ type: 'rune', x: e.x, y: e.y - 6, r: 150, t: 0, dur: 1.3, col: '#9a5cff' });
      smokePuff(e.x, e.y - 46, 8, '#150a26', 26);
      e.atkAnim = 0.7;
    } else {
      // 다중 레이저 빔 — 부챗살 7줄기 예고 후 발사
      const n = p2 ? 9 : 7, base = ang;
      for (let i = 0; i < n; i++) {
        beams.push({ x: e.x, y: e.y - e.r * 0.6, ang: base + (i - (n - 1) / 2) * 0.24, len: 980, w: 26, t: 0, warn: p2 ? 0.62 : 0.78, dur: 0.6, dmg: e.dmg * 0.95, col: '#b48bff', hit: false });
      }
      e.atkAnim = 0.6; App.shake = Math.max(App.shake, 6);
    }
    return;
  }
  // 나선 눈알 탄막 후속
  if (e.spiralT > 0) {
    e.spiralT -= dt; e.spiralAcc = (e.spiralAcc || 0) + dt;
    if (e.spiralAcc >= (p2 ? 0.09 : 0.12)) {
      e.spiralAcc = 0; e.spiralA = (e.spiralA || 0) + e.spiralDir * 0.26;
      const spn = p2 ? 3 : 2; for (let k = 0; k < spn; k++) shootEnemy(e, e.spiralA + k * TAU / spn, 225, e.dmg * 0.5, 'eye', 10);
    }
  }
  if (dist > 175) { e.x += dx / dist * spd * dt; e.y += dy / dist * spd * dt; e.moving = true; }
  if (dist < e.r + player.r) { e.x -= dx / dist * (e.r + player.r - dist) * 0.6; e.y -= dy / dist * (e.r + player.r - dist) * 0.6; }
  if (dist < 128 && e.atkCd <= 0) {
    const esd = p2 ? 0.68 : 0.75;
    telegraphs.push({ x: player.x, y: player.y - 10, r: p2 ? 116 : 104, t: 0, dur: esd, dmg: e.dmg * 1.15, kind: 'slam', from: e.uid, name: '심연의 눈알 거수의 강타' });
    e.atkAnim = esd; e.atkCd = e.def.atkCd * bossP2Cd(e);
  }
}

function updateBossVoid(e, dt, dx, dy, dist, ang, spd) {
  if (!e.p2) checkBossP2(e);
  e.patternT -= dt; e.atkCd -= dt;
  const p2 = !!e.p2;
  const rage = p2 || e.hp < e.maxHp * 0.5;
  if (e.atkAnim > 0) { e.atkAnim -= dt; e.moving = false; return; }
  if (e.patternT <= 0) {
    e.pattern = (e.pattern + 1) % 4;
    e.patternT = (rage ? 1.15 : 1.65) * bossP2Mul(e);
    if (e.pattern === 0) {
      // 황금 코인 탄막 — 20방향 링
      const n = p2 ? 30 : (rage ? 22 : 20), off = rand(0, 6.28);
      for (let i = 0; i < n; i++) shootEnemy(e, off + i / n * TAU, 225, e.dmg * 0.55, 'gold', 10);
      if (p2) for (let i = 0; i < 12; i++) shootEnemy(e, off + (i + 0.5) / 12 * TAU, 165, e.dmg * 0.5, 'gold', 10);
      e.atkAnim = 0.4;
    } else if (e.pattern === 1) {
      // 코인 흡수 — 플레이어의 코인을 빨아들여 체력을 회복한다
      const steal = Math.min(run.coins, 20 + Math.floor(rand(0, 12)));
      if (steal > 0) {
        run.coins -= steal;
        e.hp = Math.min(e.maxHp, e.hp + steal * 4);
        addText(player.x, player.y - 86, `코인 ${steal}개 흡수!`, '#ffd76b', true);
        toast(`동전의 공허왕이 코인 ${steal}개를 빨아들였다!`, 'gold');
        for (let i = 0; i < 10; i++) spawnParticle({ x: player.x + rand(-16, 16), y: player.y - 24 + rand(-14, 14), vx: (e.x - player.x) * 1.2 + rand(-30, 30), vy: (e.y - 30 - player.y) * 1.2 + rand(-30, 30), g: 0, dur: 0.42, size: rand(3, 5.5), col: '#ffd76b', col2: '#9c6c1c', kind: 'shell', drag: 0.4 });
      } else addText(player.x, player.y - 86, '빈주머니!', '#ffd76b', true);
      updateHud();
      e.atkAnim = 0.5;
    } else if (e.pattern === 2) {
      // 황금 가시 충격파 — 황금 고리 2겹(두 번째는 0.45초 지연)
      bossRings.push({ x: e.x, y: e.y - 12, r: 46, maxR: 500, spd: 245, w: 36, dmg: e.dmg * 0.9, t: 0, col: '#ffd76b', hit: false, delay: 0 });
      bossRings.push({ x: e.x, y: e.y - 12, r: 46, maxR: 500, spd: 245, w: 36, dmg: e.dmg * 0.9, t: 0, col: '#ffd76b', hit: false, delay: 0.45 });
      if (p2) bossRings.push({ x: e.x, y: e.y - 12, r: 46, maxR: 500, spd: 272, w: 36, dmg: e.dmg * 0.9, t: 0, col: '#ffd76b', hit: false, delay: 0.9 });
      fx.push({ type: 'ring', x: e.x, y: e.y - 10, t: 0, dur: 0.5, r0: 44, r1: 170, col: '#ffd76b', flat: 1 });
      App.shake = Math.max(App.shake, 8);
      e.atkAnim = 0.6;
    } else {
      // 코인 연발 7 + 근접 강타 예고
      const vbn = p2 ? 11 : 7, vsd = p2 ? 0.64 : 0.72;
      for (let i = 0; i < vbn; i++) shootEnemy(e, ang + (i - (vbn - 1) / 2) * 0.13, 350, e.dmg * 0.62, 'gold', 9);
      telegraphs.push({ x: player.x, y: player.y - 10, r: p2 ? 130 : 116, t: 0, dur: vsd, dmg: e.dmg * 1.25, kind: 'slam', from: e.uid, name: '동전의 공허왕의 강타' });
      e.atkAnim = vsd;
    }
    return;
  }
  if (dist > 190) { e.x += dx / dist * spd * dt; e.y += dy / dist * spd * dt; e.moving = true; }
  if (dist < e.r + player.r) { e.x -= dx / dist * (e.r + player.r - dist) * 0.6; e.y -= dy / dist * (e.r + player.r - dist) * 0.6; }
}

/* ---------------- v2.0 [진·심연] 보스 5~8층 패턴 ---------------- */
function updateBossDrowned(e, dt, dx, dy, dist, ang, spd) {
  if (!e.p2) checkBossP2(e);
  e.patternT -= dt; e.atkCd -= dt;
  const p2 = !!e.p2;
  const rage = p2 || e.hp < e.maxHp * 0.5;
  if (e.atkAnim > 0) { e.atkAnim -= dt; e.moving = false; return; }
  if (e.patternT <= 0) {
    e.pattern = (e.pattern + 1) % 4;
    e.patternT = (rage ? 1.5 : 2.2) * bossP2Mul(e);
    if (e.pattern === 0) {
      // 흑수 분사 — 부챗살 12/16발 검은 물줄기
      const n = p2 ? 20 : (rage ? 16 : 12), base = ang;
      for (let i = 0; i < n; i++) shootEnemy(e, base + (i - (n - 1) / 2) * 0.16, 240, e.dmg * 0.55, 'brine', 12);
      if (p2) for (let i = 0; i < 8; i++) shootEnemy(e, base + Math.PI + (i - 3.5) * 0.26, 210, e.dmg * 0.5, 'brine', 12);
      fx.push({ type: 'ring', x: e.x, y: e.y - 30, t: 0, dur: 0.5, r0: 40, r1: 150, col: '#5ad6e0', flat: 1 });
      e.atkAnim = 0.45;
    } else if (e.pattern === 1) {
      // 갈고리 쇠사슬 끌기 — 갈고리 5발 + 플레이어를 보스 쪽으로 끌어당김 + 강타 예고
      const dhn = p2 ? 7 : 5;
      for (let i = 0; i < dhn; i++) shootEnemy(e, ang + (i - (dhn - 1) / 2) * 0.18, 300, e.dmg * 0.6, 'chain', 11);
      const pdx = e.x - player.x, pdy = (e.y - 20) - (player.y - 24), pd = Math.hypot(pdx, pdy) || 1;
      if (pd < 420) { player.x += pdx / pd * (p2 ? 92 : 70); player.y += pdy / pd * (p2 ? 92 : 70); addText(player.x, player.y - 80, '쇠사슬에 끌려온다!', '#8fe6ee', false); }
      const dhd = p2 ? 0.70 : 0.78;
      telegraphs.push({ x: player.x, y: player.y - 10, r: p2 ? 132 : 118, t: 0, dur: dhd, dmg: e.dmg * 1.3, kind: 'slam', from: e.uid, name: '익사한 사슬 망령의 갈고리' });
      e.atkAnim = dhd;
    } else if (e.pattern === 2) {
      // 익사 소용돌이 — 16방향 탄막 + 침수 웅덩이 3개
      const n = p2 ? 22 : 16, off = rand(0, 6.28);
      for (let i = 0; i < n; i++) shootEnemy(e, off + i / n * TAU, 215, e.dmg * 0.5, 'brine', 11);
      const dzn = p2 ? 5 : 3, dzd = p2 ? 4.8 : 4.2;
      for (let i = 0; i < dzn; i++) { const a = rand(0, TAU), d = rand(0, 120); zones.push({ x: clamp(player.x + Math.cos(a) * d, ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(player.y + Math.sin(a) * d, ROOM.F.y1 + 50, ROOM.F.y2 - 40), r: 74, t: 0, dur: dzd, dmg: e.dmg * 0.36, tick: 0, type: 'brine', col: '#4fc6d0', enemy: true }); }
      e.atkAnim = 0.5;
    } else {
      // 심연의 사슬 폭풍 — 강타 예고 + 8발 갈고리
      const dsd = p2 ? 0.76 : 0.85, dsn = p2 ? 11 : 8;
      telegraphs.push({ x: player.x, y: player.y - 10, r: p2 ? 146 : 132, t: 0, dur: dsd, dmg: e.dmg * 1.35, kind: 'slam', from: e.uid, name: '익사한 사슬 망령의 강타' });
      for (let i = 0; i < dsn; i++) shootEnemy(e, ang + (i - (dsn - 1) / 2) * 0.16, 270, e.dmg * 0.55, 'chain', 10);
      e.atkAnim = dsd;
    }
    if (rage && !e.summonDone) { e.summonDone = true; toast('익사한 사슬 망령이 익사자를 불러낸다!', 'red'); spawnEnemy('drowned_crawler', { x: e.x - 80, y: e.y + 50 }); spawnEnemy('drowned_crawler', { x: e.x + 80, y: e.y + 50 }); }
    return;
  }
  if (dist > 140) { e.x += dx / dist * spd * dt; e.y += dy / dist * spd * dt; e.moving = true; }
  if (dist < e.r + player.r) { e.x -= dx / dist * (e.r + player.r - dist) * 0.6; e.y -= dy / dist * (e.r + player.r - dist) * 0.6; }
}
function updateBossChoir(e, dt, dx, dy, dist, ang, spd) {
  if (!e.p2) checkBossP2(e);
  e.patternT -= dt; e.atkCd -= dt;
  const p2 = !!e.p2;
  const rage = p2 || e.hp < e.maxHp * 0.5;
  if (e.atkAnim > 0) { e.atkAnim -= dt; e.moving = false; return; }
  if (e.patternT <= 0) {
    e.pattern = (e.pattern + 1) % 4;
    e.patternT = (rage ? 1.45 : 2.1) * bossP2Mul(e);
    if (e.pattern === 0) {
      // 비명 충격파 — 고리 2겹(0.4초 지연)
      bossRings.push({ x: e.x, y: e.y - 12, r: 44, maxR: 480, spd: 235, w: 34, dmg: e.dmg * 0.85, t: 0, col: '#e0503a', hit: false, delay: 0 });
      bossRings.push({ x: e.x, y: e.y - 12, r: 44, maxR: 480, spd: 235, w: 34, dmg: e.dmg * 0.85, t: 0, col: '#e0503a', hit: false, delay: p2 ? 0.26 : (rage ? 0.3 : 0.4) });
      if (p2) bossRings.push({ x: e.x, y: e.y - 12, r: 44, maxR: 480, spd: 260, w: 34, dmg: e.dmg * 0.85, t: 0, col: '#ff7a5a', hit: false, delay: 0.56 });
      fx.push({ type: 'ring', x: e.x, y: e.y - 10, t: 0, dur: 0.5, r0: 42, r1: 170, col: '#e0503a', flat: 1 });
      App.shake = Math.max(App.shake, 8);
      e.atkAnim = 0.55;
    } else if (e.pattern === 1) {
      // 살점 파도 — 18방향 탄막 + 7연발
      const n = p2 ? 24 : 18, off = rand(0, 6.28);
      for (let i = 0; i < n; i++) shootEnemy(e, off + i / n * TAU, 215, e.dmg * 0.5, 'ebolt', 11);
      const cn = p2 ? 10 : 7;
      for (let i = 0; i < cn; i++) shootEnemy(e, ang + (i - (cn - 1) / 2) * 0.12, 330, e.dmg * 0.55, 'ebolt', 10);
      e.atkAnim = 0.42;
    } else if (e.pattern === 2) {
      // 육편 소환 — 최대 8마리
      if (enemies.filter(x => !x.dead).length < 8) { const pool = FLOOR_ENEMY_POOLS[6] || FLOOR_ENEMY_POOLS[1]; const kn = p2 ? 3 : 2; for (let k = 0; k < kn; k++) spawnEnemy(pickPoolType(pool), { x: e.x + (k - (kn - 1) / 2) * 72, y: e.y + 52 }); toast('살점 덩어리가 육편을 토해낸다!', 'red'); }
      e.atkAnim = 0.4;
    } else {
      // 대강타 — 0.9초 예고 + 살점 웅덩이 4개
      const chd = p2 ? 0.8 : 0.9, czn = p2 ? 6 : 4;
      telegraphs.push({ x: player.x, y: player.y - 10, r: p2 ? 154 : 140, t: 0, dur: chd, dmg: e.dmg * 1.35, kind: 'slam', from: e.uid, name: '비명 지르는 살점 덩어리의 강타' });
      for (let i = 0; i < czn; i++) { const a = rand(0, TAU), d = rand(20, 120); zones.push({ x: clamp(player.x + Math.cos(a) * d, ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(player.y + Math.sin(a) * d, ROOM.F.y1 + 50, ROOM.F.y2 - 40), r: 70, t: 0, dur: 4.6, dmg: e.dmg * 0.34, tick: 0, type: 'flesh', col: '#e0503a', enemy: true }); }
      e.atkAnim = chd;
    }
    return;
  }
  if (dist > 150) { e.x += dx / dist * spd * dt; e.y += dy / dist * spd * dt; e.moving = true; }
  if (dist < e.r + player.r) { e.x -= dx / dist * (e.r + player.r - dist) * 0.6; e.y -= dy / dist * (e.r + player.r - dist) * 0.6; }
}
function updateBossSeraph(e, dt, dx, dy, dist, ang, spd) {
  if (!e.p2) checkBossP2(e);
  e.patternT -= dt; e.atkCd -= dt;
  const p2 = !!e.p2;
  const rage = p2 || e.hp < e.maxHp * 0.5;
  if (e.chargeT > 0) {
    e.chargeT -= dt; const ss = 540 * (p2 ? 1.18 : 1); e.x += e.chargeDir.x * ss * dt; e.y += e.chargeDir.y * ss * dt;
    e.x = clamp(e.x, ROOM.F.x1 + e.r, ROOM.F.x2 - e.r); e.y = clamp(e.y, ROOM.F.y1 + e.r + 10, ROOM.F.y2 - e.r);
    if (dist < e.r + player.r + 10) { hurtPlayer(e.dmg * 1.25, e); e.chargeT = 0; }
    e.moving = true; return;
  }
  if (e.atkAnim > 0) { e.atkAnim -= dt; e.moving = false; return; }
  if (e.patternT <= 0) {
    e.pattern = (e.pattern + 1) % 4;
    e.patternT = (rage ? 1.3 : 1.85) * bossP2Mul(e);
    if (e.pattern === 0) {
      // 칼날 날개 부챗살 — 10/14발 + 좌우 3발씩
      const n = p2 ? 16 : (rage ? 14 : 10);
      for (let i = 0; i < n; i++) shootEnemy(e, ang + (i - (n - 1) / 2) * 0.14, 300, e.dmg * 0.5, 'blade', 8);
      const sfw = p2 ? 4 : 3;
      for (let s = -1; s <= 1; s += 2) for (let i = 0; i < sfw; i++) shootEnemy(e, ang + s * (0.75 + i * 0.14), 280, e.dmg * 0.45, 'blade', 8);
      if (p2) for (let i = 0; i < 10; i++) shootEnemy(e, ang + Math.PI + (i - 4.5) * 0.20, 230, e.dmg * 0.42, 'blade', 8);
      e.atkAnim = 0.45;
    } else if (e.pattern === 1) {
      // 핏빛 후광 — 고리 2겹 + 칼날 링 12발
      bossRings.push({ x: e.x, y: e.y - 12, r: 44, maxR: 500, spd: 250, w: 34, dmg: e.dmg * 0.85, t: 0, col: '#ffcf5a', hit: false, delay: 0 });
      bossRings.push({ x: e.x, y: e.y - 12, r: 44, maxR: 500, spd: 250, w: 34, dmg: e.dmg * 0.85, t: 0, col: '#ffcf5a', hit: false, delay: p2 ? 0.26 : 0.35 });
      if (p2) bossRings.push({ x: e.x, y: e.y - 12, r: 44, maxR: 500, spd: 274, w: 34, dmg: e.dmg * 0.85, t: 0, col: '#ff7a3a', hit: false, delay: 0.6 });
      const n = p2 ? 16 : 12, off = rand(0, 6.28);
      for (let i = 0; i < n; i++) shootEnemy(e, off + i / n * TAU, 230, e.dmg * 0.45, 'blade', 8);
      fx.push({ type: 'ring', x: e.x, y: e.y - 10, t: 0, dur: 0.5, r0: 44, r1: 170, col: '#ffcf5a', flat: 1 });
      e.atkAnim = 0.55;
    } else if (e.pattern === 2) {
      // 고문의 톱니 돌진 — 예고 후 0.5초 돌진
      const scd = p2 ? 0.44 : 0.5;
      e.chargeDir = { x: dx / dist, y: dy / dist }; e.chargeT = p2 ? 0.58 : 0.5;
      telegraphs.push({ x: clamp(e.x + e.chargeDir.x * 200, ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(e.y - 10 + e.chargeDir.y * 200, ROOM.F.y1 + 50, ROOM.F.y2 - 40), r: p2 ? 84 : 72, t: 0, dur: scd, dmg: e.dmg * 0.9, kind: 'slam', from: e.uid, name: '생체 고문 세라핌의 돌진' });
      e.atkAnim = scd;
    } else {
      // 고문의 못 — 플레이어 주변 3연 강타 예고 + 못 탄 8발
      const stn = p2 ? 4 : 3, sbn = p2 ? 11 : 8;
      for (let i = 0; i < stn; i++) telegraphs.push({ x: clamp(player.x + rand(-90, 90), ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(player.y + rand(-60, 60), ROOM.F.y1 + 50, ROOM.F.y2 - 40), r: 84, t: 0, dur: 0.72 + i * 0.16, dmg: e.dmg * 0.95, kind: 'slam', from: e.uid, name: '고문의 못' });
      for (let i = 0; i < sbn; i++) shootEnemy(e, ang + (i - (sbn - 1) / 2) * 0.14, 320, e.dmg * 0.5, 'blade', 8);
      e.atkAnim = 0.55;
    }
    if (rage && !e.summonDone) { e.summonDone = true; toast('생체 고문 세라핌이 톱니 인형을 불러낸다!', 'red'); spawnEnemy('saw_puppet', { x: e.x - 75, y: e.y + 50 }); spawnEnemy('saw_puppet', { x: e.x + 75, y: e.y + 50 }); }
    return;
  }
  if (dist > 165) { e.x += dx / dist * spd * dt; e.y += dy / dist * spd * dt; e.moving = true; }
  if (dist < e.r + player.r) { e.x -= dx / dist * (e.r + player.r - dist) * 0.6; e.y -= dy / dist * (e.r + player.r - dist) * 0.6; }
}
function updateBossUnmaker(e, dt, dx, dy, dist, ang, spd) {
  if (!e.p2) checkBossP2(e);
  e.patternT -= dt; e.atkCd -= dt;
  const p2 = !!e.p2;
  const rage = p2 || e.hp < e.maxHp * 0.5;
  if (e.atkAnim > 0) { e.atkAnim -= dt; e.moving = false; return; }
  if (e.patternT <= 0) {
    e.pattern = (e.pattern + 1) % 4;
    e.patternT = (rage ? 1.1 : 1.55) * bossP2Mul(e);
    if (e.pattern === 0) {
      // 소멸 탄막 — 24/28방향 공허 구체 링 + 나선 후속
      const n = p2 ? 32 : (rage ? 28 : 24), off = rand(0, 6.28);
      for (let i = 0; i < n; i++) shootEnemy(e, off + i / n * TAU, 225, e.dmg * 0.5, 'voidorb', 12);
      if (p2) for (let i = 0; i < 12; i++) shootEnemy(e, off + (i + 0.5) / 12 * TAU, 165, e.dmg * 0.45, 'voidorb', 12);
      e.spiralT = p2 ? 2.2 : (rage ? 1.8 : 1.4); e.spiralA = off; e.spiralDir = Math.random() < 0.5 ? 1 : -1; e.spiralAcc = 0;
      e.atkAnim = 0.4;
    } else if (e.pattern === 1) {
      // 중력 붕괴 — 플레이어를 보스 쪽으로 끌어당기고 공허 균열 2개
      const pdx = e.x - player.x, pdy = (e.y - 20) - (player.y - 24), pd = Math.hypot(pdx, pdy) || 1;
      if (pd < 480) { player.x += pdx / pd * 90; player.y += pdy / pd * 90; addText(player.x, player.y - 86, '중력 붕괴!', '#d9c2ff', true); }
      const uzn = p2 ? 4 : 2, uzd = p2 ? 5.2 : 4.6, ugn = p2 ? 11 : 8;
      for (let i = 0; i < uzn; i++) { const a = rand(0, TAU), d = rand(0, 110); zones.push({ x: clamp(player.x + Math.cos(a) * d, ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(player.y + Math.sin(a) * d, ROOM.F.y1 + 50, ROOM.F.y2 - 40), r: 82, t: 0, dur: uzd, dmg: e.dmg * 0.38, tick: 0, type: 'void', col: '#b48bff', enemy: true }); }
      for (let i = 0; i < ugn; i++) shootEnemy(e, ang + (i - (ugn - 1) / 2) * 0.17, 250, e.dmg * 0.5, 'voidorb', 11);
      App.shake = Math.max(App.shake, 9);
      e.atkAnim = 0.55;
    } else if (e.pattern === 2) {
      // 소멸 광선 — 부챗살 5/7줄기 예고 → 발사
      const n = p2 ? 9 : (rage ? 7 : 5), base = ang;
      for (let i = 0; i < n; i++) beams.push({ x: e.x, y: e.y - e.r * 0.6, ang: base + (i - (n - 1) / 2) * 0.24, len: 980, w: 26, t: 0, warn: p2 ? 0.60 : 0.72, dur: 0.6, dmg: e.dmg * 0.9, col: '#b48bff', hit: false });
      e.atkAnim = 0.55; App.shake = Math.max(App.shake, 6);
    } else {
      // 공허의 손아귀 — 플레이어 주변 3연 예고 강타 + 10연발
      const utn = p2 ? 4 : 3, ubn = p2 ? 13 : 10;
      for (let i = 0; i < utn; i++) telegraphs.push({ x: clamp(player.x + rand(-70, 70), ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(player.y + rand(-50, 50), ROOM.F.y1 + 50, ROOM.F.y2 - 40), r: 112, t: 0, dur: 0.78 + i * 0.12, dmg: e.dmg * 1.15, kind: 'slam', from: e.uid, name: '공허의 손아귀' });
      for (let i = 0; i < ubn; i++) shootEnemy(e, ang + (i - (ubn - 1) / 2) * 0.12, 300, e.dmg * 0.5, 'voidorb', 10);
      e.atkAnim = 0.6;
    }
    if (rage && !e.veilDone) {
      e.veilDone = true; player.torch = Math.max(0, player.torch - 25); player.buffs.veil = 6; e.veilT = 3;
      toast('공허의 소멸자가 빛을 삼킨다!', 'violet');
      smokePuff(e.x, e.y - 46, 8, '#150a26', 26);
    }
    return;
  }
  // 나선 공허 구체 후속
  if (e.spiralT > 0) {
    e.spiralT -= dt; e.spiralAcc = (e.spiralAcc || 0) + dt;
    if (e.spiralAcc >= (p2 ? 0.09 : 0.12)) { e.spiralAcc = 0; e.spiralA = (e.spiralA || 0) + e.spiralDir * 0.26; const usn = p2 ? 3 : 2; for (let k = 0; k < usn; k++) shootEnemy(e, e.spiralA + k * TAU / usn, 225, e.dmg * 0.45, 'voidorb', 10); }
  }
  if (dist > 190) { e.x += dx / dist * spd * dt; e.y += dy / dist * spd * dt; e.moving = true; }
  if (dist < e.r + player.r) { e.x -= dx / dist * (e.r + player.r - dist) * 0.6; e.y -= dy / dist * (e.r + player.r - dist) * 0.6; }
}

/* ---------------- v2.2 중간보스 16종 전용 패턴 ----------------
   def.ai 순서대로 돌진(dash)·부채꼴 탄막(fan)·원형 탄막(ring)·소환(summon)·장판(zone)·강타(slam)·광선(line)을 순환한다. */
function updateMiniboss(e, dt, dx, dy, dist, ang, spd) {
  const def = e.def, ai = def.ai || ['slam', 'fan', 'ring'];
  e.patternT -= dt; e.atkCd -= dt;
  if (e.chargeT > 0) {
    e.chargeT -= dt; e.x += e.chargeDir.x * 460 * dt; e.y += e.chargeDir.y * 460 * dt;
    e.x = clamp(e.x, ROOM.F.x1 + e.r, ROOM.F.x2 - e.r); e.y = clamp(e.y, ROOM.F.y1 + e.r + 10, ROOM.F.y2 - e.r);
    if (dist < e.r + player.r + 12) { hurtPlayer(e.dmg * 1.15, e); e.chargeT = 0; }
    e.moving = true; return;
  }
  if (e.atkAnim > 0) { e.atkAnim -= dt; e.moving = false; return; }
  const rage = e.hp < e.maxHp * 0.5;
  if (e.patternT <= 0) {
    const kind = ai[e.pattern % ai.length]; e.pattern++;
    e.patternT = rage ? 1.45 : 2.05;
    e.lastPattern = kind;
    const col = def.col || '#ff7a3a', pj = def.proj || 'ebolt', bs = def.bspd || 245;
    if (kind === 'slam') {
      const r = 108 + run.floor * 2;
      telegraphs.push({ x: player.x, y: player.y - 10, r, t: 0, dur: 0.82, dmg: e.dmg * 1.15, kind: 'slam', from: e.uid, name: def.ko + '의 강타' });
      e.atkAnim = 0.82;
    } else if (kind === 'fan') {
      const n = rage ? 7 : 5;
      for (let i = 0; i < n; i++) shootEnemy(e, ang + (i - (n - 1) / 2) * 0.17, bs, e.dmg * 0.52, pj, 10);
      fx.push({ type: 'ring', x: e.x, y: e.y - e.r * 0.5, t: 0, dur: 0.35, r0: e.r * 0.5, r1: e.r * 2.2, col });
      sfx('cast');
      e.atkAnim = 0.42;
    } else if (kind === 'ring') {
      const n = Math.min(20, 10 + run.floor), off = rand(0, TAU);
      for (let i = 0; i < n; i++) shootEnemy(e, off + i / n * TAU, bs * 0.86, e.dmg * 0.46, pj, 10);
      fx.push({ type: 'ring', x: e.x, y: e.y - e.r * 0.5, t: 0, dur: 0.45, r0: e.r * 0.5, r1: e.r * 2.4, col, flat: 1 });
      sfx('cast');
      e.atkAnim = 0.46;
    } else if (kind === 'dash') {
      e.chargeDir = { x: dx / dist, y: dy / dist }; e.chargeT = 0.46;
      telegraphs.push({ kind: 'line', x: e.x, y: e.y - e.r * 0.4, ang: Math.atan2(dy, dx), len: 420, w: e.r * 2 + 14, t: 0, dur: 0.46, col, name: def.ko + '의 돌진' });
      addText(e.x, e.y - enemySprH(e) - 24, '돌진!', '#ff8a7a', false);
      sfx('elite');
    } else if (kind === 'summon') {
      const alive = enemies.filter(x => !x.dead && !x.miniboss && !x.boss).length;
      if (alive < 6) {
        const pool = FLOOR_ENEMY_POOLS[run.floor] || FLOOR_ENEMY_POOLS[1];
        for (let k = 0; k < 2; k++) spawnEnemy(pickPoolType(pool), { x: clamp(e.x + (k ? 70 : -70), ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(e.y + 46, ROOM.F.y1 + 60, ROOM.F.y2 - 40) });
        toast(`${def.ko}이(가) 부하를 불러낸다!`, 'red');
      }
      e.atkAnim = 0.4;
    } else if (kind === 'zone') {
      const zn = rage ? 3 : 2, ztype = def.zone || 'flesh', zc = def.zcol || '#e0503a';
      for (let i = 0; i < zn; i++) {
        const a = rand(0, TAU), d = rand(20, 120);
        zones.push({ x: clamp(player.x + Math.cos(a) * d, ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(player.y + Math.sin(a) * d, ROOM.F.y1 + 50, ROOM.F.y2 - 40), r: 74, t: 0, dur: 4.2, dmg: e.dmg * 0.34, tick: 0, type: ztype, col: zc, enemy: true });
      }
      e.atkAnim = 0.5;
    } else if (kind === 'line') {
      const nb = rage ? 5 : 3, base = ang;
      for (let i = 0; i < nb; i++) beams.push({ x: e.x, y: e.y - e.r * 0.6, ang: base + (i - (nb - 1) / 2) * 0.24, len: 980, w: 22, t: 0, warn: 0.74, dur: 0.55, dmg: e.dmg * 0.75, col: col, hit: false });
      e.atkAnim = 0.56; App.shake = Math.max(App.shake, 6);
    }
    if (rage && !e.summonDone && ai.indexOf('summon') < 0) {
      e.summonDone = true; toast(`${def.ko}이(가) 분노하며 부하를 불러낸다!`, 'red');
      const pool = FLOOR_ENEMY_POOLS[run.floor] || FLOOR_ENEMY_POOLS[1];
      for (let k = 0; k < 2; k++) spawnEnemy(pickPoolType(pool), { x: clamp(e.x + (k ? 64 : -64), ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(e.y + 48, ROOM.F.y1 + 60, ROOM.F.y2 - 40) });
    }
    return;
  }
  const desired = (def.reach > 150) ? 220 : 96;
  if (dist > desired) { e.x += dx / dist * spd * dt; e.y += dy / dist * spd * dt; e.moving = true; }
  if (dist < e.r + player.r) { e.x -= dx / dist * (e.r + player.r - dist) * 0.6; e.y -= dy / dist * (e.r + player.r - dist) * 0.6; }
  for (const o of enemies) {
    if (o === e || o.dead) continue;
    const ox = e.x - o.x, oy = e.y - o.y, od = Math.hypot(ox, oy) || 1, min = e.r + o.r;
    if (od < min) { const push = (min - od) * 0.5; e.x += ox / od * push; e.y += oy / od * push; }
  }
}

function updateBeams(dt) {
  for (let i = beams.length - 1; i >= 0; i--) {
    const b = beams[i]; b.t += dt;
    if (b.t >= b.warn + b.dur) { beams.splice(i, 1); continue; }
    if (b.t >= b.warn && !b.hit) {
      const px = player.x - b.x, py = (player.y - 24) - b.y;
      const ca = Math.cos(b.ang), sa = Math.sin(b.ang);
      const proj = px * ca + py * sa;
      if (proj > -player.r && proj < b.len + player.r) {
        const perp = Math.abs(-px * sa + py * ca);
        // 레이저 외곽(먹선 포함 b.w+12) 과 플레이어 몸통 반지름의 정확한 교차
        if (perp < (b.w + 12) * 0.5 + player.r) { b.hit = true; hurtPlayer(b.dmg, '심연의 레이저'); }
      }
    }
  }
}
function updateBossRings(dt) {
  for (let i = bossRings.length - 1; i >= 0; i--) {
    const r = bossRings[i];
    if (r.delay > 0) { r.delay -= dt; continue; }
    r.t += dt; r.r += r.spd * dt;
    if (r.r >= r.maxR) { bossRings.splice(i, 1); continue; }
    if (!r.hit) {
      const d = Math.hypot(player.x - r.x, (player.y - 24) - r.y);
      // 황금 가시 고리 이펙트 잉크 대역(외곽 r, 안쪽 0.4r) 과 플레이어 몸통의 교차
      if (d < r.r + player.r * 0.4 && d > r.r * 0.40 - player.r * 0.4) { r.hit = true; hurtPlayer(r.dmg, '황금 가시 충격파'); }
    }
  }
}

function updateProjectiles(dt) {
  const pc = { x: player.x, y: player.y - 24 };
  for (let i = projectiles.length - 1; i >= 0; i--) {
    const p = projectiles[i];
    p.life -= dt; if (p.life <= 0) { projectiles.splice(i, 1); continue; }
    p.spin += dt * 12;
    if (p.homing) {
      const tgt = p.team === 'p' ? nearestEnemyForProj(p) : null;
      if (tgt) {
        const want = Math.atan2((tgt.y - tgt.r * 0.5) - p.y, tgt.x - p.x);
        let cur = Math.atan2(p.vy, p.vx); cur += clamp(angDiff(want, cur), -p.homing * dt, p.homing * dt);
        const spd = Math.hypot(p.vx, p.vy); p.vx = Math.cos(cur) * spd; p.vy = Math.sin(cur) * spd; p.ang = cur;
      }
    }
    /* v2.5.3 부메랑 궤적 — 차크람(직선)·뼈톱 부메랑(곡선)·혈월 분열 난무(바운스) : 비행 → 사거리 끝 회전 → 회수 */
    if (p.boom) {
      if (p.boomPhase === 'out') {
        if (p.curve) {
          const spd0 = Math.hypot(p.vx, p.vy) || 1;
          const ca = Math.atan2(p.vy, p.vx) + (p.curDir || 1) * 1.9 * dt;
          p.vx = Math.cos(ca) * spd0; p.vy = Math.sin(ca) * spd0; p.ang = ca;
        }
        p.x += p.vx * dt; p.y += p.vy * dt;
        p.trav = (p.trav || 0) + Math.hypot(p.vx, p.vy) * dt;
        /* 혈월 분열 난무 — 전방 비행 후 5갈래 분열 */
        if (p.qMoon && !p.qSplit && p.trav >= (p.splitAt || 110)) {
          p.qSplit = 1;
          const n = 5, base = p.aim0;
          for (let k = 0; k < n; k++) {
            const a = base + (k - (n - 1) / 2) * 0.26, cx = p.x + Math.cos(a) * 12, cy = p.y + Math.sin(a) * 12;
            projectiles.push({ uid: ++uid, x: cx, y: cy, ox: cx, oy: cy, vx: Math.cos(a) * 840, vy: Math.sin(a) * 840, ang: a, r: 18, range: 470, dmg: p.dmg * 0.55,
              team: 'p', type: 'chakram', life: 2.6, maxLife: 2.6, pierce: 99, crit: !!p.crit, kb: 30, kbA: a, col: p.col || '#ff4a5a', homing: 0, bounce: 2, pull: 0,
              rarity: p.rarity || 3, curse: null, spin: rand(0, 3), hitIds: [], seed: rand(0, 9), cardEffect: null, grow: 0, maxR: 0, leech: 0, chain: 0,
              boom: 1, boomPhase: 'out', spinBack: 0, curve: 0, curDir: 1, trav: 0, rspd: 860, aim0: a, qMoon: 0, qChild: 1, bounced: 0, bleedQ: p.bleedQ || [3.2, 2.8] });
          }
          fx.push({ type: 'ring', x: p.x, y: p.y, t: 0, dur: 0.28, r0: 8, r1: 56, col: '#ff3a4a' });
          sparks(p.x, p.y, 10, '#ff6a6a', base, 1.4, 1.2);
          addText(p.x, p.y - 22, '분열!', '#ff8a8a', true);
          projectiles.splice(i, 1); continue;
        }
        if (p.qChild && p.trav >= p.range) { p.boomPhase = 'back'; p.hitIds = []; const ra = Math.atan2((player.y - 26) - p.y, player.x - p.x); p.vx = Math.cos(ra) * p.rspd; p.vy = Math.sin(ra) * p.rspd; p.ang = ra; }
        else if (!p.qChild && p.trav >= p.range - p.r) { p.boomPhase = 'spin'; p.boomSpinT = p.spinBack || 0; p.vx = 0; p.vy = 0; p.ang = p.aim0; }
      } else if (p.boomPhase === 'spin') {
        p.boomSpinT -= dt;
        if (p.boomSpinT <= 0) { p.boomPhase = 'back'; p.hitIds = []; const a = Math.atan2((player.y - 26) - p.y, player.x - p.x); p.vx = Math.cos(a) * p.rspd; p.vy = Math.sin(a) * p.rspd; p.ang = a; }
      } else {
        /* 회수 — 플레이어를 향해 되돌아오며 경로의 적을 다시 벤다(왕복 2타) */
        const want = Math.atan2((player.y - 26) - p.y, player.x - p.x);
        p.vx = Math.cos(want) * p.rspd; p.vy = Math.sin(want) * p.rspd; p.ang = want;
        p.x += p.vx * dt; p.y += p.vy * dt;
        if (Math.hypot(player.x - p.x, (player.y - 26) - p.y) < 30) {
          fx.push({ type: 'ring', x: player.x, y: player.y - 30, t: 0, dur: 0.22, r0: 6, r1: 26, col: p.col || '#ff5a5a' });
          projectiles.splice(i, 1); continue;
        }
      }
    } else {
      p.x += p.vx * dt; p.y += p.vy * dt;
    }
    /* v2.4.0 비명의 나팔포 — 날아가며 점점 넓어지는 음파 고리 */
    if (p.grow) p.r = Math.min(p.maxR || 56, (p.r || 15) + p.grow * dt);
    // walls
    if (p.x < ROOM.F.x1 + 4 || p.x > ROOM.F.x2 - 4 || p.y < ROOM.F.y1 + 4 || p.y > ROOM.F.y2 - 4) {
      /* v2.5.3 부메랑 — 벽에 닿으면 반사(최대 2회) 후 회수, 회수 중에는 벽에 막히지 않는다 */
      if (p.boom) {
        if (p.boomPhase === 'out') {
          if (p.qChild && (p.bounced || 0) < 2) {
            p.bounced = (p.bounced || 0) + 1;
            if (p.x < ROOM.F.x1 + 4 || p.x > ROOM.F.x2 - 4) p.vx *= -1;
            if (p.y < ROOM.F.y1 + 4 || p.y > ROOM.F.y2 - 4) p.vy *= -1;
            p.x = clamp(p.x, ROOM.F.x1 + 5, ROOM.F.x2 - 5); p.y = clamp(p.y, ROOM.F.y1 + 5, ROOM.F.y2 - 5);
            p.ang = Math.atan2(p.vy, p.vx); p.trav = 0;
            sparks(p.x, p.y, 5, '#ff5a5a', null, 0.8, 0.9);
            fx.push({ type: 'ring', x: p.x, y: p.y, t: 0, dur: 0.2, r0: 6, r1: 30, col: '#ff3a4a' });
            if (p.bounced >= 2) { p.boomPhase = 'back'; p.hitIds = []; const ra = Math.atan2((player.y - 26) - p.y, player.x - p.x); p.vx = Math.cos(ra) * p.rspd; p.vy = Math.sin(ra) * p.rspd; p.ang = ra; }
            continue;
          }
          /* 최대 사거리 전에 벽에 닿은 일반 부메랑 — 벽에서 바로 회수 */
          p.x = clamp(p.x, ROOM.F.x1 + 5, ROOM.F.x2 - 5); p.y = clamp(p.y, ROOM.F.y1 + 5, ROOM.F.y2 - 5);
          p.boomPhase = 'back'; p.hitIds = []; const wa = Math.atan2((player.y - 26) - p.y, player.x - p.x); p.vx = Math.cos(wa) * p.rspd; p.vy = Math.sin(wa) * p.rspd; p.ang = wa;
          sparks(p.x, p.y, 4, p.col || '#ff5a5a', null, 0, 0.7);
          continue;
        }
        p.x = clamp(p.x, ROOM.F.x1 + 5, ROOM.F.x2 - 5); p.y = clamp(p.y, ROOM.F.y1 + 5, ROOM.F.y2 - 5);
        continue;
      }
      if (p.bounce > 0 && p.team === 'p') { p.bounce--; if (p.x < ROOM.F.x1 + 4 || p.x > ROOM.F.x2 - 4) p.vx *= -1; if (p.y < ROOM.F.y1 + 4 || p.y > ROOM.F.y2 - 4) p.vy *= -1; p.x = clamp(p.x, ROOM.F.x1 + 5, ROOM.F.x2 - 5); p.y = clamp(p.y, ROOM.F.y1 + 5, ROOM.F.y2 - 5); sparks(p.x, p.y, 3, p.col, null, 0, 0.7); continue; }
      projectiles.splice(i, 1); fx.push({ type: 'hit', x: p.x, y: p.y, t: 0, dur: 0.16, col: p.col, s: 0.6, k: 'gun' });
      sparks(p.x, p.y, 3, p.col || '#ffe0a0', null, 0, 0.7); smokePuff(p.x, p.y, 1, '#4a4248', 6);
      continue;
    }
    /* v2.5.2 파티 원격 시각 전용 투사체(noHit) — 이동·벽 충돌·수명만 처리하고 피해/적중 판정은 하지 않는다 */
    if (p.noHit) continue;
    if (p.team === 'p') {
      let removed = false;
      const wfx = WEAPON_FX[p.type] || (p.type === 'pellet' ? WEAPON_FX.shotgun : null);
      for (const e of enemies) {
        if (e.dead || p.hitIds.indexOf(e.uid) >= 0) continue;
        const hp = enemyHit(e);
        // 투사체 판정 도형(PROJ_SHAPE: 상자/원) ↔ 적 몸통 원
        if (projHitsCircle(p, hp.x, hp.y, hp.r)) {
          let dmg = p.dmg;
          if (p.type === 'harpoon' && p.pull && !e.boss) { e.kbx += Math.cos(p.kbA) * p.pull * 3; e.kby += Math.sin(p.kbA) * p.pull * 3; }
          damageEnemy(e, dmg, { crit: p.crit, kb: p.kb, kbA: p.kbA, col: wfx ? wfx.col : p.col, wfx: wfx, wtype: p.type });
          /* v2.5.7 중갑 탄약수 · 과열 탄막 폭풍 — Q 탄환 적중 시 화상 부여 */
          if (p.qBurn && !e.dead) applyBurn(e, p.qBurn[0], p.qBurn[1]);
          /* v2.4.0 기생 혈포대 — 적에게 피거머리 부착(최대 2마리 · 3초 지속 피해 + 무기 흡혈) */
          if (p.type === 'leech_hive' && !e.dead) {
            e.leeches = e.leeches || [];
            if (e.leeches.length >= 2) e.leeches.shift();
            e.leeches.push({ t: 3.0, acc: 0, dmg: Math.max(2, Math.round(p.dmg * 0.5)) });
            bloodBurst(e.x, e.y - e.r * 0.5, 4, null, '#c2282f', 0.7);
          }
          /* v2.4.0 굴절 만화경 — 적중 시 주변 2~3마리에게 빛줄기가 꺾여 연쇄 타격 */
          if (p.type === 'kaleidoscope' && p.chain > 0) {
            const cands = [];
            for (const o of enemies) { if (o.dead || o === e || p.hitIds.indexOf(o.uid) >= 0) continue; const dd = Math.hypot(o.x - e.x, o.y - e.y); if (dd < 250) cands.push({ o: o, d: dd }); }
            cands.sort((a, b) => a.d - b.d);
            const want = Math.min(cands.length, 2 + (Math.random() < 0.5 ? 1 : 0));
            for (let ci = 0; ci < want; ci++) {
              const to = cands[ci].o;
              fx.push({ type: 'prismBeam', x1: e.x, y1: e.y - e.r * 0.5, x2: to.x, y2: to.y - to.r * 0.5, t: 0, dur: 0.22, col: ci % 2 ? '#ff8ad8' : '#8fe8ff' });
              damageEnemy(to, p.dmg * 0.65, { crit: false, kb: 12, kbA: Math.atan2(to.y - e.y, to.x - e.x), col: '#8fe8ff', wtype: 'kaleidoscope' });
              sparks(to.x, to.y - to.r * 0.5, 4, '#8fe8ff', null, 1.0, 0.9);
              addText(to.x, to.y - to.r - 20, '굴절', '#bfeaff', false);
              p.hitIds.push(to.uid);
            }
            if (want > 0) fx.push({ type: 'ring', x: e.x, y: e.y - e.r * 0.5, t: 0, dur: 0.25, r0: 8, r1: 40, col: '#8fe8ff' });
          }
          /* v2.5.3 혈월 차크람 · 뼈톱 부메랑 · 혈월 분열 난무 — 적중 시 출혈 (Q 분열 갈래는 강한 출혈) */
          if (p.type === 'chakram' || p.type === 'bone_boomerang') {
            const bl = p.bleedQ || (p.type === 'chakram' ? [2.5, 2.2] : [2.0, 2.0]);
            applyBleed(e, bl[0], bl[1]);
            if (p.type === 'chakram') sparks(p.x, p.y, 3, '#ff5a5a', p.kbA, 0.8, 0.9);
            if (p.qChild) bloodBurst(e.x, e.y - e.r * 0.5, 3, null, '#c2282f', 0.6);
          }
          if (p.type === 'harpoon') sparks(p.x, p.y, 5, '#ffb0a0', p.kbA, 0.9, 1.1);
          if (p.type === 'grimoire') smokePuff(p.x, p.y, 2, '#6a1a22', 8);
          if (p.type === 'bone_staff') smokePuff(p.x, p.y, 2, '#4a2a7a', 8);
          if (p.cardEffect) {
            if (p.cardEffect === 'bleed') { e.poison = 3; e.poisonT = 4; }
            else if (p.cardEffect === 'fear') { e.slow = 3; addMadness(MAD_CFG.tarotFear); }
            else { e.weak = 4; }
            fx.push({ type: 'ring', x: e.x, y: hp.y, t: 0, dur: 0.3, r0: 8, r1: 46, col: '#ff8ac0' });
          }
          p.hitIds.push(e.uid);
          if (p.bounce > 0) {
            // retarget to nearest other alive enemy
            let best = null, bd = 320;
            for (const o of enemies) { if (o.dead || o === e || p.hitIds.indexOf(o.uid) >= 0) continue; const d = Math.hypot(o.x - p.x, o.y - p.y); if (d < bd) { bd = d; best = o; } }
            if (best) { p.bounce--; const a = Math.atan2((best.y - best.r * .5) - p.y, best.x - p.x); const spd = Math.hypot(p.vx, p.vy); p.vx = Math.cos(a) * spd; p.vy = Math.sin(a) * spd; p.ang = a; p.life = Math.max(p.life, 0.4); break; }
          }
          p.pierce--;
          if (p.pierce <= 0) { projectiles.splice(i, 1); removed = true; break; }
        }
      }
      if (removed) continue;
    } else {
      /* v2.4.0 거울 프리즘 방벽 — 방벽 반경(104) 안으로 들어온 적 탄막을 반사해 가장 가까운 적에게 되돌려 보낸다 */
      if (player.mirrorWall && player.mirrorWall.t > 0) {
        const d0 = Math.hypot(p.x - player.x, p.y - (player.y - 24));
        if (d0 < 104) {
          const tgt = nearestEnemy(p.x, p.y, 800);
          const a = tgt ? Math.atan2((tgt.y - tgt.r * 0.5) - p.y, tgt.x - p.x) : Math.atan2(-p.vy, -p.vx);
          const sp = Math.max(260, Math.hypot(p.vx, p.vy) * 1.15);
          p.team = 'p'; p.vx = Math.cos(a) * sp; p.vy = Math.sin(a) * sp; p.ang = a; p.kbA = a;
          p.dmg = Math.round(calcDamage(22) * (hasSynergy('cursed_reflector') ? 3 : 1));
          p.col = '#bfe6ff'; p.type = 'revolver'; p.parryable = true; p.durability = 1; p.maxDurability = 1;
          p.life = Math.max(p.life, 1.4); p.maxLife = Math.max(p.maxLife, 1.4); p.hitIds = []; p.pierce = 2; p.rarity = 2; p.crit = false; p.grow = 0; p.leech = 0; p.chain = 0;
          fx.push({ type: 'ring', x: p.x, y: p.y, t: 0, dur: 0.3, r0: 6, r1: 36, col: '#bfe6ff' });
          sparks(p.x, p.y, 6, '#bfe6ff', a, 0.8, 1.0); sfx('parry');
          addText(p.x, p.y - 16, '반사!', '#bfe6ff', false);
          continue;
        }
      }
      // enemy bullet vs player — 탄 실루엣(PROJ_SHAPE)과 플레이어 몸통 원의 정확한 교차
      if (projHitsCircle(p, pc.x, pc.y, player.r)) {
        const src = enemies.find(e => e.uid === p.from);
        hurtPlayer(p.dmg, src ? src.def.ko : '어둠의 탄막');
        sparks(p.x, p.y, 5, p.col, null, 0, 1.0); smokePuff(p.x, p.y, 2, '#4a1a2a', 8);
        projectiles.splice(i, 1); continue;
      }
    }
  }
}
function nearestEnemyForProj(p) {
  let best = null, bd = 420;
  for (const e of enemies) { if (e.dead || p.hitIds.indexOf(e.uid) >= 0) continue; const d = Math.hypot(e.x - p.x, e.y - p.y); if (d < bd) { bd = d; best = e; } }
  return best;
}

function updateZones(dt) {
  for (let i = zones.length - 1; i >= 0; i--) {
    const z = zones[i]; z.t += dt; z.tick += dt;
    if (z.follow && player) { z.x = player.x; z.y = player.y - 16; }
    if (z.tick >= (z.iv || 0.45)) {
      z.tick = 0;
      /* v2.4.0 사슬 고문 화로 불티 장판(2초): 틱마다 피해 + 연소 · 피거머리 떼: 틱마다 지속 출혈 + 제한 흡혈 */
      if (z.type === 'ember') {
        for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); if (Math.hypot(hp.x - z.x, hp.y - z.y) < z.r + hp.r) { damageEnemy(e, z.dmg, { crit: false, col: '#ff9a2e', dotCol: '#ff9a2e', hit: 'flame', fromSyn: true }); applyBurn(e, 3, 2.0); } }
        embers(z.x + rand(-z.r * 0.6, z.r * 0.6), z.y + rand(-z.r * 0.4, z.r * 0.4), 3, '#ff9a2e', 18);
      } else if (z.type === 'bonetrap') {
        /* v2.5.3 백골 수집가 — 뼈가시 덫: 범위 안 적에게 지속 피해 + 둔화 */
        for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); if (Math.hypot(hp.x - z.x, hp.y - z.y) < z.r + hp.r) { damageEnemy(e, z.dmg, { crit: false, col: '#e6dcc2', dotCol: '#e6dcc2', hit: 'slash', fromSyn: true }); if (!e.dead) e.slow = Math.max(e.slow || 0, 1.2); } }
        sparks(z.x + rand(-z.r * 0.5, z.r * 0.5), z.y + rand(-z.r * 0.35, z.r * 0.35), 2, '#e6dcc2', null, 0, 0.6);
      } else if (z.type === 'leechswarm') {
        let touched = 0;
        for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); if (Math.hypot(hp.x - z.x, hp.y - z.y) < z.r + hp.r) { applyBleed(e, 3, 2.0); damageEnemy(e, z.dmg, { crit: false, col: '#e04a5a', dotCol: '#ff7a86', hit: 'pierce', fromSyn: true }); touched++; } }
        if (touched > 0) { leechHeal('skill'); bloodBurst(z.x, z.y, 3, null, '#c2282f', 0.5); }
      } else if (z.type === 'sulfurfire') {
        /* v2.5.7 유황 방화광 — 3초 유황 불장판: 0.4초마다 지속 피해 + 화상 도트 + 둔화 */
        for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); if (Math.hypot(hp.x - z.x, hp.y - z.y) < z.r + hp.r) { damageEnemy(e, z.dmg, { crit: false, col: '#ff9a2e', dotCol: '#ff9a2e', hit: 'flame', fromSyn: true }); if (!e.dead) { applyBurn(e, z.burn[0], z.burn[1]); e.slow = Math.max(e.slow || 0, z.slow || 1.2); } } }
        embers(z.x + rand(-z.r * 0.6, z.r * 0.6), z.y + rand(-z.r * 0.45, z.r * 0.45), 4, '#ff9a2e', 20);
      } else
      if (z.type === 'poison' || z.type === 'tentacle' || z.type === 'holy') {
        if (z.once) { if (!z.done) { z.done = true; aoeDamage(z.x, z.y, z.r, z.dmg, 80, { col: z.col }); if (z.type === 'tentacle') enemies.forEach(e => { if (!e.dead) { const hp = enemyHit(e); if (Math.hypot(hp.x - z.x, hp.y - z.y) < z.r + hp.r) e.root = Math.max(e.root, 1.2); } }); } }
        else {
          for (const e of enemies) {
            if (e.dead) continue;
            const hp = enemyHit(e);
            if (Math.hypot(hp.x - z.x, hp.y - z.y) < z.r + hp.r) {
              damageEnemy(e, z.dmg, { crit: false, col: z.col });
              if (z.type === 'poison') e.slow = Math.max(e.slow, 1.2);
              if (z.type === 'tentacle') e.root = Math.max(e.root, 0.9);
            }
          }
        }
      } else if ((z.type === 'plague' || z.type === 'brine' || z.type === 'flesh' || z.type === 'void') && z.enemy) {
        if (Math.hypot(player.x - z.x, (player.y - 20) - z.y) < z.r + player.r) hurtPlayer(z.dmg, z.type === 'brine' ? '침수 웅덩이' : z.type === 'flesh' ? '살점 웅덩이' : z.type === 'void' ? '공허 균열' : '역병 웅덩이');
      }
    }
    if (z.t >= z.dur) zones.splice(i, 1);
  }
}
function updateMines(dt) {
  for (let i = mines.length - 1; i >= 0; i--) {
    const m = mines[i]; m.t += dt; m.arm -= dt;
    if (m.arm <= 0) {
      let boom = false;
      for (const e of enemies) { if (e.dead) continue; const hp = enemyHit(e); if (Math.hypot(hp.x - m.x, hp.y - m.y) < m.r + hp.r) { boom = true; break; } }
      if (boom) {
        // 폭발 판정 반지름 92 = 폭발/링 이펙트 외곽
        const R = 92;
        fx.push({ type: 'explosion', x: m.x, y: m.y, t: 0, dur: 0.45, r: R, col: '#ffb14a' });
        fx.push({ type: 'ring', x: m.x, y: m.y, t: 0, dur: 0.4, r0: 30, r1: R, col: '#ffb14a', flat: 1 });
        aoeDamage(m.x, m.y, R, m.dmg, 180, { col: '#ffb14a', hit: 'blunt' });
        sparks(m.x, m.y, 10, '#ffd76b', null, 1.8, 1.2); smokePuff(m.x, m.y, 5, '#4a3e34', 16);
        player.buffs.lightT = Math.max(player.buffs.lightT, 1.2);
        App.shake = Math.max(App.shake, 9); App.hitstop = Math.max(App.hitstop, 0.03);
        mines.splice(i, 1); continue;
      }
    }
    if (m.t > 22) mines.splice(i, 1);
  }
}
function updateHounds(dt) {
  for (let i = hounds.length - 1; i >= 0; i--) {
    const h = hounds[i]; h.t += dt; h.atkCd -= dt; h.biteT = Math.max(0, h.biteT - dt);
    if (!h.target || h.target.dead) h.target = nearestEnemy(h.x, h.y, 2000);
    if (h.target) {
      const tx = h.target.x, ty = h.target.y - h.target.r * .5; const dx = tx - h.x, dy = ty - h.y, d = Math.hypot(dx, dy) || 1;
      if (d > 30) { h.x += dx / d * 280 * dt; h.y += dy / d * 280 * dt; }
      if (d < 38 && h.atkCd <= 0) { h.atkCd = 0.7; h.biteT = 0.2; damageEnemy(h.target, h.dmg || calcDamage(10 + player.level * 0.5), { crit: false, kb: 10, col: '#ff6a5a' }); h.target.poison = Math.max(h.target.poison || 0, 2); h.target.poisonT = Math.max(h.target.poisonT || 0, 3); bloodBurst(h.target.x, h.target.y - 14, 4, null, '#c2282f', 0.8); }
    }
    if (h.t >= h.dur) hounds.splice(i, 1);
  }
}
/* v2.5.3 백골 수집가 — 영혼불 자폭 해골: 적을 추적하다 닿거나 수명이 끝나면 폭발 */
function updateSkulls(dt) {
  for (let i = skulls.length - 1; i >= 0; i--) {
    const s = skulls[i]; s.t += dt;
    if (!s.target || s.target.dead) s.target = nearestEnemy(s.x, s.y, 900);
    let boom = s.t >= s.dur;
    if (s.target) {
      const tx = s.target.x, ty = s.target.y - s.target.r * 0.5; const dx = tx - s.x, dy = ty - s.y, d = Math.hypot(dx, dy) || 1;
      if (d < 26) boom = true;
      else { s.x += dx / d * s.spd * dt; s.y += dy / d * s.spd * dt; s.ang = Math.atan2(dy, dx); }
    } else { s.x += Math.sin(s.t * 2.4 + s.seed) * 22 * dt; s.y += Math.cos(s.t * 1.8 + s.seed) * 12 * dt; }
    if (Math.random() < 0.45) spawnParticle({ x: s.x + rand(-6, 6), y: s.y - 16 + rand(-5, 5), vx: rand(-10, 10), vy: rand(-26, -8), g: -10, dur: rand(0.25, 0.5), size: rand(1.6, 2.8), col: '#9be27a', col2: '#e6ffd0', kind: 'spark', drag: 0.4 });
    if (boom) {
      fx.push({ type: 'explosion', x: s.x, y: s.y - 12, t: 0, dur: 0.32, r: s.boomR, col: '#9be27a' });
      fx.push({ type: 'ring', x: s.x, y: s.y - 12, t: 0, dur: 0.34, r0: 10, r1: s.boomR, col: '#9be27a', flat: 1 });
      sparks(s.x, s.y - 14, 12, '#c8ff9a', null, 1.3, 1.1);
      for (const e of enemies) {
        if (e.dead) continue;
        const hp = enemyHit(e);
        if (Math.hypot(hp.x - s.x, hp.y - (s.y - 10)) < s.boomR + hp.r) {
          applyBurn(e, 3, 2.0);
          damageEnemy(e, s.dmg, { crit: false, kb: 90, kbA: Math.atan2(hp.y - s.y, hp.x - s.x), col: '#9be27a', hit: 'flame' });
        }
      }
      App.shake = Math.max(App.shake, 3);
      skulls.splice(i, 1);
    }
  }
}
function drawSkull(c, s) {
  c.save(); c.translate(s.x, s.y); _ell(c, 0, 2, 14, 5, '#00000099', 0);
  const bob = Math.sin(App.time * 8 + (s.bob || 0)) * 1.8;
  c.translate(0, -16 + bob); c.rotate(Math.sin(App.time * 6 + (s.bob || 0)) * 0.12);
  _glow(c, '#9be27a', 14);
  const fl = Math.sin(App.time * 13 + (s.bob || 0)) * 3;
  c.beginPath(); c.moveTo(-8, -6); c.quadraticCurveTo(-13, -20 - fl, -3, -27); c.quadraticCurveTo(-5, -16, 0, -12); c.quadraticCurveTo(6, -18, 4, -28 + fl); c.quadraticCurveTo(13, -18, 8, -6); c.closePath();
  c.fillStyle = '#6ad86a'; c.fill(); _ink(c, 2.6); c.stroke();
  c.beginPath(); c.arc(0, 0, 10.5, 0, TAU); c.fillStyle = '#e6dcc2'; c.fill(); _ink(c, 3); c.stroke();
  _circ(c, -4, -1, 3.2, '#1a1410', 0); _circ(c, 4, -1, 3.2, '#1a1410', 0); _circ(c, -4, -1, 1.4, '#b8ff8a', 0); _circ(c, 4, -1, 1.4, '#b8ff8a', 0);
  c.strokeStyle = '#1a1410'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(-3, 4); c.lineTo(-3, 8); c.moveTo(0, 4); c.lineTo(0, 8); c.moveTo(3, 4); c.lineTo(3, 8); c.stroke();
  _noGlow(c); c.restore();
}
function updateTelegraphs(dt) {
  for (let i = telegraphs.length - 1; i >= 0; i--) {
    const tg = telegraphs[i]; if (tg.kind === 'none') { telegraphs.splice(i, 1); continue; }
    tg.t += dt;
    if (tg.t >= tg.dur) {
      if (tg.kind === 'slam') {
        fx.push({ type: 'explosion', x: tg.x, y: tg.y, t: 0, dur: 0.5, r: tg.r, col: '#ff5a3a' });
        fx.push({ type: 'ring', x: tg.x, y: tg.y, t: 0, dur: 0.42, r0: 26, r1: tg.r, col: '#ff5a3a', flat: 1 });
        smokePuff(tg.x, tg.y, 4, '#262024', 16); sparks(tg.x, tg.y, 8, '#ff9a5a', null, 1.6, 1.1);
        App.shake = Math.max(App.shake, 12);
        if (Math.hypot(player.x - tg.x, (player.y - 20) - tg.y) < tg.r + player.r * 0.5) hurtPlayer(tg.dmg, tg.name || '강타');
      } else if (tg.kind === 'line') {
        // 돌진 예고선 — 실제 피해는 돌진하는 중간보스와의 충돌이 처리한다 (시각 예고 전용)
        sparks(tg.x + Math.cos(tg.ang) * 60, tg.y + Math.sin(tg.ang) * 60, 4, '#ff9a5a', tg.ang, 0.6, 1.0);
      }
      telegraphs.splice(i, 1);
    }
  }
}
function updateFx(dt) {
  for (let i = fx.length - 1; i >= 0; i--) { fx[i].t += dt; if (fx[i].t >= fx[i].dur) fx.splice(i, 1); }
  for (let i = texts.length - 1; i >= 0; i--) { const t = texts[i]; t.t += dt; t.y += t.vy * dt; t.vy *= Math.pow(0.1, dt); if (t.t >= t.dur) texts.splice(i, 1); }
}

/* ============================================================
   RENDER
   ============================================================ */
function worldToScreen(wx, wy) { return { x: (wx - App.cam.x) * App.zoom + App.W / 2, y: (wy - App.cam.y) * App.zoom + App.H / 2 }; }
function screenToWorld(sx, sy) { return { x: (sx - App.W / 2) / App.zoom + App.cam.x, y: (sy - App.H / 2) / App.zoom + App.cam.y }; }

function render() {
  const c = ctx, W = App.W, H = App.H;
  c.setTransform(App.dpr, 0, 0, App.dpr, 0, 0);
  c.clearRect(0, 0, W, H);
  if (App.mode === 'lobby') { c.fillStyle = '#070507'; c.fillRect(0, 0, W, H); return; }
  if (!run || !player) return;

  const shakeX = App.shake > 0 ? rand(-1, 1) * App.shake : 0, shakeY = App.shake > 0 ? rand(-1, 1) * App.shake : 0;
  const Z = App.zoom;
  const camX = App.cam.x, camY = App.cam.y;
  c.save();
  c.translate(W / 2 + shakeX, H / 2 + shakeY); c.scale(Z, Z); c.translate(-camX, -camY);

  // ---- baked room ----
  c.drawImage(bgCv, 0, 0, ROOM.W, ROOM.H);

  // ---- doors ----
  const nearDoor = nearestDoor();
  App.nearDoorIdx = nearDoor ? nearDoor.idx : -1;
  if (run.room.type !== 'boss') {
    const doors = run.doors;
    if (doors && run.room.cleared) {
      for (const d of doors) drawDoor(c, d.x, d.type, 'open', App.time, run.floor, { hot: nearDoor && nearDoor.idx === d.idx, near: !!nearDoor });
    } else {
      const dXs = doorXsFor(run.doorCount || 3);
      for (let i = 0; i < dXs.length; i++) drawDoor(c, dXs[i], null, (run.room.cleared && run.doors && run.doors.length === 1 && i === Math.floor(dXs.length / 2)) ? 'open' : 'closed', App.time, run.floor);
    }
  } else {
    for (const x of doorXs3()) drawDoor(c, x, null, 'closed', App.time, run.floor);
  }
  drawBackGate(c, App.time, run.prevSealed);

  // ---- zones ----
  for (const z of zones) drawZone(c, z);
  // ---- telegraphs ----
  for (const tg of telegraphs) drawTelegraph(c, tg, false);
  // ---- ground fx (cracks / rune circles / shockwaves) ----
  for (const f of fx) if (f.type === 'crack' || f.type === 'rune' || f.type === 'shockwave' || f.type === 'footprint' || f.type === 'scratch') drawFx(c, f);
  for (const r of bossRings) drawBossRing(c, r);
  // v2.0 층별 환경 함정 (바닥 가시·독웅덩이·룬·균열·철창·진자 도끼·톱니·소용돌이)
  for (const tr of traps) drawTrap(c, tr, App.time);
  // ---- objects & pickups ----
  for (const o of objects) {
    if (o.kind === 'event') { if (!o.used) drawEventObj(c, o, App.time); continue; }
    c.save(); c.translate(o.x, o.y);
    _ell(c, 0, 2, o.kind === 'chest' ? 32 : (o.kind === 'stairs' ? 46 : (o.kind === 'exit_gate' ? 38 : 40)), 11, '#00000099', 0);
    if (o.kind === 'chest') drawChest(c, App.time, o.opened);
    else if (o.kind === 'campfire') drawCampfire(c, App.time);
    else if (o.kind === 'confession') drawConfessional(c, App.time);
    else if (o.kind === 'altar') drawAltar(c, App.time);
    else if (o.kind === 'rift') drawRift(c, App.time);
    else if (o.kind === 'stairs') drawStairs(c, App.time, o);
    else if (o.kind === 'exit_gate') drawExitGate(c, App.time, o);
    c.restore();
  }
  for (const p of pickups) {
    if (p.kind === 'remains') { c.save(); c.translate(p.x, p.y); drawRemains(c, App.time); c.restore(); }
    else drawPickup(c, p, App.time);
  }

  // ---- entities sorted by y ----
  const ents = [];
  if (player) ents.push({ y: player.y, draw: drawPlayer });
  /* v2.5.0 파티 — 원격 파티원을 같은 y 정렬에 넣어 보간 렌더 */
  if (typeof partyMembers === 'function') for (const m of partyMembers()) { if (m && m.connected !== false && (m.rx || m.ry)) ents.push({ y: m.ry, draw: (cc) => drawPartyMember(cc, m) }); }
  for (const e of enemies) if (!e.dead) ents.push({ y: e.y, draw: (cc) => drawEnemy(cc, e, App.time) });
  for (const h of hounds) ents.push({ y: h.y, draw: (cc) => drawHound(cc, h) });
  for (const s of skulls) ents.push({ y: s.y, draw: (cc) => drawSkull(cc, s) });
  ents.sort((a, b) => a.y - b.y);
  for (const en of ents) en.draw(c);

  // ---- projectiles ----
  for (const p of projectiles) drawProjectile(c, p);
  for (const b of beams) drawBeam(c, b);
  for (const m of mines) {
    // powder mine: ink-rimmed iron sphere with lit fuse + warning pulse
    c.save(); c.translate(m.x, m.y);
    const pl = 0.5 + Math.sin(App.time * 12) * 0.5;
    _ell(c, 0, 3, 16, 6, '#00000099', 0);
    c.save(); _glow(c, m.arm <= 0 ? '#ff5a3a' : '#ffb44a', 12 + pl * 10);
    _circ(c, 0, 0, 11, '#2c2226', 3.2);
    _circ(c, -3, -3, 3.4, '#5a4a4e', 0);
    _circ(c, 0, 0, 5.5, m.arm <= 0 ? '#ff5a3a' : '#ffd76b', 2);
    _circ(c, -1.4, -1.4, 1.8, '#fff6d8', 0);
    c.restore();
    // fuse spark
    c.strokeStyle = '#cdbf9e'; c.lineWidth = 2.4; c.beginPath(); c.moveTo(3, -10); c.quadraticCurveTo(8, -16, 5, -20); c.stroke();
    _glow(c, '#ffe08a', 10); _circ(c, 5, -21, 2.4 + pl * 1.2, '#fff2c4', 1.2); _noGlow(c);
    if (m.arm <= 0) { c.globalAlpha = 0.35 + pl * 0.35; c.strokeStyle = '#ff5a3a'; c.lineWidth = 2.2; c.beginPath(); c.ellipse(0, 0, 22 + pl * 6, 14 + pl * 4, 0, 0, TAU); c.stroke(); }
    c.restore();
  }
  for (const z of zones) if (z.type === 'tentacle') drawTentacles(c, z, App.time);

  // ---- fx ----
  for (const f of fx) { if (f.type === 'crack' || f.type === 'rune' || f.type === 'shockwave' || f.type === 'footprint' || f.type === 'scratch') continue; drawFx(c, f); }
  for (const pt of parts) drawParticle(c, pt);
  c.restore();

  // ---- darkness overlay ----
  drawDarkness(c, W, H, Z, camX, camY, shakeX, shakeY);

  // ---- above-dark pass (world transform) ----
  c.save(); c.translate(W / 2 + shakeX, H / 2 + shakeY); c.scale(Z, Z); c.translate(-camX, -camY);
  drawWallTorches(c, App.time);
  /* v2.2.2 — 클리어된 방의 열린 문 방 문양(방 아이콘)을 어둠 위에 다시 그려 늘 선명히 보이게 */
  if (run.room && run.room.cleared && run.doors && run.room.type !== 'boss') {
    for (const d of run.doors) {
      c.save();
      /* v2.5.0 대형 방 — 문 엠블럼도 문과 같은 기준 좌표로 되돌려 방 배율만큼 확대한다 */
      const _S = ROOM.S, _cxb = d.x / _S;
      if (_S !== 1) { c.translate(d.x, 0); c.scale(_S, _S); c.translate(-_cxb, 0); }
      if (GFX.arch) { c.translate(_cxb, DOOR_Y + 4); c.scale(0.66, 0.66); c.translate(-_cxb, -(DOOR_Y + 4)); }
      drawDoorEmblem(c, _cxb, d.type, App.time, { hot: nearDoor && nearDoor.idx === d.idx, ey: 40 + 96 * .56 + Math.sin(App.time * 2.4 + _cxb) * 1.8 });
      c.restore();
    }
  }
  if (nearDoor) drawDoorPanel(c, nearDoor, App.time, nearDoor.idx);
  /* v2.2 어둠 속 공격 가독성 — 붉은 바닥 텔레그래프·예고선과 적 발광을 어둠 오버레이 위에 한 번 더 그린다 */
  for (const tg of telegraphs) drawTelegraph(c, tg, true);
  for (const e of enemies) {
    if (e.dead) continue;
    if (e.atkAnim > 0 || e.chargeT > 0) {
      const sprH = enemySprH(e), wk = e.chargeT > 0 ? 1 : clamp(1 - e.atkAnim / (e.def.windup || 0.4), 0, 1);
      const col = e.miniboss && e.def.col ? e.def.col : '#ff3a2a';
      c.save();
      _glow(c, '#ff3a2a', 18 + wk * 12);
      c.globalAlpha = 0.55 + wk * 0.4; c.strokeStyle = '#ff5a4a'; c.lineWidth = 3.4;
      c.beginPath(); c.ellipse(e.x, e.y - 2, e.r + 14 + wk * 6, (e.r + 14 + wk * 6) * 0.55, 0, 0, TAU); c.stroke();
      c.fillStyle = '#ff6a5a';
      const ey = e.y - sprH * 0.72, sp = Math.max(4, sprH * 0.045);
      c.beginPath(); c.arc(e.x - sp, ey, 2.6 + wk * 2.4, 0, TAU); c.fill();
      c.beginPath(); c.arc(e.x + sp, ey, 2.6 + wk * 2.4, 0, TAU); c.fill();
      c.restore(); _noGlow(c);
    }
  }
  const lr = lightRadius();
  // enemy eyes in darkness
  for (const e of enemies) {
    if (e.dead) continue;
    const d = Math.hypot(e.x - player.x, (e.y - 20) - (player.y - 24));
    if (d > lr * 0.9) {
      const sprH = enemySprH(e);
      const ey = e.y - sprH * (e.type === 'boss_flesh' ? 0.62 : e.type === 'boss_chain' ? 0.80 : e.type === 'boss_eye' ? 0.86 : e.type === 'boss_void' ? 0.88 : e.type === 'stalker' ? 0.74 : e.type === 'ghoul' ? 0.62 : 0.78);
      const col = e.cursed ? '#ff3a8a' : (e.elite ? '#ff6a3a' : '#ff2a22');
      const sp = Math.max(4, sprH * 0.04);
      c.save(); _glow(c, col, 12); c.fillStyle = col;
      c.beginPath(); c.arc(e.x - sp * (e.face || 1), ey, 2.2 + sprH * 0.022, 0, TAU); c.fill();
      c.beginPath(); c.arc(e.x + sp * (e.face || 1), ey, 2.2 + sprH * 0.022, 0, TAU); c.fill();
      c.restore();
    }
    // hp bar (visible enemies)
    if (d <= lr * 0.96 || e.boss || e.revealed > 0) {
      const w = Math.max(30, e.r * 2.2), y = e.y - enemySprH(e) - 12;
      if (!e.boss) {
        c.fillStyle = '#0a0709dd'; c.fillRect(e.x - w / 2 - 2, y - 2, w + 4, 8.5);
        c.fillStyle = e.cursed ? '#ff3a8a' : (e.elite ? '#ff8a4a' : '#d22a30'); c.fillRect(e.x - w / 2, y, w * clamp(e.hp / e.maxHp, 0, 1), 4.5);
        c.fillStyle = 'rgba(255,255,255,0.25)'; c.fillRect(e.x - w / 2, y, w * clamp(e.hp / e.maxHp, 0, 1), 1.5);
        if (e.cursed) {
          // 머리 위 엘리트 표식 — 접두어 이름 + 보랏빛 다이아 마크
          c.save(); c.font = 'bold 12px "Noto Serif CJK KR",Georgia,serif'; c.textAlign = 'center';
          const nm = e.name || '저주받은 자';
          c.lineWidth = 3.5; c.strokeStyle = '#0a0709'; c.strokeText(nm, e.x, y - 7); c.fillStyle = '#ff9ac0'; c.fillText(nm, e.x, y - 7);
          _glow(c, '#ff3a8a', 8); c.fillStyle = '#ffd76b'; c.beginPath(); c.moveTo(e.x, y - 34); c.lineTo(e.x + 5, y - 29); c.lineTo(e.x, y - 24); c.lineTo(e.x - 5, y - 29); c.closePath(); c.fill(); _noGlow(c);
          c.restore();
        }
      }
    }
  }
  // floating texts
  for (const t of texts) {
    const k = 1 - t.t / t.dur; c.save(); c.globalAlpha = clamp(k * 1.6, 0, 1);
    c.font = `bold ${t.big ? 19 : 14}px "Noto Serif CJK KR",Georgia,serif`; c.textAlign = 'center';
    c.lineWidth = 4; c.strokeStyle = '#0a0709'; c.strokeText(t.txt, t.x, t.y); c.fillStyle = t.col; c.fillText(t.txt, t.x, t.y); c.restore();
  }
  c.restore();

  // ---- screen-space overlays: fear / madness / hurt ----
  drawScreenFx(c, W, H);
}

/* v2.2 붉은 바닥 텔레그래프 — 원형 강타(slam) · 돌진 예고선(line). above=true 면 어둠 위에 발광 버전으로 다시 그린다 */
function drawTelegraph(c, tg, above) {
  if (tg.kind === 'none') return;
  const k = clamp(tg.t / tg.dur, 0, 1);
  c.save();
  if (tg.kind === 'line') {
    c.translate(tg.x, tg.y); c.rotate(tg.ang);
    if (above) _glow(c, '#ff3a2a', 14);
    c.globalAlpha = (above ? 0.46 : 0.28) + k * 0.36;
    c.fillStyle = '#8c141a';
    c.beginPath(); c.roundRect(0, -tg.w / 2, tg.len, tg.w, 10); c.fill();
    c.strokeStyle = '#070508'; c.lineWidth = 6; c.stroke();
    c.strokeStyle = above ? '#ff6a5a' : '#c2282f'; c.lineWidth = 3.4; c.stroke();
    c.setLineDash([18, 12]); c.strokeStyle = '#ffe0d8'; c.lineWidth = 2.4;
    c.beginPath(); c.moveTo(0, 0); c.lineTo(tg.len * (0.4 + k * 0.6), 0); c.stroke(); c.setLineDash([]);
    if (above) _noGlow(c);
  } else {
    if (above) _glow(c, '#ff3a2a', 16);
    c.globalAlpha = (above ? 0.34 : 0.22) + k * 0.34;
    c.fillStyle = '#7a1218'; c.beginPath(); c.ellipse(tg.x, tg.y, tg.r, tg.r * 0.72, 0, 0, Math.PI * 2); c.fill();
    c.globalAlpha = 0.9; c.strokeStyle = '#070508'; c.lineWidth = 7;
    c.beginPath(); c.ellipse(tg.x, tg.y, tg.r, tg.r * 0.72, 0, 0, Math.PI * 2); c.stroke();
    c.strokeStyle = above ? '#ff6a5a' : '#c2282f'; c.lineWidth = 3.6;
    c.beginPath(); c.ellipse(tg.x, tg.y, tg.r, tg.r * 0.72, 0, 0, Math.PI * 2); c.stroke();
    c.strokeStyle = '#ffe0d8'; c.lineWidth = 2.6;
    c.beginPath(); c.ellipse(tg.x, tg.y, tg.r * k, tg.r * 0.72 * k, 0, 0, Math.PI * 2); c.stroke();
    if (above) _noGlow(c);
  }
  c.restore();
}
function drawBossRing(c, r) {
  if (r.delay > 0) return;
  const key = waveKeyFor(r.col || '#ffd76b'), img = GFX[key] || GFX.fx_wave_gold || GFX.fx_wave_red; if (!img) return;
  // 잉크 외곽이 정확히 판정 외곽 r 에 닿도록 스프라이트 최대 반경 비율로 나눈다
  const D = r.r * 2 / (WAVE_FRAC[key] || 1.168), fade = clamp(1 - (r.r - 46) / (r.maxR - 46), 0, 1);
  c.save(); c.translate(r.x, r.y); c.scale(1, 0.64); c.rotate(r.t * 0.5);
  c.globalAlpha = clamp(0.55 + fade * 0.4, 0, 0.96);
  c.drawImage(img, -D / 2, -D / 2, D, D);
  c.restore();
}
function drawBeam(c, b) {
  const k = b.t, active = k >= b.warn;
  const a = active ? clamp(1 - (k - b.warn) / b.dur, 0, 1) : 0.5 + 0.4 * Math.sin(k * 30);
  c.save(); c.translate(b.x, b.y); c.rotate(b.ang);
  c.lineCap = 'round';
  if (!active) {
    // 위험 예고 — 가는 먹선 점선
    c.globalAlpha = 0.55 + 0.35 * Math.sin(k * 34);
    c.strokeStyle = '#0a0709'; c.lineWidth = 7; c.setLineDash([18, 12]); c.beginPath(); c.moveTo(0, 0); c.lineTo(b.len, 0); c.stroke();
    c.strokeStyle = b.col; c.lineWidth = 2.4; c.beginPath(); c.moveTo(0, 0); c.lineTo(b.len, 0); c.stroke();
  } else {
    // 먹선 외곽 + 셀 음영 레이저
    c.globalAlpha = a;
    c.strokeStyle = '#07050a'; c.lineWidth = b.w + 12; c.beginPath(); c.moveTo(0, 0); c.lineTo(b.len, 0); c.stroke();
    c.strokeStyle = b.col; c.lineWidth = b.w; c.beginPath(); c.moveTo(0, 0); c.lineTo(b.len, 0); c.stroke();
    c.strokeStyle = '#f2e4ff'; c.lineWidth = b.w * 0.3; c.beginPath(); c.moveTo(0, 0); c.lineTo(b.len, 0); c.stroke();
  }
  c.setLineDash([]); c.restore();
}

function drawZone(c, z) {
  c.save();
  const k = clamp(z.t / z.dur, 0, 1);
  const fade = k > 0.85 ? (1 - k) / 0.15 : 1;
  c.translate(z.x, z.y);
  const col = z.type === 'poison' ? '#6fbf5a' : z.type === 'plague' ? '#9bdc4a' : z.type === 'tentacle' ? '#7a4ad8' : z.type === 'brine' ? '#4fc6d0' : z.type === 'flesh' ? '#e0503a' : z.type === 'void' ? '#b48bff' : z.type === 'ember' ? '#ff8a3a' : z.type === 'sulfurfire' ? '#ff9a2e' : z.type === 'leechswarm' ? '#e04a5a' : z.type === 'bonetrap' ? '#e6dcc2' : '#ffe08a';
  // scaly ink-rimmed pool base
  c.globalAlpha = (z.type === 'plague' ? 0.5 : 0.42) * fade;
  const g = c.createRadialGradient(0, 0, z.r * 0.1, 0, 0, z.r);
  g.addColorStop(0, col + 'cc'); g.addColorStop(.62, col + '66'); g.addColorStop(1, '#0a0709aa');
  c.fillStyle = g; c.beginPath(); c.ellipse(0, 0, z.r, z.r * 0.72, 0, 0, TAU); c.fill();
  c.globalAlpha = 0.9 * fade;
  c.beginPath(); c.ellipse(0, 0, z.r, z.r * 0.72, 0, 0, TAU);
  c.strokeStyle = '#0a0709'; c.lineWidth = 8; c.stroke();
  c.strokeStyle = col; c.lineWidth = 3; c.stroke();
  c.globalAlpha = 0.55 * fade; c.strokeStyle = col; c.lineWidth = 1.6; c.setLineDash([10, 8]);
  c.beginPath(); c.ellipse(0, 0, z.r * 0.8, z.r * 0.57, 0, 0, TAU); c.stroke(); c.setLineDash([]);
  if (z.type === 'poison' || z.type === 'plague') {
    // bubbling toxic clouds with ink outline
    for (let i = 0; i < 8; i++) {
      const a = i * 1.7 + z.t * (i % 2 ? 1.1 : -0.9), rr = z.r * (0.22 + (i % 3) * 0.22);
      const bx = Math.cos(a) * rr, by = Math.sin(a) * rr * 0.72 - 6 - (i % 3) * 5;
      const bs = 10 + (i % 3) * 5 + Math.sin(z.t * 4 + i) * 2.5;
      c.globalAlpha = 0.72 * fade;
      c.beginPath(); c.arc(bx, by, bs, 0, TAU); c.fillStyle = col + 'aa'; c.fill(); _ink(c, 2.8); c.stroke();
      c.fillStyle = '#e6ffb8cc'; c.beginPath(); c.arc(bx - bs * 0.3, by - bs * 0.3, bs * 0.3, 0, TAU); c.fill();
    }
    // skull-ish bubble pop
    const pp = (z.t * 0.8) % 1; c.globalAlpha = (1 - pp) * 0.6 * fade;
    c.beginPath(); c.arc(Math.sin(z.t * 2) * z.r * 0.4, -20 - pp * 34, 5 + pp * 8, 0, TAU); c.fillStyle = '#d2ff8a'; c.fill(); _ink(c, 2); c.stroke();
  }
  if (z.type === 'holy') {
    c.globalAlpha = .5 * (1 - k); c.fillStyle = '#ffe08a'; c.fillRect(-12, -130, 24, 130);
  }
  /* v2.4.0 사슬 고문 화로 불티 장판 — 타오르는 숯덩이 + 불티 */
  if (z.type === 'ember') {
    for (let i = 0; i < 9; i++) {
      const a = i * 1.7 + z.t * 0.7, rr = z.r * (0.2 + (i % 4) * 0.19), bx = Math.cos(a) * rr, by = Math.sin(a) * rr * 0.7;
      const fl = 0.6 + 0.4 * Math.sin(z.t * 12 + i * 2.1);
      c.globalAlpha = 0.86 * fade; c.save(); _glow(c, '#ff6a1a', 10 + fl * 6);
      c.beginPath(); c.ellipse(bx, by, 7 + (i % 3) * 2, 4 + (i % 2) * 2, a, 0, TAU); c.fillStyle = '#ff8a2a'; c.fill(); _ink(c, 2); c.stroke();
      c.fillStyle = '#fff0a8'; c.beginPath(); c.arc(bx - 1, by - 1, 2 + fl, 0, TAU); c.fill(); c.restore();
    }
  }
  /* v2.5.7 유황 방화광 유황 불장판 — 3초간 타오르는 유황 화염 웅덩이 */
  if (z.type === 'sulfurfire') {
    for (let i = 0; i < 12; i++) {
      const a = i * 1.9 + z.t * 0.9, rr = z.r * (0.2 + (i % 4) * 0.18), bx = Math.cos(a) * rr, by = Math.sin(a) * rr * 0.7;
      const fl = 0.6 + 0.4 * Math.sin(z.t * 11 + i * 2.3);
      c.globalAlpha = 0.86 * fade; c.save(); _glow(c, '#ff7a1a', 12 + fl * 8);
      c.beginPath(); c.ellipse(bx, by, 10 + (i % 3) * 3, 5.5 + (i % 2) * 2.5, a, 0, TAU); c.fillStyle = i % 3 ? '#ff8a2a' : '#ffcf4a'; c.fill(); _ink(c, 2.2); c.stroke();
      c.fillStyle = '#fff2b0'; c.beginPath(); c.ellipse(bx - 1.5, by - 1.5, 2.4 + fl * 1.2, 1.6 + fl, 0, 0, TAU); c.fill(); c.restore();
    }
  }
  /* v2.4.0 피거머리 떼 — 붉은 장판 위를 꿈틀거리는 거머리들 */
  /* v2.5.3 백골 수집가 뼈가시 덫 — 사방으로 솟은 뼈가시들 */
  if (z.type === 'bonetrap') {
    for (let i = 0; i < 8; i++) {
      const a = i / 8 * TAU + 0.3, rr = z.r * (0.34 + (i % 2) * 0.26), bx = Math.cos(a) * rr, by = Math.sin(a) * rr * 0.7;
      const hh = 16 + (i % 3) * 5;
      c.globalAlpha = 0.94 * fade; c.save(); _glow(c, '#c9b98a', 6);
      _poly(c, [bx - 5, by + 2, bx, by - hh, bx + 5, by + 2], '#e6dcc2', 2.4);
      c.restore();
    }
  }
  if (z.type === 'leechswarm') {
    for (let i = 0; i < 10; i++) {
      const a = i / 10 * TAU + z.t * 1.1, rr = z.r * (0.34 + (i % 3) * 0.2), bx = Math.cos(a) * rr, by = Math.sin(a) * rr * 0.72;
      const wg = Math.sin(z.t * 9 + i * 1.7) * 5;
      c.globalAlpha = 0.92 * fade; c.save(); c.translate(bx, by); c.rotate(a + Math.PI / 2);
      c.strokeStyle = '#0a0709'; c.lineWidth = 8; c.lineCap = 'round'; c.beginPath(); c.moveTo(-8, 0); c.quadraticCurveTo(0, wg, 9, 0); c.stroke();
      c.strokeStyle = i % 2 ? '#c2282f' : '#e05a62'; c.lineWidth = 4.6; c.beginPath(); c.moveTo(-8, 0); c.quadraticCurveTo(0, wg, 9, 0); c.stroke();
      _circ(c, 9, 0, 2.4, '#ffd0c8', 1.2); c.restore();
    }
  }
  c.restore();
}
/* v2.5.8 — 촉수 고퀄 먹선·셀음영 스프라이트 다발 공용 렌더.
   kind 'void' = 심연술사 Q(fx_void_tentacles) / 'crimson' = 금서 서기관 Q(fx_crimson_tentacles).
   한 장의 고해상 스프라이트를 가로 띠 18줄로 잘라 줄마다 사인파로 좌우로 흔들어 꿈틀거림 + 호흡 스케일 + 기울기.
   지면 룬(fx_void_rune / fx_crimson_rune)은 rune fx 가 먼저 깐다. */
function drawTentacleCluster(c, x, y, R, age, dur, t, kind) {
  const img = kind === 'crimson' ? GFX.fx_crimson_tentacles : GFX.fx_void_tentacles;
  if (!img || !img.width) return;
  const grow = clamp(age / 0.30, 0, 1), ease = 1 - Math.pow(1 - grow, 3);
  const fade = clamp((dur - age) / 0.45, 0, 1);
  const ph = kind === 'crimson' ? 1.3 : 0;
  const br = 1 + 0.028 * Math.sin(t * 5.2 + ph);
  const sw = Math.sin(t * 2.6 + ph) * 0.035;
  const W = R * 1.86 * (0.62 + 0.38 * ease) * br, H = W * img.height / img.width;
  c.save();
  c.translate(x, y + R * 0.34);
  c.rotate(sw);
  c.globalAlpha *= fade;
  const N = 18, sh = img.height / N, dh = H / N;
  for (let i = 0; i < N; i++) {
    const u = i / N, s = 1 - u;                    // 위쪽(꼭대기)일수록 크게 흔들림
    const dx = Math.sin(t * 3.4 + u * 4.4 + ph) * W * 0.020 * s * s;
    c.drawImage(img, 0, u * img.height, img.width, Math.min(img.height - u * img.height, sh + 0.6), -W / 2 + dx, -H + i * dh, W, dh + 0.9);
  }
  c.restore();
}
function drawTentacles(c, z, t) {
  /* v2.5.8 심연술사 Q 「심연의 촉수」 — 구 코드 곡선·원형 도형 제거, fx_void_tentacles 고퀄 스프라이트 전용(지면 룬 fx_void_rune 위). */
  drawTentacleCluster(c, z.x, z.y, z.r, z.t, z.dur, t, 'void');
}

function drawHound(c, h) {
  c.save(); c.translate(h.x, h.y);
  _ell(c, 0, 2, 18, 6, '#00000099', 0);
  const bob = Math.sin(App.time * 9 + h.r) * 1.2;
  c.translate(0, -12 + bob);
  c.scale((h.target && h.target.x < h.x) ? -1 : 1, 1);
  _glow(c, '#ff3a3a', 12);
  // body with ink outline + crimson cel shading
  _ell(c, 0, 0, 17, 9, '#6a1620', 3.4);
  c.fillStyle = '#a8282e'; c.beginPath(); c.ellipse(2, -3, 12, 4.5, 0, 0, TAU); c.fill();
  _poly(c, [-16, -4, -30, -12, -24, -2, -32, 2, -16, 4], '#6a1620', 3);
  _poly(c, [-24, -8, -31, -12, -26, -5], '#ff7a4a', 1.6);
  _circ(c, 15, -4, 8, '#6a1620', 3.2); _poly(c, [13, -11, 15, -19, 19, -11], '#6a1620', 2.4);
  _circ(c, 18, -5, 2.6, '#ffe0a0', 0); c.fillStyle = '#1a0508'; c.beginPath(); c.arc(18.8, -5, 1.1, 0, TAU); c.fill();
  // jaws
  const open = h.biteT > 0 ? 6 : 2;
  _poly(c, [20, -1, 27, -1 + open, 21, 3 + open * .5], '#e6dcc2', 1.6);
  _poly(c, [20, 3, 26, 4 + open * .5, 19, 6], '#e6dcc2', 1.6);
  _noGlow(c);
  // legs
  for (const lx of [-10, -4, 6, 12]) { c.beginPath(); c.moveTo(lx, 5); c.lineTo(lx + Math.sin(App.time * 14 + lx) * 3, 15); _ink(c, 4.6); c.stroke(); c.strokeStyle = '#8a2028'; c.lineWidth = 2; c.stroke(); }
  c.restore();
}
/* ============================================================
   PROJECTILES — ink-outlined silhouettes + trails per weapon type
   ============================================================ */
function drawProjectile(c, p) {
  const col = p.col || '#ffe0a0';
  const sh = PROJ_SHAPE[p.type] || { k: 'circle', r: p.r || 7 };
  c.save(); c.translate(p.x, p.y); c.rotate(p.ang);
  if (p.team === 'e') {
    // v2.1 A안 피격 피드백 — 내구도가 깎인 탄은 작아지고 금이 간다
    const damaged = !!(p.maxDurability && p.durability < p.maxDurability);
    if (damaged) { const k = p.durability <= 1 ? 0.74 : 0.87; c.scale(k, k); c.globalAlpha = 0.93; }
    if (p.type === 'acid') {
      const R = sh.r;
      _glow(c, '#a0e04a', 14);
      _circ(c, 0, 0, R - 1.6, '#7bc03a', 3.2);
      _circ(c, -R * 0.25, -R * 0.25, R * 0.42, '#d2ff8a', 0);
      _circ(c, R * 0.34, R * 0.26, R * 0.18, '#3a6a1a', 0);
      _circ(c, -R * 0.42, R * 0.38, R * 0.13, '#e6ffb8', 0);
    } else if (p.type === 'chain') {
      // iron hook with chain tail — 판정 상자(fwd/back/hw) 안쪽으로만 그린다
      _glow(c, '#ff3a3a', 12);
      c.strokeStyle = '#0a0709'; c.lineWidth = 7; c.beginPath(); c.arc(0, 0, 10.3, 0.4, 3.4); c.stroke();
      c.strokeStyle = '#8a8f96'; c.lineWidth = 4.2; c.stroke();
      _rr(c, -21.2, -3, 13.5, 6, 3, '#5a5d68', 2.2);
      _circ(c, -2.6, -2.2, 3.2, '#ff9a8a', 0);
      _poly(c, [2.2, -9.4, 12.6, 0, 2.2, 9.4, 5.0, 0], '#a41c26', 2.2);
    } else if (p.type === 'eye') {
      const R = sh.r;
      _glow(c, '#ff3a4a', 10);
      _circ(c, 0, 0, R - 1.5, '#e6d8cc', 3);
      _circ(c, R * 0.14, 0, R * 0.5, '#b0202a', 1.8);
      _circ(c, R * 0.14, 0, R * 0.24, '#12060a', 0);
      c.strokeStyle = '#7a1418'; c.lineWidth = 1.4; c.beginPath(); c.moveTo(-R * 0.7, -R * 0.36); c.lineTo(-R * 0.28, -R * 0.14); c.moveTo(-R * 0.7, R * 0.36); c.lineTo(-R * 0.28, R * 0.14); c.stroke();
      _noGlow(c);
    } else if (p.type === 'gold') {
      const R = sh.r;
      _glow(c, '#e6a83a', 9);
      _circ(c, 0, 0, R - 1.5, '#d9a53a', 3);
      _circ(c, 0, 0, R * 0.48, '#6a4210', 1.6);
      _circ(c, -R * 0.28, -R * 0.3, R * 0.2, '#fff2b0', 0);
      _noGlow(c);
    } else {
      // crimson spirit bolt with horns — 판정 상자 안쪽
      const F = sh.fwd, B = sh.back, HW = sh.hw;
      _glow(c, '#ff3a5a', 14);
      c.beginPath(); c.moveTo(-B + 1.5, 0); c.quadraticCurveTo(0, -HW + 1.3, F - 1.5, 0); c.quadraticCurveTo(0, HW - 1.3, -B + 1.5, 0); c.closePath();
      c.fillStyle = '#c2374a'; c.fill(); _ink(c, 3); c.stroke();
      _circ(c, -1, 0, HW * 0.42, '#ff8a9a', 0);
      _circ(c, -3.5, -3.2, HW * 0.17, '#fff0e8', 0);
      _poly(c, [F * 0.1, -HW * 0.74, F * 0.55, -HW * 0.9, F * 0.35, -HW * 0.44], '#5a0c16', 2);
      _poly(c, [F * 0.1, HW * 0.74, F * 0.55, HW * 0.9, F * 0.35, HW * 0.44], '#5a0c16', 2);
    }
    if (damaged) {
      c.globalAlpha = 0.95; c.lineCap = 'round'; c.lineJoin = 'round';
      c.strokeStyle = '#fff2c4'; c.lineWidth = 1.7;
      c.beginPath(); c.moveTo(-5, -5); c.lineTo(-1.5, -1); c.lineTo(-3.5, 2.5); c.lineTo(1.5, 5); c.stroke();
      c.strokeStyle = '#0a0709'; c.lineWidth = 0.7; c.stroke();
    }
    c.restore(); return;
  }
  // ---- player projectiles — 실루엣 외곽 = PROJ_SHAPE 판정 도형 ----
  const rar = p.rarity || 0;
  _glow(c, col, rar >= 2 ? 15 : 9);
  switch (p.type) {
    case 'pellet': {
      const F = sh.fwd, B = sh.back, HW = sh.hw;
      _poly(c, [-B + 1.3, -HW + 0.9, F - 3.8, -HW + 1.1, F - 1.1, 0, F - 3.8, HW - 1.1, -B + 1.3, HW - 0.9, -B + 2.5, 0], '#ffe6a8', 1.8);
      _circ(c, 2, 0, 1.9, '#fffbe8', 0);
      break;
    }
    case 'throwing_axes': {
      /* v2.1 투척 도끼 — 현재 장착한 투척 도끼의 등급(진화 외형·색·초월 문양)과 저주 오라를 그대로 안고 회전하며 날아간다 */
      const k = 0.46;
      c.save(); c.rotate(p.spin * 1.6);
      const csCfg = (p.curse && typeof CURSES !== 'undefined') ? CURSES[p.curse] : null;
      if (csCfg) {
        c.save(); _glow(c, csCfg.col, 14);
        c.fillStyle = csCfg.col + '2e'; c.beginPath(); c.arc(0, 0, 17, 0, TAU); c.fill();
        c.globalAlpha = 0.85; c.strokeStyle = csCfg.col; c.lineWidth = 1.6; c.setLineDash([4, 4]);
        c.beginPath(); c.arc(0, 0, 16.4, p.spin * 2.2, p.spin * 2.2 + TAU); c.stroke();
        c.restore();
      }
      c.scale(k, k);
      drawWeaponShape(c, 'throwing_axes', rar, p.spin * 0.5, { center: true, k: 1.22 });
      c.restore();
      break;
    }
    case 'harpoon': {
      const F = sh.fwd, B = sh.back, HW = sh.hw;
      _rr(c, -B + 1.3, -2.6, 40, 5.2, 2, '#5a4030', 2.6);
      _poly(c, [13, 0, F - 1.5, -8.5, 23, 0, F - 1.5, 8.5], '#9aa8b8', 3);
      _poly(c, [6, -3, 12, -HW + 1.5, 15, -3], '#9aa8b8', 2.2);
      _poly(c, [6, 3, 12, HW - 1.5, 15, 3], '#9aa8b8', 2.2);
      for (let i = 0; i < 3; i++) _circ(c, -12 - i * 6, 0, 3.4, '#8a8f96', 2);
      break;
    }
    case 'musket': {
      const F = sh.fwd, B = sh.back, HW = sh.hw;
      _rr(c, -26, -4, 34, 8, 4, '#8a6a3c', 3);
      _poly(c, [6, -HW + 1.5, F - 1.3, 0, 6, HW - 1.5], '#fff6d8', 2.6);
      _rr(c, -18, -1.6, 22, 3.2, 1.5, '#fffbe8', 0);
      break;
    }
    case 'wall_longbow': {
      /* v2.6.5 성벽의 장궁 화살 — 긴 강철 촉 · 목간 자루 · 깃털. 차지할수록 커지고 풀차지엔 금빛 촉광 + 잔상 */
      const F = sh.fwd, B = sh.back, HW = sh.hw;
      const ck = p.chargeK || 0;
      if (ck >= 0.5) { c.save(); c.globalAlpha = 0.32 + ck * 0.34; c.strokeStyle = ck >= 0.92 ? '#ffd27a' : '#cfd4da'; c.lineWidth = 1.8 + ck * 1.4; c.lineCap = 'round'; c.beginPath(); c.moveTo(-F - 14 - ck * 34, 0); c.lineTo(-F + 6, 0); c.stroke(); c.restore(); }
      c.save(); c.scale(1 + ck * 0.34, 1 + ck * 0.22);
      _rr(c, -B + 2, -1.9, (F - 6) + (B - 2), 3.8, 1.6, '#6a4a2a', 2);
      _poly(c, [F - 13, -4.8, F - 1.2, 0, F - 13, 4.8, F - 8.4, 0], '#dfe2e8', 2.1);
      _poly(c, [-B + 1.6, -1.8, -B + 9.5, -HW + 0.6, -B + 11.5, -1.5], '#e2dcc8', 1.4);
      _poly(c, [-B + 1.6, 1.8, -B + 9.5, HW - 0.6, -B + 11.5, 1.5], '#e2dcc8', 1.4);
      _circ(c, -B + 13, 0, 1.6, '#c83a32', 0);
      if (ck >= 0.5) { _glow(c, '#ffe6a0', 8 + ck * 8); _circ(c, F - 9, 0, 1.8 + ck * 1.6, ck >= 0.92 ? '#fff2c4' : '#ffe2a0', 0); _noGlow(c); }
      c.restore();
      break;
    }
    case 'crossbow': {
      const F = sh.fwd, B = sh.back, HW = sh.hw;
      _poly(c, [-18, -2.6, 16, -3.4, F - 1.5, 0, 16, 3.4, -18, 2.6], '#7a6aa8', 3);
      _poly(c, [-17, -2, -B + 1.0, -HW + 1.5, -16, -2], '#6a5a98', 2);
      _poly(c, [-17, 2, -B + 1.0, HW - 1.5, -16, 2], '#6a5a98', 2);
      _circ(c, 8, 0, 2.4, '#e0ceff', 0);
      break;
    }
    case 'bone_staff': {
      const R = sh.r;
      _circ(c, 0, 0, 10.5, '#241a3c', 3);
      _circ(c, 1.5, -1, 8.0, '#d9cdb2', 2.6);
      _circ(c, -1.0, -1.5, 2.1, '#1a0f14', 0); _circ(c, 4.0, -1.5, 2.1, '#1a0f14', 0);
      _glow(c, '#b48bff', 12); _circ(c, -1.0, -1.5, 1.1, '#e0ceff', 0); _circ(c, 4.0, -1.5, 1.1, '#e0ceff', 0); _glow(c, col, 12);
      c.strokeStyle = col; c.lineWidth = 2.2; c.lineCap = 'round';
      for (let i = 0; i < 3; i++) { c.beginPath(); c.moveTo(-10, -4 + i * 4); c.quadraticCurveTo(-11.5, -5 + i * 4, -12.8, -3 + i * 4); c.stroke(); }
      break;
    }
    case 'grimoire': {
      const R = sh.r;
      _circ(c, 0, 0, 8.3, '#8c1420', 3);
      _circ(c, 0, 0, 5.3, '#ff5a5a', 0);
      _circ(c, -1.4, -1.4, 2.3, '#fff0e8', 0);
      c.strokeStyle = '#c2282f'; c.lineWidth = 2; c.lineCap = 'round';
      for (let i = 0; i < 2; i++) { c.beginPath(); c.moveTo(-8.5, -2.6 + i * 5.2); c.lineTo(-10.4, -2.0 + i * 5.2); c.stroke(); }
      break;
    }
    case 'tarot': {
      c.save(); c.rotate(p.spin * 0.9);
      _rr(c, -8.8, -12.8, 17.6, 25.6, 2.5, '#2c1a3a', 2.8);
      _rr(c, -5.8, -9.8, 11.6, 19.6, 1.5, '#cdb98f', 1.8);
      _circ(c, 0, 0, 3.4, '#c2282f', 1.6);
      c.beginPath(); c.moveTo(-4, -7); c.lineTo(4, -7); c.moveTo(-4, 7); c.lineTo(4, 7); c.strokeStyle = '#5a2a3a'; c.lineWidth = 1.2; c.stroke();
      c.restore();
      break;
    }
    case 'coin': {
      const R = sh.r;
      c.rotate(p.spin * 2.2);
      _circ(c, 0, 0, R - 1.5, '#c98a1e', 3);
      const cg = c.createRadialGradient(-2, -2, 1, 0, 0, R - 1.5);
      cg.addColorStop(0, '#fff2b0'); cg.addColorStop(.55, '#ffd76b'); cg.addColorStop(1, '#b07a1c');
      c.fillStyle = cg; c.beginPath(); c.arc(0, 0, R - 2.6, 0, TAU); c.fill();
      _circ(c, 0, 0, R * 0.44, '#9c6c1c', 1.4);
      c.fillStyle = '#fff6d0'; c.beginPath(); c.ellipse(-R * 0.32, -R * 0.38, R * 0.26, R * 0.15, -0.6, 0, TAU); c.fill();
      break;
    }
    case 'horn_cannon': {
      /* v2.4.0 비명의 나팔포 — 점점 넓어지는 붉은 음파 고리 */
      const R = p.r || sh.r || 15;
      _glow(c, '#ff3a5a', 16);
      c.beginPath(); c.arc(0, 0, R, 0, TAU); c.fillStyle = 'rgba(255,58,90,0.16)'; c.fill();
      _ink(c, 8); c.beginPath(); c.arc(0, 0, R, 0, TAU); c.stroke();
      c.strokeStyle = '#ff4a5a'; c.lineWidth = 4.4; c.beginPath(); c.arc(0, 0, R, 0, TAU); c.stroke();
      c.strokeStyle = '#ffb0b8'; c.lineWidth = 1.8; c.beginPath(); c.arc(0, 0, R * 0.72, 0, TAU); c.stroke();
      c.strokeStyle = '#8c1c24'; c.lineWidth = 2.2; c.beginPath(); c.arc(0, 0, R * 0.46, 0, TAU); c.stroke();
      _circ(c, -R * 0.18, -R * 0.16, Math.max(2, R * 0.14), '#ffd0c8', 0);
      break;
    }
    case 'kaleidoscope': {
      /* v2.4.0 굴절 만화경 — 회전하는 프리즘 결정체 */
      c.save(); c.rotate(p.spin * 1.6);
      _glow(c, '#8fe8ff', 14);
      _poly(c, [0, -15, 12, -4, 7, 13, -7, 13, -12, -4], '#8fe8ff', 3);
      _poly(c, [0, -15, 12, -4, 0, 2], '#e6fbff', 1.8);
      _poly(c, [0, -15, -12, -4, 0, 2], '#ff8ad8', 1.8);
      _poly(c, [0, 2, 7, 13, -7, 13], '#5aa8d8', 1.8);
      _circ(c, 0, -2, 3.2, '#ffffff', 0);
      c.restore();
      break;
    }
    case 'leech_hive': {
      /* v2.4.0 기생 혈포대 — 꿈틀거리며 날아가는 피거머리 */
      const wg = Math.sin(p.spin * 2.4 + (p.seed || 0)) * 5;
      _glow(c, '#e04a5a', 10);
      c.strokeStyle = '#0a0709'; c.lineWidth = 13; c.lineCap = 'round';
      c.beginPath(); c.moveTo(-14, 0); c.quadraticCurveTo(0, wg, 15, 0); c.stroke();
      c.strokeStyle = '#c2282f'; c.lineWidth = 8.5; c.beginPath(); c.moveTo(-14, 0); c.quadraticCurveTo(0, wg, 15, 0); c.stroke();
      c.strokeStyle = '#ff8a8a'; c.lineWidth = 2.4; c.beginPath(); c.moveTo(-11, -2); c.quadraticCurveTo(0, wg - 2, 12, -1); c.stroke();
      _circ(c, 15, 0, 4.4, '#e05a62', 2.4); _circ(c, 16.4, -1.2, 1.2, '#fff0e8', 0);
      _circ(c, -15, 0, 2.2, '#c2282f', 1.4);
      break;
    }
    case 'gatling': {
      /* v2.4.0 태엽 개틀링 — 짧은 예광탄 */
      const F = sh.fwd, B = sh.back, HW = sh.hw;
      _glow(c, '#ffd76b', 8);
      _poly(c, [-B + 1.2, -HW + 0.7, F - 2.6, -HW + 0.8, F - 0.6, 0, F - 2.6, HW - 0.8, -B + 1.2, HW - 0.7, -B + 2.2, 0], '#ffe08a', 1.8);
      _rr(c, -B, -1.1, 12, 2.2, 1.1, '#ffd76b', 0);
      _circ(c, 3.5, 0, 1.6, '#fffbe8', 0);
      break;
    }
    case 'halo_wheel': {
      /* v2.5.9 성흔의 만다라 광륜 — 회전하는 황금 성흔 고리 (w_halo_wheel 스프라이트) */
      c.save(); c.rotate(p.spin * 2.6);
      const himg = GFX.w_halo_wheel;
      _glow(c, '#ffe08a', 14);
      if (himg) { const hh = 46, hw = hh * himg.width / himg.height; c.drawImage(himg, -hw * 0.5, -hh * 0.5, hw, hh); }
      else { _circ(c, 0, 0, 14, '#ffd76b', 3); _circ(c, 0, 0, 5, '#fff6d0', 0); }
      c.restore();
      break;
    }
    case 'chakram': {
      /* v2.5.3 혈월 차크람 · 혈월 분열 난무 — 회전하는 핏빛 초승달 톱니 고리 */
      const RR = p.r || 17;
      c.save(); c.rotate(p.spin * 1.25);
      _glow(c, '#ff3a4a', p.qChild ? 14 : 10);
      c.beginPath(); c.arc(0, 0, RR - 1.2, 0, TAU); c.strokeStyle = '#0a0709'; c.lineWidth = 7.2; c.stroke();
      c.strokeStyle = '#b8b2b8'; c.lineWidth = 3.8; c.stroke();
      c.strokeStyle = '#e6e0e4'; c.lineWidth = 1.4; c.beginPath(); c.arc(0, 0, RR - 2.6, -2.5, -0.8); c.stroke();
      c.fillStyle = '#c2282f'; c.beginPath(); c.arc(0, 0, RR - 1.2, 0, TAU); c.lineWidth = 1.6; c.strokeStyle = '#ff3a4a'; c.setLineDash([3.2, 3.4]); c.stroke(); c.setLineDash([]);
      for (let k = 0; k < 8; k++) {
        const a = k / 8 * TAU;
        c.save(); c.rotate(a);
        _poly(c, [RR - 3.4, -3.6, RR + 5.6, 0, RR - 3.4, 3.6], '#cfc8cc', 2.2);
        c.restore();
      }
      _circ(c, 0, 0, 2.2, '#ffd0d0', 0);
      c.restore();
      break;
    }
    case 'bone_boomerang': {
      /* v2.5.3 뼈톱 부메랑 — 회전하는 뼈+톱니 초승달 */
      c.save(); c.rotate(p.spin * 1.5);
      _glow(c, '#e6dcc2', 8);
      const rr = p.r || 17;
      c.beginPath(); c.arc(0, 0, rr + 2, -2.3, 0.6); c.strokeStyle = '#0a0709'; c.lineWidth = 8.2; c.stroke();
      c.strokeStyle = '#e6dcc2'; c.lineWidth = 4.8; c.stroke();
      c.strokeStyle = '#b0a48a'; c.lineWidth = 1.6; c.beginPath(); c.arc(0, 0, rr + 2, -1.9, 0.1); c.stroke();
      c.fillStyle = '#c2282f';
      for (let k = 0; k < 4; k++) { const a = -1.9 + k * 0.52; _poly(c, [Math.cos(a) * (rr + 2) + 4, Math.sin(a) * (rr + 2), Math.cos(a + 0.16) * (rr + 8), Math.sin(a + 0.16) * (rr + 8), Math.cos(a + 0.26) * (rr + 2), Math.sin(a + 0.26) * (rr + 2)], '#e6dcc2', 1.8); }
      _circ(c, -4, 3, 2.4, '#c2282f', 0);
      c.restore();
      break;
    }
    case 'revolver': default: {
      const F = sh.fwd, B = sh.back, HW = sh.hw;
      _poly(c, [-15, -HW + 1.8, 4, -HW + 1.7, F - 1.4, 0, 4, HW - 1.7, -15, HW - 1.8, -9, 0], col, 2.8);
      _circ(c, 4.5, 0, 2.4, '#fffbe8', 0);
      _rr(c, -B + 0.8, -1.4, 14.5, 2.8, 1.4, col, 1.6);
      break;
    }
  }
  c.restore();
}

/* ============================================================
   v1.0.0 VFX — 단일 화풍: 먹선 + 셀음영 스프라이트 전용.
   구버전 코드 도형 이펙트(반투명 원호 밴드·원형 충격파 스트로크·사각 파편·얇은 선 궤적) 전부 제거.
   ============================================================ */
function fxSprite(c, key, x, y, w, h, rot, alpha) {
  const img = (typeof key === 'string') ? GFX[key] : key; if (!img) return false;
  c.save(); c.translate(x, y); if (rot) c.rotate(rot);
  c.globalAlpha *= (alpha == null ? 1 : alpha);
  c.drawImage(img, -w / 2, -h / 2, w, h);
  c.restore(); return true;
}
const WAVE_FRAC = { fx_wave_red: 1.074, fx_wave_gold: 1.168, fx_wave_steel: 1.095, fx_wave_violet: 1.147 };
function waveKeyFor(col) {
  const s = (col || '').toLowerCase();
  if (s === '#ffb14a' || s === '#ffd76b' || s === '#ffe08a' || s === '#ffcf5a' || s === '#ffcf6e' || s === '#ffe6a8' || s === '#ffb648') return 'fx_wave_gold';
  if (s === '#b48bff' || s === '#9a6bff' || s === '#c3a8ff' || s === '#c59bff' || s === '#e0d8ff' || s === '#d9a0ff' || s === '#cdb6ff' || s === '#9a5cff') return 'fx_wave_violet';
  if (s === '#d6dae0' || s === '#bfe0ff' || s === '#c9c9c9' || s === '#9fd6e8' || s === '#5ad1e8' || s === '#bdf2ff' || s === '#e0ceff') return 'fx_wave_steel';
  return 'fx_wave_red';
}
/* v2.6.4 자정의 12연타 — 바닥 칼끝 긁힘 선 스프라이트(먹선 + 황동/강철 선 + 흰 심) 1회 생성 캐시 */
const _scratchCache = {};
function _makeScratchImg(col) {
  const cv = document.createElement('canvas'); cv.width = 144; cv.height = 18;
  const c = cv.getContext('2d');
  const poly = (pts, fill) => { c.beginPath(); pts.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); c.fillStyle = fill; c.fill(); };
  poly([[0, 9], [8, 3.5], [132, 5.6], [144, 9], [130, 12.4], [8, 14.5]], 'rgba(12,10,8,0.9)');
  poly([[2, 9], [9, 5.6], [130, 7], [138, 9], [128, 11], [9, 12.4]], col);
  poly([[6, 9], [12, 7.6], [126, 8.2], [134, 9], [124, 9.6], [12, 10.2]], 'rgba(255,248,224,0.92)');
  return cv;
}
function scratchSprite(col) { const k = col || '#f0d68a'; return _scratchCache[k] || (_scratchCache[k] = _makeScratchImg(k)); }
/* v2.6.5 성벽의 화살비 — 낙하 화살 스프라이트(먹선 + 셀음영 · 강철 화살촉 + 자루 + 깃털) 1회 생성 캐시. 색 = 깃털·실(붉은 #c83a32 / 강철 #d6dae0) */
const _arrowFallCache = {};
function _makeArrowFallImg(col) {
  const cv = document.createElement('canvas'); cv.width = 24; cv.height = 112;
  const c = cv.getContext('2d'); c.lineJoin = 'round'; c.lineCap = 'round';
  /* 목간 자루 (먹 외곽 + 나무 하이라이트) */
  _rr(c, 9.4, 18, 5.2, 82, 2.4, '#6a4a2a', 3);
  c.fillStyle = 'rgba(232,216,180,0.30)'; c.fillRect(11.0, 22, 1.5, 70);
  c.fillStyle = 'rgba(8,6,7,0.38)'; c.fillRect(13.2, 22, 1.2, 70);
  /* 강철 화살촉 — 아래(+y)를 향한다 */
  _poly(c, [3, 96, 12, 110, 21, 96, 12, 91.5], '#e9ecf0', 2.6);
  c.fillStyle = 'rgba(10,8,7,0.36)'; c.beginPath(); c.moveTo(12, 94); c.lineTo(12, 108.5); c.lineTo(20.2, 96); c.closePath(); c.fill();
  /* 깃털 두 장 — 화살 색 */
  _poly(c, [9.4, 18, 1.6, 29, 2.6, 43, 9.4, 34], col, 2.2);
  _poly(c, [14.6, 18, 22.4, 29, 21.4, 43, 14.6, 34], col, 2.2);
  c.strokeStyle = 'rgba(10,8,7,0.5)'; c.lineWidth = 1.1;
  c.beginPath(); c.moveTo(6.6, 22); c.lineTo(5.8, 38); c.moveTo(17.4, 22); c.lineTo(18.2, 38); c.stroke();
  /* 붉은 실 매듭 */
  _circ(c, 12, 87, 1.9, '#c83a32', 1.2);
  return cv;
}
function arrowFallSprite(col) { const k = col || '#d6dae0'; return _arrowFallCache[k] || (_arrowFallCache[k] = _makeArrowFallImg(k)); }
function drawFx(c, f) {
  const k = clamp(f.t / f.dur, 0, 1);
  c.save();
  // 실제 판정 도형과 이펙트 외곽을 1:1로 묶는 월드 공간 클립 (필요한 스킬에만 지정)
  if (f.clipR) { c.beginPath(); c.arc(f.clipX != null ? f.clipX : f.x, f.clipY != null ? f.clipY : f.y, f.clipR, 0, TAU); c.clip(); }
  else if (f.clipSec) { const cs = f.clipSec; c.save(); c.translate(cs.x, cs.y); c.rotate(cs.aim); c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, cs.range, -cs.arc / 2, cs.arc / 2); c.closePath(); c.clip(); c.restore(); }
  if (f.type === 'footprint') {
    // v2.0 묵직한 발자국 자국 — 층별 먼지·물결·핏자국·재·공허 자국 (바닥에 서서히 바랜다)
    const fade0 = k < 0.6 ? 1 : (1 - k) / 0.4;
    c.translate(f.x, f.y); c.rotate(f.rot || 0); c.scale(1, 0.55);
    c.globalAlpha = fade0 * 0.62; c.fillStyle = f.col || '#4a3f38';
    c.beginPath(); c.ellipse(0, 0, 6.4, 3.6, 0, 0, TAU); c.fill();
    c.lineWidth = 1.4; c.strokeStyle = 'rgba(8,5,8,' + (0.7 * fade0).toFixed(3) + ')'; c.stroke();
    c.globalAlpha = fade0 * 0.5; c.fillStyle = 'rgba(255,235,215,0.35)';
    c.beginPath(); c.ellipse(-1.4, -1.1, 2.2, 1.1, 0, 0, TAU); c.fill();
  } else if (f.type === 'slash') {
    /* 무기별 먹선+핏빛 브러시 검기 — 판정 섹터(반지름 range, ±arc/2)와 외곽이 정확히 일치.
       휘두르는 근접 무기는 손의 궤적 방향(dir)을 따라 초승달 호가 쓸려 나가듯 진행하고,
       둔기(blunt)는 내려찍기/충격파 이펙트를 그대로 유지한다. */
    const wt = f.wtype || 'greatsword', style = f.style || (WEAPON_FX[wt] ? WEAPON_FX[wt].style : 'greatsword');
    c.translate(f.x, f.y); c.rotate(f.aim);
    const ease = 1 - Math.pow(1 - k, 2.4), alpha = Math.pow(1 - k, 0.7);
    const spr = slashSpriteFor(style, f.arc);
    if (spr && !spr.fallback) {
      const sc = f.range / spr.Rp, A = f.arc / 2, dir = (f.dir || 1) < 0 ? -1 : 1;
      const isSwing = !!(SLASH_STYLE[style] && SLASH_STYLE[style].crescent);
      const wide = f.arc > Math.PI * 1.02, wrot = wide ? Math.max(0, A - Math.PI / 2 - 0.06) : 0;
      const rots = wide ? [-wrot, 0, wrot] : [0];   // v2.4.0 넓은 호(대낫·원무)는 반평면 스프라이트를 3겹 회전해 채운다
      c.save();
      if (dir < 0) c.scale(1, -1);
      for (const rr of rots) {
        c.save();
        if (rr) c.rotate(rr);
        if (isSwing && f.reveal !== 0 && !wide) {
          // 휘두름 시간(swingDur)에 맞춰 호가 시작(-A)에서 끝(+A)까지 쓸려 나간다
          const sd = Math.max(0.05, f.swingDur || f.dur * 0.7);
          const kk = clamp((f.t / sd - 0.15) / 0.85, 0, 1);
          const rev = clamp((1 - Math.pow(1 - kk, 2.4)) * 1.04, 0, 1);
          if (rev < 1) {
            c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, f.range * 1.01 + 1, -A, -A + f.arc * rev); c.closePath(); c.clip();
          }
        }
        c.globalAlpha = Math.min(1, alpha * (f.over ? 0.72 : 0.96));
        c.drawImage(spr.canvas, -spr.ox * sc, -spr.oy * sc, spr.w * sc, spr.h * sc);
        if (!f.over) {
          const e2 = 0.45 + 0.46 * ease;
          c.save(); c.globalAlpha = alpha * 0.3; c.scale(e2, e2);
          c.drawImage(spr.canvas, -spr.ox * sc, -spr.oy * sc, spr.w * sc, spr.h * sc);
          c.restore();
        }
        c.restore();
      }
      c.restore();
    } else {
      const img = GFX.fx_brush_slash;
      if (img) {
        c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, f.range, -f.arc / 2, f.arc / 2); c.closePath(); c.clip();
        const D = f.range * 2.6; c.globalAlpha = alpha; c.drawImage(img, -D * 0.06, -D / 2, D, D);
      }
    }
  } else if (f.type === 'execSlam') {
    const ease = 1 - Math.pow(1 - k, 2.2), alpha = Math.pow(1 - k, 0.85);
    const img = GFX.fx_guillotine;
    if (img) { const H = 240 * (0.72 + 0.34 * ease), W = H * img.width / img.height; fxSprite(c, 'fx_guillotine', f.x, f.y - 16 * (1 - ease), W, H, 0, alpha); }
    fxSprite(c, 'fx_wave_red', f.x, f.y + 8, 200 * (0.5 + 0.5 * ease), 130 * (0.5 + 0.5 * ease), 0, alpha * 0.8);
  } else if (f.type === 'hit') {
    const s = f.s || 1, hk = f.k || 'slash'; let hh = 48 * s * (0.7 + 0.55 * k), wf = 1.18;
    if (hk === 'pierce') { wf = 0.6; hh *= 1.25; }
    else if (hk === 'blunt') { wf = 1.02; }
    else if (hk === 'lash') { wf = 1.65; hh *= 0.7; }
    else if (hk === 'gun') { wf = 0.96; hh *= 0.84; }
    else if (hk === 'bolt') { wf = 0.7; hh *= 1.15; }
    else if (hk === 'arcane') { wf = 1.08; hh *= 0.94; }
    else if (hk === 'flame') { wf = 1.24; hh *= 0.88; }
    const a0 = Math.min(1, (1 - k) * 1.2), rot0 = (f.x * 1.7) % TAU;
    fxSprite(c, 'fx_hit', f.x, f.y, hh * wf, hh, rot0, a0);
    if (hk === 'blunt' && k < 0.7) fxSprite(c, 'fx_wave_steel', f.x, f.y, hh * 1.0, hh * 0.68, 0, a0 * 0.7);
    if (hk === 'arcane' && k < 0.7) fxSprite(c, 'fx_hit', f.x, f.y, hh * wf * 0.5, hh * 0.5, -rot0, a0 * 0.6);
    if (hk === 'pierce' || hk === 'bolt') fxSprite(c, 'fx_hit', f.x, f.y, hh * wf * 0.55, hh * 0.55, rot0 + 1.2, a0 * 0.55);
  } else if (f.type === 'explosion') {
    const p = 0.34 + 0.66 * Math.pow(k, 0.55), D = 2 * f.r * p / 1.126;
    const alpha = Math.min(1, (1 - k) * 1.12), rot = (f.x * 1.3) % TAU;
    fxSprite(c, 'fx_burst', f.x, f.y, D, D * 360 / 527, rot, alpha);
    if (k < 0.8) fxSprite(c, 'fx_hit', f.x, f.y, D * 0.62, D * 0.44, -rot * 1.4, alpha * 0.8);
  } else if (f.type === 'ring' || f.type === 'shockwave') {
    const r = lerp(f.r0, f.r1, 1 - Math.pow(1 - k, 2));
    const key = waveKeyFor(f.col), img = f.tint ? (tintSprite(key, f.col) || GFX[key]) : GFX[key];
    const D = r * 2 / (WAVE_FRAC[key] || 1.1);
    const alpha = (1 - k) * (f.type === 'shockwave' ? 0.95 : 0.86);
    c.translate(f.x, f.y); c.scale(1, f.flat ? 0.78 : 0.66); c.globalAlpha = alpha;
    if (img) c.drawImage(img, -D / 2, -D / 2, D, D);
  } else if (f.type === 'crack') {
    const D = 2 * f.r / 1.112, alpha = k < 0.55 ? 1 : (1 - k) / 0.45;
    fxSprite(c, 'fx_crack', f.x, f.y, D, D * 420 / 484, ((f.seed || 0) % 100) * 0.063, alpha * 0.96);
  } else if (f.type === 'scratch') {
    /* v2.6.4 자정의 12연타 — 바닥에 칼끝이 긁힌 선 12가닥 (시계방향 · 황동/강철 번갈아) · 스프라이트 drawImage 전용(단일 화풍) */
    const img = (typeof scratchSprite === 'function') ? scratchSprite(f.col) : null;
    if (img) {
      const alpha = k < 0.5 ? 1 : (1 - k) / 0.5;
      const r0 = f.r0 || 58, r1 = f.r1 || 150, len = Math.max(10, r1 - r0), w = (f.w || 2.4) * 2.4;
      c.save(); c.translate(f.x, f.y); c.rotate(f.aim || 0);
      c.globalAlpha *= alpha * 0.95;
      c.drawImage(img, r0, -w * 0.5, len, w);
      c.restore();
    }
  } else if (f.type === 'arrowFall') {
    /* v2.6.5 성벽의 화살비 — 붉은/강철 화살 스프라이트(먹선+셀음영)가 수직으로 낙하해 바닥에 꽂힌다 */
    const tt = f.t, ft = f.fallT || 0.24, col = f.col || '#d6dae0';
    const img = (typeof arrowFallSprite === 'function') ? arrowFallSprite(col) : null;
    if (img) {
      const sc = (f.len || 34) / 92, w = img.width * sc, h = img.height * sc, tf = 110 / 112;
      if (tt >= 0 && tt < ft) {
        const kf = clamp(tt / ft, 0, 1), py = f.y - (1 - kf) * (1 - kf) * 190 - 4;
        c.save();
        /* 낙하 잔상 — 같은 화살 스프라이트를 위로 길게 늘여 옅게 그리고, 본 화살은 화살촉이 py 에 닿게 */
        c.globalAlpha *= 0.22 + kf * 0.2; c.drawImage(img, f.x - w * 0.5, py - tf * h - h * 0.55 * (0.6 + kf), w, h * 1.5);
        c.globalAlpha = Math.min(1, kf * 3.2); c.drawImage(img, f.x - w * 0.5, py - tf * h, w, h);
        c.restore();
      } else if (tt >= ft) {
        const kl = clamp((tt - ft) / Math.max(0.01, f.dur - ft), 0, 1), al = kl < 0.55 ? 1 : (1 - kl) / 0.45;
        const lean = (((f.seed || 0) % 7) - 3) * 0.06;
        c.save(); c.translate(f.x, f.y); c.rotate(lean); c.globalAlpha *= al;
        _ell(c, 0, 1.5, 6.4, 2.4, 'rgba(0,0,0,0.5)', 0);
        c.drawImage(img, -w * 0.5, -tf * h + 4, w, h);
        c.restore();
      }
    }
  } else if (f.type === 'rune') {
    const fade = k < 0.78 ? 1 : (1 - k) / 0.22;
    const img = f.holy ? (GFX.fx_rune_gold || GFX.fx_rune_blood)
      : (f.col === '#b48bff' && GFX.fx_void_rune) ? GFX.fx_void_rune
      : (f.col === '#ff3a5a' && GFX.fx_crimson_rune) ? GFX.fx_crimson_rune
      : GFX.fx_rune_blood;
    /* v2.5.8 — 심연 룬 스프라이트는 돌판이 정사각형 외곽까지 꽉 차므로 1.02 여유로 반경 = 판정 r 유지 */
    const D = f.r * 2 / (img === GFX.fx_void_rune ? 1.02 : 0.99);
    c.translate(f.x, f.y); c.scale(1, 0.64); c.rotate(f.t * 0.35 * (f.small ? 1.4 : 1)); c.globalAlpha = fade * 0.92;
    if (img) c.drawImage(img, -D / 2, -D / 2, D, D);
  } else if (f.type === 'thornring') {
    const r = lerp(f.r0, f.r1, 1 - Math.pow(1 - k, 2)), D = r * 2 / 1.036;
    c.translate(f.x, f.y); c.scale(1, 0.76); c.rotate(f.t * 0.8); c.globalAlpha = (1 - k) * 0.95;
    const img = GFX.fx_thorns; if (img) c.drawImage(img, -D / 2, -D / 2, D, D);
  } else if (f.type === 'flask') {
    const p = clamp(f.t / f.dur, 0, 1);
    const x = lerp(f.x, f.x2, p), y = lerp(f.y, f.y2, p) - Math.sin(p * Math.PI) * 52;
    c.translate(x, y); c.rotate(p * 9);
    _glow(c, '#9be27a', 10);
    _circ(c, 0, 2, 9, '#7bc03a', 3);
    _rr(c, -3, -15, 6, 9, 2, '#cdbf9e', 2.4);
    _circ(c, -2.6, -0.5, 2.6, '#e6ffb8', 0);
    c.restore(); return;
  } else if (f.type === 'death') {
    const D = (f.r + 30 + k * 40) * 2.0, alpha = clamp((1 - k) * 1.3, 0, 1);
    fxSprite(c, 'fx_death', f.x, f.y + 4, D, D * 0.92, ((f.x % 1) * TAU * 0.2), alpha);
  } else if (f.type === 'flame') {
    const img = GFX.fx_flame; const p = clamp(k, 0, 1);
    if (img) {
      const L = f.r * 3.0 * (0.75 + p * 0.5), Hh = f.r * 2.2 * (0.8 + p * 0.4);
      c.save(); c.translate(f.x - Math.cos(f.ang || 0) * L * 0.12, f.y - Math.sin(f.ang || 0) * L * 0.12);
      c.rotate(f.ang || 0); c.globalAlpha = (1 - p) * 0.92; c.drawImage(img, -L * 0.38, -Hh / 2, L, Hh); c.restore();
    }
  } else if (f.type === 'flamecone') {
    /* 유황 화염방사기 — 부채꼴 판정 섹터(반지름 range, ±arc/2)를 불꽃 혀들로 가득 채운다 */
    const img = GFX.fx_flame;
    if (img) {
      const A = f.arc / 2, R = f.range, n = 7, seed = (f.seed || 1) * 0.37;
      c.translate(f.x, f.y); c.rotate(f.aim);
      c.beginPath(); c.moveTo(0, 0); c.arc(0, 0, R, -A, A); c.closePath(); c.clip();
      c.globalAlpha = Math.min(1, Math.pow(1 - k, 0.55) * 1.12);
      for (let i = 0; i < n; i++) {
        const u = (i + 0.5) / n, an = -A + u * 2 * A + Math.sin(seed + i * 2.3 + f.t * 18) * 0.025;
        const wob = 0.86 + 0.14 * Math.sin(seed * 3 + i * 1.7 + f.t * 26);
        const len = R * wob, wid = R * (0.5 + 0.12 * Math.sin(seed + i));
        c.save(); c.rotate(an); c.drawImage(img, 0, -wid / 2, len, wid); c.restore();
      }
    }
  } else if (f.type === 'muzzle') {
    const img0 = GFX.fx_muzzle;
    if (img0) {
      const warm = f.col === '#ffd76b' || f.col === '#ffe08a' || f.col === '#ff8a3a' || !f.col;
      const img = warm ? img0 : (tintSprite('fx_muzzle', f.col) || img0);
      const base = f.big ? 1.55 : (f.small ? 0.66 : 0.95);
      const sc = base * (0.82 + k * 38 / 100), W = 56 * sc, Hh = W * img0.height / img0.width;
      fxSprite(c, img, f.x, f.y, W, Hh, f.ang || 0, (1 - k) * 0.98);
    }
  } else if (f.type === 'prismBeam') {
    /* v2.4.0 굴절 만화경 — 꺾여 나가는 빛줄기 (단일 화풍: 스프라이트 drawImage 전용) */
    const kx = clamp(f.t / f.dur, 0, 1), al = 1 - kx;
    const dx = f.x2 - f.x1, dy = f.y2 - f.y1, len = Math.max(8, Math.hypot(dx, dy)), ang = Math.atan2(dy, dx);
    const img = GFX.fx_wave_steel || GFX.fx_wave_gold || GFX.fx_wave_violet;
    if (img) { c.save(); c.translate((f.x1 + f.x2) / 2, (f.y1 + f.y2) / 2); c.rotate(ang); c.globalAlpha = al * 0.95; c.drawImage(img, -len / 2, -12, len, 24); c.restore(); }
    fxSprite(c, 'fx_hit', f.x2, f.y2, 34 * (0.6 + kx * 0.5), 28 * (0.6 + kx * 0.5), ang, al);
  } else if (f.type === 'thread') {
    /* v2.5.4 저주 재단사 — 붉은 실 꿰매기: 붉은 가시실 스프라이트(fx_thorns)를 대상까지 곧게 늘여 잇고 끝에 바늘땀(fx_hit)을 박는다 (스프라이트 전용) */
    const al = clamp(1 - k, 0, 1);
    const spr = tintSprite('fx_thorns', f.col || '#ff2a3a') || GFX.fx_thorns || GFX.fx_wave_red;
    if (spr) for (const s of (f.strands || [])) {
      const dx = s.x - f.x, dy = s.y - f.y, len = Math.max(18, Math.hypot(dx, dy)), ang = Math.atan2(dy, dx);
      c.save(); c.globalAlpha = al * 0.92; c.translate((f.x + s.x) / 2, (f.y + s.y) / 2); c.rotate(ang);
      c.drawImage(spr, -len / 2, -len * 0.15, len, len * 0.3);
      c.restore();
      fxSprite(c, 'fx_hit', s.x, s.y, 26, 20, ang + 0.785, al * 0.95);
    }
  } else if (f.type === 'q_lance') {
    /* v2.5.6 참상의 서약 기사 — 거대 핏빛 성창 투척 비행 궤적 (w_spiral_lance 스프라이트를 붉게 물들여 따라 그린다) */
    const p = clamp(k, 0, 1), px = lerp(f.x, f.tx, p), py = lerp(f.y, f.ty, p) - Math.sin(p * Math.PI) * 42;
    const ang = Math.atan2(f.ty - f.y, f.tx - f.x);
    const img = tintSprite('w_spiral_lance', f.col || '#ff6a6a') || GFX.w_spiral_lance;
    const L = 170, Hh = L * 60 / 320, trail = GFX.fx_wave_red;
    c.save(); c.globalAlpha *= (0.5 + 0.5 * Math.sin(p * Math.PI)); c.translate(px, py); c.rotate(ang);
    if (trail) c.drawImage(trail, -L * 1.2, -11, L * 1.5, 22);
    if (img) c.drawImage(img, -L * 0.62, -Hh / 2, L, Hh);
    c.restore();
    fxSprite(c, 'fx_hit', px, py, 34, 24, ang, 0.55 * (1 - p));
  } else if (f.type === 'q_fist') {
    /* v2.5.6 핏빛 광투사 — 전방 주먹 잔상 러시(붉은 타격 스프라이트 + 충격 고리) */
    const al = Math.pow(1 - k, 0.7), img = tintSprite('fx_hit', f.col || '#ff5a4a') || GFX.fx_hit;
    const S = (f.s || 1) * 56;
    c.save(); c.translate(f.x, f.y); c.rotate(f.ang || 0); c.globalAlpha *= al;
    if (img) c.drawImage(img, -S * 0.9, -S * 0.55, S * 1.4, S * 0.9);
    const wr = GFX.fx_wave_red; if (wr) c.drawImage(wr, -S * 0.7, -S * 0.5, S * 1.4, S * 1.0);
    c.restore();
  } else if (f.type === 'rose') {
    /* v2.5.6 가면 무도회 결투사 — 심장에 각인되는 붉은 장미 인장(fx_thorns 고리를 붉게 물들여 맥동) */
    const D = (f.r || 26) * 2 / 1.036, pulse = 1 + Math.sin(k * Math.PI * 4) * 0.06;
    const img = tintSprite('fx_thorns', f.col || '#ff2a4a') || GFX.fx_thorns;
    c.translate(f.x, f.y); c.scale(1, 0.82); c.rotate(f.t * 1.6); c.globalAlpha *= (0.5 + 0.5 * Math.abs(Math.sin(k * Math.PI * 3)));
    if (img) c.drawImage(img, -D * pulse / 2, -D * pulse / 2, D * pulse, D * pulse);
  } else if (f.type === 'q_sulfuring') {
    /* v2.5.7 유황 방화광 — 360° 거대 유황 화염 고리 (fx_flame 스프라이트를 원주에 방사 배치) */
    const img = GFX.fx_flame, R = f.r * (0.72 + 0.28 * (1 - Math.pow(1 - k, 2)));
    if (img) {
      const n = 16;
      c.save(); c.translate(f.x, f.y); c.scale(1, 0.78);
      c.globalAlpha = Math.min(1, (1 - k) * 1.15);
      for (let i = 0; i < n; i++) {
        const a = i / n * TAU + f.t * 0.9, wob = 0.82 + 0.18 * Math.sin(i * 2.1 + f.t * 18);
        const L = R * 0.78 * wob, Hh = R * 0.42 * wob;
        c.save(); c.rotate(a); c.drawImage(img, R - L * 0.42, -Hh / 2, L, Hh); c.restore();
      }
      c.restore();
    }
  } else if (f.type === 'q_tome') {
    /* v2.5.8 금서 서기관 Q — 거대 고퀄 먹선 금서 스프라이트(fx_grimoire_tome: 쇠사슬 가죽 표지·피 묻은 양피지·진홍 룬)가
       지면에서 떠올라 반쯤 펼쳐지듯 좌우로 벌어지며 부유한다. 분홍 실루엣(tintSprite)·코드 눈/별 도형 제거, 뒤로 핏빛 룬(fx_crimson_rune). */
    const p = clamp(k, 0, 1), rise = Math.sin(Math.min(1, p * 2.2) * Math.PI * 0.5), alpha = p < 0.72 ? 1 : (1 - p) / 0.28;
    const img = GFX.fx_grimoire_tome;
    const W0 = (f.r || 78) * 2.55, H0 = W0 * (img && img.width ? img.height / img.width : 560 / 882);
    const openK = clamp(p / 0.22, 0, 1), openE = 1 - Math.pow(1 - openK, 3);
    const sx = 0.64 + 0.36 * openE + 0.05 * Math.sin(Math.min(1, p / 0.36) * Math.PI), sy = 0.84 + 0.16 * rise;
    c.save();
    c.translate(f.x, f.y - rise * 30 + Math.sin(f.t * 3.2) * 4);
    c.rotate(Math.sin(f.t * 1.9) * 0.035);
    c.globalAlpha *= alpha;
    if (GFX.fx_crimson_rune) { c.save(); c.globalAlpha = alpha * 0.40; c.rotate(-f.t * 0.8); c.scale(1, 0.62); c.drawImage(GFX.fx_crimson_rune, -W0 * 0.68, -W0 * 0.68, W0 * 1.36, W0 * 1.36); c.restore(); }
    if (img) { c.scale(sx, sy); c.drawImage(img, -W0 / 2, -H0 / 2, W0, H0); }
    c.restore();
  } else if (f.type === 'q_tentacles') {
    /* v2.5.8 금서 서기관 Q — 핏빛 룬(rune fx=fx_crimson_rune) 위로 가시 진홍·흑색 촉수 다발(fx_crimson_tentacles)이 솟구쳐 꿈틀거린다. 구 코드 곡선 도형 제거. */
    const R = f.r || 172;
    drawTentacleCluster(c, f.x, f.y, R, Math.max(0.001, k * f.dur), f.dur, App.time, 'crimson');
  } else if (f.type === 'q_void_tentacles') {
    /* v2.5.8 심연술사 Q 원격(파티) — 공허 촉수 다발(fx_void_tentacles) 재생(시각 전용) */
    const R = f.r || 165;
    drawTentacleCluster(c, f.x, f.y, R, Math.max(0.001, k * f.dur), f.dur, App.time, 'void');
  } else if (f.type === 'q_siege') {
    /* v2.5.7 성채 석궁병 — 거대 공성 철창 비행 궤적 (철제 창대 + 거대 창두 + 보라 충격파 잔상) */
    const p = clamp(k, 0, 1), px = lerp(f.x, f.tx, p), py = lerp(f.y, f.ty, p), ang = Math.atan2(f.ty - f.y, f.tx - f.x);
    const wv = tintSprite('fx_wave_steel', f.col || '#c59bff') || GFX.fx_wave_steel;
    c.save(); c.translate(px, py); c.rotate(ang);
    if (wv) { c.globalAlpha *= 0.6; c.drawImage(wv, -92, -24, 92, 48); c.globalAlpha /= 0.6; }
    _rr(c, -58, -4.5, 78, 9, 4, '#6a6e7a', 2.6);
    _rr(c, -58, -4.5, 22, 9, 4, '#8a6a3a', 2.4);
    _poly(c, [18, -17, 56, -9, 78, 0, 56, 9, 18, 17, 26, 0], '#c8ccd8', 3.2);
    _poly(c, [30, -8, 58, 0, 30, 8, 36, 0], '#8a8f9e', 1.6);
    _circ(c, 30, 0, 3.4, '#e6d9ff', 1.4);
    _poly(c, [-58, -4, -70, -14, -50, -4], '#9a6bff', 2); _poly(c, [-58, 4, -70, 14, -50, 4], '#9a6bff', 2);
    c.restore();
  } else if (f.type === 'q_chain') {
    /* v2.5.7 마탄의 사수 — 푸른·진홍 악마 마탄의 자동 도탄 궤적 (빛살 스프라이트를 잇달아 찍어 빛줄기 + 적중점) */
    const al = Math.pow(1 - k, 0.7), x1 = f.x1, y1 = f.y1, x2 = f.x2, y2 = f.y2;
    const dx = x2 - x1, dy = y2 - y1, len = Math.max(10, Math.hypot(dx, dy)), ang = Math.atan2(dy, dx);
    const wv = tintSprite('fx_wave_steel', f.colA || '#66c8ff') || GFX.fx_wave_steel;
    const wv2 = tintSprite('fx_wave_red', f.colB || '#ff3a4a') || GFX.fx_wave_red;
    const N = Math.max(3, Math.round(len / 46));
    for (let i = 0; i < N; i++) {
      const u = (i + 0.5) / N, px = lerp(x1, x2, u), py = lerp(y1, y2, u);
      if (wv) fxSprite(c, wv, px, py, Math.max(46, len / N * 1.9), 20, ang, al * 0.62);
      fxSprite(c, 'fx_hit', px, py, f.final ? 34 : 24, f.final ? 26 : 18, ang + i * 0.7, al * 0.55);
    }
    if (wv2) fxSprite(c, wv2, (x1 + x2) / 2, (y1 + y2) / 2, len * 0.8 + 20, 12, ang, al * 0.8);
    fxSprite(c, 'fx_hit', x2, y2, f.final ? 56 : 36, f.final ? 44 : 28, ang, al);
  } else if (f.type === 'q_devilburst') {
    /* v2.5.7 마탄의 사수 7번째 타격 — 거대 푸른·진홍 악마 불꽃 광역 폭발 */
    const img = GFX.fx_flame, R = (f.r || 138) * (0.6 + 0.4 * Math.pow(k, 0.5)), al = Math.min(1, (1 - k) * 1.15);
    c.save(); c.translate(f.x, f.y); c.scale(1, 0.82); c.globalAlpha = al;
    c.save(); c.globalCompositeOperation = 'lighter'; _glow(c, '#ff3a4a', 30); c.restore();
    if (img) {
      const blue = tintSprite('fx_flame', '#66c8ff') || img, red = tintSprite('fx_flame', '#ff3a4a') || img;
      for (let i = 0; i < 12; i++) {
        const a = i / 12 * TAU + f.t * 0.5, wob = 0.84 + 0.16 * Math.sin(i * 2.4 + f.t * 16);
        c.save(); c.rotate(a); c.drawImage(i % 2 ? red : blue, R * 0.22, -R * 0.26 * wob, R * 0.86 * wob, R * 0.52 * wob); c.restore();
      }
      for (let i = 0; i < 8; i++) {
        const a = i / 8 * TAU - f.t * 0.4, wob = 0.8 + 0.2 * Math.cos(i * 1.9 + f.t * 14);
        c.save(); c.rotate(a); c.globalAlpha = al * 0.8; c.drawImage(i % 2 ? blue : red, R * 0.1, -R * 0.2 * wob, R * 0.6 * wob, R * 0.4 * wob); c.restore();
      }
    }
    c.restore();
  } else if (f.type === 'pillar') {
    const img = GFX.fx_pillar;
    if (img) { const w = f.w * 2.0 * (1 - k * 0.18), h = w * img.height / img.width; fxSprite(c, 'fx_pillar', f.x, f.y + 6 - h * 0.5, w, h, 0, Math.max(0, 1 - k) * 0.96); }
  } else if (f.type === 'q_ruin_slam') {
    /* v2.5.9 파괴의 화신 Q 「대지 붕괴」 — 거대 붉은 용암 균열(fx_crack 을 용암색으로 물들임) + 원형 폭열(fx_flame)·바위 파편(fx_wave_red) 확산 */
    const R = f.r || 150, kk = clamp(k, 0, 1), al = kk < 0.55 ? 1 : (1 - kk) / 0.45;
    const CR = tintSprite('fx_crack', '#ff6a2a') || GFX.fx_crack;
    c.save(); c.globalAlpha *= al;
    if (CR) { const D = 2 * (f.riftR || 124) / 1.112; c.drawImage(CR, f.x - D * 0.5, f.y - D * 0.5 * 420 / 484, D, D * 420 / 484); }
    const FL = tintSprite('fx_flame', '#ff7a2a') || GFX.fx_flame;
    if (FL) {
      c.save(); c.translate(f.x, f.y); c.scale(1, 0.72); c.globalAlpha *= (1 - kk * 0.5);
      for (let i = 0; i < 14; i++) {
        const a = i / 14 * TAU + (f.seed || 0) * 0.01, wob = 0.78 + 0.22 * Math.sin(i * 2.3 + f.t * 15);
        c.save(); c.rotate(a); c.drawImage(FL, R * 0.42, -R * 0.19 * wob, R * 0.7 * wob, R * 0.38 * wob); c.restore();
      }
      c.restore();
    }
    const WR = GFX.fx_wave_red;
    if (WR) { c.save(); c.translate(f.x, f.y); c.scale(1, 0.78); c.globalAlpha *= 0.6 * (1 - kk); const D2 = R * 2.6 * (0.5 + 0.5 * (1 - Math.pow(1 - kk, 2))); c.drawImage(WR, -D2 * 0.5, -D2 * 0.5, D2, D2); c.restore(); }
    c.restore();
  } else if (f.type === 'q_gale') {
    /* v2.5.9 질풍의 화신 Q 「무한 잔영 난무」 — 청록으로 물들인 내 hero 스프라이트 잔영(fx_slash_steel 궤적 동반) */
    const p0 = clamp(k, 0, 1), al = Math.min(1, (1 - p0) * 1.25) * 0.82;
    const key = f.cls || 'exec', img = GFX[key], Hh = (f.h || 96) * 1.12, Ww = img ? Hh * img.width / img.height : Hh * 0.62;
    const ghost = img ? (tintSprite(key, '#5af0e6') || img) : null;
    c.save(); c.translate(f.x, f.y + 16); c.scale(1.0, 0.88); c.globalAlpha *= al;
    if (ghost) c.drawImage(ghost, -Ww * 0.5, -Hh * 0.62, Ww, Hh);
    c.restore();
    fxSprite(c, 'fx_slash_steel', f.x, f.y, (f.r || 100) * 1.7 * (0.72 + 0.28 * p0), 30, f.aim || 0, al * 0.55);
  } else if (f.type === 'q_slot') {
    /* v2.5.9 욕망의 화신 Q 「욕망의 태엽 슬롯」 — 고딕 흑철 태엽 슬롯 제단 스프라이트(fx_slot_altar)가 낙하하고 3릴 창에
       fx_slot_crown / fx_slot_chalice / fx_slot_skull 심볼이 회전하다 0.5초 뒤 멈춘다 (창 좌표는 스프라이트 실측 비율) */
    const img = GFX.fx_slot_altar, W0 = (f.r || 118) * 2.05, H0 = W0 * (img && img.width ? img.height / img.width : 560 / 337);
    const dropK = clamp(f.t / 0.16, 0, 1), ease = 1 - Math.pow(1 - dropK, 3), dy = (1 - ease) * -170;
    const spinT = 0.5, locked = f.t >= spinT, fade = f.t < f.dur - 0.3 ? 1 : clamp((f.dur - f.t) / 0.3, 0, 1);
    c.save(); c.translate(f.x, f.y - dy); c.globalAlpha *= fade;
    if (img) c.drawImage(img, -W0 * 0.5, -H0, W0, H0);
    const winX = [0.272, 0.462, 0.638], winY = 0.553, winW = 0.118 * W0, winH = 0.096 * H0;
    const SYM = { crown: 'fx_slot_crown', chalice: 'fx_slot_chalice', skull: 'fx_slot_skull' };
    const order = ['crown', 'chalice', 'skull'];
    for (let i = 0; i < 3; i++) {
      const cx0 = -W0 * 0.5 + winX[i] * W0, cy0 = -H0 + winY * H0;
      _rr(c, cx0 - winW * 0.5, cy0 - winH * 0.5, winW, winH, winW * 0.32, '#1e150e', 2.4);
      let sym = locked ? (f.reels ? f.reels[i] : 'crown') : order[Math.floor(f.t / 0.045 + i * 1.7) % 3];
      const simg = GFX[SYM[sym]] || GFX.fx_slot_crown;
      if (simg) { const sh = winH * (locked ? 0.98 : 0.9) * (locked ? 1 : 0.9 + 0.1 * Math.sin(f.t * 60 + i)); const sw = sh * simg.width / simg.height; c.save(); c.translate(cx0, cy0); if (!locked) c.translate(0, (1 - (f.t * 22 + i * 1.3) % 1) * winH * 0.6 - winH * 0.3); c.drawImage(simg, -sw * 0.5, -sh * 0.5, sw, sh); c.restore(); }
    }
    c.restore();
  } else if (f.type === 'q_purify') {
    /* v2.5.9 깨달음의 화신 Q 「정화의 천벌」 — 순백·황금빛 정화 빛기둥(fx_pillar) + 황금 불꽃 광휘(fx_flame) + 황금 파동(fx_wave_gold) */
    const R = f.r || 140, kk = clamp(k, 0, 1), al = Math.min(1, (1 - kk) * 1.15);
    const img = GFX.fx_pillar;
    if (img) { const w = R * 1.25 * (1 - kk * 0.12), h = w * img.height / img.width; fxSprite(c, 'fx_pillar', f.x, f.y + 8 - h * 0.5, w, h, 0, Math.min(1, kk * 6) * (1 - kk * 0.2)); }
    const GOLD = tintSprite('fx_flame', '#ffe9a0') || GFX.fx_flame;
    if (GOLD) {
      c.save(); c.translate(f.x, f.y); c.scale(1, 0.72); c.globalAlpha *= al;
      for (let i = 0; i < 12; i++) { const a = i / 12 * TAU + f.t * 0.6; c.save(); c.rotate(a); c.drawImage(GOLD, R * 0.5, -R * 0.14, R * 0.52, R * 0.28); c.restore(); }
      c.restore();
    }
    const WG = GFX.fx_wave_gold;
    if (WG) { c.save(); c.translate(f.x, f.y); c.scale(1, 0.78); c.globalAlpha *= al * 0.9; const D = R * 2.4 * (0.4 + 0.6 * (1 - Math.pow(1 - kk, 2))); c.drawImage(WG, -D * 0.5, -D * 0.5, D, D); c.restore(); }
  }
  c.restore();
}

/* v2.3.0 플레이어 공격 모션 — 무기 7계열별 12프레임 타임라인
   (힘 모으기 → 폭발 전진/찌르기/내려찍기/발사/시전 → 잔심 버티기 → 묵직한 회수) + 계열별 무기 궤적(arm) */
function playerAtkFamily(p) {
  const a = p && p.atkAnim; if (!a) return null;
  if (a.fam && typeof FAMILY_MOTION !== 'undefined' && FAMILY_MOTION[a.fam]) return FAMILY_MOTION[a.fam];
  return (typeof familyMotion === 'function') ? familyMotion(a.wtype || 'greatsword') : null;
}
function playerAtkFrameIndex(F, k) {
  const fr = (F && F.fr) || [0, .09, .18, .27, .36, .43, .5, .58, .66, .74, .82, .9, 1.01];
  let idx = 0;
  for (let i = 1; i < 12; i++) { if (k >= fr[i]) idx = i; else break; }
  return idx;
}
/* v2.3.4 베테랑다운 묵직한 공격 모션 곡선 — '단단하게 힘 모으기(windup) → 한 번에 정확하게 꽂기(impact) → 굳게 버티기(hold) → 흔들림 없이 복귀(recover)'.
   모든 계열이 단조(monotone) 곡선만 쓴다: 사인 왕복·잔떨림·오버슈트·코사인 되튀김 없음.
   windup 은 easeOut 으로 끝까지 단단히 젖혀 멈추고, strike 는 창 앞구간에서 easeOut 으로 한 번에 꽂아 정확히 멈춘 뒤 hold 동안 그대로 버틴다. */
function playerAtkPhase(p) {
  const a = p.atkAnim;
  if (!a) return { phase: 'idle', k: 0, arm: 0, arm2: 0, lean: 0, lunge: 0, lift: 0, pose: null, dir: 1, arc: 0, frame: 0, fam: null };
  const F = playerAtkFamily(p) || { name: 'heavy', windupK: 0.28, impactK: 0.43, holdK: 0.58, lunge: 9.0, lungeW: -4.0, lean: 0.12, leanW: 0.85, lift: [-1.5, 1.5], arm: [-0.72, 0.40], fr: [0, .09, .18, .27, .36, .43, .5, .58, .66, .74, .82, .9, 1.01] };
  const fam = F.name || 'heavy';
  const k = clamp(a.t / a.dur, 0, 1);
  const W = F.windupK, H = F.holdK;
  const A0 = F.arm[0], A1 = F.arm[1];
  const B0 = F.arm2 ? F.arm2[0] : 0, B1 = F.arm2 ? F.arm2[1] : 0;
  const Lw = (F.lungeW != null) ? F.lungeW : -2.0, Li = F.lunge;
  const leanW = -Math.abs(F.lean) * ((F.leanW != null) ? F.leanW : 0.85), leanI = F.lean;
  const liftW = F.lift ? F.lift[0] : 0, liftI = F.lift ? F.lift[1] : 0;
  const easeOut = (e) => { e = clamp(e, 0, 1); return 1 - Math.pow(1 - e, 3); };       // 한 번에 꽂고 정확히 멈춤(오버슈트 0)
  const smooth = (e) => { e = clamp(e, 0, 1); return e * e * (3 - 2 * e); };           // 양 끝 기울기 0 — 부드럽고 단조로운 복귀
  let phase, arm = 0, arm2 = 0, lunge = 0, lean = 0, lift = 0;
  if (fam === 'gun') {
    /* 총기 — 총구 축 직선 반동만. 화염방사기(연속 분사)는 굳게 버틴 고정 자세 */
    if (a.wtype === 'flamer') {
      phase = k < W ? 'windup' : (k < H ? 'strike' : 'recover');
      arm = A1 * 0.5;
    } else if (k < W) {
      phase = 'windup'; const w = easeOut(k / Math.max(0.001, W));
      arm = A0 * w; lunge = Li * 0.22 * w; lean = leanI * 0.5 * w;
    } else {
      phase = k < H ? 'strike' : 'recover';
      const post = clamp((k - W) / Math.max(0.001, 1 - W), 0, 1);
      const damp = Math.pow(1 - post, 2.6);                                            // 단조 감쇠 — 왕복 없음
      arm = A1 * damp; lunge = Li * damp; lean = leanI * damp;
    }
  } else if (k < W) {
    /* windup — 단단하게 힘 모으기(단조 증가 후 정지) */
    phase = 'windup'; const w = easeOut(k / Math.max(0.001, W));
    arm = A0 * w; arm2 = B0 * w; lunge = Lw * w; lean = leanW * w; lift = liftW * w;
  } else if (k < H) {
    /* strike(+hold) — 창 앞구간에서 단번에 꽂고(단조), 남은 구간은 타격 자세로 굳게 버틴다 */
    phase = 'strike';
    const q = (k - W) / Math.max(0.001, H - W);
    const sAtk = (e) => easeOut(e / 0.55);
    if (fam === 'twin') {
      /* 쌍단검 — 주 손 사선 강타 직후 보조 손이 반대 사선을 그어 X자를 완성(각각 단조, 번갈아 끊어침) */
      arm = lerp(A0, A1, easeOut(q / 0.52));
      arm2 = lerp(B0, B1, easeOut((q - 0.40) / 0.60));
    } else {
      const s = sAtk(q);
      arm = lerp(A0, A1, s); arm2 = lerp(B0, B1, s);
    }
    lunge = lerp(Lw, Li, sAtk(q)); lean = lerp(leanW, leanI, sAtk(q)); lift = lerp(liftW, liftI, sAtk(q));
  } else {
    /* recover — 흔들림 없이 안정적으로 복귀(단조 감소, 오버슈트 0) */
    phase = 'recover'; const e = smooth((k - H) / Math.max(0.001, 1 - H));
    arm = lerp(A1, 0, e); arm2 = lerp(B1, 0, e); lunge = lerp(Li, 0, e); lean = lerp(leanI, 0, e); lift = lerp(liftI, 0, e);
  }
  const frame = playerAtkFrameIndex(F, k);
  return { phase, k, arm, arm2, lean, lunge, lift, pose: a.pose, dir: a.dir || 1, arc: a.arc || 0, frame, fam };
}
/* v2.3.4 계열별 몸통 반응 — 공격 중 몸통 기울기(al)·가로 스케일(sx)·세로 스쿼시/스트레치(sy).
   계열마다 기울기 회전 배율·스쿼시/스트레치가 달라 같은 무기를 들어도 12직업 모두 폼이 확연히 다르다. */
function playerAtkBodyFx(ap) {
  const fam = ap && ap.fam;
  const b = (fam && typeof FAMILY_BODY !== 'undefined' && FAMILY_BODY[fam]) || { rot: 0.9, sx: 0.35, sy: 0 };
  const ln = (ap && ap.lean) || 0;
  return { al: ln * b.rot, sx: 1 + Math.abs(ln) * b.sx, sy: 1 - Math.abs(ln) * b.sy };
}
/* drawPlayer 몸통 변환 일괄 계산 — QA 손 좌표 검증과 본체 렌더가 같은 식을 쓰도록 공유한다.
   idle 정지 중에는 WEAPON_POSE.lean 평소 자세 기울기를 적용(걷기·공격 중에는 playerAtkBodyFx만). */
function playerBodyFx(p, ap, WP, rolling) {
  const g = p.gait || {};
  const moving = !!(p.moving && g.moving);
  const lean = (moving && !rolling) ? (g.sway || 0) * 0.007 : 0;
  const standLean = (!rolling && !p.atkAnim && !moving && WP && WP.lean) ? WP.lean : 0;   // 평소 정지 자세 기울기(idle 전용)
  const b = playerAtkBodyFx(ap || {});
  return {
    al: lean + standLean + (p.atkAnim ? b.al : 0),
    sx: p.atkAnim ? b.sx : 1,
    sy: p.atkAnim ? b.sy : 1,
    lift: (p.atkAnim && ap) ? (ap.lift || 0) : 0
  };
}

/* v2.3.0 24프레임 시트 프레임 선택 — 걷기 12프레임(rows 0-1) · 공격 12프레임(rows 2-3) */
function playerSheetFrame(p) {
  if (p.atkAnim) {
    const ap = playerAtkPhase(p);
    const idx = clamp(ap.frame | 0, 0, 11);
    return { row: 2 + (idx >= 6 ? 1 : 0), col: idx % 6, part: 'atk', idx: idx, fam: ap.fam || null };
  }
  const g = p.gait || {};
  if (p.moving && g.moving) {
    const idx = ((Math.floor((g.phase || 0) * 12) % 12) + 12) % 12;
    return { row: idx >= 6 ? 1 : 0, col: idx % 6, part: 'walk', idx: idx };
  }
  return { row: 0, col: 0, part: 'idle', idx: 0 };
}
/* v2.5.1 전 17직업 무기 계열별 몸통 공격 시트(atk12_<cls>_<fam>) 선택
   · 자기 직업 고유 계열(CLASS_FAMILY) 무기는 sheet24_<cls> 공격 줄의 고유 모션 유지(null 반환)
   · 그 외 계열은 ATK_FAM_VARIANT 로 {heavy,thrust,gun,cast} 에 매핑(twin→thrust · lash→heavy · throw→cast)해
     atk12_<cls>_<vfam> 12프레임 시트를 쓰고, 매핑 계열이 자기 계열이거나 시트/손 좌표가 없으면 sheet24 공격 줄로 폴백 */
function atk12VariantFam(cls, fam) {
  const cf = (typeof CLASS_FAMILY !== 'undefined' && CLASS_FAMILY[cls]) || null;
  if (fam === cf) return null;
  /* 같은 계열 이름의 전용 시트(atk12_exec_twin 등)가 있으면 그것을 우선 사용, 없으면 ATK_FAM_VARIANT 매핑 */
  let vf = fam;
  if (!(typeof GFX !== 'undefined' && GFX['atk12_' + cls + '_' + vf])) vf = (typeof ATK_FAM_VARIANT !== 'undefined' && ATK_FAM_VARIANT[fam]) || fam;
  if (vf === cf) return null;
  return vf;
}
function atk12VariantSheet(cls, fam) {
  if (typeof GFX === 'undefined') return null;
  const vf = atk12VariantFam(cls, fam);
  if (!vf) return null;
  const im = GFX['atk12_' + cls + '_' + vf];
  const acc = (typeof HAND_ANCHOR_FAM !== 'undefined' && HAND_ANCHOR_FAM[cls]) ? HAND_ANCHOR_FAM[cls][vf] : null;
  if (!im || !acc || acc.length < 12) return null;
  return { im: im, vf: vf, anchor: acc };
}
/* 현재 프레임에 그릴 시트 결정 — 모든 직업이 현재 든 무기의 계열에 맞는 atk12_<cls>_<fam> 변형 시트를 우선 사용 */
function playerFrameSheet(p, fr) {
  fr = fr || playerSheetFrame(p);
  const base = (typeof GFX !== 'undefined') ? GFX['sheet24_' + p.cls] : null;
  const w = p.weapons ? p.weapons[p.slot] : null;
  const fam = w ? weaponFamily(w.type) : (fr.fam || 'heavy');
  if (fr.part === 'atk') {
    const v = atk12VariantSheet(p.cls, fam);
    if (v) {
      const im = v.im;
      return { img: im, fw: im.width / 6, fh: im.height / 2, row: fr.idx >= 6 ? 1 : 0, col: fr.idx % 6, fam: fam, vfam: v.vf, variant: true };
    }
    if (base) return { img: base, fw: base.width / 6, fh: base.height / 4, row: 2 + (fr.idx >= 6 ? 1 : 0), col: fr.idx % 6, fam: fam, variant: false };
    return null;
  }
  if (base) return { img: base, fw: base.width / 6, fh: base.height / 4, row: fr.row, col: fr.col, fam: fam, variant: false };
  return null;
}
/* 시트 셀 높이 fh 를 인게임 렌더 높이로 — v2.2.1 기준(셀 152px → 96)과 같은 픽셀 비율 유지 */
function sheetRenderH(fh) { return 96 * fh / 152; }
function drawPlayerSheetFrame(c, img, p, W, H, bob, flash, extra) {
  extra = extra || {};
  const fr = playerSheetFrame(p);
  const dy = -bob;
  // v2.2.1 — 대기(idle)는 로비 초상(hero)과 완전히 같은 이미지를 그대로 그린다 (로비↔인게임 100% 일치)
  const hero = (fr.part === 'idle' && typeof GFX !== 'undefined' && GFX[p.cls]) ? GFX[p.cls] : null;
  if (hero) {
    const hw = H * hero.width / hero.height;
    c.drawImage(hero, -hw / 2, -H + dy, hw, H);
    if (flash) { c.save(); c.globalCompositeOperation = 'lighter'; c.globalAlpha = 0.45; c.drawImage(hero, -hw / 2, -H + dy, hw, H); c.restore(); }
    return fr;
  }
  const sh = playerFrameSheet(p, fr);
  if (!sh) return fr;
  const h2 = sheetRenderH(sh.fh), w2 = h2 * sh.fw / sh.fh;
  const sx = sh.col * sh.fw, sy = sh.row * sh.fh;
  c.drawImage(sh.img, sx, sy, sh.fw, sh.fh, -w2 / 2, -h2 + dy, w2, h2);
  if (flash) { c.save(); c.globalCompositeOperation = 'lighter'; c.globalAlpha = 0.45; c.drawImage(sh.img, sx, sy, sh.fw, sh.fh, -w2 / 2, -h2 + dy, w2, h2); c.restore(); }
  return fr;
}

/* v2.3.0 무기 쥔 손 — 24프레임(걷기 0..11 · 공격 0..11) 손 좌표. v2.5.1 변형 공격 시트는 HAND_ANCHOR_FAM[cls][fam] */
function playerHandAnchor(p, fr) {
  const A = (typeof HAND_ANCHOR !== 'undefined') ? HAND_ANCHOR[p.cls] : null;
  if (!A) return { x: 14, y: 32 };
  const f = fr || playerSheetFrame(p);
  if (f.part === 'atk') {
    const w = p.weapons ? p.weapons[p.slot] : null;
    const fam = w ? weaponFamily(w.type) : (f.fam || 'heavy');
    const v = atk12VariantSheet(p.cls, fam);
    if (v && v.anchor[f.idx]) { const q = v.anchor[f.idx]; return { x: q[0], y: q[1] }; }
    if (A.a && A.a[f.idx]) return { x: A.a[f.idx][0], y: A.a[f.idx][1] };
  }
  if (f.part === 'walk' && A.w && A.w[f.idx]) return { x: A.w[f.idx][0], y: A.w[f.idx][1] };
  const i = A.idle || A.w[0];
  return { x: i[0], y: i[1] };
}

/* v2.0 걷기 다리·발 오버레이 — 왼발 딛기 → 체중 이동 → 오른발 끌며 내딛기 (묵직한 3박자) */
function drawPlayerLegs(c, p, cls, dir, g) {
  if (!g || !g.moving || p.rollT > 0) return;
  if (GFX['sheet24_' + p.cls] || GFX['sheet_' + p.cls]) return;   // v2.3 24프레임 시트에서는 다리·장화가 프레임 안에 들어 있다
  const pal = (cls && cls.pal) || { cloak: '#3a2c33', cloak2: '#1d1418', trim: '#8a2a2e' };
  const legs = [{ side: -1, s: g.strideL || 0, l: g.liftL || 0 }, { side: 1, s: g.strideR || 0, l: g.liftR || 0 }];
  for (const L of legs) {
    const lx = p.x + (L.side * 5.6 + L.s * 5.8) * dir;
    const ly = p.y + 1 - (L.l || 0) * 0.7 + (g.bob || 0) * 0.12;
    c.save(); c.translate(lx, ly); c.scale(dir, 1);
    // 잉크 외곽 장화 실루엣 + 셀 음영 + 발끝 하이라이트
    c.fillStyle = '#0f0b0d'; c.beginPath(); c.ellipse(2.2, 0.4, 7.4, 4.1, 0, 0, TAU); c.fill();
    c.fillStyle = pal.cloak2 || '#1d1418'; c.beginPath(); c.ellipse(1.6, -0.4, 5.9, 3.1, 0, 0, TAU); c.fill();
    c.strokeStyle = '#0a0709'; c.lineWidth = 1.8; c.beginPath(); c.ellipse(2.0, 0.2, 7.0, 3.8, 0, 0, TAU); c.stroke();
    c.strokeStyle = pal.trim || '#8a2a2e'; c.globalAlpha = 0.6; c.lineWidth = 1.2; c.beginPath(); c.moveTo(-3.4, -1.8); c.lineTo(4.4, -1.8); c.stroke();
    if (L.l > 0.5) { c.globalAlpha = 0.28; c.fillStyle = '#d9c8b8'; c.beginPath(); c.ellipse(2.2, -1.4, 2.8, 1.1, 0, 0, TAU); c.fill(); }
    c.restore();
  }
}

/* v2.3.1 무기 쥔 손 3레이어 — ① 손등(무기 뒤) → ② 무기 스프라이트 → ③ 감싸 쥔 손가락·엄지(무기 앞)
   손가락이 자루 앞을 덮어 자루가 손가락 안쪽에 꽉 쥐어진 것처럼 보인다. */
function _mixHex(a, b, k) {
  const pa = (a || '#3a2c2e').replace('#', ''), pb = (b || '#d9c8b2').replace('#', '');
  if (pa.length < 6 || pb.length < 6) return a || '#3a2c2e';
  const r = Math.round(parseInt(pa.slice(0, 2), 16) * (1 - k) + parseInt(pb.slice(0, 2), 16) * k);
  const g = Math.round(parseInt(pa.slice(2, 4), 16) * (1 - k) + parseInt(pb.slice(2, 4), 16) * k);
  const bl = Math.round(parseInt(pa.slice(4, 6), 16) * (1 - k) + parseInt(pb.slice(4, 6), 16) * k);
  return 'rgb(' + r + ',' + g + ',' + bl + ')';
}
function _handCapsule(c, x, y, w, h, r) {
  c.beginPath();
  if (c.roundRect) c.roundRect(x, y, w, h, r);
  else { c.rect(x, y, w, h); }
  c.closePath();
}
function wHandBack(c, x, y, ang, r, pal) {
  const glove = (pal && pal.cloak) || '#3a2c2e';
  const dark = (pal && pal.cloak2) || '#1d1418';
  const trim = (pal && pal.trim) || '#8a2a2e';
  const flip = Math.cos(ang) < 0 ? -1 : 1;
  c.save(); c.translate(x, y); c.rotate(ang); c.scale(1, flip);
  // 먹 외곽 — 손등·손바닥 실루엣 (무기 뒤에서 자루를 받치는 손)
  c.fillStyle = '#0a0709'; c.beginPath(); c.ellipse(0.3, 0.4, r * 1.30, r * 1.20, 0, 0, TAU); c.fill();
  c.fillStyle = dark; c.beginPath(); c.ellipse(0.1, 0.25, r * 1.04, r * 0.95, 0, 0, TAU); c.fill();
  c.fillStyle = glove; c.beginPath(); c.ellipse(0.0, 0.1, r * 1.0, r * 0.86, 0, 0, TAU); c.fill();
  // 셀 음영(아래) + 손등 하이라이트(위)
  c.save(); c.beginPath(); c.ellipse(0.0, 0.1, r * 1.0, r * 0.86, 0, 0, TAU); c.clip();
  c.fillStyle = 'rgba(6,4,6,0.42)'; c.beginPath(); c.ellipse(0.4, r * 0.9, r * 1.25, r * 0.68, 0, 0, TAU); c.fill();
  c.fillStyle = 'rgba(228,206,178,0.18)'; c.beginPath(); c.ellipse(-r * 0.2, -r * 0.46, r * 0.5, r * 0.24, -0.2, 0, TAU); c.fill();
  c.restore();
  // 팔 쪽(-x) 손목 가죽끈 (은은한 색)
  c.fillStyle = '#0a0709'; c.beginPath(); c.ellipse(-r * 1.04, 0.2, r * 0.38, r * 0.9, 0, 0, TAU); c.fill();
  c.fillStyle = _mixHex(trim, '#0a0709', 0.45); c.beginPath(); c.ellipse(-r * 1.04, 0.2, r * 0.22, r * 0.66, 0, 0, TAU); c.fill();
  c.restore();
}
function wHandFront(c, x, y, ang, r, pal) {
  const base = (pal && pal.cloak) || '#3a2c2e';
  const glove = _mixHex(base, '#c9b49c', 0.16);
  const gloveHi = _mixHex(base, '#d9c8b2', 0.30);
  const flip = Math.cos(ang) < 0 ? -1 : 1;
  c.save(); c.translate(x, y); c.rotate(ang); c.scale(1, flip);
  // 네 손가락 — 자루 축을 따라 나란히 세로로 감싼 마디 (자루 앞을 덮는다)
  const fw = r * 0.50, gap = r * 0.58, len = r * 1.62;
  for (let i = 0; i < 4; i++) {
    const fx = (i - 1.5) * gap;
    c.fillStyle = '#0a0709'; _handCapsule(c, fx - fw / 2 - 0.75, -len / 2 - 0.5, fw + 1.5, len + 1.0, fw / 2 + 0.8); c.fill();
    c.fillStyle = (i === 1 || i === 2) ? gloveHi : glove; _handCapsule(c, fx - fw / 2, -len / 2, fw, len, fw / 2); c.fill();
    c.fillStyle = 'rgba(6,4,6,0.38)'; _handCapsule(c, fx - fw / 2, len * 0.16, fw, len * 0.32, fw / 2); c.fill();
    c.fillStyle = 'rgba(236,220,196,0.24)'; _handCapsule(c, fx - fw * 0.30, -len * 0.38, fw * 0.38, len * 0.24, fw * 0.2); c.fill();
  }
  // 손가락 사이 먹 구분선
  c.strokeStyle = 'rgba(10,7,9,0.72)'; c.lineWidth = 0.8;
  for (let i = 0; i < 3; i++) { const fx = (i - 1) * gap; c.beginPath(); c.moveTo(fx, -len * 0.42); c.lineTo(fx, len * 0.42); c.stroke(); }
  // 엄지 — 자루 위(위쪽 -y)를 비스듬히 누르는 손가락 (장갑과 같은 색 + 하이라이트)
  c.save(); c.translate(r * 0.18, -r * 0.72); c.rotate(0.36);
  c.fillStyle = '#0a0709'; _handCapsule(c, -r * 0.92 - 0.75, -r * 0.32 - 0.6, r * 1.84 + 1.5, r * 0.64 + 1.2, r * 0.36); c.fill();
  c.fillStyle = gloveHi; _handCapsule(c, -r * 0.92, -r * 0.32, r * 1.84, r * 0.64, r * 0.36); c.fill();
  c.fillStyle = 'rgba(6,4,6,0.30)'; _handCapsule(c, -r * 0.80, r * 0.04, r * 1.6, r * 0.22, r * 0.11); c.fill();
  c.fillStyle = 'rgba(244,230,208,0.28)'; _handCapsule(c, -r * 0.66, -r * 0.22, r * 0.8, r * 0.16, r * 0.08); c.fill();
  c.restore();
  // 손가락 끝(아래쪽) 은은한 먹 그림자
  c.fillStyle = 'rgba(6,4,6,0.28)'; c.beginPath(); c.ellipse(0.2, len * 0.42, r * 1.08, r * 0.24, 0, 0, TAU); c.fill();
  c.restore();
}
/* v2.3.1 양손 무기 보조 손 위치 — 스프라이트 grip2 를 주 손 변환(회전·좌우 반전·스케일)에 맞춰 월드 좌표로 */
function weaponGrip2World(type, hx, hy, ang, sc) {
  const info = (typeof weaponSpriteInfo === 'function') ? weaponSpriteInfo(type) : null;
  if (!info || !info.sp.grip2) return null;
  const kk = info.k * (sc || 1);
  let dx = (info.sp.grip2[0] - info.sp.grip[0]) * kk;
  let dy = (info.sp.grip2[1] - info.sp.grip[1]) * kk;
  if (Math.cos(ang) < 0) dy = -dy;
  const ca = Math.cos(ang), sa = Math.sin(ang);
  return { x: hx + dx * ca - dy * sa, y: hy + dx * sa + dy * ca };
}

/* v2.3.1 무기 쥔 장갑 손(뒤 레이어: 손등) — 시트·hero에 양팔이 이미 그려져 있어 팔을 다시 긋지 않는다. 파지점에 손등만 받친다 */
function drawWeaponArm(c, p, cls, dir, hx, hy, ang, twoHand, pal, bx, by) {
  wHandBack(c, hx, hy, ang, 4.0, pal);
}

function drawPlayer(c) {
  const p = player, cls = CLASS_MAP[p.cls];
  const g = p.gait || { phase: 0, beat: 0, moving: false, bob: 0, sway: 0, liftL: 0, liftR: 0, strideL: 0, strideR: 0 };
  const ap = playerAtkPhase(p);
  // shadow — 구르기 중에는 공중에 뜨므로 작고 연해진다
  const _rollK = p.rollT > 0 ? Math.sin((1 - p.rollT / 0.22) * Math.PI) : 0;
  _ell(c, p.x, p.y + 2, 24 * (1 - _rollK * 0.1), 8.2 * (1 - _rollK * 0.12), 'rgba(0,0,0,' + (0.67 * (1 - _rollK * 0.2)).toFixed(3) + ')', 0);
  // rune barrier ring
  if (p.rune) {
    c.save(); c.translate(p.x, p.y - 28); c.rotate(App.time * 1.4);
    _glow(c, '#5ad1e8', 18);
    c.strokeStyle = '#5ad1e8'; c.lineWidth = 3; c.beginPath(); c.arc(0, 0, 42, 0, TAU); c.stroke();
    c.lineWidth = 1.6; c.setLineDash([8, 6]); c.beginPath(); c.arc(0, 0, 34, 0, TAU); c.stroke(); c.setLineDash([]);
    for (let i = 0; i < 6; i++) { const a = i / 6 * TAU; _poly(c, [Math.cos(a) * 42 - 4, Math.sin(a) * 42, Math.cos(a) * 42, Math.sin(a) * 42 - 7, Math.cos(a) * 42 + 4, Math.sin(a) * 42], '#bdf2ff', 1.4); }
    c.restore();
  }
  /* v2.4.0 거울 프리즘 방벽 — 회전하는 거울 파편 8조각 + 반사 고리 */
  if (p.mirrorWall && p.mirrorWall.t > 0) {
    c.save(); c.translate(p.x, p.y - 28); c.rotate(p.mirrorWall.ang || 0);
    const ka = 0.58 + 0.32 * Math.sin(App.time * 8), mfade = clamp(p.mirrorWall.t / 0.4, 0, 1);
    c.globalAlpha = mfade;
    c.save(); _glow(c, '#bfeaff', 14); c.strokeStyle = '#bfeaff'; c.lineWidth = 2.4; c.setLineDash([12, 8]); c.beginPath(); c.arc(0, 0, 82, 0, TAU); c.stroke(); c.setLineDash([]); c.restore();
    for (let i = 0; i < 8; i++) {
      const a = i / 8 * TAU; c.save(); c.translate(Math.cos(a) * 82, Math.sin(a) * 82); c.rotate(a + Math.PI / 2);
      c.globalAlpha = ka * mfade; _glow(c, '#8fe8ff', 8);
      _poly(c, [-13, 0, -3, -9, 11, -7, 15, 2, 4, 10, -8, 7], i % 2 ? '#bfeaff' : '#e0c8ff', 2.2);
      c.restore();
    }
    c.restore();
  }
  // aura for overcome / frenzy
  if (p.buffs.overcome > 0) { c.save(); _glow(c, '#ffe08a', 24); c.strokeStyle = '#ffe08acc'; c.lineWidth = 3; c.beginPath(); c.ellipse(p.x, p.y - 28, 34, 44, 0, 0, TAU); c.stroke(); c.restore(); }
  if (p.buffs.frenzy > 0) { c.save(); _glow(c, '#ff3a3a', 22); c.strokeStyle = '#ff4a3acc'; c.lineWidth = 3; c.beginPath(); c.ellipse(p.x, p.y - 28, 32, 42, 0, 0, TAU); c.stroke(); c.restore(); }
  if (p.buffs.dr > 0) { c.save(); c.globalAlpha = .5; c.strokeStyle = '#d6dae0'; c.lineWidth = 4; c.beginPath(); c.ellipse(p.x, p.y - 28, 30, 40, 0, 0, TAU); c.stroke(); c.restore(); }

  const dir = Math.cos(p.aim) >= 0 ? 1 : -1;
  const pImg = GFX[p.cls];
  const pSheet = GFX['sheet24_' + p.cls] || GFX['sheet_' + p.cls];
  const curW = p.weapons[p.slot];
  const WP = (curW && typeof WEAPON_POSE !== 'undefined' && WEAPON_POSE[curW.type]) || (typeof WEAPON_POSE !== 'undefined' ? WEAPON_POSE.greatsword : { pose: 'heavy', lean: 0 });
  if (pImg) {
    // ---- high-quality raster survivor sprite (v2.3: 12직업 24프레임 — 걷기 12 + 공격 12, 계열 변형 시트 포함) ----
    const _fs0 = pSheet ? playerFrameSheet(p, playerSheetFrame(p)) : null;
    const H = _fs0 ? sheetRenderH(_fs0.fh) : 84, W = _fs0 ? H * _fs0.fw / _fs0.fh : H * pImg.width / pImg.height;
    // 1) 구르기 고스트 잔상
    if (p.ghosts && p.ghosts.length) {
      for (let i = 0; i < p.ghosts.length; i++) {
        const gh = p.ghosts[i]; const gk = clamp(1 - gh.t / 0.26, 0, 1);
        c.save(); c.globalAlpha = 0.42 * gk; c.translate(gh.x, gh.y - 24);
        c.rotate(gh.dir * (1 - gk) * 0.35);
        if (pSheet) { try { c.filter = 'brightness(0.32) saturate(0.45)'; } catch (e) { } drawPlayerSheetFrame(c, pSheet, p, W, H, 0, false); c.filter = 'none'; }
        else drawTinted(c, p.cls, '#1a0b10', 0, 24, H, gh.dir, {});
        c.restore();
      }
    }
    const rolling = p.rollT > 0;
    const rk = rolling ? clamp(1 - p.rollT / 0.22, 0, 1) : 0;
    const sk = rolling ? Math.sin(rk * Math.PI) : 0;
    // v2.3.4 공격 모션 — playerAtkPhase 단조 곡선(전진 lunge · 계열별 몸통 lean/sx/sy/lift). recoilT 별도 킥 제거(이중 되튀김 없음)
    const lunge = p.atkAnim ? ap.lunge : 0;
    // v2.0 묵직한 3박자 보행: 체중 이동 박자에서 몸이 가라앉고 좌우로 쏠린다 (촐싹거리지 않는 저주파)
    const walkBob = (p.moving && g.moving) ? (g.bob || 0) * 0.5 : Math.sin(App.time * 1.6) * 0.25;
    const crouch = (!rolling && WP.crouch) ? WP.crouch * (0.7 + 0.3 * Math.sin(g.phase * TAU)) : 0;
    const squash = (p.moving && g.moving && !rolling) ? 1 - Math.min(0.02, Math.max(0, g.bob || 0) * 0.0035) : 1;
    const bfx = rolling ? { al: 0, sx: 1, sy: 1, lift: 0 } : playerBodyFx(p, ap, WP, false);
    c.save();
    c.translate(p.x + Math.cos(p.aim) * lunge, p.y + Math.sin(p.aim) * lunge + crouch * 0.5 + bfx.lift);
    if (rolling) {
      // 낮게 숙여 미끄러지듯 묵직한 대쉬 — 회전·도약 없음, 살짝 웅크려 낮아진다
      c.translate(0, -H * 0.5 + sk * 5);
      c.scale(dir * (1 + sk * 0.05), 1 - sk * 0.13);
      c.translate(0, H * 0.5);
      if (p.invuln > 0) {
        const pul = 0.28 + Math.sin(App.time * 38) * 0.14;
        c.save(); c.globalCompositeOperation = 'lighter';
        drawTinted(c, p.cls, '#c98a3a', 0, 0, H * 1.06, 1, { alpha: pul, add: true });
        c.restore();
      }
      if (pSheet) drawPlayerSheetFrame(c, pSheet, p, W, H, 0, p.hitFlash > 0);
      else ctx_drawPlayerSprite(c, pImg, W, H, 0, p.hitFlash > 0);
    } else {
      if (p.invuln > 0) c.globalAlpha = 0.66 + Math.sin(App.time * 34) * 0.2;
      c.scale(dir, 1);
      c.rotate(bfx.al);
      c.scale(bfx.sx, squash * bfx.sy);
      // v2.2.1 무기 쥔 손 위치 — 스프라이트와 똑같은 변환을 손 좌표에 적용해 무기 파지점을 맞춘다
      {
        const _tx = p.x + Math.cos(p.aim) * lunge, _ty = p.y + Math.sin(p.aim) * lunge + crouch * 0.5 + bfx.lift;
        const _an = playerHandAnchor(p, pSheet ? playerSheetFrame(p) : null);
        const _al = bfx.al, _ca = Math.cos(_al), _sa = Math.sin(_al), _sx = bfx.sx, _sy = squash * bfx.sy;
        const _map = (ax, ay) => { const lx = ax * _sx, ly = (-ay - (walkBob + crouch)) * _sy; return [_tx + dir * (lx * _ca - ly * _sa), _ty + (lx * _sa + ly * _ca)]; };
        const _h1 = _map(_an.x, _an.y), _h2 = _map(-_an.x * 0.94, _an.y + 1.5);
        p._handX = _h1[0]; p._handY = _h1[1]; p._hand2X = _h2[0]; p._hand2Y = _h2[1];
      }
      if (pSheet) drawPlayerSheetFrame(c, pSheet, p, W, H, walkBob + crouch, p.hitFlash > 0);
      else ctx_drawPlayerSprite(c, pImg, W, H, walkBob + crouch, p.hitFlash > 0);
    }

    c.restore();
    // 걷기 다리·발 오버레이 (스프라이트 위) → 무기 쥔 장갑 손 → 무기
    if (!rolling) drawPlayerLegs(c, p, cls, dir, g);
    drawPlayerWeapon(c, p, dir);
    if (typeof drawBowCharge === 'function') drawBowCharge(c);   // v2.6.5 활 차지 게이지
    return;
  }
  c.save();
  c.translate(p.x, p.y);
  if (p.rollT > 0) {
    c.translate(0, -28); c.rotate(dir * (1 - p.rollT / 0.22) * TAU * 0.75); c.translate(0, 28);
  }
  if (p.invuln > 0 && p.rollT <= 0) c.globalAlpha = 0.6 + Math.sin(App.time * 40) * 0.25;
  drawSurvivor(c, cls, { t: App.time, moving: p.moving, dir, seed: 1, scale: 1.12 });
  c.restore();
  drawPlayerWeapon(c, p, dir);
  if (typeof drawBowCharge === 'function') drawBowCharge(c);   // v2.6.5 활 차지 게이지
}

function ctx_drawPlayerSprite(c, img, W, H, bob, flash) {
  const dy = -bob;
  c.drawImage(img, -W / 2, -H + dy, W, H);
  if (flash) { c.save(); c.globalCompositeOperation = 'lighter'; c.globalAlpha = 0.45; c.drawImage(img, -W / 2, -H + dy, W, H); c.restore(); }
}

/* v2.0 무기 들기 — 18종 무기 유형별 그립/각도/자세(어깨걸침·낮은 양손·쌍수·조준 사격·긴 자루 대각선·한 손 응용) */
function drawPlayerWeapon(c, p, dir) {
  const w = p.weapons[p.slot];
  if (!w || p.rollT > 0) return;
  const R = RARITY[w.rarity];
  const cls = CLASS_MAP[p.cls], pal = cls.pal;
  const WP = (typeof WEAPON_POSE !== 'undefined' && WEAPON_POSE[w.type]) || { pose: 'heavy', twoHand: false, tilt: -2.26, px: 8, py: -46, sc: 1.0 };
  const g = p.gait || {};
  const ap = p.atkAnim ? playerAtkPhase(p) : { phase: 'idle', arm: 0, arm2: 0, lean: 0, lunge: 0, lift: 0, dir: 1, arc: 0 };
  const moving = !!(p.moving && g.moving);
  /* v2.3.4 흔들림 제거 — 공격 중에는 무기 각도에 sway 를 일절 섞지 않는다(단조 궤적). 평소 호흡·걷기 흔들림도 절제 */
  const sway = p.atkAnim ? 0 : (moving ? Math.sin((g.phase || 0) * TAU) * (WP.pose === 'heavy' ? 0.022 : 0.012) : Math.sin(App.time * 1.4) * 0.0035);
  const walkBob = moving ? (g.bob || 0) * 0.14 : 0;
  const bx = p.x + Math.cos(p.aim) * (p.atkAnim ? ap.lunge : 0);
  const by = p.y + Math.sin(p.aim) * (p.atkAnim ? ap.lunge : 0) - walkBob;
  const atkAmp = p.atkAnim ? (p.atkAnim.arc ? clamp(p.atkAnim.arc / 1.5, 0.55, 1.12) : 1) : 1;
  // ---- 자세별 무기 각도 (v2.3.4: 평소 들기 자세 7계열 뚜렷이 차별화 + 공격 궤적은 계열별 단조 곡선) ----
  let ang;
  if (p.atkAnim) {
    const fam = ap.fam || 'heavy';
    /* v2.5.1 각도 반전 버그 수정 — 공격 중 무기 회전(수직 궤적)의 좌우 대칭 기준을
     매 타격마다 번갈아 뒤집히는 swingDir(ap.dir = 수평 슬래시 이펙트용 좌우 교대값)이 아니라
     '조준선의 좌우(adir)' 로 고정한다.
     · 우향(aim≈0, adir=+1): ang = aim + arm → windup 은 위로 젖혀 들고(arm<0) → impact 는 전방 아래로 내려찍기(arm>0)
     · 좌향(aim≈π, adir=-1): ang = aim - arm → 우향 궤적의 정확한 좌우 거울상(위로 젖힘 → 전방 아래 내려찍기)
     이전에는 heavy·twin·lash·throw 가 ap.dir(±1 교대)를 곱해 2번째 휘두름마다 궤적이 상하 반전됐고,
     gun·thrust·cast 는 좌우 반전이 없어 좌향에서 좌우가 뒤집혔다(손잡이 폼멜이 먼저 나가고 칼날이 뒤따라오는 포즈의 원인). */
    const adir = Math.cos(p.atkAnim.aim) >= 0 ? 1 : -1;
    if (fam === 'gun') ang = p.atkAnim.aim + ap.arm * adir;                           // 조준선 고정 + 총구 축 직선 반동(반동은 양쪽 모두 위로 튄다)
    else if (fam === 'thrust') ang = p.atkAnim.aim + ap.arm * 0.55 * adir;             // 낮고 길게 수평으로 겨눈 채 직선 찌르기
    else if (fam === 'cast') ang = p.atkAnim.aim + ap.arm * 0.90 * adir;               // 매개체를 높이 치켜올렸다 앞으로 방출
    else ang = p.atkAnim.aim + ap.arm * adir * atkAmp;                                 // heavy · twin · lash · throw 단조 휘두름 궤적
  } else if (WP.pose === 'heavy') {
    ang = dir > 0 ? WP.tilt + sway : Math.PI - WP.tilt - sway;      // 어깨 위/뒤로 비스듬히 걸침
  } else {
    ang = p.aim + WP.tilt * dir + sway;                             // twin(낮게 X 교차)·thrust(수평 겨눔)·gun(수평 정조준)·cast(세워들기/펼쳐들기)·lash(감아들기)·throw(어깨 위 들어올리기)
  }
  // ---- 파지점 = 스프라이트의 무기 쥔 손 (v2.2.1: drawPlayer가 프레임별 손 좌표를 계산해 둔 값) ----
  let hx, hy;
  if (p._handX != null) { hx = p._handX; hy = p._handY; }
  else {
    let kick = 0;
    if (p.recoilT > 0) { const qk = p.recoilT / (p.recoilDur || 0.16); kick = (w.type === 'musket' ? 3.2 : w.type === 'shotgun' ? 2.6 : w.type === 'revolver' ? 1.5 : w.type === 'crossbow' ? 1.2 : 1.0) * Math.sin(clamp(qk, 0, 1) * Math.PI * 0.9 + 0.1) * qk; }
    hx = bx + dir * WP.px + Math.cos(p.aim) * 2 - Math.cos(p.aim) * kick;
    hy = by + WP.py + walkBob * 0.3 - Math.sin(p.aim) * kick;
  }

  // ---- v2.3.2 '손+무기' 일체형 파츠 — 손·장갑·무기가 한 그림으로 그려진 hw_<type> 를 주 손 피벗에 그린다.
  //      일체형 파츠가 로드돼 있으면 코드 손가락(wHandBack/wHandFront)·보조 손 두 번째 손을 그리지 않는다(양손 무기는 두 손이 파츠에 포함).
  //      파츠 미로드 폴백 시에만 v2.3.1 3레이어(손등 → 무기 → 손가락) 경로를 쓴다.
  const HW = (typeof handWeaponSpriteInfo === 'function') ? handWeaponSpriteInfo(w.type) : null;
  const wsc = WP.sc * (0.86 + w.rarity * 0.04);
  const g2 = (!HW && WP.twoHand) ? weaponGrip2World(w.type, hx, hy, ang, wsc) : null;   // v2.3.4 한 손 파지 통일(twoHand 전부 false) — 폴백도 주 손 1개만 그린다
  if (!HW) {
    drawWeaponArm(c, p, cls, dir, hx, hy, ang, !!WP.twoHand, pal, bx, by);        // 주 손: 손등(뒤 레이어)
    if (g2) wHandBack(c, g2.x, g2.y, ang, 3.7, pal);
  }
  // 쌍단검·권갑 반대 손 — 일체형 파츠는 같은 파츠를 반대 손에도 하나 더 배치한다
  const twinWield = (w.type === 'twin_daggers' || w.type === 'gauntlet');
  let ox = 0, oy = 0, oa = 0;
  if (twinWield) {
    if (p._hand2X != null) { ox = p._hand2X; oy = p._hand2Y; }
    else { ox = bx - dir * 9 - Math.cos(p.aim) * 2; oy = by - 31 + walkBob * 0.5 + (p.atkAnim ? ap.arm * 4 * dir : 0); }
    oa = p.atkAnim ? (p.atkAnim.aim + (ap.arm2 != null ? ap.arm2 : -ap.arm * 0.85) * (Math.cos(p.atkAnim.aim) >= 0 ? 1 : -1) * atkAmp) : (p.aim + (typeof TWIN_OFF_TILT !== 'undefined' ? TWIN_OFF_TILT : 0.56) * dir + sway * 1.2);
    if (!HW) drawWeaponArm(c, p, cls, dir, ox, oy, oa, false, pal, bx, by);
  }

  // ---- 희귀도 오라 + 궤도 파편 ----
  if (w.rarity >= 1) {
    c.save();
    const mx = hx + Math.cos(ang) * 22, my = hy + Math.sin(ang) * 22;
    const ac = w.rarity === 1 ? '#6f8aa6' : w.rarity === 2 ? '#8a2a22' : '#5a3f96';
    const ag = c.createRadialGradient(mx, my, 2, mx, my, 34 + w.rarity * 6);
    ag.addColorStop(0, ac + (w.rarity >= 2 ? '66' : '44')); ag.addColorStop(1, ac + '00');
    c.fillStyle = ag; c.globalAlpha = 0.6 + Math.sin(App.time * 7 + w.uid) * 0.12;
    c.beginPath(); c.arc(mx, my, 34 + w.rarity * 6, 0, TAU); c.fill();
    c.restore();
    if (w.rarity >= 2) {
      c.save(); c.translate(mx, my);
      const n = w.rarity === 3 ? 4 : 3;
      for (let i = 0; i < n; i++) {
        const a = App.time * (w.rarity === 3 ? 2.6 : 2.1) + i * TAU / n;
        const rr = 22 + Math.sin(App.time * 4 + i) * 4;
        const sx = Math.cos(a) * rr, sy = Math.sin(a) * rr * 0.7;
        c.save(); c.translate(sx, sy); c.rotate(a);
        c.save(); _glow(c, ac, 8); _poly(c, [-4, 0, 0, -3, 4, 0, 0, 3], w.rarity === 3 ? '#d9c2ff' : '#ffb0a0', 1.2); c.restore();
        c.restore();
      }
      c.restore();
    }
  }
  // ---- 공격 중 무기 잔상 제거 (v2.1.1: 궤적 잔상이 무기 완전체를 1~2겹 더 그려 '무기가 여러 개 겹쳐 보이던' 문제 수정)
  // 휘두름은 팔·손 관절 회전 + 몸통 런지 + 검기 호(fx slash) 만으로 표현하고, 들고 있는 무기는 항상 한 자루만 그린다.
  const _oathTier = (w.type === 'oath_steel_sword' && typeof oathSwordTier === 'function' && p.cls === 'nameless_knight') ? oathSwordTier() : 0;
  const drawHeld = (x, y, a, scMul, solo) => {
    c.save(); c.translate(x, y); c.rotate(a); if (Math.cos(a) < 0) c.scale(1, -1);
    const sc = WP.sc * (0.86 + w.rarity * 0.04) * (scMul || 1);
    c.scale(sc, sc);
    const opt = HW ? { hw: true, solo: !!solo, tier: _oathTier } : (solo ? { solo: true, tier: _oathTier } : { tier: _oathTier });
    if (w.rarity >= 2 && p.atkAnim) { c.save(); _glow(c, R.glow, w.rarity === 3 ? 18 : 12); drawWeaponShape(c, w.type, w.rarity, App.time, opt); c.restore(); }
    else drawWeaponShape(c, w.type, w.rarity, App.time, opt);
    c.restore();
  };
  // 주 손 무기 — 일체형 파츠(hw)면 손가락·엄지·보조 손이 이미 파츠 안에 들어 있다
  drawHeld(hx, hy, ang, 1, twinWield);
  if (!HW) {
    wHandFront(c, hx, hy, ang, 4.0, pal);
    if (g2) wHandFront(c, g2.x, g2.y, ang, 3.7, pal);
  }
  // 쌍단검·권갑 — 반대 손에도 하나 더 (일체형 파츠면 같은 파츠를 하나 더, 폴백이면 코드 손가락)
  if (twinWield) {
    drawHeld(ox, oy, oa, w.type === 'gauntlet' ? 1.0 : 0.92, true);
    if (!HW) wHandFront(c, ox, oy, oa, 3.9, pal);
  }
}

/* ---- darkness layer ---- */
function drawDarkness(c, W, H, Z, camX, camY, shX, shY) {
  if (!darkCv) return;
  const dw = darkCv.width, dh = darkCv.height, d = darkCtx;
  const sx = dw / W, sy = dh / H;
  d.setTransform(1, 0, 0, 1, 0, 0);
  d.globalCompositeOperation = 'source-over';
  d.clearRect(0, 0, dw, dh);
  // v1.0.0: 칠흑에 가까운 어둠 — 좁고 짙은 황금빛 횃불만 발밑을 비춘다
  d.fillStyle = 'rgba(4,2,5,0.972)';
  d.fillRect(0, 0, dw, dh);
  d.globalCompositeOperation = 'destination-out';
  const toScr = (wx, wy) => ({ x: ((wx - camX) * Z + W / 2 + shX) * sx, y: ((wy - camY) * Z + H / 2 + shY) * sy });
  const hole = (wx, wy, rad, str) => {
    const s = toScr(wx, wy), r = rad * Z * sx;
    if (r <= 0) return;
    const g = d.createRadialGradient(s.x, s.y, r * 0.1, s.x, s.y, r);
    g.addColorStop(0, `rgba(0,0,0,${str})`); g.addColorStop(0.42, `rgba(0,0,0,${str * 0.86})`); g.addColorStop(0.78, `rgba(0,0,0,${str * 0.3})`); g.addColorStop(1, 'rgba(0,0,0,0)');
    d.fillStyle = g; d.beginPath(); d.arc(s.x, s.y, r, 0, TAU); d.fill();
  };
  // player torch — v2.1: 시야 원은 고정 반경, 흔들림 없이 은은한 밝기 호흡만 (어둠 경계가 춤추지 않게)
  const lr = lightRadius();
  hole(player.x, player.y - 20, lr, 0.99);
  if (player.buffs.lightT > 0) hole(player.x, player.y - 20, lr * 1.45, 0.7);
  // wall torches (작고 옅게) — 보스 방은 보스 격파 순간 점화(torchLitK 0→1)까지 소등, 이후 미세·저주파 숨쉬기만
  const tlit = (typeof torchLitK === 'function') ? torchLitK() : 1;
  if (tlit > 0.02) for (const tx of torchXs()) hole(tx, RX(96), RX(64 + Math.sin(App.time * 1.1 + tx) * 1.2) * (0.45 + 0.55 * tlit), 0.55 * Math.min(1, tlit * 1.4));
  // 보스·중간보스는 어둠 속에서도 윤곽이 겨우 드러난다 (추격 압박)
  for (const e of enemies) {
    if (e.dead || !(e.boss || e.miniboss)) continue;
    const bh = enemySprH(e);
    hole(e.x, e.y - bh * 0.42, (e.miniboss ? 150 : 200) + Math.sin(App.time * 0.6) * 1.5, e.miniboss ? 0.56 : 0.62);
  }
  // 저주받은 엘리트는 어둠 속에서도 붉은 보랏빛 오라로 드러난다
  for (const e of enemies) {
    if (e.dead || !e.cursed) continue;
    const ch = enemySprH(e);
    hole(e.x, e.y - ch * 0.45, 98 + Math.sin(App.time * 0.8 + e.uid) * 1.2, 0.5);
  }
  // doors glow — 클리어된 방의 열린 문은 밝게, 전투 중 닫힌 문 3개도 윤곽(철문·자물쇠)이 보이도록 약하게
  if (run.doors && run.room.cleared) for (const dr of run.doors) hole(dr.x, RX(96), RX(88), 0.72);
  else if (run.room.type !== 'boss') for (const dx of doorXs3()) hole(dx, RX(98), RX(62), 0.34);
  /* v2.5.0 파티원 — 다른 파티원 주변도 은은하게 밝혀 서로의 빈사·부활 위치를 볼 수 있게 */
  if (typeof partyMembers === 'function') {
    for (const m of partyMembers()) { if (!m || m.isMe) continue; hole(m.rx, m.ry - 20, m.down ? RX(92) : RX(150), m.down ? 0.55 : 0.7); }
  }
  // objects glow
  for (const o of objects) {
    if (o.kind === 'campfire') hole(o.x, o.y - 24, 165 + Math.sin(App.time * 0.9) * 1.5, 0.95);
    else if (o.kind === 'altar') hole(o.x, o.y - 56, 105, 0.72);
    else if (o.kind === 'confession') hole(o.x, o.y - 40, 100, 0.72);
    else if (o.kind === 'rift') hole(o.x, o.y - 44, 118, 0.78);
    else if (o.kind === 'chest' && !o.opened) hole(o.x, o.y - 20, 66, 0.48);
    else if (o.kind === 'stairs') hole(o.x, o.y, 124 + Math.sin(App.time * 0.9 + 1.3) * 1.5, 0.82);
    else if (o.kind === 'exit_gate') hole(o.x, o.y - 64, 116 + Math.sin(App.time * 0.9) * 1.2, 0.8);
    else if (o.kind === 'event' && !o.used) hole(o.x, o.y - 30, 84 + Math.sin(App.time * 1.1 + o.seed) * 3, 0.62);
  }
  for (const p of pickups) {
    if (p.kind === 'weapon' || p.kind === 'relic' || p.kind === 'remains' || p.kind === 'rune' || p.kind === 'heart') hole(p.x, p.y - 8, p.kind === 'weapon' ? 58 : 42, 0.58);
  }
  hole(player.x, player.y - 20, lr * 0.46, 0.5); // hot core
  // fx lights
  for (const f of fx) {
    if (f.type === 'explosion' || f.type === 'pillar') hole(f.x, f.y, (f.r || f.w || 90) * 1.6, 0.85);
    else if (f.type === 'execSlam') hole(f.x, f.y + 12, 150, 0.75);
    else if (f.type === 'shockwave') hole(f.x, f.y, lerp(f.r0, f.r1, clamp(f.t / f.dur, 0, 1)) * 1.25, 0.55);
    else if (f.type === 'crack') hole(f.x, f.y, f.r * 1.2, 0.5);
    else if (f.type === 'rune') hole(f.x, f.y, f.r * 1.05, 0.55);
    else if (f.type === 'muzzle') hole(f.x, f.y, 100, 0.55);
    else if (f.type === 'flame') hole(f.x, f.y, f.r * 4, 0.6);
    else if (f.type === 'flask') hole(f.x, f.y, 70, 0.5);
    else if (f.type === 'thornring') hole(f.x, f.y, 120, 0.5);
  }
  for (const z of zones) { if (z.type === 'holy') hole(z.x, z.y, 150, 0.8); else hole(z.x, z.y, z.r * 1.2, 0.68); }
  // v2.0 환경 함정: 예고·발동 순간만 은은하게 드러난다
  for (const tr of traps) { if (tr.state === 'active') hole(tr.x, tr.y, tr.r * 1.25, 0.62); else if (tr.state === 'warn') hole(tr.x, tr.y, tr.r * 0.95, 0.3 + tr.k * 0.28); }
  d.globalCompositeOperation = 'source-over';
  c.drawImage(darkCv, 0, 0, W, H);
  // warm torchlight glow (additive) around the survivor
  const ps = toScr(player.x, player.y - 20);
  const px = ps.x / sx, py = ps.y / sy, pr = lightRadius() * Z * 1.02;
  c.save(); c.globalCompositeOperation = 'lighter';
  const wg = c.createRadialGradient(px, py, pr * 0.04, px, py, pr);
  const breath = 0.02 * Math.sin(App.time * 0.9);
  wg.addColorStop(0, `rgba(255,172,92,${(0.34 + breath).toFixed(3)})`); wg.addColorStop(0.42, `rgba(226,122,50,${(0.14 + breath * 0.5).toFixed(3)})`); wg.addColorStop(1, 'rgba(180,90,30,0)');
  c.fillStyle = wg; c.fillRect(0, 0, W, H);
  c.restore();
}

/* ---- screen-space fear / madness borders ---- */
function drawScreenFx(c, W, H) {
  const p = player;
  // v1.0.0 상시 짙은 암전 비네팅 — 화면 외곽은 칠흑의 고딕 공포
  {
    const vg = c.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.26, W / 2, H / 2, Math.max(W, H) * 0.64);
    vg.addColorStop(0, 'rgba(2,1,3,0)'); vg.addColorStop(0.55, 'rgba(2,1,3,0.34)'); vg.addColorStop(1, 'rgba(1,1,2,0.84)');
    c.fillStyle = vg; c.fillRect(0, 0, W, H);
  }
  // low HP pulse
  const hpF = p.hp / p.maxHp;
  if (hpF < 0.35) {
    const a = (0.35 - hpF) * 1.6 * (0.55 + Math.sin(App.time * 6) * 0.35);
    const g = c.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.max(W, H) * 0.72);
    g.addColorStop(0, 'rgba(120,10,16,0)'); g.addColorStop(1, `rgba(150,10,16,${a.toFixed(3)})`);
    c.fillStyle = g; c.fillRect(0, 0, W, H);
  }
  // hurt flash
  if (p.hitFlash > 0) { c.fillStyle = `rgba(200,30,30,${(p.hitFlash * 0.9).toFixed(3)})`; c.fillRect(0, 0, W, H); }

  // FEAR vignette (dark ink creeping from edges) + eyes
  const fearF = p.fear / 100 + (p.buffs.panic > 0 ? 0.35 : 0);
  if (fearF > 0.15) {
    const k = clamp(fearF, 0, 1.2);
    const g = c.createRadialGradient(W / 2, H / 2, Math.min(W, H) * (0.62 - k * 0.34), W / 2, H / 2, Math.max(W, H) * (0.86 - k * 0.16));
    g.addColorStop(0, 'rgba(4,2,8,0)'); g.addColorStop(0.62, `rgba(4,2,8,${(k * 0.62).toFixed(3)})`); g.addColorStop(1, `rgba(2,1,5,${(0.55 + k * 0.42).toFixed(3)})`);
    c.fillStyle = g; c.fillRect(0, 0, W, H);
    // creeping ink tendrils
    if (fearF > 0.4) {
      c.save(); c.globalAlpha = clamp((fearF - 0.4) * 1.4, 0, .85); c.fillStyle = '#050208';
      const n = 16;
      for (let i = 0; i < n; i++) {
        const edge = i % 4, tt = (i / 4 | 0) / 4 + 0.08;
        const wob = Math.sin(App.time * 1.8 + i * 1.7) * 0.04;
        let bx, by;
        if (edge === 0) { bx = W * (tt + wob); by = 0; } else if (edge === 1) { bx = W * (tt + wob); by = H; }
        else if (edge === 2) { bx = 0; by = H * (tt + wob); } else { bx = W; by = H * (tt + wob); }
        const len = Math.min(W, H) * (0.1 + k * 0.16) * (0.7 + 0.5 * Math.abs(Math.sin(App.time * 1.3 + i)));
        c.beginPath(); c.ellipse(bx, by, len, len * 0.42, edge < 2 ? 0.2 * Math.sin(App.time + i) : 1.3, 0, TAU); c.fill();
      }
      c.restore();
    }
    // eyes in the darkness
    if (fearF > 0.45) {
      const nE = Math.floor((fearF - 0.45) * 12);
      c.save();
      for (let i = 0; i < nE; i++) {
        const a = i * 2.4 + 0.6, edge = i % 4;
        const pull = 0.04 + (i % 3) * 0.035;
        let ex, ey;
        if (edge === 0) { ex = W * ((i * 0.23 + 0.11) % 1); ey = H * pull; }
        else if (edge === 1) { ex = W * ((i * 0.31 + 0.17) % 1); ey = H * (1 - pull); }
        else if (edge === 2) { ex = W * pull; ey = H * ((i * 0.29 + 0.13) % 1); }
        else { ex = W * (1 - pull); ey = H * ((i * 0.37 + 0.21) % 1); }
        const blink = (Math.sin(App.time * 1.4 + i * 2.2) > -0.8) ? 1 : 0.15;
        const size = Math.min(W, H) * 0.016;
        // purple sclera
        c.save(); c.translate(ex, ey); c.rotate(rand(-0.3, 0.3));
        c.shadowColor = '#9a6bff'; c.shadowBlur = 14;
        c.fillStyle = 'rgba(210,190,255,0.9)'; c.beginPath(); c.ellipse(0, 0, size * 1.5, size * blink, 0, 0, TAU); c.fill();
        c.shadowBlur = 0; c.fillStyle = '#3a1c6a'; c.beginPath(); c.arc(-size * 0.4, 0, size * 0.56, 0, TAU); c.fill();
        c.fillStyle = '#0a0410'; c.beginPath(); c.arc(-size * 0.4, 0, size * 0.26, 0, TAU); c.fill();
        c.restore();
      }
      c.restore();
    }
  }
  // MADNESS crimson lightning border
  const madF = p.madness / 100 + (p.buffs.frenzy > 0 ? 0.35 : 0);
  if (madF > 0.2) {
    const k = clamp(madF, 0, 1.2);
    c.save();
    const g = c.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.45, W / 2, H / 2, Math.max(W, H) * 0.74);
    g.addColorStop(0, 'rgba(180,20,26,0)'); g.addColorStop(1, `rgba(170,16,22,${(k * 0.42).toFixed(3)})`);
    c.fillStyle = g; c.fillRect(0, 0, W, H);
    // jagged crimson arcs along edges
    const bolts = Math.floor(3 + k * 9);
    c.strokeStyle = '#ff3340'; c.shadowColor = '#ff2030'; c.shadowBlur = 14; c.lineCap = 'round';
    for (let i = 0; i < bolts; i++) {
      const seed = Math.floor(App.time * 14) + i * 17;
      const rr = _seed(seed * 977 + 13);
      const edge = Math.floor(rr() * 4), pos = rr() * 0.94 + 0.03, len = 0.04 + rr() * 0.1 * (0.5 + k);
      let x0, y0, x1, y1;
      const inset = 6;
      if (edge === 0) { x0 = W * pos; y0 = inset; x1 = W * (pos + len) * 1; y1 = inset; }
      else if (edge === 1) { x0 = W * pos; y0 = H - inset; x1 = W * (pos + len); y1 = H - inset; }
      else if (edge === 2) { x0 = inset; y0 = H * pos; x1 = inset; y1 = H * (pos + len); }
      else { x0 = W - inset; y0 = H * pos; x1 = W - inset; y1 = H * (pos + len); }
      c.lineWidth = 1.6 + rr() * 2.6;
      c.beginPath(); c.moveTo(x0, y0);
      const steps = 6;
      for (let s = 1; s <= steps; s++) {
        const t = s / steps;
        let px = lerp(x0, x1, t), py = lerp(y0, y1, t);
        const jit = (rr() - 0.5) * Math.min(W, H) * 0.045;
        if (edge < 2) py += jit; else px += jit;
        c.lineTo(px, py);
      }
      c.stroke();
      if (rr() < 0.25) { c.lineWidth = 1.2; c.beginPath(); c.moveTo(lerp(x0, x1, .5), lerp(y0, y1, .5)); c.lineTo(lerp(x0, x1, .5) + (edge < 2 ? 0 : -W * 0.04), lerp(y0, y1, .5) + (edge < 2 ? -H * 0.04 : 0)); c.stroke(); }
    }
    c.restore();
  }
  // panic/collapse subtle desaturate-ish overlay
  if (p.buffs.collapse > 0) { c.fillStyle = 'rgba(40,40,46,0.22)'; c.fillRect(0, 0, W, H); }
}
