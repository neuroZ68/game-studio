#!/usr/bin/env python3
"""Let two scripted sides play many matches and see whether the game is fair. Standard library only.

  tournament.py --plans rush,economy,wall [--games 100] [--jobs 2] [--out result.json] -- node match.mjs {a} {b} {seed}
  tournament.py --ladder easy,normal,hard ...                    only neighbours: does each level beat the one below?

Your command plays ONE match without pictures: plan {a} on the first side against plan {b} on the second, with random seed {seed}.
Its last line of output is JSON: {"winner": "a" or "b" or "draw", "length": 731}      (length in any unit; other values are averaged too)
Works for strategy, tactics, cards, fighting, racing, tower defence: whatever can play itself. Each pair plays half its games with sides swapped.

Reads: a cell is how often the plan in the ROW beats the plan in the COLUMN, in percent, with the range that chance alone allows (95 %).
Look for: a row that beats every other (one best way to win); a plan nobody loses to only because it stalls; the first side winning more than
its half; levels that do not beat the one below; matches much shorter or longer than you want. A plan against itself shows only the sides.
How many games: 20 per pair tell a landslide from a fair fight, about 100 tell 60 from 50. Four are noise.
"first side wins" far from 50 with equal plans: the rules update one side before the other. Change the order from step to step.

A win table says who wins, not whether the match was worth playing. For that let the match keep a DIARY, one row every few seconds, and add it to the
JSON; the tool then also reports the shape of the matches. A fight = within 30 units of time a sixth of all living fighters (by price) is lost. Leave plans that do nothing or stay at home out of this report: run
them separately, they distort it. Every series is optional, and "how" names the way in which the match was won:
  {"winner": "a", "length": 731, "how": "nest", "diary": {"t": [0, 5, 10],
     "a": {"army": [0, 60, 120], "bank": [120, 80, 95], "income": [0, 40, 95], "lost": [0, 0, 60], "held": [1, 1, 2]}, "b": {...}}}
  army = price of all living fighters (weigh by health); bank = unspent money; income = all money earned so far; lost = price of everything lost so far;
  held = places, points or outposts owned. A test match with --diary-only FILE reads a saved --out file again without playing.
"""
import argparse, concurrent.futures as cf, itertools, json, math, statistics as st, subprocess, sys, time


def wilson(w, n):
    if not n: return 0, 100
    p, z = w / n, 1.96; m = (p + z * z / 2 / n) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return round(100 * (m - h)), round(100 * (m + h))


def shape(matches):
    """What the matches were like, from their diaries. The remarks are hints for a second look, not verdicts."""
    M = [m for m in matches if isinstance(m.get("diary"), dict) and len(m["diary"].get("t", [])) > 5]
    if not matches: return
    how = {}
    for m in matches: how[m.get("how", "?")] = how.get(m.get("how", "?"), 0) + 1
    if len(how) > 1 or "?" not in how: print("won by: " + ", ".join(f"{k} {100 * v / len(matches):.0f}%" for k, v in sorted(how.items(), key=lambda x: -x[1])) + ("   <- one way decides nearly all" if max(how.values()) > .8 * len(matches) and len(matches) > 9 else ""))
    if not M: return
    print(f"\nshape of {len(M)} matches with a diary (times in the unit of t):")
    get = lambda m, side, k: m["diary"].get(side, {}).get(k); both = lambda m, k: get(m, "a", k) and get(m, "b", k)
    mid = lambda v: f"{st.median(v):g}" if v else "-"; pct = lambda w, n: "{:.0f}% ({}-{})".format(100 * w / n, *wilson(w, n)) if n else "-"
    first, count, busy, quiet, tail, back, swaps, idle = [], [], [], [], [], [], [], []
    ahead = {k: {f: [0, 0] for f in (.25, .5, .75)} for k in ("army", "income", "bank", "held")}
    for m in M:
        t = m["diary"]["t"]; n = len(t); step = max(1e-9, (t[-1] - t[0]) / (n - 1)); w = max(1, round(30 / step))
        if both(m, "lost") and both(m, "army"):      # a fight: within 30 units of time a sixth of everything under arms is lost
            L = [x + y for x, y in zip(get(m, "a", "lost"), get(m, "b", "lost"))]; A = [x + y for x, y in zip(get(m, "a", "army"), get(m, "b", "army"))]
            hot = [i for i in range(w, n) if L[i] - L[i - w] > max(1, A[i - w]) / 6 and A[i - w] > .1 * max(A)]; runs = [i for j, i in enumerate(hot) if j == 0 or i - hot[j - 1] > max(1, w // 2)]; busy.append(len(hot) / n)
            count.append(len(runs)); first.append(t[runs[0]] / t[-1] if runs else 1); marks = [0] + [t[i] for i in hot] + [t[-1]]; quiet.append(max(y - x for x, y in zip(marks, marks[1:])))
        if both(m, "held"):
            lead = [x for x in ((p > q) - (p < q) for p, q in zip(get(m, "a", "held"), get(m, "b", "held"))) if x]; swaps.append(sum(x != y for x, y in zip(lead, lead[1:])))
        for side in "ab":
            b, inc = get(m, side, "bank"), get(m, side, "income")
            if b and inc:      # how many minutes of earnings lie unspent, in the middle half of the match
                k = max(1, round(60 / step)); idle += [b[i] / max(1, inc[i] - inc[i - k]) for i in range(max(k, n // 4), 3 * n // 4)]
        if m["winner"] not in "ab": continue
        W, O = ("a", "b") if m["winner"] == "a" else ("b", "a")
        for k in ahead:
            if both(m, k):
                for f in ahead[k]:
                    i = int(f * (n - 1)); x, y = get(m, W, k)[i], get(m, O, k)[i]
                    if abs(x - y) > .1 * max(x, y): ahead[k][f][0] += x > y; ahead[k][f][1] += 1
        if both(m, "army"):
            x, y = get(m, W, "army"), get(m, O, "army"); alive = [i for i in range(n) if y[i] >= .25 * x[i] and y[i] > .1 * max(max(x), max(y))]; tail.append(t[-1] - t[alive[-1]] if alive else t[-1])
            back.append(any(x[i] < .67 * y[i] and y[i] > .25 * max(max(x), max(y)) for i in range(n // 4, n)))
    if count: print(f"  fights per match {mid(count)}, together {100 * st.median(busy):.0f}% of the time; first one after {100 * st.median(first):.0f}% of the match; longest stretch without one {mid(quiet)}" + ("   <- one short battle and it is over?" if st.median(count) < 2 and st.median(busy) < .15 else "") + ("   <- long peace at the start" if st.median(first) > .45 else ""))
    for k, name in (("army", "stronger army"), ("income", "more earned"), ("held", "more ground held"), ("bank", "more money unspent")):
        r = ahead[k]
        if r[.5][1] > 5:
            early = wilson(*r[.25])[0] > 75 and k != "bank"
            print(f"  the side with {name} wins: at a quarter {pct(*r[.25])}, at half {pct(*r[.5])}, at three quarters {pct(*r[.75])}" + ("   <- decided early" if early else ""))
    if back: print(f"  winner had been behind by a third or more in army: {pct(sum(back), len(back))}" + ("   <- hardly any comebacks" if len(back) > 9 and sum(back) < .1 * len(back) else ""))
    if tail: v = sorted(tail); print(f"  after the loser's army was gone the match went on for {mid(v)} (a tenth: {v[-1 - len(v) // 10]:g} or more)" + ("   <- a long goodbye" if st.median(v) > .1 * st.median([m['diary']['t'][-1] for m in M]) else ""))
    if swaps: print(f"  the lead in ground held changed hands {mid(swaps)} times per match" + ("   <- the map is not fought over" if st.median(swaps) < 1 else ""))
    if idle: print(f"  unspent money: {st.median(idle):.1f} minutes of earnings in the middle of the match" + ("   <- the sides cannot or do not spend" if st.median(idle) > 1.5 else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plans", default=""); ap.add_argument("--ladder", default=""); ap.add_argument("--games", type=int, default=100, help="per pair"); ap.add_argument("--jobs", type=int, default=2, help="matches at the same time; leave room for others on this computer")
    ap.add_argument("--timeout", type=float, default=120, help="seconds for one match"); ap.add_argument("--limit", type=float, default=1e9, help="start no new match after so many seconds and report what there is"); ap.add_argument("--no-mirror", action="store_true", help="skip plans against themselves"); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out"); ap.add_argument("--diary-only", metavar="FILE"); ap.add_argument("command", nargs=argparse.REMAINDER); a = ap.parse_args()
    if a.diary_only: return shape(json.load(open(a.diary_only, encoding="utf8")))
    cmd = a.command[1:] if a.command[:1] == ["--"] else a.command; names = [n.strip() for n in (a.ladder or a.plans).split(",") if n.strip()]
    if not cmd or len(names) < 1: ap.error("give --plans (or --ladder) and a command after --")
    pairs = list(zip(names[1:], names)) if a.ladder else list(itertools.combinations_with_replacement(names, 2))
    jobs = [(x, y, i % 2 == 1, a.seed + i // 2) for x, y in pairs if x != y for i in range(a.games)] + [(x, x, False, a.seed + i) for x, y in pairs if x == y and not a.no_mirror for i in range(max(2, a.games // 2))]      # the same seed is played from both sides
    jobs.sort(key=lambda j: (j[3], j[2]))      # every pair advances evenly, so that a run cut short is still fair

    def play(job):
        if time.time() - t > a.limit and job[3] not in begun: return job, None, None      # a round (one seed for every pair, both ways) is finished once it has begun
        begun.add(job[3])
        x, y, swap, seed = job; p, q = (y, x) if swap else (x, y)
        try: r = subprocess.run([c.replace("{a}", p).replace("{b}", q).replace("{seed}", str(seed)) for c in cmd], capture_output=True, text=True, encoding="utf8", errors="replace", timeout=a.timeout)
        except subprocess.TimeoutExpired: return job, None, "longer than %g s" % a.timeout
        try: d = json.loads(r.stdout.strip().splitlines()[-1]); assert d["winner"] in ("a", "b", "draw"); return job, d, ""
        except Exception: return job, None, (r.stderr or r.stdout or "no output").strip()[-300:]

    t = time.time(); done, bad, skipped, begun = [], [], 0, set()
    with cf.ThreadPoolExecutor(a.jobs) as pool:
        for job, d, why in pool.map(play, jobs):
            if why is None: skipped += 1; continue
            (done if d else bad).append((job, d or why))
            if len(bad) == 10 and not done: sys.exit(f"the first ten matches all failed, for example {bad[0][0]}: {bad[0][1]}")
    win = {}; first = [0, 0]
    for (x, y, swap, _), d in done:
        w = d["winner"]; f = 1 if w == "a" else .5 if w == "draw" else 0; s = (1 - f) if swap else f
        win.setdefault((x, y), []).append(s)
        if x != y: win.setdefault((y, x), []).append(1 - s)
        first[0] += f; first[1] += 1
    wide = max(map(len, names)) + 2; col = max(14, wide); cell = lambda v: f"{100 * sum(v) / len(v):.0f} ({wilson(sum(v), len(v))[0]}-{wilson(sum(v), len(v))[1]})" if v else "-"
    print(f"{len(done)} matches in {time.time() - t:.0f} s" + (f", {skipped} not started because of --limit" if skipped else "") + (f", {len(bad)} FAILED, for example {bad[0][0]}: {bad[0][1]}" if bad else ""))
    if a.ladder:
        for x, y in pairs: v = win.get((x, y), []); print(f"{x:>{wide}} beats {y}: {cell(v)}" + ("" if v and wilson(sum(v), len(v))[0] > 50 else "   <- no match was finished" if not v else "   <- not shown to be stronger"))
    else:
        print(" " * wide + "".join(f"{n:>{col}}" for n in names) + f"{'mean':>8}"); mean = {}
        for x in names:
            v = [sum(win[(x, y)]) / len(win[(x, y)]) for y in names if y != x and win.get((x, y))]; mean[x] = 100 * st.mean(v) if v else 50
            print(f"{x:>{wide}}" + "".join(f"{(cell(win.get((x, y))) if x != y else '.'):>{col}}" for y in names) + f"{mean[x]:8.0f}")
        for x in names:
            if len(names) > 2 and all(wilson(sum(win[(x, y)]), len(win[(x, y)]))[0] > 50 for y in names if y != x and win.get((x, y))): print(f"'{x}' beats every other plan: one best way to win")
    lo, hi = wilson(*first); print(f"first side wins {100 * first[0] / max(1, first[1]):.0f} ({lo}-{hi})" + ("   <- the sides are not equal" if lo > 50 or hi < 50 else ""))
    for k in sorted({k for _, d in done for k, v in d.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}):
        v = sorted(d[k] for _, d in done if isinstance(d.get(k), (int, float))); print(f"{k}: shortest {v[0]:g}, a tenth below {v[len(v) // 10]:g}, middle {st.median(v):g}, a tenth above {v[-1 - len(v) // 10]:g}, longest {v[-1]:g}")
    shape([d for _, d in done])
    if a.out: json.dump([{"a": j[1] if j[2] else j[0], "b": j[0] if j[2] else j[1], "seed": j[3], **d} for j, d in done], open(a.out, "w", encoding="utf8"), indent=0)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # a Windows console cannot print every character
    main()
