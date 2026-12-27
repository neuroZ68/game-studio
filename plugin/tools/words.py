#!/usr/bin/env python3
"""Look up the words of game making: what each does for a player, when it is worth it, when to leave it, what it costs, how to see it work.
Standard library only. It answers questions; it does not decide. How to choose: skills/game-studio/references/focus.md

  words.py "it looks flat"               from what somebody says to the words that may help (also: floaty, stutters, lost, boring ...)
  words.py hitstop bloom "coyote time"   single words
  words.py --ask "real-time strategy"    what to ask somebody who wants such a game, with possible answers; what usually belongs in it; how it
                                         should feel. Two kinds at once ("fishing horror"): both, and who leads what
  words.py --area light                  one area; without a name: the list of areas
  words.py --for s --dim 3 --cost SM     for a shooter in 3D, only the small and middle costs (a action, s shooter, r strategy, v vehicles,
                                         t story, p puzzle, b builder, h horror, c cozy, m several players); * is left out unless --any
Costs: S small, M middle, L large, X very large. For comparing with each other: estimates for an agent of December 2026 (minutes, hours, days, weeks then), not
measured. If you are quicker, an L may be your S.
"""
import argparse, re, sys
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "data"
if not (D / "vocabulary.txt").exists(): D = Path(__file__).resolve().parent
rows = lambda f: [[c.strip() for c in l.split("|")] for l in (D / f).read_text("utf8").splitlines() if l.strip() and l[0] != "#"]


def show(w):
    print(f"\n{w[0]}   [{w[1]}, cost {w[6]}]\n  gives:  {w[3]}\n  worth:  {w[4]}\n  leave:  {w[5]}\n  check:  {w[7]}")


def score(q, text):
    a = set(re.findall(r"[a-z]{3,}", q.lower())) - {"the", "and", "looks", "feels", "like", "not", "are", "too", "very", "game", "has", "have", "does", "get", "gets", "people", "player", "players", "something", "when", "with", "for", "but", "can", "one"}; b = text.lower()
    return sum(1 for x in a if x[:5] in b)


def ask(q):
    G = []
    for l in (D / "genres.txt").read_text("utf8").splitlines():
        if l[:2] == "= ": G.append([[c.strip() for c in l[2:].split("|")], []])
        elif l and l[0] != "#": G[-1][1].append([c.strip() for c in l.split("|")])
    q0 = " " + re.sub(r"[^a-z0-9]+", " ", q.lower()) + " "; T = lambda s: {x[:6] for x in re.findall(r"[a-z0-9]{2,}", s.lower())} - {"game", "games", "a", "an", "the", "with", "and", "of", "in", "to", "for", "like", "that", "or", "is", "my", "on", "it", "up", "i", "you", "your"}
    def points(h):
        name, what, also = h; names = [name.replace("-", " ")] + [re.sub(r"^(a|an) (game like )?", "", x.strip()) for x in re.split(r",| or ", also)]
        exact = sum(3 + len(n.split()) for n in names if n and re.search(r"\b" + re.escape(n.lower()) + r"(s|es)?\b", q0)); return (100 if exact else 0) + exact * 4 + 2 * len(T(name.replace("-", " ")) & T(q)) + len(T(also + " " + what) & T(q)) * .7
    r = sorted(((points(h), h, L) for h, L in G), key=lambda x: -x[0]); r = [x for x in r[:2] if x[0] >= 2 and x[0] >= r[0][0] * .45]
    if len(r) > 1 and any(q0.strip() == n for n in (r[0][1][0].replace("-", " "),)): r = r[:1]
    if not r: return print(f"no kind of game fits '{q}'. There are: " + ", ".join(h[0] for h, _ in G))
    for _, h, L in r:
        print(f"\n{h[0].replace('-', ' ').upper()}: {h[1]}\n\n Ask only what their words leave open (the first answer is a common start, not the best one: recommend the fullest you can do well, and mix freely):")
        for i, x in enumerate((x for x in L if x[0] == "ask"), 1): print(f"  {i}. {x[1]}: {x[2]}" + "".join(f" / {o}" for o in x[3:]))
        for k, t in (("part", "Usually belongs in it:"), ("feel", "How it feels right:")):
            print(f" {t}"); [print("  - " + x[1] + (f"   [{x[2]}]" if len(x) > 2 else "")) for x in L if x[0] == k]
        [print(f" When mixed: {x[1]}.") for x in L if x[0] == "mix"]
    print("\nStarting points, not measured. What the person said, wanted or refused always wins.")


def main():
    sys.stdout.reconfigure(encoding="utf8"); ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="*"); ap.add_argument("--area", nargs="?", const="?"); ap.add_argument("--ask", metavar="KIND"); ap.add_argument("--for", dest="kind", default=""); ap.add_argument("--dim", default=""); ap.add_argument("--cost", default=""); ap.add_argument("--any", action="store_true"); a = ap.parse_args()
    if a.ask: return ask(a.ask)
    V, S = rows("vocabulary.txt"), rows("symptoms.txt"); find = lambda n: [w for w in V if w[0].lower().startswith(n.lower())] or [w for w in V if n.lower() in w[0].lower()]
    if a.area == "?": areas = {}; [areas.setdefault(w[1], []).append(w[0]) for w in V]; return print("\n".join(f"{k:15}{len(v):4}  {', '.join(v[:4])} ..." for k, v in areas.items()))
    if a.area or a.kind or a.cost or a.dim:
        for w in V:
            if a.area and w[1] != a.area: continue
            if a.kind and not (set(a.kind) & set(w[2]) or a.any and "*" in w[2]): continue
            if a.dim and any(d in w[2] for d in "23") and a.dim not in w[2]: continue
            if a.cost and not set(re.findall(r"\b[SMLX]\b", w[6])) & set(a.cost.upper()): continue
            print(f"{w[0]}  [{w[1]}, {w[6]}]  {w[3]}. Worth it: {w[4]}. Leave it: {w[5]}.")
        return
    if not a.words: return print(__doc__)
    for q in a.words:
        hit = find(q)
        if hit: [show(w) for w in hit[:4]]; continue
        s = sorted(((score(q, r[0] + " " + r[2]), r) for r in S), key=lambda x: -x[0])[:2]
        if s and s[0][0]:
            for n, r in s:
                if n == s[0][0]: print(f"\n\"{r[0]}\": often {r[2]}."); [show(w) for t in r[1].split(";") for w in find(t.strip())[:1]]
        else:
            m = sorted(((score(q, " ".join(w)), w) for w in V), key=lambda x: -x[0])[:4]; m = [w for n, w in m if n]
            [show(w) for w in m] if m else print(f"nothing about '{q}'")


if __name__ == "__main__":
    main()
