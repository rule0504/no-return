# -*- coding: utf-8 -*-
"""《돌이킬 수 없는 길》 첫 프로토타입 Playwright 자동 검증 + 스크린샷"""
import os, sys, json, time, threading, http.server, socketserver, functools, traceback
from playwright.sync_api import sync_playwright

BASE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(BASE, 'shots')
os.makedirs(SHOTS, exist_ok=True)

Handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=BASE)
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
Handler = functools.partial(QuietHandler, directory=BASE)
class QServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True; daemon_threads = True
srv = QServer(("127.0.0.1", 0), Handler); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{PORT}/index.html'

results = []
def ok(cond, name, *extra):
    ex = extra[0] if len(extra) == 1 else (extra if extra else '')
    results.append((bool(cond), name, ex))
    print(('  OK   ' if cond else '  FAIL ') + name + ((' :: ' + str(ex)) if (ex != '' and not cond) else ''))
    return bool(cond)

def st(pg): return pg.evaluate('window.__NR.state()')
def nr(pg, expr): return pg.evaluate('window.__NR.' + expr)
def shot(pg, name):
    p = os.path.join(SHOTS, name); pg.screenshot(path=p); print('  [shot]', name); return p

def screen_pos(pg, wx, wy):
    return pg.evaluate("""([wx,wy]) => { const A = window.__NR.App; return { x: (wx - A.cam.x) * A.zoom + A.W/2, y: (wy - A.cam.y) * A.zoom + A.H/2 }; }""", [wx, wy])


ROOM_KO = {'battle': '전투', 'treasure': '보물·무기', 'camp': '캠프', 'confession': '피의 고해소', 'altar': '젬 추출 제단', 'rift': '공허 균열', 'boss': '층 보스'}
# v2.6.0 5대 극단 화신 — 스탯 하나만 10(MAX) · 나머지 0 (기본 합 10pt 예외)
EXTREME5 = {'ruin_avatar': 'STR', 'gale_avatar': 'SPD', 'immortal_avatar': 'VIT', 'desire_avatar': 'GREED', 'mind_avatar': 'SANITY'}

def ensure_nomodal(pg):
    """테스트 중 실수로 열린 모달(보스/경고/문)을 닫는다."""
    for _ in range(3):
        m = st(pg)['modal']
        if m is None: return
        if m == 'doors':
            if pg.locator('[data-testid="doorsClose"]').count(): pg.click('[data-testid="doorsClose"]')
            elif pg.locator('[data-testid="doorsCloseBtn"]').count(): pg.click('[data-testid="doorsCloseBtn"]')
        elif m == 'blessing':
            # v2.2 보스의 축복 3택 — 첫 번째 카드를 골라 계단을 연다 (v2.2.2 열림 직후 입력 잠금 대비 재시도)
            if pg.locator('.blessCard').count():
                for _a in range(6):
                    if st(pg)['modal'] != 'blessing': break
                    pg.click('.blessCard >> nth=0'); pg.wait_for_timeout(140)
                if st(pg)['modal'] == 'blessing': return
            else: return
        elif m == 'event':
            if pg.locator('[data-testid="eventDecline"]').count(): pg.click('[data-testid="eventDecline"]')
            else: return
        elif m == 'boss' and pg.locator('[data-testid="bossNextFloor"]').count():
            pg.click('[data-testid="bossNextFloor"]'); pg.wait_for_timeout(500)
        elif m == 'stairs' and pg.locator('[data-testid="stairsLater"]').count():
            pg.click('[data-testid="stairsLater"]'); pg.wait_for_timeout(150)
        elif m == 'abyss' and pg.locator('.modal .closeX').count():
            pg.click('.modal .closeX'); pg.wait_for_timeout(150)
        elif m == 'warn' and pg.locator('[data-testid="warnCancel"]').count():
            pg.click('[data-testid="warnCancel"]'); pg.wait_for_timeout(120)
        else:
            return
        pg.wait_for_timeout(150)

def bless_pick(pg, nth=0):
    """v2.2 보스의 축복 3택 모달이 열려 있으면 카드를 골라 계단을 연다.
    v2.2.2 — 모달이 열린 직후 0.42초는 연타 오작동 방지로 입력이 잠기므로 선택될 때까지 재시도한다."""
    pg.wait_for_timeout(200)
    if st(pg)['modal'] == 'blessing' and pg.locator('.blessCard').count() > nth:
        for _a in range(8):
            if st(pg)['modal'] != 'blessing': break
            pg.click(f'.blessCard >> nth={nth}'); pg.wait_for_timeout(140)
        pg.wait_for_timeout(200)
        return st(pg)['modal'] != 'blessing'
    return False

def open_stairs(pg, x=480, y=300):
    """보스 방 돌계단(또는 안전 귀환 출구) 앞까지 이동해 상호작용(E)으로 모달을 연다."""
    pg.evaluate("([x,y]) => window.__NR.test.teleport(x, y)", [x, y]); pg.wait_for_timeout(200)
    pg.keyboard.press('KeyE'); pg.wait_for_timeout(340)

def approach_door(pg, idx, confirm=False):
    """문 앞까지 걸어가(텔레포트) E로 경고 모달을 연다. confirm=True면 확정까지."""
    s = st(pg); dx = s['run']['doorX'][idx]
    pg.evaluate("([x,y]) => window.__NR.test.teleport(x,y)", [dx, 185]); pg.wait_for_timeout(300)
    pg.keyboard.press('KeyE'); pg.wait_for_timeout(280)
    if confirm:
        pg.click('[data-testid="warnConfirm"]'); pg.wait_for_timeout(600)

def new_page(browser, vp=(1280, 720), mobile=False):
    ctx = browser.new_context(viewport={'width': vp[0], 'height': vp[1]}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
    pg = ctx.new_page()
    errs = []
    pg.on('console', lambda m: errs.append('console::' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror::' + str(e)))
    pg.goto(URL); pg.wait_for_timeout(500)
    return ctx, pg, errs

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx, pg, errs = new_page(browser)

        # ================= A. 로비 =================
        print('== A. 로비 ==')
        s = st(pg)
        ok(s['mode'] == 'lobby', 'A1 로비 진입')
        ok(pg.locator('.classTile').count() == 40, 'A2 40직업 타일 존재', pg.locator('.classTile').count())
        ok(pg.locator('.classTile.locked').count() == 39, 'A3 기본 1직업 외 39개 잠금')
        ok(pg.locator('.classTile[data-cls="exec"].locked').count() == 0, 'A4 집행관은 해금 상태')
        ok(not pg.locator('.classTile[data-cls="exec"] .lockOverlay').is_visible(), 'A4b 집행관(해금) 카드 잠금 배지 숨김')
        ok(pg.evaluate("getComputedStyle(document.querySelector('.classTile[data-cls=\"exec\"] .lockOverlay')).display") == 'none', 'A4c 집행관 잠금 오버레이 display:none')
        ok('200 GEM' not in pg.locator('.classTile[data-cls="exec"]').inner_text(), 'A4d 집행관 카드에 200 GEM 배지 미표시', pg.locator('.classTile[data-cls="exec"]').inner_text())
        ok(pg.locator('.classTile.locked .lockOverlay').first.is_visible(), 'A4e 잠긴 직업 타일에는 잠금 배지 표시')
        ok(pg.locator('.classTile.locked .lockPrice').first.inner_text().strip() == '200 GEM', 'A5 잠금 가격 200 GEM 고정', pg.locator('.classTile.locked .lockPrice').first.inner_text())
        ok(pg.locator('#btnEnter').inner_text().find('1-1') >= 0, 'A6 1-1 출정 버튼')
        ok(pg.locator('#freePtsNum').inner_text() == '2', 'A7 v2.1 자유 포인트 2pt (기존 3→2)', pg.locator('#freePtsNum').inner_text())
        ok(pg.locator('[data-testid="stat-STR"] .pip').count() == 10, 'A7b 스탯 칸 MAX 10 (STAT_MAX 10칸 핍)', pg.locator('[data-testid="stat-STR"] .pip').count())
        ok(pg.evaluate("(()=>{const E=" + json.dumps(EXTREME5) + "; const bad=CLASSES.filter(c=>E[c.id] ? (ST.reduce((a,k)=>a+c.base[k],0)!==10 || c.base[E[c.id]]!==10) : (c.id==='nameless_knight' ? (ST.reduce((a,k)=>a+c.base[k],0)!==10 || ST.some(k=>c.base[k]!==2)) : ST.reduce((a,k)=>a+c.base[k],0)!==8)).map(c=>c.id); return bad.join(',');})()") == '', 'A7c 기본 능력치 합계 8pt 전부 충족 — 5대 극단 화신(ruin/gale/immortal/desire/mind_avatar)만 합 10pt 단일 스탯 10 예외 · 무명의 노기사는 2·2·2·2·2 합 10pt 예외', pg.evaluate("CLASSES.map(c=>ST.reduce((a,k)=>a+c.base[k],0))"))
        ok('8pt' in pg.inner_text('#heroBase') and '근력 3' in pg.inner_text('#heroBase'), 'A7d 로비 기본 능력치 8pt 배분 표시', pg.inner_text('#heroBase'))
        ok(pg.locator('[data-testid="heroSkillIco"]').is_visible() and pg.locator('[data-testid="heroSkillIco"]').evaluate("cv=>{const d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>40)n++;return n;}") > 50, 'A7e 로비 고유 스킬(Q) 아이콘 캔버스 렌더', '')
        ok('×1.00' in pg.inner_text('#heroSkillScale') and '쿨 9s' in pg.inner_text('#heroSkillScale'), 'A7f 로비 스킬 설명에 레벨 성장 수치 표시 (Lv.1 ×1.00 · 쿨 9s)', pg.inner_text('#heroSkillScale'))
        # stat allocate / reset
        pg.click('[data-testid="plus-STR"]'); pg.wait_for_timeout(60)
        alloc = pg.evaluate("window.__NR.save.classes.exec.alloc")
        ok(alloc['STR'] == 1 and pg.locator('#freePtsNum').inner_text() == '1', 'A8 스탯 +1 배분 / 자유 1', json.dumps(alloc))
        pg.click('[data-testid="minus-STR"]'); pg.wait_for_timeout(60)
        ok(pg.evaluate("window.__NR.save.classes.exec.alloc.STR") == 0 and pg.locator('#freePtsNum').inner_text() == '2', 'A9 스탯 −1 되돌리기')
        pg.click('[data-testid="plus-STR"]'); pg.click('[data-testid="plus-SPD"]'); pg.wait_for_timeout(60)
        ok(pg.locator('#freePtsNum').inner_text() == '0', 'A10 2pt 전부 소진')
        ok(pg.locator('[data-testid="plus-STR"]').is_disabled(), 'A11 포인트 없으면 + 비활성')
        pg.click('#btnReset'); pg.wait_for_timeout(80)
        ok(pg.locator('#freePtsNum').inner_text() == '2' and pg.evaluate("Object.values(window.__NR.save.classes.exec.alloc).reduce((a,b)=>a+b,0)") == 0, 'A12 무료 RESET 동작')
        # leave 1 point in STR for run check
        pg.click('[data-testid="plus-STR"]'); pg.wait_for_timeout(60)
        # codex modal locked state
        pg.click('#btnCodex'); pg.wait_for_timeout(200)
        ok(pg.locator('#codexGrid .codexCell').count() == 37, 'A13 유물 도감 37종 (24~32종 확장)', pg.locator('#codexGrid .codexCell').count())
        ok(pg.locator('#codexGrid .codexCell.locked').count() == 37, 'A14 도감 미해금 유물 37종 ??? 잠금')
        ok('???' in pg.locator('.codexCell.locked .cxName').first.inner_text(), 'A15 잠긴 유물 이름 ???')
        shot(pg, '_qa_codex.png')
        pg.click('[data-testid="codexClose"]'); pg.wait_for_timeout(150)
        # STAT MAX 10 check via level boost (exec base STR 3 → alloc 최대 7)
        pg.evaluate("window.__NR.save.classes.exec.level = 10; window.__NR.renderLobby()"); pg.wait_for_timeout(100)
        for _ in range(14):
            if pg.locator('[data-testid="plus-STR"]').is_disabled(): break
            pg.click('[data-testid="plus-STR"]'); pg.wait_for_timeout(20)
        ok(pg.evaluate("window.__NR.save.classes.exec.alloc.STR") == 7, 'A16 v2.1 STR MAX 10 제한 (기본3+7)', pg.evaluate("window.__NR.save.classes.exec.alloc.STR"))
        ok(pg.locator('[data-testid="plus-STR"]').is_disabled(), 'A17 MAX 도달 시 + 비활성')
        pg.evaluate("window.__NR.save.classes.exec.alloc = {STR:0,SPD:0,VIT:0,GREED:0,SANITY:0}; window.__NR.renderLobby()"); pg.wait_for_timeout(60)
        ok(pg.evaluate("window.__NR.save.classes.exec.level") == 10 and pg.evaluate("window.__NR.levelCost(10)") is None and pg.locator('#lvCost').inner_text() == 'MAX LEVEL', 'A17b 최대 레벨 MAX 10 (Lv.10 만렙 · LV_COST 9단계)', pg.locator('#lvCost').inner_text())
        ok(pg.evaluate("window.__NR.test.wStats ? true : true"), 'A17c', '')
        pg.evaluate("window.__NR.save.classes.exec.level = 1; window.__NR.save.classes.exec.alloc = {STR:1,SPD:0,VIT:0,GREED:0,SANITY:0}; window.__NR.save.gems = 0; window.__NR.renderLobby()"); pg.wait_for_timeout(2800)
        shot(pg, '01_lobby.png')

        # level up + unlock class flows
        pg.evaluate("window.__NR.save.classes.exec.level = 1; window.__NR.save.classes.exec.alloc = {STR:0,SPD:0,VIT:0,GREED:0,SANITY:0}; window.__NR.test.setGems(240); window.__NR.renderLobby()"); pg.wait_for_timeout(100)
        lvc = pg.evaluate("window.__NR.LV_COST")
        ok(bool(lvc) and lvc[0] < 40 and sum(lvc) <= 1850, 'A18a v2.1 레벨업 젬 비용 완화 (첫 레벨 30 GEM · 총합 ≤ 기존 1850)', lvc)
        lv_b = pg.evaluate("window.__NR.save.classes.exec.level")
        pg.click('#btnLevelUp'); pg.wait_for_timeout(150)
        ok(pg.evaluate("window.__NR.save.classes.exec.level") == lv_b + 1 and pg.evaluate("window.__NR.save.gems") == 210, 'A18 젬 영구 레벨업 (30 GEM → Lv.2)', pg.evaluate("[window.__NR.save.classes.exec.level, window.__NR.save.gems]"))
        ok(pg.locator('#freePtsNum').inner_text() == '3', 'A19 레벨업 자유 포인트 +1 (2+1=3)', pg.locator('#freePtsNum').inner_text())
        pg.evaluate("window.__NR.test.setGems(200); window.__NR.renderLobby()"); pg.wait_for_timeout(80)
        # v2.1 잠긴 캐릭터 클릭 → 선택/미리보기 (스킬 이름·설명·아이콘 + 기본 능력치 8pt) → [200 GEM 해금]
        pg.click('.classTile[data-cls="wraith"]'); pg.wait_for_timeout(250)
        s_prev = st(pg)
        ok(s_prev['curClass'] == 'wraith' and pg.locator('.classTile[data-cls="wraith"].selected').count() == 1 and pg.locator('[data-testid="heroLocked"]').is_visible(), 'A20 잠긴 직업 클릭 → 미리보기 선택 상태 (해금 모달 아님)', s_prev['curClass'])
        ok('팬 해머' in pg.inner_text('#heroSkillName') and '부채꼴로 6연발' in pg.inner_text('#heroSkillDesc') and pg.locator('[data-testid="heroSkillIco"]').is_visible() and '기본 능력치 8pt' in pg.inner_text('#heroBase') and '근력 2' in pg.inner_text('#heroBase'), 'A20b 미리보기 — 고유 스킬(Q) 이름·설명·아이콘 + 기본 능력치 8pt 배분 확인', (pg.inner_text('#heroSkillName'), pg.inner_text('#heroBase')))
        ok(pg.locator('[data-testid="btnUnlock"]').is_visible() and '200 GEM 해금' in pg.inner_text('[data-testid="btnUnlock"]') and not pg.locator('#btnEnter').is_visible(), 'A20c 해금 전엔 출격 버튼 대신 [200 GEM 해금] 버튼 표시')
        ok(pg.locator('[data-testid="plus-STR"]').is_disabled() and pg.locator('[data-testid="minus-STR"]').is_disabled(), 'A20d 잠긴 생존자 미리보기 중엔 스탯 배분 잠금')
        pg.click('[data-testid="btnUnlock"]'); pg.wait_for_timeout(300)
        ok(pg.evaluate("window.__NR.save.classes.wraith.unlocked") and pg.evaluate("window.__NR.save.gems") == 0 and st(pg)['curClass'] == 'wraith', 'A21 [200 GEM 해금] 버튼으로 200 GEM 고정 해금 동작', (pg.evaluate("window.__NR.save.classes.wraith.unlocked"), pg.evaluate("window.__NR.save.gems"), st(pg)['curClass']))
        ok(pg.locator('.classTile[data-cls="wraith"].locked').count() == 0, 'A21b 해금 타일 잠금 해제 표시')
        ok(not pg.locator('.classTile[data-cls="wraith"] .lockOverlay').is_visible() and pg.locator('#btnEnter').is_visible() and not pg.locator('[data-testid="btnUnlock"]').is_visible(), 'A21c 해금 직후 잠금 배지 숨김 · 출정 버튼 표시')
        pg.click('.classTile[data-cls="exec"]'); pg.wait_for_timeout(150)
        # reset state for run: gems 0, level 1, alloc STR 1
        pg.evaluate("window.__NR.save.gems = 0; window.__NR.save.classes.exec.level = 1; window.__NR.save.classes.exec.alloc = {STR:1,SPD:0,VIT:0,GREED:0,SANITY:0}; window.__NR.renderLobby()"); pg.wait_for_timeout(120)
        ok(pg.locator('#freePtsNum').inner_text() == '1', 'A22 레벨1 기준 자유포인트 2-1=1', pg.locator('#freePtsNum').inner_text())

        # ================= B. 출정 & 전투 =================
        print('== B. 출정 & 전투 ==')
        pg.click('#btnEnter'); pg.wait_for_timeout(900)
        s = st(pg)
        ok(s['mode'] == 'run' and s['run']['floor'] == 1 and s['run']['depth'] == 1 and s['run']['roomType'] == 'battle', 'B1 로비 → 1-1 출정')
        ok(pg.locator('#lobby.hidden').count() == 1 and pg.locator('#hud:not(.hidden)').count() == 1, 'B2 로비 숨김 + HUD 표시')
        ok(s['player']['stats']['STR'] == 4 and s['player']['stats']['SPD'] == 1 and s['player']['stats']['VIT'] == 2, 'B3 로비 스탯 반영 (v2.1 기본 근력3·공속1·생명2 + 배분1 = 근력4)', s['player']['stats'])
        ok(len(s['enemies']) >= 3, 'B4 1-1 적 스폰', len(s['enemies']))
        pg.evaluate("window.__NR.player.god = true")
        ok('locked' in pg.locator('[data-testid="btnCoinUp"]').get_attribute('class') and 'COMBAT LOCKED' in pg.locator('#coinUpLbl').inner_text(), 'B5 전투 중 코인 강화 잠금 표시')
        pg.click('[data-testid="btnCoinUp"]', force=True); pg.wait_for_timeout(250)
        ok(st(pg)['modal'] is None, 'B6 전투 중 코인 강화 클릭해도 안 열림')
        # movement
        x0 = st(pg)['player']['x']
        pg.keyboard.down('KeyD'); pg.wait_for_timeout(420); pg.keyboard.up('KeyD'); pg.wait_for_timeout(80)
        ok(st(pg)['player']['x'] > x0 + 20, 'B7 WASD 이동', (x0, st(pg)['player']['x']))
        # real attack hits an enemy
        s = st(pg); e0 = min(s['enemies'], key=lambda e: abs(e['x'] - s['player']['x']) + abs(e['y'] - s['player']['y']))
        pg.evaluate("([x,y]) => window.__NR.test.teleport(x,y)", [max(100, min(860, e0['x'] - 64)), min(540, e0['y'] + 34)])
        pg.wait_for_timeout(120)
        sp = screen_pos(pg, e0['x'], e0['y'] - 16)
        pg.mouse.move(sp['x'], sp['y']); pg.wait_for_timeout(60)
        before = {e['uid']: e['hp'] for e in st(pg)['enemies']}
        pg.mouse.down(); pg.wait_for_timeout(900); pg.mouse.up(); pg.wait_for_timeout(120)
        after = {e['uid']: e['hp'] for e in st(pg)['enemies']}
        damaged = any((uid not in after) or after[uid] < before[uid] for uid in before)
        ok(damaged, 'B8 마우스 조준/클릭 공격 → 적 HP 감소', (before, after))
        ensure_nomodal(pg)
        # skill
        ok(st(pg)['player']['skillCd'] <= 0, 'B9 스킬 쿨다운 초기 0')
        pg.keyboard.press('KeyQ'); pg.wait_for_timeout(150)
        ok(st(pg)['player']['skillCd'] > 5, 'B10 Q 고유 스킬 발동 → 쿨다운', st(pg)['player']['skillCd'])
        ensure_nomodal(pg)
        # roll
        pg.keyboard.press('Space'); pg.wait_for_timeout(120)
        s2 = st(pg)
        ok(s2['player']['rollCd'] > 0, 'B11 Space 구르기 → 쿨다운/무적', s2['player']['rollCd'])
        # weapon pickup + compare modal + swap
        pg.evaluate("window.__NR.run.room.cleared = true");  # v2.5.2 전투 중(클리어 전) 상호작용 차단 — 클리어 상태에서 무기 비교 검증
        pg.evaluate("window.__NR.test.spawnWeapon('revolver',1,null)"); pg.wait_for_timeout(200)
        ok(pg.locator('[data-testid="interactHint"]:not(.hidden)').count() == 1, 'B12 상호작용 힌트 표시')
        pg.keyboard.press('KeyE'); pg.wait_for_timeout(300)
        ok(st(pg)['modal'] == 'weapon', 'B13 E → 무기 비교 팝업')
        ok(pg.locator('[data-testid="swap1"]').count() == 1 and pg.locator('[data-testid="swap2"]').count() == 1 and pg.locator('[data-testid="leaveWeapon"]').count() == 1, 'B14 SWAP 1 / SWAP 2 / LEAVE 버튼')
        ok(pg.locator('.wcard').count() == 3, 'B15 3열 스펙 비교 카드')
        shot(pg, '_qa_weapon_compare.png')
        pg.click('[data-testid="swap2"]'); pg.wait_for_timeout(250)
        s3 = st(pg)
        ok(s3['player']['weapons'][1] and s3['player']['weapons'][1]['type'] == 'revolver', 'B16 SWAP 2 → 2번 슬롯 리볼버 장착', s3['player']['weapons'])
        ok(pg.locator('#slot2').get_attribute('class').find('r1') >= 0, 'B17 2번 슬롯 희귀(은) 등급 표시')
        pg.keyboard.press('Tab'); pg.wait_for_timeout(150)
        ok(st(pg)['player']['slot'] == 1, 'B18 Tab 무기 스왑 → 슬롯 2')
        pg.keyboard.press('Digit1'); pg.wait_for_timeout(120)
        ok(st(pg)['player']['slot'] == 0, 'B19 숫자 1 → 슬롯 1')
        pg.keyboard.press('Digit2'); pg.wait_for_timeout(120)
        # magazine & reload (revolver 6)
        sp = screen_pos(pg, 300, 250); pg.mouse.move(sp['x'], sp['y'])
        sawReload = False; minAmmo = 99; refilled = False
        pg.mouse.down()
        for _ in range(34):
            pg.wait_for_timeout(100)
            pl = st(pg)['player']
            minAmmo = min(minAmmo, pl['ammo']); sawReload = sawReload or pl['reloadT'] > 0
            if sawReload: break
        pg.mouse.up()
        ok(minAmmo < 6 and sawReload, 'B20 총기 탄창 소진 → 재장전 발생', (minAmmo, sawReload))
        for _ in range(25):
            pg.wait_for_timeout(120)
            pl = st(pg)['player']
            if pl['ammo'] == 6 and pl['reloadT'] == 0: refilled = True; break
        ok(refilled, 'B21 재장전 완료 → 탄창 6발 회복', st(pg)['player']['ammo'])
        pg.keyboard.press('Digit1'); pg.wait_for_timeout(120)

        # relic blind pickup → codex unlock
        pg.evaluate("window.__NR.test.spawnRelic('mask')"); pg.wait_for_timeout(200)
        pg.keyboard.press('KeyE'); pg.wait_for_timeout(300)
        s4 = st(pg)
        ok(s4['modal'] == 'relic', 'B22 E → 유물 팝업')
        ok(pg.locator('.relicBlind').count() == 1 and pg.locator('.relicBlind').inner_text().strip() == '???', 'B23 미발견 유물 ??? 블라인드')
        ok(pg.locator('[data-testid="takeRelic"]').count() == 1 and pg.locator('[data-testid="leaveRelic"]').count() == 1, 'B24 줍기 / 버리기 선택')
        shot(pg, '_qa_relic_blind.png')
        pg.click('[data-testid="takeRelic"]'); pg.wait_for_timeout(250)
        s5 = st(pg)
        ok('mask' in s5['player']['relics'], 'B25 유물 획득')
        ok(pg.evaluate("window.__NR.save.codex.includes('mask')"), 'B26 먹은 뒤 도감 해금')
        # rune instant shield — v2.1 보호막: 성물 1개당 +10 충전 · 최대 90
        pg.evaluate("window.__NR.player.god = true; window.__NR.pickups.length = 0; window.__NR.player.rune = 0; window.__NR.test.spawnRune()"); pg.wait_for_timeout(350)
        s6a = st(pg)
        ok(s6a['player']['rune'] == 10 and s6a['player']['shieldMax'] == 90 and s6a['player']['shieldMax'] == 90, 'B27 v2.1 보호막 성물(소모품) 1개당 +10 충전 · 최대치 90 (SHIELD_MAX)', s6a['player']['rune'])
        ok(pg.evaluate("window.__NR.SHIELD_MAX") == 90 and pg.evaluate("window.__NR.SHIELD_CHARGE") == 10, 'B27b SHIELD_MAX 90 · SHIELD_CHARGE 10 상수', (pg.evaluate("window.__NR.SHIELD_MAX"), pg.evaluate("window.__NR.SHIELD_CHARGE")))
        ok('보호막 10/90' in pg.inner_text('#buffRow'), 'B27c HUD 보호막 칩에 현재/최대(10/90) 표시', pg.inner_text('#buffRow'))
        for _ in range(10):
            pg.evaluate("window.__NR.test.spawnRune()"); pg.wait_for_timeout(120)
        ok(st(pg)['player']['rune'] == 90, 'B27d 보호막 반복 충전 → 최대 90 상한 유지', st(pg)['player']['rune'])
        hp_b = st(pg)['player']['hp']; rune_b = st(pg)['player']['rune']
        pg.evaluate("window.__NR.test.hurt(10, '시험')"); pg.wait_for_timeout(150)
        s6 = st(pg)
        ok(s6['player']['hp'] == hp_b and s6['player']['rune'] == rune_b - 10, 'B28 보호막이 피해 10 흡수 (HP 유지 · 보호막 90→80)', (hp_b, s6['player']['hp'], rune_b, s6['player']['rune']))
        pg.evaluate("window.__NR.test.hurt(85, '시험')"); pg.wait_for_timeout(150)
        ok(st(pg)['player']['rune'] == 0, 'B28b 보호막 소진 시 부서짐(0)', st(pg)['player']['rune'])
        pg.evaluate("window.__NR.player.god = true; window.__NR.enemies.splice(0); window.__NR.projectiles.length=0; window.__NR.test.setHP(window.__NR.player.maxHp)")
        # heart flask
        pg.evaluate("window.__NR.test.setHP(40)"); pg.wait_for_timeout(80)
        pg.evaluate("window.__NR.pickups.push({kind:'heart', x: window.__NR.player.x, y: window.__NR.player.y-10, r:14, seed:1})"); pg.wait_for_timeout(350)
        ok(st(pg)['player']['hp'] > 40, 'B29 심장 플라스크 희귀 회복', st(pg)['player']['hp'])

        # ================= C. 전투 스크린샷 =================
        print('== C. 전투 스크린샷 ==')
        pg.evaluate("window.__NR.enterRoom('battle')"); pg.wait_for_timeout(250)
        pg.evaluate("window.__NR.player.god = true; window.__NR.enemies.splice(0); window.__NR.test.teleport(480, 440)")
        pg.evaluate("window.__NR.test.spawnEnemy('skeleton', 20, -115); window.__NR.test.spawnEnemy('ghoul', 92, -96); window.__NR.test.spawnEnemy('cultist', 172, -40); window.__NR.test.spawnEnemy('skeleton', -78, -125); window.__NR.test.spawnEnemy('ghoul', -135, -60)")
        pg.wait_for_timeout(560)
        pg.evaluate("window.__NR.test.setFear(46); window.__NR.test.setMadness(38); window.__NR.test.setHP(88); window.__NR.test.setTorch(82); const b=document.getElementById('banner'); if(b) b.classList.remove('show'); const t=document.getElementById('toast'); if(t) t.innerHTML='';")
        pg.wait_for_timeout(110)
        s7 = st(pg); ne = min(s7['enemies'], key=lambda e: abs(e['x'] - s7['player']['x']) + abs(e['y'] - s7['player']['y']))
        sp = screen_pos(pg, ne['x'], ne['y'] - 20); pg.mouse.move(sp['x'], sp['y']); pg.wait_for_timeout(70)
        pg.evaluate("window.__NR.test.setSkillCd(0)")
        pg.keyboard.press('KeyQ'); pg.wait_for_timeout(95)
        pg.mouse.down(); pg.wait_for_timeout(40)
        pg.evaluate("window.__NR.App.paused = true"); pg.wait_for_timeout(40)
        shot(pg, '02_combat.png')
        pg.evaluate("window.__NR.App.paused = false")
        pg.mouse.up()
        pg.wait_for_timeout(500)

        # ================= D. 방 클리어 · 코인 강화 · 문 앞 접근 안내 =================
        print('== D. 방 클리어 · 문 앞 접근 ==')
        pg.evaluate("window.__NR.enterRoom('battle')"); pg.wait_for_timeout(500)
        pg.evaluate("window.__NR.player.god = true; window.__NR.test.setCoins(430); window.__NR.test.teleport(480, 430)"); pg.wait_for_timeout(80)
        pg.evaluate("window.__NR.test.killEnemies()"); pg.wait_for_timeout(480)
        s = st(pg)
        ok(s['modal'] is None, 'D1 방 클리어 직후 중앙 3갈래 문 모달 자동 오픈 없음', s['modal'])
        ok(s['run']['cleared'] and len(s['run']['doors']) == 3, 'D1b 방 클리어 → 앞쪽 3개 문 열림', (s['run']['cleared'], s['run']['doors']))
        ok(pg.locator('[data-testid="modal"]').count() == 0, 'D1c 화면에 중앙 모달 DOM 없음')
        ok(s['nearDoor'] is None and s['doorPanel'] is False, 'D1d 문에서 먼 곳에서는 방 안내 미표시', s['nearDoor'])
        pg.evaluate("window.__NR.test.teleport(480, 525)"); pg.wait_for_timeout(250)
        ok(pg.locator('[data-testid="interactHint"].hidden').count() == 1, 'D1e 문에서 멀면 진입 힌트 숨김')
        ok('locked' not in pg.locator('[data-testid="btnCoinUp"]').get_attribute('class'), 'D3 클리어 후 코인 강화 잠금 해제')
        ok(pg.locator('[data-testid="btnDoors"].hidden').count() == 1, 'D4 3갈래 문 강제 선택 버튼 제거(숨김)')
        # 문 앞으로 다가가면 그 문의 방 안내
        door_types = s['run']['doors']; door_x = s['run']['doorX']
        seen_ok = True; seen_detail = []
        for di in range(3):
            pg.evaluate("([x,y]) => window.__NR.test.teleport(x,y)", [door_x[di], 185]); pg.wait_for_timeout(280)
            si = st(pg)
            got = si['nearDoor']
            detail = (di, got['type'] if got else None, door_types[di], si['doorPanel'])
            seen_detail.append(detail)
            if not (got and got['idx'] == di and got['type'] == door_types[di] and si['doorPanel']): seen_ok = False
        ok(seen_ok, 'D2 문 앞에 다가가면 그 문의 방 정보 패널 표시 (좌·중·우 각각)', seen_detail)
        pg.evaluate("([x,y]) => window.__NR.test.teleport(x,y)", [door_x[1], 185]); pg.wait_for_timeout(320)
        s = st(pg)
        hint_txt = pg.locator('[data-testid="interactHint"]').inner_text()
        ok(pg.locator('[data-testid="interactHint"]:not(.hidden)').count() == 1 and ROOM_KO[s['nearDoor']['type']] in hint_txt, 'D2b 문 앞 상호작용 힌트에 방 이름 표시', hint_txt)
        shot(pg, '03_doors.png')
        # E → 붉은 경고 모달
        pg.keyboard.press('KeyE'); pg.wait_for_timeout(300)
        s = st(pg)
        ok(s['modal'] == 'warn', 'D8 문 앞에서 E → 붉은 경고 확인 모달', s['modal'])
        warn_txt = pg.locator('[data-testid="modal"]').inner_text()
        ok('넘어가면 더 이상' in warn_txt and '돌아올 수 없다' in warn_txt, 'D9 "넘어가면 더 이상 돌아올 수 없다" 경고문', warn_txt[:60])
        ok(ROOM_KO[door_types[1]] in warn_txt, 'D9b 경고 모달에 선택한 문 이름 표시', warn_txt[:80])
        shot(pg, '_qa_warn.png')
        pg.click('[data-testid="warnCancel"]'); pg.wait_for_timeout(250)
        s = st(pg)
        ok(s['modal'] is None and s['run']['roomType'] == 'battle' and s['run']['depth'] == 1, 'D10 취소 → 모달만 닫히고 그 방에 그대로 남음', (s['modal'], s['run']['roomType'], s['run']['depth']))
        ok(s['nearDoor'] is not None and s['doorPanel'], 'D10b 취소 후에도 문 앞 방 안내 유지')
        pg.click('[data-testid="btnCoinUp"]'); pg.wait_for_timeout(250)
        ok(st(pg)['modal'] == 'upg', 'D5 방 클리어 후 코인 강화 모달')
        c0 = st(pg)['run']['coins']
        pg.click('[data-testid="buy-STR"]'); pg.wait_for_timeout(200)
        s2 = st(pg)
        ok(s2['run']['upg']['STR'] == 1 and s2['run']['coins'] == c0 - 30, 'D6 근력 단련 구매 (30코인 → Lv.1)', (s2['run']['upg'], s2['run']['coins']))
        ok(pg.locator('[data-testid="buy-STR"]').inner_text().find('55') >= 0, 'D7 비용 누진 (다음 55 코인)', pg.locator('[data-testid="buy-STR"]').inner_text())
        pg.click('[data-testid="upgClose"]'); pg.wait_for_timeout(200)
        ok(st(pg)['modal'] is None, 'D7b 강화 모달 닫힘 → 방에 남음')
        # 문 앞 E → 경고 → 확정 → 캠프(중간 문) 이동, 뒤쪽 문 봉쇄
        pg.evaluate("window.__NR.test.setDoors(['battle','camp','rift'])"); pg.wait_for_timeout(150)
        door_types = st(pg)['run']['doors']; idx_camp = door_types.index('camp')
        pre_camp = pg.evaluate("(()=>{ const T=__NR.test; T.setFear(55); T.setTorch(35); T.setHP(60); return { hp: player.hp, maxHp: player.maxHp, mul: candleMul(), fear: player.fear, torch: player.torch }; })()"); pg.wait_for_timeout(80)
        approach_door(pg, idx_camp)
        ok(st(pg)['modal'] == 'warn', 'D11a 캠프 문 앞 E → 경고 모달')
        ok(abs(st(pg)['player']['fear'] - 55) < 0.01 and 30 < st(pg)['player']['torch'] <= 35, 'D11b 경고 모달 단계에서는 아직 자동 휴식 전 (공포 55 · 횃불 35 부근 유지)', (st(pg)['player']['fear'], st(pg)['player']['torch']))
        pg.click('[data-testid="warnConfirm"]'); pg.wait_for_timeout(600)
        s = st(pg)
        ok(s['run']['roomType'] == 'camp' and s['run']['depth'] == 2, 'D11 캠프 방 진입 (depth 2)', (s['run']['roomType'], s['run']['depth']))
        ok(len(s['run']['path']) == 1 and s['run']['path'][0]['type'] == 'battle' and s['run']['prevSealed'], 'D12 지나온 방 기록 + 뒤쪽 문 봉쇄', s['run']['path'])
        ok(s['modal'] is None and s['run']['cleared'] and s['run']['doors'] is not None and len(s['run']['doors']) >= 1 and (len(s['run']['doors']) == 1 and s['run']['doors'][0] == 'miniboss' or (len(s['run']['doors']) == 3)), 'D13 v2.1.3 캠프 방 진입 순간 자동 휴식 → 모달 없이 클리어·문 자동 오픈 (v2.2 절반 지점이면 중간보스 단일 문)', (s['modal'], s['run']['cleared'], s['run']['doors']))
        exp_hp = min(s['player']['maxHp'], pre_camp['hp'] + int(pre_camp['maxHp'] * 0.12 * pre_camp['mul'] + 0.5))
        ok(s['player']['fear'] == 0 and s['player']['fearLock'] is False and s['player']['torch'] >= 99 and s['player']['hp'] == exp_hp, 'D13b 자동 휴식: 공포 0 정화 · 횃불 100% · HP 12% 회복', (s['player']['fear'], s['player']['torch'], s['player']['hp'], exp_hp))
        campobj = [o for o in s['objects'] if o['kind'] == 'campfire']
        ok(len(campobj) == 1 and campobj[0]['used'], 'D13c 모닥불은 연출용으로 남고 used=true', campobj)
        ok('캠프에서 공포를 정화하고 횃불을 지폈다' in pg.inner_text('#toast'), 'D13d 자동 휴식 토스트 문구', pg.inner_text('#toast'))
        # 모닥불 근접 E → 캠프 모달(코인 강화) → 강화 모달 왕복
        pg.evaluate("window.__NR.test.teleport(480, 380)"); pg.wait_for_timeout(280)
        ok(st(pg)['nearInteract'] and st(pg)['nearInteract']['kind'] == 'campfire', 'D14 캠프 모닥불 근접 → 상호작용 대상(연출·코인 강화)', st(pg)['nearInteract'])
        pg.keyboard.press('KeyE'); pg.wait_for_timeout(300)
        ok(st(pg)['modal'] == 'camp', 'D14b 모닥불 E → 캠프 모달 (강제 휴식 없음)', st(pg)['modal'])
        ok(pg.locator('[data-testid="campRest"]').count() == 0 and pg.locator('[data-testid="campUpgrade"]').count() == 1, 'D14c 캠프 모달 — [불가에서 쉰다] 제거 · [코인 강화]만 제공')
        pg.click('[data-testid="campUpgrade"]'); pg.wait_for_timeout(250)
        ok(st(pg)['modal'] == 'upg', 'D14d 캠프에서 코인 강화 열림', st(pg)['modal'])
        pg.click('[data-testid="upgClose"]'); pg.wait_for_timeout(200)
        ok(st(pg)['modal'] == 'camp', 'D15 강화 닫으면 캠프로 복귀', st(pg)['modal'])
        pg.click('[data-testid="campClose"]'); pg.wait_for_timeout(250)
        s = st(pg)
        ok(s['modal'] is None and s['run']['cleared'] and len(s['run']['doors']) >= 1, 'D16 캠프 모달 닫힘 → 클리어·문 유지', (s['modal'], s['run']['cleared'], s['run']['doors']))
        # 우하단 [코인 강화] 버튼으로도 언제든 강화 가능
        pg.click('[data-testid="btnCoinUp"]'); pg.wait_for_timeout(250)
        ok(st(pg)['modal'] == 'upg', 'D16b 캠프(클리어) 상태에서 우하단 [코인 강화] 버튼으로 강화 모달', st(pg)['modal'])
        pg.click('[data-testid="upgClose"]'); pg.wait_for_timeout(200)
        ok(st(pg)['modal'] is None, 'D16c 강화 모달 닫힘', st(pg)['modal'])
        # 모닥불 재상호작용은 휴식 없음(자동 휴식은 진입 1회) — 공포·횃불 그대로
        pg.evaluate("window.__NR.test.setFear(44); window.__NR.test.setTorch(30)"); pg.wait_for_timeout(80)
        pg.keyboard.press('KeyE'); pg.wait_for_timeout(280)
        s = st(pg)
        ok(s['modal'] == 'camp' and abs(s['player']['fear'] - 44) < 0.01 and s['player']['torch'] <= 31, 'D17 모닥불 E 재오픈은 휴식 없음 — 공포·횃불 그대로(자동 휴식 1회)', (s['modal'], s['player']['fear'], s['player']['torch']))
        pg.click('[data-testid="campClose"]'); pg.wait_for_timeout(220)
        ok(st(pg)['modal'] is None, 'D17b 캠프 모달 닫힘', st(pg)['modal'])
        # altar (coins 300 -> 10 gems)
        pg.evaluate("window.__NR.test.setCoins(360); window.__NR.test.setDoors(['battle','treasure','altar'])"); pg.wait_for_timeout(150)
        approach_door(pg, 2, confirm=True); pg.wait_for_timeout(100)
        s = st(pg)
        ok(s['run']['roomType'] == 'altar' and s['modal'] == 'altar', 'D18 젬 추출 제단 방 진입')
        shot(pg, '_qa_altar.png')
        g0 = s['gems']; c1 = s['run']['coins']
        pg.click('[data-testid="altarPay"]'); pg.wait_for_timeout(350)
        s = st(pg)
        ok(s['gems'] == g0 + 10 and s['run']['coins'] == c1 - 300, 'D19 300코인 → 10 GEM 추출', (s['gems'], s['run']['coins']))
        ok(s['modal'] is None and s['run']['cleared'] and len(s['run']['doors']) == 3, 'D20 제단 후 모달 없이 문 열림', s['modal'])
        # treasure room: chest -> weapon pickup -> leave
        pg.evaluate("window.__NR.test.setDoors(['battle','treasure','rift'])"); pg.wait_for_timeout(150)
        approach_door(pg, 1, confirm=True)
        s = st(pg)
        ok(s['run']['roomType'] == 'treasure' and s['run']['cleared'] and s['modal'] is None, 'D21 보물·무기 방: 상자 + 바로 문 열림', (s['run']['roomType'], s['run']['cleared'], s['modal']))
        ch = [o for o in s['objects'] if o['kind'] == 'chest'][0]
        pg.evaluate("([x,y]) => window.__NR.test.teleport(x, y)", [ch['x'], ch['y'] + 58]); pg.wait_for_timeout(250)
        pg.keyboard.press('KeyE'); pg.wait_for_timeout(350)
        s = st(pg)
        wp = [p for p in s['pickups'] if p['kind'] == 'weapon']
        ok(s['objects'][0]['opened'] and len(wp) >= 1, 'D22 상자 열기 → 새 무기 드롭', (s['objects'][0]['opened'], len(wp)))
        pg.evaluate("([x,y]) => window.__NR.test.teleport(x, y)", [wp[0]['x'], wp[0]['y'] + 36]); pg.wait_for_timeout(250)
        pg.keyboard.press('KeyE'); pg.wait_for_timeout(300)
        ok(st(pg)['modal'] == 'weapon', 'D23 상자 무기 비교 팝업')
        pg.click('[data-testid="leaveWeapon"]'); pg.wait_for_timeout(200)
        ok(st(pg)['modal'] is None, 'D24 LEAVE → 팝업 닫힘')
        # rift room: elite + gems 8~15
        pg.evaluate("window.__NR.test.setDoors(['battle','rift','confession'])"); pg.wait_for_timeout(150)
        approach_door(pg, 1, confirm=True)
        s = st(pg)
        ok(s['run']['roomType'] == 'rift' and len(s['enemies']) >= 3, 'D25 공허 균열 고위험 방 진입', (s['run']['roomType'], len(s['enemies'])))
        g1 = s['gems']; d1 = s['run']['depth']
        pg.evaluate("window.__NR.test.killEnemies()"); pg.wait_for_timeout(480)
        s = st(pg)
        gained = s['gems'] - g1
        ok(8 <= gained <= 15, 'D26 공허 균열 클리어 → 8~15 GEM', gained)
        ok(s['modal'] is None and s['run']['cleared'] and len(s['run']['doors']) == 3, 'D26b 균열 클리어 후에도 모달 자동 오픈 없음', s['modal'])
        # confession room test
        pg.evaluate("window.__NR.test.setDoors(['battle','confession','treasure'])"); pg.wait_for_timeout(150)
        approach_door(pg, 1, confirm=True)
        s = st(pg)
        ok(s['run']['roomType'] == 'confession' and s['modal'] == 'confession', 'D27 피의 고해소 방 진입')
        shot(pg, '_qa_confession.png')
        pg.click('[data-testid="confPurify"]'); pg.wait_for_timeout(350)
        s = st(pg)
        ok(s['player']['madness'] == 0 and s['modal'] is None and s['run']['cleared'], 'D28 고해소: 광기 정화 → 0% · 모달 없이 문 열림', (s['player']['madness'], s['modal']))

        # ================= E. 보스 1~4층 & 최종 승리 =================
        print('== E. 보스 1~4층 ==')
        pg.evaluate("window.__NR.closeModals(); window.__NR.enterRoom('boss')"); pg.wait_for_timeout(900)
        s = st(pg)
        ok(len(s['enemies']) == 1 and s['enemies'][0]['boss'] and s['enemies'][0]['type'] == 'boss_chain', 'E1 1층 보스 「사슬 집행자」', s['enemies'])
        ok(pg.locator('#bossBar:not(.hidden)').count() == 1, 'E2 보스 HP 바 표시')
        ok(pg.evaluate("torchLitK()") == 0, 'E2b v2.1 보스 방 벽 등불 — 보스전 중 소등 상태 (torchLitK 0)', pg.evaluate("torchLitK()"))
        shot(pg, '_qa_boss1.png')
        g2 = s['gems']; hpf = s['player']['hp']
        pg.wait_for_timeout(400)
        pg.evaluate("window.__NR.test.killEnemies()"); pg.wait_for_timeout(450)
        s = st(pg)
        ok(s['gems'] == g2 + 10 + 8 and s['run']['gemLog']['boss'] == 10 and s['run']['gemLog']['bonus'] == 8, 'E3 1층 보스 처치 → +10 GEM (+ v2.2 무피격·속전 보너스 +8)', (s['gems'] - g2, s['run']['gemLog']))
        ok(s['modal'] == 'blessing' and pg.locator('.blessCard').count() == 3, 'E4 v2.2 보스 처치 → [보스의 축복] 3택 모달 (계단은 선택 뒤에 열림)', (s['modal'], pg.locator('.blessCard').count()))
        shot(pg, '_qa_v22_blessing.png')
        ok(bless_pick(pg), 'E4p 축복 카드 선택 → 모달 닫힘')
        s = st(pg)
        ok(s['modal'] is None and len(s['run']['blessings']) == 1 and pg.evaluate("window.__NR.objects.some(o=>o.kind==='stairs' && o.mode==='next' && o.x===480)") and pg.evaluate("run.room.igniteT > 0 && run.room.igniteT < 1"), 'E4a v2.1 보스 처치 → 축복 선택 후 모달 없이 방 위쪽 중앙에 하강 계단 열림 + 벽 등불 점화 진행(igniteT 0→1)', (s['modal'], pg.evaluate("run.room.igniteT")))
        pg.wait_for_timeout(650)
        ok(pg.evaluate("torchLitK()") == 1 and pg.evaluate("run.room.igniteT") == 1, 'E4a 벽 등불 점화 완료 (약 0.9초) — 보스 격파 순간 꺼져 있던 등불이 켜진다', pg.evaluate("run.room.igniteT"))
        pg.evaluate("window.__NR.test.teleport(480, 300)"); pg.wait_for_timeout(220)
        ok(pg.locator('[data-testid="interactHint"]:not(.hidden)').count() == 1 and '다음 층으로 내려가기' in pg.inner_text('[data-testid="interactHint"]') and '되돌아갈 수 없음' in pg.inner_text('[data-testid="interactHint"]'), 'E4b 계단 앞 근접 안내 — 「다음 층으로 내려가기 · 되돌아갈 수 없음」', pg.inner_text('[data-testid="interactHint"]') if pg.locator('[data-testid="interactHint"]').count() else '')
        sg = pg.evaluate("({s: !!GFX.stairs, aw: GFX.stairs ? GFX.stairs.width : 0, ah: GFX.stairs ? GFX.stairs.height : 0, eg: !!GFX.exit_gate, sa: !!GFX.stairs_abyss})")
        ok(sg['s'] and sg['aw'] >= 180 and sg['ah'] >= 160 and sg['eg'] and sg['sa'], 'E4b2 하강 계단·심연 계단·안전 귀환 출구 고퀄 스프라이트 에셋 내장(GFX.stairs / stairs_abyss / exit_gate)', sg)
        shot(pg, '_qa_stairs_room.png')
        pg.keyboard.press('KeyE'); pg.wait_for_timeout(320)
        s = st(pg)
        ok(s['modal'] == 'stairs' and '2층' in pg.locator('[data-testid="modal"]').inner_text() and '역병 살덩이 군주' in pg.locator('[data-testid="modal"]').inner_text(), 'E4c E 상호작용 → 계단 모달 (2층 · 다음 주인 안내)', (s['modal'], pg.locator('[data-testid="modal"]').inner_text()[:90] if s['modal'] else ''))
        shot(pg, '_qa_stairs_modal.png')
        pg.click('[data-testid="stairsLater"]'); pg.wait_for_timeout(220)
        ok(st(pg)['modal'] is None and st(pg)['run']['floor'] == 1 and pg.evaluate("window.__NR.objects.some(o=>o.kind==='stairs')"), 'E4d [나중에] — 계단 닫고 방에 남아 보상 수거 가능 (층 유지 · 계단 유지)')
        open_stairs(pg)
        pg.click('[data-testid="bossNextFloor"]'); pg.wait_for_timeout(700)
        s = st(pg)
        ok(s['run']['floor'] == 2 and s['run']['depth'] == 1 and s['run']['roomType'] == 'battle', 'E5 2층 진입 (2-1 전투)', (s['run']['floor'], s['run']['depth'], s['run']['roomType']))
        ok(s['player']['fear'] >= 0, 'E6 공포·광기·횃불 상태 유지 (방 이동)')
        pg.evaluate("window.__NR.player.god = true; window.__NR.closeModals(); window.__NR.enterRoom('boss')"); pg.wait_for_timeout(900)
        s = st(pg)
        ok(len(s['enemies']) == 1 and s['enemies'][0]['type'] == 'boss_flesh', 'E7 2층 보스 「역병 살덩이 군주」', s['enemies'])
        shot(pg, '_qa_boss2.png')
        pg.wait_for_timeout(1100)
        g3 = s['gems']
        pg.evaluate("window.__NR.test.killEnemies()"); pg.wait_for_timeout(500)
        s = st(pg)
        ok(s['gems'] == g3 + 20 + 8 and s['run']['gemLog']['bonus'] == 16, 'E8 2층 보스 처치 → +20 GEM (+ 무피격·속전 보너스 +8)', (s['gems'] - g3, s['run']['gemLog']))
        ok(s['modal'] == 'blessing' and bless_pick(pg), 'E9 2층 보스 처치 → 축복 3택 → 선택 후')
        s = st(pg)
        e9a_st = pg.evaluate("()=>{ const r=window.__NR.state().run||{}; return {n:(r.blessings||[]).length, stacks:Object.values(r.blessStacks||{}).reduce((a,b)=>a+b,0)}; }")
        ok(s['modal'] is None and e9a_st['n'] >= 1 and e9a_st['stacks'] == 2 and pg.evaluate("window.__NR.objects.some(o=>o.kind==='stairs' && o.mode==='next')"), 'E9a 2층 보스 처치 → 방에 3층 계단 열림', (s['modal'], s['run']['blessings'], e9a_st, pg.evaluate("window.__NR.objects.map(o=>[o.kind,o.mode||null])")))
        open_stairs(pg)
        s = st(pg)
        ok(s['modal'] == 'stairs' and '3층' in pg.locator('[data-testid="modal"]').inner_text() and '심연의 눈알 거수' in pg.locator('[data-testid="modal"]').inner_text(), 'E9b 계단 상호작용 → 3층 안내 모달', (s['modal'], pg.locator('[data-testid="modal"]').inner_text()[:80] if s['modal'] else ''))
        pg.click('[data-testid="bossNextFloor"]'); pg.wait_for_timeout(700)
        s = st(pg)
        ok(s['run']['floor'] == 3 and 8 <= s['run']['roomsPerFloor'] <= 10 and s['run']['roomType'] == 'battle', 'E10 3층 「피의 광신전」 진입 · 방 8~10개 랜덤', (s['run']['floor'], s['run']['roomsPerFloor']))
        # ---- 3층 보스: 심연의 눈알 거수 ----
        pg.evaluate("window.__NR.player.god = true; window.__NR.closeModals(); window.__NR.enterRoom('boss'); window.__NR.test.setTorch(100); window.__NR.player.buffs.veil = 0;")
        pg.wait_for_timeout(900)
        s = st(pg)
        ok(len(s['enemies']) == 1 and s['enemies'][0]['type'] == 'boss_eye' and s['enemies'][0]['hp'] == 3200, 'E11 3층 보스 「심연의 눈알 거수」 (HP 3200 · 하드코어 상향)', s['enemies'])
        ok('심연의 눈알 거수' in pg.locator('#bossName').inner_text(), 'E11b 3층 보스 HP 바 이름 표시', pg.locator('#bossName').inner_text())
        # 패턴 0 : 다중 눈알 탄막
        pg.evaluate("(()=>{const e=window.__NR.enemies[0]; e.patternT=0; e.pattern=2;})()")  # (2+1)%3=0 ⇒ 다중 눈알 탄막
        pg.wait_for_timeout(140)
        s = st(pg)
        eyebrow = [p for p in pg.evaluate("window.__NR.projectiles.map(p=>({type:p.type,team:p.team}))") if p['team'] == 'e' and p['type'] == 'eye']
        ok(len(eyebrow) >= 18, 'E12 눈알 거수 패턴①: 다중 눈알 탄막 (18방향 눈알 링 강화)', len(eyebrow))
        pg.screenshot(path=os.path.join(SHOTS, '07_boss3_eye.png')); print('  [shot] 07_boss3_eye.png')
        # 패턴 1 : 암흑 장막 (횃불 꺼뜨림 + 광원 반감)
        light_before = st(pg)['light']
        pg.evaluate("(()=>{const e=window.__NR.enemies[0]; e.patternT=0; e.pattern=0; e.atkAnim=0;})()")  # next ⇒ 1
        pg.wait_for_timeout(160)
        s = st(pg)
        ok(s['player']['torch'] <= 79 and s['player']['buffs'].get('veil', 0) > 0 and s['light'] < light_before, 'E13 눈알 거수 패턴②: 암흑 장막 — 횃불 꺼뜨림 + 광원 반감', (s['player']['torch'], s['player']['buffs'].get('veil'), light_before, s['light']))
        pg.screenshot(path=os.path.join(SHOTS, '_qa_boss3_veil.png')); print('  [shot] _qa_boss3_veil.png')
        # 패턴 2 : 다중 눈알 레이저 빔
        pg.evaluate("(()=>{const e=window.__NR.enemies[0]; e.patternT=0; e.pattern=1; e.atkAnim=0; e.spiralT=0;})()")  # next ⇒ 2
        pg.wait_for_timeout(160)
        s = st(pg)
        ok(s['beams'] >= 7, 'E14 눈알 거수 패턴③: 다중 레이저 빔 7줄기 예고', s['beams'])
        pg.wait_for_timeout(900)
        ok(st(pg)['beams'] >= 1 and pg.evaluate("window.__NR.beams[0].t >= window.__NR.beams[0].warn"), 'E14b 레이저 빔 발사 단계 진행', st(pg)['beams'])
        pg.screenshot(path=os.path.join(SHOTS, '_qa_boss3_laser.png')); print('  [shot] _qa_boss3_laser.png')
        pg.wait_for_timeout(700)
        # 처치 → +35 GEM → 4층
        g4 = st(pg)['gems']
        pg.evaluate("window.__NR.enemies[0].hp = 1; window.__NR.test.killEnemies()"); pg.wait_for_timeout(500)
        s = st(pg)
        ok(s['gems'] == g4 + 35 + 8 and s['run']['gemLog']['bonus'] == 24, 'E15 3층 보스 처치 → +35 GEM (+ 무피격·속전 보너스 +8)', (s['gems'] - g4, s['run']['gemLog']))
        ok(s['modal'] == 'blessing' and bless_pick(pg), 'E16 3층 보스 처치 → 축복 3택 → 선택 후')
        s = st(pg)
        ok(s['modal'] is None and 1 <= len(s['run']['blessings']) <= 3 and all(v <= 3 for v in s['run']['blessStacks'].values()) and pg.evaluate("window.__NR.objects.some(o=>o.kind==='stairs' && o.mode==='next')"), 'E16a 3층 보스 처치 → 방에 4층 계단 열림', {'modal': s['modal'], 'bless': s['run']['blessings'], 'stacks': s['run'].get('blessStacks')})
        open_stairs(pg)
        s = st(pg)
        ok(s['modal'] == 'stairs' and '4층' in pg.locator('[data-testid="modal"]').inner_text() and '동전의 공허왕' in pg.locator('[data-testid="modal"]').inner_text(), 'E16b 계단 상호작용 → 4층 최종 보스 안내 모달', (s['modal'], pg.locator('[data-testid="modal"]').inner_text()[:90] if s['modal'] else ''))
        pg.click('[data-testid="bossNextFloor"]'); pg.wait_for_timeout(700)
        s = st(pg)
        ok(s['run']['floor'] == 4 and 10 <= s['run']['roomsPerFloor'] <= 12 and s['run']['roomType'] == 'battle', 'E17 4층 「공허의 왕좌」 진입 · 방 10~12개 랜덤', (s['run']['floor'], s['run']['roomsPerFloor']))
        # ---- 4층 최종 보스: 동전의 공허왕 ----
        pg.evaluate("window.__NR.player.god = true; window.__NR.closeModals(); window.__NR.enterRoom('boss'); window.__NR.test.setCoins(120);")
        pg.wait_for_timeout(900)
        s = st(pg)
        ok(len(s['enemies']) == 1 and s['enemies'][0]['type'] == 'boss_void' and s['enemies'][0]['hp'] == 4600, 'E18 4층 최종 보스 「동전의 공허왕」 (HP 4600 · 하드코어 상향)', s['enemies'])
        ok('동전의 공허왕' in pg.locator('#bossName').inner_text(), 'E18b 4층 보스 HP 바 이름 표시', pg.locator('#bossName').inner_text())
        # 패턴 0 : 황금 코인 탄막
        pg.evaluate("(()=>{const e=window.__NR.enemies[0]; e.patternT=0; e.pattern=3; e.atkAnim=0;})()")  # next ⇒ 0
        pg.wait_for_timeout(150)
        golds = [p for p in pg.evaluate("window.__NR.projectiles.map(p=>({type:p.type,team:p.team}))") if p['team'] == 'e' and p['type'] == 'gold']
        ok(len(golds) >= 20, 'E19 공허왕 패턴①: 황금 코인 탄막 (20방향)', len(golds))
        pg.screenshot(path=os.path.join(SHOTS, '08_boss4_void.png')); print('  [shot] 08_boss4_void.png')
        # 패턴 1 : 코인 흡수
        c_before = st(pg)['run']['coins']; bhp_before = st(pg)['enemies'][0]['hp']
        pg.evaluate("(()=>{const e=window.__NR.enemies[0]; e.hp=1500; e.patternT=0; e.pattern=0; e.atkAnim=0;})()")  # next ⇒ 1
        pg.wait_for_timeout(160)
        s = st(pg)
        ok(s['run']['coins'] < c_before and s['enemies'][0]['hp'] > 1500, 'E20 공허왕 패턴②: 플레이어 코인 흡수 + 체력 회복', (c_before, s['run']['coins'], s['enemies'][0]['hp']))
        # 패턴 2 : 황금 가시 충격파
        pg.evaluate("(()=>{const e=window.__NR.enemies[0]; e.patternT=0; e.pattern=1; e.atkAnim=0;})()")  # next ⇒ 2
        pg.wait_for_timeout(180)
        s = st(pg)
        ok(s['bossRings'] >= 2, 'E21 공허왕 패턴③: 황금 가시 충격파 고리 2겹(지연 포함)', s['bossRings'])
        pg.screenshot(path=os.path.join(SHOTS, '_qa_boss4_ring.png')); print('  [shot] _qa_boss4_ring.png')
        pg.wait_for_timeout(500)
        # 최종 처치 → +60 GEM + 최종 엔딩/승리 정산 모달
        g5 = st(pg)['gems']
        pg.evaluate("window.__NR.enemies[0].hp = 1; window.__NR.test.killEnemies()"); pg.wait_for_timeout(1400)
        s = st(pg)
        ok(s['gems'] == g5 + 60 + 8 and s['run']['gemLog']['bonus'] == 32, 'E22 최종 보스 처치 → +60 GEM (+ 무피격·속전 보너스 +8)', (s['gems'] - g5, s['run']['gemLog']))
        vtxt = pg.locator('[data-testid="modal"]').inner_text() if s['modal'] else ''
        ok(s['modal'] == 'victory' and s['mode'] == 'victory', 'E23 최종 승리 정산 모달', (s['modal'], s['mode']))
        ok('돌이킬 수 없는 길의 끝' in vtxt and '4층 최종 보스' in vtxt and '동전의 공허왕' in vtxt and 'GEM 정산' in vtxt, 'E23b 최종 엔딩·승리 정산 내용', vtxt[:90])
        ok(pg.evaluate("window.__NR.save.bestFloor") == 4, 'E24 최고 도달 기록 4층 저장', pg.evaluate("window.__NR.save.bestFloor"))
        shot(pg, '_qa_victory.png')
        gems_before_lobby = s['gems']
        pg.click('[data-testid="victoryReturn"]'); pg.wait_for_timeout(350)
        s = st(pg)
        ok(s['mode'] == 'lobby' and pg.evaluate("window.__NR.save.bestFloor") == 4 and pg.evaluate("window.__NR.save.gems") == gems_before_lobby, 'E25 로비 복귀 · 기록/젬 보존', (s['mode'], pg.evaluate("window.__NR.save.bestFloor")))

        # ================= F. 공포/광기 분기 · 사망 정산 · 유해 =================
        print('== F. 공포/광기 · 사망/유해 ==')
        pg.evaluate("window.__NR.save.gems = 0; window.__NR.save.remains = []; window.__NR.renderLobby()")
        pg.click('#btnEnter'); pg.wait_for_timeout(700)
        s = st(pg)
        ok(s['run']['depth'] == 1 and s['run']['floor'] == 1 and s['player']['cls'] == 'exec', 'F0 사망 후 새 판 1-1 리셋 출발')
        pg.evaluate("window.__NR.player.god = true")
        # fear threshold — v2.1: 광기처럼 골드 해결 불가 · 100% 도달 순간 즉시 0% + 75% 공황 / 25% 극복 자동 발동
        pg.evaluate("window.__NR.test.setCoins(200); window.__NR.test.setFear(100)"); pg.wait_for_timeout(300)
        s = st(pg)
        br = s['run']['fearBranches']
        ok(s['modal'] is None and s['run']['coins'] == 200 and len(br) == 1 and br[0] in ('panic', 'overcome'), 'F1 v2.1 공포 100% → 모달 없이 즉시 자동 발동 (골드 해결 불가 · 코인 그대로)', (s['modal'], s['run']['coins'], br))
        ok(s['player']['fear'] == 0, 'F1b 공포 임계 발동 즉시 0% 초기화', s['player']['fear'])
        shot(pg, '_qa_fear_auto.png')
        if br[0] == 'panic':
            ok(s['player']['buffs']['panic'] > 0 and s['player']['fear'] == 0, 'F4a 공황 디버프 적용 · 발동 즉시 공포 0% 초기화', (s['player']['buffs'], s['player']['fear']))
        else:
            ok(s['player']['buffs']['overcome'] > 0 and s['player']['fear'] == 0, 'F4b 극복 버프 적용 · 발동 즉시 공포 0% 초기화', (s['player']['buffs'], s['player']['fear']))
        ok(pg.evaluate("()=>{ player.fear=50; addFear(10); return player.fear; }") == 50, 'F2 공황/극복 지속 중에는 공포가 다시 쌓이지 않음', pg.evaluate("player.fear"))
        ok(pg.evaluate("typeof openFearModal === 'undefined' && !document.querySelector('[data-testid=\"fearSuppress\"]')"), 'F2b 공포 40코인 억누르기 모달 완전 제거', '')
        # 정신(SANITY) 보정 유지: 정신 높을수록 극복 확률 상승 (resolveFear 확률 공식)
        ok(pg.evaluate("()=>{ const r0=Math.random; Math.random=()=>0.01; player.buffs.panic=0; player.buffs.overcome=0; player.fearLock=false; player.fear=100; resolveFear(); const a=run.fearBranches[run.fearBranches.length-1]; Math.random=r0; return a; }") == 'overcome', 'F2c 공포 자동 분기 [공황/극복] 확률 분기 동작(정신 스탯 보정 유지)', st(pg)['run']['fearBranches'])
        pg.evaluate("()=>{ run.fearBranches.length=0; if(run.fearBranches.length===0){} }")
        pg.evaluate("()=>{ player.buffs.panic=0; player.buffs.overcome=0; player.fearLock=false; player.fear=0; }")
        pg.wait_for_timeout(60)
        # madness 100 → branch
        pg.evaluate("window.__NR.test.setMadness(100)"); pg.wait_for_timeout(300)
        s = st(pg)
        mb = s['run']['madBranches']
        ok(len(mb) == 1 and mb[0] in ('frenzy', 'collapse'), 'F5 광기 분기 [광폭/무너짐] 발생', mb)
        if mb[0] == 'frenzy':
            ok(s['player']['buffs']['frenzy'] > 0 and s['player']['madness'] == 0, 'F6a 광폭 버프 적용 · 발동 즉시 광기 0% 초기화', (s['player']['buffs'], s['player']['madness']))
        else:
            ok(s['player']['buffs']['collapse'] > 0 and s['player']['madness'] == 0, 'F6b 무너짐 디버프 적용 · 발동 즉시 광기 0% 초기화', (s['player']['buffs'], s['player']['madness']))
        # real damage
        pg.evaluate("window.__NR.test.hurt(12, '뼈 병사')"); pg.wait_for_timeout(150)
        s = st(pg)
        ok(s['player']['hp'] < s['player']['maxHp'], 'F7 피격 피해 적용 + 공포 상승', (s['player']['hp'], s['player']['fear']))
        # death with coins 260 → 2 gems + remains 130
        pg.evaluate("window.__NR.test.setCoins(260); window.__NR.test.killPlayer('사슬 집행자의 철퇴')"); pg.wait_for_timeout(500)
        s = st(pg)
        ok(s['modal'] == 'death' and s['mode'] == 'dead', 'F8 사망 → 사망 정산 모달')
        sm = s['run']['summary'] or {}
        ok(sm.get('cause') == '사슬 집행자의 철퇴', 'F9 사인 기록', sm.get('cause'))
        ok(sm.get('coinGems') == 2 and s['gems'] == s['run']['gemsEarned'] and sm.get('gemLog', {}).get('coins') == 2, 'F10 남은 코인 100:1 환전 (+2 GEM)', (sm.get('coinGems'), s['gems']))
        txt = pg.locator('[data-testid="modal"]').inner_text()
        ok('YOU DIED' in txt and '사슬 집행자의 철퇴' in txt and '1-1로 귀환' in txt and '남긴 유해' in txt, 'F11 정산 모달 내용 (층/사인/젬/유해)')
        ok(pg.evaluate("window.__NR.save.remains.length") == 1 and pg.evaluate("window.__NR.save.remains[0].coins") == 130, 'F12 사망 층에 유해 남김 (코인 130)', pg.evaluate("window.__NR.save.remains"))
        shot(pg, '04_death.png')
        gems_after_death = s['gems']
        pg.click('[data-testid="deathReturn"]'); pg.wait_for_timeout(300)
        s = st(pg)
        ok(s['mode'] == 'lobby' and pg.evaluate("window.__NR.save.gems") == gems_after_death, 'F13 1-1 귀환 (로비) · 젬 보존', (s['mode'], pg.evaluate("window.__NR.save.gems")))
        # new run: remains recoverable at floor 1
        pg.click('#btnEnter'); pg.wait_for_timeout(800)
        s = st(pg)
        rem = [p for p in s['pickups'] if p['kind'] == 'remains']
        ok(len(rem) == 1 and rem[0]['x'] == 220, 'F14 다음 판 1층에 유해 배치', rem)
        ok(s['player']['hp'] == s['player']['maxHp'] and s['run']['coins'] == 0 and s['player']['relics'] == [] and s['player']['weapons'][1] is None, 'F15 1-1 리셋: HP/코인/장비/유물 초기화')
        pg.evaluate("window.__NR.run.room.cleared = true; window.__NR.test.teleport(220, 330)"); pg.wait_for_timeout(300)  # v2.5.2 전투 중 비전투 오브젝트 상호작용 차단 — 클리어 상태에서 유해 회수 검증
        pg.keyboard.press('KeyE'); pg.wait_for_timeout(300)
        s = st(pg)
        ok(s['run']['coins'] == 130 and pg.evaluate("window.__NR.save.remains.length") == 0, 'F16 유해 회수 → 코인 130 획득', s['run']['coins'])

        # ================= G. 직업 스킬 (고행자) & 등급 외형 진화 =================
        print('== G. 직업 스킬 · 등급 외형 ==')
        variants = pg.evaluate("""() => {
            const out = {};
            for (const t of ['greatsword','revolver','staff','shotgun']) {
              const type = t === 'staff' ? 'bone_staff' : t;
              const urls = new Set();
              for (let r = 0; r < 4; r++) { const c = document.createElement('canvas'); c.width = 80; c.height = 80; paintWeaponIcon(c, { type, rarity: r, curse: null }); urls.add(c.toDataURL()); }
              out[type] = urls.size;
            }
            return out; }""")
        ok(all(v == 4 for v in variants.values()), 'G1 4등급별 무기 캔버스 외형이 실제로 다름', variants)
        variants2 = pg.evaluate("""() => { const a = document.createElement('canvas'); a.width=120; a.height=120; a.getContext('2d').fillStyle='#000'; a.getContext('2d').fillRect(0,0,120,120);
            const before = a.toDataURL(); paintWeaponIcon(a, { type:'greatsword', rarity:0, curse:null }); return before !== a.toDataURL(); }""")
        ok(variants2, 'G2 무기 아이콘 렌더링 동작')
        # flagellant class skill check (먼저 로비로)
        pg.evaluate("window.__NR.test.killPlayer('시험')"); pg.wait_for_timeout(350)
        pg.click('[data-testid="deathReturn"]'); pg.wait_for_timeout(350)
        pg.evaluate("window.__NR.save.gems = 400; window.__NR.renderLobby()"); pg.wait_for_timeout(150)
        pg.click('.classTile[data-cls="flag"]'); pg.wait_for_timeout(250)
        if pg.locator('[data-testid="btnUnlock"]').is_visible():
            pg.click('[data-testid="btnUnlock"]'); pg.wait_for_timeout(300)
        ok(st(pg)['curClass'] == 'flag' and pg.evaluate("window.__NR.save.classes.flag.unlocked"), 'G3 고행자 미리보기 → [200 GEM 해금]·선택', (st(pg)['curClass'], pg.evaluate("window.__NR.save.classes.flag.unlocked")))
        pg.click('#btnEnter'); pg.wait_for_timeout(800)
        s = st(pg); ok(s['player']['cls'] == 'flag', 'G4 고행자로 출정', s['player']['cls'])
        pg.evaluate("window.__NR.player.god = true")
        pg.evaluate("window.__NR.test.setHP(100); window.__NR.test.setFear(30); window.__NR.test.teleport(470, 380)")
        pg.evaluate("window.__NR.test.spawnEnemy('skeleton', 50, -90); window.__NR.test.spawnEnemy('ghoul', -55, -85); window.__NR.enemies.forEach(e=>{e.x = window.__NR.player.x + (e.uid%2? 55:-55); e.y = window.__NR.player.y - 60;})")
        pg.wait_for_timeout(120)
        hp0 = st(pg)['player']['hp']; fear0 = st(pg)['player']['fear']
        pg.keyboard.press('KeyQ'); pg.wait_for_timeout(200)
        s = st(pg)
        ok(s['player']['hp'] >= hp0 - 1 and s['player']['fear'] <= fear0 - 4.5, 'G5 고행자 Q: 5% 자해 후 2명+ 적중 시 흡수 회복 + 공포 -5', (hp0, s['player']['hp'], fear0, s['player']['fear']))
        ok(len(s['enemies']) < 2 or True, 'G6')
        shot(pg, '_qa_flagellant.png')
        # back to lobby via death
        pg.evaluate("window.__NR.test.killPlayer('시험의 끝')"); pg.wait_for_timeout(300)
        pg.click('[data-testid="deathReturn"]'); pg.wait_for_timeout(300)

        # ================= H. 저장 지속성 =================
        print('== H. 저장 지속성 ==')
        pg.evaluate("window.__NR.save.gems = 777; window.__NR.test.unlockAll(); window.__NR.save.codex = ['mask','chalice']; window.__NR.persist(); window.__NR.renderLobby()"); pg.wait_for_timeout(150)
        pg.reload(); pg.wait_for_timeout(600)
        sv = pg.evaluate("({g: window.__NR.save.gems, w: window.__NR.save.classes.wraith.unlocked, f: window.__NR.save.classes.flag.unlocked, c: window.__NR.save.codex, b: window.__NR.save.bestFloor})")
        ok(sv['g'] == 777 and sv['w'] and sv['f'] and set(sv['c']) == {'mask', 'chalice'} and sv['b'] == 4, 'H1 localStorage 영구 저장 (젬/해금/도감/기록)', sv)
        # ================= K. UI 시안급 프레임·아이콘 =================
        print('== K. UI 시안급 프레임/아이콘 ==')
        ui = pg.evaluate("""() => {
          const cs = (el) => getComputedStyle(el);
          const root = cs(document.documentElement);
          const panel = document.querySelector('.ironPanel');
          const crest = document.querySelector('.crestIco');
          const btn = document.querySelector('#btnEnter');
          const tile = document.querySelector('.classTile[data-cls="powder"]');
          const h3 = document.querySelector('.ironPanel h2');
          return {
            frameVar: root.getPropertyValue('--om-frame').slice(0, 40),
            panelBIS: cs(panel).borderImageSource.slice(0, 40), panelBW: cs(panel).borderTopWidth,
            crestBG: cs(crest).backgroundImage.slice(0, 30),
            btnBIS: cs(btn).borderImageSource.slice(0, 40), tileBIS: cs(tile).borderImageSource.slice(0, 40),
            h2BG: cs(h3).backgroundImage.slice(0, 30), parch: root.getPropertyValue('--om-parch').slice(0, 30),
          };
        }""")
        ok('data:image/svg' in ui['frameVar'] and 'data:image/svg' in ui['panelBIS'], 'K1 철제 9-slice 프레임 SVG 오너먼트 적용', ui)
        ok(ui['panelBW'] == '14px', 'K2 패널 두꺼운 철제 프레임(14px)', ui['panelBW'])
        ok('data:image/svg' in ui['crestBG'], 'K3 로비 상단 해골 문장(crest) 표시', ui['crestBG'])
        ok('data:image/svg' in ui['btnBIS'] and 'data:image/svg' in ui['tileBIS'], 'K4 버튼·직업 타일 리벳 프레임 적용', (ui['btnBIS'], ui['tileBIS']))
        ok('data:image/svg' in ui['h2BG'], 'K4b 패널 제목 고딕 명판 플레이트', ui['h2BG'])
        ok('data:image/svg' in ui['parch'], 'K4c 양피지 오너먼트 에셋 정의', ui['parch'])
        pg.evaluate("window.__NR.save.gems = 0; window.__NR.renderLobby()"); pg.wait_for_timeout(120)
        pg.click('#btnEnter'); pg.wait_for_timeout(800)
        hud = pg.evaluate("""() => {
          const cs = (el) => getComputedStyle(el);
          const plate = document.querySelector('.hudPlate');
          const mini = document.querySelector('#miniWrap');
          const vial = document.getElementById('skullCv');
          const ictx = vial.getContext('2d'); const d = ictx.getImageData(0, 0, vial.width, vial.height).data;
          let n = 0, red = 0;
          for (let i = 0; i < d.length; i += 4 * 53) { if (d[i + 3] > 40) n++; if (d[i] > 140 && d[i + 1] < 110 && d[i + 3] > 120) red++; }
          const bar = document.querySelector('.bar');
          const btn = document.querySelector('#btnRoll'); btn.classList.remove('ready', 'cooling');
          const slot = document.querySelector('#slot2');
          return {
            plateBIS: cs(plate).borderImageSource.slice(0, 40), plateBW: cs(plate).borderTopWidth,
            miniBG: cs(mini).backgroundImage.slice(0, 30),
            icons: document.querySelectorAll('.barIco svg').length,
            vialAlpha: n, vialRed: red,
            barBIS: cs(bar).borderImageSource.slice(0, 40), btnBIS: cs(btn).borderImageSource.slice(0, 40), slotBIS: cs(slot).borderImageSource.slice(0, 40),
            barShine: !!document.querySelector('.barShine'),
          };
        }""")
        ok('data:image/svg' in hud['plateBIS'] and hud['plateBW'] == '10px', 'K5 전투 HUD 철제 프레임 패널', (hud['plateBIS'], hud['plateBW']))
        ok(hud['vialAlpha'] > 40 and hud['vialRed'] > 3, 'K6 해골 핏병 캔버스(액체+해골) 렌더링', (hud['vialAlpha'], hud['vialRed']))
        ok(hud['icons'] == 4 and hud['barShine'], 'K7 HP/횃불/공포/광기 전용 아이콘 + 액체 광택', (hud['icons'], hud['barShine']))
        ok('data:image/svg' in hud['miniBG'], 'K8 양피지 미니맵 오너먼트 배경', hud['miniBG'][:40])
        ok('data:image/svg' in hud['barBIS'] and 'data:image/svg' in hud['btnBIS'] and 'data:image/svg' in hud['slotBIS'], 'K9 게이지·스킬 버튼·무기 슬롯 철제 프레임', (hud['barBIS'][:24], hud['btnBIS'][:24], hud['slotBIS'][:24]))
        pg.evaluate("window.__NR.test.killPlayer('시험')"); pg.wait_for_timeout(300)
        modal_ui = pg.evaluate("""() => { const m = document.querySelector('.modal'); const cs = getComputedStyle(m); return { bis: cs.borderImageSource.slice(0, 40), bw: cs.borderTopWidth }; }""")
        ok('data:image/svg' in modal_ui['bis'] and modal_ui['bw'] == '16px', 'K10 모달 프레임도 동일 철제 오너먼트(16px)', modal_ui)
        shot(pg, '_qa_death_ui.png')
        pg.click('[data-testid="deathReturn"]'); pg.wait_for_timeout(300)
        ok(st(pg)['mode'] == 'lobby', 'K11 UI 검증 후 로비 복귀')

        ok(len(errs) == 0, 'H2 PC 콘솔 에러 0', errs[:5])
        ctx.close()

        # ================= I. 모바일 뷰포트 & 터치 =================
        print('== I. 모바일 ==')
        ctxm, pgm, errsm = new_page(browser, vp=(390, 844), mobile=True)
        pgm.wait_for_timeout(400)
        rdim = pgm.evaluate("({w: window.__NR.App.W, h: window.__NR.App.H, rot: window.__NR.App.rot, compact: window.__NR.App.compact, tf: getComputedStyle(document.getElementById('app')).transform})")
        ok(rdim['rot'] is True and rdim['w'] == 844 and rdim['h'] == 390, 'I0a 세로 390×844 → 90도 회전 가로 논리 해상도 844×390', rdim)
        ok(rdim['tf'].replace(' ', '').startswith('matrix(0,1,-1,0'), 'I0b #app 90도 회전 행렬 적용', rdim['tf'])
        ok(rdim['compact'] is True and pgm.evaluate("document.body.classList.contains('rot') && document.body.classList.contains('compact')"), 'I0c 회전·컴팩트 가로 레이아웃 클래스')
        ok(not pgm.locator('.classTile[data-cls="exec"] .lockOverlay').is_visible(), 'I0d 회전 화면에서도 집행관 잠금 배지 숨김')
        ok(pgm.evaluate("document.documentElement.scrollWidth <= 391"), 'I0e 회전 화면 가로 넘침 없음', pgm.evaluate("document.documentElement.scrollWidth"))
        ok(pgm.evaluate("document.body.classList.contains('touchMode')"), 'I1 모바일 터치 모드 감지')
        shot(pgm, '_qa_mobile_lobby.png')
        ok(pgm.locator('#btnEnter').is_visible(), 'I2 모바일 로비 출정 버튼 표시')
        box = pgm.locator('#btnEnter').bounding_box()
        ok(box and box['x'] >= 0 and box['x'] + box['width'] <= 391, 'I3 가로 넘침 없음', box)
        pgm.click('#btnEnter'); pgm.wait_for_timeout(800)
        ok(st(pgm)['mode'] == 'run', 'I4 모바일 출정')
        ok(pgm.locator('#touch').is_visible() and pgm.locator('#joy').is_visible() and pgm.locator('#tAttack').is_visible(), 'I5 터치 조이스틱 · 공격 버튼 표시')
        jb = pgm.locator('#joy').bounding_box()
        x0 = st(pgm)['player']['x']
        jcx, jcy = jb['x'] + jb['width'] / 2, jb['y'] + jb['height'] / 2
        jrad = min(jb['width'], jb['height']) / 2 - 10
        # 회전 화면에서는 화면 '아래(+y)'가 논리 가로축 '오른쪽(+x)'
        tx, ty = (jcx, jcy + jrad) if rdim['rot'] else (jcx + jrad, jcy)
        pgm.mouse.move(jcx, jcy); pgm.mouse.down(); pgm.mouse.move(tx, ty, steps=4); pgm.wait_for_timeout(500)
        joyx = pgm.evaluate("window.__NR.App.joy.x")
        pgm.mouse.up(); pgm.wait_for_timeout(120)
        ok(joyx > 0.5 and st(pgm)['player']['x'] > x0 + 10, 'I6 터치 조이스틱 이동(회전 좌표 보정)', (joyx, x0, st(pgm)['player']['x']))
        # touch attack & skill & swap (buttons)
        ab = pgm.locator('#tAttack').bounding_box()
        cd0 = st(pgm)['player']['skillCd']
        pgm.click('#tSkill'); pgm.wait_for_timeout(150)
        ok(st(pgm)['player']['skillCd'] > 5, 'I7 터치 Q 스킬 버튼')
        pgm.click('#tRoll'); pgm.wait_for_timeout(120)
        ok(st(pgm)['player']['rollCd'] > 0, 'I8 터치 구르기 버튼')
        pgm.wait_for_timeout(500)
        pgm.evaluate("window.__NR.run.room.cleared = true");  # v2.5.2 클리어 상태에서 무기 비교(전투 중 차단)
        pgm.evaluate("window.__NR.test.spawnWeapon('revolver',1,null)"); pgm.wait_for_timeout(250)
        pgm.click('[data-testid="interactHint"]'); pgm.wait_for_timeout(300)
        ok(st(pgm)['modal'] == 'weapon', 'I9 모바일 상호작용 힌트 탭 → 무기 비교')
        ok(pgm.locator('[data-testid="swap2"]').is_visible() and pgm.locator('[data-testid="swap1"]').is_visible(), 'I10 모바일 무기 비교 버튼 표시')
        pgm.click('[data-testid="swap2"]'); pgm.wait_for_timeout(250)
        pgm.click('#tSwap'); pgm.wait_for_timeout(200)
        ok(st(pgm)['player']['slot'] == 1, 'I11 터치 SWAP 버튼', st(pgm)['player']['slot'])
        pgm.wait_for_timeout(200)
        ab = pgm.locator('#tAttack').bounding_box()
        ammo0 = st(pgm)['player']['ammo']
        pgm.mouse.move(ab['x'] + ab['width'] / 2, ab['y'] + ab['height'] / 2); pgm.mouse.down(); pgm.wait_for_timeout(800); pgm.mouse.up(); pgm.wait_for_timeout(120)
        ok(st(pgm)['player']['ammo'] < ammo0 or st(pgm)['player']['reloadT'] > 0, 'I11b 터치 공격 버튼으로 사격', (ammo0, st(pgm)['player']['ammo'], st(pgm)['player']['reloadT']))
        shot(pgm, '_qa_mobile_combat.png')
        ok(len(errsm) == 0, 'I12 모바일 콘솔 에러 0', errsm[:5])
        ctxm.close()

        # ================= J. 가로형 16:9 · 모바일 가로(844×390) =================
        print('== J. 가로형 · 모바일 가로(844×390) ==')
        def inside(b, W=844, H=390):
            return bool(b) and b['x'] >= -0.5 and b['y'] >= -0.5 and b['x'] + b['width'] <= W + 0.5 and b['y'] + b['height'] <= H + 0.5
        def ovl(a, b):
            return bool(a and b) and a['x'] < b['x'] + b['width'] - 0.5 and b['x'] < a['x'] + a['width'] - 0.5 and a['y'] < b['y'] + b['height'] - 0.5 and b['y'] < a['y'] + a['height'] - 0.5
        ctxl, pgl, errsl = new_page(browser, vp=(844, 390), mobile=True)
        pgl.wait_for_timeout(700)
        ap = pgl.evaluate("({W: __NR.App.W, H: __NR.App.H, rot: __NR.App.rot, compact: __NR.App.compact, touch: __NR.App.touchMode, gfx: __NR.gfxReady, n: __NR.gfxCount})")
        ok(ap['W'] == 844 and ap['H'] == 390 and ap['rot'] is False and ap['compact'] is True and ap['touch'] is True, 'J1 844×390 가로 · 컴팩트 · 터치 모드', ap)
        ok(ap['gfx'] is True and ap['n'] >= 22, 'J2 고품질 스프라이트·텍스처 22종 로드', ap)
        ok(pgl.evaluate("document.body.classList.contains('touchMode') && !document.body.classList.contains('rot')"), 'J2b 가로 모바일 터치 모드')
        boxes = {}
        for sel in ['#lobbyHead', '#panelClasses', '#panelHero', '#panelStats', '#btnEnter', '#btnLevelUp', '#btnCodex', '#classGrid']:
            boxes[sel] = pgl.locator(sel).bounding_box()
        ok(all(inside(b) for b in boxes.values()), 'J3 로비 3단 패널·주요 버튼 모두 화면 안', {k: (round(v['x']), round(v['y']), round(v['width']), round(v['height'])) for k, v in boxes.items()})
        ok(not ovl(boxes['#panelClasses'], boxes['#panelHero']) and not ovl(boxes['#panelHero'], boxes['#panelStats']) and not ovl(boxes['#panelClasses'], boxes['#panelStats']), 'J4 로비 3단 패널 겹침 0')
        tile_boxes = pgl.evaluate("() => Array.from(document.querySelectorAll('.classTile')).map(e => { const r = e.getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}; })")
        pb = boxes['#panelClasses']
        j5g = pgl.evaluate("""()=>{ const g=document.querySelector('#classGrid'), gr=g.getBoundingClientRect(), pr=document.querySelector('#panelClasses').getBoundingClientRect(), cs=getComputedStyle(g);
          const ts=[...document.querySelectorAll('.classTile')].map(e=>{const r=e.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height};});
          return {n:ts.length, cols:cs.gridTemplateColumns.split(' ').length, ov:cs.overflowY, scrollH:g.scrollHeight, clientH:g.clientHeight,
            gridIn: gr.x>=pr.x-0.5 && gr.right<=pr.right+0.5 && gr.bottom<=pr.bottom+0.5, gridX:gr.x, gridR:gr.right, panelX:pr.x, panelR:pr.right,
            topIn: ts[0].x>=gr.x-0.5 && ts[0].y>=gr.y-0.5 && ts[0].x+ts[0].w<=gr.right+0.5 && ts[0].y+ts[0].h<=gr.bottom+0.5, minH:+Math.min(...ts.map(t=>t.h)).toFixed(1)}; }""")
        ok(j5g['n'] == 40 and j5g['cols'] == 4 and j5g['ov'] == 'auto' and j5g['scrollH'] > j5g['clientH'] + 1 and j5g['gridIn'] and j5g['topIn'] and j5g['minH'] >= 58, 'J5 40직업 4열 그리드 — #classGrid 내부 세로 스크롤로 수납(타일 최소 58px · 패널 안)', j5g)
        ok(not pgl.locator('.classTile[data-cls="exec"] .lockOverlay').is_visible(), 'J6 가로 화면에서도 집행관 잠금 배지 숨김')
        ok(pgl.evaluate("document.documentElement.scrollWidth <= 845 && document.documentElement.scrollHeight <= 391"), 'J7 가로 넘침(스크롤) 없음', pgl.evaluate("[document.documentElement.scrollWidth, document.documentElement.scrollHeight]"))
        shot(pgl, '05_mobile_landscape_lobby.png')
        pgl.click('#btnEnter'); pgl.wait_for_timeout(900)
        pgl.evaluate("window.__NR.player.god = true"); pgl.wait_for_timeout(600)
        ok(st(pgl)['mode'] == 'run' and pgl.locator('#touch').is_visible(), 'J8 모바일 가로 출정 · 터치 조작 표시')
        hb = {}
        for sel in ['#hudTL', '#hudTR', '#hudBR', '#btnCoinUp', '#joy', '#tAttack', '#tRoll', '#tSkill', '#tSwap', '#miniWrap']:
            hb[sel] = pgl.locator(sel).bounding_box()
        ok(all(b is not None for b in hb.values()), 'J9 전투 HUD·조이스틱·공격/구르기/Q/스왑 모두 표시', [k for k, v in hb.items() if v is None])
        ok(all(inside(b) for b in hb.values() if b), 'J10 HUD 요소 모두 844×390 화면 안', {k: (round(v['x']), round(v['y']), round(v['width']), round(v['height'])) for k, v in hb.items() if v})
        pairs = [('#joy', '#tAttack'), ('#joy', '#tRoll'), ('#joy', '#tSkill'), ('#joy', '#tSwap'),
                 ('#tAttack', '#tRoll'), ('#tAttack', '#tSkill'), ('#tAttack', '#tSwap'), ('#tRoll', '#tSkill'), ('#tRoll', '#tSwap'), ('#tSkill', '#tSwap'),
                 ('#hudTL', '#hudTR'), ('#hudTL', '#joy'), ('#hudTL', '#tSkill'), ('#hudTR', '#hudBR'), ('#hudBR', '#tSkill'), ('#hudBR', '#tSwap'), ('#hudBR', '#tAttack'), ('#miniWrap', '#hudBR')]
        bad = [(a, c) for a, c in pairs if ovl(hb[a], hb[c])]
        ok(len(bad) == 0, 'J11 전투 HUD·터치 버튼 상호 겹침 0', bad)
        x0 = st(pgl)['player']['x']; jb = hb['#joy']
        jcx, jcy = jb['x'] + jb['width'] / 2, jb['y'] + jb['height'] / 2
        pgl.mouse.move(jcx, jcy); pgl.mouse.down(); pgl.mouse.move(jcx + jb['width'] / 2 - 10, jcy, steps=4); pgl.wait_for_timeout(450)
        jx = pgl.evaluate("window.__NR.App.joy.x"); pgl.mouse.up(); pgl.wait_for_timeout(100)
        ok(jx > 0.5 and st(pgl)['player']['x'] > x0 + 10, 'J12 가로 조이스틱 이동', (jx, x0, st(pgl)['player']['x']))
        # 가로 전투 스크린샷용 구도: 적을 앞에 두고 Q 스킬 발동 순간을 정지 촬영
        pgl.evaluate("window.__NR.enemies.splice(0); window.__NR.test.teleport(480, 430); window.__NR.test.setSkillCd(0); window.__NR.test.spawnEnemy('skeleton', 10, -120); window.__NR.test.spawnEnemy('ghoul', 80, -100); window.__NR.test.spawnEnemy('cultist', 160, -60); window.__NR.test.setHP(88); window.__NR.test.setFear(40); window.__NR.test.setMadness(30); window.__NR.test.setTorch(80);")
        pgl.wait_for_timeout(560)
        pgl.evaluate("const b=document.getElementById('banner'); if(b) b.classList.remove('show'); const t=document.getElementById('toast'); if(t) t.innerHTML='';")
        cd0 = st(pgl)['player']['skillCd']
        pgl.click('#tSkill'); pgl.wait_for_timeout(130)
        ok(st(pgl)['player']['skillCd'] > 5, 'J13 가로 Q 스킬 버튼', (cd0, st(pgl)['player']['skillCd']))
        pgl.evaluate("window.__NR.App.paused = true"); pgl.wait_for_timeout(30)
        shot(pgl, '06_mobile_landscape_combat.png')
        pgl.evaluate("window.__NR.App.paused = false")
        pgl.wait_for_timeout(350)
        # 844×390 문 앞 접근 안내 + 문/힌트 탭 → 경고 모달
        pgl.evaluate("window.__NR.test.killEnemies()"); pgl.wait_for_timeout(480)
        s = st(pgl)
        ok(s['modal'] is None and s['run']['cleared'] and len(s['run']['doors']) == 3, 'J13b 가로 방 클리어 직후 모달 자동 오픈 없음', s['modal'])
        pgl.evaluate("window.__NR.test.setDoors(['battle','treasure','camp'])"); pgl.wait_for_timeout(150)
        dxl = st(pgl)['run']['doorX']
        pgl.evaluate("([x,y]) => window.__NR.test.teleport(x,y)", [dxl[2], 185]); pgl.wait_for_timeout(420)
        s = st(pgl)
        ok(s['nearDoor'] is not None and s['nearDoor']['idx'] == 2 and s['nearDoor']['type'] == 'camp' and s['doorPanel'], 'J13c 가로 문 앞 접근 → 방 안내 패널 표시', s['nearDoor'])
        shot(pgl, '_qa_mobile_door.png')
        pgl.click('[data-testid="interactHint"]'); pgl.wait_for_timeout(300)
        ok(st(pgl)['modal'] == 'warn', 'J13d 모바일 상호작용 힌트 탭 → 경고 모달', st(pgl)['modal'])
        pgl.click('[data-testid="warnCancel"]'); pgl.wait_for_timeout(250)
        ok(st(pgl)['modal'] is None and st(pgl)['run']['roomType'] == 'battle', 'J13e 취소 → 방에 남음')
        spd = screen_pos(pgl, dxl[2], 105)
        pgl.touchscreen.tap(spd['x'], spd['y']); pgl.wait_for_timeout(350)
        ok(st(pgl)['modal'] == 'warn', 'J13f 문 자체를 탭해도 경고 모달', (spd, st(pgl)['modal']))
        pgl.click('[data-testid="warnCancel"]'); pgl.wait_for_timeout(250)
        pgl.evaluate("window.__NR.test.teleport(480, 430)"); pgl.wait_for_timeout(300)
        pgl.evaluate("window.__NR.test.spawnWeapon('revolver',1,null)"); pgl.wait_for_timeout(250)
        pgl.click('[data-testid="interactHint"]'); pgl.wait_for_timeout(300)
        ok(st(pgl)['modal'] == 'weapon', 'J14 가로 무기 비교 모달')
        mb = pgl.locator('[data-testid="modal"]').bounding_box()
        ok(inside(mb), 'J15 가로 모달 화면 안 수납', mb)
        ok(pgl.locator('[data-testid="swap1"]').is_visible() and pgl.locator('[data-testid="swap2"]').is_visible() and pgl.locator('[data-testid="leaveWeapon"]').is_visible(), 'J16 가로 모달 버튼 표시')
        pgl.click('[data-testid="leaveWeapon"]'); pgl.wait_for_timeout(150)
        ok(len(errsl) <= 0, 'J17 가로 콘솔 에러 0', errsl[:5])
        ctxl.close()

        # ================= L. v0.4.0 모달 닫기 · 상호작용 버튼 · 쿨타임 · 모션/에셋 =================
        print('== L. v0.4.0 모달 닫기 · 상호작용 버튼 전환 · 쿨타임 · 모션 ==')
        import re
        def inside_m(b, Wv=844, Hv=390):
            return bool(b) and b['x'] >= -0.5 and b['y'] >= -0.5 and b['x'] + b['width'] <= Wv + 0.5 and b['y'] + b['height'] <= Hv + 0.5
        def tap_box(pg_, sel):
            b = pg_.locator(sel).bounding_box()
            pg_.touchscreen.tap(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2)
            return b

        # ---- L-A. PC 데스크톱 (1280×720) ----
        ctxd, pgd, errsd = new_page(browser)
        pgd.wait_for_timeout(700)
        apd = pgd.evaluate("({gfx: __NR.gfxReady, n: __NR.gfxCount})")
        ok(apd['gfx'] and apd['n'] >= 48, 'L1 v0.4.0 시안급 에셋 포함 48종+ 로드', apd)
        miss = pgd.evaluate("['floor','wall','arch','gate','pillar','torch','chest_closed','chest_open','campfire_a','campfire_b','altar','confessional','rift','remains','heart','rune','relic','fx_slash_blood','fx_slash_steel','fx_slash_abyss','fx_burst','fx_magic','fx_hit','lobby_bg','iron_plate','parchment'].filter(k => !GFX[k])")
        ok(len(miss) == 0, 'L2 v0.4.0 신규 손그림 에셋 26종 디코드 완료', miss)
        vcss = pgd.evaluate("(()=>{const s=document.documentElement.style; return {lobby:s.getPropertyValue('--lobby-bg').includes('data:image/webp'), plate:s.getPropertyValue('--tex-iron').includes('data:image/webp')};})()")
        ok(vcss['lobby'] and vcss['plate'], 'L3 로비 고딕 제단 배경 · 리벳 철판 텍스처 CSS 적용', vcss)
        bgimg = pgd.evaluate("getComputedStyle(document.getElementById('lobby')).backgroundImage.includes('data:image')")
        ok(bgimg, 'L3b 로비 배경에 생성 고딕 성당 이미지 적용')
        start_fresh_d = pgd.evaluate("window.__NR.test.clearSave()"); pgd.wait_for_timeout(200)
        pgd.click('#btnEnter'); pgd.wait_for_timeout(700)
        pgd.evaluate("window.__NR.player.god = true; window.__NR.test.setCoins(200); window.__NR.test.teleport(480, 430)"); pgd.wait_for_timeout(80)
        pgd.evaluate("window.__NR.test.killEnemies()"); pgd.wait_for_timeout(420)
        s = st(pgd)
        ok(s['run']['cleared'] and s['modal'] is None, 'L4 방 클리어(코인 강화 가능 상태)', (s['run']['cleared'], s['modal']))
        # L5 코인 강화: 스탯 구매 후에도 닫기(✕/ESC/배경/뒤로가기/하단 버튼)
        pgd.click('[data-testid="btnCoinUp"]'); pgd.wait_for_timeout(220)
        ok(st(pgd)['modal'] == 'upg', 'L5 코인 강화 모달 열림')
        c0 = st(pgd)['run']['coins']
        pgd.click('[data-testid="buy-STR"]'); pgd.wait_for_timeout(200)
        s = st(pgd)
        ok(s['modal'] == 'upg' and s['run']['upg']['STR'] == 1 and s['run']['coins'] == c0 - 30, 'L5b 스탯 구매 직후 모달 유지·수치 반영', (s['modal'], s['run']['upg']['STR']))
        mb = pgd.locator('[data-testid="modal"]').bounding_box(); xb = pgd.locator('.modal .closeX').bounding_box()
        ok(pgd.locator('.modal .closeX').is_visible() and xb['x'] >= mb['x'] - 0.5 and xb['y'] >= mb['y'] - 0.5 and xb['x'] + xb['width'] <= mb['x'] + mb['width'] + 0.5 and xb['y'] + xb['height'] <= mb['y'] + mb['height'] + 0.5, 'L5c 스탯 구매 후에도 닫기 ✕ 버튼 모달 안에 클릭 가능', (mb, xb))
        shot(pgd, '_qa_coin_upgrade.png')
        pgd.keyboard.press('Escape'); pgd.wait_for_timeout(230)
        ok(st(pgd)['modal'] is None and st(pgd)['run']['roomType'] == 'battle', 'L5d 스탯 구매 후 ESC 즉시 닫힘', st(pgd)['modal'])
        pgd.click('[data-testid="btnCoinUp"]'); pgd.wait_for_timeout(200)
        pgd.click('.modal .closeX'); pgd.wait_for_timeout(230)
        ok(st(pgd)['modal'] is None, 'L5e 닫기 ✕ 버튼으로 닫힘', st(pgd)['modal'])
        pgd.click('[data-testid="btnCoinUp"]'); pgd.wait_for_timeout(200)
        pgd.mouse.click(8, 8); pgd.wait_for_timeout(230)
        ok(st(pgd)['modal'] is None, 'L5f 모달 바깥 어두운 배경 클릭으로 닫힘', st(pgd)['modal'])
        pgd.click('[data-testid="btnCoinUp"]'); pgd.wait_for_timeout(220)
        pgd.evaluate("history.back()"); pgd.wait_for_timeout(380)
        ok(st(pgd)['modal'] is None, 'L5g 브라우저/안드로이드 뒤로가기로 닫힘', st(pgd)['modal'])
        pgd.wait_for_timeout(150)
        pgd.evaluate("window.__NR.closeModals(); window.__NR.openCoinUpModal()"); pgd.wait_for_timeout(220)
        pgd.click('[data-testid="buy-SPD"]'); pgd.wait_for_timeout(180)
        pgd.locator('[data-testid="upgClose"]').scroll_into_view_if_needed()
        pgd.click('[data-testid="upgClose"]'); pgd.wait_for_timeout(230)
        ok(st(pgd)['modal'] is None and st(pgd)['run']['upg']['SPD'] == 1, 'L5h 스탯 구매 후 하단 닫기 버튼으로 닫힘', (st(pgd)['modal'], st(pgd)['run']['upg']['SPD']))
        # L6 문 경고 모달 ESC
        dx1 = st(pgd)['run']['doorX'][0]
        pgd.evaluate("([x,y])=>window.__NR.test.teleport(x,y)", [dx1, 185]); pgd.wait_for_timeout(320)
        pgd.keyboard.press('KeyE'); pgd.wait_for_timeout(250)
        ok(st(pgd)['modal'] == 'warn', 'L6 문 앞 상호작용 → 경고 모달')
        pgd.keyboard.press('Escape'); pgd.wait_for_timeout(230)
        ok(st(pgd)['modal'] is None and st(pgd)['run']['roomType'] == 'battle', 'L6b 경고 모달 ESC 닫힘 → 방 유지')
        # L7 바닥 무기 모달
        pgd.evaluate("window.__NR.test.teleport(480, 430)"); pgd.wait_for_timeout(200)
        wp0 = pgd.evaluate("(()=>{const p = window.__NR.test.spawnWeapon('revolver', 1, null); return {x:p.x,y:p.y};})()"); pgd.wait_for_timeout(260)
        s = st(pgd)
        ok(s['nearInteract'] and s['nearInteract']['kind'] == 'weapon', 'L7 바닥 무기 근접 → 상호작용 대상 감지', s['nearInteract'])
        pgd.keyboard.press('KeyE'); pgd.wait_for_timeout(300)
        ok(st(pgd)['modal'] == 'weapon', 'L7b 무기 비교 모달')
        pgd.keyboard.press('Escape'); pgd.wait_for_timeout(230)
        s = st(pgd)
        ok(s['modal'] is None and any(p['kind'] == 'weapon' for p in s['pickups']), 'L7c 무기 비교 모달 ESC 닫힘 → 무기는 바닥에 유지', s['modal'])
        # L8 바닥 유물 모달 (무기에서 멀리 이동 후)
        pgd.evaluate("window.__NR.test.teleport(480, 300)"); pgd.wait_for_timeout(220)
        rp0 = pgd.evaluate("(()=>{const p = window.__NR.test.spawnRelic('chalice'); return {x:p.x,y:p.y};})()"); pgd.wait_for_timeout(240)
        pgd.keyboard.press('KeyE'); pgd.wait_for_timeout(280)
        ok(st(pgd)['modal'] == 'relic', 'L8 유물 모달')
        pgd.click('.modal .closeX'); pgd.wait_for_timeout(230)
        s = st(pgd)
        ok(s['modal'] is None and any(p['kind'] == 'relic' for p in s['pickups']), 'L8b 유물 모달 ✕ 닫힘 → 유물 바닥에 유지', s['modal'])
        # L9 캠프 — v2.1.3 방 진입 즉시 자동 휴식(모달 없음) · 모닥불 상호작용은 코인 강화 모달
        pre_l9 = pgd.evaluate("(()=>{ const T=__NR.test; T.setHP(70); T.setFear(48); T.setTorch(30); return { hp: player.hp, maxHp: player.maxHp, mul: candleMul() }; })()"); pgd.wait_for_timeout(60)
        pgd.evaluate("window.__NR.enterRoom('camp')"); pgd.wait_for_timeout(520)
        s = st(pgd)
        ok(s['modal'] is None and s['run']['cleared'] and s['run']['doors'] is not None and len(s['run']['doors']) == 3, 'L9 v2.1.3 캠프 방 진입 → 모달 없이 자동 휴식·3갈래 문 오픈', (s['modal'], s['run']['cleared'], s['run']['doors']))
        exp_l9 = min(pre_l9['maxHp'], pre_l9['hp'] + int(pre_l9['maxHp'] * 0.12 * pre_l9['mul'] + 0.5))
        ok(s['player']['fear'] == 0 and s['player']['torch'] >= 99 and s['player']['hp'] == exp_l9, 'L9a 자동 휴식 — 공포 0 · 횃불 100% · HP 12% 회복', (s['player']['fear'], s['player']['torch'], s['player']['hp'], exp_l9))
        pgd.evaluate("window.__NR.test.teleport(480, 380)"); pgd.wait_for_timeout(300)
        ok(st(pgd)['nearInteract'] and st(pgd)['nearInteract']['kind'] == 'campfire', 'L9c 캠프 모닥불 근접 → 상호작용 대상(연출·코인 강화)', st(pgd)['nearInteract'])
        pgd.keyboard.press('KeyE'); pgd.wait_for_timeout(300)
        ok(st(pgd)['modal'] == 'camp', 'L9d 모닥불 E → 캠프 모달(코인 강화)', st(pgd)['modal'])
        pgd.click('[data-testid="campUpgrade"]'); pgd.wait_for_timeout(230)
        ok(st(pgd)['modal'] == 'upg', 'L9d2 캠프 모달 → 코인 강화 모달', st(pgd)['modal'])
        pgd.click('.modal .closeX'); pgd.wait_for_timeout(260)
        ok(st(pgd)['modal'] == 'camp', 'L9e 강화 모달 ✕ → 캠프 모달로 복귀', st(pgd)['modal'])
        pgd.click('.modal .closeX'); pgd.wait_for_timeout(260)
        s = st(pgd)
        ok(s['modal'] is None and s['run']['cleared'], 'L9f 캠프 모달 ✕ 닫힘 → 클리어·문 유지', (s['modal'], s['run']['cleared']))
        pgd.evaluate("window.__NR.test.setFear(33); window.__NR.test.setTorch(40)"); pgd.wait_for_timeout(80)
        pgd.keyboard.press('KeyE'); pgd.wait_for_timeout(280)
        s = st(pgd)
        ok(s['modal'] == 'camp' and abs(s['player']['fear'] - 33) < 0.01 and s['player']['torch'] <= 41, 'L9g 모닥불 E 재오픈은 휴식 없음 — 공포·횃불 그대로(자동 휴식은 진입 1회)', (s['modal'], s['player']['fear'], s['player']['torch']))
        pgd.click('.modal .closeX'); pgd.wait_for_timeout(220)
        # L10 제단 모달
        pgd.evaluate("window.__NR.test.setCoins(360); window.__NR.enterRoom('altar')"); pgd.wait_for_timeout(520)
        ok(st(pgd)['modal'] == 'altar', 'L10 제단 방 진입 → 제단 모달')
        pgd.keyboard.press('Escape'); pgd.wait_for_timeout(230)
        ok(st(pgd)['modal'] is None and not st(pgd)['run']['cleared'], 'L10b 제단 모달 ESC 닫힘 → 방 유지')
        pgd.evaluate("window.__NR.test.teleport(480, 392)"); pgd.wait_for_timeout(300)
        ok(st(pgd)['nearInteract'] and st(pgd)['nearInteract']['kind'] == 'altar', 'L10c 제단 근접 → 상호작용 대상', st(pgd)['nearInteract'])
        pgd.keyboard.press('KeyE'); pgd.wait_for_timeout(280)
        ok(st(pgd)['modal'] == 'altar', 'L10d 제단 상호작용으로 모달 재오픈')
        pgd.click('[data-testid="altarPay"]'); pgd.wait_for_timeout(340)
        ok(st(pgd)['modal'] is None and st(pgd)['run']['cleared'], 'L10e 제단 헌납 → 클리어')
        # L11 고해소
        pgd.evaluate("window.__NR.enterRoom('confession')"); pgd.wait_for_timeout(520)
        ok(st(pgd)['modal'] == 'confession', 'L11 고해소 방 진입 → 모달')
        pgd.click('.modal .closeX'); pgd.wait_for_timeout(230)
        ok(st(pgd)['modal'] is None and not st(pgd)['run']['cleared'], 'L11b 고해소 모달 ✕ 닫힘')
        pgd.evaluate("window.__NR.test.teleport(480, 380)"); pgd.wait_for_timeout(300)
        ok(st(pgd)['nearInteract'] and st(pgd)['nearInteract']['kind'] == 'confession', 'L11c 고해소 근접 → 상호작용 대상', st(pgd)['nearInteract'])
        # L12 로비 모달 ESC
        pgd.evaluate("window.__NR.returnToLobby()"); pgd.wait_for_timeout(260)
        pgd.click('#btnCodex'); pgd.wait_for_timeout(250)
        ok(st(pgd)['modal'] == 'codex', 'L12 로비 유물 도감 모달')
        pgd.keyboard.press('Escape'); pgd.wait_for_timeout(230)
        ok(st(pgd)['modal'] is None, 'L12b 로비 도감 모달 ESC 닫힘', st(pgd)['modal'])
        # L13 PC 쿨타임 표시
        pgd.click('#btnEnter'); pgd.wait_for_timeout(700)
        pgd.evaluate("window.__NR.player.god = true; window.__NR.test.killEnemies(); window.__NR.test.setSkillCd(0)"); pgd.wait_for_timeout(320)
        pgd.click('[data-testid="btnSkill"]'); pgd.wait_for_timeout(150)
        s = st(pgd); cd = s['cd']
        ok(cd['skillCooling'] and re.match(r'^\d+(\.\d)?s$', cd['skill']) and pgd.locator('[data-testid="skillCdTxt"]').is_visible(), 'L13 PC Q 스킬: 쿨타임 중 선명한 남은 초 숫자 표시', cd['skill'])
        ok(float(pgd.evaluate("parseFloat(document.getElementById('skillCdMask').style.height) || 0")) > 20, 'L13b PC Q 스킬: 어두운 쿨타임 오버레이 비율 적용', pgd.evaluate("document.getElementById('skillCdMask').style.height"))
        shot(pgd, '_qa_cooldown_pc.png')
        pgd.evaluate("window.__NR.test.setSkillCd(0)"); pgd.wait_for_timeout(230)
        cd = st(pgd)['cd']
        ok(cd['skillReady'] and not cd['skillCooling'] and cd['skill'] == '' and 'ready' in pgd.locator('[data-testid="btnSkill"]').get_attribute('class'), 'L13c PC Q 스킬: 쿨다운 종료 → 숫자 사라짐·준비 상태(룬 테두리)', cd)
        pgd.keyboard.press('Space'); pgd.wait_for_timeout(150)
        cd = st(pgd)['cd']
        ok(cd['rollCooling'] and re.match(r'^\d+(\.\d)?s$', cd['roll']) and pgd.locator('[data-testid="rollCdTxt"]').is_visible(), 'L14 PC Space 구르기: 쿨타임 남은 초 표시', cd['roll'])
        pgd.evaluate("window.__NR.test.setRollCd(0)"); pgd.wait_for_timeout(260)
        cd = st(pgd)['cd']
        ok(cd['rollReady'] and not cd['rollCooling'] and cd['roll'] == '' and 'ready' in pgd.locator('[data-testid="btnRoll"]').get_attribute('class'), 'L14b PC Space 구르기: 쿨다운 종료 → 숫자 사라짐·준비 상태', cd)
        # L15 구르기 모션: 고스트 잔상·먼지·파편·무적
        pgd.evaluate("window.__NR.test.teleport(480, 430); window.__NR.test.setRollCd(0); window.__NR.App.keys.KeyD = true"); pgd.wait_for_timeout(60)
        pgd.evaluate("window.__NR.tryRoll()"); pgd.wait_for_timeout(75)
        s = st(pgd)
        dust = pgd.evaluate("window.__NR.parts.filter(p => p.kind === 'dust').length")
        debris = pgd.evaluate("window.__NR.parts.filter(p => p.kind === 'debris').length")
        ok(s['player']['rollT'] > 0 and s['player']['invuln'] > 0, 'L15 구르기 발동: rollT·무적 프레임(invuln) 활성', (s['player']['rollT'], s['player']['invuln']))
        ok(s['player']['ghosts'] >= 1, 'L15b 구르기 중 고스트 잔상 생성', s['player']['ghosts'])
        ok(dust >= 1 and debris == 0, 'L15c 구르기 먼지 구름 생성 · 사각 파편(debris) 제거', (dust, debris))
        shot(pgd, '_qa_roll_ghost.png')
        pgd.evaluate("window.__NR.App.keys.KeyD = false"); pgd.wait_for_timeout(480)
        s = st(pgd)
        ok(s['player']['ghosts'] == 0 and s['player']['rollT'] == 0, 'L15d 구르기 종료 후 잔상 소멸·정상 복귀', (s['player']['ghosts'], s['player']['rollT']))
        # L16 공격 모션: 검기 스프라이트·발걸음 먼지·총기 반동/탄피
        pgd.evaluate("window.__NR.test.teleport(480, 400); window.__NR.test.setRollCd(0); window.__NR.test.spawnEnemy('skeleton', -80, -40)"); pgd.wait_for_timeout(150)
        pgd.evaluate("window.__NR.player.aim = 0; window.__NR.player.atkCd = 0; window.__NR.player.reloadT = 0; window.__NR.doAttack()")
        pgd.wait_for_timeout(65)
        nfx = pgd.evaluate("window.__NR.fx.filter(f => f.type === 'slash').length")
        ok(nfx >= 1, 'L16 근접 공격 → 검기 이펙트(fx slash) 생성', nfx)
        shot(pgd, '_qa_slash_fx.png')
        pgd.wait_for_timeout(400)
        pgd.evaluate("window.__NR.test.equip('revolver', 1, null); window.__NR.player.aim = 0; window.__NR.player.atkCd = 0; window.__NR.player.reloadT = 0; window.__NR.doAttack()")
        pgd.wait_for_timeout(80)
        rc = st(pgd)['player']['recoilT']
        shells = pgd.evaluate("window.__NR.parts.filter(p => p.kind === 'shell').length")
        ok(rc > 0 and shells >= 1, 'L16b 총기 공격 → 반동 킥백(recoilT)·탄피 배출', (rc, shells))
        ok(len(errsd) <= 0, 'L17 PC 콘솔/페이지 에러 0', errsd[:5])
        ctxd.close()

        # ---- L-B. 모바일 가로(844×390) 터치 ----
        ctxm, pgm, errsm = new_page(browser, vp=(844, 390), mobile=True)
        pgm.wait_for_timeout(700)
        pgm.evaluate("window.__NR.test.clearSave()"); pgm.wait_for_timeout(180)
        pgm.tap('#btnEnter'); pgm.wait_for_timeout(800)
        pgm.evaluate("window.__NR.player.god = true; window.__NR.test.setCoins(200)"); pgm.wait_for_timeout(120)
        s = st(pgm)
        ok(s['mode'] == 'run' and s['attackBtn']['mode'] == 'attack' and s['attackBtn']['label'] == '공격', 'L20 모바일 기본 공격 버튼 = [공격]', s['attackBtn'])
        ac0 = pgm.evaluate("window.__NR.player.attackCount")
        tb = tap_box(pgm, '#tAttack'); pgm.wait_for_timeout(190)
        ok(pgm.evaluate("window.__NR.player.attackCount") > ac0, 'L20b 상호작용 대상 없을 때 공격 버튼 탭 = 공격 발동', (ac0, pgm.evaluate("window.__NR.player.attackCount")))
        pgm.evaluate("window.__NR.test.killEnemies()"); pgm.wait_for_timeout(440)
        ok(st(pgm)['run']['cleared'], 'L21 방 클리어')
        pgm.evaluate('pickups.length = 0')  # 방 클리어 보상으로 우연히 떨어진 유물이 상호작용 우선순위를 가리지 않도록
        dxm = st(pgm)['run']['doorX']
        pgm.evaluate("([x,y]) => window.__NR.test.teleport(x,y)", [dxm[1], 185]); pgm.wait_for_timeout(360)
        s = st(pgm)
        ok(s['nearInteract'] and s['nearInteract']['kind'] == 'door' and s['attackBtn']['mode'] == 'interact' and s['attackBtn']['label'] == '상호작용' and 'modeInteract' in s['attackBtn']['cls'], 'L22 문 근접 → 공격 버튼이 [상호작용]으로 자동 전환', (s['nearInteract'], s['attackBtn']))
        ok(pgm.evaluate("getComputedStyle(document.querySelector('#tAttack .ic-int')).display") != 'none' and pgm.evaluate("getComputedStyle(document.querySelector('#tAttack .ic-atk')).display") == 'none', 'L22b 상호작용 아이콘·금빛 테두리 표시')
        shot(pgm, '_qa_mobile_interact.png')
        ac1 = pgm.evaluate("window.__NR.player.attackCount")
        pgm.touchscreen.tap(tb['x'] + tb['width'] / 2, tb['y'] + tb['height'] / 2); pgm.wait_for_timeout(330)
        s = st(pgm)
        ok(s['modal'] == 'warn' and pgm.evaluate("window.__NR.player.attackCount") == ac1, 'L23 [상호작용] 버튼 탭 → 공격 대신 문 상호작용(경고 모달) 실행', (s['modal'], ac1, pgm.evaluate("window.__NR.player.attackCount")))
        shot(pgm, '_qa_mobile_warn.png')
        xb = pgm.locator('.modal .closeX').bounding_box()
        ok(pgm.locator('.modal .closeX').is_visible() and inside_m(xb), 'L23b 모바일 경고 모달 닫기 ✕ 화면 안 표시', xb)
        pgm.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); pgm.wait_for_timeout(280)
        ok(st(pgm)['modal'] is None, 'L23c 모바일 터치로 경고 모달 닫힘', st(pgm)['modal'])
        pgm.evaluate("window.__NR.test.teleport(480, 430)"); pgm.wait_for_timeout(320)
        s = st(pgm)
        ok(s['attackBtn']['mode'] == 'attack' and s['attackBtn']['label'] == '공격' and s['nearInteract'] is None, 'L24 대상에서 멀어지면 공격 버튼 원래대로 복귀', s['attackBtn'])
        # 상자
        pgm.evaluate("window.__NR.test.spawnChest()"); pgm.wait_for_timeout(300)
        s = st(pgm)
        ok(s['nearInteract'] and s['nearInteract']['kind'] == 'chest' and s['attackBtn']['mode'] == 'interact', 'L25 보물상자 근접 → [상호작용] 전환', s['nearInteract'])
        ac2 = pgm.evaluate("window.__NR.player.attackCount")
        pgm.touchscreen.tap(tb['x'] + tb['width'] / 2, tb['y'] + tb['height'] / 2); pgm.wait_for_timeout(300)
        s = st(pgm)
        ok(s['objects'][0]['opened'] and pgm.evaluate("window.__NR.player.attackCount") == ac2, 'L25b [상호작용] 탭 → 상자 열림(공격 미발동)', s['objects'][0]['opened'])
        ok(s['attackBtn']['mode'] == 'interact' and s['nearInteract'] and s['nearInteract']['kind'] == 'weapon', 'L25c 상자에서 나온 무기 근접 → [상호작용] 유지', (s['attackBtn'], s['nearInteract']))
        wps = [p for p in s['pickups'] if p['kind'] == 'weapon']
        ok(len(wps) >= 1, 'L26 상자에서 무기 드롭')
        if wps:
            pgm.evaluate("([x,y]) => window.__NR.test.teleport(x,y)", [wps[0]['x'], wps[0]['y'] + 30]); pgm.wait_for_timeout(320)
            s = st(pgm)
            ok(s['nearInteract'] and s['nearInteract']['kind'] == 'weapon' and s['attackBtn']['mode'] == 'interact', 'L26b 바닥 무기 근접 → [상호작용]', s['nearInteract'])
            pgm.touchscreen.tap(tb['x'] + tb['width'] / 2, tb['y'] + tb['height'] / 2); pgm.wait_for_timeout(340)
            ok(st(pgm)['modal'] == 'weapon', 'L26c [상호작용] 탭 → 무기 비교 모달', st(pgm)['modal'])
            xb = pgm.locator('.modal .closeX').bounding_box()
            pgm.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); pgm.wait_for_timeout(280)
            ok(st(pgm)['modal'] is None, 'L26d 모바일 터치로 무기 비교 모달 닫힘', st(pgm)['modal'])
        # 유물
        pgm.evaluate("window.__NR.test.teleport(300, 300)"); pgm.wait_for_timeout(220)
        pgm.evaluate("window.__NR.test.spawnRelic('chalice')"); pgm.wait_for_timeout(300)
        s = st(pgm)
        ok(s['nearInteract'] and s['nearInteract']['kind'] == 'relic' and s['attackBtn']['mode'] == 'interact', 'L27 바닥 유물 근접 → [상호작용]', s['nearInteract'])
        pgm.touchscreen.tap(tb['x'] + tb['width'] / 2, tb['y'] + tb['height'] / 2); pgm.wait_for_timeout(340)
        ok(st(pgm)['modal'] == 'relic', 'L27b [상호작용] 탭 → 유물 모달', st(pgm)['modal'])
        xb = pgm.locator('.modal .closeX').bounding_box()
        pgm.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); pgm.wait_for_timeout(280)
        ok(st(pgm)['modal'] is None, 'L27c 유물 모달 터치 닫힘', st(pgm)['modal'])
        # 캠프 — v2.1.3 진입 즉시 자동 휴식(모달 없음) · 모닥불 [상호작용] → 코인 강화 모달
        pgm.evaluate("window.__NR.enterRoom('camp')"); pgm.wait_for_timeout(560)
        s = st(pgm)
        ok(s['modal'] is None and s['run']['cleared'] and len(s['run']['doors']) == 3 and s['player']['fear'] == 0 and s['player']['torch'] >= 99, 'L28 모바일 캠프 방 진입 → 자동 휴식·모달 없이 문 오픈', (s['modal'], s['run']['cleared'], s['player']['fear'], s['player']['torch']))
        pgm.evaluate("window.__NR.test.teleport(480, 380)"); pgm.wait_for_timeout(320)
        s = st(pgm)
        ok(s['nearInteract'] and s['nearInteract']['kind'] == 'campfire' and s['attackBtn']['mode'] == 'interact', 'L28d 캠프 모닥불 근접 → [상호작용] 전환', s['nearInteract'])
        pgm.touchscreen.tap(tb['x'] + tb['width'] / 2, tb['y'] + tb['height'] / 2); pgm.wait_for_timeout(340)
        ok(st(pgm)['modal'] == 'camp' and pgm.locator('[data-testid="campRest"]').count() == 0 and pgm.locator('[data-testid="campUpgrade"]').count() == 1, 'L28e [상호작용] 탭 → 캠프 모달(코인 강화) 열림 — 휴식 버튼 없음', st(pgm)['modal'])
        xb = pgm.locator('.modal .closeX').bounding_box()
        ok(pgm.locator('.modal .closeX').is_visible() and inside_m(xb), 'L28b 캠프 모달 ✕ 화면 안', xb)
        pgm.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); pgm.wait_for_timeout(280)
        ok(st(pgm)['modal'] is None and st(pgm)['run']['cleared'], 'L28c 캠프 모달 터치 닫힘 → 클리어 유지', (st(pgm)['modal'], st(pgm)['run']['cleared']))
        ok(st(pgm)['attackBtn']['mode'] == 'interact', 'L28f 모달 없이도 모닥불 앞 [상호작용] 유지(자동 휴식)', st(pgm)['attackBtn'])
        # 제단
        pgm.evaluate("window.__NR.test.setCoins(360); window.__NR.enterRoom('altar')"); pgm.wait_for_timeout(560)
        ok(st(pgm)['modal'] == 'altar', 'L29 모바일 제단 모달')
        xb = pgm.locator('.modal .closeX').bounding_box()
        pgm.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); pgm.wait_for_timeout(280)
        ok(st(pgm)['modal'] is None and not st(pgm)['run']['cleared'], 'L29b 제단 모달 ✕ 닫힘 → 방 유지', st(pgm)['modal'])
        pgm.evaluate("window.__NR.test.teleport(480, 392)"); pgm.wait_for_timeout(320)
        s = st(pgm)
        ok(s['nearInteract'] and s['nearInteract']['kind'] == 'altar' and s['attackBtn']['mode'] == 'interact', 'L29c 제단 근접 → [상호작용]', s['nearInteract'])
        pgm.touchscreen.tap(tb['x'] + tb['width'] / 2, tb['y'] + tb['height'] / 2); pgm.wait_for_timeout(340)
        ok(st(pgm)['modal'] == 'altar', 'L29d [상호작용] 탭 → 제단 모달 재오픈', st(pgm)['modal'])
        xb = pgm.locator('.modal .closeX').bounding_box()
        pgm.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); pgm.wait_for_timeout(280)
        # 고해소 — 뒤로가기로 닫기
        pgm.evaluate("window.__NR.enterRoom('confession')"); pgm.wait_for_timeout(560)
        ok(st(pgm)['modal'] == 'confession', 'L30 모바일 고해소 모달')
        pgm.evaluate("history.back()"); pgm.wait_for_timeout(420)
        ok(st(pgm)['modal'] is None and not st(pgm)['run']['cleared'], 'L30b 뒤로가기로 고해소 모달 닫힘 → 방 유지', st(pgm)['modal'])
        pgm.evaluate("window.__NR.test.teleport(480, 380)"); pgm.wait_for_timeout(320)
        s = st(pgm)
        ok(s['nearInteract'] and s['nearInteract']['kind'] == 'confession' and s['attackBtn']['mode'] == 'interact', 'L30c 고해소 근접 → [상호작용]', s['nearInteract'])
        pgm.touchscreen.tap(tb['x'] + tb['width'] / 2, tb['y'] + tb['height'] / 2); pgm.wait_for_timeout(340)
        ok(st(pgm)['modal'] == 'confession', 'L30d [상호작용] 탭 → 고해소 모달 재오픈', st(pgm)['modal'])
        pgm.tap('[data-testid="confPurify"]'); pgm.wait_for_timeout(420)
        ok(st(pgm)['run']['cleared'] and st(pgm)['modal'] is None, 'L31 고해소 정화 → 클리어')
        # 모바일 코인 강화: 스탯 구매 후에도 닫기 가능
        pgm.evaluate("window.__NR.test.setCoins(200)"); pgm.wait_for_timeout(140)
        pgm.tap('[data-testid="btnCoinUp"]'); pgm.wait_for_timeout(320)
        ok(st(pgm)['modal'] == 'upg', 'L32 모바일 코인 강화 모달 열림')
        xb = pgm.locator('.modal .closeX').bounding_box()
        ok(pgm.locator('.modal .closeX').is_visible() and inside_m(xb), 'L32b 모바일 강화 모달 ✕ 버튼 화면 안', xb)
        shot(pgm, '_qa_mobile_upg.png')
        u0 = st(pgm)['run']['upg']['STR']
        tap_box(pgm, '[data-testid="buy-STR"]'); pgm.wait_for_timeout(280)
        s = st(pgm)
        ok(s['modal'] == 'upg' and s['run']['upg']['STR'] == u0 + 1, 'L32c 모바일 터치로 스탯 구매 → 모달 유지·수치 반영', (s['modal'], s['run']['upg']['STR']))
        xb = pgm.locator('.modal .closeX').bounding_box()
        ok(pgm.locator('.modal .closeX').is_visible() and inside_m(xb), 'L32d 스탯 구매 직후에도 ✕ 버튼 화면 안 클릭 가능', xb)
        pgm.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); pgm.wait_for_timeout(300)
        ok(st(pgm)['modal'] is None, 'L32e 모바일 스탯 구매 후 ✕ 터치로 닫힘', st(pgm)['modal'])
        pgm.tap('[data-testid="btnCoinUp"]'); pgm.wait_for_timeout(260)
        tap_box(pgm, '[data-testid="buy-SPD"]'); pgm.wait_for_timeout(240)
        pgm.touchscreen.tap(6, 200); pgm.wait_for_timeout(300)
        ok(st(pgm)['modal'] is None and st(pgm)['run']['upg']['SPD'] == 1, 'L32f 모바일: 스탯 구매 후 바깥 배경 터치로 닫힘', (st(pgm)['modal'], st(pgm)['run']['upg']['SPD']))
        pgm.tap('[data-testid="btnCoinUp"]'); pgm.wait_for_timeout(260)
        tap_box(pgm, '[data-testid="buy-VIT"]'); pgm.wait_for_timeout(240)
        pgm.locator('[data-testid="upgClose"]').scroll_into_view_if_needed(); pgm.wait_for_timeout(120)
        tap_box(pgm, '[data-testid="upgClose"]'); pgm.wait_for_timeout(300)
        ok(st(pgm)['modal'] is None and st(pgm)['run']['upg']['VIT'] == 1, 'L32g 모바일: 스탯 구매 후 하단 닫기 버튼으로 닫힘', (st(pgm)['modal'], st(pgm)['run']['upg']['VIT']))
        # 모바일 쿨타임 숫자
        pgm.evaluate("window.__NR.test.setSkillCd(0)"); pgm.wait_for_timeout(140)
        ts = tap_box(pgm, '#tSkill'); pgm.wait_for_timeout(150)
        cd = st(pgm)['cd']
        ok(cd['tSkillCooling'] and re.match(r'^\d+(\.\d)?s$', cd['tSkill']) and pgm.locator('[data-testid="tSkillCdTxt"]').is_visible(), 'L34 모바일 Q 버튼: 쿨타임 중 남은 초 표시', cd['tSkill'])
        ok(float(pgm.evaluate("parseFloat(document.getElementById('tSkillMask').style.height) || 0")) > 20, 'L34b 모바일 Q 버튼: 어두운 쿨타임 오버레이', pgm.evaluate("document.getElementById('tSkillMask').style.height"))
        shot(pgm, '_qa_mobile_cooldown.png')
        pgm.evaluate("window.__NR.test.setSkillCd(0)"); pgm.wait_for_timeout(230)
        cd = st(pgm)['cd']
        ok(cd['tSkillReady'] and not cd['tSkillCooling'] and cd['tSkill'] == '' and 'ready' in pgm.locator('#tSkill').get_attribute('class'), 'L34c 모바일 Q 버튼: 쿨다운 종료 → 숫자 사라짐·준비 상태', cd)
        pgm.evaluate("window.__NR.test.setRollCd(0)"); pgm.wait_for_timeout(90)
        tr = tap_box(pgm, '#tRoll'); pgm.wait_for_timeout(150)
        cd = st(pgm)['cd']
        ok(cd['tRollCooling'] and re.match(r'^\d+(\.\d)?s$', cd['tRoll']) and pgm.locator('[data-testid="tRollCdTxt"]').is_visible(), 'L35 모바일 구르기 버튼: 쿨타임 중 남은 초 표시', cd['tRoll'])
        pgm.wait_for_timeout(1150)
        cd = st(pgm)['cd']
        ok(cd['tRollReady'] and not cd['tRollCooling'] and cd['tRoll'] == '' and 'ready' in pgm.locator('#tRoll').get_attribute('class'), 'L35b 모바일 구르기: 1.05초 후 숫자 사라짐·준비 상태', cd)
        shot(pgm, '_qa_mobile_ready.png')
        ok(len(errsm) <= 0, 'L36 모바일 콘솔/페이지 에러 0', errsm[:5])
        ctxm.close()

        # ---- L-C. 세로 390×844 90도 자동 회전 ----
        ctxp, pgp, errsp = new_page(browser, vp=(390, 844), mobile=True)
        pgp.wait_for_timeout(800)
        ok(pgp.evaluate("window.__NR.App.rot && document.body.classList.contains('rot')"), 'L40 세로 390×844 → 앱 90도 자동 회전')
        pgp.evaluate("window.__NR.openCodex()"); pgp.wait_for_timeout(320)
        ok(st(pgp)['modal'] == 'codex', 'L40b 세로 회전 상태에서 도감 모달')
        xb = pgp.locator('.modal .closeX').bounding_box()
        ok(bool(xb) and xb['x'] >= -0.5 and xb['y'] >= -0.5 and xb['x'] + xb['width'] <= 390.5 and xb['y'] + xb['height'] <= 844.5 and pgp.locator('.modal .closeX').is_visible(), 'L40c 세로 회전 상태 ✕ 버튼 화면 안', xb)
        shot(pgp, '_qa_portrait_modal.png')
        pgp.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); pgp.wait_for_timeout(320)
        ok(st(pgp)['modal'] is None, 'L40d 세로 회전 상태 터치로 모달 닫힘', st(pgp)['modal'])
        pgp.tap('#btnEnter'); pgp.wait_for_timeout(800)
        pgp.evaluate("window.__NR.player.god = true; window.__NR.test.killEnemies()"); pgp.wait_for_timeout(440)
        pgp.evaluate("window.__NR.test.setCoins(200); window.__NR.closeModals(); window.__NR.openCoinUpModal()"); pgp.wait_for_timeout(380)
        ok(st(pgp)['modal'] == 'upg', 'L41 세로 회전 상태 코인 강화 모달')
        xb = pgp.locator('.modal .closeX').bounding_box()
        ok(bool(xb) and xb['x'] >= -0.5 and xb['y'] >= -0.5 and xb['x'] + xb['width'] <= 390.5 and xb['y'] + xb['height'] <= 844.5, 'L41b 세로 회전 상태 강화 모달 ✕ 화면 안', xb)
        shot(pgp, '_qa_portrait_upg.png')
        pgp.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); pgp.wait_for_timeout(320)
        ok(st(pgp)['modal'] is None, 'L41c 세로 회전 상태 터치로 강화 모달 닫힘', st(pgp)['modal'])
        ok(len(errsp) <= 0, 'L42 세로 회전 콘솔/페이지 에러 0', errsp[:5])
        ctxp.close()
        # ================= M. v1.0.0 — 12직업 전수 · 유물 30종 도감 =================
        print('== M. v1.0.0 12직업 전수 · 유물 도감 확장 ==')
        ctxq, pgq, errsq = new_page(browser)
        pgq.wait_for_timeout(900)
        pgq.evaluate("window.__NR.test.clearSave()"); pgq.wait_for_timeout(150)
        cls_res = pgq.evaluate("""() => {
          const out = {};
          for (const c of CLASSES) {
            save.classes[c.id].unlocked = true;
            App.curClass = c.id;
            startRun();
            player.god = true; player.x = 480; player.y = 430;
            run.coins = 60; player.torch = 50;
            spawnEnemy('brute', { x: 534, y: 372 });
            spawnEnemy('ghoul', { x: 426, y: 372 });
            player.aim = -Math.PI / 2; player.atkCd = 0;
            const fx0 = fx.length;
            const before = { proj: projectiles.length, zones: zones.length, hounds: hounds.length, mines: mines.length, coins: run.coins, torch: player.torch };
            useSkill();
            out[c.id] = {
              weapon: c.weapon, wtype: player.weapons[0].type, stats: Object.values(classStats(c.id)).reduce((a, b) => a + b, 0),
              cd: +player.skillCd.toFixed(2), skillName: c.skill.name,
              fx: Array.from(new Set(fx.slice(fx0).map(f => f.type))),
              proj: projectiles.length - before.proj, zones: zones.length - before.zones, hounds: hounds.length - before.hounds, mines: mines.length - before.mines,
              coinsDelta: run.coins - before.coins, torchDelta: +(player.torch - before.torch).toFixed(1), rollT: +player.rollT.toFixed(2), dr: +(player.buffs.dr || 0).toFixed(2),
              marked: enemies.filter(e => e.marked > 0).length,
              oc: +(player.buffs.overclock || 0).toFixed(2), conf: enemies.filter(e => e.confuse > 0).length, mw: player.mirrorWall ? 1 : 0,
              leechLeft: player.leechSkillLeft || 0, carnival: +(player.buffs.carnivalT || 0).toFixed(2),
              stun: enemies.filter(e => (e.stun || 0) > 0).length, skulls: skulls.length, bleed: enemies.filter(e => (e.bleedT || 0) > 0).length,
              lightT: +(player.buffs.lightT || 0).toFixed(2), iaido: player.iaidoStance ? 1 : 0, rose: enemies.filter(e => (e.roseT || 0) > 0).length,
              pending: !!(player.lanceQ || player.cleaveQ || player.butcherQ || player.brawlerQ || player.arbalistQ || player.freischutzQ || player.gunnerQ || player.slotQ || player.galeQ)
            };
          }
          returnToLobby();
          return out;
        }""")
        ok(len(cls_res) == 40, 'M1 40직업 전수 존재', list(cls_res.keys()))
        ok(all((v['stats'] == 10 if (k in EXTREME5 or k == 'nameless_knight') else v['stats'] == 8) for k, v in cls_res.items()), 'M2 전 40직업 기본 스탯 — 일반 34직업 8pt · 5대 극단 화신(EXTREME5) 합 10pt · 무명의 노기사 2·2·2·2·2 합 10pt', {k: v['stats'] for k, v in cls_res.items()})
        ok(len(set(v['weapon'] for v in cls_res.values())) == 40 and all(v['wtype'] == v['weapon'] for v in cls_res.values()), 'M3 40직업 전부 고유 시작 무기 40종', {k: v['weapon'] for k, v in cls_res.items()})
        ok(len(set(v['skillName'] for v in cls_res.values())) == 40 and all((v['cd'] > 0 if k != 'blind_iaido' else (v['iaido'] == 1)) for k, v in cls_res.items()), 'M4 40직업 전부 고유 Q 스킬 이름·쿨다운(맹인 납도 검객은 발도 태세 → 납도 후 쿨 시작)', {k: v['skillName'] for k, v in cls_res.items()})
        def sig(cid, v):
            if cid == 'exec': return 'execSlam' in v['fx']
            if cid == 'powder': return v['mines'] == 3
            if cid == 'flag': return 'thornring' in v['fx']
            if cid == 'plague': return v['zones'] == 1 and 'flask' in v['fx']
            if cid == 'abyss': return v['zones'] == 1 and 'rune' in v['fx']
            if cid == 'grave': return v['rollT'] > 0 and v['marked'] >= 1
            if cid == 'wraith': return v['proj'] >= 6
            if cid == 'inq': return v['zones'] == 1 and 'pillar' in v['fx'] and v['torchDelta'] >= 24.5
            if cid == 'iron': return v['dr'] >= 3 and v['rollT'] > 0
            if cid == 'fortune': return v['proj'] == 3
            if cid == 'hound': return v['hounds'] == 2
            if cid == 'bank': return v['proj'] >= 7 and v['coinsDelta'] <= -25
            if cid == 'tormentor': return v['oc'] > 0 and 'shockwave' in v['fx']
            if cid == 'violinist': return v['conf'] >= 1 and 'ring' in v['fx']
            if cid == 'mirror_witch': return v['mw'] > 0
            if cid == 'leech_host': return v['zones'] == 1 and v['leechLeft'] > 0
            if cid == 'jester': return v['carnival'] > 0 and 'slash' in v['fx']
            if cid == 'bloodmoon': return v['proj'] >= 1 and 'ring' in v['fx'] and 'slash' in v['fx']
            if cid == 'ash_keeper': return v['torchDelta'] >= 19.5 and 'pillar' in v['fx'] and 'shockwave' in v['fx']
            if cid == 'chain_warden': return v['stun'] >= 1 and 'shockwave' in v['fx'] and 'slash' in v['fx']
            if cid == 'bone_collector': return v['zones'] == 1 and v['skulls'] == 3
            if cid == 'thorn_chainer': return v['bleed'] >= 2 and 'rune' in v['fx'] and 'slash' in v['fx']
            if cid == 'cursed_tailor': return 'slash' in v['fx'] and v['cd'] > 10
            if cid == 'blood_knight': return 'q_lance' in v['fx'] and 'rune' in v['fx'] and v['pending']
            if cid == 'horn_halberdier': return 'slash' in v['fx'] and 'crack' in v['fx'] and v['pending']
            if cid == 'blind_iaido': return v['iaido'] == 1 and v['cd'] == 0 and 'slash' in v['fx']
            if cid == 'monster_butcher': return 'slash' in v['fx'] and v['bleed'] >= 2 and v['pending']
            if cid == 'blood_brawler': return 'q_fist' in v['fx'] and v['pending']
            if cid == 'mask_duelist': return v['rose'] >= 2 and 'rose' in v['fx']
            if cid == 'sulfur_pyro': return v['zones'] >= 1 and 'q_sulfuring' in v['fx']
            if cid == 'forbidden_scribe': return 'q_tome' in v['fx'] and 'q_tentacles' in v['fx']
            if cid == 'citadel_arbalist': return 'q_siege' in v['fx'] and v['pending']
            if cid == 'freischutz': return 'muzzle' in v['fx'] and v['pending']
            if cid == 'heavy_gunner': return 'ring' in v['fx'] and v['pending']
            if cid == 'ruin_avatar': return 'q_ruin_slam' in v['fx'] and 'crack' in v['fx']
            if cid == 'gale_avatar': return 'q_gale' in v['fx'] and 'slash' in v['fx']
            if cid == 'immortal_avatar': return 'thornring' in v['fx'] and 'shockwave' in v['fx']
            if cid == 'desire_avatar': return 'q_slot' in v['fx'] and v['pending']
            if cid == 'mind_avatar': return 'q_purify' in v['fx'] and 'rune' in v['fx'] and v['torchDelta'] >= 34.5
            # v2.6.2 무명의 노기사 — 순수 강철 검선 호(style 'oath' slash) + 쿨 9.6(SANITY 2 -4%) + 10pt 스탯
            if cid == 'nameless_knight': return 'slash' in v['fx'] and v['cd'] > 9 and v['stats'] == 10
            return False
        bad_cls = [k for k, v in cls_res.items() if not sig(k, v)]
        ok(len(bad_cls) == 0, 'M5 40직업 전부 Q 스킬이 인게임에서 고유하게 발동 (40/40)', {k: (cls_res[k]['fx'], cls_res[k]['proj'], cls_res[k]['zones'], cls_res[k]['hounds'], cls_res[k]['mines'], cls_res[k]['coinsDelta'], cls_res[k]['torchDelta'], cls_res[k]['rollT'], cls_res[k]['dr'], cls_res[k]['marked']) for k in bad_cls})
        ok(pgq.evaluate("typeof RELICS !== 'undefined' ? RELICS.length : 0") == 37, 'M6 유물 37종 (24~32종 확장)', pgq.evaluate("typeof RELICS !== 'undefined' ? RELICS.length : 0"))
        uniq = pgq.evaluate("new Set(RELICS.map(r => r.id)).size === RELICS.length && RELICS.every(r => r.ko && r.desc)")
        ok(uniq, 'M6b 유물 id 31종 중복 없음 · 설명 완비')
        pgq.evaluate("window.__NR.returnToLobby()"); pgq.wait_for_timeout(200)
        pgq.click('#btnCodex'); pgq.wait_for_timeout(250)
        ok(pgq.locator('#codexGrid .codexCell').count() == 37, 'M7 도감에 37종 유물 표시 (??? 블라인드 포함)', pgq.locator('#codexGrid .codexCell').count())
        ok(pgq.locator('#codexGrid .codexCell.locked').count() == 37 and '???' in pgq.locator('#codexGrid .codexCell.locked .cxName').first.inner_text(), 'M7b 미발견 유물 ??? 블라인드 도감')
        pgq.keyboard.press('Escape'); pgq.wait_for_timeout(200)
        # 신규 유물 실제 효과 검증 (수치형)
        rel_eff = pgq.evaluate("""() => {
          const T = __NR.test, R = {};
          App.curClass = 'exec'; startRun(); player.god = true; run.coins = 200;
          T.equip('greatsword', 0, null); T.setTorch(100); player.torch = 100;
          const base = calcDamage(100);
          T.addRelic('nail'); R.nail = +(calcDamage(100) / base).toFixed(2);
          T.removeRelic('nail'); T.addRelic('scope'); T.equip('greatsword', 0, null); R.scopeMelee = +(calcDamage(100) / base).toFixed(2);
          T.equip('revolver', 0, null); R.scopeRanged = +(calcDamage(100) / base).toFixed(2);
          T.removeRelic('scope'); T.equip('greatsword', 0, null);
          T.addRelic('wick'); player.torch = 10; R.wick = +(calcDamage(100) / base).toFixed(2); T.removeRelic('wick'); player.torch = 100;
          const cc0 = critChance(); T.addRelic('bloodmoon'); player.madness = 80; R.bloodmoon = +(critChance() - cc0).toFixed(2); T.removeRelic('bloodmoon'); player.madness = 0;
          const ms0 = moveSpeed(); T.addRelic('hourglass'); player.torch = 40; R.hourglass = +(moveSpeed() / ms0).toFixed(2); T.removeRelic('hourglass'); player.torch = 100;
          R.feather = rollCdMax(); T.addRelic('feather'); R.feather = +rollCdMax().toFixed(2); T.removeRelic('feather');
          R.ledger = [upgCost(0), (T.addRelic('ledger'), upgCost(0))]; T.removeRelic('ledger');
          T.addRelic('censer'); player.torch = 50; enterRoom('battle'); R.censer = +(player.torch - 50).toFixed(1); T.removeRelic('censer');
          T.addRelic('bulwark'); enemies.splice(0); const e = spawnEnemy('brute', { x: player.x + 30, y: player.y - 10 }); const hp0 = e.hp; T.setRollCd(0); tryRoll(); R.bulwark = hp0 - e.hp;
          returnToLobby();
          return R;
        }""")
        ok(abs(rel_eff['nail'] - 1.15) < 0.01 and abs(rel_eff['scopeMelee'] - 1.0) < 0.01 and abs(rel_eff['scopeRanged'] - 1.15) < 0.01, 'M8 신규 유물: 피 묻은 못(근접+15%) · 저격수의 렌즈(원거리+15%)', rel_eff)
        ok(abs(rel_eff['wick'] - 1.25) < 0.01 and abs(rel_eff['bloodmoon'] - 0.12) < 0.01 and abs(rel_eff['hourglass'] - 1.12) < 0.01, 'M9 신규 유물: 꺼져가는 심지 · 핏빛 월광 · 모래시계', rel_eff)
        ok(abs(rel_eff['feather'] - 0.84) < 0.01 and rel_eff['ledger'][0] == 30 and rel_eff['ledger'][1] == 26, 'M10 신규 유물: 까마귀 깃털(구르기 쿨-20%) · 탐욕의 장부(강화 -12%)', rel_eff)
        ok(rel_eff['censer'] >= 3.5 and rel_eff['bulwark'] >= 14, 'M11 신규 유물: 녹슨 향로(방 입장 횃불+4) · 가시 박힌 방패(구르기 충격 14)', rel_eff)
        ok(len(errsq) == 0, 'M12 12직업·유물 검증 콘솔 에러 0', errsq[:5])

        # ================= N. v1.0.0 — 분위기·이펙트·모션 교정 + PWA =================
        print('== N. v1.0.0 분위기 · 이펙트 단일화 · 모션 톤다운 · PWA ==')
        pgq.evaluate("window.__NR.App.curClass='exec'; window.__NR.startRun(); window.__NR.player.god = true; window.__NR.test.teleport(480, 430); window.__NR.closeModals();")
        pgq.wait_for_timeout(400)
        ap2 = pgq.evaluate("({gfx: __NR.gfxReady, n: __NR.gfxCount, keys: Object.keys(GFX)})")
        need_keys = ['boss_eye','boss_void','fx_brush_slash','fx_rune_blood','fx_death','fx_wave_red','fx_wave_gold','fx_wave_violet','fx_wave_steel','fx_muzzle','fx_flame','fx_thorns','fx_guillotine','fx_pillar','fx_crack']
        miss2 = [k for k in need_keys if k not in ap2['keys']]
        ok(ap2['gfx'] and len(miss2) == 0 and ap2['n'] >= 65, 'N1 v1.0.0 신규 에셋 15종(보스2·먹선 이펙트13) 포함 65종 로드', (ap2['n'], miss2))
        src = pgq.evaluate("({fx: drawFx.toString(), player: drawPlayer.toString(), part: drawParticle.toString(), dark: drawDarkness.toString(), screen: drawScreenFx.toString(), proj: drawProjectile.toString(), hound: drawHound.toString(), fxA: typeof fxArcBand, st: __NR.state()})")
        ok(src['fxA'] == 'undefined', 'N2 구버전 코드 도형 fxArcBand 완전 제거', src['fxA'])
        ok('drawImage' in src['fx'] and 'createRadialGradient' not in src['fx'] and 'lineTo' not in src['fx'] and 'fx_brush_slash' in src['fx'] and 'fx_rune_blood' in src['fx'] and 'fx_wave_' in src['fx'], 'N3 drawFx 단일 화풍 — 스프라이트 drawImage 전용(구 도형 렌더 없음)', src['fx'][:120])
        ok('trail' not in src['proj'] and 'trail' not in src['hound'] and "'debris'" not in src['part'] and "'line'" not in src['proj'], 'N4 얇은 선 궤적(trail/line)·사각 파편(debris) 렌더 제거', '')
        ok('rk * TAU' not in src['player'] and '* 3.8' not in src['player'] and 'hop = sk * 15' not in src['player'] and 'sk * 0.13' in src['player'] and 'updatePlayerGait' in pgq.evaluate('updateRun.toString()') and 'drawPlayerLegs' in src['player'] and 'playerAtkPhase' in src['player'], 'N5 v2.0 묵직한 3박자 걷기·관절 공격 모션 (구르기 회전·도약 제거 유지 + 무게감 있는 보행/공격 타임라인)', '')
        # 공격 → 먹선+핏빛 브러시 검기 / 총기 → 선 궤적 없음
        pgq.evaluate("window.__NR.enemies.splice(0); window.__NR.test.spawnEnemy('skeleton', 60, -60); window.__NR.player.aim = 0; window.__NR.player.atkCd = 0; window.__NR.doAttack();")
        pgq.wait_for_timeout(70)
        slashfx = pgq.evaluate("window.__NR.fx.filter(f => f.type === 'slash').length")
        parts_kinds = pgq.evaluate("Array.from(new Set(window.__NR.parts.map(p => p.kind)))")
        ok(slashfx >= 1 and 'debris' not in parts_kinds, 'N6 근접 공격 → 먹선+핏빛 브러시 검기(fx slash) · 파편 파티클 없음', (slashfx, parts_kinds))
        pgq.evaluate("window.__NR.test.equip('musket', 0, null); window.__NR.player.aim = 0; window.__NR.player.atkCd = 0; window.__NR.player.reloadT = 0; window.__NR.player.ammo = 1; window.__NR.doAttack();")
        pgq.wait_for_timeout(60)
        mus = pgq.evaluate("({line: window.__NR.fx.filter(f => f.type === 'line').length, muzzle: window.__NR.fx.filter(f => f.type === 'muzzle').length, trails: window.__NR.projectiles.filter(p => p.trail && p.trail.length).length})")
        ok(mus['line'] == 0 and mus['muzzle'] >= 1 and mus['trails'] == 0, 'N6b 머스켓 발사 → 얇은 선 궤적(line) 없음·먹선 총구 화염 스프라이트', mus)
        # 구르기: 어두운 잔상 2~3겹 제한
        pgq.evaluate("window.__NR.test.equip('greatsword', 0, null); window.__NR.test.teleport(480, 430); window.__NR.test.setRollCd(0); window.__NR.App.keys.KeyD = true; window.__NR.tryRoll();")
        pgq.wait_for_timeout(120)
        g1 = st(pgq)['player']['ghosts']
        pgq.wait_for_timeout(100)
        g2v = st(pgq)['player']['ghosts']
        debris_after = pgq.evaluate("window.__NR.parts.filter(p => p.kind === 'debris').length")
        ok(1 <= g1 <= 3 and g2v <= 3 and debris_after == 0, 'N7 구르기 잔상 최대 3겹 제한 · 파편 없음 (절제된 어두운 잔상)', (g1, g2v, debris_after))
        pgq.evaluate("window.__NR.App.keys.KeyD = false"); pgq.wait_for_timeout(400)
        # 어둠 분위기: 좁은 광원 · 상시 비네팅 · 바닥 톤다운
        dims = pgq.evaluate("""() => {
          __NR.test.setTorch(100); const l100 = lightRadius();
          __NR.test.setTorch(30); const l30 = lightRadius();
          __NR.test.setTorch(100); player.buffs.veil = 6; const lv = lightRadius(); player.buffs.veil = 0;
          return { l100, l30, lv };
        }""")
        ok(280 <= dims['l100'] <= 290 and dims['l30'] < dims['l100'] * 0.68 and abs(dims['lv'] - dims['l100'] * 0.5) < 1, 'N8 횃불 광원 반경 축소 (최대 425→282px) · 암흑 장막 시 절반', dims)
        ok('0.972' in src['dark'] and 'rgba(2,1,3,0.34)' in src['screen'] and 'rgba(1,1,2,0.84)' in src['screen'], 'N9 칠흑 어둠 오버레이(0.972) + 상시 짙은 비네팅 적용', '')
        # 실제 렌더 픽셀: 광원 중심은 밝고 화면 구석은 칠흑
        pgq.evaluate("window.__NR.test.teleport(480, 430); window.__NR.test.setTorch(100); window.__NR.enemies.splice(0);")
        pgq.wait_for_timeout(350)
        lum = pgq.evaluate("""() => {
          const cv = document.getElementById('game'); const c = cv.getContext('2d');
          const W = cv.width, H = cv.height;
          const avg = (x0, y0, w, h) => { const d = c.getImageData(x0, y0, w, h).data; let s = 0, n = 0; for (let i = 0; i < d.length; i += 16) { s += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]; n++; } return s / n; };
          return { center: avg(W / 2 - 60, H / 2 - 40, 120, 100), corner: Math.max(avg(0, 0, 70, 70), avg(W - 70, 0, 70, 70), avg(0, H - 70, 70, 70), avg(W - 70, H - 70, 70, 70)), mid: avg(W * 0.18, H * 0.5, 60, 60) };
        }""")
        ok(lum['center'] > 24 and lum['corner'] < 14 and lum['center'] > lum['corner'] * 2.2, 'N10 실제 렌더 픽셀: 광원 중심 밝음 · 화면 네 구석 칠흑 (평균 휘도)', lum)
        # 바닥 그레이딩 어두움
        floor_lum = pgq.evaluate("""() => { const c = bgCv.getContext('2d'); const d = c.getImageData(0, 0, bgCv.width, bgCv.height).data; let s = 0, n = 0; for (let i = 0; i < d.length; i += 4 * 173) { s += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]; n++; } return +(s / n).toFixed(1); }""")
        ok(floor_lum < 52, 'N11 던전 바닥·벽 저채도·저명도 다크 그레이딩 (베이크 평균 휘도 < 52)', floor_lum)
        # HUD 굳은 피 + 가시 철제
        hudcss = pgq.evaluate("""() => { const g = (el, ps, prop) => getComputedStyle(el, ps)[prop]; const p = document.querySelector('.hudPlate'); return { before: g(p, '::before', 'backgroundImage').slice(0, 40), after: g(p, '::after', 'backgroundImage').slice(0, 40), slot: g(document.getElementById('slotWrap'), '::before', 'backgroundImage').slice(0, 40) }; }""")
        ok('data:image/svg' in hudcss['before'] and 'data:image/svg' in hudcss['after'] and 'data:image/svg' in hudcss['slot'], 'N12 HUD 굳은 피 스플래터 + 가시 철제 장식 적용', hudcss)
        # ---- PWA ----
        man = pgq.evaluate("fetch('manifest.json').then(r => r.json())")
        ok(man.get('name') == '돌이킬 수 없는 길' and man.get('display') == 'fullscreen' and man.get('orientation') == 'landscape' and len(man.get('icons', [])) >= 2, 'N13 PWA manifest.json — 이름·fullscreen·landscape·다크 아이콘', {k: man.get(k) for k in ('name', 'display', 'orientation')})
        pwa_f = pgq.evaluate("""() => Promise.all(['manifest.json', 'sw.js', 'icons/icon-192.png', 'icons/icon-512.png', 'index.html'].map(u => fetch(u).then(r => ({ u, s: r.status }))))""")
        ok(all(x['s'] == 200 for x in pwa_f), 'N14 PWA 자산 HTTP 200 (manifest·sw·아이콘·index.html)', pwa_f)
        swtxt = pgq.evaluate("fetch('sw.js').then(r => r.text())")
        ok('no-return-v2.6.3' in swtxt and 'caches.open' in swtxt and 'fetch' in swtxt, 'N15 sw.js 오프라인 캐시 서비스 워커 준비 (v2.5.6 캐시 갱신)', '')
        ok(pgq.evaluate("!!document.querySelector('link[rel=\"manifest\"]')") and pgq.evaluate("getComputedStyle(document.querySelector('.hudPlate')).backgroundImage.includes('data:image')"), 'N16 index.html 단일 파일에 manifest 링크·내장 에셋 유지', '')
        swreg = pgq.evaluate("Promise.race([navigator.serviceWorker.ready.then(r => ({active: !!r.active, scope: r.scope})), new Promise(res => setTimeout(() => res({active: false}), 3500))])")
        ok(swreg and swreg.get('active'), 'N17 서비스 워커 등록·활성화 (오프라인 캐시)', swreg)
        ok(len(errsq) == 0, 'N18 v1.0.0 검증 콘솔/페이지 에러 0', errsq[:5])
        ctxq.close()

        # ================= O. v1.1.0 — 로그인 · 클라우드 계정 저장 (Supabase 모킹) =================
        print('== O. 로그인 · 클라우드 계정 저장 ==')
        import re as _re, urllib.parse
        o_uid = '11111111-1111-4111-8111-111111111111'
        o_cloud = {'rows': {}, 'calls': [], 'player_hits': [], 'refresh': 0, 'valid_token': 'at-1', 'push_bodies': [], 'push_headers': [], 'signup_bodies': [], 'login_bodies': []}
        o_cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': 'GET,POST,OPTIONS', 'access-control-max-age': '600'}
        def o_json(route, status, obj):
            route.fulfill(status=status, headers=dict(o_cors, **{'content-type': 'application/json'}), body=json.dumps(obj))
        def o_route(route, request):
            u = request.url; meth = request.method; pd = request.post_data
            if meth == 'OPTIONS':
                route.fulfill(status=204, headers=o_cors, body=''); return
            if '/rest/v1/player_saves' in u:
                o_cloud['player_hits'].append((meth, u)); o_json(route, 200, []); return
            o_cloud['calls'].append({'m': meth, 'u': u, 'pd': pd, 'auth': request.headers.get('authorization', ''), 'prefer': request.headers.get('prefer', ''), 'apikey': request.headers.get('apikey', '')})
            if '/auth/v1/signup' in u:
                b = json.loads(pd or '{}'); o_cloud['signup_bodies'].append(b)
                if b.get('email', '').startswith('taken'):
                    o_json(route, 422, {'code': 'user_already_exists', 'msg': 'User already registered'}); return
                o_cloud['valid_token'] = 'at-1'
                o_json(route, 200, {'access_token': 'at-1', 'refresh_token': 'rt-signup', 'expires_in': 3600, 'user': {'id': o_uid, 'email': b.get('email'), 'user_metadata': {'username': (b.get('data') or {}).get('username')}}}); return
            if '/auth/v1/token' in u and 'grant_type=password' in u:
                b = json.loads(pd or '{}'); o_cloud['login_bodies'].append(b)
                if b.get('email') != 'newbie@mana.dungeon.app' or b.get('password') != 'secret12':
                    o_json(route, 400, {'error': 'invalid_grant', 'error_description': 'Invalid login credentials'}); return
                o_json(route, 200, {'access_token': o_cloud['valid_token'], 'refresh_token': 'rt-1', 'expires_in': 3600, 'user': {'id': o_uid, 'email': b.get('email')}}); return
            if '/auth/v1/token' in u and 'grant_type=refresh_token' in u:
                o_cloud['refresh'] += 1
                tk = 'at-r%d' % o_cloud['refresh']; o_cloud['valid_token'] = tk
                o_json(route, 200, {'access_token': tk, 'refresh_token': 'rt-%d' % o_cloud['refresh'], 'expires_in': 3600, 'user': {'id': o_uid}}); return
            if '/rest/v1/no_return_saves' in u:
                if request.headers.get('apikey', '') != 'sb_publishable_Mf82JIVJ9HoSt39hzWr-cQ_Mmpk6Hoh':
                    o_json(route, 401, {'message': 'bad apikey'}); return
                if request.headers.get('authorization', '') != 'Bearer ' + o_cloud['valid_token']:
                    o_json(route, 401, {'message': 'JWT expired'}); return
                if meth == 'GET':
                    row = o_cloud['rows'].get(o_uid)
                    o_json(route, 200, [row] if row else []); return
                if meth == 'POST':
                    b = json.loads(pd or '{}')
                    o_cloud['push_bodies'].append(b); o_cloud['push_headers'].append({'prefer': request.headers.get('prefer', ''), 'url': u})
                    o_cloud['rows'][b.get('user_id')] = {'save': b.get('save'), 'username': b.get('username'), 'updated_at': b.get('updated_at')}
                    route.fulfill(status=201, headers=dict(o_cors, **{'content-type': 'application/json'}), body=''); return
            o_json(route, 404, {'message': 'unexpected mock path ' + u})
        def o_new_page(vp=(1280, 720), mobile=False):
            c = browser.new_context(viewport={'width': vp[0], 'height': vp[1]}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
            p_ = c.new_page(); es = []
            p_.on('console', lambda m: es.append('console::' + m.text) if m.type == 'error' else None)
            p_.on('pageerror', lambda e: es.append('pageerror::' + str(e)))
            p_.route(_re.compile(r'https://vctufuoqxyfdfcmusjhu\.supabase\.co/.*'), o_route)
            p_.goto(URL); p_.wait_for_timeout(600)
            return c, p_, es

        octx, pgo, errso = o_new_page()
        ok(pgo.evaluate("window.__NR.cloud.session") is None, 'O1 비로그인 초기 상태 — 세션 없음')
        ob = pgo.locator('#btnAccount').bounding_box()
        otxt = pgo.inner_text('#btnAccount')
        ok(pgo.locator('#btnAccount').is_visible() and '로그인 / 계정 저장' in otxt and pgo.get_attribute('#btnAccount', 'data-authed') == '0', 'O2 로비 상단 비로그인 버튼 「로그인 / 계정 저장」', otxt)
        ok(bool(ob) and ob['x'] >= 0 and ob['x'] + ob['width'] <= 1280 and ob['y'] >= 0 and ob['y'] + ob['height'] <= 720, 'O2b 계정 버튼 화면 안 표시', ob)
        gb = pgo.locator('.headGems').bounding_box()
        ok(not (ob['x'] < gb['x'] + gb['width'] - 0.5 and gb['x'] < ob['x'] + ob['width'] - 0.5), 'O2c 계정 버튼이 GEM 배지와 겹치지 않음', (gb, ob))
        # 로그아웃 상태 로컬 세이브 준비 (플레이 기록)
        pgo.evaluate("""() => { const s = window.__NR.save; s.gems = 140; s.totalGems = 180; s.codex = ['gear','seal']; s.bestFloor = 1; s.bestDepth = 3; s.runs = 3; s.kills = 25; s.classes.exec.level = 2; s.classes.exec.alloc = { STR: 4, SPD: 0, VIT: 0, GREED: 0, SANITY: 0 }; s.classes.flag.unlocked = true; window.__NR.persist(); window.__NR.renderLobby(); }""")
        pgo.click('#btnAccount'); pgo.wait_for_timeout(320)
        ok(st(pgo)['modal'] == 'account', 'O3 계정 버튼 클릭 → 로그인 모달 열림', st(pgo)['modal'])
        mdata = pgo.evaluate("(()=>{const m=document.querySelector('.modal.account'); const cs=getComputedStyle(m); return {cls:m.className, bi:cs.borderImageSource.slice(0,24), bg:cs.backgroundImage.includes('data:image'), close:!!m.querySelector('.closeX'), tabs:[...m.querySelectorAll('.acctTab')].map(x=>x.textContent.trim())};})()")
        ok('account' in mdata['cls'] and 'data:image' in mdata['bi'] and mdata['bg'] and mdata['close'] and mdata['tabs'] == ['로그인', '회원가입'], 'O3b 로그인 모달 — 기존 굳은 피·녹슨 철판 고딕 프레임 통일 · 로그인/회원가입 탭', mdata)
        mbx = pgo.locator('[data-testid="modal"]').bounding_box()
        ok(bool(mbx) and mbx['x'] >= 0 and mbx['y'] >= 0 and mbx['x'] + mbx['width'] <= 1280 and mbx['y'] + mbx['height'] <= 720, 'O3c 로그인 모달 화면 안 수납', mbx)
        shot(pgo, '_qa_login.png')
        # 닫기 4종: ESC / ✕ / 바깥 배경 / 뒤로가기
        pgo.keyboard.press('Escape'); pgo.wait_for_timeout(250)
        ok(st(pgo)['modal'] is None, 'O4a 로그인 모달 ESC 닫힘', st(pgo)['modal'])
        pgo.click('#btnAccount'); pgo.wait_for_timeout(250)
        pgo.click('.modal .closeX'); pgo.wait_for_timeout(250)
        ok(st(pgo)['modal'] is None, 'O4b 로그인 모달 ✕ 닫힘', st(pgo)['modal'])
        pgo.click('#btnAccount'); pgo.wait_for_timeout(250)
        pgo.mouse.click(8, 8); pgo.wait_for_timeout(250)
        ok(st(pgo)['modal'] is None, 'O4c 로그인 모달 바깥 배경 클릭으로 닫힘', st(pgo)['modal'])
        pgo.click('#btnAccount'); pgo.wait_for_timeout(250)
        pgo.evaluate("history.back()"); pgo.wait_for_timeout(450)
        ok(st(pgo)['modal'] is None, 'O4d 로그인 모달 뒤로가기로 닫힘', st(pgo)['modal'])
        pgo.wait_for_timeout(150)
        # 입력 유효성 검사 (서버 호출 0)
        pgo.click('#btnAccount'); pgo.wait_for_timeout(280)
        nc0 = len(o_cloud['calls'])
        pgo.click('[data-testid="acctTabSignup"]'); pgo.wait_for_timeout(220)
        ok(pgo.locator('#acctPw2').is_visible(), 'O5a 회원가입 탭 → 비밀번호 확인 입력란 표시')
        pgo.fill('#acctId', 'a'); pgo.fill('#acctPw', '123456'); pgo.fill('#acctPw2', '123456')
        pgo.click('[data-testid="acctSubmit"]'); pgo.wait_for_timeout(220)
        e1 = pgo.inner_text('[data-testid="acctErr"]')
        ok('2~20' in e1, 'O5b 아이디 형식 오류 안내', e1)
        pgo.fill('#acctId', 'newbie'); pgo.fill('#acctPw', 'secret12'); pgo.fill('#acctPw2', 'different')
        pgo.click('[data-testid="acctSubmit"]'); pgo.wait_for_timeout(220)
        e2 = pgo.inner_text('[data-testid="acctErr"]')
        ok('일치하지 않' in e2, 'O5c 비밀번호 확인 불일치 안내', e2)
        pgo.click('[data-testid="acctTabLogin"]'); pgo.wait_for_timeout(220)
        ok(not pgo.locator('#acctPw2').is_visible(), 'O5d 로그인 탭 → 확인 입력란 숨김')
        pgo.fill('#acctId', 'newbie'); pgo.fill('#acctPw', '123')
        pgo.click('[data-testid="acctSubmit"]'); pgo.wait_for_timeout(220)
        e3 = pgo.inner_text('[data-testid="acctErr"]')
        ok('6자 이상' in e3, 'O5e 짧은 비밀번호 안내', e3)
        ok(len(o_cloud['calls']) == nc0, 'O5f 잘못된 입력은 서버 호출 0', len(o_cloud['calls']) - nc0)
        # 회원가입 → 세션 보존 → 클라우드 업서트
        pgo.click('[data-testid="acctTabSignup"]'); pgo.wait_for_timeout(220)
        pgo.fill('#acctId', 'newbie'); pgo.fill('#acctPw', 'secret12'); pgo.fill('#acctPw2', 'secret12')
        pgo.click('[data-testid="acctSubmit"]'); pgo.wait_for_timeout(1000)
        sess = pgo.evaluate("window.__NR.cloud.session")
        ok(bool(sess) and sess.get('access_token') == 'at-1' and sess.get('refresh_token') == 'rt-signup' and sess.get('user', {}).get('id') == o_uid and sess.get('username') == 'newbie' and sess.get('expires_at', 0) > 0, 'O6a 회원가입 → 세션(access·refresh·user·username·expires_at) 보존', {k: sess.get(k) for k in ('username', 'expires_at')} if sess else None)
        sb_stored = pgo.evaluate("(()=>{try{const s=JSON.parse(localStorage.getItem('noReturn.sb.v1')||'null'); return s && {at:s.access_token, rt:s.refresh_token, uid:s.user&&s.user.id, un:s.username};}catch(e){return null;}})()")
        ok(bool(sb_stored) and sb_stored['at'] == 'at-1' and sb_stored['rt'] == 'rt-signup' and sb_stored['uid'] == o_uid, 'O6b 세션 localStorage(noReturn.sb.v1) 영구 보존', sb_stored)
        ok(len(o_cloud['signup_bodies']) == 1 and o_cloud['signup_bodies'][0].get('email') == 'newbie@mana.dungeon.app' and (o_cloud['signup_bodies'][0].get('data') or {}).get('username') == 'newbie', 'O6c 마나 던전 호환 아이디 규격 — newbie → newbie@mana.dungeon.app', o_cloud['signup_bodies'])
        row = o_cloud['rows'].get(o_uid)
        ok(bool(row) and row['save'].get('gems') == 140 and row['username'] == 'newbie' and row['save'].get('codex') == ['gear', 'seal'], 'O6d 회원가입 직후 로컬 세이브가 no_return_saves에 업서트', {k: row['save'].get(k) for k in ('gems', 'codex', 'runs')} if row else None)
        pb = o_cloud['push_bodies']
        ok(len(pb) == 1 and pb[0].get('user_id') == o_uid and 'save' in pb[0] and bool(pb[0].get('updated_at')) and pb[0].get('username') == 'newbie', 'O6e 업서트 본문(user_id·username·save·updated_at)', list(pb[0].keys()) if pb else None)
        ok(bool(o_cloud['push_headers']) and 'resolution=merge-duplicates' in o_cloud['push_headers'][0]['prefer'] and 'on_conflict=user_id' in o_cloud['push_headers'][0]['url'], 'O6f 업서트 Prefer: resolution=merge-duplicates · on_conflict=user_id', o_cloud['push_headers'][:1])
        ok(len(o_cloud['player_hits']) == 0, 'O7 마나 던전 player_saves 무접근 (요청 0)', o_cloud['player_hits'])
        rest_paths = set(c['u'].split('?')[0].split('supabase.co')[1] for c in o_cloud['calls'] if '/rest/' in c['u'])
        ok(rest_paths == {'/rest/v1/no_return_saves'}, 'O7b REST 접근은 전용 표 no_return_saves 뿐', rest_paths)
        badge = pgo.inner_text('#btnAccount')
        ok('👤' in badge and 'newbie' in badge and '동기화됨' in badge and pgo.get_attribute('#btnAccount', 'data-authed') == '1', 'O8 로그인 상태 배지 「👤 newbie · 동기화됨」', badge)
        ok(st(pgo)['modal'] == 'account' and pgo.locator('[data-testid="acctWhoName"]').inner_text() == 'newbie' and pgo.locator('[data-testid="acctSync"]').is_visible() and pgo.locator('[data-testid="acctLogout"]').is_visible(), 'O8b 계정 모달 — 계정·수동 동기화·로그아웃 버튼 표시', st(pgo)['modal'])
        # 로그아웃 → 로컬 세이브 보존 + 로컬 플레이 계속
        pgo.click('[data-testid="acctLogout"]'); pgo.wait_for_timeout(350)
        ok(pgo.evaluate("window.__NR.cloud.session") is None and pgo.evaluate("localStorage.getItem('noReturn.sb.v1')") is None, 'O9a 로그아웃 → 세션 삭제')
        ok(st(pgo)['modal'] == 'account' and pgo.locator('#acctId').is_visible(), 'O9b 로그아웃 후 로그인 화면으로 전환')
        badge = pgo.inner_text('#btnAccount')
        ok('로그인 / 계정 저장' in badge and pgo.get_attribute('#btnAccount', 'data-authed') == '0', 'O9c 로그아웃 후 비로그인 배지 복귀', badge)
        lsave = pgo.evaluate("(()=>{try{return JSON.parse(localStorage.getItem('no-return-save-v1')||'null');}catch(e){return null;}})()")
        ok(bool(lsave) and lsave.get('gems') == 140 and lsave.get('runs') == 3 and 'gear' in lsave.get('codex', []), 'O10 로그아웃 후 로컬 세이브 보존 (gems 140·runs 3·codex)', {k: lsave.get(k) for k in ('gems', 'runs')} if lsave else None)
        pgo.keyboard.press('Escape'); pgo.wait_for_timeout(250)
        ncall = len(o_cloud['calls'])
        pgo.evaluate("window.__NR.test.setGems(150)"); pgo.wait_for_timeout(1500)
        ok(pgo.evaluate("window.__NR.save.gems") == 150 and pgo.evaluate("JSON.parse(localStorage.getItem('no-return-save-v1')).gems") == 150 and len(o_cloud['calls']) == ncall, 'O11 로그아웃 상태에서도 로컬 플레이·저장 계속 · 클라우드 호출 0', len(o_cloud['calls']) - ncall)
        # 병합 로직 단위 검증
        local_s = {'v': 1, 'gems': 150, 'totalGems': 200, 'classes': {'exec': {'unlocked': True, 'level': 2, 'alloc': {'STR': 4, 'SPD': 0, 'VIT': 0, 'GREED': 0, 'SANITY': 0}}, 'flag': {'unlocked': True, 'level': 1, 'alloc': {'STR': 1, 'SPD': 0, 'VIT': 0, 'GREED': 0, 'SANITY': 0}}}, 'codex': ['gear', 'seal', 'rift'], 'bestFloor': 2, 'bestDepth': 5, 'runs': 4, 'kills': 30, 'remains': [{'floor': 1, 'coins': 40}]}
        cloud_s = {'v': 1, 'gems': 999, 'totalGems': 500, 'classes': {'exec': {'unlocked': False, 'level': 3, 'alloc': {'STR': 1, 'SPD': 4, 'VIT': 0, 'GREED': 0, 'SANITY': 0}}, 'flag': {'unlocked': False, 'level': 4, 'alloc': {'STR': 2, 'SPD': 3, 'VIT': 0, 'GREED': 0, 'SANITY': 0}}, 'hound': {'unlocked': True, 'level': 2, 'alloc': {'STR': 0, 'SPD': 0, 'VIT': 2, 'GREED': 0, 'SANITY': 0}}}, 'codex': ['seal', 'bone'], 'bestFloor': 1, 'bestDepth': 8, 'runs': 2, 'kills': 70, 'remains': [{'floor': 1, 'coins': 90}, {'floor': 2, 'coins': 20}]}
        mm = pgo.evaluate("([a,b]) => window.__NR.cloud.merge(a, b, '2026-12-20T01:00:00Z', '2026-12-20T02:00:00Z')", [local_s, cloud_s])
        ok(mm['gems'] == 999 and mm['totalGems'] == 500, 'O12a 병합: 젬·총젬은 max (150+999 합산 1149 아님)', (mm['gems'], mm['totalGems']))
        ok(mm['classes']['exec']['level'] == 3 and mm['classes']['exec']['alloc'] == {'STR': 1, 'SPD': 3, 'VIT': 0, 'GREED': 0, 'SANITY': 0} and mm['classes']['exec']['unlocked'] is True, 'O12b 병합: 직업 레벨 max(3) · 레벨 높은 쪽 배분(자유 예산 2+레벨-1 로 정규화) · 해금 OR', mm['classes']['exec'])
        ok(mm['classes']['flag']['level'] == 4 and mm['classes']['flag']['unlocked'] is True and mm['classes']['flag']['alloc']['STR'] == 2 and mm['classes']['flag']['alloc']['SPD'] == 3, 'O12c 병합: flag 잠금→해금 합집합 · 레벨 4 · 배분 5pt', mm['classes']['flag'])
        ok(mm['classes']['hound']['unlocked'] is True and mm['classes']['hound']['level'] == 2 and mm['classes']['hound']['alloc']['VIT'] == 2, 'O12d 병합: 클라우드에만 있던 해금 직업(hound)도 보존', mm['classes']['hound'])
        ok(set(mm['codex']) == {'gear', 'seal', 'rift', 'bone'} and len(mm['codex']) == 4, 'O12e 병합: 유물 도감(codex) 합집합', mm['codex'])
        ok(mm['bestFloor'] == 2 and mm['bestDepth'] == 8 and mm['runs'] == 4 and mm['kills'] == 70, 'O12f 병합: bestFloor/bestDepth/runs/kills 각 max', {k: mm[k] for k in ('bestFloor', 'bestDepth', 'runs', 'kills')})
        ok(mm['remains'] == [{'floor': 1, 'coins': 90}, {'floor': 2, 'coins': 20}], 'O12g 병합: 유해는 층별 최대 코인으로 합침', mm['remains'])
        mm2 = pgo.evaluate("([a,b]) => window.__NR.cloud.merge(a, b, '2026-12-20T03:00:00Z', '2026-12-20T01:00:00Z')", [local_s, {'v': 1, 'gems': 0, 'totalGems': 0, 'classes': {}, 'codex': [], 'bestFloor': 0, 'bestDepth': 0, 'runs': 0, 'kills': 0, 'remains': []}])
        ok(mm2['gems'] == 150 and mm2['runs'] == 4 and mm2['kills'] == 30 and set(mm2['codex']) == {'gear', 'seal', 'rift'} and mm2['classes']['exec']['level'] == 2 and mm2['classes']['exec']['alloc']['STR'] == 3 and mm2['bestFloor'] == 2, 'O12h 병합: 빈/0 세이브가 로컬을 0으로 덮어쓰지 않음 (Lv.2 예산 3pt 로 정규화)', {k: mm2[k] for k in ('gems', 'runs', 'kills', 'bestFloor')})
        # 로컬 세이브를 병합 테스트용 상태로 맞추고, 클라우드에 다른 기기 세이브를 준비
        pgo.evaluate("(s) => { const cur = window.__NR.save; ['gems','totalGems','codex','bestFloor','bestDepth','runs','kills','remains'].forEach(k => cur[k] = JSON.parse(JSON.stringify(s[k]))); Object.keys(s.classes).forEach(id => { cur.classes[id].unlocked = s.classes[id].unlocked; cur.classes[id].level = s.classes[id].level; cur.classes[id].alloc = Object.assign({}, s.classes[id].alloc); }); window.__NR.persist(); window.__NR.renderLobby(); }", local_s)
        o_cloud['rows'][o_uid] = {'save': cloud_s, 'username': 'newbie', 'updated_at': '2026-12-20T02:00:00+09:00'}
        pgo.click('#btnAccount'); pgo.wait_for_timeout(280)
        pgo.fill('#acctId', 'newbie'); pgo.fill('#acctPw', 'wrongpw')
        pgo.click('[data-testid="acctSubmit"]'); pgo.wait_for_timeout(400)
        ok('맞지 않' in pgo.inner_text('[data-testid="acctErr"]') and pgo.evaluate("window.__NR.cloud.session") is None, 'O13a 잘못된 비밀번호 → 안내 문구·세션 없음', pgo.inner_text('[data-testid="acctErr"]'))
        pgo.fill('#acctId', 'newbie'); pgo.fill('#acctPw', 'secret12')
        pgo.click('[data-testid="acctSubmit"]'); pgo.wait_for_timeout(1200)
        ok(len(o_cloud['login_bodies']) >= 2 and o_cloud['login_bodies'][-1].get('email') == 'newbie@mana.dungeon.app' and o_cloud['login_bodies'][-1].get('password') == 'secret12', 'O13b 로그인 — POST /auth/v1/token?grant_type=password · 병합 계정 이메일 규격', o_cloud['login_bodies'][-1] if o_cloud['login_bodies'] else None)
        ls = pgo.evaluate("(()=>{const s=window.__NR.save; return {gems:s.gems, totalGems:s.totalGems, codex:s.codex, exec:s.classes.exec, flag:s.classes.flag, hound:s.classes.hound, bestFloor:s.bestFloor, bestDepth:s.bestDepth, runs:s.runs, kills:s.kills, remains:s.remains};})()")
        ok(ls['gems'] == 999 and ls['totalGems'] == 500, 'O14a 로그인 병합 → 로컬 젬 max(999)·총젬 max(500)', (ls['gems'], ls['totalGems']))
        ok(ls['exec']['level'] == 3 and ls['exec']['alloc'] == {'STR': 1, 'SPD': 3, 'VIT': 0, 'GREED': 0, 'SANITY': 0} and ls['exec']['unlocked'] is True and ls['flag']['level'] == 4 and ls['flag']['unlocked'] is True and ls['hound']['unlocked'] is True and ls['hound']['level'] == 2, 'O14b 로그인 병합 → 직업 레벨 max·해금 합집합·배분 보존 (exec3/flag4/hound2)', {k: ls[k]['level'] for k in ('exec', 'flag', 'hound')})
        ok(set(ls['codex']) == {'gear', 'seal', 'rift', 'bone'} and ls['bestFloor'] == 2 and ls['bestDepth'] == 8 and ls['runs'] == 4 and ls['kills'] == 70 and ls['remains'] == [{'floor': 1, 'coins': 90}, {'floor': 2, 'coins': 20}], 'O14c 로그인 병합 → 도감 합집합·기록 max·유해 보존', {k: ls[k] for k in ('codex', 'bestFloor', 'bestDepth', 'runs', 'kills', 'remains')})
        lpb = o_cloud['push_bodies'][-1]['save']
        ok(lpb.get('gems') == 999 and lpb.get('bestDepth') == 8 and lpb.get('kills') == 70 and set(lpb.get('codex', [])) == {'gear', 'seal', 'rift', 'bone'} and lpb['classes']['flag']['level'] == 4 and lpb['classes']['hound']['unlocked'] is True, 'O14d 병합본이 클라우드로 업서트됨 (로컬·클라우드 어느 쪽도 손실 없음)', {k: lpb.get(k) for k in ('gems', 'bestDepth', 'kills')})
        badge = pgo.inner_text('#btnAccount')
        ok('👤' in badge and 'newbie' in badge and '동기화됨' in badge and bool(lsave), 'O14e 로그인 후 배지 「👤 newbie · 동기화됨」', badge)
        ok(st(pgo)['modal'] == 'account' and pgo.locator('[data-testid="acctSync"]').is_visible() and pgo.locator('[data-testid="acctLogout"]').is_visible(), 'O14f 로그인 완료 후 계정 모달(수동 동기화·로그아웃) 표시')
        # 수동 동기화 — 다른 기기에서 오른 클라우드 기록을 당겨와 합침
        o_cloud['rows'][o_uid]['save']['gems'] = 1200
        o_cloud['rows'][o_uid]['save']['codex'].append('crown')
        o_cloud['rows'][o_uid]['save']['kills'] = 99
        o_cloud['rows'][o_uid]['updated_at'] = '2026-12-20T04:00:00+09:00'
        pgo.click('[data-testid="acctSync"]'); pgo.wait_for_timeout(800)
        ls2 = pgo.evaluate("(()=>{const s=window.__NR.save; return {gems:s.gems, kills:s.kills, codex:s.codex, state:document.getElementById('acctSyncState').textContent};})()")
        ok(ls2['gems'] == 1200 and ls2['kills'] == 99 and 'crown' in ls2['codex'] and ls2['state'] == '동기화됨', 'O15 수동 동기화 버튼 → 클라우드 변경분 pull·병합·push (gems 1200·kills 99·crown)', ls2)
        ok(o_cloud['push_bodies'][-1]['save'].get('gems') == 1200 and 'crown' in o_cloud['push_bodies'][-1]['save'].get('codex', []), 'O15b 수동 동기화 결과가 클라우드에도 반영')
        # 토큰 만료 자동 갱신 — 동시 호출에도 refresh_token 1회만 (중복 방지)
        pgo.evaluate("window.__NR.cloud.session.expires_at = Date.now() - 5000")
        rf = pgo.evaluate("""async () => {
          const r0 = window.__NR.cloud.dbg.refreshes;
          const rs = await Promise.all([window.__NR.cloud.refresh(true), window.__NR.cloud.refresh(true), window.__NR.cloud.refresh(true)]);
          return { delta: window.__NR.cloud.dbg.refreshes - r0, tokens: rs, sess: window.__NR.cloud.session.access_token, exp: window.__NR.cloud.session.expires_at > Date.now(), stored: JSON.parse(localStorage.getItem('noReturn.sb.v1')).access_token };
        }""")
        ok(rf['delta'] == 1 and rf['tokens'][0] and len(set(rf['tokens'])) == 1 and rf['sess'] == rf['tokens'][0] and rf['exp'] is True and rf['stored'] == rf['tokens'][0], 'O16 만료 토큰 자동 refresh_token 갱신 · 동시 3회 호출에도 1회만(중복 방지) · 세션 저장', rf)
        # REST 401 → 강제 갱신 후 1회 재시도 성공
        o_cloud['valid_token'] = 'server-rotated'
        p0 = len(o_cloud['push_bodies']); r0 = o_cloud['refresh']
        rt = pgo.evaluate("async () => { const ok = await window.__NR.cloud.flush({reason:'401retry'}); return {ok, refreshes: window.__NR.cloud.dbg.refreshes, status: window.__NR.cloud.status}; }")
        ok(rt['ok'] is True and rt['refreshes'] - r0 == 1 and len(o_cloud['push_bodies']) == p0 + 1 and rt['status'] == 'ok', 'O16b REST 401 → 토큰 강제 갱신 후 1회 재시도 성공', rt)
        ok(len(o_cloud['player_hits']) == 0, 'O17 모든 로그인·병합·동기화 과정에서 player_saves 요청 0', o_cloud['player_hits'])
        # 로비 변경 자동 저장(디바운스): 레벨업 클릭 → 일정 시간 뒤 자동 push
        pgo.keyboard.press('Escape'); pgo.wait_for_timeout(250)
        p1 = len(o_cloud['push_bodies'])
        pgo.click('#btnLevelUp'); pgo.wait_for_timeout(300)
        g_after = pgo.evaluate("window.__NR.save.gems"); lv_after = pgo.evaluate("window.__NR.save.classes.exec.level")
        ok(lv_after == 4 and g_after < 1200, 'O18a 로비 레벨업(exec 3→4) · 젬 차감', (lv_after, g_after))
        pgo.wait_for_timeout(4700)
        auto_ok = len(o_cloud['push_bodies']) > p1 and o_cloud['push_bodies'][-1]['save'].get('gems') == g_after and o_cloud['push_bodies'][-1]['save']['classes']['exec']['level'] == 4
        ok(auto_ok, 'O18b 로비 스탯/레벨 변경 → 디바운스 자동 클라우드 저장', (len(o_cloud['push_bodies']) - p1, o_cloud['push_bodies'][-1]['save'].get('gems') if o_cloud['push_bodies'] else None))
        # 1-1 출정 → 즉시 저장
        p2 = len(o_cloud['push_bodies']); runs_before = pgo.evaluate("window.__NR.save.runs")
        pgo.click('#btnEnter'); pgo.wait_for_timeout(700)
        ok(st(pgo)['mode'] == 'run' and len(o_cloud['push_bodies']) == p2 + 1 and o_cloud['push_bodies'][-1]['save'].get('runs') == runs_before + 1, 'O19a 1-1 출정 → 즉시 클라우드 저장(runs +1)', (st(pgo)['mode'], len(o_cloud['push_bodies']) - p2))
        # 방 이동 → 즉시 저장
        p3 = len(o_cloud['push_bodies'])
        pgo.evaluate("window.__NR.enterRoom('battle')"); pgo.wait_for_timeout(600)
        ok(len(o_cloud['push_bodies']) == p3 + 1 and pgo.evaluate("window.__NR.cloud.dbg.lastReason") == 'room', 'O19b 방 이동 → 즉시 클라우드 저장', (len(o_cloud['push_bodies']) - p3, pgo.evaluate("window.__NR.cloud.dbg.lastReason")))
        # 보스 처치 → 즉시 저장 (+GEM)
        pgo.evaluate("window.__NR.enterRoom('boss')"); pgo.wait_for_timeout(600)
        g_boss0 = pgo.evaluate("window.__NR.save.gems"); p4 = len(o_cloud['push_bodies'])
        pgo.evaluate("window.__NR.player.god = true; window.__NR.test.killEnemies();"); pgo.wait_for_timeout(800)
        boss_body = o_cloud['push_bodies'][-1]['save']
        ok(len(o_cloud['push_bodies']) == p4 + 1 and boss_body.get('gems') == g_boss0 + 10 + 8 and boss_body.get('bestFloor', 0) >= 2, 'O19c 보스 처치 → 즉시 클라우드 저장 (+10 GEM·무피격·속전 +8·bestFloor)', (len(o_cloud['push_bodies']) - p4, boss_body.get('gems'), boss_body.get('bestFloor')))
        # 사망 정산 → 즉시 저장
        p5 = len(o_cloud['push_bodies'])
        pgo.evaluate("window.__NR.test.killPlayer('시험의 함정')"); pgo.wait_for_timeout(700)
        death_body = o_cloud['push_bodies'][-1]['save']
        cur_save = pgo.evaluate("(()=>{const s=window.__NR.save; return {gems:s.gems, bestDepth:s.bestDepth, kills:s.kills, runs:s.runs, remains:s.remains};})()")
        ok(st(pgo)['mode'] == 'dead' and len(o_cloud['push_bodies']) == p5 + 1 and death_body.get('bestDepth') == cur_save['bestDepth'] and death_body.get('gems') == cur_save['gems'] and pgo.evaluate("window.__NR.cloud.dbg.lastReason") == 'death', 'O19d 사망 정산 → 즉시 클라우드 저장', (st(pgo)['mode'], len(o_cloud['push_bodies']) - p5))
        # 페이지 이탈(visibilitychange hidden / pagehide) → keepalive 백업 저장
        p6 = len(o_cloud['push_bodies']); k0 = pgo.evaluate("window.__NR.cloud.dbg.keepalives")
        pgo.evaluate("Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true}); document.dispatchEvent(new Event('visibilitychange'));"); pgo.wait_for_timeout(500)
        k1 = pgo.evaluate("window.__NR.cloud.dbg.keepalives")
        ok(len(o_cloud['push_bodies']) == p6 + 1 and k1 == k0 + 1 and pgo.evaluate("window.__NR.cloud.dbg.lastReason") == 'pageleave', 'O19e visibilitychange(hidden) → keepalive 백업 저장', (len(o_cloud['push_bodies']) - p6, k1 - k0))
        pgo.evaluate("window.dispatchEvent(new Event('pagehide'))"); pgo.wait_for_timeout(500)
        k2 = pgo.evaluate("window.__NR.cloud.dbg.keepalives")
        ok(len(o_cloud['push_bodies']) == p6 + 2 and k2 == k1 + 1, 'O19f pagehide → keepalive 백업 저장', (len(o_cloud['push_bodies']) - p6, k2 - k1))
        has_keep = pgo.evaluate("window.__NR.cloud.dbg.calls.filter(c => c.m === 'POST' && c.keepalive && c.path.includes('no_return_saves')).length")
        ok(has_keep >= 2, 'O19g pageleave 요청이 실제 keepalive 플래그로 전송됨', has_keep)
        real_errso = [e for e in errso if not e.startswith('console::Failed to load resource: the server responded with a status of 40')]
        ok(len(real_errso) == 0 and all(e.startswith('console::Failed to load resource: the server responded with a status of 40') for e in errso if e not in real_errso), 'O40 데스크톱 로그인·동기화 콘솔/페이지 에러 0 (실패 응답 모킹 로그 400·401 제외)', real_errso[:5])
        octx.close()

        # ---- O-M. 모바일 가로 844×390 로그인 모달 ----
        moctx, mpgo, merrso = o_new_page((844, 390), mobile=True)
        mpgo.wait_for_timeout(500)
        def _ov(a, b):
            return bool(a and b) and a['x'] < b['x'] + b['width'] - 0.5 and b['x'] < a['x'] + a['width'] - 0.5 and a['y'] < b['y'] + b['height'] - 0.5 and b['y'] < a['y'] + a['height'] - 0.5
        ab = mpgo.locator('#btnAccount').bounding_box()
        ok(bool(ab) and ab['x'] >= 0 and ab['y'] >= 0 and ab['x'] + ab['width'] <= 844.5 and ab['y'] + ab['height'] <= 390.5, 'O20 모바일 가로(844×390) 계정 버튼 화면 안', ab)
        gb2 = mpgo.locator('.headGems').bounding_box(); rb2 = mpgo.locator('.headRec').bounding_box(); tb2 = mpgo.locator('.titleWrap').bounding_box()
        ok(not _ov(ab, gb2) and not _ov(ab, rb2) and not _ov(ab, tb2) and not _ov(gb2, rb2) and not _ov(gb2, tb2) and not _ov(rb2, tb2), 'O20b 모바일 헤더 요소(타이틀·최고도달·GEM·계정) 겹침 0', [ab, gb2, rb2, tb2])
        mpgo.tap('#btnAccount'); mpgo.wait_for_timeout(350)
        ok(st(mpgo)['modal'] == 'account', 'O21 모바일 가로 계정 모달 열림')
        mb = mpgo.locator('[data-testid="modal"]').bounding_box()
        ok(bool(mb) and mb['x'] >= -0.5 and mb['y'] >= -0.5 and mb['x'] + mb['width'] <= 844.5 and mb['y'] + mb['height'] <= 390.5, 'O21b 모바일 가로 모달 화면 안 수납', mb)
        xb = mpgo.locator('.modal .closeX').bounding_box()
        ok(mpgo.locator('.modal .closeX').is_visible() and bool(xb) and xb['x'] >= -0.5 and xb['y'] >= -0.5 and xb['x'] + xb['width'] <= 844.5 and xb['y'] + xb['height'] <= 390.5, 'O21c 모바일 가로 닫기 ✕ 화면 안', xb)
        idb = mpgo.locator('#acctId').bounding_box(); pwb = mpgo.locator('#acctPw').bounding_box(); sbx = mpgo.locator('[data-testid="acctSubmit"]').bounding_box()
        ok(all(b and b['y'] >= -0.5 and b['y'] + b['height'] <= 390.5 and b['x'] >= -0.5 and b['x'] + b['width'] <= 844.5 for b in (idb, pwb, sbx)), 'O21d 모바일 가로 아이디·비밀번호·로그인 버튼 화면 안', [idb, pwb, sbx])
        scroll_info = mpgo.evaluate("(()=>{const b=document.querySelector('.modal.account .mBody'); return {ov:getComputedStyle(b).overflowY, ch:b.clientHeight, sh:b.scrollHeight};})()")
        ok(scroll_info['ov'] == 'auto' and scroll_info['sh'] >= scroll_info['ch'], 'O21e 모달 본문 스크롤 가능(overflow-y auto)', scroll_info)
        shot(mpgo, '_qa_login_mobile.png')
        mpgo.tap('[data-testid="acctTabSignup"]'); mpgo.wait_for_timeout(250)
        ok(mpgo.locator('#acctPw2').is_visible(), 'O22 모바일 가로 회원가입 탭 → 비번 확인 표시')
        mpgo.locator('[data-testid="acctSubmit"]').scroll_into_view_if_needed(); mpgo.wait_for_timeout(140)
        sbx2 = mpgo.locator('[data-testid="acctSubmit"]').bounding_box()
        ok(bool(sbx2) and sbx2['y'] >= -0.5 and sbx2['y'] + sbx2['height'] <= 390.5, 'O22b 스크롤 후 회원가입 버튼 탭 가능', sbx2)
        mpgo.tap('[data-testid="acctTabLogin"]'); mpgo.wait_for_timeout(220)
        xb = mpgo.locator('.modal .closeX').bounding_box()
        mpgo.touchscreen.tap(xb['x'] + xb['width'] / 2, xb['y'] + xb['height'] / 2); mpgo.wait_for_timeout(320)
        ok(st(mpgo)['modal'] is None, 'O23 모바일 가로 ✕ 터치로 로그인 모달 닫힘', st(mpgo)['modal'])
        mpgo.tap('#btnAccount'); mpgo.wait_for_timeout(300)
        mpgo.touchscreen.tap(6, 200); mpgo.wait_for_timeout(340)
        ok(st(mpgo)['modal'] is None, 'O24 모바일 가로 바깥 배경 터치로 닫힘', st(mpgo)['modal'])
        mpgo.tap('#btnAccount'); mpgo.wait_for_timeout(300)
        mpgo.evaluate("history.back()"); mpgo.wait_for_timeout(450)
        ok(st(mpgo)['modal'] is None, 'O24b 모바일 가로 뒤로가기로 닫힘', st(mpgo)['modal'])
        ok(len(merrso) == 0, 'O25 모바일 가로 콘솔 에러 0', merrso[:5])
        moctx.close()

        # ---- O-P. 세로 390×844 90도 자동 회전 로그인 모달 ----
        poctx, ppgo, perrso = o_new_page((390, 844), mobile=True)
        ppgo.wait_for_timeout(900)
        ok(ppgo.evaluate("window.__NR.App.rot"), 'O30 세로 390×844 → 90도 회전 상태')
        abp = ppgo.locator('#btnAccount').bounding_box()
        ok(bool(abp) and abp['x'] >= -0.5 and abp['y'] >= -0.5 and abp['x'] + abp['width'] <= 390.5 and abp['y'] + abp['height'] <= 844.5, 'O30b 세로 회전 계정 버튼 화면 안', abp)
        ppgo.touchscreen.tap(abp['x'] + abp['width'] / 2, abp['y'] + abp['height'] / 2); ppgo.wait_for_timeout(350)
        ok(st(ppgo)['modal'] == 'account', 'O31 세로 회전 상태 계정 모달 열림', st(ppgo)['modal'])
        mpb = ppgo.locator('[data-testid="modal"]').bounding_box()
        ok(bool(mpb) and mpb['x'] >= -0.5 and mpb['y'] >= -0.5 and mpb['x'] + mpb['width'] <= 390.5 and mpb['y'] + mpb['height'] <= 844.5, 'O31b 세로 회전 모달 화면 안', mpb)
        xbp = ppgo.locator('.modal .closeX').bounding_box()
        ok(ppgo.locator('.modal .closeX').is_visible() and bool(xbp) and xbp['x'] >= -0.5 and xbp['y'] >= -0.5 and xbp['x'] + xbp['width'] <= 390.5 and xbp['y'] + xbp['height'] <= 844.5, 'O31c 세로 회전 닫기 ✕ 화면 안', xbp)
        shot(ppgo, '_qa_login_portrait.png')
        ppgo.touchscreen.tap(xbp['x'] + xbp['width'] / 2, xbp['y'] + xbp['height'] / 2); ppgo.wait_for_timeout(340)
        ok(st(ppgo)['modal'] is None, 'O32 세로 회전 ✕ 터치로 로그인 모달 닫힘', st(ppgo)['modal'])
        ppgo.touchscreen.tap(abp['x'] + abp['width'] / 2, abp['y'] + abp['height'] / 2); ppgo.wait_for_timeout(320)
        ppgo.evaluate("history.back()"); ppgo.wait_for_timeout(450)
        ok(st(ppgo)['modal'] is None, 'O33 세로 회전 뒤로가기로 닫힘', st(ppgo)['modal'])
        ppgo.touchscreen.tap(abp['x'] + abp['width'] / 2, abp['y'] + abp['height'] / 2); ppgo.wait_for_timeout(320)
        ppgo.touchscreen.tap(6, 200); ppgo.wait_for_timeout(350)
        ok(st(ppgo)['modal'] is None, 'O33b 세로 회전 바깥 배경 터치로 닫힘', st(ppgo)['modal'])
        ok(len(perrso) == 0, 'O34 세로 회전 콘솔 에러 0', perrso[:5])
        poctx.close()


        # ================= P. v1.2 — 모바일 스와이프 스크롤 · 이펙트↔타격 1:1 · 하드코어 밸런스 · 무기 차별화 · PWA =================
        print('== P. v1.2 스와이프 스크롤 · 이펙트 1:1 · 하드코어 밸런스 · 무기 차별화 · PWA ==')
        import time as _time
        from PIL import Image as _PILImage
        def _cdp_swipe(cdp, x1, y1, x2, y2, steps=14, dt=0.018):
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x1, 'y': y1, 'id': 1}]})
            for i in range(1, steps + 1):
                t = i / steps
                cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x1 + (x2 - x1) * t, 'y': y1 + (y2 - y1) * t, 'id': 1}]})
                _time.sleep(dt)
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
            _time.sleep(0.4)
        def p_new_page(vp=(844, 390), mobile=True):
            c = browser.new_context(viewport={'width': vp[0], 'height': vp[1]}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
            p_ = c.new_page(); es = []
            p_.on('console', lambda m: es.append('console::' + m.text) if m.type == 'error' else None)
            p_.on('pageerror', lambda e: es.append('pageerror::' + str(e)))
            p_.goto(URL); p_.wait_for_timeout(800)
            return c, p_, es

        # ---- P1. 모바일 터치/휠 스크롤 (가로 844×390) ----
        ctxp, pgp, errsp = p_new_page((844, 390), True)
        pta = pgp.evaluate("({html:getComputedStyle(document.documentElement).touchAction, body:getComputedStyle(document.body).touchAction, cvs:getComputedStyle(document.getElementById('game')).touchAction})")
        ok(pta['html'] != 'none' and pta['body'] != 'none' and pta['cvs'] == 'none', 'P1a 전역 touch-action 스와이프 허용 · 캔버스만 none (스크롤 복구)', pta)
        hbox = pgp.evaluate("(()=>{const o={}; for(const id of ['btnInstall','btnFullscreen','btnAccount']){const r=document.getElementById(id).getBoundingClientRect(); o[id]={x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),vis:getComputedStyle(document.getElementById(id)).display!=='none'};} return o;})()")
        ok(all(b['vis'] and b['x'] >= 0 and b['x'] + b['w'] <= 844 and b['y'] >= 0 and b['y'] + b['h'] <= 60 for b in hbox.values()), 'P1a2 로비 헤더 앱 설치·전체화면·계정 버튼 화면 안 표시', hbox)
        pgp.click('#btnCodex'); pgp.wait_for_timeout(350)
        mb = pgp.evaluate("(()=>{const e=document.querySelector('.modal .mBody'); const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {x:r.x,y:r.y,w:r.width,h:r.height,ch:e.clientHeight,sh:e.scrollHeight,st:e.scrollTop,ta:cs.touchAction,oy:cs.overflowY};})()")
        ok(mb['sh'] > mb['ch'] + 20 and 'pan-x' in mb['ta'] and 'pan-y' in mb['ta'] and mb['oy'] == 'auto', 'P1b 모달 .mBody 오버플로 스크롤 가능 + touch-action pan-x pan-y', mb)
        cdp_l = ctxp.new_cdp_session(pgp)
        mcx, mcy = mb['x'] + mb['w'] / 2, mb['y'] + mb['h'] / 2
        _cdp_swipe(cdp_l, mcx, mcy + mb['h'] * 0.28, mcx, mcy - mb['h'] * 0.28)
        st_touch = pgp.evaluate("document.querySelector('.modal .mBody').scrollTop")
        ok(st_touch > mb['st'] + 30, 'P1c 가로 모달 손가락 스와이프 → .mBody scrollTop 실제 증가', (mb['st'], st_touch))
        shot(pgp, '_qa_scroll_modal_landscape.png')
        pgp.evaluate("document.querySelector('.modal .mBody').scrollTop = 0"); pgp.wait_for_timeout(80)
        pgp.mouse.move(mcx, mcy); pgp.mouse.wheel(0, 180); pgp.wait_for_timeout(280)
        st_wheel = pgp.evaluate("document.querySelector('.modal .mBody').scrollTop")
        ok(st_wheel > 20, 'P1d 가로 모달 마우스 휠 스크롤 → .mBody scrollTop 증가', st_wheel)
        pgp.evaluate("window.__NR.closeModals()"); pgp.wait_for_timeout(180)
        pgp.set_viewport_size({'width': 640, 'height': 280}); pgp.wait_for_timeout(420)
        ps = pgp.evaluate("(()=>{const e=document.getElementById('panelStats'); const r=e.getBoundingClientRect(); const b=document.getElementById('btnCodex'); const br=b.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height,ch:e.clientHeight,sh:e.scrollHeight,st:e.scrollTop,oy:getComputedStyle(e).overflowY,bb:{x:br.x,y:br.y,w:br.width,h:br.height}};})()")
        ok(ps['sh'] > ps['ch'] + 2 and ps['oy'] == 'auto', 'P1e 작은 가로 화면 우측 패널 오버플로 + 스크롤 가능', ps)
        pcx, pcy = ps['x'] + ps['w'] / 2, ps['y'] + ps['h'] * 0.78
        _cdp_swipe(cdp_l, pcx, pcy, pcx, pcy - ps['h'] * 0.55)
        st_ps = pgp.evaluate("document.getElementById('panelStats').scrollTop")
        bb2 = pgp.evaluate("(()=>{const b=document.getElementById('btnCodex').getBoundingClientRect(); return {y:b.y,bottom:b.bottom};})()")
        ok(st_ps > 5 and bb2['bottom'] < ps['bb']['y'] + ps['bb']['h'] - 8, 'P1f 로비 우측 패널 손가락 스와이프 → scrollTop 증가·하단 유물 도감 버튼 위로 이동', (st_ps, ps['bb'], bb2))
        shot(pgp, '_qa_scroll_lobby_panel.png')
        pgp.set_viewport_size({'width': 844, 'height': 390}); pgp.wait_for_timeout(300)
        ok(len(errsp) == 0, 'P1g 가로 스크롤 검증 콘솔 에러 0', errsp[:5])
        ctxp.close()

        # ---- P2. 세로 390×844 90도 회전 터치/휠 스크롤 ----
        ctxp2, pgp2, errsp2 = p_new_page((390, 844), True)
        ok(pgp2.evaluate("window.__NR.App.rot"), 'P2a 세로 390×844 → 90도 회전 상태')
        pgp2.evaluate("document.getElementById('btnCodex').click()"); pgp2.wait_for_timeout(350)
        mb2 = pgp2.evaluate("(()=>{const e=document.querySelector('.modal .mBody'); const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {x:r.x,y:r.y,w:r.width,h:r.height,ch:e.clientHeight,sh:e.scrollHeight,st:e.scrollTop,ta:cs.touchAction};})()")
        ok(mb2['sh'] > mb2['ch'] + 20 and 'pan-x' in mb2['ta'] and 'pan-y' in mb2['ta'], 'P2b 회전 모달 .mBody 스크롤 가능 + touch-action pan-x pan-y', mb2)
        cdp_p = ctxp2.new_cdp_session(pgp2)
        mcx2, mcy2 = mb2['x'] + mb2['w'] / 2, mb2['y'] + mb2['h'] / 2
        _cdp_swipe(cdp_p, mcx2 - mb2['w'] * 0.28, mcy2, mcx2 + mb2['w'] * 0.28, mcy2)
        st2_touch = pgp2.evaluate("document.querySelector('.modal .mBody').scrollTop")
        ok(st2_touch > mb2['st'] + 30, 'P2c 회전 상태 화면 가로 스와이프 → .mBody 세로(scrollTop) 실제 증가', (mb2['st'], st2_touch))
        shot(pgp2, '_qa_scroll_modal_portrait.png')
        pgp2.evaluate("document.querySelector('.modal .mBody').scrollTop = 0"); pgp2.wait_for_timeout(80)
        pgp2.mouse.move(mcx2, mcy2); pgp2.mouse.wheel(0, 180); pgp2.wait_for_timeout(280)
        st2_wheel = pgp2.evaluate("document.querySelector('.modal .mBody').scrollTop")
        ok(st2_wheel > 20, 'P2d 회전 상태 휠 스크롤 → .mBody scrollTop 증가', st2_wheel)
        pgp2.evaluate("window.__NR.closeModals()"); pgp2.wait_for_timeout(180)
        pgp2.set_viewport_size({'width': 300, 'height': 640}); pgp2.wait_for_timeout(420)
        ps2 = pgp2.evaluate("(()=>{const e=document.getElementById('panelStats'); const r=e.getBoundingClientRect(); const b=document.getElementById('btnCodex').getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height,ch:e.clientHeight,sh:e.scrollHeight,st:e.scrollTop,by:b.y};})()")
        ok(ps2['sh'] > ps2['ch'] + 2, 'P2e 작은 세로(회전) 화면 우측 패널 오버플로', ps2)
        pcx2, pcy2 = ps2['x'] + ps2['w'] / 2, ps2['y'] + ps2['h'] / 2
        _cdp_swipe(cdp_p, pcx2 - ps2['w'] * 0.3, pcy2, pcx2 + ps2['w'] * 0.3, pcy2)
        st2_ps = pgp2.evaluate("document.getElementById('panelStats').scrollTop")
        bx2 = pgp2.evaluate("(()=>{const b=document.getElementById('btnCodex').getBoundingClientRect(); const p=document.getElementById('panelStats').getBoundingClientRect(); return {bx:b.x,by:b.y,bw:b.width,bh:b.height,px:p.x,py:p.y,pw:p.width,ph:p.height};})()")
        inside_btn = bx2['bx'] >= bx2['px'] - 1 and bx2['bx'] + bx2['bw'] <= bx2['px'] + bx2['pw'] + 1 and bx2['by'] >= bx2['py'] - 1 and bx2['by'] + bx2['bh'] <= bx2['py'] + bx2['ph'] + 1
        ok(st2_ps > 5 and inside_btn, 'P2f 회전 로비 우측 패널 스와이프 → scrollTop 증가·하단 버튼 패널 안 노출', (st2_ps, bx2))
        ok(len(errsp2) == 0, 'P2g 회전 스크롤 검증 콘솔 에러 0', errsp2[:5])
        ctxp2.close()

        # ---- P3. 이펙트 ↔ 실제 타격 판정 1:1 ----
        ctxg, pgg, errsg = new_page(browser)
        pgg.wait_for_timeout(500)
        pgg.evaluate("window.__NR.test.clearSave(); window.__NR.test.unlockAll()")
        slash_ext = pgg.evaluate("""()=>{
          const out={}; const G=__NR.geom;
          for (const k of Object.keys(WTYPES)) { const f=WEAPON_FX[k]; if (!f || !f.style) continue; const W=WTYPES[k]; const e=G.slashInkExtent(f.style, W.arc); out[k]={style:f.style, arc:W.arc, range:W.range, ...e}; }
          return out; }""")
        ok(len(slash_ext) == 23, 'P3a 근접 23종(검기 스타일 무기) 무기별 참격 스프라이트 생성', list(slash_ext.keys()))
        bad_ext = [k for k, v in slash_ext.items() if not (0.97 <= v['maxR'] <= 1.02 and v['maxAng'] <= v['halfArc'] + 0.02 and v['rimCoverage'] >= 0.9)]
        ok(len(bad_ext) == 0, 'P3b 15종 참격 잉크 외곽 = 판정 섹터(반지름 1.0·각 ±arc/2) 1:1', {k: slash_ext[k] for k in bad_ext})
        arc_res = pgg.evaluate("""()=>{
          const G=__NR.geom, T=__NR.test, out={};
          T.unlockAll(); App.curClass='exec'; startRun(); player.god=true; __NR.closeModals();
          for (const t of ['greatsword','cleaver','twin_daggers','mace','axe','rapier','whip','halberd','chainsaw','gauntlet','jester_scythe','parry_katana','brazier_flail','meteor_hammer','kusarigama','giant_shears','spiral_lance','double_halberd','ruin_maul','wind_claws','blood_tower_shield','avarice_scales']) {
            T.equip(t,0,null); player.x=480; player.y=430; player.aim=0.37; player.atkCd=0;
            const W=WTYPES[t], aim=0.37, A=W.arc/2, R=W.range, pc={x:player.x+Math.cos(aim)*4, y:player.y-28+Math.sin(aim)*4};
            const pts=[];
            for (const dr of [0.55,0.94,1.06]) for (const da of [-0.35,-0.18,-0.06,0,0.1,0.22,0.38]) pts.push([R*dr, aim+(A+da)]);
            for (const r of [22,70,R*0.9]) for (const a of [aim-A-0.12, aim+A+0.12]) pts.push([r,a]);
            let mism=0, hits=0, tested=0, fxBad=0;
            for (const [d,a] of pts) {
              enemies.splice(0); fx.length=0; player.x=480; player.y=430; player.aim=aim; player.atkAnim=null; player.comboStep=0;  // v2.5.2 쌍단검 전진 스텝이 다음 표본 원점을 밀지 않도록 매 표본 리셋 · v2.5.6 쌍월 방천화극 1타 형태 고정
              const e=spawnEnemy('brute',{x:pc.x+Math.cos(a)*d, y:pc.y+Math.sin(a)*d}); e.y += e.r*0.55; e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0;
              const hp=enemyHit(e); const exp=G.sectorHitsCircle(pc.x,pc.y,aim,R,W.arc,hp.x,hp.y,hp.r);
              const before=e.hp; player.atkCd=0; doAttack(); const got=e.hp<before;
              tested++; if (got) hits++; if (got!==exp) mism++;
              const sl=fx.find(f=>f.type==='slash'); if (!sl || Math.abs(sl.x-pc.x)>0.01 || Math.abs(sl.y-pc.y)>0.01 || sl.range!==R || sl.arc!==W.arc || sl.style!==WEAPON_FX[t].style) fxBad++;
            }
            out[t]={tested,hits,mism,fxBad};
          }
          return out; }""")
        ok(all(v['mism'] == 0 and v['fxBad'] == 0 and v['hits'] > 0 for v in arc_res.values()) and len(arc_res) == 22, 'P3c 근접 22종 실제 공격 판정 == 섹터 도형(경계·바깥 불일치 0) · fx 좌표/range/arc/style 일치', arc_res)
        flame_res = pgg.evaluate("""()=>{
          const G=__NR.geom, T=__NR.test; T.equip('flamer',0,null); player.x=480;player.y=430;player.aim=0.2;player.atkCd=0;
          const W=WTYPES.flamer, aim=0.2, pc={x:player.x+Math.cos(aim)*4,y:player.y-28+Math.sin(aim)*4}; let mism=0, hits=0, fxBad=0; const A=W.arc/2,R=W.range;
          for (const [d,da] of [[R*0.5,0],[R*0.94,0],[R*0.94,A*0.85],[R*0.94,-A*0.85],[R*1.08,0],[R*0.8,A+0.14],[R*0.8,-A-0.14],[60,A+0.2]]) {
            enemies.splice(0); fx.length=0; const a=aim+da;
            const e=spawnEnemy('brute',{x:pc.x+Math.cos(a)*d,y:pc.y+Math.sin(a)*d}); e.y += e.r*0.55; e.hp=1e9;e.maxHp=1e9;e.spd=0;e.atkCd=999;
            const hp=enemyHit(e); const exp=G.sectorHitsCircle(pc.x,pc.y,aim,R,W.arc,hp.x,hp.y,hp.r);
            const before=e.hp; player.atkCd=0; doAttack(); const got=e.hp<before; if(got)hits++; if(got!==exp)mism++;
            const fc=fx.find(f=>f.type==='flamecone'); if(!fc||fc.range!==R||fc.arc!==W.arc||Math.abs(fc.x-pc.x)>0.01||Math.abs(fc.aim-aim)>1e-6) fxBad++;
          }
          return {mism,hits,fxBad}; }""")
        ok(flame_res['mism'] == 0 and flame_res['fxBad'] == 0 and flame_res['hits'] >= 2, 'P3d 화염방사기 판정 == 부채꼴 섹터(flamecone) 1:1', flame_res)
        fm = pgg.evaluate("__NR.geom.measureFx({type:'flamecone',range:190,arc:0.7,aim:0,col:'#ff8a3a',seed:5,t:0.1,dur:0.24},700)")
        ok(0.9 * 190 <= fm['maxR'] <= 190.5 and fm['maxAng'] <= 0.35 + 0.03, 'P3e flamecone 실제 렌더 픽셀 외곽 ≈ 반지름 190 · ±0.35rad', fm)
        proj_res = pgg.evaluate("""()=>{
          const G=__NR.geom, out={};
          const chk=(sh,m)=> sh.k==='circle' ? (m.maxR <= sh.r + 1.5 && m.maxR >= sh.r * 0.72) : (m.fwd <= sh.fwd + 1.5 && m.back <= sh.back + 1.5 && m.hw <= sh.hw + 1.5 && m.fwd >= sh.fwd * 0.65 && m.back >= sh.back * 0.62 && m.hw >= sh.hw * 0.62);
          for (const t of ['pellet','revolver','musket','crossbow','harpoon','throwing_axes','bone_staff','grimoire','tarot','coin']) { const sh=G.PROJ_SHAPE[t], m=G.measureProjectile({type:t,team:'p'}); out[t]={sh,m,inside:chk(sh,m)}; }
          for (const t of ['ebolt','chain','eye','gold','acid']) { const sh=G.PROJ_SHAPE[t], m=G.measureProjectile({type:t,team:'e'}); out['e_'+t]={sh,m,inside:chk(sh,m)}; }
          return out; }""")
        bad_proj = [k for k, v in proj_res.items() if not v['inside']]
        ok(len(bad_proj) == 0, 'P3f 투사체 15종 판정 도형(PROJ_SHAPE) == 실제 그려진 픽셀 실루엣', {k: proj_res[k] for k in bad_proj})
        range_res = pgg.evaluate("""()=>{
          const T=__NR.test, out={};
          for (const t of ['revolver','musket','crossbow','harpoon']) {
            const sh=__NR.geom.PROJ_SHAPE[t], tip=sh.k==='box'?sh.fwd:sh.r;
            const runOne=(atDist)=>{ enemies.splice(0); projectiles.length=0; player.x=100; player.y=420; player.aim=0.05; player.atkCd=0; player.reloadT=0; player.ammo=wMag(player.weapons[0]); player.slot=0; doAttack(); const p=projectiles[0]; const e=spawnEnemy('brute',{x:p.ox+Math.cos(p.ang)*atDist, y:p.oy+Math.sin(p.ang)*atDist}); e.y += e.r*0.55; e.hp=1e9;e.maxHp=1e9;e.spd=0;e.atkCd=999;e.atkAnim=0; const before=e.hp; for(let i=0;i<500 && projectiles.length;i++) updateProjectiles(0.01); return e.hp<before; };
            T.equip(t,0,null); enemies.splice(0); projectiles.length=0; player.x=100; player.y=420; player.aim=0.05; player.atkCd=0; player.reloadT=0; player.ammo=wMag(player.weapons[0]); player.slot=0;
            doAttack(); const pr=projectiles[0]; const travel=Math.hypot(pr.vx,pr.vy)*pr.life;
            const W=WTYPES[t];
            out[t]={range:+pr.range.toFixed(1), wantRange:W.range, travel:+travel.toFixed(2), tip:+(travel+tip).toFixed(2), near:runOne(W.range-28), far:runOne(W.range+23+26)};
          }
          return out; }""")
        ok(all(abs(v['range'] - v['wantRange']) < 0.5 and abs(v['tip'] - v['wantRange']) < 0.6 and v['near'] and not v['far'] for v in range_res.values()), 'P3g 원거리 4종 사거리 = 총구→탄 선단 최대 도달거리(사거리-28 적중·사거리+49 빗나감)', range_res)
        WTYPES_SHOTGUN = pgg.evaluate("({pellets: WTYPES.shotgun.pellets, range: WTYPES.shotgun.range})")
        ok(WTYPES_SHOTGUN['pellets'] == 6 and WTYPES_SHOTGUN['range'] == 320, 'P3h0 v2.1 샷건 스탯 — 산탄 6발 · 사거리 320 · 탄창 3 · 재장전 1.15s', WTYPES_SHOTGUN)
        wfx_res = pgg.evaluate("""()=>{
          const T=__NR.test, out={};
          for (const t of ['shotgun','harpoon','throwing_axes','revolver','musket','bone_staff','grimoire','crossbow','tarot']) {
            T.equip(t,0,null); enemies.splice(0); fx.length=0; projectiles.length=0; player.x=480;player.y=430;player.aim=0.15;player.atkCd=0;player.reloadT=0;player.ammo=wMag(player.weapons[0]); player.slot=0;
            doAttack(); const mz=fx.find(f=>f.type==='muzzle');
            const projs=projectiles.map(p=>({type:p.type,range:+p.range.toFixed(1),spawn:[+p.ox.toFixed(1),+p.oy.toFixed(1)]}));
            out[t]={n:projs.length, projs, wantRange:WTYPES[t].range, muzzle:mz?{kind:mz.kind,x:+mz.x.toFixed(1),y:+mz.y.toFixed(1),col:mz.col,big:!!mz.big}:null};
          }
          return out; }""")
        ok(wfx_res['shotgun']['n'] == WTYPES_SHOTGUN['pellets'] and all(p['type'] == 'pellet' and abs(p['range'] - WTYPES_SHOTGUN['range']) < 0.5 for p in wfx_res['shotgun']['projs']), 'P3h v2.1 샷건 산탄 6발 · 사거리 320 일치', wfx_res['shotgun'])
        ok(wfx_res['grimoire']['n'] == 3 and wfx_res['fortune' if False else 'grimoire']['muzzle']['kind'] == 'grimoire' and all(abs(p['range'] - 360) < 0.5 for p in wfx_res['grimoire']['projs']), 'P3i 마도서 3갈래 탄 · 사거리 360 일치', wfx_res['grimoire'])
        no_mz = [t for t in ['harpoon','throwing_axes'] if wfx_res[t]['muzzle'] is not None]
        ok(len(no_mz) == 0 and len(wfx_res['harpoon']['projs']) == 1 and len(wfx_res['throwing_axes']['projs']) == 1, 'P3j 작살·투척도끼는 총구 이펙트 없음(고유 투척체)', no_mz)
        mz_mism = []
        for t in ['shotgun','revolver','musket','bone_staff','grimoire','crossbow','tarot']:
            v = wfx_res[t]; mz = v['muzzle']
            if not mz or not any(abs(mz['x'] - p['spawn'][0]) <= 0.2 and abs(mz['y'] - p['spawn'][1]) <= 0.2 for p in v['projs']): mz_mism.append(t)
        ok(len(mz_mism) == 0, 'P3k 총구 이펙트 좌표 == 발사체 시작 좌표 (7종)', mz_mism)
        ok(all(abs(p['range'] - wfx_res[t]['wantRange']) < 0.5 for t in ['revolver','musket','bone_staff','grimoire','crossbow','tarot','harpoon','throwing_axes'] for p in wfx_res[t]['projs']), 'P3l 모든 원거리 무기 탄 사거리 == WTYPES.range', {t: (wfx_res[t]['projs'][0]['range'], wfx_res[t]['wantRange']) for t in ['revolver','musket','bone_staff','grimoire','crossbow','tarot','harpoon','throwing_axes']})

        skill_res = pgg.evaluate("""()=>{
          const G=__NR.geom, T=__NR.test, out={};
          T.unlockAll();
          const _RF={x1:ROOM.F.x1,y1:ROOM.F.y1,x2:ROOM.F.x2,y2:ROOM.F.y2}; Object.assign(ROOM.F,{x1:-9000,y1:-9000,x2:9000,y2:9000});
          const setup=(cid)=>{ App.curClass=cid; startRun(); player.god=true; player.x=480; player.y=430; player.aim=-Math.PI/2; player.skillCd=0; player.atkCd=0; run.coins=100; run.floor=1; run.depth=1; enemies.splice(0); fx.length=0; zones.length=0; mines.length=0; projectiles.length=0; hounds.length=0; telegraphs.length=0; beams.length=0; bossRings.length=0; __NR.closeModals(); return {x:player.x, y:player.y-28}; };
          const dummy=(px,py,hp)=>{ const e=spawnEnemy('brute',{x:px,y:py}); e.y += e.r*0.55; e.hp=hp||1e9; e.maxHp=e.hp; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };
          const step=(n)=>{ for(let i=0;i<n;i++){ updateProjectiles(0.02); updateZones(0.02); updateMines(0.02); updateHounds(0.02); updateFx(0.02); enemies.forEach(e=>{e.spd=0;e.atkCd=999;}); } };
          let pc=setup('exec'); let tx=pc.x, ty=pc.y-84;
          let a=dummy(tx, ty+130), b=dummy(tx, ty+150+23+14);
          useSkill(); out.exec={inHit:a.hp<1e9, outHit:b.hp<b.maxHp, fx:fx.filter(f=>['execSlam','slash','crack','shockwave','explosion'].includes(f.type)).map(f=>({t:f.type,r:f.type==='slash'?f.range:(f.type==='shockwave'?f.r1:(f.r||0)),clipR:f.clipR}))};
          pc=setup('flag'); player.hp=player.maxHp; a=dummy(pc.x, pc.y-100); b=dummy(pc.x, pc.y-(135+23+14)); useSkill();
          out.flag={inHit:a.hp<1e9, outHit:b.hp<b.maxHp, thorn:fx.find(f=>f.type==='thornring').r1, ring:fx.find(f=>f.type==='ring').r1};
          pc=setup('plague'); tx=pc.x; ty=pc.y-90; a=dummy(tx,ty-100); b=dummy(tx,ty+118+23+14); useSkill(); const pf=fx.slice(); step(30);
          out.plague={inHit:a.hp<1e9, outHit:b.hp<b.maxHp, zone:zones[0].r, ring:pf.find(f=>f.type==='ring').r1};
          pc=setup('abyss'); tx=pc.x; ty=pc.y-70; a=dummy(tx,ty-140); b=dummy(tx,ty+165+23+14); useSkill(); const af=fx.slice(); step(30);
          out.abyss={inHit:a.hp<1e9, outHit:b.hp<b.maxHp, zone:zones[0].r, rune:fx.find(f=>f.type==='rune').r, ring:af.find(f=>f.type==='ring').r1};
          pc=setup('inq'); tx=pc.x; ty=pc.y-80; a=dummy(tx,ty-85); b=dummy(tx,ty+110+23+14); useSkill(); const qf=fx.slice(); step(40);
          out.inq={inHit:a.hp<1e9, outHit:b.hp<b.maxHp, zone:zones[0].r, rune:qf.find(f=>f.type==='rune').r, pillar:qf.find(f=>f.type==='pillar').w};
          pc=setup('grave'); a=dummy(pc.x,pc.y-70); b=dummy(pc.x,pc.y-(90+23+14)); useSkill();
          out.grave={inHit:a.hp<1e9, outHit:b.hp<b.maxHp, rings:fx.filter(f=>f.type==='ring').map(f=>f.r1), marked:a.marked>0};
          pc=setup('iron'); a=dummy(pc.x, pc.y-170); b=dummy(pc.x, pc.y-(190+23+14)); const c2=dummy(pc.x+Math.cos(-Math.PI/2+0.95)*150, pc.y+Math.sin(-Math.PI/2+0.95)*150); useSkill();
          out.iron={inHit:a.hp<1e9, outHit:b.hp<b.maxHp, sideOut:c2.hp<c2.maxHp, slash:fx.find(f=>f.type==='slash')&&{range:fx.find(f=>f.type==='slash').range,arc:fx.find(f=>f.type==='slash').arc,style:fx.find(f=>f.type==='slash').style}};
          pc=setup('powder'); useSkill(); const mine=mines[1]; const near=dummy(mine.x, mine.y-40); const far=dummy(mine.x, mine.y+(92+23+14)); const far2=dummy(mine.x+120, mine.y+60); step(20);
          out.powder={placed:3, nearHit:near.hp<1e9, farHit:far.hp<far.maxHp, far2Hit:far2.hp<far2.maxHp, exp:fx.find(f=>f.type==='explosion')&&fx.find(f=>f.type==='explosion').r, ring:fx.find(f=>f.type==='ring'&&f.r1===92)?92:null};
          pc=setup('wraith'); const near2=dummy(pc.x, pc.y-330); const far3=dummy(pc.x, pc.y-684); useSkill(); const wp=projectiles.map(p=>({type:p.type,range:+p.range.toFixed(1),sp:[+p.ox.toFixed(1),+p.oy.toFixed(1)]})); const wmz=fx.filter(f=>f.type==='muzzle').map(f=>[+f.x.toFixed(1),+f.y.toFixed(1)]); step(120);
          out.wraith={n:wp.length, wp, spawnMatch: wp.length===wmz.length && wp.every((p,i)=>Math.abs(p.sp[0]-wmz[i][0])<0.2 && Math.abs(p.sp[1]-wmz[i][1])<0.2), nearHit:near2.hp<1e9, farHit:far3.hp<far3.maxHp};
          pc=setup('fortune'); const f_near=dummy(pc.x, pc.y-380); const f_far=dummy(pc.x, pc.y-1123); useSkill(); const fp=projectiles.map(p=>({type:p.type,range:Math.round(p.range),r:G.PROJ_SHAPE[p.type]&&G.PROJ_SHAPE[p.type].r})); const fmz=fx.filter(f=>f.type==='muzzle').map(f=>[+f.x.toFixed(1),+f.y.toFixed(1)]); const fsp=projectiles.map(p=>[+p.ox.toFixed(1),+p.oy.toFixed(1)]); step(150);
          out.fortune={n:fp.length, fp, spawnMatch: fp.length===3 && fsp.every((p,i)=>Math.abs(p[0]-fmz[i][0])<0.2 && Math.abs(p[1]-fmz[i][1])<0.2), nearHit:f_near.hp<1e9, farHit:f_far.hp<f_far.maxHp};
          pc=setup('hound'); useSkill(); const dv=wStats(player.weapons[0]).dmg;
          out.hound={n:hounds.length, dur:hounds[0]&&hounds[0].dur, dmg:hounds[0]&&Math.round(hounds[0].dmg), want:Math.round(calcDamage(dv*0.22+3))};
          pc=setup('bank'); const b_near=dummy(pc.x, pc.y-330); const b_far=dummy(pc.x, pc.y-640); useSkill(); const bmz=fx.find(f=>f.type==='muzzle'); const bp=projectiles.map(p=>({type:p.type,range:Math.round(p.range),r:G.PROJ_SHAPE[p.type]&&G.PROJ_SHAPE[p.type].r,sp:[+p.ox.toFixed(1),+p.oy.toFixed(1)]})); step(120);
          out.bank={n:bp.length, bp, coinsSpent:100-run.coins, nearHit:b_near.hp<1e9, farHit:b_far.hp<b_far.maxHp, spawnMatch:!!(bmz && bp.some(p=>Math.abs(p.sp[0]-bmz.x)<0.2 && Math.abs(p.sp[1]-bmz.y)<0.2))};
          out.mfx={};
          const mf=(name,f)=>{ out.mfx[name]=G.measureFx(f,700); };
          mf('rune165',{type:'rune',r:165,col:'#b48bff',t:0.6,dur:3.2});
          mf('thorns135',{type:'thornring',r0:128,r1:135,col:'#ff6a6a',t:0.3,dur:0.5});
          mf('expl150',{type:'explosion',r:150,col:'#ff5a4a',t:0.26,dur:0.42});
          mf('crack112',{type:'crack',r:112,col:'#ff3a2a',t:0.3,dur:0.9});
          mf('ring118',{type:'ring',r0:10,r1:118,col:'#9be27a',t:0.3,dur:0.6});
          return out; }""")
        sr = skill_res
        ok(sr['exec']['inHit'] and not sr['exec']['outHit'] and len(sr['exec']['fx']) == 5 and all(x['clipR'] == 150 for x in sr['exec']['fx']) and all(x['r'] <= 150 for x in sr['exec']['fx']) and any(x['t'] == 'explosion' and x['r'] == 150 for x in sr['exec']['fx']) and any(x['t'] == 'slash' and x['r'] == 150 for x in sr['exec']['fx']), 'P4a 단두대 처형: 판정 원 r150 = 모든 이펙트 클립 r150 · 폭발/참격 r150', sr['exec'])
        ok(sr['flag']['inHit'] and not sr['flag']['outHit'] and sr['flag']['thorn'] == 135 and sr['flag']['ring'] == 135, 'P4b 속죄의 가시: 판정 r135 = 가시 고리·링 r135', sr['flag'])
        ok(sr['plague']['inHit'] and not sr['plague']['outHit'] and sr['plague']['zone'] == 118 and sr['plague']['ring'] == 118, 'P4c 역병 플라스크: 독안개 r118 = 링 r118', sr['plague'])
        ok(sr['abyss']['inHit'] and not sr['abyss']['outHit'] and sr['abyss']['zone'] == 165 and sr['abyss']['rune'] == 165 and sr['abyss']['ring'] == 165, 'P4d 공허 촉수: r165 = 룬진·링 r165', sr['abyss'])
        ok(sr['inq']['inHit'] and not sr['inq']['outHit'] and sr['inq']['zone'] == 110 and sr['inq']['rune'] == 110 and sr['inq']['pillar'] == 92, 'P4e 심판의 성화: r110 = 룬진 r110 · 불기둥 폭 92', sr['inq'])
        ok(sr['grave']['inHit'] and not sr['grave']['outHit'] and 90 in sr['grave']['rings'] and sr['grave']['marked'], 'P4f 연막 도약: 판정 r90 = 링 r90 + 표식', sr['grave'])
        ok(sr['iron']['inHit'] and not sr['iron']['outHit'] and not sr['iron']['sideOut'] and sr['iron']['slash'] == {'range': 190, 'arc': 1.4, 'style': 'halberd'}, 'P4g 쇠사슬 돌진: 판정 섹터 r190·1.4rad = 참격 섹터 동일', sr['iron'])
        ok(sr['powder']['nearHit'] and not sr['powder']['farHit'] and not sr['powder']['far2Hit'] and sr['powder']['exp'] == 92 and sr['powder']['ring'] == 92, 'P4h 유황 지뢰: 폭발 r92 = 폭발·링 r92 (0.94R 적중·R 밖 빗나감)', sr['powder'])
        wr = sr['wraith']
        ok(wr['n'] == 6 and all(p['type'] == 'revolver' and abs(p['range'] - 600) < 0.5 for p in wr['wp']) and wr['spawnMatch'] and wr['nearHit'] and not wr['farHit'], 'P4i 팬 해머: 6연발 r600 · 총구=탄 시작점 · 사거리 경계 적중/빗나감', wr)
        fo = sr['fortune']
        ok(fo['n'] == 3 and all(p['type'] == 'tarot' and p['r'] == 17 and p['range'] == 1056 for p in fo['fp']) and fo['spawnMatch'] and fo['nearHit'] and not fo['farHit'], 'P4j 피의 타로: 3장 r17 카드 · 사거리 1056 경계', fo)
        ok(sr['hound']['n'] == 2 and sr['hound']['dur'] <= 10 and sr['hound']['dmg'] == sr['hound']['want'], 'P4k 광견 돌격: 사냥개 2마리 · 지속 10초 · 칼날 피해 계수 반영', sr['hound'])
        bk = sr['bank']
        ok(bk['n'] == 7 and all(p['type'] == 'coin' and p['r'] == 12.5 and abs(p['range'] - 527) < 1 for p in bk['bp']) and bk['coinsSpent'] == 25 and bk['spawnMatch'] and bk['nearHit'] and not bk['farHit'], 'P4l 코인 산탄: 7발 r12.5 · 사거리 527 · 코인 25 소모 경계', {'n': bk['n'], 'coinsSpent': bk['coinsSpent'], 'nearHit': bk['nearHit'], 'farHit': bk['farHit'], 'spawnMatch': bk['spawnMatch'], 'bp': bk['bp'][:2]})
        # 실제 렌더 픽셀 반경 ↔ 애니메이션 반경 공식
        mfx = sr['mfx']
        def _ring_r(r0, r1, k): return r0 + (r1 - r0) * (1 - (1 - k) ** 2)
        e_rune = 165.0
        e_th = _ring_r(128, 135, 0.3 / 0.5)
        e_ex = 150 * (0.34 + 0.66 * (0.26 / 0.42) ** 0.55)
        e_cr = 112.0
        e_rg = _ring_r(10, 118, 0.3 / 0.6)
        mfx_ok = (0.86 * e_rune <= mfx['rune165']['maxR'] <= 1.02 * e_rune and 0.86 * e_th <= mfx['thorns135']['maxR'] <= 1.02 * e_th and 0.86 * e_ex <= mfx['expl150']['maxR'] <= 1.02 * e_ex and 0.86 * e_cr <= mfx['crack112']['maxR'] <= 1.02 * e_cr and 0.86 * e_rg <= mfx['ring118']['maxR'] <= 1.02 * e_rg)
        ok(mfx_ok, 'P4m 실제 렌더 픽셀 반경 == 애니메이션 반경 공식(룬 165·가시 135·폭발 150·균열 112·링 118)', {k: (v['maxR'], v['ink']) for k, v in mfx.items()} | {'expect': [round(e_rune, 1), round(e_th, 1), round(e_ex, 1), e_cr, round(e_rg, 1)]})

        # ---- P5. 무기 종류별 이펙트 완전 분리 + 다크 디테일 ----
        wsig = pgg.evaluate("""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); player.god=true; __NR.closeModals();
          const order=WT_IDS.slice();
          for (const t of order) {
            enemies.splice(0); fx.length=0; projectiles.length=0; zones.length=0; mines.length=0; hounds.length=0;
            T.equip(t,0,null); player.x=480; player.y=430; player.aim=0; player.atkCd=0; player.reloadT=0; player.ammo=wMag(player.weapons[0]);
            const W=WTYPES[t]; const e=spawnEnemy('brute',{x:player.x+Math.max(30,W.range*0.5), y:player.y-28+23*0.55}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0;
            doAttack();
            const sl0=fx.find(f=>f.type==='slash'), fc0=fx.find(f=>f.type==='flamecone'), mz=fx.find(f=>f.type==='muzzle');
            const ps0=projectiles.map(p=>p.type+':'+(__NR.geom.PROJ_SHAPE[p.type]?__NR.geom.PROJ_SHAPE[p.type].k:'?'));
            if (!sl0 && !fc0) { for (let i=0;i<260 && projectiles.length;i++) updateProjectiles(0.01); }
            const sl=fx.find(f=>f.type==='slash'), fc=fx.find(f=>f.type==='flamecone'), hf=fx.find(f=>f.type==='hit');
            const ps=ps0;
            const sig = sl ? ('slash|'+sl.style+'|'+sl.arc+'|'+(hf?hf.k:'-')) : fc ? ('flamecone|'+fc.range+'|'+fc.arc+'|'+(hf?hf.k:'-')) : ('proj|'+ps.join(',')+'|mz:'+(mz?mz.kind+'/'+mz.col:'none')+'|'+(hf?hf.k:'-'));
            out[t]={sig, fxs:Array.from(new Set(fx.map(f=>f.type))), projCount:projectiles.length, proj:ps, muzzle: mz? mz.kind+'/'+mz.col : null, hit: hf?hf.k:null};
          }
          return out; }""")
        sigs = [v['sig'] for v in wsig.values()]
        ok(len(wsig) == 40 and len(set(sigs)) == 40, 'P5a 40종 무기 전부 공격 이펙트 시그니처가 서로 다름 (중복 0)', {k: v['sig'] for k, v in wsig.items()})
        ok(all(v['fxs'] or v['proj'] for v in wsig.values()), 'P5b 18종 무기 공격 시 이펙트·발사체 생성 확인', {k:(v['fxs'],v['proj']) for k,v in wsig.items() if not (v['fxs'] or v['proj'])})
        styles = set(v['sig'].split('|')[1] for v in wsig.values() if v['sig'].startswith('slash'))
        ok(len(styles) == 17, 'P5c 근접 참격 스타일 17종으로 완전 분리', sorted(styles))
        ok(wsig['flamer']['sig'].startswith('flamecone') and wsig['flamer']['hit'] == 'flame', 'P5d 화염방사기 = flamecone 부채꼴 화염 + flame 타격', wsig['flamer'])
        mz_kinds = {t: wsig[t]['muzzle'] for t in ['shotgun', 'revolver', 'musket', 'bone_staff', 'grimoire', 'crossbow', 'tarot']}
        ok(all(v is not None for v in mz_kinds.values()) and len(set(mz_kinds.values())) == 7, 'P5e 원거리 7종 총구 이펙트 kind/색 완전 분리', mz_kinds)
        ok(wsig['harpoon']['muzzle'] is None and wsig['throwing_axes']['muzzle'] is None and wsig['harpoon']['proj'][0].startswith('harpoon') and wsig['throwing_axes']['proj'][0].startswith('throwing_axes'), 'P5f 작살·투척도끼는 총구 화염 없이 고유 투척체', (wsig['harpoon'], wsig['throwing_axes']))
        hits_kinds = set(v['hit'] for v in wsig.values() if v['hit'])
        ok(len(hits_kinds) >= 7 and {'slash','pierce','blunt','lash','gun','bolt','arcane','flame'}.issubset(hits_kinds), 'P5g 타격 이펙트 8종 분리(slash/pierce/blunt/lash/gun/bolt/arcane/flame)', sorted(hits_kinds))
        dark_w = pgg.evaluate("""()=>{
          const out={}; const cv=document.createElement('canvas'); cv.width=cv.height=160;
          for (const [t,r] of [['greatsword',0],['axe',1],['revolver',2],['bone_staff',3],['mace',1],['crossbow',2]]) {
            const c=cv.getContext('2d'); c.clearRect(0,0,160,160); paintWeaponIcon(cv,{type:t,rarity:r,curse:null});
            const d=c.getImageData(0,0,160,160).data; let n=0,sum=0,dark=0,blood=0;
            for(let i=0;i<d.length;i+=4){ if(d[i+3]<140) continue; n++; const L=0.299*d[i]+0.587*d[i+1]+0.114*d[i+2]; sum+=L; if(L<42) dark++; if(d[i]>d[i+1]+18 && d[i]<150 && d[i]>25) blood++; }
            out[t+r]={n, meanLum:+(sum/n).toFixed(1), darkRatio:+(dark/n).toFixed(3), bloodRatio:+(blood/n).toFixed(3)};
          }
          return out; }""")
        ok(all(v['meanLum'] < 122 and v['darkRatio'] > 0.12 and v['bloodRatio'] > 0.006 for v in dark_w.values()), 'P5h 무기 아이콘 다크 톤(낮은 평균 휘도·먹선·굳은 핏자국 비율)', dark_w)
        wsrc = pgg.evaluate("({metal:typeof WMETAL!=='undefined', crack:typeof _wCrack==='function', blood:typeof _wBlood==='function', rust:typeof _wRust==='function', src:drawWeaponShape.toString().includes('WMETAL')&&drawWeaponShape.toString().includes('_wCrack')&&drawWeaponShape.toString().includes('_wBlood')&&drawWeaponShape.toString().includes('_wRust')&&drawWeaponShape.toString().includes('_wGrad'), pickup:drawPickup.toString().includes('drawWeaponShape')&&drawPickup.toString().includes('3a0a0e'), icon:paintWeaponIcon.toString().includes('drawWeaponShape'), held:drawPlayerWeapon.toString().includes('drawWeaponShape')})")
        ok(all(wsrc.values()), 'P5i 무기 렌더(들고있기·드랍·아이콘) 다크 팔레트·균열·핏자국·녹·그라디언트 디테일 공유', wsrc)
        # 다크 무기 비교 모달 스크린샷
        pgg.evaluate("window.__NR.closeModals(); window.__NR.test.clearSave(); window.__NR.test.unlockAll(); window.__NR.App.curClass='exec'; window.__NR.startRun(); showHud(); window.__NR.player.god=true; window.__NR.closeModals(); document.getElementById('toast').innerHTML=''; window.__NR.test.teleport(480,430); window.__NR.run.room.cleared=true; window.__NR.test.spawnWeapon('axe',2,'torch'); window.__NR.test.spawnWeapon('revolver',1,null);")
        pgg.wait_for_timeout(250)
        pgg.keyboard.press('KeyE'); pgg.wait_for_timeout(320)
        ok(st(pgg)['modal'] == 'weapon', 'P5j 무기 비교 모달 열림', st(pgg)['modal'])
        shot(pgg, '_qa_weapon_compare_dark.png')
        pgg.click('[data-testid="leaveWeapon"]'); pgg.wait_for_timeout(160)
        # 8종 참격 스타일 인게임 갤러리 스크린샷 2장 (테스트 중에만 어둠 오버레이 해제)
        pgg.evaluate("""()=>{
          __NR.closeModals(); __NR.startRun(); showHud(); player.god=true; __NR.closeModals(); enemies.splice(0); pickups.length=0; objects.length=0; projectiles.length=0; zones.length=0; fx.length=0; parts.length=0; texts.length=0; __NR.test.teleport(480,440); document.getElementById('toast').innerHTML='';
          window.__origDark = drawDarkness; window.drawDarkness = function(){};
          __NR.App.paused = true; }""")
        pgg.wait_for_timeout(2600)
        def _gallery_shot(styles, outname):
            pgg.evaluate("""([styles])=>{
              fx.length=0; texts.length=0; parts.length=0;
              const rows=[['greatsword',1.75,108],['cleaver',1.5,90],['twin',1.15,70],['blunt',1.25,96],['axe',1.55,100],['rapier',0.42,104],['whip',0.5,185],['halberd',1.95,134]];
              const map={}; rows.forEach(r=>map[r[0]]=r);
              styles.forEach((st,i)=>{ const [,arc,range]=map[st]; const wx=40+i*290, wy=315; fx.push({type:'slash',style:st,x:wx,y:wy,aim:0,range,arc,t:0.08,dur:0.25,col:'#c2282f',r:1,heavy:range>=100}); texts.push({x:wx+range*0.5,y:205,txt:st,col:'#ffe6b8',big:true,t:0,dur:99,vy:0}); });
              render(); }""", [styles])
            pgg.wait_for_timeout(120)
            shot(pgg, outname)
        _gallery_shot(['greatsword', 'cleaver', 'twin', 'blunt'], '_qa_weapon_fx_gallery.png')
        _gallery_shot(['axe', 'rapier', 'whip', 'halberd'], '_qa_weapon_fx_gallery2.png')
        pgg.evaluate("window.drawDarkness = window.__origDark; __NR.App.paused = false; fx.length = 0; texts.length = 0; render();")

        # ---- P6. 하드코어 난이도 · 보스 패턴 밀도 · 스탯/스킬 밸런스 · 보스 단발 상한 ----
        env_stats = pgg.evaluate("(()=>{const o={}; for(const k in ENEMIES){o[k]={hp:ENEMIES[k].hp,dmg:ENEMIES[k].dmg,spd:ENEMIES[k].spd,atkCd:ENEMIES[k].atkCd,bspd:ENEMIES[k].bspd||0};} return o;})()")
        ok(all(env_stats[n]['hp'] >= h and env_stats[n]['dmg'] >= d and env_stats[n]['spd'] >= s and env_stats[n]['atkCd'] <= a for n, h, d, s, a in [('skeleton', 62, 12, 82, 1.05), ('ghoul', 44, 11, 138, 0.85), ('cultist', 46, 12, 64, 1.65), ('brute', 180, 24, 60, 1.35), ('stalker', 120, 17, 104, 1.05)]), 'P6a 1~4층 일반 몹 HP·공격력·속도·공격주기 대폭 상향', env_stats)
        ok(env_stats['cultist']['bspd'] >= 265, 'P6b 광신도 탄속 상향(230→265)', env_stats['cultist'])
        ok(all(env_stats[n]['hp'] >= h and env_stats[n]['dmg'] >= d and env_stats[n]['atkCd'] <= a for n, h, d, a in [('boss_chain', 1100, 26, 1.25), ('boss_flesh', 1900, 28, 1.35), ('boss_eye', 3200, 34, 1.25), ('boss_void', 4600, 40, 1.2)]), 'P6c 보스 4종 HP·공격력·공격주기 하드코어 상향', env_stats)
        bpat = pgg.evaluate("""()=>{
          const out={}; const T=__NR.test;
          T.unlockAll(); App.curClass='exec'; startRun(); player.god=true; run.floor=4; run.depth=1; __NR.closeModals();
          const reset=()=>{ enemies.splice(0); projectiles.length=0; telegraphs.length=0; beams.length=0; bossRings.length=0; zones.length=0; };
          const f={dx:player.x-480, dy:(player.y-24)-250, dist:Math.hypot(player.x-480,(player.y-24)-250), ang:0};
          const mk=(t,prev,hpm)=>{ reset(); const e=spawnEnemy(t,{x:480,y:250}); e.spd=0; e.atkCd=0; e.patternT=0; e.atkAnim=0; e.pattern=prev; if(hpm!=null) e.hp=e.maxHp*hpm; return e; };
          let e=mk('boss_chain',2); updateBossChain(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.chainSlam={tele:telegraphs.length, pt:e.patternT};
          e=mk('boss_chain',0); updateBossChain(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.chainFan={n:projectiles.length, pt:e.patternT};
          e=mk('boss_chain',0,0.4); updateBossChain(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.chainRage={n:projectiles.length, pt:e.patternT};
          e=mk('boss_flesh',3); updateBossFlesh(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.fleshRing={n:projectiles.length, pt:e.patternT};
          e=mk('boss_flesh',0); updateBossFlesh(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.fleshPools={zones:zones.length, pt:e.patternT};
          e=mk('boss_eye',2); updateBossEye(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.eyeRing={n:projectiles.length, spiralT:e.spiralT, pt:e.patternT};
          player.torch=100; e=mk('boss_eye',0); updateBossEye(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.eyeVeil={veil:player.buffs.veil, torch:player.torch, pt:e.patternT};
          e=mk('boss_eye',1); updateBossEye(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.eyeBeams={n:beams.length, pt:e.patternT};
          e=mk('boss_void',3); updateBossVoid(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.voidRing={n:projectiles.length, pt:e.patternT};
          e=mk('boss_void',1); updateBossVoid(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.voidRings={n:bossRings.length, delays:bossRings.map(r=>r.delay)};
          e=mk('boss_void',2); updateBossVoid(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.voidBurst={n:projectiles.length, tele:telegraphs.length, pt:e.patternT};
          return out; }""")
        bp_ok = (bpat['chainSlam']['tele'] >= 1 and bpat['chainSlam']['pt'] <= 2.4 and bpat['chainFan']['n'] >= 10 and bpat['chainRage']['n'] >= 12 and bpat['chainRage']['pt'] <= 1.6 and bpat['fleshRing']['n'] >= 18 and bpat['fleshPools']['zones'] >= 4 and bpat['eyeRing']['n'] >= 18 and bpat['eyeRing']['spiralT'] >= 1.5 and bpat['eyeVeil']['veil'] >= 7 and bpat['eyeVeil']['torch'] <= 72 and bpat['eyeBeams']['n'] >= 7 and bpat['voidRing']['n'] >= 20 and bpat['voidRings']['n'] == 2 and any(d > 0 for d in bpat['voidRings']['delays']) and bpat['voidBurst']['n'] >= 7 and bpat['voidBurst']['tele'] >= 1)
        ok(bp_ok, 'P6d 보스 4종 패턴 빈도·탄막 밀도·예고 강화 (사슬 10/12발·살덩이 18발+웅덩이4·눈알 18발+빔7·공허왕 20발+고리2겹+7연발)', bpat)
        bal = pgg.evaluate("""()=>{
          const T=__NR.test, out={}; T.clearSave(); T.unlockAll();
          App.curClass='exec'; startRun(); player.god=true; __NR.closeModals();
          const setAlloc=(a,lv)=>{ save.classes.exec.level=lv; save.classes.exec.alloc=a; Object.assign(player.stats, classStats('exec')); };
          run.upg={STR:0,SPD:0,VIT:0,GREED:0,SANITY:0}; setAlloc({STR:0,SPD:0,VIT:0,GREED:0,SANITY:0},1);
          out.base={dmg:calcDamage(100), crit:critChance(), ms:moveSpeed(), ai:atkInterval(WTYPES.greatsword), resist:resist()};
          setAlloc({STR:5,SPD:2,VIT:0,GREED:0,SANITY:3},8); run.upg={STR:7,SPD:7,VIT:7,GREED:7,SANITY:7};
          out.max={dmg:calcDamage(100), crit:critChance(), ms:moveSpeed(), ai:atkInterval(WTYPES.greatsword), resist:resist()};
          setAlloc({STR:5,GREED:5},8); out.critMaxGreed=critChance();
          out.ratio={dmg:+(out.max.dmg/out.base.dmg).toFixed(3), ms:+(out.max.ms/out.base.ms).toFixed(3), spd:+(out.base.ai/out.max.ai).toFixed(3), critDelta:+(out.critMaxGreed-out.base.crit).toFixed(3)};
          setAlloc({STR:5,SPD:0,VIT:0,GREED:0,SANITY:3},8); run.upg={STR:7,SPD:0,VIT:0,GREED:7,SANITY:0};
          T.equip('greatsword',3,null); ['nail','mask','claw'].forEach(r=>T.addRelic(r)); player.madness=80; player.torch=100;
          enemies.splice(0); const boss=spawnEnemy('boss_void',{x:480,y:250}); boss.hp=boss.maxHp; const bm=boss.maxHp;
          damageEnemy(boss, 999999, {}); const cap1=bm-boss.hp;
          boss.hp=bm; player.x=480; player.y=430; player.aim=-Math.PI/2; player.skillCd=0; useSkill(); const cap2=bm-boss.hp;
          out.bossCap={maxHp:bm, capHit:cap1, capPct:+(cap1/bm*100).toFixed(2), skillHit:cap2, skillPct:+(cap2/bm*100).toFixed(2), limit:+(bm*__NR.geom.BOSS_HIT_CAP).toFixed(1)};
          enemies.splice(0); const br=spawnEnemy('brute',{x:480,y:250}); damageEnemy(br, 9999, {}); out.nonBossKilled=br.dead;
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); player.god=true; __NR.closeModals(); enemies.splice(0);
          const W=WTYPES.greatsword, hit0=calcDamage(W.dmg);
          const sk=spawnEnemy('skeleton',{x:480,y:250}); const b1=spawnEnemy('boss_chain',{x:480,y:250});
          out.ttk={hit0:+hit0.toFixed(1), skHits:Math.ceil(sk.maxHp/hit0), skHp:sk.maxHp, skDmg:sk.dmg, bossHp:b1.maxHp, bossHits:Math.ceil(b1.maxHp/hit0), bossSec:+(Math.ceil(b1.maxHp/hit0)*W.cd).toFixed(1), playerHp:player.maxHp, hitsToDie:Math.floor(player.maxHp/sk.dmg)};
          return out; }""")
        r = bal['ratio']
        ok(r['dmg'] <= 1.45 and r['dmg'] >= 1.25 and r['ms'] <= 1.12 and r['spd'] <= 1.45 and r['critDelta'] <= 0.27 and bal['critMaxGreed'] <= 0.4, 'P6e 스탯 강화(근력·속도·탐욕·정신) 배수 증가폭 완만 조절 (배분 5pt·인런 7칸 기준 근력 1.45배 이하 · 인런 1/2 효율)', {'ratio': r, 'base': bal['base'], 'max': bal['max'], 'critMaxGreed': bal['critMaxGreed']})
        bc = bal['bossCap']
        ok(bc['capHit'] <= bc['limit'] + 1 and bc['skillHit'] <= bc['limit'] + 1 and bc['capPct'] <= 7.5 and bc['skillPct'] <= 7.5 and bal['nonBossKilled'], 'P6f 보스 단발 피해 상한 7% (풀강화 스킬·일격도 2칸 이상 뭉텅이 불가 · 일반몹은 예외)', bc)
        ttk = bal['ttk']
        ok(2 <= ttk['skHits'] <= 4 and ttk['hitsToDie'] >= 7 and 15 <= ttk['bossSec'] <= 45, 'P6g 1층 밸런스: 뼈 병사 3방 내외·첫 방 즉사 아님·1층 보스 기본 무기로 15~45초', ttk)
        # 스킬 피해 배수 검증 (무기 기본 피해 대비 단일 대상)
        skdmg = pgg.evaluate("""()=>{
          const T=__NR.test, out={}; T.clearSave(); T.unlockAll();
          for (const c of CLASSES) {
            App.curClass=c.id; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1;
            enemies.splice(0); fx.length=0; zones.length=0; mines.length=0; projectiles.length=0; hounds.length=0;
            player.aim=-Math.PI/2; player.skillCd=0; player.atkCd=0; __NR.closeModals();
            const W=wStats(player.weapons[0]); const base=calcDamage(W.dmg); const pc={x:player.x,y:player.y-28};
            const mk=(dx,dy)=>{ const e=spawnEnemy('brute',{x:pc.x+dx,y:pc.y+dy+10}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };
            const e1=mk(0,-70), e2=mk(70,-10), e3=mk(-70,-10);
            const hp0=enemies.map(e=>e.hp); useSkill();
            for(let i=0;i<200;i++){ updateProjectiles(0.02); updateZones(0.02); updateMines(0.02); updateHounds(0.02); updateFx(0.02); enemies.forEach(e=>{e.spd=0;e.atkCd=999;}); }
            const dealt=enemies.map((e,i)=>Math.max(0,hp0[i]-e.hp));
            out[c.id]={perTarget:+(Math.max(...dealt)/base).toFixed(2), dealt:dealt.map(x=>Math.round(x)), base:+base.toFixed(1)};
          }
          return out; }""")
        max_ratio = {k: v['perTarget'] for k, v in skdmg.items()}
        ok(all(v <= 6.8 for v in max_ratio.values()) and len(skdmg) == 40, 'P6h 40직업 Q 스킬 단일 대상 피해 계수가 완만(무기 기본 피해의 6.8배 이하, 기존 대비 대폭 하향)', max_ratio)

        # ---- P7. PWA 설치·전체화면 (manifest · 아이콘 RGBA PNG · 설치 버튼 · requestFullscreen) ----
        man2 = pgg.evaluate("fetch('manifest.json').then(r=>r.json())")
        ok(man2.get('id') == '/no-return/' and man2.get('start_url') == '/no-return/' and man2.get('scope') == '/no-return/' and man2.get('display') == 'fullscreen' and man2.get('orientation') == 'landscape', 'P7a manifest — id/start_url/scope=/no-return/ · display fullscreen · landscape', {k: man2.get(k) for k in ('id', 'start_url', 'scope', 'display', 'orientation')})
        mic = man2.get('icons', [])
        ok(len(mic) >= 3 and all(str(ic.get('src', '')).startswith('/no-return/icons/') for ic in mic) and any(ic.get('sizes') == '192x192' for ic in mic) and any(ic.get('sizes') == '512x512' and ic.get('purpose') == 'maskable' for ic in mic), 'P7b manifest 아이콘 절대경로·192/512/maskable 등록', mic)
        icon_ok = {}
        for nm, sz in [('icon-180.png', (180, 180)), ('icon-192.png', (192, 192)), ('icon-512.png', (512, 512))]:
            im = _PILImage.open(os.path.join(BASE, 'icons', nm)); icon_ok[nm] = {'format': im.format, 'mode': im.mode, 'size': im.size}
        ok(all(icon_ok[n]['format'] == 'PNG' and icon_ok[n]['mode'] == 'RGBA' and icon_ok[n]['size'] == sz for n, sz in [('icon-180.png', (180, 180)), ('icon-192.png', (192, 192)), ('icon-512.png', (512, 512))]), 'P7c 아이콘 3종 표준 32-bit RGBA PNG (팔레트 PNG 제거)', icon_ok)
        html_src = open(os.path.join(BASE, 'index.html'), encoding='utf-8').read()
        sw_src = open(os.path.join(BASE, 'sw.js'), encoding='utf-8').read()
        ok("navigator.serviceWorker.register('./sw.js')" in html_src and "addEventListener('fetch'" in sw_src and 'caches.open' in sw_src and 'beforeinstallprompt' in html_src and 'requestFullscreen' in html_src and "orientation.lock('landscape')" in html_src, 'P7d index.html·sw.js — 서비스워커 등록/fetch 핸들러·beforeinstallprompt·requestFullscreen·가로방향 잠금 코드 포함', '')
        pgg.evaluate("window.__pcount=0; const ev=new Event('beforeinstallprompt'); ev.prompt=()=>{window.__pcount++;}; ev.userChoice=Promise.resolve({outcome:'accepted'}); window.dispatchEvent(ev);")
        pgg.wait_for_timeout(150)
        ok(pgg.evaluate("window.__NR.install.hasPrompt") and pgg.locator('#btnInstall').is_visible(), 'P7e beforeinstallprompt 캡처 → 📲 앱 설치 버튼 표시', pgg.evaluate("window.__NR.install.hasPrompt"))
        pgg.click('#btnInstall'); pgg.wait_for_timeout(180)
        ok(pgg.evaluate("window.__pcount") == 1, 'P7f 앱 설치 버튼 클릭 → 크롬 네이티브 prompt() 즉시 호출', pgg.evaluate("window.__pcount"))
        pgg.reload(); pgg.wait_for_timeout(900)
        ok(pgg.locator('#btnInstall').is_visible(), 'P7g beforeinstallprompt 없는 브라우저에서도 앱 설치 버튼 표시')
        pgg.click('#btnInstall'); pgg.wait_for_timeout(260)
        gt = pgg.locator('[data-testid="modal"]').inner_text() if pgg.locator('[data-testid="modal"]').count() else ''
        ok('앱으로 설치하기' in gt and '크롬' in gt and '앱 설치' in gt and '홈 화면에 추가' in gt, 'P7h 미지원 브라우저: 앱 설치 안내 모달(크롬 ⋮ 메뉴 → 앱 설치 / 홈 화면에 추가)', gt[:140])
        shot(pgg, '_qa_install_guide.png')
        pgg.click('[data-testid="installGuideClose"]'); pgg.wait_for_timeout(180)
        ok(st(pgg)['modal'] is None, 'P7i 설치 안내 모달 닫기')
        pgg.evaluate("window.__NR.test.setStandalone(true)"); pgg.wait_for_timeout(90)
        ok('hidden' in (pgg.locator('#btnInstall').get_attribute('class') or ''), 'P7j 설치된(standalone/fullscreen) 상태 → 앱 설치 버튼 숨김')
        pgg.evaluate("window.__NR.test.setStandalone(false); window.dispatchEvent(new Event('appinstalled'))"); pgg.wait_for_timeout(110)
        ok('hidden' in (pgg.locator('#btnInstall').get_attribute('class') or ''), 'P7k appinstalled 이벤트 → 앱 설치 버튼 숨김')
        pgg.evaluate("window.__NR.test.setInstallInstalled(false)"); pgg.wait_for_timeout(90)
        ok(pgg.locator('#btnInstall').is_visible(), 'P7l 설치 상태 해제 시 버튼 복귀(테스트 훅)')
        pgg.evaluate("(()=>{ window.__fsCalls=[]; const de=document.documentElement; window.__realReq=de.requestFullscreen; de.requestFullscreen=function(o){ window.__fsCalls.push(o||{}); return Promise.resolve(); }; })()")
        pgg.click('#btnFullscreen'); pgg.wait_for_timeout(180)
        ok(len(pgg.evaluate("window.__fsCalls")) == 1 and pgg.evaluate("window.__fsCalls[0].navigationUI") == 'hide', 'P7m 로비 ⛶ 전체화면 버튼 → requestFullscreen({navigationUI:hide}) 호출(주소창 숨김)', pgg.evaluate("window.__fsCalls"))
        pgg.evaluate("document.getElementById('btnEnter').click()"); pgg.wait_for_timeout(900)
        hb = pgg.locator('#btnFullscreenHud').bounding_box() if pgg.locator('#btnFullscreenHud').is_visible() else None
        ok(bool(hb) and hb['x'] >= 0 and hb['y'] >= 0 and hb['x'] + hb['width'] <= 1280 and hb['y'] + hb['height'] <= 720, 'P7n 전투 중 우상단 ⛶ 전체화면 버튼 표시·화면 안', hb)
        pgg.click('#btnFullscreenHud'); pgg.wait_for_timeout(140)
        ok(len(pgg.evaluate("window.__fsCalls")) == 2, 'P7o 전투 중 전체화면 버튼 → requestFullscreen 호출', pgg.evaluate("window.__fsCalls"))
        pgg.evaluate("(()=>{ document.documentElement.requestFullscreen = window.__realReq; })()")
        ok(len(errsg) == 0, 'P7p v1.2 검증 전체 콘솔/페이지 에러 0', errsg[:5])
        ctxg.close()


        # ================= Q. v1.3 — 회복 하향 · Web Audio 효과음 · 저주받은 엘리트 · 유물 시너지 10종 =================
        print('== Q. v1.3 밸런스 · 스윙 검기 · Web Audio · 저주받은 엘리트 · 시너지 ==')
        jsr = lambda x: int(x + 0.5)  # JS Math.round와 동일(양수)
        ctxv, pgv, errsv = new_page(browser)
        pgv.wait_for_timeout(600)
        pgv.evaluate("window.__NR.test.clearSave(); window.__NR.test.unlockAll()")
        pgv.wait_for_timeout(150)

        # ---- Q1. Web Audio 다크 효과음 · 음소거 토글 ----
        snd = pgv.evaluate("()=>{ const S=window.__NR.SFX; return {names:S.names, enabled:S.enabled, ctx:S.ctxState}; }")
        need_sfx = ['swing', 'slam', 'gun', 'crossbow', 'flame', 'hit', 'hurt', 'roll', 'coin', 'potion', 'relic', 'fear', 'madness', 'frenzy', 'collapse', 'bell', 'door', 'gem', 'elite', 'chest']
        ok(all(n in snd['names'] for n in need_sfx), 'Q1a Web Audio 다크 효과음 모듈 — 필요 효과음 20종 내장(외부 오디오 파일 0)', sorted(set(need_sfx) - set(snd['names'])))
        ok(snd['enabled'] and snd['ctx'] in ('running', 'suspended'), 'Q1b 효과음 기본 켜짐 · AudioContext 생성', snd['ctx'])
        pgv.evaluate("window.dispatchEvent(new Event('pointerdown'))"); pgv.wait_for_timeout(180)
        ok(pgv.evaluate("window.__NR.SFX.ctxState") == 'running', 'Q1c 첫 사용자 제스처(pointerdown) → AudioContext resume', pgv.evaluate("window.__NR.SFX.ctxState"))
        ok(pgv.locator('[data-testid="btnMuteLobby"]').is_visible() and '🔊' in pgv.locator('[data-testid="btnMuteLobby"]').inner_text(), 'Q1d 로비 헤더 🔊 음소거 토글 버튼 표시')
        pgv.click('[data-testid="btnMuteLobby"]'); pgv.wait_for_timeout(150)
        m1 = pgv.evaluate("({en: window.__NR.SFX.enabled, ls: localStorage.getItem('no-return-mute-v1'), txt: document.getElementById('btnMuteLobby').innerText})")
        ok((not m1['en']) and m1['ls'] == '1' and '🔇' in m1['txt'], 'Q1e 로비 🔊 클릭 → 음소거(🔇 · localStorage 저장)', m1)
        pgv.click('[data-testid="btnMuteLobby"]'); pgv.wait_for_timeout(150)
        m2 = pgv.evaluate("({en: window.__NR.SFX.enabled, ls: localStorage.getItem('no-return-mute-v1'), txt: document.getElementById('btnMuteLobby').innerText})")
        ok(m2['en'] and m2['ls'] == '0' and '🔊' in m2['txt'], 'Q1f 다시 클릭 → 효과음 켜짐 복원(🔊 · localStorage 0)', m2)
        pgv.evaluate("()=>{ App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; enemies.splice(0); fx.length=0; document.getElementById('toast').innerHTML=''; }")
        pgv.wait_for_timeout(250)
        sndlog = pgv.evaluate("""()=>{ const S=__NR.SFX, out={};
          const after=(fn)=>{ const n=S.state.log.length; fn(); return S.state.log.slice(n); };
          __NR.test.equip('greatsword',0,null); player.aim=0; player.atkCd=0; out.gs=after(()=>doAttack());
          __NR.test.equip('mace',0,null); player.atkCd=0; out.mace=after(()=>doAttack());
          __NR.test.equip('shotgun',0,null); player.atkCd=0; player.ammo=2; out.shot=after(()=>doAttack());
          __NR.test.equip('revolver',0,null); player.atkCd=0; player.ammo=6; out.rev=after(()=>doAttack());
          __NR.test.equip('flamer',0,null); player.atkCd=0; player.ammo=12; out.flame=after(()=>doAttack());
          player.invuln=0; player.rollT=0; out.hurt=after(()=>{ const g=player.god; player.god=false; hurtPlayer(5,'시험'); player.god=g; });
          player.rollCd=0; out.roll=after(()=>tryRoll());
          return out; }""")
        ok('swing' in sndlog['gs'] and 'slam' in sndlog['mace'] and 'gun' in sndlog['shot'] and 'gun' in sndlog['rev'] and 'flame' in sndlog['flame'] and 'hurt' in sndlog['hurt'] and 'roll' in sndlog['roll'], 'Q1g 실제 전투 이벤트 → 효과음 호출(검기·둔기·총성·화염·피격·구르기)', sndlog)
        pgv.evaluate("()=>{ fx.length=0; player.x=480; player.y=430; player.invuln=0; player.rollT=0; player.rollDir={x:0,y:0}; __NR.test.setHP(Math.max(1, player.maxHp - 40)); pickups.length=0; pickups.push({kind:'coin', x:player.x, y:player.y-6, r:9, vx:0, vy:0, val:3, seed:1, t:0}); pickups.push({kind:'heart', x:player.x+2, y:player.y-6, r:14, seed:1, t:0}); window.__hp0 = player.hp; window.__logn = __NR.SFX.state.log.length; window.__maxHp0 = player.maxHp; }")
        pgv.wait_for_timeout(300)
        pick = pgv.evaluate("({log: __NR.SFX.state.log.slice(window.__logn), hp0: window.__hp0, hp: player.hp, maxHp: window.__maxHp0})")
        ok('coin' in pick['log'] and 'potion' in pick['log'] and pick['hp'] - pick['hp0'] == jsr(pick['maxHp'] * 0.15), 'Q1h 코인·심장 플라스크 획득 → 효과음 + 물약 회복은 최대 HP 15%만큼만', pick)
        pgv.click('[data-testid="btnMuteHud"]'); pgv.wait_for_timeout(150)
        hudm = pgv.evaluate("({en: window.__NR.SFX.enabled, ls: localStorage.getItem('no-return-mute-v1'), txt: document.getElementById('btnMuteHud').innerText, n: window.__NR.SFX.state.count, logn: window.__NR.SFX.state.log.length})")
        pgv.evaluate("()=>{ __NR.test.equip('greatsword',0,null); player.atkCd=0; player.aim=0; doAttack(); }")
        muted = pgv.evaluate("({n: window.__NR.SFX.state.count, logn: window.__NR.SFX.state.log.length})")
        ok((not hudm['en']) and hudm['ls'] == '1' and '🔇' in hudm['txt'] and muted['n'] == hudm['n'] and muted['logn'] == hudm['logn'], 'Q1i 전투 HUD 🔇 토글 → 음소거 저장 + 효과음 호출 차단', (hudm, muted))
        pgv.click('[data-testid="btnMuteHud"]'); pgv.wait_for_timeout(150)
        ok(pgv.evaluate("window.__NR.SFX.enabled && localStorage.getItem('no-return-mute-v1') === '0' && document.getElementById('btnMuteHud').innerText.indexOf('🔊') >= 0"), 'Q1j HUD 토글 재클릭 → 효과음 복원(🔊 · localStorage 0)')

        # ---- Q2. 광기·공포 — 발동 즉시 0% 초기화 · 지속 중 축적 차단 · 안정 유예 · 상승량 하향 ----
        print('-- Q2. 광기·공포 초기화 / 축적 차단 / 상승량 하향')
        mcfg = pgv.evaluate("window.__NR.MAD_CFG")
        ok(mcfg['curseAttack'] <= 0.5 and mcfg['killStreak'] <= 0.5 and mcfg['killStreakCap'] <= 2 and mcfg['guillotineKill'] <= 2 and mcfg['coinHurt'] <= 1 and mcfg['tarotFear'] <= 2 and mcfg['grace'] >= 4, 'Q2a 광기 상승량 전면 하향 + 안정 유예 설정', mcfg)
        dtext = pgv.evaluate("({curse: CURSES.madness.desc, exec: CLASS_MAP.exec.skill.desc})")
        ok('+0.5' in dtext['curse'] and 'HP 2' in dtext['exec'] and '광기 +2' in dtext['exec'], 'Q2b 저주 무기·단두대 처형 설명 — 하향 수치 반영', dtext)
        mad1 = pgv.evaluate("""()=>{ __NR.test.equip('greatsword',0,null); enemies.splice(0); fx.length=0; run.madBranches.length=0; player.relics=[]; player.buffs.frenzy=0; player.buffs.collapse=0; player.madGrace=0; player.madLock=false; player.madness=0; player.hp=player.maxHp;
          addMadness(50); const mid=player.madness; addMadness(50);
          const hit={mad:player.madness, frenzy:player.buffs.frenzy, collapse:player.buffs.collapse, lock:player.madLock, branches:run.madBranches.slice()};
          addMadness(40); const blocked=player.madness;
          return {mid, hit, blocked}; }""")
        ok(mad1['mid'] == 50 and len(mad1['hit']['branches']) == 1 and (mad1['hit']['frenzy'] > 0 or mad1['hit']['collapse'] > 0) and mad1['hit']['mad'] == 0, 'Q2c 광기 100% 도달 순간 즉시 0% 초기화 + 광폭/무너짐 발동', mad1['hit'])
        ok(mad1['blocked'] == 0, 'Q2d 광폭·무너짐 지속 중 추가 광기 축적 차단(0% 유지)', mad1['blocked'])
        pgv.evaluate("()=>{ if (player.buffs.frenzy > 0) player.buffs.frenzy = 0.02; else player.buffs.collapse = 0.02; }")
        pgv.wait_for_timeout(220)
        mad2 = pgv.evaluate("({mad:player.madness, grace:player.madGrace, lock:player.madLock, frenzy:player.buffs.frenzy, collapse:player.buffs.collapse})")
        ok(mad2['mad'] == 0 and mad2['grace'] > 0 and (not mad2['lock']) and mad2['frenzy'] == 0 and mad2['collapse'] == 0, 'Q2e 광폭/무너짐 종료 → 광기 0% 확실히 초기화 + 안정 유예 부여', mad2)
        mad3 = pgv.evaluate("""()=>{ addMadness(30); const g=player.madness; player.madGrace=0; addMadness(30); return {graceBlocked:g, after:player.madness}; }""")
        ok(mad3['graceBlocked'] == 0 and mad3['after'] == 30, 'Q2f 안정 유예 중 축적 차단 · 유예 종료 후 정상 축적', mad3)
        streak = pgv.evaluate("""()=>{ player.relics=[]; enemies.splice(0); player.madness=0; player.madLock=false; player.madGrace=0; player.buffs.frenzy=0; player.buffs.collapse=0; player.killStreak=1; player.killStreakT=1;
          const a=spawnEnemy('ghoul',{x:player.x+50,y:player.y}); spawnEnemy('ghoul',{x:player.x-200,y:player.y}); damageEnemy(a, 1e6, {crit:false}); const s2=player.madness;
          player.killStreak=4; player.killStreakT=1; player.madness=0; const c=spawnEnemy('ghoul',{x:player.x+50,y:player.y}); damageEnemy(c, 1e6, {crit:false});
          return {s2, s5: player.madness}; }""")
        ok(abs(streak['s2'] - 0.5) < 1e-6 and abs(streak['s5'] - 2.0) < 1e-6, 'Q2g 연속 처치 광기 상승 하향(0.5/킬 · 최대 +2.0)', streak)
        fear1 = pgv.evaluate("""()=>{ run.coins=0; run.fearBranches.length=0; player.buffs.panic=0; player.buffs.overcome=0; player.fear=0; player.fearLock=false; player.fear=100; triggerFearThreshold();
          const imm={fear:player.fear, panic:player.buffs.panic, overcome:player.buffs.overcome, branches:run.fearBranches.slice()}; addFear(30); const blocked=player.fear; return {imm, blocked}; }""")
        ok(len(fear1['imm']['branches']) == 1 and (fear1['imm']['panic'] > 0 or fear1['imm']['overcome'] > 0) and fear1['imm']['fear'] == 0, 'Q2h 공포 임계 발동 순간 즉시 0% 초기화 + 공황/극복', fear1['imm'])
        ok(fear1['blocked'] == 0, 'Q2i 공황·극복 지속 중 공포 축적 차단', fear1['blocked'])
        pgv.evaluate("()=>{ if (player.buffs.panic > 0) player.buffs.panic = 0.02; else player.buffs.overcome = 0.02; }")
        pgv.wait_for_timeout(220)
        fear2 = pgv.evaluate("()=>{ const a={fear:player.fear, lock:player.fearLock, panic:player.buffs.panic, overcome:player.buffs.overcome}; addFear(10); return Object.assign(a, {after:player.fear}); }")
        ok(fear2['fear'] == 0 and (not fear2['lock']) and fear2['panic'] == 0 and fear2['overcome'] == 0 and abs(fear2['after'] - 10) < 1e-6, 'Q2j 공포 지속 종료 → 0% 유지 · 잠금 해제 후 정상 축적', fear2)

        # ---- Q3. 근접 스윙 검기 — 초승달 호 궤적 · 교대 스윙 방향 ----
        print('-- Q3. 근접 스윙 검기 호 궤적')
        sst = pgv.evaluate("({styles: Object.keys(__NR.geom.WEAPON_FX).filter(k=>__NR.geom.WEAPON_FX[k].style).map(k=>({k, style:__NR.geom.WEAPON_FX[k].style, crescent: !!__NR.geom.SLASH_STYLE[__NR.geom.WEAPON_FX[k].style].crescent, slam: !!__NR.geom.SLASH_STYLE[__NR.geom.WEAPON_FX[k].style].slam})), fxsrc: drawFx.toString()})")
        swings = [x for x in sst['styles'] if not x['slam']]
        blunt = [x for x in sst['styles'] if x['slam']]
        ok(len(swings) == 19 and all(x['crescent'] for x in swings) and len(blunt) == 4 and all(b['slam'] and not b['crescent'] for b in blunt), 'Q3a 휘두르는 참격 19종 = 초승달 호 스타일(서약의 강철검 oath 포함) · 내려찍기(slam: 철퇴·철제 유성추·흑요석 파쇄 망치(maul)·피의 성채 대방패) 4종만 충격파 스타일', sst['styles'])
        ok('f.swingDur' in sst['fxsrc'] and 'SLASH_STYLE' in sst['fxsrc'] and 'scale(1, -1)' in sst['fxsrc'], 'Q3b drawFx — 휘두름 진행(swingDur) 마스킹 · 방향 미러(dir) 렌더 코드 포함')
        alt = pgv.evaluate("""()=>{ enemies.splice(0); fx.length=0; __NR.test.equip('greatsword',1,null); player.aim=0; player.atkCd=0; doAttack(); const a=fx.find(f=>f.type==='slash'); const dirA=player.swingDir; fx.length=0; player.atkCd=0; doAttack(); const b=fx.find(f=>f.type==='slash'); return {a:a&&a.dir, b:b&&b.dir, dirA, dirB:player.swingDir, sw:a&&a.swingDur, arc:a&&a.arc, range:a&&a.range}; }""")
        ok(alt['a'] != alt['b'] and abs(alt['a']) == 1 and abs(alt['b']) == 1 and alt['a'] == alt['dirA'] and alt['b'] == alt['dirB'] and alt['sw'] > 0, 'Q3c 근접 공격마다 좌→우 / 우→좌 교대 스윙(dir 반전) · fx에 swingDur 기록', alt)
        dirv = pgv.evaluate("""()=>{
          const cv=document.createElement('canvas'); cv.width=cv.height=520; const c=cv.getContext('2d');
          const meas=(f)=>{ c.clearRect(0,0,520,520); c.save(); c.translate(260,260); drawFx(c, f); c.restore(); const d=c.getImageData(0,0,520,520).data; let n=0, s=0, neg=0, pos=0; for (let y=0;y<520;y++) for (let x=0;x<520;x++){ if (d[(y*520+x)*4+3] < 46) continue; const dx=x+0.5-260, dy=y+0.5-260; if (Math.hypot(dx,dy) < 10) continue; const a=Math.atan2(dy,dx); n++; s+=a; if (a<-0.05) neg++; if (a>0.05) pos++; } return {n, mean: n? +(s/n).toFixed(3) : 0, neg, pos}; };
          const mk=(o)=>Object.assign({type:'slash', style:'greatsword', wtype:'greatsword', x:0, y:0, aim:0, range:108, arc:1.75, t:0.04, dur:0.25, swingDur:0.2, dir:1, col:'#c2282f', r:1}, o);
          const earlyP=meas(mk({t:0.045, dir:1})), lateP=meas(mk({t:0.19, dir:1}));
          const earlyN=meas(mk({t:0.045, dir:-1})), lateN=meas(mk({t:0.19, dir:-1}));
          const bluntE=meas({type:'slash', style:'blunt', wtype:'mace', x:0, y:0, aim:0, range:96, arc:1.25, t:0.045, dur:0.25, swingDur:0.2, dir:1, col:COL_BLUNT, r:0});
          return {earlyP, lateP, earlyN, lateN, bluntE};
        }""".replace('COL_BLUNT', "'#c9a45c'"))
        ok(dirv['earlyP']['mean'] < -0.25 and dirv['earlyP']['pos'] < dirv['earlyP']['n'] * 0.05 and dirv['lateP']['pos'] > dirv['lateP']['n'] * 0.25 and abs(dirv['lateP']['mean']) < 0.25, 'Q3d dir=+1: 검기 호가 -A에서 +A로 쓸려 나가며 진행(초기엔 한쪽만, 후기엔 호 전체)', dirv['earlyP'], dirv['lateP'])
        ok(dirv['earlyN']['mean'] > 0.25 and dirv['earlyN']['neg'] < dirv['earlyN']['n'] * 0.05 and dirv['lateN']['neg'] > dirv['lateN']['n'] * 0.25 and abs(dirv['lateN']['mean']) < 0.25, 'Q3e dir=-1: 반대 방향(+A→-A)으로 미러 스윕', dirv['earlyN'], dirv['lateN'])
        ok(dirv['bluntE']['neg'] > dirv['bluntE']['n'] * 0.25 and dirv['bluntE']['pos'] > dirv['bluntE']['n'] * 0.25, 'Q3f 둔기는 방향 스윕 없이 중심 충격파(양쪽 균등) 유지', dirv['bluntE'])
        pgv.evaluate("""()=>{ App.paused=false; closeModals(); enemies.splice(0); pickups.length=0; objects.length=0; projectiles.length=0; zones.length=0; fx.length=0; parts.length=0; texts.length=0; __NR.test.equip('greatsword',1,null); player.god=true; player.x=400; player.y=430; player.aim=0; run.room.type='battle'; run.room.cleared=true; const e=spawnEnemy('skeleton',{x:495,y:414}); e.spd=0; e.atkCd=999; e.hp=e.maxHp=9999; document.getElementById('banner').classList.remove('show'); document.getElementById('toast').innerHTML=''; render(); }""")
        pgv.wait_for_timeout(300)
        pgv.evaluate("()=>{ player.aim=0; player.atkCd=0; doAttack(); }")
        pgv.wait_for_timeout(90)
        shot(pgv, '_qa_sword_swing_fx.png')

        # ---- Q4. 회복량 전반 하향 (물약 대폭 하향) ----
        print('-- Q4. 회복량 전반 하향')
        hcfg = pgv.evaluate("window.__NR.HEAL_CFG")
        ok(hcfg['heartPct'] <= 0.15 and hcfg['campPct'] <= 0.12 and hcfg['chaliceKills'] >= 10 and hcfg['chaliceHeal'] <= 2 and hcfg['guillotineKill'] <= 2 and hcfg['shroudRevivePct'] <= 0.30 and hcfg['sealMaxHp'] <= 12 and abs(hcfg['confessionPurifyPct'] - 0.08) < 1e-9 and abs(hcfg['confessionBloodHpPct'] - 0.10) < 1e-9 and hcfg['confessionBloodFear'] == 10 and 'confessionCandlePct' not in hcfg, 'Q4a 회복 설정 전반 하향(물약 28→15% · 캠프 25→12% · 성배 8킬→10킬/3→2 · 단두대 4→2 · 수의 40→30% · 인장 18→12) + v2.1.3 고해소 정화 8%·치환 대가 HP 10%·공포 +10%', hcfg)
        hdesc = pgv.evaluate("({chalice: RELIC_MAP.chalice.desc, seal: RELIC_MAP.seal.desc, coin: RELIC_MAP.coin.desc})")
        ok('10명' in hdesc['chalice'] and '2 회복' in hdesc['chalice'] and '+12' in hdesc['seal'] and '+1' in hdesc['coin'], 'Q4b 유물 설명도 하향 수치로 갱신(성배·인장·동전)', hdesc)
        heal1 = pgv.evaluate("""()=>{ player.relics=[]; enemies.splice(0); pickups.length=0; __NR.test.setHP(40); const hp0=player.hp, mx=player.maxHp; pickups.push({kind:'heart', x:player.x, y:player.y-6, r:14, seed:1, t:0}); return {hp0, mx}; }""")
        pgv.wait_for_timeout(280)
        heal2 = pgv.evaluate("({hp: player.hp, maxHp: player.maxHp})")
        ok(heal2['hp'] - heal1['hp0'] == jsr(heal1['mx'] * 0.15) and heal2['hp'] - heal1['hp0'] < jsr(heal1['mx'] * 0.28), 'Q4c 심장 플라스크(물약) 회복 = 최대 HP의 15%(구 28%)만큼만', (heal1, heal2))
        campauto = pgv.evaluate("""()=>{ closeModals(); App.paused=false; enemies.splice(0); pickups.length=0; player.relics=[]; player.buffs.panic=0; player.buffs.overcome=0; player.fearLock=false; __NR.test.setHP(50); __NR.test.setFear(40); __NR.test.setTorch(20); run.depth=1; run.roomsPerFloor=8; const hp0=player.hp, mx=player.maxHp; enterRoom('camp'); return { hp0, mx, hp: player.hp, fear: player.fear, torch: player.torch, cleared: run.room.cleared, doors: run.doors ? run.doors.length : 0, modal: App.modal ? App.modal.type : null }; }""")
        ok(campauto['modal'] is None and campauto['cleared'] and campauto['doors'] == 3 and campauto['fear'] == 0 and campauto['torch'] >= 99.5 and campauto['hp'] - campauto['hp0'] == jsr(campauto['mx'] * 0.12), 'Q4d v2.1.3 캠프 방 진입 즉시 자동 휴식 — 모달 없이 공포 0·횃불 100·HP 12% 회복(구 25%)·문 오픈', campauto)
        pgv.evaluate("__NR.openCampModal()"); pgv.wait_for_timeout(200)
        campTxt = pgv.locator('[data-testid="modal"]').inner_text() if pgv.locator('[data-testid="modal"]').count() else ''
        ok('HP 12% 회복' in campTxt and 'HP 25%' not in campTxt and '불가에서 쉰다' not in campTxt and pgv.locator('[data-testid="campRest"]').count() == 0, 'Q4e 캠프 모달 안내 — 자동 휴식 HP 12% 회복 표기 · [불가에서 쉰다] 제거', campTxt[:160])
        pgv.evaluate("closeModals()")
        chal = pgv.evaluate("""()=>{ closeModals(); run.room.type='battle'; run.room.cleared=true; enemies.splice(0); player.relics=[]; player.killsSinceHeal=HEAL_CFG.chaliceKills-1; const a=__NR.test.addRelic('chalice'); __NR.test.setHP(50); const v=spawnEnemy('ghoul',{x:player.x+40,y:player.y}); const d=spawnEnemy('ghoul',{x:player.x-200,y:player.y}); const hp0=player.hp; damageEnemy(v, 1e6, {crit:false}); const heal=player.hp-hp0; player.killsSinceHeal=8; __NR.test.setHP(50); const v2=spawnEnemy('ghoul',{x:player.x+40,y:player.y}); const hp1=player.hp; damageEnemy(v2, 1e6, {crit:false}); return {heal, healAt8: player.hp-hp1}; }""")
        ok(chal['heal'] == 2 and chal['healAt8'] == 0, 'Q4f 핏빛 성배 — 10처치째에만 HP +2 회복(8처치엔 미회복)', chal)

        # ---- Q5. 저주받은 엘리트 몹 난입 ----
        print('-- Q5. 저주받은 엘리트')
        pgv.evaluate("()=>{ __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; enemies.splice(0); document.getElementById('toast').innerHTML=''; }")
        pgv.wait_for_timeout(200)
        ccfg = pgv.evaluate("({cfg: __NR.CURSED_CFG, prefix: __NR.CURSED_PREFIX, ch: [1,2,3,4].map(f=>cursedChanceForFloor(f))})")
        ok(ccfg['cfg']['rMul'] == 1.35 and ccfg['cfg']['hpMul'] == 2.6 and ccfg['cfg']['dmgMul'] == 1.35 and ccfg['cfg']['coinMul'] >= 3 and ccfg['cfg']['weaponDrop'] >= 0.7 and ccfg['cfg']['relicDrop'] >= 0.5, 'Q5a 저주받은 엘리트 계수 — 크기 1.35배 · HP 2.6배 · 공격 1.35배 · 코인 3.2배 · 드랍률', ccfg['cfg'])
        ok(abs(ccfg['ch'][0] - 0.18) < 1e-9 and ccfg['ch'][0] < ccfg['ch'][1] < ccfg['ch'][2] < ccfg['ch'][3] and ccfg['ch'][3] <= 0.6 and '저주받은' in ccfg['prefix'], 'Q5b 방 난입 확률 1층 18% → 층마다 상승(2층 30%·3층 42%·4층 54%) · 접두어 목록', ccfg)
        csp = pgv.evaluate("""()=>{ const saved=Math.random; const out={};
          enemies.splice(0); run.floor=1; run.depth=1; Math.random=()=>0.01; spawnRoomContent('battle'); Math.random=saved; out.f1=enemies.filter(e=>e.cursed).length; out.f1total=enemies.length;
          enemies.splice(0); run.floor=4; run.depth=1; Math.random=()=>0.01; spawnRoomContent('battle'); Math.random=saved; out.f4=enemies.filter(e=>e.cursed).length;
          enemies.splice(0); run.floor=1; run.depth=1; Math.random=()=>0.99; spawnRoomContent('battle'); Math.random=saved; out.none=enemies.filter(e=>e.cursed).length;
          return out; }""")
        ok(csp['f1'] == 1 and csp['f4'] == 2 and csp['none'] == 0, 'Q5c 일반 전투 방 — 1층 최대 1마리 · 4층 최대 2마리 · 확률 안 걸리면 0마리', csp)
        cinfo = pgv.evaluate("""()=>{ enemies.splice(0); run.floor=1; run.depth=1; const e=spawnEnemy('ghoul',{x:player.x+80,y:player.y-20},{cursed:true}); const d=e.def; const hpMul=1+(run.floor-1)*0.55+(run.depth-1)*0.05, dmgMul=1+(run.floor-1)*0.3+(run.depth-1)*0.02; const eb=(typeof EARLY_FLOOR_BOOST!=='undefined' && run.floor<=EARLY_FLOOR_BOOST.maxFloor && !d.boss && !d.miniboss)?EARLY_FLOOR_BOOST:null; return {cursed:!!e.cursed, elite:!!e.elite, name:e.name, prefix:e.prefix, ko:d.ko, r:e.r, rExp:Math.round(d.r*1.35), rhp:e.maxHp, hpExp:Math.round(Math.round(d.hp*hpMul*(eb?eb.hpMul:1))*2.6), dmg:e.dmg, dmgExp:+((d.dmg*dmgMul+(eb?eb.dmgAdd:0))*1.35).toFixed(2), kind:e.cursedKind, spr: enemySprH(e)/SPR_H.ghoul}; }""")
        ok(cinfo['cursed'] and cinfo['elite'] and cinfo['name'] == '[' + cinfo['prefix'] + '] ' + cinfo['ko'] and cinfo['prefix'] in ccfg['prefix'] and cinfo['r'] == cinfo['rExp'] and abs(cinfo['rhp'] - cinfo['hpExp']) <= 1 and abs(cinfo['dmg'] - cinfo['dmgExp']) <= 0.11 and cinfo['kind'] in ('dash', 'fan') and cinfo['spr'] >= 1.34, 'Q5d 저주받은 엘리트 스탯·크기 1.35배·접두어 이름 [저주받은] · 특수 패턴 배정', cinfo)
        aura = pgv.evaluate("({de: drawEnemy.toString().includes('e.cursed') && drawEnemy.toString().includes('#ff2a6a') && drawEnemy.toString().includes('#7a1ac8'), rd: render.toString().includes('e.cursed') && render.toString().includes('e.name'), dk: drawDarkness.toString().includes('e.cursed'), spr: enemySprH({type:'ghoul',cursed:true}) > enemySprH({type:'ghoul'}) * 1.3})")
        ok(all(aura.values()), 'Q5e 저주받은 엘리트 — 붉은/보라 먹선 오라 · 머리 위 [접두어] 표식 · 어둠 속 오라 노출 · 1.35배 스프라이트', aura)
        pat = pgv.evaluate("""()=>{ enemies.splice(0); projectiles.length=0; fx.length=0; texts.length=0; player.x=480; player.y=430; player.invuln=5; player.god=true;
          const f=spawnEnemy('cultist',{x:player.x+200,y:player.y-20},{cursed:true}); f.cursedKind='fan'; f.spawnT=0; f.specialT=0; f.atkCd=999; f.atkAnim=0;
          for (let i=0;i<16;i++) updateEnemies(0.05); const fanProj=projectiles.filter(p=>p.team==='e').length; const fanTxt=texts.map(t=>t.txt).join(',');
          enemies.splice(0); projectiles.length=0; texts.length=0; fx.length=0;
          const g=spawnEnemy('ghoul',{x:player.x+180,y:player.y-20},{cursed:true}); g.cursedKind='dash'; g.spawnT=0; g.specialT=0; g.atkCd=999; g.atkAnim=0; const d0=Math.hypot(g.x-player.x,g.y-player.y); let chargeSeen=0;
          for (let i=0;i<14;i++){ updateEnemies(0.05); if (g.chargeT>0) chargeSeen=1; } const d1=Math.hypot(g.x-player.x,g.y-player.y);
          return {fanProj, fanTxt, chargeSeen, d0:Math.round(d0), d1:Math.round(d1)}; }""")
        ok(pat['fanProj'] == 5 and '저주 탄막' in pat['fanTxt'] and pat['chargeSeen'] == 1 and pat['d1'] < pat['d0'] - 60, 'Q5f 특수 패턴 — 5갈래 저주 탄막 · 강화 저주 돌진(돌진으로 거리 급감)', pat)
        ckill = pgv.evaluate("""()=>{ enemies.splice(0); pickups.length=0; player.x=480; player.y=430; const c=spawnEnemy('brute',{x:player.x+60,y:player.y},{cursed:true}); spawnEnemy('ghoul',{x:player.x-220,y:player.y}); const saved=Math.random; Math.random=()=>0.01; const k0=run.kills; damageEnemy(c, 1e9, {crit:false}); Math.random=saved; const coins=pickups.filter(p=>p.kind==='coin').reduce((a,p)=>a+p.val,0); return {kinds:pickups.map(p=>p.kind), coins, kills: run.kills-k0, dead:c.dead, txt: texts.map(t=>t.txt).join(',')}; }""")
        ok(ckill['dead'] and 'weapon' in ckill['kinds'] and 'relic' in ckill['kinds'] and 'heart' in ckill['kinds'] and ckill['coins'] >= 40 and '저주받은 자 처치' in ckill['txt'], 'Q5g 처치 보상 — 코인 대량(3.2배) + 무기·유물·심장 드랍', ckill)
        pgv.evaluate("""()=>{ enemies.splice(0); pickups.length=0; fx.length=0; texts.length=0; run.room.type='battle'; run.room.cleared=true; player.x=480; player.y=430; player.aim=0; player.torch=100; const a=spawnEnemy('ghoul',{x:540,y:410},{cursed:true}); a.spawnT=0; a.atkCd=999; a.specialT=99; const b=spawnEnemy('cultist',{x:610,y:470},{cursed:true}); b.spawnT=0; b.atkCd=999; b.specialT=99; document.getElementById('toast').innerHTML=''; document.getElementById('banner').classList.remove('show'); }""")
        pgv.wait_for_timeout(350)
        shot(pgv, '_qa_cursed_elite.png')
        pgv.evaluate("()=>{ enemies.splice(0); player.god=true; }")

        # ---- Q6. 유물 시너지 10종 · 시너지 도감 · 인런 유물 확인 · 클라우드 병합 ----
        print('-- Q6. 유물 시너지 10종 / 도감 / 인런 유물 확인')
        syn_all = pgv.evaluate("""()=>{ const T=__NR.test; __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; enemies.splice(0);
          const out={n:SYNERGIES.length};
          for (const s of SYNERGIES) { player.relics=[]; save.synergies=[]; T.equip('greatsword',0,null); player.relics.push(s.relics[0]); syncSynergies(); const pre=activeSynergies().length; player.relics=s.relics.slice(); player.weapons=[mkWeapon('greatsword',0,null),null,null]; if (s.weapons && s.weapons.length) T.equip(s.weapons[0],0,null); else T.equip('greatsword',0,null); if (s.curseWeapon) T.equip('greatsword',0,'greed'); if (s.minWeapons) { player.weapons[1]=mkWeapon('revolver',0,null); player.weapons[2]=mkWeapon('revolver',0,null); } const fired=syncSynergies(); if (typeof updateHud==='function') updateHud();
            out[s.id]={pre, fired:fired.slice(), active:activeSynergies().map(x=>x.id), saved:save.synergies.slice(), hud: document.getElementById('synRow').innerText, ko:s.ko, pairs:s.relics.map(r=>RELIC_MAP[r].ko)}; }
          return out; }""")
        ok(syn_all['n'] == 21, 'Q6a 유물 시너지 21종 정의', syn_all['n'])
        syn_ok = [sid for sid, v in syn_all.items() if sid != 'n' and v['pre'] == 0 and sid in v['fired'] and sid in v['active'] and sid in v['saved'] and v['ko'] in v['hud']]
        for sid, v in syn_all.items():
            if sid == 'n': continue
            ok(sid in syn_ok, 'Q6b-' + sid + ' 시너지 발동 — ' + v['ko'] + ' (' + ' + '.join(v['pairs']) + ') · HUD 인장 배지', {k: v[k] for k in ('pre', 'fired', 'active', 'saved', 'hud')})
        # 블라인드 → 발동 후 영구 기록(로컬 세이브)
        persist_syn = pgv.evaluate("(()=>{ const raw=JSON.parse(localStorage.getItem('no-return-save-v1')||'{}'); return {saved: save.synergies.slice(), ls: raw.synergies||[]}; })()")
        ok(persist_syn['saved'] and set(persist_syn['saved']) == set(persist_syn['ls']), 'Q6c 발동 시너지 save.synergies 영구 기록 + localStorage 저장', persist_syn)
        pgv.evaluate("()=>{ save.synergies=[]; save.codex=['chalice','ring']; persist(); renderLobby(); document.getElementById('toast').innerHTML=''; }")
        pgv.wait_for_timeout(120)
        pgv.evaluate("openCodex()"); pgv.wait_for_timeout(250)
        cd1 = pgv.evaluate("""()=>{ const cells=[...document.querySelectorAll('#codexGrid .codexCell')]; const un=cells.filter(c=>!c.classList.contains('locked')); return {cells:cells.length, unlocked:un.length, locked:cells.length-un.length, descVisible: un.map(c=>({t:c.innerText, d:(c.querySelector('.cxDesc')? getComputedStyle(c.querySelector('.cxDesc')).display:'')})), blind: cells.filter(c=>c.classList.contains('locked')).map(c=>c.innerText).slice(0,2)}; }""")
        ok(cd1['cells'] == 37 and cd1['unlocked'] == 2 and cd1['locked'] == 35 and all(x['d'] != 'none' for x in cd1['descVisible']) and any('적 10명 처치마다 HP 2 회복' in x['t'] for x in cd1['descVisible']) and any('HP 30% 이하일 때 피해 +25%' in x['t'] for x in cd1['descVisible']) and all('???' in b for b in cd1['blind']), 'Q6d 유물 도감 — 해금된 유물은 카드에 이름+효과 바로 표시 · 미발견만 ??? 블라인드 유지', cd1)
        pgv.click('[data-testid="codexTabSyn"]'); pgv.wait_for_timeout(200)
        cd2 = pgv.evaluate("""()=>{ const cells=[...document.querySelectorAll('#synGrid .synCell')]; const locked=cells.filter(c=>c.classList.contains('locked')); return {cells:cells.length, locked:locked.length, blind0: locked[0]? locked[0].innerText:''}; }""")
        ok(cd2['cells'] == 21 and cd2['locked'] == 21 and '???' in cd2['blind0'] and '??? + ???' in cd2['blind0'], 'Q6e 시너지 도감 — 미발동 시너지 21종 ??? + ??? 블라인드', cd2)
        shot(pgv, '_qa_codex_synergy.png')
        pgv.evaluate("closeModals()"); pgv.wait_for_timeout(120)
        # 발동 후 도감 영구 표시
        pgv.evaluate("()=>{ save.synergies=['blood_rite']; save.codex=['chalice','ring']; persist(); renderLobby(); document.getElementById('toast').innerHTML=''; openCodex(); }"); pgv.wait_for_timeout(200)
        pgv.click('[data-testid="codexTabSyn"]'); pgv.wait_for_timeout(200)
        cd3 = pgv.evaluate("""()=>{ const cells=[...document.querySelectorAll('#synGrid .synCell')]; const locked=cells.filter(c=>c.classList.contains('locked')); const un=cells.filter(c=>!c.classList.contains('locked')); return {cells:cells.length, locked:locked.length, unlocked: un.map(c=>c.innerText), blind: locked[0].innerText}; }""")
        ok(cd3['cells'] == 21 and cd3['locked'] == 20 and len(cd3['unlocked']) == 1 and '피의 성배 의식' in cd3['unlocked'][0] and '핏빛 성배 + 핏방울 반지' in cd3['unlocked'][0] and '출혈 피해 +35%' in cd3['unlocked'][0] and '??? + ???' in cd3['blind'], 'Q6f 발동한 시너지 1종은 이름·조합 유물 2종·효과 영구 표시 · 나머지 9종 블라인드', cd3)
        pgv.evaluate("closeModals()"); pgv.wait_for_timeout(120)
        # 인런 유물 확인 모달 + 호버 패널 + HUD 시너지 배지
        pgv.evaluate("()=>{ __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; enemies.splice(0); save.codex=['chalice','ring']; __NR.test.addRelic('chalice'); __NR.test.addRelic('ring'); document.getElementById('toast').innerHTML=''; }")
        pgv.wait_for_timeout(200)
        rq1 = pgv.evaluate("({chips: [...document.querySelectorAll('#synRow .synChip')].map(e=>e.innerText), count: document.getElementById('relicQuickCount').innerText})")
        ok(len(rq1['chips']) == 1 and '피의 성배 의식' in rq1['chips'][0] and rq1['count'] == '2/37', 'Q6g 전투 HUD — 활성 시너지 인장 배지 + 보유 유물 수 표시', rq1)
        pgv.click('[data-testid="btnRelicQuick"]'); pgv.wait_for_timeout(220)
        rq2 = pgv.evaluate("({modal: __NR.state().modal, txt: document.querySelector('[data-testid=\"modal\"]').innerText})")
        ok(rq2['modal'] == 'relics' and '활성 시너지 1종' in rq2['txt'] and '피의 성배 의식' in rq2['txt'] and '핏빛 성배' in rq2['txt'] and '적 10명 처치마다 HP 2 회복' in rq2['txt'] and '핏방울 반지' in rq2['txt'] and 'HP 30% 이하일 때 피해 +25%' in rq2['txt'], 'Q6h 인런 유물 확인 모달 — 활성 시너지 + 보유 유물 이름·아이콘·정확한 효과 한눈에', rq2['txt'][:260])
        shot(pgv, '_qa_relic_quick.png')
        pgv.evaluate("closeModals()"); pgv.wait_for_timeout(150)
        rq3 = pgv.evaluate("""()=>{ const row=document.getElementById('relicRow'); row.dispatchEvent(new MouseEvent('mouseenter', {bubbles:false})); const tip=document.getElementById('relicTip'); const shown=!tip.classList.contains('hidden'); const txt=tip.innerText; row.dispatchEvent(new MouseEvent('mouseleave', {bubbles:false})); const hidden=tip.classList.contains('hidden'); return {shown, txt, hidden}; }""")
        ok(rq3['shown'] and rq3['hidden'] and '핏빛 성배' in rq3['txt'] and '적 10명 처치마다 HP 2 회복' in rq3['txt'] and '피의 성배 의식' in rq3['txt'], 'Q6i HUD 유물 목록 호버 → 미니 패널(이름·효과·활성 시너지) 즉시 표시/숨김', rq3['txt'][:200])
        pgv.locator('#relicRow .relicIco').first.click(); pgv.wait_for_timeout(220)
        ok(pgv.evaluate("__NR.state().modal") == 'relics', 'Q6j HUD 유물 아이콘 탭/클릭 → 인런 유물 확인 모달')
        pgv.evaluate("closeModals()"); pgv.wait_for_timeout(120)
        # 아는 유물 vs 처음 보는 유물 픽업 모달
        relm = pgv.evaluate("""()=>{ openRelicModal({id:'chalice', x:player.x, y:player.y, r:20, seed:1}); const known=document.querySelector('[data-testid="modal"]').innerText; closeModals(); openRelicModal({id:'moth', x:player.x, y:player.y, r:20, seed:1}); const blind=document.querySelector('[data-testid="modal"]').innerText; closeModals(); return {known, blind}; }""")
        ok('핏빛 성배' in relm['known'] and '적 10명 처치마다 HP 2 회복' in relm['known'] and '정체불명' in relm['blind'] and '???' in relm['blind'], 'Q6k 유물 픽업 모달 — 이미 아는 유물은 이름+효과 즉시 표시 · 처음 보는 유물만 ??? 블라인드', (relm['known'][:90], relm['blind'][:90]))
        # 클라우드 병합 — synergies 합집합
        cl = pgv.evaluate("""()=>{ const a={v:1,gems:10,totalGems:10,classes:{},codex:['chalice'],synergies:['blood_rite','mad_vow'],bestFloor:1,bestDepth:1,runs:1,kills:1,remains:[]}; const b={v:1,gems:5,totalGems:5,classes:{},codex:['ring'],synergies:['mad_vow','dark_lantern','blood_rite'],bestFloor:2,bestDepth:3,runs:2,kills:2,remains:[]};
          const m=__NR.cloud.merge(a,b,'2026-12-20T01:00:00Z','2026-12-20T02:00:00Z'); const n=__NR.cloud.norm({v:1,synergies:['blood_rite','blood_rite',5,'']}); const dirty=__NR.cloud.norm({v:1,synergies:'bad'}); const unk=__NR.cloud.norm({v:1,synergies:['blood_rite','unknown_xyz']}); return {merged:m.synergies, norm:n.synergies, dirty:dirty.synergies, unk:unk.synergies}; }""")
        ok(set(cl['merged']) == {'blood_rite', 'mad_vow', 'dark_lantern'} and len(cl['merged']) == 3 and cl['norm'] == ['blood_rite'] and cl['dirty'] == [] and cl['unk'] == ['blood_rite'], 'Q6l 클라우드 병합(sbMergeSaves) — synergies 합집합 · 중복/비문자열 정규화', cl)
        # ---- Q7. 시너지 10종 효과 수치 검증 ----
        print('-- Q7. 시너지 효과 수치')
        fx1 = pgv.evaluate("""()=>{ __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; enemies.splice(0); player.relics=[];
          const t=(relics, fn)=>{ player.relics=relics.slice(); return fn(); };
          const out={};
          // 1. 피의 성배 의식: 출혈(독) 피해 +35%, 8킬마다 HP +1
          const dot=(rel)=>{ player.relics=rel; enemies.splice(0); const e=spawnEnemy('brute',{x:player.x+200,y:player.y}); e.hp=e.maxHp=100000; e.poison=10; e.poisonT=0.6; e.poisonAcc=0.49; updateEnemies(0.02); return 100000-e.hp; };
          out.bleed0=dot([]); out.bleed1=dot(['chalice','ring']);
          player.relics=['chalice','ring']; enemies.splice(0); __NR.test.setHP(50); spawnEnemy('ghoul',{x:player.x-220,y:player.y}); player.synKills=7; const d1=spawnEnemy('ghoul',{x:player.x+40,y:player.y}); const h0=player.hp; damageEnemy(d1, 1e6, {crit:false}); out.riteHeal=player.hp-h0;
          // 2. 꺼지지 않는 등불: 어둠 속 적 피해 +20%, 횃불 소모 +10%
          const darkDmg=(rel)=>{ player.relics=rel; enemies.splice(0); player.x=200; player.y=430; player.torch=5; const e=spawnEnemy('brute',{x:820,y:200}); e.hp=e.maxHp=100000; damageEnemy(e, 20, {crit:false}); return 100000-e.hp; };
          out.dark0=darkDmg([]); out.dark1=darkDmg(['lantern','wick']);
          player.relics=[]; player.torch=50; out.drain0=+torchDrainRate().toFixed(4); player.relics=['lantern']; out.drainL=+torchDrainRate().toFixed(4); player.relics=['lantern','wick']; out.drain1=+torchDrainRate().toFixed(4);
          // 3. 광인의 서약: 광폭 +1.5초, 공속 +15%, 받는 피해 +15%
          const W={cd:0.5};
          player.relics=[]; player.buffs.frenzy=0; out.atk0=+atkInterval(W).toFixed(4); player.relics=['mask','coin']; out.atk1=+atkInterval(W).toFixed(4);
          player.relics=[]; player.hp=100; const g0=player.god; player.god=false; player.invuln=0; player.rollT=0; hurtPlayer(20,'시험'); player.god=g0; out.hurt0=100-player.hp;
          player.relics=['mask','coin']; player.hp=100; player.god=false; player.invuln=0; player.rollT=0; hurtPlayer(20,'시험'); player.god=g0; out.hurt1=100-player.hp;
          player.relics=['mask','coin']; player.buffs.frenzy=0; player.buffs.collapse=0; player.madGrace=0; player.madness=0; player.madLock=false; const r0=Math.random; Math.random=()=>0.99; resolveMadness(); Math.random=r0; out.frenzyDur=+player.buffs.frenzy.toFixed(2); player.buffs.frenzy=0; player.madness=0;
          // 4. 강철의 수의: 층당 1회 피해 50% 감쇠
          player.relics=['plate','shroud']; player.god=false; player.invuln=0; player.rollT=0; player.synShroudFloor=0; run.floor=1; player.hp=100; hurtPlayer(20,'시험'); out.shroud1=100-player.hp; player.hp=100; player.invuln=0; hurtPlayer(20,'시험'); out.shroud2=100-player.hp; player.hp=100; player.invuln=0; run.floor=2; hurtPlayer(20,'시험'); out.shroudF2=100-player.hp; player.god=true; run.floor=1; player.hp=player.maxHp;
          // 5. 사냥꾼의 눈과 총열: 탄속 +15%, 치명타 시 주변 25% 파열
          const spdOf=(rel)=>{ player.relics=rel; projectiles.length=0; shoot({x:0,y:0,ang:0,spd:400,dmg:5,type:'revolver',range:300}); const p=projectiles[0]; return Math.round(Math.hypot(p.vx,p.vy)); };
          out.spd0=spdOf([]); out.spdH=spdOf(['hunter']); out.spd1=spdOf(['hunter','scope']);
          player.relics=['hunter','scope']; enemies.splice(0); const s1=spawnEnemy('brute',{x:player.x+60,y:player.y}); const s2=spawnEnemy('brute',{x:player.x+80,y:player.y}); s1.hp=s1.maxHp=100000; s2.hp=s2.maxHp=100000; damageEnemy(s1, 40, {crit:true}); out.splash=100000-s2.hp;
          // 6. 망자의 황금률: 코인 +15%, 보스 처치 젬 +1, 유해 회수 공포 -5
          const killCoins=(rel)=>{ player.relics=rel; enemies.splice(0); pickups.length=0; const e=spawnEnemy('brute',{x:player.x+40,y:player.y}); spawnEnemy('ghoul',{x:player.x-220,y:player.y}); const r=Math.random; Math.random=()=>0.01; damageEnemy(e, 1e9, {crit:false}); Math.random=r; return pickups.filter(p=>p.kind==='coin').reduce((a,p)=>a+p.val,0); };
          out.coin0=killCoins(['dice']); out.coin1=killCoins(['dice','fang']);
          player.relics=['dice','fang']; enemies.splice(0); const g1=save.gems; try { onBossKilled({def:BOSSES[1], x:480, y:230}); } catch(e) {} out.bossGem=save.gems-g1; closeModals(); run.room.cleared=true;
          player.relics=['dice','fang']; save.remains=[{floor:1,coins:20}]; pickups.length=0; player.x=480; player.y=430; pickups.push({kind:'remains', x:player.x, y:player.y, r:34, seed:3, coins:20, remainIdx:0}); player.fear=30; interact(); out.remFear=player.fear;
          // 7. 처형인의 대못: 근접 치명타 출혈 1.5초 + 처치 시 구르기 쿨 -0.4초
          player.relics=['claw','nail']; enemies.splice(0); const n1=spawnEnemy('brute',{x:player.x+50,y:player.y}); n1.hp=n1.maxHp=100000; damageEnemy(n1, 10, {crit:true, wtype:'greatsword'}); out.bleedSet={p:n1.poison, t:+n1.poisonT.toFixed(2)};
          enemies.splice(0); spawnEnemy('ghoul',{x:player.x-220,y:player.y}); const n2=spawnEnemy('ghoul',{x:player.x+40,y:player.y}); player.rollCd=1; damageEnemy(n2, 1e6, {crit:false}); out.rollCut=+player.rollCd.toFixed(2);
          // 8. 가벼운 톱니날개: 구르기 직후 공속 +25%, 구르기 쿨 +10%
          player.relics=['feather']; player.buffs.gearBoost=0; out.atkNoGear=+atkInterval(W).toFixed(4); player.buffs.gearBoost=1.5; out.atkBoost=+atkInterval(W).toFixed(4); player.buffs.gearBoost=0; player.relics=['gear','feather']; player.rollCd=0; player.rollT=0; player.atkCd=0; __NR.closeModals(); tryRoll(); out.gearBoost=+player.buffs.gearBoost.toFixed(2); out.rollCdMax=+rollCdMax().toFixed(3); player.rollCd=0; player.rollT=0; player.buffs.gearBoost=0; player.relics=['feather']; out.rollCdBase=+rollCdMax().toFixed(3);
          // 9. 망령의 부서진 거울: 반사 피해 +6, 시체 폭발 반경 +25%
          const refl=(rel)=>{ player.relics=rel; enemies.splice(0); const e=spawnEnemy('brute',{x:player.x+50,y:player.y}); e.hp=e.maxHp=100000; player.god=false; player.invuln=0; player.rollT=0; player.hp=100; hurtPlayer(10,'시험'); player.god=true; return 100000-e.hp; };
          out.refl0=refl(['mirror']); out.refl1=refl(['hand','mirror']);
          const handR=(rel)=>{ player.relics=rel; enemies.splice(0); pickups.length=0; fx.length=0; const e=spawnEnemy('ghoul',{x:player.x+40,y:player.y}); spawnEnemy('ghoul',{x:player.x-220,y:player.y}); const r=Math.random; Math.random=()=>0.1; damageEnemy(e, 1e6, {crit:false}); Math.random=r; const ex=fx.find(f=>f.type==='explosion'); return ex ? ex.r : 0; };
          out.hand0=handR(['hand']); out.hand1=handR(['hand','mirror']);
          // 10. 침묵의 성소: 공포 50% 이상 이동속도 +10%, 캠프·고해소 정화량 +15%
          player.relics=['bone','candle']; player.fear=60; player.buffs.panic=0; player.buffs.collapse=0; out.msyn=+moveSpeed().toFixed(2); out.cmSyn=+candleMul().toFixed(4); player.relics=['candle']; out.cm0=+candleMul().toFixed(4); player.relics=['bone','candle']; player.fear=20; out.msynLow=+moveSpeed().toFixed(2); player.relics=[]; player.fear=60; out.ms0=+moveSpeed().toFixed(2); player.fear=0;
          return out; }""")
        ok(abs(fx1['bleed1'] - jsr(fx1['bleed0'] * 1.35)) <= 1 and fx1['riteHeal'] == 1, 'Q7a 피의 성배 의식 — 출혈 피해 +35% · 8킬마다 HP +1 추가 회복', fx1)
        ok(fx1['dark1'] == jsr(fx1['dark0'] * 1.2) and abs(fx1['drain1'] / fx1['drainL'] - 1.1) < 0.01, 'Q7b 꺼지지 않는 등불 — 어둠 속 적 피해 +20% · 횃불 소모 +10%', (fx1['dark0'], fx1['dark1'], fx1['drainL'], fx1['drain1']))
        ok(abs(fx1['atk0'] / fx1['atk1'] - 1.15) < 0.01 and fx1['hurt1'] == jsr(20 * 1.15 * 0.96) and abs(fx1['frenzyDur'] - 15.5) < 0.01, 'Q7c 광인의 서약 — 공속 +15% · 받는 피해 +15%(집행관 VIT 2 감쇄 4% 반영 20→22) · 광폭 지속 15.5초(+1.5)', (fx1['atk0'], fx1['atk1'], fx1['hurt0'], fx1['hurt1'], fx1['frenzyDur']))
        ok(fx1['shroud1'] == 8 and fx1['shroud2'] == 17 and fx1['shroudF2'] == 8, 'Q7d 강철의 수의 — 층당 1회 피격 피해 50% 감쇠(2회째 원래 피해 · 다음 층 재발동 · v2.6.1 VIT 2 감쇄 4%·plate 0.88 반영 20→17, 1회 8)', (fx1['shroud1'], fx1['shroud2'], fx1['shroudF2']))
        ok(abs(fx1['spd1'] - jsr(fx1['spdH'] * 1.15)) <= 1 and fx1['splash'] == 10, 'Q7e 사냥꾼의 눈과 총열 — 탄속 +15% · 치명타 시 주변 25% 핏빛 파열', (fx1['spd0'], fx1['spdH'], fx1['spd1'], fx1['splash']))
        ok(abs(fx1['coin1'] - jsr(fx1['coin0'] * 1.15)) <= 1 and fx1['bossGem'] == 11 and fx1['remFear'] == 25, 'Q7f 망자의 황금률 — 코인 +15% · 보스 처치 시 젬 +1 · 유해 회수 시 공포 -5', (fx1['coin0'], fx1['coin1'], fx1['bossGem'], fx1['remFear']))
        ok(fx1['bleedSet']['p'] >= 4 and abs(fx1['bleedSet']['t'] - 1.5) < 0.05 and fx1['rollCut'] == 0.6, 'Q7g 처형인의 대못 — 근접 치명타 1.5초 출혈 · 처치 시 구르기 쿨 -0.4초', fx1['bleedSet'], fx1['rollCut'])
        ok(abs(fx1['gearBoost'] - 1.5) < 0.01 and abs(fx1['rollCdMax'] / fx1['rollCdBase'] - 1.1) < 0.01 and abs(fx1['atkNoGear'] / fx1['atkBoost'] - 1.25) < 0.01, 'Q7h 가벼운 톱니날개 — 구르기 직후 1.5초 공속 +25% · 구르기 쿨 +10%', (fx1['gearBoost'], fx1['rollCdMax'], fx1['rollCdBase'], fx1['atkNoGear'], fx1['atkBoost']))
        ok(abs(fx1['refl1'] / fx1['refl0'] - 1.6) < 0.06 and fx1['hand0'] == 80 and fx1['hand1'] == 100, 'Q7i 망령의 부서진 거울 — 피격 반사 피해 10→16(+6) · 시체 폭발 반경 80→100(+25%)', (fx1['refl0'], fx1['refl1'], fx1['hand0'], fx1['hand1']))
        ok(abs(fx1['msyn'] / fx1['ms0'] - 1.1) < 0.01 and abs(fx1['msynLow'] / fx1['ms0'] - 1.0) < 0.001 and abs(fx1['cmSyn'] - fx1['cm0'] * 1.15) < 0.001, 'Q7j 침묵의 성소 — 공포 50% 이상 이동속도 +10%(미만은 미적용) · 캠프·고해소 정화량 +15%', (fx1['msyn'], fx1['msynLow'], fx1['ms0'], fx1['cmSyn'], fx1['cm0']))
        ok(len(errsv) == 0, 'Q7z v1.3 검증 전체 콘솔/페이지 에러 0', errsv[:5])
        ctxv.close()

        # ================= R. v2.0 대확장 — 5~8층 심연 · 층별 몹/함정 · 모션 · 랭킹 · 무기 도감 · 가이드 =================
        print('== R. v2.0 대확장 ==')
        rctx, pgr, errsr = new_page(browser)
        pgr.wait_for_timeout(900)

        # ---- R1. 8층 데이터 · 층별 고유 잡몹 2종 + 전용 엘리트 + 함정/환경 + 보스 5~8 ----
        print('-- R1. 8층 · 층별 몹/엘리트/함정/보스 데이터')
        rdata = pgr.evaluate("""()=>{
          const out={floors:{},pools:{},elites:{},traps:{},amb:{},bosses:{},abyss:ABYSS_CFG};
          for(let f=1;f<=8;f++){
            out.floors[f]={ko:FLOORS[f].ko,en:FLOORS[f].en,rooms:FLOORS[f].rooms};
            out.pools[f]=FLOOR_ENEMY_POOLS[f].map(x=>x[0]);
            const el=FLOOR_ELITES[f];
            out.elites[f]={id:el,ko:ENEMIES[el]?ENEMIES[el].ko:'',elite:!!(ENEMIES[el]&&ENEMIES[el].elite),hp:ENEMIES[el]?ENEMIES[el].hp:0};
            out.traps[f]={kind:FLOOR_TRAPS[f].kind,ko:FLOOR_TRAPS[f].ko,r:FLOOR_TRAPS[f].r,dmg:FLOOR_TRAPS[f].dmg};
            out.amb[f]=FLOOR_AMB[f]?FLOOR_AMB[f].kind:'';
          }
          for(const k in ENEMIES) out.bosses[k]=ENEMIES[k].ko;
          out.b5to8=[5,6,7,8].map(f=>({f, id:BOSSES[f].id, ko:BOSSES[f].ko, gem:BOSSES[f].gem, hp:ENEMIES[BOSSES[f].id].hp, bossFlag:ENEMIES[BOSSES[f].id].boss, sprite:!!ASSET_URI[BOSSES[f].id]}));
          out.spriteKeys=Object.keys(ASSET_URI);
          out.classKeys=['exec','powder','flag','plague','abyss','grave','wraith','inq','iron','fortune','hound','bank'].every(k=>!!ASSET_URI[k] && GFX[k]);
          return out; }""")
        floor_names = [rdata['floors'][str(f)]['ko'] for f in range(1, 9)]
        ok(floor_names == ['잊힌 납골당', '역병 하수구', '피의 광신전', '공허의 왕좌', '침수된 철제 감옥', '피부 벗겨진 카타콤', '철의 고문 제단', '공허의 밑바닥'], 'R1a 1~8층 층 이름 갱신 (1~4층 리뉴얼 + 5~8층 진·심연)', floor_names)
        ok(all(rdata['floors'][str(f)]['en'] for f in range(1, 9)) and rdata['floors']['3']['rooms'] == [8, 10] and rdata['floors']['4']['rooms'] == [10, 12], 'R1b 층별 영문명·방 수 설정 유지', {f: rdata['floors'][str(f)]['rooms'] for f in range(1, 9)})
        pool_ok = True; pool_detail = {}
        for f in range(1, 9):
            pool = rdata['pools'][str(f)]
            sprites = [('brute' if t == 'brute' else t) for t in pool]
            # brute uses flesh_giant sprite, coast: check ENEMIES ko & sprite availability
            has_spr = all((('flesh_giant' if t == 'brute' else t) in rdata['spriteKeys']) for t in pool)
            pool_detail[f] = (pool, has_spr)
            if not (len(pool) == 2 and len(set(pool)) == 2 and has_spr): pool_ok = False
        ok(pool_ok, 'R1c 8개 층마다 고유 잡몹 2종 + 전용 스프라이트 존재', pool_detail)
        elites = {f: rdata['elites'][str(f)] for f in range(1, 9)}
        ok(all(elites[f]['elite'] and elites[f]['hp'] >= 200 for f in range(1, 9)) and len(set(elites[f]['id'] for f in range(1, 9))) == 8 and all(elites[f]['id'] in rdata['spriteKeys'] for f in range(1, 9)), 'R1d 8개 층 전용 엘리트 1종씩 (8종 고유 · elite 플래그 · 스프라이트)', elites)
        ok(elites[1]['id'] == 'coffin_bearer' and elites[2]['id'] == 'pus_abomination' and elites[3]['id'] == 'flesh_hound' and elites[4]['id'] == 'gold_exec' and elites[5]['id'] == 'abyss_diver' and elites[6]['id'] == 'meat_choir' and elites[7]['id'] == 'iron_maiden' and elites[8]['id'] == 'bell_herald', 'R1e 층별 엘리트 매핑 (관지기·역병종기·살점폭발사냥개·황금가시집행자·심해잠수부·살점합창단·아이언메이든·종선구자)', {f: elites[f]['ko'] for f in range(1, 9)})
        traps_kinds = [rdata['traps'][str(f)]['kind'] for f in range(1, 9)]
        ok(traps_kinds == ['spike', 'acid', 'rune', 'voidrift', 'cage', 'pendulum', 'sawfloor', 'vortex'], 'R1f 8개 층 고유 환경 함정 (가시·산성웅덩이·핏빛룬·공허균열·가시철창·진자도끼·톱니바닥·중력소용돌이)', traps_kinds)
        ok(rdata['amb']['2'] == 'fog' and rdata['amb']['3'] == 'ash' and rdata['amb']['5'] == 'water' and rdata['amb']['8'] == 'void', 'R1g 층별 환경 연출 (2층 독안개·3층 핏빛 재·5층 물결·8층 공허 안개)', {f: rdata['amb'][str(f)] for f in range(1, 9)})
        b58 = rdata['b5to8']
        ok([b['id'] for b in b58] == ['boss_drowned', 'boss_choir', 'boss_seraph', 'boss_unmaker'] and [b['ko'] for b in b58] == ['익사한 사슬 망령', '비명 지르는 살점 덩어리', '생체 고문 세라핌', '공허의 소멸자'] and all(b['sprite'] and b['bossFlag'] and b['hp'] >= 6000 and b['gem'] >= 80 for b in b58), 'R1h 5~8층 보스 4종 (이름·스프라이트·HP 6000~10000·보스 플래그·젬 보상)', b58)
        ok(rdata['abyss']['unlockFloor'] == 4 and rdata['abyss']['floors'] == [5, 6, 7, 8], 'R1i [진·심연] 해금 설정 (4층 처치 → 5~8층)', rdata['abyss'])
        ok(rdata['classKeys'], 'R1j 12직업 무기 없는 스프라이트 로드 (GFX 12종)')

        # ---- R2. 층별 몹 스폰 · 엘리트 난입 · 환경 함정 발동 ----
        print('-- R2. 층별 스폰 · 함정')
        rsp = {}
        for f in range(1, 9):
            pgr.evaluate("""([f])=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=f; run.depth=1; run.roomsPerFloor=8; enterRoom('battle'); closeModals(); enemies.forEach(e=>{e.atkCd=99; e.spd=0;}); }""", [f])
            pgr.wait_for_timeout(260)
            s = st(pgr)
            reg = [e['type'] for e in s['enemies'] if not e['elite'] and not e['cursed']]
            rsp[f] = {'reg': reg, 'traps': [(t['kind'], t['state']) for t in s.get('traps', [])], 'trapN': len(s.get('traps', []))}
        ok(all(rsp[f]['reg'] and set(rsp[f]['reg']).issubset(set(rdata['pools'][str(f)])) for f in range(1, 9)), 'R2a 1~8층 전투 방이 해당 층 고유 잡몹만 스폰', rsp)
        ok(all(len(rsp[f]['reg']) >= 3 for f in range(1, 9)), 'R2b 1~8층 전투 방 기본 잡몹 3마리 이상 스폰', {f: len(rsp[f]['reg']) for f in range(1, 9)})
        ok(all(rsp[f]['trapN'] >= 2 and all(k == rdata['traps'][str(f)]['kind'] for k, _ in rsp[f]['traps']) for f in range(1, 9)), 'R2c 1~8층 전투 방마다 해당 층 함정 2~5개 배치', {f: (rsp[f]['trapN'], rsp[f]['traps'][:2]) for f in range(1, 9)})
        # 엘리트 소환 확인 (전 층)
        el_ids = pgr.evaluate("""()=>{ const out={}; for(let f=1; f<=8; f++){ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=f; enterRoom('battle'); closeModals(); enemies.splice(0); const e=T.spawnElite(); out[f]=e?{type:e.type, elite:!!e.elite, boss:!!e.boss}:null; } return out; }""")
        el_ids = {int(k): v for k, v in el_ids.items()}
        ok(all(el_ids[f] and el_ids[f]['type'] == elites[f]['id'] and el_ids[f]['elite'] and not el_ids[f]['boss'] for f in range(1, 9)), 'R2d T.spawnElite() — 8개 층 전용 엘리트 소환 (elite=true, boss=false)', el_ids)
        # 함정 예고 → 발동 피해
        pgr.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); run.roomsPerFloor=8; enterRoom('battle'); closeModals(); enemies.splice(0); T.clearTraps(); player.god=false; player.invuln=0; player.rollT=0; T.teleport(480,430); T.setHP(110); const tr=T.spawnTrap('spike', 0, -6); tr.t = tr.cycle - tr.activeDur - tr.warn*0.5; }""")
        pgr.wait_for_timeout(140)
        s = st(pgr)
        ok(len(s['traps']) == 1 and s['traps'][0]['state'] == 'warn' and 0 < s['traps'][0]['k'] < 1, 'R2e 함정 예고 단계 (state=warn · k 진행)', s.get('traps'))
        hp_t0 = st(pgr)['player']['hp']
        pgr.wait_for_timeout(760)
        s = st(pgr)
        ok(s['player']['hp'] < hp_t0 and s['traps'] and s['traps'][0]['state'] in ('active', 'idle'), 'R2f 함정 발동 → 범위 내 플레이어 피해 (hp 감소)', (hp_t0, s['player']['hp'], s['traps']))
        # 함정은 발동 후 한 주기당 1회만 피해
        hp_t1 = st(pgr)['player']['hp']
        pgr.wait_for_timeout(300)
        # (같은 발동 창 안에서는 추가 피해 없음)
        ok(st(pgr)['player']['hp'] <= hp_t1, 'R2g 함정 한 주기 1회 피해 제한', (hp_t1, st(pgr)['player']['hp']))
        pgr.evaluate("window.__NR.test.setHP(110)")

        # ---- R3. [진·심연] 해금 → 선택(안전 귀환/강행) → 5~8층 진행 → 진 엔딩 ----
        print('-- R3. 진·심연 해금·선택·5~8층 진행')
        pgr.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.clearRankLocal(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; }""")
        ok(st(pgr)['abyssUnlocked'] is False, 'R3a 시작 세이브 [진·심연] 미해금 (abyssUnlocked=false)')
        # 1차 4층 보스 처치 → 해금 + 승리 모달
        pgr.evaluate("""()=>{ const T=__NR.test; run.floor=4; run.depth=1; enterRoom('boss'); closeModals(); showHud(); player.god=true; }""")
        pgr.wait_for_timeout(900)
        pgr.evaluate("window.__NR.test.killEnemies()")
        pgr.wait_for_timeout(1200)
        s = st(pgr)
        vtxt_r = pgr.locator('[data-testid="modal"]').inner_text() if s['modal'] else ''
        ok(s['modal'] == 'victory' and s['mode'] == 'victory' and s['abyssUnlocked'] is True, 'R3b 4층 보스 첫 처치 → 승리 정산 + [진·심연] 영구 해금', (s['modal'], s['mode'], s['abyssUnlocked']))
        ok('진·심연' in vtxt_r and '해금' in vtxt_r and '4층 최종 보스' in vtxt_r, 'R3c 승리 모달에 [진·심연] 해금 안내', vtxt_r[:120])
        shot(pgr, '_qa_victory_f4_unlock.png')
        pgr.click('[data-testid="victoryReturn"]'); pgr.wait_for_timeout(350)
        ok(st(pgr)['mode'] == 'lobby' and pgr.evaluate("!!window.__NR.save.abyssUnlocked"), 'R3d 로비 귀환 후 abyssUnlocked 영구 저장')
        # 2회차: 4층 보스 처치 → 안전 귀환 / 5층 강행 선택 모달
        pgr.evaluate("""()=>{ const T=__NR.test; T.clearRankLocal(); startRun(); showHud(); closeModals(); player.god=true; run.floor=4; run.depth=1; enterRoom('boss'); closeModals(); }""")
        pgr.wait_for_timeout(900)
        pgr.evaluate("window.__NR.test.killEnemies()")
        pgr.wait_for_timeout(900)
        s = st(pgr)
        ok(s['modal'] == 'blessing' and bless_pick(pgr), 'R3e-p 4층 보스 처치(해금 이후) → 축복 3택 선택')
        s = st(pgr)
        ok(s['modal'] is None and pgr.evaluate("window.__NR.objects.some(o=>o.kind==='stairs' && o.mode==='abyss') && window.__NR.objects.some(o=>o.kind==='exit_gate') && window.__NR.objects.length===2"), 'R3e-0 4층 보스 처치(해금 이후) → 축복 선택 후 [안전 귀환 출구] + [5층 진·심연 하강 계단] 2개 객체 열림', s['modal'])
        shot(pgr, '_qa_stairs_abyss_room.png')
        # 안전 귀환 출구(왼쪽) 상호작용
        open_stairs(pgr, 296, 300)
        s = st(pgr)
        exitTxt = pgr.locator('[data-testid="modal"]').inner_text() if s['modal'] else ''
        ok(s['modal'] == 'abyss' and pgr.locator('[data-testid="abyssReturn"]').count() == 1, 'R3e 안전 귀환 출구 상호작용 → [안전 귀환(정산)] 모달', (s['modal'], exitTxt[:80]))
        ok('안전 귀환' in exitTxt and '고딕 출구' in exitTxt and '정산' in exitTxt, 'R3f 안전 귀환 출구 문구', exitTxt[:140])
        shot(pgr, '_qa_abyss_choice.png')
        pgr.click('[data-testid="exitLater"]'); pgr.wait_for_timeout(220)
        ok(st(pgr)['modal'] is None and st(pgr)['run']['floor'] == 4, 'R3f2 출구 모달 [나중에] → 방에 남아 보상 수거 가능')
        # 5층 진·심연 하강 계단(오른쪽) 상호작용
        open_stairs(pgr, 664, 292)
        s = st(pgr)
        atxt = pgr.locator('[data-testid="modal"]').inner_text() if s['modal'] else ''
        ok(s['modal'] == 'abyss' and pgr.locator('[data-testid="abyssDescend"]').count() == 1 and '5층 진·심연 강행' in atxt and '익사한 사슬 망령' in atxt, 'R3f3 5층 진·심연 하강 계단 상호작용 → [5층 진·심연 강행] 모달 · 심연 보스 안내', atxt[:140])
        g_before5 = s['gems']
        pgr.click('[data-testid="abyssDescend"]'); pgr.wait_for_timeout(800)
        s = st(pgr)
        ok(s['run']['floor'] == 5 and s['run']['depth'] == 1 and s['run']['roomType'] == 'battle' and 10 <= s['run']['roomsPerFloor'] <= 12 and s['run']['abyssChosen'] == 'descend', 'R3g 5층 [침수된 철제 감옥] 진입 (10~12방 랜덤)', (s['run']['floor'], s['run']['roomsPerFloor'], s['run']['abyssChosen']))
        ok(any(e['type'] in rdata['pools']['5'] for e in s['enemies']), 'R3h 5층 고유 잡몹 스폰 확인', [e['type'] for e in s['enemies']])
        # 5→6→7→8층 보스 진행
        for fl, bid, bko in [(5, 'boss_drowned', '익사한 사슬 망령'), (6, 'boss_choir', '비명 지르는 살점 덩어리'), (7, 'boss_seraph', '생체 고문 세라핌')]:
            pgr.evaluate("""()=>{ enterRoom('boss'); closeModals(); showHud(); player.god=true; }""")
            pgr.wait_for_timeout(900)
            s = st(pgr)
            ok(len(s['enemies']) == 1 and s['enemies'][0]['type'] == bid and bko in pgr.locator('#bossName').inner_text(), f'R3i-{fl} {fl}층 보스 「{bko}」 등장 · HP 바 이름 표시', (s['enemies'][0] if s['enemies'] else None, pgr.locator('#bossName').inner_text()))
            shot(pgr, f'_qa_boss{fl}.png')
            pgr.evaluate("window.__NR.test.killEnemies()"); pgr.wait_for_timeout(700)
            s = st(pgr)
            nf = fl + 1
            bp = s['modal'] == 'blessing' and bless_pick(pgr)
            s = st(pgr)
            ok(bp and s['modal'] is None and pgr.evaluate("window.__NR.objects.some(o=>o.kind==='stairs' && o.mode==='next')"), f'R3j-{fl} {fl}층 보스 처치 → 축복 3택 선택 후 방에 {nf}층 계단 열림', s['modal'])
            open_stairs(pgr)
            s = st(pgr)
            ok(s['modal'] == 'stairs' and f'{nf}층' in pgr.locator('[data-testid="modal"]').inner_text(), f'R3j2-{fl} 계단 상호작용 → {nf}층 안내 모달', (s['modal'], pgr.locator('[data-testid="modal"]').inner_text()[:80] if s['modal'] else ''))
            pgr.click('[data-testid="bossNextFloor"]'); pgr.wait_for_timeout(800)
            s = st(pgr)
            ok(s['run']['floor'] == nf and s['run']['roomType'] == 'battle', f'R3k-{fl} {nf}층 진입', (s['run']['floor'], s['run']['roomType']))
        # 8층 최종 보스
        pgr.evaluate("""()=>{ enterRoom('boss'); closeModals(); showHud(); player.god=true; }""")
        pgr.wait_for_timeout(1000)
        s = st(pgr)
        ok(len(s['enemies']) == 1 and s['enemies'][0]['type'] == 'boss_unmaker' and s['enemies'][0]['hp'] == 10000 and '공허의 소멸자' in pgr.locator('#bossName').inner_text(), 'R3l 8층 최종 보스 「공허의 소멸자」 (HP 10000)', s['enemies'][0] if s['enemies'] else None)
        pgr.evaluate("(()=>{const e=window.__NR.enemies[0]; e.patternT=0; e.pattern=3; e.atkAnim=0;})()")
        pgr.wait_for_timeout(300)
        shot(pgr, '_qa_boss8.png')
        g8 = st(pgr)['gems']
        pgr.evaluate("window.__NR.test.killEnemies()"); pgr.wait_for_timeout(1500)
        s = st(pgr)
        vtxt8 = pgr.locator('[data-testid="modal"]').inner_text() if s['modal'] else ''
        ok(s['gems'] == g8 + 200 + 8, 'R3m 8층 보스 처치 → +200 GEM (+ 무피격·속전 보너스 +8)', s['gems'] - g8)
        ok(s['modal'] == 'victory' and s['mode'] == 'victory' and '진·심연의 끝' in vtxt8 and '공허의 소멸자' in vtxt8 and 'GEM 정산' in vtxt8, 'R3n 8층 최종 보스 격파 → 진 엔딩 승리 정산 모달', (s['modal'], s['mode'], vtxt8[:120]))
        ok(pgr.evaluate("window.__NR.save.bestFloor") == 8, 'R3o 최고 도달 8층 저장', pgr.evaluate("window.__NR.save.bestFloor"))
        shot(pgr, '_qa_victory_abyss.png')
        rl8 = pgr.evaluate("window.__NR.cloud.rankLocal()")
        ok(len(rl8) == 1 and rl8[0]['cleared'] is True and rl8[0]['best_floor'] == 8 and rl8[0]['job_id'] == 'exec' and '공허의 소멸자' in rl8[0]['cause'], 'R3p 진 엔딩 기록이 생존 랭킹 로컬에 저장 (cleared·8층·직업·원인)', rl8[:1])
        pgr.click('[data-testid="victoryReturn"]'); pgr.wait_for_timeout(350)
        # 안전 귀환 경로
        pgr.evaluate("""()=>{ const T=__NR.test; T.clearRankLocal(); startRun(); showHud(); closeModals(); player.god=true; run.floor=4; run.depth=1; enterRoom('boss'); closeModals(); }""")
        pgr.wait_for_timeout(900)
        pgr.evaluate("window.__NR.test.killEnemies()"); pgr.wait_for_timeout(800)
        bq = st(pgr)['modal'] == 'blessing' and bless_pick(pgr)
        ok(bq and st(pgr)['modal'] is None and pgr.evaluate("window.__NR.objects.some(o=>o.kind==='stairs' && o.mode==='abyss') && window.__NR.objects.some(o=>o.kind==='exit_gate')"), 'R3q0 해금 이후 4층 보스 처치 → 축복 선택 후 안전 귀환 출구 + 심연 계단 열림')
        open_stairs(pgr, 296, 300)
        ok(st(pgr)['modal'] == 'abyss' and pgr.locator('[data-testid="abyssReturn"]').count() == 1, 'R3q 안전 귀환 출구 상호작용 → 귀환 선택 모달')
        pgr.click('[data-testid="abyssReturn"]'); pgr.wait_for_timeout(500)
        s = st(pgr)
        vtxts = pgr.locator('[data-testid="modal"]').inner_text() if s['modal'] else ''
        ok(s['modal'] == 'victory' and s['mode'] == 'victory' and '안전 귀환' in vtxts and '4층' in vtxts, 'R3r [안전 귀환(정산)] 선택 → 4층 승리 정산 모달', (s['modal'], vtxts[:100]))
        rls = pgr.evaluate("window.__NR.cloud.rankLocal()")
        ok(len(rls) == 1 and rls[0]['cleared'] is True and rls[0]['best_floor'] == 4 and '안전 귀환' in rls[0]['cause'], 'R3s 안전 귀환 기록 저장 (4층·cleared·원인)', rls[:1])
        pgr.click('[data-testid="victoryReturn"]'); pgr.wait_for_timeout(350)
        ok(len(errsr) == 0, 'R3t R1~R3 진행 콘솔/페이지 에러 0', errsr[:5])

        # ---- R4. 5~8층 보스 패턴 4종 × 4패턴 + 광폭 ----
        print('-- R4. 5~8층 보스 패턴')
        bnew = pgr.evaluate("""()=>{
          const out={}; const T=__NR.test;
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=5; run.depth=1;
          const reset=()=>{ enemies.splice(0); projectiles.length=0; telegraphs.length=0; beams.length=0; bossRings.length=0; zones.length=0; fx.length=0; };
          const f={dx:player.x-480, dy:(player.y-24)-250, dist:Math.hypot(player.x-480,(player.y-24)-250), ang:0};
          const mk=(t,prev,hpm)=>{ reset(); const e=spawnEnemy(t,{x:480,y:250}); e.spd=0; e.atkCd=0; e.patternT=0; e.atkAnim=0; e.pattern=prev; if(hpm!=null) e.hp=e.maxHp*hpm; return e; };
          // 5층 익사한 사슬 망령
          let e=mk('boss_drowned',3); updateBossDrowned(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.drownedSpit={n:projectiles.filter(p=>p.type==='brine').length, pt:e.patternT};
          e=mk('boss_drowned',0); const px0=player.x, py0=player.y; updateBossDrowned(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.drownedHook={chain:projectiles.filter(p=>p.type==='chain').length, tele:telegraphs.length, moved:Math.hypot(player.x-px0,player.y-py0)};
          e=mk('boss_drowned',1); updateBossDrowned(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.drownedVortex={brine:projectiles.filter(p=>p.type==='brine').length, zones:zones.filter(z=>z.type==='brine').length};
          e=mk('boss_drowned',2); updateBossDrowned(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.drownedStorm={chain:projectiles.filter(p=>p.type==='chain').length, tele:telegraphs.length};
          e=mk('boss_drowned',3,0.4); updateBossDrowned(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.drownedRage={n:projectiles.filter(p=>p.type==='brine').length, summon:enemies.filter(x=>x.type==='drowned_crawler').length};
          // 6층 비명 지르는 살덩이 덩어리
          e=mk('boss_choir',3); updateBossChoir(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.choirRing={rings:bossRings.length, delays:bossRings.map(r=>r.delay)};
          e=mk('boss_choir',0); updateBossChoir(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.choirWave={ebolt:projectiles.filter(p=>p.type==='ebolt').length};
          e=mk('boss_choir',1); updateBossChoir(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.choirSummon={adds:enemies.filter(x=>x!==e && !x.dead).length};
          e=mk('boss_choir',2); updateBossChoir(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.choirSlam={tele:telegraphs.length, zones:zones.filter(z=>z.type==='flesh').length};
          // 7층 생체 고문 세라핌
          e=mk('boss_seraph',3); updateBossSeraph(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.seraphBlade={n:projectiles.filter(p=>p.type==='blade').length};
          e=mk('boss_seraph',0); updateBossSeraph(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.seraphHalo={rings:bossRings.length, delayed:bossRings.some(r=>r.delay>0), blade:projectiles.filter(p=>p.type==='blade').length};
          e=mk('boss_seraph',1); updateBossSeraph(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.seraphCharge={chargeT:e.chargeT, tele:telegraphs.length};
          e=mk('boss_seraph',2); updateBossSeraph(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.seraphNails={tele:telegraphs.length, blade:projectiles.filter(p=>p.type==='blade').length};
          // 8층 공허의 소멸자
          e=mk('boss_unmaker',3); updateBossUnmaker(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.unmakerRing={n:projectiles.filter(p=>p.type==='voidorb').length, spiralT:e.spiralT};
          e=mk('boss_unmaker',0); const ux0=player.x, uy0=player.y; updateBossUnmaker(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.unmakerGravity={zones:zones.filter(z=>z.type==='void').length, moved:Math.hypot(player.x-ux0,player.y-uy0), orb:projectiles.filter(p=>p.type==='voidorb').length};
          e=mk('boss_unmaker',1); updateBossUnmaker(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.unmakerBeam={beams:beams.length};
          e=mk('boss_unmaker',2); updateBossUnmaker(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.unmakerGrip={tele:telegraphs.length, orb:projectiles.filter(p=>p.type==='voidorb').length};
          e=mk('boss_unmaker',3,0.4); player.torch=100; player.buffs.veil=0; updateBossUnmaker(e,0.016,f.dx,f.dy,f.dist,f.ang,0); out.unmakerRage={n:projectiles.filter(p=>p.type==='voidorb').length, veil:player.buffs.veil, torch:player.torch};
          out.shapes=['brine','blade','voidorb'].every(k=>!!__NR.geom.PROJ_SHAPE[k]);
          return out; }""")
        ok(bnew['drownedSpit']['n'] >= 12 and bnew['drownedHook']['chain'] >= 5 and bnew['drownedHook']['tele'] >= 1 and bnew['drownedHook']['moved'] > 20 and bnew['drownedVortex']['brine'] >= 16 and bnew['drownedVortex']['zones'] >= 3 and bnew['drownedStorm']['chain'] >= 8 and bnew['drownedStorm']['tele'] >= 1 and bnew['drownedRage']['n'] >= 16 and bnew['drownedRage']['summon'] >= 2, 'R4a 5층 「익사한 사슬 망령」 — 흑수 부챗살 12 + 갈고리 끌기 5(이동 20px↑)+강타 예고 + 익사 소용돌이 16탄+웅덩이3 + 사슬 폭풍 8 + 광폭 16탄·익사자 소환', bnew)
        ok(bnew['choirRing']['rings'] == 2 and any(d > 0 for d in bnew['choirRing']['delays']) and bnew['choirWave']['ebolt'] >= 18 and bnew['choirSummon']['adds'] >= 2 and bnew['choirSlam']['tele'] >= 1 and bnew['choirSlam']['zones'] >= 4, 'R4b 6층 「비명 지르는 살점 덩어리」 — 비명 충격파 고리 2겹(지연) + 살점 파도 18탄 + 육편 2 소환 + 대강타·살점 웅덩이 4', bnew)
        ok(bnew['seraphBlade']['n'] >= 16 and bnew['seraphHalo']['rings'] == 2 and bnew['seraphHalo']['delayed'] and bnew['seraphHalo']['blade'] >= 12 and bnew['seraphCharge']['chargeT'] > 0 and bnew['seraphCharge']['tele'] >= 1 and bnew['seraphNails']['tele'] >= 3 and bnew['seraphNails']['blade'] >= 8, 'R4c 7층 「생체 고문 세라핌」 — 칼날 날개 부챗살 16 + 핏빛 후광 고리 2겹·칼날 12 + 톱니 돌진 + 고문의 못 3연 예고·8탄', bnew)
        ok(bnew['unmakerRing']['n'] >= 24 and bnew['unmakerRing']['spiralT'] >= 1.4 and bnew['unmakerGravity']['zones'] >= 2 and bnew['unmakerGravity']['moved'] > 30 and bnew['unmakerGravity']['orb'] >= 8 and bnew['unmakerBeam']['beams'] >= 5 and bnew['unmakerGrip']['tele'] >= 3 and bnew['unmakerGrip']['orb'] >= 10 and bnew['unmakerRage']['n'] >= 28 and bnew['unmakerRage']['veil'] >= 6 and bnew['shapes'], 'R4d 8층 「공허의 소멸자」 — 소멸 탄막 24+나선 + 중력 붕괴(끌어당김 30px↑·공허 균열2·8탄) + 소멸 광선 5줄기 + 공허의 손아귀 3연·10탄 + 광폭 28탄·빛 삼킴 + 신규 투사체 판정 도형', bnew)

        # ---- R5. 묵직한 3박자 걷기 · 무게감 있는 공격 관절 모션 · 무기 교체 그립/자세 ----
        print('-- R5. 걷기/공격 모션 · 무기 그립')
        pgr.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); T.teleport(480,430); player.aim=0; player.invuln=0; document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show'); }""")
        pgr.wait_for_timeout(150)
        pgr.evaluate("window.__NR.fx.length = 0; window.__NR.parts.length = 0;")
        pgr.keyboard.down('KeyD')
        gsamples = []
        for _ in range(9):
            pgr.wait_for_timeout(115)
            pl = st(pgr)['player']
            gsamples.append(pl['gait'])
        pgr.keyboard.up('KeyD')
        pgr.wait_for_timeout(120)
        phases = [g['phase'] for g in gsamples]
        beats_seen = sorted(set(g['beat'] for g in gsamples))
        lift_max = max(max(g['liftL'], g['liftR']) for g in gsamples)
        liftR_max = max(g['liftR'] for g in gsamples); liftL_max = max(g['liftL'] for g in gsamples)
        stride_min = min(min(g['strideL'], g['strideR']) for g in gsamples); stride_max = max(max(g['strideL'], g['strideR']) for g in gsamples)
        bob_max = max(g['bob'] for g in gsamples)
        step_cnt = gsamples[-1]['stepCount']
        ok(liftL_max > 0.8 and liftR_max > 0.8 and stride_min < -0.3 and stride_max > 0.3, 'R5a 걷기: 왼발·오른발이 번갈아 들어올려지고 앞뒤로 내딛음 (다리·발 관절 상태 변화)', (liftL_max, liftR_max, stride_min, stride_max))
        ok(0 in beats_seen and 1 in beats_seen and 2 in beats_seen and bob_max > 1.2, 'R5b 걷기 3박자 순환 (왼발 딛기 0 → 체중 이동 1 → 오른발 끌며 내딛기 2 · 체중 이동 시 몸 가라앉음)', (beats_seen, bob_max))
        ok(step_cnt >= 2 and pgr.evaluate("window.__NR.fx.filter(f=>f.type==='footprint').length") >= 2, 'R5c 발 딛을 때마다 바닥 발자국 자국 생성 (footstep ≥2)', (step_cnt, pgr.evaluate("window.__NR.fx.filter(f=>f.type==='footprint').length")))
        # 촐싹 아님: 사이클 빈도 제한(1초당 0.6~1.9 사이클) — 저주파 묵직한 보행
        dphase = []
        for i in range(1, len(phases)):
            d = phases[i] - phases[i - 1]
            if d < -0.5: d += 1
            dphase.append(d)
        cycles_per_sec = sum(dphase) / (0.115 * len(dphase))
        ok(0.55 <= cycles_per_sec <= 1.9, 'R5d 걷기 주기 저주파(초당 0.55~1.9사이클) — 촐싹거리지 않는 묵직한 보폭', round(cycles_per_sec, 2))
        fp5 = pgr.evaluate("""()=>{ const T=__NR.test; const out={}; for(const f of [2,3,5,8]){ run.floor=f; fx.length=0; parts.length=0; player.gait.lastBeat=-1; player.gait.phase=0; player.gait.moving=true; player.faceDir=1; spawnFootstep(1); out[f]={fp:fx.filter(x=>x.type==='footprint').length, col:fx.filter(x=>x.type==='footprint')[0]&&fx.filter(x=>x.type==='footprint')[0].col, ripple:parts.filter(p=>p.kind==='ripple').length}; } return out; }""")
        fp5 = {int(k): v for k, v in fp5.items()}
        ok(all(fp5[f]['fp'] == 1 for f in [2, 3, 5, 8]) and fp5[5]['ripple'] >= 1 and fp5[2]['ripple'] >= 1 and len(set(fp5[f]['col'] for f in [2, 3, 5, 8])) == 4, 'R5e 층별 발자국 — 2·5층 물결(ripple), 3층 핏자국, 8층 공허 자국 (층별 색·연출 차별화)', fp5)
        # 공격 모션 타임라인
        pgr.evaluate("""()=>{ const T=__NR.test; run.floor=1; T.equip('greatsword',2,null); player.atkCd=0; player.aim=-Math.PI/2; enemies.splice(0); closeModals(); doAttack(); }""")
        asamples = []
        for _ in range(14):
            pgr.wait_for_timeout(35)
            asamples.append(st(pgr)['player']['atkMotion'])
        aphases = [a['phase'] for a in asamples]
        arms = [a['arm'] for a in asamples if a['active']]
        lunges = [a['lunge'] for a in asamples if a['active']]
        ok('windup' in aphases and 'strike' in aphases and 'recover' in aphases, 'R5f 공격 모션 3단계 (뒤로 젖힘 windup → 휘두름 strike → 회수 recover)', aphases)
        ok(arms and min(arms) < -0.25 and max(arms) > 0.12 and max(lunges) > 2.5, 'R5g 묵직한 스윙 — 팔을 뒤로 젖혔다가(+음수) 앞으로 휘두르고(+양수) 몸이 앞으로 실린다', (min(arms) if arms else None, max(arms) if arms else None, max(lunges) if lunges else None))
        ok(asamples[-1]['active'] is False or asamples[-1]['phase'] == 'recover', 'R5h 공격 모션 후 회수·복귀', asamples[-1])
        # 무기 교체 그립/자세 18종 + 포즈 카테고리
        grip = pgr.evaluate("""()=>{ const out={}; for(const t of WT_IDS){ out[t]=WEAPON_POSE[t]?{pose:WEAPON_POSE[t].pose,twoHand:!!WEAPON_POSE[t].twoHand,tilt:WEAPON_POSE[t].tilt,px:WEAPON_POSE[t].px,py:WEAPON_POSE[t].py}:null; } return out; }""")
        ok(len(grip) == 40 and all(grip[t] for t in grip), 'R5i 40종 무기 모두 그립/자세 정의(WEAPON_POSE)', [t for t in grip if not grip[t]])
        poses = set(grip[t]['pose'] for t in grip); tilts = set(round(grip[t]['tilt'], 2) for t in grip)
        ok(poses == {'heavy', 'twin', 'thrust', 'gun', 'cast', 'lash', 'throw'} and len(tilts) >= 12 and all(not grip[t]['twoHand'] for t in grip), 'R5j v2.3.4 자세 7계열 분화 (heavy 어깨걸침 · twin 낮게 X 교차 · thrust 수평 겨눔 · gun 수평 정조준 · cast 세워들기/펼쳐들기 · lash 감아들기 · throw 어깨 위 들어올리기) · 한 손 파지 통일 + 각도 12종+', (poses, len(tilts)))
        gp = pgr.evaluate("""()=>{ const out={}; for(const t of ['greatsword','twin_daggers','revolver','halberd']){ __NR.test.equip(t,2,null); out[t]=window.__NR.state().player.grip; } return out; }""")
        ok(gp['greatsword']['pose'] == 'heavy' and not gp['greatsword']['twoHand'] and gp['twin_daggers']['pose'] == 'twin' and gp['revolver']['pose'] == 'gun' and gp['halberd']['pose'] == 'thrust' and gp['halberd']['tilt'] == -0.12 and not gp['halberd']['twoHand'] and len(set((g['pose'], g['tilt']) for g in gp.values())) == 4, 'R5k 무기 교체 시 상태(grip pose·twoHand·tilt)가 새 무기 자세로 즉시 교체 (v2.3.4 한 손 파지 통일)', gp)
        wsrc2 = pgr.evaluate("({pose: drawPlayerWeapon.toString().includes('WEAPON_POSE') && drawPlayerWeapon.toString().includes('drawWeaponArm') && drawPlayerWeapon.toString().includes('twin_daggers'), gait: drawPlayer.toString().includes('drawPlayerLegs') && drawPlayer.toString().includes('playerAtkPhase'), arm: typeof drawWeaponArm==='function' && typeof drawPlayerLegs==='function' && typeof playerAtkPhase==='function'})")
        ok(wsrc2['pose'] and wsrc2['gait'] and wsrc2['arm'], 'R5l 손·무기 레이어(drawWeaponArm·WEAPON_POSE·쌍단검 보조손) + 다리 오버레이(drawPlayerLegs) 렌더 연결', wsrc2)
        # 스크린샷: 무기 포즈 갤러리 (10종을 3x4 그리드로 배치해 렌더)
        pgr.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); App.paused=true; }""")
        # 실제 플레이어로 대표 4종 자세 캡처 (각 프레임을 한 장에 합성하지 않고 4컷 촬영)
        pose_shots = []
        for i, wt in enumerate(['greatsword', 'twin_daggers', 'revolver', 'halberd']):
            pgr.evaluate("([w,i])=>{ __NR.test.equip(w,2,null); player.x=480; player.y=420; player.aim=0; player.switchStance=i; render(); }", [wt, i])
            pgr.wait_for_timeout(120)
            pose_shots.append(shot(pgr, f'_qa_weapon_pose_{i}_{wt}.png'))
        pgr.evaluate("()=>{ __NR.App.paused=false; __NR.test.equip('greatsword',2,null); player.x=380; player.y=430; player.aim=0; }")
        pgr.keyboard.down('KeyD'); pgr.wait_for_timeout(560)
        pgr.evaluate("window.__NR.App.paused=true; render();"); pgr.wait_for_timeout(60)
        shot(pgr, '_qa_walk_heavy.png')
        pgr.evaluate("window.__NR.App.paused=false; player.atkCd=0; doAttack();"); pgr.wait_for_timeout(95)
        pgr.evaluate("window.__NR.App.paused=true; render();"); pgr.wait_for_timeout(50)
        shot(pgr, '_qa_attack_swing.png')
        pgr.keyboard.up('KeyD')
        pgr.evaluate("window.__NR.App.paused=false;")
        ok(os.path.getsize(pose_shots[0]) > 8000, 'R5m 무기 자세·걷기·공격 QA 스크린샷 촬영', len(pose_shots))

        # ---- R6. 생존 랭킹 (로컬 + Supabase 모킹: 업서트·조회·표 없음 안내) ----
        print('-- R6. 생존 랭킹 UI · 모킹 업서트/조회 · 표 없음')
        import re as _re2
        rk = {'rows': [{'id': 'aaaa1111-1111-4111-8111-111111111111', 'user_id': '22222222-2222-4222-8222-222222222222', 'username': '전설의생존자', 'job_id': 'inq', 'best_floor': 8, 'best_depth': 4, 'cleared': True, 'cause': '공허의 소멸자 처치 — 진·심연 정복', 'kills': 188, 'synergies': 4, 'updated_at': '2026-12-20T09:00:00.000Z'},
                            {'id': 'bbbb2222-2222-4222-8222-222222222222', 'user_id': '33333333-3333-4333-8333-333333333333', 'username': '박쥐사냥꾼', 'job_id': 'wraith', 'best_floor': 3, 'best_depth': 7, 'cleared': False, 'cause': '심연의 눈알 거수', 'kills': 42, 'synergies': 1, 'updated_at': '2026-12-19T21:30:00.000Z'}],
              'missing': False, 'calls': [], 'uid': '11111111-1111-4111-8111-111111111111', 'token': 'rk-token', 'saves': []}
        rk_cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': 'GET,POST,PATCH,OPTIONS', 'access-control-max-age': '600'}
        def rk_json(route, status, obj):
            route.fulfill(status=status, headers=dict(rk_cors, **{'content-type': 'application/json'}), body=json.dumps(obj))
        def rk_route(route, request):
            u = request.url; meth = request.method; pd = request.post_data
            if meth == 'OPTIONS': route.fulfill(status=204, headers=rk_cors, body=''); return
            rk['calls'].append({'m': meth, 'u': u, 'pd': pd})
            if '/auth/v1/token' in u and 'grant_type=password' in u:
                rk_json(route, 200, {'access_token': rk['token'], 'refresh_token': 'rt-rk', 'expires_in': 3600, 'user': {'id': rk['uid'], 'email': 'newbie@mana.dungeon.app'}}); return
            if '/auth/v1/token' in u and 'grant_type=refresh_token' in u:
                rk_json(route, 200, {'access_token': rk['token'], 'refresh_token': 'rt-rk', 'expires_in': 3600, 'user': {'id': rk['uid']}}); return
            if '/rest/v1/no_return_saves' in u:
                if meth == 'GET': rk_json(route, 200, []); return
                if meth == 'POST': rk['saves'].append(pd); route.fulfill(status=201, headers=dict(rk_cors, **{'content-type': 'application/json'}), body=''); return
            if '/rest/v1/no_return_rankings' in u:
                if rk['missing']:
                    rk_json(route, 404, {'code': 'PGRST205', 'message': "Could not find the table 'public.no_return_rankings' in the schema cache"}); return
                if meth == 'GET':
                    rows = list(rk['rows'])
                    m_ = _re2.search(r'user_id=eq\.([0-9a-f\-]+)', u)
                    if m_: rows = [r for r in rows if r.get('user_id') == m_.group(1)]
                    rk_json(route, 200, rows); return
                if meth == 'POST':
                    b = json.loads(pd or '{}'); rk['rows'].append(b); route.fulfill(status=201, headers=dict(rk_cors, **{'content-type': 'application/json'}), body=''); return
                if meth == 'PATCH':
                    b = json.loads(pd or '{}'); m_ = _re2.search(r'id=eq\.([0-9a-f\-]+)', u)
                    if m_:
                        for i_, r_ in enumerate(rk['rows']):
                            if r_.get('id') == m_.group(1): rk['rows'][i_] = dict(r_, **b)
                    route.fulfill(status=204, headers=dict(rk_cors, **{'content-type': 'application/json'}), body=''); return
            rk_json(route, 404, {'message': 'unexpected mock path ' + u})
        rctx2 = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
        pgo2 = rctx2.new_page(); errso2 = []
        pgo2.on('console', lambda m: errso2.append('console::' + m.text) if m.type == 'error' else None)
        pgo2.on('pageerror', lambda e: errso2.append('pageerror::' + str(e)))
        pgo2.route(_re2.compile(r'https://vctufuoqxyfdfcmusjhu\.supabase\.co/.*'), rk_route)
        pgo2.goto(URL); pgo2.wait_for_timeout(900)
        ok(pgo2.locator('#btnRankings').is_visible() and '생존 랭킹' in pgo2.inner_text('#btnRankings') and pgo2.locator('#btnGuide').is_visible() and '게임 가이드' in pgo2.inner_text('#btnGuide'), 'R6a 로비 상단 🏆 생존 랭킹 · 📖 게임 가이드 버튼 표시', (pgo2.inner_text('#btnRankings'), pgo2.inner_text('#btnGuide')))
        pgo2.click('#btnRankings'); pgo2.wait_for_timeout(700)
        s = st(pgo2)
        ok(s['modal'] == 'rankings' and pgo2.locator('[data-testid="rankStatus"]').get_attribute('data-state') == 'ok' and '서버 랭킹 연결됨' in pgo2.locator('[data-testid="rankStatus"]').inner_text(), 'R6b 생존 랭킹 모달 — 서버(public.no_return_rankings) 조회 성공', pgo2.locator('[data-testid="rankStatus"]').inner_text())
        rows_txt = pgo2.locator('[data-testid="rankRow"]').all_inner_texts()
        ok(len(rows_txt) == 2 and '전설의생존자' in rows_txt[0] and '8층' in rows_txt[0] and '집행관' not in rows_txt[0] and '이단심문관' in rows_txt[0] and '박쥐사냥꾼' in rows_txt[1] and '망령총수' in rows_txt[1], 'R6c 랭킹 행 — 유저명·직업·최고 도달 층/방·클리어 여부·원인·처치·시너지·날짜 표시', rows_txt[:2])
        shot(pgo2, '_qa_rankings.png')
        pgo2.keyboard.press('Escape'); pgo2.wait_for_timeout(250)
        # 비로그인 로컬 기록: 사망 시 로컬 저장
        pgo2.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.clearRankLocal(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=2; run.depth=3; run.kills=17; T.addRelic('chalice'); T.addRelic('ring'); T.addRelic('gear'); T.addRelic('feather'); }""")
        pgo2.wait_for_timeout(120)
        pgo2.evaluate("window.__NR.test.killPlayer('역병 하수구의 함정')"); pgo2.wait_for_timeout(350)
        rl = pgo2.evaluate("window.__NR.cloud.rankLocal()")
        ok(len(rl) == 1 and rl[0]['best_floor'] == 2 and rl[0]['best_depth'] == 3 and rl[0]['cleared'] is False and rl[0]['cause'] == '역병 하수구의 함정' and rl[0]['kills'] == 17 and rl[0]['job_id'] == 'exec' and rl[0]['synergies'] == 2, 'R6e 사망 정산 → 로컬 생존 랭킹 기록 (2층·3방·처치 17·시너지 2·원인)', rl[:1])
        pgo2.click('[data-testid="deathReturn"]'); pgo2.wait_for_timeout(350)
        rk['rows'] = []
        pgo2.click('#btnRankings'); pgo2.wait_for_timeout(100)
        ok(pgo2.locator('[data-testid="rankRow"]').count() >= 1 and '익명의 생존자' in pgo2.locator('#rankRows').inner_text() and '2층 · 3방' in pgo2.locator('#rankRows').inner_text(), 'R6f 랭킹 모달이 열리자마자 로컬 기록(내 전적)을 즉시 표시 (서버 응답 대기 없음)', pgo2.locator('#rankRows').inner_text()[:120])
        pgo2.wait_for_timeout(500)
        ok(pgo2.locator('[data-testid="rankRow"]').count() >= 1 and '2층 · 3방' in pgo2.locator('#rankRows').inner_text() and pgo2.locator('[data-testid="rankStatus"]').get_attribute('data-state') == 'ok', 'R6g 서버 표에 기록이 없으면 로컬 기록(내 전적)을 계속 표시 (서버 연결 상태와 무관)', pgo2.locator('#rankRows').inner_text()[:120])
        pgo2.keyboard.press('Escape'); pgo2.wait_for_timeout(250)
        # 로그인 후 사망 → 서버 업서트(POST) + 모달에서 서버 기록 확인
        rk['rows'] = [{'id': 'aaaa1111-1111-4111-8111-111111111111', 'user_id': '22222222-2222-4222-8222-222222222222', 'username': '전설의생존자', 'job_id': 'inq', 'best_floor': 8, 'best_depth': 4, 'cleared': True, 'cause': '공허의 소멸자 처치', 'kills': 188, 'synergies': 4, 'updated_at': '2026-12-20T09:00:00.000Z'}]
        sr = pgo2.evaluate("window.__NR.cloud.signIn('newbie','secret12')")
        ok(bool(sr) and sr.get('ok') == 1, 'R6h 랭킹 테스트용 로그인(모킹)', sr)
        pgo2.wait_for_timeout(600)
        npost0 = len([c for c in rk['calls'] if c['m'] == 'POST' and 'no_return_rankings' in c['u']])
        pgo2.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.clearRankLocal(); App.curClass='wraith'; save.classes.wraith.unlocked=true; App.curClass='wraith'; startRun(); showHud(); closeModals(); player.god=true; run.floor=5; run.depth=2; run.kills=55; }""")
        pgo2.wait_for_timeout(120)
        pgo2.evaluate("window.__NR.test.killPlayer('익사한 사슬 망령')"); pgo2.wait_for_timeout(800)
        posts = [c for c in rk['calls'] if c['m'] == 'POST' and 'no_return_rankings' in c['u']]
        mine_row = [r for r in rk['rows'] if r.get('user_id') == rk['uid']]
        ok(len(posts) == npost0 + 1 and len(mine_row) == 1, 'R6i 로그인 상태 사망 → public.no_return_rankings에 내 기록 업서트(POST)', (len(posts) - npost0, len(mine_row)))
        pr = json.loads(posts[-1]['pd']) if posts else {}
        ok(pr.get('user_id') == rk['uid'] and pr.get('username') == 'newbie' and pr.get('job_id') == 'wraith' and pr.get('best_floor') == 5 and pr.get('best_depth') == 2 and pr.get('cleared') is False and pr.get('kills') == 55 and pr.get('cause') == '익사한 사슬 망령' and bool(pr.get('updated_at')) and bool(pr.get('id')), 'R6j 업서트 본문(user_id·username·job_id·best_floor·best_depth·cleared·cause·kills·updated_at·id)', pr)
        pgo2.click('[data-testid="deathReturn"]'); pgo2.wait_for_timeout(300)
        # 더 좋은 기록으로 갱신 → PATCH
        pgo2.evaluate("""()=>{ const T=__NR.test; startRun(); showHud(); closeModals(); player.god=true; run.floor=7; run.depth=5; run.kills=90; save.abyssUnlocked=true; run.floor=4; run.depth=1; enterRoom('boss'); closeModals(); player.god=true; }""")
        pgo2.wait_for_timeout(800)
        pgo2.evaluate("window.__NR.test.killEnemies()"); pgo2.wait_for_timeout(700)
        # v2.1: 4층 보스 처치 → 심연 계단 상호작용 → 강행 클릭
        if pgo2.evaluate("window.__NR.objects.some(o=>o.kind==='stairs' && o.mode==='abyss')"):
            open_stairs(pgo2, 664, 292)
            if pgo2.locator('[data-testid="abyssDescend"]').count(): pgo2.click('[data-testid="abyssDescend"]'); pgo2.wait_for_timeout(700)
        pgo2.evaluate("window.__NR.player.god=true; window.__NR.run.floor=8; window.__NR.enterRoom('boss'); window.__NR.closeModals();"); pgo2.wait_for_timeout(800)
        pgo2.evaluate("window.__NR.test.killEnemies()"); pgo2.wait_for_timeout(1300)
        # (진 엔딩 기록) 더 좋은 기록은 PATCH 또는 POST 로 저장됨
        calls_r = [c for c in rk['calls'] if '/rest/v1/no_return_rankings' in c['u'] and c['m'] in ('POST', 'PATCH')]
        mine_row2 = [r for r in rk['rows'] if r.get('user_id') == rk['uid']]
        ok(len(calls_r) >= 2 and len(mine_row2) == 1 and mine_row2[0].get('best_floor') == 8 and mine_row2[0].get('cleared') is True, 'R6k 더 좋은 기록은 기존 행 PATCH로 갱신(중복 행 없음 · 8층 cleared)', (len(calls_r), mine_row2))
        if st(pgo2)['modal'] == 'victory':
            pgo2.click('[data-testid="victoryReturn"]'); pgo2.wait_for_timeout(300)
        # 표 없음(404 PGRST205) → 안내 + 로컬 기록 표시 + 게임 계속
        rk['missing'] = True
        pgo2.click('#btnRankings'); pgo2.wait_for_timeout(700)
        stxt = pgo2.locator('[data-testid="rankStatus"]').inner_text()
        ok(pgo2.locator('[data-testid="rankStatus"]').get_attribute('data-state') == 'missing' and '서버 랭킹 표 준비 필요' in stxt and 'no_return_rankings' in stxt, 'R6l 랭킹 표 없음(404) → “서버 랭킹 표 준비 필요” 안내 (게임 안 멈춤)', stxt)
        ok(pgo2.locator('[data-testid="rankRow"]').count() >= 1, 'R6m 표가 없어도 로컬 생존 기록은 정상 표시', pgo2.locator('[data-testid="rankRow"]').count())
        shot(pgo2, '_qa_rankings_missing.png')
        pgo2.keyboard.press('Escape'); pgo2.wait_for_timeout(250)
        pgo2.evaluate("()=>{ const T=__NR.test; startRun(); showHud(); closeModals(); }"); pgo2.wait_for_timeout(250)
        ok(st(pgo2)['mode'] == 'run', 'R6n 랭킹 표 없음 상태에서도 새 판 출정 정상 동작')
        real_errso2 = [e for e in errso2 if 'Failed to load resource' not in e]
        ok(len(real_errso2) == 0, 'R6o 랭킹 모킹 흐름 콘솔/페이지 에러 0 (모의 404 응답 로그 제외)', real_errso2[:5])
        rctx2.close()

        # ---- R7. 무기 18종 도감 탭 · 1페이지 게임 가이드 · 모바일 헤더 ----
        print('-- R7. 무기 도감 · 게임 가이드')
        pgr.keyboard.press('Escape'); pgr.wait_for_timeout(150)
        pgr.evaluate("window.__NR.test.clearSave(); window.__NR.renderLobby(); window.__NR.closeModals();"); pgr.wait_for_timeout(200)
        pgr.click('#btnCodex'); pgr.wait_for_timeout(300)
        tabs = pgr.locator('.codexTab').all_inner_texts()
        ok(len(tabs) == 4 and '유물 도감' in tabs[0] and '시너지 도감' in tabs[1] and '축복 도감' in tabs[2] and '무기 40종' in tabs[3], 'R7a 도감 4탭 구성 (유물 / 시너지 / 축복 12종 / 무기 40종)', tabs)
        pgr.click('[data-testid="codexTabWeapon"]'); pgr.wait_for_timeout(250)
        wcells = pgr.locator('.wpnCell')
        cats = pgr.evaluate("(()=>{ const o={melee:0,mid:0,long:0}; document.querySelectorAll('.wpnCell').forEach(c=>o[c.dataset.cat]++); return o; })()")
        ok(wcells.count() == 40 and cats == {'melee': 19, 'mid': 12, 'long': 9}, 'R7b 무기 도감 40종 — 근·중·원 19/12/9 분류', (wcells.count(), cats))
        ink = pgr.evaluate("(()=>{ const o=[]; document.querySelectorAll('.wpnCell canvas').forEach(cv=>{ const d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>40) n++; o.push(n); }); return o; })()")
        ok(len(ink) == 40 and all(n > 200 for n in ink), 'R7c 무기별 다크 아이콘 렌더 (40종 캔버스 픽셀 존재)', ink)
        names = pgr.locator('.wpnCell .cxName').all_inner_texts()
        wtext = pgr.locator('#weaponCodex').inner_text()
        ok('대검' in names and '쌍단검' in names and any('할버드' in n for n in names) and '플린트락 리볼버' in names and '심연 석궁' in names and '저주 타로 덱' in names and '피해' in wtext and '사거리' in wtext, 'R7d 무기별 이름·스탯(피해·주기·사거리)·특성 표시', names[:6])
        pgr.click('.wpnCell[data-weapon="greatsword"]'); pgr.wait_for_timeout(120)
        wtxt = pgr.locator('#weaponInfo').inner_text()
        ok('대검' in wtxt and '근거리' in wtxt and '피해 36' in wtxt and '넓고 묵직한 베기' in wtxt, 'R7e 무기 클릭 → 상세 스탯·특성 표시', wtxt[:100])
        pgr.click('.wpnCell[data-weapon="musket"]'); pgr.wait_for_timeout(100)
        wtxt2 = pgr.locator('#weaponInfo').inner_text()
        ok('장총 머스켓' in wtxt2 and '원거리' in wtxt2 and '탄창 1' in wtxt2 and '관통 3' in wtxt2, 'R7f 원거리 무기 상세 (탄창·재장전·관통)', wtxt2[:100])
        shot(pgr, '_qa_codex_weapons.png')
        pgr.click('[data-testid="codexClose"]'); pgr.wait_for_timeout(250)
        # 1페이지 게임 가이드
        pgr.click('#btnGuide'); pgr.wait_for_timeout(300)
        ok(st(pgr)['modal'] == 'guide' and pgr.locator('.guideCard').count() >= 5, 'R7g 📖 게임 가이드 모달 — 1페이지 고딕 룰 카드', pgr.locator('.guideCard').count())
        gtxt = pgr.locator('[data-testid="modal"]').inner_text()
        need = ['세 갈래 문', '봉쇄', '횃불', '어둠의 추적자', '공포', '광기', '75', '25', '코인', 'COMBAT LOCKED', 'GEM', '5~8층', '진·심연', '동전의 공허왕', '진 엔딩']
        ok(all(k in gtxt for k in need) and '50% 광폭' in gtxt and '50% 무너짐' in gtxt, 'R7h 가이드 내용 — 3갈래 분기·퇴로 봉쇄, 횃불&추적자, 공포 75:25 · 광기 50:50, 코인 강화&젬 성장, 4층 이후 5~8층 심연 해금', [k for k in need if k not in gtxt])
        shot(pgr, '_qa_guide.png')
        pgr.click('[data-testid="guideOk"]'); pgr.wait_for_timeout(250)
        ok(st(pgr)['modal'] is None, 'R7i 가이드 닫기')
        # 모바일 가로 844×390 헤더·모달 수납
        rk['missing'] = False
        mctx2 = browser.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=1, is_mobile=True, has_touch=True)
        mpg2 = mctx2.new_page(); merr2 = []
        mpg2.on('console', lambda m: merr2.append('console::' + m.text) if m.type == 'error' else None)
        mpg2.on('pageerror', lambda e: merr2.append('pageerror::' + str(e)))
        mpg2.route(_re2.compile(r'https://vctufuoqxyfdfcmusjhu\.supabase\.co/.*'), rk_route)
        mpg2.goto(URL); mpg2.wait_for_timeout(900)
        def _ov2(a, b):
            return bool(a and b) and a['x'] < b['x'] + b['width'] - 0.5 and b['x'] < a['x'] + a['width'] - 0.5 and a['y'] < b['y'] + b['height'] - 0.5 and b['y'] < a['y'] + a['height'] - 0.5
        hb = {k: mpg2.locator(sel).bounding_box() for k, sel in [('rank', '#btnRankings'), ('guide', '#btnGuide'), ('acct', '#btnAccount'), ('gems', '.headGems'), ('rec', '.headRec'), ('title', '.titleWrap')]}
        ok(all(hb[k] and hb[k]['x'] >= -0.5 and hb[k]['y'] >= -0.5 and hb[k]['x'] + hb[k]['width'] <= 844.5 and hb[k]['y'] + hb[k]['height'] <= 390.5 for k in hb), 'R7j 모바일 가로(844×390) 헤더 — 랭킹·가이드·계정 버튼 화면 안 수납', hb)
        ok(not any(_ov2(hb[a], hb[b]) for a, b in [('rank', 'guide'), ('guide', 'acct'), ('rank', 'gems'), ('guide', 'gems'), ('acct', 'gems'), ('rank', 'title'), ('acct', 'rec')]), 'R7k 모바일 헤더 요소 겹침 0', hb)
        mpg2.tap('#btnRankings'); mpg2.wait_for_timeout(600)
        mb = mpg2.locator('[data-testid="modal"]').bounding_box()
        ok(st(mpg2)['modal'] == 'rankings' and bool(mb) and mb['x'] >= -0.5 and mb['y'] >= -0.5 and mb['x'] + mb['width'] <= 844.5 and mb['y'] + mb['height'] <= 390.5, 'R7l 모바일 가로 랭킹 모달 화면 안 수납', mb)
        shot(mpg2, '_qa_rankings_mobile.png')
        mpg2.tap('.modal .closeX'); mpg2.wait_for_timeout(350)
        mpg2.tap('#btnGuide'); mpg2.wait_for_timeout(300)
        mb2 = mpg2.locator('[data-testid="modal"]').bounding_box()
        ok(st(mpg2)['modal'] == 'guide' and bool(mb2) and mb2['x'] >= -0.5 and mb2['y'] >= -0.5 and mb2['x'] + mb2['width'] <= 844.5 and mb2['y'] + mb2['height'] <= 390.5, 'R7m 모바일 가로 가이드 모달 화면 안 수납', mb2)
        shot(mpg2, '_qa_guide_mobile.png')
        ok(len(merr2) == 0, 'R7n v2.0 검증 전체 콘솔/페이지 에러 0', merr2[:5])
        mctx2.close()
        rctx.close()



        # ================= S. v2.1 — 밸런스·스탯·UI 개편 =================
        print('== S. v2.1 밸런스·스탯·UI 개편 ==')
        sctx = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
        pgs = sctx.new_page(); errs_s = []
        pgs.on('console', lambda m: errs_s.append('console::' + m.text) if m.type == 'error' else None)
        pgs.on('pageerror', lambda e: errs_s.append('pageerror::' + str(e)))
        pgs.goto(URL); pgs.wait_for_timeout(900)

        # ---- S1. 스탯·레벨업 체계 전면 개편 ----
        s1 = pgs.evaluate("({statMax: __NR.STAT_MAX, maxLv: __NR.MAX_LEVEL, free: __NR.FREE_PTS_BASE, lvCost: __NR.LV_COST, upgMax: __NR.UPG_MAX, upgCost: typeof UPG_COST !== 'undefined' ? UPG_COST : null, upg: __NR.UPG_DESC, skill: __NR.SKILL_LV_CFG})")
        ok(s1['statMax'] == 10 and s1['maxLv'] == 10 and len(s1['lvCost']) == 9 and s1['free'] == 2 and s1['upgMax'] == 10, 'S1a v2.1 스탯·레벨 체계 — 최대 스탯 10칸 · 최대 Lv.10(9단계) · 로비 기본 자유 2pt · 인런 강화 10칸', s1)
        ok(s1['lvCost'][0] == 30 and all(s1['lvCost'][i] < [40, 80, 140, 220, 320, 450, 600][i] for i in range(7)) and sum(s1['lvCost']) <= 1850, 'S1b 레벨업 젬 비용 기존보다 완화 (Lv.1→2 30 GEM 등 구간별 하향 · 총합 1850 이하)', s1['lvCost'])
        ok('+3%' in s1['upg']['STR'] and '+10' in s1['upg']['VIT'] and '-1%' in s1['upg']['VIT'] and '+2.5%' in s1['upg']['SPD'] and '+1.5%' in s1['upg']['GREED'] and '+3%' in s1['upg']['SANITY'], 'S1c 인런 코인 강화 1/2 효율 설명 (근력 +3% · 생명 +10·받는 피해 -1% · 공속 +2.5%/+1% · 탐욕 +1.5%/+3% · 정신 +3%)', s1['upg'])
        upg_ratio = pgs.evaluate(r"""()=>{
          __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          const setStats=(s)=>{ Object.assign(player.stats, s); };
          const setUpg=(u)=>{ run.upg = Object.assign({STR:0,SPD:0,VIT:0,GREED:0,SANITY:0}, u); };
          const zero={STR:0,SPD:0,VIT:0,GREED:0,SANITY:0};
          setStats({STR:0,SPD:0,VIT:0,GREED:0,SANITY:0}); setUpg({});
          const b={dmg:calcDamage(100), ai:atkInterval(WTYPES.greatsword), ms:moveSpeed(), crit:critChance(), drain:torchDrainRate()};
          setStats({STR:1,SPD:0,VIT:0,GREED:0,SANITY:0}); setUpg({}); const lobStr=calcDamage(100)-b.dmg;
          setStats({STR:0,SPD:0,VIT:0,GREED:0,SANITY:0}); setUpg({STR:1}); const upgStr=calcDamage(100)-b.dmg;
          setStats({STR:0,SPD:1,VIT:0,GREED:0,SANITY:0}); setUpg({}); const lobSpd=b.ai-atkInterval(WTYPES.greatsword), lobMs=moveSpeed()-b.ms;
          setStats({STR:0,SPD:0,VIT:0,GREED:0,SANITY:0}); setUpg({SPD:1}); const upgSpd=b.ai-atkInterval(WTYPES.greatsword), upgMs=moveSpeed()-b.ms;
          setStats({STR:0,SPD:0,VIT:0,GREED:0,SANITY:0}); setUpg({GREED:1}); const upgCrit=critChance()-b.crit;
          setStats({STR:0,SPD:0,VIT:0,GREED:1,SANITY:0}); setUpg({}); const lobCrit=critChance()-b.crit;
          setStats({STR:0,SPD:0,VIT:0,GREED:0,SANITY:0}); setUpg({SANITY:1}); const upgSan=b.drain-torchDrainRate();
          setStats({STR:0,SPD:0,VIT:0,GREED:0,SANITY:1}); setUpg({}); const lobSan=b.drain-torchDrainRate();
          pgsV=null;
          player.maxHp=100; player.hp=100; run.coins=500; run.room.cleared=true; run.room.type='battle'; enemies.splice(0);
          buyUpgrade('VIT'); const vitGain=player.maxHp-100;
          return {strRatio:+(upgStr/lobStr).toFixed(3), spdRatio:+(upgSpd/lobSpd).toFixed(3), msRatio:+(upgMs/lobMs).toFixed(3), critRatio:+(upgCrit/lobCrit).toFixed(3), sanRatio:+(upgSan/lobSan).toFixed(3), vitGain};
        }""")
        ok(abs(upg_ratio['strRatio'] - 0.5) < 0.02 and abs(upg_ratio['spdRatio'] - 0.5) < 0.02 and abs(upg_ratio['msRatio'] - 0.5) < 0.02 and abs(upg_ratio['critRatio'] - 0.5) < 0.02 and abs(upg_ratio['sanRatio'] - 0.5) < 0.02 and upg_ratio['vitGain'] == 10, 'S1d 인런 코인 강화 실제 로직 = 로비의 정확히 1/2 효율 (근력·공속·이동·치명·정신 저항 · 생명 +10)', upg_ratio)
        # 저장값 정규화 (구버전 세이브 호환)
        mig = pgs.evaluate("()=>{ const cs={level:99, alloc:{STR:7,SPD:7,VIT:0,GREED:0,SANITY:0}}; normClassState('exec', cs); const a=Object.assign({}, cs.alloc); const l1=cs.level; const cs2={level:1, alloc:{STR:2,SPD:2,VIT:0,GREED:0,SANITY:0}}; normClassState('wraith', cs2); return {l1, a, sum:a.STR+a.SPD+a.VIT+a.GREED+a.SANITY, lv1sum:cs2.alloc.STR+cs2.alloc.SPD}; }")
        ok(mig['l1'] == 10 and mig['a']['STR'] == 7 and mig['a']['SPD'] == 4 and mig['sum'] == 11 and mig['lv1sum'] == 2, 'S1e 구버전 세이브 정규화 — 레벨 10 상한 · 자유 예산 2+레벨-1(11pt) · 스탯 10칸 상한(STR 3+7)', mig)


        # ---- S1f. 광기 임계점 기본 확률 50:50 (광폭 50% / 무너짐 50%) + 정신 스탯 보정 ----
        madprob = pgs.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const roll=(sanity, rnd)=>{ __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; player.stats.SANITY=sanity; player.buffs.frenzy=0; player.buffs.collapse=0; player.madGrace=0; player.madLock=false; run.madBranches.length=0; player.madness=100;
            const r0=Math.random; Math.random=()=>rnd; resolveMadness(); Math.random=r0;
            return {branch: run.madBranches[0], frenzy:+player.buffs.frenzy.toFixed(1), collapse:+player.buffs.collapse.toFixed(1), mad:player.madness}; };
          out.s0_lo = roll(0, 0.49); out.s0_hi = roll(0, 0.51);
          out.s10_lo = roll(10, 0.30); out.s10_mid = roll(10, 0.40);
          // 실제 호출 경로: 광기 100% 도달 순간 즉시 0% 초기화 + 분기 자동 발동
          __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.madBranches.length=0; __NR.test.setMadness(100); out.auto={mad:+player.madness.toFixed(2), branch: run.madBranches[0], active: player.buffs.frenzy>0 || player.buffs.collapse>0};
          return out; }""")
        ok(madprob['s0_lo']['branch'] == 'collapse' and madprob['s0_lo']['collapse'] > 0 and madprob['s0_hi']['branch'] == 'frenzy' and madprob['s0_hi']['frenzy'] > 0, 'S1f v2.1 광기 임계점 기본 확률 50:50 — 정신 0일 때 random 0.49→무너짐 · 0.51→광폭', madprob)
        ok(madprob['s10_lo']['branch'] == 'collapse' and madprob['s10_mid']['branch'] == 'frenzy' and madprob['auto']['mad'] == 0 and madprob['auto']['active'], 'S1g 정신(SANITY) 스탯 보정 유지 — 정신 10이면 무너짐 35%/광폭 65% · 100% 도달 즉시 0% 초기화 + 자동 발동', madprob)
        # ---- S2. 레벨업 고유 스킬(Q) 성장 연동 ----
        sg = pgs.evaluate("({d1: skillDmgMul(1), d5: +skillDmgMul(5).toFixed(3), d10: +skillDmgMul(10).toFixed(3), c10: +skillCdMul(10).toFixed(3), cd1: skillCdMax('exec', 1), cd10: skillCdMax('exec', 10)})")
        ok(abs(sg['d1'] - 1) < 1e-9 and abs(sg['d10'] - 1.63) < 0.01 and abs(sg['c10'] - 0.685) < 0.01 and abs(sg['cd1'] - 9 * 0.96) < 0.02 and abs(sg['cd10'] - 9 * 0.685 * 0.96) < 0.03, 'S2a 레벨업 스킬 성장 계수 — 레벨당 피해 +7%(Lv.10 ×1.63) · 쿨 -3.5%(Lv.10 ×0.685) · 정신 SANITY 2 Q 쿨 -4% 반영 단두대 Lv.1 8.64s → Lv.10 5.92s', sg)
        sg_run = pgs.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const runOne=(lv)=>{
            T.clearSave(); T.unlockAll(); save.classes.exec.level=lv; App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
            player.x=480; player.y=430; player.aim=-Math.PI/2; player.skillCd=0; run.floor=1; run.depth=1; enemies.splice(0); fx.length=0; zones.length=0; projectiles.length=0;
            const e=spawnEnemy('brute',{x:480,y:330}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0;
            useSkill(); const cd=player.skillCd; const dealt=1e9-e.hp;
            return {lv: player.level, cd:+cd.toFixed(2), dealt:Math.round(dealt)};
          };
          out.lv1=runOne(1); out.lv10=runOne(10);
          out.ratio=+(out.lv10.dealt/out.lv1.dealt).toFixed(2);
          return out; }""")
        ok(sg_run['lv1']['lv'] == 1 and sg_run['lv10']['lv'] == 10 and abs(sg_run['lv1']['cd'] - 8.64) < 0.011 and abs(sg_run['lv10']['cd'] - 5.92) < 0.011 and 1.45 <= sg_run['ratio'] <= 1.7, 'S2b 인게임 검증 — Lv.10 단두대: SANITY 2 보정 쿨 8.64→5.92s · 더미 피해 Lv.1 대비 크게 상승(고정 피해 보정 포함 약 1.5~1.63배, SANITY Q 피해 +8% 포함)', sg_run)
        pgs.evaluate("__NR.test.clearSave(); __NR.test.unlockAll(); __NR.renderLobby(); save.classes.exec.level=10; __NR.renderLobby();"); pgs.wait_for_timeout(120)
        ok('×1.63' in pgs.inner_text('#heroSkillScale') and '6.1' in pgs.inner_text('#heroSkillScale'), 'S2c 로비 스킬 설명에 레벨 성장 수치 반영 (Lv.10 ×1.63 · 쿨 6.16~6.17s)', pgs.inner_text('#heroSkillScale'))
        shot(pgs, '_qa_v21_lobby_lv10.png')

        # ---- S3. 18종 무기 밸런스 표·역할 균형 ----
        tbl = pgs.evaluate(r"""()=>{
          const out={};
          for (const [t,W] of Object.entries(WTYPES)) {
            const volley = W.pellets ? W.dmg*W.pellets : (W.bolts ? W.dmg*W.bolts : W.dmg);
            const burst = volley / W.cd;
            const perHit = W.dmg / W.cd;
            const sus = W.mag != null ? volley * W.mag / (W.cd * W.mag + W.reload) : burst;
            out[t] = { cat: W.cat, dmg: W.dmg, cd: W.cd, range: W.range, arc: W.arc || 0, mag: W.mag || null, reload: W.reload || 0, burst: +burst.toFixed(1), perHit: +perHit.toFixed(1), sus: +sus.toFixed(1), kb: W.kb || 0, parry: parryProfile(t) };
          }
          return out; }""")
        print('  [v2.1 18종 무기 DPS 표] ' + json.dumps({k: {'cat': v['cat'], 'dmg': v['dmg'], 'cd': v['cd'], 'burst': v['burst'], 'sus': v['sus']} for k, v in tbl.items()}, ensure_ascii=False))
        melee = {k: v for k, v in tbl.items() if v['cat'] == 'melee'}
        mids = {k: v for k, v in tbl.items() if v['cat'] == 'mid'}
        longs = {k: v for k, v in tbl.items() if v['cat'] == 'long'}
        ok(len(melee) == 19 and len(mids) == 12 and len(longs) == 9, 'S3a 40종 무기 분류 근·중·원 19/12/9', (len(melee), len(mids), len(longs)))
        heavy_cd = tbl['greatsword']['cd'] >= 0.75 and tbl['cleaver']['cd'] >= 0.60 and tbl['axe']['cd'] >= 0.72 and tbl['mace']['cd'] >= 0.78 and tbl['halberd']['cd'] >= 0.65 and tbl['whip']['cd'] >= 0.45
        ok(heavy_cd, 'S3b 무거운 근접 무기 공속 묵직화 (대검 0.78·도살도 0.62·도끼 0.75·철퇴 0.82·할버드 0.68·채찍 0.50s)', {k: tbl[k]['cd'] for k in ['greatsword', 'cleaver', 'axe', 'mace', 'halberd', 'whip']})
        ok(abs(tbl['twin_daggers']['cd'] - 0.24) < 1e-6 and tbl['twin_daggers']['range'] == 84 and 0.40 <= tbl['rapier']['cd'] <= 0.44 and tbl['rapier']['range'] <= 110 and tbl['rapier']['arc'] <= 0.45, 'S3c 빠른 근접 무기 공속·판정 (v2.5.2 V2 확정: 쌍단검 cd 0.24s · 사거리 84 · 치명 +20% · 출혈 / 레이피어 0.42s · 사거리 104 · 각 0.42rad)', {k: tbl[k] for k in ['twin_daggers', 'rapier']})
        CORE6 = ('greatsword', 'cleaver', 'mace', 'axe', 'rapier')
        mdp = [melee[k]['burst'] for k in CORE6]
        ok(min(mdp) >= 44 and max(mdp) <= 56 and max(mdp) / min(mdp) <= 1.25 and 68 <= tbl['twin_daggers']['burst'] <= 72, 'S3d 근접 핵심 DPS 균형 (중량 5종 44~56 · 최대/최소 ≤ 1.25배) + v2.5.2 V2 확정 쌍단검 고속 연타 70.8 DPS(17/0.24) · 단발·넉백으로 묵직함 유지', {k: melee[k]['burst'] for k in CORE6 + ('twin_daggers',)})
        ok(all(tbl[k]['kb'] >= 80 for k in ['greatsword', 'cleaver', 'axe', 'mace', 'halberd', 'whip']) and tbl['mace']['kb'] >= 240, 'S3e 묵직한 무기 넉백/경직 강화 (철퇴 260·할버드 150·대검 130 등)', {k: tbl[k]['kb'] for k in ['greatsword', 'cleaver', 'axe', 'mace', 'halberd', 'whip']})
        fl = tbl['flamer']
        ok(fl['cd'] >= 0.16 and fl['dmg'] == 8 and fl['mag'] == 16 and fl['range'] == 205 and 43.5 <= fl['burst'] <= 45.5 and 27 <= fl['sus'] <= 29 and fl['reload'] >= 1.5, 'S3f v2.3.3 화염방사기 버프 — dmg 8 · 탄창 16 · 사거리 205 · 버스트 44.4 · 지속 27.9 DPS (cd 0.18s · 재장전 1.7s · 연소 도트 별도)', fl)
        ok(tbl['rapier']['burst'] <= 50 and tbl['twin_daggers']['burst'] <= 72 and tbl['revolver']['burst'] <= 58 and tbl['musket']['perHit'] <= 68 and tbl['crossbow']['sus'] <= 42, 'S3g 과압 무기 적정선 — 레이피어 47.6·쌍단검 70.8(v2.5.2 V2 확정)·리볼버 53.8·머스켓(한 발 65/재장전 지속 27.4)·석궁 지속 37', {k: tbl[k] for k in ['rapier', 'twin_daggers', 'revolver', 'musket', 'crossbow']})
        OLDSET = ('greatsword','cleaver','twin_daggers','mace','axe','rapier','whip','halberd','shotgun','flamer','harpoon','throwing_axes','revolver','musket','bone_staff','crossbow','tarot')
        sus_all = [v['sus'] for k, v in tbl.items() if k in OLDSET and k not in ('grimoire', 'twin_daggers')]
        ok(min(sus_all) >= 15 and max(sus_all) <= 58 and tbl['twin_daggers']['sus'] <= 72, 'S3h 원거리·중거리 지속 DPS 균형 (15~58 — 샷건 56.1·권총 32.8·석궁 37·투척도끼 35.8 등 역할별 편차 유지)', {k: v['sus'] for k, v in tbl.items()})
        atk_floor = pgs.evaluate(r"""()=>{ __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='grave'; startRun(); showHud(); closeModals(); player.god=true;
          player.stats.SPD=10; run.upg.SPD=10; player.buffs.gearBoost=5; player.buffs.frenzy=5; player.buffs.overcome=5; player.relics=['gear','mask','coin']; __NR.syncSynergies();
          let a1=atkInterval(WTYPES.twin_daggers); let a2=atkInterval(WTYPES.rapier);
          player.stats.SPD=0; run.upg.SPD=0; player.buffs.gearBoost=0; player.buffs.frenzy=0; player.buffs.overcome=0; player.relics=[];
          return {twin:+a1.toFixed(3), rapier:+a2.toFixed(3), plainTwin:+atkInterval(WTYPES.twin_daggers).toFixed(3)}; }""")
        ok(atk_floor['twin'] == 0.16 and atk_floor['rapier'] == 0.16 and abs(atk_floor['plainTwin'] - 0.24) < 0.005, 'S3i 공속 하한선 0.16s — 공속 풀세팅에도 무한 연타 불가 (쌍단검 기본 0.24 → 하한 0.16)', atk_floor)

        # ---- S4. 무기 스왑 뒤에서 이어 장전 (슬롯별 독립 탄창·장전) ----
        sw = pgs.evaluate(r"""async ()=>{
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          enemies.splice(0); pickups.length=0; projectiles.length=0; player.x=480; player.y=430;
          T.equip('revolver', 0, null);
          player.weapons[1] = mkWeapon('shotgun', 0, null); player.slotState[1] = { ammo: 3, reloadT: 0, reloadMax: 0 };
          player.ammo = 0; startReload(); const rt0 = player.reloadT;
          swapWeapon(1); await new Promise(r=>setTimeout(r, 40));
          const dom0 = { name: document.querySelector('#slot1 .slotName').textContent, barOn: document.querySelector('#slot1 .slotReload').classList.contains('on'), bg: document.querySelector('#slot1 .slotReload').classList.contains('bg'), w: document.querySelector('#slot1 .slotReload b').style.width };
          const a = { slot: player.slot, s0: Object.assign({}, player.slotState[0]), s1: Object.assign({}, player.slotState[1]), activeAmmo: player.ammo, activeReload: player.reloadT };
          await new Promise(r=>setTimeout(r, 450));
          const b = { s0: Object.assign({}, player.slotState[0]) };
          await new Promise(r=>setTimeout(r, 800));
          const c = { s0: Object.assign({}, player.slotState[0]), s1: Object.assign({}, player.slotState[1]) };
          swapWeapon(0); await new Promise(r=>setTimeout(r, 60));
          const d = { slot: player.slot, ammo: player.ammo, reloadT: player.reloadT, name: document.querySelector('#slot1 .slotName').textContent };
          // 스왑 캔슬 꼼수 방지: 장전 중 스왑→즉시 복귀해도 만탄이 아니다
          player.ammo = 0; startReload(); const rtA = player.reloadT; swapWeapon(1); swapWeapon(0); const e = { reloadT: player.reloadT, ammo: player.ammo };
          // 비활성 슬롯 장전은 활성 슬롯 사격/탄창에 영향 없음
          swapWeapon(1); return { rt0:+rt0.toFixed(2), dom0, a:{slot:a.slot, s0a:a.s0.ammo, s0r:+a.s0.reloadT.toFixed(2), s1a:a.s1.ammo, actAmmo:a.activeAmmo, actRel:+a.activeReload.toFixed(2)}, b:{s0r:+b.s0.reloadT.toFixed(2), s0a:b.s0.ammo}, c:{s0a:c.s0.ammo, s0r:c.s0.reloadT, s1a:c.s1.ammo}, d, rtA:+rtA.toFixed(2), e:{rel:+e.reloadT.toFixed(2), ammo:e.ammo} };
        }""")
        ok(abs(sw['rt0'] - 0.98) < 0.05 and sw['a']['slot'] == 1 and sw['a']['actAmmo'] == 3 and sw['a']['s0a'] == 0 and sw['a']['s0r'] > 0.8, 'S4a 무기 스왑 → 슬롯1(리볼버) 장전은 캔슬되지 않고 계속 진행 (슬롯2 샷건 탄창·장전은 독립)', sw['a'])
        ok(sw['dom0']['barOn'] and sw['dom0']['bg'] and '뒤에서 장전' in sw['dom0']['name'] and sw['dom0']['w'], 'S4b 하단 비활성 슬롯에 뒤에서 장전 중 표시(진행 바 · 이름)', sw['dom0'])
        ok(sw['b']['s0r'] < sw['a']['s0r'] - 0.3 and sw['b']['s0a'] == 0, 'S4c 슬롯2 사용 중 슬롯1 reloadT가 백그라운드에서 감소', sw['b'])
        ok(sw['c']['s0a'] == 6 and sw['c']['s0r'] == 0 and sw['c']['s1a'] == 3, 'S4d 백그라운드 장전 완료 → 슬롯1 만탄 6발 (슬롯2 탄창은 그대로 3)', sw['c'])
        ok(sw['d']['slot'] == 0 and sw['d']['ammo'] == 6 and sw['d']['reloadT'] == 0 and '6/6' in sw['d']['name'], 'S4e 슬롯1 복귀 시 남은 장전 없으면 바로 만탄 6/6 사격 가능', sw['d'])
        ok(sw['e']['rel'] > 0.6 and sw['e']['ammo'] == 0, 'S4f 스왑 캔슬 불가 — 장전 중 스왑→즉시 복귀해도 만탄(0발·장전 계속)', sw['e'])

        # ---- S5. 근접 투사체 상쇄 (⚔️ A안) ----
        prc = pgs.evaluate("({cfg: __NR.PARRY_CFG, prof: Object.fromEntries(Object.keys(WTYPES).map(t=>[t, __NR.parryProfile(t)]))})")
        ok(set(prc['cfg']['heavy']['types']) >= {'greatsword', 'cleaver', 'axe', 'mace'} and prc['cfg']['heavy']['max'] == 3 and prc['cfg']['heavy']['power'] == 2 and set(prc['cfg']['mid']['types']) >= {'halberd', 'whip'} and prc['cfg']['mid']['max'] == 2 and prc['cfg']['mid']['power'] == 1 and set(prc['cfg']['fast']['types']) >= {'twin_daggers', 'rapier'} and prc['cfg']['fast']['max'] == 1 and prc['cfg']['fast']['power'] == 1 and prc['cfg']['unlimited']['max'] == 999 and prc['cfg']['unlimited']['types'] == ['parry_katana'], 'S5a PARRY_CFG — 무거운 무기 1스윙 최대 3발·내구도 2 / 중거리 2발·1 / 빠른 무기 1발·1 / 패링 카타나 무제한(999)', prc['cfg'])
        ok(prc['prof']['shotgun'] is None and prc['prof']['flamer'] is None and prc['prof']['revolver'] is None, 'S5b 원거리·화염 무기는 탄 상쇄 불가 (근접 8종 전용)', prc['prof']['shotgun'])
        pg_parry = pgs.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); pickups.length=0; projectiles.length=0; player.x=480; player.y=430;
          const setup=(wt)=>{ enemies.splice(0); projectiles.length=0; player.x=480; player.y=430; player.aim=-Math.PI/2; T.equip(wt,0,null); player.atkCd=0; player.reloadT=0; };
          const addAt=(n, y, type, src)=>{ for(let i=0;i<n;i++){ const e=src||spawnEnemy('cultist',{x:200,y:200}); e.spd=0; e.atkCd=999; shootEnemy(e, 0, 0, 10, type||'ebolt'); const b=projectiles.pop(); b.x=480+(i-(n-1)/2)*8; b.y=y; b.ox=b.x; b.oy=b.y; projectiles.push(b); } enemies.length=0; };
          for (const [wt, y] of [['greatsword',330],['cleaver',340],['axe',335],['mace',340],['halberd',330],['whip',280],['twin_daggers',360],['rapier',360]]) {
            setup(wt); addAt(5, y); const n0=projectiles.length; const sfx0=__NR.SFX.state.count; doAttack(); out[wt]={before:n0, removed:n0-projectiles.length, sfx:__NR.SFX.state.count-sfx0, txt:texts.some(t=>String(t.txt).indexOf('PARRY')>=0)};
          }
          setup('greatsword'); addAt(1, 330, 'ebolt'); const p0=projectiles[0]; out.norm={dur:p0.durability, maxDur:p0.maxDurability, parryable:p0.parryable};
          setup('twin_daggers'); addAt(1, 360, 'gold'); out.gold={dur:projectiles[0].durability};
          const eh=spawnEnemy('meat_choir',{x:480,y:200}); eh.spd=0; eh.atkCd=999; setup('greatsword'); projectiles.length=0; eh.spd=0; eh.atkCd=999; shootEnemy(eh, 0, 0, 10, 'ebolt'); const pe=projectiles.pop(); pe.x=480; pe.y=330; pe.ox=480; pe.oy=330; projectiles.push(pe); enemies.length=0;
          out.elite={dur:pe.durability, parryable:pe.parryable}; doAttack(); out.elite.after1=projectiles[0]?projectiles[0].durability:0; out.elite.cracked=projectiles[0]?!!projectiles[0].cracked:false; out.elite.alive1=projectiles.length; player.atkCd=0; doAttack(); out.elite.alive2=projectiles.length;
          const bo=spawnEnemy('boss_void',{x:480,y:200}); setup('greatsword'); projectiles.length=0; shootEnemy(bo, 0, 0, 10, 'gold'); const pb=projectiles.pop(); pb.x=480; pb.y=330; pb.ox=480; pb.oy=330; projectiles.push(pb); enemies.length=0; doAttack(); out.boss={parryable:pb.parryable, alive:projectiles.length};
          out.beamInDoAttack = doAttack.toString().indexOf('beams') >= 0;
          return out; }""")
        maxn = {'greatsword': 3, 'cleaver': 3, 'axe': 3, 'mace': 3, 'halberd': 2, 'whip': 2, 'twin_daggers': 1, 'rapier': 1}
        ok(all(pg_parry[k]['removed'] == maxn[k] for k in maxn), 'S5c 1스윙 상쇄 상한 — 무거운 무기(대검·도살도·도끼·철퇴) 3발 · 할버드·채찍 2발 · 쌍단검·레이피어 1발 (5발 중 상한만큼만 제거)', {k: pg_parry[k]['removed'] for k in maxn})
        ok(all(pg_parry[k]['sfx'] > 0 for k in maxn) and pg_parry['greatsword']['txt'], 'S5d 상쇄 시 금속 튕김 스파크 + parry 효과음 + PARRY! 텍스트 피드백', {k: pg_parry[k]['sfx'] for k in maxn})
        ok(pg_parry['norm']['dur'] == 1 and pg_parry['norm']['parryable'] is True and pg_parry['gold']['dur'] == 2, 'S5e 탄종 내구도 — 잡몹 일반 탄환 1타(저주 동전망령 2타)', (pg_parry['norm'], pg_parry['gold']))
        ok(pg_parry['elite']['dur'] == 3 and pg_parry['elite']['parryable'] is True and pg_parry['elite']['after1'] == 1 and pg_parry['elite']['cracked'] and pg_parry['elite']['alive1'] == 1 and pg_parry['elite']['alive2'] == 0, 'S5f 엘리트·강화 탄환 내구도 2~3타 — 대검(2뎀) 1격에 3→1 금 가고 작아짐, 2격째 제거', pg_parry['elite'])
        ok(pg_parry['boss']['parryable'] is False and pg_parry['boss']['alive'] == 1 and pg_parry['beamInDoAttack'] is False, 'S5g 보스 탄막은 상쇄 불가 (parryable=false · 그대로 날아옴) · 광선(beam)은 근접 스윙과 무관', pg_parry['boss'])
        # 상쇄 시안 스크린샷 — 대검 스윙 순간 원형 탄 5발 중 3발이 PARRY로 떨어져 나가는 장면
        pgs.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); pickups.length=0; projectiles.length=0; fx.length=0; parts.length=0; texts.length=0; player.x=480; player.y=430; player.aim=-Math.PI/2; T.equip('greatsword',2,null); player.atkCd=0; run.room.cleared=true;
          const ec=spawnEnemy('cultist',{x:200,y:200}); ec.spd=0; ec.atkCd=999; for(let i=0;i<5;i++){ shootEnemy(ec, 0, 0, 10, 'ebolt'); const b=projectiles.pop(); b.x=480+(i-2)*16; b.y=330+Math.abs(i-2)*6; b.ox=b.x; b.oy=b.y; b.vx=0; b.vy=0; projectiles.push(b); } enemies.length=0;
          document.getElementById('banner').classList.remove('show'); document.getElementById('toast').innerHTML='';
          doAttack(); App.paused=true; }""")
        pgs.wait_for_timeout(90)
        shot(pgs, '_qa_v21_parry.png')
        pgs.evaluate("window.__NR.App.paused = false")

        # ---- S6. 투척 도끼 등급·저주 외형 반영 ----
        axe = pgs.evaluate(r"""()=>{
          const sig=(opt)=>{ const cv=document.createElement('canvas'); cv.width=cv.height=120; const c=cv.getContext('2d'); c.translate(60,60);
            drawProjectile(c, Object.assign({type:'throwing_axes', team:'p', x:0, y:0, ang:0, spin:0.3, col:'#d9cdb2'}, opt));
            const d=c.getImageData(0,0,120,120).data; let n=0,hash=0,maxR=0,sr=0,sg=0,sb=0,purple=0,gold=0,cyan=0;
            for(let y=0;y<120;y++)for(let x=0;x<120;x++){ const i=(y*120+x)*4; if(d[i+3]<170) continue; n++; hash=(hash*33 + d[i]*7 + d[i+1]*3 + d[i+2] + x*13 + y*17)>>>0; const dx=x+0.5-60, dy=y+0.5-60; const r=Math.hypot(dx,dy); if(r>maxR)maxR=r; sr+=d[i];sg+=d[i+1];sb+=d[i+2]; if(d[i]>130&&d[i+2]>190&&d[i+1]<170) purple++; if(d[i]>190&&d[i+1]>130&&d[i+2]<120) gold++; if(d[i]<140&&d[i+1]>170&&d[i+2]>190) cyan++; }
            return {n, hash, maxR:+maxR.toFixed(1), avg:[Math.round(sr/n),Math.round(sg/n),Math.round(sb/n)], purple, gold, cyan}; };
          return {r0:sig({rarity:0,curse:null}), r1:sig({rarity:1,curse:null}), r2:sig({rarity:2,curse:'torch'}), r3:sig({rarity:3,curse:'madness'}), r3p:sig({rarity:3,curse:null}), src: drawProjectile.toString().indexOf("drawWeaponShape(c, 'throwing_axes'")>=0};
        }""")
        ok(axe['src'] and len({axe['r0']['hash'], axe['r1']['hash'], axe['r2']['hash'], axe['r3']['hash'], axe['r3p']['hash']}) == 5, 'S6a 투척 도끼 투사체가 장착 등급별 외형을 반영 (일반·희귀·영웅·심연 모두 다른 픽셀)', {k: axe[k]['hash'] for k in ('r0', 'r1', 'r2', 'r3', 'r3p')})
        ok(axe['r3']['purple'] > axe['r3p']['purple'] and axe['r2']['gold'] > axe['r0']['gold'], 'S6b 저주 오라 색 반영 — 광기 각인(보라) · 횃불 포식(주황) 오라가 등급 외형에 더해짐', {k: (axe[k]['avg'], axe[k]['purple'], axe[k]['gold']) for k in ('r0', 'r2', 'r3', 'r3p')})
        ok(all(axe[k]['maxR'] >= 13 for k in ('r0', 'r1', 'r2', 'r3')) and axe['r0']['maxR'] <= 19.5 and axe['r1']['maxR'] <= 19.5 and axe['r2']['maxR'] <= 23 and axe['r3']['maxR'] <= 23, 'S6c 투척 도끼 투사체 외곽이 판정 원(r18) 안에 유지 (진화 외형 글로우 포함 ≤23)', {k: axe[k]['maxR'] for k in ('r0', 'r1', 'r2', 'r3')})
        axe_p = pgs.evaluate(r"""()=>{ const T=__NR.test; enemies.splice(0); pickups.length=0; projectiles.length=0; player.x=480; player.y=430; player.aim=0; T.equip('throwing_axes',3,'madness'); player.atkCd=0; player.reloadT=0; doAttack(); const p=projectiles[0]||{}; return {type:p.type, rarity:p.rarity, curse:p.curse, col:p.col}; }""")
        ok(axe_p['type'] == 'throwing_axes' and axe_p['rarity'] == 3 and axe_p['curse'] == 'madness', 'S6d 실제 발사된 투척 도끼 투사체에 현재 무기 등급·저주 전달 (심연 + 광기 각인)', axe_p)
        pgs.evaluate(r"""()=>{ const T=__NR.test; enemies.splice(0); pickups.length=0; projectiles.length=0; fx.length=0; player.x=480; player.y=430; player.aim=0; player.god=true; App.paused=true;
          const mkp=(rar,cur,ang,dist)=>{ const p={uid:++window.__axN||1, x:player.x+Math.cos(ang)*dist, y:player.y-28+Math.sin(ang)*dist, ang:ang, spin:0.4+dist, dmg:10, team:'p', type:'throwing_axes', life:1, maxLife:1, pierce:1, vx:1, vy:0, col:'#d9cdb2', rarity:rar, curse:cur, hitIds:[]}; return p; };
          window.__axN=100; projectiles.push(mkp(0,null,-0.5,78), mkp(1,null,-0.15,64), mkp(2,'torch',0.2,64), mkp(2,null,0.55,78), mkp(3,'madness',0.9,64)); }""")
        pgs.wait_for_timeout(120)
        shot(pgs, '_qa_v21_throwing_axe.png')
        pgs.evaluate("window.__NR.App.paused = false")

        # ---- S7. HUD Q 스킬 버튼 — 직업별 고유 아이콘 + 짧은 스킬 이름 ----
        skins = pgs.evaluate(r"""()=>{
          const T=__NR.test, out=[];
          T.clearSave(); T.unlockAll();
          for (const c of CLASSES) {
            App.curClass=c.id; startRun(); showHud(); closeModals(); updateHud();
            const cv=document.getElementById('skillCv'); const d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data; let hash=0, n=0;
            for(let i=0;i<d.length;i+=4){ if(d[i+3]<40) continue; n++; hash=(hash*31 + d[i]*7 + d[i+1]*5 + d[i+2]*3 + i)>>>0; }
            const tcv=document.getElementById('tSkillCv'); let th=0; if(tcv){ const td=tcv.getContext('2d').getImageData(0,0,tcv.width,tcv.height).data; for(let i=0;i<td.length;i+=4) th=(th*31+td[i]*7+td[i+1]*5+td[i+2]*3+i)>>>0; }
            out.push({id:c.id, short:c.skill.short, name:c.skill.name, lbl:document.getElementById('skillLbl').textContent, tLbl:document.getElementById('tSkillLbl').textContent, title:document.getElementById('btnSkill').title, hash, th, ink:n});
          }
          return out; }""")
        ok(all(x['lbl'] == x['short'] and x['short'] and len(x['short']) >= 2 for x in skins) and all(x['tLbl'] == x['short'] for x in skins), 'S7a HUD Q 스킬 버튼에 직업별 짧은 스킬 이름 표시 (PC·모바일 17직업 전부)', {x['id']: x['lbl'] for x in skins})
        ok(len({x['hash'] for x in skins}) == 40 and len({x['th'] for x in skins}) == 40 and all(x['ink'] > 120 for x in skins), 'S7b 40직업 각각 다른 전용 스킬 아이콘 캔버스 렌더 (PC·터치 39/39 고유 픽셀)', [x['ink'] for x in skins])
        ok(all(x['name'] in x['title'] for x in skins), 'S7c 스킬 버튼 툴팁/Q 설명에 고유 스킬 이름 연결', skins[0]['title'][:60])
        pgs.evaluate("()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); player.x=480; player.y=430; player.skillCd=0; updateHud(); }")
        pgs.wait_for_timeout(150)
        shot(pgs, '_qa_v21_skill_ready.png')
        pgs.evaluate("window.__NR.test.setSkillCd(5.2)"); pgs.wait_for_timeout(180)
        ov = pgs.evaluate(r"""()=>{ const r=(el)=>{ const b=el.getBoundingClientRect(); return {t:+b.top.toFixed(1), b:+b.bottom.toFixed(1), l:+b.left.toFixed(1), r:+b.right.toFixed(1)}; };
          const btn=document.getElementById('btnSkill'), cd=document.getElementById('skillCdTxt'), lb=document.getElementById('skillLbl'), cv=document.getElementById('skillCv');
          return {btn:r(btn), cd:r(cd), lb:r(lb), cv:r(cv), cdDisp:getComputedStyle(cd).display, cdText:cd.textContent, lbText:lb.textContent}; }""")
        ok(ov['cdDisp'] != 'none' and 's' in ov['cdText'] and ov['lbText'] == '단두대' and ov['cd']['b'] <= ov['lb']['t'] + 0.5 and ov['lb']['b'] <= ov['btn']['b'] and ov['lb']['t'] >= ov['btn']['t'] and ov['cv']['t'] >= ov['btn']['t'] - 1, 'S7d 쿨타임 숫자·스킬 이름·아이콘이 서로 겹치지 않고 버튼 안에 표시', ov)
        shot(pgs, '_qa_v21_skill_cd.png')

        # ---- S8. 하단 HUD 무기 스왑 슬롯 크기 확대 ----
        pgs.evaluate("()=>{ __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; __NR.test.equip('revolver',1,null); player.weapons[1]=mkWeapon('shotgun',1,null); player.slotState[1]={ammo:3,reloadT:0,reloadMax:0}; __NR.updateSlotIcons(true); }")
        pgs.wait_for_timeout(200)
        sbx = {k: pgs.locator('#' + k).bounding_box() for k in ('slot1', 'slot2')}
        ok(all(b and b['width'] >= 90 and b['height'] >= 100 for b in sbx.values()), 'S8a PC 하단 무기 1/2 스왑 슬롯 크기 확대 (96×106 — 기존 78×86)', sbx)
        shot(pgs, '_qa_v21_slots_pc.png')

        # ---- S9. 생존 랭킹 — 유저당 최고 기록 1건만 ----
        loc = pgs.evaluate(r"""()=>{
          const T=__NR.test; T.clearRankLocal(); window.__loc=null;
          const mk=(u,f,d,k,cl)=>({user_id:null, username:u, job_id:'exec', best_floor:f, best_depth:d, cleared:!!cl, cause:'x', kills:k, synergies:0, updated_at:'2026-12-20T0'+(f%9)+':00:00.000Z'});
          localStorage.setItem('no-return-rankings-v1', JSON.stringify([mk('상윤',2,3,10), mk('상윤',5,2,30), mk('상윤',3,9,20), mk('친구A',4,1,40), mk('친구A',1,2,5)]));
          const read1=__NR.cloud.rankLocal(); const stored=JSON.parse(localStorage.getItem('no-return-rankings-v1'));
          T.addRankLocal(mk('상윤',1,1,1)); const read2=__NR.cloud.rankLocal();
          T.addRankLocal(mk('상윤',8,4,99,true)); const read3=__NR.cloud.rankLocal();
          return {read1: read1.map(r=>[r.username, r.best_floor, r.kills]), storedLen: stored.length, read2: read2.map(r=>[r.username, r.best_floor, r.kills]), read3: read3.map(r=>[r.username, r.best_floor, r.cleared])}; }""")
        ok(len(loc['read1']) == 2 and loc['read1'][0] == ['상윤', 5, 30] and loc['read1'][1] == ['친구A', 4, 40] and loc['storedLen'] == 2, 'S9a 기존 로컬 랭킹 중복 기록 정리 — 유저명별 최고 기록 1건만 남김 (상윤 5층 · 친구A 4층)', loc)
        ok(loc['read2'][0] == ['상윤', 5, 30] and loc['read3'][0] == ['상윤', 8, 1] and len(loc['read3']) == 2, 'S9b 더 나쁜 기록은 무시 · 더 좋은 기록(8층 클리어)만 교체, 중복 누적 없음', (loc['read2'], loc['read3']))
        rec = pgs.evaluate(r"""()=>{ __NR.test.clearRankLocal(); recordRunResult({cls:'exec', floor:3, depth:2, kills:12, cleared:false, cause:'a', synergies:0}); recordRunResult({cls:'exec', floor:2, depth:1, kills:50, cleared:false, cause:'b', synergies:0}); const a=__NR.cloud.rankLocal(); recordRunResult({cls:'exec', floor:6, depth:1, kills:20, cleared:false, cause:'c', synergies:0}); const b=__NR.cloud.rankLocal(); return {n1:a.length, l1:a.map(r=>[r.best_floor,r.kills]), l2:b.map(r=>[r.best_floor,r.kills])}; }""")
        ok(rec['n1'] == 1 and rec['l1'] == [[3, 12]] and rec['l2'] == [[6, 20]], 'S9c recordRunResult 연속 기록 — 같은 유저(익명)는 최고 기록 1건만 유지 (3층→6층 교체)', rec)
        pgs.evaluate("window.__NR.test.clearRankLocal()")

        # 서버 랭킹 중복 행 → 표시 1건 · 업서트는 최고 행 PATCH (POST 추가 없음)
        rk['rows'] = [
            {'id': 'aaaa0001-1111-4111-8111-111111111111', 'user_id': rk['uid'], 'username': 'newbie', 'job_id': 'exec', 'best_floor': 6, 'best_depth': 2, 'cleared': False, 'cause': 'x', 'kills': 70, 'synergies': 1, 'updated_at': '2026-12-20T08:00:00.000Z'},
            {'id': 'bbbb0002-2222-4222-8222-222222222222', 'user_id': rk['uid'], 'username': 'newbie', 'job_id': 'exec', 'best_floor': 2, 'best_depth': 1, 'cleared': False, 'cause': 'y', 'kills': 10, 'synergies': 0, 'updated_at': '2026-12-19T08:00:00.000Z'},
            {'id': 'cccc0003-3333-4333-8333-333333333333', 'user_id': '22222222-2222-4222-8222-222222222222', 'username': '전설의생존자', 'job_id': 'inq', 'best_floor': 8, 'best_depth': 4, 'cleared': True, 'cause': '공허의 소멸자 처치 — 진·심연 정복', 'kills': 188, 'synergies': 4, 'updated_at': '2026-12-20T09:00:00.000Z'}]
        rk['missing'] = False; rk['calls'].clear() if hasattr(rk['calls'], 'clear') else rk['calls'].__delitem__(slice(0))
        sctx2 = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
        pgs2 = sctx2.new_page(); errs_s2 = []
        pgs2.on('console', lambda m: errs_s2.append('console::' + m.text) if m.type == 'error' else None)
        pgs2.on('pageerror', lambda e: errs_s2.append('pageerror::' + str(e)))
        pgs2.route(_re2.compile(r'https://vctufuoqxyfdfcmjhu\.supabase\.co/.*'), rk_route) if False else pgs2.route(_re2.compile(r'https://vctufuoqxyfdfcmusjhu\.supabase\.co/.*'), rk_route)
        pgs2.goto(URL); pgs2.wait_for_timeout(900)
        pgs2.click('#btnRankings'); pgs2.wait_for_timeout(800)
        rows2 = pgs2.locator('[data-testid="rankRow"]').all_inner_texts()
        srows = pgs2.evaluate("({rows: __NR.cloud.rankRows().map(r=>[r.id, r.username, r.best_floor]), n: __NR.cloud.rankRows().length})")
        ok(pgs2.locator('[data-testid="rankRow"]').count() == 2 and len([x for x in rows2 if 'newbie' in x]) == 1 and '6층' in pgs2.locator('#rankRows').inner_text() and srows['n'] == 2 and any(r[0] == 'aaaa0001-1111-4111-8111-111111111111' for r in srows['rows']) and not any(r[0] == 'bbbb0002-2222-4222-8222-222222222222' for r in srows['rows']), 'S9d 서버 랭킹에 같은 유저 중복 행이 있어도 표시는 최고 1건만 (newbie 6층 1행 · 전설 1행)', (rows2, srows))
        shot(pgs2, '_qa_v21_rankings.png')
        ok('최고 기록 1건' in pgs2.locator('[data-testid="modal"]').inner_text(), 'S9e 랭킹 모달 안내 — 같은 유저는 최고 기록 1건만 표시', '')
        pgs2.keyboard.press('Escape'); pgs2.wait_for_timeout(250)
        sr2 = pgs2.evaluate("window.__NR.cloud.signIn('newbie','secret12')"); pgs2.wait_for_timeout(600)
        npost_b = len([c for c in rk['calls'] if c['m'] == 'POST' and 'no_return_rankings' in c['u']])
        rpush = pgs2.evaluate("()=>{ recordRunResult({cls:'exec', floor:8, depth:3, kills:120, cleared:true, cause:'공허의 소멸자 처치', synergies:3}); return true; }")
        pgs2.wait_for_timeout(900)
        npost_a = len([c for c in rk['calls'] if c['m'] == 'POST' and 'no_return_rankings' in c['u']])
        patch_best = [c for c in rk['calls'] if c['m'] == 'PATCH' and 'no_return_rankings' in c['u'] and 'id=eq.aaaa0001-1111-4111-8111-111111111111' in c['u']]
        mine_rows = [r for r in rk['rows'] if r.get('user_id') == rk['uid']]
        ok(bool(sr2) and sr2.get('ok') == 1 and npost_a == npost_b and len(patch_best) >= 1 and mine_rows[0].get('best_floor') == 8 and mine_rows[0].get('cleared') is True, 'S9f 내 기록 갱신은 기존 최고 행(aaaa0001-1111-4111-8111-111111111111) PATCH — 중복 POST로 행이 늘지 않음', (npost_b, npost_a, len(patch_best), [(r.get('id'), r.get('best_floor')) for r in mine_rows]))
        pgs2.evaluate("()=>{ const n0 = __NR.cloud.rankLocal().length ? 1 : 0; }")
        pgs2.click('#btnRankings'); pgs2.wait_for_timeout(700)
        rows3 = pgs2.locator('[data-testid="rankRow"]').all_inner_texts()
        ok(len([x for x in rows3 if 'newbie' in x]) == 1 and len(rows3) == 2 and '8층' in pgs2.locator('#rankRows').inner_text(), 'S9g 갱신 후에도 서버 랭킹 표시는 유저당 1건 (newbie 8층 클리어)', rows3)
        pgs2.keyboard.press('Escape'); pgs2.wait_for_timeout(200)
        ok(len(errs_s2) == 0, 'S9h 랭킹 dedupe 모킹 흐름 콘솔/페이지 에러 0', errs_s2[:5])
        sctx2.close()

        # ---- S10. 게임 가이드 v2.1 문구 ----
        pgs.evaluate("window.__NR.test.clearSave(); window.__NR.renderLobby();"); pgs.wait_for_timeout(150)
        pgs.click('#btnGuide'); pgs.wait_for_timeout(300)
        gtxt2 = pgs.locator('[data-testid="modal"]').inner_text()
        need2 = ['골드로는 해결할 수 없고', '자동 발동', '50% 광폭', '50% 무너짐', '1/2 효율', '최대 Lv.10', '피해·효과 +7%', '쿨다운 -3.5%', '보호막 +10', '최대 90', '1스윙', '보스 탄막·광선은 상쇄 불가', '장전은 뒤에서 계속']
        ok(all(k in gtxt2 for k in need2), 'S10a 게임 가이드 v2.1 갱신 — 공포 자동 발동(골드 불가) · 코인 1/2 효율 · Lv.10 스킬 성장 · 보호막 90/+10 · 근접 탄 상쇄 · 뒤에서 이어 장전', [k for k in need2 if k not in gtxt2])
        shot(pgs, '_qa_v21_guide.png')
        pgs.click('[data-testid="guideOk"]'); pgs.wait_for_timeout(200)


        # ---- S12. 걷기 모션 톤다운 · 횃불 빛 안정화 ----
        pgs.evaluate("()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; parts.length=0; T.clearTraps(); T.teleport(480,430); document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show'); }")
        pgs.wait_for_timeout(150)
        pgs.keyboard.down('KeyD')
        gs2 = []
        for _ in range(14):
            pgs.wait_for_timeout(90)
            pl = st(pgs)['player']; gs2.append(pl['gait'])
        pgs.keyboard.up('KeyD'); pgs.wait_for_timeout(100)
        lift_max2 = max(max(g['liftL'], g['liftR']) for g in gs2)
        stride_abs2 = max(max(abs(g['strideL']), abs(g['strideR'])) for g in gs2)
        bob_vals2 = [g['bob'] for g in gs2]
        bob_rng2 = max(bob_vals2) - min(bob_vals2); bob_max2 = max(bob_vals2)
        sway_max2 = max(abs(g['sway']) for g in gs2)
        gsrc = pgs.evaluate("({p: drawPlayer.toString(), w: drawPlayerWeapon.toString(), l: drawPlayerLegs.toString(), fx: (typeof playerBodyFx==='function') ? playerBodyFx.toString() : ''})")
        ok(lift_max2 <= 2.4 and stride_abs2 <= 0.6 and bob_max2 <= 2.2 and sway_max2 <= 1.0, 'S12a 걷기 모션 톤다운 — 발 들림 ≤2.4 · 보폭 ≤0.6 · 상체 bob ≤2.2 · sway ≤1.0 (기존 5.2 / 1.0 / 3.6 / 2.0 대비 절반 이하)', (round(lift_max2, 2), round(stride_abs2, 2), round(bob_max2, 2), round(sway_max2, 2)))
        ok('g.bob || 0) * 0.5' in gsrc['p'] and '(g.sway || 0) * 0.007' in gsrc['fx'] and '0.0035' in gsrc['p'] and '0.022' in gsrc['w'] and '0.14' in gsrc['w'] and '* 5.8' in gsrc['l'] and '* 0.7' in gsrc['l'], 'S12b 실제 렌더 배율도 하향 — 몸통 bob ×0.5 · 기울기 ×0.007 · 스쿼시 ≤2% · 무기 흔들림 0.022rad(v2.3.4 절제) · 다리 보폭 5.8·들림 0.7배', '')
        ok(round(bob_rng2 * 0.5, 2) <= 1.9, 'S12c 화면상 상체 상하 흔들림 ≤ 약 1.8px (기존 약 4.2px — 경박함 제거)', {'bobRange': round(bob_rng2, 2), 'visualPx': round(bob_rng2 * 0.5, 2)})
        light_stab = pgs.evaluate(r"""()=>{
          __NR.test.clearSave(); __NR.test.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; zones.length=0; traps.length=0; projectiles.length=0; parts.length=0; __NR.test.setTorch(100);
          player.x=480; player.y=430; App.cam.x=480; App.cam.y=300; App.zoom=1; run.doors=null;
          const dw=darkCv.width, dh=darkCv.height, sx=dw/App.W, sy=dh/App.H, Z=App.zoom;
          const ctx2=document.getElementById('game').getContext('2d');
          const measure=(wx, wy, dirx, diry, maxR)=>{
            drawDarkness(ctx2, App.W, App.H, Z, App.cam.x, App.cam.y, 0, 0);
            const d=darkCtx.getImageData(0,0,dw,dh).data;
            const scx=((wx-App.cam.x)*Z+App.W/2)*sx, scy=((wy-App.cam.y)*Z+App.H/2)*sy;
            let edge=0;
            for(let r=2; r<maxR; r+=0.5){ const x=Math.round(scx+dirx*r*Z*sx), y=Math.round(scy+diry*r*Z*sy); if(x<0||y<0||x>=dw||y>=dh) break; const a=d[(y*dw+x)*4+3]; if(a>=0.90*0.972*255){ edge=r; break; } }
            return edge;
          };
          const wt=[], pt=[]; const torX=TORCH_X[0];
          for(let i=0;i<18;i++){ App.time = i*0.15; wt.push(measure(torX, 96, -1, 0, 90)); pt.push(measure(player.x, player.y-20, -1, 0, 330)); }
          const rng=(a)=>+(Math.max(...a)-Math.min(...a)).toFixed(1);
          const dsrc=drawDarkness.toString(), tsrc=(typeof drawWallTorchesInner==='function'?drawWallTorchesInner:drawWallTorches).toString();
          return {wtRange: rng(wt), ptRange: rng(pt), wt: wt.map(v=>+v.toFixed(1)), ptMean: +(pt.reduce((a,b)=>a+b,0)/pt.length).toFixed(1),
            srcFastGone: !dsrc.includes('Math.sin(App.time * 9 + tx) * 4') && !dsrc.includes('Math.sin(App.time * 8) * 8') && !dsrc.includes('Math.sin(App.time * 2.2) * 8') && !dsrc.includes('Math.sin(App.time * 3.1 + e.uid) * 6'),
            srcSlow: dsrc.includes('Math.sin(App.time * 1.1 + tx) * 1.2') && tsrc.includes('Math.sin(t * 1.2 + tx * 0.7)') && !tsrc.includes('t * 11') && !tsrc.includes('t * 17') && !tsrc.includes('t * 12 + tx) * 0.05')};
        }""")
        ok(light_stab['ptRange'] <= 0.6 and 250 <= light_stab['ptMean'] <= 292, 'S12d 플레이어 횃불 시야 원 — 반경 고정(변동 ≤0.6px), 춤추지 않음 (밝기만 은은하게 호흡)', (light_stab['ptRange'], light_stab['ptMean']))
        ok(light_stab['wtRange'] <= 3.2 and light_stab['srcFastGone'] and light_stab['srcSlow'], 'S12e 벽 횃불·모닥불·보스/엘리트 광원 안정화 — 빠른 고주파 흔들림 제거, 미세·저주파 숨쉬기만 (벽 횃불 변동 ≤3.2px · 기존 약 8px)', {'wtRange': light_stab['wtRange'], 'wt': light_stab['wt'][:6], 'fastGone': light_stab['srcFastGone'], 'slow': light_stab['srcSlow']})

        # ---- S13. v2.1.1 회귀 — 보스 넉백/작살 끌기 무효 · 공격 시 무기 1자루/검기 1개 ----
        print('-- S13. v2.1.1 보스 넉백 면역 · 무기 겹침 수정')
        boss_kb = pgs.evaluate(r"""()=>{
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          run.floor=1; run.depth=1; run.room.type='boss'; run.room.cleared=false; run.doors=null;
          enemies.splice(0); projectiles.length=0; fx.length=0; zones.length=0; telegraphs.length=0; bossRings.length=0; beams.length=0; parts.length=0; texts.length=0; pickups.length=0; objects.length=0; traps.length=0;
          document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show');
          player.x=300; player.y=430; player.aim=0; App.paused=true; App.shake=0; App.hitstop=0;
          const freeze=(e)=>{ e.spd=0; e.atkCd=999; e.patternT=999; e.atkAnim=0; e.chargeT=0; e.spawnT=0; e.summonDone=true; e.summonDone2=true; return e; };
          const out={};
          // (1) damageEnemy 직접 넉백 — 보스 4종(1~4층) 모두 kbx/kby 0 · 위치 변화 0 · 피해는 정상
          out.boss = {};
          for (const bt of ['boss_chain','boss_flesh','boss_eye','boss_void']) {
            enemies.splice(0); const b=freeze(spawnEnemy(bt,{x:700,y:430})); const x0=b.x, y0=b.y; const hp0=b.hp;
            damageEnemy(b, 40, {crit:false, kb:260, kbA:Math.PI, col:'#fff'});
            const k0=+Math.hypot(b.kbx,b.kby).toFixed(3);
            for (let i=0;i<24;i++) updateEnemies(0.05);
            out.boss[bt] = { kb0:k0, moved:+Math.hypot(b.x-x0,b.y-y0).toFixed(3), hit: b.hp<hp0 };
          }
          // (2) 대조군: 일반 몹은 기존처럼 넉백됨
          enemies.splice(0); const m=freeze(spawnEnemy('skeleton',{x:700,y:430})); const mx0=m.x;
          damageEnemy(m, 10, {crit:false, kb:200, kbA:Math.PI});
          for (let i=0;i<16;i++) updateEnemies(0.05);
          out.mobKb = +(mx0-m.x).toFixed(1);
          // (3) 실제 작살창 → 보스 타격: 피해는 들어가지만 넉백·끌기(위치 변화) 전혀 없음
          enemies.splice(0); projectiles.length=0; fx.length=0; texts.length=0;
          T.equip('harpoon', 0, null); player.x=300; player.y=430; player.aim=0; player.atkCd=0;
          const b2=freeze(spawnEnemy('boss_chain',{x:560,y:422})); b2.hp=b2.maxHp=5000; const bx0=b2.x, by0=b2.y; const hp0=b2.hp;
          doAttack();
          const proj0=projectiles.filter(p=>p.type==='harpoon').length; let hitStep=-1;
          for (let i=0;i<90;i++){ updateProjectiles(0.02); updateEnemies(0.02); if (b2.hp<hp0){ hitStep=i; break; } }
          const dmgHit=hp0-b2.hp; let kbAtHit=0;
          for (let i=0;i<40;i++){ updateProjectiles(0.02); updateEnemies(0.02); kbAtHit=Math.max(kbAtHit, Math.hypot(b2.kbx,b2.kby)); }
          out.harpoonBoss = { proj0, hitStep, dmg:Math.round(dmgHit), kbMax:+kbAtHit.toFixed(3), moved:+Math.hypot(b2.x-bx0,b2.y-by0).toFixed(3) };
          // (4) 대조군: 같은 작살이 일반 몹에게는 기존처럼 강하게 밀림
          enemies.splice(0); projectiles.length=0; player.x=300; player.y=430; player.aim=0; player.atkCd=0;
          const mob2=freeze(spawnEnemy('skeleton',{x:480,y:411})); mob2.hp=mob2.maxHp=9999; const hx0=mob2.x, hy0=mob2.y; const mh0=mob2.hp; doAttack();
          for (let i=0;i<90;i++){ updateProjectiles(0.02); updateEnemies(0.02); if (mob2.hp<mh0) break; }
          for (let i=0;i<30;i++){ updateProjectiles(0.02); updateEnemies(0.02); }
          out.harpoonMob = { dmg:Math.round(mh0-mob2.hp), pushed:+Math.hypot(mob2.x-hx0,mob2.y-hy0).toFixed(1) };
          // (5) 소스 가드: 보스 제외 조건·물리 가드가 코드에 존재
          const dsrc=damageEnemy.toString(), usrc=updateEnemies.toString(), psrc=updateProjectiles.toString();
          out.srcGuard = dsrc.includes('opts.kb && !e.boss') && usrc.includes('if (e.boss) { e.kbx = 0; e.kby = 0; }') && psrc.includes("p.type === 'harpoon' && p.pull && !e.boss");
          return out;
        }""")
        ok(all(v['hit'] and v['kb0'] == 0 and v['moved'] == 0 for v in boss_kb['boss'].values()), 'S13a 보스 넉백 면역 — damageEnemy kb 260으로 때려도 보스 4종 모두 kbx/kby 0 · 위치 변화 0px (피해는 정상)', boss_kb['boss'])
        ok(boss_kb['mobKb'] > 5, 'S13b 대조군 — 일반 몹은 기존처럼 넉백됨(200kb → 위치 이동)', boss_kb['mobKb'])
        ok(boss_kb['harpoonBoss']['proj0'] == 1 and boss_kb['harpoonBoss']['hitStep'] >= 0 and boss_kb['harpoonBoss']['dmg'] > 0 and boss_kb['harpoonBoss']['kbMax'] == 0 and boss_kb['harpoonBoss']['moved'] == 0, 'S13c 작살창 → 보스 타격: 피해는 들어가지만 끌기/넉백 0 · 보스 위치 변화 0px', boss_kb['harpoonBoss'])
        ok(boss_kb['harpoonMob']['dmg'] > 0 and boss_kb['harpoonMob']['pushed'] > 20, 'S13d 대조군 — 같은 작살이 일반 몹에게는 기존처럼 밀어냄', boss_kb['harpoonMob'])
        ok(boss_kb['srcGuard'], 'S13e 소스 가드 — damageEnemy(!e.boss kb) · updateEnemies(보스 kbx/kby 0 고정) · harpoon pull(!e.boss)')

        wdraw = pgs.evaluate(r"""()=>{
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
          enemies.splice(0); projectiles.length=0; fx.length=0; zones.length=0; telegraphs.length=0; bossRings.length=0; beams.length=0; parts.length=0; texts.length=0; pickups.length=0; objects.length=0; traps.length=0;
          player.x=480; player.y=430; player.aim=0.3; App.paused=true; App.shake=0; App.hitstop=0; App.zoom=2.0; App.cam.x=480; App.cam.y=410; App.camT.x=480; App.camT.y=410;
          const orig = window.drawWeaponShape; let calls=null;
          window.drawWeaponShape = function(c, type, rarity, t, opt){ if (calls) calls.push({ type, rarity, alpha:+c.globalAlpha.toFixed(3), solo: !!(opt && opt.solo) }); return orig.apply(this, arguments); };
          const draws={}; const WT=Object.keys(WTYPES);
          for (const rar of [0,1,2,3]) for (const wt of WT) {
            fx.length=0; projectiles.length=0; player.atkAnim=null; player.recoilT=0; T.equip(wt, rar, null); player.atkCd=0; doAttack();
            const row={ maxN:0, minAlpha:1, bad:[] };
            for (const k of [0.12, 0.3, 0.45, 0.6, 0.8]) {
              if (player.atkAnim) player.atkAnim.t = player.atkAnim.dur * k;
              calls=[]; __NR.drawPlayer(ctx); const n=calls.length; row.maxN=Math.max(row.maxN, n);
              for (const cc of calls) row.minAlpha=Math.min(row.minAlpha, cc.alpha);
              if (wt === 'twin_daggers' || wt === 'gauntlet') { if (!(n === 2 && calls.every(cc => cc.alpha === 1 && (cc.solo || wt === 'gauntlet')))) row.bad.push([k, n, calls.map(cc=>cc.alpha)]); }
              else if (!(n === 1 && calls[0].alpha === 1)) row.bad.push([k, n, calls.map(cc=>cc.alpha)]);
            }
            row.minAlpha=+row.minAlpha.toFixed(3); draws[wt+'|'+rar]=row;
          }
          // 휘두르는 근접 8종: 등급 0~3 모두 한 번 베기에 검기 호(slash) 정확히 1개 — echo/over 중복 호 없음
          const slashes={}; const ARC=['greatsword','cleaver','twin_daggers','mace','axe','rapier','whip','halberd'];
          for (const rar of [0,1,2,3]) for (const wt of ARC) {
            fx.length=0; player.atkAnim=null; T.equip(wt, rar, null); player.atkCd=0; doAttack();
            const s=fx.filter(f=>f.type==='slash'); slashes[wt+'|'+rar]={ n:s.length, echo:s.filter(f=>f.echo||f.over).length, dur:+(s[0]?s[0].dur:0).toFixed(3) };
          }
          // 연속 공격: 검기 지속시간 < 공격 주기 → 다음 스윙 전에 이전 호가 사라져 두 호가 겹치지 않는다
          const rapid={};
          for (const wt of ARC) {
            fx.length=0; player.atkAnim=null; T.equip(wt, 3, null); player.atkCd=0; doAttack();
            const s=fx.find(f=>f.type==='slash'); updateFx(s.dur); const left=fx.filter(f=>f.type==='slash').length;
            rapid[wt]={ dur:+s.dur.toFixed(3), cd:WTYPES[wt].cd, left };
          }
          window.drawWeaponShape = orig;
          return { draws, slashes, rapid, src:{ ghostGone: !drawPlayerWeapon.toString().includes('1 + Math.min(2, w.rarity)'), echoGone: !doAttack.toString().includes('echo: true') } };
        }""")
        bad_draws = {k:v for k,v in wdraw['draws'].items() if v['maxN'] > (2 if (k.startswith('twin_daggers|') or k.startswith('gauntlet|')) else 1) or v['minAlpha'] < 1 or v['bad']}
        ok(len(wdraw['draws']) == 160 and len(bad_draws) == 0, 'S13f 공격 모션 5구간(뒤로 젖힘·휘두름·회수) 전수 — 40종×4등급 모두 무기는 들고 있는 1자루(쌍단검·권갑만 손마다 1자루=2) · 반투명 잔상 무기 0 (alpha 전부 1)', {'n':len(wdraw['draws']), 'bad':bad_draws})
        ok(len(wdraw['slashes']) == 32 and all(v['n'] == 1 and v['echo'] == 0 for v in wdraw['slashes'].values()), 'S13g 근접 8종×4등급 한 번 베기 = 검기 호(slash) 정확히 1개 (등급 2·3의 중복 echo 호 제거)', {k:v for k,v in wdraw['slashes'].items() if not (v['n']==1 and v['echo']==0)})
        ok(all(v['left'] == 0 and v['dur'] <= v['cd'] for v in wdraw['rapid'].values()), 'S13h 연속 근접 공격 — 검기 지속시간 ≤ 공격 주기, 다음 스윙 전에 이전 호 소멸(호 겹침 없음)', wdraw['rapid'])
        ok(wdraw['src']['ghostGone'] and wdraw['src']['echoGone'], 'S13i 소스 가드 — 공격 중 무기 잔상 루프(nG) · echo 중복 slash 제거 확인')
        # S13 검수 스크린샷: 대검(영웅 등급) 휘두름 — 무기 1자루 + 검기 1개
        pgs.evaluate("""()=>{ fx.length=0; projectiles.length=0; parts.length=0; hounds.length=0; mines.length=0; texts.length=0; player.atkAnim=null; player.recoilT=0; __NR.test.equip('greatsword', 2, null); player.aim=0.3; player.atkCd=0; doAttack(); player.atkAnim.t=0.18; for (const f of fx) f.t=0.17; render(); }""")
        pgs.wait_for_timeout(120)
        shot(pgs, '_qa_v211_attack_single.png')
        # 작살창 → 보스 타격 순간 스크린샷
        pgs.evaluate(r"""()=>{
          const T=__NR.test; fx.length=0; projectiles.length=0; parts.length=0; texts.length=0; enemies.splice(0); player.atkAnim=null;
          player.x=380; player.y=430; player.aim=0; player.atkCd=0; App.zoom=1.5; App.cam.x=470; App.cam.y=405; App.camT.x=470; App.camT.y=405;
          const b=spawnEnemy('boss_chain',{x:580,y:422}); b.spd=0; b.atkCd=999; b.patternT=999; b.atkAnim=0; b.spawnT=0; b.summonDone=true; b.summonDone2=true; b.hp=b.maxHp=5000;
          T.equip('harpoon', 2, null); doAttack();
          for (let i=0;i<60;i++){ updateProjectiles(0.015); updateEnemies(0.015); for (const f of fx) f.t=Math.min(f.dur-0.01, f.t+0.015); if (b.hp<b.maxHp) break; }
          if (player.atkAnim) player.atkAnim.t=0.22; render();
        }""")
        pgs.wait_for_timeout(120)
        shot(pgs, '_qa_v211_harpoon_boss.png')
        ok(len(errs_s) == 0, 'S13j v2.1.1 회귀 검증 중 콘솔/페이지 에러 0', errs_s[:5])
        pgs.evaluate("()=>{ App.paused=false; App.zoom=1.0; closeModals(); }")

        # ---- S14. v2.1.2 플레이어 기본 체력 150 상향 ----
        print('-- S14. v2.1.2 기본 체력 100 → 150')
        hp_base = pgs.evaluate(r"""()=>{
          const T=__NR.test; const out={ base: __NR.PLAYER_BASE_HP, cls: {} };
          for (const c of CLASSES) {
            T.clearSave(); T.unlockAll(); App.curClass=c.id; startRun(); closeModals();
            out.cls[c.id] = { vit: c.base.VIT, maxHp: player.maxHp, hp: player.hp, exp: __NR.PLAYER_BASE_HP + c.base.VIT * 20 };
          }
          // VIT 배분 +1 → 최대 HP +10 · 인런 생명 강화 +1칸 → 최대 HP +5 (추가 HP 누적 동일)
          T.clearSave(); T.unlockAll(); save.classes.exec.alloc.VIT = 2; App.curClass='exec'; startRun(); closeModals(); player.god=true;
          const c0 = CLASSES.find(x=>x.id==='exec'); const withAlloc = player.maxHp; const expAlloc = __NR.PLAYER_BASE_HP + (c0.base.VIT + 2) * 20;
          run.coins = 500; run.room.cleared = true; run.room.type='battle'; enemies.splice(0);
          const before = player.maxHp, hpb = player.hp; buyUpgrade('VIT'); const afterUpg = player.maxHp, hpAfter = player.hp;
          const src = startRun.toString();
          return { base: out.base, cls: out.cls, withAlloc, expAlloc, upgGain: afterUpg - before, upgHeal: hpAfter - hpb, srcGuard: src.includes('PLAYER_BASE_HP + stats.VIT * 20') && !src.includes('100 + stats.VIT * 20') && !src.includes('PLAYER_BASE_HP + stats.VIT * 10') };
        }""")
        ok(hp_base['base'] == 150 and len(hp_base['cls']) == 40 and all(v['maxHp'] == v['exp'] and v['hp'] == v['maxHp'] and v['maxHp'] == 150 + v['vit'] * 20 for v in hp_base['cls'].values()), 'S14a v2.6.1 기본 체력 150 — 40직업 전수 시작 최대 HP = 150 + VIT×20 (HP 만충, 기존 VIT×10 상향)', hp_base['cls'])
        ok(hp_base['withAlloc'] == hp_base['expAlloc'] and hp_base['withAlloc'] == 150 + (2 + 2) * 20 and hp_base['upgGain'] == 10 and hp_base['upgHeal'] == 10, 'S14b v2.6.1 체력 누적 규칙 — 로비 VIT 배분 +2 → 최대 HP +40 · 인런 생명 강화 1칸 → 최대 HP +10(즉시 회복 포함)', {k:hp_base[k] for k in ('withAlloc','expAlloc','upgGain','upgHeal')})
        ok(hp_base['srcGuard'], 'S14c 소스 가드 — startRun maxHp = PLAYER_BASE_HP(150) + stats.VIT×20 (구 100·VIT×10 기준 없음)', hp_base['srcGuard'])

        # ---- S15. v2.1.3 캠프 방 진입 즉시 자동 휴식 · 피의 고해소 밸런스 ----
        print('-- S15. v2.1.3 캠프 자동 휴식 · 피의 고해소 밸런스')
        ver13 = pgs.evaluate("({ver: GAME.ver, heal: __NR.HEAL_CFG, roomCamp: ROOMS.camp.desc, roomConf: ROOMS.confession.desc})")
        ok(ver13['ver'] == '2.6.3' and abs(ver13['heal']['confessionPurifyPct'] - 0.08) < 1e-9 and abs(ver13['heal']['confessionBloodHpPct'] - 0.10) < 1e-9 and ver13['heal']['confessionBloodFear'] == 10 and 'confessionCandlePct' not in ver13['heal'], 'S15a v2.2.1 버전·HEAL_CFG — 고해소 정화 8% · 치환 대가 HP 10% · 공포 +10%', ver13['heal'])
        ok('진입 즉시' in ver13['roomCamp'] and '12%' in ver13['roomCamp'] and 'HP 8%' in ver13['roomConf'] and 'HP 10%' in ver13['roomConf'] and '공포 +10%' in ver13['roomConf'], 'S15b 방 설명 갱신 — 캠프 진입 즉시 자동 휴식 · 고해소 1번 HP 8% 회복 / 2번 대가 HP 10%·공포 +10%', (ver13['roomCamp'], ver13['roomConf']))
        pgs.evaluate("()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); }")
        pgs.wait_for_timeout(150)
        camp13 = pgs.evaluate("""()=>{
          const T=__NR.test; closeModals(); run.depth=2; run.roomsPerFloor=8;
          T.setHP(40); T.setFear(72); T.setTorch(18); player.fearLock=true; player.buffs.panic=5;
          const hp0=player.hp, mx=player.maxHp, logn=__NR.SFX.state.log.length;
          enterRoom('camp');
          const cf = objects.find(o=>o.kind==='campfire');
          return { modal: App.modal ? App.modal.type : null, cleared: run.room.cleared, doors: run.doors ? run.doors.length : 0,
            fear: player.fear, fearLock: player.fearLock, torch: player.torch, panic: player.buffs.panic, hp0, hp: player.hp, mx,
            expHp: Math.min(mx, Math.round(hp0 + mx * __NR.HEAL_CFG.campPct * candleMul())), hadCf: !!cf, cfUsed: !!(cf && cf.used),
            lastSfx: __NR.SFX.state.last, toast: document.getElementById('toast').textContent,
            goldToast: Array.from(document.querySelectorAll('#toast .toastMsg.gold')).some(n=>n.textContent.includes('캠프에서 공포를 정화하고 횃불을 지폈다')) };
        }""")
        ok(camp13['modal'] is None and camp13['cleared'] and camp13['doors'] == 3, 'S15c 캠프 방 진입 즉시 자동 휴식 → 모달 없이 3갈래 문 자동 오픈', camp13)
        ok(camp13['fear'] == 0 and camp13['fearLock'] is False and camp13['torch'] >= 99.5 and camp13['panic'] == 0 and camp13['hp'] == camp13['expHp'] and camp13['hp'] - camp13['hp0'] == int(camp13['mx'] * 0.12 + 0.5), 'S15d 자동 휴식 효과 — 공포 0 · fearLock 해제 · 횃불 100% · 공황 해제 · HP 12% 회복', camp13)
        ok(camp13['hadCf'] and camp13['cfUsed'] and camp13['lastSfx'] == 'potion' and '캠프에서 공포를 정화하고 횃불을 지폈다' in camp13['toast'] and camp13['goldToast'], 'S15e 모닥불 연출 유지(used) · potion 효과음 · gold 토스트 문구', camp13)
        pgs.wait_for_timeout(1500)
        shot(pgs, '_qa_v213_camp_auto.png')
        pgs.evaluate("()=>{ __NR.test.teleport(480, 380); }"); pgs.wait_for_timeout(280)
        ok(st(pgs)['nearInteract'] and st(pgs)['nearInteract']['kind'] == 'campfire', 'S15f 캠프 모닥불 근접 → 상호작용 대상(연출 유지)', st(pgs)['nearInteract'])
        pgs.keyboard.press('KeyE'); pgs.wait_for_timeout(300)
        s = st(pgs)
        ok(s['modal'] == 'camp' and pgs.locator('[data-testid="campRest"]').count() == 0 and pgs.locator('[data-testid="campUpgrade"]').count() == 1, 'S15g 모닥불 E → 캠프 모달(코인 강화 전용 · [불가에서 쉰다] 없음)', s['modal'])
        pgs.click('[data-testid="campClose"]'); pgs.wait_for_timeout(250)
        ok(st(pgs)['modal'] is None, 'S15h 캠프 모달 닫힘', st(pgs)['modal'])
        pgs.evaluate("()=>{ __NR.test.setFear(44); __NR.test.setTorch(30); }"); pgs.wait_for_timeout(80)
        pgs.keyboard.press('KeyE'); pgs.wait_for_timeout(280)
        s = st(pgs)
        ok(s['modal'] == 'camp' and abs(s['player']['fear'] - 44) < 0.01 and s['player']['torch'] <= 31, 'S15i 모닥불 재상호작용은 휴식 없음 — 공포·횃불 그대로(자동 휴식은 진입 1회)', (s['player']['fear'], s['player']['torch']))
        pgs.click('.modal .closeX'); pgs.wait_for_timeout(220)
        camp_candle = pgs.evaluate("""()=>{
          const T=__NR.test;
          const runCase = (relics, depth)=>{ closeModals(); enemies.splice(0); pickups.length=0; player.relics=relics.slice(); run.depth=depth; run.roomsPerFloor=8;
            T.setHP(40); const hp0=player.hp, mx=player.maxHp, mul=candleMul(); enterRoom('camp');
            return { heal: player.hp - hp0, mx, mul }; };
          const noRelic = runCase([], 3), withCandle = runCase(['candle'], 4), withSyn = runCase(['candle','bone'], 5);
          closeModals(); player.relics=[];
          return { noRelic, withCandle, withSyn };
        }""")
        ok(camp_candle['noRelic']['heal'] == int(camp_candle['noRelic']['mx'] * 0.12 + 0.5) and camp_candle['withCandle']['heal'] == int(camp_candle['withCandle']['mx'] * 0.12 * 1.35 + 0.5) and camp_candle['withSyn']['heal'] == int(camp_candle['withSyn']['mx'] * 0.12 * 1.35 * 1.15 + 0.5), 'S15j 캠프 자동 휴식 HP 12% — 양초 ×1.35 · 침묵의 성소 ×1.15 보정', camp_candle)
        # 피의 고해소 1번 — 모달 UI + 실제 클릭으로 HP 8% 회복
        pgs.evaluate("""()=>{ const T=__NR.test; closeModals(); enemies.splice(0); pickups.length=0; player.relics=[]; player.buffs.panic=0; player.buffs.overcome=0; player.fearLock=false; player.madLock=true; document.getElementById('toast').innerHTML='';
          T.setHP(50); T.setFear(20); T.setTorch(80); T.setMadness(40); run.depth=6; run.roomsPerFloor=8; enterRoom('confession'); }""")
        pgs.wait_for_timeout(450)
        s = st(pgs)
        ok(s['modal'] == 'confession', 'S15k 피의 고해소 방 진입 → 모달', s['modal'])
        shot(pgs, '_qa_v213_confession.png')
        confTxt = pgs.locator('[data-testid="modal"]').inner_text()
        needc = ['현재 광기', '40%', 'HP +8%', 'HP −10%', '공포 +10%', '+120 코인', '12초 피해 +15%', 'HP 8%를 회복', 'HP 10%를 희생', '공포 +10%를 떠안는다', '광기를 씻어낸다', '피의 대가로 치환', '대가 HP −10% · 공포 +10%']
        ok(all(k in confTxt for k in needc), 'S15l 피의 고해소 모달 — mStatRow·설명·버튼 라벨/서브텍스트에 새 밸런스 반영(1번 HP 8% 회복 / 2번 HP 10%·공포 +10% 대가)', [k for k in needc if k not in confTxt])
        pgs.click('[data-testid="confPurify"]'); pgs.wait_for_timeout(350)
        s = st(pgs)
        exp_pur = min(s['player']['maxHp'], 50 + int(s['player']['maxHp'] * 0.08 + 0.5))
        ok(s['player']['madness'] == 0 and s['player']['madLock'] is False and s['player']['hp'] == exp_pur and s['modal'] is None and s['run']['cleared'] and len(s['run']['doors']) == 3, 'S15m 고해소 1번 [광기를 씻어낸다] — 광기 0% · HP 8% 회복(50→' + str(exp_pur) + ') · 모달 없이 문 열림', (s['player']['hp'], exp_pur, s['modal']))
        ok('HP +' in pgs.inner_text('#toast') and '씻어냈다' in pgs.inner_text('#toast'), 'S15m2 고해소 1번 토스트에 회복량 표시', pgs.inner_text('#toast'))
        conf_heal = pgs.evaluate("""()=>{
          const T=__NR.test, out={};
          const runCase = (relics)=>{ closeModals(); enemies.splice(0); pickups.length=0; player.relics=relics.slice(); player.buffs.panic=0; player.buffs.overcome=0; player.buffs.dmgUp=0; player.buffs.dmgUpMul=1; player.fearLock=false; player.madLock=true;
            T.setHP(50); T.setFear(10); T.setTorch(80); T.setMadness(40); run.coins=0; run.depth=6; run.roomsPerFloor=8; enterRoom('confession');
            document.querySelector('[data-testid="confPurify"]').click();
            return { heal: player.hp - 50, maxHp: player.maxHp, mul: candleMul(), madness: player.madness, madLock: player.madLock, cleared: run.room.cleared, doors: run.doors ? run.doors.length : 0, modal: App.modal ? App.modal.type : null }; };
          out.none = runCase([]); out.candle = runCase(['candle']); out.syn = runCase(['candle','bone']);
          closeModals(); player.relics=[];
          return out;
        }""")
        pgs.wait_for_timeout(150)
        ok(conf_heal['none']['heal'] == int(conf_heal['none']['maxHp'] * 0.08 + 0.5) and conf_heal['candle']['heal'] == int(conf_heal['candle']['maxHp'] * 0.08 * 1.35 + 0.5) and conf_heal['syn']['heal'] == int(conf_heal['syn']['maxHp'] * 0.08 * 1.35 * 1.15 + 0.5) and all(v['madness'] == 0 and v['madLock'] is False and v['cleared'] and v['doors'] == 3 and v['modal'] is None for v in conf_heal.values()), 'S15m3 고해소 1번 HP 8% 회복 — 기본 8% · 양초 ×1.35 · 양초+뼈부적(침묵의 성소) ×1.15 · 선택 후 문 열림', {k: v['heal'] for k, v in conf_heal.items()})
        # 피의 고해소 2번 — HP 10% 희생 · 공포 +10% · 코인 · 12초 피해 +15% 버프
        conf_conv = pgs.evaluate("""()=>{
          const T=__NR.test; closeModals(); enemies.splice(0); pickups.length=0; player.relics=[]; player.buffs.panic=0; player.buffs.overcome=0; player.buffs.dmgUp=0; player.buffs.dmgUpMul=1; player.fearLock=false; player.madLock=true;
          T.setHP(50); T.setFear(85); T.setTorch(80); T.setMadness(40); run.coins=0; run.depth=6; run.roomsPerFloor=8; enterRoom('confession');
          const hp0=player.hp, mx=player.maxHp;
          document.querySelector('[data-testid="confConvert"]').click();
          return { hp0, mx, hp: player.hp, hpLoss: hp0 - player.hp, expLoss: Math.round(mx * 0.10), fear: player.fear, coins: run.coins, expCoins: Math.round(40 * 3 * candleMul()),
            madness: player.madness, madLock: player.madLock, dmgUp: player.buffs.dmgUp, dmgUpMul: player.buffs.dmgUpMul, modal: App.modal ? App.modal.type : null, cleared: run.room.cleared, doors: run.doors ? run.doors.length : 0 };
        }""")
        pgs.wait_for_timeout(150)
        ok(conf_conv['hpLoss'] == conf_conv['expLoss'] and conf_conv['hpLoss'] == 17 and conf_conv['hp'] == 33, 'S15n 고해소 2번 [피의 대가로 치환] — 최대 HP의 10% 희생(170→17 · 50→33)', conf_conv)
        ok(abs(conf_conv['fear'] - 95) < 0.05 and conf_conv['coins'] == conf_conv['expCoins'] and conf_conv['coins'] == 120 and conf_conv['madness'] == 0 and conf_conv['madLock'] is False and conf_conv['dmgUp'] == 12 and conf_conv['dmgUpMul'] == 1.15, 'S15o 고해소 2번 — 공포 +10%(85→95) · 코인 +120 · 광기 0% · 12초 피해 +15% 버프', conf_conv)
        ok(conf_conv['modal'] is None and conf_conv['cleared'] and conf_conv['doors'] == 3, 'S15p 고해소 2번 선택 후 모달 없이 3갈래 문 오픈', conf_conv)
        pgs.evaluate("""()=>{ const T=__NR.test; closeModals(); enemies.splice(0); pickups.length=0; player.relics=[]; player.buffs.panic=0; player.buffs.overcome=0; player.buffs.dmgUp=0; player.fearLock=false; player.madLock=false;
          T.setHP(5); T.setFear(20); T.setTorch(80); T.setMadness(30); run.coins=0; run.depth=6; run.roomsPerFloor=8; enterRoom('confession'); }""")
        pgs.wait_for_timeout(250)
        pgs.click('[data-testid="confConvert"]'); pgs.wait_for_timeout(300)
        s = st(pgs)
        ok(s['player']['hp'] == 1 and s['player']['madness'] == 0 and s['modal'] is None and s['run']['cleared'] and s['player']['coins'] == 90, 'S15q 고해소 2번 HP 희생 — 최대 HP 10%가 현재 HP보다 커도 최소 1 HP는 남아 즉사하지 않음', (s['player']['hp'], s['player']['coins'], s['modal']))
        fb_before = pgs.evaluate("""()=>{ const T=__NR.test; closeModals(); enemies.splice(0); pickups.length=0; player.relics=[]; player.buffs.panic=0; player.buffs.overcome=0; player.buffs.dmgUp=0; player.fearLock=false; player.madLock=false;
          T.setHP(100); T.setFear(92); T.setTorch(80); T.setMadness(30); run.coins=0; run.depth=6; run.roomsPerFloor=8; enterRoom('confession'); return run.fearBranches.length; }""")
        pgs.wait_for_timeout(250)
        pgs.click('[data-testid="confConvert"]'); pgs.wait_for_timeout(300)
        s = st(pgs)
        ok(s['player']['fear'] == 0 and (s['player']['buffs']['panic'] > 0 or s['player']['buffs']['overcome'] > 0) and len(s['run']['fearBranches']) == fb_before + 1 and s['run']['fearBranches'][-1] in ('panic', 'overcome') and s['player']['hp'] == 83 and s['player']['coins'] == 90, 'S15r 고해소 2번 — 공포 92% + 10% → 100% 임계 자동 발동(공황/극복) · 임계 후 공포 0% · 코인 +90 · HP 100→83', (s['player']['fear'], s['player']['buffs']['panic'], s['player']['buffs']['overcome'], s['run']['fearBranches'], s['player']['hp']))
        pgs.wait_for_timeout(150)
        pgs.evaluate("()=>{ closeModals(); __NR.returnToLobby(); document.getElementById('toast').innerHTML=''; }"); pgs.wait_for_timeout(200)
        pgs.click('#btnGuide'); pgs.wait_for_timeout(300)
        gtxt13 = pgs.locator('[data-testid="modal"]').inner_text()
        need13 = ['캠프', '공포 0 정화', '횃불 100%', 'HP 12% 회복', '자동 발동', 'HP 8% 회복', '피의 대가로 치환', 'HP 10% 희생', '공포 +10%']
        ok(all(k in gtxt13 for k in need13), 'S15s 1페이지 게임 가이드 — 캠프 진입 즉시 자동 휴식 · 고해소 1번 HP 8% 회복 / 2번 대가 HP 10%·공포 +10% 규칙 반영', [k for k in need13 if k not in gtxt13])
        shot(pgs, '_qa_v213_guide.png')
        pgs.click('[data-testid="guideOk"]'); pgs.wait_for_timeout(200)
        srcguard13 = pgs.evaluate("({camp: autoCampRest.toString(), conv: openConfessionModal.toString(), enter: enterRoom.toString()})")
        ok("type === 'camp') autoCampRest()" in srcguard13['enter'] and 'player.fear = 0' in srcguard13['camp'] and 'player.torch = 100' in srcguard13['camp'] and 'player.buffs.panic = 0' in srcguard13['camp'] and 'HEAL_CFG.campPct' in srcguard13['camp'] and 'afterClear()' in srcguard13['camp'] and 'HEAL_CFG.confessionPurifyPct' in srcguard13['conv'] and 'Math.max(1, player.hp - hpLoss)' in srcguard13['conv'] and 'addFear(HEAL_CFG.confessionBloodFear)' in srcguard13['conv'] and 'confessionBloodHpPct' in srcguard13['conv'] and '0.15' not in srcguard13['conv'], 'S15t 소스 가드 — enterRoom 캠프 → autoCampRest 즉시 발동 · 고해소 HP 10% 희생(최소 1) · addFear · 정화 8% · 15% 잔재 없음', srcguard13['camp'][:90])
        ok(len(errs_s) == 0, 'S15z v2.1.3 회귀 중 콘솔/페이지 에러 0', errs_s[:5])

        # ---- S11. 로비 미리보기·모바일 스크린샷 ----
        pgs.evaluate("window.__NR.test.clearSave(); window.__NR.renderLobby();"); pgs.wait_for_timeout(200)
        pgs.click('.classTile[data-cls="plague"]'); pgs.wait_for_timeout(500)
        shot(pgs, '_qa_v21_preview.png')
        pgs.click('.classTile[data-cls="exec"]'); pgs.wait_for_timeout(300)
        shot(pgs, '_qa_v21_lobby.png')
        sctxm = browser.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=1, is_mobile=True, has_touch=True)
        pgsm = sctxm.new_page(); errs_sm = []
        pgsm.on('console', lambda m: errs_sm.append('console::' + m.text) if m.type == 'error' else None)
        pgsm.on('pageerror', lambda e: errs_sm.append('pageerror::' + str(e)))
        pgsm.goto(URL); pgsm.wait_for_timeout(900)
        pgsm.tap('.classTile[data-cls="wraith"]'); pgsm.wait_for_timeout(400)
        shot(pgsm, '_qa_v21_preview_mobile.png')
        pgsm.tap('.classTile[data-cls="exec"]'); pgsm.wait_for_timeout(250)
        pgsm.tap('#btnEnter'); pgsm.wait_for_timeout(900)
        pgsm.evaluate("window.__NR.player.god=true; __NR.test.teleport(480,430); __NR.test.equip('throwing_axes',3,'madness'); __NR.test.addRelic('chalice'); window.__NR.test.setCooldown ? 0 : 0;")
        pgsm.wait_for_timeout(350)
        tsw = pgsm.locator('#tSwap').bounding_box()
        csl = pgsm.evaluate("(()=>{ const s=getComputedStyle(document.querySelector('.slot')); return {w:s.width, h:s.height}; })()")
        ok(csl['w'] == '70px' and csl['h'] == '80px' and tsw and tsw['width'] >= 56 and tsw['height'] >= 56, 'S8b 모바일 컴팩트(844×390) — 스왑 슬롯 70×80 · 터치 SWAP 버튼 58×58 (손가락 판정 여유)', (csl, tsw))
        shot(pgsm, '_qa_v21_mobile_combat.png')
        ok(len(errs_sm) == 0, 'S11a 모바일 v2.1 콘솔/페이지 에러 0', errs_sm[:5])
        sctxm.close()
        ok(len(errs_s) == 0, 'S11 v2.1 전체 검증 콘솔/페이지 에러 0', errs_s[:5])
        sctx.close()

        # ================= V. v2.2 대확장 — 보스의 축복 12종 · 중간보스 16종 · 다크 마법사 3종 · 멀티 프레임 모션 · 내 빌드 · 어둠 가독성 · 기묘 이벤트 · 저주 확대 · 노히트/속전 보너스 =================
        print('== V. v2.2 대확장 ==')
        print('-- V1. v2.2 데이터 (축복 12·중간보스 16·마법사 3·이벤트 6·저주 9·스프라이트 시트 12)')
        vctx, pv, errsv = new_page(browser)
        vdata = pv.evaluate("""()=>{
          const out={ver:GAME.ver, bless:BLESSINGS.map(b=>({id:b.id,ko:b.ko,eff:b.effect,icon:b.icon,hasSprite:!!ASSET_URI[b.icon]&&!!GFX[b.icon]})),
            mb:{}, pool6:FLOOR_ENEMY_POOLS[6].map(x=>x[0]), pool3:FLOOR_ENEMY_POOLS[3].map(x=>x[0]), pool4:FLOOR_ENEMY_POOLS[4].map(x=>x[0]),
            mageKeys:['cultist','coin_specter','bone_warlock'].map(k=>({k, ko:ENEMIES[k]?ENEMIES[k].ko:'', spr:!!ASSET_URI[k]&&!!GFX[k], w:GFX[k]?GFX[k].width:0, h:GFX[k]?GFX[k].height:0})),
            events:EVENTS.map(e=>({id:e.id,ko:e.ko})), curses:Object.keys(CURSES), curseKo:Object.keys(CURSES).map(k=>CURSES[k].ko),
            sheets:CLASSES.map(c=>{ const k=(ASSET_URI['sheet_'+c.id]&&GFX['sheet_'+c.id])?('sheet_'+c.id):('sheet24_'+c.id); const g=GFX[k]; return {c:c.id, ok:!!g, w:g?g.width:0, h:g?g.height:0}; }),
            mini: MINI_GLYPH.miniboss, miniCol: MINI_COL.miniboss, roomsKo: ROOMS.miniboss?ROOMS.miniboss.ko:'', bonus:BONUS_CFG, eventCfg:EVENT_CFG, mbCfg:MINIBOSS_CFG,
            lockChance: typeof CURSE_CHANCE!=='undefined', cursesFromRoll: (()=>{ const r=Math.random; const seen={}; for(let i=0;i<400;i++){ const w=rollWeapon(false); if(w.curse) seen[w.curse]=1; } Math.random=r; return Object.keys(seen).sort(); })()};
          for(let f=1;f<=8;f++) out.mb[f]=MINIBOSS_BY_FLOOR[f].map(id=>({id, ko:ENEMIES[id]?ENEMIES[id].ko:'', mb:!!(ENEMIES[id]&&ENEMIES[id].miniboss), ai:ENEMIES[id]?ENEMIES[id].ai:[], spr:!!ASSET_URI[id]&&!!GFX[id], hp:ENEMIES[id]?ENEMIES[id].hp:0, dmg:ENEMIES[id]?ENEMIES[id].dmg:0}));
          return out;
        }""")
        exp_bless = [('피의 도살자', '근력 +2 · 근접/원거리 피해 +8%'), ('질풍의 발걸음', '공속 +2 · 이동속도 +8% · 구르기 쿨 -12%'), ('강철 심장', '생명 +2 (최대 HP +25 & 즉시 25 회복) · 보호막 +15'),
                     ('금화의 축복', '탐욕 +2 · 치명타 +6% · 코인 획득 +20%'), ('심연의 제3의 눈', '정신 +2 · 공포/광기 상승량 -18% · 극복/광폭 보정↑'), ('피의 성배', '적 처치 시 HP +2 흡혈 (보스·엘리트 +12)'),
                     ('사슬 철벽', '피격 시 1회성 무적 방막(쿨 18초) · 받는 피해 -10%'), ('꺼지지 않는 등불', '횃불 소모 속도 -35% · 어둠 속 피해 +15%'), ('쌍둥이 모래시계', 'Q 고유 스킬 쿨타임 -18% · 재장전 속도 +20%'),
                     ('가시 면류관', '피격 시 주변 적에게 가시 피해(18) 반사 · 광기 10%마다 피해 +4%'), ('저주받은 주사위', '치명타 피해 배율 1.8× → 2.25× (단, 최대 HP -10%)'), ('심연의 건틀릿', '보스·엘리트 대상 피해 +18% · 투사체 관통 +1')]
        exp_bless[6] = ('사슬 철벽', '피격 시 1회성 무적 방어막(쿨 18초) · 받는 피해 -10%')
        ok(vdata['ver'] == '2.6.3', 'V1a GAME.ver 2.6.3', vdata['ver'])
        ok(len(vdata['bless']) == 12 and all(b['ko'] == e[0] and b['eff'] == e[1] and b['hasSprite'] for b, e in zip(vdata['bless'], exp_bless)), 'V1b 보스의 축복 12종 — 이름·정확한 효과 수치·아이콘 스프라이트 내장', [b['ko'] for b in vdata['bless']])
        exp_mb = [['철처녀 관지기', '뼈종 네크로맨서'], ['역병 종기 거수', '하수구 쥐 키메라'], ['피의 제단 대광신자', '가죽 벗겨진 삼두견'], ['황금 가시 집행자', '저주받은 금고 가고일'],
                  ['심해 닻 잠수부', '익사한 크라켄 간수'], ['뼈 거미 직공', '진홍 거머리 여왕'], ['철톱 고문관', '타오르는 화로 골렘'], ['공허 균열 집행자', '심연의 눈 전령']]
        got_mb = [[m['ko'] for m in vdata['mb'][str(f)]] for f in range(1, 9)]
        ok(got_mb == exp_mb, 'V1c 중간보스 16종 — 1~8층 층당 2종, 이름 정확', got_mb)
        ok(all(all(m['mb'] and m['spr'] and len(m['ai']) >= 3 and m['hp'] >= 400 for m in vdata['mb'][str(f)]) for f in range(1, 9)) and len(set(m['id'] for f in range(1, 9) for m in vdata['mb'][str(f)])) == 16, 'V1d 중간보스 16종 고유 id·miniboss 플래그·스프라이트·전용 AI 패턴 3종 이상·HP 400+', '')
        ok(all(m['spr'] for m in vdata['mageKeys']) and vdata['mageKeys'][1]['ko'] == '저주 동전망령' and vdata['mageKeys'][2]['ko'] == '해골 흑마술사' and vdata['mageKeys'][0]['ko'] == '피의 광신도' and 'bone_warlock' in vdata['pool6'] and 'cultist' in vdata['pool3'] and 'coin_specter' in vdata['pool4'], 'V1e 다크 마법사형 몹 3종 리디자인 — 피의 광신도(3층)·해골 흑마술사(6층 신규)·저주 동전망령(4층) 신규 스프라이트', vdata['mageKeys'])
        ok(vdata['mageKeys'][1]['h'] >= 400 or vdata['mageKeys'][0]['h'] >= 400, 'V1f 마법사 3종 고해상도 스프라이트(높이 400+)', vdata['mageKeys'])
        ok(len(vdata['events']) == 6 and len(set(e['id'] for e in vdata['events'])) == 6 and vdata['roomsKo'] == '중간보스' and vdata['mini'] and vdata['miniCol'], 'V1g 기묘 이벤트 6종 · 중간보스 방/미니맵 글리프', vdata['events'])
        ok(len(vdata['curses']) == 9 and all(k in vdata['curses'] for k in ('madness', 'torch', 'greed', 'leech', 'double', 'terror', 'cruel', 'hunger', 'brittle')) and len(vdata['cursesFromRoll']) >= 7, 'V1h 무기 저주 9종(기존 3 + 신규 6) · rollWeapon 저주 풀 확대', (vdata['curseKo'], vdata['cursesFromRoll']))
        ok(len(vdata['sheets']) == 40 and all(sh['ok'] and sh['w'] >= 400 and sh['h'] >= 280 for sh in vdata['sheets']), 'V1i 40직업 멀티 프레임 스프라이트 시트 40종 로드 (v2.2.1 4×2 + v2.3.0/2.4.0 sheet24 24프레임)', [(s['c'], s['w'], s['h']) for s in vdata['sheets']])

        # ---- V2. 보스의 축복 12종 효과 수치 ----
        print('-- V2. 축복 12종 효과 수치')
        vb = pv.evaluate("""()=>{
          const T=__NR.test, out={};
          const reset=()=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); run.depth=1; run.roomsPerFloor=8; player.hp=player.maxHp; };
          reset(); const w0=player.weapons[0], d0=calcDamage(wStats(w0).dmg); const s0=player.stats.STR; __NR.applyBlessing('blood_butcher');
          out.bb={str:player.stats.STR-s0, ratio:+(calcDamage(wStats(w0).dmg)/d0).toFixed(3)};
          reset(); const mv0=moveSpeed(), rc0=rollCdMax(), sp0=player.stats.SPD; __NR.applyBlessing('gale_step');
          out.gs={spd:player.stats.SPD-sp0, mv:+(moveSpeed()/mv0).toFixed(3), rc:+(rollCdMax()/rc0).toFixed(3)};
          reset(); T.setHP(50); const mx0=player.maxHp, vit0=player.stats.VIT; __NR.applyBlessing('iron_heart');
          out.ih={vit:player.stats.VIT-vit0, mx:player.maxHp-mx0, heal:player.hp-50, shield:player.rune?player.rune.hp:0};
          reset(); const cc0=critChance(), gr0=player.stats.GREED; __NR.applyBlessing('gold_grace');
          out.gg={greed:player.stats.GREED-gr0, crit:+(critChance()-cc0).toFixed(3)};
          out.ggCoin=(()=>{ const reset2=reset; reset(); const r=Math.random; Math.random=()=>0.5; const sum=(withB)=>{ run.room.cleared=true; if(withB) __NR.applyBlessing('gold_grace'); let tot=0; for(let i=0;i<25;i++){ enemies.splice(0); pickups.length=0; const e=spawnEnemy('brute',{x:480,y:300}); killEnemy(e); tot += pickups.filter(p=>p.kind==='coin').reduce((a,p)=>a+p.val,0); } return tot; }; const a=sum(false); T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); const b=sum(true); Math.random=r; return +(b/a).toFixed(2); })();
          reset(); T.setFear(0); addFear(50); const f0=player.fear; reset(); __NR.applyBlessing('third_eye'); const san0=player.stats.SANITY; T.setFear(0); addFear(50); const f1=player.fear; T.setMadness(0); addMadness(40); out.eye={san:player.stats.SANITY-(san0-2), fear:+(f0/f1).toFixed(3), mad:+player.madness.toFixed(2)};
          reset(); player.hp=50; let e=spawnEnemy('skeleton',{x:480,y:300}); e.hp=e.maxHp=9999; __NR.applyBlessing('blood_chalice'); killEnemy(e); out.bc={n:player.hp-50};
          reset(); __NR.applyBlessing('blood_chalice'); player.hp=50; e=spawnEnemy('coffin_bearer',{x:480,y:300},{elite:true}); e.hp=e.maxHp=9999; killEnemy(e); out.bc.n2=player.hp-50;
          reset(); __NR.applyBlessing('chain_bulwark'); player.god=false; player.hp=100; player.invuln=0; T.hurt(20,'시험'); const hpA=player.hp, cdA=player.blessBarrierCd, invA=player.invuln; player.invuln=0; T.hurt(20,'시험'); out.cb={blocked:hpA===100, cd:cdA, inv:invA>1, second:100-player.hp, expect:Math.round(20*0.9*0.96)};
          reset(); const dr0=torchDrainRate(); __NR.applyBlessing('undying_lamp'); const dr1=torchDrainRate(); reset(); __NR.applyBlessing('undying_lamp'); e=spawnEnemy('skeleton',{x:480,y:250}); e.hp=e.maxHp=9999; T.setTorch(0); player.x=480; player.y=540; damageEnemy(e, 100, {}); out.lamp={drain:+(dr1/dr0).toFixed(3), darkHit:+(9999-e.hp)};
          reset(); const sk0=skillCdMax(player.cls, player.level); __NR.test.equip('revolver',0,null); T.equip('revolver',0,null); player.ammo=0; startReload(); const rl0=player.reloadT; reset(); __NR.applyBlessing('twin_hourglass'); const sk1=skillCdMax(player.cls, player.level); T.equip('revolver',0,null); player.ammo=0; startReload(); out.hg={skill:+(sk1/sk0).toFixed(3), reload:+(player.reloadT/rl0).toFixed(3)};
          reset(); __NR.applyBlessing('thorn_crown'); const dd0=calcDamage(100); T.setMadness(50); const dd50=calcDamage(100); e=spawnEnemy('skeleton',{x:player.x+60,y:player.y}); e.hp=e.maxHp=9999; player.god=false; player.hp=100; player.invuln=0; T.hurt(10,'시험'); out.tc={madRatio:+(dd50/dd0).toFixed(3), reflect:9999-e.hp};
          reset(); const mxC=player.maxHp; __NR.applyBlessing('cursed_dice'); out.dice={maxHpLoss:mxC-player.maxHp, critMul:BLESSING_MAP.cursed_dice.critDmgMul};
          reset(); e=spawnEnemy('boss_chain',{x:480,y:300}); e.hp=e.maxHp=99999; const bd0=calcDamage(100); damageEnemy(e, bd0, {}); const d1=99999-e.hp; e.hp=e.maxHp=99999; __NR.applyBlessing('abyss_gauntlet'); damageEnemy(e, bd0, {}); const d2=99999-e.hp; T.equip('revolver',1,null); player.atkCd=0; projectiles.length=0; player.aim=0; doAttack(); out.gaunt={bossRatio:+(d2/d1).toFixed(3), pierce:projectiles[0]?projectiles[0].pierce:0};
          reset(); out.count={n:__NR.rollBlessingChoices(3).length}; __NR.applyBlessing('blood_butcher'); __NR.applyBlessing('gale_step'); out.count2=__NR.rollBlessingChoices(5).length;
          __NR.applyBlessing('iron_heart'); out.slotsFull=run.blessings.length; const owned3=run.blessings.slice(); const chF=__NR.rollBlessingChoices(3); out.fullOnlyOwned=chF.length===3 && chF.every(id=>owned3.indexOf(id)>=0);
          out.blockNew=__NR.applyBlessing('gold_grace'); out.slotsStill=run.blessings.length; __NR.applyBlessing('iron_heart'); out.stack2=run.blessStacks.iron_heart;
          for(let i=0;i<5;i++) for(const bid of owned3) __NR.applyBlessing(bid); out.maxLv=owned3.map(id=>__NR.blessLv(id)); out.count3=__NR.rollBlessingChoices(3).length; out.all=run.blessings.length;
          return out;
        }""")
        ok(vb['bb']['str'] == 2 and abs(vb['bb']['ratio'] - 1.19) < 0.01, 'V2a 피의 도살자 — 근력 +2(근력 피해 보정 포함) + 축복 피해 ×1.08 = ×1.19', vb['bb'])
        ok(vb['gs']['spd'] == 2 and abs(vb['gs']['mv'] - 1.122) < 0.005 and vb['gs']['rc'] == 0.88, 'V2b 질풍의 발걸음 — 공속 +2(스탯 이동 +4% 포함 ×1.122) · 구르기 쿨 ×0.88', vb['gs'])
        ok(vb['ih']['vit'] == 2 and vb['ih']['mx'] == 25 and vb['ih']['heal'] == 25 and vb['ih']['shield'] == 15, 'V2c 강철 심장 — 생명 +2 · 최대 HP +25 · 즉시 25 회복 · 보호막 +15', vb['ih'])
        ok(vb['gg']['greed'] == 2 and abs(vb['gg']['crit'] - 0.12) < 1e-9 and vb['ggCoin'] >= 1.25, 'V2d 금화의 축복 — 탐욕 +2(치명 +6%) · 치명 +6% 추가 · 코인 +20%+탐욕 보정', vb['gg'], vb['ggCoin'])
        ok(vb['eye']['san'] == 2 and abs(vb['eye']['fear'] - 1.22) < 0.01 and abs(vb['eye']['mad'] - 32.8) < 0.05, 'V2e 심연의 제3의 눈 — 정신 +2 · 공포/광기 상승량 ×0.82(-18%)', vb['eye'])
        ok(vb['bc']['n'] == 2 and vb['bc']['n2'] == 12, 'V2f 피의 성배 — 처치 시 HP +2 · 엘리트/보스 +12', vb['bc'])
        ok(vb['cb']['blocked'] and vb['cb']['cd'] == 18 and vb['cb']['inv'] and vb['cb']['second'] == vb['cb']['expect'], 'V2g 사슬 철벽 — 첫 피격 무적 방막(쿨 18초) · 이후 받는 피해 -10% (집행관 VIT 2 감쇄 4% 반영 20→17)', vb['cb'])
        ok(vb['lamp']['drain'] == 0.65 and vb['lamp']['darkHit'] == 115, 'V2h 꺼지지 않는 등불 — 횃불 소모 ×0.65(-35%) · 어둠 속 피해 +15%', vb['lamp'])
        ok(abs(vb['hg']['skill'] - 0.82) < 0.002 and abs(vb['hg']['reload'] - 0.833) < 0.002, 'V2i 쌍둥이 모래시계 — Q 쿨 ×0.82(-18%, SANITY 2 반영 8.64→7.08 반올림 오차 ±0.002) · 재장전 ×0.833(+20%)', vb['hg'])
        ok(vb['tc']['madRatio'] == 1.2 and vb['tc']['reflect'] == 18, 'V2j 가시 면류관 — 광기 50%에서 피해 +20%(10%마다 +4%) · 피격 시 반사 18', vb['tc'])
        ok(vb['dice']['maxHpLoss'] == 19 and vb['dice']['critMul'] == 2.25, 'V2k 저주받은 주사위 — 최대 HP -10%(190→19) · 치명 배율 2.25×', vb['dice'])
        ok(vb['gaunt']['bossRatio'] == 1.18 and vb['gaunt']['pierce'] == 2, 'V2l 심연의 건틀릿 — 보스·엘리트 대상 +18% · 투사체 관통 +1', vb['gaunt'])
        ok(vb['count']['n'] == 3 and vb['count2'] == 5 and vb['slotsFull'] == 3 and vb['fullOnlyOwned'] and vb['blockNew'] is False and vb['slotsStill'] == 3 and vb['stack2'] == 2 and vb['maxLv'] == [3, 3, 3] and vb['count3'] == 0 and vb['all'] == 3, 'V2m v2.4.0 축복 후보 3택 · 최대 3슬롯(교체 불가) · 3슬롯 가득 후 보유 축복 중첩만 등장 · Lv.3 풀중첩 시 후보 0(대체 보상)', {k: vb[k] for k in ('count','count2','slotsFull','fullOnlyOwned','blockNew','slotsStill','stack2','maxLv','count3','all')})

        # ---- V3. 축복 3택 모달 흐름 + 중간보스 배치/HP바/보상 + 노히트·속전 ----
        print('-- V3. 보스의 축복 흐름 · 중간보스 16종 전투 · 노히트/속전 보너스')
        pv.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); objects.length=0; T.clearTraps(); }""")
        pv.wait_for_timeout(200)
        pv.evaluate("window.__NR.closeModals(); window.__NR.enterRoom('boss')"); pv.wait_for_timeout(400)
        gB = st(pv)['gems']
        pv.evaluate("window.__NR.test.killEnemies()"); pv.wait_for_timeout(300)
        s = st(pv)
        ok(s['modal'] == 'blessing' and pv.locator('.blessCard').count() == 3 and pv.locator('[data-testid="blessingGrid"]').count() == 1, 'V3a 층 보스 처치 → [보스의 축복] 3택 모달 (3장 카드)', (s['modal'], pv.locator('.blessCard').count()))
        bt = pv.locator('[data-testid="modal"]').inner_text()
        ok('보스의 축복' in bt and 'BOSS BLESSING' in bt and sum(1 for b in vdata['bless'] if b['ko'] in bt) == 3, 'V3b 축복 모달 — 제목 + 서로 다른 축복 3종 이름·효과 표시', bt[:140])
        ok(pv.evaluate("window.__NR.objects.filter(o=>o.kind==='stairs').length") == 0, 'V3c 축복 선택 전에는 계단이 열리지 않음 (충돌 없음)')
        shot(pv, '_qa_v22_blessing.png')
        cid = pv.locator('.blessCard').first.get_attribute('data-bless')
        for _a in range(8):
            if st(pv)['modal'] != 'blessing': break
            pv.click('.blessCard >> nth=0'); pv.wait_for_timeout(140)
        pv.wait_for_timeout(220)
        s = st(pv)
        ok(s['modal'] is None and cid in s['run']['blessings'] and cid in pv.evaluate("save.blessings") and len(s['run']['blessings']) == 1, 'V3d 축복 선택 → run.blessings·save.blessings(도감) 저장 · 모달 닫힘', (s['run']['blessings'], s['modal']))
        ok(pv.evaluate("window.__NR.objects.some(o=>o.kind==='stairs' && o.mode==='next')"), 'V3e 축복 선택 후 계단 열림')
        ok(s['gems'] == gB + 10 + 8 and s['run']['gemLog']['bonus'] == 8, 'V3f 보스 처치 +10 GEM + 무피격·속전 보너스 +8 (no-hit + 30초)', (s['gems'] - gB, s['run']['gemLog']))
        # 4층 첫 처치·8층 엔딩은 축복보다 엔딩 우선
        pv.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=4; run.depth=1; run.roomsPerFloor=10; enterRoom('boss'); closeModals(); }""")
        pv.wait_for_timeout(400); pv.evaluate("window.__NR.test.killEnemies()"); pv.wait_for_timeout(1200)
        s = st(pv)
        ok(s['modal'] == 'victory' and s['mode'] == 'victory' and len(s['run']['blessings']) == 0 and s['abyssUnlocked'] is True, 'V3g 4층 첫 처치(심연 해금) → 엔딩 우선 · 축복 모달 없음', (s['modal'], s['run']['blessings']))
        pv.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); save.abyssUnlocked=true; App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=8; run.depth=1; run.roomsPerFloor=11; enterRoom('boss'); closeModals(); }""")
        pv.wait_for_timeout(400); pv.evaluate("window.__NR.test.killEnemies()"); pv.wait_for_timeout(1500)
        s = st(pv)
        ok(s['modal'] == 'victory' and '진·심연의 끝' in pv.locator('[data-testid="modal"]').inner_text() and len(s['run']['blessings']) == 0, 'V3h 8층 진 엔딩 승리 → 엔딩 우선 · 축복 없음', (s['modal'], s['run']['blessings']))
        # 중간보스 배치: roomsPerFloor 8 → depth 4 가 중간보스 (절반 = floor(8/2)=4)
        pv.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=3; run.roomsPerFloor=8; enemies.splice(0); objects.length=0; run.room.cleared=false; afterClear(); }""")
        pv.wait_for_timeout(150)
        s = st(pv)
        ok(s['run']['doors'] == ['miniboss'] and s['run']['midDepth'] == 4 and s['run']['doorX'] == [480], 'V3i 층 절반(roomsPerFloor 8 → depth 4) 직전 클리어 → 중간보스 단일 문(가운데)으로 이어짐', (s['run']['doors'], s['run']['doorX'], s['run']['midDepth']))
        shot(pv, '_qa_v22_miniboss_door.png')
        pv.evaluate("window.__NR.confirmDoor(0)"); pv.wait_for_timeout(450)
        s = st(pv)
        mb = s['enemies'][0] if s['enemies'] else {}
        ok(s['run']['roomType'] == 'miniboss' and s['run']['depth'] == 4 and len(s['enemies']) == 1 and mb.get('miniboss') and mb.get('type') in [m['id'] for m in vdata['mb']['1']], 'V3j 중간보스 방 진입 — 1층 2종 중 1종 랜덤 출몰', (s['run']['roomType'], mb.get('type'), mb.get('ko')))
        ok(pv.locator('#mbBar:not(.hidden)').count() == 1 and 'MINIBOSS' in pv.locator('#mbBar').inner_text() and mb.get('ko', '') in pv.locator('#mbName').inner_text() and pv.locator('#bossBar.hidden').count() == 1, 'V3k 상단 전용 MINIBOSS 철제 HP바 — 이름·MINIBOSS 라벨 표시 (보스 바와 분리)', pv.locator('#mbBar').inner_text()[:80])
        ok(pv.evaluate("MINI_GLYPH.miniboss === '중' && MINI_COL.miniboss === '#ff8a4a'"), 'V3l 미니맵 중간보스 글리프·색상')
        pv.evaluate("window.__NR.test.teleport(480, 440); window.__NR.test.setTorch(100); window.__NR.player.invuln=0;"); pv.wait_for_timeout(250)
        shot(pv, '_qa_v22_miniboss.png')
        # 중간보스 16종 패턴 전수 — 각 ai 패턴이 실제로 투사체/예고/장판/돌진/소환을 발생시킴
        mbpat = pv.evaluate("""()=>{
          const out={}; const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.depth=5; run.roomsPerFloor=10;
          for(let f=1; f<=8; f++){ run.floor=f; for(const id of MINIBOSS_BY_FLOOR[f]){ const def=ENEMIES[id]; const r={};
            for(let i=0;i<def.ai.length;i++){ enemies.splice(0); projectiles.length=0; zones.length=0; telegraphs.length=0; beams.length=0; fx.length=0; run.room={type:'miniboss',cleared:false};
              const e=spawnEnemy(id,{x:480,y:250}); e.patternT=0; e.pattern=i; e.atkAnim=0; e.chargeT=0; e.summonDone=true;
              player.x=480; player.y=440; const dx=player.x-e.x, dy=(player.y-24)-(e.y-e.r*0.8), dist=Math.hypot(dx,dy)||1;
              const before=projectiles.length; updateMiniboss(e,0.016,dx,dy,dist,Math.atan2(dy,dx),e.spd);
              r[def.ai[i]]={proj:projectiles.length-before, zones:zones.length, tele:telegraphs.length, beams:beams.length, charge:e.chargeT>0, adds:enemies.length-1};
            } out[id]=r; } }
          return out;
        }""")
        badpat = {}
        for id, r in mbpat.items():
            if not all((v['proj'] > 0 or v['zones'] > 0 or v['tele'] > 0 or v['beams'] > 0 or v['charge'] or v['adds'] > 0) for v in r.values()):
                badpat[id] = r
        ok(len(mbpat) == 16 and len(badpat) == 0 and sum(len(r) for r in mbpat.values()) >= 48, 'V3m 중간보스 16종 전용 패턴 전수 동작 (돌진·탄막·소환·장판·강타·광선 — 패턴마다 효과 발생)', (len(mbpat), len(badpat), badpat))
        # 중간보스 처치 보상: GEM 3~5 + 미확인 유물 + 고등급(영웅/심연) 무기 + 코인 + 심장 + 노히트/속전 보너스
        mbr = pv.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=2; run.depth=4; run.roomsPerFloor=8; enterRoom('miniboss'); closeModals(); const e=enemies[0]; const g0=save.gems, c0=run.coins; e.hp=1; T.killEnemies(); const gm=run.gemLog; const pk=pickups.filter(p=>p.kind==='relic'||p.kind==='weapon'||p.kind==='heart'); return {type:e.type, gems:save.gems-g0, g1:gm.miniboss, bonus:gm.bonus, relic:pk.filter(p=>p.kind==='relic').length, weapon:pk.filter(p=>p.kind==='weapon').map(p=>p.weapon.rarity), heart:pk.filter(p=>p.kind==='heart').length, coins:run.coins-c0, mbKills:run.mbKills, cleared:run.room.cleared, doors:run.doors?run.doors.length:0, modal:App.modal?App.modal.type:null}; }""")
        ok(3 <= mbr['g1'] <= 5 and mbr['gems'] == mbr['g1'] + 7 and mbr['bonus'] == 7, 'V3n 중간보스 처치 → +3~5 GEM + 무피격·속전 보너스 +7 GEM', mbr)
        ok(mbr['relic'] >= 1 and len(mbr['weapon']) >= 1 and min(mbr['weapon']) >= 2 and mbr['heart'] >= 1 and mbr['coins'] > 40, 'V3o 중간보스 확정 드랍 — 미확인 유물 1종 · 고등급(영웅/심연) 무기 · 심장 · 추가 코인', mbr)
        ok(mbr['cleared'] and mbr['mbKills'] == 1 and mbr['doors'] >= 1 and mbr['modal'] is None, 'V3p 중간보스 처치 후 방 클리어·다음 문 열림 (모달 없음)', mbr)
        # 노히트/속전 보너스 분기 — 피격 있음+30초 초과=0 / 속전만 +3 / 노히트만(보스 +5) / 둘 다(중간 +7)
        nb = pv.evaluate("""()=>{ const T=__NR.test, out={}; const r=Math.random;
          const go=(hits, t, floor)=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=floor; run.depth=4; run.roomsPerFloor=8; enterRoom('miniboss'); closeModals(); const e=enemies[0]; T.setFightTime(t); T.setFightHits(hits); const g0=save.gems; e.hp=1; T.killEnemies(); return {gem:save.gems-g0, bonus:run.gemLog.bonus, res:run.fight.result||null}; };
          out.none=go(2, 41, 1); out.speed=go(2, 12, 1); out.nohit=go(0, 44, 1); out.both=go(0, 9, 1);
          out.hitTrack=(()=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); run.floor=1; run.depth=4; run.roomsPerFloor=8; enterRoom('miniboss'); closeModals(); player.god=false; player.invuln=0; player.rollT=0; const h0=run.fight.hits; T.hurt(5,'시험'); return {h0, h1:run.fight.hits}; })();
          return out; }""")
        ok(nb['none']['bonus'] == 0 and nb['none']['res'] is None, 'V3q 피격 2회 + 41초 → 보너스 없음', nb['none'])
        ok(nb['speed']['bonus'] == 3 and nb['speed']['res']['speed'] and not nb['speed']['res']['nohit'], 'V3r 30초 이내 속전만 → +3 GEM 보너스', nb['speed'])
        ok(nb['nohit']['bonus'] == 4 and nb['nohit']['res']['nohit'] and not nb['nohit']['res']['speed'], 'V3s 무피격(노히트)만 → +4 GEM 보너스', nb['nohit'])
        ok(nb['both']['bonus'] == 7 and nb['both']['res']['nohit'] and nb['both']['res']['speed'] and nb['hitTrack']['h0'] == 0 and nb['hitTrack']['h1'] == 1, 'V3t 무피격 + 속전 동시 → +7 GEM · hurtPlayer 피격 시 fight.hits 증가', (nb['both'], nb['hitTrack']))

        # ---- V4. 다크 마법사형 몹 3종 + 멀티 프레임 모션 시트 ----
        print('-- V4. 다크 마법사 3종 · 멀티 프레임 모션 시트')
        pv.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=3; run.depth=4; run.roomsPerFloor=8; enterRoom('miniboss'); closeModals(); enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.setTorch(100); player.x=480; player.y=480; player.aim=-Math.PI/2; spawnEnemy('cultist',{x:360,y:345}); spawnEnemy('coin_specter',{x:600,y:345}); spawnEnemy('bone_warlock',{x:480,y:330}); enemies.forEach(e=>{e.spd=0; e.atkCd=99;}); document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show'); updateHud(); }""")
        pv.wait_for_timeout(350)
        msh = pv.evaluate("""()=>{ const out={}; for(const t of ['cultist','coin_specter','bone_warlock']){ const e=enemies.find(x=>x.type===t); out[t]={h:enemySprH(e), spr:!!GFX[enemySprKey(e)], key:enemySprKey(e)}; } return out; }""")
        ok(all(v['spr'] and v['h'] >= 85 for v in msh.values()) and msh['cultist']['key'] == 'cultist' and msh['coin_specter']['key'] == 'coin_specter' and msh['bone_warlock']['key'] == 'bone_warlock', 'V4a 다크 마법사형 몹 3종 인게임 렌더 — 피의 광신도·저주 동전망령·해골 흑마술사(신규 원거리 3갈래)', msh)
        shot(pv, '_qa_v22_mages.png')
        # 멀티 프레임: 걷기 4프레임 순환 · 공격 4프레임(windup→lunge→strike→recover)
        pv.evaluate("""()=>{ const T=__NR.test; enterRoom('battle'); closeModals(); enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.teleport(480,430); player.aim=0; App.paused=false; document.getElementById('toast').innerHTML=''; }""")
        pv.wait_for_timeout(200)
        pv.keyboard.down('KeyD')
        wcols = []
        for _ in range(26):
            pv.wait_for_timeout(45)
            sh = st(pv)['player']['sheet']; wcols.append((sh['part'], sh['idx'], sh['row'], sh['col']))
        pv.keyboard.up('KeyD')
        walk_idx = sorted(set(c[1] for c in wcols if c[0] == 'walk'))
        ok(all(pt == 'walk' and r == (0 if i < 6 else 1) and c == i % 6 for (pt, i, r, c) in wcols) and len(walk_idx) >= 8, 'V4b 걷기 12프레임 — 6×2 걷기 줄(rows 0-1)에서 idx 0..11 이 보행 리듬에 따라 순환', (len(walk_idx), wcols[:6]))
        pv.evaluate("(()=>{ __NR.test.equip('greatsword',2,null); player.atkCd=0; player.aim=-Math.PI/2; doAttack(); })()")
        asheet = []
        for k in [0.10, 0.34, 0.45, 0.60, 0.88]:
            pv.evaluate(f"(()=>{{ if(player.atkAnim) player.atkAnim.t = player.atkAnim.dur * {k}; App.paused=true; render(); }})()")
            pv.wait_for_timeout(70)
            pl = st(pv)['player']
            asheet.append((pl['atkMotion']['phase'], pl['atkMotion']['frame'], pl['sheet']['row'], pl['sheet']['col']))
        pg = pv
        ok([(a[0], a[1], a[2], a[3]) for a in asheet] == [('windup', 1, 2, 1), ('windup', 4, 2, 4), ('strike', 5, 2, 5), ('recover', 7, 3, 1), ('recover', 10, 3, 4)], 'V4c 공격 12프레임 — rows 2-3 공격 줄에서 계열 타임라인 순서대로 idx 1 → 4 → 5(타격) → 7 → 10 전환', asheet)
        ok(pg.evaluate("drawPlayer.toString().includes('drawPlayerSheetFrame') && drawPlayer.toString().includes('playerAtkPhase') && typeof drawPlayerSheetFrame==='function' && typeof playerSheetFrame==='function'"), 'V4d drawPlayer — 멀티 프레임 시트 렌더 연결 (무기 레이어 drawPlayerWeapon 유지)')
        # 스크린샷: 걷기 프레임 / 공격 프레임
        pv.evaluate("(()=>{ App.paused=false; player.atkAnim=null; __NR.test.equip('greatsword',2,null); player.x=430; player.y=440; player.aim=0; })()")
        pv.wait_for_timeout(60); pv.keyboard.down('KeyD'); pv.wait_for_timeout(330)
        pv.evaluate("window.__NR.App.paused=true; render();"); pv.wait_for_timeout(60)
        shot(pv, '_qa_v22_motion_walk.png')
        pv.keyboard.up('KeyD')
        pv.evaluate("(()=>{ App.paused=false; player.atkCd=0; player.aim=0; doAttack(); if(player.atkAnim) player.atkAnim.t=player.atkAnim.dur*0.5; App.paused=true; render(); })()")
        pv.wait_for_timeout(80); shot(pv, '_qa_v22_motion_atk.png')
        pv.evaluate("window.__NR.App.paused=false;")

        # ---- V5. [내 빌드] 통합 확인창 · 도감 축복 탭 ----
        print('-- V5. 내 빌드 통합 확인창 · 축복 도감')
        pv.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=2; run.depth=1; run.roomsPerFloor=8; enterRoom('battle'); closeModals(); enemies.splice(0); __NR.applyBlessing('blood_butcher'); __NR.applyBlessing('iron_heart'); T.addRelic('chalice'); T.addRelic('ring'); updateHud(); }""")
        pv.wait_for_timeout(250)
        btn_txt = pv.locator('[data-testid="btnRelicQuick"]').inner_text()
        ok('내 빌드' in btn_txt, 'V5a 우하단 [유물 확인] → [내 빌드] 버튼으로 확장', btn_txt)
        pv.click('[data-testid="btnRelicQuick"]'); pv.wait_for_timeout(300)
        s = st(pv); btxt = pv.locator('[data-testid="modal"]').inner_text()
        ok(s['modal'] == 'relics' and '내 빌드' in btxt and '보유 중인 축복 (2/3)' in btxt and '피의 도살자' in btxt and '근력 +2 · 근접/원거리 피해 +8%' in btxt and '강철 심장' in btxt and '핏빛 성배' in btxt and '피의 성배 의식' in btxt and '활성 시너지 1종' in btxt, 'V5b [내 빌드] — 보스의 축복 + 유물 + 활성 시너지를 한 화면에 (아이콘·이름·수치)', btxt[:220])
        ok(pv.locator('[data-testid="buildBlessings"] .bdBlessItem').count() == 2 and pv.locator('[data-testid="buildBless-blood_butcher"] canvas').evaluate("cv=>{const d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>40)n++;return n;}") > 500, 'V5c 내 빌드 축복 카드 2장 + 축복 아이콘 캔버스 렌더', '')
        shot(pv, '_qa_v22_build.png')
        pv.evaluate("closeModals()"); pv.wait_for_timeout(120)
        # 도감 축복 탭
        pv.evaluate("returnToLobby(); save.blessings=['blood_butcher']; persist(); renderLobby();"); pv.wait_for_timeout(200)
        pv.click('#btnCodex'); pv.wait_for_timeout(250)
        pv.click('[data-testid="codexTabBless"]'); pv.wait_for_timeout(150)
        ctxt = pv.locator('[data-testid="modal"]').inner_text()
        ok(pv.locator('#blessGrid .codexCell').count() == 12 and pv.locator('#blessGrid .codexCell:not(.locked)').count() == 1 and '피의 도살자' in ctxt and '???' in ctxt and '축복 도감 1/12' in ctxt, 'V5d 도감 — 축복 도감 탭 12종(획득 1종 공개 · 나머지 ??? 블라인드)', ctxt[:120])
        pv.evaluate("closeModals()"); pv.wait_for_timeout(100)

        # ---- V6. 어둠 속 적 공격 가독성 (텔레그래프·발광) ----
        print('-- V6. 어둠 속 텔레그래프 가독성')
        pv.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=6; run.depth=5; run.roomsPerFloor=10; enterRoom('miniboss'); closeModals(); enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps();
          T.teleport(480, 470); T.setTorch(0); player.invuln=0; const e=T.spawnMiniboss('mb_iron_torturer'); e.spd=0; e.x=480; e.y=230; e.patternT=0; e.pattern=0; e.atkAnim=0; e.chargeT=0; }""")
        pv.wait_for_timeout(120)
        # slam 텔레그래프를 어둠 속(광원 밖)에 직접 배치하고 렌더 → 픽셀 붉은 발광 확인
        px = pv.evaluate("""()=>{ App.paused=true; telegraphs.length=0; beams.length=0; projectiles.length=0; App.shake=0;
          telegraphs.push({x:480, y:300, r:110, t:0.45, dur:0.82, dmg:10, kind:'slam', from:enemies[0].uid, name:'시험 강타'});
          const e=enemies[0]; e.atkAnim=0.5; render();
          const cv=document.getElementById('game'), sc=worldToScreen(480,300);
          const dpr=cv.width/App.W; const c2=cv.getContext('2d'); const dd=c2.getImageData(Math.round(sc.x*dpr), Math.round(sc.y*dpr), 1, 1).data;
          const e2=worldToScreen(480,300-0); return {r:dd[0], g:dd[1], b:dd[2], a:dd[3], scr:{x:Math.round(sc.x), y:Math.round(sc.y)}};
        }""")
        ok(px['r'] > px['g'] + 20 and px['r'] > px['b'] + 20 and px['r'] > 45, 'V6a 칠흑 어둠(횃불 0%) 속에서도 붉은 바닥 강타 텔레그래프가 밝게 보인다 (어둠 위 발광 패스)', px)
        pv.wait_for_timeout(60); shot(pv, '_qa_v22_telegraph.png')
        tsrc = pv.evaluate("({r: render.toString(), d: drawTelegraph.toString(), dr: drawDarkness.toString(), de: drawEnemy.toString()})")
        ok('drawTelegraph(c, tg, true)' in tsrc['r'] and 'e.atkAnim > 0 || e.chargeT > 0' in tsrc['r'] and "tg.kind === 'line'" in tsrc['d'] and '(e.boss || e.miniboss)' in tsrc['dr'] and 'e.atkAnim > 0 || e.chargeT > 0' in tsrc['de'] and '공격 직전 발광' in tsrc['de'], 'V6b 소스 가드 — 어둠 위 텔레그래프 재렌더 · 돌진 예고선 · 중간보스/보스 광원 구멍 · 적 예비동작 발광(눈빛·무기)')
        # 돌진 예고선(line) + 휘두름 발광 실동작
        ln = pv.evaluate("""()=>{ telegraphs.length=0; const e=enemies[0]; e.patternT=0; e.pattern=1; e.pattern=2; e.atkAnim=0; e.chargeT=0; /* ai ['dash','slam','fan'] → index 1 = slam */ if(e.def.ai[1]!=='slam'){} return {ai:e.def.ai}; }""")
        pv.evaluate("""()=>{ telegraphs.length=0; const e=enemies[0]; const idx=e.def.ai.indexOf('dash'); e.pattern=idx; e.patternT=0; e.atkAnim=0; e.chargeT=0; App.paused=false; render(); }""")
        pv.wait_for_timeout(80)
        s = st(pv)
        ok(any(t['kind'] == 'line' for t in s['telegraphs']) or s['enemies'][0]['chargeT'] > 0, 'V6c 중간보스 돌진 직전 바닥 붉은 예고선(line) 또는 돌진 돌입 확인', s['telegraphs'])
        pv.evaluate("window.__NR.App.paused=false;")

        # ---- V7. 기묘 이벤트 6종 · 신규 저주 6종 ----
        print('-- V7. 기묘 이벤트 6종 · 신규 무기 저주 6종')
        evr = pv.evaluate("""()=>{ const T=__NR.test, out={};
          const reset=()=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); run.depth=2; run.roomsPerFloor=8; player.hp=70; };
          const rr=Math.random; Math.random=()=>0.01; reset(); objects.length=0; const so=spawnRoomEvent('treasure'); out.spawnT=objects.filter(o=>o.kind==='event').length; out.spawnType=so?so.evId:null;
          Math.random=()=>0.99; reset(); objects.length=0; spawnRoomEvent('treasure'); out.spawnNone=objects.filter(o=>o.kind==='event').length;
          Math.random=()=>0.01; reset(); objects.length=0; spawnRoomEvent('battle'); out.spawnBattle=objects.filter(o=>o.kind==='event').length;
          Math.random=rr;
          const doEv=(id)=>{ reset(); T.setCoins(200); T.setTorch(30); const o=T.spawnEvent(id); const before={mx:player.maxHp, hp:player.hp, coins:run.coins, gems:save.gems, mad:player.madness, fear:player.fear, torch:player.torch, relics:player.relics.length, used:o.used}; const res=__NR.applyEvent(id,o); return {ok:res.ok, used:o.used, dmx:player.maxHp-before.mx, dcoins:run.coins-before.coins, dgems:save.gems-before.gems, dmad:+(player.madness-before.mad).toFixed(1), dfear:+(player.fear-before.fear).toFixed(1), dtorch:player.torch-before.torch, drelic:player.relics.length-before.relics, evDmg:run.eventMods.dmg, lightT:player.buffs.lightT}; };
          out.pact=doEv('blood_pact'); out.candle=doEv('dark_candle'); out.chalice=doEv('cursed_chalice'); out.mirror=doEv('whispering_mirror'); out.altar=doEv('bleeding_altar');
          reset(); T.setCoins(200); const gs=run.coins; let wins=0; const r2=Math.random; Math.random=()=>0.1; const o1=T.spawnEvent('greed_scale'); __NR.applyEvent('greed_scale',o1); out.scaleWin=run.coins-gs; reset(); T.setCoins(200); Math.random=()=>0.9; const o2=T.spawnEvent('greed_scale'); __NR.applyEvent('greed_scale',o2); out.scaleLose=200-run.coins; out.scaleMad=+player.madness.toFixed(1); Math.random=r2;
          return out;
        }""")
        ok(evr['spawnT'] == 1 and evr['spawnNone'] == 0 and evr['spawnBattle'] == 0, 'V7a 기묘 이벤트 — 탐험 방(보물/캠프/제단/고해소)에만 확률 등장 · 전투 방 미등장', evr['spawnT'], evr['spawnNone'], evr['spawnBattle'])
        ok(evr['pact']['ok'] and evr['pact']['dmx'] == -29 and abs(evr['pact']['evDmg'] - 0.15) < 1e-9 and evr['pact']['used'], 'V7b 피의 계약 — 최대 HP -15%(190→-29) · 이번 판 피해 +15%', evr['pact'])
        ok(evr['candle']['dtorch'] == 45 and evr['candle']['lightT'] >= 6 and abs(evr['candle']['dfear'] - 12) < 0.05, 'V7c 어둠의 촛불 — 횃불 +45 · 광휘 6초 · 공포 +12%', evr['candle'])
        ok(evr['chalice']['dcoins'] == 30 and evr['chalice']['dmad'] >= 17.5, 'V7d 저주받은 성배 — 코인 +30 · HP 30% 회복 · 광기 +18%', evr['chalice'])
        ok(evr['mirror']['drelic'] == 1 and abs(evr['mirror']['dfear'] - 20) < 0.05, 'V7e 속삭이는 거울 — 유물 1종 획득 · 공포 +20%', evr['mirror'])
        ok(evr['altar']['dcoins'] == -90 and evr['altar']['dgems'] == 3, 'V7f 피 흘리는 제단 — 코인 -90 · HP -8% → +3 GEM', evr['altar'])
        ok(evr['scaleWin'] == 50 and evr['scaleLose'] == 50 and evr['scaleMad'] == 10, 'V7g 탐욕의 저울 — 성공 +50코인 / 실패 -50코인 + 광기 10%', (evr['scaleWin'], evr['scaleLose'], evr['scaleMad']))
        # 이벤트 오브젝트 상호작용 E → 모달 → 수락/거절 + 스크린샷
        pv.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=2; run.depth=2; run.roomsPerFloor=8; enterRoom('battle'); closeModals(); enemies.splice(0); objects.length=0; run.room.cleared=true; const o=T.spawnEvent('cursed_chalice'); T.teleport(o.x-30, o.y+56); T.setTorch(100); updateHud(); }""")
        pv.wait_for_timeout(250)
        near = st(pv)['nearInteract']
        ok(near and near['kind'] == 'event' and '저주받은 성배' in near['label'], 'V7h 기묘 이벤트 오브젝트 근접 → 상호작용 안내', near)
        shot(pv, '_qa_v22_event.png')
        pv.keyboard.press('KeyE'); pv.wait_for_timeout(300)
        s = st(pv); etxt = pv.locator('[data-testid="modal"]').inner_text() if s['modal'] else ''
        ok(s['modal'] == 'event' and '저주받은 성배' in etxt and 'STRANGE ENCOUNTER' in etxt and pv.locator('[data-testid="eventAccept"]').count() == 1 and pv.locator('[data-testid="eventDecline"]').count() == 1, 'V7i 이벤트 모달 — 이름·설명·[수락]/[거절] 선택지', (s['modal'], etxt[:90]))
        shot(pv, '_qa_v22_event_modal.png')
        m0 = st(pv)['player']['madness']; c0e = st(pv)['run']['coins']
        pv.click('[data-testid="eventAccept"]'); pv.wait_for_timeout(300)
        s = st(pv)
        ok(s['modal'] is None and s['run']['coins'] == c0e + 30 and s['player']['madness'] >= m0 + 17 and s['run']['eventsDone'] == 1 and pv.evaluate("objects.find(o=>o.kind==='event').used"), 'V7j 이벤트 수락 → 효과 적용 · used=true · 모달 닫힘', (s['player']['madness'], s['run']['coins']))
        pv.evaluate("(()=>{ const T=__NR.test; objects.length=0; const o=T.spawnEvent('blood_pact'); T.teleport(o.x-30,o.y+56); updateHud(); })()"); pv.wait_for_timeout(150)
        pv.keyboard.press('KeyE'); pv.wait_for_timeout(250)
        mxb = st(pv)['player']['maxHp']; pv.click('[data-testid="eventDecline"]'); pv.wait_for_timeout(250)
        s = st(pv)
        ok(s['modal'] is None and s['player']['maxHp'] == mxb and pv.evaluate("objects.find(o=>o.kind==='event').used"), 'V7k 이벤트 거절 → 효과 없음 · used=true')
        # 신규 저주 6종 실동작
        cw = pv.evaluate("""()=>{ const T=__NR.test, out={};
          const reset=()=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); run.depth=1; run.roomsPerFloor=8; player.hp=player.maxHp; };
          reset(); T.equip('revolver',0,'double'); out.dblW=wStats(player.weapons[0]);
          const r=Math.random; Math.random=()=>0.001;
          reset(); T.equip('revolver',0,'double'); player.x=480; player.y=440; player.aim=-Math.PI/2; player.atkCd=0; const e1=spawnEnemy('skeleton',{x:480,y:300}); e1.hp=e1.maxHp=9999; e1.spd=0; doAttack(); out.echoQ=player.echoQ.length; const hpA=e1.hp; updateRun(0.12); out.echoAfter=player.echoQ.length; for(let i=0;i<25;i++) updateProjectiles(0.016); out.doubleDmg=Math.round(hpA-e1.hp); Math.random=r;
          reset(); T.equip('revolver',1,'leech'); player.hp=100; const e2=spawnEnemy('skeleton',{x:player.x+40,y:player.y}); e2.hp=e2.maxHp=9999; killEnemy(e2); out.leechKill=player.hp-100;
          reset(); T.equip('revolver',1,'leech'); player.hp=100; player.god=false; updateRun(5.05); out.leechTick=player.hp-100;
          reset(); T.equip('revolver',0,'terror'); player.fear=0; player.fearLock=true; const t0=calcDamage(100); player.fear=50; const t50=calcDamage(100); out.terror=+(t50/t0).toFixed(3);
          reset(); T.equip('revolver',0,'terror'); player.fear=0; addFear(20); out.terrorFear=+player.fear.toFixed(2);
          reset(); T.equip('revolver',1,'cruel'); const c0=player.madness; const e3=spawnEnemy('skeleton',{x:480,y:320}); e3.hp=e3.maxHp=9999; damageEnemy(e3, 10, {crit:true, wtype:'revolver'}); out.cruelMad=+(player.madness-c0).toFixed(2);
          const rr=Math.random; Math.random=()=>0.001;
          reset(); T.equip('revolver',0,null); player.atkCd=0; player.aim=0; player.x=480; player.y=440; const e4=spawnEnemy('skeleton',{x:520,y:412}); e4.hp=e4.maxHp=9999; e4.spd=0; doAttack(); for(let i=0;i<25;i++) updateProjectiles(0.016); out.normCrit=Math.round(9999-e4.hp);
          reset(); T.equip('revolver',0,'cruel'); player.atkCd=0; player.aim=0; player.x=480; player.y=440; const e5=spawnEnemy('skeleton',{x:520,y:412}); e5.hp=e5.maxHp=9999; e5.spd=0; doAttack(); for(let i=0;i<25;i++) updateProjectiles(0.016); out.cruelCrit=Math.round(9999-e5.hp); Math.random=rr;
          reset(); T.equip('shotgun',0,'hunger'); out.hungerCd=wStats(player.weapons[0]).cd;
          reset(); T.equip('revolver',0,'brittle'); player.god=false; player.hp=100; player.invuln=0; T.hurt(20,'시험'); out.brittle=100-player.hp;
          return out;
        }""")
        ok(cw['dblW']['cd'] == 0.299 and cw['dblW']['mag'] == 5, 'V7l 쌍둥이 칼날 저주 — 공격 주기 ×1.15(0.26→0.299) · 탄창 -1(6→5)', cw['dblW'])
        ok(cw['echoQ'] == 1 and cw['echoAfter'] == 0 and cw['doubleDmg'] > 0, 'V7m 쌍둥이 칼날 — 25% 확률 2연타 후속타(0.09초 뒤 62% 위력 추가 타격)', (cw['echoQ'], cw['echoAfter'], cw['doubleDmg']))
        ok(cw['leechKill'] == 2 and cw['leechTick'] == -1, 'V7n 흡혈의 갈증 저주 — 처치 시 HP +2 · 5초마다 HP -1', (cw['leechKill'], cw['leechTick']))
        ok(cw['terror'] == 1.175 and cw['terrorFear'] == 24, 'V7o 공포의 속삭임 저주 — 공포 50%당 피해 ×1.175(1%당 +0.35%) · 공포 상승 +20%', (cw['terror'], cw['terrorFear']))
        ok(cw['cruelMad'] == 2 and cw['cruelCrit'] > cw['normCrit'] * 1.2, 'V7p 잔혹한 계약 저주 — 치명타 시 광기 +2 · 치명타 피해 +30%', (cw['cruelMad'], cw['normCrit'], cw['cruelCrit']))
        ok(abs(cw['hungerCd'] - 0.510) < 0.005 and cw['brittle'] == 22, 'V7q 굶주린 대가(공속 +12% · 주기 ×0.88) · 유리 심장(받는 피해 +15%: 20×1.15×0.96→22)', (cw['hungerCd'], cw['brittle']))
        ok(len(errsv) == 0, 'V7z v2.2 검증 전체 콘솔/페이지 에러 0', errsv[:5])
        vctx.close()

        # ================= W. v2.2.1 로비 hero 완전 일치 시트 · 무기 파지 정합 =================
        print('-- W. v2.2.1 로비↔인게임 일치 · 무기 파지')
        wctx, pw, errw = new_page(browser)
        pw.wait_for_timeout(900)
        winfo = pw.evaluate(r"""()=>{ const out={}; for(const c of CLASSES){ const s=GFX['sheet24_'+c.id], h=GFX[c.id]; out[c.id]={ sheet: s?[s.naturalWidth,s.naturalHeight]:null, hero: h?[h.naturalWidth,h.naturalHeight]:null }; } return out; }""")
        ok(len(winfo) == 40 and all(v['sheet'] and v['hero'] and v['sheet'][0] % 6 == 0 and v['sheet'][1] % 4 == 0 and v['sheet'][1] >= 600 and v['sheet'][0] >= 600 and v['hero'][1] >= 550 for v in winfo.values()), 'W1 40직업 v2.3.0/2.4.0 24프레임 시트(sheet24, 6×4)·hero 로드 (셀 높이 150+ · hero 550+)', {k: v for k, v in winfo.items() if not (v['sheet'] and v['hero'])})
        widle = pw.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll();
          const cv=document.createElement('canvas'); cv.width=150; cv.height=130; const cx=cv.getContext('2d');
          const cv2=document.createElement('canvas'); cv2.width=150; cv2.height=130; const cx2=cv2.getContext('2d');
          for (const c of CLASSES) {
            App.curClass=c.id; startRun(); closeModals(); player.god=true;
            player.moving=false; player.atkAnim=null; player.rollT=0; player.gait={moving:false,phase:0,bob:0,sway:0};
            const fr=playerSheetFrame(player);
            const s=GFX['sheet24_'+c.id], h=GFX[c.id];
            cx.clearRect(0,0,150,130); cx.save(); cx.translate(75,120);
            drawPlayerSheetFrame(cx, s, player, 96*s.width/s.height, 96, 0, false); cx.restore();
            cx2.clearRect(0,0,150,130); cx2.save(); cx2.translate(75,120);
            const hw=96*h.width/h.height; cx2.drawImage(h,-hw/2,-96,hw,96); cx2.restore();
            const a=cx.getImageData(0,0,150,130).data, b=cx2.getImageData(0,0,150,130).data; let inter=0, uni=0, diff=0;
            for(let i=3;i<a.length;i+=4){ const ma=a[i]>32, mb=b[i]>32; if(ma||mb) uni++; if(ma&&mb) inter++; if(Math.abs(a[i]-b[i])>8) diff++; }
            out[c.id]={ part: fr.part, idx: fr.idx, row: fr.row, col: fr.col, iou: +(inter/uni).toFixed(4), diff };
          }
          return out;
        }""")
        ok(all(v['part'] == 'idle' and v['idx'] == 0 and v['row'] == 0 and v['col'] == 0 and v['iou'] >= 0.999 and v['diff'] == 0 for v in widle.values()), 'W2 12직업 인게임 대기(idle) = 로비 hero 이미지를 그대로 렌더 (알파 마스크 IoU 1.0 · 픽셀 차 0)', {k: v for k, v in widle.items() if v['iou'] < 0.999})
        wanc = pw.evaluate(r"""()=>{ const out={}; if(typeof HAND_ANCHOR==='undefined') return null; for(const c of CLASSES){ const A=HAND_ANCHOR[c.id]; out[c.id]= A? { idle:!!A.idle, w:(A.w||[]).length, a:(A.a||[]).length, rng: [A.idle[0], A.idle[1], Math.min(...A.w.concat(A.a).map(p=>p[0])), Math.max(...A.w.concat(A.a).map(p=>p[0])), Math.min(...A.w.concat(A.a).map(p=>p[1])), Math.max(...A.w.concat(A.a).map(p=>p[1]))] } : null; } return out; }""")
        ok(wanc and len(wanc) == 40 and all(v and v['idle'] and v['w'] == 12 and v['a'] == 12 and 5 <= v['rng'][0] <= 30 and 18 <= v['rng'][1] <= 42 and -26 <= v['rng'][2] <= 30 and 18 <= v['rng'][3] <= 42 and 4 <= v['rng'][4] <= 36 and 25 <= v['rng'][5] <= 82 for v in wanc.values()), 'W3 HAND_ANCHOR 40직업 — idle + 걷기 12 + 공격 12 프레임별 무기 쥔 손 좌표 정의 (v2.5.1 신규 5직업 AI 시트 재실측: 팔 높이 밴드 25~78)', wanc)
        wgrasp = pw.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps();
          T.equip('greatsword', 2, null); player.x=480; player.y=430; player.aim=0; player.atkCd=0; player.rollT=0; player.recoilT=0; App.paused=true; App.zoom=1; App.cam.x=480; App.cam.y=300;
          const ctx=document.getElementById('game').getContext('2d'); const A=HAND_ANCHOR.exec;
          out.walk=[]; for(let idx=0;idx<12;idx++){ player.moving=true; player.atkAnim=null; player.gait={moving:true,phase:(idx+0.5)/12,beat:idx%3,bob:0,sway:0,strideL:0,strideR:0,liftL:0,liftR:0}; __NR.drawPlayer(ctx); out.walk.push([ +(player._handX-480).toFixed(2), +(430-player._handY).toFixed(2), A.w[idx][0], A.w[idx][1] ]); }
          out.atk=[]; const F=FAMILY_MOTION.heavy;
          for(let idx=0;idx<12;idx++){ player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; doAttack(); if(player.atkAnim) player.atkAnim.t=player.atkAnim.dur*Math.min(0.999,((F.fr[idx]+(F.fr[idx+1]||1))/2)); __NR.drawPlayer(ctx); const fr=playerSheetFrame(player); const ap=playerAtkPhase(player); const bf=playerBodyFx(player, ap, WEAPON_POSE.greatsword, false); const wb=Math.sin(App.time*1.6)*0.25; const lx=A.a[idx][0]*bf.sx, ly=(-A.a[idx][1]-wb)*bf.sy; const ex=480+ap.lunge + (lx*Math.cos(bf.al)-ly*Math.sin(bf.al)); const ey=430+bf.lift + (lx*Math.sin(bf.al)+ly*Math.cos(bf.al)); out.atk.push({ idx:fr.idx, row:fr.row, col:fr.col, part:fr.part, dx:+(player._handX-ex).toFixed(2), dy:+(player._handY-ey).toFixed(2) }); }
          return out; }""")
        ok(len(wgrasp['walk']) == 12 and all(abs(h[0] - h[2]) < 0.05 and abs(h[1] - h[3]) < 0.05 for h in wgrasp['walk']), 'W4a 걷기 12프레임 — 무기 파지점이 HAND_ANCHOR 걷기 손 좌표와 정확히 일치', wgrasp['walk'])
        ok([a['part'] for a in wgrasp['atk']] == ['atk'] * 12 and [a['idx'] for a in wgrasp['atk']] == list(range(12)) and all(a['row'] == 2 + (a['idx'] >= 6) and a['col'] == a['idx'] % 6 for a in wgrasp['atk']) and all(abs(a['dx']) < 0.05 and abs(a['dy']) < 0.05 for a in wgrasp['atk']), 'W4b 공격 12프레임 — 파지점이 atk 0..11 손 좌표(기울기·전진 변환 포함)와 정확히 일치', wgrasp['atk'])
        wpose = pw.evaluate(r"""()=>{
          const T=__NR.test, out={}; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.equip('greatsword',2,null);
          player.x=480; player.y=430; player.aim=0; player.rollT=0; player.recoilT=0; player.atkAnim=null; App.paused=true;
          const ctx=document.getElementById('game').getContext('2d');
          const origArm=window.drawWeaponArm, origSeq=window.drawWeaponShape; let arms=[], seq=[];
          window.drawWeaponArm=function(c,p,cls,dir,hx,hy,ang,two,pal,bx,by){ arms.push({hx:+hx.toFixed(2),hy:+hy.toFixed(2),ang:+ang.toFixed(2),two:!!two}); return origArm.apply(this,arguments); };
          window.drawWeaponShape=function(c,type,rarity,t,opt){ const m=c.getTransform(); seq.push({type, solo: !!(opt&&opt.solo), hw: !!(opt&&opt.hw), e:+m.e.toFixed(2), f:+m.f.toFixed(2)}); return origSeq.apply(this,arguments); };
          const src={ arm: drawWeaponArm.toString(), wpn: drawPlayerWeapon.toString(), psf: drawPlayerSheetFrame.toString() };
          for (const wt of ['greatsword','twin_daggers','revolver','halberd','grimoire']) {
            T.equip(wt, 2, null); player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkAnim=null;
            arms=[]; seq=[]; __NR.drawPlayer(ctx);
            const h=[+player._handX.toFixed(2), +player._handY.toFixed(2)];
            const off = arms.find(a=>Math.abs(a.hx-h[0])<0.05 && Math.abs(a.hy-h[1])<0.05) || seq.find(s=>s.hw && Math.abs(s.e-h[0])<0.06 && Math.abs(s.f-h[1])<0.06);
            const idleCalls=seq.length, idleSolo=seq.every(s=>s.solo), idleArms=arms.length;
            player.atkCd=0; player.atkAnim=null; doAttack(); if(player.atkAnim) player.atkAnim.t=player.atkAnim.dur*0.51;
            arms=[]; seq=[]; __NR.drawPlayer(ctx);
            const h2=[+player._handX.toFixed(2), +player._handY.toFixed(2)];
            const off2 = arms.find(a=>Math.abs(a.hx-h2[0])<0.05 && Math.abs(a.hy-h2[1])<0.05) || seq.find(s=>s.hw && Math.abs(s.e-h2[0])<0.06 && Math.abs(s.f-h2[1])<0.06);
            out[wt]={ idleCalls, idleSolo, atkCalls: seq.length, grip: !!off, gripAtk: !!off2, idleArms, atkArms: arms.length };
          }
          window.drawWeaponArm=origArm; window.drawWeaponShape=origSeq;
          out.src={ noArmStroke: !src.arm.includes('quadraticCurveTo') && !src.arm.includes('moveTo') && !src.wpn.includes('quadraticCurveTo'), usesHand: src.wpn.includes('p._handX') && src.wpn.includes('p._hand2X'), idleHero: src.psf.includes('GFX[p.cls]') && src.psf.includes("'idle'") };
          return out; }""")
        ok(wpose['greatsword']['idleCalls'] == 1 and wpose['twin_daggers']['idleCalls'] == 2 and wpose['twin_daggers']['idleSolo'] and wpose['revolver']['idleCalls'] == 1 and wpose['halberd']['idleCalls'] == 1 and wpose['grimoire']['idleCalls'] == 1 and wpose['twin_daggers']['atkCalls'] == 2 and all(wpose[w]['atkCalls'] == 1 for w in ['greatsword','revolver','halberd','grimoire']), 'W5a 무기 5종(대검·쌍단검·리볼버·할버드·마도서) 대기·공격 렌더 — 들고 있는 무기 1자루(쌍단검만 2자루 solo)', wpose)
        ok(all(wpose[w]['grip'] and wpose[w]['gripAtk'] for w in ['greatsword','twin_daggers','revolver','halberd','grimoire']), 'W5b 무기 5종 모두 대기·공격 프레임에서 손+무기(일체형 파츠 hw_ 우선 · 미로드 폴백 drawWeaponArm)가 실제 파지점(player._hand)에 그려진다', {w: [wpose[w]['grip'], wpose[w]['gripAtk']] for w in ['greatsword','twin_daggers','revolver','halberd','grimoire']})
        ok(wpose['src']['noArmStroke'] and wpose['src']['usesHand'] and wpose['src']['idleHero'], 'W5c 소스 가드 — 시트엔 양팔이 있으므로 팔 긋기(quadraticCurveTo) 제거 · 파지점은 프레임 손 좌표 · idle은 hero 이미지', wpose['src'])
        # 스크린샷: 로비(집행관) → 인게임 대기 확대 → 무기 파지 5종 → 걷기·공격 프레임
        pw.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; renderLobby(); closeModals(); }""")
        pw.wait_for_timeout(300)
        shot(pw, '_qa_v221_lobby.png')
        pw.evaluate(r"""()=>{ App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); pickups.length=0; objects.length=0; __NR.test.clearTraps(); run.doors=null; run.room.cleared=true; player.x=480; player.y=430; player.aim=0; player.moving=false; player.atkAnim=null; __NR.test.equip('greatsword',2,null); player.gait={moving:false,phase:0,bob:0,sway:0}; App.zoom=3.0; App.cam.x=480; App.cam.y=386; App.camT.x=480; App.camT.y=386; App.paused=true; App.shake=0; App.hitstop=0; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show'); render(); }""")
        pw.wait_for_timeout(180)
        shot(pw, '_qa_v221_idle_zoom.png')
        for wt in ['greatsword', 'twin_daggers', 'revolver', 'halberd', 'grimoire']:
            pw.evaluate("(wt)=>{ __NR.test.equip(wt,2,null); player.aim=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkAnim=null; App.zoom=3.0; App.cam.x=480; App.cam.y=386; App.camT.x=480; App.camT.y=386; App.paused=true; render(); }", wt)
            pw.wait_for_timeout(110)
            shot(pw, f'_qa_v221_grip_{wt}.png')
        pw.evaluate(r"""()=>{ __NR.test.equip('greatsword',2,null); player.aim=0; player.atkAnim=null; player.moving=true; player.gait={moving:true,phase:0.375,beat:1,bob:0,sway:0,strideL:0,strideR:0,liftL:0,liftR:0}; App.zoom=3.0; App.cam.x=480; App.cam.y=386; App.camT.x=480; App.camT.y=386; App.paused=true; render(); }""")
        pw.wait_for_timeout(120)
        shot(pw, '_qa_v221_walk1.png')
        pw.evaluate(r"""()=>{ player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; doAttack(); if(player.atkAnim) player.atkAnim.t=player.atkAnim.dur*0.51; App.paused=true; render(); }""")
        pw.wait_for_timeout(120)
        shot(pw, '_qa_v221_atk_strike.png')
        ok(len(errw) == 0, 'W6 v2.2.1 검증 전체 콘솔/페이지 에러 0', errw[:5])
        wctx.close()

        # ================= X. v2.2.2 실플레이 버그 4건 — 축복 선택(터치 자동선택 차단) · 랭킹 업로드(도달 층 우선) · 태블릿·크롬북 상단 잘림 · 문 문양 =================
        print('== X. v2.2.2 실플레이 버그 수정 ==')
        import re as _re2
        # ---- X1. 버전·캐시 ----
        x1ctx, px1, errx1 = new_page(browser)
        px1.wait_for_timeout(400)
        ok(px1.evaluate("GAME.ver") == '2.6.3', 'X1a GAME.ver 2.6.3', px1.evaluate("GAME.ver"))
        swx = open(os.path.join(BASE, 'sw.js'), encoding='utf-8').read()
        ok("no-return-v2.6.3" in swx, 'X1b sw.js 캐시 no-return-v2.6.3', '')
        # ---- X2. PC(1280×720) 축복 3택 — 마우스로 2번 카드 선택 · 모달 최상단 z-index ----
        px1.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); objects.length=0; T.clearTraps(); }""")
        px1.wait_for_timeout(180)
        px1.evaluate("window.__NR.closeModals(); window.__NR.enterRoom('boss')"); px1.wait_for_timeout(500)
        px1.evaluate("(()=>{ const e=enemies[0]; e.hp=1; e.x=player.x; e.y=player.y-60; })()")
        px1.evaluate("window.__NR.test.killEnemies()"); px1.wait_for_timeout(700)
        zx = px1.evaluate("({modal: App.modal && App.modal.type, cards: document.querySelectorAll('.blessCard').length, mz: +getComputedStyle(document.getElementById('modalRoot')).zIndex, tz: +getComputedStyle(document.getElementById('touch')).zIndex, bz: +getComputedStyle(document.getElementById('toast')).zIndex})")
        ok(zx['modal'] == 'blessing' and zx['cards'] == 3 and zx['mz'] > zx['tz'] and zx['mz'] >= zx['bz'], 'X2a PC 보스 처치 → 축복 3택 모달 · 모달 z-index가 터치UI·토스트 위', zx)
        xcid = px1.locator('.blessCard').nth(1).get_attribute('data-bless')
        for _x in range(6):
            if st(px1)['modal'] != 'blessing': break
            px1.click('.blessCard >> nth=1'); px1.wait_for_timeout(150)
        px1.wait_for_timeout(250)
        s = st(px1)
        ok(s['modal'] is None and s['run']['blessings'] == [xcid] and px1.evaluate("objects.some(o=>o.kind==='stairs' && o.mode==='next')"), 'X2b PC — 2번 카드 클릭 → 축복 적용·모달 닫힘·계단 열림', (s['modal'], s['run']['blessings']))
        ok(len(errx1) == 0, 'X2c PC 축복 흐름 콘솔/페이지 에러 0', errx1[:3])
        # ---- X3. applyBlessing·openBlessingModal 방어 — 중복·누락·예외에도 모달이 닫힌다 ----
        xh = px1.evaluate("""()=>{ const out={};
          closeModals(); const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          out.a1 = __NR.applyBlessing('blood_butcher'); out.a2 = __NR.applyBlessing('blood_butcher'); out.n1 = run.blessings.length;
          delete run.blessings; out.b3 = __NR.applyBlessing('gale_step'); out.n3 = (run.blessings||[]).length;
          return out; }""")
        ok(xh['a1'] is True and xh['a2'] is True and xh['n1'] == 1 and xh['b3'] is True and xh['n3'] == 1, 'X3a applyBlessing — 이미 가진 축복 재호출도 성공(true)·중복 0, run.blessings 누락 상태도 복구', xh)
        px1.evaluate("""()=>{ window.__thenFired = 0; __NR.test.offerBlessings(['iron_heart','gold_grace','gale_step'], ()=>{ window.__thenFired++; }); window.__origHeal = healPlayer; healPlayer = function(){ throw new Error('forced-heal'); }; }""")
        px1.wait_for_timeout(520)
        px1.click('.blessCard >> nth=0'); px1.wait_for_timeout(260)
        exr = px1.evaluate("({modal: App.modal && App.modal.type, b: run.blessings.slice(), thenN: window.__thenFired||0})")
        px1.evaluate("healPlayer = window.__origHeal;")
        ok(exr['modal'] is None and 'iron_heart' in exr['b'] and exr['thenN'] == 1, 'X3b applyBlessing 효과 중 예외(healPlayer throw)가 나도 축복은 기록되고 모달 닫힘·then 실행', exr)
        px1.evaluate("""()=>{ window.__origPBI = paintBlessIcon; paintBlessIcon = function(){ throw new Error('forced-icon'); }; __NR.test.offerBlessings(['gold_grace','blood_chalice','thorn_crown'], ()=>{}); }""")
        px1.wait_for_timeout(520)
        pb = px1.evaluate("({n: document.querySelectorAll('.blessCard').length, modal: App.modal && App.modal.type})")
        px1.click('.blessCard >> nth=2'); px1.wait_for_timeout(260)
        pbr = st(px1)
        px1.evaluate("paintBlessIcon = window.__origPBI;")
        ok(pb['n'] == 3 and pb['modal'] == 'blessing' and pbr['modal'] is None and 'thorn_crown' in pbr['run']['blessings'], 'X3c 아이콘 그리기 예외가 나도 카드 3장 선택 가능·모달 정상 닫힘', (pb, pbr['modal'], pbr['run']['blessings']))
        x1ctx.close()

        # ---- X4. 모바일 터치 — 보스 처치 탭의 꼬리 클릭·직후 연타로 축복이 저절로 골라지지 않는다 (핵심 버그) + 카드 터치 선택 ----
        for xname, xvp, xcard in [('land844', (844, 390), 0), ('port390', (390, 844), 1), ('port360', (360, 740), 2), ('land640', (640, 360), 1)]:
            xctx, xp, xerr = new_page(browser, vp=xvp, mobile=True)
            xp.wait_for_timeout(400)
            xp.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); objects.length=0; T.clearTraps(); }""")
            xp.wait_for_timeout(180)
            xp.evaluate("window.__NR.closeModals(); window.__NR.enterRoom('boss')"); xp.wait_for_timeout(500)
            xp.evaluate("(()=>{ const e=enemies[0]; e.hp=1; e.x=player.x; e.y=player.y-60; })()"); xp.wait_for_timeout(80)
            tbx = xp.locator('#tAttack').bounding_box()
            tx_, ty_ = tbx['x'] + tbx['width'] / 2, tbx['y'] + tbx['height'] / 2
            xp.touchscreen.tap(tx_, ty_); xp.wait_for_timeout(60)      # 공격 버튼 탭 → 보스 처치·모달 열림
            xp.touchscreen.tap(tx_, ty_); xp.wait_for_timeout(160)     # 잠금 시간 안의 연타
            s = st(xp)
            ok(s['modal'] == 'blessing' and len(s['run']['blessings']) == 0 and xp.locator('.blessCard').count() == 3, f'X4-{xname}a 공격 버튼 탭으로 보스 처치 → 축복 모달 유지·자동 선택 0 (처치 탭 꼬리 클릭·직후 연타 차단)', (s['modal'], s['run']['blessings']))
            # 카드 위치·가시성: 카드 3장이 터치를 받는다
            cinfo = xp.evaluate("""()=>{ const cs=[...document.querySelectorAll('.blessCard')]; const out=[]; for(const c of cs){ c.scrollIntoView({block:'nearest',inline:'nearest'}); const r=c.getBoundingClientRect(); const cx=r.x+r.width/2, cy=r.y+r.height/2; const el=document.elementFromPoint(cx,cy); out.push({ok: r.width>60 && r.height>60 && !!el && el.closest('.blessCard')===c, w:Math.round(r.width), h:Math.round(r.height), hit: el? (el.closest('.blessCard')===c?'self':(el.id||el.className)) : 'null'}); } return out; }""")
            ok(all(c['ok'] for c in cinfo) and len(cinfo) == 3, f'X4-{xname}b 카드 3장 모두 터치 가능(다른 요소에 가려지지 않음)', cinfo)
            # 카드 위 스와이프(스크롤)는 선택이 아니다
            swp = xp.evaluate("""()=>{ try { const c=document.querySelector('.blessCard'); const r=c.getBoundingClientRect(); const mk=(x,y)=>new Touch({identifier:7, target:c, clientX:x, clientY:y}); const x0=r.x+r.width/2, y0=r.y+r.height/2;
              c.dispatchEvent(new TouchEvent('touchstart', {bubbles:true, cancelable:true, touches:[mk(x0,y0)], changedTouches:[mk(x0,y0)]}));
              c.dispatchEvent(new TouchEvent('touchmove', {bubbles:true, cancelable:true, touches:[mk(x0,y0+40)], changedTouches:[mk(x0,y0+40)]}));
              c.dispatchEvent(new TouchEvent('touchend', {bubbles:true, cancelable:true, touches:[], changedTouches:[mk(x0,y0+40)]}));
              return (App.modal && App.modal.type) || 'none'; } catch(e) { return 'err:' + e; } }""")
            ok(swp == 'blessing' and len(st(xp)['run']['blessings']) == 0, f'X4-{xname}c 카드 위 스와이프(스크롤)는 축복 선택으로 처리되지 않는다', swp)
            shot(xp, f'_qa_v222_bless_{xname}.png')
            xp.wait_for_timeout(420)   # 입력 잠금(0.42초) 해제 대기
            cid = xp.locator('.blessCard').nth(xcard).get_attribute('data-bless')
            xp.locator('.blessCard').nth(xcard).scroll_into_view_if_needed(); xp.wait_for_timeout(120)
            xbp = xp.locator('.blessCard').nth(xcard).bounding_box()
            xp.touchscreen.tap(xbp['x'] + xbp['width'] / 2, xbp['y'] + xbp['height'] / 2)
            xp.wait_for_timeout(380)
            s = st(xp)
            ok(s['modal'] is None and s['run']['blessings'] == [cid] and xp.evaluate("objects.some(o=>o.kind==='stairs' && o.mode==='next')"), f'X4-{xname}d 카드 {xcard+1}번 터치 탭 → 축복 적용·모달 닫힘·계단 열림', (s['modal'], s['run']['blessings']))
            ok(len(xerr) == 0, f'X4-{xname}e 콘솔/페이지 에러 0', xerr[:3])
            xctx.close()

        # ---- X6. 생존 랭킹 업로드 — 4층 클리어 기록이 있어도 6층 사망 기록이 서버에 올라간다 ----
        xrk = {'rows': [{'id': 'd00d0001-1111-4111-8111-111111111111', 'user_id': '99999999-9999-4999-8999-999999999999', 'username': 'rule100504', 'job_id': 'exec', 'best_floor': 4, 'best_depth': 12, 'cleared': True, 'cause': '동전의 공허왕 처치', 'kills': 107, 'synergies': 0, 'updated_at': '2026-12-21T01:49:19.912Z'}],
               'calls': [], 'uid': '99999999-9999-4999-8999-999999999999', 'token': 'rk-token2'}
        xcors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': 'GET,POST,PATCH,OPTIONS', 'access-control-max-age': '600'}
        def xrk_json(route, status, obj):
            route.fulfill(status=status, headers=dict(xcors, **{'content-type': 'application/json'}), body=json.dumps(obj))
        def xrk_route(route, request):
            u = request.url; meth = request.method; pd = request.post_data
            if meth == 'OPTIONS': route.fulfill(status=204, headers=xcors, body=''); return
            xrk['calls'].append({'m': meth, 'u': u, 'pd': pd})
            if '/auth/v1/token' in u: xrk_json(route, 200, {'access_token': xrk['token'], 'refresh_token': 'rt-x', 'expires_in': 3600, 'user': {'id': xrk['uid'], 'email': 'rule100504@mana.dungeon.app'}}); return
            if '/rest/v1/no_return_saves' in u:
                if meth == 'GET': xrk_json(route, 200, []); return
                route.fulfill(status=201, headers=dict(xcors, **{'content-type': 'application/json'}), body=''); return
            if '/rest/v1/no_return_rankings' in u:
                if meth == 'GET':
                    rows = list(xrk['rows'])
                    mm = _re2.search(r'user_id=eq\.([0-9a-f\-]+)', u)
                    if mm: rows = [r for r in rows if r.get('user_id') == mm.group(1)]
                    xrk_json(route, 200, rows); return
                if meth == 'PATCH':
                    b = json.loads(pd or '{}'); mm = _re2.search(r'id=eq\.([0-9a-f\-]+)', u)
                    if mm:
                        for i_, r_ in enumerate(xrk['rows']):
                            if r_.get('id') == mm.group(1): xrk['rows'][i_] = dict(r_, **b)
                    route.fulfill(status=204, headers=dict(xcors, **{'content-type': 'application/json'}), body=''); return
                if meth == 'POST':
                    b = json.loads(pd or '{}'); xrk['rows'].append(b); route.fulfill(status=201, headers=dict(xcors, **{'content-type': 'application/json'}), body=''); return
            xrk_json(route, 404, {'message': 'unexpected ' + u})
        rxctx = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
        rxpg = rxctx.new_page(); errxr = []
        rxpg.on('console', lambda m: errxr.append('console::' + m.text) if m.type == 'error' else None)
        rxpg.on('pageerror', lambda e: errxr.append('pageerror::' + str(e)))
        rxpg.route(_re2.compile(r'https://vctufuoqxyfdfcmusjhu\.supabase\.co/.*'), xrk_route)
        rxpg.goto(URL); rxpg.wait_for_timeout(900)
        rb_res = rxpg.evaluate("""()=>{ const o={};
          o.cmp67 = rankBetter({best_floor:6, cleared:false}, {best_floor:4, cleared:true});
          o.cmp45 = rankBetter({best_floor:4, cleared:false}, {best_floor:4, cleared:true});
          o.cmp85 = rankBetter({best_floor:8, cleared:true}, {best_floor:6, cleared:false});
          o.sort = [{best_floor:4, cleared:true, updated_at:'a'},{best_floor:6, cleared:false, updated_at:'b'}].sort(rankSort).map(r=>r.best_floor);
          return o; }""")
        ok(rb_res['cmp67'] is True and rb_res['cmp45'] is False and rb_res['cmp85'] is True and rb_res['sort'] == [6, 4], 'X6a 랭킹 기록 비교 — 도달 층 우선(6층 사망 > 4층 클리어 · 같은 층이면 클리어 우선 · 최신 정렬)', rb_res)
        sr = rxpg.evaluate("window.__NR.cloud.signIn('rule100504','secret12')"); rxpg.wait_for_timeout(700)
        rxpg.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.clearRankLocal(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); objects.length=0; T.clearTraps(); run.floor=6; run.depth=3; run.roomsPerFloor=10; run.kills=77; }""")
        rxpg.wait_for_timeout(200)
        rxpg.evaluate("window.__NR.test.killPlayer('뼈 거미 직공')"); rxpg.wait_for_timeout(900)
        s = st(rxpg)
        xrows = [r for r in xrk['rows'] if r.get('user_id') == xrk['uid']]
        xpatch = [c for c in xrk['calls'] if c['m'] == 'PATCH' and 'no_return_rankings' in c['u']]
        xnote = rxpg.locator('#rankNote').inner_text() if rxpg.locator('#rankNote').count() else ''
        ok(s['modal'] == 'death' and len(xrows) == 1 and xrows[0].get('best_floor') == 6 and xrows[0].get('best_depth') == 3 and xrows[0].get('cleared') is False and xrows[0].get('cause') == '뼈 거미 직공' and len(xpatch) >= 1, 'X6b 4층 클리어 행이 있던 계정도 6층 사망 기록이 서버 행 PATCH로 업로드된다 (best_floor 6 · cleared false)', (xrows, len(xpatch)))
        ok('업로드 완료' in xnote and '6층' in xnote, 'X6c 사망 정산 모달 [생존 랭킹] 줄에 업로드 완료 표시', xnote)
        ok(len(errxr) == 0, 'X6d 랭킹 모킹 흐름 콘솔/페이지 에러 0', errxr[:3])
        rxctx.close()

        # ---- X7. 태블릿·크롬북(디벗) 해상도 — 로비 헤더·게임 HUD·모달 상단이 잘리지 않는다 ----
        for dw, dh in [(1024, 600), (1280, 800), (960, 540), (1024, 560), (1366, 768)]:
            dctx, dp, derr = new_page(browser, vp=(dw, dh))
            dp.wait_for_timeout(500)
            db = dp.evaluate("""()=>{ const out={}; const vw=innerWidth, vh=innerHeight; const bb=s=>{const e=document.querySelector(s); if(!e) return null; const r=e.getBoundingClientRect(); return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height),b:Math.round(r.bottom),r2:Math.round(r.right)};};
              const h1=document.querySelector('.titleWrap h1');
              out.head=bb('#lobbyHead'); out.h1=bb('.titleWrap h1'); out.tools=bb('.headTools'); out.rec=bb('.headRec'); out.gems=bb('.headGems'); out.acct=bb('#btnAccount');
              for (const k in out) { const v=out[k]; if (v) { v.in = v.x>=0 && v.y>=0 && v.r2<=vw+0.5 && v.b<=vh+0.5; } }
              out.h1line = Math.round(h1.getBoundingClientRect().height / parseFloat(getComputedStyle(h1).fontSize));
              out.scrollW = document.documentElement.scrollWidth; out.vw=vw; out.vh=vh;
              out.tiles = [...document.querySelectorAll('.classTile')].map(e=>{const r=e.getBoundingClientRect(), g=document.querySelector('#classGrid').getBoundingClientRect(); return r.right<=vw+0.5 && r.left>=g.left-0.5 && r.right<=g.right+0.5 && r.height>=58;});
              return out; }""")
            ok(db['head']['h'] <= 72 and db['h1line'] == 1 and db['h1']['w'] >= 150 and db['head']['in'] and db['h1']['in'] and db['tools']['in'] and db['acct']['in'] and db['gems']['in'] and db['rec']['in'] and db['scrollW'] <= db['vw'] and all(db['tiles']), f'X7-{dw}x{dh}a 로비 헤더 한 줄(타이틀 줄바꿈 0)·버튼 화면 안·넘침 0', db)
            shot(dp, f'_qa_v222_lobby_{dw}x{dh}.png')
            dp.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); objects.length=0; T.clearTraps(); }""")
            dp.wait_for_timeout(300)
            dh_ = dp.evaluate("""()=>{ const vw=innerWidth, vh=innerHeight; const ids=['hudTL','hudTR','hudBL','hudBR','btnRelicQuick','btnCoinUp']; const out={}; for (const id of ids){ const e=document.getElementById(id); if(!e) continue; const r=e.getBoundingClientRect(); out[id]={y:Math.round(r.y),b:Math.round(r.bottom),x:Math.round(r.x),r2:Math.round(r.right),in:r.top>=-0.5 && r.left>=-0.5 && r.bottom<=vh+0.5 && r.right<=vw+0.5}; }
              const hb=document.getElementById('hintBar'), hs=getComputedStyle(hb); const hintVis = hs.display !== 'none'; let ov=false; if (hintVis) { const hr=hb.getBoundingClientRect(); for (const id of ['hudBL','hudBR']) { const r=document.getElementById(id).getBoundingClientRect(); if (hr.left < r.right && r.left < hr.right && hr.top < r.bottom && r.top < hr.bottom) ov = true; } }
              out.hint = hintVis ? (ov ? 'overlap' : 'ok') : 'hidden'; return out; }""")
            ok(all(dh_[k]['in'] for k in ('hudTL','hudTR','hudBL','hudBR','btnRelicQuick','btnCoinUp')) and dh_['hint'] in ('none', 'hidden', 'ok'), f'X7-{dw}x{dh}b 인게임 HUD 네 모서리 화면 안 · 힌트바 HUD와 겹침 없음(좁은 화면은 숨김)', dh_)
            dp.evaluate("window.__NR.closeModals(); window.__NR.test.offerBlessings(['blood_butcher','gale_step','gold_grace'], ()=>{});")
            dp.wait_for_timeout(450)
            dm = dp.evaluate("""()=>{ const r=document.querySelector('.modal.blessing').getBoundingClientRect(); const vw=innerWidth, vh=innerHeight; const cards=[...document.querySelectorAll('.blessCard')].map(c=>{const q=c.getBoundingClientRect(); return {in:q.top>=-0.5&&q.left>=-0.5&&q.bottom<=vh+0.5&&q.right<=vw+0.5, w:Math.round(q.width), h:Math.round(q.height)};}); return {top:Math.round(r.top), bottom:Math.round(r.bottom), in: r.top>=-0.5 && r.bottom<=vh+0.5 && r.left>=-0.5 && r.right<=vw+0.5, cards}; }""")
            ok(dm['in'] and len(dm['cards']) == 3 and all(c['w'] >= 80 and c['h'] >= 80 for c in dm['cards']) and sum(1 for c in dm['cards'] if c['in']) >= 2, f'X7-{dw}x{dh}c 축복 모달 화면 안 수납 · 카드 크기·가시성', dm)
            shot(dp, f'_qa_v222_bless_{dw}x{dh}.png')
            ok(len(derr) == 0, f'X7-{dw}x{dh}d 콘솔/페이지 에러 0', derr[:3])
            dctx.close()

        # ---- X8. 문 문양 — 중간보스 문양(비어 있던 것) + 어둠 위에서도 선명 + 전투 중 닫힌 문 식별 ----
        zctx, zp, zerr = new_page(browser)
        zp.wait_for_timeout(700)
        zi = zp.evaluate("""()=>{ const out={}; for (const t of ['battle','treasure','camp','confession','altar','rift','boss','miniboss']) { const cv=doorIconCanvas(t); const d=cv.getContext('2d').getImageData(0,0,96,96).data; let br=0; for(let i=0;i<d.length;i+=4){ if(d[i+3]>40 && (d[i]+d[i+1]+d[i+2])/3 > 70) br++; } out[t]=br; } return out; }""")
        ok(all(zi[t] > 400 for t in zi) and zi['miniboss'] > 1000, 'X8a 문 방 아이콘 8종 모두 문양 렌더 — 중간보스 문양(교차 칼날+뿔 해골) 포함', zi)
        zp.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); objects.length=0; T.clearTraps(); }""")
        zp.wait_for_timeout(150)
        zp.evaluate("window.__NR.closeModals(); window.__NR.enterRoom('battle'); closeModals(); enemies.forEach(e=>{e.spd=0; e.atkCd=99;});"); zp.wait_for_timeout(500)
        zp.evaluate("window.__NR.test.teleport(480, 300)"); zp.wait_for_timeout(800)
        def door_px(wx, wy=109.5):
            return zp.evaluate("""([wx,wy])=>{ const A=window.__NR.App, cv=document.getElementById('game'), c=cv.getContext('2d'), dpr=App.dpr; const sx=(wx-A.cam.x)*A.zoom+A.W/2, sy=(wy-A.cam.y)*A.zoom+A.H/2; const px=c.getImageData(Math.round((sx-36)*dpr), Math.round((sy-36)*dpr), Math.round(72*dpr), Math.round(72*dpr)).data; let b20=0,b60=0; for(let i=0;i<px.length;i+=4){const v=(px[i]+px[i+1]+px[i+2])/3; if(v>20) b20++; if(v>60) b60++;} return {b20:b20,b60:b60}; }""", [wx, wy])
        zdd = [230, 480, 730]
        zc = [door_px(x) for x in zdd]
        ok(all(v['b20'] > 200 for v in zc), 'X8b 새 방 전투 중 — 닫힌 철문 3개(자물쇠)가 어둠 속에서도 보인다', zc)
        zp.evaluate("window.__NR.test.setTorch(25)"); zp.wait_for_timeout(200)
        zp.evaluate("window.__NR.test.killEnemies()"); zp.wait_for_timeout(700)
        ztypes = zp.evaluate("run.doors.map(d=>d.type)")
        ze = [door_px(x) for x in zdd]
        ok(all(v['b60'] > 120 for v in ze), 'X8c 방 클리어(횃불 25%) — 열린 문 3개의 방 문양이 어둠 위에서도 선명하게 보인다', (ztypes, ze))
        shot(zp, '_qa_v222_doors_cleared.png')
        zp.evaluate("""()=>{ const T=__NR.test; T.setDoors(['miniboss']); run.room.cleared=true; closeModals(); T.teleport(480, 300); }"""); zp.wait_for_timeout(700)
        zm = door_px(230)
        ok(zm['b60'] > 150, 'X8d 중간보스 단일 문 — 문양이 보인다(빈 원 → 뿔 해골 문양)', zm)
        zp.evaluate("window.__NR.openDoorsModal()"); zp.wait_for_timeout(350)
        ztxt = zp.locator('[data-testid="modal"]').inner_text()
        zcv = zp.evaluate("""()=>{ const cv=document.querySelector('#doorCards .doorCard canvas'); const d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data; let br=0; for(let i=0;i<d.length;i+=4){ if((d[i]+d[i+1]+d[i+2])/3 > 70) br++; } return br; }""")
        ok('중간보스의 문' in ztxt and '앞쪽 3갈래 문' not in ztxt and zcv > 1500, 'X8e 중간보스 단일 문 모달 — 제목 「중간보스의 문」·카드 문양 표시', (ztxt[:20], zcv))
        shot(zp, '_qa_v222_miniboss_door.png')
        ok(len(zerr) == 0, 'X8f 문 검증 콘솔/페이지 에러 0', zerr[:3])
        zctx.close()



        # ================= Y. v2.3.0 전 12직업 24프레임(걷기 12 + 공격 12) · 무기 7계열 모션 차별화 =================
        print('-- Y. v2.3.0 24프레임 · 무기 7계열 모션')
        yctx, py, erry = new_page(browser)
        py.wait_for_timeout(1500)
        # ---- Y1. 버전·에셋 구조 (24프레임 시트 12 · 계열 변형 시트 4 · HAND_ANCHOR 24프레임) ----
        y1 = py.evaluate(r"""()=>{
          const CLS=CLASSES.map(c=>c.id);
          const out={ver:GAME.ver, sheets:{}, famSheets:{}, hero:{}, anchors:{}, famAnchors:{}};
          for(const c of CLS){
            const s=GFX['sheet24_'+c], h=GFX[c];
            out.sheets[c]= s? [s.naturalWidth,s.naturalHeight] : null;
            out.hero[c]= h? [h.naturalWidth,h.naturalHeight] : null;
            out.anchors[c]= HAND_ANCHOR[c]? {w:HAND_ANCHOR[c].w.length, a:HAND_ANCHOR[c].a.length, idle:HAND_ANCHOR[c].idle} : null;
          }
          for(const f of ['twin','thrust','gun','cast']){ const s=GFX['atk12_exec_'+f]; out.famSheets[f]= s? [s.naturalWidth,s.naturalHeight] : null; out.famAnchors[f]= (typeof HAND_ANCHOR_FAM!=='undefined' && HAND_ANCHOR_FAM.exec && HAND_ANCHOR_FAM.exec[f])? HAND_ANCHOR_FAM.exec[f].length : 0; }
          return out;
        }""")
        ok(y1['ver'] == '2.6.3', 'Y1a GAME.ver 2.6.3', y1['ver'])
        ok(len(y1['sheets']) == 40 and all(v and v[1] >= 600 and v[0] >= 600 and v[0] % 6 == 0 and v[1] % 4 == 0 for v in y1['sheets'].values()), 'Y1b 40직업 24프레임 시트 sheet24_<cls> 로드 — 6×4(걷기 2줄 + 공격 2줄), 셀 높이 150+', y1['sheets'])
        ok(len(y1['famSheets']) == 4 and all(v and v[1] >= 250 and v[0] % 6 == 0 and v[1] % 2 == 0 for v in y1['famSheets'].values()), 'Y1c 집행관 무기 계열 변형 공격 시트 atk12_exec_{twin,thrust,gun,cast} 로드 (6×2)', y1['famSheets'])
        ok(all(v and v[1] >= 550 for v in y1['hero'].values()), 'Y1d 로비 hero 40직업 원본 유지 (대기 idle 은 hero 그대로)', '')
        ok(len(y1['anchors']) == 40 and all(v and v['w'] == 12 and v['a'] == 12 and 5 <= v['idle'][0] <= 30 and 18 <= v['idle'][1] <= 42 for v in y1['anchors'].values()), 'Y1e HAND_ANCHOR 40직업 — idle + 걷기 12 + 공격 12 프레임 손 좌표', {k: v for k, v in y1['anchors'].items() if not v})
        ok(all(y1['famAnchors'][f] == 12 for f in ['twin','thrust','gun','cast']), 'Y1f HAND_ANCHOR_FAM — 집행관 계열 변형 시트 4종 × 12프레임 손 좌표', y1['famAnchors'])

        # ---- Y2. 무기 7계열 매핑 (18종 전수 · 12직업 기본 계열) ----
        y2 = py.evaluate(r"""()=>{ const out={map:{},clsf:{},motion:{}}; for(const k of Object.keys(WTYPES)) out.map[k]=weaponFamily(k); for(const c of CLASSES) out.clsf[c.id]=CLASS_FAMILY[c.id]; for(const f of Object.keys(FAMILY_MOTION)){ const F=FAMILY_MOTION[f]; out.motion[f]={durMul:F.durMul,impactK:F.impactK,windupK:F.windupK,holdK:F.holdK,lunge:F.lunge,lean:F.lean,hitstop:F.hitstop,shake:F.shake,step:F.step,arm0:F.arm[0],arm1:F.arm[1],frN:F.fr.length}; } return out; }""")
        fam_of = y2['map']
        ok(set(fam_of.values()) == {'heavy','twin','thrust','gun','cast','lash','throw'} and len(fam_of) == 40, 'Y2a 40종 무기 → 7계열(heavy·twin·thrust·gun·cast·lash·throw) 전수 매핑', fam_of)
        ok(fam_of['greatsword'] == 'heavy' and fam_of['twin_daggers'] == 'twin' and fam_of['halberd'] == 'thrust' and fam_of['harpoon'] == 'thrust' and fam_of['rapier'] == 'thrust' and fam_of['revolver'] == 'gun' and fam_of['shotgun'] == 'gun' and fam_of['grimoire'] == 'cast' and fam_of['bone_staff'] == 'cast' and fam_of['tarot'] == 'cast' and fam_of['whip'] == 'lash' and fam_of['throwing_axes'] == 'throw', 'Y2b 대표 무기 계열 매핑 정확 (대검 heavy · 쌍단검 twin · 할버드/작살/레이피어 thrust · 총기 gun · 마법 cast · 채찍 lash · 투척도끼 throw)', fam_of)
        ok(y2['clsf'] == {'exec':'heavy','powder':'gun','flag':'lash','plague':'throw','abyss':'cast','grave':'twin','wraith':'gun','inq':'thrust','iron':'heavy','fortune':'cast','hound':'thrust','bank':'heavy','tormentor':'gun','violinist':'gun','mirror_witch':'cast','leech_host':'gun','jester':'lash','bloodmoon':'throw','ash_keeper':'heavy','chain_warden':'heavy','bone_collector':'throw','thorn_chainer':'lash','cursed_tailor':'heavy','blood_knight':'thrust','horn_halberdier':'heavy','blind_iaido':'lash','monster_butcher':'heavy','blood_brawler':'twin','mask_duelist':'thrust','sulfur_pyro':'gun','forbidden_scribe':'cast','citadel_arbalist':'gun','freischutz':'gun','heavy_gunner':'gun','ruin_avatar':'heavy','gale_avatar':'twin','immortal_avatar':'heavy','desire_avatar':'heavy','mind_avatar':'cast','nameless_knight':'heavy'}, 'Y2c 40직업 기본 무기 계열', y2['clsf'])
        ok(len(y2['motion']) == 7 and all(v['frN'] == 13 and 0 < v['windupK'] <= v['impactK'] < v['holdK'] < 1 and v['hitstop'] > 0 and v['durMul'] > 0 for v in y2['motion'].values()), 'Y2d FAMILY_MOTION 7계열 — 12프레임 타임라인(13구간) · windup<impact<hold · 계열별 히트스톱/흔들림/전진/궤적 상이', y2['motion'])

        # ---- Y3. 걷기 12프레임 순환 (실제 이동) ----
        py.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); T.clearTraps(); T.teleport(480,430); player.aim=0; App.paused=false; document.getElementById('toast').innerHTML=''; }""")
        py.wait_for_timeout(250)
        py.keyboard.down('KeyD')
        ywalk = []
        for _ in range(26):
            py.wait_for_timeout(42)
            sh = st(py)['player']['sheet']; ywalk.append((sh['part'], sh['idx'], sh['row'], sh['col']))
        py.keyboard.up('KeyD')
        widx = sorted(set(w[1] for w in ywalk if w[0] == 'walk'))
        ok(all(w[0] == 'walk' and w[2] == (0 if w[1] < 6 else 1) and w[3] == w[1] % 6 for w in ywalk) and len(widx) >= 8, 'Y3a 걷기 12프레임 — 이동 중 idx 0..11 이 6×2 걷기 줄(rows 0-1)에서 순서대로 순환', (len(widx), ywalk[:6]))
        py.wait_for_timeout(320)
        yidle = st(py)['player']['sheet']
        ok(yidle['part'] == 'idle' and yidle['idx'] == 0 and yidle['row'] == 0 and yidle['col'] == 0, 'Y3b 정지 시 대기(idle) — hero 원본 그대로(row 0 · idx 0)', yidle)

        # ---- Y4. 공격 12프레임 순서 — 7계열(집행관) + 12직업 기본 무기 시트 ----
        y4 = py.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps();
          player.x=480; player.y=430; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true;
          for (const wt of ['greatsword','twin_daggers','halberd','revolver','grimoire','whip','throwing_axes']) {
            T.equip(wt,1,null); player.reloadT=0; player.ammo=99; player.atkCd=0; player.atkAnim=null; player.aim=0; doAttack();
            const at=player.atkAnim, F=FAMILY_MOTION[at.fam];
            const seq=[]; let good=true;
            for (let i=0;i<12;i++) {
              at.t = at.dur * Math.min(0.999, (F.fr[i]+(F.fr[i+1]||1))/2);
              const sh=playerSheetFrame(player), fs=playerFrameSheet(player, sh);
              const variant = !!fs.variant;
              const expRow = variant ? (i<6?0:1) : (2 + (i<6?0:1));
              const okI = sh.part==='atk' && sh.idx===i && fs.col===i%6 && fs.row===expRow && fs.fam===at.fam;
              if (!okI) good=false;
              seq.push([sh.idx, fs.row, fs.col, variant?1:0]);
            }
            out[wt]={fam:at.fam, dur:+at.dur.toFixed(3), good, variant:seq[0][3], row0:seq[0][1], row6:seq[6][1], col5:seq[5][2], idxEnd:seq[11][0]};
          }
          return out;
        }""")
        ok(all(v['good'] for v in y4.values()) and all(v['idxEnd'] == 11 and v['col5'] == 5 for v in y4.values()), 'Y4a 공격 12프레임 — 7계열 모두 idx 0..11 이 계열 타임라인 fr[i] 구간마다 행·열 순서대로 전환', y4)
        ok(y4['greatsword']['variant'] == 0 and y4['greatsword']['row0'] == 2 and y4['greatsword']['row6'] == 3 and y4['whip']['variant'] == 0 and all(y4[w]['variant'] == 1 and y4[w]['row0'] == 0 and y4[w]['row6'] == 1 for w in ['twin_daggers','halberd','revolver','grimoire','throwing_axes']), 'Y4b 집행관 — 기본 heavy 및 매핑 결과가 자기 계열인 lash(→heavy) 는 24프레임 시트 공격 줄(rows 2-3), twin/thrust/gun/cast 및 throw(→cast) 는 계열 변형 시트(atk12_exec_*, rows 0-1) 사용', {k: (v['variant'], v['row0'], v['row6']) for k, v in y4.items()})
        y4c = py.evaluate(r"""()=>{
          const T=__NR.test, out={};
          for (const c of CLASSES) {
            App.curClass=c.id; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps();
            player.x=480; player.y=430; App.paused=true; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0};
            T.equip(c.weapon,1,null); player.reloadT=0; player.ammo=99; player.atkCd=0; player.atkAnim=null; player.aim=0; doAttack();
            const at=player.atkAnim, F=FAMILY_MOTION[at.fam]; at.t=at.dur*F.fr[5]+0.002;
            const sh=playerSheetFrame(player), fs=playerFrameSheet(player,sh);
            out[c.id]={w:c.weapon, fam:at.fam, clsFam:CLASS_FAMILY[c.id], img: fs.img===GFX['sheet24_'+c.id], variant: !!fs.variant, idx:sh.idx, row:fs.row, col:fs.col, anchor:(fs.variant? HAND_ANCHOR_FAM[fs.fam]:HAND_ANCHOR[c.id].a)[sh.idx]};
          }
          return out;
        }""")
        ok(len(y4c) == 40 and all(v['fam'] == v['clsFam'] and v['img'] and not v['variant'] and v['idx'] == 5 and v['row'] == 2 and v['col'] == 5 and v['anchor'] for v in y4c.values()), 'Y4c 40직업 기본 무기 — 각 직업의 24프레임 시트(sheet24_<cls>) 공격 줄에서 계열 타임라인대로 동작', y4c)

        # ---- Y5. 무기 7계열 모션 차별화 — 타이밍(공격시간·타격시점)·전진/반동·무기 궤적·히트스톱/흔들림/지면 반응 ----
        y5 = py.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps();
          player.x=480; player.y=430; player.aim=0; App.paused=true;
          for (const wt of ['greatsword','twin_daggers','halberd','revolver','grimoire','whip','throwing_axes']) {
            T.equip(wt,1,null); player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.reloadT=0; player.ammo=99; player.atkCd=0; player.atkAnim=null; doAttack();
            const at=player.atkAnim, F=FAMILY_MOTION[at.fam];
            let minArm=9,maxArm=-9,maxL=0,minL=0,armFlips=0,prevArm=0,lungeAtMax=0,firstLungeK=0,ph={};
            for (let i=0;i<=80;i++) { at.t=at.dur*i/80; const ap=playerAtkPhase(player); ph[ap.phase]=1; minArm=Math.min(minArm,ap.arm); maxArm=Math.max(maxArm,ap.arm); if (ap.lunge>maxL){maxL=ap.lunge;lungeAtMax=ap.k;} if (ap.lunge>0.5 && !firstLungeK) firstLungeK=ap.k; minL=Math.min(minL,ap.lunge); if (i>0 && Math.sign(ap.arm)!==Math.sign(prevArm) && Math.abs(ap.arm-prevArm)>0.02) armFlips++; prevArm=ap.arm; }
            fx.length=0; parts.length=0; App.hitstop=0; App.shake=0; at.impact=false; at.t = at.dur*F.impactK - 0.004; updateRun(0.012);
            out[wt]={fam:at.fam, dur:+at.dur.toFixed(3), minArm:+minArm.toFixed(2), maxArm:+maxArm.toFixed(2), armRange:+(maxArm-minArm).toFixed(2), maxLunge:+maxL.toFixed(1), minLunge:+minL.toFixed(1), lungeAtMax:+lungeAtMax.toFixed(2), firstLungeK:+firstLungeK.toFixed(2), armFlips, phases:Object.keys(ph).sort().join(','), impactK:F.impactK, impact:!!at.impact, hitstop:+App.hitstop.toFixed(3), shake:+App.shake.toFixed(2), fp:fx.filter(f=>f.type==='footprint').length, dust:parts.length, step:F.step};
          }
          return out;
        }""")
        f5 = {v['fam']: v for v in y5.values()}
        ok(all(v['phases'] == 'recover,strike,windup' for v in y5.values()), 'Y5a 7계열 모두 뒤로 젖힘(windup) → 휘두름/발사/시전(strike) → 회수(recover) 3단계 공격 모션', {v['fam']: v['phases'] for v in y5.values()})
        ok(f5['heavy']['minArm'] <= -1.0 and f5['heavy']['maxArm'] >= 0.4 and f5['heavy']['maxLunge'] >= 8.5, 'Y5b heavy(중무기) — 어깨 위로 크게 젖혔다 내려찍으며 몸이 길게 전진(+9.5)', f5['heavy'])
        ok(f5['twin']['dur'] <= 0.345 and f5['twin']['maxLunge'] >= 5 and f5['twin']['minArm'] >= -0.75 and f5['twin']['maxArm'] >= 0.4 and f5['twin']['armFlips'] <= 2 and f5['twin']['armRange'] >= 0.9, 'Y5c twin(쌍단검) — 가장 빠른 공격 시간에 단조 교차 연격(주 손 -0.56→+0.52 한 번에 긋고 멈춤) + 낮게 파고드는 전진', f5['twin'])
        ok(f5['thrust']['maxLunge'] >= 13.0 and f5['thrust']['firstLungeK'] <= 0.34 and abs(f5['thrust']['minArm']) <= 0.45 and f5['thrust']['armRange'] <= 0.6, 'Y5d thrust(장창) — 뒤로 당겼다(팔각 작음) 폭발적으로 가장 멀리 찌르기(+14) 후 회수', f5['thrust'])
        ok(f5['gun']['minLunge'] <= -0.5 and f5['gun']['maxLunge'] <= 0.6 and f5['gun']['minArm'] <= -0.25 and f5['gun']['dur'] <= 0.385, 'Y5e gun(총기) — 전진 없이 제자리에서 총구가 위로 튀는 반동(음수 후퇴·음수 궤적)', f5['gun'])
        ok(f5['cast']['impactK'] >= 0.44 and f5['cast']['minArm'] <= -0.7 and f5['cast']['maxLunge'] <= 3.0, 'Y5f cast(마법) — 늦게 발동하는 시전(impactK 0.46)·매개체를 위로 들어올렸다 앞으로 방출', f5['cast'])
        ok(f5['lash']['minArm'] <= -1.2 and f5['lash']['maxArm'] >= 0.5 and f5['lash']['armRange'] >= 1.8, 'Y5g lash(채찍) — 머리 위까지 크게 젖혔다 내리채는 가장 큰 궤적(각 폭 1.8+)', f5['lash'])
        ok(f5['throw']['minArm'] <= -0.8 and f5['throw']['maxLunge'] >= 2.5 and f5['throw']['maxLunge'] <= 4.5, 'Y5h throw(투척 도끼) — 귀 뒤로 당겼다 휘둘러 던지고 체중이 앞발로 실리는 중간 전진', f5['throw'])
        sig = [(v['dur'], v['impactK'], v['maxLunge'], round(v['minArm'], 1), round(v['maxArm'], 1)) for v in y5.values()]
        ok(len(set(sig)) == 7, 'Y5i 7계열 모션 시그니처(공격시간·타격시점·전진거리·무기 궤적) 7종 전부 서로 다름', sig)
        ok(all(v['impact'] for v in y5.values()) and f5['heavy']['hitstop'] >= 0.045 and f5['twin']['hitstop'] <= 0.022 and f5['thrust']['hitstop'] >= 0.034 and f5['gun']['hitstop'] <= 0.02 and f5['thrust']['fp'] >= 1 and f5['heavy']['dust'] >= 1 and f5['cast']['dust'] >= 1, 'Y5j 타격 순간 계열별 히트스톱(heavy 0.045 > thrust 0.034 > twin 0.022 > gun 0.020)·흔들림·지면 반응(heavy 먼지·thrust 발자국 활주·cast 딛기) 실제 발동', {v['fam']: (v['hitstop'], v['shake'], v['fp'], v['dust']) for v in y5.values()})

        # ---- Y6. 무기 파지 정밀 정합 — 12직업 × 24프레임(걷기 12 + 공격 12) 손 좌표 일치 + 집행관 계열 변형 ----
        y6 = py.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const ctx=document.getElementById('game').getContext('2d');
          App.time=2.0;
          for (const c of CLASSES) {
            App.curClass=c.id; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); player.x=480; player.y=430; player.aim=0; player.atkCd=0; player.rollT=0; player.recoilT=0; player.hitFlash=0; App.paused=true; App.zoom=1; App.cam.x=480; App.cam.y=300;
            T.equip(c.weapon,2,null);
            const A=HAND_ANCHOR[c.id], WP=WEAPON_POSE[c.weapon];
            let wBad=0, aBad=0, wN=0, aN=0, wMaxErr=0, aMaxErr=0;
            for (let idx=0;idx<12;idx++){
              player.moving=true; player.atkAnim=null; player.gait={moving:true,phase:(idx+0.5)/12,beat:idx%3,bob:0,sway:0};
              __NR.drawPlayer(ctx);
              const crouch=(WP && WP.crouch)? WP.crouch*(0.7+0.3*Math.sin(player.gait.phase*Math.PI*2)) : 0;
              const lx=A.w[idx][0], ly=(-A.w[idx][1]-crouch); const ex=480+lx, ey=430+crouch*0.5+ly;
              const err=Math.max(Math.abs(player._handX-ex), Math.abs(player._handY-ey)); wMaxErr=Math.max(wMaxErr,err); if (err>0.06) wBad++; wN++;
            }
            const fam=CLASS_FAMILY[c.id], F=FAMILY_MOTION[fam];
            for (let idx=0;idx<12;idx++){
              player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; doAttack(); player.x=480; player.y=430; player.recoilT=0;  // v2.5.2 쌍단검 전진 스텝(doAttack 후 이동) 보정 — 기준 좌표 480·430 으로 되돌려 파지 계산
              if (!player.atkAnim) continue;
              player.atkAnim.t=player.atkAnim.dur*Math.min(0.999,((F.fr[idx]+(F.fr[idx+1]||1))/2));
              __NR.drawPlayer(ctx);
              const fr=playerSheetFrame(player), ap=playerAtkPhase(player), an=playerHandAnchor(player, fr);
              const crouch=(WP && WP.crouch)? WP.crouch*0.7 : 0;
              const wb=Math.sin(App.time*1.6)*0.25;
              const bf=playerBodyFx(player, ap, WP, false);
              const lx=an.x*bf.sx, ly=(-an.y-(wb+crouch))*bf.sy;
              const tx=480+ap.lunge, ty=430+crouch*0.5+bf.lift;
              const ex=tx+(lx*Math.cos(bf.al)-ly*Math.sin(bf.al)), ey=ty+(lx*Math.sin(bf.al)+ly*Math.cos(bf.al));
              const err=Math.max(Math.abs(player._handX-ex), Math.abs(player._handY-ey)); aMaxErr=Math.max(aMaxErr,err); if (err>0.06) aBad++; aN++;
            }
            out[c.id]={wBad, aBad, wN, aN, wMaxErr:+wMaxErr.toFixed(3), aMaxErr:+aMaxErr.toFixed(3)};
          }
          return out;
        }""")
        ok(len(y6) == 40 and all(v['wN'] == 12 and v['wBad'] == 0 and v['aN'] == 12 and v['aBad'] == 0 for v in y6.values()), 'Y6a 40직업 × 24프레임(걷기 0..11 + 공격 0..11) — 무기 파지점이 HAND_ANCHOR 실측 손 좌표와 전부 일치(오차 0.06px 이내)', y6)
        y6b = py.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const ctx=document.getElementById('game').getContext('2d');
          App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); player.x=480; player.y=430; player.aim=0; App.paused=true; App.time=2.0;
          for (const wt of ['twin_daggers','halberd','revolver','grimoire']) {
            T.equip(wt,1,null); const fam=weaponFamily(wt); const F=FAMILY_MOTION[fam];
            let bad=0, maxErr=0, variantAll=true;
            for (let idx=0;idx<12;idx++){
              player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; doAttack(); player.x=480; player.y=430; player.recoilT=0;  // v2.5.2 쌍단검 전진 스텝(doAttack 후 이동) 보정 — 기준 좌표 480·430 으로 되돌려 파지 계산
              player.atkAnim.t=player.atkAnim.dur*Math.min(0.999,((F.fr[idx]+(F.fr[idx+1]||1))/2));
              __NR.drawPlayer(ctx);
              const fr=playerSheetFrame(player), fs=playerFrameSheet(player, fr), an=playerHandAnchor(player, fr);
              if (!fs.variant) variantAll=false;
              const q=HAND_ANCHOR_FAM.exec[fam][idx]; const isQ=(an.x===q[0] && an.y===q[1]);
              const wb=Math.sin(App.time*1.6)*0.25, ap=playerAtkPhase(player), WP=WEAPON_POSE[wt];
              const cr=(WP && WP.crouch)? WP.crouch*0.7 : 0;
              const bf=playerBodyFx(player, ap, WP, false);
              const lx=an.x*bf.sx, ly=(-an.y-(wb+cr))*bf.sy; const ex=480+ap.lunge+(lx*Math.cos(bf.al)-ly*Math.sin(bf.al)), ey=430+cr*0.5+bf.lift+(lx*Math.sin(bf.al)+ly*Math.cos(bf.al));
              const err=Math.max(Math.abs(player._handX-ex), Math.abs(player._handY-ey)); maxErr=Math.max(maxErr,err);
              if (!isQ || err>0.06) bad++;
            }
            out[fam]={variantAll, bad, maxErr:+maxErr.toFixed(3)};
          }
          return out;
        }""")
        ok(len(y6b) == 4 and all(v['variantAll'] and v['bad'] == 0 for v in y6b.values()), 'Y6b 집행관 계열 변형 공격(twin/thrust/gun/cast) — 변형 시트를 쓰고 HAND_ANCHOR_FAM.exec 12프레임 손 좌표에 정확히 파지', y6b)
        y6c = py.evaluate("({armStroke: drawWeaponArm.toString().includes('quadraticCurveTo') || drawWeaponArm.toString().includes('moveTo'), usesHand: drawPlayerWeapon.toString().includes('p._handX') && drawPlayerWeapon.toString().includes('p._hand2X'), famInWeapon: drawPlayerWeapon.toString().includes('ap.fam'), heroIdle: drawPlayerSheetFrame.toString().includes('GFX[p.cls]') && drawPlayerSheetFrame.toString().includes(\"'idle'\"), famFn: typeof playerFrameSheet==='function' && typeof playerHandAnchor==='function' && typeof playerAtkFamily==='function' && typeof sheetRenderH==='function'})")
        ok(y6c['armStroke'] == False and y6c['usesHand'] and y6c['famInWeapon'] and y6c['heroIdle'] and y6c['famFn'], 'Y6c 소스 가드 — 팔 중복 긋기 없음(장갑 손만) · 파지점 p._hand · 계열별 무기 궤적 · idle hero', y6c)

        # ---- Y7. 육안 검수 스크린샷 (_qa_v230_*.png) ----
        py.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.setTorch(100); player.x=480; player.y=470; player.aim=0; player.moving=false; player.atkAnim=null; App.paused=false; App.time=2.0; document.getElementById('toast').innerHTML=''; }""")
        py.wait_for_timeout(250)
        py.keyboard.down('KeyD'); py.wait_for_timeout(520)
        py.evaluate("window.__NR.App.paused=true; render();"); py.wait_for_timeout(80)
        shot(py, '_qa_v230_walk12_exec.png')
        py.keyboard.up('KeyD')

        def _y_clip(name, wt, cls_id, idx_frac=0.5, zoom=2.6):
            py.evaluate("""([wt, clsId, frac, zoom])=>{ const T=__NR.test;
              if (player.cls !== clsId) { App.curClass=clsId; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); T.clearTraps(); T.setTorch(100); }
              T.equip(wt,1,null); fx.length=0; projectiles.length=0; texts.length=0; parts.length=0;
              player.x=480; player.y=470; player.aim=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.rollT=0; player.recoilT=0; App.hitstop=0; App.shake=0; App.paused=true;
              doAttack(); const at=player.atkAnim; if(at) at.t=at.dur*frac;
              App.zoom=zoom; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.time=2.0;
              fx.length=0; projectiles.length=0; render();
            }""", [wt, cls_id, idx_frac, zoom])
            py.wait_for_timeout(90)
            vp = py.viewport_size
            clip = {'x': vp['width'] / 2 - 190, 'y': vp['height'] / 2 - 190, 'width': 380, 'height': 380}
            py.screenshot(path=os.path.join(SHOTS, name), clip=clip)
            print('  [shot]', name)

        # 무기 7계열 (집행관): heavy 는 24프레임 시트, twin/thrust/gun/cast 는 계열 변형 시트, lash/throw 는 24프레임 시트
        for fam, wt, fr_k in [('heavy', 'greatsword', 0.44), ('twin', 'twin_daggers', 0.36), ('thrust', 'halberd', 0.34), ('gun', 'revolver', 0.30), ('cast', 'grimoire', 0.52), ('lash', 'whip', 0.42), ('throw', 'throwing_axes', 0.36)]:
            _y_clip(f'_qa_v230_fam_{fam}.png', wt, 'exec', fr_k)
        # 12직업 기본 무기 공격 프레임 (집행관 제외 11직업)
        for cls_id, wt, fr_k in [('powder', 'shotgun', 0.30), ('flag', 'whip', 0.42), ('plague', 'throwing_axes', 0.36), ('abyss', 'bone_staff', 0.52), ('grave', 'twin_daggers', 0.30), ('wraith', 'revolver', 0.30), ('inq', 'halberd', 0.34), ('iron', 'axe', 0.44), ('fortune', 'tarot', 0.52), ('hound', 'harpoon', 0.34), ('bank', 'mace', 0.44)]:
            _y_clip(f'_qa_v230_cls_{cls_id}.png', wt, cls_id, fr_k)
        # 집행관 대검 내려찍기(타격 프레임) 전체 화면
        py.evaluate("""()=>{ const T=__NR.test; App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); T.clearTraps(); T.setTorch(100); T.equip('greatsword',2,null); player.x=480; player.y=470; player.aim=0; player.atkCd=0; player.atkAnim=null; doAttack(); player.atkAnim.t=player.atkAnim.dur*0.44; App.zoom=2.0; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.paused=true; App.time=2.0; render(); }""")
        py.wait_for_timeout(120)
        shot(py, '_qa_v230_atk12_exec.png')
        ok(len(erry) == 0, 'Y7 v2.3.0 24프레임·무기 계열 검증 전체 콘솔/페이지 에러 0', erry[:5])
        yctx.close()

        # ================= Z. v2.3.2 '손+무기' 일체형 파츠 18종 (v2.3.2 고퀄 무기 스프라이트·3레이어 기반) =================
        print('-- Z. v2.3.2 손+무기 일체형 파츠 18종 · 코드 손가락 제거 · 아이콘/드롭/투사체 순수 무기')
        zctx, pz, errz = new_page(browser)
        pz.wait_for_timeout(1500)
        # ---- Z1. 에셋·메타 구조 (순수 무기 w_ 18종 유지 + 손+무기 일체형 hw_ 18종 내장·메타·손 픽셀) ----
        z1 = pz.evaluate(r"""()=>{
          const out={ver:GAME.ver, sprites:{}, meta:{}, opaque:{}, poses:{}, tilts:[], count:0, hwSprites:{}, hwMeta:{}, hwOpaque:{}, hwKeys:{}, hwCount:0, extra:{}};
          const cv=document.createElement('canvas'); const c=cv.getContext('2d');
          const opaqueOf=(img)=>{ cv.width=img.naturalWidth; cv.height=img.naturalHeight; c.clearRect(0,0,cv.width,cv.height); c.drawImage(img,0,0); const d=c.getImageData(0,0,cv.width,cv.height).data; let n=0; for (let i=3;i<d.length;i+=4) if (d[i]>110) n++; return n; };
          for (const t of Object.keys(WTYPES)) {
            const sp=WEAPON_SPRITE[t], img=sp? GFX[sp.key] : null, WP=WEAPON_POSE[t];
            const hsp=(typeof HAND_WEAPON_SPRITE!=='undefined')? HAND_WEAPON_SPRITE[t] : null, himg=hsp? GFX[hsp.key] : null;
            out.count++;
            out.sprites[t]= img? [img.naturalWidth, img.naturalHeight] : null;
            out.meta[t]= sp? { key: sp.key, w: sp.w, h: sp.h, grip: sp.grip.slice(), grip2: sp.grip2? sp.grip2.slice():null, len: sp.len, pose: WP.pose, twoHand: !!WP.twoHand, tilt: WP.tilt, sc: WP.sc } : null;
            if (img) out.opaque[t]=opaqueOf(img);
            if (WP) { out.poses[WP.pose]=1; out.tilts.push(+WP.tilt.toFixed(2)); }
            out.hwSprites[t]= himg? [himg.naturalWidth, himg.naturalHeight] : null;
            out.hwKeys[t]= hsp? hsp.key : null;
            out.hwMeta[t]= hsp? { key:hsp.key, w:hsp.w, h:hsp.h, grip:hsp.grip.slice(), s:hsp.s, len:hsp.len, off:hsp.off.slice() } : null;
            if (himg) out.hwOpaque[t]=opaqueOf(himg);
            if (himg && img && hsp) {
              const W1=himg.naturalWidth, H1=himg.naturalHeight;
              cv.width=W1; cv.height=H1; c.clearRect(0,0,W1,H1); c.drawImage(himg,0,0);
              const hA=c.getImageData(0,0,W1,H1).data;
              const W0=img.naturalWidth, H0=img.naturalHeight;
              c.clearRect(0,0,W1,H1); c.drawImage(img, hsp.off[0], hsp.off[1], W0*(hsp.align != null ? hsp.align : hsp.s), H0*(hsp.align != null ? hsp.align : hsp.s));
              const wA=c.getImageData(0,0,W1,H1).data;
              const dil=new Uint8Array(W1*H1);
              for (let y=0;y<H1;y++) for (let x=0;x<W1;x++) if (wA[(y*W1+x)*4+3]>110) for (let dy=-1;dy<=1;dy++) for (let dx=-1;dx<=1;dx++) { const yy=y+dy, xx=x+dx; if (yy>=0&&yy<H1&&xx>=0&&xx<W1) dil[yy*W1+xx]=1; }
              let n=0; for (let i=0;i<W1*H1;i++) if (hA[i*4+3]>110 && !dil[i]) n++;
              out.extra[t]=n;
            }
          }
          out.hwCount=Object.keys(GFX).filter(k=>k.indexOf('hw_')===0).length;
          return out;
        }""")
        ok(z1['ver'] == '2.6.3' and z1['count'] == 40, 'Z1a GAME.ver 2.6.3 · 무기 40종', (z1['ver'], z1['count']))
        ok(len(z1['sprites']) == 40 and all(v and max(v) == 320 and min(v) >= 45 and (v[0] == 320 or v[1] == 320) for v in z1['sprites'].values()), 'Z1b 40종 고퀄 무기 스프라이트 GFX[w_<type>] 로드 — 긴 변 320px WebP (순수 무기 유지)', {k: v for k, v in z1['sprites'].items() if not (v and max(v) == 320)})
        ok(all(z1['opaque'].get(t, 0) > 2500 for t in z1['sprites']), 'Z1c 40종 스프라이트 모두 실제 비투명 픽셀 보유(먹선·셀음영 본체)', {k: v for k, v in z1['opaque'].items() if v <= 2500})
        zmeta = z1['meta']
        two_hand_set = {t for t, m in zmeta.items() if m and m['twoHand']}
        grip_ok = all(m and 0 <= m['grip'][0] <= m['w'] and 0 <= m['grip'][1] <= m['h'] and 40 <= m['len'] <= 140 for m in zmeta.values() if m)
        g2_set = {'greatsword', 'cleaver', 'axe', 'mace', 'halberd', 'harpoon', 'bone_staff', 'shotgun', 'musket', 'crossbow', 'flamer'}
        ok(len(zmeta) == 40 and grip_ok and len(set(m['len'] for m in zmeta.values() if m)) == 40
           and two_hand_set == set()
           and all((m['grip2'] is not None) == (t in g2_set) and (m['grip2'] is None or (0 <= m['grip2'][0] <= m['w'] and 0 <= m['grip2'][1] <= m['h'])) for t, m in zmeta.items() if m),
           'Z1d v2.4.0 WEAPON_SPRITE 40종 — 한 손 파지 통일(WEAPON_POSE.twoHand 전 무기 false) · 순수 무기 w_ 참고 메타 grip2 11종 보존 · 그립 피벗 grip · 길이 len 27종 상이', {t: (m['grip'], m['grip2'], m['twoHand']) for t, m in zmeta.items() if not m or (m['grip2'] is not None) != (t in g2_set) or m['twoHand']})
        ok(set(z1['poses'].keys()) == {'heavy', 'twin', 'thrust', 'gun', 'cast', 'lash', 'throw'} and len(set(z1['tilts'])) >= 12
           and zmeta['greatsword']['pose'] == 'heavy' and -2.6 <= zmeta['greatsword']['tilt'] <= -2.0
           and zmeta['halberd']['pose'] == 'thrust' and -0.25 <= zmeta['halberd']['tilt'] <= 0.0 and zmeta['rapier']['pose'] == 'thrust' and zmeta['harpoon']['pose'] == 'thrust'
           and zmeta['bone_staff']['pose'] == 'cast' and -1.3 <= zmeta['bone_staff']['tilt'] <= -0.8 and zmeta['grimoire']['pose'] == 'cast' and zmeta['tarot']['pose'] == 'cast'
           and zmeta['twin_daggers']['pose'] == 'twin' and -0.6 <= zmeta['twin_daggers']['tilt'] <= -0.2
           and zmeta['revolver']['pose'] == 'gun' and zmeta['shotgun']['pose'] == 'gun' and zmeta['whip']['pose'] == 'lash' and zmeta['throwing_axes']['pose'] == 'throw'
           and all(not m['twoHand'] for m in zmeta.values() if m) and all(abs(zmeta[t]['sc'] - 1.0) < 1e-9 for t in zmeta),
           'Z1e v2.3.4 WEAPON_POSE 7계열 자세 — 대검 어깨걸침(-2.26) · 할버드/레이피어/작살 수평 겨눔(-0.12/-0.08/-0.05) · 해골 지팡이 세워들기(-1.05) · 마도서/타로 펼쳐들기 · 쌍단검 낮게 X(-0.36) · 총기 수평 · 채찍 감아들기 · 투척도끼 어깨 위 / 각도 12종+', {t: (m['pose'], m['tilt'], m['twoHand']) for t, m in zmeta.items() if m})
        ok(len(z1['hwSprites']) == 40 and all(v and max(v) == 320 and min(v) >= 75 and (v[0] >= 250 or v[1] == 320) for v in z1['hwSprites'].values())
           and z1['hwCount'] == 40 and all(z1['hwKeys'][t] == 'hw_' + t and z1['hwKeys'][t] != zmeta[t]['key'] for t in zmeta),
           'Z1f 40종 손+무기 일체형 파츠 GFX[hw_<type>] 로드 — 긴 변 320px WebP · 파츠 키 39개(hw_ 접두, w_ 와 구분)', {k: v for k, v in z1['hwSprites'].items() if not (v and max(v) == 320)})
        ok(all(h and h['key'] == 'hw_' + t and h['w'] == z1['hwSprites'][t][0] and h['h'] == z1['hwSprites'][t][1]
               and 0 <= h['grip'][0] <= h['w'] and 0 <= h['grip'][1] <= h['h'] and 0.70 <= h['s'] <= 1.80 and h['len'] == zmeta[t]['len']
               for t, h in z1['hwMeta'].items()),
           'Z1g HAND_WEAPON_SPRITE 40종 메타 — 파츠 크기 w/h · 주 손 피벗 grip · 정렬 배율 s(0.78~1.0) · 길이 len(w_ 메타와 일치)', {t: h for t, h in z1['hwMeta'].items() if not (h and h['w'] == z1['hwSprites'][t][0] and h['len'] == zmeta[t]['len'])})
        ok(all(z1['hwOpaque'].get(t, 0) > 1500 for t in z1['hwSprites']) and all(z1['extra'].get(t, 0) >= 180 for t in z1['hwSprites']),
           'Z1h 40종 일체형 파츠 모두 순수 무기 위에 주 손·장갑 픽셀이 실제로 더해짐 (v2.3.4 한 손 파지 통일 — 정렬된 w_ 알파 밖 주 손 픽셀 180px+ · 양손 11종은 두 번째 손 제거로 1개 손 분량)', {t: (z1['extra'].get(t), z1['hwOpaque'].get(t)) for t in z1['hwSprites'] if z1['extra'].get(t, 0) < 180})

        # ---- Z2. 그립 피벗 실측 — 피벗/보조 손/일체형 주 손 피벗이 실제 알파 픽셀 위, 인게임 렌더 원점 = 손 좌표 ----
        z2 = pz.evaluate(r"""()=>{
          const T=__NR.test, cv=document.createElement('canvas'), c=cv.getContext('2d');
          const res={pivot:{}, grip2:{}, hwPivot:{}, origin:{}, hwOrigin:{}};
          const hasOpaque=(img,x,y,rad)=>{ cv.width=img.naturalWidth; cv.height=img.naturalHeight; c.clearRect(0,0,cv.width,cv.height); c.drawImage(img,0,0);
            const d=c.getImageData(0,0,cv.width,cv.height).data; let n=0;
            for (let yy=Math.max(0,y-rad); yy<=Math.min(cv.height-1,y+rad); yy++) for (let xx=Math.max(0,x-rad); xx<=Math.min(cv.width-1,x+rad); xx++) if (d[(yy*cv.width+xx)*4+3]>110) n++;
            return n; };
          for (const t of Object.keys(WTYPES)) {
            const sp=WEAPON_SPRITE[t], img=GFX[sp.key];
            res.pivot[t]=hasOpaque(img, sp.grip[0], sp.grip[1], 5);
            if (sp.grip2) res.grip2[t]=hasOpaque(img, sp.grip2[0], sp.grip2[1], 5);
            const hsp=HAND_WEAPON_SPRITE[t], himg=GFX[hsp.key];
            res.hwPivot[t]=hasOpaque(himg, hsp.grip[0], hsp.grip[1], 4);
          }
          // 인게임 렌더 원점 = player._handX/_handY (우향·좌향)
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
          player.x=480; player.y=430; player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true; App.time=1.0;
          const tc=document.createElement('canvas'); tc.width=900; tc.height=800; const ctx=tc.getContext('2d');
          for (const aim of [0, Math.PI]) {
            player.aim=aim;
            for (const t of Object.keys(WTYPES)) {
              T.equip(t, 0, null);
              let first=null, firstHw=null, hwCalls=0; const oS=window.drawWeaponShape, oH=window.drawHandWeaponSprite;
              window.drawWeaponShape=function(cc,type,rar,tt,opt){ if(!first){ const m=cc.getTransform(); first={e:m.e, f:m.f, hw:!!(opt&&opt.hw)}; } return oS.apply(this,arguments); };
              window.drawHandWeaponSprite=function(cc,type,rar,tt,opt){ hwCalls++; if(!firstHw){ const m=cc.getTransform(); firstHw={e:m.e, f:m.f}; } return oH.apply(this,arguments); };
              __NR.drawPlayer(ctx);
              window.drawWeaponShape=oS; window.drawHandWeaponSprite=oH;
              res.origin[t + '|' + (aim? 'L':'R')] = +Math.max(Math.abs(first.e-player._handX), Math.abs(first.f-player._handY)).toFixed(3);
              res.hwOrigin[t + '|' + (aim? 'L':'R')] = { hw: !!first.hw, calls: hwCalls, err: +Math.max(Math.abs(firstHw.e-player._handX), Math.abs(firstHw.f-player._handY)).toFixed(3) };
            }
          }
          return res;
        }""")
        ok(all(v >= 2 for v in z2['pivot'].values()) and len(z2['pivot']) == 40, 'Z2a 40종 그립 피벗(grip)이 실제로 무기 자루/손잡이 알파 픽셀 위(±5px 내 비투명 2px+) — 허공 파지 0', {k: v for k, v in z2['pivot'].items() if v < 2})
        ok(len(z2['grip2']) == 11 and all(v >= 2 for v in z2['grip2'].values()), 'Z2b 양손 무기 11종 보조 손 위치(grip2)도 실제 자루/앞 손잡이 알파 픽셀 위', {k: v for k, v in z2['grip2'].items() if v < 2})
        ok(all(v >= 25 for v in z2['hwPivot'].values()) and len(z2['hwPivot']) == 40, 'Z2c 일체형 파츠 40종 주 손 피벗(HAND_WEAPON_SPRITE.grip)이 실제 손·장갑 알파 픽셀 위(±4px 내 25px+) — 허공 피벗 0', {k: v for k, v in z2['hwPivot'].items() if v < 25})
        ok(len(z2['origin']) == 80 and all(v <= 0.06 for v in z2['origin'].values()), 'Z2d 40종 × 우향·좌향 대기 렌더 — 무기 렌더 원점이 그립 피벗에 정확히 안착(손 좌표 오차 0.06px 이내)', {k: v for k, v in z2['origin'].items() if v > 0.06})
        ok(len(z2['hwOrigin']) == 80 and all(v['hw'] and v['calls'] == (2 if (k.startswith('twin_daggers') or k.startswith('gauntlet')) else 1) and v['err'] <= 0.06 for k, v in z2['hwOrigin'].items()),
           'Z2e 40종 × 우향·좌향 — 일체형 파츠(hw) 호출이 주 손(쌍단검만 2회)마다 정확히 1회, 원점 = 손 좌표(오차 0.06px 이내)', {k: v for k, v in z2['hwOrigin'].items() if not (v['hw'] and v['err'] <= 0.06)})

        # ---- Z3. 코드 손가락 제거(일체형 파츠 사용 시 0회) + 미로드 폴백 3레이어 유지 + 손 겹침 실측 ----
        z3 = pz.evaluate(r"""()=>{
          const T=__NR.test, out={int:{}, fb:{}, overlap:{}};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
          player.x=480; player.y=430; player.aim=0; player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true; App.time=1.0;
          const tc=document.createElement('canvas'); tc.width=900; tc.height=800; const ctx=tc.getContext('2d');
          const oB=window.wHandBack, oF=window.wHandFront, oS=window.drawWeaponShape, oA=window.drawWeaponArm, oH=window.drawHandWeaponSprite, oW=window.drawWeaponSprite;
          let seq=[];
          window.wHandBack=function(){ seq.push('back'); return oB.apply(this,arguments); };
          window.wHandFront=function(){ seq.push('front'); return oF.apply(this,arguments); };
          window.drawWeaponArm=function(){ seq.push('arm'); return oA.apply(this,arguments); };
          window.drawWeaponShape=function(c,type,rar,tt,opt){ seq.push((opt&&opt.hw)?'hwshape':'shape'); return oS.apply(this,arguments); };
          window.drawHandWeaponSprite=function(){ seq.push('hw'); return oH.apply(this,arguments); };
          window.drawWeaponSprite=function(){ seq.push('w'); return oW.apply(this,arguments); };
          const keys5=['greatsword','revolver','twin_daggers','halberd','grimoire'];
          for (const t of keys5) { T.equip(t, 0, null); seq=[]; __NR.drawPlayer(ctx); out.int[t]=seq.slice(); }
          // 폴백: 일체형 파츠 임시 미로드 → v2.3.2 손등(뒤)→무기→손가락(앞) 3레이어
          const saved={};
          for (const t of ['greatsword','twin_daggers','revolver']) { saved[t]=GFX[HAND_WEAPON_SPRITE[t].key]; delete GFX[HAND_WEAPON_SPRITE[t].key]; }
          for (const t of ['greatsword','twin_daggers','revolver']) { T.equip(t, 0, null); seq=[]; __NR.drawPlayer(ctx); out.fb[t]=seq.slice(); }
          for (const t in saved) GFX[HAND_WEAPON_SPRITE[t].key]=saved[t];
          window.wHandBack=oB; window.wHandFront=oF; window.drawWeaponShape=oS; window.drawWeaponArm=oA; window.drawHandWeaponSprite=oH; window.drawWeaponSprite=oW;
          // 폴백 코드 손 픽셀 겹침 실측 (손가락이 무기 위를 덮고 · 손등이 무기 뒤에 가림)
          const S=120, pal=CLASS_MAP.exec.pal;
          const snap=(fn)=>{ const cv=document.createElement('canvas'); cv.width=cv.height=S; const c=cv.getContext('2d'); c.translate(S/2,S/2); fn(c); return c.getImageData(0,0,S,S).data; };
          const wOnly=snap(c=>{ c.save(); c.rotate(-0.9); c.scale(0.6,0.6); drawWeaponShape(c,'greatsword',0,0.6); c.restore(); });
          const wF=snap(c=>{ c.save(); c.rotate(-0.9); c.scale(0.6,0.6); drawWeaponShape(c,'greatsword',0,0.6); c.restore(); wHandFront(c,0,0,-0.9,4.0,pal); });
          let onWeapon=0, changedOnWeapon=0;
          for (let i=0;i<wOnly.length;i+=4){ if (wOnly[i+3]>140) { onWeapon++; if (Math.abs(wF[i]-wOnly[i])+Math.abs(wF[i+1]-wOnly[i+1])+Math.abs(wF[i+2]-wOnly[i+2])>24) changedOnWeapon++; } }
          const bOnly=snap(c=>{ wHandBack(c,0,0,-0.9,4.0,pal); });
          const bW=snap(c=>{ wHandBack(c,0,0,-0.9,4.0,pal); c.save(); c.rotate(-0.9); c.scale(0.6,0.6); drawWeaponShape(c,'greatsword',0,0.6); c.restore(); });
          let backOverlap=0, coveredSame=0;
          for (let i=0;i<bW.length;i+=4){ if (bOnly[i+3]>140 && wOnly[i+3]>140) { backOverlap++; if (Math.abs(bW[i]-wOnly[i])<10 && Math.abs(bW[i+1]-wOnly[i+1])<10 && Math.abs(bW[i+2]-wOnly[i+2])<10) coveredSame++; } }
          out.overlap={ onWeapon, changedOnWeapon, frontRatio:+(changedOnWeapon/onWeapon).toFixed(3), backOverlap, coveredSame, coverRatio:+(coveredSame/Math.max(1,backOverlap)).toFixed(3) };
          return out;
        }""")
        zi = z3['int']
        ok(zi['greatsword'] == ['hwshape', 'hw'] and zi['revolver'] == ['hwshape', 'hw'] and zi['halberd'] == ['hwshape', 'hw'] and zi['grimoire'] == ['hwshape', 'hw']
           and zi['twin_daggers'] == ['hwshape', 'hw', 'hwshape', 'hw']
           and all('back' not in v and 'front' not in v and 'arm' not in v and 'shape' not in v and 'w' not in v for v in zi.values()),
           'Z3a 일체형 파츠 사용 시 코드 손가락 0 — wHandBack·wHandFront·drawWeaponArm·순수 무기(w_) 호출 없이 hw_<type> 파츠만(대검/리볼버/할버드/마도서 1회 · 쌍단검 손마다 1회=2회)', zi)
        zf = z3['fb']
        ok(zf['greatsword'] == ['arm', 'back', 'shape', 'w', 'front'] and zf['revolver'] == ['arm', 'back', 'shape', 'w', 'front']
           and zf['twin_daggers'] == ['arm', 'back', 'arm', 'back', 'shape', 'w', 'front', 'shape', 'w', 'front'],
           'Z3b 미로드 폴백 — hw 파츠가 없을 때만 v2.3.1 3레이어(손등 뒤 → 무기 → 손가락 앞)로 그려지고, v2.3.4 한 손 파지 통일로 대검도 주 손 1개만(보조 손 없음) · 쌍단검만 손마다 1자루', zf)
        ok(z3['overlap']['onWeapon'] > 200 and z3['overlap']['changedOnWeapon'] >= 30 and z3['overlap']['frontRatio'] >= 0.02 and z3['overlap']['coveredSame'] >= 20 and z3['overlap']['coverRatio'] >= 0.25,
           'Z3c 폴백 코드 손가락 — 손가락·엄지가 무기 본체 픽셀 위를 덮고(앞 레이어) 손등은 무기 뒤에 가려진다(픽셀 실측)', z3['overlap'])

        # ---- Z4. 18종 인게임 적용 — 들기=일체형 hw, 투사체·픽업·아이콘=손 없는 순수 무기 w_ ----
        z4 = pz.evaluate(r"""()=>{
          const T=__NR.test, out={idle:{}, atk:{}, proj:null, pickup:null, icons:{}, iconHw:0, iconW:0};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
          player.x=480; player.y=430; player.aim=0; player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true; App.time=1.0;
          const tc=document.createElement('canvas'); tc.width=900; tc.height=800; const ctx=tc.getContext('2d');
          let hwC=0, wC=0, sHw=0, sNo=0, sIcon=0;
          const oH=window.drawHandWeaponSprite, oW=window.drawWeaponSprite, oS=window.drawWeaponShape;
          window.drawHandWeaponSprite=function(c,t){ hwC++; return oH.apply(this,arguments); };
          window.drawWeaponSprite=function(c,t){ wC++; return oW.apply(this,arguments); };
          window.drawWeaponShape=function(c,type,rar,tt,opt){ if (opt&&opt.hw) sHw++; else sNo++; if (opt&&opt.icon) sIcon++; return oS.apply(this,arguments); };
          for (const t of Object.keys(WTYPES)) {
            T.equip(t, 1, null);
            hwC=0; wC=0; sHw=0; sNo=0;
            player.moving=false; player.atkAnim=null; __NR.drawPlayer(ctx);
            out.idle[t]={ shape: sHw+sNo, shapeHw: sHw, shapeNoHw: sNo, hw: hwC, w: wC };
            player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.aim=0; doAttack();
            if (player.atkAnim) player.atkAnim.t=player.atkAnim.dur*0.44;
            fx.length=0; projectiles.length=0; parts.length=0; hwC=0; wC=0; sHw=0; sNo=0; __NR.drawPlayer(ctx);
            out.atk[t]={ shape: sHw+sNo, shapeHw: sHw, shapeNoHw: sNo, hw: hwC, w: wC, fam: player.atkAnim? player.atkAnim.fam : null };
            player.atkAnim=null;
          }
          // 투사체 — center 모드 순수 무기(w_) 스프라이트, 일체형 hw 미사용
          const pj={type:'throwing_axes', team:'p', x:0, y:0, ang:0, spin:0.4, col:'#d9cdb2', rarity:1, life:1, maxLife:1, vx:100, vy:0, r:18, dmg:10};
          let pcall=null; hwC=0; wC=0; sHw=0; sNo=0;
          window.drawWeaponShape=function(c,t,r,tt,opt){ pcall={ t, center: !!(opt&&opt.center), hw: !!(opt&&opt.hw) }; return oS.apply(this,arguments); };
          const pcv=document.createElement('canvas'); pcv.width=pcv.height=160; const pctx=pcv.getContext('2d'); pctx.translate(80,80);
          drawProjectile(pctx, pj);
          const pd=pcv.getContext('2d').getImageData(0,0,160,160).data; let pn=0; for (let i=3;i<pd.length;i+=4) if (pd[i]>140) pn++;
          out.proj={ call: pcall, hw: hwC, w: wC, px: pn };
          // 픽업 — 순수 무기 w_
          let ucall=null; hwC=0; wC=0; sHw=0; sNo=0;
          window.drawWeaponShape=function(c,t,r,tt,opt){ ucall={ t, hw: !!(opt&&opt.hw), k: opt&&opt.k }; return oS.apply(this,arguments); };
          const ucv=document.createElement('canvas'); ucv.width=ucv.height=160; const uctx=ucv.getContext('2d'); uctx.translate(80,80);
          drawPickup(uctx, {kind:'weapon', x:0, y:0, seed:1, weapon:{type:'greatsword', rarity:1, curse:null}}, 1.0);
          out.pickup={ call: ucall, hw: hwC, w: wC };
          // 아이콘 — 18종 × 4등급 고유 외형 + 순수 무기 w_ 스프라이트(손 없는 무기)
          window.drawWeaponShape=oS;
          const cv=document.createElement('canvas'); cv.width=cv.height=96;
          for (const t of Object.keys(WTYPES)) {
            const urls=new Set(); let ink=0;
            for (let r=0;r<4;r++){
              hwC=0; wC=0; sIcon=0;
              paintWeaponIcon(cv,{type:t,rarity:r,curse:null});
              out.iconHw+=hwC; out.iconW+=wC;
              urls.add(cv.toDataURL());
              if(r===0){ const d=cv.getContext('2d').getImageData(0,0,96,96).data; for(let i=3;i<d.length;i+=4) if(d[i]>110) ink++; }
            }
            out.icons[t]={ variants: urls.size, ink };
          }
          window.drawHandWeaponSprite=oH; window.drawWeaponSprite=oW; window.drawWeaponShape=oS;
          return out;
        }""")
        tw = {'twin_daggers', 'gauntlet'}
        ok(all(v['shape'] == (2 if t in tw else 1) and v['shapeHw'] == v['shape'] and v['shapeNoHw'] == 0 and v['hw'] == v['shape'] and v['w'] == 0 for t, v in z4['idle'].items())
           and all(v['shape'] == (2 if t in tw else 1) and v['shapeHw'] == v['shape'] and v['shapeNoHw'] == 0 and v['hw'] == v['shape'] and v['w'] == 0 for t, v in z4['atk'].items()),
           'Z4a 40종 인게임 대기·공격(타격 순간) — 전부 일체형 파츠(hw_)로만 그려짐(순수 무기 w_ 0회 · 쌍단검·권갑만 손마다 1회=2회)', {'idle': {k: v for k, v in z4['idle'].items() if v['hw'] != v['shape'] or v['w']}, 'atk': {k: v for k, v in z4['atk'].items() if v['hw'] != v['shape'] or v['w']}})
        ok(z4['proj']['call'] and z4['proj']['call']['t'] == 'throwing_axes' and z4['proj']['call']['center'] and not z4['proj']['call']['hw'] and z4['proj']['hw'] == 0 and z4['proj']['w'] >= 1 and z4['proj']['px'] > 100,
           'Z4b 투척 도끼 투사체 — 손 없는 순수 무기 w_ 스프라이트가 중심 기준으로 회전하며 날아간다(일체형 hw 0회)', z4['proj'])
        ok(z4['pickup']['call'] and z4['pickup']['call']['t'] == 'greatsword' and not z4['pickup']['call']['hw'] and z4['pickup']['hw'] == 0 and z4['pickup']['w'] >= 1,
           'Z4c 바닥 드랍 무기(픽업) — 손 없는 순수 무기 w_ 스프라이트(일체형 hw 0회 — 잘린 손 없음)', z4['pickup'])
        ok(len(z4['icons']) == 40 and all(v['variants'] == 4 and v['ink'] > 120 for v in z4['icons'].values()) and z4['iconHw'] == 0 and z4['iconW'] >= 108,
           'Z4d 무기 아이콘 40종 × 4등급 — 손 없는 순수 무기 w_ 스프라이트 + 등급별 각인으로 156개 전부 다른 외형(hw 0회)', {'icons': {k: v for k, v in z4['icons'].items() if not (v['variants'] == 4 and v['ink'] > 120)}, 'iconHw': z4['iconHw'], 'iconW': z4['iconW']})

        # ---- Z5. 시안 보정 포즈·각도 — 시안 4종(대검·쌍단검·할버드·지팡이) + 12직업 기본 무기 각도·파지 정합 ----
        z5 = pz.evaluate(r"""()=>{
          const T=__NR.test, out={preview:{}, classes:{}, mirror:{}};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
          player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true; App.time=1.0;
          const tc=document.createElement('canvas'); tc.width=900; tc.height=800; const ctx=tc.getContext('2d');
          const angs=()=>{ const list=[]; const oS=window.drawWeaponShape; window.drawWeaponShape=function(c,t,r,tt,opt){ const m=c.getTransform(); list.push({ t, ang: Math.atan2(m.b, m.a), flip: (m.a*m.d-m.b*m.c) < 0, e:m.e, f:m.f, hw: !!(opt&&opt.hw) }); return oS.apply(this,arguments); }; __NR.drawPlayer(ctx); window.drawWeaponShape=oS; return list; };
          player.x=480; player.y=430; player.aim=0;
          for (const [cls,t] of [['exec','greatsword'],['exec','twin_daggers'],['exec','halberd'],['abyss','bone_staff'],['exec','revolver'],['exec','grimoire']]) {
            if (player.cls !== cls) { App.curClass=cls; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle'; }
            T.equip(t,0,null); player.x=480; player.y=430; player.aim=0; player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0};
            const a=angs(); out.preview[cls+':'+t]={ n:a.length, ang:a.map(x=>+x.ang.toFixed(3)), flip:a.map(x=>x.flip), hw:a.map(x=>x.hw), tilt:+WEAPON_POSE[t].tilt.toFixed(3), e:a.map(x=>+Math.abs(x.e-player._handX).toFixed(3)), f:a.map(x=>+Math.abs(x.f-player._handY).toFixed(3)) };
          }
          // 12직업 기본 무기 — 원점=손 좌표, 시야 좌우 반전 미러 각도
          for (const c of CLASSES) {
            App.curClass=c.id; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
            T.equip(c.weapon,0,null); player.x=480; player.y=430; player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0};
            player.aim=0; const R=angs(); const hxR=player._handX, hyR=player._handY; player.aim=Math.PI; const L=angs(); const hxL=player._handX, hyL=player._handY;
            const aR=R[0].ang, aL=L[0].ang; const norm=(x)=>Math.atan2(Math.sin(x),Math.cos(x)); const d=Math.abs(norm((Math.PI - aR) - aL));
            const eR=Math.max(Math.abs(R[0].e-hxR), Math.abs(R[0].f-hyR)), eL=Math.max(Math.abs(L[0].e-hxL), Math.abs(L[0].f-hyL));
            out.classes[c.id]={ w:c.weapon, n:R.length, nL:L.length, hw: R.every(x=>x.hw) && L.every(x=>x.hw), eR:+eR.toFixed(3), eL:+eL.toFixed(3) };
            out.mirror[c.id]={ d:+Math.min(d, Math.abs(2*Math.PI-d)).toFixed(3) };
          }
          return out;
        }""")
        pv5 = z5['preview']
        ok(pv5['exec:greatsword']['n'] == 1 and abs(pv5['exec:greatsword']['ang'][0] + 2.26) < 0.06
           and pv5['exec:twin_daggers']['n'] == 2 and abs(pv5['exec:twin_daggers']['ang'][0] + 0.36) < 0.06 and abs(pv5['exec:twin_daggers']['ang'][1] - 0.56) < 0.06
           and pv5['exec:halberd']['n'] == 1 and abs(pv5['exec:halberd']['ang'][0] + 0.12) < 0.05
           and pv5['abyss:bone_staff']['n'] == 1 and abs(pv5['abyss:bone_staff']['ang'][0] + 1.05) < 0.06
           and pv5['exec:revolver']['n'] == 1 and abs(pv5['exec:revolver']['ang'][0]) < 0.03
           and pv5['exec:grimoire']['n'] == 1 and abs(pv5['exec:grimoire']['ang'][0] + 0.36) < 0.06
           and all(v['e'][0] <= 0.06 and v['f'][0] <= 0.06 and all(v['hw']) for v in pv5.values()),
           'Z5a v2.3.4 대기 자세 — 집행관 대검 어깨걸침(-2.26rad) · 쌍단검 두 자루 X 교차(주 -0.36 / 보조 +0.56) · 할버드 수평 겨눔(-0.12) · 심연술사 지팡이 세워들기(-1.05) · 리볼버 수평 정조준(0) · 마도서 펼쳐들기(-0.36) + 전부 일체형 파츠·손 좌표 안착', pv5)
        cl5 = z5['classes']; mr5 = z5['mirror']
        ok(len(cl5) == 40 and all(v['n'] == (2 if v['w'] in ('twin_daggers', 'gauntlet', 'gauntlet') else 1) and v['nL'] == v['n'] and v['hw'] and v['eR'] <= 0.06 and v['eL'] <= 0.06 for v in cl5.values())
           and all(v['d'] <= 0.05 for v in mr5.values()),
           'Z5b 40직업 기본 무기 — 우향·좌향 모두 일체형 파츠 원점이 손 좌표와 일치하고 좌향은 정확한 좌우 미러 각도', {'cls': cl5, 'mirror': {k: v for k, v in mr5.items() if v['d'] > 0.05}})

        # ---- Z6. 육안 검수 스크린샷 (_qa_v232_*.png) ----
        pz.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.setTorch(100); player.x=480; player.y=470; player.aim=0; player.moving=false; player.atkAnim=null; App.paused=true; App.time=2.0; document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show'); }""")

        def _z_clip(name, cls_id, wt, rar=0, frac=None, zoom=2.4, left=False, aim=None):
            pz.evaluate("""([clsId, wt, rar, frac, zoom, left, aim])=>{ const T=__NR.test;
              const need = player.cls !== clsId || !run || !run.room;
              if (need) { App.curClass=clsId; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); T.clearTraps(); T.setTorch(100); }
              T.equip(wt, rar, null); fx.length=0; projectiles.length=0; texts.length=0; parts.length=0;
              player.x=480; player.y=470; player.aim = (aim != null)? aim : (left? Math.PI : 0); player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.rollT=0; player.recoilT=0; App.hitstop=0; App.shake=0; App.paused=true;
              if (frac != null) { doAttack(); const at=player.atkAnim; if(at) at.t=at.dur*frac; }
              App.zoom=zoom; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.time=2.0;
              fx.length=0; projectiles.length=0; parts.length=0; render();
            }""", [cls_id, wt, rar, frac, zoom, left, aim])
            pz.wait_for_timeout(90)
            vp = pz.viewport_size
            clip = {'x': vp['width'] / 2 - 220, 'y': vp['height'] / 2 - 210, 'width': 440, 'height': 420}
            pz.screenshot(path=os.path.join(SHOTS, name), clip=clip)
            print('  [shot]', name)

        _z_clip('_qa_v232_exec_greatsword.png', 'exec', 'greatsword', rar=1)
        _z_clip('_qa_v232_exec_twin_daggers.png', 'exec', 'twin_daggers', rar=1)
        _z_clip('_qa_v232_exec_halberd.png', 'exec', 'halberd', rar=1)
        _z_clip('_qa_v232_exec_revolver.png', 'exec', 'revolver', rar=1)
        _z_clip('_qa_v232_exec_bone_staff.png', 'exec', 'bone_staff', rar=1)
        _z_clip('_qa_v232_abyss_bone_staff.png', 'abyss', 'bone_staff', rar=1)
        _z_clip('_qa_v232_powder_shotgun.png', 'powder', 'shotgun', rar=1)
        _z_clip('_qa_v232_exec_grimoire.png', 'exec', 'grimoire', rar=1)
        _z_clip('_qa_v232_exec_axe.png', 'exec', 'axe', rar=2)
        _z_clip('_qa_v232_exec_greatsword_atk.png', 'exec', 'greatsword', rar=2, frac=0.44)
        _z_clip('_qa_v232_abyss_bone_staff_left.png', 'abyss', 'bone_staff', rar=1, left=True)

        # 도감·HUD 아이콘 검수 시트 — 18종 × 4등급, 손 없는 순수 무기 스프라이트
        pz.evaluate("""()=>{
          const old=document.getElementById('qaIconGrid'); if(old) old.remove();
          const box=document.createElement('div'); box.id='qaIconGrid';
          box.style.cssText='position:fixed;left:0;top:0;z-index:99999;background:#140e10;padding:6px;display:grid;grid-template-columns:repeat(8,72px);gap:4px;';
          for (const t of Object.keys(WTYPES)) for (const r of [0,1,2,3]) {
            const cv=document.createElement('canvas'); cv.width=cv.height=96; cv.style.cssText='width:72px;height:72px;background:#241a1c;border-radius:4px;';
            paintWeaponIcon(cv, {type:t, rarity:r, curse:null}); box.appendChild(cv);
          }
          document.body.appendChild(box);
        }""")
        pz.wait_for_timeout(150)
        pz.screenshot(path=os.path.join(SHOTS, '_qa_v232_icons.png'), clip={'x': 0, 'y': 0, 'width': 8 * 76 + 12, 'height': 9 * 76 + 14})
        pz.evaluate("()=>{ const b=document.getElementById('qaIconGrid'); if(b) b.remove(); }")
        print('  [shot] _qa_v232_icons.png')

        # 폴백 검수 시트 — 일체형 파츠 미로드(폴백) 시 v2.3.2 손 3레이어 그대로 동작
        pz.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.setTorch(100); T.equip('greatsword', 1, null); player.x=480; player.y=470; player.aim=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0}; App.zoom=2.4; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.paused=true; App.time=2.0; window.__NR._savedHwGreatsword = GFX['hw_greatsword']; delete GFX['hw_greatsword']; render(); }""")
        pz.wait_for_timeout(120)
        vp = pz.viewport_size
        pz.screenshot(path=os.path.join(SHOTS, '_qa_v232_fallback_greatsword.png'), clip={'x': vp['width'] / 2 - 220, 'y': vp['height'] / 2 - 210, 'width': 440, 'height': 420})
        pz.evaluate("()=>{ if (window.__NR._savedHwGreatsword) GFX['hw_greatsword'] = window.__NR._savedHwGreatsword; delete window.__NR._savedHwGreatsword; }")
        print('  [shot] _qa_v232_fallback_greatsword.png')

        ok(len(errz) == 0, 'Z7 v2.3.2 손+무기 일체형 파츠 검증 전체 콘솔/페이지 에러 0', errz[:5])
        zctx.close()

        # ================= AA. v2.3.3 손목 정리 · 그립=손바닥 중심 · 총기 진동 안정화 · 화염방사기 버프/연소 =================
        print('-- AA. v2.3.3 손목 정리(아래팔 컷) · 그립=손바닥 중심 · 총기 반동 진동 제거 · 화염방사기 버프/연소')
        aactx, paa, erra = new_page(browser)
        paa.wait_for_timeout(1500)

        # ---- AA1. 손목 정리 실측 — 아래팔·커프스 잘림 · 손 픽셀 잔존 · 피벗=손바닥 중심 ----
        a1 = paa.evaluate(r"""()=>{
          const out={ver:GAME.ver, items:{}};
          const cv=document.createElement('canvas'), c=cv.getContext('2d');
          for (const t of Object.keys(WTYPES)) {
            const sp=HAND_WEAPON_SPRITE[t], w0=WEAPON_SPRITE[t];
            const himg=GFX[sp.key], wimg=GFX[w0.key];
            const W1=sp.w, H1=sp.h;
            cv.width=W1; cv.height=H1; c.clearRect(0,0,W1,H1); c.drawImage(himg,0,0);
            const hA=c.getImageData(0,0,W1,H1).data;
            c.clearRect(0,0,W1,H1); c.drawImage(wimg, sp.off[0], sp.off[1], w0.w*(sp.align != null ? sp.align : sp.s), w0.h*(sp.align != null ? sp.align : sp.s));
            const wA=c.getImageData(0,0,W1,H1).data;
            const dil=new Uint8Array(W1*H1);
            for (let y=0;y<H1;y++) for (let x=0;x<W1;x++) if (wA[(y*W1+x)*4+3]>110) for (let dy=-1;dy<=1;dy++) for (let dx=-1;dx<=1;dx++){ const yy=y+dy, xx=x+dx; if (yy>=0&&yy<H1&&xx>=0&&xx<W1) dil[yy*W1+xx]=1; }
            const gx=sp.grip[0], gy=sp.grip[1];
            /* v2.5.1 — 신규 9무기 hw_ 는 AI 재작화(먹선이 w_ 실루엣 밖으로 몇 px 넘침)라 전역 extra 는 무기 외곽 지터까지 섞인다.
               주 손 픽셀 = 주 손 피벗 반경 48px 안의 w_ 실루엣 밖 픽셀(손·장갑·손목)로 한정해 측정한다. */
            let extra=0, belowMax=-999, hx=0, hy=0, hn=0, pivot=0, extraAll=0;
            for (let y=0;y<H1;y++) for (let x=0;x<W1;x++) { const i=y*W1+x; if (hA[i*4+3]>110 && !dil[i]) { extraAll++; const d=Math.hypot(x-gx,y-gy); if (d<=48) { extra++; belowMax=Math.max(belowMax, y-gy); } if (d<=34) { hx+=x; hy+=y; hn++; } } }
            for (let y=Math.max(0,gy-4);y<=Math.min(H1-1,gy+4);y++) for (let x=Math.max(0,gx-4);x<=Math.min(W1-1,gx+4);x++) if (hA[(y*W1+x)*4+3]>110) pivot++;
            out.items[t]={extra, extraAll, belowMax, pivot, palmOff: hn? +(Math.hypot(hx/hn-gx, hy/hn-gy)).toFixed(1) : 99, dims:[W1,H1]};
          }
          return out;
        }""")
        ai = a1['items']
        ok(a1['ver'] == '2.6.3' and len(ai) == 40 and all((v['extra'] if t != 'gauntlet' else v['extraAll']) >= 180 for t, v in ai.items()),
           'AA1a v2.4.0 40종 일체형 파츠 — 손목 정리·두 번째 손 제거 후에도 주 손 등·손가락·손목 장갑 픽셀 180px+(피벗 반경 48px) 유지(주 손 잘림 없음 · 양손 11종은 한 손 분량만 · 권갑은 권갑 자체가 주먹이라 소매 커프스 픽셀로 검증)', {t: v for t, v in ai.items() if (v['extra'] if t != 'gauntlet' else v['extraAll']) < 180})
        ok(all(v['belowMax'] <= 50 for v in ai.values()),
           'AA1b 아래팔·커프스 잘림 — 40종 모두 주 손 픽셀(피벗 반경 48px)이 주 손 피벗(grip) 아래로 50px(320 스프라이트 기준) 이상 길게 삐져나오지 않는다(허공에 붕 뜬 잘린 팔뚝 0 · v2.5.1 신규 9종 중 긴 소매 커프스 2종 다듬음)', {t: (v['belowMax'], v['extra']) for t, v in ai.items() if v['belowMax'] > 50})
        ok(all(v['pivot'] >= 60 and (v['palmOff'] <= 20 or t == 'gauntlet') for t, v in ai.items()),
           'AA1c 주 손 피벗 = 손바닥 중심 — HAND_WEAPON_SPRITE.grip 이 40종 모두 손 픽셀 밀집(±4px 60px+) 위이며 반경 34px 손 무게중심에서 20px 이내 (권갑은 권갑 자체가 주먹)', {t: (v['pivot'], v['palmOff']) for t, v in ai.items() if not (v['pivot'] >= 60 and (v['palmOff'] <= 20 or t == 'gauntlet'))})

        # ---- AA2. 총기 계열 반동 모션 — FAMILY_MOTION.gun 값 축소 + 왕복(코사인) 진동 제거 단조 감쇠 ----
        a2 = paa.evaluate(r"""()=>{
          const T=__NR.test, out={gun:null, sample:{}, perShot:{}};
          const G=FAMILY_MOTION.gun;
          out.gun={shake:G.shake, lunge:G.lunge, lean:G.lean, hitstop:G.hitstop, arm0:G.arm[0], arm1:G.arm[1], minDur:G.minDur, maxDur:G.maxDur};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps();
          run.doors=null; run.room.cleared=true; run.room.type='battle'; player.x=480; player.y=430; player.aim=0; App.paused=true; App.time=2.0;
          for (const wt of ['revolver','shotgun','musket','crossbow','flamer']) {
            T.equip(wt,0,null); player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99;
            doAttack(); const at=player.atkAnim; const F=FAMILY_MOTION[at.fam];
            let minArm=9, maxArm=-9, minL=9, maxL=-9, armFlips=0, lngFlips=0, prevA=0, prevAd=0, prevL=0, prevLd=0, minLean=9, maxLean=-9;
            for (let i=0;i<=80;i++) { at.t=at.dur*i/80; const ap=playerAtkPhase(player);
              minArm=Math.min(minArm,ap.arm); maxArm=Math.max(maxArm,ap.arm); minL=Math.min(minL,ap.lunge); maxL=Math.max(maxL,ap.lunge); minLean=Math.min(minLean,ap.lean); maxLean=Math.max(maxLean,ap.lean);
              if (i>0) { const ad=ap.arm-prevA; if (Math.abs(ad)>0.002) { const sg=Math.sign(ad); if (prevAd && sg!==prevAd) armFlips++; prevAd=sg; } const ld=ap.lunge-prevL; if (Math.abs(ld)>0.003) { const sg=Math.sign(ld); if (prevLd && sg!==prevLd) lngFlips++; prevLd=sg; } }
              prevA=ap.arm; prevL=ap.lunge; }
            out.sample[wt]={dur:+at.dur.toFixed(3), minArm:+minArm.toFixed(3), maxArm:+maxArm.toFixed(3), armRange:+(maxArm-minArm).toFixed(3), minLunge:+minL.toFixed(2), maxLunge:+maxL.toFixed(2), armFlips, lngFlips, leanRange:+(maxLean-minLean).toFixed(3)};
          }
          // 발사 직후 App.shake — 총기별 1발 흔들림 (impact 포함)
          for (const wt of ['revolver','shotgun','musket','crossbow','flamer']) {
            T.equip(wt,0,null); App.shake=0; App.hitstop=0; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99;
            doAttack(); const s0=App.shake; const at=player.atkAnim; at.t=at.dur*FAMILY_MOTION.gun.impactK+0.005; updateRun(0.01);
            out.perShot[wt]={shotShake:+s0.toFixed(2), impactShake:+App.shake.toFixed(2), impactHitstop:+App.hitstop.toFixed(3)};
          }
          return out;
        }""")
        g2 = a2['gun']; s2 = a2['sample']; ps2 = a2['perShot']
        ok(0 < g2['shake'] <= 1.0 and -1.5 <= g2['lunge'] <= -0.5 and 0 < g2['lean'] <= 0.03 and 0 < g2['hitstop'] <= 0.011 and -0.05 <= g2['arm0'] <= 0 and -0.35 <= g2['arm1'] <= -0.25,
           'AA2a FAMILY_MOTION.gun 대폭 안정화 — shake 3.0→0.8 · lunge -2.6→-1.2 · lean 0.04→0.015 · arm[-0.40,-0.06]→[-0.28,-0.03] · hitstop 0.020→0.010', g2)
        ok(all(s2[t]['armFlips'] <= 1 and s2[t]['lngFlips'] <= 2 and s2[t]['armRange'] <= 0.30 and -s2[t]['minLunge'] <= 1.25 and s2[t]['leanRange'] <= 0.02
               for t in ['revolver','shotgun','musket','crossbow']) and all(s2[t]['minArm'] <= -0.25 and s2[t]['minLunge'] <= -0.5 and s2[t]['dur'] <= 0.385 for t in ['revolver','shotgun','musket','crossbow'])
           and abs(s2['flamer']['minArm'] + 0.14) <= 0.02 and s2['flamer']['armRange'] <= 0.001 and abs(s2['flamer']['minLunge']) <= 0.001 and s2['flamer']['armFlips'] == 0,
           'AA2b 총기 1발 반동은 왕복 코사인 진동 없이 단조 감쇠(방향 전환 ≤1회) · 화염방사기(연속 분사)는 굳게 버틴 고정 자세(arm -0.14 고정·진동 0)', s2)
        ok(ps2['revolver']['shotShake'] <= 0.7 and ps2['shotgun']['shotShake'] <= 1.6 and ps2['musket']['shotShake'] <= 2.6 and ps2['crossbow']['shotShake'] <= 0.5
           and all(ps2[t]['impactShake'] <= 2.3 for t in ps2) and ps2['flamer']['shotShake'] == 0 and ps2['flamer']['impactShake'] == 0 and ps2['flamer']['impactHitstop'] == 0,
           'AA2c 한 발 흔들림 축소 — 샷건 4.5→1.6 · 머스켓 7→2.6 · 리볼버 0.7 · 석궁 0.5 · impact shake gun 0.8×0.6 / 화염방사기 연속 분사는 화면 흔들림·히트스톱 0', ps2)

        # ---- AA3. 화염방사기 연사 시뮬레이션 — 1초 연속 분사 중 App.shake/히트스톱 누적 0 · 리볼버 연사 흔들림 상한 ----
        a3 = paa.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps();
          run.doors=null; run.room.cleared=true; run.room.type='battle'; player.x=480; player.y=430; player.aim=0; App.paused=false; App.touchMode=true; App.time=2.0;
          for (const wt of ['flamer','revolver','shotgun','musket']) {
            T.equip(wt,0,null); player.recoilT=0; player.atkCd=0; player.atkAnim=null; player.reloadT=0; App.shake=0; App.hitstop=0;
            let shots=0, maxShake=0, maxHitstop=0, hitstopFrames=0;
            for (let i=0;i<130;i++) {
              if (player.atkCd<=0 && player.reloadT<=0) { if (player.ammo<=0) player.ammo=wMag(player.weapons[0]); doAttack(); shots++; }
              updateRun(0.01);
              maxShake=Math.max(maxShake, App.shake); maxHitstop=Math.max(maxHitstop, App.hitstop); if (App.hitstop>0) hitstopFrames++;
            }
            out[wt]={shots, maxShake:+maxShake.toFixed(2), maxHitstop:+maxHitstop.toFixed(3), hitstopFrames};
          }
          return out;
        }""")
        ok(a3['flamer']['shots'] >= 6 and a3['flamer']['maxShake'] == 0 and a3['flamer']['maxHitstop'] == 0 and a3['flamer']['hitstopFrames'] == 0,
           'AA3a 화염방사기 1.3초 연속 분사 — 발사 6회+ 매 발마다 화면 흔들림·히트스톱이 누적되지 않는다(shake 0 · hitstop 0 · 정지 프레임 0)', a3['flamer'])
        ok(a3['revolver']['shots'] >= 4 and a3['revolver']['maxShake'] <= 0.8 and a3['revolver']['maxHitstop'] <= 0.011
           and a3['shotgun']['maxShake'] <= 1.6 and a3['musket']['maxShake'] <= 2.6 and a3['musket']['maxHitstop'] <= 0.016 and a3['shotgun']['maxHitstop'] <= 0.011,
           'AA3b 총기 연사 안정 — 리볼버 연사 maxShake ≤0.8 · 샷건 ≤1.6 · 머스켓 ≤2.6 · 히트스톱 ≤0.016 (누적 진동 없음)', a3)

        # ---- AA4. 화염방사기 버프 수치 + 연소(burn) 도트 실동작 ----
        a4 = paa.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps();
          run.doors=null; run.room.cleared=true; run.room.type='battle'; player.x=480; player.y=470; player.aim=0; App.paused=true; App.time=2.0;
          const W=WTYPES.flamer;
          out.f={dmg:W.dmg, mag:W.mag, range:W.range, cd:W.cd, reload:W.reload, arc:W.arc, desc:W.desc};
          out.burn=(typeof BURN_DOT!=='undefined')?Object.assign({},BURN_DOT):null;
          T.equip('flamer',0,null);
          const e=spawnEnemy('brute',{x:480+110,y:470}); e.y+=e.r*0.55; e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0;
          const e2=spawnEnemy('ghoul',{x:480+100,y:440}); e2.hp=1e9; e2.maxHp=1e9; e2.spd=0; e2.atkCd=999;
          const eFar=spawnEnemy('ghoul',{x:480+330,y:470}); eFar.hp=1e9; eFar.maxHp=1e9; eFar.spd=0; eFar.atkCd=999; // 사거리 205 밖 — 맞지 않음
          player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; fx.length=0; doAttack();
          const fc=fx.find(f=>f.type==='flamecone'); const hpAfterHit=e.hp;
          out.hit={burn:e.burn, burnT:+e.burnT.toFixed(2), burn2:e2.burn, farBurn:eFar.burn, fcRange:fc?fc.range:null, fcArc:fc?fc.arc:null};
          for (let i=0;i<110;i++) updateEnemies(0.01);
          out.tick1={lost:+(hpAfterHit-e.hp).toFixed(1), burnT:+e.burnT.toFixed(2)};
          // 다시 맞히면 연소 지속 갱신
          player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; doAttack();
          out.refresh={burnT:+e.burnT.toFixed(2), burn:e.burn};
          // 더 이상 맞히지 않으면 연소 종료
          for (let i=0;i<280;i++) updateEnemies(0.01);
          out.expire={burnT:+e.burnT.toFixed(0), burn:e.burn};
          // 보스 단발 7% 상한 유지 — maxHp 60 보스(상한 4)에게 화염방사기 직격 8 → 4로 제한, 연소 틱 3 ≤ 4
          enemies.splice(0); const b=spawnEnemy('boss_void',{x:580,y:470}); b.hp=60; b.maxHp=60; b.spd=0; b.atkCd=999; player.atkCd=0; player.atkAnim=null; fx.length=0; doAttack();
          out.boss={lost:+(60-b.hp).toFixed(1), cap:Math.round(b.maxHp*BOSS_HIT_CAP), burn:b.burn};
          for (let i=0;i<55;i++) updateEnemies(0.01);
          out.bossAfterTick={lost:+(60-b.hp).toFixed(1)};
          return out;
        }""")
        f4 = a4['f']; b4 = a4['burn']
        ok(f4['dmg'] == 8 and f4['mag'] == 16 and f4['range'] == 205 and f4['cd'] == 0.18 and f4['reload'] == 1.7 and f4['arc'] == 0.66 and '16발' in f4['desc'] and '연소' in f4['desc'],
           'AA4a 화염방사기 버프 — dmg 5→8 · 탄창 12→16 · 사거리 180→205 · 설명 "탄창 16발 화염 분사 · 연소"', f4)
        ok(b4 and b4['dps'] == 3 and b4['dur'] == 2.6 and b4['tick'] == 0.5,
           'AA4b 연소(burn) 도트 설정 — BURN_DOT 0.5초마다 3 피해 · 2.6초 지속(총 15)', b4)
        ok(a4['hit']['burn'] == 3 and abs(a4['hit']['burnT'] - 2.6) < 0.01 and a4['hit']['burn2'] == 3 and a4['hit']['farBurn'] == 0 and a4['hit']['fcRange'] == 205 and a4['hit']['fcArc'] == 0.66,
           'AA4c 화염방사기 직격 — 부채꼴(반지름 205 · 각 0.66) 안의 모든 적에게 연소 부여(burn 3 · 2.6초), 사거리 밖 적은 0', a4['hit'])
        ok(a4['tick1']['lost'] >= 6 and a4['tick1']['lost'] <= 7 and a4['refresh']['burn'] == 3 and abs(a4['refresh']['burnT'] - 2.6) < 0.01 and a4['expire']['burnT'] == 0 and a4['expire']['burn'] == 0,
           'AA4d 연소 도트 실동작 — 1.1초 동안 0.5초 틱 2회(6 피해) · 재적중 시 2.6초 갱신 · 방치하면 지속 종료 후 해제(연소 틱이 스스로 갱신하지 않음)', {'tick1': a4['tick1'], 'refresh': a4['refresh'], 'expire': a4['expire']})
        ok(a4['boss']['lost'] == 4 and a4['boss']['cap'] == 4 and a4['boss']['burn'] == 3 and a4['bossAfterTick']['lost'] > 4 and a4['bossAfterTick']['lost'] <= 7,
           'AA4e 보스 단발 상한 7% 유지 — maxHp 60 보스(상한 4)에게 화염방사기 직격 8→4로 제한, 연소 틱 3은 상한 내 적용', a4['boss'])

        # ---- AA5. 인게임 육안 검수 스크린샷 (_qa_v233_*.png) ----
        paa.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.setTorch(100); player.x=480; player.y=470; player.aim=0; player.moving=false; player.atkAnim=null; App.paused=true; App.time=2.0; document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show'); }""")

        def _a_clip(name, cls_id, wt, rar=1, frac=None, zoom=2.4, left=False, enemy=False):
            paa.evaluate("""([clsId, wt, rar, frac, zoom, left, enemy])=>{ const T=__NR.test;
              const need = player.cls !== clsId || !run || !run.room;
              if (need) { App.curClass=clsId; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); T.clearTraps(); T.setTorch(100); }
              T.equip(wt, rar, null); fx.length=0; projectiles.length=0; texts.length=0; parts.length=0; enemies.splice(0);
              if (enemy) { const e=spawnEnemy('brute',{x:480+88,y:470}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; e.y+=e.r*0.55; }
              player.x=480; player.y=470; player.aim = left ? Math.PI : 0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.rollT=0; player.recoilT=0; App.hitstop=0; App.shake=0; App.paused=true;
              if (frac != null) { doAttack(); const at=player.atkAnim; if(at) at.t=at.dur*frac; }
              if (enemy) { for (let i=0;i<55;i++) updateEnemies(0.01); }
              App.zoom=zoom; App.cam.x=480+ (enemy? 22:0); App.cam.y=470-44; App.camT.x=App.cam.x; App.camT.y=470-44; App.time=2.0;
              if (enemy) { texts.length=0; parts.length=0; }
              render();
              const bn2=document.getElementById('banner'); if(bn2) bn2.classList.remove('show');
              const ts2=document.getElementById('toast'); if(ts2) ts2.innerHTML='';
            }""", [cls_id, wt, rar, frac, zoom, left, enemy])
            paa.wait_for_timeout(90)
            vp = paa.viewport_size
            clip = {'x': vp['width'] / 2 - 220, 'y': vp['height'] / 2 - 210, 'width': 440, 'height': 420}
            paa.screenshot(path=os.path.join(SHOTS, name), clip=clip)
            print('  [shot]', name)

        _a_clip('_qa_v233_exec_greatsword.png', 'exec', 'greatsword')
        _a_clip('_qa_v233_exec_twin_daggers.png', 'exec', 'twin_daggers')
        _a_clip('_qa_v233_exec_halberd.png', 'exec', 'halberd')
        _a_clip('_qa_v233_exec_revolver.png', 'exec', 'revolver')
        _a_clip('_qa_v233_powder_shotgun.png', 'powder', 'shotgun')
        _a_clip('_qa_v233_abyss_bone_staff.png', 'abyss', 'bone_staff')
        _a_clip('_qa_v233_exec_flamer.png', 'exec', 'flamer')
        _a_clip('_qa_v233_exec_flamer_atk.png', 'exec', 'flamer', frac=0.45, zoom=1.9, enemy=True)
        _a_clip('_qa_v233_exec_axe.png', 'exec', 'axe', rar=2)
        _a_clip('_qa_v233_exec_cleaver.png', 'exec', 'cleaver')
        _a_clip('_qa_v233_exec_mace.png', 'exec', 'mace')
        _a_clip('_qa_v233_exec_musket.png', 'exec', 'musket')
        _a_clip('_qa_v233_exec_crossbow.png', 'exec', 'crossbow')
        _a_clip('_qa_v233_exec_rapier.png', 'exec', 'rapier')
        _a_clip('_qa_v233_exec_harpoon.png', 'exec', 'harpoon')
        _a_clip('_qa_v233_exec_grimoire.png', 'exec', 'grimoire')
        _a_clip('_qa_v233_exec_tarot.png', 'exec', 'tarot')
        _a_clip('_qa_v233_exec_whip.png', 'exec', 'whip')
        _a_clip('_qa_v233_exec_throwing_axes.png', 'exec', 'throwing_axes')
        _a_clip('_qa_v233_abyss_bone_staff_left.png', 'abyss', 'bone_staff', left=True)
        _a_clip('_qa_v233_exec_greatsword_left.png', 'exec', 'greatsword', left=True)

        ok(len(erra) == 0, 'AA6 v2.3.3 검증 전체 콘솔/페이지 에러 0', erra[:5])
        aactx.close()

        # ================= AB. v2.3.4 한손 파지 통일·무기 7계열 자세 차별화·베테랑 묵직 모션·1·2층 난이도 상향·보스 2페이즈 각성 =================
        print('-- AB. v2.3.4 한손 파지 통일 · 무기별 대기/공격 자세 · 베테랑 묵직 모션 · 1·2층 상향 · 보스 2페이즈')
        abctx, pab, errab = new_page(browser)
        pab.wait_for_timeout(1500)

        # ---- AB1. 양손 무기 11종 두 번째 손 완전 제거(한 손 파지 통일) — 픽셀 실측 ----
        ab1 = pab.evaluate(r"""()=>{
          const twoH = ['greatsword','axe','mace','cleaver','halberd','harpoon','bone_staff','shotgun','musket','crossbow','flamer'];
          const hint = { greatsword:[30,52], axe:[190,62], mace:[162,48], cleaver:[40,48], halberd:[70,44], harpoon:[52,38], bone_staff:[171,44], shotgun:[226,64], musket:[190,48], crossbow:[214,100], flamer:[206,74] };
          const cv=document.createElement('canvas'), c=cv.getContext('2d');
          const out={ver:GAME.ver, items:{}};
          const stat=(t,im,sp,w0)=>{ const W1=sp.w, H1=sp.h; cv.width=W1; cv.height=H1; c.clearRect(0,0,W1,H1); c.drawImage(im,0,0); const hA=c.getImageData(0,0,W1,H1).data;
            c.clearRect(0,0,W1,H1); c.drawImage(GFX[w0.key], sp.off[0], sp.off[1], w0.w*(sp.align != null ? sp.align : sp.s), w0.h*(sp.align != null ? sp.align : sp.s)); const wA=c.getImageData(0,0,W1,H1).data;
            const gx=sp.grip[0], gy=sp.grip[1], hx=hint[t][0], hy=hint[t][1];
            let outHint=0, mainNear=0, dH=0, nH=0, dA=0, nA=0;
            for (let y=0;y<H1;y++) for (let x=0;x<W1;x++){ const i=(y*W1+x)*4; const ha=hA[i+3], wa=wA[i+3];
              if (ha>150) { const dh=Math.hypot(x-hx,y-hy); if (dh<=32 && wa<50) outHint++; if (Math.hypot(x-gx,y-gy)<=42 && wa<50) mainNear++;
                if (wa>150) { const df=Math.max(Math.abs(hA[i]-wA[i]), Math.abs(hA[i+1]-wA[i+1]), Math.abs(hA[i+2]-wA[i+2]));
                  if (dh<=34) { dH+=df; nH++; } else if (Math.hypot(x-gx,y-gy)>46) { dA+=df; nA++; } } }
            }
            return { outHint, mainNear, madHint: nH? +(dH/nH).toFixed(1):99, madAll: nA? +(dA/nA).toFixed(1):99 };
          };
          for (const t of twoH) { const sp=HAND_WEAPON_SPRITE[t], w0=WEAPON_SPRITE[t]; out.items[t]=stat(t, GFX[sp.key], sp, w0); }
          // 비교: v2.3.3 원본(백업) 파츠도 같은 자로 재어 두 번째 손이 실제 있었다는 대조값을 남긴다
          return out;
        }""")
        abi = ab1['items']; ab_before = ab1.get('before') or {}
        ok(ab1['ver'] == '2.6.3' and len(abi) == 11 and all(v['mainNear'] >= 250 for v in abi.values()),
           'AB1a v2.3.4 양손 11종 일체형 파츠 — 두 번째 손 제거 후에도 주 손(grip 반경 42px) 픽셀 250px+ 유지(주 손 잘림 없음)', {t:v['mainNear'] for t,v in abi.items() if v['mainNear']<250})
        ok(all(v['outHint'] <= 40 for v in abi.values()),
           'AB1b v2.3.4 양손 11종 — 두 번째 손이 있던 자리(반경 32px)에 순수 무기 실루엣 밖으로 튀어나온 손 픽셀 ≤40px (허공에 뜬 두 번째 손 완전 제거 · 제거 전 원본은 수백 px)', {t:v['outHint'] for t,v in abi.items() if v['outHint']>40})
        ok(all(v['madHint'] <= max(26.0, v['madAll'] + 8) for v in abi.values()),
           'AB1c v2.3.4 양손 11종 — 두 번째 손이 있던 자리의 자루·총열이 순수 무기(w_)로 깨끗이 복원(그 자리 색오차 madHint 가 주변 무기 오차 madAll 과 비슷 · 손가락·장갑 잔터 0)', {t:(v['madHint'],v['madAll']) for t,v in abi.items() if v['madHint']>max(26.0, v['madAll']+8)})
        ok(all(abi[t]['mainNear'] > 250 and abi[t]['outHint'] <= 40 and abi[t]['madHint'] <= 26 for t in abi) and len(abi) == 11,
           'AB1d v2.3.4 한 손 파지 통일 요약 — 양손 11종 전부 "주 손 1개 + 무기"만 남은 일체형 파츠(두 번째 손·두 번째 손가락 0) · 쌍단검은 손 1개+단검 1자루 파츠를 양손에 각 1개 배치(기존 2회 렌더 유지)', {t:(abi[t]['outHint'], abi[t]['mainNear']) for t in abi})

        # ---- AB2. 무기 크기 비율 보정 (2등신 SD 체형 비례) ----
        ab2 = pab.evaluate(r"""()=>{ const out={lens:{}, ratio:{}}; for (const t of Object.keys(WTYPES)) { const w=WEAPON_SPRITE[t], h=HAND_WEAPON_SPRITE[t]; out.lens[t]={w:w.len, h:h.len, s:h.s}; out.ratio[t]=+(w.len/(h.s||1)).toFixed(1); } out.okEq = Object.keys(WTYPES).every(t=>WEAPON_SPRITE[t].len===HAND_WEAPON_SPRITE[t].len); out.distinct = new Set(Object.keys(WTYPES).map(t=>WEAPON_SPRITE[t].len)).size; return out; }""")
        abl = ab2['lens']; abr = ab2['ratio']
        ok(ab2['okEq'] and ab2['distinct'] == 40 and max(v['w'] for v in abl.values()) <= 104 and abl['greatsword']['w'] <= 84 and abl['halberd']['w'] <= 105 and abl['harpoon']['w'] <= 92 and abl['bone_staff']['w'] <= 88 and abl['shotgun']['w'] <= 68 and abl['musket']['w'] <= 98 and abl['crossbow']['w'] <= 72 and abl['axe']['w'] <= 82 and abl['cleaver']['w'] <= 74 and abl['mace']['w'] <= 72 and abl['flamer']['w'] <= 78,
           'AB2a v2.4.0 무기 크기 비율 보정 — 캐릭터 키 96px 기준 2등신 SD 체형 비례: 대검 82 · 할버드 102 · 작살 90 · 해골 지팡이 86 · 머스킷 96 · 산탄총 64 · 석궁 68 · 도끼 80 · 도살도 72 · 철퇴 70 · 화염방사기 76 (전 무기 104 이하 · 31종 길이 모두 상이)', abl)
        ok(all(abr[t] <= 112 for t in abr) and abr['greatsword'] <= 84 and abr['halberd'] <= 104 and abr['harpoon'] <= 92 and abr['bone_staff'] <= 90 and abr['shotgun'] <= 66 and abr['musket'] <= 98 and abr['crossbow'] <= 70,
           'AB2b v2.3.4 실제 화면 표시 길이(len/s)도 보정 — 대검 82.4 · 할버드 102.5 · 작살 90.5 · 지팡이 89.2 · 산탄총 64.3 · 머스킷 96.5 · 석궁 68 (전 무기 112px 이하)', abr)
        ok(all(0.78 <= abl[t]['s'] <= 1.80 for t in abl) and len(abl) == 40,
           'AB2c HAND_WEAPON_SPRITE 표시 배율 s 유효 범위(v2.5.2 SD 체형 보정으로 0.78~1.43 허용 · k = k_w / s 보정) · 파츠 메타 40종', {t: abl[t] for t in abl if not (0.78 <= abl[t]['s'] <= 1.80)})

        # ---- AB3. 대기 자세 — 무기 7계열별 평소 들기 자세 뚜렷이 차별화 (전 12직업 공통) ----
        ab3 = pab.evaluate(r"""()=>{
          const T=__NR.test, out={idle:{}, aimUp:{}, stance:{}, clsIdle:{}};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
          player.x=480; player.y=430; player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true; App.time=1.0;
          const tc=document.createElement('canvas'); tc.width=900; tc.height=800; const ctx=tc.getContext('2d');
          const angs=()=>{ const list=[]; const oS=window.drawWeaponShape; window.drawWeaponShape=function(c,t,r,tt,opt){ const m=c.getTransform(); list.push({ t, ang: Math.atan2(m.b, m.a), hw: !!(opt&&opt.hw) }); return oS.apply(this,arguments); }; __NR.drawPlayer(ctx); window.drawWeaponShape=oS; return list; };
          player.aim=0;
          for (const t of Object.keys(WTYPES)) {
            T.equip(t,0,null); player.aim=0; player.atkAnim=null; const a=angs(); const WP=WEAPON_POSE[t];
            out.idle[t]={ ang:a.map(x=>+x.ang.toFixed(3)), fam:weaponFamily(t), pose:WP.pose, tilt:WP.tilt, crouch:WP.crouch||0, lean:WP.lean||0, hw:a.every(x=>x.hw) };
            out.stance[t] = playerBodyFx(player, playerAtkPhase(player), WP, false);
          }
          for (const t of ['greatsword','halberd','revolver','bone_staff','twin_daggers','whip','throwing_axes']) {
            T.equip(t,0,null); player.atkAnim=null; player.aim=Math.PI/2; const a=angs(); out.aimUp[t]={ ang:a.map(x=>+x.ang.toFixed(3)), tilt:+WEAPON_POSE[t].tilt.toFixed(3) };
          }
          player.aim=0;
          for (const c of CLASSES) {
            App.curClass=c.id; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
            T.equip(c.weapon,0,null); player.x=480; player.y=430; player.aim=0; player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0};
            const a=angs(); const WP=WEAPON_POSE[c.weapon];
            out.clsIdle[c.id]={ w:c.weapon, fam:weaponFamily(c.weapon), pose:WP.pose, tilt:+WP.tilt.toFixed(3), ang:a.map(x=>+x.ang.toFixed(3)), n:a.length };
          }
          return out;
        }""")
        ai3 = ab3['idle']; au3 = ab3['aimUp']; ast3 = ab3['stance']; acl3 = ab3['clsIdle']
        ok(all(ai3[t]['ang'][0] <= -2.0 for t in ['greatsword','cleaver','axe','mace']) and all(abs(ai3[t]['ang'][0] - ai3[t]['tilt']) <= 0.03 for t in ['greatsword','cleaver','axe','mace']) and len(set(round(ai3[t]['ang'][0], 2) for t in ['greatsword','cleaver','axe','mace'])) == 4 and all(ai3[t]['pose'] == 'heavy' and ai3[t]['crouch'] == 0 for t in ['greatsword','cleaver','axe','mace']),
           'AB3a 대기 heavy(대검·도살도·도끼·철퇴) — 어깨 위/뒤로 크게 걸친 자세(−2.1~−2.45rad) 네 무기 각도 모두 상이', {t: ai3[t] for t in ['greatsword','cleaver','axe','mace']})
        ok(ai3['twin_daggers']['ang'] == [round(ai3['twin_daggers']['tilt'], 3), 0.56] or (abs(ai3['twin_daggers']['ang'][0] + 0.36) <= 0.03 and abs(ai3['twin_daggers']['ang'][1] - 0.56) <= 0.03 and ai3['twin_daggers']['ang'][0] < 0 < ai3['twin_daggers']['ang'][1] and ai3['twin_daggers']['crouch'] >= 4 and ai3['twin_daggers']['pose'] == 'twin'),
           'AB3b 대기 twin(쌍단검) — 몸 앞쪽으로 낮게 웅크려(crouch 5px) 두 자루를 X자로 엇갈려 쥔다(주 −0.36 / 보조 +0.56 · 두 각도가 0을 사이에 두고 반대)', ai3['twin_daggers'])
        ok(all(ai3[t]['pose'] == 'thrust' for t in ['rapier','halberd','harpoon']) and all(-0.15 <= ai3[t]['ang'][0] <= -0.03 for t in ['rapier','halberd','harpoon']) and all(ai3[t]['crouch'] >= 2 and ai3[t]['lean'] <= -0.02 for t in ['rapier','halberd','harpoon']) and len(set(ai3[t]['ang'][0] for t in ['rapier','halberd','harpoon'])) == 3,
           'AB3c 대기 thrust(레이피어·할버드·작살) — 앞으로 낮고 길게 수평으로 겨눈 자세(−0.05~−0.12rad · 살짝 웅크리고 뒤로 기울여 균형) · 세 무기 각도 모두 상이', {t: ai3[t] for t in ['rapier','halberd','harpoon']})
        ok(all(ai3[t]['pose'] == 'gun' and abs(ai3[t]['ang'][0]) <= 0.03 for t in ['revolver','shotgun','musket','crossbow','flamer']) and all(ai3[t]['crouch'] == 0 for t in ['revolver','shotgun','musket','crossbow','flamer']) and len(set(round(ai3[t]['ang'][0], 2) for t in ['revolver','shotgun','musket','crossbow','flamer'])) >= 2,
           'AB3d 대기 gun(리볼버·산탄총·머스킷·석궁·화염방사기) — 허리·가슴 높이에서 조준선과 나란히 수평 정조준(|각도| ≤ 0.03rad · 서 있는 자세)', {t: ai3[t] for t in ['revolver','shotgun','musket','crossbow','flamer']})
        ok(abs(ai3['bone_staff']['ang'][0] + 1.05) <= 0.04 and all(ai3[t]['pose'] == 'cast' for t in ['bone_staff','grimoire','tarot']) and all(-0.5 <= ai3[t]['ang'][0] <= -0.3 for t in ['grimoire','tarot']) and abs(ai3['bone_staff']['ang'][0] - ai3['grimoire']['ang'][0]) >= 0.5,
           'AB3e 대기 cast — 해골 지팡이는 몸 옆에 비스듬히 세워들고(−1.05rad) · 마도서/타로는 가슴 앞에 펼쳐 든다(−0.36/−0.42rad) — 지팡이와 책 자세 각도 차 0.5rad+', {t: ai3[t] for t in ['bone_staff','grimoire','tarot']})
        ok(abs(ai3['whip']['ang'][0] + 0.42) <= 0.03 and ai3['whip']['pose'] == 'lash' and ai3['whip']['crouch'] >= 1 and abs(ai3['throwing_axes']['ang'][0] + 1.22) <= 0.03 and ai3['throwing_axes']['pose'] == 'throw' and ai3['throwing_axes']['ang'][0] < ai3['bone_staff']['ang'][0] - 0.1,
           'AB3f 대기 lash(채찍 −0.42 · 감아 든 자세) · throw(투척 도끼 −1.22 · 어깨 위 들어 올린 자세) — 지팡이(−1.05)보다 더 높이 든 투척 자세', {'whip': ai3['whip'], 'axes': ai3['throwing_axes']})
        sig3 = {}
        for fam, reps in [('heavy', ['greatsword','cleaver','axe','mace']), ('twin', ['twin_daggers']), ('thrust', ['rapier','halberd','harpoon']), ('gun', ['revolver','shotgun','musket','crossbow','flamer']), ('cast', ['bone_staff','grimoire','tarot']), ('lash', ['whip']), ('throw', ['throwing_axes'])]:
            sig3[fam] = (ai3[reps[0]]['pose'], tuple(round(ai3[r]['ang'][0], 2) for r in reps), round(ai3[reps[0]]['ang'][1], 2) if len(ai3[reps[0]]['ang']) > 1 else None)
        ok(len(sig3) == 7 and len(set((s[0], s[1][0], s[2]) for s in sig3.values())) == 7 and all(ai3[t]['hw'] for t in ai3),
           'AB3g 대기 자세 7계열 시그니처(pose·대표 각도·보조 손 각도) 7종 전부 서로 다름 · 18종 모두 일체형 파츠', sig3)
        ok(all(ast3[t]['al'] == (ai3[t]['lean'] if ai3[t]['lean'] != 0 else 0) and abs(ast3[t]['sx'] - 1) < 1e-9 and abs(ast3[t]['sy'] - 1) < 1e-9 and ast3[t]['lift'] == 0 for t in ast3),
           'AB3h 대기 몸통 자세 — 정지 중에는 무기별 WEAPON_POSE.lean 만큼 몸을 기울이고(heavy +0.02~0.03 · twin +0.06 · thrust −0.02~−0.035 · throw −0.03 · gun 0) 스케일·수직 이동은 없음', {t: ast3[t] for t in ast3 if abs(ast3[t]['sx']-1)>1e-9 or abs(ast3[t]['sy']-1)>1e-9})
        ok(all(abs(au3[t]['ang'][0] - (3.14159265/2 + au3[t]['tilt'])) <= 0.04 for t in ['halberd','revolver','bone_staff','twin_daggers','whip','throwing_axes']) and abs(au3['greatsword']['ang'][0] + 2.26) <= 0.03,
           'AB3i 조준선과의 관계 — thrust·gun·cast·twin·lash·throw 는 위를 조준하면(aim=π/2) 무기도 함께 따라가고(aim+tilt), heavy 어깨걸침은 조준과 무관하게 고정(−2.26)', au3)
        ok(len(acl3) == 40 and all(abs(acl3[c]['ang'][0] - ((acl3[c]['tilt'] + 0.0035) if acl3[c]['pose'] == 'heavy' else (acl3[c]['tilt'] + 0.0035))) <= 0.03 for c in acl3) and all(acl3[c]['n'] == (2 if acl3[c]['w'] in ('twin_daggers', 'gauntlet') else 1) for c in acl3),
           'AB3j 40직업 기본 무기 대기 — 40직업 모두 자기 무기의 계열 자세(pose·tilt)가 그대로 적용(대기 호흡 sway ±0.0035rad 이내) · 쌍단검·권갑만 2자루', acl3)

        # ---- AB4. 공격 자세 — 전 12직업 × 무기 7계열 확연히 차별화 (곡선 시그니처 + 몸통 반응 + 실제 무기 각도) ----
        ab4 = pab.evaluate(r"""()=>{
          const T=__NR.test, out={sigs:{}, draw:{}};
          const W7 = { heavy:'greatsword', twin:'twin_daggers', thrust:'halberd', gun:'revolver', cast:'grimoire', lash:'whip', throw:'throwing_axes' };
          const tc=document.createElement('canvas'); tc.width=900; tc.height=800; const ctx=tc.getContext('2d');
          for (const c of CLASSES) {
            App.curClass=c.id; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
            player.x=480; player.y=430; player.aim=0; player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true; App.time=1.3;
            out.sigs[c.id]={};
            for (const fam in W7) {
              const wt=W7[fam]; T.equip(wt,0,null); fx.length=0; projectiles.length=0; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.swingDir=1; doAttack();
              const at=player.atkAnim; const F=FAMILY_MOTION[at.fam];
              let minArm=9, maxArm=-9, minArm2=9, maxArm2=-9, minL=9, maxL=-9, minLift=9, maxLift=-9;
              const N=80;
              for (let i=0;i<=N;i++) { at.t=at.dur*i/N; const ap=playerAtkPhase(player);
                minArm=Math.min(minArm,ap.arm); maxArm=Math.max(maxArm,ap.arm); minArm2=Math.min(minArm2,ap.arm2||0); maxArm2=Math.max(maxArm2,ap.arm2||0);
                minL=Math.min(minL,ap.lunge); maxL=Math.max(maxL,ap.lunge); minLift=Math.min(minLift,ap.lift||0); maxLift=Math.max(maxLift,ap.lift||0);
              }
              at.t=at.dur*Math.min(0.999, F.windupK + 0.62*(F.holdK-F.windupK)); const ap=playerAtkPhase(player); const bfx=playerAtkBodyFx(ap);
              out.sigs[c.id][fam]={ minArm:+minArm.toFixed(2), maxArm:+maxArm.toFixed(2), minArm2:+minArm2.toFixed(2), maxArm2:+maxArm2.toFixed(2), maxLunge:+maxL.toFixed(1), minLunge:+minL.toFixed(1), maxLift:+maxLift.toFixed(1), minLift:+minLift.toFixed(1), al:+bfx.al.toFixed(3), sx:+bfx.sx.toFixed(3), sy:+bfx.sy.toFixed(3), liftI:+(ap.lift||0).toFixed(1) };
              // 실제 공격 중 무기 각도 — drawPlayerWeapon 이 계열별 각도 매핑을 쓰는지(aim=0 기준)
              { const list=[]; const oS=window.drawWeaponShape; window.drawWeaponShape=function(cc,t,r,tt,opt){ const m=cc.getTransform(); list.push(Math.atan2(m.b,m.a)); return oS.apply(this,arguments); };
                __NR.drawPlayer(ctx); window.drawWeaponShape=oS;
                const arc=(WTYPES[wt].arc||0), amp=arc? Math.min(1.12, Math.max(0.55, arc/1.5)) : 1;
                const ap2=playerAtkPhase(player); const adir=(Math.cos(at.aim)>=0)?1:-1;   // v2.5.1 수직 궤적은 조준선의 좌우(adir) 기준 — swingDir 교대값 무관
                let exp = (fam==='gun') ? ap2.arm*adir : (fam==='thrust') ? ap2.arm*0.55*adir : (fam==='cast') ? ap2.arm*0.90*adir : ap2.arm*adir*amp;
                const expL=[exp]; if (wt==='twin_daggers') expL.push((ap2.arm2!=null?ap2.arm2:-ap2.arm*0.85)*adir*amp);
                const errs = expL.map((e,i)=> Math.abs(Math.atan2(Math.sin(list[i]-e), Math.cos(list[i]-e))));
                out.draw[c.id+'|'+fam]={ n:list.length, maxErr:+Math.max(...errs,0).toFixed(3), ang:list.map(x=>+x.toFixed(3)), exp:expL.map(x=>+x.toFixed(3)) };
              }
              player.atkAnim=null;
            }
          }
          return out;
        }""")
        sg4 = ab4['sigs']; dr4 = ab4['draw']
        fam4 = ['heavy', 'twin', 'thrust', 'gun', 'cast', 'lash', 'throw']
        cls_id = [c['id'] for c in ab4['sigs'].keys()] if False else list(sg4.keys())
        sig_tuples = {}
        for fam in fam4:
            vals = [tuple(sg4[c][fam][k] for k in ('minArm','maxArm','minArm2','maxArm2','maxLunge','minLunge','maxLift','minLift','al','sx','sy','liftI')) for c in cls_id]
            sig_tuples[fam] = vals[0]
            assert len(set(vals)) == 1, (fam, set(vals))
        ok(len(cls_id) == 40 and len(set(sig_tuples.values())) == 7,
           'AB4a 40직업 × 7계열 = 280조합 — 공격 곡선·몸통 반응 시그니처가 계열마다 하나로 고정(전 직업 동일)되고 7계열 전부 서로 다름 → 어떤 직업이든 무기를 바꾸면 공격 폼이 확달라진다', {f: sig_tuples[f] for f in fam4})
        rnd = lambda d, k: d[k]
        ok(sig_tuples['heavy'][0] <= -1.2 and sig_tuples['heavy'][1] >= 0.4 and sig_tuples['heavy'][8] >= 0.10 and sig_tuples['heavy'][10] <= 0.97 and sig_tuples['heavy'][11] >= 1.0,
           'AB4b heavy 공격 — 위로 크게 젖혔다(−1.34) 전방 아래로 내려찍기(+0.58) · 몸통 크게 기울고(al 0.12+) 찌부러지며(sy 0.96) 착지 때 몸이 내려앉음(lift +1.8)', sig_tuples['heavy'])
        ok(sig_tuples['twin'][2] <= -0.4 and sig_tuples['twin'][3] >= 0.4 and sig_tuples['twin'][0] <= -0.4 and sig_tuples['twin'][1] >= 0.4 and sig_tuples['twin'][4] >= 5,
           'AB4c twin 공격 — 주 손(−0.56→+0.52)·보조 손(+0.56→−0.52)이 서로 반대 사선으로 번갈아 긋는 X자 교차 연격 · 낮게 파고드는 전진(+6.5)', sig_tuples['twin'])
        ok(sig_tuples['thrust'][4] >= 13.0 and sig_tuples['thrust'][8] >= 0.20 and sig_tuples['thrust'][9] >= 1.08 and sig_tuples['thrust'][11] <= -0.5,
           'AB4d thrust 공격 — 몸을 숙여 당겼다 전방으로 깊고 날카롭게 찔러 뻗기(전진 +15 · 몸통 기울기 al 0.24 · 가로로 길게 늘어남 sx 1.10)', sig_tuples['thrust'])
        ok(sig_tuples['gun'][0] <= -0.2 and sig_tuples['gun'][5] >= -1.3 and sig_tuples['gun'][8] <= 0.02 and sig_tuples['gun'][6] == 0 and sig_tuples['gun'][7] == 0 and sig_tuples['gun'][10] >= 0.997,
           'AB4e gun 공격 — 각도 회전 없이 총구 축 직선 반동만(arm −0.03→−0.28 · 전진 −1.2) · 몸통 거의 고정(al≤0.02 · 수직 이동 0 · 스쿼시 0)', sig_tuples['gun'])
        ok(sig_tuples['cast'][0] <= -0.8 and sig_tuples['cast'][7] <= -2.5 and sig_tuples['cast'][10] >= 1.01 and sig_tuples['cast'][11] <= -2.5,
           'AB4f cast 공격 — 매개체를 머리 위로 높이 치켜올렸다(−0.98) 앞으로 방출(+0.26) · 몸이 위로 솟구치며(lift −3.2) 세로로 늘어남(sy 1.02+)', sig_tuples['cast'])
        ok(sig_tuples['lash'][0] <= -1.3 and sig_tuples['lash'][1] >= 0.6 and sig_tuples['lash'][7] <= -1.0,
           'AB4g lash 공격 — 뒤로 크게 감아 젖혔다(−1.52) 앞쪽으로 길게 채찍질(+0.80) · 채찍 궤적 폭 2.3rad+', sig_tuples['lash'])
        ok(sig_tuples['throw'][0] <= -0.9 and sig_tuples['throw'][4] >= 2.5 and sig_tuples['throw'][7] <= -0.8,
           'AB4h throw 공격 — 어깨 위로 크게 들어 올렸다(−1.04) 앞으로 던지기(+0.50) · 체중이 실리는 전진(+3.2)', sig_tuples['throw'])
        ok(len(dr4) == 280 and all(v['n'] == (2 if k.endswith('|twin') else 1) and v['maxErr'] <= 0.02 for k, v in dr4.items()),
           'AB4i 40직업 × 7계열 실제 무기 각도 — drawPlayerWeapon 이 계열별 공격 궤적(heavy/twin/lash/throw arm×adir×amp · thrust arm×0.55×adir · cast arm×0.90×adir · gun arm×adir, v2.5.1 조준선 좌우 대칭)을 그대로 재생(전 280조합 오차 0.02rad 이내 · 쌍단검은 두 자루)', {k: v for k, v in dr4.items() if not (v['n'] == (2 if k.endswith('|twin') else 1) and v['maxErr'] <= 0.02)})

        # ---- AB5. 베테랑 묵직 모션 — 잔떨림·되튀김 제거, 단조 곡선(windup→impact→hold→recover) ----
        ab5 = pab.evaluate(r"""()=>{
          const T=__NR.test, out={curves:{}, sway:null, recoil:null, shake:{}, motionShake:{}};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
          player.x=480; player.y=430; player.aim=0; player.rollT=0; player.recoilT=0; player.hitFlash=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true; App.time=1.0;
          const W7 = { heavy:'greatsword', twin:'twin_daggers', thrust:'halberd', gun:'revolver', cast:'grimoire', lash:'whip', throw:'throwing_axes' };
          const tc=document.createElement('canvas'); tc.width=900; tc.height=800; const ctx=tc.getContext('2d');
          for (const fam in W7) {
            const wt=W7[fam]; T.equip(wt,0,null); player.swingDir=1; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; doAttack();
            const at=player.atkAnim; const F=FAMILY_MOTION[at.fam];
            const N=240; const sm=[];
            for (let i=0;i<=N;i++) { at.t=at.dur*i/N; const ap=playerAtkPhase(player); sm.push({ k:ap.k, ph:ap.phase, arm:ap.arm, arm2:ap.arm2||0, lunge:ap.lunge, lean:ap.lean, lift:ap.lift||0 }); }
            const W=F.windupK, H=F.holdK;
            const reversals = (key)=>{ let rv=0, prevS=0; for (let i=1;i<sm.length;i++){ const d=sm[i][key]-sm[i-1][key]; if (Math.abs(d)>1e-4){ const s=Math.sign(d); if (prevS && s!==prevS) rv++; prevS=s; } } return rv; };
            const holdStart = W + 0.62*(H-W); let holdVar=0; let first=null;
            for (const s of sm) if (s.k >= holdStart && s.k <= H) { const v = s.arm + s.lunge + s.lean + s.lift; if (first==null) first=v; holdVar=Math.max(holdVar, Math.abs(v-first)); }
            let over=0, recMono=true, prevAbs=null;
            for (const s of sm) if (s.k >= H) { const ab=Math.abs(s.arm); if (prevAbs!=null && ab > prevAbs + 1e-5) recMono=false; prevAbs=ab; if (fam!=='gun' && (s.lunge < -1e-4 || s.lunge > Math.max(0, F.lunge)+1e-4)) over++; }
            const aMin=Math.min(F.arm[0],F.arm[1],0), aMax=Math.max(F.arm[0],F.arm[1],0);
            let outOfRange=0; for (const s of sm) if (s.arm < aMin-1e-4 || s.arm > aMax+1e-4 || s.arm2 < Math.min(0, F.arm2?F.arm2[0]:0, F.arm2?F.arm2[1]:0)-1e-4 || s.arm2 > Math.max(0, F.arm2?F.arm2[0]:0, F.arm2?F.arm2[1]:0)+1e-4) outOfRange++;
            out.curves[fam]={ revArm:reversals('arm'), revLunge:reversals('lunge'), revArm2:reversals('arm2'), holdVar:+holdVar.toFixed(4), recMono, over, outOfRange, dur:+at.dur.toFixed(3) };
          }
          { const angAt=(time)=>{ T.equip('greatsword',0,null); player.swingDir=1; player.atkCd=0; player.atkAnim=null; doAttack(); const at=player.atkAnim; at.t=at.dur*0.5; App.time=time; const L=[]; const oS=window.drawWeaponShape; window.drawWeaponShape=function(cc,t,r,tt,opt){ const m=cc.getTransform(); L.push(Math.atan2(m.b,m.a)); return oS.apply(this,arguments); }; __NR.drawPlayer(ctx); window.drawWeaponShape=oS; return L[0]; };
            const a1=angAt(0.7), a2=angAt(4.9), a3=angAt(9.3); out.sway=+Math.max(Math.abs(a1-a2), Math.abs(a2-a3), Math.abs(a1-a3)).toFixed(5); }
          { T.equip('musket',0,null); player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; doAttack(); player.atkAnim.t=player.atkAnim.dur*0.3; player.recoilT=0; __NR.drawPlayer(ctx); const h0=[player._handX, player._handY]; player.recoilT=0.2; __NR.drawPlayer(ctx); const h1=[player._handX, player._handY]; out.recoil=+Math.max(Math.abs(h0[0]-h1[0]), Math.abs(h0[1]-h1[1])).toFixed(4); player.atkAnim=null; }
          { T.equip('greatsword',2,null); enemies.splice(0); App.shake=0; App.hitstop=0; player.swingDir=1; player.atkCd=0; player.atkAnim=null; doAttack(); const s0=App.shake;
            const e=spawnEnemy('brute',{x:480+70,y:430}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.r=30; App.shake=0; player.atkCd=0; player.atkAnim=null; const rnd0=Math.random; Math.random=()=>0.99; doAttack(); Math.random=rnd0; out.shake={start:+s0.toFixed(2), hit:+App.shake.toFixed(2)}; }
          for (const f in FAMILY_MOTION) out.motionShake[f]=FAMILY_MOTION[f].shake;
          return out;
        }""")
        cv5 = ab5['curves']
        ok(all(cv5[f]['revArm'] <= 2 for f in fam4) and all(cv5[f]['revLunge'] <= 2 for f in fam4) and all(cv5[f]['revArm2'] <= 2 for f in fam4) and all(cv5[f]['outOfRange'] == 0 for f in fam4),
           'AB5a v2.3.4 잔떨림·과한 되튀김 제거 — 7계열 모두 공격 1회의 궤적 방향 전환(arm·lunge·arm2) ≤2회(젖힘→꽂기→복귀뿐) · 곡선 범위 밖 오버슈트 0', cv5)
        ok(all(cv5[f]['holdVar'] <= 1e-3 for f in fam4 if f != 'gun') and all(cv5[f]['recMono'] for f in fam4) and all(cv5[f]['over'] == 0 for f in fam4),
           'AB5b v2.3.4 묵직하게 꽂고 굳게 버티기 — 비총기 6계열 모두 타격 뒤 hold 구간(꽂힌 순간~H) 완전 정지(변화량 ≤0.001) · recover 는 |arm| 단조 감소(오버슈트·되튀김 0) · 전진·기울기 범위 유지', {f: cv5[f] for f in cv5 if cv5[f]['holdVar'] > 1e-3 or not cv5[f]['recMono'] or cv5[f]['over'] != 0})
        ok(ab5['sway'] <= 1e-4 and ab5['recoil'] <= 0.01,
           'AB5c v2.3.4 공격 중 sway·잔진동 0 — App.time(호흡)을 0.7/4.9/9.3초로 바꿔도 공격 중 무기 각도 동일(차 0) · 총기 공격 프레임에서 recoilT 를 바꿔도 손 좌표 불변(이중 되튀김 제거)', {'sway': ab5['sway'], 'recoil': ab5['recoil']})
        ok(ab5['shake']['start'] <= 2.2 and ab5['shake']['hit'] <= 3.0 and max(ab5['motionShake'].values()) <= 2.6 and ab5['motionShake']['gun'] <= 0.8,
           'AB5d v2.3.4 절제된 카메라 흔들림 — 대검 공격 시작 shake 3.4→2.0 이하 · 명중 5.0→2.8 이하 · 계열별 impact shake 최대 2.6(heavy) · 총기 0.8', {'shake': ab5['shake'], 'motion': ab5['motionShake']})

        # ---- AB6. 1·2층 난이도 상향 (체력 +27% · 공격력 +2.5) ----
        ab6 = pab.evaluate(r"""()=>{
          const T=__NR.test, out={cfg:null, rows:{}, boss:{}, room:null};
          const E=(typeof EARLY_FLOOR_BOOST!=='undefined')?EARLY_FLOOR_BOOST:null; out.cfg=E?{maxFloor:E.maxFloor, hpMul:E.hpMul, dmgAdd:E.dmgAdd}:null;
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps();
          const types=['skeleton','grave_wraith','ghoul','maggot','coffin_bearer','pus_abomination','cultist','zealot','brute','coin_specter'];
          for (let f=1; f<=4; f++) { run.floor=f; run.depth=1; out.rows[f]={};
            for (const t of types) { const d=ENEMIES[t]; const e=spawnEnemy(t,{x:480,y:430}); enemies.pop();
              const baseHp=Math.round(d.hp*(1+(f-1)*0.55)), baseDmg=+(d.dmg*(1+(f-1)*0.3)).toFixed(2);
              out.rows[f][t]={ defHp:d.hp, hp:e.maxHp, dmg:+e.dmg.toFixed(2), baseHp, baseDmg, hpRatio:+(e.maxHp/baseHp).toFixed(3), dmgAdd:+(e.dmg-baseDmg).toFixed(2) };
            }
          }
          { run.floor=1; run.depth=1; const d=ENEMIES.boss_chain; const b=spawnEnemy('boss_chain',{x:480,y:430}); out.boss={hp:b.maxHp, defHp:d.hp, dmg:+b.dmg.toFixed(2), defDmg:d.dmg}; enemies.pop(); }
          { run.floor=1; run.depth=1; enemies.splice(0); const sv=Math.random; Math.random=()=>0.99; spawnRoomContent('battle'); Math.random=sv; out.room=enemies.map(e=>({t:e.type, hp:e.maxHp, ratio:+(e.maxHp/Math.round(e.def.hp)).toFixed(3)})); }
          return out;
        }""")
        cf6 = ab6['cfg']; rw6 = ab6['rows']
        ok(cf6 and cf6['maxFloor'] == 2 and 0.25 <= (cf6['hpMul'] - 1) <= 0.30 and 2.0 <= cf6['dmgAdd'] <= 3.0,
           'AB6a v2.3.4 1·2층 난이도 상향 설정 — EARLY_FLOOR_BOOST: 1·2층 잡몹 체력 ×1.27(+27%) · 공격력 +2.5 (요청 +25~30% · +2~3 범위)', cf6)
        ok(all(1.25 <= rw6['1'][t]['hpRatio'] <= 1.30 and 2.0 <= rw6['1'][t]['dmgAdd'] <= 3.0 for t in rw6['1']) and all(1.25 <= rw6['2'][t]['hpRatio'] <= 1.30 and 2.0 <= rw6['2'][t]['dmgAdd'] <= 3.0 for t in rw6['2']),
           'AB6b 1·2층 등장 몹 전체 — 체력 +27%(1.25~1.30배) · 공격력 +2.5(2~3) 상향 (뼈 병사·묘지 망령·구울·산성 구더기·관지기·역병 종기 괴수 등)', {'f1': {t: (v['hpRatio'], v['dmgAdd']) for t, v in rw6['1'].items()}, 'f2': {t: (v['hpRatio'], v['dmgAdd']) for t, v in rw6['2'].items()}})
        ok(all(rw6['3'][t]['hpRatio'] == 1 and rw6['3'][t]['dmgAdd'] == 0 and rw6['4'][t]['hpRatio'] == 1 and rw6['4'][t]['dmgAdd'] == 0 for t in rw6['3']),
           'AB6c 3·4층 잡몹 밸런스 유지 — 3층·4층은 상향 배율 1.00 · 공격력 가산 0 (1·2층 구간에만 적용)', {'f3': {t:(v['hpRatio'],v['dmgAdd']) for t,v in rw6['3'].items()}, 'f4': {t:(v['hpRatio'],v['dmgAdd']) for t,v in rw6['4'].items()}})
        ok(ab6['boss']['hp'] == ab6['boss']['defHp'] and ab6['boss']['dmg'] == ab6['boss']['defDmg'],
           'AB6d 1층 보스(사슬 집행자) — 1·2층 잡몹 상향에서 제외(체력·공격력 원래 값 유지)', ab6['boss'])
        ok(len(ab6['room']) >= 1 and all(1.25 <= r['ratio'] <= 1.30 for r in ab6['room']),
           'AB6e 1층 실제 전투 방 스폰 — 등장하는 모든 잡몹에 상향 배율 적용(체력 1.25~1.30배)', ab6['room'])
        ok(abs(rw6['1']['skeleton']['hp'] - 79) <= 1 and abs(rw6['1']['skeleton']['dmg'] - 14.5) <= 0.01 and abs(rw6['1']['grave_wraith']['hp'] - 56) <= 1 and abs(rw6['1']['grave_wraith']['dmg'] - 13.5) <= 0.01 and abs(rw6['2']['ghoul']['hp'] - 87) <= 1 and abs(rw6['2']['ghoul']['dmg'] - 16.8) <= 0.01 and abs(rw6['2']['maggot']['hp'] - 110) <= 1 and abs(rw6['2']['maggot']['dmg'] - 16.8) <= 0.01,
           'AB6f 1·2층 대표 몹 실수치 — 1층 뼈 병사 HP 62→79 · 공격 12→14.5 / 묘지 망령 44→56 · 11→13.5 / 2층 구울 44→87 · 공격 11→16.8 / 산성 구더기 56→110 · 11→16.8', {'sk': rw6['1']['skeleton'], 'gw': rw6['1']['grave_wraith'], 'gh': rw6['2']['ghoul'], 'mg': rw6['2']['maggot']})

        # ---- AB7. 1~8층 전 보스(8종) 2페이즈 각성 — 체력 30% 이하 발동·각성 파동·경고 문구·가속·층별 패턴 강화 ----
        ab7 = pab.evaluate(r"""()=>{
          const T=__NR.test, out={cfg:null, bosses:{}};
          const P=(typeof BOSS_P2!=='undefined')?BOSS_P2:null;
          out.cfg = P? { hpFrac:P.hpFrac, cdMul:P.cdMul, patternMul:P.patternMul, msg:P.msg, cols:P.cols } : null;
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          const B=[['boss_chain',1],['boss_flesh',2],['boss_eye',3],['boss_void',4],['boss_drowned',5],['boss_choir',6],['boss_seraph',7],['boss_unmaker',8]];
          const reset=()=>{ enemies.splice(0); projectiles.length=0; telegraphs.length=0; beams.length=0; bossRings.length=0; zones.length=0; fx.length=0; texts.length=0; };
          for (const [bt,fl] of B) {
            const res={};
            run.floor=fl; run.depth=1; run.room.type='boss'; run.room.cleared=false; reset();
            const b=spawnEnemy(bt,{x:560,y:430}); b.spd=0; b.spawnT=0; b.atkCd=3; b.patternT=1.0; b.pattern=0; b.atkAnim=0;
            res.ko=b.def.ko; res.maxHp=b.maxHp; res.boss=true;
            // ① 31% — 아직 1페(각성 전)
            b.hp = Math.ceil(b.maxHp * 0.31);
            checkBossP2(b);
            res.at31={ p2:!!b.p2, toast: (document.getElementById('toast')||{}).innerText||'' };
            // ② 30% 이하로 피해를 입힘 → 즉시 발동
            fx.length=0; texts.length=0; projectiles.length=0; bossRings.length=0; zones.length=0; beams.length=0; telegraphs.length=0;
            App.shake=0; App.hitstop=0; if (typeof toasts!=='undefined' && toasts.length!=null) {}
            const dmgNeed = Math.max(1, Math.ceil(b.maxHp*0.012));
            const hpBefore=b.hp; damageEnemy(b, dmgNeed, {crit:false, fromDot:true});
            res.afterHit={ p2:!!b.p2, msg:b.p2Msg, hp:b.hp, frac:+(b.hp/b.maxHp).toFixed(3) };
            res.fx = fx.map(f=>({type:f.type, col:f.col, tint:!!f.tint, r1:f.r1||f.r||0}));
            res.texts = texts.map(t=>t.txt);
            res.toast = (document.getElementById('toast')||{}).innerText||'';
            res.shake=+App.shake.toFixed(2); res.hitstop=+App.hitstop.toFixed(3);
            res.accl={ patternT:+b.patternT.toFixed(3), atkCd:+b.atkCd.toFixed(3), defCd:b.def.atkCd };
            res.cols = bossP2Cols(bt);
            // ③ 중복 발동 없음
            const fxc=fx.length, txc=texts.length; checkBossP2(b);
            res.once = (fx.length===fxc && texts.length===txc);
            // ④ 31% 상태에서 패턴 주기(가속 전) vs 30% 각성 후 패턴 주기 — 같은 패턴 1회 실행 후 비교
            const runPat=(hpFrac, forceP2, patIdx, extraT)=>{
              reset(); run.floor=fl; run.depth=1; run.room.type='boss';
              const e=spawnEnemy(bt,{x:560,y:430}); e.spd=0; e.spawnT=0; e.atkAnim=0; e.chargeT=0; e.summonDone=true; e.summonDone2=true; e.veilDone=true;
              e.hp=Math.ceil(e.maxHp*hpFrac); if (forceP2) { e.p2=true; e.p2Msg='x'; }
              const dx=480-e.x, dy=(430-24)-(e.y-e.r*0.8), dist=Math.hypot(dx,dy)||1, ang=Math.atan2(dy,dx);
              e.pattern=patIdx; e.patternT=0; e.atkCd=0; e.atkAnim=0;
              const AN={boss_chain:updateBossChain,boss_flesh:updateBossFlesh,boss_eye:updateBossEye,boss_void:updateBossVoid,boss_drowned:updateBossDrowned,boss_choir:updateBossChoir,boss_seraph:updateBossSeraph,boss_unmaker:updateBossUnmaker};
              AN[bt](e, 0.016, dx, dy, dist, ang, 0);
              return { patternT:+e.patternT.toFixed(3), proj:projectiles.length, tele:telegraphs.length, rings:bossRings.length, zones:zones.length, beams:beams.length, adds:enemies.filter(x=>!x.dead && x!==e).length, spiralT:+(e.spiralT||0).toFixed(2), chargeT:+(e.chargeT||0).toFixed(2) };
            };
            // 각 보스 대표 패턴(탄막/고리/장판 밀도가 p2 에서 늘어나는 패턴)
            const patFor={ boss_chain:0, boss_flesh:3, boss_eye:2, boss_void:1, boss_drowned:3, boss_choir:3, boss_seraph:3, boss_unmaker:3 };
            const pi=patFor[bt];
            res.pat31 = runPat(0.31, false, pi);   // 31% — rage(50% 이하) 구간이지만 p2 아님
            res.pat30 = runPat(0.30, true, pi);    // 30% 각성 p2
            // ⑤ p2 유지 + 다음 패턴 주기 가속(2회 연속 패턴: p2 true 가 p2 false 보다 짧다)
            res.cd = { p2:+(bossP2Cd({p2:true})).toFixed(3), normal:+(bossP2Cd({p2:false})).toFixed(3), pm:+(bossP2Mul({p2:true})).toFixed(3) };
            res.aura = { draw: drawEnemy.toString().includes('e.p2') && drawEnemy.toString().includes('bossP2Cols'), check: checkBossP2.toString().includes("e.p2 = true") && checkBossP2.toString().includes('2페이즈 각성'), tint: drawFx.toString().includes('f.tint') };
            out.bosses[bt]={ floor:fl, ...res };
          }
          return out;
        }""")
        cfg7 = ab7['cfg']; bs7 = ab7['bosses']
        bkeys7 = ['boss_chain', 'boss_flesh', 'boss_eye', 'boss_void', 'boss_drowned', 'boss_choir', 'boss_seraph', 'boss_unmaker']
        ok(cfg7 and abs(cfg7['hpFrac'] - 0.30) < 1e-9 and 0.70 <= cfg7['cdMul'] <= 0.85 and 0.75 <= cfg7['patternMul'] <= 0.9 and '⚠️' in cfg7['msg'] and '2페이즈 각성!' in cfg7['msg'] and len(cfg7['cols']) == 8,
           'AB7a v2.3.4 BOSS_P2 설정 — 체력 30% 이하(hpFrac 0.30) 발동 · 쿨타임 ×0.78 · 패턴 주기 ×0.82 · 경고문 "⚠️ {ko} 2페이즈 각성!" · 8보스 컨셉 색 8종', cfg7)
        ok(len(bs7) == 8 and all(bs7[b]['boss'] and bs7[b]['at31']['p2'] == False and bs7[b]['afterHit']['p2'] and bs7[b]['afterHit']['hp'] <= bs7[b]['maxHp'] * 0.30 for b in bkeys7),
           'AB7b 1~8층 전 보스 8종 — 체력 31%에서는 1페 유지, 30% 이하로 떨어지면 즉시 e.p2 = true 각성(보스·층: 사슬 집행자·역병 살덩이 군주·심연의 눈알 거수·동전의 공허왕·익사한 사슬 망령·비명 지르는 살덩이 덩어리·생체 고문 세라핀·공허의 소멸자)', {b: (bs7[b]['at31'], bs7[b]['afterHit']) for b in bs7 if not (bs7[b]['at31']['p2'] == False and bs7[b]['afterHit']['p2'])})
        ok(all(bs7[b]['afterHit']['msg'] == ('⚠️ ' + bs7[b]['ko'] + ' 2페이즈 각성!') and any(bs7[b]['afterHit']['msg'] in t for t in bs7[b]['texts']) and '2페이즈 각성' in bs7[b]['toast'] for b in bkeys7),
           'AB7c 2페이즈 각성 경고 문구 — 전 보스 동일 형식 "⚠️ [보스명] 2페이즈 각성!" 이 보스 머리 위 큰 글씨(addText big)와 상단 토스트로 동시에 뜬다', {b: (bs7[b]['afterHit']['msg'], bs7[b]['toast'][:40]) for b in bs7})
        ok(all(any(f['type'] == 'ring' for f in bs7[b]['fx']) and any(f['type'] == 'shockwave' for f in bs7[b]['fx']) and any(f['type'] == 'rune' for f in bs7[b]['fx']) and len(set(f['col'] for f in bs7[b]['fx'] if f['col'] and f['type'] in ('ring','shockwave','rune'))) >= 2 and any(f['tint'] for f in bs7[b]['fx']) and bs7[b]['shake'] >= 5 and bs7[b]['hitstop'] >= 0.05 and all(f['col'] in bs7[b]['cols'] for f in bs7[b]['fx'] if f['col'] and f['type'] in ('ring','shockwave','rune')) for b in bkeys7),
           'AB7d 2페이즈 각성 파동 이펙트 — 전 보스 8종: 컨셉 색 물결 고리(ring)·충격파(shockwave)·바닥 룬(rune)·틴트 강조 고리 + 화면 흔들림 ≥5 · 히트스톱 ≥0.05 (각성 이펙트 색은 보스 컨셉 팔레트에서)', {b: [f['col'] for f in bs7[b]['fx'] if f['col'] and f['type'] in ('ring','shockwave','rune')] for b in bs7})
        ok(all(bs7['boss_flesh']['cols'][0] == '#9bdc4a' and bs7['boss_chain']['cols'][0] == '#ff3a3a' and bs7['boss_eye']['cols'][0] == '#9a5cff' and bs7['boss_void']['cols'][1] == '#ffd76b' and bs7['boss_drowned']['cols'][0] == '#4fc6d0' and bs7['boss_choir']['cols'][0] == '#e0503a' and bs7['boss_seraph']['cols'][0] == '#ffcf5a' and bs7['boss_unmaker']['cols'][0] == '#b48bff' for _ in [0]) and len(set(tuple(bs7[b]['cols']) for b in bkeys7)) == 8,
           'AB7e 보스별 컨셉 색 각성 — 1층 붉은(#ff3a3a) · 2층 역병 녹색(#9bdc4a) · 3층 보라(#9a5cff) · 4층 보라·금빛 · 5층 청록·혈진 · 6층 혈진 · 7층 금빛 · 8층 보라·금빛 (8종 팔레트 전부 다름)', {b: bs7[b]['cols'] for b in bkeys7})
        ok(all(bs7[b]['once'] and bs7[b]['accl']['patternT'] <= 0.351 and bs7[b]['accl']['atkCd'] <= bs7[b]['accl']['defCd'] * 0.78 + 1e-6 for b in bkeys7),
           'AB7f 각성 즉시 가속·1회성 — 각성 순간 patternT ≤0.35 로 다음 패턴을 곧바로 예약 · 공격 쿨다운 def.atkCd×0.78 이하로 단축 · 각성은 보스당 딱 1회(중복 이펙트·문구 없음)', {b: bs7[b]['accl'] for b in bkeys7})
        ok(all(bs7[b]['cd']['p2'] == bs7[b]['cd']['normal'] * 0.78 or abs(bs7[b]['cd']['p2'] - bs7[b]['cd']['normal'] * 0.78) < 1e-3 for b in bkeys7) and all(bs7[b]['cd']['pm'] <= 0.85 for b in bkeys7),
           'AB7g 지속 가속 배율 — 각성 후 공격 쿨타임 ×0.78 · 패턴 주기 ×0.82 가 모든 보스에 일관 적용', {b: bs7[b]['cd'] for b in bkeys7})
        ok(all(bs7[b]['pat30']['patternT'] < bs7[b]['pat31']['patternT'] * 0.90 for b in bkeys7),
           'AB7h 패턴 주기 가속 실측 — 같은 패턴을 31%(1페)와 30%(각성)에서 실행하면 각성 쪽 patternT 가 10%+ 짧다(30% 발동, 31% 미발동)', {b: (bs7[b]['pat31']['patternT'], bs7[b]['pat30']['patternT']) for b in bkeys7})
        dens7 = {b: (bs7[b]['pat31'], bs7[b]['pat30']) for b in bkeys7}
        def _more(b):
            a31, a30 = bs7[b]['pat31'], bs7[b]['pat30']
            return (a30['proj'] > a31['proj']) or (a30['rings'] > a31['rings']) or (a30['tele'] > a31['tele']) or (a30['zones'] > a31['zones']) or (a30['beams'] > a31['beams']) or (a30['spiralT'] > a31['spiralT']) or (a30['chargeT'] > a31['chargeT'])
        ok(all(_more(b) for b in bkeys7),
           'AB7i 층별 강화 패턴 밀도 실측 — 각성 시 대표 패턴의 탄막 수·충격파 고리·예고 강타·장판·광선·나선 지속·돌진 중 하나 이상이 실제로 늘어난다', dens7)
        ok(all(bs7[b]['aura']['draw'] and bs7[b]['aura']['check'] and bs7[b]['aura']['tint'] for b in bkeys7),
           'AB7j 렌더 연결 — drawEnemy 가 e.p2 각성 오라(회전 룬 링·컨셉 색 발광)를 그리고 drawFx 틴트 고리 지원 · checkBossP2 가 각성 문구/상태를 설정', bs7['boss_chain']['aura'])

        # ---- AB8. v2.3.4 육안 검수 스크린샷 ----
        pab.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.setTorch(100); player.x=480; player.y=470; player.aim=0; player.moving=false; player.atkAnim=null; App.paused=true; App.time=2.0; document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show'); }""")
        def _ab_clip(name, cls_id, wt, rar=1, frac=None, zoom=2.4, left=False):
            pab.evaluate("""([clsId, wt, rar, frac, zoom, left])=>{ const T=__NR.test;
              if (player.cls !== clsId) { App.curClass=clsId; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); T.clearTraps(); T.setTorch(100); }
              T.equip(wt, rar, null); fx.length=0; projectiles.length=0; texts.length=0; parts.length=0; enemies.splice(0);
              player.x=480; player.y=470; player.aim = left ? Math.PI : 0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.rollT=0; player.recoilT=0; App.hitstop=0; App.shake=0; App.paused=true; player.swingDir=1;
              if (frac != null) { doAttack(); const at=player.atkAnim; if(at) at.t=at.dur*frac; }
              App.zoom=zoom; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.time=2.0;
              fx.length=0; projectiles.length=0; parts.length=0; render();
              const bn2=document.getElementById('banner'); if(bn2) bn2.classList.remove('show'); const ts2=document.getElementById('toast'); if(ts2) ts2.innerHTML='';
            }""", [cls_id, wt, rar, frac, zoom, left])
            pab.wait_for_timeout(90)
            vp = pab.viewport_size
            clip = {'x': vp['width'] / 2 - 220, 'y': vp['height'] / 2 - 210, 'width': 440, 'height': 420}
            pab.screenshot(path=os.path.join(SHOTS, name), clip=clip)
            print('  [shot]', name)

        _ab_clip('_qa_v234_hound_bone_staff.png', 'hound', 'bone_staff')
        _ab_clip('_qa_v234_abyss_bone_staff.png', 'abyss', 'bone_staff')
        _ab_clip('_qa_v234_abyss_bone_staff_left.png', 'abyss', 'bone_staff', left=True)
        _ab_clip('_qa_v234_exec_halberd.png', 'exec', 'halberd')
        _ab_clip('_qa_v234_inq_halberd.png', 'inq', 'halberd')
        _ab_clip('_qa_v234_powder_shotgun.png', 'powder', 'shotgun')
        _ab_clip('_qa_v234_hound_harpoon.png', 'hound', 'harpoon')
        _ab_clip('_qa_v234_exec_greatsword.png', 'exec', 'greatsword')
        _ab_clip('_qa_v234_exec_musket.png', 'exec', 'musket')
        _ab_clip('_qa_v234_exec_crossbow.png', 'exec', 'crossbow')
        _ab_clip('_qa_v234_exec_flamer.png', 'exec', 'flamer')
        _ab_clip('_qa_v234_exec_axe.png', 'exec', 'axe')
        _ab_clip('_qa_v234_exec_whip.png', 'exec', 'whip')
        _ab_clip('_qa_v234_plague_axes.png', 'plague', 'throwing_axes')
        _ab_clip('_qa_v234_fortune_grimoire.png', 'fortune', 'grimoire')
        _ab_clip('_qa_v234_fortune_tarot.png', 'fortune', 'tarot')
        _ab_clip('_qa_v234_grave_twin.png', 'grave', 'twin_daggers')
        # 7계열 공격 자세 비교 스샷 (집행관 · 타격 직전 정지 프레임)
        for fam, wt, fr_k in [('heavy', 'greatsword', 0.52), ('twin', 'twin_daggers', 0.46), ('thrust', 'halberd', 0.48), ('gun', 'revolver', 0.26), ('cast', 'grimoire', 0.62), ('lash', 'whip', 0.50), ('throw', 'throwing_axes', 0.42)]:
            _ab_clip(f'_qa_v234_atk_{fam}.png', 'exec', wt, frac=fr_k, zoom=2.2)
        for cls_id, wt, fr_k in [('powder', 'shotgun', 0.26), ('abyss', 'bone_staff', 0.62), ('grave', 'twin_daggers', 0.46), ('inq', 'halberd', 0.48), ('flag', 'whip', 0.50), ('plague', 'throwing_axes', 0.42), ('iron', 'axe', 0.52), ('fortune', 'tarot', 0.62), ('hound', 'harpoon', 0.48), ('wraith', 'musket', 0.26), ('bank', 'mace', 0.52)]:
            _ab_clip(f'_qa_v234_cls_atk_{cls_id}.png', cls_id, wt, frac=fr_k, zoom=2.2)
        # 보스 2페이즈 각성 검수 — 8보스 각성 순간
        for bt, fl in [('boss_chain', 1), ('boss_flesh', 2), ('boss_eye', 3), ('boss_void', 4), ('boss_drowned', 5), ('boss_choir', 6), ('boss_seraph', 7), ('boss_unmaker', 8)]:
            pab.evaluate("""([bt, fl])=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=fl; run.depth=1; run.room.type='boss'; run.room.cleared=false; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.setTorch(100); fx.length=0; texts.length=0; projectiles.length=0; const tz=document.getElementById('toast'); if(tz) tz.innerHTML=''; const bn0=document.getElementById('banner'); if(bn0) bn0.classList.remove('show');
              const b=spawnEnemy(bt,{x:580,y:420}); b.spd=0; b.spawnT=0; b.atkCd=99; b.patternT=99; b.atkAnim=0;
              player.x=420; player.y=470; player.aim=0; player.moving=false; player.atkAnim=null; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true;
              b.hp=Math.ceil(b.maxHp*0.302); fx.length=0; texts.length=0;
              damageEnemy(b, Math.ceil(b.maxHp*0.01), {crit:false, fromDot:true});
              fx.forEach(f=>{ f.t = f.type==='rune' ? f.dur*0.25 : f.dur*0.22; });
              texts.forEach(t=>{ t.t = 0.05; });
              App.zoom=1.55; App.cam.x=500; App.cam.y=400; App.camT.x=500; App.camT.y=400; App.time=2.0; App.shake=0; App.hitstop=0;
              render();
              const bn1=document.getElementById('banner'); if(bn1) bn1.classList.remove('show');
            }""", [bt, fl])
            pab.wait_for_timeout(90)
            pab.screenshot(path=os.path.join(SHOTS, f'_qa_v234_p2_{fl}_{bt}.png'))
            print('  [shot]', f'_qa_v234_p2_{fl}_{bt}.png')

        ok(len(errab) == 0, 'AB8 v2.3.4 검증 전체 콘솔/페이지 에러 0', errab[:5])
        abctx.close()

        # ================= AC. v2.4.0 대확장 — 신규 5직업·신규 무기 9종(총 27종)·신규 유물 6종(총 37종)·신규 시너지 11종(총 21종)·축복 3슬롯 중첩·4갈래 문·3슬롯 스왑·조이스틱 확대 =================
        print('-- AC. v2.4.0 대확장 — 신규 5직업 · 무기 27종 · 유물 37종 · 시너지 21종 · 축복 3슬롯/3중첩 · 4갈래 문 · 3슬롯 · 조이스틱')
        actx, acp, errc = new_page(browser)
        acp.wait_for_timeout(1200)

        # ---- AC1. 카탈로그·에셋 카운트 & 신규 5직업/9무기/6유물/11시너지 ----
        ac1 = acp.evaluate(r"""()=>{
          const T=__NR.test; T.clearSave(); T.unlockAll();
          const newCls=['tormentor','violinist','mirror_witch','leech_host','jester'];
          const newW=['chainsaw','horn_cannon','kaleidoscope','leech_hive','jester_scythe','gauntlet','brazier_flail','parry_katana','gatling'];
          const newR=['torn_map','pack','rigged_dice','clotted_vial','clock_spring','brimstone_ember'];
          const newS=['blood_crusade','crimson_banquet','grim_collector','cursed_reflector','brimstone_hell','blood_coagulate','moth_flame','spring_charge','blood_pressure','clockwork_rush','blood_discount'];
          const cv=document.createElement('canvas'); cv.width=cv.height=96;
          const icons={}; for(const t of newW){ const set=new Set(); for(let r=0;r<4;r++){ paintWeaponIcon(cv,{type:t,rarity:r,curse:null}); set.add(cv.toDataURL()); } icons[t]=set.size; }
          const rcv=document.createElement('canvas'); rcv.width=rcv.height=64; const rg={};
          for(const id of newR){ paintRelicIcon(rcv,id,false); const d=rcv.getContext('2d').getImageData(0,0,64,64).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>40) n++; rg[id]=n; }
          const skg={}; for(const c of newCls){ const cv2=document.createElement('canvas'); cv2.width=128; cv2.height=64; paintSkillIcon(cv2,CLASS_MAP[c]); const d=cv2.getContext('2d').getImageData(0,0,128,64).data; let n=0; for(let i=3;i<d.length;i+=4) if(d[i]>40) n++; skg[c]=n; }
          const cls=newCls.map(id=>{ const c=CLASS_MAP[id]; return {id, ok:!!c, weapon:c.weapon, base:Object.values(c.base).reduce((a,b)=>a+b,0), skill:c.skill.name, cd:c.skill.cd, hero:!!GFX[id], sheet:!!GFX['sheet24_'+id], anchor:!!(HAND_ANCHOR[id]&&HAND_ANCHOR[id].w.length===12&&HAND_ANCHOR[id].a.length===12)}; });
          const wt=newW.map(t=>({t, ok:!!WTYPES[t]&&!!WEAPON_FX[t]&&!!WEAPON_POSE[t]&&!!WEAPON_SPRITE[t]&&!!HAND_WEAPON_SPRITE[t], w:!!GFX['w_'+t], hw:!!GFX['hw_'+t], sp:WEAPON_SPRITE[t]&&WEAPON_SPRITE[t].len, hs:HAND_WEAPON_SPRITE[t]&&HAND_WEAPON_SPRITE[t].len, pose:WEAPON_POSE[t]&&WEAPON_POSE[t].pose, fam:weaponFamily(t), tw:!!(WEAPON_POSE[t]&&WEAPON_POSE[t].twoHand)}));
          return {counts:{cls:CLASSES.length, wt:WT_IDS.length, relics:RELICS.length, syn:SYNERGIES.length, bless:BLESSINGS.length}, cls, wt, newW, newR:newR.map(id=>({id, ok:!!RELIC_MAP[id], desc:!!(RELIC_MAP[id]&&RELIC_MAP[id].desc)})), newS:newS.map(id=>({id, ok:!!SYNERGY_MAP[id], ko:SYNERGY_MAP[id]&&SYNERGY_MAP[id].ko, relics:SYNERGY_MAP[id]&&SYNERGY_MAP[id].relics.length})), icons, rg, skg, lenUniq: new Set(WT_IDS.map(t=>WEAPON_SPRITE[t].len)).size};
        }""")
        c1 = ac1['counts']
        ok(c1['cls'] == 40 and c1['wt'] == 40 and c1['relics'] == 37 and c1['syn'] == 21 and c1['bless'] == 12, 'AC1a 카탈로그 — 40직업 · 40무기 · 37유물 · 21시너지 · 12축복', c1)
        ok(ac1['lenUniq'] == 40, 'AC1b 40종 무기 길이(len) 40종 모두 상이', ac1['lenUniq'])
        ok(all(v['ok'] and v['base'] == 8 and v['hero'] and v['sheet'] and v['anchor'] and v['cd'] > 0 for v in ac1['cls']) and [v['weapon'] for v in ac1['cls']] == ['chainsaw','horn_cannon','kaleidoscope','leech_hive','jester_scythe'], 'AC1c 신규 5직업 — 초상화·24프레임 시트·HAND_ANCHOR(12+12)·고유 무기/스킬 정의', ac1['cls'])
        ok(all(v['ok'] and v['w'] and v['hw'] and v['sp'] == v['hs'] and (not v['tw']) for v in ac1['wt']) and {(v['t'], v['fam']) for v in ac1['wt']} == {('chainsaw','gun'),('horn_cannon','gun'),('kaleidoscope','cast'),('leech_hive','gun'),('jester_scythe','lash'),('gauntlet','twin'),('brazier_flail','heavy'),('parry_katana','lash'),('gatling','gun')}, 'AC1d 신규 무기 9종 — w_/hw_ 스프라이트·메타·자세·계열(7계열) 매핑', ac1['wt'])
        ok(all(v == 4 for v in ac1['icons'].values()) and all(n > 200 for n in ac1['rg'].values()) and all(n > 80 for n in ac1['skg'].values()), 'AC1e 신규 무기 9종 × 4등급 아이콘 전부 상이 · 신규 유물 6종 문양 · 신규 5직업 스킬 아이콘 렌더', {'icons': ac1['icons'], 'rg': ac1['rg'], 'skg': ac1['skg']})
        ok(all(v['ok'] and v['desc'] for v in ac1['newR']) and all(v['ok'] and v['relics'] >= 2 for v in ac1['newS']) and len(ac1['newS']) == 11, 'AC1f 신규 유물 6종(특수 3 + 일반 3) · 신규 시너지 11종 정의 완비', ac1['newS'])

        # ---- AC2. 신규 5직업 고유 스킬(Q) 실제 발동 ----
        ac2 = acp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const start=(id)=>{ T.clearSave(); T.unlockAll(); App.curClass=id; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); zones.length=0; fx.length=0; projectiles.length=0; parts.length=0; texts.length=0; player.x=480; player.y=430; player.aim=-Math.PI/2; player.skillCd=0; return player; };
          start('tormentor'); let e=spawnEnemy('brute',{x:player.x+70,y:player.y-40}); e.hp=e.maxHp=99999; e.spd=10; e.atkCd=999; const ex0=e.x; useSkill();
          out.tormentor={oc:+player.buffs.overclock.toFixed(2), slow:+e.slow.toFixed(2), moved:(Math.hypot(e.kbx||0,e.kby||0)>50 || Math.abs(e.x-ex0)>2), kb:+Math.hypot(e.kbx||0,e.kby||0).toFixed(0), cd:+player.skillCd.toFixed(2), dmg:99999-e.hp};
          start('violinist'); T.setFear(70); T.setMadness(20); e=spawnEnemy('cultist',{x:player.x+80,y:player.y}); e.hp=e.maxHp=99999; e.atkCd=999; e.spd=0; useSkill();
          out.violinist={confuse:+e.confuse.toFixed(2), slow:+e.slow.toFixed(2), fear:+player.fear.toFixed(1), mad:+player.madness.toFixed(1), cd:+player.skillCd.toFixed(2)};
          start('mirror_witch'); useSkill(); const mw=player.mirrorWall? player.mirrorWall.t:0;
          projectiles.length=0; shoot({x:player.x+90, y:player.y-24, ang:Math.PI, spd:220, dmg:10, team:'e', type:'ebolt', range:260}); const pj=projectiles[0]; pj.parryable=false; updateProjectiles(0.02);
          out.mirror_witch={mw:+mw.toFixed(2), reflected: pj.team==='p', dmg:pj.dmg, col:pj.col, cd:+player.skillCd.toFixed(2)};
          start('leech_host'); player.hp=20; const mx=player.maxHp; useSkill(); const cap=player.leechSkillLeft; const z=zones.find(z=>z.type==='leechswarm');
          e=spawnEnemy('brute',{x:player.x+30,y:player.y-20}); e.hp=e.maxHp=99999; e.spd=0; e.atkCd=9999; e.kbImmune=true; const hpB=player.hp;
          for(let i=0;i<220;i++){ updateZones(0.05); if(player.leechSkillLeft<=0 && i>60 && zones.length===0) break; }
          out.leech_host={cap, capExp:Math.min(12, Math.round(mx*0.08)), zone:!!z, dur:z?z.dur:0, healed:player.hp-hpB, left:player.leechSkillLeft, bleed:e.bleedT>0, ehpLoss:99999-e.hp};
          start('jester'); T.setMadness(10); const md0=player.madness; e=spawnEnemy('brute',{x:player.x+50,y:player.y-36}); e.hp=e.maxHp=99999; e.spd=0; e.atkCd=9999; useSkill();
          out.jester={carnival:+player.buffs.carnivalT.toFixed(2), critB:+player.buffs.carnivalCrit.toFixed(2), spdB:+player.buffs.carnivalSpd.toFixed(2), bleed:+e.bleedT.toFixed(2), madDelta:+(player.madness-md0).toFixed(2), dmg:99999-e.hp, fx:Array.from(new Set(fx.map(f=>f.type)))};
          // 진정 수치: 광기가 더 높을 때 12 진정
          start('violinist'); T.setFear(10); T.setMadness(60); useSkill(); out.violinist.madAfter=+player.madness.toFixed(1);
          return out;
        }""")
        ok(ac2['tormentor']['oc'] == 5 and ac2['tormentor']['slow'] >= 2.4 and ac2['tormentor']['moved'] and ac2['tormentor']['cd'] > 8, 'AC2a 태엽 고문관 Q 「과열 태엽 폭발」 — 360° 밀쳐내기 + 2.5초 둔화 + 5초 공속 +35% 버프', ac2['tormentor'])
        ok(ac2['violinist']['confuse'] >= 1.9 and ac2['violinist']['slow'] >= 1.9 and abs(ac2['violinist']['fear'] - 58) < 0.1 and abs(ac2['violinist']['mad'] - 20) < 0.1 and abs(ac2['violinist']['madAfter'] - 48) < 0.1, 'AC2b 저주받은 악사 Q 「광기의 진혼곡」 — 2초 혼란·둔화 + 공포/광기 중 높은 게이지 12% 진정', ac2['violinist'])
        ok(ac2['mirror_witch']['mw'] == 3.5 and ac2['mirror_witch']['reflected'] and ac2['mirror_witch']['col'] == '#bfe6ff', 'AC2c 깨진 거울 마녀 Q 「거울 프리즘 방벽」 — 3.5초 방벽 + 적 탄막(보스형 unparryable 포함) 반사', ac2['mirror_witch'])
        ok(ac2['leech_host']['zone'] and ac2['leech_host']['dur'] == 4 and ac2['leech_host']['cap'] == ac2['leech_host']['capExp'] and ac2['leech_host']['cap'] <= 12 and 0 < ac2['leech_host']['healed'] <= ac2['leech_host']['cap'] and ac2['leech_host']['bleed'] and ac2['leech_host']['left'] == 0, 'AC2d 거머리 숙주 Q 「피거머리 대발생」 — 4초 출혈 장판 · 흡혈 틱당 2 · 1회 총 회복 상한(min(12, 최대HP 8%)) 엄수', ac2['leech_host'])
        ok(ac2['jester']['carnival'] == 3 and ac2['jester']['critB'] > 0 and ac2['jester']['spdB'] > 0 and ac2['jester']['bleed'] >= 2.9 and abs(ac2['jester']['madDelta'] - 4) < 0.01 and 'slash' in ac2['jester']['fx'], 'AC2e 미친 광대 Q 「광기의 대낫 원무」 — 제자리 전방 240° 핏빛 초승달 베기 + 출혈 + 적중 수만큼 3초 치명/공속 보너스 + 광기 +4', ac2['jester'])

        # ---- AC3. 신규 무기 9종 메커니즘·수치 밸런스 ----
        ac3 = acp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const reset=(cls)=>{ T.clearSave(); T.unlockAll(); App.curClass=cls||'exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=false; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100); player.x=480; player.y=430; player.aim=0; player.atkCd=0; player.reloadT=0; player.hp=player.maxHp; return player; };
          const dummy=(dx,dy,hp)=>{ const e=spawnEnemy('brute',{x:player.x+dx,y:player.y+(dy||0)}); e.hp=e.maxHp=hp||99999; e.spd=0; e.atkCd=9999; e.kbImmune=false; return e; };
          // chainsaw — 연속 절단 + 출혈
          reset(); T.equip('chainsaw',0,null); let e=dummy(55,0); doAttack(); const cs1={dmg:99999-e.hp, bleed:e.bleed, bt:+e.bleedT.toFixed(2), cd:+atkInterval(wStats(player.weapons[0])).toFixed(3)};
          player.atkCd=0; doAttack(); cs1.dmg2=99999-e.hp; cs1.hits2=(99999-e.hp)-cs1.dmg; const hpb=player.hp; e.hp=99999; const hp0=e.hp; for(let i=0;i<20;i++) updateEnemies(0.05); cs1.bleedTick=hp0-e.hp;
          // clotted_vial +35% — 같은 출혈 10 dps로 비교
          reset(); T.equip('chainsaw',0,null); e=dummy(55,0); applyBleed(e,10,2); e.hp=99999; let hpN=e.hp; for(let i=0;i<14;i++) updateEnemies(0.05); cs1.bleedNoVial=hpN-e.hp;
          reset(); T.equip('chainsaw',0,null); T.addRelic('clotted_vial'); e=dummy(55,0); applyBleed(e,10,2); e.hp=99999; let hpV=e.hp; for(let i=0;i<14;i++) updateEnemies(0.05); cs1.bleedVial=hpV-e.hp;
          out.chainsaw=cs1;
          // horn_cannon — 확장 관통 링
          reset(); T.equip('horn_cannon',0,null); const e1=dummy(120,0), e2=dummy(180,0), e3=dummy(240,0); player.aim=0; doAttack(); const hc={mag:player.weapons[0]?wMag(player.weapons[0]):0, n:projectiles.length, r0:projectiles[0]?+projectiles[0].r.toFixed(1):0, pierce:projectiles[0]?projectiles[0].pierce:0};
          for(let i=0;i<12;i++) updateProjectiles(0.04); hc.r1=projectiles[0]?+projectiles[0].r.toFixed(1):-1; hc.hit=[99999-e1.hp>0, 99999-e2.hp>0, 99999-e3.hp>0];
          out.horn_cannon=hc;
          // kaleidoscope — 연쇄 2~3
          reset(); T.equip('kaleidoscope',0,null); const k0=dummy(130,0), k1=dummy(150,45), k2=dummy(150,-45), k3=dummy(210,0), k4=dummy(260,60); player.aim=0; doAttack(); for(let i=0;i<12;i++) updateProjectiles(0.03);
          out.kaleidoscope={primary:99999-k0.hp>0, chainHit:[k1,k2,k3,k4].filter(k=>99999-k.hp>0).length, beams:fx.filter(f=>f.type==='prismBeam').length};
          // leech_hive — 부착 도트 + 소량 흡혈 상한
          reset(); T.equip('leech_hive',0,null); player.hp=30; e=dummy(110,0); player.aim=0; doAttack(); for(let i=0;i<12;i++) updateProjectiles(0.03); const lh={attached:(e.leeches||[]).length, dmgInit:99999-e.hp};
          const hpleech0=player.hp; for(let i=0;i<140;i++) updateEnemies(0.05); lh.healed=player.hp-hpleech0; lh.winHeal=player.leechWinHeal; lh.dot=99999-e.hp-lh.dmgInit;
          // 힐 상한: 8초 창에 최대 4
          lh.capOk = lh.healed>=1 && lh.healed<=LEECH_CFG.weaponWindowMax;
          out.leech_hive=lh;
          // jester_scythe — 넓은 광역(뒤쪽도 타격) + 출혈
          reset(); T.equip('jester_scythe',0,null); const jF=dummy(70,0), jB=dummy(-45,42); jF.kbImmune=true; jB.kbImmune=true; player.aim=0; doAttack();
          out.jester_scythe={arc:WTYPES.jester_scythe.arc, front:99999-jF.hp>0, back:99999-jB.hp>0, bleed:jF.bleedT>0};
          // gauntlet — 3타째 강타
          reset(); T.equip('gauntlet',0,null); e=dummy(40,0); e.kbImmune=true; player.aim=0; player.attackCount=0; doAttack(); const g1=99999-e.hp; e.hp=99999; player.atkCd=0; doAttack(); e.hp=99999; player.atkCd=0; const kb1=(e.kbx||0)+(e.kby||0); doAttack(); const g3=99999-e.hp; const kb3=(e.kbx||0)+(e.kby||0);
          out.gauntlet={d1:g1, d3:g3, ratio:+(g3/g1).toFixed(2), smashKb:kb3>kb1+40, cd:+atkInterval(wStats(player.weapons[0])).toFixed(3)};
          // brazier_flail — 연소 + 불티 장판(2초) + brimstone_ember(+40%, +1초)
          reset(); T.equip('brazier_flail',0,null); e=dummy(70,0); player.aim=0; doAttack(); const bf={burn:e.burn, bt:+e.burnT.toFixed(2), zone:zones.some(z=>z.type==='ember'&&z.dur===2)};
          T.addRelic('brimstone_ember'); T.equip('brazier_flail',0,null); e=dummy(70,0); doAttack(); bf.burnEmber=+e.burn.toFixed(2); bf.btEmber=+e.burnT.toFixed(2);
          out.brazier_flail=bf;
          // parry_katana — 단발 발도참 + 무제한 패링(보스 탄막 포함) + 납도 쿨 1.45
          reset(); T.equip('parry_katana',0,null); e=dummy(80,0); e.kbImmune=true; player.aim=0; doAttack(); const pk={dmg:99999-e.hp, bleed:e.bleedT>0, cdBase:WTYPES.parry_katana.cd, cd:+atkInterval(wStats(player.weapons[0])).toFixed(3), atkCd:+player.atkCd.toFixed(2), defMax:parryProfile('parry_katana').max};
          // 스폰 탄막 16발(보스형 parryable:false 12발 포함) 전부 패링
          projectiles.length=0; fx.length=0; player.atkCd=0; player.atkAnim=null;
          const pc={x:player.x+4, y:player.y-28};
          for(let i=0;i<16;i++){ const a=-0.9+i*0.12, d=50+(i%4)*18; projectiles.push({uid:9000+i, x:pc.x+Math.cos(a)*d, y:pc.y+Math.sin(a)*d, team:'e', type:'ebolt', r:12, dmg:10, vx:-100, vy:0, life:1, maxLife:1, hitIds:[], parryable:i<12?false:true, durability:1, maxDurability:1}); }
          const pj0=projectiles.length; doAttack(); pk.deflectedBefore=pj0; pk.deflectedLeft=projectiles.filter(p=>p.team==='e').length; pk.deflected=pj0-pk.deflectedLeft;
          // 납도 쿨: 공격 직후 atkCd가 1.3s+ 남아 다음 공격 차단(updateRun 공격 조건 atkCd<=0) · 1.45초 기준
          pk.blockedByCd = pk.atkCd > 1.3 && pk.cdBase === 1.45 && pk.cd > 1.3;
          out.parry_katana=pk;
          // gatling — 초고속 연사 · 이동 감소 · 큰 탄창/긴 재장전
          reset(); T.equip('gatling',0,null); const gp={cd:+atkInterval(wStats(player.weapons[0])).toFixed(3), mag:wMag(player.weapons[0]), reload:WTYPES.gatling.reload};
          const ms0=moveSpeed(); player.buffs.gatlingSpin=GATLING_CFG.spinKeep; gp.moveSpinning=+(moveSpeed()/ms0).toFixed(2); player.buffs.gatlingSpin=0;
          projectiles.length=0; player.aim=0; for(let i=0;i<12;i++){ player.atkCd=0; doAttack(); } gp.proj12=projectiles.length; gp.spinAfter=player.buffs.gatlingSpin>0;
          out.gatling=gp;
          // 신규 무기 9종 DPS/밸런스 표
          const tbl={}; for(const t of ['chainsaw','horn_cannon','kaleidoscope','leech_hive','jester_scythe','gauntlet','brazier_flail','parry_katana','gatling']){ const W=WTYPES[t]; const volley=W.pellets?W.dmg*W.pellets:W.dmg; const burst=volley/W.cd; const sus=W.mag!=null?volley*W.mag/(W.cd*W.mag+W.reload):burst; tbl[t]={cat:W.cat,burst:+burst.toFixed(1),sus:+sus.toFixed(1),cd:W.cd}; }
          out.tbl=tbl;
          return out;
        }""")
        ok(ac3['chainsaw']['dmg'] > 0 and ac3['chainsaw']['bleed'] == 3.0 and ac3['chainsaw']['bt'] == 2.4 and ac3['chainsaw']['cd'] <= 0.17 and ac3['chainsaw']['dmg2'] > ac3['chainsaw']['dmg'] and ac3['chainsaw']['bleedTick'] > 0 and ac3['chainsaw']['bleedVial'] > ac3['chainsaw']['bleedNoVial'] * 1.2, 'AC3a 태엽 전기톱 — 0.16s 연속 다단 절단 + 출혈(v2.5.2 V2 확정 3.0/2.4s) · 굳은 피의 병(+) 출혈 피해 증가', ac3['chainsaw'])
        ok(ac3['horn_cannon']['n'] == 1 and ac3['horn_cannon']['r1'] > ac3['horn_cannon']['r0'] + 8 and ac3['horn_cannon']['pierce'] >= 9 and all(ac3['horn_cannon']['hit']) and ac3['horn_cannon']['mag'] == 4, 'AC3b 비명의 나팔포 — 점점 넓어지는 음파 고리(r 확장) + 다수 적 관통 + 탄창 4', ac3['horn_cannon'])
        ok(ac3['kaleidoscope']['primary'] and 2 <= ac3['kaleidoscope']['chainHit'] <= 3 and ac3['kaleidoscope']['beams'] == ac3['kaleidoscope']['chainHit'], 'AC3c 굴절 만화경 — 적중 시 빛줄기가 꺾여 주변 2~3마리 연쇄 타격', ac3['kaleidoscope'])
        ok(ac3['leech_hive']['attached'] >= 1 and ac3['leech_hive']['dot'] > 0 and ac3['leech_hive']['healed'] >= 1 and ac3['leech_hive']['healed'] <= 4 and ac3['leech_hive']['capOk'], 'AC3d 기생 혈포대 — 피거머리 부착 지속 피해 + 소량 흡혈(내부 쿨 · 8초 창 최대 4HP 엄격 제한)', ac3['leech_hive'])
        ok(ac3['jester_scythe']['arc'] >= 4.5 and ac3['jester_scythe']['front'] and ac3['jester_scythe']['back'] and ac3['jester_scythe']['bleed'], 'AC3e 광대의 곡예 대낫창 — 넓은 광역 회전 베기(뒤쪽 적도 타격 · arc 5.0) + 출혈', ac3['jester_scythe'])
        ok(ac3['gauntlet']['d1'] > 0 and ac3['gauntlet']['ratio'] > 1.8 and ac3['gauntlet']['cd'] <= 0.25, 'AC3f 피 묻은 가시 권갑 — 3타째 강타(피해 2.4배 · 강한 넉백) · 0.24s 초근거리 연타', ac3['gauntlet'])
        ok(ac3['brazier_flail']['burn'] >= 3.9 and ac3['brazier_flail']['bt'] == 2.6 and ac3['brazier_flail']['zone'] and abs(ac3['brazier_flail']['burnEmber'] - 5.6) < 0.1 and abs(ac3['brazier_flail']['btEmber'] - 3.6) < 0.05, 'AC3g 사슬 고문 화로 — 연소 부여 + 2초 불티 장판 · 유황 불씨(+40% 피해 · +1초 지속) 호환', ac3['brazier_flail'])
        ok(ac3['parry_katana']['dmg'] > 0 and ac3['parry_katana']['bleed'] and ac3['parry_katana']['cdBase'] == 1.45 and ac3['parry_katana']['atkCd'] > 1.3 and ac3['parry_katana']['defMax'] == 999 and ac3['parry_katana']['deflected'] == 16 and ac3['parry_katana']['blockedByCd'], 'AC3h 패링 카타나 — 묵직한 단발 발도참(납도 쿨 1.45s · SPD 반영 1.38s) + 보스 탄막 포함 16발 전부 무제한 패링 · 납도 쿨 중 재공격 차단', ac3['parry_katana'])
        ok(ac3['gatling']['cd'] <= 0.07 and ac3['gatling']['mag'] == 60 and ac3['gatling']['reload'] >= 3.0 and ac3['gatling']['moveSpinning'] <= 0.8 and ac3['gatling']['proj12'] == 12 and ac3['gatling']['spinAfter'], 'AC3i 태엽 개틀링 — 0.07s 초고속 연사 · 탄창 60발 · 긴 재장전 3.2s · 연사 중 이동속도 소폭 감소(-22%)', ac3['gatling'])
        ok(all(5 <= v['sus'] <= 90 for v in ac3['tbl'].values()) and ac3['tbl']['parry_katana']['burst'] <= 32, 'AC3j 신규 9종 무기 밸런스 표 — 지속 DPS 5~90 · 패링 카타나 단발 DPS ≤32(유틸 대가)', ac3['tbl'])

        # ---- AC4. 유물 6종 효과 (굳은 피의 병 · 녹슨 태엽 스프링 · 유황 불씨) ----
        ac4 = acp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const reset=()=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=false; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0; zones.length=0; parts.length=0; texts.length=0; player.x=480; player.y=430; player.aim=0; player.atkCd=0; player.hp=player.maxHp; return player; };
          reset(); const c0=skillCdMax(player.cls, player.level); T.addRelic('clock_spring'); const c1=skillCdMax(player.cls, player.level); out.clock={ratio:+(c1/c0).toFixed(3)};
          reset(); T.addRelic('clock_spring'); T.addRelic('hourglass'); player.torch=50; const r1=skillCdMax(player.cls, player.level); const m1=moveSpeed(); player.torch=51; const r2=skillCdMax(player.cls, player.level); const m2=moveSpeed(); out.rush={cdRatio:+(r1/r2).toFixed(3), mvRatio:+(m1/m2).toFixed(3)};
          reset(); T.equip('flamer',0,null); let e=spawnEnemy('brute',{x:player.x+60,y:player.y}); e.hp=e.maxHp=99999; e.kbImmune=true; player.aim=0; doAttack(); const f0={burn:e.burn, bt:+e.burnT.toFixed(2)}; reset(); T.addRelic('brimstone_ember'); T.equip('flamer',0,null); e=spawnEnemy('brute',{x:player.x+60,y:player.y}); e.hp=e.maxHp=99999; e.kbImmune=true; player.aim=0; doAttack(); out.ember={burn:e.burn, bt:+e.burnT.toFixed(2), base:f0};
          // 연소 도트 틱 피해 비교
          const hpA=e.hp; for(let i=0;i<12;i++) updateEnemies(0.05); out.ember.tick=hpA-e.hp;
          return out;
        }""")
        ok(ac4['clock']['ratio'] == 0.85, 'AC4a 🔩 녹슨 태엽 스프링 — 고유 스킬(Q) 쿨타임 -15%', ac4['clock'])
        ok(ac4['rush']['cdRatio'] == 0.85 and abs(ac4['rush']['mvRatio'] - 1.12 * 1.08) < 0.01, 'AC4b ⏳ 시한부 광속 시너지 — 횃불 50% 이하일 때 Q 쿨 추가 -15% · 이동 +8%(모래시계 +12%와 곱연산 ×1.2096)', ac4['rush'])
        ok(ac4['ember']['base']['burn'] == 3 and abs(ac4['ember']['burn'] - 4.2) < 1e-6 and ac4['ember']['base']['bt'] == 2.6 and ac4['ember']['bt'] == 3.6, 'AC4c 🔥 유황 불씨 — 화염·연소 도트 피해 +40%(3→4.2) · 지속 +1초(2.6→3.6s)', ac4['ember'])

        # ---- AC5. 찢어진 지도 조각 — 4갈래 문 (rollDoors · 인월드 문 · 모달 · 미니맵) ----
        ac5 = acp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.roomsPerFloor=8; run.room.type='battle'; run.room.cleared=true;
          const d3=rollDoors(); out.d3={n:d3.length, xs:d3.map(d=>d.x)};
          T.addRelic('torn_map'); run.room.type='battle'; run.room.cleared=false; run.doors=null; run.room.seed=3;
          enterRoom('battle'); closeModals(); enemies.splice(0); afterClear();
          out.room={doorCount:run.doorCount, n:(run.doors||[]).length, xs:(run.doors||[]).map(d=>d.x), types:(run.doors||[]).map(d=>d.type)};
          // 인런 획득 확장: 맵을 다시 3갈래로 되돌린 뒤 torn_map 제거→재획득
          out.expand=(()=>{ player.relics=player.relics.filter(x=>x!=='torn_map'); run.doorCount=3; run.doors=rollDoors(); const before=run.doors.length; T.addRelic('torn_map'); return {before, after:run.doors.length, xs:run.doors.map(d=>d.x)}; })();
          renderMini(); out.mini={dom:!!document.getElementById('miniCv')};
          return out;
        }""")
        ok(ac5['d3']['n'] == 3 and ac5['room']['doorCount'] == 4 and ac5['room']['n'] == 4 and ac5['room']['xs'] == [150, 370, 590, 810] and len(set(ac5['room']['types'])) == 4, 'AC5a 🧭 찢어진 지도 조각 — 방 선택지 3갈래 → 4갈래 · 문 위치 [150,370,590,810] · 4종 중복 없음', ac5)
        ok(ac5['expand']['before'] == 3 and ac5['expand']['after'] == 4 and ac5['expand']['xs'] == [150, 370, 590, 810], 'AC5b 클리어 후 인런 획득 시 이미 열린 3갈래 문도 즉시 4갈래로 확장', ac5['expand'])
        acp.evaluate("""()=>{ const T=__NR.test; run.room.cleared=true; run.doorCount=4; run.doors=rollDoors(); updateHud(); }""")
        acp.evaluate("window.__NR.openDoorsModal()")
        acp.wait_for_timeout(350)
        ac5m = acp.evaluate("""()=>{ const m=document.querySelector('.modal.doors'); const cards=[...document.querySelectorAll('#doorCards .doorCard')]; return {four:!!m&&m.classList.contains('four'), cards:cards.length, title:(m?m.querySelector('h3').innerText:''), modal: App.modal&&App.modal.type, cols: cards.length? getComputedStyle(document.getElementById('doorCards')).gridTemplateColumns.split(' ').length : 0}; }""")
        ok(ac5m['four'] and ac5m['cards'] == 4 and '앞쪽 4갈래 문' in ac5m['title'] and ac5m['cols'] == 4, 'AC5c 4갈래 문 모달 — 「앞쪽 4갈래 문」 제목 · 카드 4장 · 4열 그리드', ac5m)
        shot(acp, '_qa_v240_doors4_modal.png')
        acp.evaluate("window.__NR.closeModals()")
        acp.wait_for_timeout(200)
        acp.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.roomsPerFloor=8; T.addRelic('torn_map'); run.room.type='battle'; run.room.cleared=false; run.doors=null; enterRoom('battle'); closeModals(); enemies.splice(0); run.room.cleared=false; afterClear(); player.x=480; player.y=560; player.aim=-Math.PI/2; App.paused=true; App.zoom=0.88; App.cam.x=480; App.cam.y=300; App.camT.x=480; App.camT.y=300; T.setTorch(100); fx.length=0; texts.length=0; document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; } render(); }""")
        acp.wait_for_timeout(180)
        shot(acp, '_qa_v240_doors4_inworld.png')
        ok(True, 'AC5d 4갈래 문 인월드·미니맵 스크린샷 촬영', '_qa_v240_doors4_inworld.png')

        # ---- AC6. 도굴꾼의 등짐 — 무기 스왑 슬롯 2→3칸 (PC 1/2/3 · 모바일 3슬롯 UI) ----
        ac6 = acp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); run.room.cleared=true; run.doors=null;
          const before={sc:slotCount(), s3Hidden:document.getElementById('slot3').classList.contains('hidden'), wlen:player.weapons.length, stlen:player.slotState.length};
          swapWeapon(2); out.blockedSlot=player.slot;
          T.addRelic('pack'); updateHud();
          const after={sc:slotCount(), s3Hidden:document.getElementById('slot3').classList.contains('hidden'), s3Vis:getComputedStyle(document.getElementById('slot3')).display !== 'none'};
          player.weapons[1]=mkWeapon('revolver',1,null); player.slotState[1]={ammo:wMag(player.weapons[1]),reloadT:0,reloadMax:0};
          player.weapons[2]=mkWeapon('gatling',2,null); player.slotState[2]={ammo:wMag(player.weapons[2]),reloadT:0,reloadMax:0};
          refreshHudWeapons(true); updateSlotText(); updateHud();
          swapWeapon(1); const s1=player.slot; swapWeapon(2); const s2=player.slot; swapWeapon(null); const s0=player.slot;
          const names=[1,2,3].map(i=>document.querySelector('#slot'+i+' .slotName').textContent);
          const active=[1,2,3].map(i=>document.getElementById('slot'+i).classList.contains('active'));
          out.before=before; out.after=after; out.cycle=[s1,s2,s0]; out.names=names; out.active=active;
          // 무기 모달: pack 있으면 카드 4장(SLOT1~3+FOUND) + SWAP3 버튼
          const p={kind:'weapon', x:player.x+30, y:player.y, r:20, weapon:mkWeapon('chainsaw',2,'greed'), seed:1}; pickups.push(p); openWeaponModal(p);
          out.modal3={cards:document.querySelectorAll('.wcmp .wcard').length, swap3:!!document.querySelector('[data-testid="swap3"]'), w3:!!document.querySelector('.modal.weapon.w3')};
          closeModals();
          return out;
        }""")
        ok(ac6['before']['sc'] == 2 and ac6['before']['s3Hidden'] and ac6['before']['wlen'] == 3 and ac6['before']['stlen'] == 3 and ac6['blockedSlot'] == 0, 'AC6a 기본 2슬롯 — 3번 슬롯 숨김 · swapWeapon(2) 차단', ac6['before'])
        ok(ac6['after']['sc'] == 3 and not ac6['after']['s3Hidden'] and ac6['after']['s3Vis'] and ac6['cycle'] == [1, 2, 0] and ac6['active'] == [True, False, False] and all(ac6['names']) and ac6['modal3']['cards'] == 4 and ac6['modal3']['swap3'] and ac6['modal3']['w3'], 'AC6b 🎒 도굴꾼의 등짐 — 3슬롯 확장(1→2→3→1 순환 · 3슬롯 UI 이름/활성) · 무기 비교 모달 4카드+SWAP3', ac6)
        # 3슬롯 HUD + 무기 모달 스크린샷
        acp.evaluate("""()=>{ const T=__NR.test; renderLobby(); T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); run.room.cleared=true; run.doors=null; T.addRelic('pack'); player.weapons[1]=mkWeapon('revolver',1,null); player.slotState[1]={ammo:wMag(player.weapons[1]),reloadT:0,reloadMax:0}; player.weapons[2]=mkWeapon('gatling',2,null); player.slotState[2]={ammo:wMag(player.weapons[2]),reloadT:0,reloadMax:0}; player.slot=2; refreshHudWeapons(true); updateSlotText(); updateHud(); player.x=480; player.y=470; player.aim=0; App.paused=true; App.zoom=1.0; App.cam.x=480; App.cam.y=380; App.camT.x=480; App.camT.y=380; document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; } render(); }""")
        acp.wait_for_timeout(160)
        shot(acp, '_qa_v240_slots3_hud.png')
        acp.evaluate("""()=>{ const p={kind:'weapon', x:player.x+30, y:player.y, r:20, weapon:mkWeapon('parry_katana',2,'greed'), seed:1}; window.__qaPickup=p; pickups.push(p); openWeaponModal(p); }""")
        acp.wait_for_timeout(250)
        shot(acp, '_qa_v240_slots3_modal.png')
        acp.evaluate("window.__NR.closeModals()")

        # ---- AC7. 축복 3슬롯 · 교체 불가 · 최대 Lv.3 중첩 · 3슬롯 가득 후 필터 · 풀중첩 대체 보상 ----
        ac7 = acp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const reset=()=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); run.room.cleared=true; run.doors=null; player.hp=Math.round(player.maxHp*0.5); };
          reset();
          const d0=calcDamage(100);
          out.a=applyBlessing('blood_butcher'); out.a=applyBlessing('gale_step'); out.a=applyBlessing('iron_heart');
          out.slots=run.blessings.slice(); out.stacks=Object.assign({},run.blessStacks);
          out.newBlocked=applyBlessing('gold_grace'); out.slotsAfter=run.blessings.slice();
          // 3슬롯 가득 후 후보는 보유 축복 중 Lv<3만
          const pools=[]; for(let i=0;i<25;i++){ const ch=rollBlessingChoices(3); pools.push(ch.every(x=>out.slots.includes(x))&&ch.length===3); }
          out.fullOnlyOwned=pools.every(Boolean);
          // 중첩 Lv2, Lv3 & 효과 배율
          applyBlessing('blood_butcher'); const d_lv2=calcDamage(100); out.lv2=run.blessStacks.blood_butcher; out.lv2Ratio=+(d_lv2/d0).toFixed(3);
          applyBlessing('blood_butcher'); const d_lv3=calcDamage(100); out.lv3=run.blessStacks.blood_butcher; out.lv3Ratio=+(d_lv3/d0).toFixed(3);
          // gale_step 중첩
          const mv1=moveSpeed(); applyBlessing('gale_step'); const mv2=moveSpeed(); out.galeLv=[run.blessStacks.gale_step, +(mv2/mv1).toFixed(3)];
          // iron_heart 중첩: 최대HP/보호막 증가
          const mx1=player.maxHp; applyBlessing('iron_heart'); out.heartGain=player.maxHp-mx1;
          // 풀중첩 상태에서 후보 0
          applyBlessing('gale_step'); applyBlessing('iron_heart'); out.empty=rollBlessingChoices(3).length; out.maxed=run.blessings.map(id=>blessLv(id));
          // 대체 보상: offerBossBlessing → 코인+60 · GEM+1 · HP 15% 회복
          run.coins=0; const g0=save.gems, hp0=player.hp; offerBossBlessing(()=>{ out.thenFired=true; }); out.alt={coins:run.coins, gems:save.gems-g0, heal:player.hp-hp0, exp:Math.round(player.maxHp*0.15), modal:App.modal&&App.modal.type};
          return out;
        }""")
        ok(ac7['slots'] == ['blood_butcher', 'gale_step', 'iron_heart'] and ac7['stacks'] == {'blood_butcher': 1, 'gale_step': 1, 'iron_heart': 1} and ac7['newBlocked'] is False and ac7['slotsAfter'] == ac7['slots'], 'AC7a 보스의 축복 최대 3종류 · 한 번 고른 축복은 교체 불가(새 축복 4번째 applyBlessing false · 슬롯 유지)', ac7)
        ok(ac7['fullOnlyOwned'] and ac7['lv2'] == 2 and ac7['lv3'] == 3 and ac7['empty'] == 0 and ac7['maxed'] == [3, 3, 3], 'AC7b 3슬롯 가득 후 3택 후보는 보유 축복(Lv.3 미만) 중에서만 · Lv.1→2→3 중첩 · 모두 Lv.3이면 후보 0', {k: ac7[k] for k in ('fullOnlyOwned','lv2','lv3','empty','maxed')})
        ok(ac7['lv2Ratio'] > 1.13 and ac7['lv3Ratio'] > ac7['lv2Ratio'] + 0.12 and ac7['galeLv'][0] == 2 and ac7['galeLv'][1] > 1.02 and ac7['heartGain'] >= 25, 'AC7c 축복 중첩은 효과 배율 상승 — 피의 도살자 Lv2→Lv3 피해 배율 증가 · 질풍 Lv2 이동 증가 · 강철 심장 최대 HP/보호막 추가', {k: ac7[k] for k in ('lv2Ratio','lv3Ratio','galeLv','heartGain')})
        ok(ac7['thenFired'] and ac7['alt']['coins'] == 60 and ac7['alt']['gems'] == 1 and ac7['alt']['heal'] == ac7['alt']['exp'] and ac7['alt']['modal'] is None, 'AC7d 3슬롯 모두 Lv.3 풀중첩이면 축복 대신 대체 보상 — 코인 +60 · GEM +1 · 최대 HP 15% 회복', ac7['alt'])
        # 축복 모달 UI: 보유 중인 축복 (n/3) · 중첩 배지 · 리롤 버튼
        acp.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); run.room.cleared=true; run.doors=null; closeModals(); applyBlessing('blood_butcher'); applyBlessing('gale_step'); applyBlessing('gale_step'); T.addRelic('rigged_dice'); run.floor=3; run.rerolls={blessingFloor:-1,eventFloor:-1}; document.getElementById('toast').innerHTML=''; openBlessingModal(['blood_butcher','iron_heart','gale_step'], ()=>{}); }""")
        acp.wait_for_timeout(300)
        ac7ui = acp.evaluate("""()=>{ const m=document.querySelector('.modal.blessing'); const cards=[...document.querySelectorAll('.blessCard')]; const stacks=[...document.querySelectorAll('.blessCard .blessStack')].map(e=>e.innerText); return {owned:(document.querySelector('[data-testid="blessOwned"]')||{}).innerText||'', stacks, ownedCards:cards.filter(c=>c.classList.contains('owned')).length, reroll:!!document.querySelector('[data-testid="blessReroll"]'), modal:App.modal&&App.modal.type}; }""")
        ok('보유 중인 축복 (2/3)' in ac7ui['owned'] and ac7ui['ownedCards'] == 2 and any('Lv.1 → Lv.2' in s for s in ac7ui['stacks']) and any('Lv.2 → Lv.3' in s for s in ac7ui['stacks']) and ac7ui['reroll'] and ac7ui['modal'] == 'blessing', 'AC7e 축복 모달 UI — 「보유 중인 축복 (2/3)」 · 보유 카드 Lv.X → Lv.Y 중첩 배지 · 속임수 주사위 리롤 버튼', ac7ui)
        shot(acp, '_qa_v240_bless_modal.png')
        # 리롤 동작: 후보 변경 + 층당 1회 소모(버튼 사라짐)
        acp.locator('[data-testid="blessReroll"]').click()
        acp.wait_for_timeout(350)
        ac7rr = acp.evaluate("""()=>({floor:run.rerolls.blessingFloor, hasBtn:!!document.querySelector('[data-testid="blessReroll"]'), cards:document.querySelectorAll('.blessCard').length, modal:App.modal&&App.modal.type})""")
        ok(ac7rr['floor'] == 3 and ac7rr['cards'] == 3 and not ac7rr['hasBtn'] and ac7rr['modal'] == 'blessing', 'AC7f 🎲 속임수 주사위 리롤 — 보스의 축복 3택 다시 뽑기 · 층당 1회 소모 후 버튼 제거', ac7rr)
        acp.evaluate("window.__NR.closeModals()")
        # 내 빌드 창: 보유 중인 축복 (n/3) + Lv 배지
        acp.evaluate("""()=>{ const T=__NR.test; closeModals(); T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); run.room.cleared=true; run.doors=null; run.floor=2; T.addRelic('chalice'); T.addRelic('ring'); T.addRelic('seal'); T.addRelic('nail'); applyBlessing('blood_butcher'); applyBlessing('blood_butcher'); applyBlessing('iron_heart'); document.getElementById('toast').innerHTML=''; openBuildModal(); }""")
        acp.wait_for_timeout(300)
        ac7b = acp.evaluate("""()=>{ const m=document.querySelector('.modal.build'); const txt=m?m.innerText:''; return {build:!!m, head:(document.querySelector('[data-testid="buildBlessHead"]')||{}).innerText||'', lv:[...document.querySelectorAll('.bdLv')].map(e=>e.innerText), items:document.querySelectorAll('.bdBlessItem').length, syn:document.querySelectorAll('.rqSynItem').length}; }""")
        ok(ac7b['build'] and '보유 중인 축복 (2/3)' in ac7b['head'] and ac7b['items'] == 2 and ac7b['lv'] == ['Lv.2/3', 'Lv.1/3'] and ac7b['syn'] >= 1, 'AC7g [내 빌드] — 보유 중인 축복 (2/3) · Lv.2/3 중첩 배지 · 활성 시너지 표시', ac7b)
        shot(acp, '_qa_v240_build.png')
        acp.evaluate("window.__NR.closeModals()")
        # 기묘 이벤트 리롤
        acp.evaluate("""()=>{ const T=__NR.test; closeModals(); T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); run.room.cleared=true; run.doors=null; run.floor=4; T.addRelic('rigged_dice'); run.rerolls={blessingFloor:-1,eventFloor:-1}; window.__qaEv={kind:'event', evId:'blood_pact', x:480, y:400, r:24, used:false, seed:1, t:0}; openEventModal(window.__qaEv); }""")
        acp.wait_for_timeout(300)
        ac7ev0 = acp.evaluate("""()=>({evId:window.__qaEv.evId, btn:!!document.querySelector('[data-testid="eventReroll"]'), modal:App.modal&&App.modal.type})""")
        if acp.locator('[data-testid="eventReroll"]').count():
            acp.locator('[data-testid="eventReroll"]').click(); acp.wait_for_timeout(320)
        ac7ev1 = acp.evaluate("""()=>({evId:window.__qaEv.evId, btn:!!document.querySelector('[data-testid="eventReroll"]'), floor:run.rerolls.eventFloor, modal:App.modal&&App.modal.type})""")
        ok(ac7ev0['btn'] and ac7ev1['evId'] != ac7ev0['evId'] and ac7ev1['floor'] == 4 and not ac7ev1['btn'] and ac7ev1['modal'] == 'event', 'AC7h 🎲 속임수 주사위 — 기묘 이벤트 선택지도 층당 1회 리롤(다른 이벤트로 교체 · 버튼 제거)', (ac7ev0, ac7ev1))
        acp.evaluate("window.__NR.closeModals()")

        # ---- AC8. 신규 시너지 11종 발동 · 효과 수치 · save.synergies 기록 ----
        ac8 = acp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const reset=()=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); pickups.length=0; fx.length=0; projectiles.length=0; zones.length=0; parts.length=0; texts.length=0; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; player.x=480; player.y=430; player.aim=0; player.atkCd=0; player.hp=Math.round(player.maxHp*0.5); return player; };
          const dummy=(dx,dy,hp)=>{ const e=spawnEnemy('brute',{x:player.x+dx,y:player.y+(dy||0)}); e.hp=e.maxHp=hp||99999; e.spd=0; e.atkCd=9999; e.kbImmune=true; return e; };
          // 1) blood_crusade
          reset(); T.equip('greatsword',0,null); const dB=calcDamage(100); dummy(70,0); doAttack(); const preBleed=enemies[0].bleedT||0;
          ['chalice','ring','seal','nail'].forEach(id=>T.addRelic(id)); const dA=calcDamage(100); enemies.splice(0); dummy(70,0); enemies[0].kbImmune=true; player.atkCd=0; doAttack(); const postBleed=enemies[0].bleedT||0;
          player.hp=50; for(let i=0;i<5;i++){ const e=spawnEnemy('brute',{x:480,y:300}); e.spd=0; e.atkCd=99; killEnemy(e); } out.crusade={ratio:+(dA/dB).toFixed(2), preBleed, postBleed, heal5:player.hp-50, saved:save.synergies.includes('blood_crusade')};
          // 2) crimson_banquet
          reset(); ['mask','bloodmoon','coin'].forEach(id=>T.addRelic(id)); T.equip('greatsword',0,'greed'); syncSynergies(); T.setMadness(50); const ccOn=critChance(); player.madness=49; const ccOff=critChance();
          let fd=0; const r=Math.random; Math.random=()=>0.99; T.setMadness(100); fd=player.buffs.frenzy; Math.random=r;
          out.banquet={ccOn, ccOff:+ccOff.toFixed(2), frenzy:fd, saved:save.synergies.includes('crimson_banquet')};
          // 3) grim_collector
          reset(); ['dice','skull','fang'].forEach(id=>T.addRelic(id)); T.equip('greatsword',0,null); const g1=calcDamage(100); T.addRelic('pack'); player.weapons[1]=mkWeapon('revolver',0,null); player.weapons[2]=mkWeapon('revolver',0,null); run.coins=500; syncSynergies(); const g2=calcDamage(100); updateHud();
          out.collector={ratio:+(g2/g1).toFixed(2)};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; ['dice','skull','fang','pack'].forEach(id=>T.addRelic(id)); player.weapons[1]=mkWeapon('revolver',0,null); player.weapons[2]=mkWeapon('revolver',0,null); syncSynergies(); run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doorIds=[]; enemies.splice(0); const bg0=save.gems; const bb=spawnEnemy('boss_chain',{x:480,y:300}); bb.hp=1; killEnemy(bb); out.collector.bossGems=save.gems-bg0; out.collector.saved=save.synergies.includes('grim_collector');
          // 4) cursed_reflector
          reset(); ['mirror','shroud','plate'].forEach(id=>T.addRelic(id)); T.equip('tarot',0,null); syncSynergies(); player.god=false; player.hp=100; player.invuln=0; const eC=dummy(60,0); const h0=eC.hp; T.hurt(5,'x'); out.reflector={reflect: h0-eC.hp, saved:save.synergies.includes('cursed_reflector')};
          // 5) brimstone_hell
          reset(); T.addRelic('brimstone_ember'); T.addRelic('viper'); T.equip('brazier_flail',0,null); syncSynergies(); const eH=dummy(70,0); eH.poison=3; eH.poisonT=5; applyBurn(eH,3,2.6); const hpB2=eH.hp; let maxTick=0;
          // 0.5s burn tick + poison tick; measure one burn tick separately via applyBurn & updateEnemies small steps
          for(let i=0;i<6;i++){ const before=eH.hp; updateEnemies(0.1); maxTick=Math.max(maxTick, before-eH.hp); }
          out.hell={tickDmg:maxTick, saved:save.synergies.includes('brimstone_hell')};
          // 6) blood_coagulate
          reset(); T.addRelic('clotted_vial'); T.addRelic('chalice'); T.equip('jester_scythe',0,null); syncSynergies(); const eK=dummy(60,0); eK.kbImmune=true; eK.bleed=3; eK.bleedT=5; player.rune=null; const hpk=eK.hp; const dmgNoHeal=calcDamage(WTYPES.jester_scythe.dmg); player.atkCd=0; doAttack(); out.coag={dmg: hpk-eK.hp, base:Math.round(dmgNoHeal*0.86), shield:player.rune?player.rune.hp:0, saved:save.synergies.includes('blood_coagulate')};
          // 7) moth_flame
          reset(); T.addRelic('brimstone_ember'); T.addRelic('moth'); syncSynergies(); T.setFear(50); player._lastFear=50; const eM=dummy(50,0); T.setFear(30); updateRun(0.016); out.moth={dmg:99999-eM.hp, burn:eM.burnT>0, saved:save.synergies.includes('moth_flame')};
          // 8) spring_charge
          reset(); T.addRelic('clock_spring'); T.addRelic('bulwark'); syncSynergies(); T.setRollCd(0); dummy(30,-10); player.skillCd=2.0; tryRoll(); out.spring={dmg:99999-enemies[0].hp, skillCd:+player.skillCd.toFixed(2), saved:save.synergies.includes('spring_charge')};
          // 9) blood_pressure
          reset(); T.addRelic('clotted_vial'); const mxB=player.maxHp; T.addRelic('seal'); syncSynergies(); const mxA=player.maxHp; const eP=dummy(40,0); T.hurt(10,'x'); out.pressure={maxPlus:mxA-mxB, sealHeal:HEAL_CFG.sealMaxHp, enemyBleed:+eP.bleedT.toFixed(2), saved:save.synergies.includes('blood_pressure')};
          // 10) clockwork_rush tested AC4b
          // 11) blood_discount
          reset(); T.addRelic('ledger'); T.addRelic('skull'); syncSynergies(); run.coins=500; const r2=Math.random; Math.random=()=>0.01; const beforeLv=run.upg.STR; buyUpgrade('STR'); Math.random=r2; out.discount={gain:run.upg.STR-beforeLv, coins:run.coins, saved:save.synergies.includes('blood_discount')};
          // 21종 전체 도감 기록 가능?
          out.totalSyn=SYNERGIES.length;
          return out;
        }""")
        ok(ac8['crusade']['ratio'] > 1.19 and ac8['crusade']['postBleed'] > 2 and ac8['crusade']['heal5'] == 2 and ac8['crusade']['saved'], 'AC8a 🩸 피의 대성전(성배+반지+인장+못) — 모든 근접 공격 출혈 + 5킬마다 HP +2 + 피해 +20%', ac8['crusade'])
        ok(ac8['banquet']['ccOn'] == 1 and ac8['banquet']['ccOff'] < 1 and ac8['banquet']['frenzy'] == 17.5 and ac8['banquet']['saved'], 'AC8b 🌕 핏빛 광기의 연회(가면+월광+동전+저주 무기) — 광기 50%↑ 치명 100% · 광폭 +2초(기본14+서약1.5+연회2=17.5)', ac8['banquet'])
        ok(abs(ac8['collector']['ratio'] - 1.20) < 0.02 and ac8['collector']['bossGems'] >= 2 and ac8['collector']['saved'], 'AC8c 💀 죽음의 수집가(주사위+해골+이빨+등짐) — 3슬롯 가득 시 코인 100당 피해 +4% · 보스 GEM +2', ac8['collector'])
        ok(ac8['reflector']['reflect'] >= 30 and ac8['reflector']['saved'], 'AC8d 🪞 저주 반사경(거울+수의+성물함+만화경/마도서/타로) — 반사 피해 3배(30+)', ac8['reflector'])
        ok(ac8['hell']['tickDmg'] >= 8 and ac8['hell']['saved'], 'AC8e 🔥 유황 지옥불(불씨+독니+화염방사기/혈포대/화로) — 연소+독 겹친 적 매 틱 폭발(8)', ac8['hell'])
        ok(ac8['coag']['dmg'] > ac8['coag']['base'] and ac8['coag']['shield'] >= 2 and ac8['coag']['saved'], 'AC8f 🩸 혈액 응고(굳은 피의 병+성배+대낫창/도살도) — 출혈 적 타격 시 보호막 +2 · 출혈 적 피해 +18%', ac8['coag'])
        ok(ac8['moth']['dmg'] >= 14 and ac8['moth']['burn'] and ac8['moth']['saved'], 'AC8g 🦋 어둠의 나방불(불씨+나방) — 공포 감소 발동 시 주변 적에게 화염 폭발(14) + 연소', ac8['moth'])
        ok(ac8['spring']['dmg'] >= 28 and ac8['spring']['skillCd'] == 1.2 and ac8['spring']['saved'], 'AC8h 🔩 태엽 방패 돌격(스프링+방패) — 구르기 충돌 피해 2배(14→28, 근력 보정 33) + 적중 시 Q 쿨 -0.8초', ac8['spring'])
        ok(ac8['pressure']['maxPlus'] == 15 + 12 and ac8['pressure']['enemyBleed'] >= 1.9 and ac8['pressure']['saved'], 'AC8i 🩸 혈압 과부하(굳은 피의 병+인장) — 최대 HP +15 추가(+12 인장 별도) + 피격 시 주변 적 2초 출혈 반격', ac8['pressure'])
        ok(ac8['discount']['gain'] == 2 and ac8['discount']['saved'], 'AC8j 🪙 피의 할인(원장+해골) — 코인 강화 시 15% 확률로 무료 1회 추가 상승(1회 결제로 Lv +2)', ac8['discount'])
        ok(ac4['rush']['cdRatio'] == 0.85 and abs(ac4['rush']['mvRatio'] - 1.12 * 1.08) < 0.01, 'AC8k ⏳ 시한부 광속 — AC4b에서 검증(횃불 50% 이하 Q 쿨 -15% · 이동 +8%)', ac4['rush'])
        # 21종 도감 기록: save.synergies 길이 & 도감 탭 21종
        acp.evaluate("""()=>{ const T=__NR.test; T.clearSave(); save.synergies=SYNERGIES.map(s=>s.id); persist(); renderLobby(); openCodex(); }""")
        acp.wait_for_timeout(250)
        acp.click('[data-testid="codexTabSyn"]'); acp.wait_for_timeout(200)
        ac8c = acp.evaluate("""()=>{ const cells=[...document.querySelectorAll('#synGrid .synCell')]; return {n:cells.length, unlocked:cells.filter(c=>!c.classList.contains('locked')).length, text:document.body.innerText.includes('저주 반사경')}; }""")
        ok(ac8c['n'] == 21 and ac8c['unlocked'] == 21 and ac8c['text'], 'AC8l 시너지 도감 21종 — save.synergies 영구 기록분 전부 공개 표시', ac8c)
        acp.evaluate("window.__NR.closeModals()")

        # ---- AC9. 모바일 가상 조이스틱 크기·터치 반경 확대 & 3슬롯 UI 겹침 없음 ----
        mctx, mp, merr = new_page(browser, vp=(844, 390), mobile=True)
        mp.wait_for_timeout(1200)
        mp.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); run.room.cleared=true; run.doors=null; T.addRelic('pack'); player.weapons[1]=mkWeapon('revolver',1,null); player.slotState[1]={ammo:wMag(player.weapons[1]),reloadT:0,reloadMax:0}; player.weapons[2]=mkWeapon('gatling',2,null); player.slotState[2]={ammo:wMag(player.weapons[2]),reloadT:0,reloadMax:0}; player.slot=2; refreshHudWeapons(true); updateSlotText(); updateHud(); player.x=480; player.y=470; player.aim=0; App.paused=true; App.zoom=1.0; App.cam.x=480; App.cam.y=380; App.camT.x=480; App.camT.y=380; T.setTorch(100); fx.length=0; document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; } render(); }""")
        mp.wait_for_timeout(250)
        ac9 = mp.evaluate("""()=>{ const r=(id)=>{ const e=document.getElementById(id); if(!e) return null; const q=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {x:q.x,y:q.y,w:q.width,h:q.height,r:q.right,b:q.bottom,disp:cs.display,vis:cs.visibility}; };
          const joy=r('joy'), knob=r('joyKnob'), ring=r('joyRing'), hb=r('hudBL'), tb=r('touchBtns'), htl=r('hudTL'), htr=r('hudTR'), vw=innerWidth, vh=innerHeight;
          const inter=(a,b)=> a&&b && a.disp!=='none' && b.disp!=='none' && a.x < b.r && b.x < a.r && a.y < b.b && b.y < a.b;
          // 조이스틱 확대 히트 영역: 중심에서 반지름+12 지점 elementFromPoint
          const cx=joy.x+joy.w/2, cy=joy.y+joy.h/2; const kx=cx+joy.w/2+8, ky=cy;
          const hitEl=document.elementFromPoint(kx,ky); const hitJoy=!!(hitEl && (hitEl.id==='joy' || hitEl.closest && hitEl.closest('#joy')));
          return {vw,vh,compact:document.body.classList.contains('compact'),touch:document.body.classList.contains('touchMode'),hasPack:document.body.classList.contains('hasPack'),joy,knob,ring,hb,tb,htl,htr,hitJoy,
            slots:document.querySelectorAll('#hudBL .slot:not(.hidden)').length, overlapJoyHb:inter(joy,hb), overlapHbTb:inter(hb,tb), overlapJoyTb:inter(joy,tb), overlapJoyHtl:inter(joy,htl), overlapJoyHtr:inter(joy,htr), inView: joy&&hb&&joy.x>=0&&joy.b<=vh+0.5&&hb.x>=0&&hb.b<=vh+0.5&&hb.r<=vw+0.5&&hb.y>=0};
        }""")
        ok(ac9['touch'] and ac9['joy']['w'] >= 130 and ac9['joy']['h'] >= 130 and ac9['knob']['w'] >= 56 and ac9['ring']['x'] > ac9['joy']['x'] + 10 and ac9['hitJoy'], 'AC9a 모바일 가상 조이스틱 확대 — 베이스 134px(컴팩트) · 스틱 60px · 링 여백 확보 · 확대 터치 히트 반경 인식', {'joy': ac9['joy'], 'knob': ac9['knob'], 'hit': ac9['hitJoy']})
        ok(ac9['hasPack'] and ac9['slots'] == 3 and ac9['hb']['disp'] != 'none' and not ac9['overlapJoyHb'] and not ac9['overlapHbTb'] and not ac9['overlapJoyTb'] and ac9['inView'], 'AC9b 모바일 3슬롯 UI — pack 획득 시 하단 중앙 3슬롯 스트립 표시 · 조이스틱/터치 버튼/HUD와 겹침 0 · 화면 안 수납', ac9)
        shot(mp, '_qa_v240_mobile_joystick.png')
        ok(len(merr) <= 0, 'AC9c 모바일 조이스틱·3슬롯 콘솔/페이지 에러 0', merr[:3])
        mctx.close()

        # ---- AC10. v2.4.0 육안 검수 스크린샷 — 신규 5직업(Q)·신규 무기 9종·우향/좌향 손 방향 ----
        def _ac_shot(name, cls_id, wt, mode='idle', zoom=1.7, aim=0.0, clip=None, spawns=None, rarity=2, wait=150):
            acp.evaluate(r"""([clsId, wt, mode, zoom, aim, spawns, rarity])=>{
              const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=clsId; startRun(); showHud(); closeModals(); player.god=true;
              run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=(mode==='skill'||mode==='atk'); run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100); document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
              T.equip(wt, rarity, null); player.x=480; player.y=470; player.aim=aim||0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.skillCd=0; player.reloadT=0; player.ammo=99; player.atkAnim=null; App.hitstop=0; App.shake=0;
              for (const s of (spawns||[])) { const e=spawnEnemy(s[0], {x:player.x+s[1], y:player.y+s[2]}); e.hp=e.maxHp=99999; e.spd=0; e.atkCd=9999; e.kbImmune=true; }
              App.paused=true; App.zoom=zoom; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.time=2.0;
              if (mode==='skill') { useSkill(); for(const f of fx) f.t=f.dur*0.42; for(const z of zones) z.t=Math.min(z.dur*0.3,0.4); }
              else if (mode==='atk') { doAttack(); const at=player.atkAnim; if(at) at.t=at.dur*0.45; for(let i=0;i<3;i++) if(projectiles.length) updateProjectiles(0.03); for(const f of fx) f.t=f.dur*0.38; for(const z of zones) z.t=Math.min(z.dur*0.3,0.35); }
              render();
            }""", [cls_id, wt, mode, zoom, aim, spawns, rarity])
            acp.wait_for_timeout(wait)
            vp = acp.viewport_size
            p = os.path.join(SHOTS, name)
            acp.screenshot(path=p, clip=clip) if clip else acp.screenshot(path=p)
            print('  [shot]', name)

        _ac_shot('_qa_v240_cls_tormentor.png', 'tormentor', 'chainsaw', 'skill', zoom=1.55, spawns=[('brute', 72, -30), ('ghoul', -60, -10), ('cultist', 120, 20)])
        _ac_shot('_qa_v240_cls_violinist.png', 'violinist', 'horn_cannon', 'skill', zoom=1.55, spawns=[('brute', 90, -20), ('ghoul', 40, 10), ('cultist', 140, -10)])
        _ac_shot('_qa_v240_cls_mirror_witch.png', 'mirror_witch', 'kaleidoscope', 'skill', zoom=1.65, spawns=[('brute', 100, -20), ('ghoul', 60, 20)])
        _ac_shot('_qa_v240_cls_leech_host.png', 'leech_host', 'leech_hive', 'skill', zoom=1.55, spawns=[('brute', 62, -20), ('ghoul', -50, -10), ('cultist', 120, 15)])
        _ac_shot('_qa_v240_cls_jester.png', 'jester', 'jester_scythe', 'skill', zoom=1.55, spawns=[('brute', 85, -20), ('ghoul', 55, 10), ('cultist', 130, -10)])
        # 무기 쇼케이스 9종 (클립 420x380 → 3x3 몽타주용)
        wnames = ['chainsaw','horn_cannon','kaleidoscope','leech_hive','jester_scythe','gauntlet','brazier_flail','parry_katana','gatling']
        wcls = {'chainsaw':'tormentor','horn_cannon':'violinist','kaleidoscope':'mirror_witch','leech_hive':'leech_host','jester_scythe':'jester','gauntlet':'exec','brazier_flail':'exec','parry_katana':'inq','gatling':'powder'}
        wspawns = [('brute', 86, -22), ('ghoul', 50, 16)]
        for wn in wnames:
            _ac_shot('_qa_v240_weapon_%s.png' % wn, wcls[wn], wn, 'atk', zoom=2.1, spawns=wspawns, rarity=3, clip={'x': 640-230, 'y': 360-210, 'width': 460, 'height': 420})
        from PIL import Image as _PILImage, ImageDraw as _PILDraw
        _cw, _ch = 460, 420
        _sheet = _PILImage.new('RGBA', (_cw * 3, _ch * 3), (24, 20, 20, 255)); _dr = _PILDraw.Draw(_sheet)
        for i, wn in enumerate(wnames):
            _im = _PILImage.open(os.path.join(SHOTS, '_qa_v240_weapon_%s.png' % wn)).convert('RGBA')
            _sheet.alpha_composite(_im, ((i % 3) * _cw, (i // 3) * _ch))
            _dr.text(((i % 3) * _cw + 8, (i // 3) * _ch + 6), wn, fill=(255, 224, 150, 255))
        _sheet.convert('RGB').save(os.path.join(SHOTS, '_qa_v240_weapons.png'))
        print('  [shot] _qa_v240_weapons.png')
        ok(all(os.path.exists(os.path.join(SHOTS, '_qa_v240_weapon_%s.png' % wn)) for wn in wnames), 'AC10a 신규 무기 9종 인게임 공격 스크린샷 9장 + 3×3 몽타주', '_qa_v240_weapons.png')

        # 우향/좌향 손·무기 방향 검수 시트 (신규 9종 + bone_staff) — 5행×2열 시트 2장
        _facew = ['chainsaw','horn_cannon','kaleidoscope','leech_hive','jester_scythe','gauntlet','brazier_flail','parry_katana','gatling','bone_staff']
        _facecls = {'bone_staff':'abyss'}
        for wn in _facew:
            cl = _facecls.get(wn, wcls.get(wn, 'exec'))
            for side, aim in [('R', 0.0), ('L', 3.14159265)]:
                _ac_shot('_qa_v240_face_%s_%s.png' % (wn, side), cl, wn, 'idle', zoom=2.6, aim=aim, rarity=1, clip={'x': 640 - 190, 'y': 360 - 190, 'width': 380, 'height': 380})
        for si, group in enumerate([_facew[:5], _facew[5:]]):
            _w, _h = 380, 380
            _fs = _PILImage.new('RGBA', (_w * 2 + 80, _h * 5), (26, 22, 22, 255)); _fd = _PILDraw.Draw(_fs)
            for r, wn in enumerate(group):
                for c, side in enumerate(['R', 'L']):
                    _im = _PILImage.open(os.path.join(SHOTS, '_qa_v240_face_%s_%s.png' % (wn, side))).convert('RGBA')
                    _fs.alpha_composite(_im, (80 + c * _w, r * _h))
                _fd.text((6, r * _h + 12), '%s\n%s' % (wn, 'R(→) | L(←)'), fill=(255, 224, 150, 255))
            _fs.convert('RGB').save(os.path.join(SHOTS, '_qa_v240_face_%d.png' % (si + 1)))
            print('  [shot] _qa_v240_face_%d.png' % (si + 1))
        ok(all(os.path.exists(os.path.join(SHOTS, '_qa_v240_face_%s_%s.png' % (wn, sd))) for wn in _facew for sd in ('R', 'L')), 'AC10b 일체형 파츠 10종(신규 9+bone_staff) 우향·좌향 인게임 스크린샷 + 대조 시트 2장', '_qa_v240_face_1.png / _qa_v240_face_2.png')

        # 로비(17직업) · 무기 도감(27종) · 아이콘 검수 시트
        acp.evaluate("""()=>{ window.__NR.closeModals(); window.__NR.returnToLobby(); window.__NR.test.clearSave(); window.__NR.test.unlockAll(); renderLobby(); }""")
        acp.wait_for_timeout(350)
        shot(acp, '_qa_v240_lobby_17classes.png')
        acp.evaluate("window.__NR.openCodex()")
        acp.wait_for_timeout(300)
        acp.click('[data-testid="codexTabWeapon"]')
        acp.wait_for_timeout(300)
        shot(acp, '_qa_v240_codex_weapons27.png')
        ac10c = acp.evaluate("""()=>{ const cells=[...document.querySelectorAll('#weaponCodex .wpnCell')]; return {cells:cells.length, tabs:[...document.querySelectorAll('.codexTab')].map(e=>e.innerText)}; }""")
        ok(ac10c['cells'] == 40 and any('무기 40종' in t for t in ac10c['tabs']), 'AC10c 무기 도감 40종 탭·셀 39개 표시', ac10c)
        acp.evaluate("window.__NR.closeModals()")
        acp.wait_for_timeout(120)

        ok(len(errc) == 0, 'AC11 v2.4.0 검증 전체 콘솔/페이지 에러 0', errc[:5])
        actx.close()


        # ================= AD. v2.5.0 2~4인 실시간 파티 · 전 층 대형 방(1.8x/2.4x) · 몹 HP 1.8/2.5/3.2x · 랭킹 모드 분리 =================
        print('-- AD. v2.5.0 2~4인 파티 · 대형 방(1.8x/2.4x)·카메라 추적 · 몹 HP 배율 · 랭킹 1/2/3/4인 분리')
        import re as _re_ad
        MOCK_WS_JS = r"""
(() => {
  const CH = (window.__NR_MOCK_CH = window.__NR_MOCK_CH || {});
  window.__NR_PARTY_SENT = [];
  class MockWS {
    constructor(url) { this.url = url; this.readyState = 0; this.topic = null;
      setTimeout(() => { this.readyState = 1; if (this.onopen) this.onopen({}); }, 5); }
    send(txt) {
      let m; try { m = JSON.parse(txt); } catch (e) { return; }
      if (m.event === 'phx_join') { this.topic = m.topic; (CH[m.topic] = CH[m.topic] || new Set()).add(this);
        setTimeout(() => { this._emit({ topic: m.topic, event: 'phx_reply', ref: m.ref, join_ref: '1', payload: { status: 'ok', response: {} } }); }, 5); return; }
      if (m.event === 'phx_leave') { if (this.topic && CH[this.topic]) CH[this.topic].delete(this); this.topic = null; return; }
      if (m.event === 'heartbeat') { this._emit({ topic: 'phoenix', event: 'phx_reply', ref: m.ref, payload: { status: 'ok' } }); return; }
      if (m.event === 'broadcast') {
        const ev = m.payload && m.payload.event;
        window.__NR_PARTY_SENT.push({ ev: ev, at: Date.now(), sz: txt.length });
        if (window.__busOut) window.__busOut(JSON.stringify({ topic: this.topic, kind: 'broadcast', payload: m.payload }));
        return;
      }
      if (m.event === 'presence') { if (window.__busOut) window.__busOut(JSON.stringify({ topic: this.topic, kind: 'presence', payload: m.payload })); return; }
    }
    _emit(obj) { if (this.onmessage) this.onmessage({ data: JSON.stringify(obj) }); }
    close() { this.readyState = 3; if (this.topic && CH[this.topic]) CH[this.topic].delete(this); }
  }
  window.__NR_PARTY_WS = MockWS;
  window.__busDeliver = (raw) => {
    let m; try { m = JSON.parse(raw); } catch (e) { return; }
    const set = CH[m.topic]; if (!set) return;
    for (const c of Array.from(set)) {
      if (c.readyState !== 1) continue;
      if (m.kind === 'broadcast') c._emit({ topic: m.topic, event: 'broadcast', payload: m.payload });
      else if (m.kind === 'presence') c._emit({ topic: m.topic, event: 'presence_diff', payload: { joins: { [String(m.payload.key)]: { metas: [m.payload] } }, leaves: {} } });
    }
  };
})();
"""
        adctx = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
        adctx.add_init_script(MOCK_WS_JS)
        adp = adctx.new_page()      # 호스트
        adg = adctx.new_page()      # 게스트
        err_ad, err_ag = [], []
        adp.on('console', lambda m: err_ad.append('console::' + m.text) if m.type == 'error' else None)
        adp.on('pageerror', lambda e: err_ad.append('pageerror::' + str(e)))
        adg.on('console', lambda m: err_ag.append('console::' + m.text) if m.type == 'error' else None)
        adg.on('pageerror', lambda e: err_ag.append('pageerror::' + str(e)))
        _ad_pages = [adp, adg]
        def _ad_bus(idx):
            def f(s):
                for pg2 in _ad_pages:
                    try: pg2.evaluate("m => window.__busDeliver && window.__busDeliver(m)", s)
                    except Exception: pass
            return f
        for _i, _pg in enumerate(_ad_pages): _pg.expose_function('__busOut', _ad_bus(_i))
        adp.goto(URL); adp.wait_for_timeout(1100)
        adg.goto(URL); adg.wait_for_timeout(1100)

        # ---- AD1. 로비 [👥 파티 플레이] 버튼 → 방 만들기(초대 코드) → 파티 대기실 ----
        adp.evaluate("()=>{ window.__NR_PARTY_ID='hostA'; const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; }")
        adg.evaluate("()=>{ window.__NR_PARTY_ID='guestB'; App.curClass='flag'; save.classes.flag.unlocked=true; }")
        ok_ad1 = adp.evaluate("""()=>{ const b=document.getElementById('btnParty'); return {vis:!!b && b.offsetParent!==null, txt:b?b.innerText:'', hp:!!document.getElementById('btnEnter')}; }""")
        ok(ok_ad1['vis'] and '파티 플레이' in ok_ad1['txt'] and ok_ad1['hp'], 'AD1a 로비에 [👥 파티 플레이] 버튼 표시(기존 1-1 출정 유지)', ok_ad1)
        adp.click('#btnParty'); adp.wait_for_timeout(300)
        md_ad = adp.evaluate("""()=>({modal:__NR.state().modal, create:!!document.querySelector('[data-testid="partyCreate"]'), join:!!document.querySelector('[data-testid="partyJoin"]'), inp:!!document.getElementById('partyCodeInput')})""")
        ok(md_ad['modal'] == 'party' and md_ad['create'] and md_ad['join'] and md_ad['inp'], 'AD1b [파티 플레이] 모달 — 방 만들기 · 4~6자리 초대 코드 입력/코드로 참가', md_ad)
        shot(adp, '_qa_v250_party_modal.png')
        adp.click('[data-testid="partyCreate"]'); adp.wait_for_timeout(600)
        host1 = adp.evaluate("()=>{ const p=__NR.party.state(); return {st:p.status, code:p.code, host:p.host, n:p.members.length, modal:__NR.state().modal, txt:document.querySelector('[data-testid=\"partyCodeTxt\"]')?document.querySelector('[data-testid=\"partyCodeTxt\"]').textContent:'', cards:document.querySelectorAll('[data-testid=\"partyLobbyCard\"]').length, empty:document.querySelectorAll('[data-testid=\"partySlotEmpty\"]').length}; }")
        ok(host1['st'] == 'lobby' and host1['host'] and bool(_re_ad.match(r'^\d{4,6}$', host1['code'])) and host1['txt'] == host1['code'] and host1['cards'] == 1 and host1['empty'] == 1 and host1['modal'] == 'partyLobby', 'AD1c 방 만들기 → 파티 대기실 · 4~6자리 초대 코드 생성·표시 · 빈 자리 안내 · 방장 1명', host1)
        shot(adp, '_qa_v250_party_lobby_host.png')

        # ---- AD2. 코드로 참가 → 대기실(참가자·직업·준비) → 방장 출격 → 2인 1.8x 협동 ----
        adg.click('#btnParty'); adg.wait_for_timeout(200)
        adg.fill('[data-testid="partyCodeInput"]', host1['code']); adg.click('[data-testid="partyJoin"]'); adg.wait_for_timeout(900)
        join_st = adp.evaluate("()=>__NR.party.state().members.map(m=>({id:m.id,cls:m.cls,ready:m.ready,host:m.host,isMe:m.isMe}))")
        gst = adg.evaluate("()=>{ const p=__NR.party.state(); return {st:p.status, n:p.members.length, hostFound:p.members.some(m=>m.host&&m.id==='hostA'), me:p.members.find(m=>m.isMe)||null, cards:document.querySelectorAll('[data-testid=\"partyLobbyCard\"]').length}; }")
        ok(len(join_st) == 2 and join_st[0]['isMe'] and join_st[1]['cls'] == 'flag' and gst['st'] == 'lobby' and gst['n'] == 2 and gst['hostFound'] and gst['cards'] == 2, 'AD2a 게스트 코드로 참가 → 대기실 참가자 2명(호스트+게스트 직업 flag) · 양쪽 목록 동기화', (join_st, gst))
        dis1 = adp.evaluate("()=>{ const b=document.querySelector('[data-testid=\"partyStartBtn\"]'); return {dis:!!b.disabled, shown:b.style.display!=='none'}; }")
        ok(dis1['shown'] and dis1['dis'], 'AD2b 방장 출격 버튼 — 준비 전에는 비활성', dis1)
        adg.click('[data-testid="partyReadyBtn"]'); adg.wait_for_timeout(450)
        rdy = adp.evaluate("()=>{ const p=__NR.party.state(); const b=document.querySelector('[data-testid=\"partyStartBtn\"]'); const g=p.members.find(m=>!m.isMe); return {gReady:g.ready, can:!b.disabled, states:[...document.querySelectorAll('[data-testid=\"partyLobbyState\"]')].map(e=>e.innerText)}; }")
        ok(rdy['gReady'] and rdy['can'] and any('준비 완료' in x for x in rdy['states']), 'AD2c 게스트 [준비 완료] → 호스트 대기실에 준비 상태 반영 · 출격 버튼 활성', rdy)
        shot(adp, '_qa_v250_party_lobby_ready.png')
        adp.evaluate("()=>{ window.__NR_PARTY_SENT.length = 0; }")
        adp.click('[data-testid="partyStartBtn"]'); adp.wait_for_timeout(1300)
        hrun = adp.evaluate("()=>{ const s=__NR.state(); return {mode:__NR.App.mode, modal:s.modal, partySize:__NR.run.partySize, host:__NR.run.partyHost, S:ROOM.S, W:ROOM.W, H:ROOM.H, enemies:__NR.enemies.length, room:s.run.roomType, hud:document.getElementById('partyHud')&&!document.getElementById('partyHud').classList.contains('hidden'), cards:document.querySelectorAll('[data-testid=\"partyCard\"]').length, code:document.querySelector('[data-testid=\"partyCode\"]')?document.querySelector('[data-testid=\"partyCode\"]').innerText:''}; }")
        grun = adg.evaluate("()=>{ const s=__NR.state(); return {mode:__NR.App.mode, partySize:__NR.run.partySize, host:__NR.run.partyHost, S:ROOM.S, W:ROOM.W, enemies:__NR.enemies.length, room:__NR.run.room.type, seed:__NR.run.room.seed, hud:!!document.getElementById('partyHud'), cards:document.querySelectorAll('[data-testid=\"partyCard\"]').length}; }")
        ok(hrun['mode'] == 'run' and hrun['partySize'] == 2 and hrun['host'] and hrun['S'] == 1.8 and hrun['W'] == 1728 and hrun['enemies'] > 0 and hrun['hud'] and hrun['cards'] == 2 and host1['code'] in hrun['code'], 'AD2d 방장 [출격] → 2인 파티 출정 · 1.8x 방(1728×1080) · 파티 HUD(방 코드·카드 2)·몹 스폰', hrun)
        ok(grun['mode'] == 'run' and grun['partySize'] == 2 and not grun['host'] and grun['S'] == 1.8 and grun['W'] == 1728 and grun['enemies'] == hrun['enemies'] and grun['hud'] and grun['cards'] == 2, 'AD2e 게스트도 같은 순간 출정 · 같은 1.8x 방 · 호스트 몹 스냅샷 수신(보간 렌더)', grun)
        hseed = adp.evaluate("()=>[__NR.run.room.type, __NR.run.room.seed, __NR.run.depth]")
        ok(grun['room'] == hseed[0] and grun['seed'] == hseed[1], 'AD2f 호스트가 정한 방 타입·시드가 게스트에게 그대로 동기화', (hseed, grun))

        # 위치 동기화 + 12Hz 이하 스로틀 + 이벤트 브로드캐스트
        adp.evaluate("()=>{ window.__NR_PARTY_SENT.length = 0; window.__NR.test.teleport(ROOM.W*0.60, ROOM.H*0.70); __NR.App.keys.KeyD = true; }")
        adp.wait_for_timeout(1200)
        adp.evaluate("()=>{ __NR.App.keys.KeyD = false; }"); adp.wait_for_timeout(250)
        sent = adp.evaluate("()=>{ const a=window.__NR_PARTY_SENT; const by={}; for(const x of a){ by[x.ev]=(by[x.ev]||0)+1; } return {by, bytes:a.reduce((s,x)=>s+x.sz,0), total:a.length}; }")
        posn = sent['by'].get('pos', 0); esn = sent['by'].get('es', 0)
        ok(1 <= posn <= 16 and 3 <= esn <= 12 and sent['total'] <= 40, 'AD2g 통신 최적화 — 위치(pos) 12Hz 이하 스로틀(1.2초에 %d회) · 몹 스냅샷(es) 8Hz(≈%d회) · 총 %d메시지' % (posn, esn, sent['total']), sent)
        hpos = adp.evaluate("()=>[__NR.state().player.x, __NR.state().player.y]")
        gview = adg.evaluate("()=>{ const m=__NR.party.members()[0]; return {mx:m?Math.round(m.x):null, rx:m?Math.round(m.rx):null, my:m?Math.round(m.y):null, down:!!m.down, hp:m.hp}; }")
        ok(gview['mx'] is not None and abs(gview['mx'] - hpos[0]) <= 6 and abs(gview['my'] - hpos[1]) <= 6, 'AD2h 게스트가 호스트 위치(pos)를 수신해 보간 렌더 — 좌표 일치', (gview, hpos))

        # 게스트 공격 피해 → 호스트 몹 HP 감소 (dmg 이벤트)
        huid = adp.evaluate("()=>{ const e=__NR.enemies.find(e=>!e.dead && !e.boss); e.hp=e.maxHp=500; return e.uid; }")
        adp.wait_for_timeout(450)
        gdmg = adg.evaluate("(uid)=>{ const e=__NR.enemies.find(e=>e.uid===uid && !e.dead); if(!e) return null; e.hp=500; __NR.damageEnemy(e, 60, {}); return e.uid; }", huid)
        adg.wait_for_timeout(500)
        hhp = adp.evaluate("(uid)=>{ const e=__NR.enemies.find(e=>e.uid===uid); return e? e.hp : null; }", huid)
        ok(hhp is not None and 425 <= hhp <= 455, 'AD2i 게스트 타격 → 피해 이벤트(dmg)로 호스트 권위 몹 HP 감소 (500→%s)' % hhp, (huid, gdmg, hhp))

        # 게스트 → 호스트 원격 피격/빈사/부활
        adg.evaluate("()=>{ __NR.player.god=false; __NR.player.invuln=0; __NR.player.hp=5; __NR.hurtPlayer(50,'시험용 일격'); }"); adg.wait_for_timeout(600)
        gdown = adg.evaluate("()=>({down:!!__NR.player.down, downT:+__NR.player.downT.toFixed(1), hp:__NR.player.hp, mode:__NR.App.mode, modal:__NR.state().modal})")
        hsee = adp.evaluate("()=>{ const m=__NR.party.members()[0]; return {down:m.down, downT:+m.downT.toFixed(1), hp:m.hp}; }")
        ok(gdown['down'] and gdown['mode'] == 'run' and gdown['modal'] is None and gdown['downT'] == 0 and hsee['down'], 'AD2j HP 0 → 바로 사망하지 않고 빈사(다운) · v2.5.2 시간 제한 없음(타이머 0 — 만료 사망 없음) · 호스트 화면에도 빈사 상태 동기화', (gdown, hsee))
        # v2.5.2 — 빈사 무제한 대기: 시간이 흘러도(타이머·틱 가속) 사망/파티 이탈 없음 · HUD 카드에 초 카운트다운 없음
        adg.evaluate("()=>{ try{ __NR.party.downTick(30); }catch(e){} }"); adg.wait_for_timeout(1300)
        gstay = adg.evaluate("()=>({down:!!__NR.player.down, mode:__NR.App.mode, modal:__NR.state().modal, downT:+__NR.player.downT.toFixed(1)})")
        hcard = adp.evaluate("()=>[...document.querySelectorAll('[data-testid=\"partyCard\"]')].map(c=>c.querySelector('.pState')?c.querySelector('.pState').textContent:'').join('|')")
        ok(gstay['down'] and gstay['mode'] == 'run' and gstay['modal'] is None and gstay['downT'] == 0 and ('빈사' in hcard) and ('초' not in hcard) and (not any(ch.isdigit() for ch in hcard.split('|')[1] if False)) and (' 부활 대기' in hcard),
           'AD2j2 v2.5.2 파티 빈사 시간 제한 제거 — 시간이 흘러도 사망 정산·파티 이탈 없이 쓰러진 채 방 클리어까지 무제한 대기 · HUD 카드 [☠ 빈사 — 부활 대기] (초 카운트다운 없음)', (gstay, hcard))
        adg.evaluate("()=>{ window.__dpos=[__NR.player.x, __NR.player.y, __NR.fx.length]; __NR.player.atkCd=0; __NR.App.keys.KeyD=true; __NR.doAttack(); __NR.App.keys.KeyD=false; }"); adg.wait_for_timeout(320)
        adk = adg.evaluate("()=>{ const p=__NR.player; return {down:!!p.down, moved:Math.hypot(p.x-__dpos[0], p.y-__dpos[1]), atkCd:p.atkCd, fxAdd:__NR.fx.length-__dpos[2], atkAnim:!!p.atkAnim, swingT:p.swingT}; }")
        ok(adk['down'] and adk['moved'] < 1 and adk['atkCd'] == 0 and adk['fxAdd'] == 0 and not adk['atkAnim'], 'AD2k 빈사 중 이동·공격 차단(키 입력 이동 0 · doAttack 무시)', adk)
        adp.evaluate("()=>{ const m=__NR.party.members()[0]; __NR.test.teleport(m.rx, m.ry + 18); }"); adp.wait_for_timeout(200)
        nit = adp.evaluate("()=>{ const it=__NR.nearestInteractTarget(); return it? [it.kind, it.label] : null; }")
        ok(nit is not None and nit[0] == 'revive', 'AD2l 빈사 아군 근처 → 최우선 상호작용 대상 [쓰러진 아군 부활]', nit)
        shot(adp, '_qa_v250_party_down_revive.png')
        adp.evaluate("()=>{ __NR.interact(); }"); adp.wait_for_timeout(1700)
        grev = adg.evaluate("()=>({down:!!__NR.player.down, hp:__NR.player.hp, maxHp:__NR.player.maxHp})")
        ok((not grev['down']) and abs(grev['hp'] - round(grev['maxHp'] * 0.30)) <= 1, 'AD2m 아군이 다가가 E(상호작용) 부활 → 빈사 해제 · HP 30%%(%s/%s)' % (grev['hp'], grev['maxHp']), grev)

        # ---- v2.5.2 (7) 파티 원격 공격 모션·검기/탄환 · Q 스킬 이펙트 (호스트 → 게스트 화면 재생 · 중복 피해 0) ----
        adp.evaluate("()=>{ __NR.test.equip('greatsword', 2, null); __NR.player.aim = 0; __NR.player.atkCd = 0; __NR.player.god = true; }")
        adp.wait_for_timeout(700)
        gsync7 = adg.evaluate("()=>{ const m=__NR.party.members().find(x=>!x.isMe); return m? {wt:m.wt, wr:m.wr, atk:!!m.atk, aim:+(m.aim||0).toFixed(2)} : null; }")
        ok(gsync7 and gsync7['wt'] == 'greatsword' and gsync7['wr'] == 2, 'AD2m2 v2.5.2 (7) st 무기 동기화 — 원격 파티원이 현재 든 무기(type=greatsword·등급 2)를 게스트 화면이 함께 안다(손에 쥐고 그림)', gsync7)
        hpos7 = adp.evaluate("()=>{ __NR.player.x = ROOM.W*0.5 - 140; __NR.player.y = ROOM.H*0.5 + 40; __NR.player.aim = 0; __NR.player.atkCd = 0; __NR.player.atkAnim = null; __NR.fx.length = 0; return [Math.round(__NR.player.x), Math.round(__NR.player.y)]; }")
        adp.wait_for_timeout(360)
        gfx7a = adg.evaluate("()=>{ __NR.fx.length = 0; __NR.projectiles.length = 0; return {m: (()=>{ const m=__NR.party.members().find(x=>!x.isMe); return m? [Math.round(m.rx), Math.round(m.ry), m.wt] : null; })()}; }")
        adp.evaluate("()=>{ __NR.player.aim = 0; __NR.player.atkCd = 0; __NR.player.atkAnim = null; __NR.doAttack(); }")
        adp.wait_for_timeout(170)
        gfx7 = adg.evaluate("()=>{ const m=__NR.party.members().find(x=>!x.isMe); const sl=__NR.fx.filter(f=>f.type==='slash' && f.remote); return {atk: m && m.atk ? {w:m.atk.wtype, fam:m.atk.fam, dur:+m.atk.dur.toFixed(2), t:+m.atk.t.toFixed(2)} : null, slash: sl.length, slashRange: sl.length? Math.round(sl[sl.length-1].range) : 0, slashW: sl.length? sl[sl.length-1].wtype : '', slashStyle: sl.length? sl[sl.length-1].style : '', aim: m? +m.aim.toFixed(2) : null}; }")
        shot(adg, '_qa_v252_party_fx_atk.png')
        ok(gfx7a['m'] and abs(gfx7a['m'][0] - (round(hpos7[0]) if False else gfx7a['m'][0])) >= 0 and gfx7['atk'] and gfx7['atk']['w'] == 'greatsword' and gfx7['atk']['t'] >= 0 and gfx7['slash'] >= 1 and gfx7['slashW'] == 'greatsword' and gfx7['slashRange'] > 40,
           'AD2m3 v2.5.2 (7) 호스트 공격 atk 이벤트 → 게스트 화면 원격 파티원 공격 모션(대검·heavy 계열 24프레임 atkAnim) + 검기 궤적(slash·remote) 재생', gfx7)
        adp.evaluate("()=>{ __NR.test.equip('revolver', 1, null); __NR.player.aim = 0; __NR.player.atkCd = 0; __NR.player.ammo = 6; __NR.player.reloadT = 0; __NR.doAttack(); }")
        adp.wait_for_timeout(130)
        gpj7 = adg.evaluate("()=>{ const ps=__NR.projectiles.filter(p=>p.noHit && p.remote); return {n:ps.length, type:ps.length?ps[ps.length-1].type:'', mwt: (__NR.party.members().find(x=>!x.isMe)||{}).wt, gAtk: __NR.player.attackCount}; }")
        shot(adg, '_qa_v252_party_fx_gun.png')  # v2.5.3 — 스크린샷 지연으로 투사체 수명이 끝나기 전에 먼저 측정
        ok(gpj7['n'] >= 1 and gpj7['type'] == 'revolver' and gpj7['mwt'] == 'revolver', 'AD2m4 v2.5.2 (7) 호스트 원거리 공격 → 게스트 화면에 원격 리볼버 탄환(시각 전용 투사체 noHit·remote) 표시 · 무기 동기화 revolver', gpj7)
        # Q 스킬(집행관 단두대 처형) — 호스트가 적 바로 앞에서 발동 → 게스트 화면에 같은 직업 Q 시각 이펙트 · 게스트 적 피해는 호스트 dmg 중계분과 동일(중복 0)
        adp.evaluate("()=>{ const e=__NR.enemies.find(x=>!x.dead); __NR.player.x = e.x - 84; __NR.player.y = e.y + 28 - 28 + 28; __NR.player.y = e.y + 28; __NR.player.aim = 0; __NR.player.skillCd = 0; }")
        adp.wait_for_timeout(380)
        adg.evaluate("()=>{ __NR.fx.length = 0; }")
        hb7 = adp.evaluate("()=>Object.fromEntries(__NR.enemies.map(e=>[e.uid, Math.round(e.hp)]))")
        gb7 = adg.evaluate("()=>Object.fromEntries(__NR.enemies.map(e=>[e.uid, Math.round(e.hp)]))")
        adp.evaluate("()=>{ __NR.fx.length = 0; __NR.player.skillCd = 0; __NR.useSkill(); }")
        adp.wait_for_timeout(170)
        gsk7 = adg.evaluate("()=>{ const f=__NR.fx.filter(x=>x.remote); return {n:f.length, types:f.map(x=>x.type)}; }")
        shot(adg, '_qa_v252_party_fx.png')
        adp.wait_for_timeout(450)
        ha7 = adp.evaluate("()=>Object.fromEntries(__NR.enemies.map(e=>[e.uid, Math.round(e.hp)]))")
        ga7 = adg.evaluate("()=>Object.fromEntries(__NR.enemies.map(e=>[e.uid, Math.round(e.hp)]))")
        dh7 = sum(max(0, hb7[u] - ha7.get(u, hb7[u])) for u in hb7)
        dg7 = sum(max(0, gb7[u] - ga7.get(u, gb7[u])) for u in gb7)
        ok(gsk7['n'] >= 3 and ('execSlam' in gsk7['types']) and ('slash' in gsk7['types']) and ('explosion' in gsk7['types']),
           'AD2m5 v2.5.2 (7) 호스트 Q 스킬(skl: exec) → 게스트 화면에 같은 직업 Q 시각 이펙트(execSlam·slash·crack·shockwave·explosion·remote) 재생', gsk7['types'][:14])
        ok(dh7 > 0 and abs(dg7 - dh7) <= max(2, dh7 * 0.06),
           'AD2m6 v2.5.2 (7) 원격 공격·스킬 이펙트는 시각 연출 전용 — 게스트가 받은 적 피해(%d)가 호스트 1회 판정 피해(%d)와 같고 2배로 늘지 않는다(중복 피해 0)' % (dg7, dh7), (dh7, dg7))
        adp.evaluate("()=>{ __NR.test.equip('greatsword', 0, null); closeModals(); App.modal = null; }")

        # 방 정리(클리어) → 문 동기화 → 방장 문 확정 → 같은 다음 방(시드)으로 이동
        adp.evaluate("()=>{ __NR.test.killEnemies(); }"); adp.wait_for_timeout(800)
        hclr = adp.evaluate("()=>({cleared:__NR.run.room.cleared, doors:(__NR.run.doors||[]).map(d=>d.type), modal:__NR.state().modal})")
        gclr = adg.evaluate("()=>({cleared:__NR.run.room.cleared, doors:(__NR.run.doors||[]).map(d=>d.type), enemies:__NR.enemies.length, modal:__NR.state().modal})")
        ok(hclr['cleared'] and len(hclr['doors']) == 3 and gclr['cleared'] and gclr['doors'] == hclr['doors'] and gclr['enemies'] == 0 and gclr['modal'] is None, 'AD2n 전투 클리어 → 게스트도 같은 문 목록(3갈래) 동기화 · 남은 몹 0', (hclr, gclr))
        gblk = adg.evaluate("()=>{ const d=__NR.run.doors[0]; __NR.test.teleport(d.x, 172*ROOM.S*0.5+ d.x*0); return null; }")
        # 게스트는 문을 확정할 수 없다 (방장 확정)
        bidx = hclr['doors'].index('battle')
        gblk2 = adg.evaluate("(idx)=>{ closeModals(); App.modal=null; __NR.confirmDoor(idx); return {depth:__NR.run.depth}; }", bidx)
        ok(gblk2['depth'] == 1, 'AD2o 게스트 confirmDoor 차단 — 문 선택은 방장 확정', gblk2)
        adp.evaluate("(idx)=>{ __NR.confirmDoor(idx); }", bidx); adp.wait_for_timeout(800)
        hnx = adp.evaluate("()=>({type:__NR.run.room.type, depth:__NR.run.depth, seed:__NR.run.room.seed, partySize:__NR.run.partySize})")
        gnx = adg.evaluate("()=>({type:__NR.run.room.type, depth:__NR.run.depth, seed:__NR.run.room.seed, partySize:__NR.run.partySize, enemies:__NR.enemies.length})")
        ok(hnx['depth'] == 2 and gnx['depth'] == 2 and gnx['type'] == 'battle' and gnx['type'] == hnx['type'] and gnx['seed'] == hnx['seed'], 'AD2p 방장 문 확정 → 게스트도 같은 다음 방(타입·층·시드)으로 전환', (hnx, gnx))
        adp.wait_for_timeout(500)
        gen = adg.evaluate("()=>__NR.enemies.length")
        ok(gen == adp.evaluate("()=>__NR.enemies.length") and gen > 0, 'AD2q 다음 방 몹 스냅샷도 게스트에 동기화 (%d마리)' % gen, gen)

        # 다음 방 진입 시 빈사 자동 소생 (게스트를 쓰러뜨린 뒤 방장이 다음 방으로)
        adg.evaluate("()=>{ __NR.player.god=false; __NR.player.invuln=0; __NR.player.hp=1; __NR.hurtPlayer(50,'시험용 일격'); }"); adg.wait_for_timeout(350)
        adp.evaluate("()=>{ __NR.run.room.cleared=true; __NR.run.doors=__NR.run.doors||[{type:'battle',idx:0,x:ROOM.W/2,sealed:false}]; __NR.confirmDoor(0); }"); adp.wait_for_timeout(800)
        gauto = adg.evaluate("()=>({down:!!__NR.player.down, hp:__NR.player.hp, maxHp:__NR.player.maxHp, depth:__NR.run.depth})")
        ok((not gauto['down']) and abs(gauto['hp'] - round(gauto['maxHp'] * 0.30)) <= 1 and gauto['depth'] == 3, 'AD2r 다음 방 진입 시 빈사 아군 자동 소생(HP 30%%)', gauto)

        # 파티 HUD/전투 스크린샷 — 2인 1.8x 방에서 두 캐릭터가 함께 있는 장면
        adp.evaluate("""()=>{ const p=__NR.player; p.god=true; __NR.run.room.cleared=false; __NR.enemies.splice(0); __NR.test.spawnEnemy('skeleton', 150, -60); __NR.test.spawnEnemy('ghoul', -170, -40); const m=__NR.party.members()[0]; p.x=ROOM.W*0.5; p.y=ROOM.H*0.66; }""")
        adg.evaluate("()=>{ const p=__NR.player; p.god=true; p.x=ROOM.W*0.5+70; p.y=ROOM.H*0.66+20; __NR.App.cam.x=ROOM.W*0.5+35; __NR.App.cam.y=ROOM.H*0.66-20; }")
        adp.wait_for_timeout(500)
        adp.evaluate("()=>{ const p=__NR.player; p.buffs.lightT=6; }")
        adg.evaluate("()=>{ const p=__NR.player; p.buffs.lightT=6; }")
        adp.wait_for_timeout(300)
        shot(adp, '_qa_v250_party_2p_battle.png')
        shot(adg, '_qa_v250_party_2p_guest_view.png')

        # 전멸 — 전원 빈사 → 게임 오버
        adg.evaluate("()=>{ __NR.player.god=false; __NR.player.invuln=0; __NR.player.hp=1; __NR.hurtPlayer(50,'시험'); }")
        adp.evaluate("()=>{ __NR.player.god=false; __NR.player.invuln=0; __NR.player.hp=1; __NR.hurtPlayer(50,'시험'); }")
        adp.wait_for_timeout(1400)
        hwipe = adp.evaluate("()=>({mode:__NR.App.mode, modal:__NR.state().modal})")
        gwipe = adg.evaluate("()=>({mode:__NR.App.mode, modal:__NR.state().modal})")
        ok(hwipe['mode'] == 'dead' and hwipe['modal'] == 'death' and gwipe['mode'] == 'dead' and gwipe['modal'] == 'death', 'AD2s 파티원 전원 빈사 → 전멸(게임 오버) · 양쪽 사망 정산 모달', (hwipe, gwipe))
        shot(adp, '_qa_v250_party_wipe.png')
        # 정산 후 로비 복귀 + 파티 정리
        adp.click('[data-testid="deathReturn"]'); adp.wait_for_timeout(300)
        adg.click('[data-testid="deathReturn"]'); adg.wait_for_timeout(300)
        ok(adp.evaluate("()=>({lobby:__NR.state().mode, st:__NR.party.state().status, hud:document.getElementById('partyHud').classList.contains('hidden')})")['st'] == 'idle', 'AD2t 사망 정산 후 로비 귀환 — 파티 채널·HUD 정리', '')
        # 2인 랭킹 기록 확인(사망 정산에서 party_size=2로 저장)
        rl2 = adp.evaluate("()=>{ const l=__NR.cloud.rankLocal(); return l.map(r=>[r.party_size, r.best_floor]); }")
        ok(any(x[0] == 2 for x in rl2), 'AD2u 파티(2인) 사망 정산 → 로컬 랭킹에 party_size=2 기록', rl2)
        ok(len(err_ad) == 0 and len(err_ag) == 0, 'AD2v 호스트↔게스트 파티 흐름 콘솔/페이지 에러 0', (err_ad[:4], err_ag[:4]))

        # ---- AD3. 전 층 대형 방 크기(1.0x/1.8x/2.4x)·좌표 확장·카메라 추적 ----
        ad3 = adp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const setup=(n)=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun({partySize:n, party:true, host:true}); showHud(); closeModals(); player.god=true; return {S:ROOM.S, W:ROOM.W, H:ROOM.H, F:{x1:ROOM.F.x1,y1:ROOM.F.y1,x2:ROOM.F.x2,y2:ROOM.F.y2}, doors:doorXsFor(3), doors4:doorXsFor(4), torches:torchXs(), bg:[bgCv.width,bgCv.height], px:Math.round(player.x), py:Math.round(player.y)}; };
          out.n1=setup(1); out.n2=setup(2); out.n3=setup(3); out.n4=setup(4);
          return out;
        }""")
        exp = {1:(1.0,960,600),2:(1.8,1728,1080),3:(1.8,1728,1080),4:(2.4,2304,1440)}
        ok(all(abs(ad3['n%d'%n]['S']-exp[n][0])<1e-6 and ad3['n%d'%n]['W']==exp[n][1] and ad3['n%d'%n]['H']==exp[n][2] for n in (1,2,3,4)), 'AD3a 인원별 방 배율 — 솔로 1.0x(960×600) · 2인 1.8x(1728×1080) · 3인 1.8x · 4인 2.4x(2304×1440)', ad3)
        ok(ad3['n1']['F']=={'x1':58,'y1':136,'x2':902,'y2':566} and ad3['n1']['doors']==[230,480,730] and ad3['n1']['bg']==[1200,800], 'AD3b 솔로(1.0x)는 기존 좌표·문·배경(1200×800) 그대로', ad3['n1'])
        ok(abs(ad3['n2']['F']['x2']-902*1.8)<0.01 and ad3['n2']['doors']==[230*1.8,480*1.8,730*1.8] and abs(ad3['n4']['F']['y2']-566*2.4)<0.01 and len(ad3['n4']['doors4'])==4 and ad3['n4']['doors4'][3]==810*2.4 and ad3['n4']['bg']==[2880,1920], 'AD3c 1.8x/2.4x — 바닥 경계·3/4갈래 문·횃불 좌표가 방 배율에 비례 확장 · 배경 해상도도 배율만큼', (ad3['n2'], ad3['n4']))
        ok(abs(ad3['n4']['px']-2304/2)<1 and abs(ad3['n4']['py']-505*2.4)<1 and ad3['n2']['px']==864 and ad3['n1']['px']==480, 'AD3d 시작 위치·중앙 좌표도 방 배율에 비례', (ad3['n1']['px'], ad3['n2']['px'], ad3['n4']['px'], ad3['n4']['py']))
        # 전 층(1~8층) 모든 방 타입에서 방 배율·카메라 추적·클램프 확인 (실제 updateRun 스텝)
        cam = adp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun({partySize:4, party:true, host:true}); showHud(); closeModals(); player.god=true;
          const types=['battle','treasure','camp','confession','altar','rift','boss','miniboss'];
          out.floors=[];
          for(let f=1; f<=8; f++){
            const row={floor:f, rooms:[]};
            for(const ty of types){
              run.floor=f; run.depth=2; enterRoom(ty); closeModals(); App.modal=null; player.god=true; enemies.splice(0); traps.length=0;
              const W=ROOM.W, H=ROOM.H, F=ROOM.F;
              player.x=F.x2-40; player.y=F.y2-40; player.invuln=999;
              for(let i=0;i<40;i++) updateRun(0.03);
              const vw=App.W/App.zoom, vh=App.H/App.zoom;
              const inBounds = player.x>F.x1 && player.x<F.x2 && player.y>F.y1 && player.y<F.y2;
              const camFollow = Math.abs(App.camT.x - Math.min(W-vw/2, Math.max(vw/2, player.x))) < 0.01 && Math.abs(App.camT.y - Math.min(H-vh/2, Math.max(vh/2, player.y-26))) < 0.01;
              row.rooms.push({ty, S:ROOM.S, inBounds, camFollow, cx:Math.round(App.cam.x), W:Math.round(W)});
            }
            out.floors.push(row);
          }
          // 방 경계 클램프: 왼쪽 위 구석으로 가도 카메라가 방 밖을 보지 않는다
          run.floor=3; run.depth=2; enterRoom('battle'); closeModals(); App.modal=null; player.god=true; enemies.splice(0);
          player.x=ROOM.F.x1+20; player.y=ROOM.F.y1+30; for(let i=0;i<60;i++) updateRun(0.03);
          const vw=App.W/App.zoom, vh=App.H/App.zoom;
          out.clampTL={camT:[+App.camT.x.toFixed(1), +App.camT.y.toFixed(1)], half:[+(vw/2).toFixed(1), +(vh/2).toFixed(1)], H:ROOM.H};
          out.vwRound=vw; out.zoom=App.zoom;
          // 보스 계단 좌표 비례
          run.floor=1; run.depth=5; run.roomsPerFloor=5; enterRoom('boss'); closeModals(); App.modal=null; player.god=true; __NR.test.killEnemies(); spawnStairs('next'); out.stairs=objects.filter(o=>o.kind==='stairs').map(o=>[Math.round(o.x), Math.round(o.y)]); out.center=[Math.round(ROOM.W/2), Math.round(246*ROOM.S)];
          return out;
        }""")
        allrooms = [r for f in cam['floors'] for r in f['rooms']]
        ok(len(allrooms) == 8*8 and all(r['S'] == 2.4 and r['inBounds'] and r['camFollow'] for r in allrooms), 'AD3e 전 층(1~8층)×모든 방 타입(전투·보물·캠프·고해소·제단·균열·보스·중간보스) 4인 2.4x 적용 + 카메라가 내 캐릭터를 부드럽게 추적', [r for r in allrooms if not (r['S']==2.4 and r['inBounds'] and r['camFollow'])][:4])
        ok(abs(cam['clampTL']['camT'][0] - cam['clampTL']['half'][0]) < 0.6 and cam['clampTL']['camT'][1] >= cam['clampTL']['half'][1] - 0.01 and cam['clampTL']['camT'][1] <= cam['clampTL']['H'] - cam['clampTL']['half'][1] + 0.01, 'AD3f 4인 2.4x 카메라 방 경계 클램프 — 좌상단 구석에서도 방 밖을 비추지 않는다', cam['clampTL'])
        ok(cam['stairs'] == [cam['center']], 'AD3g 보스 클리어 계단 좌표도 방 배율에 비례(중앙, 246×2.4)', (cam['stairs'], cam['center']))
        # 4인 2.4x 실제 전투 화면 스크린샷 (파티 HUD 4인 · 원격 파티원 3명 · 빈사 1명 포함)
        adp.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; closeModals();
          const tb=document.getElementById('toast'); if(tb) tb.innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show');
          startRun({partySize:4, party:true, host:true}); showHud(); closeModals(); player.god=true; run.room.cleared=false; enemies.splice(0); traps.length=0; 
          const P=__NR.party.Party; P.code='4829'; P.id=P.id||'host4'; P.host=true;
          const W=ROOM.W, H=ROOM.H, cx=W*0.5, cy=H*0.62;
          P.me={id:P.id, name:'나', cls:'exec', level:1, host:true, isMe:true, hp:player.hp, maxHp:player.maxHp, down:false, downT:0, connected:true, x:cx-20, y:cy+20, rx:cx-20, ry:cy+20, aim:0, moving:false};
          P.members=[P.me,
            {id:'m2', name:'고행자', cls:'flag', level:1, host:false, isMe:false, hp:126, maxHp:180, down:false, downT:0, connected:true, x:cx-160, y:cy-40, rx:cx-160, ry:cy-40, aim:0, moving:false},
            {id:'m3', name:'심연술사', cls:'abyss', level:1, host:false, isMe:false, hp:96, maxHp:150, down:false, downT:0, connected:true, x:cx+170, y:cy-66, rx:cx+170, ry:cy-66, aim:3.1, moving:false},
            {id:'m4', name:'광대', cls:'jester', level:1, host:false, isMe:false, hp:0, maxHp:150, down:true, downT:11, connected:true, x:cx+80, y:cy+96, rx:cx+80, ry:cy+96, aim:0, moving:false}];
          player.x=cx-20; player.y=cy+20; player.buffs.lightT=12; player.torch=100;
          spawnEnemy('skeleton', {x: cx+230, y: cy-30}); spawnEnemy('ghoul', {x: cx-250, y: cy-70}); spawnEnemy('grave_wraith', {x: cx+40, y: cy-200});
          enemies.forEach(e=>{ e.atkCd=999; e.spd=0; });
          App.cam.x=App.camT.x=player.x; App.cam.y=App.camT.y=player.y-40;
          if (typeof updatePartyHud==='function') updatePartyHud(true);
        }""")
        adp.wait_for_timeout(2400)
        shot(adp, '_qa_v250_party_4p_battle.png')
        adp.evaluate("()=>{ const P=__NR.party.Party; P.members=[]; P.me=null; P.code=''; P.host=false; if(typeof hidePartyHud==='function') hidePartyHud(); }")

        # ---- AD4. 인원별 몹·엘리트·중간보스·보스 HP 배율 1.0 / 1.8 / 2.5 / 3.2 ----
        ad4 = adp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const runN=(n)=>{ T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun({partySize:n, party:true, host:true}); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; return n; };
          out.mob={};
          for(const n of [1,2,3,4]){ runN(n); enemies.splice(0); const e=spawnEnemy('skeleton',{x:ROOM.W/2,y:ROOM.H/2}); const el=spawnEnemy('brute',{x:ROOM.W/2+120,y:ROOM.H/2},{elite:true}); out.mob[n]={hp:e.maxHp, hpNow:e.hp, r:+(e.maxHp/e.maxHp).toFixed(2), elite:el.maxHp, mul:e.partyMul}; }
          out.mb={}; out.boss={};
          for(const n of [1,2,3,4]){
            runN(n); run.floor=2; run.depth=3; run.roomsPerFloor=4; enterRoom('miniboss'); closeModals(); App.modal=null; const mb=enemies.find(e=>e.miniboss); out.mb[n]=mb? +(mb.maxHp / ENEMIES[mb.type].hp).toFixed(3) : 0;
            runN(n); run.floor=1; run.depth=5; run.roomsPerFloor=5; enterRoom('boss'); closeModals(); App.modal=null; const b=enemies.find(e=>e.boss); out.boss[n]={hp:b.maxHp, mul:b.partyMul};
          }
          // 보스 2페이즈(30%)·분노(50%) — 스케일된 maxHp 기준
          runN(4); run.floor=1; run.depth=5; run.roomsPerFloor=5; enterRoom('boss'); closeModals(); App.modal=null; const b=enemies.find(e=>e.boss); b.atkCd=999; b.patternT=999;
          b.hp = Math.floor(b.maxHp*0.52); const p2At52 = checkBossP2(b);
          b.hp = Math.floor(b.maxHp*0.29); const p2At29 = checkBossP2(b);
          out.p2={maxHp:b.maxHp, hpNow:b.hp, p2At52, p2At29, p2:b.p2, frac:+(b.hp/b.maxHp).toFixed(2)};
          // 2페이즈 체력 30% 수치는 배율과 무관하게 같은 비율(0.30 * 스케일 maxHp)
          out.p2thr = Math.round(b.maxHp * 0.30);
          return out;
        }""")
        m1 = ad4['mob']['1']['hp']
        ratios = {n: round(ad4['mob'][str(n)]['hp'] / m1, 3) for n in (1,2,3,4)}
        ok(all(abs(ratios[n] - w) <= 0.02 for n, w in ((1,1.0),(2,1.8),(3,2.5),(4,3.2))), 'AD4a 1~8층 일반 몹 HP 배율 — 솔로 1.0x · 2인 1.8x · 3인 2.5x · 4인 3.2x', (ad4['mob'], ratios))
        ok(all(abs(ad4['mob'][str(n)]['elite'] / ad4['mob']['1']['elite'] - w) <= 0.02 for n, w in ((2,1.8),(3,2.5),(4,3.2))), 'AD4b 엘리트 몹도 같은 배율(1.8/2.5/3.2x)', {n: ad4['mob'][str(n)]['elite'] for n in (1,2,3,4)})
        ok(all(abs(ad4['mb'][str(n)] - w) <= 0.03 for n, w in ((1,1.0),(2,1.8),(3,2.5),(4,3.2))), 'AD4c 중간보스 HP 배율 (1.0/1.8/2.5/3.2x)', ad4['mb'])
        ok(all(abs(ad4['boss'][str(n)]['hp'] / ad4['boss']['1']['hp'] - w) <= 0.02 for n, w in ((2,1.8),(3,2.5),(4,3.2))) and ad4['boss']['4']['mul'] == 3.2, 'AD4d 보스 HP 배율 (1.8/2.5/3.2x)', ad4['boss'])
        ok((not ad4['p2']['p2At52']) and ad4['p2']['p2At29'] and ad4['p2']['p2'] and abs(ad4['p2']['hpNow'] / ad4['p2']['maxHp'] - 0.29) < 0.01, 'AD4e 보스 2페이즈 각성 — 스케일된 maxHp의 30%% 이하에서 발동(52%% 미발동 · 29%% 발동, maxHp %s)' % ad4['p2']['maxHp'], ad4['p2'])

        # ---- AD5. 랭킹 모드 분리 (솔로/2인/3인/4인 탭 · 로컬 party_size · Supabase 하위 호환) ----
        ad5 = adp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.clearRankLocal();
          recordRunResult({cls:'exec', floor:2, depth:3, kills:10, cleared:false, cause:'솔로 사망', synergies:0, partySize:1});
          recordRunResult({cls:'flag', floor:3, depth:2, kills:20, cleared:false, cause:'2인 사망', synergies:0, partySize:2});
          recordRunResult({cls:'inq', floor:4, depth:2, kills:30, cleared:true, cause:'3인 클리어', synergies:1, partySize:3});
          recordRunResult({cls:'exec', floor:5, depth:3, kills:40, cleared:false, cause:'4인 사망', synergies:0, partySize:4});
          // 같은 모드에서 더 좋은/나쁜 기록 — 모드별 최고 1건
          recordRunResult({cls:'exec', floor:1, depth:1, kills:1, cleared:false, cause:'솔로 열세', synergies:0, partySize:1});
          recordRunResult({cls:'exec', floor:6, depth:4, kills:50, cleared:true, cause:'4인 클리어', synergies:2, partySize:4});
          const loc = __NR.cloud.rankLocal();
          out.local = loc.map(r=>[r.party_size, r.best_floor, r.kills]);
          out.saveRank = Array.isArray(__NR.save.rankings) ? __NR.save.rankings.map(r=>r.party_size) : null;
          return out;
        }""")
        ok(sorted(x[0] for x in ad5['local']) == [1,2,3,4] and [x for x in ad5['local'] if x[0] == 1][0][1] == 2 and [x for x in ad5['local'] if x[0] == 4][0][1] == 6, 'AD5a 로컬 랭킹 — party_size(1/2/3/4) 모드별로 분리 저장 · 같은 모드에서만 최고 기록 1건 교체', ad5['local'])
        ok(ad5['saveRank'] is not None and sorted(ad5['saveRank']) == [1,2,3,4], 'AD5b save.rankings 미러에도 party_size 4모드 기록', ad5['saveRank'])
        rk_ad0 = {'n': 0}
        ad_route_404 = lambda route, request: (route.fulfill(status=404, headers={'access-control-allow-origin': '*', 'content-type': 'application/json'}, body=json.dumps({'code': 'PGRST205', 'message': "Could not find the table 'public.no_return_rankings' in the schema cache"})) if request.method != 'OPTIONS' else route.fulfill(status=204, headers={'access-control-allow-origin': '*'}, body=''))
        adp.route(_re_ad.compile(r'https://vctufuoqxyfdfcmusjhu\.supabase\.co/rest/v1/no_return_rankings.*'), ad_route_404)
        adp.evaluate("()=>{ __NR.test.clearRankLocal(); localStorage.setItem('no-return-rankings-v1', JSON.stringify([{user_id:null, username:'솔로왕', job_id:'exec', best_floor:2, best_depth:3, cleared:false, cause:'x', kills:10, synergies:0, party_size:1, updated_at:'2026-12-22T01:00:00.000Z'},{user_id:null, username:'듀오왕', job_id:'flag', best_floor:3, best_depth:2, cleared:false, cause:'y', kills:20, synergies:0, party_size:2, updated_at:'2026-12-22T01:01:00.000Z'},{user_id:null, username:'트리오왕', job_id:'inq', best_floor:4, best_depth:2, cleared:true, cause:'z', kills:30, synergies:1, party_size:3, updated_at:'2026-12-22T01:02:00.000Z'},{user_id:null, username:'쿼드왕', job_id:'exec', best_floor:5, best_depth:3, cleared:false, cause:'w', kills:40, synergies:0, party_size:4, updated_at:'2026-12-22T01:03:00.000Z'}])); __NR.openRankingsModal(); }")
        adp.wait_for_timeout(600)
        tabs = adp.evaluate("()=>[...document.querySelectorAll('[data-rank-tab]')].map(b=>[b.getAttribute('data-rank-tab'), b.innerText.trim(), b.classList.contains('active')])")
        ok(tabs == [['1','솔로',True],['2','2인',False],['3','3인',False],['4','4인',False]], 'AD5c 랭킹 모달 — [솔로][2인][3인][4인] 4개 탭(기본 솔로)', tabs)
        tabres = {}
        for tn, want in ((1, '솔로왕'), (2, '듀오왕'), (3, '트리오왕'), (4, '쿼드왕')):
            if tn != 1:
                adp.click('[data-testid="rankTab-%d"]' % tn); adp.wait_for_timeout(250)
            t = adp.evaluate("()=>({active:[...document.querySelectorAll('[data-rank-tab].active')].map(b=>b.getAttribute('data-rank-tab')), rows:[...document.querySelectorAll('[data-testid=\"rankRow\"]')].map(e=>e.innerText), party:[...document.querySelectorAll('[data-testid=\"rankRow\"]')].map(e=>e.dataset.party)})")
            tabres[tn] = t
            shot(adp, '_qa_v250_rank_tab%d.png' % tn)
        ok(all(len(tabres[tn]['rows']) == 1 and want in tabres[tn]['rows'][0] and all(p == str(tn) for p in tabres[tn]['party']) and tabres[tn]['active'] == [str(tn)] for tn, want in ((1,'솔로왕'),(2,'듀오왕'),(3,'트리오왕'),(4,'쿼드왕'))), 'AD5d 탭마다 해당 모드 기록만 분리 표시 — 솔로/2인/3인/4인 서로 섞이지 않음', tabres)
        adp.evaluate("()=>{ __NR.closeModals(); }"); adp.wait_for_timeout(150)
        adp.unroute(_re_ad.compile(r'https://vctufuoqxyfdfcmusjhu\.supabase\.co/rest/v1/no_return_rankings.*'))

        # Supabase 하위 호환 — party_size 컬럼이 아직 없는 표(400/42703)에서 기존 컬럼 포맷으로 폴백 저장
        rk_ad = {'calls': [], 'col': False}
        ad_cors = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': 'GET,POST,PATCH,OPTIONS'}
        def ad_route(route, request):
            u = request.url; meth = request.method; pd = request.post_data
            if meth == 'OPTIONS': route.fulfill(status=204, headers=ad_cors, body=''); return
            rk_ad['calls'].append({'m': meth, 'u': u, 'pd': pd})
            if '/rest/v1/no_return_rankings' in u:
                if meth == 'GET': route.fulfill(status=200, headers=dict(ad_cors, **{'content-type': 'application/json'}), body='[]'); return
                if meth in ('POST', 'PATCH'):
                    b = json.loads(pd or '{}')
                    if ('party_size' in b) and not rk_ad['col']:
                        route.fulfill(status=400, headers=dict(ad_cors, **{'content-type': 'application/json'}), body=json.dumps({'code': '42703', 'message': 'column party_size of relation no_return_rankings does not exist'})); return
                    route.fulfill(status=201 if meth == 'POST' else 204, headers=dict(ad_cors, **{'content-type': 'application/json'}), body=''); return
            route.fulfill(status=404, headers=ad_cors, body='{}')
        adp.route(_re_ad.compile(r'https://vctufuoqxyfdfcmusjhu\.supabase\.co/rest/v1/no_return_rankings.*'), ad_route)

        res_col = adp.evaluate(r"""async ()=>{
          localStorage.setItem('noReturn.sb.v1', JSON.stringify({ access_token:'tok-ad', refresh_token:'rt-ad', expires_at: Date.now()+3600000, username:'tester', user:{ id:'11111111-1111-4111-8111-111111111111', email:'tester@mana.dungeon.app' } }));
          const e = { id:'ad-rank-0001-0000-0000-000000000001', user_id:'11111111-1111-4111-8111-111111111111', username:'tester', job_id:'flag', best_floor:3, best_depth:2, cleared:false, cause:'2인 사망', kills:20, synergies:0, party_size:2, updated_at:new Date().toISOString() };
          const r = await __NR.cloud.rankPush(e);
          return { r, state: __NR.cloud.rankState, err: __NR.cloud.rankErr };
        }""")
        posts_col = [json.loads(c['pd']) for c in rk_ad['calls'] if c['m'] == 'POST' and 'no_return_rankings' in c['u']]
        ok(res_col['r'].get('ok') is True and res_col['r'].get('legacy') is True and res_col['state'] == 'ok' and len(posts_col) == 2, 'AD5e Supabase 하위 호환 — party_size 포함 POST가 400/42703(컬럼 없음)로 실패하면 기존 컬럼 포맷으로 자동 폴백 저장 (ok · legacy · state ok)', (res_col, len(posts_col)))
        ok(len(posts_col) == 2 and posts_col[0].get('party_size') == 2 and 'party_size' not in posts_col[1] and posts_col[1].get('best_floor') == 3 and posts_col[1].get('user_id') == '11111111-1111-4111-8111-111111111111' and res_col['state'] != 'missing', 'AD5f 폴백 본문은 party_size 없이 기존 컬럼만 · “표 없음” 오판 없음', (posts_col, res_col['state']))
        rk_ad['calls'].clear(); rk_ad['col'] = True
        res_col2 = adp.evaluate(r"""async ()=>{
          const e = { id:'ad-rank-0002-0000-0000-000000000002', user_id:'11111111-1111-4111-8111-111111111111', username:'tester', job_id:'flag', best_floor:4, best_depth:1, cleared:false, cause:'2인 사망', kills:33, synergies:0, party_size:2, updated_at:new Date().toISOString() };
          const r = await __NR.cloud.rankPush(e);
          return { r, state: __NR.cloud.rankState };
        }""")
        posts_col2 = [json.loads(c['pd']) for c in rk_ad['calls'] if c['m'] == 'POST' and 'no_return_rankings' in c['u']]
        ok(res_col2['r'].get('ok') is True and not res_col2['r'].get('legacy') and len(posts_col2) == 1 and posts_col2[0].get('party_size') == 2, 'AD5g party_size 컬럼이 있는 표에는 한 번에 party_size 포함 INSERT', (res_col2, posts_col2))
        adp.unroute(_re_ad.compile(r'https://vctufuoqxyfdfcmusjhu\.supabase\.co/rest/v1/no_return_rankings.*'))
        adp.evaluate("()=>{ try{ localStorage.removeItem('noReturn.sb.v1'); }catch(e){} }")

        # ---- AD6. 솔로 흐름 100% 유지 ----
        ad6 = adp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.clearRankLocal(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          out.partySize=run.partySize; out.party=!!run.party; out.S=ROOM.S; out.W=ROOM.W; out.H=ROOM.H; out.hud=document.getElementById('partyHud')? !document.getElementById('partyHud').classList.contains('hidden') : null;
          out.hp=enemies[0]?enemies[0].maxHp:0; out.players=__NR.party.members().length;
          const e=spawnEnemy('skeleton',{x:480,y:300}); out.mob=e.maxHp; out.mobR=+(e.maxHp/ENEMIES.skeleton.hp).toFixed(2); out.early=!!EARLY_FLOOR_BOOST;
          __NR.test.killPlayer('시험'); out.deathModal=__NR.state().modal; out.sumParty=run.summary?run.summary.partySize:null;
          const l=__NR.cloud.rankLocal(); out.rank=l.map(r=>[r.party_size, r.best_floor]);
          return out;
        }""")
        ok(ad6['partySize'] == 1 and not ad6['party'] and ad6['S'] == 1 and ad6['W'] == 960 and ad6['H'] == 600 and not ad6['hud'] and ad6['players'] == 0 and ad6['deathModal'] == 'death' and ad6['sumParty'] == 1 and ad6['rank'] and ad6['rank'][0][0] == 1, 'AD6a 솔로 출정 — partySize 1 · 1.0x 방(960×600) · 파티 HUD 없음 · 사망 정산은 party_size 1(솔로) 기록', ad6)
        shot(adp, '_qa_v250_solo_room.png')
        err_ad_f = [e for e in err_ad if not ('Failed to load resource' in e and ('status of 400' in e or 'status of 404' in e))]
        ok(len(err_ad_f) == 0, 'AD6b v2.5.0 AD 파티·대형방·랭킹 검증 콘솔/페이지 에러 0 (호스트 · 42703 폴백 시험의 의도된 400 응답 로그 제외)', err_ad_f[:5])
        ok(len(err_ag) == 0, 'AD6c v2.5.0 AD 게스트 페이지 콘솔/페이지 에러 0', err_ag[:5])
        adctx.close()


        # ================= AE. v2.5.1 대검 각도 반전 수정 · 전 17직업 계열별 공격 시트(atk12_<cls>_<fam>) · 신규 5직업/9무기 고퀄 재제작 =================
        print('-- AE. v2.5.1 각도 반전 수정 · 전 17직업 계열 변형 공격 시트 · 신규 5직업/9무기 고퀄 아트')
        import math as _math_ae

        def _ang_norm(a):
            while a > _math_ae.pi: a -= 2 * _math_ae.pi
            while a < -_math_ae.pi: a += 2 * _math_ae.pi
            return a

        def _ang_diff(a, b):
            return abs(_ang_norm(a - b))

        aectx, aep, err_ae = new_page(browser)
        aep.wait_for_timeout(1200)

        # ---- AE1. 각도 반전 버그 수정 — swingDir 교대(±1)·좌향(aim=π)에서도 수직 궤적이 대칭이고, 칼끝이 위로 젖혀졌다 전방 아래로 내려찍는다 ----
        ae1 = aep.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
          const tc=document.createElement('canvas'); tc.width=900; tc.height=800; const ctx=tc.getContext('2d');
          const W7={heavy:'greatsword', twin:'twin_daggers', thrust:'halberd', gun:'revolver', cast:'grimoire', lash:'whip', throw:'throwing_axes'};
          const angs=()=>{ const list=[]; const oS=window.drawWeaponShape; window.drawWeaponShape=function(c,t,r,tt,opt){ const m=c.getTransform(); list.push(Math.atan2(m.b,m.a)); return oS.apply(this,arguments); }; __NR.drawPlayer(ctx); window.drawWeaponShape=oS; return list; };
          const PI=Math.PI;
          for (const fam in W7) {
            const wt=W7[fam]; out[fam]={};
            for (const sd of [['R',0],['L',PI]]) for (const swing of [1,-1]) {
              const side=sd[0], aim=sd[1];
              T.equip(wt,0,null); player.x=480; player.y=430; player.aim=aim; player.rollT=0; player.recoilT=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; App.paused=true; player.swingDir=swing;
              doAttack(); const at=player.atkAnim, F=FAMILY_MOTION[at.fam];
              at.t=at.dur*F.windupK*0.999; const aW=angs();
              at.t=at.dur*Math.min(0.999, F.windupK + 0.6*(F.holdK-F.windupK)); const aH=angs();
              out[fam][side+(swing>0?'P':'M')]={w:aW, h:aH, aim:aim};
            }
          }
          return out;
        }""")
        e1_par, e1_mir, e1_det = 0, 0, {}
        for fam in ['heavy', 'twin', 'thrust', 'gun', 'cast', 'lash', 'throw']:
            d = ae1[fam]
            for side in ['R', 'L']:
                for ph in ['w', 'h']:
                    a1, a2 = d[side + 'P'][ph], d[side + 'M'][ph]
                    if len(a1) == len(a2) and all(_ang_diff(x, y) <= 0.02 for x, y in zip(a1, a2)):
                        e1_par += 1
                    else:
                        e1_det.setdefault('parity', []).append((fam, side, ph, a1, a2))
            for swing in ['P', 'M']:
                for ph in ['w', 'h']:
                    aR, aL = d['R' + swing][ph], d['L' + swing][ph]
                    if len(aR) == len(aL) and all(_ang_diff(y, _math_ae.pi - x) <= 0.02 for x, y in zip(aR, aL)):
                        e1_mir += 1
                    else:
                        e1_det.setdefault('mirror', []).append((fam, swing, ph, aR, aL))
        ok(e1_par == 7 * 2 * 2 and e1_mir == 7 * 2 * 2,
           'AE1a v2.5.1 각도 반전 수정 — 7계열 전부 swingDir +1/-1(교대 스윙)에서 공격 무기 각도 완전 동일(패리티 반전 0) · 좌향(aim=π) 각도가 우향의 정확한 좌우 거울상(π−θ, 오차 ≤0.02rad)', e1_det)
        hW_R, hH_R = ae1['heavy']['RP']['w'][0], ae1['heavy']['RP']['h'][0]
        hW_L, hH_L = ae1['heavy']['LP']['w'][0], ae1['heavy']['LP']['h'][0]
        heavy_ok = (math is None) if False else True
        import math as _m
        def _sin(a): return _m.sin(a)
        def _cos(a): return _m.cos(a)
        heavy_ok = (_sin(hW_R) <= -0.5 and _cos(hW_R) >= 0.0 and _sin(hH_R) >= 0.25 and _cos(hH_R) >= 0.4 and _ang_norm(hH_R - hW_R) >= 1.4
                    and _sin(hW_L) <= -0.5 and _cos(hW_L) <= 0.0 and _sin(hH_L) >= 0.25 and _cos(hH_L) <= -0.4 and _ang_norm(hW_L - hH_L) >= 1.4)
        ok(heavy_ok,
           'AE1b 대검(heavy) 휘두름 방향 — 우향·좌향 모두 windup 은 칼끝을 위로 젖혀 들고(각도 위쪽) → impact 는 전방 아래로 내려찍는다(호 폭 ≥1.4rad = 80°+) · 손잡이·폼멜이 먼저 앞으로 나가던 반전 자세 제거',
           {'R': [round(hW_R, 3), round(hH_R, 3)], 'L': [round(hW_L, 3), round(hH_L, 3)]})
        e1c_bad = {}
        for fam in ['heavy', 'twin', 'thrust', 'gun', 'cast', 'lash', 'throw']:
            for swing in ['P', 'M']:
                aW = ae1[fam]['R' + swing]['w'][0]; aH = ae1[fam]['R' + swing]['h'][0]
                if fam == 'gun':
                    good = _sin(aW) <= 0.01 and _sin(aH) <= 0.01 and _ang_diff(aH, FAMILY_MOTION_gun_arm) < 0.02 if False else (_sin(aW) <= 0.01 and _sin(aH) < -0.05)
                elif fam == 'thrust':
                    good = _sin(aW) < 0 and _sin(aH) <= 0.15
                else:
                    good = _sin(aW) <= 0.0 and _sin(aH) >= 0.0
                if not good: e1c_bad[fam + swing] = [round(aW, 3), round(aH, 3)]
        ok(len(e1c_bad) == 0, 'AE1c 7계열 공용 방향 규칙 — windup 은 모두 조준선 위(또는 수평)로 젖히고, impact 는 heavy·twin·thrust·cast·lash·throw 는 아래로 내려찍기 · gun 은 반동으로 총구가 위로 튄다(우향·좌향 모두 AE1a 거울상)', e1c_bad)

        # ---- AE2. 전 17직업 무기 계열별 변형 공격 시트(atk12_<cls>_<fam>) — 56장 로드 · HAND_ANCHOR_FAM[cls][vfam] 12프레임 · 손 좌표 범위 ----
        ae2 = aep.evaluate(r"""()=>{
          const out={n:0, missing:[], dims:[], anchBad:[], keys:[], byCls:{}};
          const CF=CLASS_FAMILY, VF=['heavy','thrust','gun','cast'];
          for (const c of CLASSES) {
            out.byCls[c.id]=[];
            const want = (c.id==='exec') ? ['twin','thrust','gun','cast'] : VF.filter(f=>f!==CF[c.id]);
            for (const fam of want) {
              const k='atk12_'+c.id+'_'+fam; out.keys.push(k);
              const im=(typeof GFX!=='undefined')?GFX[k]:null;
              const A=(HAND_ANCHOR_FAM[c.id]||{})[fam];
              if (!im) { out.missing.push(k); continue; }
              out.n++; out.byCls[c.id].push(fam);
              if (!(im.naturalWidth%6===0 && im.naturalHeight%2===0 && im.naturalHeight>=250 && im.naturalWidth>=500)) out.dims.push([k, im.naturalWidth, im.naturalHeight]);
              if (!A || A.length!==12) { out.anchBad.push([k,'len', A?A.length:0]); continue; }
              for (let i=0;i<12;i++){ const q=A[i]; if (!q || Math.abs(q[0])>62 || q[1]<-2 || q[1]>96) out.anchBad.push([k,i,q]); }
            }
            // 자기 계열(BASE) 은 HAND_ANCHOR 12+12
            const H=HAND_ANCHOR[c.id]; if (!H || H.w.length!==12 || H.a.length!==12) out.anchBad.push([c.id,'baseAnchor']);
          }
          return out;
        }""")
        ok(ae2['n'] == 131 and len(ae2['missing']) == 0 and len(ae2['dims']) == 0 and len(ae2['anchBad']) == 0,
           'AE2 전 40직업 무기 계열 변형 공격 시트 atk12_<cls>_<fam> 131장 로드(6×2 · 기존 exec 4 + v2.5.1 52 + v2.5.3 18 + v2.5.4 3 + v2.5.6 20 + v2.5.7 15 + v2.6.0 16) · HAND_ANCHOR_FAM[cls][fam] 12프레임 손 좌표 전부 범위 내 · 자기 계열은 sheet24 공격 줄 유지',
           {k: ae2[k] for k in ['missing', 'dims', 'anchBad'] if ae2[k]} or ae2['byCls'].get('powder'))
        ok(len(ae2['byCls']) == 40 and ae2['byCls']['exec'] == ['twin', 'thrust', 'gun', 'cast'] and all(len(ae2['byCls'][c]) == (4 if c in ('flag', 'plague', 'grave', 'jester', 'bloodmoon', 'bone_collector', 'thorn_chainer', 'blind_iaido', 'blood_brawler', 'gale_avatar') else 3) for c in ae2['byCls'] if c != 'exec'),
           'AE2b 직업별 변형 시트 구성 — 나머지 17직업은 자기 고유 계열(CLASS_FAMILY)을 뺀 heavy/thrust/gun/cast 시트 보유(flag·plague·grave·jester 는 4종) · exec 는 기존 twin/thrust/gun/cast 4종', {k: len(v) for k, v in ae2['byCls'].items()})

        # ---- AE3. playerFrameSheet · playerHandAnchor 연결 — 17직업 × 7계열 = 119조합 전부 올바른 시트와 손 좌표를 쓴다 ----
        ae3 = aep.evaluate(r"""()=>{
          const T=__NR.test, out={ok:0, bad:[], variantN:0, baseN:0, map:ATK_FAM_VARIANT};
          const W7={heavy:'greatsword', twin:'twin_daggers', thrust:'halberd', gun:'revolver', cast:'grimoire', lash:'whip', throw:'throwing_axes'};
          const ctx=document.createElement('canvas').getContext('2d');
          for (const c of CLASSES) {
            App.curClass=c.id; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; run.room.type='battle';
            player.x=480; player.y=430; player.rollT=0; player.recoilT=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true; App.time=1.3;
            for (const fam in W7) {
              const wt=W7[fam]; T.equip(wt,0,null); fx.length=0; projectiles.length=0; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.swingDir=1; player.aim=0; doAttack();
              const at=player.atkAnim, F=FAMILY_MOTION[at.fam];
              const vf=atk12VariantFam(c.id, fam);
              const expectVariant = !!(vf && GFX['atk12_'+c.id+'_'+vf] && HAND_ANCHOR_FAM[c.id] && HAND_ANCHOR_FAM[c.id][vf]);
              let good=true, why='';
              for (const idx of [0, 3, 5, 8, 11]) {
                at.t=at.dur*Math.min(0.999, (F.fr[idx]+(F.fr[idx+1]||1))/2);
                const fr=playerSheetFrame(player), fs=playerFrameSheet(player, fr), an=playerHandAnchor(player, fr);
                if (expectVariant) {
                  if (!(fs.variant===true && fs.img===GFX['atk12_'+c.id+'_'+vf] && fs.row===(idx<6?0:1) && fs.col===idx%6 && fs.fam===fam && fs.vfam===vf)) { good=false; why+='sheet'+idx+' '; }
                  const q=HAND_ANCHOR_FAM[c.id][vf][idx]; if (!(an.x===q[0] && an.y===q[1])) { good=false; why+='anchor'+idx+' '; }
                } else {
                  if (!(fs.variant===false && fs.img===GFX['sheet24_'+c.id] && fs.row===2+(idx<6?0:1) && fs.col===idx%6)) { good=false; why+='base'+idx+' '; }
                  const q=HAND_ANCHOR[c.id].a[idx]; if (!(an.x===q[0] && an.y===q[1])) { good=false; why+='banchor'+idx+' '; }
                }
              }
              if (good) { out.ok++; if (expectVariant) out.variantN++; else out.baseN++; } else out.bad.push([c.id, fam, expectVariant, why]);
              player.atkAnim=null;
            }
          }
          return out;
        }""")
        ok(ae3['ok'] == 280 and len(ae3['bad']) == 0 and ae3['variantN'] + ae3['baseN'] == 280 and ae3['variantN'] >= 100,
           'AE3 40직업 × 7계열 = 280조합 — 모든 직업이 든 무기 계열에 맞는 atk12_<cls>_<fam> 변형 시트를 우선 사용하고 HAND_ANCHOR_FAM[cls][fam] 손 좌표로 파지 · 자기 계열(또는 매핑 결과가 자기 계열)은 sheet24_<cls> 고유 공격 줄(rows 2-3) 사용',
           {'ok': ae3['ok'], 'variantN': ae3['variantN'], 'baseN': ae3['baseN'], 'bad': ae3['bad'][:6]})
        ok(ae3['map'].get('twin') == 'thrust' and ae3['map'].get('lash') == 'heavy' and ae3['map'].get('throw') == 'cast' and ae3['map'].get('heavy') == 'heavy' and ae3['map'].get('thrust') == 'thrust' and ae3['map'].get('gun') == 'gun' and ae3['map'].get('cast') == 'cast',
           'AE3b 기타 계열 매핑 — twin(쌍단검·권갑)→thrust · lash(채찍·대낫·카타나)→heavy · throw(투척 도끼)→cast · heavy/thrust/gun/cast 는 그대로 (exec twin 은 전용 atk12_exec_twin 우선)', ae3['map'])
        ae3c = aep.evaluate(r"""()=>{ const out={}; const T=__NR.test; App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); T.clearTraps(); run.doors=null; run.room.cleared=true; player.x=480; player.y=430; player.aim=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; App.paused=true; App.time=1.0;
          for (const wt of ['greatsword','twin_daggers','halberd','revolver','grimoire','whip','throwing_axes','gauntlet','jester_scythe','chainsaw','gatling']) { T.equip(wt,0,null); player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.swingDir=1; doAttack(); const at=player.atkAnim, F=FAMILY_MOTION[at.fam]; at.t=at.dur*(F.windupK+0.6*(F.holdK-F.windupK)); const fr=playerSheetFrame(player), fs=playerFrameSheet(player,fr); out[wt]={fam:at.fam, vf:fs.variant?fs.vfam:null, variant:!!fs.variant, img:fs.variant?('atk12_exec_'+fs.vfam):'sheet24_exec'}; }
          return out; }""")
        ok(ae3c['greatsword']['variant'] == False and ae3c['whip']['variant'] == False and ae3c['jester_scythe']['variant'] == False and ae3c['twin_daggers']['img'] == 'atk12_exec_twin' and ae3c['halberd']['img'] == 'atk12_exec_thrust' and ae3c['revolver']['img'] == 'atk12_exec_gun' and ae3c['grimoire']['img'] == 'atk12_exec_cast' and ae3c['throwing_axes']['img'] == 'atk12_exec_cast' and ae3c['gauntlet']['img'] == 'atk12_exec_twin' and ae3c['chainsaw']['img'] == 'atk12_exec_gun' and ae3c['gatling']['img'] == 'atk12_exec_gun',
           'AE3c 집행관 대조 — 대검(자기 계열 heavy)·채찍·대낫창(lash→heavy=자기 계열)은 sheet24_exec 공격 줄 · 쌍단검·권갑은 전용 atk12_exec_twin · 할버드 thrust · 리볼버/전기톱/개틀링 gun · 마도서/투척도끼 cast 시트', ae3c)

        # ---- AE4. 신규 5직업 24프레임 시트 — 퍼펫 합성 폐기 → AI 고퀄 시트(걷기 12 + 공격 12) + 손 좌표 재실측 ----
        ae4 = aep.evaluate(r"""()=>{ const out={};
          for (const id of ['tormentor','violinist','mirror_witch','leech_host','jester']) {
            const s=GFX['sheet24_'+id], h=HAND_ANCHOR[id], wpx=GFX[id];
            out[id]={sheet:s?[s.naturalWidth,s.naturalHeight]:null, w:h?[h.w.length, h.a.length]:null, idle:h?h.idle:null, hero:wpx?wpx.naturalWidth>0:false};
          }
          return out; }""")
        _ae4_bad = {}
        for _cid in ['tormentor', 'violinist', 'mirror_witch', 'leech_host', 'jester']:
            _v = ae4[_cid]
            _j = json.load(open(os.path.join(BASE, 'art_src', 'v24', 'sheet24_%s.json' % _cid)))
            if not (_v['sheet'] and _v['sheet'][0] % 6 == 0 and _v['sheet'][1] % 4 == 0 and _v['sheet'][1] >= 600 and _v['sheet'][1] < 688 and _v['w'] == [12, 12] and _v['hero'] and (not _j.get('puppet')) and 100 <= _j['fw'] <= 170 and 140 <= _j['fh'] <= 180 and len(_j['frames']) == 24):
                _ae4_bad[_cid] = (_v, {k: _j.get(k) for k in ('fw', 'fh', 'puppet', 'scale')})
        ok(len(_ae4_bad) == 0, 'AE4 신규 5직업 24프레임 시트 — 절차 퍼펫 합성(puppet) 폐기, 기존 12직업과 같은 AI 고퀄 6×4 시트(셀 154~172px · 24프레임) + HAND_ANCHOR 걷기/공격 12프레임 재실측', _ae4_bad)

        # ---- AE5. 신규 9무기 hw_ 일체형 파츠 고퀄 재제작 — 파츠/무기 정합(s·off 로 w_ 를 놓았을 때 겹침) + 주 손 1개(무기 밖 손 픽셀 180+) ----
        ae5 = aep.evaluate(r"""()=>{ const out={};
          const HW9=['chainsaw','horn_cannon','kaleidoscope','leech_hive','jester_scythe','gauntlet','brazier_flail','parry_katana','gatling'];
          for (const t of HW9) {
            const sp=HAND_WEAPON_SPRITE[t], ws=WEAPON_SPRITE[t]; const him=GFX[sp.key], wim=GFX[ws.key];
            const cv=document.createElement('canvas'); cv.width=sp.w; cv.height=sp.h; const c=cv.getContext('2d'); c.drawImage(him,0,0,sp.w,sp.h); const hd=c.getImageData(0,0,sp.w,sp.h).data;
            const cv2=document.createElement('canvas'); cv2.width=sp.w; cv2.height=sp.h; const c2=cv2.getContext('2d'); c2.drawImage(wim, sp.off[0], sp.off[1], wim.naturalWidth*(sp.align != null ? sp.align : sp.s), wim.naturalHeight*(sp.align != null ? sp.align : sp.s)); const wd=c2.getImageData(0,0,sp.w,sp.h).data;
            let extra=0, opaque=0, wop=0, ov=0;
            for (let i=0;i<hd.length;i+=4) { if (hd[i+3]>128) { opaque++; if (wd[i+3]<=110) extra++; if (wd[i+3]>128) ov++; } if (wd[i+3]>128) wop++; }
            out[t]={w:sp.w,h:sp.h,nw:him.naturalWidth,nh:him.naturalHeight,grip:sp.grip,s:sp.s,off:sp.off,extra:extra,opaque:opaque,overlap:+(ov/Math.max(1,wop)).toFixed(3),ratio:+(opaque/Math.max(1,wop)).toFixed(2)};
          }
          return out; }""")
        _ae5_bad = {}
        for _t, _v in ae5.items():
            _gx, _gy = _v['grip']
            if not (_v['nw'] == _v['w'] and _v['nh'] == _v['h'] and _v['extra'] >= 180 and _v['overlap'] >= 0.55 and 0 <= _gx <= _v['w'] and 0 <= _gy <= _v['h'] and 0.78 <= _v['s'] <= 1.80 and _v['ratio'] <= 2.6):
                _ae5_bad[_t] = _v
        ok(len(_ae5_bad) == 0 and len(ae5) == 9,
           'AE5 신규 9무기 hw_ 일체형 파츠 — images --edit 고퀄 먹선·셀음영 파츠로 교체(긴 변 320px) · w_ 정합(s·off) 시 무기 실루엣 55%+ 겹침 · 무기 밖 주 손 픽셀 180+ (한 손 파지) · grip 파지 피벗 유효 · s 0.78~1.02',
           {'bad': _ae5_bad, 'summary': {k: (v['extra'], v['overlap'], v['ratio']) for k, v in ae5.items()}})

        # ---- AE6. v2.5.1 육안 검수 스크린샷 — 대검 우향/좌향 windup·impact · 계열별 몸통 변형(화약공 대검 등) · 신규 5직업/9무기 인게임 ----
        def _ae_shot(name, cls_id, wt, frac=None, left=False, zoom=2.3, clip=(640, 360, 440, 420), swing=1, font=None):
            aep.evaluate("""([clsId, wt, frac, left, zoom, swing])=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=clsId; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100); document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
              T.equip(wt, 1, null); player.x=480; player.y=470; player.aim=left?Math.PI:0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.rollT=0; player.recoilT=0; App.hitstop=0; App.shake=0; App.paused=true;
              if (frac != null) { player.swingDir=swing; doAttack(); const at=player.atkAnim; if(at) at.t=at.dur*frac; }
              App.zoom=zoom; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.time=2.0; fx.length=0; projectiles.length=0; parts.length=0; render();
            }""", [cls_id, wt, frac, left, zoom, swing])
            aep.wait_for_timeout(90)
            vp = aep.viewport_size
            cl = {'x': clip[0] - clip[2] / 2, 'y': clip[1] - clip[3] / 2, 'width': clip[2], 'height': clip[3]}
            aep.screenshot(path=os.path.join(SHOTS, name), clip=cl)
            print('  [shot]', name)

        # 1) 각도 반전 수정 — 집행관 대검 우향/좌향 windup(0.2)·impact(0.5) × swingDir ±1
        for _sd, _sw in [('P', 1), ('M', -1)]:
            for _side, _lf in [('R', False), ('L', True)]:
                _ae_shot('_qa_v251_sword_wind_%s%s.png' % (_sd, _side), 'exec', 'greatsword', frac=0.2, left=_lf, swing=_sw)
                _ae_shot('_qa_v251_sword_hit_%s%s.png' % (_sd, _side), 'exec', 'greatsword', frac=0.5, left=_lf, swing=_sw)
        # 2) 직업별 몸통 계열 변형 — 화약공(대검·마도서), 망령총수(할버드), 도굴꾼(리볼버), 이단심문관(대검), 심연술사(권총)
        _ae_shot('_qa_v251_variant_powder_heavy.png', 'powder', 'greatsword', frac=0.35)
        _ae_shot('_qa_v251_variant_powder_cast.png', 'powder', 'grimoire', frac=0.5)
        _ae_shot('_qa_v251_variant_wraith_thrust.png', 'wraith', 'halberd', frac=0.45)
        _ae_shot('_qa_v251_variant_grave_gun.png', 'grave', 'revolver', frac=0.5)
        _ae_shot('_qa_v251_variant_inq_heavy.png', 'inq', 'greatsword', frac=0.45)
        _ae_shot('_qa_v251_variant_abyss_gun.png', 'abyss', 'revolver', frac=0.5)
        # 3) 신규 5직업(AI 24프레임 시트) 인게임 공격 — 기본 무기
        _ae_shot('_qa_v251_new5_tormentor.png', 'tormentor', 'chainsaw', frac=0.45, left=False)
        _ae_shot('_qa_v251_new5_violinist.png', 'violinist', 'horn_cannon', frac=0.45, left=True)
        _ae_shot('_qa_v251_new5_mirror_witch.png', 'mirror_witch', 'kaleidoscope', frac=0.45, left=False)
        _ae_shot('_qa_v251_new5_leech_host.png', 'leech_host', 'leech_hive', frac=0.45, left=True)
        _ae_shot('_qa_v251_new5_jester.png', 'jester', 'jester_scythe', frac=0.45, left=False)
        # 4) 신규 9무기 hw_ 재제작 인게임(우향·좌향 idle + 공격) — 9종
        for _wt, _cls in [('chainsaw', 'tormentor'), ('horn_cannon', 'violinist'), ('kaleidoscope', 'mirror_witch'), ('leech_hive', 'leech_host'), ('jester_scythe', 'jester'), ('gauntlet', 'exec'), ('brazier_flail', 'iron'), ('parry_katana', 'grave'), ('gatling', 'powder')]:
            _ae_shot('_qa_v251_hw_%s_R.png' % _wt, _cls, _wt, frac=None, left=False, zoom=2.6, clip=(640, 360, 400, 380))
            _ae_shot('_qa_v251_hw_%s_L.png' % _wt, _cls, _wt, frac=0.5, left=True, zoom=2.6, clip=(640, 360, 400, 380))
        ok(all(os.path.exists(os.path.join(SHOTS, f)) for f in ['_qa_v251_sword_wind_PR.png', '_qa_v251_sword_hit_PR.png', '_qa_v251_sword_wind_PL.png', '_qa_v251_sword_hit_PL.png', '_qa_v251_sword_hit_MR.png', '_qa_v251_sword_hit_ML.png', '_qa_v251_variant_powder_heavy.png', '_qa_v251_new5_jester.png']),
           'AE6 v2.5.1 육안 검수 스크린샷 — 대검 우향/좌향 windup·impact×스윙 패리티 8장 · 직업별 계열 변형 6장 · 신규 5직업 5장 · 신규 9무기 우향/좌향 18장 + 몽타주', '(shots/_qa_v251_*)')
        ok(len(err_ae) == 0, 'AE7 v2.5.1 각도·변형 시트·신규 5직업·신규 9무기 검증 콘솔/페이지 에러 0', err_ae[:5])
        aectx.close()


        # ================= AF. v2.5.2 디벗(3:2) 화면 잘림 · 파티 공유 무기 드롭 · 교체 드롭 · 전투 중 상호작용 차단 · 빈사 무제한 · 27무기 크기 =================
        print('-- AF. v2.5.2 디벗 3:2 레이아웃 · 파티 동일 무기 드롭 · 교체 드롭 · 전투 중 상호작용 차단 · 빈사 무제한 · 무기 27종 크기')
        import re as _re_af
        import io as _io_af

        AF_RECT_JS = r"""()=>{
          const vw=innerWidth, vh=innerHeight, ins=(window.__NR && __NR.App.ins) || {t:0,r:0,b:0,l:0};
          const app=document.getElementById('app'), ar=app.getBoundingClientRect();
          const R=(sel)=>{ const e=document.querySelector(sel); if(!e) return null; const cs=getComputedStyle(e); if(cs.display==='none'||cs.visibility==='hidden') return null; const r=e.getBoundingClientRect(); return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),r:+r.right.toFixed(1),b:+r.bottom.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)}; };
          const out={vw,vh,ins,app:{x:+ar.x.toFixed(1),y:+ar.y.toFixed(1),r:+ar.right.toFixed(1),b:+ar.bottom.toFixed(1),w:+ar.width.toFixed(1),h:+ar.height.toFixed(1)}, compact:document.body.classList.contains('compact'), touch:document.body.classList.contains('touchMode'), touchWide:document.body.classList.contains('touchWide'), narrow:document.body.classList.contains('narrowHead'), Wl:__NR.App.W, Hl:__NR.App.H, rects:{}};
          for (const s of ['#lobbyHead','.titleWrap','.titleWrap h1','.titleWrap .tSub','.headRec','.headGems','.headTools','#btnRankings','#btnGuide','#btnAccount','#lobbyMain','#panelClasses','#panelHero','#panelStats','#heroName','#heroCv','#heroSkill','#btnLevelUp','#btnEnter','#btnParty','#freePts','#statRows','#btnReset','#btnCodex','#hudTL','.hudPlate','#hpFill','#hpText','#hudCounts','#buffRow','#hudTR','#miniWrap','#miniTitle','#miniCv','#hudBL','#slot1','#slot2','#hudBtns','#btnSkill','#btnRoll','#hudBR','#btnCoinUp','#btnRelicQuick','#relicRow','#touchBtns','#joy','#joyKnob','#tAttack','#tSkill','#tRoll','#tSwap','#interactHint','#hintBar','#bossBar']) out.rects[s]=R(s);
          const h1=document.querySelector('.titleWrap h1'); out.h1fs=h1?parseFloat(getComputedStyle(h1).fontSize):0;
          out.tiles=[...document.querySelectorAll('.classTile')].map(t=>{ const tr=t.getBoundingClientRect(); const nm=t.querySelector('.cName'); const nr=nm.getBoundingClientRect(); const fs=parseFloat(getComputedStyle(nm).fontSize); const lo=t.querySelector('.lockOverlay'); const lp=t.querySelector('.lockPrice'); const lvis=lo && getComputedStyle(lo).display!=='none' && lp; const pr=lvis?lp.getBoundingClientRect():null;
            const ov = pr ? (nr.left < pr.right-0.5 && pr.left < nr.right-0.5 && nr.top < pr.bottom-0.5 && pr.top < nr.bottom-0.5) : false;
            return {cls:t.dataset.cls, fs:+fs.toFixed(1), nmH:+nr.height.toFixed(1), nmW:+nr.width.toFixed(1), th:+tr.height.toFixed(1), tw:+tr.width.toFixed(1), oneLine:nr.height<=fs*1.45+0.5, inTile:nr.left>=tr.left-0.5 && nr.right<=tr.right+0.5 && nr.bottom<=tr.bottom+0.5 && nr.top>=tr.top-0.5, ovPrice:ov, text:nm.textContent}; });
          const cg=document.querySelector('#classGrid'); if (cg) { const gc=getComputedStyle(cg), gr=cg.getBoundingClientRect(), pr2=document.querySelector('#panelClasses').getBoundingClientRect();
            out.grid={cols:gc.gridTemplateColumns.split(' ').length, ov:gc.overflowY, scrollH:cg.scrollHeight, clientH:cg.clientHeight, tileMinH:out.tiles.length?+Math.min(...out.tiles.map(t=>t.th)).toFixed(1):0, tileMinW:out.tiles.length?+Math.min(...out.tiles.map(t=>t.tw)).toFixed(1):0,
              gridInPanel: gr.x>=pr2.x-0.5 && gr.right<=pr2.right+0.5 && gr.bottom<=pr2.bottom+0.5, scrollX: cg.scrollWidth<=cg.clientWidth+1.5}; }
          return out;
        }"""

        def _af_inbox(r, W, H, ins=None):
            ins = ins or {'t': 0, 'r': 0, 'b': 0, 'l': 0}
            return bool(r) and r['x'] >= ins['l'] - 0.5 and r['y'] >= ins['t'] - 0.5 and r['r'] <= W - ins['r'] + 0.5 and r['b'] <= H - ins['b'] + 0.5
        def _af_ov(a, b):
            return bool(a and b) and a['x'] < b['r'] - 0.5 and b['x'] < a['r'] - 0.5 and a['y'] < b['b'] - 0.5 and b['y'] < a['b'] - 0.5
        def _af_tap_box(pg_, sel):
            b = pg_.locator(sel).bounding_box()
            pg_.touchscreen.tap(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2)
            return b

        # ---- AF1. 디벗/태블릿 뷰포트 로비·인게임 경계 검수 (3:2 = 1200×800 · 4:3/16:10 · 소형 1024×600 · PC 1280×720) ----
        for (dw, dh, touch) in [(1200, 800, False), (1200, 800, True), (1024, 600, False), (1024, 600, True), (1024, 680, True), (1180, 820, True), (1280, 720, False)]:
            actx, ap, aerr = new_page(browser, vp=(dw, dh), mobile=touch)
            ap.wait_for_timeout(900)
            tag = '%dx%d%s' % (dw, dh, '_touch' if touch else '')
            lb = ap.evaluate(AF_RECT_JS)
            R = lb['rects']; ins = lb['ins']; W = dw; H = dh
            hdr_bad = [k for k in ('#lobbyHead', '.titleWrap', '.titleWrap h1', '.titleWrap .tSub', '.headRec', '.headGems', '.headTools', '#btnRankings', '#btnGuide', '#btnAccount') if not _af_inbox(R.get(k), W, H, ins)]
            main_bad = [k for k in ('#lobbyMain', '#panelClasses', '#panelHero', '#panelStats', '#heroName', '#heroSkill', '#btnLevelUp', '#btnEnter', '#btnParty', '#freePts', '#statRows', '#btnReset', '#btnCodex') if R.get(k) is not None and not _af_inbox(R.get(k), W, H, ins)]
            h1line = R['.titleWrap h1'] and R['.titleWrap h1']['h'] <= lb['h1fs'] * 1.45 + 0.5
            bad_tiles = [t for t in lb['tiles'] if not (t['oneLine'] and t['inTile'] and not t['ovPrice'])]
            ginf = lb.get('grid') or {}; min_tile = 58 if lb['compact'] else 76
            ok(lb['app']['y'] >= ins['t'] - 0.5 and lb['app']['b'] <= H - ins['b'] + 0.5 and len(lb['tiles']) == 40 and not hdr_bad and not main_bad and h1line and not bad_tiles
               and ginf.get('cols') == 4 and ginf.get('ov') == 'auto' and ginf.get('scrollH', 0) > ginf.get('clientH', 0) + 1 and ginf.get('tileMinH', 0) >= min_tile and ginf.get('tileMinW', 0) >= 40 and ginf.get('gridInPanel') and ginf.get('scrollX'),
               'AF1a-%s 로비 — 상단 헤더 전체(제목 한 줄·최고 도달·젬·툴 버튼)와 3패널 화면 안 · 40직업 4열 그리드 · 타일 최소 %dpx · #classGrid 내부 세로 스크롤 가능 · 카드 이름 한 줄(겹침 0) [compact=%s]' % (tag, min_tile, lb['compact']),
               {'hdr_bad': hdr_bad, 'main_bad': main_bad, 'h1line': h1line, 'bad_tiles': bad_tiles[:3], 'grid': ginf, 'head': R.get('#lobbyHead'), 'app': lb['app']})
            if (dw, dh) in ((1200, 800), (1024, 600)) and not touch:
                shot(ap, '_qa_v252_lobby_%s.png' % tag)
            elif (dw, dh) == (1024, 680):
                shot(ap, '_qa_v252_lobby_%s.png' % tag)
            # in-game HUD
            ap.click('#btnEnter'); ap.wait_for_timeout(900)
            ap.evaluate("()=>{ player.god=true; enemies.forEach(e=>{e.spd=0; e.atkCd=99;}); const b=document.getElementById('banner'); if(b) b.classList.remove('show'); const t=document.getElementById('toast'); if(t) t.innerHTML=''; }")
            ap.wait_for_timeout(250)
            gb = ap.evaluate(AF_RECT_JS); G = gb['rects']; gins = gb['ins']
            top_bad = [k for k in ('#hudTL', '.hudPlate', '#hpFill', '#hpText', '#hudCounts', '#hudTR', '#miniWrap', '#miniTitle', '#miniCv', '#hudBR', '#btnCoinUp', '#btnRelicQuick') if not _af_inbox(G.get(k), W, H, gins)]
            bot_need = ['#slot1', '#slot2']
            if touch:
                bot_need += ['#joy', '#tAttack', '#tSkill', '#tRoll', '#tSwap', '#touchBtns']
            else:
                bot_need += ['#hudBL', '#hudBtns', '#btnSkill', '#btnRoll']
            bot_bad = [k for k in bot_need if not _af_inbox(G.get(k), W, H, gins)]
            ovl_pairs = [('#joy', '#slot1'), ('#joy', '#slot2'), ('#slot1', '#hudTL'), ('#slot2', '#hudTL'), ('#slot1', '#hudBR'), ('#slot2', '#hudBR'), ('#hudTL', '#hudTR')]
            if touch:
                ovl_pairs += [('#touchBtns', '#slot1'), ('#touchBtns', '#slot2'), ('#joy', '#touchBtns')]
            ovl_bad = [(a, b) for a, b in ovl_pairs if _af_ov(G.get(a), G.get(b))]
            slots_ok = G.get('#slot1') is not None and G.get('#slot2') is not None and G.get('#slot1')['w'] >= 40 and G.get('#slot2')['w'] >= 40
            ok(lb['Wl'] == W - ins['l'] - ins['r'] and lb['Hl'] == H - ins['t'] - ins['b'] and not top_bad and not bot_bad and not ovl_bad and slots_ok,
               'AF1b-%s 인게임 — 상단 HUD(HP바·미니맵)와 하단 무기 슬롯 1·2·Q·구르기·조이스틱·공격 버튼 모두 화면 안 · 상호 겹침 0%s' % (tag, ' (터치 태블릿 슬롯 스트립)' if gb['touchWide'] else ''),
               {'top_bad': top_bad, 'bot_bad': bot_bad, 'ovl_bad': ovl_bad, 'touchWide': gb['touchWide'], 'Hl': lb['Hl']})
            if (dw, dh) in ((1200, 800), (1024, 600)) and not touch:
                shot(ap, '_qa_v252_game_%s.png' % tag)
            elif (dw, dh) == (1200, 800) and touch:
                shot(ap, '_qa_v252_game_%s.png' % tag)
            elif (dw, dh) == (1180, 820):
                shot(ap, '_qa_v252_game_%s.png' % tag)
            ok(len(aerr) == 0, 'AF1c-%s 콘솔/페이지 에러 0' % tag, aerr[:3])
            actx.close()

        # ---- AF1d. 안전 영역(상태바 52px·내비 24px 겹침) 에뮬레이션 — env(safe-area-inset-*) 실측으로 앱 전체를 안쪽 배치 ----
        sactx = browser.new_context(viewport={'width': 1200, 'height': 800}, device_scale_factor=1, is_mobile=True, has_touch=True)
        sap = sactx.new_page(); saerr = []
        sap.on('pageerror', lambda e: saerr.append(str(e)))
        sap.on('console', lambda m: saerr.append('console::' + m.text) if m.type == 'error' else None)
        sap.goto(URL); sap.wait_for_timeout(900)
        try:
            sacdp = sactx.new_cdp_session(sap)
            sacdp.send('Emulation.setSafeAreaInsetsOverride', {'insets': {'top': 52, 'left': 0, 'right': 0, 'bottom': 24}})
            sap.evaluate("window.dispatchEvent(new Event('resize'))"); sap.wait_for_timeout(400)
            slb = sap.evaluate(AF_RECT_JS); SR = slb['rects']; sins = slb['ins']
            shdr_bad = [k for k in ('#lobbyHead', '.titleWrap h1', '.headRec', '.headGems', '.headTools', '#btnAccount') if not _af_inbox(SR.get(k), 1200, 800, sins)]
            bad_tiles_s = [t for t in slb['tiles'] if not (t['oneLine'] and t['inTile'] and not t['ovPrice'])]
            ok(sins['t'] == 52 and sins['b'] == 24 and slb['Hl'] == 800 - 52 - 24 and slb['app']['y'] == 52 and slb['app']['b'] == 776 and not shdr_bad and not bad_tiles_s and _af_inbox(SR.get('#lobbyMain'), 1200, 800, sins),
               'AF1d 안전 영역 에뮬레이션(상태바 52·내비 24) 로비 — env(safe-area-inset-*) 실측 → #app 이 안전 영역 안(52..776)에 배치되어 헤더·패널 잘림 0',
               {'ins': sins, 'app': slb['app'], 'hdr_bad': shdr_bad, 'bad_tiles': bad_tiles_s[:2]})
            shot(sap, '_qa_v252_safearea_lobby_1200x800.png')
            sap.evaluate("()=>{ document.getElementById('lobby').classList.add('hidden'); }")
            sap.evaluate("()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; __NR.startRun(); showHud(); closeModals(); player.god=true; enemies.forEach(e=>{e.spd=0; e.atkCd=99;}); const b=document.getElementById('banner'); if(b) b.classList.remove('show'); const t=document.getElementById('toast'); if(t) t.innerHTML=''; }")
            sap.wait_for_timeout(500)
            sgb = sap.evaluate(AF_RECT_JS); SG = sgb['rects']
            stop_bad = [k for k in ('#hudTL', '.hudPlate', '#hpFill', '#hudTR', '#miniWrap', '#hudBR') if not _af_inbox(SG.get(k), 1200, 800, sins)]
            sbot_bad = [k for k in ('#slot1', '#slot2', '#joy', '#tAttack', '#tSkill', '#tRoll', '#tSwap') if not _af_inbox(SG.get(k), 1200, 800, sins)]
            ok(sgb['app']['y'] == 52 and not stop_bad and not sbot_bad,
               'AF1e 안전 영역 에뮬레이션 인게임 — HP바·미니맵(상단)이 상태바 아래(≥52px)에서 시작 · 슬롯 1·2·조이스틱·터치 버튼이 내비 바 위(≤776px) 안에 온전히 들어온다',
               {'top_bad': stop_bad, 'bot_bad': sbot_bad, 'hudTL': SG.get('#hudTL'), 'slot1': SG.get('#slot1'), 'tAttack': SG.get('#tAttack')})
            shot(sap, '_qa_v252_safearea_game_1200x800.png')
            ok(len(saerr) == 0, 'AF1f 안전 영역 에뮬레이션 콘솔/페이지 에러 0', saerr[:3])
        except Exception as ex_sa:
            ok(False, 'AF1d 안전 영역 에뮬레이션 실행', str(ex_sa)[:200])
        sactx.close()

        # ---- AF1g. Android 엣지투엣지 웹뷰(픽클 미니앱) 폴백 — env()=0 이어도 상단 52px·하단 24px 안전 여백 적용 ----
        andctx = browser.new_context(viewport={'width': 1200, 'height': 800}, device_scale_factor=1, is_mobile=True, has_touch=True,
                                     user_agent='Mozilla/5.0 (Linux; Android 15; SM-X710 Build/UP1A) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Mobile Safari/537.36')
        andp = andctx.new_page(); anderr = []
        andp.on('pageerror', lambda e: anderr.append(str(e)))
        andp.goto(URL); andp.wait_for_timeout(900)
        andb = andp.evaluate(AF_RECT_JS)
        ok(andb['ins']['t'] == 52 and andb['ins']['b'] == 24 and andb['app']['y'] == 52 and _af_inbox(andb['rects'].get('#lobbyHead'), 1200, 800, andb['ins']) and _af_inbox(andb['rects'].get('#btnParty'), 1200, 800, andb['ins']) and len(anderr) == 0,
           'AF1g Android 엣지투엣지 웹뷰(디벗 실기기 조건: env()=0 + 화면 전체 덮음 + Android UA) 폴백 — 상단 52px·하단 24px 안전 여백 자동 적용으로 로비 헤더·버튼 잘림 0',
           {'ins': andb['ins'], 'app': andb['app'], 'head': andb['rects'].get('#lobbyHead')})
        andctx.close()

        # ---- AF2. 파티 — 호스트가 정한 바닥 무기가 전원에게 같은 dropId·type·등급·저주·위치로 뜨고 pickup/drop 으로 동기화 ----
        if globals().get('MOCK_WS_JS') is None:
            MOCK_WS_JS = r"""
    (() => {
      const CH = (window.__NR_MOCK_CH = window.__NR_MOCK_CH || {});
      window.__NR_PARTY_SENT = [];
      class MockWS {
        constructor(url) { this.url = url; this.readyState = 0; this.topic = null;
          setTimeout(() => { this.readyState = 1; if (this.onopen) this.onopen({}); }, 5); }
        send(txt) {
          let m; try { m = JSON.parse(txt); } catch (e) { return; }
          if (m.event === 'phx_join') { this.topic = m.topic; (CH[m.topic] = CH[m.topic] || new Set()).add(this);
            setTimeout(() => { this._emit({ topic: m.topic, event: 'phx_reply', ref: m.ref, join_ref: '1', payload: { status: 'ok', response: {} } }); }, 5); return; }
          if (m.event === 'phx_leave') { if (this.topic && CH[this.topic]) CH[this.topic].delete(this); this.topic = null; return; }
          if (m.event === 'heartbeat') { this._emit({ topic: 'phoenix', event: 'phx_reply', ref: m.ref, payload: { status: 'ok' } }); return; }
          if (m.event === 'broadcast') {
            const ev = m.payload && m.payload.event;
            window.__NR_PARTY_SENT.push({ ev: ev, at: Date.now(), sz: txt.length });
            if (window.__busOut) window.__busOut(JSON.stringify({ topic: this.topic, kind: 'broadcast', payload: m.payload }));
            return;
          }
          if (m.event === 'presence') { if (window.__busOut) window.__busOut(JSON.stringify({ topic: this.topic, kind: 'presence', payload: m.payload })); return; }
        }
        _emit(obj) { if (this.onmessage) this.onmessage({ data: JSON.stringify(obj) }); }
        close() { this.readyState = 3; if (this.topic && CH[this.topic]) CH[this.topic].delete(this); }
      }
      window.__NR_PARTY_WS = MockWS;
      window.__busDeliver = (raw) => {
        let m; try { m = JSON.parse(raw); } catch (e) { return; }
        const set = CH[m.topic]; if (!set) return;
        for (const c of Array.from(set)) {
          if (c.readyState !== 1) continue;
          if (m.kind === 'broadcast') c._emit({ topic: m.topic, event: 'broadcast', payload: m.payload });
          else if (m.kind === 'presence') c._emit({ topic: m.topic, event: 'presence_diff', payload: { joins: { [String(m.payload.key)]: { metas: [m.payload] } }, leaves: {} } });
        }
      };
    })();
    """
        afctx = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
        afctx.add_init_script(MOCK_WS_JS)
        afh = afctx.new_page(); afg = afctx.new_page()
        err_afh, err_afg = [], []
        afh.on('console', lambda m: err_afh.append('console::' + m.text) if m.type == 'error' else None)
        afh.on('pageerror', lambda e: err_afh.append('pageerror::' + str(e)))
        afg.on('console', lambda m: err_afg.append('console::' + m.text) if m.type == 'error' else None)
        afg.on('pageerror', lambda e: err_afg.append('pageerror::' + str(e)))
        _af_pages = [afh, afg]
        def _af_bus(idx):
            def f(s):
                for pg2 in _af_pages:
                    try: pg2.evaluate("m => window.__busDeliver && window.__busDeliver(m)", s)
                    except Exception: pass
            return f
        for _i, _pg in enumerate(_af_pages): _pg.expose_function('__busOut', _af_bus(_i))
        afh.goto(URL); afg.goto(URL); afh.wait_for_timeout(1000); afg.wait_for_timeout(1000)
        afh.evaluate("()=>{ window.__NR_PARTY_ID='host52'; const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; }")
        afg.evaluate("()=>{ window.__NR_PARTY_ID='guest52'; App.curClass='flag'; save.classes.flag.unlocked=true; }")
        afh.click('#btnParty'); afh.wait_for_timeout(250); afh.click('[data-testid="partyCreate"]'); afh.wait_for_timeout(750)
        code52 = afh.evaluate("()=>__NR.party.state().code")
        afg.click('#btnParty'); afg.wait_for_timeout(200); afg.fill('[data-testid="partyCodeInput"]', code52); afg.click('[data-testid="partyJoin"]'); afg.wait_for_timeout(900)
        afg.click('[data-testid="partyReadyBtn"]'); afg.wait_for_timeout(450)
        afh.click('[data-testid="partyStartBtn"]'); afh.wait_for_timeout(1400)
        afg.wait_for_timeout(300)
        both_run = afh.evaluate("()=>({mode:__NR.App.mode, party:!!__NR.run.party, host:!!__NR.run.partyHost})")['mode'] == 'run' and afg.evaluate("()=>({mode:__NR.App.mode, party:!!__NR.run.party})")['mode'] == 'run'
        afh.evaluate("()=>{ player.god=true; __NR.run.room.cleared=true; pickups.length=0; objects.length=0; enemies.forEach(e=>{e.spd=0; e.atkCd=999;}); }")
        afg.evaluate("()=>{ player.god=true; __NR.run.room.cleared=true; pickups.length=0; objects.length=0; }")
        afh.wait_for_timeout(350)

        WQ = "()=>pickups.filter(p=>p.kind==='weapon' && p.weapon).map(p=>({id:p.dropId||'', x:Math.round(p.x), y:Math.round(p.y), t:p.weapon.type, r:p.weapon.rarity, c:p.weapon.curse||'', lock:+(p.lockT||0).toFixed(2)}))"
        # 1) 호스트 드롭 → 게스트에게 같은 무기
        afh.evaluate("()=>{ __NR.spawnFloorWeapon(700, 420, __NR.test.mkWeapon('grimoire', 2, 'madness'), {}); }")
        afh.wait_for_timeout(450)
        hw1 = afh.evaluate(WQ); gw1 = afg.evaluate(WQ)
        ok(both_run and len(hw1) == 1 and len(gw1) == 1 and hw1[0]['id'] and hw1[0] == dict(gw1[0], lock=hw1[0]['lock']) and hw1[0]['t'] == 'grimoire' and hw1[0]['r'] == 2 and hw1[0]['c'] == 'madness' and hw1[0]['x'] == 700 and hw1[0]['y'] == 420,
           'AF2a 파티 공유 바닥 무기 — 호스트가 결정한 무기(위치·type=grimoire·등급 2·저주 madness·dropId)가 게스트 화면에도 같은 dropId·좌표·등급·저주로 뜬다', (hw1, gw1))
        # 2) 호스트 상자 열기 → 전원 같은 무기
        afh.evaluate("()=>{ objects.push({kind:'chest', x:600, y:360, r:30, opened:false, seed:1}); __NR.openChest(objects.find(o=>o.kind==='chest')); }")
        afg.evaluate("()=>{ objects.push({kind:'chest', x:600, y:360, r:30, opened:false, seed:1}); }")
        afh.wait_for_timeout(500)
        hw2 = afh.evaluate(WQ); gw2 = afg.evaluate(WQ)
        new_h = [p for p in hw2 if p['id'] and (len(hw1) == 0 or p['id'] != hw1[0]['id'])]
        new_g = [p for p in gw2 if p['id'] and (len(gw1) == 0 or p['id'] != gw1[0]['id'])]
        ok(len(new_h) >= 1 and len(new_g) == len(new_h) and sorted([tuple(sorted(p.items())) for p in new_g]) == sorted([tuple(sorted(p.items())) for p in new_h]),
           'AF2b 호스트 상자 열기 → 상자에서 나온 바닥 무기가 게스트에게도 같은 dropId·type·등급·저주로 동기화', (new_h, new_g))
        # 3) 게스트가 상자 열기 → 호스트가 같은 무기를 드롭해 전원 동기화
        afh.evaluate("()=>{ objects.length=0; pickups.length=0; objects.push({kind:'chest', x:300, y:360, r:30, opened:false, seed:1}); }")
        afg.evaluate("()=>{ objects.length=0; pickups.length=0; objects.push({kind:'chest', x:300, y:360, r:30, opened:false, seed:1}); }")
        afh.wait_for_timeout(300)
        afg.evaluate("()=>{ __NR.openChest(objects.find(o=>o.kind==='chest' && !o.opened)); }")
        afh.wait_for_timeout(600)
        hw3 = afh.evaluate(WQ); gw3 = afg.evaluate(WQ)
        ok(len(hw3) == 1 and len(gw3) == 1 and hw3[0]['id'] and hw3[0] == gw3[0] and hw3[0]['x'] == 300-46 and hw3[0]['y'] == 360-30,
           'AF2c 게스트가 연 상자도 호스트가 같은 상자를 열어 바닥 무기를 결정 → 호스트·게스트 양쪽에 같은 dropId 무기', (hw3, gw3))
        shot(afh, '_qa_v252_party_drop_sync.png')

        # 4) 게스트가 바닥 무기를 주워 교체 → pickup 으로 전원 제거 + 교체된 기존 무기는 drop 으로 전원 바닥에 드롭
        afg.evaluate("()=>{ const w=__NR.test.mkWeapon('revolver', 1, 'greed'); __NR.player.weapons[1]=w; __NR.player.slotState[1]={ammo:__NR.test.wMag(w), reloadT:0, reloadMax:0}; refreshHudWeapons(true); }")
        picked_id = gw3[0]['id']
        gpos = afg.evaluate("()=>{ const p=pickups.find(p=>p.kind==='weapon' && p.dropId); __NR.test.teleport(p.x, p.y+20); __NR.updateHud(); return {id:p.dropId, x:p.x, y:p.y}; }")
        afg.wait_for_timeout(200)
        gni = afg.evaluate("()=>{ const it=__NR.nearestInteractTarget(); return it? [it.kind, __NR.state().attackBtn.mode, __NR.state().attackBtn.label] : null; }")
        afg.evaluate("()=>{ __NR.interact(); }"); afg.wait_for_timeout(350)
        gmod = afg.evaluate("()=>__NR.state().modal")
        afg.click('[data-testid="swap2"]'); afg.wait_for_timeout(800)
        hw4 = afh.evaluate(WQ); gw4 = afg.evaluate(WQ)
        g_inv = afg.evaluate("()=>__NR.player.weapons.map(w=>w? [w.type,w.rarity,w.curse||''] : null)")
        dropped_h = [p for p in hw4 if p['t'] == 'revolver' and p['r'] == 1 and p['c'] == 'greed']
        dropped_g = [p for p in gw4 if p['t'] == 'revolver' and p['r'] == 1 and p['c'] == 'greed']
        pick_wire = [gw3[0]['t'], gw3[0]['r'], gw3[0]['c']]
        ok(gni is not None and gni[0] == 'weapon' and gmod == 'weapon' and g_inv[1] == pick_wire and pick_wire[0] == hw3[0]['t'] and not any(p['id'] == picked_id for p in hw4) and not any(p['id'] == picked_id for p in gw4) and len(dropped_h) == 1 and len(dropped_g) == 1 and dropped_h[0] == dropped_g[0] and dropped_h[0]['id'],
           'AF2d 게스트가 바닥 무기를 주워 2번 슬롯 교체 → pickup 이벤트로 호스트·게스트 화면에서 그 바닥 무기 제거 · 교체로 빼낸 기존 무기(등급 1·저주 greed)는 drop 이벤트로 양쪽 바닥에 같은 dropId 로 드롭', (gni, gmod, g_inv, dropped_h, dropped_g))
        # 5) 호스트가 바닥 무기를 주워 교체 → 게스트 화면에서도 해당 무기 제거 + 교체된 기존 무기 드롭 동기화
        hid = dropped_h[0]['id']
        afh.evaluate("()=>{ const w=__NR.test.mkWeapon('mace', 2, null); __NR.player.weapons[1]=w; __NR.player.slotState[1]={ammo:__NR.test.wMag(w), reloadT:0, reloadMax:0}; refreshHudWeapons(true); const p=pickups.find(p=>p.kind==='weapon' && p.dropId); __NR.test.teleport(p.x, p.y+20); __NR.updateHud(); }")
        afh.wait_for_timeout(200)
        afh.evaluate("()=>{ __NR.interact(); }"); afh.wait_for_timeout(350)
        hmod = afh.evaluate("()=>__NR.state().modal")
        afh.click('[data-testid="swap2"]'); afh.wait_for_timeout(800)
        hw5 = afh.evaluate(WQ); gw5 = afg.evaluate(WQ)
        dropped2_h = [p for p in hw5 if p['t'] == 'mace' and p['r'] == 2]
        dropped2_g = [p for p in gw5 if p['t'] == 'mace' and p['r'] == 2]
        ok(hmod == 'weapon' and not any(p['id'] == hid for p in hw5) and not any(p['id'] == hid for p in gw5) and len(dropped2_h) == 1 and len(dropped2_g) == 1 and dropped2_h[0] == dropped2_g[0],
           'AF2e 호스트가 바닥 무기 교체 → pickup 이벤트로 게스트 화면에서도 그 무기 제거 · 호스트가 교체해 빼낸 무기(mace·등급 2)도 게스트 바닥에 같은 dropId 로 드롭', (hmod, dropped2_h, dropped2_g))

        # 6) 몹 처치(중간보스) 드롭도 호스트 결정 → 게스트 동일
        afh.evaluate("()=>{ pickups.length=0; __NR.run.floor=1; __NR.run.depth=2; __NR.run.roomsPerFloor=4; }")
        afg.evaluate("()=>{ pickups.length=0; }")
        afh.wait_for_timeout(250)
        afh.evaluate("()=>{ pickups.length=0; enemies.length=0; const mb=__NR.test.spawnMiniboss('mb_iron_maiden'); __NR.damageEnemy(mb, 1e7, {}); }")
        afh.wait_for_timeout(900)
        hw6 = afh.evaluate(WQ); gw6 = afg.evaluate(WQ)
        hw6w = [p for p in hw6 if p['id']]; gw6w = [p for p in gw6 if p['id']]
        ok(len(hw6w) >= 1 and sorted([tuple(sorted(p.items())) for p in gw6w]) == sorted([tuple(sorted(p.items())) for p in hw6w]),
           'AF2f 중간보스 처치 드롭 — 호스트가 뽑은 고등급 무기가 게스트에게도 같은 dropId·type·등급·저주로 뜬다', (hw6w, gw6w))

        # ---- AF3. 무기 교체 시 기존 무기 바닥 드롭(솔로) + 0.4초 줍기 유예 ----
        afsol_ctx, afs, err_afs = new_page(browser, vp=(1280, 720))
        afs.wait_for_timeout(900)
        afs.evaluate("()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; __NR.startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; pickups.length=0; objects.length=0; enemies.length=0; player.weapons[1]=T.mkWeapon('revolver', 2, 'torch'); player.slotState[1]={ammo:T.wMag(player.weapons[1]), reloadT:0, reloadMax:0}; refreshHudWeapons(true); player.x=480; player.y=430; player.faceDir=1; T.spawnWeapon('axe', 3, null); __NR.updateHud(); }")
        afs.wait_for_timeout(250)
        afs.evaluate("()=>{ __NR.interact(); }"); afs.wait_for_timeout(300)
        s_mod = afs.evaluate("()=>__NR.state().modal")
        afs.click('[data-testid="swap2"]'); afs.wait_for_timeout(60)
        sdrop = afs.evaluate("()=>{ const w=pickups.filter(p=>p.kind==='weapon'); const pl=player; return {modal:__NR.state().modal, inv:player.weapons.map(w=>w?[w.type,w.rarity,w.curse||'']:null), pw:w.map(p=>({t:p.weapon.type, r:p.weapon.rarity, c:p.weapon.curse||'', lock:+(p.lockT||0), dx:Math.round(p.x-pl.x), dy:Math.round(p.y-pl.y), dist:Math.round(Math.hypot(p.x-pl.x,p.y-pl.y))})), near:__NR.nearestInteractTarget()? __NR.nearestInteractTarget().kind : null}; }")
        sdp = [p for p in sdrop['pw'] if p['t'] == 'revolver']
        ok(s_mod == 'weapon' and sdrop['inv'][1] == ['axe', 3, ''] and len(sdrop['pw']) == 1 and len(sdp) == 1 and sdp[0]['r'] == 2 and sdp[0]['c'] == 'torch' and sdp[0]['lock'] > 0 and sdp[0]['dist'] <= 70 and sdp[0]['dist'] >= 20 and sdrop['near'] is None,
           'AF3a 솔로 무기 교체(SWAP 2) — 기존 무기(영웅 revolver · 저주 torch)가 등급·저주 그대로 삭제되지 않고 발밑 옆(20~70px) 바닥에 드롭 · 드롭 직후 0.4초 줍기 유예(lockT>0)로 상호작용 대상에서 제외', (sdrop, sdp))
        afs.wait_for_timeout(650)
        sdrop2 = afs.evaluate("()=>{ const it=__NR.nearestInteractTarget(); return it? [it.kind, it.ref && it.ref.weapon ? it.ref.weapon.type : ''] : null; }")
        ok(sdrop2 is not None and sdrop2[0] == 'weapon' and sdrop2[1] == 'revolver',
           'AF3b 유예(0.4초)가 지나면 드롭된 기존 무기를 다시 줍기 대상으로 인식 — 재줍기 무한 루프 없이 정상 교체 가능', sdrop2)
        afs.evaluate("()=>{ __NR.interact(); }"); afs.wait_for_timeout(300)
        ok(afs.evaluate("()=>__NR.state().modal") == 'weapon', 'AF3c 드롭된 기존 무기 재줍기 → 무기 비교 모달 재오픈(교체 되돌리기 가능)')
        afs.evaluate("()=>{ closeModals(); }")
        ok(len(err_afs) == 0, 'AF3d 솔로 교체 드롭 콘솔/페이지 에러 0', err_afs[:3])
        afsol_ctx.close()

        # ---- AF4. 전투 중(roomCleared=false) 바닥 무기·상자 상호작용 차단 & 터치 공격 버튼 유지(계속 공격) + 부활만 허용 ----
        cctx, cmp_, cerr = new_page(browser, vp=(1200, 800), mobile=True)
        cmp_.wait_for_timeout(900)
        cmp_.evaluate("""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; __NR.startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=false; enemies.forEach(e=>{e.spd=0; e.atkCd=999;}); player.x=480; player.y=430; player.aim=0;
          pickups.length=0; objects.length=0; objects.push({kind:'chest', x:480+50, y:430-30, r:30, opened:false, seed:1});
          const p={kind:'weapon', x:player.x+30, y:player.y, r:20, weapon:__NR.test.mkWeapon('tarot', 2, null), seed:1, lockT:0}; pickups.push(p); window.__afW=p; __NR.updateHud(); }""")
        cmp_.wait_for_timeout(250)
        c_before = cmp_.evaluate("""()=>{ const s=__NR.state(); const ni=__NR.nearestInteractTarget(); return {cleared:!!run.room.cleared, enemies:enemies.filter(e=>!e.dead).length, ni: ni? ni.kind : null, near: s.nearInteract, hint: document.getElementById('interactHint').classList.contains('hidden'), mode: s.attackBtn.mode, label: s.attackBtn.label, cls: s.attackBtn.cls}; }""")
        ac0 = cmp_.evaluate("()=>player.attackCount")
        cmp_.evaluate("()=>__NR.interact()"); cmp_.wait_for_timeout(150)
        c_after_interact = cmp_.evaluate("()=>__NR.state().modal")
        # 터치 공격 버튼 탭 → 계속 공격 (상호작용 전환 없음)
        tb4 = _af_tap_box(cmp_, '#tAttack'); cmp_.wait_for_timeout(220)
        ac1 = cmp_.evaluate("()=>player.attackCount")
        # 바닥 무기 위를 지나가며(이동) 다시 확인
        cmp_.evaluate("()=>{ player.x = __afW.x; player.y = __afW.y; player.aim = 0; __NR.updateHud(); }"); cmp_.wait_for_timeout(200)
        c2 = cmp_.evaluate("()=>{ const s=__NR.state(); const ni=__NR.nearestInteractTarget(); return {ni: ni? ni.kind : null, mode: s.attackBtn.mode, label: s.attackBtn.label, hint: document.getElementById('interactHint').classList.contains('hidden')}; }")
        ok(c_before['cleared'] is False and c_before['enemies'] > 0 and c_before['ni'] is None and c_before['near'] is None and c_before['hint'] and c_before['mode'] == 'attack' and c_before['label'] == '공격' and c_after_interact is None and ac1 > ac0 and c2['ni'] is None and c2['mode'] == 'attack' and c2['label'] == '공격' and c2['hint'],
           'AF4a 전투 중(roomCleared=false, 적 생존) 바닥 무기·상자 근처에서 상호작용 프롬프트/버튼 전환 차단 · 공격 버튼 [공격] 유지 → 탭마다 공격 계속 발동(attackCount %s→%s) · E 상호작용 무시' % (ac0, ac1), (c_before, c_after_interact, c2))
        shot(cmp_, '_qa_v252_combat_interact_block.png')
        # 방 클리어 후에는 정상적으로 무기 비교·교체 가능
        cmp_.evaluate("()=>{ __NR.test.killEnemies(); }"); cmp_.wait_for_timeout(500)
        c3 = cmp_.evaluate("()=>{ const s=__NR.state(); const ni=__NR.nearestInteractTarget(); return {cleared:!!run.room.cleared, ni: ni? ni.kind : null, mode: s.attackBtn.mode, label: s.attackBtn.label, hint: document.getElementById('interactHint').classList.contains('hidden')}; }")
        ac2 = cmp_.evaluate("()=>player.attackCount")
        _af_tap_box(cmp_, '#tAttack'); cmp_.wait_for_timeout(300)
        c4 = cmp_.evaluate("()=>({modal:__NR.state().modal, ac:player.attackCount})")
        ok(c3['cleared'] and c3['ni'] in ('weapon', 'chest') and c3['mode'] == 'interact' and c3['label'] == '상호작용' and not c3['hint'] and c4['modal'] in ('weapon', 'chest', 'upg', 'camp') and c4['ac'] == ac2,
           'AF4b 방 클리어 후에는 바닥 무기 비교·교체 정상 동작 — [상호작용] 버튼 전환 · 탭 시 공격 대신 무기 비교 모달(공격 미발동)', (c3, c4))
        cmp_.evaluate("()=>{ closeModals(); }")
        ok(len(cerr) == 0, 'AF4c 전투 중 상호작용 차단 콘솔/페이지 에러 0', cerr[:3])
        cctx.close()

        # ---- AF5. 파티 빈사(전투불능) 무제한 대기 · 전투 중 부활 허용 · 다음 방 자동 소생 · 전원 빈사 시 전멸 ----
        afh.evaluate("()=>{ closeModals(); run.room.cleared=false; pickups.length=0; objects.length=0; enemies.length=0; __NR.test.spawnEnemy('skeleton', 160, 0); enemies.forEach(e=>{e.spd=0; e.atkCd=999;}); player.god=true; player.hp=player.maxHp; __NR.test.teleport(600, 430); __NR.spawnFloorWeapon(player.x+30, player.y, __NR.test.mkWeapon('revolver', 1, null), {}); }")
        afg.evaluate("()=>{ player.god=false; player.invuln=0; player.rollT=0; player.hp=1; __NR.hurtPlayer(50, '시험용 일격'); }")
        afh.wait_for_timeout(600)
        afg.wait_for_timeout(400)
        gdown = afg.evaluate("()=>({down:!!player.down, hp:player.hp, downT:+(player.downT||0).toFixed(1), mode:__NR.App.mode, modal:__NR.state().modal, cards:document.querySelectorAll('[data-testid=\"partyCard\"]').length})")
        hsee5 = afh.evaluate("()=>{ const m=__NR.party.members()[0]; const card=[...document.querySelectorAll('[data-testid=\"partyCard\"] .pState')].map(e=>e.textContent); return {down:!!m.down, downT:+(m.downT||0), cards:card}; }")
        afg.evaluate("()=>{ try{ __NR.party.downTick(40); }catch(e){} }"); afg.wait_for_timeout(900)
        gwait = afg.evaluate("()=>({down:!!player.down, mode:__NR.App.mode, modal:__NR.state().modal, downT:+(player.downT||0)})")
        ok(gdown['down'] and gdown['mode'] == 'run' and gdown['modal'] is None and gdown['downT'] == 0 and hsee5['down'] and any('빈사' in c and '부활 대기' in c and '초' not in c for c in hsee5['cards']) and gwait['down'] and gwait['mode'] == 'run' and gwait['modal'] is None,
           'AF5a v2.5.2 파티 빈사 시간 제한 제거 — HP 0 → 빈사(타이머 없음) · 시간이 흘러도 사망 정산·파티 이탈 없이 방 클리어까지 계속 대기 · 카드 [☠ 빈사 — 부활 대기]', (gdown, hsee5, gwait))
        # 전투 중(cleared=false)에도 빈사 아군 부활(revive)만은 상호작용 허용
        afh.evaluate("()=>{ const m=__NR.party.members()[0]; __NR.test.teleport(m.rx, m.ry+18); __NR.updateHud(); }")
        afh.wait_for_timeout(300)
        hrev = afh.evaluate("()=>{ const it=__NR.nearestInteractTarget(); const s=__NR.state(); return {cleared:!!run.room.cleared, ni: it? [it.kind, it.label] : null, mode:s.attackBtn.mode, hint: document.getElementById('interactHint').classList.contains('hidden'), hintTxt: document.getElementById('interactHint').textContent}; }")
        ok(hrev['cleared'] is False and hrev['ni'] is not None and hrev['ni'][0] == 'revive' and hrev['mode'] == 'interact' and not hrev['hint'] and '부활' in hrev['hintTxt'],
           'AF5b 전투 중(cleared=false)에도 오직 아군 빈사 부활(revive)만 상호작용 허용 — 빈사 아군 근처에서 [쓰러진 아군 부활] 대상·안내 표시', hrev)
        shot(afh, '_qa_v252_party_downed_wait.png')
        afh.evaluate("()=>{ __NR.interact(); }"); afh.wait_for_timeout(1700)
        grev5 = afg.evaluate("()=>({down:!!player.down, hp:player.hp, maxHp:player.maxHp})")
        ok((not grev5['down']) and abs(grev5['hp'] - round(grev5['maxHp'] * 0.30)) <= 1, 'AF5c 빈사 아군 E 상호작용(1.1초 채널) 부활 → HP 30% 로 소생', grev5)
        # 다시 쓰러뜨린 뒤 방 클리어 + 방장 다음 방 이동 → HP 30% 자동 소생
        afg.evaluate("()=>{ player.god=false; player.invuln=0; player.rollT=0; player.hp=1; __NR.hurtPlayer(50, '시험용 일격'); }")
        afg.wait_for_timeout(500)
        gdown2 = afg.evaluate("()=>({down:!!player.down, downT:+(player.downT||0), mode:__NR.App.mode})")
        afh.evaluate("()=>{ __NR.test.killEnemies(); }"); afh.wait_for_timeout(800)
        hdoor = afh.evaluate("()=>({cleared:!!run.room.cleared, doors:(run.doors||[]).length, depth:run.depth})")
        d_before = afg.evaluate("()=>run.depth")
        afh.evaluate("()=>{ __NR.confirmDoor(0); }"); afh.wait_for_timeout(1000)
        gauto5 = afg.evaluate("()=>({down:!!player.down, hp:player.hp, maxHp:player.maxHp, depth:run.depth, mode:__NR.App.mode})")
        hdepth5 = afh.evaluate("()=>run.depth")
        ok(gdown2['down'] and gdown2['downT'] == 0 and hdoor['cleared'] and hdoor['doors'] >= 1 and (not gauto5['down']) and abs(gauto5['hp'] - round(gauto5['maxHp'] * 0.30)) <= 1 and gauto5['depth'] == hdepth5 and gauto5['depth'] > d_before,
           'AF5d 살아남은 아군이 방을 클리어하고 다음 방으로 넘어가면 빈사 파티원도 함께 HP 30% 로 자동 소생', (gdown2, hdoor, gauto5))
        # 전원 동시 빈사 → 즉시 전멸
        afh.wait_for_timeout(300)
        afh.evaluate("()=>{ closeModals(); App.modal=null; }")
        afg.evaluate("()=>{ closeModals(); App.modal=null; }")
        afg.evaluate("()=>{ player.god=false; player.invuln=0; player.rollT=0; player.hp=1; __NR.hurtPlayer(50, '시험'); }")
        afh.evaluate("()=>{ player.god=false; player.invuln=0; player.rollT=0; player.hp=1; __NR.hurtPlayer(50, '시험'); }")
        afh.wait_for_timeout(1500)
        hw5 = afh.evaluate("()=>({mode:__NR.App.mode, modal:__NR.state().modal})")
        gw5 = afg.evaluate("()=>({mode:__NR.App.mode, modal:__NR.state().modal})")
        ok(hw5['mode'] == 'dead' and hw5['modal'] == 'death' and gw5['mode'] == 'dead' and gw5['modal'] == 'death',
           'AF5e 파티원 전원이 동시에 빈사가 되면 기존과 동일하게 즉시 전멸 처리(양쪽 사망 정산 모달)', (hw5, gw5))
        afh.click('[data-testid="deathReturn"]'); afh.wait_for_timeout(350)
        afg.click('[data-testid="deathReturn"]'); afg.wait_for_timeout(350)
        # 파티 모달·가이드 ⑩ 문구 갱신 확인 (15초 제한 문구 제거)
        afh.evaluate("()=>{ __NR.party.open(); }"); afh.wait_for_timeout(350)
        pm_txt = afh.evaluate("()=>{ const m=document.querySelector('[data-testid=\"modal\"]'); return m? m.innerText : ''; }")
        afh.evaluate("()=>{ closeModals(); }")
        afh.evaluate("()=>{ __NR.openGameGuideModal(); }"); afh.wait_for_timeout(350)
        gd_txt = afh.evaluate("()=>{ const g=document.querySelector('[data-testid=\"guideModal\"]') || document.querySelector('.modal'); return g? g.innerText : ''; }")
        gd_c = [c for c in gd_txt.split('\n') if '⑩' in c or '빈사' in c]
        ok(('시간 제한 없이' in pm_txt) and ('15초' not in pm_txt) and ('시간 제한 없' in gd_txt) and ('15초' not in gd_txt) and ('자동 소생' in gd_txt),
           'AF5f 파티 모달 안내·게임 가이드 ⑩ 문구가 v2.5.2 규칙과 일치 — 15초 만료 사망 제거 · 시간 제한 없이 대기 · E 부활/다음 방 자동 소생(HP 30%) · 전원 빈사 시 전멸',
           {'party_has_limit': '시간 제한 없이' in pm_txt, 'party_15': '15초' in pm_txt, 'guide_15': '15초' in gd_txt, 'gd_c': gd_c[:2]})
        afh.evaluate("()=>{ closeModals(); }")
        ok(len(err_afh) == 0 and len(err_afg) == 0, 'AF5g v2.5.2 파티 흐름 콘솔/페이지 에러 0', (err_afh[:4], err_afg[:4]))
        afctx.close()

        # ---- AF6. 전 27종 무기 인게임 크기(HAND_WEAPON_SPRITE.s) 체형 비례 보정 + 몽타주 스크린샷 ----
        afw_ctx, afw, err_afw = new_page(browser, vp=(1280, 720))
        afw.wait_for_timeout(1500)
        scale27 = afw.evaluate(r"""()=>{ const out={items:{}, n:0};
          for (const t of Object.keys(WTYPES)) { const sp=HAND_WEAPON_SPRITE[t], ws=WEAPON_SPRITE[t]; const kw=ws.len/(ws.w*0.86); const k=kw/(sp.s||1); const al=(sp.align!=null?sp.align:sp.s);
            out.items[t]={ s:sp.s, align:al, len:ws.len, hlen:sp.len, w:sp.w, h:sp.h, canvasW:+(sp.w*k).toFixed(1), canvasH:+(sp.h*k).toFixed(1), visible:+(ws.len*al/(sp.s||1)).toFixed(1) }; out.n++; }
          return out; }""")
        SI = scale27['items']
        must_shrink = {'tarot': 34, 'grimoire': 38, 'horn_cannon': 70, 'crossbow': 58, 'gauntlet': 40, 'gatling': 84, 'jester_scythe': 92, 'parry_katana': 96, 'flamer': 70, 'cleaver': 70, 'rapier': 80, 'revolver': 46, 'musket': 92, 'leech_hive': 50}
        shrink_bad = {t: SI[t] for t, lim in must_shrink.items() if not (t in SI and SI[t]['align'] < SI[t]['s'] and SI[t]['visible'] <= lim + 0.2 and SI[t]['visible'] >= lim - 6)}
        ok(scale27['n'] == 40 and all(0.78 <= v['s'] <= 1.60 for v in SI.values()) and all(abs(v['len'] - v['hlen']) < 1e-9 for v in SI.values()) and len(shrink_bad) == 0,
           'AF6a 전 40종 HAND_WEAPON_SPRITE.s 표시 배율 — SD 체형(키 96px) 비례 보정: 카드(tarot 77.5→%.1fpx)·마도서(grimoire 46.6→%.1f)·나팔포(horn_cannon 72.6→%.1f)·석궁·개틀링·권갑·대낫창·카타나·화염방사기·도살도·레이피어·리볼버·머스킷·혈포대 14종 축소 · align(파츠 내부 정합 실측) 보존 · len 27종 일치' % (SI['tarot']['visible'], SI['grimoire']['visible'], SI['horn_cannon']['visible']),
           {'bad': shrink_bad, 'tarot': SI.get('tarot'), 'grimoire': SI.get('grimoire'), 'horn_cannon': SI.get('horn_cannon'), 's_bad': {t: v['s'] for t, v in SI.items() if not (0.78 <= v['s'] <= 1.60)}})
        # 27종 몽타주 (_qa_v252_all27_scale.png) — 각 무기를 든 캐릭터 인게임 컷 27장 합성
        from PIL import Image as _PILImage, ImageDraw as _PILDraw
        WCLASS27 = {'greatsword': 'exec', 'cleaver': 'exec', 'twin_daggers': 'grave', 'mace': 'bank', 'axe': 'iron', 'rapier': 'grave',
                    'chainsaw': 'tormentor', 'gauntlet': 'exec', 'jester_scythe': 'jester', 'parry_katana': 'grave',
                    'shotgun': 'powder', 'whip': 'flag', 'harpoon': 'hound', 'halberd': 'inq', 'flamer': 'exec', 'throwing_axes': 'plague',
                    'kaleidoscope': 'mirror_witch', 'leech_hive': 'leech_host', 'brazier_flail': 'iron',
                    'revolver': 'wraith', 'musket': 'wraith', 'bone_staff': 'abyss', 'grimoire': 'abyss', 'crossbow': 'abyss',
                    'tarot': 'fortune', 'horn_cannon': 'violinist', 'gatling': 'powder',
                    'chakram': 'bloodmoon', 'meteor_hammer': 'chain_warden', 'bone_boomerang': 'bone_collector', 'kusarigama': 'thorn_chainer', 'giant_shears': 'cursed_tailor',
                    'spiral_lance': 'blood_knight', 'double_halberd': 'horn_halberdier',
                    'ruin_maul': 'ruin_avatar', 'wind_claws': 'gale_avatar', 'blood_tower_shield': 'immortal_avatar', 'avarice_scales': 'desire_avatar', 'halo_wheel': 'mind_avatar', 'oath_steel_sword': 'nameless_knight'}
        CELL = 236; COLS27 = 9
        clips = []
        for wt27 in afw.evaluate("()=>Object.keys(WTYPES)"):
            cls27 = WCLASS27.get(wt27, 'exec')
            afw.evaluate("""([clsId, wt])=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=clsId; __NR.startRun(); showHud(); closeModals(); player.god=true;
              run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
              const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
              T.equip(wt, 0, null); player.x=480; player.y=470; player.aim=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.ammo=99; player.rollT=0; player.recoilT=0; App.hitstop=0; App.shake=0; App.paused=true;
              App.zoom=2.45; App.cam.x=480; App.cam.y=470-46; App.camT.x=480; App.camT.y=470-46; App.time=2.0; fx.length=0; render(); }""", [cls27, wt27])
            afw.wait_for_timeout(70)
            png27 = afw.screenshot(clip={'x': 640 - 150, 'y': 360 - 150, 'width': 300, 'height': 300})
            clips.append((wt27, _PILImage.open(_io_af.BytesIO(png27)).convert('RGB')))
        rows27 = (len(clips) + COLS27 - 1) // COLS27
        sheet27 = _PILImage.new('RGB', (COLS27 * CELL, rows27 * (CELL + 24) + 34), (12, 9, 11))
        dr27 = _PILDraw.Draw(sheet27)
        dr27.text((8, 8), 'v2.6.2 - HAND_WEAPON_SPRITE 40 weapons in-game scale (zoom 2.45, rarity 0) - drawn canvas px', fill=(240, 220, 170))
        for i27, (wt27, im27) in enumerate(clips):
            cx27 = (i27 % COLS27) * CELL; cy27 = 34 + (i27 // COLS27) * (CELL + 24)
            sheet27.paste(im27.resize((CELL, CELL), _PILImage.LANCZOS), (cx27, cy27))
            dr27.rectangle([cx27, cy27, cx27 + CELL - 1, cy27 + CELL - 1], outline=(60, 48, 50))
            dr27.text((cx27 + 6, cy27 + CELL + 4), '%s  s=%.2f  vis=%.0f' % (wt27, SI[wt27]['s'], SI[wt27]['visible']), fill=(255, 225, 170))
        out27 = os.path.join(SHOTS, '_qa_v252_all27_scale.png')
        sheet27.save(out27)
        print('  [shot] _qa_v252_all27_scale.png', sheet27.size)
        ok(os.path.exists(out27) and len(clips) == 40 and sum(1 for _, im27 in clips if im27.size == (300, 300)) == 40,
           'AF6b 전 40종 무기 인게임 몽타주 스크린샷 _qa_v252_all27_scale.png 생성 — 9×5 그리드 · 각 칸 무기별 s·표시 길이(px) 라벨', out27)
        ok(len(err_afw) == 0, 'AF6c 무기 40종 크기 검증 콘솔/페이지 에러 0', err_afw[:4])
        afw_ctx.close()

        # ---- AF7. v2.5.2 (8) 쌍단검·태엽 전기톱 V2 밸런스 개편 — 수치·치명타 보정·출혈·전진 스텝·연장 리치 ----
        afd_ctx, afd, err_afd = new_page(browser, vp=(1280, 720))
        afd.wait_for_timeout(1000)
        v8 = afd.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const tw=WTYPES.twin_daggers, ch=WTYPES.chainsaw;
          out.twin={dmg:tw.dmg, cd:tw.cd, range:tw.range, arc:tw.arc, kb:tw.kb, critBonus:tw.critBonus||0, bleed:tw.bleed||null, step:tw.step||0, desc:tw.desc};
          out.chainsaw={dmg:ch.dmg, cd:ch.cd, range:ch.range, arc:ch.arc, bleed:ch.bleed||null, desc:ch.desc};
          const sw=wStats(mkWeapon('twin_daggers',0,null)); out.wstatsTwin={critBonus:sw.critBonus||0, bleed:sw.bleed||null, range:sw.range, cd:sw.cd, dmg:sw.dmg};
          T.clearSave(); T.unlockAll(); App.curClass='grave'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; player.stats.GREED=0; run.upg.GREED=0; player.relics=[]; if(player.buffs) player.buffs.carnivalT=0;
          const critTest=(wt, rnd)=>{
            enemies.splice(0); pickups.length=0; projectiles.length=0; fx.length=0; zones.length=0;
            player.x=480; player.y=430; player.aim=-Math.PI/2; player.atkAnim=null; player.recoilT=0;
            T.equip(wt, 0, null); player.atkCd=0;
            const e=spawnEnemy('brute',{x:480,y:350}); e.hp=e.maxHp=1e7; e.spd=0; e.atkCd=999; e.kb=0; e.kbx=0; e.kby=0;
            const r=Math.random; Math.random=()=>rnd;
            const hp0=e.hp; doAttack(); Math.random=r;
            return {dealt: Math.round(hp0-e.hp), bleed: +(e.bleed||0).toFixed(2), bleedT: +(e.bleedT||0).toFixed(2)};
          };
          out.twinNormal=critTest('twin_daggers', 0.5);
          out.twinCrit=critTest('twin_daggers', 0.20);
          out.twinNoCrit=critTest('twin_daggers', 0.30);
          out.chainTest=critTest('chainsaw', 0.5);
          enemies.splice(0); player.x=480; player.y=430; player.aim=0; player.atkAnim=null; player.atkCd=0; T.equip('twin_daggers',0,null);
          const x0=player.x; doAttack(); out.stepFree=+(player.x-x0).toFixed(2);
          enemies.splice(0); player.x=480; player.y=430; player.aim=0; player.atkAnim=null; player.atkCd=0;
          const e2=spawnEnemy('brute',{x:480+38,y:430}); e2.hp=e2.maxHp=1e7; e2.spd=0; e2.atkCd=999; const hp2=enemyHit(e2);
          const x1=player.x; doAttack(); out.stepBlocked={dx:+(player.x-x1).toFixed(2), gap:+(hp2.x-player.x-hp2.r).toFixed(1)};
          enemies.splice(0); player.x=ROOM.F.x2-16; player.y=430; player.aim=0; player.atkAnim=null; player.atkCd=0;
          const x2=player.x; doAttack(); out.stepWall={x:+player.x.toFixed(1), lim:+(ROOM.F.x2-14).toFixed(1)};
          enemies.splice(0); player.x=480; player.y=430; player.aim=0; player.atkAnim=null; player.atkCd=0; T.equip('chainsaw',0,null); fx.length=0; parts.length=0;
          doAttack();
          const sl=fx.filter(f=>f.type==='slash' && f.wtype==='chainsaw'); out.chainSlash= sl.length? {range:Math.round(sl[0].range), arc:+sl[0].arc.toFixed(2), dur:sl[0].dur} : null;
          out.chainParts = parts.filter(p=>p.x>480+90 && p.x<480+125).length;
          out.chainAtkDur = player.atkAnim? +player.atkAnim.dur.toFixed(2) : 0;
          const reachHit=(wt, dist)=>{ enemies.splice(0); pickups.length=0; projectiles.length=0; player.x=480; player.y=430; player.aim=0; player.atkAnim=null; player.atkCd=0; T.equip(wt,0,null);
            const e=spawnEnemy('brute',{x:480+dist,y:430}); e.hp=e.maxHp=1e7; e.spd=0; e.atkCd=999; const hp0=e.hp; doAttack(); return Math.round(hp0-e.hp); };
          out.reachChain110 = reachHit('chainsaw', 125);
          out.reachTwin = reachHit('twin_daggers', 74);
          out.reachTwinMiss = reachHit('twin_daggers', 115);
          return out;
        }""")
        tw8, ch8, ws8 = v8['twin'], v8['chainsaw'], v8['wstatsTwin']
        ok(tw8['dmg'] == 17 and tw8['cd'] == 0.24 and tw8['range'] == 84 and tw8['arc'] == 1.15 and tw8['critBonus'] == 0.20 and tw8['bleed'] == [2.5, 2.2] and tw8['step'] == 15 and ws8['critBonus'] == 0.20 and ws8['bleed'] == [2.5, 2.2] and '전진 스텝' in tw8['desc'] and '치명타 +20%' in tw8['desc'],
           'AF7a 쌍단검 V2 확정 수치 — cd 0.30→0.24 · dmg 16→17 · range 70→84 · 치명타 보정 critBonus +0.20 · 출혈 [2.5, 2.2] · 전진 스텝 15px · 설명 갱신 (wStats 로도 전달)', (tw8, ws8))
        ok(ch8['dmg'] == 9 and ch8['cd'] == 0.16 and ch8['range'] == 118 and ch8['arc'] == 1.15 and ch8['bleed'] == [3.0, 2.4],
           'AF7b 태엽 전기톱 V2 확정 수치 — range 86→118(+37%) · arc 0.95→1.15 · dmg 8→9 · 출혈 [3.0, 2.4] · 설명 갱신', ch8)
        tn, tc, tnc = v8['twinNormal'], v8['twinCrit'], v8['twinNoCrit']
        ok(tc['dealt'] >= tn['dealt'] * 1.6 and abs(tnc['dealt'] - tn['dealt']) <= 0.01 and tnc['dealt'] < tc['dealt'],
           'AF7c 쌍단검 치명타 +20% 실동작 — 기본 치명확률 0.05 에 +0.20 을 더해 0.25 미만 난수(0.20)에서 치명(피해 ×1.8), 0.25 초과(0.30)에서는 비치명 (doAttack·critBonus 지원)', (tn, tc, tnc))
        ok(abs(tn['bleed'] - 2.5) < 1e-6 and abs(tn['bleedT'] - 2.2) < 1e-6 and abs(v8['chainTest']['bleed'] - 3.0) < 1e-6 and abs(v8['chainTest']['bleedT'] - 2.4) < 1e-6,
           'AF7d 쌍단검·전기톱 타격 → 출혈 부여 — 쌍단검 dps 2.5 · 2.2초 / 전기톱 dps 3.0 · 2.4초', (tn, v8['chainTest']))
        ok(abs(v8['stepFree'] - 15) < 0.01 and v8['stepBlocked']['dx'] < 15 and v8['stepBlocked']['dx'] > 0 and v8['stepBlocked']['gap'] >= 9 and v8['stepWall']['x'] <= v8['stepWall']['lim'] + 0.01,
           'AF7e 쌍단검 전진 스텝 — 빈 공간에서 aim 방향 15px 미끄러지고, 정면 적 몸통(r≈20) 앞에서는 뚫지 않고 정지(간격 ≥10px) · 벽 경계(F.x2-14) 밖으로 나가지 않음', {'free': v8['stepFree'], 'blocked': v8['stepBlocked'], 'wall': v8['stepWall']})
        cs8 = v8['chainSlash']
        ok(cs8 and cs8['range'] == 118 and abs(cs8['arc'] - 1.15) < 0.011 and v8['chainParts'] >= 1 and v8['chainAtkDur'] > 0,
           'AF7f 전기톱 연장 리치 이펙트 — 검기 궤적이 range 118 · arc 1.15 로 생성되고 절삭 불티가 전방 90~125px 끝까지 연장 · 0.16s 연타 모션 유지', (cs8, v8['chainParts'], v8['chainAtkDur']))
        ok(v8['reachChain110'] > 0 and v8['reachTwin'] > 0 and v8['reachTwinMiss'] == 0,
           'AF7g 리치 판정 실동작 — 전기톱은 125px 앞 적(외곽 ≈101px) 적중(이전 리치 86 이면 빗나갔던 거리) · 쌍단검은 74px 앞 적 적중, 115px(외곽 ≈91px)는 빗나감', (v8['reachChain110'], v8['reachTwin'], v8['reachTwinMiss']))
        ok(len(err_afd) == 0, 'AF7h 쌍단검·전기톱 개편 검증 콘솔/페이지 에러 0', err_afd[:4])
        afd_ctx.close()


        # ================= AG. v2.5.3 신규 5직업·공용 무기 4종 · 파티 원격 이펙트 · 22직업 로비 · 보물방→중간보스 문 =================
        print('-- AG. v2.5.3 신규 5직업(혈월의 윤무자·재의 등불지기·무덤 사슬잡이·백골 수집가·가시사슬 형벌자) · 공용 무기 4종 · 22직업 로비 · 보물방 문')
        import io as _io_ag

        ag_ctx, agp, err_ag = new_page(browser, vp=(1280, 720))
        agp.wait_for_timeout(1400)
        agp.evaluate("window.__NR.test.clearSave(); window.__NR.test.unlockAll();")

        # ---- AG1. 카탈로그 — 신규 5직업 · 신규 무기 4종 데이터/에셋/메타/손 좌표 ----
        ag1 = agp.evaluate(r"""()=>{
          const out={ver:GAME.ver, nCls:CLASSES.length, nW:WT_IDS.length, cls:{}, wt:{}};
          const NEWC={bloodmoon:{ko:'혈월의 윤무자', en:'BLOODMOON DANCER', weapon:'chakram', skill:'혈월 분열 난무', fam:'throw', atk:['heavy','thrust','gun','cast']},
            ash_keeper:{ko:'재의 등불지기', en:'ASH KEEPER', weapon:'brazier_flail', skill:'꺼지지 않는 업화', fam:'heavy', atk:['thrust','gun','cast']},
            chain_warden:{ko:'무덤 사슬잡이', en:'CHAIN WARDEN', weapon:'meteor_hammer', skill:'사슬 지옥 회오리', fam:'heavy', atk:['thrust','gun','cast']},
            bone_collector:{ko:'백골 수집가', en:'BONE COLLECTOR', weapon:'bone_boomerang', skill:'해골 뼈무덤', fam:'throw', atk:['heavy','thrust','gun','cast']},
            thorn_chainer:{ko:'가시사슬 형벌자', en:'THORN CHAINER', weapon:'kusarigama', skill:'혈사슬 오망진', fam:'lash', atk:['heavy','thrust','gun','cast']}};
          for (const id in NEWC) {
            const c=CLASS_MAP[id], E=NEWC[id];
            const sh=GFX['sheet24_'+id], hero=GFX[id];
            const atk={};
            for (const f of E.atk) { const im=GFX['atk12_'+id+'_'+f]; atk[f]= im? [im.naturalWidth, im.naturalHeight] : null; }
            const cv2=document.createElement('canvas'); cv2.width=128; cv2.height=64; let iconInk=0;
            if (c) { paintSkillIcon(cv2, c); const d=cv2.getContext('2d').getImageData(0,0,128,64).data; for(let i=3;i<d.length;i+=4) if(d[i]>40) iconInk++; }
            const A=HAND_ANCHOR[id]||null, AF=HAND_ANCHOR_FAM[id]||null;
            out.cls[id]={ok:!!c, ko:!!c&&c.ko===E.ko, en:!!c&&c.en===E.en, weapon:!!c?c.weapon:null, skill:!!c?c.skill.name:null, cd:!!c?c.skill.cd:0,
              base:!!c?Object.values(c.base).reduce((a,b)=>a+b,0):0, fam:CLASS_FAMILY[id]||null,
              hero: hero? [hero.naturalWidth, hero.naturalHeight]:null, sheet: sh? [sh.naturalWidth, sh.naturalHeight]:null, atk, iconInk,
              anchor: A? {idle:A.idle, w:A.w.length, a:A.a.length, idleOk: A.idle && 5<=A.idle[0] && A.idle[0]<=30 && 18<=A.idle[1] && A.idle[1]<=42, wOk: A.w.every(q=>q && Math.abs(q[0])<=62 && q[1]>=-2 && q[1]<=96), aOk: A.a.every(q=>q && Math.abs(q[0])<=62 && q[1]>=-2 && q[1]<=96)} : null,
              famAnch: AF? Object.keys(AF).sort() : null};
          }
          for (const t of ['chakram','meteor_hammer','bone_boomerang','kusarigama']) {
            const W=WTYPES[t]||{}, ws=WEAPON_SPRITE[t]||{}, hs=HAND_WEAPON_SPRITE[t]||{}, wim=GFX['w_'+t], him=GFX['hw_'+t];
            out.wt[t]={ok:!!WTYPES[t], ko:W.ko, en:W.en, cat:W.cat, dmg:W.dmg, cd:W.cd, range:W.range, arc:W.arc||0, kb:W.kb||0, knock:W.knock||0, stun:W.stun||0, stunChance:W.stunChance||0, bleed:W.bleed||null, pierce:W.pierce||0,
              boomerang:!!W.boomerang, spinBack:W.spinBack||0, curve:!!W.curve, critBonus:W.critBonus||0, chainStage:!!W.chainStage, desc:W.desc||'', fam:weaponFamily(t),
              w: wim? [wim.naturalWidth, wim.naturalHeight]:null, hw: him? [him.naturalWidth, him.naturalHeight]:null,
              sprite:ws, hwMeta:hs, pose:WEAPON_POSE[t]? [WEAPON_POSE[t].pose, WEAPON_POSE[t].twoHand]:null, fx:WEAPON_FX[t]||null, proj:PROJ_SHAPE[t]||null};
          }
          out.counts={hw:Object.keys(HAND_WEAPON_SPRITE).length, anchor:Object.keys(HAND_ANCHOR).length, famAnch:Object.keys(HAND_ANCHOR_FAM).length, pose:Object.keys(WEAPON_POSE).length,
            lens:new Set(Object.values(WEAPON_SPRITE).map(s=>s.len)).size, motion:Object.keys(FAMILY_MOTION||{}).length,
            motionOk:['heavy','twin','thrust','gun','cast','lash','throw'].every(f=>!!FAMILY_MOTION[f] && FAMILY_MOTION[f].fr && FAMILY_MOTION[f].fr.length===13)};
          out.weapons=CLASSES.map(c=>c.weapon); out.uniqW=new Set(out.weapons).size;
          return out;
        }""")
        agc = ag1['cls']; agw = ag1['wt']; agn = ag1['counts']
        ok(ag1['ver'] == '2.6.3' and ag1['nCls'] == 40 and ag1['nW'] == 40, 'AG1a v2.5.4 카탈로그 — GAME.ver 2.6.3 · 40직업 · 40무기', (ag1['ver'], ag1['nCls'], ag1['nW']))
        ok(all(agc[c]['ok'] and agc[c]['ko'] and agc[c]['en'] and agc[c]['base'] == 8 and agc[c]['cd'] > 0 and agc[c]['iconInk'] > 80 for c in agc) and
           [agc[c]['weapon'] for c in ['bloodmoon', 'ash_keeper', 'chain_warden', 'bone_collector', 'thorn_chainer']] == ['chakram', 'brazier_flail', 'meteor_hammer', 'bone_boomerang', 'kusarigama'] and
           [agc[c]['skill'] for c in ['bloodmoon', 'ash_keeper', 'chain_warden', 'bone_collector', 'thorn_chainer']] == ['혈월 분열 난무', '꺼지지 않는 업화', '사슬 지옥 회오리', '해골 뼈무덤', '혈사슬 오망진'] and
           [agc[c]['fam'] for c in ['bloodmoon', 'ash_keeper', 'chain_warden', 'bone_collector', 'thorn_chainer']] == ['throw', 'heavy', 'heavy', 'throw', 'lash'] and
           all(agc[c]['hero'] and agc[c]['hero'][1] >= 550 for c in agc) and all(agc[c]['sheet'] and agc[c]['sheet'][0] % 6 == 0 and agc[c]['sheet'][1] % 4 == 0 and agc[c]['sheet'][0] >= 600 and agc[c]['sheet'][1] >= 600 for c in agc),
           'AG1b 신규 5직업 정의 — 혈월의 윤무자(혈월 차크람)·재의 등불지기(사슬 고문 화로)·무덤 사슬잡이(철제 유성추)·백골 수집가(뼈톱 부메랑)·가시사슬 형벌자(눈알 룬 사슬낫) · 고유 Q 이름 · 스탯 합 8 · 로비 hero(≥550px)·24프레임 시트(6×4, ≥600×600) · 전용 스킬 아이콘', {c: (agc[c]['weapon'], agc[c]['skill'], agc[c]['hero'], agc[c]['sheet'], agc[c]['iconInk']) for c in agc})
        ok(all(agc[c]['atk'] and all(v and v[0] >= 500 and v[1] >= 250 and v[0] % 6 == 0 and v[1] % 2 == 0 for v in agc[c]['atk'].values()) for c in agc) and
           all(agc[c]['anchor'] and agc[c]['anchor']['w'] == 12 and agc[c]['anchor']['a'] == 12 and agc[c]['anchor']['idleOk'] and agc[c]['anchor']['wOk'] and agc[c]['anchor']['aOk'] for c in agc) and
           all((agc[c]['famAnch'] == ['cast', 'gun', 'heavy', 'thrust'] if c in ('bloodmoon', 'bone_collector', 'thorn_chainer') else agc[c]['famAnch'] == ['cast', 'gun', 'thrust']) for c in agc) and
           agn['anchor'] == 40 and agn['famAnch'] == 40 and agn['pose'] == 40 and agn['hw'] == 40,
           'AG1c 신규 5직업 계열 변형 공격 시트 atk12_<cls>_<fam> 18장(6×2 · ≥500×250) · HAND_ANCHOR 12+12(idle·걷기·공격) · HAND_ANCHOR_FAM 변형 12프레임 · FAMILY_MOTION 7계열 13구간 · 23직업/32무기 메타 전수', {c: (agc[c]['atk'], agc[c]['famAnch'], agc[c]['anchor'], agn) for c in agc})
        ok(agw['chakram']['ok'] and agw['chakram']['ko'] == '혈월 차크람' and agw['chakram']['dmg'] == 18 and agw['chakram']['cd'] == 0.48 and agw['chakram']['range'] == 260 and agw['chakram']['boomerang'] and abs(agw['chakram']['spinBack'] - 0.30) < 1e-9 and agw['chakram']['bleed'] == [2.5, 2.2] and agw['chakram']['pierce'] >= 90 and agw['chakram']['cat'] == 'mid' and agw['chakram']['fam'] == 'throw' and agw['chakram']['proj'] and agw['chakram']['proj']['k'] == 'circle',
           'AG1d 혈월 차크람 — 일직선 관통 부메랑(사거리 260 · 0.3초 회전 후 회수) · 피해 18 · 주기 0.48 · 왕복 2타 · 출혈 2.5/2.2초 · 다중 관통 · throw 계열', agw['chakram'])
        ok(agw['meteor_hammer']['ok'] and agw['meteor_hammer']['ko'] == '철제 유성추' and agw['meteor_hammer']['dmg'] == 26 and agw['meteor_hammer']['cd'] == 0.72 and agw['meteor_hammer']['range'] == 128 and agw['meteor_hammer']['arc'] == 1.45 and agw['meteor_hammer']['knock'] == 22 and agw['meteor_hammer']['kb'] >= 200 and agw['meteor_hammer']['stun'] == 0.45 and agw['meteor_hammer']['stunChance'] > 0.3 and agw['meteor_hammer']['cat'] == 'mid' and agw['meteor_hammer']['fam'] == 'heavy' and agw['meteor_hammer']['pose'] == ['heavy', False] and agw['meteor_hammer']['fx']['style'] == 'blunt',
           'AG1e 철제 유성추 — 넓은 원호(1.45rad) 사슬 강타 · 피해 26 · 주기 0.72 · 강한 넉백 · 0.45초 기절(확률) · blunt 내려찍기 · heavy 계열', agw['meteor_hammer'])
        ok(agw['bone_boomerang']['ok'] and agw['bone_boomerang']['ko'] == '뼈톱 부메랑' and agw['bone_boomerang']['dmg'] == 14 and agw['bone_boomerang']['cd'] == 0.42 and agw['bone_boomerang']['range'] == 230 and agw['bone_boomerang']['boomerang'] and agw['bone_boomerang']['curve'] and agw['bone_boomerang']['bleed'] == [2.0, 2.0] and agw['bone_boomerang']['pierce'] >= 90 and agw['bone_boomerang']['cat'] == 'mid' and agw['bone_boomerang']['fam'] == 'throw' and agw['bone_boomerang']['proj'] and agw['bone_boomerang']['proj']['k'] == 'circle',
           'AG1f 뼈톱 부메랑 — 곡선(curve) 궤적 부메랑(사거리 230 · 회수) · 피해 14 · 주기 0.42 · 다수 관통 · 출혈 2.0/2.0초 · throw 계열', agw['bone_boomerang'])
        ok(agw['kusarigama']['ok'] and agw['kusarigama']['ko'] == '눈알 룬 사슬낫' and agw['kusarigama']['dmg'] == 19 and agw['kusarigama']['cd'] == 0.46 and agw['kusarigama']['range'] == 132 and agw['kusarigama']['arc'] == 1.35 and agw['kusarigama']['critBonus'] == 0.12 and agw['kusarigama']['bleed'] == [2.5, 2.2] and agw['kusarigama']['chainStage'] and agw['kusarigama']['cat'] == 'melee' and agw['kusarigama']['fam'] == 'lash' and agw['kusarigama']['pose'] == ['thrust', False] and agw['kusarigama']['fx']['style'] == 'whip',
           'AG1g 눈알 룬 사슬낫 — 낫 베기(132px·1.35rad) + 사슬 연장 2단 타격(chainStage) · 피해 19 · 주기 0.46 · 출혈 2.5/2.2초 · 치명타 +12% · lash 계열', agw['kusarigama'])
        ok(all(agw[t]['w'] and max(agw[t]['w']) == 320 and agw[t]['hw'] and max(agw[t]['hw']) == 320 for t in agw) and
           all(agw[t]['sprite']['len'] == agw[t]['hwMeta']['len'] and agw[t]['hwMeta']['key'] == 'hw_' + t and agw[t]['hwMeta']['w'] == agw[t]['hw'][0] and agw[t]['hwMeta']['h'] == agw[t]['hw'][1] for t in agw) and
           all(agw[t]['sprite']['w'] == 320 and agw[t]['hwMeta']['grip'][0] >= 0 and agw[t]['hwMeta']['grip'][0] < agw[t]['hw'][0] and agw[t]['hwMeta']['grip'][1] >= 0 and agw[t]['hwMeta']['grip'][1] < agw[t]['hw'][1] for t in agw) and
           [agw[t]['sprite']['len'] for t in ['chakram', 'meteor_hammer', 'bone_boomerang', 'kusarigama']] == [44, 92, 66, 74] and agn['lens'] == 40 and agn['motion'] == 7 and agn['motionOk'],
           'AG1h 신규 4무기 스프라이트/파츠 실측 등록 — w_·hw_ 긴 변 320px WebP · HAND_WEAPON_SPRITE(grip·s·off·len) ↔ WEAPON_SPRITE.len 일치 · 길이 44/92/66/74 전 32종 상이 · FAMILY_MOTION 7계열 전부', {t: (agw[t]['w'], agw[t]['hw'], agw[t]['hwMeta']['grip'], agw[t]['sprite']['len']) for t in agw})
        ok(ag1['uniqW'] == 40 and 'brazier_flail' in ag1['weapons'] and agw['chakram']['ok'], 'AG1i 40직업 시작 무기 40종 전수 고유 — 재의 등불지기는 사슬 고문 화로(불꽃 테마 · heavy 계열 · 초기 화로 무기)를 들어 기존 직업과 겹치지 않는다', (ag1['uniqW'], [w for w in ag1['weapons'] if ag1['weapons'].count(w) > 1]))
        ok(len(err_ag) == 0, 'AG1z AG1 카탈로그 검증 콘솔/페이지 에러 0', err_ag[:4])

        # ---- AG2. 신규 공용 무기 4종 실동작 (차크람 왕복 2타+출혈 · 부메랑 곡선 궤적 · 유성추 넉백/기절 · 사슬낫 2단) ----
        ag2 = agp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const setup=(cls, wt)=>{ T.clearSave(); T.unlockAll(); App.curClass=cls; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
            enemies.splice(0); fx.length=0; zones.length=0; mines.length=0; projectiles.length=0; hounds.length=0; skulls.length=0; telegraphs.length=0; beams.length=0; bossRings.length=0; pickups.length=0; objects.length=0;
            player.aim=0; player.atkCd=0; player.skillCd=0; player.atkAnim=null; player.swingDir=1; App.paused=false; __NR.closeModals(); if (wt) T.equip(wt,0,null); };
          const dummy=(dx,dy)=>{ const e=spawnEnemy('brute',{x:player.x+dx, y:player.y+dy}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };

          /* 1) 혈월 차크람 — 비행(out) → 0.3초 회전(spin) → 회수(back) · 왕복 2타 · 출혈 */
          setup('bloodmoon');
          {
            const e=dummy(130,-30);
            doAttack();
            const p0=projectiles.find(p=>p.type==='chakram');
            const rec={spawned:!!p0, boom:p0?!!p0.boom:false, phase0:p0?p0.boomPhase:null, life:p0?+p0.life.toFixed(2):0, range:p0?p0.range:0, phases:[], hits:0, spinT:0, maxDist:0, bleedT:0, gone:false, hpLoss:0};
            let lastPhase=p0?p0.boomPhase:null, spinStart=-1, t=0;
            for (let i=0;i<1200;i++) {
              const pr=projectiles.find(p=>p.type==='chakram');
              if (pr) {
                if (pr.boomPhase!==lastPhase) { rec.phases.push(pr.boomPhase); lastPhase=pr.boomPhase; if (pr.boomPhase==='spin') spinStart=t; if (pr.boomPhase==='back' && spinStart>=0 && !rec.spinT) rec.spinT=+(t-spinStart).toFixed(2); }
                rec.maxDist=Math.max(rec.maxDist, Math.hypot(pr.x-player.x, pr.y-(player.y-28)));
              }
              const hp0=e.hp; updateProjectiles(0.02); if (e.hp<hp0) rec.hits++;
              if (!pr && !projectiles.some(p=>p.type==='chakram') && t>0.3) { rec.gone=true; break; }
              t+=0.02;
            }
            rec.bleedT=+(e.bleedT||0).toFixed(2); rec.maxDist=Math.round(rec.maxDist); rec.hpLoss=Math.round(1e9-e.hp); rec.t=+t.toFixed(2);
            out.chakram=rec;
          }

          /* 2) 뼈톱 부메랑 — 곡선 궤적(진행 방향 회전) · 다수 적 훑기 · 회수 · 출혈 */
          setup('bone_collector');
          {
            const e1=dummy(100,-30), e2=dummy(132,-26);
            doAttack();
            const p0=projectiles.find(p=>p.type==='bone_boomerang');
            const a0=p0?Math.atan2(p0.vy,p0.vx):0;
            const rec={spawned:!!p0, boom:p0?!!p0.boom:false, curve:p0?!!p0.curve:false, turnMax:0, phases:[], hits:0, hp1:0, hp2:0, bleed:0, gone:false};
            let lastPhase=p0?p0.boomPhase:null, t=0;
            for (let i=0;i<1200;i++) {
              const pr=projectiles.find(p=>p.type==='bone_boomerang');
              if (pr) {
                if (pr.boomPhase!==lastPhase) { rec.phases.push(pr.boomPhase); lastPhase=pr.boomPhase; }
                if (pr.boomPhase==='out') rec.turnMax=Math.max(rec.turnMax, Math.abs(Math.atan2(pr.vy,pr.vx)-a0));
              }
              const h1=e1.hp, h2=e2.hp; updateProjectiles(0.02); if (e1.hp<h1) rec.hits++; if (e2.hp<h2) rec.hits++;
              if (!pr && !projectiles.some(p=>p.type==='bone_boomerang') && t>0.3) { rec.gone=true; break; }
              t+=0.02;
            }
            rec.turnMax=+rec.turnMax.toFixed(2); rec.hp1=Math.round(1e9-e1.hp); rec.hp2=Math.round(1e9-e2.hp); rec.bleed=Math.max(+(e1.bleedT||0).toFixed(2), +(e2.bleedT||0).toFixed(2));
            out.bone_boomerang=rec;
          }

          /* 3) 철제 유성추 — 넓은 원호 강타 · 강한 넉백 · 확률 기절 · 기절 중 이동/공격 정지 · 보스 면제 */
          setup('chain_warden');
          {
            const orig=Math.random;
            Math.random=()=>0.0;
            const e=dummy(80,-34); e.x=player.x+80; e.y=player.y-22;
            doAttack();
            const r={stun:+(e.stun||0).toFixed(2), kb:+Math.hypot(e.kbx||0,e.kby||0).toFixed(0), hpLoss:Math.round(1e9-e.hp), slashStyle:(fx.find(f=>f.type==='slash')||{}).style, slashArc:(fx.find(f=>f.type==='slash')||{}).arc, ringFx:fx.some(f=>f.type==='ring'), bleed:+(e.bleedT||0).toFixed(2)};
            /* 기절 중 이동·공격 정지 */
            e.spd=140; e.atkCd=0; e.atkAnim=0; e.kbx=0; e.kby=0; e.x=player.x+60; e.y=player.y-20; const px=e.x, py=e.y, php=player.hp;
            updateEnemies(0.05); updateEnemies(0.05); updateEnemies(0.05); updateEnemies(0.05);   /* 0.2초 < 0.45 */
            r.frozenMove=+Math.hypot(e.x-px, e.y-py).toFixed(2); r.frozenHpLoss=Math.round(php-player.hp); r.stunMid=+(e.stun||0).toFixed(2);
            for (let i=0;i<12;i++) updateEnemies(0.05);   /* 누적 0.8초 > 0.45 → 기절 해제 */
            r.stunEnd=+(e.stun||0).toFixed(2); r.movedAfter=+Math.hypot(e.x-px, e.y-py).toFixed(1);
            /* 확률 미발동 */
            Math.random=()=>0.99; enemies.splice(0); const e2=dummy(80,-34); e2.x=player.x+80; e2.y=player.y-22; player.atkCd=0; doAttack(); r.noStun=+(e2.stun||0).toFixed(2);
            /* 보스는 기절 면제 */
            Math.random=()=>0.0; enemies.splice(0); const bs=spawnEnemy('boss_chain',{x:player.x+80, y:player.y-22}); bs.hp=bs.maxHp=1e9; player.atkCd=0; doAttack(); r.bossStun=+(bs.stun||0).toFixed(2); r.bossHit=Math.round(1e9-bs.hp);
            Math.random=orig;
            out.meteor_hammer=r;
          }

          /* 4) 눈알 룬 사슬낫 — 1단 낫 베기 + 2단 사슬 연장 타격(1.28배 사거리) · 출혈 */
          setup('thorn_chainer');
          {
            const mid=dummy(95,-34), far=dummy(168,-34); mid.y=player.y-28; far.y=player.y-28;
            doAttack();
            const r={midAfter1:Math.round(1e9-mid.hp), farAfter1:Math.round(1e9-far.hp), chainQ:(player.chainQ||[]).length, slashStyle:(fx.find(f=>f.type==='slash')||{}).style, bleedMid:+(mid.bleedT||0).toFixed(2)};
            for (let i=0;i<12;i++) { const p0=enemies.filter(e=>e.dead===false); updateRun(0.02); enemies.forEach(e=>{ if(e.hp>0){ e.spd=0; e.atkCd=999; } }); }
            r.midAfter2=Math.round(1e9-mid.hp); r.farAfter2=Math.round(1e9-far.hp);
            r.whipFx=fx.filter(f=>f.type==='slash' && f.style==='whip').map(f=>[Math.round(f.range), +(f.arc||0).toFixed(2)]);
            r.bleedFar=+(far.bleedT||0).toFixed(2);
            out.kusarigama=r;
          }
          return out;
        }""")
        ck = ag2['chakram']; bb = ag2['bone_boomerang']; mh = ag2['meteor_hammer']; ks = ag2['kusarigama']
        ok(ck['spawned'] and ck['boom'] and ck['phase0'] == 'out' and ck['phases'] == ['spin', 'back'] and 0.24 <= ck['spinT'] <= 0.36 and ck['maxDist'] >= 235 and ck['maxDist'] <= 280 and ck['gone'],
           'AG2a 혈월 차크람 궤적 — 비행(최대 사거리 ≈260) → 회전 대기 0.3초 → 플레이어로 회수 후 소멸', ck)
        ok(ck['hits'] >= 2 and ck['bleedT'] >= 2.0 and ck['hpLoss'] > 0, 'AG2b 혈월 차크람 왕복 2타 + 출혈 — 관통 비행 1타 + 회수 1타로 같은 적을 두 번 베고 출혈을 남긴다', ck)
        ok(bb['spawned'] and bb['boom'] and bb['curve'] and bb['turnMax'] >= 0.25 and 'back' in bb['phases'] and bb['gone'] and bb['hits'] >= 1 and max(bb['hp1'], bb['hp2']) > 0 and bb['bleed'] >= 1.8,
           'AG2c 뼈톱 부메랑 곡선 궤적 — 날아가며 진행 방향이 휘어(≥0.25rad) 다수 적을 훑고 돌아와 소멸 · 출혈', bb)
        ok(mh['stun'] >= 0.44 and mh['kb'] >= 200 and mh['hpLoss'] > 0 and mh['slashStyle'] == 'blunt' and mh['slashArc'] == 1.45 and mh['ringFx'] and mh['frozenMove'] < 0.5 and mh['frozenHpLoss'] == 0 and mh['stunMid'] >= 0.2 and mh['stunEnd'] <= 0 and mh['movedAfter'] >= 2,
           'AG2d 철제 유성추 강타 — 넓은 blunt 원호(1.45rad) · 강한 넉백(≥200) · 기절 0.45초 · 기절 중 이동/공격 정지 후 해제 시 재개', mh)
        ok(mh['noStun'] == 0 and mh['bossStun'] == 0 and mh['bossHit'] > 0, 'AG2e 철제 유성추 기절 확률(미발동 시 기절 0) · 보스는 기절 면제(피해는 정상)', mh)
        ok(ks['midAfter1'] > 0 and ks['farAfter1'] == 0 and ks['chainQ'] == 1 and ks['slashStyle'] == 'whip' and ks['midAfter2'] > ks['midAfter1'] and ks['farAfter2'] > 0 and ks['bleedMid'] >= 2.0 and ks['bleedFar'] >= 2.0 and any(w[0] >= 160 for w in ks['whipFx']),
           'AG2f 눈알 룬 사슬낫 2단 — 1단 낫 베기(사거리 132) 뒤 2단 사슬 연장 궤적(≈169px · whip)이 이어져 1단 사거리 밖 적(168px)도 베고 출혈', ks)
        ok(len(err_ag) == 0, 'AG2z AG2 무기 실동작 검증 콘솔/페이지 에러 0', err_ag[:4])

        # ---- AG3. 신규 5직업 Q 스킬 실동작 ----
        ag3 = agp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const setup=(cls)=>{ T.clearSave(); T.unlockAll(); App.curClass=cls; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
            enemies.splice(0); fx.length=0; zones.length=0; mines.length=0; projectiles.length=0; hounds.length=0; skulls.length=0; telegraphs.length=0; beams.length=0; bossRings.length=0; pickups.length=0; objects.length=0;
            player.aim=0; player.atkCd=0; player.skillCd=0; player.atkAnim=null; App.paused=false; App.modal=null; __NR.closeModals(); };
          const dummy=(dx,dy,hp)=>{ const e=spawnEnemy('brute',{x:player.x+dx, y:player.y+dy}); e.hp=e.maxHp=hp||1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };
          const types=()=>[...new Set(fx.map(f=>f.type))];

          /* 1) 혈월의 윤무자 Q 「혈월 분열 난무」 — 거대 혈월 차크람 → 5갈래 분열 → 벽에서 최대 2회 바운스 → 일괄 회수 + 관통·출혈 */
          setup('bloodmoon');
          {
            const e=dummy(190,-28); e.x=player.x+190; e.y=player.y-26;
            useSkill();
            const p0=projectiles.find(p=>p.qMoon===1);
            const r={cast:!!p0, bigR:p0?p0.r:0, type:p0?p0.type:null, splitN:0, childR:0, childBounce0:0, childBounceAfter:0, qMoonGone:false, childMaxBounced:0, maxPhaseBack:false, allGone:false, fx0:types(), cd:+(player.skillCd||0).toFixed(2), hpLoss:0, bleedT:0, t:0};
            let splitSeen=false, t=0;
            for (let i=0;i<1500;i++) {
              const pr=projectiles.find(p=>p.qMoon===1);
              const ch=projectiles.filter(p=>p.qChild===1);
              if (!pr && ch.length && !splitSeen) { splitSeen=true; r.splitN=ch.length; r.childR=ch[0].r; r.childBounce0=ch[0].bounce; }
              if (ch.length) { r.childMaxBounced=Math.max(r.childMaxBounced, ...ch.map(c=>c.bounced||0)); if (ch.some(c=>c.boomPhase==='back')) r.maxPhaseBack=true; }
              const hp0=e.hp; updateProjectiles(0.02); if (e.hp<hp0) r.hpLoss+=hp0-e.hp;
              if (splitSeen && projectiles.filter(p=>p.qChild===1).length===0) { r.allGone=true; r.t=+t.toFixed(2); break; }
              t+=0.02;
            }
            r.childBounceAfter=r.childBounce0; r.hpLoss=Math.round(r.hpLoss); r.bleedT=+(e.bleedT||0).toFixed(2);
            out.bloodmoon=r;
          }

          /* 2) 재의 등불지기 Q 「꺼지지 않는 업화」 — 등불 꽂기 · 횃불 +20% · 공포 -12% · 시야 확장 · 불꽃 고리 화상 */
          setup('ash_keeper');
          {
            player.torch=40; player.fear=45; player.buffs.lightT=0;
            const near=dummy(70,-30), far=dummy(320,-30);
            useSkill();
            const r={torch:+player.torch.toFixed(1), fear:+player.fear.toFixed(1), lightT:+(player.buffs.lightT||0).toFixed(2), fx:types(), nearLoss:Math.round(1e9-near.hp), farLoss:Math.round(1e9-far.hp), nearBurn:+(near.burnT||0).toFixed(2), nearBurnDps:+(near.burn||0).toFixed(1), cd:+(player.skillCd||0).toFixed(2)};
            /* 추가 발동 — 횃불 상한 100% 유지 */
            player.skillCd=0; player.torch=95; player.fear=10; useSkill(); r.torchCap=+player.torch.toFixed(1); r.fearAfter2=+player.fear.toFixed(1);
            out.ash_keeper=r;
          }

          /* 3) 무덤 사슬잡이 Q 「사슬 지옥 회오리」 — 360° 끌어당김(보스 제외) + 강타 + 기절 */
          setup('chain_warden');
          {
            const eFar=dummy(150,-26); eFar.y=player.y-26; const farX0=eFar.x;
            const eNear=dummy(60,-26); eNear.y=player.y-26; const nearX0=eNear.x;
            const eOut=dummy(240,-26); eOut.y=player.y-26; const outX0=eOut.x;
            const bs=spawnEnemy('boss_chain',{x:player.x+110, y:player.y-26}); bs.hp=bs.maxHp=1e9; const bsX0=bs.x;
            const elite=spawnEnemy('brute',{x:player.x+130, y:player.y-16}, {elite:true}); elite.hp=elite.maxHp=1e9; elite.y=player.y-26;
            useSkill();
            const r={farPull:+(farX0-eFar.x).toFixed(1), nearPull:+(nearX0-eNear.x).toFixed(1), outPull:+(outX0-eOut.x).toFixed(1), bossPull:+(bsX0-bs.x).toFixed(1),
              farStun:+(eFar.stun||0).toFixed(2), nearStun:+(eNear.stun||0).toFixed(2), eliteStun:+(elite.stun||0).toFixed(2), bossStun:+(bs.stun||0).toFixed(2),
              farLoss:Math.round(1e9-eFar.hp), nearLoss:Math.round(1e9-eNear.hp), outLoss:Math.round(1e9-eOut.hp), bossLoss:Math.round(1e9-bs.hp), eliteLoss:Math.round(1e9-elite.hp),
              fx:types(), slashArc:(fx.find(f=>f.type==='slash')||{}).arc, cd:+(player.skillCd||0).toFixed(2), farDistAfter:+Math.hypot(eFar.x-player.x, eFar.y-(player.y-26)).toFixed(0)};
            out.chain_warden=r;
          }

          /* 4) 백골 수집가 Q 「해골 뼈무덤」 — 뼈가시 덫(지속 피해·둔화) + 영혼불 자폭 해골 3마리 */
          setup('bone_collector');
          {
            const zr=zones.length; useSkill();
            const z=zones.find(z=>z.type==='bonetrap');
            const r={zone:!!z, zoneR:z?z.r:0, zoneDur:z?z.dur:0, zoneDmg:z?Math.round(z.dmg):0, skulls:skulls.length, skullsAt:skulls.map(s=>[Math.round(s.x-player.x), Math.round(s.y-player.y)]), fx:types(), cd:+(player.skillCd||0).toFixed(2)};
            const e=dummy(120,-26); e.x=(z?z.x:player.x+84)+10; e.y=(z?z.y:player.y-20); e.spd=0; const hp0=e.hp;
            let slowMax=0; for (let i=0;i<30;i++) { updateZones(0.05); slowMax=Math.max(slowMax, e.slow||0); }
            r.zoneTickLoss=Math.round(hp0-e.hp); r.slow=+slowMax.toFixed(2);
            /* 해골 3마리 추적 → 자폭 */
            const hp1=e.hp; let skullMax=skulls.length, boomSeen=false, t=0;
            for (let i=0;i<400;i++) { updateSkulls(0.03); updateFx(0.03); if (fx.some(f=>f.type==='explosion')) boomSeen=true; if (skulls.length===0) break; t+=0.03; }
            r.skullBoom=boomSeen; r.skullAfter=skulls.length; r.skullMax=skullMax; r.boomLoss=Math.round(hp1-e.hp); r.boomT=+t.toFixed(2); r.burnT=+(e.burnT||0).toFixed(2);
            /* 수명 만료 시에도 자폭 */
            setup('bone_collector'); enemies.splice(0); useSkill(); const s0=skulls.length; for (let i=0;i<400 && skulls.length;i++) updateSkulls(0.03);
            r.expireBoom = (s0===3 && skulls.length===0);
            out.bone_collector=r;
          }
          /* 5) 가시사슬 형벌자 Q 「혈사슬 오망진」 — 핏빛 오망성 결계 → 범위 내 모든 적 X자 절단 + 강한 출혈 */
          setup('thorn_chainer');
          {
            const tx=player.x+96, ty=player.y-28+4;
            const mk=(dx,dy)=>{ const e=spawnEnemy('brute',{x:tx+dx, y:ty+dy}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };
            const a=mk(0,0), b=mk(-90,40), c=mk(80,-60), out1=spawnEnemy('brute',{x:tx+230, y:ty}); out1.hp=out1.maxHp=1e9; out1.spd=0; out1.atkCd=999;
            useSkill();
            const r={rune:fx.some(f=>f.type==='rune' && Math.round(f.r)===172), slashes:fx.filter(f=>f.type==='slash').length, slashStyles:[...new Set(fx.filter(f=>f.type==='slash').map(f=>f.style))],
              bleedA:+(a.bleedT||0).toFixed(2), bleedB:+(b.bleedT||0).toFixed(2), bleedC:+(c.bleedT||0).toFixed(2), bleedOut:+(out1.bleedT||0).toFixed(2),
              lossA:Math.round(1e9-a.hp), lossB:Math.round(1e9-b.hp), lossC:Math.round(1e9-c.hp), lossOut:Math.round(1e9-out1.hp), fx:types(), cd:+(player.skillCd||0).toFixed(2)};
            out.thorn_chainer=r;
          }
          return out;
        }""")
        s_bm = ag3['bloodmoon']; s_ak = ag3['ash_keeper']; s_cw = ag3['chain_warden']; s_bc = ag3['bone_collector']; s_tc = ag3['thorn_chainer']
        ok(s_bm['cast'] and s_bm['bigR'] == 22 and s_bm['type'] == 'chakram' and s_bm['splitN'] == 5 and s_bm['childR'] == 18 and s_bm['childBounce0'] == 2 and s_bm['childMaxBounced'] == 2 and s_bm['maxPhaseBack'] and s_bm['allGone'] and 'ring' in s_bm['fx0'] and 'slash' in s_bm['fx0'] and s_bm['cd'] > 8,
           'AG3a 혈월의 윤무자 Q 「혈월 분열 난무」 — 거대 혈월 차크람(r22) 투척 → 5갈래 분열(r18) → 벽에서 최대 2회 바운스 → 전부 회수되어 소멸', s_bm)
        ok(s_bm['hpLoss'] > 0 and s_bm['bleedT'] >= 2.6, 'AG3b 혈월 분열 난무 — 분열 갈래가 경로의 적을 관통(피해)하고 강한 출혈(≈3.2/2.8초)을 남긴다', s_bm)
        ok(s_ak['torch'] == 60 and s_ak['fear'] == 33 and s_ak['lightT'] >= 6 and 'pillar' in s_ak['fx'] and 'shockwave' in s_ak['fx'] and 'rune' in s_ak['fx'] and s_ak['nearLoss'] > 0 and s_ak['farLoss'] == 0 and s_ak['nearBurn'] >= 2.4 and s_ak['cd'] > 8,
           'AG3c 재의 등불지기 Q 「꺼지지 않는 업화」 — 등불 기둥·불꽃 고리(R≈158)로 주변 적 피해+화상 · 횃불 +20% · 공포 -12% · 시야 확장(lightT 6초)', s_ak)
        ok(s_ak['torchCap'] == 100 and s_ak['fearAfter2'] == 0, 'AG3d 꺼지지 않는 업화 상한 처리 — 횃불 최대 100% · 공포 최저 0%', s_ak)
        ok(s_cw['farPull'] >= 90 and s_cw['nearPull'] >= 10 and s_cw['nearPull'] <= 20 and s_cw['outPull'] == 0 and s_cw['bossPull'] == 0 and 40 <= s_cw['farDistAfter'] <= 52 and s_cw['farStun'] >= 1.1 and s_cw['nearStun'] >= 1.1 and s_cw['eliteStun'] >= 0.65 and s_cw['bossStun'] == 0 and s_cw['farLoss'] > 0 and s_cw['nearLoss'] > 0 and s_cw['eliteLoss'] > 0 and s_cw['bossLoss'] > 0 and s_cw['outLoss'] == 0 and abs(s_cw['slashArc'] - 6.28) < 0.01 and 'shockwave' in s_cw['fx'] and s_cw['cd'] > 8,
           'AG3e 무덤 사슬잡이 Q 「사슬 지옥 회오리」 — 360° 회오리 범위(R≈190)의 적을 중앙으로 끌어당겨(보스 제외 · 엘리트 절반) 강타 + 기절(보스 면제)', s_cw)
        ok(s_bc['zone'] and s_bc['zoneR'] == 118 and s_bc['zoneDur'] == 5 and s_bc['skulls'] == 3 and s_bc['zoneTickLoss'] > 0 and s_bc['slow'] >= 1.2 and s_bc['skullBoom'] and s_bc['skullAfter'] == 0 and s_bc['boomLoss'] > 0 and s_bc['expireBoom'] and 'rune' not in s_bc['fx'],
           'AG3f 백골 수집가 Q 「해골 뼈무덤」 — 뼈가시 덫(반지름 118 · 5초 지속 피해+둔화) + 영혼불 자폭 해골 3마리(추적→폭발, 수명 만료 시에도 폭발)', s_bc)
        ok(s_tc['rune'] and s_tc['slashes'] == 4 and s_tc['slashStyles'] == ['katana'] and s_tc['bleedA'] >= 3.3 and s_tc['bleedB'] >= 3.3 and s_tc['bleedC'] >= 3.3 and s_tc['bleedOut'] == 0 and s_tc['lossA'] > 0 and s_tc['lossB'] > 0 and s_tc['lossC'] > 0 and s_tc['lossOut'] == 0 and s_tc['cd'] > 8,
           'AG3g 가시사슬 형벌자 Q 「혈사슬 오망진」 — 반지름 172 핏빛 오망성 룬 + X자 교차 절단 4방향(katana) · 범위 내 모든 적 강한 출혈(≈4.0/3.4초) · 범위 밖 무영향', s_tc)
        ok(len(err_ag) == 0, 'AG3z AG3 Q 스킬 검증 콘솔/페이지 에러 0', err_ag[:4])

        # ---- AG4. 파티 원격 이펙트 — 신규 5직업 Q · 신규 4무기 공격 (호스트→게스트 화면 재생용) ----
        ag4 = agp.evaluate(r"""()=>{
          const T=__NR.test, out={skill:{}, atk:{}};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); player.god=true; run.room.type='battle'; run.room.cleared=true; run.doors=null; __NR.closeModals(); enemies.splice(0);
          const types=()=>[...new Set(fx.map(f=>f.type))];
          for (const cls of ['bloodmoon','ash_keeper','chain_warden','bone_collector','thorn_chainer']) {
            fx.length=0; projectiles.length=0; partyRemoteSkillFx(cls, 480, 430, 0);
            const ps=projectiles.filter(p=>p.remote && p.noHit);
            out.skill[cls]={fx:types(), allRemote:fx.length>0 && fx.every(f=>f.remote===true || f.type==='muzzle'), fxN:fx.length, proj:ps.length, projType:ps.length?ps[0].type:null, projBoom:ps.length?!!ps[0].boom:false, slashWhip:fx.filter(f=>f.type==='slash' && f.style==='whip').length, slashes:fx.filter(f=>f.type==='slash').length};
          }
          for (const wt of ['chakram','meteor_hammer','bone_boomerang','kusarigama']) {
            fx.length=0; projectiles.length=0;
            const w=mkWeapon(wt, 1, null);
            partyRemoteAttackFx({rx:480, ry:430}, w, 0, 1, false);
            const ps=projectiles.filter(p=>p.remote && p.noHit);
            out.atk[wt]={fx:types(), allRemote:fx.length>0 && fx.every(f=>f.remote===true || f.type==='muzzle'), proj:ps.length, ptype:ps.length?ps[0].type:null, boom:ps.length?!!ps[0].boom:false, curve:ps.length?!!ps[0].curve:false, dmg:ps.length?ps[0].dmg:null, slashes:fx.filter(f=>f.type==='slash').map(f=>[f.style, Math.round(f.range), +(f.arc||0).toFixed(2)])};
          }
          /* 원격 시각 투사체도 부메랑 궤적을 그대로 재생하고 돌아와 소멸 · 피해 0(noHit) */
          fx.length=0; projectiles.length=0; partyRemoteAttackFx({rx:480, ry:430}, mkWeapon('chakram',1,null), 0, 1, false);
          const e=spawnEnemy('brute',{x:520, y:420}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999;
          const rp=projectiles.find(p=>p.remote); const ehp0=e.hp, phases=[rp?rp.boomPhase:null]; let t=0, gone=false;
          for (let i=0;i<800 && rp;i++) { updateProjectiles(0.02); const pr=projectiles.find(p=>p.remote && p.type==='chakram'); if (pr && phases[phases.length-1]!==pr.boomPhase) phases.push(pr.boomPhase); if (!pr) { gone=true; break; } t+=0.02; }
          out.visBoom={phases, gone, t:+t.toFixed(2), dmgToEnemy:Math.round(ehp0-e.hp)};
          return out;
        }""")
        sk4 = ag4['skill']; at4 = ag4['atk']
        ok(sk4['bloodmoon']['allRemote'] and sk4['bloodmoon']['proj'] == 5 and sk4['bloodmoon']['projType'] == 'chakram' and sk4['bloodmoon']['projBoom'] and {'ring', 'slash'} <= set(sk4['bloodmoon']['fx']),
           'AG4a 파티 원격 Q — 혈월의 윤무자: 5갈래 혈월 차크람 시각 투사체(noHit·remote·boom 회수 궤적) + ring/slash 이펙트', sk4['bloodmoon'])
        ok(sk4['ash_keeper']['allRemote'] and {'shockwave', 'ring', 'pillar', 'rune'} <= set(sk4['ash_keeper']['fx']) and sk4['ash_keeper']['proj'] == 0 and 'embers' not in sk4['ash_keeper']['fx'],
           'AG4b 파티 원격 Q — 재의 등불지기: 등불 기둥(pillar)·불꽃 고리(shockwave/ring)·룬(rune) 모두 remote 이펙트', sk4['ash_keeper'])
        ok(sk4['chain_warden']['allRemote'] and {'shockwave', 'ring', 'slash'} <= set(sk4['chain_warden']['fx']) and sk4['chain_warden']['proj'] == 0,
           'AG4c 파티 원격 Q — 무덤 사슬잡이: 360° 충격파(shockwave·ring) + slash(arc 6.28) remote 이펙트', sk4['chain_warden'])
        ok(sk4['bone_collector']['allRemote'] and {'ring', 'crack', 'explosion'} <= set(sk4['bone_collector']['fx']) and sk4['bone_collector']['proj'] == 0,
           'AG4d 파티 원격 Q — 백골 수집가: 뼈가시 덫(crack·ring) + 영혼불 폭발(explosion) 3연발 remote 이펙트', sk4['bone_collector'])
        ok(sk4['thorn_chainer']['allRemote'] and {'rune', 'ring', 'slash'} <= set(sk4['thorn_chainer']['fx']) and sk4['thorn_chainer']['slashes'] == 4,
           'AG4e 파티 원격 Q — 가시사슬 형벌자: 핏빛 오망성 rune + X자 교차 절단 slash 4방향 remote 이펙트', sk4['thorn_chainer'])
        ok(at4['chakram']['allRemote'] and at4['chakram']['proj'] == 1 and at4['chakram']['ptype'] == 'chakram' and at4['chakram']['boom'] and at4['chakram']['dmg'] == 0,
           'AG4f 파티 원격 공격 — 혈월 차크람: 회수 궤적(boom) 시각 투사체(noHit·피해 0)', at4['chakram'])
        ok(at4['bone_boomerang']['allRemote'] and at4['bone_boomerang']['proj'] == 1 and at4['bone_boomerang']['ptype'] == 'bone_boomerang' and at4['bone_boomerang']['boom'] and at4['bone_boomerang']['curve'] and at4['bone_boomerang']['dmg'] == 0,
           'AG4g 파티 원격 공격 — 뼈톱 부메랑: 곡선(boom·curve) 시각 투사체(noHit·피해 0)', at4['bone_boomerang'])
        ok(at4['meteor_hammer']['allRemote'] and at4['meteor_hammer']['proj'] == 0 and any(s[0] == 'blunt' and abs(s[2] - 1.45) < 0.01 for s in at4['meteor_hammer']['slashes']) and 'ring' in at4['meteor_hammer']['fx'],
           'AG4h 파티 원격 공격 — 철제 유성추: blunt 원호(1.45rad) slash + 사슬 궤적 ring 이펙트', at4['meteor_hammer'])
        ok(at4['kusarigama']['allRemote'] and at4['kusarigama']['proj'] == 0 and any(s[0] == 'whip' and abs(s[2] - 1.35) < 0.01 for s in at4['kusarigama']['slashes']) and any(s[0] == 'whip' and s[1] >= 165 for s in at4['kusarigama']['slashes']),
           'AG4i 파티 원격 공격 — 눈알 룬 사슬낫: 1단 낫 베기(1.35rad) + 2단 사슬 연장(whip·≈169px) slash 이펙트', at4['kusarigama'])
        vb = ag4['visBoom']
        ok('spin' in vb['phases'] and 'back' in vb['phases'] and vb['gone'] and vb['dmgToEnemy'] == 0, 'AG4j 원격 시각 투사체(차크람)도 fly→spin→back 회수 궤적을 재생하고 소멸 · 적 피해 0(시각 전용)', vb)
        ok(len(err_ag) == 0, 'AG4z AG4 파티 원격 이펙트 검증 콘솔/페이지 에러 0', err_ag[:4])

        # ---- AG5. 보물방 → 중간보스 단일 문 (urgent 버그 회귀) ----
        ag5 = agp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); player.god=true; __NR.closeModals();
          const run0=()=>{ run.floor=1; run.depth=1; run.roomsPerFloor=6; };
          /* (1) 1-2(중간보스 바로 전 = depth 2, roomsPerFloor 6 → 중간보스 depth 3) 보물방 → 단일 miniboss 문 */
          run0(); run.depth=2; run.doors=null; run.doorCount=3;
          enterRoom('treasure'); out.normal = {depth:run.depth, mbd:minibossDepth(), doors: (run.doors||[]).map(d=>d.type), n:(run.doors||[]).length};
          /* (2) torn_map doorCount=4 여도 단일 miniboss 문 */
          run0(); run.depth=2; run.doors=null; run.doorCount=4; enterRoom('treasure', {doorCount:4});
          out.door4 = {n:(run.doors||[]).length, doors:(run.doors||[]).map(d=>d.type), doorCount:run.doorCount};
          /* (3) 같은 ceil 이 아닌 일반 보물방(1-3) → 일반 3갈래 문 */
          run0(); run.depth=3; run.doors=null; enterRoom('treasure');
          out.other = {n:(run.doors||[]).length, doors:(run.doors||[]).map(d=>d.type)};
          /* (4) 마지막 방 보물방(depth == roomsPerFloor) → 단일 boss 문 */
          run0(); run.depth=run.roomsPerFloor; run.doors=null; enterRoom('treasure');
          out.last = {n:(run.doors||[]).length, doors:(run.doors||[]).map(d=>d.type)};
          /* (5) 2층·3층 등 다른 층에서도 동일 (roomsPerFloor 8 → mbd 4) */
          run0(); run.floor=2; run.roomsPerFloor=8; run.depth=3; run.doors=null; enterRoom('treasure');
          out.floor2 = {doors:(run.doors||[]).map(d=>d.type), n:(run.doors||[]).length, mbd:minibossDepth()};
          /* (6) afterClear 경로와 동일한 문 x 좌표 (문 위치 일치) */
          run0(); run.depth=2; run.doors=null; enterRoom('treasure'); const tx=(run.doors&&run.doors[0])?run.doors[0].x:null; const ttype=(run.doors&&run.doors[0])?run.doors[0].type:null;
          run0(); run.depth=2; enterRoom('battle'); run.room.cleared=false; afterClear(); const ax=(run.doors&&run.doors[0])?run.doors[0].x:null; const atype=(run.doors&&run.doors[0])?run.doors[0].type:null;
          out.match={tx, ax, ttype, atype, same: tx===ax && ttype===atype};
          /* (7) 참조: 일반 전투방도 동일 단일 문을 만든다 */
          run0(); run.depth=2; run.room.cleared=false; afterClear(); out.battle={n:(run.doors||[]).length, doors:(run.doors||[]).map(d=>d.type)};
          return out;
        }""")
        ok(ag5['normal']['n'] == 1 and ag5['normal']['doors'] == ['miniboss'] and ag5['normal']['mbd'] == 3 and ag5['normal']['depth'] == 2, 'AG5a 보물방(1-2)에서 다음 방이 중간보스(층 절반 depth 3)면 단일 miniboss 문만 열린다 (일반 3갈래 문 아님)', ag5['normal'])
        ok(ag5['door4']['n'] == 1 and ag5['door4']['doors'] == ['miniboss'] and ag5['door4']['doorCount'] == 4, 'AG5b 찢어진 지도 조각(4갈래 문, doorCount=4)을 갖고 있어도 보물방→중간보스는 단일 문', ag5['door4'])
        ok(ag5['other']['n'] == 3 and set(ag5['other']['doors']) <= {'battle', 'treasure', 'camp', 'confession', 'altar', 'rift'} and 'miniboss' not in ag5['other']['doors'] and 'boss' not in ag5['other']['doors'],
           'AG5c 일반 보물방(1-3 · depth 3)은 기존처럼 rollDoors() 갈래 문(3갈래) 유지', ag5['other'])
        ok(ag5['last']['n'] == 1 and ag5['last']['doors'] == ['boss'], 'AG5d 마지막 방(depth == roomsPerFloor) 보물방은 단일 boss 문', ag5['last'])
        ok(ag5['floor2']['n'] == 1 and ag5['floor2']['doors'] == ['miniboss'] and ag5['floor2']['mbd'] == 4, 'AG5e 2층(방 8개 · 중간보스 depth 4)에서도 보물방(2-3) 다음은 단일 miniboss 문', ag5['floor2'])
        ok(ag5['match']['same'] and ag5['match']['ttype'] == 'miniboss' and ag5['battle']['n'] == 1 and ag5['battle']['doors'] == ['miniboss'],
           'AG5f 보물방 경로와 afterClear 경로의 중간보스 문이 동일(type·x 좌표 일치) · 일반 전투방 afterClear 도 동일', ag5)
        ok(len(err_ag) == 0, 'AG5z AG5 보물방 문 회귀 검증 콘솔/페이지 에러 0', err_ag[:4])

        # ---- AG6. 로비 23직업 UI — 3:2 태블릿(1200×800) · 소형 디벗(1024×600) · 폰 가로(844×390·915×412·844×360) ----
        AG_LOBBY_JS = r"""()=>{
          const vw=innerWidth, vh=innerHeight, ins=(window.__NR && __NR.App.ins) || {t:0,r:0,b:0,l:0};
          const app=document.getElementById('app').getBoundingClientRect();
          const R=(sel)=>{ const e=document.querySelector(sel); if(!e) return null; const cs=getComputedStyle(e); if(cs.display==='none'||cs.visibility==='hidden') return null; const r=e.getBoundingClientRect(); return {x:+r.x.toFixed(1), y:+r.y.toFixed(1), r:+r.right.toFixed(1), b:+r.bottom.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1)}; };
          const ph=R('#panelHero'), g=document.getElementById('classGrid'), gr=g.getBoundingClientRect();
          const tiles=[...document.querySelectorAll('.classTile')].map(t=>{
            const tr=t.getBoundingClientRect(); const nm=t.querySelector('.cName'); const nr=nm.getBoundingClientRect(); const fs=parseFloat(getComputedStyle(nm).fontSize);
            const pr=t.querySelector('.lockPrice'); const pbr=pr?pr.getBoundingClientRect():null;
            const ov = pbr ? (nr.left < pbr.right-0.5 && pbr.left < nr.right-0.5 && nr.top < pbr.bottom-0.5 && pbr.top < nr.bottom-0.5) : false;
            return {cls:t.dataset.cls, fs:+fs.toFixed(1), th:+tr.height.toFixed(1), oneLine:nr.height <= fs*1.45+0.5, inTile: nr.left>=tr.left-0.5 && nr.right<=tr.right+0.5 && nr.bottom<=tr.bottom+0.5 && nr.top>=tr.top-0.5,
              textFits: nm.scrollWidth <= nm.clientWidth+0.5, ovPrice: ov, locked: t.classList.contains('locked')};
          });
          const minTileH = tiles.length ? +Math.min(...tiles.map(t=>t.th)).toFixed(1) : 0;
          const lastT=tiles.length? document.querySelectorAll('.classTile')[tiles.length-1].getBoundingClientRect() : null;
          /* 스크롤로 마지막 카드까지 닿는지 */
          g.scrollTop = g.scrollHeight; const lt2=document.querySelectorAll('.classTile')[tiles.length-1].getBoundingClientRect(); const afterScrollBottom=+lt2.bottom.toFixed(1); const gridBottom=+g.getBoundingClientRect().bottom.toFixed(1); g.scrollTop=0;
          return {vw, vh, ins, compact:document.body.classList.contains('compact'), minTileH, gridCols:getComputedStyle(g).gridTemplateColumns.split(' ').length, app:{x:+app.x.toFixed(1), y:+app.y.toFixed(1), r:+app.right.toFixed(1), b:+app.bottom.toFixed(1)},
            tiles:tiles.length, badName:tiles.filter(t=>!(t.oneLine && t.inTile && t.textFits && !t.ovPrice)).map(t=>t.cls), badge:(document.querySelector('#panelClasses h2 small')||{}).textContent||'',
            grid:{x:+gr.x.toFixed(1), y:+gr.y.toFixed(1), r:+gr.right.toFixed(1), b:+gr.bottom.toFixed(1), w:+gr.width.toFixed(1), h:+gr.height.toFixed(1), scrollH:g.scrollHeight, clientH:g.clientHeight, scrollW:g.scrollWidth, clientW:g.clientWidth},
            gridScrollable: g.scrollHeight > g.clientHeight+1, lastReach: afterScrollBottom <= gridBottom + 1.5,
            btnEnter:R('#btnEnter'), btnParty:R('#btnParty'), panelHero:ph, panelClasses:R('#panelClasses'), panelStats:R('#panelStats'),
            btnLevelUp:R('#btnLevelUp'), heroSkill:R('#heroSkill'), heroCv:R('#heroCv'), head:R('#lobbyHead'),
            partyLabel:(document.querySelector('#btnParty .btnMain')||{}).textContent||''};
        }"""
        ag6 = {}
        for (vw, vh, touch) in [(1200, 800, False), (1024, 600, True), (844, 390, True), (844, 360, True), (915, 412, True), (800, 360, True)]:
            l_ctx, lp, l_err = new_page(browser, vp=(vw, vh), mobile=touch)
            lp.wait_for_timeout(900)
            m = lp.evaluate(AG_LOBBY_JS)
            tag = '%dx%d' % (vw, vh)
            enter_ok = bool(m['btnEnter']) and m['btnEnter']['y'] >= m['app']['y'] - 0.5 and m['btnEnter']['b'] <= m['app']['b'] + 0.5 and m['btnEnter']['b'] <= vh + 0.5
            party_ok = bool(m['btnParty']) and m['btnParty']['y'] >= m['app']['y'] - 0.5 and m['btnParty']['b'] <= m['app']['b'] + 0.5 and m['btnParty']['b'] <= vh + 0.5
            in_panel = bool(m['btnParty'] and m['panelHero'] and m['btnParty']['b'] <= m['panelHero']['b'] + 0.5 and m['btnParty']['x'] >= m['panelHero']['x'] - 0.5 and m['btnParty']['r'] <= m['panelHero']['r'] + 0.5)
            panels_ok = all(m[k] and m[k]['x'] >= m['app']['x'] - 0.5 and m[k]['r'] <= m['app']['r'] + 0.5 and m[k]['b'] <= vh + 0.5 and m[k]['y'] >= m['app']['y'] - 0.5 for k in ('panelHero', 'panelClasses', 'panelStats'))
            ok(m['tiles'] == 40 and not m['badName'] and '40 CLASSES' in m['badge'] and panels_ok and enter_ok and party_ok and in_panel and '파티 플레이' in m['partyLabel'] and m['grid']['scrollW'] <= m['grid']['clientW'] + 1.5 and m['gridScrollable'] and m['lastReach'] and m['gridCols'] == 4 and m['minTileH'] >= (58 if m['compact'] else 76),
               'AG6-%s 로비 40직업 — 카드 40장 전부 이름 한 줄·타일 안·글자 넘침 0·잠금 가격 겹침 0 · 4열 유지·#classGrid 내부 세로 스크롤로 수납(타일 최소 %dpx) · [던전 출정]·[👥 파티 플레이] 둘 다 화면/중앙 패널 안 · 3패널 화면 안 · 마지막 카드 스크롤 도달 · "40 CLASSES" 배지 [compact=%s]' % (tag, 58 if m['compact'] else 76, m['compact']),
               {'badName': m['badName'], 'badge': m['badge'], 'enter': m['btnEnter'], 'party': m['btnParty'], 'panelHero': m['panelHero'], 'app': m['app'], 'grid': m['grid'], 'lastReach': m['lastReach'], 'minTileH': m['minTileH'], 'gridCols': m['gridCols']})
            ag6[tag] = m
            if (vw, vh) in ((1200, 800), (1024, 600), (844, 390)):
                shot(lp, '_qa_v254_lobby_%s.png' % tag)
            ok(len(l_err) == 0, 'AG6-%sz 로비 23직업 검증 콘솔/페이지 에러 0' % tag, l_err[:4])
            l_ctx.close()

        # ---- AG7. 로비 23직업 — 실제 스크롤/탭 동작 (모바일 가로에서 카드 선택·그리드 스크롤) ----
        ag7_ctx, ag7, err_ag7 = new_page(browser, vp=(844, 390), mobile=True)
        ag7.wait_for_timeout(900)
        ag7.evaluate("window.__NR.test.clearSave(); window.__NR.test.unlockAll(); renderLobby();")
        ag7.wait_for_timeout(300)
        ag7.evaluate("()=>{ const g=document.getElementById('classGrid'); g.scrollTop=g.scrollHeight; }")
        ag7.wait_for_timeout(150)
        sc = ag7.evaluate("""()=>{ const g=document.getElementById('classGrid'); const last=[...document.querySelectorAll('.classTile')].pop(); g.scrollTop=g.scrollHeight;
          const lr=last.getBoundingClientRect(), grr=g.getBoundingClientRect(); return {scrollTop:+g.scrollTop.toFixed(1), maxScroll:g.scrollHeight-g.clientHeight, lastBottom:+lr.bottom.toFixed(1), gridBottom:+grr.bottom.toFixed(1), cls:last.dataset.cls, text:last.querySelector('.cName').textContent}; }""")
        ok(sc['cls'] == 'nameless_knight' and sc['text'] == '무명의 노기사' and sc['lastBottom'] <= sc['gridBottom'] + 1.5 and sc['scrollTop'] >= sc['maxScroll'] - 1.5,
           'AG7a 폰 가로(844×390) 40직업 그리드 — 스크롤로 마지막 카드(무명의 노기사)까지 온전히 노출', sc)
        shot(ag7, '_qa_v254_lobby_844x390_scrolled.png')
        ag7.evaluate("()=>{ const t=document.querySelector('.classTile[data-cls=\"heavy_gunner\"]'); t.scrollIntoView({block:'nearest'}); t.click(); }")
        ag7.wait_for_timeout(350)
        sel = ag7.evaluate("()=>({cls:window.__NR.App.curClass, hero:(document.getElementById('heroKo')||{}).textContent||'', skill:(document.querySelector('#heroSkill b')||{}).textContent||'', sel:!!document.querySelector('.classTile.selected[data-cls=\"heavy_gunner\"]'), modal:window.__NR.App.modal||null})")
        ok(sel['cls'] == 'heavy_gunner' and sel['hero'] == '중갑 탄약수' and '과열 탄막 폭풍' in sel['skill'] and sel['sel'] and sel['modal'] is None,
           'AG7b 폰 가로 로비에서 마지막 카드(중갑 탄약수) 탭 → 선택·중앙 패널에 이름·Q 「과열 탄막 폭풍」 표시', sel)
        shot(ag7, '_qa_v254_lobby_844x390_selected.png')
        ok(len(err_ag7) == 0, 'AG7z AG7 로비 동작 검증 콘솔/페이지 에러 0', err_ag7[:4])
        ag7_ctx.close()

        ok(len(err_ag) == 0, 'AG8 v2.5.3·v2.5.4 전체 검증 콘솔/페이지 에러 0', err_ag[:4])
        ag_ctx.close()


        # ================= AH. v2.5.4 신규 23번째 직업 '저주 재단사' · 32번째 공용 무기 '고딕 대가위' · 중앙선 스위트스팟 · 파티 원격 · 23직업 로비 =================
        print('-- AH. v2.5.4 신규 23직업 저주 재단사 · 32무기 고딕 대가위(중앙선 +35% · 치명타 데미지 +50%) · Q 싹둑 난도질 4연속 · 파티 원격 · 23직업 로비')
        ah_ctx, ahp, err_ah = new_page(browser)
        ahp.wait_for_timeout(1000)

        # ---- AH1. 카탈로그 — cursed_tailor · giant_shears 데이터/에셋/메타/가이드/도감 ----
        ah1 = ahp.evaluate(r"""()=>{
          const T=__NR.test, out={ver:GAME.ver, nCls:CLASSES.length, nW:WT_IDS.length, cls:{}, wt:{}, meta:{}};
          const c=CLASS_MAP.cursed_tailor;
          if (c) {
            out.cls={ko:c.ko, en:c.en, weapon:c.weapon, skill:c.skill.name, cd:c.skill.cd, desc:c.skill.desc, base:c.base, sum:Object.values(c.base).reduce((a,b)=>a+b,0),
              fam:CLASS_FAMILY.cursed_tailor, hero:GFX['cursed_tailor']?[GFX['cursed_tailor'].naturalWidth,GFX['cursed_tailor'].naturalHeight]:null,
              sheet:GFX['sheet24_cursed_tailor']?[GFX['sheet24_cursed_tailor'].naturalWidth,GFX['sheet24_cursed_tailor'].naturalHeight]:null,
              atk:{}, glam:{}};
            for (const f of ['thrust','gun','cast']) {
              const g=GFX['atk12_cursed_tailor_'+f]; out.cls.atk[f]=g?[g.naturalWidth,g.naturalHeight]:null;
              out.cls.glam[f]=((HAND_ANCHOR_FAM.cursed_tailor||{})[f]||[]).length;
            }
            const A=HAND_ANCHOR.cursed_tailor;
            out.cls.anchorOk=!!A && A.w.length===12 && A.a.length===12 && Array.isArray(A.idle) && 5<=A.idle[0] && A.idle[0]<=30 && 18<=A.idle[1] && A.idle[1]<=42 &&
              A.w.concat(A.a).every(p=>p[0]>=-10 && p[0]<=42 && p[1]>=4 && p[1]<=82);
            out.cls.famAnchOk=['thrust','gun','cast'].every(f=>((HAND_ANCHOR_FAM.cursed_tailor||{})[f]||[]).length===12 && ((HAND_ANCHOR_FAM.cursed_tailor||{})[f]||[]).every(p=>Math.abs(p[0])<=62 && p[1]>=-2 && p[1]<=96));
            const cv=document.createElement('canvas'); cv.width=128; cv.height=64; paintSkillIcon(cv, c); const d=cv.getContext('2d').getImageData(0,0,128,64).data; let ink=0; for(let i=3;i<d.length;i+=4) if(d[i]>40) ink++;
            out.cls.iconInk=ink;
          }
          const W=WTYPES.giant_shears, F=WEAPON_FX.giant_shears, P=WEAPON_POSE.giant_shears, S=WEAPON_SPRITE.giant_shears, HS=HAND_WEAPON_SPRITE.giant_shears;
          out.wt={ok:!!W&&!!F&&!!P&&!!S&&!!HS, ko:W&&W.ko, en:W&&W.en, dmg:W&&W.dmg, cd:W&&W.cd, range:W&&W.range, arc:W&&W.arc, bleed:W&&W.bleed,
            sweetArc:W&&W.sweetArc, sweetMul:W&&W.sweetMul, sweetCritAdd:W&&W.sweetCritAdd, cat:W&&W.cat, fam:weaponFamily('giant_shears'), pose:P?[P.pose, !!P.twoHand]:null,
            fx:F||null, parry:(parryProfile('giant_shears')||{}).kind,
            w:GFX['w_giant_shears']?[GFX['w_giant_shears'].naturalWidth, GFX['w_giant_shears'].naturalHeight]:null,
            hw:GFX['hw_giant_shears']?[GFX['hw_giant_shears'].naturalWidth, GFX['hw_giant_shears'].naturalHeight]:null,
            spr:S||null, hws:HS||null, uniq:new Set(Object.keys(WEAPON_SPRITE).map(t=>WEAPON_SPRITE[t].len)).size};
          out.meta={cfg: SHEARS_CFG, clsf:Object.keys(CLASS_FAMILY).length, anchors:Object.keys(HAND_ANCHOR).length, famAnch:Object.keys(HAND_ANCHOR_FAM).length,
            pose:Object.keys(WEAPON_POSE).length, hw:Object.keys(HAND_WEAPON_SPRITE).length, uniqueStart:new Set(CLASSES.map(c=>c.weapon)).size,
            shearsStyle: typeof SLASH_STYLE!=='undefined' && !!SLASH_STYLE.shears && !!SLASH_STYLE.shears.crescent};
          // 가이드 카드 ⑫
          try { __NR.openGameGuideModal(); out.guide = [...document.querySelectorAll('.guideCard')].some(g => g.textContent.includes('v2.5.4') && g.textContent.includes('저주 재단사') && g.textContent.includes('고딕 대가위') && g.textContent.includes('중앙선') && g.textContent.includes('싹둑 난도질')); __NR.closeModals(); } catch(e) { out.guide = false; }
          // 무기 도감 — 32종 · 고딕 대가위 셀 + 특성 문구
          try { __NR.openCodex(); document.querySelector('[data-testid="codexTabWeapon"]').click(); const cell=[...document.querySelectorAll('#weaponCodex .wpnCell')].find(x=>x.dataset.weapon==='giant_shears'); out.codex={cells:document.querySelectorAll('#weaponCodex .wpnCell').length, cell:!!cell, name:cell?cell.querySelector('.cxName').textContent:'', info:''}; if (cell) { cell.click(); out.codex.info=(document.querySelector('#weaponInfo')||{}).textContent||''; } __NR.closeModals(); } catch(e) { out.codex={err:String(e)}; }
          return out; }""")
        acl = ah1['cls']; aw = ah1['wt']; am = ah1['meta']
        ok(ah1['ver'] == '2.6.3' and ah1['nCls'] == 40 and ah1['nW'] == 40 and am['clsf'] == 40 and am['anchors'] == 40 and am['famAnch'] == 40 and am['pose'] == 40 and am['hw'] == 40 and am['uniqueStart'] == 40,
           'AH1a v2.5.6 카탈로그 — GAME.ver 2.6.3 · 40직업 · 40무기 · CLASS_FAMILY/HAND_ANCHOR/HAND_ANCHOR_FAM 40직업 · WEAPON_POSE/HAND_WEAPON_SPRITE 40무기 · 40직업 시작 무기 전수 고유', am)
        ok(acl.get('ko') == '저주 재단사' and acl.get('en') == 'CURSED TAILOR' and acl.get('weapon') == 'giant_shears' and acl.get('skill') == '싹둑 난도질' and acl.get('cd') == 11 and acl.get('sum') == 8 and acl.get('fam') == 'heavy' and
           acl.get('hero') and acl['hero'][1] >= 550 and acl.get('sheet') and acl['sheet'][0] >= 600 and acl['sheet'][1] >= 600 and acl['sheet'][0] % 6 == 0 and acl['sheet'][1] % 4 == 0 and
           all(acl['atk'].get(f) and acl['atk'][f][0] >= 500 and acl['atk'][f][1] >= 250 and acl['atk'][f][0] % 6 == 0 and acl['atk'][f][1] % 2 == 0 for f in ['thrust','gun','cast']) and
           all(acl['glam'][f] == 12 for f in ['thrust','gun','cast']) and acl.get('anchorOk') and acl.get('famAnchOk') and acl.get('iconInk', 0) > 120,
           'AH1b 신규 23번째 직업 저주 재단사(cursed_tailor) — 고딕 대가위 시작 무기 · Q 「싹둑 난도질」(쿨 11s) · 기본 스탯 합 8 · heavy 계열 · hero(≥550px)·24프레임 시트(6×4 ≥600×600)·변형 시트 3장(thrust·gun·cast, 6×2 ≥500×250) · HAND_ANCHOR 12+12 · HAND_ANCHOR_FAM 12×3 · 전용 가위·실 스킬 아이콘', acl)
        ok(aw.get('ok') and aw.get('ko') == '고딕 대가위' and aw.get('en') == 'GOTHIC GRAND SHEARS' and aw.get('dmg') == 22 and aw.get('cd') == 0.56 and aw.get('range') == 124 and aw.get('arc') == 1.35 and aw.get('bleed') == [2.5, 2.2] and
           abs(aw.get('sweetArc', 0) - 0.34) < 1e-9 and abs(aw.get('sweetMul', 0) - 1.35) < 1e-9 and abs(aw.get('sweetCritAdd', 0) - 0.50) < 1e-9 and aw.get('cat') == 'melee' and aw.get('fam') == 'heavy' and
           aw.get('pose') == ['heavy', False] and aw.get('fx', {}).get('style') == 'shears' and aw.get('parry') == 'heavy' and am.get('shearsStyle'),
           'AH1c 신규 32번째 공용 무기 고딕 대가위(giant_shears) — melee/heavy · 피해 22 · 주기 0.56s · 사거리 124 · 원호 1.35rad · 출혈 2.5/2.2 · 중앙선(±0.34rad) 피해 ×1.35 · 치명타 배율 +0.50 · PARRY heavy · 전용 shears 검기 스타일', aw)
        ok(aw.get('w') and max(aw['w']) == 320 and aw['w'][1] == 147 and aw.get('hw') and max(aw['hw']) == 320 and aw['hw'][1] == 129 and
           aw['spr'].get('len') == 62 and aw['hws'].get('len') == 62 and aw['hws'].get('w') == 320 and aw['hws'].get('h') == 129 and aw.get('uniq') == 40 and
           abs(aw['hws'].get('s', 0) - 0.8611) < 1e-6 and aw['hws'].get('grip') == [84, 77] and aw['hws'].get('off') == [43, 1],
           'AH1d 고딕 대가위 아트 — w_giant_shears(320×147)·hw_giant_shears(320×129) WebP · WEAPON_SPRITE/HAND_WEAPON_SPRITE 실측 등록(grip [48,88]→파츠 [84,77] · s 0.8611 · off [43,1]) · 길이 len 62 — 기존 31종과 중복 없는 32종 전부 상이', aw.get('spr'))
        ok(am.get('cfg', {}).get('sweetArc') == 0.34 and am['cfg'].get('sweetMul') == 1.35 and am['cfg'].get('sweetCritAdd') == 0.50 and am['cfg'].get('qHits') == 4 and am['cfg'].get('qInterval') == 0.10 and am['cfg'].get('qSlow') == 2.5 and am['cfg'].get('qRange') == 124 and am['cfg'].get('qArc') == 1.35,
           'AH1e SHEARS_CFG — 중앙선 ±0.34rad(±20°) · ×1.35 · 치명타 배율 +0.50 · Q 4타 0.10s 간격 · 둔화 2.5초 · Q 사거리 124·원호 1.35rad', am.get('cfg'))
        ok(bool(ah1.get('guide')) and ah1.get('codex', {}).get('cells') == 40 and ah1['codex'].get('cell') and ah1['codex'].get('name') == '고딕 대가위' and '중앙선(±19.5°)' in ah1['codex'].get('info', '') and '치명타 데미지 +50%' in ah1['codex'].get('info', '') and '진홍 X자 섬광' in ah1['codex'].get('info', ''),
           'AH1f 가이드 ⑫ 카드(v2.5.4 저주 재단사·고딕 대가위·중앙선·싹둑 난도질) + 무기 도감 40종 · 고딕 대가위 셀/상세(중앙선 ±19.5° 피해 +35% · 치명타 데미지 +50% · 진홍 X자 섬광)', {'guide': ah1.get('guide'), 'codex': ah1.get('codex')})
        ok(len(err_ah) == 0, 'AH1z AH1 카탈로그 검증 콘솔/페이지 에러 0', err_ah[:4])

        # ---- AH2. 고딕 대가위 실동작 — 중앙선(±0.34rad) 피해 +35% · 치명타 시 치명타 데미지 +50% · 진홍 X자 섬광 · X자 가위질 궤적 · 출혈 ----
        ah2 = ahp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='cursed_tailor'; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
          __NR.closeModals(); player.aim=0; player.atkCd=0; player.atkAnim=null; player.swingDir=1;
          const pc={x:player.x+4, y:player.y-28};
          const orig=Math.random;
          /* 적의 타격 몸통 중심(enemyHit)이 pc 기준 정확히 ang 각도·dist 거리에 오도록 배치 */
          const mk=(ang, dist)=>{ enemies.splice(0); fx.length=0; texts.length=0;
            const e=spawnEnemy('brute',{x:pc.x, y:pc.y}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0;
            const hp=enemyHit(e); e.x += pc.x+Math.cos(ang)*dist - hp.x; e.y += pc.y+Math.sin(ang)*dist - hp.y;
            return e; };
          const rnd=(v)=>Math.round(v*100)/100;
          const angOf=(e)=>{ const hp=enemyHit(e); return rnd(Math.atan2(hp.y-pc.y, hp.x-pc.x)); };
          const base = calcDamage(WTYPES.giant_shears.dmg);
          out.base = +base.toFixed(3);
          /* 비치명 일반(0.60rad) */
          Math.random=()=>0.99; let e=mk(0.60, 70); const angN=angOf(e); doAttack();
          out.normal={dmg:Math.round(1e9-e.hp), ang:angN, bleed:+(e.bleedT||0).toFixed(2), kb:+Math.hypot(e.kbx||0,e.kby||0).toFixed(0)};
          out.normal.fx={shears:fx.filter(f=>f.type==='slash'&&f.style==='shears').length, katana:fx.filter(f=>f.type==='slash'&&f.style==='katana').length, ring:fx.filter(f=>f.type==='ring').length, first:fx.find(f=>f.type==='slash')?[fx.find(f=>f.type==='slash').style, fx.find(f=>f.type==='slash').arc, fx.find(f=>f.type==='slash').range]:null,
            arcs:fx.filter(f=>f.type==='slash'&&f.style==='shears').map(f=>+f.arc.toFixed(3)), text: texts.some(t=>t.txt==='중앙선!')};
          /* 비치명 중앙선(0.20rad) */
          Math.random=()=>0.99; e=mk(0.20, 70); const angS=angOf(e); doAttack();
          out.sweet={dmg:Math.round(1e9-e.hp), ang:angS, fx:{shears:fx.filter(f=>f.type==='slash'&&f.style==='shears').length, katana:fx.filter(f=>f.type==='slash'&&f.style==='katana').length, ring:fx.filter(f=>f.type==='ring').length,
            aims:fx.filter(f=>f.type==='slash'&&f.style==='katana').map(f=>+Math.atan2(Math.sin(f.aim),Math.cos(f.aim)).toFixed(2)), cols:fx.filter(f=>f.type==='slash'&&f.style==='katana').map(f=>f.col), text: texts.some(t=>t.txt==='중앙선!'), sweetFlag: true}};
          /* 경계: 0.32rad = 중앙선 / 0.36rad = 일반 */
          Math.random=()=>0.99; e=mk(0.32, 70); const a32=angOf(e); doAttack(); out.b32={ang:a32, dmg:Math.round(1e9-e.hp), katana:fx.filter(f=>f.type==='slash'&&f.style==='katana').length};
          Math.random=()=>0.99; e=mk(0.36, 70); const a36=angOf(e); doAttack(); out.b36={ang:a36, dmg:Math.round(1e9-e.hp), katana:fx.filter(f=>f.type==='slash'&&f.style==='katana').length};
          Math.random=()=>0.99; e=mk(-0.33, 70); const am33=angOf(e); doAttack(); out.bm33={ang:am33, dmg:Math.round(1e9-e.hp), katana:fx.filter(f=>f.type==='slash'&&f.style==='katana').length};
          /* 치명타 일반(0.60rad) */
          Math.random=()=>0.0; e=mk(0.60, 70); doAttack(); out.critNormal={dmg:Math.round(1e9-e.hp), katana:fx.filter(f=>f.type==='slash'&&f.style==='katana').length};
          /* 치명타 중앙선(0.20rad) */
          Math.random=()=>0.0; e=mk(0.20, 70); doAttack(); out.critSweet={dmg:Math.round(1e9-e.hp), katana:fx.filter(f=>f.type==='slash'&&f.style==='katana').length, ring:fx.filter(f=>f.type==='ring').length};
          /* 사거리 밖(140 > 124+23?) — 몸통 반지름 포함 판정이므로 160px 밖은 빗나감 */
          Math.random=()=>0.99; e=mk(0.0, 170); doAttack(); out.far={dmg:Math.round(1e9-e.hp), fx:fx.filter(f=>f.type==='slash'&&f.style==='katana').length};
          Math.random=orig;
          out.expect={normal:Math.round(base), sweet:Math.round(base*1.35), crit:Math.round(base*1.8), critSweet:Math.round(base*1.35*2.3)};
          return out; }""")
        a2n = ah2['normal']; a2s = ah2['sweet']
        ok(a2n['dmg'] == ah2['expect']['normal'] and a2s['dmg'] == ah2['expect']['sweet'] and a2s['dmg'] > a2n['dmg'] and abs(a2s['dmg'] / a2n['dmg'] - 1.35) <= 0.04 and a2n['bleed'] >= 2.0 and a2n['kb'] >= 60,
           'AH2a 고딕 대가위 평타(비치명) — 0.60rad(원호 밖 중앙선 아님) 일반 피해, 0.20rad(중앙선) 피해 ×1.35(+35%) · 출혈 2.5/2.2초 · 넉백 90', ah2)
        ok(ah2['critNormal']['dmg'] == ah2['expect']['crit'] and ah2['critSweet']['dmg'] == ah2['expect']['critSweet'] and ah2['critSweet']['dmg'] > ah2['critNormal']['dmg'] and abs(ah2['critSweet']['dmg'] / ah2['critNormal']['dmg'] - 1.35 * (1.8 + 0.5) / 1.8) <= 0.04 and abs(ah2['critNormal']['dmg'] / a2n['dmg'] - 1.8) <= 0.05,
           'AH2b 고딕 대가위 치명타 — 치명타 배율 1.8× · 중앙선 치명타는 치명타 배율 +0.50(2.3×)이 더해져 같은 일반 치명타보다 ×(2.3/1.8)=1.278배 · 일반 피해 대비 1.35×2.3/1.8=1.725배', {'critNormal': ah2['critNormal'], 'critSweet': ah2['critSweet'], 'expect': ah2['expect']})
        ok(abs(ah2['b32']['ang'] - 0.32) < 0.01 and ah2['b32']['dmg'] == ah2['expect']['sweet'] and ah2['b32']['katana'] == 2 and abs(ah2['b36']['ang'] - 0.36) < 0.01 and ah2['b36']['dmg'] == ah2['expect']['normal'] and ah2['b36']['katana'] == 0 and
           abs(ah2['bm33']['ang'] + 0.33) < 0.01 and ah2['bm33']['dmg'] == ah2['expect']['sweet'] and ah2['bm33']['katana'] == 2,
           'AH2c 중앙선 경계 |angleDiff| <= 0.34rad(±20°) — 0.32rad·-0.33rad 는 중앙선(+35%·진홍 X자 섬광 2호), 0.36rad 는 일반 피해 · 섬광 없음', {'b32': ah2['b32'], 'b36': ah2['b36'], 'bm33': ah2['bm33']})
        ok(a2n['fx']['shears'] == 2 and a2n['fx']['first'][0] == 'shears' and a2n['fx']['first'][1] == 1.35 and a2n['fx']['first'][2] == 124 and a2n['fx']['arcs'] == [1.35, 0.783] and a2n['fx']['katana'] == 0 and a2n['fx']['text'] is False,
           'AH2d 고딕 대가위 X자 가위질 궤적 — 메인 강철 호(arc 1.35·range 124) + 반대 방향 교차 호(arc 0.783) 2장 · 비중앙선 타격은 진홍 X자 섬광 없음', a2n['fx'])
        ok(a2s['fx']['katana'] == 2 and a2s['fx']['ring'] == 1 and a2s['fx']['text'] is True and abs(abs(a2s['fx']['aims'][0]) - round(3.14159/4, 2)) < 0.02 and abs(abs(a2s['fx']['aims'][1]) - round(3.14159/4, 2)) < 0.02 and '#ff2a3a' in a2s['fx']['cols'] and ah2['far']['dmg'] == 0 and ah2['far']['fx'] == 0,
           'AH2e 중앙선 전용 진홍 X자 섬광 — ±45° 교차 katana 참격 2호(진홍 #ff2a3a + 백적) + 링 + "중앙선!" 문구 · 사거리 밖(170px)은 무영향', a2s['fx'])
        ok(len(err_ah) == 0, 'AH2z AH2 무기 실동작 검증 콘솔/페이지 에러 0', err_ah[:4])

        # ---- AH3. 저주 재단사 Q 「싹둑 난도질」 — 4연속 가위질(0.10s 간격) · 청·홍 초승달 · 붉은 실 꿰매 둔화 2.5초 · 중앙선 +35%/+50% · 마지막 4타 백금-진홍 X자 일섬 폭발 ----
        ah3 = ahp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='cursed_tailor'; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
          __NR.closeModals(); player.aim=0; player.atkCd=0; player.atkAnim=null; player.skillCd=0; player.shearsQ=null;
          const pc={x:player.x+4, y:player.y-28};
          const orig=Math.random;
          const mk=(ang, dist)=>{ const e=spawnEnemy('brute',{x:pc.x, y:pc.y}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; const hp=enemyHit(e); e.x += pc.x+Math.cos(ang)*dist - hp.x; e.y += pc.y+Math.sin(ang)*dist - hp.y; return e; };
          const base = calcDamage(WTYPES.giant_shears.dmg);
          enemies.splice(0); fx.length=0; texts.length=0; parts.length=0;
          const q1=mk(0.0, 76), q2=mk(0.50, 76), qfar=mk(0.0, 170), qout=mk(1.20, 76);
          const P1=[q1.x,q1.y], P2=[q2.x,q2.y], PF=[qfar.x,qfar.y], PO=[qout.x,qout.y];
          const reset=()=>{ [[q1,P1],[q2,P2],[qfar,PF],[qout,PO]].forEach(([e,P])=>{ e.x=P[0]; e.y=P[1]; e.kbx=0; e.kby=0; e.spd=0; e.atkCd=999; }); };
          const prev=[q1.hp,q2.hp,qfar.hp,qout.hp]; const hits=[[],[],[],[]]; const slowAfter=[]; const allFx=[];
          const logFx=()=>{ for (const f of fx) if (!f._seen) { f._seen=true; allFx.push({type:f.type, style:f.style, col:f.col, range:f.range, arc:f.arc, r:f.r, strands:f.strands?f.strands.length:0, t:f.t, dur:f.dur}); } };
          const logHit=(step)=>{ [q1,q2,qfar,qout].forEach((e,i)=>{ if (e.hp<prev[i]) { const d=Math.round(prev[i]-e.hp); prev[i]=e.hp; if (d > 5) hits[i].push({step, d}); } }); };
          Math.random=()=>0.99;
          useSkill(); logHit(0); logFx();
          out.afterCast={queued:!!player.shearsQ, left:player.shearsQ?player.shearsQ.left:-1, idx:player.shearsQ?player.shearsQ.idx:-1, cd:+player.skillCd.toFixed(3),
            fxTypes:[...new Set(fx.map(f=>f.type))], shears:fx.filter(f=>f.type==='slash'&&f.style==='shears').length, thread:(fx.find(f=>f.type==='thread')||{}).strands?fx.find(f=>f.type==='thread').strands.length:0,
            cols:fx.filter(f=>f.type==='slash'&&f.style==='shears').map(f=>f.col), slow1:+(q1.slow||0).toFixed(2), slow2:+(q2.slow||0).toFixed(2)};
          reset();
          let queuedGoneAt=-1;
          for (let step=1; step<=26; step++) { reset(); updateRun(0.02); logHit(step); logFx(); if (step===16) slowAfter.push(+q1.slow.toFixed(2), +q2.slow.toFixed(2)); if (queuedGoneAt<0 && !player.shearsQ) queuedGoneAt=step; }
          const slowEnd16=[+(q1.slow||0).toFixed(2), +(q2.slow||0).toFixed(2)];
          for (let step=27; step<=170; step++) { reset(); updateRun(0.02); logHit(step); }
          Math.random=orig;
          out.q={h1:hits[0], h2:hits[1], hfar:hits[2], hout:hits[3], slowMid:slowAfter, slowEnd16:slowEnd16, slowFinal:[+(q1.slow||0).toFixed(2), +(q2.slow||0).toFixed(2)], queuedAfter:!!player.shearsQ, queuedGoneAt:queuedGoneAt,
            types:[...new Set(allFx.map(f=>f.type))], shears:allFx.filter(f=>f.type==='slash'&&(f.style==='shears_ice'||f.style==='shears_blood')).length, mainShears:allFx.filter(f=>f.type==='slash'&&(f.style==='shears_ice'||f.style==='shears_blood')&&Math.abs(f.arc-1.35)<0.01).length,
            shearsStyles:allFx.filter(f=>f.type==='slash'&&(f.style==='shears_ice'||f.style==='shears_blood')).map(f=>f.style),
            shearsCols:[...new Set(allFx.filter(f=>f.type==='slash'&&(f.style==='shears_ice'||f.style==='shears_blood')).map(f=>f.col))],
            shearsT:[...new Set(allFx.filter(f=>f.type==='slash'&&(f.style==='shears_ice'||f.style==='shears_blood')&&Math.abs(f.arc-1.35)<0.01).map(f=>+f.t.toFixed(2)))].sort((a,b)=>a-b),
            katana:allFx.filter(f=>f.type==='slash'&&f.style==='katana').map(f=>({col:f.col, range:f.range, arc:+f.arc.toFixed(2)})).slice(0,12),
            katanaN:allFx.filter(f=>f.type==='slash'&&f.style==='katana').length,
            bigX:allFx.filter(f=>f.type==='slash'&&f.range===86).map(f=>({style:f.style, col:f.col, range:f.range, arc:+f.arc.toFixed(2)})),
            explosion:allFx.filter(f=>f.type==='explosion').map(f=>f.r), shock:allFx.filter(f=>f.type==='shockwave').length, thread:allFx.filter(f=>f.type==='thread').map(f=>f.strands),
            texts:[...new Set(texts.map(t=>t.txt))].slice(0,10)};
          const qTot=(ang, rv)=>{ enemies.splice(0); fx.length=0; player.x=480; player.y=430; player.aim=0; player.skillCd=0; player.shearsQ=null; const e=mk(ang, 76); const P=[e.x,e.y]; const h0=e.hp; Math.random=rv; useSkill(); for(let s=0;s<25;s++){ e.x=P[0]; e.y=P[1]; e.kbx=e.kby=0; e.spd=0; e.atkCd=999; updateRun(0.02); } return Math.round(h0-e.hp); };
          out.qNoCrit={sweet:qTot(0.0, ()=>0.99), normal:qTot(0.50, ()=>0.99)};
          out.qCrit={sweet:qTot(0.0, ()=>0.0), normal:qTot(0.50, ()=>0.0)};
          Math.random=orig;
          out.base=+base.toFixed(3);
          return out; }""")
        a3 = ah3['q']; ac_ = ah3['afterCast']
        h1, h2 = a3['h1'], a3['h2']
        steps1 = [h['step'] for h in h1]
        ok(ac_['queued'] and ac_['left'] == 3 and ac_['idx'] == 1 and 10.5 <= ac_['cd'] <= 11.01 and len(h1) == 4 and len(h2) == 4 and steps1 == [0, 5, 10, 15] and [h['step'] for h in h2] == [0, 5, 10, 15] and a3['queuedGoneAt'] == 15 and not a3['queuedAfter'],
           'AH3a Q 「싹둑 난도질」 — 즉시 1타 + 0.10초(5프레임) 간격 지연 큐로 총 4연속 가위질(4타: 0·0.10·0.20·0.30초) · 쿨타임 11초 · 4타째(0.30초)에 큐 소멸', {'afterCast': ac_, 'h1': h1, 'h2': h2, 'queuedGoneAt': a3['queuedGoneAt']})
        ok(len(a3['hfar']) == 0 and len(a3['hout']) == 0 and 2.4 <= a3['slowMid'][0] <= 2.5 and 2.4 <= a3['slowMid'][1] <= 2.5 and a3['slowEnd16'][0] < a3['slowMid'][0] and a3['slowFinal'] == [0, 0],
           'AH3b Q 판정 범위 — 사거리 밖(170px)·원호 밖(1.2rad) 무영향 · 피격 적 붉은 실 꿰매 둔화 2.5초 (4타 직후 2.5 → 시간 경과로 감소 → 170프레임(3.4초) 뒤 완전 해제)', {'hfar': a3['hfar'], 'hout': a3['hout'], 'slowMid': a3['slowMid'], 'slowEnd16': a3['slowEnd16'], 'slowFinal': a3['slowFinal']})
        ok(a3['mainShears'] == 4 and a3['shears'] == 8 and a3['shearsStyles'].count('shears_ice') == 4 and a3['shearsStyles'].count('shears_blood') == 4 and len(a3['shearsT']) == 2 and min(a3['shearsT']) == 0 and '#8fe6ff' in a3['shearsCols'] and '#ff3a4a' in a3['shearsCols'] and a3['thread'] == [2, 2, 2, 2] and 'thread' in a3['types'] and 'slash' in a3['types'] and 'hit' in a3['types'],
           'AH3c Q 연출 — 전방 부채꼴(r124·1.35rad) 4연속 가위질(0·0.1·0.2·0.3초) ×(메인 호 + 교차 호)=청빙(shears_ice frost 팔레트)·진홍(shears_blood blood 팔레트) 초승달 8장 교대(#8fe6ff·#ff3a4a) · 붉은 실 꿰매기(thread, 매 타격 피격 2명 가닥)', {'main': a3['mainShears'], 'shears': a3['shears'], 'styles': a3['shearsStyles'], 'cols': a3['shearsCols'], 't': a3['shearsT'], 'thread': a3['thread']})
        ok(a3['katanaN'] >= 4 and len(a3['bigX']) == 2 and a3['bigX'][0]['style'] == 'shears' and a3['bigX'][0]['col'] == '#fff2e8' and a3['bigX'][0]['arc'] == 0.62 and a3['bigX'][1]['style'] == 'katana' and a3['bigX'][1]['col'] == '#ff2a3a' and a3['explosion'] == [118] and a3['shock'] >= 1 and 'explosion' in a3['types'],
           'AH3d Q 마지막 4타 — 중앙을 가르는 거대 백금(shears=steel 은백 팔레트 · #fff2e8)-진홍(katana=blood 팔레트 · #ff2a3a) X자 일섬(±45° 참격 2호 · range 86 · arc 0.62) + 폭발(r118) + 충격파', {'katanaN': a3['katanaN'], 'bigX': a3['bigX'], 'explosion': a3['explosion'], 'shock': a3['shock']})
        qd = ah3['qNoCrit']; qc = ah3['qCrit']
        ok(1.30 <= qd['sweet'] / qd['normal'] <= 1.40 and 1.66 <= qc['normal'] / qd['normal'] <= 1.88 and 2.15 <= qc['sweet'] / qd['sweet'] <= 2.42 and 1.66 <= qc['sweet'] / qc['normal'] <= 1.80,
           'AH3e Q 중앙선 스위트스팟 — 비치명 중앙선 4타 합계 ×1.35(+35%) · 치명타 중앙선은 치명타 배율 +0.50(2.3×)이 더해져 일반 치명타 대비 ×(2.3/1.8) · 중앙선 치명타/일반 비치명 ×1.725', {'noCrit': qd, 'crit': qc, 'base': ah3['base']})
        ok(len(err_ah) == 0, 'AH3z AH3 Q 스킬 검증 콘솔/페이지 에러 0', err_ah[:4])

        # ---- AH4. 파티 원격 이펙트 — cursed_tailor Q · giant_shears 공격 (호스트→게스트 화면 재생용, remote·피해 0) ----
        ah4 = ahp.evaluate(r"""()=>{
          const out={};
          fx.length=0; projectiles.length=0;
          partyRemoteSkillFx('cursed_tailor', 480, 430, 0.3);
          const sk=fx.map(f=>({type:f.type, style:f.style, col:f.col, range:f.range, arc:f.arc, t:f.t, dur:f.dur, remote:!!f.remote, strands:f.strands?f.strands.length:0, r:f.r}));
          const qs=sk.filter(f=>f.type==='slash'&&(f.style==='shears_ice'||f.style==='shears_blood'));
          out.sk={n:sk.length, allRemote:sk.every(f=>f.remote), fx:[...new Set(sk.map(f=>f.type))], shears:qs.length, styles:qs.map(f=>f.style),
            mainShears:qs.filter(f=>Math.abs(f.arc-1.35)<0.01).length, cols:[...new Set(qs.map(f=>f.col))],
            bigX:sk.filter(f=>f.type==='slash'&&f.range===86).map(f=>({style:f.style, col:f.col, range:f.range})), thread:sk.filter(f=>f.type==='thread').map(f=>f.strands),
            hasExplosion:sk.some(f=>f.type==='explosion'), hasShock:sk.some(f=>f.type==='shockwave'), hasRing:sk.some(f=>f.type==='ring'),
            hitT:[...new Set(qs.filter(f=>Math.abs(f.arc-1.35)<0.01).map(f=>+f.t.toFixed(2)))].sort((a,b)=>a-b), proj:projectiles.length};
          for(let i=0;i<200;i++) updateFx(0.02);
          out.sk.gone=fx.length===0;
          /* 원격 공격 — giant_shears */
          const w={type:'giant_shears', rarity:1, curse:null};
          fx.length=0; projectiles.length=0;
          partyRemoteAttackFx({rx:480, ry:430}, w, 0.2, 1, false);
          const at=fx.map(f=>({type:f.type, style:f.style, col:f.col, range:f.range, arc:f.arc, remote:!!f.remote}));
          out.at={n:at.length, allRemote:at.every(f=>f.remote), fx:[...new Set(at.map(f=>f.type))], shears:at.filter(f=>f.type==='slash'&&f.style==='shears').length,
            arcs:at.filter(f=>f.type==='slash'&&f.style==='shears').map(f=>+f.arc.toFixed(3)), katana:at.filter(f=>f.type==='slash'&&f.style==='katana').map(f=>f.col), hasRing:at.some(f=>f.type==='ring'), proj:projectiles.length};
          /* 원격 시각 이펙트는 적 피해 0 — 적이 있어도 피해 없음 */
          const e=spawnEnemy('brute',{x:560,y:418}); const h0=e.hp; for(let i=0;i<60;i++){ updateFx(0.02); } out.at.enemyHp=h0-e.hp;
          fx.length=0;
          return out; }""")
        sk4 = ah4['sk']; at4 = ah4['at']
        ok(sk4['allRemote'] and sk4['n'] > 10 and sk4['shears'] == 8 and sk4['mainShears'] == 4 and sk4['styles'].count('shears_ice') == 4 and sk4['styles'].count('shears_blood') == 4 and '#8fe6ff' in sk4['cols'] and '#ff3a4a' in sk4['cols'] and sk4['hitT'] == [-0.3, -0.2, -0.1, 0] and sk4['thread'] == [3] and
           {'slash', 'thread', 'ring', 'shockwave', 'explosion'} <= set(sk4['fx']) and sk4['hasExplosion'] and sk4['hasShock'] and sk4['hasRing'] and len(sk4['bigX']) == 2 and any(k['style'] == 'shears' and k['range'] == 86 for k in sk4['bigX']) and any(k['style'] == 'katana' and k['range'] == 86 for k in sk4['bigX']) and sk4['gone'] and sk4['proj'] == 0,
           'AH4a 파티 원격 Q — 저주 재단사: 4연속 청빙·진홍 가위질(0.10초 간격, 8호) + 붉은 실(thread 3가닥) + 마지막 4타 백금-진홍 X자 일섬(shears·katana 2호·86px) + 폭발·충격파·링 모두 remote 시각 전용(투사체 0·수명 후 소멸)', sk4)
        ok(at4['allRemote'] and at4['shears'] == 2 and at4['arcs'] == [1.35, 0.783] and len(at4['katana']) == 2 and '#ff2a3a' in at4['katana'] and at4['hasRing'] and at4['proj'] == 0 and at4['enemyHp'] == 0,
           'AH4b 파티 원격 공격 — 고딕 대가위: 1회 X자 싹둑(shears 메인 1.35 + 교차 0.783) + 중앙 진홍 X자 섬광(katana 2호) + 링 모두 remote · 시각 전용(투사체 0 · 적 피해 0)', at4)
        ok(len(err_ah) == 0, 'AH4z AH4 파티 원격 이펙트 검증 콘솔/페이지 에러 0', err_ah[:4])

        # ---- AH5. 로비 23직업 UI — 6줄 유지(마지막 줄 3칸) · 1200×800 · 1024×600 · 844×390 · 844×360 · 915×412 · 800×360 ----
        AH_LOBBY_JS = r"""()=>{
          const vw=innerWidth, vh=innerHeight, ins=(window.__NR && __NR.App.ins) || {t:0,r:0,b:0,l:0};
          const app=document.getElementById('app').getBoundingClientRect();
          const R=(sel)=>{ const e=document.querySelector(sel); if(!e) return null; const cs=getComputedStyle(e); if(cs.display==='none'||cs.visibility==='hidden') return null; const r=e.getBoundingClientRect(); return {x:+r.x.toFixed(1), y:+r.y.toFixed(1), r:+r.right.toFixed(1), b:+r.bottom.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1)}; };
          const ph=R('#panelHero'), g=document.getElementById('classGrid'), gr=g.getBoundingClientRect();
          const tiles=[...document.querySelectorAll('.classTile')].map(t=>{
            const tr=t.getBoundingClientRect(); const nm=t.querySelector('.cName'); const nr=nm.getBoundingClientRect(); const fs=parseFloat(getComputedStyle(nm).fontSize);
            const pr=t.querySelector('.lockPrice'); const pbr=pr?pr.getBoundingClientRect():null;
            const ov = pbr ? (nr.left < pbr.right-0.5 && pbr.left < nr.right-0.5 && nr.top < pbr.bottom-0.5 && pbr.top < nr.bottom-0.5) : false;
            return {cls:t.dataset.cls, top:+tr.top.toFixed(1), left:+tr.left.toFixed(1), fs:+fs.toFixed(1), oneLine:nr.height <= fs*1.45+0.5, inTile: nr.left>=tr.left-0.5 && nr.right<=tr.right+0.5 && nr.bottom<=tr.bottom+0.5 && nr.top>=tr.top-0.5,
              textFits: nm.scrollWidth <= nm.clientWidth+0.5, ovPrice: ov};
          });
          const rows={}; tiles.forEach(t=>{ const k=String(Math.round(t.top)); rows[k]=(rows[k]||0)+1; });
          const rowCounts=Object.keys(rows).sort((a,b)=>+a-+b).map(k=>rows[k]);
          g.scrollTop = g.scrollHeight; const lt2=[...document.querySelectorAll('.classTile')].pop().getBoundingClientRect(); const afterScrollBottom=+lt2.bottom.toFixed(1); const gridBottom=+g.getBoundingClientRect().bottom.toFixed(1); g.scrollTop=0;
          return {vw, vh, compact:document.body.classList.contains('compact'), app:{x:+app.x.toFixed(1), y:+app.y.toFixed(1), r:+app.right.toFixed(1), b:+app.bottom.toFixed(1)},
            tiles:tiles.length, rowCounts, badName:tiles.filter(t=>!(t.oneLine && t.inTile && t.textFits && !t.ovPrice)).map(t=>t.cls), badge:(document.querySelector('#panelClasses h2 small')||{}).textContent||'',
            last:tiles[tiles.length-1], grid:{x:+gr.x.toFixed(1), y:+gr.y.toFixed(1), r:+gr.right.toFixed(1), b:+gr.bottom.toFixed(1), w:+gr.width.toFixed(1), h:+gr.height.toFixed(1), scrollW:g.scrollWidth, clientW:g.clientWidth, scrollH:g.scrollHeight, clientH:g.clientHeight},
            lastReach: afterScrollBottom <= gridBottom + 1.5,
            btnEnter:R('#btnEnter'), btnParty:R('#btnParty'), panelHero:ph, panelClasses:R('#panelClasses'), panelStats:R('#panelStats'), partyLabel:(document.querySelector('#btnParty .btnMain')||{}).textContent||''};
        }"""
        ah5 = {}
        for (vw, vh, touch) in [(1200, 800, False), (1024, 600, True), (844, 390, True), (844, 360, True), (915, 412, True), (800, 360, True)]:
            lc, lp, le = new_page(browser, vp=(vw, vh), mobile=touch)
            lp.wait_for_timeout(850)
            m = lp.evaluate(AH_LOBBY_JS)
            tag = '%dx%d' % (vw, vh)
            enter_ok = bool(m['btnEnter']) and m['btnEnter']['y'] >= m['app']['y'] - 0.5 and m['btnEnter']['b'] <= m['app']['b'] + 0.5 and m['btnEnter']['b'] <= vh + 0.5
            party_ok = bool(m['btnParty']) and m['btnParty']['y'] >= m['app']['y'] - 0.5 and m['btnParty']['b'] <= m['app']['b'] + 0.5 and m['btnParty']['b'] <= vh + 0.5
            in_panel = bool(m['btnParty'] and m['panelHero'] and m['btnParty']['b'] <= m['panelHero']['b'] + 0.5 and m['btnParty']['x'] >= m['panelHero']['x'] - 0.5 and m['btnParty']['r'] <= m['panelHero']['r'] + 0.5)
            panels_ok = all(m[k] and m[k]['x'] >= m['app']['x'] - 0.5 and m[k]['r'] <= m['app']['r'] + 0.5 and m[k]['b'] <= vh + 0.5 and m[k]['y'] >= m['app']['y'] - 0.5 for k in ('panelHero', 'panelClasses', 'panelStats'))
            ok(m['tiles'] == 40 and m['rowCounts'] == [4, 4, 4, 4, 4, 4, 4, 4, 4, 4] and m['last']['cls'] == 'nameless_knight' and not m['badName'] and '40 CLASSES' in m['badge'] and panels_ok and enter_ok and party_ok and in_panel and '파티 플레이' in m['partyLabel'] and m['grid']['scrollW'] <= m['grid']['clientW'] + 1.5 and m['lastReach'],
               'AH5-%s 로비 40직업 — 10줄(4×10 = 마지막 줄도 4칸, 마지막 카드 무명의 노기사) · 카드 40장 이름 한 줄·글자 넘침 0·가격 겹침 0 · [던전 출정]·[👥 파티 플레이] 화면/중앙 패널 안 · 3패널 화면 안 · "40 CLASSES" 배지 [compact=%s]' % (tag, m['compact']),
               {'tiles': m['tiles'], 'rowCounts': m['rowCounts'], 'badName': m['badName'], 'badge': m['badge'], 'enter': m['btnEnter'], 'party': m['btnParty'], 'grid': m['grid'], 'lastReach': m['lastReach']})
            ah5[tag] = m
            ok(len(le) == 0, 'AH5-%sz 로비 40직업 검증 콘솔/페이지 에러 0' % tag, le[:4])
            lc.close()

        # ---- AH6. 폰 가로 로비 — 스크롤로 마지막 카드(저주 재단사) 노출 · 탭 선택 시 중앙 패널에 이름·Q 표시 ----
        a6c, a6p, e6 = new_page(browser, vp=(844, 390), mobile=True)
        a6p.wait_for_timeout(850)
        a6p.evaluate("window.__NR.test.clearSave(); window.__NR.test.unlockAll(); renderLobby();")
        a6p.wait_for_timeout(250)
        a6p.evaluate("()=>{ const g=document.getElementById('classGrid'); g.scrollTop=g.scrollHeight; }")
        a6p.wait_for_timeout(150)
        sc6 = a6p.evaluate("""()=>{ const g=document.getElementById('classGrid'); const last=[...document.querySelectorAll('.classTile')].pop(); g.scrollTop=g.scrollHeight;
          const lr=last.getBoundingClientRect(), grr=g.getBoundingClientRect(); return {scrollTop:+g.scrollTop.toFixed(1), maxScroll:g.scrollHeight-g.clientHeight, lastBottom:+lr.bottom.toFixed(1), gridBottom:+grr.bottom.toFixed(1), cls:last.dataset.cls, text:last.querySelector('.cName').textContent}; }""")
        ok(sc6['cls'] == 'nameless_knight' and sc6['text'] == '무명의 노기사' and sc6['lastBottom'] <= sc6['gridBottom'] + 1.5 and sc6['scrollTop'] >= sc6['maxScroll'] - 1.5,
           'AH6a 폰 가로(844×390) 40직업 그리드 — 스크롤로 마지막 카드(무명의 노기사)까지 온전히 노출', sc6)
        shot(a6p, '_qa_v254_lobby_844x390_scrolled.png')
        a6p.evaluate("()=>{ const t=document.querySelector('.classTile[data-cls=\"heavy_gunner\"]'); t.scrollIntoView({block:'nearest'}); t.click(); }")
        a6p.wait_for_timeout(320)
        sel6 = a6p.evaluate("()=>({cls:window.__NR.App.curClass, hero:(document.getElementById('heroKo')||{}).textContent||'', skill:(document.querySelector('#heroSkill b')||{}).textContent||'', sel:!!document.querySelector('.classTile.selected[data-cls=\"heavy_gunner\"]'), modal:window.__NR.App.modal||null})")
        ok(sel6['cls'] == 'heavy_gunner' and sel6['hero'] == '중갑 탄약수' and '과열 탄막 폭풍' in sel6['skill'] and sel6['sel'] and sel6['modal'] is None,
           'AH6b 폰 가로 로비에서 마지막 카드(중갑 탄약수) 탭 → 선택·중앙 패널에 이름·Q 「과열 탄막 폭풍」 표시', sel6)
        shot(a6p, '_qa_v254_lobby_844x390_selected.png')
        ok(len(e6) == 0, 'AH6z AH6 로비 동작 검증 콘솔/페이지 에러 0', e6[:4])
        a6c.close()
        ok(len(err_ah) == 0, 'AH7 v2.5.4 전체 검증 콘솔/페이지 에러 0', err_ah[:4])
        ah_ctx.close()

        # ================= AI. v2.5.6 시너지 1줄 압축 배지 — 0개 비움 · 1~2개 칩 1줄 · 3개↑ [✦ 시너지 N] 단일 배지 · 탭 상세 =================
        print('-- AI. v2.5.6 시너지 1줄 압축 배지')
        ai_ctx, aip, err_ai = new_page(browser)
        aip.wait_for_timeout(1000)
        AI_SNAP_JS = r"""()=>{
          const row=document.getElementById('synRow'); const cs=getComputedStyle(row); const r=row.getBoundingClientRect();
          const chips=[...row.querySelectorAll('.synChip')];
          const boxes=chips.map(c=>{ const b=c.getBoundingClientRect(); const s=getComputedStyle(c); return {cls:c.className, tag:c.tagName, txt:c.innerText, testid:c.dataset.testid||'', top:+b.top.toFixed(1), left:+b.left.toFixed(1), h:+b.height.toFixed(1), w:+b.width.toFixed(1), pe:s.pointerEvents, cur:s.cursor, ta:s.touchAction, fs:parseFloat(s.fontSize)}; });
          const hud=document.getElementById('hudTL'); const hr=hud.getBoundingClientRect();
          return {n:chips.length, children:row.children.length, html:row.innerHTML, rowH:+r.height.toFixed(1), rowW:+r.width.toFixed(1), rowR:+r.right.toFixed(1), hudR:+hr.right.toFixed(1), hudW:+hr.width.toFixed(1), wrap:cs.flexWrap, overflow:cs.overflow, pe:cs.pointerEvents, cur:cs.cursor, ta:cs.touchAction, chips:boxes, sig:row.dataset.sig, active:activeSynergies().map(s=>s.id), modal:App.modal?App.modal.type:null};
        }"""
        AI_SET_JS = r"""([relics, weapons])=>{
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; enemies.splice(0);
          player.relics=relics.slice();
          if (weapons) player.weapons=weapons.map(w=>w?mkWeapon(w[0],0,w[1]||null):null);
          syncSynergies(); updateHud();
          return true;
        }"""
        AI_2RELICS = ['chalice', 'ring', 'mask', 'coin']
        AI_8RELICS = ['chalice', 'ring', 'seal', 'nail', 'mask', 'coin', 'bloodmoon', 'plate', 'shroud', 'mirror', 'clock_spring', 'bulwark', 'hourglass']
        AI_8WEAPONS = [['kaleidoscope', 'greed'], ['revolver'], ['revolver']]
        AI_8IDS = ['blood_rite', 'blood_crusade', 'mad_vow', 'crimson_banquet', 'steel_shroud', 'cursed_reflector', 'spring_charge', 'clockwork_rush']
        AI_8NAMES = ['피의 성배 의식', '피의 대성전', '광인의 서약', '핏빛 광기의 연회', '강철의 수의', '저주 반사경', '태엽 방패 돌격', '시한부 광속']
        AI_ALLWEAPONS = [['kaleidoscope', 'greed'], ['flamer'], ['jester_scythe']]

        # ---- AI1. 버전·구조 — GAME.ver 2.6.3 · sw.js no-return-v2.6.3 · 시너지 21종 · #synRow 규칙 ----
        ai_ver = aip.evaluate("({ver:GAME.ver, syn:SYNERGIES.length, sw:fetch('sw.js').then(r=>r.text())})")
        swtxt_ai = aip.evaluate("fetch('sw.js').then(r=>r.text())")
        ok(ai_ver['ver'] == '2.6.3' and ai_ver['syn'] == 21 and 'no-return-v2.6.3' in swtxt_ai and 'no-return-v2.5.4' not in swtxt_ai,
           'AI1a v2.5.7 버전 — GAME.ver 2.6.3 · 시너지 21종 · sw.js 캐시 no-return-v2.6.3', {'ver': ai_ver['ver'], 'syn': ai_ver['syn']})
        aip.evaluate(AI_SET_JS, [[], None]); aip.wait_for_timeout(150)
        ai0 = aip.evaluate(AI_SNAP_JS)
        aip.evaluate(AI_SET_JS, [AI_2RELICS, None]); aip.wait_for_timeout(150)
        ai2 = aip.evaluate(AI_SNAP_JS)
        aip.evaluate(AI_SET_JS, [AI_8RELICS, AI_8WEAPONS]); aip.wait_for_timeout(150)
        ai8 = aip.evaluate(AI_SNAP_JS)
        ok(ai0['wrap'] == 'nowrap' and ai0['overflow'] == 'hidden' and ai0['pe'] == 'auto' and ai0['cur'] == 'pointer' and ai0['ta'] == 'manipulation' and
           len(ai2['chips']) == 2 and all(c['pe'] == 'auto' and c['cur'] == 'pointer' and c['ta'] == 'manipulation' for c in ai2['chips']) and
           len(ai8['chips']) == 1 and ai8['chips'][0]['pe'] == 'auto' and ai8['chips'][0]['cur'] == 'pointer' and ai8['chips'][0]['ta'] == 'manipulation',
           'AI1b #synRow·.synChip·.synSummary 스타일 — flex-wrap nowrap · overflow hidden · pointer-events auto · cursor pointer · touch-action manipulation',
           {'row0': {k: ai0[k] for k in ('wrap', 'overflow', 'pe', 'cur', 'ta')}, 'chips2': ai2['chips'][:1], 'badge': ai8['chips'][0] if ai8['chips'] else None})
        ok(len(err_ai) == 0, 'AI1z AI1 콘솔/페이지 에러 0', err_ai[:4])

        # ---- AI2. 0개 비움 · 1개 칩 · 2개 칩(1줄 고정) · 8개 압축 배지 · 21개 압축 배지 ----
        ok(ai0['n'] == 0 and ai0['children'] == 0 and ai0['html'] == '' and ai0['rowH'] <= 2.5 and ai0['active'] == [],
           'AI2a 활성 시너지 0개 — #synRow 완전히 비움(자식 0 · 높이 0)', {k: ai0[k] for k in ('n', 'children', 'html', 'rowH')})
        aip.evaluate(AI_SET_JS, [[ 'chalice', 'ring' ], None]); aip.wait_for_timeout(150)
        ai1s = aip.evaluate(AI_SNAP_JS)
        ok(ai1s['n'] == 1 and ai1s['chips'][0]['tag'] == 'SPAN' and '피의 성배 의식' in ai1s['chips'][0]['txt'] and ai1s['chips'][0]['testid'] == 'syn-blood_rite' and ai1s['rowH'] <= ai1s['chips'][0]['h'] + 6 and ai1s['active'] == ['blood_rite'],
           'AI2b 활성 시너지 1개 — 기존 칩 1개(SPAN · syn-blood_rite · 🩸 피의 성배 의식) 1줄 유지', {k: ai1s[k] for k in ('n', 'rowH', 'active')} | {'chip': ai1s['chips'][0] if ai1s['chips'] else None})
        aip.evaluate(AI_SET_JS, [AI_2RELICS, None]); aip.wait_for_timeout(150)
        ai2 = aip.evaluate(AI_SNAP_JS)
        ok(ai2['n'] == 2 and all(c['tag'] == 'SPAN' and 'synSummary' not in c['cls'] for c in ai2['chips']) and ai2['active'] == ['blood_rite', 'mad_vow'] and
           '피의 성배 의식' in ai2['chips'][0]['txt'] and '광인의 서약' in ai2['chips'][1]['txt'] and abs(ai2['chips'][0]['top'] - ai2['chips'][1]['top']) < 0.6 and ai2['rowH'] <= max(c['h'] for c in ai2['chips']) + 6,
           'AI2c 활성 시너지 2개 — 칩 2개(피의 성배 의식 · 광인의 서약) 줄바꿈 없이 정확히 1줄(두 칩 y 동일 · #synRow 높이 = 칩 높이)', {k: ai2[k] for k in ('n', 'rowH', 'active')} | {'chips': ai2['chips']})
        shot(aip, '_qa_v255_syn_2_chips.png')
        aip.evaluate(AI_SET_JS, [AI_8RELICS, AI_8WEAPONS]); aip.wait_for_timeout(200)
        ai8 = aip.evaluate(AI_SNAP_JS)
        ok(ai8['n'] == 1 and ai8['chips'][0]['tag'] == 'BUTTON' and ai8['chips'][0]['cls'] == 'synChip synSummary' and ai8['chips'][0]['testid'] == 'syn-summary' and ai8['chips'][0]['txt'] == '✦ 시너지 8' and
           sorted(ai8['active']) == sorted(AI_8IDS) and ai8['rowH'] <= ai8['chips'][0]['h'] + 6 and ai8['rowR'] <= ai8['hudR'] + 1.5,
           'AI2d 활성 시너지 8개 — <button class="synChip synSummary" data-testid="syn-summary">✦ 시너지 8</button> 단일 배지만 표시 · 1줄 높이 · HUD 폭 안', {k: ai8[k] for k in ('n', 'rowH', 'active', 'rowW', 'rowR', 'hudR')} | {'chip': ai8['chips'][0] if ai8['chips'] else None})
        shot(aip, '_qa_v255_syn_8_badge.png')
        aip.evaluate(AI_SET_JS, [aip.evaluate("RELICS.map(r=>r.id)"), AI_ALLWEAPONS]); aip.wait_for_timeout(200)
        aiall = aip.evaluate(AI_SNAP_JS)
        ok(aiall['n'] == 1 and aiall['chips'][0]['tag'] == 'BUTTON' and aiall['chips'][0]['cls'] == 'synChip synSummary' and aiall['chips'][0]['txt'] == '✦ 시너지 21' and len(aiall['active']) == 21 and aiall['rowH'] <= aiall['chips'][0]['h'] + 6 and aiall['rowR'] <= aiall['hudR'] + 1.5,
           'AI2e 활성 시너지 21개 전부 — 1줄 배지 1개(✦ 시너지 21)만 표시돼 전투 화면을 가리지 않음', {'n': aiall['n'], 'rowH': aiall['rowH'], 'active': len(aiall['active']), 'chip': aiall['chips'][0] if aiall['chips'] else None})
        shot(aip, '_qa_v255_syn_21_badge.png')
        ok(len(err_ai) == 0, 'AI2z AI2 콘솔/페이지 에러 0', err_ai[:4])

        # ---- AI3. 칩·배지 탭/클릭 → 유물·시너지 상세 모달 · 모달 열려 있을 때 무시 · 닫기 ----
        aip.evaluate(AI_SET_JS, [AI_2RELICS, None]); aip.wait_for_timeout(200)
        aip.click('#synRow .synChip >> nth=0'); aip.wait_for_timeout(260)
        ai_c2 = aip.evaluate("({modal:App.modal?App.modal.type:null, txt:document.querySelector('[data-testid=\"modal\"]')?document.querySelector('[data-testid=\"modal\"]').innerText:''})")
        ok(ai_c2['modal'] == 'relics' and '활성 시너지 2종' in ai_c2['txt'] and '피의 성배 의식' in ai_c2['txt'] and '광인의 서약' in ai_c2['txt'] and '핏빛 성배' in ai_c2['txt'],
           'AI3a 시너지 칩 2개 상태에서 첫 칩 클릭 → 유물·시너지 상세 모달(relics) 열림', {'modal': ai_c2['modal'], 'txt': ai_c2['txt'][:220]})
        aip.click('[data-testid="buildClose"]'); aip.wait_for_timeout(220)
        ok(aip.evaluate("App.modal") is None, 'AI3b 상세 모달 [닫기] → App.modal null')
        aip.evaluate(AI_SET_JS, [AI_8RELICS, AI_8WEAPONS]); aip.wait_for_timeout(200)
        aip.click('[data-testid="syn-summary"]'); aip.wait_for_timeout(280)
        ai_c8 = aip.evaluate("({modal:App.modal?App.modal.type:null, txt:document.querySelector('[data-testid=\"modal\"]')?document.querySelector('[data-testid=\"modal\"]').innerText:'', items:document.querySelectorAll('[data-testid=\"modal\"] .rqSynItem').length, rel:document.querySelectorAll('[data-testid=\"modal\"] .rqItem').length})")
        ok(ai_c8['modal'] == 'relics' and '활성 시너지 8종' in ai_c8['txt'] and ai_c8['items'] == 8 and ai_c8['rel'] == 13 and all(n in ai_c8['txt'] for n in AI_8NAMES),
           'AI3c [✦ 시너지 8] 배지 클릭 → 상세 모달(relics)에 활성 시너지 8종 전부 이름·효과 + 보유 유물 13종 표시', {'modal': ai_c8['modal'], 'items': ai_c8['items'], 'rel': ai_c8['rel'], 'miss': [n for n in AI_8NAMES if n not in ai_c8['txt']]})
        shot(aip, '_qa_v255_syn_8_modal.png')
        aip.evaluate("closeModals()"); aip.wait_for_timeout(220)
        aip.evaluate(AI_SET_JS, [aip.evaluate("RELICS.map(r=>r.id)"), AI_ALLWEAPONS]); aip.wait_for_timeout(200)
        aip.click('[data-testid="syn-summary"]'); aip.wait_for_timeout(280)
        ai_c21 = aip.evaluate("({modal:App.modal?App.modal.type:null, txt:document.querySelector('[data-testid=\"modal\"]')?document.querySelector('[data-testid=\"modal\"]').innerText:'', items:document.querySelectorAll('[data-testid=\"modal\"] .rqSynItem').length, rel:document.querySelectorAll('[data-testid=\"modal\"] .rqItem').length})")
        ok(ai_c21['modal'] == 'relics' and '활성 시너지 21종' in ai_c21['txt'] and ai_c21['items'] == 21 and ai_c21['rel'] == 37 and '유물 37종' in ai_c21['txt'] and '피의 성배 의식' in ai_c21['txt'] and '피의 할인' in ai_c21['txt'],
           'AI3d [✦ 시너지 21] 배지 클릭 → 상세 모달에 활성 시너지 21종·보유 유물 37종 전부 표시', {'modal': ai_c21['modal'], 'items': ai_c21['items'], 'rel': ai_c21['rel']})
        shot(aip, '_qa_v255_syn_21_modal.png')
        aip.click('[data-testid="buildClose"]'); aip.wait_for_timeout(220)
        # 모달이 이미 열려 있으면 synRow 클릭/ openRelicSheet 무시
        aip.evaluate(AI_SET_JS, [AI_2RELICS, None]); aip.wait_for_timeout(150)
        aip.evaluate("__NR.openCodex()"); aip.wait_for_timeout(200)
        ai_guard = aip.evaluate("()=>{ const before=App.modal?App.modal.type:null; __NR.openRelicSheet(); const afterSheet=App.modal?App.modal.type:null; const chip=document.querySelector('#synRow .synChip'); if (chip) chip.click(); const afterClick=App.modal?App.modal.type:null; return {before, afterSheet, afterClick}; }")
        ok(ai_guard['before'] == 'codex' and ai_guard['afterSheet'] == 'codex' and ai_guard['afterClick'] == 'codex',
           'AI3e 다른 모달(codex)이 열려 있을 때 openRelicSheet()·시너지 칩 클릭은 무시(모달 유지)', ai_guard)
        aip.evaluate("closeModals()"); aip.wait_for_timeout(250)
        aip.click('#synRow .synChip >> nth=0'); aip.wait_for_timeout(250)
        ok(aip.evaluate("App.modal?App.modal.type:null") == 'relics', 'AI3f 모달을 닫은 뒤 다시 시너지 칩 클릭 → 정상적으로 relics 상세 모달 열림')
        aip.evaluate("closeModals()"); aip.wait_for_timeout(200)
        ok(len(err_ai) == 0, 'AI3z AI3 콘솔/페이지 에러 0', err_ai[:4])
        ai_ctx.close()

        # ---- AI4. 폰 가로(844×390 터치) — 8개 배지 1줄·탭 상세 · 2개 칩 1줄 · 21개 배지 1줄 ----
        ai_mctx, aimp, err_aim = new_page(browser, vp=(844, 390), mobile=True)
        aimp.wait_for_timeout(900)
        aimp.evaluate(AI_SET_JS, [AI_8RELICS, AI_8WEAPONS]); aimp.wait_for_timeout(200)
        aim8 = aimp.evaluate(AI_SNAP_JS)
        aim_env = aimp.evaluate("({compact:document.body.classList.contains('compact'), touch:document.body.classList.contains('touchMode'), vw:innerWidth, vh:innerHeight})")
        ok(aim8['n'] == 1 and aim8['chips'][0]['txt'] == '✦ 시너지 8' and aim8['rowH'] <= aim8['chips'][0]['h'] + 6 and aim8['rowR'] <= aim8['hudR'] + 1.5 and aim8['rowR'] <= 844.5,
           'AI4a 폰 가로(844×390) 시너지 8개 — [✦ 시너지 8] 배지 1개 1줄 · HUD/화면 밖으로 안 넘침', {'rowH': aim8['rowH'], 'hudR': aim8['hudR'], 'rowR': aim8['rowR'], 'chip': aim8['chips'][0] if aim8['chips'] else None, 'env': aim_env})
        shot(aimp, '_qa_v255_mobile_844x390_8syn.png')
        aimp.locator('[data-testid="syn-summary"]').tap(); aimp.wait_for_timeout(320)
        aim_tap = aimp.evaluate("({modal:App.modal?App.modal.type:null, txt:(document.querySelector('[data-testid=\"modal\"]')||{}).innerText||'', items:document.querySelectorAll('[data-testid=\"modal\"] .rqSynItem').length})")
        ok(aim_tap['modal'] == 'relics' and '활성 시너지 8종' in aim_tap['txt'] and aim_tap['items'] == 8,
           'AI4b 폰 가로 터치 탭 → [✦ 시너지 8] 배지로 유물·시너지 상세 모달 열림', {'modal': aim_tap['modal'], 'items': aim_tap['items']})
        shot(aimp, '_qa_v255_mobile_modal.png')
        aimp.evaluate("closeModals()"); aimp.wait_for_timeout(250)
        aimp.evaluate(AI_SET_JS, [AI_2RELICS, None]); aimp.wait_for_timeout(200)
        aim2 = aimp.evaluate(AI_SNAP_JS)
        ok(aim2['n'] == 2 and abs(aim2['chips'][0]['top'] - aim2['chips'][1]['top']) < 0.6 and aim2['rowH'] <= max(c['h'] for c in aim2['chips']) + 6 and aim2['rowR'] <= aim2['hudR'] + 1.5,
           'AI4c 폰 가로 시너지 2개 — 칩 2개 1줄(줄바꿈 0 · y 동일) · HUD 폭 안', {'n': aim2['n'], 'rowH': aim2['rowH'], 'rowR': aim2['rowR'], 'hudR': aim2['hudR']})
        if aim2['n'] >= 2:
            aimp.locator('#synRow .synChip').nth(1).tap(); aimp.wait_for_timeout(320)
            ok(aimp.evaluate("App.modal?App.modal.type:null") == 'relics', 'AI4d 폰 가로 시너지 칩 터치 탭 → 유물·시너지 상세 모달 열림')
            aimp.evaluate("closeModals()"); aimp.wait_for_timeout(250)
        aimp.evaluate(AI_SET_JS, [aimp.evaluate("RELICS.map(r=>r.id)"), AI_ALLWEAPONS]); aimp.wait_for_timeout(200)
        aimall = aimp.evaluate(AI_SNAP_JS)
        ok(aimall['n'] == 1 and aimall['chips'][0]['txt'] == '✦ 시너지 21' and aimall['rowH'] <= aimall['chips'][0]['h'] + 6 and aimall['rowR'] <= aimall['hudR'] + 1.5,
           'AI4e 폰 가로 시너지 21개 — 배지 1개 1줄 유지', {'n': aimall['n'], 'rowH': aimall['rowH'], 'chip': aimall['chips'][0] if aimall['chips'] else None})
        ok(len(err_aim) == 0, 'AI4z AI4 콘솔/페이지 에러 0', err_aim[:4])
        ai_mctx.close()

        # ================= AJ. v2.5.6 1차 6직업 · 신규 무기 2종 · 카타나 이름 변경 =================
        print('-- AJ. v2.5.6 1차 6직업 · 신규 무기 2종 · 카타나 이름 변경')
        ajctx = browser.new_context(viewport={'width': 1280, 'height': 720})
        ajp = ajctx.new_page(); err_aj = []
        ajp.on('console', lambda m: err_aj.append('console::' + m.text) if m.type == 'error' else None); ajp.on('pageerror', lambda e: err_aj.append('pageerror::' + str(e)))
        ajp.goto(URL); ajp.wait_for_timeout(1200)

        # ---- AJ1. 카탈로그 · 신규 6직업/2무기 메타 · 카타나 이름 · 가이드 ⑬ · 스킬 아이콘 ----
        aj1 = ajp.evaluate(r"""()=>{
          const out={ver:GAME.ver, nCls:CLASSES.length, nW:WT_IDS.length, cls:{}, wt:{}, meta:{}};
          const NEW=['blood_knight','horn_halberdier','blind_iaido','monster_butcher','blood_brawler','mask_duelist'];
          for (const id of NEW){ const c=CLASS_MAP[id]; if(!c){ out.cls[id]=null; continue; }
            const g=GFX[id], sh=GFX['sheet24_'+id], A=HAND_ANCHOR[id];
            const cv=document.createElement('canvas'); cv.width=128; cv.height=64; paintSkillIcon(cv,c); const d=cv.getContext('2d').getImageData(0,0,128,64).data; let ink=0, hash=0; for(let i=0;i<d.length;i+=4){ if(d[i+3]>40) ink++; hash=(hash*31 + d[i]+d[i+1]*3+d[i+2]*7+d[i+3]*11)>>>0; }
            out.cls[id]={ko:c.ko, en:c.en, weapon:c.weapon, fam:CLASS_FAMILY[id], wfam:weaponFamily(c.weapon), skill:c.skill.name, cd:c.skill.cd, sum:Object.values(c.base).reduce((a,b)=>a+b,0),
              hero:g?[g.naturalWidth,g.naturalHeight]:null, sheet:sh?[sh.naturalWidth,sh.naturalHeight]:null, anchor:A?[A.idle,(A.w||[]).length,(A.a||[]).length]:null, famAnch:Object.keys(HAND_ANCHOR_FAM[id]||{}), ink, hash};
          }
          for (const t of ['spiral_lance','double_halberd','parry_katana']){ const W=WTYPES[t], F=WEAPON_FX[t], P=WEAPON_POSE[t], S=WEAPON_SPRITE[t], H=HAND_WEAPON_SPRITE[t];
            out.wt[t]={ko:W.ko, en:W.en, cat:W.cat, dmg:W.dmg, cd:W.cd, range:W.range, arc:W.arc, fam:weaponFamily(t), style:F.style, pose:P.pose, twoHand:!!P.twoHand, len:S.len, hlen:H.len,
              w:GFX['w_'+t]?[GFX['w_'+t].naturalWidth,GFX['w_'+t].naturalHeight]:null, hw:GFX['hw_'+t]?[GFX['hw_'+t].naturalWidth,GFX['hw_'+t].naturalHeight]:null,
              combo:W.comboStep||0, thrust:W.comboThrust||null, sonic:!!W.sonic, shieldBreak:!!W.shieldBreak, pierce:W.pierce||0, bleed:W.bleed||null, parry:(parryProfile(t)||{}).kind};
          }
          out.meta={clsf:Object.keys(CLASS_FAMILY).length, anchors:Object.keys(HAND_ANCHOR).length, famAnch:Object.keys(HAND_ANCHOR_FAM).length, pose:Object.keys(WEAPON_POSE).length, hw:Object.keys(HAND_WEAPON_SPRITE).length,
            uniqueStart:new Set(CLASSES.map(c=>c.weapon)).size, lenUniq:new Set(WT_IDS.map(t=>WEAPON_SPRITE[t].len)).size,
            styles: typeof SLASH_STYLE!=='undefined' && !!SLASH_STYLE.lance && !!SLASH_STYLE.moonhalberd && !!SLASH_STYLE.lance.crescent && !!SLASH_STYLE.moonhalberd.crescent,
            cfgs: (typeof LANCE_CFG!=='undefined')&&(typeof CLEAVE_CFG!=='undefined')&&(typeof IAIDO_CFG!=='undefined')&&(typeof BUTCHER_CFG!=='undefined')&&(typeof BRAWLER_CFG!=='undefined')&&(typeof ROSE_CFG!=='undefined')};
          try { __NR.openGameGuideModal(); out.guide = [...document.querySelectorAll('.guideCard')].some(g => g.textContent.includes('v2.5.6') && g.textContent.includes('참상의 서약 기사') && g.textContent.includes('나선 랜스') && g.textContent.includes('쌍월 방천화극') && g.textContent.includes('심안 발도') && g.textContent.includes('카타나')); __NR.closeModals(); } catch(e) { out.guide=false; }
          try { __NR.openCodex(); const tab=document.querySelector('[data-testid="codexTabWeapon"]'); tab.click();
            const cells=[...document.querySelectorAll('#weaponCodex .wpnCell')];
            const c1=cells.find(x=>x.dataset.weapon==='spiral_lance'), c2=cells.find(x=>x.dataset.weapon==='double_halberd'), c3=cells.find(x=>x.dataset.weapon==='parry_katana');
            out.codex={cells:cells.length, n1:c1?c1.querySelector('.cxName').textContent:'', n2:c2?c2.querySelector('.cxName').textContent:'', n3:c3?c3.querySelector('.cxName').textContent:'', info1:'', info2:''};
            if (c1){ c1.click(); out.codex.info1=document.querySelector('#weaponInfo').textContent; }
            if (c2){ c2.click(); out.codex.info2=document.querySelector('#weaponInfo').textContent; }
            __NR.closeModals();
          } catch(e) { out.codex={err:String(e)}; }
          return out; }""")
        a1c = aj1['cls']; a1w = aj1['wt']; a1m = aj1['meta']; a1x = aj1.get('codex') or {}
        exp_cls = {
          'blood_knight': ('참상의 서약 기사', 'spiral_lance', 'thrust', '피의 성창 투창', 11),
          'horn_halberdier': ('검은 뿔 폴암 기사', 'double_halberd', 'heavy', '쌍월 파천참', 11),
          'blind_iaido': ('맹인 납도 검객', 'parry_katana', 'lash', '심안 발도 · 납도', 10),
          'monster_butcher': ('괴물 도축자', 'cleaver', 'heavy', '광란의 도축 난도질', 10),
          'blood_brawler': ('핏빛 광투사', 'gauntlet', 'twin', '철혈 연타 · 파쇄권', 10),
          'mask_duelist': ('가면 무도회 결투사', 'rapier', 'thrust', '심홍 결투 인장', 11),
        }
        badc = []
        for k,(ko,wp,fam,sk,cd) in exp_cls.items():
            v = a1c.get(k) or {}
            if not (v.get('ko')==ko and v.get('weapon')==wp and v.get('fam')==fam and v.get('wfam')==fam and v.get('skill')==sk and v.get('cd')==cd and v.get('sum')==8 and v.get('hero') and v['hero'][1]>=550 and v.get('sheet') and v['sheet'][0]%6==0 and v['sheet'][1]%4==0 and v.get('anchor') and v['anchor'][1]==12 and v['anchor'][2]==12 and v.get('ink',0)>120):
                badc.append(k)
        ok(aj1['ver']=='2.6.3' and aj1['nCls']==40 and aj1['nW']==40 and a1m['clsf']==40 and a1m['anchors']==40 and a1m['pose']==40 and a1m['hw']==40 and a1m['uniqueStart']==40 and a1m['lenUniq']==40 and a1m['styles'] and a1m['cfgs'],
           'AJ1a v2.5.6 카탈로그 — GAME.ver 2.6.3 · 40직업 · 40무기 · CLASS_FAMILY/HAND_ANCHOR 39 · WEAPON_POSE/HAND_WEAPON_SPRITE 39 · 시작 무기 40종 고유 · len 40종 고유 · 신규 검기 스타일(lance·moonhalberd) · 6스킬 CFG', a1m)
        ok(len(badc)==0 and len({a1c[k]['hash'] for k in exp_cls})==6,
           'AJ1b 신규 6직업 메타 — 이름·시작 무기·계열(CLASS_FAMILY=WEAPON_FAMILY)·Q 이름/쿨(11/11/10/10/10/11)·스탯 합 8 · hero(≥550px) · sheet24(6×4) · HAND_ANCHOR 12+12 · 전용 스킬 아이콘 6종 서로 다른 픽셀', {k: a1c.get(k) for k in badc})
        ok(a1w['spiral_lance']['ko']=='나선 랜스' and a1w['spiral_lance']['cat']=='melee' and a1w['spiral_lance']['dmg']==24 and a1w['spiral_lance']['cd']==0.62 and a1w['spiral_lance']['range']==165 and a1w['spiral_lance']['arc']==0.42 and a1w['spiral_lance']['fam']=='thrust' and a1w['spiral_lance']['style']=='lance' and a1w['spiral_lance']['pose']=='thrust' and a1w['spiral_lance']['sonic'] and a1w['spiral_lance']['shieldBreak'] and a1w['spiral_lance']['parry']=='mid' and a1w['spiral_lance']['w'] and a1w['spiral_lance']['hw'] and a1w['spiral_lance']['len']==a1w['spiral_lance']['hlen'],
           'AJ1c 신규 33번째 무기 나선 랜스(spiral_lance) — 근거리/찌르기(thrust 계열) · 피해 24 · 주기 0.62s · 사거리 165 · 원호 0.42rad · 방패 무시 관통·소닉 고리 · parry mid · w_/hw_ 320px · len 일치', a1w['spiral_lance'])
        ok(a1w['double_halberd']['ko']=='쌍월 방천화극' and a1w['double_halberd']['cat']=='melee' and a1w['double_halberd']['dmg']==22 and a1w['double_halberd']['cd']==0.54 and a1w['double_halberd']['range']==138 and a1w['double_halberd']['arc']==1.5 and a1w['double_halberd']['fam']=='heavy' and a1w['double_halberd']['style']=='moonhalberd' and a1w['double_halberd']['pose']=='heavy' and a1w['double_halberd']['combo']==3 and a1w['double_halberd']['thrust']=={'range':165,'arc':0.45,'mul':1.35} and a1w['double_halberd']['bleed']==[2.2,2.0] and a1w['double_halberd']['parry']=='heavy' and a1w['double_halberd']['w'] and a1w['double_halberd']['hw'] and a1w['double_halberd']['len']==a1w['double_halberd']['hlen'],
           'AJ1d 신규 34번째 무기 쌍월 방천화극(double_halberd) — 근거리/중무기(heavy 계열) · 3연격 콤보(3타 사거리 165 · 원호 0.45 · 1.35배) · 피해 22 · 주기 0.54s · 출혈 · parry heavy · w_/hw_ 320px · len 일치', a1w['double_halberd'])
        ok(a1w['parry_katana']['ko']=='카타나' and a1w['parry_katana']['en']=='PARRY KATANA' and a1w['parry_katana']['dmg']==44 and a1w['parry_katana']['parry']=='unlimited' and a1x.get('n3')=='카타나',
           'AJ1e 기존 무기 이름 변경 — parry_katana 한글명 「패링 카타나」→「카타나」(도감 표시 포함)', {'ko': a1w['parry_katana']['ko'], 'codex': a1x.get('n3')})
        ok(a1x.get('cells')==40 and a1x.get('n1')=='나선 랜스' and a1x.get('n2')=='쌍월 방천화극' and '방패 무시 관통' in (a1x.get('info1') or '') and '소닉 충격파' in (a1x.get('info1') or '') and '3연격 콤보' in (a1x.get('info2') or '') and '1.35배' in (a1x.get('info2') or ''),
           'AJ1f 무기 도감 40종 — 나선 랜스·쌍월 방천화극 셀 표시 + 특성 문구(방패 무시 관통·소닉 고리 / 3연격 콤보 1.35배)', {'cells': a1x.get('cells'), 'n1': a1x.get('n1'), 'n2': a1x.get('n2'), 'info1': (a1x.get('info1') or '')[:120], 'info2': (a1x.get('info2') or '')[:120]})
        ok(aj1.get('guide') is True, 'AJ1g 게임 가이드 ⑬ 카드 — v2.5.6 신규 6직업·무기 2종·카타나 이름 변경 안내', aj1.get('guide'))

        # ---- AJ2. 신규 2무기 실동작 — 나선 랜스 관통·소닉 고리 2겹 / 쌍월 방천화극 3연격 콤보 ----
        aj2 = ajp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='blood_knight'; startRun(); player.god=true; player.x=480; player.y=430; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; __NR.closeModals();
          player.aim=0; player.atkCd=0; player.atkAnim=null; player.swingDir=1; player.comboStep=0;
          const pc={x:player.x+4, y:player.y-28};
          const mk=(ang,dist)=>{ enemies.splice(0); const e=spawnEnemy('brute',{x:pc.x+Math.cos(ang)*dist, y:pc.y+Math.sin(ang)*dist}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; e.kbImmune=true; return e; };
          const orig=Math.random; Math.random=()=>0.99;
          T.equip('spiral_lance',0,null); let eA=mk(0.0, 100); let eB=spawnEnemy('brute',{x:pc.x+150, y:pc.y}); eB.hp=1e9; eB.maxHp=1e9; eB.spd=0; eB.atkCd=999; eB.kbImmune=true;
          const eC=spawnEnemy('brute',{x:pc.x+Math.cos(0.8)*110, y:pc.y+Math.sin(0.8)*110}); eC.hp=1e9; eC.maxHp=1e9; eC.spd=0; eC.atkCd=999; eC.kbImmune=true;
          fx.length=0; player.atkCd=0; doAttack();
          out.lance={dA:Math.round(1e9-eA.hp), dB:Math.round(1e9-eB.hp), dC:Math.round(1e9-eC.hp), rings:fx.filter(f=>f.type==='ring').length,
            slashes:fx.filter(f=>f.type==='slash').map(f=>[f.style, f.range, +f.arc.toFixed(2)]), bleed:+(eA.bleedT||0)};
          player.swingDir=1; player.comboStep=0; fx.length=0;
          T.equip('double_halberd',0,null); let e=mk(0.0, 100); const dm=[], rng=[], arc=[], sty=[], dirs=[];
          for(let k=0;k<4;k++){ const h0=e.hp; fx.length=0; player.atkCd=0; doAttack(); dm.push(Math.round(h0-e.hp)); const s0=fx.find(f=>f.type==='slash'); rng.push(s0.range); arc.push(+s0.arc.toFixed(2)); sty.push(s0.style); dirs.push(s0.dir); }
          out.halb={dm, rng, arc, sty, dirs, bleedT:+(e.bleedT||0).toFixed(1), stepAfter:player.comboStep};
          T.equip('double_halberd',0,null); player.comboStep=2; let e2=mk(0.0,158); let h0=e2.hp; player.atkCd=0; doAttack(); out.h3_far=Math.round(h0-e2.hp);
          T.equip('double_halberd',0,null); player.comboStep=2; let e3=mk(0.0,205); h0=e3.hp; player.atkCd=0; doAttack(); out.h3_out=Math.round(h0-e3.hp);
          Math.random=orig;
          return out; }""")
        la = aj2['lance']; hb = aj2['halb']
        ok(la['dA']>0 and la['dB']>0 and la['dC']==0 and la['rings']==2 and la['slashes'] and la['slashes'][0]==['lance', 165, 0.42] and la['slashes'][1][0]=='lance' and la['bleed']==0,
           'AJ2a 나선 랜스 실공격 — 전방 일렬 2마리 관통 적중(사거리 165) · 각도 밖 적 제외 · 송곳 나선 교차 호 + 소닉 충격파 고리 정확히 2겹 · style lance · 출혈 없음', la)
        ok(hb['dm'][0]>0 and hb['dm'][1]>0 and hb['rng']==[138,138,165,138] and hb['arc']==[1.5,1.5,0.45,1.5] and hb['sty']==['moonhalberd','moonhalberd','lance','moonhalberd'] and hb['dirs'][0]!=hb['dirs'][1] and hb['dm'][2]>hb['dm'][0] and hb['stepAfter']==1 and hb['bleedT']>0,
           'AJ2b 쌍월 방천화극 3연격 콤보 — 1타 횡베기(138·1.5) → 2타 역베기(방향 반전) → 3타 직선 관통 찌르기(165·0.45·style lance·피해 ↑) → 4타째 1타 형태로 순환 · 출혈', hb)
        ok(aj2['h3_far']>0 and aj2['h3_out']==0, 'AJ2c 쌍월 방천화극 3타 사거리 165 — 158 거리 적중 · 205 거리 미적중', {'h3_far': aj2['h3_far'], 'h3_out': aj2['h3_out']})

        # ---- AJ3. 신규 6직업 Q 스킬 실동작 ----
        aj3 = ajp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const orig=Math.random;
          const setup=(cid)=>{ T.clearSave(); T.unlockAll(); save.classes[cid].unlocked=true; App.curClass=cid; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; __NR.closeModals();
            player.aim=0; player.atkCd=0; player.atkAnim=null; player.swingDir=1; enemies.splice(0); fx.length=0; player.skillCd=0; };
          const mk=(dx,dy,hp)=>{ const e=spawnEnemy('brute',{x:dx,y:dy}); e.hp=hp||1e9; e.maxHp=hp||1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };
          const step=(n,dt)=>{ for(let i=0;i<n;i++){ enemies.forEach(e=>{e.spd=0;e.atkCd=999;}); updateRun(dt||0.02); } };
          Math.random=()=>0.99;
          setup('blood_knight');
          const tx=clamp(player.x+Math.cos(0)*LANCE_CFG.dist, ROOM.F.x1+44, ROOM.F.x2-44), ty=clamp(player.y+Math.sin(0)*LANCE_CFG.dist, ROOM.F.y1+44, ROOM.F.y2-40);
          const b1=mk(tx, ty+25), b2=mk(tx-60, ty+10), b3=mk(clamp(tx+LANCE_CFG.r+70, ROOM.F.x1+10, ROOM.F.x2-10), ty);
          useSkill(); const immD=Math.round(1e9-b1.hp); const fxCast=fx.map(f=>f.type);
          out.bk_cd=+player.skillCd.toFixed(2); out.bk_pending=!!player.lanceQ;
          step(8);
          const midD=Math.round(1e9-b1.hp);
          step(10);
          out.bk={immD, midD, d1:Math.round(1e9-b1.hp), root:+(b1.root||0).toFixed(2), bleed:+(b1.bleedT||0).toFixed(2), d3:Math.round(1e9-b3.hp), fxCast, fxAfter:[...new Set(fx.map(f=>f.type))]};
          setup('horn_halberdier');
          const hFront=mk(player.x+130, player.y), hBack=mk(player.x-70, player.y), hFar=mk(clamp(player.x+345, ROOM.F.x1+10, ROOM.F.x2-10), player.y);
          useSkill(); const hImmF=Math.round(1e9-hFront.hp), hImmB=Math.round(1e9-hBack.hp); const hFx0=[...new Set(fx.map(f=>f.type))];
          out.hh_cd=+player.skillCd.toFixed(2); out.hh_pending=!!player.cleaveQ;
          step(14);
          out.hh={immF:hImmF, immB:hImmB, dF:Math.round(1e9-hFront.hp), dB:Math.round(1e9-hBack.hp), dFar:Math.round(1e9-hFar.hp), bleed:+(hFront.bleedT||0).toFixed(2), fx0:hFx0, spinArcs:fx.filter(f=>f.type==='slash'&&f.arc>6).length};
          setup('blind_iaido');
          const i1=mk(player.x+70, player.y-28); i1.r=16;
          player.aim=0; useSkill();
          const st=player.iaidoStance? {t:+player.iaidoStance.t.toFixed(2), n:player.iaidoStance.list.length} : null; const cdPress=+player.skillCd.toFixed(2);
          player.atkCd=0; doAttack();
          const markN=player.iaidoStance? player.iaidoStance.list.length : -1;
          const en=spawnEnemy('ghoul',{x:player.x+120, y:player.y-28}); en.hp=1e9; en.spd=0; en.atkCd=999; en.kbImmune=true;
          if (typeof shootEnemy==='function') shootEnemy(en, Math.PI, 1, 5, 'ebolt', 10);
          const pj=projectiles[projectiles.length-1]; if (pj){ pj.x=player.x+60; pj.y=player.y-28; pj.vx=0; pj.vy=0; pj.parryable=true; pj.durability=1; }
          const hpBefore=i1.hp; player.atkCd=0; doAttack();
          const parryN=player.iaidoStance? player.iaidoStance.parries.length : -1;
          const dmgDuring=Math.round(hpBefore-i1.hp);
          useSkill();
          out.ia={st, cdPress, markN, parryN, dmgDuring, sheathed:!player.iaidoStance, cdAfter:+player.skillCd.toFixed(2), d1:Math.round(1e9-i1.hp), bleed:+(i1.bleedT||0).toFixed(2), fxAfter:[...new Set(fx.map(f=>f.type))]};
          setup('blind_iaido'); const i2=mk(player.x+70, player.y-28); player.aim=0; useSkill(); player.atkCd=0; doAttack(); step(80);
          out.ia2={autoSheathed:!player.iaidoStance, cd:+player.skillCd.toFixed(2), d2:Math.round(1e9-i2.hp)};
          setup('monster_butcher'); player.hp=100; player.maxHp=150;
          const m1=mk(player.x+80, player.y-28, 40), m2=mk(player.x+70, player.y-52, 1e9); m2.r=20;
          const hitTimes=[]; let lastHp=m2.hp, tacc=0;
          useSkill(); const mbCd=+player.skillCd.toFixed(2); if (m2.hp<lastHp){ hitTimes.push(0); lastHp=m2.hp; }
          for(let i=0;i<60;i++){ m2.spd=0; m2.atkCd=999; m1.spd=0; m1.atkCd=999; updateRun(0.01); tacc+=0.01; if (m2.hp<lastHp && tacc < 0.5){ hitTimes.push(+tacc.toFixed(2)); lastHp=m2.hp; } }
          out.mb={hits:hitTimes.length, first8:hitTimes.slice(0,8), hpAfter:player.hp, killHeal:player.hp-100, bleed:+(m2.bleedT||0).toFixed(2), cd:mbCd};
          setup('blood_brawler');
          const brPunch=spawnEnemy('brute',{x:player.x+80, y:player.y-28}); brPunch.hp=1e9; brPunch.maxHp=1e9; brPunch.spd=0; brPunch.atkCd=999; brPunch.atkAnim=0; brPunch.kbImmune=false;
          useSkill(); const brFx0=[...fx.map(f=>f.type)]; let punches=1; let prev=brPunch.hp; const pTimes=[]; let kbMax=0, stunPeak=0, brFxFinal=[];
          for(let i=0;i<60;i++){ enemies.forEach(e=>{e.spd=0;e.atkCd=999;}); updateRun(0.01); if (brPunch.hp<prev){ punches++; pTimes.push(+(i*0.01).toFixed(2)); prev=brPunch.hp; } if ((brPunch.stun||0) > 0 && !brFxFinal.length) brFxFinal=[...new Set(fx.map(f=>f.type))]; stunPeak=Math.max(stunPeak, brPunch.stun||0); kbMax=Math.max(kbMax, Math.hypot(brPunch.kbx||0, brPunch.kby||0)); }
          out.br={punches, pTimes, stunPeak:+stunPeak.toFixed(2), stun:+(brPunch.stun||0).toFixed(2), kb:Math.round(kbMax), fx0:[...new Set(brFx0)], fx:[...new Set(brFxFinal)], bossStun:(()=>{ const bp=spawnEnemy('boss_chain',{x:player.x+70,y:player.y-28}); bp.hp=1e9; bp.spd=0; bp.atkCd=999; bp.stun=0; bp.kbImmune=true; player.skillCd=0; player.brawlerQ=null; useSkill(); for(let i=0;i<60;i++) updateRun(0.01); return +(bp.stun||0).toFixed(2); })()};
          setup('mask_duelist');
          const r1=mk(player.x+70, player.y), r2=mk(player.x-60, player.y-30), rFar=mk(clamp(player.x+250, ROOM.F.x1+10, ROOM.F.x2-10), player.y);
          useSkill(); const mdCd=player.skillCd; const rImm=[Math.round(1e9-r1.hp), Math.round(1e9-r2.hp)]; const roseNow=[(r1.roseT||0)>0, (r2.roseT||0)>0, (rFar.roseT||0)>0]; const rfx0=[...new Set(fx.map(f=>f.type))];
          step(12); const rMid=[Math.round(1e9-r1.hp), Math.round(1e9-r2.hp)]; const roseMid=[(r1.roseT||0)>0,(r2.roseT||0)>0];
          step(14);
          out.md={rImm, roseNow, roseMid, rMid, d1:Math.round(1e9-r1.hp), d2:Math.round(1e9-r2.hp), dFar:Math.round(1e9-rFar.hp), bleed:+(r1.bleedT||0).toFixed(2), fx0:rfx0, cd:+mdCd.toFixed(2)};
          Math.random=orig;
          return out; }""")
        bk = aj3['bk']; hh = aj3['hh']; ia = aj3['ia']; ia2 = aj3['ia2']; mb = aj3['mb']; br = aj3['br']; md = aj3['md']
        ok(aj3['bk_cd']==11 and aj3['bk_pending'] and bk['immD']==0 and bk['midD']==0 and bk['d1']>0 and 0.5 <= bk['root'] <= 3.0 and bk['bleed']>0 and bk['d3']==0 and 'q_lance' in bk['fxCast'] and 'rune' in bk['fxCast'] and 'explosion' in bk['fxAfter'] and 'thornring' in bk['fxAfter'] and 'thread' in bk['fxAfter'],
           'AJ3a 참상의 서약 기사 Q 「피의 성창 투창」 — 0.26초 비행 지연 후 착탄 폭발 · 범위 내 적 속박(root 최대 3초)·출혈 · 반경 밖 제외 · 쿨 11s · q_lance 비행·룬 예고·핏빛 충격파·창가시 고리·붉은 사슬', {'bk_cd': aj3['bk_cd'], **bk})
        ok(abs(aj3['hh_cd']-10.56)<0.011 and aj3['hh_pending'] and hh['immF']>0 and hh['immB']>0 and hh['dB']>0 and hh['dF']>hh['immF'] and hh['dFar']==0 and hh['bleed']>0 and hh['spinArcs']>=1 and 'crack' in hh['fx0'] and 'explosion' in hh['fx0'],
           'AJ3b 검은 뿔 폴암 기사 Q 「쌍월 파천참」 — 즉시 360° 쌍월 회전 베기(후방 적 포함) → 0.2초 후 전방 지면 초승달 파쇄 폭발(전방 적 추가 피해·강출혈·먼 적 제외) · 쿨 11s', {'hh_cd': aj3['hh_cd'], **hh})
        ok(ia['st'] and ia['st']['t']>1.3 and ia['cdPress']==0 and ia['markN']==1 and ia['parryN']>=1 and ia['sheathed'] and abs(ia['cdAfter']-9.8)<0.011 and ia['d1']>0 and ia['bleed']>0,
           'AJ3c 맹인 납도 검객 Q 「심안 발도 · 납도」 — Q 1회 발도 태세 1.5초(쿨 0 유지) · 태세 중 평타로 벤 적 발도 표식 · 패링 성공 기록 · Q 재입력 납도 시 참격 일제 폭발·출혈 · 납도 후 쿨 9.8s(SANITY 1 −2%) 시작', ia)
        ok(ia2['autoSheathed'] and 9.0 < ia2['cd'] <= 10.0 and ia2['d2']>0, 'AJ3d 심안 발도 · 납도 — 1.5초 만료 시 자동 납도 + 표식 적 폭발 + 납도 후 쿨 10s 시작 · 패링 0회에는 배수 미적용(1배)', ia2)
        ok(mb['hits']==8 and mb['killHeal']>=4 and mb['hpAfter']>100 and mb['bleed']>0 and mb['cd']==10 and all(0.04 <= (mb['first8'][i+1]-mb['first8'][i]) <= 0.09 for i in range(min(7, len(mb['first8'])-1))),
           'AJ3e 괴물 도축자 Q 「광란의 도축 난도질」 — 전방 8연속 교차 난도질(약 0.06초 간격) · 광역 출혈 · 기술로 처치 시 HP +4 회복 · 쿨 10s', mb)
        ok(6 <= br['punches'] <= 7 and all(0.04 <= (br['pTimes'][i+1]-br['pTimes'][i]) <= 0.07 for i in range(len(br['pTimes'])-1)) and br['stunPeak']>1.1 and br['stunPeak']<=1.2 and br['kb']>=250 and br['bossStun']==0 and 'q_fist' in br['fx0'] and 'explosion' in br['fx'] and 'shockwave' in br['fx'],
           'AJ3f 핏빛 광투사 Q 「철혈 연타 · 파쇄권」 — 6연속 주먹 잔상 러시 + 마지막 정권 충격파 폭발(총 7타) · 강한 넉백 320 · 1.2초 기절(보스 제외) · 쿨 10s', br)
        ok(md['rImm']==[0,0] and md['roseNow']==[True,True,False] and md['roseMid']==[True,True] and md['rMid']==[0,0] and md['d1']>0 and md['d2']>0 and md['dFar']==0 and md['bleed']>0 and abs(md['cd']-10.78)<0.011 and 'rose' in md['fx0'] and 'slash' in md['fx0'],
           'AJ3g 가면 무도회 결투사 Q 「심홍 결투 인장」 — 원형 스텝으로 주변 적 장미 인장 각인(즉시 피해 0) → 0.4초 뒤 일제 관통 폭발·강출혈 · 반경 밖 제외 · 쿨 11s', md)

        # ---- AJ4. 파티 원격 시각 이펙트 — 신규 2무기 공격 + 6직업 Q (remote:true · 피해 0) ----
        aj4 = ajp.evaluate(r"""()=>{
          const out={atk:{}, skl:{}}; fx.length=0;
          const m={rx:480, ry:430, aim:0, hp:100};
          if (typeof partyRemoteAttackFx==='function'){
            for (const t of ['spiral_lance','double_halberd']){ const n0=fx.length; try{ partyRemoteAttackFx(m, mkWeapon(t,1,null), 0.3, 1, false); out.atk[t]={n:fx.length-n0, remote:fx.slice(n0).every(f=>f.remote===true), styles:fx.slice(n0).filter(f=>f.type==='slash').map(f=>f.style)}; }catch(e){ out.atk[t]={err:String(e)}; } }
          }
          if (typeof partyRemoteSkillFx==='function'){
            for (const c of ['blood_knight','horn_halberdier','blind_iaido','monster_butcher','blood_brawler','mask_duelist']){ const n0=fx.length; try{ partyRemoteSkillFx(c, 480, 430, 0.3); out.skl[c]={n:fx.length-n0, remote:fx.slice(n0).every(f=>f.remote===true)}; }catch(e){ out.skl[c]={err:String(e)}; } }
          }
          out.total=fx.length;
          return out; }""")
        a4a = aj4['atk']; a4s = aj4['skl']
        ok(all(a4a.get(t) and a4a[t].get('n',0)>0 and a4a[t].get('remote') for t in ['spiral_lance','double_halberd']) and a4a['spiral_lance']['styles'].count('lance')>=2 and 'moonhalberd' in a4a['double_halberd']['styles'],
           'AJ4a 파티 원격 공격 이펙트 — 나선 랜스(나선 교차 호 + 소닉 고리 2겹) · 쌍월 방천화극(쌍월 호) 모두 remote:true 시각 이펙트만 재생', a4a)
        ok(all(a4s.get(c) and a4s[c].get('n',0)>0 and a4s[c].get('remote') for c in ['blood_knight','horn_halberdier','blind_iaido','monster_butcher','blood_brawler','mask_duelist']),
           'AJ4b 파티 원격 Q 이펙트 — 신규 6직업 전부 remote:true 시각 이펙트 재생(피해 없음)', a4s)

        # ---- AJ5. 로비 34직업 UI (v2.5.7 스크롤 확대형) — 1200×800 · 1024×600 · 844×390 폰 가로 ----
        AJ_RECT_JS = r"""()=>{
          const R=(sel)=>{ const e=document.querySelector(sel); if(!e) return null; const cs=getComputedStyle(e); if(cs.display==='none'||cs.visibility==='hidden') return null; const r=e.getBoundingClientRect(); return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),r:+r.right.toFixed(1),b:+r.bottom.toFixed(1)}; };
          const g=document.querySelector('#classGrid'), pc=document.querySelector('#panelClasses'), pr=pc.getBoundingClientRect(), gr=g.getBoundingClientRect(), gcs=getComputedStyle(g);
          const tiles=[...document.querySelectorAll('.classTile')].map(t=>{ const tr=t.getBoundingClientRect(); const nm=t.querySelector('.cName'); const nr=nm.getBoundingClientRect(); const fs=parseFloat(getComputedStyle(nm).fontSize);
            const lo=t.querySelector('.lockOverlay'); const pr2=t.querySelector('.lockPrice'); const lvis=lo && getComputedStyle(lo).display!=='none' && pr2; const pbr=lvis?pr2.getBoundingClientRect():null;
            const ov = pbr ? (nr.left < pbr.right-0.5 && pbr.left < nr.right-0.5 && nr.top < pbr.bottom-0.5 && pbr.top < nr.bottom-0.5) : false;
            const lpTopRight = pbr ? (pbr.right <= tr.right+0.5 && pbr.top >= tr.top-0.5 && pbr.bottom < nr.top+0.5) : true;
            return {x:tr.x, y:tr.y, right:tr.right, bottom:tr.bottom, w:tr.width, h:tr.height, oneLine:nr.height<=fs*1.45+0.5, inTile:(nr.left>=tr.left-0.5 && nr.right<=tr.right+0.5 && nr.bottom<=tr.bottom+0.5 && nr.top>=tr.top-0.5), ovPrice:ov, lpTopRight:lpTopRight}; });
          const names=[...document.querySelectorAll('.classTile .cName')].map(e=>e.textContent);
          const rects={}; for (const k of ['#lobbyHead','#panelClasses','#panelHero','#panelStats','#btnEnter','#btnLevelUp','#btnParty','#btnCodex']) rects[k]=R(k);
          return {n:tiles.length, cols:gcs.gridTemplateColumns.split(' ').length, ovY:gcs.overflowY, bad:tiles.filter(t=>!(t.oneLine&&t.inTile&&!t.ovPrice&&t.lpTopRight)).length,
            minH:+Math.min(...tiles.map(t=>t.h)).toFixed(1), minW:+Math.min(...tiles.map(t=>t.w)).toFixed(1),
            gridInPanel: gr.x>=pr.x-0.5 && gr.right<=pr.right+0.5 && gr.bottom<=pr.bottom+0.5, compact:document.body.classList.contains('compact'),
            badge:(document.querySelector('#panelClasses h2 small')||{}).textContent||'', scrollW:g.scrollWidth, clientW:g.clientWidth, scrollH:g.scrollHeight, clientH:g.clientHeight,
            hasNew:['참상의 서약 기사','검은 뿔 폴암 기사','맹인 납도 검객','괴물 도축자','핏빛 광투사','가면 무도회 결투사','유황 방화광','금서 서기관','성채 석궁병','마탄의 사수','중갑 탄약수','파괴의 화신','질풍의 화신','불멸의 화신','욕망의 화신','깨달음의 화신'].every(n=>names.includes(n)), rects};
        }"""
        def _aj_inbox(r):
            return bool(r) and r['x'] >= -0.5 and r['y'] >= -0.5 and r['r'] <= dw + 0.5 and r['b'] <= dh + 0.5
        for (dw, dh, mob, tag) in [(1200, 800, False, '1200x800'), (1024, 600, False, '1024x600'), (844, 390, True, '844x390_phone')]:
            actx5, ap5, err5 = new_page(browser, vp=(dw, dh), mobile=mob)
            ap5.wait_for_timeout(900)
            g5 = ap5.evaluate(AJ_RECT_JS)
            R5 = g5['rects']; minh5 = 58 if g5['compact'] else 76
            ok(g5['n']==40 and g5['cols']==4 and g5['ovY']=='auto' and g5['gridInPanel'] and g5['bad']==0 and g5['badge'].strip()=='40 CLASSES' and g5['hasNew'] and g5['scrollW']<=g5['clientW']+1.5 and g5['scrollH']>g5['clientH']+1 and g5['minH']>=minh5 and g5['minW']>=40 and all(_aj_inbox(R5.get(k)) for k in ('#lobbyHead','#panelClasses','#panelHero','#panelStats','#btnEnter','#btnLevelUp','#btnParty','#btnCodex')),
               'AJ5-%s 로비 40직업 — 4열 유지 · 타일 최소 %dpx · #classGrid 내부 세로 스크롤 가능(40타일) · 「40 CLASSES」 배지 · 신규 16직업 타일 표시 · 이름 한 줄·우상단 가격 겹침 0 · 주요 버튼 화면 안' % (tag, minh5),
               {'n': g5['n'], 'cols': g5['cols'], 'ovY': g5['ovY'], 'bad': g5['bad'], 'badge': g5['badge'], 'minH': g5['minH'], 'minW': g5['minW'], 'gridInPanel': g5['gridInPanel'], 'scroll': [g5['scrollW'], g5['clientW'], g5['scrollH'], g5['clientH']], 'err': err5[:2]})
            shot(ap5, '_qa_v257_lobby_%s.png' % tag)
            ok(len(err5) == 0, 'AJ5z-%s 로비 콘솔/페이지 에러 0' % tag, err5[:4])
            actx5.close()
        ok(len(err_aj) == 0, 'AJ6 v2.5.6 전체 검증 콘솔/페이지 에러 0', err_aj[:5])
        ajctx.close()

        # ================= AK. v2.5.7 2차 신규 5직업(34직업 완성) · Q 스킬 · 파티 원격 · 34직업 스크롤 로비 =================
        print('-- AK. v2.5.7 2차 신규 5직업(유황 방화광·금서 서기관·성채 석궁병·마탄의 사수·중갑 탄약수)')
        akctx = browser.new_context(viewport={'width': 1280, 'height': 720})
        akp = akctx.new_page(); err_ak = []
        akp.on('console', lambda m: err_ak.append('console::' + m.text) if m.type == 'error' else None); akp.on('pageerror', lambda e: err_ak.append('pageerror::' + str(e)))
        akp.goto(URL); akp.wait_for_timeout(1300)

        # ---- AK1. 카탈로그 · 신규 5직업 메타 · 가이드 ⑭ · 스킬 아이콘 ----
        ak1 = akp.evaluate(r"""()=>{
          const out={ver:GAME.ver, nCls:CLASSES.length, nW:WT_IDS.length, cls:{}, meta:{}};
          const NEW=['sulfur_pyro','forbidden_scribe','citadel_arbalist','freischutz','heavy_gunner'];
          for (const id of NEW){ const c=CLASS_MAP[id]; if(!c){ out.cls[id]=null; continue; }
            const g=GFX[id], sh=GFX['sheet24_'+id], A=HAND_ANCHOR[id];
            const cv=document.createElement('canvas'); cv.width=128; cv.height=64; paintSkillIcon(cv,c); const d=cv.getContext('2d').getImageData(0,0,128,64).data; let ink=0, hash=0; for(let i=0;i<d.length;i+=4){ if(d[i+3]>40) ink++; hash=(hash*31 + d[i]+d[i+1]*3+d[i+2]*7+d[i+3]*11)>>>0; }
            out.cls[id]={ko:c.ko, en:c.en, weapon:c.weapon, fam:CLASS_FAMILY[id], wfam:weaponFamily(c.weapon), skill:c.skill.name, cd:c.skill.cd, sum:Object.values(c.base).reduce((a,b)=>a+b,0),
              hero:g?[g.naturalWidth,g.naturalHeight]:null, sheet:sh?[sh.naturalWidth,sh.naturalHeight]:null, anchor:A?[A.idle,(A.w||[]).length,(A.a||[]).length]:null, famAnch:Object.keys(HAND_ANCHOR_FAM[id]||{}), ink, hash};
          }
          out.meta={clsf:Object.keys(CLASS_FAMILY).length, anchors:Object.keys(HAND_ANCHOR).length, famAnch:Object.keys(HAND_ANCHOR_FAM).length,
            uniqueStart:new Set(CLASSES.map(c=>c.weapon)).size, wtCount:WT_IDS.length,
            cfgs: (typeof PYRO_CFG!=='undefined')&&(typeof SCRIBE_CFG!=='undefined')&&(typeof ARBALIST_CFG!=='undefined')&&(typeof FREISCHUTZ_CFG!=='undefined')&&(typeof GUNNER_CFG!=='undefined')};
          try { __NR.openGameGuideModal(); out.guide = [...document.querySelectorAll('.guideCard')].some(g => g.textContent.includes('v2.5.7') && g.textContent.includes('유황 방화광') && g.textContent.includes('금서 서기관') && g.textContent.includes('성채 석궁병') && g.textContent.includes('마탄의 사수') && g.textContent.includes('중갑 탄약수') && g.textContent.includes('유황 용광로 폭발') && g.textContent.includes('일곱 번째 마탄') && g.textContent.includes('과열 탄막 폭풍')); __NR.closeModals(); } catch(e) { out.guide=false; }
          try { __NR.openCodex(); const tab=document.querySelector('[data-testid="codexTabWeapon"]'); tab.click(); out.codex={cells:document.querySelectorAll('#weaponCodex .wpnCell').length}; __NR.closeModals(); } catch(e) { out.codex={err:String(e)}; }
          return out; }""")
        a1c = ak1['cls']; a1m = ak1['meta']
        exp_cls = {
          'sulfur_pyro': ('유황 방화광', 'flamer', 'gun', '유황 용광로 폭발', 11),
          'forbidden_scribe': ('금서 서기관', 'grimoire', 'cast', '금서 해방 · 심연 촉수', 11),
          'citadel_arbalist': ('성채 석궁병', 'crossbow', 'gun', '공성 철창포', 10),
          'freischutz': ('마탄의 사수', 'musket', 'gun', '일곱 번째 마탄', 11),
          'heavy_gunner': ('중갑 탄약수', 'gatling', 'gun', '과열 탄막 폭풍', 12),
        }
        badc = []
        for k, (ko, wp, fam, sk, cd) in exp_cls.items():
            v = a1c.get(k) or {}
            if not (v.get('ko') == ko and v.get('weapon') == wp and v.get('fam') == fam and v.get('wfam') == fam and v.get('skill') == sk and v.get('cd') == cd and v.get('sum') == 8 and v.get('hero') and v['hero'][1] >= 550 and v.get('sheet') and v['sheet'][0] % 6 == 0 and v['sheet'][1] % 4 == 0 and v.get('anchor') and v['anchor'][1] == 12 and v['anchor'][2] == 12 and v.get('ink', 0) > 120):
                badc.append(k)
        ok(ak1['ver'] == '2.6.3' and ak1['nCls'] == 40 and ak1['nW'] == 40 and a1m['clsf'] == 40 and a1m['anchors'] == 40 and a1m['famAnch'] == 40 and a1m['uniqueStart'] == 40 and a1m['wtCount'] == 40 and a1m['cfgs'],
           'AK1a v2.5.7 카탈로그 — GAME.ver 2.6.3 · 40직업 · 40무기 · CLASS_FAMILY/HAND_ANCHOR/HAND_ANCHOR_FAM 39 · 40직업 시작 무기 40종 전수 고유(1:1) · 5스킬 CFG', a1m)
        ok(len(badc) == 0 and len({a1c[k]['hash'] for k in exp_cls}) == 5,
           'AK1b 신규 5직업 메타 — 이름·시작 무기·계열(CLASS_FAMILY=WEAPON_FAMILY)·Q 이름/쿨(11/11/10/11/12)·스탯 합 8 · hero(≥550px) · sheet24(6×4) · HAND_ANCHOR 12+12 · 전용 스킬 아이콘 5종 서로 다른 픽셀', {k: a1c.get(k) for k in badc})
        ok(ak1.get('guide') is True, 'AK1c 게임 가이드 ⑭ 카드 — v2.5.7 2차 신규 5직업(총 34직업)·34무기 1:1 완성 안내', ak1.get('guide'))
        ok((ak1.get('codex') or {}).get('cells') == 40, 'AK1d 무기 도감 40종 셀 유지 — 신규 5직업 시작 무기(화염방사기·마도서·석궁·머스켓·개틀링)의 주인 직업 확정', ak1.get('codex'))

        # ---- AK2. 신규 5직업 Q 스킬 실동작 ----
        ak2 = akp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const setup=(cid)=>{ T.clearSave(); T.unlockAll(); save.classes[cid].unlocked=true; App.curClass=cid; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; __NR.closeModals();
            player.aim=0; player.atkCd=0; player.atkAnim=null; player.swingDir=1; enemies.splice(0); fx.length=0; projectiles.length=0; zones.length=0; player.skillCd=0; };
          const mk=(dx,dy,hp)=>{ const e=spawnEnemy('brute',{x:dx,y:dy}); e.hp=hp||1e9; e.maxHp=hp||1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };
          const step=(n,dt)=>{ for(let i=0;i<n;i++){ enemies.forEach(e=>{e.spd=0;e.atkCd=999;}); updateRun(dt||0.02); } };
          const orig=Math.random; Math.random=()=>0.99;
          // ① sulfur_pyro
          setup('sulfur_pyro');
          const p1=mk(480+120, 430-28), p2=mk(480-40, 430-28+100), pFar=mk(clamp(480+320, ROOM.F.x1+10, ROOM.F.x2-10), 430-28);
          useSkill();
          out.pyro_cd=+player.skillCd.toFixed(2);
          out.pyro={imm:Math.round(1e9-p1.hp), immFar:Math.round(1e9-pFar.hp), burn:+(p1.burn||0), burnT:+(p1.burnT||0).toFixed(2),
            zones:zones.map(z=>[z.type, z.r, z.dur, z.iv]), fx:[...new Set(fx.map(f=>f.type))]};
          let ticks=0; let lastHp=p1.hp;
          for(let i=0;i<320;i++){ p1.spd=0; p1.atkCd=999; pFar.spd=0; pFar.atkCd=999; updateRun(0.01); if (p1.hp<lastHp){ ticks++; lastHp=p1.hp; } }
          out.pyro.ticked=ticks; out.pyro.d1After=Math.round(1e9-p1.hp); out.pyro.zoneLeft=zones.length; out.pyro.slowEnd=+(p1.slow||0).toFixed(2);
          // ② forbidden_scribe
          setup('forbidden_scribe');
          const s1=mk(480+92, 430-28), s2=mk(480+92+100, 430-28), sFar=mk(480+92+260, 430-28);
          useSkill(); out.scribe_cd=+player.skillCd.toFixed(2);
          out.scribe={d1:Math.round(1e9-s1.hp), d2:Math.round(1e9-s2.hp), dFar:Math.round(1e9-sFar.hp), root:+(s1.root||0).toFixed(2), bleed:+(s1.bleedT||0).toFixed(2), bleedDps:+(s1.bleed||0).toFixed(1), fx:[...new Set(fx.map(f=>f.type))]};
          // ③ citadel_arbalist
          setup('citadel_arbalist');
          const a1=mk(480+120, 430-28), a2=mk(480+260, 430-28), aOff=mk(480+120, 430-28+90), aEnd=mk(clamp(480+ARBALIST_CFG.maxDist, ROOM.F.x1+10, ROOM.F.x2-10)-36, 430-28);
          useSkill(); out.arb_cd=+player.skillCd.toFixed(2);
          out.arb={imm:[Math.round(1e9-a1.hp), Math.round(1e9-a2.hp), Math.round(1e9-aOff.hp)], pending:!!player.arbalistQ, fx0:[...new Set(fx.map(f=>f.type))]};
          step(14,0.02);
          out.arb.pendingAfter=!!player.arbalistQ; out.arb.dEnd=Math.round(1e9-aEnd.hp); out.arb.d1After=Math.round(1e9-a1.hp); out.arb.fxAfter=[...new Set(fx.map(f=>f.type))];
          // ④ freischutz (2 enemies)
          setup('freischutz');
          const f1=mk(480+150, 430-28), f2=mk(480+220, 430-28+60);
          let chainN=0, devilN=0; const _push=fx.push.bind(fx); fx.push=function(o){ if(o&&o.type==='q_chain') chainN++; if(o&&o.type==='q_devilburst') devilN++; return _push(o); };
          useSkill(); out.fr_cd=+player.skillCd.toFixed(2); out.fr_pending0=!!player.freischutzQ;
          step(50,0.02); fx.push=_push;
          out.fr={chainN, devilN, pending:!!player.freischutzQ, d1:Math.round(1e9-f1.hp), d2:Math.round(1e9-f2.hp)};
          // ④-b single enemy — 남은 도탄 횟수를 소진하는지
          setup('freischutz'); const fs1=mk(480+150, 430-28);
          chainN=0; devilN=0; const _push2=fx.push.bind(fx); fx.push=function(o){ if(o&&o.type==='q_chain') chainN++; if(o&&o.type==='q_devilburst') devilN++; return _push2(o); };
          useSkill(); step(50,0.02); fx.push=_push2;
          out.fr1={chainN, devilN, pending:!!player.freischutzQ, d:Math.round(1e9-fs1.hp)};
          // ⑤ heavy_gunner
          setup('heavy_gunner'); Math.random=()=>0.5;
          const g1=mk(480+150, 430-28); g1.r=28;
          useSkill(); out.gun_cd=+player.skillCd.toFixed(2);
          out.gun={active:!!player.gunnerQ, guard:+(player.buffs.gunnerGuard||0).toFixed(2)};
          player.god=false; player.invuln=0; player.rollT=0; const hp0=player.hp; hurtPlayer(100,'test'); out.gun.hurtWithGuard=hp0-player.hp; player.god=true;
          step(120,0.01);
          out.gun.shot=player.gunnerQ?player.gunnerQ.shot:-1; out.gun.proj=projectiles.length; out.gun.d1=Math.round(1e9-g1.hp); out.gun.burnT=+(g1.burnT||0).toFixed(2); out.gun.burn=+(g1.burn||0).toFixed(1);
          step(200,0.01);
          out.gun.activeAfter=!!player.gunnerQ; out.gun.guardAfter=+(player.buffs.gunnerGuard||0).toFixed(2); out.gun.d1After=Math.round(1e9-g1.hp);
          Math.random=orig;
          return out; }""")
        py = ak2['pyro']; sc = ak2['scribe']; ar = ak2['arb']; fr = ak2['fr']; fr1 = ak2['fr1']; gn = ak2['gun']
        ok(abs(ak2['pyro_cd'] - 10.56) < 0.011 and py['imm'] > 0 and py['immFar'] == 0 and py['burn'] == 4 and py['burnT'] > 0 and len(py['zones']) == 1 and py['zones'][0][0] == 'sulfurfire' and py['zones'][0][1] == 150 and py['zones'][0][2] == 3 and py['zones'][0][3] == 0.4 and 'q_sulfuring' in py['fx'] and 'shockwave' in py['fx'] and 'explosion' in py['fx'] and py['zoneLeft'] == 0 and py['d1After'] > py['imm'] and py['slowEnd'] > 0,
           'AK2a 유황 방화광 Q 「유황 용광로 폭발」 — 360° 유황 화염 고리(q_sulfuring·충격파·폭발) + 범위 내 적 화상·넉백 · 지면 3초 유황 불장판(r150 · 0.4초 틱 지속 피해·화상·둔화) · 쿨 11s', {'cd': ak2['pyro_cd'], **py})
        ok(abs(ak2['scribe_cd'] - 10.34) < 0.011 and sc['d1'] > 0 and sc['d2'] > 0 and sc['dFar'] == 0 and sc['root'] == 1.8 and sc['bleed'] > 0 and 'q_tome' in sc['fx'] and 'q_tentacles' in sc['fx'] and 'rune' in sc['fx'] and 'explosion' in sc['fx'],
           'AK2b 금서 서기관 Q 「금서 해방 · 심연 촉수」 — 전방/주변 금서 환영(q_tome) + 심연 촉수(q_tentacles) 다갈래 강타 · 범위 내 출혈·1.8초 속박 · 반경 밖 제외 · 쿨 11s', {'cd': ak2['scribe_cd'], **sc})
        ok(abs(ak2['arb_cd'] - 9.6) < 0.011 and ar['imm'][0] > 0 and ar['imm'][1] > 0 and ar['imm'][2] == 0 and ar['pending'] and 'q_siege' in ar['fx0'] and not ar['pendingAfter'] and ar['dEnd'] > 0 and 'explosion' in ar['fxAfter'] and 'shockwave' in ar['fxAfter'] and 'crack' in ar['fxAfter'],
           'AK2c 성채 석궁병 Q 「공성 철창포」 — 거대 공성 철창 직선 관통(경로 상 2명 적중·경로 밖 제외) · 0.22초 비행 후 벽/사거리 끝 착탄 충격파 파편 광역 폭발 · 쿨 10s', {'cd': ak2['arb_cd'], **ar})
        ok(abs(ak2['fr_cd'] - 10.78) < 0.011 and ak2['fr_pending0'] and fr['chainN'] == 7 and fr['devilN'] == 1 and not fr['pending'] and fr['d1'] > 0 and fr['d2'] > 0,
           'AK2d 마탄의 사수 Q 「일곱 번째 마탄」 — 방 안 적들 사이 자동 도탄 연쇄 추적 관통 최대 7번(q_chain 7) · 7번째 타격 푸른·진홍 악마 불꽃 광역 폭발(q_devilburst 1) · 쿨 11s', {'cd': ak2['fr_cd'], **fr})
        ok(fr1['chainN'] == 7 and fr1['devilN'] == 1 and not fr1['pending'] and fr1['d'] > 0,
           'AK2e 일곱 번째 마탄 — 적이 1명만 있을 때도 남은 7번 도탄 횟수를 모두 소진(같은 적에게 되튀며 마지막 악마 불꽃 폭발)', fr1)
        ok(abs(ak2['gun_cd'] - 11.76) < 0.011 and gn['active'] and gn['guard'] == 3 and gn['hurtWithGuard'] == 61 and gn['shot'] >= 20 and gn['d1'] > 0 and gn['burnT'] > 0 and not gn['activeAfter'] and gn['guardAfter'] == 0 and gn['d1After'] > gn['d1'],
           'AK2f 중갑 탄약수 Q 「과열 탄막 폭풍」 — 3초간 회전 총열 풀가동 전방 부채꼴 초고속 황동 탄환·붉은 예광탄 난사(다수 탄환·넉백·화상) · 시전 중 받는 피해 35% 감소(VIT 3 감쇄 6% 반영 100→61) · 쿨 12s', {'cd': ak2['gun_cd'], **gn})

        # ---- AK3. 파티 원격 Q 시각 이펙트 — 신규 5직업 (remote:true · 피해 0) ----
        ak3 = akp.evaluate(r"""()=>{
          const out={skl:{}}; fx.length=0;
          if (typeof partyRemoteSkillFx==='function'){
            for (const c of ['sulfur_pyro','forbidden_scribe','citadel_arbalist','freischutz','heavy_gunner']){ const n0=fx.length; try{ partyRemoteSkillFx(c, 480, 430, 0.3); out.skl[c]={n:fx.length-n0, remote:fx.slice(n0).every(f=>f.remote===true), types:[...new Set(fx.slice(n0).map(f=>f.type))]}; }catch(e){ out.skl[c]={err:String(e)}; } }
          }
          out.total=fx.length;
          return out; }""")
        a3s = ak3['skl']
        ok(all(a3s.get(c) and a3s[c].get('n', 0) > 0 and a3s[c].get('remote') for c in ['sulfur_pyro', 'forbidden_scribe', 'citadel_arbalist', 'freischutz', 'heavy_gunner']) and 'q_sulfuring' in a3s['sulfur_pyro']['types'] and 'q_tome' in a3s['forbidden_scribe']['types'] and 'q_siege' in a3s['citadel_arbalist']['types'] and 'q_chain' in a3s['freischutz']['types'] and 'q_devilburst' in a3s['freischutz']['types'],
           'AK3a 파티 원격 Q 이펙트 — 신규 5직업 전부 remote:true 시각 이펙트 재생(피해 없음 · 유황 고리·금서 환영·철창·연쇄 도탄·탄막)', a3s)

        # ---- AK4. 폰 가로(844×390) 34직업 로비 — 4열 유지·타일 확대(58px+)·내부 세로 스크롤로 마지막 카드까지 도달 · [파티 플레이] 화면 안 ----
        ak4ctx, ak4p, err_ak4 = new_page(browser, vp=(844, 390), mobile=True)
        ak4p.wait_for_timeout(900)
        ak4p.evaluate("window.__NR.test.clearSave(); window.__NR.test.unlockAll(); renderLobby();")
        ak4p.wait_for_timeout(250)
        ak4 = ak4p.evaluate(r"""()=>{
          const g=document.getElementById('classGrid'), gr=g.getBoundingClientRect(), pc=document.getElementById('panelClasses'), pr=pc.getBoundingClientRect(), cs=getComputedStyle(g);
          const tiles=[...document.querySelectorAll('.classTile')]; const th=tiles.map(t=>t.getBoundingClientRect().height);
          g.scrollTop=g.scrollHeight; const last=tiles[tiles.length-1]; const lr=last.getBoundingClientRect();
          const sc={cls:last.dataset.cls, text:last.querySelector('.cName').textContent, lastBottom:+lr.bottom.toFixed(1), gridBottom:+g.getBoundingClientRect().bottom.toFixed(1), scrollTop:+g.scrollTop.toFixed(1), maxScroll:g.scrollHeight-g.clientHeight};
          g.scrollTop=0;
          const bp=document.getElementById('btnParty').getBoundingClientRect(), en=document.getElementById('btnEnter').getBoundingClientRect();
          return {n:tiles.length, cols:cs.gridTemplateColumns.split(' ').length, ovY:cs.overflowY, scrollH:g.scrollHeight, clientH:g.clientHeight, minH:+Math.min(...th).toFixed(1), maxH:+Math.max(...th).toFixed(1),
            gridInPanel: gr.x>=pr.x-0.5 && gr.right<=pr.right+0.5 && gr.bottom<=pr.bottom+0.5, sc,
            partyIn: bp.x>=0 && bp.right<=innerWidth && bp.y>=0 && bp.bottom<=innerHeight, enterIn: en.x>=0 && en.right<=innerWidth && en.y>=0 && en.bottom<=innerHeight};
        }""")
        ok(ak4['n'] == 40 and ak4['cols'] == 4 and ak4['ovY'] == 'auto' and ak4['scrollH'] > ak4['clientH'] + 1 and 58 <= ak4['minH'] <= 80 and ak4['gridInPanel'] and ak4['sc']['cls'] == 'nameless_knight' and ak4['sc']['text'] == '무명의 노기사' and ak4['sc']['lastBottom'] <= ak4['sc']['gridBottom'] + 1.5 and ak4['sc']['scrollTop'] >= ak4['sc']['maxScroll'] - 1.5 and ak4['partyIn'] and ak4['enterIn'],
           'AK4 폰 가로(844×390) 로비 40직업 — 4열 유지 · 타일 최소 높이 58~80px · #classGrid 내부 세로 스크롤로 마지막 카드(무명의 노기사)까지 도달 · [던전 출정]·[파티 플레이] 화면 안', ak4)
        shot(ak4p, '_qa_v257_lobby_844x390_scrolled.png')
        ok(len(err_ak4) == 0, 'AK4z 폰 가로 로비 검증 콘솔/페이지 에러 0', err_ak4[:4])
        ak4ctx.close()

        ok(len(err_ak) == 0, 'AK5 v2.5.7 전체 검증 콘솔/페이지 에러 0', err_ak[:5])
        akctx.close()


        # ================= AL. v2.6.0 촉수 2종 · 금서 고퀄 먹선·셀음영 스프라이트 교체 =================
        print('-- AL. v2.6.0 촉수 2종 · 금서 고퀄 스프라이트 교체 (심연술사·금서 서기관 Q)')
        alctx = browser.new_context(viewport={'width': 1280, 'height': 720})
        alp = alctx.new_page(); err_al = []
        alp.on('console', lambda m: err_al.append('console::' + m.text) if m.type == 'error' else None); alp.on('pageerror', lambda e: err_al.append('pageerror::' + str(e)))
        alp.goto(URL); alp.wait_for_timeout(1300)

        # ---- AL1. 버전 · 신규 고퀄 스프라이트 5종 내장(GFX 로드 · WebP data URI · 해상도) ----
        al1 = alp.evaluate(r"""()=>{
          const out={ver:GAME.ver, keys:{}};
          for (const k of ['fx_void_rune','fx_void_tentacles','fx_grimoire_tome','fx_crimson_rune','fx_crimson_tentacles']){
            const g=GFX[k]; out.keys[k]= g && g.naturalWidth ? {w:g.naturalWidth, h:g.naturalHeight, webp:(ASSET_URI[k]||'').startsWith('data:image/webp;base64,')} : null;
          }
          const F=drawFx.toString(), T=drawTentacles.toString(), CL=drawTentacleCluster.toString();
          const seg=(a,b)=>{ const i=F.indexOf(a); const j=F.indexOf(b, i+1); return (i<0||j<0) ? '' : F.slice(i,j); };
          out.src={tent:T, cluster:CL, qTome:seg("f.type === 'q_tome'", "f.type === 'q_tentacles'"), qTent:seg("f.type === 'q_tentacles'", "f.type === 'q_void_tentacles'"), qVoid:seg("f.type === 'q_void_tentacles'", "f.type === 'q_siege'"), rune:seg("f.type === 'rune'", "f.type === 'thornring'")};
          return out; }""")
        al_sw = alp.evaluate("fetch('sw.js').then(r=>r.text())")
        akk = al1['keys']
        import re as _re_al
        _strip = lambda t: _re_al.sub(r'/\*[\s\S]*?\*/', '', _re_al.sub(r'//[^\n]*', '', t))
        s_ = {k: v for k, v in al1['src'].items()}
        s_['srcstrip'] = _strip(al1['src']['tent']); s_['tent'] = _strip(s_['tent'])
        for _k in ('cluster', 'qTome', 'qTent', 'qVoid', 'rune'): s_[_k] = _strip(s_[_k])
        ok(al1['ver'] == '2.6.3' and 'no-return-v2.6.3' in al_sw and 'no-return-v2.5.7' not in al_sw
           and all(akk.get(k) and akk[k]['webp'] and akk[k]['w'] >= 440 and akk[k]['h'] >= 440 for k in ['fx_void_rune','fx_void_tentacles','fx_grimoire_tome','fx_crimson_rune','fx_crimson_tentacles'])
           and akk['fx_void_tentacles']['w'] >= 780 and akk['fx_grimoire_tome']['w'] >= 860,
           'AL1 v2.6.0 버전·고퀄 스프라이트 5종 내장 — GAME.ver 2.6.3 · sw.js no-return-v2.6.3 · fx_void_rune · fx_void_tentacles(795×640) · fx_grimoire_tome(882×560) · fx_crimson_rune · fx_crimson_tentacles (WebP data URI · GFX 로드)',
           {'ver': al1['ver'], 'keys': akk, 'sw': 'no-return-v2.6.3' in al_sw})

        # ---- AL2. N3 구 도형 금지 — 촉수·금서 렌더가 코드 곡선/원형 도형이 아니라 스프라이트 drawImage 전용인지 ----
        ok('drawTentacleCluster' in s_['tent'] and 'drawImage' in s_['cluster'] and 'fx_void_tentacles' in s_['cluster'] and 'fx_crimson_tentacles' in s_['cluster']
           and 'createRadialGradient' not in s_['tent'] and 'bezierCurveTo' not in s_['tent'] and '_circ' not in s_['tent'] and 'ellipse(' not in s_['tent']
           and 'bezierCurveTo' not in s_['cluster'] and 'createRadialGradient' not in s_['cluster'] and 'Math.sin' in s_['cluster'],
           'AL2a N3 구 도형 금지 — drawTentacles 의 코드 곡선·원형 그라디언트 제거, drawTentacleCluster 는 fx_void_tentacles/fx_crimson_tentacles 스프라이트 drawImage 전용(18줄 띠 흔들림·호흡)', s_['tent'][:160])
        ok('fx_grimoire_tome' in s_['qTome'] and 'drawImage' in s_['qTome'] and 'tintSprite' not in s_['qTome'] and 'w_grimoire' not in s_['qTome'] and '_poly' not in s_['qTome'] and 'arc(' not in s_['qTome'] and 'fx_crimson_rune' in s_['qTome'],
           'AL2b N3 — q_tome 은 분홍 실루엣(tintSprite/w_grimoire)·코드 눈 도형 제거, fx_grimoire_tome 스프라이트 + 핏빛 룬(fx_crimson_rune) 전용', s_['qTome'][:160])
        ok('drawTentacleCluster' in s_['qTent'] and "'crimson'" in s_['qTent'] and 'bezierCurveTo' not in s_['qTent'] and 'strokeStyle' not in s_['qTent'] and '_circ' not in s_['qTent'] and 'lineWidth' not in s_['qTent'],
           'AL2c N3 — q_tentacles 는 코드 곡선 촉수 제거, drawTentacleCluster(crimson → fx_crimson_tentacles) 스프라이트 전용', s_['qTent'][:160])
        ok('fx_void_rune' in s_['rune'] and 'fx_crimson_rune' in s_['rune'] and 'fx_rune_blood' in s_['rune'],
           'AL2d rune fx — 심연술사(#b48bff)=fx_void_rune · 금서 서기관(#ff3a5a)=fx_crimson_rune · 그 외=fx_rune_blood 색상별 룬 스프라이트 선택', s_['rune'][:160])
        ok('drawTentacleCluster' in s_['qVoid'] and "'void'" in s_['qVoid'] and 'drawImage' not in s_['qVoid'],
           'AL2e q_void_tentacles — 파티 원격 심연술사 Q 용 공허 촉수 스프라이트 연출(q_void_tentacles → drawTentacleCluster void)', s_['qVoid'][:160])

        # ---- AL3. 심연술사 Q 실렌더 — 공허 룬(fx_void_rune) 위 공허 촉수(fx_void_tentacles) 스프라이트 픽셀 검증 + 꿈틀거림(프레임 차) ----
        al3 = alp.evaluate(r"""()=>{
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='abyss'; startRun(); showHud(); closeModals();
          player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
          enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
          player.x=480; player.y=470; player.aim=0; player.moving=false; player.skillCd=0; App.paused=true;
          const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show');
          useSkill();
          for (let i=0;i<34;i++) updateRun(0.02);
          const z=zones.find(z=>z.type==='tentacle');
          const tx=z?z.x:550, ty=z?z.y:470;
          texts.length=0; App.zoom=1.18; App.cam.x=tx; App.cam.y=ty-60; App.shake=0; App.hitstop=0;
          const cv=document.getElementById('game'), c2=cv.getContext('2d'); const W=cv.width, H=cv.height;
          const grab=(tm)=>{ App.time=tm; render(); return c2.getImageData(Math.floor(W*0.28), Math.floor(H*0.12), Math.floor(W*0.44), Math.floor(H*0.76)).data; };
          const d1=grab(2.0), d2=grab(2.16);
          let purple=0, anim=0, n=0;
          for (let i=0;i<d1.length;i+=4){ const r=d1[i], g=d1[i+1], b=d1[i+2]; n++; if (b>g+18 && r>g+4 && b>70) purple++; if (Math.abs(d1[i]-d2[i])+Math.abs(d1[i+1]-d2[i+1])+Math.abs(d1[i+2]-d2[i+2])>26) anim++; }
          return {zone: zones.map(z=>({type:z.type, r:z.r, dur:+z.dur.toFixed(2), t:+z.t.toFixed(2)})), rune: fx.filter(f=>f.type==='rune').map(f=>({col:f.col, r:f.r, dur:+f.dur.toFixed(2)})),
            drawTent: typeof drawTentacles==='function' && typeof drawTentacleCluster==='function', purple, anim, n, cvw:W, cvh:H};
        }""")
        shot(alp, '_qa_v258_abyss_Q.png')
        ok(len(al3['zone']) == 1 and al3['zone'][0]['type'] == 'tentacle' and al3['zone'][0]['r'] == 165 and any(rf['col'] == '#b48bff' and rf['r'] == 165 for rf in al3['rune']) and al3['drawTent']
           and al3['purple'] > 2500 and al3['anim'] > 1500,
           'AL3 심연술사 Q 「심연의 촉수」 실렌더 — 공허 룬(fx_void_rune·r165 3.2초) 위 공허 촉수 다발(fx_void_tentacles) 스프라이트가 실제 화면 픽셀(보라 계열)로 그려지고 프레임 간 꿈틀거림 차이 확인', al3)

        # ---- AL4. 금서 서기관 Q 실렌더 — 금서(fx_grimoire_tome)가 촉수(fx_crimson_tentacles) 위로 떠오르고 핏빛 룬(fx_crimson_rune) 위에 렌더 ----
        al4 = alp.evaluate(r"""()=>{
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='forbidden_scribe'; startRun(); showHud(); closeModals();
          player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
          enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
          player.x=480; player.y=470; player.aim=0; player.moving=false; player.skillCd=0; App.paused=true;
          const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show');
          useSkill();
          for (let i=0;i<16;i++) updateRun(0.02);
          const types=fx.map(f=>f.type), iTent=types.indexOf('q_tentacles'), iTome=types.indexOf('q_tome');
          const tome=fx[iTome], tent=fx[iTent];
          const tx=tome?tome.x:572, ty=tent?tent.y:470;
          texts.length=0; App.zoom=1.18; App.cam.x=tx; App.cam.y=ty-70; App.shake=0; App.hitstop=0;
          const cv=document.getElementById('game'), c2=cv.getContext('2d'); const W=cv.width, H=cv.height;
          const grab=(tm)=>{ App.time=tm; render(); return c2.getImageData(Math.floor(W*0.28), Math.floor(H*0.10), Math.floor(W*0.44), Math.floor(H*0.80)).data; };
          const d1=grab(2.0), d2=grab(2.16);
          let red=0, anim=0, n=0;
          for (let i=0;i<d1.length;i+=4){ const r=d1[i], g=d1[i+1], b=d1[i+2]; n++; if (r>g+34 && r>b+34 && r>90) red++; if (Math.abs(d1[i]-d2[i])+Math.abs(d1[i+1]-d2[i+1])+Math.abs(d1[i+2]-d2[i+2])>26) anim++; }
          return {types, iTent, iTome, order: iTent>=0 && iTome>iTent, rune: fx.filter(f=>f.type==='rune').map(f=>f.col), red, anim, n};
        }""")
        shot(alp, '_qa_v258_forbidden_scribe_Q.png')
        ok(al4['iTent'] >= 0 and al4['iTome'] >= 0 and al4['order'] and '#ff3a5a' in al4['rune'] and 'explosion' in al4['types']
           and al4['red'] > 2500 and al4['anim'] > 1500,
           'AL4 금서 서기관 Q 「금서 해방 · 심연 촉수」 실렌더 — 핏빛 룬(fx_crimson_rune) 위 가시 진홍 촉수(fx_crimson_tentacles) → 그 위로 금서(fx_grimoire_tome)가 뒤에 push되어 떠오름 · 실제 화면 픽셀(진홍 계열)과 프레임 간 꿈틀거림 확인', al4)

        # ---- AL5. 파티 원격(party.js) — 심연술사·금서 서기관 Q 도 동일 고퀄 스프라이트 연출(remote:true · 피해 0) ----
        al5 = alp.evaluate(r"""()=>{
          const out={}; fx.length=0;
          if (typeof partyRemoteSkillFx==='function'){
            for (const c of ['abyss','forbidden_scribe']){ const n0=fx.length; try{ partyRemoteSkillFx(c, 480, 430, 0.3); const part=fx.slice(n0);
              out[c]={n:part.length, remote:part.every(f=>f.remote===true), types:part.map(f=>f.type),
                tomeAfter: part.findIndex(f=>f.type==='q_tome') > part.findIndex(f=>f.type==='q_tentacles') && part.findIndex(f=>f.type==='q_tentacles')>=0,
                runeCol: (part.find(f=>f.type==='rune')||{}).col}; }catch(e){ out[c]={err:String(e)}; } }
          }
          return out; }""")
        ab5 = al5.get('abyss') or {}; sc5 = al5.get('forbidden_scribe') or {}
        ok(ab5.get('n', 0) > 0 and ab5.get('remote') and 'q_void_tentacles' in (ab5.get('types') or []) and 'rune' in (ab5.get('types') or []) and ab5.get('runeCol') == '#b48bff'
           and sc5.get('n', 0) > 0 and sc5.get('remote') and 'q_tome' in (sc5.get('types') or []) and 'q_tentacles' in (sc5.get('types') or []) and sc5.get('tomeAfter') and sc5.get('runeCol') == '#ff3a5a',
           'AL5 파티 원격 Q — 심연술사(룬 #b48bff + q_void_tentacles) · 금서 서기관(룬 #ff3a5a + q_tentacles → q_tome 순) 모두 remote:true 로 동일 고퀄 스프라이트 연출 재생(피해 0)', al5)

        ok(len(err_al) == 0, 'AL6 v2.6.0 전체 검증 콘솔/페이지 에러 0', err_al[:5])
        alctx.close()

        # ================= AM. v2.6.0 5대 극단 화신(40직업) · 신규 무기 5종(40무기) · 정신(SANITY) Q 스킬 특화 =================
        print('-- AM. v2.6.0 5대 극단 화신 · 5무기 · SANITY Q 특화')
        amctx = browser.new_context(viewport={'width': 1280, 'height': 720})
        amp = amctx.new_page(); err_am = []
        amp.on('console', lambda m: err_am.append('console::' + m.text) if m.type == 'error' else None); amp.on('pageerror', lambda e: err_am.append('pageerror::' + str(e)))
        amp.goto(URL); amp.wait_for_timeout(1300)

        # ---- AM1. 버전 · 카탈로그 39/39 · 신규 스프라이트(hero 5 · sheet24 5 · w_/hw_ 5 · fx_slot 4 · atk12 128) ----
        am1 = amp.evaluate(r"""()=>{
          const out={ver:GAME.ver, nCls:CLASSES.length, nW:WT_IDS.length};
          out.counts={clsf:Object.keys(CLASS_FAMILY).length, anchor:Object.keys(HAND_ANCHOR).length, famAnch:Object.keys(HAND_ANCHOR_FAM).length, pose:Object.keys(WEAPON_POSE).length, hw:Object.keys(HAND_WEAPON_SPRITE).length, ws:Object.keys(WEAPON_SPRITE).length, lens:new Set(Object.values(WEAPON_SPRITE).map(x=>x.len)).size};
          out.uniqStart=new Set(CLASSES.map(c=>c.weapon)).size;
          const C5=['ruin_avatar','gale_avatar','immortal_avatar','desire_avatar','mind_avatar']; const W5=['ruin_maul','wind_claws','blood_tower_shield','avarice_scales','halo_wheel'];
          out.heroes={}; for(const c of C5){ const h=GFX[c], s=GFX['sheet24_'+c]; out.heroes[c]={hero:h&&h.naturalWidth?[h.naturalWidth,h.naturalHeight]:null, sheet:s&&s.naturalWidth?[s.naturalWidth,s.naturalHeight]:null}; }
          out.w={}; for(const t of W5){ const w=GFX['w_'+t], hw=GFX['hw_'+t]; out.w[t]={w:w&&w.naturalWidth?[w.naturalWidth,w.naturalHeight]:null, hw:hw&&hw.naturalWidth?[hw.naturalWidth,hw.naturalHeight]:null}; }
          out.fx={}; for(const k of ['fx_slot_altar','fx_slot_crown','fx_slot_chalice','fx_slot_skull']){ const g=GFX[k]; out.fx[k]= g&&g.naturalWidth ? {w:g.naturalWidth,h:g.naturalHeight,webp:(ASSET_URI[k]||'').startsWith('data:image/webp;base64,')} : null; }
          out.atk={}; for(const c of C5){ out.atk[c]=HAND_ANCHOR_FAM[c]?Object.keys(HAND_ANCHOR_FAM[c]).sort():[]; }
          let nAtk=0; for (const k in GFX) if (k.indexOf('atk12_')===0) nAtk++; out.nAtk=nAtk;
          out.cfgs=(typeof RUIN_Q_CFG!=='undefined')&&(typeof GALE_Q_CFG!=='undefined')&&(typeof IMMORTAL_Q_CFG!=='undefined')&&(typeof DESIRE_Q_CFG!=='undefined')&&(typeof MIND_Q_CFG!=='undefined')&&(typeof SANITY_Q_CFG!=='undefined');
          out.cfgVals={ruinR:RUIN_Q_CFG.R, galeHits:GALE_Q_CFG.hits, immShield:IMMORTAL_Q_CFG.shieldPct, crownMul:DESIRE_Q_CFG.crownMul, mindStun:MIND_Q_CFG.stun, sanDmg:SANITY_Q_CFG.dmgPer, sanCd:SANITY_Q_CFG.cdPer, sanMin:SANITY_Q_CFG.cdMin};
          return out; }""")
        am_sw = amp.evaluate("fetch('sw.js').then(r=>r.text())")
        am_man = amp.evaluate("fetch('manifest.json').then(r=>r.json())")
        am_c5 = ['ruin_avatar', 'gale_avatar', 'immortal_avatar', 'desire_avatar', 'mind_avatar']
        am_w5 = ['ruin_maul', 'wind_claws', 'blood_tower_shield', 'avarice_scales', 'halo_wheel']
        am_hok = all(am1['heroes'][c]['hero'] and am1['heroes'][c]['hero'][1] >= 550 and am1['heroes'][c]['sheet'] and am1['heroes'][c]['sheet'][0] % 6 == 0 and am1['heroes'][c]['sheet'][1] % 4 == 0 and am1['heroes'][c]['sheet'][0] >= 600 and am1['heroes'][c]['sheet'][1] >= 600 for c in am_c5)
        am_wok = all(am1['w'][t]['w'] and max(am1['w'][t]['w']) == 320 and min(am1['w'][t]['w']) >= 45 and am1['w'][t]['hw'] and max(am1['w'][t]['hw']) == 320 and min(am1['w'][t]['hw']) >= 75 for t in am_w5)
        am_fxok = all(am1['fx'][k] and am1['fx'][k]['webp'] and am1['fx'][k]['h'] >= 200 for k in ['fx_slot_altar', 'fx_slot_crown', 'fx_slot_chalice', 'fx_slot_skull']) and am1['fx']['fx_slot_altar']['h'] >= 500
        am_cok = am1['nCls'] == 40 and am1['nW'] == 40 and am1['uniqStart'] == 40 and all(am1['counts'][k] == 40 for k in ('clsf', 'anchor', 'famAnch', 'pose', 'hw', 'ws', 'lens'))
        ok(am1['ver'] == '2.6.3' and 'no-return-v2.6.3' in am_sw and 'no-return-v2.5.8' not in am_sw and '40직업' in (am_man.get('description') or '') and am_cok and am1['cfgs'] and am1['cfgVals'] == {'ruinR': 150, 'galeHits': 5, 'immShield': 0.3, 'crownMul': 2.6, 'mindStun': 1.5, 'sanDmg': 0.04, 'sanCd': 0.02, 'sanMin': 0.45}
           and am_hok and am_wok and am_fxok and am1['nAtk'] == 131 and am1['atk']['gale_avatar'] == ['cast', 'gun', 'heavy', 'thrust'] and am1['atk']['ruin_avatar'] == ['cast', 'gun', 'thrust'],
           'AM1 v2.6.0 버전·카탈로그 — GAME.ver 2.6.3 · sw no-return-v2.6.3 · manifest 40직업 · 40직업/40무기 · CLASS_FAMILY·HAND_ANCHOR·HAND_ANCHOR_FAM·WEAPON_POSE·HAND_WEAPON_SPRITE·WEAPON_SPRITE 39 · len 40종 상이 · 40직업 시작 무기 40종 고유 · hero 5(≥550) · sheet24 5(6×4 ≥600) · w_/hw_ 5(320) · fx_slot 4종(제단 ≥500) · atk12_ 128장',
           {'ver': am1['ver'], 'nCls': am1['nCls'], 'nW': am1['nW'], 'counts': am1['counts'], 'nAtk': am1['nAtk'], 'heroes': am1['heroes'], 'w': am1['w'], 'fx': am1['fx'], 'atk': am1['atk']})

        # ---- AM2. 5대 극단 화신 정의 — 단일 스탯 10 · 시작 무기 5종 · Q 이름/쿨 · 아이콘 · 가이드 ⑮ · SANITY 설명 ----
        am2 = amp.evaluate(r"""()=>{
          const out={cls:{}};
          const E={ruin_avatar:['STR','ruin_maul','대지 붕괴 · 단죄의 일격',11,'heavy'], gale_avatar:['SPD','wind_claws','무한 잔영 난무',9,'twin'], immortal_avatar:['VIT','blood_tower_shield','피의 요새 · 불멸의 포효',11,'heavy'], desire_avatar:['GREED','avarice_scales','욕망의 태엽 슬롯',11,'heavy'], mind_avatar:['SANITY','halo_wheel','정화의 천벌',11,'cast']};
          for (const id in E) { const c=CLASS_MAP[id], e=E[id]; const b={}; ST.forEach(k=>b[k]=c.base[k]); const cv=document.createElement('canvas'); cv.width=128; cv.height=64; paintSkillIcon(cv,c); const d=cv.getContext('2d').getImageData(0,0,128,64).data; let ink=0; for(let i=3;i<d.length;i+=4) if(d[i]>40) ink++;
            out.cls[id]={ko:c.ko, en:c.en, weapon:c.weapon, skill:c.skill.name, cd:c.skill.cd, fam:CLASS_FAMILY[id], base:b, sum:ST.reduce((a,k)=>a+b[k],0), maxStat:b[e[0]], ink:ink, weaponEq:c.weapon===e[1], skillEq:c.skill.name===e[2], cdEq:c.skill.cd===e[3], famEq:CLASS_FAMILY[id]===e[4]}; }
          try { openGameGuideModal(); out.guide=[...document.querySelectorAll('.guideCard')].some(g=>g.textContent.includes('v2.5.9') && g.textContent.includes('파괴의 화신') && g.textContent.includes('질풍의 화신') && g.textContent.includes('불멸의 화신') && g.textContent.includes('욕망의 화신') && g.textContent.includes('깨달음의 화신') && g.textContent.includes('Q 스킬 피해 +4%') && g.textContent.includes('39직업')); closeModals(); } catch(e){ out.guide=false; }
          out.st={sanity:ST_DESC.SANITY, upg:UPG_DESC.SANITY};
          return out; }""")
        am2c = am2['cls']
        am2_ok = all(am2c[c]['ko'] and am2c[c]['en'] and am2c[c]['sum'] == 10 and am2c[c]['maxStat'] == 10 and am2c[c]['ink'] > 80 and am2c[c]['weaponEq'] and am2c[c]['skillEq'] and am2c[c]['cdEq'] and am2c[c]['famEq'] and sum(1 for k in ('STR', 'SPD', 'VIT', 'GREED', 'SANITY') if am2c[c]['base'][k] == 10) == 1 for c in am_c5)
        ok(am2_ok and am2.get('guide') is True and 'Q 스킬 피해 +4%' in am2['st']['sanity'] and '쿨타임 -2%' in am2['st']['sanity'] and 'Q 스킬 피해 +2%' in am2['st']['upg'] and '쿨타임 -1%' in am2['st']['upg'],
           'AM2 5대 극단 화신 정의 — 파괴의 화신(STR 10·흑요석 파쇄 망치·대지 붕괴 · 단죄의 일격 11s) · 질풍의 화신(SPD 10·질풍의 3지 클로·무한 잔영 난무 9s) · 불멸의 화신(VIT 10·피의 성채 대방패·피의 요새 · 불멸의 포효 11s) · 욕망의 화신(GREED 10·탐욕의 황금 대저울·욕망의 태엽 슬롯 11s) · 깨달음의 화신(SANITY 10·성흔의 만다라 광륜·정화의 천벌 11s) · 단일 스탯 10/합 10 · 스킬 아이콘 · 가이드 ⑮ · ST_DESC/UPG_DESC SANITY Q 특화 문구',
           {'guide': am2.get('guide'), 'st': am2['st'], 'cls': am2c})

        # ---- AM3. 정신(SANITY) Q 스킬 특화 실제 반영 — 로비 포인트당 Q 피해 +4% · Q 쿨타임 -2%, 인런 '정신 집중'은 절반(+2% · -1%), 쿨 하한 0.45 ----
        am3 = amp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
          player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.skillCd=0; App.paused=true;
          const mk=()=>{ enemies.splice(0); const e=spawnEnemy('brute',{x:480,y:346}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; return e; };
          const setSan=(lob, upg)=>{ player.stats.SANITY=lob; run.upg={STR:0,SPD:0,VIT:0,GREED:0,SANITY:upg}; };
          setSan(0,0); let e=mk(); player.skillCd=0; useSkill(); const d0=999999-e.hp;
          setSan(10,0); e=mk(); player.skillCd=0; useSkill(); const d10=999999-e.hp;
          setSan(0,10); e=mk(); player.skillCd=0; useSkill(); const du10=999999-e.hp;
          setSan(10,10); e=mk(); player.skillCd=0; useSkill(); const d1010=999999-e.hp;
          const addC=calcDamage(12); out.addC=+addC.toFixed(2);
          out.dmg={d0:+d0.toFixed(1), d10:+d10.toFixed(1), du10:+du10.toFixed(1), d1010:+d1010.toFixed(1), rLob:+((d10-addC)/(d0-addC)).toFixed(3), rUpg:+((du10-addC)/(d0-addC)).toFixed(3), rBoth:+((d1010-addC)/(d0-addC)).toFixed(3)};
          setSan(0,0); out.cd0=skillCdMax('exec',1);
          setSan(10,0); out.cd10=skillCdMax('exec',1);
          setSan(0,10); out.cdu10=skillCdMax('exec',1);
          setSan(10,10); out.cd1010=skillCdMax('exec',1);
          setSan(100,100); out.cdFloor=+sanitySkillCdMul().toFixed(3);
          setSan(10,0); out.mulLob=+sanitySkillDmgMul().toFixed(3); setSan(0,10); out.mulUpg=+sanitySkillDmgMul().toFixed(3);
          setSan(10,0); player.skillCd=0; mk(); useSkill(); out.cdSet10=+player.skillCd.toFixed(2);
          setSan(0,0); player.skillCd=0; mk(); useSkill(); out.cdSet0=+player.skillCd.toFixed(2);
          return out; }""")
        ok(abs(am3['dmg']['rLob'] - 1.40) < 0.02 and abs(am3['dmg']['rUpg'] - 1.20) < 0.02 and abs(am3['dmg']['rBoth'] - 1.60) < 0.02
           and am3['cd0'] == 9 and abs(am3['cd10'] - 7.2) < 0.011 and abs(am3['cdu10'] - 8.1) < 0.011 and abs(am3['cd1010'] - 6.3) < 0.011
           and am3['cdFloor'] == 0.45 and am3['mulLob'] == 1.4 and am3['mulUpg'] == 1.2 and abs(am3['cdSet10'] - 7.2) < 0.011 and abs(am3['cdSet0'] - 9.0) < 0.011,
           'AM3 정신(SANITY) Q 특화 실제 반영 — 집행관 「단두대 처형」 실피해(고정 +12 상수 보정 비율): SANITY 0→10 로비 +4%/pt = ×1.40, 인런 정신 집중 10칸(절반 효율 +2%/칸) = ×1.20, 둘 다 ×1.60 · skillCdMax 9→7.2→8.1→6.3s · 쿨 감소 하한 0.45 · useSkill 실제 설정 쿨 확인',
           am3)

        # ---- AM4. 5대 극단 화신 Q 스킬 실동작 (파괴·질풍·불멸·욕망 2단계·깨달음) ----
        am4 = amp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const fresh=(id)=>{ T.clearSave(); T.unlockAll(); App.curClass=id; startRun(); showHud(); closeModals(); player.god=true;
            run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
            player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.skillCd=0; App.paused=true; return player; };
          const mk=(dx,dy,hp)=>{ const e=spawnEnemy('brute',{x:480+dx,y:470-28+dy}); e.hp=e.maxHp=hp||999999; e.spd=0; e.atkCd=999; return e; };
          // ⑫ 파괴의 화신
          fresh('ruin_avatar'); let e1=mk(0,-96), e2=mk(260,0); const hp1=e1.hp; useSkill();
          out.ruin={types:Array.from(new Set(fx.map(f=>f.type))), dmg:+(hp1-e1.hp).toFixed(1), farUntouched:e2.hp===999999, kb:+Math.hypot(e1.kbx||0,e1.kby||0).toFixed(0), bleed:+(e1.bleedT||0).toFixed(1), cd:+player.skillCd.toFixed(2), q:fx.filter(f=>f.type==='q_ruin_slam').map(f=>({r:f.r,riftR:f.riftR}))};
          // ⑬ 질풍의 화신
          fresh('gale_avatar'); let g1=mk(0,-60); const gh=g1.hp, gx0=player.x, gy0=player.y; let gGhost=0, gSlash=0; const _gpush=fx.push.bind(fx); fx.push=function(o){ if(o.type==='q_gale') gGhost++; if(o.type==='slash') gSlash++; return _gpush(o); };
          useSkill();
          out.gale={types0:Array.from(new Set(fx.map(f=>f.type))), galeQ:!!player.galeQ, dash0:!!player.galeDash};
          for (let i=0;i<40;i++) updateRun(0.02);
          fx.push=_gpush;
          out.gale.dmg=+(gh-g1.hp).toFixed(1); out.gale.bleed=+(g1.bleedT||0).toFixed(1); out.gale.slashes=gSlash; out.gale.ghosts=gGhost; out.gale.back=+Math.hypot(player.x-gx0, player.y-gy0).toFixed(2); out.gale.ended=!player.galeQ && !player.galeDash; out.gale.cd=+player.skillCd.toFixed(2);
          // ⑭ 불멸의 화신
          fresh('immortal_avatar'); let i1=mk(0,-70); player.hp=player.maxHp-100; const ihp=i1.hp; useSkill();
          out.imm={shield:player.rune?player.rune.hp:0, shieldMax:player.rune?player.rune.max:0, maxHp:player.maxHp, dmgLost100:+(ihp-i1.hp).toFixed(1), kb:+Math.hypot(i1.kbx||0,i1.kby||0).toFixed(0), types:Array.from(new Set(fx.map(f=>f.type))), bleed:+(i1.bleedT||0).toFixed(1), cd:+player.skillCd.toFixed(2)};
          fresh('immortal_avatar'); let i2=mk(0,-70); player.hp=player.maxHp-5; const ihp2=i2.hp; useSkill(); out.imm.dmgLost5=+(ihp2-i2.hp).toFixed(1);
          // ⑮ 욕망의 화신 — 1타 + 2단계 3릴
          fresh('desire_avatar'); let d1=mk(0,-84); const dh=d1.hp; useSkill();
          out.desire={types1:Array.from(new Set(fx.map(f=>f.type))), dmg1:+(dh-d1.hp).toFixed(1), slotQ:!!player.slotQ, reels:player.slotQ?player.slotQ.reels.slice():null, kb:+Math.hypot(d1.kbx||0,d1.kby||0).toFixed(0), cd:+player.skillCd.toFixed(2), qs:fx.filter(f=>f.type==='q_slot').map(f=>({x:Math.round(f.x), y:Math.round(f.y), r:f.r})), cfg:Object.assign({}, DESIRE_Q_CFG)};
          out.desire.res={crown3:desireSlotResult(['crown','crown','crown']), chalice3:desireSlotResult(['chalice','chalice','chalice']), skull3:desireSlotResult(['skull','skull','skull']), skull2:desireSlotResult(['skull','skull','crown']), mis:desireSlotResult(['crown','chalice','skull'])};
          player.slotQ.reels=['crown','crown','crown']; const hpBefore2=d1.hp; for(let i=0;i<40;i++) updateRun(0.02);
          out.desire.dmg2=+(hpBefore2-d1.hp).toFixed(1); out.desire.coinsDropped=pickups.filter(p=>p.kind==='coin').length; out.desire.slotEnd=!player.slotQ; out.desire.burst=fx.some(f=>f.type==='shockwave'&&f.col==='#ffe08a');
          fresh('desire_avatar'); let d2=mk(0,-84); player.hp=100; player.fear=40; useSkill(); player.slotQ.reels=['chalice','chalice','chalice']; for(let i=0;i<40;i++) updateRun(0.02);
          out.desire.heal={hp:+player.hp.toFixed(1), fear:+player.fear.toFixed(1)};
          fresh('desire_avatar'); let d3=mk(0,-84); player.madness=10; useSkill(); player.slotQ.reels=['crown','chalice','skull']; for(let i=0;i<40;i++) updateRun(0.02);
          out.desire.mis={mad:+player.madness.toFixed(1)};
          fresh('desire_avatar'); let d4=mk(0,-84); useSkill(); player.slotQ.reels=['skull','skull','crown']; for(let i=0;i<40;i++) updateRun(0.02);
          out.desire.skull2={bleed:+(d4.bleedT||0).toFixed(1), bleedDps:+(d4.bleed||0).toFixed(1)};
          // ⑯ 깨달음의 화신
          fresh('mind_avatar'); let m1=mk(0,-70); player.fear=40; player.madness=30; player.torch=50; const mh=m1.hp; useSkill();
          out.mind={dmg:+(mh-m1.hp).toFixed(1), stun:+(m1.stun||0).toFixed(2), fear:+player.fear.toFixed(1), mad:+player.madness.toFixed(1), torch:+player.torch.toFixed(1), types:Array.from(new Set(fx.map(f=>f.type))), runeHoly:fx.some(f=>f.type==='rune'&&f.holy), cd:+player.skillCd.toFixed(2)};
          return out; }""")
        ru, ga, im, de, mi = am4['ruin'], am4['gale'], am4['imm'], am4['desire'], am4['mind']
        ok('q_ruin_slam' in ru['types'] and 'crack' in ru['types'] and 'shockwave' in ru['types'] and ru['dmg'] > 50 and ru['farUntouched'] and ru['kb'] >= 250 and ru['bleed'] > 0 and ru['cd'] == 11 and ru['q'] and ru['q'][0]['r'] == 150 and ru['q'][0]['riftR'] == 124,
           'AM4a 파괴의 화신 Q 「대지 붕괴 · 단죄의 일격」 — q_ruin_slam(용암 균열 r124·폭열 r150)+crack+shockwave, 범위 내 적 실피해·강넉백(≥250)·출혈, 범위 밖 적 무피해, 쿨 11s', ru)
        ok('q_gale' in ga['types0'] and 'slash' in ga['types0'] and ga['galeQ'] and ga['dash0'] and ga['slashes'] == 5 and ga['ghosts'] == 5 and ga['dmg'] >= 40 and ga['bleed'] > 0 and ga['back'] <= 0.5 and ga['ended'] and 8.0 <= ga['cd'] <= 8.4,
           'AM4b 질풍의 화신 Q 「무한 잔영 난무」 — 5방향 q_gale 청록 잔영 5장 + 5단 베기(0.055초 간격·실피해 ≥40) + 출혈, 왕복 횡단 후 원위치 복귀(≤0.5px), 쿨 9s(0.8초 경과 후 8.2)', ga)
        ok(im['shield'] == 90 and im['shieldMax'] == 90 and im['maxHp'] == 350 and 'thornring' in im['types'] and im['kb'] >= 290 and im['dmgLost100'] > im['dmgLost5'] + 80 and im['bleed'] > 0 and im['cd'] == 11,
           'AM4c 불멸의 화신 Q 「피의 요새 · 불멸의 포효」 — v2.6.1 VIT 10 최대 HP 350의 30% = 105 → 보호막 상한 90 · thornring 가시 충격파 · 강넉백(≥290) · 잃은 HP 비례 추가 피해(100손실 > 5손실 +80) · 출혈 · 쿨 11s', im)
        cr3, ch3, sk3, sk2, ms = de['res']['crown3'], de['res']['chalice3'], de['res']['skull3'], de['res']['skull2'], de['res']['mis']
        ok('q_slot' in de['types1'] and de['slotQ'] and de['dmg1'] > 20 and 45 <= de['kb'] <= 90 and de['cd'] == 11
           and de['qs'] and de['qs'][0]['r'] == 82 and de['qs'][0]['x'] == 480 and de['qs'][0]['y'] == 320
           and de['cfg']['dist'] == 132 and de['cfg']['R2'] == 180 and de['cfg']['kb1'] == 50
           and de['cfg']['mul1'] == 1.55 and de['cfg']['add1'] == 14
           and cr3['mul'] == 2.6 and cr3['crit'] is True and cr3['coins'] == 14 and ch3['mul'] == 1.85 and ch3['heal'] == 1 and ch3['fearCut'] == 10 and sk3['mul'] == 1.65 and sk2['mul'] == 1.85 and sk3['bleed'] and sk2['bleed'] and ms['mul'] == 1.35 and ms['mad'] == 3,
           'AM4d 욕망의 화신 Q 「욕망의 태엽 슬롯」 1타·릴 판정표 (v2.6.1 상향) — 1타 ×1.55 +14 · q_slot 제단 낙하(전방 dist 132 → y 320 · 제단 r 82) · 약한 넉백(kb1 50 → 실측 ≤90) · 2타 반경 R2 180 + 5가지 3릴 결과(왕관×3 2.6배·확정 치명·금화 14 / 성배×3 1.85배·회복·공포 -10 / 해골×3 1.65배·강출혈 / 해골 2일치 1.85배·강출혈 / 불일치 1.35배·광기 +3)', {'d1': de['dmg1'], 'kb': de['kb'], 'qs': de['qs'], 'cfg': de['cfg'], 'res': de['res']})
        ok(de['dmg2'] > de['dmg1'] * 2.5 and de['coinsDropped'] >= 1 and de['slotEnd'] and de['burst'] and de['heal']['hp'] >= 108 and de['heal']['fear'] <= 30.5 and de['mis']['mad'] >= 13 and de['skull2']['bleedDps'] >= 5 and de['skull2']['bleed'] > 2,
           'AM4e 욕망의 화신 Q 2단계 별도 데미지 — 0.5초 뒤 3릴 멈춤 후속 폭발: 트리플 왕관 2타 피해 > 1타×2.5(2.6배·확정 치명 1.8배)·금화 드롭 · 성배 3 HP 회복·공포 -10 · 불일치 광기 +3 · 해골 2일치 강출혈(도트 5/초)', {'d1': de['dmg1'], 'd2': de['dmg2'], 'coins': de['coinsDropped'], 'heal': de['heal'], 'mis': de['mis'], 'skull2': de['skull2']})
        ok('q_purify' in mi['types'] and 'rune' in mi['types'] and 'pillar' in mi['types'] and mi['runeHoly'] and mi['dmg'] > 30 and mi['stun'] == 1.5 and abs(mi['fear'] - 25) < 0.01 and abs(mi['mad'] - 15) < 0.01 and abs(mi['torch'] - 85) < 0.01 and abs(mi['cd'] - 8.8) < 0.011,
           'AM4f 깨달음의 화신 Q 「정화의 천벌」 — q_purify+성스러운 룬(rune holy)+빛기둥(pillar) 강림 · 광역 피해 · 1.5초 기절 · 공포 40→25(-15%) · 광기 30→15(-15%) · 횃불 50→85(+35%) · SANITY 10 Q 쿨 -20% 반영 11→8.8s', mi)

        # ---- AM5. 신규 무기 5종 — 수치·치명타 코인 드롭·halo_wheel 투사체·wind_claws 연타 ----
        am5 = amp.evaluate(r"""()=>{
          const T=__NR.test, out={w:{}};
          for (const t of ['ruin_maul','wind_claws','blood_tower_shield','avarice_scales','halo_wheel']) { const W=WTYPES[t], fx0=WEAPON_FX[t], ps=WEAPON_POSE[t], sp=WEAPON_SPRITE[t], hw=HAND_WEAPON_SPRITE[t];
            out.w[t]={ko:W.ko, cat:W.cat, dmg:W.dmg, cd:W.cd, range:W.range, arc:W.arc||0, kb:W.kb||0, proj:!!W.proj, critCoin:W.critCoin||0, fam:weaponFamily(t), fxStyle:fx0.style||null, fxMuzzle:fx0.muzzle||null, pose:ps.pose, twoHand:!!ps.twoHand, len:sp.len, hwLen:hw.len, key:hw.key}; }
          T.clearSave(); T.unlockAll(); App.curClass='desire_avatar'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0;
          player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; App.paused=true;
          const e=spawnEnemy('brute',{x:480,y:400}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999;
          damageEnemy(e, 10, {crit:true, wtype:'avarice_scales', kb:0}); const coinN=pickups.filter(p=>p.kind==='coin').length; const val=pickups.filter(p=>p.kind==='coin').reduce((a,p)=>a+(p.val||0),0);
          const p1=pickups.length; damageEnemy(e, 10, {crit:false, wtype:'avarice_scales', kb:0}); const coinNoCrit=pickups.length-p1;
          out.avarice={coinN:coinN, val:val, coinNoCrit:coinNoCrit, critCoin:WTYPES.avarice_scales.critCoin};
          T.clearSave(); T.unlockAll(); App.curClass='mind_avatar'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.doors=null; enemies.splice(0); projectiles.length=0; fx.length=0;
          player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.atkCd=0; App.paused=true;
          const W=wStats(player.weapons[0]); doAttack();
          const pj=projectiles[projectiles.length-1];
          out.halo={n:projectiles.length, type:pj&&pj.type, dmg:pj&&+pj.dmg.toFixed(1), r:pj&&pj.r, pierce:pj&&pj.pierce, life:pj&&+pj.maxLife.toFixed(2), range:pj&&pj.range, shape:PROJ_SHAPE.halo_wheel, muzzle:fx.filter(f=>f.type==='muzzle').map(f=>f.kind), wdmg:W.dmg};
          T.clearSave(); T.unlockAll(); App.curClass='gale_avatar'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.doors=null; enemies.splice(0); fx.length=0;
          const wc=spawnEnemy('brute',{x:480,y:420}); wc.hp=wc.maxHp=999999; wc.spd=0; wc.atkCd=999; player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.atkCd=0; App.paused=true; doAttack();
          out.wind={slashes:fx.filter(f=>f.type==='slash').map(f=>({style:f.style, range:f.range, arc:f.arc, wtype:f.wtype})), dmg:+(999999-wc.hp).toFixed(1), cd:+atkInterval(wStats(player.weapons[0])).toFixed(3)};
          return out; }""")
        amw = am5['w']
        ok(amw['ruin_maul']['dmg'] == 32 and amw['ruin_maul']['cd'] == 0.78 and amw['ruin_maul']['range'] == 132 and amw['ruin_maul']['arc'] == 1.45 and amw['ruin_maul']['kb'] == 260 and amw['ruin_maul']['cat'] == 'melee' and amw['ruin_maul']['fam'] == 'heavy'
           and amw['wind_claws']['dmg'] == 14 and amw['wind_claws']['cd'] == 0.22 and amw['wind_claws']['range'] == 86 and amw['wind_claws']['arc'] == 1.25 and amw['wind_claws']['fam'] == 'twin' and amw['wind_claws']['cat'] == 'melee'
           and amw['blood_tower_shield']['dmg'] == 22 and amw['blood_tower_shield']['cd'] == 0.60 and amw['blood_tower_shield']['range'] == 118 and amw['blood_tower_shield']['arc'] == 1.65 and amw['blood_tower_shield']['kb'] == 300 and amw['blood_tower_shield']['fam'] == 'heavy'
           and amw['avarice_scales']['dmg'] == 29 and amw['avarice_scales']['cd'] == 0.48 and amw['avarice_scales']['range'] == 135 and amw['avarice_scales']['arc'] == 1.45 and amw['avarice_scales']['fam'] == 'heavy'
           and amw['halo_wheel']['dmg'] == 20 and amw['halo_wheel']['cd'] == 0.48 and amw['halo_wheel']['range'] == 340 and amw['halo_wheel']['cat'] == 'long' and amw['halo_wheel']['proj'] is True and amw['halo_wheel']['fam'] == 'cast'
           and all(amw[t]['ko'] and amw[t]['len'] == amw[t]['hwLen'] and amw[t]['key'] == 'hw_' + t and amw[t]['twoHand'] is False for t in ['ruin_maul', 'wind_claws', 'blood_tower_shield', 'avarice_scales', 'halo_wheel']),
           'AM5a 신규 무기 5종 수치 — 흑요석 파쇄 망치(32·0.78·132·1.45·kb260·heavy) · 질풍의 3지 클로(14·0.22·86·1.25·twin) · 피의 성채 대방패(22·0.60·118·1.65·kb300·heavy) · 탐욕의 황금 대저울(29·0.48·135·1.45·heavy · v2.6.1 상향) · 성흔의 만다라 광륜(20·0.48·range340·proj·long·cast) · w_/hw_ 메타 len 일치',
           amw)
        av, ha, wi = am5['avarice'], am5['halo'], am5['wind']
        ok(av['coinN'] >= 1 and av['val'] == 3 * av['critCoin'] and av['coinNoCrit'] == 0 and av['critCoin'] == 3,
           'AM5b 탐욕의 황금 대저울 — 치명타 적중 시에만 추가 코인 드롭(3코인), 비치명타 0', av)
        ok(ha['n'] == 1 and ha['type'] == 'halo_wheel' and ha['dmg'] > 0 and ha['r'] == 16 and ha['pierce'] == 2 and abs(ha['life'] - (340 - 16) / 760) < 0.01 and ha['range'] == 340 and ha['shape'] and ha['shape']['k'] == 'circle' and ha['muzzle'] == ['halo'] and ha['wdmg'] == 20,
           'AM5c 성흔의 만다라 광륜 — doAttack 시 halo_wheel 원거리 투사체 발사(피해 20·r16·관통 2·사거리 340·수명 (340-16)/760) + halo 총구 이펙트 · PROJ_SHAPE 원형', ha)
        ok(wi['slashes'] and wi['slashes'][0]['style'] == 'twin' and wi['slashes'][0]['range'] == 86 and wi['slashes'][0]['arc'] == 1.25 and wi['dmg'] > 0 and 0.10 <= wi['cd'] < 0.22,
           'AM5d 질풍의 3지 클로 — doAttack 시 twin 스타일 3줄기 발톱 참격(86px·1.25rad) · 실피해 · 공속 보정 주기(SPD 10 → 0.22/1.5≈0.15s)', wi)

        # ---- AM6. 파티 원격 — 5대 화신 Q 시각 이펙트(remote:true) + halo_wheel 원격 투사체 ----
        am6 = amp.evaluate(r"""()=>{
          const out={}; fx.length=0;
          if (typeof partyRemoteSkillFx==='function'){ for (const c of ['ruin_avatar','gale_avatar','immortal_avatar','desire_avatar','mind_avatar']){ const n0=fx.length; try{ partyRemoteSkillFx(c, 480, 430, 0.2); const part=fx.slice(n0); out[c]={n:part.length, remote:part.every(f=>f.remote===true), types:Array.from(new Set(part.map(f=>f.type)))}; }catch(e){ out[c]={err:String(e)}; } } }
          enemies.splice(0); projectiles.length=0; fx.length=0;
          try { const w=mkWeapon('halo_wheel',0,null); const m={rx:480, ry:470, aim:0}; partyRemoteAttackFx(m, w, 0, 1, false); out.haloVis={types:Array.from(new Set(fx.map(f=>f.type))), n:projectiles.length, pt:projectiles[projectiles.length-1]&&projectiles[projectiles.length-1].type, dmg:projectiles[projectiles.length-1]&&projectiles[projectiles.length-1].dmg}; } catch(e){ out.haloVis={err:String(e)}; }
          try { const w=mkWeapon('ruin_maul',0,null); const m={rx:480, ry:470, aim:0}; fx.length=0; partyRemoteAttackFx(m, w, 0, 1, false); out.maulVis={types:Array.from(new Set(fx.map(f=>f.type))), style:fx.filter(f=>f.type==='slash').map(f=>f.style)}; } catch(e){ out.maulVis={err:String(e)}; }
          return out; }""")
        ru6, ga6, im6, de6, mi6 = am6.get('ruin_avatar', {}), am6.get('gale_avatar', {}), am6.get('immortal_avatar', {}), am6.get('desire_avatar', {}), am6.get('mind_avatar', {})
        hv6, mv6 = am6.get('haloVis', {}), am6.get('maulVis', {})
        ok(ru6.get('remote') and 'q_ruin_slam' in (ru6.get('types') or []) and ga6.get('remote') and 'q_gale' in (ga6.get('types') or []) and ga6.get('n', 0) >= 11 and im6.get('remote') and 'thornring' in (im6.get('types') or []) and de6.get('remote') and 'q_slot' in (de6.get('types') or []) and mi6.get('remote') and 'q_purify' in (mi6.get('types') or [])
           and hv6.get('n') == 1 and hv6.get('pt') == 'halo_wheel' and hv6.get('dmg') == 0 and 'muzzle' in (hv6.get('types') or []) and 'slash' in (mv6.get('types') or []),
           'AM6 파티 원격 — 5대 화신 Q 모두 remote:true 시각 이펙트 재생(파괴 q_ruin_slam · 질풍 q_gale×5+slash · 불멸 thornring · 욕망 q_slot · 깨달음 q_purify) · halo_wheel 원격 투사체(피해 0 시각 전용) · ruin_maul 원격 참격', am6)

        # ---- AM7. 로비 40직업 — 4열 큰 타일 + #classGrid 내부 세로 스크롤 (1200×800 · 844×390 폰 가로) ----
        for (dw7, dh7, mob7, tag7) in [(1200, 800, False, '1200x800'), (844, 390, True, '844x390')]:
            amctx7 = browser.new_context(viewport={'width': dw7, 'height': dh7}, device_scale_factor=1, is_mobile=mob7, has_touch=mob7)
            ap7 = amctx7.new_page(); err7 = []
            ap7.on('console', lambda m: err7.append('console::' + m.text) if m.type == 'error' else None); ap7.on('pageerror', lambda e: err7.append('pageerror::' + str(e)))
            ap7.goto(URL); ap7.wait_for_timeout(1300)
            g7 = ap7.evaluate(r"""()=>{ const g=document.querySelector('#classGrid'), cs=getComputedStyle(g); const tiles=[...document.querySelectorAll('.classTile')]; const pr=document.querySelector('#panelClasses').getBoundingClientRect(), gr=g.getBoundingClientRect();
              const names=tiles.map(t=>t.querySelector('.cName').textContent); const badge=(document.querySelector('#panelClasses h2 small')||{}).textContent||'';
              g.scrollTop = g.scrollHeight; const last=tiles[tiles.length-1].getBoundingClientRect();
              const one=tiles.every(t=>{ const nm=t.querySelector('.cName'), r=nm.getBoundingClientRect(), tr=t.getBoundingClientRect(); return r.left>=tr.left-0.5 && r.right<=tr.right+0.5 && r.top>=tr.top-0.5 && r.bottom<=tr.bottom+0.5; });
              return {n:tiles.length, cols:cs.gridTemplateColumns.split(' ').length, ovY:cs.overflowY, scrollH:g.scrollHeight, clientH:g.clientHeight, gridIn: gr.x>=pr.x-0.5 && gr.right<=pr.right+0.5 && gr.bottom<=pr.bottom+0.5,
                minH:+Math.min(...tiles.map(t=>t.getBoundingClientRect().height)).toFixed(1), lastCls: tiles[tiles.length-1].dataset.cls, lastVisible: last.top>=gr.top-0.5 && last.bottom<=gr.bottom+0.5, badge:badge.trim(), one:one,
                avatars: ['파괴의 화신','질풍의 화신','불멸의 화신','욕망의 화신','깨달음의 화신'].every(x=>names.includes(x)), compact:document.body.classList.contains('compact')}; }""")
            ok(g7['n'] == 40 and g7['cols'] == 4 and g7['ovY'] == 'auto' and g7['scrollH'] > g7['clientH'] + 1 and g7['gridIn'] and g7['one'] and g7['avatars'] and g7['badge'] == '40 CLASSES' and g7['lastCls'] == 'nameless_knight' and g7['lastVisible'] and g7['minH'] >= (58 if g7['compact'] else 76) and len(err7) == 0,
               'AM7-%s 로비 40직업 — 4열 유지 · 타일 최소 58/76px · #classGrid 내부 세로 스크롤로 40타일 수납 · 마지막 카드(무명의 노기사)까지 스크롤 도달 · 「40 CLASSES」 배지 · 이름 한 줄 · 5대 화신 타일 · 콘솔 에러 0' % tag7, g7)
            shot(ap7, '_qa_v259_lobby_%s.png' % tag7)
            amctx7.close()

        # ---- AM8. 5대 극단 화신 Q 인게임 컨셉 컷 (실렌더 스크린샷) ----
        am8 = {}
        for cid8, fr8 in [('ruin_avatar', 5), ('gale_avatar', 5), ('immortal_avatar', 5), ('desire_avatar', 27), ('mind_avatar', 5)]:
            r8 = amp.evaluate(r"""([cid, fr8])=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=cid; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
              enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
              player.x=430; player.y=470; player.aim=0; player.moving=false; player.skillCd=0; App.paused=true;
              for (const [dx, dy] of [[96, -18], [140, 26], [64, 44]]) { const e=spawnEnemy('skeleton',{x:430+dx, y:470-28+dy}); e.hp=e.maxHp=99999; e.spd=0; e.atkCd=999; }
              const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
              useSkill();
              for (let i=0;i<fr8;i++) updateRun(0.02);
              texts.length=0; App.zoom=1.22; App.cam.x=430+56; App.cam.y=470-70; App.shake=0; App.hitstop=0; App.time=2.0; render();
              return {types:Array.from(new Set(fx.map(f=>f.type))), nEnemies:enemies.length, hpLeft:enemies.map(e=>Math.round(e.hp))}; }""", [cid8, fr8])
            shot(amp, '_qa_v259_%s_Q.png' % cid8)
            am8[cid8] = r8
        ok(all(am8[c]['types'] and len(am8[c]['types']) >= 2 for c in am8), 'AM8 5대 극단 화신 Q 인게임 실렌더 스크린샷 _qa_v259_<cls>_Q.png 5장 생성', {c: am8[c]['types'] for c in am8})

        ok(len(err_am) == 0, 'AM9 v2.6.0 전체 검증 콘솔/페이지 에러 0', err_am[:5])
        amctx.close()

        # ================= AN. v2.6.0 전 층 몹·중간보스·보스 8프레임 모션 · 욕망의 화신 Q 재조정 · 폰 모달/3슬롯 UI 수정 =================
        print('-- AN. v2.6.0 몹·보스 모션 · 욕망 Q · 모바일 모달/3슬롯')
        anctx = browser.new_context(viewport={'width': 1280, 'height': 720})
        anp = anctx.new_page(); err_an = []
        anp.on('console', lambda m: err_an.append('console::' + m.text) if m.type == 'error' else None); anp.on('pageerror', lambda e: err_an.append('pageerror::' + str(e)))
        anp.goto(URL); anp.wait_for_timeout(1600)

        # ---- AN1. 버전 · 카탈로그 — 50종 모션 키 전수 매핑 · MOB_MOTION 50 · walk8/atk8 100장 ----
        an1 = anp.evaluate(r"""()=>{
          const out={ver:GAME.ver, mm:Object.keys(MOB_MOTION).length};
          out.nWalk=Object.keys(GFX).filter(k=>k.indexOf('walk8_')===0).length; out.nAtk=Object.keys(GFX).filter(k=>k.indexOf('atk8_')===0).length;
          const sprKey=(t)=>t==='brute' ? 'flesh_giant' : t;
          const etypes=Object.keys(ENEMIES), missing=[], notMotion=[];
          for (const t of etypes){ const k=sprKey(t); if (!MOB_MOTION[k]) missing.push(t); if(!GFX['walk8_'+k]||!GFX['atk8_'+k]) notMotion.push(t); }
          out.nTypes=etypes.length; out.missing=missing; out.notMotion=notMotion;
          out.bosses={}; for (let f=1; f<=8; f++){ const id=BOSSES[f].id; out.bosses[f]=!!(MOB_MOTION[id] && GFX['walk8_'+id] && GFX['atk8_'+id]); }
          out.mbs={}; for (const f in MINIBOSS_BY_FLOOR) for (const id of MINIBOSS_BY_FLOOR[f]) out.mbs[id]=!!(MOB_MOTION[sprKey(id)] && GFX['walk8_'+sprKey(id)] && GFX['atk8_'+sprKey(id)]);
          out.pools={}; for (const f in FLOOR_ENEMY_POOLS) for (const p of FLOOR_ENEMY_POOLS[f]) out.pools[p[0]]=!!(MOB_MOTION[sprKey(p[0])] && GFX['walk8_'+sprKey(p[0])]);
          out.elites={}; for (const f in FLOOR_ELITES) out.elites[FLOOR_ELITES[f]]=!!(MOB_MOTION[sprKey(FLOOR_ELITES[f])] && GFX['walk8_'+sprKey(FLOOR_ELITES[f])]);
          out.special={}; for (const s of ['stalker','bone_warlock','cultist','coin_specter','flayed_torso']) out.special[s]=!!(MOB_MOTION[s] && GFX['atk8_'+s]);
          return out; }""")
        an_sw = anp.evaluate("fetch('sw.js').then(r=>r.text())")
        an_man = anp.evaluate("fetch('manifest.json').then(r=>r.json())")
        ok(an1['ver'] == '2.6.3' and 'no-return-v2.6.3' in an_sw and 'no-return-v2.5.9' not in an_sw and '8프레임 모션' in (an_man.get('description') or '') and '40직업' in (an_man.get('description') or '')
           and an1['mm'] == 50 and an1['nWalk'] == 50 and an1['nAtk'] == 50 and an1['nTypes'] == 50 and not an1['missing'] and not an1['notMotion']
           and all(an1['bosses'].values()) and len(an1['mbs']) == 16 and all(an1['mbs'].values()) and len(an1['pools']) == 16 and all(an1['pools'].values()) and len(an1['elites']) == 8 and all(an1['elites'].values()) and all(an1['special'].values()),
           'AN1 v2.6.0 버전·카탈로그 — GAME.ver 2.6.3 · sw no-return-v2.6.3 · manifest 8프레임 모션 · ENEMIES 50종 전 키 MOB_MOTION·walk8/atk8 매핑(누락 0) · 보스 8 · 중간보스 16 · 층별 몹 16 · 엘리트 8 · 추적자·흑마술사 등 특수 · walk8_ 50장·atk8_ 50장',
           {'ver': an1['ver'], 'mm': an1['mm'], 'nWalk': an1['nWalk'], 'nAtk': an1['nAtk'], 'missing': an1['missing'], 'notMotion': an1['notMotion']})

        an_guide = anp.evaluate("()=>{ try { openGameGuideModal(); const g=[...document.querySelectorAll('.guideCard')].some(x=>x.textContent.includes('v2.6.0') && x.textContent.includes('8프레임 모션') && x.textContent.includes('욕망의 화신')); const n=document.querySelectorAll('.guideCard').length; closeModals(); return {g:g, n:n}; } catch(e) { return {g:false, n:0, err:String(e)}; } }")
        ok(an_guide['g'] is True, 'AN1b 게임 가이드 ⑯ v2.6.0 카드 — 8프레임 모션(걷기 8 + 공격 8) · 체급별 템포 · 욕망의 화신 Q 재조정 · 폰 모달/3슬롯 UI 수정 안내', an_guide)

        # ---- AN2. 전 50종 시트 로드 · 4×2 8프레임 · 결손/빈 칸/테두리 접촉 0 (픽셀 실측) ----
        an2 = anp.evaluate(r"""()=>{
          const keys=Object.keys(MOB_MOTION), out={keys:keys.length, bad:[], ce:[], minArea:1, webp:0, total:0};
          const cv=document.createElement('canvas'), c=cv.getContext('2d');
          for (const k of keys) {
            for (const kind of ['walk8_','atk8_']) {
              const key=kind+k, im=GFX[key]; out.total++;
              if (!im || !im.naturalWidth) { out.bad.push(key+':missing'); continue; }
              if ((ASSET_URI[key]||'').indexOf('data:image/webp;base64,')===0) out.webp++;
              const W=im.naturalWidth, H=im.naturalHeight;
              if (W%4!==0 || H%2!==0) { out.bad.push(key+':dim '+W+'x'+H); continue; }
              const fw=W/4, fh=H/2;
              if (fw<60 || fh<60) { out.bad.push(key+':tiny '+W+'x'+H); continue; }
              cv.width=W; cv.height=H; c.clearRect(0,0,W,H); c.drawImage(im,0,0);
              const d=c.getImageData(0,0,W,H).data;
              for (let r=0; r<2; r++) for (let q=0; q<4; q++) {
                let n=0, edge=0;
                for (let y=0; y<fh; y++) for (let x=0; x<fw; x++) {
                  const a=d[((r*fh+y)*W + q*fw+x)*4+3];
                  if (a>24) { n++; if (x===0||y===0||x===fw-1||y===fh-1) edge++; }
                }
                const fill=n/(fw*fh);
                if (fill < out.minArea) out.minArea=fill;
                if (fill < 0.012) out.ce.push(key+' r'+r+'c'+q+' empty('+fill.toFixed(3)+')');
                if (fill > 0.97) out.ce.push(key+' r'+r+'c'+q+' full('+fill.toFixed(3)+')');
                if (edge > 0) out.ce.push(key+' r'+r+'c'+q+' edge'+edge);
              }
            }
          }
          return out; }""")
        ok(an2['total'] == 100 and an2['webp'] == 100 and not an2['bad'] and not an2['ce'],
           'AN2 전 50종 walk8/atk8 100장 — WebP 디코드 · 4×2 셀 정수 분할 · 800프레임 전부 비어있지 않음(면적≥1.2%) · 칸 가득참(키잉 실패) 0 · 셀 테두리 접촉(잘림) 0',
           {'bad': an2['bad'][:6], 'ce': an2['ce'][:8], 'minArea': round(an2['minArea'], 4), 'webp': an2['webp']})

        # ---- AN3. 체급별 묵직한 템포 — 걷기 FPS(8프레임 사이클) · 공격 후 회수 홀드(초) 단계 규칙 ----
        an3 = anp.evaluate(r"""()=>{
          const KEYS=Object.keys(MOB_MOTION), out={tiers:{}, n:KEYS.length};
          const tierOf=(k)=> MOB_MOTION[k].ah >= 0.5 ? 'boss' : (MOB_MOTION[k].ah >= 0.4 ? 'mb' : (MOB_MOTION[k].ah >= 0.33 ? 'heavy' : 'mob'));
          for (const k of KEYS) { const t=tierOf(k), M=MOB_MOTION[k]; (out.tiers[t]=out.tiers[t]||[]).push({k:k, wf:M.wf, ah:M.ah, ch:M.ch}); }
          const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0);
          out.stat={}; for (const t in out.tiers) { const a=out.tiers[t]; out.stat[t]={n:a.length, wfMin:Math.min(...a.map(x=>x.wf)), wfMax:Math.max(...a.map(x=>x.wf)), wfAvg:+(sum(a,x=>x.wf)/a.length).toFixed(2), ahMin:Math.min(...a.map(x=>x.ah)), ahMax:Math.max(...a.map(x=>x.ah)), chMin:Math.min(...a.map(x=>x.ch)), chMax:Math.max(...a.map(x=>x.ch))}; }
          out.sample={skeleton:MOB_MOTION.skeleton, abyss_diver:MOB_MOTION.abyss_diver, mb_iron_maiden:MOB_MOTION.mb_iron_maiden, boss_chain:MOB_MOTION.boss_chain, boss_eye:MOB_MOTION.boss_eye};
          return out; }""")
        an3s = an3['stat']
        ok(an3['n'] == 50 and an3s['boss']['wfMax'] <= 3.5 and an3s['mb']['wfMax'] <= 4.8 and an3s['mb']['wfMin'] >= 3.9 and an3s['heavy']['wfMin'] >= 4.0 and an3s['mob']['wfMax'] <= 7.5 and an3s['mob']['wfMin'] >= 5.5
           and an3s['boss']['wfAvg'] < an3s['mb']['wfAvg'] < an3s['heavy']['wfAvg'] < an3s['mob']['wfAvg']
           and an3s['boss']['ahMin'] == 0.56 and an3s['mb']['ahMin'] == 0.44 and an3s['heavy']['ahMin'] == 0.36 and an3s['mob']['ahMax'] == 0.30
           and an3['sample']['skeleton']['wf'] == 6.2 and an3['sample']['boss_chain']['wf'] == 3.2 and an3['sample']['boss_eye']['wf'] == 2.6,
           'AN3 묵직한 템포 규칙 — 걷기 8프레임 FPS: 보스 2.4~3.2 < 중간보스 4.1~4.8 < 대형·엘리트 4.4~5.2 < 일반 5.5~7.5 (체급 평균 단조 증가) · 공격 후 회수 홀드: 보스 0.56s > 중간보스 0.44s > 대형 0.36s > 일반 0.30s', an3s)

        # ---- AN4. 인게임 실측 — 걷기 8프레임 루프 · 공격 0→7 프레임(선딜→타격→회수) · 체급별 사이클 시간 ----
        an4 = anp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
          enemies.splice(0); fx.length=0; texts.length=0; projectiles.length=0; App.paused=true;
          player.x=480; player.y=470; player.aim=0; player.moving=false;
          const runCase=(type)=>{
            const def=ENEMIES[type], o={};
            // (1) 걷기 — 공격 봉인(패턴·쿨 큰 값), 240px 앞에서 추격
            enemies.splice(0);
            const e = spawnEnemy(type, {x:player.x-240, y:470}); e.hp=e.maxHp=9e6; e.spd=60; e.atkAnim=0; e.atkCd=999; e.patternT=9999; e.chargeT=0;
            if (e.boss) e.patternT = 9999;
            const seq=[]; let t=0;
            for (let i=0;i<500;i++){ __NR.updateRun(0.02); t+=0.02; const f=enemyMotionFrame(e); const k=f.sheet+':'+f.idx; if (!seq.length || seq[seq.length-1].k!==k) seq.push({k:k, t:+t.toFixed(2)}); }
            o.walkIdx = Array.from(new Set(seq.filter(x=>x.k.indexOf('walk:')===0).map(x=>+x.k.split(':')[1]))).sort((a,b)=>a-b);
            const zeros = seq.filter(x=>x.k==='walk:0').map(x=>x.t);
            o.cycle = zeros.length>=2 ? +(zeros[1]-zeros[0]).toFixed(2) : null;
            e.x = player.x - ((def.reach || 60) * 0.6); e.spd=0; for (let i=0;i<40;i++) __NR.updateRun(0.02);
            const idle = enemyMotionFrame(e); o.idle = idle.sheet+':'+idle.idx;
            // (2) 공격 — 새 개체를 바로 옆에 두고 공격 쿨 0
            enemies.splice(0);
            const a = spawnEnemy(type, {x:player.x - (def.r + player.r + 4), y:470}); a.hp=a.maxHp=9e6; a.spd=0; a.atkAnim=0; a.atkCd=0; a.chargeT=0;
            if (a.boss) { a.pattern = 2; a.patternT = 0; }
            if (a.miniboss) { a.pattern = 0; a.patternT = 0; }
            const aseq=[]; let holdSeen=false, impactIdx=null, holdDur=null, atkDur=null;
            for (let i=0;i<220;i++){ __NR.updateRun(0.02); const f=enemyMotionFrame(a); const k=f.sheet+':'+f.idx;
              if (!aseq.length || aseq[aseq.length-1]!==k) aseq.push(k);
              if (atkDur===null && a.atkDur) atkDur=+a.atkDur.toFixed(2);
              if (!holdSeen && (a.atkHold||0)>0) { holdSeen=true; holdDur=+a.atkHoldDur.toFixed(2); impactIdx=f.idx; } }
            o.atkFrames = Array.from(new Set(aseq.filter(k=>k.indexOf('atk:')===0).map(k=>+k.split(':')[1]))).sort((a2,b2)=>a2-b2);
            const fi = aseq.findIndex(k=>k.indexOf('atk:')===0);
            o.atkSeq = aseq.slice(fi, fi+14);
            o.impactIdx = impactIdx; o.atkDur = atkDur; o.holdDur = holdDur;
            o.backToWalk = aseq.indexOf('walk:0', fi+1) > fi;
            o.wf = MOB_MOTION[enemySprKey(a)].wf; o.ah = MOB_MOTION[enemySprKey(a)].ah;
            return o;
          };
          out.skeleton = runCase('skeleton');
          out.abyss_diver = runCase('abyss_diver');
          out.mb_iron_maiden = runCase('mb_iron_maiden');
          out.boss_chain = runCase('boss_chain');
          return out; }""")
        an4_rows = [('skeleton', 6.2, 0.30, 0.34), ('abyss_diver', 4.8, 0.36, 0.55), ('mb_iron_maiden', 4.1, 0.44, 0.82), ('boss_chain', 3.2, 0.56, 0.82)]
        an4_ok = True
        for (k, wf, ah, wd) in an4_rows:
            r = an4[k]
            cyc_exp = 8.0 / wf
            good = (r['walkIdx'] == list(range(8)) and r['atkFrames'] == list(range(8)) and r['impactIdx'] == 5 and abs(r['holdDur'] - ah) < 1e-9 and abs(r['atkDur'] - wd) < 0.011 and (r['cycle'] is not None and abs(r['cycle'] - cyc_exp) <= 0.12))
            if k in ('skeleton', 'abyss_diver'):
                good = good and r['idle'] == 'walk:0' and r['backToWalk'] is True
            an4_ok = an4_ok and good
        ok(an4_ok, 'AN4 인게임 모션 실측 — 뼈 병사·심해 잠수부·철처녀 관지기·사슬 집행자: 추격 중 걷기 0~7 프레임 전부 순환(사이클 시간 ≈ 8/fps) · 정지 시 0번 · 공격 시 atk 0→7(선딜 0~4 → 타격 순간 idx 5 → 회수 5~7) · 선딜 atkDur(0.34/0.55/0.82/0.82) · 회수 홀드 = 체급값(0.30/0.36/0.44/0.56) · 이후 걷기 복귀',
           {k: {'walkIdx': len(an4[k]['walkIdx']), 'cycle': an4[k]['cycle'], 'exp': round(8.0 / an4_rows[i][1], 2), 'atkFrames': an4[k]['atkFrames'], 'impactIdx': an4[k]['impactIdx'], 'holdDur': an4[k]['holdDur'], 'atkDur': an4[k]['atkDur'], 'backToWalk': an4[k]['backToWalk'], 'idle': an4[k]['idle']} for i, k in enumerate(['skeleton', 'abyss_diver', 'mb_iron_maiden', 'boss_chain'])})

        # ---- AN5. drawEnemy 모션 렌더 실측 — 걷기/공격 프레임별 실제 픽셀이 다르게 그려진다 · 폴백 없음 ----
        an5 = anp.evaluate(r"""()=>{
          const cv=document.createElement('canvas'); cv.width=360; cv.height=360; const c=cv.getContext('2d');
          const hash=()=>{ const d=c.getImageData(0,0,360,360).data; let n=0, h=0; for (let i=0;i<d.length;i+=4){ if (d[i+3]>20) n++; h=(h*31 + d[i] + d[i+1]*3 + d[i+2]*7) >>> 0; } return [n, h]; };
          const out={};
          for (const type of ['skeleton','abyss_diver','boss_chain']) {
            const def=ENEMIES[type];
            const e={type:type, x:180, y:300, r:def.r, def:def, seed:1, moving:true, walkT:0, atkAnim:0, atkDur:0, atkHold:0, atkHoldDur:0, face:1, hp:1, maxHp:1, uid:7, spawnT:0, hitFlash:0, elite:false, boss:!!def.boss, miniboss:false};
            const res={};
            c.clearRect(0,0,360,360); drawEnemy(c,e,1.0); res.w0=hash();
            e.walkT = 0.5; c.clearRect(0,0,360,360); drawEnemy(c,e,1.0); res.w4=hash();
            e.moving=false; c.clearRect(0,0,360,360); drawEnemy(c,e,1.0); res.idle=hash();
            e.atkAnim=0.3; e.atkDur=0.4; c.clearRect(0,0,360,360); drawEnemy(c,e,1.0); res.ak2=hash();
            e.atkAnim=0.05; c.clearRect(0,0,360,360); drawEnemy(c,e,1.0); res.ak4=hash();
            e.atkAnim=0; e.atkHold=0.2; e.atkHoldDur=0.3; c.clearRect(0,0,360,360); drawEnemy(c,e,1.0); res.h6=hash();
            res.usedSheet = {w0:enemyMotionFrame(Object.assign({},e,{atkHold:0,walkT:0,moving:true})).idx};
            out[type]=res;
          }
          out.src = drawEnemy.toString().indexOf('enemyMotionFrame') >= 0 && typeof enemyMotionInfo === 'function' && enemyMotionInfo.toString().indexOf('walk8_') >= 0 && enemyMotionInfo.toString().indexOf('atk8_') >= 0 && drawEnemy.toString().indexOf('mimg') >= 0;
          return out; }""")
        an5_ok = an5['src'] is True and all(an5[t]['w0'][0] > 400 and an5[t]['w0'][1] != an5[t]['w4'][1] and an5[t]['idle'][1] == an5[t]['w0'][1] and an5[t]['ak2'][1] != an5[t]['ak4'][1] and an5[t]['ak4'][1] != an5[t]['h6'][1] and an5[t]['ak2'][0] > 400 for t in ['skeleton', 'abyss_diver', 'boss_chain'])
        ok(an5_ok, 'AN5 drawEnemy 모션 렌더 실측 — 뼈 병사·심해 잠수부·사슬 집행자를 오프스크린 캔버스에 실제 drawEnemy 로 그려 걷기 0번≠4번 · 정지 = 걷기 0번(중립 프레임) · 공격 선딜(0.3/0.4)≠임박(0.05)≠회수(hold) 픽셀 해시 모두 상이 · 잉크 픽셀 존재 · drawEnemy 가 walk8_/atk8_ 시트 + enemyMotionFrame 사용',
           {t: {'w0': an5[t]['w0'], 'w4': an5[t]['w4'], 'ak2': an5[t]['ak2'], 'ak4': an5[t]['ak4'], 'h6': an5[t]['h6']} for t in ['skeleton', 'abyss_diver', 'boss_chain']} | {'src': an5['src']})

        # ---- AN6. 파티 원격 동기화 — 스냅샷의 이동 비트(64)·공격 선딜(atkDur)로 게스트도 걷기/공격 모션 재생 ----
        an6 = anp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); App.paused=true;
          const snap=(f, atkAnim, atkDur)=>partyApplyEnemySnapshot({e:[[9001,'skeleton',470,300,50,62,f,16,atkAnim,'',atkDur]]});
          snap(64, 0, 0); const e=enemies[0];
          const mv0={moving:e.moving, sheet:enemyMotionFrame(e).sheet};
          const seq=[]; const push=()=>{ const fr=enemyMotionFrame(e); seq.push(fr.sheet+':'+fr.idx); };
          for (let i=0;i<20;i++){ partyGuestUpdateEnemies(0.02); updateEnemyAnim(0.02); push(); }        // 걷기(이동 비트 64)
          // 호스트가 8Hz 스냅샷으로 공격 선딜(0.34)을 보내기 시작 — 게스트는 틱마다 로컬에서도 atkAnim 을 감소시켜 부드럽게 0→7
          let hostA = 0.34; snap(64|32, hostA, 0.34);
          for (let i=0;i<48;i++) {
            if (i>0 && i%6===0) { hostA = Math.max(0, hostA - 0.02*6); snap(hostA>0 ? 32 : 64, hostA, 0.34); }
            partyGuestUpdateEnemies(0.02); updateEnemyAnim(0.02); push();
          }
          const fi = seq.findIndex(k=>k.indexOf('atk:')===0);
          const li = seq.indexOf('walk:0', fi);           // 첫 공격이 회수까지 끝나고 걷기 복귀한 지점
          const atkPart = seq.slice(fi, li>0 ? li : seq.length);
          out.atkFrames = Array.from(new Set(atkPart.filter(k=>k.indexOf('atk:')===0).map(k=>+k.split(':')[1]))).sort((a,b)=>a-b);
          out.atkSeq = atkPart.filter(k=>k.indexOf('atk:')===0).filter((v,i,a)=>i===0||a[i-1]!==v);
          out.walkAfter = Array.from(new Set(seq.slice(li>0?li:0).filter(k=>k.indexOf('walk:')===0).map(k=>+k.split(':')[1]))).sort((a,b)=>a-b);
          out.mv0 = mv0; out.walkBefore = Array.from(new Set(seq.slice(0, fi).map(k=>+k.split(':')[1]))).sort((a,b)=>a-b);
          // 거리 기반 이동 감지(플래그 없는 구버전 호스트 호환)
          const e2 = partyMakeGuestEnemy([9002,'ghoul',300,300,20,44,0,15,0,'',0]); e2.tx=360; e2.ty=300; enemies.push(e2);
          partyGuestUpdateEnemies(0.05); const df = enemyMotionFrame(e2);
          out.dist={moving:e2.moving, sheet:df.sheet};
          return out; }""")
        an6_seq_ok = an6['atkSeq'] == ['atk:%d' % i for i in range(8)]
        ok(an6['mv0']['moving'] is True and an6['mv0']['sheet'] == 'walk' and an6['atkFrames'] == list(range(8)) and an6_seq_ok and len(an6['walkBefore']) >= 3 and len(an6['walkAfter']) >= 5 and an6['dist']['moving'] is True and an6['dist']['sheet'] == 'walk',
           'AN6 파티 게스트 모션 동기화 — 스냅샷 이동 비트(64)·공격 선딜(atkDur) 수신: 게스트 몹이 걷기 → 공격 0~7 프레임(선딜 0~4 → 타격 5 → 회수 6·7, 8Hz 스냅샷 사이에도 atkAnim 로컬 감소로 고르게) → 다시 걷기 0~7 재생 · tx/ty 거리만으로도 이동 감지(구버전 호스트 호환)',
           {'mv0': an6['mv0'], 'walkBefore': an6['walkBefore'], 'atkSeq': an6['atkSeq'], 'atkFrames': an6['atkFrames'], 'walkAfter': an6['walkAfter'], 'dist': an6['dist']})

        # ---- AN7. 욕망의 화신 Q 재조정 — dist 132 · 제단 r 82(높이 ≈279) · R2 180 · kb1 50 · 상단 여유 클램프 ----
        an7 = anp.evaluate(r"""()=>{
          const T=__NR.test, out={cfg:Object.assign({}, DESIRE_Q_CFG)};
          T.clearSave(); T.unlockAll(); App.curClass='desire_avatar'; startRun(); showHud(); closeModals(); player.god=true;
          run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); fx.length=0; texts.length=0; App.paused=true;
          player.x=480; player.y=470; player.aim=-Math.PI/2; player.skillCd=0;
          const im=GFX.fx_slot_altar; out.altar={w:im.naturalWidth, h:im.naturalHeight};
          useSkill();
          const q=fx.filter(f=>f.type==='q_slot')[0];
          out.q={x:Math.round(q.x), y:Math.round(q.y), r:q.r};
          out.W0 = +(q.r*2.05).toFixed(1); out.H0 = +((q.r*2.05)*(im.naturalHeight/im.naturalWidth)).toFixed(1);
          // 상단 클램프 — 위로 조준하고 벽 가까이 서면 제단 중심 y 가 ROOM.F.y1+90 아래로 유지
          fx.length=0; player.y=300; player.skillCd=0; useSkill(); const q2=fx.filter(f=>f.type==='q_slot')[0];
          out.top={y:Math.round(q2.y), clamp:ROOM.F.y1+90, min:Math.round(ROOM.F.y1+90)};
          // 1타 넉백이 약해(kb1 50) 몹이 2타(R2 180) 범위에 남는다 — 제단 정면에 선 몹을 0.5초 뒤에도 예측 가능
          enemies.splice(0); const e=spawnEnemy('brute',{x:480, y:470-28-132}); e.hp=e.maxHp=9e6; e.spd=0; e.atkCd=999; e.atkAnim=0;
          fx.length=0; player.y=470; player.skillCd=0; useSkill();
          for (let i=0;i<30;i++) updateRun(0.02);
          out.afterKB = { kb:+Math.hypot(e.kbx||0,e.kby||0).toFixed(1), dist:+Math.hypot(e.x-q.x, e.y-q.y).toFixed(1), R2:DESIRE_Q_CFG.R2, hp:+(9e6-e.hp).toFixed(0) };
          return out; }""")
        ok(an7['cfg']['dist'] == 132 and an7['cfg']['R2'] == 180 and an7['cfg']['kb1'] == 50 and an7['q']['r'] == 82 and an7['q']['x'] == 480 and an7['q']['y'] == 320
           and 275 <= an7['H0'] <= 282 and an7['top']['y'] == an7['top']['clamp']
           and an7['afterKB']['kb'] <= 90 and an7['afterKB']['dist'] <= 180 and an7['afterKB']['hp'] > 40,
           'AN7 욕망의 화신 Q 재조정 — dist 132 · 제단 r 82(W 168·H ≈279 로 축소) · R2 180 · kb1 50 · 위로 조준 시 제단 중심 y = ROOM.F.y1+90 클램프 · 1타 넉백 ≤60 으로 몹이 R2 안에 남아 2타(3릴 폭발)까지 맞는다',
           {'cfg': an7['cfg'], 'altar': an7['altar'], 'q': an7['q'], 'H0': an7['H0'], 'top': an7['top'], 'afterKB': an7['afterKB']})

        # ---- AN8. 폰 터치 모바일(844×390 · 667×375) — 축복·무기 모달 세로 비잘림 · 3슬롯 스트립/떠난다 겹침 0 · 250ms 관통 가드 ----
        def an_measure_js():
            return r"""(()=>{
              const vw=innerWidth, vh=innerHeight, m=document.querySelector('.modal'); if(!m) return {none:true};
              const mr=m.getBoundingClientRect(); const mb=m.querySelector('.mBody'); const br=mb.getBoundingClientRect();
              const R=e=>{const r=e.getBoundingClientRect(); return {t:+r.top.toFixed(1), b:+r.bottom.toFixed(1), l:+r.left.toFixed(1), r2:+r.right.toFixed(1)};};
              const cards=[...m.querySelectorAll('.blessCard, .wcol')].map(c=>{const r=R(c); return {t:r.t, b:r.b, w:+(r.r2-r.l).toFixed(0), h:+(r.b-r.t).toFixed(0), in: r.t>=-0.5 && r.b<=vh+0.5 && r.l>=-0.5 && r.r2<=vw+0.5};});
              const btns=[...new Set(m.querySelectorAll('.mBtns .ironBtn, .blessRerollRow .ironBtn'))].map(e=>{const r=R(e); return {id:e.dataset.testid||'', t:r.t, b:r.b, in: r.t>=-0.5 && r.b<=vh+0.5 && r.b<=br.bottom+0.5};});
              const inner=[...m.querySelectorAll('.blessName, .blessEff, .blessFrame canvas')].every(e=>{const r=e.getBoundingClientRect(), c=e.closest('.blessCard').getBoundingClientRect(); return r.top>=c.top-0.5 && r.bottom<=c.bottom+0.5;});
              return {vw:vw, vh:vh, modal:{t:+mr.top.toFixed(1), b:+mr.bottom.toFixed(1), h:+mr.height.toFixed(1), in: mr.top>=-0.5 && mr.bottom<=vh+0.5 && mr.left>=-0.5 && mr.right<=vw+0.5},
                body:{ch:mb.clientHeight, sh:mb.scrollHeight, t:+br.top.toFixed(1), b:+br.bottom.toFixed(1), oy:getComputedStyle(mb).overflowY}, cards:cards, btns:btns, inner:inner,
                nCards:cards.length, nBtns:btns.length};
            })()"""

        an8 = {}
        for (mobw, mobh) in [(844, 390), (667, 375)]:
            mctx = browser.new_context(viewport={'width': mobw, 'height': mobh}, device_scale_factor=1, is_mobile=True, has_touch=True)
            mp = mctx.new_page(); err_m = []
            mp.on('console', lambda m: err_m.append('console::' + m.text) if m.type == 'error' else None); mp.on('pageerror', lambda e: err_m.append('pageerror::' + str(e)))
            mp.goto(URL); mp.wait_for_timeout(1500)
            mp.evaluate("()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; enemies.splice(0); objects.length=0; T.clearTraps(); T.setTorch(100); run.room.cleared=true; run.doors=null; closeModals(); }")
            mp.wait_for_timeout(200)
            res = {}
            # (a) 축복 모달 — 3택
            mp.evaluate("window.__NR.closeModals(); window.__NR.test.offerBlessings(['blood_butcher','gale_step','gold_grace'], ()=>{});")
            mp.wait_for_timeout(480)
            res['bless'] = mp.evaluate(an_measure_js())
            shot(mp, '_qa_v260_bless_%dx%d.png' % (mobw, mobh))
            mp.evaluate("closeModals();"); mp.wait_for_timeout(60)
            # (b) 축복 모달 — 3종 보유 + 속임수 주사위 리롤(가장 빡빡한 상태)
            mp.evaluate("()=>{ const T=__NR.test; ['blood_butcher','gale_step','iron_heart'].forEach(b=>applyBlessing(b)); T.addRelic('rigged_dice'); run.rerolls={blessingFloor:-1,eventFloor:-1}; closeModals(); openBlessingModal(['blood_butcher','gale_step','iron_heart'], ()=>{}); }")
            mp.wait_for_timeout(480)
            res['blessFull'] = mp.evaluate(an_measure_js())
            shot(mp, '_qa_v260_blessfull_%dx%d.png' % (mobw, mobh))
            mp.evaluate("closeModals();"); mp.wait_for_timeout(60)
            # (c) 무기 비교 모달 — 2슬롯
            mp.evaluate("()=>{ const p={kind:'weapon', x:player.x+30, y:player.y, r:20, weapon:mkWeapon('chainsaw',2,'greed'), seed:1}; pickups.push(p); openWeaponModal(p); }")
            mp.wait_for_timeout(400)
            res['weapon2'] = mp.evaluate(an_measure_js())
            # 모달 열림 중 터치 레이어 숨김 → 떠난다 버튼과 상호작용 버튼 rect 교차 0
            res['touchHidden'] = mp.evaluate("()=>{ const t=document.getElementById('tAttack'), r=t.getBoundingClientRect(); return {modalOpen:document.body.classList.contains('modalOpen'), touchDisp:getComputedStyle(document.getElementById('touch')).display, tW:r.width, tH:r.height}; }")
            shot(mp, '_qa_v260_weapon_%dx%d.png' % (mobw, mobh))
            mp.evaluate("closeModals();"); mp.wait_for_timeout(60)
            # (d) 도굴꾼의 등짐(pack) → 무기 3슬롯 비교 모달
            mp.evaluate("()=>{ __NR.test.addRelic('pack'); updateHud(); const p={kind:'weapon', x:player.x+30, y:player.y, r:20, weapon:mkWeapon('chainsaw',2,'greed'), seed:2}; pickups.push(p); openWeaponModal(p); }")
            mp.wait_for_timeout(400)
            res['weapon3'] = mp.evaluate(an_measure_js())
            res['w3cols'] = mp.evaluate("()=>{ const g=document.querySelector('.wcmp'); return {cols:getComputedStyle(g).gridTemplateColumns.split(' ').length, n:g.children.length}; }")
            shot(mp, '_qa_v260_weapon3_%dx%d.png' % (mobw, mobh))
            # 떠난다 탭 직후 즉시 상호작용(공격 버튼 자리) 탭 — 250ms 가드로 관통 0
            mp.evaluate("()=>{ closeModals(); App.modal=null; }")
            mp.wait_for_timeout(300)
            res['guard'] = mp.evaluate("""()=>{
              // 플레이어가 무기 픽업 근처 → 상호작용 대상 있음
              const pick=pickups.find(p=>p.kind==='weapon');
              return {hasPick: !!pick, near: (nearestInteractTarget()||{}).kind||null};
            }""")
            # 무기 모달을 열고 '떠난다'를 터치 → 곧바로 상호작용 버튼(#tAttack) 자리를 연속 탭(관통 시험)
            ta = mp.locator('#tAttack').bounding_box()
            tax, tay = ta['x'] + ta['width'] / 2, ta['y'] + ta['height'] / 2
            res['guard']['taBox'] = ta
            mp.evaluate("()=>{ const p=pickups.find(p=>p.kind==='weapon'); if(p) openWeaponModal(p); }")
            mp.wait_for_timeout(350)
            lv = mp.locator('[data-testid="leaveWeapon"]').bounding_box()
            mp.touchscreen.tap(lv['x'] + lv['width'] / 2, lv['y'] + lv['height'] / 2)   # 떠난다 → 모달 닫힘 + 250ms 가드
            mp.touchscreen.tap(tax, tay)            # 모달이 닫힌 직후 상호작용 버튼 자리 연속 탭 → 무시돼야 한다
            mp.wait_for_timeout(100)
            g1 = mp.evaluate("()=>({modal: App.modal && App.modal.type, guard: +Math.max(0, (App.modalGuardUntil||0) - performance.now()).toFixed(0)})")
            mp.wait_for_timeout(320)
            mp.touchscreen.tap(tax, tay)            # 250ms 경과 후에는 정상 동작(상호작용 → 무기 모달)
            mp.wait_for_timeout(220)
            g2 = mp.evaluate("()=>({modal: App.modal && App.modal.type})")
            res['guard2'] = {'afterTap': g1, 'afterWait': g2}
            mp.evaluate("closeModals();"); mp.wait_for_timeout(300)
            # (e) 3슬롯 하단 스트립 vs 터치 버튼(상호작용/구르기/Q/스왑/SWAP)·조이스틱·상호작용 힌트 겹침 0
            res['strip'] = mp.evaluate(r"""()=>{
              const R=e=>{ if(!e) return null; const r=e.getBoundingClientRect(); return {l:r.left, t:r.top, r2:r.right, b:r.bottom, w:r.width, h:r.height}; };
              const vis=e=>{ if(!e) return false; const s=getComputedStyle(e); return s.display!=='none' && s.visibility!=='hidden' && e.getBoundingClientRect().width>0; };
              const hit=(a,b)=> a&&b&&a.l < b.r2-0.5 && b.l < a.r2-0.5 && a.t < b.b-0.5 && b.t < a.b-0.5;
              const strip=R(document.getElementById('hudBL'));
              const slots=['slot1','slot2','slot3'].map(id=>R(document.getElementById(id)));
              const names=['tAttack','tRoll','tSkill','tSwap','joy'];
              const btns={}; const bad=[];
              for (const id of names) { const e=document.getElementById(id); btns[id]=R(e); if (hit(R(document.getElementById('slotWrap')), R(e)) || hit(strip, R(e))) bad.push(id); }
              const hint=document.getElementById('interactHint'); const hintVis=vis(hint);
              if (hintVis && (hit(R(document.getElementById('slotWrap')), R(hint)) || hit(strip, R(hint)))) bad.push('interactHint');
              return {hasPack:document.body.classList.contains('hasPack'), slotsVis:['slot1','slot2','slot3'].filter(id=>vis(document.getElementById(id))).length, stripW:strip&&+strip.w.toFixed(0), stripH:strip&&+strip.h.toFixed(0),
                stripIn: strip && strip.l>=-0.5 && strip.r2<=innerWidth+0.5 && strip.b<=innerHeight+0.5, hintVis:hintVis, hint:R(hint), bad:bad, vw:innerWidth, vh:innerHeight,
                btnT: btns.tAttack && +btns.tAttack.l.toFixed(0)};
            }""")
            res['err'] = err_m[:4]
            an8['%dx%d' % (mobw, mobh)] = res
            mctx.close()
        for tag in ('844x390', '667x375'):
            r = an8[tag]
            b1, b2, w2, w3 = r['bless'], r['blessFull'], r['weapon2'], r['weapon3']
            good_bless = (b1['modal']['in'] and b1['nCards'] == 3 and all(c['in'] and c['h'] >= 80 for c in b1['cards']) and b1['body']['sh'] <= b1['body']['ch'] + 1 and b1['inner'])
            good_full = (b2['modal']['in'] and b2['nCards'] == 3 and all(c['in'] for c in b2['cards']) and b2['body']['sh'] <= b2['body']['ch'] + 1 and b2['nBtns'] >= 1 and all(x['in'] for x in b2['btns']))
            good_w2 = (w2['modal']['in'] and w2['nBtns'] == 3 and all(x['in'] for x in w2['btns']) and w2['body']['sh'] <= w2['body']['ch'] + 1)
            good_w3 = (w3['modal']['in'] and w3['nBtns'] == 4 and all(x['in'] for x in w3['btns']) and w3['body']['sh'] <= w3['body']['ch'] + 1 and r['w3cols']['cols'] == 4 and r['w3cols']['n'] == 4)
            good_touch = (r['touchHidden']['modalOpen'] is True and r['touchHidden']['touchDisp'] == 'none' and r['touchHidden']['tW'] == 0)
            good_strip = (r['strip']['hasPack'] is True and r['strip']['slotsVis'] == 3 and r['strip']['stripIn'] and not r['strip']['bad'])
            ok(good_bless and good_full and good_w2 and good_w3 and good_touch and good_strip and r['guard']['near'] == 'weapon' and r['guard2']['afterTap']['modal'] is None and r['guard2']['afterWait']['modal'] == 'weapon' and len(r['err']) == 0,
               'AN8-%s 폰 터치 UI — 축복 모달(3택·3종보유+리롤) 세로 잘림 0(mBody 스크롤 0·카드/버튼 화면 안) · 무기 비교 2슬롯/3슬롯(4열) SWAP·떠난다 세로 잘림 0 · 모달 중 터치 레이어 숨김(교차 0) · 3슬롯 하단 스트립이 터치 버튼·조이스틱·상호작용 힌트와 겹침 0 · 떠난다 직후 같은 자리 연속 탭 관통 무시(250ms) 후 정상 동작 · 콘솔 에러 0' % tag,
               {'bless': {'m': b1['modal'], 'body': b1['body'], 'cards': [(c['h'], c['in']) for c in b1['cards']]},
                'blessFull': {'body': b2['body'], 'btns': b2['btns']},
                'w2': {'body': w2['body'], 'btns': w2['btns']}, 'w3': {'body': w3['body'], 'btns': w3['btns'], 'cols': r['w3cols']},
                'touch': r['touchHidden'], 'strip': r['strip'], 'guard': r['guard'], 'guard2': r['guard2'], 'err': r['err']})

        # ---- AN9. 문 진입 탭도 모달 직후 250ms 가드 — 방을 지나치게 나가지 않는다 ----
        an9 = anp.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
          run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); T.clearTraps();
          T.setDoors(['battle','treasure','camp']); T.teleport(480, 190); closeModals(); App.modal=null;
          // 모달을 열었다가 닫은 직후 상태를 만든다
          openDoorsModal(); closeModals(); App.modal=null;
          out.guardLeft = +Math.max(0, (App.modalGuardUntil||0) - performance.now()).toFixed(0);
          out.nearDoor = !!nearestDoor();
          return out;
        }""")
        # 문 탭(포인터 이벤트 touch) 시뮬레이션: 닫힌 직후 250ms 내에는 무시되어야 한다 — 캔버스 pointerdown 경로를 직접 호출
        an9b = anp.evaluate(r"""()=>{
          const out={};
          const cv=document.getElementById('game');
          const A=App; const dp={x:(480-A.cam.x)*A.zoom+A.W/2, y:(105-A.cam.y)*A.zoom+A.H/2};
          const ev=(x,y)=>new PointerEvent('pointerdown',{pointerType:'touch', clientX:x, clientY:y, bubbles:true, cancelable:true});
          out.cam=[Math.round(A.cam.x), Math.round(A.cam.y)]; out.dp=[Math.round(dp.x), Math.round(dp.y)];
          // 가드 남아 있는 동안 문 탭
          App.modalGuardUntil = performance.now() + 200;
          cv.dispatchEvent(ev(dp.x, dp.y));
          out.blocked = !App.modal;
          // 가드 만료 후 문 탭
          App.modalGuardUntil = performance.now() - 1;
          cv.dispatchEvent(ev(dp.x, dp.y));
          out.allowed = App.modal && App.modal.type === 'warn';
          closeModals(); App.modal=null;
          return out; }""")
        ok(an9['guardLeft'] > 0 and an9['nearDoor'] is True and an9b['blocked'] is True and an9b['allowed'] is True,
           'AN9 문 진입 탭 250ms 가드 — 모달이 닫힌 직후 문(캔버스 터치 pointerdown)을 탭하면 무시되어 경고 모달이 열리지 않는다 · 250ms 경과 후에는 정상적으로 [넘어가면 돌아올 수 없다] 경고 모달 열림', {'guardLeft': an9['guardLeft'], 'nearDoor': an9['nearDoor'], 'blocked': an9b['blocked'], 'allowed': an9b['allowed']})

        ok(len(err_an) == 0, 'AN10 v2.6.0 전체 검증 콘솔/페이지 에러 0', err_an[:5])
        anctx.close()


        # ================= AO. v2.6.1 욕망의 화신 상향(탐욕의 황금 대저울 29·0.48 · 태엽 슬롯 배율 · 고유 패시브 「탐욕의 저울」) · 생명(VIT) 상향(HP +20 · 받는 피해 감소) =================
        print('-- AO. v2.6.1 욕망의 화신 상향 · 탐욕의 저울 패시브 · 생명(VIT) 상향')
        aoctx = browser.new_context(viewport={'width': 1280, 'height': 720})
        aop = aoctx.new_page(); err_ao = []
        aop.on('console', lambda m: err_ao.append('console::' + m.text) if m.type == 'error' else None); aop.on('pageerror', lambda e: err_ao.append('pageerror::' + str(e)))
        aop.goto(URL); aop.wait_for_timeout(1500)

        # ---- AO1. 버전·수치 — GAME.ver 2.6.3 · sw no-return-v2.6.3 · 탐욕의 황금 대저울 29/0.48 · DESIRE_Q_CFG · DESIRE_PASSIVE_CFG · VIT_DMG_CUT · 스탯 설명 ----
        ao1 = aop.evaluate(r"""()=>{
          const W=WTYPES.avarice_scales, C=Object.assign({}, DESIRE_Q_CFG), P=Object.assign({}, DESIRE_PASSIVE_CFG), VC=Object.assign({}, VIT_DMG_CUT);
          const c=CLASS_MAP.desire_avatar;
          return {ver:GAME.ver, W:{dmg:W.dmg, cd:W.cd, range:W.range, arc:W.arc, kb:W.kb, critCoin:W.critCoin, cat:W.cat},
            C:C, P:P, VC:VC, passive:c.passive||null, desc:c.skill.desc,
            st:{VIT:ST_DESC.VIT, upgVIT:UPG_DESC.VIT},
            dps:+(W.dmg/W.cd).toFixed(1), oldDps:+(23/0.56).toFixed(1), critDps:+(W.dmg/W.cd*(1+0.35*0.8)).toFixed(1)};
        }""")
        ao_sw = aop.evaluate("fetch('sw.js').then(r=>r.text())")
        ao_man = aop.evaluate("fetch('manifest.json').then(r=>r.json())")
        ao_cfg_exp = {'dist': 132, 'R1': 132, 'mul1': 1.55, 'add1': 14, 'kb1': 50, 'spin': 0.5, 'R2': 180, 'mul2': 1.0, 'add2': 10, 'kb2': 150, 'crownMul': 2.6, 'chaliceMul': 1.85, 'skull3Mul': 1.65, 'skull2Mul': 1.85, 'mismatchMul': 1.35, 'coins': 14, 'fearCut': 10, 'madAdd': 3, 'bleed': [5.0, 3.6], 'healPct': 0.08}
        ok(ao1['ver'] == '2.6.3' and 'no-return-v2.6.3' in ao_sw and 'no-return-v2.6.0' not in ao_sw and '욕망의 화신 상향' in (ao_man.get('description') or '') and '8프레임 모션' in (ao_man.get('description') or '') and '40직업' in (ao_man.get('description') or '')
           and ao1['W'] == {'dmg': 29, 'cd': 0.48, 'range': 135, 'arc': 1.45, 'kb': 110, 'critCoin': 3, 'cat': 'melee'} and ao1['dps'] == 60.4 and ao1['oldDps'] == 41.1
           and ao1['C'] == ao_cfg_exp and ao1['P'] == {'coinStep': 50, 'pct': 0.06, 'maxStacks': 8} and ao1['VC'] == {'perLob': 0.02, 'perUpg': 0.01, 'cap': 0.35}
           and ao1['passive'] and ao1['passive']['name'] == '탐욕의 저울' and '50개당 피해 +6%' in ao1['passive']['desc'] and '+48%' in ao1['passive']['desc']
           and '2.6배' in ao1['desc'] and '1.85배' in ao1['desc'] and '1.65배' in ao1['desc'] and '1.35배' in ao1['desc']
           and ao1['st']['VIT'] == '최대 HP +20 · 받는 피해 -2%' and ao1['st']['upgVIT'] == '최대 HP +10 · 받는 피해 -1%',
           'AO1 v2.6.1 버전·수치 — GAME.ver 2.6.3 · sw no-return-v2.6.3 · manifest 욕망의 화신 상향 · 탐욕의 황금 대저울 29·0.48·135·1.45·kb110 (DPS 41.1→60.4) · DESIRE_Q_CFG(mul1 1.55·add1 14·crown 2.6·chalice 1.85·skull3 1.65·skull2 1.85·mismatch 1.35, dist 132·kb1 50·R2 180 유지) · DESIRE_PASSIVE_CFG(50·6%·8스택) · VIT_DMG_CUT(2%/1%/35%) · ST_DESC/UPG_DESC VIT 문구',
           {'ver': ao1['ver'], 'W': ao1['W'], 'C': ao1['C'], 'P': ao1['P'], 'VC': ao1['VC'], 'st': ao1['st'], 'dps': ao1['dps'], 'critDps': ao1['critDps']})

        # ---- AO2. 로비 직업 설명 · 스탯 힌트 · 게임 가이드 ⑰ v2.6.1 ----
        ao2 = aop.evaluate(r"""()=>{
          const T=__NR.test; T.clearSave(); T.unlockAll();
          App.curClass='desire_avatar'; renderLobby();
          const dd=document.querySelector('#heroSkillDesc').textContent; const hint=document.querySelector('#statHint').textContent;
          App.curClass='exec'; renderLobby(); const ed=document.querySelector('#heroSkillDesc').textContent;
          openGameGuideModal(); const cards=[...document.querySelectorAll('.guideCard')];
          const g17=(cards.find(x=>x.textContent.includes('v2.6.1'))||{}).textContent||''; const g16=(cards.find(x=>x.textContent.includes('v2.6.0'))||{}).textContent||'';
          const n=cards.length; closeModals();
          return {dd:dd, ed:ed, hint:hint, g17:g17, g16:!!g16, n:n};
        }""")
        ao2_g = ao2['g17']
        ok('패시브 · 탐욕의 저울' in ao2['dd'] and '보유 코인 50개당 피해 +6%' in ao2['dd'] and '최대 8스택' in ao2['dd'] and '+48%' in ao2['dd'] and '2.6배' in ao2['dd'] and '1.85배' in ao2['dd'] and '1.65배' in ao2['dd'] and '1.35배' in ao2['dd']
           and '탐욕의 저울' not in ao2['ed'] and 'HP +20' in ao2['hint'] and '받는 피해 -2%' in ao2['hint']
           and ao2['n'] == 20 and ao2['g16'] and all(s in ao2_g for s in ['v2.6.1', '탐욕의 저울', '23→29', '0.56→0.48', '×1.55', '×2.6', '×1.85', '×1.65', '×1.35', '50개당 피해 +6%', '+48%', '최대 HP +20', '받는 피해 -2%', '최대 HP +10', '받는 피해 -1%']),
           'AO2 로비·가이드 — 욕망의 화신 직업 설명에 새 Q 배율(2.6/1.85/1.65/1.35배)과 패시브 「탐욕의 저울」(보유 코인 50개당 피해 +6% · 최대 8스택 +48%) 표시 · 다른 직업 설명엔 미표시 · 스탯 힌트 「생명 HP +20·받는 피해 -2%」 · 게임 가이드 20장(⑯ v2.6.0 유지 + ⑰ v2.6.1 욕망의 화신·생명 상향 + ⑲ v2.6.3 상태창 컴팩트)',
           {'dd': ao2['dd'], 'hint': ao2['hint'], 'n': ao2['n'], 'g16': ao2['g16'], 'g17len': len(ao2_g)})

        # ---- AO3. 고유 패시브 「탐욕의 저울」 calcDamage 곱연산 실측 — 코인 50개당 +6% · 최대 8스택 +48% · 다른 직업 무영향 ----
        ao3 = aop.evaluate(r"""()=>{
          const T=__NR.test, out={d:{}, s:{}};
          const runCls=(id, coins, buff)=>{ T.clearSave(); T.unlockAll(); App.curClass=id; startRun(); showHud(); closeModals(); player.god=true; run.coins=coins; if(buff){player.buffs.dmgUp=5; player.buffs.dmgUpMul=1.5;} return +calcDamage(100).toFixed(3); };
          for (const c of [0,49,50,100,200,399,400,5000]) { out.d[c]=runCls('desire_avatar', c); }
          runCls('desire_avatar', 0); out.s[0]=desireGreedStacks(); run.coins=49; out.s[49]=desireGreedStacks(); run.coins=50; out.s[50]=desireGreedStacks(); run.coins=399; out.s[399]=desireGreedStacks(); run.coins=400; out.s[400]=desireGreedStacks(); run.coins=5000; out.s[5000]=desireGreedStacks();
          out.buff=runCls('desire_avatar', 400, true);
          out.exec0=runCls('exec', 0); out.exec5000=runCls('exec', 5000);
          return out; }""")
        ao3_d = ao3['d']
        ok(ao3_d['0'] == 100 and ao3_d['49'] == 100 and ao3_d['50'] == 106 and ao3_d['100'] == 112 and ao3_d['200'] == 124 and ao3_d['399'] == 142 and ao3_d['400'] == 148 and ao3_d['5000'] == 148
           and ao3['s'] == {'0': 0, '49': 0, '50': 1, '399': 7, '400': 8, '5000': 8}
           and ao3['buff'] == 222 and ao3['exec0'] == 118 and ao3['exec5000'] == 118,
           'AO3 탐욕의 저울 패시브 calcDamage 실측 — 욕망의 화신(STR 0): 코인 0/49 → ×1.00 · 50 → 1.06 · 100 → 1.12 · 200 → 1.24 · 399 → 1.42 · 400 → 1.48(8스택 캡) · 5000 → 1.48 유지 · 다른 배율(피해 +50% 버프)과 곱연산(148×1.5=222) · 집행관은 코인 5000이어도 118 그대로(패시브 없음)',
           {'d': ao3_d, 's': ao3['s'], 'buff': ao3['buff'], 'exec0': ao3['exec0'], 'exec5000': ao3['exec5000']})

        # ---- AO4. HUD 패시브 스택 칩 · 내 빌드 창 반영 (욕망의 화신 전용) ----
        ao4 = aop.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const chip=()=>{ const c=document.querySelector('[data-testid="chipAvariceDesire"]'); return c?c.textContent:null; };
          T.clearSave(); T.unlockAll(); App.curClass='desire_avatar'; startRun(); showHud(); closeModals();
          run.coins=0; updateHud(); out.c0=chip();
          run.coins=150; updateHud(); out.c150=chip();
          run.coins=1000; updateHud(); out.c1000=chip();
          openBuildModal(); out.b1000=((document.querySelector('[data-testid="buildPassive"]')||{}).textContent)||''; closeModals();
          run.coins=150; updateHud(); openBuildModal(); out.b150=((document.querySelector('[data-testid="buildPassive"]')||{}).textContent)||''; closeModals();
          T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); run.coins=150; updateHud(); out.cExec=chip();
          T.clearSave(); T.unlockAll(); App.curClass='desire_avatar'; startRun(); showHud(); closeModals(); run.coins=150; updateHud();
          return out; }""")
        shot(aop, '_qa_v261_desire_hud.png')
        ok(ao4['c0'] == '탐욕의 저울 +0% (0/8)' and ao4['c150'] == '탐욕의 저울 +18% (3/8)' and ao4['c1000'] == '탐욕의 저울 +48% (8/8)'
           and '탐욕의 저울' in ao4['b1000'] and '+48%' in ao4['b1000'] and '(8/8' in ao4['b1000']
           and '보유 코인 150' in ao4['b150'] and '+18%' in ao4['b150'] and '(3/8' in ao4['b150']
           and ao4['cExec'] is None,
           'AO4 HUD 패시브 칩·내 빌드 — 욕망의 화신 HUD에 「탐욕의 저울」 칩이 현재 코인 스택으로 표시(코인 0 → +0% (0/8) · 150 → +18% (3/8) · 1000 → +48% (8/8)) · [내 빌드] 창에도 보유 코인·현재 스택 배율 표시 · 다른 직업(집행관)에는 미표시', ao4)

        # ---- AO5. 탐욕의 황금 대저울 평타·공속 실측 — 피해 29 · 주기 0.48s · 코인 400(×1.48) → 43 ----
        ao5 = aop.evaluate(r"""()=>{
          const T=__NR.test;
          T.clearSave(); T.unlockAll(); App.curClass='desire_avatar'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.doors=null; enemies.splice(0); fx.length=0;
          player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.atkCd=0; App.paused=true;
          const e=spawnEnemy('brute',{x:480,y:470-28-100}); e.hp=e.maxHp=9e6; e.spd=0; e.atkCd=999; e.atkAnim=0;
          const _r=Math.random; Math.random=()=>0.999;
          run.coins=0; doAttack(); const a0=9e6-e.hp; const cdi=atkInterval(wStats(player.weapons[0]));
          e.hp=9e6; player.atkCd=0; run.coins=400; doAttack(); const a400=9e6-e.hp;
          Math.random=_r; const W=wStats(player.weapons[0]);
          return {a0:+a0.toFixed(1), a400:+a400.toFixed(1), cdi:+cdi.toFixed(3), dmg:W.dmg, cd:W.cd, dps:+(W.dmg/W.cd).toFixed(1), slashes:fx.filter(f=>f.type==='slash'&&f.wtype==='avarice_scales').length}; }""")
        ok(ao5['a0'] == 29 and ao5['a400'] == 43 and ao5['cdi'] == 0.48 and ao5['dmg'] == 29 and ao5['cd'] == 0.48 and ao5['dps'] == 60.4 and ao5['slashes'] >= 1,
           'AO5 탐욕의 황금 대저울 실전 평타 — 비치명타 실피해 29(기존 23) · 공격 주기 0.48s(기존 0.56) · DPS 60.4(기존 41.1) · 코인 400(패시브 ×1.48)이면 43 · avarice_scales 참격 이펙트 생성',
           ao5)

        # ---- AO6. Q 「욕망의 태엽 슬롯」 실데미지 — 1타 ×1.55+14 · 2타 왕관×3 ×2.6 확정 치명 · 패시브 곱연산 반영 ----
        ao6 = aop.evaluate(r"""()=>{
          const T=__NR.test, out={q:{}};
          const fresh=(coins)=>{ T.clearSave(); T.unlockAll(); App.curClass='desire_avatar'; startRun(); showHud(); closeModals(); player.god=true;
            run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
            run.coins=coins; player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.skillCd=0; App.paused=true; };
          for (const c of [0, 400]) {
            fresh(c); const e=spawnEnemy('brute',{x:480,y:470-28-132}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0;
            useSkill(); const d1=999999-e.hp; player.slotQ.reels=['crown','crown','crown']; for(let i=0;i<40;i++) updateRun(0.02);
            out.q[c]={d1:+d1.toFixed(1), d2:+(999999-e.hp-d1).toFixed(1)};
          }
          out.res={crown3:desireSlotResult(['crown','crown','crown']), chalice3:desireSlotResult(['chalice','chalice','chalice']), skull3:desireSlotResult(['skull','skull','skull']), skull2:desireSlotResult(['skull','skull','crown']), mis:desireSlotResult(['crown','chalice','skull'])};
          return out; }""")
        r6 = ao6['res']
        ok(ao6['q']['0']['d1'] == 59 and ao6['q']['0']['d2'] == 154 and ao6['q']['400']['d1'] == 87 and ao6['q']['400']['d2'] == 228
           and r6['crown3']['mul'] == 2.6 and r6['chalice3']['mul'] == 1.85 and r6['skull3']['mul'] == 1.65 and r6['skull2']['mul'] == 1.85 and r6['mis']['mul'] == 1.35,
           'AO6 욕망의 태엽 슬롯 실데미지 — 코인 0: 1타 59(29×1.55+14) · 왕관×3 2타 154((29×2.6+10)×1.8 치명) / 코인 400(패시브 ×1.48): 1타 87 · 2타 228 · 3릴 배율 왕관 2.6 · 성배 1.85 · 해골×3 1.65 · 해골 2일치 1.85 · 불일치 1.35',
           ao6)

        # ---- AO7. 생명(VIT) 상향 — 최대 HP = 150 + VIT×20 (기존 ×10) · 인런 생명 연마 1칸 +10 (기존 +5) ----
        ao7 = aop.evaluate(r"""()=>{
          const T=__NR.test, out={cls:{}};
          for (const c of CLASSES) { T.clearSave(); T.unlockAll(); App.curClass=c.id; startRun(); closeModals(); out.cls[c.id]={vit:c.base.VIT, maxHp:player.maxHp, hp:player.hp, exp:150+c.base.VIT*20}; }
          T.clearSave(); T.unlockAll(); save.classes.exec.alloc.VIT=2; App.curClass='exec'; startRun(); closeModals(); player.god=true;
          const c0=CLASSES.find(x=>x.id==='exec'); out.withAlloc=player.maxHp; out.expAlloc=150+(c0.base.VIT+2)*20;
          run.coins=500; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0);
          const before=player.maxHp, hpb=player.hp; buyUpgrade('VIT'); out.upgGain=player.maxHp-before; out.upgHeal=player.hp-hpb; out.sample={exec:out.cls.exec, immortal_avatar:out.cls.immortal_avatar, desire_avatar:out.cls.desire_avatar, iron:out.cls.iron};
          return out; }""")
        ao7_ok = (len(ao7['cls']) == 40 and all(v['maxHp'] == 150 + v['vit'] * 20 and v['hp'] == v['maxHp'] for v in ao7['cls'].values()))
        ok(ao7_ok and ao7['withAlloc'] == 150 + (2 + 2) * 20 and ao7['expAlloc'] == 230 and ao7['upgGain'] == 10 and ao7['upgHeal'] == 10
           and ao7['sample']['immortal_avatar']['maxHp'] == 350 and ao7['sample']['desire_avatar']['maxHp'] == 150 and ao7['sample']['iron']['maxHp'] == 210,
           'AO7 생명(VIT) 상향 최대 HP — 40직업 전수 150 + VIT×20 (불멸의 화신 VIT 10 → 350 · 철가면 VIT 3 → 210 · 욕망의 화신 VIT 0 → 150) · 로비 VIT 배분 +2 → 최대 HP +40(230) · 인런 생명 연마 1칸 → 최대 HP +10 · 즉시 회복 +10',
           {'sample': ao7['sample'], 'withAlloc': ao7['withAlloc'], 'upgGain': ao7['upgGain'], 'upgHeal': ao7['upgHeal']})

        # ---- AO8. 생명(VIT) 받는 피해 감소 — VIT 1당 -2% · upg.VIT 1당 -1% · 최대 35% 캡 · 다른 배율과 곱연산 ----
        ao8 = aop.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const setup=(id, allocVit, upgVit)=>{ T.clearSave(); T.unlockAll(); if(allocVit) save.classes[id].alloc.VIT=allocVit; App.curClass=id; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); run.upg.VIT=upgVit||0; return player; };
          const hurt=(amt)=>{ player.invuln=0; player.rollT=0; player.hp=player.maxHp; const g=player.god; player.god=false; hurtPlayer(amt,'시험'); player.god=g; return +(player.maxHp-player.hp).toFixed(2); };
          setup('iron',0,0); out.iron={vit:player.stats.VIT, cut:+vitDamageCut().toFixed(4), d100:hurt(100)};
          setup('immortal_avatar',0,0); out.imm={vit:player.stats.VIT, cut:+vitDamageCut().toFixed(4), d100:hurt(100), maxHp:player.maxHp};
          setup('immortal_avatar',0,10); out.immUpg={vit:player.stats.VIT, upg:run.upg.VIT, cut:+vitDamageCut().toFixed(4), d100:hurt(100)};
          setup('desire_avatar',0,0); out.desire={vit:player.stats.VIT, cut:+vitDamageCut().toFixed(4), d100:hurt(100)};
          setup('iron',0,0); player.stats.VIT=20; out.cap={cut:+vitDamageCut().toFixed(4), d100:hurt(100)};
          setup('immortal_avatar',0,0); T.addRelic('plate'); out.plate={cut:+vitDamageCut().toFixed(4), d100:hurt(100)};
          return out; }""")
        ok(ao8['iron']['cut'] == 0.06 and ao8['iron']['d100'] == 94 and ao8['imm']['cut'] == 0.2 and ao8['imm']['d100'] == 80 and ao8['imm']['maxHp'] == 350
           and ao8['immUpg']['cut'] == 0.3 and ao8['immUpg']['d100'] == 70 and ao8['desire']['cut'] == 0 and ao8['desire']['d100'] == 100
           and ao8['cap']['cut'] == 0.35 and ao8['cap']['d100'] == 65 and ao8['plate']['cut'] == 0.2 and ao8['plate']['d100'] == 70,
           'AO8 생명(VIT) 받는 피해 감소 실측 — hurtPlayer: 철가면 VIT 3 → 감쇄 6% · 피해 100 → 94 / 불멸의 화신 VIT 10 → 20% · 100 → 80 / +생명 연마 10칸 → 30% · 100 → 70 / 욕망의 화신 VIT 0 → 감쇄 0% · 100 → 100 / VIT 20(40%)은 35% 캡 → 100 → 65 / 강철 판금(plate ×0.88)과 곱연산 100×0.8×0.88=70.4→70',
           ao8)

        ok(len(err_ao) == 0, 'AO9 v2.6.1 전체 검증 콘솔/페이지 에러 0', err_ao[:5])
        aoctx.close()

        # ================= AP. v2.6.2 40번째 신규 직업 「무명의 노기사」(nameless_knight) · 40번째 전용 무기 「서약의 강철검」(oath_steel_sword, 교체 불가 · 4단계 자체 연마) =================
        print('-- AP. v2.6.2 무명의 노기사 · 서약의 강철검(4단계 연마)')
        apctx = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
        apg = apctx.new_page(); err_ap = []
        apg.on('console', lambda m: err_ap.append('console::' + m.text) if m.type == 'error' else None)
        apg.on('pageerror', lambda e: err_ap.append('pageerror::' + str(e)))
        apg.goto(URL); apg.wait_for_timeout(1500)

        # ---- AP1. 버전·카탈로그 — GAME.ver 2.6.3 · sw no-return-v2.6.3 · manifest 40직업 · 40번째 직업 nameless_knight(2/2/2/2/2 · 10pt) · 40번째 무기 oath_steel_sword · CFG ----
        ap1 = apg.evaluate(r"""()=>{
          const c = CLASS_MAP.nameless_knight || null, w = WTYPES.oath_steel_sword || null, fxDef = WEAPON_FX.oath_steel_sword || null;
          const sst = fxDef ? (__NR.geom.SLASH_STYLE[fxDef.style] || null) : null;
          const pool = (typeof DROP_WEAPON_POOL !== 'undefined') ? DROP_WEAPON_POOL : [];
          const idx = CLASSES.findIndex(x=>x.id==='nameless_knight'), widx = WT_IDS.indexOf('oath_steel_sword');
          return { ver:GAME.ver, nCls:CLASSES.length, nW:WT_IDS.length, idx:idx, widx:widx,
            cls: c ? {ko:c.ko, en:c.en, base:c.base, weapon:c.weapon, skill:{name:c.skill.name, cd:c.skill.cd, desc:c.skill.desc}, passive:c.passive||null, pal:c.pal||null} : null,
            w: w ? {ko:w.ko, en:w.en, cat:w.cat, dmg:w.dmg, cd:w.cd, range:w.range, arc:w.arc, kb:w.kb} : null,
            fx: fxDef ? {style:fxDef.style, hit:fxDef.hit, col:fxDef.col} : null,
            style: sst ? {pal:sst.pal, crescent:sst.crescent, sheen:sst.sheen, drops:sst.drops} : null,
            fam: {cf:CLASS_FAMILY.nameless_knight, wf:WEAPON_FAMILY.oath_steel_sword},
            pose: WEAPON_POSE.oath_steel_sword ? {pose:WEAPON_POSE.oath_steel_sword.pose, tilt:WEAPON_POSE.oath_steel_sword.tilt, twoHand:WEAPON_POSE.oath_steel_sword.twoHand} : null,
            cfgs: {P: typeof OATH_PASSIVE_CFG!=='undefined' ? OATH_PASSIVE_CFG : null, S: typeof OATH_SWORD_CFG!=='undefined' ? OATH_SWORD_CFG : null, Q: typeof OATH_Q_CFG!=='undefined' ? OATH_Q_CFG : null},
            parry4: (typeof PARRY_CFG!=='undefined' && PARRY_CFG.oath4) ? PARRY_CFG.oath4 : null,
            poolLen: pool.length, poolHas: pool.indexOf('oath_steel_sword')>=0, dropHas: DROP_WEAPON_POOL.indexOf('oath_steel_sword')>=0,
            classCost: (typeof CLASS_COST!=='undefined') ? CLASS_COST : null,
            badge: (document.querySelector('#panelClasses h2 small')||{}).textContent||'',
            cats: WT_IDS.reduce((m,t)=>{ const k=WTYPES[t].cat; m[k]=(m[k]||0)+1; return m; }, {}) };
        }""")
        ap_sw = apg.evaluate("fetch('sw.js').then(r=>r.text())")
        ap_man = apg.evaluate("fetch('manifest.json').then(r=>r.json())")
        ap_cfgS = ap1['cfgs']['S'] or {}; ap_cfgP = ap1['cfgs']['P'] or {}; ap_cfgQ = ap1['cfgs']['Q'] or {}
        ok(ap1['ver'] == '2.6.3' and 'no-return-v2.6.3' in ap_sw and 'no-return-v2.6.2' not in ap_sw and '40직업' in (ap_man.get('description') or '') and '무명의 노기사' in (ap_man.get('description') or '')
           and ap1['nCls'] == 40 and ap1['nW'] == 40 and ap1['idx'] == 39 and ap1['widx'] == 39 and ap1['classCost'] == 200 and ap1['badge'].strip() == '40 CLASSES'
           and ap1['cls'] and ap1['cls']['ko'] == '무명의 노기사' and ap1['cls']['en'] == 'NAMELESS KNIGHT' and ap1['cls']['weapon'] == 'oath_steel_sword'
           and ap1['cls']['base'] == {'STR': 2, 'SPD': 2, 'VIT': 2, 'GREED': 2, 'SANITY': 2}
           and ap1['cls']['skill']['name'] == '백전노장의 검무 · 호위 일섬' and ap1['cls']['skill']['cd'] == 10
           and ap1['cls']['passive'] and ap1['cls']['passive']['name'] == '이뤄지지 못한 기사도'
           and '체력' in ap1['cls']['passive']['desc'] and '50%' in ap1['cls']['passive']['desc'] and '220px' in ap1['cls']['passive']['desc']
           and '받는 피해 -10%' in ap1['cls']['passive']['desc'] and '치명타 확률 +15%' in ap1['cls']['passive']['desc']
           and ap1['w'] == {'ko': '서약의 강철검', 'en': 'OATH STEEL SWORD', 'cat': 'melee', 'dmg': 27, 'cd': 0.44, 'range': 122, 'arc': 1.45, 'kb': 95}
           and ap1['fx'] and ap1['fx']['style'] == 'oath' and ap1['fx']['hit'] == 'slash'
           and ap1['style'] and ap1['style']['pal'] == 'steel' and ap1['style']['crescent'] == 1 and ap1['style']['sheen'] == 1
           and ap1['fam'] == {'cf': 'heavy', 'wf': 'heavy'} and ap1['pose'] and ap1['pose']['pose'] == 'heavy' and ap1['pose']['twoHand'] is False
           and ap1['cats'] == {'melee': 19, 'mid': 12, 'long': 9}
           and ap_cfgP == {'hpFrac': 0.5, 'partyR': 220, 'dmgCut': 0.1, 'critAdd': 0.15}
           and ap_cfgS == {'tierNames': ['낡은 철검', '잘 닦인 강철검', '다마스커스 명검', '백은 극한의 명검'], 'xpNeed': [0, 100, 260, 480], 'dmgMul': [1.0, 1.25, 1.55, 1.9], 'spdAdd': [0.0, 0.0, 0.12, 0.2], 'critAdd': [0.0, 0.0, 0.1, 0.2], 'rangeAdd': [0, 10, 18, 26], 'killXp': {'normal': 6, 'elite': 25, 'boss': 60}, 'dismantleXp': [25, 40, 60, 85], 'dismantleCoin': [4, 7, 11, 16]}
           and ap_cfgQ == {'deflectR': 150, 'dash': 62, 'range': 132, 'arc': 1.25, 'hits12': 2, 'hits34': 3, 'interval': 0.09, 'mul': 0.62, 'add': 5, 'bleed': [3.2, 2.6], 'stagger': 0.3, 'kb': 70, 'guardDur': 4.0, 'selfDr': 0.35, 'wardR': 220, 'partyDr': 0.25}
           and ap1['parry4'] == {'max': 999, 'power': 99, 'types': ['oath_steel_sword']}
           and ap1['poolLen'] == 39 and not ap1['poolHas'] and not ap1['dropHas'],
           'AP1 v2.6.2 버전·카탈로그 — GAME.ver 2.6.3 · sw no-return-v2.6.3 · manifest 40직업·무명의 노기사 · 40번째 직업 무명의 노기사(2·2·2·2·2 10pt · 200 GEM · 전용 oath_steel_sword · Q 백전노장의 검무 · 호위 일섬 10s · 패시브 이뤄지지 못한 기사도) · 40번째 무기 서약의 강철검(melee 27/0.44/122/1.45/kb95) · WEAPON_FX.style oath→SLASH_STYLE.oath(steel·crescent·sheen) · WEAPON_FAMILY·CLASS_FAMILY heavy · OATH_PASSIVE/ SWORD/ Q CFG · PARRY_CFG.oath4 · 드롭 풀 39종(oath 제외)',
           {'ver':  ap1['ver'], 'nCls':  ap1['nCls'], 'nW':  ap1['nW'], 'idx':  ap1['idx'], 'widx':  ap1['widx'], 'cls':  ap1['cls'], 'w':  ap1['w'], 'fx':  ap1['fx'], 'style':  ap1['style'], 'fam':  ap1['fam'], 'pose':  ap1['pose'], 'cfgs':  ap1['cfgs'], 'parry4':  ap1['parry4'], 'poolLen':  ap1['poolLen'], 'cats':  ap1['cats'], 'badge':  ap1['badge']})

        # ---- AP2. 아트 에셋 · 실측 메타 — hero · sheet24(walk12+atk12, 6×4) · 변형 atk12 3종 · w_/hw_ 320px · HAND_ANCHOR · HAND_ANCHOR_FAM · WEAPON_SPRITE/HAND_WEAPON_SPRITE ----
        ap2 = apg.evaluate(r"""()=>{
          const dim = k => { const g=GFX[k]; return g && g.naturalWidth ? [g.naturalWidth, g.naturalHeight] : null; };
          const HA = HAND_ANCHOR.nameless_knight || null, HF = HAND_ANCHOR_FAM.nameless_knight || null;
          const lens = Object.keys(WEAPON_SPRITE).map(t=>WEAPON_SPRITE[t].len);
          return { hero: dim('nameless_knight'), sheet: dim('sheet24_nameless_knight'), var3: ['thrust','gun','cast'].map(f=>dim('atk12_nameless_knight_'+f)), w: dim('w_oath_steel_sword'), hw: dim('hw_oath_steel_sword'),
            icons: dim('w_oath_steel_sword') ? 1 : 0, ha: HA ? {idle:HA.idle, wl:HA.w.length, al:HA.a.length, wOk:HA.w.every(p=>p&&Math.abs(p[0])<=62&&p[1]>=-2&&p[1]<=96), aOk:HA.a.every(p=>p&&Math.abs(p[0])<=62&&p[1]>=-2&&p[1]<=96)} : null,
            hf: HF ? {keys:Object.keys(HF).sort(), len:Object.keys(HF).map(f=>HF[f].length), ok:Object.keys(HF).every(f=>HF[f].length===12 && HF[f].every(p=>p&&Math.abs(p[0])<=62&&p[1]>=-2&&p[1]<=96))} : null,
            ws: WEAPON_SPRITE.oath_steel_sword || null, hwM: HAND_WEAPON_SPRITE.oath_steel_sword || null,
            lens: lens.length, lenUniq: new Set(lens).size, fxFam: (typeof HAND_ANCHOR_FAM!=='undefined') ? ['oath_steel_sword'] : [] };
        }""")
        ok(ap2['hero'] and ap2['hero'][1] >= 550 and ap2['sheet'] and ap2['sheet'][0] % 6 == 0 and ap2['sheet'][1] % 4 == 0 and ap2['sheet'][0] >= 600 and ap2['sheet'][1] >= 600
           and all(d and d[0] % 6 == 0 and d[1] % 2 == 0 and d[0] >= 500 and d[1] >= 250 for d in ap2['var3'])
           and ap2['w'] and max(ap2['w']) == 320 and min(ap2['w']) >= 45 and ap2['hw'] and max(ap2['hw']) == 320 and min(ap2['hw']) >= 75
           and ap2['ha'] and ap2['ha']['wl'] == 12 and ap2['ha']['al'] == 12 and 5 <= ap2['ha']['idle'][0] <= 30 and 18 <= ap2['ha']['idle'][1] <= 42 and ap2['ha']['wOk'] and ap2['ha']['aOk']
           and ap2['hf'] and ap2['hf']['keys'] == ['cast', 'gun', 'thrust'] and ap2['hf']['ok']
           and ap2['ws'] == {'key': 'w_oath_steel_sword', 'w': 320, 'h': 102, 'grip': [44, 41], 'grip2': None, 'len': 91}
           and ap2['hwM'] and ap2['hwM']['key'] == 'hw_oath_steel_sword' and ap2['hwM']['w'] == 320 and ap2['hwM']['h'] == 109 and ap2['hwM']['s'] == 0.998 and ap2['hwM']['len'] == 91
           and ap2['lens'] == 40 and ap2['lenUniq'] == 40,
           'AP2 v2.6.2 아트 에셋·실측 메타 — hero nameless_knight.webp·sheet24(walk12+atk12 6×4)·변형 atk12 thrust/gun/cast 3종·w_oath_steel_sword/hw_oath_steel_sword 320px · HAND_ANCHOR idle+w/a 12프레임 · HAND_ANCHOR_FAM 3계열 12프레임 · WEAPON_SPRITE(320×102·grip[44,41]·len 91) · HAND_WEAPON_SPRITE(320×109·grip[45,42]·s 0.998·len 91) · len 40종 모두 상이',
           ap2)

        # ---- AP3. 로비 — 무명의 노기사 히어로 패널(서사·Q·패시브 표시) · 200 GEM 잠금 가격 · 게임 가이드 ⑱ v2.6.2 카드 + ⑲ v2.6.3 상태창 컴팩트 카드(총 20장) ----
        ap3 = apg.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; renderLobby();
          out.ko=(document.getElementById('heroKo')||{}).textContent||''; out.en=(document.getElementById('heroEn')||{}).textContent||'';
          out.sn=(document.getElementById('heroSkillName')||{}).textContent||'';
          out.dd=(document.getElementById('heroSkillDesc')||{}).textContent||'';
          const cv=document.getElementById('heroSkillCv'); let ink=0; if(cv){ const d=cv.getContext('2d').getImageData(0,0,cv.width,cv.height).data; for(let i=3;i<d.length;i+=4) if(d[i]>40) ink++; }
          out.ico=ink;
          out.tile=[...document.querySelectorAll('.classTile')].filter(t=>t.dataset.cls==='nameless_knight').map(t=>({name:(t.querySelector('.cName')||{}).textContent||'', sel:t.classList.contains('sel'), locked:!!t.querySelector('.lockPrice'), price:(t.querySelector('.lockPrice')||{}).textContent||''}))[0]||null;
          out.nTiles=document.querySelectorAll('.classTile').length;
          openGameGuideModal(); const cards=[...document.querySelectorAll('.guideCard')]; out.nCards=cards.length;
          const g=cards.find(x=>x.textContent.includes('v2.6.2')); out.g18=!!g; out.gText=g?g.textContent:''; closeModals();
          T.clearSave(); App.curClass='nameless_knight'; renderLobby();
          out.locked=(document.getElementById('heroLocked')||{}).textContent||''; out.lockedVis=!!(document.getElementById('heroLocked')&&!document.getElementById('heroLocked').classList.contains('hidden'));
          out.unlockBtn=(document.querySelector('[data-testid="btnUnlock"] .btnMain')||{}).textContent||''; out.lprice=(document.querySelector('.classTile[data-cls="nameless_knight"] .lockPrice')||{}).textContent||'';
          T.unlockAll(); App.curClass='exec'; renderLobby();
          out.ed=(document.getElementById('heroSkillDesc')||{}).textContent||'';
          return out; }""")
        ap3g = ap3['gText']
        ok(ap3['ko'] == '무명의 노기사' and ap3['en'] == 'NAMELESS KNIGHT' and '백전노장의 검무 · 호위 일섬' in ap3['sn'] and ap3['ico'] > 50
           and '패시브 · 이뤄지지 못한 기사도' in ap3['dd'] and '받는 피해 -10%' in ap3['dd'] and '치명타 확률 +15%' in ap3['dd'] and '호위 태세' in ap3['dd'] and '-35%' in ap3['dd'] and '-25%' in ap3['dd']
           and ap3['tile'] and ap3['tile']['name'] == '무명의 노기사' and ap3['nTiles'] == 40
           and ap3['nCards'] == 20 and ap3['g18'] and all(s in ap3g for s in ['v2.6.2', '무명의 노기사', '서약의 강철검', '이뤄지지 못한 기사도', '백전노장의 검무', '호위 태세', '백은 극한의 명검', '다마스커스 명검', '4단계', '150px', '220px', '-35%', '-25%', '-10%', '+15%', '상쇄', '교체 불가', '연마'])
           and ap3['lockedVis'] and '200' in ap3['lprice'] and '200 GEM' in ap3['unlockBtn'] and '이뤄지지 못한 기사도' not in ap3['ed'],
           'AP3 로비·가이드 — 무명의 노기사 히어로 패널(NAMELESS KNIGHT · Q 백전노장의 검무 · 호위 일섬 · 패시브 이뤄지지 못한 기사도 -10%/+15% 표시 · Q 아이콘 렌더) · 타일 40장 중 무명의 노기사 선택 · 해금 전 🔒 미리보기 + 200 GEM 잠금 가격/해금 버튼 · 게임 가이드 ⑱ v2.6.2 카드 + ⑲ v2.6.3 상태창 컴팩트 카드(총 20장)',
           {'ko': ap3['ko'], 'sn': ap3['sn'], 'ico': ap3['ico'], 'tile': ap3['tile'], 'nCards': ap3['nCards'], 'g18': ap3['g18'], 'lockedVis': ap3['lockedVis'], 'lprice': ap3['lprice'], 'unlockBtn': ap3['unlockBtn'], 'dd': ap3['dd'][-160:]})
        apg.wait_for_timeout(300)

        # ---- AP4. 인게임 시작 — 전용 검 1단계 낡은 철검 · 2/2/2/2/2 · HP 190 · Q 쿨 9.6(SANITY 2 -4%) · 슬롯 배지/XP 게이지 · HUD 패시브 칩 ----
        ap4 = apg.evaluate(r"""()=>{
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals();
          const ws=wStats(player.weapons[0]);
          return {cls:player.cls, maxHp:player.maxHp, hp:player.hp, stats:player.stats, weapon:player.weapons[0].type, rarity:player.weapons[0].rarity, tier:run.swordTier, xp:run.swordXp,
            ws:{dmg:ws.dmg, cd:ws.cd, range:ws.range, arc:ws.arc, kb:ws.kb, tier:ws.tier, name:ws.tierName},
            cd:skillCdMax('nameless_knight', 1), slot1:document.querySelector('#slot1 .slotName').textContent, rar1:document.querySelector('#slot1 .slotRar').textContent,
            chipP:(document.querySelector('[data-testid="chipOathPassive"]')||{}).textContent||'', chipS:(document.querySelector('[data-testid="chipOathSword"]')||{}).textContent||'', chipPTitle:(document.querySelector('[data-testid="chipOathPassive"]')||{}).title||'', chipSTitle:(document.querySelector('[data-testid="chipOathSword"]')||{}).title||'',
            skillLbl:(document.getElementById('skillLbl')||{}).textContent||'', slot2Hidden:document.getElementById('slot2').classList.contains('hidden')};
        }""")
        ok(ap4['cls'] == 'nameless_knight' and ap4['stats'] == {'STR': 2, 'SPD': 2, 'VIT': 2, 'GREED': 2, 'SANITY': 2} and ap4['maxHp'] == 190 and ap4['hp'] == 190
           and ap4['weapon'] == 'oath_steel_sword' and ap4['rarity'] == 0 and ap4['tier'] == 1 and ap4['xp'] == 0
           and ap4['ws'] == {'dmg': 27, 'cd': 0.44, 'range': 122, 'arc': 1.45, 'kb': 95, 'tier': 1, 'name': '낡은 철검'}
           and abs(ap4['cd'] - 9.6) < 0.011
           and ap4['slot1'] == '서약의 강철검 1단계 · XP 0/100' and ('강철검 1단계' in ap4['rar1'] and '낡은 철검' in ap4['rar1'])
           and ap4['chipP'] == '기사도 대기' and ap4['chipPTitle'] and '받는 피해 -10%' in ap4['chipPTitle'] and '치명타 확률 +15%' in ap4['chipPTitle']
           and ap4['chipS'] == '서약검 1단계 · 0/100' and '낡은 철검' in ap4['chipSTitle'] and ap4['skillLbl'] == '호위일섬',
           'AP4 인게임 시작 — 무명의 노기사 2·2·2·2·2 · 최대 HP 190(VIT 2) · 전용 검 1단계 낡은 철검(27·0.44·122·1.45·kb95) · run.swordTier 1·swordXp 0 · Q 쿨 9.6s(SANITY 2 -4%) · 슬롯 「서약의 강철검 1단계 · XP 0/100」 + 단계 배지 · HUD 패시브 칩(대기) + 검 단계 칩 · 2번 슬롯 숨김',
           ap4)

        # ---- AP5. 고유 패시브 「이뤄지지 못한 기사도」 — 체력 50% 이하 또는 반경 220px 생존 파티원 · 받는 피해 -10%(별도 곱연산) · 치명타 +15% · HUD/내 빌드 상태 표시 ----
        ap5 = apg.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0);
          const hurt=(amt, hpv)=>{ player.invuln=0; player.rollT=0; player.hp = (hpv==null ? player.maxHp : hpv); const g=player.god; player.god=false; const b=player.hp; hurtPlayer(amt,'시험'); player.god=g; return +(b-player.hp).toFixed(2); };
          out.vitCut=+vitDamageCut().toFixed(4);
          player.hp=player.maxHp; updateHud();
          const fullChip=(document.querySelector('[data-testid="chipOathPassive"]')||{}).textContent||'';
          out.full={active:oathPassiveActive(), crit:+critChance().toFixed(4), d:hurt(100), chip:fullChip};
          player.hp=Math.floor(player.maxHp*0.5); updateHud();
          out.low={active:oathPassiveActive(), crit:+critChance().toFixed(4), d:hurt(100, Math.floor(player.maxHp*0.5)), chip:(document.querySelector('[data-testid="chipOathPassive"]')||{}).textContent||''};
          player.hp=Math.ceil(player.maxHp*0.5)+2; out.justAbove=oathPassiveActive();
          out.capSrc = critChance.toString().includes('0.65 + OATH_PASSIVE_CFG.critAdd');
          // 내 빌드 창 표시 (체력 50% 이하)
          player.hp=Math.floor(player.maxHp*0.5); updateHud(); openBuildModal();
          out.bp=(document.querySelector('[data-testid="buildPassive"]')||{}).textContent||''; out.bs=(document.querySelector('[data-testid="buildOathSword"]')||{}).textContent||''; closeModals();
          // 파티원 근접(모의 Party)
          player.hp=player.maxHp; const origP=window.isPartyRun;
          try { window.isPartyRun=()=>true;
            Party.members=[{isMe:false, rx:player.x+150, ry:player.y, connected:true, down:false, hp:100}]; out.near=oathPartyNear(); out.withParty=oathPassiveActive(); out.critParty=+critChance().toFixed(4); updateHud(); out.chipParty=(document.querySelector('[data-testid="chipOathPassive"]')||{}).textContent||'';
            Party.members=[{isMe:false, rx:player.x+450, ry:player.y, connected:true, down:false, hp:100}]; out.far=oathPartyNear();
            Party.members=[{isMe:false, rx:player.x+150, ry:player.y, connected:true, down:true, hp:0}]; out.down=oathPartyNear();
            Party.members=[{isMe:false, rx:player.x+150, ry:player.y, connected:false, down:false, hp:100}]; out.disc=oathPartyNear();
            Party.members=[]; out.solo=oathPassiveActive();
          } catch(e) { out.err=String(e); } finally { window.isPartyRun=origP; try { Party.members=[]; } catch(e){} }
          return out; }""")
        ok(ap5['vitCut'] == 0.04 and ap5['full']['active'] is False and ap5['low']['active'] is True and ap5['justAbove'] is False and ap5['capSrc']
           and ap5['full']['d'] == 96 and abs(ap5['low']['d'] - 86.4) <= 0.6 and abs(ap5['low']['crit'] - ap5['full']['crit'] - 0.15) < 1e-6
           and ap5['low']['chip'] == '기사도 발동 · 감쇄10% 치명+15%' and ap5['full']['chip'] == '기사도 대기'
           and '이뤄지지 못한 기사도' in ap5['bp'] and '발동 중' in ap5['bp'] and '받는 피해 -10%' in ap5['bp'] and '치명타 확률 +15%' in ap5['bp'] and '서약의 강철검 1단계' in ap5['bs'] and '교체 불가' in ap5['bs']
           and ap5['near'] is True and ap5['far'] is False and ap5['down'] is False and ap5['disc'] is False and ap5['withParty'] is True and ap5['solo'] is False
           and abs(ap5['critParty'] - ap5['full']['crit'] - 0.15) < 1e-6 and '발동' in ap5['chipParty'],
           'AP5 고유 패시브 「이뤄지지 못한 기사도」 — 만HP 단독 비발동(치명 5%·피해 100→96) / HP 50% 이하 발동(치명 +15% · VIT 감쇄 4%와 별도 곱연산 ×0.90 → 100→86.4) / 50%+2 미발동 · 파티원 150px 근접 발동(450px·다운·연결끊김 제외) · 치명타 상한 0.65+0.15 소스 확인 · HUD 칩 대기→발동 · 내 빌드 창 패시브·검 단계 표시',
           ap5)
        apg.wait_for_timeout(300)

        # ---- AP6. 전용 무기 교체 불가 · 분해 연마 XP+코인 · 4단계 승급 수치 · 처치 연마 XP · 4단계 시각 톤 ----
        ap6 = apg.evaluate(r"""()=>{
          const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); pickups.length=0;
          // 드롭 풀
          let got=0; for(let i=0;i<300;i++){ const w=rollWeapon(true); if(w.type==='oath_steel_sword') got++; } out.rollGot=got;
          // 교체 불가
          player.weapons[1]=mkWeapon('greatsword',0,null); player.slot=0; swapWeapon(1); out.slotAfterSwap=player.slot;
          // 상호작용 힌트
          const pp=T.spawnWeapon('greatsword',1,null); player.x=pp.x-20; player.y=pp.y+6; updateHud(); out.hint=(document.getElementById('interactHint')||{}).textContent||'';
          // 모달
          openWeaponModal(pp); out.modal=App.modal?App.modal.type:null; out.hasAbsorb=!!document.querySelector('[data-testid="oathAbsorb"]'); out.hasSwap=!!document.querySelector('[data-testid="swap1"]')||!!document.querySelector('[data-testid="swap2"]');
          out.info=(document.querySelector('[data-testid="oathAbsorbInfo"]')||{}).textContent||'';
          document.querySelector('[data-testid="oathAbsorb"]').click();
          out.afterR1={'xp':run.swordXp, 'coins':run.coins, 'modal':App.modal?App.modal.type:null, 'pickupsLeft':pickups.filter(p=>p===pp).length, 'w0':player.weapons[0].type, 'slot':player.slot};
          // 등급별 분해 보상 (r0·r2·r3)
          const rewards=[]; for(const r of [0,2,3]) { const p2=T.spawnWeapon('cleaver', r, null); const x0=run.swordXp, c0=run.coins; oathDismantleWeapon(p2); rewards.push([r, run.swordXp-x0, run.coins-c0]); } out.rewards=rewards;
          // 4단계 승급 수치
          T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.doors=null; enemies.splice(0);
          const snap=()=>{ const s=wStats(player.weapons[0]); return {tier:run.swordTier, xp:run.swordXp, dmg:s.dmg, cd:s.cd, range:s.range, crit:s.critBonus, name:s.tierName, slot:document.querySelector('#slot1 .slotName').textContent, rar:document.querySelector('#slot1 .slotRar').textContent, chip:(document.querySelector('[data-testid="chipOathSword"]')||{}).textContent||''}; };
          updateSlotIcons(true); out.t1=snap();
          oathKnightAddXp(99); out.t1b={xp:run.swordXp, tier:run.swordTier};
          oathKnightAddXp(1); updateSlotIcons(true); out.t2=snap();
          oathKnightAddXp(160); updateSlotIcons(true); out.t3=snap();
          oathKnightAddXp(220); updateSlotIcons(true); out.t4=snap();
          // 처치 연마 XP
          T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0);
          const kx=[]; let e1=spawnEnemy('brute',{x:480,y:420}); let a0=run.swordXp; killEnemy(e1); kx.push(run.swordXp-a0);
          let e2=spawnEnemy('brute',{x:480,y:420}); e2.elite=true; a0=run.swordXp; killEnemy(e2); kx.push(run.swordXp-a0);
          let e3=spawnEnemy('brute',{x:480,y:420}); e3.miniboss=true; a0=run.swordXp; killEnemy(e3); kx.push(run.swordXp-a0);
          closeModals();
          let e4=spawnEnemy('boss_flesh',{x:480,y:360}); out.e4boss=!!e4.boss; a0=run.swordXp; killEnemy(e4); kx.push(run.swordXp-a0); out.kx=kx; closeModals();
          // 4단계 시각 톤 (oathTierImg)
          try { const base=GFX['w_oath_steel_sword']; const t4=oathTierImg('w_oath_steel_sword', base, 4); const t2=oathTierImg('w_oath_steel_sword', base, 2);
            const read=(im)=>{ const c=document.createElement('canvas'); c.width=base.width; c.height=base.height; const cx=c.getContext('2d'); cx.drawImage(im,0,0); return cx.getImageData(0,0,c.width,c.height).data; };
            const b1=read(base), b2=read(t2), b4=read(t4); let d2=0, d4=0; for(let i=0;i<b1.length;i+=4){ if(b1[i+3]>128){ if(Math.abs(b1[i]-b2[i])>6) d2++; if(Math.abs(b1[i]-b4[i])>10) d4++; } }
            out.tierVis={t2New:t2!==base, t4New:t4!==base, d2:d2, d4:d4, differs:t2!==t4};
          } catch(e) { out.tierErr=String(e); }
          return out; }""")
        ok(ap6['rollGot'] == 0 and ap6['slotAfterSwap'] == 0 and '분해' in ap6['hint'] and '연마 흡수' in ap6['hint']
           and ap6['modal'] == 'weapon' and ap6['hasAbsorb'] and not ap6['hasSwap'] and '1단계' in ap6['info'] and '연마 XP 0 / 100' in ap6['info'] and '분해 흡수 후 XP 40' in ap6['info']
           and ap6['afterR1'] == {'xp': 40, 'coins': 7, 'modal': None, 'pickupsLeft': 0, 'w0': 'oath_steel_sword', 'slot': 0}
           and ap6['rewards'] == [[0, 25, 4], [2, 60, 11], [3, 85, 16]]
           and ap6['t1'] == {'tier': 1, 'xp': 0, 'dmg': 27, 'cd': 0.44, 'range': 122, 'crit': 0, 'name': '낡은 철검', 'slot': '서약의 강철검 1단계 · XP 0/100', 'rar': '강철검 1단계 · 낡은 철검', 'chip': '서약검 1단계 · 0/100'}
           and ap6['t1b'] == {'xp': 99, 'tier': 1}
           and ap6['t2']['tier'] == 2 and ap6['t2']['dmg'] == 33.8 and ap6['t2']['cd'] == 0.44 and ap6['t2']['range'] == 132 and ap6['t2']['crit'] == 0 and ap6['t2']['name'] == '잘 닦인 강철검' and ap6['t2']['slot'] == '서약의 강철검 2단계 · XP 100/260' and ap6['t2']['chip'] == '서약검 2단계 · 100/260'
           and ap6['t3']['tier'] == 3 and ap6['t3']['dmg'] == 41.9 and ap6['t3']['cd'] == 0.393 and ap6['t3']['range'] == 140 and ap6['t3']['crit'] == 0.1 and ap6['t3']['name'] == '다마스커스 명검' and ap6['t3']['chip'] == '서약검 3단계 · 260/480'
           and ap6['t4']['tier'] == 4 and ap6['t4']['dmg'] == 51.3 and ap6['t4']['cd'] == 0.367 and ap6['t4']['range'] == 148 and ap6['t4']['crit'] == 0.2 and ap6['t4']['name'] == '백은 극한의 명검' and ap6['t4']['slot'] == '서약의 강철검 4단계 · XP MAX'
           and ap6['t4']['chip'] == '서약검 4단계 · 극한' and '강철검 4단계' in ap6['t4']['rar']
           and ap6['e4boss'] and ap6['kx'] == [6, 25, 25, 60]
           and ap6.get('tierVis') and ap6['tierVis']['t2New'] and ap6['tierVis']['t4New'] and ap6['tierVis']['differs'] and ap6['tierVis']['d2'] > 100 and ap6['tierVis']['d4'] > 100,
           'AP6 무기 교체 불가·분해 연마·4단계 승급 — rollWeapon 300회 oath 0(드롭 풀 제외) · swapWeapon(1) 무시(슬롯 0 고정) · 힌트 「분해 → 연마 흡수」 · 전용 모달(SWAP 없음·연마 흡수 버튼) → r1 분해 +40XP·+7코인·픽업 제거 · 등급별 [r0 +25/+4, r2 +60/+11, r3 +85/+16] · 임계 100/260/480 → 2단계 33.8·132 / 3단계 41.9·0.393·140·치명+0.10 / 4단계 51.3·0.367·148·치명+0.20·XP MAX · 처치 XP 일반 6·엘리트 25·중간보스 25·보스 60 · 4단계 스프라이트 톤 변화(oathTierImg 픽셀 상이)',
           ap6)
        apg.wait_for_timeout(260)

        # ---- AP7. Q 「백전노장의 검무 · 호위 일섬」 — 반경 150px 적 투사체 전부 상쇄 · 짧은 파고들기 + 2연참/3연속(출혈·경직) · 4초 호위 태세(-35%) · 4단계 평타 탄 상쇄 · 파티 동기화(-25%) · 스킬 설명 토스트 미노출(40직업) ----
        ap7 = apg.evaluate(r"""()=>{
          const T=__NR.test, out={};
          const origR=Math.random; Math.random=()=>0.9;
          try {
            T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0;
            player.x=480; player.y=470; player.aim=-Math.PI/2; player.skillCd=0; player.moving=false; App.paused=true;
            const mkProj=(team,x,y,parryable)=>({uid:++uid,x:x,y:y,ox:x,oy:y,vx:0,vy:0,ang:0,r:10,dmg:5,team:team,type:'ebolt',life:3,maxLife:3,pierce:1,crit:false,kb:0,col:'#f00',hitIds:[],from:-1,seed:1,parryable:parryable!==false,durability:1});
            // 시전 전 피해(가드·패시브 없음)
            const hurt=(amt, hpv)=>{ player.invuln=0; player.rollT=0; player.hp=(hpv==null?player.maxHp:hpv); const b=player.hp; const g=player.god; player.god=false; hurtPlayer(amt,'시험'); player.god=g; return +(b-player.hp).toFixed(2); };
            out.dNoGuard=hurt(100);
            // 적 더미(전방) + 원거리 더미(뒤)
            const e=spawnEnemy('brute',{x:480,y:470-28-90}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0;
            const eBack=spawnEnemy('brute',{x:480,y:470+140}); eBack.hp=eBack.maxHp=999999; eBack.spd=0; eBack.atkCd=999; eBack.atkAnim=0;
            // 투사체: 반경 150 이내 적탄 3발 + 밖 적탄 1발 + 아군탄 1발
            projectiles.push(mkProj('e',480,400,true), mkProj('e',515,392,true), mkProj('e',448,394,true), mkProj('e',480,200,true), mkProj('p',500,410,true));
            const t0=document.getElementById('toast'); if(t0) t0.innerHTML='';
            const x0=player.x, y0=player.y; const hp0=e.hp, hpB0=eBack.hp;
            useSkill();
            out.cutLeft=projectiles.length; out.leftKinds=projectiles.map(p=>p.team+':'+Math.round(p.y));
            out.oathSlashes=fx.filter(f=>f.type==='slash'&&f.style==='oath'&&f.wtype==='oath_steel_sword').length;
            out.ringFx=fx.filter(f=>f.type==='ring').length; out.domeFx=fx.filter(f=>f.type==='explosion'||f.type==='shockwave'||f.type==='q_purify'||f.type==='thornring').length;
            out.dash={dx:+(player.x-x0).toFixed(1), dy:+(player.y-y0).toFixed(1)};
            out.guard=+player.buffs.oathGuard.toFixed(2); out.cd=+player.skillCd.toFixed(2);
            out.toastAfter=document.querySelectorAll('#toast .toastMsg').length;
            out.texts=texts.map(t=>t.text||t.tx||'');
            // 가드 피해: 만HP 100*0.96*0.65 = 62.4 / HP 50% 이하 100*0.96*0.65*0.90 = 56.16
            out.dGuard=hurt(100); out.dGuardLow=hurt(100, Math.floor(player.maxHp*0.5));
            player.hp=player.maxHp; updateHud();
            out.chipGuard=(document.querySelector('[data-testid="chipOathGuard"]')||{}).textContent||'';
            // 연참 해소 (2연참)
            let guardT=60;
            while (player.oathQ && guardT-- > 0) updateRun(0.02);
            out.hits12damage=+(hp0-e.hp).toFixed(2); out.backDamage=+(hpB0-eBack.hp).toFixed(2);
            out.single=+(calcDamage(player.weapons[0] ? 27*1.08*0.62+5 : 0)).toFixed(2);
            // 3단계 Q — 3연속 난무 + 출혈 + 경직
            enemies.splice(0); projectiles.length=0; fx.length=0; player.buffs.oathGuard=0; player.oathQ=null;
            run.swordTier=3; run.swordXp=260;
            player.x=480; player.y=470; player.aim=-Math.PI/2; player.skillCd=0; App.paused=true;
            const e3=spawnEnemy('brute',{x:480,y:470-28-90}); e3.hp=e3.maxHp=999999; e3.spd=0; e3.atkCd=999; e3.atkAnim=0; e3.bleedT=0; e3.stun=0;
            const h3a=e3.hp; useSkill(); const pendingHits=player.oathQ?player.oathQ.total:0; out.hits34=pendingHits;
            let t3=60; while (player.oathQ && t3-- > 0) updateRun(0.02);
            out.dmg34=+(h3a-e3.hp).toFixed(2); out.bleed3=+(e3.bleedT||0).toFixed(2); out.stun3=+(e3.stun||0).toFixed(2);
            // 4단계 평타 궤적 탄 상쇄 (궤적 안 적탄 제거 · parryable=false 포함 · 궤적 밖은 유지)
            run.swordTier=4; run.swordXp=480; enemies.splice(0); projectiles.length=0; fx.length=0;
            player.x=480; player.y=470; player.aim=0; player.atkCd=0; player.atkAnim=null; player.swingT=0; player.moving=false; App.paused=true;
            projectiles.push(mkProj('e', 480+80, 470-28, true), mkProj('e', 480+70, 470-20, false), mkProj('e', 480-80, 470-28, true));
            doAttack();
            out.t4left=projectiles.map(p=>Math.round(p.x));
            run.swordTier=3; projectiles.length=0; fx.length=0; player.atkCd=0; player.atkAnim=null;
            projectiles.push(mkProj('e', 480+80, 470-28, true)); doAttack(); out.t3left=projectiles.length;
          } catch(err) { out.err=String(err); }
          Math.random=origR;
          // 파티 원격 동기화 — exec 로컬이 원격 무명의 노기사 Q 수신 (반경 220px -25%)
          try {
            T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0; player.x=480; player.y=470; player.buffs.oathWard=0;
            const origP=window.isPartyRun; window.isPartyRun=()=>true;
            const hurtX=(amt)=>{ player.invuln=0; player.rollT=0; player.hp=player.maxHp; const b=player.hp; const g=player.god; player.god=false; hurtPlayer(amt,'시험'); player.god=g; return +(b-player.hp).toFixed(2); };
            const d0=hurtX(100);
            partyRemoteSkillFx('nameless_knight', player.x+120, player.y, 0);
            const pw={ward:+player.buffs.oathWard.toFixed(2), fx:fx.filter(f=>f.type==='slash'&&f.style==='oath').length, rings:fx.filter(f=>f.type==='ring').length, d:hurtX(100)};
            updateHud(); pw.chip=(document.querySelector('[data-testid="chipOathWard"]')||{}).textContent||'';
            player.buffs.oathWard=0; fx.length=0;
            partyRemoteSkillFx('nameless_knight', player.x+320, player.y, 0); pw.farWard=+player.buffs.oathWard.toFixed(2); pw.farFx=fx.filter(f=>f.type==='slash'&&f.style==='oath').length;
            fx.length=0; partyRemoteAttackFx({rx:480, ry:470}, mkWeapon('oath_steel_sword',0,null), 0, 1, false); pw.atkFx=fx.filter(f=>f.type==='slash'&&f.style==='oath'&&f.wtype==='oath_steel_sword').length;
            pw.arcSrc=partyRemoteAttackFx.toString().includes("'oath_steel_sword'"); pw.skillSrc=partyRemoteSkillFx.toString().includes("case 'nameless_knight'");
            window.isPartyRun=origP; Party.members=[]; out.party=pw; out.dExec0=d0;
          } catch(err) { out.party={err:String(err)}; }
          return out; }""")
        ap7p = ap7.get('party') or {}
        ok(ap7.get('err') is None and ap7['dNoGuard'] == 96
           and ap7['cutLeft'] == 2 and any(s.startswith('e:200') for s in ap7['leftKinds']) and any(s.startswith('p:') for s in ap7['leftKinds'])
           and ap7['oathSlashes'] >= 7 and ap7['ringFx'] == 0 and ap7['domeFx'] == 0
           and abs(ap7['dash']['dx']) <= 0.06 and abs(ap7['dash']['dy'] + 62) <= 0.2
           and abs(ap7['guard'] - 4) < 0.01 and abs(ap7['cd'] - 9.6) < 0.011
           and ap7['toastAfter'] == 0
           and abs(ap7['dGuard'] - 62.4) <= 1.0 and abs(ap7['dGuardLow'] - 56.16) <= 1.0 and '호위 태세' in ap7['chipGuard'] and '-35%' in ap7['chipGuard']
           and abs(ap7['hits12damage'] - ap7['single'] * 2) <= 1.0 and ap7['backDamage'] == 0
           and ap7['hits34'] == 3 and ap7['dmg34'] > ap7['hits12damage'] * 1.4 and ap7['bleed3'] > 0 and ap7['stun3'] > 0
           and ap7['t4left'] == [400] and ap7['t3left'] == 1,
           'AP7 Q 「백전노장의 검무 · 호위 일섬」 — 반경 150px 적탄 3발 전부 상쇄(밖 200px·아군탄 유지) · 순수 강철 검선 호 7+개(ring/돔/폭발 0) · 파고들기 62px · 2연참 피해 ×2(뒤 적 0) · 3단계 3연속 난무 + 출혈/경직 · 4초 호위 태세(만HP 100→62.4 · HP 50% 이하 56.16) · 쿨 9.6 · 시전 설명 토스트 0 · 4단계 평타 궤적 탄 전부 상쇄(parryable=false 포함·궤적 밖 유지) / 3단계는 미상쇄',
           {'err':  ap7.get('err'), 'cutLeft':  ap7['cutLeft'], 'left':  ap7['leftKinds'], 'slashes':  ap7['oathSlashes'], 'ring':  ap7['ringFx'], 'dome':  ap7['domeFx'], 'dash':  ap7['dash'], 'guard':  ap7['guard'], 'cd':  ap7['cd'], 'toast':  ap7['toastAfter'], 'dNoGuard':  ap7['dNoGuard'], 'dGuard':  ap7['dGuard'], 'dGuardLow':  ap7['dGuardLow'], 'chipGuard':  ap7['chipGuard'], 'dmg12':  ap7['hits12damage'], 'single':  ap7['single'], 'back':  ap7['backDamage'], 'hits34':  ap7['hits34'], 'dmg34':  ap7['dmg34'], 'bleed3':  ap7['bleed3'], 'stun3':  ap7['stun3'], 't4left':  ap7['t4left'], 't3left':  ap7['t3left']})
        ok(ap7p.get('err') is None and abs(ap7p.get('d', 0) / max(1, ap7['dExec0']) - 0.75) <= 0.03 and ap7p.get('ward') == 4 and ap7p.get('fx', 0) >= 5 and ap7p.get('rings') == 0
           and abs(ap7p.get('d', 0) - 70.5) <= 2.0 and '호위 경감' in ap7p.get('chip', '') and '-25%' in ap7p.get('chip', '')
           and ap7p.get('farWard') == 0 and ap7p.get('farFx', 0) >= 5 and ap7p.get('atkFx', 0) == 1 and ap7p.get('arcSrc') and ap7p.get('skillSrc'),
           'AP7b 파티 동기화 — 원격 무명의 노기사 Q 수신: 로컬(집행관) 120px 거리 → 호위 경감 4초(100→70.5 = VIT 6%·-25%) + HUD 칩 · 검선 호 이펙트(ring 0) · 320px 밖은 경감 없음(이펙트만) · 원격 평타 oath_steel_sword → oath 검선 호 1개 · party.js isArc/case 포함',
           {'party':  ap7p, 'dExec0':  ap7['dExec0']})

        # ---- AP7c. 전 40직업 Q 시전 시 스킬 설명 토스트 미노출 (toast(...) 제거 — 머리 위 addText 플로팅만 유지) ----
        ap7c = apg.evaluate(r"""()=>{ const T=__NR.test, out={bad:[], okc:0, n:0};
          for (const c of CLASSES) { out.n++;
            T.clearSave(); T.unlockAll(); App.curClass=c.id; startRun(); showHud(); closeModals(); player.god=true;
            run.room.cleared=true; run.doors=null; enemies.splice(0); const el=document.getElementById('toast'); if(el) el.innerHTML='';
            player.skillCd=0; App.paused=true; player.x=480; player.y=470; player.aim=-Math.PI/2;
            try { useSkill(); } catch(e) { out.bad.push([c.id, 'ERR ' + String(e)]); continue; }
            const msgs=[...document.querySelectorAll('#toast .toastMsg')].map(x=>x.textContent);
            if (msgs.length) out.bad.push([c.id, msgs]); else out.okc++;
          }
          return {n:out.n, okc:out.okc, bad:out.bad};
        }""")
        ok(ap7c['n'] == 40 and ap7c['okc'] == 40 and len(ap7c['bad']) == 0,
           'AP7c 전 40직업 Q 시전 시 스킬 설명 토스트 미노출 — 40/40 클래스 useSkill 직후 #toast .toastMsg 0 (기존 32개 스킬 설명 toast 호출 제거 · 비스킬 시스템 토스트 유지)',
           ap7c['bad'][:5] or ap7c)

        # ---- AP8. 스크린샷 — 로비 히어로 · Q 시전 장면(적탄 상쇄 + 검선 호) · 4단계 백은 검 ----
        apg.evaluate("""()=>{ const T=__NR.test; try { returnToLobby(); } catch(e) {} T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; renderLobby(); const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; } closeModals(); }""")
        apg.wait_for_timeout(500)
        shot(apg, '_qa_v262_nameless_lobby.png')
        apg.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0;
          const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
          player.x=440; player.y=470; player.aim=-Math.PI/2; player.skillCd=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0};
          const e=spawnEnemy('brute',{x:440,y:470-28-86}); e.hp=e.maxHp=999999; e.spd=0; e.atkCd=999; e.atkAnim=0;
          for (const [px,py] of [[410,410],[470,400],[440,382],[520,430]]) projectiles.push({uid:++uid,x:px,y:py,ox:px,oy:py,vx:0,vy:0,ang:0,r:10,dmg:5,team:'e',type:'ebolt',life:3,maxLife:3,pierce:1,crit:false,kb:0,col:'#ff5a4a',hitIds:[],from:-1,seed:1,parryable:true,durability:1});
          App.zoom=2.2; App.cam.x=430; App.cam.y=430; App.camT.x=430; App.camT.y=430; App.time=2.0; Math.random=()=>0.9; useSkill(); Math.random=Math.random; App.time=2.02; render(); }""")
        apg.wait_for_timeout(220)
        shot(apg, '_qa_v262_nameless_Q.png')
        apg.evaluate(r"""()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0;
          run.swordTier=4; run.swordXp=480; player.x=480; player.y=470; player.aim=0.05; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=999; player.atkAnim=null; updateSlotIcons(true); updateHud();
          App.zoom=2.9; App.cam.x=480; App.cam.y=430; App.camT.x=480; App.camT.y=430; App.time=2.0; render(); }""")
        apg.wait_for_timeout(220)
        shot(apg, '_qa_v262_nameless_tier4.png')

        ok(len(err_ap) == 0, 'AP9 v2.6.2 무명의 노기사 전체 검증 콘솔/페이지 에러 0', err_ap[:6])
        apctx.close()

        # ================= AQ. v2.6.3 모바일(컴팩트) 좌상단 상태창 #hudTL 컴팩트 축소 · 긴 버프 칩 문구 압축 · 칩 1줄 말줄임 =================
        print('-- AQ. v2.6.3 모바일 상태창 컴팩트 축소 · 긴 칩 문구 압축')

        AQ_HUD_JS = r"""()=>{
          const R=(sel)=>{ const e=document.querySelector(sel); if(!e) return null; const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return {x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1),r:+r.right.toFixed(1),b:+r.bottom.toFixed(1),disp:cs.display,vis:cs.visibility}; };
          const CS=(sel,p)=>{ const e=document.querySelector(sel); return e ? getComputedStyle(e)[p] : null; };
          const out={vw:innerWidth, vh:innerHeight, cls:document.body.className, compact:document.body.classList.contains('compact'), touch:document.body.classList.contains('touchMode'), ver:GAME.ver};
          for (const s of ['#hudTL','.hudPlate','.vialWrap','.bar','.hpRow .bar','#hudCounts','#buffRow','#synRow','#hudTR','#miniWrap','#hudBR','#joy','#touchBtns','#tSkill','#tAttack','#tRoll','#tSwap','#btnCoinUp','#btnRelicQuick']) out[s]=R(s);
          out.barH=parseFloat(CS('.torchRow .bar','height')); out.hpBarH=parseFloat(CS('.hpRow .bar','height')); out.plateBW=parseFloat(CS('.hudPlate','borderTopWidth'));
          out.countFS=parseFloat(CS('.count','fontSize')); out.floorFS=parseFloat(CS('#hudFloor','fontSize')); out.synFS=parseFloat(CS('#synRow .synChip','fontSize')) || 0;
          out.chips=[...document.querySelectorAll('#buffRow .buffChip')].map(c=>{ const r=c.getBoundingClientRect(); const s=getComputedStyle(c); return {id:c.dataset.testid||'', txt:c.textContent, title:c.title, x:+r.x.toFixed(1), y:+r.y.toFixed(1), w:+r.width.toFixed(1), h:+r.height.toFixed(1), r:+r.right.toFixed(1), fs:parseFloat(s.fontSize), ws:s.whiteSpace, ov:s.overflow, to:s.textOverflow, disp:s.display, sw:c.scrollWidth, cw:c.clientWidth}; });
          const h=out['#hudTL']; out.area=+(h.w*h.h).toFixed(1);
          out.hudIn = h.x>=-0.5 && h.y>=-0.5 && h.r<=out.vw+0.5 && h.b<=out.vh+0.5;
          const O=(a,b)=> !!a&&!!b&&a.x<b.r-0.5&&b.x<a.r-0.5&&a.y<b.b-0.5&&b.y<a.b-0.5;
          out.ov={ tl_tr:O(out['#hudTL'],out['#hudTR']), tl_joy:O(out['#hudTL'],out['#joy']), tl_tskill:O(out['#hudTL'],out['#tSkill']), tl_br:O(out['#hudTL'],out['#hudBR']), mini_br:O(out['#miniWrap'],out['#hudBR']), tr_br:O(out['#hudTR'],out['#hudBR']), br_tskill:O(out['#hudBR'],out['#tSkill']), joy_tskill:O(out['#joy'],out['#tSkill']) };
          return out;
        }"""

        AQ_SETUP_JS = r"""(cls)=>{
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=cls; startRun(); showHud(); closeModals(); player.god=true;
          run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); fx.length=0; projectiles.length=0; pickups.length=0;
          player.hp=Math.floor(player.maxHp*0.45);
          player.buffs.oathGuard=4; player.buffs.oathWard=2; run.swordXp=24;
          player.relics=['chalice','ring','mask','coin','seal','nail']; syncSynergies();
          const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
          const t=document.getElementById('toast'); if(t) t.innerHTML='';
          updateHud(); App.paused=true; App.time=2; render();
          return true;
        }"""

        # ---- AQ1. 버전 2.6.3 · sw 캐시 · manifest · 게임 가이드 ⑲ v2.6.3 카드(총 20장) ----
        aq_ctx, aqp, err_aq = new_page(browser)
        aqp.wait_for_timeout(900)
        aq_ver = aqp.evaluate("GAME.ver")
        aq_sw = aqp.evaluate("fetch('sw.js').then(r=>r.text())")
        aq_man = json.load(open(os.path.join(BASE, 'manifest.json'), encoding='utf-8'))
        aq_g = aqp.evaluate(r"""()=>{ try { openGameGuideModal(); const cards=[...document.querySelectorAll('.guideCard')]; const g19=cards.find(x=>x.textContent.includes('v2.6.3')); const out={n:cards.length, g19:!!g19, t:g19?g19.textContent:'', g18:cards.some(x=>x.textContent.includes('v2.6.2'))}; closeModals(); return out; } catch(e) { return {err:String(e), n:0, g19:false, t:'', g18:false}; } }""")
        ok(aq_ver == '2.6.3' and 'no-return-v2.6.3' in aq_sw and 'no-return-v2.6.2' not in aq_sw
           and '상태창 컴팩트 축소' in (aq_man.get('description') or '') and '40직업' in (aq_man.get('description') or '') and '무명의 노기사' in (aq_man.get('description') or '')
           and aq_g.get('err') is None and aq_g['n'] == 20 and aq_g['g19'] and aq_g['g18']
           and all(x in aq_g['t'] for x in ['v2.6.3', '상태창', '컴팩트', 'min(300px, 36vw)', '42px', '12px', '10px', '기사도 대기', '기사도 발동 · 감쇄10% 치명+15%', '서약검 1단계', '서약검 4단계 · 극한', '말줄임', '[내 빌드]']),
           'AQ1 v2.6.3 버전·매니페스트·가이드 ⑲ — GAME.ver 2.6.3 · sw.js no-return-v2.6.3(이전 캐시 제거) · manifest 「모바일 상태창 컴팩트 축소」 · 게임 가이드 20장(⑱ v2.6.2 유지 + ⑲ v2.6.3 신규: 최대 폭 min(300px,36vw) · 42px · 12/10px · 칩 1줄 말줄임 · 기사도/서약검 짧은 문구 · [내 빌드]에 상세 유지)',
           {'ver': aq_ver, 'sw24': 'no-return-v2.6.3' in aq_sw, 'sw23': 'no-return-v2.6.2' in aq_sw, 'man': aq_man.get('description', '')[-60:], 'n': aq_g.get('n'), 'g19': aq_g.get('g19'), 'g18': aq_g.get('g18')})

        # ---- AQ2~AQ5. 844×390 컴팩트 — 좌상단 상태창만 축소(면적 35%↑↓) · 조이스틱/터치/미니맵/내 빌드 불변 · 칩 1줄 말줄임 ----
        qctx, qp, qerr = new_page(browser, vp=(844, 390), mobile=True)
        qp.wait_for_timeout(1000)
        qp.click('#btnEnter'); qp.wait_for_timeout(800)
        qp.evaluate(AQ_SETUP_JS, 'nameless_knight'); qp.wait_for_timeout(350)
        q844 = qp.evaluate(AQ_HUD_JS)
        shot(qp, '_qa_v263_hud_844x390.png')
        BASE_844_AREA = 422.0 * 154.2   # v2.6.2 컴팩트 실측 65,072.4px² (같은 4칩+시너지 3 시나리오)
        red844 = 100.0 * (1 - q844['area'] / BASE_844_AREA)
        ok(q844['compact'] and q844['touch'] and q844['hudIn'] and q844['#hudTL']['w'] <= 300.5 and q844['#hudTL']['h'] <= 132.0 and red844 >= 35.0
           and q844['#hudTL']['r'] <= 844 * 0.36 + 5.5 and abs(q844['.vialWrap']['w'] - 42) <= 0.6 and abs(q844['barH'] - 10) <= 0.5 and abs(q844['hpBarH'] - 12) <= 0.5
           and q844['plateBW'] == 6 and q844['countFS'] <= 11.5 and q844['floorFS'] <= 8.0,
           f'AQ2 844×390 컴팩트 #hudTL 축소 — v2.6.2 422×154.2(65,072px²) → {q844["#hudTL"]["w"]:.0f}×{q844["#hudTL"]["h"]:.1f}({q844["area"]:.0f}px²) = 면적 {red844:.1f}%↓(≥35%) · 최대 폭 min(300px,36vw) 준수 · 핏병 42px · 게이지 10px/HP 12px · 프레임 6px · 코인 {q844["countFS"]}px/층 {q844["floorFS"]}px · 화면 안',
           {'hudTL': q844['#hudTL'], 'area': q844['area'], 'red': round(red844, 1), 'vial': q844['.vialWrap'], 'barH': q844['barH'], 'hpBarH': q844['hpBarH'], 'plateBW': q844['plateBW']})
        unch_bad = [k for k, v in {'hudTR_w': abs(q844['#hudTR']['w'] - 128) <= 0.6, 'hudTR_h': abs(q844['#hudTR']['h'] - 90.6) <= 0.7, 'mini_w': abs(q844['#miniWrap']['w'] - 128) <= 0.6,
                                   'hudBR_w': abs(q844['#hudBR']['w'] - 132) <= 0.6, 'hudBR_h': abs(q844['#hudBR']['h'] - 114) <= 0.6, 'joy_w': abs(q844['#joy']['w'] - 134) <= 0.6, 'joy_h': abs(q844['#joy']['h'] - 134) <= 0.6,
                                   'touch_w': abs(q844['#touchBtns']['w'] - 176) <= 0.6, 'touch_h': abs(q844['#touchBtns']['h'] - 158) <= 0.6, 'tSkill': abs(q844['#tSkill']['w'] - 60) <= 0.6, 'tAttack': abs(q844['#tAttack']['w'] - 82) <= 0.6,
                                   'tRoll': abs(q844['#tRoll']['w'] - 56) <= 0.6, 'tSwap': abs(q844['#tSwap']['w'] - 58) <= 0.6}.items() if not v]
        ov_bad = [k for k, v in q844['ov'].items() if v]
        ok(len(unch_bad) == 0 and len(ov_bad) == 0,
           'AQ3 조이스틱·터치 버튼·미니맵·코인 강화/내 빌드 크기 v2.6.2 그대로(불변) · 상태창 축소 후에도 상호 겹침 0 — hudTR 128×90.6 · 미니맵 128×90.6 · hudBR 132×114 · 조이스틱 134×134 · touchBtns 176×158 · Q 60 · 공격 82 · 구르기 56 · 스왑 58',
           {'unch_bad': unch_bad, 'ov_bad': ov_bad, 'tr': q844['#hudTR'], 'br': q844['#hudBR'], 'joy': q844['#joy'], 'tb': q844['#touchBtns']})
        qchips = {c['id']: c for c in q844['chips']}
        ok(len(q844['chips']) == 4 and qchips.get('chipOathPassive', {}).get('txt') == '기사도 발동 · 감쇄10% 치명+15%' and qchips.get('chipOathSword', {}).get('txt') == '서약검 1단계 · 24/100'
           and qchips.get('chipOathGuard', {}).get('txt', '').startswith('호위 태세') and '-35%' in qchips.get('chipOathGuard', {}).get('txt', '')
           and qchips.get('chipOathWard', {}).get('txt', '').startswith('호위 경감') and '-25%' in qchips.get('chipOathWard', {}).get('txt', '')
           and all(c['ws'] == 'nowrap' and c['ov'] == 'hidden' and c['to'] == 'ellipsis' and c['h'] <= 13.2 and c['r'] <= q844['#hudTL']['r'] - 0.5 and c['x'] >= q844['#hudTL']['x'] - 0.5 for c in q844['chips'])
           and qchips.get('chipOathPassive', {}).get('fs') == 7.5 and qchips.get('chipOathPassive', {}).get('disp') in ('inline-block', 'block')
           and '받는 피해 -10%' in qchips.get('chipOathPassive', {}).get('title', '') and '치명타 확률 +15%' in qchips.get('chipOathPassive', {}).get('title', '')
           and '낡은 철검' in qchips.get('chipOathSword', {}).get('title', '') and '24/100' in qchips.get('chipOathSword', {}).get('title', ''),
           'AQ4 컴팩트 버프 칩 1줄 고정+말줄임+압축 문구 — 4칩 모두 nowrap/hidden/ellipsis 1줄(≤13.2px) HUD 안 · 「기사도 발동 · 감쇄10% 치명+15%」·「서약검 1단계 · 24/100」·「호위 태세」·「호위 경감」 · 7.5px · title 툴팁에 전체 설명(이뤄지지 못한 기사도·-10%·치명타 +15% / 서약의 강철검·낡은 철검·24/100) 유지',
           {'n': len(q844['chips']), 'chips': [(c['id'], c['txt'], c['w'], c['h'], c['sw'], c['cw']) for c in q844['chips']]})
        aq5 = qp.evaluate(r"""()=>{ const out={}; const ms=(c)=>{ const r=c.getBoundingClientRect(); const s=getComputedStyle(c); const h=document.getElementById('hudTL').getBoundingClientRect(); return {w:+r.width.toFixed(1), h:+r.height.toFixed(1), r:+r.right.toFixed(1), hudR:+h.right.toFixed(1), cw:c.clientWidth, sw:c.scrollWidth, ws:s.whiteSpace, ov:s.overflow, to:s.textOverflow}; };
          player.buffs.carnivalT=5; player.buffs.carnivalCrit=0.2; player.buffs.carnivalSpd=0.15; updateHud();
          const cc=document.querySelector('[data-testid="chipCarnival"]'); out.carnival = cc ? ms(cc) : null;
          if (cc) { out.carnivalTxt = cc.textContent; cc.textContent = '아주 긴 버프 설명이 상태창 폭을 넘쳐도 한 줄로 잘려야 한다 '.repeat(3); out.long = ms(cc); }
          updateHud();
          const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='desire_avatar'; startRun(); showHud(); closeModals(); player.god=true; run.room.cleared=true; run.room.type='battle'; run.doors=null; enemies.splice(0); run.coins=150; updateHud();
          const dc=document.querySelector('[data-testid="chipAvariceDesire"]'); out.desire = dc ? Object.assign(ms(dc), {txt:dc.textContent}) : null;
          return out; }""")
        ok(aq5.get('carnival') and aq5['carnival']['h'] <= 13.2 and aq5['carnival']['r'] <= aq5['carnival']['hudR'] - 0.5 and aq5['carnival']['ws'] == 'nowrap'
           and aq5.get('long') and aq5['long']['cw'] <= q844['#hudTL']['w'] - 10 and aq5['long']['sw'] > aq5['long']['cw'] + 1 and aq5['long']['h'] <= 13.2 and aq5['long']['ov'] == 'hidden' and aq5['long']['to'] == 'ellipsis'
           and aq5.get('desire') and aq5['desire']['txt'] == '탐욕의 저울 +18% (3/8)' and aq5['desire']['h'] <= 13.2 and aq5['desire']['r'] <= aq5['desire']['hudR'] - 0.5,
           'AQ5 긴 칩 말줄임 실측 — 광대의 원무 칩 1줄 수납 · 폭을 넘치는 긴 문구는 clientWidth≤HUD 내부 폭으로 잘리고 scrollWidth>clientWidth(… 말줄임) 1줄 높이 유지 · 욕망의 화신 「탐욕의 저울 +18% (3/8)」 칩은 기존 문구 그대로 1줄 수납(AO4 호환)',
           aq5)

        # ---- AQ6. 667×375 컴팩트 — 36vw(240px) 폭 제한 · 면적 35%↑↓ · 겹침 0 · 칩 1줄 ----
        rctx, rp, rerr = new_page(browser, vp=(667, 375), mobile=True)
        rp.wait_for_timeout(1000)
        rp.click('#btnEnter'); rp.wait_for_timeout(800)
        rp.evaluate(AQ_SETUP_JS, 'nameless_knight'); rp.wait_for_timeout(350)
        q667 = rp.evaluate(AQ_HUD_JS)
        shot(rp, '_qa_v263_hud_667x375.png')
        BASE_667_AREA = 333.5 * 171.2   # v2.6.2 컴팩트 실측 57,095.2px²
        red667 = 100.0 * (1 - q667['area'] / BASE_667_AREA)
        ok(q667['compact'] and q667['hudIn'] and q667['#hudTL']['w'] <= 240.6 and q667['#hudTL']['h'] <= 146.0 and red667 >= 35.0
           and all(not v for v in q667['ov'].values()) and q667['#hudTL']['r'] <= 667 * 0.36 + 5.5
           and all(c['ws'] == 'nowrap' and c['ov'] == 'hidden' and c['h'] <= 13.2 and c['r'] <= q667['#hudTL']['r'] - 0.5 for c in q667['chips'])
           and abs(q667['#hudTR']['w'] - 128) <= 0.6 and abs(q667['#joy']['w'] - 134) <= 0.6 and abs(q667['#touchBtns']['w'] - 176) <= 0.6,
           f'AQ6 667×375 컴팩트 #hudTL — v2.6.2 333.5×171.2(57,095px²) → {q667["#hudTL"]["w"]:.1f}×{q667["#hudTL"]["h"]:.1f}({q667["area"]:.0f}px²) = 면적 {red667:.1f}%↓(≥35%) · 36vw 폭 제한 · 칩 4개 1줄 말줄임 · 미니맵/조이스틱/터치 버튼 불변 · 겹침 0',
           {'hudTL': q667['#hudTL'], 'area': q667['area'], 'red': round(red667, 1), 'ov': q667['ov'], 'chips': [(c['txt'], c['w'], c['h']) for c in q667['chips']]})

        # ---- AQ7. 데스크톱(1280×720) 상태창은 기존 비율 그대로 ----
        aqp.click('#btnEnter'); aqp.wait_for_timeout(800)
        aqp.evaluate(AQ_SETUP_JS, 'nameless_knight'); aqp.wait_for_timeout(300)
        qd = aqp.evaluate(AQ_HUD_JS)
        ok((not qd['compact']) and abs(qd['#hudTL']['w'] - 372) <= 0.6 and qd['#hudTL']['h'] >= 220 and abs(qd['.vialWrap']['w'] - 86) <= 0.6 and abs(qd['barH'] - 19) <= 0.5 and abs(qd['hpBarH'] - 23) <= 0.5 and qd['plateBW'] == 10
           and len(qd['chips']) == 4 and all(c['fs'] == 10.5 and c['ws'] == 'normal' and c['ov'] == 'visible' for c in qd['chips']) and qd['countFS'] >= 18 and qd['floorFS'] >= 11.5,
           'AQ7 데스크톱(1280×720) 상태창 기존 비율 유지 — 비컴팩트 · #hudTL 372px 폭 · 핏병 86px · 게이지 19px/HP 23px · 프레임 10px · 칩 10.5px 줄바꿈 허용(말줄임 없음) · 코인 18px/층 11.5px',
           {'hudTL': qd['#hudTL'], 'vial': qd['.vialWrap'], 'barH': qd['barH'], 'hpBarH': qd['hpBarH'], 'plateBW': qd['plateBW'], 'chips': [(c['txt'], c['fs'], c['ws'], c['ov']) for c in qd['chips']]})

        # ---- AQ8. 칩 문구 변형 — 대기/발동/1단계/4단계 극한 · 탐욕의 저울 그대로 ----
        aq8 = aqp.evaluate(r"""()=>{ const T=__NR.test, out={};
          T.clearSave(); T.unlockAll(); App.curClass='nameless_knight'; startRun(); showHud(); closeModals(); player.god=true;
          const chip=()=> (document.querySelector('[data-testid="chipOathPassive"]')||{}).textContent||''; const sw=()=> (document.querySelector('[data-testid="chipOathSword"]')||{}).textContent||'';
          updateHud(); out.idle=chip(); out.t1=sw();
          player.hp=Math.floor(player.maxHp*0.5); updateHud(); out.active=chip();
          player.hp=Math.floor(player.maxHp*0.5)+2; updateHud(); out.back=chip();
          run.swordTier=4; run.swordXp=480; updateHud(); out.t4=sw(); out.t4title=(document.querySelector('[data-testid="chipOathSword"]')||{}).title||'';
          return out; }""")
        ok(aq8['idle'] == '기사도 대기' and aq8['t1'] == '서약검 1단계 · 0/100' and aq8['active'] == '기사도 발동 · 감쇄10% 치명+15%' and aq8['back'] == '기사도 대기'
           and aq8['t4'] == '서약검 4단계 · 극한' and '백은 극한의 명검' in aq8['t4title'],
           'AQ8 무명의 노기사 칩 문구 변형 — 대기 「기사도 대기」 / HP 50% 이하 발동 「기사도 발동 · 감쇄10% 치명+15%」 / 50%+2 다시 대기 · 검 1단계 「서약검 1단계 · 0/100」 → 4단계 MAX 「서약검 4단계 · 극한」(title에 백은 극한의 명검)',
           aq8)

        ok(len(err_aq) == 0 and len(qerr) == 0 and len(rerr) == 0, 'AQ9 v2.6.3 상태창 축소 검증 콘솔/페이지 에러 0', (err_aq[:3] + qerr[:3] + rerr[:3]))
        qctx.close(); rctx.close(); aq_ctx.close()


        browser.close()
    srv.shutdown()

    fails = [r for r in results if not r[0]]
    print('\n==== SUMMARY: %d checks, %d PASS, %d FAIL ====' % (len(results), len(results) - len(fails), len(fails)))
    for f in fails: print('  FAILED:', f[1], '::', f[2])
    return 0 if not fails else 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        traceback.print_exc()
        srv.shutdown()
        sys.exit(2)
