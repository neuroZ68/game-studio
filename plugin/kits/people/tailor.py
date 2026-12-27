"""tailor.py - cuts clothes for ANY rigged person and puts them on.

    python tailor.py person.glb clothes.json dressed.glb        (a .blend works too: --blender PATH_OF_BLENDER)
    python tailor.py person.glb clothes.json dressed.glb --check walk        (also tells where the cloth stretches in a movement)

What it does: measures the body (slices round trunk, neck, head, arms and legs), cuts coat, jumper, trousers, boots and a
knitted cap to these measures, lets coat, sleeves and trouser legs fall and crumple in a small cloth simulation, takes the
bone weights from the skin underneath and smooths them, paints tiling cloth, darkens the corners, removes the skin that the
clothes hide and writes one .glb with the same skeleton, face shapes and movements as before.
Needs Python 3.10+, NumPy, SciPy, Pillow; fabrics.py, garb.py and sewn.py next to it. About 12 seconds a garment.

The person: metres, upright, one skeleton; arms may hang down or stand off up to about 60 degrees. Bone names like Unreal
(thigh_l, upperarm_l), Mixamo (LeftUpLeg, LeftArm) or Godot (LeftUpperLeg, LeftUpperArm). The body skin should be whole under
the old clothes; small holes are bridged; without skin on the trunk the old clothes are measured instead (looser fit), or give
--body whole_body.npz (V points, T triangles, J bone numbers, W weights).

Numbers to change first (clothes.json; leave a garment out and it is not made):
  tee {hem 1.0, tucked, fit, ease, folds, sleeve .52, neck_open, neck_front, color, wear}          T-shirt with rib band and stitched hems
  trousers.style "field" (cargo pockets, double knee, into: true = bloused at the boot, false = open hem) or "jeans" (denim, five pockets)
           {waist .105 m above the hip joint, fit, knee and hem = radius in m, stack = surplus length, belt: true = loops stand off, boot = height
            of the shoe in m if no shoes are in the file; shoes that are there are found}
  jacket {hem 1.04, cloth canvas|denim|twillwork|ripstop, open [neck, chest, waist, hem: half opening in m], collar, stand, cuff_ease, buttons}
           these three are sewn as one net each (garb.py, sewn.py) and need whole skin under them; the lines below are for the older pieces
  coat.hem 0.66      hem height as a share of the hip joint's height (0.95 jacket, 0.66 mid thigh, 0.35 long)
  coat.fit 0.017     metres between body and coat (0.012 slim, 0.030 roomy);  coat.open 0.46 half opening at the front, radians
  *.color [r,g,b]    cloth colour, 0..1 as in a paint program;  *.cloth knit plain rib corduroy twill oilskin felt
  coat.folds 1.0     strength of the creases, 0..1.5;  boots.height 0.40 share of the hip height
  ribbons ["beard","brow"]  names of hair made of ribbons: turns them the right way round (backs look black in engines)
  cap.front/side/back  brim height between chin (0) and crown (1);  jumper.collar roll | crew;  drop: names of meshes to remove
"""
import sys, json, struct, io, os, re, subprocess, tempfile, time, numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.interpolate import PchipInterpolator
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import fabrics as FB
from fabrics import unit,sm,lerp,noise3,fbm
TAU=2*np.pi
DEFAULT=dict(
 jumper=dict(hem=.93,fit=.009,color=[.235,.295,.365],cloth="knit",collar="roll",collar_height=.80),
 coat=dict(hem=.66,fit=.017,flare=.040,open=.46,color=[.70,.50,.17],cloth="oilskin",collar_color=[.25,.145,.085],collar_cloth="corduroy",collar_height=1.,sleeve=.96,buttons=5,pockets=True,folds=1.),
 trousers=dict(fit=.012,color=[.27,.225,.185],cloth="corduroy",tucked=True,folds=1.,style=None,boot=0.,shoe_thick=.012,lift=0.,belt=False,loops=True,wear=1.,seed=1,steps=80),
 boots=dict(height=.40,color=[.32,.355,.32],rough=.42),
 tee=dict(pleats=.05,hem=1.0,fit=.0045,ease=.05,folds=1.,seed=1,sleeve=.52,sleeve_ease=.0085,color=[.42,.44,.40],cloth="jersey",tucked=False,tuck_below=.02,neck_open=.014,neck_front=.082,neck_back=.022,band=.019,shoulder=.004,thread=1.0,wear=1.,steps=90),
 jacket=dict(hem=1.04,fit=.010,under=.007,ease=.03,folds=1.,color=[.34,.30,.22],cloth="canvas",thread=[.30,.26,.18],wear=1.,seed=1,steps=80,rings=44,sleeve=.0,cuff_ease=.010,neck_open=.015,neck_front=.085,shoulder=.010,open=[.035,.060,.075,.085],yoke=.045,buttons=6,collar=.040,stand=.024,thick=.003),
 cap=dict(front=.80,side=.61,back=.40,turnup=.055,crown=.014,color=[.38,.125,.09],cloth="rib"))
# ------------------------------------------------------------------ glb
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
class Model:
    def __init__(s,path):
        b=open(path,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; s.j=json.loads(b[20:20+n]); d=memoryview(b)[28+n:]; s.bv=[]
        for v in s.j.get("bufferViews",[]): o=v.get("byteOffset",0); s.bv.append([bytes(d[o:o+v["byteLength"]]),v.get("target"),v.get("byteStride")])
        for k in("materials","textures","images","samplers","animations"): s.j.setdefault(k,[])
        sk=s.j["skins"][0]; s.joints=sk["joints"]; s.names=[s.j["nodes"][i].get("name",str(i)) for i in s.joints]; s.bind=np.linalg.inv(s.acc(sk["inverseBindMatrices"]).reshape(-1,4,4).transpose(0,2,1).astype(float)); s.tri=0
        s.parent=[-1]*len(s.joints); pos={k:i for i,k in enumerate(s.joints)}
        for i,k in enumerate(s.joints):
            for c in s.j["nodes"][k].get("children",[]):
                if c in pos: s.parent[pos[c]]=i
    def acc(s,i):
        a=s.j["accessors"][i]; n=NC[a["type"]]; t=CT[a["componentType"]]; z=np.dtype(t).itemsize
        if "bufferView" in a:
            b,_,st=s.bv[a["bufferView"]]; o=a.get("byteOffset",0)
            if st and st!=n*z: r=np.lib.stride_tricks.as_strided(np.frombuffer(b,np.uint8,offset=o)[:],(a["count"],n*z),(st,1)).copy().view(t).reshape(-1,n)
            else: r=np.frombuffer(b,t,a["count"]*n,o).reshape(-1,n)
        else: r=np.zeros((a["count"],n),t)
        if "sparse" in a:
            r=r.copy(); q=a["sparse"]; ix=np.frombuffer(s.bv[q["indices"]["bufferView"]][0],CT[q["indices"]["componentType"]],q["count"],q["indices"].get("byteOffset",0)); r[ix]=np.frombuffer(s.bv[q["values"]["bufferView"]][0],t,q["count"]*n,q["values"].get("byteOffset",0)).reshape(-1,n)
        return r.astype(np.float32)/np.iinfo(t).max if a.get("normalized") else r
    def new(s,a,ty,ct=5126,target=None,mm=False):
        a=np.ascontiguousarray(a,CT[ct]); s.bv.append([a.tobytes(),target,None]); d=dict(bufferView=len(s.bv)-1,componentType=ct,count=len(a),type=ty)
        if mm: q=a.reshape(len(a),-1); d.update(min=[float(x) for x in q.min(0)],max=[float(x) for x in q.max(0)])
        s.j["accessors"].append(d); return len(s.j["accessors"])-1
    def picture(s,arr,name,q=92):
        f=io.BytesIO(); Image.fromarray(arr).save(f,"JPEG",quality=q,subsampling=0); s.bv.append([f.getvalue(),None,None]); s.j["images"].append(dict(bufferView=len(s.bv)-1,mimeType="image/jpeg",name=name))
        if not hasattr(s,"smp"): s.j["samplers"].append(dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)); s.smp=len(s.j["samplers"])-1
        s.j["textures"].append(dict(sampler=s.smp,source=len(s.j["images"])-1)); return len(s.j["textures"])-1
    def material(s,name,pics=None,color=(1,1,1),rough=.9,double=True):
        p=dict(baseColorFactor=[*map(float,color),1.],metallicFactor=0.,roughnessFactor=float(rough)); m=dict(name=name,doubleSided=double,pbrMetallicRoughness=p)
        if pics:
            p["baseColorTexture"]=dict(index=s.picture(pics[0],name+"_colour")); m["normalTexture"]=dict(index=s.picture(pics[1],name+"_relief"))
            if len(pics)>2: p["metallicRoughnessTexture"]=dict(index=s.picture(pics[2],name+"_gloss",88)); p["roughnessFactor"]=1.
        s.j["materials"].append(m); return len(s.j["materials"])-1
    def drop(s,keys):
        """remove meshes whose node, mesh or material name contains one of the words"""
        out=[]
        for i,n in enumerate(s.j["nodes"]):
            if "mesh" in n:
                m=s.j["meshes"][n["mesh"]]; t=" ".join([n.get("name",""),m.get("name","")]).lower()
                if any(k.lower() in t for k in keys): out.append(i); n.pop("mesh"); n.pop("skin",None)
        return out
    def save(s,path):
        j=s.j; kill={i for i,n in enumerate(j["nodes"]) if "mesh" not in n and "children" not in n and i not in set(s.joints) and "camera" not in n}
        keep=[i for i in range(len(j["nodes"])) if i not in kill]; mp={o:n for n,o in enumerate(keep)}
        for a in j["animations"]:
            a["channels"]=[c for c in a["channels"] if c["target"].get("node") in mp and not(c["target"]["path"]=="weights" and "mesh" not in j["nodes"][c["target"]["node"]])]; us=sorted({c["sampler"] for c in a["channels"]}); sm_={o:n for n,o in enumerate(us)}; a["samplers"]=[a["samplers"][k] for k in us]
            for c in a["channels"]: c["sampler"]=sm_[c["sampler"]]; c["target"]["node"]=mp[c["target"]["node"]]
        j["nodes"]=[j["nodes"][i] for i in keep]
        for n in j["nodes"]:
            if "children" in n: n["children"]=[mp[c] for c in n["children"] if c in mp]
        for q in j["scenes"]: q["nodes"]=[mp[c] for c in q["nodes"] if c in mp]
        for q in j["skins"]: q["joints"]=[mp[c] for c in q["joints"]]; q.update({"skeleton":mp[q["skeleton"]]} if q.get("skeleton") in mp else {}); 
        def comp(name,uses):   # keep only what is used, in order
            u=sorted({r[k] for r,k in uses}); m={o:n for n,o in enumerate(u)}; j[name]=[j[name][i] for i in u]
            for r,k in {(id(r),k):(r,k) for r,k in uses}.values(): r[k]=m[r[k]]
        comp("meshes",[(n,"mesh") for n in j["nodes"] if "mesh" in n]); P=[p for m in j["meshes"] for p in m["primitives"]]; comp("materials",[(p,"material") for p in P if "material" in p])
        def texs(o): return [x for k,v in o.items() for x in ([(v,"index")] if k.endswith("Texture") and isinstance(v,dict) else texs(v) if isinstance(v,dict) else [])]
        comp("textures",[x for m in j["materials"] for x in texs(m)]); comp("images",[(t,"source") for t in j["textures"] if "source" in t]); comp("samplers",[(t,"sampler") for t in j["textures"] if "sampler" in t])
        A=[(p["attributes"],k) for p in P for k in p["attributes"]]+[(p,"indices") for p in P if "indices" in p]+[(t,k) for p in P for t in p.get("targets",[]) for k in t]+[(q,"inverseBindMatrices") for q in j["skins"]]+[(x,k) for a in j["animations"] for x in a["samplers"] for k in("input","output")]
        comp("accessors",A); s.tri=sum(j["accessors"][p["indices"]]["count"]//3 for p in P)
        B=[(a,"bufferView") for a in j["accessors"] if "bufferView" in a]+[(a["sparse"][k],"bufferView") for a in j["accessors"] if "sparse" in a for k in("indices","values")]+[(i,"bufferView") for i in j["images"]]
        us=sorted({r[k] for r,k in B}); m={o:n for n,o in enumerate(us)}; [r.__setitem__(k,m[r[k]]) for r,k in B]; out=bytearray(); j["bufferViews"]=[]
        for i in us:
            d,t,st=s.bv[i]; out+=b"\0"*(-len(out)%4); v=dict(buffer=0,byteOffset=len(out),byteLength=len(d)); v.update({"target":t} if t else {}); v.update({"byteStride":st} if st else {}); j["bufferViews"].append(v); out+=d
        out+=b"\0"*(-len(out)%4); j["buffers"]=[dict(byteLength=len(out))]; [j.pop(k) for k in("textures","images","samplers","animations","materials") if not j[k]]
        t=json.dumps(j,separators=(",",":")).encode(); t+=b" "*(-len(t)%4); open(path,"wb").write(struct.pack("<III",0x46546C67,2,28+len(t)+len(out))+struct.pack("<II",len(t),0x4E4F534A)+t+struct.pack("<II",len(out),0x004E4942)+bytes(out)); print(path,"| triangles",s.tri,"| MB",round((28+len(t)+len(out))/1e6,1))
# ------------------------------------------------------------------ bones
CORE=dict(hips="pelvis hips hip root_hips".split(),clav="clavicle shoulder clav collar".split(),arm="upperarm arm uparm".split(),fore="lowerarm forearm fore loarm".split(),hand="hand wrist".split(),thigh="thigh upleg upperleg".split(),shin="calf leg lowerleg shin".split(),foot="foot ankle".split(),toe="ball toebase toes toe".split(),neck=["neck"],head=["head"],spine="spine chest upperchest torso abdomen".split())
def canon(name):
    n=name.split(":")[-1]; l=n.lower(); side=""
    m=re.match(r"^(left|right)[ _.]?(.*)$",l) 
    if m: side="_"+m[1][0]; l=m[2]
    else:
        m=re.match(r"^(.*?)[ _.](l|r|left|right)$",l) or re.match(r"^(.*[a-z0-9])(L|R)$",n)
        if m: side="_"+m[2][0].lower(); l=m[1].lower()
    l=re.sub(r"[ _.\-]*\d*$","",l).replace("_","")
    for k,v in CORE.items():
        if l in v: return k+(side if k not in("hips","neck","head","spine") else "")
    return None
class Body:
    """the skin with its weights, and what the tailor's tape finds"""
    def __init__(s,V,T,J,W,names,parent,joints):
        s.V,s.T,s.J,s.names=V,T,J,names; s.W=W/np.maximum(W.sum(1,keepdims=True),1e-9); s.nb=len(names); reg=[canon(n) for n in names]
        for i in range(s.nb):
            k=i
            while k>=0 and reg[k] is None: k=parent[k]
            reg[i]=reg[k] if k>=0 else "hips"
        s.reg=reg; s.joints=joints; s.P={}
        for i,n in enumerate(names):
            c=canon(n)
            if c and c not in s.P: s.P[c]=joints[i]
        spine=[joints[i] for i,n in enumerate(names) if canon(n)=="spine"]; s.P["spine"]=spine[0] if spine else (s.P["hips"]*.5+s.P["neck"]*.5)
        need=[k+q for k in("arm","fore","hand","thigh","shin","foot") for q in("_l","_r")]+["neck","head","hips"]; miss=[k for k in need if k not in s.P]
        if miss: raise SystemExit("bones not recognised: "+", ".join(miss)+"\nfound: "+", ".join(names))
        g=lambda ks: sum(s.W*np.isin(s.J,[i for i in range(s.nb) if reg[i] in ks]) for _ in (0,)).sum(1)
        s.g={"arm"+q:g(["arm"+q,"fore"+q,"hand"+q]) for q in("_l","_r")}; s.g.update({"leg"+q:g(["thigh"+q,"shin"+q,"foot"+q,"toe"+q]) for q in("_l","_r")}); s.g.update(foot_l=g(["foot_l","toe_l"]),foot_r=g(["foot_r","toe_r"]),hand=g(["hand_l","hand_r"]),head=g(["head"]),neck=g(["neck"]),clav_l=g(["clav_l"]),clav_r=g(["clav_r"]))
        a,b,c=[V[T[:,k]] for k in range(3)]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1); r=np.random.default_rng(1); k=r.choice(len(T),700000,p=ar/ar.sum()); u=r.random((len(k),2)); f=u.sum(1)>1; u[f]=1-u[f]; w=np.c_[1-u.sum(1),u]
        s.S=(V[T[k]]*w[...,None]).sum(1); s.sg={n:(x[T[k]]*w).sum(1) for n,x in s.g.items()}; s.arms=s.sg["arm_l"]+s.sg["arm_r"]
def fill(R):
    """close gaps of a (rows, angles) table of radii: first round the ring, then along it"""
    n,m=R.shape; x=np.arange(m)
    for i in range(n):
        k=np.isfinite(R[i])
        if k.sum()>m*.45: q=np.where(k)[0]; R[i]=np.interp(x,np.r_[q-m,q,q+m],np.tile(R[i][q],3))
    for a in range(m):
        k=np.where(np.isfinite(R[:,a]))[0]; R[:,a]=np.interp(np.arange(n),k,R[k,a]) if len(k) else np.nan
    for i in range(n):
        k=np.where(np.isfinite(R[i]))[0]; R[i]=np.interp(x,np.r_[k-m,k,k+m],np.tile(R[i][k],3))
    return R
class Trunk:
    """radius of the body round an upright line, for every height and angle (0 = front, + = his left)"""
    def __init__(s,p,y0,y1,ny=190,na=72,skirt_from=None,smooth=(1.6,1.3),cx=None):
        s.y0,s.y1,s.ny,s.na=y0,y1,ny,na; ys=np.linspace(y0,y1,ny); p=p[(p[:,1]>y0-.01)&(p[:,1]<y1+.01)]; b=np.clip(((p[:,1]-y0)/(y1-y0)*(ny-1)).round().astype(int),0,ny-1); c=np.full((ny,2),np.nan)
        for i in range(ny):
            q=p[b==i]
            if len(q)>30: a=np.percentile(q[:,[0,2]],[1.5,98.5],axis=0); c[i]=a.mean(0)
        for k in (0,1): g=np.isfinite(c[:,k]); c[:,k]=gaussian_filter1d(np.interp(ys,ys[g],c[g,k]),5,mode="nearest")
        if cx is not None: c[:,0]=cx
        s.c=c; d=p[:,[0,2]]-c[b]; r=np.hypot(*d.T); a=np.round((np.arctan2(d[:,0],d[:,1])%TAU)/TAU*na).astype(int)%na; R=np.full((ny,na),-1.); np.maximum.at(R,(b,a),r); R[R<0]=np.nan; R=fill(R)
        if skirt_from is not None:
            i0=int((skirt_from-y0)/(y1-y0)*(ny-1))
            for i in range(i0-1,-1,-1): R[i]=np.maximum(R[i],R[i+1])
        s.R=gaussian_filter(R,smooth,mode=("nearest","wrap"))
    def at(s,y,a): f=np.clip((y-s.y0)/(s.y1-s.y0)*(s.ny-1),0,s.ny-1); g=(a%TAU)/TAU*s.na; return map_coordinates(np.c_[s.R,s.R[:,:1]],[f,g],order=1,mode="nearest")
    def mid(s,y): f=np.clip((y-s.y0)/(s.y1-s.y0)*(s.ny-1),0,s.ny-1); return np.stack([np.interp(f,np.arange(s.ny),s.c[:,k]) for k in (0,1)],-1)
    def pos(s,y,a,off=0.): c=s.mid(y); r=s.at(y,a)+off; return np.stack([c[...,0]+r*np.sin(a),y+0*r,c[...,1]+r*np.cos(a)],-1)
    def push(s,Q,off): c=s.mid(Q[:,1]); d=Q[:,[0,2]]-c; r=np.hypot(*d.T)+1e-9; m=s.at(Q[:,1],np.arctan2(d[:,0],d[:,1]))+off; f=np.maximum(1,m/r); O=Q.copy(); O[:,0]=c[:,0]+d[:,0]*f; O[:,2]=c[:,1]+d[:,1]*f; return O
class Limb:
    """radius of the body round a bent line: arm, leg or neck"""
    def __init__(s,p,pts,nt=120,na=40,round_=.022,limit=None,smooth=(2.2,1.4)):
        pts=np.array(pts,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; t=np.linspace(0,L[-1],nt); c=np.stack([np.interp(t,L,pts[:,k]) for k in range(3)],-1); sg=round_/(t[1]-t[0]); c=gaussian_filter1d(np.concatenate([2*c[:1]-c[40:0:-1],c,2*c[-1:]-c[-2:-42:-1]]),sg,axis=0)[40:-40]
        s.t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; s.c=c; s.L=s.t[-1]; s.at_pts=[float(s.t[np.argmin(np.linalg.norm(c-q,axis=1))]) for q in pts]; s.nt,s.na=nt,na; s.frames(); s.tree=cKDTree(c)
        T,A,r=s.coord(p); k=(T>0)&(T<s.L)&(r<(limit or .25)); i=np.round(T[k]/s.L*(nt-1)).astype(int); a=np.round((A[k]%TAU)/TAU*na).astype(int)%na; R=np.full((nt,na),-1.); np.maximum.at(R,(i,a),r[k]); R[R<0]=np.nan; s.R=gaussian_filter(fill(R),smooth,mode=("nearest","wrap"))
    def frames(s): s.D=unit(np.gradient(s.c,axis=0)); f=np.array([0,0,1.]); s.X=unit(np.cross(f,s.D)); s.Z=np.cross(s.D,s.X)
    def ip(s,A,t): return np.stack([np.interp(t,s.t,A[:,k]) for k in range(3)],-1)
    def coord(s,Q):
        i=s.tree.query(Q)[1]; t=np.clip(s.t[i]+((Q-s.c[i])*s.D[i]).sum(-1),-.05,s.L+.05); v=Q-s.ip(s.c,t); x=(v*unit(s.ip(s.X,t))).sum(-1); z=(v*unit(s.ip(s.Z,t))).sum(-1); return t,np.arctan2(x,z),np.hypot(x,z)
    def rad(s,t,a): return map_coordinates(np.c_[s.R,s.R[:,:1]],[np.clip(np.interp(t,s.t,np.arange(s.nt)),0,s.nt-1),(a%TAU)/TAU*s.na],order=1,mode="nearest")
    def pos(s,t,a,off=0.,r=None): r=(s.rad(t,a) if r is None else r)+off; return s.ip(s.c,t)+(r*np.sin(a))[...,None]*unit(s.ip(s.X,t))+(r*np.cos(a))[...,None]*unit(s.ip(s.Z,t))
    def keep(s,Q,lo,hi):
        """push points out of the limb and hold them within reach. lo, hi: metres from the skin (functions of t)"""
        t,a,r=s.coord(Q); R=s.rad(t,a); q=np.clip(r,R+lo(t),R+hi(t)); k=(t>-.02)&(t<s.L+.02); c=s.ip(s.c,t); return np.where(k[:,None],Q+(Q-c)/np.maximum(r,1e-6)[:,None]*(q-r)[:,None],Q)
# ------------------------------------------------------------------ cloth
def lens(P,wrap): return np.linalg.norm(np.diff(P,axis=0),axis=-1),np.linalg.norm((np.roll(P,-1,1)-P) if wrap else np.diff(P,axis=1),axis=-1)
def solve(P0,Lr,Lc,wrap,pin,collide,steps=110,it=14,g=.5,bend=.15,shear=.35,seed=0):
    """position-based cloth on a (rows, columns) grid; Lr, Lc: the cut lengths down and across. More cut length than room = folds"""
    nr,nc=P0.shape[:2]; I=np.arange(nr*nc).reshape(nr,nc); C=[]
    for k in (0,1): C.append((I[k:-1:2],I[k+1::2],Lr[k::2],1.))
    J=np.roll(I,-1,1) if wrap else I[:,1:]; K=I if wrap else I[:,:-1]
    for k in (0,1): C.append((K[:,k::2],J[:,k::2],Lc[:,k::2],1.))
    a=Lr if wrap else (Lr[:,:-1]+Lr[:,1:])/2; D=np.sqrt(a**2+((Lc[:-1]+Lc[1:])/2)**2)
    for k in (0,1): C.append((K[k:-1:2],J[k+1::2],D[k::2],shear)); C.append((J[k:-1:2],K[k+1::2],D[k::2],shear))
    for k in range(4): C.append((I[k:-2:4],I[k+2::4],Lr[k:-1:4]+Lr[k+1::4],bend))
    J2=np.roll(I,-2,1) if wrap else I[:,2:]; I2=I if wrap else I[:,:-2]; L2=Lc+np.roll(Lc,-1,1) if wrap else Lc[:,:-1]+Lc[:,1:]
    for k in range(4): C.append((I2[:,k::4],J2[:,k::4],L2[:,k::4],bend))
    C=[(i.ravel(),j.ravel(),l.ravel(),k) for i,j,l,k in C]; w=(~pin).ravel().astype(float)[:,None]; X=P0.reshape(-1,3)+np.random.default_rng(seed).normal(0,.0006,(nr*nc,3))*w; V=np.zeros_like(X); dt=1/60
    M=[]
    for i,j,l,k in C: s=w[i]+w[j]; q=s[:,0]>0; M.append((i[q],j[q],l[q][:,None],(k*w[i]/np.maximum(s,1e-9))[q],(k*w[j]/np.maximum(s,1e-9))[q]))
    for _ in range(steps):
        V[:,1]-=g*dt; V*=.965; Q=X+V*dt*w
        for _ in range(it):
            for i,j,l,wi,wj in M:
                d=Q[j]-Q[i]; n=np.sqrt((d*d).sum(1,keepdims=True))+1e-9; d*=(n-l)/n; Q[i]+=d*wi; Q[j]-=d*wj
        Q=np.where(w>0,collide(Q),Q); V=(Q-X)/dt; m=np.linalg.norm(V,axis=1,keepdims=True); V*=np.minimum(1,1.5/np.maximum(m,1e-6)); X=Q
    return X.reshape(nr,nc,3)
def gnormals(P,wrap,mid=None):
    a=np.roll(P,-1,1)-np.roll(P,1,1) if wrap else np.gradient(P,axis=1); N=unit(np.cross(np.gradient(P,axis=0),a)); c=P.mean(1,keepdims=True) if mid is None else mid; return N*np.sign((N*(P-c)).sum())
def buckle(P,wrap,lam,amp,seed,zig=1.6):
    """starting folds: rings that run slanting and break up, wave length lam"""
    nr,nc=P.shape[:2]; A=np.linspace(0,TAU,nc,endpoint=not wrap)[None]; t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P.mean(1),axis=0),axis=1))][:,None]; q=np.stack([np.sin(A)*1.6+0*t,t*14+0*A,np.cos(A)*1.6+0*t],-1)+seed*3.7
    f=np.cos(TAU*t/lam+zig*np.sin(2*A+seed+5*t)+1.1*np.sin(A+seed*2)+2.6*noise3(q,seed)); return P+unit(P-P.mean(1,keepdims=True))*(amp[:,None]*np.sign(f)*np.abs(f)**.8*(.65+.7*noise3(q*1.3,seed+1)))[...,None]
def crease(q,k=0): w=q+.55*np.stack([noise3(q*.7,1),noise3(q*.7+5,2),noise3(q*.7+9,3)],-1); a=1-np.abs(noise3(w,k))*2.6; b=1-np.abs(noise3(w*1.9+3,k+1))*2.6; return np.clip(a,-1,1)*.7+np.clip(b,-1,1)*.3
def creased(P,wrap,amp,freq,seed):
    nr,nc=P.shape[:2]; A=np.linspace(0,TAU,nc,endpoint=not wrap)[None]+np.zeros((nr,1)); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P.mean(1),axis=0),axis=1))][:,None]; t2=t+.045*np.sin(A+seed)+.02*np.sin(2*A+2*seed)
    return P+gnormals(P,wrap)*(amp*crease(np.stack([np.sin(A)*1.15,t2*freq,np.cos(A)*1.15],-1)+seed*2.3,seed))[...,None]
def respace(S,n,power=None):
    """S (dense rows, columns, 3) -> n rows, equally long steps in every column"""
    d=np.linalg.norm(np.diff(S,axis=0),axis=-1); L=np.r_[np.zeros((1,S.shape[1])),np.cumsum(d,0)]; u=np.linspace(0,1,n) if power is None else power; o=np.empty((len(u),S.shape[1],3))
    for c in range(S.shape[1]):
        for k in range(3): o[:,c,k]=np.interp(u*L[-1,c],L[:,c],S[:,c,k])
    return o
def shell(tr,ytop,ybot,ang,off,n,wrap,sig=2.0):
    """a sheet round the trunk, off metres from the skin measured square to it. ytop, ybot: per column; ang(y): angles; off(y)"""
    u=np.linspace(0,1,420)[:,None]; y=ytop[None]*(1-u)+ybot[None]*u; a=ang(y); S=gaussian_filter1d(tr.pos(y,a),6,axis=0,mode="nearest"); mid=np.stack([tr.mid(y)[...,0],y,tr.mid(y)[...,1]],-1); N=gnormals(S,wrap,mid); N=unit(gaussian_filter(N,(8,1,0),mode=("nearest","wrap" if wrap else "nearest","nearest"))); S=S+N*off(y)[...,None]
    P=respace(S,n); return gaussian_filter1d(P,sig,axis=0,mode="nearest")
# ------------------------------------------------------------------ pieces
def grid_tris(nr,nc): i=np.arange(nr*nc).reshape(nr,nc); a,b,c,d=i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]; return np.stack([a,b,c,a,c,d],-1).reshape(-1,3)
def vnormals(V,T,weld=None):
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; f=np.cross(b-a,c-a); N=np.zeros_like(V); Q=T if weld is None else weld[T]
    for k in range(3):
        for d in range(3): N[:,d]+=np.bincount(Q[:,k],f[:,d],len(V))
    return unit(N if weld is None else N[weld])
def piece(P,ru,rv,out,wrap=False,col=(1,1,1),uv=None):
    """grid -> [points, triangles, normals, uv, colour, grid shape]; out: directions the outer side looks to. ru, rv: tiles across, down"""
    if wrap: P=np.concatenate([P,P[:,:1]],1); out=np.concatenate([out,out[:,:1]],1) if out.ndim==3 and out.shape[1]==P.shape[1]-1 else out
    nr,nc=P.shape[:2]; V=P.reshape(-1,3); T=grid_tris(nr,nc); w=np.arange(nr*nc).reshape(nr,nc).copy(); 
    if wrap: w[:,-1]=w[:,0]
    N=vnormals(V,T,w.reshape(-1))
    if (N*np.broadcast_to(out,P.shape).reshape(-1,3)).sum()<0: T=T[:,::-1]; N=-N
    z=np.linalg.norm(N,axis=1)<.5; N[z]=unit(np.broadcast_to(out,P.shape).reshape(-1,3)[z]+1e-9)
    if uv is None: u,v=np.meshgrid(np.linspace(0,ru,nc),np.linspace(0,rv,nr) if np.isscalar(rv) else rv); uv=np.stack([u,v],-1)
    return [V,T,N,uv.reshape(-1,2),np.tile(np.array(col,float),(len(V),1))]
def join(*L):
    o=[[],[],[],[],[]]; n=0
    for v,t,nn,u,c in L: [o[i].append(x) for i,x in enumerate((v,t+n,nn,u,c))]; n+=len(v)
    return [np.concatenate(k) for k in o]
def wrapcol(P): return np.concatenate([P,P[:,:1]],1)
def radial(P): return P-P.mean(1,keepdims=True)
def button(c,n,r=.0115):
    n=unit(n); t=unit(np.cross(n,[0,1.,0])); b=np.cross(n,t); a=np.linspace(0,TAU,17); Q=np.stack([c+r*k*(np.cos(a)[:,None]*t+np.sin(a)[:,None]*b)+n*h for k,h in [(.001,.0030),(.55,.0030),(.72,.0044),(.95,.0040),(1.,.002),(1.,-.002)]]); return piece(Q,1,1,np.broadcast_to(n,Q.shape))
# simulated jobs (own processes)
def job_sleeve(a):
    lb,t0,t1,ease,folds,seed,nr,nc=a; ph=np.linspace(0,TAU,nc,endpoint=False); u=np.linspace(0,1,nr); t=t0+(t1-t0)*u; T,A=np.meshgrid(t,ph,indexing="ij"); el=lb.at_pts[2]; f=(t-t0)/(t1-t0); fe=(el-t0)/(t1-t0); off=np.interp(f,[0,.05,.14,.4,.8,1],[-.012,.002,ease*.85,ease*1.05,ease,ease*.55])
    P=lb.pos(T,A,off[:,None]); Lr,Lc=lens(P,True); k=1+folds*(.08*sm(.18,.32,f)+.15*np.exp(-((f-fe)/.13)**2)+.08*sm(.6,.75,f)*sm(.98,.88,f)); Lr=Lr*k[:-1,None]; Lc=Lc*(1+.05*sm(.2,.5,f))[:,None]
    P=buckle(P,True,.050,.0070*folds*sm(.17,.36,f)*sm(1.,.93,f),seed); pin=np.zeros(P.shape[:2],bool); pin[f<.17]=True; pin[-3:]=True
    P=solve(P,Lr,Lc,True,pin,lambda Q:lb.keep(Q,lambda t:0*t+.009,lambda t:np.interp((t-t0)/(t1-t0),[0,.2,fe,.85,1],[ease,ease*1.35,ease*1.7,ease*1.35,ease*.8])),seed=seed,g=.35)
    return creased(P,True,folds*(.0052*np.exp(-((f-fe)/.13)**2)+.0036*sm(.62,.74,f)*sm(.96,.90,f)+.0022*sm(.14,.28,f))[:,None],21,seed)
def job_leg(a):
    lb,t0,t1,ease,folds,seed,nr,nc,sx,boot,over=a; tb=boot if boot else 9.; lo=lambda q:.006+(.018*sm(over-.09,over-.04,q) if over else 0*q); ph=np.linspace(0,TAU,nc,endpoint=False); t=np.linspace(t0,t1,nr); T,A=np.meshgrid(t,ph,indexing="ij"); f=(t-t0)/(t1-t0); kn=(lb.at_pts[2]-t0)/(t1-t0); hold=lambda q:np.minimum(np.interp((q-t0)/(t1-t0),[0,.2,kn,.9,1.],[ease,ease*1.7,ease*1.8,ease*1.7,ease*1.3]),np.interp(q,[tb-.045,tb-.004],[1.,.0095])); hold_=hold; hold=(lambda q:np.maximum(hold_(q),lo(q)+.006)) if over else hold_; off=np.maximum(hold(t)*.8,lo(t)+.001)
    P=lb.pos(T,A,off[:,None]); mid=lambda x:np.where(x*sx<.003,.003*sx,x); P[...,0]=mid(P[...,0]); Lr,Lc=lens(P,True); Lr=Lr*(1+folds*(.05*sm(.2,.4,f)+.12*sm(.5,.75,f)))[:-1,None]; Lc=Lc*(1+.05*sm(.2,.6,f))[:,None]; P=buckle(P,True,.065,.008*folds*sm(.25,.6,f)*sm(1.,.94,f),seed); pin=np.zeros(P.shape[:2],bool); pin[f<.16]=True; pin[-3:]=True
    def col(Q): Q=lb.keep(Q,lo,hold); Q[:,0]=mid(Q[:,0]); return Q
    P=solve(P,Lr,Lc,True,pin,col,seed=seed,g=.8,bend=.16); P=creased(P,True,folds*((.0026*sm(.1,.2,f)+.005*sm(.5,.68,f))*sm(.95,.88,f))[:,None],15,seed); P[...,0]=mid(P[...,0]); return P
def job_coat(a):
    tr,P,pin,off,folds,hem,yh,seed=a; nr,nc=P.shape[:2]; Y=P[...,1]; top=Y.max(); w=sm(top-.10,yh+.10,Y); c=tr.mid(Y); ph=np.arctan2(P[...,0]-c[...,0],P[...,2]-c[...,1]); N=gnormals(P,False)
    vf=np.cos(ph*8.5+2.2*noise3(np.stack([ph*1.2,Y*5,0*Y],-1),1))*.012*sm(yh+.18,hem,Y)+.009*w*noise3(np.stack([np.sin(ph)*2.4+Y*3,Y*11-np.abs(np.sin(ph))*2.5,np.cos(ph)*2.4],-1)*1.1,2)
    Lr,Lc=lens(P,False); y=Y.mean(1); q=np.interp(y,[hem,yh,yh+.25,top-.06],[1.10,1.07,1.03,1.])[:,None]; Lc=Lc*(1+(q-1)*folds); P=P+N*(vf*folds*(~pin))[...,None]
    P=solve(P,Lr,Lc,False,pin,lambda Q:tr.push(Q,np.interp(Q[:,1],*off)),steps=110,it=16,seed=seed,g=.8,bend=.14); _c=np.linspace(-1,1,nc)[None]; e=sm(1,.93,np.abs(_c)); Y=P[...,1]; x=np.abs(P[...,0]-tr.mid(Y)[...,0])
    return creased(P,False,folds*e*(.0040*np.exp(-((Y-yh-.10)/.09)**2)+.0045*np.exp(-((Y-yh-.28)/.09)**2)*sm(.08,.15,x)+.0020*sm(top-.05,top-.16,Y)),9,seed)
def run(j): return j[0](j[1])
# ------------------------------------------------------------------ the tailor
def merge(d,u): return {**{k:v for k,v in d.items()},**{k:(merge(d.get(k,{}),v) if isinstance(v,dict) else v) for k,v in u.items()}}
def dress(model,body,spec,log=print,shoes=None):
    """returns parts: list of dict(name, material, V,T,N,UV,C,J,W) and the mask of body points that stay visible"""
    t0=time.time(); B=body; P=B.P; S=B.S; G={k:merge(DEFAULT[k],v) for k,v in spec.items() if k in DEFAULT and v is not False}; ground=min(0,B.V[:,1].min()); yh=(P["thigh_l"][1]+P["thigh_r"][1])/2; yn=P["neck"][1]; H=yh-ground; coat,jum,tro,boo,cap=[G.get(k) for k in("coat","jumper","trousers","boots","cap")]
    trunk=(B.arms<.5)&(B.sg["head"]<.4); nk,hd=P["neck"],P["head"]; ax=unit(hd-nk); ln=np.linalg.norm(hd-nk); yt=yn+max(.03,.8*(hd[1]-yn)); tr=Trunk(S[trunk],ground+.30*H,yt); sk=Trunk(S[trunk],ground+.30*H,yt,skirt_from=yh+.03,smooth=(2.2,2.))
    m=(B.arms<.2)&(B.sg["neck"]+B.sg["head"]>.25)&((S-nk)@ax<ln+.03); nb=Limb(S[m],[nk-ax*.05,nk,hd,hd+ax*.02],limit=.095,round_=.01,smooth=(4.,2.5)); md=np.median(nb.R[int(nb.nt*.35):int(nb.nt*.7)],0); nb.R=gaussian_filter(np.minimum(nb.R,md[None]*1.12+.002),(3,1.5),mode=("nearest","wrap"))
    def neckline(field,a,gap):
        y=np.linspace(yt-.001,yn-.16,240); yy=y[:,None]+0*a[None]; Q=field.pos(yy,a[None]+0*yy)-nk; d=np.linalg.norm(Q-(Q@ax)[...,None]*ax,axis=-1)-md.mean(); v=y[np.argmax(d>gap,0)]; F=np.stack([1+0*a,np.cos(a),np.cos(2*a)],1); w=np.ones(len(a))      # a smooth line: level, slope, saddle
        for _ in range(6): q=np.linalg.lstsq(F*w[:,None],v*w,rcond=None)[0]; w=1/np.sqrt(1+((v-F@q)/.008)**2)
        return F@q
    ph=lambda n:np.linspace(0,TAU,n,endpoint=False); nape=lambda a:(1-np.cos(a))/2
    arm={}; leg={}
    for q,sx in(("_l",1),("_r",-1)):
        a,e,h=P["arm"+q],P["fore"+q],P["hand"+q]; cl=P.get("clav"+q,a-[sx*.12,0,0]); inn=unit(a-cl); arm[q]=Limb(S[(B.sg["arm"+q]+.8*B.sg["clav"+q]>.42)],[a-inn*.045,a,e,h+unit(h-e)*.03],limit=.13)
        th,kn,an=P["thigh"+q],P["shin"+q],P["foot"+q]; m=(S[:,0]*sx>-.002)&trunk&(S[:,1]<yh+.16)&(S[:,1]>ground+.03)&(B.sg["foot"+q]<.7); leg[q]=Limb(S[m],[np.array([th[0],yh+.13,tr.mid(np.array(yh+.10))[1]]),th*[1,1,1],kn,an],limit=.24)
    new={k:dict(G[k],_user=spec[k]) for k in("tee","jacket") if k in G}
    if tro and tro.get("style"): new["trousers"]=dict(tro,_user=spec["trousers"]); tro=None
    jobs=[];key=[]
    if coat:
        ch=ground+coat["hem"]*H; n1,n2=86,110; u=np.linspace(0,1,n2)*2-1; open_=lambda y:np.interp(y,[ch,yh,yh+.25,yn-.06,yn+.02],np.array([1.08,1.,1.,1.1,1.45])*coat["open"]); ang=lambda y:np.pi+u*(np.pi-open_(y)); a0=np.pi+u*(np.pi-open_(yn)); fit=coat["fit"]+(jum["fit"] if jum else 0)
        under=lambda y:np.interp(y,[yh-.02,yh+.12,yh+.20],[tro["fit"]*1.9 if tro else 0,max(tro["fit"]*1.9 if tro else 0,jum["fit"]*1.6+.006 if jum else 0),jum["fit"] if jum else 0]); off=lambda y:coat["fit"]*np.interp(y,[yn-.08,yn+.02],[1.,.75])+under(y)+np.interp(y,[ch,yh,yh+.25],[coat["flare"],.008,.004]); Pc=shell(sk,neckline(sk,a0,.030),np.full(n2,ch),ang,off,n1,False); pin=Pc[...,1]>P["arm_l"][1]-.035; pin[:,[0,-1]]=True; yo=np.linspace(ch-.1,yn+.1,60); jobs.append((job_coat,(sk,Pc,pin,(yo,under(yo)+coat["fit"]*.75),coat["folds"],ch,yh,2))); key.append("coat")
    sl=coat or jum; sleeves={}
    if sl:
        for q,sd in(("_l",1),("_r",2)):
            lb=arm[q]; end=lerp(lb.at_pts[2],lb.at_pts[3]-.03,coat["sleeve"] if coat else .97); jobs.append((job_sleeve,(lb,.004,end,(coat["fit"]+.004+(jum["fit"]*.6 if jum else 0)) if coat else jum["fit"]+.006,sl.get("folds",.7),sd,78,44))); key.append("sleeve"+q); sleeves[q]=end
    if tro:
        for q,sx,sd in(("_l",1,3),("_r",-1,1)):
            lb=leg[q]; tuck=boo and tro["tucked"]; ends=lb.L-(max(0,boo["height"]*H-.10-(P["foot"+q][1]-ground)) if tuck else .0); jobs.append((job_leg,(lb,.012,ends,tro["fit"],tro["folds"],sd,72,44,sx,float(lb.t[np.argmin(np.abs(lb.c[:,1]-(ground+boo["height"]*H)))]) if tuck else 0,float(lb.t[np.argmin(np.abs(lb.c[:,1]-(ground+boo["height"]*H)))]) if boo and not tuck else 0))); key.append("leg"+q)
    if jobs:
        with ProcessPoolExecutor(min(5,max(1,len(jobs)))) as ex: sim=dict(zip(key,ex.map(run,jobs)))
    log("cut and draped",round(time.time()-t0,1)); mats={}; parts=[]
    def cloth(kind,color):
        k=(kind,tuple(color))
        if k not in mats: mats[k]=model.material(kind+str(len(mats)),getattr(FB,kind)(color),rough=.93)
        return mats[k]
    # weights: from the skin below, only from the right part of the body, then smoothed over the cloth
    big=np.zeros((len(B.V),B.nb),np.float32); np.add.at(big,(np.arange(len(B.V))[:,None],B.J),B.W); armv=B.g["arm_l"]+B.g["arm_r"]
    def skin(P,mask,sig,wrap):
        i=np.where(mask)[0]; d,k=cKDTree(B.V[i]).query(P.reshape(-1,3),k=8,workers=8); w=1/(d+.004)**2; w/=w.sum(1,keepdims=True); W=(big[i][k]*w[...,None]).sum(1).reshape(*P.shape[:2],-1)
        for _ in range(2): W=gaussian_filter(W,(sig,sig,0),mode=("nearest","wrap" if wrap else "nearest","nearest"))
        return W
    def put(name,mat,p,ref=None,W=None,**k):
        """ref: (points, weights) the piece hangs on"""
        if W is None: d,i=cKDTree(ref[0].reshape(-1,3)).query(p[0],k=3); w=1/(d+1e-4); w/=w.sum(1,keepdims=True); W=(ref[1].reshape(-1,B.nb)[i]*w[...,None]).sum(1)
        W=W.reshape(-1,B.nb); j=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,j,1); parts.append(dict(name=name,mat=mat,V=p[0],T=p[1],N=p[2],UV=p[3],C=p[4],J=j,W=w/np.maximum(w.sum(1,keepdims=True),1e-9),**k))
    wcat=lambda W:np.concatenate([W,W[:,:1]],1)
    tm=(armv<.5)&(B.g["head"]<.5); refs={}
    if coat:
        P0=sim["coat"]; nr,nc=P0.shape[:2]; N=gnormals(P0,False); W0=skin(P0,tm&(B.g["foot_l"]+B.g["foot_r"]<.3),3.2,False); lw=sm(yh+.03,yh-.12,P0[...,1])[...,None]; W0=W0*(1-lw)+lw*gaussian_filter(W0,(3,14,0),mode="nearest"); refs["coat"]=(P0,W0); cm=cloth(coat["cloth"],coat["color"]); tu,tv=FB.TILE[coat["cloth"]]; girth=np.linalg.norm(np.diff(P0[nr//2],axis=0),axis=1).sum(); down=np.linalg.norm(np.diff(P0[:,nc//2],axis=0),axis=1).sum(); RU,RV=girth/tu,down/tv; at=lambda r,c,o:P0[r,c]+N[r,c]*o; L=[piece(P0,RU,RV,N)]
        smp=lambda A,r,c:np.stack([map_coordinates(A[...,k],[r,c],order=1,mode="nearest") for k in range(3)],-1); y=P0[:,:,1].mean(1); row=lambda h:float(np.interp(-h,-y,np.arange(nr)))
        for e in (0,1):                                        # front edges, turned in
            ix=lambda k:k if e==0 else nc-1-k; R=np.arange(nr); o=unit(at(R,ix(0),0)-at(R,ix(1),0)); rows=[at(R,ix(4),.0002),at(R,ix(3),.0032),at(R,ix(2),.0036),at(R,ix(0),.0036)+o*.001,at(R,ix(0),.001)+o*.0035,at(R,ix(0),-.0025)+o*.001,at(R,ix(2),-.003),at(R,ix(3),-.0005)]; Q=np.stack(rows,1); uv=np.stack([np.tile(np.array([.30,.24,.18,.09,.06,.03,-.05,-.1]),(nr,1)),np.linspace(0,RV,nr)[:,None].repeat(8,1)],-1); out=N[R,ix(2)][:,None]*np.array([1,1,1,1,0,-1,-1,-1])[None,:,None]; L.append(piece(Q,1,1,out,uv=uv,col=(.96,.94,.91)))
        C=np.arange(nc); dn=unit(P0[-1]-P0[-2]); Q=np.stack([at(nr-4,C,.0002),at(nr-3,C,.003),at(nr-1,C,.0035),at(nr-1,C,.0005)+dn*.003,at(nr-1,C,-.003),at(nr-3,C,-.003)]); L.append(piece(Q,RU,np.linspace(RV-.1,RV+.1,6),N[-1][None]*np.array([1,1,1,0,-1,-1])[:,None,None],col=(.93,.90,.86)))
        bt=[]; ro=np.interp(np.arange(nc),[0,nc-1],[0,nc-1])
        if coat["pockets"]:
            w_=.145/(girth/nc)
            for s in (0,1):
                c0=5+.022/(girth/nc); c0,c1=(c0,c0+w_) if s==0 else (nc-1-c0-w_,nc-1-c0); r0,r1=row(yh+.02),row(yh-.165)
                for a,b,h,k0,k1 in((r0,r1,.006,c0,c1),(r0-1.6,r0+(r1-r0)*.33,.011,c0-.7,c1+.7)):
                    gu=np.r_[0,0,np.linspace(0,1,13),1,1]; gv=np.r_[0,0,np.linspace(0,1,11),1,1]; ofs=np.minimum(np.r_[-1.,.75,np.ones(13),.75,-1.][None],np.r_[-1.,.75,np.ones(11),.75,-1.][:,None])*h; cc,rr=np.meshgrid(k0+gu*(k1-k0),a+gv*(b-a)); nn=unit(gaussian_filter(smp(N,rr,cc),(2,2,0))); Q=smp(P0,rr,cc)+nn*(ofs+.0035*np.sin(np.pi*gu)[None]*np.sin(np.pi*gv)[:,None]*(h<.008))[...,None]; q=piece(Q,1,1,nn,uv=np.stack([cc/nc*RU+.37,rr/nr*RV+.21],-1),col=(.99,.97,.95)); q[4][(ofs<h*.9).reshape(-1)]*=.62; L.append(q)
                r=int(round(r0+(r1-r0)*.20)); c=int(round((c0+c1)/2)); bt.append(button(P0[r,c]+N[r,c]*.0125,N[r,c],.010))
        for h in np.linspace(yn-.115,yh-.13,coat["buttons"]): r=int(round(row(h))); bt.append(button(P0[r,2]+N[r,2]*.0045,N[r,2]))
        put("coat",cm,join(*L),refs["coat"],dirt=1); horn=model.material("buttons",color=(.10,.055,.03),rough=.35); bt and put("buttons",horn,join(*bt),refs["coat"],lit=1)
        E=P0[0]; n=E-E.mean(0); n[:,1]=0; n=unit(n); fr=np.abs(np.linspace(-1,1,nc))**6; k=coat["collar_height"]; prof=[(-.012,-.003),(.010,-.004),(.026,.000),(.036,.006),(.038,.014),(.031,.022),(.014,.030),(-.012,.037),(-.030,.042),(-.033,.040),(-.026,.036),(0,.027)]
        Q=np.stack([E+n*b+np.array([0,1.,0])*(np.where(a<0,a*(1+.9*fr[:,None]),a)*k) for a,b in prof]); Q[...,2]+=.010*fr*(np.arange(12)>5)[:,None]; Q+=.0014*noise3(Q*30,1)[...,None]; tu,tv=FB.TILE[coat["collar_cloth"]]; gl=np.linalg.norm(np.diff(E,axis=0),axis=1).sum(); wt=np.array([0,0,0,0,1,1,1,1,1,-1,-1,-1.])[:,None,None]
        put("collar",cloth(coat["collar_cloth"],coat["collar_color"]),piece(Q,round(gl/tu),.14/tv,n[None]*wt),refs["coat"])
    for q in sleeves:                                          # sleeves with a separate straight cuff
        P0=sim["sleeve"+q]; lb=arm[q]; W0=skin(P0,B.g["arm"+q]+B.g["clav"+q]*.9>.30,2.2,True); g=coat or jum; tu,tv=FB.TILE[g["cloth"]]; gi=np.linalg.norm(np.roll(P0[40],-1,0)-P0[40],axis=1).sum(); a=ph(P0.shape[1]); L=[piece(P0,max(1,round(gi/tu)),np.linalg.norm(np.diff(P0.mean(1),axis=0),axis=1).sum()/tv,radial(P0),True)]; W=[wcat(W0)]
        if coat:
            rr=np.linalg.norm(P0[-3:].mean(0)-P0[-3:].mean((0,1)),axis=1); rr=gaussian_filter1d(rr,4,mode="wrap"); e=sleeves[q]; t_,a_,r_=lb.coord(P0.reshape(-1,3)); lim=np.interp(a_%TAU,np.r_[a,TAU],np.r_[rr,rr[0]])+np.interp(t_,[e-.085,e-.056,e-.045],[.030,.0030,.0005]); c_=lb.ip(lb.c,t_); f_=np.where(t_>e-.085,np.minimum(1,lim/np.maximum(r_,1e-6)),1); L[0][0][:]=wrapcol((c_+(P0.reshape(-1,3)-c_)*f_[:,None]).reshape(P0.shape)).reshape(-1,3); L[0][2][:]=vnormals(L[0][0],L[0][1],np.arange(len(L[0][0])).reshape(P0.shape[0],-1)[:,np.r_[np.arange(P0.shape[1]),0]].reshape(-1)); prof=[(-.050,.0005),(-.049,.0045),(-.046,.0056),(-.006,.0056),(.001,.0046),(.003,.0015),(.001,-.002),(-.030,-.0035)]; Q=np.stack([lb.pos(np.full(len(a),e+t),a,0.,r=rr+o) for t,o in prof]); m=piece(Q,max(1,round(gi/tu)),.12/tv,radial(Q)*np.array([1,1,1,1,1,0,-1,-1.])[:,None,None],True); m[4][-2*(len(a)+1):]*=.35; L.append(m); W.append(wcat(np.repeat(W0[-4:-3],8,0)))
        put("sleeve"+q,cloth(g["cloth"],g["color"]),join(*L),W=np.concatenate([w.reshape(-1,B.nb) for w in W]),dirt=1 if coat else 0)
        if jum:                                                # ribbed cuff of the jumper
            t=[-.075,-.03,.010,.022,.0245,.022,.010] if coat else [-.055,-.053,-.02,.012,.016,.013,0]; o=[.004,.0045,.0045,.0045,.002,.0005,.0005] if coat else [.004,.012,.0085,.0075,.004,.0015,.0015]; T_=lb.at_pts[3]-.018; b=ph(40); Q=np.stack([lb.pos(np.full(40,T_+x),b,z) for x,z in zip(t,o)]); Q=gaussian_filter(Q,(0,1.5,0),mode="wrap"); W1=skin(Q,B.g["arm"+q]>.5,1.5,True); put("cuff"+q,cloth("rib",jum["color"]),piece(Q,3,1.1,radial(Q),True),W=wcat(W1))
    if jum:
        jh=ground+jum["hem"]*H; n2=72; b=ph(n2); f=jum["fit"]; lo=max(f,tro["fit"]*1.35+.004 if tro else 0); off=lambda y:np.interp(y,[jh,jh+.012,jh+.05,jh+.07,yh+.12,yh+.20,yn+.05],[lo*.8,lo,lo,lo+.006,lo+.003,f*1.2,f]); Q=shell(tr,neckline(tr,b,.006),np.full(n2,jh),lambda y:b[None]+0*y,off,50,True); y=Q[...,1]; q=np.stack([np.sin(b)*2.2+0*y,y*5.5,np.cos(b)*2.2+0*y],-1); Q=Q+gnormals(Q,True)*((.005*fbm(q*1.3,3,1)+.004*np.sin(y*62+3*noise3(q,2))*sm(jh+.26,jh+.09,y)*noise3(q*1.1,3))*sm(jh+.03,jh+.09,y))[...,None]
        _,an_,_=nb.coord(Q[0]); Q=np.concatenate([nb.pos(np.full(n2,nb.at_pts[1]+.016),an_,.003)[None],Q[:1]*.45+.55*nb.pos(np.full(n2,nb.at_pts[1]-.002),an_,.005)[None],Q]); y=Q[...,1]      # closed up to the neck
        if coat: c=tr.mid(y); a=np.arctan2(Q[...,0]-c[...,0],Q[...,2]-c[...,1]); lim=sk.at(y,a)+under(y)+.001; r=np.hypot(Q[...,0]-c[...,0],Q[...,2]-c[...,1]); s=np.where(y<yn-.09,np.minimum(1,lim/r),1); Q[...,0]=c[...,0]+(Q[...,0]-c[...,0])*s; Q[...,2]=c[...,1]+(Q[...,2]-c[...,1])*s
        if tro:
            z=np.concatenate([sim["leg_l"].reshape(-1,3),sim["leg_r"].reshape(-1,3)]); z=z[z[:,1]>jh-.03]; zc=tr.mid(z[:,1]); za=np.arctan2(z[:,0]-zc[:,0],z[:,2]-zc[:,1]); zr=np.hypot(z[:,0]-zc[:,0],z[:,2]-zc[:,1]); c=tr.mid(y); a=np.arctan2(Q[...,0]-c[...,0],Q[...,2]-c[...,1]); r=np.hypot(Q[...,0]-c[...,0],Q[...,2]-c[...,1]); zt=cKDTree(np.concatenate([np.c_[(za+o)*.15,z[:,1]] for o in(-TAU,0,TAU)])); d_,i_=zt.query(np.stack([a*.15,y],-1).reshape(-1,2),k=14); need=np.where(d_<.03,np.tile(zr,3)[i_],0).max(1).reshape(y.shape)+.005; need=gaussian_filter(need,(1.5,1.5),mode=("nearest","wrap")); s=np.maximum(1,need/r); s=np.where(need>.03,s,1); Q[...,0]=c[...,0]+(Q[...,0]-c[...,0])*s; Q[...,2]=c[...,1]+(Q[...,2]-c[...,1])*s
        W1=skin(Q,tm,2.,True); refs["jumper"]=(Q,W1); tu,tv=FB.TILE[jum["cloth"]]; gi=np.linalg.norm(np.roll(Q[25],-1,0)-Q[25],axis=1).sum(); v=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=-1).mean(1))]; k=int(np.argmin(abs(y.mean(1)-(jh+.055)))); put("jumper",cloth(jum["cloth"],jum["color"]),piece(Q[:k+1],max(1,round(gi/tu)),v[:k+1]/tv,radial(Q[:k+1]),True),W=wcat(W1[:k+1])); E=np.concatenate([Q[k:],Q[-1:]*1-unit(radial(Q[-1:]))*.004+[0,.012,0]]); put("welt",cloth("rib",jum["color"]),piece(E,max(1,round(gi/.08)),.7,radial(E),True),W=wcat(np.concatenate([W1[k:],W1[-1:]])))
        lb=nb; b=ph(72); n0=lb.at_pts[1]; hi=lb.at_pts[1]+ln*jum["collar_height"]; front=np.cos(b)     # neck
        if jum["collar"]=="roll": prof=[(-.030,.010),(.10,.004),(.45,.0035),(.80,.0035),(.95,.005),(1.0,.009),(.985,.0135),(.90,.0165),(.60,.0190),(.25,.0215),(-.05,.0225),(-.14,.019),(-.05,.012)]
        else: hi=n0+.022; prof=[(-.4,.004),(.5,.003),(1.,.0035),(1.12,.006),(1.,.0085),(.4,.0095),(-.3,.009),(-.5,.004)]
        tl=.005; Q=np.stack([lb.pos(n0+(hi-n0)*np.maximum(a,-.6)-tl*front*(.35+.65*np.clip(a,0,1)),b,o) for a,o in prof]); Q+=(.0022*noise3(Q*28,2)[...,None])*unit(radial(Q)); W1=skin(Q,(B.g["neck"]+B.g["head"]*(B.V[:,1]<hd[1]+.02)>.3)|(tm&(B.V[:,1]>yn-.03)),1.2,True); inner=np.array([-1]*4+[0,0]+[1]*(len(prof)-6) if jum["collar"]=="roll" else [-1,-1,-1,0,1,1,1,1])[:,None,None]; put("neck",cloth("rib",jum["color"]),piece(Q,5,1.5,radial(Q)*inner,True),W=wcat(W1)); neck_top=(lb,hi)
    if tro:
        for q in("_l","_r"):
            Q=sim["leg"+q]; W1=skin(Q,(B.g["leg"+q]>.35)|(tm&(B.V[:,0]*(1 if q=="_l" else -1)>-.005)&(B.V[:,1]>yh-.05)),2.2,True); tu,tv=FB.TILE[tro["cloth"]]; gi=np.linalg.norm(np.roll(Q[35],-1,0)-Q[35],axis=1).sum(); refs["leg"+q]=(Q,W1); E=Q
            if not(boo and tro["tucked"]): r=unit(radial(Q[-1:])); E=np.concatenate([Q,Q[-1:]-r*.002-[0,.002,0],Q[-1:]-r*.004+[0,.02,0]]); W1=np.concatenate([W1,W1[-1:],W1[-1:]])
            put("trousers"+q,cloth(tro["cloth"],tro["color"]),piece(E,max(1,round(gi/tu)),leg[q].L/tv,radial(E),True),W=wcat(W1))
    if boo: 
        rub=model.material("boots",color=np.array(boo["color"])**2.2,rough=boo["rough"])
        for q,sx in(("_l",1),("_r",-1)): m,W=boot(B,q,sx,ground,ground+boo["height"]*H,leg[q],tro and tro["tucked"]); put("boot"+q,rub,m,W=W)
    if cap: m,W,brim=hat(B,cap); put("cap",cloth(cap["cloth"],cap["color"]),m,W=W)
    # what the clothes hide
    vis=np.ones(len(B.V),bool); y=B.V[:,1]
    if jum or coat: vis&=~((armv<.5)&(B.g["neck"]+B.g["head"]<.6)&(y>yh)&((y<yn-.03) if jum and jum["collar"]!="roll" else True))
    if sleeves:
        for q in sleeves: t,_,_=arm[q].coord(B.V); vis&=~((B.g["arm"+q]>.5)&(t<sleeves[q]-(.03 if not jum else -.0))&(B.g["hand"]<.9))
    if jum and jum["collar"]=="roll": lb,hi=neck_top; t,a,_=lb.coord(B.V); vis&=~((B.g["neck"]+B.g["head"]>.3)&(t<hi-.024-.016*np.cos(a))&(y<P["head"][1]+.05)&(armv<.5))
    if tro: vis&=~((B.g["leg_l"]+B.g["leg_r"]>.4)&(y>P["foot_l"][1]+(-1 if boo else .05))); vis&=~((y<yh+.03)&(armv<.5)&(y>yh-.25))
    if boo: vis&=~(B.g["foot_l"]+B.g["foot_r"]>.3)
    if cap: vis&=~((B.g["head"]>.5)&(y>brim(B.V)+.030))
    if new: import garb; garb.dress_sewn(model,B,new,tr,arm,leg,ground,parts,vis,log,shoes)
    log("sewn",round(time.time()-t0,1)); return parts,vis
def boot(B,q,sx,ground,top,lb,tro):
    """rubber boot round the foot bone; the toe is wide and round"""
    an=B.P["foot"+q]; toe=B.P.get("toe"+q); d=(toe-an) if toe is not None else np.array([0,0,.13]); d=d*[1,0,1]; k=np.linalg.norm(d)/.117; d=unit(d); ft=B.S[B.sg["foot"+q]>.6]; back=None; kx=1.
    if len(ft)>2000 and np.ptp(ft@d)>1.5*np.linalg.norm(an-toe if toe is not None else d*.13): e=ft@d; lo_,hi_=np.percentile(e,[.3,99.7]); k=(hi_-lo_+.030)/.317; back=lo_-.013; wd=np.ptp(np.percentile(ft @ np.array([d[2],0,-d[0]]),[1,99])); kx=np.clip((wd+.016)/(.111*k),.88,1.15)
    k=np.clip(k,.6,1.5); a=np.linspace(0,TAU,36,endpoint=False); s0=(an[1]-ground)/.088; s0=np.clip(s0,.6,1.35)
    cr=np.median(lb.rad(np.interp(top-.02,lb.c[::-1,1],lb.t[::-1])*np.ones(40),np.linspace(0,TAU,40)))+(.022 if tro else .010); Y=lambda y:np.where(np.asarray(y)>.20,.20*s0+(np.asarray(y)-.20)/(.376-.20)*(top-ground-.20*s0),np.asarray(y)*s0); kr=cr/.0765
    spec=[(.20,-.019,0,.048,.053),(.33,-.012,0,.063,.069),(.372,-.012,0,.071,.077),(.376,-.012,0,.0765,.0825),(.368,-.012,0,.0785,.0845),(.352,-.012,0,.0785,.0845),(.346,-.012,0,.0745,.0805),(.30,-.014,0,.071,.077),(.25,-.016,0,.066,.072),(.20,-.019,0,.060,.067),(.165,-.022,4,.057,.066),(.135,-.022,12,.055,.068),(.112,-.018,24,.053,.074),(.094,-.008,38,.051,.080),(.082,.008,52,.049,.075),(.073,.028,64,.0485,.066),(.064,.050,74,.0495,.057),(.058,.073,82,.052,.051),(.053,.100,88,.0545,.046),(.0485,.128,91,.0550,.0400),(.0455,.150,92,.0535,.0365),(.043,.168,93,.0500,.0325),(.0405,.184,94,.0440,.0280),(.0385,.197,95,.0350,.0225),(.037,.206,95,.024,.0160),(.036,.211,95,.012,.008),(.036,.212,95,.001,.001)]; o=[]; bx=[]
    for y,z,g,w,h in spec:
        t=np.radians(g); e=(np.abs(np.sin(a))**2.3+np.abs(np.cos(a))**2.3)**(-1/2.3); hb=np.interp(g,[0,4,12,24,38,52,64,74,82],[h,.066,.074,.088,.106,.116,.10,.06,h]); hh=np.where(np.cos(a)<0,hb,h); ks=lerp(1,kr,float(sm(.12,.30,y))) if g==0 else 1.; q_=k if g else ks; o.append(np.stack([w*np.sin(a)*e*(ks if g==0 else k),float(Y(y))-hh*np.cos(a)*e*np.sin(t)*-1*s0*(1 if g else 0),z*k+hh*np.cos(a)*e*np.cos(t)*q_],-1))
    P=np.stack(o); n=np.arange(len(spec))[:,None]; wr=.0035*np.sin(P[...,1]*150+3*noise3(P*22,1))*np.exp(-((P[...,1]-.155)/.045)**2)+.0022*noise3(P*24,2); P+=unit(P-P.mean(1,keepdims=True))*(wr*(n>7)*(n<21))[...,None]; P[...,1]=np.maximum(P[...,1],.014)
    out=radial(P)*np.where(n<3,-1.,1.)[...,None]; out[-6:]=out[-6:]+np.array([0,0,.05]); m=piece(P,3,3,out,True); zz=np.linspace(0,TAU,52,endpoint=False); zc=(.0555+.1595*np.cos(zz)); hw=np.interp(zc,[-.104,-.098,-.085,-.06,-.02,.04,.10,.15,.18,.20,.21,.215],[.0,.017,.030,.0375,.036,.039,.0555,.0555,.049,.036,.022,.0])*1.05; xs=np.sign(np.sin(zz))*hw
    rg=lambda y,f:np.stack([xs*f*k,np.full(52,1.)*y,(.0555+(zc-.0555)*f)*k],-1); hl=np.where((zc>-.01)&(zc<.03),.010,np.where((zc>=.03)&(zc<.04),.004,0.)); So=np.stack([rg(.030,.92),rg(.030,1.),rg(.027,1.025),rg(.014,1.025),rg(.004+hl,1.02),rg(hl,.99),rg(hl,.5),rg(hl,.01)]); w8=np.array([0,1,1,1,1,0,0,0])[:,None,None]; so=piece(So,4,1,radial(So)*w8+np.array([0,1.,0])*np.array([1,.3,0,0,0,-1,-1,-1])[:,None,None]*.05,True,(.42,.40,.38)); M=join(m,so)
    ex=np.array([d[2],0,-d[0]]); R=np.stack([ex,[0,1,0],d],1); base=np.array([an[0],ground,an[2]])+d*(.032*k if back is None else back+.101*k-an@d); V=(M[0]*[kx,1,1])@R.T+base; ln=sm(.10,.35,(V[:,1]-ground)/1.); tgt=np.stack([np.interp(V[:,1],lb.c[::-1,1],lb.c[::-1,i]) for i in (0,2)],-1); foot=np.array([an[0],an[2]]); V[:,[0,2]]+=(tgt-base[[0,2]]+d[[0,2]]*.012*k)*ln[:,None]; M[0]=V
    n_=np.repeat(np.arange(len(spec)),37); i_=np.where((n_<18)&(V[:len(n_),1]>ground+.15))[0]; lo_=np.where(n_[i_]<3,.0135,.0170)*(1 if tro else .6); V[i_]=lb.keep(V[i_],lambda t:lo_,lambda t:lo_+.05); M[2]=vnormals(V,M[1],weld=np.unique(np.round(V/2e-5).astype(np.int64),axis=0,return_index=True,return_inverse=True)[1][np.unique(np.round(V/2e-5).astype(np.int64),axis=0,return_inverse=True)[1].reshape(-1)])
    f=np.clip(noise3(V*20,1)*.5+.5,0,1)*sm(.16,.02,V[:,1]-ground)*.8; M[4]=M[4]*(1-f[:,None])+f[:,None]*np.array([1.3,1.1,.85]); W=np.zeros((len(V),B.nb)); idx={r:[i for i,n in enumerate(B.names) if canon(n)==r+q] for r in("shin","foot","toe")}; y=V[:,1]-ground; fo=sm(.175*s0,.07*s0,y); tz=((V-an)@d)/k; to=sm(.075,.130,tz)*fo if idx["toe"] else 0*fo; W[:,idx["shin"][0]]=1-fo; W[:,idx["foot"][0]]=fo-to
    if idx["toe"]: W[:,idx["toe"][0]]=to
    return M,W
def hat(B,c):
    S=B.S[B.sg["head"]>.6]; top=S[:,1].max(); hc=np.array([0,0,0.])+[np.median(S[:,0]),0,0]; zf=np.percentile(S[:,2],99); up=S[S[:,1]>top-.10]; zc=(np.percentile(up[:,2],1)+np.percentile(up[:,2],99))/2; chin=S[(S[:,2]>zc+.02)][:,1].min(); Hh=top-chin; lo=chin+(c["back"]-.12)*Hh; tr=Trunk(S,lo,top-.001,ny=120,na=90,smooth=(1.5,1.6)); tr.c[:]=gaussian_filter1d(tr.c,3,axis=0); a=np.linspace(0,TAU,96,endpoint=False)
    br=PchipInterpolator([0,.45,np.pi/2,2.3,np.pi],chin+Hh*np.array([c["front"],c["front"]*.985+.015*c["side"],c["side"],(c["side"]+c["back"])/2-.01,c["back"]])); yb=br(np.minimum(a,TAU-a)); tr.R=np.minimum(tr.R,gaussian_filter(tr.R,(0,7),mode="wrap")+.007)
    u=np.linspace(0,1,300)[:,None]; q=1-(1-u)**2.2; y=yb[None]*(1-q)+(top-.0012)*q; D=tr.pos(y,a[None]+0*y); ap=np.array([tr.c[-1,0],top,tr.c[-1,1]]); D=np.concatenate([D,ap+(D[-1:]-ap)*np.linspace(.9,0,12)[:,None,None]]); D=gaussian_filter1d(D,3,axis=0,mode="nearest"); mid=np.array([ap[0],lo+.3*(top-lo),ap[2]]); N=gnormals(D,True,mid); N[-14:]=[0,1,0]; N=unit(gaussian_filter(N,(5,2,0),mode=("nearest","wrap","nearest")))
    d=np.linalg.norm(np.diff(D,axis=0),axis=-1); L=np.r_[np.zeros((1,96)),np.cumsum(d,0)]
    def at(s,off):
        """s metres up from the brim (or a share of the way to the crown if < 0), off metres from the head"""
        o=np.empty((96,3))
        for k in range(96):
            z=s if s>=0 else -s*L[-1,k]
            for e in range(3): o[k,e]=np.interp(z,L[:,k],D[:,k,e])+off*np.interp(z,L[:,k],N[:,k,e])
        return o
    t=c["turnup"]; rows=[(.030,.0012),(.012,.0012),(.0005,.0022),(-0.,.0055),(.003,.0095),(.012,.0112),(t*.5,.0118),(t-.008,.0112),(t-.001,.0095),(t,.0070),(t-.006,.0058)]; Lm=L[-1].mean(); f0=(t-.004)/Lm; cr=[(-(f0+(1-f0)*x),.0055+c["crown"]*float(sm(.05,.8,x))) for x in np.linspace(0,1,17)]
    P=np.stack([at(max(s,0) if i<11 else s,o) for i,(s,o) in enumerate(rows+cr)]); P[-1]=P[-1].mean(0); fold=.0009*np.sin(a*9+2*np.sin(a*2))*np.exp(-((np.arange(len(P))[:,None]-20)/2.4)**2)+.0022*fbm(P*30,3,2)*((np.arange(len(P))>10)&(np.arange(len(P))<len(P)-4))[:,None]; P=P+unit(P-mid)*fold[...,None]; P[-1]=P[-1].mean(0); out=P-mid; out[:3]*=-1; out[3]=[0,-1,0]
    v=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=-1).mean(1))]/FB.TILE[c["cloth"]][1]; gi=np.linalg.norm(np.roll(P[6],-1,0)-P[6],axis=1).sum(); m=piece(P,round(gi/.040)*.5 if False else max(1,round(gi/FB.TILE[c["cloth"]][0]*1.25)),v,out,True); W=np.zeros((len(m[0]),B.nb)); W[:,[i for i,n in enumerate(B.names) if canon(n)=="head"][0]]=1
    def brim(V): c_=tr.mid(np.full(len(V),yb.mean())); an=np.abs(np.arctan2(V[:,0]-c_[:,0],V[:,2]-c_[:,1])); return br(an)
    return m,W,brim
def shadows(parts,extra=()):
    """soft shade in the corners: every point against small discs spread over the whole figure"""
    P,N,A=[],[],[]
    for p in list(parts)+list(extra):
        a,b,c=[p["V"][p["T"][:,k]] for k in range(3)]; x=np.cross(b-a,c-a); ar=np.linalg.norm(x,axis=1)/2; n=max(150,int(ar.sum()/2.2e-4)); k=np.random.default_rng(1).choice(len(ar),n,p=ar/ar.sum()); P.append((a+b+c)[k]/3); N.append(unit(p["N"][p["T"][k]].mean(1))); A.append(np.full(n,ar.sum()/n))
    P,N,A=map(np.concatenate,(P,N,A)); tree=cKDTree(P)
    for p in parts:
        d,i=tree.query(p["V"]+p["N"]*.004,k=80,distance_upper_bound=.16,workers=8); ok=np.isfinite(d)&(d>.006); i=np.where(ok,i,0); D=P[i]-p["V"][:,None]; r=(D**2).sum(-1)+1e-9; u=D/np.sqrt(r)[...,None]; o=np.exp(-1.2*np.where(ok,A[i]*np.clip((u*p["N"][:,None]).sum(-1)-.05,0,1)*np.abs((u*N[i]).sum(-1))/(np.pi*r+A[i]),0).sum(1)); p["C"]=p["C"]*(o[:,None]**np.array([.92,1.,1.04]))
        if p.get("dirt"): v=p["V"]; n=fbm(v*9,3,2); y=v[:,1]; lo,hi=y.min(),y.max(); p["C"]=p["C"]*(1-(.18*sm(.85,.60,y)*np.clip(.5+n*1.6,0,1)+.07*np.clip(n*1.4,0,1)))[:,None]**np.array([.8,1.,1.25])
def tangents(V,N,UV,T):
    e1,e2=V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]; a,b=UV[T[:,1]]-UV[T[:,0]],UV[T[:,2]]-UV[T[:,0]]; r=a[:,0]*b[:,1]-b[:,0]*a[:,1]; r=np.where(np.abs(r)<1e-14,1e-14,r)[:,None]; ar=np.linalg.norm(np.cross(e1,e2),axis=1)[:,None]; s=unit((e1*b[:,1:]-e2*a[:,1:])/r)*ar; t=unit((e2*a[:,:1]-e1*b[:,:1])/r)*ar; S=np.zeros_like(V); Q=np.zeros_like(V)
    for k in range(3):
        for d in range(3): S[:,d]+=np.bincount(T[:,k],s[:,d],len(V)); Q[:,d]+=np.bincount(T[:,k],t[:,d],len(V))
    S=unit(S-N*(S*N).sum(1,keepdims=True)); return np.c_[S,-np.where((np.cross(N,S)*Q).sum(1)<0,-1.,1.)]
def comb(M,words,V,T):
    """hair made of ribbons: winding from the skin below, brows lit like the forehead. Engines turn the light round on the back of a two-sided face,
    so ribbons that show their back look black"""
    N=vnormals(V,T); c=cKDTree(V); done=[]
    for n in M.j["nodes"]:
        if "mesh" in n and any(w.lower() in n.get("name","").lower() for w in words):
            for p in M.j["meshes"][n["mesh"]]["primitives"]:
                a=p["attributes"]; v=M.acc(a["POSITION"]).astype(float); t=M.acc(p["indices"]).reshape(-1,3).astype(int); m=unit(N[c.query(v,k=6)[1]].mean(1)); o=M.acc(a["NORMAL"]).astype(float); o=o*np.where((o*m).sum(1)<0,-1,1)[:,None]; m=unit(o+[0,.15,.05]) if "brow" not in n["name"].lower() else unit(N[c.query(v+[0,.010,0],k=60)[1]].mean(1)+[0,.45,.15]); g=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); f=(g*m[t].mean(1)).sum(1)<0; t[f]=t[f][:,::-1]; a["NORMAL"]=M.new(m,"VEC3",target=34962); p["indices"]=M.new(t.reshape(-1),"SCALAR",5125,34963); done.append((n["name"],int(f.sum()),len(f)))
    return done
def add_parts(M,parts,name="Clothes",turn=1.):
    f=np.array([turn,1,turn]); prims=[]; by={}
    for p in parts: by.setdefault(p["mat"],[]).append(p)
    for m,L in by.items():
        n=np.cumsum([0]+[len(p["V"]) for p in L]); V,N,UV,C,J,W=[np.concatenate([p[k] for p in L]) for k in("V","N","UV","C","J","W")]; T=np.concatenate([p["T"]+o for p,o in zip(L,n)]); a,b,c=[V[T[:,k]] for k in range(3)]; T=T[np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-10]; A=dict(POSITION=M.new(V*f,"VEC3",target=34962,mm=True),NORMAL=M.new(N*f,"VEC3",target=34962),TEXCOORD_0=M.new(UV,"VEC2",target=34962),COLOR_0=M.new(np.clip(C,0,1),"VEC3",target=34962),JOINTS_0=M.new(J,"VEC4",5123,34962),WEIGHTS_0=M.new(W,"VEC4",target=34962))
        if "normalTexture" in M.j["materials"][m]: t=tangents(V,N,UV,T); t[:,:3]*=f; A["TANGENT"]=M.new(t,"VEC4",target=34962)
        prims.append(dict(attributes=A,indices=M.new(T.reshape(-1),"SCALAR",5125,34963),material=m))
    M.j["meshes"].append(dict(name=name,primitives=prims)); M.j["nodes"].append(dict(name=name,mesh=len(M.j["meshes"])-1,skin=0)); k=len(M.j["nodes"])-1; host=[i for i,n in enumerate(M.j["nodes"]) if any("mesh" in M.j["nodes"][c] for c in n.get("children",[]))]; (M.j["nodes"][host[0]]["children"] if host else M.j["scenes"][0]["nodes"]).append(k)
def skin_of(M,words):
    """points, triangles and weights of the body meshes; words: parts of their names (empty: the mesh reaching from feet to head)"""
    out=[]; box=[]
    for i,n in enumerate(M.j["nodes"]):
        if "mesh" in n and "skin" in n:
            m=M.j["meshes"][n["mesh"]]; V=np.concatenate([M.acc(p["attributes"]["POSITION"]) for p in m["primitives"]]); J=np.concatenate([M.acc(p["attributes"]["JOINTS_0"]) for p in m["primitives"]]); w=np.concatenate([M.acc(p["attributes"]["WEIGHTS_0"]) for p in m["primitives"]]); has=lambda k: any((w[J==q]>.5).any() for q in [x for x,b in enumerate(M.names) if (canon(b) or "").startswith(k)]); box.append((np.ptp(V[:,1])*min(1,len(V)/2000)*(1 if has("head") else .3)*(1 if has("hand") else .3),i))      # skin has a head and hands, clothes have not
    pick=[i for _,i in box if any(w.lower() in (M.j["nodes"][i].get("name","")+" "+M.j["meshes"][M.j["nodes"][i]["mesh"]].get("name","")).lower() for w in words)] or [max(box)[1]]; V=[];T=[];J=[];W=[];n=0
    for i in pick:
        for p in M.j["meshes"][M.j["nodes"][i]["mesh"]]["primitives"]: a=p["attributes"]; v=M.acc(a["POSITION"]).astype(float); t=M.acc(p["indices"]).reshape(-1,3).astype(int); out.append((p,n,len(v),t)); V.append(v); T.append(t+n); J.append(M.acc(a["JOINTS_0"]).astype(int)); W.append(M.acc(a["WEIGHTS_0"]).astype(float)); n+=len(v)
    return [np.concatenate(x) for x in(V,T,J,W)],out,[M.j["nodes"][i].get("name") for i in pick]
def shoes_of(M,who,f,log):
    """shoes that are already on (another tool made them): points and triangles, so that trousers fall over them or go into them"""
    low=[i for i,n in enumerate(M.names) if (canon(n) or "")[:4] in("foot","toe_","shin")]; V=[];T=[];n=0
    for q in M.j["nodes"]:
        if "mesh" in q and "skin" in q and q.get("name") not in who:
            for p in M.j["meshes"][q["mesh"]]["primitives"]:
                a=p["attributes"]; v=M.acc(a["POSITION"]).astype(float); w=(M.acc(a["WEIGHTS_0"])*np.isin(M.acc(a["JOINTS_0"]),low)).sum(1)
                if w.mean()>.95 and v[:,1].min()<.12 and len(v)>200: V.append(v*f); T.append(M.acc(p["indices"]).reshape(-1,3).astype(int)+n); n+=len(v)
    if V: log("shoes found, up to",round(float(np.concatenate(V)[:,1].max()),3),"m"); return np.concatenate(V),np.concatenate(T)
def frames_of(M,f,n=10):
    """bone matrices of n pictures of every movement in the file"""
    F=np.diag([*f,1.]); o=[]
    for a in M.j.get("animations",[]): g=moving(M,a["name"]); o+=[F@g[k]@F for k in np.unique(np.linspace(0,len(g)-1,n).astype(int))]
    return o
def hanging(M,B,f,log):
    """matrices of the bones in the pose people stand in: the first picture of a resting movement in the file, else the arms turned down"""
    names=[a["name"] for a in M.j.get("animations",[])]; k=next((n for w in("idle","stand","rest") for n in names if w in n.lower()),None); F=np.diag([*f,1.])
    if k: log("the cloth is made for the pose of the movement",k); return F@moving(M,k)[0]@F
    c=[canon(n) for n in M.names]; G=np.tile(np.eye(4),(len(c),1,1)); from scipy.spatial.transform import Rotation as Ro
    for q,sx in(("_l",1),("_r",-1)):
        i=c.index("arm"+q); p=B.P["arm"+q]; v=B.P["fore"+q]-p; now=np.degrees(np.arctan2(v[0]*sx,-v[1])); T=np.eye(4); T[:3,:3]=Ro.from_euler("z",-sx*max(0,now-13),degrees=True).as_matrix(); T[:3,3]=p-T[:3,:3]@p
        for j in range(len(c)):
            u=j
            while u>=0 and u!=i: u=M.parent[u]
            if u==i: G[j]=T
    return G
def tailor(src,spec,dst,body_npz=None,save=True,log=print):
    M=Model(src); n=0
    for m in M.j["materials"]:                                  # see-through skin and hair tear faces apart in engines: cut out instead
        if m.get("alphaMode")=="BLEND" and spec.get("cut_out",True): m.update(alphaMode="MASK",alphaCutoff=.4); n+=1
    if n: log(n,"see-through materials changed to cut-out")
    (V,T,J,W),prims,who=skin_of(M,spec.get("body",[])); log("body:",who,len(V),"points"); 
    if body_npz: z=np.load(body_npz); FV,FT,FJ,FW=[z[k] for k in "VTJW"]
    else:
        FV,FT,FJ,FW=V,T,J,W; q=[canon(n) for n in M.names]; a_,b_=M.bind[q.index("hips"),1,3],M.bind[q.index("neck"),1,3]; armJ=np.isin(J,[i for i,k in enumerate(q) if k and k[:3] in("arm","for","han")]); body_=(W*armJ).sum(1)<.3; h,_=np.histogram(V[body_,1],np.linspace(a_,b_,11))
        if (h<8).sum()>2:                                      # no skin under the old clothes: measure over them
            more=[n.get("name","") for n in M.j["nodes"] if "mesh" in n and "skin" in n and n.get("name") not in who and not re.search("hair|braid|tail|brow|lash|beard|mustache|eye|teeth|tongue|hat|cap|fedora",n.get("name","").lower()) and any(k in ("spine","hips","thigh_l") for k in {q[i] for p in M.j["meshes"][n["mesh"]]["primitives"] for i in np.unique(M.acc(p["attributes"]["JOINTS_0"])[M.acc(p["attributes"]["WEIGHTS_0"])>.5])})]; log("the skin has no trunk; measured over",more)
            if not more: raise SystemExit("the skin has no trunk under the clothes: give the whole body with --body")
            (v2,t2,j2,w2),_,_=skin_of(M,more); FV,FT,FJ,FW=np.concatenate([V,v2]),np.concatenate([T,t2+len(V)]),np.concatenate([J,j2]),np.concatenate([W,w2])
    jt=M.bind[:,:3,3].copy(); c=[canon(n) for n in M.names]; turn=1.
    if "toe_l" in c and jt[c.index("toe_l"),2]<jt[c.index("foot_l"),2]: turn=-1.          # looks the other way
    f=np.array([turn,1,turn]); B=Body(FV*f,FT,FJ,FW,M.names,M.parent,jt*f); B.hang=hanging(M,B,f,log) if "tee" in spec or "jacket" in spec else None; B.frames=frames_of(M,f); comb(M,spec["ribbons"],V,T) if spec.get("ribbons") else None; dropped=M.drop(spec.get("drop",[])); log("taken off:",[M.j["nodes"][i].get("name") for i in dropped]); parts,vis=dress(M,B,spec,log,shoes_of(M,who,f,log))
    keep=vis[:len(V)] if not body_npz else vis[cKDTree(FV).query(V)[1]]; extra=[]
    for p,n,m,t in prims:
        k=keep[t+n].any(1); extra.append(dict(V=(V[n:n+m]*f),T=t[k],N=M.acc(p["attributes"]["NORMAL"]).astype(float)*f)) if k.any() else None
        z=getattr(B,"sink",None)                               # skin just inside a sleeve goes in by up to 5 mm, so that it does not look through in a movement
        if z is not None and len(z)==len(V) and z[n:n+m].max()>0: p["attributes"]["POSITION"]=M.new(V[n:n+m]-M.acc(p["attributes"]["NORMAL"]).astype(float)*z[n:n+m,None],"VEC3",target=34962,mm=True)
        if not k.all(): p["indices"]=M.new(t[k].reshape(-1) if k.any() else t[:1].reshape(-1),"SCALAR",5125,34963)
    shadows(parts,extra); add_parts(M,parts,turn=turn); log("clothes",sum(len(p["T"]) for p in parts),"triangles; hidden skin removed:",sum(len(t) for *_,t in prims)-sum(len(e["T"]) for e in extra))
    if "tee" in spec or "jacket" in spec: underarm(M,log)
    if save: M.save(dst)
    return M,B,parts
def underarm(M,log=print):
    """folds under the arm point at the ground: no light reaches them and an engine draws hard black blotches. Only the SHADING normals are calmed and turned outwards there"""
    c=[canon(n) for n in M.names]; arm=[M.bind[i,:3,3] for i,n in enumerate(c) if n and n.startswith("arm_")]; n_=0
    for nd in M.j["nodes"]:
        if "mesh" not in nd or "cloth" not in nd.get("name","").lower() or not arm: continue
        for p in M.j["meshes"][nd["mesh"]]["primitives"]:
            a=p["attributes"]; V=M.acc(a["POSITION"]).astype(float); N=M.acc(a["NORMAL"]).astype(float); w=np.clip((.17-np.min([np.linalg.norm(V-(q+[0,-.07,0]),axis=1) for q in arm],0))/.07,0,1); k=w>0
            if k.sum()<30: continue
            out=V*[1,0,1]; out/=np.linalg.norm(out,axis=1)[:,None]+1e-9; G=N.copy(); G[k]=.45*N[k]+.55*N[cKDTree(V).query(V[k],k=24)[1]].mean(1); G[:,1]=np.maximum(G[:,1],-.12); G+=.25*out; G/=np.linalg.norm(G,axis=1)[:,None]+1e-9
            R=N*(1-w[:,None])+G*w[:,None]; a["NORMAL"]=M.new(R/(np.linalg.norm(R,axis=1)[:,None]+1e-9),"VEC3",target=34962); n_+=int(k.sum())
    log("shading under the arms calmed:",n_,"points")
def moving(M,anim):
    a=next((x for x in M.j.get("animations",[]) if x["name"]==anim),None)
    if a is None: sys.exit(f"The figure is dressed. No movement called {anim} in it, only: {[x['name'] for x in M.j.get('animations',[])]}")
    nd=M.j["nodes"]; n=max(M.j["accessors"][s["input"]]["count"] for s in a["samplers"]); L={}
    from scipy.spatial.transform import Rotation as R
    for i in M.joints: L[i]={k:np.tile(np.array(nd[i].get(k,d),float),(n,1)) for k,d in(("translation",[0,0,0]),("rotation",[0,0,0,1]))}
    for c in a["channels"]:
        i=c["target"]["node"]; p=c["target"]["path"]
        if i in L and p in L[i]:
            v=M.acc(a["samplers"][c["sampler"]]["output"]); L[i][p]=v if len(v)==n else np.tile(v[:1],(n,1))
    G=[None]*len(M.joints)
    def go(k):
        if G[k] is None:
            m=np.tile(np.eye(4),(n,1,1)); m[:,:3,:3]=R.from_quat(L[M.joints[k]]["rotation"]).as_matrix(); m[:,:3,3]=L[M.joints[k]]["translation"]; G[k]=m if M.parent[k]<0 else go(M.parent[k])@m
        return G[k]
    return np.stack([go(k)@np.linalg.inv(M.bind[k]) for k in range(len(M.joints))],1)
def stretch(M,anim,only="Clothes"):
    """how far cloth is pulled in a movement: 1.5 times is normal, above 2 one sees it"""
    W=moving(M,anim)
    for nd in M.j["nodes"]:
        if nd.get("name")==only:
            for p in M.j["meshes"][nd["mesh"]]["primitives"]:
                a=p["attributes"]; V=M.acc(a["POSITION"]).astype(float); T=M.acc(p["indices"]).reshape(-1,3).astype(int); J=M.acc(a["JOINTS_0"]).astype(int); w=M.acc(a["WEIGHTS_0"]); E=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]]]),1),axis=0); l=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1); E,l=E[l>.003],l[l>.003]; best=np.zeros(len(E)); fr=np.zeros(len(E),int)
                for f in range(0,len(W),2): X=np.einsum("nij,nj->ni",(W[f][J]*w[...,None,None]).sum(1)[:,:3,:3],V)+(W[f][J]*w[...,None,None]).sum(1)[:,:3,3]; q=np.linalg.norm(X[E[:,0]]-X[E[:,1]],axis=1)/l; m=q>best; best[m]=q[m]; fr[m]=f
                o=np.argsort(-best)[:1]; print(M.j["materials"][p["material"]]["name"],"99.9%:",round(float(np.percentile(best,99.9)),2),"max",[(round(float(best[i]),2),V[E[i,0]].round(2).tolist(),int(fr[i])) for i in o])
def from_blend(path,blender):
    exe=blender or next((p for p in [__import__("shutil").which("blender") or ""] if p),None)
    if not exe: raise SystemExit("a .blend needs Blender: --blender PATH")
    out=os.path.join(tempfile.mkdtemp(),"person.glb"); subprocess.run([exe,"-b","--factory-startup",path,"--python-expr",f"import bpy;bpy.ops.export_scene.gltf(filepath={out!r},export_format='GLB',export_yup=True,export_morph=True,export_skins=True)"],check=True,stdout=subprocess.DEVNULL); return out
if __name__=="__main__":
    a=[x for x in sys.argv[1:] if not x.startswith("--")]; o=dict(zip(sys.argv[1:],sys.argv[2:])); a=[x for x in a if x not in(o.get("--body"),o.get("--blender"),o.get("--check"))]
    if len(a)<3: raise SystemExit(__doc__)
    src=from_blend(a[0],o.get("--blender")) if a[0].endswith(".blend") else a[0]; tailor(src,json.load(open(a[1],encoding="utf-8")),a[2],o.get("--body"))
    if o.get("--check"): stretch(Model(a[2]),o["--check"])
