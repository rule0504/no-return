# -*- coding: utf-8 -*-
"""v2.5.4 스모크 — 빌드 로드/카탈로그/고딕 대가위 중앙선/저주 재단사 Q/AA1 파츠 지표를 빠르게 확인."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import qa
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--force-color-profile=srgb'])
    pg, errs = None, []
    ctx = browser.new_context(viewport={'width': 1280, 'height': 720})
    pg = ctx.new_page(); pg.on('console', lambda m: errs.append('console::' + m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errs.append('pageerror::' + str(e)))
    pg.goto(qa.URL); pg.wait_for_timeout(1200)
    print('ERRORS:', errs[:6])
    res = pg.evaluate(r"""()=>{
      const T=__NR.test, out={};
      out.ver=GAME.ver; out.nCls=CLASSES.length; out.nW=WT_IDS.length; out.cls=CLASS_MAP.cursed_tailor;
      out.wt=WTYPES.giant_shears; out.fx=WEAPON_FX.giant_shears; out.pose=WEAPON_POSE.giant_shears; out.spr=WEAPON_SPRITE.giant_shears; out.hws=HAND_WEAPON_SPRITE.giant_shears;
      out.anch=HAND_ANCHOR.cursed_tailor; out.fam=HAND_ANCHOR_FAM.cursed_tailor;
      /* AA1 metrics for giant_shears */
      const sp=HAND_WEAPON_SPRITE.giant_shears, w0=WEAPON_SPRITE.giant_shears;
      const himg=GFX[sp.key], wimg=GFX[w0.key];
      const cv=document.createElement('canvas'), c=cv.getContext('2d'); const W1=sp.w, H1=sp.h;
      cv.width=W1; cv.height=H1; c.clearRect(0,0,W1,H1); c.drawImage(himg,0,0); const hA=c.getImageData(0,0,W1,H1).data;
      c.clearRect(0,0,W1,H1); c.drawImage(wimg, sp.off[0], sp.off[1], w0.w*(sp.align!=null?sp.align:sp.s), w0.h*(sp.align!=null?sp.align:sp.s)); const wA=c.getImageData(0,0,W1,H1).data;
      const dil=new Uint8Array(W1*H1);
      for (let y=0;y<H1;y++) for (let x=0;x<W1;x++) if (wA[(y*W1+x)*4+3]>110) for (let dy=-1;dy<=1;dy++) for (let dx=-1;dx<=1;dx++){ const yy=y+dy, xx=x+dx; if (yy>=0&&yy<H1&&xx>=0&&xx<W1) dil[yy*W1+xx]=1; }
      const gx=sp.grip[0], gy=sp.grip[1];
      let extra=0, belowMax=-999, hx=0, hy=0, hn=0, pivot=0, extraAll=0;
      for (let y=0;y<H1;y++) for (let x=0;x<W1;x++) { const i=y*W1+x; if (hA[i*4+3]>110 && !dil[i]) { extraAll++; const d=Math.hypot(x-gx,y-gy); if (d<=48) { extra++; belowMax=Math.max(belowMax, y-gy); } if (d<=34) { hx+=x; hy+=y; hn++; } } }
      for (let y=Math.max(0,gy-4);y<=Math.min(H1-1,gy+4);y++) for (let x=Math.max(0,gx-4);x<=Math.min(W1-1,gx+4);x++) if (hA[(y*W1+x)*4+3]>110) pivot++;
      out.aa1={extra, extraAll, belowMax, pivot, palmOff: hn? +(Math.hypot(hx/hn-gx, hy/hn-gy)).toFixed(1):99};
      /* Z2a/Z2c grip pixel alpha */
      const wc=document.createElement('canvas'); wc.width=w0.w; wc.height=w0.h; const w2=wc.getContext('2d'); w2.drawImage(wimg,0,0); const wa=w2.getImageData(0,0,w0.w,w0.h).data;
      let cnt=0; for(let y=w0.grip[1]-5;y<=w0.grip[1]+5;y++) for(let x=w0.grip[0]-5;x<=w0.grip[0]+5;x++) if(wa[(y*w0.w+x)*4+3]>110) cnt++;
      out.gripWAlpha=cnt;
      return out; }""")
    print(json.dumps({k: res[k] for k in ['ver', 'nCls', 'nW', 'aa1', 'gripWAlpha']}, ensure_ascii=False))
    print('cls:', res['cls']['ko'], res['cls']['weapon'], res['cls']['skill']['name'], res['cls']['base'])
    print('wt:', res['wt'])
    print('spr:', res['spr'], 'hws:', res['hws'])

    # gameplay numbers: sweet spot vs normal, crit sweet
    g = pg.evaluate(r"""()=>{
      const T=__NR.test, out={};
      T.clearSave(); T.unlockAll(); App.curClass='cursed_tailor'; startRun(); player.god=true; player.x=480; player.y=430; run.coins=100; run.floor=1; run.depth=1; run.room.type='battle'; run.room.cleared=true; run.doors=null;
      __NR.closeModals(); player.aim=0; player.atkCd=0; player.atkAnim=null; player.swingDir=1;
      const pc={x:player.x+4, y:player.y-28};
      const mk=(ang,dist)=>{ enemies.splice(0); const e=spawnEnemy('brute',{x:pc.x+Math.cos(ang)*dist, y:pc.y+Math.sin(ang)*dist}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0; return e; };
      const orig=Math.random;
      /* non-crit normal (angle 0.6 rad > 0.34) */
      Math.random=()=>0.99; let e=mk(0.60, 80); player.atkCd=0; doAttack(); out.normal=Math.round(1e9-e.hp);
      /* non-crit sweet (angle 0.20 <= 0.34) */
      Math.random=()=>0.99; e=mk(0.20, 80); player.atkCd=0; doAttack(); out.sweet=Math.round(1e9-e.hp);
      /* crit normal */
      Math.random=()=>0.0; e=mk(0.60, 80); player.atkCd=0; doAttack(); out.critNormal=Math.round(1e9-e.hp);
      /* crit sweet */
      Math.random=()=>0.0; e=mk(0.20, 80); player.atkCd=0; doAttack(); out.critSweet=Math.round(1e9-e.hp);
      /* boundary: 0.33 sweet, 0.36 not */
      Math.random=()=>0.99; e=mk(0.33, 80); player.atkCd=0; doAttack(); out.b33=Math.round(1e9-e.hp);
      Math.random=()=>0.99; e=mk(0.36, 80); player.atkCd=0; doAttack(); out.b36=Math.round(1e9-e.hp);
      Math.random=orig;
      out.slashFxs=fx.filter(f=>f.type==='slash').slice(0,4).map(f=>[f.style, Math.round(f.arc*100)/100, f.dir, f.wtype]);
      out.bleed=+(e.bleedT||0).toFixed(2);
      /* Q skill: 4 hits + slow + sweet */
      enemies.splice(0); fx.length=0; player.x=480; player.y=430; player.aim=0; player.skillCd=0; player.shearsQ=null;
      const q1=mk(0.0, 90), q2=mk(0.55, 90), qfar=mk(0.0, 160);
      const hp0=[q1.hp,q2.hp,qfar.hp]; const hits=[[],[],[]];
      let prev=[q1.hp,q2.hp,qfar.hp];
      const snap=()=>{ [q1,q2,qfar].forEach((e,i)=>{ if(e.hp<prev[i]) { hits[i].push(Math.round(prev[i]-e.hp)); prev[i]=e.hp; } }); };
      Math.random=()=>0.99;
      useSkill(); snap();
      out.qAfterCast={queued:!!player.shearsQ, left:player.shearsQ?player.shearsQ.left:-1, fxs:fx.map(f=>f.type)};
      let t=0; for(let i=0;i<25;i++){ [q1,q2,qfar].forEach(e=>{e.spd=0;e.atkCd=999;}); updateRun(0.02); t+=0.02; snap(); }
      Math.random=orig;
      out.qHits={q1:hits[0], q2:hits[1], qfar:hits[2], slow1:+(q1.slow||0).toFixed(2), slow2:+(q2.slow||0).toFixed(2), slowFar:+(qfar.slow||0).toFixed(2), queuedAfter:!!player.shearsQ, t:+t.toFixed(2)};
      out.qFx=fx.map(f=>f.type).filter((v,i,a)=>a.indexOf(v)===i);
      out.qSlashes=fx.filter(f=>f.type==='slash').map(f=>[f.style, f.col, Math.round(f.arc*100)/100]);
      out.qThread=(fx.find(f=>f.type==='thread')||{}).strands ? fx.find(f=>f.type==='thread').strands.length : 0;
      /* Q crit sweet vs normal */
      enemies.splice(0); fx.length=0; player.x=480; player.y=430; player.aim=0; player.skillCd=0; player.shearsQ=null;
      Math.random=()=>0.99; const qa_=mk(0.10, 90); useSkill(); out.qSweet1=Math.round(1e9-qa_.hp); for(let i=0;i<25;i++){qa_.spd=0;qa_.atkCd=999; updateRun(0.02);}
      enemies.splice(0); fx.length=0; player.x=480; player.y=430; player.aim=0; player.skillCd=0; player.shearsQ=null;
      const qb_=mk(0.60, 90); useSkill(); out.qNormal1=Math.round(1e9-qb_.hp);
      Math.random=orig;
      return out; }""")
    print('GAMEPLAY:', json.dumps(g, ensure_ascii=False))
    ctx.close(); browser.close()
