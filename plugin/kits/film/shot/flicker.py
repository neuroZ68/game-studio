"""Pictures of one take, one after the other: is one missing or broken, does the brightness jump, does something flash up for a single picture?

    python flicker.py FOLDER [--first 1 --last 216] [--sheet out.jpg]

It names places and does not judge: lightning, snow blowing past and a fast turn of the head show up too. Look at them (--sheet lays the neighbours side by side)."""
import sys,os,re,numpy as np
from PIL import Image,ImageDraw
from concurrent.futures import ThreadPoolExecutor
A=sys.argv[1:]; D=A[0]; opt=lambda n,d=None: A[A.index(n)+1] if n in A else d; F={int(re.findall(r'\d+',n)[-1]):f'{D}/{n}' for n in os.listdir(D) if n.lower().endswith(('.png','.jpg')) and re.search(r'\d',n)}
a,b=int(opt('--first',min(F))),int(opt('--last',max(F))); miss=[i for i in range(a,b+1) if i not in F]; print('pictures',len(F),'missing',miss or 'none'); K=[i for i in range(a,b+1) if i in F]
def get(i):
    try: m=Image.open(F[i]).convert('L'); return m.size,np.asarray(m.resize((192,108),Image.BOX),np.float32)
    except Exception as e: return None,str(e)
with ThreadPoolExecutor(6) as p: G=list(p.map(get,K))
bad=[K[i] for i,g in enumerate(G) if g[0] is None or g[0]!=G[0][0]]; print('broken or of another size',bad or 'none')
if bad: sys.exit(1)
X=np.stack([g[1] for g in G]); m=X.mean((1,2)); d=np.abs(np.diff(m)); print('brightness, largest steps (0 to 255):',', '.join(f'{K[i+1]}: {d[i]:.1f}' for i in np.argsort(-d)[:6]))
s=np.clip(np.abs(X[1:-1]-(X[:-2]+X[2:])/2)-np.abs(X[2:]-X[:-2])/2,0,None); w,h=G[0][0]; v=s.reshape(len(s),-1).max(1); T=np.argsort(-v)[:8]; at=[np.unravel_index(s[i].argmax(),s[i].shape) for i in T]
print('flashes of a single picture:'); [print(f'  {K[i+1]}: {v[i]:.0f} at x {int((q[1]+.5)*w/192)}, y {int((q[0]+.5)*h/108)}') for i,q in zip(T,at)]
if opt('--sheet'):
    c=max(120,w//6); im=Image.new('RGB',(5*300,min(5,len(T))*300))
    for r,(i,q) in enumerate(list(zip(T,at))[:5]):
        x,y=int((q[1]+.5)*w/192),int((q[0]+.5)*h/108); x0,y0=max(0,min(w-c,x-c//2)),max(0,min(h-c,y-c//2))
        for k in range(5):
            j=i+1+k-2
            if 0<=j<len(K): t=Image.open(F[K[j]]).convert('RGB').crop((x0,y0,x0+c,y0+c)).resize((298,298)); ImageDraw.Draw(t).text((5,5),str(K[j]),fill=(255,255,0)); im.paste(t,(k*300,r*300))
    im.save(opt('--sheet'),quality=90); print('sheet',opt('--sheet'))
