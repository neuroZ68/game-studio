#!/usr/bin/env python3
"""One ledger for everything that costs the user money, with limits that hold while many agents work at once. Standard library only.

  spend.py init --total 10 art=6 sound=4            set the limits the user agreed to (writes studio_budget.json)
  spend.py run  --on art --estimate 0.05 --what "tree sheet" -- CMD ARGS...
                                                    book the estimate, run the paid command, then book what it really cost
  spend.py reserve --on art --estimate 0.05 --what "tree sheet"      -> prints an id      (when no command does the paying)
  spend.py settle ID --cost 0.043 [--out file.png]  or  settle ID --failed
  spend.py show [--last 10]                         what is spent, reserved and left

In Python:   import spend;  with spend.booked("art", 0.05, "tree sheet") as b: ...; b.cost = 0.043; b.out = "x.png"

`run` finds the real cost in the command's output: the last line like  cost=0.043  or  "cost": 0.043 . Without one the estimate stays booked,
also when the command failed: it may have paid before it broke. When you know that nothing was charged:  settle ID --failed  (books 0).
The estimate is taken BEFORE the call. That is the point: ten agents that each check the balance first and pay afterwards will overrun it.
This tool never sees a key. Give keys to the paid command through its own environment variables, never on a command line.
Numbers are in the currency you agreed with the user. The ledger is studio_spend.jsonl beside the budget file: one line per purchase.
"""
import argparse, contextlib, json, os, re, subprocess, sys, time
from pathlib import Path


def home():
    if os.environ.get("STUDIO_BUDGET"): return Path(os.environ["STUDIO_BUDGET"]).resolve().parent
    for d in [Path.cwd(), *Path.cwd().parents]:
        if (d / "studio_budget.json").exists(): return d
    sys.exit("no studio_budget.json here or above. The user sets the limits first: spend.py init --total 10 art=6 sound=4")


@contextlib.contextmanager
def _lock(d):
    p, t0 = d / ".studio_spend.lock", time.time()
    while True:
        try: os.close(os.open(p, os.O_CREAT | os.O_EXCL)); break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - p.stat().st_mtime > 60: p.unlink(); continue      # its owner is gone: nobody holds it longer than a moment
            except OSError: pass
            if time.time() - t0 > 120: sys.exit(f"cannot get {p}")
            time.sleep(0.1)
    try: yield
    finally: p.unlink(missing_ok=True)


def _rows(d):
    f = d / "studio_spend.jsonl"
    return [json.loads(l) for l in f.read_text("utf8").splitlines() if l.strip()] if f.exists() else []


def _write(d, rows):
    tmp = d / "studio_spend.tmp"; tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf8"); os.replace(tmp, d / "studio_spend.jsonl")


def reserve(on, estimate, what):
    if not 0 <= estimate < float("inf"): sys.exit("the estimate must be zero or more")
    d = home(); limits = json.loads((d / "studio_budget.json").read_text("utf8"))
    if on not in limits["parts"]: sys.exit(f"'{on}' has no budget. Known: {', '.join(limits['parts'])}")
    with _lock(d):
        rows = _rows(d); part = sum(r["cost"] for r in rows if r["on"] == on); total = sum(r["cost"] for r in rows)
        if part + estimate > limits["parts"][on] + 1e-9 or total + estimate > limits["total"] + 1e-9:
            sys.exit(f"BUDGET STOP: {on} has used {part:.2f} of {limits['parts'][on]:.2f}, everything {total:.2f} of {limits['total']:.2f}; this needs {estimate:.2f}. Only the user can raise a limit.")
        rid = f"{int(time.time() * 1000)}-{os.getpid()}-{len(rows)}"
        rows.append({"id": rid, "when": time.strftime("%Y-%m-%d %H:%M"), "on": on, "what": what[:200], "cost": round(estimate, 5), "state": "reserved"}); _write(d, rows)
    return rid


def settle(rid, cost=None, out="", failed=False, broke=False):          # failed: nothing was charged unless cost says so. broke: we do not know
    if cost is not None and cost < 0: sys.exit("a cost cannot be negative")
    d = home()
    with _lock(d):
        rows = _rows(d); hit = [r for r in rows if r["id"] == rid]
        if not hit: sys.exit(f"no purchase {rid}")
        if failed: hit[0]["cost"] = round(cost or 0.0, 5)
        elif cost is not None: hit[0]["cost"] = round(cost, 5)
        hit[0]["state"] = "failed" if failed or (broke and cost is not None) else "failed, perhaps charged: estimate kept" if broke else "paid" if cost is not None else "paid, cost unknown: estimate kept"
        if out: hit[0]["out"] = str(out)
        _write(d, rows)
    return hit[0]


class Booking: cost, out, id = None, "", ""


@contextlib.contextmanager
def booked(on, estimate, what):
    b = Booking(); b.id = reserve(on, estimate, what)
    try: yield b
    except BaseException: settle(b.id, b.cost, b.out, broke=True); raise
    settle(b.id, b.cost, b.out)


def main():
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("init"); i.add_argument("--total", type=float, required=True); i.add_argument("parts", nargs="+")
    for c in ("run", "reserve"):
        q = sp.add_parser(c); q.add_argument("--on", required=True); q.add_argument("--estimate", type=float, required=True); q.add_argument("--what", required=True)
        if c == "run": q.add_argument("--out", default=""); q.add_argument("command", nargs=argparse.REMAINDER)
    s = sp.add_parser("settle"); s.add_argument("id"); s.add_argument("--cost", type=float); s.add_argument("--out", default=""); s.add_argument("--failed", action="store_true")
    v = sp.add_parser("show"); v.add_argument("--last", type=int, default=5)
    a = ap.parse_args()
    if a.cmd == "init":
        f = Path.cwd() / "studio_budget.json"
        if f.exists(): sys.exit(f"{f} exists. A changed limit is the user's decision: edit the file when they have said so.")
        parts = {k: float(x) for k, x in (p.split("=") for p in a.parts)}; f.write_text(json.dumps({"total": a.total, "parts": parts}, indent=1), "utf8"); print(f"limits written to {f}")
    elif a.cmd == "reserve": print(reserve(a.on, a.estimate, a.what))
    elif a.cmd == "settle": r = settle(a.id, a.cost, a.out, a.failed); print(r["state"], r["cost"])
    elif a.cmd == "run":
        cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
        if not cmd: sys.exit("nothing to run: spend.py run --on X --estimate N --what '...' -- CMD")
        rid = reserve(a.on, a.estimate, a.what)
        try: r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8", errors="replace")
        except OSError as e: settle(rid, failed=True); sys.exit(f"could not start: {e}")
        print(r.stdout, end=""); print(r.stderr, end="", file=sys.stderr)
        found = re.findall(r'\bcost"?\s*[=:]\s*\$?([0-9]+(?:\.[0-9]+)?(?:e-?\d+)?)', r.stdout + r.stderr, re.I); cost = float(found[-1]) if found else None
        row = settle(rid, cost, a.out, broke=r.returncode != 0); print(f"[{a.on}: {row['state']}, {row['cost']}, id {rid}]"); sys.exit(r.returncode)
    else:
        d = home(); limits = json.loads((d / "studio_budget.json").read_text("utf8")); rows = _rows(d)
        for k, cap in limits["parts"].items():
            mine = [r for r in rows if r["on"] == k]; open_ = sum(r["cost"] for r in mine if r["state"] == "reserved")
            print(f"{k:12} {sum(r['cost'] for r in mine):8.2f} of {cap:.2f}   ({len(mine)} purchases, {sum(r['state'].startswith('failed') for r in mine)} failed{f', {open_:.2f} only reserved' if open_ else ''})")
        print(f"{'everything':12} {sum(r['cost'] for r in rows):8.2f} of {limits['total']:.2f}")
        for r in rows[-a.last:]: print(" ", r["when"], r["on"], r["cost"], r["state"], "|", r["what"][:80])


if __name__ == "__main__":
    main()
