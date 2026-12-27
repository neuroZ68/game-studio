"""A finished cutscene, looked at frame by frame.   python check.py film [--scene scene.json] [--out folder] [--fps 30]
film: a folder of pictures in order, an .avi with JPEG pictures (what Godot's --write-movie writes), or anything else if ffmpeg is on the
path or BLENDER names a Blender that can read it. Sound: from the avi, or a .wav beside the film with the same name.
Finds: cuts (and cuts that are not in the plan), flashes, jumps in the camera's way, doubled frames, stretches where nothing happens,
shots that do not match in brightness, crushed or burnt-out pictures, sound that is missing, clipped, or late for its event.
Writes check.json, shots.jpg (twelve moments of every shot), cuts.jpg (the picture before and after every cut), look.jpg (every place found,
five neighbouring frames). It finds places to look at; whether they are faults, eyes decide: a flash, a freeze or a black picture may be exactly right
("meant": ["dark"] in the shot, "sudden": true in an event, and it is quiet). Needs numpy and Pillow."""
import io,json,math,os,shutil,struct,subprocess,sys,tempfile,wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image,ImageDraw
W=192
# the numbers behind the questions; a scene file changes them with "ask": {"stops": 2} or drops a kind with "ask": {"off": ["dark"]}
ASK=dict(stops=1.3,dark=.55,burnt=.06,life=.02,still_s=1.2,sound_db=3.,late_s=.08,length_s=.1)
class Film:
    """len(film), film[i] -> Image; film.fps, film.sound -> (rate, samples x channels) or None"""
    def __init__(s,path,fps=30):
        s.path,s.fps,s.sound,s.tmp=path,fps,None,None
        if os.path.isdir(path): s.items=sorted(os.path.join(path,f) for f in os.listdir(path) if f.lower().endswith(('.png','.jpg','.jpeg','.webp')))
        elif path.lower().endswith('.avi') and s.avi(path): pass
        else:
            s.tmp=tempfile.mkdtemp(prefix='film_'); s.extract(path,s.tmp); s.items=sorted(os.path.join(s.tmp,f) for f in os.listdir(s.tmp) if f.endswith('.jpg'))
        w=os.path.splitext(path.rstrip('/\\'))[0]+'.wav'
        for c in (w,os.path.join(path,'sound.wav') if os.path.isdir(path) else w,os.path.join(s.tmp or '','sound.wav')):
            if s.sound is None and os.path.isfile(c):
                with wave.open(c) as q:
                    if q.getsampwidth()==2: s.sound=(q.getframerate(),np.frombuffer(q.readframes(q.getnframes()),'<i2').reshape(-1,q.getnchannels())/32768)
        if not s.items: raise SystemExit('no pictures in '+path)
    def avi(s,path):
        d=open(path,'rb').read(); s.items=[]; pcm=[]; i=d.find(b'avih'); s.fps=round(1e6/struct.unpack('<I',d[i+8:i+12])[0],3) if i>0 else s.fps; form=None; j=d.find(b'auds')
        if j>0: k=d.find(b'strf',j); form=struct.unpack('<HHIIHH',d[k+8:k+24])
        p=d.find(b'movi')+4
        while 0<p<len(d)-8:
            t,n=d[p:p+4],struct.unpack('<I',d[p+4:p+8])[0]
            if t==b'LIST' or t==b'RIFF': p+=12; continue
            if t[2:] in(b'dc',b'db') and d[p+8:p+10]==b'\xff\xd8': s.items.append(d[p+8:p+8+n])
            elif t[2:]==b'wb': pcm.append(d[p+8:p+8+n])
            elif t==b'idx1' and not s.items: break
            p+=8+n+(n&1)
        if form and pcm and form[5] in(16,32):
            x=b''.join(pcm); x=x[:len(x)//form[4]*form[4]]; s.sound=(form[2],np.frombuffer(x,'<i2' if form[5]==16 else '<i4').reshape(-1,form[1])/(2.**(form[5]-1)))
        return bool(s.items)
    def extract(s,path,out):
        if shutil.which('ffmpeg'):
            subprocess.run(['ffmpeg','-v','error','-i',path,'-q:v','3',out+'/%06d.jpg'],check=True); subprocess.run(['ffmpeg','-v','error','-i',path,'-c:a','pcm_s16le',out+'/sound.wav'],check=False)
            r=subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=avg_frame_rate','-of','csv=p=0',path],capture_output=True,text=True).stdout.strip().split('/')
            if len(r)==2 and float(r[1]): s.fps=float(r[0])/float(r[1])
        elif os.environ.get('BLENDER'):
            py=f'''import bpy
s=bpy.context.scene; q=s.sequence_editor_create(); S=q.strips if hasattr(q,'strips') else q.sequences; m=S.new_movie('m',{os.path.abspath(path)!r},1,1); e=m.elements[0]; r=s.render
s.frame_start,s.frame_end=1,int(m.frame_final_duration); r.fps=round(m.fps); r.resolution_x,r.resolution_y,r.resolution_percentage=e.orig_width,e.orig_height,100; s.view_settings.view_transform='Standard'; r.image_settings.file_format='JPEG'; r.image_settings.quality=90; r.filepath={os.path.abspath(out)!r}+'/######'; print('FPS',m.fps)
try: S.new_sound('a',{os.path.abspath(path)!r},2,1); bpy.ops.sound.mixdown(filepath={os.path.abspath(out)!r}+'/sound.wav',container='WAV',codec='PCM',format='S16')
except Exception as x: print('no sound',x)
bpy.ops.render.render(animation=True)'''
            f=os.path.join(out,'x.py'); open(f,'w',encoding='utf8').write(py); o=subprocess.run([os.environ['BLENDER'],'-b','--factory-startup','--python',f],capture_output=True,text=True,errors='replace').stdout; i=o.find('FPS '); s.fps=float(o[i+4:].split()[0]) if i>=0 else s.fps
        else: raise SystemExit('this film needs ffmpeg on the path, or BLENDER=path of a Blender; or hand over a folder of pictures')
    __len__=lambda s:len(s.items)
    def __getitem__(s,i):
        x=s.items[max(0,min(len(s.items)-1,i))]; return Image.open(io.BytesIO(x) if isinstance(x,bytes) else x)
    def small(s,w=W):
        def one(i):
            a=s[i]; a.draft('RGB',(w*2,w*2)); a=a.convert('RGB'); return np.asarray(a.resize((w,round(w*a.height/a.width)),Image.BILINEAR))
        with ThreadPoolExecutor(6) as p: return np.stack(list(p.map(one,range(len(s)))))
    def close(s):
        if s.tmp: shutil.rmtree(s.tmp,ignore_errors=True)
def shift(a,b):
    """how far picture b has moved against a, in shares of the width, and how sure"""
    h=np.outer(np.hanning(a.shape[0]),np.hanning(a.shape[1])); A,B=np.fft.rfft2((a-a.mean())*h),np.fft.rfft2((b-b.mean())*h); R=B*np.conj(A); r=np.fft.irfft2(R/(abs(R)+1e-3*abs(R).max()+1e-9),a.shape); y,x=np.unravel_index(r.argmax(),r.shape); o=[]
    for v,n,g in ((y,a.shape[0],lambda k:r[k%a.shape[0],x]),(x,a.shape[1],lambda k:r[y,k%a.shape[1]])):
        l,m,q=g(v-1),g(v),g(v+1); d=(l-q)/(2*(l-2*m+q)) if abs(l-2*m+q)>1e-9 else 0; v=v+d; o.append(v-n if v>n/2 else v)
    return o[1]/a.shape[1],o[0]/a.shape[1],float(r.max())
def shape(a):
    """a picture without its light: only the outlines, and without the rims where bars and subtitles lie"""
    h,w=a.shape; a=a[int(h*.16):int(h*.76),int(w*.04):int(w*.96)]; k=9; c=np.cumsum(np.cumsum(np.pad(a,((k//2+1,k//2),(k//2+1,k//2)),'edge'),0),1); m=(c[k:,k:]-c[:-k,k:]-c[k:,:-k]+c[:-k,:-k])/k/k; x=np.log1p(a)-np.log1p(np.maximum(0,m)); return x/(np.linalg.norm(x)+1e-6)
def study(F,scene=None):
    for x in (scene or {}).get('shots',[]):
        if isinstance(x.get('transition'),str): x['transition']={'kind':x['transition'],'seconds':1}
    A={**ASK,**(scene or {}).get('ask',{})}; X=F.small(); n=len(X); fps=F.fps; Y=np.array([.2126,.7152,.0722],np.float32); part=lambda f:np.concatenate([f(X[i:i+400]) for i in range(0,n,400)]); G=part(lambda x:np.dot(x.astype(np.float32),Y)); lin=part(lambda x:np.dot((x.astype(np.float32)/255)**2.2,Y).reshape(len(x),-1).mean(1)); ev=np.log2(lin+1e-4)          # in pieces: a long film does not fit into memory at once
    D=np.r_[0,[float(np.abs(G[i]-G[i-1]).mean()) for i in range(1,n)]]; hist=np.stack([np.histogramdd(x.reshape(-1,3)[::3],bins=(6,6,6),range=((0,256),)*3)[0].ravel() for x in X]); hist/=hist.sum(1,keepdims=True); HD=np.r_[0,np.abs(hist[1:]-hist[:-1]).sum(1)/2]; T=lambda i:round(i/fps,2); found=[]; say=lambda k,a,b,t:found.append(dict(kind=k,frames=[int(a),int(b)],seconds=[T(a),T(b)],say=t))
    cuts=[]; skip=0
    for i in range(1,n):
        if i<skip: continue
        near=np.r_[D[max(1,i-6):i],D[i+1:i+7]]; base=np.median(near) if len(near) else 0
        if D[i]>max(7,3.5*base) and (HD[i]>.18 or D[i]>max(16,6*base)):
            back=np.abs(G[min(n-1,i+2)]-G[i-1]).mean(); same=float((shape(G[i-1])*shape(G[i])).sum())
            if same>.6 and back>=.45*D[i]:                                    # the same outlines under another light: lightning, a lamp, no cut (measured: cuts 0 to .33, lightning .8 to .94)
                j=next((j for j in range(i+1,min(n,i+int(fps*.8))) if abs(ev[j]-ev[i-1])<.35*abs(ev[i]-ev[i-1])+.05),None); say('flash' if j else 'light that switches',i-1,j or i+1,f'the light changes by {ev[i]-ev[i-1]:+.1f} stops from one picture to the next'+(f' and is back after {(j-i)/fps:.2f} s' if j else '')); skip=(j or i+1)+1
            elif back<.45*D[i]: say('flash',i-1,i+1,'one or two frames differ from both neighbours'); skip=i+3
            elif not cuts or i-cuts[-1]>2: cuts.append(i)
    if scene:
        t=0; plan=[]; soft=set()
        for x,y in zip(scene['shots'],scene['shots'][1:]): t+=x['seconds']; plan.append(round(t*fps)); soft|={plan[-1]} if (y.get('transition') or {}).get('seconds') else set()
        for c in cuts:
            if all(abs(c-p)>2 for p in plan): say('cut that is not planned',c-1,c+1,'a hard change of the picture inside a shot: a jump, a light that switches, a thing that pops in?')
        for p in plan:
            if p<n and p not in soft and all(abs(c-p)>2 for c in cuts): say('planned cut not seen',p-1,p+1,'the pictures before and after are very alike (a match cut?), or the cut sits elsewhere')
        if abs(sum(x['seconds'] for x in scene['shots'])-n/fps)>A['length_s']: say('length',0,n-1,f'planned {sum(x["seconds"] for x in scene["shots"]):.2f} s, the film has {n/fps:.2f} s')
        edges=[0]+[p for p in plan if p<n]+[n]; ids=[x['id'] for x in scene['shots']]
    else: edges=[0]+cuts+[n]; ids=[f'S{i+1}' for i in range(len(edges)-1)]
    shots=[]; step=max(1,round(fps/5))
    for k,(a,b) in enumerate(zip(edges,edges[1:])):
        if b-a<2: continue
        m=[shift(G[i-1],G[i]) for i in range(a+1,b)]; V=np.array([[x*q0,y*q0] for x,y,q in m for q0 in [q>.04]]).reshape(-1,2); acc=np.r_[0,np.linalg.norm(np.diff(V,axis=0),axis=1)] if len(V)>1 else np.zeros(1)
        lim=max(.006,7*np.median(acc)) if len(acc) else 1; hits=[i for i in range(2,len(acc)-1) if acc[i]>lim and D[a+1+i]>2.2*np.median(D[a+1:b])]
        for i in hits[:4]: say('jump in the movement',a+i,a+i+2,f'{ids[k] if k<len(ids) else k}: the picture moves {acc[i]*100:.1f} % of its width out of step')
        dup=[i for i in range(a+2,b-1) if D[i]<.08 and D[i-1]>.5 and D[i+1]>.5]
        if len(dup)>.25*(b-a): say('drawn on twos',a,b-1,f'{ids[k] if k<len(ids) else k}: every {round((b-a)/max(1,b-a-len(dup)))}. picture is new, evenly: a style, or half the frame rate by mistake?')
        elif dup: say('doubled frame',dup[0]-1,dup[0]+1,f'{len(dup)} frame(s) repeat the one before while the picture moves: stutter')
        life=[]
        for i in range(a,b-step,step):
            dx,dy,q=shift(G[i],G[i+step]); s=np.roll(G[i],(round(dy*W),round(dx*W)),(0,1)) if q>.04 else G[i]; e=np.abs(s-G[i+step])[6:-6,6:-6]; c=e[:e.shape[0]//8*8,:e.shape[1]//8*8].reshape(e.shape[0]//8,8,-1,8).mean((1,3)); life.append(float((c>5).mean()))
        still=run=0; at=a
        for i in range(a+1,b):
            run=run+1 if D[i]<.12 else 0
            if run>still: still,at=run,i
        if still>fps*A['still_s']: say('standstill',at-still,at,f'{still/fps:.1f} s without any change')
        g=G[a:b]; dark,burnt=float((g<6).mean()),float((g>250).mean()); sh=dict(id=ids[k] if k<len(ids) else str(k),frames=[a,b-1],seconds=round((b-a)/fps,2),brightness_stops=round(float(np.median(ev[a:b])),2),camera_widths_per_s=round(float(np.abs(V).sum(1).mean()*fps),3) if len(V) else 0,moving_share=round(float(np.mean(life)) if life else 0,3),dark=round(dark,2),burnt_out=round(burnt,3)); shots.append(sh)
        if dark>A['dark']: say('dark',a,b-1,f'{sh["id"]}: {dark*100:.0f} % of the picture is black')
        if burnt>A['burnt']: say('burnt out',a,b-1,f'{sh["id"]}: {burnt*100:.0f} % of the picture is white')
        if sh['moving_share']<A['life'] and b-a>2*fps: say('little life',a,b-1,f'{sh["id"]}: beside the camera only {sh["moving_share"]*100:.1f} % of the picture moves')
    for p,q in zip(shots,shots[1:]):
        d=q['brightness_stops']-p['brightness_stops']
        if abs(d)>A['stops']: say('brightness across a cut',p['frames'][1],q['frames'][0],f'{p["id"]} to {q["id"]}: {d:+.1f} stops; one place at one time differs by about half a stop')
    snd=None
    if F.sound:
        r,x=F.sound; mono=x.mean(1); w=int(r*.02); lv=20*np.log10(np.sqrt(np.convolve(mono**2,np.ones(w)/w,'same')[::w//2])+1e-6); snd=dict(seconds=round(len(x)/r,2),peak=round(float(np.abs(x).max()),3),loud_db=round(float(np.percentile(lv,90)),1),quiet_db=round(float(np.percentile(lv,10)),1),clipped=int((np.abs(x)>.999).sum()))
        if snd['peak']<.01: say('sound',0,0,'the sound track is silent')
        if snd['clipped']>20: say('sound clipped',0,0,f'{snd["clipped"]} samples are cut off at full scale')
        if abs(len(x)/r-n/fps)>.15: say('sound',0,0,f'sound {len(x)/r:.2f} s, picture {n/fps:.2f} s')
        t0=0
        for q in (scene or {}).get('shots',[]):
            for e in q.get('events',[]):
                if e.get('kind') and e.get('sound',True):
                    i=int((t0+e['t'])*r/(w//2)); before=lv[max(0,i-8):max(1,i-1)]; after=lv[max(0,i-2):i+7]
                    if len(before) and len(after) and after.max()-np.median(before)<A['sound_db']: i=round((t0+e['t'])*fps); say('sound not heard',i,i,f'{e["kind"]}: nothing gets louder at its moment. Missing, late, or drowned by what runs under it?')
            t0+=q['seconds']
    elif scene: say('sound',0,0,'the film has no sound')
    if scene:                                                                 # what the plan means so is not a question
        t=0; calm=[]
        for x in scene['shots']:
            m=x.get('meant',[]); e=t+x['seconds']; sud=[t+q['t'] for q in x.get('events',[]) if q.get('sudden')]
            calm+=[f for f in found if t-.05<=f['seconds'][1]<=e+.05 and (m is True or f['kind'] in m or 'sound' in m and f['kind'].startswith('sound') or f['kind'] in('flash','light that switches','cut that is not planned','jump in the movement') and any(q-.1<=f['seconds'][0]<=q+.35 for q in sud))]; t=e
        off=scene.get('ask',{}).get('off',[]); found=[f for f in found if not any(f is c for c in calm) and f['kind'] not in off]
    return dict(frames=n,fps=fps,seconds=round(n/fps,2),cuts=[T(c) for c in cuts],shots=shots,sound=snd,found=sorted(found,key=lambda f:f['frames'][0]))
def label(im,t):
    d=ImageDraw.Draw(im); d.rectangle([0,0,8+7*len(t),15],fill='black'); d.text((4,2),t,fill='white'); return im
def cell(F,i,w): a=F[i].convert('RGB'); a=a.resize((w,round(w*a.height/a.width)),Image.LANCZOS); return label(a,f'{i/F.fps:.2f} s')
def grid(rows,path,gap=4):
    if not rows: return
    w,h=rows[0][0].size; im=Image.new('RGB',(max(len(r) for r in rows)*(w+gap)-gap,len(rows)*(h+gap)-gap),'#111')
    for y,r in enumerate(rows):
        for x,c in enumerate(r): im.paste(c,(x*(w+gap),y*(h+gap)))
    im.save(path,quality=88)
def sheets(F,R,out):
    os.makedirs(out,exist_ok=True); rows=[]
    for s in R['shots']:
        a,b=s['frames']; c=[cell(F,round(a+(b-a)*k/11),300) for k in range(12)]; label(c[0],f'{s["id"]}  {a/F.fps:.2f} s'); rows+=[c[:6],c[6:]]
    grid(rows,out+'/shots.jpg'); grid([[cell(F,p['frames'][1],640),cell(F,q['frames'][0],640)] for p,q in zip(R['shots'],R['shots'][1:])],out+'/cuts.jpg')
    P=[f for f in R['found'] if f['frames'][1]>0 and f['frames'][1]-f['frames'][0]<4][:14]; grid([[cell(F,i,300) for i in range(max(0,f['frames'][0]-1),max(0,f['frames'][0]-1)+5)] for f in P],out+'/look.jpg')
def option(a,n,d=None):
    if n in a: i=a.index(n); v=a[i+1]; del a[i:i+2]; return v
    return d
if __name__=='__main__':
    a=sys.argv[1:]; {'-h','--help','help'}&set(a) and sys.exit(__doc__); sc=option(a,'--scene'); out=option(a,'--out','check'); fps=float(option(a,'--fps',30))
    if not a: sys.exit(__doc__)
    F=Film(a[0],fps); R=study(F,json.load(open(sc,encoding='utf8')) if sc else None); sheets(F,R,out); json.dump(R,open(out+'/check.json','w',encoding='utf8'),indent=1); F.close()
    print(f'{R["frames"]} frames, {R["seconds"]} s, {len(R["shots"])} shots -> {out}')
    for s in R['shots']: print('  {id}: {seconds} s, brightness {brightness_stops}, camera {camera_widths_per_s} widths/s, moves {moving_share}'.format(**s))
    for f in R['found']: print(f'  {f["seconds"][0]:.2f} s  {f["kind"]}: {f["say"]}')
