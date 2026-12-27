/* A panel with sliders for the numbers of your game, so that a person can find the right feel by hand. No library, for any page.
   <script src="tune.js"></script>  (or paste it in)
     const V = tune({ gravity: [1800, 200, 4000], hitstop: [0.06, 0, 0.3], lives: 3, night: false, title: "Hello" }, { key: "F2" });
     ... use V.gravity every time you need it, never a copy ...
   [value, smallest, largest]; a plain number gets 0 to 3 times itself. F2 shows and hides the panel. Values stay in this browser until "reset";
   "copy" puts them on the clipboard as JSON: paste that back as the new defaults and remove the panel before you ship (or keep it behind ?tune).
   An agent can set them too: tune.set("gravity", 2200). */
function tune(spec, opt = {}) {
  const name = "tune:" + (opt.name || location.pathname), V = {}, base = {}, rows = {}; let saved = {}; try { saved = JSON.parse(localStorage.getItem(name) || "{}"); } catch {}
  const el = (t, css, p) => { const e = document.createElement(t); e.style.cssText = css; p && p.append(e); return e; }, keep = () => { try { localStorage.setItem(name, JSON.stringify(V)); } catch {} };
  const box = el("div", "position:fixed;right:10px;top:10px;z-index:99999;max-height:92vh;overflow:auto;background:#14161cee;color:#eee;font:13px/1.5 system-ui;padding:10px 12px;border-radius:8px;display:none;user-select:none"), head = el("div", "display:flex;gap:8px;margin-bottom:6px;align-items:center", box); el("b", "flex:1", head).textContent = opt.title || "Tuning";
  const show = k => { const r = rows[k]; if (!r) return; if (r.type === "checkbox") r.checked = V[k]; else r.value = V[k]; if (r.out) r.out.textContent = typeof V[k] === "number" ? +V[k].toPrecision(4) : ""; };
  tune.set = (k, v) => { if (!(k in V)) throw Error("no value called " + k); V[k] = v; show(k); keep(); opt.change && opt.change(k, v); return v; }; tune.values = V;
  for (const k in spec) {
    const s = spec[k], a = Array.isArray(s), d = a ? s[0] : s; base[k] = d; V[k] = typeof saved[k] === typeof d ? saved[k] : d; const row = el("label", "display:grid;grid-template-columns:110px 150px 52px;gap:8px;align-items:center", box); el("span", "", row).textContent = k;
    const i = rows[k] = el("input", "width:100%;accent-color:#6ad4c9", row);
    if (typeof d === "boolean") i.type = "checkbox"; else if (typeof d === "number") { const lo = a ? s[1] : Math.min(0, d * 3), hi = a ? s[2] : Math.max(1, d * 3); i.type = "range"; i.min = lo; i.max = hi; i.step = (a && s[3]) || (hi - lo) / 400; i.out = el("span", "text-align:right;font-variant-numeric:tabular-nums", row); } else i.type = "text";
    i.addEventListener("input", () => tune.set(k, i.type === "checkbox" ? i.checked : typeof d === "number" ? +i.value : i.value)); i.addEventListener("keydown", e => e.stopPropagation()); show(k);
  }
  const b = (t, f) => { const x = el("button", "font:12px system-ui;padding:2px 8px;cursor:pointer", head); x.textContent = t; x.onclick = f; return x; };
  const c = b("copy", async () => { const t = JSON.stringify(V, null, 1); try { await navigator.clipboard.writeText(t); c.textContent = "copied"; } catch { prompt("Copy this:", t); } setTimeout(() => c.textContent = "copy", 1200); }); b("reset", () => { for (const k in base) tune.set(k, base[k]); });
  for (const e of ["pointerdown", "mousedown", "click", "wheel", "touchstart"]) box.addEventListener(e, x => x.stopPropagation());
  addEventListener("keydown", e => { if (e.key === (opt.key || "F2")) { e.preventDefault(); box.style.display = box.style.display === "none" ? "" : "none"; } }); const put = () => document.body.append(box); document.body ? put() : addEventListener("DOMContentLoaded", put); if (opt.open || new URLSearchParams(location.search).has("tune")) box.style.display = "";
  return V;
}
