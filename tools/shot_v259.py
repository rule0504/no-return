#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.9 검수 스크린샷 — 5대 극단 화신 Q 인게임 컷(전체 + 클로즈업) + 몽타주.
   전체 화면 컷(_qa_v259_<cls>_Q.png)은 qa.py AM8 섹션에서도 촬영한다."""
import os, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, 'shots')
sys.path.insert(0, BASE)
import qa
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
def font(sz): return ImageFont.truetype(FONT, sz) if os.path.exists(FONT) else ImageFont.load_default()

SETUP = r"""([cls])=>{
  const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=cls; startRun(); showHud(); closeModals();
  player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
  enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
  player.x=430; player.y=470; player.aim=0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.rollT=0; player.recoilT=0; player.skillCd=0;
  App.hitstop=0; App.shake=0; App.paused=true; App.time=2.0;
  const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn) { bn.classList.remove('show'); bn.textContent=''; }
}"""

CAST = r"""(args)=>{
  const [steps, zoom, cx, reels] = args; const T=__NR.test;
  enemies.splice(0);
  const mk=(dx,dy)=>{ const e=spawnEnemy('brute',{x:430+dx, y:470+dy}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; const hp=enemyHit(e); e.x += 430+dx-hp.x; e.y += 470+dy-hp.y; return e; };
  mk(96,-20); mk(140,24); mk(62,40);
  useSkill();
  if (reels && player.slotQ) player.slotQ.reels = reels;
  for (let s=0;s<steps;s++) updateRun(0.02);
  texts.length=0;
  App.zoom=zoom; App.cam.x=430+cx; App.cam.y=470-70; App.time=2.0; App.shake=0; App.hitstop=0; render();
  return {fx:[...new Set(fx.map(f=>f.type))], zones:zones.map(z=>({type:z.type, r:z.r, t:+z.t.toFixed(2)}))};
}"""

CASES = [
    ('ruin_avatar', '파괴의 화신', 'Q 「대지 붕괴 · 단죄의 일격」 — 거대 붉은 용암 균열(q_ruin_slam) · 바위 파편 · 광역 초고딜+강넉백', 5, None),
    ('gale_avatar', '질풍의 화신', 'Q 「무한 잔영 난무」 — 5방향 청록 잔영(q_gale) 초고속 왕복 횡단 5단 베기+출혈', 5, None),
    ('immortal_avatar', '불멸의 화신', 'Q 「피의 요새 · 불멸의 포효」 — 보호막+가시 충격파(thornring) 강넉백+잃은 HP 비례 폭발', 5, None),
    ('desire_avatar', '욕망의 화신', 'Q 「욕망의 태엽 슬롯」 — 고딕 흑철 태엽 슬롯 제단(fx_slot_altar) 낙하 → 0.5초 뒤 3릴 멈춤 폭발(트리플 왕관)', 27, ['crown', 'crown', 'crown']),
    ('mind_avatar', '깨달음의 화신', 'Q 「정화의 천벌」 — 순백·황금빛 정화 빛기둥+마법진(q_purify) · 1.5초 기절 · 공포·광기 -15% · 횃불 회복', 5, None),
]

def shot(pg, name): pg.screenshot(path=os.path.join(SHOTS, name)); print('  [shot]', name)

if __name__ == '__main__':
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx = b.new_context(viewport={'width': 1280, 'height': 720})
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
        pg.goto(qa.URL); pg.wait_for_timeout(2000)
        print('gfx v259:', pg.evaluate("()=>['fx_slot_altar','fx_slot_crown','fx_slot_chalice','fx_slot_skull'].map(k=>[k, !!GFX[k], GFX[k]?GFX[k].width:0, GFX[k]?GFX[k].h:0]).concat(['ruin_avatar','gale_avatar','immortal_avatar','desire_avatar','mind_avatar'].map(c=>[c, !!GFX[c], GFX[c]?GFX[c].height:0]))"))
        fulls = []
        for (cls, ko, lab, steps, reels) in CASES:
            pg.evaluate(SETUP, [cls]); pg.wait_for_timeout(80)
            info = pg.evaluate(CAST, [steps, 1.22, 56, reels]); pg.wait_for_timeout(50)
            shot(pg, '_qa_v259_%s_Q.png' % cls)
            fulls.append((cls, ko, os.path.join(SHOTS, '_qa_v259_%s_Q.png' % cls)))
            print('   ', cls, info)
            pg.evaluate(SETUP, [cls]); pg.wait_for_timeout(80)
            pg.evaluate(CAST, [steps, 2.2, 66, reels]); pg.wait_for_timeout(50)
            shot(pg, '_v259_%s_Q_closeup.png' % cls)
        # 몽타주 2×3 (1280x720 컷 5장 → 640x360 축소)
        W, H = 640, 360
        sheet = Image.new('RGB', (W * 2, (H + 34) * 3 + 10), (12, 9, 11)); dr = ImageDraw.Draw(sheet)
        dr.text((10, 8), 'v2.5.9 — 5대 극단 화신 Q 스킬 인게임 (39직업 · 39무기)', fill=(240, 220, 170), font=font(22))
        for i, (cls, ko, path) in enumerate(fulls):
            x = (i % 2) * W; y = 40 + (i // 2) * (H + 34)
            sheet.paste(Image.open(path).convert('RGB').resize((W, H), Image.LANCZOS), (x, y))
            dr.text((x + 8, y + H + 4), '%s  (%s)' % (ko, cls), fill=(255, 225, 170), font=font(20))
        outp = os.path.join(SHOTS, '_v259_avatars_5Q_montage.png'); sheet.save(outp); print('  [montage]', outp, sheet.size)
        print('ERRS', errs[:6])
        b.close()
    qa.srv.shutdown()
