# -*- coding: utf-8 -*-
"""v2.3.3 육안 검수 — 지정 cls:weapon[:left[:frac]] 클립 캡처.
usage: python3 tools/probe_v233.py <outdir> cls:weapon[:left][:frac] ...
"""
import os, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(qa.BASE, 'shots', '_v233_probe')
os.makedirs(OUT, exist_ok=True)
SPECS = sys.argv[2:] or ['exec:greatsword']

CLIP = r"""([clsId, wt, rar, frac, zoom, left]) => {
  const T = __NR.test;
  const need = !player || player.cls !== clsId || !run || !run.room;
  if (need) {
    T.clearSave(); T.unlockAll(); App.curClass = clsId; startRun(); showHud(); closeModals();
    player.god = true; run.floor = 1; run.depth = 1; run.room.cleared = true; run.doors = null;
    enemies.splice(0); pickups.length = 0; objects.length = 0; T.clearTraps(); T.setTorch(100);
  }
  T.equip(wt, rar, null);
  fx.length = 0; projectiles.length = 0; texts.length = 0; parts.length = 0;
  player.x = 480; player.y = 470; player.aim = left ? Math.PI : 0;
  player.moving = false; player.gait = { moving: false, phase: 0, bob: 0, sway: 0 };
  player.atkCd = 0; player.atkAnim = null; player.reloadT = 0; player.ammo = 99;
  player.rollT = 0; player.recoilT = 0; App.hitstop = 0; App.shake = 0; App.paused = true;
  if (frac != null) { doAttack(); const at = player.atkAnim; if (at) at.t = at.dur * frac; }
  App.zoom = zoom; App.cam.x = 480; App.cam.y = 470 - 44; App.camT.x = 480; App.camT.y = 470 - 44;
  App.time = 2.0; fx.length = 0; projectiles.length = 0; parts.length = 0; render();
  return { hand: [player._handX, player._handY] };
}"""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx, pg, errs = qa.new_page(browser, vp=(1200, 900))
        pg.wait_for_timeout(1500)
        pg.evaluate("""() => { const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true; run.floor=1; run.depth=1; run.room.cleared=true; run.doors=null; enemies.splice(0); pickups.length=0; objects.length=0; T.clearTraps(); T.setTorch(100); player.x=480; player.y=470; player.aim=0; player.moving=false; player.atkAnim=null; App.paused=true; App.time=2.0; document.getElementById('toast').innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show'); }""")
        vp = pg.viewport_size
        clip = {'x': vp['width'] / 2 - 220, 'y': vp['height'] / 2 - 210, 'width': 440, 'height': 420}
        for spec in SPECS:
            parts = spec.split(':')
            cls_id, wt = parts[0], parts[1]
            left = len(parts) > 2 and parts[2] == 'left'
            frac = float(parts[3]) if len(parts) > 3 else None
            info = pg.evaluate(CLIP, [cls_id, wt, 1, frac, 2.4, left])
            pg.wait_for_timeout(90)
            name = '_v233_%s_%s%s%s.png' % (cls_id, wt, '_left' if left else '', '_atk' if frac is not None else '')
            pg.screenshot(path=os.path.join(OUT, name), clip=clip)
            print('shot', name, info)
        print('ERRS', errs[:5])
        browser.close()


if __name__ == '__main__':
    main()
