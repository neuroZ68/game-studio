"""boot.py - laced combat boots in the standard size. make(look) -> mesh dict, pictures"""
import numpy as np, time
from kit import *; from last import *; from spec_boot import BOOT
LOOK=dict(leather=[.245,.182,.128],suede=[.370,.298,.215],textile=[.292,.262,.200],collar=[.205,.175,.132],lining=[.17,.145,.11],lace=[.20,.165,.115],thread=[.45,.38,.28],sole=[.105,.098,.090],mid=[.135,.122,.108],metal=[.30,.27,.23],dust=[.56,.48,.375],wear=1.,dirt=1.,bow="bow")
PX=.0003
def softmin(*a,k=.004): r=a[0]; [r:=np.minimum(r,b)-np.maximum(k-np.abs(r-b),0)**2/(4*k) for b in a[1:]]; return r
def bump(x,c,w): return np.exp(-((x-c)/w)**2)
class Boot:
    LOOK=LOOK; FORM=BOOT; VT=.335; RA=.0021; RB=.0016; VK=.868; EY=.0098; ROLL=.0046
    def eyelets(s): return np.linspace(s.vt+.020,.560,5),np.array([.622,.690,.752,.830])
    def __init__(s,look=None):
        s.k={**s.LOOK,**(look or {})}; s.L=L=Last(s.FORM); s.vt=s.VT; s.vc=L.kv["top"]; s.S=Sheet(2048,2048); L.press(s.big); s.M=Mesh()
        s.cv=Canvas(L,s.S,6,6,1276,1400,0.,s.vc,PX); s.ct=Canvas(L,s.S,1716,6,270,900,.30,1.,PX); s.shadow=[]
        s.patches(); s.lacing(); s.upper(); s.tongue(); s.hard(); s.sole(); s.paint_upper(); s.paint_tongue(); s.paint_sole()
    def gap(s,v): return .0088+.0045*sm(s.vt,s.vt+.05,v)+.0035*sm(s.vt+.05,s.vc,v)
    def big(s,P,X,V):
        n=noise3(P*24,1); u=np.abs(X); h=.0009*fbm(P*18,2,2); fade=sm(.100,.060,u)
        for vk,a,w in ((.217,.0017,.0065),(.243,.0027,.0072),(.270,.0025,.0072),(.295,.0016,.0065)): z=V-vk+.007*n-.010*(u/.07)**2; h=h-a*(.55+.45*noise3(P*15+vk*40,3))*np.exp(-(z/w)**2)*fade+a*.45*np.exp(-((z-1.9*w)/w)**2)*fade
        for vk,a in ((.575,.0013),(.625,.0020),(.672,.0018),(.715,.0012)): z=V-vk+.010*n; h=h-a*np.exp(-(z/.0095)**2)*sm(.018,.045,u)*sm(.135,.085,u)*(.6+.5*noise3(P*13+vk*30,2))
        yc=.1930+.0130*(P[...,2]-.0015)/.1085; t=(yc-P[...,1])/.034; h=h+.0042*np.sqrt(np.clip(1-(2*np.clip(t,0,1)-1)**2,0,1))**1.3*(t<1)*sm(.012,.026,u)-.0011*bump(t,.5,.09)*(u>.02)
        return h+.0006*bump(P[...,1]-s.L.yf(P[...,2]),.013,.010)
    # ---------------------------------------------------------------- small places of the picture
    def patches(s):
        k,S=s.k,s.S; r=np.random.default_rng(3); W=lambda h,w,a:(lambda q:q/q.std())(gaussian_filter(r.normal(size=(h,w)).astype(F4),a,mode="wrap"))
        h=W(100,100,2.)*.00002; s.rm=S.put(1300,1070,np.array(k["metal"])*(1+.10*W(100,100,5)+.05*W(100,100,1))[...,None],relief(h,PX),.42+.07*W(100,100,3),1.); s.hole=S.put(1410,1070,np.full((24,24,3),.012),relief(np.zeros((24,24)),PX),.95)
        h=W(60,120,1.2)*.00004; s.rcut=S.put(1450,1070,np.array(k.get("edge",k["leather"]))*(1.05+.14*W(60,120,2))[...,None],relief(h,PX),.8)
        w,hh=420,56; y,x=np.mgrid[:hh,:w]; a=x*PX/.0019*TAU/2; b=y/hh*TAU*2.5; h1=np.sin(a+b); h2=np.sin(a-b); h=np.maximum(np.abs(h1)**.7,np.abs(h2)**.7); q=(np.abs(h1)>np.abs(h2)); f=W(hh,w,.8)
        s.rlace=S.put(1300,1180,np.array(k["lace"])*(.62+.50*h+.10*q+.07*f+.05*W(hh,w,9))[...,None],relief(h*.00030+f*.00002,PX),.86); s.tip=S.put(1300,1245,np.array(k.get("tip",[.055,.05,.045]))*np.ones((30,60,1)),relief(np.zeros((30,60)),PX),.35)
        w,hh=1270,150; y,x=np.mgrid[:hh,:w]; h=np.sin(x*TAU/5)*np.sin(y*TAU/5)*.5+.4*W(hh,w,1.); s.rlin=S.put(6,1890,np.array(k["lining"])*(1+.10*h+.08*W(hh,w,12))[...,None]*(1-.55*sm(60,150,y))[...,None],relief(h*.00006,PX),.95,ao=1-.5*sm(50,150,y))
        w,hh=240,76; y,x=np.mgrid[:hh,:w]; e_=np.minimum(y,hh-1-y); h=np.abs(np.sin(np.pi*x/6))**.6*(.6+.4*np.abs(np.sin(np.pi*y/4.75))); s.rweb=S.put(1300,1345,np.array(k["collar"])*(.72+.45*h+.05*W(hh,w,1.)+.05*W(hh,w,14))[...,None]*(1-.30*np.exp(-((e_-6)/2.)**2))[...,None],relief(h*.00028-.0002*np.exp(-((e_-6)/2.)**2),PX),.9)
        w,hh=300,44; y,x=np.mgrid[:hh,:w]; g=W(hh,w,1.3); d=np.clip(.25+.35*W(hh,w,6)+.3*(1-y/hh),0,1)*k["dirt"]; s.rwall=S.put(1300,1290,lerp(np.array(k["sole"])*(1+.12*g)[...,None],np.array(k["dust"])*.72,(d*.55)[...,None]),relief(g*.00004,PX),.85+.05*g)
    # ---------------------------------------------------------------- upper
    def upper(s):
        L,M,cv=s.L,s.M,s.cv; vt,vc=s.vt,s.vc; rows=np.r_[np.linspace(0,.19,10)[:-1],np.linspace(.19,.312,13)[:-1],np.linspace(.312,vt,3)[:-1],np.linspace(vt,.56,11)[:-1],np.linspace(.56,.735,12)[:-1],np.linspace(.735,vc,10)]; it=int(np.argmin(np.abs(rows-vt)))
        nc,ns=6,22; t=np.linspace(0,1,ns)[1:]; X=np.empty((len(rows),nc+1+2*(ns-1)))
        for i,v in enumerate(rows): g=float(s.gap(v)) if v>=vt-1e-9 else .0088+.012*sm(vt,vt-.12,v); a,b=np.interp(v,L.v,L.G[0]),np.interp(v,L.v,L.G[1]); tt=t**(1.12); X[i]=np.r_[-(g+(a-g)*tt[::-1]),np.linspace(-g,g,nc+1),g+(b-g)*tt]
        V=np.repeat(rows[:,None],X.shape[1],1); P,N=L.at(X,V); keep=np.ones((len(rows)-1,X.shape[1]-1),bool); keep[it:,ns-1:ns-1+nc]=False; M.grid(P,cv.uv(X,V),N,N=N,keep=keep); s.rows,s.it,s.X=rows,it,X
        # wall of the opening
        r=rows[it:]; g=s.gap(r); Xl=np.r_[-g[::-1],np.linspace(-g[0],g[0],nc+1)[1:-1],g]; Vl=np.r_[r[::-1],np.full(nc-1,vt),r]; dp=.0032+.0055*sm(vc-.10,vc,Vl); A,n=L.at(Xl,Vl,.0002); B,_=L.at(Xl*.985,Vl,-dp); m=np.array([0,0,0.]); C=L.at(0*Vl,np.clip(Vl+.03,0,1))[0]; o=unit(C-A); x0,y0,x1,y1=s.rcut; q=np.linspace(0,1,len(Xl)); M.grid([A,B],[np.stack([x0+(x1-x0)*q,0*q+y0],-1),np.stack([x0+(x1-x0)*q,0*q+y1],-1)],np.stack([o,o]))
        # collar roll, both halves from the opening round the back
        Xc=np.r_[X[-1,ns-1+nc:],X[-1,1:ns]]; P0,N0=L.at(Xc,vc); up=unit(L.at(Xc,vc+.012)[0]-L.at(Xc,vc-.012)[0]); rr=.0046; R=[]; O=[]
        for f in np.radians([0,40,80,120,160,185]): R.append(P0-N0*rr+rr*(N0*np.cos(f)+up*np.sin(f))); O.append(N0*np.cos(f)+up*np.sin(f))
        for d in (.012,.030): R.append(P0-N0*(2*rr+.0005)-up*d); O.append(-N0)
        x0,y0,x1,y1=s.rlin; q=np.linspace(0,1,len(Xc)); t=np.array([0,.02,.05,.08,.12,.16,.45,1.]); M.grid(R,np.stack(np.broadcast_arrays(x0+(x1-x0)*q[None],y0+(y1-y0)*t[:,None]),-1),np.stack(O))
        # behind the lowest ring at the heel
        th=np.linspace(-.62,.62,9); yy=np.linspace(-.0025,.0135,4)+L.yf(0.); lo=np.zeros((4,9)); hi=np.full((4,9),.06); sx,cz=np.sin(th)[None],np.cos(th)[None]
        for _ in range(24): q=(lo+hi)/2; g=L.F(sx*q,yy[:,None]+0*q,.030-cz*q)>0; hi=np.where(g,q,hi); lo=np.where(g,lo,q)
        lo=lo-.0005; Q=np.stack([sx*lo,yy[:,None]+0*lo,.030-cz*lo],-1); vq=np.interp(yy,[L.yf(0.),L.yf(0.)+.040],[L.kv["heel"],L.kv["h"]]); M.grid(Q,cv.uv((L.girth(vq,1.)-.004)[:,None]*np.ones((1,9)),vq[:,None]),np.stack([sx+0*lo,0*lo,-cz+0*lo],-1))
        # pull loop at the back
        w=np.linspace(-.0085,.0085,3); pr=[(.158,.0030),(.168,.0056),(.182,.0072),(.193,.0082),(.2015,.0074),(.2050,.0030),(.2035,-.0020),(.196,-.0046)]; b=[]; O=[]
        for y,o in pr: zb=float(np.interp(y,[.150,.193,.23],[.0062,.0010,-.003])); b.append(np.stack([w,0*w+y,0*w+zb-o],-1)); O.append(np.tile([0,.2,-1.],(3,1)))
        x0,y0,x1,y1=s.rweb; M.grid(b,np.stack(np.meshgrid(np.linspace(y0,y1,3),np.linspace(x0,x1,8))[::-1],-1),np.stack(O),C=1.1); b=np.stack(b); M.grid(b+np.array([0,-.0006,.0016]),np.stack(np.meshgrid(np.linspace(y0,y1,3),np.linspace(x0,x1,8))[::-1],-1),-np.stack(O),C=.8)
    def tongue(s):
        L,M,ct=s.L,s.M,s.ct; v=np.r_[np.linspace(s.vt-.022,.60,11),np.linspace(.60,.90,9)[1:],np.linspace(.90,.960,4)[1:],.970,.978,.985,.990,.9932,.9945,.9945,.965,.92,.86]; nf=len(v)-4; q=np.linspace(-1,1,11); P=[];U=[];O=[]
        for i,x in enumerate(v):
            back=i>=nf; e=np.sqrt(np.clip(1-(np.clip((x-.955)/.0397,0,1))**2,0,1)); w=(float(s.gap(x))+.0125)*(.60+.40*e); X=q*w; dome=(1-np.abs(q)**2.4); l=-.0040+dome*(.0012+.0016*sm(.40,.60,x))+.012*max(x-s.vc,0)-.0016*bump(np.abs(q),.52,.10)*(x>.42)
            if back: l=l-.0050*(1 if i>nf else .9)
            p,n=L.at(X,x,l); P.append(p); U.append(ct.uv(X,x)); O.append(-n if back else n)
        M.grid(P,U,np.stack(O),keep=None)
    # ---------------------------------------------------------------- laces, eyelets, hooks
    def lacing(s):
        L,M=s.L,s.M; lo,hi=s.eyelets(); s.ev=np.r_[lo,hi]; n=len(s.ev); s.nl=len(lo); ex=lambda v:s.gap(v)+s.EY; ra,rb=s.RA,s.RB
        def strand(X,V,l,shade=True,C=1.,**kw):
            P,N=L.at(X,V,l); P=gaussian_filter1d(P,.7,axis=0,mode="nearest"); tube(M,P,ra,rb,N,s.rlace,step=.126,seg=6,C=C,**kw); s.shadow.append(P) if shade else None
        t=np.linspace(0,1,9); e=float(ex(lo[0])); strand(lerp(-e,e,t),np.full(9,lo[0]),np.interp(t,[0,.1,.5,.9,1],[-.001,.0026,.0021,.0026,-.001]),ends=False)
        for k in range(n-1):
            for sd in (-1,1):
                hook=k+1>=s.nl; hk=k>=s.nl; a,b=float(ex(s.ev[k])),float(ex(s.ev[k+1])); nt=11 if hook else 12; t=np.linspace(0,1,nt); X=lerp(-sd*a,sd*(b+(0 if not hook else .0010)),t); V=lerp(s.ev[k],s.ev[k+1],t); g=s.gap(V); top=.0024; l=np.full(nt,top); l+=(sd if k%2 else -sd)*.0013*bump(t,.5,.13)+.0007*bump(t,.5,.13)
                l=l*sm(0,.06,t)+(-.001 if not hk else .0032)*(1-sm(0,.06,t))
                if hook: l=np.where(t>.9,lerp(l,.0033,sm(.88,1,t)),l)
                else: l=np.where(X*sd>g-.0015,-.0045,np.where(X*sd>g-.0045,-.0008,l)); m=X*sd<g+.0025; X,V,l=X[m],V[m],l[m]
                strand(X,V,l,ends=False)
        vk=s.VK; vh=s.ev[-1]; e=float(ex(vh))+.001; mm=1/np.linalg.norm((L.at(0,vk+.01)[0]-L.at(0,vk-.01)[0]))*.02   # v per metre at the front
        for sd in (-1,1): t=np.linspace(0,1,8); strand(lerp(sd*e,sd*.002,t),lerp(vh,vk,t),np.interp(t,[0,.15,.8,1],[.0033 if len(hi) else -.001,.0030,.0050,.0062]),ends=False)
        cx=lambda X,Y,l,**kw: strand(np.asarray(X),vk+np.asarray(Y)*mm,np.asarray(l),**kw)
        if s.k["bow"]=="bow":
            rng=np.random.default_rng(4)
            for sd,ang,ln,wd in ((-1,-28,.050,.015),(1,-36,.045,.016)):
                a=np.radians(ang); d=np.array([sd*np.cos(a),np.sin(a)]); p=np.array([-d[1],d[0]])*sd; t=np.linspace(0,1,19); q=ln*np.sin(np.pi*t)**.85; r=wd*np.sin(TAU*t)*.62; X=d[0]*q+p[0]*r; Y=d[1]*q+p[1]*r-.10*q*q/ln*.6; cx(X,Y,.0050+.0035*np.sin(np.pi*t)+.0016*np.cos(np.pi*t)*sd+.0022*bump(t,.5,.2),ends=False)
            for sd,ang,ln in ((-1,-64,.066),(1,-72,.058)):
                a=np.radians(ang); t=np.linspace(0,1,14); X=sd*(np.cos(a)*ln*t+.016*np.sin(np.pi*t*.9))+.0022*np.sin(t*7+sd); Y=np.sin(a)*ln*t**1.15; l=np.interp(t,[0,.2,.5,1],[.0062,.0068,.0050,.0032]); P,N=L.at(X,vk+Y*mm,l); tube(M,P[:-2],ra,rb,N[:-2],s.rlace,step=.126,ends=False); tube(M,np.linspace(P[-3],P[-1]+(P[-1]-P[-2])*1.1,4),.0016,.0016,np.tile(N[-1],(4,1)),s.tip,step=.03,seg=6); s.shadow.append(P)
        for a_,b_,w_ in ((0,-.0035,0),):   # the knot: a short band over the middle and a turn under it
            t=np.linspace(0,1,9); f=t*np.pi; X=-.0052*np.cos(f); P,N=L.at(X,vk-.0015*mm*np.cos(f),.0045+.0050*np.sin(f)); tube(M,P,.0030,.0019,N,s.rlace,step=.126); X=.0010-.0*t; P,N=L.at(.0004+0*t,vk+np.cos(f)*.0052*mm,.0040+.0068*np.sin(f)); tube(M,P,.0031,.0017,N,s.rlace,step=.126,u0=.03)
    def hard(s):
        L,M=s.L,s.M; k=10; a=np.linspace(0,TAU,k+1); x0,y0,x1,y1=s.rm; mu=lambda r,c:np.stack(np.meshgrid(np.linspace(x0,x1,c),np.linspace(y0,y1,r)),-1)
        Ns=L.normals(np.stack([gaussian_filter(L.P0[...,j],3,mode="nearest") for j in range(3)],-1))   # hard parts sit square to the form, not to its small folds
        def place(X,v): p,n=L.at(X,v); n=unit(L.get(Ns,X/L.girth(v,np.asarray(float(X))),v)); e=L.at(X+np.sign(X)*.002,v)[0]-p; e=unit(e-n*(e@n)); return p,n,e,np.cross(n,e)
        def ring(p,n,e,f,prof,hole=True):
            Q=np.stack([p+n*h+r*(np.cos(a)[:,None]*e+np.sin(a)[:,None]*f) for r,h in prof]); O=np.stack([n*q+w*(np.cos(a)[:,None]*e+np.sin(a)[:,None]*f) for (r,h),(q,w) in zip(prof,[(.3,-1),(1,-.3),(1,.4),(.2,1)][-len(prof):])]); M.grid(Q,mu(len(prof),k+1),O,R=p,wrap=True)
            if hole: r=prof[0][0]*1.05; V=np.vstack([p+n*.0004,p+n*.0004+r*(np.cos(a[:-1])[:,None]*e+np.sin(a[:-1])[:,None]*f)]); i=np.arange(k); T=np.stack([0*i,1+i,1+(i+1)%k],-1); T=T if np.cross(V[1]-V[0],V[2]-V[0])@n>0 else T[:,::-1]; hx=s.hole; M.add(V,T,np.tile(n,(k+1,1)),np.tile([(hx[0]+hx[2])/2,(hx[1]+hx[3])/2],(k+1,1)),1.,p)
        s.knobs=[]
        for i,v in enumerate(s.ev):
            for sd in (-1,1):
                p,n,e,f=place(sd*(s.gap(v)+s.EY),v); s.knobs.append(p)
                if i<s.nl: ring(p,n,e,f,[(.0022,.0003),(.0027,.0014),(.0038,.0013),(.0047,.0001)])
                else:
                    ring(p,n,e,f,[(.0003,.0010),(.0044,.0010),(.0052,.0001)],False); pr=np.array([(.0030,.0012),(-.0014,.0012),(-.0031,.0024),(-.0030,.0046),(-.0008,.0058),(.0028,.0060),(.0052,.0070)]); tn=unit(np.gradient(pr,axis=0)); nn=np.stack([-tn[:,1],tn[:,0]],-1)*.00045; w=np.array([.0030,.0033,.0034,.0034,.0036,.0036,.0024])
                    pt=lambda q,z:p+q[:,:1]*e+q[:,1:]*n+z[:,None]*f; A,B=pr+nn,pr-nn; loop=[(A,-w),(A,w),(B,w),(B,-w),(A,-w)]
                    for (q1,z1),(q2,z2) in zip(loop[:-1],loop[1:]): G=np.stack([pt(q1,z1),pt(q2,z2)]); c=(pt(pr,0*w)); M.grid(G,mu(2,7),G.mean(0)-c,R=p)
        for z,y in ((.150,.0385),(.166,.0365)):   # two small vents on the inner side
            q=np.argmin(((L.P[:,:200]-np.array([-.04,y,z]))**2)[...,1:].sum(-1)); i,j=np.unravel_index(q,(L.nv,200)); X=L.u[j]*L.G[0][i]; p,n,e,f=place(X,L.v[i]); ring(p,n,e,f,[(.0016,.0002),(.0021,.0011),(.0032,.0010),(.0040,.0001)]); s.knobs.append(p)
    # ---------------------------------------------------------------- sole
    def sole(s):
        L,M=s.L,s.M; O=L.outline(); O=np.vstack([O,O[:1]]); R,t=resample(O,O.shape[0] and .0004); n=len(R)-1; R=R[:-1]; nn=np.roll(R,-1,0)-np.roll(R,1,0); nn=unit(np.stack([-nn[:,1],nn[:,0]],-1)); nn*=np.sign((nn*(R-R.mean(0))).sum()); nn=unit(np.stack([gaussian_filter1d(nn[:,k],14,mode="wrap") for k in (0,1)],-1)); s.O,s.On=R,nn
        s.yl=tab([-.02,0,.010,.076,.0815,.0865,.100,.125,.150,.165,.215,.250,.280,.310],[.0085,.0078,.0052,.0050,.0056,.0128,.0136,.0128,.0072,.0050,.0050,.0082,.0126,.0170]); s.yb=tab([-.02,0,.010,.085,.140,.160,.215,.250,.280,.310],[.0040,.0026,0,0,.0012,0,0,.0030,.0074,.0118])
        i=np.unique(np.round(np.linspace(0,n,77)).astype(int)); extra=[int(q) for q in np.where(np.abs(np.diff(np.sign(R[:,1]-.0815)))+np.abs(np.diff(np.sign(R[:,1]-.0865)))>0)[0]]; i=np.unique(np.r_[i,extra,n//2]); s.i=i; j=i%n; c=R[j]; m=nn[j]; arc=i/n*2; s.half=.5*n*.0004*1.0
        pt=lambda o,y:np.stack([c[:,0]+m[:,0]*o,y(c[:,1]+m[:,1]*o) if callable(y) else y,c[:,1]+m[:,1]*o],-1); yf=L.yf; ym=lambda z:np.minimum(s.yl(z)+.0046,yf(z)-.0075)
        side=np.stack([m[:,0],0*m[:,0],m[:,1]],-1); U=np.array([0,1.,0]); W,H=1300,150; s.rs=[(6,1412),(6,1572)]   # two strips, outer and inner half
        rowsP=[(-.0035,lambda z:yf(z)+.0012,0),(.0050,lambda z:yf(z)+.0010,.0085),(.0056,lambda z:yf(z)-.0024,.0118),(.0042,lambda z:yf(z)-.0030,.0132),(.0044,lambda z:yf(z)-.0046,.0148),(.0050,ym,.0290),(.0064,lambda z:ym(z)-.0004,.0304),(.0068,s.yl,.0350)]
        Q=[pt(o,y) for o,y,_ in rowsP]; T=[q for *_,q in rowsP]; out=[U+side*.0,side,side*.3-U,side,side,side*.2+U,side]
        s.T=T; half=n//2; X=np.where(i<=half,i,n-i)*.0004; W=1300; pxh=.76/2/W*1.02; s.pxh=pxh
        for a in range(7):
            for hs in (0,1):
                k=np.where(i<=half)[0] if hs==0 else np.where(i>=half)[0]; k=k if hs==0 else k; u=(X[k]/pxh+8)/2048+s.rs[hs][0]/2048; vv=lambda q:(s.rs[hs][1]+4+q/.0350*140)/2048; M.grid([Q[a][k],Q[a+1][k]],[np.stack([u,0*u+vv(T[a])],-1),np.stack([u,0*u+vv(T[a+1])],-1)],np.stack([out[a][k] if out[a].ndim>1 else np.tile(out[a],(len(k),1))]*2))
        # bottom plate and profile
        off=R+nn*.0068; zz=np.r_[np.linspace(off[:,1].min()+.0004,.014,5),np.linspace(.020,.0810,7),.0866,np.linspace(.096,.27,15),np.linspace(.278,off[:,1].max()-.0004,7)]; lft=off[:,0]<np.interp(off[:,1],[0,.3],[0,.0]); 
        def wid(z,o=.0068): q=R+nn*o; a=q[:n//2]; b=q[n//2:]; f=lambda p:np.interp(z,*(lambda o_:(p[o_,1],p[o_,0]))(np.argsort(p[:,1]))); return f(a),f(b)
        s.wid=wid; a,b=wid(zz); G=np.stack([np.stack([lerp(a,b,q),s.yl(zz),zz],-1) for q in (0,.33,.67,1)],1); s.bp=(1296,14,.0003125); buv=lambda P:np.stack([(s.bp[0]+(P[...,0]+.0625)/s.bp[2])/2048,(s.bp[1]+(P[...,2]+.012)/s.bp[2])/2048],-1); M.grid(G,buv(G),-U,C=.62); s.lugs=[]
        def lug(poly,taper=.0011,C=1.):
            """poly: (x,z) corners in order round; goes from the plate down to the ground"""
            poly=np.array(poly,float); c0=poly.mean(0); sz=np.linalg.norm(poly-c0,axis=1)[:,None]; low=c0+(poly-c0)*(1-taper/sz); A=np.stack([poly[:,0],s.yl(poly[:,1])+.0004,poly[:,1]],-1); y=s.yb(low[:,1]); B=np.stack([low[:,0],y,low[:,1]],-1); k=len(poly); s.lugs.append(low); mid=np.r_[c0[0],0,c0[1]]; cen=np.array([c0[0],s.yb(c0[1]),c0[1]])
            i=np.arange(k); V=np.vstack([cen,B]); T=np.stack([0*i,1+i,1+(i+1)%k],-1); T=T if np.cross(V[1]-V[0],V[2]-V[0])[1]<0 else T[:,::-1]; M.add(V,T,np.tile([0,-1.,0],(k+1,1)),buv(V),C); x0,y0,x1,y1=s.rwall
            for q in range(k):
                r=(q+1)%k; P=np.array([[A[q],A[r]],[B[q],B[r]]]); w=np.linalg.norm(A[q]-A[r])/.09; o=P.mean((0,1))-cen; o[1]=0; ph=(q*.37+len(s.lugs)*.21)%1*(1-min(w,1)); M.grid(P,np.array([[[x0+(x1-x0)*ph,y0],[x0+(x1-x0)*(ph+min(w,1)),y0]],[[x0+(x1-x0)*ph,y1],[x0+(x1-x0)*(ph+min(w,1)),y1]]]),o,C)
        n4=n; pos=0; arcL=n*.0004; k=0
        while pos<n4-20:
            ln=int(.0150/.0004); z=R[pos%n,1]; zm=R[min(pos+ln//2,n-1),1]; ze=R[min(pos+ln,n-1),1]
            if min(z,ze)<.0795 and max(z,ze)>.0795: pos+=4; continue
            if .0795<zm<.150 or .0795<z<.146 or .0795<ze<.146: pos+=6; continue
            idx=np.linspace(pos,min(pos+ln,n-1),4).astype(int); o=R[idx]+nn[idx]*.0067; dp=(.021 if k%2==0 else .0155)-(.004 if z>.26 or z<.02 else 0); inn=R[idx[[2,1]]]-nn[idx[[2,1]]]*dp; lug(np.vstack([o,inn])); k+=1; pos+=ln+int(.0052/.0004)
        for z in np.arange(.165,.272,.0150):
            a,b=wid(np.array(z),-.0225); a,b=float(max(a,b)),float(min(a,b)); w=a-b
            if w<.010: continue
            m_=(a+b)/2; g=.0018; h=.0050
            for sd in (-1,1): e=a if sd>0 else b; lug([(m_+sd*g,z+h*.9),(e-sd*.001,z-h*.1),(e-sd*.001,z-h*1.1),(m_+sd*g,z-h*.35)])
        for z in np.arange(.020,.074,.0135):
            a,b=wid(np.array(z),-.0210); a,b=float(max(a,b)),float(min(a,b)); w=a-b
            if w>.008: lug([(b+.0010,z+.0042),(a-.0010,z+.0042),(a-.0010,z-.0042),(b+.0010,z-.0042)])
import boot_paint as BP
Boot.paint_upper=BP.paint_upper; Boot.paint_tongue=BP.paint_tongue; Boot.paint_sole=BP.paint_sole
