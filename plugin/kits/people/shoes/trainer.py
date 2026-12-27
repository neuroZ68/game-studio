"""trainer.py - worn low canvas shoes with a rubber band round the sole, in the standard size (upper 300 mm)"""
import numpy as np
from kit import *; from last import *
import boot as BO, boot_paint as BP
from boot import Boot, softmin, bump, PX
from boot_paint import nz, ridged, Layers, shade_from, leather, suede, weave, scratches
TRAINER=dict(L=.300,t0=.205,r0=.125,r1=.020,p=2.45,q=2.25,r=2.35,k=.012,
 feather=([0,.06,.12,.20,.25,.30],[.0200,.0200,.0190,.0185,.0195,.0235]),
 instep=([0,.09,.115,.14,.17,.20,.23,.26,.30],[.102,.102,.097,.0835,.0670,.0535,.0455,.0410,.0375]),
 outer=([0,.03,.06,.12,.16,.195,.22,.26,.30],[.034,.0345,.035,.0395,.0465,.0505,.0500,.0465,.0415]),
 inner=([0,.03,.06,.12,.16,.195,.22,.26,.30],[.033,.0335,.034,.0340,.0405,.0470,.0490,.0490,.0480]),
 back=([0,.020,.050,.075,.095,.13,.24],[.0015,0,-.0030,.0005,.0030,.0060,.0080]),
 front=([0,.08,.11,.13,.24],[.126,.125,.120,.115,.112]),
 half=([0,.020,.050,.075,.095,.13,.24],[.0330,.0335,.0365,.0355,.0350,.0350,.0360]),
 rings=[("toe",.3010,.0240,.262,.0190),("a",.297,.043,.254,.018),("b",.281,.0575,.243,.0175),("c",.258,.0620,.227,.0175),("cap",.236,.0645,.209,.017),("ball",.208,.0695,.185,.017),("d",.177,.0810,.150,.0175),("e",.155,.0935,.110,.018),("f",.142,.1020,.066,.0185),("g",.1340,.1080,.024,.0185),("heel",.1290,.1120,.0,.0165),("h",.1235,.1180,-.002,.058),("top",.1180,.1270,.0010,.1000),("over",.1100,.1560,.0060,.142)])
LOOK=dict(canvas=[.430,.225,.180],suede=[.310,.170,.140],leather=[.50,.46,.40],edge=[.33,.18,.145],collar=[.42,.21,.165],lining=[.62,.58,.50],lace=[.80,.765,.69],thread=[.78,.72,.62],band=[.800,.770,.700],line=[.40,.17,.14],under=[.50,.345,.205],sole=[.50,.345,.205],mid=[.8,.77,.7],metal=[.62,.60,.56],dust=[.47,.405,.32],tip=[.70,.67,.60],wear=1.,dirt=1.25,bow="bow")
class Trainer(Boot):
    LOOK=LOOK; FORM=TRAINER; VT=.350; RA=.0040; RB=.0012; EY=.0085; ROLL=.0028
    @property
    def VK(s): return s.L.kv["top"]-.030
    def eyelets(s): return np.linspace(s.vt+.022,s.L.kv["top"]-.062,6),np.zeros(0)
    def gap(s,v): return .0090+.0050*sm(s.vt,s.vt+.06,v)+.0040*sm(s.vt+.06,s.vc,v)
    def topline(s):
        """for every place round the ring: how far up the cloth goes"""
        if hasattr(s,"vtop"): return
        L=s.L; yt=np.interp(L.P[...,2],[-.004,.010,.028,.050,.070,.092,.108,.122],[.1000,.0975,.0885,.0815,.0815,.0920,.1080,.1260]); f=(L.P[...,1]-yt)<0; f[L.v<L.kv["f"]]=True; k=L.nv-1-np.argmax(f[::-1],0); vt=np.minimum(L.v[k],s.vc); vt[np.abs(L.u)<.16]=s.vc; vt=gaussian_filter1d(vt,5,mode="nearest"); s.vtop=lambda u:np.interp(u,L.u,vt)
    def big(s,P,X,V):
        n=noise3(P*24,4); u=np.abs(X); h=.0008*fbm(P*20,2,1); fade=sm(.095,.060,u)
        for vk,a,w in ((.222,.0012,.0065),(.247,.0021,.0070),(.273,.0019,.0070),(.300,.0011,.0065)): z=V-vk+.008*n-.012*(u/.07)**2; h=h-a*(.55+.5*noise3(P*15+vk*40,1))*np.exp(-(z/w)**2)*fade+a*.45*np.exp(-((z-1.9*w)/w)**2)*fade
        for vk,a in ((.56,.0011),(.62,.0014)): z=V-vk+.012*n; h=h-a*np.exp(-(z/.010)**2)*sm(.018,.045,u)*sm(.120,.075,u)
        return h
    def upper(s):
        L,M,cv=s.L,s.M,s.cv; s.topline(); vt,vc=s.vt,s.vc; rows=np.r_[np.linspace(0,.19,9)[:-1],np.linspace(.19,.318,13)[:-1],np.linspace(.318,vt,3)[:-1],np.linspace(vt,.60,11)[:-1],np.linspace(.60,vc,14)]; it=int(np.argmin(np.abs(rows-vt))); nc,ns=6,21; t=np.linspace(0,1,ns)[1:]; X=[];V=[]
        v0=.52
        for i,v in enumerate(rows):
            g=float(s.gap(v)) if v>=vt-1e-9 else .0090+.012*sm(vt,vt-.12,v); a,b=np.interp(v,L.v,L.G[0]),np.interp(v,L.v,L.G[1]); tt=t**1.12; x=np.r_[-(g+(a-g)*tt[::-1]),np.linspace(-g,g,nc+1),g+(b-g)*tt]; u=np.where(x<0,x/a,x/b)
            w=np.full(len(x),v) if v<=v0 else v0+(v-v0)*(s.vtop(u)-v0)/(vc-v0); gg=L.girth(w,x); V.append(w); X.append(np.where(np.abs(x)<=g+1e-9,x,u*gg))
        X,V=np.array(X),np.array(V); P,N=L.at(X,V); keep=np.ones((len(rows)-1,X.shape[1]-1),bool); keep[it:,ns-1:ns-1+nc]=False; M.grid(P,cv.uv(X,V),N,N=N,keep=keep)
        r=rows[it:]; g=s.gap(r); Xl=np.r_[-g[::-1],np.linspace(-g[0],g[0],nc+1)[1:-1],g]; Vl=np.r_[r[::-1],np.full(nc-1,vt),r]; dp=.0030+.0028*sm(vc-.06,vc,Vl); A,n=L.at(Xl,Vl,.0002); B,_=L.at(Xl*.985,Vl,-dp); C=L.at(0*Vl,np.clip(Vl+.03,0,1))[0]; o=unit(C-A); x0,y0,x1,y1=s.rcut; q=np.linspace(0,1,len(Xl)); M.grid([A,B],[np.stack([x0+(x1-x0)*q,0*q+y0],-1),np.stack([x0+(x1-x0)*q,0*q+y1],-1)],np.stack([o,o]))
        j=np.r_[np.arange(ns-1+nc,X.shape[1]),np.arange(1,ns)]; Xc,Vc=X[-1,j],V[-1,j]; P0,N0=L.at(Xc,Vc); un=Xc/L.girth(Vc,Xc); dn=lambda d:L.at(un*L.girth(Vc-d,Xc),Vc-d)[0]; up=unit(P0-dn(.020)); rr=s.ROLL; R=[];O=[]
        for f in np.radians([0,50,110,180]): R.append(P0-N0*rr+rr*(N0*np.cos(f)+up*np.sin(f))); O.append(N0*np.cos(f)+up*np.sin(f))
        for d in (.03,.07,.13): p=dn(d); R.append(p-N0*(2*rr+.0006)); O.append(-N0)
        x0,y0,x1,y1=s.rlin; q=np.linspace(0,1,len(Xc)); t=np.array([0,.03,.06,.10,.25,.5,1.]); M.grid(R,np.stack(np.broadcast_arrays(x0+(x1-x0)*q[None],y0+(y1-y0)*t[:,None]),-1),np.stack(O))
        # insole, seen from above
        zz=np.linspace(.004,.200,12); q=np.linspace(-1,1,7); w=np.interp(zz,[0,.004,.02,.06,.12,.2],[.0,.014,.029,.032,.031,.038]); G=np.stack([w[:,None]*q,.0230+.006*np.abs(q)**3+0*zz[:,None],np.repeat(zz[:,None],7,1)],-1); M.grid(G,np.stack([lerp(x0,x1,.1+.3*(q+1)/2)+0*zz[:,None],np.repeat((y0+(y1-y0)*np.linspace(.3,.75,12))[:,None],7,1)],-1),[0,1.,0],C=.75)
    def tongue(s):
        L,M,ct=s.L,s.M,s.ct; v=np.r_[np.linspace(s.vt-.022,.60,11),np.linspace(.60,s.vc,9)[1:],s.vc+.02,s.vc+.035,.940,.950,.958,.965,.970,.9725,.9725,.94,.90,.80,.70]; nf=len(v)-5; q=np.linspace(-1,1,11); P=[];U=[];O=[]
        for i,x in enumerate(v):
            back=i>=nf; e=np.sqrt(np.clip(1-(np.clip((x-.940)/.0326,0,1))**2,0,1)); w=(float(s.gap(x))+.0115)*(.62+.38*e); X=q*w; l=-.0034+(1-np.abs(q)**2.4)*.0016+.020*max(x-s.vc,0); l=l-(.0036 if back else 0); p,n=L.at(X,x,l); P.append(p); U.append(ct.uv(X,x)); O.append(-n if back else n)
        M.grid(P,U,np.stack(O))
    def hard(s):
        L,M=s.L,s.M; k=10; a=np.linspace(0,TAU,k+1); x0,y0,x1,y1=s.rm; s.knobs=[]; hx=s.hole; pts=[(sd*(s.gap(v)+s.EY),v) for v in s.ev for sd in (-1,1)]
        for z,y in ((.142,.050),(.158,.047)): q=np.argmin(((L.P[:,:200]-np.array([-.04,y,z]))**2)[...,1:].sum(-1)); i,j=np.unravel_index(q,(L.nv,200)); pts.append((L.u[j]*L.G[0][i],L.v[i]))
        for X,v in pts:
            p,n=L.at(X,v); e=L.at(X+np.sign(X)*.002,v)[0]-p; e=unit(e-n*(e@n)); f=np.cross(n,e); s.knobs.append(p); C=np.cos(a)[:,None]*e+np.sin(a)[:,None]*f; Q=np.stack([p+n*h+r*C for r,h in ((.0023,.0002),(.0029,.0012),(.0040,.0010),(.0048,.0000))]); O=np.stack([n*q+w*C for q,w in ((.3,-1),(1,-.3),(1,.4),(.2,1))]); M.grid(Q,np.stack(np.meshgrid(np.linspace(x0,x1,k+1),np.linspace(y0,y1,4)),-1),O,R=p,wrap=True)
            V=np.vstack([p+n*.0004,p+n*.0004+.0024*C[:-1]]); i=np.arange(k); T=np.stack([0*i,1+i,1+(i+1)%k],-1); T=T if np.cross(V[1]-V[0],V[2]-V[0])@n>0 else T[:,::-1]; M.add(V,T,np.tile(n,(k+1,1)),np.tile([(hx[0]+hx[2])/2,(hx[1]+hx[3])/2],(k+1,1)),1.,p)
    def clasp(s,c,m,o,y):
        """points o metres outside the upper at height y: the rubber band leans on the cloth"""
        lo=np.full(len(c),-.045); hi=np.full(len(c),.012); yy=np.maximum(y,s.L.yf(c[:,1]))
        for _ in range(26): q=(lo+hi)/2; g=s.L.F(c[:,0]+m[:,0]*q,yy,c[:,1]+m[:,1]*q)>0; hi=np.where(g,q,hi); lo=np.where(g,lo,q)
        q=gaussian_filter1d(np.minimum(lo,.001),1.2,mode="nearest")+o; return np.stack([c[:,0]+m[:,0]*q,y,c[:,1]+m[:,1]*q],-1)
    def sole(s):
        L,M=s.L,s.M; O=L.outline(); O=np.vstack([O,O[:1]]); R,t=resample(O,.0004); n=len(R)-1; R=R[:-1]; nn=np.roll(R,-1,0)-np.roll(R,1,0); nn=unit(np.stack([-nn[:,1],nn[:,0]],-1)); nn*=np.sign((nn*(R-R.mean(0))).sum()); nn=unit(np.stack([gaussian_filter1d(nn[:,k],14,mode="wrap") for k in (0,1)],-1)); s.O,s.On=R,nn
        s.yb=tab([-.02,0,.014,.09,.12,.155,.21,.250,.280,.310],[.0070,.0042,0,0,.0012,0,0,.0024,.0072,.0125]); s.ft=tab([-.02,0,.03,.09,.13,.20,.250,.275,.292,.31],[.0380,.0380,.0365,.0340,.0335,.0340,.0355,.0385,.0415,.0420]); yb,ft=s.yb,s.ft
        i=np.unique(np.r_[np.round(np.linspace(0,n,101)).astype(int),n//2]); j=i%n; c=R[j]; m=nn[j]; side=np.stack([m[:,0],0*m[:,0],m[:,1]],-1); U=np.array([0,1.,0]); X=np.where(i<=n//2,i,n-i)*.0004; s.pxh=.76/2/1300*1.02; s.rs=[(6,1412),(6,1572)]
        prof=[(-.0030,lambda z:ft(z)+.0003,0,U*1.),(.0010,lambda z:ft(z)+.0004,.0030,U*1.+side*.2),(.0026,lambda z:ft(z)-.0008,.0050,side+U*.6),(.0032,lambda z:ft(z)-.0030,.0074,side),(.0034,lambda z:lerp(yb(z),ft(z),.5),.0220,side),(.0032,lambda z:yb(z)+.0045,.0365,side),(.0022,lambda z:yb(z)+.0008,.0405,side-U*.7),(-.0010,yb,.0440,side*.1-U)]
        s.T=[q[2] for q in prof]; P=np.stack([s.clasp(c,m,o,y(c[:,1]+m[:,1]*o)) for o,y,_,_ in prof]); Ou=np.stack([np.broadcast_to(q[3],side.shape) for q in prof]); N=None
        for hs in (0,1): k=np.where(i<=n//2)[0] if hs==0 else np.where(i>=n//2)[0]; u=(X[k]/s.pxh+8)/2048+s.rs[hs][0]/2048; M.grid(P[:,k],np.stack(np.broadcast_arrays(u[None],((s.rs[hs][1]+4+np.array(s.T)/.0440*140)/2048)[:,None]),-1),Ou[:,k])
        off=R+nn*.0006; zz=np.r_[np.linspace(off[:,1].min()+.0004,.016,5),np.linspace(.03,.27,14),np.linspace(.278,off[:,1].max()-.0004,6)]
        def wid(z,o=.0006): q=R+nn*o; f=lambda p:np.interp(z,p[np.argsort(p[:,1]),1],p[np.argsort(p[:,1]),0]); return f(q[:n//2]),f(q[n//2:])
        s.wid=wid; a,b=wid(zz); G=np.stack([np.stack([lerp(a,b,q),yb(zz),zz],-1) for q in (0,.33,.67,1)],1); s.bp=(1296,14,.0003125); M.grid(G,np.stack([(s.bp[0]+(G[...,0]+.0625)/s.bp[2])/2048,(s.bp[1]+(G[...,2]+.012)/s.bp[2])/2048],-1),-U); s.lugs=[]
    # ---------------------------------------------------------------- pictures
    def paint_upper(s):
        k,cv,L=s.k,s.cv,s.L; P,X,V=cv.P,cv.X,cv.V; y,z=P[...,1],P[...,2]; H=y-s.ft(z); u=np.clip(X/cv.G,-1,1); aX=np.abs(X); wr,di=k["wear"],k["dirt"]; vtop=s.vtop(u); mv=cv.lb*cv.h/(cv.v1-cv.v0)
        c,h,r=weave(P,k["canvas"],3,.00125); fade=fbm(P*17,3,2); c=lerp(c,c*.82+np.array([.115,.105,.095]),np.clip(.30+.75*fade,0,1)[...,None]*.6*wr); A=Layers(cv,c,h*1.1,r,k["thread"]); Sc,Sh,Sr=suede(P,X,k["suede"],5)
        flex=np.exp(-((V-.260+.012*(aX/.07)**2)/.055)**2)*sm(.100,.055,aX); crk=ridged(P*np.array([.5,1,1.5]),100,2)*.6+ridged(P*np.array([.45,1,1.5]),220,3)*.4; fine=-.00034*flex*sm(.30,.95,crk); A.h=A.h+fine
        # the front piece: its threads follow the foot, not the side; laid over the back piece with two rows of stitches
        P2=np.stack([0*z,X,z],-1); c4,h4,r4=weave(P2,np.array(k["canvas"])*1.03,3,.00125); c4=lerp(c4,c4*.82+np.array([.115,.105,.095]),np.clip(.30+.75*fade,0,1)[...,None]*.6*wr); A.lay(np.where(V<.34,.02,z-(.128+(y-.045)*.55)),c4,h4*1.1+fine,r4,t=.0008,rows=((.0021,1),(.0048,1)),pitch=.0030)
        A.lay(softmin(.072-.60*np.clip(y-.038,0,1)-z,.30-V*0,k=.008),Sc,Sh,Sr,t=.0013,rows=((.0021,1),(.0044,1)),pitch=.0030)
        A.lay(.165+.030*(aX/.05)**2-V,Sc*1.03,Sh+fine*.6,Sr,t=.0013,rows=((.0021,1),(.0044,1)),pitch=.0030)
        gp=s.gap(V); op=np.where(V>s.vt,gp-aX,-(np.hypot(np.maximum(aX-gp,0),(s.vt-V)*L.len))); do=-op; c2,h2,r2=weave(np.stack([0*z,X,V*L.len],-1),np.array(k["canvas"])*.93,9,.00125); A.lay(softmin(.0200-do,V-.300,k=.004),c2,h2+fine*.5,r2,t=.0012,rows=((.0021,1),(.0042,1)),pitch=.0030)
        A.lay(softmin(.0105-np.abs(P[...,0]),.04-z,(vtop-V)*mv-.002,k=.003),Sc*.95,Sh,Sr,t=.0013,rows=((.0020,1),),pitch=.0030)
        c3=np.array(k["suede"])*(1.05+.10*np.sin(((vtop-V)*mv)*TAU/.0013)+.10*fade)[...,None]; q=np.where(np.abs(u)>.10,1.,-1.)*.01; A.lay(np.minimum(.0062-(vtop-V)*mv,do-.0002),c3,.00006*np.sin(((vtop-V)*mv)*TAU/.0013),.9+0*V,t=.0008,rows=((.0014,1),),pitch=.0026,wear=.6)
        a,b=stitch(do,V*L.len+0*do,.0021,.0030); q=(do>0)&(V>s.vt-.012); A.h=A.h+a*q; A.c=lerp(A.c,A.th,(b*q)[...,None]); A.wear=np.maximum(A.wear,np.exp(-((do-.0006)/.0007)**2)*q)
        c,h,r=A.c,A.h,A.r; n1=fbm(P*38,3,3); n2=fbm(P*130,3,1); e=np.clip(A.wear*sm(-.3,.3,n1+.6*n2)*.60*wr,0,1); c=lerp(c,c*1.15+np.array([.15,.135,.12]),e[...,None]); hit=sm(.235,.300,z)*.8+sm(.022,.0,z)*.45+.20*sm(.018,.0,H); sf=np.clip(sm(.05,.60,hit*.70+n1*.6+n2*.35-.25),0,1)*wr; c=lerp(c,c*.62+np.array([.215,.195,.165]),(sf*.55)[...,None]); ln=scratches(cv,500,8)*sm(.10,.75,hit+.30*n1+.05)*wr; c=lerp(c,c*1.2+.09,np.clip(ln*.5,0,1)[...,None])
        hi=sm(.4,1.,crk)*flex; c=c*(1-.28*hi)[...,None]; c=lerp(c,c*1.15+.055,(flex*sm(.1,-.5,crk)*.5*wr)[...,None]); st=sm(.05,.35,fbm(P*31+7,3,1))*sm(.05,.0,H)*.35
        d=np.clip(A.dirt*(.32+.5*n1)+.95*np.exp(-np.clip(H,0,1)/.0060)*(.60+.8*n1+.5*n2)+.36*np.exp(-np.clip(H,0,1)/.026)*np.clip(.50+1.3*n1+.6*n2,0,1)+.45*flex*sm(.35,.95,crk)+st+.10*np.clip(.3+n1,0,1),0,1)*di; c=lerp(c,np.array(k["dust"])*(1+.14*n2)[...,None],(np.clip(d,0,.9)*.60)[...,None]); r=lerp(r,.96,d*.8)
        sh=shade_from(P,s.shadow,.0026,.0022); kn=shade_from(P,[np.array([p,p+1e-4]) for p in s.knobs],.0046,.0016); q=(1-.45*sh)*(1-.42*kn)*(1-.45*np.exp(-np.clip(H,0,1)/.0040)); h=h-.0004*sh; cv.finish(np.clip(c,.012,1)*(.45+.55*q)[...,None],h,np.clip(r,.3,1),0.,A.ao*q)
    def paint_tongue(s):
        k,cv,L=s.k,s.ct,s.L; P,X,V=cv.P,cv.X,cv.V; aX=np.abs(X); P2=np.stack([P[...,0]*0,V*L.len,X],-1); c,h,r=weave(P2,np.array(k["canvas"])*1.02,7,.00125); A=Layers(cv,c,h,r,k["thread"]); A.lay(np.maximum(aX-(s.gap(V)+.0060),V-.945),*suede(P,X,k["suede"],8),t=.0008,rows=((.0018,1),),pitch=.0028); A.lay(np.minimum(np.minimum(.0115-aX,V-.862),.925-V),np.array(k["leather"])*np.ones((cv.h,cv.w,1)),0*V,.6+0*V,t=.0008,rows=((.0018,1),),pitch=.0028)
        n=fbm(P*40,3,2); sh=shade_from(P,s.shadow,.0034,.0028); q=(1-.45*sh)*(1-.62*sm(.0045,.0,s.gap(V)-aX)*(V<s.vc)); d=np.clip(.45*n+.18+A.dirt*.3,0,1)*k["dirt"]; c=lerp(A.c,np.array(k["dust"]),(d*.45)[...,None]); cv.finish(np.clip(c,.012,1)*(.4+.6*q)[...,None],A.h-.0004*sh,A.r,0.,q)
    def paint_sole(s):
        k,S=s.k,s.S; w,hh=1300,150; y,x=np.mgrid[:hh,:w].astype(F4); T=(y-4)/140*.0440; Xm=(x-8)*s.pxh; band,dust,line=map(np.array,(k["band"],k["dust"],k["line"])); n=len(s.O)
        for hs in (0,1):
            idx=np.clip(np.round(Xm/.0004).astype(int),0,n//2); idx=idx if hs==0 else (n-idx)%n; o=s.O[idx]; z=o[...,1]; q3=np.stack([o[...,0],T,z],-1); n1=fbm(q3*42,3,1); n2=fbm(q3*150,3,2); n3=fbm(q3*np.array([60,260,60]),3,3); g=nz((hh,w),40+hs,.7,3)
            c=band*(1+.05*n1+.018*g)[...,None]; h=.000012*g+.00005*n2; pin=np.exp(-(np.abs(T-.0135)/.00125)**6); c=lerp(c,line*(1+.2*n2)[...,None],(pin*sm(-.62,-.35,n2+.5*n1)*.92)[...,None]); h=h+.0003*pin
            for q in (.0112,.0160): e=np.exp(-((T-q)/.0004)**2); h=h-.00030*e; c=c*(1-.25*e)[...,None]
            toe=sm(.262,.272,z)*(T>.0175)*(T<.0350); dm=np.maximum(np.abs(((Xm+T*1.)/.0042)%1-.5),np.abs(((Xm-T*1.)/.0042)%1-.5)); h=h+toe*.0005*sm(.48,.36,dm); c=c*(1-.25*toe*sm(.38,.49,dm))[...,None]
            low=sm(.0230,.0420,T); grime=np.clip(.14+.26*n1+.16*n2+.80*low*low*(.75+.5*n1)+.60*np.exp(-np.abs(T-.0040)/.0018)+.50*np.exp(-((T-.0164)/.0009)**2)+.45*np.exp(-((T-.0110)/.0007)**2)+.55*toe*sm(.38,.49,dm)+.35*sm(.255,.30,z)*(.6+n1),0,1)*k["dirt"]; c=lerp(c,c*dust*1.18+.02,(grime*.80)[...,None]); mk=sm(.72,.95,1-np.abs(n3)*2.6)*sm(.15,.45,n1+.1)*.3*k["wear"]; c=lerp(c,np.array([.13,.12,.11]),(mk*.55)[...,None]); r=lerp(.56+.05*n2,.92,grime)
            crack=ridged(q3*np.array([1,.35,1]),150,2); cr=sm(.93,.99,crack)*np.exp(-((z-.205)/.022)**2)*.35*k["wear"]; h=h-.0002*cr; c=c*(1-.45*cr)[...,None]; ao=1-.45*np.exp(-T/.0022); x0,y0=s.rs[hs]; S.put(x0,y0,np.clip(c,.01,1)*(.5+.5*ao)[...,None],relief(h,s.pxh,.000314),np.clip(r,.3,1),0.,ao)
        x0,y0,px=s.bp; w,hh=404,1040; y,x=np.mgrid[:hh,:w].astype(F4); X=x*px-.0625; Z=y*px-.012; q3=np.stack([X,0*X,Z],-1); n1=fbm(q3*45,3,1); n2=fbm(q3*160,3,2); g=nz((hh,w),30,.7,3); R=s.O; xs=np.interp(Z[:,0],*(lambda q:(q[:,1],q[:,0]))(R[:len(R)//2][np.argsort(R[:len(R)//2,1])])); xi=np.interp(Z[:,0],*(lambda q:(q[:,1],q[:,0]))(R[len(R)//2:][np.argsort(R[len(R)//2:,1])])); hi,lo=np.maximum(xs,xi)[:,None],np.minimum(xs,xi)[:,None]; de=np.minimum(hi-X,X-lo)
        zig=np.abs(((X/.0150)%1)-.5)*.0110; wv=((Z+zig)/.0062)%1; her=sm(.18,.28,wv)*sm(.92,.82,wv); inner=sm(.0085,.0095,de); rim=sm(.0060,.0070,de)*(1-inner); ht=np.where(inner>.5,her,1-rim); base=np.array(k["under"])*(1+.08*n1+.03*g)[...,None]; worn=np.clip(np.exp(-((Z-.205)/.035)**2-((X-.0)/.035)**2)+np.exp(-((Z-.03)/.028)**2),0,1)*k["wear"]; ht=ht*(1-.55*worn*sm(-.4,.4,n1)); c=base*(.50+.50*ht)[...,None]; d=np.clip(.30+.55*(1-ht)+.6*n1+.3*n2,0,1)*k["dirt"]; c=lerp(c,dust*.72*(1+.15*n2)[...,None],(d*.60)[...,None]); c=lerp(c,c*.75,(worn*.5)[...,None]); S.put(x0,y0,np.clip(c,.01,1),relief(ht*.0011+.00003*g,px),lerp(.72,.95,d),0.,.55+.45*ht)
