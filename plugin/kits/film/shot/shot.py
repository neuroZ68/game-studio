"""One take, several builders: puts the parts of a shot together in Blender and renders it, picture by picture.

    blender -b --factory-startup -P shot.py -- FOLDER [--times 0.5,2,3.8] [--range 1 96] [--only table,window]
            [--width 960] [--samples 32] [--crop x0 y0 x1 y1] [--out folder] [--device cuda] [--save shot.blend] [--no-render]

FOLDER holds
    base.py       the numbers everybody shares: FPS, FRAMES, W, H, LENS, camera(t), and if wanted focus(t), exposure(t), BOXES
    part_*.py     one file for each builder with build(root); whatever it makes is parented to `root`
    look.py       optional, apply(): light, exposure and colours over everything, last word of the person who leads
A part that is missing or breaks keeps its boxes from base.BOXES, so the whole shot can be looked at from the first hour on.
--times gives single stills (jpg), --range a film (png, with motion blur). Pictures that are there already are left out: start it again after a stop."""
import bpy,sys,os,time,glob,traceback,importlib
from mathutils import Vector,Matrix
a=sys.argv[sys.argv.index('--')+1:]; HERE=os.path.abspath(a[0]); sys.path.insert(0,HERE)
def opt(n,d=None,k=1):
    if n not in a: return d
    i=a.index(n)+1; return a[i] if k==1 else a[i:i+k]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import base as B
sc=bpy.context.scene; FPS=B.FPS; N=B.FRAMES; sc.render.fps=FPS; sc.frame_start,sc.frame_end=1,N; T=lambda f:(f-1)/FPS

def straight(idb):
    """keys on every frame: no easing between them, or motion blur bends"""
    an=idb.animation_data
    if not an or not an.action: return
    act=an.action; C=list(act.fcurves) if hasattr(act,'fcurves') else [c for l in act.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
    for c in C:
        for k in c.keyframe_points: k.interpolation='LINEAR'

def camera():
    d=bpy.data.cameras.new('CAM'); o=bpy.data.objects.new('CAM',d); sc.collection.objects.link(o); sc.camera=o; d.lens=B.LENS; d.sensor_width=36; d.clip_start=.02; d.clip_end=getattr(B,'FAR',1000.); o.rotation_mode='QUATERNION'; last=None
    d.dof.use_dof=hasattr(B,'focus'); d.dof.aperture_fstop=getattr(B,'FSTOP',5.6)
    for f in range(0,N+2):
        p,look=B.camera(T(f)); q=(Vector(look)-Vector(p)).to_track_quat('-Z','Y')
        if last and q.dot(last)<0: q.negate()
        last=q; o.location=p; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
        if hasattr(B,'focus'): d.dof.focus_distance=B.focus(T(f)); d.keyframe_insert('dof.focus_distance',frame=f)
        if hasattr(B,'exposure'): sc.view_settings.exposure=B.exposure(T(f)); sc.keyframe_insert('view_settings.exposure',frame=f)
    straight(o); straight(d); straight(sc)

def boxes(part,root):
    for i,(lo,hi,c) in enumerate(getattr(B,'BOXES',{}).get(part,[])):
        m=bpy.data.materials.new(f'{part}_{i}'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*c,1); lo,hi=Vector(lo),Vector(hi); me=bpy.data.meshes.new(f'box_{part}_{i}')
        me.from_pydata([(x,y,z) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); me.materials.append(m); o=bpy.data.objects.new(me.name,me); sc.collection.objects.link(o); o.parent=root

def parts():
    names=sorted(set(getattr(B,'BOXES',{}))|{os.path.basename(p)[5:-3] for p in glob.glob(HERE+'/part_*.py')}); only=opt('--only')
    for n in names:
        if only and n not in only.split(','): continue
        root=bpy.data.objects.new('PART_'+n,None); sc.collection.objects.link(root); before=set(bpy.data.objects); t0=time.time()
        if not os.path.exists(f'{HERE}/part_{n}.py'): boxes(n,root); print('PART',n,'boxes'); continue
        try:
            importlib.import_module('part_'+n).build(root); new=set(bpy.data.objects)-before
            print('PART',n,'%.1f s'%(time.time()-t0),len(new),'objects',sum(len(o.data.polygons) for o in new if o.type=='MESH'),'faces')
        except Exception:
            traceback.print_exc(); print('PART',n,'BROKE, boxes instead')
            for o in set(bpy.data.objects)-before: bpy.data.objects.remove(o)
            boxes(n,root)
    if os.path.exists(HERE+'/look.py'): importlib.import_module('look').apply()

def device(c):
    """the wanted kind of card, else the first that is there, else the processor. A driver may fail with one kind and run with another: try --device"""
    P=bpy.context.preferences.addons['cycles'].preferences
    for k in ([opt('--device').upper()] if opt('--device') else [])+['CUDA','OPTIX','HIP','METAL','ONEAPI']:
        if k=='CPU': break
        try: P.compute_device_type=k
        except TypeError: continue
        P.get_devices(); D=[d for d in P.devices if d.type==k]
        if D:
            for d in P.devices: d.use=d.type==k
            c.device='GPU'; return k
    c.device='CPU'; return 'CPU'

camera(); parts()
r=sc.render; r.engine='CYCLES'; c=sc.cycles; dev=device(c); R=opt('--range',None,2); w=int(opt('--width',960)); r.resolution_x,r.resolution_y=w,round(w*B.H/B.W/2)*2; r.resolution_percentage=100
c.samples=int(opt('--samples',32)); c.use_adaptive_sampling=True; c.use_denoising=True; c.transparent_max_bounces=32; r.use_persistent_data=True; r.use_motion_blur=bool(R) or '--blur' in a; r.motion_blur_shutter=getattr(B,'SHUTTER',.5)
sc.view_settings.view_transform='AgX'; sc.view_settings.look=getattr(B,'LOOK','AgX - Medium High Contrast'); r.image_settings.file_format='PNG' if R else 'JPEG'; r.image_settings.quality=94
k=opt('--crop',None,4)
if k: x0,y0,x1,y1=map(float,k); r.use_border=r.use_crop_to_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x0,x1,1-y1,1-y0
if opt('--save'): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt('--save')))
if '--no-render' not in a:
    out=os.path.abspath(opt('--out',HERE+'/pictures')); os.makedirs(out,exist_ok=True); took=[]
    for f in range(int(R[0]),int(R[1])+1) if R else [1+round(float(t)*FPS) for t in opt('--times','0,%.2f,%.2f'%((N-1)/FPS/2,(N-1)/FPS)).split(',')]:
        q=f'{out}/{f:04d}.'+('png' if R else 'jpg')
        if R and os.path.exists(q): continue
        t0=time.time(); sc.frame_set(f); r.filepath=q; bpy.ops.render.render(write_still=True); took.append(time.time()-t0)
    if took: s=sorted(took)[len(took)//2]; print('DONE',len(took),'pictures on',dev,'%.1f s each; all %d at this size: about %.1f hours'%(s,N,s*N/3600))
