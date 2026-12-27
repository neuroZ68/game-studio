"""A finished cutscene, shown to a judge who did not make it.   python judge.py film [film B] --model NAME [--scene scene.json] [--cap 1.00] [--out folder]
One film: a review with times. Two films: which one belongs in the game; asked twice with the sides swapped, so a taste for one side shows.
A model that watches films gets the film itself (asked of the service's own list; --as film or --as pictures decides it by hand; the film should then
be an .mp4 or .webm). Any other gets pictures in order (3 a second with their times; --rate for more), five neighbouring pictures from each shot, both
sides of every cut, and the sound. Can you watch and hear it yourself, with fresh eyes? Then you need neither this nor its money. Any service with the common chat interface: JUDGE_URL (default
OpenRouter) and the key in JUDGE_KEY or OPENROUTER_API_KEY. --cap stops before the money is spent; every call goes into spent.json.
--sheets only writes the pictures and the questions: for an agent of your own, which costs nothing extra. The films leave this computer: ask first.
--fps for folders of pictures (30)."""
import base64,io,json,os,sys,threading,time,urllib.request,urllib.error,wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from check import Film,study,cell,grid,option,label
ONE='''You review a cutscene of a game before it is accepted. You did not make it, and nobody will be hurt by a clear word.
You get its pictures in order with their times ({rate} a second), then five neighbouring pictures from the middle of each shot, then the pictures on both sides of each cut{snd}.
Watch it as a film first, then look closely. Say only what you can see or hear, with the time. Reply with JSON only:
{{"story": "what happens, as you understood it", "unclear": ["what you could not tell"], "level": "test | hobby | small studio | good smaller studio | big production | could be filmed with real people and a camera",
"marks": {{"story": 0, "camera and framing": 0, "cuts and rhythm": 0, "faces and acting": 0, "bodies and movement": 0, "light and colour": 0, "place": 0, "sound": 0}} (0 to 10: 5 passes in a small game, 8 stands beside the best games you know, 10 beside the best films; null if it cannot be judged),
"best": "the strongest moment, with its time", "faults": [{{"time": 0.0, "what": "what is wrong, where in the picture", "instead": "what should be seen or heard there"}}] (the most harmful first, as many as matter),
"accept": "yes | after small repairs | no", "why": "one sentence"}}'''
TWO='''Two cutscenes were made from the same request for the same game: FIRST and SECOND. You see each as pictures in order with their times ({rate} a second), five neighbouring pictures from each shot, and both sides of each cut{snd}.
The request: {ask}
Which one would you put into the game? Judge what a player sees and hears: is the story understood, do camera and cuts carry it, do the people live, does the place hold, is anything broken. Not length, not file quality. Reply with JSON only:
{{"better": "first | second | tie", "how": "slight | clear", "by": {{"story": "first|second|tie", "camera and framing": "", "cuts and rhythm": "", "faces and acting": "", "bodies and movement": "", "light and colour": "", "place": "", "sound": ""}},
"why": "two sentences", "worst fault of first": "with its time", "worst fault of second": "with its time"}}'''
def show(F,R,rate,wide=420,cols=4,rows=4):
    """the film as a few large sheets"""
    def jpg(cells):
        w,h=cells[0].size; b=io.BytesIO(); im=Image.new('RGB',(cols*(w+4),((len(cells)-1)//cols+1)*(h+4)))
        for i,c in enumerate(cells): im.paste(c,(i%cols*(w+4),i//cols*(h+4)))
        im.save(b,'JPEG',quality=84); return b.getvalue()
    n=len(F); T=[int(i*F.fps/rate) for i in range(int(n/F.fps*rate)+1) if int(i*F.fps/rate)<n]; k=cols*rows; S=[('in order',jpg([cell(F,i,wide) for i in T[a:a+k]])) for a in range(0,len(T),k)]
    near=[]
    for s in R['shots']: m=sum(s['frames'])//2; near+=[label(cell(F,m+d,336),f'{s["id"]} {(m+d)/F.fps:.2f} s') for d in range(-4,5,2)]
    c0,cols=cols,5; S+=[('neighbouring pictures, five to a shot',jpg(near[a:a+30])) for a in range(0,len(near),30)]; cols=4
    cut=[c for p,q in zip(R['shots'],R['shots'][1:]) for c in (cell(F,p['frames'][1],wide),cell(F,q['frames'][0],wide))]; S+=[('cuts: before and after, two cuts to a row',jpg(cut[a:a+16])) for a in range(0,len(cut),16)]; return S
def sound(F,rate=16000):
    if not F.sound: return None
    r,x=F.sound; m=x.mean(1)
    if abs(m).max()<.005: return None
    m=np.interp(np.arange(0,len(m)/r,1/rate),np.arange(len(m))/r,np.convolve(m,np.ones(max(1,r//rate))/max(1,r//rate),'same')); b=io.BytesIO()
    with wave.open(b,'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes((m.clip(-1,1)*32767).astype('<i2').tobytes())
    return b.getvalue()
def watches(model,url):
    """does the service say that this model takes films?"""
    try: return any(m.get('id')==model and 'video' in (m.get('architecture',{}).get('input_modalities') or []) for m in json.load(urllib.request.urlopen(url.split('/chat/')[0]+'/models',timeout=30)).get('data',[]))
    except Exception: return False
URL=os.environ.get('JUDGE_URL','https://openrouter.ai/api/v1/chat/completions')
BOOK=threading.Lock()
def call(model,content,cap,ledger,url=URL,tokens=None,together=1,wait=900):
    with BOOK: L=json.load(open(ledger)) if os.path.exists(ledger) else []
    spent=sum(x.get('cost') or 0 for x in L); top=max([x.get('cost') or 0 for x in L],default=.05)
    if spent+top*1.1*together>cap: raise SystemExit(f'stopped: {spent:.2f} spent, what comes next could pass the cap of {cap:.2f}')
    key=os.environ.get('JUDGE_KEY') or os.environ.get('OPENROUTER_API_KEY') or sys.exit('no key: JUDGE_KEY or OPENROUTER_API_KEY; or use --sheets')
    q=urllib.request.Request(url,data=json.dumps(dict(model=model,**({'max_tokens':tokens} if tokens else {}),messages=[dict(role='user',content=content)])).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    try: d=json.load(urllib.request.urlopen(q,timeout=wait))
    except (TimeoutError,urllib.error.URLError,ConnectionError) as e:
        if not isinstance(e,urllib.error.HTTPError):                          # perhaps paid for all the same: it goes into the book
            with BOOK: L=json.load(open(ledger)) if os.path.exists(ledger) else []; L.append(dict(when=time.strftime('%Y-%m-%d %H:%M'),model=model,cost=top,tokens=None,note='no answer, cost guessed')); json.dump(L,open(ledger,'w'),indent=1)
            raise SystemExit(f'no answer within {wait} s ({e}); {top:.2f} booked as a guess. --wait gives it longer')
        raise SystemExit(f'the service says {e.code}: {e.read().decode(errors="replace")[:500]}')
    n=dict(when=time.strftime('%Y-%m-%d %H:%M'),model=model,cost=d.get('usage',{}).get('cost'),tokens=d.get('usage',{}).get('total_tokens'))
    with BOOK: L=json.load(open(ledger)) if os.path.exists(ledger) else []; L.append(n); json.dump(L,open(ledger,'w'),indent=1)
    t=d['choices'][0]['message'].get('content') or ''
    try: return json.loads(t[t.index('{'):t.rindex('}')+1]),n
    except ValueError: return dict(text=t),n
if __name__=='__main__':
    a=sys.argv[1:]; {'-h','--help','help'}&set(a) and sys.exit(__doc__); model=option(a,'--model'); sc=option(a,'--scene'); cap=float(option(a,'--cap',1)); out=option(a,'--out','judge'); rate=float(option(a,'--rate',3)); ask=option(a,'--ask','a cutscene'); led=option(a,'--ledger',out+'/spent.json'); way=option(a,'--as','auto'); fps=float(option(a,'--fps',30)); wait=float(option(a,'--wait',900)); tokens=int(option(a,'--tokens',0)) or None; only='--sheets' in a; deaf='--deaf' in a; a=[x for x in a if x not in('--sheets','--deaf')]
    if not a or not(model or only): sys.exit(__doc__)
    os.makedirs(out,exist_ok=True); P=[]; kinds={'.mp4':'video/mp4','.webm':'video/webm','.mov':'video/quicktime'}; whole=not only and all(os.path.splitext(p)[1].lower() in kinds for p in a[:2]) and (way=='film' or way=='auto' and watches(model,URL))
    for n,p in enumerate(a[:2]):
        if whole: P.append(('data:'+kinds[os.path.splitext(p)[1].lower()]+';base64,'+base64.b64encode(open(p,'rb').read()).decode(),None)); continue
        F=Film(p,fps); R=study(F,json.load(open(sc,encoding='utf8')) if sc and len(a)==1 else None); S=show(F,R,rate); w=None if deaf else sound(F); P.append((S,w)); F.close()
        for i,(t,j) in enumerate(S): open(f'{out}/{"AB"[n]}_{i+1:02d}_{t.split(":")[0].split(",")[0].replace(" ","_")}.jpg','wb').write(j)
        if w: open(f'{out}/{"AB"[n]}_sound.wav','wb').write(w)
    snd=', then its sound' if any(w for _,w in P) else '. There is no sound to judge'; text=(ONE if len(P)==1 else TWO).format(rate=f'{rate:g}',snd=snd,ask=ask)
    if whole: text=text.replace(next(l for l in text.split('\n') if 'pictures in order' in l),'You get the film itself, with its sound if it has any.' if len(P)==1 else f'Two cutscenes were made from the same request for the same game: FIRST and SECOND. You get both films.')
    print('sending','the film itself' if whole else 'pictures in order'+(' and the sound' if any(w for _,w in P) else '')); open(out+'/QUESTIONS.md','w',encoding='utf8').write(text)
    if only: print('pictures and questions in',out); sys.exit()
    def parts(q,name=''):
        if whole: return [dict(type='text',text=name+'the film'),dict(type='video_url',video_url=dict(url=q[0]))]
        c=[]
        for t,j in q[0]: c+=[dict(type='text',text=f'{name}{t}'),dict(type='image_url',image_url=dict(url='data:image/jpeg;base64,'+base64.b64encode(j).decode()))]
        if q[1]: c+=[dict(type='text',text=name+'its sound'),dict(type='input_audio',input_audio=dict(data=base64.b64encode(q[1]).decode(),format='wav'))]
        return c
    if len(P)==1: r,m=call(model,[dict(type='text',text=text)]+parts(P[0]),cap,led,tokens=tokens,wait=wait); res=r; print(json.dumps(r,indent=1,ensure_ascii=False)); print('cost',m['cost'])
    else:
        one=lambda o:call(model,[dict(type='text',text=text)]+parts(P[o[0]],'FIRST: ')+parts(P[o[1]],'SECOND: '),cap,led,tokens=tokens,together=2,wait=wait); res=[]; O=((0,1),(1,0))
        with ThreadPoolExecutor(2) as T: both=list(T.map(one,O))                  # both orders at the same time
        for o,(r,m) in zip(O,both): b=str(r.get('better','')).lower(); r['better film']='AB'[o[0]] if b=='first' else 'AB'[o[1]] if b=='second' else 'tie'; r['shown first']='AB'[o[0]]; res.append(r); print(json.dumps(r,indent=1,ensure_ascii=False)); print('cost',m['cost'])
        w=[r['better film'] for r in res]; print('RESULT:',w[0] if w[0]==w[1] else 'no clear winner: the answer changes with the side',w)
    json.dump(res,open(out+'/verdict.json','w',encoding='utf8'),indent=1,ensure_ascii=False)
