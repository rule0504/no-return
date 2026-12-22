#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.4 검수 스크린샷 — 저주 재단사(cursed_tailor) 대기·평타(중앙선 X자 섬광)·Q(4연속 가위질 + 붉은 실 + 마지막 X자 일섬) + 고딕 대가위 파츠 클로즈업 + 몽타주."""
import os, sys, io
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, 'shots')
sys.path.insert(0, BASE)
import qa
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
def font(sz): return ImageFont.truetype(FONT, sz) if os.path.exists(FONT) else ImageFont.load_default()

SETUP = r"""([aim, cls])=>{
  const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=cls||'cursed_tailor'; startRun(); showHud(); closeModals();
  player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
  enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
  player.x=480; player.y=470; player.aim=aim||0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.rollT=0; player.recoilT=0; player.skillCd=0; player.shearsQ=null; player.swingDir=1;
  App.hitstop=0; App.shake=0; App.paused=true; App.zoom=2.4; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.time=2.0;
  const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show');
}"""

def clip_shot(pg, name, w=440, h=420):
    vp = pg.viewport_size
    pg.screenshot(path=os.path.join(SHOTS, name), clip={'x': vp['width'] / 2 - w // 2, 'y': vp['height'] / 2 - h // 2, 'width': w, 'height': h})
    print('  [shot]', name)

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
    ctx = b.new_context(viewport={'width': 1280, 'height': 720})
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
    pg.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    pg.goto(qa.URL); pg.wait_for_timeout(1800)

    # 1) 대기(무기 파지 클로즈업)
    pg.evaluate(SETUP, [0, 'cursed_tailor']); pg.wait_for_timeout(120)
    pg.evaluate("()=>{ App.zoom=3.2; App.cam.x=480; App.cam.y=470-40; App.camT.x=480; App.camT.y=470-40; render(); }"); pg.wait_for_timeout(80)
    clip_shot(pg, '_qa_v254_cursed_tailor_idle_hand.png', 360, 330)

    # 2) 평타 — 중앙선(스위트스팟) 적중: X자 가위질 궤적 + 진홍 X자 섬광
    pg.evaluate(SETUP, [0, 'cursed_tailor'])
    pg.evaluate(r"""()=>{ const e=spawnEnemy('brute',{x:560, y:470}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0;
      const hp=enemyHit(e), pc={x:player.x+4, y:player.y-28}; e.x += pc.x+76-hp.x; e.y += pc.y-hp.y; e.dmg=1;
      const orig=Math.random; Math.random=()=>0.99; doAttack(); Math.random=orig;
      if (player.atkAnim) player.atkAnim.t = player.atkAnim.dur*0.40;
      for (let i=0;i<3;i++) updateFx(0.02);
      App.cam.x=505; App.cam.y=470-44; render(); }""")
    pg.wait_for_timeout(90)
    clip_shot(pg, '_qa_v254_cursed_tailor_attack.png', 560, 420)

    # 3a) Q 「싹둑 난도질」 중반(3타째, 0.22초) — 청빙·진홍 초승달 가위질 + 붉은 실 꿰매기
    pg.evaluate(SETUP, [0, 'cursed_tailor'])
    pg.evaluate(r"""()=>{ const pc={x:player.x+4, y:player.y-28};
      const mk=(ang,dist)=>{ const e=spawnEnemy('brute',{x:460,y:460}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; const hp=enemyHit(e); e.x += pc.x+Math.cos(ang)*dist-hp.x; e.y += pc.y+Math.sin(ang)*dist-hp.y; return e; };
      enemies.splice(0);
      const es=[mk(-0.34, 70), mk(0.32, 66)]; const P=es.map(e=>[e.x,e.y]);
      const orig=Math.random; Math.random=()=>0.99;
      useSkill();
      for (let s=0;s<11;s++) { es.forEach((e,i)=>{ e.x=P[i][0]; e.y=P[i][1]; e.kbx=0; e.kby=0; e.spd=0; e.atkCd=999; }); updateRun(0.02); }
      Math.random=orig;
      es.forEach((e,i)=>{ e.x=P[i][0]; e.y=P[i][1]; });
      updateFx(0.02);
      texts.length=0; App.cam.x=505; App.cam.y=470-44; render(); }""")
    pg.wait_for_timeout(90)
    clip_shot(pg, '_qa_v254_cursed_tailor_Q_thread.png', 560, 420)

    # 3b) Q 「싹둑 난도질」 마지막 4타 — 거대 백금-진홍 X자 일섬 폭발 (허공 연출 컷: 피격 대상 없는 빈 부채꼴)
    pg.evaluate(SETUP, [0, 'cursed_tailor'])
    pg.evaluate(r"""()=>{ enemies.splice(0); const orig=Math.random; Math.random=()=>0.99;
      useSkill();
      for (let s=0;s<15;s++) { updateRun(0.02); }
      Math.random=orig;
      for (let i=0;i<7;i++) updateFx(0.02);
      texts.length=0; App.cam.x=505; App.cam.y=470-44; render(); }""")
    pg.wait_for_timeout(90)
    clip_shot(pg, '_qa_v254_cursed_tailor_Q_burst.png', 560, 420)

    # 3a-2) Q 2타째(0.12초) — 진홍(shears_blood) 초승달 가위질 + 붉은 실 꿰매기
    pg.evaluate(SETUP, [0, 'cursed_tailor'])
    pg.evaluate(r"""()=>{ const pc={x:player.x+4, y:player.y-28};
      const mk=(ang,dist)=>{ const e=spawnEnemy('brute',{x:460,y:460}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; const hp=enemyHit(e); e.x += pc.x+Math.cos(ang)*dist-hp.x; e.y += pc.y+Math.sin(ang)*dist-hp.y; return e; };
      enemies.splice(0);
      const es=[mk(-0.34, 70), mk(0.32, 66)]; const P=es.map(e=>[e.x,e.y]);
      const orig=Math.random; Math.random=()=>0.99;
      useSkill();
      for (let s=0;s<6;s++) { es.forEach((e,i)=>{ e.x=P[i][0]; e.y=P[i][1]; e.kbx=0; e.kby=0; e.spd=0; e.atkCd=999; }); updateRun(0.02); }
      Math.random=orig;
      es.forEach((e,i)=>{ e.x=P[i][0]; e.y=P[i][1]; });
      for (let i=0;i<3;i++) updateFx(0.02);
      texts.length=0; App.cam.x=505; App.cam.y=470-44; render(); }""")
    pg.wait_for_timeout(90)
    clip_shot(pg, '_qa_v254_cursed_tailor_Q_red.png', 560, 420)

    # 4) 로비 1200×800 (23직업 · 저주 재단사 선택 상태)
    pg2 = ctx.new_page(); pg2.goto(qa.URL); pg2.wait_for_timeout(1500)
    pg2.evaluate("()=>{ window.__NR.test.clearSave(); window.__NR.test.unlockAll(); renderLobby(); const t=document.querySelector('.classTile[data-cls=\"cursed_tailor\"]'); t.scrollIntoView({block:'nearest'}); t.click(); }")
    pg2.wait_for_timeout(400)
    pg2.screenshot(path=os.path.join(SHOTS, '_qa_v254_lobby_1200x800_selected.png'))
    print('  [shot] _qa_v254_lobby_1200x800_selected.png')
    pg2.close()
    print('errs', errs[:5])
    ctx.close(); b.close()
qa.srv.shutdown()

# 5) 몽타주 — 시트 + 영웅 + 인게임 컷(평타 중앙선 · Q 청빙 · Q 진홍 · Q 마지막 X자 일섬) + 무기 아트
def load(p, h=None):
    im = Image.open(p).convert('RGBA')
    if h: im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    return im
def wrap(d, x, y, text, maxw, fill, fnt, lh=18):
    line = ''; yy = y
    for wd in text.split(' '):
        cand = (line + ' ' + wd).strip()
        if d.textlength(cand, font=fnt) > maxw and line:
            d.text((x, yy), line, fill=fill, font=fnt); yy += lh; line = wd
        else:
            line = cand
    if line: d.text((x, yy), line, fill=fill, font=fnt); yy += lh
    return yy
PAD = 14; CW = 560; CH = 420; W = PAD * 2 + CW * 2 + 20
a = load(os.path.join(SHOTS, '_qa_v254_cursed_tailor_attack.png'))
q = load(os.path.join(SHOTS, '_qa_v254_cursed_tailor_Q_burst.png'))
qb = load(os.path.join(SHOTS, '_qa_v254_cursed_tailor_Q_thread.png'))
qr = load(os.path.join(SHOTS, '_qa_v254_cursed_tailor_Q_red.png'))
sheet = load(os.path.join(BASE, 'art_src', 'v24', 'sheet24_cursed_tailor.webp'))
hero = load(os.path.join(BASE, 'art_src', 'cursed_tailor.webp'))
hw = load(os.path.join(BASE, 'art_src', 'v232', 'hw_giant_shears.webp'))
w = load(os.path.join(BASE, 'art_src', 'v231', 'w_giant_shears.webp'))
def onbg(im, bg=(24, 18, 22)):
    c = Image.new('RGB', im.size, bg); c.paste(im, (0, 0), im); return c
F14 = font(14); F15 = font(15)
row_h = 400
sheet_r = sheet.resize((int(sheet.width * row_h * 0.86 / sheet.height), int(row_h * 0.86)), Image.LANCZOS)
hero_r = hero.resize((int(hero.width * row_h / hero.height), row_h), Image.LANCZOS)
weapon_h = 200
w_r = w.resize((int(w.width * weapon_h / w.height), weapon_h), Image.LANCZOS)
hw_r = hw.resize((int(hw.width * weapon_h / hw.height), weapon_h), Image.LANCZOS)
row1_h = 44 + row_h + 46
row23_h = CH + 46
M = Image.new('RGB', (W, row1_h + row23_h * 2 + weapon_h + 90), (16, 12, 14))
d = ImageDraw.Draw(M)
d.text((PAD, 8), '《돌이킬 수 없는 길》 v2.5.4 — 저주 재단사(cursed_tailor) · 고딕 대가위(giant_shears)', fill=(255, 220, 170), font=font(22))
y = 44
M.paste(onbg(hero_r), (PAD, y)); M.paste(onbg(sheet_r), (PAD + CW + 20, y))
wrap(d, PAD, y + row_h + 4, 'hero_cursed_tailor — 창백한 맨얼굴·붉은 실 흉터·재단사 코트·실타래 3개·노란 줄자', CW, (230, 210, 190), F14)
wrap(d, PAD + CW + 20, y + row_h + 4, 'sheet24_cursed_tailor — 걷기 12 + 공격 12 (6×4)', CW, (230, 210, 190), F14)
clips = [
    (a,  '평타 — X자 가위질 궤적 + 중앙선(±20°) 진홍 X자 섬광 · 피해 +35% ("중앙선!" 33 vs 일반 25)'),
    (qb, 'Q 3타 — 청빙(shears_ice) 초승달 가위질 + 붉은 실 꿰매기(thread) + 피해 수치'),
    (qr, 'Q 2타 — 진홍(shears_blood) 초승달 가위질 + 붉은 실 꿰매 둔화 2.5초(꿰매짐 표시)'),
    (q,  'Q 마지막 4타 — 거대 백금-진홍 X자 일섬(shears·katana) + 폭발(r118) + 충격파'),
]
for i, (im, lab) in enumerate(clips):
    cx = PAD + (i % 2) * (CW + 20); cy = row1_h + (i // 2) * row23_h
    M.paste(onbg(im.convert('RGBA')), (cx, cy))
    wrap(d, cx, cy + CH + 4, lab, CW, (230, 210, 190), F14)
yw = row1_h + row23_h * 2 + 8
M.paste(onbg(w_r), (PAD + 30, yw)); wrap(d, PAD + 30, yw + weapon_h + 6, 'w_giant_shears — 320×147 · WEAPON_SPRITE len 62 (32종 중복 0)', CW, (230, 210, 190), F14)
M.paste(onbg(hw_r), (PAD + CW + 20, yw)); wrap(d, PAD + CW + 20, yw + weapon_h + 6, 'hw_giant_shears — 320×129 · 손+무기 일체형 · s 0.8611 · grip [84,77] · len 62', CW, (230, 210, 190), F14)
M.save(os.path.join(SHOTS, '_qa_v254_cursed_tailor_montage.png'))
print('  [shot] _qa_v254_cursed_tailor_montage.png', M.size)
