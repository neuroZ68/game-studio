"""python stretch.py dressed.glb : how far the cloth is pulled in four poses (no movement in the file needed), and whether the wrist stays in the cuff"""
import sys,tailor as T,numpy as np
from scipy.spatial.transform import Rotation as R
from scipy.spatial import cKDTree
M=T.Model(sys.argv[1]); c=[T.canon(n) for n in M.names]; ix=lambda k:c.index(k); kids=lambda i:[j for j in range(len(c)) if j==i or (lambda p:any(p==i for p in p))((lambda j:(lambda o:o)([*anc(j)]))(j))]
def anc(j):
    while M.parent[j]>=0: j=M.parent[j]; yield j
def pose(turns):
    G=np.tile(np.eye(4),(len(c),1,1))
    for k,ax,deg in turns:
        i=ix(k); p=(G[i]@np.r_[M.bind[i][:3,3],1])[:3]; Q=np.eye(4); Q[:3,:3]=R.from_rotvec(np.radians(deg)*np.array(ax,float)).as_matrix(); Q[:3,3]=p-Q[:3,:3]@p
        for j in kids(i): G[j]=Q@G[j]
    return G
P=dict(hang=[("arm_l",(0,0,1),-32),("arm_r",(0,0,1),32)],up=[("arm_l",(0,0,1),70),("arm_r",(0,0,1),-70)],step=[("thigh_l",(1,0,0),-35),("shin_l",(1,0,0),30),("thigh_r",(1,0,0),25),("shin_r",(1,0,0),30)],hand=[("hand_l",(0,0,1),35),("hand_r",(0,0,1),-35)])
def skin(a,G): V=M.acc(a["POSITION"]).astype(float); J=M.acc(a["JOINTS_0"]).astype(int); w=M.acc(a["WEIGHTS_0"]).astype(float); A=(G[J]*w[...,None,None]).sum(1); return V,np.einsum("nij,nj->ni",A[:,:3,:3],V)+A[:,:3,3]
for nm,t in P.items():
    G=pose(t); r={}
    for n in M.j["nodes"]:
        if n.get("name")=="Clothes":
            for p in M.j["meshes"][n["mesh"]]["primitives"]:
                m=M.j["materials"][p["material"]]["name"]; k=m.split("_")[0]
                if "seams" in m or "button" in m or "rib" in m: continue
                V,X=skin(p["attributes"],G); F=M.acc(p["indices"]).reshape(-1,3).astype(int); E=np.concatenate([F[:,[0,1]],F[:,[1,2]]]); l=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1); E,l=E[l>.004],l[l>.004]; q=np.linalg.norm(X[E[:,0]]-X[E[:,1]],axis=1)/l; r.setdefault(k,[]).append(q)
    print(nm,{k:dict(p99=round(float(np.percentile(np.concatenate(q),99)),2),p999=round(float(np.percentile(np.concatenate(q),99.9)),2)) for k,q in r.items()})
