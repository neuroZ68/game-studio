"""Your picture beside photographs of the real thing, in numbers and side by side.   python match.py render.jpg photo.jpg [photo2.jpg ...] [--box x0 y0 x1 y1] [--ref-box x0 y0 x1 y1] [--out match.jpg]
For pictures that should pass for filmed: nobody remembers how dark a shadow is or how blue snow gets in it; a photograph knows. Boxes (shares of the picture, from the top left) compare
like with like: the snow in shadow with snow in shadow, the leather with the leather. Prints for each: how dark the dark, how bright the bright, the contrast, the colour of shadow, middle and
light, saturation, how much fine detail there is at three sizes, how sharp edges are; then what to change, the largest difference first. Writes both pictures and their curves on one sheet.
Photographs differ too: with several, only what lies outside all of them is named. It finds where to look; whether it matters, eyes decide. Needs numpy, SciPy and Pillow."""
import sys,math
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,zoom
M=np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]])
def lab(x):
    y=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)@M.T/np.array([.9505,1.,1.089]); f=np.where(y>.008856,np.cbrt(y),7.787*y+16/116); return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def load(p,box,w=1200):
    a=Image.open(p).convert('RGB')
    if box: W,H=a.size; a=a.crop((int(box[0]*W),int(box[1]*H),int(box[2]*W),int(box[3]*H)))
    if a.width>w: a=a.resize((w,round(w*a.height/a.width)),Image.LANCZOS)
    return a
def measure(a):
    x=lab(np.asarray(a,float)/255); L=x[...,0]; q=np.percentile(L,[1,5,25,50,75,95,99]); part=lambda lo,hi:x[(L>=np.percentile(L,lo))&(L<=np.percentile(L,hi))][:,1:].mean(0); s,m,l=part(2,20),part(40,60),part(85,98); k=a.width/1200
    d=[float(np.abs(gaussian_filter(L,.5*n)-gaussian_filter(L,n)).mean()) for n in (1.2,4,14)]; gy,gx=np.gradient(gaussian_filter(L,.6)); g=np.hypot(gx,gy); e=np.percentile(g,99)
    return dict(black=q[0],dark=q[1],middle=q[3],bright=q[5],white=q[6],contrast=q[5]-q[1],shadow_red=s[0],shadow_yellow=s[1],middle_red=m[0],middle_yellow=m[1],light_red=l[0],light_yellow=l[1],colour=float(np.hypot(x[...,1],x[...,2]).mean()),detail_fine=d[0],detail_middle=d[1],detail_coarse=d[2],edges=float(e))
SAY=dict(black=('the darkest parts are {} than in the photo',2.,'darker','lighter'),dark=('the shadows are {}',3.,'darker','lighter'),middle=('the whole picture is {}',5.,'darker','lighter'),bright=('the light parts are {}',4.,'darker','lighter'),white=('the brightest parts are {}',4.,'darker','brighter'),contrast=('the contrast is {}',6.,'weaker','stronger'),
 shadow_red=('the shadows are {}',2.,'greener','redder'),shadow_yellow=('the shadows are {}',2.5,'bluer','yellower'),middle_red=('the middle tones are {}',2.,'greener','redder'),middle_yellow=('the middle tones are {}',2.5,'bluer','yellower'),light_red=('the lights are {}',2.,'greener','redder'),light_yellow=('the lights are {}',2.5,'bluer','yellower'),colour=('the colours are {}',2.5,'paler','stronger'),
 detail_fine=('fine detail (1 to 2 points): there is {}',.12,'less','more'),detail_middle=('middle detail (4 points): there is {}',.25,'less','more'),detail_coarse=('large relief (14 points): there is {}',.6,'less','more'),edges=('edges are {}',2.5,'softer','harder'))
def option(a,n,k):
    if n not in a: return None
    i=a.index(n); v=a[i+1:i+1+k]; del a[i:i+1+k]; return v
if __name__=='__main__':
    a=sys.argv[1:]; {'-h','--help'}&set(a) and sys.exit(__doc__); f=lambda v:[float(x) for x in v] if v else None; b,rb=f(option(a,'--box',4)),f(option(a,'--ref-box',4)); out=(option(a,'--out',1) or ['match.jpg'])[0]
    if len(a)<2: sys.exit(__doc__)
    P=[load(a[0],b)]+[load(p,rb) for p in a[1:]]; R=[measure(x) for x in P]; print(f'{"":16}'+'yours   '+'  '.join(f'photo {i+1}' for i in range(len(P)-1)))
    for k in R[0]: print(f'{k:14}'+'  '.join(f'{r[k]:7.2f}' for r in R))
    D=[]
    for k,(t,unit,lo,hi) in SAY.items():
        v=[r[k] for r in R[1:]]; x=R[0][k]; d=x-max(v) if x>max(v) else x-min(v) if x<min(v) else 0
        if abs(d)>unit: D.append((abs(d)/unit,t.format(hi if d>0 else lo)+f' by {abs(d):.1f}'))
    print('\n'.join('- '+t for _,t in sorted(D,reverse=True)[:7]) or '- nothing lies outside the photographs'); h=420; T=[x.resize((round(h*x.width/x.height),h)) for x in P]; W=max(900,sum(x.width+4 for x in T)); S=Image.new('RGB',(W,h+150),'#14161a'); d=ImageDraw.Draw(S); x0=0
    for i,(x,p) in enumerate(zip(T,P)):
        S.paste(x,(x0,0)); L=lab(np.asarray(p,float)/255)[...,0]; c=np.histogram(L,bins=min(200,x.width//2),range=(0,100))[0].astype(float); c=(c/c.max())**.6; n=len(c); [d.line([x0+j*x.width/n,h+140,x0+j*x.width/n,h+140-c[j]*120],fill='#e8a33d' if i==0 else '#7fa7d6') for j in range(n)]; d.text((x0+6,h+4),'yours' if i==0 else f'photo {i}',fill='white'); x0+=x.width+4
    S.save(out,quality=90); print('sheet:',out)
