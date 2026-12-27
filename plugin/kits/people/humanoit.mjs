#!/usr/bin/env node
/* Drive Humanoit (github.com/azakhary/humanoit), a character editor in the browser, from the command line. Node 22.12+, Chrome or Edge.

  node humanoit.mjs serve                 local editor server with a folder for projects and exports (keep it running)
  node humanoit.mjs open [Evan|Petite]    unseen browser + starting figure (Evan man, Petite woman) + connection (keep it running; ready when it prints UP, ~40 s)
  node humanoit.mjs do STEPS.json         [["tool",{args},"picture.png"], ...] one after the other; "$rev" = current hair revision, "$ver" = outfit version,
                                          "$id:knitCrew" = id of the worn piece of that type
  node humanoit.mjs call TOOL '{json}' [picture.png]   |   tools [word]   |   guide NAME (hair, face, clothing, body, stylization ...)
  node humanoit.mjs controls [REGEX]      every slider with range and value (2,868; ask for a word: beard, iris, skin, proportion)
  node humanoit.mjs license               presses "I agree" in the export dialog: ONLY after the person has read Epic's terms and said yes (to you directly)
  node humanoit.mjs cancel                closes the dialog; while one is open every other call fails

Two figures at once: give the second its own HUMANOIT_BRIDGE=5892 HUMANOIT_MCP=15867 WEB_PLAY_DIR=other_folder (for `open` and every later call); about 1.2 GB of memory each.

Folders: HUMANOIT_DIR (default ~/character-tools) holds humanoit/ (the checkout, after `npm ci --ignore-scripts`), humanoit-data/ (made by
`node scripts/local-setup.mjs --home DIR`, which shows Epic's terms: the person accepts them, not you) and humanoit-projects/ (what you save and export).
Its browser uses Vulkan: with the usual Windows path the shaders took two minutes to build, with this one 16 seconds. */
import {spawn,execFileSync} from 'node:child_process'
import fs from 'node:fs';import http from 'node:http';import os from 'node:os';import path from 'node:path'
import {createRequire} from 'node:module';import {pathToFileURL} from 'node:url'
const D=process.env.HUMANOIT_DIR||path.join(os.homedir(),'character-tools'),R=path.join(D,'humanoit'),PORT=+(process.env.HUMANOIT_BRIDGE||5890),MCP=+(process.env.HUMANOIT_MCP||5867),[cmd,...a]=process.argv.slice(2)
const wait=ms=>new Promise(r=>setTimeout(r,ms)),WP=path.join(import.meta.dirname,'../../tools/web_play.mjs'),env={...process.env,WEB_PLAY_DIR:process.env.WEB_PLAY_DIR||path.join(D,'browser')}
const post=b=>fetch('http://127.0.0.1:'+PORT,{method:'POST',body:JSON.stringify(b)}).then(r=>r.json()).catch(()=>({error:'No connection. Is "open" running and has it printed UP?'}))
const wp=(...x)=>execFileSync(process.execPath,[WP,...x,'--name','humanoit'],{env,encoding:'utf8'})
async function page(){const s=JSON.parse(fs.readFileSync(path.join(env.WEB_PLAY_DIR,'web_play_humanoit/state.json'))),t=(await(await fetch(`http://127.0.0.1:${s.port}/json`)).json()).find(t=>t.type==='page'&&t.url.includes('localhost:5848'))
  const ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);let n=0;const w=new Map();ws.onmessage=e=>{const m=JSON.parse(e.data);w.get(m.id)?.(m.result?.result?.value)}
  return {js:x=>new Promise(r=>{w.set(++n,r);ws.send(JSON.stringify({id:n,method:'Runtime.evaluate',params:{expression:x,awaitPromise:true,returnByValue:true,userGesture:true}}))}),end:()=>ws.close()}}
async function call(t,args={}){const r=await post({tool:t.startsWith('humanoit_')?t:'humanoit_'+t,args});if(r.error)throw Error(r.error);const x=(r.content||[]).filter(c=>c.type==='text').map(c=>c.text).join('\n');if(r.isError)throw Error(x);let j;try{j=JSON.parse(x)}catch{}return {x,j,im:(r.content||[]).filter(c=>c.type==='image')}}
async function step([t,args={},img]){let s=JSON.stringify(args);if(s.includes('$rev'))s=s.replaceAll('$rev',(await call('list_hairstyles')).j.current.revision)
  if(/\$ver|\$id:/.test(s)){const o=(await call('list_outfit')).j;s=s.replaceAll('$ver',o.version).replace(/\$id:(\w+)/g,(_,p)=>o.layers.filter(l=>l.type===p||l.preset===p).pop()?.id)}
  const r=await call(t,JSON.parse(s));if(r.im[0])fs.writeFileSync(img||'humanoit.png',Buffer.from(r.im[0].data,'base64'));return r.im[0]?'picture '+(img||'humanoit.png'):r.x}
if(cmd==='serve'){
  const f=path.join(D,'humanoit.vite.mjs');fs.mkdirSync(path.join(D,'humanoit-projects'),{recursive:true})
  fs.writeFileSync(f,`import base from './humanoit/vite.config.js'\nimport {projects} from './humanoit/services/projects.mjs'\nexport default async env=>{const c=await base(env);c.plugins.unshift(projects);return c}\n`)
  spawn(process.execPath,['node_modules/vite/bin/vite.js','--mode','petite','--config','../humanoit.vite.mjs'],{cwd:R,stdio:'inherit',env:{...process.env,HUMANOIT_HOME:path.join(D,'humanoit-data'),HUMANOIT_PROJECTS:path.join(D,'humanoit-projects')}})
}else if(cmd==='open'){
  if(!(await post({tool:'humanoit_inspect',args:{}})).error){console.log('An "open" is already running and connected: use it, or end it first.');process.exit(1)}
  try{wp('close')}catch{};fs.mkdirSync(env.WEB_PLAY_DIR,{recursive:true});wp('open','http://localhost:5848/editor','--size','1280x800','--flags','--use-angle=vulkan')
  const p=await page();await p.js(`globalThis.WebSocket=class extends WebSocket{constructor(u,...x){super(String(u).replace(':5867/',':${MCP}/'),...x)}}`);for(let i=0;i<60;i++){if(await Promise.race([p.js(`document.querySelectorAll('canvas').length>0&&document.body.innerText.length>600`),wait(4000)]))break;await wait(1000)}await wait(4000)
  await p.js(`globalThis.confirm=()=>true;globalThis.__b=re=>[...document.querySelectorAll('button,[role=button]')].filter(b=>b.offsetParent&&re.test(b.innerText.trim())).pop();Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>{globalThis.__copied=t}}});0`)
  if(a[0]){await p.js(`__b(/^Presets$/).click()`);await wait(1500);if(!await p.js(`(()=>{const b=[...document.querySelectorAll('button,[role=button]')].filter(b=>b.offsetParent&&b.innerText.trim().startsWith(${JSON.stringify(a[0])}))[0];b?.click();return !!b})()`))console.log('no such figure',a[0]);await wait(5000)}
  await p.js(`__b(/^Settings$/).click()`);await wait(1000);await p.js(`__b(/^AI assistant/).click()`);await wait(700)
  await p.js(`(()=>{for(const l of [...document.querySelectorAll('label')].filter(l=>/Allow (editor|viewport|project)/.test(l.innerText))){const i=l.querySelector('input')||l;if(!i.checked)i.click()}__b(/^Enable MCP$/)?.click()})()`);await wait(1800)
  await p.js(`__b(/^(Copy instructions|Renew pairing and copy)$/).click()`);await wait(1200)
  const line=await p.js('globalThis.__copied||""'),prof=line.match(/--profile=([0-9a-f-]{36})/)?.[1],code=[...line.matchAll(/[0-9a-f]{8}-[0-9a-f-]{27}/g)].map(m=>m[0]).find(x=>x!==prof)
  const q=createRequire(path.join(R,'package.json')),{Client}=await import(pathToFileURL(q.resolve('@modelcontextprotocol/sdk/client/index.js'))),{StdioClientTransport}=await import(pathToFileURL(q.resolve('@modelcontextprotocol/sdk/client/stdio.js')))
  const c=new Client({name:'local-assistant',version:'1.0.0'});await c.connect(new StdioClientTransport({command:process.execPath,args:[path.join(R,'mcp/server.mjs'),'http://localhost:5848','--profile='+prof],cwd:R,stderr:'inherit'}))
  const ok=await c.callTool({name:'humanoit_pair',arguments:{code,port:MCP}});await p.js(`__b(/^Cancel$/)?.click()`);p.end()
  let line1=Promise.resolve()
  http.createServer((rq,rs)=>{let b='';rq.on('data',d=>b+=d);rq.on('end',()=>{line1=line1.then(async()=>{let r;try{const {tool,args,guide}=JSON.parse(b||'{}');r=guide?await c.readResource({uri:'humanoit://'+guide}):tool?await c.callTool({name:tool,arguments:args||{}},undefined,{timeout:240000}):await c.listTools()}catch(e){r={error:String(e.message||e)}}rs.end(JSON.stringify(r))})})})
    .on('error',e=>{console.log('Another "open" is still running:',e.code);process.exit(1)}).listen(PORT,'127.0.0.1',()=>console.log(ok.isError?ok.content[0].text:'UP'))
}else if(cmd==='do'){for(const s of JSON.parse(fs.readFileSync(a[0],'utf8')))try{console.log(s[0],(await step(s)).slice(0,+(process.env.LONG||160)))}catch(e){console.log('ERROR',s[0],e.message.slice(0,400))}
}else if(cmd==='call')try{console.log(await step([a[0],JSON.parse(a[1]||'{}'),a[2]]))}catch(e){console.log('ERROR',e.message)}
else if(cmd==='tools'){for(const t of (await post({})).tools||[])if(!a[0]||t.name.includes(a[0]))console.log(t.name.slice(9)+': '+(a[0]?t.description+'\n   '+JSON.stringify(t.inputSchema.properties):t.description.slice(0,140)))}
else if(cmd==='guide')console.log(((await post({guide:a[0]})).contents||[{text:'no such guide'}]).map(c=>c.text).join('\n'))
else if(cmd==='controls'){const re=new RegExp(a[0]||'.','i');for(let o=0,n=1;o<n;){const r=(await call('list_controls',{offset:o})).j;n=r.total;o+=r.controls.length||1e9;for(const c of r.controls)if(re.test(c.id+' '+c.label+' '+c.group))console.log(`${c.id} = ${+c.value.toFixed(3)} (${+c.min.toFixed(1)}..${+c.max.toFixed(1)} ${c.unit}) ${c.group}: ${c.label}`)}}
else if(cmd==='license'||cmd==='cancel'){const p=await page(),yes=cmd==='license';console.log(await p.js(`(()=>{const b=[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&${yes?'/^I agree and download/':'/^Cancel$/'}.test(b.innerText.trim())).pop();b?.click();return b?'${yes?'agreed; export again':'dialog closed'}':'no such dialog on screen'})()`));p.end()}
else console.log(fs.readFileSync(import.meta.filename,'utf8').split('*/')[0].split('/*')[1])
