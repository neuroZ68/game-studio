import bpy,bmesh,math,random
import base as B
def stuff(name,colour,rough,bump=0.,scale=(1,1,1)):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; p=t.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*colour,1); p.inputs['Roughness'].default_value=rough
    if bump:
        c=t.nodes.new('ShaderNodeTexCoord'); g=t.nodes.new('ShaderNodeMapping'); g.inputs['Scale'].default_value=scale; n=t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=9; n.inputs['Detail'].default_value=8; b=t.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=.004
        r=t.nodes.new('ShaderNodeMapRange'); r.inputs[3].default_value=.45; r.inputs[4].default_value=1.4; x=t.nodes.new('ShaderNodeVectorMath'); x.operation='SCALE'; x.inputs[0].default_value=colour
        for s,d in ((c.outputs['Object'],g.inputs[0]),(g.outputs[0],n.inputs[0]),(n.outputs[0],b.inputs['Height']),(b.outputs[0],p.inputs['Normal']),(n.outputs[0],r.inputs[0]),(r.outputs[0],x.inputs['Scale']),(x.outputs[0],p.inputs['Base Color'])): t.links.new(s,d)
    return m
def put(name,bm,mat,root,smooth=True):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); [setattr(f,'use_smooth',smooth) for f in me.polygons]; o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=root; return o
def lathe(profile,n=72):
    bm=bmesh.new(); R=[[bm.verts.new((r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z)) for i in range(n)] for r,z in profile]
    for a,b in zip(R,R[1:]): [bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i])) for i in range(n)]
    return bm
def build(root):
    wood=stuff('wood',(.17,.075,.032),.42,.5,(1.,9.,9.)); rnd=random.Random(2)
    for i in range(8):                                      # boards, not one slab: gaps and edges catch the light
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1.); o=put(f'board_{i}',bm,wood,root,False); o.scale=(2.6,.136,.04); o.location=(rnd.uniform(-.05,.05),-.46+.139*i,-.02-rnd.uniform(0,.0015)); b=o.modifiers.new('edge','BEVEL'); b.width=.004; b.segments=3
    enamel=stuff('enamel',(.72,.70,.62),.22); o=put('cup',lathe([(0,0),(.034,0),(.040,.004),(.043,.02),(.0445,.085),(.0455,.088),(.0445,.0895),(.0425,.086),(.041,.02),(.036,.007),(0,.006)]),enamel,root); o.location=B.CUP
    o=put('tea',lathe([(.0418,.071),(0,.071)]),stuff('tea',(.05,.018,.006),.05),root); o.location=B.CUP
    bm=bmesh.new(); R=[]
    for k in range(25): w=math.pi*(k/24-.5); c=(.043+.030*math.cos(w),0,.045+.027*math.sin(w)); R.append([bm.verts.new((c[0]+.0045*math.cos(w)*math.cos(q),.006*math.sin(q),c[2]+.0045*math.sin(w)*math.cos(q))) for q in [2*math.pi*j/12 for j in range(12)]])
    for a,b in zip(R,R[1:]): [bm.faces.new((a[i],a[(i+1)%12],b[(i+1)%12],b[i])) for i in range(12)]
    o=put('handle',bm,enamel,root); o.location=B.CUP; o.rotation_euler=(0,0,-.5)
