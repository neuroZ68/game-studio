# blender -b --python table.py -- NAME [quick]   : things on a table;  NAME = film renders 60 frames (a stop costs nothing: start again)
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); W=os.environ.get('REAL_HOME',HERE).replace('\\','/').rstrip('/')+'/'; sys.path.insert(0,HERE); os.makedirs(W+'out',exist_ok=True)
sys.path.append(os.path.join(HERE,'..','model')); import parts; from parts import *; import real; from real import photo_mat,light,camera,render,ease,Noise
a=sys.argv[sys.argv.index('--')+1:]; tag=a[0]; quick=len(a)>1; reset(); D=W+'dl'; r=np.random.default_rng(3); t0=time.time()
wood=photo_mat('wood',D,'wood_table_worn',metres=.75,bump=.0030); plaster=photo_mat('plaster',D,'painted_plaster_wall',metres=1.6,bump=.006,tint=(.62,.70,.66)); leather=photo_mat('leather',D,'brown_leather',metres=.16,bump=.0010,tint=(.55,.42,.36),rough=.85); rust=photo_mat('rust',D,'rusty_metal_02',metres=.22,bump=.0016)
# table of planks, wall
for i in range(6): o=box(f'plank{i}',(1.7,.142,.036),(0,-.40+i*.146,-.018+r.normal(0,.0012)),wood,bevel=.004,seg=3); o.rotation_euler=(r.normal(0,.002),0,0); o.data.transform(Matrix.Translation((r.uniform(-.0,.0),0,0)))
bpy.ops.mesh.primitive_plane_add(size=4,location=(0,.62,.6),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(plaster)
def principled(n,c,rough=.4,metal=0,**k):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    for q,v in k.items(): b.inputs[q.replace('_',' ')].default_value=v
    return m
# enamel: white glaze, chipped to rusty iron at rims and foot
def enamel(name,colour,rim):
    m=photo_mat(name,D,'rusty_metal_02',metres=.09,bump=.0008); t=m.node_tree; N,L=t.nodes.new,t.links.new; out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL'); b=t.nodes['Principled BSDF']; g=N('ShaderNodeBsdfPrincipled'); g.inputs['Roughness'].default_value=.16; g.inputs['Coat Weight'].default_value=.6; g.inputs['Coat Roughness'].default_value=.05; g.inputs['Subsurface Weight'].default_value=.15; g.inputs['Subsurface Scale'].default_value=.002
    c=N('ShaderNodeTexCoord'); n1=N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=55; n1.inputs['Detail'].default_value=6; L(c.outputs['Object'],n1.inputs['Vector']); at=N('ShaderNodeAttribute'); at.attribute_name='chip'; ad=N('ShaderNodeMath'); L(n1.outputs[0],ad.inputs[0]); L(at.outputs['Fac'],ad.inputs[1]); rp=N('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.905; rp.color_ramp.elements[1].position=.92; L(ad.outputs[0],rp.inputs[0]); n2=N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=9; n2.inputs['Detail'].default_value=8; L(c.outputs['Object'],n2.inputs['Vector']); r2=N('ShaderNodeValToRGB'); e=r2.color_ramp.elements; e[0].color=(*[x*.80 for x in colour[:2]],colour[2]*.68,1); e[1].color=(*colour,1); e[0].position=.36; e[1].position=.56; L(n2.outputs[0],r2.inputs[0]); a2=N('ShaderNodeAttribute'); a2.attribute_name='rim'; mx=N('ShaderNodeMix'); mx.data_type='RGBA'; L(a2.outputs['Fac'],mx.inputs[0]); L(r2.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(*rim,1); L(mx.outputs[2],g.inputs['Base Color']); bu=N('ShaderNodeBump'); bu.inputs['Distance'].default_value=.0007; bu.invert=True; L(rp.outputs[0],bu.inputs['Height']); L(bu.outputs[0],g.inputs['Normal']); ms=N('ShaderNodeMixShader'); L(rp.outputs[0],ms.inputs[0]); L(g.outputs[0],ms.inputs[1]); L(b.outputs[0],ms.inputs[2]); L(ms.outputs[0],out.inputs[0]); return m
def marks(o,z1):
    P=np.array([v.co for v in o.data.vertices]); zz=(o.matrix_world.translation.z*0+P[:,2]); rm=np.clip(1-np.abs(zz-z1)/.0045,0,1); ch=.215+.20*np.clip(1-np.abs(zz-z1)/.007,0,1)+.17*np.clip(1-zz/.012,0,1)
    for k,v in(('rim',(rm>.05)*1.),('chip',ch)): q=o.data.attributes.new(k,'FLOAT','POINT'); q.data.foreach_set('value',v.astype(np.float32))
en=enamel('enamel',(.80,.79,.73),(.02,.035,.09)); R,H,T=.043,.082,.0011
prof=[(0,.0012),(R-.006,.0012),(R-.002,.003),(R-.0004,.006)]+[(R+.0003*math.sin(z*40),.006+z*(H-.010)) for z in np.linspace(.05,1,26)]+[(R+.0014,H-.0022),(R+.0026,H-.0006),(R+.0024,H+.0012),(R+.0008,H+.0018),(R-.0010,H+.0006),(R-T,H-.003)]+[(R-T,.006+z*(H-.010)) for z in np.linspace(.95,.03,20)]+[(R-.008,.0034),(0,.0030)]
mug=lathe('mug',prof,n=128,at=(.085,-.10,0),mat=en,smooth=180,caps=False); marks(mug,H)
hp=[(R-.001,0,H*.80),(R+.012,0,H*.86),(R+.027,0,H*.74),(R+.030,0,H*.52),(R+.022,0,H*.33),(R+.008,0,H*.22),(R-.001,0,H*.21)]; hd=tube('handle',hp,.0042,en,n=16,curve=8); P=np.array([v.co for v in hd.data.vertices]); [hd.data.vertices[i].__setattr__('co',Vector((p[0],p[1]*2.1,p[2]))) for i,p in enumerate(P)]; hd.location=(.085,-.10,0); hd.rotation_euler=(0,0,-.75); marks(hd,9.)
coffee=principled('coffee',(.018,.008,.003),.04,0,Specular_IOR_Level=.6); bpy.ops.mesh.primitive_circle_add(vertices=96,radius=R-T-.0002,fill_type='NGON',location=(.085,-.10,H*.70)); bpy.context.object.data.materials.append(coffee)
# leather notebook: worn covers, uneven pages, strap
paper=principled('paper',(.62,.53,.38),.9); 
def rounded(name,w,d,h,at,mat,rot=0,bev=.004,wob=0.):
    o=box(name,(w,d,h),(0,0,0),mat,bevel=bev,seg=4); s_=o.modifiers.new('s','SUBSURF'); s_.subdivision_type='SIMPLE'; s_.levels=s_.render_levels=4; apply(o)
    if wob: P=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',P); P=P.reshape(-1,3); no=Noise(int(w*1e5)); P[:,2]+=wob*no(P*[1,1,0],.09,16)*(.6+.4*np.sign(P[:,2])); P[:,0]+=wob*.4*no(P,.05,16); o.data.vertices.foreach_set('co',P.astype(np.float32).ravel())
    o.location=at; o.rotation_euler=(0,0,rot); return o
bx,by,rt=-.115,-.075,.34; c_,s_=math.cos(rt),math.sin(rt)
rounded('back',.150,.212,.0042,(bx,by,.0028),leather,rt,.0019,.0004); rounded('front',.150,.212,.0042,(bx+.0015,by,.0265),leather,rt+.012,.0019,.0012)
for i in range(34): q=.0052+i*.00058; o=box(f'leaf{i}',(.1405+r.normal(0,.0007),.202+r.normal(0,.0008),.00050),(bx+.002*c_+r.normal(0,.0004),by+r.normal(0,.0004),q),paper,bevel=0); o.rotation_euler=(r.normal(0,.0010),r.normal(0,.0012),rt+r.normal(0,.004))
sp=tube('spine',[(0,-.105,0),(0,.105,0)],.0128,leather,n=32); sp.scale=(.42,1,1); sp.location=(bx-.0745*c_,by-.0745*s_,.0148); sp.rotation_euler=(0,0,rt)
st=box('strap',(.0125,.224,.0019),(0,0,0),leather,bevel=.0006); st.location=(bx+.040*c_,by+.040*s_,.0297); st.rotation_euler=(0,0,rt+.02)
# pencil, lying on it; key; candle
wd=principled('pencil',(.42,.035,.02),.32,0,Coat_Weight=.5); raw=principled('raw',(.62,.40,.22),.8); lead=principled('lead',(.03,.03,.035),.35,.3)
pr=[(0,0),(.0036,0),(.0036,.128),(.0009,.1445),(.0004,.1465),(0,.147)]; pc=lathe('pencil',pr[:3]+[(.0034,.1282)],n=6,mat=wd,smooth=20,caps=False); p2=lathe('tip',[(.0036,.128),(.0011,.1435)],n=24,mat=raw,caps=False); p3=lathe('lead',[(.0011,.1435),(.0003,.1475),(0,.1478)],n=16,mat=lead,caps=False)
for o in(pc,p2,p3): o.rotation_euler=(math.pi/2,0,1.05); o.location=(bx-.028,by-.052,.0325)
brass=principled('brass',(.42,.27,.085),.34,1); t_=brass.node_tree; nz=t_.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=38; nz.inputs['Detail'].default_value=9; rr=t_.nodes.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].color=(.10,.055,.022,1); rr.color_ramp.elements[1].color=(.50,.33,.11,1); rr.color_ramp.elements[0].position=.36; rr.color_ramp.elements[1].position=.60; t_.links.new(nz.outputs[0],rr.inputs[0]); t_.links.new(rr.outputs[0],t_.nodes['Principled BSDF'].inputs['Base Color']); m2=t_.nodes.new('ShaderNodeMapRange'); m2.inputs[3].default_value=.62; m2.inputs[4].default_value=.24; t_.links.new(nz.outputs[0],m2.inputs[0]); t_.links.new(m2.outputs[0],t_.nodes['Principled BSDF'].inputs['Roughness'])
hold=lathe('holder',[(0,.002),(.046,.002),(.052,.006),(.056,.013),(.0572,.0135),(.0560,.0115),(.0505,.0045),(.018,.0052),(.012,.012),(.0125,.026),(.0150,.0285),(.0150,.031),(.0118,.0312),(.0112,.016),(0,.016)],n=96,at=(.23,.115,0),mat=brass,smooth=60,caps=False)
wax=principled('wax',(.80,.72,.55),.42,0,Subsurface_Weight=1.,Subsurface_Scale=.012); wax.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value=(1,.62,.32)
cp=[(.0108,0)]+[(.0108+.0004*math.sin(z*70),z) for z in np.linspace(.004,.082,20)]+[(.0106,.0865),(.0096,.0880),(.0082,.0868),(.0050,.0850),(0,.0846)]; cd=lathe('candle',cp,n=64,at=(.23,.115,.018),mat=wax,smooth=180); P=np.array([v.co for v in cd.data.vertices]); an=np.arctan2(P[:,1],P[:,0]); w=np.clip((P[:,2]-.02)/.06,0,1); k=1+w*.16*np.maximum(0,np.sin(an*3+1.2+P[:,2]*18))**5; [cd.data.vertices[i].__setattr__('co',Vector((p[0]*k[i],p[1]*k[i],p[2]+(.004*math.sin(an[i]+.6) if p[2]>.08 else 0)))) for i,p in enumerate(P)]
wick=principled('wick',(.02,.015,.012),.9); tube('wick',[(.23,.115,.100),(.2303,.1152,.108),(.2312,.1155,.114)],.0007,wick,n=8,curve=3)
fl=lathe('flame',[(0,0),(.0026,.0025),(.0042,.0075),(.0039,.0125),(.0024,.0195),(.0010,.0265),(0,.031)],n=32,at=(.2311,.1155,.1115),smooth=180); m=bpy.data.materials.new('flame'); m.use_nodes=True; t=m.node_tree; em=t.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(1,.52,.15,1); em.inputs[1].default_value=34; t.links.new(em.outputs[0],next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]); fl.data.materials.append(m)
# key
steel=photo_mat('steel',D,'rusty_metal_02',metres=.05,bump=.0004,tint=(.55,.50,.48),rough=.8); steel.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.85
K=[tube('bow',[(math.cos(v)*.0105,math.sin(v)*.0125,0) for v in np.linspace(0,TAU,40)],.0019,steel,n=12),tube('shaft_',[(0,-.012,0),(0,-.058,0)],.0021,steel,n=14),box('bit',(.011,.0085,.0024),(.0062,-.0525,0),steel,bevel=.0005),box('col',(.0062,.0024,.0062),(0,-.0145,0),steel,bevel=.0008)]; k=join(K,'key'); k.location=(.035,-.225,.0022); k.rotation_euler=(0,.04,1.15)
# window from the left, a little sky, dust in the air
light(W+'dl/st_fagans_interior_2k.hdr',.16,turn=60)
for i in range(2):
    for j in range(2): l=bpy.data.objects.new('win',bpy.data.lights.new('win','AREA')); l.data.shape='RECTANGLE'; l.data.size=.36; l.data.size_y=.46; l.data.energy=15; l.data.color=(.83,.91,1.); l.location=(-1.35,-.16+i*.42,.58+j*.52); l.rotation_euler=(Vector((0,0,.0))-Vector((-1.35,.05,.84))).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.collection.objects.link(l)
print('built',round(time.time()-t0,1),'s')
if tag!='film':
    c=camera((.030,-.035,.032),.78,8,.30,lens=62,fstop=2.6,size=(960,640) if quick else (1920,1280),samples=96 if quick else 384,exposure=.25); c.data.dof.focus_distance=(c.location-Vector((.07,-.14,.05))).length; bpy.context.scene.cycles.sample_clamp_indirect=4; render(W+f'out/{tag}_studio.png')
else:
    S=bpy.context.scene; c=camera((.02,-.05,.02),.62,14,.17,lens=50,fstop=2.2,size=(1280,544),samples=56,exposure=.15); S.cycles.sample_clamp_indirect=4; S.render.use_motion_blur=True; S.render.use_overwrite=False; S.render.motion_blur_shutter=.5; S.render.fps=24; n=60; S.frame_start,S.frame_end=1,n
    lamp=bpy.data.objects.new('glow',bpy.data.lights.new('glow','POINT')); lamp.data.color=(1,.55,.22); lamp.data.shadow_soft_size=.006; lamp.location=(.2311,.1155,.128); S.collection.objects.link(lamp)
    for o in bpy.data.objects:
        if o.type=='LIGHT' and o.name.startswith('win'): o.data.energy*=.30
    S.world.node_tree.nodes['Background'].inputs[1].default_value=.05
    for f in range(1,n+1):
        t=(f-1)/(n-1); e=t*t*(3-2*t); p=Vector((.30,-.60,.115)).lerp(Vector((.12,-.52,.135)),e); at=Vector((.05,-.17,.012)).lerp(Vector((.095,-.06,.050)),e); sh=Vector((math.sin(f*.21)*.0011+math.sin(f*.083)*.0014,0,math.sin(f*.17+1)*.0010)); c.location=p+sh; c.rotation_euler=(at-c.location).to_track_quat('-Z','Y').to_euler(); c.keyframe_insert('location',frame=f); c.keyframe_insert('rotation_euler',frame=f)
        q=max(0,min(1,(t-.35)/.35)); q=q*q*(3-2*q); c.data.dof.focus_distance=(Vector((.055,-.245,.004))-c.location).length*(1-q)+(Vector((.095,-.142,.055))-c.location).length*q; c.data.dof.keyframe_insert('focus_distance',frame=f)
        k=1+.16*math.sin(f*.9)+.10*math.sin(f*1.73+1)+.07*math.sin(f*2.9); lamp.data.energy=1.15*k; lamp.data.keyframe_insert('energy',frame=f); fl.scale=(1+.05*math.sin(f*1.3),1+.05*math.cos(f*1.1),.95+.12*k-.05); fl.rotation_euler=(.07*math.sin(f*.37),.10*math.sin(f*.29+1),0); fl.keyframe_insert('scale',frame=f); fl.keyframe_insert('rotation_euler',frame=f)
    os.makedirs(W+'out/film1',exist_ok=True); S.render.filepath=W+'out/film1/f_'; S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=95; t1=time.time(); bpy.ops.render.render(animation=True); print('RENDER film',round(time.time()-t1),'s')
