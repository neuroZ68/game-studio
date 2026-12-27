import numpy as np
from kit import *; from last import *
PX=.0003
def nz(shape,seed,a,b=None):
    r=np.random.default_rng(seed).normal(size=shape).astype(F4); q=gaussian_filter(r,a)-(gaussian_filter(r,b) if b else 0); return q/q.std()
def ridged(P,f,k): return 1-np.abs(noise3(P*f,k))*2.4
class Layers:
    """leather, suede and cloth laid over each other, each with its edge, its thickness and its stitches"""
    def __init__(s,cv,col,h,rough,thread): s.cv,s.c,s.h,s.r=cv,col.astype(F4),h.astype(F4),rough.astype(F4); s.lev=np.zeros_like(s.h); s.dirt=np.zeros_like(s.h); s.wear=np.zeros_like(s.h); s.th=np.array(thread); s.nst=0; s.ao=np.ones_like(s.h)
    def lay(s,f,col,tex,rough,t=.0014,rows=((.0024,1),),pitch=.0034,wear=1.,threadc=None):
        cv=s.cv; d,al=cv.edge(f); m=sm(-.00025,.00045,d); lev=np.where(d>-.0005,s.lev*.45+t,s.lev); rim=.00030*np.exp(-((d-.0004)/.0006)**2)
        out=np.exp(-np.clip(-d,0,1)/.0011)*(d<.0001); s.c=s.c*(1-.55*out)[...,None]; s.dirt=np.maximum(s.dirt,np.exp(-np.clip(-d,0,1)/.0022)*(d<.0003)); s.ao=s.ao*(1-.45*out)
        s.h=lerp(s.h,lev+tex-rim,m); s.c=lerp(s.c,col,m[...,None]); s.r=lerp(s.r,rough,m); s.lev=lev; e=np.exp(-((d-.0007)/.0007)**2)*(d>0)*wear; s.wear=np.where(d>0,s.wear*(d<.0005)+e,s.wear)
        for at,q in rows:
            a,b=stitch(d,al+s.nst*.0011,at,pitch); s.nst+=1; s.h=s.h+a*(d>0); s.c=lerp(s.c,(s.th if threadc is None else np.array(threadc))*(.86+.2*(al/pitch%1))[...,None],(b*(d>0))[...,None]); s.r=lerp(s.r,.75,b*(d>0)); s.dirt=np.maximum(s.dirt,.35*np.exp(-((d-at)/.0012)**2)*(1-b))
        return d
def scratches(cv,n,seed):
    """many thin straight scuffs, most of them short and running along the foot"""
    r=np.random.default_rng(seed); im=Image.new("L",(cv.w,cv.h)); d=ImageDraw.Draw(im); z=r.random(n)<.72; Y=np.where(z,r.uniform(0,.24,n),r.uniform(.24,1,n))*cv.h; X=r.uniform(0,cv.w,n); X=np.where(z,cv.w/2+r.normal(0,.17,n)*cv.w,X)
    for x,y in zip(X,Y):
        l=r.exponential(16)+4; a=r.normal(np.pi/2,.75); b=a+r.normal(0,.18); p=[(x,y),(x+l*np.cos(a),y+l*np.sin(a)),(x+l*np.cos(a)+l*np.cos(b),y+l*np.sin(a)+l*np.sin(b))]; d.line(p,fill=int(r.uniform(70,255)),width=1 if r.random()<.86 else 2)
    return gaussian_filter(np.asarray(im,F4)/255,.55)*1.35
def shade_from(P,paths,r,soft):
    Q=np.concatenate([resample(p,.0015)[0] for p in paths]); d=cKDTree(Q).query(P,distance_upper_bound=.012,workers=8)[0]; return np.exp(-np.clip(np.where(np.isfinite(d),d,1)-r,0,1)/soft)
def leather(P,X,base,seed=1,grain=1.):
    big=fbm(P*22,3,seed); g=ridged(P,520,seed)*.5+ridged(P,900,seed+1)*.35; po=noise3(P*1500,seed+2); h=grain*(.000060*g+.00002*po); c=np.array(base)*(1+.20*big+.055*g+.03*po)[...,None]; return c,h,.50+.10*big-.05*g
def suede(P,X,base,seed=2):
    n1=nz(X.shape,seed,.75,3.); n2=nz(X.shape,seed+1,2.2,9.); big=fbm(P*26,3,seed); nap=fbm(P*np.array([90,60,60]),3,seed+1); h=.000024*n1+.000026*n2; c=np.array(base)*(1+.055*n1+.045*n2+.20*big+.20*nap)[...,None]; return c,h,.93+.02*n1
def weave(P,base,seed=3,per=.00135):
    a=(P[...,2]+.0010*noise3(P*30,seed))/per; b=(P[...,1]+.0010*noise3(P*30,seed+1))/per; i,j=np.floor(a),np.floor(b); odd=((i+j)%2)>0; u,v=a-i-.5,b-j-.5; h=np.where(odd,np.sqrt(np.clip(1-(1.75*u)**2,0,1))*(1-1.1*v*v),np.sqrt(np.clip(1-(1.75*v)**2,0,1))*(1-1.1*u*u)); rnd=np.sin(i*12.9898+j*78.233+seed)*43758.5453; rnd=rnd-np.floor(rnd); y1=np.sin(j*7.13+seed)*.5; big=fbm(P*24,3,seed)
    c=np.array(base)*(.70+.42*h+.10*(rnd-.5)+.05*y1+.18*big+.05*odd)[...,None]; return c,h*.00016,.90-.05*h
def paint_upper(s):
    k,cv,L=s.k,s.cv,s.L; P,X,V=cv.P,cv.X,cv.V; y=P[...,1]; z=P[...,2]; H=y-L.yf(z); u=np.abs(X)/cv.G; aX=np.abs(X); wr=k["wear"]; di=k["dirt"]
    c,h,r=weave(P,k["textile"]); A=Layers(cv,c,h,r,k["thread"]); Lc,Lh,Lr=leather(P,X,k["leather"]); Sc,Sh,Sr=suede(P,X,k["suede"]); from boot import softmin
    flex=np.exp(-((V-.255+.010*(aX/.07)**2)/.055)**2)*sm(.105,.06,aX); crk=ridged(P*np.array([.55,1,1.5]),95,2)*.6+ridged(P*np.array([.5,1,1.5]),210,3)*.4; fine=-.00030*flex*sm(.35,.95,crk); ank=np.exp(-((V-.645)/.085)**2)*sm(.018,.045,aX)*sm(.14,.09,aX); fine=fine-.00020*ank*sm(.35,.95,crk)
    sz=np.stack([z,y],-1); seg=lambda a,b:(lambda a,b:(lambda t:np.linalg.norm(sz-(a+(b-a)*t[...,None]),axis=-1))(np.clip(((sz-a)@(b-a))/((b-a)@(b-a)),0,1)))(np.array(a),np.array(b))
    A.lay(.0105-seg((.110,.128),(.020,.082)),Sc*.93,Sh,Sr,rows=((.0022,1),))
    A.lay(softmin(.360+.02*(u-.5)-V,1.),Sc,Sh+fine,Sr,t=.0015,rows=((.0024,1),(.0049,1)))
    A.lay(softmin(.083-.42*np.clip(y-.03,0,1)-z,.089-.16*(z-.0)-y,k=.012),Lc*1.02,Lh*1.1,Lr,rows=((.0024,1),(.0049,1)))
    A.lay(softmin(.0118-aX*0-np.abs(P[...,0]),.045-z,y-.070,.1735-y,k=.003),Lc*.95,Lh,Lr,rows=((.0022,1),))
    A.lay(softmin(.0125+.002*np.sin(z*14)-H,.3-V*0),Lc*.98,Lh,Lr,rows=((.0022,1),))
    yc=.1930+.0130*(z-.0015)/.1085; cc,ch,cr=weave(P,k["collar"],5,.0011); A.lay(y-(yc-.0355),cc,ch*.7+.0000,cr,t=.0009,rows=((.0020,1),))
    A.lay(.186+.012*(aX/.05)**2-V,Lc*1.03+0*V[...,None],Lh*.9+fine*.4,Lr-.03,t=.0016,rows=((.0024,1),(.0050,1)))
    gp=s.gap(V); op=np.where(V>s.vt,gp-aX,-(np.hypot(np.maximum(aX-gp,0),(s.vt-V)*L.len))); do=-op; A.lay(softmin(.0245+.0050*bump_(V,.62,.07)-do,V-.300,k=.004),Lc,Lh+fine*.8,Lr,t=.0015,rows=((.0024,1),(.0049,1)))
    do=np.where(V>s.vt-.012,do,.02); a,b=stitch(do,V*L.len+0*do,.0026,.0034); q=(do>0); A.h=A.h+a*q-.0003*np.exp(-(do/.0009)**2)*q; A.c=lerp(A.c,A.th,(b*q)[...,None]); A.wear=np.maximum(A.wear,np.exp(-((do-.0008)/.0009)**2)*q)
    c,h,r=A.c,A.h,A.r; n1=fbm(P*40,3,3); n2=fbm(P*130,3,1); lum=c.mean(-1,keepdims=True)
    # worn: light edges, scuffed toe and heel, scratches
    e=np.clip(A.wear*sm(-.25,.35,n1+.6*n2)*.55*wr,0,1); c=lerp(c,c*1.35+np.array([.10,.082,.06]),e[...,None]); hit=sm(.235,.300,z)*.85+sm(.022,.0,z)*sm(.10,.05,y)*.6+.16*sm(.018,.0,H); sc=ridged(P*np.array([1.,.5,.42]),150,1); sc2=ridged(P*np.array([.45,.7,1.]),190,2)
    sf=np.clip(sm(.05,.55,hit*.72+n1*.55+n2*.30-.22),0,1)*wr; c=lerp(c,c*.55+np.array([.245,.195,.140])*1.,(sf*.62)[...,None]); r=lerp(r,.90,sf*.8); h=h-.00010*sf*sm(-.3,.5,n2); ln=scratches(cv,430,5)*sm(.10,.75,hit+.30*n1+.10)*wr; c=lerp(c,c*1.35+.075,np.clip(ln*.62,0,1)[...,None]); h=h-.00012*ln
    hi=sm(.4,1.,crk)*flex; c=c*(1-.30*hi)[...,None]; c=lerp(c,c*1.28+.03,(flex*sm(.1,-.5,crk)*.45*wr)[...,None])
    # dirt: dust in seams, near the sole, dark round the lace
    d=np.clip(A.dirt*(.42+.5*n1)+.80*np.exp(-np.clip(H,0,1)/.0075)*(.62+.8*n1+.5*n2)+.30*np.exp(-np.clip(H,0,1)/.030)*np.clip(.45+1.3*n1+.6*n2,0,1)+.55*flex*sm(.35,.95,crk)+.10*np.clip(.2+n1,0,1),0,1)*di; c=lerp(c,np.array(k["dust"])*(1+.14*n2)[...,None],(np.clip(d,0,.85)*.62)[...,None]); r=lerp(r,.96,d*.8)
    sh=shade_from(P,s.shadow,.0016,.0022); kn=shade_from(P,[np.array([p,p+1e-4]) for p in s.knobs],.0046,.0016); q=(1-.50*sh)*(1-.42*kn)*(1-.40*np.exp(-np.clip(H,0,1)/.0045)); h=h-.0004*sh
    cv.finish(np.clip(c,.012,1)*(.45+.55*q)[...,None],h,np.clip(r,.3,1),0.,A.ao*q)
def bump_(x,c,w): return np.exp(-((x-c)/w)**2)
def paint_tongue(s):
    k,cv,L=s.k,s.ct,s.L; P,X,V=cv.P,cv.X,cv.V; aX=np.abs(X); c,h,r=weave(P*np.array([1,1,1]),k["collar"],7,.0012); P2=np.stack([P[...,0]*0,V*L.len,X],-1); c,h,r=weave(P2,k["collar"],7,.0012); A=Layers(cv,c,h,r,k["thread"]); Sc,Sh,Sr=suede(P,X,np.array(k["suede"])*.92,8)
    A.lay(np.minimum(aX-.0150,V-.0)+0*V,Sc,Sh,Sr,t=.0010,rows=((.0020,1),)); A.lay(np.minimum(np.minimum(.0145-aX,V-.905),.975-V),*leather(P,X,k["leather"],4),t=.0012,rows=((.0020,1),))
    for q in (.0072,): e=np.exp(-((aX-q)/.0008)**2)*(V<.90); A.h=A.h-.0004*e; A.c=A.c*(1-.3*e)[...,None]
    n=fbm(P*40,3,2); sh=shade_from(P,s.shadow,.0030,.0028); q=(1-.50*sh)*(1-.62*sm(.0045,.0,s.gap(V)-aX)*(V<s.vc)); d=np.clip(.25*n+.10+A.dirt*.3,0,1)*k["dirt"]; c=lerp(A.c,np.array(k["dust"]),(d*.45)[...,None]); cv.finish(np.clip(c,.012,1)*(.4+.6*q)[...,None],A.h-.0005*sh,A.r,0.,q)
def paint_sole(s):
    k,S,L=s.k,s.S,s.L; w,hh=1300,150; y,x=np.mgrid[:hh,:w].astype(F4); T=(y-4)/140*.0350; Xm=(x-8)*s.pxh; sole,mid,dust=map(np.array,(k["sole"],k["mid"],k["dust"])); n=len(s.O)
    for hs in (0,1):
        idx=np.clip(np.round(Xm/.0004).astype(int),0,n//2); idx=idx if hs==0 else (n-idx)%n; o=s.O[idx]; z=o[...,1]; q3=np.stack([o[...,0],T,z],-1)
        n1=fbm(q3*45,3,1); n2=fbm(q3*170,3,2); g=nz((hh,w),20+hs,.7,3); wv=T<.0100; ed=(T>=.0085)&(T<.0118); md=(T>=.0148)&(T<.0290); os=T>=.0304
        c=np.where(md[...,None],mid,sole)*(1+.10*n1+.05*g)[...,None]; h=.00003*g; e=(T-.0052)/.00055; a=(Xm/.0052)%1; on=sm(.12,.24,a)*sm(.88,.76,a); th=np.sqrt(np.clip(1-e*e,0,1))*on; h=h+wv*(.0004*th-.0003*np.exp(-(e/1.6)**2)); c=lerp(c,np.array(k["thread"])*.92,(np.clip(th*1.4,0,1)*wv)[...,None])
        ribs=md*sm(.0170,.0178,T)*sm(.0262,.0254,T); rb=np.abs(((Xm+.6*T)/.0032)%1-.5)*2; h=h+ribs*.00035*sm(.25,.6,rb); c=c*(1-.22*ribs*sm(.4,.15,rb))[...,None]; h=h-.0003*md*(np.exp(-((T-.0162)/.0003)**2)+np.exp(-((T-.0270)/.0003)**2))
        nick=sm(.55,.8,fbm(q3*85,3,3)*1.6+.25*sm(.0100,.0085,np.abs(T-.0085)))*k["wear"]; h=h-.00015*nick; c=lerp(c,c*1.5+.05,(nick*.6)[...,None])
        crack=np.exp(-((T-.0140)/.0011)**2)+np.exp(-((T-.0297)/.0010)**2)+np.exp(-(T/.0024)**2); d=np.clip(.62*crack*(.8+.6*n1)+.16+.55*n1+.30*n2+.30*sm(.024,.035,T)+.35*(rb<.4)*ribs,0,1)*k["dirt"]; c=lerp(c,dust*(1+.12*n2)[...,None]*.92,(d*.60)[...,None]); r=lerp(.62+.06*n2,.95,np.clip(d*1.2,0,1)); ao=1-.5*np.clip(crack,0,1); x0,y0=s.rs[hs]
        S.put(x0,y0,np.clip(c,.01,1)*(.55+.45*ao)[...,None],relief(h,s.pxh,.00025),np.clip(r,.3,1),0.,ao)
    x0,y0,px=s.bp; w,hh=404,1040; y,x=np.mgrid[:hh,:w].astype(F4); X=x*px-.0625; Z=y*px-.012; im=Image.new("L",(w*3,hh*3)); dr=ImageDraw.Draw(im)
    for l in s.lugs: dr.polygon([((a+.0625)/px*3,(b+.012)/px*3) for a,b in l],fill=255)
    m=np.asarray(im.resize((w,hh),Image.LANCZOS),F4)/255; inn=np.asarray(im,F4)[1::3,1::3]>99; dm=distance_transform_edt(inn)*px; do=distance_transform_edt(~inn)*px; q3=np.stack([X,0*X,Z],-1); n1=fbm(q3*45,3,1); n2=fbm(q3*160,3,2); g=nz((hh,w),30,.7,3); sc=ridged(q3*np.array([1.,1.,.25]),210,1)
    lug=sole*(1.12+.10*n1+.05*g)[...,None]+.02; we=np.exp(-dm/.0011)*m; lug=lerp(lug,lug*1.5+.045,(we*.5*k["wear"])[...,None]); lug=lerp(lug,lug*1.35+.03,(sm(.85,.98,sc)*.5)[...,None]); d1=np.clip(.22+.8*n1+.4*n2,0,1)*k["dirt"]; lug=lerp(lug,dust*.9,(d1*.38)[...,None]); d2=np.clip(.60+.7*n1+.4*n2,0,1)*k["dirt"]; bas=lerp(sole*.8*(1+.05*g)[...,None],dust*.72*(1+.18*n2)[...,None],(d2*.62)[...,None])*(1-.42*np.exp(-do/.0016))[...,None]
    sh=(Z>.0866)&(Z<.150); rib=np.abs((Z/.0050)%1-.5)*2; h=.00004*g+.00012*n2+np.where(sh&(m<.5),.0006*sm(.3,.6,rib),0)-.0002*sm(.85,.98,sc)*m; bas=np.where(sh[...,None],bas*(1-.3*sm(.5,.2,rib))[...,None],bas); c=lerp(bas,lug,m[...,None]); S.put(x0,y0,np.clip(c,.01,1),relief(h*(m*.6+.4),px),lerp(.95,.78+.1*d1,m),0.,1-.4*np.exp(-do/.002)*(1-m))
