#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.7 검수 스크린샷 — 신규 5직업 Q 스킬 인게임 컷 + 히어로/시트 리뷰 몽타주."""
import os, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(BASE, 'shots')
sys.path.insert(0, BASE)
import qa
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf'
def font(sz): return ImageFont.truetype(FONT, sz) if os.path.exists(FONT) else ImageFont.load_default()

SETUP = r"""([aim, cls])=>{
  const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass=cls; startRun(); showHud(); closeModals();
  player.god=true; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
  enemies.splice(0); pickups.length=0; objects.length=0; fx.length=0; projectiles.length=0; zones.length=0; texts.length=0; parts.length=0; T.clearTraps(); T.setTorch(100);
  player.x=480; player.y=470; player.aim=aim||0; player.moving=false; player.gait={moving:false,phase:0,bob:0,sway:0}; player.atkCd=0; player.atkAnim=null; player.reloadT=0; player.rollT=0; player.recoilT=0; player.skillCd=0; player.swingDir=1;
  player.buffs.gunnerGuard=0; player.gunnerQ=null; player.arbalistQ=null; player.freischutzQ=null;
  App.hitstop=0; App.shake=0; App.paused=true; App.zoom=2.4; App.cam.x=480; App.cam.y=470-44; App.camT.x=480; App.camT.y=470-44; App.time=2.0;
  const t=document.getElementById('toast'); if(t) t.innerHTML=''; const bn=document.getElementById('banner'); if(bn) bn.classList.remove('show');
}"""

MK = r"""()=>{ const pc={x:player.x+4, y:player.y-28};
  const mk=(dx,dy)=>{ const e=spawnEnemy('brute',{x:480+dx, y:470+dy}); e.hp=e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; const hp=enemyHit(e); e.x += 480+dx-hp.x; e.y += 470+dy-hp.y; return e; }; return mk; }"""

CASES = [
    ('sulfur_pyro', '유황 방화광', 'Q 「유황 용광로 폭발」 — 360° 유황 화염 고리 + 3초 유황 불장판(0.4초 틱·화상·둔화)', 0.99, 3, 'Q'),
    ('forbidden_scribe', '금서 서기관', 'Q 「금서 해방 · 심연 촉수」 — 피·보라 금서 환영 + 심연 촉수 여러 갈래 강타·출혈·1.8초 속박', 0.99, 3, 'Q'),
    ('citadel_arbalist', '성채 석궁병', 'Q 「공성 철창포」 — 공성 철창 직선 관통 + 착탄 충격파 파편 광역 폭발', 0.99, 13, 'Q'),
    ('freischutz', '마탄의 사수', 'Q 「일곱 번째 마탄」 — 최대 7번 자동 도탄 연쇄 추적 관통 → 7번째 악마 불꽃 광역 폭발', 0.99, 3, 'Q'),
    ('heavy_gunner', '중갑 탄약수', 'Q 「과열 탄막 폭풍」 — 3초 황동 탄환·붉은 예광탄 난사(탄피·화상) · 시전 중 피해 35% 감소', 0.5, 16, 'Q'),
]

def clip_shot(pg, name, w=580, h=440, x=None, y=None):
    vp = pg.viewport_size
    if x is None: x = vp['width'] / 2 - w // 2
    if y is None: y = vp['height'] / 2 - h // 2
    pg.screenshot(path=os.path.join(SHOTS, name), clip={'x': x, 'y': y, 'width': w, 'height': h})
    print('  [shot]', name)

with sync_playwright() as p:
    b = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
    ctx = b.new_context(viewport={'width': 1280, 'height': 720})
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
    pg.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    pg.goto(qa.URL); pg.wait_for_timeout(1800)

    for (cls, ko, lab, rnd, steps, _) in CASES:
        pg.evaluate(SETUP, [0, cls]); pg.wait_for_timeout(100)
        js = r"""(args)=>{
          const [cls, rnd, steps]=args; const mk=(""" + MK + r""")();
          const es = [mk(150,-28), mk(100,30), mk(-120,-20)].filter(e=>e);
          const orig=Math.random; Math.random=()=>rnd;
          if (cls==='heavy_gunner') { es.forEach(e=>{e.r=26;}); }
          if (cls==='citadel_arbalist') { player.x=150; player.aim=Math.PI; player.swingDir=-1; App.zoom=1.2; es.forEach((e,i)=>{ e.x=[110,60,170][i]; e.y=470-28; }); }
          useSkill();
          for (let s=0;s<steps;s++) updateRun(0.02);
          Math.random=orig;
          if (cls==='freischutz') { for(let s=0;s<1;s++) updateRun(0.02); }
          if (cls!=='citadel_arbalist') es.forEach(e=>{ e.x=Math.max(e.x, 420); });
          texts.length=0; if (cls!=='citadel_arbalist') { App.cam.x=505; App.cam.y=470-44; } App.cam.y=470-44; render();
          return {fx:[...new Set(fx.map(f=>f.type))], proj:projectiles.length, zones:zones.length, gun:!!player.gunnerQ};
        }"""
        info = pg.evaluate(js, [cls, rnd, steps])
        pg.wait_for_timeout(60)
        if cls == 'citadel_arbalist':
            clip_shot(pg, '_qa_v257_%s_Q.png' % cls, 940, 714, 0, 3)
        else:
            clip_shot(pg, '_qa_v257_%s_Q.png' % cls)
        print('   ', cls, info)

    # hero + sheet 리뷰
    pg2 = ctx.new_page(); pg2.goto(qa.URL); pg2.wait_for_timeout(1500)
    pg2.evaluate("()=>{ const T=__NR.test; T.clearSave(); T.unlockAll(); renderLobby(); }")
    pg2.wait_for_timeout(250)
    for (cls, ko, lab, rnd, steps, _) in CASES:
        pg2.evaluate("(cls)=>{ const t=document.querySelector('.classTile[data-cls=\"'+cls+'\"]'); t.scrollIntoView({block:'nearest'}); t.click(); }", cls)
        pg2.wait_for_timeout(220)
        hero_el = pg2.locator('#heroCv')
        hero_el.screenshot(path=os.path.join(SHOTS, '_v257_hero_%s.png' % cls))
    pg2.close(); ctx.close(); b.close()
qa.srv.shutdown()
print('errs', errs[:5])

# ---- 몽타주 1: 히어로 + 시트 ----
def load(p, h=None):
    im = Image.open(p).convert('RGBA')
    if h: im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    return im
def onbg(im, bg=(24, 18, 22)):
    c = Image.new('RGB', im.size, bg); c.paste(im, (0, 0), im); return c
PAD = 14; CW = 580; CH = 440
F14 = font(14); F22 = font(22); F17 = font(17)
W = PAD * 2 + CW * 2 + 20
row_h = 300
M = Image.new('RGB', (W, 50 + len(CASES) * (row_h + 34)), (16, 12, 14))
d = ImageDraw.Draw(M)
d.text((PAD, 10), '《돌이킬 수 없는 길》 v2.5.7 — 2차 신규 5직업(29→34직업 · 34무기 1:1 완성)', fill=(255, 220, 170), font=F22)
y = 50
for (cls, ko, lab, rnd, steps, _) in CASES:
    hero = load(os.path.join(SHOTS, '_v257_hero_%s.png' % cls), row_h)
    sheet = load(os.path.join(BASE, 'art_src', 'v24', 'sheet24_%s.webp' % cls), int(row_h * 0.86))
    M.paste(hero, (PAD, y)); M.paste(onbg(sheet), (PAD + CW, y))
    d.text((PAD, y + row_h + 4), '%s(%s) — hero(로비) · sheet24(걷기 12 + 공격 12, 6×4)' % (ko, cls), fill=(230, 210, 190), font=F14)
    y += row_h + 34
M.save(os.path.join(SHOTS, '_v257_heroes_review.png'))
print('  [shot] _v257_heroes_review.png', M.size)

# ---- 몽타주 2: 인게임 Q 5직업 ----
row23_h = CH + 44
M2 = Image.new('RGB', (W, 50 + row23_h * 3), (16, 12, 14))
d2 = ImageDraw.Draw(M2)
d2.text((PAD, 10), '《돌이킬 수 없는 길》 v2.5.7 — 신규 5직업 Q 스킬 인게임 컷', fill=(255, 220, 170), font=F22)
for i, (cls, ko, lab, rnd, steps, _) in enumerate(CASES):
    im = load(os.path.join(SHOTS, '_qa_v257_%s_Q.png' % cls)).resize((CW, CH), Image.LANCZOS)
    cx = PAD + (i % 2) * (CW + 20); cy = 50 + (i // 2) * row23_h
    M2.paste(im.convert('RGB'), (cx, cy))
    d2.text((cx, cy + CH + 6), '%s — %s' % (ko, lab), fill=(230, 210, 190), font=F14)
M2.save(os.path.join(SHOTS, '_v257_ingame_5classes.png'))
print('  [shot] _v257_ingame_5classes.png', M2.size)
