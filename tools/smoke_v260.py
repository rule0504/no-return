# -*- coding: utf-8 -*-
"""v2.6.0 스모크 — 인게임 몹 모션 프레임 전환 실측."""
import os, sys
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
import qa
from playwright.sync_api import sync_playwright

JS = r"""()=>{
  const out={};
  const T=__NR.test;
  T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
  run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
  enemies.splice(0); fx.length=0; texts.length=0; projectiles.length=0; App.paused=true;
  player.x=480; player.y=470; player.aim=0; player.moving=false;
  // 걷기: 멀리서 접근하는 skeleton
  const e = spawnEnemy('skeleton', {x:120, y:470}); e.hp=e.maxHp=99999; e.atkCd=999; e.spd=60; e.atkAnim=0;
  const seq=[];
  for (let i=0;i<120;i++){ __NR.updateRun(0.02); const f=enemyMotionFrame(e); seq.push(f.sheet+':'+f.idx+':'+(e.moving?1:0)); }
  out.walkSeq = Array.from(new Set(seq));
  out.walkFrames = Array.from(new Set(seq.filter(s=>s.startsWith('walk')).map(s=>+s.split(':')[1]))).sort((a,b)=>a-b);
  out.moving = e.moving; out.walkT = +(e.walkT||0).toFixed(2); out.atkDur = e.atkDur;
  // 공격: 바로 옆으로 옮겨 atkCd=0 → 공격 시작
  e.x = 480 - (e.r + player.r + 4); e.y = 470; e.atkCd = 0; e.spd = 0;
  const aseq=[]; let hit=null;
  for (let i=0;i<80;i++){ __NR.updateRun(0.02); const f=enemyMotionFrame(e); aseq.push(f.sheet+':'+f.idx); if (e.atkHold>0 && hit===null) hit=i; }
  out.atkSeq = aseq.filter((v,i,a)=> i===0 || a[i-1]!==v);
  out.atkIdx = Array.from(new Set(aseq.filter(s=>s.startsWith('atk')).map(s=>+s.split(':')[1]))).sort((a,b)=>a-b);
  out.atkDurFinal = e.atkDur; out.holdDur = e.atkHoldDur; out.holdLeft = e.atkHold;
  // 보스: boss_chain
  enemies.splice(0);
  const b = spawnEnemy('boss_chain', {x:480, y:300}); b.hp=b.maxHp=99999; b.patternT=0.05; b.atkCd=999; b.spd=0;
  const bseq=[]; for (let i=0;i<200;i++){ __NR.updateRun(0.02); const f=enemyMotionFrame(b); bseq.push(f.sheet+':'+f.idx); }
  out.bossSeq = bseq.filter((v,i,a)=> i===0 || a[i-1]!==v);
  out.gfx={n:__NR.gfxCount, w:!!GFX['walk8_skeleton'], a:!!GFX['atk8_skeleton'], mm:Object.keys(MOB_MOTION).length, ver:GAME.ver};
  return out;
}"""

if __name__ == '__main__':
    import json
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 1280, 'height': 720})
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(qa.URL); pg.wait_for_timeout(2500)
        print('gfxReady', pg.evaluate('window.__NR.gfxReady'), pg.evaluate('window.__NR.gfxCount'))
        res = pg.evaluate(JS)
        print(json.dumps(res, ensure_ascii=False)[:3000])
        print('ERRS', errs[:5])
        b.close()
    qa.srv.shutdown()
