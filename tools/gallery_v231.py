# -*- coding: utf-8 -*-
"""v2.3.1 육안 검수 갤러리 — 무기별 대기(우/좌)·공격 컷을 한 장에 합성한다.
usage: python3 tools/gallery_v231.py <out_png> <mode> [cls:weapon ...]
  mode: idle (대기 우/좌 2컷) | pose (대기·걷기·공격 3컷) | atk (공격 4컷)
"""
import os, sys, math
from playwright.sync_api import sync_playwright
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(qa.BASE, 'shots', '_gallery_v231.png')
MODE = sys.argv[2] if len(sys.argv) > 2 else 'idle'
SPECS = sys.argv[3:] or ['exec:greatsword', 'exec:axe', 'exec:mace', 'exec:cleaver', 'exec:twin_daggers', 'exec:rapier',
                         'exec:halberd', 'exec:harpoon', 'exec:whip', 'abyss:bone_staff', 'powder:shotgun', 'powder:musket',
                         'exec:revolver', 'exec:crossbow', 'exec:flamer', 'exec:throwing_axes', 'abyss:grimoire', 'fortune:tarot']

SETUP = r"""([cls, wt, aim, left]) => {
  const T = __NR.test;
  T.clearSave(); T.unlockAll(); App.curClass = cls; startRun(); showHud(); closeModals();
  player.god = true; enemies.splice(0); pickups.length = 0; objects.length = 0; T.clearTraps();
  run.doors = null; run.room.cleared = true; run.room.type = 'battle';
  T.equip(wt, 0, null);
  player.x = 480; player.y = 470; player.aim = aim; player.moving = false; player.atkAnim = null; player.rollT = 0; player.recoilT = 0; player.hitFlash = 0;
  T.setTorch(100); App.time = 2.0; App.zoom = 2.0; App.cam.x = 480; App.cam.y = 470 - 44; App.camT.x = 480; App.camT.y = 470 - 44;
  App.paused = true; App.shake = 0; App.hitstop = 0; App.time = 1.0;
  const bn = document.getElementById('banner'); if (bn) bn.classList.remove('show');
  render();
  return { cls: player.cls, has: !!(typeof weaponSpriteInfo === 'function' && weaponSpriteInfo(wt)).img };
}"""

FRAME = r"""([kind, which, aim]) => {
  player.aim = aim; player.recoilT = 0; player.hitFlash = 0;
  if (kind === 'idle') {
    player.moving = false; player.atkAnim = null; player.gait = Object.assign({}, player.gait, { moving: false, phase: 0, bob: 0, sway: 0 });
  } else if (kind === 'walk') {
    player.moving = true; player.atkAnim = null;
    player.gait = Object.assign({}, player.gait, { moving: true, phase: (which + 0.5) / 12, beat: which % 3, bob: 0, sway: 0, strideL: 0, strideR: 0, liftL: 0, liftR: 0 });
  } else {
    player.moving = false; player.gait = Object.assign({}, player.gait, { moving: false, phase: 0, bob: 0, sway: 0 });
    fx.length = 0; projectiles.length = 0; texts.length = 0; parts.length = 0;
    player.atkCd = 0; player.atkAnim = null; player.reloadT = 0; player.ammo = 99;
    doAttack();
    if (player.atkAnim) {
      player.atkAnim.t = player.atkAnim.dur * which;
      player.atkAnim.impact = true;
    }
    fx.length = 0; projectiles.length = 0; parts.length = 0;
  }
  render();
  return true;
}"""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx, pg, errs = qa.new_page(browser, vp=(1200, 900))
        pg.wait_for_timeout(1500)
        CW, CH = 440, 400
        cuts = [('idle', 0, 0.0), ('idle', 0, 3.14159265), ('atk', 0.2, 0.0), ('atk', 0.44, 0.0), ('atk', 0.62, 0.0), ('atk', 0.85, 0.0)]
        if MODE == 'idle':
            cuts = [('idle', 0, 0.0), ('idle', 0, 3.14159265)]
        elif MODE == 'pose':
            cuts = [('idle', 0, 0.0), ('walk', 3, 0.0), ('atk', 0.44, 0.0)]
        elif MODE == 'aim':
            cuts = [('idle', 0, 0.0), ('idle', 0, -math.pi / 2), ('idle', 0, math.pi), ('idle', 0, math.pi / 2)]
        cols = len(cuts) if MODE != 'atk' else 4
        rows = len(SPECS)
        mont = Image.new('RGB', (CW * cols, CH * rows), (18, 14, 20))
        for r, spec in enumerate(SPECS):
            cls, wt = spec.split(':')
            info = pg.evaluate(SETUP, [cls, wt, 0.0, False])
            pg.wait_for_timeout(60)
            vp = pg.viewport_size
            cx, cy = vp['width'] / 2, vp['height'] / 2
            clip = {'x': cx - CW / 2, 'y': cy - CH / 2, 'width': CW, 'height': CH}
            for c, (kind, which, aim) in enumerate(cuts):
                if MODE == 'atk' and kind == 'atk':
                    which = [0.2, 0.3, 0.44, 0.62][c % 4]
                pg.evaluate(FRAME, [kind, which, aim])
                pg.wait_for_timeout(25)
                tmp = os.path.join(qa.BASE, 'shots', '_tmp_g.png')
                pg.screenshot(path=tmp, clip=clip)
                mont.paste(Image.open(tmp).convert('RGB'), (c * CW, r * CH))
            print(spec, info, flush=True)
        mont.save(OUT)
        print('saved', OUT, 'ERRS', errs[:4])
        browser.close()


if __name__ == '__main__':
    main()
