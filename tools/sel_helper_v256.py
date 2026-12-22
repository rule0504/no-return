#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5.6 나머지 3직업(monster_butcher·blood_brawler·mask_duelist) 손 좌표 후보 계산 + 미리보기 오버레이."""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(BASE, 'art_src', 'v24')
SHOT = os.path.join(BASE, 'shots', '_v256_anchor'); os.makedirs(SHOT, exist_ok=True)
CLS = ['monster_butcher', 'blood_brawler', 'mask_duelist']
FAM = {'blood_knight': 'thrust', 'horn_halberdier': 'heavy', 'blind_iaido': 'lash', 'monster_butcher': 'heavy', 'blood_brawler': 'twin', 'mask_duelist': 'thrust'}
ZONE = {'heavy': ['h','h','B','B','B','l','l','l','h','h','h','h'],
        'thrust': ['h','h','f','f','f','f','f','f','h','h','h','h'],
        'twin': ['h','h','f','f','f','f','f','f','h','h','h','h'],
        'lash': ['h','h','B','B','B','f','f','l','h','h','h','h']}
def cands(sheet, f, fw, fh, px):
    x0=f['col']*fw+f['x']; y0=f['row']*fh+f['y']
    crop=sheet[y0:y0+f['h'], x0:x0+f['w']]; a=crop[...,3]
    ys,xs=np.nonzero(a>110)
    if len(xs)==0: return {}
    X=((f['x']+xs)-fw/2.0)*px; Y=((fh-2-(f['y']+ys)))*px
    def front(lo,hi,ins=3.2):
        m=(Y>=lo)&(Y<=hi)
        if not m.any(): return None
        i=np.argmax(X[m]); return [round(float(X[m][i]-ins),1), round(float(Y[m][i]),1)]
    out={'h':front(26,38),'l':front(10,26),'f':front(24,56)}
    m=(Y>=30)
    if m.any():
        i=np.argmax(Y[m]); out['B']=[round(float(X[m][i]),1), round(float(Y[m][i]),1)]
    return out
def overlay(key, anchors, js, sheet, kind):
    fw,fh,px=js['fw'],js['fh'],js['px96']
    frames=[f for f in js['frames'] if f['kind']==kind]
    cols,rows=6,2; sc=2.0; W,H=int(fw*sc),int(fh*sc)
    sh=Image.new('RGB',(W*cols,(H+14)*rows),(40,40,48)); d=ImageDraw.Draw(sh)
    for i,f in enumerate(frames):
        cell=sheet[f['row']*fh:(f['row']+1)*fh, f['col']*fw:(f['col']+1)*fw]
        im=Image.fromarray(cell,'RGBA').resize((W,H),Image.LANCZOS)
        bg=Image.new('RGB',(W,H),(70,70,84)); bg.paste(im,(0,0),im)
        cy=(i//cols)*(H+14); sh.paste(bg,((i%cols)*W,cy))
        ax,ay=anchors[i]; pxx=(fw/2.0+ax/px)*sc; pyy=((fh-2)-ay/px)*sc
        gx=(i%cols)*W+pxx; gy=cy+pyy
        d.ellipse([gx-4,gy-4,gx+4,gy+4],outline=(255,40,40),width=2)
        d.line([gx-8,gy,gx+8,gy],fill=(255,40,40),width=1); d.line([gx,gy-8,gx,gy+8],fill=(255,40,40),width=1)
        d.text(((i%cols)*W+4,cy+H),'%d [%.0f,%.0f]'%(i+1,ax,ay),fill=(255,255,0))
    sh.save(os.path.join(SHOT,key+'.png'))
if __name__=='__main__':
    sel={}
    for cls in CLS:
        sheet=np.asarray(Image.open(os.path.join(ART,'sheet24_%s.webp'%cls)).convert('RGBA'))
        js=json.load(open(os.path.join(ART,'sheet24_%s.json'%cls)))
        fw,fh,px=js['fw'],js['fh'],js['px96']
        for kind,key in (('walk','sheet24_%s_walk'%cls),('atk','sheet24_%s'%cls)):
            frames=[f for f in js['frames'] if f['kind']==kind]
            out=[]
            for i,f in enumerate(frames):
                c=cands(sheet,f,fw,fh,px)
                if kind=='walk': v=c.get('h') or c.get('l')
                else:
                    z=ZONE[FAM[cls]][i]; v=c.get(z) or c.get('h') or c.get('f')
                out.append(v)
            sel[key]=out
            overlay('auto_%s_%s'%(cls,kind),out,js,sheet,kind)
            print(key,json.dumps(out))
    json.dump(sel,open(os.path.join(BASE,'tools','anchors_sel_auto_v256.json'),'w'),indent=1)
