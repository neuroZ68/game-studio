#!/usr/bin/env python3
"""Run a game engine unseen, one queue for everybody on this computer. Standard library only.

  engine.py run [--timeout 120] [--alone] -- CMD ARGS...   any engine or program
  engine.py import                                         Godot 4: import new and changed assets
  engine.py check                                          Godot 4: load every script, scene, resource and shader; print what fails
  engine.py test res://tests/x.tscn [--timeout 120]        Godot 4: run headless (the scene must quit itself); exit code 1 on errors
  engine.py play [res://x.tscn] --do "..." [--out DIR]     Godot 4: play with real input and take pictures.
                                                           Without a scene it starts where a player starts: the project's main scene.
  engine.py export PRESET OUTFILE                          Godot 4: release build
  engine.py status                                         who is running and who is waiting

  --do is a timed script, "seconds command; seconds command; ...":
      shot NAME | strip NAME COUNT GAP (COUNT pictures, GAP seconds apart, in one image: this is how to look at motion)
      press ACTION | release ACTION | tap ACTION | key KEYNAME | eval EXPRESSION | until EXPRESSION (waits up to 60 s)
      click X Y [right] [shift] [ctrl] | down X Y | up X Y | drag X Y X2 Y2 SECONDS (box selection)
      look DX DY SECONDS (mouse movement for games that capture the mouse) | stick AXIS VALUE (controller; 0-3 sticks, 4-5 triggers)
      Times count from the start; while a strip, drag, look or until runs, the clock waits, and later steps move back by as much.
      EXPRESSION sees `tree`, `scene`, `Input` and the project's autoloads by name. X Y are window pixels.
      Example: --do "1 shot title; 1.5 tap ui_accept; 3 shot first_view; 4 press ui_right; 4 strip run 8 0.08; 6 release ui_right; 6 shot end"

Options for all: --free 1.5 (GB of memory that must be free before a start; Unity 5, Unreal more; waits --patience 1800 seconds)
                 --project DIR (default: nearest folder with project.godot)  --engine PATH (or GODOT in the environment)
                 --slots N (or GAME_STUDIO_SLOTS; default 1 per 6 GB of memory, 1 to 6)  --show (use a normal visible window)
                 --real-saves (default: check, test and play get their own user-data folder, PROJECT/.studio/userdata; run only with --own-saves)

Why each part exists, so that you can drop what you do not need:
- unseen: windows that open while the user works steal their keyboard. Windows: a separate desktop. Linux: xvfb-run if present.
  macOS: no such trick known to the author; windows will show.
- queue: several agents starting engines at once exhaust memory and corrupt a shared import cache. First come, first served.
- own user data: automated runs once overwrote a player's real save slots.
- only what this tool started is ever stopped, with its child processes.
Tried on Windows 10 with Godot 4.8. Linux and macOS paths are written but untested.
"""
import argparse, json, os, re, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

WIN = os.name == "nt"
HERE = Path(__file__).resolve().parent
LOCKS = Path(os.environ.get("GAME_STUDIO_LOCKS") or Path(tempfile.gettempdir()) / "game_studio_locks")


# ------------------------------------------------------------------ processes
if WIN:
    import ctypes
    from ctypes import wintypes as w
    k32, u32 = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("user32", use_last_error=True)

    class STARTUP(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("r1", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR)] + \
                   [(n, w.DWORD) for n in ("x", "y", "xs", "ys", "xc", "yc", "fill", "flags")] + \
                   [("show", w.WORD), ("cb2", w.WORD), ("r2", ctypes.c_void_p), ("i", w.HANDLE), ("o", w.HANDLE), ("e", w.HANDLE)]

    class PROCINFO(ctypes.Structure):
        _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]

    class JOBLIMIT(ctypes.Structure):                         # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [("t1", ctypes.c_int64), ("t2", ctypes.c_int64), ("flags", w.DWORD), ("min", ctypes.c_size_t), ("max", ctypes.c_size_t),
                    ("active", w.DWORD), ("aff", ctypes.c_size_t), ("prio", w.DWORD), ("sched", w.DWORD), ("io", ctypes.c_uint64 * 6),
                    ("pm", ctypes.c_size_t), ("jm", ctypes.c_size_t), ("pp", ctypes.c_size_t), ("pj", ctypes.c_size_t)]

    class MEMORY(ctypes.Structure):
        _fields_ = [("len", w.DWORD), ("load", w.DWORD)] + [(n, ctypes.c_uint64) for n in ("total", "free", "c", "d", "e", "f", "g")]

    class SECURITY(ctypes.Structure):
        _fields_ = [("len", w.DWORD), ("desc", ctypes.c_void_p), ("inherit", w.BOOL)]

    for f, res, args in ((u32.CreateDesktopW, w.HANDLE, [w.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, w.DWORD, w.DWORD, ctypes.c_void_p]),
                         (u32.CloseDesktop, w.BOOL, [w.HANDLE]), (k32.OpenProcess, w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]),
                         (k32.CreateJobObjectW, w.HANDLE, [ctypes.c_void_p, w.LPCWSTR]), (k32.AssignProcessToJobObject, w.BOOL, [w.HANDLE, w.HANDLE]),
                         (k32.SetInformationJobObject, w.BOOL, [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]),
                         (k32.TerminateJobObject, w.BOOL, [w.HANDLE, w.UINT]), (k32.WaitForSingleObject, w.DWORD, [w.HANDLE, w.DWORD]),
                         (k32.GetExitCodeProcess, w.BOOL, [w.HANDLE, ctypes.POINTER(w.DWORD)]), (k32.CloseHandle, w.BOOL, [w.HANDLE]),
                         (k32.ResumeThread, w.DWORD, [w.HANDLE]),
                         (k32.CreateFileW, w.HANDLE, [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE])):
        f.restype, f.argtypes = res, args


def quiet_rm(p):
    """a file that somebody reads at this moment cannot be deleted on Windows: old tickets expire by themselves"""
    try: p.unlink()
    except OSError: pass


def alive(pid):
    if not WIN:
        try: os.kill(pid, 0); return True
        except ProcessLookupError: return False
        except PermissionError: return True
    h = k32.OpenProcess(0x1000, False, pid)
    if not h: return False
    code = w.DWORD(); k32.GetExitCodeProcess(h, ctypes.byref(code)); k32.CloseHandle(h)
    return code.value == 259


def memory_gb():
    try:
        if WIN:
            m = MEMORY(); m.len = ctypes.sizeof(MEMORY); k32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.total / 2**30
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    except (OSError, ValueError, AttributeError): return 8


def free_gb():
    """Memory that a new program could use now. The number of slots knows only how much the computer has, not what is left of it."""
    try:
        if WIN:
            m = MEMORY(); m.len = ctypes.sizeof(MEMORY); k32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.free / 2**30
        with open("/proc/meminfo") as f: return next(int(l.split()[1]) for l in f if l.startswith("MemAvailable")) / 2**20
    except (OSError, ValueError, StopIteration): return 99


def run_unseen(cmd, cwd, env, timeout, log, show=False, stop_when=None):
    """Run cmd with all output in the file log. Returns (exit code, 'done' | 'timeout' | 'broken'). Stops the whole family on timeout."""
    end = time.time() + timeout

    def watch(step):
        while True:
            if step(): return "done"
            if time.time() > end: return "timeout"
            if stop_when and log.exists() and stop_when(log.read_text("utf8", "replace")):
                t = time.time() + 6                              # it may still be finishing by itself
                while time.time() < t:
                    if step(): return "done"
                return "broken"

    if not WIN:
        if not show and sys.platform.startswith("linux") and not os.environ.get("DISPLAY") and shutil.which("xvfb-run"): cmd = ["xvfb-run", "-a"] + cmd
        elif not show and sys.platform.startswith("linux") and shutil.which("xvfb-run") and "--headless" not in cmd: cmd = ["xvfb-run", "-a"] + cmd
        with open(log, "wb") as f:
            p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)

            def step():
                try: p.wait(1); return True
                except subprocess.TimeoutExpired: return False
            state = watch(step)
            if state != "done":
                try: os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                p.wait()
        return p.returncode, state

    sa = SECURITY(ctypes.sizeof(SECURITY), None, True)
    out = k32.CreateFileW(str(log), 0x40000000, 3, ctypes.byref(sa), 2, 0x80, None)
    nul = k32.CreateFileW("NUL", 0x80000000, 3, ctypes.byref(sa), 3, 0x80, None)
    si = STARTUP(); si.cb = ctypes.sizeof(STARTUP); si.flags = 0x100; si.i, si.o, si.e = nul, out, out; pi = PROCINFO(); desk = None
    if not show:
        desk = u32.CreateDesktopW("GameStudio", None, None, 0, 0x10000000, None); si.desktop = "GameStudio" if desk else None
    block = ctypes.create_unicode_buffer("\0".join(f"{k}={v}" for k, v in sorted(env.items(), key=lambda x: x[0].upper())) + "\0\0")
    line = ctypes.create_unicode_buffer(subprocess.list2cmdline(cmd))
    job = k32.CreateJobObjectW(None, None); lim = JOBLIMIT(); lim.flags = 0x2000      # everything in the job ends with it
    k32.SetInformationJobObject(job, 9, ctypes.byref(lim), ctypes.sizeof(lim))
    flags = 0x4 | 0x400 | (0 if show else 0x08000000)                                  # suspended until it is in the job, unicode env, no console
    if not k32.CreateProcessW(None, line, None, None, True, flags, block, str(cwd), ctypes.byref(si), ctypes.byref(pi)):
        sys.exit(f"could not start {cmd[0]}: {ctypes.WinError(ctypes.get_last_error())}")
    k32.AssignProcessToJobObject(job, pi.process); k32.ResumeThread(pi.thread)
    state = watch(lambda: k32.WaitForSingleObject(pi.process, 1000) != 0x102)
    if state != "done": k32.TerminateJobObject(job, 9); k32.WaitForSingleObject(pi.process, 5000)
    code = w.DWORD(); k32.GetExitCodeProcess(pi.process, ctypes.byref(code))
    for h in (pi.process, pi.thread, job, out, nul): k32.CloseHandle(h)
    if desk: u32.CloseDesktop(desk)
    return code.value, state


# ------------------------------------------------------------------ the queue
class Turn:
    """First come, first served. Tickets are files that their owner keeps fresh; slots belong to a process and are free when it is gone.
    alone=True takes every slot (imports and builds). skip() is asked while waiting: True means somebody else has done the work already."""
    def __init__(self, slots, what, alone=False, skip=None, room=0, patience=1800):
        self.room, self.end = room, time.time() + patience       # room: GB of memory that must be free
        self.slots, self.what, self.need, self.skip = slots, what, slots if alone else 1, skip
        self.got, self.skipped = [], False
        self.ticket = LOCKS / f"ticket_{time.time():.3f}_{os.getpid()}"

    def _take(self, n):
        p = LOCKS / f"slot_{n}"
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, f"{os.getpid()} {self.what}".encode()); os.close(fd); return True
        except (FileExistsError, PermissionError):
            try:
                t = p.read_text()
                if (t and not alive(int(t.split()[0]))) or (not t and time.time() - p.stat().st_mtime > 5): p.unlink()
            except (OSError, ValueError): pass
            return False

    def __enter__(self):
        LOCKS.mkdir(parents=True, exist_ok=True); told, t0 = 0, time.time()
        while True:
            if self.skip and self.skip(): self.__exit__(); self.skipped = True; return self
            if free_gb() < self.room:                             # wait outside the queue, so that smaller jobs of others go on
                quiet_rm(self.ticket)
                if time.time() > self.end: sys.exit(f"NOT STARTED: only {free_gb():.1f} GB of memory free, {self.room:g} wanted (--free, --patience)")
                if not told: print(f"(waiting: {free_gb():.1f} GB of memory free, {self.room:g} wanted)", flush=True); told = 1
                time.sleep(5); continue
            try: self.ticket.write_text(self.what)
            except OSError: time.sleep(.1); continue                 # Windows: somebody is reading it at this very moment
            queue = []
            for f in LOCKS.glob("ticket_*"):
                try:
                    if time.time() - f.stat().st_mtime > 20: f.unlink()
                    else: queue.append((float(f.name.split("_")[1]), f.name))
                except (OSError, ValueError): pass
            ahead = [q for q in sorted(queue) if q[1] < self.ticket.name]
            if not ahead:
                for n in range(self.slots):
                    if n not in self.got and len(self.got) < self.need and self._take(n): self.got.append(n)
                if len(self.got) == self.need: quiet_rm(self.ticket); return self
            if time.time() - t0 > 15 + 120 * told: print(f"(waiting {time.time() - t0:.0f} s, {len(ahead)} ahead of you)", flush=True); told += 1
            time.sleep(0.4)

    def __exit__(self, *a):
        for n in self.got: (LOCKS / f"slot_{n}").unlink(missing_ok=True)
        self.got = []; quiet_rm(self.ticket)


# ------------------------------------------------------------------ Godot
def find_project(given):
    if given: return Path(given).resolve()
    for d in [Path.cwd(), *Path.cwd().parents]:
        if (d / "project.godot").exists(): return d
    return Path.cwd()


def find_godot(given):
    for c in (given, os.environ.get("GODOT"), shutil.which("godot"), shutil.which("godot4")):
        if c and Path(c).exists(): return str(Path(c))
    spots = [r"C:\Program Files (x86)\Steam\steamapps\common\Godot Engine\godot*.exe", r"C:\Program Files\Godot*\Godot*.exe",
             "/Applications/Godot*.app/Contents/MacOS/Godot", str(Path.home() / ".steam/steam/steamapps/common/Godot Engine/godot*")]
    for s in spots:
        base = Path(s.split("*")[0]).parent
        while not base.exists() and base != base.parent: base = base.parent
        try: hits = sorted(base.glob(str(Path(s).relative_to(base))))
        except (ValueError, OSError): hits = []
        if hits: return str(hits[-1])
    sys.exit("Godot not found. Give --engine PATH or set GODOT.")


NOISE = re.compile(r"^\s*$|^(Godot Engine v|OpenGL API|Vulkan|D3D12|Metal|WASAPI)")
ERROR = re.compile(r"\s*(SCRIPT ERROR|ERROR|USER ERROR|USER SCRIPT ERROR|WARNING|USER WARNING)\b")
BROKEN = re.compile(r"SCRIPT ERROR: (Parse|Compile) Error|Failed to load script")


def digest(text, only_errors=False):
    """Print the useful lines once or twice each, not the 300 repeats. Returns the number of errors."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", text); seen, out, bad, follow = {}, [], 0, False
    for l in text.splitlines():
        is_err = bool(ERROR.match(l)); follow = is_err or (follow and re.match(r"\s+(at:|GDScript backtrace|\[\d+\])", l) is not None)
        bad += is_err and "WARNING" not in l.split(":")[0]
        if NOISE.match(l) or (only_errors and not follow and not l.startswith("FAILED")): continue
        seen[l] = seen.get(l, 0) + 1
        if seen[l] <= 2: out.append(l)
    print("\n".join(out[:200]) + (f"\n... {len(out) - 200} more lines" if len(out) > 200 else ""))
    many = {l: n for l, n in seen.items() if n > 2 and ERROR.match(l)}
    for l, n in sorted(many.items(), key=lambda x: -x[1])[:8]: print(f"  ({n} times) {l.strip()[:140]}")
    return bad


def main():
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--free", type=float, default=float(os.environ.get("GAME_STUDIO_FREE") or 1.5)); common.add_argument("--patience", type=float, default=1800)
    common.add_argument("--project"); common.add_argument("--engine"); common.add_argument("--slots", type=int)
    common.add_argument("--show", action="store_true"); common.add_argument("--real-saves", action="store_true"); common.add_argument("--timeout", type=float)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run", parents=[common]); r.add_argument("--alone", action="store_true"); r.add_argument("--own-saves", action="store_true"); r.add_argument("command", nargs=argparse.REMAINDER)
    for c in ("import", "check", "status"): sp.add_parser(c, parents=[common])
    t = sp.add_parser("test", parents=[common]); t.add_argument("scene")
    p = sp.add_parser("play", parents=[common]); p.add_argument("scene", nargs="?", default=""); p.add_argument("--do", default="2 shot start")
    p.add_argument("--out"); p.add_argument("--size", default="1280x720")
    e = sp.add_parser("export", parents=[common]); e.add_argument("preset"); e.add_argument("outfile")
    a = ap.parse_args()
    slots = a.slots or int(os.environ.get("GAME_STUDIO_SLOTS") or max(1, min(6, int(memory_gb() // 6))))
    if a.cmd == "status":
        for f in sorted(LOCKS.glob("slot_*")) + sorted(LOCKS.glob("ticket_*")): print(f.name, f.read_text())
        print(f"{slots} slots, {free_gb():.1f} GB of memory free, locks in {LOCKS}"); return
    root = find_project(a.project); env = dict(os.environ); env["GAME_TEST"] = "1"
    if (a.cmd in ("check", "test", "play") and not getattr(a, "real_saves", False)) or (a.cmd == "run" and a.own_saves):
        own = root / ".studio" / "userdata"; own.mkdir(parents=True, exist_ok=True); (root / ".studio" / ".gdignore").touch()
        env.update({"APPDATA": str(own), "XDG_DATA_HOME": str(own)})        # where Godot (and many others) keep user data on Windows and Linux
        if sys.platform == "darwin": env["HOME"] = str(own)

    def go(cmd, timeout, alone=False, skip=None, fail_fast=False):
        fd, name = tempfile.mkstemp(prefix="game_studio_", suffix=".log"); os.close(fd); log = Path(name)
        with Turn(slots, f"{a.cmd} {root.name}", alone, skip, a.free, a.patience) as turn:
            if turn.skipped: log.unlink(); return 0, "skipped", "", 0
            began = time.time(); code, state = run_unseen(cmd, root, env, a.timeout or timeout, log, a.show, BROKEN.search if fail_fast else None)
        text = log.read_text("utf8", "replace")
        try: log.unlink()
        except OSError: pass
        return code, state, text, began

    if a.cmd == "run":
        cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
        if not cmd: sys.exit("nothing to run: engine.py run -- CMD ARGS")
        cmd[0] = shutil.which(cmd[0]) or cmd[0]
        code, state, text, _ = go(cmd, 120, a.alone); print(text[-20000:])
        if state == "timeout": print("STOPPED at the time limit")
        sys.exit(code if state == "done" else 1)

    godot = [find_godot(a.engine), "--path", str(root)]
    LOCKS.mkdir(parents=True, exist_ok=True); stamp = LOCKS / f"{a.cmd}_{re.sub(r'[^A-Za-z0-9]', '_', str(root))[-90:]}.json"; asked = time.time()

    def covered():                                            # somebody's import or check of this project began after we asked: use theirs
        try: return json.loads(stamp.read_text("utf8"))["began"] > asked
        except (OSError, ValueError, KeyError): return False

    if a.cmd in ("import", "check"):
        args = ["--headless", "--import"] if a.cmd == "import" else ["--headless", "-s", str(HERE / "godot_harness.gd"), "--", "--check"]
        code, state, text, began = go(godot + args, 600, alone=a.cmd == "import", skip=covered)
        if state == "skipped": text = json.loads(stamp.read_text("utf8"))["text"]; print("(another agent's run, begun after you asked)")
        elif state == "done": stamp.write_text(json.dumps({"began": began, "text": text[-200000:]}), "utf8")
        bad = digest(text, only_errors=a.cmd == "import") + (state == "timeout") + (a.cmd == "check" and code != 0)
    elif a.cmd == "test":
        code, state, text, _ = go(godot + ["--headless", a.scene], 120, fail_fast=True); bad = digest(text) + (code != 0)
        if state != "done": bad += 1; print("STOPPED: scripts do not compile, see above" if state == "broken" else "TIMED OUT: the scene must call get_tree().quit()")
    elif a.cmd == "export":
        Path(a.outfile).resolve().parent.mkdir(parents=True, exist_ok=True)
        code, state, text, _ = go(godot + ["--headless", "--export-release", a.preset, str(Path(a.outfile).resolve())], 900, alone=True)
        bad = digest(text) + (code != 0) + (state != "done"); print("export", state, a.outfile if Path(a.outfile).exists() else "NO FILE WRITTEN")
    else:
        steps = [s.strip() for s in a.do.split(";") if s.strip()]
        for s in steps:
            if not re.match(r"\d+(\.\d+)?\s+\w+", s): sys.exit(f"every step begins with its time in seconds, for example '2 shot start'. Not so: '{s}'")
        out = Path(a.out or root / ".studio" / "shots").resolve(); out.mkdir(parents=True, exist_ok=True)
        fd, job = tempfile.mkstemp(prefix="game_studio_", suffix=".json"); os.close(fd)
        Path(job).write_text(json.dumps({"scene": a.scene, "steps": steps, "out": out.as_posix()}), "utf8")
        length = max(float(s.split()[0]) for s in steps) + 60 * sum(s.split()[1] == "until" for s in steps)
        code, state, text, _ = go(godot + ["--audio-driver", "Dummy", "--resolution", a.size, "-s", str(HERE / "godot_harness.gd"), "--", f"--job={job}"], length + 90)
        os.unlink(job); bad = digest(text) + (code != 0)
        if state != "done": bad += 1; print("TIMED OUT")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
