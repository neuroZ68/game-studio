#!/usr/bin/env python3
"""One web page that carries its models with it and opens by a double-click, also on a phone. For showing models to the user.

  pack_viewer.py OUT.html [--max 1024] "Name|a note|file.glb" "Name|a note|file.glb" ...
  --max N   pictures larger than N pixels are made smaller, and photos become JPEG (needs Pillow). The glb files themselves stay as they are.
"""
import base64, io, json, struct, sys
from pathlib import Path

def shrink(raw, most):
    from PIL import Image
    n = struct.unpack_from("<I", raw, 12)[0]; js = json.loads(raw[20:20 + n]); b0 = 20 + n + 8; bin_ = raw[b0:]; views = js.get("bufferViews", []); new = {}
    clear = {js["textures"][t["index"]]["source"] for m in js.get("materials", []) if m.get("alphaMode", "OPAQUE") != "OPAQUE" for t in [m.get("pbrMetallicRoughness", {}).get("baseColorTexture")] if t}
    for i, im in enumerate(js.get("images", [])):
        if "bufferView" not in im: continue
        v = views[im["bufferView"]]; d = bin_[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]; p = Image.open(io.BytesIO(d)); k = most / max(p.size); out = io.BytesIO()
        if k < 1: p = p.resize((max(1, round(p.width * k)), max(1, round(p.height * k))), Image.LANCZOS)
        if i in clear and p.mode in ("RGBA", "LA", "P"): p.save(out, "PNG", optimize=True); mt = "image/png"
        else: p.convert("RGB").save(out, "JPEG", quality=86); mt = "image/jpeg"
        if len(out.getvalue()) < len(d): new[im["bufferView"]] = out.getvalue(); im["mimeType"] = mt
    out = bytearray()
    for i, v in enumerate(views): d = new.get(i) or bin_[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]; out += b"\0" * (-len(out) % 4); v["byteOffset"], v["byteLength"] = len(out), len(d); out += d
    out += b"\0" * (-len(out) % 4); js["buffers"] = [{"byteLength": len(out)}]; j = json.dumps(js, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4)
    return struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(j) + 8 + len(out)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(out), b"BIN\0") + bytes(out)

if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] in ("-h", "--help"): sys.exit(__doc__)
    H = Path(__file__).resolve().parent; most = 0
    if "--max" in a: i = a.index("--max"); most = int(a[i + 1]); del a[i:i + 2]
    out, L = a[0], []
    for x in a[1:]:
        n, note, f = x.split("|", 2); raw = Path(f).read_bytes(); z = shrink(raw, most) if most else raw; print(f"  {n}: {len(raw)/2**20:.1f} -> {len(z)/2**20:.1f} MB"); L.append({"name": n, "note": note, "data": base64.b64encode(z).decode()})
    t = (H / "viewer.html").read_text(encoding="utf8").replace('<script src="glb.js"></script>', "<script>" + (H / "glb.js").read_text(encoding="utf8") + "</script>").replace("const MODELS = [];", "const MODELS = " + json.dumps(L) + ";")
    Path(out).write_text(t, encoding="utf8"); print(out, f"{len(t)/2**20:.1f} MB")
