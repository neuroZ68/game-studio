#!/usr/bin/env python3
"""Save a whole project as ONE verified file, somewhere other than the project's own disk folder. Standard library and git.

  backup.py --to DIR [--also raw_art notes.txt ...]

The zip holds project.bundle (everything committed, with history: commit first), the folders and files named with --also (things git ignores but
that cost money or time; also the content of large files kept by Git LFS, which a bundle does not hold), and RESTORE.txt. The bundle is cloned and compared before the old backup is replaced.
One file on purpose: a synced folder (OneDrive, Dropbox, iCloud) full of small changing files is slow, and deletions there alarm people.
"""
import argparse, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path


def git(*a, cwd):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode: sys.exit(f"git {' '.join(a)} failed:\n{r.stderr}")
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--to", required=True); ap.add_argument("--also", nargs="*", default=[]); a = ap.parse_args()
    root = Path(git("rev-parse", "--show-toplevel", cwd=Path.cwd())); dest = Path(a.to)
    if not dest.is_dir(): sys.exit(f"no such folder: {dest}")
    if dest.resolve() == root or root in dest.resolve().parents: sys.exit("that is inside the project: a backup there is lost together with it")
    open_ = git("status", "--porcelain", cwd=root)
    if open_: print(f"NOT in this backup, because not committed ({len(open_.splitlines())}):\n" + "\n".join(open_.splitlines()[:15]))
    name = f"{root.name}_backup.zip"
    with tempfile.TemporaryDirectory(prefix="backup_", ignore_cleanup_errors=True) as t:
        t = Path(t); git("bundle", "create", str(t / "project.bundle"), "--all", "HEAD", cwd=root); count = 0
        with zipfile.ZipFile(t / name, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(t / "project.bundle", "project.bundle")
            for extra in a.also:
                if not (root / extra).exists(): sys.exit(f"--also {extra}: not found")
                for p in [root / extra] if (root / extra).is_file() else sorted((root / extra).rglob("*")):
                    if p.is_file(): z.write(p, "also/" + p.relative_to(root).as_posix()); count += 1
            z.writestr("RESTORE.txt", f"1. Unzip this file.\n2. In a terminal in the unzipped folder: git clone project.bundle {root.name}\n3. Copy what is in 'also' into the new {root.name} folder.\n")
        with zipfile.ZipFile(t / name) as z:
            if z.testzip(): sys.exit("the new zip is damaged; the old backup was kept")
            z.extract("project.bundle", t / "proof")
        git("clone", "-q", "--no-checkout", str(t / "proof/project.bundle"), str(t / "proof/clone"), cwd=t)
        if git("rev-parse", "HEAD^{tree}", cwd=t / "proof/clone") != git("rev-parse", "HEAD^{tree}", cwd=root): sys.exit("the restored copy differs; the old backup was kept")
        part = dest / (name + ".part"); shutil.copyfile(t / name, part); os.replace(part, dest / name)
    print(f"backup OK: {dest / name}, {(dest / name).stat().st_size / 1e6:.1f} MB, commit {git('log', '-1', '--format=%h %s', cwd=root)}, {count} extra files")


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # a Windows console cannot print every character
    main()
