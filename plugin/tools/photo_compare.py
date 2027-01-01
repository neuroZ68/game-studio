#!/usr/bin/env python3
"""Build an offline, interactive comparison of real references and exported models.

  python photo_compare.py --init research
  python photo_compare.py research/comparison.json
  python photo_compare.py research/comparison.json --check --final
  python photo_compare.py research/comparison.json --partial
  python photo_compare.py research/comparison.json --final -o review.html

Edit the starter JSON before use. Paths are relative to its directory. Place
permitted PNG, JPEG and WebP images there or below it. Renders must use the
same camera and aspect as the source. Crops are [name, centre_x, centre_y,
width_fraction] in normalized coordinates from the upper left. A camera can
be a replayable project ID or a description with fit information. Include a
source URL or an archive identifier, credit, reuse basis and what remains
unknown. For other evidence set kind to drawing, survey, plan or another
honest description. If no previous export exists, document revision_note.
The output embeds every input image. Share only where authorized.
"""
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import base64
import csv
import hashlib
import json
import math
import os
import re
import sys
import tempfile

FIELDS = ("feature", "claim", "status", "source_id", "location", "basis", "decision", "recheck")
STATES = {"observed", "measured", "inferred", "unknown", "disputed"}
MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def init(folder):
    folder.mkdir(parents=True, exist_ok=True)
    manifest, ledger = folder/"comparison.json", folder/"features.csv"
    for p in (manifest, ledger):
        if p.exists():
            raise ValueError(f"{p} already exists. Choose a new directory.")
    views = []
    for key in ("front", "quarter"):
        views.append(dict(id=key, name=key.title(), angle=key, whole=True,
                          kind="photo", photo=key+".jpg", render=key+".png", previous="",
                          source="", credit="", rights="", camera="", inspect="",
                          differences="", crops=[]))
    data = dict(subject="", configuration="", current="Current", previous="Previous",
                limitations="", revision_note="", views=views)
    with manifest.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with ledger.open("x", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(FIELDS)
    print(f"Created {manifest} and {ledger}. Fill both, then run with the JSON path.")


def require(condition, error):
    if not condition:
        raise ValueError(error)


def string(obj, key, where, required=True):
    value = obj.get(key, "")
    require(isinstance(value, str) and (not required or value.strip()), f"{where}: enter {key}")
    return value.strip()


def validate_ledger(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        require(rows.fieldnames and set(FIELDS) <= set(rows.fieldnames),
                f"{path}: expected columns {', '.join(FIELDS)}")
        count = 0
        for row in rows:
            where = f"{path.name} line {rows.line_num}"
            require(None not in row, f"{where}: more values than headings")
            status = string(row, "status", where).lower()
            require(status in STATES, f"{where}: unrecognized evidence status {status!r}")
            for key in ("feature", "claim", "basis"):
                string(row, key, where)
            if status in {"observed", "measured"}:
                string(row, "source_id", where)
                string(row, "location", where)
            count += 1
        require(count, "Fill features.csv with feature evidence before delivery.")
        return count


def collect(manifest, final, embed, partial=False):
    from PIL import Image
    root = manifest.resolve().parent
    data = json.loads(manifest.read_text(encoding="utf-8-sig"))
    require(isinstance(data, dict), "Expected a JSON object")
    info = {key: string(data, key, "project", key in ("subject", "configuration"))
            for key in ("subject", "configuration", "current", "previous", "limitations", "revision_note")}
    info["current"] = info["current"] or "Current"
    info["previous"] = info["previous"] or "Previous"
    require(info["current"] != info["previous"], "Use different labels for the two revisions.")
    views = data.get("views")
    require(isinstance(views, list) and views, "Provide at least one view.")
    info["views"], assets, sizes, paths = [], {}, {}, {}
    sources, photos, angles, seen, renders = set(), set(), set(), set(), set()
    photo_angles, revisions = set(), set()

    def image(rel):
        p = (root/rel).resolve()
        require(p.is_relative_to(root) and p.is_file(), f"Expected an image under {root}: {rel}")
        if p in paths:
            return paths[p]
        with Image.open(p) as im:
            fmt, wh = im.format, im.size
            require(fmt in MIME and not getattr(im, "is_animated", False), f"{rel}: use a still PNG, WebP or JPEG")
            require(im.getexif().get(274, 1) == 1, f"{rel}: normalize EXIF orientation before camera matching")
            im.load()
        buf = p.read_bytes()
        digest = hashlib.sha256(buf).hexdigest()
        sizes[digest] = wh
        paths[p] = digest
        if embed and digest not in assets:
            assets[digest] = "data:" + MIME[fmt] + ";base64," + base64.b64encode(buf).decode("ascii")
        return digest

    for i, item in enumerate(views, 1):
        where = f"view {i}"
        require(isinstance(item, dict), f"{where}: expected a JSON object")
        row = {k: string(item, k, where) for k in
               ("id", "name", "angle", "kind", "source", "credit", "rights", "camera", "inspect", "differences")}
        key = row["id"]
        require(re.fullmatch(r"[a-zA-Z0-9_-]+", key) and key not in seen,
                f"{where}: supply a unique ID using letters, digits, underscore or hyphen")
        seen.add(key)
        url = urlsplit(row["source"])
        if url.scheme.lower() in ("http", "https"):
            require(url.hostname and not url.username and not url.password, f"{key}: invalid source URL")
            row["link"] = row["source"]
        elif "://" in row["source"] or url.scheme.lower() in ("data", "javascript", "file", "vbscript"):
            raise ValueError(f"{key}: use a public http(s) URL or a plain archive identifier")
        require(isinstance(item.get("whole"), bool), f"{key}: mark whole true or false")
        row["whole"] = item["whole"]
        for layer in ("photo", "render", "previous"):
            rel = string(item, layer, key, layer != "previous")
            if rel:
                row[layer] = image(rel)
        a = row["photo"]
        w, h = sizes[a]
        row["size"] = [w, h]
        sources.add(a)
        angles.add(row["angle"].casefold())
        if row["kind"].casefold() in ("photo", "photograph"):
            photos.add(a)
            photo_angles.add(row["angle"].casefold())
        for layer in ("render", "previous"):
            if layer not in row:
                continue
            b = row[layer]
            require(a != b, f"{key}: {layer} duplicates the reference")
            if layer == "previous":
                revisions.add(b)
                require(b != row["render"], f"{key}: identical revisions. Omit the unchanged previous layer.")
            else:
                renders.add(b)
            rw, rh = sizes[b]
            require(abs(w*rh-h*rw) <= max(w, h, rw, rh),
                    f"{key}: {layer} aspect {rw}x{rh} differs from {w}x{h}. Re-render with the locked camera.")
        crops = item.get("crops", [])
        require(isinstance(crops, list), f"{key}: crops must be a list")
        for crop in crops:
            require(isinstance(crop, list) and len(crop) == 4 and isinstance(crop[0], str) and crop[0].strip()
                    and all(type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 1 for x in crop[1:])
                    and 0 < crop[3] < 1, f"{key}: invalid crop. Use [name, x, y, visible width fraction].")
        row["crops"] = crops
        info["views"].append(row)
    require(not sources.intersection(renders | revisions), "A reference was also used as a render.")
    gaps = []
    if min(len(sources), len(renders), len(angles)) < 2:
        gaps.append("Fewer than two distinct reference angles")
    if not any(v["whole"] for v in info["views"]):
        gaps.append("No whole view")
    if not any(v["crops"] or not v["whole"] for v in info["views"]):
        gaps.append("No close inspection")
    if not any("previous" in v for v in info["views"]) and not info["revision_note"]:
        gaps.append("No revision pair or explanation")
    if final:
        require(not gaps, ". ".join(gaps) + ". Use a clearly marked draft for incomplete coverage.")
        require(min(len(photos), len(photo_angles)) >= 2, "For limited photographic evidence use --partial and explain limitations.")
    if partial:
        require(info["limitations"], "Describe the evidence gap in limitations before using --partial.")
    if final or partial:
        print(validate_ledger(root/"features.csv"), "feature records")
    if gaps:
        print("Coverage gaps:", " • ".join(gaps))
    info["gaps"] = gaps
    info["status"] = "Photo comparison" if final else "Partial evidence" if partial else "Working draft"
    print(len(views), "views,", len(photos), "distinct photo files,", len(sizes), "images checked")
    return info, assets


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manifest", nargs="?", type=Path)
    ap.add_argument("--init", type=Path, metavar="DIR", help="create a starter manifest and evidence register")
    ap.add_argument("--check", action="store_true", help="validate without writing")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--partial", action="store_true", help="deliver explicitly limited evidence with a written explanation")
    group.add_argument("--final", action="store_true", help="require handoff coverage and a populated evidence register")
    ap.add_argument("-o", "--output", type=Path, help="default is compare.html beside the manifest")
    args = ap.parse_args()
    if args.init is not None:
        require(not (args.manifest or args.output or args.check or args.final or args.partial), "--init takes only a directory.")
        return init(args.init)
    if not args.manifest:
        ap.error("give a comparison.json path or --init DIR")
    info, assets = collect(args.manifest, args.final, not args.check, args.partial)
    if args.check:
        return
    out = args.output or args.manifest.parent/"compare.html"
    require(out.suffix.lower() == ".html", "Use an .html output path.")
    if out.exists():
        with out.open("rb") as f:
            require(f.read(128).startswith(b"<!doctype html>\n<!-- Game Studio photo comparison -->"),
                    f"{out} already exists and belongs to another tool. Choose a new filename with -o.")
    encoded = json.dumps([info, assets], ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=out.parent, delete=False, encoding="utf-8") as f:
        tmp = Path(f.name)
        try:
            f.write(PAGE.replace("__PAYLOAD__", encoded))
            f.close()
            os.replace(tmp, out)
        finally:
            tmp.unlink(missing_ok=True)
    print("Open", out, "and check the alignment in the browser.")

PAGE = r'''<!doctype html>
<!-- Game Studio photo comparison -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Reference comparison</title>
<style>
*{box-sizing:border-box}
:root{color-scheme:dark;--ink:#ecf1f5;--muted:#aebfcd;--line:#344554;--gold:#ffca7a;--fill:#1c2a36}
body{margin:0;background:#101922;color:var(--ink);font:15px/1.48 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:1760px;margin:auto;padding:clamp(12px,2vw,34px)}
header,.bar,.buttons,.scrub,.jump{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
header,.bar,.jump{justify-content:space-between}
header{padding-bottom:15px;border-bottom:1px solid var(--line);margin-bottom:16px}
h1,h2,p{margin:0;overflow-wrap:anywhere}
h1{font-size:clamp(21px,2vw,34px);letter-spacing:-.035em;line-height:1.2}
h2{font-size:clamp(22px,1.8vw,31px);line-height:1.15;letter-spacing:-.03em;margin:8px 0 12px}
small,.tag,.num{font:600 12px/1.45 ui-monospace,monospace;letter-spacing:.07em;text-transform:uppercase;color:var(--gold)}
.tag{border:1px solid #67563e;border-radius:4px;padding:6px 9px;letter-spacing:.12em}
p,.note{color:var(--muted)}#config{margin-top:6px}
button,a{font:inherit;color:var(--ink);cursor:pointer}
button{border:1px solid var(--line);background:var(--fill);padding:7px 11px;border-radius:6px;font-size:14px;font-weight:500;min-height:36px}
button[aria-pressed=true]{background:var(--gold);color:#151d25;border-color:var(--gold)}
button:hover{border-color:var(--gold)}button:disabled{opacity:.5;cursor:default}
a{color:var(--gold);text-underline-offset:3px;overflow-wrap:anywhere}
button:focus-visible,a:focus-visible,input:focus-visible,#plate:focus-visible{outline:3px solid #79daec;outline-offset:2px}
#work{display:grid;gap:clamp(15px,2vw,30px);grid-template-columns:minmax(0,1fr) minmax(268px,25%)}
.bar{margin-bottom:10px}#magnify{display:flex;gap:6px;align-items:center}
#zoom{min-width:48px;text-align:center;font:13px ui-monospace,monospace}
#stage{background:#0a1016;border-radius:7px;overflow:hidden}
#plate{position:relative;margin:auto;overflow:hidden;touch-action:none;cursor:ew-resize;user-select:none;--pct:50%;--alpha:.5}
#plate:focus-visible{outline-offset:-3px}
#plate img,#cover{display:block;position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
#plate img{transform-origin:top left}
#cover{clip-path:inset(0 0 0 var(--pct))}
#plate.mix #cover{clip-path:none;opacity:var(--alpha)}
#seam{pointer-events:none;position:absolute;top:0;bottom:0;left:var(--pct);width:3px;background:var(--gold);transform:translateX(-50%)}
#seam:after{content:"↔";position:absolute;bottom:8%;left:50%;transform:translateX(-50%);color:#142332;background:var(--gold);padding:4px 12px;font-size:22px;border-radius:80px}
.mix #seam,.pure #seam{display:none}
.scrub{flex-wrap:nowrap;margin:9px 0}.scrub button{background:none;border:0;padding:3px 2px;font:600 13px ui-monospace,monospace;max-width:28%;overflow-wrap:anywhere}
#ratio{accent-color:var(--gold);width:100%;min-width:30px;cursor:ew-resize}
#crops{margin-top:12px}.section{border-top:1px solid var(--line);margin-top:16px;padding-top:14px}
.section p,details p{margin:5px 0 8px}aside{min-width:0;font-size:14px}
.jump button{font-size:19px;padding:2px 10px}#inspect{color:var(--ink);font-size:16px}
details{margin-top:10px}summary{cursor:pointer;color:var(--muted);font-size:14px}
#views{display:flex;gap:10px;overflow-x:auto;margin-top:15px;padding:3px 3px 12px}
.view{position:relative;padding:4px 4px 7px;text-align:left;flex:0 0 clamp(135px,13vw,185px);overflow:hidden}
.view img{display:block;width:100%;height:82px;object-fit:contain;background:#0c141b;border-radius:3px;margin-bottom:6px}
.view span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;padding-inline:4px}
.view .num{position:absolute;left:8px;top:8px;background:#0a141fde;border-radius:3px;padding:2px 5px}
#notes,#error{background:#302a21;border-left:3px solid var(--gold);padding:9px 12px;margin:0 0 15px;color:#ffdfa7}
[hidden]{display:none!important}
@media(max-width:840px){#work{grid-template-columns:minmax(0,1fr)}.bar{gap:6px}button{padding:7px 9px}aside{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px}aside .section{margin:0}.jump{grid-column:1/-1}}
@media(max-width:540px){aside{display:block}.section,aside .section{margin-top:14px}.buttons{gap:5px}#views{margin-top:8px}.view img{height:61px}#seam:after{font-size:17px}h2{margin-bottom:7px}}
</style>
</head>
<body>
<main>
<header><div><h1 id="title"></h1><p id="config"></p></div><div class="tag" id="status"></div></header>
<div id="notes" hidden></div><div id="error" role="alert" hidden>One of these layers could not be decoded. Check the original images.</div>
<div id="work">
<section aria-label="Aligned reference and exported model">
 <div class="bar">
  <div id="revisions" class="buttons"><button id="current"></button><button id="previous"></button></div>
  <div class="buttons"><button id="split">Split</button><button id="overlay">Overlay</button></div>
  <div id="magnify"><button id="less" aria-label="Zoom out">−</button><output id="zoom">100%</output><button id="more" aria-label="Zoom in">+</button><button id="reset">Reset</button></div>
 </div>
 <div id="stage">
  <div id="plate" tabindex="0" role="group" aria-label="Comparison frame" aria-describedby="help">
   <img id="photo" alt=""><div id="cover"><img id="render" alt=""></div><div id="seam"></div>
  </div>
 </div>
 <div class="scrub"><button id="left"></button><input id="ratio" type="range" min="0" max="100" value="50" aria-label="Reference share"><button id="right"></button></div>
 <div class="buttons" id="crops" aria-label="Inspection details"></div>
 <nav id="views" aria-label="Cameras"></nav>
 <details><summary>How to compare</summary><p id="help">Drag the line or use the slider. When zoomed, drag the image to pan both layers. Select the labels beside the slider for a single layer. Use [ and ] for cameras, V for revision, O for overlay, + and − to zoom, R to reset. Focus the frame and use the arrow keys to move the divider or Shift and arrows to pan.</p></details>
</section>
<aside>
 <div class="jump"><div class="num" id="number"></div><div class="buttons"><button id="back" aria-label="Previous camera">←</button><button id="next" aria-label="Next camera">→</button></div></div>
 <div><h2 id="name"></h2><p id="inspect"></p></div>
 <div class="section"><small>What differs</small><p id="differences"></p></div>
 <div class="section"><small id="kind"></small><p id="credit"></p><div id="source"></div><p id="rights"></p></div>
 <div class="section"><small>Camera and framing</small><p id="camera"></p><p id="dimensions"></p></div>
 <p role="status" id="active"></p>
</aside>
</div>
</main>
<script>
'use strict';
const [doc,assets]=__PAYLOAD__;
const $=id=>document.getElementById(id), views=doc.views, frame=$('plate'), slider=$('ratio');
const text=(id,s)=>$(id).textContent=s;
const press=(el,yes)=>el.setAttribute('aria-pressed',String(yes));
const cap=(n,a,b)=>Math.max(a,Math.min(b,n)), pad=n=>String(n).padStart(2,'0');
let index=0,prior=false,z=1,cx=.5,cy=.5,mix=false,drag=null,focus=0;
const view=()=>views[index];
const photoLabel=()=>/^(photo|photograph)$/i.test(view().kind)?'Photo':'Reference';
function button(parent,label,fn){
 const element=document.createElement('button');element.type='button';element.textContent=label;
 element.onclick=fn;$(parent).append(element);return element;
}
function blend(n=+slider.value){
 slider.value=String(cap(Math.round(n),0,100));n=+slider.value;
 frame.style.setProperty('--pct',n+'%');frame.style.setProperty('--alpha',(100-n)/100);
 frame.classList.toggle('mix',mix);frame.classList.toggle('pure',n===0||n===100);
 press($('split'),!mix);press($('overlay'),mix);
 text('left',photoLabel()+' '+n+'%');text('right','Render '+(100-n)+'%');
}
function revision(last){
 const v=view();prior=!!(last&&v.previous);
 const label=prior?doc.previous:doc.current;
 $('previous').hidden=!v.previous;
 press($('current'),!prior);press($('previous'),prior);
 $('render').alt=label+' render · '+v.name;
 $('render').src=assets[prior?v.previous:v.render];
 text('active',label+' · '+v.angle);
}
function position(scale,x,y,preset=-1){
 z=cap(scale,1,24);const margin=.5/z;
 cx=cap(x,margin,1-margin);cy=cap(y,margin,1-margin);focus=preset;
 const transform='translate('+(50-cx*z*100)+'%, '+(50-cy*z*100)+'%) scale('+z+')';
 for(const id of ['photo','render']) $(id).style.transform=transform;
 frame.style.cursor=z>1?'grab':'ew-resize';
 text('zoom',Math.round(100*z)+'%');$('less').disabled=z<=1;$('more').disabled=z>=24;
 Array.from($('crops').children).forEach((b,i)=>press(b,i===focus));
}
function crop(i){
 if(i===0)return position(1,.5,.5,0);
 const [,x,y,width]=view().crops[i-1];position(1/width,x,y,i);
}
function resize(){
 const [w,h]=view().size;
 frame.style.aspectRatio=w+' / '+h;
 frame.style.width='min(100%, '+(Math.max(265,window.innerHeight*.68)*w/h)+'px)';
}
function openView(i){
 index=i;const v=view();
 $('error').hidden=true;
 text('number',pad(i+1)+' / '+pad(views.length));
 for(const id of ['name','inspect','differences','credit','rights','camera'])text(id,v[id]);
 text('kind',v.kind+' · '+(v.whole?'Whole view':'Detail'));
 text('dimensions',v.size.join(' × ')+' px reference');
 const link=document.createElement(v.link?'a':'span');
 if(v.link){link.href=v.link;link.target='_blank';link.rel='noopener noreferrer';}
 link.textContent=v.source;$('source').replaceChildren(link);
 $('photo').alt=v.kind+' · '+v.name;$('photo').src=assets[v.photo];
 $('crops').replaceChildren();button('crops','Full frame',()=>crop(0));
 v.crops.forEach(([label],j)=>button('crops',label,()=>crop(j+1)));
 Array.from($('views').children).forEach((b,j)=>press(b,i===j));
 const rail=$('views'),target=rail.children[i];
 rail.scrollLeft=target.offsetLeft-rail.offsetLeft-(rail.clientWidth-target.offsetWidth)/2;
 resize();revision(prior);crop(0);blend();
}
function route(){openView(Math.max(0,views.findIndex(v=>v.id===location.hash.slice(1))))}
function choose(i){
 const n=(i+views.length)%views.length;
 if(n===index)crop(0);else location.hash=views[n].id;
}
function reset(){mix=false;blend(50);crop(0)}
function move(e){
 if(!drag||e.pointerId!==drag.id)return;
 const {x,y,b,pan,u,v}=drag;
 if(pan)position(z,u-(e.clientX-x)/(b.width*z),v-(e.clientY-y)/(b.height*z));
 else blend((e.clientX-b.left)*100/b.width);
}
frame.onpointerdown=e=>{
 if(e.button!==0||!e.isPrimary)return;
 const b=frame.getBoundingClientRect(),x=e.clientX,y=e.clientY;
 const near=Math.abs(x-b.left-b.width*+slider.value/100)<23;
 drag={id:e.pointerId,b,x,y,u:cx,v:cy,pan:z>1&&(mix||!near)};
 frame.setPointerCapture(e.pointerId);move(e);
};
frame.onpointermove=move;
for(const evt of ['pointerup','pointercancel','lostpointercapture'])frame.addEventListener(evt,e=>{if(drag&&drag.id===e.pointerId)drag=null});
$('current').onclick=()=>revision(false);$('previous').onclick=()=>revision(true);
$('left').onclick=()=>blend(100);$('right').onclick=()=>blend(0);slider.oninput=()=>blend();
$('overlay').onclick=()=>{mix=true;blend()};$('split').onclick=()=>{mix=false;blend()};
$('less').onclick=()=>position(z/1.4,cx,cy);$('more').onclick=()=>position(z*1.4,cx,cy);
$('back').onclick=()=>choose(index-1);$('next').onclick=()=>choose(index+1);
$('reset').onclick=reset;
for(const id of ['photo','render']) $(id).onerror=()=>{$('error').hidden=false};
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey)return;
 const k=e.key.toLowerCase();
 if(k==='v')revision(!prior);
 else if(k==='o'){mix=!mix;blend()}
 else if(k==='r')reset();
 else if(k==='['||k===']')choose(index+(k==='['?-1:1));
 else if(k==='+'||k==='='||k==='-')position(z*(k==='-'?1/1.4:1.4),cx,cy);
 else if(k>='1'&&k<='9'&&+k<=views.length)choose(+k-1);
 else if(e.target===frame&&k.startsWith('arrow')){
  const x=Number(k==='arrowright')-Number(k==='arrowleft'),y=Number(k==='arrowdown')-Number(k==='arrowup');
  if(e.shiftKey)position(z,cx+x*.07/z,cy+y*.07/z);
  else blend(+slider.value+(x-y)*2);
 }else return;
 e.preventDefault()
});
document.title=doc.subject+' · '+doc.status;
text('title',doc.subject);text('config',doc.configuration);text('status',doc.status);
text('current',doc.current);text('previous',doc.previous);
const notes=[doc.limitations,doc.revision_note,...doc.gaps].filter(Boolean);
if(notes.length){text('notes',notes.join(' · '));$('notes').hidden=false}
views.forEach((v,i)=>{
 const b=button('views','',()=>choose(i));b.className='view';b.title=v.name;
 const t=document.createElement('img');t.alt='';t.loading='lazy';t.src=assets[v.photo];
 const n=document.createElement('span');n.className='num';n.textContent=pad(i+1);
 const s=document.createElement('span');s.textContent=v.name;b.append(t,n,s);
});
window.addEventListener('resize',resize);window.addEventListener('hashchange',route);route();
</script>
</body></html>'''

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ImportError, csv.Error) as exc:
        sys.exit(f"photo_compare: {exc}")
