// node test.mjs : proves by numbers that break_kit.js does what it says. No browser needed.
import K from './break_kit.js';
const SEEDS=[3,5,8],T0=performance.now(),rows=[];let bad=0;
const check=(name,ok,note)=>{rows.push([ok,name,note]);if(!ok)bad++;console.log((ok?'ok    ':'FAILS ')+name+': '+note);};
const plan=(seed,o)=>K.frame({floors:4,bays:[4,3],bay:[4.1,4.3],facade:'brick',seed,...o});
const house=(seed,o)=>{const w=K({seed});w.build(plan(seed,o),{at:[0,0,0]});return w;};
// takes the hold of ground floor pillars whose place answers yes
function kill(w,f){const r=w.raw;let n=0;const all=new Set();for(let p=0;p<r.n;p++)if(r.info[p]&&r.info[p].role==='pillar'&&r.info[p].floor===0&&r.body[p]>=0){const x=r.W[p*12],z=r.W[p*12+2];all.add(x.toFixed(1)+z.toFixed(1));if(f(x,z)){for(let l=r.bondHead[p];l>=0;l=r.bN[l])r.snap(l>>1);if(r.anchored[p])n++;}}r.regroupAll();w.raw.judgeAll(0);return n+' of '+all.size;}
const run=(w,s,each)=>{for(let i=0;i<Math.round(s*60);i++){w.step();if(each)each(w,i);}};
const sag=w=>{const r=w.raw;let m=0;for(let p=r.headP[w.structs[0].body];p>=0;p=r.nextP[p])m=Math.max(m,r.U0[p*6+1]-r.U[p*6+1]);return m;};
// nothing under the ground, nothing without support, no NaN
function sound(w){const r=w.raw;let low=0,nan=0,air=0,rest=0;for(let p=0;p<r.n;p++){if(r.body[p]<0)continue;const o=p*6;if(!(r.BB[o]>-1e4&&r.BB[o+4]<1e4)){nan++;continue;}low=Math.min(low,r.BB[o+1]);}
  for(let b=1;b<r.n;b++)if(r.state[b]===2){rest++;let held=false;for(let p=r.headP[b];p>=0&&!held;p=r.nextP[p]){const o=p*6;if(r.BB[o+1]<.08){held=true;break;}for(let q=0;q<r.n;q++){if(r.body[q]<0||r.body[q]===b)continue;const e=q*6;if(r.BB[e]<r.BB[o+3]+.05&&r.BB[e+3]>r.BB[o]-.05&&r.BB[e+2]<r.BB[o+5]+.05&&r.BB[e+5]>r.BB[o+2]-.05&&r.BB[e+1]<r.BB[o+4]&&r.BB[e+4]>r.BB[o+1]-.08){held=true;break;}}}if(!held)air++;}
  return {low,nan,air,rest};}

for(const s of SEEDS){const w=house(s,{floors:3+s%3});w.raw.judgeAll(0);run(w,60);check('untouched house, seed '+s,w.stats.broken===0&&w.destroyed(0)===0,w.structs[0].pieces+' pieces, 60 s, '+w.stats.broken+' bonds broken');}
{const w=house(3),n=kill(w,(x,z)=>Math.abs(x)<.3&&Math.abs(z+2.15)<.3);let most=0;run(w,15,w=>{most=Math.max(most,sag(w));});check('one inner pillar gone',w.destroyed(0)<.02&&most>.003&&most<.13,n+', '+(most*100).toFixed(1)+' cm of sagging, '+(w.destroyed(0)*100).toFixed(1)+' % fell');}
let first;
{let when=-1,done=-1,loose=0,bent=0,calm=-1;const w=house(3),n=kill(w,x=>x>2),t=w.time;let last=w.energy(),up=0,sum=0,E0=last;run(w,20,(w,i)=>{if(when<0)bent=Math.max(bent,sag(w));for(const e of w.drain())if(e.type==='fall'){loose=Math.max(loose,e.pieces);if(when<0)when=w.time-t;}const e=w.energy();if(e>last){up=Math.max(up,e-last);sum+=e-last;}last=e;if(w.destroyed(0)<.999*w.destroyed(0)+1e-9);if(!w.stats.moving&&calm<0&&when>0)calm=w.time-t;else if(w.stats.moving)calm=-1;});
 const S=sound(w),c=w.count();first=w;check('a third of the supports gone',w.destroyed(0)>.25,n+': sags '+(bent*100).toFixed(0)+' cm, tears off after '+when.toFixed(1)+' s as a part of '+loose+' pieces, '+(w.destroyed(0)*100).toFixed(0)+' % of the house is down');
 check('at rest within 20 s',c.moving===0,c.moving+' pieces still move, '+c.asleep+' at rest'+(calm>0?', quiet after '+calm.toFixed(1)+' s':''));
 check('no NaN, nothing under the ground',S.nan===0&&S.low>-.08,'deepest '+(S.low*100).toFixed(1)+' cm');check('nothing hangs in the air',S.air===0,S.air+' of '+S.rest+' lie on nothing');
 check('energy never grows',up/E0<1e-3&&sum/E0<2e-3,'largest rise in one step '+(up/E0*100).toExponential(1)+' % of the start, all rises together '+(sum/E0*100).toFixed(3)+' %, at the end '+(last/E0*100).toFixed(0)+' %');}
{const w=house(3);kill(w,x=>x>2);const t=w.hash;run(w,20,w=>w.drain());check('same seed, same result',w.hash()===first.hash()&&w.raw.n===first.raw.n,'fingerprint '+w.hash()+' and '+first.hash());void t;}
{const w=K({seed:2});w.build(K.tower({height:22}),{at:[0,0,0]});for(let x=-1.9;x<=1.9;x+=.16)w.cut([x,1.4,2.3],[x,1.4,-.35],.2);run(w,18,w=>w.drain());const r=w.raw;let x=0,z=0,m=0;for(let p=0;p<r.n;p++)if(r.body[p]>=0&&r.state[r.body[p]]!==0){x+=r.W[p*12]*r.mass[p];z+=r.W[p*12+2]*r.mass[p];m+=r.mass[p];}
 check('tower cut on the +z side falls to +z',m>0&&z/m>3&&Math.abs(x/m)<z/m*.6,(w.destroyed(0)*100).toFixed(0)+' % down, middle of the rubble '+(z/m).toFixed(1)+' m to that side, '+(x/m).toFixed(1)+' m beside it');}
{ // speed: the same run twice, of every step the faster one, because other programs disturb the clock
 const once=()=>{const w=house(4,{floors:6,bays:[6,4]}),t=[],m=[];kill(w,x=>x>-3);for(let i=0;i<520;i++){w.step();w.drain();t.push(w.ms.all);m.push(w.stats.moving);}return {t,m,n:w.structs[0].pieces};},a=once(),b=once(),pick=a.t.map((x,i)=>Math.min(x,b.t[i])).filter((_,i)=>a.m[i]>=750&&a.m[i]<=1250).sort((x,y)=>x-y),mean=a.m.filter(x=>x>=750&&x<=1250).reduce((x,y)=>x+y,0)/(pick.length||1);
 const mid=pick[pick.length>>1]||0;check('time per step',pick.length>0&&mid<6,a.n+' pieces, '+mean.toFixed(0)+' moving on average: middle '+mid.toFixed(1)+' ms, 9 of 10 under '+(pick[pick.length*.9|0]||0).toFixed(1)+' ms ('+pick.length+' steps)');}
console.log((bad?bad+' of ':'all ')+rows.length+(bad?' FAIL':' ok')+', '+((performance.now()-T0)/1000).toFixed(0)+' s');process.exitCode=bad?1:0;
