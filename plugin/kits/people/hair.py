"""hair.py - gives ANY rigged head real game hair: strips with drawn hairs, in layers, that grow from the scalp.

    python hair.py person.glb style.json out.glb            or typed in: python hair.py person.glb '{"style":"bob"}' out.glb

What it does: finds the skin of the head, measures skull, ears and hairline zone, takes old hair meshes out, paints the scalp
into the skin picture, draws one picture with 18 different strips of single hairs (colour with transparency, relief, gloss),
lets the hair grow along a combing field (hairline, parting, ears, tie) and writes strips with bone weights into the file.
Two materials: hair_cut (cut-out, the mass) and hair_soft (soft edge: hairline, loose hairs, flyaways; few layers only).
Needs Python 3.10+, NumPy, SciPy, Pillow; about half a minute.

The head: metres, upright, looking along +Z, ears and skull in one skin mesh, a bone called ...head.... Bones called hair1, hair2,
... or tail1, ponytail1 ... carry a tail that hangs at the back; without them the head bone does.

style.json: {"style": NAME, and any number you want to change}. Everything else comes from DEFAULT and PRESET.
  loose_tail   loosely tied, parting, locks that slipped out. tail "left" / "right" (over that shoulder, in front of the collar) or
               "back"; tie_height (degrees below the middle of the skull), tie [x,y,z] in metres, length, tail_width, tail_locks,
               framing (length of the locks beside the face, 0 = none), slipped (0 to 5)
  bob          parted, hangs open; length = metres below the upper edge of the ear, tuck = how far the ends turn in
  short_back   combed back; length on the top, sides = share of it at the sides
  all          hairline (table: degrees round the head, height), hairline_noise, hairline_depth, parting (-1 .. 1), sweep, volume,
               looseness, clump, curl, flyaways, color_root, color, color_tip, red, gloss (shine), seed, strips (how many of each
               layer: this is where triangles are saved), drop / keep (words in the names of old hair meshes), skin (name of the skin)
Look at the result in the engine from 60 cm and from two metres, from the front, both sides, behind and with the head turned.
"""
import sys,json,struct,io,re
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d,gaussian_filter,distance_transform_edt,zoom
TAU=2*np.pi; BOOST=2.   # engines cut colours at the points off at 1: the picture is drawn twice as bright, the points hold half
DEFAULT=dict(style="loose_tail",seed=3,
 color_root=[.160,.111,.086],color=[.277,.196,.151],color_tip=[.370,.267,.204],red=.05,   # what the eye sees (sRGB 0..1)
 # hairline: turn round the head in degrees (0 front, 90 ear, 180 nape) -> height in degrees seen from the middle of the skull
 hairline=[[0,29],[14,30],[30,28.5],[44,24],[54,16],[63,5],[70,-8],[76,-21],[82,-24],[88,-20],[98,-20],[106,-31],[118,-39],[140,-43],[160,-45],[180,-46]],
 hairline_noise=1.6,hairline_depth=.015,
 tail="left",tie_height=-36,parting=.17,part_length=.75,sweep=1.25,volume=.014,looseness=1.0,clump=.55,curl=.50,length=.36,tail_width=1.25,framing=.178,slipped=5,flyaways=80,
 strips=dict(inner=0,mid=290,outer=188,part=50,edge=285,baby=440,nape=150),tail_locks=17,band_color=[.10,.10,.12],
 drop=["hair"],keep=["brow","lash","beard"],skin=None,gloss=1.0)
def unit(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def step(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def lin(c): c=np.asarray(c,float); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
# ------------------------------------------------------------------ glb
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)
class Model:
    def __init__(s,path):
        b=open(path,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; s.j=json.loads(b[20:20+n]); d=memoryview(b)[28+n:]; s.bv=[]
        for v in s.j.get("bufferViews",[]): o=v.get("byteOffset",0); s.bv.append([bytes(d[o:o+v["byteLength"]]),v.get("target"),v.get("byteStride")])
        for k in("materials","textures","images","samplers","animations"): s.j.setdefault(k,[])
        sk=s.j["skins"][0]; s.joints=sk["joints"]; s.names=[s.j["nodes"][i].get("name",str(i)) for i in s.joints]
        s.bind=np.linalg.inv(s.acc(sk["inverseBindMatrices"]).reshape(-1,4,4).transpose(0,2,1).astype(float))
    def acc(s,i):
        a=s.j["accessors"][i]; n=NC[a["type"]]; t=CT[a["componentType"]]; z=np.dtype(t).itemsize
        if "bufferView" in a:
            b,_,st=s.bv[a["bufferView"]]; o=a.get("byteOffset",0)
            if st and st!=n*z: r=np.lib.stride_tricks.as_strided(np.frombuffer(b,np.uint8,offset=o),(a["count"],n*z),(st,1)).copy().view(t).reshape(-1,n)
            else: r=np.frombuffer(b,t,a["count"]*n,o).reshape(-1,n)
        else: r=np.zeros((a["count"],n),t)
        if "sparse" in a:
            r=r.copy(); q=a["sparse"]; ix=np.frombuffer(s.bv[q["indices"]["bufferView"]][0],CT[q["indices"]["componentType"]],q["count"],q["indices"].get("byteOffset",0)); r[ix]=np.frombuffer(s.bv[q["values"]["bufferView"]][0],t,q["count"]*n,q["values"].get("byteOffset",0)).reshape(-1,n)
        return r.astype(np.float32)/np.iinfo(t).max if a.get("normalized") else r
    def new(s,a,ty,ct=5126,target=None,mm=False):
        a=np.ascontiguousarray(a,CT[ct]); s.bv.append([a.tobytes(),target,None]); d=dict(bufferView=len(s.bv)-1,componentType=ct,count=len(a),type=ty)
        if mm: q=a.reshape(len(a),-1); d.update(min=[float(x) for x in q.min(0)],max=[float(x) for x in q.max(0)])
        s.j["accessors"].append(d); return len(s.j["accessors"])-1
    def image(s,i): return Image.open(io.BytesIO(s.bv[s.j["images"][i]["bufferView"]][0]))
    def encode(s,im,kind="JPEG",q=93):
        f=io.BytesIO(); im.save(f,kind,**(dict(quality=q,subsampling=0) if kind=="JPEG" else dict(compress_level=6))); return f.getvalue()
    def picture(s,arr,name,kind="JPEG",q=93):
        s.bv.append([s.encode(Image.fromarray(arr),kind,q),None,None]); s.j["images"].append(dict(bufferView=len(s.bv)-1,mimeType="image/"+kind.lower(),name=name))
        s.j["samplers"].append(dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)); s.j["textures"].append(dict(sampler=len(s.j["samplers"])-1,source=len(s.j["images"])-1)); return len(s.j["textures"])-1
    def prims(s):
        for i,n in enumerate(s.j["nodes"]):
            if "mesh" in n:
                m=s.j["meshes"][n["mesh"]]
                for p in m["primitives"]:
                    if "JOINTS_0" in p["attributes"] and "indices" in p: yield i,n,m,p
    def save(s,path):
        """write the file; what nothing uses any more is left out"""
        j=s.j; P=[p for n in j["nodes"] if "mesh" in n for p in j["meshes"][n["mesh"]]["primitives"]]
        def comp(name,uses):
            u=sorted({r[k] for r,k in uses}); m={o:n for n,o in enumerate(u)}; j[name]=[j[name][i] for i in u]
            for r,k in {(id(r),k):(r,k) for r,k in uses}.values(): r[k]=m[r[k]]
        comp("meshes",[(n,"mesh") for n in j["nodes"] if "mesh" in n]); comp("materials",[(p,"material") for p in P if "material" in p])
        def texs(o): return [x for k,v in o.items() for x in ([(v,"index")] if k.endswith("Texture") and isinstance(v,dict) else texs(v) if isinstance(v,dict) else [])]
        comp("textures",[x for m in j["materials"] for x in texs(m)]); comp("images",[(t,"source") for t in j["textures"] if "source" in t]); comp("samplers",[(t,"sampler") for t in j["textures"] if "sampler" in t])
        for a in j["animations"]: a["channels"]=[c for c in a["channels"] if not(c["target"]["path"]=="weights" and "mesh" not in j["nodes"][c["target"]["node"]])]
        A=[(p["attributes"],k) for p in P for k in p["attributes"]]+[(p,"indices") for p in P if "indices" in p]+[(t,k) for p in P for t in p.get("targets",[]) for k in t]+[(q,"inverseBindMatrices") for q in j["skins"]]+[(x,k) for a in j["animations"] for x in a["samplers"] for k in("input","output")]
        comp("accessors",A); B=[(a,"bufferView") for a in j["accessors"] if "bufferView" in a]+[(a["sparse"][k],"bufferView") for a in j["accessors"] if "sparse" in a for k in("indices","values")]+[(i,"bufferView") for i in j["images"]]
        us=sorted({r[k] for r,k in B}); m={o:n for n,o in enumerate(us)}; [r.__setitem__(k,m[r[k]]) for r,k in B]; out=bytearray(); j["bufferViews"]=[]
        for i in us:
            d,t,st=s.bv[i]; out+=b"\0"*(-len(out)%4); v=dict(buffer=0,byteOffset=len(out),byteLength=len(d)); v.update({"target":t} if t else {}); v.update({"byteStride":st} if st else {}); j["bufferViews"].append(v); out+=d
        out+=b"\0"*(-len(out)%4); j["buffers"]=[dict(byteLength=len(out))]; [j.pop(k) for k in("textures","images","samplers","animations","materials") if not j[k]]
        t=json.dumps(j,separators=(",",":")).encode(); t+=b" "*(-len(t)%4); open(path,"wb").write(struct.pack("<III",0x46546C67,2,28+len(t)+len(out))+struct.pack("<II",len(t),0x4E4F534A)+t+struct.pack("<II",len(out),0x004E4942)+bytes(out))
# ------------------------------------------------------------------ the head
class Head:
    """skin of the head as a radius over all directions from the middle of the skull"""
    def __init__(s,M,st):
        low=[n.lower() for n in M.names]; hb=[i for i,n in enumerate(low) if re.sub(r"[^a-z]","",n.split(":")[-1])=="head"] or [i for i,n in enumerate(low) if "head" in n and "top" not in n and "end" not in n]
        if not hb: raise SystemExit("no bone with head in its name; found: "+", ".join(M.names))
        s.bone=hb[0]; best=(0,)
        for i,n,m,p in M.prims():
            name=(n.get("name","")+" "+m.get("name","")+" "+M.j["materials"][p["material"]].get("name","") if "material" in p else "").lower()
            if st["skin"] and st["skin"].lower() not in name: continue
            if any(k in name for k in("hair","brow","lash","eye","cornea","teeth","tongue","cap","hat","beard")): continue
            a=p["attributes"]; V=M.acc(a["POSITION"]).astype(float); J=M.acc(a["JOINTS_0"]); W=M.acc(a["WEIGHTS_0"]).astype(float); w=(W*(J==s.bone)).sum(1)/np.maximum(W.sum(1),1e-9); T=M.acc(p["indices"]).reshape(-1,3).astype(int)
            x=V[T]; ar=np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1); q=float((ar*(w[T].mean(1)>.5)).sum())
            if q>best[0]: best=(q,V,T,w,p,name)
        if best[0]==0: raise SystemExit("no skin found on the head; name its mesh or material with \"skin\"")
        _,V,T,w,s.prim,name=best; s.V,s.T=V,T; r=np.random.default_rng(1); H=V[w>.5]; top=H[:,1].max(); x=V[T]; ar=np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1)*(x[:,:,1].mean(1)>H[:,1].min()-.06)
        k=r.choice(len(T),500000,p=ar/ar.sum()); b=r.dirichlet((1,1,1),len(k)); P=(x[k]*b[...,None]).sum(1); full=P; P=P[(w[T].mean(1)>.5)[k]]; cx=(H[:,0].min()+H[:,0].max())/2
        hi=P[P[:,1]>top-.060]; half=np.percentile(np.abs(hi[:,0]-cx),99.8); xm=np.abs(P[:,0]-cx).max(); E=P[(np.abs(P[:,0]-cx)>half+.33*(xm-half))&(P[:,1]<top-.06)]
        s.ear=np.array([np.abs(E[:,0]-cx).max(),np.percentile(E[:,1],99.5),np.median(E[E[:,1]>np.percentile(E[:,1],90),2])]); s.earlow=np.percentile(E[:,1],2); s.earz=np.percentile(E[:,2],[2,98]); up=P[P[:,1]>s.ear[1]]
        s.c=np.array([cx,s.ear[1]+.30*(top-s.ear[1]),(up[:,2].min()+np.percentile(up[:,2],99.7))/2]); s.top=top
        n=14000; i=np.arange(n)+.5; ph=np.arccos(1-2*i/n); th=np.pi*(1+5**.5)*i; s.D=np.stack([np.cos(th)*np.sin(ph),np.cos(ph),np.sin(th)*np.sin(ph)],-1); s.kd=cKDTree(s.D)
        P=full; d=P-s.c; rr=np.linalg.norm(d,axis=1); k=(d[:,2]<.02)&(d[:,1]<-.02)&(rr>1.6*np.median(rr[d[:,1]>.03])); P,d,rr=P[~k],d[~k],rr[~k]  # shoulders do not count as head
        q=s.kd.query(d/rr[:,None])[1]; R=np.zeros(n); np.maximum.at(R,q,rr); s.nb=s.kd.query(s.D,14)[1]; far=R==0
        ear=np.zeros(n,bool); e=(np.abs(P[:,0]-cx)>half-.004)&(P[:,1]<s.ear[1]+.002)&(P[:,1]>s.earlow-.004)&(P[:,2]>s.earz[0]-.004)&(P[:,2]<s.earz[1]+.004); ear[np.unique(q[e])]=True; ear=ear[s.nb].any(1)
        s.Rout=s.smooth(s.inpaint(R,far),2); s.Rin=s.smooth(s.inpaint(R,far|ear),4); g=np.where(ear,s.Rout,s.Rin)
        s.R0=float(np.median(s.Rin[s.D[:,1]>.2]))
        for _ in range(2): g=np.maximum(g,g[s.nb[:,:8]].max(1))
        s.Rwide=s.Rin+.80*np.maximum(s.smooth(g,9)-s.Rin,0); s.Rover=s.Rin+.27*np.maximum(s.smooth(g,9)-s.Rin,0); s.name=name
        print("head: skin '%s', middle %s, ear top %s, radius %.3f"%(name,s.c.round(3),s.ear.round(3),s.R0))
    def inpaint(s,R,hole):
        R=R.copy(); ok=~hole
        while not ok.all():
            q=ok[s.nb]; n=q.sum(1); f=(~ok)&(n>2); R[f]=((R[s.nb]*q).sum(1)/np.maximum(n,1))[f]; ok=ok|f
        for _ in range(60): R[hole]=R[s.nb].mean(1)[hole]
        return R
    def smooth(s,R,n):
        for _ in range(n): R=.35*R+.65*R[s.nb].mean(1)
        return R
    def at(s,F,d):
        sh=d.shape[:-1]; q,i=s.kd.query(d.reshape(-1,3),6); w=np.exp(-(q/.022)**2)+1e-12; return ((F[i]*w).sum(1)/w.sum(1)).reshape(sh)
def angles(d): return np.degrees(np.arctan2(d[...,0],d[...,2])),np.degrees(np.arcsin(np.clip(d[...,1],-1,1)))
def direction(az,el): a,e=np.radians(az),np.radians(el); return np.stack([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)],-1)
def tang(d,g): return g-(g*d).sum(-1,keepdims=True)*d
class Line:
    """signed distance in metres to the hairline: > 0 inside the hair"""
    def __init__(s,st,R,h=None):
        q=np.array(st["hairline"],float); s.a,s.e=q.T; s.n=st["hairline_noise"]; s.R=R; r=np.random.default_rng(st["seed"]+5); s.p=r.uniform(0,TAU,8); s.f=np.array([3,5,8,13,21,34,47,61]); s.w=np.array([.9,.7,.8,.7,.6,.45,.35,.3])
        s.low=None
        if h is not None:
            a=np.linspace(0,180,61); e=np.linspace(-65,0,66); D=direction(*np.meshgrid(a,e)); y=h.c[1]+D[...,1]*h.at(h.Rin,D); s.low=(a,gaussian_filter1d(e[(y>h.earlow-.002).argmax(0)],2))
        t=np.linspace(-180,180,1441); D=direction(t,s.height(t)); s.kd=cKDTree(D)
    def height(s,az):
        x=np.abs(az); y=np.interp(x,s.a,s.e); y=.5*y+.25*np.interp(np.abs(x-3),s.a,s.e)+.25*np.interp(x+3,s.a,s.e); a=np.radians(az)[...,None]; y=y if s.low is None else np.maximum(y,np.interp(x,*s.low)-90*(x<100)); return y+s.n*(np.sin(a*s.f+s.p)*s.w).sum(-1)*(.6+1.1*step(108,135,x))
    def __call__(s,d): az,el=angles(d); q=s.kd.query(d.reshape(-1,3))[0].reshape(el.shape); return np.where(el>s.height(az),1,-1)*q*s.R
# ------------------------------------------------------------------ the picture with the strips
def srgb(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def draw(st,H=2048,W=4096):
    """18 strips side by side: dense x5, medium x5, sparse x3, single hairs x2, slipped lock x2, short hairs (one column, two on top of each other)"""
    r=np.random.default_rng(st["seed"]+11); col=np.zeros((H,W,3),np.float32); al=np.zeros((H,W),np.float32); nr=np.zeros((H,W,2),np.float32); ro=np.full((H,W),.7,np.float32); S={}
    cr,cm,ct=[lin(st[k]) for k in("color_root","color","color_tip")]; cr=cr*.35+cm*.65; x0=0
    def strip(kind,w,n,px,y0=0,h=H,clumps=6,pull=.5,wander=.05,start=.16,end=.30,edge=.10,seq=(.42,1.0),fine=.10):
        nonlocal x0
        v=np.arange(h)/h; a=x0+3; b=x0+w-3; m=b-a; cc=r.uniform(.12,.88,clumps); cw=np.cumsum(r.normal(0,1,(clumps,9)),1); cw=(cw-cw.mean(1,keepdims=True))*wander*.55; kn=np.linspace(0,1,9)
        CW=np.stack([np.interp(v,kn,gaussian_filter1d(q,1.)) for q in cw]); order=np.argsort(r.random(n))
        for i in range(n):
            u=r.random() if n>12 else (i+r.random())/n; g=np.argmin(np.abs(cc-u)+r.uniform(0,.12,clumps)); s0=r.random()**1.1*start; e0=1-end*r.random()**1.4; f=i/max(n-1,1)
            u=.5+(u-.5)*(1-2*edge*r.random()); x=u+(cc[g]-u)*pull*step(.05,.95,v)+CW[g]+wander*.35*np.sin(v*r.uniform(5,16)+r.uniform(0,TAU))*step(0,.2,v)+wander*fine*np.sin(v*r.uniform(16,34)+r.uniform(0,TAU))
            X=a+np.clip(x,.012,.988)*m; wd=px*r.uniform(.7,1.35); L=np.clip((v-s0)/.03,0,1)*np.clip((e0-v)/(.30 if end>.1 else .1),0,1)**.55; wd=wd*(.55+.45*np.clip((v-s0)/.05,0,1))*L; q=(L>0)&(wd>.35)
            if not q.any(): continue
            ys=np.where(q)[0]; xi=np.floor(X[ys]).astype(int); hw=int(np.ceil(px))+1; o=np.arange(-hw,hw+1); xx=np.clip(xi[:,None]+o,a-2,b+2); dx=xx+.5-X[ys][:,None]; ww=wd[ys][:,None]; A=np.clip(ww/2+.5-np.abs(dx),0,1)*np.clip(ww,0,1)
            t=v[ys][:,None,None]; c=cr+(cm-cr)*step(.0,.16,t)+(ct-cm)*step(.45,1.,t); c=c*np.exp(r.normal(0,.26))*(seq[0]+(seq[1]-seq[0])*f**.8); 
            if r.random()<.13: c=c*1.45
            c=c*np.array([1+st["red"]*r.random(),1,1-.12*r.random()]); c=c*(1.08-.42*(np.abs(dx)/(ww/2+.5))**2)[...,None]; Y=y0+ys[:,None]
            col[Y,xx]=col[Y,xx]*(1-A[...,None])+c*A[...,None]; al[Y,xx]=1-(1-al[Y,xx])*(1-A); tl=r.normal(0,.13); n1=np.clip(dx/(ww/2+.4),-1,1)*.75; nr[Y,xx,0]=nr[Y,xx,0]*(1-A)+n1*A; nr[Y,xx,1]=nr[Y,xx,1]*(1-A)+tl*A; g0=r.uniform(.68,.93); ro[Y,xx]=ro[Y,xx]*(1-A)+g0*A
        S.setdefault(kind,[]).append(((x0+3)/W,(x0+w-3)/W,(y0+1)/H,(y0+h-1)/H))
        if y0+h>=H: x0+=w
    for k in range(5): strip("dense" if k<4 else "solid",256,165,5.2,clumps=9,pull=.35,wander=.05,edge=.12)
    for k in range(5): strip("medium",256,74,4.6,clumps=7,pull=.55,wander=.07,edge=.05,end=.42,seq=(.5,1.05))
    for k in range(3): strip("sparse",256,30,4.2,clumps=6,pull=.55,wander=.10,edge=0,end=.5,seq=(.6,1.1))
    for k in range(2): strip("single",128,5,3.6,clumps=4,pull=.3,wander=.13,edge=0,end=.4,seq=(.8,1.1),fine=.02)
    for k in range(2): strip("lock",128,17,4.9,clumps=4,pull=.62,wander=.24,edge=.18,end=.62,seq=(.55,1.05),fine=.03,start=.05)
    strip("short",256,22,7.5,0,H//2,clumps=9,pull=.35,wander=.07,edge=0,end=.75,seq=(.7,1.1),start=.05); strip("short",256,14,7.,H//2,H//2,clumps=9,pull=.3,wander=.10,edge=0,end=.8,seq=(.7,1.1),start=.05)
    # hair colour runs on under the clear parts, or edges turn white or black
    a_,b_=[int(round(x*W)) for x in S["solid"][0][:2]]; m=al>.15; al0=al.copy(); al[:,a_:b_]=1   # the last dense strip has no holes: for the dark layers underneath
    base=np.where(al0[...,None]>1e-3,col/np.maximum(al0[...,None],1e-3),0); i=distance_transform_edt(~m,return_distances=False,return_indices=True); base=np.where(m[...,None],base,base[i[0],i[1]]*.9)
    C=np.dstack([srgb(base*BOOST),al]); nz=np.sqrt(np.clip(1-(nr**2).sum(-1),.05,1)); N=np.dstack([nr[...,0]*.5+.5,nr[...,1]*.5+.5,nz*.5+.5]); O=np.dstack([np.ones_like(ro),np.clip(ro/st["gloss"],.2,1),np.zeros_like(ro)])
    u8=lambda a:(np.clip(a,0,1)*255+.5).astype(np.uint8); return u8(C),u8(N),u8(O[::2,::2]),S
# ------------------------------------------------------------------ growing
class Grower:
    def __init__(s,h,st):
        s.h,s.st,s.line=h,st,Line(st,h.R0,h); s.r=np.random.default_rng(st["seed"]); s.out=dict(cut=[],soft=[]); s.tri=0
    def noise(s,d,k,f=2.):
        q=np.random.default_rng(900+k); F=q.normal(0,f,(6,3)); p=q.uniform(0,TAU,6); return np.sin(d@F.T+p).mean(-1)*1.6
    def roots(s,n,lo,hi,front=None,power=1.):
        """n directions on the scalp whose distance from the hairline lies between lo and hi, evenly spread"""
        k=s.r.normal(size=(n*60,3)); k=unit(k); k=k[k[:,1]>-.85]; q=s.line(k); ok=(q>lo)&(q<hi); k,q=k[ok],q[ok]
        if front is not None: ok=s.r.random(len(k))<front(k); k,q=k[ok],q[ok]
        out=[]; k=k[:max(n*6,1)]
        if len(k)<=n: return k
        t=cKDTree(k); alive=np.ones(len(k),bool); rad=np.sqrt(4*np.pi*len(k)/(60*n*.9)/n)*.0+.0; # even spread: farthest-point thinning by cells
        rad=.72*np.sqrt(4*np.pi*ok.mean()*(1 if front is None else .6)/n); 
        for i in range(len(k)):
            if alive[i]:
                out.append(i); alive[t.query_ball_point(k[i],rad)]=False
            if len(out)>=n: break
        rest=[i for i in range(len(k)) if i not in set(out)][:n-len(out)]; return k[out+rest]
    def walk(s,d,field,n,ds):
        """follow the combing field over the skull: (n+1, cards, 3) directions"""
        D=[d]
        for i in range(n):
            a=unit(field(d,i)); b=unit(field(unit(d+a*ds*.5),i)); d=unit(d+b*ds); D.append(d)
        return np.stack(D)
    def respace(s,P,K,to=None):
        """(steps, cards, 3) -> (cards, K, 3), equally long steps up to 'to' metres"""
        q=np.linalg.norm(np.diff(P,axis=0),axis=-1); L=np.r_[np.zeros((1,P.shape[1])),np.cumsum(q,0)]; e=L[-1] if to is None else np.minimum(L[-1],to); u=np.linspace(0,1,K); o=np.empty((P.shape[1],K,3))
        for c in range(P.shape[1]):
            for k in range(3): o[c,:,k]=np.interp(u*e[c],L[:,c],P[:,c,k])
        return o,e
    def strips(s,P,N,w,kind,v=(0,1),shade=1.,where="cut",both=False,roll=0.,bend=.35,round_=.6,bones=None,cols=3,centre=None,tilt=.10):
        """P, N (cards, K, 3): middle line and outward direction; w (cards, K): width; kind: which drawn strips"""
        n,K=P.shape[:2]; T=unit(np.gradient(P,axis=1)); B=unit(np.cross(T,N)); N=unit(np.cross(B,T)); roll=np.broadcast_to(np.asarray(roll,float).reshape(-1,1) if np.ndim(roll)==1 else roll,(n,K))[...,None]
        B2=B*np.cos(roll)+N*np.sin(roll); N2=N*np.cos(roll)-B*np.sin(roll); x=np.linspace(-1,1,cols); w=np.broadcast_to(w,(n,K)); hw=w[...,None,None]/2
        Q=P[:,:,None]+B2[:,:,None]*x[None,None,:,None]*hw-N2[:,:,None]*(x**2)[None,None,:,None]*hw*bend; ny=unit(N2[:,:,None]+B2[:,:,None]*x[None,None,:,None]*bend*1.2)
        o=N if centre is None else unit(P-centre); ny=unit(ny*(1-round_)+o[:,:,None]*round_); tl=s.r.normal(0,tilt,(n,1,1,1)); ny=unit(ny+T[:,:,None]*tl); tg=unit(B2[:,:,None]-(B2[:,:,None]*ny).sum(-1,keepdims=True)*ny)
        S=s.S[kind]; i=s.r.integers(0,len(S),n); S=np.array(S)[i]; fl=s.r.random(n)<.5; a=np.where(fl,S[:,1],S[:,0]); b=np.where(fl,S[:,0],S[:,1]); tx=(x+1)/2; U=np.empty((n,K,cols,2)); U[...,0]=(a[:,None]*(1-tx)+b[:,None]*tx)[:,None]
        v0,v1=[np.broadcast_to(np.asarray(q,float),(n,)) for q in v]; vv=v0[:,None]+(v1-v0)[:,None]*np.linspace(0,1,K); U[...,1]=(S[:,2,None]+(S[:,3]-S[:,2])[:,None]*vv)[...,None]
        c=np.broadcast_to(shade if np.ndim(shade)==3 else np.broadcast_to(np.asarray(shade,float).reshape(-1,1) if np.ndim(shade)==1 else shade,(n,K))[...,None],(n,K,3)); C=np.broadcast_to(c[:,:,None],(n,K,cols,3))
        g=np.arange(K*cols).reshape(K,cols); q=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); F=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); m=K*cols; F=(F[None]+np.arange(n)[:,None,None]*m).reshape(-1,3)
        J,W=bones if bones else (np.tile([s.h.bone,0,0,0],(n,K,1)),np.tile([1.,0,0,0],(n,K,1))); J=np.repeat(J[:,:,None],cols,2); W=np.repeat(W[:,:,None],cols,2)
        # which way round do the triangles look?
        f=F[:len(q)*2]; p=Q[0].reshape(-1,3); fn=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]); 
        if (fn*ny[0].reshape(-1,3)[f[:,0]]).sum()<0: F=F[:,::-1]
        hand=np.sign((np.cross(ny,tg)*T[:,:,None]).sum(-1,keepdims=True))*-1.; tg=tg*np.where(fl,-1,1)[:,None,None,None]; hand=hand*np.where(fl,-1,1)[:,None,None,None]
        part=dict(P=Q,N=ny,T=np.concatenate([tg,np.broadcast_to(hand,tg.shape[:-1]+(1,))],-1),U=U,C=np.clip(C,0,2),J=J,W=W); part={k:a.reshape(n*m,-1) for k,a in part.items()}; part["F"]=F; s.out[where].append(part); s.tri+=len(F)
        if both: q=dict(part); q["F"]=F[:,::-1]; s.out[where].append(q); s.tri+=len(F)
    def fuzz(s,comb,n):
        """short fine hairs along the edge, lying the way the hair is combed"""
        r=s.r; h=s.h
        for m,q in((n*2//3,(-.0045,.005)),(n//3,(-.001,.012))):
            d=s.roots(m,*q); m=len(d); l0=r.uniform(.0004,.0018,m); P=hang(s,d,comb,lambda a,e:l0*(1-np.exp(-a/.006)),10,.0028,keep=.5); O,_=s.respace(P,4,to=r.uniform(.008,.024,m)); u=np.linspace(0,1,4); s.strips(O,unit(O-h.c),r.uniform(.006,.012,m)[:,None]*(1-.35*u),"short",shade=hue(r,m,4,1.),where="soft",roll=r.normal(0,.2,m),tilt=.05)
    def merged(s,where):
        o={}; L=s.out[where]; k0=0; F=[]
        for p in L: F.append(p["F"]+k0); k0+=len(p["P"])
        for k in "PNTUCJW": o[k]=np.concatenate([p[k] for p in L])
        o["C"]=np.clip(o["C"]/BOOST,0,1); o["F"]=np.concatenate(F); return o
class Cloth:
    """neck, shoulders and clothes as three height maps (top, front, back): long hair is laid on them, never through them"""
    def __init__(s,M,h):
        X=[]; Js=[]; Ws=[]; s.h=h; c=h.c
        for i,n,m,p in M.prims():
            a=p["attributes"]; V=M.acc(a["POSITION"]).astype(float); J=M.acc(a["JOINTS_0"]).astype(int); W=M.acc(a["WEIGHTS_0"]).astype(float); w=(W*(J==h.bone)).sum(1); k=(w<.35)&(V[:,1]>c[1]-.62)&(V[:,1]<h.earlow-.02)&(np.abs(V[:,0]-c[0])<.20); X.append(V[k]); Js.append(J[k]); Ws.append(W[k])
        X=np.concatenate(X); s.J=np.concatenate(Js); s.W=np.concatenate(Ws); s.kd=cKDTree(X); s.o=np.array([c[0]-.20,c[1]-.62,c[2]-.30]); s.d=.006; n=[68,104,100]; q=np.clip(((X-s.o)/s.d).astype(int),0,np.array(n)-1); from scipy.ndimage import maximum_filter
        def mp(a,b,v,sg):
            g=np.full((n[a],n[b]),-9.); np.maximum.at(g,(q[:,a],q[:,b]),sg*v); return maximum_filter(g,3)*sg
        s.top=mp(0,2,X[:,1],1); mid=c[2]-.03; s.front=mp(0,1,X[:,2],1); s.back=mp(0,1,X[:,2],-1)
    def ix(s,P,a): return np.clip(((P[...,a]-s.o[a])/s.d).astype(int),0,[67,103,99][a])
    def push(s,P,m):
        """points inside are moved out the shortest way, m metres clear"""
        P=P.copy(); x,y,z=[s.ix(P,a) for a in range(3)]; t=s.top[x,z]+m-P[...,1]; f=s.front[x,y]+m-P[...,2]; b=P[...,2]-(s.back[x,y]-m); f=np.where(s.front[x,y]<-8,-1,f); b=np.where(s.back[x,y]>8,-1,b); k=np.minimum(np.minimum(t,f),b); ins=(k>0)&(P[...,1]<s.h.earlow-.02); P[...,1]+=np.where(ins&(k==t),t,0); P[...,2]+=np.where(ins&(k==f)&(k!=t),f,0)-np.where(ins&(k==b)&(k!=t)&(k!=f),b,0)
        e=unit(P-s.h.c); r=np.linalg.norm(P-s.h.c,axis=-1); up=P[...,1]>s.h.earlow-.055; rr=s.h.at(s.h.Rin,e)+m; return np.where((up&(r<rr))[...,None],s.h.c+e*rr[...,None],P)
    def weights(s,P,k=10):
        """bone weights of the cloth under the hair, as a table (points, bones)"""
        i=s.kd.query(P.reshape(-1,3),k)[1]; T=np.zeros((len(i),s.J.max()+1)); 
        for a in range(k):
            for b in range(4): np.add.at(T,(np.arange(len(i)),s.J[i[:,a],b]),s.W[i[:,a],b])
        return T/T.sum(1,keepdims=True)
def hue(r,n,K,base,a=.10): return (base*np.exp(r.normal(0,a,(n,1))))[...,None]*np.stack([1+r.normal(0,.03,(n,1)),np.ones((n,1)),1+r.normal(0,.03,(n,1))],-1)*np.ones((n,K,1))
# ------------------------------------------------------------------ styles
def loose_tail(G,M,st):
    h,r,line=G.h,G.r,G.line; R0=h.R0; lo=st["looseness"]; side=dict(left=1,right=-1).get(st["tail"],0); cloth=Cloth(M,h); tb=sorted([i for i,n in enumerate(M.names) if re.search(r"(hair|tail|pony)[_ .]?\d+$",n.lower())],key=lambda i:-M.bind[i][1,3])
    tail=[M.bind[i][:3,3] for i in tb[:3]]; tie=np.array(st["tie"],float) if "tie" in st else h.c+direction(180-12*side,st["tie_height"])*(h.at(h.Rin,direction(180-12*side,st["tie_height"])[None])[0]+.016) if side else tail[0].copy() if tail else h.c+direction(180,-14)*(h.at(h.Rin,direction(180,-14)[None])[0]+.013); td=unit(tie-h.c); tr=np.linalg.norm(tie-h.c); crown=unit(np.array([0,.80,-.60])); px=st["parting"]
    def field(d,i):
        fw_=step(-.75,.30,d[:,2])[:,None]; g=unit(tang(d,unit(td*(1-fw_)+np.array([0,.10,-1.])*fw_)-d)); x=d[:,0]-px*step(-.2,.6,d[:,2]); f=step(.90-st["part_length"],1.45-st["part_length"],d[:,2]*.7+d[:,1]*.3)*step(-.05,.25,d[:,1]); sd=np.tanh(x/.03); w=st["sweep"]*f*np.exp(-(x/.62)**2)
        side=unit(tang(d,np.stack([sd,-.30*np.ones(len(d)),-.45*np.ones(len(d))],-1))); az,el=angles(d); a=np.abs(az); sag=.62*lo*np.exp(-((a-78)/26)**2)*step(-14,8,el); dn=tang(d,np.tile([0,-1.,0],(len(d),1)))
        up=1.1*np.exp(-((a-90)/20)**2)*step(-8,-20,el); wig=G.noise(d,3,5.)*.16+G.noise(d,4,11.)*.10; return g+side*w[:,None]+dn*(sag-up)[:,None]+np.cross(d,g)*wig[:,None]*step(.1,.5,np.linalg.norm(d-td,axis=1))[:,None]
    te=unit(np.cross(td,[1.,0,0])); tf=np.cross(te,td); bp=np.random.default_rng(st["seed"]+77).uniform(0,TAU,4)
    def bundle(D): v=D-(D@td)[...,None]*td; q=np.arctan2(v@tf,v@te); a=np.arccos(np.clip(D@td,-1,1)); return (np.sin(q*7+bp[0]+1.2*np.sin(q*2))*.45+np.sin(q*13+bp[1])*.35+np.sin(q*22+bp[2])*.3+np.sin(q*37+bp[3])*.2)*step(1.75,.9,a)*step(.06,.2,a)
    def lay(d,lift,K,vol=1.,to=None,bulge=0.,clump=st["clump"],locks=0,seed=0,calm=1.,free=0.):
        """paths from the roots d to the tie. lift: height above the scalp in metres (cards)"""
        n=len(d); D=G.walk(d,field,86,.036); a=np.arccos(np.clip((D*td).sum(-1),-1,1)); over=(angles(d)[1]>-20)|(np.abs(angles(d)[0])<100); Ri=h.at(h.Rin,D); Ro=h.at(h.Rover,D); R=np.where(over[None],Ro,Ri)
        s_=np.r_[np.zeros((1,n)),np.cumsum(np.linalg.norm(np.diff(D,axis=0),axis=-1),0)]*R0; ln=(G.noise(D,7,7.)*.0025*lo+G.noise(D,8,16.)*.0011+.0013*lo*bundle(D))*calm; dz,dx=angles(D)[1],np.abs(angles(D)[0]); flat=(1-.5*np.exp(-((dx-88)/30)**2)*step(18,-4,dz))*(1-.68*step(-.35,.15,D[...,2])*step(.2,.6,D[...,1]))
        v=st["volume"]*vol*np.exp(-(np.arccos(np.clip((D*crown).sum(-1),-1,1))/.80)**2)+.0045*vol*lo*step(.2,.8,D[...,2])*step(0,.4,D[...,1]); up=(v+(lift[None]+ln)*flat+free*step(.02,.14,s_)+bulge)*(1-np.exp(-s_/(.015+.030*np.exp(-((d[:,0]-px*step(-.2,.6,d[:,2]))/.22)**2)*step(-.3,.4,d[:,2])*(st["sweep"]>0))))+.0008; near=step(.80,.16,a); rad=(R+up)*(1-near)+near*(tr+(up-.004)*.5)
        P=h.c+D*rad[...,None]; e=unit(np.cross(td,[1.,0,0])); f=np.cross(e,td); ph=tang(td[None],D[0]-td); q=np.arctan2(ph@f,ph@e)+r.normal(0,.25,n); ring=tie+(np.cos(q)[:,None]*e+np.sin(q)[:,None]*f)*.0085*np.sqrt(r.uniform(.5,1.2,n))[:,None]-td*.004
        g=step(.34,.05,a)[...,None]; P=P*(1-g)+ring*g; hit=np.argmax(a<.075,0); hit[hit==0]=len(a)-1
        for c in range(n): P[hit[c]:,c]=ring[c]
        for _ in range(2): P[1:-1]=.25*P[:-2]+.5*P[1:-1]+.25*P[2:]
        O,L=G.respace(P,K,to=to)
        if locks:
            c0=d[np.random.default_rng(seed).choice(n,min(locks,n),replace=False)]; t,own=cKDTree(c0).query(d); idx=cKDTree(d).query(c0)[1]; k=(clump*step(0.02,.55,np.linspace(0,1,K))*np.exp(-(t[:,None]/.30)**2))[...,None]; O=O+(O[idx[own]]-O)*k; O=O+unit(O-h.c)*(np.random.default_rng(seed+1).normal(0,.0012*lo,len(c0))[own][:,None]*np.sin(np.linspace(0,np.pi,K)))[...,None]
        return O,L
    def shine(O):
        """light and dark drawn into the strips: a soft band where the crown bends, and bundles that run together at the tie"""
        dd=unit(O-h.c); az,el=angles(dd); z=dd[...,2]; b=np.exp(-((el-43-6*G.noise(dd,12,9.)-2.5*G.noise(dd,13,30.))/12.)**2)*(.45+.55*step(-.8,.0,z))+.35*np.exp(-((el-12-5*G.noise(dd,14,9.))/9.)**2)*step(.1,-.4,z); return (1+.78*st["gloss"]*b)*(1+.26*bundle(dd))
    S=st["strips"]; t=lambda K:np.linspace(0,1,K); dark_tie=lambda K:1-.45*step(.86,1.,t(K))
    def width(w,K,root=.55,end=.38): x=t(K); return w[:,None]*(root+(1-root)*step(0,.30,x))*(1-(1-end)*step(.55,1,x))
    def put(n,lo_,hi_,lift,kind,w,shade,K,where="cut",vol=1.,front=None,v=(0,.62),locks=0,seed=0,to=None,both=False,roll=.11,bend=.35,rg=.85):
        d=G.roots(n,lo_,hi_,front); n=len(d); O,L=lay(d,r.uniform(*lift,n),K,vol,to=to,locks=locks,seed=seed); s0=hue(r,n,K,shade,.15); ao=(rg+(1-rg)*step(0,.25,t(K)))*dark_tie(K) if to is None else np.ones(K)
        G.strips(O,unit(O-h.c),width(r.uniform(*w,n),K,end=.38 if to is None else .5),kind,v=v,shade=s0*ao[None,:,None]*shine(O)[...,None],where=where,both=both,roll=r.normal(0,roll,n),bend=bend); return n
    hr=st["hairline_depth"]; fr=lambda k:.25+.75*step(-.1,.5,k[:,2])
    if S["inner"]: put(S["inner"],.004,.3,(.0010,.0030),"dense",(.018,.028),.62,13,locks=0,vol=.97)
    put(S["mid"],.002,.3,(.0028,.0058),"dense",(.010,.018),.78,12,locks=60,seed=21); put(S["outer"],.004,.3,(.0048,.0088),"medium",(.009,.017),1.02,14,locks=70,seed=33,vol=1.05,both=True,rg=.70)
    if S["part"] and st["sweep"]>0:
        n=S["part"]; z=r.uniform(-.25,1.,n); el=np.radians(38+(100-38)*r.random(n)); d=unit(np.stack([px*np.clip((np.cos(el)+.2)/.8,0,1)+r.choice([-1,1],n)*r.uniform(.006,.045,n)+.012*np.sin(el*9),np.sin(el),np.cos(el)],-1)); d=d[line(d)>.002]; n=len(d); O,L=lay(d,r.uniform(.003,.008,n),14); G.strips(O,unit(O-h.c),width(r.uniform(.008,.014,n),14,root=.7),"medium",v=(0,.62),shade=hue(r,n,14,.92,.12)*(dark_tie(14)*(.8+.2*step(0,.2,t(14))))[None,:,None]*shine(O)[...,None],roll=r.normal(0,.08,n),both=True)
    # a dark hull under the strips: nobody sees sky or skin between them
    gx,gy=np.meshgrid(np.arange(-24,25),np.arange(-24,25)); rr=np.maximum(np.abs(gx),np.abs(gy))/24.*2.45; aa=np.arctan2(gy,gx); top=unit(np.array([0,.90,-.43])); e1=np.array([1.,0,0]); e2=np.cross(top,e1); D=np.cos(rr)[...,None]*top+np.sin(rr)[...,None]*(np.cos(aa)[...,None]*e1+np.sin(aa)[...,None]*e2); ld=line(D); pd=np.abs(D[...,0]-px*step(-.2,.6,D[...,2]))*R0+.05*(1-step(-.2,.3,D[...,2])); sd=ld
    a=np.arccos(np.clip(D@td,-1,1)); vv=st["volume"]*np.exp(-(np.arccos(np.clip(D@crown,-1,1))/.80)**2)+.0045*lo*step(.2,.8,D[...,2])*step(0,.4,D[...,1]); near=step(.80,.16,a); ro=np.where((angles(D)[1]>-20)|(np.abs(angles(D)[0])<100),h.at(h.Rin,D)+(h.at(h.Rover,D)-h.at(h.Rin,D))*step(.006,.035,ld),h.at(h.Rin,D)); up=(.92*vv+.0008+G.noise(D,7,7.)*.0025*lo+G.noise(D,8,16.)*.0011+.0013*lo*bundle(D))*(1-np.exp(-np.maximum(sd,0)/.034))*step(.004,.058,pd)-.0004; rad=(ro+up)*(1-near)+near*np.minimum(tr-.004,ro+up+.008); P=h.c+D*rad[...,None]; ok=ld>.010; n0=len(P); g=np.arange(P[...,0].size).reshape(gx.shape); q=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); q=q[ok.reshape(-1)[q].all(1)]; F=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); Pf=P.reshape(-1,3); fn=np.cross(Pf[F[:,1]]-Pf[F[:,0]],Pf[F[:,2]]-Pf[F[:,0]]); F=np.where((fn*D.reshape(-1,3)[F[:,0]]).sum(1)[:,None]<0,F[:,::-1],F); e=unit(np.cross(td,[1.,0,0])); f=np.cross(e,td); pq=np.arctan2(D@f,D@e); s0=G.S["solid"][0]; tri=np.abs((pq*9/np.pi)%2-1); U=np.stack([s0[0]+(s0[1]-s0[0])*(.12+.76*tri),s0[2]+(s0[3]-s0[2])*(.60-.4*a/np.pi)],-1); tg=unit(np.cross(td,D)); Nn=D.reshape(-1,3); m=len(Pf); G.out["cut"].append(dict(P=Pf,N=Nn,T=np.c_[tg.reshape(-1,3),np.ones(m)],U=U.reshape(-1,2),C=np.full((m,3),.76),J=np.tile([h.bone,0,0,0],(m,1)),W=np.tile([1.,0,0,0],(m,1)),F=F)); G.tri+=len(F)
    # the edge: thin strips, then short fine hairs that lie back
    put(S["edge"],-.001,hr*.9,(.0012,.0060),"medium",(.0055,.0105),.95,12,locks=0,rg=.95); put(S["edge"]//2,-.002,hr*.7,(.0015,.0070),"sparse",(.007,.013),1.,12,where="soft",rg=1.)
    for n,q in ((S["baby"]*2//3,(-.0045,.005)),(S["baby"]//3,(-.001,.012))):
        d=G.roots(n,*q); n=len(d); O,L=lay(d,r.uniform(.0004,.0022,n),4,.25,to=r.uniform(.009,.030,n)); G.strips(O,unit(O-h.c),width(r.uniform(.007,.013,n),4,root=.8,end=.7),"short",v=(0,1),shade=hue(r,n,4,1.),where="soft",roll=r.normal(0,.2,n),tilt=.05)
    n=S["nape"]; d=G.roots(n,-.007,.012,front=lambda k:(np.abs(angles(k)[0])>112)*1.); n=len(d)   # uneven short hairs at the nape: some lie towards the tie, some hang
    q=r.uniform(.05,.95,n)[:,None]; wild=r.normal(0,.40,(n,3)); nap=lambda e:unit(tang(e,td-e))*q+np.array([0,-1.,0])*(1-q)+wild*np.array([1,.3,.2]); l0=r.uniform(.0008,.0045,n); P=hang(G,d,nap,lambda a,e:l0*(1-np.exp(-a/.008)),12,.0036,keep=.6); O,_=G.respace(P,6,to=r.uniform(.011,.036,n)); u=np.linspace(0,1,6); G.strips(O,unit(O-h.c),r.uniform(.006,.011,n)[:,None]*(1-.4*u),"short",v=(0,1),shade=hue(r,n,6,1.05,.18),where="soft",roll=r.normal(0,.25,n),tilt=.08)
    n=st["flyaways"]
    for m_,fr_,to in((n//2,0.,None),(n-n//2,.007,1)):
        d=G.roots(m_,.006,.3); m_=len(d); O,L=lay(d,r.uniform(.007,.0125,m_)*lo**.5,24,1.05,to=None if to is None else r.uniform(.07,.17,m_),calm=.25,free=fr_*r.random(m_)); O=gaussian_filter1d(O,1.6,axis=1,mode="nearest"); G.strips(O,unit(O-h.c),r.uniform(.008,.017,m_)[:,None],"single",v=(.05,.8 if to is None else 1.),shade=hue(r,m_,24,1.05),where="soft",both=True,roll=r.normal(0,.5,m_),cols=2)
    # ---- the tail
    if side:   # lies over the shoulder and falls in front of it
        n0=h.c+np.array([0,-2.6*R0,-.45*R0]); w=lambda x,y,z:np.array([h.c[0]+side*x*R0,y,z]); x2=1.12; zt=n0[2]+.022; yt=cloth.top[cloth.ix(w(x2,0,zt),0),cloth.ix(w(x2,0,zt),2)]+.014
        yt=min(yt,h.earlow-.03); pts=[tie,tie+td*.012+np.array([side*.010,-.012,0]),w(.70,h.earlow-.030,tie[2]+.020),w(1.0,yt+.010,zt-.030),w(x2,yt,zt)]; y=yt; z=zt
        for k in range(12): y-=.030 if k else .012; z=max(z+.004,cloth.front[cloth.ix(w(x2,y,z),0),cloth.ix(w(x2,y,z),1)]+.012); pts.append(w(x2+.10*np.sin(k*.5),y,min(z,zt+.14)))
        pts=np.array(pts)
    else:
        dirs=[unit(tail[k+1]-tail[k]) for k in range(len(tail)-1)] or [unit(np.array([0,-1.,-.18]))]; pts=[tie]+tail[1:]; ln=np.linalg.norm(np.diff(np.array(pts),axis=0),axis=1).sum() if len(pts)>1 else 0
        while ln<st["length"]*1.1: pts.append(pts[-1]+unit(dirs[-1]*np.array([1,1,.5])+np.array([0,-.25,0]))*.05); ln+=.05
        pts=np.array(pts)
    q=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; f0=np.linspace(0,min(q[-1],st["length"]*1.15),90); X=np.stack([np.interp(f0,q,pts[:,k]) for k in range(3)],-1)
    for _ in range(10): Y=np.r_[X[:1]*2-X[12:0:-1],X]; Y=gaussian_filter1d(Y,2.5,axis=0,mode="nearest")[12:]; Y[:4]=X[:4]; X=np.where((f0>.03)[:,None],cloth.push(Y,.010),Y)
    f0=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]
    if not side: X=X+td*(np.exp(-((f0-.028)/.030)**2)*.012*step(0,.02,f0))[:,None]
    TT=unit(np.gradient(X,axis=0)); A=[unit(tang(TT[0],np.array([0,0,1.])))]; [A.append(unit(tang(t_,A[-1]))) for t_ in TT[1:]]; A=np.array(A); BB=np.cross(TT,A); ipl=lambda Z,s_:np.stack([np.interp(s_,f0,Z[:,k]) for k in range(3)],-1); at=lambda s_:ipl(X,s_); frame=lambda s_:(unit(ipl(TT,s_)),unit(ipl(BB,s_)),unit(ipl(A,s_))); m=st["tail_locks"]; KT=17; fat=st["tail_width"]
    jt=[M.bind[i][:3,3] for i in tb[:3]]; js=[float(f0[np.argmin(np.linalg.norm(X-p,axis=1))]) for p in jt]; low=float(f0[np.argmax(X[:,1]<h.earlow-.045)]) if side else 0
    bend_=float(np.clip(f0[np.argmax(np.linalg.norm(np.gradient(gaussian_filter1d(TT,4,axis=0),axis=0),axis=1)*(f0>.045)*(f0<.16))],.055,.12))
    def lie(P,s_,m_): Q=cloth.push(P,m_); return np.where((s_>.035)[...,None],Q,P)
    def tbones(s_,P):
        n,K=s_.shape
        if side:   # head, a little of the first tail bone, then what the cloth under it does
            nb=len(M.names); T=np.zeros((n*K,nb)); C=cloth.weights(P); a=step(.015,low+.030,s_).reshape(-1); T[:,:C.shape[1]]+=C*a[:,None]; e=(.30*np.exp(-((s_-low*.6)/.035)**2)).reshape(-1)*(1-a) if tb else 0; T[:,h.bone]+=(1-a)-e
            if tb: T[:,tb[0]]+=e
            o=np.argsort(-T,1)[:,:4]; W=np.take_along_axis(T,o,1); return o.reshape(n,K,4),(W/W.sum(1,keepdims=True)).reshape(n,K,4)
        if not tb: return None
        J=np.zeros((n,K,4),int); W=np.zeros((n,K,4)); ids=[h.bone]+tb[:3]; b=step(-.004,.022,s_)
        a=[step(js[k]-.035,js[k]+.025,s_) for k in range(1,len(js))]; w=[1-b,b*(1-(a[0] if a else 0))]+[a[k]*(1-(a[k+1] if k+1<len(a) else 0)) for k in range(len(a))]
        for k,x in enumerate(w[:4]): J[...,k]=ids[k]; W[...,k]=x
        return J,W/W.sum(-1,keepdims=True)
    if side:
        a0=float(np.degrees(np.arctan2(.90*R0,h.earz[0]-.003-h.c[2])))   # the rear edge of the ear, degrees round the head
        def feed(a,dl,sj,K,off):
            """from the hairline behind the ear (a degrees round the head) down the neck into the tail, which it meets sj metres after the tie"""
            n=len(a); d=direction(side*a,line.height(side*a)+dl); p0=h.c+d*(h.at(h.Rin,d)+.0015)[:,None]; u=np.linspace(0,1,K)[None,:,None]; w=np.minimum(u/.62,1); sj=sj[:,None]; e_=sj+np.maximum(np.linspace(0,1,K)[None]-.62,0)*.24; p1=at(e_)+off; pj=at(sj)+off[:,:1]; m_=.5*(p0[:,None]+pj)+np.array([0,-.002,-.016]); b=(1-w)**2*p0[:,None]+2*w*(1-w)*m_+w*w*pj; P=np.where(u<.62,b,p1); P=gaussian_filter1d(P,1.1,axis=1,mode="nearest"); P[:,0]=p0
            e=unit(P-h.c); rr=np.linalg.norm(P-h.c,axis=-1); lo_=h.at(h.Rin,e)+.0018; P=np.where(((rr<lo_)&(P[...,1]>h.earlow-.06))[...,None],h.c+e*lo_[...,None],P); return P,np.minimum(np.linspace(0,1,K)[None]/.62,1)*sj+(e_-sj)
        n=9; K=11; a=np.linspace(a0+1,160,n); P,s_=feed(a,np.full(n,3.),.150-.095*np.linspace(0,1,n)**.8,K,np.zeros((n,K,3))); N=unit(P-(h.c+np.array([0,-2.*R0,-.3*R0]))); N[...,1]=0; N=unit(N); j=tbones(s_,P); sg=G.S["solid"][0]; g=np.arange(n*K).reshape(n,K); q=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); F=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); F=np.concatenate([F,F[:,::-1]]); U=np.stack(np.broadcast_arrays((sg[0]+(sg[1]-sg[0])*(.12+.76*np.abs((np.arange(n)/2.)%2-1)))[:,None],(sg[2]+(sg[3]-sg[2])*(.2+.35*np.linspace(0,1,K)))[None]),-1); tg=unit(np.gradient(P,axis=0)); tg=unit(tg-(tg*N).sum(-1,keepdims=True)*N)
        Nn=N.reshape(-1,3); G.out["cut"].append(dict(P=P.reshape(-1,3),N=Nn,T=np.c_[tg.reshape(-1,3),np.ones(n*K)],U=U.reshape(-1,2),C=np.full((n*K,3),.42),J=j[0].reshape(-1,4),W=j[1].reshape(-1,4),F=F)); G.tri+=len(F)
        # a dark web from the foremost strand to the skin of the neck: no light between neck, ear lobe and tail
        K=15; P,s_=feed(np.array([a0+1.]),np.array([3.]),np.array([.150]),K,np.zeros((1,K,3))); e=unit(P[0]-h.c); rr=np.linalg.norm(P[0]-h.c,axis=-1); Pn=h.c+e*np.minimum(rr-.001,h.at(h.Rin,e)-.002)[:,None]; q=Pn[:,1]<h.earlow-.055; Pn[q]=np.array([h.c[0],0,h.c[2]-.40*R0])*np.array([1,0,1])+(P[0][q]-np.array([h.c[0],0,h.c[2]-.40*R0]))*np.array([.70,1,.70]); w_=Pn-P[0]; wl=np.linalg.norm(w_,axis=1,keepdims=True); Pn=P[0]+w_*np.minimum(1,(.023-.006*np.linspace(0,1,K)[:,None])/np.maximum(wl,1e-6)); W0=P[0].copy(); W1=Pn.copy()
        P=P[0][:,None]+(Pn-P[0])[:,None]*np.linspace(-.25,1,4)[None,:,None]; s4=np.repeat(s_[0][:,None],4,1); N=np.broadcast_to(unit(np.array([side*.8,.1,.5])),P.shape); g=np.arange(K*4).reshape(K,4); q=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); F=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); F=np.concatenate([F,F[:,::-1]]); U=np.stack(np.broadcast_arrays((sg[0]+(sg[1]-sg[0])*np.linspace(.2,.8,4))[None],(sg[2]+(sg[3]-sg[2])*np.linspace(.2,.55,K))[:,None]),-1); tg=np.broadcast_to(unit(np.cross(np.array([0,1.,0]),N[0,0])),P.shape); j=tbones(s4,P)
        G.out["cut"].append(dict(P=P.reshape(-1,3),N=N.reshape(-1,3),T=np.c_[tg.reshape(-1,3),np.ones(K*4)],U=U.reshape(-1,2),C=np.full((K*4,3),.30),J=j[0].reshape(-1,4),W=j[1].reshape(-1,4),F=F)); G.tri+=len(F)
        n=9; tt=np.linspace(.1,1.05,n)[:,None,None]+r.normal(0,.10,(n,1,1))*np.linspace(0,1,K)[None,:,None]; P=W0[None]+(W1-W0)[None]*tt+np.array([side*.0016,0,.0012])+r.normal(0,.0016,(n,1,3))*np.linspace(.2,1,K)[None,:,None]; P=gaussian_filter1d(P,1.2,axis=1,mode="nearest"); u=np.linspace(0,1,K); N=np.broadcast_to(unit(np.array([side*.8,.1,.5])),P.shape); G.strips(P,N,r.uniform(.006,.011,n)[:,None]*(.6+.4*step(0,.3,u))*(1-.6*step(.5,1,u)),"sparse",v=(0,r.uniform(.8,1.,n)),shade=hue(r,n,K,.80,.16),where="soft",both=True,roll=r.normal(0,.3,n),bones=tbones(np.repeat(s_,n,0),P),round_=.6)
        n=22; K=13; a=np.linspace(a0+2,162,n)+r.normal(0,1.,n); P,s_=feed(a,r.uniform(3,13,n),.155-.095*np.clip((a-a0)/(162-a0),0,1)**.8+r.normal(0,.008,n),K,r.normal(0,.0045,(n,1,3))*np.ones((1,K,1))); N=unit(P-(h.c+np.array([0,-2.*R0,-.3*R0]))); P=P+N*(r.uniform(.0008,.0045,(n,1,1))*step(.1,.5,np.linspace(0,1,K))[None,:,None]); j=tbones(s_,P); u=np.linspace(0,1,K); k=n*3//4
        for ix,kd,wh in((np.arange(0,n,2),"medium","cut"),(np.arange(1,n,2),"sparse","soft")): G.strips(P[ix],N[ix],r.uniform(.006,.012,len(ix))[:,None]*(.6+.4*step(0,.3,u))*(1-.5*step(.6,1,u)),kd,v=(0,.95),shade=hue(r,len(ix),K,.72,.20)*(.55+.45*step(.10,.75,u))[None,:,None],both=True,where=wh,roll=r.normal(0,.2,len(ix)),bones=(j[0][ix],j[1][ix]),round_=.6)
    # a dark core, so that no light falls through the tail in hard dots
    u=np.linspace(0,1,15); c=at(u*st["length"]*.72); T,sd,fw=frame(u*st["length"]*.72); a_=np.linspace(0,TAU,11)[:-1]; a_=np.r_[a_,a_[0]]; rd=((.0055+.0080*step(0,.35,u)*lo**.3)*(1-step(.45,1,u))+.0004)*fat; N=np.cos(a_)[None,:,None]*sd[:,None]+np.sin(a_)[None,:,None]*fw[:,None]; P=c[:,None]+N*rd[:,None,None]; sc=np.repeat((u*st["length"]*.72)[:,None],11,1); P=lie(P,sc,.001); j=tbones(sc,P)
    sg=G.S["solid"][0]; U=np.stack(np.broadcast_arrays(sg[0]+(sg[1]-sg[0])*(.2+.6*np.abs(np.linspace(-1,1,11)))[None],(sg[2]+(sg[3]-sg[2])*(.3+.35*u))[:,None]),-1); g=np.arange(165).reshape(15,11); q=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); F=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); Pf=P.reshape(-1,3); fn=np.cross(Pf[F[:,1]]-Pf[F[:,0]],Pf[F[:,2]]-Pf[F[:,0]])
    if (fn*N.reshape(-1,3)[F[:,0]]).sum()<0: F=F[:,::-1]
    tg=np.broadcast_to(unit(np.cross(T[:,None],N)),P.shape).reshape(-1,3); J=j[0].reshape(-1,4) if j else np.tile([h.bone,0,0,0],(165,1)); W=j[1].reshape(-1,4) if j else np.tile([1.,0,0,0],(165,1)); G.out["cut"].append(dict(P=Pf,N=N.reshape(-1,3),T=np.c_[tg,np.ones(165)],U=U.reshape(-1,2),C=np.full((165,3),.55),J=J,W=W,F=F)); G.tri+=len(F)
    for k in range(m):
        core=k<m*.3; ang=k*2.39996+r.normal(0,.3); rr=(r.uniform(.05,.45) if core else r.uniform(.70,1.45)); Lk=st["length"]*(r.uniform(.88,1.06) if core else r.uniform(.55,1.03)); nc=9 if core else 8; u=np.linspace(0,1,KT)[None]; s_=u*Lk*r.uniform(.94,1.04,(nc,1)); c=at(s_); T,sd,fw=frame(s_)
        body=.0075+(.0125*step(0,.30,u)*lo**.3-.0035*step(.55,1.,u))*fat; w1=ang+1.3*np.sin(u*4+k)*st["curl"]; off=(np.cos(w1)[...,None]*sd*1.12+np.sin(w1)[...,None]*fw*.85)*(rr*body)[...,None]; cu=st["curl"]*.017*step(.10,.7,u); p1,p2=r.uniform(0,TAU,2); fq=r.uniform(1.0,1.7)
        off=off+sd*(cu*np.sin(u*fq*TAU+p1)+.012*lo*r.normal()*u**2)[...,None]+fw*(cu*.7*np.sin(u*fq*TAU+p2))[...,None]; la=r.uniform(0,TAU,(nc,1)); lr=r.uniform(.0008,.0040,(nc,1))*(1+.9*u**2); own=(np.cos(la)[...,None]*sd+np.sin(la)[...,None]*fw)*(lr*step(0,.2,u))[...,None]
        P=lie(c+off+own,s_,.004+r.uniform(0,.004)+.004*(1-u)*(not core)); P=lie(gaussian_filter1d(P,1.,axis=1,mode="nearest"),s_,.002); ax=c+.005*unit(h.c+np.array([0,-2.8*R0,-.3*R0])-c); N=unit(P-ax); N=unit(N+unit(c-h.c-np.array([0,-2.8*R0,-.3*R0]))*(.95*step(.04,.11,s_))[...,None]) if side else N; kind="dense" if core else "medium"; w=r.uniform(.009,.0155,(nc,1))*(.55+.45*step(0,.18,u))*(1-.5*step(.5,1,u))
        sh=hue(r,nc,KT,(.68 if core else 1.0)*np.exp(r.normal(0,.15)),.07)*(1-.40*np.exp(-u/.05))[...,None]; half=nc*3//5 if core else nc//3
        sh=sh*(1+st["gloss"]*(.52*np.exp(-((s_-bend_-r.normal(0,.007,(nc,1)))/.026)**2)+.30*np.exp(-((s_-bend_-.135-r.normal(0,.010,(nc,1)))/.030)**2)))[...,None]
        for a_,b_,kd in((0,half,"dense"),(nc if core else nc-2,nc,"sparse"),(half,nc-(0 if core else 2),kind if core else "medium")):
            if b_<=a_: continue
            j,wt=tbones(s_[a_:b_],P[a_:b_]) or (None,None); G.strips(P[a_:b_],N[a_:b_],w[a_:b_],kd,v=(.32,1.),shade=sh[a_:b_]*np.ones((b_-a_,KT,3)),both=True,roll=r.normal(0,.35,b_-a_),bones=(j,wt) if j is not None else None,round_=.72)
    n=26; u=np.linspace(0,1,KT)[None]; s_=u*st["length"]*r.uniform(.40,1.05,(n,1)); c=at(s_); T,sd,fw=frame(s_); a_=r.uniform(0,TAU,(n,1))+r.normal(0,1.,(n,1))*u; P=c+(np.cos(a_)[...,None]*sd+np.sin(a_)[...,None]*fw)*(.006+.012*step(0,.35,u)+.030*r.random((n,1))**1.5*u**1.6)[...,None]+sd*(r.normal(0,.006,(n,1))*np.sin(u*r.uniform(3,9,(n,1))+a_*3)*step(0,.5,u))[...,None]
    P=lie(P,s_,.007); P=lie(gaussian_filter1d(P,1.,axis=1,mode="nearest"),s_,.004); G.strips(P,unit(P-c+1e-6),.012*np.ones((n,KT)),"single",v=(.1,1.),shade=hue(r,n,KT,1.05),where="soft",both=True,cols=2,roll=r.normal(0,.8,n),bones=tbones(s_,P),round_=.7)
    # ---- locks that slipped out: temples, before the ear, nape
    def fall(az0,el0,length,fwd,n,w,wave,lift=.004,shade=.92,kind="lock"):
        el0+=6; length=(length+.008)*r.uniform(.78,1.08,n)[:,None]; d=direction(az0+r.normal(0,1.6,n),el0+r.normal(0,1.6,n)); sg=np.sign(az0)
        def fl(d,i): g=np.zeros_like(d); g[:,1]=-1; g[:,2]=fwd*np.cos(i*.13+.2); g[:,0]=sg*.15; return tang(d,g)
        D=G.walk(d,fl,40,length/R0/46); m_=len(D); x=np.linspace(0,1,m_)[:,None]; ro_=h.at(h.Rin,D); ro_=gaussian_filter1d(np.maximum(ro_,gaussian_filter1d(ro_,8,axis=0,mode="nearest")),5,axis=0,mode="nearest"); p=r.uniform(0,TAU); up=lift*(np.sin(np.pi*np.clip(x*1.1,0,1))**.8+.25)*step(.02,.22,x)+.0006*(1+.5*np.sin(x*5+p))*np.exp(r.normal(0,.12,n)); P=h.c+D*(ro_+up)[...,None]
        O,L=G.respace(P,16); u=np.linspace(0,1,16); N=unit(O-h.c); B=unit(np.cross(np.gradient(O,axis=1),N)); O=O+B*(wave*np.sin(u*TAU*r.uniform(.6,.9)+p)*step(0,.4,u)+.55*wave*np.sin(u*r.uniform(3,8,(n,1))+r.uniform(0,TAU,(n,1)))*u)[...,None]; G.strips(O,N,(w*np.exp(r.normal(0,.2,n)))[:,None]*(.65+.35*step(0,.3,u))*(1-.55*step(.5,1,u)),kind,v=(0,1.),shade=hue(r,n,16,shade),where="soft",both=True,roll=r.normal(0,.45,n),bend=.5,round_=.55)
    def frame_lock(sg,az0,az1,az2,length,n,w,out,wave,p):
        """from the front corner of the hairline over the temple, a little off the cheek, to jaw or chin"""
        u=np.linspace(0,1,40)[:,None]; e0=float(line.height(np.array([sg*az0]))[0])+9; ln=length*r.uniform(.80,1.03,n); a0=az0+r.normal(0,1.5,n); fan=r.normal(0,1.,n); az=a0+(az1-az0)*step(0,.45,u)+(az2-az1)*step(.45,1,u)+fan*(2.4-1.3*u)+np.degrees(wave/.085)*np.sin(u*TAU*.85+p)*step(.1,.5,u); y0=h.R0*np.sin(np.radians(e0)); y=y0-ln*u*(.55+.42*u); el=np.full(y.shape,e0)
        for _ in range(8): el=.5*el+.5*np.degrees(np.arcsin(np.clip(y/h.at(h.Rin,direction(sg*az,el)),-.96,.96)))
        rho=gaussian_filter1d(np.abs(y/np.tan(np.radians(np.where(np.abs(el)<4,4,el)))) if 0 else h.at(h.Rin,direction(sg*az,el))*np.cos(np.radians(el)),3,axis=0,mode="nearest")
        for k_ in range(1,40): rho[k_]=np.maximum(rho[k_],rho[k_-1]-.0009)
        rho=gaussian_filter1d(rho,2,axis=0,mode="nearest")+out*(np.sin(np.pi*np.clip(u*.92,0,1))**.7)*step(.12,.42,u)*np.exp(r.normal(0,.15,n))+.0010+.004*u*r.random(n); a_=np.radians(sg*az); O,L=G.respace(h.c+np.stack([rho*np.sin(a_),y,rho*np.cos(a_)],-1),17); t_=np.linspace(0,1,17); ws=r.integers(0,max(n//3,2),n); c0=O.mean(0,keepdims=True); cw=np.stack([O[ws==w_].mean(0) if (ws==w_).any() else c0[0] for w_ in range(ws.max()+1)]); sp=r.normal(0,1.,len(cw)); sp=(sp-sp.mean())*.0048; O=O+(cw[ws]-O)*(.70*step(.30,.90,t_))[None,:,None]; N=unit(O-h.c); O=O+unit(np.cross(np.gradient(O,axis=1),N))*(sp[ws][:,None]*step(.35,1.,t_)+r.normal(0,.0012,(n,1))*step(.5,1.,t_)*np.sin(6*t_+ws[:,None]))[...,None]; wd=w*np.exp(r.normal(0,.15,n))[:,None]*(.6+.4*step(0,.25,t_))*(1-.72*step(.35,1,t_)); q=max(n//4,1); sh=hue(r,n,17,1.0,.12)*(.86+.14*step(0,.3,t_))[None,:,None]
        G.strips(O[:q],N[:q],wd[:q],"medium",v=(.06,1.),shade=sh[:q],both=True,roll=r.normal(0,.35,q),bend=.6,round_=.55); G.strips(O[q:],N[q:],wd[q:]*.8,"lock",v=(0,1.),shade=sh[q:],where="soft",both=True,roll=r.normal(0,.5,n-q),bend=.6,round_=.55)
    fl=st["framing"]
    for sg,L_ in((1,((46,65,61,1.0,10,.0086,.0080,.0045,.3),(60,74,72,.80,6,.0070,.0055,.0040,2.),(41,59,57,.88,3,.0050,.0095,.0050,4.))),(-1,((50,68,66,.86,9,.0082,.0050,.0050,1.2),(43,62,57,1.05,8,.0074,.0060,.0045,3.4)))):
        for a in L_[:3 if st["slipped"]>2 else 1]:
            if fl>0: frame_lock(sg,a[0],a[1],a[2],a[3]*fl,*a[4:])
    k=st["slipped"]
    for sg in(1,-1):
        H_=lambda a:float(line.height(np.array([sg*a]))[0]); f=1.15 if sg>0 else .9
        if k>0 and fl<=0: fall(sg*58,H_(58)+3,.112*f,.22,6,.0062,.0060,.0035)
        if k>1: fall(sg*72,H_(72)+3,.070*f,.05,3,.0055,.005,.002)
        if k>2 and fl<=0: fall(sg*52,H_(52)+3,.080*f,.15,2,.0070,.005,.005,kind="single")
        if k>3: fall(sg*128,H_(128)+3,.036,-.1,2,.0050,.004,.003)
        if k>4: fall(sg*(158 if sg==side else 146),H_(155)+4,.060 if sg==side else .078,.0,3,.0060,.006,.004)
    if k>4: fall(-(side or 1)*172,H_(172)+5,.066,.0,3,.0055,.007,.005)
    # ---- the band: a small ring of cloth, drawn with a dense strip
    a_=np.linspace(0,TAU,25); ax=unit(X[6]-X[0]); e=unit(np.cross(ax,[1.,0,0])); f=np.cross(e,ax); mid=X[2]; tube=np.linspace(0,TAU,7); ring=e*np.cos(a_)[:,None]+f*np.sin(a_)[:,None]; P=mid+ring[:,None]*(.0118+.0030*np.cos(tube)*(1+.12*np.sin(a_*9)[:,None]))[...,None]+ax*(.0042*np.sin(tube)+.0008*np.sin(a_*7)[:,None])[...,None]; N=unit(P-(mid+ring[:,None]*.0118))
    sg=G.S["solid"][0]; U=np.stack([np.full((25,7),(sg[0]+sg[1])/2)+np.linspace(-.006,.006,7),np.broadcast_to(np.linspace(.2,.5,25)[:,None],(25,7))],-1); g=np.arange(175).reshape(25,7); q=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); F=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); Pf=P.reshape(-1,3); fn=np.cross(Pf[F[:,1]]-Pf[F[:,0]],Pf[F[:,2]]-Pf[F[:,0]])
    if (fn*N.reshape(-1,3)[F[:,0]]).sum()<0: F=F[:,::-1]
    tg=np.broadcast_to(unit(np.cross(ax,ring))[:,None],P.shape); G.out["cut"].append(dict(P=Pf,N=N.reshape(-1,3),T=np.c_[tg.reshape(-1,3),np.ones(175)],U=U.reshape(-1,2),C=np.tile(np.minimum(lin(st["band_color"])/lin(st["color"]),2),(175,1)),J=np.tile([h.bone,0,0,0],(175,1)),W=np.tile([1.,0,0,0],(175,1)),F=F)); G.tri+=len(F)
def hang(G,d,comb,lift,n,ds,keep=.80,weight=1.,tuck=0.,wide=False):
    """hair that is not tied: combed over the skull, then it hangs. (n+1, cards, 3) points; comb(d) gives the direction, lift(s, d) the height above the scalp"""
    h=G.h; Rs=h.Rwide if wide else h.Rover; p=h.c+d*(h.at(h.Rin,d)+.0006)[:,None]; v=unit(tang(d,comb(d))+d*.35); P=[p]; s_=0.
    for i in range(n):
        q=p-h.c; r=np.linalg.norm(q,axis=1); e=q/r[:,None]; R=h.at(Rs,e); want=lift(s_,e); on=1-step(.001,.012,r-R-want); down=np.array([0,-1.,0])*weight; t=unit(tang(e,comb(e)))*on[:,None]+down*(1-on)[:,None]-e*np.array([1.,0,1.])*tuck*step(.6,1,i/n); v=unit(keep*v+(1-keep)*t); p=p+v*ds; s_+=ds; q=p-h.c; r=np.linalg.norm(q,axis=1); e=q/r[:,None]; R=h.at(Rs,e)+lift(s_,e); p=h.c+e*np.maximum(r,R)[:,None]; P.append(p)
    P=np.stack(P)
    for _ in range(3): P[1:-1]=.25*P[:-2]+.5*P[1:-1]+.25*P[2:]
    return P
def bob(G,M,st):
    """parted, hangs to the chin; length = metres below the upper edge of the ear"""
    h,r,line=G.h,G.r,G.line; S=st["strips"]; px=st["parting"]; lo=st["looseness"]; t=lambda K:np.linspace(0,1,K); end=h.ear[1]-st["length"]
    def comb(d):
        x=d[:,0]-px*step(-.3,.6,d[:,2]); f=step(-.50,.05,d[:,2]); s_=np.tanh(x/.035)*f+np.clip(d[:,0]/.45,-1,1)*(1-f); top=step(.05,.75,d[:,1]); wig=G.noise(d,3,5.)*.13+G.noise(d,4,11.)*.10; back=-.85*step(.2,.9,d[:,2])-1.0*top*step(.35,-.4,d[:,2])
        g=np.stack([s_*(.25+top),-1.1+.55*top,back],-1); g=tang(d,g); return g+np.cross(d,g)*wig[:,None]
    def grow(lo_,hi_,n,lift,w,kind,shade,K,where="cut",both=True,roll=.16,v=(0,1.),locks=0,seed=1,front=None,rg=.8,free=0.):
        d=G.roots(n,lo_,hi_,front); n=len(d); l0=r.uniform(*lift,n); vol=st["volume"]
        def up(s_,e): return (l0+vol*np.exp(-(np.arccos(np.clip(e[:,1],-1,1))/.95)**2)+(G.noise(e,7,7.)*.0025+.001)*lo+free*s_*r.random(n)*.1)*(1-np.exp(-s_/.020))
        P=hang(G,d,comb,up,84,.0036,tuck=st["tuck"],wide=True); y=end+.010*G.noise(unit(P[-1]-h.c),6,3.)+r.normal(0,.009,n)+.016*np.clip(unit(P[-1]-h.c)[:,2],-1,1)*-1.; L=np.r_[np.zeros((1,n)),np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=-1),0)]; below=P[...,1]<y; k=np.where(below.any(0),below.argmax(0),len(P)-1); to=L[k,np.arange(n)]*(1-.10*r.random(n)**2); O,_=G.respace(P,K,to=to); u=t(K)
        if locks:
            c0=np.random.default_rng(seed).choice(n,min(locks,n),replace=False); z=np.c_[O[:,K//2]]; dd,own=cKDTree(z[c0]).query(z); kk=(st["clump"]*step(.05,.9,u)*np.exp(-(dd[:,None]/.022)**2))[...,None]; O=O+(O[c0][own]-O)*kk
        cu=st["curl"]*.006*step(.3,1,u); f=r.uniform(.6,1.4,(n,1)); N=unit(O-(h.c+(O-h.c)*np.array([0,1.,0])*.75)); B=unit(np.cross(np.gradient(O,axis=1),N)); a=r.uniform(0,TAU,(n,1)); O=O+(B*np.sin(u*f*TAU+a)[...,None]+N*(.5*np.cos(u*f*TAU+a))[...,None])*cu[None,:,None]
        dd=unit(O-h.c); az,el=angles(dd); sh=1+.34*st["gloss"]*np.exp(-((el-42-7*G.noise(dd,12,9.))/9.5)**2); ww=r.uniform(*w,n)[:,None]*(.6+.4*step(0,.25,u))*(1-.45*step(.72,1,u))
        G.strips(O,N,ww,kind,v=v,shade=hue(r,n,K,shade,.14)*(rg+(1-rg)*step(0,.2,u))[None,:,None]*sh[...,None],where=where,both=both,roll=r.normal(0,roll,n),round_=.6); return n
    grow(.004,.3,S["mid"],(.0015,.0050),(.012,.020),"dense",.76,15,locks=50); grow(.004,.3,S["outer"],(.0045,.0085),(.010,.018),"medium",1.02,16,locks=60,seed=5); grow(-.001,.014,S["edge"],(.001,.0045),(.006,.011),"medium",.96,14,both=False,rg=.95)
    grow(.004,.3,st["flyaways"],(.007,.013),(.010,.017),"single",1.05,18,where="soft",roll=.6,free=.4); G.fuzz(comb,S["baby"])
def short_back(G,M,st):
    """length = metres on the top; the sides are shorter: sides = share of it"""
    h,r,line=G.h,G.r,G.line; S=st["strips"]; lo=st["looseness"]; t=lambda K:np.linspace(0,1,K)
    def comb(d):
        x=d[:,0]-st["parting"]*step(-.2,.6,d[:,2]); top=step(.35,.80,d[:,1]); wig=G.noise(d,3,4.)*.28*lo+G.noise(d,4,10.)*.22*lo; side=(st["sweep"]+.22*np.tanh(x/.3))*top; fr=step(.42,.78,d[:,2])*step(-.1,.25,d[:,1]); g=np.stack([side,-1.*(1-top)*(1-fr),-1.05*np.maximum(top,fr)-.62*(1-top)*step(-.75,.1,d[:,2])],-1); g=tang(d,g); return g+np.cross(d,g)*wig[:,None]
    def grow(lo_,hi_,n,lift,w,kind,shade,K,where="cut",both=False,roll=.22,front=None,stretch=1.):
        d=G.roots(n,lo_,hi_,front); n=len(d); top=step(.15,.75,d[:,1]); q=line(d); L=st["length"]*(st["sides"]+(1-st["sides"])*top)*r.uniform(.70,1.08,n)*stretch*(.45+.55*step(0,.022,q)); l0=r.uniform(*lift,n)*(.35+.65*top); rim=.25+.75*step(0,.030,q); l0=l0*(.4+.6*rim); vol=st["volume"]*top*(.5+.7*step(-.2,.7,d[:,2]))*rim
        def up(s_,e): f=np.clip(s_/L,0,1); return (l0+vol)*np.sin(np.pi*np.minimum(f*1.15,1)*.62)+.0004+f*.0015
        P=hang(G,d,comb,up,30,st["length"]*1.15/30,keep=.70,weight=.4); O,_=G.respace(P,K,to=L); u=t(K); N=unit(O-h.c)
        c0=np.random.default_rng(int(1e3*lift[1])).choice(n,max(n//5,1),replace=False); dd,own=cKDTree(O[c0,K//2]).query(O[:,K//2]); O=O+(O[c0][own]-O)*(st["clump"]*step(.15,1,u)*np.exp(-(dd[:,None]/.010)**2))[...,None]
        ww=r.uniform(*w,n)[:,None]*(.7+.3*step(0,.3,u))*(1-.5*step(.5,1,u)); az,el=angles(N); sh=1+.28*st["gloss"]*np.exp(-((el-48-8*G.noise(N,12,9.))/11)**2)
        G.strips(O,N,ww,kind,v=(r.uniform(0,.12,n),1.),shade=hue(r,n,K,shade,.13)*(.72+.28*step(0,.5,u))[None,:,None]*sh[...,None],where=where,both=both,roll=r.normal(0,roll,n),round_=.62); return n
    grow(.003,.3,S["inner"],(.0006,.0020),(.010,.017),"dense",.66,6); grow(.002,.3,S["mid"],(.0018,.0050),(.006,.0115),"dense",.86,7); grow(.002,.3,S["outer"],(.0035,.0085),(.005,.010),"medium",1.04,8,both=True)
    grow(-.001,.012,S["edge"],(.0005,.0035),(.005,.009),"medium",.98,6); grow(.002,.3,st["flyaways"],(.006,.012),(.008,.014),"single",1.05,8,where="soft",both=True,roll=.6,stretch=1.15); G.fuzz(comb,S["baby"])
STYLES=dict(loose_tail=loose_tail,bob=bob,short_back=short_back)
# ------------------------------------------------------------------ the scalp in the skin picture
def paint(M,h,G,st):
    p=h.prim; mt=M.j["materials"][p["material"]]; tx=mt.get("pbrMetallicRoughness",{}).get("baseColorTexture")
    if not tx or "TEXCOORD_0" not in p["attributes"]: print("skin has no picture: scalp not painted"); return
    im=M.j["textures"][tx["index"]]["source"]; I=np.asarray(M.image(im).convert("RGB")).astype(np.float32)/255; H,W=I.shape[:2]; f=2 if W>2100 else 1; h2,w2=H//f,W//f; U=M.acc(p["attributes"]["TEXCOORD_0"]).astype(float)*[w2,h2]-.5; T=h.T; V=h.V
    d=unit(V-h.c); q=G.line(d); k=(q[T]>-.035).any(1)&(V[T][:,:,1].min(1)>h.earlow-.05); occ=Image.new("L",(w2,h2)); from PIL import ImageDraw; dr=ImageDraw.Draw(occ); [dr.polygon([tuple(x) for x in t_],fill=255) for t_ in U[T[~k]].tolist()]; occ=np.asarray(occ)>0; T=T[k]; Pm=np.zeros((h2,w2,3),np.float32); ok=np.zeros((h2,w2),bool); t=U[T]; lo_=np.maximum(np.floor(t.min(1)-1),0).astype(int); hi_=np.minimum(np.ceil(t.max(1)+1),[w2-1,h2-1]).astype(int)
    for a,b,uv,xyz in zip(lo_,hi_,t,V[T]):
        X,Y=np.meshgrid(np.arange(a[0],b[0]+1),np.arange(a[1],b[1]+1)); e1,e2=uv[1]-uv[0],uv[2]-uv[0]; D=e1[0]*e2[1]-e1[1]*e2[0]
        if abs(D)<1e-9: continue
        x,y=X-uv[0,0],Y-uv[0,1]; u=(x*e2[1]-y*e2[0])/D; v=(y*e1[0]-x*e1[1])/D; k=(u>-.03)&(v>-.03)&(u+v<1.03); Pm[Y[k],X[k]]=xyz[0]+u[k][:,None]*(xyz[1]-xyz[0])+v[k][:,None]*(xyz[2]-xyz[0]); ok[Y[k],X[k]]=True
    dd,ix=distance_transform_edt(~ok,return_indices=True); near=(dd<4)&~(occ&~ok); Pm=Pm[ix[0],ix[1]]; yy,xx=np.where(near); D=unit(Pm[yy,xx]-h.c); q=G.line(D); az,el=angles(D)
    # fine strokes along the hair: thin over 1.5 cm at the front
    tie=unit(np.array([0,-.1,-1.])); e=unit(np.cross(tie,[1.,0,0])); g=np.cross(e,tie); ph=np.arctan2(D@g,D@e)+.02*G.noise(D,5,9.); th=np.arccos(np.clip(D@tie,-1,1)); rn=np.random.default_rng(4); tab=gaussian_filter(rn.normal(0,1,(4096,64)),(.8,1.2),mode="wrap"); tab/=tab.std(); wi=gaussian_filter(rn.normal(0,1,(4096,64)),(3.,1.5),mode="wrap"); wi/=wi.std(); i1=((ph/TAU%1)*4096).astype(int)%4096; i2=(th/np.pi*63).astype(int)%64; s1,s2=tab[i1,i2],wi[i1,i2]
    n0=st["hairline_depth"]; a=np.clip((q+.0025+.0028*s1+.0018*s2)/(n0*.75),0,1)**.9; dark=lin(st["color_root"])*1.05+(lin(st["color"])-lin(st["color_root"]))*.22; hc=srgb(dark*np.exp(.22*s1)[:,None])
    # clean away an older, painted hairline outside of ours
    S=I[::f,::f][:h2,:w2][yy,xx]; lum=S.mean(1); fore=(np.abs(az)<35)&(el>8)&(q<-.012); sk=np.median(S[fore],0) if fore.sum()>50 else np.percentile(S,75,axis=0); old=step(.80,.62,lum/sk.mean())*step(-.034,-.028,q)*(np.abs(az)<74); ear=(np.abs(Pm[yy,xx][:,0]-h.c[0])>h.ear[0]-.012)&(Pm[yy,xx][:,1]<h.ear[1]+.001); old=np.where(ear,0,old); a=np.where(ear,0,a)
    # thin dark strokes that an older hairline left on the forehead: filled up to the skin round them
    F=I[::f,::f][:h2,:w2]; g=np.zeros((h2,w2),np.float32); g[yy,xx]=((lum>.80*sk.mean())&~ear); ga=gaussian_filter(g,9)+1e-4; bl=np.dstack([gaussian_filter(F[...,k]*g,9)/ga for k in range(3)]); wb=np.zeros((h2,w2),np.float32); wb[yy,xx]=step(-.034,-.024,q)*(~ear)*(np.abs(az)<80)*(old<.5)*.85; add_=np.maximum(bl-F,0)*(wb*(ga>.3))[...,None]
    I=I+(add_ if f==1 else np.dstack([np.asarray(Image.fromarray(add_[...,k].astype(np.float32)).resize((W,H),Image.BILINEAR)) for k in range(3)]))
    A=np.zeros((h2,w2),np.float32); Hc=np.zeros((h2,w2,3),np.float32); A[yy,xx]=a; Hc[yy,xx]=hc; B=np.zeros((h2,w2),np.float32); B[yy,xx]=old; B=gaussian_filter(B,1.5); Sk=np.zeros((h2,w2,3),np.float32)+sk.astype(np.float32); cl=np.where((q<-.008)&(lum>.86*sk.mean())&~ear)[0]; ol=np.where(old>0)[0]
    if len(cl)>500 and len(ol): c_=np.random.default_rng(1).choice(cl,min(len(cl),30000),replace=False); X=Pm[yy,xx]; w_,n_=cKDTree(X[c_]).query(X[ol],60); t_=S[c_][n_]; Sk[yy[ol],xx[ol]]=t_.mean(1)+(t_[:,0]-t_.mean(1))*.35
    if f>1: up=lambda x:np.asarray(Image.fromarray(x).resize((W,H),Image.BILINEAR)); A,B=up(A),up(B); Hc,Sk=[np.dstack([up(Z[...,k].copy()) for k in range(3)]) for Z in (Hc,Sk)]
    I=I*(1-B[...,None])+Sk*B[...,None]; I=I*(1-A[...,None])+Hc*A[...,None]; e=M.j["images"][im]; M.bv.append([M.encode(Image.fromarray((np.clip(I,0,1)*255+.5).astype(np.uint8)),"JPEG",94),None,None]); e["bufferView"]=len(M.bv)-1; e["mimeType"]="image/jpeg"
# ------------------------------------------------------------------ 
def add(M,G,st):
    C,N,O,_=G.pics; tc=M.picture(C,"hair_colour","PNG"); tn=M.picture(N,"hair_relief",q=88); to=M.picture(O,"hair_gloss",q=85); skin=0; par=None
    for i,n in enumerate(M.j["nodes"]):
        if "mesh" in n and "skin" in n: skin=n["skin"]; par=next((q for q in M.j["nodes"] if i in q.get("children",[])),None)
    for w,mode in(("cut",dict(alphaMode="MASK",alphaCutoff=.27)),("soft",dict(alphaMode="BLEND"))):
        o=G.merged(w); W=np.round(o["W"]*65535).astype(int); W[:,0]+=65535-W.sum(1); m=dict(name="hair_"+w,doubleSided=False,normalTexture=dict(index=tn,scale=.8),pbrMetallicRoughness=dict(baseColorTexture=dict(index=tc),metallicRoughnessTexture=dict(index=to),metallicFactor=0.,roughnessFactor=1.,baseColorFactor=[1.,1.,1.,1. if w=="cut" else .96]),**mode)
        M.j["materials"].append(m); a=dict(POSITION=M.new(o["P"],"VEC3",target=34962,mm=True),NORMAL=M.new(o["N"],"VEC3",target=34962),TANGENT=M.new(o["T"],"VEC4",target=34962),TEXCOORD_0=M.new(o["U"],"VEC2",target=34962),COLOR_0=M.new(np.c_[o["C"],np.ones(len(o["C"]))],"VEC4",target=34962),JOINTS_0=M.new(o["J"],"VEC4",5123,34962),WEIGHTS_0=M.new(W,"VEC4",5123,34962)); M.j["accessors"][a["WEIGHTS_0"]]["normalized"]=True
        M.j["meshes"].append(dict(name="hair_"+w,primitives=[dict(attributes=a,indices=M.new(o["F"].reshape(-1),"SCALAR",5125,34963),material=len(M.j["materials"])-1)])); M.j["nodes"].append(dict(name="hair_"+w,mesh=len(M.j["meshes"])-1,skin=skin)); k=len(M.j["nodes"])-1
        (par["children"] if par else M.j["scenes"][M.j.get("scene",0)]["nodes"]).append(k); print("hair_%s: %d triangles"%(w,len(o["F"])))
def main():
    if len(sys.argv)<4: raise SystemExit(__doc__)
    u=json.loads(sys.argv[2]) if sys.argv[2].lstrip().startswith("{") else json.load(open(sys.argv[2],encoding="utf-8")); st=dict(DEFAULT); st.update(PRESET.get(u.get("style","loose_tail"),{})); sp=dict(st["strips"]); sp.update(u.get("strips",{})); bad=set(u)-set(st)-{"tie","sides","tuck"}; st.update(u); st["strips"]=sp
    if bad: print("not known, ignored:",", ".join(sorted(bad)))
    if st["style"] not in STYLES: raise SystemExit("styles: "+", ".join(STYLES))
    M=Model(sys.argv[1])
    for n in M.j["nodes"]:
        t=(n.get("name","")+" "+M.j["meshes"][n["mesh"]].get("name","")).lower() if "mesh" in n else ""
        if t and any(k in t for k in st["drop"]) and not any(k in t for k in st["keep"]): print("taken out:",n.get("name")); n.pop("mesh"); n.pop("skin",None)
    h=Head(M,st); G=Grower(h,st); G.pics=draw(st); G.S=G.pics[3]; STYLES[st["style"]](G,M,st); paint(M,h,G,st); add(M,G,st); M.save(sys.argv[3]); print("%s: hair %d triangles"%(sys.argv[3],G.tri))
PRESET=dict(bob=dict(length=.105,volume=.010,tuck=.55,curl=.6,flyaways=60,clump=.5,strips=dict(inner=0,mid=330,outer=230,part=0,edge=260,baby=420,nape=0)),
 short_back=dict(length=.045,sides=.50,volume=.009,looseness=.8,sweep=.35,parting=.12,clump=.6,flyaways=70,hairline_depth=.012,
  hairline=[[0,31],[16,31.5],[30,33],[42,29],[54,16],[62,6],[69,-6],[75,-20],[81,-30],[86,-22],[92,-18],[100,-20],[107,-32],[118,-42],[140,-47],[160,-50],[180,-51]],strips=dict(inner=420,mid=620,outer=520,part=0,edge=360,baby=420,nape=0)))
if __name__=="__main__": main()
