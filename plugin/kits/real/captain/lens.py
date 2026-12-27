"""Step 3, normal Python: what lens and film do to the whole picture: a little glow round lights, darker corners, a trace of colour fringe, grain. out/raw_*.png -> out/*.png. It paints nothing in.
Change first: grain (.013; .02 is grainy film, 0 none), the .30 of the dark corners, the .035 of the general haze."""
import os, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G, map_coordinates as M
H = os.path.join(os.environ.get('REAL_HOME', os.path.dirname(os.path.abspath(__file__))), 'out')
def lens(src, dst, grain=.013, seed=1):
    r = np.random.default_rng(seed); a = np.asarray(Image.open(src).convert('RGB'), np.float32) / 255; h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); cx, cy = (w - 1) / 2, (h - 1) / 2; rr = np.hypot((x - cx) / cx, (y - cy) / cy) / 1.414
    a = np.stack([M(a[..., i], [cy + (y - cy) * k, cx + (x - cx) * k], order=3, mode='nearest') for i, k in enumerate((1.0006, 1., .9994))], 2)
    lin = np.clip(a, 0, 1) ** 2.2;                                # clip: the cubic resampling above overshoots below 0, and a power of that is not a number
    hot = np.clip(lin - .35, 0, None); lin += np.stack([G(hot[..., i], w / 90) * k for i, k in enumerate((.30, .16, .09))], 2) + np.stack([G(lin[..., i], w / 28) for i in range(3)], 2) * .035; lin *= (1 - .30 * rr ** 2.6)[..., None]; a = np.clip(lin, 0, 1) ** (1 / 2.2)
    n = G(r.normal(0, 1, (h, w, 3)), (.62, .62, 0)); n /= n.std(); lum = a.mean(2, keepdims=True); n = n * .45 + n.mean(2, keepdims=True) * 1.2; a = a + n * grain * (.35 + 1.1 * np.sqrt(lum) * (1 - lum)); Image.fromarray((np.clip(a, 0, 1) * 255 + r.random(a.shape)).clip(0, 255).astype(np.uint8)).save(dst)
for k in ('portrait', 'eyes'):
    f = os.path.join(H, 'raw_' + k + '.png')
    if os.path.exists(f): lens(f, os.path.join(H, k + '.png')); print('finished', os.path.join('out', k + '.png'))
