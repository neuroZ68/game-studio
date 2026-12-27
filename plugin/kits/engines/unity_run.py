#!/usr/bin/env python3
"""Unity unseen, in the shared queue of engine.py, with UnityHarness.cs in the project. Standard library only.
Tried on Windows 10 with Unity 6000.2.8f1: run -- -createProject, import, compile. check, test, play and build only with a stand-in for the editor (no licence was active).

  unity_run.py check                              import, compile, list script errors, missing scripts and broken shaders
  unity_run.py test [EditMode|PlayMode]           run the tests of the Test Framework, name the ones that fail
  unity_run.py play --do "STEPS" [--scene Assets/x.unity] [--out DIR] [--step 60]        in the editor, batch mode: quick to start after a change, no OnGUI, no UI Toolkit in the pictures
  unity_run.py play --player [--do ...]           a development build on the hidden desktop: exactly what a player sees (built again when Assets or ProjectSettings are newer)
  unity_run.py build OUT/Game.exe                 release build for this computer's system
  unity_run.py run -- ARGS...                     the right editor with your own arguments (-batchmode and -projectPath are added; with -createProject DIR it makes a project)

  Options: --project DIR (default: nearest folder with ProjectSettings) | --editor PATH | --free 5 (GB of memory that must be free before the editor starts; it waits up to --patience 1800 s) | --timeout S
  STEPS are explained at the top of UnityHarness.cs. Never add -quit to play or test: the editor would leave before they begin.
  engine.py is looked for in GAME_STUDIO_TOOLS, next to this file, and in ../../tools.
"""
import argparse, os, re, sys, tempfile, time, xml.etree.ElementTree as ET
from pathlib import Path
sys.dont_write_bytecode = True                                  # leave no __pycache__ in the plugin
HERE = Path(__file__).resolve().parent
for d in (os.environ.get("GAME_STUDIO_TOOLS"), HERE, HERE.parent.parent / "tools"):
    if d and (Path(d) / "engine.py").exists(): sys.path.insert(0, str(d)); break
import engine as E

LICENCE = re.compile(r"No valid Unity Editor license")          # exit code 198. It is checked late, after the import, so an earlier step can seem to work without a licence
SHOW = re.compile(r"HARNESS |error CS\d+|: error|Exception|Aborting batchmode|another Unity instance|Scripts have compiler errors|Error building|Build Finished|Multiple precompiled|cannot be found|Shader error|^Unity\.exe|Crash!!!", re.I)
HIDE = re.compile(r"^\s*at |Licensing::|\[Package Manager\]|LogAssemblyErrors|Refreshing native plugins|^Start importing|Licensing Client", re.I)


def free_gb():
    if E.WIN:
        m = E.MEMORY(); m.len = E.ctypes.sizeof(m); E.k32.GlobalMemoryStatusEx(E.ctypes.byref(m)); return m.free / 2**30
    try: return next(int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith("MemAvailable")) / 2**20
    except (OSError, StopIteration): return 99


class RoomyTurn(E.Turn):
    """A turn in the queue that is only taken while enough memory is free. Waits outside the queue, so that small jobs of others go on."""
    def __init__(self, slots, what, need, patience): super().__init__(slots, what); self.gb, self.end = need, time.time() + patience

    def __enter__(self):
        told = False
        while True:
            if free_gb() >= self.gb:
                super().__enter__()
                if free_gb() >= self.gb: return self
                self.__exit__()                                  # somebody was quicker: give the place back and wait again
            if not told: print(f"(only {free_gb():.1f} GB of memory free, {self.gb:g} wanted: waiting)", flush=True); told = True
            if time.time() > self.end: sys.exit(f"NOT STARTED: never {self.gb:g} GB of memory free in the time allowed")
            time.sleep(5)


def find_editor(root, given):
    if given: return given
    try: want = re.search(r"m_EditorVersion: (\S+)", (root / "ProjectSettings/ProjectVersion.txt").read_text("utf8")).group(1)
    except (OSError, AttributeError): want = None
    hubs = [Path(p) for p in (r"C:\Program Files\Unity\Hub\Editor", "/Applications/Unity/Hub/Editor", str(Path.home() / "Unity/Hub/Editor"))]
    have = {v.name: x for h in hubs if h.exists() for v in h.iterdir() for x in (v / "Editor/Unity.exe", v / "Unity.app/Contents/MacOS/Unity", v / "Editor/Unity") if x.exists()}
    if want in have: return str(have[want])
    if want: sys.exit(f"the project wants Unity {want}, installed are {', '.join(have) or 'none'}. Another version would convert the project: give --editor PATH if you mean it")
    if have: return str(have[sorted(have)[-1]])
    sys.exit("no Unity editor found: give --editor PATH")


def digest(text, all_errors=True):
    seen, n = {}, 0
    for l in text.splitlines():
        l = l.rstrip()
        if not SHOW.search(l) or HIDE.search(l): continue
        seen[l] = seen.get(l, 0) + 1
        if seen[l] == 1 and n < 120: print(l[:400]); n += 1
    if LICENCE.search(text): print("LICENCE: Unity found no valid licence (it was started and imported, then left with code 198). Only the user can change that: open Unity Hub and sign in. Do not try again before, and do not look for a way round.")


def main():
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("cmd", choices=["check", "test", "play", "build", "run"]); ap.add_argument("rest", nargs="*")
    ap.add_argument("--do", default="2 shot start"); ap.add_argument("--scene"); ap.add_argument("--out"); ap.add_argument("--step"); ap.add_argument("--player", action="store_true"); ap.add_argument("--size", default="1280x720")
    ap.add_argument("--project"); ap.add_argument("--editor"); ap.add_argument("--free", type=float, default=5); ap.add_argument("--patience", type=float, default=1800); ap.add_argument("--timeout", type=float); ap.add_argument("--log")
    argv = sys.argv[1:]; extra = argv[argv.index("--") + 1:] if "--" in argv else []; a = ap.parse_args(argv[:argv.index("--")] if "--" in argv else argv)
    root = Path(a.project).resolve() if a.project else next((d for d in [Path.cwd(), *Path.cwd().parents] if (d / "ProjectSettings").is_dir()), Path.cwd())
    slots = int(os.environ.get("GAME_STUDIO_SLOTS") or max(1, min(6, int(E.memory_gb() // 6)))); w, h = a.size.split("x")

    def go(cmd, timeout, editor=True):
        log = Path(a.log).resolve() if a.log else Path(tempfile.mkstemp(prefix="unity_", suffix=".log")[1]); own = Path(str(log) + ".unity")
        with RoomyTurn(slots, f"unity {a.cmd} {root.name}", a.free if editor else 1.5, a.patience):
            t = time.time(); code, state = E.run_unseen([str(c) for c in cmd] + ["-logFile", str(own)], root, dict(os.environ, GAME_TEST="1"), a.timeout or timeout, log)
        text = (own.read_text("utf8", "replace") if own.exists() else "") + "\n" + log.read_text("utf8", "replace")
        digest(text); print(f"({'editor' if editor else 'player'}: {state}, exit code {code}, {time.time() - t:.0f} s, full log {own if a.log else 'deleted'})")
        if not a.log:
            for f in (log, own):
                try: f.unlink()
                except OSError: pass
        return code if state == "done" else 1

    unity = lambda: [find_editor(root, a.editor), "-batchmode", "-projectPath", str(root)]
    if a.cmd == "run": sys.exit(go(([find_editor(root, a.editor), "-batchmode"] if "-createProject" in extra else unity()) + extra, 1800))
    if a.cmd == "check": sys.exit(go(unity() + ["-nographics", "-executeMethod", "UnityHarness.Check"], 1800))
    if a.cmd == "build": sys.exit(go(unity() + ["-executeMethod", "UnityHarness.Build", "-harnessBuild", str(Path(a.rest[0]).resolve())], 3600))
    if a.cmd == "test":
        out = root / "Library" / "harness_tests.xml"; out.parent.mkdir(exist_ok=True); out.unlink(missing_ok=True)
        code = go(unity() + ["-runTests", "-testPlatform", (a.rest or ["EditMode"])[0], "-testResults", str(out)], 1800)
        if not out.exists(): print("NO RESULTS WRITTEN: the tests did not run"); sys.exit(1)
        t = ET.parse(out).getroot(); print(f"tests: {t.get('total')}, passed {t.get('passed')}, failed {t.get('failed')}, skipped {t.get('skipped')}")
        for c in t.iter("test-case"):
            if c.get("result") == "Failed": print("FAILED", c.get("fullname"), "|", (c.findtext("failure/message") or "").strip().replace("\n", " ")[:300])
        sys.exit(1 if int(t.get("failed") or 0) or code else 0)
    out = str(Path(a.out or root / "Library" / "harness_shots").resolve())
    steps = ["-harnessDo", a.do, "-harnessOut", out] + (["-harnessStep", a.step] if a.step else []); length = 120 + 60 * a.do.count("until") + max([float(m) for m in re.findall(r"(?:^|;)\s*(\d+(?:\.\d+)?)", a.do)] or [0])
    if not a.player: sys.exit(go(unity() + ["-executeMethod", "UnityHarness.Play"] + (["-harnessScene", a.scene] if a.scene else []) + steps, length + 600))
    exe = root / "Library" / "HarnessBuild" / "Game.exe"; newest = max((f.stat().st_mtime for d in ("Assets", "ProjectSettings", "Packages") for f in (root / d).rglob("*") if f.is_file()), default=0)
    if not exe.exists() or exe.stat().st_mtime < newest:
        print("(building a development build first)", flush=True)
        if go(unity() + ["-executeMethod", "UnityHarness.Build", "-harnessBuild", str(exe), "-harnessDev"] + (["-harnessScene", a.scene] if a.scene else []), 3600): sys.exit("BUILD FAILED")
        os.utime(exe)
    sys.exit(go([str(exe), "-screen-fullscreen", "0", "-screen-width", w, "-screen-height", h] + steps, length, editor=False))


if __name__ == "__main__":
    main()
