"""What a lens and film add, on finished pictures: glow round the brightest lights, a little fall-off to the corners, grain that is strongest in the darker tones.

    python finish.py IN OUT [--grain 1] [--glow 1] [--corners 1] [--curve 0:0,.6:.62,.8:.9,1:1]

IN: pictures named by number (0001.png). --curve lifts or lowers tones by brightness, for instance sunlit snow up to where photographs have it (measure with ../match.py)."""
import sys,os,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from concurrent.futures import ProcessPoolExecutor
def opt(a,n,d): return a[a.index(n)+1] if n in a else d
def one(j):
    p,o,grain,glow,corners,curve=j; x=np.asarray(Image.open(p).convert('RGB'),np.float32)/255; h,w=x.shape[:2]; r=np.random.default_rng(1000+int(''.join(c for c in os.path.basename(p) if c.isdigit()) or 0))
    if curve: L=np.dot(x,np.array([.2126,.7152,.0722],np.float32)); x=np.clip(x*(np.interp(L,*curve)/np.maximum(L,1e-3))[...,None],0,1)
    lin=x**2.2; hot=np.clip(lin.max(2)-.75,0,None); g1,g2=gaussian_filter(hot,w*.0035),gaussian_filter(hot,w*.018); lin+=glow*np.stack([g1*.30+g2*.34,g1*.12+g2*.12,g1*.05+g2*.06],2)
    y,z=np.mgrid[-1:1:h*1j,-1:1:w*1j]; lin*=(1-corners*.17*np.clip(z*z*.75+y*y*.35,0,1)**1.4)[...,None]; x=np.clip(lin,0,None)**(1/2.2)
    n=gaussian_filter(r.standard_normal((h,w)),.55); n/=n.std(); c=np.stack([gaussian_filter(r.standard_normal((h,w)),.8) for _ in range(3)],2); c/=c.std()
    k=np.interp(x.mean(2,keepdims=True),[0,.03,.12,.35,.7,1],[1.5,2.4,2.6,2.,1.3,.5])/255*grain; Image.fromarray((np.clip(x+(n[...,None]*.88+c*.42)*k,0,1)*255+.5).astype('u1')).save(o,quality=95,subsampling=0)
if __name__=='__main__':
    A=sys.argv[1:]; i,o=A[:2]; os.makedirs(o,exist_ok=True); cu=opt(A,'--curve',None); cu=tuple(zip(*[tuple(map(float,q.split(':'))) for q in cu.split(',')])) if cu else None
    L=[(f'{i}/{n}',f'{o}/{os.path.splitext(n)[0]}.jpg',float(opt(A,'--grain',1)),float(opt(A,'--glow',1)),float(opt(A,'--corners',1)),cu) for n in sorted(os.listdir(i)) if n.lower().endswith(('.png','.jpg'))]
    with ProcessPoolExecutor(max(1,(os.cpu_count() or 4)//3)) as p: list(p.map(one,L))
    print(len(L),'pictures finished')
