# blender -b --disable-autoexec --python scans.py -- human_base_meshes_bundle.blend   : takes the two scanned bodies out -> scan.npz (in REAL_HOME)
import os; os.chdir(os.environ.get("REAL_HOME", os.path.dirname(os.path.abspath(__file__))))
import bpy,sys,numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index('--')+1],use_scripts=False,load_ui=False)
S=bpy.data.scenes.new('x'); bpy.context.window.scene=S; D={}
for k,n in(('F','GEO-body_female_realistic'),('M','GEO-body_male_realistic')):
    o=bpy.data.objects[n]; S.collection.objects.link(o)
    m=o.modifiers[0]; m.levels=m.render_levels=3; dg=bpy.context.evaluated_depsgraph_get(); me=o.evaluated_get(dg).to_mesh()
    v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)-[0,0,0]; f=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',f); f=f.reshape(-1,4)
    bf=len(o.data.polygons); fs=np.empty(bf,np.int32); o.data.attributes['.sculpt_face_set'].data.foreach_get('value',fs); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); print(k,len(v),len(f),'per base face',len(f)/bf,'z',v[:,2].min(),v[:,2].max(),'x',v[:,0].min(),v[:,0].max())
    D[k]=v; D['f'+k]=f; lt=np.empty(bf,np.int32); o.data.polygons.foreach_get('loop_total',lt); D['fs'+k]=np.repeat(fs,lt*16); pass
    for s in('L','R'):
        e=bpy.data.objects[f'{n}.eye.{s}']; w=np.array([(e.matrix_world.translation-o.matrix_world.translation)+e.matrix_world.to_3x3()@x.co for x in e.data.vertices]); D[k+'e'+s]=w.astype(np.float32); print(k,s,'eye',((w.min(0)+w.max(0))/2).round(4),np.ptp(w,axis=0).round(4))
# jaw
j=bpy.data.objects['Jaw - Realistic']; D['jaw']=np.array([x.co for x in j.data.vertices],np.float32); D['jawf']=np.array([(list(p.vertices)+[-1])[:4] for p in j.data.polygons],np.int32); print('jaw',np.ptp(D['jaw'],axis=0),D['jaw'].min(0))
C=D['F'][D['fF']].mean(1); ids=np.unique(D['fsF'][C[:,2]>1.35]); 
for i in ids:
    m=D['fsF']==i; c=C[m]; print('set',i,m.sum(),c.mean(0).round(3),c.min(0).round(3),c.max(0).round(3))
np.savez('scan.npz',**D)
