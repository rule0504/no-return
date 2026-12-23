/* ============================================================
   돌이킬 수 없는 길 (NO RETURN) — ui.js
   Lobby, HUD, modals, input, boot, QA hooks
   ============================================================ */
'use strict';

const UI = {
  el: {},
  toastQ: [],
  lastInteract: null
};
const EL = {};

/* ============================================================
   TOAST / BANNER
   ============================================================ */
function toast(msg, kind) {
  const root = EL.toast || $('toast'); if (!root) return;
  while (root.children.length >= 3) root.removeChild(root.firstChild);
  const d = document.createElement('div');
  d.className = 'toastMsg' + (kind ? ' ' + kind : '');
  d.textContent = msg;
  root.appendChild(d);
  setTimeout(() => { if (d.parentNode) d.parentNode.removeChild(d); }, 2500);
}
let bannerTimer = null;
function showBanner(title, sub, col) {
  let b = $('banner');
  if (!b) { b = document.createElement('div'); b.id = 'banner'; $('app').appendChild(b); }
  b.innerHTML = `<h1 style="color:${col || '#f4e3c2'}">${title}</h1><p>${sub || ''}</p>`;
  b.classList.add('show');
  clearTimeout(bannerTimer);
  bannerTimer = setTimeout(() => b.classList.remove('show'), 1400);
}

/* ============================================================
   LOBBY
   ============================================================ */
/* v2.5.2 — 좌측 직업 카드 이름이 좁은 타일에서 2줄로 꺾이거나 겹치지 않게 한 줄로 맞춰 글자 크기를 줄인다 */
function fitClassTileNames() {
  const grid = EL.classGrid; if (!grid) return;
  const compact = document.body.classList.contains('compact');
  const narrow = document.body.classList.contains('narrowHead');
  const base = compact ? 10 : (narrow ? 11 : 13);
  grid.querySelectorAll('.classTile').forEach(tile => {
    const nm = tile.querySelector('.cName'); if (!nm) return;
    const maxW = tile.clientWidth - (compact ? 8 : 14);
    if (maxW < 12) return;
    nm.style.width = 'max-content'; nm.style.maxWidth = 'none'; nm.style.transform = ''; nm.style.left = '';
    let fs = base; nm.style.fontSize = fs + 'px'; nm.style.letterSpacing = compact ? '0' : '.3px';
    let guard = 0;
    const minFs = compact ? 6.5 : 7.5;   /* v2.5.7 — 34직업 확대 타일에서도 긴 이름을 한 줄로 수납 */
    while (nm.getBoundingClientRect().width > maxW && fs > minFs && guard++ < 20) { fs -= 0.5; nm.style.fontSize = fs + 'px'; }
    /* v2.5.6 — 최소 글자 크기에서도 넘치는 긴 이름(가면 무도회 결투사 등 29직업)은 가로로만 살짝 눌러 한 줄 안에 들어오게
       v2.6.4 — compact 절대배치(left:1px)에서 가로缩放 시 타일 정중앙에 오도록 left 재계산(성당 시계탑 시계지기 11자 수납) */
    const w0 = nm.getBoundingClientRect().width;
    if (w0 > maxW + 0.5) {
      const sc = Math.max(0.5, maxW / w0);
      nm.style.transformOrigin = 'center bottom'; nm.style.transform = 'scaleX(' + sc.toFixed(3) + ')';
      if (compact) nm.style.left = ((tile.clientWidth - w0) / 2).toFixed(1) + 'px';
    }
    else { nm.style.width = ''; nm.style.maxWidth = ''; }
  });
}
function renderLobby() {
  const grid = EL.classGrid;
  if (!grid.dataset.built) {
    grid.dataset.built = '1';
    CLASSES.forEach((c, i) => {
      const tile = document.createElement('div');
      tile.className = 'classTile'; tile.dataset.cls = c.id; tile.dataset.testid = 'class-' + c.id;
      tile.innerHTML = `<canvas width="160" height="160"></canvas><span class="cName">${c.ko}</span>
        <div class="lockOverlay"><span class="lockIco">🔒</span><span class="lockPrice"><i class="icoGem"></i>${CLASS_COST} GEM</span></div>`;
      tile.addEventListener('click', () => onClassTileClick(c.id));
      grid.appendChild(tile);
    });
    // stat rows
    ST.forEach(k => {
      const row = document.createElement('div'); row.className = 'statRow'; row.dataset.stat = k; row.dataset.testid = 'stat-' + k;
      row.innerHTML = `<div class="stName">${k}<small>${ST_KO[k]}</small></div>
        <div class="pips">${'<i class="pip"></i>'.repeat(STAT_MAX)}</div>
        <div class="stBtns"><button class="stBtn minus" data-testid="minus-${k}" aria-label="${k} 감소">−</button><button class="stBtn plus" data-testid="plus-${k}" aria-label="${k} 증가">+</button></div>`;
      row.querySelector('.plus').addEventListener('click', () => { if (statAlloc(App.curClass, k, +1)) renderLobby(); });
      row.querySelector('.minus').addEventListener('click', () => { if (statAlloc(App.curClass, k, -1)) renderLobby(); });
      EL.statRows.appendChild(row);
    });
  }
  // class tiles — v2.1 잠긴 직업도 클릭하면 미리보기 선택 상태가 된다
  CLASSES.forEach(c => {
    const cs = save.classes[c.id];
    const tile = grid.querySelector(`[data-cls="${c.id}"]`);
    const sel = App.curClass === c.id;
    tile.classList.toggle('locked', !cs.unlocked);
    tile.classList.toggle('unlocked', !!cs.unlocked);
    tile.classList.toggle('selected', sel);
    tile.classList.toggle('preview', sel && !cs.unlocked);
    const lo = tile.querySelector('.lockOverlay');
    if (lo) lo.style.display = (cs.unlocked || sel) ? 'none' : '';
    paintClassSprite(tile.querySelector('canvas'), c, 'tile');
  });
  const cur = CLASS_MAP[App.curClass], cs = save.classes[App.curClass];
  const locked = !cs.unlocked;
  EL.heroKo.textContent = cur.ko; EL.heroEn.textContent = cur.en;
  EL.heroSkillName.textContent = `Q · ${cur.skill.name}`;
  EL.heroSkillDesc.textContent = cur.skill.desc + (cur.passive ? ` 【패시브 · ${cur.passive.name}】 ${cur.passive.desc}` : '');
  paintSkillIcon($('heroSkillCv'), cur);
  EL.heroLvNum.textContent = cs.level;
  paintClassSprite(EL.heroCv, cur, 'hero');
  // v2.1 기본 능력치 8pt 배분 + 레벨업 스킬 성장 수치 미리보기
  const baseTxt = ST.map(k => `${ST_KO[k]} ${cur.base[k]}`).join(' · ');
  if (EL.heroBase) EL.heroBase.innerHTML = `기본 능력치 <b>${ST.reduce((a, k) => a + cur.base[k], 0)}pt</b> — ${baseTxt}`;
  const lvShow = cs.level;
  if (EL.heroSkillScale) EL.heroSkillScale.textContent = `Lv.${lvShow} 스킬 성장 — 피해·효과 ×${skillDmgMul(lvShow).toFixed(2)} · 쿨 ${skillCdMax(cur.id, lvShow)}s (Lv.1 ${cur.skill.cd}s)${locked ? ' · 해금 후 레벨업' : ''}`;
  if (EL.heroLocked) EL.heroLocked.classList.toggle('hidden', !locked);
  if (EL.heroStageLock) EL.heroStageLock.classList.toggle('hidden', !locked);
  if (EL.btnUnlock) {
    EL.btnUnlock.classList.toggle('hidden', !locked);
    if (locked && EL.unlockSub) EL.unlockSub.textContent = `UNLOCK SURVIVOR · 보유 ${save.gems} / ${CLASS_COST} GEM`;
    if (EL.btnUnlock.querySelector('.btnMain')) EL.btnUnlock.querySelector('.btnMain').textContent = `${CLASS_COST} GEM 해금`;
  }
  if (EL.btnEnter) EL.btnEnter.classList.toggle('hidden', locked);
  const cost = levelCost(cs.level);
  if (locked) { EL.btnLevelUp.classList.add('disabled'); EL.btnLevelUp.classList.remove('pulse'); EL.lvCost.textContent = 'LOCKED — 해금 후 레벨업'; }
  else if (cost == null) { EL.btnLevelUp.classList.add('disabled'); EL.btnLevelUp.classList.remove('pulse'); EL.lvCost.textContent = 'MAX LEVEL'; }
  else {
    EL.btnLevelUp.classList.toggle('disabled', save.gems < cost);
    EL.lvCost.textContent = `${cost} GEMS`;
    EL.btnLevelUp.classList.toggle('pulse', save.gems >= cost);
  }
  // free points & stat rows
  const fp = freePoints(App.curClass);
  EL.freePtsNum.textContent = locked ? '—' : fp;
  ST.forEach(k => {
    const row = EL.statRows.querySelector(`[data-stat="${k}"]`);
    const pips = row.querySelectorAll('.pip');
    const base = cur.base[k], alloc = cs.alloc[k] || 0;
    pips.forEach((p, i) => { p.className = 'pip' + (i < base ? ' base' : i < base + alloc ? ' on' : ''); });
    row.querySelector('.plus').disabled = locked || fp <= 0 || base + alloc >= STAT_MAX;
    row.querySelector('.minus').disabled = locked || alloc <= 0;
  });
  EL.statHint.textContent = locked
    ? `🔒 잠긴 생존자 미리보기 — ${CLASS_COST} GEM을 내고 해금하면 스탯을 배분할 수 있다.`
    : `근력 피해 +6% · 공속 +5%/+2% · 생명 HP +20·받는 피해 -2% · 탐욕 치명 +3%·코인 +6% · 정신 저항 +6%·Q 피해 +4%·Q 쿨 -2%`;
  EL.lobbyGems.textContent = save.gems;
  EL.bestRec.textContent = save.bestFloor ? `${save.bestFloor}층` : '—';
  EL.codexCount.textContent = `${save.codex.length}/${RELICS.length}`;
  EL.btnEnter.classList.toggle('pulse', !locked);
  if (typeof cloudRenderBadge === 'function') cloudRenderBadge();
  fitClassTileNames();
}
/* v2.1 잠긴 직업도 선택/미리보기 — 해금 전에는 출격 버튼 대신 [200 GEM 해금] 버튼으로 구매 */
function onClassTileClick(id) {
  App.curClass = id;
  renderLobby();
}

/* ============================================================
   MODAL SYSTEM
   ============================================================ */
/* 닫기(✕ / 배경 터치 / ESC / 브라우저·안드로이드 뒤로가기)를 허용하는 모달 종류 */
const MODAL_CLOSE_TYPES = { unlock: 1, codex: 1, doors: 1, warn: 1, weapon: 1, relic: 1, relics: 1, upg: 1, camp: 1, confession: 1, altar: 1, account: 1, guide: 1, rankings: 1, stairs: 1, abyss: 1, party: 1, partyLobby: 1 };
let modalHistPushed = false, modalBackDownAt = 0, modalPopBound = false, modalHistIgnore = 0, histBackTimer = null;
/* v2.2.2 — 모달을 여는 탭의 '꼬리 클릭' 차단.
   터치(모바일)는 손을 뗀 자리에서 호환 click 이벤트를 새로 히트테스트해서 보낸다.
   공격 버튼을 누른 순간(pointerdown) 보스가 죽어 축복 모달이 열리면, 그 탭의 click이
   손가락 바로 밑에 새로 생긴 .blessCard에 떨어져 축복이 저절로 골라져 버렸다(실플레이 제보 원인).
   모달이 열리기 전에 시작된 누름(pointerdown)이 만든 신뢰된 click은 모달 안에서 삼킨다. */
let lastPointerDownAt = 0, modalOpenedAt = 0, modalClickGuardInstalled = false;
function installModalClickGuard() {
  if (modalClickGuardInstalled) return; modalClickGuardInstalled = true;
  const mark = () => { lastPointerDownAt = performance.now(); };
  window.addEventListener('pointerdown', mark, true);
  window.addEventListener('touchstart', mark, true);
  document.addEventListener('click', (e) => {
    if (!e.isTrusted || e.detail === 0) return;   // 키보드·스크립트(.click()) 클릭은 그대로 통과
    if (!modalOpenedAt || !lastPointerDownAt) return;
    if (lastPointerDownAt < modalOpenedAt && (performance.now() - lastPointerDownAt) < 12000) {
      e.preventDefault(); e.stopPropagation();
      if (e.stopImmediatePropagation) e.stopImmediatePropagation();
    }
  }, true);
}
function openModal(html, cls) {
  modalOpenedAt = performance.now();
  const root = EL.modalRoot;
  const bn = $('banner'); if (bn) bn.classList.remove('show');
  root.style.pointerEvents = '';
  root.innerHTML = `<div class="modalBack"><div class="modal ${cls || ''}" data-testid="modal">${html}</div></div>`;
  const m = root.querySelector('.modal');
  // .mBody 안에서 내용이 스크롤되고, 닫기 ✕ 버튼은 스크롤 밖(.modal 바로 아래)에 고정된다
  const cx = m.querySelector('.closeX'); if (cx) cx.remove();
  const body = document.createElement('div'); body.className = 'mBody';
  while (m.firstChild) body.appendChild(m.firstChild);
  m.appendChild(body);
  if (cx) m.appendChild(cx);
  return m;
}
function closeModals(fromHistory) {
  document.body.classList.remove('modalOpen');
  /* v2.6.0 — 모달이 닫힌 직후 250ms 동안 터치 입력(상호작용·문 진입·공격·스왑)을 무시해
     '떠난다' 버튼을 누른 손가락이 바로 아래 인게임 버튼에 관통 클릭되는 현상(ghost click)을 막는다 */
  if (EL.modalRoot && EL.modalRoot.firstChild) App.modalGuardUntil = performance.now() + 250;
  if (EL.modalRoot) { EL.modalRoot.innerHTML = ''; EL.modalRoot.style.pointerEvents = 'none'; }
  App.modal = null;
  App.touchFire = false;
  if (!fromHistory && modalHistPushed) {
    modalHistPushed = false;
    // 같은 틱에 다른 모달이 바로 열리면 그 history 항목을 그대로 쓰도록 취소할 수 있게 지연한다
    if (!histBackTimer) histBackTimer = setTimeout(() => {
      histBackTimer = null;
      if (modalHistPushed) return;
      modalHistIgnore++;
      try { history.back(); } catch (e) { modalHistIgnore = Math.max(0, modalHistIgnore - 1); }
    }, 0);
  }
}
function requestCloseModal() {
  if (!App.modal || !App.modal.closable) return;
  const oc = App.modal.onClose;
  if (oc && oc.keepOpen) { oc(); return; } // 모달을 다른 모달로 바로 교체(예: 강화 닫기 → 캠프로 복귀)
  closeModals();
  if (typeof oc === 'function') oc();
}
function modalOpen(type, onClose) {
  const closable = !!MODAL_CLOSE_TYPES[type];
  App.modal = { type: type || 'generic', closable, onClose: onClose || null };
  /* v2.6.0 모달이 열려 있는 동안 터치 조작 레이어(#touch)를 숨겨 — 모달 버튼(떠난다 등)과 우하단 상호작용 버튼이 겹치지 않는다 */
  document.body.classList.add('modalOpen');
  if (!closable) return;
  const m = EL.modalRoot ? EL.modalRoot.querySelector('.modal') : null;
  if (!m) return;
  let cx = m.querySelector('.closeX');
  if (!cx) {
    cx = document.createElement('button'); cx.className = 'closeX'; cx.dataset.testid = 'modalClose';
    cx.setAttribute('aria-label', '닫기'); cx.title = '닫기'; cx.textContent = '✕';
    m.appendChild(cx);
  } else if (!cx.dataset.testid) cx.dataset.testid = 'modalClose';
  cx.dataset.modalclose = '1';
  cx.onclick = (e) => { e.preventDefault(); e.stopPropagation(); requestCloseModal(); };
  const back = EL.modalRoot.querySelector('.modalBack');
  if (back) {
    back.addEventListener('pointerdown', (e) => { modalBackDownAt = (e.target === back) ? Date.now() : 0; });
    back.addEventListener('click', (e) => { if (e.target === back && Date.now() - modalBackDownAt < 1200) requestCloseModal(); });
  }
  if (!modalHistPushed) {
    if (histBackTimer) { clearTimeout(histBackTimer); histBackTimer = null; modalHistPushed = true; }
    else { try { history.pushState({ nrModal: 1 }, ''); modalHistPushed = true; } catch (e) { } }
  }
  if (!modalPopBound) {
    modalPopBound = true;
    window.addEventListener('popstate', () => {
      if (modalHistIgnore > 0) { modalHistIgnore--; return; } // 우리가 부른 history.back()의 메아리는 무시
      modalHistPushed = false;
      if (App.modal && App.modal.closable) {
        const oc = App.modal.onClose;
        closeModals(true);
        if (typeof oc === 'function') setTimeout(() => { if (!App.modal) oc(); }, 0);
      }
    });
  }
}

/* ---- unlock confirm ---- */
function openUnlockModal(id) {
  const c = CLASS_MAP[id];
  const m = openModal(`
    <h3>잠긴 생존자 해금</h3><div class="mSub">UNLOCK SURVIVOR</div>
    <div class="unlockBig"><canvas id="uCv" width="220" height="220"></canvas><div class="uName">${c.ko}</div><div class="uEn">${c.en}</div></div>
    <p style="text-align:center">${CLASS_COST} GEM을 지불하고 <b>${c.ko}</b>을(를) 해금할까?<br><small style="color:#a48c6f">보유: ${save.gems} GEM → ${save.gems - CLASS_COST} GEM</small></p>
    <div class="mBtns"><button class="ironBtn" data-testid="unlockCancel" onclick="closeModals();App.modal=null;renderLobby()"><span class="btnMain">취소</span></button>
    <button class="ironBtn purple" data-testid="unlockConfirm"><span class="btnMain">해금한다 (${CLASS_COST} GEM)</span></button></div>`);
  paintClassSprite($('uCv'), c, 'hero');
  m.querySelector('[data-testid="unlockConfirm"]').addEventListener('click', () => {
    if (unlockClass(id)) { App.curClass = id; closeModals(); toast(`${c.ko} 해금 완료!`, 'violet'); renderLobby(); }
  });
  modalOpen('unlock', () => { renderLobby(); });
}

/* ---- relic codex + synergy codex ---- */
function openCodex() {
  if (!Array.isArray(save.synergies)) save.synergies = [];
  if (!Array.isArray(save.blessings)) save.blessings = [];
  const synKnown = save.synergies.length;
  const blKnown = save.blessings.length;
  const m = openModal(`
    <button class="closeX" data-testid="codexClose">✕</button>
    <h3>도감</h3><div class="mSub">CODEX · 유물 ${save.codex.length}/${RELICS.length} · 시너지 ${synKnown}/${SYNERGIES.length} · 축복 ${blKnown}/${BLESSINGS.length} · 무기 ${WT_IDS.length}종</div>
    <div class="codexTabs"><button class="codexTab on" data-testid="codexTabRelic">유물 도감</button><button class="codexTab" data-testid="codexTabSyn">시너지 도감 ${synKnown}/${SYNERGIES.length}</button><button class="codexTab" data-testid="codexTabBless">축복 도감 ${blKnown}/${BLESSINGS.length}</button><button class="codexTab" data-testid="codexTabWeapon">무기 ${WT_IDS.length}종</button></div>
    <div id="codexPaneRelic">
      <p style="text-align:center;font-size:12.5px;color:#a48c6f">한 번도 먹어보지 않은 유물은 <b>???</b> 실루엣으로 남는다. 먹어야만 이름과 효과가 기록된다.</p>
      <div id="codexGrid"></div><div class="codexInfo" id="codexInfo">유물을 눌러 설명을 확인하라.</div>
    </div>
    <div id="codexPaneSyn" class="hidden">
      <p style="text-align:center;font-size:12.5px;color:#a48c6f">특정 유물 조합(2~4종)과 <b>장비 조건</b>(특정 무기·저주 무기·3슬롯 가득)을 갖추면 자동으로 발동하는 시너지. 한 번이라도 발동하면 영구히 기록된다.</p>
      <div id="synGrid"></div><div class="codexInfo" id="synInfo">시너지를 눌러 조합과 효과를 확인하라.</div>
    </div>
    <div id="codexPaneWeapon" class="hidden">
      <p style="text-align:center;font-size:12.5px;color:#a48c6f">근거리 · 중거리 · 원거리 3분류 <b>${WT_IDS.length}종 무기</b>. 다크 아이콘과 스탯·특성을 확인하라.</p>
      <div id="weaponCodex"></div><div class="codexInfo" id="weaponInfo">무기를 눌러 스탯과 특성을 확인하라.</div>
    </div>
    <div id="codexPaneBless" class="hidden">
      <p style="text-align:center;font-size:12.5px;color:#a48c6f">층 보스 처치 후 세 가지 중 하나를 고르는 <b>보스의 축복 ${BLESSINGS.length}종</b>. 최대 3종류까지 장착(교체 불가) · 같은 축복은 최대 Lv.3 중첩. 한 번이라도 얻으면 영구히 기록된다.</p>
      <div id="blessGrid" data-testid="codexBlessGrid"></div><div class="codexInfo" id="blessInfo">축복을 눌러 정확한 효과를 확인하라.</div>
    </div>`);
  const grid = m.querySelector('#codexGrid');
  RELICS.forEach(r => {
    const un = save.codex.indexOf(r.id) >= 0;
    const cell = document.createElement('div'); cell.className = 'codexCell' + (un ? '' : ' locked'); cell.dataset.relic = r.id;
    cell.innerHTML = `<canvas width="92" height="92"></canvas><div class="cxName">${un ? r.ko : '???'}</div>${un ? `<div class="cxDesc">${r.desc}</div>` : ''}`;
    paintRelicIcon(cell.querySelector('canvas'), un ? r.id : pick(RELICS).id, !un);
    if (un) paintRelicIcon(cell.querySelector('canvas'), r.id, false);
    cell.addEventListener('click', () => {
      m.querySelector('#codexInfo').innerHTML = un ? `<b>${r.ko}</b> — ${r.desc}` : `<b>???</b> — 아직 먹어보지 못한 유물이다. 어딘가의 상자나 방에서 발견될지도 모른다.`;
    });
    grid.appendChild(cell);
  });
  const sgrid = m.querySelector('#synGrid');
  SYNERGIES.forEach(s => {
    const kn = save.synergies.indexOf(s.id) >= 0;
    const names = (typeof synergyReqText === 'function') ? synergyReqText(s) : s.relics.map(id => RELIC_MAP[id].ko).join(' + ');
    const cell = document.createElement('div'); cell.className = 'codexCell synCell' + (kn ? '' : ' locked'); cell.dataset.synergy = s.id;
    cell.innerHTML = kn
      ? `<div class="synIco">${s.icon || '✦'}</div><div class="cxName">${s.ko}</div><div class="cxDesc">${names}</div><div class="cxDesc">${s.desc}</div>`
      : `<div class="synIco">?</div><div class="cxName">???</div><div class="cxDesc">??? + ???</div>`;
    cell.addEventListener('click', () => {
      m.querySelector('#synInfo').innerHTML = kn
        ? `<b>${s.icon || '✦'} ${s.ko}</b> <small style="color:#b69ed6">(${names})</small><br>${s.desc}`
        : `<b>???</b> — 아직 발동해보지 못한 시너지다. ??? + ??? 조합을 갖추면 발동한다.`;
    });
    sgrid.appendChild(cell);
  });
  /* v2.0 무기 도감 18종 — 근·중·원 3분류, 다크 아이콘·스탯·특성 표시 */
  const wgrid = m.querySelector('#weaponCodex');
  ['melee', 'mid', 'long'].forEach(cat => {
    const list = WT_IDS.filter(t => WTYPES[t].cat === cat);
    const head = document.createElement('div'); head.className = 'wpnCatHead'; head.dataset.cat = cat; head.textContent = `${CAT_KO[cat]} · ${list.length}종`;
    wgrid.appendChild(head);
    const row = document.createElement('div'); row.className = 'wpnCatRow'; wgrid.appendChild(row);
    list.forEach(t => {
      const W = WTYPES[t];
      const cell = document.createElement('div'); cell.className = 'codexCell wpnCell'; cell.dataset.weapon = t; cell.dataset.cat = cat;
      cell.innerHTML = `<canvas width="92" height="92"></canvas><div class="cxName">${W.ko}</div><div class="cxDesc">${W.en}</div><div class="cxDesc wpnStats">피해 ${W.dmg} · 주기 ${W.cd}s · 사거리 ${W.range}</div>`;
      paintWeaponIcon(cell.querySelector('canvas'), mkWeapon(t, 0, null));
      cell.addEventListener('click', () => {
        const extra = [];
        if (W.mag != null) extra.push(`탄창 ${W.mag} · 재장전 ${W.reload}s`);
        if (W.pellets) extra.push(`산탄 ${W.pellets}발`);
        if (W.bolts) extra.push(`탄 ${W.bolts}발`);
        if (W.pierce) extra.push(W.pierce >= 90 ? '다중 관통' : `관통 ${W.pierce}`);
        if (W.homing) extra.push('유도탄');
        if (W.bounce) extra.push(`튕김 ${W.bounce}회`);
        if (W.pull) extra.push('끌어당김');
        /* v2.4.0 신규 무기 특성 */
        if (W.bleed) extra.push('출혈 부여');
        if (W.burn) extra.push('연소 부여');
        if (W.ember) extra.push('불티 장판 2초');
        if (W.chain) extra.push(`연쇄 ${W.chain}`);
        if (W.leech) extra.push('소량 흡혈');
        if (W.grow) extra.push('관통 · 음파 확장');
        if (W.deflectMax) extra.push(`패링 ${W.deflectMax === 999 ? '무제한' : W.deflectMax}`);
        if (W.twinWield) extra.push('양손 착용');
        if (W.smashEvery) extra.push(`${W.smashEvery}타째 강타`);
        if (W.gatling) extra.push('연사 중 이동 -22%');
        /* v2.5.3 신규 무기 특성 */
        if (W.boomerang) extra.push(W.spinBack >= 0.3 ? '왕복 2타 · 0.3초 회전 후 회수' : '왕복 2타 부메랑 회수');
        if (W.curve) extra.push('곡선 궤적');
        if (W.stun) extra.push(`기절 ${Math.round((W.stunChance || 0.55) * 100)}% · ${W.stun}s`);
        if (W.critBonus) extra.push(`치명타 +${Math.round(W.critBonus * 100)}%`);
        if (W.chainStage) extra.push('사슬 2단 타격');
        /* v2.5.4 신규 무기 특성 */
        if (W.sweetArc) extra.push(`중앙선(±${(W.sweetArc * 180 / Math.PI).toFixed(1)}°) 적중 시 피해 +${Math.round((W.sweetMul - 1) * 100)}% · 치명타 데미지 +${Math.round((W.sweetCritAdd || 0) * 100)}% · 진홍 X자 섬광`);
        /* v2.5.6 신규 무기 특성 */
        if (W.shieldBreak) extra.push('방패 무시 관통');
        if (W.sonic) extra.push('소닉 충격파 고리 2겹');
        if (W.comboStep && W.comboThrust) extra.push(`${W.comboStep}연격 콤보(3타 찌르기 사거리 ${W.comboThrust.range} · 피해 ${W.comboThrust.mul}배)`);
        m.querySelector('#weaponInfo').innerHTML = `<b>${W.ko}</b> <small style="color:#b69ed6">${CAT_KO[W.cat]} · ${W.en}</small><br>피해 <b>${W.dmg}</b> · 공격주기 <b>${W.cd}s</b> · 사거리 <b>${W.range}</b>${extra.length ? ' · ' + extra.join(' · ') : ''}<br>${W.desc}`;
      });
      row.appendChild(cell);
    });
  });
  /* v2.2 축복 도감 12종 */
  const bgrid = m.querySelector('#blessGrid');
  BLESSINGS.forEach(b => {
    const kn = save.blessings.indexOf(b.id) >= 0;
    const cell = document.createElement('div'); cell.className = 'codexCell blessCell' + (kn ? '' : ' locked'); cell.dataset.bless = b.id;
    cell.innerHTML = kn
      ? `<canvas width="92" height="58" style="width:92px;height:58px"></canvas><div class="cxName" style="color:${b.col}">${b.ko}</div><div class="cxDesc">${b.effect}</div>`
      : `<div class="synIco">?</div><div class="cxName">???</div><div class="cxDesc">층 보스를 처치해 얻으면 공개된다</div>`;
    if (kn) paintBlessIcon(cell.querySelector('canvas'), b.id);
    cell.addEventListener('click', () => {
      m.querySelector('#blessInfo').innerHTML = kn ? `<b style="color:${b.col}">${b.ko}</b> <small style="color:#b69ed6">${b.en}</small><br>${b.effect}` : `<b>???</b> — 아직 얻어보지 못한 축복이다. 층 보스를 쓰러뜨리면 세 가지 중 하나를 고를 수 있다.`;
    });
    bgrid.appendChild(cell);
  });
  const tabR = m.querySelector('[data-testid="codexTabRelic"]'), tabS = m.querySelector('[data-testid="codexTabSyn"]'), tabW = m.querySelector('[data-testid="codexTabWeapon"]'), tabB = m.querySelector('[data-testid="codexTabBless"]');
  const paneR = m.querySelector('#codexPaneRelic'), paneS = m.querySelector('#codexPaneSyn'), paneW = m.querySelector('#codexPaneWeapon'), paneB = m.querySelector('#codexPaneBless');
  const showTab = (which) => {
    [tabR, tabS, tabW, tabB].forEach(t => t.classList.remove('on'));
    [paneR, paneS, paneW, paneB].forEach(p => p.classList.add('hidden'));
    if (which === 'weapon') { tabW.classList.add('on'); paneW.classList.remove('hidden'); }
    else if (which === 'syn') { tabS.classList.add('on'); paneS.classList.remove('hidden'); }
    else if (which === 'bless') { tabB.classList.add('on'); paneB.classList.remove('hidden'); }
    else { tabR.classList.add('on'); paneR.classList.remove('hidden'); }
  };
  tabR.addEventListener('click', () => showTab('relic'));
  tabS.addEventListener('click', () => showTab('syn'));
  tabW.addEventListener('click', () => showTab('weapon'));
  tabB.addEventListener('click', () => showTab('bless'));
  m.querySelector('[data-testid="codexClose"]').addEventListener('click', () => { requestCloseModal(); });
  modalOpen('codex');
}

/* ---- v2.2 보스의 축복 3택 — 층 보스 처치 직후 등장. 선택을 마쳐야 계단(then)이 열린다 ---- */
/* v2.2.2 — 선택 불가 버그 원천 차단:
   · 열리기 전에 시작된 누름(보스 처치 탭)의 꼬리 클릭·직후 연타로 카드가 저절로 골라지지 않게(모달 열림 직후 0.22초 잠금)
   · click 뿐 아니라 가벼운 touchend 탭도 선택으로 인정(스크롤/지터로 브라우저 click이 씹혀도 선택됨)
   · picked 1회 실행 가드(터치 탭 + 호환 click 중복 방지)
   · 아이콘 그리기 예외가 리스너 부착을 막지 않고, applyBlessing/ then 이 예외를 내도 모달은 반드시 닫힌다 */
const BLESSING_ARM_MS = 420;
const BLESSING_TAP_SLOP = 12;
/* v2.4.0 보스의 축복 3택 — 최대 3종류 장착(교체 불가) · 같은 축복은 최대 Lv.3 중첩.
   · 이미 보유한 축복이 후보에 뜨면 Lv.X→Lv.Y 중첩 배지 표시 · 3슬롯 가득 후에는 보유 축복(중첩 가능)만 등장
   · 속임수 주사위(rigged_dice) 보유 시 층당 1회 리롤 버튼 제공
   · v2.2.2 선택 불가 버그 방지(꼬리 클릭 차단·열림 직후 0.42초 잠금·touchend 탭 인정·picked 1회 가드) 유지 */
function openBlessingModal(choices, then) {
  if (App.modal && App.modal.type === 'blessing' && EL.modalRoot && EL.modalRoot.querySelector('.modal.blessing')) return; // 중복 오픈 방지
  const _tt = $('toast'); if (_tt) _tt.innerHTML = '';
  const ids = (choices || []).filter(id => BLESSING_MAP[id]);
  if (!ids.length) { if (typeof then === 'function') then(); return; }
  const maxN = (typeof BLESS_MAX !== 'undefined') ? BLESS_MAX : 3, maxS = (typeof BLESS_MAX_STACK !== 'undefined') ? BLESS_MAX_STACK : 3;
  if (!run.blessStacks || typeof run.blessStacks !== 'object') { run.blessStacks = {}; (run.blessings || []).forEach(k => { if (!run.blessStacks[k]) run.blessStacks[k] = 1; }); }
  if (!run.rerolls || typeof run.rerolls !== 'object') run.rerolls = { blessingFloor: -1, eventFloor: -1 };
  const ownedN = (run.blessings || []).length;
  const cards = ids.map((id, i) => {
    const b = BLESSING_MAP[id];
    const cur = (typeof blessLv === 'function') ? blessLv(id) : ((run.blessings || []).indexOf(id) >= 0 ? 1 : 0);
    const nextLv = cur ? Math.min(maxS, cur + 1) : 1;
    const eff = (typeof blessingEffectText === 'function') ? blessingEffectText(id, nextLv) : b.effect;
    const stackTxt = cur ? `보유 Lv.${cur}/${maxS} → Lv.${nextLv}/${maxS} 중첩` : `새 축복 · Lv.1/${maxS}`;
    return `<button type="button" class="blessCard${cur ? ' owned' : ''}" data-bless="${b.id}" data-cur="${cur}" data-next="${nextLv}" data-testid="blessing-${i}" style="--bcol:${b.col}">
      <span class="blessFrame"><canvas width="176" height="112"></canvas><span class="blessStack${cur ? ' owned' : ''}" data-testid="blessingStack-${i}">${cur ? `Lv.${cur} → Lv.${nextLv}` : `Lv.1/${maxS}`}</span></span>
      <span class="blessName" style="color:${b.col}">${b.ko}</span>
      <span class="blessEn">${b.en}</span>
      <span class="blessEff">${eff}</span>
      <span class="blessPick">${cur ? `중첩 Lv.${nextLv} 선택` : '선 택'}</span>
    </button>`;
  }).join('');
  const canReroll = (typeof hasRelic === 'function' && hasRelic('rigged_dice') && run.rerolls.blessingFloor !== run.floor);
  const fullNote = ownedN >= maxN ? `<p style="text-align:center;font-size:12px;color:#ffb06a">3슬롯 가득 — 이미 보유한 축복 중 Lv.3 미만만 중첩으로 등장한다 (교체 불가)</p>` : '';
  const m = openModal(`
    <div class="blessHead"><div class="blessSkull">☠</div><h3>보스의 축복</h3><div class="mSub">BOSS BLESSING · 세 가지 축복 중 하나를 고른다</div></div>
    <div class="bloodRule"></div>
    <p style="text-align:center;font-size:13px;color:#d8c4a4"><b style="color:#ffd76b" data-testid="blessOwned">보유 중인 축복 (${ownedN}/${maxN})</b> — 최대 3종류까지 장착 · 한 번 고른 축복은 <b>교체 불가</b> · 같은 축복은 <b>Lv.${maxS}까지 중첩</b>되어 효과가 배율 상승한다.</p>
    ${fullNote}
    <div class="blessGrid" data-testid="blessingGrid">${cards}</div>
    ${canReroll ? `<div class="blessRerollRow"><button type="button" class="ironBtn small goldReroll" data-testid="blessReroll"><span class="btnMain">🎲 리롤 (층당 1회)</span><span class="btnSub">속임수 주사위 — 후보 3장을 다시 뽑는다</span></button></div>` : ''}`, 'blessing');
  modalOpen('blessing');
  const openedAt = performance.now();
  let picked = false;
  const cardEls = Array.prototype.slice.call(m.querySelectorAll('.blessCard'));
  const finishPick = (el, ev) => {
    if (picked || !el) return;
    if (ev && ev.isTrusted) {
      // ① 모달이 열리기 전에 시작된 누름(보스 처치 탭)이 만든 클릭은 무시
      if (lastPointerDownAt && lastPointerDownAt < openedAt) return;
      // ② 열린 직후 연타로 카드가 눌리지 않게 잠깐 잠금
      if (performance.now() - openedAt < BLESSING_ARM_MS) return;
    }
    picked = true;
    const id = el.dataset.bless;
    try { applyBlessing(id); } catch (err) { if (typeof console !== 'undefined' && console.warn) console.warn('blessing apply error', err); }
    // 어떤 경우에도 모달을 닫고 계단(then)을 연다 — 영구 잠금 방지
    closeModals(); App.modal = null;
    if (typeof then === 'function') { try { then(); } catch (err) { if (typeof console !== 'undefined' && console.warn) console.warn('blessing then error', err); } }
    try { updateHud(); } catch (err) { }
  };
  cardEls.forEach((el) => {
    let tStart = null;
    el.addEventListener('click', (e) => { finishPick(el, e); });
    el.addEventListener('touchstart', (e) => {
      const t = e.changedTouches && e.changedTouches[0];
      tStart = t ? { x: t.clientX, y: t.clientY, id: t.identifier, moved: false } : null;
    }, { passive: true });
    el.addEventListener('touchmove', (e) => {
      if (!tStart) return;
      let t = null;
      for (let i = 0; i < e.changedTouches.length; i++) if (e.changedTouches[i].identifier === tStart.id) { t = e.changedTouches[i]; break; }
      if (t && Math.hypot(t.clientX - tStart.x, t.clientY - tStart.y) > BLESSING_TAP_SLOP) tStart.moved = true;
    }, { passive: true });
    el.addEventListener('touchend', (e) => {
      const ts = tStart; tStart = null;
      if (!ts || ts.moved) return;                      // 스와이프 스크롤은 선택이 아니다
      const t = e.changedTouches && e.changedTouches[0];
      if (t && Math.hypot(t.clientX - ts.x, t.clientY - ts.y) > BLESSING_TAP_SLOP) return;
      finishPick(el, e);
    }, { passive: true });
    el.addEventListener('touchcancel', () => { tStart = null; }, { passive: true });
  });
  const rerollBtn = m.querySelector('[data-testid="blessReroll"]');
  if (rerollBtn) rerollBtn.addEventListener('click', (e) => {
    e.preventDefault(); e.stopPropagation();
    if (picked || run.rerolls.blessingFloor === run.floor) return;
    picked = true;
    run.rerolls.blessingFloor = run.floor;
    let fresh = rollBlessingChoices(3);
    for (let a = 0; a < 6 && fresh.length && fresh.slice().sort().join(',') === ids.slice().sort().join(','); a++) fresh = rollBlessingChoices(3);
    closeModals(); App.modal = null;
    try { sfx('relic'); } catch (err) { }
    openBlessingModal(fresh, then);
  });
  // 아이콘은 리스너를 모두 단 뒤에 그린다 — 아이콘 예외가 선택 자체를 막지 않게
  cardEls.forEach((el) => { try { paintBlessIcon(el.querySelector('canvas'), el.dataset.bless); } catch (err) { } });
  const mb = m.querySelector('.mBody'); if (mb) mb.scrollTop = 0;
}

/* ---- v1.3 인런 보유 유물 · 활성 시너지 즉시 확인 (v2.2: [내 빌드] 통합 확인창으로 확장) ---- */
function relicTipHtml() {
  if (!player) return '';
  const syns = (typeof activeSynergies === 'function') ? activeSynergies() : [];
  const head = `<div class="rtHead">보유 유물 ${player.relics.length}종 · 활성 시너지 ${syns.length}종</div>`;
  const synHtml = syns.map(s => `<div class="rtRow" style="color:#e0c8ff"><b>${s.icon || '✦'} ${s.ko}</b> — ${s.desc}</div>`).join('');
  const relHtml = player.relics.length
    ? player.relics.map(id => { const r = RELIC_MAP[id]; return `<div class="rtRow"><b>${r.ko}</b> — ${r.desc}</div>`; }).join('')
    : `<div class="rtRow" style="color:#a48c6f">아직 가진 유물이 없다.</div>`;
  return head + synHtml + relHtml;
}
function renderRelicTip() { const tip = $('relicTip'); if (tip) tip.innerHTML = relicTipHtml(); }
function openBuildModal() {
  if (!player) return;
  const owned = player.relics, syns = activeSynergies();
  const bless = (run && run.blessings) ? run.blessings.slice() : [];
  const maxB = (typeof BLESS_MAX !== 'undefined') ? BLESS_MAX : 3;
  const blessHtml = `<div class="bdSec"><div class="bdHead" data-testid="buildBlessHead">🎲 보유 중인 축복 (${bless.length}/${maxB}) <small style="color:#a48c6f;font-size:10.5px">교체 불가 · 같은 축복 최대 Lv.${(typeof BLESS_MAX_STACK !== 'undefined') ? BLESS_MAX_STACK : 3} 중첩</small></div>${
    bless.length ? `<div class="bdBlessGrid" data-testid="buildBlessings">${bless.map(id => {
      const b = BLESSING_MAP[id], lv = (typeof blessLv === 'function') ? blessLv(id) : 1;
      const eff = (typeof blessingEffectText === 'function') ? blessingEffectText(id, lv) : b.effect;
      return `<div class="bdBlessItem" data-bless="${id}" data-lv="${lv}" data-testid="buildBless-${id}" style="--bcol:${b.col}"><canvas width="132" height="84"></canvas><div class="bdBlessTxt"><b style="color:${b.col}">${b.ko} <span class="bdLv" data-testid="buildBlessLv-${id}">Lv.${lv}/${(typeof BLESS_MAX_STACK !== 'undefined') ? BLESS_MAX_STACK : 3}</span></b><span>${eff}</span></div></div>`;
    }).join('')}</div>` : `<p class="bdEmpty">아직 얻은 보스의 축복이 없다. 층 보스를 쓰러뜨리면 세 가지 축복 중 하나를 고를 수 있다.</p>`}</div>`;
  const synHtml = syns.length ? `<div class="rqSyn" data-testid="rqSynergies"><div class="rqSynHead">✦ 활성 시너지 ${syns.length}종</div>${syns.map(s => `<div class="rqSynItem" data-testid="rqSyn-${s.id}"><b>${s.icon || '✦'} ${s.ko}</b> <small>(${(typeof synergyReqText === 'function') ? synergyReqText(s) : s.relics.map(id => RELIC_MAP[id].ko).join(' + ')})</small><br>${s.desc}</div>`).join('')}</div>` : '';
  const body = owned.length
    ? `<div id="relicQuickGrid">${owned.map(id => { const r = RELIC_MAP[id]; return `<div class="rqItem" data-relic="${id}" data-testid="rq-${id}"><canvas width="64" height="64"></canvas><div class="rqTxt"><b>${r.ko}</b><span>${r.desc}</span></div></div>`; }).join('')}</div>`
    : `<p class="bdEmpty">아직 가진 유물이 없다. 상자·유물 제단·중간보스를 노려라.</p>`;
  const mods = (run && run.eventMods && run.eventMods.dmg) ? `<div class="bdMods">기묘 이벤트 보정 — 피해 +${Math.round(run.eventMods.dmg * 100)}%</div>` : '';
  /* v2.6.1 욕망의 화신 고유 패시브 「탐욕의 저울」 — 내 빌드 창에도 현재 코인 스택 반영 */
  const clsPassive = (player.cls === 'desire_avatar' && typeof desireGreedStacks === 'function') ? `<div class="bdMods" data-testid="buildPassive">⚖️ 탐욕의 저울 — 보유 코인 ${run.coins} · 피해 +${Math.round(desireGreedStacks() * 6)}% (${desireGreedStacks()}/8스택 · 코인 50개당 +6%, 최대 +48%)</div>` : ''
    + (player.cls === 'nameless_knight' && typeof oathPassiveActive === 'function' ? `<div class="bdMods" data-testid="buildPassive">🛡️ 이뤄지지 못한 기사도 — ${oathPassiveActive() ? '발동 중' : '대기'} (체력 ${Math.round(player.hp / player.maxHp * 100)}% · 반경 220px 파티원 ${oathPartyNear() ? '있음' : '없음'}) · 받는 피해 -10% · 치명타 확률 +15%</div><div class="bdMods" data-testid="buildOathSword">⚔ 서약의 강철검 ${typeof oathSwordTier === 'function' ? oathSwordTier() : 1}단계 · ${typeof oathTierName === 'function' ? oathTierName() : ''} — 연마 XP ${run.swordXp || 0}/${typeof oathNextXpNeed === 'function' && oathNextXpNeed() != null ? oathNextXpNeed() : 'MAX'} · 교체 불가(분해 시 연마 흡수)</div>` : '');
  const m = openModal(`
    <h3>📜 내 빌드</h3><div class="mSub">MY BUILD · 축복 ${bless.length}/${maxB} · 유물 ${owned.length}/${RELICS.length} · 시너지 ${syns.length}/${SYNERGIES.length}</div>
    ${clsPassive}${mods}${blessHtml}
    <div class="bdSec"><div class="bdHead">🕯️ 유물 ${owned.length}종 · 활성 시너지 ${syns.length}종</div>${synHtml}${body}</div>
    <div class="mBtns"><button class="ironBtn small" data-testid="buildClose"><span>닫기</span></button></div>`, 'relics build');
  m.querySelectorAll('.bdBlessItem canvas').forEach(cv => paintBlessIcon(cv, cv.parentElement.dataset.bless));
  m.querySelectorAll('.rqItem canvas').forEach(cv => paintRelicIcon(cv, cv.parentElement.dataset.relic, false));
  m.querySelector('[data-testid="buildClose"]').addEventListener('click', () => requestCloseModal());
  modalOpen('relics');
}
function openRelicQuickModal() { if (typeof openBuildModal === 'function') openBuildModal(); }
/* v2.5.5 시너지 칩·압축 배지 탭/클릭 → 유물·시너지 상세 창(내 빌드). 다른 모달이 열려 있으면 무시 */
function openRelicSheet() { if (App.modal) return; if (typeof openBuildModal === 'function') openBuildModal(); }

/* ---- v2.2 기묘 이벤트 선택 모달 ---- */
function openEventModal(o) {
  if (!o || o.used) return;
  const ev = EVENT_MAP[o.evId]; if (!ev) return;
  const need = ev.id === 'greed_scale' ? (run.coins < 50) : ev.id === 'bleeding_altar' ? (run.coins < 90) : false;
  if (!run.rerolls || typeof run.rerolls !== 'object') run.rerolls = { blessingFloor: -1, eventFloor: -1 };
  const canReroll = (typeof hasRelic === 'function' && hasRelic('rigged_dice') && run.rerolls.eventFloor !== run.floor);
  const rerollBtn = canReroll ? `<button class="ironBtn small goldReroll" data-testid="eventReroll"><span class="btnMain">🎲 리롤 (층당 1회)</span><span class="btnSub">속임수 주사위 — 다른 이벤트로 바꾼다</span></button>` : '';
  const m = openModal(`
    <h3>${ev.glyph} ${ev.ko}</h3><div class="mSub">${ev.en} · STRANGE ENCOUNTER</div>
    <div class="mIconRow"><div class="eventGlyph" style="--ecol:${ev.col}">${ev.glyph}</div></div>
    <p style="text-align:center">${ev.desc}</p>
    <div class="mStatRow">
      <div class="mStat">보유 코인<b>${run.coins}</b></div>
      <div class="mStat">HP<b>${Math.max(0, Math.round(player.hp))}/${player.maxHp}</b></div>
      <div class="mStat">공포<b>${Math.round(player.fear)}%</b></div>
      <div class="mStat">광기<b>${Math.round(player.madness)}%</b></div>
    </div>
    <p style="text-align:center;font-size:13px;color:#ffd8a0"><b>${ev.accept}</b> — ${ev.acceptSub}</p>
    ${need ? '<p style="text-align:center;font-size:12px;color:#ff8a80">코인이 부족해 이 선택지는 고를 수 없다.</p>' : ''}
    <div class="mBtns">
      <button class="ironBtn purple" data-testid="eventAccept" ${need ? 'disabled' : ''}><span class="btnMain">${ev.accept}</span><span class="btnSub">${ev.acceptSub}</span></button>
      <button class="ironBtn" data-testid="eventDecline"><span class="btnMain">${ev.decline}</span><span class="btnSub">아무 일도 일어나지 않는다</span></button>
      ${rerollBtn}
    </div>`, 'event');
  m.querySelector('[data-testid="eventDecline"]').addEventListener('click', () => {
    o.used = true; closeModals(); App.modal = null; toast(`${ev.ko} — 그냥 지나쳤다`, 'violet'); updateHud();
  });
  m.querySelector('[data-testid="eventAccept"]').addEventListener('click', () => {
    const res = applyEvent(ev.id, o);
    if (!res.ok) return;
    closeModals(); App.modal = null;
    toast(res.msg, res.kind || 'gold');
    addText(player.x, player.y - 96, ev.ko, ev.col, true);
    updateHud();
  });
  const rb = m.querySelector('[data-testid="eventReroll"]');
  if (rb) rb.addEventListener('click', () => {
    if (run.rerolls.eventFloor === run.floor) return;
    run.rerolls.eventFloor = run.floor;
    const pool = EVENTS.filter(e => e.id !== o.evId);
    const nev = pool[Math.floor(Math.random() * pool.length)] || ev;
    o.evId = nev.id; o.seed = Math.random() * 9;
    closeModals(); App.modal = null;
    toast(`🎲 속임수 주사위 — 이벤트가 「${nev.ko}」(으)로 바뀌었다`, 'violet');
    sfx('relic');
    openEventModal(o);
  });
  modalOpen('event');
}

/* ---- doors ---- */
function openDoorsModal() {
  if (!run || !run.doors) return;
  const isBossNext = run.doors.length === 1 && run.doors[0].type === 'boss';
  const isMiniNext = run.doors.length === 1 && run.doors[0].type === 'miniboss';
  const nDoor = run.doors.length;
  const many = nDoor >= 4 ? '4갈래' : '3갈래';
  const m = openModal(`
    <button class="closeX" data-testid="doorsClose" title="방 둘러보기">✕</button>
    <h3>${isBossNext ? '층 보스의 문' : isMiniNext ? '중간보스의 문' : `앞쪽 ${many} 문`}</h3><div class="mSub">CHOOSE YOUR PATH · 되돌아갈 수 없다</div>
    <p style="text-align:center">${isBossNext ? '이 문 너머에는 이 층의 주인이 기다린다.' : isMiniNext ? '층의 절반 — 강력한 수문장이 기다린다. 처치하면 유물·고등급 무기·GEM을 확정 획득한다.' : `${nDoor >= 4 ? '넷' : '셋'} 중 어느 문으로든 넘어가면 <b style="color:#ff7a70">뒤쪽 문은 영구히 봉쇄된다.</b> 방 종류를 보고 선택하라.`}</p>
    <div id="doorCards">${run.doors.map((d, i) => `
      <div class="doorCard ${ROOMS[d.type].tag}" data-testid="door-${i}" data-door="${i}" data-type="${d.type}">
        <span class="dTag">${ROOMS[d.type].en}</span>
        <canvas width="150" height="150"></canvas>
        <div class="dName">${ROOMS[d.type].ko}</div>
        <div class="dDesc">${ROOMS[d.type].desc}</div>
      </div>`).join('')}</div>
    <div class="mBtns"><button class="ironBtn small" data-testid="doorsCloseBtn"><span>방 둘러보기 (닫기)</span></button></div>`, nDoor >= 4 ? 'doors four' : 'doors');
  run.doors.forEach((d, i) => {
    const card = m.querySelector(`[data-door="${i}"]`);
    paintDoorIcon(card.querySelector('canvas'), d.type);
    card.addEventListener('click', () => chooseDoor(i));
  });
  m.querySelector('[data-testid="doorsClose"]').addEventListener('click', () => { requestCloseModal(); });
  m.querySelector('[data-testid="doorsCloseBtn"]').addEventListener('click', () => { requestCloseModal(); });
  modalOpen('doors');
}

/* ---- red warning ---- */
function openWarnModal(door) {
  const info = ROOMS[door.type];
  const nextLabel = door.type === 'boss' ? `${run.floor}층 보스` : (run.depth + 1) + '번째 방';
  const m = openModal(`
    <h3>넘어가면 더 이상<br>돌아올 수 없다</h3><div class="mSub">NO RETURN · 되돌아갈 길은 봉쇄된다</div>
    <div class="bloodRule"></div>
    <p style="text-align:center;font-size:16px;color:#ffd8cf">선택한 문 — <b style="color:#ffe1a0">${info.ko} (${info.en})</b></p>
    <p style="text-align:center">${info.desc}</p>
    <p style="text-align:center;color:#ff8a80;font-size:13px">지금 서 있는 방의 뒤쪽 문은 영구히 봉쇄되고, 공포·광기·횃불은 그대로 다음 방으로 이어진다.</p>
    <div class="mBtns"><button class="ironBtn" data-testid="warnCancel"><span class="btnMain">돌아간다</span></button>
    <button class="ironBtn blood" data-testid="warnConfirm"><span class="btnMain">문을 열고 넘어간다</span><span class="btnSub">${nextLabel}</span></button></div>`, 'warn');
  m.querySelector('[data-testid="warnCancel"]').addEventListener('click', () => { requestCloseModal(); });
  m.querySelector('[data-testid="warnConfirm"]').addEventListener('click', () => { closeModals(); confirmDoor(door.idx); });
  modalOpen('warn');
}

/* ---- weapon compare ---- */
function weaponCardHtml(w, label, found) {
  if (!w) return `<div class="wcard" style="border-style:dashed;opacity:.7"><div class="wHead">${label}</div><div class="wName">비어 있음</div><div class="wDesc" style="padding:20px 0">어떤 무기든 담을 수 있다.</div></div>`;
  const s = wStats(w), R = RARITY[w.rarity];
  const cs = w.curse ? CURSES[w.curse] : null;
  const extra = [];
  if (s.mag) extra.push(`탄창 ${s.mag}발 · 재장전 ${s.reload}s`);
  if (s.pierce) extra.push(`관통 ${s.pierce}`);
  if (s.pellets) extra.push(`산탄 ${s.pellets}발`);
  if (s.homing) extra.push('유도');
  if (s.pull) extra.push('끌어당김');
  if (s.bounce) extra.push(`튕김 ${s.bounce}회`);
  if (s.bolts) extra.push(`${s.bolts}갈래`);
  const tagCol = { r0: '#a9adb5', r1: '#d6e2f2', r2: '#ff8274', r3: '#c59bff' }[R.tag];
  return `<div class="wcard ${found ? 'found' : ''}" style="border-color:${R.col}">
      <div class="wHead">${label}</div>
      <canvas width="150" height="150"></canvas>
      <div class="wName" style="color:${tagCol}">${wFullName(w)}</div>
      <div class="wStats">피해 <b>${s.dmg}</b> · 연사 <b>${(1 / s.cd).toFixed(1)}</b>/s<br>사거리 <b>${s.range}</b> · ${CAT_KO[s.cat]}<br><span style="color:#9c8870">${extra.join(' · ') || s.desc}</span></div>
      ${cs ? `<span class="wTag" style="color:${cs.col};border-color:${cs.col}">[${cs.ko}]</span><div class="wDesc">${cs.desc}</div>` : `<div class="wDesc">${s.desc}</div>`}
    </div>`;
}
function openWeaponModal(p) {
  const fw = p.weapon;
  /* v2.6.2 무명의 노기사 — 전용 검 고정(교체 불가): 발견한 무기는 분해해 연마 XP + 코인으로 흡수 */
  if (player && player.cls === 'nameless_knight' && typeof OATH_SWORD_CFG !== 'undefined') {
    const r = clamp(fw.rarity | 0, 0, 3), xp = OATH_SWORD_CFG.dismantleXp[r], coin = OATH_SWORD_CFG.dismantleCoin[r];
    const ot = oathSwordTier(), need = oathNextXpNeed();
    const m = openModal(`
      <h3>무기 분해 · 연마 흡수</h3><div class="mSub">OATH STEEL SWORD · 교체 불가 — 연마 XP로 환원</div>
      <p style="text-align:center;font-size:13px;color:#dfe9f2">무명의 노기사는 <b>서약의 강철검</b> 한 자루만 쓴다. 주운 무기는 베어 부숴 <b>연마 XP +${xp} · 코인 +${coin}</b>로 흡수한다.</p>
      <div class="wcmp">${weaponCardHtml(fw, 'FOUND · 발견', true)}${weaponCardHtml(player.weapons[0], 'MY OATH · 내 검', false)}</div>
      <div class="bdMods" data-testid="oathAbsorbInfo">현재 ${ot}단계 · ${oathTierName(ot)} — 연마 XP ${run.swordXp || 0}${need == null ? ' (MAX)' : ' / ' + need} → 분해 흡수 후 XP ${(run.swordXp || 0) + xp}</div>
      <div class="mBtns"><button class="ironBtn purple" data-testid="oathAbsorb"><span class="btnMain">연마 흡수 (분해)</span><span class="btnSub">+${xp} 연마 XP · +${coin} 코인</span></button>
      <button class="ironBtn" data-testid="leaveWeapon"><span class="btnMain">LEAVE</span><span class="btnSub">두고 간다</span></button></div>`, 'weapon');
    const cvs = m.querySelectorAll('.wcard canvas');
    if (cvs[0]) paintWeaponIcon(cvs[0], fw);
    if (cvs[1] && player.weapons[0]) paintWeaponIcon(cvs[1], player.weapons[0]);
    m.querySelector('[data-testid="oathAbsorb"]').addEventListener('click', () => { const ok = oathDismantleWeapon(p); if (!ok) { closeModals(); return; } closeModals(); updateHud(); });
    m.querySelector('[data-testid="leaveWeapon"]').addEventListener('click', () => { closeModals(); });
    modalOpen('weapon');
    return;
  }
  const sc = (typeof slotCount === 'function') ? slotCount() : 2;
  let cards = '';
  for (let i = 0; i < sc; i++) cards += weaponCardHtml(player.weapons[i], 'SLOT ' + (i + 1), false);
  cards += weaponCardHtml(fw, 'FOUND · 발견', true);
  let btns = '';
  for (let i = 0; i < sc; i++) btns += `<button class="ironBtn purple" data-testid="swap${i + 1}"><span class="btnMain">SWAP ${i + 1}</span><span class="btnSub">${i + 1}번 슬롯과 교체</span></button>`;
  const m = openModal(`
    <h3>무기 발견</h3><div class="mSub">WEAPON COMPARE · ${CAT_KO[WTYPES[fw.type].cat]} · ${RARITY[fw.rarity].en}${sc >= 3 ? ' · 3-SLOT (도굴꾼의 등짐)' : ''}</div>
    <p style="text-align:center;font-size:13px">${fw.curse ? `<span style="color:${CURSES[fw.curse].col}">${CURSES[fw.curse].ko}</span> — ${CURSES[fw.curse].desc}` : '저주 없는 깨끗한 무기다.'}</p>
    <div class="wcmp${sc >= 3 ? ' wcmp3' : ''}">${cards}</div>
    <div class="mBtns">${btns}
    <button class="ironBtn" data-testid="leaveWeapon"><span class="btnMain">LEAVE</span><span class="btnSub">두고 간다</span></button></div>`, sc >= 3 ? 'weapon w3' : 'weapon');
  const cvses = m.querySelectorAll('.wcard canvas');
  const ws = [];
  for (let i = 0; i < sc; i++) ws.push(player.weapons[i]);
  ws.push(fw);
  cvses.forEach((c, i) => { if (ws[i]) paintWeaponIcon(c, ws[i]); });
  const finish = (idx) => {
    if (idx != null) {
      const old = player.weapons[idx];
      player.weapons[idx] = fw;
      if (player.slotState) player.slotState[idx] = { ammo: wMag(fw), reloadT: 0, reloadMax: 0 };
      if (player.slot === idx) { player.swingT = 0; }
      removePickup(p);
      /* v2.5.2 — 교체로 빼낸 기존 무기는 삭제하지 않고 등급·저주 그대로 발밑 바닥에 드롭 (솔로·파티 공통) */
      if (old && typeof dropWeaponAtFeet === 'function') dropWeaponAtFeet(old);
      sfx('relic');
      toast(`${wFullName(fw)} 장착 (${idx + 1}번 슬롯)${old ? ' · ' + wFullName(old) + ' 바닥에 드롭' : ''}${fw.rarity >= 2 ? ' — 외형이 진화했다!' : ''}`, 'gold');
      updateSlotIcons(true);
      if (typeof syncSynergies === 'function') syncSynergies();
    }
    closeModals(); updateHud();
  };
  for (let i = 0; i < sc; i++) {
    const b = m.querySelector(`[data-testid="swap${i + 1}"]`);
    if (b) b.addEventListener('click', () => finish(i));
  }
  m.querySelector('[data-testid="leaveWeapon"]').addEventListener('click', () => { closeModals(); });
  modalOpen('weapon');
}

/* ---- relic pickup (blind) ---- */
function openRelicModal(p) {
  const id = p.id, r = RELIC_MAP[id], known = save.codex.indexOf(id) >= 0;
  const m = openModal(`
    <h3>${known ? '유물 발견' : '정체불명의 유물'}</h3><div class="mSub">${known ? 'RELIC · ' + r.ko : 'BLIND RELIC · ???'}</div>
    <div class="relicBig">
      ${known ? `<canvas id="relCv" width="220" height="220"></canvas><div class="relicNameQ">${r.ko}</div><p style="text-align:center;color:#e6d6ff">${r.desc}</p>` :
      `<div class="relicBlind">???</div><div class="relicNameQ" style="color:#8f7bb0">정체를 알 수 없다</div>
       <p style="text-align:center">한 번도 먹어보지 않은 유물이다. 먹어야만 이름과 효과가 밝혀지고 <b>유물 도감</b>에 기록된다.<br><small style="color:#a48c6f">먹을지, 버릴지 선택하라.</small></p>`}
    </div>
    <div class="mBtns"><button class="ironBtn blood" data-testid="takeRelic"><span class="btnMain">줍기</span><span class="btnSub">먹고 도감 해금</span></button>
    <button class="ironBtn" data-testid="leaveRelic"><span class="btnMain">버리기</span><span class="btnSub">두고 간다</span></button></div>`, 'relic');
  if (known) paintRelicIcon($('relCv'), id, false);
  m.querySelector('[data-testid="takeRelic"]').addEventListener('click', () => onTakeRelic(p));
  m.querySelector('[data-testid="leaveRelic"]').addEventListener('click', () => { closeModals(); toast('유물을 버렸다 — 아직 도감에 기록되지 않았다', 'red'); });
  modalOpen('relic', () => { toast('유물을 버렸다 — 아직 도감에 기록되지 않았다', 'red'); });
}

/* ---- coin upgrade ---- */
function openCoinUpModal(backToCamp) {
  if (coinUpgradeLocked()) { toast('COMBAT LOCKED — 전투 중에는 코인 강화를 열 수 없다', 'red'); return; }
  const build = () => {
    const rows = UPG_KEYS.map(k => {
      const lv = run.upg[k], maxed = lv >= UPG_MAX, cost = maxed ? null : upgCost(lv);
      return `<div class="upgRow" data-testid="upg-${k}">
        <div><div class="uName">${UPG_KO[k]} <small>${k} · <span class="uLv">Lv.${lv}/${UPG_MAX}</span></small></div><div class="uDesc">${UPG_DESC[k]} (로비의 1/2 효율)</div></div>
        <button class="ironBtn" data-testid="buy-${k}" ${maxed || run.coins < cost ? 'disabled' : ''}><span class="btnMain">${maxed ? 'MAX' : cost + ' 코인'}</span><span class="btnSub">${maxed ? '완료' : 'COIN UPGRADE'}</span></button>
      </div>`;
    }).join('');
    return `<h3>인런 코인 강화</h3><div class="mSub">COIN UPGRADE · 보유 코인 <b id="upgCoins" style="color:#ffd76b">${run.coins}</b></div>
      <p style="text-align:center;font-size:12px;color:#a48c6f">전투 중에는 잠긴다. 방을 클리어하거나 캠프에서만 열린다.</p>
      ${rows}
      <div class="mBtns"><button class="ironBtn small" data-testid="upgClose"><span>닫기</span></button></div>`;
  };
  const m = openModal(build(), 'upg');
  const wire = () => {
    UPG_KEYS.forEach(k => {
      const b = m.querySelector(`[data-testid="buy-${k}"]`);
      if (b) b.addEventListener('click', () => {
        if (buyUpgrade(k)) {
          const bd = m.querySelector('.mBody'); const st = bd ? bd.scrollTop : 0;
          if (bd) { bd.innerHTML = build(); bd.scrollTop = st; }
          wire();
        }
      });
    });
    m.querySelector('[data-testid="upgClose"]').addEventListener('click', () => {
      if (backToCamp) { openCampModal(); } else requestCloseModal();
    });
  };
  wire();
  modalOpen('upg', backToCamp ? Object.assign(() => { openCampModal(); }, { keepOpen: true }) : null);
}

/* ---- camp ---- v2.1.3: 캠프 진입 즉시 자동 휴식(autoCampRest) — 모닥불 상호작용은 남은 온기 안내·코인 강화 */
function openCampModal() {
  const m = openModal(`
    <h3>캠프 — 꺼져가는 불</h3><div class="mSub">CAMP · 공포 정화 · 횃불 회복</div>
    <div class="mIconRow"><canvas id="campCv" width="150" height="150"></canvas></div>
    <div class="mStatRow">
      <div class="mStat fear">공포<b>${Math.round(player.fear)}%</b></div>
      <div class="mStat torch">횃불<b>${Math.round(player.torch)}%</b></div>
      <div class="mStat hp">HP<b>${Math.max(0, Math.round(player.hp))}/${player.maxHp}</b></div>
      <div class="mStat mad">광기<b>${Math.round(player.madness)}%</b></div>
    </div>
    <p style="text-align:center">캠프에 들어서는 순간 <b style="color:#c7aeff">공포 0 정화</b>, <b style="color:#ffd06e">횃불 100%</b>, <b style="color:#ff9a90">HP 12% 회복</b>이 자동으로 발동한다.<br>불가의 온기가 남아 있다 — 여기서는 <b>코인 강화</b>를 열 수 있다.</p>
    <div class="mBtns"><button class="ironBtn purple" data-testid="campUpgrade"><span class="btnMain">코인 강화</span><span class="btnSub">COIN UPGRADE</span></button>
    <button class="ironBtn" data-testid="campClose"><span class="btnMain">불가를 떠난다</span><span class="btnSub">CLOSE</span></button></div>`, 'camp');
  paintDoorIcon($('campCv'), 'camp');
  m.querySelector('[data-testid="campUpgrade"]').addEventListener('click', () => openCoinUpModal(true));
  m.querySelector('[data-testid="campClose"]').addEventListener('click', () => requestCloseModal());
  modalOpen('camp');
}

/* ---- confession ---- */
function openConfessionModal() {
  const purifyPct = Math.round(HEAL_CFG.confessionPurifyPct * 100);
  const bloodPct = Math.round(HEAL_CFG.confessionBloodHpPct * 100);
  const bloodFear = HEAL_CFG.confessionBloodFear;
  const coinGain = Math.round(player.madness * 3 * candleMul());
  const m = openModal(`
    <h3>피의 고해소</h3><div class="mSub">BLOOD CONFESSION · 광기를 다룬다</div>
    <div class="mIconRow"><canvas id="confCv" width="150" height="150"></canvas></div>
    <div class="mStatRow">
      <div class="mStat mad">현재 광기<b>${Math.round(player.madness)}%</b></div>
      <div class="mStat">씻어낸다<b>광기 0%<br>HP +${purifyPct}%</b></div>
      <div class="mStat">치환 보상<b>+${coinGain} 코인<br>12초 피해 +15%</b></div>
      <div class="mStat">치환 대가<b>HP −${bloodPct}%<br>공포 +${bloodFear}%</b></div>
    </div>
    <p style="text-align:center">광기를 <b>씻어내면</b> 0%가 되어 광폭·무너짐의 위험이 사라지고 <b style="color:#7dff9a">HP ${purifyPct}%를 회복</b>한다 (양초·침묵의 성소로 증폭).<br>반대로 <b style="color:#ffd76b">피의 대가로 치환하면</b> 광기는 0%가 되고 <b>+${coinGain} 코인</b>과 12초간 피해 +15% 버프를 얻지만 — <b style="color:#ff8a80">HP ${bloodPct}%를 희생</b>하고 <b style="color:#c3a8ff">공포 +${bloodFear}%</b>를 떠안는다 (HP는 최소 1 남는다).</p>
    <div class="mBtns"><button class="ironBtn purple" data-testid="confPurify"><span class="btnMain">광기를 씻어낸다</span><span class="btnSub">광기 → 0% · HP +${purifyPct}% 회복</span></button>
    <button class="ironBtn blood" data-testid="confConvert" ${player.madness < 5 ? 'disabled' : ''}><span class="btnMain">피의 대가로 치환</span><span class="btnSub">광기 0% · 코인 + 버프<br>대가 HP −${bloodPct}% · 공포 +${bloodFear}%</span></button></div>`, 'confession');
  paintDoorIcon($('confCv'), 'confession');
  const done = (msg, kind) => { const cf = objects.find(o => o.kind === 'confession'); if (cf) cf.used = true; closeModals(); toast(msg, kind); updateHud(); afterClear(); };
  m.querySelector('[data-testid="confPurify"]').addEventListener('click', () => {
    player.madness = 0; player.madLock = false;
    const heal = Math.round(player.maxHp * HEAL_CFG.confessionPurifyPct * candleMul());
    healPlayer(heal);
    sfx('relic'); done(`피의 고해소에서 광기를 씻어냈다 (HP +${heal} 회복)`, 'violet');
  });
  m.querySelector('[data-testid="confConvert"]').addEventListener('click', () => {
    const gain = Math.round(player.madness * 3 * candleMul());
    const hpLoss = Math.round(player.maxHp * HEAL_CFG.confessionBloodHpPct);
    run.coins += gain; player.madness = 0; player.madLock = false; player.buffs.dmgUp = 12; player.buffs.dmgUpMul = 1.15;
    const before = player.hp; player.hp = Math.max(1, player.hp - hpLoss);
    if (before > player.hp) addText(player.x, player.y - 92, 'HP -' + Math.round(before - player.hp), '#ff8a80', false);
    sfx('coin');
    addFear(HEAL_CFG.confessionBloodFear);
    done(`피의 대가로 광기를 코인 ${gain}개와 힘으로 바꿨다 — HP ${Math.round(before - player.hp)} 희생 · 공포 +${HEAL_CFG.confessionBloodFear}% (12초 피해 +15%)`, 'gold');
  });
  modalOpen('confession');
}

/* ---- altar ---- */
function openAltarModal() {
  const m = openModal(`
    <h3>젬 추출 제단</h3><div class="mSub">GEM EXTRACTION ALTAR · 300 코인 → 10 GEM</div>
    <div class="mIconRow"><canvas id="altCv" width="150" height="150"></canvas></div>
    <div class="mStatRow">
      <div class="mStat">보유 코인<b>${run.coins}</b></div>
      <div class="mStat">보유 GEM<b style="color:#d9c2ff">${save.gems}</b></div>
      <div class="mStat">필요 코인<b>300</b></div>
      <div class="mStat">얻는 GEM<b style="color:#d9c2ff">+10</b></div>
    </div>
    <p style="text-align:center">인런 코인 300개를 제단에 바쳐 <b style="color:#c59bff">GEM 10개</b>를 지금 즉시 빼둘 수 있다.<br><small style="color:#ff8a80">죽으면 젬은 남지만 코인은 사라진다.</small></p>
    <div class="mBtns"><button class="ironBtn" data-testid="altarLeave"><span class="btnMain">그냥 떠난다</span></button>
    <button class="ironBtn purple" data-testid="altarPay" ${run.coins < 300 ? 'disabled' : ''}><span class="btnMain">300 코인을 바친다</span><span class="btnSub">+10 GEM 즉시 추출</span></button></div>`, 'altar');
  paintDoorIcon($('altCv'), 'altar');
  m.querySelector('[data-testid="altarLeave"]').addEventListener('click', () => { closeModals(); afterClear(); });
  m.querySelector('[data-testid="altarPay"]').addEventListener('click', () => {
    if (run.coins < 300) return;
    run.coins -= 300; grantGems(10, 'altar');
    const cf = objects.find(o => o.kind === 'altar'); if (cf) cf.used = true;
    fx.push({ type: 'ring', x: player.x, y: player.y - 28, t: 0, dur: 0.7, r0: 20, r1: 190, col: '#9a6bff' });
    closeModals(); updateHud(); afterClear();
  });
  modalOpen('altar');
}

/* ---- fear threshold ---- v2.1: 공포 100%는 광기처럼 골드 해결 불가로 자동 발동 (모달 폐지) */

/* ---- v2.1 계단 상호작용 모달 — 보스 방의 돌계단 앞에서 E → 다음 층으로 내려간다 (보상 챙길 시간을 준다) ---- */
function openStairsModal(o) {
  const _tt = $('toast'); if (_tt) _tt.innerHTML = '';
  const fl = run.floor, nf = FLOORS[fl + 1] || FLOORS[4], nb = BOSSES[fl + 1] || BOSSES[4];
  const m = openModal(`
    <button class="closeX" data-testid="stairsClose">✕</button>
    <h3>아래층으로 내려가는 돌계단</h3><div class="mSub">DESCENDING STAIRS · DEPTH ${fl + 1}</div>
    <div class="bloodRule"></div>
    <p style="text-align:center"><b>${fl}층 · ${FLOORS[fl] ? FLOORS[fl].ko : ''}</b>의 주인이 무너졌다. 이제 더 깊은 <b>${fl + 1}층 · ${nf.ko}</b>으로 내려갈 수 있다.<br>
    <small style="color:#b9a58a">아직 방에 남은 보상(코인·무기·유물)을 다 챙겼는지 확인하라.<br>내려가면 이 방으로 돌아올 수 없다.</small><br>
    <small style="color:#b9a58a">다음 주인 — ${nb.ko} (${nb.en})</small></p>
    <div class="mBtns">
      <button class="ironBtn blood" data-testid="bossNextFloor"><span class="btnMain">${fl + 1}층으로 내려간다</span><span class="btnSub">DEPTH ${fl + 1} · ${nb.ko}</span></button>
      <button class="ironBtn" data-testid="stairsLater"><span class="btnMain">나중에 — 보상부터 챙긴다</span><span class="btnSub">STAY</span></button>
    </div>`, 'stairs');
  m.querySelector('[data-testid="bossNextFloor"]').addEventListener('click', () => nextFloor());
  m.querySelector('[data-testid="stairsLater"]').addEventListener('click', () => closeModals());
  m.querySelector('[data-testid="stairsClose"]').addEventListener('click', () => closeModals());
  modalOpen('stairs');
}

/* ---- death summary ---- */
function summaryHtml(s) {
  const roomName = ROOMS[s.roomType] ? ROOMS[s.roomType].ko : s.roomType;
  const fb = s.fearBranches.length ? s.fearBranches.map(x => x === 'overcome' ? '극복' : '공황').join(', ') : '—';
  const mb = s.madBranches.length ? s.madBranches.map(x => x === 'frenzy' ? '광폭' : '무너짐').join(', ') : '—';
  return `
    <dl class="sumGrid">
      <dt>도달 층</dt><dd>${s.floor}층 · ${s.depth}번째 방 (${roomName})</dd>
      <dt>사인</dt><dd style="color:#ff8a80">${s.cause}</dd>
      <dt>총 획득 젬</dt><dd class="big" style="color:#d9c2ff">${s.gems ? '+' + s.gems + ' GEM' : '0 GEM'}</dd>
      <dt>처치한 적</dt><dd>${s.kills}마리 · 정리한 방 ${s.roomsCleared}개</dd>
      <dt>생존 시간</dt><dd>${Math.floor(s.time / 60)}분 ${s.time % 60}초</dd>
      <dt>생존 랭킹</dt><dd><span id="rankNote" data-testid="rankNote" class="rkNote">${(typeof sbRead === 'function' && sbRead()) ? '🏆 서버 랭킹에 업로드 중…' : '로컬 기록만 저장됨 — 로그인하면 서버 랭킹에 올라간다'}</span></dd>
    </dl>
    <div class="sumHead">GEM 정산 내역</div>
    <ul class="sumList">
      <li><span>층 보스 처치</span><b>+${s.gemLog.boss || 0}</b></li>
      <li><span>중간보스 처치</span><b>+${s.gemLog.miniboss || 0}</b></li>
      <li><span>무피격 · 속전 보너스</span><b>+${s.gemLog.bonus || 0}</b></li>
      <li><span>기묘 이벤트</span><b>+${s.gemLog.event || 0}</b></li>
      <li><span>공허 균열</span><b>+${s.gemLog.rift || 0}</b></li>
      <li><span>젬 추출 제단</span><b>+${s.gemLog.altar || 0}</b></li>
      <li><span>남은 코인 ${s.coins}개 → 100:1 환전</span><b>+${s.gemLog.coins || 0}</b></li>
      <li><span>합계 (계정 보유 젬 ${s.totalGems})</span><b style="color:#d9c2ff">+${s.gems} GEM</b></li>
    </ul>
    <div class="sumHead">기록</div>
    <ul class="sumList">
      <li><span>신규 유물 도감 해금</span><b>${s.newCodex.length ? s.newCodex.join(', ') : '없음'}</b></li>
      <li><span>공포 분기 / 광기 분기</span><b>${fb} / ${mb}</b></li>
      <li><span>남긴 유해 (다음 판 회수 가능)</span><b>${s.hadRemains ? `${s.floor}층에 코인 ${s.remains}개` : '없음'}</b></li>
    </ul>`;
}
function openDeathModal(s) {
  const m = openModal(`
    <h3>YOU DIED</h3><div class="mSub">돌이킬 수 없는 길 — 1-1로 되돌아간다</div>
    <div class="bloodRule"></div>
    ${summaryHtml(s)}
    <div class="mBtns"><button class="ironBtn blood" data-testid="deathReturn"><span class="btnMain">1-1로 귀환</span><span class="btnSub">인런 코인·강화·장비 초기화</span></button></div>`, 'death');
  m.querySelector('[data-testid="deathReturn"]').addEventListener('click', () => returnToLobby());
  modalOpen('death');
  if (typeof rankNoteRefresh === 'function') rankNoteRefresh();
  playDeathCss();
}
function openVictoryModal(opts) {
  opts = opts || {};
  const tt = $('toast'); if (tt) tt.innerHTML = '';
  if (!run || App.mode === 'dead' || App.mode === 'lobby') return;
  if (!run.summary && App.mode !== 'run' && App.mode !== 'victory') return;
  const fl = run.floor;
  const isAbyss = !!opts.abyss || fl >= 8;
  const safeReturn = !!opts.safeReturn;
  const sum = { victory: true, floor: isAbyss ? 8 : 4, depth: run.depth, roomType: 'boss',
    cause: isAbyss ? '공허의 소멸자 처치 — 진·심연 정복' : (safeReturn ? '안전 귀환 — 4층 공허의 왕좌 정산' : '동전의 공허왕 처치'),
    gems: run.gemsEarned, gemLog: Object.assign({}, run.gemLog), coins: run.coins, coinGems: 0, kills: run.kills, roomsCleared: run.roomsCleared,
    newCodex: run.newCodex.slice(), remains: 0, hadRemains: false, time: Math.round(App.time - run.startTime),
    fearBranches: run.fearBranches.slice(), madBranches: run.madBranches.slice(), totalGems: save.gems,
    cls: player ? player.cls : 'exec', synergies: typeof activeSynergies === 'function' ? activeSynergies().length : 0, cleared: true, partySize: (run && run.partySize) || 1 };
  run.summary = sum;
  if (!run.rankRecorded) { run.rankRecorded = true; if (typeof recordRunResult === 'function') recordRunResult(sum); }
  App.mode = 'victory';
  const head = isAbyss
    ? `<h3>진·심연의 끝</h3><div class="mSub">TRUE ENDING · 8층 최종 보스 「공허의 소멸자」 격파</div>`
    : `<h3>돌이킬 수 없는 길의 끝</h3><div class="mSub">NO RETURN CLEARED · 4층 최종 보스 「동전의 공허왕」 격파</div>`;
  const body = isAbyss
    ? `<p style="text-align:center;color:#d9c2ff">공허의 왕좌 아래 — 침수된 감옥, 피부 벗겨진 카타콤, 철의 고문 제단, 그리고 공허의 밑바닥.<br>공허의 소멸자가 산산이 무너지고, 진·심연의 길이 마침내 닫혔다.</p>`
    : `<p style="text-align:center;color:#ffe6a8">잊힌 납골당을 지나 공허의 왕좌까지 —<br>동전의 공허왕이 무너지고, 돌아올 수 없는 길이 마침내 끝났다.${safeReturn ? '<br><small>안전 귀환 — 인런 기록을 정산했다.</small>' : (opts.abyssUnlocked ? '<br><small style="color:#c59bff">🕳️ [진·심연] 해금 — 다음 판부터 4층 보스 처치 후 5층 강행을 선택할 수 있다.</small>' : '')}</p>`;
  const m = openModal(`${head}
    <div class="bloodRule"></div>
    ${body}
    ${summaryHtml(sum)}
    <div class="mBtns"><button class="ironBtn blood" data-testid="victoryReturn"><span class="btnMain">로비로 귀환</span><span class="btnSub">${isAbyss ? '진·심연 정복 기록 저장' : '최종 승리 기록 저장'}</span></button></div>`, 'death victory');
  m.querySelector('[data-testid="victoryReturn"]').addEventListener('click', () => returnToLobby());
  modalOpen('victory');
  if (typeof rankNoteRefresh === 'function') rankNoteRefresh();
}
/* v2.1 4층 보스 처치(심연 해금 이후 판) — 방 안에 열린 [안전 귀환 출구] / [5층 진·심연 하강 계단]을 각각 걸어가 상호작용 */
function openAbyssStairsModal() {
  const _tt = $('toast'); if (_tt) _tt.innerHTML = '';
  const b = BOSSES[4];
  const m = openModal(`
    <button class="closeX" data-testid="stairsClose">✕</button>
    <h3>5층 진·심연 하강 계단</h3><div class="mSub">ABYSS DESCENT · DEPTH 5</div>
    <div class="bloodRule"></div>
    <p style="text-align:center">4층 「공허의 왕좌」의 주인 <b>동전의 공허왕</b>이 무너졌다.<br>
    <b style="color:#c59bff">[5층 진·심연 강행]</b> — 아래 네 겹의 심연으로 뛰어든다.<br>
    <small style="color:#b9a58a">5층 ${FLOORS[5].ko} · ${BOSSES[5].ko} → 6층 ${FLOORS[6].ko} · ${BOSSES[6].ko}<br>→ 7층 ${FLOORS[7].ko} · ${BOSSES[7].ko} → 8층 ${FLOORS[8].ko} · ${BOSSES[8].ko}<br>내려가면 이 방으로 돌아올 수 없다. 안전 귀환은 왼쪽 출구에서.</small></p>
    <div class="mBtns">
      <button class="ironBtn purple" data-testid="abyssDescend"><span class="btnMain">5층 진·심연 강행</span><span class="btnSub">DESCEND · ${FLOORS[5].ko}</span></button>
      <button class="ironBtn" data-testid="stairsLater"><span class="btnMain">나중에 — 보상부터 챙긴다</span><span class="btnSub">STAY</span></button>
    </div>`, 'abyss');
  m.querySelector('[data-testid="abyssDescend"]').addEventListener('click', () => {
    run.abyssChosen = 'descend'; closeModals(); App.modal = null;
    nextFloor();   // 4 → 5층 [진·심연]
  });
  m.querySelector('[data-testid="stairsLater"]').addEventListener('click', () => closeModals());
  m.querySelector('[data-testid="stairsClose"]').addEventListener('click', () => closeModals());
  modalOpen('abyss');
}
function openExitGateModal() {
  const _tt = $('toast'); if (_tt) _tt.innerHTML = '';
  const b = BOSSES[4];
  const m = openModal(`
    <button class="closeX" data-testid="exitClose">✕</button>
    <h3>안전 귀환 출구</h3><div class="mSub">SAFE RETURN GATE · +${b.gem} GEM</div>
    <div class="bloodRule"></div>
    <p style="text-align:center">성역의 빛이 새어 나오는 고딕 출구다.<br>지금까지의 기록(4층 정복 · 모은 GEM · 처치 수)을 <b style="color:#ffd76b">[안전 귀환]</b>으로 정산하고 로비로 돌아간다.<br>
    <small style="color:#b9a58a">아직 보상이 남았다면 나중에 다시 와도 된다. 더 깊이 내려가려면 오른쪽 심연의 계단으로.</small></p>
    <div class="mBtns">
      <button class="ironBtn" data-testid="abyssReturn"><span class="btnMain">안전 귀환 (정산)</span><span class="btnSub">SAFE RETURN · 기록 정산</span></button>
      <button class="ironBtn" data-testid="exitLater"><span class="btnMain">나중에 — 보상부터 챙긴다</span><span class="btnSub">STAY</span></button>
    </div>`, 'abyss');
  m.querySelector('[data-testid="abyssReturn"]').addEventListener('click', () => {
    run.abyssChosen = 'return'; run.victory = true; save.bestFloor = Math.max(save.bestFloor || 0, 4);
    persist(); if (typeof cloudEvent === 'function') cloudEvent('abyss_return');
    openVictoryModal({ safeReturn: true });
  });
  m.querySelector('[data-testid="exitLater"]').addEventListener('click', () => closeModals());
  m.querySelector('[data-testid="exitClose"]').addEventListener('click', () => closeModals());
  modalOpen('abyss');
}
/* v2.0 생존 랭킹 모달 — 로컬 기록 즉시 표시 + 서버 랭킹(public.no_return_rankings) 조회. 표가 없어도 게임은 계속
   v2.5.0 랭킹 모드 분리 — 솔로 / 2인 / 3인 / 4인 탭(party_size) */
let rankTabSize = 1;
function openRankingsModal() {
  const self = EL && EL.btnRankings ? 1 : 1;
  rankTabSize = clamp(parseInt(rankTabSize, 10) || 1, 1, 4);
  const m = openModal(`
    <button class="closeX" data-testid="rankingsClose">✕</button>
    <h3>🏆 생존 랭킹</h3><div class="mSub">SURVIVAL RECORD BOARD · 최고 도달 1~8층 · 모드별 분리</div>
    <div class="rankTabs" id="rankTabs" data-testid="rankTabs">
      <button type="button" class="rankTab active" data-rank-tab="1" data-testid="rankTab-1">솔로</button>
      <button type="button" class="rankTab" data-rank-tab="2" data-testid="rankTab-2">2인</button>
      <button type="button" class="rankTab" data-rank-tab="3" data-testid="rankTab-3">3인</button>
      <button type="button" class="rankTab" data-rank-tab="4" data-testid="rankTab-4">4인</button>
    </div>
    <div class="rankStatus" id="rankStatus" data-testid="rankStatus" data-state="idle">로컬 기록 불러오는 중…</div>
    <div class="rankHead"><span>순위</span><span>유저명</span><span>직업</span><span>최고 도달</span><span>결과 · 원인</span><span>처치</span><span>시너지</span><span>날짜</span></div>
    <div id="rankRows" class="rankRows" data-testid="rankRows"></div>
    <div class="mBtns">
      <button class="ironBtn small" data-testid="rankRefresh"><span class="btnMain">새로고침</span><span class="btnSub">REFRESH</span></button>
      <button class="ironBtn small purple" data-testid="rankLogin"><span class="btnMain">계정 랭킹 등록</span><span class="btnSub">로그인하고 서버에 기록</span></button>
    </div>
    <p class="acctFoot">로컬 기록은 항상 기기에 저장된다. 로그인하면 내 최고 기록이 서버 랭킹에 올라간다. 같은 유저의 기록은 <b>모드별 최고 기록 1건</b>만 표시된다 — 솔로·2인·3인·4인 기록은 섞이지 않는다.</p>`, 'rankings');
  const renderRows = () => {
    const stEl = m.querySelector('#rankStatus'), box = m.querySelector('#rankRows');
    if (!stEl || !box) return;
    const local = rankLocalRead();
    const useServer = (sbRankState === 'ok');
    const rawRows = useServer ? (sbRankRows.length ? sbRankRows : local) : local;
    // v2.5.0 모드 탭(party_size) 으로 필터 + 유저당 모드별 최고 기록 1건만 표시
    const tab = clamp(rankTabSize, 1, 4);
    const modeRows = rawRows.filter(r => ((typeof rankPartyOf === 'function' ? rankPartyOf(r) : (parseInt(r && r.party_size, 10) || 1)) === tab));
    const rows = (typeof rankDedupe === 'function') ? rankDedupe(modeRows) : modeRows;
    const tabBtns = m.querySelectorAll('[data-rank-tab]');
    for (const b of tabBtns) { const on = (parseInt(b.getAttribute('data-rank-tab'), 10) === tab); b.classList.toggle('active', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); }
    const tabKo = tab === 1 ? '솔로' : (tab + '인 파티');
    if (sbRankState === 'ok') stEl.innerHTML = `🟢 서버 랭킹 연결됨 — ${tabKo} 기록 ${rows.length}건 · 전체 서버 기록 ${sbRankRows.length}건 · 내 로컬 기록 ${local.length}건`;
    else if (sbRankState === 'missing') stEl.innerHTML = `⚠️ 서버 랭킹 표 준비 필요 — Supabase SQL Editor에서 <b>no_return_rankings</b> 표를 생성하라. (지금은 로컬 기록만 표시)`;
    else if (sbRankState === 'err') stEl.innerHTML = `⚠️ 서버 랭킹에 연결할 수 없어 로컬 기록만 표시한다.`;
    else stEl.innerHTML = `⏳ 서버 랭킹 불러오는 중… (로컬 기록 ${local.length}건)`;
    stEl.dataset.state = sbRankState;
    if (!rows.length) { box.innerHTML = `<div class="rankEmpty" data-testid="rankEmpty">아직 ${tabKo} 기록이 없다. 던전에 출정해 생존 기록을 남겨라.</div>`; return; }
    const sorted = rows.slice().sort((a, b) => (typeof rankSort === 'function') ? rankSort(a, b) : (((b.cleared ? 1 : 0) - (a.cleared ? 1 : 0)) || ((b.best_floor || 0) - (a.best_floor || 0)) || ((b.best_depth || 0) - (a.best_depth || 0)) || ((b.kills || 0) - (a.kills || 0))));
    box.innerHTML = sorted.slice(0, 50).map((r, i) => {
      const cl = CLASS_MAP[r.job_id] || CLASS_MAP.exec;
      const dt = r.updated_at ? String(r.updated_at).slice(0, 16).replace('T', ' ') : '—';
      const cause = sbEsc(r.cause || (r.cleared ? '클리어' : '사망'));
      return `<div class="rankRow${i < 3 ? ' top' : ''}" data-testid="rankRow" data-party="${tab}"><span class="rkNo">${i + 1}</span><span class="rkName">${sbEsc(r.username || '익명의 생존자')}</span><span class="rkJob">${cl.ko}</span><span class="rkFloor">${r.best_floor || 1}층 · ${r.best_depth || 1}방</span><span class="rkCause ${r.cleared ? 'clear' : 'dead'}">${r.cleared ? '✔ 클리어 · ' : '☠ '}${cause}</span><span class="rkKills">${r.kills || 0}</span><span class="rkSyn">${r.synergies != null ? r.synergies : '—'}</span><span class="rkDate">${dt}</span></div>`;
    }).join('');
  };
  window.__rankRerender = renderRows;
  for (const b of m.querySelectorAll('[data-rank-tab]')) b.addEventListener('click', () => { rankTabSize = parseInt(b.getAttribute('data-rank-tab'), 10) || 1; renderRows(); });
  renderRows();
  m.querySelector('[data-testid="rankRefresh"]').addEventListener('click', async () => { sbRankState = 'idle'; renderRows(); await sbRankFetch(); renderRows(); });
  m.querySelector('[data-testid="rankLogin"]').addEventListener('click', () => { closeModals(); if (typeof openAccountModal === 'function') openAccountModal(); });
  m.querySelector('[data-testid="rankingsClose"]').addEventListener('click', () => requestCloseModal());
  modalOpen('rankings');
  // 비동기 서버 조회 — 표가 없어도(404/401) 로컬 기록은 그대로 표시되고 게임은 절대 멈추지 않는다
  sbRankFetch().then(() => { if (App.modal && App.modal.type === 'rankings' && typeof window.__rankRerender === 'function') window.__rankRerender(); }).catch(() => { });
}
/* v2.0 1페이지 고딕 룰 요약 — 처음 하는 친구도 10초 만에 이해 */
function openGameGuideModal() {
  const m = openModal(`
    <button class="closeX" data-testid="guideClose">✕</button>
    <h3>📖 게임 가이드</h3><div class="mSub">NO RETURN · 1페이지 생존 규칙</div>
    <div class="guideGrid">
      <section class="guideCard"><h4>① 세 갈래 문 · 퇴로 봉쇄 · 하강 계단</h4><p>방을 정리하면 <b>전투 / 보물·무기 / 캠프 / 고해소 / 제단 / 균열</b> 중 세 갈래 문이 열린다(🧭 <b>찢어진 지도 조각</b>을 얻으면 <b>4갈래 문</b>으로 늘어난다). 문 앞에서 <b>E</b>로 안내를 확인하고 넘어가면 <b>뒤쪽 문은 영원히 봉쇄</b>된다 — 돌아올 수 없다. 보스를 쓰러뜨리면 방 위쪽 중앙에 <b>룬 나선형 돌계단</b>이 열리고 꺼져 있던 벽 등불이 점화된다 — 보상을 다 챙긴 뒤 계단 앞에서 <b>E(상호작용)</b>로 내려가라.</p></section>
      <section class="guideCard"><h4>② 횃불 & 어둠의 추적자</h4><p>횃불은 시간이 지나며 줄어들고, <b>광원 밖에서는 몬스터가 어둠에 묻혀 붉은 눈빛만</b> 보인다. 횃불이 30% 미만이거나 공포가 55%를 넘으면 <b>어둠의 추적자</b>가 다가온다.</p></section>
      <section class="guideCard"><h4>③ 공포 vs 광기 — 75 : 25 · 50 : 50</h4><p><b>공포 100%</b> → 75% <b>공황</b> / 25% <b>극복</b>(정신 스탯·휘장으로 확률↑). <b>광기 100%</b> → <b>50% 광폭</b> / <b>50% 무너짐</b>(정신 스탯이 높을수록 무너짐 확률↓). 둘 다 <b>골드로는 해결할 수 없고</b> 100% 도달 순간 <b>자동 발동</b>한다. 임계 발동 즉시 0%로 초기화되고 지속 중엔 다시 쌓이지 않는다.</p></section>
      <section class="guideCard"><h4>④ 코인 강화 & 젬 영구 성장</h4><p>전투 중에는 강화 불가(<b>COMBAT LOCKED</b>). 방을 정리한 뒤 <b>코인</b>으로 그 판 한정 <b>5축 스탯</b>을 단련하고(로비 스탯의 <b>1/2 효율</b>, 최대 10칸), 층 보스·균열·제단에서 얻는 <b>GEM</b>은 판이 끝나도 남아 <b>직업 해금·레벨업(최대 Lv.10)</b>에 쓰인다. 레벨이 오르면 <b>고유 스킬(Q) 피해·효과 +7%</b>·<b>쿨다운 -3.5%</b>씩 강해진다.</p></section>
      <section class="guideCard"><h4>⑤ 보호막 & 근접 탄 상쇄</h4><p><b>보호막 성물</b>(푸른 룬)을 밟으면 즉시 <b>보호막 +10</b> 충전(최대 <b>90</b>). 근접 무기 스윙은 적 탄을 <b>베어낼 수 있다</b> — 무거운 무기(대검·도살도·도끼·철퇴) 1스윙 <b>3발</b>·내구도 2씩, 할버드·채찍 <b>2발</b>, 쌍단검·레이피어 <b>1발</b>. 잡몹 탄 1~2타, 엘리트 탄 2~3타, <b>보스 탄막·광선은 상쇄 불가</b>(구르기 회피).</p></section>
      <section class="guideCard"><h4>⑥ 캠프 · 피의 고해소</h4><p><b>캠프</b>에 들어서는 순간 <b>공포 0 정화 · 횃불 100% · HP 12% 회복</b>이 자동 발동하고 세 갈래 문이 열린다. <b>피의 고해소</b>는 ① <b>광기를 씻어낸다</b> → 광기 0% + <b>HP 8% 회복</b>(양초·침묵의 성소로 증폭) / ② <b>피의 대가로 치환</b> → 광기 0% + 코인 + 12초 피해 +15% 버프, 대가로 <b>HP 10% 희생 · 공포 +10%</b>(HP 최소 1).</p></section>
      <section class="guideCard wide"><h4>⑦ 4층 정복 → 5~8층 [진·심연] 해금</h4><p>4층 「공허의 왕좌」의 <b>동전의 공허왕</b>을 처음 처치하면 <b>[진·심연]</b>이 영구 해금된다. 이후 판부터 4층 보스 처치 시 <b>[안전 귀환(정산)]</b> 또는 <b>[5층 진·심연 강행]</b>을 선택한다 — 5층 침수된 철제 감옥 · 6층 피부 벗겨진 카타콤 · 7층 철의 고문 제단 · 8층 공허의 밑바닥의 보스를 모두 쓰러뜨리면 진 엔딩.</p></section>
      <section class="guideCard wide"><h4>⑧ 보스의 축복 · 중간보스 · 기묘 이벤트 (v2.4)</h4><p>층의 <b>절반 지점</b>에는 <b>중간보스</b>(층당 2종 중 1종)가 기다린다 — 쓰러뜨리면 유물·고등급 무기·GEM을 확정 획득. 층 보스를 처치하면 <b>보스의 축복 3택</b>(12종) 중 하나를 고른다. 축복은 <b>최대 3종류</b>까지 보유하며 <b>한 번 고른 축복은 교체 불가</b> — 대신 같은 축복을 다시 고르면 <b>최대 Lv.3까지 중첩</b>되어 효과가 배율로 강해진다. 3종류가 가득 차면 후보는 <b>보유 중인 축복(Lv.3 미만)</b>에서만 나오고, 모두 Lv.3이면 대신 <b>코인 60 · GEM 1 · HP 15% 회복</b> 대체 보상을 받는다. 탐험 방에는 <b>기묘 이벤트</b> 6종이 가끔 나타난다. 보스·중간보스를 <b>무피격(노히트)</b> 또는 <b>30초 이내</b>에 격파하면 추가 GEM·코인 보너스. 우하단 <b>[내 빌드]</b>에서 축복(Lv 표시)·유물·시너지를 한눈에 확인하라.</p></section>
      <section class="guideCard wide"><h4>⑨ v2.4.0 신규 5직업 · 무기 27종 · 유물 37종 · 시너지 21종</h4><p><b>신규 직업</b>: 태엽 고문관(태엽 전기톱) · 저주받은 악사(비명의 나팔포) · 깨진 거울 마녀(굴절 만화경) · 거머리 숙주(기생 혈포대) · 미친 광대(광대의 곡예 대낫창). <b>신규 무기 9종</b>: 태엽 전기톱 · 비명의 나팔포 · 굴절 만화경 · 기생 혈포대 · 광대의 곡예 대낫창 · 피 묻은 가시 권갑 · 사슬 고문 화로 · 패링 카타나 · 태엽 개틀링. <b>특수 유물 3종</b>: 🧭 찢어진 지도 조각(방 선택지 <b>3→4갈래</b>) · 🎒 도굴꾼의 등짐(무기 <b>슬롯 3칸</b>, PC <b>1/2/3</b> · 모바일 하단 3슬롯 스트립) · 🎲 속임수 주사위(층당 1회 <b>보스의 축복·기묘 이벤트 리롤</b>). <b>일반 유물 3종</b>: 🩸 굳은 피의 병(출혈 +35%) · 🔩 녹슨 태엽 스프링(Q 쿨 -15%) · 🔥 유황 불씨(연소 +40% · +1초). <b>신규 시너지 11종</b>은 유물·무기 조합으로 해금되며 도감에서 확인할 수 있다.</p></section>
      <section class="guideCard wide"><h4>⑩ v2.5.0 파티 플레이 (2~4인 실시간 협동)</h4><p>로비의 <b>👥 파티 플레이</b> → <b>방 만들기</b>(4~6자리 초대 코드) 또는 <b>코드로 참가</b>. 대기실에서 방장은 <b>출격</b>, 파티원은 <b>준비 완료</b>. 방장이 몹·문·다음을 정하고, <b>인원이 늘면 방도 커진다</b> — 2~3인 <b>1.8배</b>, 4인 <b>2.4배</b> 대형 방 + 카메라 추적. 몹 체력은 <b>2인 1.8배 · 3인 2.5배 · 4인 3.2배</b>. HP 0이면 바로 죽지 않고 <b>빈사</b>(시간 제한 없음) — 아군이 다가와 <b>E</b>로 부활하면 HP 30%, 방을 클리어하고 다음 방으로 가면 자동 소생. <b>전원 빈사면 전멸</b>. 랭킹은 <b>솔로 / 2인 / 3인 / 4인</b> 탭으로 모드별 분리 기록된다. 솔로 흐름은 그대로다.</p></section>
      <section class="guideCard wide"><h4>⑪ v2.5.3 신규 5직업 · 무기 31종 (신규 공용 무기 4종)</h4><p><b>신규 직업</b>: 혈월의 윤무자(혈월 차크람) · 재의 등불지기(사슬 고문 화로) · 무덤 사슬잡이(철제 유성추) · 백골 수집가(뼈톱 부메랑) · 가시사슬 형벌자(눈알 룬 사슬낫). <b>신규 무기 4종</b>: <b>혈월 차크람</b>(관통 후 0.3초 회전 → 회수 왕복 2타 · 출혈) · <b>철제 유성추</b>(넓은 사슬 강타 · 강한 넉백 · 확률 기절) · <b>뼈톱 부메랑</b>(곡선 궤적으로 다수 적 훑고 회수 · 출혈) · <b>눈알 룬 사슬낫</b>(낫 베기 + 사슬 연장 2단 타격 · 출혈 · 치명타 +12%). Q 스킬: 혈월 분열 난무(5갈래 분열·벽 2회 바운스·일괄 회수) · 꺼지지 않는 업화(횃불 +20% · 공포 -12% · 화상 고리) · 사슬 지옥 회오리(끌어당김 + 강타·기절) · 해골 뼈무덤(뼈가시 덫 + 영혼불 자폭 해골 3) · 혈사슬 오망진(X자 교차 절단·강한 출혈).</p></section>
      <section class="guideCard wide"><h4>⑫ v2.5.4 신규 23번째 직업 저주 재단사 · 32번째 무기 고딕 대가위</h4><p><b>저주 재단사</b>(고딕 대가위): 창백한 맨얼굴·붉은 실 흉터·다크 빅토리아 재단사 코트·어깨의 붉은 실타래 3개와 노란 줄자. <b>고딕 대가위</b>: 근거리 중무기(피해 22 · 주기 0.56초 · 사거리 124 · 원호 1.35rad · 출혈) — 공격 각도 <b>중앙선(±20°)</b>에 적중하면 <b>피해 +35%</b> · <b>치명타 시 치명타 데미지 +50%</b> · 진홍 X자 섬광. <b>Q 「싹둑 난도질」</b>(쿨 11초): 전방 부채꼴 초고속 4연속 가위질(0.10초 간격, 청·홍 초승달 궤적) · 피격 적을 붉은 실로 꿰매 2.5초 둔화 · 중앙선 적중 시 피해 +35%·치명타 데미지 +50% · 마지막 4타에 거대 백금-진홍 X자 일섬 폭발.</p></section>
      <section class="guideCard wide"><h4>⑬ v2.5.6 1차 신규 6직업(총 29직업) · 신규 무기 2종(총 34종) · 카타나 이름 변경</h4><p><b>신규 직업</b>: 참상의 서약 기사(나선 랜스) · 검은 뿔 폴암 기사(쌍월 방천화극) · 맹인 납도 검객(카타나) · 괴물 도축자(도살도) · 핏빛 광투사(피 묻은 가시 권갑) · 가면 무도회 결투사(핏빛 레이피어). <b>신규 무기 2종</b>: <b>나선 랜스</b>(근거리 찌르기 · 피해 24 · 주기 0.62초 · 사거리 165 · 원호 0.42rad · 초장거리 직선 일렬 관통 · 방패 무시 관통 · 소닉 충격파 고리 2겹 · 송곳 나선 찌르기) · <b>쌍월 방천화극</b>(근거리 중무기 · 피해 22 · 주기 0.54초 · 사거리 138 · 원호 1.5rad · 출혈 — <b>3연격 콤보</b>: 1타 횡베기 → 2타 역베기 → 3타 장거리 직선 관통 찌르기(사거리 165 · 원호 0.45rad · 피해 1.35배)). 기존 <b>패링 카타나</b>의 이름이 <b>카타나</b>로 바뀌었다. <b>Q 스킬</b>: 피의 성창 투창(투척 성창 착탄 폭발 + 창가시 + 3초 붉은 사슬 속박·출혈) · 쌍월 파천참(360° 쌍월 회전 베기 후 전방 지면 초승달 파쇄 폭발 · 광역 넉백·강출혈) · 심안 발도·납도(1.5초 발도 태세 중 이동·평타·패링 · 벤 적 발도 표식 → Q 재입력/만료 시 찰칵 납도 참격 일제 폭발 · 패링 성공 시 피해 대폭 증가 · 납도 후 쿨 시작) · 광란의 도축 난도질(전방 8연속 초고속 교차 난도질 0.06초 간격 · 광역 출혈 · 처치 시 HP 회복) · 철혈 연타·파쇄권(6연속 주먹 잔상 러시 후 정권 충격파 폭발 · 강한 넉백 + 1.2초 기절) · 심홍 결투 인장(원형 스텝으로 장미 인장 각인 → 0.4초 뒤 동시 관통 폭발 · 강출혈).</p></section>
      <section class="guideCard wide"><h4>⑭ v2.5.7 2차 신규 5직업(총 34직업) · 34무기 1:1 고유 주인 완성</h4><p><b>신규 직업</b>: 유황 방화광(유황 화염방사기) · 금서 서기관(피의 마도서) · 성채 석궁병(심연 석궁) · 마탄의 사수(장총 머스켓) · 중갑 탄약수(태엽 개틀링 기관총). <b>Q 스킬</b>: 유황 용광로 폭발(360° 유황 화염 고리 폭발 + 3초 유황 불장판 — 0.4초마다 지속 피해·화상·둔화) · 금서 해방·심연 촉수(거대 금서 환영 + 심연 촉수 여러 갈래 강타·출혈·1.8초 속박) · 공성 철창포(거대 공성 철창 직선 관통·강넉백, 벽/사거리 끝 착탄 시 충격파 파편 광역 폭발) · 일곱 번째 마탄(방 안 적들 사이 최대 7번 자동 도탄 연쇄 추적 관통 — 7번째 타격은 푸른·진홍 악마 불꽃 광역 폭발) · 과열 탄막 폭풍(3초간 전방 부채꼴 황동 탄환·붉은 예광탄 난사 — 탄피·넉백·화상, 시전 중 피해 35% 감소).</p></section>
      <section class="guideCard wide"><h4>⑮ v2.5.9 5대 극단 화신(총 39직업) · 신규 무기 5종(총 39종) · 정신(SANITY) Q 스킬 특화</h4><p><b>5대 극단 화신</b> — 스탯 하나만 10(MAX), 나머지 0. <b>파괴의 화신</b>(STR 10 · 흑요석 파쇄 망치 · Q 「대지 붕괴 · 단죄의 일격」) · <b>질풍의 화신</b>(SPD 10 · 질풍의 3지 클로 · Q 「무한 잔영 난무」) · <b>불멸의 화신</b>(VIT 10 · 피의 성채 대방패 · Q 「피의 요새 · 불멸의 포효」) · <b>욕망의 화신</b>(GREED 10 · 탐욕의 황금 대저울 · Q 「욕망의 태엽 슬롯」) · <b>깨달음의 화신</b>(SANITY 10 · 성흔의 만다라 광륜 · Q 「정화의 천벌」). <b>정신(SANITY) 상향</b>: 포인트당 <b>Q 스킬 피해 +4% · Q 쿨타임 -2%</b> 추가 (인런 <b>정신 집중</b>은 절반 효율로 회당 Q 피해 +2% · Q 쿨타임 -1%).</p></section>
      <section class="guideCard wide"><h4>⑯ v2.6.0 전 층 몹·중간보스·보스 8프레임 모션 · 욕망의 화신 Q 재조정 · 폰 모달/3슬롯 UI 수정</h4><p><b>8프레임 모션</b> — 전 층 일반 몹 26 · 중간보스 16 · 보스 8 = 50종 모두 <b>걷기 8프레임 루프</b> + <b>공격 8프레임</b>(선딜 0~4 → 타격 5 → 회수 6·7, 공격 뒤 묵직한 회수 홀드) 재생. 체급이 무거울수록 느리고 위압적(일반 5.5~7.5fps · 중간보스 4.1~4.8 · 보스 2.4~3.2). 파티 원격 몹도 같은 모션. <b>욕망의 화신 Q</b> — 제단 낙하 거리 132 · 제단 r 82 · 2타 반경 180 · 1타 넉백 완화(50). <b>폰 UI</b> — 축복·무기 비교 모달 세로 잘림 0(3슬롯 4열) · 모달 중 터치 버튼 숨김 · 닫힌 직후 0.25초 관통 입력 무시.</p></section>
      <section class="guideCard wide"><h4>⑰ v2.6.1 욕망의 화신 상향 · 생명(VIT) 상향 — 탐욕의 황금 대저울 · 욕망의 태엽 슬롯 · 고유 패시브 「탐욕의 저울」</h4><p><b>전용 무기 「탐욕의 황금 대저울」</b> — 피해 <b>23→29</b> · 공격 주기 <b>0.56→0.48초</b> (초당 DPS 41.1→60.4, 치명타 35% · 근접 평균 대비 충분한 손맛). 특성 그대로: 치명타 적중 시 추가 코인 드롭. <b>Q 「욕망의 태엽 슬롯」</b> — 1타 <b>×1.55 (+14)</b> (이전 ×1.25 +10) · 2타 3릴 배율: 트리플 왕관 <b>×2.6</b>(확정 치명 · 금화 14) · 트리플 성배 <b>×1.85</b>(HP 회복 · 공포 -10) · 해골 2일치 <b>×1.85</b> · 트리플 해골 <b>×1.65</b>(강출혈) · 불일치 <b>×1.35</b>(광기 +3). 제단 낙하 거리 132 · 반경 180 · 1타 넉백 50 은 v2.6.0 그대로. <b>고유 패시브 「탐욕의 저울」</b> — <b>보유 코인 50개당 피해 +6%</b> (최대 8스택 = <b>+48%</b> · 곱연산 · HUD에 현재 스택 칩 표시). <b>생명(VIT) 상향</b> — 로비 <b>VIT 1당 최대 HP +20</b>(기존 +10) · <b>받는 피해 -2%</b> / 칸 (합산 최대 35% 감쇄) · 인런 <b>생명 연마(upg.VIT)</b>는 절반 효율로 <b>최대 HP +10 · 받는 피해 -1%</b>/칸.</p></section>
      <section class="guideCard wide"><h4>⑱ v2.6.2 40번째 신규 직업 「무명의 노기사」 · 40번째 전용 무기 「서약의 강철검」 (4단계 자체 연마)</h4><p><b>무명의 노기사</b> — 기사가 될 재능도 작위도 얻지 못한 채 늙었지만 평생 갈고닦은 칼 실력과 기사도만은 놓지 않은 백발 안대의 종자(스탯 <b>2·2·2·2·2 = 10pt</b>, 200 GEM 해금). <b>고유 패시브 「이뤄지지 못한 기사도」</b> — 체력 <b>50% 이하</b>이거나 주변 <b>220px 이내 생존 파티원</b>이 있으면 <b>받는 피해 -10%</b>(VIT 감쇄와 별도 곱연산) · <b>치명타 확률 +15%</b> (HUD·내 빌드에 상태 표시). <b>전용 무기 「서약의 강철검」</b> — 교체 불가(슬롯 1 고정 · 도굴꾼의 등짐도 무기 교체 불가), 바닥·상자의 다른 무기는 <b>분해해 연마 XP + 코인으로 흡수</b>(일반 +25 · 희귀 +40 · 영웅 +60 · 심연 +85). 적 처치로도 연마 XP(일반 +6 · 엘리트/중간보스 +25 · 보스 +60) → <b>1단계 낡은 철검</b>(27·0.44·122) → <b>2단계 잘 닦인 강철검</b>(XP 100 · 피해 +25% · 사거리 132) → <b>3단계 다마스커스 명검</b>(XP 260 · 피해 +55% · 공속 +12% · 치명 +10% · 사거리 140) → <b>4단계 백은 극한의 명검</b>(XP 480 · 피해 +90% · 공속 +20% · 치명 +20% · 사거리 148 · <b>평타 궤적의 적 투사체 상쇄</b>). <b>Q 「백전노장의 검무 · 호위 일섬」</b>(쿨 10초, 마법·오라 없는 순수 강철 검술) — 시전 즉시 반경 <b>150px 적 투사체 전부 상쇄</b> → 조준 방향으로 짧게 파고들며 정밀 연참(1~2단계 2연참 / 3~4단계 3연속 난무 + 출혈·경직) → <b>4초간 호위 태세</b>(본인 받는 피해 <b>-35%</b>, 반경 220px 파티원 <b>-25%</b>).</p></section>
      <section class="guideCard wide"><h4>⑲ v2.6.3 모바일 상태창 컴팩트 축소 · 긴 버프 칩 문구 압축</h4><p><b>모바일 가로(컴팩트) 좌상단 상태창</b>만 작아졌다 — 최대 폭 <b>min(300px, 36vw)</b> · 판·해골 핏병 <b>42px</b> · HP 바 <b>12px</b>/나머지 게이지 <b>10px</b> · 아이콘 <b>13px</b> · 코인·층 폰트 축소로 차지 면적이 기존 대비 <b>~45% 작아져</b> 던전 시야를 가리지 않는다. 조이스틱 · 터치 버튼 · 미니맵 · 코인 강화/내 빌드 크기는 그대로. <b>버프 칩 1줄 고정 + 말줄임</b>(길면 …으로 잘리고, 마우스를 올리면 툴팁에 전체 설명). 무명의 노기사 칩 문구도 짧게: <b>「기사도 대기」</b> / <b>「기사도 발동 · 감쇄10% 치명+15%」</b> · <b>「서약검 1단계 · 24/100」</b>(4단계 MAX는 「서약검 4단계 · 극한」) — 단계 이름·상세 수치는 [내 빌드]와 무기 슬롯에 그대로 남는다. 데스크톱 상태창은 기존 크기 그대로.</p></section>
      <section class="guideCard wide"><h4>⑳ v2.6.4 41번째 「불탄 대장간 견습공」 · 42번째 「성당 시계탑 시계지기」 — 신규 직업 2종 · 전용 무기 2종 (총 42직업 · 42무기)</h4><p><b>불탄 대장간 견습공</b> — 전쟁과 불길에 스승의 대장간을 잃고 홀로 살아남아, 시뻘건 쇠망치로 괴물의 뼈를 두드리는 그을린 견습공(스탯 <b>근력 5 · 생명 5 = 10pt</b>, 200 GEM 해금). <b>전용/시작 무기 「달궈진 쐐기 망치」</b> — 한쪽은 평평하고 반대쪽은 뾰족한 쐐기형(크로스핀) 대장간 망치(피해 31 · 공격 주기 0.58초 · 사거리 124 · 부채꼴 1.48rad · 넉백 220), <b>평타 적중 시 짧은 화상(불씨) 틱</b> 부여, 공용 드롭 포함. <b>Q 「화덕 불티 강타」</b>(쿨 10초) — 조준 방향으로 <b>80px 짧게 도약</b>해 바닥을 강하게 내리찍어, 마법 오라 없이 순수한 <b>붉은 쇳가루 불꽃·불티 충격파(반경 140px)</b>를 터뜨려 광역 피해 + <b>화상</b> + <b>1.4초 기절</b>(보스 제외) + <b>강한 넉백</b>. <b>성당 시계탑 시계지기</b> — 무너진 대성당 시계탑에서 떼어 온 거대한 분침을 쥔 채, 초침처럼 끊김 없는 쾌속 연격으로 어둠을 베는 시계지기(스탯 <b>속도 6 · 정신 4 = 10pt</b>, 200 GEM 해금). <b>전용/시작 무기 「성당 대분침」</b> — 한쪽 면은 일자로 뻗고 반대쪽 끝에만 화살촉 미늘이 달린 비대칭 반화살촉 황동·흑철 시계바늘(투각 문양 + 원형 축 구멍)(피해 24 · 공격 주기 0.34초 · 사거리 126 · 부채꼴 1.35rad · 넉백 55, thrust 계열), 공용 드롭 포함. <b>Q 「자정의 12연타」</b>(쿨 9.5초) — 마법 원반·룬 없이 <b>순수 물리 12연속 시계방향 초고속 찌르기·베기 난타</b>(주변 반경 155px 내 적들을 12틱에 걸쳐 고속 연타 + 출혈, 바닥에 칼끝 긁힌 선 12가닥과 황동·강철 스파크만 남김). 두 직업 모두 파티 플레이에서 원격 평타·Q 이펙트가 동기화된다.</p></section>
      <section class="guideCard wide"><h4>㉑ v2.6.5 43번째 「탈영한 성벽 궁수」 · 43번째 무기 「성벽의 장궁」 — 활 차지 사격 시스템 · Q 「성벽의 화살비」 (총 43직업 · 43무기)</h4><p><b>탈영한 성벽 궁수</b> — 굶주린 성벽을 지키라는 미친 영주의 명령을 거부하고 장궁 하나만 메고 도망쳐 나온 탈영병(스탯 <b>속도 7 · 생명 3 = 10pt</b>, 200 GEM 해금). <b>전용/시작 무기 「성벽의 장궁」</b>(원거리 · 공용 드롭 포함) — <b>짧게 탭/클릭 = 속사</b>: 빠른 단발 화살(공 <b>19</b> · 쿨 <b>0.38초</b> · 관통 없음). <b>꾹 누르기 = 시위 당기기(차지 사격)</b>: 최대 <b>0.7초</b>까지 당길수록 캐릭터 둘레 차지 게이지가 차오르며 속도(최대 ×1.5)·사거리(최대 ×1.35)·피해량(최대 <b>2.1배 = 공 40 상당</b>)가 오르고, <b>풀차지 화살은 적 3체까지 일직선 관통</b>(중간 차지 2체 관통 · 풀차지 화살촉 금빛 번쩍임). 모바일 터치 공격 버튼도 꾹 누르면 차지된다. <b>Q 「성벽의 화살비」</b>(쿨 10초) — 조준 방향 전방 <b>190px</b> 지점 반경 <b>120px</b> 구역에 붉은·강철 화살 수십 발이 <b>수직 낙하</b>해 <b>8틱 다단히트</b> + <b>출혈</b>·<b>둔화</b>(1.5초). 마법 룬·오라 없이 순수 강철 화살과 먹선뿐이다. 파티 플레이에서도 차지 정도와 Q 이펙트가 원격 동기화된다.</p></section>
      <section class="guideCard wide"><h4>조작</h4><p><b>WASD/방향키</b> 이동 · <b>마우스 조준 + 좌클릭</b> 공격 · <b>Space</b> 구르기(무적) · <b>Q</b> 고유 스킬 · <b>E</b> 상호작용 · <b>1/2/3/Tab</b> 무기 교체(도굴꾼의 등짐 획득 시 3슬롯). 무기 슬롯은 <b>탄창과 장전이 각자 독립</b>되어, 스왑해도 장전은 뒤에서 계속 이어진다. 모바일은 좌하단 조이스틱과 우하단 버튼.</p></section>
    </div>
    <div class="mBtns"><button class="ironBtn blood" data-testid="guideOk"><span class="btnMain">알겠다</span><span class="btnSub">던전으로</span></button></div>`, 'guide rules');
  m.querySelector('[data-testid="guideOk"]').addEventListener('click', () => requestCloseModal());
  m.querySelector('[data-testid="guideClose"]').addEventListener('click', () => requestCloseModal());
  modalOpen('guide');
}
function playDeathCss() {
  document.body.animate([{ filter: 'brightness(1.6) saturate(0.4)' }, { filter: 'none' }], { duration: 500 });
}
function returnToLobby() {
  if (typeof partyLeave === 'function' && Party.status === 'run') partyLeave(true);   // v2.5.0 파티 런 종료 — 실시간 채널 정리
  run = null; player = null; enemies = []; pickups = []; fx = []; projectiles = []; zones = []; objects = []; texts = []; telegraphs = []; hounds = []; mines = []; parts = []; beams = []; bossRings = []; traps = [];
  App.mode = 'lobby'; closeModals();
  EL.hud.classList.add('hidden'); EL.lobby.classList.remove('hidden');
  renderLobby();
}

/* ============================================================
   HUD
   ============================================================ */
function showHud() { EL.hud.classList.remove('hidden'); EL.lobby.classList.add('hidden'); }
function slotStateOf(i) {
  if (!player) return { ammo: 0, reloadT: 0, reloadMax: 0 };
  return (player.slotState && player.slotState[i]) || { ammo: 0, reloadT: 0, reloadMax: 0 };
}
function updateSlotIcons(rerender) {
  if (!run || !player) return;
  const sc = (typeof slotCount === 'function') ? slotCount() : 2;
  [0, 1, 2].forEach(i => {
    const el = EL['slot' + (i + 1)]; if (!el) return;
    const on = i < sc;
    el.classList.toggle('hidden', !on);
    if (!on) return;
    const w = player.weapons[i], st = slotStateOf(i);
    el.classList.toggle('active', player.slot === i);
    el.classList.toggle('empty', !w);
    el.classList.toggle('reloading', !!(w && st.reloadT > 0));
    el.classList.remove('r0', 'r1', 'r2', 'r3');
    if (w) {
      el.classList.add(RARITY[w.rarity].tag);
      paintWeaponIcon(el.querySelector('canvas'), w);
      if (w.type === 'oath_steel_sword' && player.cls === 'nameless_knight') {
        /* v2.6.2 서약의 강철검 — HUD 슬롯에 현재 연마 단계 배지 */
        const ot = oathSwordTier();
        el.querySelector('.slotRar').textContent = `강철검 ${ot}단계 · ${oathTierName(ot)}`;
      } else el.querySelector('.slotRar').textContent = RARITY[w.rarity].ko + (w.curse ? ' · ' + CURSES[w.curse].ko.slice(0, 2) : '');
    } else {
      paintWeaponIcon(el.querySelector('canvas'), null);
      el.querySelector('.slotRar').textContent = '—';
    }
  });
  updateSlotText();
}
function updateSlotText() {
  if (!run || !player) return;
  const sc = (typeof slotCount === 'function') ? slotCount() : 2;
  [0, 1, 2].forEach(i => {
    const el = EL['slot' + (i + 1)]; if (!el || i >= sc) return;
    const w = player.weapons[i], st = slotStateOf(i);
    const nm = el.querySelector('.slotName');
    const rl = el.querySelector('.slotReload'), rlb = rl ? rl.querySelector('b') : null;
    if (!w) { nm.textContent = '빈 슬롯'; if (rl) rl.classList.remove('on'); return; }
    /* v2.6.2 서약의 강철검 — 슬롯에 연마 단계 + XP 게이지 표시 */
    if (w.type === 'oath_steel_sword' && player.cls === 'nameless_knight' && typeof OATH_SWORD_CFG !== 'undefined') {
      const ot = oathSwordTier(), need = oathNextXpNeed();
      nm.textContent = need == null ? `서약의 강철검 4단계 · XP MAX` : `서약의 강철검 ${ot}단계 · XP ${run.swordXp || 0}/${need}`;
      if (rl) rl.classList.remove('on');
      return;
    }
    const mag = wMag(w);
    if (mag > 0) {
      // v2.1 슬롯별 독립 탄창·장전 — 비활성 슬롯도 남은 장전 시간과 진행 바가 보인다
      if (st.reloadT > 0) {
        nm.textContent = `${player.slot === i ? '재장전' : '뒤에서 장전'} ${st.reloadT.toFixed(1)}s`;
        if (rl) { rl.classList.add('on'); rl.classList.toggle('bg', player.slot !== i); if (rlb) rlb.style.width = clamp(st.reloadT / (st.reloadMax || 1), 0, 1) * 100 + '%'; }
      } else {
        nm.textContent = `${WTYPES[w.type].ko} ${st.ammo}/${mag}`;
        if (rl) rl.classList.remove('on');
      }
    } else { nm.textContent = WTYPES[w.type].ko; if (rl) rl.classList.remove('on'); }
  });
}
let hudAcc = 0;
function updateHud() {
  if (!run || !player) return;
  const p = player;
  EL.hpFill.style.width = clamp(p.hp / p.maxHp * 100, 0, 100) + '%';
  EL.hpText.textContent = `${Math.max(0, Math.ceil(p.hp))} / ${p.maxHp}`;
  EL.torchFill.style.width = clamp(p.torch, 0, 100) + '%';
  EL.torchText.textContent = Math.round(p.torch) + '%';
  EL.fearFill.style.width = clamp(p.fear, 0, 100) + '%';
  EL.fearText.textContent = Math.round(p.fear) + '%';
  EL.madFill.style.width = clamp(p.madness, 0, 100) + '%';
  EL.madText.textContent = Math.round(p.madness) + '%';
  EL.coinText.textContent = run.coins;
  EL.gemText.textContent = save.gems;
  EL.hudFloor.textContent = `${run.floor}층 · ${run.floor}-${run.depth}`;
  const locked = coinUpgradeLocked();
  EL.btnCoinUp.classList.toggle('locked', locked);
  EL.btnCoinUp.querySelector('.lockIco').style.display = locked ? '' : 'none';
  EL.coinUpLbl.textContent = locked ? 'COMBAT LOCKED' : '코인 강화';
  // buff chips
  const chips = [];
  if (p.buffs.panic > 0) chips.push(`<span class="buffChip panic">공황 ${Math.ceil(p.buffs.panic)}s</span>`);
  if (p.buffs.overcome > 0) chips.push(`<span class="buffChip overcome">극복 ${Math.ceil(p.buffs.overcome)}s</span>`);
  if (p.buffs.frenzy > 0) chips.push(`<span class="buffChip frenzy">광폭 ${Math.ceil(p.buffs.frenzy)}s</span>`);
  if (p.buffs.collapse > 0) chips.push(`<span class="buffChip collapse">무너짐 ${Math.ceil(p.buffs.collapse)}s</span>`);
  if (p.buffs.dr > 0) chips.push(`<span class="buffChip buff">쇠사슬 방어 ${Math.ceil(p.buffs.dr)}s</span>`);
  if (p.buffs.dmgUp > 0) chips.push(`<span class="buffChip buff">피해 +15% ${Math.ceil(p.buffs.dmgUp)}s</span>`);
  if (p.rune) chips.push(`<span class="buffChip rune" data-testid="shieldChip">보호막 ${Math.ceil(p.rune.hp)}/${SHIELD_MAX}</span>`);
  if (p.buffs.lightT > 0) chips.push(`<span class="buffChip buff">광휘 ${Math.ceil(p.buffs.lightT)}s</span>`);
  if (p.buffs.veil > 0) chips.push(`<span class="buffChip panic">암흑 장막 ${Math.ceil(p.buffs.veil)}s</span>`);
  if ((p.madGrace || 0) > 0) chips.push(`<span class="buffChip buff">광기 안정 ${Math.ceil(p.madGrace)}s</span>`);
  /* v2.4.0 신규 버프 칩 */
  if (p.buffs.overclock > 0) chips.push(`<span class="buffChip buff" data-testid="chipOverclock">과열 태엽 공속 +35% ${Math.ceil(p.buffs.overclock)}s</span>`);
  if (p.buffs.carnivalT > 0) chips.push(`<span class="buffChip frenzy" data-testid="chipCarnival">광대의 원무 치명 +${Math.round((p.buffs.carnivalCrit || 0) * 100)}% · 공속 +${Math.round((p.buffs.carnivalSpd || 0) * 100)}% ${Math.ceil(p.buffs.carnivalT)}s</span>`);
  if (p.mirrorWall && p.mirrorWall.t > 0) chips.push(`<span class="buffChip rune" data-testid="chipMirrorWall">프리즘 방벽 ${Math.ceil(p.mirrorWall.t)}s</span>`);
  /* v2.6.1 욕망의 화신 고유 패시브 「탐욕의 저울」 — 보유 코인 50개당 피해 +6% (최대 8스택 = +48%) 현재 스택 칩 */
  if (p.cls === 'desire_avatar' && typeof desireGreedStacks === 'function') {
    const gs = desireGreedStacks();
    chips.push(`<span class="buffChip buff" data-testid="chipAvariceDesire" title="보유 코인 50개당 피해 +6% (최대 8스택 = +48%) — 현재 ${gs}스택 · 보유 코인 ${run.coins}">탐욕의 저울 +${Math.round(gs * 6)}% (${gs}/8)</span>`);
  }
  /* v2.6.2 호위 태세 파티원 경감 칩 — 무명의 노기사 Q 반경 220px 안의 다른 직업 파티원에게도 표시 */
  if (p.buffs.oathWard > 0) chips.push(`<span class="buffChip rune" data-testid="chipOathWard">호위 경감 받는 피해 -25% ${Math.ceil(p.buffs.oathWard)}s</span>`);
  /* v2.6.2 무명의 노기사 — 고유 패시브 「이뤄지지 못한 기사도」 상태 칩 · 호위 태세 버프 칩 · 연마 단계 (v2.6.3 긴 칩 문구 압축) */
  if (p.cls === 'nameless_knight' && typeof oathPassiveActive === 'function') {
    const pa = oathPassiveActive();
    chips.push(`<span class="buffChip ${pa ? 'buff' : 'rune'}" data-testid="chipOathPassive" title="이뤄지지 못한 기사도 — 체력 50% 이하이거나 반경 220px 이내 생존 파티원이 있으면 받는 피해 -10% · 치명타 확률 +15%">${pa ? '기사도 발동 · 감쇄10% 치명+15%' : '기사도 대기'}</span>`);
    if (p.buffs.oathGuard > 0) chips.push(`<span class="buffChip buff" data-testid="chipOathGuard">호위 태세 받는 피해 -35% ${Math.ceil(p.buffs.oathGuard)}s</span>`);
    if (typeof oathSwordTier === 'function') {
      const ot = oathSwordTier(), need = oathNextXpNeed();
      chips.push(`<span class="buffChip buff" data-testid="chipOathSword" title="서약의 강철검 ${ot}단계 · ${oathTierName(ot)}${need == null ? ' (MAX)' : ` — 연마 XP ${run.swordXp || 0}/${need}`}">서약검 ${ot}단계 · ${need == null ? '극한' : `${run.swordXp || 0}/${need}`}</span>`);
    }
  }
  if (typeof hasRelic === 'function') document.body.classList.toggle('hasPack', !!hasRelic('pack'));
  EL.buffRow.innerHTML = chips.join('');
  // v1.3 활성 시너지 인장 배지 — v2.5.5 1줄 압축 배지(0개 비움 · 1~2개 칩 1줄 · 3개↑ [✦ 시너지 N] 단일 배지)
  if (EL.synRow) {
    const syns = activeSynergies();
    const ssig = syns.map(s => s.id).join(',');
    if (EL.synRow.dataset.sig !== ssig) {
      EL.synRow.dataset.sig = ssig;
      if (!syns.length) EL.synRow.innerHTML = '';
      else if (syns.length >= 3) EL.synRow.innerHTML = `<button type="button" class="synChip synSummary" data-testid="syn-summary">✦ 시너지 ${syns.length}</button>`;
      else EL.synRow.innerHTML = syns.map(s => `<span class="synChip" title="${s.desc}" data-testid="syn-${s.id}">${s.icon || '✦'} ${s.ko}</span>`).join('');
    }
  }
  const rqc = $('relicQuickCount'); if (rqc) rqc.textContent = `${player.relics.length}/${RELICS.length}`;
  // relics
  const sig = player.relics.join(',');
  if (EL.relicRow.dataset.sig !== sig) {
    EL.relicRow.dataset.sig = sig;
    EL.relicRow.innerHTML = player.relics.map(id => `<div class="relicIco" data-relic="${id}" title="${RELIC_MAP[id].ko}: ${RELIC_MAP[id].desc}"><canvas width="52" height="52" data-relic="${id}"></canvas></div>`).join('');
    EL.relicRow.querySelectorAll('canvas').forEach(c => paintRelicIcon(c, c.dataset.relic, false));
    const tip = $('relicTip'); if (tip && !tip.classList.contains('hidden')) renderRelicTip();
  }
  // skill / roll cd — PC 하단 슬롯 + 모바일 터치 버튼 모두 쿨타임 숫자·마스크 표시
  const cls = CLASS_MAP[p.cls];
  syncSkillSkin(cls);
  const skMax = skillCdMax(p.cls, p.level);
  applyCd(EL.btnSkill, EL.skillCdMask, EL.skillCdTxt, p.skillCd, skMax);
  applyCd(EL.tSkill, EL.tSkillMask, EL.tSkillCdTxt, p.skillCd, skMax);
  const rcm = (typeof rollCdMax === 'function') ? rollCdMax() : 1.05;
  applyCd(EL.btnRoll, EL.rollCdMask, EL.rollCdTxt, p.rollCd, rcm);
  applyCd(EL.tRoll, EL.tRollMask, EL.tRollCdTxt, p.rollCd, rcm);
  updateAttackButton();
  // doors button — 3갈래 문 중앙 모달 자동 오픈은 폐지 (문 앞 접근 안내로 대체)
  EL.btnDoors.classList.add('hidden');
  // boss / miniboss bar (v2.2: 중간보스는 전용 MINIBOSS 철제 HP바)
  const boss = enemies.find(e => (e.boss || e.miniboss) && !e.dead);
  if (boss && boss.miniboss) {
    EL.bossBar.classList.add('hidden');
    if (EL.mbBar) {
      EL.mbBar.classList.remove('hidden');
      EL.mbName.textContent = boss.def.ko; EL.mbSub.textContent = 'MINIBOSS · ' + (boss.def.en || '');
      EL.mbFill.style.width = clamp(boss.hp / boss.maxHp * 100, 0, 100) + '%';
    }
  } else if (boss) {
    if (EL.mbBar) EL.mbBar.classList.add('hidden');
    EL.bossBar.classList.remove('hidden');
    EL.bossName.textContent = boss.def.ko; EL.bossSub.textContent = boss.def.en || '';
    EL.bossFill.style.width = clamp(boss.hp / boss.maxHp * 100, 0, 100) + '%';
  } else { EL.bossBar.classList.add('hidden'); if (EL.mbBar) EL.mbBar.classList.add('hidden'); }
  // interact hint — target = items/chest, objects (campfire/confession/altar), or door
  let hint = '';
  let hintKey = 'E';
  if (!App.modal && App.mode === 'run' && run.room) {
    const it = (typeof nearestInteractTarget === 'function') ? nearestInteractTarget() : null;
    if (it) {
      hint = it.kind === 'revive' ? ((it.ref && it.ref.name) || '파티원') + ' 부활시키기 (가까이서 누르기)'
        : it.kind === 'chest' ? '상자 열기' : it.kind === 'weapon' ? (player.cls === 'nameless_knight' ? `[${wFullName(it.ref.weapon)}] 분해 → 연마 흡수` : `[${wFullName(it.ref.weapon)}] 비교하기`) : it.kind === 'relic' ? '정체불명의 유물 확인' : it.kind === 'remains' ? '유해 회수'
        : it.kind === 'campfire' ? '캠프 모닥불 — 코인 강화' : it.kind === 'confession' ? '피의 고해소 — 광기를 다룬다' : it.kind === 'altar' ? '젬 추출 제단 — 300 코인 → 10 GEM'
        : it.kind === 'event' ? `기묘한 이벤트 — ${(EVENT_MAP[it.ref.evId] || {}).ko || '?'}`
        : it.kind === 'door' ? `${ROOMS[it.ref.type].ko} 문으로 진입`
        : it.kind === 'stairs' ? (it.ref && it.ref.mode === 'abyss' ? '5층 진·심연 하강 계단 · 되돌아갈 수 없음' : '다음 층으로 내려가기 · 되돌아갈 수 없음')
        : it.kind === 'exit_gate' ? '안전 귀환 출구 · 지금까지의 기록을 정산하고 돌아간다' : '상호작용';
    }
  }
  if (hint) { EL.interactHint.innerHTML = `<span class="key">${hintKey}</span> ${hint}`; EL.interactHint.classList.remove('hidden'); }
  else EL.interactHint.classList.add('hidden');
  updateSlotText();
  updateSlotIcons();
}

/* v2.1 HUD Q 스킬 버튼 — 직업별 고유 스킬 아이콘 + 짧은 스킬 이름 (PC 슬롯·모바일 터치 공용) */
function syncSkillSkin(cls) {
  if (!cls) return;
  if (EL.btnSkill && EL.btnSkill.dataset.cls !== cls.id) {
    EL.btnSkill.dataset.cls = cls.id;
    const cv = $('skillCv'); if (cv) paintSkillIcon(cv, cls);
    if (EL.skillLbl) EL.skillLbl.textContent = cls.skill.short || cls.skill.name;
    EL.btnSkill.title = `Q · ${cls.skill.name} — ${cls.skill.desc}`;
    EL.btnSkill.setAttribute('aria-label', `Q ${cls.skill.name}`);
  }
  if (EL.tSkill && EL.tSkill.dataset.cls !== cls.id) {
    EL.tSkill.dataset.cls = cls.id;
    const cv = $('tSkillCv'); if (cv) paintSkillIcon(cv, cls);
    if (EL.tSkillLbl) EL.tSkillLbl.textContent = cls.skill.short || cls.skill.name;
    EL.tSkill.title = `Q · ${cls.skill.name}`;
    EL.tSkill.setAttribute('aria-label', `Q ${cls.skill.name}`);
  }
}

/* 쿨타임 오버레이 + 남은 초 숫자 (PC HUD 슬롯 · 모바일 터치 버튼 공용) */
function applyCd(btn, mask, txt, cur, max) {
  if (!btn) return;
  const cooling = cur > 0.001;
  btn.classList.toggle('cooling', cooling);
  btn.classList.toggle('ready', !cooling);
  if (mask) mask.style.height = (max > 0 ? clamp(cur / max, 0, 1) * 100 : 0).toFixed(1) + '%';
  let label = '';
  if (cooling) label = (cur >= 10 ? String(Math.ceil(cur)) : cur.toFixed(1)) + 's';
  if (txt) txt.textContent = label;
  btn.dataset.cd = cooling ? cur.toFixed(2) : '0';
}

/* 근접 상호작용 대상이 있으면 우하단 공격 버튼이 [상호작용] 버튼으로 자동 전환 */
function updateAttackButton() {
  const btn = EL.tAttack; if (!btn) return;
  const it = (App.mode === 'run' && !App.modal && typeof nearestInteractTarget === 'function' && player) ? nearestInteractTarget() : null;
  App.nearInteract = it || null;
  const on = !!it;
  const mode = on ? 'interact' : 'attack';
  const lbl = on ? '상호작용' : '공격';
  if (btn.dataset.mode === mode && EL.tAttackLbl && EL.tAttackLbl.textContent === lbl) return;
  btn.classList.toggle('modeInteract', on);
  btn.dataset.mode = mode;
  if (EL.tAttackLbl) EL.tAttackLbl.textContent = lbl;
  btn.setAttribute('aria-label', on ? '상호작용' : '공격');
  if (!on) App.touchFire = false;
}

/* ---- parchment minimap ---- */
const MINI_GLYPH = { battle: '전', treasure: '보', camp: '캠', confession: '고', altar: '제', rift: '균', boss: '왕', miniboss: '중', '?': '?' };
const MINI_COL = { battle: '#c6403a', treasure: '#d9ae4a', camp: '#e0913e', confession: '#b150a6', altar: '#5a8fd6', rift: '#9a6bff', boss: '#ff3a30', miniboss: '#ff8a4a' };
function renderMini() {
  const cv = EL.miniCv; if (!cv || !run) return;
  const c = cv.getContext('2d'), W = cv.width, H = cv.height;
  c.clearRect(0, 0, W, H);
  const nodes = [];
  (run.path || []).forEach(p => nodes.push({ t: p.type, done: true }));
  if (run.room) nodes.push({ t: run.room.type, cur: true });
  if (run.doors && run.room && run.room.cleared) run.doors.forEach(d => nodes.push({ t: d.type, next: true }));
  else if (run.room && !run.room.cleared) { nodes.push({ t: '?', next: true }); }
  const perRow = 7, cw = (W - 14) / perRow, rh = 42;
  const rows = Math.max(1, Math.ceil(nodes.length / perRow));
  const startY = H - 30 - (rows - 1) * rh;
  c.save();
  // faded ink map grid in the background
  c.strokeStyle = 'rgba(92,58,30,0.16)'; c.lineWidth = 1;
  for (let gx = 12; gx < W; gx += 18) { c.beginPath(); c.moveTo(gx, 22); c.lineTo(gx, H - 4); c.stroke(); }
  for (let gy = 26; gy < H; gy += 18) { c.beginPath(); c.moveTo(6, gy); c.lineTo(W - 6, gy); c.stroke(); }
  // connecting dotted routes
  c.strokeStyle = '#5c3a1e'; c.lineWidth = 2; c.lineCap = 'round'; c.setLineDash([5, 4]);
  for (let i = 0; i < nodes.length - 1; i++) {
    const a = miniPos(i, nodes.length, perRow, cw, rh, startY, W), b = miniPos(i + 1, nodes.length, perRow, cw, rh, startY, W);
    c.beginPath(); c.moveTo(a.x, a.y); c.lineTo(b.x, b.y); c.stroke();
  }
  c.setLineDash([]);
  nodes.forEach((n, i) => {
    const p = miniPos(i, nodes.length, perRow, cw, rh, startY, W);
    if (n.done) {
      // sealed room — ink blot + crimson X
      c.fillStyle = 'rgba(40,22,10,0.16)'; c.beginPath(); c.arc(p.x, p.y, 13, 0, TAU); c.fill();
      c.strokeStyle = '#3a2410'; c.globalAlpha = .5; c.lineWidth = 2; c.beginPath(); c.arc(p.x, p.y, 12.5, 0, TAU); c.stroke(); c.globalAlpha = 1;
      c.lineCap = 'round';
      c.strokeStyle = '#2a0c0a'; c.lineWidth = 5.4; c.beginPath(); c.moveTo(p.x - 8, p.y - 8); c.lineTo(p.x + 8, p.y + 8); c.moveTo(p.x + 8, p.y - 8); c.lineTo(p.x - 8, p.y + 8); c.stroke();
      c.strokeStyle = '#8c1c18'; c.lineWidth = 3.4; c.beginPath(); c.moveTo(p.x - 8, p.y - 8); c.lineTo(p.x + 8, p.y + 8); c.moveTo(p.x + 8, p.y - 8); c.lineTo(p.x - 8, p.y + 8); c.stroke();
      c.fillStyle = '#5c3a1e'; c.font = 'bold 10px "Noto Serif CJK KR",serif'; c.textAlign = 'center'; c.fillText(MINI_GLYPH[n.t] || '?', p.x, p.y + 23);
    } else if (n.cur) {
      // current room — glowing gold seal
      c.save(); c.shadowColor = '#ffb13b'; c.shadowBlur = 10;
      c.fillStyle = '#2a1708'; c.beginPath(); c.arc(p.x, p.y, 14, 0, TAU); c.fill();
      c.strokeStyle = '#ffb648'; c.lineWidth = 3; c.beginPath(); c.arc(p.x, p.y, 14, 0, TAU); c.stroke();
      c.restore();
      c.strokeStyle = '#ffe6a8'; c.lineWidth = 1.2; c.beginPath(); c.arc(p.x, p.y, 10.5, 0, TAU); c.stroke();
      c.fillStyle = '#ffe6a8'; c.font = 'bold 12px "Noto Serif CJK KR",serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(MINI_GLYPH[n.t] || '?', p.x, p.y + 1); c.textBaseline = 'alphabetic';
      c.fillStyle = '#3d2512'; c.font = 'bold 9px Georgia'; c.fillText('NOW', p.x, p.y + 26);
      // spinning marker ticks
      c.strokeStyle = '#ffb648'; c.lineWidth = 2; c.beginPath(); c.arc(p.x, p.y, 17.5, App.time * 1.6, App.time * 1.6 + 1.1); c.stroke();
    } else {
      const col = MINI_COL[n.t] || '#6b4522';
      c.strokeStyle = col; c.lineWidth = 2.6; c.setLineDash(n.t === '?' ? [4, 3] : [6, 3]);
      c.beginPath(); c.arc(p.x, p.y, 12.5, 0, TAU); c.stroke(); c.setLineDash([]);
      c.fillStyle = col; c.font = 'bold 12px "Noto Serif CJK KR",serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(MINI_GLYPH[n.t] || '?', p.x, p.y + 1); c.textBaseline = 'alphabetic';
    }
  });
  // floor label
  c.fillStyle = '#3d2512'; c.font = 'bold 12px Georgia'; c.textAlign = 'left'; c.fillText('FLOOR ' + run.floor, 8, 15);
  c.textAlign = 'right'; c.fillText(run.depth + ' / ' + run.roomsPerFloor, W - 8, 15);
  c.fillStyle = '#8c1c18'; c.font = 'bold 9px "Noto Serif CJK KR",serif'; c.textAlign = 'left';
  c.fillText(run.room && run.room.cleared ? '문 앞에서 진입 · 뒤쪽 봉쇄' : '탐험 중', 8, 27);
  c.restore();
}
function miniPos(i, total, perRow, cw, rh, startY, W) {
  const row = Math.floor(i / perRow), col = i % perRow;
  const inRow = Math.min(perRow, total - row * perRow);
  const offsetX = (W - 14 - inRow * cw) / 2 + 7;
  return { x: offsetX + col * cw + cw / 2, y: startY + row * rh };
}

/* HUD frame-level animation (skull, cooldown masks) */
function hudFrame(dt) {
  if (App.mode !== 'run' || !player) return;
  paintSkullVial(EL.skullCv, player.hp / player.maxHp, App.time);
  updateAttackButton();
  hudAcc += dt;
  if (hudAcc >= 0.08) { hudAcc = 0; updateHud(); }
}

/* ============================================================
   TOUCH SCROLL — 로비 패널 · 모달 .mBody 손가락 스와이프 스크롤
   (가로/세로 90도 회전 모두에서 화면 이동량 → 로컬 세로 스크롤로 정확히 변환)
   ============================================================ */
let _touchScrollMomentum = 0;
function installTouchScroll() {
  let st = null;
  const hostFor = (t) => {
    if (!t || !t.closest) return null;
    const el = t.closest('.modal .mBody, #classGrid, #panelStats, #panelHero, #panelClasses, #lobbyMain');
    if (!el) return null;
    return (el.scrollHeight > el.clientHeight + 2) ? el : null;
  };
  const stopMomentum = () => { _touchScrollMomentum++; };
  document.addEventListener('touchstart', (e) => {
    stopMomentum();
    st = null;
    if (e.touches.length !== 1) return;
    if (App.mode === 'run' && !App.modal) return; // 전투 중에는 조이스틱/버튼이 터치를 소유
    const host = hostFor(e.target); if (!host) return;
    const tp = e.touches[0];
    st = { host, host0: e.target, id: tp.identifier, sx: tp.clientX, sy: tp.clientY, top: host.scrollTop, moved: false, lastD: 0, lastT: performance.now(), vel: 0 };
  }, { passive: true });
  document.addEventListener('touchmove', (e) => {
    if (!st) return;
    let tp = null;
    for (let i = 0; i < e.touches.length; i++) if (e.touches[i].identifier === st.id) { tp = e.touches[i]; break; }
    if (!tp) return;
    const dx = tp.clientX - st.sx, dy = tp.clientY - st.sy;
    if (!st.moved) { if (Math.hypot(dx, dy) < 7) return; st.moved = true; }
    if (e.cancelable) e.preventDefault();
    // 화면(스크린) 이동량 → 로컬 세로 스크롤 이동량
    //  landscape: 손가락을 위로(-dy) 밀면 아래로 스크롤(+scrollTop)
    //  rotated(90°): 로컬 세로축(+y) = 화면 -x 방향 → 손가락을 오른쪽(+dx)으로 밀면 아래로 스크롤
    const dScroll = App.rot ? dx : -dy;
    const maxTop = Math.max(0, st.host.scrollHeight - st.host.clientHeight);
    const target = clamp(st.top + dScroll, 0, maxTop);
    st.host.scrollTop = target;
    const now = performance.now(), dt = Math.max(8, now - st.lastT);
    const inst = (dScroll - st.lastD) / dt * 16;
    st.vel = st.vel * 0.55 + inst * 0.45;
    st.lastD = dScroll; st.lastT = now;
  }, { passive: false });
  const end = (e) => {
    if (!st) return;
    const s = st; st = null;
    if (s.moved && Math.abs(s.vel) > 1.2) {
      const maxTop = Math.max(0, s.host.scrollHeight - s.host.clientHeight);
      let v = clamp(s.vel, -34, 34); const id = ++_touchScrollMomentum;
      const step = () => {
        if (id !== _touchScrollMomentum) return;
        s.host.scrollTop = clamp(s.host.scrollTop + v, 0, maxTop);
        v *= 0.90;
        if (Math.abs(v) > 0.5 && s.host.isConnected) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }
  };
  document.addEventListener('touchend', end);
  document.addEventListener('touchcancel', end);
}

/* ============================================================
   PWA — 앱 설치 버튼 · 전체화면 전환
   ============================================================ */
function isStandaloneDisplay() {
  if (App.forceStandalone || App.installed) return true;
  if (navigator.standalone === true) return true;
  try {
    if (window.matchMedia && (window.matchMedia('(display-mode: standalone)').matches || window.matchMedia('(display-mode: fullscreen)').matches)) return true;
  } catch (e) { }
  return false;
}
function updateInstallBtn() {
  const b = EL.btnInstall; if (!b) return;
  b.classList.toggle('hidden', isStandaloneDisplay());
  b.classList.toggle('hasPrompt', !!App.installEvt);
}
function openInstallGuide() {
  const m = openModal(`
    <h3>앱으로 설치하기</h3><div class="mSub">INSTALL TO HOME SCREEN · OFFLINE PLAY</div>
    <div class="bloodRule"></div>
    <p style="text-align:center">이 게임을 휴대폰 <b>홈 화면 / 앱 서랍</b>에 설치하면 주소창 없이 전체화면으로 실행되고 오프라인에서도 열린다.</p>
    <ul class="installSteps">
      <li><b>크롬(Chrome)</b> — 주소창 오른쪽 <b>⋮ 메뉴</b> → <b>앱 설치</b> (또는 <b>홈 화면에 추가</b>)</li>
      <li><b>삼성 인터넷</b> — 하단 <b>≡ 메뉴</b> → <b>현재 페이지 추가</b> → <b>홈 화면</b></li>
      <li><b>사파리(iPhone)</b> — 하단 <b>공유</b> 버튼 → <b>홈 화면에 추가</b></li>
      <li><b>웹 주소</b> — <b>rule0504.github.io/no-return/</b> 를 크롬에서 열면 설치 배너·메뉴가 뜬다.</li>
    </ul>
    <div class="mBtns"><button class="ironBtn blood" data-testid="installGuideClose"><span class="btnMain">알겠다</span><span class="btnSub">닫기</span></button></div>`, 'guide');
  m.querySelector('[data-testid="installGuideClose"]').addEventListener('click', () => requestCloseModal());
  modalOpen('guide');
}
function onInstallClick() {
  const ev = App.installEvt;
  if (ev && typeof ev.prompt === 'function') {
    App.installEvt = null;
    try {
      ev.prompt();
      const ch = ev.userChoice;
      if (ch && ch.then) ch.then(() => { updateInstallBtn(); toast('앱 설치 선택을 받았다', 'gold'); }).catch(() => { updateInstallBtn(); });
      else { updateInstallBtn(); toast('앱 설치 선택을 받았다', 'gold'); }
    } catch (e) { openInstallGuide(); }
    return;
  }
  openInstallGuide();
}
function onFsChange() {
  const fs = !!(document.fullscreenElement || document.webkitFullscreenElement);
  document.body.classList.toggle('fsMode', fs);
  const lbl = EL.btnFullscreen ? EL.btnFullscreen.querySelector('.acctLbl') : null;
  if (lbl) lbl.textContent = fs ? '전체화면 종료' : '전체화면';
  try { setTimeout(resize, 60); } catch (e) { }
}
function toggleFullscreen() {
  const d = document, de = d.documentElement;
  const fsEl = d.fullscreenElement || d.webkitFullscreenElement;
  if (fsEl) {
    const ex = d.exitFullscreen || d.webkitExitFullscreen; if (ex) { try { const p = ex.call(d); if (p && p.catch) p.catch(() => { }); } catch (e) { } }
    return;
  }
  const req = de.requestFullscreen || de.webkitRequestFullscreen;
  if (!req) { toast('이 브라우저는 전체화면을 지원하지 않는다', 'red'); return; }
  try {
    const p = req.call(de, { navigationUI: 'hide' });
    const lock = () => { try { if (screen.orientation && screen.orientation.lock) { const lp = screen.orientation.lock('landscape'); if (lp && lp.catch) lp.catch(() => { }); } } catch (e) { } };
    if (p && p.then) p.then(lock).catch(() => { toast('전체화면 전환에 실패했다 — 브라우저 메뉴를 확인해라', 'red'); });
    else lock();
  } catch (e) { toast('전체화면 전환에 실패했다', 'red'); }
}
function bindPwa() {
  window.addEventListener('beforeinstallprompt', (e) => { e.preventDefault(); App.installEvt = e; updateInstallBtn(); });
  window.addEventListener('appinstalled', () => { App.installEvt = null; App.installed = true; updateInstallBtn(); toast('앱 설치 완료! 홈 화면에서 실행할 수 있다', 'gold'); });
  document.addEventListener('fullscreenchange', onFsChange);
  document.addEventListener('webkitfullscreenchange', onFsChange);
  try { const mqFs = window.matchMedia('(display-mode: fullscreen)'); if (mqFs.addEventListener) mqFs.addEventListener('change', updateInstallBtn); } catch (e) { }
  updateInstallBtn(); onFsChange();
}

/* ============================================================
   INPUT
   ============================================================ */
function bindInput() {
  window.addEventListener('keydown', (e) => {
    const code = e.code;
    if (['Space', 'Tab', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].indexOf(code) >= 0) e.preventDefault();
    if (e.repeat) { App.keys[code] = true; return; }
    App.keys[code] = true;
    if (App.mode !== 'run') {
      if (App.modal && code === 'Escape') { requestCloseModal(); }
      return;
    }
    if (App.modal) { if (code === 'Escape') { e.preventDefault(); requestCloseModal(); } return; }
    if (code === 'Space') tryRoll();
    else if (code === 'KeyQ') useSkill();
    else if (code === 'KeyE') interact();
    else if (code === 'Digit1') swapWeapon(0);
    else if (code === 'Digit2') swapWeapon(1);
    else if (code === 'Digit3') swapWeapon(2);
    else if (code === 'Tab') swapWeapon(null);
    else if (code === 'KeyP') App.paused = !App.paused;
  });
  window.addEventListener('keyup', (e) => { App.keys[e.code] = false; });
  window.addEventListener('blur', () => { App.keys = {}; App.mouse.down = false; App.touchFire = false; });
  const cvs = EL.cv;
  // logical pointer position (accounts for 90deg rotated portrait container)
  cvs.addEventListener('pointermove', (e) => {
    if (e.pointerType === 'touch') return;
    const lp = screenToLogical(e.clientX, e.clientY); App.mouse.x = lp.x; App.mouse.y = lp.y;
  });
  cvs.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'touch') {
      // v2.6.0 모달 직후 250ms 관통 가드 — 닫힌 직후의 문 진입 탭·공격 탭 무시
      if (performance.now() < (App.modalGuardUntil || 0)) return;
      // 모바일: 문 또는 인월드 문 안내 패널을 탭하면 방 진입 경고로
      const lp = screenToLogical(e.clientX, e.clientY);
      if (App.mode === 'run' && !App.modal && typeof doorHitTest === 'function') {
        const dr = doorHitTest(lp.x, lp.y);
        if (dr) { e.preventDefault(); chooseDoor(dr.idx); }
      }
      return;
    }
    if (e.button === 0) { App.mouse.down = true; const lp = screenToLogical(e.clientX, e.clientY); App.mouse.x = lp.x; App.mouse.y = lp.y; }
  });
  window.addEventListener('pointerup', (e) => { if (e.pointerType !== 'touch') App.mouse.down = false; });
  cvs.addEventListener('contextmenu', (e) => e.preventDefault());

  // ---- touch joystick ----
  const joy = EL.joy, knob = EL.joyKnob;
  const setJoy = (e) => {
    const r = joy.getBoundingClientRect();
    const c0 = screenToLogical(r.left + r.width / 2, r.top + r.height / 2);
    const lp = screenToLogical(e.clientX, e.clientY);
    let dx = lp.x - c0.x, dy = lp.y - c0.y; const size = App.rot ? r.height : r.width;
    const max = size / 2 - 12, len = Math.hypot(dx, dy);
    if (len > max) { dx = dx / len * max; dy = dy / len * max; }
    App.joy.x = dx / max; App.joy.y = dy / max; App.joy.active = true;
    knob.style.transform = `translate(${dx}px,${dy}px)`;
  };
  const endJoy = () => { App.joy.active = false; App.joy.x = 0; App.joy.y = 0; knob.style.transform = ''; };
  joy.addEventListener('pointerdown', (e) => { e.preventDefault(); joy.setPointerCapture(e.pointerId); setJoy(e); });
  joy.addEventListener('pointermove', (e) => { if (App.joy.active) { e.preventDefault(); setJoy(e); } });
  joy.addEventListener('pointerup', endJoy); joy.addEventListener('pointercancel', endJoy);
  const holdBtn = (el, on, off) => {
    el.addEventListener('pointerdown', (e) => { e.preventDefault(); on(); });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(ev => el.addEventListener(ev, () => off && off()));
  };
  /* v2.6.0 모달 직후 250ms 터치 관통 가드 — 모달이 막 닫힌 뒤의 입력은 무시한다 */
  const modalGuard = () => (performance.now() < (App.modalGuardUntil || 0));
  holdBtn(EL.tAttack, () => {
    if (modalGuard()) return;
    if (App.mode === 'run' && !App.modal && typeof nearestInteractTarget === 'function' && player) {
      const it = nearestInteractTarget();
      if (it) { interact(); return; }
    }
    // 빠른 탭도 즉시 한 번 공격이 나가도록 pointerdown에서 바로 발사 (+ 홀드 연사)
    // v2.6.5 성벽의 장궁 — 누르는 즉시 발사하지 않고 updateRun 의 차지(홀드) → 떼는 순간 속사/차지 발사에 맡긴다
    App.touchFire = true;
    const _cwT = (player && player.weapons) ? player.weapons[player.slot] : null;
    if (player && player.atkCd <= 0 && player.reloadT <= 0 && !(_cwT && _cwT.type === 'wall_longbow')) doAttack();
  }, () => { App.touchFire = false; });
  EL.tRoll.addEventListener('pointerdown', (e) => { e.preventDefault(); if (modalGuard()) return; tryRoll(); });
  EL.tSkill.addEventListener('pointerdown', (e) => { e.preventDefault(); if (modalGuard()) return; useSkill(); });
  EL.tSwap.addEventListener('pointerdown', (e) => { e.preventDefault(); if (modalGuard()) return; swapWeapon(null); });

  // ---- HUD buttons ----
  EL.btnSkill.addEventListener('click', () => useSkill());
  EL.btnRoll.addEventListener('click', () => tryRoll());
  EL.btnCoinUp.addEventListener('click', () => { if (coinUpgradeLocked()) toast('COMBAT LOCKED — 전투 중에는 강화할 수 없다', 'red'); else openCoinUpModal(); });
  // v1.3 인런 유물 확인 — 탭/클릭 → 모달, 호버 → 미니 패널
  const bq = $('btnRelicQuick'); if (bq) bq.addEventListener('click', () => openRelicQuickModal());
  EL.relicRow.addEventListener('click', () => openRelicQuickModal());
  // v2.5.5 시너지 칩·압축 배지 탭/클릭 → 상세 창 (모달이 열려 있지 않을 때만)
  if (EL.synRow) EL.synRow.addEventListener('click', (e) => {
    if (App.modal) return;
    const chip = e.target && e.target.closest ? e.target.closest('.synChip') : null;
    if (!chip) return;
    e.preventDefault(); e.stopPropagation();
    openRelicSheet();
  });
  [EL.relicRow, bq].forEach(el => {
    if (!el) return;
    el.addEventListener('mouseenter', () => { if (!player) return; renderRelicTip(); const tp = $('relicTip'); if (tp) tp.classList.remove('hidden'); });
    el.addEventListener('mouseleave', () => { const tp = $('relicTip'); if (tp) tp.classList.add('hidden'); });
  });
  // v1.3 효과음 음소거 토글 (로비 헤더 · 전투 HUD)
  const bml = $('btnMuteLobby'), bmh = $('btnMuteHud');
  const onMuteClick = (e) => { if (e) { e.preventDefault(); e.stopPropagation(); } SFX.resume(); const on = SFX.toggle(); toast(on ? '효과음 켬' : '효과음 음소거', on ? 'gold' : 'violet'); };
  if (bml) bml.addEventListener('click', onMuteClick);
  if (bmh) bmh.addEventListener('click', onMuteClick);
  updateMuteBtns();
  EL.slot1.addEventListener('click', () => { if (modalGuard()) return; swapWeapon(0); });
  EL.slot2.addEventListener('click', () => { if (modalGuard()) return; swapWeapon(1); });
  if (EL.slot3) EL.slot3.addEventListener('click', () => { if (modalGuard()) return; swapWeapon(2); });
  EL.btnDoors.addEventListener('click', () => { if (modalGuard()) return; openDoorsModal(); });
  EL.interactHint.addEventListener('click', () => { if (modalGuard()) return; interact(); });

  // ---- PWA · 전체화면 버튼 ----
  EL.btnInstall.addEventListener('click', onInstallClick);
  EL.btnFullscreen.addEventListener('click', toggleFullscreen);
  EL.btnFullscreenHud.addEventListener('click', toggleFullscreen);
  // ---- lobby buttons ----
  EL.btnEnter.addEventListener('click', () => { if (save.classes[App.curClass] && !save.classes[App.curClass].unlocked) return; startRun(); showHud(); });
  EL.btnUnlock.addEventListener('click', () => {
    const id = App.curClass, c = CLASS_MAP[id];
    if (save.classes[id].unlocked) return;
    if (unlockClass(id)) { sfx('relic'); toast(`${c.ko} 해금 완료! 이제 출정할 수 있다`, 'violet'); renderLobby(); }
    else { const tile = EL.classGrid.querySelector(`[data-cls="${id}"]`); if (tile) { tile.classList.remove('shake'); void tile.offsetWidth; tile.classList.add('shake'); } }
  });
  EL.btnReset.addEventListener('click', () => { resetStats(App.curClass); toast('스탯을 초기화했다 (무료)', 'gold'); renderLobby(); });
  EL.btnCodex.addEventListener('click', () => openCodex());
  EL.btnLevelUp.addEventListener('click', () => {
    if (!save.classes[App.curClass].unlocked) { toast('잠긴 생존자 — 먼저 해금하라', 'red'); return; }
    const c = levelCost(save.classes[App.curClass].level);
    if (c != null && doLevelUp(App.curClass)) { sfx('gem'); toast(`LV.${save.classes[App.curClass].level} 달성 — 자유 포인트 +1`, 'violet'); renderLobby(); }
    else if (c == null) toast('이미 최대 레벨이다', 'red'); else toast('GEM이 부족하다', 'red');
  });
}

/* v1.3 음소거 버튼 표시 동기화 */
function updateMuteBtns() {
  const on = SFX.enabled, ic = on ? '🔊' : '🔇';
  const bml = $('btnMuteLobby'), bmh = $('btnMuteHud');
  if (bml) {
    bml.classList.toggle('off', !on);
    const ico = bml.querySelector('.acctIco'), lbl = bml.querySelector('.acctLbl');
    if (ico) ico.textContent = ic; if (lbl) lbl.textContent = on ? '효과음' : '음소거';
    bml.setAttribute('aria-label', on ? '효과음 음소거' : '효과음 켜기');
  }
  if (bmh) { bmh.textContent = ic; bmh.classList.toggle('off', !on); bmh.setAttribute('aria-label', on ? '효과음 음소거' : '효과음 켜기'); }
}

/* ============================================================
   RESIZE / BOOT / LOOP
   ============================================================ */
/* v2.5.2 — 안전 영역 실측(env) + Android 엣지투엣지 웹뷰(픽클 미니앱 등) 폴백.
   상태바·내비게이션·노치가 웹뷰 위를 덮는 기기에서도 로비 헤더·HUD 가 잘리지 않게 #app 전체를 안전 영역 안에 넣는다. */
function readSafeInsets() {
  let t = 0, r = 0, b = 0, l = 0;
  const pr = document.getElementById('safeProbe');
  if (pr) {
    const cs = getComputedStyle(pr);
    t = parseFloat(cs.paddingTop) || 0; r = parseFloat(cs.paddingRight) || 0; b = parseFloat(cs.paddingBottom) || 0; l = parseFloat(cs.paddingLeft) || 0;
  }
  const ua = navigator.userAgent || '';
  if (/Android/i.test(ua)) {
    const sh = (window.screen && screen.height) || 0, sw = (window.screen && screen.width) || 0;
    const vw = window.innerWidth, vh = window.innerHeight;
    const fullBleed = sh > 0 && Math.abs(sh - vh) < 70 && Math.abs(sw - vw) < 8;
    let mqFull = false; try { mqFull = !!(window.matchMedia && window.matchMedia('(display-mode: fullscreen)').matches); } catch (e) { }
    if (fullBleed && !mqFull) {
      if (t < 52) t = 52;                              // 상태바 + 상단 오버레이 여유
      if (sh - vh < 10 && b < 24) b = 24;              // 내비게이션 바까지 웹뷰 높이에 안 빠져 있을 때만
    }
  }
  return { t: Math.round(t), r: Math.round(r), b: Math.round(b), l: Math.round(l) };
}
function screenToLogical(clientX, clientY) {
  const a = App.ins || { t: 0, r: 0, b: 0, l: 0 };
  if (!App.rot) return { x: clientX - a.l, y: clientY - a.t };
  // #app is rotated 90deg clockwise inside the safe area: physical = (Vw - sar - ly, sat + lx)
  return { x: clientY - a.t, y: window.innerWidth - a.r - clientX };
}
function resize() {
  const portrait = window.matchMedia('(orientation: portrait)').matches;
  App.rot = portrait;
  const ins = readSafeInsets(); App.ins = ins;
  const pvw = window.innerWidth, pvh = window.innerHeight;
  const vw = portrait ? (pvh - ins.t - ins.b) : (pvw - ins.l - ins.r);
  const vh = portrait ? (pvw - ins.l - ins.r) : (pvh - ins.t - ins.b);
  App.W = vw; App.H = vh;
  const rs = document.documentElement.style;
  rs.setProperty('--sat', ins.t + 'px'); rs.setProperty('--sab', ins.b + 'px'); rs.setProperty('--sal', ins.l + 'px'); rs.setProperty('--sar', ins.r + 'px');
  document.body.classList.toggle('rot', portrait);
  App.compact = vh <= 640;                               // v2.5.2 — 소형 디벗(1024×600) 포함: 낮은 가로 화면은 컴팩트 레이아웃
  document.body.classList.toggle('compact', App.compact);
  document.body.classList.toggle('tiny', vh <= 340);   // v2.2.2 — 아주 낮은 가로 화면/좁은 세로 회전(360×640 등)용 컴팩트 축소
  document.body.classList.toggle('narrowHead', vw < 1280);   // v2.2.2 — 로비 헤더가 한 줄에 들어가게 라벨 숨김(태블릿·크롬북 1024×600 등)
  const app = $('app');
  if (app) {
    if (portrait) {
      app.style.left = '0px'; app.style.top = '0px'; app.style.right = 'auto'; app.style.bottom = 'auto';
      app.style.width = vw + 'px'; app.style.height = vh + 'px';
      app.style.transformOrigin = '0 0';
      app.style.transform = 'translate(' + (ins.r + vh) + 'px, ' + ins.t + 'px) rotate(90deg)';   // 회전(90°) 후 x∈[r, r+vh], y∈[t, t+vw] 안전 영역 배치
    } else {
      app.style.left = ''; app.style.top = ''; app.style.right = ''; app.style.bottom = '';
      app.style.width = ''; app.style.height = ''; app.style.transform = ''; app.style.transformOrigin = '';
    }
  }
  App.dpr = Math.min(2, window.devicePixelRatio || 1);
  EL.cv.width = Math.round(App.W * App.dpr); EL.cv.height = Math.round(App.H * App.dpr);
  if (darkCv) { darkCv.width = EL.cv.width; darkCv.height = EL.cv.height; }
  App.touchMode = ('ontouchstart' in window) || (navigator.maxTouchPoints > 0) || App.W < 820;
  document.body.classList.toggle('touchMode', App.touchMode);
  App.touchWide = App.touchMode && vh >= 560 && vw >= 960;   // v2.5.2 — 터치 태블릿: 조이스틱 위 슬롯 스트립 표시
  document.body.classList.toggle('touchWide', App.touchWide);
  if (typeof fitClassTileNames === 'function') fitClassTileNames();
}
function loop(ts) {
  requestAnimationFrame(loop);
  if (!App.last) App.last = ts;
  let dt = (ts - App.last) / 1000; App.last = ts;
  if (dt > 0.06) dt = 0.06; if (dt < 0) dt = 0;
  App.time += dt;
  if (App.hitstop > 0) {
    // 미세 히트스톱 — 타격 순간의 짧은 정지
    App.hitstop = Math.max(0, App.hitstop - dt);
    render();
    hudFrame(0);
    return;
  }
  if (App.mode === 'run' && !App.modal && !App.paused) {
    updateRun(dt);
  } else if (App.mode === 'run' && App.modal) {
    // keep animations alive lightly
    updateFx(0);
  }
  if (typeof partySync === 'function') partySync(dt);   // v2.5.0 파티 실시간 동기화(위치 12Hz 스로틀·이벤트 브로드캐스트·HUD)
  render();
  hudFrame(dt);
}

function boot() {
  // v1.3 첫 사용자 제스처에서 Web Audio 자동 resume (모바일/크롬 오토플레이 정책)
  ['pointerdown', 'touchstart', 'keydown'].forEach(ev => window.addEventListener(ev, () => SFX.resume(), { passive: true }));
  // cache elements
  ['lobby', 'hud', 'cv', 'game', 'classGrid', 'statRows', 'heroCv', 'heroKo', 'heroEn', 'heroSkillName', 'heroSkillDesc', 'heroLvNum', 'heroSkillCv', 'heroSkillScale', 'heroBase', 'heroLocked', 'heroStageLock',
    'btnLevelUp', 'lvCost', 'btnEnter', 'btnUnlock', 'unlockSub', 'btnReset', 'btnCodex', 'codexCount', 'lobbyGems', 'bestRec', 'freePtsNum', 'statHint', 'btnRankings', 'btnGuide', 'skillLbl', 'tSkillCv', 'tSkillLbl',
    'hpFill', 'hpText', 'torchFill', 'torchText', 'fearFill', 'fearText', 'madFill', 'madText', 'coinText', 'gemText', 'hudFloor', 'buffRow',
    'relicRow', 'synRow', 'btnCoinUp', 'coinUpLbl', 'slot1', 'slot2', 'slot3', 'btnSkill', 'btnRoll', 'skillCdMask', 'rollCdMask', 'skullCv', 'miniCv',
    'modalRoot', 'toast', 'joy', 'joyKnob', 'tAttack', 'tRoll', 'tSkill', 'tSwap', 'btnInstall', 'btnFullscreen', 'btnFullscreenHud',
    'tAttackLbl', 'tSkillMask', 'tSkillCdTxt', 'tRollMask', 'tRollCdTxt', 'skillCdTxt', 'rollCdTxt'].forEach(id => { EL[id] = $(id); });
  EL.cv = $('game'); EL.cv = EL.cv; EL.cv = $('game');
  EL.modalRoot = $('modalRoot'); EL.toast = $('toast');

  // dynamic HUD elements
  const hud = $('hud');
  const bossBar = document.createElement('div'); bossBar.id = 'bossBar'; bossBar.className = 'hidden';
  bossBar.innerHTML = `<div class="bName" id="bossName"></div><div class="bSub" id="bossSub"></div><div class="bTrack"><div class="bFill" id="bossFill"></div></div>`;
  hud.appendChild(bossBar);
  EL.bossBar = bossBar; EL.bossName = bossBar.querySelector('#bossName'); EL.bossSub = bossBar.querySelector('#bossSub'); EL.bossFill = bossBar.querySelector('#bossFill');
  /* v2.2 중간보스 전용 MINIBOSS 철제 HP바 */
  const mbBar = document.createElement('div'); mbBar.id = 'mbBar'; mbBar.className = 'hidden'; mbBar.dataset.testid = 'mbBar';
  mbBar.innerHTML = `<div class="mbTag">☠ MINIBOSS ☠</div><div class="mbName" id="mbName"></div><div class="mbSub" id="mbSub"></div><div class="mbTrack"><div class="mbFill" id="mbFill"></div><i class="mbRivet l"></i><i class="mbRivet r"></i></div>`;
  hud.appendChild(mbBar);
  EL.mbBar = mbBar; EL.mbName = mbBar.querySelector('#mbName'); EL.mbSub = mbBar.querySelector('#mbSub'); EL.mbFill = mbBar.querySelector('#mbFill');
  const hint = document.createElement('div'); hint.id = 'interactHint'; hint.className = 'hidden'; hint.dataset.testid = 'interactHint';
  hud.appendChild(hint); EL.interactHint = hint;
  const btnDoors = document.createElement('button'); btnDoors.id = 'btnDoors'; btnDoors.className = 'ironBtn small hidden'; btnDoors.dataset.testid = 'btnDoors';
  btnDoors.textContent = '앞쪽 문 선택'; hud.appendChild(btnDoors); EL.btnDoors = btnDoors;

  save = loadSave();
  ctx = $('game').getContext('2d');
  bgCv = document.createElement('canvas'); bgCv.width = 1200; bgCv.height = 800;
  darkCv = document.createElement('canvas'); darkCtx = darkCv.getContext('2d');
  // gothic iron SVG ornaments + textures as CSS custom properties
  if (typeof installOrnaments === 'function') installOrnaments();
  if (typeof ASSET_URI !== 'undefined') {
    const rs = document.documentElement.style;
    ['tex_iron', 'tex_parch', 'tex_wall', 'tex_floor'].forEach(k => { if (ASSET_URI[k]) rs.setProperty('--' + k.replace('_', '-'), 'url("' + ASSET_URI[k] + '")'); });
    if (ASSET_URI.iron_plate) rs.setProperty('--tex-iron', 'url("' + ASSET_URI.iron_plate + '")');
    if (ASSET_URI.lobby_bg) rs.setProperty('--lobby-bg', 'url("' + ASSET_URI.lobby_bg + '")');
    if (ASSET_URI.parchment) rs.setProperty('--tex-paper', 'url("' + ASSET_URI.parchment + '")');
  }
  // canvases for skill/roll icons
  paintSkillIcon($('skillCv'), CLASS_MAP.exec); paintRollIcon($('rollCv'));

  // v2.5.2 — 안전 영역 실측용 프로브(env(safe-area-inset-*) 패딩 값 읽기)
  if (!document.getElementById('safeProbe')) { const sp = document.createElement('div'); sp.id = 'safeProbe'; sp.setAttribute('aria-hidden', 'true'); document.body.appendChild(sp); }
  resize();
  window.addEventListener('resize', resize);
  window.addEventListener('orientationchange', () => setTimeout(resize, 60));
  window.addEventListener('fullscreenchange', resize);
  if (window.matchMedia) { const mqO = window.matchMedia('(orientation: portrait)'); if (mqO.addEventListener) mqO.addEventListener('change', resize); }
  bindInput();
  installModalClickGuard();
  if (EL.btnRankings) EL.btnRankings.addEventListener('click', () => openRankingsModal());
  const bParty = $('btnParty'); if (bParty) bParty.addEventListener('click', () => openPartyModal());
  if (EL.btnGuide) EL.btnGuide.addEventListener('click', () => openGameGuideModal());
  renderLobby();
  // load keyed high-quality sprites, then repaint whatever needs them
  loadGfx(() => {
    renderLobby();
    if (run && run.room) paintRoomBg(bgCv, run.floor, run.room.seed);
    if (App.mode === 'run' && run && run.room && run.room.cleared && !App.modal && run.doors) { /* modal stays closed */ }
    if (App.modal && App.modal.type === 'doors') openDoorsModal();
  });
  bindPwa();
  installTouchScroll();
  requestAnimationFrame(loop);
  if (typeof cloudInit === 'function') cloudInit();
}

/* ============================================================
   QA / DEBUG API
   ============================================================ */
/* ============================================================
   QA GEOMETRY — 실제 그려진 픽셀 반경/각도 ↔ 판정 도형 검증
   ============================================================ */
function measureFxPixels(f, size) {
  const S = size || 520, cv = document.createElement('canvas'); cv.width = cv.height = S;
  const c = cv.getContext('2d'); c.translate(S / 2, S / 2);
  const ff = Object.assign({}, f, { x: 0, y: 0, clipR: 0, clipSec: null });
  if (ff.t == null) ff.t = (ff.dur || 0.3) * 0.45;
  drawFx(c, ff);
  const A = ff.arc ? ff.arc / 2 : Math.PI, aim = ff.aim || 0;
  let maxR = 0, maxAng = 0, ink = 0; const dat = c.getImageData(0, 0, S, S).data;
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    if (dat[(y * S + x) * 4 + 3] < 46) continue;
    const dx = x + 0.5 - S / 2, dy = y + 0.5 - S / 2, r = Math.hypot(dx, dy); ink++;
    if (r > maxR) maxR = r;
    if (ff.arc && r > 14) { const da = Math.abs(angDiff(Math.atan2(dy, dx), aim)); if (da > maxAng) maxAng = da; }
  }
  return { maxR: +maxR.toFixed(1), maxAng: +maxAng.toFixed(3), ink, range: ff.range || ff.r1 || ff.r || null, arc: ff.arc || null };
}
function measureProjectilePixels(p) {
  const S = 120, cv = document.createElement('canvas'); cv.width = cv.height = S;
  const c = cv.getContext('2d'); c.translate(S / 2, S / 2);
  const pp = Object.assign({ x: 0, y: 0, ang: 0, spin: 0, rarity: 0, col: '#ffe0a0', team: 'p' }, p);
  drawProjectile(c, pp);
  const dat = c.getImageData(0, 0, S, S).data; let fwd = 0, back = 0, hw = 0, maxR = 0, ink = 0;
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    if (dat[(y * S + x) * 4 + 3] < 170) continue;
    const lx = x + 0.5 - S / 2, ly = y + 0.5 - S / 2; ink++;
    if (lx > fwd) fwd = lx; if (-lx > back) back = -lx; if (Math.abs(ly) > hw) hw = Math.abs(ly);
    const r = Math.hypot(lx, ly); if (r > maxR) maxR = r;
  }
  return { fwd: +fwd.toFixed(1), back: +back.toFixed(1), hw: +hw.toFixed(1), maxR: +maxR.toFixed(1), ink };
}

window.__NR = {
  get save() { return save; }, get run() { return run; }, get player() { return player; },
  get enemies() { return enemies; }, get pickups() { return pickups; }, get objects() { return objects; },
  get fx() { return fx; }, get projectiles() { return projectiles; }, get zones() { return zones; }, get parts() { return parts; }, get beams() { return beams; }, get bossRings() { return bossRings; }, get telegraphs() { return telegraphs; }, get mines() { return mines; }, get hounds() { return hounds; },
  get texts() { return texts; }, get traps() { return traps; }, get FLOOR_TRAPS() { return FLOOR_TRAPS; }, get FLOOR_AMB() { return FLOOR_AMB; }, get FLOOR_ELITES() { return FLOOR_ELITES; }, get FLOOR_ENEMY_POOLS() { return FLOOR_ENEMY_POOLS; }, get ABYSS_CFG() { return ABYSS_CFG; }, get WEAPON_POSE() { return WEAPON_POSE; }, get WEAPON_SPRITE() { return WEAPON_SPRITE; }, get HAND_WEAPON_SPRITE() { return HAND_WEAPON_SPRITE; },
  get FAMILY_MOTION() { return FAMILY_MOTION; }, get WEAPON_FAMILY() { return WEAPON_FAMILY; }, get CLASS_FAMILY() { return CLASS_FAMILY; }, get HAND_ANCHOR_FAM() { return HAND_ANCHOR_FAM; }, get FAMILY_KEYS() { return Object.keys(FAMILY_MOTION); },
  get gfxReady() { return GFX_READY; }, get gfxCount() { return Object.keys(GFX).length; },
  get SHIELD_MAX() { return SHIELD_MAX; }, get SHIELD_CHARGE() { return SHIELD_CHARGE; }, get PLAYER_BASE_HP() { return PLAYER_BASE_HP; }, get STAT_MAX() { return STAT_MAX; }, get MAX_LEVEL() { return MAX_LEVEL; }, get LV_COST() { return LV_COST; }, get UPG_MAX() { return UPG_MAX; }, get UPG_DESC() { return UPG_DESC; }, get SKILL_LV_CFG() { return SKILL_LV_CFG; }, get FREE_PTS_BASE() { return FREE_PTS_BASE; },
  get MAD_CFG() { return MAD_CFG; }, get HEAL_CFG() { return HEAL_CFG; }, get CURSED_CFG() { return CURSED_CFG; }, get CURSED_PREFIX() { return CURSED_PREFIX; }, get SYNERGIES() { return SYNERGIES; }, get SYNERGY_MAP() { return SYNERGY_MAP; }, get SFX() { return SFX; },
  App,
  state() {
      const snap = { mode: App.mode, modal: App.modal ? App.modal.type : null, gems: save ? save.gems : 0, curClass: App.curClass, time: App.time, abyssUnlocked: save ? !!save.abyssUnlocked : false };
    if (run && player) {
      snap.run = { floor: run.floor, depth: run.depth, roomsPerFloor: run.roomsPerFloor, midDepth: (typeof minibossDepth === 'function' ? minibossDepth() : 0), roomType: run.room ? run.room.type : null, cleared: run.room ? run.room.cleared : false,
        coins: run.coins, gemsEarned: run.gemsEarned, gemLog: Object.assign({}, run.gemLog), kills: run.kills, upg: Object.assign({}, run.upg), path: run.path.slice(), prevSealed: run.prevSealed,
        doors: run.doors ? run.doors.map(d => d.type) : null, doorX: run.doors ? run.doors.map(d => d.x) : null, newCodex: run.newCodex.slice(), fearBranches: run.fearBranches.slice(), madBranches: run.madBranches.slice(), victory: run.victory, summary: run.summary || null, abyssChosen: run.abyssChosen || null, clearedCause: run.clearedCause || null, rankRecorded: !!run.rankRecorded,
        blessings: (run.blessings || []).slice(), blessStacks: Object.assign({}, run.blessStacks || {}), rerolls: run.rerolls ? Object.assign({}, run.rerolls) : null, doorCount: run.doorCount || 3, eventMods: run.eventMods ? Object.assign({}, run.eventMods) : null, eventsDone: run.eventsDone || 0, mbKills: run.mbKills || 0, bonusGems: run.bonusGems || 0, noHitWins: run.noHitWins || 0, speedWins: run.speedWins || 0, mbType: run.mbType || null,
        fight: run.fight ? { kind: run.fight.kind, name: run.fight.name, t: +run.fight.t.toFixed(2), hits: run.fight.hits, active: !!run.fight.active, result: run.fight.result || null } : null };
      snap.player = { cls: player.cls, level: player.level, x: Math.round(player.x), y: Math.round(player.y), hp: player.hp, maxHp: player.maxHp, fear: +player.fear.toFixed(2), madness: +player.madness.toFixed(2), torch: +player.torch.toFixed(2), skillCdMax: skillCdMax(player.cls, player.level), shieldMax: SHIELD_MAX,
        coins: run.coins, slot: player.slot, skillCd: +player.skillCd.toFixed(2), rollCd: +player.rollCd.toFixed(2), rollT: +player.rollT.toFixed(2), invuln: +player.invuln.toFixed(2),
        weapons: player.weapons.map(w => w ? { type: w.type, rarity: w.rarity, curse: w.curse } : null), relics: player.relics.slice(), ammo: player.ammo, reloadT: +player.reloadT.toFixed(2),
        slotStates: (player.slotState || []).map(s => ({ ammo: s.ammo, reloadT: +s.reloadT.toFixed(2), reloadMax: +(s.reloadMax || 0).toFixed(2) })),
        buffs: Object.assign({}, player.buffs), madGrace: +(player.madGrace || 0).toFixed(2), madLock: !!player.madLock, fearLock: !!player.fearLock, swingDir: player.swingDir || 1, rune: player.rune ? player.rune.hp : 0, stats: Object.assign({}, player.stats), alloc: save.classes[player.cls] ? Object.assign({}, save.classes[player.cls].alloc) : null, guillotineMark: player.guillotineMark || 0, ghosts: (player.ghosts || []).length, recoilT: +player.recoilT.toFixed(2), rollCdMax: +rollCdMax().toFixed(2),
        blessBarrierCd: +(player.blessBarrierCd || 0).toFixed(2), echoQ: (player.echoQ || []).length, leechT: +(player.leechT || 0).toFixed(2), sheet: (typeof playerSheetFrame === 'function' && player) ? playerSheetFrame(player) : null,
        mirrorWall: player.mirrorWall ? +player.mirrorWall.t.toFixed(2) : 0, leechSkillLeft: player.leechSkillLeft || 0, leechWinHeal: player.leechWinHeal || 0, leechHealCd: +(player.leechHealCd || 0).toFixed(2),
        gait: player.gait ? { phase: +player.gait.phase.toFixed(3), beat: player.gait.beat, moving: player.gait.moving, stepCount: player.gait.stepCount, liftL: +player.gait.liftL.toFixed(2), liftR: +player.gait.liftR.toFixed(2), strideL: +player.gait.strideL.toFixed(2), strideR: +player.gait.strideR.toFixed(2), bob: +player.gait.bob.toFixed(2), sway: +player.gait.sway.toFixed(2) } : null,
        atkMotion: player.atkAnim ? (() => { const ap = playerAtkPhase(player); return { active: true, phase: ap.phase, k: +ap.k.toFixed(3), arm: +ap.arm.toFixed(3), lean: +ap.lean.toFixed(3), lunge: +ap.lunge.toFixed(2), pose: ap.pose, dur: +player.atkAnim.dur.toFixed(3), frame: ap.frame, fam: ap.fam || null }; })() : { active: false, phase: 'idle', k: 0, arm: 0, lean: 0, lunge: 0, pose: null, frame: null, fam: null },
        grip: (() => { const w = player.weapons[player.slot]; const WP = (w && typeof WEAPON_POSE !== 'undefined') ? WEAPON_POSE[w.type] : null; return { type: w ? w.type : null, pose: WP ? WP.pose : null, twoHand: WP ? !!WP.twoHand : false, tilt: WP ? WP.tilt : 0, family: w ? ((typeof weaponFamily === 'function') ? weaponFamily(w.type) : null) : null }; })(), faceDir: player.faceDir || 1 };
      snap.light = +lightRadius().toFixed(1);
      snap.beams = beams ? beams.length : 0;
      snap.traps = (traps || []).map(t => ({ id: t.id, kind: t.kind, ko: t.ko, x: Math.round(t.x), y: Math.round(t.y), r: t.r, state: t.state, k: +t.k.toFixed(2), dmg: t.dmg }));
      snap.bossRings = bossRings ? bossRings.length : 0;
      snap.enemies = enemies.filter(e => !e.dead).map(e => ({ uid: e.uid, type: e.type, ko: e.def.ko, x: Math.round(e.x), y: Math.round(e.y), hp: Math.round(e.hp), maxHp: e.maxHp, boss: e.boss, elite: e.elite, miniboss: !!e.miniboss, cursed: !!e.cursed, name: e.name || '', prefix: e.prefix || '', r: e.r, dmg: e.dmg, kind: e.cursedKind || '', pattern: e.pattern, lastPattern: e.lastPattern || '', atkAnim: +(e.atkAnim || 0).toFixed(2), chargeT: +(e.chargeT || 0).toFixed(2) }));
      snap.pickups = pickups.map(p => ({ kind: p.kind, x: Math.round(p.x), y: Math.round(p.y), weapon: p.weapon ? { type: p.weapon.type, rarity: p.weapon.rarity, curse: p.weapon.curse } : undefined, id: p.id }));
      snap.objects = objects.map(o => ({ kind: o.kind, x: o.x, y: o.y, opened: !!o.opened, used: !!o.used, evId: o.evId || null }));
      snap.telegraphs = (typeof telegraphs !== 'undefined' ? telegraphs : []).map(t => ({ kind: t.kind, x: Math.round(t.x), y: Math.round(t.y), r: t.r || 0, dur: t.dur, t: +t.t.toFixed(2), len: t.len || 0, ang: t.ang != null ? +t.ang.toFixed(2) : null, name: t.name || '' }));
      const nd = (typeof nearestDoor === 'function') ? nearestDoor() : null;
      snap.nearDoor = nd ? { idx: nd.idx, type: nd.type, x: nd.x } : null;
      snap.doorPanel = nd ? true : false;
      const ni = (typeof nearestInteractTarget === 'function') ? nearestInteractTarget() : null;
      snap.nearInteract = ni ? { kind: ni.kind, label: ni.label || '' } : null;
    }
    snap.attackBtn = EL.tAttack ? { mode: EL.tAttack.dataset.mode || 'attack', label: EL.tAttackLbl ? EL.tAttackLbl.textContent : '', cls: EL.tAttack.className } : null;
    snap.cd = { skill: EL.skillCdTxt ? EL.skillCdTxt.textContent : '', roll: EL.rollCdTxt ? EL.rollCdTxt.textContent : '', tSkill: EL.tSkillCdTxt ? EL.tSkillCdTxt.textContent : '', tRoll: EL.tRollCdTxt ? EL.tRollCdTxt.textContent : '',
      skillCooling: EL.btnSkill ? EL.btnSkill.classList.contains('cooling') : false, skillReady: EL.btnSkill ? EL.btnSkill.classList.contains('ready') : false, rollCooling: EL.btnRoll ? EL.btnRoll.classList.contains('cooling') : false, rollReady: EL.btnRoll ? EL.btnRoll.classList.contains('ready') : false,
      tSkillCooling: EL.tSkill ? EL.tSkill.classList.contains('cooling') : false, tSkillReady: EL.tSkill ? EL.tSkill.classList.contains('ready') : false, tRollCooling: EL.tRoll ? EL.tRoll.classList.contains('cooling') : false, tRollReady: EL.tRoll ? EL.tRoll.classList.contains('ready') : false };
    return snap;
  },
  startRun, enterRoom, afterClear, chooseDoor, confirmDoor, interact, useSkill, tryRoll, swapWeapon, doAttack, openChest, hurtPlayer, damageEnemy, killEnemy, spawnEnemy, lightRadius, rollCdMax, upgCost, calcDamage, critChance, moveSpeed, atkInterval, skillCdMax, skillDmgMul, skillCdMul, freePoints, classStats, levelCost, normClassState, hasBlessing, blessLv, blessingEffectText, synergyReqText, rollDoors, doorXsFor, applyRelicAcquire, slotCount, applyBurn, applyBleed, leechHeal, paintRoomBg, drawDarkness, drawScreenFx, drawFx, drawPlayer, drawParticle, drawProjectile, spawnFloorWeapon, dropWeaponAtFeet, weaponDropWire, weaponDropFromWire, readSafeInsets,
  updateRun, updateEnemies, updateProjectiles, updateZones, offerBossBlessing, buyUpgrade, applyEvent, startReload, hurtPlayerRaw: hurtPlayer, isInDark,
  /* v2.5.0 파티 */ party: {
    state: partyDebug, create: partyCreate, join: partyJoin, leave: partyLeave, toggleReady: partyToggleReady, start: partyHostStart, open: openPartyModal,
    send: partySend, roomInfo: partyRoomInfo, announceRoom: partyHostAnnounceRoom, announceClear: partyHostAnnounceClear,
    reviveSelf: partyReviveSelf, down: partyDownPlayer, wipe: partyWipe, downTick: partyDownTick, reviveTick: partyReviveTick, startRevive: partyStartRevive, wipeNow: partyWipe,
    get Party() { return Party; }, get CFG() { return PARTY_CFG; }, get ROOM_SCALE() { return PARTY_ROOM_SCALE; }, get HP_SCALE() { return PARTY_HP_SCALE; },
    members: partyMembers, nearestDowned: partyNearestDowned, pickTarget: partyPickEnemyTarget, refreshLobby: refreshPartyLobbyUI, openLobby: openPartyLobbyModal,
    guestAddDrop: partyGuestAddDrop, removeDropById: partyRemoveDropById, nextDropId: partyNextDropId, hostSendDrop: partyHostSendDrop, guestRequestDrop: partyGuestRequestDrop, requestChest: partyGuestRequestChest
  },
  returnToLobby, closeModals, requestCloseModal, modalOpen, renderLobby, updateHud, updateSlotIcons, updateSlotText, openDoorsModal, openCoinUpModal, openRelicModal, openWeaponModal, openCodex, openCampModal, openConfessionModal, openAltarModal, persist, openAccountModal, openRankingsModal, openGameGuideModal, openAbyssStairsModal, openExitGateModal, openStairsModal, openVictoryModal, playerAtkPhase, drawPlayerLegs, drawWeaponArm, wHandBack, wHandFront, weaponGrip2World, weaponSpriteInfo, handWeaponSpriteInfo, drawWeaponShape, drawHandWeaponSprite, paintWeaponIcon, spawnTraps, recordRunResult, openBlessingModal, openBuildModal, openEventModal, applyBlessing, rollBlessingChoices, fightClearBonus, replayBonusBanner, spawnRoomEvent, applyEvent, updateMiniboss, drawTelegraph, drawEventObj, paintBlessIcon, playerSheetFrame, drawPlayerSheetFrame, applyCurseEcho,
  get BLESSINGS() { return BLESSINGS; }, get BLESSING_MAP() { return BLESSING_MAP; }, get MINIBOSS_BY_FLOOR() { return MINIBOSS_BY_FLOOR; }, get EVENTS() { return EVENTS; }, get EVENT_MAP() { return EVENT_MAP; }, get CURSES() { return CURSES; }, get CURSE_IDS() { return CURSE_IDS; }, get BONUS_CFG() { return BONUS_CFG; }, get MINIBOSS_CFG() { return MINIBOSS_CFG; }, get EVENT_CFG() { return EVENT_CFG; },
  cloud: {
    get session() { return sbRead(); }, get name() { return sbName(); }, get status() { return sbStatus; }, get dbg() { return sbDbg; }, get meta() { return sbMetaRead(); },
    get pending() { return !!sbTimer; },
    merge: sbMergeSaves, norm: sbNormSave, sync: cloudSync, flush: cloudFlush, touch: cloudTouch, event: cloudEvent, logout: cloudLogout,
    signIn: sbSignIn, signUp: sbSignUp, open: openAccountModal, refresh: sbRefresh, idOf: sbIdOf, pageLeave: cloudPageLeave,
    rankFetch: sbRankFetch, rankPush: sbRankPush, rankLocal: rankLocalRead, rankRows: () => sbRankRows, get rankState() { return sbRankState; }, get rankErr() { return sbRankErr; }
  },
  nearestDoor, doorHitTest, doorPanelRect, nearestInteractable, nearestInteractTarget, openRelicQuickModal, openRelicSheet, renderRelicTip, updateMuteBtns, candleMul, cursedChanceForFloor, activeSynergies, hasSynergy, syncSynergies, sfx,
  geom: {
    sectorHitsCircle, projHitsCircle, enemyHit,
    slashSpriteFor, slashInkExtent,
    measureFx: measureFxPixels, measureProjectile: measureProjectilePixels,
    get PROJ_SHAPE() { return PROJ_SHAPE; }, get WEAPON_FX() { return WEAPON_FX; }, get BOSS_HIT_CAP() { return BOSS_HIT_CAP; }, get SLASH_STYLE() { return SLASH_STYLE; }
  },
  parryProfile, get PARRY_CFG() { return PARRY_CFG; },
  install: { get hasPrompt() { return !!App.installEvt; }, update: updateInstallBtn, click: onInstallClick, get guide() { return openInstallGuide; } },
  fs: { toggle: toggleFullscreen, get active() { return !!(document.fullscreenElement || document.webkitFullscreenElement); } },
  test: {
    setGems(n) { save.gems = n; persist(); renderLobby(); },
    setCoins(n) { run.coins = n; updateHud(); },
    setFear(v) { player.fear = clamp(v, 0, 100); player.fearLock = false; if (player.fear >= 100) triggerFearThreshold(); updateHud(); },
    setMadness(v) { player.madness = clamp(v, 0, 100); player.madLock = false; if (player.madness >= 100) resolveMadness(); updateHud(); },
    setTorch(v) { player.torch = clamp(v, 0, 100); updateHud(); },
    setHP(v) { player.hp = clamp(v, 0, player.maxHp); updateHud(); },
    setSkillCd(v) { player.skillCd = v; updateHud(); },
    setRollCd(v) { player.rollCd = v; updateHud(); },
    killEnemies() { enemies.slice().forEach(e => { if (!e.dead) { e.hp = 0; killEnemy(e); } }); },
    damageEnemies(n) { enemies.slice().forEach(e => { if (!e.dead) damageEnemy(e, n || 10, {}); }); },
    spawnEnemy(type, dx, dy, opts) { return spawnEnemy(type, { x: clamp(player.x + (dx || 100), 90, 870), y: clamp(player.y + (dy || 0) - 100, 170, 520) }, opts); },
    hurt(n, cause) { const g = player.god; player.god = false; player.invuln = 0; player.rollT = 0; hurtPlayer(n, cause || '시험의 칼날'); player.god = g; },
    killPlayer(cause) { player.god = false; player.hp = 1; player.invuln = 0; player.rollT = 0; player.rune = null; player.shroudUsed = true; player.hp = 0; die(cause || '어둠의 손아귀'); },
    setDoors(types) { const xs = doorXsFor(types.length); run.doorCount = types.length; run.doors = types.map((t, i) => ({ type: t, idx: i, x: xs[i] || xs[0], sealed: false })); renderMini(); updateHud(); },
    spawnWeapon(type, rarity, curse) { const w = mkWeapon(type || 'revolver', rarity == null ? 2 : rarity, curse === undefined ? 'madness' : curse); const p = { kind: 'weapon', x: player.x + 36, y: player.y - 6, r: 20, weapon: w, seed: 1 }; pickups.push(p); return p; },
    spawnRelic(id) { const rid = id || rollRelicForDrop() || 'chalice'; const p = { kind: 'relic', x: player.x + 36, y: player.y - 6, r: 20, id: rid, seed: 1 }; pickups.push(p); return p; },
    addRelic(id) { if (player && player.relics.indexOf(id) < 0) { player.relics.push(id); if (typeof applyRelicAcquire === 'function') applyRelicAcquire(id); refreshHudWeapons(true); updateHud(); if (typeof syncSynergies === 'function') syncSynergies(); } },
    removeRelic(id) { if (player) player.relics = player.relics.filter(x => x !== id); updateHud(); },
    spawnRune() { pickups.push({ kind: 'rune', x: player.x, y: player.y, r: 16, seed: 1 }); },
    spawnChest() { const o = { kind: 'chest', x: player.x + 60, y: player.y - 40, r: 30, opened: false, seed: 1 }; objects.push(o); return o; },
    teleport(x, y) { player.x = x; player.y = y; },
    openChest(o) { openChest(o); },
    unlockAll() { CLASSES.forEach(c => save.classes[c.id].unlocked = true); persist(); renderLobby(); },
    clearSave() { localStorage.removeItem(SAVE_KEY); save = defaultSave(); run = null; player = null; App.mode = 'lobby'; closeModals(); EL.hud.classList.add('hidden'); EL.lobby.classList.remove('hidden'); renderLobby(); },
    setStandalone(v) { App.forceStandalone = !!v; updateInstallBtn(); },
    setInstallInstalled(v) { App.installed = !!v; updateInstallBtn(); },
    equip(type, rarity, curse) { const w = mkWeapon(type || 'greatsword', rarity == null ? 0 : rarity, curse === undefined ? null : curse); player.weapons[0] = w; player.slot = 0; if (player.slotState) { player.slotState[0] = { ammo: wMag(w), reloadT: 0, reloadMax: 0 }; } else { player.ammo = wMag(w); player.reloadT = 0; } player.atkCd = 0; player.swingT = 0; refreshHudWeapons(true); updateHud(); return w; },
    wMag, mkWeapon,
    resolveFear, resolveMadness, grantGems, nextFloor, rollWeapon, wStats, wFullName, RELICS, WTYPES, CLASSES, FLOORS, BOSSES, ENEMIES,
    setFloor(f) { run.floor = f; run.depth = 1; run.roomsPerFloor = randRoomsForFloor(f); },
    spawnElite() { const id = FLOOR_ELITES[run.floor]; return id ? spawnEnemy(id, spawnPosAway(220), { elite: true }) : null; },
    spawnTrap(kind, dx, dy) { const cfg = FLOOR_TRAPS[run.floor]; if (!cfg) return null; const tr = { id: ++uid, kind: kind || cfg.kind, ko: cfg.ko, x: clamp(player.x + (dx == null ? 60 : dx), ROOM.F.x1 + 40, ROOM.F.x2 - 40), y: clamp(player.y + (dy == null ? -20 : dy), ROOM.F.y1 + 60, ROOM.F.y2 - 30), r: cfg.r, dmg: cfg.dmg, col: cfg.col, floor: run.floor, cycle: cfg.cycle, warn: cfg.warn, activeDur: cfg.active, fear: cfg.fear || 0, pull: cfg.pull || 0, t: cfg.cycle - cfg.warn - cfg.active, state: 'idle', k: 0, hitDone: false, seed: 1 }; traps.push(tr); return tr; },
    clearTraps() { traps.length = 0; },
    /* v2.2 테스트 훅 — 축복 · 중간보스 · 기묘 이벤트 */
    giveBlessing(id) { return applyBlessing(id); },
    offerBlessings(ids, then) { openBlessingModal(ids || rollBlessingChoices(3), then || function () { }); },
    spawnEvent(id) { const ev = id && EVENT_MAP[id] ? EVENT_MAP[id] : pick(EVENTS); const o = { kind: 'event', evId: ev.id, x: player.x + 42, y: player.y - 10, r: 26, used: false, seed: 1, t: 0 }; objects.push(o); return o; },
    clearEvents() { objects = objects.filter(o => o.kind !== 'event'); },
    spawnMiniboss(id) { const ids = MINIBOSS_BY_FLOOR[run.floor] || MINIBOSS_BY_FLOOR[1]; const mid = id || pick(ids); run.mbType = mid; const e = spawnEnemy(mid, { x: 480, y: 230 }); startFightTracking('miniboss', e.def.ko); return e; },
    setFightTime(t) { if (run && run.fight) run.fight.t = t; },
    setFightHits(n) { if (run && run.fight) run.fight.hits = n; },
    skipBlessing() { if (App.modal && App.modal.type === 'blessing') { const b = document.querySelector('.blessCard'); if (b) b.click(); } },
    addRankLocal(e) { const list = rankLocalRead(); list.unshift(e); rankLocalWrite(list); },
    clearRankLocal() { rankLocalWrite([]); }
  }
};

window.addEventListener('DOMContentLoaded', boot);
if (document.readyState !== 'loading') { if (!save) boot(); }
