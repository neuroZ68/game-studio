# blender -b --python man.py -- NAME [quick]   : portrait in studio light and a close-up of the eyes -> out/
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); W=os.environ.get('REAL_HOME',HERE).replace('\\','/').rstrip('/')+'/'; sys.path.insert(0,HERE); os.makedirs(W+'out',exist_ok=True)
from real import *
bpy.ops.wm.read_factory_settings(use_empty=True); a=sys.argv[sys.argv.index('--')+1:]; tag=a[0]; quick=len(a)>1
t0=time.time(); p=Real(W+'scan.npz',man=1,seed=4); p.shape((.045,-.115,-.075),(.03,.05,.03),(.0025,0,-.001)); p.shape((0,-.15,-.11),(.02,.03,.014),(0,-.003,-.002)); p.shape((0,-.165,-.03),(.012,.03,.02),(0,-.002,.001))
p.recede=.35; p.skin(under=.62,hair=(.11,.075,.055),tone=(.50,.305,.215),red=.9,age=.7,freckles=.12,stubble=1.,oily=.75,lips=.42); p.eyes(iris=(.050,.075,.080),inner=(.13,.075,.03),look=(6,0)); hm=p.hairmat('hair',melanin=.93,red=.28,grey=.10); lm=p.hairmat('lash',melanin=.95,red=.3)
p.lashes(lm); p.tears(); p.brows(hm,thick=1.15)
sc=p.scalp(recede=.35)
def comb(R): return np.stack([np.sign(R[:,0])*.25+.35,.55+0*R[:,0],-.05-.85*(1-ease(R[:,2],.0,.085))],1)
p.grow('hair',sc*(1+1.2*(p.R[:,2]<.045)),42000 if quick else 80000,lambda R:.0105+.030*ease(R[:,2],.020,.088),comb,hm,rad=.00004,lift=.38,bend=.9,clump=.55,clumps=1300,messy=.20)
p.grow('stubble',p.beard,15000 if quick else 24000,.0052,lambda R:np.stack([R[:,0]*4,0*R[:,0]-.2,0*R[:,0]-1],1),hm,rad=.000045,lift=.55,bend=.3,clump=0,pts=4,messy=.3)
p.grow('fuzz',(~p.isin(2,3))*(1-p.beard)*(1-p.lipm)*(p.R[:,2]>-.17)*1.,8000 if quick else 26000,.0016,lambda R:np.stack([R[:,0]*3,0*R[:,0]+.3,0*R[:,0]-1],1),p.hairmat('fuzz',melanin=.12,red=.2),rad=.000010,lift=.5,bend=.3,clump=0,pts=4,messy=.4)
print('built',round(time.time()-t0,1),'s lids',{k:len(v[0]) for k,v in p.lid.items()})
wool=photo_mat('wool',W+'dl','knitted_fleece',metres=.16,bump=.0022,tint=(.30,.36,.46),sheen=.35); sweater(p,wool)
light(W+'dl/studio_small_09_2k.hdr',.55,turn=20)
for at,en,sz,col in (((-.75,-.95,.55),17,.45,(1,.95,.88)),((.95,.45,.35),20,.30,(.80,.88,1))):
    l=bpy.data.objects.new('key',bpy.data.lights.new('key','AREA')); l.data.energy=en; l.data.size=sz; l.data.color=col; l.location=at; l.rotation_euler=(Vector((0,-.08,0))-l.location).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.collection.objects.link(l)
c=camera((0,-.06,-.018),1.12,22,.0,lens=105,fstop=5.6,size=(720,860) if quick else (1080,1290),samples=64 if quick else 200); c.data.dof.focus_distance=1.12-.085; render(W+f'out/{tag}_studio.png')
c.location=Vector((.10,-.42,.012)); c.rotation_euler=(Vector((.012,-.12,-.004))-c.location).to_track_quat('-Z','Y').to_euler(); c.data.lens=110; c.data.dof.focus_distance=.30; c.data.dof.aperture_fstop=8; render(W+f'out/{tag}_eyes.png')
