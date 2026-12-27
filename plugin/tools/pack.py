#!/usr/bin/env python3
"""Check a plugin (or any folder) for things strangers must not get, then pack it as one installable file. Standard library only.

  pack.py PLUGIN_DIR [--to OUT_DIR] [--forbid "Jane Doe" "Secret Project" ...  or  --forbid jane,doe] [--name game-studio]
  OUT_DIR is a folder "dist" beside PLUGIN_DIR unless you say otherwise.

Refuses to pack when it finds: e-mail addresses, home folders with a user name, things shaped like keys and tokens, and every --forbid word
(give it the user's name, the game's title, its characters and its twists). Words are found
also inside names such as portrait_jane.png; it may therefore complain too often. It reads text files and file names, not pictures and not meaning: a plot can be
recognised without a single name, so let a stranger read the text as well.
It also points at sentences that tell the reader what cannot be done (only a hint, it packs all the same): advice outlives the model it was written with, so
say what a good result looks like instead, and put the missing ability with a test into dated.md.
Writes NAME.plugin, a zip whose root is the plugin. "claude --plugin-dir NAME.plugin.zip" wants the .zip ending, so a copy is written too.
"""
import argparse, json, re, sys, zipfile
from pathlib import Path

RULES = {"e-mail address": r"[\w.+-]+@(?!example\.|users\.noreply)[\w-]+\.[a-z]{2,}", "home folder": r"(?i)(?:[a-z]:[\\/]+users[\\/]+(?!you\b|name\b|public\b|<)|/(?:home|Users)/(?!you\b|name\b|<))[\w.-]+",
         "key or token": r"\bsk-[A-Za-z0-9_-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w{20,}|\bAKIA[A-Z0-9]{12,}|\bAIza[\w-]{30,}|\bxox[abprs]-[\w-]{10,}|\bhf_\w{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|\beyJ[\w-]{20,}\.[\w-]{20,}|(?i:(?:api[_-]?key|secret|token|password)[\"']?\s*[:=]\s*[\"'][^\"'\s]{16,})"}
STALE = r"(?i)\b(?:agents?|models?|an ai|ai) (?:still )?(?:cannot|can't|can not|are unable|is unable)\b|\btoo (?:hard|much|big|difficult) for\b|\bout of reach\b|\bnot (?:yet )?possible\b|\bweakest of all\b|\bis the hardest\b|\bdo not even try\b"
SKIP = {".git", "__pycache__", ".studio", "node_modules", ".DS_Store"}


def main():
    sys.stdout.reconfigure(errors="replace")  # a Windows console cannot print every character
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder"); ap.add_argument("--to"); ap.add_argument("--forbid", nargs="*", default=[]); ap.add_argument("--name"); a = ap.parse_args()
    root = Path(a.folder).resolve(); found = 0; files = [p for p in sorted(root.rglob("*")) if p.is_file() and not SKIP & set(p.relative_to(root).parts)]
    words = [w.strip() for x in a.forbid for w in x.split(",") if w.strip()]
    rules = dict(RULES, **{f"forbidden word '{w}'": r"(?i)(?<![^\W_])" + r"[\s_-]*".join(map(re.escape, w.split())) + r"(?![^\W_])" if len(w) < 5 else r"(?i)" + r"[\s_-]*".join(map(re.escape, w.split())) for w in words})
    for p in files:
        rel = p.relative_to(root).as_posix(); raw = p.read_bytes(); wide = raw[:2] in (b"\xff\xfe", b"\xfe\xff")
        text = rel + "\n" + ("" if b"\0" in raw[:8000] and not wide else raw.decode("utf-16" if wide else "utf8", "ignore"))  # pictures and sounds: only their names
        for what, rx in rules.items():
            for m in re.finditer(rx, text): line = text.count("\n", 0, m.start()); found += 1; print(f"{rel}:{line or 'name'}: {what}: {m.group(0)[:6]}...")
        if p.suffix == ".md" and p.name not in ("dated.md", "record.md"):
            for m in re.finditer(STALE, text): line = text.count("\n", 0, m.start()); print(f"hint: {rel}:{line}: sounds like a limit of its maker: ...{' '.join(text[max(0, m.start() - 40):m.end() + 60].split())}...")
    if found: sys.exit(f"{found} finds. Nothing was packed.")
    meta = root / ".claude-plugin" / "plugin.json"; name = a.name or (json.loads(meta.read_text("utf8"))["name"] if meta.exists() else root.name)
    out = Path(a.to) if a.to else root.parent / "dist"; out.mkdir(parents=True, exist_ok=True)
    for end in (".plugin", ".zip"):
        with zipfile.ZipFile(out / (name + end), "w", zipfile.ZIP_DEFLATED) as z:
            for p in files: z.write(p, p.relative_to(root).as_posix())
    print(f"clean. {len(files)} files packed: {out / (name + '.plugin')} and .zip, {(out / (name + '.zip')).stat().st_size / 1000:.0f} kB")


if __name__ == "__main__":
    main()
