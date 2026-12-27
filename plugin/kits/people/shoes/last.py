"""last.py - the form under a shoe. Everything here is in a standard size (upper 300 mm long), metres:
x outwards (away from the other foot), y up, z from the heel to the toe. cobbler.py bends the finished shoe to a real person.
Surface: rings v (0 toe .. 1 above the collar), places on a ring u (0 instep line, -1/+1 feather line and back seam; + = outside)."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.spatial import cKDTree
from fabrics import unit, sm, lerp, noise3, fbm
F4=np.float32
def tab(x,y,lo=-.05,hi=.40):
    q=np.linspace(lo,hi,3000); f=PchipInterpolator(x,y)(np.clip(q,x[0],x[-1])); return lambda z: np.interp(z,q,f)
class Last:
    def __init__(s,c):
        s.c=c; s.yf=tab(*c["feather"]); s.H=tab(*c["instep"]); s.xo=tab(*c["outer"]); s.xi=tab(*c["inner"])
        s.back=tab(*c["back"]); s.front=tab(*c["front"]); s.hw=tab(*c["half"]); s.dense()
    def F(s,x,y,z):
        c=s.c; h=np.maximum(y-s.yf(z),0); xo,xi=s.xo(z),s.xi(z); cx=(xo-xi)/2; w=(xo+xi)/2; dz=np.maximum(z-c["t0"],0)/(c["L"]-c["t0"])+np.maximum(c["r0"]-z,0)/(c["r0"]-c["r1"]); p=c.get("p",2.4)
        a=((np.abs(x-cx)/w)**p+(h/s.H(z))**c.get("q",2.3)+dz**c.get("r",2.4))**(1/2.35)-1
        b0,f0,w0=s.back(y),s.front(y),s.hw(y); zc,d=(b0+f0)/2,(f0-b0)/2; b=((np.abs(x)/w0)**2.25+(np.abs(z-zc)/d)**2.25)**(1/2.25)-1
        a=a*.045; b=b*w0; k=c.get("k",.012); e=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-e*e*k*.25
    def outline(s,n=1441):
        """feather line seen from above: closed curve from the heel round the outside to the toe and back, equal steps"""
        a=np.linspace(0,2*np.pi,n)[:-1]; L=s.c["L"]; zc=L*.5; dx,dz=np.sin(a),-np.cos(a); lo=np.zeros(n-1); hi=np.full(n-1,.25)
        for _ in range(34): m=(lo+hi)/2; q=s.F(dx*m,s.yf(zc+dz*m)-.001,zc+dz*m)>0; hi=np.where(q,m,hi); lo=np.where(q,lo,m)
        P=np.stack([dx*lo,zc+dz*lo],-1); return P
    def dense(s,nv=361,nu=401):
        K=np.array([p[1:] for p in s.c["rings"]],float); st=(np.linalg.norm(np.diff(K[:,:2],axis=0),axis=1)+np.linalg.norm(np.diff(K[:,2:],axis=0),axis=1))/2; kv=np.r_[0,np.cumsum(st)]; s.len=kv[-1]; kv/=kv[-1]; s.kv=dict(zip([p[0] for p in s.c["rings"]],kv)); v=np.linspace(0,1,nv)
        q=PchipInterpolator(kv,K)(v); D,B=q[:,:2],q[:,2:].copy(); on=v<s.kv['heel']; B[:,1]=np.where(on,s.yf(B[:,0])-.0015,B[:,1]); l=np.linalg.norm(D-B,axis=1); e=(D-B)/l[:,None]; f=np.interp(v,[0,.5,.75,1],[.18,.34,.48,.5]); c=B+e*(f*l)[:,None]
        lo=np.zeros((nv,2)); hi=np.full((nv,2),.12); sg=np.array([-1,1.])
        for _ in range(30): m=(lo+hi)/2; g=s.F(m*sg,s.yf(B[:,:1])-.0015,B[:,:1])>0; hi=np.where(g,m,hi); lo=np.where(g,lo,m)
        inside=s.F(np.zeros(nv),B[:,1]+0,B[:,0]+.0005)<0; ex=np.where((on&inside)[:,None],lo,0); a1=np.arctan2(ex,(-f*l)[:,None]); a1[~(on&inside)]=np.pi
        for k in (0,1): a1[:,k]=np.minimum(np.maximum.accumulate(gaussian_filter1d(a1[:,k],3,mode="nearest")*0+a1[:,k]),np.pi)
        t=np.linspace(0,1,601); half=[]; G=[]
        for k in (0,1):
            A=a1[:,k:k+1]*t[None]; dx=np.sin(A)*sg[k]; de=np.cos(A); lo_=np.zeros_like(A); hi_=np.full_like(A,.30); z=lambda r:c[:,:1]+de*r*e[:,:1]; y=lambda r:c[:,1:]+de*r*e[:,1:]
            for _ in range(26): m=(lo_+hi_)/2; g=s.F(dx*m,y(m),z(m))>0; hi_=np.where(g,m,hi_); lo_=np.where(g,lo_,m)
            P=np.stack([dx*lo_,y(lo_),z(lo_)],-1); L=np.concatenate([np.zeros((nv,1)),np.cumsum(np.linalg.norm(np.diff(P,axis=1),axis=-1),1)],1); G.append(L[:,-1]); o=np.empty((nv,(nu+1)//2,3))
            for i in range(nv):
                for j in range(3): o[i,:,j]=np.interp(np.linspace(0,L[i,-1],(nu+1)//2),L[i],P[i,:,j])
            half.append(o)
        P=np.concatenate([half[0][:,::-1],half[1][:,1:]],1); P=gaussian_filter1d(P,2.2,axis=0,mode="nearest"); s.nv,s.nu=nv,nu; s.v=v; s.u=np.linspace(-1,1,nu); s.G=np.stack([gaussian_filter1d(g,3,mode="nearest") for g in G]); s.P0=P; s.P=P; s.N=s.normals(P)
    def normals(s,P):
        a=np.gradient(P,axis=1); b=np.gradient(P,axis=0); N=unit(np.cross(b,a)); c=(N*(P-P.mean(1,keepdims=True))).sum(-1).mean(); N=N*np.sign(c); k=s.closed=s.kv["heel"]; i=np.where(s.v>k+.02)[0]; m=unit(N[i,0]+N[i,-1]); N[i,0]=m; N[i,-1]=m; return N
    def girth(s,v,side): return np.interp(v,s.v,s.G[0])*(side<0)+np.interp(v,s.v,s.G[1])*(side>=0)
    def ix(s,u,v): return [np.asarray(v,float)*(s.nv-1),(np.asarray(u,float)+1)/2*(s.nu-1)]
    def get(s,A,u,v):
        i=np.stack(s.ix(u,v)); j=i.reshape(2,-1); return np.stack([map_coordinates(A[...,k],j,order=1,mode="nearest") for k in range(A.shape[-1])],-1).reshape(i.shape[1:]+(A.shape[-1],))
    def at(s,X,v,lift=0.):
        """X: metres from the instep line along the ring; lift: metres off the surface"""
        X,v,lift=np.broadcast_arrays(np.asarray(X,float),np.asarray(v,float),np.asarray(lift,float)); u=np.clip(X/s.girth(v,X),-1,1); n=unit(s.get(s.N,u,v)); return s.get(s.P,u,v)+n*lift[...,None],n
    def press(s,f):
        """f(P,X,V) -> metres outwards: the large relief that becomes part of the form"""
        V=s.v[:,None]+0*s.u[None]; U=s.u[None]+0*V; X=U*s.girth(V,U); h=f(s.P0,X,V); s.P=s.P0+s.N*h[...,None]; s.N=s.normals(s.P)
    def edge(s,name): return s.kv[name]
def contour(F,val=0.):
    """lines F = val on a grid: list of (n,2) arrays of (column,row), in order"""
    F=np.where(F==val,val+1e-12,F)-val; S=F>0; H=S[:,1:]!=S[:,:-1]; W=S[1:]!=S[:-1]; adj={}
    h=lambda r,c:(c+F[r,c]/(F[r,c]-F[r,c+1]),float(r)); w=lambda r,c:(float(c),r+F[r,c]/(F[r,c]-F[r+1,c]))
    n=H[:-1].astype(int)+H[1:]+W[:,:-1]+W[:,1:]; pt={}
    for r,c in zip(*np.where(n>0)):
        e=[]
        for on,k,p in ((H[r,c],(0,r,c),h),(W[r,c+1],(1,r,c+1),w),(H[r+1,c],(0,r+1,c),h),(W[r,c],(1,r,c),w)):
            if on: e.append(k); pt[k]=pt.get(k) or p(k[1],k[2])
        for i in range(0,len(e)-1,2): adj.setdefault(e[i],[]).append(e[i+1]); adj.setdefault(e[i+1],[]).append(e[i])
    seen=set(); out=[]
    for st in [k for k in adj if len(adj[k])==1]+list(adj):
        if st in seen: continue
        l=[st]; seen.add(st)
        while True:
            q=[k for k in adj[l[-1]] if k not in seen]
            if not q: break
            l.append(q[0]); seen.add(q[0])
        if len(l)>4: out.append(np.array([pt[k] for k in l]+([pt[st]] if st in adj[l[-1]] and len(l)>8 else [])))
    return out
def resample(P,step):
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=max(2,int(L[-1]/step)); t=np.linspace(0,L[-1],n); return np.stack([np.interp(t,L,P[:,k]) for k in range(P.shape[1])],-1),t
