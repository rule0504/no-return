# -*- coding: utf-8 -*-
"""v2.3.0 육안 검수 — 12프레임 걷기(0..11) + 12프레임 공격(0..11) 6×4 몽타주 캡처.
usage: python3 tools/probe_v230.py <outdir> cls:weapon[:left] ...
"""
import os, sys, json
from playwright.sync_api import sync_playwright
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(qa.BASE, 'shots_v230')
os.makedirs(OUT, exist_ok=True)
SPECS = sys.argv[2:] or ['exec:greatsword']

SETUP = r"""([cls, wt, left]) => {
  const T = __NR.test;
  T.clearSave(); T.unlockAll(); App.curClass = cls; startRun(); showHud(); closeModals();
  player.god = true; enemies.splice(0); pickups.length = 0; objects.length = 0; T.clearTraps();
  run.doors = null; run.room.cleared = true; run.room.type = 'battle';
  T.equip(wt, 0, null);
  player.x = 480; player.y = 470; player.aim = left ? Math.PI : 0; player.moving = false; player.atkAnim = null; player.rollT = 0; player.recoilT = 0; player.hitFlash = 0;
  T.setTorch(100); App.time = 2.0; App.zoom = 2.2; App.cam.x = 480; App.cam.y = 470 - 44; App.camT.x = 480; App.camT.y = 470 - 44;
  App.paused = true; App.shake = 0; App.hitstop = 0; App.time = 1.0;
  const bn = document.getElementById('banner'); if (bn) bn.classList.remove('show');
  return { cls: player.cls, fam: __NR.state().player.grip.family };
}"""

FRAME = r"""([kind, idx, left]) => {
  const aim = left ? Math.PI : 0;
  player.aim = aim; player.recoilT = 0; player.hitFlash = 0;
  if (kind === 'walk') {
    player.moving = true; player.atkAnim = null;
    player.gait = Object.assign({}, player.gait, { moving: true, phase: (idx + 0.5) / 12, beat: idx % 3, bob: 0, sway: 0, strideL: 0, strideR: 0, liftL: 0, liftR: 0 });
  } else {
    player.moving = false; player.gait = Object.assign({}, player.gait, { moving: false, phase: 0, bob: 0, sway: 0 });
    fx.length = 0; projectiles.length = 0; texts.length = 0; parts.length = 0;
    player.atkCd = 0; player.atkAnim = null; player.moving = false; player.reloadT = 0; player.ammo = 99;
    doAttack();
    if (player.atkAnim) {
      const F = __NR.FAMILY_MOTION[player.atkAnim.fam] || __NR.FAMILY_MOTION.heavy;
      const a = F.fr[idx], b = F.fr[idx + 1] || 1.0;
      player.atkAnim.t = player.atkAnim.dur * Math.min(0.995, (a + b) / 2);
      player.atkAnim.impact = true;
    }
    fx.length = 0; projectiles.length = 0; parts.length = 0;
  }
  render();
  const s = __NR.state();
  return { sheet: s.player.sheet, fam: s.player.atkMotion.fam, hand: [player._handX, player._handY] };
}"""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx, pg, errs = qa.new_page(browser, vp=(1200, 900))
        pg.wait_for_timeout(1400)
        CW, CH = 200, 210
        for spec in SPECS:
            parts = spec.split(':')
            cls, wt = parts[0], parts[1]
            left = len(parts) > 2 and parts[2] == 'left'
            info = pg.evaluate(SETUP, [cls, wt, left])
            pg.wait_for_timeout(100)
            vp = pg.viewport_size
            cx, cy = vp['width'] / 2, vp['height'] / 2
            clip = {'x': cx - CW / 2, 'y': cy - CH / 2, 'width': CW, 'height': CH}
            mont = Image.new('RGB', (CW * 6, CH * 4), (20, 16, 24))
            logs = []
            for kind, rowbase in (('walk', 0), ('atk', 2)):
                for idx in range(12):
                    st = pg.evaluate(FRAME, [kind, idx, left])
                    pg.wait_for_timeout(30)
                    tmp = os.path.join(OUT, '_tmp.png')
                    pg.screenshot(path=tmp, clip=clip)
                    tile = Image.open(tmp).convert('RGB')
                    mont.paste(tile, ((idx % 6) * CW, (rowbase + idx // 6) * CH))
                    logs.append((kind, idx, st['sheet'].get('part'), st['sheet'].get('idx'), st['sheet'].get('row'), st['sheet'].get('col'), st['fam']))
            name = f"{cls}_{wt}{'_left' if left else ''}.png"
            mont.save(os.path.join(OUT, name))
            print(spec, info, 'frames', [(l[0], l[1], l[3]) for l in logs][::3], 'ok')
        print('ERRS', errs[:5])
        browser.close()


if __name__ == '__main__':
    main()
