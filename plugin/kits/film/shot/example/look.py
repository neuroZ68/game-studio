"""Light last, over what everybody built: one lamp with a reason, one window; when the lamp dies the window takes over."""
import bpy
from mathutils import Vector
import base as B
def light(kind,name,at,to,colour,size):
    l=bpy.data.lights.new(name,kind); o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.location=at; o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Vector(to)-Vector(at)).to_track_quat('-Z','Y'); l.color=colour
    if kind=='AREA': l.size=size
    else: l.shadow_soft_size=size
    return l
def apply():
    w=bpy.data.worlds.new('dark'); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.006,.009,.016,1)
    k=light('SPOT','lamp',B.LAMP,(.05,0,0),(1.,.62,.30),.03); k.spot_size=1.5; k.spot_blend=.7
    for f in range(0,B.FRAMES+2): k.energy=26*B.lamp((f-1)/B.FPS); k.keyframe_insert('energy',frame=f)
    light('AREA','window',B.WINDOW,(.1,-.1,0),(.42,.60,1.),.55).energy=11
