#!/usr/bin/env python3
"""Turn painted or generated pictures into real, grid-aligned pixel art, and make sheets for judging. Needs Pillow, NumPy, SciPy.

  pixels.py cut   --in raw.png --out DIR --names a,b,c --heights 96,40,64 [--palette game.hex | --palette auto:40] [--outline]
                  one generated sheet of separate objects on a flat background -> one clean sprite each, at exact pixel heights
  pixels.py cut   --in raw.png --out one.png --height 96           a single object (--outline adds one pixel on every side)
  pixels.py scene --in raw.png --out x.png --width 640 --height 360 [--colors 64]
                  full-frame art; fills the size and crops what is over, so give it the right shape first
  pixels.py sheet --in "art/*.png;other/*.png" --out contact.png [--scale 3] [--ref person.png]
                  contact sheet; --ref stands beside every sprite, so that wrong scale shows at once
  pixels.py strip --in "shots/run_*.png" --out strip.png [--scale 1]    frames side by side, to look at motion

Why it works: image models paint "pixel art" whose pixels have no fixed size. Averaging them down gives blur. Here every output pixel takes a VOTE
among the palette colours in its cell; the inside of a shape counts more than its edge. Sharp clusters, one grid, one palette.
--palette: a text file with one RRGGBB per line keeps a whole game in one palette. auto:N takes N colours from the picture itself:
use it for faces, because a landscape palette has no skin tones, and pass all expressions of one person in one sheet so that they share it.
Order sheets with a flat magenta or green background, wide gaps, blank signs (letter them yourself), and without anything that will move.
"""
import argparse, glob, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.cluster.vq import kmeans2


def oklab(rgb):
    x = np.asarray(rgb, np.float64) / 255.0
    x = np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    l = np.cbrt(x @ np.array([0.4122214708, 0.5363325363, 0.0514459929])); m = np.cbrt(x @ np.array([0.2119034982, 0.6806995451, 0.1073969566]))
    s = np.cbrt(x @ np.array([0.0883024619, 0.2817188376, 0.6299787005]))
    return np.stack([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s], -1)


class Palette:
    def __init__(self, colours): self.rgb = np.asarray(colours, np.uint8); self.lab = oklab(self.rgb)

    def nearest(self, rgb, only=None):
        idx = np.arange(len(self.rgb)) if only is None else np.asarray(only); lab = oklab(np.asarray(rgb).reshape(-1, 3))
        out = np.empty(len(lab), np.int64); weight = np.array([1.0, 1.35, 1.35])            # hue errors look worse than lightness errors
        for i in range(0, len(lab), 100000): out[i:i + 100000] = idx[((((lab[i:i + 100000, None] - self.lab[idx][None]) * weight) ** 2).sum(-1)).argmin(1)]
        return out.reshape(np.asarray(rgb).shape[:-1])


def palette_from(text, rgb, fg):
    if not text.startswith("auto"):
        lines = [l.strip().lstrip("#") for l in Path(text).read_text("utf8").splitlines()]
        return Palette([[int(l[i:i + 2], 16) for i in (0, 2, 4)] for l in lines if len(l) >= 6 and not l.startswith((";", "//"))])
    n = int(text.split(":")[1]) if ":" in text else 32; inner = ndimage.binary_erosion(fg, iterations=2); px = rgb[inner if inner.any() else fg]
    px = px[np.random.default_rng(7).choice(len(px), min(len(px), 60000), replace=False)]
    seeds, count = np.unique(px // 8, axis=0, return_counts=True); seeds = seeds[np.argsort(-count)][:n * 6] * 8.0 + 4; lab = oklab(seeds); pick = [0]
    while len(pick) < min(n, len(seeds)): pick.append(int(np.argmax(np.min(((lab[:, None] - lab[pick][None]) ** 2).sum(-1), 1))))   # spread out, so that eyes and lips keep a colour
    _, label = kmeans2(oklab(px), lab[pick], minit="matrix", seed=7)
    return Palette([np.median(px[label == i], 0) if (label == i).any() else seeds[pick[i]] for i in range(len(pick))])


def foreground(im):
    """True where the object is. The background colour is read from the border; magenta and green are judged by hue, so their fringe goes too."""
    if im.mode == "RGBA" and np.asarray(im)[..., 3].min() < 128: return np.asarray(im)[..., 3] > 127
    a = np.asarray(im.convert("RGB")).astype(int); k = np.median(np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)]), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    if k[0] > 180 and k[2] > 180 and k[1] < 110: bg = (r > 120) & (b > 120) & (g < np.minimum(r, b) * 0.5) & (abs(r - b) < 70)
    elif k[1] > 180 and k[0] < 110 and k[2] < 110: bg = (g > 130) & (r < g * 0.55) & (b < g * 0.55)
    elif k.max() - k.min() > 170: bg = np.abs(a - k).sum(-1) < 110                          # another loud key colour (cyan ...): also inside handles and holes
    else:                                                                                   # a quiet background: only what touches the border
        bg = np.abs(a - k).sum(-1) < 60; lab, _ = ndimage.label(bg); e = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])); bg = np.isin(lab, e[e > 0])
    return ndimage.binary_opening(~bg, iterations=1)


def shrink(rgb, fg, w, h, pal, colours):
    H, W = fg.shape; inner = ndimage.binary_erosion(fg, iterations=max(1, int(min(H / h, W / w) * 0.22))); src = pal.nearest(rgb)
    ys = np.minimum((np.arange(H) * h / H).astype(int), h - 1); xs = np.minimum((np.arange(W) * w / W).astype(int), w - 1); cell = ys[:, None] * w + xs[None]
    cover = np.bincount(cell.ravel(), fg.ravel(), minlength=w * h) / np.maximum(np.bincount(cell.ravel(), minlength=w * h), 1); votes = np.zeros((w * h, len(pal.rgb)))
    for m, weight in ((fg, 0.15), (inner, 1.0)): np.add.at(votes, (cell[m], src[m]), weight)
    idx = votes.argmax(1).reshape(h, w); al = (cover >= 0.5).reshape(h, w) & (votes.sum(1) > 0).reshape(h, w)
    lab, n = ndimage.label(al, np.ones((3, 3)))
    if n > 1: size = ndimage.sum(al, lab, range(1, n + 1)); al &= np.isin(lab, [i + 1 for i, s in enumerate(size) if s >= 4])
    for y, x in zip(*np.nonzero(al)):                                                       # a lone pixel in a calm area is dirt, not detail
        box = np.s_[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2]; near = idx[box][al[box]]
        if (near == idx[y, x]).sum() == 1 and len(near) >= 7:
            v, c = np.unique(near, return_counts=True)
            if c.max() >= 5: idx[y, x] = v[c.argmax()]
    used, count = np.unique(idx[al], return_counts=True)
    if len(used) > colours: keep = used[np.argsort(-count)][:colours]; lut = np.arange(len(pal.rgb)); lut[used] = pal.nearest(pal.rgb[used], keep); idx = lut[idx]
    return idx, al


def picture(idx, al, pal, outline=False):
    if outline:                                                                             # a dark partner of the neighbouring colour, never plain black
        idx, al = np.pad(idx, 1), np.pad(al, 1); edge = ndimage.binary_dilation(al) & ~al
        near = ndimage.distance_transform_edt(~al, return_distances=False, return_indices=True)
        idx = np.where(edge, pal.nearest((pal.rgb[idx[near[0], near[1]]] * 0.28 + np.array([14, 8, 30]) * 0.72).astype(np.uint8)), idx); al = al | edge
    out = np.zeros(idx.shape + (4,), np.uint8); out[..., :3] = pal.rgb[idx]; out[..., 3] = al * 255; out[~al] = 0
    return Image.fromarray(out, "RGBA")


def objects(fg, join):
    """Boxes of separate objects in reading order."""
    lab, _ = ndimage.label(ndimage.binary_dilation(fg, iterations=join)); rows = []
    boxes = [(s[0].start, s[0].stop, s[1].start, s[1].stop, i + 1) for i, s in enumerate(ndimage.find_objects(lab)) if (fg[s] & (lab[s] == i + 1)).sum() > fg.size * 0.0006]
    for b in sorted(boxes, key=lambda b: b[0] + b[1]):
        if rows and (b[0] + b[1]) / 2 < max(r[1] for r in rows[-1]) - (rows[-1][0][1] - rows[-1][0][0]) * 0.25: rows[-1].append(b)
        else: rows.append([b])
    return [b for r in rows for b in sorted(r, key=lambda b: b[2])], lab


def cmd_cut(a):
    im = Image.open(a.inp); rgb = np.asarray(im.convert("RGB")); fg = foreground(im)
    if not fg.any(): sys.exit("found no object: is the background one flat colour?")
    pal = palette_from(a.palette, rgb, fg); names = a.names.split(",") if a.names else None; single = a.out.endswith(".png")
    if single: parts = [(rgb, fg)]
    else: boxes, lab = objects(fg, a.join); parts = [(rgb[t:b, l:r], fg[t:b, l:r] & (lab[t:b, l:r] == i)) for t, b, l, r, i in boxes]
    cut = []
    for r, m in parts: ys, xs = np.nonzero(m); s = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; cut.append((r[s], m[s]))
    if names and len(names) != len(cut): print(f"WARNING: {len(cut)} objects but {len(names)} names. Objects that touch count as one (try a smaller --join), loose parts as several (a larger one).", file=sys.stderr)
    heights = [int(x) for x in a.heights.split(",")] if a.heights else None
    if not heights and not a.height: sys.exit("give --height (one scale for the whole sheet, tallest object) or --heights (one per object)")
    for i, (r, m) in enumerate(cut):
        k = heights[i] / m.shape[0] if heights and i < len(heights) else (a.height or max(heights)) / max(x[1].shape[0] for x in cut)
        img = picture(*shrink(r, m, max(1, round(m.shape[1] * k)), max(1, round(m.shape[0] * k)), pal, a.colors), pal, a.outline)
        p = Path(a.out) if single else Path(a.out) / f"{names[i] if names and i < len(names) else f'{Path(a.inp).stem}_{i:02d}'}.png"
        p.parent.mkdir(parents=True, exist_ok=True); img.save(p); print(f"{p}  {img.width}x{img.height}")


def cmd_scene(a):
    im = Image.open(a.inp).convert("RGB"); W, H = im.size; t = a.width / a.height
    if W / H > t: n = int(H * t); im = im.crop(((W - n) // 2, 0, (W - n) // 2 + n, H))
    else: n = int(W / t); im = im.crop((0, (H - n) // 2, W, (H - n) // 2 + n))
    rgb = np.asarray(im); fg = np.ones(rgb.shape[:2], bool); pal = palette_from(a.palette, rgb, fg); idx, al = shrink(rgb, fg, a.width, a.height, pal, a.colors)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); picture(idx, np.ones_like(al), pal).convert("RGB").save(a.out); print(a.out, a.width, a.height)


def load(patterns):
    fs = sorted(f for p in patterns.split(";") for f in glob.glob(p))
    if not fs: sys.exit(f"nothing matches {patterns}")
    return [(Path(f).stem, Image.open(f).convert("RGBA")) for f in fs]


def cmd_sheet(a):
    ims = load(a.inp); ref = Image.open(a.ref).convert("RGBA") if a.ref else None; s, pad, x, y, tall, places = a.scale, 8, 8, 8, 0, []
    for n, im in ims:
        w = (im.width + (ref.width + 2 if ref else 0)) * s; h = max(im.height, ref.height if ref else 0) * s + 12
        if x + w + pad > a.width and x > pad: x, y, tall = pad, y + tall + pad, 0
        places.append((x, y, h)); x += max(w, len(n) * 6) + pad; tall = max(tall, h)
    sh = Image.new("RGBA", (max(a.width, max(p[0] for p in places) + 40), y + tall + pad), (120, 150, 120, 255)); d = ImageDraw.Draw(sh)
    for (n, im), (px, py, h) in zip(ims, places):
        for k, (one, at) in enumerate([(im, px)] + ([(ref, px + (im.width + 2) * s)] if ref else [])):
            big = one.resize((one.width * s, one.height * s), Image.NEAREST); sh.alpha_composite(big, (at, py + h - 12 - big.height))
        d.text((px, py + h - 11), f"{n} {im.width}x{im.height}", fill=(0, 0, 0))
    sh.convert("RGB").save(a.out); print(a.out, sh.size, len(ims), "sprites")


def cmd_strip(a):
    ims = [im.resize((max(1, int(im.width * a.scale)), max(1, int(im.height * a.scale))), Image.NEAREST if a.scale >= 1 else Image.LANCZOS) for _, im in load(a.inp)]
    sh = Image.new("RGB", (sum(i.width + 2 for i in ims), max(i.height for i in ims)), (122, 122, 122)); x = 0
    for im in ims: sh.paste(im, (x, 0), im); x += im.width + 2
    sh.save(a.out); print(a.out, sh.size, len(ims), "frames")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    for name, f in (("cut", cmd_cut), ("scene", cmd_scene), ("sheet", cmd_sheet), ("strip", cmd_strip)):
        q = sp.add_parser(name); q.set_defaults(f=f); q.add_argument("--in", dest="inp", required=True); q.add_argument("--out", required=True)
        if name == "cut": q.add_argument("--names"); q.add_argument("--heights"); q.add_argument("--height", type=int); q.add_argument("--join", type=int, default=10); q.add_argument("--outline", action="store_true")
        if name in ("cut", "scene"): q.add_argument("--palette", default="auto:32" if name == "cut" else "auto:64"); q.add_argument("--colors", type=int, default=28 if name == "cut" else 64)
        if name == "scene": q.add_argument("--width", type=int, required=True); q.add_argument("--height", type=int, required=True)
        if name == "sheet": q.add_argument("--scale", type=int, default=3); q.add_argument("--width", type=int, default=1400); q.add_argument("--ref")
        if name == "strip": q.add_argument("--scale", type=float, default=1)
    a = ap.parse_args(); a.f(a)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # a Windows console cannot print every character
    main()
