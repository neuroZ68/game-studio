"""Does the camera ever see the hollow back of something? Scans and single-sided pieces are shells; one that stands out of the ground shows as a black hole for a few pictures, and nobody finds it in stills.

    blender -b --factory-startup -P shot.py -P backs.py -- FOLDER --no-render [--every 2] [--skip glass,smoke]

Prints every object seen from behind, with the pictures and the nearest distance. Then hide it, turn it, sink it deeper or give it a back."""
import bpy,sys,collections
from mathutils import Vector
a=sys.argv; opt=lambda n,d: a[a.index(n)+1] if n in a else d
sc=bpy.context.scene; cam=sc.camera; skip=[s for s in opt('--skip','').split(',') if s]; C=collections.Counter(); Z={}; nx=72; ny=max(8,round(nx*sc.render.resolution_y/sc.render.resolution_x))
for o in bpy.data.objects:
    if o.hide_render or not o.visible_camera or any(s in o.name for s in skip): o.hide_viewport=True
for f in range(sc.frame_start,sc.frame_end+1,int(opt('--every',2))):
    sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); m=cam.matrix_world; tr,br,bl,tl=[m@Vector(c) for c in cam.data.view_frame(scene=sc)]; o=m.translation
    for i in range(nx):
        for j in range(ny):
            d=(tl+(tr-tl)*(i+.5)/nx+(bl-tl)*(j+.5)/ny-o).normalized(); hit,p,_,k,ob,w=sc.ray_cast(dg,o,d)
            # the face itself is asked: the normal that ray_cast gives is wrong for objects stretched unevenly
            if hit and (w.to_3x3().inverted_safe().transposed()@ob.evaluated_get(dg).data.polygons[k].normal).dot(d)>0: C[ob.name]+=1; Z.setdefault(ob.name,[]).append((f,(p-o).length))
print('BACKS none seen' if not C else f'BACKS {len(C)} objects are seen from behind')
for k,n in C.most_common(30): z=Z[k]; print(f'BACKS   {k}: {n} rays, pictures {z[0][0]} to {z[-1][0]}, nearest {min(q[1] for q in z):.2f} m')
