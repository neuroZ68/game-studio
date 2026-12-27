"""hard.py - belt, watch, tags on a ball chain, bracelet: measured on the person, one shared picture sheet (2048 x 1024) and one material"""
import numpy as np
from kit import *; from last import resample
from boot_paint import nz, ridged
import tailor as TA
from scipy.ndimage import grey_opening
from scipy.spatial import ConvexHull
LOOK=dict(web=[.255,.250,.195],belt_leather=[.300,.185,.110],steel=[.52,.51,.49],dark=[.105,.105,.105],strap=[.155,.160,.135],dial=[.035,.037,.040],lume=[.80,.86,.72],cord=[.20,.13,.085],tag=[.60,.60,.58],dust=[.50,.44,.35],wear=1.)
W_,H_=2048,1024
class Gear:
    def __init__(s,look=None):
        k=s.k={**LOOK,**(look or {})}; S=s.S=Sheet(W_,H_); g=lambda h,w,a,b=None,sd=1:nz((h,w),sd,a,b)
        # webbing: ribs across, two woven edges; repeats after 256 mm
        h,w=180,1024; y,x=np.mgrid[:h,:w].astype(F4); per=np.abs(np.sin(np.pi*(x+4*np.sin(y*TAU/8)*.35)/8)); row=np.abs(np.sin(np.pi*y/5.)); ht=per**.6*(.55+.45*row); ed=np.exp(-((np.minimum(y,h-1-y)-7)/3.)**2); fuzz=g(h,w,.8); lo=np.roll(gaussian_filter(np.random.default_rng(3).normal(size=(h,w)).astype(F4),(18,40),mode="wrap"),0,1); lo/=lo.std(); mid=np.exp(-((y-h/2)/(h*.02))**2)
        c=np.array(k["web"])*(.66+.42*ht+.05*fuzz+.025*lo)[...,None]*(1-.22*ed)[...,None]; wr=np.clip(np.exp(-np.minimum(y,h-1-y)/5.)*(.55+.4*lo),0,1)*k["wear"]; c=lerp(c,c*1.35+.05,(wr*.7)[...,None]); s.web=S.put(0,0,c,relief(ht*.00030-ed*.00025+fuzz*.00003,.00025),.88)
        grain=ridged(np.stack([x/14,y/14,0*x],-1),1.,2)*.6+ridged(np.stack([x/6.4,y/6.4,0*x],-1),1.,1)*.4; e=np.minimum(y,h-1-y)*.00020*1000; st=np.clip(1-((e-3.4)/.42)**2,0,1)**.5; dash=sm(.12,.24,(x/12.8)%1)*sm(.88,.76,(x/12.8)%1); cr=ridged(np.stack([x/9.,y/60,0*x],-1),1.,3); c=np.array(k["belt_leather"])*(1+.07*grain+.10*lo)[...,None]; c=lerp(c,c*.55,np.exp(-(e/.9)**2)[...,None]); c=lerp(c,np.array([.60,.50,.36]),(st*dash)[...,None]); c=lerp(c,c*1.35+.03,(sm(.75,.98,cr)*.35*k["wear"])[...,None])
        s.lea=S.put(0,184,c,relief(.00006*grain+.0003*st*dash-.0003*np.exp(-((e-3.4)/.8)**2)-.00012*sm(.75,.98,cr)+.0010*sm(0,1.2,e),.00020),.52-.05*grain)
        h,w=110,800; y,x=np.mgrid[:h,:w].astype(F4); wv=np.abs(np.sin(np.pi*x/5))*np.abs(np.sin(np.pi*(y+2.5*np.floor(x/5))/5)); e=np.minimum(y,h-1-y); f=g(h,w,.8); l2=g(h,w,14); c=np.array(k["strap"])*(.70+.45*wv+.05*f+.08*l2)[...,None]; c=lerp(c,c*1.4+.05,(np.exp(-e/3.)*.5*k["wear"])[...,None]); s.strap=S.put(0,368,c,relief(wv*.00022+f*.00002+.0004*sm(0,4,e),.0002),.86)
        h,w=60,512; y,x=np.mgrid[:h,:w].astype(F4); a=x/22*TAU/2; b=y/h*TAU*2; h1=np.abs(np.sin(a+b))**.7; h2=np.abs(np.sin(a-b))**.7; ht=np.maximum(h1,h2); s.cord=S.put(0,860,np.array(k["cord"])*(.60+.55*ht+.06*g(h,w,1.))[...,None],relief(ht*.0004,.0002),.62)
        def metal(n,col,rough,sd,brush=(.6,14),scr=130):
            b=nz((256,256),sd,brush); l=nz((256,256),sd+1,22); im=Image.new("L",(256,256)); d=ImageDraw.Draw(im); r=np.random.default_rng(sd); 
            for _ in range(scr): p=r.uniform(0,256,2); q=p+r.normal(0,26,2); d.line([*p,*q],fill=int(r.uniform(40,200)))
            q=np.asarray(im,F4)/255*k["wear"]; return np.array(col)*(1+.05*b+.07*l)[...,None]+(q*.16)[...,None],relief(-.00003*q+.000008*b,.0002),np.clip(rough+.04*b+.05*l+.12*q,.12,1)
        s.steel=S.put(1040,520,*metal("s",k["steel"],.34,5),1.); s.dark=S.put(1300,520,*metal("d",k["dark"],.46,8),.75); s.black=S.put(1560,520,np.full((40,40,3),.012),relief(np.zeros((40,40)),1),.6); s.lume=S.put(1610,520,np.array(k["lume"])*np.ones((40,40,1)),relief(np.zeros((40,40)),1),.5); s.tip=S.put(1660,520,np.array([.75,.33,.08])*np.ones((40,40,1)),relief(np.zeros((40,40)),1),.5)
        s.dial(); s.ringpic(); s.tagpic(); s.bucklepic(); s.M={}
    def dial(s):
        k=s.k; n=512; q=3; im=Image.new("RGB",(n*q,n*q),tuple(int(255*c) for c in k["dial"])); d=ImageDraw.Draw(im); C=n*q/2; R=C*.985; L=tuple(int(255*c) for c in k["lume"]); G=(150,152,150)
        def ray(a,r0,r1,w,c): a=np.radians(a); u=np.array([np.sin(a),-np.cos(a)]); v=np.array([-u[1],u[0]]); d.polygon([tuple(C+R*(u*r+v*x)) for r,x in ((r0,-w),(r0,w),(r1,w),(r1,-w))],fill=c)
        for i in range(60): ray(i*6,.90 if i%5 else .87,.965,.004 if i%5 else .007,G if i%5 else L)
        from PIL import ImageFont
        try: f=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",int(R*.235)); f2=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",int(R*.095))
        except OSError: f=f2=ImageFont.load_default()
        for h in range(1,13):
            a=np.radians(h*30)
            if h==3: continue
            d.text((C+R*.70*np.sin(a),C-R*.70*np.cos(a)),str(h),font=f,fill=L,anchor="mm"); d.text((C+R*.47*np.sin(a),C-R*.47*np.cos(a)),str(h+12),font=f2,fill=G,anchor="mm")
        d.rectangle([C+R*.56,C-R*.085,C+R*.82,C+R*.085],fill=(222,220,210),outline=(120,120,118),width=5); d.text((C+R*.69,C),"24",font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",int(R*.13)) if f is not f2 else f2,fill=(20,20,20),anchor="mm"); d.ellipse([C-R,C-R,C+R,C+R],outline=(70,70,70),width=8)
        a=np.asarray(im.resize((n,n),Image.LANCZOS),F4)/255; lum=a.mean(-1); g=nz((n,n),4,.7,3); s.face=s.S.put(1040,0,np.clip(a*(1+.02*g)[...,None],0,1),relief(sm(.1,.4,lum)*.00006,.00008),.55)
    def ringpic(s):
        k=s.k; h,w=64,1024; y,x=np.mgrid[:h,:w].astype(F4); a=x/w*60; near=np.abs(a-np.round(a)); big=(np.round(a)%5)==0; t=((near<(.17 if True else 0))&big&(y>14)&(y<50))|((near<.09)&(y>28)&(y<50)); t[(np.abs(a-60*np.round(a/60))<.75)&(y>12)&(y<50)]=True; m=gaussian_filter(t.astype(F4),.6); l=nz((h,w),9,16); b=nz((h,w),10,.7,4); c=np.array(k["dark"])*(1+.10*l+.05*b)[...,None]; e=np.exp(-np.minimum(y,h-1-y)/2.5)*k["wear"]*np.clip(.6+.5*l,0,1); c=lerp(c,np.array(k["steel"]),(e*.7)[...,None]); c=lerp(c,np.array(k["lume"])*.92,m[...,None]); s.bez=s.S.put(0,500,c,relief(-m*.00010,.00010),lerp(.44+.05*l,.5,m),lerp(.75,0.,m))
    def tagpic(s):
        k=s.k; h,w=256,430; y,x=np.mgrid[:h,:w].astype(F4); px=.052/w; X=(x-w/2)*px; Y=(y-h/2)*px; r=.0130; e=r-np.hypot(np.maximum(np.abs(X)-(.0250-r),0),Y); rim=np.exp(-((e-.0016)/.00065)**2); b=nz((h,w),21,(.6,10)); l=nz((h,w),22,24); im=Image.new("L",(w,h)); d=ImageDraw.Draw(im); q=np.random.default_rng(5)
        for _ in range(170): p=q.uniform(0,1,2)*[w,h]; v=p+q.normal(0,34,2); d.line([*p,*v],fill=int(q.uniform(40,220)))
        sc=np.asarray(im,F4)/255; lo=nz((h,w),23,(5,18)); ht=.00045*rim-.00003*sc+.00001*lo; dark=np.exp(-((e-.0032)/.0012)**2)*.35; c=np.array(k["tag"])*(1+.030*b+.03*l-dark)[...,None]+(sc*.10)[...,None]; s.tag=s.S.put(0,580,c,relief(ht,px),np.clip(.36+.04*b+.05*l+.1*sc,.15,1),1.)
    def bucklepic(s):
        """stamped frame buckle: raised rim, sunk field with ribs, two rivets, the finish worn off at the edges"""
        k=s.k; h,w=340,400; y,x=np.mgrid[:h,:w].astype(F4); X=(x-w/2)/w*.0573; Y=(y-h/2)/h*.0500; box=lambda a,b,r:np.minimum(r-np.hypot(np.maximum(np.abs(X)-(a-r),0),np.maximum(np.abs(Y)-(b-r),0)),np.minimum(a-np.abs(X),b-np.abs(Y))+0)
        d1=box(.0215,.0170,.003); f=sm(0,.0010,d1); rib=np.abs(((X+.0004)/.0052)%1-.5)*2; ribs=0*rib; rv=[np.hypot(np.abs(X)-.0178,Y-s_*.0122) for s_ in (-1,1)]; rv=np.minimum(*rv); dome=np.sqrt(np.clip(1-(rv/.0019)**2,0,1)); b=nz((h,w),31,(.6,12)); l=nz((h,w),32,26); n=nz((h,w),33,5); ht=-.0011*f+.0008*ribs*f+.0008*dome+.000006*b
        im=Image.new("L",(w,h)); d=ImageDraw.Draw(im); q=np.random.default_rng(12); [d.line([*p,*(p+q.normal(0,38,2))],fill=int(q.uniform(40,230))) for p in q.uniform(0,1,(150,2))*[w,h]]; sc=np.asarray(im,F4)/255; edge=np.exp(-(np.abs(d1)/.0007)**2)*(d1<.0004)+np.exp(-((box(.0280,.0245,.0045)-.0006)/.0011)**2)+.9*dome**4+.8*ribs*(rib>.93)
        we=np.clip(edge*(.65+.35*n+.3*l)+sc*.55,0,1)*k["wear"]; c=lerp(np.array(k["dark"])*(1.75+.07*b+.10*l)[...,None],np.array(k["steel"])*(1+.05*b)[...,None],np.clip(we,0,1)[...,None]); occ=1-.55*np.exp(-((d1-.0008)/.0010)**2)-.10*f; occ=occ*(1-.5*np.exp(-((rv-.0021)/.0004)**2)); c=lerp(c*np.clip(occ,.2,1)[...,None],np.array(k["dust"])*.55,(np.clip(np.exp(-((d1-.0006)/.0009)**2)*(.35+.3*n),0,.6))[...,None]); s.buck=s.S.put(440,580,c,relief(ht,.0573/w),np.clip(.44+.05*b-.08*we+.12*sc,.2,1),lerp(.6,1.,np.clip(we,0,1)),np.clip(occ,.2,1))
    def mesh(s,n): return s.M.setdefault(n,Mesh())
    # ---------------------------------------------------------------- shapes
    def lathe(s,m,c,ax,e1,prof,rect,n=40,R=None,mod=None,polar=None,cap=False):
        """turned piece round ax through c: prof = (radius, height); polar: angle runs along the rect"""
        e2=np.cross(ax,e1); a=np.linspace(0,TAU,n+1); x0,y0,x1,y1=rect; P=[];U=[];L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(prof),axis=0),axis=1))]; L/=L[-1]
        for (r,h),t in zip(prof,L): rr=r*(1+(mod(a) if mod is not None else 0)); P.append(c+ax*h+rr[...,None]*np.cos(a)[:,None]*e1+rr[...,None]*np.sin(a)[:,None]*e2 if np.ndim(rr) else c+ax*h+r*(np.cos(a)[:,None]*e1+np.sin(a)[:,None]*e2)); U.append(np.stack([x0+(x1-x0)*a/TAU,0*a+y0+(y1-y0)*t],-1) if polar is None else np.stack([x0+(x1-x0)*(.5-.5*r/polar*np.sin(a)),y0+(y1-y0)*(.5-.5*r/polar*np.cos(a))],-1))
        P=np.array(P); tn=np.gradient(np.array(prof),axis=0); nr=np.stack([tn[:,1],-tn[:,0]],-1); nr*=np.sign(((np.array(prof)-np.mean(prof,0))*nr).sum() or 1); O=nr[:,1][:,None,None]*ax+nr[:,0][:,None,None]*(np.cos(a)[:,None]*e1+np.sin(a)[:,None]*e2); m.grid(P,np.array(U),O if not cap else ax,R=c if R is None else R,wrap=True)
    def box(s,m,c,X,Y,Z,rect,R=None,taper=(1.,1.),bev=.12,C=1.):
        """block with bevelled top: half axes X, Y, Z (Z = top); taper of the top in X and Y"""
        q=np.array([(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)],float); L=[(1,1,-1),(1,1,1-bev*2),(1-bev,1-bev,1)]; P=[c+(X*(q[:,:1]*a*(1 if z<0 else taper[0]))+Y*(q[:,1:]*b*(1 if z<0 else taper[1]))+Z*z) for a,b,z in L]; x0,y0,x1,y1=rect
        for i in range(2):
            for j in range(4): G=np.array([[P[i][j],P[i][j+1]],[P[i+1][j],P[i+1][j+1]]]); m.grid(G,[[(x0,y0),(x1,y0)],[(x0,lerp(y0,y1,.4)),(x1,lerp(y0,y1,.4))]],G.mean((0,1))-c+Z*.2*i,C,R=c if R is None else R)
        m.grid([[P[2][0],P[2][1]],[P[2][3],P[2][2]]],[[(x0,y0),(x1,y0)],[(x0,y1),(x1,y1)]],Z,C,R=c if R is None else R)
    def band(s,m,P,Nn,up,wd,th,rect,seg_len,R=None,C=1.,start=0.,rnd=.25):
        """flat strap along P (n,3): Nn outwards, up across, wd wide, th thick; the picture repeats every seg_len metres"""
        n=len(P); w=np.broadcast_to(wd,n)[:,None]/2; t=th/2; prof=[(-1+rnd*.12,-1),(-1,-.25),(-1+rnd*.12,1),(-.5,1.),(.5,1.),(1-rnd*.12,1),(1,-.25),(1-rnd*.12,-1),(-1+rnd*.12,-1)]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]+start; x0,y0,x1,y1=rect; i=0
        while i<n-1:
            k=int(np.floor(L[i]/seg_len+1e-6)); j=i+1
            while j<n-1 and L[j]<(k+1)*seg_len-1e-6: j+=1
            sl=slice(i,j+1); G=np.stack([P[sl]+up[sl]*w[sl]*a+Nn[sl]*(t*b+t) for a,b in prof],0); u=np.clip(L[sl]/seg_len-k,0,1); v=np.array([.02,.0,.02,.25,.75,.98,1.,.98,.02]); O=np.stack([up[sl]*a*.6+Nn[sl]*b for a,b in prof],0); m.grid(G,np.stack(np.broadcast_arrays(x0+(x1-x0)*u[None],y0+(y1-y0)*v[:,None]),-1),O,C,R=R,N=unit(np.stack([up[sl]*q+Nn[sl]*z for q,z in [(-.6,-.6),(-1,0),(-.45,.8),(0,1),(0,1),(.45,.8),(1,0),(.6,-.6),(0,-1)]],0)).reshape(-1,3)); i=j
    # ---------------------------------------------------------------- belt
def hull2(q,off=0.,step=.004,smooth=2.):
    h=q[ConvexHull(q).vertices]; h=np.vstack([h,h[:1]]); r,_=resample(h,step); r=r[:-1]; r=np.stack([gaussian_filter1d(r[:,k],smooth,mode="wrap") for k in (0,1)],-1); n=np.roll(r,-1,0)-np.roll(r,1,0); n=unit(np.stack([n[:,1],-n[:,0]],-1)); n*=np.sign((n*(r-r.mean(0))).sum()); return r+n*off,n
def cloud_of(M,words,n=250000):
    """points spread over the meshes whose names contain one of the words"""
    P=[]
    for nd in M.j["nodes"]:
        if "mesh" in nd and "skin" in nd:
            for p in M.j["meshes"][nd["mesh"]]["primitives"]:
                nm=(nd.get("name","")+" "+(M.j["materials"][p["material"]].get("name","") if "material" in p else "")).lower()
                if any(w in nm for w in words) and not any(w in nm for w in ("teeth","gum","skin","surface")): v=M.acc(p["attributes"]["POSITION"]).astype(float); t=M.acc(p["indices"]).reshape(-1,3).astype(int); P.append((v,t))
    if not P: return None
    o=np.cumsum([0]+[len(v) for v,_ in P]); V=np.concatenate([v for v,_ in P]); T=np.concatenate([t+k for (_,t),k in zip(P,o)]); a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; f=np.cross(b-a,c-a); ar=np.linalg.norm(f,axis=1); r=np.random.default_rng(2); k=r.choice(len(T),n,p=ar/ar.sum()); u=r.random((n,2)); g=u.sum(1)>1; u[g]=1-u[g]; return a[k]+(b-a)[k]*u[:,:1]+(c-a)[k]*u[:,1:],unit(f[k])
def cloth_weights(M,p,Q,words,k=24):
    """the weights of the cloth right under Q: what lies on cloth moves with it. None if there is none"""
    V=[];W=[]
    for nd in M.j["nodes"]:
        if "mesh" in nd and "skin" in nd:
            for q in M.j["meshes"][nd["mesh"]]["primitives"]:
                nm=(nd.get("name","")+" "+(M.j["materials"][q["material"]].get("name","") if "material" in q else "")).lower()
                if any(w in nm for w in words) and not any(w in nm for w in ("teeth","button","seams","gum","skin","surface")):
                    a=q["attributes"]; v=M.acc(a["POSITION"]).astype(float); j=M.acc(a["JOINTS_0"]).astype(int); w=M.acc(a["WEIGHTS_0"]).astype(float); D=np.zeros((len(v),p.B.nb),np.float32)
                    for b in range(j.shape[1]): np.add.at(D,(np.arange(len(v)),j[:,b]),w[:,b])
                    V.append(v); W.append(D)
    if not V: return None
    V,W=np.concatenate(V),np.concatenate(W); d,i=cKDTree(V).query(Q,k=k); g=1/(d+.006); R=(W[i]*g[...,None]).sum(1); return R/R.sum(1,keepdims=True)
def near_weights(p,Q,only,k=8,blur=0.):
    """weights of the skin next to Q, only bones of the given regions"""
    B=p.B; ok=np.array([r in only or r.split("_")[0] in only for r in B.reg]); w=B.W*ok[B.J]; i=np.where(w.sum(1)>.4)[0]; t=cKDTree(B.V[i]); d,j=t.query(Q,k=k); j=i[j.reshape(len(Q),-1)]; g=1/(d.reshape(len(Q),-1)+.004); W=np.zeros((len(Q),B.nb)); 
    for a in range(j.shape[1]):
        for b in range(B.W.shape[1]): np.add.at(W,(np.arange(len(Q)),B.J[j[:,a],b]),w[j[:,a],b]*g[:,a])
    return W/W.sum(1,keepdims=True)
def belt(G,M,p,c):
    m=G.mesh("belt"); lea=c.get("style","webbing")=="leather"; wd=c.get("width",.034 if lea else .042); th=.0032 if lea else .0030; hip=(p.P["thigh_l"][1]+p.P["thigh_r"][1])/2; B=p.B
    S=B.S[(B.arms<.3)]; tr=cloud_of(M,["trouser","jean","field","denim","twill","pants"]) if c.get("over","auto")=="auto" else None; y0=c.get("height",hip*1.075 if tr is None else float(np.percentile(tr[0][:,1],99.95))-.0225); tilt=c.get("tilt",.030 if tr is None else 0.); off=c.get("off",.0012 if tr is not None else .0125); zc=(S if tr is None else tr[0]); zc=zc[np.abs(zc[:,1]-y0)<.02][:,2]; z0=(np.percentile(zc,1)+np.percentile(zc,99))/2
    def ring(dy):
        yy=lambda q:q[:,1]-(y0+dy-tilt*(q[:,2]-z0)/.12*.5); q=S[np.abs(yy(S))<.005][:,[0,2]]; o=off
        if tr is not None:
            r=tr[0][np.abs(yy(tr[0]))<.007][:,[0,2]]
            if len(r)>60:   # belt loops stand off the band: narrow things are filed away before the tape goes round
                c_=np.array([(np.percentile(r[:,j],1)+np.percentile(r[:,j],99))/2 for j in (0,1)]); d=r-c_; k=(np.arctan2(*d.T)%TAU/TAU*360).astype(int)%360; R_=np.full(360,np.nan); np.fmax.at(R_,k,np.hypot(*d.T)); g=np.isfinite(R_); R_=np.interp(np.arange(360),np.where(g)[0],R_[g],period=360); R_=gaussian_filter1d(grey_opening(R_,17,mode="wrap"),2.,mode="wrap"); a_=(np.arange(360)+.5)/360*TAU; r=c_+R_[:,None]*np.stack([np.sin(a_),np.cos(a_)],-1); q=r
            o=off if len(r)>=200 else .0125
        r,n=hull2(q,o,.004,4.); return r,n
    sh=cloud_of(M,["tee","shirt","jumper","jersey","knit"])
    if sh is not None and not c.get("force"):
        q=sh[0]; q=q[(np.abs(q[:,1]-y0)<.015)&(np.abs(q[:,0])<.05)&(q[:,2]>z0)]
        if len(q)>40 and tr is not None and np.median(q[:,2])>np.percentile(tr[0][(np.abs(tr[0][:,1]-y0)<.015)&(np.abs(tr[0][:,0])<.05)][:,2],60)-.002: print("  belt NOT made: the shirt hangs over it (tuck the shirt in, or write \"force\": true)"); G.M.pop("belt"); return None
    r1,n1=ring(wd*.36); r2,n2=ring(-wd*.36); cen=(r1.mean(0)+r2.mean(0))/2; N=126 if lea else 128; a=np.linspace(0,TAU,N,endpoint=False)
    def pol(r): d=r-cen; t=np.arctan2(d[:,0],d[:,1])%TAU; o=np.argsort(t); return np.interp(a,np.r_[t[o]-TAU,t[o],t[o]+TAU],np.tile(np.hypot(*d.T)[o],3))
    A,Bt=pol(r1),pol(r2); mk=lambda R:np.stack([cen[0]+R*np.sin(a),0*a,cen[1]+R*np.cos(a)],-1); Pt,Pb=mk(A),mk(Bt)
    for q,dy in ((Pt,wd*.36),(Pb,-wd*.36)): q[:,1]=y0+dy-tilt*(q[:,2]-z0)/.12*.5
    P=(Pt+Pb)/2; up=unit(Pt-Pb); nn=np.cross(up,np.roll(P,-1,0)-np.roll(P,1,0)); nn=unit(nn*np.sign((nn*(P-P.mean(0))).sum())); cl=lambda X:np.vstack([X,X[:1]]); L=np.linalg.norm(np.diff(cl(P),axis=0),axis=1).sum(); rect=G.lea if lea else G.web; seg=.205 if lea else .256; seg=L/round(L/seg)*1.0001
    G.band(m,cl(P),cl(nn),cl(up),wd,th,rect,seg); f=P[0]; X=unit(P[1]-P[-1]); X=X*np.sign(X[0]); U=up[0]; Z=nn[0]
    # the free end lies over the belt on his left, behind the buckle
    k=np.arange(0,18 if lea else 13); sg=1 if P[3,0]>P[0,0] else -1; ii=(k*sg)%N; lf=.0036+.0004*np.sin(k*.9)+(k/len(k))**3*.0025; G.band(m,P[ii]+nn[ii]*(th*.9+lf*.25)[:,None],nn[ii],up[ii],(np.interp(k,[0,k[-1]-1,k[-1]],[wd*.97,wd*.97,wd*.45]) if lea else np.where(k==k[-1],wd*.86,wd*.97)),th*.85,rect,seg,start=.03,C=1.04)
    R=f; c0=f+Z*(th*2+.0012)
    if lea:   # frame buckle with a tongue, holes, a loop
        hw,hh=.0235,wd/2+.0075; t=np.linspace(0,TAU,37); q=np.stack([np.sign(np.cos(t))*np.abs(np.cos(t))**.42*hw,np.sign(np.sin(t))*np.abs(np.sin(t))**.42*hh],-1); path=c0+q[:,:1]*X+q[:,1:]*U+Z*(.0015-.10*(q[:,:1]/hw)**2*.012); s_=G.steel; a8=np.linspace(0,TAU,8); d=unit(np.roll(path[:-1],-1,0)-np.roll(path[:-1],1,0)); d=np.vstack([d,d[:1]]); b=unit(np.cross(d,Z)); T=path[:,None]+(np.cos(a8)*.0026)[None,:,None]*b[:,None]+(np.sin(a8)*.0019)[None,:,None]*Z; uv=np.stack(np.meshgrid(np.linspace(s_[1],s_[3],8),np.linspace(s_[0],s_[2],37))[::-1],-1); m.grid(T,uv,T-path[:,None],R=R,wrap=True)
        t=np.linspace(0,1,7); pr=c0+X*(-hw+.001+t*(2*hw+.001))[:,None]+Z*(.0030+.0022*np.sin(np.pi*t))[:,None]; tube(m,pr,np.interp(t,[0,1],[.0021,.0015]),.0015,np.tile(Z,(7,1)),G.steel,step=.06,seg=6,R=R)
        for j in (6,7,8,9,10,11): i=(j*sg)%N; G.lathe(m,P[i]+nn[i]*(th*2+.0011),nn[i],X,[(.0021,.0),(.0001,.0001)],G.black,8,cap=True)
        i=(4*sg)%N; e=wd/2+.0022; lp=np.array([(-e,.0),(-e,.0075),(e,.0075),(e,0)]); Q=np.stack([[P[i]+up[i]*u+nn[i]*v+X*x for x in (-.0050,.0050)] for u,v in lp]); m.grid(Q,np.stack(np.meshgrid(np.linspace(rect[0],rect[0]+.03,2),np.linspace(rect[1],rect[3],4)),-1),Q-P[i],R=P[i],C=.9)
    else:   # plate buckle: a bowed box with worn edges, and a metal tip on the free end
        def plate(c1,hw,hh,h,rad,rect,R,bow=.0):
            t=np.linspace(0,TAU,41)[:-1]; q=np.stack([np.clip(np.cos(t)*9,-1,1)*(hw-rad)+rad*np.cos(t),np.clip(np.sin(t)*9,-1,1)*(hh-rad)+rad*np.sin(t)],-1); q=np.vstack([q,q[:1]]); G_=[];U_=[];O=[]; x0,y0,x1,y1=rect
            for sc,z,o in ((1,0,(1,0)),(1,h*.80,(1,.2)),(.975,h*.95,(.6,.8)),(.93,h,(.1,1)),(.0,h*1.0,(0,1))): r=q*np.array([1-(1-sc)*(hh/hw if sc>0 else 1),sc]) if sc>0 else q*0; G_.append(c1+r[:,:1]*X+r[:,1:]*U+Z*(z-bow*(r[:,:1]/hw)**2)); U_.append(np.stack([x0+(x1-x0)*(.5+.5*r[:,0]/hw*(.95 if z>h*.5 else .90)),y0+(y1-y0)*(.5+.5*r[:,1]/hh*(.95 if z>h*.5 else .90))],-1)); O.append(r[:,:1]/hw*X*o[0]+r[:,1:]/hh*U*o[0]+Z*(o[1]+.05))
            m.grid(G_,np.array(U_),np.array(O),R=R,wrap=True)
        plate(c0-Z*(th*2+.0005),.0275,wd/2+.0032,th*2+.0050,.0045,G.buck,R,.0022); i=ii[-1]; X0,U0,Z0=X,U,Z; X=unit(P[(i+sg)%N]-P[(i-sg)%N]); U=up[i]; Z=nn[i]; plate(P[i]+Z*(th+.0006)+Z*lf[-1]*.25,.0085,wd/2+.0004,th*.85+.0014,.0012,G.dark,P[i]); X,U,Z=X0,U0,Z0
    print(f"  belt: height {y0:.3f} m, round {L*100:.0f} cm, {'over the trousers' if tr is not None else 'measured on the skin + %.1f mm'%(off*1000)}"); R_=m.done()["R"]; w=cloth_weights(M,p,R_,["trouser","jean","denim","pants"],40) if tr is not None else None; return w if w is not None else near_weights(p,R_,("hips","spine"),24)
# ------------------------------------------------------------------ wrist
def wrist(p,q,dist,width):
    """place, directions and outline of the wrist dist metres above the hand joint"""
    B=p.B; h,e=p.P["hand"+q],p.P["fore"+q]; ax=unit(e-h); f={k:None for k in("index","little","pinky","thumb")}
    for i,n in enumerate(B.names):
        l=n.lower(); sd=(q=="_l" and ("left" in l or l.endswith("_l"))) or (q=="_r" and ("right" in l or l.endswith("_r")))
        for k in f:
            if sd and k in l and f[k] is None: f[k]=p.B_joint(i)
    b=f["little"] if f["little"] is not None else f["pinky"]; r=unit((f["index"]-b)) if f["index"] is not None and b is not None else np.array([0,0,1.]); r=unit(r-ax*(r@ax)); do=np.cross(r,-ax)*(1 if q=="_l" else -1); do=unit(do); A=B.S[(B.sg["arm"+q]>.6)]
    for s_ in (0,-.01,-.02,.01,-.03,.02,.04,.06):   # no skin there (old sleeves)? the nearest place that has some
        c=h+ax*(dist+s_); d=(A-c)@ax; S=A[(np.abs(d)<width*.25)&(np.linalg.norm(A-c,axis=1)<.07)]; g=np.unique((np.arctan2((S-c)@r,(S-c)@do)//.6)) if len(S) else []
        if len(S)>60 and len(g)>8: break
    else: raise SystemExit("no skin at the wrist: put watch and bracelet on before long sleeves take the skin away")
    if s_: print(f"  wrist: skin found only {(dist+s_)*1000:.0f} mm above the hand joint")
    w=near_weights(p,c[None]+do*.02,("fore"+q,"hand"+q,"arm"+q),60)[0]; return c,ax,r,do,np.stack([(S-c)@r,(S-c)@do],-1),w
def watch(G,M,p,c):
    m=G.mesh("watch"); q="_"+c.get("side","l")[0]; R0=c.get("size",.042)/2; k=R0/.022; wd=.0215*k; C,ax,r,do,S,w=wrist(p,q,c.get("up",.045),.030*k); hl,n=hull2(S,.0010,.002,2.); cx=float(np.mean(hl[hl[:,1]>np.percentile(hl[:,1],80)][:,0])); top=float(S[np.abs(S[:,0]-cx)<R0*.8][:,1].max())+.0007
    O=C+r*cx+do*top; E1=ax; sgn=1.; e_r=r; lx=R0+.0052*k; H=.0125*k   # 12 o'clock looks to the elbow side of the strap: across the arm
    twelve=e_r if c.get("twelve","thumb")=="thumb" else -e_r; three=np.cross(twelve,do); mod=lambda a:.012*np.abs(np.sin(a*15))**.6-.006
    ST=G.dark if c.get("metal","dark")=="dark" else G.steel; lt=lambda pr,rc,n=40,**kw:G.lathe(m,O,do,twelve,[(a*k,b*k) for a,b in pr],rc,n,R=O,**kw)
    lt([(.0170,0),(.0200,.0008),(.0214,.0022),(.0216,.0070),(.0208,.0080)],ST); lt([(.0208,.0079),(.0221,.0083),(.0222,.0098),(.0214,.0110)],ST,60,mod=mod); lt([(.0214,.0110),(.0186,.0118),(.0176,.0117)],G.bez,40,cap=True); lt([(.0176,.0117),(.0172,.0098)],G.black,40)
    lt([(.0174,.0098),(.0001,.0098)],G.face,40,polar=.0174*k,cap=True)
    for h,(l,w_,z,rc) in dict(h=(.0088,.00085,.0101,G.lume),m=(.0138,.00065,.0104,G.lume),s=(.0150,.00022,.0107,G.tip)).items():
        a=np.radians(dict(h=305,m=54,s=192)[h]); dr=twelve*np.cos(a)+np.cross(twelve,do)*np.sin(a); sd=np.cross(dr,do); G.box(m,O+do*z*k+dr*(l*.5-.0012)*k,dr*(l*.5+.0012)*k,sd*w_*k,do*.00012*k,rc,R=O,bev=.05)
        if h!="s": G.box(m,O+do*(z-.0001)*k+dr*(l*.5-.0012)*k,dr*(l*.5+.0016)*k,sd*(w_+.0003)*k,do*.00010*k,G.steel,R=O,bev=.05)
    lt([(.0012,.0100),(.0012,.0110),(.0001,.0111)],G.steel,10)
    cr=O+three*(.0216+.0016)*k+do*.0050*k; G.lathe(m,cr,three,do,[(.0026*k,-.0016*k),(.0031*k,-.0004*k),(.0031*k,.0022*k),(.0024*k,.0029*k),(.0001,.0030*k)],ST,20,R=O,mod=lambda a:.05*np.sign(np.sin(a*10)))
    for s_ in (-1,1): G.box(m,O+three*.0218*k+do*.0044*k+twelve*s_*.0052*k,three*.0022*k,twelve*.0019*k,do*.0026*k,ST,R=O,bev=.2)
    for s1 in (-1,1):
        for s2 in (-1,1): G.box(m,O+twelve*s1*(R0+.0010*k)+three*s2*(wd/2+.0014*k)+do*(.0040*k-.0012),twelve*.0052*k,three*.0016*k,do*.0036*k-twelve*s1*.0004,ST,R=O,taper=(.75,.8),bev=.18)
    # strap: runs from lug to lug round the wrist, lies on the skin
    pins=np.array([[cx+s_*(R0+.0040*k),top+.0026*k] for s_ in (-1,1)]); u=np.vstack([hl,pins+np.array([[0,.0002],[0,.0002]])]); st,sn=hull2(u,.0002,.0016,2.2); i0=np.argmin(np.linalg.norm(st-pins[1],axis=1)); st=np.roll(st,-i0,0); sn=np.roll(sn,-i0,0); i1=np.argmin(np.linalg.norm(st-pins[0],axis=1)); alt=len(st)-i1
    if st[max(1,i1//2),1]>0: st,sn=st[::-1],sn[::-1]; st=np.roll(st,1,0); sn=np.roll(sn,1,0); i1=np.argmin(np.linalg.norm(st-pins[0],axis=1))
    st,sn=st[:i1+1],sn[:i1+1]; j=np.unique(np.round(np.linspace(3,len(st)-4,40)).astype(int)); st,sn=st[j],sn[j]; e0=[[pins[1]-[.0040*k,-.0004],pins[1]],[pins[0],pins[0]-[-.0040*k,-.0004]]]; st=np.vstack([e0[0],st,e0[1]]); sn=np.vstack([[0,1],unit(sn[0]+[0,1]),sn,unit(sn[-1]+[0,1]),[0,1]]); j=np.arange(len(st)); P=C+st[:,:1]*r+st[:,1:]*do; N=sn[:,:1]*r+sn[:,1:]*do; up=np.tile(ax,(len(j),1)); G.band(m,P,N,up,wd*.96,.0021,G.strap,.160,R=O); L=len(j); k0=int(L*.40); kk=np.arange(k0,int(L*.80)); G.band(m,P[kk]+N[kk]*.0023,N[kk],up[kk],np.where(kk==kk[-1],wd*.7,wd*.94),.0019,G.strap,.160,R=O,start=.02,C=1.06)
    b=P[k0]+N[k0]*.0032; T=unit(P[k0+1]-P[k0-1]); A=ax; t=np.linspace(0,TAU,25); qx=np.sign(np.cos(t))*np.abs(np.cos(t))**.4*.0068*k; qy=np.sign(np.sin(t))*np.abs(np.sin(t))**.4*(wd/2+.0022); path=b+qx[:,None]*T+qy[:,None]*A; d=unit(np.gradient(path[:-1],axis=0)); d=np.vstack([d,d[:1]]); bb=unit(np.cross(d,N[k0])); a6=np.linspace(0,TAU,7); Q=path[:,None]+(np.cos(a6)*.0012)[None,:,None]*bb[:,None]+(np.sin(a6)*.0010)[None,:,None]*N[k0]; m.grid(Q,np.stack(np.meshgrid(np.linspace(ST[1],ST[3],7),np.linspace(ST[0],ST[2],25))[::-1],-1),Q-path[:,None],R=O,wrap=True); tube(m,np.stack([b-T*.0062*k+N[k0]*.0004,b+N[k0]*.0014,b+T*.0068*k+N[k0]*.0010]),.0010,.0008,np.tile(N[k0],(3,1)),ST,step=.05,seg=5,R=O)
    for f in (.47,.56): i=int(L*f); e=wd/2+.0002; lp=[(-e,.0004),(-e+.0004,.0046),(e-.0004,.0046),(e,.0004)]; Q=np.stack([[P[i]+ax*u_+N[i]*v_+unit(P[i+1]-P[i-1])*x for x in (-.0021,.0021)] for u_,v_ in lp]); m.grid(Q,np.stack(np.meshgrid(np.linspace(G.strap[0],G.strap[0]+.02,2),np.linspace(G.strap[1],G.strap[3],4)),-1),Q-P[i],R=O,C=.8)
    g=G.mesh("watch_glass"); a=np.linspace(0,TAU,33); rr=np.array([.0177,.0174,.0120,.0060,.0001])*k; hh=np.array([.0116,.0121,.0126,.0128,.0129])*k; g.grid([O+do*z+x*(np.cos(a)[:,None]*twelve+np.sin(a)[:,None]*three) for x,z in zip(rr,hh)],np.zeros((5,33,2)),do,R=O,wrap=True)
    print(f"  watch: {R0*2000:.0f} mm, {q[1]}. wrist, back of the case {(top-hl[:,1].max())*1000+.6:.1f} mm off the bone"); W=lambda n:np.tile(w,(n,1)); return W(len(m.done()["V"])),W(len(g.done()["V"]))
def bracelet(G,M,p,c):
    m=G.mesh("bracelet"); q="_"+c.get("side","r")[0]; C,ax,r,do,S,w=wrist(p,q,c.get("up",.030),.012)
    for j,(o,t) in enumerate(((.0016,.10),(.0019,-.07))):
        h,n=hull2(S,o+.0008,.0045,2.5); h=np.vstack([h,h[:1]]); n=np.vstack([n,n[:1]]); z=(j-.5)*.0040+.0010*np.sin(np.linspace(0,TAU,len(h))*2+j)+h[:,1]*t; P=C+h[:,:1]*r+h[:,1:]*do+ax*z[:,None]; N=n[:,:1]*r+n[:,1:]*do; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; hf=len(P)//2
        for sl in (slice(0,hf+1),slice(hf,None)): tube(m,P[sl],.0016,.0014,N[sl],G.cord,step=.102,seg=6,ends=False)
        if j==0: i=np.argmax(h[:-1,1]+.6*h[:-1,0]); tn=unit(P[i+1]-P[i-1]); G.lathe(m,P[i],tn,N[i],[(.0016,-.0034),(.0027,-.0030),(.0030,0.),(.0027,.0030),(.0016,.0034)],G.steel,12,R=P[i])
    print("  bracelet:",q[1],"wrist"); return near_weights(p,m.done()["R"],("fore"+q,"hand"+q),24)
# ------------------------------------------------------------------ tags
def tags(G,M,p,c):
    m=G.mesh("tags"); B=p.B; cl=cloud_of(M,["tee","shirt","jumper","jersey","knit"]) if c.get("over","auto")=="auto" else None; a,b,cc=[B.V[B.T[:,k]] for k in range(3)]; f=np.cross(b-a,cc-a); ar=np.linalg.norm(f,axis=1); r=np.random.default_rng(3); k=r.choice(len(ar),260000,p=ar/ar.sum()); u=r.random((len(k),2)); g=u.sum(1)>1; u[g]=1-u[g]; Q=a[k]+(b-a)[k]*u[:,:1]+(cc-a)[k]*u[:,1:]; nq=unit(f[k]); nk=p.P["neck"]; hd=p.P["head"]; box=lambda X:(X[:,1]>nk[1]-.36)&(X[:,1]<hd[1]+.03)&(np.abs(X[:,0])<.20); skin_off=0. if cl is not None else c.get("off",0.)
    arms=B.sg["arm_l"]; i=box(Q); Q,nq=Q[i]+nq[i]*skin_off,nq[i]
    if cl is not None: j=box(cl[0]); Q=np.vstack([Q,cl[0][j]]); nq=np.vstack([nq,cl[1][j]])
    if ((np.abs(Q[:,0])<.06)&(Q[:,1]<nk[1]-.10)&(Q[:,2]>0)).sum()<200: raise SystemExit("no skin and no shirt on the chest: the tags need something to lie on")
    T=cKDTree(Q)
    def hang_(Ln):
        n=96; t=np.linspace(0,TAU,n,endpoint=False); y1=nk[1]+.28*(hd[1]-nk[1]); ring=np.abs(Q[:,1]-y1)<.02; cz=np.median(Q[ring][:,2]); rad=np.percentile(np.hypot(Q[ring][:,0],Q[ring][:,2]-cz)[np.abs(Q[ring][:,0])<.10],90)+.012; X=np.stack([rad*np.sin(t),y1+0*t+.02*np.cos(t+np.pi)*0,cz+rad*np.cos(t)],-1); l=Ln/n; V=np.zeros_like(X); rb=.0016; l0=np.linalg.norm(X[1]-X[0]); hv=np.ones(n); hv[0]=60.
        for it in range(700):
            ll=lerp(l0,l,min(1,it/120)); V[:,1]-=9.8*.0042; V*=.93; Y=X+V*.0042
            for _ in range(10):
                for o in (0,1):
                    i=np.arange(o,n,2); j=(i+1)%n; d=Y[j]-Y[i]; e=np.linalg.norm(d,axis=1,keepdims=True)+1e-9; w1,w2=1/hv[i][:,None],1/hv[j][:,None]; d*=(e-ll)/e/(w1+w2); Y[i]+=d*w1; Y[j]-=d*w2
            d,ix=T.query(Y,k=6); dd=((Y[:,None]-Q[ix])*nq[ix]).sum(-1); nm=unit(nq[ix].mean(1)); pen=rb-np.median(dd,1); Y=Y+nm*np.clip(pen,0,.02)[:,None]*(np.abs(pen)<.05)[:,None]; V=(Y-X)/.0042; V*=np.minimum(1,1.2/np.maximum(np.linalg.norm(V,axis=1,keepdims=True),1e-6)); V=np.where((pen>0)[:,None],V*.92,V); X=Y
        return X
    goal=nk[1]-c.get("drop",.175); Ln=c.get("length",.74); X=hang_(Ln)
    for _ in range(3):
        if "length" in c or X[:,1].min()<goal+.012: break
        Ln+=min(1.7*(X[:,1].min()-goal),.20); X=hang_(Ln)
    X=np.stack([gaussian_filter1d(X[:,k],1.0,mode="wrap") for k in range(3)],-1); lowi=np.argmin(X[:,1]); X=np.roll(X,-lowi,0); Lr=np.linalg.norm(np.diff(np.vstack([X,X[:1]]),axis=0),axis=1).sum(); R,_=resample(np.vstack([X,X[:1]]),max(.0036,Lr/198)); R=R[:-1]
    ph=(1+5**.5)/2; iv=unit(np.array([(-1,ph,0),(1,ph,0),(-1,-ph,0),(1,-ph,0),(0,-1,ph),(0,1,ph),(0,-1,-ph),(0,1,-ph),(ph,0,-1),(ph,0,1),(-ph,0,-1),(-ph,0,1)],float)); it_=np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]); st=G.steel; uv=np.stack([lerp(st[0],st[2],.5+.4*iv[:,0]),lerp(st[1],st[3],.5+.4*iv[:,1])],-1)
    for q in R: m.add(q+iv*.00135,it_,iv,uv,1.,q)
    # two plates, one half over the other, flat on what lies under them
    low=X[0]; hang=np.array([0,-1.,0])
    for j,(ang,lift,dy) in enumerate(((-9,.0011,-.001),(13,.0031,.0015))):
        hw,hl=.0143,.0250; pos=low+hang*(hl-.0015+dy); 
        for _ in range(3): ix=T.query(pos,k=900)[1]; nm=unit(nq[ix].mean(0)); dwn=unit(hang-nm*(hang@nm)); pos=low+dwn*(hl-.0015+dy); h=np.percentile(((Q[ix]-pos)*nm).sum(-1)[np.linalg.norm(Q[ix]-pos-((Q[ix]-pos)*nm).sum(-1,keepdims=True)*nm,axis=1)<.022],96); pos=pos+nm*(h+lift)
        an=np.radians(ang); X_=np.cross(dwn,nm); dn=dwn*np.cos(an)+X_*np.sin(an); sx=np.cross(dn,nm); pos=low+nm*((pos-low)@nm)+dn*(hl-.0022+dy); t=np.linspace(0,TAU,33); rd=.0130; q=np.stack([np.sign(np.cos(t))*(hl-rd)*(np.abs(np.cos(t))>1e-9)+rd*np.cos(t),(hw/rd)*rd*np.sin(t)],-1); tg=G.tag; P=[];U=[];O=[]
        for sc,z,o in ((.0,-.0004,-1),(.985,-.0005,-1),(1.,0,0),(.985,.0006,1),(.90,.0009,1),(.80,.0004,1),(0.,.0004,1)): e=q*sc; P.append(pos+e[:,:1]*dn+e[:,1:]*sx+nm*z); U.append(np.stack([lerp(tg[0],tg[2],.5+.5*e[:,0]/.026),lerp(tg[1],tg[3],.5+.5*e[:,1]/.0155)],-1)); O.append(nm*o+(e[:,:1]*dn+e[:,1:]*sx)/hl*(1-abs(o)+.05))
        P,U,O=map(np.array,(P,U,O)); m.grid(P[:3],U[:3],-nm,R=pos,wrap=True); m.grid(P[2:],U[2:],O[2:]+nm*.3,R=pos,wrap=True); G.lathe(m,pos-dn*(hl-.0045)+nm*.0010,nm,dn,[(.0019,0),(.0001,.0001)],G.black,10,R=pos,cap=True); rg=pos-dn*(hl-.0022); a=np.linspace(0,TAU,13); pr=rg+(np.cos(a)[:,None]*dn+np.sin(a)[:,None]*nm)*.0030+nm*.0002; tube(m,pr,.0005,.0005,np.tile(sx,(13,1)),G.steel,step=.03,seg=4,R=pos,ends=False)
    print(f"  tags: chain {Ln*100:.0f} cm, {len(R)} balls, lowest {low[1]-.05:.3f} m, {'over the shirt' if cl is not None else 'on the skin'}"); R_=m.done()["R"]; w1=near_weights(p,R_,("hips","spine","neck","clav"),40); w=cloth_weights(M,p,R_,["tee","shirt","jumper","jersey","knit"],40) if cl is not None else None; h=sm(nk[1]-.03,nk[1]+.01,R_[:,1])[:,None]; return w1 if w is None else w*(1-h)+w1*h
def make(M,p,c):
    import cobbler as CB; p.B_joint=lambda i:M.bind[i][:3,3]; look={}; [look.update(c[k].get("look",{})) for k in("belt","watch","tags","bracelet") if k in c]; G=Gear(look); W={}
    for n,f in (("belt",belt),("watch",watch),("tags",tags),("bracelet",bracelet)):
        if n in c:
            r=f(G,M,p,c[n])
            if n=="watch": W["watch"],W["watch_glass"]=r
            elif r is not None: W[n]=r
    pics=G.S.pictures(); mat=None
    for n,w in W.items():
        a=G.M[n].done(); J,ww=CB.bones(p,{i:w[:,i] for i in range(w.shape[1]) if w[:,i].max()>.002}); d=dict(V=a["V"],N=a["N"],U=a["U"],C=a["C"],T=a["T"],J=J,W=ww)
        if n=="watch_glass": CB.add(M,n,[d],None); continue
        mat=CB.add(M,n,[d],pics,mat=mat)
