# blender -b --python game.py [-- --again]   : man.glb + three 4K pictures for an engine -> game/
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); W=os.environ.get('REAL_HOME',HERE).replace('\\','/').rstrip('/')+'/'; sys.path.insert(0,HERE); os.makedirs(W+'out',exist_ok=True)
# the same man for a game: light mesh, baked pictures, hair as strips
import real; from real import *
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; t0=time.time(); G=W+'game/'; os.makedirs(G,exist_ok=True)
CV={}                                                                                      # catch the hairs instead of drawing them
def catch(s,name,P,rad,mat,taper=.25): CV.setdefault(name,[]).append((np.asarray(P),np.asarray(rad)*np.ones(len(P))))
Real.curves=catch
p=Real(W+'scan.npz',man=1,seed=4); p.shape((.045,-.115,-.075),(.03,.05,.03),(.0025,0,-.001)); p.shape((0,-.15,-.11),(.02,.03,.014),(0,-.003,-.002)); p.shape((0,-.165,-.03),(.012,.03,.02),(0,-.002,.001))
p.recede=.35; o=p.skin(under=.93,hair=(.060,.040,.030),tone=(.50,.305,.215),red=.9,age=.7,freckles=.12,stubble=1.,oily=.75,lips=.42); p.eyes(iris=(.050,.075,.080),inner=(.13,.075,.03),look=(6,0)); m0=bpy.data.materials.new('h'); p.lashes(m0); p.brows(m0,thick=1.15); sc=p.scalp(recede=.35)
comb=lambda R: np.stack([np.sign(R[:,0])*.25+.35,.55+0*R[:,0],-.05-.85*(1-ease(R[:,2],.0,.085))],1)
p.grow('hair',sc*(1+1.2*(p.R[:,2]<.045)),17000,lambda R:.0125+.032*ease(R[:,2],.020,.088),comb,m0,lift=.30,bend=.9,clump=.35,clumps=900,messy=.16,pts=5)
p.grow('stubble',p.beard,5000,.0055,lambda R:np.stack([R[:,0]*4,0*R[:,0]-.2,0*R[:,0]-1],1),m0,lift=.42,bend=.3,clump=0,pts=3,messy=.3)
wool=photo_mat('wool',W+'dl','knitted_fleece',metres=.16,bump=.0022,tint=(.30,.36,.46)); sweater(p,wool); print('built',round(time.time()-t0,1),flush=True)
me=o.data; D=np.load(W+'scan.npz')
def sel(x): bpy.ops.object.select_all(action='DESELECT'); x.select_set(True); bpy.context.view_layer.objects.active=x
# cut away what the jumper hides, one set of coordinates for the whole head
import bmesh
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<-.215],context='VERTS'); bm.to_mesh(me); bm.free()
low=o.copy(); low.data=me.copy(); low.name='skin_low'; S.collection.objects.link(low); md=low.modifiers.new('d','DECIMATE'); md.ratio=.17; sel(low); bpy.ops.object.convert(target='MESH')
# seam at the back, unwrapped as one piece: no seams in the face
lm=low.data; bm=bmesh.new(); bm.from_mesh(lm)
for e in bm.edges: a,b=e.verts[0].co,e.verts[1].co; e.seam=(a.x*b.x<=0 and a.y>.0 and b.y>.0) or False
bm.to_mesh(lm); bm.free(); uv=lm.uv_layers.new(name='UVMap'); P=np.empty(len(lm.vertices)*3,np.float32); lm.vertices.foreach_get('co',P); P=P.reshape(-1,3); li=np.empty(len(lm.loops),np.int32); lm.loops.foreach_get('vertex_index',li)
sel(low); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(75),island_margin=.004,area_weight=.2); bpy.ops.object.mode_set(mode='OBJECT')
S.render.engine='CYCLES'; pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='CUDA'; pr.get_devices(); [setattr(d,'use',d.type=='CUDA') for d in pr.devices]; S.cycles.device='GPU'; S.cycles.samples=8; S.cycles.use_denoising=False
src=o.data.materials[0]; nm=bpy.data.materials.new('skin_low'); nm.use_nodes=True; lm.materials.clear(); lm.materials.append(nm); t=nm.node_tree; N_=4096; IM={}
S.render.bake.use_selected_to_active=True; S.render.bake.cage_extrusion=.0015; S.render.bake.max_ray_distance=.004; S.render.bake.margin=16; hide=[x for x in S.objects if x not in (o,low)]; [setattr(x,'hide_render',True) for x in hide]
for k,kind in (('colour','EMIT'),('rough','EMIT'),('normal','NORMAL')):
    if os.path.exists(G+k+'.png') and '--again' not in sys.argv: IM[k]=bpy.data.images.load(G+k+'.png'); IM[k].colorspace_settings.name='sRGB' if k=='colour' else 'Non-Color'; continue
    im=bpy.data.images.new(k,N_,N_); im.colorspace_settings.name='sRGB' if k=='colour' else 'Non-Color'; IM[k]=im; ti=t.nodes.new('ShaderNodeTexImage'); ti.image=im; t.nodes.active=ti; st=src.node_tree; bs=next(n for n in st.nodes if n.type=='BSDF_PRINCIPLED'); out=next(n for n in st.nodes if n.type=='OUTPUT_MATERIAL'); em=None
    if kind=='EMIT': em=st.nodes.new('ShaderNodeEmission'); st.links.new(bs.inputs['Base Color' if k=='colour' else 'Roughness'].links[0].from_socket,em.inputs[0]); st.links.new(em.outputs[0],out.inputs[0])
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active=low; t1=time.time(); bpy.ops.object.bake(type=kind); print('baked',k,round(time.time()-t1),flush=True)
    if em: st.links.new(bs.outputs[0],out.inputs[0]); st.nodes.remove(em)
    im.filepath_raw=G+k+'.png'; im.file_format='PNG'; im.save(); im.pack(); t.nodes.remove(ti)
b=t.nodes['Principled BSDF']; q=t.nodes.new('ShaderNodeTexImage'); q.image=IM['colour']; t.links.new(q.outputs[0],b.inputs['Base Color']); q=t.nodes.new('ShaderNodeTexImage'); q.image=IM['rough']; sp=t.nodes.new('ShaderNodeSeparateColor'); t.links.new(q.outputs[0],sp.inputs[0]); t.links.new(sp.outputs[1],b.inputs['Roughness']); q=t.nodes.new('ShaderNodeTexImage'); q.image=IM['normal']; n=t.nodes.new('ShaderNodeNormalMap'); t.links.new(q.outputs[0],n.inputs['Color']); t.links.new(n.outputs[0],b.inputs['Normal'])
for a in [a.name for a in lm.attributes if a.name in ('Col','rough','pore','lip')]: lm.attributes.remove(lm.attributes[a])
bpy.data.objects.remove(o)
# strips: u across, v along; the engine gives them the picture with the single hairs
r=np.random.default_rng(5)
for name,wd in (('hair',.0015),('stubble',.000075),('brow',.000105),('lash',.000085)):
    V,F,UV,C=[],[],[],[]
    for Q,rad in CV.get(name,[]):
        n,m=Q.shape[:2]; T=np.gradient(Q,axis=1); T/=np.linalg.norm(T,axis=2,keepdims=True)+1e-9; up=Q-np.array([0,-.02,.0]); up/=np.linalg.norm(up,axis=2,keepdims=True); up=up+r.normal(0,.35,(n,1,3)); sd=np.cross(T,up); sd/=np.linalg.norm(sd,axis=2,keepdims=True)+1e-9; w=wd*r.uniform(.7,1.4,(n,1))*(1-.55*np.linspace(0,1,m)[None]**2); b0=len(V)
        A_=Q-sd*w[:,:,None]; B_=Q+sd*w[:,:,None]; base=sum(len(x) for x in V); X=np.stack([A_,B_],2).reshape(-1,3); V.append(X); i=np.arange(n)[:,None]*m*2+np.arange(m-1)[None]*2+base; F.append(np.stack([i,i+1,i+3,i+2],2).reshape(-1,4)); c=r.integers(0,8,n)/8; u=np.stack([np.repeat(c[:,None],m,1),np.repeat(c[:,None]+.125,m,1)],2); v=np.repeat(np.linspace(0,1,m)[None],n,0); UV.append(np.stack([u,np.stack([v,v],2)],3).reshape(-1,2)); C.append(np.repeat(r.uniform(.6,1.35,n),m*2))
    if not V: continue
    V=np.vstack(V); F=np.vstack(F); UV=np.vstack(UV); C=np.concatenate(C); h=bpy.data.meshes.new(name); h.vertices.add(len(V)); h.vertices.foreach_set('co',V.astype(np.float32).ravel()); h.loops.add(F.size); h.loops.foreach_set('vertex_index',F.ravel().astype(np.int32)); h.polygons.add(len(F)); h.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32)); h.update(calc_edges=True); l=h.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',UV[F.ravel()].astype(np.float32).ravel()); a=h.color_attributes.new('Color','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.stack([C,C,C,0*C+1],1).astype(np.float32).ravel())
    nn=V-np.array([0,-.02,0]); nn/=np.linalg.norm(nn,axis=1,keepdims=True); h.normals_split_custom_set_from_vertices(nn.tolist()); mt=bpy.data.materials.new(name); mt.use_nodes=True; h.materials.append(mt); x=bpy.data.objects.new(name,h); S.collection.objects.link(x); print(name,len(F)*2,'triangles')
# jumper: lighter, with coordinates by the metre so that the photographed cloth can repeat
for x in [x for x in S.objects if x.name.startswith(('jumper','collar'))]:
    sel(x); 
    if x.name.startswith('jumper'): md=x.modifiers.new('d','DECIMATE'); md.ratio=.12
    bpy.ops.object.convert(target='MESH'); h=x.data; l=h.uv_layers.new(name='UVMap'); 
    for lp in h.loops: c=h.vertices[lp.vertex_index].co; an=math.atan2(c.x,-(c.y+.045)); l.data[lp.index].uv=(an*.085/.16,c.z/.16) if x.name.startswith('collar') or abs(c.x)<.10 else (c.x/.16+.35,c.z/.16+(abs(c.x)-.1)*2)
    h.materials.clear(); mt=bpy.data.materials.get('wool_g') or bpy.data.materials.new('wool_g'); mt.use_nodes=True; h.materials.append(mt); h.shade_smooth()
for x in S.objects:
    if x.name.startswith('white'): 
        for a in ('Col',): pass
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=G+'man.glb',export_format='GLB',export_apply=True,export_yup=True,export_vertex_color='ACTIVE',export_tangents=True)
print('exported',round(os.path.getsize(G+'man.glb')/2**20,1),'MB', {x.name:len(x.data.polygons) for x in S.objects if x.type=='MESH'})
