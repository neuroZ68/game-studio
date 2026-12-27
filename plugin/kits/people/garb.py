"""garb.py - the garments that are sewn as one net: tee, straight trousers (field, jeans), jacket. Called by tailor.py; see sewn.py for the needlework.
Order on the body: trousers, tee, jacket; with "tucked" tee, trousers, jacket. Every garment is laid over what is already on (Solid.add, widen).
To add a garment: lay panels (torso, sleeve or your own grid of points), join them in a Net by sharing point numbers at the seams, close(), fall(),
drape(), weights(), then dress the net with Sewer: panel, lining (thickness), seam, ribbon, pocket, knob; return (Sewer, info) with info outer, edges."""
import numpy as np, time
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, gaussian_filter1d
import fabrics as FB
from fabrics import unit,sm,lerp,noise3,fbm
from sewn import *
def wear(V,kind,amount=1.,seed=1):
    """uneven dye and faint stains, 0..1 factors for the vertex colours (1 = the light cloth itself)"""
    n=fbm(V*5+seed,3,1); m=noise3(V*13+seed*3,2); s=np.clip(fbm(V*8+seed*5,3,3)-.28,0,1)*2.2; return np.clip(.93+amount*(.05*n+.015*m),.6,1)[:,None]*(1-amount*.16*np.clip(s,0,1)[:,None]*(.45 if kind=="tee" else 1.)*np.array([.6,.85,1.15]))
def rub(c,l): return 1-(1-c)*(1-np.clip(l,0,1)[:,None])
class Kit:
    """materials of one garment"""
    def __init__(s,model,name,kind,color,thread,style): s.tile=model.material(name,FB.finish(FB.RAW[kind](color)),rough=1.); p,s.B=FB.trims(kind,color,thread,style); s.trim=model.material(name+"_seams",p,rough=1.)
def uvs(P,G,center=None,tile=.256,v0=0.):
    """flat pattern of a panel: metres across from its middle column, metres down its columns"""
    X=P[G]; nr,nc=G.shape; m=nc//2 if center is None else center; d=np.linalg.norm(np.diff(X,axis=1),axis=-1); d=gaussian_filter1d(d,3,axis=0,mode="nearest"); u=np.concatenate([np.zeros((nr,1)),np.cumsum(d,1)],1); u-=u[:,m:m+1]; e=np.linalg.norm(np.diff(X,axis=0),axis=-1); v=np.concatenate([np.zeros((1,nc)),np.cumsum(e,0)]); v-=v[-1:]; return np.stack([u,gaussian_filter1d(v,2,axis=1,mode="nearest")+v0],-1)/tile
def tee(c,t,model,masks,log):
    B,so,k=c.B,c.so,c.k; P=B.P; H=c.yh-c.ground; hem=(c.yh+t["tuck_below"]*k) if t["tucked"] else c.ground+t["hem"]*H; off=t["fit"]; net=Net(); nb=np.median(np.hypot(*(so.trace(np.stack([np.full(24,P["neck"][0]),np.full(24,P["neck"][1]+.03*k),np.full(24,P["neck"][2]+.01*k)],-1),np.stack([np.sin(a:=np.linspace(0,TAU,24,endpoint=False)),0*a,np.cos(a)],-1),0.,.14)-[P["neck"][0],P["neck"][1]+.03*k,P["neck"][2]+.01*k])[:,[0,2]].T)); neck=dict(half=nb+t["neck_open"]*k,front=t["neck_front"]*k,back=t["neck_back"]*k); ta=np.abs(np.cos(np.linspace(-np.pi/2,np.pi/2,41)))
    F,K=torso(c,net,off,hem,20,27,40,neck,shoulder=t["shoulder"]*k,taper=.34-.27*ta,ease=.002)
    for q in("_l","_r"): lb=c.arm[q]; te=lerp(lb.at_pts[1],lb.at_pts[2],t["sleeve"]); sleeve(c,net,q,off,te,12,t["sleeve_ease"],lean=.6)
    net.close(lambda n,p:(np.array([c.cx,0,c.tr.mid(np.array(c.yua))[1]])*[1,0,1]+p*[0,1,0]*np.array([1,.8,1])) if "sleeve" not in n else c.arm[n[-2:]].ip(c.arm[n[-2:]].c,c.arm[n[-2:]].coord(p)[0]))
    log('neck',net.P[F[0,8:33]].round(3).tolist()) if t.get('talk') else None; lay=net.P.copy(); hold=np.zeros(net.n,bool); hold[F[0]]=True; hold[K[0]]=True
    for _ in range(3): lay=net.smooth(lay,2,.4,hold); lay=so.push(lay,off,2)
    y=lay[:,1]; arm=np.zeros(net.n); [arm.__setitem__(np.unique(net.G["sleeve"+q][1:]),1) for q in("_l","_r")]; slv=arm>0; low=sm(c.yua-.05*k,c.yua-.16*k,y)*(1-arm); pin=np.zeros(net.n,bool); n=40//2; kn=net.ref["kn"]; pin[F[0,n-kn:n+kn+1]]=True; pin[K[0,n-kn:n+kn+1]]=True; wy=t.get("waist_y") or c.yh+.12*k; ps=t["folds"]
    if t["tucked"]:                                            # flat on the skin behind the waistband, above it wider in one long curve
        z=(y<wy+.004)&~slv; pin|=z; f_=so(lay); u_=np.where(z,0,sm(-.02,1.,(y-wy)/(.17*k))); d_=np.where(slv,0,f_-(.0012+(f_-.0012)*u_)); lay=lay-so.normal(lay)*np.clip(d_,-.004,.09)[:,None]
    zone=np.zeros(net.n,int); zone[np.unique(net.G["sleeve_l"][1:])]=1; zone[np.unique(net.G["sleeve_r"][1:])]=2; spots=[np.array([c.cx+sx*(c.xs-.005),c.yua+.02*k,c.zs]) for sx in(1,-1)]; W=softer(net,weights(c,lay,zone,net,14,masks),lay,spots,.095*k,45)
    gus=np.exp(-(np.min([np.linalg.norm(lay-p,axis=1) for p in spots],0)/(.085*k))**2); wb=np.exp(-(np.maximum(y-wy,0)/(.055*k))**2)*(1-arm) if t["tucked"] else 0*arm      # gusset under the arm; pleats at the waistband
    kr=1+.006*low+arm*.03+.03*gus; kc=1+t["ease"]*low*sm(hem-.01,hem+.10*k,y)*(1-wb)+arm*.015+.03*gus+t["pleats"]*wb; kr=kr-(.018*low+.018*np.exp(-(np.maximum(y-wy,0)/(.10*k))**2)*(1-arm) if t["tucked"] else 0); kr[pin]=1.      # pulled down tight behind the waistband, no roll above it
    hg=Hang(B,B.hang,c,min(wy,hem)-.06,P["neck"][1]+.12*k); [hg.wear(*w_) for w_ in c.worn]; A_=hg.mats(W); Lh=hg.to(lay,A_); inner=off*.85
    st=Lh+net.N(Lh)*((.007*noise3(lay*np.array([15,4,15])+3,1)+.004*noise3(lay*np.array([20,12,20]),2))*(low+.5*arm)*~pin)[:,None]; st=np.where(pin[:,None],st,seamfolds(net,st,lay,.008*ps,seed=t["seed"]))
    lim=np.where(slv|(y>wy+.26*k)|(not t["tucked"]),9.,np.maximum(hg.near(Lh,slv)[0],.0015)*1.12+.0045+.05*sm(.04*k,.26*k,y-wy)**2)            # the shirt may not bag out over the belt
    hg.crease(lay,c,.045*k); offv=off-.018*hg.w
    def col(Q,X): Q=hg.tuck(Q,.08); f,D=hg.near(Q,slv); Q=Q-D*np.clip(f-lim,0,.02)[:,None]; m=f<offv; Q=np.where(m[:,None],Q+D*np.minimum(offv-f,.02)[:,None],Q); return np.where(m[:,None],X+(Q-X)*.5,Q)
    X=fall(net,st,lay,kr,kc,pin,col,steps=t["steps"],it=12,g=1.0,bend=.05,shear=.22); X=np.where(pin[:,None],X,net.smooth(X,1,.35)); g3=(.85*np.exp(-(np.min([np.linalg.norm(lay-p,axis=1) for p in spots],0)/(.085*k))**2))[:,None]; X=X*(1-g3)+net.smooth(X,8,.6)*g3
    ms=(1-arm)*(.20+.80*sm(c.yua+.03*k,c.yua-.10*k,y))*(1-.8*sm(wy+.20*k,wy+.06*k,y)*float(t["tucked"]))*sm(c.ysh+.02,c.ysh-.06*k,y)*sm(hem-.005,hem+.05*k,y)*(1-.9*wb); add=lambda Y:np.where(pin[:,None],X,Y)
    if t["tucked"]:
        bz=(sm(wy+.19*k,wy+.10*k,y)*sm(wy,wy+.01,y)*(1-arm)*.85)[:,None]; X=add(X*(1-bz)+net.smooth(X,7,.6)*bz); pl=np.zeros(net.n); rg=np.random.default_rng(t["seed"]+4)
        for G_ in(F,K):
            j=2
            while j<G_.shape[1]-2: h_=rg.uniform(.045,.10)*k; f_=np.exp(-(np.maximum(y[G_]-wy,0)/h_)**1.5)*sm(-.002,.006,y[G_]-wy)*rg.uniform(.6,1.15); pl[G_[:,j]]+=f_[:,j]; pl[G_[:,j-1]]-=.55*f_[:,j-1]; pl[G_[:,j+1]]-=.30*f_[:,j+1]; j+=int(rg.integers(3,7))
        X=add(X+net.N(X)*(.0042*ps*pl)[:,None])
    X=add(drape(c,X,net,.0050*ps,ms,t["seed"],tilt=.5,ref=lay)); X=X if t["tucked"] else add(drape(c,X,net,.0030*ps,np.exp(-((y-(c.yh+.14*k))/(.05*k))**2)*(1-arm)*.6,t["seed"]+1,tilt=.15,wide=11.,long_=24.,ref=lay))
    for q in("_l","_r"): ids=np.unique(net.G["sleeve"+q][1:-1]); tq,aq,_=c.arm[q].coord(lay); m_=np.zeros(net.n); m_[ids]=.7; X=drape(c,X,net,.0060*ps,m_,t["seed"]+2,axis=(tq,aq),tilt=.8,wide=17.,long_=8.)
    X=add(seamfolds(net,X,lay,.0074*ps*(1-.75*np.exp(-(np.min([np.linalg.norm(lay-p,axis=1) for p in spots],0)/(.055*k))**2)),seed=t["seed"])); X=np.where(pin[:,None],X,hg.push(X,slv,offv*.85,3)); X=hg.back(X,A_); y=X[:,1]
    Se=Sewer(net,X,W); kit=Kit(model,"tee_"+t["cloth"],t["cloth"],t["color"],np.clip(np.array(t["color"])*t["thread"],0,1),"knit"); rib=model.material("tee_rib",FB.finish(FB.RAW["ribband"](np.array(t["color"])*.97)),rough=1.)
    C=wear(X,"tee",t["wear"]); cv=np.clip(-np.einsum("ij,ij->i",net.smooth(X,2,.7)-X,net.N(X))/.0018,-1,1); C=np.clip(C*(1+.09*cv)[:,None],0,1); ed=np.exp(-np.minimum.reduce([cKDTree(X[e]).query(X)[0] for e in(F[-1],K[-1],net.G["sleeve_l"][-1],net.G["sleeve_r"][-1])])/.012); C=C*(1-.05*t["wear"]*ed[:,None])
    for nm in net.G: g=net.G[nm]; uv=uvs(lay,g,center=0 if "sleeve" in nm else None); Se.panel(kit.tile,g,uv+(.37 if nm!="front" else 0),C)
    hb=kit.B["hem"]; sb=kit.B["seam"]; nbn=kit.B["neck"]
    for g in(F,K): Se.lining(kit.tile,g,"bottom",.0011,C,rows=2); (None if t["tucked"] else Se.seam(kit.trim,hb,(g,"bottom"),wa=.0225,h=.0007,C=C))
    for q in("_l","_r"): g=net.G["sleeve"+q]; Se.lining(kit.tile,g,"bottom",.0012,C,rows=2); Se.seam(kit.trim,hb,(g,"bottom"),wa=.0225,h=.0008,C=C); Se.seam(kit.trim,sb,(g,"top"),wa=.006,h=.0004,C=C)
    o=np.arange(41); cut=[o[:n-kn+1],o[n+kn:]]
    for ct in cut: Se.seam(kit.trim,sb,(F,"top"),(K,"top"),wa=.005,wb=.006,h=.0004,C=C,cut=ct)
    ins=o[n-kn:n+kn+1]
    for g in(F,K): Se.seam(kit.trim,nbn,(g,"top"),wa=.0085,h=.0004,C=C,cut=ins)
    # neck band: a doubled rib, a little shorter than the hole, so it stands to the neck
    lp=np.r_[F[0,n-kn:n+kn+1],K[0,n-kn+1:n+kn][::-1]]; l1=np.r_[F[1,n-kn:n+kn+1],K[1,n-kn+1:n+kn][::-1]]; A=X[lp]; r_=np.r_[0,np.cumsum(np.linalg.norm(np.roll(A,-1,0)-A,axis=1))]; m_=60; x_=np.linspace(0,r_[-1],m_,endpoint=False); cs=lambda Z,lin=0:(np.stack([np.interp(x_,r_,np.r_[Z[:,e],Z[0,e]]) for e in range(Z.shape[1])],-1) if lin else CubicSpline(r_,np.concatenate([Z,Z[:1]]),bc_type='periodic')(x_)); Wl,Cl=cs(W[lp],1),cs(C[lp],1); A=so.push(cs(A),off*.9,3); mid=A.mean(0); inn=unit((mid-A)*[1,0,1]); As=gaussian_filter1d(A,1.2,axis=0,mode='wrap'); tg=unit(np.roll(As,-1,0)-np.roll(As,1,0)); o_=unit(np.cross(so.normal(A),tg)); o_*=np.sign((o_*(inn+[0,.3,0])).sum(1))[:,None]; o_=unit(gaussian_filter1d(o_*.8+inn*.35+[0,.10,0],1.6,axis=0,mode="wrap")); hgt=t["band"]*k; R=[]; Nn=[]; base0=None
    for w,h in[(-.0055,-.0006),(-.0015,-.0002),(-.0004,.0014),(.12,.0020),(.45,.0019),(.85,.0017),(.96,.0012),(1.,.0002),(.96,-.0008),(.5,-.0010)]:
        d=w*hgt if w>=0 else w; b=A+o_*d; b=so.push(b,.0042,3); nn=so.normal(b); nn=unit(gaussian_filter1d(nn,1.5,axis=0,mode="wrap")); R.append(b+nn*h); Nn.append(nn*(1 if h>.0005 or w<0 else (.1 if h>0 else -1))+o_*(1. if w>=.96 else 0))
    if t.get('talk'): log('band',[(np.round(A[i],3).tolist(),np.round(o_[i],2).tolist(),np.round(R[4][i],3).tolist(),round(float(so(R[4][i:i+1])[0]),4)) for i in range(0,8,2)])
    R=gaussian_filter1d(np.stack(R),1.2,axis=1,mode="wrap"); R=np.concatenate([R,R[:,:1]],1); Nn=np.stack(Nn); Nn=np.concatenate([Nn,Nn[:,:1]],1); g_=np.cross(np.gradient(R,axis=0),np.gradient(R,axis=1)); g_=unit(g_); g_*=np.sign((g_*Nn).sum()); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R[3],axis=0),axis=1))]/.128; u*=round(u[-1])/u[-1]; v=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=-1).mean(1))]/.128; w_=np.concatenate([Wl,Wl[:1]]); Se.grid(rib,R,g_,np.repeat(w_[None],len(R),0),np.stack(np.meshgrid(u,v),-1),np.repeat(np.concatenate([Cl,Cl[:1]])[None],len(R),0)*np.r_[.6,.6,.85,np.ones(7)][:,None,None])
    edges=np.concatenate([X[F[-1]],X[K[-1]]]) if not t['tucked'] else np.array([[0,-9.,0]]); arms_=np.concatenate([X[net.G["sleeve"+q][-1]] for q in("_l","_r")]); bl=Se.L[-1]; return Se,dict(outer=(np.concatenate([X,bl['V']]),np.concatenate([net.F,bl['T']+len(X)])),edges=edges,arm_edges=arms_,neck=R[7],arm=np.concatenate([arm,np.zeros(len(bl['V']))]),W=np.concatenate([W,bl['W']]),hem=wy-.08 if t['tucked'] else hem+.06,top=c.yua,cuff={q:lerp(c.arm[q].at_pts[1],c.arm[q].at_pts[2],t['sleeve']) for q in('_l','_r')},name="tee",tucked=t["tucked"])
def spot(Se,G,r0,c0,x,y):
    """metres (x across, y down) round a place on a panel -> rows and columns"""
    r0_,c0_=int(np.clip(round(r0),1,len(G)-2)),int(np.clip(round(c0),1,G.shape[1]-2)); P=Se.P; ks=range(max(1,c0_-3),min(G.shape[1]-1,c0_+4)); du=np.mean([np.linalg.norm(P[G[r0_,j+1]]-P[G[r0_,j-1]])/2 for j in ks]); dv=np.mean([np.linalg.norm(P[G[j+1,c0_]]-P[G[j-1,c0_]])/2 for j in range(max(1,r0_-2),min(len(G)-1,r0_+5))]); return np.stack([np.clip(r0+np.asarray(y)/dv,0,len(G)-1.001),np.clip(c0+np.asarray(x)/du,0,G.shape[1]-1.001)],-1)
def pick(A,rc): from scipy.ndimage import map_coordinates as m; return np.stack([m(A[...,k],[rc[...,0],rc[...,1]],order=1,mode="nearest") for k in range(A.shape[-1])],-1)
def ribbon(Se,kit,G,rc,band,wa,wb,h,C,base=0.,u0=0.,closed=False,surf=None,ends=False):
    """stitched strip along any line drawn on a panel; surf: (points, normals, weights) if the line lies on a pocket instead"""
    P,N,W=(pick(Se.P[G],rc),unit(pick(Se.N[G],rc)),pick(Se.W[G],rc)) if surf is None else surf; c=pick(C[G],rc) if surf is None or surf[0].shape[0]==len(rc) else np.ones_like(P); t=unit(np.gradient(gaussian_filter1d(P,.6,axis=0,mode="nearest"),axis=0)); s=unit(np.cross(N,t)); e=.0009; D=np.r_[-wa,-wa+e,-wa*.35,wb*.35,wb-e,wb]; H=np.r_[-.0008,h,h,h,h,-.0008]; b=np.asarray(base)*np.ones(len(P)); Q=P[None]+s[None]*D[:,None,None]+N[None]*(H[:,None]+b[None]*np.r_[0 if ends else 1,1,1,1,1,0 if ends else 1][:,None])[...,None]; u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]/band[2]+u0; v=band[0]+D*band[1]; Se.grid(kit.trim,Q,np.repeat(N[None],6,0),np.repeat(W[None],6,0),np.stack(np.meshgrid(u,v),-1),c[None]*np.r_[.8,1,1,1,1,.8][:,None,None])
def pocket(Se,kit,G,r0,c0,w,h,C,point=0.,thick=.0016,bulge=.0015,n=(9,8),edge="edge",top=True,skew=0.,taper=1.,CS=None):
    """a sewn-on pocket or patch, w by h metres, its upper middle at row r0, column c0; stitched round its edge"""
    a=np.linspace(-1,1,n[1]); b=np.linspace(0,1,n[0]); A,Bb=np.meshgrid(a,b); f=lambda A,Bb:(A*w/2*(1-(1-taper)*Bb)+skew*Bb,Bb*(h+point*(1-np.abs(A)))); x,y=f(A,Bb); rc=spot(Se,G,r0,c0,x,y); P,M,W=Se.patch(kit.tile,G,rc,thick,np.stack([x,y],-1)/.256+.31,C,bulge=bulge); line=[]
    m=n[1]*2; o=np.ones; q=[(-o(9),np.linspace(0,1,9)),(np.linspace(-1,1,m)[1:],o(m-1)),(o(8),np.linspace(1,0,9)[1:])]+([(np.linspace(1,-1,m)[1:],0*o(m-1))] if top else []); ab=np.concatenate([np.stack(z,1) for z in q]); x,y=f(ab[:,0],ab[:,1]); rc=spot(Se,G,r0,c0,x,y); k=n[0]-1,n[1]-1; g=np.stack([ab[:,1]*k[0],(ab[:,0]+1)/2*k[1]],-1); inn=np.clip(g,.04,np.array(k)-.04); S=(pick(P,inn),unit(pick(M,inn)),pick(W,inn)); ribbon(Se,kit,G,rc,kit.B[edge],.0,.0095,.0009,C if CS is None else CS,surf=S); return P,M,W
def outline(Se,kit,G,r0,c0,w,h,C,edge="edge"):
    """a patch sewn flat on: only its stitched rim is seen"""
    o=np.ones; q=[(-o(20),np.linspace(0,1,20)),(np.linspace(-1,1,18)[1:],o(17)),(o(19),np.linspace(1,0,20)[1:]),(np.linspace(1,-1,18)[1:],0*o(17))]; ab=np.concatenate([np.stack(z,1) for z in q]); ribbon(Se,kit,G,spot(Se,G,r0,c0,ab[:,0]*w/2,ab[:,1]*h),kit.B[edge],.0,.0095,.0011,C)
def knob(Se,mat,p,n,w,r=.0085,up=.002,dome=.0016):
    n=unit(n); t=unit(np.cross(n,[0,1.,0])); b=np.cross(n,t); a=np.linspace(0,TAU,15); L=[(.001,up+dome*.4),(.45,up+dome*.4),(.62,up+dome),(.9,up+dome),(1.,up+dome*.3),(1.,-.001)]; Q=np.stack([p+r*k*(np.cos(a)[:,None]*t+np.sin(a)[:,None]*b)+n*h for k,h in L]); g=unit(np.cross(np.gradient(Q,axis=0),np.gradient(Q,axis=1))); g*=np.sign((g*n).sum()); Se.grid(mat,Q,g,np.repeat(np.repeat(w[None,None],len(L),0),15,1),np.zeros((len(L),15,2)),np.ones(Q.shape))
def softer(net,W,X,spots,r,n):
    """weights run over more slowly where limbs part: armpit, crotch"""
    f=np.exp(-(np.min([np.linalg.norm(X-p,axis=1) for p in spots],0)/r)**4)[:,None].astype(np.float32)
    for _ in range(n): W=W+(net.A@W-W)*(.75*f)
    return W
def stiff_waist(B,W,y,a,b):
    """a waistband is stiff: the same weights all round, none from the legs, so a belt stays on it when the hips turn"""
    leg=np.array([r_[:4] in("thig","shin","foot","toe_") for r_ in B.reg]); hip=next(i for i,r_ in enumerate(B.names) if B.reg[i]=="hips"); m=W[y>a].mean(0); m=m/m.sum(); m[hip]+=m[leg].sum(); m[leg]=0; f=sm(b,a,y)[:,None].astype(np.float32); return W*(1-f)+m[None]*f
def collar_of(V,P,gr):
    """height of the shoe's collar: the usual top round the ankle, not the tongue"""
    v=V[V[:,0]*np.sign(P["foot_l"][0])>0]; v=v[np.hypot(v[:,0]-P["foot_l"][0],v[:,2]-P["foot_l"][2])<.11]; a=np.floor((np.arctan2(v[:,0]-P["foot_l"][0],v[:,2]-P["foot_l"][2])/TAU+.5)*23.99).astype(int); return float(np.median([v[a==i,1].max() for i in range(24) if (a==i).any()]))-gr
def trousers(c,t,model,masks,log):
    B,so,k=c.B,c.so,c.k; P=B.P; jean=t["style"]=="jeans"; D=dict(jeans=dict(cloth="denim",color=[.40,.50,.63],thread=[1.0,.70,.27],waist=.105,fit=.007,room=0.,knee=.066,hem=.063,stack=.022,ease=.02,into=False),field=dict(cloth="ripstop",color=[.36,.36,.27],thread=[.30,.30,.22],waist=.120,fit=.011,room=.012,knee=.098,hem=.072,stack=.013,ease=.04,into=True))[t["style"]]; user=t.get("_user",{}); t={**t,**D,**user}
    gr=c.ground; mid=(np.abs(B.V[:,0]-c.cx)<.004)&(np.abs(B.g["leg_l"]-B.g["leg_r"])<.35)&(B.V[:,1]>c.yh-.20*k)&(B.V[:,1]<c.yh+.05); yx=float(B.V[mid,1].min()) if mid.sum()>2 else c.yh-.075*k; zx=float(np.median(B.V[mid&(B.V[:,1]<yx+.012),2])) if mid.sum()>2 else c.zs; yx-=t.get("drop_crotch",.014 if jean else .024)*k; X0=np.array([c.cx,yx,zx]); yw=c.yh+t["waist"]*k; off=t["fit"]; log("waistband top",round(yw,3),"crotch",round(yx,3))
    boot_=collar_of(c.shoes[0],P,gr) if c.shoes is not None else t['boot']; t['boot']=boot_; m,nu,nl=48,22,58 if not jean else 62; s=np.linspace(0,1,m+1); boot=t["boot"]*1. if t["boot"] else 0.; into=t["into"] and boot>0; net=Net(); out={}
    yc=yx+.080*k; tr=c.tr
    for q,sx in(("_l",1),("_r",-1)):
        J=np.array([P["thigh"+q],P["shin"+q],P["foot"+q],[P["foot"+q][0],gr,P["foot"+q][2]]]); ax=lambda y:np.stack([np.interp(y,J[::-1,1],J[::-1,0]),y,np.interp(y,J[::-1,1],J[::-1,2])],-1); la=-np.pi/2+TAU*s; yk,ya=J[1,1],J[2,1]
        yb=gr+boot+.048*k*(1-0); ye=np.full(m+1,yb) if into else gr+lerp(.030,.088,(np.clip(np.cos(la),-.3,1)+.3)/1.3)*k+t["lift"]
        u=np.linspace(0,1,nl+1)[:,None]; Y=yx*(1-u)+ye[None]*u; L=la[None]+0*Y; O=ax(Y); dr=np.stack([np.sin(L)*sx,0*L,np.cos(L)],-1); inner=np.maximum(-np.sin(L),1e-6); far=np.minimum(.17*k,np.where(np.sin(L)<-.02,(np.abs(O[...,0]-c.cx)-.003)/inner,9)); sh=(t["shoe_thick"]*sm(boot+gr+.01,boot+gr-.02,Y) if boot and not into and c.shoes is None else 0.); of=off+sh+t["room"]*k*sm(yk+.02,yx-.05*k,Y)*np.clip(1+.6*np.sin(L),.3,1); S=so.trace(O,dr,of,far); r=np.linalg.norm(S-O,axis=-1)
        hm=max(t["hem"],.084) if into else t["hem"]; rl=np.interp(Y,[gr+.02,gr+(yk-gr)*.45,yk,yx-.02],[hm*k,lerp(hm,t["knee"],.45)*k,t["knee"]*k,.03]); rl=rl*(1+.10*np.abs(np.cos(L))**2); r2=np.maximum(np.minimum(r,np.interp(Y,[gr+.02,ya+.03*k,yk,yx],[t["hem"]*k+.035,.2,.3,.3])),np.minimum(rl,far)); r2=gaussian_filter(r2,(1.5,1.2),mode="nearest"); 
        if into:
            bt_=gr+boot; Oc=O[-1:]*[1,0,1]+[0,bt_-.010,0]; rt=np.linalg.norm(so.trace(Oc,dr[-1:],.0032,far[-1:])-Oc,axis=-1); R0=np.minimum(t["hem"]*k*1.05,far); r2=np.maximum(np.minimum(r2,np.maximum(R0,np.linalg.norm(S-O,axis=-1))),R0*sm(bt_+.30,bt_+.10,Y)); e_=np.clip((np.arange(nl+1)-(nl-8))/8.,0,1); gx=np.interp(e_,[0,.2,.4,.55,.7,.85,1.],[1,1.0,.98,.88,.62,.25,0.])[:,None]; gy=np.interp(e_,[0,.2,.4,.55,.7,.85,1.],[.050,.022,-.006,-.024,-.031,-.024,-.004])[:,None]*k; gat=1+.13*np.sin(np.pi*np.clip((e_-.1)/.9,0,1))[:,None]*(np.abs(np.cos(la*4.5+sx+.7*np.sin(2*la)))**2*1.5-.6); m_e=(e_>0)[:,None]; Rb=np.minimum(r2[nl-8:nl-7],np.maximum(rt+.015*k,R0)); lw=sm(nl-17,nl-8,np.arange(nl+1))[:,None]; r2=np.where(m_e,rt+(Rb-rt)*gx*gat,np.maximum(r2*(1-lw)+np.minimum(r2,Rb)*lw,np.linalg.norm(S-O,axis=-1)*.0+Rb*.96)); O=np.where(m_e[...,None],O*[1,0,1]+(bt_+gy+.006*k*np.sin(2*la+sx*2)*np.clip(1-e_,0,1)[:,None]*(gy<.03))[...,None]*np.array([0,1.,0]),O)
        leg=O+dr*r2[...,None]; leg[:,-1]=leg[:,0]; leg[0,0]=leg[0,-1]=X0
        a=sx*np.pi*s; nA=int(round(nu*(yw-yc)/(yw-yx+.05))); y=np.linspace(yw,yc,nA+1)[:,None]; md=tr.mid(y[:,0]); R=tr.at(y+0*a,a[None]+0*y)+lerp(off+t["room"]*k,.0038,sm(yw-.130,yw-.045,y)); 
        for i in range(1,nA+1): R[i]=np.maximum(R[i],R[i-1]-(yw-yc)/nA*(.05 if not jean else .35))
        up=np.stack([md[:,:1]+R*np.sin(a),y+0*R,md[:,1:]+R*np.cos(a)],-1); v=np.linspace(0,1,nu-nA+1)[1:-1,None,None]; A,E=up[-1],leg[0]; h=np.array([0,1.,0])*.5*np.linalg.norm(E-A,axis=1)[:,None]; mix=(1-v)**3*A+3*(1-v)**2*v*(A-h*.65)+3*(1-v)*v*v*(E+h*.35*np.abs(np.sin(la))[:,None])+v**3*E; mix=so.push(mix,off,8); G0=np.concatenate([up,mix,leg]); out[q]=G0
    # one net: both halves share the rise, each leg closes at the inseam
    L_=net.new(out["_l"]); Rr=np.full(L_.shape,-1); L_[nu:,-1]=L_[nu:,0]; rs=np.arange(nu+1); Rr[rs,0]=L_[rs,0]; Rr[rs,-1]=L_[rs,-1]; f=Rr<0; Rr[f]=net.new(out["_r"][f][None])[0]; Rr[nu:,-1]=Rr[nu:,0]; net.P[L_[rs][:,[0,-1]],0]=c.cx; G={"_l":L_,"_r":Rr}; net.G=dict(leg_l=L_,leg_r=Rr); net.close(lambda n,p:np.where(p[:,1:2]>yc,np.stack([p[:,0]*0+c.cx,p[:,1],np.full(len(p),tr.mid(np.array(yc))[1])],-1),np.stack([np.interp(p[:,1],[P["foot"+n[-2:]][1],P["shin"+n[-2:]][1],yc],[P["foot"+n[-2:]][0],P["shin"+n[-2:]][0],P["thigh"+n[-2:]][0]]),p[:,1],np.interp(p[:,1],[P["foot"+n[-2:]][1],P["shin"+n[-2:]][1],yc],[P["foot"+n[-2:]][2],P["shin"+n[-2:]][2],P["thigh"+n[-2:]][2]])],-1)))
    hold=np.zeros(net.n,bool); [hold.__setitem__(g[:4],True) for g in G.values()]; [hold.__setitem__(g[-1],True) for g in G.values()]; side=np.zeros(net.n); side[L_]=1; side[Rr]=-1; side[L_[rs][:,[0,-1]]]=0
    def apart(Q): x=(Q[:,0]-c.cx)*side; Q=Q.copy(); Q[:,0]=np.where((side!=0)&(x<.0025),c.cx+.0025*side,Q[:,0]); Q[side==0,0]=c.cx; return Q
    ybt=gr+boot; offw=lambda Q,s_=.9:lerp(off*s_,.0038,sm(yw-.090,yw-.045,Q[:,1]))-(.006*sm(ybt+.025,ybt-.005,Q[:,1]) if into else 0); lay=net.P.copy()
    for _ in range(5): lay=net.smooth(lay,2,.5,hold); lay=apart(so.push(lay,offw(lay),2))
    y=lay[:,1]; ybt=gr+boot; cr=np.linalg.norm(lay-X0,axis=1); low=sm(yk+.02,yk-.12*k,y); st_=np.exp(-((y-(ybt+.055 if into else gr+.145*k))/(.050*k))**2); kn=np.exp(-((y-yk)/(.055*k))**2); hip=np.exp(-(cr/(.13*k))**2); F_=t["folds"]
    bag=np.zeros(net.n); [bag.__setitem__(g[-9:],1.) for g in G.values()]; st_=st_*(1-.75*bag) if into else st_
    base=st_.max(); Lz=(yx-gr); kr=1+F_*(.015+t["stack"]*k*2.2/(.10*k)*st_*.38+.05*kn+.05*hip); kr[hold]=1; kc=1+t["ease"]*sm(yw-.05,yx,y)+.02*st_
    ang=np.arctan2(lay[:,0]-np.interp(y,[P["foot_l"][1],P["shin_l"][1],P["thigh_l"][1]],[P["foot_l"][0],P["shin_l"][0],P["thigh_l"][0]])*np.where(side==0,1,side),lay[:,2]-np.interp(y,[P["foot_l"][1],P["shin_l"][1],P["thigh_l"][1]],[P["foot_l"][2],P["shin_l"][2],P["thigh_l"][2]])); q3=np.stack([np.sin(ang)*1.5,y*7,np.cos(ang)*1.5],-1)+side[:,None]*5+t["seed"]; ringw=np.cos(TAU*y/.042+1.7*np.sin(ang+side)+1.2*np.sin(2*ang+side*2)+2.6*noise3(q3,1)); ringk=np.abs(np.cos(np.pi*y/.046+1.1*np.sin(ang+side*2)+1.5*noise3(q3+9,2)))**2.6*1.7-.6; N0=net.N(lay)
    amp=F_*(.0085*st_*ringw+.0045*kn*ringk*sm(.1,-.5,np.cos(ang))+.0045*low*(1-st_)*noise3(q3*np.array([.8,.9,.8]),3)+.0035*sm(yk,yx,y)*sm(yx+.03,yx-.06,y)*noise3(q3*.9+4,1))
    def fan(X):
        d=np.zeros(len(X))
        for sx in(1,-1):
            for zz in(1,-1):
                an=np.array([c.cx+sx*.012,yx+.030*k,zx+zz*.09*k]); v=X-an; r=np.hypot(v[:,0],v[:,1]); f=np.arctan2(v[:,1],v[:,0]*sx); on=(v[:,0]*sx>-.004)&((X[:,2]-zx)*zz>.01); d+=on*(np.abs(np.cos((f*(8.5 if zz>0 else 7)+sx*.7+1.4*noise3(X*11+zz*3,1))/2))**2.4*1.7-.62)*sm(.02,.06,r)*sm(.19*k,.09*k,r)*sm(-.9,-.3,f)*sm(1.35,.9,f)
        return d
    wh=fan(lay); amp=amp+F_*.0042*wh; amp[hold]=0; pin=np.zeros(net.n,bool); [pin.__setitem__(g[:4],True) for g in G.values()]
    if not into: [pin.__setitem__(g[-3:],True) for g in G.values()]; amp[pin]=0
    if into: low_=np.zeros(net.n,bool); [low_.__setitem__(g,True) for g in[G["_l"][-1:],G["_r"][-1:]]]; pin|=low_; amp[low_]=0
    floor=ybt-.070 if into else None; hy=np.full(net.n,-9.); 
    if not into: [hy.__setitem__(g[-1],lay[g[-1],1]-.004) for g in G.values()]; hh=np.concatenate([g[-1] for g in G.values()]); hr=cKDTree(lay[hh][:,[0,2]])
    free=np.ones(net.n,bool); [free.__setitem__(g[-3:],False) for g in G.values()] if into else None
    def col(Q,X):
        f=so(Q); o_=offw(Q,.85); m_=f<o_; d_=so.normal(Q); Q=np.where(m_[:,None],Q+d_*np.minimum(o_-f,.02)[:,None],Q); Q=np.where(m_[:,None],X+(Q-X)*.6,Q)
        if into: Q[:,1]=np.where(free,np.maximum(Q[:,1],floor),Q[:,1])
        else: Q[:,1]=np.maximum(Q[:,1],hy)
        return apart(Q)
    X=fall(net,lay+N0*amp[:,None],lay,kr,kc,pin,col,steps=t["steps"],it=12,g=1.4,bend=.22 if jean else .16,shear=.32); X=apart(so.push(X+net.N(X)*(F_*(.0016*st_*ringw+.0034*kn*ringk*sm(.25,-.5,np.cos(ang))+(.0026 if jean else .0052)*wh)*~pin)[:,None],offw(X,.7),2))
    if not into: b_=(st_*.55)[:,None]; X=np.where(pin[:,None],X,apart(so.push(X*(1-b_)+net.smooth(X,2,.5,pin)*b_,offw(X,.7),2)))
    if into: Xs=net.smooth(X,2,.5,pin); b_=np.exp(-((X[:,1]-ybt-.03)/.035)**2)[:,None]*.25; X=X*(1-b_)+Xs*b_; X=np.where(pin[:,None],X,apart(so.push(X,offw(X,.8),3)))
    y=X[:,1]; fr_=.35+.65*(np.cos(ang)<.3); mk=(side!=0)*(.45*sm(yx+.05,yx-.05,y)+.45*low+.55*kn*fr_)*sm(ye.min()-.01,ye.min()+.05,y)*(~pin); X=apart(so.push(drape(c,X,net,(.0042 if jean else .0062)*F_,mk,t['seed']+2,axis=(lay[:,1],ang),tilt=.95,wide=13.,long_=7.5),offw(X,.7),2)); fl_=np.exp(-((X[:,0]-c.cx)/.014)**2)*(side!=0)*sm(yx+.01,yx-.02,y)
    for _ in range(4): X=apart(X+(net.A@X-X)*(.6*fl_)[:,None])
    zone=np.full(net.n,3); zone[np.unique(Rr)]=4; zone[side==0]=0; zone[(X[:,1]>c.yh+.02)]=0; W=stiff_waist(B,softer(net,weights(c,X,zone,net,12,masks),X,[X0,X0+[0,0,.07*k],X0-[0,0,.07*k]],.115*k,70),X[:,1],yw-.046,yw-.105); Se=Sewer(net,X,W); kit=Kit(model,"trousers_"+t["cloth"],t["cloth"],t["color"],t["thread"],"jean" if jean else "work"); hard=model.material("trousers_buttons",color=(.46,.27,.14) if jean else (.05,.05,.035),rough=.38 if jean else .5); model.j["materials"][hard]["pbrMetallicRoughness"]["metallicFactor"]=.85 if jean else 0.
    # wear: thighs, knees, seat and ridges rubbed light, seams and hollows dark
    y=X[:,1]; fr=sm(-.2,.9,np.cos(ang)); w=t["wear"]; cv=np.einsum("ij,ij->i",net.smooth(X,3,.7)-X,net.N(X)); cv=np.clip(-cv/.0022,-1,1); th=fr*np.exp(-((y-lerp(yk,yx,.62))/(.13*k))**2); knl=fr*np.exp(-((y-yk)/(.060*k))**2); seat=sm(.2,1,-np.cos(ang))*np.exp(-((y-yx-.03)/(.08*k))**2); n1=noise3(X*7,1); n2=fbm(X*14,3,2); he=np.exp(-np.min([np.linalg.norm(X-X[g[-1]].mean(0),axis=1)*0+np.maximum(y-ye.min(),0) for g in G.values()],0)/.018)
    if jean: wa=np.clip(.30+w*(.62*th+.52*knl+.34*seat+.26*cv+.16*n1+.10*n2)+w*.55*np.clip(wh,-.6,1)*sm(yx-.05,yx+.02,y)*fr,0,1.05); C=lerp(np.array([.30,.35,.47]),np.array([1.,1.,1.]),wa[:,None])
    else: wa=np.clip(.62+w*(.30*knl+.16*th+.18*seat+.17*cv+.10*n1+.08*n2),0,1.05); C=lerp(np.array([.50,.50,.52]),np.array([1.,1.,.98]),wa[:,None])
    CS=lerp(C,np.ones_like(C),.45 if jean else .34); C=C*(1-w*.28*he[:,None]*np.array([.75,.9,1.1]))*wear(X,"t",.6*w,4)
    hm=m//2; bands=kit.B
    for q,g in G.items():
        uv=uvs(lay,g); Se.panel(kit.tile,g,uv+(.21 if q=="_l" else .63),C); A,Z=g[:,:hm+1],g[:,hm:]; e=nu if not into else nu; Se.seam(kit.trim,bands["single" if jean else "fell"],(A[2:],"right"),(Z[2:],"left"),wa=.008,wb=.008,h=.0008,C=CS); Se.seam(kit.trim,bands["fell"],(g[nu:],"left"),(g[nu:],"right"),wa=.0085,wb=.0085,h=.0010,C=CS)
        if not into: Se.lining(kit.tile,g,"bottom",.0022,C,rows=3); Se.seam(kit.trim,bands["hem"],(g,"bottom"),wa=.0165 if jean else .021,h=.0016,C=CS)
        Se.lining(kit.tile,g,"top",.0025,C,rows=2); Se.seam(kit.trim,bands["waist"],(g,"top"),wa=.040,h=.0018,C=CS)
    for e,nm in((0,"single"),(-1,"fell")): cut=slice(3,nu+1); Se.seam(kit.trim,bands[nm],(L_[3:nu+1],"left" if e==0 else "right"),(Rr[3:nu+1],"left" if e==0 else "right"),wa=.0085,wb=.0085,h=.0010,C=CS)
    wrow=float(np.interp(yw-.040,-0+X[L_[:12,hm],1][::-1],np.arange(12)[::-1])); loops=t["loops"]; lift=.0085 if t["belt"] else .0032
    for q,g in G.items():
        for c0 in([m*.13,m*.50,m*.80] if jean else [m*.12,m*.34,m*.58,m*.82]): n_=9; a_=np.linspace(0,1,n_); rc=spot(Se,g,0,c0,0*a_,.0005+a_*.047); ribbon(Se,kit,g,rc,bands["loop"],.006,.006,.0016,CS,base=.0018+lift*np.sin(np.pi*np.clip(a_*1.02,0,1))**.45)
    rc=spot(Se,L_,0,0,np.array([.014]),np.array([.021])); knob(Se,hard,pick(X[L_],rc)[0],pick(Se.N[L_],rc)[0],pick(W[L_],rc)[0],.0088,.003)
    a_=np.linspace(0,1,14); fx=.034*np.where(a_<.7,1,np.sqrt(np.clip(1-((a_-.7)/.3)**2,0,1))); rc=spot(Se,L_,wrow,0,np.maximum(fx,.002),.004+a_*.125*k); ribbon(Se,kit,L_,rc,bands["edge"],.0,.0095,.0006,CS)
    for q,g in G.items():
        if jean:
            a_=np.linspace(0,1,15); x=lerp(m*.17,m*.475,a_); d=.012+.062*k*a_**2.4; du=np.linalg.norm(X[g[4,6]]-X[g[4,5]]); dv=np.linalg.norm(X[g[5,8]]-X[g[4,8]]); rc=np.stack([wrow+d/dv,x],-1); ribbon(Se,kit,g,rc,bands["edge"],.0,.0095,.0011,CS)
            x=np.linspace(hm+.2,m-.05,15); d=lerp(.036,.062,np.linspace(0,1,15))*k; ribbon(Se,kit,g,np.stack([wrow+d/dv,x],-1),bands["fell"],.008,.008,.0010,CS)
            if q=="_r": pocket(Se,kit,g,wrow+.007/dv,m*.40,.062*k,.030*k,C,bulge=.0006,thick=.0012,n=(5,6),CS=CS)
            P_,M_,W_=pocket(Se,kit,g,wrow+.072*k/dv,m*.755,.142*k,.128*k,C*.985,point=.018,thick=.0024,bulge=.002,taper=.90,CS=CS)
            for s_ in(-1,1): j=0 if s_<0 else -1; knob(Se,hard,P_[1,1 if s_<0 else -2],M_[1,1 if s_<0 else -2],W_[1,1 if s_<0 else -2],.0035,.0012,.0012)
        else:
            dv=np.linalg.norm(X[g[5,8]]-X[g[4,8]]); a_=np.linspace(0,1,12); ribbon(Se,kit,g,np.stack([wrow+(.004+.155*k*a_)/dv,lerp(m*.27,m*.44,a_)],-1),bands["edge"],.0,.0095,.0014,C)
            yk_r=float(np.interp(-yk,-X[g[:,hm],1],np.arange(len(g)))); pr=float(np.interp(-(yx-.045*k),-X[g[:,hm],1],np.arange(len(g))))
            outline(Se,kit,g,yk_r-.135*k/.0135,m*.25,.215*k,.27*k,CS)
            pocket(Se,kit,g,pr+.030*k/.0135,m*.52,.175*k,.185*k,C*.985,bulge=.0085,thick=.0045,n=(10,9)); fp=pocket(Se,kit,g,pr,m*.52,.190*k,.068*k,C,bulge=.004,thick=.0105,n=(6,9))
            for i in(1,-2): knob(Se,hard,fp[0][3,i],fp[1][3,i],fp[2][3,i],.0075,.0012)
            pocket(Se,kit,g,wrow+.075*k/dv,m*.76,.145*k,.055*k,C,bulge=.002,thick=.0035,n=(6,11),point=.008)
    edges=np.concatenate([X[g[-1]] for g in G.values()]+[X[g[0]] for g in G.values()]) if not into else np.concatenate([X[g[0]] for g in G.values()]); info=dict(outer=(X,net.F),W=W,edges=edges,name="trousers",thick=.0035,waist=yw,hem=float(max(X[g[-1],1].max() for g in G.values())),open=not into,loops=(yw-.040,yw)); log("belt: loops from",round(yw-.045,3),"to",round(yw,3),"m"); return Se,info
def jacket(c,t,model,masks,log):
    B,so,k=c.B,c.so,c.k; P=B.P; H=c.yh-c.ground; jean=t["cloth"]=="denim"; user=t.get("_user",{}); t={**t,**(dict(color=[.40,.50,.63],thread=[1.0,.70,.27]) if jean else {}),**user}; hem=c.ground+t["hem"]*H; off=t["fit"]+t["under"]; net=Net(); nk=P["neck"]; q_=np.linspace(0,TAU,24,endpoint=False); nb=np.median(np.linalg.norm((so.trace(np.stack([np.full(24,nk[0]),np.full(24,nk[1]+.03*k),np.full(24,nk[2]+.01*k)],-1),np.stack([np.sin(q_),0*q_,np.cos(q_)],-1),0.,.14)-[nk[0],nk[1]+.03*k,nk[2]+.01*k])[:,[0,2]],axis=1))
    neck=dict(half=nb+t["neck_open"]*k,front=t["neck_front"]*k,back=.018*k); nc=44; hf=nc//2; nt,nlw=22,30; ta=np.abs(np.cos(np.linspace(-np.pi/2,np.pi/2,nc+1))); F,K=torso(c,net,off,hem,nt,nlw,nc,neck,shoulder=t["shoulder"]*k,taper=.30-.22*ta,ease=.004,deep=.012*k); kn=net.ref["kn"]
    for q in("_l","_r"): lb=c.arm[q]; te=lb.at_pts[3]+t["sleeve"]*k; sleeve(c,net,q,off,te-.006,t["rings"],.011,lean=.35)
    # open the front: two panels with their own edges, pushed aside
    D=net.P[F].copy(); cr=net.new(D[:,hf:hf+1])[:,0]; FR=F[:,:hf+1].copy(); FR[:,-1]=cr; FL=F[:,hf:]; yy=D[:,hf,1]; op=np.interp(yy,[hem,c.yh+.10*k,c.yua,D[0,hf,1]],np.array(t["open"])[::-1])*k; jn=min(hf-1,kn+4)
    for r in range(len(F)):
        for G_,cols in((FL,np.arange(hf,hf+jn+1)),(FR,np.arange(hf,hf-jn-1,-1))):
            p=D[r,cols]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; x=lerp(op[r],l[-1],np.linspace(0,1,len(cols))); x=np.minimum(x,l[-1]); ids=G_[r,np.arange(0,jn+1)] if G_ is FL else G_[r,::-1][np.arange(0,jn+1)]; net.P[ids]=np.stack([np.interp(x,l,p[:,e]) for e in range(3)],-1)
    del net.G["front"]; net.G["front_l"],net.G["front_r"]=FL,FR; net.close(lambda n,p:(np.array([c.cx,0,c.tr.mid(np.array(c.yua))[1]])*[1,0,1]+p*[0,1,0]*np.array([1,.8,1])) if "sleeve" not in n else c.arm[n[-2:]].ip(c.arm[n[-2:]].c,c.arm[n[-2:]].coord(p)[0]))
    SL={q:net.G["sleeve"+q] for q in("_l","_r")}; lay=net.P.copy(); hold=np.zeros(net.n,bool); hold[FL[0]]=True; hold[FR[0]]=True; hold[K[0]]=True; hold[FL[:,0]]=True; hold[FR[:,-1]]=True; arm=np.zeros(net.n); [arm.__setitem__(np.unique(g[1:]),1) for g in SL.values()]; und=t["fit"]*.75
    for _ in range(4): lay=net.smooth(lay,2,.45,hold); lay=so.push(lay,und,2)
    # cuffs decide how the sleeve ends
    tt=np.full(net.n,-1.); aa=np.zeros(net.n); cuffR={}
    for q,g in SL.items():
        lb=c.arm[q]; a_=lb.coord(lay[g[-1,:-1]])[1]; te=lb.at_pts[3]+t["sleeve"]*k; rr=lb.rad(np.full(len(a_),te-.03),a_); rr=np.maximum(rr,lb.rad(np.full(len(a_),te),a_)*.96); rr=gaussian_filter1d(.6*rr+.4*rr.mean(),2,mode="wrap")+t["cuff_ease"]; cuffR[q]=(a_,rr,te)
        ids=np.unique(g[1:]); tq,aq,_=lb.coord(lay[ids]); tt[ids]=te-tq
        for j,dt in((-1,.008),(-2,.024),(-3,.040)): lay[g[j]]=np.concatenate([lb.pos(np.full(len(a_),te-dt),a_,0.,r=rr-.002)]*2)[:len(a_)+1]
    y=lay[:,1]; low=sm(c.yua,c.yua-.10*k,y)*(1-arm); el={q:c.arm[q] for q in SL}; ek=np.zeros(net.n); up_=np.zeros(net.n)
    for q,g in SL.items(): ids=np.unique(g[1:]); tq,aq,_=c.arm[q].coord(lay[ids]); e_=c.arm[q].at_pts[2]; ek[ids]=np.exp(-((tq-e_)/.055)**2); up_[ids]=sm(.03,.10,tq)
    cuf=np.where(tt>=0,sm(.16,.06,tt)*sm(.035,.05,tt),0); spots=[np.array([c.cx+sx*(c.xs-.005),c.yua+.02*k,c.zs]) for sx in(1,-1)]; dp=np.min([np.linalg.norm(lay-p,axis=1) for p in spots],0); gus=np.exp(-(dp/(.09*k))**2); fo=t["folds"]
    kr=1+.008*low+arm*(.012+.05*ek+.015*cuf)*fo+.03*gus; kc=1+t["ease"]*low+arm*(.02*up_)+.03*gus
    pin=np.zeros(net.n,bool); pin[K[0,hf-kn:hf+kn+1]]=True; pin[FL[0,:kn+1]]=True; pin[FR[0,-kn-1:]]=True; [pin.__setitem__(g[-3:],True) for g in SL.values()]; slv=arm>0; fe=np.r_[FL[:,0],FR[:,-1]]
    zone=np.zeros(net.n,int); zone[np.unique(SL["_l"][1:])]=1; zone[np.unique(SL["_r"][1:])]=2; W=softer(net,weights(c,lay,zone,net,14,masks),lay,spots,.105*k,45)
    hg=Hang(B,B.hang,c,min([hem]+[(B.hang[B.names.index(n_)]@np.r_[P["hand"+q],1])[1] for q in("_l","_r") for n_ in B.names if B.P["hand"+q] is not None and np.allclose(B.joints[B.names.index(n_)],P["hand"+q])])-.09,P["neck"][1]+.12*k); [hg.wear(*w_) for w_ in c.worn]; tops={}
    for q,g in SL.items():                                     # the cuff is stiff: one weight, and no cloth slides over it
        lb=c.arm[q]; te=cuffR[q][2]; i_=np.where(masks[1 if q=="_l" else 2])[0]; tc=lb.coord(B.V[i_])[0]; i_=i_[np.abs(tc-(te-.045))<.012]; big=np.zeros(B.nb); np.add.at(big,B.J[i_].ravel(),B.W[i_].ravel()); big/=big.sum(); W[g[-3:]]=big; Am=hg.mats(big[None]); tops[q]=(np.unique(g[1:-3]),hg.to(lb.ip(lb.c,np.array([te-.062])),Am)[0],Am[0,:3,:3]@unit(lb.ip(lb.D,np.array([te-.03])))[0])
    hg.inner=dp<.078*k; A_=hg.mats(W); Lh=hg.to(lay,A_); N0=net.N(Lh); ring=np.zeros(net.n); eds=cKDTree(np.concatenate([lay[fe],lay[FL[-1]],lay[FR[-1]],lay[K[-1]]])).query(lay)[0]; undv=und+.0045*np.exp(-(eds/.05)**2)*(1-arm)
    for q,g in SL.items(): ids=np.unique(g[1:]); tq,aq,_=c.arm[q].coord(lay[ids]); ring[ids]=np.cos(TAU*tq/.052+1.6*np.sin(aq+1)+1.1*np.sin(2*aq)+2.4*noise3(np.stack([np.sin(aq)*1.5,tq*8,np.cos(aq)*1.5],-1)+t["seed"],1))
    amp=fo*(ring*(.0060*ek+.0020*cuf+.0018*up_)+low*(.006*noise3(lay*np.array([13,4,13])+2,1)+.004*noise3(lay*np.array([18,14,18]),2))); amp[pin]=0; st=np.where(pin[:,None],Lh,seamfolds(net,Lh+N0*amp[:,None],lay,.007*fo,seed=t["seed"]+2))
    def col(Q,X):
        g_=hg.trunk(Q); m0=slv&(Q[:,1]<=hg.yp+.022)&(np.abs(g_)<.016)&(dp>.10*k)&(Q[:,1]<hg.yp-.02); Q=np.where(m0[:,None],Q+hg.trunk.normal(Q)*np.clip(.016-g_,0,.01)[:,None]*.5,Q)       # the hanging sleeve stays outside the jacket
        f,D=hg.near(Q,slv); m=f<undv; Q=np.where(m[:,None],Q+D*np.minimum(undv-f,.02)[:,None],Q); Q=np.where(m[:,None],X+(Q-X)*.5,Q)
        for ids,p,ax in tops.values(): Q[ids]-=ax*np.maximum((Q[ids]-p)@ax,0)[:,None]
        return Q
    hg.crease(lay,c,.058*k); undv=undv-.024*hg.w; col_=col; col=lambda Q,X:col_(hg.tuck(Q),X)
    X=fall(net,st,lay,kr,kc,pin,col,steps=t["steps"],it=12,g=1.1,bend=.24,shear=.34); X=np.where(pin[:,None],X,net.smooth(X,1,.3)); g3=(.85*np.exp(-(dp/(.08*k))**2))[:,None]*~pin[:,None]; X=X*(1-g3)+net.smooth(X,8,.6)*g3; y=lay[:,1]; add=lambda Y:np.where(pin[:,None],X,Y); stf=1-.8*np.exp(-(eds/.03)**2)*(1-arm)
    X=add(X+net.N(X)*(fo*ring*(.0018*ek+.0008*cuf+.0008*up_))[:,None]); X=add(drape(c,X,net,.0052*fo,stf*(1-arm)*(.22+.78*sm(c.yua+.03*k,c.yua-.08*k,y))*sm(c.ysh+.02,c.ysh-.05*k,y)*sm(hem+.02,hem+.07*k,y),t["seed"]+3,tilt=.45,wide=19.,long_=6.,ref=lay))
    for q in SL: ids=np.unique(SL[q][1:-3]); tq,aq,_=c.arm[q].coord(lay); m_=np.zeros(net.n); m_[ids]=.45+.5*ek[ids]-.2*cuf[ids]; X=add(drape(c,X,net,.0050*fo,m_,t["seed"]+4,axis=(tq,aq),tilt=.6,wide=17.,long_=15.))
    X=add(seamfolds(net,X,lay,.0062*fo*(1-.75*np.exp(-(dp/(.06*k))**2)),seed=t["seed"]+2)); X=add(col_(X.copy(),X)); X=add(hg.push(X,slv,undv*.85,3)); X=hg.back(X,A_); Np=net.N(X)
    Se=Sewer(net,X,W); kit=Kit(model,"jacket_"+t["cloth"],t["cloth"],t["color"],t["thread"],"jean" if jean else "work"); hard=model.material("jacket_buttons",color=(.42,.25,.13) if jean else (.10,.075,.045),rough=.38); model.j["materials"][hard]["pbrMetallicRoughness"]["metallicFactor"]=.85 if jean else .3; bd=kit.B; w=t["wear"]
    cv=np.einsum("ij,ij->i",net.smooth(X,3,.7)-X,Np); cv=np.clip(-cv/.0022,-1,1); e_all=np.concatenate([X[fe],X[FL[-1]],X[FR[-1]],X[K[-1]]]); ed=np.exp(-cKDTree(e_all).query(X)[0]/.014); elb=np.zeros(net.n); [elb.__setitem__(np.unique(g[1:]),1) for g in SL.values()]; elb=elb*ek*np.clip(-(X[:,2]-c.zs)*18+.3,0,1); sh_=np.exp(-((X[:,1]-c.ysh-.04*k)/(.05*k))**2)
    wa=np.clip((.42 if jean else .60)+w*(.24*cv+.30*elb+.22*sh_+.12*noise3(X*7,1)+.10*fbm(X*14,3,2)+.16*ed),0,1.05); C=lerp(np.array([.34,.39,.51]) if jean else np.array([.52,.52,.52]),np.array([1.,1.,1.]),wa[:,None])*wear(X,"j",.6*w,7); CS=lerp(C,np.ones_like(C),.45 if jean else .34); un=t["thick"]
    for nm,g in net.G.items(): uv=uvs(lay,g,center=0 if("sleeve" in nm or nm=="front_l") else(g.shape[1]-1 if nm=="front_r" else None)); Se.panel(kit.tile,g,uv+dict(front_l=0,front_r=.31,back=.62).get(nm,.17),C if not t.get('paint') else C*np.array(dict(front_l=[1,.3,.3],front_r=[1,.3,.3],back=[.3,.3,1]).get(nm,[.3,1,.3])))
    for g in(FL,FR,K): Se.lining(kit.tile,g,"bottom",un,C,rows=2); Se.seam(kit.trim,bd["waist"],(g,"bottom"),wa=.040,h=.0020,C=CS)
    for g,sd in((FL,"left"),(FR,"right")): Se.lining(kit.tile,g,sd,un,C,rows=3); Se.seam(kit.trim,bd["placket"],(g,sd),wa=.034,h=.0018,C=CS)
    o=np.arange(nt+nlw+1); lo_=o[nt:]; Se.seam(kit.trim,bd["fell"],(FL[nt:],"right"),(K[nt:],"right"),wa=.0085,wb=.0085,h=.0010,C=CS); Se.seam(kit.trim,bd["fell"],(FR[nt:],"left"),(K[nt:],"left"),wa=.0085,wb=.0085,h=.0010,C=CS)
    Se.seam(kit.trim,bd["fell"],(FL[:,kn:],"top"),(K[:,hf+kn:],"top"),wa=.0085,wb=.0085,h=.0010,C=CS); Se.seam(kit.trim,bd["fell"],(FR[:,:hf-kn+1],"top"),(K[:,:hf-kn+1],"top"),wa=.0085,wb=.0085,h=.0010,C=CS)
    rt=nt; arms_=[]
    for q,g in SL.items():
        f_,col_=(FL,-1) if q=="_l" else (FR,0); n2=rt; half1=g[:,n2:]; half2=g[:,:n2+1]; sd="right" if q=="_l" else "left"
        # armhole seam lies on the body panels, the sleeve starts under it
        Se.seam(kit.trim,bd["fell"],(f_[:nt+1],sd),(half1,"top"),wa=.0105,wb=.0035,h=.0013,C=CS); Kc=K[:nt+1]; g2=half2[:,::-1]; Se.seam(kit.trim,bd["fell"],(Kc,sd),(g2,"top"),wa=.0105,wb=.0035,h=.0013,C=CS)
        Se.seam(kit.trim,bd["single"],(g[1:-2],"left"),(g[1:-2],"right"),wa=.0065,wb=.0065,h=.0008,C=CS)
        lb=c.arm[q]; a_,rr,te=cuffR[q]; pr=[(-.0585,-.0030),(-.0580,.0022),(-.0565,.0036),(-.030,.0038),(-.0025,.0036),(-.0004,.0028),(.0006,.0010),(0.,-.0010),(-.004,-.0018),(-.034,-.0020)]; Q=np.stack([lb.pos(np.full(len(a_),te+x),a_,0.,r=rr+o_) for x,o_ in pr]); Q=np.concatenate([Q,Q[:,:1]],1); cx=Q.mean(1,keepdims=True); ou=unit(Q-cx)*np.array([1,1,1,1,1,1,.2,-1,-1,-1])[:,None,None]; Nq=np.cross(np.gradient(Q,axis=0),np.gradient(Q,axis=1)); Nq=unit(Nq); Nq*=np.sign((Nq*ou).sum()); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q[3],axis=0),axis=1))]/.256; vb,vm,_=bd["cuff"]; v=vb+np.array([x for x,_ in pr])*vm; v[-2:]=v[-3]-np.array([.012,.12]); i_=np.where(masks[1 if q=="_l" else 2])[0]; tc=lb.coord(B.V[i_])[0]; i_=i_[np.abs(tc-(te-.045))<.012]; big=np.zeros(B.nb); np.add.at(big,B.J[i_].ravel(),B.W[i_].ravel()); big/=big.sum(); Wc=np.repeat(np.repeat(big[None,None].astype(np.float32),len(pr),0),Q.shape[1],1); cc=np.repeat(np.repeat(CS[g[-2]].mean(0)[None,None],len(pr),0),Q.shape[1],1)*np.array([.6,.85,1,1,1.03,1.05,.95,.7,.6,.5])[:,None,None]; Se.grid(kit.trim,Q,Nq,Wc,np.stack(np.meshgrid(u,v),-1),cc); W[g[-3:]]=big; arms_.append(Q[5]); jx=int(np.argmin(np.abs(np.angle(np.exp(1j*(a_-(2.2 if q=="_l" else -2.2))))))); knob(Se,hard,Q[3,jx],unit(ou[3,jx]),big.astype(np.float32),.0078,.0015)
    # yoke, chest pockets with flaps, buttons
    side_=lambda g,sd:g if sd=="left" else g[:,::-1]
    for g,sd in((FL,"left"),(FR,"right")):
        ga=side_(g,sd); row=lambda h:float(np.interp(-h,-X[ga[:,hf//3],1],np.arange(len(ga)))); yo=c.yua+t["yoke"]*k; ry=row(yo); n_=32; cc=np.linspace(.034/.0125,hf-.9,n_); ribbon(Se,kit,ga,np.stack([ry+.6*np.sin(np.linspace(0,np.pi,n_))*0+np.linspace(0,-.6,n_),cc],-1),bd["fell"],.0075,.0075,.0010,CS,base=.0010)
        dx=np.mean([np.linalg.norm(X[ga[int(ry)+2,j+1]]-X[ga[int(ry)+2,j]]) for j in range(4,hf-3)]); pw=min(.112*k,((hf*dx)-.034-.030)*.80); c0=(.034+(hf*dx-.034)*.43)/dx; pocket(Se,kit,ga,ry+.018/.012,c0,pw,.128*k,C*.985,point=.014,bulge=.0035,thick=.0034,n=(11,9),CS=CS); fl=pocket(Se,kit,ga,ry+.004/.012,c0,pw+.007,.045*k,C,point=.016,bulge=.0025,thick=.0058,n=(6,8),CS=CS); mm=fl[0].shape[1]//2; p_,n__,w_=[(z[-2,mm]+z[-2,mm-1])/2 for z in fl]; knob(Se,hard,p_,n__,w_,.0075,.0015)
        hs=np.linspace(X[ga[0,0],1]-.022,hem+.020,t["buttons"])
        for h in hs:
            r_=float(np.interp(-h,-X[ga[:,0],1],np.arange(len(ga)))); rc=spot(Se,ga,r_,0,np.array([.0175]),np.array([0.])); p_,n__,w_=pick(X[ga],rc)[0],unit(pick(Se.N[ga],rc))[0],pick(W[ga],rc)[0]
            if g is FL: knob(Se,hard,p_,n__,w_,.0085,.0035)
            else: xb=np.linspace(-.009,.009,5); ribbon(Se,kit,ga,spot(Se,ga,r_,0,.0175+xb,0*xb),bd["edge"],.0022,.0022,.0024,CS*.55)
    rb=float(np.interp(-(c.yua+t["yoke"]*k+.02*k),-X[K[:,hf],1],np.arange(len(K)))); xx=np.linspace(.9,nc-.9,60); ribbon(Se,kit,K,np.stack([rb+1.6*np.exp(-((xx-hf)/7)**2),xx],-1),bd["fell"],.0075,.0075,.0010,CS,base=.0010)
    if jean:
        for s_ in(-1,1): z=np.linspace(0,1,24); ribbon(Se,kit,K,np.stack([lerp(rb+.6,len(K)-4.2,z),hf+s_*lerp(12,7,z)],-1),bd["fell"],.0085,.0085,.0010,CS)
    # collar: a slab that stands at the neck and falls over
    so2=so; lp=np.r_[FL[0,:kn+1],K[0,hf:hf+kn][::-1],K[0,hf-kn+1:hf][::-1],FR[0,::-1][:kn+1][::-1]]; A=X[lp]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(A,axis=0),axis=1))]; mm=54; x=np.linspace(0,l[-1],mm); A=np.stack([np.interp(x,l,A[:,e]) for e in range(3)],-1); A=gaussian_filter1d(np.concatenate([2*A[:1]-A[12:0:-1],A,2*A[-1:]-A[-2:-14:-1]]),2.6,axis=0)[12:-12]; Wk=np.stack([np.interp(x,l,W[lp][:,e]) for e in range(B.nb)],-1); Wk=gaussian_filter1d(Wk,2,axis=0,mode="nearest"); Ck=np.stack([np.interp(x,l,CS[lp][:,e]) for e in range(3)],-1); a,b=scatter(X,net.F,90000); so2.add(a,b,.002); nc_=np.array([nk[0],0,nk[2]+.01*k]); fr=np.abs(np.linspace(-1,1,mm)); A=so2.push(A,.002,2)
    n0=so2.normal(A); tg=unit(np.gradient(A,axis=0)); out=unit(np.cross(n0,tg)); out*=np.sign((out*((A-nc_)*[1,0,1])).sum(1))[:,None]; out=unit(gaussian_filter1d(out,4,axis=0,mode="nearest")); L_=(t["collar"]+.013*sm(.55,1.,fr)**2)*k; cs=t["stand"]*k*(1-.35*sm(.6,1,fr)); inn=-out; upv=unit(inn*.80+np.array([0,1.,0])*.80); S=[]; hug=lambda p:p-so2.normal(p)*(np.clip(so2(p)-.0065,0,.025)*.85)[:,None]
    for z in(-.12,.25,.6,.88): p=A+upv*(cs*z)[:,None]; p=hug(p) if z>.3 else p; S.append(np.where(so2(p)[:,None]<.004,so2.push(p,.004,3),p))
    top_=S[-1]; crest=top_+np.array([0,1.,0])*(cs*.16)[:,None]+out*.0040; S.append(crest); p=top_-np.array([0,1.,0])*(cs*.02)[:,None]+out*.0095; S.append(p); d=out.copy(); q0=A+out*.010; f0=so2.push(q0,.007,3); S.append(lerp(p,f0,.62)+out*.0045); nst=6; p=f0
    for j in range(nst):
        n_=so2.normal(p); d=unit(d-n_*(d*n_).sum(1,keepdims=True)); p=p+d*(L_/nst)[:,None]; p=p+so2.normal(p)*np.clip(.0065-so2(p),-.004,.02)[:,None]; S.append(p)
    S=np.stack(S); S1=np.concatenate([2*S[:,:1]-S[:,10:0:-1],S,2*S[:,-1:]-S[:,-2:-12:-1]],1); S=gaussian_filter1d(S1,2.4,axis=1)[:,10:-10]; Wg=np.repeat(Wk[None],len(S),0); sd_=np.concatenate([np.repeat(inn[None],4,0),np.repeat([upv],1,0),np.repeat(out[None]*.7+[0,.7,0],len(S)-5,0)]); up,Nu=slab(Se,kit.tile,S,Wg,.0030,np.repeat(np.clip(Ck*1.03,0,1)[None],len(S),0),side=sd_)
    e_=np.concatenate([up[-1:0:-1,0][:6][::-1][:0],up[-1]]); ribbon(Se,kit,None,None,bd["edge"],.0,.0095,.0006,None,surf=(lerp(up[-1],up[-2],.06),Nu[-1],Wk)) if False else None
    edges=np.concatenate([X[fe],X[FL[-1]],X[FR[-1]],X[K[-1]]]); return Se,dict(outer=(X,net.F),edges=edges,arm_edges=np.concatenate(arms_),neck=A,cuff={q:cuffR[q][2] for q in cuffR},W=W,name="jacket")
def hide(V,N,cloth,edges,margin,reach=.05,back=.012,deep=-.0005):
    """points under a garment and further than margin from its open edges"""
    P,F=cloth; a=P[F].mean(1); n=unit(np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])); d,i=cKDTree(a).query(V,k=6,distance_upper_bound=reach,workers=-1); ok=np.isfinite(d); i=np.where(ok,i,0); D=a[i]-V[:,None]; s=(D*n[i]).sum(-1); under=(ok&(s>deep)&((N[:,None]*n[i]).sum(-1)>-.2)&(np.sqrt(np.maximum(d*d-s*s,0))<back)).sum(1)>=2
    return under&(cKDTree(edges).query(V)[0]>margin)
def peeks(B,N,cloth,W,frames,mask):
    """skin points (of mask) that look out through the cloth in one of the pictures of the movements"""
    X,F=cloth; i=np.where(mask)[0]; out=np.zeros(len(B.V),bool)
    if not len(i): return out
    near=cKDTree(B.V[i]).query(X[F].mean(1))[0]<.06; F=F[near]; u=np.unique(F); re=np.zeros(len(X),int); re[u]=np.arange(len(u)); F=re[F]; Wx=W[u].astype(float); Wx/=np.maximum(Wx.sum(1,keepdims=True),1e-9); go=lambda P,A:np.einsum("nij,nj->ni",A[:,:3,:3],P)+A[:,:3,3]
    for G in frames:
        Y=go(X[u],np.tensordot(Wx,G,1)); A=(G[B.J[i]]*B.W[i][...,None,None]).sum(1); P=go(B.V[i],A); a,b,c_=[Y[F[:,k]] for k in range(3)]; n=unit(np.cross(b-a,c_-a)); d,j=cKDTree((a+b+c_)/3).query(P,k=3); s=(((a+b+c_)/3)[j]-P[:,None]); s=(s*n[j]).sum(-1); out[i[((s<.0015)&(d<.030)).sum(1)>=2]]=True
    return out
def to_parts(parts,Se,name):
    for l in Se.L:
        W=l.pop("W"); j=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,j,1); l.update(name=name,J=j,W=w/np.maximum(w.sum(1,keepdims=True),1e-9)); parts.append(l)
def dress_sewn(model,B,G,tr,arm,leg,ground,parts,vis,log,shoes=None):
    t0=time.time(); P=B.P; body=B.g["head"]<.995; lo=np.array([P["hand_r"][0]-.10,ground-.03,B.V[:,2].min()-.10]); hi=np.array([P["hand_l"][0]+.10,P["head"][1]+.02,B.V[:,2].max()+.10]); T=B.T[(B.V[B.T][:,:,1]<hi[1]+.03).any(1)]; V=B.V
    if shoes is not None: V=np.concatenate([V,shoes[0]]); T=np.concatenate([T,shoes[1]+len(B.V)])
    so=Solid(V,T,lo,hi); c=Cut(B,so,tr,arm,ground); c.shoes=shoes; c.worn=[]; log("body as a field",round(time.time()-t0,1),"s; armpit at",round(c.yua,3)); armv=B.g["arm_l"]+B.g["arm_r"]; tm=(armv<.5)&(B.g["head"]<.5); masks={0:tm&(B.g["leg_l"]+B.g["leg_r"]<.9)|(tm&(B.V[:,1]>c.yh-.12)),1:(B.g["arm_l"]+B.g["clav_l"]*.9>.30)&(B.g["hand"]<.9),2:(B.g["arm_r"]+B.g["clav_r"]*.9>.30)&(B.g["hand"]<.9),3:(B.g["leg_l"]>.35)|(tm&(B.V[:,0]>-.004)&(B.V[:,1]>c.yh-.05)),4:(B.g["leg_r"]>.35)|(tm&(B.V[:,0]<.004)&(B.V[:,1]>c.yh-.05))}
    armb=[j for j,r_ in enumerate(B.reg) if r_[:3] in("arm","for","han")]; rest_=([],[]); B.sink=np.zeros(len(B.V)); N=vn(B.V,B.T); order=[k for k in(("tee","trousers","jacket") if G.get("tee",{}).get("tucked") else ("trousers","tee","jacket")) if k in G]; sew=dict(tee=tee,trousers=globals().get("trousers"),jacket=globals().get("jacket")); info={}
    for k in order:
        if k=="tee" and "trousers" in G: u_=G["trousers"].get("_user",{}); G[k]["waist_y"]=c.yh+u_.get("waist",.105 if G["trousers"]["style"]=="jeans" else .120)*c.k
        c.worn=[(*x_["outer"],x_["W"],x_.get("arm",np.zeros(len(x_["W"])))>0) for x_ in info.values() if "W" in x_]
        t1=time.time(); n0=len(parts); Se,i=sew[k](c,G[k],model,masks,log); to_parts(parts,Se,k); info[k]=i; X,F=i["outer"]; mg=dict(tee=.045,trousers=.05,jacket=.07)[k]; h=hide(B.V,N,(X,F),i["edges"],mg,deep=-.014 if k=="trousers" else -.002,back=.016 if k=="jacket" else .012)
        if k=="trousers": h|=(B.V[:,1]<i["waist"]-.035)&(B.V[:,1]>i["hem"]+(.05 if i["open"] else .012))&(armv<.3)
        if k=="tee": h|=(B.V[:,1]>i["hem"])&(B.V[:,1]<i["top"])&(armv<.3)
        if "arm_edges" in i: h&=(cKDTree(i["arm_edges"]).query(B.V)[0]>(mg if k!="tee" else .048))|(armv<.6)
        if "cuff" in i:
            for q,sx in(("_l",1),("_r",-1)): tq,_,_=arm[q].coord(B.V); h|=(np.linalg.norm(B.V-np.array([c.cx+sx*(c.xs-.005),c.yua+.02*c.k,c.zs]),axis=1)<.090*c.k)&(tq<i["cuff"][q]-.016)&(B.g["hand"]<.5)&(armv>.02)       # nothing bare in the fold of the armpit
        if k=="jacket": h&=cKDTree(i["neck"]).query(B.V)[0]>.07
        if "neck" in i and k=="tee": h&=cKDTree(i["neck"]).query(B.V)[0]>.010
        if "cuff" in i:
            for q in("_l","_r"): tq,_,_=arm[q].coord(B.V); h|=(B.g["arm"+q]>.5)&(tq<i["cuff"][q]-(.045 if k=="jacket" else .048-.026*np.clip(np.maximum(-N[:,0]*(1 if q=="_l" else -1)*1.4,-N[:,2]*1.1),0,1)))&(B.g["hand"]<.8); B.sink=np.maximum(B.sink,.0055*(B.g["arm"+q]>.5)*sm(.010,.028,i["cuff"][q]-tq)*(B.g["hand"]<.5)) if k=="tee" else B.sink
        if "W" in i and "cuff" in i and getattr(B,"frames",None) is not None:
            for q in("_l","_r"):
                tq,_,_=arm[q].coord(B.V); d_=i["cuff"][q]-tq; m=(B.g["arm"+q]>.5)&(d_>.004)&(d_<.09)&~h&(B.g["hand"]<.8); pk=peeks(B,N,i["outer"],i["W"],B.frames,m); h|=pk&(d_>.013); B.sink=np.where(pk&(d_<=.013),np.maximum(B.sink,.006),B.sink); log(k,"skin that looked through in a movement",int(pk.sum()))
        vis&=~h
        for p in parts[:n0]:                                   # cloth under cloth goes too
            if p["name"]=="tee" and k=="jacket": aw=(p["W"]*np.isin(p["J"],armb)).sum(1); p["T"]=p["T"][~(aw[p["T"]]>.45).any(1)]
            if p["name"] in("tee","trousers"): g=hide(p["V"],p["N"],(X,F),np.concatenate([i[z] for z in("edges","arm_edges","neck") if z in i]),mg if k!="tee" else .03,back=.02); p["T"]=p["T"][~g[p["T"]].all(1)]
        if k!=order[-1]:
            a,b=scatter(X,F if not(k=="tee" and "jacket" in G) else F[(i["arm"][F]<.5).any(1)],140000); z=(a[:,1]<G[k]["waist_y"]+.001) if k=="tee" and i["tucked"] and "trousers" in G else np.ones(len(a),bool); rest_=(a[~z],b[~z]) if k=="tee" else rest_; (widen(tr,a) if k=="tee" and "jacket" in G and order.index("trousers" if "trousers" in G else "tee")<=order.index("tee") else None); so.add(a[z],b[z],i.get("thick",.0015))
        if k=="trousers" and len(rest_[0]): so.add(*rest_,.0015); widen(tr,rest_[0])
        log(k,"sewn",round(time.time()-t1,1),"s",sum(len(p["T"]) for p in parts[n0:]),"triangles")
    parts[:]=[p for p in parts if len(p["T"])]; return info
