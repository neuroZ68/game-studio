"""The plan of a cutscene, checked and drawn before anything is built.   python plan.py scene.json [more.json ...] --out folder
Writes for each plan: shots.jpg (start, middle, end of every shot as blocks through its lens, and the floor from above), cuts.jpg (last
picture beside the next first one), plan.json (every number), READ.md (questions for a reader who does not know the story).
Where to put a camera, if you would rather say what it should see:
    python plan.py scene.json --place nell.eyes close 35 --at 13          her face, 35 degrees round from her front, on the side of the line where the first shot stands
    python plan.py scene.json --place nell.eyes medium over:tom           over Tom's shoulder          python plan.py scene.json --place nell+tom medium   both of them
  who: a name from cast or things, .eyes for the face, two with +. How much: close, medium, wide or the height of the picture in metres. --lens 75, --high 10 (degrees from
  above, minus from below), --other-side, --at SECONDS of the scene. Prints a camera key to paste and draws place.jpg.
Lips that say the lines: python plan.py scene.json --lines mara > mara_talk.json     one movement for every line of hers, as kits/people/moves.py wants them
    (blender -b --python moves.py -- mara.glb mara_talking.glb mara_talk.json); the players play talk_SHOT_NUMBER by themselves when the line comes.
With several plans the sheets are also laid out under neutral letters in folder/choose, for a blind choice.
What it flags is a question, not a verdict: rules are broken on purpose in many good films. The numbers behind the questions stand in ASK; a scene
file may bring its own ("ask": {"alike_angle": 20}) or drop a question ("ask": {"off": ["same size", "pan"]}); a shot answers with "meant": ["standstill"]. Needs numpy and Pillow. Format: FORMAT.md beside this file."""
import json,math,os,re,sys,random
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ASK=dict(alike_angle=30.,alike_scale=1.4,axis_margin=12.,still_seconds=6.,still_sweep=3.,same_size_run=3,pan=.45,words=(.6,3.4),letters=17.,near=.35,close=.85,medium=2.,head=(-.05,.62),lens_near=1.,eyes_miss=30.,neck=75.,sharp_mm=60.,new_place=1.5)
V=lambda *a:np.array(a,float)
def turned(a,b,f):
    """between two directions, the short way round"""
    u=a.get('turn',0); return math.radians(u+((b.get('turn',u)-u+180)%360-180)*f)
class Scene:
    def __init__(s,d):
        if isinstance(d,str): d=json.load(open(d,encoding='utf8'))
        s.d=d; s.ask={**ASK,**d.get('ask',{})}; s.fps=d.get('fps',30); s.size=d.get('size',[1920,1080]); s.aspect=s.size[0]/s.size[1]; s.cast=d.get('cast',{}); s.things={k:dict(lo=np.minimum(*map(np.array,b)).astype(float),hi=np.maximum(*map(np.array,b)).astype(float),keys=v.get('keys') if isinstance(v,dict) else None) for k,v in d.get('things',{}).items() for b in [v['box'] if isinstance(v,dict) else v]}
        s.shots=d['shots']; t=f=0
        for x in s.shots:                                                      # a word is enough where a table is meant
            if isinstance(x.get('transition'),str): x['transition']={'kind':x['transition'],'seconds':1}
        for x in s.shots: x['f0']=f; x['t0']=t=x.get('from',t); t+=x['seconds']*x.get('speed',1); f+=x['seconds']
        s.total=f
    when=lambda s,x,t:x['t0']+t*x.get('speed',1)                              # moment of the shot -> moment of the scene
    def thing(s,n,T):
        q=s.things[n]; P=np.array([[(q['lo'],q['hi'])[i>>k&1][k] for k in range(3)] for i in range(8)]); K=q['keys']
        if K:
            i=max([k for k in range(len(K)) if K[k]['t']<=T+2e-4],default=0); a=K[i]; b=K[min(i+1,len(K)-1)]; f=0 if b['t']<=a['t'] or b.get('cut') else min(1,max(0,(T-a['t'])/(b['t']-a['t']))); w=turned(a,b,f); c=(q['lo']+q['hi'])/2; d=P-c; P=np.stack([d[:,0]*math.cos(w)+d[:,2]*math.sin(w),d[:,1],d[:,2]*math.cos(w)-d[:,0]*math.sin(w)],1)+c+np.array(a.get('at',[0,0,0]),float)*(1-f)+np.array(b.get('at',[0,0,0]),float)*f
        return P                                                          # eight corners
    def heading(s,n,T):
        K=s.things[n]['keys']
        if not K: return 0.
        i=max([k for k in range(len(K)) if K[k]['t']<=T+2e-4],default=0); a=K[i]; b=K[min(i+1,len(K)-1)]; return turned(a,b,0 if b['t']<=a['t'] or b.get('cut') else min(1,max(0,(T-a['t'])/(b['t']-a['t']))))
    def person(s,n,T,deep=True):
        c=s.cast[n]; K=c['keys']; h=c.get('height',1.75); i=max([k for k in range(len(K)) if K[k]['t']<=T+2e-4],default=0); a=K[i]; b=K[min(i+1,len(K)-1)]; f=0 if b['t']<=a['t'] or b.get('cut') else min(1,max(0,(T-a['t'])/(b['t']-a['t'])))
        mix=lambda n,d:(lambda u,v:u*(1-f)+v*f)(*(np.asarray(k.get(n,d),float) for k in (a,b))); p=mix('at',None); w=turned(a,b,f); face=V(math.sin(w),0,math.cos(w)); low=float(mix('sits',c.get('sits',0))); ey=c.get('eyes') or a.get('eyes') or b.get('eyes')
        eyes=p+V(0,h*.936-low,0)+face*.09
        if ey: q=mix('eyes',c.get('eyes') or ey); eyes=p+V(face[2],0,-face[0])*q[0]+V(0,q[1],0)+face*q[2]          # lying, riding, a dragon: where the eyes are is said
        g=next((k['look'] for k in K[i::-1] if 'look' in k),None) if deep else None; gaze=face if g is None else (lambda d:d/max(1e-6,np.linalg.norm(d)))(s.point(g,T,False)-eyes)
        return dict(at=p,face=face,h=h,eyes=eyes,mid=p+V(0,h*.55-low,0) if not ey else p+(eyes-p)*.6,turn=w,do=a.get('do',''),gaze=gaze)
    def point(s,x,T,deep=True):
        if isinstance(x,str):
            n,_,part=x.partition('.')
            if n in s.cast: q=s.person(n,T,deep); return q['eyes'] if part=='eyes' else q['mid']
            if n in s.things: return s.thing(n,T).mean(0)
            raise SystemExit(f'"{x}" is neither in cast nor in things')
        return np.array(x,float)
    def focus(s,x,t):
        f=x.get('focus') or (x.get('see') or [None])[0]
        if f is None: return None
        T=s.when(x,t)
        if isinstance(f,list) and f and isinstance(f[0],dict):
            i=max([k for k in range(len(f)) if f[k]['t']<=t],default=0); a=f[i]; b=f[min(i+1,len(f)-1)]; w=0 if b['t']<=a['t'] else min(1,max(0,(t-a['t'])/(b['t']-a['t']))); w=w*w*(3-2*w); return s.point(a['on'],T)*(1-w)+s.point(b['on'],T)*w
        return s.point(f,T)
    def camera(s,x,t):
        if not x.get('camera'):                                                # nothing said: what these eyes see
            if x.get('eyes_of') not in s.cast: raise SystemExit(f'shot {x.get("id")} needs a camera, or eyes_of with a name from cast')
            p=s.person(x['eyes_of'],s.when(x,t)); return Cam(p['eyes'],p['eyes']+p['gaze']*2,float(x.get('lens',35)),0.,s.aspect)
        K=x['camera']; T=x['seconds']; q=min(1,max(0,t/T)); e=x.get('ease','through'); u=t if e=='through' or len(K)<2 else (1.4*t if t<0 else T+.6*(t-T) if t>T else .6*t+.4*T*(1-(1-q)**2)) if e=='settle' else T*q*q*(3-2*q)
        def val(k):
            at=np.array(k['at'],float)
            if k.get('on'):
                W=s.when(x,t); body=k['on'] in s.cast
                if k.get('turns'): w=s.person(k['on'],W)['turn'] if body else s.heading(k['on'],W); at=V(at[0]*math.cos(w)+at[2]*math.sin(w),at[1],at[2]*math.cos(w)-at[0]*math.sin(w))
                at=at+(s.person(k['on'],W)['at'] if body else s.thing(k['on'],W).mean(0))
            return np.concatenate([at,s.point(k['look'],s.when(x,t)),[k.get('lens',x.get('lens',35)),k.get('roll',0)]])
        P=[val(k) for k in K]; ts=[k.get('t',0) for k in K]; n=len(K)
        if n==1: v=P[0]
        else:
            m=[(P[min(i+1,n-1)]-P[max(i-1,0)])/max(1e-6,ts[min(i+1,n-1)]-ts[max(i-1,0)]) for i in range(n)]
            i=min(n-2,max([k for k in range(n) if ts[k]<=u],default=0)); d=max(1e-6,ts[i+1]-ts[i]); w=(u-ts[i])/d
            if w>1 or w<0: v=P[i+1]+m[i+1]*(u-ts[i+1]) if w>1 else P[0]+m[0]*(u-ts[0])
            else: v=(2*w**3-3*w*w+1)*P[i]+(w**3-2*w*w+w)*d*m[i]+(3*w*w-2*w**3)*P[i+1]+(w**3-w*w)*d*m[i+1]
        return Cam(v[:3],v[3:6],float(v[6]),float(v[7]),s.aspect)
class Cam:
    def __init__(s,at,look,lens,roll,aspect):
        s.at,s.look,s.lens,s.roll,s.aspect=at,look,lens,roll,aspect; f=look-at; s.dist=np.linalg.norm(f); f=f/max(1e-9,s.dist); r=np.cross(f,V(0,1,0)) if abs(f[1])<.9999 else np.cross(f,V(0,0,-1)); r=r/max(1e-9,np.linalg.norm(r)); u=np.cross(r,f); a=math.radians(roll); s.f,s.r,s.u=f,r*math.cos(a)+u*math.sin(a),u*math.cos(a)-r*math.sin(a); s.k=lens/18
    def see(s,p):
        d=np.asarray(p,float)-s.at; z=d@s.f; return (d@s.r*s.k/max(z,1e-3),d@s.u*s.k*s.aspect/max(z,1e-3),z)                                     # -1..1 across, -1..1 up, metres deep
    inside=lambda s,p,m=1.:(lambda q:q[2]>.05 and abs(q[0])<=m and abs(q[1])<=m)(s.see(p))
ang=lambda a,b:math.degrees(math.acos(max(-1,min(1,float(a@b/max(1e-9,np.linalg.norm(a)*np.linalg.norm(b)))))))
def load(line):
    """words and letters of a line; signs of scripts without spaces count as two letters"""
    big=sum(ord(c)>0x2e7f for c in line); return (len(line.split()) if big<3 else big/1.6),len(line)+big
def between(S,p,q,T,but=()):
    """the first thing that stands between two points"""
    d=q-p
    for n in S.things:
        if n in but or S.d['things'][n].get('clear') if isinstance(S.d['things'][n],dict) else n in but: continue
        P=S.thing(n,T); lo,hi=P.min(0),P.max(0); e=np.where(abs(d)<1e-9,1e-9,d); a,b=(lo-p)/e,(hi-p)/e; t0,t1=np.minimum(a,b).max(),np.maximum(a,b).min()
        if t0<t1 and t0>.01 and t1<.985: return n
def size_of(S,x,c,t):
    """what the frame holds at its subject: height in metres"""
    p=S.focus(x,t); z=c.see(p)[2] if p is not None else c.dist; h=2*z/(c.k*c.aspect); return h,('close' if h<S.ask['close'] else 'medium' if h<S.ask['medium'] else 'wide')
def check(S):
    own=S.d.get('ask',{}); ASK=S.ask; flags=[]; rows=[]; meant={x['id']:x.get('meant',[]) for x in S.shots}; F=lambda w,k,t:k in own.get('off',[]) or any(meant.get(i) is True or k in (meant.get(i) or []) for i in w.replace('|',' ').split()[-1:]) or flags.append(dict(where=w,kind=k,say=t))
    for x in S.shots:
        n,T=x['id'],x['seconds']; ts=np.linspace(0,T,max(3,int(T*6)+1)); cams=[S.camera(x,t) for t in ts]; a,m,b=cams[0],cams[len(cams)//2],cams[-1]; h,sz=size_of(S,x,m,T/2)
        row=dict(id=n,seconds=T,about=x.get('about'),why=x.get('why'),lens=[round(a.lens,1),round(b.lens,1)],size_wanted=x.get('size'),size_measured=sz,frame_height_m=round(h,2))
        if not x.get('about') or not x.get('why'): F(n,'no reason','say in `about` what the picture is about and in `why` what the shot adds')
        if x.get('size') in('close','medium','wide') and x['size']!=sz: F(n,'size',f'meant as {x["size"]}, but where its subject stands the picture is {h:.2f} m high: {sz} (close is under {ASK["close"]}, medium under {ASK["medium"]}, wide above)')
        for who in x.get('see',[]):
            pt=lambda t:S.point(who+'.eyes' if who in S.cast else who,S.when(x,t)); there=[c.inside(pt(t),.97) for t,c in zip(ts,cams)]; row.setdefault('seen',{})[who]=[round(float(ts[there.index(True)]),1),round(float(ts[len(ts)-1-there[::-1].index(True)]),1)] if any(there) else None
            if sum(there)<.4*len(there): F(n,'out of frame',f'{who} should be seen, but is in the picture for only {sum(there)*100//len(there)} % of the shot (--place {who} finds a camera that sees them)')
            wall=[between(S,c.at,pt(t),S.when(x,t),(who,)) for t,c in ((0,a),(T/2,m),(T,b)) if c.inside(pt(t))]
            if len(wall)>1 and all(wall) or len(wall)==1 and wall[0]: F(n,'hidden',f'{wall[0]} stands between the camera and {who} ("clear": true in the thing if one sees through it)')
            if who in S.cast and who!=str(x.get('focus','')).split('.')[0]:
                for t,c in ((0,a),(T/2,m),(T,b)):
                    if not c.inside(pt(t)): continue
                    for o in S.cast:
                        if o==who: continue
                        e=pt(t); q=S.person(o,S.when(x,t)); d=e-c.at; L=np.linalg.norm(d); w=(q['eyes']-c.at)@d/L
                        if .2<w<L-.2 and np.linalg.norm(c.at+d/L*w-q['eyes'])<.13: F(n,'hidden',f'{o} stands in front of the face of {who} at {t:.1f} s'); break
        fo=str(x.get('focus','')).split('.')[0]
        if sz!='wide' and fo in S.cast:
            y=m.see(S.person(fo,S.when(x,T/2))['eyes'])[1]
            if not ASK['head'][0]<y<ASK['head'][1]: F(n,'headroom',f'the eyes of {fo} are {50-50*y:.0f} % down from the upper edge (under 0: above the picture); a face usually sits between 20 and 50. A `look` that lies lower lifts the face in the picture; "{fo}.eyes" puts the eyes in the middle, "{fo}" alone aims at the belt')
        for t,c in zip(ts,cams):
            hit=[k for k in S.things for P in [S.thing(k,S.when(x,t))] if ((c.at>P.min(0)-.03)&(c.at<P.max(0)+.03)).all()]+[k for k in S.cast for q in [S.person(k,S.when(x,t))] if k!=x.get('eyes_of') and np.linalg.norm((c.at-q['at'])[[0,2]])<ASK['near'] and c.at[1]<q['at'][1]+q['h']+.2]
            if S.d.get('ground',0) is not None and c.at[1]<S.d.get('ground',0)+.03: hit.append('the ground ("ground": null where there is none)')
            if hit: F(n,'camera inside',f'the camera is in or against {hit[0]} at {t:.1f} s'); break
        if S.cast:                                                             # does somebody cover the face it is about, or walk through the lens?
            cover={}
            for t,c in zip(ts,cams):
                e=S.person(fo,S.when(x,t))['eyes'] if fo in S.cast else None
                for o in S.cast:
                    if o in(fo,x.get('eyes_of')): continue
                    q=S.person(o,S.when(x,t)); v=q['eyes']-c.at; z=float(v@c.f); w=c.see(q['eyes']-V(0,.25,0)); d=(e if e is not None else c.look)-c.at; L=np.linalg.norm(d); k=float((q['mid']+(q['eyes']-q['mid'])*.7-c.at)@d/L); near=.15<z<ASK['lens_near'] and abs(w[0])<.8; over=e is not None and .15<k<L-.3 and np.linalg.norm((c.at+d/L*k-q['at'])[[0,2]])<.27 and c.at[1]+(d/L*k)[1]<q['at'][1]+q['h']
                    if near and not str(x.get('camera',[{}])[0].get('on',''))==o or over: cover.setdefault(o,[]).append(t)
            for o,L in cover.items():
                if len(L)>=2 and len(L)<len(ts)*.9: F(n,'walks through the picture',f'{o} passes close in front of the lens'+(f' or of the face of {fo}' if fo in S.cast else '')+f' from {L[0]:.1f} to {L[-1]:.1f} s')
        turn=[ang(p.f,q.f) for p,q in zip(cams,cams[1:])]; fov=2*math.degrees(math.atan(1/m.k)); pan=max(turn)/(ts[1]-ts[0])/fov; way=sum(np.linalg.norm(p.at-q.at) for p,q in zip(cams,cams[1:])); sweep=sum(turn)+math.degrees(way/max(.3,m.dist)); row.update(pan_widths_per_s=round(pan,2),camera_way_m=round(float(way),2))
        if pan>ASK['pan']: F(n,'pan',f'the view turns {pan:.2f} picture widths a second: above about {ASK["pan"]} the eye loses things')
        alive=len(x.get('moves',[]))+len(x.get('events',[]))
        if T>=ASK['still_seconds'] and alive<=1 and sweep<ASK['still_sweep']: F(n,'standstill',f'{T} s with {alive} thing that moves and a camera that hardly does')
        ev=sorted(x.get('events',[]),key=lambda e:e['t'])
        for e in ev:
            if not 0<=e['t']<=T: F(n,'event',f'an event at {e["t"]} s lies outside the shot of {T} s')
            if e.get('line'):
                d=e.get('until',T)-e['t']; w,letters=load(e['line']); r=w/max(.1,d)
                if w>3 and not ASK['words'][0]<=r<=ASK['words'][1]: F(n,'speech',f'"{e["line"][:34]}": {w:.0f} words in {d:.1f} s = {r:.1f} a second; most people speak 2 to 3')
                if letters/max(.1,d+.4)>ASK['letters']: F(n,'subtitle',f'"{e["line"][:34]}" cannot be read in {d:.1f} s')
                if e.get('until',T)>T+.01 and not e.get('over'): F(n,'speech','a line runs past the end of the shot ("over": true if the voice goes on across the cut)')
        ax=x.get('axis',S.d.get('axis')) or []
        for e in ev:
            if e.get('line') and e.get('who') in ax and len(ax)==2 and 'look' not in e:
                T0=S.when(x,min(T,e['t']+.3)); a1=S.person(e['who'],T0); o=S.person(ax[1-ax.index(e['who'])],T0); g=ang(a1['gaze'],o['eyes']-a1['eyes']); b=ang(a1['face'],(o['eyes']-a1['eyes'])*V(1,0,1))
                if g>ASK['eyes_miss']: F(n,'eyes do not meet',f'{e["who"]} speaks, but looks {g:.0f} degrees past the other ("look" in the cast keys)')
                elif b>ASK['neck']: F(n,'neck',f'{e["who"]} looks at the other, but the body stands {b:.0f} degrees turned away: turn the body or the feet')
        p=S.focus(x,T/2)
        if p is not None and x.get('fstop'):
            z=m.see(p)[2]*1000; f=m.lens; H=f*f/(x['fstop']*.024)+f; lo=z*(H-f)/(H+z-2*f); hi=z*(H-f)/(H-z) if z<H else 1e9; row['sharp_m']=[round(lo/1000,2),round(hi/1000,2) if hi<1e8 else 'far']
            if (hi-lo)<ASK['sharp_mm'] and fo in S.cast: F(n,'focus',f'only {hi-lo:.0f} mm are sharp: one eye, not a face; close the aperture or step back')
        rows.append(row)
    cuts=[]
    for x,y in zip(S.shots,S.shots[1:]):
        ax=y.get('axis',S.d.get('axis')); c1,c2=S.camera(x,x['seconds']),S.camera(y,0); T=y['t0']; same=abs(S.when(x,x['seconds'])-T)<1e-6 and not (y.get('transition') or {}).get('seconds'); n=f'{x["id"]} | {y["id"]}'; h1,s1=size_of(S,x,c1,x['seconds']); h2,s2=size_of(S,y,c2,0); r=max(h1,h2)/min(h1,h2); a=ang(c1.f,c2.f); p1,p2=S.focus(x,x['seconds']),S.focus(y,0); near=p1 is not None and p2 is not None and np.linalg.norm(p1-p2)<max(h1,h2)*S.aspect*.5
        cut=dict(names=n,angle=round(a,1),scale=round(r,2),same_subject=bool(near))
        if same and near and r<ASK['alike_scale'] and a<ASK['alike_angle']: F(n,'too alike',f'the same subject, {a:.0f} degrees and a scale of {r:.2f} apart: reads as a jump. 30 degrees or a clearly other size')
        if same and ax and all(k in S.cast for k in ax):
            P,Q=(S.person(k,T)['at'] for k in ax); d=(Q-P)*V(1,0,1); d=d/max(1e-6,np.linalg.norm(d)); side=lambda c:math.degrees(math.asin(max(-1,min(1,np.cross(d,(c.at-(P+Q)/2)*V(1,0,1)/max(1e-6,np.linalg.norm((c.at-(P+Q)/2)*V(1,0,1))))[1]))))
            u,w=side(c1),side(c2); cut['side']=[round(u),round(w)]
            if u*w<0 and min(abs(u),abs(w))>ASK['axis_margin']: F(n,'crosses the line',f'the camera changes the side of {ax[0]} and {ax[1]}: left and right swap')
        far=max([float(np.linalg.norm(S.person(k,T+.01)['at']-S.person(k,S.when(x,x['seconds'])-.02)['at'])) for k in S.cast],default=0)
        if same and far>ASK['new_place'] and any(e.get('line') and e.get('until',0)>x['seconds']-.1 for e in x.get('events',[])): F(n,'new place in mid-sentence',f'the people stand {far:.1f} m elsewhere after the cut while a line still runs: does one see how they got there? A picture of the way, or the end of the line, helps')
        cuts.append(cut)
    sizes=[r['size_measured'] for r in rows]; k=ASK['same_size_run']
    for i in range(len(sizes)-k+1):
        if len(set(sizes[i:i+k]))==1 and (i==0 or sizes[i-1]!=sizes[i]): F(' '.join(r['id'] for r in rows[i:i+k]),'same size',f'{k} pictures of one size in a row ({sizes[i]})')
    for x in [x for x in S.shots if x.get('camera')]:                          # a camera that would answer: beside the question, not in the manual
        mine=[f for f in flags if f['where']==x['id'] and f['kind'] in('size','out of frame','headroom','camera inside','hidden','focus') or f['kind']=='crosses the line' and f['where'].endswith('| '+x['id'])]
        see=[n for n in x.get('see',[]) if n in S.cast]; fo=str(x.get('focus') if isinstance(x.get('focus'),str) else (see or x.get('see') or [''])[0]).split('.')[0]; who='+'.join(see[:2]) if len(see)>1 else fo+'.eyes' if fo in S.cast else fo
        if not mine or not who or who.split('.')[0].split('+')[0] not in {**S.cast,**S.things}: continue
        T=S.when(x,x['seconds']/2); best=None
        for way in ('35','20','55','75','10','100'):
            key,_=place(S,who,x.get('size','medium'),way,T); p=V(*key['at']); q=S.point(who.split('+')[0],T)
            if not between(S,p,q,T,(fo,)) and not any(((p>P.min(0)-.05)&(p<P.max(0)+.05)).all() for n in S.things for P in [S.thing(n,T)]) and all(np.linalg.norm((p-S.person(n,T)['at'])[[0,2]])>.4 for n in S.cast): best=(way,key); break
        if best: mine[-1]['try']=f'"lens": {best[1]["lens"]}, "camera": [{{"t": 0, "at": {best[1]["at"]}, "look": {best[1]["look"]}}}]   (--place {who} {x.get("size","medium")} {best[0]} --at {T:.1f}; other ways round: another number, over:NAME)'
    return dict(title=S.d.get('title'),seconds=S.total,shots=rows,cuts=cuts,flags=flags)
def place(S,who,much,way='35',T=0.,lens=None,high=0.,other=False):
    """a camera that sees this"""
    names=[n.split('.')[0] for n in who.split('+')]; face=who.endswith('.eyes'); h={'close':.5,'medium':1.3,'wide':3.4}.get(much) or (float(much) if re.fullmatch(r'[\d.]+',str(much)) else 1.3); lens=lens or (75 if h<.85 else 50 if h<2 else 32); k=lens/18; P=[S.point(n if n in S.things else n+'.eyes',T) for n in names]; mid=sum(P)/len(P); ax=S.d.get('axis') or []
    front=S.person(names[0],T)['face'] if names[0] in S.cast and len(names)==1 else V(0,0,1); flat=lambda v:(v*V(1,0,1))/max(1e-6,np.linalg.norm(v*V(1,0,1)))
    line=(S.person(ax[0],T)['at'],S.person(ax[1],T)['at']) if len(ax)==2 and all(n in S.cast for n in ax) else None; side=1
    if line:                                                                   # the side on which the first camera stands: it has shown the player where left is
        along=flat(line[1]-line[0]); c=(line[0]+line[1])/2; w=lambda q:float(np.cross(along,flat(q-c))[1]); side=next((1 if v>0 else -1 for v in (w(S.camera(x,0).at) for x in S.shots if x.get('camera')) if abs(v)>.2),1); side=-side if other else side
    z=h*k*S.aspect/2
    if way.startswith('over:'):
        o=S.person(way[5:],T); d=flat(mid-o['at']); r_=np.cross(d,V(0,1,0)); cand=[o['eyes']-d*.95+r_*q*.3+V(0,.05,0) for q in (1,-1)]; at=next((q for q in cand if not line or w(q)*side>0),cand[0]); z=np.linalg.norm(mid-at); k=2*z/(h*S.aspect); lens=round(k*18) if lens is None else lens
    else:
        if len(names)>1:
            d2=P[1]-P[0]; a=flat(np.cross(d2,V(0,1,0))); front=a if not line or w(mid+a*3)*side>0 else -a; gap=np.linalg.norm(d2*V(1,0,1)); z=max(z,(gap+.9)*k/2); way='0' if way=='35' else way
        elif other and not line: way=str(-float(way))
        def around(g): g=math.radians(g); return V(front[0]*math.cos(g)+front[2]*math.sin(g),0,front[2]*math.cos(g)-front[0]*math.sin(g))
        g=float(way); more=[g]+(sorted(range(0,181,10),key=lambda k:abs(k-g)) if line and len(names)==1 else []); dr=next((q for k in more for q in (around(k),around(-k)) if not line or w(mid+q*z)*side>.02),around(g)); e=math.radians(high); at=mid+(dr*math.cos(e)+V(0,math.sin(e),0))*z
    hh=2*np.linalg.norm(mid-at)/(k*S.aspect); look=mid-V(0,.14*hh if (face or len(names)>1 or names[0] in S.cast) and hh<2.2 else 0 if names[0] in S.things else .3*hh,0)
    return dict(at=[round(float(q),2) for q in at],look=[round(float(q),2) for q in look],lens=int(lens)),hh
# ---------------------------------------------------------------- drawing
def font(n,text=''):
    for f in (('msyh.ttc','YuGothM.ttc','malgun.ttf','NotoSansCJK-Regular.ttc','PingFang.ttc') if any(ord(c)>0x2e7f for c in text) else ())+('arial.ttf','DejaVuSans.ttf','Arial.ttf'):
        try: return ImageFont.truetype(f,n)
        except OSError: pass
    return ImageFont.load_default()
COL=['#e8a33d','#5aa9e6','#7bd389','#e36588','#b39ddb','#f2e863']
def hull(P):
    P=sorted(set(P)); t=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]); H=[]
    for Q in (P,P[::-1]):
        k=len(H)
        for p in Q:
            while len(H)-k>=2 and t(H[-2],H[-1],p)<=0: H.pop()
            H.append(p)
        H.pop()
    return H
def frame(S,x,t,w=480,label=True):
    c=S.camera(x,t); h=round(w/S.aspect); im=Image.new('RGB',(w,h),'#23272e'); d=ImageDraw.Draw(im); T=S.when(x,t); px=lambda p:(lambda q:(w/2+q[0]*w/2,h/2-q[1]*h/2,q[2]))(c.see(p)); f=font(max(10,w//38))
    def line(p,q,col,wd=1):
        p,q=np.array(p,float),np.array(q,float); a,b=c.see(p)[2],c.see(q)[2]
        if a<.05 and b<.05: return
        if a<.05: p=p+(q-p)*(.05-a)/(b-a)
        if b<.05: q=q+(p-q)*(.05-b)/(a-b)
        a,b=px(p),px(q); d.line([np.clip(a[0],-9e3,9e3),np.clip(a[1],-9e3,9e3),np.clip(b[0],-9e3,9e3),np.clip(b[1],-9e3,9e3)],fill=col,width=wd)
    for g in range(-12,13): line((g,0,-12),(g,0,12),'#323842'); line((-12,0,g),(12,0,g),'#323842')
    for n,P in sorted(((k,S.thing(k,T)) for k in S.things),key=lambda k:-np.linalg.norm(k[1].mean(0)-c.at)):
        for i in range(8):
            for k in range(3):
                if not i>>k&1: line(P[i],P[i|1<<k],'#8a93a3')
        q=px(P.mean(0))
        if q[2]>.05 and label: d.text((q[0],q[1]),n,fill='#aab3c2',font=f,anchor='mm')
    for i,n in sorted(enumerate(S.cast),key=lambda k:-np.linalg.norm(S.person(k[1],T)['at']-c.at)):
        p=S.person(n,T); col=COL[i%6]; z=c.see(p['eyes'])[2]
        if z<.05: continue
        u=w/2*c.k/z; head=px(p['eyes']-p['face']*.09+V(0,.02,0)); side=np.cross(V(0,1,0),p['face']); sh=p['eyes']*V(1,0,1)-p['face']*.09+V(0,p['eyes'][1]-.27,0); foot=p['at']
        body=[px(q) for g in (.12,-.12) for q in (sh+side*.22+p['face']*g,sh-side*.22+p['face']*g,foot-side*.15+p['face']*g,foot+side*.15+p['face']*g)]
        if all(q[2]>.05 for q in body): d.polygon(hull([(q[0],q[1]) for q in body]),outline=col,fill='#2f3540')
        d.ellipse([head[0]-.085*u,head[1]-.12*u,head[0]+.085*u,head[1]+.12*u],outline=col,fill='#3b424e',width=2); a,b=px(p['eyes']),px(p['eyes']+p['gaze']*.16)
        d.line([a[0],a[1],b[0],b[1]],fill=col,width=max(2,int(.02*u)))
        if label: d.text((head[0],head[1]-.15*u),n,fill=col,font=f,anchor='md')
    say=[e for e in x.get('events',[]) if e.get('line') and e['t']<=t<=e.get('until',x['seconds'])]
    if say: s=say[0]['line']; d.text((w/2,h-8),s if len(s)<60 else s[:58]+'..',fill='white',font=font(max(10,w//38),s),anchor='md',stroke_width=2,stroke_fill='black')
    return im
def floor(S,x,w,h):
    im=Image.new('RGB',(w,h),'#1a1d22'); d=ImageDraw.Draw(im); T=x['t0']; pts=[S.camera(x,t).at for t in (0,x['seconds'])]+[S.person(n,T)['at'] for n in S.cast]+[p for n in S.things for b in [S.thing(n,T)] if np.ptp(b,0)[[0,2]].max()<6 for p in b]; P=np.array(pts)[:,[0,2]]; lo,hi=P.min(0)-.6,P.max(0)+.6; k=min(w/(hi-lo)[0],h/(hi-lo)[1]); o=np.array([w,h])/2-(lo+hi)/2*k; xy=lambda p:tuple(np.array([p[0],p[2]])*k+o)
    for n in S.things: b=S.thing(n,T); d.polygon([xy(b[i]) for i in (0,1,5,4)],outline='#5b6472')
    ax=S.d.get('axis')
    if ax and all(n in S.cast for n in ax): a,b=(S.person(n,T)['at'] for n in ax); d.line([*xy(a-(b-a)*2),*xy(b+(b-a)*2)],fill='#6b4a4a')
    for i,n in enumerate(S.cast): p=S.person(n,T); a=xy(p['at']); b=xy(p['at']+p['face']*.4); d.ellipse([a[0]-6,a[1]-6,a[0]+6,a[1]+6],fill=COL[i%6]); d.line([*a,*b],fill=COL[i%6],width=3)
    c=S.camera(x,0); q=[xy(S.camera(x,t).at) for t in np.linspace(0,x['seconds'],12)]; d.line(q,fill='white',width=2)
    for s in (-1,1): e=c.at+(c.f+c.r*s/c.k)*max(1.,c.dist); d.line([*xy(c.at),*xy(e)],fill='#9fb4d0')
    return im
def sheets(S,R,out):
    os.makedirs(out,exist_ok=True); w=400; h=round(w/S.aspect); f=font(14); hw=260; n=len(S.shots); im=Image.new('RGB',(3*w+hw+16,n*(h+44)),'#111317'); d=ImageDraw.Draw(im)
    for i,(x,r) in enumerate(zip(S.shots,R['shots'])):
        y=i*(h+44); d.text((6,y+4),f'{x["id"]}  {x["f0"]:.1f}-{x["f0"]+x["seconds"]:.1f} s   {r["size_measured"]}, {r["lens"][0]:.0f} mm, {x.get("ease","through")}, {x.get("hand","tripod")}   {x.get("about","")}',fill='white',font=f)
        d.text((6,y+22),'; '.join(g['kind'] for g in R['flags'] if g['where']==x['id']),fill='#ff8f70',font=f)
        for j,t in enumerate((0,x['seconds']/2,x['seconds'])): im.paste(frame(S,x,t,w),(j*(w+4),y+42))
        im.paste(floor(S,x,hw,h),(3*(w+4),y+42))
    im.save(out+'/shots.jpg',quality=88); m=max(1,n-1); im=Image.new('RGB',(2*w+4,m*(h+24)),'#111317'); d=ImageDraw.Draw(im)
    for i,(a,b) in enumerate(zip(S.shots,S.shots[1:])):
        y=i*(h+24); c=R['cuts'][i]; d.text((6,y+4),f'{c["names"]}   {c["angle"]} degrees, scale {c["scale"]}   '+'; '.join(g['kind'] for g in R['flags'] if g['where']==c['names']),fill='white',font=f); im.paste(frame(S,a,a['seconds'],w),(0,y+22)); im.paste(frame(S,b,0,w),(w+4,y+22))
    im.save(out+'/cuts.jpg',quality=88); json.dump(R,open(out+'/plan.json','w',encoding='utf8'),indent=1); open(out+'/READ.md','w',encoding='utf8').write(read(S))
def read(S):
    t='\n'.join(f'- {x["id"]}, {x["seconds"]} s. Moves: {", ".join(x.get("moves",[])) or "nothing named"}. '+' '.join(f'[{e["t"]} s] {e["who"]}: "{e["line"]}"' if e.get('line') else f'[{e["t"]} s] {e.get("who","")} {e.get("does",e.get("kind",""))}' for e in x.get('events',[])) for x in S.shots)
    return f'''You are the first audience of a short film that does not exist yet. You do not know its story, and you will not be told. Look at shots.jpg (each row a shot: start, middle, end, and the floor from above) and cuts.jpg (the picture before a cut beside the one after it). Boxes and flat figures are stand-ins: they show where things are, not how they look.

What is said and what moves:
{t}

Answer from what can be seen and heard, and say "cannot tell" where that is so.
1. Retell it as you would to a friend. 2. What is it about, in one sentence? 3. What could you not tell: where we are, who somebody is, what happened, why? With the shot. 4. What arrives without anything before it, and what is set up and never used? 5. Each cut: fine, too alike, sides swapped, or unclear where we are? 6. Where does nothing change for too long? 7. Which shot could go, and which is missing? 8. The three changes that would help most, the most useful first: what should be different in the film, not how to build it.
There is no right number of findings. Do not praise a reason that only its author can know.
'''
if __name__=='__main__':
    a=sys.argv[1:]; out='plan'; opt=lambda n,d=None:(lambda i:(a.pop(i),a.pop(i))[1])(a.index(n)) if n in a else d
    if not a or a[0] in('-h','--help','help') or not os.path.isfile(a[0]): sys.exit(('' if not a or a[0].startswith('-') or a[0]=='help' else f'there is no file {a[0]}\n\n')+__doc__)
    if '--lines' in a:
        S=Scene(a[0]); who=opt('--lines'); print(json.dumps({f'talk_{x["id"]}_{i}':dict(say=e['line'],seconds=round(e.get('until',x['seconds'])-e['t']+.4,2),start=0,rest=.3,**({'mood':e['mood']} if e.get('mood') else {})) for x in S.shots for i,e in enumerate([q for q in x.get('events',[]) if q.get('line')],1) if e.get('who')==who},indent=1,ensure_ascii=False)); sys.exit()
    if '--place' in a:
        S=Scene(a[0]); T=float(opt('--at',0)); L=opt('--lens'); hi=float(opt('--high',0)); os_='--other-side' in a; a=[q for q in a if q!='--other-side']; i=a.index('--place'); q=a[i+1:i+4]; o_=opt('--out','.')
        try: key,h=place(S,q[0],q[1] if len(q)>1 else 'medium',q[2] if len(q)>2 and not q[2].startswith('--') else '35',T,float(L) if L else None,hi,os_)
        except (KeyError,ValueError) as e: sys.exit(f'{e}: who is one of {", ".join([*S.cast,*S.things])}, how much is close, medium, wide or metres, the way is degrees or over:NAME')
        x=dict(id='place',seconds=1,t0=T,f0=0,lens=key['lens'],camera=[dict(t=0,at=key['at'],look=key['look'])],see=[],events=[]); os.makedirs(o_,exist_ok=True); im=frame(S,x,0,720); im.save(o_+'/place.jpg',quality=88)
        c=S.camera(x,0); print(json.dumps(dict(t=0,at=key['at'],look=key['look']))+f'   "lens": {key["lens"]}'); print(f'the picture is {h:.2f} m high at its subject; in it: '+(', '.join(n for n in [*S.cast,*S.things] if c.inside(S.point(n+'.eyes' if n in S.cast else n,T))) or 'nobody')+f'; drawn in {o_}/place.jpg')
        inside=[n for n in S.things for P in [S.thing(n,T)] if ((c.at>P.min(0))&(c.at<P.max(0))).all()]
        if inside: print('the camera stands in',inside[0]+': another angle, a longer lens with more distance, or a shorter one with less')
        sys.exit()
    if '--out' in a: i=a.index('--out'); out=a[i+1]; del a[i:i+2]
    if not a: sys.exit(__doc__)
    L=[]
    for i,p in enumerate(a):
        S=Scene(p); R=check(S); o=out if len(a)==1 else f'{out}/{os.path.splitext(os.path.basename(p))[0]}'; sheets(S,R,o); L.append((p,o)); print(f'{p}: {len(S.shots)} shots, {S.total:.1f} s -> {o}')
        for f in R['flags']:
            print(f'  {f["where"]}: {f["kind"]}: {f["say"]}')
            if f.get('try'): print(f'      a camera that would see it: {f["try"]}')
        print('  nothing flagged' if not R['flags'] else f'  meant so? Then write it into the shot (at a cut into the later one) and it is not asked again:  "meant": {json.dumps([R["flags"][0]["kind"]])}')
    if len(a)>1:
        import shutil; random.seed(sum(map(ord,''.join(a)))); q=L[:]; random.shuffle(q); key={}
        for c,(p,o) in zip([chr(65+i) if len(q)<27 else f'P{i+1:02d}' for i in range(len(q))],q):
            os.makedirs(f'{out}/choose/{c}',exist_ok=True); key[c]=p
            for f in ('shots.jpg','cuts.jpg','READ.md'): shutil.copy(f'{o}/{f}',f'{out}/choose/{c}/{f}')
        json.dump(key,open(out+'/key.json','w')); print('blind copies in',out+'/choose, the key in',out+'/key.json (not for the readers)')
