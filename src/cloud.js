/* ============================================================
   돌이킬 수 없는 길 (NO RETURN) — cloud.js
   Supabase Auth(아이디·이메일 + 비밀번호) + 클라우드 계정 저장 (no_return_saves)
   - 마나 던전과 같은 Supabase 프로젝트·같은 아이디 규격(@mana.dungeon.app)
   - 마나 던전의 player_saves 표는 절대 건드리지 않는다 (전용 표 no_return_saves)
   - 로컬↔클라우드 병합은 데이터를 잃지 않는 방향(젬 max, 도감·해금 합집합, 레벨·기록 max)
   ============================================================ */
'use strict';

const SB_URL = 'https://vctufuoqxyfdfcmusjhu.supabase.co';
const SB_KEY = 'sb_publishable_Mf82JIVJ9HoSt39hzWr-cQ_Mmpk6Hoh';
const SB_STORE = 'noReturn.sb.v1';            // 로그인 세션(access/refresh/expires_at/user/username)
const SB_META = 'noReturn.cloud.meta.v1';     // 로컬 변경 시각·마지막 동기화 시각
const SB_DOMAIN = '@mana.dungeon.app';        // work/gh-mana-dungeon/index.html 의 SB_DOMAIN 과 동일
const SB_TABLE = '/rest/v1/no_return_saves';
const SB_DEBOUNCE = 1200, SB_MIN_GAP = 4000;
const SB_KEEPALIVE_MAX = 60 * 1024;           // keepalive 본문 64KB 제한(브라우저 정책)

let sbSess = null, sbRefreshP = null, sbSyncP = null;
let sbTimer = null, sbSending = false, sbDirty = false, sbAgain = false, sbLastPush = 0;
let sbApplying = false, sbStatus = 'idle', sbLastError = '';
const sbDbg = { calls: [], pushes: 0, pulls: 0, refreshes: 0, keepalives: 0, lastReason: '' };

/* ---------------- session ---------------- */
function sbRead() {
  if (sbSess) return sbSess;
  try {
    const s = JSON.parse(localStorage.getItem(SB_STORE) || 'null');
    if (s && s.access_token && s.user && s.user.id) { sbSess = s; return s; }
  } catch (e) { }
  return null;
}
function sbWrite(s) { sbSess = s; try { localStorage.setItem(SB_STORE, JSON.stringify(s)); } catch (e) { } }
function sbWipe() { sbSess = null; try { localStorage.removeItem(SB_STORE); } catch (e) { } }
function sbName() {
  const s = sbRead(); if (!s) return '';
  return s.username || (s.user && s.user.email ? String(s.user.email).split('@')[0] : '모험가');
}
function sbValid(s) { return !!(s && s.access_token && (!s.expires_at || Date.now() < s.expires_at - 60000)); }
function sbMetaName(u) {
  try {
    const m = (u && u.user_metadata) || {};
    return m.username || (u && u.email ? String(u.email).split('@')[0] : '모험가');
  } catch (e) { return '모험가'; }
}
function sbMetaRead() { try { return JSON.parse(localStorage.getItem(SB_META) || 'null') || {}; } catch (e) { return {}; } }
function sbMetaWrite(m) { try { localStorage.setItem(SB_META, JSON.stringify(m)); } catch (e) { } }
function sbEsc(v) {
  return String(v == null ? '' : v).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function sbFmtTime(iso) {
  try { const d = new Date(iso); if (isNaN(d.getTime())) return ''; const p = n => String(n).padStart(2, '0'); return `${p(d.getHours())}:${p(d.getMinutes())}`; } catch (e) { return ''; }
}
// UTF-8 바이트 길이 — keepalive 본문 크기 판정용 (TextEncoder 없는 구형 WebView 대응)
function sbUtf8Len(str) {
  let n = 0; const s = String(str == null ? '' : str);
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    if (c < 0x80) n += 1;
    else if (c < 0x800) n += 2;
    else if (c >= 0xd800 && c < 0xdc00 && i + 1 < s.length) { n += 4; i++; }
    else n += 3;
  }
  return n;
}

/* ---------------- HTTP (Supabase REST/Auth, SDK 없이 fetch만) ---------------- */
async function sbHttp(path, o) {
  o = o || {};
  const h = Object.assign({ apikey: SB_KEY }, o.headers || {});
  if (o.token) h.Authorization = 'Bearer ' + o.token;
  if (o.body != null) h['Content-Type'] = 'application/json';
  const bstr = o.body == null ? undefined : (typeof o.body === 'string' ? o.body : JSON.stringify(o.body));
  const fopt = { method: o.method || 'GET', headers: h, body: bstr, cache: 'no-store' };
  let usedKeepalive = false;
  if (o.keepalive && bstr != null && sbUtf8Len(bstr) <= SB_KEEPALIVE_MAX) { fopt.keepalive = true; usedKeepalive = true; }
  if (sbDbg.calls.length >= 80) sbDbg.calls.shift();
  sbDbg.calls.push({ m: fopt.method, path: path.split('?')[0], keepalive: usedKeepalive, at: Date.now() });
  if (usedKeepalive) sbDbg.keepalives++;
  try {
    const r = await fetch(SB_URL + path, fopt);
    const txt = await r.text();
    let d = null;
    if (txt) { try { d = JSON.parse(txt); } catch (e) { d = { message: txt }; } }
    return { ok: r.ok, status: r.status, d: d };
  } catch (e) {
    return { ok: false, status: 0, d: null };
  }
}

/* 토큰 갱신 — 진행 중인 요청이 있으면 같은 프로미스를 함께 써서 refresh_token 중복 사용(Supabase reuse 감지)을 막는다 */
function sbRefresh(force) {
  const s = sbRead();
  if (!s) return Promise.resolve(null);
  if (!force && sbValid(s)) return Promise.resolve(s.access_token);
  if (sbRefreshP) return sbRefreshP;
  if (!s.refresh_token) { sbWipe(); return Promise.resolve(null); }
  sbRefreshP = (async () => {
    try {
      sbDbg.refreshes++;
      const r = await sbHttp('/auth/v1/token?grant_type=refresh_token', { method: 'POST', body: { refresh_token: s.refresh_token } });
      if (!r.ok || !r.d || !r.d.access_token) {
        if (r.status === 400 || r.status === 401 || r.status === 403) sbWipe();
        return null;
      }
      const ns = Object.assign({}, s, {
        access_token: r.d.access_token,
        refresh_token: r.d.refresh_token || s.refresh_token,
        expires_at: Date.now() + ((r.d.expires_in || 3600) * 1000),
        user: r.d.user || s.user
      });
      sbWrite(ns);
      return ns.access_token;
    } catch (e) {
      return null;
    } finally {
      sbRefreshP = null;
    }
  })();
  return sbRefreshP;
}
async function sbRest(path, o) {
  let tok = await sbRefresh();
  if (!tok) return { ok: false, status: 401, d: null };
  let r = await sbHttp(path, Object.assign({}, o, { token: tok }));
  if (r.status === 401) {
    // 다른 요청이 이미 토큰을 새로 바꿔 뒀으면 그 토큰으로 바로 재시도, 아니면 강제 갱신
    const cur = sbRead();
    if (cur && cur.access_token && cur.access_token !== tok && sbValid(cur)) tok = cur.access_token;
    else tok = await sbRefresh(true);
    if (tok) r = await sbHttp(path, Object.assign({}, o, { token: tok }));
  }
  return r;
}
function sbErr(r) {
  const d = (r && r.d) || {};
  const m = String(d.error_description || d.msg || d.message || d.error || '');
  if (/invalid login credentials/i.test(m)) return '아이디 또는 비밀번호가 맞지 않아요';
  if (/already registered|already exists|user already/i.test(m)) return '이미 있는 아이디예요. 로그인해 주세요';
  if (/password/i.test(m) && /(least|short|weak|characters)/i.test(m)) return '비밀번호는 6자 이상으로 해 주세요';
  if (/rate limit|too many/i.test(m)) return '잠시 뒤에 다시 시도해 주세요';
  if (r && r.status === 404) return '클라우드 저장소가 아직 준비되지 않았어요';
  if (!r || r.status === 0) return '인터넷 연결을 확인해 주세요';
  return m || ('오류가 났어요 (HTTP ' + r.status + ')');
}
function sbIsNoTable(r) {
  const d = (r && r.d) || {};
  const code = String(d.code || '');
  const msg = String(d.message || d.error_description || d.error || '');
  return !!(r && r.status === 404 && (code === 'PGRST205' || code === '42P01' || /no_return_saves/i.test(msg)));
}
// 표에 대한 권한(grant)·정책이 아직 없을 때 (42501 permission denied) — 세션은 살리고 '저장소 준비'로 안내
function sbIsNoPerm(r) {
  if (!r) return false;
  const d = r.d || {};
  const code = String(d.code || '');
  const msg = String(d.message || d.error_description || d.error || '');
  return code === '42501' || /permission denied for table|row-level security policy/i.test(msg);
}

/* ---------------- Auth: 마나 던전과 동일 규격 ---------------- */
function sbIdOf(raw) {
  const v = String(raw == null ? '' : raw).trim();
  if (!v) return { err: '아이디를 입력해 주세요' };
  if (v.indexOf('@') >= 0) {
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) return { err: '이메일 형식이 맞지 않아요' };
    return { email: v.toLowerCase(), username: v.split('@')[0] };
  }
  if (!/^[A-Za-z0-9]{2,20}$/.test(v)) return { err: '아이디는 영문·숫자 2~20자로 해 주세요' };
  return { email: v.toLowerCase() + SB_DOMAIN, username: v.toLowerCase() };
}
async function sbSignIn(raw, pw) {
  const m = sbIdOf(raw); if (m.err) return { ok: 0, why: m.err };
  if (!pw || pw.length < 6) return { ok: 0, why: '비밀번호는 6자 이상으로 해 주세요' };
  const r = await sbHttp('/auth/v1/token?grant_type=password', { method: 'POST', body: { email: m.email, password: pw } });
  if (!r.ok || !r.d || !r.d.access_token) return { ok: 0, why: sbErr(r) };
  sbWrite({
    access_token: r.d.access_token, refresh_token: r.d.refresh_token,
    expires_at: Date.now() + ((r.d.expires_in || 3600) * 1000),
    user: r.d.user, username: m.username || sbMetaName(r.d.user)
  });
  return { ok: 1 };
}
async function sbSignUp(raw, pw) {
  const m = sbIdOf(raw); if (m.err) return { ok: 0, why: m.err };
  if (!pw || pw.length < 6) return { ok: 0, why: '비밀번호는 6자 이상으로 해 주세요' };
  const r = await sbHttp('/auth/v1/signup', { method: 'POST', body: { email: m.email, password: pw, data: { username: m.username } } });
  if (!r.ok) return { ok: 0, why: sbErr(r) };
  if (r.d && r.d.access_token && r.d.user) {
    sbWrite({
      access_token: r.d.access_token, refresh_token: r.d.refresh_token,
      expires_at: Date.now() + ((r.d.expires_in || 3600) * 1000),
      user: r.d.user, username: m.username
    });
    return { ok: 1 };
  }
  return await sbSignIn(raw, pw);   // 바로 세션을 주지 않는 설정이면 로그인으로 마무리
}

/* ---------------- 안전 병합 (로컬 ↔ 클라우드, 절대 0으로 덮어쓰지 않음) ---------------- */
function sbClone(o) { try { return JSON.parse(JSON.stringify(o)); } catch (e) { return null; } }
function sbNormSave(raw) {
  const d = defaultSave();
  if (!raw || typeof raw !== 'object') return d;
  const s = sbClone(raw) || d;
  s.v = 1;
  s.gems = Math.max(0, Math.floor(Number(s.gems) || 0));
  s.totalGems = Math.max(0, Math.floor(Number(s.totalGems) || 0));
  s.classes = (s.classes && typeof s.classes === 'object') ? s.classes : {};
  CLASSES.forEach(c => {
    const def = d.classes[c.id];
    let rec = s.classes[c.id];
    if (!rec || typeof rec !== 'object') rec = sbClone(def);
    rec.unlocked = !!rec.unlocked;
    rec.level = Math.max(1, Math.min(MAX_LEVEL, parseInt(rec.level, 10) || 1));
    const srcAlloc = (rec.alloc && typeof rec.alloc === 'object') ? rec.alloc : {};
    const alloc = {};
    // v2.1: 스탯 상한 10 (직업 기본값 포함) · 자유 포인트 예산 2 + 레벨-1
    ST.forEach(k => { alloc[k] = Math.max(0, Math.min(STAT_MAX - c.base[k], parseInt(srcAlloc[k], 10) || 0)); });
    let cap = FREE_PTS_BASE + (rec.level - 1), used = ST.reduce((a, k) => a + alloc[k], 0), over = used - cap;
    for (let i = ST.length - 1; i >= 0 && over > 0; i--) { const k = ST[i], cut = Math.min(alloc[k], over); alloc[k] -= cut; over -= cut; }
    rec.alloc = alloc;
    s.classes[c.id] = rec;
  });
  s.codex = Array.isArray(s.codex) ? Array.from(new Set(s.codex.filter(x => typeof x === 'string'))) : [];
  s.synergies = Array.isArray(s.synergies) ? Array.from(new Set(s.synergies.filter(x => typeof x === 'string' && x && (typeof SYNERGY_MAP === 'undefined' || !!SYNERGY_MAP[x])))) : [];
  s.blessings = Array.isArray(s.blessings) ? Array.from(new Set(s.blessings.filter(x => typeof x === 'string' && x && (typeof BLESSING_MAP === 'undefined' || !!BLESSING_MAP[x])))) : [];
  const remains = [];
  const seenFloor = {};
  (Array.isArray(s.remains) ? s.remains : []).forEach(r => {
    if (!r || typeof r !== 'object') return;
    const fl = parseInt(r.floor, 10) || 0, coins = Math.max(0, parseInt(r.coins, 10) || 0);
    if (seenFloor[fl] == null) { seenFloor[fl] = remains.length; remains.push({ floor: fl, coins: coins }); }
    else if (remains[seenFloor[fl]].coins < coins) remains[seenFloor[fl]].coins = coins;
  });
  s.remains = remains;
  s.bestFloor = Math.max(0, parseInt(s.bestFloor, 10) || 0);
  s.bestDepth = Math.max(0, parseInt(s.bestDepth, 10) || 0);
  s.runs = Math.max(0, parseInt(s.runs, 10) || 0);
  s.kills = Math.max(0, parseInt(s.kills, 10) || 0);
  return s;
}
function sbAllocSum(rec) { return ST.reduce((a, k) => a + ((rec.alloc && rec.alloc[k]) || 0), 0); }
/* 두 세이브 병합 — 젬·기록은 max(합산 없음 → 충돌로 불어나지 않음), 해금·도감·유해는 합집합,
   직업 레벨은 max, alloc 은 레벨이 높은 쪽(동률이면 더 많이 배분한 쪽 → 같으면 updated_at 최신 쪽). */
function sbMergeSaves(localRaw, cloudRaw, localTime, cloudTime) {
  const a = sbNormSave(localRaw), b = sbNormSave(cloudRaw);
  const lt = Date.parse(localTime || '') || 0, ct = Date.parse(cloudTime || '') || 0;
  const newer = ct > lt ? b : a;
  const out = sbClone(newer) || {};
  out.v = 1;
  out.gems = Math.max(a.gems, b.gems);
  out.totalGems = Math.max(a.totalGems, b.totalGems);
  out.bestFloor = Math.max(a.bestFloor, b.bestFloor);
  out.bestDepth = Math.max(a.bestDepth, b.bestDepth);
  out.runs = Math.max(a.runs, b.runs);
  out.kills = Math.max(a.kills, b.kills);
  const codex = [];
  a.codex.concat(b.codex).forEach(id => { if (codex.indexOf(id) < 0) codex.push(id); });
  out.codex = codex;
  const syn = [];
  (a.synergies || []).concat(b.synergies || []).forEach(id => { if (syn.indexOf(id) < 0) syn.push(id); });
  out.synergies = syn;
  const bls = [];
  (a.blessings || []).concat(b.blessings || []).forEach(id => { if (bls.indexOf(id) < 0) bls.push(id); });
  out.blessings = bls;
  const remByFloor = {}, rem = [];
  a.remains.concat(b.remains).forEach(r => {
    if (!r || typeof r !== 'object') return;
    const fl = parseInt(r.floor, 10) || 0, coins = Math.max(0, parseInt(r.coins, 10) || 0);
    if (remByFloor[fl] == null) { remByFloor[fl] = rem.length; rem.push({ floor: fl, coins: coins }); }
    else if (rem[remByFloor[fl]].coins < coins) rem[remByFloor[fl]].coins = coins;
  });
  out.remains = rem;
  const classes = {};
  CLASSES.forEach(c => {
    const ra = a.classes[c.id], rb = b.classes[c.id];
    const unlocked = !!(ra.unlocked || rb.unlocked);
    const level = Math.max(ra.level, rb.level);
    let base;
    if (ra.level > rb.level) base = ra;
    else if (rb.level > ra.level) base = rb;
    else {
      const ua = sbAllocSum(ra), ub = sbAllocSum(rb);
      if (ua !== ub) base = ua > ub ? ra : rb;
      else base = newer === a ? ra : rb;   // 더 최신 updated_at 우선
    }
    const rec = sbClone(base);
    rec.unlocked = unlocked; rec.level = level;
    const alloc = {};
    ST.forEach(k => { alloc[k] = Math.max(0, Math.min(STAT_MAX - c.base[k], parseInt(base.alloc && base.alloc[k], 10) || 0)); });
    let cap = FREE_PTS_BASE + (level - 1), used = ST.reduce((x, k) => x + alloc[k], 0), over = used - cap;
    for (let i = ST.length - 1; i >= 0 && over > 0; i--) { const k = ST[i], cut = Math.min(alloc[k], over); alloc[k] -= cut; over -= cut; }
    rec.alloc = alloc;
    classes[c.id] = rec;
  });
  out.classes = classes;
  return out;
}

/* ---------------- 적용 · 상태 ---------------- */
function sbApplySave(merged) {
  sbApplying = true;
  try {
    save = merged;
    persist();   // localStorage 최신화 (sbApplying 중이라 클라우드 재전송은 예약되지 않음)
  } finally { sbApplying = false; }
  try { if (typeof renderLobby === 'function' && App.mode === 'lobby') renderLobby(); } catch (e) { }
  try { if (typeof updateHud === 'function' && App.mode === 'run' && typeof player !== 'undefined' && player) updateHud(); } catch (e) { }
}
function sbStatusText(st) {
  return st === 'ok' ? '동기화됨' : st === 'syncing' ? '동기화 중…' : st === 'notable' ? '저장소 준비 필요' : st === 'err' ? '연결 확인 필요' : '대기';
}
function sbSetStatus(st, why) {
  sbStatus = st; if (why !== undefined) sbLastError = why || '';
  const el = document.getElementById('acctSyncState');
  if (el) { el.textContent = sbStatusText(st); el.className = 'acctSyncState ' + st; }
  const rm = document.getElementById('acctMeta');
  if (rm) { const m = sbMetaRead(); rm.textContent = m.lastSyncAt ? ('마지막 동기화 ' + sbFmtTime(m.lastSyncAt)) : '아직 동기화 기록 없음'; }
  cloudRenderBadge();
}
function cloudRenderBadge() {
  const btn = document.getElementById('btnAccount'); if (!btn) return;
  const s = sbRead();
  btn.classList.remove('on', 'warn');
  if (s && s.user && s.user.id) {
    const bad = sbStatus === 'err' || sbStatus === 'notable';
    btn.classList.add('on'); if (bad) btn.classList.add('warn');
    btn.dataset.authed = '1';
    btn.dataset.sync = sbStatus;
    btn.innerHTML = `<span class="acctIco">👤</span><span class="acctLbl">${sbEsc(sbName())} · ${bad ? (sbStatus === 'notable' ? '저장소 준비' : '연결 확인') : '동기화됨'}</span>`;
  } else {
    btn.dataset.authed = '0';
    btn.dataset.sync = 'none';
    btn.innerHTML = `<span class="acctIco">☁</span><span class="acctLbl">로그인 / 계정 저장</span>`;
  }
}

/* ---------------- Push / Pull / Sync ---------------- */
function sbPushBody() {
  const s = sbRead();
  return { user_id: s.user.id, username: sbName(), save: sbNormSave(save), updated_at: new Date().toISOString() };
}
async function sbPush(opts) {
  opts = opts || {};
  const s = sbRead(); if (!s || !s.user) return { ok: false, status: 401, d: null };
  const o = { method: 'POST', body: sbPushBody(), headers: { Prefer: 'resolution=merge-duplicates,return=minimal' } };
  if (opts.keepalive) o.keepalive = true;
  const path = SB_TABLE + '?on_conflict=user_id';
  let r;
  if (opts.token) r = await sbHttp(path, Object.assign({}, o, { token: opts.token }));
  else r = await sbRest(path, o);
  sbDbg.pushes++;
  if (r.ok) {
    const m = sbMetaRead(); m.lastSyncAt = new Date().toISOString(); m.lastPushOk = true; sbMetaWrite(m);
  }
  return r;
}
async function sbPull() {
  const s = sbRead(); if (!s || !s.user) return { ok: false, status: 401, noTable: false };
  const path = SB_TABLE + '?user_id=eq.' + encodeURIComponent(s.user.id) + '&select=save,updated_at,username&limit=1';
  const r = await sbRest(path, { method: 'GET' });
  sbDbg.pulls++;
  if (!r.ok) return { ok: false, status: r.status, noTable: sbIsNoTable(r), noPerm: sbIsNoPerm(r) };
  const rows = Array.isArray(r.d) ? r.d : [];
  return { ok: true, row: rows[0] || null };
}

/* 로그인 직후·수동 동기화: 클라우드를 읽어 로컬과 안전 병합 → 로컬 반영 → 병합본 업로드 */
function cloudSync(opts) {
  opts = opts || {};
  if (sbSyncP && !opts.force) return sbSyncP;
  sbSyncP = (async () => {
    if (!sbRead()) { sbSetStatus('idle'); return { ok: false, why: '로그인이 필요해요' }; }
    sbSetStatus('syncing');
    try {
      const pr = await sbPull();
      if (!pr.ok) {
        const notable = !!(pr.noTable || pr.noPerm);
        const st = notable ? 'notable' : 'err';
        sbSetStatus(st, notable ? '저장소 준비 필요' : '불러오기 실패');
        return { ok: false, why: sbStatusText(st), notable: notable };
      }
      let merged;
      if (pr.row && pr.row.save && typeof pr.row.save === 'object') {
        const m = sbMetaRead();
        merged = sbMergeSaves(save, pr.row.save, m.localUpdatedAt || '', pr.row.updated_at || '');
      } else {
        merged = sbNormSave(save);
      }
      sbApplySave(merged);
      const r = await sbPush({ keepalive: !!opts.keepalive });
      if (!r.ok) {
        const notable = !!(sbIsNoTable(r) || sbIsNoPerm(r));
        const st = notable ? 'notable' : 'err';
        sbSetStatus(st, sbErr(r));
        return { ok: false, why: sbStatusText(st), notable: notable };
      }
      sbDirty = false; sbLastPush = Date.now();
      sbSetStatus('ok');
      return { ok: true, merged: merged };
    } catch (e) {
      sbSetStatus('err', String(e));
      return { ok: false, why: '연결 확인 필요' };
    } finally {
      sbSyncP = null;
    }
  })();
  return sbSyncP;
}

/* 자동 저장: 로컬 변경(persist) 때 디바운스 + 최소 간격으로 예약 */
function cloudSchedule(minDelay) {
  if (!sbRead()) return;
  sbDirty = true;
  if (sbTimer) clearTimeout(sbTimer);
  const gap = Math.max(0, SB_MIN_GAP - (Date.now() - sbLastPush));
  const wait = Math.max(minDelay == null ? SB_DEBOUNCE : minDelay, gap);
  sbTimer = setTimeout(() => { sbTimer = null; cloudFlush({ reason: 'debounce' }); }, wait);
}
/* persist() 가 매 로컬 저장마다 호출하는 훅 */
function cloudTouch() {
  if (sbApplying) return;
  const m = sbMetaRead(); m.localUpdatedAt = new Date().toISOString(); sbMetaWrite(m);
  if (!sbRead()) return;
  cloudSchedule();
}
/* 특정 게임 사건(출정/방 이동/보스/정산) 시 즉시 저장 */
function cloudEvent(reason) {
  if (!sbRead()) return null;
  sbDirty = true; sbDbg.lastReason = reason || '';
  if (sbTimer) { clearTimeout(sbTimer); sbTimer = null; }
  return cloudFlush({ reason: reason || 'event' });
}
async function cloudFlush(opts) {
  opts = opts || {};
  if (sbTimer) { clearTimeout(sbTimer); sbTimer = null; }
  if (!sbRead()) return false;
  if (sbSending) { sbDirty = true; sbAgain = true; return false; }
  sbSending = true; sbDbg.lastReason = opts.reason || sbDbg.lastReason;
  try {
    const s = sbRead();
    let r;
    if (opts.keepalive && sbValid(s)) {
      // 떠나는 순간엔 토큰 갱신 왕복 없이 유효한 토큰으로 keepalive 전송
      r = await sbPush({ keepalive: true, token: s.access_token });
      if (r.status === 401) r = await sbPush({ keepalive: false });
    } else {
      r = await sbPush({ keepalive: !!opts.keepalive });
    }
    if (r.ok) {
      sbDirty = false; sbLastPush = Date.now();
      sbSetStatus('ok');
      return true;
    }
    const st = (sbIsNoTable(r) || sbIsNoPerm(r)) ? 'notable' : 'err';
    sbSetStatus(st, sbErr(r));
    if (r.status === 401 && !sbRead()) sbSetStatus('idle');
    return false;
  } finally {
    sbSending = false;
    if (sbAgain) { sbAgain = false; cloudSchedule(); }
  }
}
/* 페이지 이탈(visibilitychange hidden / pagehide) — 남은 디바운스를 버리고 keepalive 로 즉시 백업 전송 */
function cloudPageLeave() {
  const s = sbRead(); if (!s || !s.user) return false;
  if (sbTimer) { clearTimeout(sbTimer); sbTimer = null; }
  if (sbSending) { sbDirty = true; return false; }
  if (!sbValid(s)) return false;   // 갱신 왕복 없이는 안전하게 못 보냄 — 다음 접속 때 cloudSync 가 합쳐 저장
  try {
    const body = sbPushBody();
    sbDbg.pushes++; sbDbg.lastReason = 'pageleave';
    const p = sbHttp(SB_TABLE + '?on_conflict=user_id', {
      method: 'POST', body: body, token: s.access_token, keepalive: true,
      headers: { Prefer: 'resolution=merge-duplicates,return=minimal' }
    });
    sbSending = true;
    p.then(r => {
      sbSending = false;
      if (r && r.ok) { const m = sbMetaRead(); m.lastSyncAt = new Date().toISOString(); m.lastPushOk = true; sbMetaWrite(m); sbDirty = false; sbLastPush = Date.now(); sbSetStatus('ok'); }
      else if (r && (sbIsNoTable(r) || sbIsNoPerm(r))) sbSetStatus('notable');
      if (sbAgain) { sbAgain = false; cloudSchedule(); }
    }).catch(() => { sbSending = false; });
    return true;
  } catch (e) { return false; }
}
function cloudLogout() {
  sbWipe();
  if (sbTimer) { clearTimeout(sbTimer); sbTimer = null; }
  sbDirty = false; sbAgain = false; sbStatus = 'idle'; sbLastError = '';
  cloudRenderBadge();
  toast('로그아웃되었어요 · 기기 저장은 그대로 유지됩니다', 'gold');
}

/* ---------------- 계정 · 로그인 모달 ---------------- */
let acctTabMode = 'login', acctBusy = false;
function acctFormHTML(mode) {
  const su = mode === 'signup';
  return `
    <div class="acctTabs" role="tablist">
      <button type="button" class="acctTab ${su ? '' : 'active'}" data-testid="acctTabLogin" data-mode="login" role="tab" aria-selected="${!su}">로그인</button>
      <button type="button" class="acctTab ${su ? 'active' : ''}" data-testid="acctTabSignup" data-mode="signup" role="tab" aria-selected="${su}">회원가입</button>
    </div>
    <form id="acctForm" class="acctForm" data-testid="acctForm" autocomplete="on" novalidate>
      <label class="acctField"><span>아이디 또는 이메일</span>
        <input id="acctId" data-testid="acctId" name="username" type="text" inputmode="email" autocomplete="username" autocapitalize="none" autocorrect="off" placeholder="영문·숫자 2~20자 또는 이메일" maxlength="64" spellcheck="false"></label>
      <label class="acctField"><span>비밀번호</span>
        <input id="acctPw" data-testid="acctPw" name="password" type="password" autocomplete="${su ? 'new-password' : 'current-password'}" placeholder="6자 이상" maxlength="72"></label>
      <label class="acctField acctPw2 ${su ? '' : 'hidden'}" id="acctPw2Row"><span>비밀번호 확인</span>
        <input id="acctPw2" data-testid="acctPw2" name="password2" type="password" autocomplete="new-password" placeholder="한 번 더 입력" maxlength="72"></label>
      <div class="acctErr" id="acctErr" data-testid="acctErr" role="alert"></div>
      <div class="mBtns acctBtns">
        <button class="ironBtn blood" type="submit" id="acctSubmit" data-testid="acctSubmit"><span class="btnMain" id="acctSubmitLbl">${su ? '회원가입' : '로그인'}</span><span class="btnSub" id="acctSubmitSub">${su ? 'CREATE ACCOUNT' : 'SIGN IN'}</span></button>
      </div>
    </form>
    <p class="acctFoot">마나 던전과 같은 아이디로 로그인됩니다 · 로그아웃 상태에서도 플레이는 계속되고, 다시 로그인하면 합쳐집니다.</p>`;
}
function acctLoggedHTML() {
  const s = sbRead();
  const nm = sbName();
  const m = sbMetaRead();
  return `
    <div class="acctBadge" data-testid="acctWho"><span>👤</span><b id="acctWhoName" data-testid="acctWhoName">${sbEsc(nm)}</b><span class="acctSyncState ${sbStatus}" id="acctSyncState" data-testid="acctSyncState">${sbStatusText(sbStatus)}</span></div>
    <div class="acctMeta" id="acctMeta">${m.lastSyncAt ? ('마지막 동기화 ' + sbFmtTime(m.lastSyncAt)) : '아직 동기화 기록 없음'}</div>
    <p class="acctIntro">젬·해금 직업·유물 도감·최고 기록이 클라우드에 안전하게 합쳐져 저장됩니다.<br><small>기기를 바꾸거나 다른 폰에서 로그인해도 이어서 플레이할 수 있어요.</small></p>
    <div class="acctStats"><span>보유 GEM <b>${save ? save.gems : 0}</b></span><span>최고 도달 <b>${save && save.bestFloor ? save.bestFloor + '층' : '—'}</b></span><span>유물 도감 <b>${save ? save.codex.length : 0}/${typeof RELICS !== 'undefined' ? RELICS.length : 0}</b></span></div>
    <div class="mBtns">
      <button class="ironBtn" type="button" data-testid="acctSync"><span class="btnMain">지금 동기화</span><span class="btnSub">SYNC NOW</span></button>
      <button class="ironBtn blood" type="button" data-testid="acctLogout"><span class="btnMain">로그아웃</span><span class="btnSub">LOG OUT</span></button>
    </div>
    <p class="acctFoot">로그아웃해도 이 기기의 세이브는 그대로 남습니다.</p>`;
}
function openAccountModal() {
  const s = sbRead();
  const logged = !!(s && s.user && s.user.id);
  const m = openModal(logged ? acctLoggedHTML() : `
    <h3>계정 저장</h3><div class="mSub">CLOUD SAVE · NO RETURN</div>
    <p class="acctIntro">로그인하면 젬·직업·유물 도감이 어느 기기에서든 이어져요.<br><small>아이디는 마나 던전과 공용입니다.</small></p>
    ${acctFormHTML(acctTabMode)}`, 'account');
  if (logged) {
    const bs = m.querySelector('[data-testid="acctSync"]');
    const bl = m.querySelector('[data-testid="acctLogout"]');
    if (bs) bs.addEventListener('click', async () => {
      if (acctBusy) return;
      acctBusy = true; bs.disabled = true;
      const cur = bs.querySelector('.btnMain'); if (cur) cur.textContent = '동기화 중…';
      sbSetStatus('syncing');
      const r = await cloudSync({ force: true });
      acctBusy = false; bs.disabled = false;
      if (cur) cur.textContent = '지금 동기화';
      if (r && r.ok) toast('☁️ 클라우드와 동기화했어요', 'violet');
      else toast('⚠️ ' + ((r && r.why) || '동기화하지 못했어요'), 'red');
      sbSetStatus(sbStatus);
    });
    if (bl) bl.addEventListener('click', () => {
      cloudLogout();
      acctTabMode = 'login';
      openAccountModal();   // 로그인 화면으로 전환
    });
  } else {
    const bindTabs = () => {
      m.querySelectorAll('.acctTab').forEach(t => t.addEventListener('click', () => {
        const md = t.dataset.mode; if (acctTabMode === md) return;
        acctTabMode = md;
        openAccountModal();
      }));
    };
    bindTabs();
    const form = m.querySelector('#acctForm');
    if (form) form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      if (acctBusy) return;
      const raw = (m.querySelector('#acctId') || {}).value || '';
      const pw = (m.querySelector('#acctPw') || {}).value || '';
      const pw2 = (m.querySelector('#acctPw2') || {}).value || '';
      const errEl = m.querySelector('#acctErr');
      const setErr = (t) => { if (errEl) errEl.textContent = t || ''; };
      setErr('');
      if (!raw.trim()) { setErr('아이디를 입력해 주세요'); return; }
      if (!pw || pw.length < 6) { setErr('비밀번호는 6자 이상으로 해 주세요'); return; }
      if (acctTabMode === 'signup' && pw !== pw2) { setErr('비밀번호 확인이 일치하지 않아요'); return; }
      acctBusy = true;
      const sb = m.querySelector('#acctSubmit'); if (sb) sb.disabled = true;
      const lbl = m.querySelector('#acctSubmitLbl'); const oldLbl = lbl ? lbl.textContent : '';
      if (lbl) lbl.textContent = acctTabMode === 'signup' ? '가입 중…' : '로그인 중…';
      let r;
      try {
        r = acctTabMode === 'signup' ? await sbSignUp(raw, pw) : await sbSignIn(raw, pw);
      } catch (e) { r = { ok: 0, why: '인터넷 연결을 확인해 주세요' }; }
      if (!r || !r.ok) {
        acctBusy = false; if (sb) sb.disabled = false; if (lbl) lbl.textContent = oldLbl;
        setErr((r && r.why) || '로그인하지 못했어요');
        return;
      }
      setErr('');
      // 로그인 성공 → 클라우드와 안전 병합·동기화
      const sr = await cloudSync({ force: true });
      acctBusy = false; if (sb) sb.disabled = false; if (lbl) lbl.textContent = oldLbl;
      cloudRenderBadge();
      if (sr && sr.ok) toast('☁️ 로그인 완료 · 클라우드와 동기화했어요', 'violet');
      else if (sr && sr.notable) toast('⚠️ 로그인은 됐어요 · 저장소 SQL 설정이 필요해요', 'red');
      else toast('⚠️ 로그인은 됐지만 동기화하지 못했어요', 'red');
      openAccountModal();   // 로그인된 계정 화면으로 전환
    });
  }
  modalOpen('account');
}

/* ---------------- init ---------------- */
let sbInitBound = false;
function cloudInit() {
  sbRead();
  cloudRenderBadge();
  if (!sbInitBound) {
    sbInitBound = true;
    const btn = $('btnAccount');
    if (btn) btn.addEventListener('click', () => openAccountModal());
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'hidden') cloudPageLeave();
    });
    window.addEventListener('pagehide', () => cloudPageLeave());
  }
  // 저장된 세션이 있으면 부팅 직후 조용히 병합·동기화 (오프라인이어도 로컬 플레이는 그대로)
  if (sbRead()) setTimeout(() => { if (sbRead()) cloudSync({}); }, 250);
}

/* ============================================================
   v2.0 생존 기록판 · 랭킹 (public.no_return_rankings)
   - 로컬 기록은 항상 저장/표시 · 서버 표가 없거나(404/401) 권한이 없어도 게임은 절대 멈추지 않는다
   - 서버 랭킹 표: id uuid PK, user_id uuid, username text, job_id text, best_floor int,
     best_depth int, cleared boolean, cause text, kills int, updated_at timestamptz
   ============================================================ */
const SB_RANK_TABLE = '/rest/v1/no_return_rankings';
const RANK_LS = 'no-return-rankings-v1';
let sbRankState = 'idle', sbRankRows = [], sbRankErr = '';
/* v2.1 생존 랭킹 — 유저명/계정별 최고 기록 1건만 유지·표시 */
function rankUserKey(e) {
  if (!e) return 'n:익명의 생존자';
  if (e.user_id) return 'u:' + e.user_id;
  return 'n:' + String(e.username || '익명의 생존자').trim().toLowerCase();
}
/* v2.2.2 — 기록 비교는 '더 깊이 도달한 판'이 우선.
   예전에는 cleared(true)가 최우선이라, 4층을 깼던 사람(abyss 해금 필수)이 그 뒤 5·6·7층까지 가서 죽어도
   cleared:false 기록이 밀려 업로드되지 않는 버그가 있었다(실플레이 제보 '6층까지 갔는데 랭킹 업로드 안 돼').
   도달 층 → 클리어 → 도달 방 → 처치 순으로 비교한다. */
function rankCmp(a, b) {            // a 가 b 보다 나으면 양수
  const af = a.best_floor || 0, bf = b.best_floor || 0;
  if (af !== bf) return af - bf;
  const ac = a.cleared ? 1 : 0, bc = b.cleared ? 1 : 0;
  if (ac !== bc) return ac - bc;
  const ad = a.best_depth || 0, bd = b.best_depth || 0;
  if (ad !== bd) return ad - bd;
  return (a.kills || 0) - (b.kills || 0);
}
function rankSort(a, b) {
  return rankCmp(b, a) || String(b.updated_at || '').localeCompare(String(a.updated_at || ''));
}
/* v2.5.0 랭킹 모드 분리 — party_size(1 솔로 / 2 / 3 / 4인). 컬럼이 없는 옛 행은 1로 본다 */
function rankPartyOf(r) {
  const n = parseInt(r && r.party_size, 10);
  return (n >= 1 && n <= 4) ? n : 1;
}
/* 같은 유저(계정 user_id 또는 유저명)의 기록은 모드별로 가장 좋은 1건만 남긴다 */
function rankDedupe(list) {
  const sorted = (Array.isArray(list) ? list : []).filter(r => r && typeof r === 'object').slice().sort(rankSort);
  const seen = {}, out = [];
  for (const r of sorted) { const k = rankUserKey(r) + '|' + rankPartyOf(r); if (seen[k]) continue; seen[k] = 1; out.push(r); }
  return out;
}
function rankLocalRead() {
  try {
    let raw = JSON.parse(localStorage.getItem(RANK_LS) || 'null');
    if (!Array.isArray(raw)) raw = (typeof save !== 'undefined' && save && Array.isArray(save.rankings)) ? save.rankings : [];
    const list = Array.isArray(raw) ? raw : [];
    const clean = rankDedupe(list);
    // 기존 로컬 저장에 중복 기록이 있으면 최고 기록 1건만 남기도록 정리
    if (clean.length !== list.length) { try { localStorage.setItem(RANK_LS, JSON.stringify(clean.slice(0, 30))); } catch (e) { } }
    return clean;
  } catch (e) { return []; }
}
function rankLocalWrite(a) { const clean = rankDedupe(a).slice(0, 30); try { localStorage.setItem(RANK_LS, JSON.stringify(clean)); } catch (e) { } try { if (typeof save !== 'undefined' && save) save.rankings = clean.slice(); } catch (e) { } }
function rankBetter(a, b) {
  if (!b) return true;
  return rankCmp(a, b) > 0;
}
/* 랭킹 업로드 상태 표시 - 사망/승리 정산 모달의 '생존 랭킹' 줄에 결과를 보여준다 */
let sbRankNote = { text: '', cls: '' };
function rankNote(text, cls) {
  sbRankNote = { text: text || '', cls: cls || '' };
  rankNoteRefresh();
}
function rankNoteRefresh() {
  try {
    const el = document.getElementById('rankNote');
    if (el && sbRankNote.text) { el.textContent = sbRankNote.text; el.className = 'rkNote' + (sbRankNote.cls ? ' ' + sbRankNote.cls : ''); }
  } catch (e) { }
}
function rankEntryOf(sum) {
  const s = sbRead();
  return {
    id: (typeof crypto !== 'undefined' && crypto.randomUUID) ? crypto.randomUUID() : ('r' + Date.now() + Math.floor(Math.random() * 1e6)),
    user_id: (s && s.user && s.user.id) || null,
    username: sbName() || '익명의 생존자',
    job_id: (sum && sum.cls) || (typeof player !== 'undefined' && player ? player.cls : 'exec'),
    best_floor: (sum && sum.floor) || 1,
    best_depth: (sum && sum.depth) || 1,
    cleared: !!(sum && sum.cleared),
    cause: (sum && sum.cause) || '어둠',
    kills: (sum && sum.kills) || 0,
    synergies: (sum && sum.synergies) || 0,
    party_size: rankPartyOf({ party_size: (sum && sum.partySize) || (typeof run !== 'undefined' && run && run.partySize) || 1 }),
    updated_at: new Date().toISOString()
  };
}
/* 런 종료(사망/승리/안전 귀환) 시 로컬 기록 + 로그인 상태면 서버 업서트(실패해도 조용히 무시) */
function recordRunResult(sum) {
  try {
    if (!sum) return null;
    const e = rankEntryOf(sum);
    const list = rankLocalRead();
    const key = rankUserKey(e) + '|' + rankPartyOf(e);
    const idx = list.findIndex(r => (rankUserKey(r) + '|' + rankPartyOf(r)) === key);
    if (idx < 0) list.push(e);
    else if (rankBetter(e, list[idx])) list[idx] = e;   // 같은 유저는 최고 기록 1건만 유지 (더 나쁜 기록은 버림)
    list.sort(rankSort);
    rankLocalWrite(list);
    if (sbRead()) {
      rankNote('🏆 서버 랭킹에 업로드 중…', '');
      try {
        sbRankPush(e).then(res => {
          if (res && res.ok && res.kept) rankNote('🏆 서버에 이미 더 좋은 기록이 있다 — 이 판(' + e.best_floor + '층)은 로컬에만 남는다', '');
          else if (res && res.ok) rankNote('🏆 서버 랭킹 업로드 완료 — ' + e.best_floor + '층 · ' + e.best_depth + '방 · ' + e.kills + '킬', 'ok');
          else rankNote('⚠️ 랭킹 업로드 실패 — ' + (sbRankErr || '인터넷 연결을 확인해 주세요'), 'err');
        }).catch(() => { rankNote('⚠️ 랭킹 업로드 실패 — 인터넷 연결을 확인해 주세요', 'err'); });
      } catch (err) { }
    } else {
      rankNote('로컬 기록만 저장됨 — 로그인하면 서버 랭킹에 올라간다', '');
    }
    return e;
  } catch (err) { return null; }
}
function sbIsNoRankTable(r) {
  if (!r) return false;
  const d = r.d || {};
  const code = String(d.code || ''), msg = String(d.message || d.error_description || d.error || '');
  if (r.status === 401 && !msg) return false;   // 토큰 만료·비로그인 — 표 문제가 아니라 인증 문제
  if (code === '42703' || /column .*party_size/i.test(msg)) return false;   // v2.5.0 — 컬럼 없음은 표 없음이 아니다(별도 폴백)
  return !!(r.status === 404 || r.status === 403 || code === 'PGRST205' || code === '42P01' || code === '42501' || /no_return_rankings|permission denied|does not exist/i.test(msg));
}
/* v2.5.0 하위 호환 — 아직 party_size 컬럼이 없는 표에서 INSERT/PATCH 가 400/42703 으로 거절된 경우 */
function sbIsPartyColMissing(r) {
  if (!r || r.ok) return false;
  const d = r.d || {};
  const code = String(d.code || ''), msg = String(d.message || d.error_description || d.error || '');
  return !!(code === '42703' || (r.status === 400 && /party_size/i.test(msg)) || /column .*party_size/i.test(msg));
}
async function sbRankPush(entry) {
  const s = sbRead(); if (!s || !s.user) return { ok: false, status: 401 };
  const e = Object.assign({}, entry, { user_id: s.user.id, username: sbName() || entry.username });
  const ps = rankPartyOf(e); e.party_size = ps;
  try {
    const gr = await sbRest(SB_RANK_TABLE + '?user_id=eq.' + encodeURIComponent(s.user.id) + '&select=*&limit=50', { method: 'GET' });
    if (!gr.ok) { const miss = sbIsNoRankTable(gr); sbRankState = miss ? 'missing' : 'err'; sbRankErr = sbErr(gr); return { ok: false, status: gr.status, missing: miss }; }
    // 서버에 같은 유저 행이 여러 개 있어도 — 같은 파티 모드(party_size) 안에서 가장 좋은 1건만 갱신 대상으로 삼는다
    const mine = rankDedupe((Array.isArray(gr.d) ? gr.d : []).filter(r => rankPartyOf(r) === ps))[0];
    if (mine && mine.id && !rankBetter(e, mine)) { sbRankState = 'ok'; sbRankErr = ''; return { ok: true, kept: true }; }
    let wr, legacy = false;
    if (mine && mine.id) {
      const patch = { username: e.username, job_id: e.job_id, best_floor: e.best_floor, best_depth: e.best_depth, cleared: e.cleared, cause: e.cause, kills: e.kills, party_size: ps, updated_at: e.updated_at };
      wr = await sbRest(SB_RANK_TABLE + '?id=eq.' + encodeURIComponent(mine.id), { method: 'PATCH', body: patch, headers: { Prefer: 'return=minimal' } });
      if (sbIsPartyColMissing(wr)) {
        // party_size 컬럼이 없는 예전 표 — 기존 컬럼만으로 PATCH 폴백
        legacy = true;
        const p2 = { username: e.username, job_id: e.job_id, best_floor: e.best_floor, best_depth: e.best_depth, cleared: e.cleared, cause: e.cause, kills: e.kills, updated_at: e.updated_at };
        wr = await sbRest(SB_RANK_TABLE + '?id=eq.' + encodeURIComponent(mine.id), { method: 'PATCH', body: p2, headers: { Prefer: 'return=minimal' } });
      }
    } else {
      // 서버 표 스펙 컬럼만 전송 (v2.5.0 party_size 포함 — 컬럼 없음 400/42703 이면 기존 포맷으로 폴백)
      const row = { id: e.id, user_id: e.user_id, username: e.username, job_id: e.job_id, best_floor: e.best_floor, best_depth: e.best_depth, cleared: e.cleared, cause: e.cause, kills: e.kills, party_size: ps, updated_at: e.updated_at };
      wr = await sbRest(SB_RANK_TABLE, { method: 'POST', body: row, headers: { Prefer: 'return=minimal' } });
      if (sbIsPartyColMissing(wr)) {
        legacy = true;
        const row2 = { id: e.id, user_id: e.user_id, username: e.username, job_id: e.job_id, best_floor: e.best_floor, best_depth: e.best_depth, cleared: e.cleared, cause: e.cause, kills: e.kills, updated_at: e.updated_at };
        wr = await sbRest(SB_RANK_TABLE, { method: 'POST', body: row2, headers: { Prefer: 'return=minimal' } });
      }
    }
    if (!wr.ok) { const miss = sbIsNoRankTable(wr); sbRankState = miss ? 'missing' : 'err'; sbRankErr = sbErr(wr); return { ok: false, status: wr.status, missing: miss }; }
    sbRankState = 'ok'; sbRankErr = ''; return { ok: true, legacy: legacy };
  } catch (err) { sbRankState = 'err'; return { ok: false, status: 0 }; }
}
async function sbRankFetch() {
  // 공개 랭킹 읽기 — 로그인 없이도 apikey(anon) 로 조회 (RLS select using true + anon grant)
  try {
    const r = await sbHttp(SB_RANK_TABLE + '?select=*&order=best_floor.desc,best_depth.desc,kills.desc&limit=50', { method: 'GET' });
    if (!r.ok) { const miss = sbIsNoRankTable(r); sbRankState = miss ? 'missing' : 'err'; sbRankErr = sbErr(r); return { ok: false, missing: miss, status: r.status }; }
    // 동일 유저(계정/유저명) 기록은 최고 1건만 표시
    sbRankRows = rankDedupe(Array.isArray(r.d) ? r.d : []);
    sbRankState = 'ok'; sbRankErr = '';
    return { ok: true, rows: sbRankRows };
  } catch (err) { sbRankState = 'err'; return { ok: false, status: 0 }; }
}
