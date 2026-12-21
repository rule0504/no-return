/* ============================================================
   돌이킬 수 없는 길 (NO RETURN) — party.js  (v2.5.0)
   2~4인 실시간 협동 파티 — Supabase Realtime(순수 WebSocket, Phoenix 채널 규약)
   - 트래픽 최소화: 위치 12Hz 이하 스로틀 + 변한 값만 · 공격/피격/스킬/방 전환/보스 HP 는 이벤트성 브로드캐스트
   - 방장(Host) 주도: 몹 스폰·AI·방 시드·문 선택·보스/보상 상태 → 게스트는 스냅샷 보간 렌더
   - 빈사(다운)·부활(15초 내 상호작용, HP 30%)·다음 방 자동 소생·전원 다운 시 전멸
   ============================================================ */
'use strict';

const PARTY_CFG = { max: 4, posHz: 12, snapHz: 8, downSec: 15, revivePct: 0.30, reviveHold: 1.1, reviveRange: 96, posFreshMs: 15000 };

/* ---------------- 실시간 전송 (Realtime WebSocket · Phoenix 채널) ---------------- */
const PartyRT = (() => {
  const KEY = (typeof SB_KEY !== 'undefined') ? SB_KEY : 'sb_publishable_Mf82JIVJ9HoSt39hzWr-cQ_Mmpk6Hoh';
  const URLBASE = ((typeof SB_URL !== 'undefined') ? SB_URL : 'https://vctufuoqxyfdfcmusjhu.supabase.co').replace(/^http/, 'ws') + '/realtime/v1/websocket';
  const PFX = 'no-return-party-';
  const clean = (s) => String(s == null ? '' : s).toLowerCase().replace(/[^a-z0-9-]/g, '').slice(0, 40);
  function make(code) {
    const topic = 'realtime:' + PFX + clean(code);
    const url = URLBASE + '?apikey=' + encodeURIComponent(KEY) + '&vsn=1.0.0';
    const WS = (typeof window !== 'undefined' && window.__NR_PARTY_WS) ? window.__NR_PARTY_WS : window.WebSocket;
    const lis = {}, connLis = [];
    let ws = null, ref = 0, joined = false, connected = false, closed = false, hbT = null, retryT = null, gen = 0, tries = 0, lastMsg = 0, msgN = 0, joinedAt = 0, firstDone = null;
    const fire = (t, a, b) => (lis[t] || []).slice().forEach(f => { try { f(a, b); } catch (e) { } });
    const setConn = c => { if (connected !== c) { connected = c; connLis.forEach(f => { try { f(c); } catch (e) { } }); } };
    const raw = (event, payload) => {
      if (!ws || ws.readyState !== 1 || !joined) return false;
      ref++;
      try { ws.send(JSON.stringify({ topic, event, payload, ref: String(ref), join_ref: '1' })); return true; } catch (e) { return false; }
    };
    function putPresence(key, meta) {
      if (!key || !meta) return;
      const ms = meta.metas || [];
      if (!ms.length) return;
      fire('presence_join', key, Object.assign({}, ms[ms.length - 1]));
    }
    function onMsg(ev) {
      let m = null; try { m = JSON.parse(ev.data); } catch (e) { return; }
      if (!m || typeof m !== 'object') return;
      lastMsg = Date.now(); msgN++;
      if (m.event === 'phx_reply') {
        const st = m.payload && m.payload.status;
        if (!joined && st === 'ok') {
          joined = true; joinedAt = Date.now(); lastMsg = joinedAt; tries = 0; setConn(true); fire('joined');
          if (firstDone) { const f = firstDone; firstDone = null; f(true); }
        } else if (!joined && st === 'error') fail();
        return;
      }
      if (m.event === 'phx_error' && !joined) { fail(); return; }
      if (m.event === 'presence_state') { if (m.payload && typeof m.payload === 'object') for (const k in m.payload) putPresence(k, m.payload[k]); return; }
      if (m.event === 'presence_diff') {
        const p = m.payload || {};
        for (const k in (p.joins || {})) putPresence(k, p.joins[k]);
        for (const k in (p.leaves || {})) if (!(p.joins && p.joins[k])) fire('presence_leave', k, {});
        return;
      }
      if (m.event === 'broadcast' && m.payload && typeof m.payload === 'object') {
        const t = String(m.payload.event || '').slice(0, 32), d = m.payload.payload || {};
        if (!t || !d || typeof d !== 'object') return;
        const from = typeof d.p === 'string' ? d.p.slice(0, 32) : '';
        if (from && from === Party.id) return;
        fire(t, d.d, from);
      }
    }
    function fail() { joined = false; setConn(false); if (firstDone) { const f = firstDone; firstDone = null; f(false); } retry(); }
    function connect() {
      const my = ++gen;
      try { if (ws) { ws.onclose = null; ws.onerror = null; ws.onmessage = null; ws.close(); } } catch (e) { }
      ws = null; joined = false;
      let sock;
      try { sock = new WS(url); } catch (e) { fail(); return; }
      ws = sock;
      sock.onopen = () => {
        if (my !== gen || closed) return;
        ref++;
        try { sock.send(JSON.stringify({ topic, event: 'phx_join', payload: { config: { broadcast: { self: false }, presence: { key: Party.id } } }, ref: String(ref), join_ref: '1' })); } catch (e) { fail(); }
      };
      sock.onmessage = ev => { if (my === gen && !closed) onMsg(ev); };
      sock.onerror = () => { if (my === gen && !closed && !joined) setConn(false); };
      sock.onclose = () => { if (my !== gen || closed) return; joined = false; setConn(false); retry(); };
    }
    function retry() {
      if (closed || retryT) return;
      tries = Math.min(10, tries + 1);
      const wait = Math.min(30000, 600 * Math.pow(1.6, tries)) + Math.random() * 300;
      retryT = setTimeout(() => { retryT = null; if (!closed) connect(); }, wait);
    }
    function heartbeat() {
      clearInterval(hbT);
      hbT = setInterval(() => {
        if (closed) return;
        if (joined && lastMsg && Date.now() - lastMsg > 75000) { room.reconnect(); return; }
        if (ws && ws.readyState === 1) { ref++; try { ws.send(JSON.stringify({ topic: 'phoenix', event: 'heartbeat', payload: {}, ref: String(ref) })); } catch (e) { room.reconnect(); } }
      }, 25000);
    }
    const room = {
      code, topic,
      connected: () => connected, isJoined: () => joined,
      on(t, f) { const a = (lis[t] = lis[t] || []); a.push(f); return () => { lis[t] = (lis[t] || []).filter(x => x !== f); }; },
      onConn(f) { connLis.push(f); return () => { const i = connLis.indexOf(f); if (i >= 0) connLis.splice(i, 1); }; },
      send(t, data) { if (!connected) return false; return raw('broadcast', { type: 'broadcast', event: String(t).slice(0, 32), payload: { p: Party.id, d: data } }); },
      presence(meta) { if (!connected) return false; return raw('presence', { type: 'presence', event: 'track', payload: meta || {} }); },
      stats: () => ({ joined, connected, msgs: msgN, lastMsg, closed, joinedAt }),
      reconnect() {
        if (closed) return;
        joined = false; setConn(false); tries = 0; if (retryT) { clearTimeout(retryT); retryT = null; }
        gen++; try { if (ws) { ws.onclose = null; ws.onerror = null; ws.onmessage = null; ws.close(); } } catch (e) { }
        ws = null; connect();
      },
      leave() {
        closed = true; gen++; clearInterval(hbT); if (retryT) { clearTimeout(retryT); retryT = null; }
        try { if (ws && ws.readyState === 1) { raw('presence', { type: 'presence', event: 'untrack', payload: {} }); ref++; ws.send(JSON.stringify({ topic, event: 'phx_leave', payload: {}, ref: String(ref) })); } } catch (e) { }
        try { if (ws) { const s = ws; s.onclose = null; s.onerror = null; s.onmessage = null; s.close(); } } catch (e) { }
        ws = null; joined = false; setConn(false);
      },
      _start(cb) {
        firstDone = ok => { if (ok) cb && cb(room); else cb && cb(null); };
        heartbeat(); connect();
        setTimeout(() => { if (firstDone) { const f = firstDone; firstDone = null; f(false); } }, 10000);
      }
    };
    return room;
  }
  return { make, ok: () => typeof window !== 'undefined' && (typeof window.WebSocket === 'function' || !!window.__NR_PARTY_WS) };
})();

/* ---------------- 파티 상태 ---------------- */
const Party = {
  id: '', name: '생존자', code: '', host: false, ready: false,
  status: 'idle',            // idle | connecting | lobby | run | ended
  conn: false, err: '', link: null,
  members: [],               // [me, ...remote] — id,name,cls,level,ready,host,isMe,hp,maxHp,down,downT,conn,x,y,rx,ry,aim,moving
  me: null,
  pendingRoom: null, pendingClear: null,
  _t: { pos: 0, st: 0, es: 0, hello: 0, lobby: 0, hud: 0, posForce: 0, wipe: 0, rev: 0 },
  _dmgQ: {}, _dmgT: 0,
  _rev: null,                // 내가 부활 채널 중인 대상 {id,t}
  _lx: 0, _ly: 0, _la: 0, _lm: false,
  _helloDeadline: 0, _lastRevAsk: 0, _lastRevBy: 0
};

function partyNow() { return (typeof performance !== 'undefined' && performance.now) ? performance.now() : Date.now(); }
function partyMakeId() { return 'p' + Date.now().toString(36).slice(-5) + Math.random().toString(36).slice(2, 6); }
function partyClsName(clsId) { return (typeof CLASS_MAP !== 'undefined' && CLASS_MAP[clsId]) ? CLASS_MAP[clsId].ko : '생존자'; }
function partyMyName() { return (typeof sbName === 'function' && sbName()) ? sbName() : '생존자'; }
function partyResetRuntime(m) { m.rx = m.x || 0; m.ry = m.y || 0; m.hp = m.maxHp || 150; m.connected = true; m.lastSeen = partyNow(); return m; }
function partyMeObj() {
  let lv = 1; try { if (typeof save !== 'undefined' && save && save.classes) { const cs = save.classes[(typeof App !== 'undefined' && App.curClass) || 'exec'] || (player && save.classes[player.cls]); if (cs) lv = cs.level || 1; } } catch (e) { }
  return { id: Party.id, name: Party.name, cls: (typeof player !== 'undefined' && player && player.cls) || (typeof App !== 'undefined' && App.curClass) || 'exec', level: lv, ready: !!Party.ready, host: !!Party.host };
}
function partyInitMe() {
  if (Party.id) return;
  Party.id = (typeof window !== 'undefined' && window.__NR_PARTY_ID) ? String(window.__NR_PARTY_ID) : partyMakeId();
}
function partyFreshState() { Party.ready = false; Party.err = ''; Party.members = []; Party.me = null; Party.pendingRoom = null; Party.pendingClear = null; Party._dmgQ = {}; Party._rev = null; }
function partyNewMe() { Party.me = partyResetRuntime(Object.assign(partyMeObj(), { isMe: true, x: 0, y: 0, rx: 0, ry: 0, aim: 0, moving: false, down: false, downT: 0 })); Party.me.hp = Party.me.maxHp = 150; return Party.me; }
function partyMembers() { return (Party.members || []).filter(m => m && !m.isMe); }
function partyFind(id) { return (Party.members || []).find(m => m && m.id === id) || null; }

/* ---------------- 연결 / 방 만들기 / 참가 ---------------- */
function partySend(ev, data) { if (!Party.link) return false; return Party.link.send(ev, data); }
function partyDisconnect(silent) {
  if (Party.link) { try { if (!silent) Party.link.send('leave', { id: Party.id }); Party.link.leave(); } catch (e) { } }
  Party.link = null; Party.conn = false;
}
function partyLeave(silent) {
  const wasRun = Party.status === 'run';
  if (Party.link) { try { Party.link.send('bye', { id: Party.id }); } catch (e) { } }
  partyDisconnect(true);
  Party.status = 'idle'; Party.code = ''; Party.host = false; Party.ready = false; Party.err = '';
  Party.members = []; Party.me = null; Party.pendingRoom = null; Party.pendingClear = null; Party._dmgQ = {}; Party._rev = null;
  if (wasRun && run && run.party) { run.party = false; run.partyHost = false; }
  hidePartyHud();
}
function partyGenCode() {
  if (typeof window !== 'undefined' && window.__NR_PARTY_CODE) return String(window.__NR_PARTY_CODE);
  return String(1000 + Math.floor(Math.random() * 9000));
}
function partyConnect(onReady) {
  if (Party.link) { try { Party.link.leave(); } catch (e) { } }
  Party.link = PartyRT.make(Party.code);
  Party.link.onConn(c => { Party.conn = c; if (App.modal && (App.modal.type === 'party' || App.modal.type === 'partyLobby')) refreshPartyLobbyUI(); });
  for (const ev of ['hello', 'lobby', 'ready', 'leave', 'start', 'full', 'room', 'clear', 'pos', 'st', 'es', 'dmg', 'kill', 'shot', 'rev', 'wipe', 'hit', 'bye']) Party.link.on(ev, (d, from) => partyOn(ev, d || {}, from));
  Party.link.on('presence_join', (key, meta) => partyOnPresence(key, meta, true));
  Party.link.on('presence_leave', (key, meta) => partyOnPresence(key, meta, false));
  Party.link._start(room => {
    if (!room) { Party.err = '실시간 서버에 연결할 수 없습니다 — 인터넷 연결을 확인해 주세요'; Party.status = 'idle'; refreshPartyLobbyUI(); return; }
    Party.conn = true;
    try { Party.link.presence({ id: Party.id, name: Party.name }); } catch (e) { }
    if (onReady) onReady();
  });
}
function partyCreate() {
  partyLeave(true); partyInitMe(); partyFreshState();
  Party.name = partyMyName(); Party.code = partyGenCode(); Party.host = true; Party.status = 'connecting';
  openPartyLobbyModal();      // 대기실 화면 먼저 표시 (연결 중…)
  partyConnect(() => {
    Party.status = 'lobby';
    partyNewMe();
    Party.members = [Party.me];
    Party._t.lobby = 0; Party._t.hello = 0;
    partyBroadcastLobby();
    refreshPartyLobbyUI();
  });
}
function partyJoin(codeRaw) {
  const code = String(codeRaw == null ? '' : codeRaw).replace(/[^0-9]/g, '');
  if (!/^\d{4,6}$/.test(code)) { Party.err = '초대 코드는 4~6자리 숫자다'; refreshPartyLobbyUI(); return; }
  partyLeave(true); partyInitMe(); partyFreshState();
  Party.name = partyMyName(); Party.code = code; Party.host = false; Party.status = 'connecting';
  openPartyLobbyModal();
  partyConnect(() => {
    Party.status = 'lobby';
    partyNewMe();
    Party.members = [Party.me];
    Party._t.hello = 0; Party._helloDeadline = partyNow() + 6000;
    partySend('hello', partyMeObj());
    refreshPartyLobbyUI();
  });
}
function partyBroadcastLobby() {
  if (!Party.host) return;
  const mem = Party.members.map(m => ({ id: m.id, name: m.name, cls: m.cls, level: m.level, ready: !!m.ready, host: !!m.host }));
  partySend('lobby', { host: Party.id, members: mem, max: PARTY_CFG.max, status: Party.status });
}
function partyOnPresence(key, meta, join) {
  if (!key || key === Party.id) return;
  if (Party.status !== 'lobby') return;
  if (Party.host && !join) {
    const m = partyFind(key);
    if (m) { Party.members = Party.members.filter(x => x.id !== key); partyBroadcastLobby(); refreshPartyLobbyUI(); toast((m.name || '파티원') + '님이 떠났다', 'violet'); }
  }
}

/* ---------------- 프로토콜 수신 ---------------- */
function partyOn(ev, d, from) {
  if (!from || from === Party.id) return;
  if (Party.status === 'idle') return;
  if (ev === 'hello') {
    if (!Party.host || Party.status !== 'lobby') return;
    let m = partyFind(d.id);
    if (!m) {
      if (Party.members.length >= PARTY_CFG.max) { partySend('full', { to: d.id }); return; }
      m = partyResetRuntime({ id: String(d.id).slice(0, 32), name: String(d.name || '생존자').slice(0, 16), cls: d.cls || 'exec', level: d.level || 1, ready: false, host: false, isMe: false, x: 0, y: 0, rx: 0, ry: 0, aim: 0, moving: false, hp: 150, maxHp: 150, down: false, downT: 0 });
      Party.members.push(m);
      toast((m.name || '파티원') + '님이 입장했다', 'gold'); sfx('gem');
    } else { m.name = String(d.name || m.name).slice(0, 16); m.cls = d.cls || m.cls; m.level = d.level || m.level; m.ready = !!d.ready; }
    m.lastSeen = partyNow();
    partyBroadcastLobby(); refreshPartyLobbyUI();
    return;
  }
  if (ev === 'lobby') {
    if (Party.host) return;
    if (d.host === Party.id) return;
    const list = Array.isArray(d.members) ? d.members : [];
    const prev = {}; for (const m of Party.members) prev[m.id] = m;
    const next = [];
    for (const x of list) {
      if (!x || !x.id) continue;
      const old = prev[x.id];
      const o = partyResetRuntime({ id: x.id, name: String(x.name || '생존자').slice(0, 16), cls: x.cls || 'exec', level: x.level || 1, ready: !!x.ready, host: !!x.host || x.id === d.host, isMe: x.id === Party.id, x: old ? old.x : 0, y: old ? old.y : 0, rx: old ? old.rx : 0, ry: old ? old.ry : 0, aim: old ? old.aim : 0, moving: false, hp: old ? old.hp : 150, maxHp: old ? old.maxHp : 150, down: old ? old.down : false, downT: old ? old.downT : 0 });
      if (o.isMe) { Party.me = o; if (!Party.me.hp && !Party.me.maxHp) Party.me.maxHp = 150; }
      next.push(o);
    }
    if (!next.some(m => m.isMe) && Party.me) next.unshift(Party.me);
    Party.members = next;
    Party._helloDeadline = 0; Party.err = '';
    if (App.modal && App.modal.type === 'partyLobby') refreshPartyLobbyUI();
    return;
  }
  if (ev === 'ready') { const m = partyFind(d.id); if (m) { m.ready = !!d.ready; refreshPartyLobbyUI(); } return; }
  if (ev === 'full') { if (String(d.to) === Party.id) { Party.err = '방이 가득 찼다 (최대 4인)'; toast('방이 가득 찼다', 'violet'); partyLeave(true); refreshPartyLobbyUI(); } return; }
  if (ev === 'leave' || ev === 'bye') {
    const m = partyFind(d.id || from);
    if (m) {
      Party.members = Party.members.filter(x => x.id !== m.id);
      toast((m.name || '파티원') + '님이 파티를 떠났다', 'violet');
      if (Party.host) partyBroadcastLobby();
      refreshPartyLobbyUI();
      if (Party.status === 'run' && Party.members.length <= 1) { /* 혼자 남음 — 계속 진행 가능 */ }
    }
    return;
  }
  if (ev === 'start') { if (Party.host) return; partyGuestStart(d); return; }
  if (ev === 'room') { if (Party.host) return; partyGuestRoom(d); return; }
  if (ev === 'clear') { if (Party.host || Party.status !== 'run' || !run || !run.room) return; partyGuestClear(d); return; }
  if (ev === 'pos') {
    const m = partyFind(from); if (!m) return;
    if (Array.isArray(d)) {
      const ox = m.x, oy = m.y;
      m.x = +d[0] || 0; m.y = +d[1] || 0; m.aim = +d[2] || 0; m.moving = !!d[3]; m.down = !!d[4];
      if (!m.rx && !m.ry) { m.rx = m.x; m.ry = m.y; }
      m._mvT = partyNow(); m.lastSeen = m._mvT;
      if (Math.hypot(m.x - ox, m.y - oy) > 4) m.moving = true;
    }
    return;
  }
  if (ev === 'st') {
    const m = partyFind(from); if (!m) return;
    if (Array.isArray(d)) { m.hp = Math.max(0, +d[0] || 0); m.maxHp = Math.max(1, +d[1] || 150); m.down = !!d[2]; m.downT = +d[3] || 0; }
    m.lastSeen = partyNow();
    return;
  }
  if (ev === 'es') { if (Party.host || Party.status !== 'run') return; partyApplyEnemySnapshot(d); return; }
  if (ev === 'dmg') { if (!Party.host || Party.status !== 'run') return; partyHostApplyGuestDamage(d); return; }
  if (ev === 'kill') { if (Party.host || Party.status !== 'run') return; partyGuestKill(d); return; }
  if (ev === 'shot') { if (Party.host || Party.status !== 'run') return; partyGuestShot(d); return; }
  if (ev === 'rev') { if (String(d.to) === Party.id) partyReviveSelf(d.by); return; }
  if (ev === 'hit') { if (String(d.to) !== Party.id) return; if (run && player && !player.down && App.mode === 'run') hurtPlayer(Math.max(1, +d.dmg || 1), d.src || '적의 공격'); return; }
  if (ev === 'wipe') { if (!Party.host) partyWipe(); return; }
}

/* ---------------- 방장: 출격 / 문 / 방 전환 ---------------- */
function partyToggleReady() { if (Party.host) return; Party.ready = !Party.ready; if (Party.me) Party.me.ready = Party.ready; partySend('ready', { id: Party.id, ready: Party.ready }); refreshPartyLobbyUI(); }
function partyCanStart() {
  if (!Party.host) return false;
  if (Party.members.length < 2) return false;
  return Party.members.every(m => m.isMe || m.ready);
}
function partyHostStart() {
  if (!Party.host || Party.status !== 'lobby') return;
  if (Party.members.length < 2) { toast('최소 1명의 파티원이 필요하다 — 코드를 알려 주세요', 'violet'); return; }
  if (!Party.members.every(m => m.isMe || m.ready)) { toast('모든 파티원이 준비를 마쳐야 출격할 수 있다', 'violet'); return; }
  const n = clamp(Party.members.length, 2, PARTY_CFG.max);
  closeModals(); App.modal = null;
  Party.status = 'run';
  Party.members.forEach(m => { m.x = 0; m.y = 0; m.rx = 0; m.ry = 0; });
  partySend('start', { partySize: n, t: Date.now() });
  App.curClass = App.curClass || 'exec';
  startRun({ partySize: n, party: true, code: Party.code, host: true });
  showHud();
  Party._t.pos = 0; Party._t.st = 0; Party._t.es = 0; Party._t.hud = 0;
  updatePartyHud(true);
  toast('파티 출격 — ' + n + '인 파티 · 방 코드 ' + Party.code, 'gold');
}
function partyGuestStart(d) {
  if (Party.host) return;
  const n = clamp((d && d.partySize) || Party.members.length || 2, 2, PARTY_CFG.max);
  closeModals(); App.modal = null;
  Party.status = 'run';
  for (const m of Party.members) { m.x = 0; m.y = 0; m.rx = 0; m.ry = 0; }
  startRun({ partySize: n, party: true, code: Party.code, host: false });
  showHud();
  Party._t.pos = 0; Party._t.st = 0; Party._t.hud = 0;
  updatePartyHud(true);
  toast('파티 출격 — ' + n + '인 파티 · 방 코드 ' + Party.code, 'gold');
  if (Party.pendingRoom) { const pr = Party.pendingRoom; Party.pendingRoom = null; partyGuestRoom(pr); }
}
function partyRoomInfo() {
  if (!run || !run.room) return null;
  return {
    type: run.room.type, seed: run.room.seed, floor: run.floor, depth: run.depth, roomsPerFloor: run.roomsPerFloor,
    doorCount: run.doorCount || 3, cleared: !!run.room.cleared, igniteT: run.room.igniteT || 0,
    mbType: run.mbType || null,
    doors: (run.room.cleared && run.doors) ? run.doors.map(x => ({ type: x.type, idx: x.idx, x: x.x, sealed: false })) : null,
    objs: (objects || []).filter(o => o && (o.kind === 'chest' || o.kind === 'campfire' || o.kind === 'confession' || o.kind === 'altar' || o.kind === 'rift' || o.kind === 'event' || o.kind === 'stairs' || o.kind === 'exit_gate')).map(o => ({ k: o.kind, x: Math.round(o.x), y: Math.round(o.y), r: o.r, evId: o.evId || null, seed: o.seed || 0, mode: o.mode || null, opened: !!o.opened, used: !!o.used, t: o.t || 0 }))
  };
}
function partyHostAnnounceRoom() { if (Party.host && Party.status === 'run') partySend('room', partyRoomInfo()); }
function partyHostAnnounceClear() {
  if (!Party.host || Party.status !== 'run' || !run || !run.room) return;
  partySend('clear', { doors: (run.doors || []).map(x => ({ type: x.type, idx: x.idx, x: x.x, sealed: false })), roomType: run.room.type, mbType: run.mbType || null, cleared: true });
}
function partyGuestClear(d) {
  if (!run || !run.room) return;
  run.room.cleared = true; run.room.resolved = true;
  if (Array.isArray(d.doors) && d.doors.length) {
    run.doors = d.doors.map((x, i) => ({ type: x.type, idx: x.idx != null ? x.idx : i, x: x.x, sealed: false }));
    for (const dr of run.doors) fx.push({ type: 'ring', x: dr.x, y: RX(96), t: 0, dur: 0.7, r0: 10, r1: RX(96), col: doorColor(dr.type), flat: 1 });
  }
  if (d.mbType) run.mbType = d.mbType;
  renderMini(); updateHud();
}
function partyGuestRoom(d) {
  if (!d || !d.type) return;
  if (Party.status !== 'run') { Party.pendingRoom = d; return; }
  closeModals(); App.modal = null;
  if (d.floor != null) run.floor = d.floor;
  if (d.depth != null) run.depth = d.depth;
  if (d.roomsPerFloor != null) run.roomsPerFloor = d.roomsPerFloor;
  enterRoom(d.type, { seed: d.seed, floor: d.floor, depth: d.depth, roomsPerFloor: d.roomsPerFloor, doorCount: d.doorCount, cleared: d.cleared, mbType: d.mbType, doors: d.doors, objs: d.objs, igniteT: d.igniteT, guest: true });
}
/* 게스트 방 입장 — 방장이 보낸 오브젝트 목록 배치 + 빈사 소생 */
function partyGuestEnterRoom(type, opts) {
  opts = opts || {};
  if (opts.mbType) run.mbType = opts.mbType;
  if (Array.isArray(opts.objs)) {
    for (const o of opts.objs) {
      if (o.k === 'stairs' || o.k === 'exit_gate') continue;   // 계단·출구는 보스 처치 연출과 함께 호스트 이벤트로 다시 배치
      objects.push({ kind: o.k, x: o.x, y: o.y, r: o.r || 30, evId: o.evId || null, seed: o.seed || 1, used: !!o.used, opened: !!o.opened, t: o.t || 0 });
    }
  }
  if (opts.igniteT) run.room.igniteT = opts.igniteT;
  if (player && player.down) partyReviveSelf('다음 방 진입');
  if (opts.cleared && Array.isArray(opts.doors)) {
    run.room.cleared = true; run.room.resolved = true;
    run.doors = opts.doors.map((x, i) => ({ type: x.type, idx: x.idx != null ? x.idx : i, x: x.x, sealed: false }));
  }
  enemies.length = 0;
  renderMini(); updateHud();
}

/* ---------------- 위치·상태 동기화 (파티 런) ---------------- */
function partySyncSelf() {
  if (!Party.me) return;
  Party.me.cls = player.cls; Party.me.level = player.level || Party.me.level;
  Party.me.hp = Math.max(0, player.hp); Party.me.maxHp = player.maxHp; Party.me.down = !!player.down; Party.me.downT = player.down ? (player.downT || 0) : 0;
  Party.me.x = player.x; Party.me.y = player.y; Party.me.rx = player.x; Party.me.ry = player.y; Party.me.aim = player.aim; Party.me.moving = !!player.moving;
}
function partySync(dt) {
  const now = partyNow();
  if (Party.status === 'lobby' || Party.status === 'connecting') {
    if (Party.status === 'lobby') {
      if (Party.host && now - Party._t.lobby > 1400) { Party._t.lobby = now; partyBroadcastLobby(); }
      if (!Party.host && Party.members.length <= 1) {
        if (now - Party._t.hello > 900) { Party._t.hello = now; partySend('hello', partyMeObj()); }
        if (Party._helloDeadline && now > Party._helloDeadline) { Party._helloDeadline = 0; Party.err = '방을 찾을 수 없습니다 — 초대 코드를 확인해라'; toast('방을 찾을 수 없습니다', 'violet'); partyLeave(true); refreshPartyLobbyUI(); }
      }
      if (now - Party._t.hud > 250) { Party._t.hud = now; refreshPartyLobbyUI(); }
    }
    return;
  }
  if (Party.status !== 'run' || !run || !player) return;
  partySyncSelf();
  const posGap = 1000 / PARTY_CFG.posHz;   // 12Hz 이하 스로틀
  if (now - Party._t.pos >= posGap) {
    const moved = Math.abs(player.x - Party._lx) > 0.4 || Math.abs(player.y - Party._ly) > 0.4 || Math.abs(player.aim - Party._la) > 0.04 || (!!player.moving) !== Party._lm || !!player.down !== !!Party._ld;
    if (moved || now - Party._t.posForce > 1000) {
      Party._t.pos = now;
      if (moved) Party._t.posForce = now;
      Party._lx = player.x; Party._ly = player.y; Party._la = player.aim; Party._lm = !!player.moving; Party._ld = !!player.down;
      partySend('pos', [Math.round(player.x), Math.round(player.y), +player.aim.toFixed(2), player.moving ? 1 : 0, player.down ? 1 : 0]);
    }
  }
  if (now - Party._t.st >= 500) {
    Party._t.st = now;
    partySend('st', [Math.max(0, Math.round(player.hp)), player.maxHp, player.down ? 1 : 0, player.down ? +Math.max(0, player.downT || 0).toFixed(1) : 0]);
  }
  if (Party.host && now - Party._t.es >= 1000 / PARTY_CFG.snapHz) { Party._t.es = now; partyHostSendSnapshot(); }
  if (!Party.host) {
    if (Object.keys(Party._dmgQ).length && now - Party._dmgT >= 90) partyFlushDamage();
  }
  const k = 1 - Math.exp(-14 * dt);
  for (const m of Party.members) {
    if (!m || m.isMe) continue;
    m.rx = lerp(m.rx, m.x, k); m.ry = lerp(m.ry, m.y, k);
    if (m.down) m.downT = Math.max(0, (m.downT || 0) - dt);
  }
  if (now - Party._t.hud > 120) { Party._t.hud = now; updatePartyHud(); }
  partyCheckWipe(now);
}

/* ---------------- 호스트: 몹 스냅샷 (8Hz) ---------------- */
function partyHostSendSnapshot() {
  if (!Party.host) return;
  const es = [];
  for (const e of enemies) {
    if (e.dead) continue;
    let f = 0;
    if (e.boss) f |= 1; if (e.miniboss) f |= 2; if (e.elite) f |= 4; if (e.cursed) f |= 8; if (e.p2) f |= 16; if (e.atkAnim > 0) f |= 32;
    es.push([e.uid, e.type, Math.round(e.x), Math.round(e.y), Math.round(e.hp), e.maxHp, f, Math.round(e.r), Math.round((e.atkAnim || 0) * 100) / 100, e.name || '']);
  }
  const snap = { e: es };
  // 위험 장판(적 소유 zone)도 함께 보내 게스트가 피할 수 있게 (보스·중간보스 대형 패턴)
  const ez = [];
  for (const z of zones) {
    if (!z.enemy) continue;
    ez.push([Math.round(z.x), Math.round(z.y), z.r, Math.round(z.dmg || 0), z.type || '', z.col || '#ff5a4a', Math.round((z.dur - z.t) * 10) / 10]);
  }
  if (ez.length) snap.z = ez;
  if (telegraphs.length) snap.t = telegraphs.slice(0, 12).map(t => [Math.round(t.x), Math.round(t.y), t.r || 0, +(t.dur || 0).toFixed(2), +(t.t || 0).toFixed(2), t.kind || '', t.ang != null ? +t.ang.toFixed(2) : null, t.dmg || 0]);
  partySend('es', snap);
}
/* 게스트: 몹 스냅샷 적용 — 없으면 생성, 있으면 보간 목표 갱신 */
function partyMakeGuestEnemy(s) {
  const type = s[1], def = (typeof ENEMIES !== 'undefined' && ENEMIES[type]) ? ENEMIES[type] : null;
  if (!def) return null;
  const f = s[6] | 0;
  const e = {
    uid: s[0], type, def, x: s[2], y: s[3], r: s[7] || def.r, hp: s[4], maxHp: s[5] || def.hp, tx: s[2], ty: s[3],
    dmg: def.dmg, spd: def.spd, atkCd: 1, atkAnim: s[8] || 0, face: 1, seed: (s[0] % 9) + 0.5, moving: false,
    p2: !!(f & 16), p2T: 0, p2Msg: null, elite: !!(f & 4) || !!def.elite, boss: !!(f & 1) || !!def.boss, miniboss: !!(f & 2) || !!def.miniboss, cursed: !!(f & 8),
    hitFlash: 0, kbx: 0, kby: 0, slow: 0, poison: 0, poisonT: 0, burn: 0, burnT: 0, burnAcc: 0, burnFx: 0, root: 0, weak: 0, marked: 0, bleed: 0, bleedT: 0, bleedAcc: 0, confuse: 0, leeches: [],
    dead: false, patternT: 2, pattern: 0, chargeT: 0, chargeDir: { x: 0, y: 0 }, summonDone: false, spawnT: 0, guest: true, name: s[9] || def.ko,
    partyMul: partyHpMul(), color: def.col || null
  };
  return e;
}
function partyApplyEnemySnapshot(snap) {
  if (!snap || typeof snap !== 'object') return;
  const list = Array.isArray(snap.e) ? snap.e : [];
  if (!run || !run.room) return;
  const seen = {};
  for (const s of list) {
    const uid = s[0]; seen[uid] = 1;
    let e = enemies.find(x => x && x.uid === uid && !x.dead);
    if (!e) { e = partyMakeGuestEnemy(s); if (e) enemies.push(e); continue; }
    e.tx = s[2]; e.ty = s[3]; e.hp = s[4]; e.maxHp = s[5] || e.maxHp;
    const f = s[6] | 0; e.elite = !!(f & 4) || e.elite; e.cursed = !!(f & 8) || e.cursed; e.atkAnim = s[8] || 0;
    if (s[7]) e.r = s[7];
    if (s[9]) e.name = s[9];
  }
  // 호스트 스냅샷에서 사라진 몹 — 제거 (보상·처치는 'kill' 이벤트가 따로 처리)
  for (let i = enemies.length - 1; i >= 0; i--) { const e = enemies[i]; if (e && e.guest && !seen[e.uid]) enemies.splice(i, 1); }
  // 적 위험 장판 동기화(게스트 로컬 전용 — 호스트에서 온 것만 교체)
  if (Array.isArray(snap.z)) {
    zones = zones.filter(z => !z.enemy);
    for (const z of snap.z) zones.push({ x: z[0], y: z[1], r: z[2], dmg: z[3], type: z[4] || 'brine', col: z[5] || '#ff5a4a', t: 0, dur: Math.max(0.4, +z[6] || 1), tick: 0, enemy: true, guest: true });
  }
  if (Array.isArray(snap.t)) {
    // 예고 텔레그래프 — 게스트에서는 시각 표시만 (피해는 호스트 판정)
    for (const tg of snap.t) {
      const ex = telegraphs.find(t => t.guest && Math.abs(t.x - tg[0]) < 2 && Math.abs(t.y - tg[1]) < 2 && Math.abs(t.r - tg[2]) < 2 && (t.t || 0) <= (tg[4] || 0) + 0.05);
      if (!ex) telegraphs.push({ x: tg[0], y: tg[1], r: tg[2], dur: Math.max(0.1, tg[3] || 0.5), t: Math.min(tg[4] || 0, (tg[3] || 0.5) * 0.9), kind: tg[5] || 'slam', ang: tg[6], dmg: 0, guest: true, from: -1 });
    }
  }
}
/* 게스트: 몹 AI 대신 보간 이동만 */
function partyGuestUpdateEnemies(dt) {
  for (const e of enemies) {
    if (!e || e.dead) continue;
    if (e.hitFlash > 0) e.hitFlash -= dt;
    if (e.spawnT > 0) e.spawnT -= dt;
    if (e.tx != null) {
      const k = 1 - Math.exp(-12 * dt);
      const nx = e.x + (e.tx - e.x) * k, ny = e.y + (e.ty - e.y) * k;
      e.face = (e.tx >= e.x) ? 1 : -1;
      e.x = nx; e.y = ny;
    }
  }
}
/* 게스트: 내 타격 피해를 모아 호스트에 보고 */
function partyOnEnemyDamaged(e, dmg, opts) {
  if (!isPartyGuest() || !e || e.uid == null) return;
  if (opts && (opts.fromRemote || opts.fromDot)) return;
  if (!(dmg > 0)) return;
  Party._dmgQ[e.uid] = (Party._dmgQ[e.uid] || 0) + dmg;
}
function partyFlushDamage() {
  const q = Party._dmgQ; Party._dmgQ = {}; Party._dmgT = partyNow();
  const hits = [];
  for (const uid in q) { const amt = Math.round(q[uid]); if (amt > 0) hits.push([+uid, amt]); }
  if (hits.length) partySend('dmg', hits);
}
function partyHostApplyGuestDamage(hits) {
  if (!Array.isArray(hits)) return;
  for (const h of hits) {
    const e = enemies.find(x => x && x.uid === h[0] && !x.dead); if (!e) continue;
    damageEnemy(e, Math.max(1, +h[1] || 1), { crit: false, fromRemote: true, col: '#ffd0c0' });
  }
}
/* 호스트: 적 사격 → 게스트에게도 발사 이벤트 */
function partyOnEnemyShot(pj) {
  if (!Party.host || Party.status !== 'run' || !pj || pj.team !== 'e') return;
  partySend('shot', [Math.round(pj.x), Math.round(pj.y), +pj.ang.toFixed(3), Math.round(Math.hypot(pj.vx, pj.vy)), Math.round(pj.dmg * 10) / 10, pj.type || 'ebolt', pj.r || 9, pj.from || 0, pj.parryable === false ? 0 : 1]);
}
function partyGuestShot(d) {
  if (!Array.isArray(d)) return;
  const x = d[0], y = d[1], ang = d[2], spd = d[3], dmg = d[4], type = d[5] || 'ebolt', rr = d[6] || 9;
  const col = type === 'acid' ? '#a0e04a' : type === 'gold' ? '#ffd76b' : type === 'brine' ? '#5ad6e0' : type === 'blade' ? '#ff5a4a' : type === 'voidorb' ? '#b48bff' : '#ff5a8a';
  const parryable = d[8] !== 0;
  projectiles.push({ uid: ++uid, x, y, ox: x, oy: y, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, ang, r: rr, range: spd * 3.4, dmg, team: 'e', type, life: 3.3, maxLife: 3.3, pierce: 1, crit: false, kb: 0, col, hitIds: [], from: d[7] || -1, seed: rand(0, 9), parryable, durability: parryable ? 1 : 0, maxDurability: parryable ? 1 : 0, guest: true });
}
/* 호스트: 몹 처치 알림 → 게스트 보상 처리 */
function partyOnEnemyKilled(e) {
  if (!Party.host || Party.status !== 'run' || !e) return;
  partySend('kill', [e.uid, e.type, Math.round(e.x), Math.round(e.y), e.boss ? 1 : 0, e.miniboss ? 1 : 0, e.elite ? 1 : 0, e.cursed ? 1 : 0]);
}
function partyGuestKill(d) {
  if (!Array.isArray(d)) return;
  const e = enemies.find(x => x && x.uid === d[0] && !x.dead);
  if (e) { e.hp = 0; killEnemy(e); }
}
/* 호스트: 근접·돌진 등이 원격 파티원을 노릴 때 */
function partyPickEnemyTarget(e) {
  if (!Party.host || !isPartyRun()) return null;
  let best = null, bd = Math.hypot(player.x - e.x, (player.y - 24) - (e.y - e.r * 0.8));
  for (const m of Party.members) {
    if (!m || m.isMe || m.down || (m.hp || 0) <= 0 || m.connected === false) continue;
    if (!m.x && !m.y) continue;
    const d = Math.hypot(m.x - e.x, (m.y - 24) - (e.y - e.r * 0.8));
    if (d < bd * 0.92 && d < 1000) { bd = d; best = m; }
  }
  return best ? { id: best.id, x: best.x, y: best.y, r: 15, ref: best } : null;
}
function partyHitRemote(memberId, dmg, source) {
  const m = partyFind(memberId); if (!m) return;
  const src = (source && source.def) ? source.def.ko : (typeof source === 'string' ? source : '적의 공격');
  partySend('hit', { to: memberId, dmg: Math.max(1, Math.round(dmg)), src });
  m.lastHitT = partyNow();
}

/* ---------------- 빈사(다운) · 부활 · 전멸 ---------------- */
function partyDownPlayer(cause) {
  if (!player || player.down) return;
  player.hp = 0; player.down = true; player.downT = PARTY_CFG.downSec; player.downCause = cause || '어둠';
  player.invuln = 0; player.rollT = 0; player.swingT = 0; player.atkAnim = null; player.moving = false; player.reviveT = 0;
  addText(player.x, player.y - 86, '빈사!', '#ff8a80', true);
  toast('빈사 상태 — ' + PARTY_CFG.downSec + '초 안에 아군이 다가와 E(상호작용)로 부활시켜야 한다', 'violet');
  sfx('madness'); updateHud(); updatePartyHud(true);
  partySend('st', [0, player.maxHp, 1, PARTY_CFG.downSec]);
}
function partyDownTick(dt) {
  if (!player || !player.down) return;
  player.downT = Math.max(0, (player.downT || 0) - dt);
  if (player.downT <= 0) {
    player.down = false;
    die((player.downCause || '어둠') + ' — 빈사로 쓰러진 채 부활 시간이 끝났다');
  }
}
function partyReviveSelf(byLabel) {
  if (!player || !player.down) return;
  player.down = false; player.downT = 0; player.reviveT = 0;
  player.hp = Math.max(1, Math.round(player.maxHp * PARTY_CFG.revivePct));
  player.invuln = 1.6; player.hitFlash = 0.15;
  addText(player.x, player.y - 88, '부활! HP ' + Math.round(PARTY_CFG.revivePct * 100) + '%', '#ffe6a8', true);
  fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.7, r0: 18, r1: 140, col: '#ffe6a8' });
  toast('일어섰다 — ' + (byLabel || '아군의 부활') + ' (HP ' + Math.round(PARTY_CFG.revivePct * 100) + '%)', 'gold');
  updateHud(); updatePartyHud(true);
  partySend('st', [Math.round(player.hp), player.maxHp, 0, 0]);
}
/* 내 주변에 쓰러진 파티원이 있는가 (가장 가까운 1명) */
function partyNearestDowned() {
  if (!isPartyRun() || !player || player.down) return null;
  let best = null, bd = RX(PARTY_CFG.reviveRange);
  for (const m of Party.members) {
    if (!m || m.isMe || !m.down || !m.connected) continue;
    const d = Math.hypot(m.rx - player.x, m.ry - player.y);
    if (d < bd) { bd = d; best = m; }
  }
  return best;
}
function partyStartRevive(m) {
  if (!m || player.down) return;
  player.reviveT = PARTY_CFG.reviveHold; player.reviveTarget = m.id;
  player.reviveName = m.name || '파티원';
  addText(player.x, player.y - 80, (m.name || '파티원') + ' 부활 중…', '#ffe6a8', false);
}
function partyReviveTick(dt) {
  if (!player || !player.reviveT || player.reviveT <= 0) { if (player && player.reviveTarget) { player.reviveTarget = null; } return; }
  const m = partyFind(player.reviveTarget);
  if (!m || !m.down || player.down || Math.hypot(m.rx - player.x, m.ry - player.y) > RX(PARTY_CFG.reviveRange + 30)) { player.reviveT = 0; player.reviveTarget = null; return; }
  player.reviveT -= dt;
  if (player.reviveT <= 0) {
    player.reviveT = 0; player.reviveTarget = null;
    partySend('rev', { to: m.id, by: player.cls });
    addText(m.rx, m.ry - 82, '부활 시도!', '#ffe6a8', true);
  }
}
function partyOnPlayerDead() { /* 사망 정산은 각자 die() → 로컬 랭킹/서버 업로드 */ }
function partyCheckWipe(now) {
  if (!run || !run.party || !player || App.mode !== 'run') return;
  const alive = [];
  if (!player.down) alive.push(Party.id);
  for (const m of Party.members) { if (!m || m.isMe) continue; if (m.connected && !m.down && (m.hp || 0) > 0) alive.push(m.id); }
  if (alive.length > 0) { Party._wipeSent = false; return; }
  if (now - Party._t.wipe < 700) return;
  Party._t.wipe = now;
  if (Party.host) { partySend('wipe', {}); partyWipe(); }
  else if (Party.members.every(m => m.isMe ? true : (m.down || (m.hp || 0) <= 0 || !m.connected))) partyWipe();   // 게스트 로컬 판정(호스트 메시지 유실 대비)
}
function partyWipe() {
  if (App.mode !== 'run' || !player) return;
  if (!player.down) return;
  player.down = false; player.hp = 0;
  die('파티 전멸 — 모두 쓰러졌다');
}

/* ---------------- 원격 파티원 렌더 ---------------- */
function drawPartyMember(c, m) {
  if (!m || m.rx == null) return;
  const x = m.rx, y = m.ry, cls = CLASS_MAP[m.cls] || CLASS_MAP.exec;
  c.save();
  // 그림자
  c.fillStyle = 'rgba(0,0,0,0.55)'; c.beginPath(); c.ellipse(x, y + 2, m.down ? 30 : 24, m.down ? 10 : 8, 0, 0, TAU); c.fill();
  if (m.down) {
    // 빈사 — 쓰러진 실루엣 + 부활 안내
    c.save(); c.translate(x, y - 6); c.rotate(-Math.PI / 2 * 0.92);
    c.globalAlpha = 0.85;
    const hero = (typeof GFX !== 'undefined') ? GFX[m.cls] : null;
    if (hero) { const h = 74, w = h * hero.width / hero.height; c.drawImage(hero, -w / 2, -h, w, h); }
    else { c.fillStyle = cls.pal ? cls.pal.cloak : '#3a2c33'; c.beginPath(); c.ellipse(0, -18, 14, 22, 0, 0, TAU); c.fill(); }
    c.restore();
    c.save(); c.globalCompositeOperation = 'lighter'; c.globalAlpha = 0.55;
    c.strokeStyle = '#ff5a4a'; c.lineWidth = 2.4; c.beginPath(); c.arc(x, y - 6, 30 + Math.sin(App.time * 5) * 3, 0, TAU); c.stroke(); c.restore();
    c.font = 'bold 13px "Noto Serif CJK KR",Georgia,serif'; c.textAlign = 'center';
    const nm = (m.name || '파티원') + ' · 빈사 ' + Math.ceil(m.downT || 0) + 's';
    c.lineWidth = 4; c.strokeStyle = '#0a0709'; c.strokeText(nm, x, y - 74); c.fillStyle = '#ff9a8a'; c.fillText(nm, x, y - 74);
  } else {
    const fr = { row: 0, col: 0, part: 'idle', idx: 0 };
    if (m.moving) { const idx = Math.floor(App.time * 8) % 12; fr.row = idx >= 6 ? 1 : 0; fr.col = idx % 6; fr.part = 'walk'; fr.idx = idx; }
    const sh = (typeof GFX !== 'undefined') ? GFX['sheet24_' + m.cls] : null;
    if (sh && fr.part === 'walk') {
      const fw = sh.width / 6, fh = sh.height / 4;
      const h2 = sheetRenderH(fh), w2 = h2 * fw / fh;
      c.drawImage(sh, fr.col * fw, fr.row * fh, fw, fh, x - w2 / 2, y - h2, w2, h2);
    } else {
      const hero = (typeof GFX !== 'undefined') ? GFX[m.cls] : null;
      if (hero) { const h = 92, w = h * hero.width / hero.height; c.drawImage(hero, x - w / 2, y - h, w, h); }
      else { c.fillStyle = cls.pal ? cls.pal.cloak : '#3a2c33'; c.beginPath(); c.ellipse(x, y - 30, 16, 26, 0, 0, TAU); c.fill(); c.strokeStyle = '#0a0709'; c.lineWidth = 3; c.stroke(); }
    }
    // 이름 + HP 바
    c.font = 'bold 12px "Noto Serif CJK KR",Georgia,serif'; c.textAlign = 'center';
    c.lineWidth = 3.4; c.strokeStyle = '#0a0709'; c.strokeText(m.name || '파티원', x, y - 100); c.fillStyle = m.isHost ? '#ffe6a8' : '#e8e0d0'; c.fillText(m.name || '파티원', x, y - 100);
    const bw = 54, bh = 6, bx = x - bw / 2, by = y - 94;
    c.fillStyle = 'rgba(8,6,9,0.85)'; c.fillRect(bx - 1, by - 1, bw + 2, bh + 2);
    const hpF = clamp((m.hp || 0) / Math.max(1, m.maxHp || 1), 0, 1);
    c.fillStyle = hpF > 0.5 ? '#4fd06a' : (hpF > 0.25 ? '#e8b23a' : '#d22a30'); c.fillRect(bx, by, bw * hpF, bh);
  }
  c.restore();
}
/* 파티원 시야 — 어둠 오버레이에서 쓰는 현재 렌더 좌표 */

/* ---------------- 파티 HUD (화면 좌상단 아래 파티원 카드 + 방 코드) ---------------- */
function ensurePartyHud() {
  let el = document.getElementById('partyHud');
  if (el) return el;
  const hud = document.getElementById('hud'); if (!hud) return null;
  el = document.createElement('div'); el.id = 'partyHud'; el.className = 'hidden'; el.dataset.testid = 'partyHud';
  hud.appendChild(el);
  return el;
}
function hidePartyHud() { const el = document.getElementById('partyHud'); if (el) el.classList.add('hidden'); }
function updatePartyHud(force) {
  const el = ensurePartyHud(); if (!el) return;
  if (!isPartyRun() || !player) { el.classList.add('hidden'); return; }
  el.classList.remove('hidden');
  const list = Party.members && Party.members.length ? Party.members : [Party.me].filter(Boolean);
  const html = [`<div class="pHudHead" data-testid="partyCode">방 코드: <b>${sbEsc(Party.code || (run && run.partyCode) || '----')}</b><span>${list.length}인 파티</span></div>`];
  for (const m of list) {
    if (!m) continue;
    const isMe = !!m.isMe || m.id === Party.id;
    const hp = isMe ? Math.max(0, player.hp) : Math.max(0, m.hp || 0);
    const mx = isMe ? player.maxHp : Math.max(1, m.maxHp || 150);
    const down = isMe ? !!player.down : !!m.down;
    const clsId = isMe ? player.cls : m.cls;
    const pct = clamp(hp / mx * 100, 0, 100);
    const stateTxt = down ? '빈사' : (pct <= 25 ? '위험' : '생존');
    html.push(`<div class="pCard${down ? ' down' : ''}${isMe ? ' me' : ''}" data-testid="partyCard" data-member="${sbEsc(m.id || '')}">` +
      `<canvas class="pPortrait" width="56" height="56" data-cls="${sbEsc(clsId || 'exec')}"></canvas>` +
      `<div class="pInfo"><div class="pName">${sbEsc(isMe ? '나' : (m.name || '파티원'))}${m.host ? ' <i class="pCrown">♛</i>' : ''}<small>${sbEsc(partyClsName(clsId))}</small></div>` +
      `<div class="pHpBar"><i style="width:${pct.toFixed(1)}%"></i></div><div class="pState">${down ? '☠ 빈사 ' + Math.ceil(isMe ? (player.downT || 0) : (m.downT || 0)) + 's' : '❤ ' + Math.ceil(hp) + '/' + mx}</div></div></div>`);
  }
  el.innerHTML = html.join('');
  // 초상화 그리기
  if (typeof GFX !== 'undefined') {
    for (const cv of el.querySelectorAll('canvas.pPortrait')) {
      const cc = cv.getContext('2d'); cc.clearRect(0, 0, cv.width, cv.height);
      const hero = GFX[cv.dataset.cls];
      if (hero) { const s = Math.min(cv.width / hero.width, cv.height / hero.height); const w = hero.width * s, h = hero.height * s; cc.drawImage(hero, (cv.width - w) / 2, (cv.height - h) / 2, w, h); }
      else { cc.fillStyle = '#3a2c33'; cc.fillRect(4, 4, cv.width - 8, cv.height - 8); }
    }
  }
}

/* ---------------- 파티 UI: 로비 모달 / 대기실 모달 ---------------- */
function partyMemberCardHTML(m) {
  const cls = CLASS_MAP[m.cls] || CLASS_MAP.exec;
  return `<div class="pLobbyCard${m.isMe ? ' me' : ''}" data-testid="partyLobbyCard" data-member="${sbEsc(m.id || '')}">` +
    `<canvas class="pPortrait" width="64" height="64" data-cls="${sbEsc(m.cls || 'exec')}"></canvas>` +
    `<div class="pLobbyInfo"><div class="pLobbyName">${sbEsc(m.name || '생존자')}${m.isMe ? ' <small>(나)</small>' : ''}${m.host ? ' <b class="pCrown">♛ 방장</b>' : ''}</div>` +
    `<div class="pLobbyCls">${sbEsc(cls.ko)} <small>${sbEsc(cls.en || '')}</small></div>` +
    `<div class="pLobbyState ${m.host ? 'host' : (m.ready ? 'ready' : 'wait')}" data-testid="partyLobbyState">${m.host ? '출격 대기' : (m.ready ? '✔ 준비 완료' : '⏳ 대기 중')}</div></div></div>`;
}
function paintPartyPortraits(root) {
  if (!root || typeof GFX === 'undefined') return;
  for (const cv of root.querySelectorAll('canvas.pPortrait')) {
    const cc = cv.getContext('2d'); cc.clearRect(0, 0, cv.width, cv.height);
    const hero = GFX[cv.dataset.cls];
    if (hero) { const s = Math.min(cv.width / hero.width, cv.height / hero.height); const w = hero.width * s, h = hero.height * s; cc.drawImage(hero, (cv.width - w) / 2, (cv.height - h) / 2, w, h); }
    else { cc.fillStyle = '#3a2c33'; cc.fillRect(6, 6, cv.width - 12, cv.height - 12); }
  }
}
function openPartyModal() {
  const m = openModal(`
    <button class="closeX" data-testid="partyClose">✕</button>
    <h3>👥 파티 플레이</h3><div class="mSub">2~4인 실시간 협동 · SUPABASE REALTIME</div>
    <div class="bloodRule"></div>
    <p class="partyDesc">최대 4인까지 같은 던전을 함께 내려간다. <b>방장</b>이 몹·문·다음을 정하고, 파티원은 각자 이동·공격한다.<br>HP 0이면 바로 죽지 않고 <b>빈사</b>(15초) — 아군이 다가와 <b>E</b>로 부활시킨다 (HP 30%). 전원 빈사면 전멸.</p>
    <div class="partyCreateRow">
      <button class="ironBtn blood big" data-testid="partyCreate"><span class="btnMain">방 만들기</span><span class="btnSub">4~6자리 초대 코드 생성 · 최대 4인</span></button>
    </div>
    <div class="partyJoinRow">
      <input id="partyCodeInput" data-testid="partyCodeInput" class="partyInput" maxlength="6" inputmode="numeric" autocomplete="off" placeholder="초대 코드 (4~6자리 숫자)">
      <button class="ironBtn" data-testid="partyJoin"><span class="btnMain">코드로 참가</span><span class="btnSub">JOIN PARTY</span></button>
    </div>
    <div class="partyErr" id="partyErr" data-testid="partyErr"></div>
    <p class="acctFoot">방 코드는 4~6자리 숫자다. 방장이 [출격]을 누르면 준비한 파티원이 함께 출정한다. 파티 플레이는 인원별로 다른 랭킹(2인·3인·4인)에 기록된다.</p>`, 'party');
  const errEl = m.querySelector('#partyErr');
  const showErr = () => { errEl.textContent = Party.err || ''; };
  m.querySelector('[data-testid="partyCreate"]').addEventListener('click', () => { partyCreate(); });
  m.querySelector('[data-testid="partyJoin"]').addEventListener('click', () => { const inp = m.querySelector('#partyCodeInput'); partyJoin(inp ? inp.value : ''); if (Party.err) showErr(); });
  const inp = m.querySelector('#partyCodeInput'); if (inp) inp.addEventListener('keydown', e => { if (e.key === 'Enter') { partyJoin(inp.value); if (Party.err) showErr(); } });
  m.querySelector('[data-testid="partyClose"]').addEventListener('click', () => requestCloseModal());
  modalOpen('party', () => { if (Party.status === 'idle' || Party.status === 'connecting') partyLeave(true); });
  showErr();
}
function openPartyLobbyModal() {
  if (!EL.modalRoot) return;
  const m = openModal(`
    <button class="closeX" data-testid="partyLobbyClose">✕</button>
    <h3>파티 대기실</h3><div class="mSub">PARTY LOUNGE · 최대 4인 · 실시간</div>
    <div class="bloodRule"></div>
    <div class="partyCodeBox" data-testid="partyCodeBox">초대 코드 <b id="partyCodeTxt" data-testid="partyCodeTxt">${sbEsc(Party.code || '----')}</b><span class="pConn" id="partyConnTxt" data-testid="partyConn"></span></div>
    <div class="partyLobbyList" id="partyMembers" data-testid="partyMembers"></div>
    <div class="partyErr" id="partyErrLobby" data-testid="partyErrLobby"></div>
    <div class="mBtns">
      <button class="ironBtn blood" id="partyStartBtn" data-testid="partyStartBtn" style="display:none"><span class="btnMain">출격</span><span class="btnSub">START · 방장 확정</span></button>
      <button class="ironBtn purple" id="partyReadyBtn" data-testid="partyReadyBtn" style="display:none"><span class="btnMain">준비 완료</span><span class="btnSub">READY</span></button>
      <button class="ironBtn small" id="partyLeaveBtn" data-testid="partyLeaveBtn"><span class="btnMain">나가기</span><span class="btnSub">LEAVE</span></button>
    </div>
    <p class="acctFoot">이 코드를 친구에게 알려 주면 [👥 파티 플레이 → 코드로 참가] 로 들어온다. 방장이 <b>출격</b>하면 모두 함께 시작한다.</p>`, 'partyLobby');
  m.querySelector('#partyStartBtn').addEventListener('click', () => partyHostStart());
  m.querySelector('#partyReadyBtn').addEventListener('click', () => partyToggleReady());
  m.querySelector('#partyLeaveBtn').addEventListener('click', () => { partyLeave(); closeModals(); openPartyModal(); });
  m.querySelector('[data-testid="partyLobbyClose"]').addEventListener('click', () => requestCloseModal());
  modalOpen('partyLobby', () => { partyLeave(true); });
  refreshPartyLobbyUI();
}
function refreshPartyLobbyUI() {
  if (!EL.modalRoot) return;
  if (!App.modal || App.modal.type !== 'partyLobby') return;
  const root = EL.modalRoot;
  const listEl = root.querySelector('#partyMembers'); if (!listEl) return;
  const mem = (Party.members && Party.members.length) ? Party.members : [Party.me].filter(Boolean);
  listEl.innerHTML = mem.map(partyMemberCardHTML).join('') + (mem.length < PARTY_CFG.max ? `<div class="pLobbySlot empty" data-testid="partySlotEmpty">빈 자리 — 친구를 기다리는 중 (${mem.length}/${PARTY_CFG.max})</div>` : '');
  paintPartyPortraits(listEl);
  const connEl = root.querySelector('#partyConnTxt');
  if (connEl) {
    const n = mem.length;
    const st = Party.status;
    connEl.textContent = st === 'connecting' ? '연결 중…' : (st === 'lobby' ? (Party.host ? ('방장 · ' + n + '명 접속') : (n >= 2 ? (n + '명 모임') : '방 찾는 중…')) : (st === 'idle' ? '연결 끊김' : st));
    connEl.dataset.state = st === 'idle' || st === 'connecting' ? 'wait' : 'ok';
  }
  const codeEl = root.querySelector('#partyCodeTxt'); if (codeEl) codeEl.textContent = Party.code || '----';
  const errEl = root.querySelector('#partyErrLobby'); if (errEl) errEl.textContent = Party.err || '';
  const sb = root.querySelector('#partyStartBtn'), rb = root.querySelector('#partyReadyBtn');
  if (sb) {
    sb.style.display = Party.host ? '' : 'none';
    const can = partyCanStart();
    sb.disabled = !can; sb.classList.toggle('locked', !can);
    const main = sb.querySelector('.btnMain'), sub = sb.querySelector('.btnSub');
    if (main) main.textContent = '출격 (' + mem.length + '인)';
    if (sub) sub.textContent = Party.members.length < 2 ? '최소 1명의 파티원을 기다리는 중' : (can ? 'START · 방장 확정' : '모든 파티원 준비 완료 후 출격 가능');
  }
  if (rb) {
    rb.style.display = Party.host ? 'none' : '';
    rb.classList.toggle('readyOn', !!Party.ready);
    const main = rb.querySelector('.btnMain'); if (main) main.textContent = Party.ready ? '준비 취소' : '준비 완료';
  }
}

/* ---------------- QA / 디버그 API ---------------- */
function partyDebug() {
  return {
    status: Party.status, code: Party.code, host: Party.host, conn: Party.conn, id: Party.id, ready: Party.ready, err: Party.err,
    members: (Party.members || []).map(m => ({ id: m.id, name: m.name, cls: m.cls, level: m.level, ready: !!m.ready, host: !!m.host, isMe: !!m.isMe, hp: m.hp, maxHp: m.maxHp, down: !!m.down, downT: +(m.downT || 0).toFixed(1), x: m.x, y: m.y, rx: m.rx, ry: m.ry, connected: m.connected !== false })),
    link: Party.link ? Party.link.stats() : null, dmgQ: Object.keys(Party._dmgQ || {}).length
  };
}
