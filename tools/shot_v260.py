#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6.0 검수 스크린샷 — 인게임 몹·중간보스·보스 걷기/공격 모션 컷 + 모션 스트립 몽타주 + 욕망의 화신 Q 재확인."""
import os, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, 'shots')
sys.path.insert(0, BASE)
import qa
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
def font(sz): return ImageFont.truetype(FONT, sz) if os.path.exists(FONT) else ImageFont.load_default()

SETUP = r"""()=>{
  const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals();
  player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
  enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
  player.x=480; player.y=470; player.aim=-Math.PI/2; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.rollT=0; player.skillCd=0;
  App.hitstop=0; App.shake=0; App.paused=true; App.time=2.0;
  const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn) { bn.classList.remove('show'); bn.textContent=''; }
}"""

SCENE = r"""(args)=>{
  const [list, zoom, cy, ox] = args; const T=__NR.test;
  enemies.splice(0); texts.length=0; fx.length=0;
  for (const it of list) {
    const [type, x, y, mode, k] = it;
    const e = spawnEnemy(type, {x:x, y:y}); e.hp = e.maxHp = 99999; e.atkCd = 999; e.spd = 0; e.atkAnim = 0; e.atkHold = 0;
    const key = enemySprKey(e), M = MOB_MOTION[key] || {wf:6, ah:0.3};
    if (mode === 'walk') { e.moving = true; e.walkT = (k == null ? 0 : k) / (M.wf || 6); }
    else if (mode === 'atk') { e.moving = false; e.atkDur = 0.4; e.atkAnim = 0.4 * (1 - (k == null ? 0.3 : k) / 5); }
    else if (mode === 'hold') { e.moving = false; e.atkDur = 0.4; e.atkAnim = 0; e.atkHoldDur = M.ah || 0.3; e.atkHold = (M.ah || 0.3) * (1 - (k == null ? 0.5 : k) / 3); }
    else { e.moving = false; e.atkAnim = 0; e.atkHold = 0; }
  }
  App.zoom = zoom; App.cam.x = 480 + (ox || 0); App.cam.y = 470 - (cy == null ? 30 : cy); App.time = 2.0; App.shake = 0; App.hitstop = 0;
  render();
  return list.map(([type]) => { const e=enemies.find(x=>x.type===type); const f=e?enemyMotionFrame(e):null; return type+':'+(f?f.sheet+':'+f.idx:'none'); });
}"""

DESIRE = r"""()=>{
  const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='desire_avatar'; startRun(); showHud(); closeModals();
  player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
  enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
  player.x=480; player.y=500; player.aim=-Math.PI/2; player.moving=false; player.skillCd=0; App.paused=true;
  for (const [dx, dy] of [[0,-132],[46,-150],[-50,-120]]) { const e=spawnEnemy('skeleton',{x:480+dx, y:500-28+dy}); e.hp=e.maxHp=99999; e.spd=0; e.atkCd=999; }
  const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn){ bn.classList.remove('show'); bn.style.display='none'; }
  useSkill(); for (let i=0;i<30;i++) updateRun(0.02);
  texts.length=0; App.zoom=1.0; App.cam.x=480; App.cam.y=470-20; App.shake=0; App.hitstop=0; App.time=2.0; render();
  const q=fx.filter(f=>f.type==='q_slot')[0]||{}; return {r:q.r, x:Math.round(q.x), y:Math.round(q.y), H:Math.round((q.r||82)*2.05*(GFX.fx_slot_altar.height/GFX.fx_slot_altar.width))};
}"""

def shot(pg, name): pg.screenshot(path=os.path.join(SHOTS, name)); print('  [shot]', name)

def strips_montage(keys, outp, cols=2):
    """패킹된 walk8/atk8 시트(4×2)를 키별 [걷기 8 | 공격 8] 스트립으로 이어 붙인 검수 몽타주."""
    cw, ch = 118, 96
    rows = []
    for k in keys:
        w = Image.open(os.path.join(BASE, 'art_src', 'v260', 'walk8_%s.webp' % k)).convert('RGBA')
        a = Image.open(os.path.join(BASE, 'art_src', 'v260', 'atk8_%s.webp' % k)).convert('RGBA')
        wf, wfh = w.width // 4, w.height // 2; af, afh = a.width // 4, a.height // 2
        row = Image.new('RGB', (cw * 16 + 8, ch + 20), (16, 13, 15)); d = ImageDraw.Draw(row)
        for i in range(8):
            r, c = i // 4, i % 4
            im = w.crop((c * wf, r * wfh, (c + 1) * wf, (r + 1) * wfh)).resize((int(cw * 0.5), int(ch * 0.62)), Image.LANCZOS)
            row.paste(im, (i * (cw // 2) + (cw // 4) - im.width // 2, 20 + (ch - im.height)), im)
            r2, c2 = i // 4, i % 4
            im2 = a.crop((c2 * af, r2 * afh, (c2 + 1) * af, (r2 + 1) * afh)).resize((int(cw * 0.5), int(ch * 0.62)), Image.LANCZOS)
            row.paste(im2, (cw * 8 + 8 + i * (cw // 2) + (cw // 4) - im2.width // 2, 20 + (ch - im2.height)), im2)
        d.text((6, 3), '%s   [walk 8프레임 | atk 8프레임]' % k, fill=(255, 225, 170), font=font(14))
        rows.append(row)
    W = max(r.width for r in rows); H = sum(r.height for r in rows) + 34
    sheet = Image.new('RGB', (W, H), (16, 13, 15)); d = ImageDraw.Draw(sheet)
    d.text((8, 8), 'v2.6.0 — 몹·중간보스·보스 8프레임 모션 시트 (패킹 결과 그대로: 걷기 8 · 공격 8)', fill=(240, 220, 170), font=font(18))
    y = 32
    for r in rows:
        sheet.paste(r, (0, y)); y += r.height
    sheet.save(outp); print('  [montage]', outp, sheet.size)

if __name__ == '__main__':
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
        ctx = b.new_context(viewport={'width': 1280, 'height': 720})
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        pg.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
        pg.goto(qa.URL); pg.wait_for_timeout(2200)
        print('gfx:', pg.evaluate("()=>({n:__NR.gfxCount, ver:GAME.ver, mm:Object.keys(MOB_MOTION).length, w:Object.keys(GFX).filter(k=>k.indexOf('walk8_')===0).length})"))

        # 1) 일반 몹 — 걷기 + 공격(선딜·타격·회수)
        pg.evaluate(SETUP); pg.wait_for_timeout(60)
        info = pg.evaluate(SCENE, [[['skeleton', 400, 420, 'walk', 2], ['ghoul', 470, 392, 'walk', 5], ['cultist', 545, 405, 'walk', 1], ['abyss_diver', 395, 470, 'atk', 2], ['iron_penitent', 560, 470, 'hold', 1], ['zealot', 480, 445, 'atk', 4]], 1.75, 52, 0])
        print('   mobs:', info)
        shot(pg, '_qa_v260_mobs_ingame.png')

        # 2) 중간보스 3종
        pg.evaluate(SETUP); pg.wait_for_timeout(60)
        info = pg.evaluate(SCENE, [[['mb_iron_maiden', 390, 440, 'walk', 1], ['mb_plague_pus', 560, 425, 'atk', 3], ['mb_eye_herald', 480, 370, 'hold', 1]], 1.42, 60, 0])
        print('   mb:', info)
        shot(pg, '_qa_v260_miniboss_ingame.png')

        # 3) 보스 — 걷기 + 묵직한 공격
        pg.evaluate(SETUP); pg.wait_for_timeout(60)
        info = pg.evaluate(SCENE, [[['boss_chain', 395, 440, 'hold', 1], ['boss_eye', 565, 430, 'atk', 3], ['boss_seraph', 300, 400, 'walk', 2], ['boss_unmaker', 660, 400, 'walk', 4]], 1.06, 55, 0])
        print('   boss:', info)
        shot(pg, '_qa_v260_boss_ingame.png')

        # 4) 욕망의 화신 Q — 새 dist 132 · 제단 r 82(높이 279) 로 화면에 지붕까지 다 들어오는지
        pg.evaluate(SETUP); pg.wait_for_timeout(60)
        dinfo = pg.evaluate(DESIRE); print('   desire:', dinfo)
        shot(pg, '_qa_v260_desire_Q.png')

        # 5) 모션 시트 스트립 몽타주 (패킹 결과)
        if '--strips' in sys.argv:
            strips_montage(['skeleton', 'ghoul', 'cultist', 'abyss_diver', 'iron_maiden', 'mb_iron_maiden', 'mb_plague_pus', 'mb_eye_herald', 'boss_chain', 'boss_eye', 'boss_seraph', 'boss_unmaker'], os.path.join(SHOTS, '_v260_motion_strips.png'))

        # 6) 인게임 컷 몽타주 (2×2)
        W, H = 640, 360
        sheet = Image.new('RGB', (W * 2, (H + 30) * 2 + 6), (12, 9, 11)); dr = ImageDraw.Draw(sheet)
        dr.text((10, 6), 'v2.6.0 — 전 층 몹·중간보스·보스 8프레임 모션 인게임 컷 (걷기/공격 선딜→타격→회수)', fill=(240, 220, 170), font=font(18))
        for i, (lab, path) in enumerate([('일반 몹 6종 (걷기·공격)', '_qa_v260_mobs_ingame.png'), ('중간보스 3종', '_qa_v260_miniboss_ingame.png'),
                                        ('보스 4종 (사슬 집행자 타격 등)', '_qa_v260_boss_ingame.png'), ('욕망의 화신 Q — dist 132 · 제단 r 82', '_qa_v260_desire_Q.png')]):
            x = (i % 2) * W; y = 34 + (i // 2) * (H + 30)
            sheet.paste(Image.open(os.path.join(SHOTS, path)).convert('RGB').resize((W, H), Image.LANCZOS), (x, y))
            dr.text((x + 8, y + H + 3), lab, fill=(255, 225, 170), font=font(16))
        outp = os.path.join(SHOTS, '_v260_ingame_motion_montage.png'); sheet.save(outp); print('  [montage]', outp, sheet.size)

        print('ERRS', errs[:6])
        b.close()
    qa.srv.shutdown()
