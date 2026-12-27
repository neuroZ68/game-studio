"""Does check.py find what was put in, and nothing in a clean film?   python test_check.py"""
import os,tempfile,json
import numpy as np
from PIL import Image,ImageFilter
import check
r=np.random.default_rng(4); big=lambda s,c:np.asarray(Image.fromarray((r.random((60,110,3))*255).astype('u1')).resize((1100,600),Image.BICUBIC).filter(ImageFilter.GaussianBlur(s)),float)*c
A,B,C=big(2,.8),big(5,.7)[::-1],big(3,.25)
def pic(t,k,x):
    y=[A,B,C][k]; f=y[60:240,int(40+x):int(40+x)+320].copy(); a=int(100+60*np.sin(t*.13)); f[70:115,a:a+45]=(230,90,60); return f
def film(path,bad):
    n=0; x=0
    for k in range(3):
        for t in range(75):
            x+=1.2; j=9. if bad and k==0 and t>=40 else 0; tt=t
            if bad and k==1 and t==30: tt=29
            f=pic(n if tt==t else n-1,0 if not bad and k==2 else k,(x if tt==t else x-1.2)+j)
            if bad and k==1 and t==50: f=np.minimum(255,f+120)
            Image.fromarray(f.clip(0,255).astype('u1')).save(f'{path}/{n:04d}.jpg',quality=92); n+=1
S={'shots':[{'id':i,'seconds':2.5} for i in 'ABC']}
with tempfile.TemporaryDirectory() as d:
    out={}
    for bad in (False,True):
        p=f'{d}/{bad}'; os.mkdir(p); film(p,bad); R=check.study(check.Film(p),S); out[bad]=[(f['kind'],f['seconds'][0]) for f in R['found'] if f['kind']!='sound']; print('faulty' if bad else 'clean',R['cuts'],out[bad])
want={'jump in the movement':1.3,'doubled frame':3.5,'flash':4.13,'brightness across a cut':5.0}
ok=not out[False] and all(any(k==a and abs(t-b)<.15 for a,b in out[True]) for k,t in want.items()); print('PASS' if ok else 'FAIL'); raise SystemExit(not ok)
