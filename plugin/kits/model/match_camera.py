#!/usr/bin/env python3
"""Fit a perspective camera to 3D landmarks and photo pixels, keeping test points independent.

python match_camera.py --example > view.json
python match_camera.py view.json -o camera.json
Run the solver outside Blender with NumPy and SciPy. In the Blender render
script call apply_blender(bpy.context.scene, camera, "camera.json") for each
revision. The camera must be free of parents, constraints and animation.

Use known scale and a plausible starting view. World coordinates use the same
axes and units as Blender. Pixel origin is top left. lens_mm uses a virtual
36 mm wide sensor. Set principal_px to the optical centre after cropping.
The model assumes square pixels and a rectilinear lens without distortion.
"""
import argparse
import json
import math
from pathlib import Path


def example():
    pts = [(-2,0,-1), (2,0,-1), (-2,0,1), (2,0,1), (-1,2,1), (1,2,-1), (0,-1,1)]
    return dict(size=[1200,800], eye=[.3,-10,.1], target=[0,0,0], up=[0,0,1],
                lens_mm=30, solve_lens=False, principal_px=[600,400],
                points=[dict(name=f"P{i}", xyz=[x,y,z], pixel=[600+1000*x/(10+y),400-1000*z/(10+y)],
                             role="check" if i==6 else "fit") for i,(x,y,z) in enumerate(pts)])


def fit(data):
    import numpy as np
    from scipy.optimize import least_squares
    from scipy.spatial.transform import Rotation
    def vec(values, n):
        v=np.asarray(values, dtype=float)
        if v.shape!=(n,) or not np.isfinite(v).all():
            raise ValueError(f"Expected {n} finite values")
        return v
    def unit(v):
        if np.linalg.norm(v)<1e-10:
            raise ValueError("Choose a distinct eye, target and nonparallel up direction")
        return v/np.linalg.norm(v)
    w,h=data["size"]
    if not all(type(n) is int and n>0 for n in (w,h)):
        raise ValueError("size must be [width, height] in pixels")
    pp=vec(data.get("principal_px",[w/2,h/2]),2)
    eye=vec(data["eye"],3)
    back=unit(eye-vec(data["target"],3))
    right=unit(np.cross(vec(data.get("up",[0,0,1]),3),back))
    base=np.column_stack([right,np.cross(back,right),back])
    points=data["points"]
    if not points or any(p["role"] not in ("fit","check") or not p["name"] for p in points):
        raise ValueError("Use named points with role fit or check")
    xyz=np.array([vec(p["xyz"],3) for p in points])
    pix=np.array([vec(p["pixel"],2) for p in points])
    mask=np.array([p["role"]=="fit" for p in points])
    free=data.get("solve_lens",False)
    lens=float(data["lens_mm"])
    if type(free) is not bool or not (math.isfinite(lens) and lens>0):
        raise ValueError("Specify positive lens_mm and a boolean solve_lens")
    if mask.sum() < (6 if free else 4) or mask.all():
        raise ValueError("Use four or more fit points (six for free lens) and at least one check point")
    if np.linalg.matrix_rank(xyz[mask]-xyz[mask].mean(0))<(3 if free else 2):
        raise ValueError("Spread landmarks across the subject. For a free lens include depth.")
    if np.linalg.matrix_rank(pix[mask]-pix[mask].mean(0))<2:
        raise ValueError("Photo landmarks lie on a line")
    def camera(q):
        return eye+q[:3], Rotation.from_rotvec(q[3:6]).as_matrix()@base, lens*(math.exp(q[6]) if free else 1)
    def project(q,sel):
        pos,rot,mm=camera(q)
        local=(xyz[sel]-pos)@rot
        depth=-local[:,2]
        prediction=pp+local[:,:2]*np.array([1.,-1.])*(mm*w/36.)/np.maximum(depth[:,None],1.e-9)
        return prediction,depth
    start=np.zeros(7 if free else 6)
    if (project(start,mask)[1]<=0).any():
        raise ValueError("Starting camera must face the fit landmarks")
    lower=np.full(len(start),-np.inf)
    if free:
        lower[-1]=-math.log(4)
    result=least_squares(lambda q:(project(q,mask)[0]-pix[mask]).ravel(),start,
                         bounds=(lower,-lower),x_scale="jac",loss="soft_l1",f_scale=2.0)
    pos,rot,mm=camera(result.x)
    pred,depth=project(result.x,slice(None))
    if (not result.success or result.active_mask.any() or (depth<=0).any() or
            np.linalg.matrix_rank(result.jac)<len(start)):
        raise ValueError("Fit is unstable or outside lens bounds. Check landmarks, starting camera and lens.")
    matrix=np.eye(4)
    matrix[:3,:3]=rot
    matrix[:3,3]=pos
    errors=np.linalg.norm(pred-pix,axis=1)
    records=[dict(**p, projected_px=v.tolist(), error_px=float(err)) for p,v,err in zip(points,pred,errors)]
    return dict(size=[w,h],matrix_world=matrix.tolist(),lens_mm=mm,sensor_width_mm=36,
                shift_x=(w/2-pp[0])/w,shift_y=(pp[1]-h/2)/w,
                fit_rms_px=float(np.sqrt(np.mean(errors[mask]**2))),
                check_rms_px=float(np.sqrt(np.mean(errors[~mask]**2))),
                points=records)


def apply_blender(scene, camera, path):
    from mathutils import Matrix
    record=json.loads(Path(path).read_text(encoding="utf-8"))
    scene.camera=camera
    camera.matrix_world=Matrix(record["matrix_world"])
    c=camera.data
    c.type="PERSP"
    c.sensor_fit="HORIZONTAL"
    c.sensor_width=record["sensor_width_mm"]
    c.lens=record["lens_mm"]
    c.shift_x,c.shift_y=record["shift_x"],record["shift_y"]
    r=scene.render
    r.resolution_x,r.resolution_y=record["size"]
    r.resolution_percentage=100
    r.pixel_aspect_x=r.pixel_aspect_y=1
    r.use_border=False


def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input",nargs="?",type=Path)
    parser.add_argument("--example",action="store_true")
    parser.add_argument("-o","--output",type=Path)
    a=parser.parse_args()
    if a.example:
        print(json.dumps(example(),indent=2))
        return
    if not a.input or not a.output:
        parser.error("Provide a view.json and -o camera.json")
    try:
        result=fit(json.loads(a.input.read_text(encoding="utf-8")))
        with a.output.open("x",encoding="utf-8") as out:
            json.dump(result,out,indent=2,allow_nan=False)
        print("Fit RMS %.3f px, held-out RMS %.3f px. Inspect the individual errors."%
              (result["fit_rms_px"],result["check_rms_px"]))
    except (ValueError, KeyError, TypeError, ImportError, OSError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
