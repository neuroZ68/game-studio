# blender -b --python candle.py -- NAME quick   : two stills;  NAME = film2 renders 60 frames: he looks at the candle, then at you
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); W=os.environ.get('REAL_HOME',HERE).replace('\\','/').rstrip('/')+'/'; sys.path.insert(0,HERE); os.makedirs(W+'out',exist_ok=True)
from real import *
bpy.ops.wm.read_factory_settings(use_empty=True); a=sys.argv[sys.argv.index('--')+1:]; tag=a[0]; quick=len(a)>1
t0=time.time(); p=Real(W+'scan.npz',man=1,seed=11,asym=1.1); p.shape((.050,-.110,-.040),(.022,.04,.024),(-.0045,.004,-.001)); p.shape((.060,-.10,.012),(.018,.04,.02),(-.004,.002,0)); p.shape((0,-.165,-.026),(.013,.03,.022),(0,-.0045,-.003)); p.shape((.012,-.155,-.036),(.009,.02,.010),(.0022,0,0)); p.shape((.040,-.12,-.085),(.018,.04,.016),(.001,-.001,-.0045)); p.shape((.075,-.03,-.03),(.02,.05,.04),(.004,.003,-.002)); p.shape((.032,-.135,.0085),(.016,.02,.004),(0,-.0012,-.0022))
p.wrinkles(1.1); p.recede=1.; p.skin(under=.35,hair=(.20,.17,.15),tone=(.44,.250,.165),red=1.3,age=1.,freckles=.25,spots=1.,stubble=.5,oily=.7,lips=.35,sss=.0015,pores=1.35); p.eyes(iris=(.060,.085,.10),inner=(.10,.075,.05),look=(0,0),pupil=.0021); g=p.hairmat('grey',melanin=.80,red=.12,grey=.62,rough=.34); p.lashes(p.hairmat('lash',melanin=.7),up=90,low=40,long=.0055); p.tears(); p.brows(p.hairmat('b',melanin=.8,red=.15,grey=.35),thick=1.4,n=900)
sc=p.scalp(recede=1.); p.grow('hair',sc*(1+.8*(p.R[:,2]<.05)),62000,lambda R:.016+.030*ease(R[:,2],-.05,.07),lambda R:np.stack([np.sign(R[:,0])*.55,.8+0*R[:,0],-.1-.7*(1-ease(R[:,2],.0,.085))],1),g,rad=.000042,lift=.22,bend=1.1,clump=.7,clumps=900,messy=.20,curl=.0016,pts=9)
bd=p.beard; p.grow('beard',bd,72000,lambda R:.016+.040*ease(-R[:,2],.055,.115),lambda R:np.stack([R[:,0]*3.5,-.55+0*R[:,0],-1+0*R[:,0]],1),g,rad=.000048,lift=.42,bend=.75,clump=.66,clumps=900,messy=.24,curl=.0032,pts=10,drop=.5)
wool=photo_mat('wool',W+'dl','knitted_fleece',metres=.15,bump=.0022,tint=(.075,.105,.16),sheen=.25); sweater(p,wool)

S=bpy.context.scene; light(W+'dl/st_fagans_interior_2k.hdr',.035,turn=150)
def area(at,to,en,sz,col): l=bpy.data.objects.new('a',bpy.data.lights.new('a','AREA')); l.data.energy=en; l.data.size=sz; l.data.color=col; l.location=at; l.rotation_euler=(Vector(to)-l.location).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(l); return l
area((-.95,.10,.42),(0,-.08,0),9.,.55,(.62,.78,1.)); area((-.02,-1.15,.30),(0,-.12,0),.55,.10,(1,.80,.58)); cd=bpy.data.objects.new('candle',bpy.data.lights.new('candle','POINT')); cd.data.color=(1,.52,.20); cd.data.shadow_soft_size=.012; cd.location=(.27,-.46,-.26); S.collection.objects.link(cd)
bpy.ops.mesh.primitive_plane_add(size=6,location=(0,1.6,0),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(photo_mat('plaster',W+'dl','painted_plaster_wall',metres=1.6,bump=.006,tint=(.40,.46,.44)))
root=bpy.data.objects.new('root',None); S.collection.objects.link(root); root.location=(0,.02,-.16)
bpy.context.view_layer.update()
for o in p.obj:
    if o.name.startswith(('jumper','collar')): continue
    w=o.matrix_world.copy(); o.parent=root; o.matrix_parent_inverse=root.matrix_world.inverted()
E=[o for o in p.obj if o.name.startswith(('white','cornea','iris'))]; E0={o.name+'_at':o.location.copy() for o in E}
still=tag!='film2'; n=60; c=camera((0,-.09,-.018),.80,-16,-.02,lens=62,fstop=2.8,size=(1280,544),samples=36 if not still else 60,exposure=.60); S.cycles.sample_clamp_indirect=4; S.render.fps=24; S.frame_start,S.frame_end=1,n; S.render.use_motion_blur=True; S.render.motion_blur_shutter=.5; S.render.use_overwrite=False
sm=lambda t,a,b: (lambda q:q*q*(3-2*q))(max(0,min(1,(t-a)/(b-a))))
for f in range(1,n+1):
    t=(f-1)/(n-1); e=sm(t,0,1); q=Vector((-.255,-.83,-.030)).lerp(Vector((-.205,-.70,-.018)),e)+Vector((math.sin(f*.19)*.0010,0,math.sin(f*.143+1)*.0009)); at=Vector((0,-.10,-.030)).lerp(Vector((.002,-.115,-.010)),e); c.location=q; c.rotation_euler=(at-q).to_track_quat('-Z','Y').to_euler(); c.keyframe_insert('location',frame=f); c.keyframe_insert('rotation_euler',frame=f); c.data.dof.focus_distance=(Vector((-.033,-.133,0))-q).length; c.data.dof.keyframe_insert('focus_distance',frame=f)
    look=sm(t,.30,.36); hd=sm(t,.34,.72); br=math.sin(t*5.2); root.rotation_euler=(math.radians(7*(1-hd)-1.0*hd+.25*br),0,math.radians(5*(1-hd)-8*hd)); root.keyframe_insert('rotation_euler',frame=f)
    from mathutils import Euler
    goal=Vector((.20,-.80,-.150)).lerp(q+Vector((.012,0,.010)),look)+Vector((.0035*math.sin(f*2.3)*(f%9<2),0,.002*math.sin(f*1.7)*(f%11<2))); M=root.rotation_euler.to_matrix(); rl=root.location
    for o in E:
        b=E0[o.name+'_at']; w=rl+M@(b-rl); d=M.inverted()@(goal-w); o.rotation_euler=(-math.atan2(d.z,math.hypot(d.x,d.y)),0,math.atan2(d.x,-d.y)); o.keyframe_insert('rotation_euler',frame=f)
    k=1+.15*math.sin(f*.9)+.09*math.sin(f*1.73+1)+.06*math.sin(f*2.9); cd.data.energy=2.1*k; cd.data.keyframe_insert('energy',frame=f)
print('built',round(time.time()-t0,1),flush=True)
if still:
    for f in (6,54): S.frame_set(f); render(W+f'out/{tag}_{"studio" if f==6 else "eyes"}.png')
else: os.makedirs(W+'out/film2',exist_ok=True); S.render.filepath=W+'out/film2/f_'; S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=95; t1=time.time(); bpy.ops.render.render(animation=True); print('RENDER film2',round(time.time()-t1),'s')
