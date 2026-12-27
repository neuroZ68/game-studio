/* sound_kit.js: sounds, places and a quiet music bed for small browser games. Plain WebAudio, no libraries, no sound files. MIT licence.
   const snd = SoundKit();                                  // wakes by itself, softly, at the first key, click or touch
   snd.play('shot', {pos:[4,1,-9], size:1, gain:1, wall:0});   // without pos: in the middle of the head
   const h = snd.loop('engine', {pos});  h.set({rpm:3200, load:.7, speed:14, pos});  h.stop();
   each frame: snd.listener(eye, forward);                  // metres, [x,y] works too: left/right, and far is quieter, duller, later
   const m = snd.music({mood:'calm', key:'D', tension:0});  m.set({tension:.8});  m.stop();
   snd.volume({all:.8, effects:1, surroundings:1, music:.5, interface:1, voices:1})   snd.room('hall')   snd.pause()  snd.resume()
   fx.onSound = snd.fx (fx_kit.js)   snd.gentle = true (nothing sudden)   snd.duck(2) while speech of your own runs   snd.recipes.mine = {...}   SoundKit({max:12}) on phones
   await snd.prepare(['shot','boom']) on a loading screen (no names: all; then {size:2}) renders 3 takes of each, which cost next to nothing to play.
   Without it the takes follow after the first play. SoundKit({cache:0}): always built live; cacheMB:24: the most memory for takes.
   NOBODY HAS LISTENED TO THIS: levels, lengths and pitches are measured (measure.html), beauty is not. Trusted least: door, birds, talk. */
(function(root){
'use strict';
/* ---------- THE TABLE. One entry per sound, one line per layer; the outermost word is the volume group.
   lu how loud when near (LUFS, loudest 0.4 s): change it freely | fix dB the layers need to get there: after changing layers run measure.mjs --fix
   near metres up to which it stays that loud, then half per doubling (5) | rank who stays when there are too many (1) | duck dB by which it pushes the rest down
   drive rounds the peaks: fatter | loose how much two plays differ (.05: 5 % in pitch) | set makes it endless: what h.set() knows, [lowest, highest, at start]
   A layer: src  noise: white pink brown crackle drops | tone: sine tri saw square | blast: one shock wave of ms milliseconds | ring: struck body, parts [times hz, dB, s until gone]
                 ready-made: engine (rate 1 = 1000 rpm) birds crickets crowd | or an AudioBuffer of yours
   at start (s) | n how many, spread over (s), each a little weaker, or every (s) | tune semitones, one after the other | jit spread of the pitch, vary of the filters
   env [rise, stay, fall by 60 dB] in s | db | hz, low, high, band: pitch and filters in Hz, or [from, to, s] | q sharpness of band
   endless only: slow [share, s] swells and fades by itself | gate beats per second | wide on both ears | by {rpm:{db, rate, tone, gate:[at lowest, at highest]}}; the last three are factors; db over speed rises steeply from standstill */
const TABLE={effects:{
// guns and explosions
pistol:{lu:-20,fix:18,near:8,rank:3,drive:2,layers:[{src:'blast',ms:.45,db:6},{src:'white',high:1200,env:[.0004,.004,.05],db:-8},{src:'pink',high:200,low:[5000,700,.12],env:[.001,.01,.2],db:-5},{src:'pink',low:900,at:.03,env:[.02,.03,.5],db:-24}]},
shot:{lu:-18,fix:15,near:10,rank:3,drive:2.5,layers:[{src:'blast',ms:.8,db:6},{src:'white',high:1500,env:[.0003,.003,.06],db:-9},{src:'pink',high:90,low:[6000,450,.2],env:[.001,.015,.35],db:-4},{src:'pink',low:900,at:.05,env:[.03,.05,.9],db:-24}]},
cannon:{lu:-11,fix:11,near:18,rank:4,drive:3,layers:[{src:'blast',ms:5,db:6},{src:'white',low:[8000,900,.12],env:[.0006,.01,.2],db:-8},{src:'pink',low:[2600,220,.5],env:[.002,.06,1.2],db:-4},{src:'sine',hz:[82,34,.35],env:[.002,.06,.7],db:-9},{src:'pink',low:600,at:.12,env:[.1,.1,2],db:-18}]},
grenade:{lu:-13,fix:17,near:14,rank:4,drive:2.5,layers:[{src:'blast',ms:2,db:6},{src:'white',low:[9000,1500,.08],env:[.0004,.008,.14],db:-7},{src:'pink',low:[3500,350,.3],env:[.001,.03,.6],db:-5},{src:'sine',hz:[110,45,.2],env:[.001,.03,.35],db:-9},{src:'white',band:2600,q:2,jit:.4,at:.15,n:9,over:.8,env:[.001,0,.04],db:-26}]},
boom:{lu:-9,fix:8,near:24,rank:4,drive:3,layers:[{src:'blast',ms:9,db:6},{src:'white',low:[7000,600,.2],env:[.0006,.02,.35],db:-7},{src:'pink',low:[2800,170,1],env:[.003,.12,2.3],db:-2},{src:'sine',hz:[70,27,.6],env:[.003,.1,1.2],db:-7},{src:'pink',low:500,at:.15,env:[.2,.2,3.2],db:-15},{src:'white',band:1700,q:2,jit:.5,at:.5,n:8,over:2,env:[.001,0,.05],db:-26}]},
laser:{lu:-22,fix:11,near:8,rank:3,layers:[{src:'saw',hz:[2100,170,.16],low:5000,env:[.002,.02,.2]},{src:'square',hz:[1050,90,.2],low:2500,env:[.002,.02,.18],db:-5}]},
whoosh:{lu:-28,fix:25,near:3,rank:2,loose:.12,layers:[{src:'pink',band:[380,1700,.14],q:1.5,env:[.08,.03,.22]},{src:'white',band:[1500,3200,.14],q:2,env:[.09,.01,.12],db:-14}]},
// what is hit
knock:{lu:-26,fix:16,layers:[{src:'ring',hz:410,parts:[[1,0,.12],[2.76,-5,.07],[5.4,-12,.04]]},{src:'white',low:3000,env:[.0005,.002,.025],db:-6}]},
crack:{lu:-25,fix:23,layers:[{src:'white',band:3000,q:.8,env:[.0004,.003,.05]},{src:'pink',low:700,env:[.001,.01,.09]},{src:'white',band:4000,q:3,jit:.4,at:.05,n:6,over:.35,env:[.0005,0,.02],db:-14}]},
ping:{lu:-25,fix:7,layers:[{src:'ring',hz:1900,parts:[[1,0,.4],[1.51,-4,.32],[2.32,-6,.22],[3.1,-10,.14]]},{src:'white',high:3000,env:[.0004,.001,.025]}]},
clang:{lu:-17,fix:8,near:10,rank:2,drive:1.5,layers:[{src:'ring',hz:300,parts:[[1,-2,1.2],[1.59,-3,1],[2.14,-4,.8],[2.92,-5,.6],[3.76,-7,.45],[5.1,-10,.3],[7.3,-13,.2]],db:-6},{src:'white',low:5000,env:[.0005,.004,.05]},{src:'blast',ms:1.5}]},
thud:{lu:-26,fix:18,layers:[{src:'pink',low:[900,160,.1],env:[.002,.02,.14],db:4},{src:'sine',hz:[125,58,.08],env:[.002,.01,.12],db:-8}]},
plop:{lu:-30,fix:11,near:3,loose:.15,layers:[{src:'sine',hz:[480,1050,.06],jit:.2,n:2,every:.075,env:[.004,.01,.07]},{src:'white',band:2500,env:[.001,.005,.05],db:-12}]},
splash:{lu:-21,fix:12,near:8,rank:2,layers:[{src:'white',low:[4800,1300,.4],env:[.012,.08,.8]},{src:'pink',low:300,env:[.004,.05,.25],db:4},{src:'sine',hz:[650,1200,.05],jit:.5,at:.1,n:12,over:.8,env:[.004,.005,.06],db:-10}]},
glass:{lu:-21,fix:10,rank:2,layers:[{src:'white',high:3500,env:[.0005,.006,.09],db:2},{src:'pink',low:350,env:[.001,.01,.08],db:4},{src:'ring',hz:3400,jit:.45,at:.02,n:11,over:.55,parts:[[1,0,.22],[1.72,-5,.14]],db:-5}]},
snap:{lu:-24,fix:18,rank:2,layers:[{src:'white',band:1700,q:1.5,jit:.4,n:7,over:.16,env:[.0004,.001,.03],db:4},{src:'ring',hz:300,at:.02,parts:[[1,0,.12],[2.76,-4,.07]],db:-3},{src:'pink',band:1100,env:[.01,.05,.15],db:-8}]},
rubble:{lu:-18,fix:14,near:12,rank:3,layers:[{src:'pink',low:1100,jit:.6,n:18,over:1.7,env:[.001,.006,.11],db:6},{src:'brown',low:180,env:[.1,.6,1.5],db:-6},{src:'white',band:2300,q:.6,env:[.2,.5,1.5],db:-20}]},
// steps
stepStone:{lu:-29,fix:25,near:2,loose:.1,layers:[{src:'white',band:2100,env:[.001,.002,.03]},{src:'pink',low:400,env:[.002,.006,.05],db:4},{src:'white',band:2900,at:.07,env:[.004,.004,.035],db:-9}]},
stepWood:{lu:-28,fix:17,near:2,loose:.1,layers:[{src:'ring',hz:165,parts:[[1,0,.1],[2.4,-4,.06],[4.1,-9,.035]]},{src:'pink',low:1400,env:[.001,.003,.04],db:2},{src:'pink',band:900,at:.08,env:[.003,.003,.05],db:-3}]},
stepGrass:{lu:-30,fix:19,near:2,loose:.15,layers:[{src:'white',band:3600,q:.7,env:[.02,.03,.1],db:-4},{src:'pink',low:320,env:[.004,.01,.07],db:4}]},
stepGravel:{lu:-29,fix:23,near:2,loose:.12,layers:[{src:'white',band:2900,q:2,jit:.5,n:13,over:.17,env:[.0006,.001,.025],db:4},{src:'pink',low:350,env:[.002,.008,.07]}]},
// machines: a lorry or tank is an engine of size 2 to 3; a ship's horn a horn of size 4
engine:{lu:-24,fix:20,drive:1.6,set:{rpm:[600,7000,900],load:[0,1,.2],speed:[0,60,0]},layers:[{src:'engine',low:900,by:{rpm:{rate:[.6,7],tone:[1,2.4],db:[-3,-4]},load:{tone:[.7,2.2],db:[-5,0]}}},
 {src:'pink',band:900,q:.8,db:-16,by:{rpm:{tone:[.7,2],db:[-8,1]},load:{db:[-6,3]}}},{src:'pink',band:700,q:.7,db:-16,by:{speed:{db:[-50,-2],tone:[.7,1.6]}}}]},
tracks:{lu:-25,fix:29,near:7,set:{speed:[0,16,5]},layers:[{src:'white',band:1500,q:3,gate:22,db:6,by:{speed:{gate:[.1,3],db:[-25,-2]}}},{src:'white',band:3300,q:5,gate:22,by:{speed:{gate:[.1,3],db:[-25,-2]}}}]},
tyres:{lu:-29,fix:27,set:{speed:[0,50,14]},layers:[{src:'pink',band:800,q:.8,by:{speed:{db:[-40,-2],tone:[.6,1.5]}}},{src:'white',band:2600,q:.6,db:-18,by:{speed:{db:[-40,0]}}}]},
air:{lu:-29,fix:22,set:{speed:[0,120,40]},layers:[{src:'pink',low:420,wide:true,slow:[.35,.8],by:{speed:{db:[-40,-1],tone:[.6,4]}}},{src:'white',band:1500,q:1.5,db:-14,slow:[.5,.5],by:{speed:{db:[-40,1],tone:[.7,2]}}}]},
rotor:{lu:-21,fix:20,near:15,drive:1.5,set:{rpm:[60,500,320]},layers:[{src:'pink',low:450,gate:10,db:6,by:{rpm:{gate:[.19,1.56],db:[-8,-1]}}},{src:'white',band:1100,q:.8,gate:10,db:-8,by:{rpm:{gate:[.19,1.56],db:[-8,-1]}}}]},
horn:{lu:-18,fix:1,near:12,rank:3,loose:.01,layers:[{src:'saw',hz:415,low:2300,env:[.02,.45,.14]},{src:'saw',hz:523,low:2300,env:[.02,.45,.14]}]},
thunder:{lu:-14,fix:8,near:400,rank:4,loose:.15,drive:2,layers:[{src:'white',low:[5000,600,.3],n:5,over:.35,env:[.001,.02,.25],db:-4},{src:'pink',low:[600,150,2],jit:.4,at:.1,n:6,over:3.2,env:[.12,.2,1.6],db:6},{src:'brown',low:90,at:.2,env:[.3,1.4,3.6]}]},
// things
door:{lu:-26,fix:19,layers:[{src:'saw',hz:[70,125,.35],jit:.06,band:850,q:5,env:[.06,.25,.12],db:-4},{src:'saw',hz:[72,128,.35],band:1900,q:6,env:[.06,.25,.1],db:-9},{src:'pink',low:600,at:.62,env:[.002,.01,.16],db:4},{src:'ring',hz:750,at:.66,parts:[[1,0,.05],[2.3,-3,.03]],db:-3}]},
lever:{lu:-26,fix:16,layers:[{src:'ring',hz:820,n:2,every:.12,jit:.12,parts:[[1,0,.07],[2.3,-4,.05],[3.9,-8,.03]],db:-3},{src:'white',band:2000,n:2,every:.12,env:[.0006,.002,.03]}]},
tick:{lu:-35,fix:18,near:2,loose:.02,layers:[{src:'ring',hz:2100,parts:[[1,0,.035],[2.7,-5,.02]]},{src:'white',high:3000,env:[.0004,.001,.012],db:-6}]},
coins:{lu:-26,fix:8,layers:[{src:'ring',hz:3900,jit:.14,n:5,over:.3,parts:[[1,0,.28],[1.48,-4,.2],[2.1,-9,.12]]}]},
pickup:{lu:-25,fix:9,rank:3,loose:.01,layers:[{src:'tri',hz:660,tune:[0,7],every:.07,env:[.004,.03,.16]}]},
page:{lu:-31,fix:15,near:2,loose:.12,layers:[{src:'white',band:[2200,4800,.16],q:.9,env:[.05,.05,.1]},{src:'white',band:3500,q:2,jit:.4,at:.05,n:6,over:.18,env:[.0006,.001,.015],db:3}]},
// magic and electricity
magic:{lu:-22,fix:4,near:8,rank:2,layers:[{src:'ring',hz:1174,tune:[0,2,4,7,9,12,14,16,19,24],every:.045,parts:[[1,0,.5],[2,-9,.3]],db:-6},{src:'pink',band:[500,3800,.5],q:3,env:[.3,.1,.4]}]},
chime:{lu:-22,fix:3,near:10,rank:2,loose:.02,layers:[{src:'ring',hz:784,parts:[[1,0,1.6],[2.76,-6,.9],[5.4,-13,.4]]},{src:'ring',hz:1175,at:.03,parts:[[1,-3,1.4],[2.76,-9,.7]]}]},
zap:{lu:-19,fix:12,near:8,rank:2,drive:2,layers:[{src:'saw',hz:100,jit:.05,high:900,env:[.001,.08,.12]},{src:'white',band:3500,q:.7,jit:.4,n:9,over:.22,env:[.0004,.004,.03],db:4}]},
current:{lu:-28,fix:14,set:{much:[0,1,.4]},layers:[{src:'saw',hz:100,band:1100,q:.8,slow:[.5,.12],by:{much:{db:[-6,4]}}},{src:'crackle',high:2200,rate:1.6,db:6,by:{much:{db:[-10,8]}}}]}
},surroundings:{   // weather and places
wind:{lu:-32,fix:18,near:15,set:{much:[0,1,.4]},layers:[{src:'pink',band:380,q:.9,slow:[.6,5],wide:true,by:{much:{db:[-9,4],tone:[.7,2]}}},{src:'white',band:850,q:9,slow:[.8,3],db:-10,by:{much:{db:[-14,4],tone:[.8,1.5]}}}]},
rain:{lu:-31,fix:14,near:15,set:{much:[0,1,.5]},layers:[{src:'white',band:4200,q:.5,db:-12,wide:true,by:{much:{db:[-10,6]}}},{src:'drops',high:1500,wide:true,db:2,by:{much:{db:[-5,3]}}},{src:'pink',band:700,q:.6,db:-10,by:{much:{db:[-10,8]}}}]},
sea:{lu:-31,fix:14,near:30,set:{much:[0,1,.4]},layers:[{src:'pink',low:600,slow:[.6,4.5],wide:true,by:{much:{db:[-6,4]}}},{src:'white',band:1500,q:.5,slow:[.9,4],wide:true,db:-14,by:{much:{db:[-8,5],tone:[.8,1.3]}}}]},
fire:{lu:-30,fix:24,near:4,set:{much:[0,1,.4]},layers:[{src:'crackle',high:700,by:{much:{db:[-4,4]}}},{src:'crackle',band:2600,rate:.71,db:4},{src:'pink',band:350,q:.5,slow:[.4,.6],db:-14,by:{much:{db:[-8,6]}}}]},
birds:{lu:-36,fix:12,near:20,set:{},layers:[{src:'birds',wide:true},{src:'birds',rate:.83,wide:true,db:-7}]},
crickets:{lu:-38,fix:11,near:20,set:{},layers:[{src:'crickets',wide:true},{src:'crickets',rate:.94,db:-6,slow:[.7,6]}]},
crowd:{lu:-32,fix:20,near:12,set:{much:[0,1,.4]},layers:[{src:'crowd',low:1600,wide:true,slow:[.25,3],by:{much:{db:[-8,5],tone:[.7,2]}}},{src:'crowd',rate:1.13,band:900,db:-5,by:{much:{db:[-12,5]}}}]},
hum:{lu:-41,fix:8,set:{},layers:[{src:'brown',low:260,wide:true,slow:[.15,4]},{src:'sine',hz:100,db:-22},{src:'pink',band:900,q:.6,db:-14}]}
},interface:{   // menus and messages: no place, no echo
button:{lu:-29,fix:15,loose:.02,layers:[{src:'sine',hz:[1150,850,.03],env:[.002,.008,.05]},{src:'white',band:3000,env:[.0006,.001,.012],db:-6}]},
confirm:{lu:-25,fix:8,loose:.004,layers:[{src:'tri',hz:587,tune:[0,7],every:.09,env:[.005,.04,.2]}]},
refuse:{lu:-24,fix:4,loose:.004,layers:[{src:'square',hz:196,tune:[0,-1],every:.13,low:1300,env:[.005,.06,.06]}]},
warning:{lu:-17,fix:0,rank:6,duck:9,loose:.004,layers:[{src:'square',hz:880,tune:[0,-5,0,-5],every:.17,low:3500,env:[.006,.11,.05]}]},
count:{lu:-20,fix:7,rank:5,duck:4,loose:.002,layers:[{src:'tri',hz:784,env:[.004,.1,.08]},{src:'sine',hz:1568,env:[.004,.06,.08],db:-9}]},   // the last one: {pitch:1.5}
won:{lu:-19,fix:0,rank:5,duck:7,loose:.002,layers:[{src:'tri',hz:523,tune:[0,4,7,12],every:.13,env:[.006,.1,.5]},{src:'saw',hz:523,tune:[0,4,7,12],every:.13,low:2200,env:[.01,.08,.4],db:-10},{src:'tri',hz:261,tune:[0,7,16],at:.52,env:[.02,.4,1],db:-4}]},
lost:{lu:-20,fix:4,rank:5,duck:7,loose:.002,layers:[{src:'tri',hz:392,tune:[0,-2,-5,-9],every:.24,env:[.01,.16,.5]},{src:'saw',hz:196,tune:[0,-2,-5,-9],every:.24,low:1500,env:[.02,.14,.5],db:-4}]}
},voices:{
talk:{lu:-20,fix:15,duck:5,loose:.08,layers:[{src:'saw',hz:135,jit:.12,vary:.45,band:560,q:4,n:6,every:.16,env:[.025,.05,.09],db:4},{src:'saw',hz:135,jit:.12,vary:.4,band:1500,q:6,n:6,every:.16,env:[.03,.04,.08]}]}}};
const RECIPES={},RANK={effects:1,surroundings:1,interface:4,voices:5};for(const g in TABLE)for(const k in TABLE[g])RECIPES[k]={group:g,rank:RANK[g],...TABLE[g][k]};

// what fx_kit.js sends: its name -> [ours, the strength it usually has]; its "crack" is a stone at .3 and a grenade at .7
const FX={boom:['boom',1],cannon:['cannon',.9],shot:['shot',.5],clang:['clang',.9],ping:['ping',.35],knock:['knock',.3],crack:['crack',.3],thud:['thud',.3],plop:['plop',.25],splash:['splash',.5],chime:['chime',.5]};
// music: single notes from scale, one chord a bar (semitones above the key), low: brightness of the chords in Hz, pluck: single notes per beat
const MOODS={calm:{tempo:66,low:650,pluck:.4,scale:[0,2,4,7,9],chords:[[0,4,7],[-3,0,4],[-7,-3,0],[-5,-1,2]]},
 sad:{tempo:60,low:560,pluck:.35,scale:[0,3,5,7,10],chords:[[0,3,7],[-4,0,3],[-9,-5,-2],[-2,2,5]]},dark:{tempo:56,low:380,pluck:.2,scale:[0,1,3,7,8],chords:[[0,3,7],[0,3,8],[1,5,8],[0,3,7]]},brave:{tempo:104,low:900,pluck:.7,scale:[0,2,3,7,9],chords:[[0,3,7],[-7,-3,0],[-2,2,5],[0,3,7]]}};
// echo: length s, how much of it, single echoes at s
const ROOMS={none:[.1,0],open:[1.3,.10,.19,.33,.52],room:[.4,.28],hall:[2.2,.35],cave:[3.2,.5]};

const GROUPS=['effects','surroundings','music','interface','voices'],WAVE={sine:'sine',tri:'triangle',saw:'sawtooth',square:'square'},amp=db=>10**(db/20),NIL={set(){return NIL;},stop(){}};
const pick=(all,name,what)=>{if(all[name]===undefined)throw new Error(`sound_kit: no ${what} "${name}", only ${Object.keys(all).join(' ')}`);return all[name];};
const ms=()=>performance.now(),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),random=s=>()=>(s=s*48271%2147483647)/2147483647;

// ---------- noises and patterns, painted once into memory. All of them close on themselves, so an endless one has no seam
const TAKES=[];   // shared by all kits of the page
let S;const ring=(d,at,n,f)=>{at=Math.floor(at);for(let i=0;i<n;i++)d[(at+i)%d.length]+=f(i);};
const twice=(d,step)=>{const w=d.map(()=>S()*2-1);for(let k=0;k<2;k++)for(let i=0;i<d.length;i++)d[i]=step(w[i]);};   // the second round starts where the first one ended
function pops(d,sr,perSec,ms){for(let k=perSec*d.length/sr;k>0;k--){const a=S()**4*(S()<.5?-1:1),T=sr*ms*(.3+S())/1000;ring(d,S()*d.length,T*6,i=>a*Math.exp(-i/T)*(S()*2-1+(i<T?.5:0)));}}
const PAINT={ // [seconds, sample rate or 0 for that of the output, painter]
 white:[4.3,0,d=>{for(let i=0;i<d.length;i++)d[i]=(S()*2-1)*.9;}],
 pink:[4.7,0,d=>{let a=0,b=0,c=0;twice(d,w=>{a=.99765*a+w*.099;b=.963*b+w*.2965;c=.57*c+w*1.0527;return(a+b+c+w*.1848)*.16;});}],
 brown:[5.3,0,d=>{let a=0;twice(d,w=>(a=.996*a+w*.06)*1.4);}],
 crackle:[7.1,0,(d,sr)=>pops(d,sr,26,.7)],drops:[3.9,0,(d,sr)=>pops(d,sr,900,.35)],
 blast:[.1,0,(d,sr)=>ring(d,0,d.length-2,i=>{const t=i/sr/.01;return Math.min(1,t*6)*(1-t)*Math.exp(-t);})],   // Friedlander's curve: up at once, down, a little below nothing
 engine:[.96,0,(d,sr)=>{const a=[.95,.82,1.1,.88];for(let k=0;k<32;k++){const v=a[k%4]*(.94+.12*S()),T=sr*.0025;ring(d,(k+(k%2)*.07)*d.length/32,T*9,i=>v*Math.min(1,i/T*8)*((1-i/T)*Math.exp(-i/T)+.25*(S()*2-1)*Math.exp(-.8*i/T)));}}],
 wander:[24,8000,d=>{const p=Array.from({length:24},(_,i)=>i%2?S():-S());for(let i=0;i<d.length;i++){const x=i/8000,k=Math.floor(x),t=x-k;d[i]=p[k%24]+(p[(k+1)%24]-p[k%24])*t*t*(3-2*t);}}],
 gate:[1,8000,d=>{for(let k=0;k<8;k++){const a=.75+.25*S();ring(d,(k+.12*S())*1000,1000,i=>a*Math.min(1,i/60)*Math.exp(-i/190)*Math.min(1,(1000-i)/200));}}],
 birds:[13.7,24000,(d,sr)=>{for(let k=0;k<9;k++){let at=k*1.5+S(),f=2400+2600*S(),n=2+Math.floor(S()*6),up=S()-.4,len=.05+.09*S(),a=.15+.6*S()*S();for(;n--;at+=len*1.5){let p=0;ring(d,at*sr,len*sr,i=>{const x=i/len/sr;p+=6.283*f*(1+up*.35*x+.03*Math.sin(x*25))/sr;return a*Math.sin(Math.PI*x)**2*Math.sin(p);});f*=.96+.1*S();}}}],
 crickets:[9.1,24000,(d,sr)=>{for(let k=0;k<20;k++)for(let j=0;j<3;j++)ring(d,(k*.455+j*.034+.02*S())*sr,.022*sr,i=>(.6+.1*j)*Math.sin(Math.PI*i/.022/sr)**2*Math.sin(6.283*4450*i/sr));}],
 crowd:[6.7,16000,(d,sr)=>{for(let k=0;k<150;k++){const f=100+130*S(),F=350+500*S(),F2=1100+900*S(),n=(.1+.16*S())*sr,a=.12+.2*S()*S();ring(d,S()*d.length,n,i=>{const t=(i/sr*f)%1/f;return a*Math.sin(Math.PI*i/n)*(Math.sin(6.283*F*t)*Math.exp(-t*420)+.4*Math.sin(6.283*F2*t)*Math.exp(-t*600));});}}]};

function SoundKit(opt){
  opt={ctx:null,max:24,maxLoops:12,cache:3,cacheMB:24,sound:340,unit:1,room:'open',autoPause:true,seed:0,volume:null,...opt};   // sound: m/s, 0 = no delay; unit: how many of your units are a metre
  const AC=root.AudioContext||root.webkitAudioContext;let ctx=opt.ctx;
  if(!ctx)try{ctx=new AC();}catch(e){const s={on:false,running:false,recipes:RECIPES,volume:()=>({}),busy:()=>[0,0,0],prepare:()=>Promise.resolve()};for(const k of['play','loop','music'])s[k]=()=>NIL;for(const k of['fx','listener','room','duck','pause','resume'])s[k]=()=>{};return s;}
  const live=!ctx.startRendering,R=opt.seed?random(opt.seed):Math.random,now=()=>ctx.currentTime,paint={},curves={},unit=opt.unit;
  const node=(kind,set)=>{const n=ctx['create'+kind]();for(const k in set)n[k]instanceof Object?n[k].value=set[k]:n[k]=set[k];if(kind==='BiquadFilter')for(const p of['frequency','detune','Q','gain'])n[p].automationRate='k-rate';return n;},gain=v=>node('Gain',{gain:v});
  const glide=(p,v,s)=>p.setTargetAtTime(v,now(),s||.05);
  function buffer(name){if(typeof name!=='string')return name;if(paint[name])return paint[name];const P=pick(PAINT,name,'source'),sr=P[1]||ctx.sampleRate,b=ctx.createBuffer(1,Math.round(P[0]*sr),sr);S=random(77);P[2](b.getChannelData(0),sr);return paint[name]=b;}
  const bend=(k,top)=>{const id=k+'/'+top;if(!curves[id]){const c=new Float32Array(2049);for(let i=0;i<2049;i++){const x=(i-1024)/1024*top;c[i]=k?Math.tanh(k*x)/Math.tanh(k):Math.abs(x)<.8?x:Math.sign(x)*(.8+.17*Math.tanh((Math.abs(x)-.8)/.17));}curves[id]=c;}return curves[id];};

  // ---------- the way out: group -> duck -> volume -> soft start -> limiter -> rounded ceiling at .97 -> overall volume
  const out=gain(1),soft=gain(live?0:1),sum=gain(1),limit=node('DynamicsCompressor',{threshold:-2,knee:0,ratio:20,attack:.001,release:.12}),roof=node('WaveShaper',{curve:bend(0,4)});
  sum.connect(node('BiquadFilter',{type:'highpass',frequency:30,Q:-3})).connect(limit).connect(gain(amp(-1.14)/4)).connect(roof).connect(out).connect(ctx.destination);soft.connect(sum);   // -1.14 dB: takes back what the browser's compressor adds by itself
  const echo=node('Convolver'),wet=gain(0);echo.connect(wet).connect(soft);
  const bus={},vol={all:.9};for(const g of GROUPS){const b=bus[g]={duck:gain(1),vol:gain(1),wet:gain(1)};vol[g]=1;b.duck.connect(b.vol).connect(g==='interface'?sum:soft);if(g!=='interface'&&g!=='music')b.wet.connect(echo);}
  const snd={on:true,ctx,out,recipes:{...RECIPES},gentle:false,get running(){return ctx.state==='running'&&!paused;}};
  snd.volume=v=>{for(const k in v){pick(vol,k,'volume');vol[k]=clamp(v[k],0,1);}
    glide(out.gain,vol.all,.03);for(const g of GROUPS){glide(bus[g].vol.gain,vol[g],.03);glide(bus[g].wet.gain,vol[g],.03);}return {...vol};};
  snd.room=name=>{const r=pick(ROOMS,name,'room'),sr=ctx.sampleRate,b=ctx.createBuffer(2,Math.ceil(r[0]*sr),sr),X=random(5);
    for(let c=0;c<2;c++){const d=b.getChannelData(c);let y=0;for(let i=0;i<d.length;i++){const t=i/sr;y+=((X()*2-1)-y)*(.12+.6*Math.exp(-t*5/r[0]));let e=(r.length>2?.1:1)*Math.exp(-6.9*t/r[0]);for(let k=2;k<r.length;k++){const u=t-r[k]*(1+.06*c);if(u>0)e+=Math.exp(-u*45)*.55**(k-2);}d[i]=y*e*Math.min(1,i/90);}}
    const swap=()=>{echo.buffer=b;glide(wet.gain,r[1],.04);};if(live&&echo.buffer){glide(wet.gain,0,.01);setTimeout(swap,70);}else swap();};

  // ---------- where things are
  let ear=[0,0,0],ahead=[0,0,-1],placed=false,moved=0;
  const xyz=p=>{const a=Array.isArray(p)||p.length?p:p.z===undefined?[p.x,p.y]:[p.x,p.y,p.z];return a.length<3?[a[0]/unit,0,a[1]/unit]:[a[0]/unit,a[1]/unit,a[2]/unit];};
  function hear(r,o){let d=o.dist||0,pan=0,back=0;const near=(r.near||5)*Math.sqrt(o.size||1),wall=+o.wall||0;
    if(o.pos&&(placed||!o.dist)){const p=xyz(o.pos),x=p[0]-ear[0],y=p[1]-ear[1],z=p[2]-ear[2],h=Math.hypot(ahead[0],ahead[2])||1;d=Math.hypot(x,y,z);const k=1/Math.max(d,1.5)/h;pan=(z*ahead[0]-x*ahead[2])*k*.85;back=Math.max(0,-(x*ahead[0]+z*ahead[2])*k);}
    return{d,pan:clamp(pan,-1,1),late:opt.sound&&!o.now?d/opt.sound:0,g:(o.gain??1)*near/Math.max(near,d)*amp(-12*wall-2*back),
      cut:Math.min(20000,4000*(Math.max(d,1)/100)**(-.6))*.35**back*.03**wall};}   // the air: 100 m leave 4 kHz, 1 km leaves 1 kHz
  snd.listener=(pos,forward)=>{ear=xyz(pos);if(forward)ahead=xyz(forward);placed=true;const t=now();if(Math.abs(t-moved)<.03)return;moved=t;for(const v of voices)if(v.o.pos&&v.end>t)place(v);};
  function place(v,first){if(v.gone)return;const h=hear(v.r,v.o),put=(p,x)=>first?p.value=x:glide(p,x),x=v.base*h.g*(v.pan?1.414:1);if(v.rise&&now()<v.t+v.rise)v.level.gain.setTargetAtTime(x,Math.max(v.t,now()),v.rise/3);else if(first)v.level.gain.setValueAtTime(x,v.t);else glide(v.level.gain,x);if(v.air)put(v.air.frequency,h.cut);if(v.pan)put(v.pan.pan,h.pan);if(v.send)put(v.send.gain,Math.min(4,Math.max(h.g,.001)**(-.4)));}

  // ---------- one sounding thing
  const voices=[],sounding=t=>voices.filter(v=>v.end<1e9&&!v.gone&&v.t<=t&&v.end>t);
  function entrance(v,r){v.in=gain(r.drive?.5:1);return r.drive?v.in.connect(node('WaveShaper',{curve:bend(r.drive,2)})):v.in;}
  function voice(r,o,t,ends,e){const v={r,o,t,end:ends?t:1e9,src:[],k:(o.size||1)**.6,level:gain(0),parts:[],rise:ends?snd.gentle&&r.lu>-26?.06:0:snd.gentle?1.5:.35},l=r.loose??(ends?.05:.02);
    v.f=(o.pitch||1)/v.k*(1+l*(2*R()-1));let lu=r.lu+(r.fix||0)+(o.size?3*Math.log2(o.size):0)+(ends?Math.min(1.5,l*30)*(2*R()-1):0);if(snd.gentle)lu-=Math.max(0,r.lu+22)*.75;v.base=amp(lu);
    let n=v.level;if(!e)entrance(v,r).connect(n);
    if(o.pos||o.dist||o.wall)n=n.connect(v.air=node('BiquadFilter',{type:'lowpass',Q:-3}));
    if(o.pos&&ctx.createStereoPanner)n=n.connect(v.pan=ctx.createStereoPanner());
    const b=bus[r.group||'effects'];v.out=n;n.connect(b.duck);if(r.group!=='interface')n.connect(v.send=gain(1)).connect(b.wet);
    v.level.gain.setValueAtTime(0,t);place(v,true);voices.push(v);return v;}
  function hush(v,t,s){v.gone=true;const p=v.level.gain;p.cancelScheduledValues(t);p.setTargetAtTime(0,t,s/5);for(const x of v.src)x.stop(t+s*2);v.end=Math.min(v.end,t+s*2);}
  // set at once and not at t: filters look at their numbers only every 128 samples and would begin with the wrong ones
  function sweep(p,spec,f,t,k){const top=ctx.sampleRate*.47,a=[].concat(spec);p.value=Math.min(top,a[0]*f);if(a.length<2)return;p.setValueAtTime(p.value,t);p.exponentialRampToValueAtTime(Math.min(top,a[1]*f),t+a[2]*k);}
  function source(v,L,f,t){const w=WAVE[L.src];let s;if(w){s=ctx.createOscillator();s.type=w;sweep(s.frequency,L.hz,f,t,v.k);s.start(t);}
    else{const b=buffer(L.src),once=L.src==='blast'||b===L.src;s=node('BufferSource',{buffer:b,loop:!once,playbackRate:L.src==='blast'?10/L.ms*f:once?f:L.rate||1});s.start(t,once?0:R()*b.duration);}
    v.src.push(s);return s;}
  function filters(v,L,n,f,t){const list=[];for(const [k,type] of[['low','lowpass'],['high','highpass'],['band','bandpass']])if(L[k]){const b=node('BiquadFilter',{type,Q:k==='band'?L.q||1:-3});sweep(b.frequency,L[k],f,t,v.k);b.hz=[].concat(L[k])[0]*f;list.push(b);n=n.connect(b);}return[n,list];}
  function envelope(v,n,a,t,up,hold,down){const g=gain(0),p=g.gain,e=t+up+hold+down;p.setValueAtTime(0,t);p.linearRampToValueAtTime(a,t+up);p.setValueAtTime(a,t+up+hold);p.exponentialRampToValueAtTime(a*.001,e);p.linearRampToValueAtTime(0,e+.004);n.connect(g).connect(v.in);v.end=Math.max(v.end,e+.01);return e+.01;}
  function strike(v,L){const notes=L.tune,n=notes?notes.length:L.n||1;
    for(let i=0;i<n;i++){const t=v.t+v.k*((L.at||0)+(L.over?i&&(i+R()-.5)/n*L.over:i*(L.every||0))),f=v.f*(1+(L.jit||0)*(2*R()-1))*(notes?2**(notes[i]/12):1),a=amp((L.db||0)-(L.over?R()*9+8*i/n:0));
      if(L.src==='ring'){for(const [m,db,down] of L.parts){const s=ctx.createOscillator();s.frequency.value=Math.min(ctx.sampleRate*.45,L.hz*m*f*(1+.012*(R()-.5)));s.start(t);v.src.push(s);s.stop(envelope(v,s,a*amp(db),t,.0008,0,down*v.k));}continue;}
      const s=source(v,L,f,t),[x]=filters(v,L,s,f*(1+(L.vary||0)*(2*R()-1)),t);
      if(L.src==='blast'){x.connect(gain(a)).connect(v.in);v.end=Math.max(v.end,t+.01*L.ms/f);continue;}
      const [up,hold,down]=L.env||[.005,x.buffer?x.buffer.duration/f:.1,.05];s.stop(envelope(v,x,a,t,up,hold*v.k,down*v.k));}}
  function sweepOut(t){for(let i=voices.length;i--;)if(voices[i].end<t-.1){const v=voices[i];v.out.disconnect();if(v.send)v.send.disconnect();voices.splice(i,1);}}

  const recipe=name=>pick(snd.recipes,name,'sound');
  // ---------- single sounds, rendered ahead one after the other into a few takes each
  const OAC=root.OfflineAudioContext||root.webkitOfflineAudioContext,takes=opt.cache&&OAC?Math.max(2,opt.cache):0,bytes=()=>TAKES.reduce((a,e)=>e.bufs.reduce((a,b)=>a+b.length*4,a),0),jobs=[];let cooking=null;
  const near4=x=>2**(Math.round(4*Math.log2(x||1))/4);   // rounded to a quarter of a doubling; the speed of playing makes up for the rest
  function take(r,o){const q=near4(o.size),p=near4(o.pitch);let e=TAKES.find(e=>e.r===r&&e.q===q&&e.p===p);if(!e)TAKES.push(e={r,q,p,k:q**.6,bufs:[],last:-1,not:0});e.used=ms();return e;}
  function build(e,secs){const was=ctx,off=new OAC(1,Math.ceil(secs*was.sampleRate),was.sampleRate);ctx=off;
    try{const v={t:0,end:0,src:[],k:e.k,f:e.p/e.k};entrance(v,e.r).connect(off.destination);for(const L of e.r.layers)strike(v,L);return[off,v.end];}finally{ctx=was;}}
  // cuts the silence off the end, and sharpens by what playing at another speed takes from the highest notes
  function trim(b){const d=b.getChannelData(0),top=d.reduce((a,x)=>Math.max(a,Math.abs(x)),0);let n=d.length;while(n>1&&Math.abs(d[n-1])<=top*.0007)n--;n=Math.min(d.length,n+240);const c=ctx.createBuffer(1,n,b.sampleRate);c.getChannelData(0).set(d.subarray(0,n).map((x,i)=>(x*7/6-((d[i-1]||0)+(d[i+1]||0))/12)*Math.min(1,(n-1-i)/240)));return c;}
  function fits(mine,need){while(bytes()+need>opt.cacheMB*1e6){const old=TAKES.filter(e=>e!==mine&&e.bufs.length&&ms()-e.used>2e4).sort((a,b)=>a.used-b.used)[0];if(!old)return false;TAKES.splice(TAKES.indexOf(old),1);}return true;}
  async function cook(){await null;for(let e;e=jobs.shift();)try{const secs=build(e,.01)[1]*1.1+.05;
      while(e.bufs.length<takes){if(!fits(e,secs*ctx.sampleRate*4*(e.bufs.length?1:2))){e.not=ms()+2e4;break;}
        const off=build(e,secs)[0];e.bufs.push(trim(await new Promise(done=>{off.oncomplete=x=>done(x.renderedBuffer);off.startRendering();})));if(live)await new Promise(r=>setTimeout(r,10));}
      e.asked=false;}catch(x){e.not=1/0;}cooking=null;}
  function ask(e){if(!e.asked&&e.bufs.length<takes&&ms()>e.not){e.asked=true;jobs.push(e);cooking=cooking||cook();}}
  snd.prepare=(names,o)=>{if(takes)for(const n of names||Object.keys(snd.recipes)){const r=recipe(n);if(!r.set)ask(take(r,o||{}));}return cooking||Promise.resolve();};

  snd.play=(name,o)=>{const r=recipe(name);if(r.set)return snd.loop(name,o);o={...o};if(!open(r))return NIL;
    if(o.pos)o.pos=xyz(o.pos).map(x=>x*unit);const h=hear(r,o),t=now()+(o.at||0)+h.late+(live?.004:0),loud=r.lu+20*Math.log10(h.g+1e-9),score=(r.rank||1)*12+loud;if(loud<-75)return NIL;
    sweepOut(now());if(voices.filter(v=>v.name===name&&Math.abs(v.t-t)<.05).length>3)return NIL;   // a fifth equal one within 50 ms only makes it louder
    const busy=sounding(t);if(busy.length>=opt.max){const w=busy.reduce((a,b)=>b.score<a.score?b:a);if(w.score>=score)return NIL;hush(w,t,.02);}
    const e=takes?take(r,o):null,n=e?e.bufs.length:0,v=voice(r,o,t,true,n>1);v.score=score;v.name=name;
    if(n>1){e.last=(e.last+1+Math.floor(R()*(n-1)))%n;const rate=v.f*e.k/e.p,s=node('BufferSource',{buffer:e.bufs[e.last],playbackRate:rate});s.connect(v.level);s.start(t);v.src.push(s);v.end=t+s.buffer.duration/rate+.01;}   // never the same take twice running
    else for(const L of r.layers)strike(v,L);
    if(e&&live)ask(e);if(r.duck)duck(r.duck,t,v.end-t-.1);if(paused)rest((v.end-now())*1000+50);
    return{set(p){Object.assign(o,p);place(v);return this;},stop(s){if(v.end>now())hush(v,now(),s||.05);}};};

  // ---------- endless ones: only the loudest maxLoops really run, the others wait
  const loops=new Set();
  function drone(h){const r=h.r,t=now(),v=h.v=voice(r,h.o,t,false);
    for(const L of r.layers){const g=gain(0);let list=[],srcs=[];const sides=L.wide&&!h.o.pos&&ctx.createStereoPanner?[-.8,.8]:[0];
      for(const side of sides){const s=source(v,L,v.f,t),[x,fs]=filters(v,L,s,v.f,t);srcs.push(s);list=list.concat(fs);if(side)x.connect(node('StereoPanner',{pan:side})).connect(g);else x.connect(g);}
      let n=g,gate=null;const pattern=(name,rate,p,depth)=>{const s=node('BufferSource',{buffer:buffer(name),loop:true,playbackRate:rate});s.start(t,R()*s.buffer.duration);v.src.push(s);s.connect(gain(depth)).connect(p);return s;};
      if(L.gate){const q=gain(0);gate=pattern('gate',L.gate/8,q.gain,1);n=n.connect(q);}
      if(L.slow){const q=gain(1),s=pattern('wander',1/L.slow[1],q.gain,L.slow[0]);for(const f of list){const c=gain(L.slow[0]*700);s.connect(c).connect(f.detune);}n=n.connect(q);}
      n.connect(v.in);v.parts.push({L,g,list,srcs,gate});}
    steer(h,true);}
  function steer(h,first){const v=h.v,put=(p,x)=>first?p.value=x:glide(p,x,.06);
    for(const {L,g,list,srcs,gate} of v.parts){const m={db:L.db||0,rate:1,tone:1,gate:1};for(const k in L.by){const [lo,hi]=h.r.set[k],x=clamp((h.par[k]-lo)/(hi-lo),0,1);for(const q in L.by[k]){const [a,b]=L.by[k][q],y=a+(b-a)*(q==='db'&&k==='speed'?x**.25:x);if(q==='db')m.db+=y;else m[q]*=y;}}
      put(g.gain,amp(m.db));for(const f of list)put(f.frequency,Math.min(ctx.sampleRate*.47,f.hz*m.tone));if(gate)put(gate.playbackRate,L.gate/8*m.gate);if(L.by)for(const s of srcs)s.frequency?put(s.frequency,L.hz*v.f*m.rate):put(s.playbackRate,(L.rate||1)*v.f*m.rate);}}
  function choose(){const list=[...loops].map(h=>[h,20*Math.log10(hear(h.r,h.o).g+1e-9)+h.r.lu+(h.v?3:0)]).sort((a,b)=>b[1]-a[1]);list.forEach(([h,db],i)=>{const on=i<opt.maxLoops&&db>-78;if(on&&!h.v)drone(h);else if(!on&&h.v){hush(h.v,now(),.4);h.v=null;}});}
  snd.loop=(name,o)=>{const r=recipe(name),h={r,o:{},par:{},v:null};if(!r.set)throw new Error('sound_kit: "'+name+'" ends by itself, use play');for(const k in r.set)h.par[k]=r.set[k][2];
    const take=p=>{for(const k in p)(k in r.set?h.par:h.o)[k]=k==='pos'&&p.pos?xyz(p.pos).map(x=>x*unit):p[k];};take(o);loops.add(h);choose();
    const me={set(p){take(p);const v=h.v;if(v&&loops.has(h)){if(h.o.pos&&!v.pan||h.o.wall&&!v.air){hush(v,now(),.2);drone(h);}else{place(v);steer(h);}}return me;},stop(s){if(loops.delete(h)&&h.v){hush(h.v,now(),s||.3);h.v=null;}}};return me;};

  // ---------- warnings and speech push the rest down
  let calm=0;function duck(db,t,len){calm=Math.max(calm,t+len);for(const g of['effects','surroundings','music']){const p=bus[g].duck.gain;p.cancelScheduledValues(t);p.setTargetAtTime(amp(g==='effects'?-db*.5:-db),t,.03);p.setTargetAtTime(1,calm,.3);}}
  snd.duck=(seconds,db)=>duck(db||9,now(),seconds);
  // fx_kit.js calls when the sound has arrived, and has already made it weaker by 1 + distance / 20
  snd.fx=(name,delay,dist,strength,pos)=>{const power=strength*(1+dist*.05),e=name==='crack'&&power>.5?['grenade',.7]:FX[name]||(snd.recipes[name]?[name,1]:null);if(e)snd.play(e[0],{pos,dist,now:true,gain:power/e[1]});};

  // ---------- music: eighth notes, written a little ahead
  const KEYS={C:0,D:2,E:4,F:5,G:7,A:9,B:11},songs=new Set();
  snd.music=o=>{o={mood:'calm',key:'D',tension:0,gain:1,...o};const M=pick(MOODS,o.mood,'mood'),semi=KEYS[o.key[0].toUpperCase()]+(o.key[1]==='#'?1:o.key[1]==='b'?-1:0),base=130.81*2**((semi>6?semi-12:semi)/12),main=gain(0),low=node('BiquadFilter',{type:'lowpass',Q:-3,frequency:1500});low.connect(main).connect(bus.music.duck);
    let i=0,at=now()+.05,last=2;const src=[];
    const v={in:low,src,k:1,end:0},note=(kind,st,t,env,db,cut)=>{const L={src:kind,hz:base,env,low:cut},f=2**(st/12),s=source(v,L,f,t),[x]=filters(v,L,s,1,t);s.stop(envelope(v,x,amp(db),t,...env));};
    function eighth(t){const T=o.tension,q=i%8,ch=M.chords[(i>>3)%M.chords.length],beat=60/tempo(),bar=beat*4;src.length=0;
      if(!q){for(const s of ch)for(const c of[-.05,.05])note('saw',s+c+(s<-4?12:0),t,[bar*.3,bar*.5,bar*.5],-25+2*T,M.low*(1.4+2*T));if(T>.6)note('saw',ch[0]+13,t,[bar*.6,bar*.1,bar*.3],-38+18*(T-.6),900);}
      if(!q||T>.3&&q===4||T>.55&&q%2===0||T>.8)note('tri',ch[0]-12,t,[.02,beat*(T>.55?.15:1),beat*(T>.55?.3:2)],-20,700);
      if(R()<M.pluck*.5*(1+.8*T)){const n=M.scale.length;last=clamp(last+Math.round((R()-.5)*5),0,n*2-1);note('tri',M.scale[last%n]+12*(1+Math.floor(last/n)),t+R()*.012,[.006,.03,1.1],-23+R()*5,2200);}
      if(T>.35&&(q===0||q===4||T>.65&&(q===3||q===6))){const s=source(v,{src:'sine',hz:[95,46,.09]},1,t);s.stop(envelope(v,s,amp(-22+14*T),t,.004,.03,.22));}
      i++;}
    const tempo=()=>(o.tempo||M.tempo)*(1+.12*o.tension),level=()=>o.gain*amp(-9);
    const s={run(until){if(at<now())at=now()+.05;while(at<until){eighth(at);at+=30/tempo();}},set(p){Object.assign(o,p);o.tension=clamp(o.tension,0,1);glide(main.gain,level(),.3);glide(low.frequency,1500*(1+3*o.tension),.5);return s;},stop(x){songs.delete(s);glide(main.gain,0,(x||2)/5);setTimeout(()=>main.disconnect(),((x||2)*2+1)*1000);}};
    s.set({});if(live)songs.add(s);else s.run(ctx.length/ctx.sampleRate);return s;};

  // ---------- waking, pausing, and the clock behind it all
  let paused=false,woken=!live,sleepy=0,fresh=0;
  const wakers=['pointerdown','pointerup','touchend','keydown','click'],resume=()=>{try{const p=ctx.resume();if(p)p.catch(()=>{});}catch(e){}},rise=(x,s)=>{soft.gain.cancelScheduledValues(now());glide(soft.gain,x,s);};
  const open=r=>!live||(paused?r.group==='interface'&&(resume(),true):ctx.state==='running'||ms()-fresh<400);   // before the first click single sounds are dropped, not saved up
  function wake(){if(paused)return;fresh=ms();if(ctx.state!=='running')resume();else started();}
  function started(){if(woken||ctx.state!=='running')return;woken=true;for(const e of wakers)root.removeEventListener(e,wake,true);if(!paused)rise(1,snd.gentle?1:.35);}
  const rest=ms=>{clearTimeout(sleepy);sleepy=setTimeout(()=>paused&&ctx.suspend(),ms);};
  snd.pause=()=>{if(paused||!live)return;paused=true;rise(0,.02);rest(150);};
  snd.resume=()=>{if(!paused)return;paused=false;clearTimeout(sleepy);if(woken){resume();rise(1,.12);}else wake();};
  snd.busy=(t=now())=>[sounding(t).length,[...loops].filter(h=>h.v).length,bytes()/1e6];   // single ones, endless ones, MB of takes
  const seen=()=>{if(!woken||paused)return;if(document.hidden)ctx.suspend();else resume();};
  snd.room(opt.room);snd.volume(opt.volume||{});
  if(live){for(const e of wakers)root.addEventListener(e,wake,{capture:true,passive:true});ctx.addEventListener('statechange',started);started();if(opt.autoPause&&root.document)document.addEventListener('visibilitychange',seen);
    setInterval(()=>{if(ctx.state!=='running')return;const t=now();sweepOut(t);choose();for(const s of songs)s.run(t+.4);},100);
    Object.keys(PAINT).forEach((k,i)=>setTimeout(()=>buffer(k),50+30*i));}   // little by little, so that no frame waits long
  return snd;}
SoundKit.recipes=RECIPES;SoundKit.moods=MOODS;SoundKit.rooms=ROOMS;
if(typeof module!=='undefined'&&module.exports)module.exports=SoundKit;root.SoundKit=SoundKit;
})(typeof window!=='undefined'?window:globalThis);
