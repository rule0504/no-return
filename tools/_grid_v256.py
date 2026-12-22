import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
ART = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'art_src', 'v24')
OUT = '/workspace/work/murim-shots/v256/'
def gridimg(cls, kind, idxs, out, sc=4.0):
    sheet=np.asarray(Image.open(os.path.join(ART,'sheet24_%s.webp'%cls)).convert('RGBA'))
    js=json.load(open(os.path.join(ART,'sheet24_%s.json'%cls)))
    fw,fh,px=js['fw'],js['fh'],js['px96']
    frames=[f for f in js['frames'] if f['kind']==kind]
    W,H=int(fw*sc),int(fh*sc); n=len(idxs)
    sh=Image.new('RGB',(W*n,H+18),(40,40,48)); d=ImageDraw.Draw(sh)
    for k,i in enumerate(idxs):
        f=frames[i]
        cell=sheet[f['row']*fh:(f['row']+1)*fh, f['col']*fw:(f['col']+1)*fw]
        im=Image.fromarray(cell,'RGBA').resize((W,H),Image.LANCZOS)
        bg=Image.new('RGB',(W,H),(70,70,84)); bg.paste(im,(0,0),im); sh.paste(bg,(k*W,0))
        for gx in range(-40,41,5):
            pxx=(fw/2.0+gx/px)*sc
            if 0<=pxx<W:
                d.line([(k*W+pxx,0),(k*W+pxx,H)],fill=(120,170,230) if gx%10==0 else (70,90,120),width=1)
                if gx%10==0: d.text((k*W+pxx+2,2),str(gx),fill=(180,220,255))
        for gy in range(0,101,5):
            pyy=((fh-2)-gy/px)*sc
            if 0<=pyy<H:
                d.line([(k*W,pyy),(k*W+W,pyy)],fill=(120,230,160) if gy%10==0 else (70,120,90),width=1)
                if gy%10==0: d.text((k*W+2,pyy+1),str(gy),fill=(180,255,200))
        d.text((k*W+4,H+2),'%s %s F%d'%(cls,kind,i+1),fill=(255,255,0))
    sh.save(OUT+out)
if __name__=='__main__':
    gridimg('monster_butcher','atk',[2,3], 'g_mb1.png', sc=3.0)
    gridimg('monster_butcher','atk',[4,10], 'g_mb2.png', sc=3.0)
    gridimg('blood_brawler','atk',[0,1], 'g_bb1.png', sc=3.0)
    gridimg('blood_brawler','atk',[9,10], 'g_bb2.png', sc=3.0)
    gridimg('blood_brawler','atk',[11], 'g_bb3.png', sc=3.0)
    print('ok')
