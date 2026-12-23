/* ============================================================
   돌이킬 수 없는 길 (NO RETURN) — party.js  (v2.5.0)
   2~4인 실시간 협동 파티 — Supabase Realtime(순수 WebSocket, Phoenix 채널 규약)
   - 트래픽 최소화: 위치 12Hz 이하 스로틀 + 변한 값만 · 공격/피격/스킬/방 전환/보스 HP 는 이벤트성 브로드캐스트
   - 방장(Host) 주도: 몹 스폰·AI·방 시드·문 선택·보스/보상 상태 → 게스트는 스냅샷 보간 렌더
   - 빈사(다운)·부활(시간 제한 없음 — E 상호작용 채널, HP 30%)·방 클리어 후 다음 방 자동 소생·전원 다운 시 전멸
   - v2.5.2: 바닥 무기 드롭을 호스트 권위로 전원 동기화(drop/pickup/dropreq/chest) · 교체 무기 바닥 드롭
   ============================================================ */
'use strict';

const PARTY_CFG = { max: 4, posHz: 12, snapHz: 8, revivePct: 0.30, reviveHold: 1.1, reviveRange: 96, posFreshMs: 15000, dropLockSec: 0.4 };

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
function partyResetRuntime(m) { m.rx = m.x || 0; m.ry = m.y || 0; m.hp = m.maxHp || 150; m.connected = true; m.lastSeen = partyNow(); if (m.aim == null) m.aim = 0; if (m._ph == null) m._ph = Math.random() * 6.28; if (m.wt === undefined) m.wt = null; return m; }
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
  for (const ev of ['hello', 'lobby', 'ready', 'leave', 'start', 'full', 'room', 'clear', 'pos', 'st', 'es', 'dmg', 'kill', 'shot', 'rev', 'wipe', 'hit', 'bye', 'drop', 'pickup', 'dropreq', 'chest', 'atk', 'skl']) Party.link.on(ev, (d, from) => partyOn(ev, d || {}, from));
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
    if (Array.isArray(d)) { m.hp = Math.max(0, +d[0] || 0); m.maxHp = Math.max(1, +d[1] || 150); m.down = !!d[2]; m.downT = +d[3] || 0;
      /* v2.5.2 — 현재 든 무기(type·등급·저주) 동기화: 원격 파티원이 같은 무기를 손에 쥐고 그린다 */
      if (d.length >= 5) { m.wt = d[4] || null; m.wr = (+d[5] || 0); m.wc = d[6] || null; } }
    m.lastSeen = partyNow();
    return;
  }
  /* v2.5.2 바닥 무기 드롭 동기화 — 호스트가 정한 위치·type·등급·저주·dropId 를 게스트도 같은 바닥 무기로 띄운다 */
  if (ev === 'drop') { if (Party.host || Party.status !== 'run') return; partyGuestAddDrop(d); return; }
  if (ev === 'pickup') {
    if (Party.host) { partyRemoveDropById(d && d.i); partySend('pickup', { i: d && d.i }); }   // 게스트가 주운 무기 → 호스트 제거 + 전원 전파
    else partyRemoveDropById(d && d.i);
    return;
  }
  if (ev === 'dropreq') { if (!Party.host || Party.status !== 'run') return; if (Array.isArray(d.w)) { const w = weaponDropFromWire(d.w); if (w) spawnFloorWeapon(+d.x || 0, +d.y || 0, w, { lockT: +d.l || 0 }); } return; }
  if (ev === 'chest') { if (!Party.host || Party.status !== 'run') return; const o = objects.find(o => o.kind === 'chest' && !o.opened && Math.abs(o.x - (+d.x || 0)) < 3 && Math.abs(o.y - (+d.y || 0)) < 3); if (o) openChest(o); return; }
  /* v2.5.2 원격 공격 모션·검기·탄환 · Q 스킬 이펙트 (시각 연출 전용 — 판정·피해 없음) */
  if (ev === 'atk') { if (Party.status !== 'run') return; const m = partyFind(from); if (!m || !Array.isArray(d)) return; partyRemoteAttack(m, d); return; }
  if (ev === 'skl') { if (Party.status !== 'run') return; const m = partyFind(from); const cls = Array.isArray(d) ? d[0] : (d && d.cls); const aim = Array.isArray(d) ? +d[1] : +((d && d.aim) || 0); if (!cls || !CLASS_MAP[cls]) return; const mx = m ? m.rx : (+((d && d[2]) || 0)), my = m ? m.ry : (+((d && d[3]) || 0)); if (m) m.aim = aim; partyRemoteSkillFx(cls, mx, my, aim); return; }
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
/* ---------------- v2.5.2 바닥 무기 드롭 동기화 (호스트 권위) ---------------- */
function partyNextDropId() { run.dropSeq = (run.dropSeq || 0) + 1; return (Party.id || 'h') + '-' + run.dropSeq; }
function partyDropWire(p) { return { i: p.dropId, x: Math.round(p.x), y: Math.round(p.y), w: weaponDropWire(p.weapon), s: p.seed != null ? Math.round(p.seed) : 1, l: +(p.lockT || 0).toFixed(2) }; }
function partyHostSendDrop(p) { if (Party.host && Party.status === 'run' && p && p.dropId) partySend('drop', partyDropWire(p)); }
function partyGuestAddDrop(d) {
  if (!d || !d.i || !Array.isArray(d.w) || !run) return null;
  if (pickups.some(p => p && p.kind === 'weapon' && p.dropId === d.i)) return null;
  const w = weaponDropFromWire(d.w);
  const p = { kind: 'weapon', dropId: String(d.i), x: +d.x || 0, y: +d.y || 0, r: 20, weapon: w, seed: d.s != null ? +d.s : 1, t: 0, lockT: +d.l || 0 };
  pickups.push(p);
  return p;
}
function partyRemoveDropById(id) { if (!id) return false; for (let i = 0; i < pickups.length; i++) { const p = pickups[i]; if (p && p.kind === 'weapon' && p.dropId === id) { pickups.splice(i, 1); return true; } } return false; }
/* 내가 바닥 무기를 주웠다(교체 포함) — 호스트는 전원에게 'pickup', 게스트는 호스트에게 알려 재전파 */
function partyOnWeaponPickup(p) { if (!isPartyRun() || !p || !p.dropId) return; partySend('pickup', { i: p.dropId }); }
/* 게스트가 교체 등으로 뺀 무기를 바닥에 떨어뜨린다 — 호스트가 dropId 를 붙여 'drop' 으로 전원에게 전파 */
function partyGuestRequestDrop(x, y, w, opts) {
  if (!w || !Party.link) return;
  partySend('dropreq', { x: Math.round(x), y: Math.round(y), w: weaponDropWire(w), l: +((opts && opts.lockT) || 0).toFixed(2) });
}
/* 게스트가 연 상자 — 호스트 화면의 같은 상자도 열어 호스트가 무기 드롭을 전원에게 전파 */
function partyGuestRequestChest(o) { if (!o || !Party.link) return; partySend('chest', { x: Math.round(o.x), y: Math.round(o.y) }); }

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
  Party.me.hp = Math.max(0, player.hp); Party.me.maxHp = player.maxHp; Party.me.down = !!player.down; Party.me.downT = 0;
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
    const _cw = player.weapons[player.slot];
    partySend('st', [Math.max(0, Math.round(player.hp)), player.maxHp, player.down ? 1 : 0, 0, _cw ? _cw.type : '', _cw ? (_cw.rarity | 0) : 0, _cw ? (_cw.curse || '') : '']);
  }
  if (Party.host && now - Party._t.es >= 1000 / PARTY_CFG.snapHz) { Party._t.es = now; partyHostSendSnapshot(); }
  if (!Party.host) {
    if (Object.keys(Party._dmgQ).length && now - Party._dmgT >= 90) partyFlushDamage();
  }
  const k = 1 - Math.exp(-14 * dt);
  for (const m of Party.members) {
    if (!m || m.isMe) continue;
    m.rx = lerp(m.rx, m.x, k); m.ry = lerp(m.ry, m.y, k);
    if (m.atk) { m.atk.t += dt; if (m.atk.t >= m.atk.dur) m.atk = null; }   // v2.5.2 원격 공격 모션 타이머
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
    if (e.boss) f |= 1; if (e.miniboss) f |= 2; if (e.elite) f |= 4; if (e.cursed) f |= 8; if (e.p2) f |= 16; if (e.atkAnim > 0) f |= 32; if (e.moving) f |= 64;
    es.push([e.uid, e.type, Math.round(e.x), Math.round(e.y), Math.round(e.hp), e.maxHp, f, Math.round(e.r), Math.round((e.atkAnim || 0) * 100) / 100, e.name || '', Math.round((e.atkDur || 0) * 100) / 100]);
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
    dmg: def.dmg, spd: def.spd, atkCd: 1, atkAnim: s[8] || 0, atkDur: s[10] || 0, atkHold: 0, atkHoldDur: 0, face: 1, seed: (s[0] % 9) + 0.5, moving: !!(f & 64), walkT: 0,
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
    const f = s[6] | 0; e.elite = !!(f & 4) || e.elite; e.cursed = !!(f & 8) || e.cursed;
    /* v2.6.0 모션 동기화 — 이동 여부(비트 64) + 공격 선딜 전체 시간(호스트 atkDur).
       게스트는 atkAnim 을 로컬에서도 감소시키며(partyGuestUpdateEnemies) 스냅샷으로 시계를 맞춘다.
       선딜 시간(atkDur)이 바뀐 스냅샷 = 새 공격 → 회수 홀드 초기화 후 다시 0→7 재생 */
    e.moving = !!(f & 64);
    const _na = s[8] || 0, _nd = s[10] || 0;
    if (_na > 0) {
      if ((e.atkAnim || 0) <= 0 || Math.abs((e.atkDur || 0) - _nd) > 0.03) { e.atkDur = _nd || _na; e.atkHold = 0; e.atkHoldDur = 0; e.atkAnim = _na; }
      else if (_na > e.atkAnim) e.atkAnim = _na;
    } else { e.atkAnim = 0; }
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
    /* v2.6.0 게스트 공격 모션 — 8Hz 스냅샷 사이에도 선딜(atkAnim)을 로컬에서 부드럽게 감소시켜 프레임이 고르게 흐른다 */
    if (e.atkAnim > 0) e.atkAnim = Math.max(0, e.atkAnim - dt);
    if (e.tx != null) {
      const k = 1 - Math.exp(-12 * dt);
      const nx = e.x + (e.tx - e.x) * k, ny = e.y + (e.ty - e.y) * k;
      e.face = (e.tx >= e.x) ? 1 : -1;
      /* v2.6.0 걷기 모션 — 스냅샷 사이 실제 위치가 움직이고 있으면 이동 중으로 표시(구버전 호스트 플래그 없음 대비) */
      if (Math.hypot(e.tx - e.x, e.ty - e.y) > 1.2) e.moving = true;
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
  player.hp = 0; player.down = true; player.downT = 0; player.downCause = cause || '어둠';
  player.invuln = 0; player.rollT = 0; player.swingT = 0; player.atkAnim = null; player.moving = false; player.reviveT = 0;
  addText(player.x, player.y - 86, '빈사!', '#ff8a80', true);
  toast('빈사 상태 — 시간 제한 없이 쓰러진 채 대기한다. 아군이 다가와 E(상호작용)로 부활, 방을 클리어하면 다음 방에서 HP 30%로 자동 소생', 'violet');
  sfx('madness'); updateHud(); updatePartyHud(true);
  partySend('st', [0, player.maxHp, 1, 0]);
}
/* v2.5.2 — 파티 빈사(전투불능) 시간 제한 제거: 타이머 만료 사망·파티 이탈 없음.
   쓰러진 채 방이 끝날 때까지 대기 → 아군 E 부활(HP 30%) 또는 방 클리어 후 다음 방 진입 시 자동 소생(HP 30%). 전원 빈사일 때만 전멸. */
function partyDownTick(dt) { /* 무제한 대기 — 판정 없음 */ }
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
/* ---------------- v2.5.2 원격 공격 모션·검기·탄환 / Q 스킬 시각 이펙트 ---------------- */
function partyOnAttack(w, aim, opts) {
  if (!isPartyRun() || Party.status !== 'run' || !w) return;
  /* v2.6.5 — 성벽의 장궁 차지 정도(charge 0..1)를 7번째 원소로 함께 전송(다른 무기는 생략) */
  const _ch = (opts && opts.charge) ? +(+opts.charge).toFixed(3) : 0;
  partySend('atk', _ch > 0 ? [w.type, w.rarity | 0, w.curse || '', +(+aim).toFixed(2), (opts && opts.dir) || 1, (opts && opts.crit) ? 1 : 0, _ch] : [w.type, w.rarity | 0, w.curse || '', +(+aim).toFixed(2), (opts && opts.dir) || 1, (opts && opts.crit) ? 1 : 0]);
}
function partyOnSkill(cls, aim) {
  if (!isPartyRun() || Party.status !== 'run') return;
  partySend('skl', [cls, +(+aim).toFixed(2), Math.round(player.x), Math.round(player.y)]);
}
/* 원격 파티원의 공격 — 몸통 공격 시트/무기 휘두름 모션 + 검기 궤적/총구·시각 투사체(noHit) 재생 */
function partyRemoteAttack(m, d) {
  const wt = d[0], def = (typeof WTYPES !== 'undefined') ? WTYPES[wt] : null; if (!def) return;
  const rarity = d[1] | 0, curse = d[2] || null, aim = +d[3] || 0, dir = d[4] || 1, crit = !!d[5];
  const chargeK = clamp(+d[6] || 0, 0, 1);   // v2.6.5 성벽의 장궁 차지 정도
  const w = mkWeapon(wt, rarity, curse), W = wStats(w);
  const fam = (typeof weaponFamily === 'function') ? weaponFamily(wt) : 'heavy';
  const FM = (typeof familyMotion === 'function' && familyMotion(fam)) || { durMul: 1, minDur: 0.34, maxDur: 0.48 };
  m.aim = aim;
  /* v2.5.4 — 공격 이벤트에 실린 무기(type·등급·저주)로 원격 파티원 무기를 즉시 동기화(0.5초 주기 st 를 기다리지 않고 공격 순간 화면의 무기와 일치) */
  m.wt = wt; m.wr = rarity; m.wc = curse;
  m.atk = { t: 0, dur: clamp(W.cd * 0.95 * (FM.durMul || 1), FM.minDur || 0.34, FM.maxDur || 0.48), wtype: wt, fam: fam, dir: dir, arc: W.arc || 0 };
  partyRemoteAttackFx(m, w, aim, dir, crit, chargeK);
  if (m.hp == null) m.hp = 0;
}
/* 시각 전용 투사체 — 이동·수명·벽 충돌만 처리하고 적중/피해 판정은 없다(noHit) */
function partyShootVis(ox, oy, ang, spd, type, range, w, col, extra) {
  const sh = (typeof PROJ_SHAPE !== 'undefined') ? PROJ_SHAPE[type] : null;
  const tipLen = sh ? (sh.k === 'box' ? sh.fwd : sh.r) : 7;
  const life = Math.max(0.01, range - tipLen) / Math.max(1, spd);
  const rr = sh ? (sh.k === 'circle' ? sh.r : (sh.fwd + sh.back) / 2) : 7;
  projectiles.push(Object.assign({ uid: ++uid, x: ox, y: oy, ox: ox, oy: oy, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, ang: ang, r: rr, range: range, dmg: 0, team: 'p', type: type, life: life, maxLife: life, pierce: 1, crit: false, kb: 0, kbA: ang, col: col || '#ffe0a0', homing: 0, bounce: 0, pull: 0, rarity: w.rarity, curse: w.curse || null, spin: 0, hitIds: [], seed: rand(0, 9), cardEffect: null, grow: 0, maxR: 0, leech: 0, chain: 0, noHit: true, remote: true }, extra || {}));
}
function partyRemoteAttackFx(m, w, aim, dir, crit, chargeK) {
  const wt = w.type, fxDef = (typeof WEAPON_FX !== 'undefined' && WEAPON_FX[wt]) || {};
  const R = (typeof RARITY !== 'undefined' && RARITY[w.rarity]) || { col: '#d9c2ff', col2: '#5a3a8a' };
  const col = fxDef.col || R.col, W = wStats(w);
  const pc = { x: m.rx + Math.cos(aim) * 4, y: m.ry - 28 + Math.sin(aim) * 4 };
  /* v2.6.5 성벽의 장궁 원격 시각 동기화 — 차지 정도(chargeK)만큼 빨라지고 길어지는 강철 화살 + 풀차지 금빛 고리 */
  if (wt === 'wall_longbow') {
    const C = (typeof WALL_LONGBOW_CFG !== 'undefined') ? WALL_LONGBOW_CFG : { dmgMul: 2.1, spdMul: 1.5, rangeMul: 1.35, pierceFullK: 0.92 };
    const ck = clamp(chargeK || 0, 0, 1);
    const spd = (W.pspd || 1080) * (1 + (C.spdMul - 1) * ck), range = (W.range || 470) * (1 + (C.rangeMul - 1) * ck);
    const bx = pc.x + Math.cos(aim) * 18, by = pc.y + Math.sin(aim) * 18;
    partyShootVis(bx, by, aim, spd, 'wall_longbow', range, w, col, { chargeK: ck });
    fx.push(muzzleFx('bow', bx, by, aim, { chargeK: ck, remote: true }));
    sparks(bx, by, 2 + Math.round(ck * 4), ck >= 0.5 ? '#ffd27a' : '#d6dae0', aim, 0.5 + ck * 0.5, 0.9);
    if (ck >= C.pierceFullK) fx.push({ type: 'ring', x: bx, y: by, t: 0, dur: 0.26, r0: 8, r1: 46, col: '#ffd27a', remote: true });
    return;
  }
  const isArc = ['greatsword', 'cleaver', 'twin_daggers', 'mace', 'axe', 'rapier', 'whip', 'halberd', 'chainsaw', 'gauntlet', 'jester_scythe', 'parry_katana', 'brazier_flail', 'meteor_hammer', 'kusarigama', 'giant_shears', 'spiral_lance', 'double_halberd', 'ruin_maul', 'wind_claws', 'blood_tower_shield', 'avarice_scales', 'oath_steel_sword', 'cross_peen_hammer', 'cathedral_clock_hand'].indexOf(wt) >= 0;
  if (isArc) {
    const style = fxDef.style || 'greatsword';
    const slashDur = (wt === 'twin_daggers' || wt === 'rapier' || wt === 'cathedral_clock_hand') ? 0.17 : (wt === 'chainsaw' ? 0.11 : (wt === 'gauntlet' ? 0.13 : (wt === 'jester_scythe' || wt === 'parry_katana' || wt === 'brazier_flail' ? 0.30 : (wt === 'meteor_hammer' ? 0.28 : (wt === 'kusarigama' ? 0.20 : (wt === 'giant_shears' || wt === 'double_halberd' ? 0.28 : (wt === 'spiral_lance' ? 0.22 : (wt === 'oath_steel_sword' ? 0.22 : 0.25))))))));
    fx.push({ type: 'slash', style: style, x: pc.x, y: pc.y, aim: aim, range: W.range, arc: W.arc, t: 0, dur: slashDur, col: col, col2: R.col2, r: w.rarity, wtype: wt, heavy: W.dmg >= 20, crit: !!crit, dir: dir || 1, swingDur: 0.16, remote: true });
    /* v2.6.4 신규 무기 원격 시각 동기화 — 달궈진 쐐기 망치 붉은 불티·쇳가루 비산 · 성당 대분침 황동 스파크 */
    if (wt === 'cross_peen_hammer') { const ex = pc.x + Math.cos(aim) * W.range * 0.72, ey = pc.y + Math.sin(aim) * W.range * 0.72; embers(ex, ey, 5, '#ff8a2e', 22); sparks(ex, ey, 4, '#ffcf6e', aim, 1.0, 1.0); }
    if (wt === 'cathedral_clock_hand') { const ex = pc.x + Math.cos(aim) * W.range * 0.84, ey = pc.y + Math.sin(aim) * W.range * 0.84; sparks(ex, ey, 3, '#f0d68a', aim, 0.7, 0.8); }
    /* v2.5.3 철제 유성추 사슬 궤적 · 눈알 룬 사슬낫 2단 사슬 연장 궤적 */
    if (wt === 'meteor_hammer') fx.push({ type: 'ring', x: pc.x + Math.cos(aim) * W.range * 0.72, y: pc.y + Math.sin(aim) * W.range * 0.72, t: 0.04, dur: 0.26, r0: 8, r1: 44, col: '#d9a45c', flat: 1, remote: true });
    if (wt === 'kusarigama' && W.chainStage) fx.push({ type: 'slash', style: 'whip', x: pc.x, y: pc.y, aim: aim, range: W.range * 1.28, arc: 0.55, t: -0.10, dur: 0.22, col: '#ff5a5a', col2: '#7a1018', r: 2, wtype: 'kusarigama', dir: -(dir || 1), swingDur: 0.12, remote: true });
    /* v2.5.4 고딕 대가위 — 1회 X자 싹둑(교차 호) + 중앙 진홍 X자 섬광 (시각 전용) */
    if (wt === 'giant_shears') {
      fx.push({ type: 'slash', style: 'shears', x: pc.x, y: pc.y, aim: aim, range: W.range, arc: +(W.arc * 0.58).toFixed(3), t: -0.025, dur: slashDur * 0.92, col: '#ff8a92', col2: R.col2, r: w.rarity, wtype: 'giant_shears', heavy: true, crit: !!crit, dir: -(dir || 1), swingDur: 0.16, remote: true });
      const sx = pc.x + Math.cos(aim) * W.range * 0.6, sy = pc.y + Math.sin(aim) * W.range * 0.6;
      fx.push({ type: 'slash', style: 'katana', x: sx, y: sy, aim: aim + Math.PI * 0.25, range: 40, arc: 0.5, t: 0, dur: 0.24, col: '#ff2a3a', col2: '#5a0a14', r: 3, wtype: 'giant_shears', heavy: true, dir: 1, swingDur: 0.12, remote: true });
      fx.push({ type: 'slash', style: 'katana', x: sx, y: sy, aim: aim - Math.PI * 0.25, range: 40, arc: 0.5, t: -0.03, dur: 0.24, col: '#ffd0d6', col2: '#7a1018', r: 3, wtype: 'giant_shears', heavy: true, dir: -1, swingDur: 0.12, remote: true });
      fx.push({ type: 'ring', x: sx, y: sy, t: 0, dur: 0.24, r0: 5, r1: 36, col: '#ff2a3a', flat: 1, remote: true });
      sparks(sx, sy, 6, '#ff6a7a', aim, 1.0, 0.95);
    }
    /* v2.5.6 나선 랜스 — 송곳 나선 교차 호 + 소닉 충격파 고리 2겹 · 쌍월 방천화극 — 반대 역베기 보조 호 */
    if (wt === 'spiral_lance') {
      fx.push({ type: 'slash', style: 'lance', x: pc.x, y: pc.y, aim: aim, range: +(W.range * 0.92).toFixed(1), arc: +(W.arc * 0.62).toFixed(3), t: -0.03, dur: slashDur * 0.86, col: '#ffd0d6', col2: '#7a1018', r: w.rarity, wtype: 'spiral_lance', heavy: false, crit: !!crit, dir: -(dir || 1), swingDur: 0.16, remote: true });
      for (let k = 0; k < 2; k++) fx.push({ type: 'ring', x: pc.x + Math.cos(aim) * W.range * (0.46 + k * 0.24), y: pc.y + Math.sin(aim) * W.range * (0.46 + k * 0.24), t: -k * 0.03, dur: 0.26, r0: 10, r1: 46 - k * 6, col: '#ff5a6a', flat: 1, remote: true });
    }
    if (wt === 'double_halberd') {
      fx.push({ type: 'slash', style: 'moonhalberd', x: pc.x, y: pc.y, aim: aim, range: +(W.range * 0.9).toFixed(1), arc: +(W.arc * 0.9).toFixed(3), t: -0.03, dur: slashDur * 0.9, col: '#ff5a3a', col2: '#5a0a14', r: w.rarity, wtype: 'double_halberd', heavy: true, crit: !!crit, dir: -(dir || 1), swingDur: 0.16, remote: true });
    }
    return;
  }
  if (wt === 'flamer') { fx.push({ type: 'flamecone', x: pc.x, y: pc.y, aim: aim, range: W.range, arc: W.arc, t: 0, dur: 0.24, col: '#ff8a3a', seed: (uid * 13) % 100, remote: true }); return; }
  const barrelMap = { revolver: 22, musket: 34, crossbow: 24, harpoon: 12, throwing_axes: 10, bone_staff: 24, grimoire: 18, tarot: 18, horn_cannon: 28, kaleidoscope: 18, leech_hive: 16, gatling: 30, shotgun: 26, chakram: 14, bone_boomerang: 12, halo_wheel: 26 };
  const barrel = barrelMap[wt] || 20;
  if (wt === 'shotgun') {
    const n = W.pellets || 6, ox = pc.x + Math.cos(aim) * barrel, oy = pc.y + Math.sin(aim) * barrel;
    for (let i = 0; i < n; i++) { const a = aim + (i - (n - 1) / 2) * ((W.spread || 0.42) / n) + rand(-.03, .03); partyShootVis(ox, oy, a, (W.pspd || 900) * rand(.9, 1.08), 'pellet', W.range, w, col); }
    fx.push(muzzleFx('shotgun', ox, oy, aim));
    return;
  }
  const mk = (a, extra) => partyShootVis(pc.x + Math.cos(a) * barrel, pc.y + Math.sin(a) * barrel, a, W.pspd || 700, wt, W.range, w, col, Object.assign({ homing: W.homing || 0, bounce: W.bounce || 0, grow: W.grow ? 54 : 0, maxR: W.grow ? 56 : 0, chain: W.chain || 0, cardEffect: null }, extra || {}));
  if (wt === 'grimoire') { for (let i = 0; i < (W.bolts || 3); i++) mk(aim + (i - 1) * (W.spread || 0.3)); fx.push(muzzleFx('grimoire', pc.x + Math.cos(aim) * barrel, pc.y + Math.sin(aim) * barrel, aim)); }
  else if (wt === 'tarot') { const ta = aim + rand(-.06, .06); mk(ta); fx.push(muzzleFx('tarot', pc.x + Math.cos(ta) * barrel, pc.y + Math.sin(ta) * barrel, ta)); }
  else if (wt === 'bone_staff') { mk(aim); fx.push(muzzleFx('bone', pc.x + Math.cos(aim) * barrel, pc.y + Math.sin(aim) * barrel, aim)); }
  else if (wt === 'musket' || wt === 'crossbow' || wt === 'revolver' || wt === 'gatling') { const a = aim + rand(-.02, .02); mk(a); fx.push(muzzleFx(wt, pc.x + Math.cos(a) * barrel, pc.y + Math.sin(a) * barrel, a)); }
  else if (wt === 'horn_cannon') { mk(aim); const bx = pc.x + Math.cos(aim) * barrel, by = pc.y + Math.sin(aim) * barrel; fx.push(muzzleFx('horn', bx, by, aim)); fx.push({ type: 'ring', x: bx, y: by, t: 0, dur: 0.32, r0: 8, r1: 52, col: '#ff3a5a', remote: true }); }
  else if (wt === 'kaleidoscope') { mk(aim + rand(-.012, .012)); fx.push(muzzleFx('kaleido', pc.x + Math.cos(aim) * barrel, pc.y + Math.sin(aim) * barrel, aim)); }
  else if (wt === 'leech_hive') { mk(aim + rand(-.025, .025)); fx.push(muzzleFx('leech', pc.x + Math.cos(aim) * barrel, pc.y + Math.sin(aim) * barrel, aim)); }
  else if (wt === 'chakram') {
    /* v2.5.3 혈월 차크람 — 관통 후 회수되는 부메랑 궤적 (시각 전용 noHit · boom 상태로 회수까지 재생) */
    const a = aim, spd = W.pspd || 760, outT = Math.max(0.01, (W.range || 260) - 17) / spd;
    mk(a, { boom: 1, boomPhase: 'out', spinBack: W.spinBack || 0, curve: 0, curDir: dir || 1, trav: 0, rspd: spd * 1.12, aim0: a, qMoon: 0, qChild: 0, life: outT * 2 + (W.spinBack || 0) + 0.6, maxLife: outT * 2 + (W.spinBack || 0) + 0.6 });
    fx.push(muzzleFx('chakram', pc.x + Math.cos(a) * barrel, pc.y + Math.sin(a) * barrel, a)); sparks(pc.x + Math.cos(a) * barrel, pc.y + Math.sin(a) * barrel, 5, '#ff5a5a', a, 0.8, 1.0);
  }
  else if (wt === 'bone_boomerang') {
    /* v2.5.3 뼈톱 부메랑 — 곡선 궤적으로 날아가 돌아오는 부메랑 (시각 전용) */
    const a = aim, spd = W.pspd || 780, outT = Math.max(0.01, (W.range || 230) - 17) / spd;
    mk(a, { boom: 1, boomPhase: 'out', spinBack: W.spinBack || 0, curve: W.curve ? 1 : 0, curDir: dir || 1, trav: 0, rspd: spd * 1.12, aim0: a, qMoon: 0, qChild: 0, life: outT * 2 + (W.spinBack || 0) + 0.6, maxLife: outT * 2 + (W.spinBack || 0) + 0.6 });
    fx.push(muzzleFx('boomerang', pc.x + Math.cos(a) * barrel, pc.y + Math.sin(a) * barrel, a));
  }
  else if (wt === 'halo_wheel') { const a = aim + rand(-.015, .015); mk(a); const bx = pc.x + Math.cos(a) * barrel, by = pc.y + Math.sin(a) * barrel; fx.push(muzzleFx('halo', bx, by, a)); fx.push({ type: 'ring', x: bx, y: by, t: 0, dur: 0.3, r0: 6, r1: 34, col: '#ffe08a', flat: 1, remote: true }); }
  else { mk(aim + rand(-.02, .02)); }
}
/* 원격 파티원의 Q 스킬 — 해당 직업의 고유 시각 이펙트만 재생 (피해·장판·상태이상 없음) */
function partyRemoteSkillFx(cls, mx, my, aim) {
  const pc = { x: mx, y: my - 28 };
  const cs = Math.cos(aim), sn = Math.sin(aim);
  const push = (o) => fx.push(Object.assign({ remote: true }, o));
  switch (cls) {
    case 'exec': { const R = 150, tx = pc.x + cs * 84, ty = pc.y + sn * 84, cl = { clipX: tx, clipY: ty, clipR: R };
      push(Object.assign({ type: 'execSlam', x: tx, y: ty, ang: aim, t: 0, dur: 0.6 }, cl));
      push(Object.assign({ type: 'slash', style: 'greatsword', x: pc.x, y: pc.y, aim: aim, range: R, arc: 2.05, t: 0, dur: 0.38, col: '#ff6a5a', col2: '#7a1018', r: 3, wtype: 'exec_axe', heavy: true }, cl));
      push(Object.assign({ type: 'crack', x: tx, y: ty, r: 112, t: 0, dur: 0.9, col: '#ff3a2a', seed: (uid * 37) % 1000 }, cl));
      push(Object.assign({ type: 'shockwave', x: tx, y: ty, r0: 22, r1: R, t: 0, dur: 0.46, col: '#ff4a3a' }, cl));
      push(Object.assign({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.42, r: R, col: '#ff5a4a' }, cl));
      dustPuff(tx, ty, 6, { power: 1.1, size: 13 }); smokePuff(tx, ty, 5, '#3a3034', 16); bloodBurst(tx, ty, 20, null, '#c2282f', 1.45); sparks(tx, ty, 10, '#ffb14a', null, 1.6, 1.1); break; }
    case 'powder': { for (let i = -1; i <= 1; i++) { const a = aim + i * 0.55, tx = pc.x + Math.cos(a) * 80, ty = pc.y + Math.sin(a) * 80; push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.4, r0: 6, r1: 26, col: '#ffb14a' }); smokePuff(tx, ty - 4, 2, '#5a4a3a', 8); } break; }
    case 'flag': { const R = 135; push({ type: 'thornring', x: pc.x, y: pc.y, t: 0, dur: 0.5, r0: 22, r1: R, col: '#ff6a6a', clipX: pc.x, clipY: pc.y, clipR: R }); push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.36, r0: 20, r1: R, col: '#ff6a6a', clipX: pc.x, clipY: pc.y, clipR: R }); bloodBurst(mx, my - 36, 8, -Math.PI / 2, '#c2282f', 0.8); break; }
    case 'plague': { const R = 118, tx = pc.x + cs * 90, ty = pc.y + sn * 90; push({ type: 'flask', x: pc.x, y: pc.y, x2: tx, y2: ty, t: 0, dur: 0.42, col: '#9be27a' }); push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.6, r0: 10, r1: R, col: '#9be27a' }); smokePuff(tx, ty - 6, 10, '#5a8a3a', 22); break; }
    case 'abyss': { const R = 165, tx = pc.x + cs * 70, ty = pc.y + sn * 70; push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 3.0, col: '#b48bff' }); push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.55, r0: 20, r1: R, col: '#b48bff' }); push({ type: 'q_void_tentacles', x: tx, y: ty, t: 0, dur: 3.0, r: R }); smokePuff(tx, ty - 4, 6, '#4a2a7a', 20); break; }
    case 'grave': { const R = 90; push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.45, r0: 14, r1: R, col: '#c9c9c9' }); sparks(pc.x, pc.y, 6, '#ffe08a', aim, 0.9, 1.1); for (let i = 0; i < 8; i++) smokePuff(mx + cs * i * 12, my - 12 + sn * i * 12, 1, '#3a3a42', 16); break; }
    case 'wraith': { for (let i = 0; i < 6; i++) { const a = aim + (i - 2.5) * 0.13, bx = pc.x + Math.cos(a) * 24, by = pc.y + Math.sin(a) * 24; partyShootVis(bx, by, a, 1000, 'revolver', 600, { rarity: 1, curse: null }, '#bfe0ff', { pierce: 2 }); push(Object.assign(muzzleFx('revolver', bx, by, a), { col: '#bfe0ff', big: i === 2, t: -i * 0.012, dur: 0.14 })); } smokePuff(pc.x + cs * 34, pc.y + sn * 34, 4, '#4a4c5a', 10); break; }
    case 'inq': { const R = 110, tx = pc.x + cs * 80, ty = pc.y + sn * 80; push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 1.1, col: '#ffe08a', holy: true }); push({ type: 'pillar', x: tx, y: ty, t: 0, dur: 0.75, w: 92, col: '#ffe08a' }); embers(tx, ty, 16, '#ffcf5a', 46); sparks(tx, ty, 10, '#fff2b8', -Math.PI / 2, 1.1, 1.4); break; }
    case 'iron': { const R = 190, ARC = 1.4; push({ type: 'slash', style: 'halberd', x: pc.x, y: pc.y, aim: aim, range: R, arc: ARC, t: 0, dur: 0.34, col: '#d6dae0', col2: '#5a5f68', r: 2, wtype: 'shield', heavy: true, after: 2 }); push({ type: 'shockwave', x: pc.x + cs * 60, y: pc.y + sn * 60, r0: 16, r1: 120, t: 0, dur: 0.4, col: '#d6dae0', dir: aim, clipSec: { x: pc.x, y: pc.y, aim: aim, range: R, arc: ARC } }); for (let i = 0; i < 6; i++) smokePuff(mx + cs * i * 14, my - 8 + sn * i * 14, 1, '#4a4448', 14); sparks(pc.x + cs * 40, pc.y + sn * 40, 8, '#d6dae0', aim, 0.8, 1.2); break; }
    case 'fortune': { for (let i = -1; i <= 1; i++) { const a = aim + i * 0.35, bx = pc.x + Math.cos(a) * 18, by = pc.y + Math.sin(a) * 18; partyShootVis(bx, by, a, 660, 'tarot', 1056, { rarity: 2, curse: null }, '#ff8ac0', { homing: 3.6 }); push(Object.assign(muzzleFx('tarot', bx, by, a, { t: -i * 0.02, dur: 0.16 }))); } break; }
    case 'hound': { for (let i = 0; i < 2; i++) { const hx = mx + (i ? 30 : -30), hy = my + 10; push({ type: 'rune', x: hx, y: hy, r: 44, t: 0, dur: 1.0, col: '#ff4a3a', small: true }); bloodBurst(hx, hy - 12, 7, -Math.PI / 2, '#c2282f', 0.9); } smokePuff(mx, my, 5, '#4a1a1e', 18); break; }
    case 'bank': { for (let i = 0; i < 7; i++) { const a = aim + (i - 3) * 0.14 + rand(-.04, .04), bx = pc.x + Math.cos(a) * 24, by = pc.y + Math.sin(a) * 24; partyShootVis(bx, by, a, 850, 'coin', 850 * 0.62, { rarity: 0, curse: null }, '#ffd76b', { pierce: 2 }); } push(Object.assign(muzzleFx('revolver', pc.x + cs * 24, pc.y + sn * 24, aim, { col: '#ffd76b', big: true, dur: 0.16 }))); sparks(pc.x + cs * 30, pc.y + sn * 30, 8, '#ffe6a8', aim, 0.6, 1.2); break; }
    case 'tormentor': { const R = 162; push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.52, r0: 20, r1: R, col: '#ffb44a', flat: 1 }); push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.46, r0: 16, r1: R, col: '#ffcf6e', flat: 1 }); sparks(pc.x, pc.y, 16, '#ffb44a', null, 1.8, 1.25); smokePuff(pc.x, pc.y, 9, '#4a4038', 20); embers(pc.x, pc.y, 14, '#ff9a2e', 44); break; }
    case 'violinist': { const R = 176; push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.72, r0: 24, r1: R + 18, col: '#c2282f', flat: 1 }); for (let i = 0; i < 3; i++) push({ type: 'ring', x: pc.x, y: pc.y, t: -i * 0.09, dur: 0.52, r0: 14, r1: R * (0.72 + 0.14 * i), col: i === 1 ? '#ff8ac0' : '#ff5a7a' }); sparks(pc.x, pc.y, 14, '#ff8ac0', null, 1.6, 1.1); break; }
    case 'mirror_witch': { push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.55, r0: 14, r1: 100, col: '#9fd6e8' }); sparks(mx, my - 28, 16, '#bfeaff', null, 1.6, 1.15); break; }
    case 'leech_host': { push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.6, r0: 16, r1: 170, col: '#ff4a5a', flat: 1 }); bloodBurst(mx, my - 30, 16, null, '#c2282f', 1.15); smokePuff(mx, my, 7, '#4a1a1e', 20); break; }
    /* ===== v2.5.3 신규 5직업 Q 시각 이펙트 ===== */
    case 'bloodmoon': {
      /* 혈월 분열 난무 — 거대 차크람 → 5갈래 분열 비행(바운스·회수는 시각 투사체 boom 궤적으로 재생) */
      const bx = pc.x + cs * 20, by = pc.y + sn * 20, spd = 820;
      push({ type: 'slash', style: 'greatsword', x: pc.x, y: pc.y, aim: aim, range: 76, arc: 1.1, t: 0, dur: 0.22, col: '#ff2a3a', col2: '#5a0a14', r: 3, wtype: 'chakram', heavy: true, dir: 1, swingDur: 0.14 });
      push({ type: 'ring', x: bx, y: by, t: 0, dur: 0.24, r0: 6, r1: 40, col: '#ff3a4a' });
      for (let k = 0; k < 5; k++) {
        const a = aim + (k - 2) * 0.26, cx = bx + cs * 46 + Math.cos(a) * 12, cy = by + sn * 46 + Math.sin(a) * 12;
        partyShootVis(cx, cy, a, 840, 'chakram', 470, { rarity: 3, curse: null }, '#ff4a5a', { r: 18, boom: 1, boomPhase: 'out', spinBack: 0, curve: 0, curDir: 1, trav: 0, rspd: 860, aim0: a, qMoon: 0, qChild: 0, life: 2.6, maxLife: 2.6 });
      }
      push({ type: 'ring', x: bx + cs * 46, y: by + sn * 46, t: -0.14, dur: 0.28, r0: 8, r1: 56, col: '#ff3a4a' });
      sparks(bx, by, 8, '#ff6a6a', aim, 1.0, 1.1);
      break;
    }
    case 'ash_keeper': {
      /* 꺼지지 않는 업화 — 등불 기둥 + 불꽃 고리 파동 */
      const R = 158, tx = pc.x + cs * 60, ty = pc.y + sn * 60 + 6;
      push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.52, r0: 18, r1: R, col: '#ffcf6e', flat: 1 });
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.55, r0: 16, r1: R, col: '#ffb14a', flat: 1 });
      push({ type: 'pillar', x: tx, y: ty, t: 0, dur: 0.72, w: 46, col: '#ffb14a' });
      push({ type: 'ring', x: tx, y: ty, t: -0.09, dur: 0.6, r0: 20, r1: R * 0.72, col: '#ff7a3a', flat: 1 });
      push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 1.0, col: '#ffb14a' });
      embers(tx, ty, 22, '#ffb14a', 52); sparks(tx, ty, 12, '#fff2b8', -Math.PI / 2, 1.2, 1.3);
      break;
    }
    case 'chain_warden': {
      /* 사슬 지옥 회오리 — 360° 철구 회오리 + 내려찍기 고리 */
      const R = 190, RS = 150;
      push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.6, r0: 24, r1: R, col: '#d9a45c', flat: 1 });
      push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.5, r0: 20, r1: R, col: '#ffcf6e', flat: 1 });
      push({ type: 'slash', style: 'greatsword', x: pc.x, y: pc.y, aim: aim, range: RS, arc: 6.28, t: -0.2, dur: 0.36, col: '#e6b46a', col2: '#6a4210', r: 3, wtype: 'meteor_hammer', heavy: true, dir: 1, swingDur: 0.2 });
      push({ type: 'ring', x: pc.x, y: pc.y, t: -0.2, dur: 0.42, r0: 30, r1: RS, col: '#ffb14a', flat: 1 });
      sparks(pc.x, pc.y, 18, '#ffcf6e', null, 1.8, 1.3); dustPuff(pc.x, pc.y + 4, 6, { power: 1.2, size: 12 });
      break;
    }
    case 'bone_collector': {
      /* 해골 뼈무덤 — 뼈가시 덫 장판 + 영혼불 폭발 3연발 */
      const R = 118, tx = pc.x + cs * 84, ty = pc.y + sn * 84 + 8;
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.5, r0: 12, r1: R, col: '#e6dcc2', flat: 1 });
      push({ type: 'crack', x: tx, y: ty, r: Math.round(R * 0.9), t: 0, dur: 0.8, col: '#e6dcc2', seed: (uid * 31) % 1000 });
      dustPuff(tx, ty, 6, { power: 1.0, size: 11 });
      for (let k = 0; k < 3; k++) {
        const a = aim + (k - 1) * 0.6, sx = mx + Math.cos(a) * 34, sy = my + 12 + Math.sin(a) * 16;
        push({ type: 'ring', x: sx, y: sy - 14, t: 0, dur: 0.4, r0: 6, r1: 30, col: '#9be27a' });
        push({ type: 'explosion', x: sx + cs * 40 * (k + 1) * 0.5, y: sy - 12, t: -0.35 - k * 0.12, dur: 0.32, r: 74, col: '#9be27a' });
        push({ type: 'ring', x: sx + cs * 40 * (k + 1) * 0.5, y: sy - 12, t: -0.35 - k * 0.12, dur: 0.34, r0: 10, r1: 74, col: '#9be27a', flat: 1 });
        sparks(sx + cs * 40 * (k + 1) * 0.5, sy - 14, 8, '#c8ff9a', null, 1.2, 1.0);
      }
      break;
    }
    case 'thorn_chainer': {
      /* 혈사슬 오망진 — 핏빛 오망성 룬 + X자 교차 절단 4방향 슬래시 */
      const R = 172, tx = pc.x + cs * 96, ty = pc.y + sn * 92 + 4;
      push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 1.0, col: '#ff2a3a' });
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.5, r0: 22, r1: R, col: '#ff3a4a', flat: 1 });
      for (let k = 0; k < 4; k++) {
        const a = [Math.PI * 0.25, Math.PI * 0.75, -Math.PI * 0.25, -Math.PI * 0.75][k];
        push({ type: 'slash', style: 'katana', x: tx, y: ty, aim: a, range: R, arc: 0.46, t: -k * 0.06, dur: 0.34, col: '#ff2a3a', col2: '#5a0a14', r: 3, wtype: 'kusarigama', heavy: true, dir: k % 2 ? -1 : 1, swingDur: 0.16 });
      }
      bloodBurst(tx, ty, 18, null, '#c2282f', 1.4); sparks(tx, ty, 12, '#ff5a6a', null, 1.6, 1.2);
      break;
    }
    /* ===== v2.5.4 신규 23번째 직업 Q 시각 이펙트 ===== */
    case 'cursed_tailor': {
      /* 싹둑 난도질 — 전방 부채꼴 4연속 청·홍 가위질(r124·1.35rad · 0.10초 간격) + 붉은 실 꿰매기 + 마지막 4타 중앙 백금-진홍 X자 일섬 폭발 */
      const R = 124, ARC = 1.35;
      for (let k = 0; k < 4; k++) {
        const col = k % 2 ? '#ff3a4a' : '#8fe6ff', col2 = k % 2 ? '#5a0a14' : '#123a5a', dir = k % 2 ? -1 : 1, last = k === 3;
        const qStyle = k % 2 ? 'shears_blood' : 'shears_ice';
        push({ type: 'slash', style: qStyle, x: pc.x, y: pc.y, aim: aim, range: R, arc: ARC, t: -k * 0.10, dur: last ? 0.30 : 0.20, col: col, col2: col2, r: 3, wtype: 'giant_shears', heavy: true, dir: dir, swingDur: last ? 0.16 : 0.08 });
        push({ type: 'slash', style: qStyle, x: pc.x, y: pc.y, aim: aim, range: R, arc: +(ARC * 0.56).toFixed(3), t: -k * 0.10 - 0.02, dur: last ? 0.28 : 0.18, col: k % 2 ? '#ffd0d6' : '#e6f6ff', col2: col2, r: 3, wtype: 'giant_shears', heavy: true, dir: -dir, swingDur: last ? 0.14 : 0.07 });
      }
      const strands = [aim - 0.42, aim, aim + 0.42].map(a => ({ x: pc.x + Math.cos(a) * R * (a === aim ? 1.0 : 0.86), y: pc.y + Math.sin(a) * R * (a === aim ? 1.0 : 0.86) - 8 }));
      push({ type: 'thread', x: pc.x, y: pc.y, strands: strands, t: -0.06, dur: 0.5, col: '#ff2a3a' });
      const ex = pc.x + cs * R * 0.62, ey = pc.y + sn * R * 0.62 + 4;
      push({ type: 'slash', style: 'shears', x: ex, y: ey, aim: aim + Math.PI * 0.25, range: 86, arc: 0.62, t: -0.30, dur: 0.42, col: '#fff2e8', col2: '#ff8a8a', r: 3, wtype: 'giant_shears', heavy: true, dir: 1, swingDur: 0.2 });
      push({ type: 'slash', style: 'katana', x: ex, y: ey, aim: aim - Math.PI * 0.25, range: 86, arc: 0.62, t: -0.33, dur: 0.42, col: '#ff2a3a', col2: '#5a0a14', r: 3, wtype: 'giant_shears', heavy: true, dir: -1, swingDur: 0.2 });
      push({ type: 'ring', x: ex, y: ey, t: -0.30, dur: 0.4, r0: 10, r1: 100, col: '#ff2a3a', flat: 1 });
      push({ type: 'shockwave', x: ex, y: ey, t: -0.30, dur: 0.5, r0: 14, r1: 106, col: '#ff3a4a', flat: 1 });
      push({ type: 'explosion', x: ex, y: ey, t: -0.30, dur: 0.4, r: 118, col: '#ff3a4a' });
      sparks(ex, ey, 16, '#ffd0d0', aim, 1.5, 1.3); bloodBurst(ex, ey, 16, aim, '#c2282f', 1.25);
      break;
    }
    /* ===== v2.5.6 신규 6직업 Q 시각 이펙트 ===== */
    case 'blood_knight': {
      /* 피의 성창 투창 — 거대 핏빛 성창 비행 후 착탄: 충격파+창가시 고리+붉은 사슬 */
      const C = (typeof LANCE_CFG !== 'undefined') ? LANCE_CFG : { dist: 190, fly: 0.26, r: 108 };
      const tx = pc.x + cs * C.dist, ty = pc.y + sn * C.dist;
      push({ type: 'q_lance', x: mx, y: my - 26, tx: tx, ty: ty, t: 0, dur: C.fly, col: '#ff3a4a' });
      push({ type: 'rune', x: tx, y: ty, r: C.r * 0.9, t: -C.fly, dur: C.fly + 0.5, col: '#ff3a4a' });
      push({ type: 'ring', x: tx, y: ty, t: -C.fly, dur: C.fly, r0: C.r, r1: C.r * 0.2, col: '#ff3a4a', flat: 1 });
      push({ type: 'shockwave', x: tx, y: ty, t: -C.fly, dur: 0.5, r0: 16, r1: C.r, col: '#ff3a4a', flat: 1 });
      push({ type: 'explosion', x: tx, y: ty, t: -C.fly, dur: 0.42, r: C.r, col: '#ff3a4a' });
      push({ type: 'thornring', x: tx, y: ty, t: -C.fly, dur: 0.52, r0: 14, r1: C.r * 0.96 });
      push({ type: 'thread', x: tx, y: ty, strands: [{ x: tx + cs * C.r * 0.55, y: ty - 12 }, { x: tx - cs * C.r * 0.5, y: ty + 10 }], t: -C.fly, dur: 0.55, col: '#ff2a3a' });
      bloodBurst(tx, ty, 18, null, '#c2282f', 1.4); sparks(tx, ty, 12, '#ff8a8a', null, 1.5, 1.2);
      break;
    }
    case 'horn_halberdier': {
      /* 쌍월 파천참 — 360° 쌍월 회전 베기 + 전방 지면 초승달 파쇄 폭발 */
      const C = (typeof CLEAVE_CFG !== 'undefined') ? CLEAVE_CFG : { spinR: 156, delay: 0.20, dist: 130, R: 146, arc: 1.25 };
      const R = C.spinR;
      push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.5, r0: 22, r1: R, col: '#ff8a4a', flat: 1 });
      push({ type: 'slash', style: 'moonhalberd', x: pc.x, y: pc.y, aim: aim, range: R, arc: 6.28, t: 0, dur: 0.36, col: '#ffd6c2', col2: '#7a2a14', r: 3, wtype: 'double_halberd', heavy: true, dir: 1, swingDur: 0.2 });
      push({ type: 'slash', style: 'moonhalberd', x: pc.x, y: pc.y, aim: aim, range: R * 0.86, arc: 6.28, t: -0.05, dur: 0.34, col: '#ff5a3a', col2: '#5a0a14', r: 3, wtype: 'double_halberd', heavy: true, dir: -1, swingDur: 0.2 });
      const ex = pc.x + cs * C.dist, ey = pc.y + sn * C.dist + 4;
      push({ type: 'slash', style: 'moonhalberd', x: ex, y: ey, aim: aim, range: C.R, arc: C.arc, t: -C.delay, dur: 0.42, col: '#ffb14a', col2: '#7a2a14', r: 3, wtype: 'double_halberd', heavy: true, dir: 1, swingDur: 0.2 });
      push({ type: 'shockwave', x: ex, y: ey, t: -C.delay, dur: 0.46, r0: 14, r1: C.R, col: '#ffb14a', flat: 1 });
      push({ type: 'explosion', x: ex, y: ey, t: -C.delay, dur: 0.4, r: C.R * 0.82, col: '#ff7a3a' });
      push({ type: 'crack', x: ex, y: ey, r: Math.round(C.R * 0.9), t: -C.delay, dur: 0.85, col: '#ffb14a', seed: (uid * 41) % 1000 });
      dustPuff(ex, ey, 8, { power: 1.2, size: 12 }); sparks(pc.x, pc.y, 14, '#ffcf6e', null, 1.6, 1.2);
      break;
    }
    case 'blind_iaido': {
      /* 심안 발도 · 납도 — 발도 태세 표식 후 1.5초 뒤 찰컥 납도 참격 일제 폭발 */
      const C = (typeof IAIDO_CFG !== 'undefined') ? IAIDO_CFG : { stance: 1.5, parryFxR: 66, burstR: 74 };
      push({ type: 'ring', x: mx, y: my - 26, t: 0, dur: 0.36, r0: 10, r1: 84, col: '#ffe6a8', flat: 1 });
      push({ type: 'slash', style: 'katana', x: pc.x, y: pc.y, aim: aim, range: 64, arc: 2.4, t: 0, dur: 0.26, col: '#ffd6c2', col2: '#7a1018', r: 3, wtype: 'parry_katana', heavy: false, dir: 1, swingDur: 0.14 });
      const t0 = -(C.stance - 0.05), bx = pc.x + cs * 62, by = pc.y + sn * 62;
      push({ type: 'ring', x: mx, y: my - 26, t: t0, dur: 0.3, r0: 8, r1: 62, col: '#ffe6a8', flat: 1 });
      for (let k = 0; k < 2; k++) push({ type: 'slash', style: 'katana', x: bx + (k ? 26 : -18), y: by + (k ? -14 : 12), aim: aim + (k ? 0.9 : -0.5), range: C.burstR, arc: 1.05, t: t0 - k * 0.03, dur: 0.26, col: k ? '#ffd0d6' : '#ff3a4a', col2: k ? '#7a1018' : '#5a0a14', r: 3, wtype: 'parry_katana', heavy: true, dir: k ? -1 : 1, swingDur: 0.14 });
      push({ type: 'ring', x: bx, y: by, t: t0, dur: 0.28, r0: 6, r1: 62, col: '#ffe6a8', flat: 1 });
      sparks(pc.x, pc.y, 10, '#fff2c4', null, 1.2, 1.0);
      break;
    }
    case 'monster_butcher': {
      /* 광란의 도축 난도질 — 전방 8연속 교차 난도질(0.06초 간격) */
      const C = (typeof BUTCHER_CFG !== 'undefined') ? BUTCHER_CFG : { hits: 8, interval: 0.06, R: 112, arc: 1.6 };
      for (let k = 0; k < C.hits; k++) {
        const off = k % 2 ? 0.16 : -0.16, dir = k % 2 ? -1 : 1;
        push({ type: 'slash', style: 'cleaver', x: pc.x, y: pc.y, aim: aim + off, range: C.R, arc: C.arc, t: -k * C.interval, dur: 0.16, col: k % 2 ? '#ff3a4a' : '#ffd0d0', col2: k % 2 ? '#5a0a14' : '#7a1018', r: 3, wtype: 'cleaver', heavy: true, dir: dir, swingDur: 0.06 });
        push({ type: 'slash', style: 'cleaver', x: pc.x, y: pc.y, aim: aim - off, range: +(C.R * 0.86).toFixed(1), arc: +(C.arc * 0.72).toFixed(3), t: -k * C.interval - 0.02, dur: 0.14, col: '#fff0e0', col2: '#7a1018', r: 3, wtype: 'cleaver', heavy: true, dir: -dir, swingDur: 0.05 });
      }
      bloodBurst(pc.x + cs * 46, pc.y + sn * 46, 14, aim, '#c2282f', 1.2);
      break;
    }
    case 'blood_brawler': {
      /* 철혈 연타 · 파쇄권 — 6연속 주먹 잔상 러시 후 정권 충격파 폭발 */
      const C = (typeof BRAWLER_CFG !== 'undefined') ? BRAWLER_CFG : { hits: 6, interval: 0.05, finalR: 118 };
      for (let k = 0; k < C.hits; k++) {
        const fwd = 28 + (k % 3) * 10, side = -12 + (k % 2) * 24;
        push({ type: 'q_fist', x: pc.x + cs * (fwd + 22) - sn * side, y: pc.y + sn * (fwd + 22) + cs * side, ang: aim, t: -k * C.interval, dur: 0.16, col: k % 2 ? '#ff8a6a' : '#ff5a4a', s: k === C.hits - 1 ? 1.25 : 0.95 });
      }
      const t1 = -(C.hits * C.interval + 0.02), ex = pc.x + cs * 64, ey = pc.y + sn * 64;
      push({ type: 'q_fist', x: ex + cs * 16, y: ey, ang: aim, t: t1, dur: 0.24, col: '#ff3a3a', s: 1.7 });
      push({ type: 'explosion', x: ex, y: ey, t: t1, dur: 0.4, r: C.finalR, col: '#ff5a4a' });
      push({ type: 'shockwave', x: ex, y: ey, t: t1, dur: 0.46, r0: 14, r1: C.finalR + 14, col: '#ff7a5a', flat: 1 });
      push({ type: 'crack', x: ex, y: ey, r: Math.round(C.finalR * 0.85), t: t1, dur: 0.7, col: '#ffb14a', seed: (uid * 53) % 1000 });
      sparks(ex, ey, 14, '#ffe6a8', aim, 1.5, 1.25);
      break;
    }
    case 'mask_duelist': {
      /* 심홍 결투 인장 — 원형 스텝 검무 후 0.4초 뒤 장미 인장 관통 폭발 */
      const C = (typeof ROSE_CFG !== 'undefined') ? ROSE_CFG : { R: 148, delay: 0.4, step: 46 };
      push({ type: 'slash', style: 'rapier', x: pc.x, y: pc.y, aim: aim, range: C.R * 0.62, arc: 6.28, t: 0, dur: 0.32, col: '#ff2a4a', col2: '#5a0a14', r: 3, wtype: 'rapier', heavy: false, dir: 1, swingDur: 0.16 });
      push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.36, r0: 12, r1: C.R * 0.62, col: '#ff3a5a', flat: 1 });
      const marks = [{ x: pc.x + cs * 62, y: pc.y + sn * 70 }, { x: pc.x - cs * 46, y: pc.y - sn * 40 + 10 }];
      for (const m of marks) {
        push({ type: 'rose', x: m.x, y: m.y, r: 28, t: 0, dur: C.delay, col: '#ff2a4a' });
        for (let k = 0; k < 2; k++) push({ type: 'slash', style: 'rapier', x: m.x, y: m.y, aim: aim + (k ? Math.PI * 0.5 : 0), range: 72, arc: 0.62, t: -C.delay - k * 0.02, dur: 0.26, col: k ? '#ff5a8a' : '#ff2a3a', col2: '#5a0a14', r: 3, wtype: 'rapier', heavy: false, dir: k ? -1 : 1, swingDur: 0.1 });
        push({ type: 'ring', x: m.x, y: m.y, t: -C.delay, dur: 0.28, r0: 6, r1: 62, col: '#ff2a5a', flat: 1 });
      }
      sparks(pc.x, pc.y, 12, '#ff8ab0', aim, 1.3, 1.0);
      break;
    }
    /* ===== v2.5.7 2차 신규 5직업 Q 시각 이펙트 ===== */
    case 'sulfur_pyro': {
      /* 유황 용광로 폭발 — 360° 유황 화염 고리 + 3초 유황 불장판(시각) */
      const C = (typeof PYRO_CFG !== 'undefined') ? PYRO_CFG : { R: 168, zoneR: 150, zoneDur: 3.0 };
      push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.5, r0: 22, r1: C.R, col: '#ffb43a', flat: 1 });
      push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.44, r0: 18, r1: C.R, col: '#ff8a2a', flat: 1 });
      push({ type: 'q_sulfuring', x: pc.x, y: pc.y, t: 0, dur: 0.55, r: C.R });
      push({ type: 'explosion', x: pc.x, y: pc.y, t: 0, dur: 0.42, r: C.R * 0.86, col: '#ff9a2e' });
      push({ type: 'ring', x: pc.x, y: pc.y + 12, t: -0.5, dur: C.zoneDur, r0: C.zoneR, r1: C.zoneR, col: '#ff9a2e', flat: 0.78 });
      embers(pc.x, pc.y, 22, '#ff9a2e', C.R * 0.5); smokePuff(pc.x, pc.y, 8, '#4a3a24', 22); sparks(pc.x, pc.y, 12, '#ffe08a', null, 1.7, 1.25);
      break;
    }
    case 'forbidden_scribe': {
      /* 금서 해방 · 심연 촉수 — 거대 금서 환영 + 심연 촉수 7갈래 + 붉은 룬 고리 */
      const C = (typeof SCRIBE_CFG !== 'undefined') ? SCRIBE_CFG : { R: 172, dist: 92, tentacles: 7, dur: 1.1 };
      const tx = pc.x + cs * C.dist, ty = pc.y + sn * C.dist;
      push({ type: 'rune', x: tx, y: ty, r: C.R * 0.95, t: 0, dur: 1.2, col: '#ff3a5a' });
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.5, r0: 20, r1: C.R, col: '#ff3a5a', flat: 1 });
      push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.5, r0: 18, r1: C.R, col: '#b14aff', flat: 1 });
      push({ type: 'q_tentacles', x: tx, y: ty, t: 0, dur: C.dur, r: C.R, n: C.tentacles, seed: (uid * 17) % 1000 });
      push({ type: 'q_tome', x: tx, y: ty - 88, t: 0, dur: 1.1, r: 78 });   /* v2.5.8 — 촉수 다발 위로 떠오르도록 뒤에 push */
      push({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.42, r: C.R * 0.8, col: '#ff3a6a' });
      bloodBurst(tx, ty, 18, null, '#c2282f', 1.35); smokePuff(tx, ty, 7, '#3a1a4a', 20); sparks(tx, ty, 12, '#ff8ab0', null, 1.6, 1.15);
      break;
    }
    case 'citadel_arbalist': {
      /* 공성 철창포 — 거대 철창 비행 + 벽/사거리 끝 충격파 파편 폭발 */
      const C = (typeof ARBALIST_CFG !== 'undefined') ? ARBALIST_CFG : { maxDist: 520, fly: 0.22, r: 118 };
      const dist = Math.min(C.maxDist, 360), ex = pc.x + cs * dist, ey = pc.y + sn * dist;
      push({ type: 'q_siege', x: pc.x, y: pc.y, tx: ex, ty: ey, t: 0, dur: C.fly, col: '#c59bff' });
      push({ type: 'rune', x: ex, y: ey, r: C.r * 0.8, t: -C.fly, dur: C.fly + 0.4, col: '#9a6bff' });
      push({ type: 'shockwave', x: ex, y: ey, t: -C.fly, dur: 0.48, r0: 16, r1: C.r, col: '#c59bff', flat: 1 });
      push({ type: 'ring', x: ex, y: ey, t: -C.fly, dur: 0.42, r0: 14, r1: C.r, col: '#9a6bff', flat: 1 });
      push({ type: 'explosion', x: ex, y: ey, t: -C.fly, dur: 0.4, r: C.r * 0.86, col: '#c59bff' });
      push({ type: 'crack', x: ex, y: ey, r: Math.round(C.r * 0.9), t: -C.fly, dur: 0.8, col: '#c59bff', seed: (uid * 47) % 1000 });
      dustPuff(ex, ey, 8, { power: 1.2, size: 12 }); sparks(ex, ey, 16, '#e6d9ff', null, 1.6, 1.3);
      break;
    }
    case 'freischutz': {
      /* 일곱 번째 마탄 — 방 안을 가로지르는 푸른·진홍 연쇄 도탄 궤적 7타 + 마지막 악마 불꽃 폭발 */
      const C = (typeof FREISCHUTZ_CFG !== 'undefined') ? FREISCHUTZ_CFG : { hits: 7, interval: 0.10, finalR: 138 };
      const bx = pc.x + cs * 26, by = pc.y + sn * 26;
      const pts = []; for (let k = 0; k < C.hits; k++) { const a = aim + (k % 2 ? 1 : -1) * (0.35 + 0.22 * ((k * 3) % 4)); const d = 90 + (k * 47) % 180; pts.push({ x: bx + Math.cos(a) * d, y: by + Math.sin(a) * d * 0.7 }); }
      push({ type: 'muzzle', x: bx, y: by, ang: aim, t: 0, dur: 0.18, col: '#66c8ff', big: true });
      let px = bx, py = by;
      for (let k = 0; k < pts.length; k++) {
        const colA = k % 2 ? '#ff3a4a' : '#66c8ff', colB = k % 2 ? '#66c8ff' : '#ff3a4a';
        const last = k === pts.length - 1;
        push({ type: 'q_chain', x1: px, y1: py, x2: pts[k].x, y2: pts[k].y, t: -k * C.interval, dur: 0.24, colA: colA, colB: colB, idx: k, final: last });
        push({ type: 'ring', x: pts[k].x, y: pts[k].y, t: -k * C.interval, dur: 0.26, r0: 6, r1: last ? 60 : 34, col: colA, flat: 1 });
        if (last) {
          const lt = -k * C.interval, R = C.finalR;
          push({ type: 'q_devilburst', x: pts[k].x, y: pts[k].y, t: lt, dur: 0.58, r: R });
          push({ type: 'explosion', x: pts[k].x, y: pts[k].y, t: lt, dur: 0.42, r: R, col: '#ff3a4a' });
          push({ type: 'shockwave', x: pts[k].x, y: pts[k].y, t: lt, dur: 0.5, r0: 16, r1: R + 12, col: '#66c8ff', flat: 1 });
          push({ type: 'ring', x: pts[k].x, y: pts[k].y, t: lt, dur: 0.44, r0: 12, r1: R, col: '#ff3a4a', flat: 1 });
          sparks(pts[k].x, pts[k].y, 18, '#bfe6ff', null, 1.8, 1.4);
        }
        px = pts[k].x; py = pts[k].y;
      }
      sparks(bx, by, 10, '#66c8ff', aim, 0.5, 1.3);
      break;
    }
    case 'heavy_gunner': {
      /* 과열 탄막 폭풍 — 3초간 전방 부채꼴 초고속 황동 탄환·붉은 예광탄 난사 (시각 투사체 noHit) */
      const C = (typeof GUNNER_CFG !== 'undefined') ? GUNNER_CFG : { dur: 3.0, iv: 0.055, arc: 0.66, spd: 960, R: 420 };
      push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.34, r0: 10, r1: 78, col: '#ffd76b', flat: 1 });
      for (let k = 0; k < 26; k++) {
        const a = aim + rand(-0.55, 0.55) * C.arc, mx = pc.x + cs * 26, my = pc.y + sn * 26, hot = k % 3 === 0;
        push(Object.assign(muzzleFx('gatling', mx, my, a), { col: hot ? '#ff5a3a' : '#ffd76b', t: -k * 0.12, dur: 0.12, big: k % 6 === 0 }));
        if (k % 4 === 0) partyShootVis(mx, my, a, C.spd, 'gatling', 240, { rarity: hot ? 2 : 0, curse: null }, hot ? '#ff5a3a' : '#ffd76b', {});
      }
      break;
    }
    case 'jester': { const R = 190, ARC = 240 * Math.PI / 180; push({ type: 'slash', style: 'jester', x: pc.x, y: pc.y, aim: aim, range: R, arc: ARC, t: 0, dur: 0.44, col: '#ff2a4a', col2: '#5a0a14', r: 3, wtype: 'jester_scythe', heavy: true, dir: 1, swingDur: 0.26 }); push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.52, r0: 26, r1: R, col: '#ff3a4a', flat: 1 }); push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.5, r0: 20, r1: R, col: '#ff2a4a', flat: 1 }); bloodBurst(pc.x + cs * 70, pc.y + sn * 70, 18, aim, '#c2282f', 1.35); sparks(pc.x, pc.y, 12, '#ff5a6a', aim, 1.6, 1.2); break; }
    /* ===== v2.5.9 5대 극단 화신 Q 시각 이펙트 ===== */
    case 'ruin_avatar': {
      /* 대지 붕괴 · 단죄의 일격 — 용암 균열 + 충격파 + 폭열 */
      const C = (typeof RUIN_Q_CFG !== 'undefined') ? RUIN_Q_CFG : { dist: 96, R: 150, riftR: 124 };
      const tx = pc.x + cs * C.dist, ty = pc.y + sn * C.dist;
      push({ type: 'q_ruin_slam', x: tx, y: ty, r: C.R, riftR: C.riftR, t: 0, dur: 1.0, seed: (uid * 23) % 1000 });
      push({ type: 'crack', x: tx, y: ty, r: Math.round(C.riftR), t: 0, dur: 1.0, col: '#ff6a2a', seed: (uid * 37) % 1000 });
      push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.52, r0: 22, r1: C.R, col: '#ff7a3a', flat: 1 });
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.46, r0: 16, r1: C.R, col: '#ffb14a', flat: 1 });
      push({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.44, r: C.R * 0.86, col: '#ff6a2a' });
      embers(tx, ty, 18, '#ff8a2e', C.R * 0.55); dustPuff(tx, ty + 10, 8, { power: 1.3, size: 12 }); sparks(tx, ty, 12, '#ffe08a', null, 1.6, 1.2);
      break;
    }
    case 'gale_avatar': {
      /* 무한 잔영 난무 — 5방향 청록 잔영 + 5단 베기 궤적 */
      const C = (typeof GALE_Q_CFG !== 'undefined') ? GALE_Q_CFG : { R: 138, dirs: 5, hits: 5, interval: 0.055 };
      const R = C.R;
      push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.34, r0: 12, r1: R, col: '#5af0e6', flat: 1 });
      for (let i = 0; i < C.hits; i++) {
        const dirA = aim + i * (Math.PI * 2 / C.dirs);
        push({ type: 'slash', style: 'twin', x: pc.x, y: pc.y, aim: dirA, range: R, arc: 2.05, t: -i * C.interval, dur: 0.16, col: i % 2 ? '#7ff0e6' : '#c8fff8', col2: '#0e5a5e', r: 3, wtype: 'wind_claws', heavy: false, dir: i % 2 ? 1 : -1, swingDur: 0.07 });
        push({ type: 'q_gale', x: pc.x + Math.cos(dirA) * R * 0.56, y: pc.y + Math.sin(dirA) * R * 0.56, aim: dirA, t: -i * C.interval, dur: 0.32, r: R * 0.7, cls: 'gale_avatar', idx: i, h: 96 });
      }
      break;
    }
    case 'immortal_avatar': {
      /* 피의 요새 · 불멸의 포효 — 핏빛 가시 충격파 고리 */
      const C = (typeof IMMORTAL_Q_CFG !== 'undefined') ? IMMORTAL_Q_CFG : { R: 142 };
      const R = C.R;
      push({ type: 'thornring', x: pc.x, y: pc.y, t: 0, dur: 0.56, r0: 22, r1: R, col: '#ff4a4a', clipX: pc.x, clipY: pc.y, clipR: R });
      push({ type: 'shockwave', x: pc.x, y: pc.y, t: 0, dur: 0.52, r0: 20, r1: R, col: '#ff3a3a', flat: 1 });
      push({ type: 'ring', x: pc.x, y: pc.y, t: 0, dur: 0.46, r0: 16, r1: R, col: '#c2282f', flat: 1 });
      push({ type: 'explosion', x: pc.x, y: pc.y, t: 0, dur: 0.42, r: R * 0.8, col: '#c2282f' });
      bloodBurst(pc.x, pc.y, 16, null, '#c2282f', 1.3); sparks(pc.x, pc.y, 10, '#ff9a8a', null, 1.5, 1.1);
      break;
    }
    case 'desire_avatar': {
      /* 욕망의 태엽 슬롯 — 제단 강림 + 0.5초 뒤 3릴 후속 폭발 */
      const C = (typeof DESIRE_Q_CFG !== 'undefined') ? DESIRE_Q_CFG : { dist: 132, R1: 132, spin: 0.5, R2: 180 };
      const tx = clamp(pc.x + cs * C.dist, ROOM.F.x1 + 70, ROOM.F.x2 - 70), ty = clamp(pc.y + sn * C.dist + 10, ROOM.F.y1 + 90, ROOM.F.y2 - 44);
      push({ type: 'q_slot', x: tx, y: ty, t: 0, dur: C.spin + 1.05, r: 82, reels: ['crown', 'chalice', 'skull'], seed: (uid * 29) % 1000 });
      push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.5, r0: 20, r1: C.R1, col: '#e0b44a', flat: 1 });
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.44, r0: 16, r1: C.R1, col: '#ffd76b', flat: 1 });
      push({ type: 'explosion', x: tx, y: ty, t: 0, dur: 0.42, r: C.R1 * 0.86, col: '#ffd76b' });
      push({ type: 'shockwave', x: tx, y: ty, t: -C.spin, dur: 0.5, r0: 18, r1: C.R2, col: '#ffe08a', flat: 1 });
      push({ type: 'explosion', x: tx, y: ty, t: -C.spin, dur: 0.44, r: C.R2 * 0.86, col: '#ffe08a' });
      dustPuff(tx, ty + 8, 8, { power: 1.2, size: 12 }); sparks(tx, ty, 12, '#ffe08a', null, 1.6, 1.2);
      break;
    }
    case 'mind_avatar': {
      /* 정화의 천벌 — 황금 룬 + 정화 빛기둥(pillar) + q_purify */
      const C = (typeof MIND_Q_CFG !== 'undefined') ? MIND_Q_CFG : { dist: 70, R: 140 };
      const tx = pc.x + cs * C.dist, ty = pc.y + sn * C.dist, R = C.R;
      push({ type: 'rune', x: tx, y: ty, r: R, t: 0, dur: 1.35, col: '#ffe08a', holy: true });
      push({ type: 'q_purify', x: tx, y: ty, r: R, t: 0, dur: 0.95 });
      push({ type: 'pillar', x: tx, y: ty, t: 0, dur: 0.85, w: R * 0.7, col: '#ffe08a' });
      push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.52, r0: 18, r1: R, col: '#ffe08a', flat: 1 });
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.46, r0: 14, r1: R, col: '#fff4c8', flat: 1 });
      embers(tx, ty, 16, '#ffe9a0', R * 0.55); sparks(tx, ty, 12, '#fff8e0', null, 1.6, 1.2);
      break;
    }
    /* ===== v2.6.2 무명의 노기사 Q 시각 이펙트 — 순수 강철 검선 호 + 스파크 (원형 돔 없음) + 반경 220px 파티원 호위 경감 ===== */
    case 'nameless_knight': {
      const C = (typeof OATH_Q_CFG !== 'undefined') ? OATH_Q_CFG : { deflectR: 150, dash: 62, range: 132, arc: 1.25, interval: 0.09, guardDur: 4.0, wardR: 220, partyDr: 0.25 };
      const R = C.deflectR;
      for (let k = 0; k < 5; k++) {
        const a = aim + (k - 2) * 0.56 + (k % 2 ? 0.16 : -0.12);
        push({ type: 'slash', style: 'oath', x: pc.x, y: pc.y, aim: a, range: R * (0.7 + 0.06 * k), arc: 0.62, t: -k * 0.02, dur: 0.2, col: (k % 2 ? '#c9d6e2' : '#f4f9ff'), col2: '#6f7c88', r: 2, wtype: 'oath_steel_sword', heavy: false, dir: (k % 2 ? -1 : 1), swingDur: 0.09 });
      }
      const dx = cs * C.dash, dy = sn * C.dash;
      for (let k = 0; k < 3; k++) {
        push({ type: 'slash', style: 'oath', x: pc.x + dx + Math.cos(aim + Math.PI) * 4, y: pc.y + dy + Math.sin(aim + Math.PI) * 4, aim: aim + (k - 1) * 0.14, range: C.range, arc: C.arc, t: -0.06 - k * C.interval, dur: 0.2, col: (k % 2 ? '#c9d6e2' : '#f4f9ff'), col2: '#6f7c88', r: 2, wtype: 'oath_steel_sword', heavy: true, dir: (k % 2 ? -1 : 1), swingDur: 0.09 });
      }
      sparks(pc.x, pc.y, 12, '#eef5ff', aim, 1.5, 1.2);
      /* 호위 태세 — 반경 220px 안의 파티원에게 받는 피해 -25% 4초 (원격 이펙트 수신 시 로컬 플레이어가 대상) */
      if (typeof player !== 'undefined' && player && !player.down) {
        const dSelf = Math.hypot(player.x - mx, player.y - my);
        const selfEcho = (player.cls === 'nameless_knight' && dSelf < 2);
        if (!selfEcho && dSelf <= C.wardR) {
          player.buffs.oathWard = Math.max(player.buffs.oathWard || 0, C.guardDur);
          addText(player.x, player.y - 104, '호위 태세 — 받는 피해 -25% (4초)', '#eef5ff', true);
          push({ type: 'slash', style: 'oath', x: player.x, y: player.y - 28, aim: aim + Math.PI, range: 66, arc: 1.5, t: 0, dur: 0.26, col: '#dfe9f2', col2: '#6f7c88', r: 2, wtype: 'oath_steel_sword', heavy: false, dir: 1, swingDur: 0.12 });
        }
      }
      break;
    }
    /* ===== v2.6.4 41번째 불탄 대장간 견습공 Q 시각 이펙트 — 80px 도약 후 반경 140px 붉은 쇳가루 불티 충격파 (마법 오라 없음) ===== */
    case 'burnt_blacksmith': {
      const C = (typeof BLACKSMITH_Q_CFG !== 'undefined') ? BLACKSMITH_Q_CFG : { dash: 80, R: 140 };
      const R = C.R, tx = pc.x, ty = pc.y + 2;
      push({ type: 'crack', x: tx, y: ty, r: Math.round(R * 0.82), t: 0, dur: 0.9, col: '#ff5a2a', seed: (uid * 37) % 1000 });
      push({ type: 'shockwave', x: tx, y: ty, t: 0, dur: 0.42, r0: 18, r1: R, col: '#ff7a3a', flat: 1 });
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.34, r0: 14, r1: R, col: '#ffb14a', flat: 1 });
      push({ type: 'slash', style: 'forge', x: tx, y: ty - 6, aim: aim, range: R * 0.9, arc: 1.9, t: 0, dur: 0.34, col: '#ff8a3a', col2: '#5a1a0c', r: 3, wtype: 'cross_peen_hammer', heavy: true, dir: 1, swingDur: 0.16 });
      embers(tx, ty, 30, '#ff8a2e', R * 0.72); embers(tx, ty, 14, '#ffd76b', R * 0.45);
      sparks(tx, ty, 20, '#ffcf6e', null, 1.9, 1.4); sparks(tx, ty, 10, '#ff6a2a', aim, 1.4, 1.1);
      dustPuff(tx, ty + 10, 12, { power: 1.5, size: 14 }); smokePuff(tx, ty, 8, '#3a2420', 24);
      break;
    }
    /* ===== v2.6.4 42번째 성당 시계탑 시계지기 Q 시각 이펙트 — 반경 155px 12틱 시계방향 초고속 물리 연타 (칼끝 긁힘 선 12가닥 + 황동·강철 스파크) ===== */
    case 'clock_keeper': {
      const C = (typeof CLOCK_Q_CFG !== 'undefined') ? CLOCK_Q_CFG : { R: 155, hits: 12, interval: 0.05, arc: 0.62 };
      for (let i = 0; i < C.hits; i++) {
        const a = aim - Math.PI * 0.75 + i * (TAU / C.hits);
        const col = i % 2 ? '#e6edf5' : '#f0d68a', col2 = i % 2 ? '#6f7c88' : '#5a4a22';
        push({ type: 'slash', style: 'clock', x: pc.x, y: pc.y, aim: a, range: C.R, arc: C.arc, t: -i * C.interval, dur: 0.15, col: col, col2: col2, r: 2, wtype: 'cathedral_clock_hand', heavy: false, dir: 1, swingDur: 0.05 });
        push({ type: 'scratch', x: pc.x, y: pc.y, aim: a, r0: 58, r1: C.R - 5, t: -i * C.interval, dur: 0.62, col: col, w: 2.4 });
        sparks(pc.x + Math.cos(a) * C.R * 0.82, pc.y + Math.sin(a) * C.R * 0.82, 4, col, a, 0.9, 1.0);
      }
      break;
    }
    /* ===== v2.6.5 43번째 탈영한 성벽 궁수 Q 시각 이펙트 — 전방 190px 반경 120px 구역에 붉은·강철 화살 수직 낙하 8틱 (마법 룬 0) ===== */
    case 'longbow_archer': {
      const C = (typeof LONGBOW_Q_CFG !== 'undefined') ? LONGBOW_Q_CFG : { dist: 190, R: 120, ticks: 8, interval: 0.24, arrows: 32, fallT: 0.24, stickT: 0.54 };
      const R = C.R, tx = pc.x + cs * C.dist, ty = pc.y + sn * C.dist;
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: 0.55, r0: 14, r1: R, col: '#d6dae0', flat: 1 });
      push({ type: 'ring', x: tx, y: ty, t: 0, dur: C.ticks * C.interval + 0.2, r0: R - 2, r1: R, col: '#c83a32', flat: 1 });
      const per = Math.max(1, Math.round(C.arrows / C.ticks));
      for (let ti = 0; ti < C.ticks; ti++) {
        for (let i = 0; i < per; i++) {
          const a = rand(0, TAU), rr = Math.sqrt(Math.random()) * R * 0.94;
          const t0 = ti * C.interval + (i / per) * C.interval + rand(0, 0.02);
          /* t 음수 = 지연 배치(그만큼 늦게 낙하 시작) — 로컬 arrowFall 과 같은 규칙 */
          push({ type: 'arrowFall', x: tx + Math.cos(a) * rr, y: ty + Math.sin(a) * rr * 0.82, t: -t0, dur: C.fallT + C.stickT, fallT: C.fallT,
            col: (i + ti) % 4 === 0 ? '#c83a32' : '#d6dae0', seed: (uid * 17 + i * 7 + ti * 3) % 1000, len: 32 + rand(-3, 6) });
        }
      }
      sparks(pc.x + cs * 14, pc.y - 18, 6, '#d6dae0', -Math.PI / 2, 0.9, 1.0);
      dustPuff(mx, my - 2, 4, { power: 0.9, size: 8 });
      break;
    }
    default: break;
  }
}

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
    const nm = (m.name || '파티원') + ' · 빈사 (부활 대기)';
    c.lineWidth = 4; c.strokeStyle = '#0a0709'; c.strokeText(nm, x, y - 74); c.fillStyle = '#ff9a8a'; c.fillText(nm, x, y - 74);
  } else {
    /* v2.5.2 — 원격 파티원도 로컬 플레이어와 같은 24프레임/계열 변형 공격 시트 · 손 앵커 · 든 무기(hw_ 파츠) · 공격 모션을 그린다 */
    const aim = (typeof m.aim === 'number') ? m.aim : 0;
    const dir = Math.cos(aim) >= 0 ? 1 : -1;
    const wt = m.wt || (cls.weapon || 'greatsword');
    const w = mkWeapon(wt, m.wr || 0, m.wc || null);
    const atk = (m.atk && m.atk.t < m.atk.dur) ? m.atk : null;
    const moving = !!m.moving;
    const walkPhase = (App.time * 0.85 + (m._ph || 0)) % 1;
    const pp = {
      cls: m.cls, x: x, y: y, aim: aim, weapons: [w], slot: 0, moving: moving, rollT: 0, recoilT: 0, hitFlash: 0,
      gait: { phase: walkPhase, moving: moving, bob: moving ? Math.sin(walkPhase * TAU) * 2.2 : 0, sway: 0 },
      atkAnim: atk ? { t: atk.t, dur: atk.dur, wtype: wt, fam: atk.fam, pose: (typeof WEAPON_POSE !== 'undefined' && WEAPON_POSE[wt]) ? WEAPON_POSE[wt].pose : 'heavy', twoHand: false, dir: atk.dir || 1, arc: atk.arc || 0, aim: aim } : null
    };
    const WP = (typeof WEAPON_POSE !== 'undefined' && WEAPON_POSE[wt]) || { pose: 'heavy', tilt: -2.26, px: 8, py: -46, sc: 1.0, lean: 0, crouch: 0 };
    const ap = playerAtkPhase(pp);
    const fr0 = playerSheetFrame(pp);
    const sh = playerFrameSheet(pp, fr0);
    const hero = (fr0.part === 'idle' && typeof GFX !== 'undefined' && GFX[m.cls]) ? GFX[m.cls] : null;
    const H = sh ? sheetRenderH(sh.fh) : 84;
    const Wd = sh ? H * sh.fw / sh.fh : (hero ? H * hero.width / hero.height : 60);
    const walkBob = moving ? (pp.gait.bob || 0) * 0.5 : Math.sin(App.time * 1.6 + (m._ph || 0)) * 0.25;
    const lunge = pp.atkAnim ? ap.lunge : 0;
    const crouch = WP.crouch ? WP.crouch * (0.7 + 0.3 * Math.sin(walkPhase * TAU)) : 0;
    const bfx = pp.atkAnim ? playerBodyFx(pp, ap, WP, false) : { al: 0, sx: 1, sy: 1, lift: 0 };
    const tx = x + Math.cos(aim) * lunge, ty = y + Math.sin(aim) * lunge + crouch * 0.5 + bfx.lift;
    c.save();
    c.translate(tx, ty);
    c.scale(dir, 1);
    if (bfx.al) c.rotate(bfx.al);
    c.scale(bfx.sx, bfx.sy);
    if (hero) { const hw = H * hero.width / hero.height; c.drawImage(hero, -hw / 2, -H - (walkBob + crouch), hw, H); }
    else if (sh) { const sx = sh.col * sh.fw, sy = sh.row * sh.fh; c.drawImage(sh.img, sx, sy, sh.fw, sh.fh, -Wd / 2, -H - (walkBob + crouch), Wd, H); }
    else { c.fillStyle = cls.pal ? cls.pal.cloak : '#3a2c33'; c.beginPath(); c.ellipse(0, -30, 16, 26, 0, 0, TAU); c.fill(); c.strokeStyle = '#0a0709'; c.lineWidth = 3; c.stroke(); }
    /* 손 위치(월드) — 로컬 drawPlayer 와 같은 앵커·변환식 */
    const an = playerHandAnchor(pp, sh ? fr0 : null);
    const ca = Math.cos(bfx.al), sa = Math.sin(bfx.al);
    const mapL = (ax, ay) => { const lx = ax * bfx.sx, ly = (-ay - (walkBob + crouch)) * bfx.sy; return { x: tx + dir * (lx * ca - ly * sa), y: ty + (lx * sa + ly * ca) }; };
    const h1 = mapL(an.x, an.y), h2 = mapL(-an.x * 0.94, an.y + 1.5);
    pp._handX = h1.x; pp._handY = h1.y; pp._hand2X = h2.x; pp._hand2Y = h2.y;
    c.restore();
    /* 든 무기 — 로컬과 같은 자세·공격 궤적·hw_ 일체형 파츠 렌더 */
    if (typeof drawPlayerWeapon === 'function') drawPlayerWeapon(c, pp, dir);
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
      `<div class="pHpBar"><i style="width:${pct.toFixed(1)}%"></i></div><div class="pState">${down ? '☠ 빈사 — 부활 대기' : '❤ ' + Math.ceil(hp) + '/' + mx}</div></div></div>`);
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
    <p class="partyDesc">최대 4인까지 같은 던전을 함께 내려간다. <b>방장</b>이 몹·문·다음을 정하고, 파티원은 각자 이동·공격한다.<br>HP 0이면 바로 죽지 않고 <b>빈사</b> — 시간 제한 없이 쓰러진 채 대기한다. 아군이 다가와 <b>E</b>로 부활시키거나(HP 30%), 방을 클리어하고 다음 방으로 가면 함께 <b>HP 30% 자동 소생</b>. 전원 빈사면 전멸.</p>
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
