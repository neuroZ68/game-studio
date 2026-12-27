"""cobbler.py - shoes and hard things for ANY rigged person.

    python cobbler.py person.glb things.json out.glb

Measures the real foot, wrist, waist and neck, bends the finished shoe (standard size, built once and kept in the temporary folder) to them,
gives weights so that the shoe bends at the ball of the foot and at the ankle, removes the foot skin that cannot be seen and
writes one .glb with the same skeleton, face shapes and movements. Pieces: boots, trainers, belt, watch, tags, bracelet; a piece
that is not in things.json is not made. Metres, person upright, looking to +Z, bones named like Unreal, Mixamo or Godot.
Needs Python 3.10+, NumPy, SciPy, Pillow; tailor.py and fabrics.py one folder up. First pair about a minute, then seconds.

Order for a whole figure: 1. shoes (bracelet; watch if a long sleeve follows) on the bare body  2. tailor.py with "trousers":{...,"belt":true}, it finds the
shoes by itself  3. belt, tags, watch on the dressed figure: they lie on that cloth and move with it. Example files: things_*.json and clothes_*.json one folder up.
  boots, trainers  ease (room round the leg, m), over_trousers, look {leather, suede, textile or canvas, lace, sole: [r,g,b] 0..1 as painted; wear, dirt 0..1.5}, bow "bow"|"tucked"
  belt             style webbing|leather, height, width, off, tilt, force (a belt is left out by itself while a loose shirt hangs over it)
  watch            side l|r, size, up (m above the hand joint), twelve thumb|little, metal dark|steel        tags  drop or length        bracelet  side, up
  drop             [words]: meshes to take off
Not in it yet: a figure that is lifted by its soles (the ankle sits 2 to 3 cm low), a left shoe worn otherwise than the right one, skin that gives way under a strap."""
import sys, os, json, io, hashlib, tempfile, time, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); CACHE=os.path.join(tempfile.gettempdir(),"game_studio_shoes"); sys.path[:0]=[HERE,os.path.dirname(HERE)]
import tailor as TA
from fabrics import unit, sm, lerp, noise3
from scipy.ndimage import gaussian_filter1d
from PIL import Image
CLOTH="clothes tee shirt trouser jean jacket coat jumper belt boots trainers watch tags bracelet".split()
def cached(kind,look):
    src="".join(open(os.path.join(HERE,f)).read() for f in ("kit.py","last.py",*dict(boots=("boot.py","boot_paint.py","spec_boot.py"),trainers=("trainer.py","boot.py","boot_paint.py")).get(kind,())))
    os.makedirs(CACHE,exist_ok=True); p=os.path.join(CACHE,kind+"_"+hashlib.md5((src+json.dumps(look,sort_keys=True)).encode()).hexdigest()[:10]+".npz")
    if not os.path.exists(p):
        if kind=="boots": from boot import Boot as K
        else: from trainer import Trainer as K
        b=K(look); c,n,o=b.S.pictures(); np.savez(p,c=c,n=n,o=o,vc=b.vc,**b.M.done())
    return dict(np.load(p))
class Person:
    def __init__(s,M,skinwords=None):
        s.M=M; V,T,J,W=[],[],[],[]; n=0; s.prims=[]
        for nd in M.j["nodes"]:
            if "mesh" not in nd or "skin" not in nd or any(k in nd.get("name","").lower() for k in CLOTH): continue
            for p in M.j["meshes"][nd["mesh"]]["primitives"]:
                a=p["attributes"]; v=M.acc(a["POSITION"]).astype(float); t=M.acc(p["indices"]).reshape(-1,3).astype(int); s.prims.append((p,n,len(v))); V.append(v); T.append(t+n); J.append(M.acc(a["JOINTS_0"]).astype(int)); W.append(M.acc(a["WEIGHTS_0"]).astype(float)); n+=len(v)
        s.V,s.T,s.J,s.W=map(np.concatenate,(V,T,J,W)); s.B=TA.Body(s.V,s.T,s.J,s.W,M.names,M.parent,M.bind[:,:3,3]); s.P=s.B.P; s.idx={}
        for i,nm in enumerate(M.names): s.idx.setdefault(TA.canon(nm),i)
        s.hide=np.zeros(len(s.V),bool)
    def remove(s):
        """take away triangles whose three corners are hidden"""
        k=0
        for p,o,n in s.prims:
            t=s.M.acc(p["indices"]).reshape(-1,3).astype(int); h=s.hide[o:o+n][t].all(1); k+=h.sum()
            if h.any(): p["indices"]=s.M.new(t[~h].reshape(-1),"SCALAR",5125,34963)
        return int(k)
def bend(m,f,flip):
    """send a mesh through the map f (points -> points); normals follow"""
    V,N=m["V"].astype(float),m["N"].astype(float); q=np.where(np.abs(N[:,:1])<.7,[[1.,0,0]],[[0,1.,0]]); a=unit(np.cross(N,q)); b=np.cross(N,a); e=2e-5; P=f(V); n=np.cross((f(V+a*e)-f(V-a*e)),(f(V+b*e)-f(V-b*e))); n=unit(n)*(-1 if flip else 1); T=m["T"]; return P,n,(T[:,::-1] if flip else T)
def bones(p,W):
    """dict bone -> weight per point  ->  JOINTS and WEIGHTS"""
    k=list(W); A=np.stack([W[i] for i in k],1); o=np.argsort(-A,1)[:,:4]; w=np.take_along_axis(A,o,1); j=np.array(k)[o]; 
    if w.shape[1]<4: z=4-w.shape[1]; w=np.pad(w,((0,0),(0,z))); j=np.pad(j,((0,0),(0,z)))
    w[w<.004]=0; w/=w.sum(1,keepdims=True); j[w==0]=0; return j,w
def make_material(M,name,pics,rough=1.,double=False):
    pt=lambda a,nm:M.picture(a,nm,93); c,nn,o=pics; mt=dict(name=name,doubleSided=double,pbrMetallicRoughness=dict(baseColorFactor=[1.,1.,1.,1.],metallicFactor=1.,roughnessFactor=rough,baseColorTexture=dict(index=pt(c,name+"_colour"))),normalTexture=dict(index=pt(nn,name+"_relief"))); i=pt(o,name+"_shade_rough_metal"); mt["pbrMetallicRoughness"]["metallicRoughnessTexture"]=dict(index=i); mt["occlusionTexture"]=dict(index=i); M.j["materials"].append(mt); return len(M.j["materials"])-1
def add(M,name,parts,pics,rough=1.,double=False,mat=None):
    """parts: list of dicts V N U C T J W -> one mesh with one material"""
    n=0; A={k:[] for k in "VNUCTJWG"}
    for p in parts:
        for k in "VNUCJW": A[k].append(p[k])
        A["T"].append(p["T"]+n); n+=len(p["V"]); A["G"].append(TA.tangents(p["V"],p["N"],p["U"],p["T"]))
    A={k:np.concatenate(v) for k,v in A.items()}; g=A["G"]; bad=~np.isfinite(g).all(1)|(np.linalg.norm(g[:,:3],axis=1)<.5); t=unit(np.cross(A["N"],[.3,.5,.81])); g[bad]=np.c_[t,np.ones(len(t))][bad]
    if pics is None: M.j["materials"].append(dict(name="glass",alphaMode="BLEND",pbrMetallicRoughness=dict(baseColorFactor=[.75,.80,.85,.10],metallicFactor=0.,roughnessFactor=.04))); mat=len(M.j["materials"])-1
    if mat is None: mat=make_material(M,name if name in ("boots","trainers") else "gear",pics,rough,double)
    at=dict(POSITION=M.new(A["V"],"VEC3",target=34962,mm=True),NORMAL=M.new(A["N"],"VEC3",target=34962),TANGENT=M.new(g,"VEC4",target=34962),TEXCOORD_0=M.new(A["U"],"VEC2",target=34962))
    if np.abs(A["C"]-1).max()>.01: C=np.clip(A["C"]/max(1,A["C"].max()),0,1)**2.2; at["COLOR_0"]=M.new(np.round(np.c_[C,np.ones(len(C))]*65535),"VEC4",5123,34962); M.j["accessors"][at["COLOR_0"]]["normalized"]=True
    at["JOINTS_0"]=M.new(A["J"],"VEC4",5123,34962); at["WEIGHTS_0"]=M.new(A["W"],"VEC4",target=34962)
    M.j["meshes"].append(dict(name=name,primitives=[dict(attributes=at,indices=M.new(A["T"].reshape(-1),"SCALAR",5125,34963),material=mat)])); M.j["nodes"].append(dict(name=name,mesh=len(M.j["meshes"])-1,skin=0))
    k=len(M.j["nodes"])-1; host=next((q for q in M.j["nodes"] if any("mesh" in M.j["nodes"][c] and "skin" in M.j["nodes"][c] for c in q.get("children",[])) ),None); (host["children"] if host else M.j["scenes"][0]["nodes"]).append(k); print(f"  {name}: {len(A['T'])} triangles, {len(A['V'])} points"); return mat
# ------------------------------------------------------------------ feet
def foot_of(p,q):
    """measures of one foot in its own directions: d forward, o outward"""
    B=p.B; an,toe=p.P["foot"+q],p.P.get("toe"+q); S=B.S[(B.sg["foot"+q]>.5)]; sx=1 if q=="_l" else -1; d=unit(((toe-an) if toe is not None else np.array([0,0,1.]))*[1,0,1]); bare=len(S)>2000
    if bare:
        for _ in range(3): o=np.array([d[2],0,-d[0]])*sx; z=S@d; x=S@o; a,b=np.percentile(z,[.1,99.9]); t=(z-a)/(b-a); mid=lambda u,v:np.mean(np.percentile(x[(t>u)&(t<v)&(S[:,1]<an[1]*.75)],[1,99])); c0,c1=mid(.06,.2),mid(.62,.74); d=unit(d+o*(c1-c0+.000)/((b-a)*.55))
        o=np.array([d[2],0,-d[0]])*sx; z=S@d; x=S@o; a,b=np.percentile(z,[.05,99.95]); t=(z-a)/(b-a); w=np.ptp(np.percentile(x[(t>.6)&(t<.78)],[.5,99.5])); c0=np.mean(np.percentile(x[(t>.06)&(t<.2)&(S[:,1]<an[1]*.75)],[1,99])); low=S[:,1].min()
    else: o=np.array([d[2],0,-d[0]])*sx; k=np.linalg.norm(((toe-an) if toe is not None else np.array([0,0,.13]))*[1,0,1])/.135; a=an@d-.060*k; b=a+.262*k; w=.098*k; c0=an@o; low=0.
    return dict(d=d,o=o,z0=a,z1=b,L=b-a,W=w,x0=c0,ankle=an,za=an@d-a,zt=(toe@d-a) if toe is not None else None,low=low,sx=sx,q=q,bare=bare)
def leg_slices(p,f,ys,zmax=9.):
    """centre and half widths of the leg at the heights ys, in the directions of the foot"""
    B=p.B; S=B.S[(B.sg["leg"+f["q"]]>.5)]; r=[]
    for y in ys:
        s=S[np.abs(S[:,1]-y)<.004]; 
        if len(s)<40: r.append([np.nan]*4); continue
        x,z=s@f["o"]-f["x0"],s@f["d"]-f["z0"]; m=z<zmax; x,z=x[m],z[m]; x0,x1=np.percentile(x,[.5,99.5]); z0,z1=np.percentile(z,[.5,99.5]); r.append([(x0+x1)/2,(z0+z1)/2,(x1-x0)/2,(z1-z0)/2])
    r=np.array(r); g=np.isfinite(r[:,0])
    if g.sum()<3: return None
    return np.stack([np.interp(ys,ys[g],r[g,k]) for k in range(4)],1)
def shoes(M,p,c,kind):
    ref=cached(kind,c.get("look",{})); ease=c.get("ease",.0035); parts=[]; F=[foot_of(p,q) for q in("_l","_r")]; Lm=np.mean([f["L"] for f in F]); Wm=np.mean([f["W"] for f in F])
    toe_room,heel=dict(boots=(.0135,.0065),trainers=(.0105,.0050))[kind]; k=(Lm+toe_room+heel)/.300; kx=float(np.clip((Wm+dict(boots=.004,trainers=.002)[kind])/(.1035*k),.93,1.12)); ytop=ref["V"][:,1].max()*k
    for f in F:
        ys=np.linspace(.05,.30,51); leg=leg_slices(p,f,ys,9. if kind=="boots" else .092*k)
        if kind=="boots": from spec_boot import BOOT as SP
        else: from trainer import TRAINER as SP
        from last import tab
        bk,fr,hw=tab(*SP["back"]),tab(*SP["front"]),tab(*SP["half"]); y_=np.linspace(0,.26,131); b_,f_,w_=bk(y_),fr(y_),hw(y_); y0,y1=dict(boots=(.085,.150),trainers=(.035,.070))[kind]; wall=dict(boots=.0098,trainers=.0070)[kind]; tc=c.get("over_trousers",0.)
        if leg is not None: L_=np.stack([np.interp(y_*k,ys,leg[:,j]) for j in range(4)],1); L_=gaussian_filter1d(L_,4,axis=0,mode="nearest")
        def fmap(V,f=f,leg=leg):
            x,y,z=V.T; X,Y,Z=x*k*kx,y*k,z*k-heel
            if leg is not None:
                t=sm(y0,y1,y); g=lambda a:np.interp(y,y_,a); zc=(g(b_)+g(f_))/2; hd=(g(f_)-g(b_))/2; tw=np.maximum(g(L_[:,2])+ease+wall+tc,g(w_)*k*.86); td=np.maximum(g(L_[:,3])+ease+wall+tc,hd*k*.86); X=lerp(X,g(L_[:,0])+x/g(w_)*tw,t); Z=lerp(Z,g(L_[:,1])+(z-zc)/hd*td,t) if kind=="boots" else Z
            return f["o"]*(f["x0"]+X)[:,None]+np.array([0,1.,0])*Y[:,None]+f["d"]*(f["z0"]+Z)[:,None]
        flip=f["sx"]<0; V,N,T=bend(ref,fmap,flip); nz_=np.clip(noise3(ref["R"]*21+(3.3 if flip else 11.7),2)+.55*noise3(ref["R"]*47+(1.3 if flip else 5.1),1)+.15,0,1); tint=1-nz_[:,None]*np.array([.17,.19,.22]); R=fmap(ref["R"].astype(float)); y=R[:,1]; x=R@f["o"]-f["x0"]; z=R@f["d"]-f["z0"]; ja=f["ankle"][1]; cf=sm(ja-.030,ja+.060,y+.25*(z-f["za"])*0); W={}; ti=p.idx.get("toe"+f["q"])
        zt=f["zt"] if f["zt"] is not None else None; to=sm(zt-.024,zt+.020,z+.30*x-.10*np.maximum(y-.03,0))*(1-cf) if ti is not None else 0*cf; W[p.idx["shin"+f["q"]]]=cf; W[p.idx["foot"+f["q"]]]=(1-cf)*1.-to
        if ti is not None: W[ti]=to
        J,w=bones(p,W); parts.append(dict(V=V,N=N,U=ref["U"].astype(float),C=ref["C"].astype(float)*tint,T=T,J=J,W=w)); lowest=V[:,1].min(); V[:,1]-=lowest
        # hide the skin inside
        g=p.B.g["leg"+f["q"]]>.5; zr=(p.V@f["d"]-f["z0"]+heel)/k; cut=.165*k if kind=="boots" else np.interp(zr,[0,.05,.075,.10,.112],[.074,.060,.058,.074,.108])*k; p.hide|=g&(p.V[:,1]<cut)
    print(f"  foot {Lm*1000:.0f} x {Wm*1000:.0f} mm, lowest skin {min(f['low'] for f in F)*1000:.1f} mm -> scale {k:.3f}, width x{kx:.2f}, reaches {ytop*100:.1f} cm (collar {dict(boots=.198,trainers=.075)[kind]*k*100:.1f})"); add(M,kind,parts,(ref["c"],ref["n"],ref["o"]),double=True); return k
def main():
    a=sys.argv; t=time.time(); M=TA.Model(a[1]); c=json.load(open(a[2])) if os.path.exists(a[2]) else json.loads(a[2])
    if c.get("drop"): print("  dropped nodes",len(M.drop(c["drop"])))
    for m in M.j["meshes"]:   # a file whose face shapes were all left fully on (seen in one export): every engine would show a torn face
        if len(m.get("weights",[]))>5 and min(m["weights"])==1: m["weights"]=[0.]*len(m["weights"]); print("  resting face shapes of",m.get("name"),"set from 1 to 0")
    p=Person(M)
    for kind in ("boots","trainers"):
        if kind in c: shoes(M,p,c[kind],kind)
    if any(k in c for k in ("belt","watch","tags","bracelet")):
        import hard; hard.make(M,p,c)
    print("  hidden skin triangles removed:",p.remove()); M.save(a[3]); print(f"  {time.time()-t:.1f} s")
if __name__=="__main__": main()
