"""Pictures and sound into one mp4, with nothing but Blender.     blender -b --factory-startup -P film.py -- FOLDER out.mp4 [--sound s.wav] [--fps 24] [--quality HIGH]"""
import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:]; opt=lambda n,d=None: a[a.index(n)+1] if n in a else d; D=os.path.abspath(a[0]); F=sorted(f for f in os.listdir(D) if f.lower().endswith(('.jpg','.png'))); s=bpy.context.scene; r=s.render; r.fps=int(opt('--fps',24)); q=s.sequence_editor_create(); S=q.strips if hasattr(q,'strips') else q.sequences
m=S.new_image('pictures',os.path.join(D,F[0]),1,1); [m.elements.append(f) for f in F[1:]]; e=bpy.data.images.load(os.path.join(D,F[0])); r.resolution_x,r.resolution_y=e.size; r.resolution_percentage=100; s.frame_start,s.frame_end=1,len(F); s.view_settings.view_transform='Standard'
if opt('--sound'): S.new_sound('sound',os.path.abspath(opt('--sound')),2,1); r.ffmpeg.audio_codec='AAC'
try: r.image_settings.media_type='VIDEO'
except Exception: pass
r.image_settings.file_format='FFMPEG'; r.ffmpeg.format='MPEG4'; r.ffmpeg.codec='H264'; r.ffmpeg.constant_rate_factor=opt('--quality','HIGH'); r.filepath=os.path.abspath(a[1]); bpy.ops.render.render(animation=True); print('FILM',a[1],len(F),'pictures',tuple(e.size))
