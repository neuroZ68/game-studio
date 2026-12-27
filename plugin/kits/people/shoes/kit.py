"""kit.py - small tools shared by all parts: meshes with rigid groups, tubes, the picture sheet, painting on a surface"""
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates, distance_transform_edt
from PIL import Image, ImageDraw
from fabrics import unit, sm, lerp, noise3, fbm
from last import contour, resample
F4=np.float32; TAU=2*np.pi
def grid_tris(nr,nc): i=np.arange(nr*nc).reshape(nr,nc); a,b,c,d=i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]; return np.stack([a,b,c,a,c,d],-1).reshape(-1,3)
def vnorm(V,T,weld=None):
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; f=np.cross(b-a,c-a); N=np.zeros_like(V); Q=T if weld is None else weld[T]
    for k in range(3):
        for d in range(3): N[:,d]+=np.bincount(Q[:,k],f[:,d],len(V))
    return unit(N if weld is None else N[weld])
class Mesh:
    """V points, N normals, U picture places, C colours, T triangles, R the place whose bones each point follows (hard parts: one place)"""
    def __init__(s): s.L=[]; s.n=0
    def add(s,V,T,N,U,C=1.,R=None):
        V=np.asarray(V,float).reshape(-1,3); n=len(V); C=np.broadcast_to(np.asarray(C,float).reshape(-1,1) if np.ndim(C)==1 and np.size(C)==n else np.asarray(C,float),(n,3)); R=V if R is None else np.broadcast_to(np.asarray(R,float),(n,3))
        s.L.append((V,np.asarray(N,float).reshape(-1,3),np.asarray(U,float).reshape(-1,2),np.array(C),np.asarray(T)+s.n,np.array(R))); s.n+=n
    def grid(s,P,U,out,C=1.,R=None,wrap=False,N=None,keep=None):
        """a sheet of rows and columns; out: roughly where the outer side looks (one vector or one per point)"""
        P=np.asarray(P,float); nr,nc=P.shape[:2]; V=P.reshape(-1,3); T=grid_tris(nr,nc)
        if keep is not None: T=T[np.repeat(np.asarray(keep).reshape(-1),2)]
        w=np.arange(nr*nc).reshape(nr,nc)
        if wrap: w=w.copy(); w[:,-1]=w[:,0]
        M=vnorm(V,T,w.reshape(-1)); O=np.broadcast_to(np.asarray(out,float),P.shape).reshape(-1,3)
        if (M*O).sum()<0: T=T[:,::-1]; M=-M
        M=np.where(np.abs(M).sum(1,keepdims=True)<.1,unit(O+1e-12),M); ar=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1); T=T[ar>1e-12]
        if np.ndim(C)==2 or np.ndim(C)==3: C=np.asarray(C).reshape(nr*nc,-1); C=np.broadcast_to(C,(nr*nc,3))
        s.add(V,T,M if N is None else N,U,C,R)
    def done(s):
        a=[np.concatenate([l[k] for l in s.L]) for k in range(6)]; return dict(zip("VNUCTR",a))
def frames(P,nrm=None):
    d=unit(np.gradient(P,axis=0))
    if nrm is None:
        n=np.empty_like(P); q=np.array([0,1.,0]) if abs(d[0,1])<.9 else np.array([1.,0,0])
        for i in range(len(P)): q=unit(q-d[i]*(q@d[i])); n[i]=q
    else: n=unit(nrm-d*(nrm*d).sum(1,keepdims=True))
    return d,n,np.cross(d,n)
def tube(M,P,ra,rb,nrm,rect,step=.110,seg=6,C=1.,R=None,ends=True,u0=0.):
    """lace, cord, wire: oval cross-section ra (along the surface) x rb (away from it). rect: its strip of the sheet (x0,y0,x1,y1 in 0..1), step: metres that strip is long"""
    d,n,b=frames(P,nrm); a=np.linspace(0,TAU,seg+1); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; ra=np.broadcast_to(ra,len(P)); rb=np.broadcast_to(rb,len(P))
    Q=P[:,None]+b[:,None]*(ra[:,None]*np.cos(a))[...,None]+n[:,None]*(rb[:,None]*np.sin(a))[...,None]; x0,y0,x1,y1=rect; t=np.clip((L+u0)/step,0,1); U=np.stack([x0+(x1-x0)*np.repeat(t[:,None],seg+1,1),y0+(y1-y0)*np.repeat((a/TAU)[None],len(P),0)],-1)
    M.grid(Q,U,Q-P[:,None],C if np.ndim(C)<2 else np.repeat(C[:,None],seg+1,1),R,True)
    if ends:
        for i,sg in ((0,-1),(-1,1)): c=np.vstack([P[i],Q[i,:-1]]); k=np.arange(seg); T=np.stack([0*k,1+k,1+(k+1)%seg],-1); nn=np.cross(c[1]-c[0],c[2]-c[0])@d[i]*sg; M.add(c,T if nn>0 else T[:,::-1],np.tile(d[i]*sg,(seg+1,1)),np.tile(U[i,0],(seg+1,1)),C if np.ndim(C)<2 else C[i],None if R is None else R)
class Sheet:
    """the picture that all parts of one thing share: colour, relief (normals), shade-roughness-metal"""
    def __init__(s,w,h): s.w,s.h=w,h; s.c=np.full((h,w,3),.2,F4); s.n=np.zeros((h,w,3),F4); s.n[...,2]=1; s.o=np.ones((h,w,3),F4); s.o[...,2]=0; s.o[...,1]=.8
    def put(s,x,y,c,n,rough,metal=0.,ao=1.):
        h,w=n.shape[:2]; k=(slice(y,y+h),slice(x,x+w)); s.c[k]=c; s.n[k]=n; s.o[k]=np.stack([np.broadcast_to(np.asarray(q,F4),(h,w)) for q in (ao,rough,metal)],-1); return s.rect(x,y,w,h)
    def rect(s,x,y,w,h): return ((x+1.5)/s.w,(y+1.5)/s.h,(x+w-1.5)/s.w,(y+h-1.5)/s.h)
    def pictures(s):
        q=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8); return q(s.c),q(unit(s.n)*.5+.5),q(s.o)
def relief(h,px,py=None):
    """height in metres -> normals, green up"""
    gx=np.gradient(h,axis=1)/px; gy=np.gradient(h,axis=0)/(py or px); return unit(np.stack([-gx,gy,np.ones_like(h)],-1)).astype(F4)
class Canvas:
    """a stretch of the last as a picture: every pixel knows its place in space, so patterns have no seams and stitches the right length"""
    def __init__(s,L,sheet,x0,y0,w,h,v0,v1,px):
        s.L,s.S,s.x0,s.y0,s.w,s.h,s.v0,s.v1,s.px=L,sheet,x0,y0,w,h,v0,v1,px; v=v0+(v1-v0)*(np.arange(h)+.5)/h; X=(np.arange(w)+.5-w/2)*px; s.X,s.V=np.meshgrid(X,v); s.X=s.X.astype(F4); s.V=s.V.astype(F4); s.G=np.where(s.X<0,np.interp(v,L.v,L.G[0])[:,None],np.interp(v,L.v,L.G[1])[:,None]).astype(F4); U=np.clip(s.X/s.G,-1,1)
        s.P=L.get(L.P,U,s.V).astype(F4); s.N=unit(L.get(L.N,U,s.V)).astype(F4); s.out=np.abs(s.X)>s.G; a=np.gradient(s.P,axis=1); b=np.gradient(s.P,axis=0); s.la=np.maximum(np.linalg.norm(a,axis=-1),px*.35); T=a/np.maximum(np.linalg.norm(a,axis=-1),1e-9)[...,None]; s.bt=(b*T).sum(-1); s.lb=np.maximum(np.linalg.norm(b-s.bt[...,None]*T,axis=-1),px*.3)
    def uv(s,X,v): return np.stack(np.broadcast_arrays((s.x0+s.w/2+np.asarray(X)/s.px)/s.S.w,(s.y0+(np.asarray(v)-s.v0)/(s.v1-s.v0)*s.h)/s.S.h),-1)
    def relief(s,h): gt=np.gradient(h,axis=1)/s.la; gb=(np.gradient(h,axis=0)-s.bt*gt)/s.lb; return unit(np.stack([-gt,gb,np.ones_like(h)],-1)).astype(F4)
    def edge(s,f,reach=.012,q=4):
        """signed distance (metres, + inside) to the line f = 0 and the length along it, for pixels nearer than reach"""
        pts=[];off=0.
        for l in contour(f[::q,::q].astype(float)):
            c=l*q; k=[np.clip(c[:,1],0,s.h-1),np.clip(c[:,0],0,s.w-1)]; g=map_coordinates(s.out.astype(F4),k,order=0); P=np.stack([map_coordinates(s.P[...,j],k,order=1) for j in range(3)],-1); P=P[g<.5]
            if len(P)<4: continue
            P=np.concatenate([P[:1],gaussian_filter1d(P,1.5,axis=0,mode="nearest")[1:-1],P[-1:]]); R,t=resample(P,.0004); pts.append(np.c_[R,t+off]); off+=t[-1]+.05
        d=np.where(f>0,reach,-reach).astype(F4); al=np.zeros_like(d)
        if not pts: return d,al
        Q=np.concatenate(pts); near=distance_transform_edt(~((f>0)^np.roll(f>0,1,0)|((f>0)^np.roll(f>0,1,1))))*s.px*.55<reach; e,i=cKDTree(Q[:,:3]).query(s.P[near],distance_upper_bound=reach,workers=8); ok=np.isfinite(e); e=np.where(ok,e,reach); d[near]=np.where(f[near]>0,e,-e); al[near]=Q[np.where(ok,i,0),3]; return d,al
    def finish(s,c,h,rough,metal=0.,ao=1.):
        n=s.relief(h); i=np.arange(s.w)[None]+0*s.X.astype(int); lo=np.argmin(s.out,1)[:,None]+2; hi=(s.w-1-np.argmin(s.out[:,::-1],1))[:,None]-2; i=np.clip(i,lo,hi); g=lambda a:np.take_along_axis(np.broadcast_to(np.asarray(a,F4),s.X.shape) if np.ndim(a)<3 else a,i if np.ndim(a)<3 else i[...,None],1); s.S.put(s.x0,s.y0,g(c),g(n),g(rough),g(metal),g(ao))
def stitch(d,t,at,pitch=.0034,w=.00048,high=.00034,gap=.16):
    """a row of stitches at distance `at` from an edge: height, and where the thread is (0..1)"""
    e=(d-at)/w; a=(t/pitch)%1; on=sm(gap*.5,gap*.5+.14,a)*sm(1-gap*.5,1-gap*.5-.14,a); r=np.sqrt(np.clip(1-e*e,0,1)); th=r*on; hole=np.exp(-(e/1.1)**2)*(1-on); return high*th-.00022*np.exp(-(e/1.9)**2)-.00025*hole,np.clip(th*1.5,0,1)
