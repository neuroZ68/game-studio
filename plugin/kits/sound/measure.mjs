#!/usr/bin/env node
/* Measures sound_kit.js in an unseen browser (through tools/web_play.mjs) and prints the table and the tests.
   node measure.mjs [table|tests] [--only boom,shot] [--fix]     --fix writes the numbers "fix" into sound_kit.js, so that every sound is as loud as its "lu" says; do it after changing layers
   Without a console: open measure.html by double-click, it shows the same. */
import { spawnSync } from "node:child_process"; import fs from "node:fs"; import path from "node:path"; import { fileURLToPath, pathToFileURL } from "node:url"; import { createRequire } from "node:module";
const here = path.dirname(fileURLToPath(import.meta.url)), kit = path.join(here, "sound_kit.js"), tool = path.join(here, "../../tools/web_play.mjs"), args = process.argv.slice(2), only = args.includes("--only") ? args[args.indexOf("--only") + 1] : "", part = args[0] === "tests" ? "tests" : args[0] === "table" || only || args.includes("--fix") ? "table" : "";
const web = (...a) => { const r = spawnSync(process.execPath, [tool, ...a, "--name", "soundkit"], { encoding: "utf8", maxBuffer: 1 << 26 }); return (r.stdout + r.stderr).trim(); };
const say = x => JSON.parse(JSON.parse(web("do", `eval JSON.stringify(${x})`)));
const silent = createRequire(import.meta.url)(kit)(); silent.play("boom"); silent.loop("engine").set({ rpm: 1 }).stop(); silent.music().set({ tension: 1 }).stop(); silent.listener([0, 0, 0]); await silent.prepare(["boom"]); console.log("without WebAudio: no error,", silent.on === false ? "ok" : "WRONG");
let bad = 0; const t0 = Date.now(); console.log(web("open", pathToFileURL(path.join(here, "measure.html")).href + `?part=${part}&only=${only}`));
try {
  while (!say("report.done")) { if (Date.now() - t0 > 600000) throw new Error("gave up after 10 minutes"); await new Promise(r => setTimeout(r, 1500)); }
  const r = say("report"); if (r.error) { console.log(r.error); bad = 1; }
  const d = x => (20 * Math.log10(x)).toFixed(1), p = (x, n) => String(x).padStart(n);
  if (r.rows) { console.log("name         peak   LUFS want  50ms phone    up ms  length sil.ms    Hz start  end clip   fix"); for (const m of r.rows) console.log(m.name.padEnd(11), p(d(m.peak), 5), p(m.lufs.toFixed(1), 6), p(m.want, 4), p(m.snap.toFixed(1), 5), p(m.phone.toFixed(1), 5), p(m.endless ? "-" : (m.rise * 1000).toFixed(1), 8), p(m.endless ? "endless" : m.len.toFixed(2), 7), p((m.start * 1000).toFixed(1), 6), p(m.hz.toFixed(0), 5), p(m.j0.toFixed(0), 5), p(m.endless ? "-" : m.j1.toFixed(0), 4), p(m.clip, 4), p(m.fix.toFixed(1), 5)); }
  if (r.tests) for (const t of r.tests) { console.log((t.ok === undefined ? "     " : t.ok ? "ok   " : "FAIL ") + t.name + ": " + t.text); if (t.ok === false) bad = 1; }
  if (args.includes("--fix") && r.rows) { let s = fs.readFileSync(kit, "utf8"); for (const m of r.rows) s = s.replace(new RegExp(`(\\n${m.name}:\\{lu:-?[\\d.]+,fix:)-?[\\d.]+`), (_, a) => a + Math.round(m.fix)); fs.writeFileSync(kit, s); console.log("fix written"); }
} catch (e) { console.log(String(e.stack || e)); bad = 1; } finally { console.log(web("close"), ((Date.now() - t0) / 1000).toFixed(0) + " s"); }
process.exit(bad);
