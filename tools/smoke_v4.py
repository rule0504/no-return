# -*- coding: utf-8 -*-
"""v0.4.0 quick smoke: load, lobby/combat shots, modal close, interact button, cooldown"""
import os, sys, json, time, threading, http.server, socketserver, functools
from playwright.sync_api import sync_playwright
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, 'shots')
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
Handler = functools.partial(QuietHandler, directory=BASE)
class QServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True; daemon_threads = True
srv = QServer(("127.0.0.1", 0), Handler); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{PORT}/index.html'
def st(pg): return pg.evaluate('window.__NR.state()')
with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
    ctx = b.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
    pg = ctx.new_page(); errs = []
    pg.on('console', lambda m: errs.append('console::' + m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append('pageerror::' + str(e)))
    pg.goto(URL); pg.wait_for_timeout(800)
    pg.wait_for_function('window.__NR && window.__NR.gfxReady', timeout=20000)
    pg.wait_for_timeout(400)
    print('gfx', pg.evaluate('window.__NR.gfxCount'))
    pg.screenshot(path=os.path.join(SHOTS, 'smoke_lobby.png'))
    pg.evaluate("window.__NR.test.clearSave(); window.__NR.test.setGems(300)")
    pg.wait_for_timeout(200)
    pg.click('#btnEnter'); pg.wait_for_timeout(700)
    print('state0', json.dumps(st(pg)['run'], ensure_ascii=False)[:200])
    pg.screenshot(path=os.path.join(SHOTS, 'smoke_combat.png'))
    # attack fx
    pg.evaluate("window.__NR.test.spawnEnemy('skeleton', -70, -60); window.__NR.test.spawnEnemy('ghoul', 70, -60)")
    pg.evaluate("window.__NR.App.mouse.x = 800; window.__NR.App.mouse.y = 300; window.__NR.App.mouse.down = true")
    pg.wait_for_timeout(130); pg.evaluate("window.__NR.App.mouse.down = false")
    pg.wait_for_timeout(60)
    pg.screenshot(path=os.path.join(SHOTS, 'smoke_slash.png'))
    pg.evaluate("window.__NR.test.killEnemies()"); pg.wait_for_timeout(300)
    pg.evaluate("window.__NR.test.teleport(480, 190)"); pg.wait_for_timeout(350)
    pg.screenshot(path=os.path.join(SHOTS, 'smoke_doors.png'))
    # coin modal
    pg.evaluate("window.__NR.openCoinUpModal()"); pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(SHOTS, 'smoke_upg.png'))
    print('modal', st(pg)['modal'])
    pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    print('after esc modal', st(pg)['modal'])
    # roll shot
    pg.evaluate("window.__NR.test.teleport(480, 380); window.__NR.App.keys.KeyD = true; window.__NR.tryRoll()")
    pg.wait_for_timeout(110)
    pg.screenshot(path=os.path.join(SHOTS, 'smoke_roll.png'))
    pg.evaluate("window.__NR.App.keys.KeyD = false")
    pg.wait_for_timeout(400)
    print('ERRORS', errs[:10])
    ctx.close()
    # mobile
    ctx2 = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=1, is_mobile=True, has_touch=True)
    pgm = ctx2.new_page(); errsm = []
    pgm.on('console', lambda m: errsm.append('console::' + m.text) if m.type == 'error' else None)
    pgm.on('pageerror', lambda e: errsm.append('pageerror::' + str(e)))
    pgm.goto(URL); pgm.wait_for_timeout(800)
    pgm.wait_for_function('window.__NR && window.__NR.gfxReady', timeout=20000)
    pgm.evaluate("window.__NR.test.clearSave(); window.__NR.test.setGems(300)")
    pgm.wait_for_timeout(200)
    pgm.screenshot(path=os.path.join(SHOTS, 'smoke_mobile_lobby.png'))
    pgm.tap('#btnEnter'); pgm.wait_for_timeout(700)
    pgm.evaluate("window.__NR.test.killEnemies()"); pgm.wait_for_timeout(300)
    pgm.evaluate("window.__NR.test.teleport(480, 190)"); pgm.wait_for_timeout(400)
    print('mobile attack btn', st(pgm)['attackBtn'], st(pgm)['nearInteract'])
    pgm.screenshot(path=os.path.join(SHOTS, 'smoke_mobile_interact.png'))
    # tap attack button -> warn modal
    bb = pgm.locator('#tAttack').bounding_box(); print('tAttack box', bb)
    pgm.touchscreen.tap(bb['x'] + bb['width']/2, bb['y'] + bb['height']/2); pgm.wait_for_timeout(350)
    print('mobile modal after tap', st(pgm)['modal'])
    pgm.screenshot(path=os.path.join(SHOTS, 'smoke_mobile_warn.png'))
    # cancel via X
    cx = pgm.locator('[data-testid="modalClose"]').bounding_box(); print('closeX box', cx)
    if cx:
        pgm.touchscreen.tap(cx['x'] + cx['width']/2, cx['y'] + cx['height']/2); pgm.wait_for_timeout(300)
    print('mobile modal after X tap', st(pgm)['modal'])
    # coin modal: tap btnCoinUp -> upg, buy STR, tap closeX
    pgm.evaluate("window.__NR.test.setCoins(200)"); pgm.wait_for_timeout(250)
    pgm.tap('[data-testid="btnCoinUp"]'); pgm.wait_for_timeout(300)
    print('upg modal', st(pgm)['modal'], 'coins', st(pgm)['run']['coins'])
    pgm.tap('[data-testid="buy-STR"]'); pgm.wait_for_timeout(250)
    print('after buy upg', st(pgm)['run']['upg'], 'modal', st(pgm)['modal'])
    bb2 = pgm.locator('[data-testid="modalClose"]').bounding_box(); print('closeX box2', bb2)
    pgm.screenshot(path=os.path.join(SHOTS, 'smoke_mobile_upg.png'))
    pgm.touchscreen.tap(bb2['x'] + bb2['width']/2, bb2['y'] + bb2['height']/2); pgm.wait_for_timeout(350)
    print('after X tap modal', st(pgm)['modal'])
    print('MOBILE ERRORS', errsm[:10])
    ctx2.close(); b.close()
