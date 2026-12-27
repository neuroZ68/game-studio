"""fabrics.py - small helpers and woven, knitted, waxed and ribbed cloth as tiling pictures. NumPy, SciPy, Pillow only.
Every maker returns (colour picture, relief picture[, gloss picture]) as uint8 arrays. Keep pictures near 0.25 mm per
pixel: finer stitches glitter from two metres in engines, coarser ones look painted from 60 cm."""
import numpy as np
from scipy.ndimage import gaussian_filter
F=np.float32
def unit(v,ax=-1): return v/np.maximum(np.linalg.norm(v,axis=ax,keepdims=True),1e-12)
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def lerp(a,b,t): return a+(b-a)*t
_T=[np.random.default_rng(5+k).uniform(-1,1,(32,32,32)).astype(F) for k in range(4)]
def noise3(p,k=0):
    s=p.shape[:-1]; q=p.reshape(-1,3)%32; i=np.floor(q).astype(int); f=q-i; f=f*f*(3-2*f); T=_T[k%4]; i=i%32; j=(i+1)%32; x0,y0,z0=i.T; x1,y1,z1=j.T; a,b,c=f.T
    r=((T[x0,y0,z0]*(1-a)+T[x1,y0,z0]*a)*(1-b)+(T[x0,y1,z0]*(1-a)+T[x1,y1,z0]*a)*b)*(1-c)+((T[x0,y0,z1]*(1-a)+T[x1,y0,z1]*a)*(1-b)+(T[x0,y1,z1]*(1-a)+T[x1,y1,z1]*a)*b)*c
    return r.reshape(s)
def fbm(p,o=4,k=0): return sum(.5**(n+1)*noise3(p*2**n+n*7.3,k+n) for n in range(o))
def white(S,seed,s1,s2): r=np.random.default_rng(seed).normal(size=(S,S)).astype(F); a=gaussian_filter(r,s1,mode="wrap")-gaussian_filter(r,s2,mode="wrap"); return a/a.std()
def cloud(S,seed,sig): a=gaussian_filter(np.random.default_rng(seed).normal(size=(S,S)).astype(F),sig,mode="wrap"); return a/a.std()
def relief(h,px):
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2/px; gy=(np.roll(h,-1,0)-np.roll(h,1,0))/2/px; n=1/np.sqrt(gx*gx+gy*gy+1); return np.clip(np.stack([-gx*n,gy*n,n],-1)*127.5+127.5,0,255).astype(np.uint8)
def u8(c): return (np.clip(c,0,1)*255).astype(np.uint8)
def stitches(S,sx,sy,layout):
    """stitch relief of a tile with sx stitches by sy rows. layout: one letter per stitch: k plain, p purl, cccccc a cable of six"""
    v,u=np.meshgrid((np.arange(S)+.5)/S*sy,(np.arange(S)+.5)/S*sx,indexing="ij"); uu=u.copy(); lift=np.zeros((S,S)); typ=np.array(list(layout)); per_rows=sy/max(1,round(sy/8))
    for c in range(sx):
        if typ[c]=="c" and (c==0 or typ[c-1]!="c"):
            m=(u>=c)&(u<c+6); a=u[m]-c-3; per=v[m]/per_rows*np.pi*2; best=np.full(a.shape,-1.); bx=np.zeros(a.shape)
            for ph in (0,np.pi): cx=1.35*np.sin(per+ph); d=(a-cx)/1.55; z=np.sqrt(np.clip(1-d*d,0,1))*.9+.35*np.cos(per+ph)*(np.abs(d)<1); k=(np.abs(d)<1)&(z>best); best[k]=z[k]; bx[k]=d[k]*1.5+1.5
            lift[m]=np.clip(best,0,None)*1.25; uu[m]=np.where(best>-.5,bx,0)+c
    fu=uu-np.floor(uu); purl=typ[np.floor(u).astype(int)%sx]=="p"; sl=np.where(fu<.5,1,-1); vv=v+np.where(purl,.18*np.cos(2*np.pi*fu),sl*(fu-.5)); fv=vv-np.floor(vv); d=np.where(fu<.5,(fu-.25)/.27,(fu-.75)/.27)
    leg=np.sqrt(np.clip(1-d*d,0,1))*(.55+.45*np.sin(np.pi*fv)**.8); pur=np.sqrt(np.clip(1-((fv-.5)/.5)**2,0,1))*.75*(.7+.3*np.sin(2*np.pi*fu)**2)
    return np.where(purl,pur*.62-.25,leg*(1+.10*np.sin(2*np.pi*(fv*2.2+d*.8))))+lift+cloud(S,2,S/300)*.05
def shade(h,mm,S,base,depth,var=.12,seed=5,fuzz=.04):
    lo=gaussian_filter(h,S/60,mode="wrap"); ca=np.clip((h-lo)/h.std()*.13+.88,.5,1.12); C=np.array(base)[None,None]*(ca*(1+fuzz*white(S,seed,1.2,4))+var*.3*cloud(S,seed+3,S/28))[...,None]; return u8(C),relief(h*depth,mm/S)
def knit(base,S=640,depth=1.15): return shade(stitches(S,24,32,"ppccccccppkkpkkppccccccp"),155,S,base,depth)      # 155 mm wide tile with two cables
def plain(base,S=512,depth=1.0): return shade(stitches(S,20,26,"k"*20),130,S,base,depth)
def rib(base,S=420,depth=1.0): return shade(stitches(S,16,16,"kkpp"*4),80,S,base,depth)
def corduroy(base,S=300,wales=22):
    y,x=np.mgrid[:S,:S]; w=np.abs(np.sin(np.pi*x*wales/S))**.7; return shade(w*(1+.05*white(S,3,1.4,4))+.05*white(S,4,1.6,5),90,S,base,.55,.12,7,.03)
def twill(base,S=300):
    y,x=np.mgrid[:S,:S]; return shade(np.sin(2*np.pi*(x+y)*45/S)*.5+.12*white(S,3,1.4,4),90,S,base,.16,.14,7,.05)
def oilskin(base,S=768):
    a=cloud(S,2,40)*.5+cloud(S,3,14)*.35; b=cloud(S,4,30); y,x=np.mgrid[:S,:S]; weave=np.sin(x*2*np.pi*110/S)*np.sin(y*2*np.pi*110/S); w=white(S,6,1.4,3)
    C=np.array(base)[None,None]*(1+.018*a+.022*np.clip(b,-1.5,1.5)+.010*weave+.010*w)[...,None]*(1-.035*np.clip(cloud(S,21,60),0,2)[...,None]*np.array([.6,.9,1.2])); r=np.clip(.47+.07*b+.05*cloud(S,22,18),.25,.85); mr=np.zeros((S,S,3),np.uint8); mr[...,1]=r*255
    return u8(C),relief(.008*weave+.008*w+.035*cloud(S,12,9),280/S),mr
def felt(base,S=300): return shade(cloud(S,3,2)*.4+white(S,4,1.4,5)*.3,90,S,base,.10,.16,7,.06)
TILE=dict(knit=(.155,.160),plain=(.130,.130),rib=(.080,.080),corduroy=(.090,.090),twill=(.090,.090),oilskin=(.28,.28),felt=(.09,.09))   # metres per tile, across and down
# ------------------------------------------------------------------ cloth at 0.25 mm a point, colour and height (mm) kept apart so that seams can be sewn into it
def _raw(C,H,R=.9): return dict(C=C.astype(F),H=H.astype(F),R=np.broadcast_to(np.asarray(R,F),H.shape))
def crumple(S,seed,mm=1.):
    """fine sharp creases a net of 1 cm cannot carry, 1 to 4 cm long"""
    a=_streak(S,seed,34,46); b=_streak(S,seed+1,17,24); m=sm(-.2,1.2,_streak(S,seed+2,70,70)); return mm*(np.clip(1-np.abs(a)*1.9,0,1)**1.6*.8+np.clip(1-np.abs(b)*1.9,0,1)**1.6*.35)*(.35+.65*m)
def _streak(S,seed,sx,sy): a=gaussian_filter(np.random.default_rng(seed).normal(size=S).astype(F),(sy,sx),mode="wrap"); return a/a.std()
def jersey_raw(base,S=(1024,1024)):
    y,x=np.mgrid[:S[0],:S[1]]; w=np.cos(2*np.pi*x/4+.5); v=np.abs(((y+np.where(x%4<2,1,-1)*.8)%4)-2)/2; n=_streak(S,3,.7,.9); s=_streak(S,4,.8,9); m=_streak(S,8,14,14); H=.055*w+.035*v+.018*n+.010*s; k=1+.024*w+.030*n+.016*s+.005*m
    return _raw(np.array(base)[None,None]*k[...,None],H+crumple(S,31,.45),.92)
def denim_raw(base,S=(1024,1024),weft=(.80,.80,.76),wash=.5):
    y,x=np.mgrid[:S[0],:S[1]]; p=2*np.pi*(x*171/1024+y*128/1024); t=np.sin(p)*.5+.5; warp=_streak(S,3,.8,22); warp2=_streak(S,13,2.2,70); slub=_streak(S,4,16,.9); n=_streak(S,5,.8,.8); m=_streak(S,6,26,26)
    H=.11*t+.022*warp+.018*slub+.025*n; f=np.clip(.30*(1-t)**2.2*(1+.7*n)+.10*np.clip(slub-.7,0,2)+wash*.09*np.clip(warp*.8+warp2*.2+.2,0,3)+wash*.05*m+.035*n,0,.85)[...,None]
    c=np.array(base)[None,None]*(1+.065*warp+.018*warp2+.05*n)[...,None]; return _raw(c*(1-f)+np.array(weft)[None,None]*f*(.92+.08*t[...,None]),H+crumple(S,51,.40),.88)
def canvas_raw(base,S=(1024,1024),rip=0):
    y,x=np.mgrid[:S[0],:S[1]]; a=np.cos(2*np.pi*x/4)*np.cos(2*np.pi*y/4); w=_streak(S,3,.8,16); f=_streak(S,4,16,.8); n=_streak(S,5,.8,.8); m=_streak(S,6,22,22); H=.07*a+.022*w+.022*f+.02*n; k=1+.05*a+.016*w+.013*f+.03*n+.006*m
    if rip: g=np.maximum(np.exp(-((x%rip-rip/2)/1.1)**2),np.exp(-((y%rip-rip/2)/1.1)**2)); H=H+.05*g; k=k+.022*g
    return _raw(np.array(base)[None,None]*k[...,None],H+crumple(S,41,.70),.90)
def ripstop_raw(base,S=(1024,1024)): return canvas_raw(base,S,32)
def twillwork_raw(base,S=(1024,1024)):
    y,x=np.mgrid[:S[0],:S[1]]; t=np.sin(2*np.pi*(x*171/1024+y*171/1024)); w=_streak(S,3,.8,14); n=_streak(S,5,.8,.8); m=_streak(S,6,22,22); return _raw(np.array(base)[None,None]*(1+.05*t+.05*w+.04*n+.015*m)[...,None],.075*t+.02*w+.02*n,.88)
def ribband_raw(base,S=(512,512)):
    y,x=np.mgrid[:S[0],:S[1]]; w=np.cos(2*np.pi*x/8); v=np.cos(2*np.pi*y/4); n=_streak(S,5,.8,.9); return _raw(np.array(base)[None,None]*(1+.13*w*.8+.03*v+.04*n)[...,None],.24*w+.03*v+.02*n,.92)
RAW=dict(jersey=jersey_raw,denim=denim_raw,canvas=canvas_raw,ripstop=ripstop_raw,twillwork=twillwork_raw,ribband=ribband_raw)
def finish(r):
    m=np.zeros(r["H"].shape+(3,),np.uint8); m[...,1]=np.clip(r["R"]+.04*_streak(r["H"].shape,9,6,6),.3,1)*255; return u8(r["C"]),relief(r["H"],.25),m
def stitch(r,y,thread,x0=0,length=11,gap=2.6,width=1.5,sink=.10,slant=.0,x1=None):
    """a row of thread at pixel row y: each stitch lies in a small dent, needle holes between"""
    S=r["H"].shape; n=max(1,round(S[1]/(length+gap))); L=S[1]/n; Y,X=np.mgrid[int(max(0,y-9)):int(min(S[0],y+10)),:S[1]]; sl=(slice(int(max(0,y-9)),int(min(S[0],y+10))),slice(None)); u=((X+x0)%L)/L-.5; d=np.hypot(np.maximum(np.abs(u)*L-(length/2-width*.7),0),(Y-y-slant*u*L)); t=np.clip(1-(d/width)**2,0,1)**.5; dent=np.exp(-((Y-y)/3.2)**2); hole=np.exp(-(((np.abs(u)-.5)*L)**2+(Y-y)**2)/1.6)
    r["H"][sl]+=-sink*dent+.34*t-.25*hole; tw=1+.10*np.sin(u*L*2.1+(Y-y)*1.3); c=np.array(thread)[None,None]*tw[...,None]; a=np.clip(t*1.6,0,1)[...,None]; b=r["C"][sl]*(1-.16*dent-.45*hole)[...,None]; r["C"][sl]=b*(1-a)+c*a
def pucker(r,y0,y1,amp=.10,pitch=22,light=.10,seed=3):
    """cloth between two rows of stitches: small slanting waves, rubbed light on their backs (rope at a denim hem)"""
    S=r["H"].shape; Y,X=np.mgrid[int(y0):int(y1),:S[1]]; n=round(S[1]/pitch); q=gaussian_filter(np.random.default_rng(seed).normal(size=S[1]),9,mode="wrap"); q/=q.std(); f=np.sin(2*np.pi*(X*n/S[1])+.8*q[None]+(Y-y0)*.05); e=np.sin(np.pi*(Y-y0+.5)/(y1-y0)); r["H"][int(y0):int(y1)]+=amp*2*f*e; r["C"][int(y0):int(y1)]*=(1+light*f*e)[...,None]
def ridge(r,y,depth=.5,width=2.2,dark=.45): S=r["H"].shape; Y=np.arange(S[0])[:,None]; g=np.exp(-((Y-y)/width)**2); r["H"]-=depth*g; r["C"]*=(1-dark*g)[...,None]
def trims(kind,base,thread,style):
    """one sheet 256 mm wide with every seam of a garment; returns pictures and {name: (v of the seam line, v per metre, metres per tile)}; the inner side of an edge lies above its line"""
    r=RAW[kind](base); r={k:np.array(v,F) for k,v in r.items()}; B={}; y=6
    T_=dict(C=r["C"].transpose(1,0,2).copy(),H=r["H"].T.copy(),R=r["R"].T.copy())        # most strips are cut along the warp
    def band(name,mm,mid=False):
        nonlocal y; h=int(mm*4)
        if name!="hem" and style!="knit":
            for q in r: r[q][max(0,y-4):y+h+4]=T_[q][max(0,y-4):y+h+4]
        B[name]=((y+(h/2 if mid else h))/1024,1/.256,.256); y0=y; y+=h+8; return y0,y0+h
    if style=="knit":
        a,b=band("hem",24); pucker(r,a+16,b,.05,26,.02); stitch(r,b-72,thread,0,10,2.4,1.25,.07); stitch(r,b-84,thread,5,10,2.4,1.25,.07); ridge(r,b-88,.10,3,.08)
        a,b=band("seam",16,True); ridge(r,(a+b)/2,.45,1.8,.42); pucker(r,a+8,(a+b)//2-2,.05,24,.03); pucker(r,(a+b)//2+2,b-8,.05,24,.03,5)
        a,b=band("neck",14); ridge(r,b-1,.4,2,.4); stitch(r,b-14,thread,0,10,2.4,1.25,.07); stitch(r,b-26,thread,5,10,2.4,1.25,.07)
    else:
        jean=style=="jean"; lt=.16 if jean else .11
        a,b=band("fell",20,True); m=(a+b)//2; pucker(r,m-14,m+14,.10,24,lt); stitch(r,m-12,thread); stitch(r,m+12,thread,6); ridge(r,m+17,.35,1.6,.40)
        a,b=band("single",14,True); m=(a+b)//2; ridge(r,m,.45,1.7,.42); pucker(r,m-20,m-2,.07,22,lt*.7); stitch(r,m-8,thread)
        a,b=band("hem",22); pucker(r,b-52,b,.12,26,lt*1.25); stitch(r,b-48,thread); r["C"][b-4:b]*=1.12 if jean else 1.05
        a,b=band("edge",12); pucker(r,b-34,b,.07,22,lt*.8); stitch(r,b-7,thread); stitch(r,b-31,thread,6); r["C"][b-3:b]*=1.10 if jean else 1.04
        a,b=band("waist",42); pucker(r,a+4,b-4,.04,40,.03); stitch(r,a+8,thread); stitch(r,b-8,thread,5)
        a,b=band("loop",13); stitch(r,a+9,thread); stitch(r,b-9,thread,5)
        a,b=band("placket",36); pucker(r,a+8,b-8,.05,36,.03); stitch(r,a+10,thread); stitch(r,b-10,thread,5)
        a,b=band("cuff",60); pucker(r,a+4,b-4,.05,44,.03); stitch(r,a+9,thread); stitch(r,b-9,thread,5); stitch(r,b-15,thread,2)
    return finish(r),B
