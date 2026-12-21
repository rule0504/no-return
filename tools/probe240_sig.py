import sys
sys.path.insert(0,'/workspace/work/no-return')
import qa
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(headless=True,args=['--no-sandbox'])
    ctx,pg,errs=qa.new_page(b, vp=(1280,720))
    pg.wait_for_timeout(800)
    out=pg.evaluate("""()=>{
      const T=__NR.test; T.clearSave(); T.unlockAll(); App.curClass='exec'; startRun(); showHud(); closeModals(); player.god=true;
      const o={};
      for(const t of WT_IDS){
        enemies.splice(0); fx.length=0; projectiles.length=0; zones.length=0; mines.length=0; hounds.length=0;
        T.equip(t,0,null); player.x=480; player.y=430; player.aim=0; player.atkCd=0; player.reloadT=0; player.ammo=wMag(player.weapons[0]);
        const W=WTYPES[t]; const e=spawnEnemy('brute',{x:player.x+Math.max(30,W.range*0.5), y:player.y-28+23*0.55}); e.hp=1e9; e.maxHp=1e9; e.spd=0; e.atkCd=999; e.atkAnim=0;
        doAttack();
        const sl0=fx.find(f=>f.type==='slash'), fc0=fx.find(f=>f.type==='flamecone'), mz=fx.find(f=>f.type==='muzzle');
        const ps0=projectiles.map(p=>p.type+':'+(__NR.geom.PROJ_SHAPE[p.type]?__NR.geom.PROJ_SHAPE[p.type].k:'?'));
        if(!sl0 && !fc0){ for(let i=0;i<260 && projectiles.length;i++) updateProjectiles(0.01); }
        const sl=fx.find(f=>f.type==='slash'), fc=fx.find(f=>f.type==='flamecone'), hf=fx.find(f=>f.type==='hit');
        const sig = sl ? ('slash|'+sl.style+'|'+sl.arc+'|'+(hf?hf.k:'-')) : fc ? ('flamecone|'+fc.range+'|'+fc.arc+'|'+(hf?hf.k:'-')) : ('proj|'+ps0.join(',')+'|mz:'+(mz?mz.kind+'/'+mz.col:'none')+'|'+(hf?hf.k:'-'));
        o[t]=sig;
      }
      return o;
    }""")
    from collections import defaultdict
    d=defaultdict(list)
    for k,v in out.items(): d[v].append(k)
    for v,ks in d.items():
        if len(ks)>1: print('DUP', ks, v)
    for k,v in out.items(): print(k, '=>', v)
    b.close()
