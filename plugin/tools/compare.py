#!/usr/bin/env python3
"""Compare pictures of two builds, or let somebody judge without knowing which is which. Needs Pillow.

  compare.py changed OLD_DIR NEW_DIR [--out sheet.png] [--limit 0.5]   same file names in both folders: what changed, and by how much?
        Prints one line per picture and puts the changed ones side by side: old, new, where. Look only at those. Ends with code 1 if something changed.
  compare.py blind A_DIR B_DIR --out FOLDER [--seed 7]                 pairs of pictures as 1_left, 1_right ... with the sides shuffled
        Give FOLDER to a judge, keep FOLDER_key.json to yourself. Ask one question ("which is the better night?"), and what decided it.
  compare.py score FOLDER_key.json "1 left, 2 right, 3 same"           how often did B win, and could that be chance?

"changed" is the share of the picture (percent) whose brightness or colour moved by more than --step (default 12 of 255) after a slight blur, so that
noise and one-pixel edges do not count. Animated things always differ: stop the game's clock, or use a fixed time and seed, before you take the pictures.
"""
import argparse, json, math, random, re, sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("what", choices=["changed", "blind", "score"]); ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--out"); ap.add_argument("--limit", type=float, default=.5, help="percent of the picture that may differ"); ap.add_argument("--step", type=int, default=12); ap.add_argument("--seed", type=int, default=None); a = ap.parse_args()
    if a.what == "score":
        key = json.loads(Path(a.a).read_text("utf8")); win = {"a": 0, "b": 0, "same": 0}
        for n, s in re.findall(r"(\d+)\D*?(left|right|same)", a.b.lower()): win["same" if s == "same" else key[n][s]] += 1
        n = win["a"] + win["b"]; k = max(win["a"], win["b"]); p = min(1, 2 * sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n) if n else 1
        return print(f"A {win['a']}, B {win['b']}, same {win['same']}. A coin would give a result at least this clear in {100 * p:.0f} of 100 cases" + ("" if p < .1 else ": no proof of a difference"))
    from PIL import Image, ImageChops, ImageFilter, ImageDraw
    A, B = Path(a.a), Path(a.b); pics = lambda d: {p.name: p for p in sorted(d.iterdir()) if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")}; pa, pb = pics(A), pics(B); both = [n for n in pa if n in pb]
    if not both: sys.exit("no picture with the same name in both folders")
    if a.what == "blind":
        out = Path(a.out or "blind"); out.mkdir(parents=True, exist_ok=True); rnd = random.Random(a.seed); key = {}
        for i, n in enumerate(both, 1):
            l, r = ("a", "b") if rnd.random() < .5 else ("b", "a"); key[str(i)] = {"left": l, "right": r, "name": n}
            for side, w in (("left", l), ("right", r)): Image.open((pa if w == "a" else pb)[n]).convert("RGB").save(out / f"{i}_{side}.png")      # new files: no names, dates or notes from the makers
        kf = out.with_name(out.name + "_key.json"); kf.write_text(json.dumps(key, indent=1), "utf8"); return print(f"{len(both)} pairs in {out}; the key is in {kf}: not for the judge")
    rows, bad = [], 0
    for n in both:
        x, y = Image.open(pa[n]).convert("RGB"), Image.open(pb[n]).convert("RGB")
        if x.size != y.size: print(f"{n}: size changed {x.size} -> {y.size}"); bad += 1; continue
        d = ImageChops.difference(x.filter(ImageFilter.GaussianBlur(1)), y.filter(ImageFilter.GaussianBlur(1))); m = ImageChops.lighter(ImageChops.lighter(*d.split()[:2]), d.split()[2]).point(lambda v: 255 if v > a.step else 0); share = 100 * m.histogram()[255] / (x.width * x.height); box = m.getbbox()
        print(f"{n}: {share:.2f}% changed" + (f", within {box}" if box and share else "") + ("   <-" if share > a.limit else ""))
        if share > a.limit: bad += 1; rows.append((n, x, y, m))
    for n in sorted(set(pa) ^ set(pb)): print(f"{n}: only in {'old' if n in pa else 'new'}"); bad += 1
    if rows and a.out:
        w = 480; cells = [(n, [i.convert("RGB").resize((w, round(w * i.height / i.width))) for i in (x, y, m)]) for n, x, y, m in rows]; S = Image.new("RGB", (3 * w + 20, sum(c[1][0].height + 26 for c in cells)), (24, 24, 30)); t = 0; g = ImageDraw.Draw(S)
        for n, c in cells: g.text((6, t + 6), n + "   old | new | where", fill=(230, 230, 230)); [S.paste(i, (k * (w + 10), t + 22)) for k, i in enumerate(c)]; t += c[0].height + 26
        S.save(a.out); print("sheet:", a.out)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # a Windows console cannot print every character
    main()
