# -*- coding: utf-8 -*-
"""v2.2.1 육안 검수용 — 플레이어 확대 스크린샷 (직업·무기·프레임·포즈 조합).
usage: python3 tools/shot_v221.py <outdir> <spec...>
  spec 예: exec:greatsword:right  (직업:무기:aim)  → idle / walk0..3 / atk0..3 8컷 확대 캡처
"""
import os, sys, json
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(qa.BASE, 'shots_v221')
os.makedirs(OUT, exist_ok=True)
SPECS = sys.argv[2:] or ['exec:greatsword:right']

AIMS = {'right': 0.0, 'left': 3.14159265, 'up': -1.5707963, 'down': 1.5707963, 'upright': -0.6, 'downright': 0.6}

JS_SETUP = r"""([cls, wt, aim, rar]) => {
  const T = __NR.test;
  T.clearSave(); T.unlockAll(); App.curClass = cls; startRun(); showHud(); closeModals();
  player.god = true; enemies.splice(0); pickups.length = 0; objects.length = 0; T.clearTraps();
  run.doors = null; run.room.cleared = true; run.room.type = 'battle';
  fx.length = 0; projectiles.length = 0; texts.length = 0; parts.length = 0;
  T.equip(wt, rar == null ? 0 : rar, null);
  player.x = 480; player.y = 430; player.aim = aim; player.moving = false; player.atkAnim = null; player.rollT = 0; player.recoilT = 0; player.hitFlash = 0;
  App.zoom = 3.0; App.cam.x = 480; App.cam.y = 430 - 44; App.camT.x = App.cam.x; App.camT.y = App.cam.y;
  App.paused = true; App.shake = 0; App.hitstop = 0; App.time = 1.0;
  document.getElementById('banner') && document.getElementById('banner').classList.remove('show');
  render();
  return { gfx: __NR.gfxReady, cls: player.cls, sheet: !!GFX['sheet_' + player.cls] };
}"""

JS_STATE = r"""([kind, col, aim]) => {
  player.aim = aim;
  if (kind === 'idle') {
    player.moving = false; player.atkAnim = null; player.gait = Object.assign({}, player.gait, { moving: false, phase: 0, bob: 0, sway: 0 });
  } else if (kind === 'walk') {
    player.moving = true; player.atkAnim = null;
    player.gait = Object.assign({}, player.gait, { moving: true, phase: (col + 0.5) / 4, beat: col, bob: 0, sway: 0, strideL: 0, strideR: 0, liftL: 0, liftR: 0 });
  } else if (kind === 'atk') {
    player.moving = false; player.gait = Object.assign({}, player.gait, { moving: false, phase: 0, bob: 0, sway: 0 });
    player.atkCd = 0; player.atkAnim = null; doAttack();
    if (player.atkAnim) { const ks = [0.12, 0.36, 0.51, 0.86]; player.atkAnim.t = player.atkAnim.dur * ks[col]; }
  }
  render();
  const s = __NR.state();
  return { sheet: s.player.sheet, atk: s.player.atkMotion, hand: [player._handX, player._handY] };
}"""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx, pg, errs = qa.new_page(browser)
        pg.wait_for_timeout(1200)
        for spec in SPECS:
            parts = spec.split(':')
            cls, wt = parts[0], parts[1]
            aim = AIMS.get(parts[2] if len(parts) > 2 else 'right', 0.0)
            rar = int(parts[3]) if len(parts) > 3 else 0
            info = pg.evaluate(JS_SETUP, [cls, wt, aim, rar])
            pg.wait_for_timeout(120)
            vp = pg.viewport_size
            cx, cy = vp['width'] / 2, vp['height'] / 2
            clip = {'x': cx - 190, 'y': cy - 210, 'width': 400, 'height': 400}
            shots = []
            for kind, col in [('idle', 0)] + [('walk', c) for c in range(4)] + [('atk', c) for c in range(4)]:
                st = pg.evaluate(JS_STATE, [kind, col, aim])
                pg.wait_for_timeout(60)
                name = f'{cls}_{wt}_{parts[2] if len(parts) > 2 else "right"}_{kind}{col}.png'
                path = os.path.join(OUT, name)
                pg.screenshot(path=path, clip=clip)
                shots.append((name, st))
            print(json.dumps({'spec': spec, 'gfx': info, 'shots': [(n, s['sheet'], s['atk']['phase'] if s['atk']['active'] else None, [round(x, 1) if x is not None else None for x in s['hand']]) for n, s in shots]}, ensure_ascii=False))
        print('ERRS', errs[:5])
        browser.close()


if __name__ == '__main__':
    main()
