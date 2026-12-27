"""sewn.py - T-shirt, straight trousers and short jacket as ONE net of cloth each: panels that share their points at the seams, sleeves set
into real armholes, legs joined at a real crotch. Used by tailor.py (garments "tee", "trousers" with a "style", "jacket").
Steps: the body becomes a distance field (Solid); panels are laid on it (rays from outside); the net is loosened, given ease and falls in a
small cloth simulation; edges get thickness; seams, hems, pockets are strips and patches that follow the net. NumPy and SciPy only."""
import numpy as np, time, copy
from scipy import sparse
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from fabrics import unit,sm,lerp,noise3,fbm
TAU=2*np.pi
def vn(V,T):
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; f=np.cross(b-a,c-a); N=np.zeros_like(V)
    for k in range(3):
        for d in range(3): N[:,d]+=np.bincount(T[:,k],f[:,d],len(V))
    return unit(N)
def scatter(V,T,n,seed=1,N=None):
    N=vn(V,T) if N is None else N; a,b,c=[V[T[:,k]] for k in range(3)]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1); r=np.random.default_rng(seed); k=r.choice(len(T),n,p=ar/ar.sum()); u=r.random((n,2)); f=u.sum(1)>1; u[f]=1-u[f]; w=np.c_[1-u.sum(1),u][...,None]
    return (V[T[k]]*w).sum(1),unit((N[T[k]]*w).sum(1))
class Solid:
    """signed distance to the body (minus inside) on a grid; clothes already on can be added as a further skin"""
    def __init__(s,V,T,lo,hi,h=.008,n=350000):
        s.h=h; s.lo=np.array(lo,float); s.n=np.ceil((np.array(hi)-lo)/h).astype(int)+1; P,N=scatter(V,T,n); t=cKDTree(P); c=4; nc=s.n//c+2; g=np.stack(np.meshgrid(*[s.lo[k]+h*c*np.arange(nc[k]) for k in range(3)],indexing="ij"),-1).reshape(-1,3); d,i=t.query(g,k=4,workers=-1); C=(d[:,0]*np.where(((g[:,None]-P[i])*N[i]).sum(-1).mean(1)<0,-1,1)).reshape(nc)
        f=np.stack(np.meshgrid(*[np.arange(k)/c for k in s.n],indexing="ij")); s.phi=map_coordinates(C,f.reshape(3,-1),order=1,mode="nearest").reshape(s.n); m=np.abs(s.phi)<.045; q=np.argwhere(m)*h+s.lo; d,i=t.query(q,k=4,workers=-1); s.phi[m]=d[:,0]*np.where(((q[:,None]-P[i])*N[i]).sum(-1).mean(1)<0,-1,1); s.done()
    def done(s): s.phi=gaussian_filter(s.phi.astype(np.float32),.6); s.g=[x.astype(np.float32) for x in np.gradient(s.phi,s.h)]
    def add(s,P,N,thick,near=.075):
        t=cKDTree(P); m=(s.phi<.09)&(s.phi>-.01); q=np.argwhere(m)*s.h+s.lo; d,i=t.query(q,k=6,distance_upper_bound=near,workers=-1); ok=np.isfinite(d[:,0]); q,d,i=q[ok],d[ok],np.where(np.isfinite(d[ok]),i[ok],i[ok][:,:1]); a=((q[:,None]-P[i])*N[i]).sum(-1).mean(1); tang=np.sqrt(np.maximum(d[:,0]**2-a*a,0)); sd=np.where(tang<np.where(a<0,.020,.012),a,d[:,0])-thick; far=(d[:,0]>.035)&(a>0); sd=np.where(far,9.,sd); k=np.argwhere(m)[ok]; s.phi=s.phi.copy(); s.phi[tuple(k.T)]=np.minimum(s.phi[tuple(k.T)],np.maximum(sd,-.09)); s.done()
    def co(s,Q): return ((Q-s.lo)/s.h).reshape(-1,3).T
    def __call__(s,Q): return map_coordinates(s.phi,s.co(Q),order=1,mode="nearest").reshape(Q.shape[:-1])
    def normal(s,Q): c=s.co(Q); return unit(np.stack([map_coordinates(g,c,order=1,mode="nearest") for g in s.g],-1)).reshape(Q.shape)
    def push(s,Q,off,times=1):
        for _ in range(times): f=s(Q); k=np.maximum(off-f,0); Q=Q+s.normal(Q)*np.minimum(k,.02)[...,None]
        return Q
    def trace(s,O,D,off,far):
        """from outside along -D towards O until off metres from the skin"""
        t=np.zeros(O.shape[:-1])+far
        for _ in range(45): t=np.clip(t-.85*(s(O+D*t[...,None])-off),0,far)
        return O+D*t[...,None]
def widen(tr,P):
    """the next garment is cut over the one that is already on"""
    ny,na=tr.R.shape; b=np.round((P[:,1]-tr.y0)/(tr.y1-tr.y0)*(ny-1)).astype(int); ok=(b>=0)&(b<ny); P,b=P[ok],b[ok]; d=P[:,[0,2]]-tr.c[b]; r=np.hypot(*d.T); a=np.round((np.arctan2(d[:,0],d[:,1])%TAU)/TAU*na).astype(int)%na; R=np.zeros((ny,na)); np.maximum.at(R,(b,a),r); R=np.maximum(R,np.roll(R,1,1)*.998); tr.R=np.maximum(tr.R,gaussian_filter(np.maximum(R,tr.R),(1.2,1.),mode=("nearest","wrap")))
class Net:
    def __init__(s): s.G={}; s.n=0; s.P=np.zeros((0,3))
    def new(s,P): i=np.arange(s.n,s.n+len(P.reshape(-1,3))).reshape(P.shape[:-1]); s.P=np.concatenate([s.P,P.reshape(-1,3)]); s.n+=i.size; return i
    def close(s,mid):
        """triangles of all panels, outer side outwards; mid(name): a point or line inside"""
        s.T={}; s.flip={}
        for k,g in s.G.items():
            a,b,c,d=g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]; t=np.stack([a,b,c,a,c,d],-1).reshape(-1,3); t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]; p=s.P[t]; f=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]); s.flip[k]=(f*(p.mean(1)-mid(k,p.mean(1)))).sum()<0; s.T[k]=t[:,::-1] if s.flip[k] else t
        s.F=np.concatenate(list(s.T.values())); e=np.concatenate([np.stack([g[:-1].ravel(),g[1:].ravel()],1) for g in s.G.values()]+[np.stack([g[:,:-1].ravel(),g[:,1:].ravel()],1) for g in s.G.values()]); e=np.concatenate([e,e[:,::-1]]); A=sparse.csr_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(s.n,s.n)); A.data[:]=1; s.A=sparse.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    def N(s,P=None): return vn(s.P if P is None else P,s.F)
    def smooth(s,X,n,k=.5,hold=None):
        for _ in range(n): Y=X+(s.A@X-X)*k; X=Y if hold is None else np.where(hold[:,None],X,Y)
        return X
def fall(net,P,rest,kr,kc,pin,collide,steps=100,it=12,g=.6,bend=.12,shear=.3,seed=0,start=None):
    """position-based cloth on the sewn net. rest: the cut (points of the pattern on the body), kr, kc: more length down and across per point"""
    B={}
    def add(key,i,j,l,k): B.setdefault(key,[]).append((i.ravel(),j.ravel(),l.ravel(),np.full(i.size,k)))
    for G in net.G.values():
        L=lambda a,b: np.linalg.norm(rest[a]-rest[b],axis=-1); lr=L(G[1:],G[:-1])*(kr[G[1:]]+kr[G[:-1]])/2; lc=L(G[:,1:],G[:,:-1])*(kc[G[:,1:]]+kc[G[:,:-1]])/2
        for k in (0,1): add(("r",k),G[k:-1:2],G[k+1::2],lr[k::2],1.); add(("c",k),G[:,k:-1:2],G[:,k+1::2],lc[:,k::2],1.)
        S=lambda a,b: L(a,b)*np.sqrt((kr[a]+kr[b])*(kc[a]+kc[b]))/2      # sheared cells near neck and armhole keep their own diagonals
        for k in (0,1): add(("d",k),G[k:-1:2,:-1],G[k+1::2,1:],S(G[k:-1:2,:-1],G[k+1::2,1:]),shear); add(("e",k),G[k:-1:2,1:],G[k+1::2,:-1],S(G[k:-1:2,1:],G[k+1::2,:-1]),shear)
        b2,c2=L(G[2:],G[:-2])*(kr[G[2:]]+kr[G[:-2]])/2,L(G[:,2:],G[:,:-2])*(kc[G[:,2:]]+kc[G[:,:-2]])/2
        for k in range(4): add(("R",k),G[k:-2:4],G[k+2::4],b2[k::4],bend); add(("C",k),G[:,k:-2:4],G[:,k+2::4],c2[:,k::4],bend)
    w=(~pin).astype(float)[:,None]; M=[]
    for k,v in B.items():
        i,j,l,q=[np.concatenate(x) for x in zip(*v)]; s=(w[i]+w[j])[:,0]; m=(s>0)&(i!=j); i,j,l,q,s=i[m],j[m],l[m],q[m],s[m]; M.append((i,j,l[:,None],q[:,None]*w[i]/s[:,None],q[:,None]*w[j]/s[:,None]))
    X=P+np.random.default_rng(seed).normal(0,.0005,P.shape)*w; V=np.zeros_like(X); dt=1/60
    for n in range(steps):
        V[:,1]-=g*dt; V*=.96; Q=X+V*dt*w
        for _ in range(it):
            for i,j,l,wi,wj in M:
                d=Q[j]-Q[i]; r=np.sqrt(np.einsum("ij,ij->i",d,d))[:,None]+1e-9; d*=(r-l)/r; Q[i]+=d*wi; Q[j]-=d*wj
        Q=np.where(w>0,collide(Q,X),Q); V=(Q-X)/dt; m=np.linalg.norm(V,axis=1,keepdims=True); V*=np.minimum(1,1.2/np.maximum(m,1e-6)); X=Q
    return X
# ------------------------------------------------------------------ measuring and laying on
def view(G,side): return dict(top=G,bottom=G[::-1],left=G.T,right=G[:,::-1].T)[side]
def respace(S,n,u=None):
    """S (dense rows, columns, 3) -> rows equally long steps in every column"""
    d=np.linalg.norm(np.diff(S,axis=0),axis=-1); L=np.r_[np.zeros((1,S.shape[1])),np.cumsum(d,0)]; u=np.linspace(0,1,n) if u is None else u
    return np.stack([np.stack([np.interp(u*L[-1,c],L[:,c],S[:,c,k]) for k in range(3)],-1) for c in range(S.shape[1])],1)
class Cut:
    """the measures every garment needs"""
    def __init__(s,B,solid,tr,arm,ground):
        s.B,s.so,s.tr,s.arm,s.ground=B,solid,tr,arm,ground; s.shoes=False; P=B.P; s.yh=(P["thigh_l"][1]+P["thigh_r"][1])/2; s.k=(P["head"][1]-ground)/1.57; k=s.k
        s.xs=(P["arm_l"][0]-P["arm_r"][0])/2; s.cx=(P["arm_l"][0]+P["arm_r"][0])/2; s.zs=(P["arm_l"][2]+P["arm_r"][2])/2; s.zn=P["neck"][2]; s.ysh=(P["arm_l"][1]+P["arm_r"][1])/2
        # the armpit: going down from the shoulder joint, first height where air appears between arm and trunk
        a=P["arm_l"]; y=np.linspace(a[1],a[1]-.20*k,60); x=np.linspace(s.xs*.55,s.xs*1.5,50); Q=np.stack(np.meshgrid(y,x,indexing="ij"),-1); Q=np.stack([Q[...,1]+s.cx,Q[...,0],np.full(Q.shape[:2],a[2])],-1); f=solid(Q)
        gap=[(r.max()>.004) and (np.argmax(r)<len(x)-1) and (r[np.argmax(r):]<0).any() for r in f]; i=int(np.argmax(gap)) if any(gap) else 38; s.yua=y[i]-.012*k; s.yua=float(np.clip(s.yua,a[1]-.16*k,a[1]-.085*k))
def torso(c,net,off,hem,ny_top,ny_low,nc,neck,shoulder=.0,open_=None,taper=.14,ease=0.,deep=0.,tuck=None):
    """front and back panel with armholes and neckline, laid off metres from the skin; open_: half opening of a jacket front (metres, function of height)"""
    so,k=c.so,c.k; xs=(c.xs+shoulder); yua=c.yua-deep; core=yua+.01; dense=140; xn=neck["half"]
    up=lambda x: so.trace(np.stack([x+c.cx,0*x+core,lerp(c.zn-.012,c.zs-.004,np.clip(np.abs(x)/xs,0,1))],-1),np.broadcast_to([0,1.,0],(len(x),3)),off,c.B.P['neck'][1]+.066*k-core)
    yhps=float(up(np.array([xn]))[0,1]); half=nc//2; kn=int(round(half*(xn/xs)**.9))+2; sc=np.concatenate([xn/xs*np.sin(np.linspace(0,1,kn+1)**1.08*np.pi/2),np.linspace(xn/xs,1,half-kn+1)[1:]]); sc=np.r_[-sc[:0:-1],sc]; u=np.linspace(0,1,dense)[:,None]        # u 0 shoulder, 1 underarm
    out={}; net.ref=dict(yhps=yhps,xn=xn,kn=kn,half=half); zm=c.tr.mid(np.array(yua))[1]
    def lay(sc,sg):
        inset=(.020 if sg>0 else .010)*k; w=sm(1.,.62,u); xe=xs-inset*np.sin(np.pi*np.clip(u/.85,0,1))**1.0; X=sc[None]*xe*w; ang=sc[None]*np.pi/2*(1-w); be=np.pi/2*(1-u)**.95+0*X
        D=np.stack([np.sin(ang)*np.cos(be),np.sin(be),np.cos(ang)*np.cos(be)*sg],-1); zc=lerp(c.zn-.012,c.zs-.004,np.clip(np.abs(X)/xs,0,1)); O=np.stack([X+c.cx,core*w+yua*(1-w)+0*X,lerp(zm,zc,w)],-1); fa=lerp(c.tr.at(yua+0*ang,np.where(sg>0,ang,np.pi-ang))+off+.012,.42*k,sm(.0,1.,w)); fa=np.where(D[...,1]>.15,np.minimum(fa,(c.B.P['neck'][1]+.066*k-O[...,1])/np.maximum(D[...,1],.15)),fa); S=so.trace(O,D,off,fa); S=gaussian_filter1d(S,2,axis=0,mode="nearest")
        drop=(neck["front"] if sg>0 else neck["back"]); xx=np.abs(sc)*xs; ye=np.where(xx<xn-1e-6,yhps-drop*np.sqrt(np.clip(1-(xx/xn)**2.3,0,1)),9.); Z=np.empty_like(S)
        for i in range(len(sc)):                               # cut at the neckline
            y=S[:,i,1]; a=0. if ye[i]>8 else float(np.interp(-ye[i],-np.maximum.accumulate(y[::-1])[::-1],np.arange(dense))); r=np.linspace(a,dense-1,dense); Z[:,i]=np.stack([np.interp(r,np.arange(dense),S[:,i,e]) for e in range(3)],-1)
        return Z
    q=np.r_[(1-(1-np.linspace(0,.985,50))**2.6),1.]; e=lay(q*xn/xs,1)[0]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))]; g=np.interp(np.linspace(0,1,kn+1),.80*l/l[-1]+.20*q,q)       # columns as close at the neck's side as in front
    sc=np.concatenate([g*xn/xs,sc[-1-(half-kn-1):]]); sc=np.r_[-sc[:0:-1],sc]
    for side,sg in(("front",1),("back",-1)):
        Z=lay(sc,sg)
        top=respace(Z,ny_top+1); y=np.linspace(yua,hem,160)[:,None]; a=np.where(sg>0,sc*np.pi/2,np.pi-sc*np.pi/2)[None]+0*y; m=c.tr.mid(y[:,0]); O=np.stack([m[:,:1]+0*a,y+0*a,m[:,1:]+0*a],-1); D=np.stack([np.sin(a),0*a,np.cos(a)],-1); r=c.tr.at(y+0*a,a)+off+ease*sm(yua,yua-.05,y); dy=(yua-hem)/159
        for i in range(1,160): r[i]=np.maximum(r[i],r[i-1]-dy*taper)
        r[:]=gaussian_filter(r,(3,0),mode="nearest"); S=O+D*r[...,None]; low=respace(S,ny_low+1); low[0]=top[-1]; out[side]=np.concatenate([top,low[1:]])
    F=net.new(out["front"]); K=out["back"]; B_=np.full(K.shape[:2],-1); B_[ny_top:,0]=F[ny_top:,0]; B_[ny_top:,-1]=F[ny_top:,-1]; o=np.abs(np.arange(2*half+1)-half)>=kn; B_[0,o]=F[0,o]; m=B_<0; B_[m]=net.new(K[m][None])[0]; net.G["front"],net.G["back"]=F,B_; net.top=ny_top; return F,B_
def sleeve(c,net,q,off,t_end,nr,off_end,lean=0.):
    """a tube that starts at the armhole itself"""
    lb=c.arm[q]; F,B_,rt=net.G["front"],net.G["back"],net.top; col=-1 if q=="_l" else 0; loop=np.r_[F[rt,col],B_[1:rt,col][::-1],F[:rt,col]]; A=net.P[loop]; n=len(loop); d=np.linalg.norm(np.roll(A,-1,0)-A,axis=1); s=np.r_[0,np.cumsum(d)][:-1]/d.sum()*TAU; t0,a0,_=lb.coord(A); best=max((np.abs(np.exp(1j*(a0-z*s)).mean()),z) for z in(1,-1))[1]; a=best*s+np.angle(np.exp(1j*(a0-best*s)).mean()); f=np.linspace(0,1,nr+1)[:,None]; t0=np.clip(t0,-.03,t_end-.05); T=lerp(t0[None],t_end,f); lb_=float(np.clip(.13*c.k/(t_end-np.median(t0)),.05,1.)); w=sm(.0,lb_,f); al=a[None]+0*T; al=np.where(True,a0[None]+np.angle(np.exp(1j*(a-a0)))[None]*sm(0,max(lb_,.3),f),0)
    O=np.interp(f[:,0],[0,1],[off,off_end])[:,None]+0*al; d_=np.array([-(1 if q=="_l" else -1)*.75,-.6,-.28]); ai=np.arctan2((unit(lb.ip(lb.X,T[:,0]))*d_).sum(1),(unit(lb.ip(lb.Z,T[:,0]))*d_).sum(1))[:,None]; O=O*np.clip(1+lean*np.cos(al-ai),.40,None)       # lies on the shoulder, room below and behind
    Q=lb.pos(np.clip(T,0,lb.L),al,O); w3=w[...,None]; jl=min(nr,int(np.ceil(lb_*nr))); f3=np.clip(f/f[jl],0,1)[...,None]; lin=A[None]*(1-f3)+Q[jl][None]*f3; X=(1-w3)*lin+w3*Q; X=c.so.push(X,np.minimum(O,.012)+0*T,6); X[0]=A; g=np.concatenate([loop[None],net.new(X[1:])]); g=np.concatenate([g,g[:,:1]],1); net.G["sleeve"+q]=g; return g
def pulls(c,X,amp,net,n=8.,reach=.15,seed=0,off=0.):
    """folds that start at the armpit and at the shoulder bone and run out over chest, back and sleeve"""
    d=np.zeros(len(X)); k=c.k
    for sx,q in((1,"_l"),(-1,"_r")):
        for an,a,nn,r1 in((np.array([c.cx+sx*(c.xs-.018*k),c.yua+.028*k,c.zs]),1.,n,reach),(np.array([c.cx+sx*(c.xs+.006),c.ysh+.045*k,c.zs]),.45,n*.8,reach*.75)):
            v=X-an; r=np.linalg.norm(v,axis=1); side=np.where(v[:,2]>0,1,-1); f=np.arctan2(v[:,1],np.hypot(v[:,0],.4*v[:,2])*np.sign(v[:,0]*sx+1e-9)); w=np.cos(f*nn+side*1.3+seed+sx*.6+2.2*noise3(X*9+seed+side[:,None]*3,1)+r*9); d+=a*np.sign(w)*np.abs(w)**.75*sm(.012,.05,r)*sm(r1,r1*.35,r)*(.6+.6*noise3(X*13+seed,2))
    return X+net.N(X)*(np.asarray(amp)*d)[:,None]
def drape(c,X,net,amp,mask,seed=0,axis=None,tilt=.55,wide=26.,long_=6.5,ref=None):
    """sharp-backed folds as real cloth has them: long, slanting, broken; mask 0..1 says where. axis: (points, angles) round a limb instead of the trunk"""
    if axis is None: Z=X if ref is None else ref; a=np.arctan2(Z[:,0]-c.cx,Z[:,2]-c.tr.mid(Z[:,1])[:,1]); r=.15*c.k; y=Z[:,1]
    else: y,a=axis; r=.055*c.k
    sx=np.sin(a); w=np.stack([np.sin(a)*r*wide+tilt*wide*y*np.sign(sx)*np.abs(sx)**.5*.6,y*long_+seed*3.1,np.cos(a)*r*wide],-1); w=w+.45*np.stack([noise3(w*.6+seed,1),noise3(w*.6+7,2),noise3(w*.6+3,3)],-1); f=np.clip(1-np.abs(noise3(w,seed%4))*3.0,-.6,1)*.7+np.clip(1-np.abs(noise3(w*1.8+5,(seed+1)%4))*3.,-.6,1)*.3
    return X+net.N(X)*(amp*mask*(f-.15))[:,None]
class Hang:
    """the pose the cloth is made for: the arms hang. Body and cloth go into it by their weights, the cloth falls there, and is taken back"""
    def __init__(s,B,G,c,y0,y1):
        s.G=G; A=(G[B.J]*B.W[...,None,None]).sum(1); s.V=np.einsum("nij,nj->ni",A[:,:3,:3],B.V)+A[:,:3,3]; arm=B.g["arm_l"]+B.g["arm_r"]; T=B.T[((s.V[B.T][...,1]>y0-.03)&(s.V[B.T][...,1]<y1+.03)).any(1)&(B.g["hand"][B.T]<.5).all(1)]
        P=s.V[np.unique(T)]; lo=np.array([P[:,0].min()-.05,y0,P[:,2].min()-.07]); hi=np.array([P[:,0].max()+.05,y1,P[:,2].max()+.07]); a=arm[T]; s.trunk=Solid(s.V,T[(a<.80).all(1)],lo,hi,.007,250000); s.arms=Solid(s.V,T[(a>.30).any(1)],lo,hi,.007,200000); s.all=Solid(s.V,T,lo,hi,.007,350000); s.bare=copy.copy(s.all)
        s.pit={}; s.inner=False                            # inner: cloth deep in the armpit, it never feels the skin of the other side
        for q,sx in(("_l",1),("_r",-1)): d=np.linalg.norm(B.V-np.array([c.cx+sx*(c.xs-.01),c.yua+.014*c.k,c.zs]),axis=1); s.pit[q]=s.V[np.argsort(d)[:30]].mean(0)
        s.yp=(s.pit["_l"][1]+s.pit["_r"][1])/2
    def crease(s,lay,c,r):
        """the bottom of the armhole is drawn up into the fold between arm and trunk, as it is under a hanging arm"""
        d=np.stack([np.linalg.norm(lay-np.array([c.cx+sx*(c.xs-.008),c.yua+.016*c.k,c.zs]),axis=1) for sx in(1,-1)]); s.w=np.exp(-(d.min(0)/r)**2); s.at=np.where((d[0]<d[1])[:,None],s.pit["_l"],s.pit["_r"])
    def tuck(s,Q,k=.10): return Q+(s.at-Q)*(k*s.w)[:,None]
    def mats(s,W): return np.tensordot(W.astype(float)/np.maximum(W.sum(1,keepdims=True),1e-9),s.G,1)
    def to(s,X,A): return np.einsum("nij,nj->ni",A[:,:3,:3],X)+A[:,:3,3]
    def back(s,X,A): return np.einsum("nij,nj->ni",np.linalg.inv(A[:,:3,:3]),X-A[:,:3,3])
    def near(s,Q,sleeve):
        """distance to the skin that counts for this cloth: above the armpit all of it, below it a sleeve feels only the arm, the shirt only the trunk"""
        up=(Q[:,1]>s.yp+.022)&~s.inner; f=np.where(up,np.where(sleeve,s.bare(Q),s.all(Q)),np.where(sleeve,s.arms(Q),s.trunk(Q))); return f,np.where(up[:,None],np.where(sleeve[:,None],s.bare.normal(Q),s.all.normal(Q)),np.where(sleeve[:,None],s.arms.normal(Q),s.trunk.normal(Q)))
    def wear(s,X,F,W,skip=None,thick=.0015):
        """a garment that is already on"""
        Y=s.to(X,s.mats(W)); F=F if skip is None else F[(~skip[F]).all(1)]; a,b=scatter(Y,F,120000); ok=(a>s.all.lo).all(1)&(a<s.all.lo+s.all.h*(s.all.n-1)).all(1); s.trunk.add(a[ok],b[ok],thick); s.all.add(a[ok],b[ok],thick)
    def push(s,Q,sleeve,off,times=1):
        for _ in range(times): f,D=s.near(Q,sleeve); Q=Q+D*np.clip(off-f,0,.02)[:,None]
        return Q
def seamfolds(net,X,lay,amp,seed=0,reach=.105,body=.085,n=10.):
    """folds that begin at the sleeve seam: fans from the front and back of the armhole into the sleeve and over chest and back, smaller ones round the seam; the top of the shoulder stays smooth"""
    d=np.zeros(len(X)); cu=lambda f:np.abs(np.cos(f/2))**2.4*1.65-.60
    for q,sg in(("_l",1),("_r",-1)):
        g=net.G["sleeve"+q][:,:-1]; nr,m=g.shape; th=np.arange(m)/m; L=np.r_[np.zeros((1,m)),np.cumsum(np.linalg.norm(np.diff(lay[g],axis=0),axis=-1),0)]; ci=np.linalg.norm(np.roll(lay[g[0]],-1,0)-lay[g[0]],axis=1).sum()
        def wave(t,l,k):
            p=np.stack([np.cos(TAU*t)*2.1+seed+k,np.sin(TAU*t)*2.1,l*7.+sg],-1); o=0
            for a,h in((.20,1.),(.80,1.),(.42,.45),(.60,.40)): u=(t-a+.5)%1-.5; r=np.hypot(u*ci,l); f=np.arctan2(u*ci,np.abs(l)+.004); o=o+h*cu(f*n+1.6*noise3(p*.8+a*9,1)+seed+a*20+r*12)*sm(.006,.030,r)*np.exp(-(r/(reach if k==0 else body))**2)*np.exp(-(u/.17)**2)
            st=np.interp(t,[0,.12,.30,.42,.5,.58,.70,.88,1],[.8,1.,.9,.4,.15,.35,.9,1.,.8]); return o+.45*cu(TAU*7*t+1.8*noise3(p,1)+16.*l*np.where(t<.5,1,-1))*st*sm(0,.010,np.abs(l))*np.exp(-(np.abs(l)/.05)**2)
        w=wave(np.broadcast_to(th,L.shape),L,0); np.add.at(d,g[1:].ravel(),w[1:].ravel()); dd,i=cKDTree(lay[g[0]]).query(lay); tr=np.ones(len(X),bool); tr[np.unique(g)]=False; o=tr&(dd<.17); d[o]+=.85*wave(th[i[o]],-dd[o],5)*sm(0,.010,dd[o])
    return X+net.N(X)*(np.asarray(amp)*d)[:,None]
# ------------------------------------------------------------------ dressing up the net
def weights(c,V,zone,net=None,n=10,masks=None,k=8):
    """from the nearest skin of the right part of the body, then smoothed over the cloth"""
    B=c.B; W=np.zeros((len(V),B.nb),np.float32)
    for z,m in masks.items():
        i=np.where(m)[0]; p=np.where(zone==z)[0]
        if not len(p): continue
        d,j=cKDTree(B.V[i]).query(V[p],k=k,workers=-1); w=1/(d+.004)**2; w/=w.sum(1,keepdims=True); A=np.zeros((len(i),B.nb),np.float32); np.add.at(A,(np.arange(len(i))[:,None],B.J[i]),B.W[i]); W[p]=(A[j]*w[...,None]).sum(1)
    return net.smooth(W,n,.7) if net is not None else W
class Sewer:
    """collects the pieces: every piece hangs on net points (ids + share), so it gets their weights"""
    def __init__(s,net,P,W):
        s.net,s.P,s.W=net,P,W; s.L=[]; n_=net.N(P); s.N=unit(n_+1.1*(n_-net.smooth(n_,2,.6)))      # crisper light on folds than the net alone can carry
    def grid(s,mat,P,N,W,uv,C=None,out=None):
        nr,nc=P.shape[:2]; i=np.arange(nr*nc).reshape(nr,nc); a,b,c,d=i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]; T=np.stack([a,b,c,a,c,d],-1).reshape(-1,3); V=P.reshape(-1,3); f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); n=N.reshape(-1,3); fl=(f*n[T].mean(1)).sum(1)<0
        if fl.mean()>.5: T=T[:,::-1]
        ok=np.linalg.norm(f,axis=1)>1e-10; s.L.append(dict(mat=mat,V=V,T=T[ok],N=unit(n),UV=uv.reshape(-1,2),C=np.ones((len(V),3)) if C is None else C.reshape(-1,3).astype(float),W=W.reshape(-1,W.shape[-1])))
    def panel(s,mat,G,uv,C): s.grid(mat,s.P[G],s.N[G],s.W[G],uv,C[G])
    def lining(s,mat,G,side,th,C,uv0=0.,rows=3,tile=.256,dark=.55):
        """rolls the edge inwards: the thickness one sees, and a few rows of the inside"""
        g=view(G,side)[:rows+1]; P,N=s.P[g],s.N[g]; o=unit(P[0]-P[1]); R=[P[0],P[0]+o*th*.45-N[0]*th*.22,P[0]+o*th*.5-N[0]*th*.6,P[0]+o*th*.1-N[0]*th]+[P[k]-N[k]*th for k in range(1,rows+1)]; M=[N[0],unit(N[0]+o),unit(o*1.2-N[0]*.3),unit(-N[0]+o*.4)]+[-N[k] for k in range(1,rows+1)]; w=[s.W[g[0]]]*4+[s.W[g[k]] for k in range(1,rows+1)]; R=np.stack(R); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[0],axis=0),axis=1))]/tile; v=np.r_[0,np.cumsum(np.linalg.norm(np.diff(R,axis=0),axis=-1).mean(1))]/tile+uv0; c=np.stack([C[g[0]]]*4+[C[g[k]] for k in range(1,rows+1)])*np.r_[1,1,.9,.85,[dark]*rows][:,None,None]; s.grid(mat,R,np.stack(M),np.stack(w),np.stack(np.meshgrid(u,v),-1),c)
    def off_edge(s,G,side,d):
        """points d metres (list) inside the edge of a panel"""
        g=view(G,side); P=s.P[g]; L=np.r_[np.zeros((1,g.shape[1])),np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=-1),0)]; n=min(len(g),14); o=[]
        for x in np.atleast_1d(d):
            i=np.clip((L[:n]<=x).sum(0)-1,0,n-2); c=np.arange(g.shape[1]); f=np.clip((x-L[i,c])/np.maximum(L[i+1,c]-L[i,c],1e-9),0,1)[:,None]; a,b=g[i,c],g[i+1,c]; o.append((s.P[a]*(1-f)+s.P[b]*f,unit(s.N[a]*(1-f)+s.N[b]*f),s.W[a]*(1-f)+s.W[b]*f))
        return [np.stack(z) for z in zip(*o)]
    def seam(s,mat,band,A,B=None,wa=.008,wb=.0,h=.0009,C=None,u0=0.,cut=None):
        """raised strip along an edge. A, B: (panel, side) on both sides of the seam; band: (v of the seam line, metres to v, metres per tile)"""
        e=.0009; prof=[(wa,0.),(wa-e,h),(wa*.5,h),(0,h)] if wa>0 else [(0,h)]; p,n,w=s.off_edge(*A,[x for x,_ in prof]); H=np.array([y for _,y in prof]); D=np.array([-x for x,_ in prof])
        if B is not None and wb>0: pb,nb,wb_=s.off_edge(*B,[wb*.5,wb-e,wb]); p,n,w=np.concatenate([p,pb]),np.concatenate([n,nb]),np.concatenate([w,wb_]); H=np.r_[H,h,h,0.]; D=np.r_[D,wb*.5,wb-e,wb]
        if cut is not None: p,n,w=p[:,cut],n[:,cut],w[:,cut]
        P=p+n*np.where(H>0,H+.0002,-.0004)[:,None,None]; u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[len(p)//2],axis=0),axis=1))]/band[2]+u0; v=band[0]+D*band[1]; c=np.ones(P.shape) if C is None else C[view(*A)[0]][None]*np.ones((len(P),1,1)) if cut is None else C[view(*A)[0]][cut][None]*np.ones((len(P),1,1)); c=c*np.where(H<h*.5,.82,1.)[:,None,None]; s.grid(mat,P,n,w,np.stack(np.meshgrid(u,v),-1),c)
    def patch(s,mat,G,rc,h,uvf,C,edge=.0022,bulge=.0015,round_=None,mirror=1):
        """a pocket or flap on a panel with an upright rim. rc: (n,m,2) rows and columns in the panel (fractions allowed); uvf: (n,m,2)"""
        f=lambda A,q:np.stack([map_coordinates(A[...,k],[q[...,0],q[...,1]],order=1,mode="nearest") for k in range(A.shape[-1])],-1); P,N,W=f(s.P[G],rc),unit(gaussian_filter(f(s.N[G],rc),(1.,1.,0),mode="nearest")),f(s.W[G],rc); n,m=P.shape[:2]; i,j=np.meshgrid(np.arange(n),np.arange(m),indexing="ij"); a=np.sin(np.pi*i/(n-1))*np.sin(np.pi*j/(m-1)); T=P+N*(h+.0006+bulge*a)[...,None]; M=unit(np.cross(np.gradient(T,axis=0),np.gradient(T,axis=1))); M*=np.sign((M*N).sum()); c=np.ones(P.shape) if C is None else f(C[G],rc)
        pad=lambda A:np.pad(A,((1,1),(1,1),(0,0)),mode="edge"); rim=np.ones((n+2,m+2),bool); rim[1:-1,1:-1]=False; Q=pad(T); Q=np.where(rim[...,None],pad(P)-pad(N)*.0025,Q); mid=P.mean((0,1)); o=unit(pad(P)-mid); Mq=np.where(rim[...,None],o,pad(M)); s.grid(mat,Q,Mq,pad(W),pad(uvf),pad(c)*np.where(rim,.6,1.)[...,None]); return T,M,W
def slab(Se,mat,S,W,th,C,band=None,tile=.256,side=None):
    """a sheet with two faces and a closed rim (collar, flap). S: (rows, columns, 3) middle surface; side: direction the upper face looks to; band: (v row by row) in the seam sheet"""
    N=unit(np.cross(np.gradient(S,axis=0),np.gradient(S,axis=1))); N*=np.sign((N*side).sum()); n,m=S.shape[:2]; u=np.concatenate([np.zeros((n,1)),np.cumsum(np.linalg.norm(np.diff(S,axis=1),axis=-1),1)],1)/tile; v=np.concatenate([np.zeros((1,m)),np.cumsum(np.linalg.norm(np.diff(S,axis=0),axis=-1),0)])/tile; uv=np.stack([u,v+.13],-1); a,b=S+N*th/2,S-N*th/2; Se.grid(mat,a,N,W,uv,C); Se.grid(mat,b,-N,W,uv+.4,C*.80)
    ring=np.r_[np.arange(m),m-1+m*np.arange(1,n),(n-1)*m+np.arange(m-2,-1,-1),m*np.arange(n-2,-1,-1)]; f=lambda Z:Z.reshape(-1,Z.shape[-1])[ring]; o=unit(np.gradient(f(S),axis=0)); out=np.cross(o,f(N)); out*=np.sign((out*(f(S)-S.mean((0,1)))).sum()); R=np.stack([f(a),f(a)*.75+f(b)*.25+out*th*.32,f(a)*.25+f(b)*.75+out*th*.32,f(b)]); Se.grid(mat,R,np.stack([unit(f(N)+out),out,out,unit(out-f(N))]),np.repeat(f(W)[None],4,0),np.stack([np.repeat(f(uv)[None,:,0],4,0),f(uv)[None,:,1]+np.array([0,.004,.008,.012])[:,None]],-1),np.repeat(f(C)[None],4,0)*1.0); return a,N
