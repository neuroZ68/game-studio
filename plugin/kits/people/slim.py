"""Make an exported person (Humanoit "game" GLB, or any rigged GLB with face shapes) light enough for a game. Run:
blender -b --factory-startup --python slim.py -- in.glb out.glb '{"Enamel":5000,"Beard":26000,"surface":26000,"*":0.35}'
"weld": [words] names what is closed along its picture seams first (skin, teeth; never hair). Keys are parts of a material's name (first match wins); a number above 1 is a triangle count, up to 1 a share. Skeleton, weights, UVs and all face shapes survive:
the light mesh takes them from the nearest place on the heavy one. Skin that clothes cover is removed with "hide": ["material", ...] + "keep_above": metres (head) and hands stay."""
import bpy, sys, json, numpy as np, time
from mathutils.bvhtree import BVHTree
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; src,dst=a[:2]; plan=json.loads(a[2]) if len(a)>2 else {'*':.4}; T=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE'); WELD=plan.pop('weld',['surface','skin','body','enamel','teeth'])
def tris(m): m.calc_loop_triangles(); return len(m.loop_triangles)
def co(v): x=np.empty(len(v)*3,np.float32); v.foreach_get('co',x); return x.reshape(-1,3)
def weld(o):
    """the importer leaves skin cut open along every seam of its picture; thinned like that, the two edges part and light shines through pinholes"""
    import bmesh
    me=o.data; b=bmesh.new(); b.from_mesh(me); x=sum(e.is_boundary for e in b.edges); bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=2e-6); y=sum(e.is_boundary for e in b.edges); b.to_mesh(me); b.free(); me.update()
    if me.has_custom_normals: bpy.context.view_layer.objects.active=o; bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for p in me.polygons: p.use_smooth=True
    print('welded',o.name,'open edges',x,'->',y)
def lighten(o,n):
    if any(k in ' '.join([o.name]+[m.name for m in o.data.materials if m]).lower() for k in WELD): weld(o)
    me=o.data; t=tris(me); n=int(t*n if n<=1 else n)
    if n>=t: return t
    base=co(me.vertices); keys=[(k.name,co(k.data)-base) for k in me.shape_keys.key_blocks[1:]] if me.shape_keys else []
    tri=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',tri); tri=tri.reshape(-1,3)
    bvh=BVHTree.FromPolygons([Vector(v) for v in base],tri.tolist())
    if keys: bpy.context.view_layer.objects.active=o; o.shape_key_clear()
    m=o.modifiers.new('d','DECIMATE'); m.ratio=n/t; m.use_collapse_triangulate=True
    bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_move_to_index(modifier='d',index=0); bpy.ops.object.modifier_apply(modifier='d')
    if keys:
        new=co(o.data.vertices); idx=np.empty((len(new),3),np.int64); w=np.empty((len(new),3))
        vn=np.empty(len(new)*3,np.float32); o.data.vertices.foreach_get('normal',vn); vn=vn.reshape(-1,3)      # lips and lids touch: take the place that looks the same way, not the neighbour across the gap
        for i,p in enumerate(new):
            q,no,f,_=bvh.find_nearest(Vector(p)); N=Vector(vn[i])
            if no is not None and no.dot(N)<.3:
                r=[x for x in bvh.find_nearest_range(Vector(p),.004) if x[1].dot(N)>.3]
                if r: q,no,f,_=min(r,key=lambda x:x[3])
            f=f or 0; idx[i]=tri[f]; A,B,C=base[tri[f]].astype(float); v0,v1,v2=B-A,C-A,np.array(q)-A
            d=np.array([[v0@v0,v0@v1],[v0@v1,v1@v1]]); D=np.linalg.det(d); s=np.linalg.solve(d,[v2@v0,v2@v1]) if D>1e-18 else np.zeros(2); s=np.clip(s,0,1); w[i]=(max(0,1-s.sum()),*s); w[i]/=w[i].sum()
        o.shape_key_add(name='Basis',from_mix=False)
        for name,d in keys:
            dd=(d[idx]*w[:,:,None]).sum(1); k=o.shape_key_add(name=name,from_mix=False); k.value=0.; k.data.foreach_set('co',(new+dd).astype(np.float32).ravel())
    return tris(o.data)
total=0
for o in [o for o in bpy.data.objects if o.type=='MESH']:
    name=' '.join([o.name]+[s.material.name for s in o.material_slots if s.material]); k=next((k for k in plan if k!='*' and k.lower() in name.lower()),'*')
    b=tris(o.data); n=lighten(o,plan.get(k,1)) if plan.get(k,1)!=0 else 0
    if not n: bpy.data.objects.remove(o)
    total+=n; print(f'{name[:46]:46} {b:7} -> {n:6}  {k}')
print('TOTAL',total,round(time.time()-T,1),'s'); bpy.ops.wm.save_as_mainfile(filepath=dst.replace('.glb','.blend'))
bpy.ops.export_scene.gltf(filepath=dst,export_format='GLB',export_yup=True,export_morph_normal=True,export_image_format='JPEG' if '--jpg' in a else 'AUTO'); print('MB',round(__import__('os').path.getsize(dst)/1e6,1),round(time.time()-T,1),'s')
