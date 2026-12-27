/* break_kit.js: buildings that come down. Rules only, no pictures: draw what w.pieces() tells you. Plain JavaScript, no libraries. MIT licence.
   const w = BreakKit({seed:1});                                        // a world: ground at y=0, metres, kilograms, seconds, y up
   const h = w.build(BreakKit.frame({floors:5, bays:[5,3], style:'hotel'}), {at:[0,0,-12], yaw:0});   // also: wall, tower, bridge, or {pieces, bonds} of your own
   w.step();                                                            // one fixed step of 1/60 s; or w.advance(dt) with the time of the frame
   w.blast([x,y,z], power, radius)   w.hit(point, dir, energy, radius)   w.cut(from, to, width)   w.quake(strength, seconds, hertz)
   const r = w.pusher({size:[2,2,5], mass:12000});  r.move([x,y,z], yaw);   // a vehicle or a wrecking ball: pushes, breaks in; r.lost = energy it has spent
   for (const e of w.drain()) ...   crack groan snap shatter impact dust dent fall settled, each with pos
   w.solid(x,y,z)  w.ray(from, dir, far)  w.destroyed(h)  w.stats
   Same seed and same calls: same collapse. How it works is told in notes.md.
   What it does not do: the ground is one flat plane; pieces under 0.12 m3 pass through each other while both move; at most 500 bodies move at a time, the
   smallest beyond that turn to dust, so a heap holds less than the house did; a vehicle is moved by the game (w.pusher), the kit only tells it what it has spent. */
(function (root) {
'use strict';
/* ---------- THE TABLE: every number one may want to turn.
   pull, shear, press: what one square metre bears, in N; bend: how much more than 'pull' it bears at its edge when bent (steel inside);
   stiff: how little it gives (N/m2; far below the truth, so that sagging can be seen); loose: N per m2 a loose lump bears before it crumbles */
const TABLE = {
  step:1/60, gravity:9.81, ground:0,
  passes:4, calm:1, tiny:.12, friction:.62, slop:.012, pushOut:1.6, bounce:.16,       // contacts
  every:3, work:20000, workCalm:80000,                                      // load: how often bonds are judged (steps), bonds looked at per step while much / little moves
  tough:3.5,                                                                 // what has come loose as a whole holds together this much better than the standing house, whose parts only just bear it
  tired:.5,                                                                  // a cracked bond bears less: at the end only this share is missing
  lean:22,                                                                   // the further a part has already sagged, the faster it goes on (per metre)
  shock:.8,                                                                  // how badly an explosion cracks what it does not tear off
  tear:.13, snaps:6,                                                         // a part that hangs this much lower than built (m) comes off as a whole; bonds that may snap per look
  creep:5, fast:2.2, soft:.94,                                             // overloaded bonds: damage per second at twice the load, load at which it goes at once, how much stiffness is lost before it snaps
  yields:.16,                                                                 // how hard a piece of a falling part can push before it is crushed, as a share of what its bonds bear
  safety:1.7, over:2, least:.3,                                           // a new building bears at least and at most so many times its own load; no bond gets weaker than this share of its material
  moving:500, pieces:26000, shards:3000,                                     // budgets: bodies that move at the same time (a falling part counts once), all pieces ever, shards alive
  sleepSpeed:.14, sleepTime:.3,
  bounds:[-90,-4,-90,90,56,90], cell:1.7,
  materials:{
    concrete:{density:2300, pull:1.1e6, shear:1.5e6, press:6e6, bend:3, stiff:6e8, loose:.35e6, brittle:1, dust:1},
    brick:{density:1800, pull:.3e6, shear:.5e6, press:3e6, bend:1.2, stiff:3e8, loose:.25e6, brittle:1, dust:1.3},
    plaster:{density:900, pull:.3e6, shear:.4e6, press:2e6, bend:1, stiff:.6e8, loose:.2e6, brittle:1, dust:1.6},
    steel:{density:2600, pull:9e6, shear:9e6, press:22e6, bend:5, stiff:1.2e9, loose:9e6, brittle:0, dust:0},
    wood:{density:600, pull:1.4e6, shear:1.2e6, press:4e6, bend:3, stiff:1.5e8, loose:.6e6, brittle:0, dust:.3},
    glass:{density:2500, pull:.25e6, shear:.25e6, press:1e6, bend:1, stiff:.25e8, loose:.03e6, brittle:2, dust:0},
    cloth:{density:180, pull:.2e6, shear:.2e6, press:.3e6, bend:1, stiff:.1e8, loose:9e6, brittle:0, dust:.2},
    car:{density:160, pull:9e6, shear:9e6, press:9e6, bend:5, stiff:1e9, loose:.075e6, brittle:0, dust:0, dents:1}},
  // how well parts of these kinds hold on to others [strength, stiffness]; the weaker of the two counts
  joints:{pillar:[1,1], beam:[1,1], slab:[1,1], core:[1,1], wall:[1,1], facade:[.6,.10], inner:[.45,.04], glass:[1,1], stair:[.7,.2], trim:[.35,.05], stuff:[.2,.02], roof:[.6,.2]}
};
const MATS = Object.keys(TABLE.materials);

// ---------- seeded numbers ----------
function rng(s){s=(s|0)^0x5bd1e995;const f=()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;};f.r=(a,b)=>a+(b-a)*f();return f;}

/* ---------- how plates and bars break: cells of a unit square, each a convex polygon.
   SHAPES[0] is the whole box. A shard's polygon is stretched to its own box: draw it with the same size as a box, only with another mesh. */
const SHAPES=[{poly:[[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]],fill:1}],PATTERNS=[];
function pattern(kind,sites){const cells=sites.map((s,i)=>{let P=[[-.5,-.5,-1],[.5,-.5,-1],[.5,.5,-1],[-.5,.5,-1]]; // third number: which cell lies behind the edge that starts here
    sites.forEach((q,j)=>{if(j===i)return;const nx=q[0]-s[0],ny=q[1]-s[1],c=(nx*(q[0]+s[0])+ny*(q[1]+s[1]))/2,O=[];
      P.forEach((a,k)=>{const b=P[(k+1)%P.length],da=a[0]*nx+a[1]*ny-c,db=b[0]*nx+b[1]*ny-c;
        if(da<=0)O.push(a);if((da<=0)!==(db<=0)){const t=da/(da-db);O.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,da<=0?j:a[2]]);}});
      P=O;});return P;});
  const first=SHAPES.length;
  cells.forEach((P,i)=>{const X=P.map(p=>p[0]),Y=P.map(p=>p[1]),x0=Math.min(...X),x1=Math.max(...X),y0=Math.min(...Y),y1=Math.max(...Y);let A=0;const nb=[];
    P.forEach((a,k)=>{const b=P[(k+1)%P.length];A+=(a[0]*b[1]-b[0]*a[1])/2;if(a[2]>i)nb.push({j:a[2],x:(a[0]+b[0])/2,y:(a[1]+b[1])/2,dx:b[0]-a[0],dy:b[1]-a[1]});});
    const c=[(x0+x1)/2,(y0+y1)/2],s=[x1-x0,y1-y0];SHAPES.push({poly:P.map(p=>[(p[0]-c[0])/s[0],(p[1]-c[1])/s[1]]),c,s,area:A,fill:A/(s[0]*s[1]),nb,raw:P,pattern:PATTERNS.length});});
  PATTERNS.push({kind,first,n:cells.length});}
{const r=rng(77);
 for(let v=0;v<3;v++){const S=[];for(let i=0;i<6;i++)S.push([(i%3-1)*.33+r.r(-.13,.13),((i/3|0)-.5)*.5+r.r(-.17,.17)]);pattern('plate',S);}
 for(let v=0;v<2;v++)pattern('strip',[[-.34,r.r(-.4,.4)],[r.r(-.08,.08),r.r(-.5,.5)],[.34,r.r(-.4,.4)]]);
 {const S=[];for(let i=0;i<8;i++){const a=i*.785+r.r(-.2,.2),d=r.r(.18,.42);S.push([Math.cos(a)*d,Math.sin(a)*d]);}pattern('glass',S);}}
const OF={};PATTERNS.forEach((p,i)=>(OF[p.kind]=OF[p.kind]||[]).push(i));
const SHRINK=.88; // the box a shard collides with is a little smaller than the one it is drawn in: its corners are cut off

// ---------- small maths on plain arrays ----------
function qmul(a,b){return [a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];}
function qmat(x,y,z,w,M,o){const x2=x+x,y2=y+y,z2=z+z,xx=x*x2,xy=x*y2,xz=x*z2,yy=y*y2,yz=y*z2,zz=z*z2,wx=w*x2,wy=w*y2,wz=w*z2; // columns: where the own axes point
  M[o]=1-yy-zz;M[o+1]=xy+wz;M[o+2]=xz-wy;M[o+3]=xy-wz;M[o+4]=1-xx-zz;M[o+5]=yz+wx;M[o+6]=xz+wy;M[o+7]=yz-wx;M[o+8]=1-xx-yy;}
function matq(m){const q=matq0(m),l=1/Math.hypot(q[0],q[1],q[2],q[3]);return [q[0]*l,q[1]*l,q[2]*l,q[3]*l];} // must be of length 1, or touchBoxes takes equal axes for different ones
function matq0(m){const t=m[0]+m[4]+m[8];let s; // same column order
  if(t>0){s=Math.sqrt(t+1)*2;return [(m[5]-m[7])/s,(m[6]-m[2])/s,(m[1]-m[3])/s,s/4];}
  if(m[0]>m[4]&&m[0]>m[8]){s=Math.sqrt(1+m[0]-m[4]-m[8])*2;return [s/4,(m[3]+m[1])/s,(m[6]+m[2])/s,(m[5]-m[7])/s];}
  if(m[4]>m[8]){s=Math.sqrt(1+m[4]-m[0]-m[8])*2;return [(m[3]+m[1])/s,s/4,(m[7]+m[5])/s,(m[6]-m[2])/s];}
  s=Math.sqrt(1+m[8]-m[0]-m[4])*2;return [(m[6]+m[2])/s,(m[7]+m[5])/s,s/4,(m[1]-m[3])/s];}
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>{const l=Math.hypot(a[0],a[1],a[2])||1;return [a[0]/l,a[1]/l,a[2]/l];};

function BreakKit(opt){
opt=opt||{};
const T=Object.assign({},TABLE,opt.table);T.materials=Object.assign({},TABLE.materials,(opt.table||{}).materials);
const M=MATS.map(k=>T.materials[k]),dt=T.step,g0=T.ground,P=T.pieces,NB=P*4,R=rng(opt.seed===undefined?1:opt.seed);
// pieces
const pn={n:0},F64=n=>new Float64Array(n),I32=n=>new Int32Array(n);
const body=I32(P).fill(-1),nextP=I32(P),L=F64(P*7),L0=F64(P*3),Q0=F64(P*4),H=F64(P*3),W=F64(P*12),BB=F64(P*6),mass=F64(P),cap=F64(P),U=F64(P*6),U0=F64(P*6),FL=F64(P*6);
const mat=new Uint8Array(P),shape=new Uint8Array(P),gen=new Uint8Array(P),skin=new Int8Array(P),anchored=new Uint8Array(P),owner=new Int16Array(P).fill(-1),turned=new Uint8Array(P),stamp=I32(P),label=I32(P),info=new Array(P).fill(null),fixedP=new Uint8Array(P);
const bondHead=I32(P).fill(-1);
// bonds: BK is what the load solver reads all the time (la, lb, k, kr*3), BS the rest (normal, edge, d1, d2, area, pull, shear, press)
const bA=I32(NB),bB=I32(NB),bN=I32(NB*2),BK=F64(NB*10),BS=F64(NB*12),K0=F64(NB*4),dmg=F64(NB),thin=F64(NB).fill(1),told=new Uint8Array(NB),noise=F64(NB);let nb=0;
// load solver, one 6-tuple per piece
const cgR=F64(P*6),cgP=F64(P*6),cgQ=F64(P*6),cgD=F64(P*6),live=F64(P*6);
// bodies: 0 is "nothing that moves". state: 0 standing, 1 moving, 2 asleep, 3 pushed from outside, -1 gone
const BX=F64(P*3),BQ=F64(P*4),V=F64(P*6),IM=F64(P),II=F64(P*6),IW=F64(P*6),st=new Int8Array(P).fill(-1),headP=I32(P).fill(-1),cnt=I32(P),calmT=F64(P),since=F64(P),lift=F64(P),touch=new Uint8Array(P),lists=new Array(P).fill(null),home=new Int16Array(P).fill(-1),bdirty=new Uint8Array(P),lost=new Uint8Array(P),woke=new Uint8Array(P),SP=F64(P*3);
const freeB=[];let nBody=1;st[0]=0;
let act=I32(P),nAct=0;
const structs=[],pushers=[],events=[];
const w={T,time:0,steps:0,stats:{moving:0,movingBodies:0,standing:0,asleep:0,alive:0,contacts:0,shards:0,broken:0,work:0},ms:{load:0,find:0,solve:0,rest:0},structs};
let bigT=0; // when the last large part came down: long after it everything calms sooner
const ageOf=b=>w.time-Math.min(since[b],bigT);
let gridDirty=true,shards=0,quakeQ=null,wasMoving=false,changed=0;const wakeBoxes=[];
const say=(type,pos,o)=>{if(events.length<4000)events.push(Object.assign({type,pos,t:w.time},o));};
const at=p=>[W[p*12],W[p*12+1],W[p*12+2]];

// ---------- making pieces, bonds, bodies ----------
function newPiece(o){if(pn.n>=P-1)return -1;const p=pn.n++,m=typeof o.mat==='number'?o.mat:Math.max(0,MATS.indexOf(o.mat||'concrete')),h=o.half||o.size.map(x=>x/2);
  H.set(h,p*3);L.set(o.pos,p*7);const q=o.quat||[0,0,0,1];L.set(q,p*7+3);L0.set(o.pos,p*3);Q0.set(q,p*4);turned[p]=q[3]<.9999999?1:0;mat[p]=m;shape[p]=o.shape||0;gen[p]=o.gen||0;skin[p]=o.skin||0;anchored[p]=o.anchored?1:0;
  mass[p]=o.mass||8*h[0]*h[1]*h[2]*M[m].density;info[p]=o.info||null;bondHead[p]=-1;changed++;return p;}
function newBody(){if(freeB.length)return freeB.pop();return nBody++;}
function addTo(b,p){body[p]=b;nextP[p]=headP[b];headP[b]=p;cnt[b]++;}
function bond(a,b,o){if(nb>=NB)return -1;const i=nb++,ma=M[mat[a]],mb=M[mat[b]],area=o.area,n=o.n,e=o.e,d1=o.d1,d2=area/Math.max(d1,1e-6),f=o.strength===undefined?1:o.strength,fs=o.stiffness===undefined?1:o.stiffness;
  const La=o.la,Lb=o.lb,E=Math.min(ma.stiff,mb.stiff)*fs,len=Math.max(.15,Math.abs((La[0]-Lb[0])*n[0]+(La[1]-Lb[1])*n[1]+(La[2]-Lb[2])*n[2])),k=E*area/len,e2=cross(n,e);
  bA[i]=a;bB[i]=b;bN[i*2]=bondHead[a];bondHead[a]=i*2;bN[i*2+1]=bondHead[b];bondHead[b]=i*2+1;
  const k1=k*d2*d2/12,k2=k*d1*d1/12,k3=k*.4*(d1*d1+d2*d2)/12;
  K0[i*4]=k;for(let c=0;c<3;c++){BK[i*10+c]=La[c];BK[i*10+3+c]=Lb[c];K0[i*4+1+c]=k1*e[c]*e[c]+k2*e2[c]*e2[c]+k3*n[c]*n[c];BS[i*12+c]=n[c];BS[i*12+3+c]=e[c];}
  BS[i*12+6]=d1;BS[i*12+7]=d2;BS[i*12+8]=area;BS[i*12+9]=Math.min(ma.pull*ma.bend,mb.pull*mb.bend)*f;BS[i*12+10]=Math.min(ma.shear,mb.shear)*f;BS[i*12+11]=Math.min(ma.press,mb.press)*f;
  dmg[i]=0;told[i]=0;noise[i]=.8+.4*R();soften(i);return i;}
function soften(i){const s=dmg[i]>=1?0:1-T.soft*Math.min(1,dmg[i]);for(let c=0;c<4;c++)BK[i*10+6+c]=K0[i*4+c]*s;}
const dead=i=>dmg[i]>=1;
function snap(i){if(dmg[i]>=1)return false;dmg[i]=1;soften(i);w.stats.broken++;const a=bA[i],b=bB[i];cap[a]=-1;cap[b]=-1;bdirty[body[a]]=1;return true;}
// what a piece bears before it is torn out of the others, in N; for a loose one: before it crumbles
function capOf(p){if(cap[p]>=0)return cap[p];const m=M[mat[p]];let c=0,n=0;for(let l=bondHead[p];l>=0;l=bN[l]){const i=l>>1;if(dead(i))continue;n++;const y=Math.abs(BS[i*12+1]);c+=BS[i*12+8]*(y*BS[i*12+11]+(1-y)*BS[i*12+10]);}
  const V3=Math.pow(8*H[p*3]*H[p*3+1]*H[p*3+2],2/3);c=n?Math.min(c*.55,V3*m.press*.5)*(st[body[p]]===1?T.yields:1):V3*m.loose;return cap[p]=c;}

// where the pieces of a body are in the world
function refresh(b,vel){const X=BX[b*3],Y=BX[b*3+1],Z=BX[b*3+2],q=b*4;qmat(BQ[q],BQ[q+1],BQ[q+2],BQ[q+3],RM,0);
  const single=cnt[b]===1&&st[b]!==0;for(let p=headP[b];p>=0;p=nextP[p])place(p,X,Y,Z,single,q);}
const RM=F64(9),RL=F64(9);
function place(p,X,Y,Z,single,q){const o=p*12,l=p*7;
  if(single){W[o]=X;W[o+1]=Y;W[o+2]=Z;for(let c=0;c<9;c++)W[o+3+c]=RM[c];}
  else{const x=L[l],y=L[l+1],z=L[l+2];W[o]=X+RM[0]*x+RM[3]*y+RM[6]*z;W[o+1]=Y+RM[1]*x+RM[4]*y+RM[7]*z;W[o+2]=Z+RM[2]*x+RM[5]*y+RM[8]*z;
    if(!turned[p])for(let c=0;c<9;c++)W[o+3+c]=RM[c];
    else{qmat(L[l+3],L[l+4],L[l+5],L[l+6],RL,0);for(let c=0;c<3;c++){const a=RL[c*3],b=RL[c*3+1],d=RL[c*3+2];W[o+3+c*3]=RM[0]*a+RM[3]*b+RM[6]*d;W[o+4+c*3]=RM[1]*a+RM[4]*b+RM[7]*d;W[o+5+c*3]=RM[2]*a+RM[5]*b+RM[8]*d;}}}
  box(p,0);}
function box(p,m){const o=p*12,h=p*3,b=p*6,hx=H[h],hy=H[h+1],hz=H[h+2];
  const ex=Math.abs(W[o+3])*hx+Math.abs(W[o+6])*hy+Math.abs(W[o+9])*hz+m,ey=Math.abs(W[o+4])*hx+Math.abs(W[o+7])*hy+Math.abs(W[o+10])*hz+m,ez=Math.abs(W[o+5])*hx+Math.abs(W[o+8])*hy+Math.abs(W[o+11])*hz+m;
  BB[b]=W[o]-ex;BB[b+1]=W[o+1]-ey;BB[b+2]=W[o+2]-ez;BB[b+3]=W[o]+ex;BB[b+4]=W[o+1]+ey;BB[b+5]=W[o+2]+ez;}

// a new moving body out of pieces that have lost their hold; 'from' is the body they belonged to
function detach(list,from){const n=list.length;if(n>25&&st[from]===0)bigT=w.time;let m=0,x=0,y=0,z=0;for(const p of list){const o=p*12,k=mass[p];m+=k;x+=W[o]*k;y+=W[o+1]*k;z+=W[o+2]*k;}x/=m;y/=m;z/=m;
  const b=newBody(),f=from*6,rx=x-BX[from*3],ry=y-BX[from*3+1],rz=z-BX[from*3+2];st[b]=1;headP[b]=-1;cnt[b]=0;IM[b]=1/m;calmT[b]=0;since[b]=w.time;touch[b]=0;lists[b]=null;home[b]=home[from];bdirty[b]=0;
  const wx=V[f+3],wy=V[f+4],wz=V[f+5];V[b*6]=V[f]+wy*rz-wz*ry;V[b*6+1]=V[f+1]+wz*rx-wx*rz;V[b*6+2]=V[f+2]+wx*ry-wy*rx;V[b*6+3]=wx;V[b*6+4]=wy;V[b*6+5]=wz;
  if(st[from]===0||st[from]===2)V.fill(0,b*6,b*6+6);
  BX[b*3]=x;BX[b*3+1]=y;BX[b*3+2]=z;
  if(n===1){const p=list[0],q=matq(W.subarray(p*12+3,p*12+12));BQ.set(q,b*4);L.fill(0,p*7,p*7+6);L[p*7+6]=1;turned[p]=0;addTo(b,p);inertia(b);}
  else{BQ.set(BQ.subarray(from*4,from*4+4),b*4);qmat(BQ[b*4],BQ[b*4+1],BQ[b*4+2],BQ[b*4+3],RM,0);
    for(const p of list){const o=p*12,dx=W[o]-x,dy=W[o+1]-y,dz=W[o+2]-z;L[p*7]=RM[0]*dx+RM[1]*dy+RM[2]*dz;L[p*7+1]=RM[3]*dx+RM[4]*dy+RM[5]*dz;L[p*7+2]=RM[6]*dx+RM[7]*dy+RM[8]*dz;addTo(b,p);
      if(st[from]===0)for(let l=bondHead[p];l>=0;l=bN[l]){const i=l>>1;if(thin[i]<1&&!dead(i)){const k=Math.min(1/thin[i],T.tough);thin[i]=1;for(let c=9;c<12;c++)BS[i*12+c]*=k;}}}
    inertia(b);}
  for(const p of list){anchored[p]=0;cap[p]=-1;const o=p*6;U.fill(0,o,o+6);FL.fill(0,o,o+6);live.fill(0,o,o+6);}
  act[nAct++]=b;worldInertia(b);gridDirty=true;return b;}
function inertia(b){let xx=0,yy=0,zz=0,xy=0,xz=0,yz=0;
  if(cnt[b]===1){const p=headP[b],m=mass[p]/3,a=H[p*3]**2,c=H[p*3+1]**2,d=H[p*3+2]**2;II.set([1/(m*(c+d)),1/(m*(a+d)),1/(m*(a+c)),0,0,0],b*6);return;}
  for(let p=headP[b];p>=0;p=nextP[p]){const m=mass[p],x=L[p*7],y=L[p*7+1],z=L[p*7+2],i=m*2/9*(H[p*3]**2+H[p*3+1]**2+H[p*3+2]**2);xx+=m*(y*y+z*z)+i;yy+=m*(x*x+z*z)+i;zz+=m*(x*x+y*y)+i;xy-=m*x*y;xz-=m*x*z;yz-=m*y*z;}
  const A=yy*zz-yz*yz,B=xz*yz-xy*zz,C=xy*yz-xz*yy,D=1/(xx*A+xy*B+xz*C);II.set([A*D,(xx*zz-xz*xz)*D,(xx*yy-xy*xy)*D,B*D,C*D,(xy*xz-xx*yz)*D],b*6);}
function worldInertia(b){const i=b*6;qmat(BQ[b*4],BQ[b*4+1],BQ[b*4+2],BQ[b*4+3],RM,0);const a=II[i],c=II[i+1],d=II[i+2],e=II[i+3],f=II[i+4],g=II[i+5];
  const m0=RM[0]*a+RM[3]*e+RM[6]*f,m1=RM[1]*a+RM[4]*e+RM[7]*f,m2=RM[2]*a+RM[5]*e+RM[8]*f,m3=RM[0]*e+RM[3]*c+RM[6]*g,m4=RM[1]*e+RM[4]*c+RM[7]*g,m5=RM[2]*e+RM[5]*c+RM[8]*g,m6=RM[0]*f+RM[3]*g+RM[6]*d,m7=RM[1]*f+RM[4]*g+RM[7]*d,m8=RM[2]*f+RM[5]*g+RM[8]*d;
  IW[i]=m0*RM[0]+m3*RM[3]+m6*RM[6];IW[i+1]=m1*RM[1]+m4*RM[4]+m7*RM[7];IW[i+2]=m2*RM[2]+m5*RM[5]+m8*RM[8];IW[i+3]=m0*RM[1]+m3*RM[4]+m6*RM[7];IW[i+4]=m0*RM[2]+m3*RM[5]+m6*RM[8];IW[i+5]=m1*RM[2]+m4*RM[5]+m7*RM[8];}
function removePiece(p){const b=body[p];if(b<0)return;for(let l=bondHead[p];l>=0;l=bN[l]){const i=l>>1;if(!dead(i))snap(i);}
  wakeBoxes.push(p);let q=headP[b],pr=-1;while(q!==p){pr=q;q=nextP[q];}if(pr<0)headP[b]=nextP[p];else nextP[pr]=nextP[p];cnt[b]--;body[p]=-1;lost[b]=1;bdirty[b]=1;if(shape[p])shards--;changed++;gridDirty=true;
  if(lists[b])lists[b].stale=true;if(!cnt[b]&&st[b]!==0)gone(b);}
function gone(b){st[b]=-2;headP[b]=-1;cnt[b]=0;lists[b]=null;} // the number is free again after the step
const freed=[];

// after bonds of a body broke: which parts still hold together, which have no way to the ground
const stack=I32(P);let mark=0;
function regroup(b){bdirty[b]=0;if(st[b]<0||headP[b]<0)return;const parts=[];mark++;
  const flood=s=>{let n=0,k=0;const out=[];stack[n++]=s;label[s]=mark;while(k<n){const p=stack[k++];out.push(p);for(let l=bondHead[p];l>=0;l=bN[l]){const i=l>>1;if(dead(i))continue;const q=l&1?bA[i]:bB[i];if(label[q]!==mark){label[q]=mark;stack[n++]=q;}}}return out;};
  if(st[b]===0){let n=0,k=0;for(let p=headP[b];p>=0;p=nextP[p])if(anchored[p]){label[p]=mark;stack[n++]=p;}
    while(k<n){const p=stack[k++];for(let l=bondHead[p];l>=0;l=bN[l]){const i=l>>1;if(dead(i))continue;const q=l&1?bA[i]:bB[i];if(label[q]!==mark){label[q]=mark;stack[n++]=q;}}}
    const keep=mark;for(let p=headP[b];p>=0;p=nextP[p])if(label[p]!==keep)parts.push(-1-p);
    if(parts.length){const gone=parts.map(x=>-1-x);parts.length=0;relist(b,keep);mark++;for(const p of gone)if(label[p]!==mark)parts.push(flood(p));}
    if(lists[b])lists[b].stale=true;}
  else{for(let p=headP[b];p>=0;p=nextP[p])if(label[p]!==mark)parts.push(flood(p));
    if(parts.length<2&&!lost[b]){if(lists[b])lists[b].stale=true;return;}lost[b]=0;
    if(st[b]===2)wake(b);
    // the body itself ends; every part becomes a new one, the biggest too: its middle has moved
    headP[b]=-1;cnt[b]=0;}
  parts.sort((a,c)=>c.length-a.length||a[0]-c[0]);
  for(const f of parts){for(const p of f)if(st[b]===0)wakeBoxes.push(p);const n=detach(f,b);if(st[b]===0&&f.length>40)say('fall',[BX[n*3],BX[n*3+1],BX[n*3+2]],{mass:1/IM[n],pieces:f.length,of:home[b]});}
  if(st[b]!==0)gone(b);}
function relist(b,keep){let h=-1,n=0,last=-1;for(let p=headP[b];p>=0;){const q=nextP[p];if(label[p]===keep){if(last<0)h=p;else nextP[last]=p;last=p;n++;}p=q;}if(last>=0)nextP[last]=-1;headP[b]=h;cnt[b]=n;}
function wake(b){if(st[b]!==2)return;woke[b]=1;SP.set(BX.subarray(b*3,b*3+3),b*3);st[b]=1;calmT[b]=0;act[nAct++]=b;gridDirty=true;}

/* ---------- breaking a piece into shards. hold: the shards stay in place and keep their neighbours (torn edges of a hole); else they fly on their own */
function shatter(p,hold,spread){const m=M[mat[p]],b=body[p];if(b<0)return null;const h=[H[p*3],H[p*3+1],H[p*3+2]];let t=0;for(let c=1;c<3;c++)if(h[c]<h[t])t=c;if(shape[p])t=2;let u=(t+1)%3,v=(t+2)%3;if(h[u]<h[v]){const s=u;u=v;v=s;}
  if(shape[p]){h[0]/=SHRINK;h[1]/=SHRINK;}
  const vol=8*h[0]*h[1]*h[2];if(!m.brittle||vol<(m.brittle>1?.02:.035)||shards>T.shards||pn.n>P-64){return null;}
  const kind=m.brittle>1?'glass':h[u]>2.1*h[v]?'strip':'plate',pt=PATTERNS[OF[kind][R()*OF[kind].length|0]],kids=[],o=p*12,flip=R()<.5?-1:1;
  // own axes of a shard: x long, y across, z thick
  const eu=[W[o+3+u*3]*flip,W[o+4+u*3]*flip,W[o+5+u*3]*flip],ev=[W[o+3+v*3],W[o+4+v*3],W[o+5+v*3]],ez=cross(eu,ev),sgn=ez[0]*W[o+3+t*3]+ez[1]*W[o+4+t*3]+ez[2]*W[o+5+t*3]>0?1:-1;
  const lu=[0,0,0],lv=[0,0,0];lu[u]=flip;lv[v]=1;const lz=cross(lu,lv),lq=qmul([L[p*7+3],L[p*7+4],L[p*7+5],L[p*7+6]],matq([...lu,...lv,...lz])),q0=qmul([Q0[p*4],Q0[p*4+1],Q0[p*4+2],Q0[p*4+3]],matq([...lu,...lv,...lz]));
  const single=cnt[b]===1&&st[b]!==0;qmat(L[p*7+3],L[p*7+4],L[p*7+5],L[p*7+6],RL,0);const Lm=Array.from(RL);
  let all=0;for(let i=0;i<pt.n;i++)all+=SHAPES[pt.first+i].area;
  const wq=matq([...eu,...ev,...ez]),vb=b*6,made=[];
  for(let i=0;i<pt.n;i++){const S=SHAPES[pt.first+i],du=S.c[0]*2*h[u],dv=S.c[1]*2*h[v],half=[S.s[0]*h[u]*SHRINK,S.s[1]*h[v]*SHRINK,h[t]];
    const a=[0,0,0];a[u]=du*flip;a[v]=dv;const off=[Lm[0]*a[0]+Lm[3]*a[1]+Lm[6]*a[2],Lm[1]*a[0]+Lm[4]*a[1]+Lm[7]*a[2],Lm[2]*a[0]+Lm[5]*a[1]+Lm[8]*a[2]];
    const c=newPiece({pos:[L[p*7]+off[0],L[p*7+1]+off[1],L[p*7+2]+off[2]],half,mat:mat[p],quat:lq,shape:pt.first+i,gen:gen[p]+1,skin:skin[p]*sgn,mass:mass[p]*S.area/all,info:info[p]});if(c<0)break;
    owner[c]=owner[p];shards++;cap[c]=-1;const k=c*12;W[k]=W[o]+eu[0]*du+ev[0]*dv;W[k+1]=W[o+1]+eu[1]*du+ev[1]*dv;W[k+2]=W[o+2]+eu[2]*du+ev[2]*dv;W.set([...eu,...ev,...ez],k+3);
    made.push({c,off,du,dv});kids.push(c);}
  if(hold&&!single){for(const {c,off} of made){for(let j=0;j<3;j++)L0[c*3+j]=L0[p*3+j]+off[j];Q0.set(q0,c*4);
      for(const X of [U,U0]){const s=p*6,d=c*6;X[d]=X[s]+X[s+4]*off[2]-X[s+5]*off[1];X[d+1]=X[s+1]+X[s+5]*off[0]-X[s+3]*off[2];X[d+2]=X[s+2]+X[s+3]*off[1]-X[s+4]*off[0];X[d+3]=X[s+3];X[d+4]=X[s+4];X[d+5]=X[s+5];}
      anchored[c]=anchored[p];addTo(b,c);box(c,0);}
    const tax=[Lm[t*3],Lm[t*3+1],Lm[t*3+2]],T2=2*h[t];
    // inside: along the broken lines, weaker than whole material
    for(let i=0;i<made.length;i++)for(const e of SHAPES[pt.first+i].nb){const A=made[i],B=made[e.j];if(!B)continue;const x=e.x*2*h[u],y=e.y*2*h[v],ex=e.dx*2*h[u],ey=e.dy*2*h[v],len=Math.hypot(ex,ey);if(len<.04)continue;
      const f=(a,c)=>{const q=[0,0,0];q[u]=a*flip;q[v]=c;return [Lm[0]*q[0]+Lm[3]*q[1]+Lm[6]*q[2],Lm[1]*q[0]+Lm[4]*q[1]+Lm[7]*q[2],Lm[2]*q[0]+Lm[5]*q[1]+Lm[8]*q[2]];};
      const ed=unit(f(ex,ey)),n=cross(ed,tax),dA=f(x-A.du,y-A.dv),dB=f(x-B.du,y-B.dv);if((A.off[0]-B.off[0])*n[0]+(A.off[1]-B.off[1])*n[1]+(A.off[2]-B.off[2])*n[2]>0)n.forEach((q,j)=>n[j]=-q);
      bond(A.c,B.c,{la:dA,lb:dB,n,e:ed,d1:len,area:len*T2,strength:.55});}
    // outside: every old bond goes, in four parts, to the shards that lie next to it
    const old=[];for(let l=bondHead[p];l>=0;l=bN[l])if(!dead(l>>1))old.push(l);
    for(const l of old){const i=l>>1,side=l&1,other=side?bA[i]:bB[i],my=[0,1,2].map(j=>BK[i*10+(side?3:0)+j]),his=[0,1,2].map(j=>BK[i*10+(side?0:3)+j]),e=[BS[i*12+3],BS[i*12+4],BS[i*12+5]],n=[BS[i*12],BS[i*12+1],BS[i*12+2]],d1=BS[i*12+6],d2=BS[i*12+7],e2=cross(n,e),big=d1>=d2?e:e2,D=Math.max(d1,d2),got=new Map();
      for(let s=0;s<4;s++){const q=(s-1.5)/4*D,pt2=[my[0]+big[0]*q,my[1]+big[1]*q,my[2]+big[2]*q];let bi=null,bd=1e9;for(const k of made){const c=k.c,dx=pt2[0]-k.off[0],dy=pt2[1]-k.off[1],dz=pt2[2]-k.off[2];
          const a=Math.abs(dx*Lm[u*3]+dy*Lm[u*3+1]+dz*Lm[u*3+2])-H[c*3],y=Math.abs(dx*Lm[v*3]+dy*Lm[v*3+1]+dz*Lm[v*3+2])-H[c*3+1],d=Math.max(a,0)+Math.max(y,0)+.02*Math.max(a,y);if(d<bd){bd=d;bi=k;}}
        const o2=got.get(bi)||{n:0,q:0};o2.n++;o2.q+=q;got.set(bi,o2);}
      for(const [k,g] of got){const q=g.q/g.n,mine=[0,1,2].map(j=>my[j]+big[j]*q-k.off[j]),its=[0,1,2].map(j=>his[j]+big[j]*q),x=side?bond(other,k.c,{la:its,lb:mine,n,e:big,d1:D*g.n/4,area:BS[i*12+8]*g.n/4}):bond(k.c,other,{la:mine,lb:its,n,e:big,d1:D*g.n/4,area:BS[i*12+8]*g.n/4});
        if(x>=0){const r=K0[i*4]*g.n/4/K0[x*4];for(let c=0;c<4;c++)K0[x*4+c]*=r;for(let c=9;c<12;c++)BS[x*12+c]=BS[i*12+c];dmg[x]=Math.min(.9,dmg[i]);soften(x);}}}
    if(lists[b])lists[b].stale=true;removeQuiet(p);bdirty[b]=1;}
  else{const wx=V[vb+3],wy=V[vb+4],wz=V[vb+5],mv=st[b]===1,X=[BX[b*3],BX[b*3+1],BX[b*3+2]];removePiece(p);
    for(const {c} of made){const k=c*12,n=newBody(),rx=W[k]-X[0],ry=W[k+1]-X[1],rz=W[k+2]-X[2];st[n]=1;headP[n]=-1;cnt[n]=0;IM[n]=1/mass[c];calmT[n]=0;since[n]=w.time;touch[n]=0;lists[n]=null;home[n]=home[b];bdirty[n]=0;
      if(mv){V[n*6]=V[vb]+wy*rz-wz*ry;V[n*6+1]=V[vb+1]+wz*rx-wx*rz;V[n*6+2]=V[vb+2]+wx*ry-wy*rx;V[n*6+3]=wx;V[n*6+4]=wy;V[n*6+5]=wz;}else V.fill(0,n*6,n*6+6);
      if(spread)for(let j=0;j<6;j++)V[n*6+j]+=(R()-.5)*spread*(j>2?2:1);
      BX[n*3]=W[k];BX[n*3+1]=W[k+1];BX[n*3+2]=W[k+2];BQ.set(wq,n*4);L.set([0,0,0,0,0,0,1],c*7);turned[c]=0;addTo(n,c);inertia(n);worldInertia(n);box(c,0);act[nAct++]=n;}}
  return kids;}
function removeQuiet(p){const b=body[p];for(let l=bondHead[p];l>=0;l=bN[l]){const i=l>>1;if(!dead(i)){dmg[i]=1;soften(i);const q=l&1?bA[i]:bB[i];cap[q]=-1;}}let q=headP[b],pr=-1;while(q!==p){pr=q;q=nextP[q];}if(pr<0)headP[b]=nextP[p];else nextP[pr]=nextP[p];cnt[b]--;body[p]=-1;if(shape[p])shards--;changed++;gridDirty=true;}
function outward(p){const s=owner[p]>=0?structs[owner[p]]:null;if(!s)return [0,1,0];const x=W[p*12]-s.at[0],z=W[p*12+2]-s.at[2],l=Math.hypot(x,z)||1;return [x/l,.12,z/l];}
function crumble(p){const m=M[mat[p]],v=8*H[p*3]*H[p*3+1]*H[p*3+2];say('dust',at(p),{amount:v*m.dust,dir:outward(p),mat:MATS[mat[p]],size:Math.cbrt(v)});removePiece(p);}

/* ---------- load. Every bond is a spring between two pieces; the solver looks for the small shifts at which all springs carry the weight (conjugate gradients).
   It goes on where it stopped, a few rounds each step. What it finds is also what one sees: the building sags. */
function listOf(b){let l=lists[b];if(l&&!l.stale)return l;const old=l;l=lists[b]={nodes:null,bonds:null,stale:false,fresh:true,rr:0,ff:1,loaded:old?old.loaded:[],sum:0,ratio:0,busy:240,moved:true,rho:1};
  const N=I32(cnt[b]);let n=0;for(let p=headP[b];p>=0;p=nextP[p])N[n++]=p;N.sort();const B=[];for(let i=0;i<n;i++)for(let k=bondHead[N[i]];k>=0;k=bN[k])if(!(k&1)&&!dead(k>>1))B.push(k>>1);l.nodes=N;l.bonds=Int32Array.from(B);return l;}
function mulK(l,X,Y){const N=l.nodes,B=l.bonds,n=N.length,m=B.length;for(let i=0;i<n;i++){const o=N[i]*6;Y[o]=0;Y[o+1]=0;Y[o+2]=0;Y[o+3]=0;Y[o+4]=0;Y[o+5]=0;}
  for(let j=0;j<m;j++){const i=B[j],a=bA[i]*6,b=bB[i]*6,c=i*10,ax=BK[c],ay=BK[c+1],az=BK[c+2],bx=BK[c+3],by=BK[c+4],bz=BK[c+5],k=BK[c+6];
    const r0=X[a+3],r1=X[a+4],r2=X[a+5],s0=X[b+3],s1=X[b+4],s2=X[b+5];
    const fx=k*(X[b]+s1*bz-s2*by-X[a]-r1*az+r2*ay),fy=k*(X[b+1]+s2*bx-s0*bz-X[a+1]-r2*ax+r0*az),fz=k*(X[b+2]+s0*by-s1*bx-X[a+2]-r0*ay+r1*ax);
    const mx=BK[c+7]*(s0-r0),my=BK[c+8]*(s1-r1),mz=BK[c+9]*(s2-r2);
    Y[a]-=fx;Y[a+1]-=fy;Y[a+2]-=fz;Y[a+3]-=ay*fz-az*fy+mx;Y[a+4]-=az*fx-ax*fz+my;Y[a+5]-=ax*fy-ay*fx+mz;
    Y[b]+=fx;Y[b+1]+=fy;Y[b+2]+=fz;Y[b+3]+=by*fz-bz*fy+mx;Y[b+4]+=bz*fx-bx*fz+my;Y[b+5]+=bx*fy-by*fx+mz;}
  if(l.still)for(let i=0;i<l.still.length;i++){const o=l.still[i]*6;for(let c=0;c<6;c++)Y[o+c]=0;}}
function startCG(l,X,Fo){const N=l.nodes,B=l.bonds,all=l.fresh||l.still===null;if(all)for(let i=0;i<N.length;i++){const o=N[i]*6;for(let c=0;c<6;c++)cgD[o+c]=1e-3;}
  if(all)for(let j=0;j<B.length;j++){const i=B[j],a=bA[i]*6,b=bB[i]*6,c=i*10,k=BK[c+6];for(let s=0;s<2;s++){const o=s?b:a,x=BK[c+s*3],y=BK[c+s*3+1],z=BK[c+s*3+2];cgD[o]+=k;cgD[o+1]+=k;cgD[o+2]+=k;cgD[o+3]+=k*(y*y+z*z)+BK[c+7];cgD[o+4]+=k*(x*x+z*z)+BK[c+8];cgD[o+5]+=k*(x*x+y*y)+BK[c+9];}}
  mulK(l,X,cgQ);let rr=0,ff=1e-9;for(let i=0;i<N.length;i++){const o=N[i]*6,s=anchored[N[i]]&&l.still;for(let c=0;c<6;c++){const d=all?cgD[o+c]=1/cgD[o+c]:cgD[o+c];const f=s?0:Fo[o+c],r=s?0:f-cgQ[o+c];cgR[o+c]=r;const z=r*d;cgP[o+c]=z;rr+=r*z;ff+=f*f*d;}}
  l.rr=rr;l.ff=ff;l.fresh=false;}
function along(N,c,X,a){let rr=0,r=0;for(let i=0;i<c;i++){const o=N[i]*6;X[o]+=a*cgP[o];r=cgR[o]-a*cgQ[o];cgR[o]=r;rr+=r*r*cgD[o];X[o+1]+=a*cgP[o+1];r=cgR[o+1]-a*cgQ[o+1];cgR[o+1]=r;rr+=r*r*cgD[o+1];X[o+2]+=a*cgP[o+2];r=cgR[o+2]-a*cgQ[o+2];cgR[o+2]=r;rr+=r*r*cgD[o+2];X[o+3]+=a*cgP[o+3];r=cgR[o+3]-a*cgQ[o+3];cgR[o+3]=r;rr+=r*r*cgD[o+3];X[o+4]+=a*cgP[o+4];r=cgR[o+4]-a*cgQ[o+4];cgR[o+4]=r;rr+=r*r*cgD[o+4];X[o+5]+=a*cgP[o+5];r=cgR[o+5]-a*cgQ[o+5];cgR[o+5]=r;rr+=r*r*cgD[o+5];}return rr;}
function next6(N,c,be){for(let i=0;i<c;i++){const o=N[i]*6;cgP[o]=cgR[o]*cgD[o]+be*cgP[o];cgP[o+1]=cgR[o+1]*cgD[o+1]+be*cgP[o+1];cgP[o+2]=cgR[o+2]*cgD[o+2]+be*cgP[o+2];cgP[o+3]=cgR[o+3]*cgD[o+3]+be*cgP[o+3];cgP[o+4]=cgR[o+4]*cgD[o+4]+be*cgP[o+4];cgP[o+5]=cgR[o+5]*cgD[o+5]+be*cgP[o+5];}}
function runCG(l,X,n){const N=l.nodes,c=N.length;let k=0;for(;k<n&&l.rr>1e-9*l.ff;k++){mulK(l,cgP,cgQ);let pq=0;for(let i=0;i<c;i++){const o=N[i]*6;pq+=cgP[o]*cgQ[o]+cgP[o+1]*cgQ[o+1]+cgP[o+2]*cgQ[o+2]+cgP[o+3]*cgQ[o+3]+cgP[o+4]*cgQ[o+4]+cgP[o+5]*cgQ[o+5];}
    if(!(pq>0))break;const a=l.rr/pq,rr=along(N,c,X,a),be=rr/l.rr;l.rr=rr;next6(N,c,be);}
  w.stats.work+=k*l.bonds.length;return k;}
// how much of its strength a bond uses. Pull and pressure with bending at the edges, and shear
let rMode=0;
function ratio(i,X){const a=bA[i]*6,b=bB[i]*6,c=i*10,s=i*12,ax=BK[c],ay=BK[c+1],az=BK[c+2],bx=BK[c+3],by=BK[c+4],bz=BK[c+5],k=BK[c+6],r0=X[a+3],r1=X[a+4],r2=X[a+5],s0=X[b+3],s1=X[b+4],s2=X[b+5];
  const fx=k*(X[b]+s1*bz-s2*by-X[a]-r1*az+r2*ay),fy=k*(X[b+1]+s2*bx-s0*bz-X[a+1]-r2*ax+r0*az),fz=k*(X[b+2]+s0*by-s1*bx-X[a+2]-r0*ay+r1*ax),mx=BK[c+7]*(s0-r0),my=BK[c+8]*(s1-r1),mz=BK[c+9]*(s2-r2);
  const nx=BS[s],ny=BS[s+1],nz=BS[s+2],ex=BS[s+3],ey=BS[s+4],ez=BS[s+5],A=BS[s+8],n=fx*nx+fy*ny+fz*nz,q=Math.sqrt(Math.max(0,fx*fx+fy*fy+fz*fz-n*n)),m1=mx*ex+my*ey+mz*ez,m3=mx*nx+my*ny+mz*nz,m2=Math.sqrt(Math.max(0,mx*mx+my*my+mz*mz-m1*m1-m3*m3));
  const e=6*(Math.abs(m1)/BS[s+7]+m2/BS[s+6])/A,t=(n/A+e)/BS[s+9],pr=(e*.5-n/A)/BS[s+11],sh=(q+2*Math.abs(m3)/(BS[s+6]+BS[s+7]))/A/BS[s+10];
  if(t>pr&&t>sh){rMode=1;return t;}if(pr>sh){rMode=3;return pr;}rMode=2;return sh;}
function weight(b,l){const N=l.nodes,qs=quakeNow(b),q=b*4;qmat(BQ[q],BQ[q+1],BQ[q+2],BQ[q+3],RM,0);const g=T.gravity;
  for(let i=0;i<N.length;i++){const p=N[i],o=p*6,m=mass[p];let fx=live[o],fy=live[o+1]-m*g,fz=live[o+2];if(qs){const h=1+Math.max(0,W[p*12+1])*.06;fx+=m*qs[0]*h;fz+=m*qs[1]*h;}
    FL[o]=RM[0]*fx+RM[1]*fy+RM[2]*fz;FL[o+1]=RM[3]*fx+RM[4]*fy+RM[5]*fz;FL[o+2]=RM[6]*fx+RM[7]*fy+RM[8]*fz;const a=live[o+3],c=live[o+4],d=live[o+5];FL[o+3]=RM[0]*a+RM[1]*c+RM[2]*d;FL[o+4]=RM[3]*a+RM[4]*c+RM[5]*d;FL[o+5]=RM[6]*a+RM[7]*c+RM[8]*d;}}
function stand(b){const l=listOf(b);l.still=[];for(const p of l.nodes)if(anchored[p])l.still.push(p);return l;}
function judge(b,l){const B=l.bonds,step=dt*T.every;let top=0,any=false,snaps=0;const from=Math.max(1.02,Math.min(3,l.ratio*.62));const settledIn=l.rr<.02*l.ff*(l.nodes.length>400?.1:.4);
  for(let j=0;j<B.length;j++){const i=B[j];if(dead(i))continue;const s=ratio(i,U)*Math.sqrt(noise[i])/(1-T.tired*dmg[i]);if(s>top)top=s;if(s<=from)continue;
    let d=step*T.creep*(s-1);if(s>T.fast&&settledIn)d+=step*14;else d=Math.min(d,step*7);if(!settledIn)d*=.35;{const o=bA[i]*6;d*=1+T.lean*Math.min(.3,Math.abs(U[o]-U0[o])+Math.abs(U[o+1]-U0[o+1])+Math.abs(U[o+2]-U0[o+2]));}const was=dmg[i],now=was+d*noise[i];any=true;
    if(!told[i]&&now>.3){told[i]=1;const a=bA[i]*12,c=bB[i]*12;say('groan',[(W[a]+W[c])/2,(W[a+1]+W[c+1])/2,(W[a+2]+W[c+2])/2],{load:s,mass:mass[bA[i]]+mass[bB[i]]});}
    if(now>=1){if(snaps<T.snaps||s>8&&snaps<30){const mode=ratio(i,U)&&rMode,a=bA[i],c=bB[i];snap(i);snaps++;const pa=a*12,pc=c*12;say('snap',[(W[pa]+W[pc])/2,(W[pa+1]+W[pc+1])/2,(W[pa+2]+W[pc+2])/2],{force:s,mode:['','pull','shear','press'][mode]});
        if(mode>1&&BS[i*12+8]<.7&&Math.abs(BS[i*12+1])>.5)crushList.push(M[mat[a]].press*vol(a)<=M[mat[c]].press*vol(c)?a:c);}}
    else{dmg[i]=now;soften(i);}}
  snaps+=letGo(b,l);l.ratio=top;if(any){l.fresh=true;l.busy=180;}return snaps;}
/* what has sagged too far is held by nothing any more: it tears off along the line where the sagging begins and goes as one part */
function letGo(b,l){const N=l.nodes;let far=0;for(let i=0;i<N.length;i++){const o=N[i]*6,d=U0[o+1]-U[o+1];if(d>far&&mat[N[i]]!==GLASS)far=d;}l.sag=far;if(far<T.tear||l.rr>(far>T.tear*1.6?.4:.02)*l.ff)return 0;
  mark++;let n=0;for(let i=0;i<N.length;i++){const o=N[i]*6,d=U0[o+1]-U[o+1];if(d>far*.42&&!anchored[N[i]]){label[N[i]]=mark;n++;}}if(n<3)return 0;let k=0;const B=l.bonds,m=mark;
  for(let j=0;j<B.length;j++){const i=B[j];if(dead(i))continue;const x=label[bA[i]]===m,y=label[bB[i]]===m;if(x!==y){snap(i);k++;if(k%7===1){const a=bA[i]*12;say('snap',[W[a],W[a+1],W[a+2]],{force:2,mode:'tear'});}}else if(x&&dmg[i]>.3){dmg[i]=.3;soften(i);}}
  return k;}
const GLASS=MATS.indexOf('glass');
const vol=p=>H[p*3]*H[p*3+1]*H[p*3+2],crushList=[];
// standing pieces follow the shifts the solver has found, softly
function follow(b,l){let far=0;const N=l.nodes;for(let i=0;i<N.length;i++){const p=N[i],o=p*6,k=p*7,e=p*3;let d=0;for(let c=0;c<3;c++){const g=L0[e+c]+U[o+c]-U0[o+c],x=(g-L[k+c])*.5;L[k+c]+=x;d+=Math.abs(x);}
    const rx=Math.max(-.2,Math.min(.2,U[o+3]-U0[o+3])),ry=Math.max(-.2,Math.min(.2,U[o+4]-U0[o+4])),rz=Math.max(-.2,Math.min(.2,U[o+5]-U0[o+5]));
    if(d>2e-5||Math.abs(rx)+Math.abs(ry)+Math.abs(rz)>1e-5){far=Math.max(far,d);const f=p*4,q=qmul([rx/2,ry/2,rz/2,1],[Q0[f],Q0[f+1],Q0[f+2],Q0[f+3]]),n=1/Math.hypot(q[0],q[1],q[2],q[3]);for(let c=0;c<4;c++)L[k+3+c]+=(q[c]*n-L[k+3+c])*.5;turned[p]=1;}}
  if(far>1e-5){refresh(b);if(far>2e-4)gridDirty=true;changed++;}l.far=far;}
function quakeNow(b){if(!quakeQ)return null;const q=quakeQ,t=w.time-q.t0;if(t>q.seconds)return null;const e=Math.min(1,t*2,(q.seconds-t)*1.5),s=structs[home[b]],f=2*Math.PI*q.hertz*t+(home[b]||0)*.9;void s;return [Math.sin(f)*q.strength*e,Math.sin(f*.77+1)*q.strength*.6*e];}
function carry(){let n=0;for(const s of structs){const b=s.body;if(st[b]===0&&cnt[b])n++;}if(!n)return;
  let budget=w.stats.moving>350?T.work:T.workCalm;const busy=[];
  for(const s of structs){const b=s.body;if(st[b]!==0||!cnt[b])continue;const l=stand(b);if(l.loaded.length)l.busy=Math.max(l.busy,30);if(quakeQ)l.busy=Math.max(l.busy,60);if(l.busy>0)busy.push([b,l]);}
  let sum=0;for(const [,l] of busy)sum+=l.bonds.length;if(!sum)return;
  for(const [b,l] of busy){l.busy--;const tick=(w.steps+b)%T.every===0;
    if(tick||l.fresh){if(l.loaded.length||quakeQ||l.fresh){weight(b,l);startCG(l,U,FL);}}
    const n=Math.max(2,Math.min(60,Math.floor(budget/sum)));runCG(l,U,n);
    if(tick){if(judge(b,l))bdirty[b]=1;if(l.rr>1e-5*l.ff)l.busy=Math.max(l.busy,30);
      // forces from outside fade: they are put in again as long as something lies there
      const keep=[];for(const p of l.loaded){const o=p*6;let s=0;for(let c=0;c<6;c++){live[o+c]*=.5;s+=Math.abs(live[o+c]);}if(s>200&&body[p]===b)keep.push(p);else live.fill(0,o,o+6);}l.loaded=keep;}
    if(w.steps&1)follow(b,l);}}
// a flying or lying body that was hit: does it break? The forces of the blow against its own inertia
function impact(b,limit){const l=listOf(b);l.still=null;const N=l.nodes,q=b*4;let fx=0,fy=0,fz=0,tx=0,ty=0,tz=0;const X=BX[b*3],Y=BX[b*3+1],Z=BX[b*3+2],i6=b*6;
  for(const p of N){const o=p*6,k=p*12;fx+=live[o];fy+=live[o+1];fz+=live[o+2];const rx=W[k]-X,ry=W[k+1]-Y,rz=W[k+2]-Z;tx+=live[o+3]+ry*live[o+2]-rz*live[o+1];ty+=live[o+4]+rz*live[o]-rx*live[o+2];tz+=live[o+5]+rx*live[o+1]-ry*live[o];}
  const ax=fx*IM[b],ay=fy*IM[b],az=fz*IM[b],bx=IW[i6]*tx+IW[i6+3]*ty+IW[i6+4]*tz,by=IW[i6+3]*tx+IW[i6+1]*ty+IW[i6+5]*tz,bz=IW[i6+4]*tx+IW[i6+5]*ty+IW[i6+2]*tz;
  qmat(BQ[q],BQ[q+1],BQ[q+2],BQ[q+3],RM,0);
  for(const p of N){const o=p*6,k=p*12,m=mass[p],rx=W[k]-X,ry=W[k+1]-Y,rz=W[k+2]-Z,i=m*2/9*(H[p*3]**2+H[p*3+1]**2+H[p*3+2]**2);const a=live[o]-m*(ax+by*rz-bz*ry),c=live[o+1]-m*(ay+bz*rx-bx*rz),d=live[o+2]-m*(az+bx*ry-by*rx),e=live[o+3]-i*bx,f=live[o+4]-i*by,g=live[o+5]-i*bz;
    FL[o]=RM[0]*a+RM[1]*c+RM[2]*d;FL[o+1]=RM[3]*a+RM[4]*c+RM[5]*d;FL[o+2]=RM[6]*a+RM[7]*c+RM[8]*d;FL[o+3]=RM[0]*e+RM[1]*f+RM[2]*g;FL[o+4]=RM[3]*e+RM[4]*f+RM[5]*g;FL[o+5]=RM[6]*e+RM[7]*f+RM[8]*g;for(let c2=0;c2<6;c2++)U[o+c2]=0;}
  startCG(l,U,FL);runCG(l,U,Math.min(limit,4+2*Math.ceil(Math.sqrt(N.length))));l.fresh=true;const B=l.bonds,over=[];for(let j=0;j<B.length;j++){const s=ratio(B[j],U)*noise[B[j]];if(s>1.15)over.push([s,B[j]]);}
  if(!over.length)return 0;over.sort((a,c)=>c[0]-a[0]||a[1]-c[1]);const max=Math.max(1,Math.ceil(over.length*.12));let n=0;for(const [,i] of over){if(n>=max)break;snap(i);n++;}
  const i=over[0][1],pa=bA[i];if(n>1)say('snap',at(pa),{force:over[0][0],mode:'blow',n});bdirty[b]=1;return n;}

// ---------- finding what touches ----------
const B0=T.bounds,cs=T.cell,gx=Math.ceil((B0[3]-B0[0])/cs),gy=Math.ceil((B0[4]-B0[1])/cs),gz=Math.ceil((B0[5]-B0[2])/cs),GN=gx*gy*gz,cellS=I32(GN).fill(-1),cellM=I32(GN).fill(-1);
let nodN=I32(P*6),nodP=I32(P*6),nodM=I32(P*4),nodQ=I32(P*4),nS=0,nM=0;
const cl=(v,n)=>v<0?0:v>=n?n-1:v|0;
const usedS=I32(P*6),usedM=I32(P*4);
function fillStill(){for(let i=0;i<nS;i++)cellS[usedS[i]]=-1;nS=0;const n=pn.n;for(let p=0;p<n;p++){const b=body[p];if(b<0)continue;const s=st[b];if(s!==0&&s!==2)continue;const o=p*6;
    const x0=cl((BB[o]-B0[0])/cs,gx),x1=cl((BB[o+3]-B0[0])/cs,gx),y0=cl((BB[o+1]-B0[1])/cs,gy),y1=cl((BB[o+4]-B0[1])/cs,gy),z0=cl((BB[o+2]-B0[2])/cs,gz),z1=cl((BB[o+5]-B0[2])/cs,gz);
    for(let y=y0;y<=y1;y++)for(let z=z0;z<=z1;z++)for(let x=x0;x<=x1;x++){if(nS>=nodN.length)return;const c=(y*gz+z)*gx+x;usedS[nS]=c;nodP[nS]=p;nodN[nS]=cellS[c];cellS[c]=nS++;}}gridDirty=false;}
let sid=0;
function near(x0,y0,z0,x1,y1,z1,f){if(gridDirty)fillStill();sid++;const X0=cl((x0-B0[0])/cs,gx),X1=cl((x1-B0[0])/cs,gx),Y0=cl((y0-B0[1])/cs,gy),Y1=cl((y1-B0[1])/cs,gy),Z0=cl((z0-B0[2])/cs,gz),Z1=cl((z1-B0[2])/cs,gz);
  for(let y=Y0;y<=Y1;y++)for(let z=Z0;z<=Z1;z++)for(let x=X0;x<=X1;x++)for(let k=cellS[(y*gz+z)*gx+x];k>=0;k=nodN[k]){const p=nodP[k];if(stamp[p]===sid)continue;stamp[p]=sid;const o=p*6;if(body[p]>=0&&BB[o]<x1&&BB[o+3]>x0&&BB[o+1]<y1&&BB[o+4]>y0&&BB[o+2]<z1&&BB[o+5]>z0)f(p);}}

// contacts: a manifold is up to four points between two pieces with one direction
const MC=30000;let nm=0,nc=0,MI=I32(MC*7),MF=F64(MC*24),CP=F64(MC*4*5),pMI=I32(MC*7),pCP=F64(MC*4*5),pMF=F64(MC*24),pnm=0;
const HS=65536,hash=I32(HS);
const RC=F64(MC*4*18); // rows: ra x n, rb x n, IA.., IB.., 1/eff, bias, push, sum, most, vn0
const Cm=F64(9),Ca=F64(9),tt=F64(3),PX=F64(16*3),PY=F64(16*3),OUT=F64(8*4);let onx=0,ony=0,onz=0;
function touchBoxes(i,j,mg){const a=i*12+3,b=j*12+3,A=i*3,B=j*3,dx=W[j*12]-W[i*12],dy=W[j*12+1]-W[i*12+1],dz=W[j*12+2]-W[i*12+2];
  let best=-1e9,ax=-1,s;
  for(let r=0;r<3;r++){const x=W[a+r*3],y=W[a+r*3+1],z=W[a+r*3+2];tt[r]=dx*x+dy*y+dz*z;let e=H[A+r];for(let c=0;c<3;c++){const v=x*W[b+c*3]+y*W[b+c*3+1]+z*W[b+c*3+2];Cm[r*3+c]=v;const q=v<0?-v:v;Ca[r*3+c]=q+1e-7;e+=q*H[B+c];}
    s=(tt[r]<0?-tt[r]:tt[r])-e;if(s>mg)return 0;if(s>best){best=s;ax=r;}}
  for(let c=0;c<3;c++){const t=tt[0]*Cm[c]+tt[1]*Cm[3+c]+tt[2]*Cm[6+c];s=(t<0?-t:t)-H[B+c]-Ca[c]*H[A]-Ca[3+c]*H[A+1]-Ca[6+c]*H[A+2];if(s>mg)return 0;if(s>best+1e-4){best=s;ax=3+c;}}
  let eb=best+.004+.04*Math.abs(best),ei=-1;
  for(let r=0;r<3;r++){const r1=(r+1)%3,r2=(r+2)%3;for(let c=0;c<3;c++){const v=Cm[r*3+c],l2=1-v*v;if(l2<.02)continue;const c1=(c+1)%3,c2=(c+2)%3,l=1/Math.sqrt(l2);let d=tt[r2]*Cm[r1*3+c]-tt[r1]*Cm[r2*3+c];if(d<0)d=-d;
      s=(d-H[A+r1]*Ca[r2*3+c]-H[A+r2]*Ca[r1*3+c]-H[B+c1]*Ca[r*3+c2]-H[B+c2]*Ca[r*3+c1])*l;if(s>mg)return 0;if(s>eb){eb=s;ei=r*3+c;}}}
  if(ei>=0){const r=ei/3|0,c=ei%3,ux=W[a+r*3],uy=W[a+r*3+1],uz=W[a+r*3+2],vx=W[b+c*3],vy=W[b+c*3+1],vz=W[b+c*3+2];let nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;const l=(nx*dx+ny*dy+nz*dz<0?-1:1)/Math.sqrt(nx*nx+ny*ny+nz*nz);if(!(Math.abs(l)<1e3))return 0;nx*=l;ny*=l;nz*=l;
    let px=W[i*12],py=W[i*12+1],pz=W[i*12+2],qx=W[j*12],qy=W[j*12+1],qz=W[j*12+2];
    for(let k=0;k<3;k++){if(k!==r){const x=W[a+k*3],y=W[a+k*3+1],z=W[a+k*3+2],h=nx*x+ny*y+nz*z>0?H[A+k]:-H[A+k];px+=x*h;py+=y*h;pz+=z*h;}if(k!==c){const x=W[b+k*3],y=W[b+k*3+1],z=W[b+k*3+2],h=nx*x+ny*y+nz*z>0?-H[B+k]:H[B+k];qx+=x*h;qy+=y*h;qz+=z*h;}}
    const uv=ux*vx+uy*vy+uz*vz,wx=qx-px,wy=qy-py,wz=qz-pz,p1=ux*wx+uy*wy+uz*wz,p2=vx*wx+vy*wy+vz*wz,D=1-uv*uv,sa=Math.max(-H[A+r],Math.min(H[A+r],(p1-uv*p2)/D)),sb=Math.max(-H[B+c],Math.min(H[B+c],(uv*p1-p2)/D));
    OUT[0]=(px+ux*sa+qx+vx*sb)/2;OUT[1]=(py+uy*sa+qy+vy*sb)/2;OUT[2]=(pz+uz*sa+qz+vz*sb)/2;OUT[3]=eb;onx=nx;ony=ny;onz=nz;return 1;}
  // face against box: cut the face opposite to the outline of this one
  const flip=ax>2,X=flip?j:i,Y=flip?i:j,k=ax%3,xo=X*12+3,yo=Y*12+3,hX=X*3,hY=Y*3;let sg=flip?-1:1;const nx0=W[xo+k*3],ny0=W[xo+k*3+1],nz0=W[xo+k*3+2],dd=(dx*nx0+dy*ny0+dz*nz0)*sg,f=dd<0?-1:1,nx=nx0*f,ny=ny0*f,nz=nz0*f;
  let m=0,mv=-1;for(let c=0;c<3;c++){const v=Math.abs(nx*W[yo+c*3]+ny*W[yo+c*3+1]+nz*W[yo+c*3+2]);if(v>mv){mv=v;m=c;}}
  const p1=(k+1)%3,p2=(k+2)%3,ux=W[xo+p1*3],uy=W[xo+p1*3+1],uz=W[xo+p1*3+2],vx=W[xo+p2*3],vy=W[xo+p2*3+1],vz=W[xo+p2*3+2],hu=H[hX+p1],hv=H[hX+p2],m1=(m+1)%3,m2=(m+2)%3;
  const sm=nx*W[yo+m*3]+ny*W[yo+m*3+1]+nz*W[yo+m*3+2]>0?-H[hY+m]:H[hY+m],ox=W[Y*12]+W[yo+m*3]*sm-W[X*12],oy=W[Y*12+1]+W[yo+m*3+1]*sm-W[X*12+1],oz=W[Y*12+2]+W[yo+m*3+2]*sm-W[X*12+2];
  const cu=ox*ux+oy*uy+oz*uz,cv=ox*vx+oy*vy+oz*vz,cd=ox*nx+oy*ny+oz*nz-H[hX+k],h1=H[hY+m1],h2=H[hY+m2],ax1=W[yo+m1*3],ay1=W[yo+m1*3+1],az1=W[yo+m1*3+2],ax2=W[yo+m2*3],ay2=W[yo+m2*3+1],az2=W[yo+m2*3+2];
  const u1=(ax1*ux+ay1*uy+az1*uz)*h1,v1=(ax1*vx+ay1*vy+az1*vz)*h1,d1=(ax1*nx+ay1*ny+az1*nz)*h1,u2=(ax2*ux+ay2*uy+az2*uz)*h2,v2=(ax2*vx+ay2*vy+az2*vz)*h2,d2=(ax2*nx+ay2*ny+az2*nz)*h2;
  let S=PX,D=PY,n=4;S[0]=cu-u1-u2;S[1]=cv-v1-v2;S[2]=cd-d1-d2;S[3]=cu+u1-u2;S[4]=cv+v1-v2;S[5]=cd+d1-d2;S[6]=cu+u1+u2;S[7]=cv+v1+v2;S[8]=cd+d1+d2;S[9]=cu-u1+u2;S[10]=cv-v1+v2;S[11]=cd-d1+d2;
  for(let e=0;e<4;e++){const c=e>>1,sgn=e&1?-1:1,lim=c?hv:hu;let q=0,all=true;for(let z=0;z<n;z++)if(S[z*3+c]*sgn>lim){all=false;break;}if(all)continue;
    for(let z=0;z<n;z++){const o=z*3,t=(z+1<n?z+1:0)*3,da=S[o+c]*sgn-lim,db=S[t+c]*sgn-lim;if(da<=0){D[q]=S[o];D[q+1]=S[o+1];D[q+2]=S[o+2];q+=3;}if((da<=0)!==(db<=0)){const r=da/(da-db);D[q]=S[o]+(S[t]-S[o])*r;D[q+1]=S[o+1]+(S[t+1]-S[o+1])*r;D[q+2]=S[o+2]+(S[t+2]-S[o+2])*r;q+=3;}}
    const t=S;S=D;D=t;n=q/3;if(n===0)return 0;if(n>14)n=14;}
  let c=0;for(let z=0;z<n;z++)if(S[z*3+2]<mg){if(c!==z){S[c*3]=S[z*3];S[c*3+1]=S[z*3+1];S[c*3+2]=S[z*3+2];}c++;}n=c;if(!n)return 0;
  if(n>4){let k0=0,k1=0,k2=0,k3=0,a0=-1e9,a1=-1e9,a2=-1e9,a3=-1e9;for(let z=0;z<n;z++){const u=S[z*3],v=S[z*3+1],d=S[z*3+2]*2,p=u+v,q=u-v;if(p-d>a0){a0=p-d;k0=z;}if(-p-d>a1){a1=-p-d;k1=z;}if(q-d>a2){a2=q-d;k2=z;}if(-q-d>a3){a3=-q-d;k3=z;}}
    n=0;const put=z=>{D[n*3]=S[z*3];D[n*3+1]=S[z*3+1];D[n*3+2]=S[z*3+2];n++;};put(k0);if(k1!==k0)put(k1);if(k2!==k0&&k2!==k1)put(k2);if(k3!==k0&&k3!==k1&&k3!==k2)put(k3);S=D;}
  for(let z=0;z<n;z++){const u=S[z*3],v=S[z*3+1],d=S[z*3+2],h=H[hX+k]+d/2;OUT[z*4]=W[X*12]+ux*u+vx*v+nx*h;OUT[z*4+1]=W[X*12+1]+uy*u+vy*v+ny*h;OUT[z*4+2]=W[X*12+2]+uz*u+vz*v+nz*h;OUT[z*4+3]=d;}
  onx=flip?-nx:nx;ony=flip?-ny:ny;onz=flip?-nz:nz;return n;}
function manifold(ba,bb,i,j,n){if(nm>=MC||nc+4>=MC*4)return;const o=nm*7,f=nm*24;MI[o]=ba;MI[o+1]=bb;MI[o+2]=i;MI[o+3]=j;MI[o+4]=nc;MI[o+5]=n;MI[o+6]=0;MF[f]=onx;MF[f+1]=ony;MF[f+2]=onz;
  for(let z=0;z<n;z++){const c=(nc+z)*5;CP[c]=OUT[z*4];CP[c+1]=OUT[z*4+1];CP[c+2]=OUT[z*4+2];CP[c+3]=OUT[z*4+3];CP[c+4]=0;}
  MF[f+20]=0;MF[f+21]=0;MF[f+22]=0;nc+=n;nm++;}
function speed(p,b,o){const k=b*6,rx=W[p*12]-BX[b*3],ry=W[p*12+1]-BX[b*3+1],rz=W[p*12+2]-BX[b*3+2];o[0]=V[k]+V[k+4]*rz-V[k+5]*ry;o[1]=V[k+1]+V[k+5]*rx-V[k+3]*rz;o[2]=V[k+2]+V[k+3]*ry-V[k+4]*rx;}
const va=F64(3),vb=F64(3);
function find(){{let t=MI;MI=pMI;pMI=t;t=CP;CP=pCP;pCP=t;t=MF;MF=pMF;pMF=t;pnm=nm;}nm=0;nc=0;if(gridDirty)fillStill();
  hash.fill(0);for(let m=0;m<pnm;m++){let h=(Math.imul(pMI[m*7+2],73856093)^Math.imul(pMI[m*7+3],19349663))&HS-1;while(hash[h])h=h+1&HS-1;hash[h]=m+1;}
  for(let i=0;i<nM;i++)cellM[usedM[i]]=-1;nM=0;let moving=0;for(const [p,i] of extra.splice(0)){const n=touchBoxes(p,i,.02);if(n&&body[i]>=0)manifold(body[p],body[i],p,i,n);}
  for(let q=0;q<nAct;q++){const b=act[q],one=cnt[b]===1;if(st[b]===3)continue;
    for(let p=headP[b];p>=0;p=nextP[p]){moving++;speed(p,b,va);const sx=va[0]*dt,sy=va[1]*dt,sz=va[2]*dt,o=p*6,ms=.02+Math.sqrt(sx*sx+sy*sy+sz*sz);
      const x0=BB[o]-.01+(sx<0?sx:0),x1=BB[o+3]+.01+(sx>0?sx:0),y0=BB[o+1]-.01+(sy<0?sy:0),y1=BB[o+4]+.01+(sy>0?sy:0),z0=BB[o+2]-.01+(sz<0?sz:0),z1=BB[o+5]+.01+(sz>0?sz:0);
      reach[p]=ms;const small=wee[p]=one&&vol(p)*8<T.tiny?1:0;
      if(y0<g0+.02)ground(p,b,ms);
      sid++;const X0=cl((x0-B0[0])/cs,gx),X1=cl((x1-B0[0])/cs,gx),Y0=cl((y0-B0[1])/cs,gy),Y1=cl((y1-B0[1])/cs,gy),Z0=cl((z0-B0[2])/cs,gz),Z1=cl((z1-B0[2])/cs,gz);
      for(let y=Y0;y<=Y1;y++)for(let z=Z0;z<=Z1;z++)for(let x=X0;x<=X1;x++){const c=(y*gz+z)*gx+x;
        for(let k=cellS[c];k>=0;k=nodN[k]){const j=nodP[k];if(stamp[j]===sid)continue;stamp[j]=sid;const e=j*6;if(BB[e]>x1||BB[e+3]<x0||BB[e+1]>y1||BB[e+4]<y0||BB[e+2]>z1||BB[e+5]<z0)continue;const bj=body[j];if(bj<0||bj===b)continue;
          const n=touchBoxes(p,j,ms);if(!n)continue;
          if(st[bj]===2&&ms>.034&&(ageOf(b)<6||cnt[b]>6)&&(one?mass[p]*(ms-.02)*60>.35/IM[bj]:true))wakeL.push(bj);
          manifold(b,bj,p,j,n);}
        for(let k=cellM[c];k>=0;k=nodM[k]){const j=nodQ[k];if(stamp[j]===sid)continue;stamp[j]=sid;const bj=body[j];if(bj===b||small&&wee[j])continue;const e=j*6,g=reach[j];if(BB[e]-g>x1||BB[e+3]+g<x0||BB[e+1]-g>y1||BB[e+4]+g<y0||BB[e+2]-g>z1||BB[e+5]+g<z0)continue;
          speed(j,bj,vb);const rx=(vb[0]-va[0])*dt,ry=(vb[1]-va[1])*dt,rz=(vb[2]-va[2])*dt,n=touchBoxes(p,j,.02+Math.sqrt(rx*rx+ry*ry+rz*rz));if(n)manifold(b,bj,p,j,n);}
        if(nM<nodM.length){usedM[nM]=c;nodQ[nM]=p;nodM[nM]=cellM[c];cellM[c]=nM++;}}}}
  return moving;}
const wakeL=[],reach=F64(P),wee=new Uint8Array(P);
function ground(p,b,ms){const o=p*12,h=p*3;let k=0,m=-1;for(let c=0;c<3;c++){const v=Math.abs(W[o+4+c*3]);if(v>m){m=v;k=c;}}const s=W[o+4+k*3]>0?-H[h+k]:H[h+k],k1=(k+1)%3,k2=(k+2)%3;let n=0;
  for(let e=0;e<4;e++){const a=(e&1?1:-1)*H[h+k1],c=(e&2?1:-1)*H[h+k2],y=W[o+1]+W[o+4+k*3]*s+W[o+4+k1*3]*a+W[o+4+k2*3]*c-g0;if(y<ms){OUT[n*4]=W[o]+W[o+3+k*3]*s+W[o+3+k1*3]*a+W[o+3+k2*3]*c;OUT[n*4+1]=g0+y/2;OUT[n*4+2]=W[o+2]+W[o+5+k*3]*s+W[o+5+k1*3]*a+W[o+5+k2*3]*c;OUT[n*4+3]=y;n++;}}
  if(n){onx=0;ony=-1;onz=0;manifold(b,0,p,-1,n);}}

/* ---------- pushing apart. Each point may push only as hard as the weaker of the two pieces bears: what is crushed does not stop a falling house */
function prepare(){const idt=1/dt;for(let m=0;m<nm;m++){const o=m*7,f=m*24,a=MI[o],b=MI[o+1],i=MI[o+2],j=MI[o+3],c0=MI[o+4],n=MI[o+5],nx=MF[f],ny=MF[f+1],nz=MF[f+2],ia=st[a]===1?IM[a]:0,ib=st[b]===1?IM[b]:0,A=a*6,B=b*6;
    const sA=ia>0,sB=ib>0;let cx=0,cy=0,cz=0;
    // the same pair one step ago: start with what it pushed then
    let old=-1;{let h=(Math.imul(i,73856093)^Math.imul(j,19349663))&HS-1;while(hash[h]){const q=hash[h]-1;if(pMI[q*7+2]===i&&pMI[q*7+3]===j){old=q;break;}h=h+1&HS-1;}}
    const vx0=V[B]-V[A],vy0=V[B+1]-V[A+1],vz0=V[B+2]-V[A+2];let vmax=0;
    for(let z=0;z<n;z++){const c=(c0+z)*5,r=(c0+z)*18,px=CP[c],py=CP[c+1],pz=CP[c+2],sep=CP[c+3];cx+=px;cy+=py;cz+=pz;
      const ax=px-BX[a*3],ay=py-BX[a*3+1],az=pz-BX[a*3+2],bx=px-BX[b*3],by=py-BX[b*3+1],bz=pz-BX[b*3+2],ux=ay*nz-az*ny,uy=az*nx-ax*nz,uz=ax*ny-ay*nx,wx=by*nz-bz*ny,wy=bz*nx-bx*nz,wz=bx*ny-by*nx;let k=ia+ib;
      RC[r]=ux;RC[r+1]=uy;RC[r+2]=uz;RC[r+3]=wx;RC[r+4]=wy;RC[r+5]=wz;
      if(sA){const x=IW[A]*ux+IW[A+3]*uy+IW[A+4]*uz,y=IW[A+3]*ux+IW[A+1]*uy+IW[A+5]*uz,q=IW[A+4]*ux+IW[A+5]*uy+IW[A+2]*uz;RC[r+6]=x;RC[r+7]=y;RC[r+8]=q;k+=x*ux+y*uy+q*uz;}else{RC[r+6]=0;RC[r+7]=0;RC[r+8]=0;}
      if(sB){const x=IW[B]*wx+IW[B+3]*wy+IW[B+4]*wz,y=IW[B+3]*wx+IW[B+1]*wy+IW[B+5]*wz,q=IW[B+4]*wx+IW[B+5]*wy+IW[B+2]*wz;RC[r+9]=x;RC[r+10]=y;RC[r+11]=q;k+=x*wx+y*wy+q*wz;}else{RC[r+9]=0;RC[r+10]=0;RC[r+11]=0;}
      RC[r+12]=1/k;const vn=vx0*nx+vy0*ny+vz0*nz+V[B+3]*wx+V[B+4]*wy+V[B+5]*wz-V[A+3]*ux-V[A+4]*uy-V[A+5]*uz;RC[r+17]=vn;if(-vn>vmax)vmax=-vn;
      if(sep>0){RC[r+13]=sep*idt;RC[r+14]=sep*idt;}else{RC[r+13]=Math.max(j<0?-3:-T.pushOut,Math.min(0,(sep+T.slop)*.2*idt));RC[r+14]=0;}
      let l=0;if(old>=0){const c1=pMI[old*7+4],n1=pMI[old*7+5];for(let y=0;y<n1;y++){const d=(c1+y)*5,ex=pCP[d]-px,ey=pCP[d+1]-py,ez=pCP[d+2]-pz;if(ex*ex+ey*ey+ez*ez<.006){l=pCP[d+4]*.9;pCP[d+4]=0;break;}}}
      CP[c+4]=l;}
    cx/=n;cy/=n;cz/=n;
    let lim=1e12;if(j>=0||body[i]>=0){const ca=capOf(i)*dt+mass[i]*vmax,cb=j>=0?capOf(j)*dt+mass[j]*vmax:1e12;lim=ca<cb?ca:cb;MI[o+6]=ca<cb?1:2;}MF[f+23]=lim;const each=lim/n*(n>1?1.6:1);
    // rubbing: two directions and a twist at the middle of the patch
    let tx,ty,tz;if(Math.abs(nx)>.7){tx=ny;ty=-nx;tz=0;}else{tx=0;ty=nz;tz=-ny;}{const l=1/Math.sqrt(tx*tx+ty*ty+tz*tz);tx*=l;ty*=l;tz*=l;}const sx=ny*tz-nz*ty,sy=nz*tx-nx*tz,sz=nx*ty-ny*tx;
    MF[f+3]=tx;MF[f+4]=ty;MF[f+5]=tz;MF[f+6]=sx;MF[f+7]=sy;MF[f+8]=sz;MF[f+9]=cx-BX[a*3];MF[f+10]=cy-BX[a*3+1];MF[f+11]=cz-BX[a*3+2];MF[f+12]=cx-BX[b*3];MF[f+13]=cy-BX[b*3+1];MF[f+14]=cz-BX[b*3+2];
    const kk=(x,y,z)=>{let k=ia+ib;if(sA){const ux=MF[f+10]*z-MF[f+11]*y,uy=MF[f+11]*x-MF[f+9]*z,uz=MF[f+9]*y-MF[f+10]*x;k+=ux*(IW[A]*ux+2*IW[A+3]*uy+2*IW[A+4]*uz)+uy*(IW[A+1]*uy+2*IW[A+5]*uz)+uz*IW[A+2]*uz;}if(sB){const ux=MF[f+13]*z-MF[f+14]*y,uy=MF[f+14]*x-MF[f+12]*z,uz=MF[f+12]*y-MF[f+13]*x;k+=ux*(IW[B]*ux+2*IW[B+3]*uy+2*IW[B+4]*uz)+uy*(IW[B+1]*uy+2*IW[B+5]*uz)+uz*IW[B+2]*uz;}return 1/k;};
    MF[f+15]=kk(tx,ty,tz);MF[f+16]=kk(sx,sy,sz);
    let tw=0;if(sA)tw+=nx*(IW[A]*nx+2*IW[A+3]*ny+2*IW[A+4]*nz)+ny*(IW[A+1]*ny+2*IW[A+5]*nz)+nz*IW[A+2]*nz;if(sB)tw+=nx*(IW[B]*nx+2*IW[B+3]*ny+2*IW[B+4]*nz)+ny*(IW[B+1]*ny+2*IW[B+5]*nz)+nz*IW[B+2]*nz;MF[f+17]=tw>0?1/tw:0;
    let rad=0;for(let z=0;z<n;z++){const c=(c0+z)*5;const x=CP[c]-cx,y=CP[c+1]-cy,q=CP[c+2]-cz;rad+=Math.sqrt(x*x+y*y+q*q);RC[(c0+z)*18+16]=each;}MF[f+18]=rad/n;MF[f+19]=vmax;
    if(old>=0){const q=old*24;const d=pMF[q+3]*tx+pMF[q+4]*ty+pMF[q+5]*tz;if(d>.95){MF[f+20]=pMF[q+20]*.9;MF[f+21]=pMF[q+21]*.9;}}
    }
  // put the old pushes in, after all speeds of approach have been read
  for(let m=0;m<nm;m++){const o=m*7,f=m*24,a=MI[o],b=MI[o+1],c0=MI[o+4],n=MI[o+5],nx=MF[f],ny=MF[f+1],nz=MF[f+2],tx=MF[f+3],ty=MF[f+4],tz=MF[f+5],sx=MF[f+6],sy=MF[f+7],sz=MF[f+8],ia=st[a]===1?IM[a]:0,ib=st[b]===1?IM[b]:0,A=a*6,B=b*6;
    let s=0;for(let z=0;z<n;z++){const c=(c0+z)*5,r=(c0+z)*18,l=CP[c+4];RC[r+15]=l;if(l>0){s+=l;V[A+3]-=RC[r+6]*l;V[A+4]-=RC[r+7]*l;V[A+5]-=RC[r+8]*l;V[B+3]+=RC[r+9]*l;V[B+4]+=RC[r+10]*l;V[B+5]+=RC[r+11]*l;}}
    V[A]-=nx*ia*s;V[A+1]-=ny*ia*s;V[A+2]-=nz*ia*s;V[B]+=nx*ib*s;V[B+1]+=ny*ib*s;V[B+2]+=nz*ib*s;
    if(MF[f+20]||MF[f+21])rub(A,B,f,ia,ib,MF[f+20]*tx+MF[f+21]*sx,MF[f+20]*ty+MF[f+21]*sy,MF[f+20]*tz+MF[f+21]*sz);}}
function rub(A,B,f,ia,ib,x,y,z){V[A]-=x*ia;V[A+1]-=y*ia;V[A+2]-=z*ia;V[B]+=x*ib;V[B+1]+=y*ib;V[B+2]+=z*ib;
  if(ia>0){const ux=MF[f+10]*z-MF[f+11]*y,uy=MF[f+11]*x-MF[f+9]*z,uz=MF[f+9]*y-MF[f+10]*x;V[A+3]-=IW[A]*ux+IW[A+3]*uy+IW[A+4]*uz;V[A+4]-=IW[A+3]*ux+IW[A+1]*uy+IW[A+5]*uz;V[A+5]-=IW[A+4]*ux+IW[A+5]*uy+IW[A+2]*uz;}
  if(ib>0){const ux=MF[f+13]*z-MF[f+14]*y,uy=MF[f+14]*x-MF[f+12]*z,uz=MF[f+12]*y-MF[f+13]*x;V[B+3]+=IW[B]*ux+IW[B+3]*uy+IW[B+4]*uz;V[B+4]+=IW[B+3]*ux+IW[B+1]*uy+IW[B+5]*uz;V[B+5]+=IW[B+4]*ux+IW[B+5]*uy+IW[B+2]*uz;}}
function solve(relax,rubs){const mu=T.friction,bi=relax?14:13;for(let m=0;m<nm;m++){const o=m*7,f=m*24,a=MI[o],b=MI[o+1],A=a*6,B=b*6,c0=MI[o+4],n=MI[o+5],nx=MF[f],ny=MF[f+1],nz=MF[f+2],ia=st[a]===1?IM[a]:0,ib=st[b]===1?IM[b]:0;
    let a0=V[A],a1=V[A+1],a2=V[A+2],a3=V[A+3],a4=V[A+4],a5=V[A+5],b0=V[B],b1=V[B+1],b2=V[B+2],b3=V[B+3],b4=V[B+4],b5=V[B+5],sum=0;
    for(let r=c0*18,e=(c0+n)*18;r<e;r+=18){const vn=nx*(b0-a0)+ny*(b1-a1)+nz*(b2-a2)+RC[r+3]*b3+RC[r+4]*b4+RC[r+5]*b5-RC[r]*a3-RC[r+1]*a4-RC[r+2]*a5;
      const was=RC[r+15];let l=was-(vn+RC[r+bi])*RC[r+12];const mx=RC[r+16];if(l<0)l=0;else if(l>mx)l=mx;RC[r+15]=l;sum+=l;const d=l-was;if(d===0)continue;const x=nx*d,y=ny*d,z=nz*d;
      a0-=x*ia;a1-=y*ia;a2-=z*ia;a3-=RC[r+6]*d;a4-=RC[r+7]*d;a5-=RC[r+8]*d;b0+=x*ib;b1+=y*ib;b2+=z*ib;b3+=RC[r+9]*d;b4+=RC[r+10]*d;b5+=RC[r+11]*d;}
    const p0=MF[f+20],q0=MF[f+21];if(rubs&&(sum>0||p0||q0)){const lim=mu*sum,ax=MF[f+9],ay=MF[f+10],az=MF[f+11],bx=MF[f+12],by=MF[f+13],bz=MF[f+14];
      const vx=b0+b4*bz-b5*by-a0-a4*az+a5*ay,vy=b1+b5*bx-b3*bz-a1-a5*ax+a3*az,vz=b2+b3*by-b4*bx-a2-a3*ay+a4*ax,tx=MF[f+3],ty=MF[f+4],tz=MF[f+5],sx=MF[f+6],sy=MF[f+7],sz=MF[f+8];
      let p=p0-(vx*tx+vy*ty+vz*tz)*MF[f+15],q=q0-(vx*sx+vy*sy+vz*sz)*MF[f+16];const l=Math.sqrt(p*p+q*q);if(l>lim){const k=l>0?lim/l:0;p*=k;q*=k;}MF[f+20]=p;MF[f+21]=q;const dp=p-p0,dq=q-q0,x=tx*dp+sx*dq,y=ty*dp+sy*dq,z=tz*dp+sz*dq;
      a0-=x*ia;a1-=y*ia;a2-=z*ia;b0+=x*ib;b1+=y*ib;b2+=z*ib;
      if(ia>0){const ux=ay*z-az*y,uy=az*x-ax*z,uz=ax*y-ay*x;a3-=IW[A]*ux+IW[A+3]*uy+IW[A+4]*uz;a4-=IW[A+3]*ux+IW[A+1]*uy+IW[A+5]*uz;a5-=IW[A+4]*ux+IW[A+5]*uy+IW[A+2]*uz;}
      if(ib>0){const ux=by*z-bz*y,uy=bz*x-bx*z,uz=bx*y-by*x;b3+=IW[B]*ux+IW[B+3]*uy+IW[B+4]*uz;b4+=IW[B+3]*ux+IW[B+1]*uy+IW[B+5]*uz;b5+=IW[B+4]*ux+IW[B+5]*uy+IW[B+2]*uz;}
      const tl=lim*MF[f+18];if(tl>0){const w0=MF[f+22];let t=w0-(nx*(b3-a3)+ny*(b4-a4)+nz*(b5-a5))*MF[f+17];if(t>tl)t=tl;else if(t<-tl)t=-tl;MF[f+22]=t;const d=t-w0,X=nx*d,Y=ny*d,Z=nz*d;
        if(ia>0){a3-=IW[A]*X+IW[A+3]*Y+IW[A+4]*Z;a4-=IW[A+3]*X+IW[A+1]*Y+IW[A+5]*Z;a5-=IW[A+4]*X+IW[A+5]*Y+IW[A+2]*Z;}if(ib>0){b3+=IW[B]*X+IW[B+3]*Y+IW[B+4]*Z;b4+=IW[B+3]*X+IW[B+1]*Y+IW[B+5]*Z;b5+=IW[B+4]*X+IW[B+5]*Y+IW[B+2]*Z;}}}
    if(ia>0){V[A]=a0;V[A+1]=a1;V[A+2]=a2;V[A+3]=a3;V[A+4]=a4;V[A+5]=a5;}if(ib>0){V[B]=b0;V[B+1]=b1;V[B+2]=b2;V[B+3]=b3;V[B+4]=b4;V[B+5]=b5;}}}
function bounce(){const e=T.bounce;for(let m=0;m<nm;m++){const o=m*7,f=m*24;if(MF[f+19]<2.2)continue;const a=MI[o],b=MI[o+1];if(cnt[a]>3||cnt[b]>3&&st[b]===1)continue;const A=a*6,B=b*6,c0=MI[o+4],n=MI[o+5],nx=MF[f],ny=MF[f+1],nz=MF[f+2],ia=st[a]===1?IM[a]:0,ib=st[b]===1?IM[b]:0;
    for(let z=0;z<n;z++){const r=(c0+z)*18;if(RC[r+17]>-2.2||RC[r+15]<=0)continue;const vn=nx*(V[B]-V[A])+ny*(V[B+1]-V[A+1])+nz*(V[B+2]-V[A+2])+RC[r+3]*V[B+3]+RC[r+4]*V[B+4]+RC[r+5]*V[B+5]-RC[r]*V[A+3]-RC[r+1]*V[A+4]-RC[r+2]*V[A+5],l=(-e*RC[r+17]-vn)*RC[r+12];if(l<=0)continue;
      RC[r+15]+=l;V[A]-=nx*ia*l;V[A+1]-=ny*ia*l;V[A+2]-=nz*ia*l;V[B]+=nx*ib*l;V[B+1]+=ny*ib*l;V[B+2]+=nz*ib*l;V[A+3]-=RC[r+6]*l;V[A+4]-=RC[r+7]*l;V[A+5]-=RC[r+8]*l;V[B+3]+=RC[r+9]*l;V[B+4]+=RC[r+10]*l;V[B+5]+=RC[r+11]*l;}}}

// after the pushing: what was crushed, what was hit, how loud
const hitB=[];
function consequences(){hitB.length=0;const idt=1/dt;let loud=0;const load=(p,b,x,y,z,px,py,pz)=>{const o=p*6,rx=px-W[p*12],ry=py-W[p*12+1],rz=pz-W[p*12+2];live[o]+=x;live[o+1]+=y;live[o+2]+=z;live[o+3]+=ry*z-rz*y;live[o+4]+=rz*x-rx*z;live[o+5]+=rx*y-ry*x;};
  for(let m=0;m<nm;m++){const o=m*7,f=m*24,a=MI[o],b=MI[o+1],i=MI[o+2],j=MI[o+3],c0=MI[o+4],n=MI[o+5];let s=0,px=0,py=0,pz=0;for(let z=0;z<n;z++){const l=RC[(c0+z)*18+15];CP[(c0+z)*5+4]=l;s+=l;px+=CP[(c0+z)*5]*l;py+=CP[(c0+z)*5+1]*l;pz+=CP[(c0+z)*5+2]*l;}
    if(s<=0)continue;px/=s;py/=s;pz/=s;touch[a]|=1;touch[b]|=1;const nx=MF[f],ny=MF[f+1],nz=MF[f+2],vn=MF[f+19];lift[a]-=ny*s;lift[b]+=ny*s;
    if(vn>2.5&&s>60&&loud<40){loud++;say('impact',[px,py,pz],{mass:s/vn,speed:vn,mat:MATS[mat[i]],ground:j<0});}
    const F=s*idt,x=nx*F,y=ny*F,z=nz*F;
    if(cnt[a]>1){load(i,a,-x,-y,-z,px,py,pz);if(!(touch[a]&2)){touch[a]|=2;hitB.push(a);}}
    if(j>=0&&(st[b]===0||cnt[b]>1&&st[b]===1)){if(st[b]===0){const l=lists[b];if(l&&stamp2[j]!==w.steps){if(live[j*6+1]===0&&live[j*6]===0)l.loaded.push(j);stamp2[j]=w.steps;}load(j,b,x*.2,y*.2,z*.2,px,py,pz);}else{load(j,b,x,y,z,px,py,pz);if(!(touch[b]&2)){touch[b]|=2;hitB.push(b);}}}
    // crushed?
    if(s>=MF[f+23]*.93){const p=MI[o+6]===1?i:j;if(p>=0)crushList.push(p);}
    else{if(cnt[a]===1&&F>capOf(i)*1.0&&vn>1)crushList.push(i);if(j>=0&&cnt[b]===1&&st[b]!==0&&F>capOf(j)&&vn>1)crushList.push(j);}}}
const stamp2=I32(P).fill(-1);
function crush(){if(!crushList.length)return;let made=0;for(const p of new Set(crushList.splice(0))){const b=body[p];if(b<0)continue;const m=M[mat[p]];
    if(m.dents){const y=Math.abs(W[p*12+7])>.6;if(y&&H[p*3+1]>info[p].flat){const was=H[p*3+1];H[p*3+1]=Math.max(info[p].flat,was*.86);BX[b*3+1]-=(was-H[p*3+1])*.9;inertia(b);cap[p]*=1.35;say('dent',at(p),{piece:p,height:H[p*3+1]});changed++;}else cap[p]*=1.5;continue;}
    if(cnt[b]>1||st[b]===0){for(let l=bondHead[p];l>=0;l=bN[l]){const i=l>>1;if(!dead(i)&&(R()<.8||m.brittle>1))snap(i);}
      const s=skin[p]?skinDir(p):outward(p);say('dust',at(p),{amount:vol(p)*8*m.dust*.6,dir:s,mat:MATS[mat[p]],jet:skin[p]?1:0,size:1});later.push(p);}
    else if(made<60){made++;if(m.brittle>1){glassOut(p);continue;}if(!m.brittle){cap[p]*=1.6;continue;}const k=gen[p]<2?shatter(p,false,0):null;if(k)say('crack',at(p),{mass:mass[p],mat:MATS[mat[p]]});else if(m.brittle&&vol(p)*8<.1)crumble(p);else cap[p]*=2;}}}
const later=[];
function skinDir(p){const o=p*12;let t=0;if(!shape[p]){for(let c=1;c<3;c++)if(H[p*3+c]<H[p*3+t])t=c;}else t=2;const s=skin[p];return [W[o+3+t*3]*s,W[o+4+t*3]*s,W[o+5+t*3]*s];}
function glassOut(p){say('shatter',at(p),{area:4*Math.max(H[p*3]*H[p*3+1],H[p*3+1]*H[p*3+2],H[p*3]*H[p*3+2]),dir:skin[p]?skinDir(p):outward(p),size:[H[p*3]*2,H[p*3+1]*2,H[p*3+2]*2],piece:p});removePiece(p);}

// ---------- one step ----------
const now=typeof performance!=='undefined'?()=>performance.now():()=>Date.now();
function regroupAll(){for(let k=0;k<3;k++){let any=false;const n=nBody;for(let b=1;b<n;b++)if(bdirty[b]){any=true;regroup(b);}if(!any)break;}}
w.step=function(){const t0=now();w.steps++;w.time+=dt;w.stats.work=0;if(quakeQ&&w.time-quakeQ.t0>quakeQ.seconds)quakeQ=null;
  carry();
  const t1=now();
  // pieces crushed in the last step fall out of what they belonged to and break
  crush();regroupAll();
  if(later.length){for(const p of later.splice(0)){const b=body[p];if(b<0)continue;if(M[mat[p]].brittle>1)glassOut(p);else if(cnt[b]===1&&st[b]===1&&gen[p]<1&&R()<.75)shatter(p,false,0);}}
  wakeNear();
  // weight
  const g=T.gravity*dt,qs=quakeQ?quakeNow(0):null;for(let q=0;q<nAct;q++){const b=act[q],k=b*6;if(st[b]!==1)continue;V[k+1]-=g;lift[b]=0;touch[b]=0;
    const s=V[k+3]*V[k+3]+V[k+4]*V[k+4]+V[k+5]*V[k+5];if(s>196){const f=14/Math.sqrt(s);V[k+3]*=f;V[k+4]*=f;V[k+5]*=f;}V[k]*=.9995;V[k+1]*=.9995;V[k+2]*=.9995;}
  if(pushers.length)push();
  const moving=find();const t2=now();
  prepare();for(let i=0;i<T.passes;i++)solve(false,i>=T.passes-2);
  // move
  for(let q=0;q<nAct;q++){const b=act[q];if(st[b]!==1)continue;const k=b*6,x=b*3,u=b*4;BX[x]+=V[k]*dt;BX[x+1]+=V[k+1]*dt;BX[x+2]+=V[k+2]*dt;
    const wx=V[k+3]*dt/2,wy=V[k+4]*dt/2,wz=V[k+5]*dt/2,a=BQ[u],c=BQ[u+1],d=BQ[u+2],e=BQ[u+3],q0=a+wx*e+wy*d-wz*c,q1=c+wy*e+wz*a-wx*d,q2=d+wz*e+wx*c-wy*a,q3=e-wx*a-wy*c-wz*d,n=1/Math.sqrt(q0*q0+q1*q1+q2*q2+q3*q3);BQ[u]=q0*n;BQ[u+1]=q1*n;BQ[u+2]=q2*n;BQ[u+3]=q3*n;}
  for(let i=0;i<T.calm;i++)solve(true,true);bounce();consequences();const t3=now();
  // blows inside bodies that hold together, the heaviest first
  if(hitB.length){let left=T.work;const big=[];for(const b of hitB){const l=lists[b];let blow=0;const lim=MIN_BLOW;void l;for(let p=headP[b];p>=0;p=nextP[p])blow+=Math.abs(live[p*6])+Math.abs(live[p*6+1])+Math.abs(live[p*6+2]);const a=blow*IM[b];if(a>lim||(w.steps+b)%14===0&&cnt[b]>5&&a>4)big.push([blow,b]);}
    big.sort((a,c)=>c[0]-a[0]||a[1]-c[1]);for(const [,b] of big){if(left<=0)break;const c=cnt[b]*2.6;impact(b,Math.max(3,Math.floor(left/c)));left-=c*Math.min(left/c,4+2*Math.sqrt(cnt[b]));}
    for(const b of hitB)for(let p=headP[b];p>=0;p=nextP[p])live.fill(0,p*6,p*6+6);}
  // come to rest
  let n=0,nmv=0;for(let q=0;q<nAct;q++){const b=act[q];if(st[b]===3){act[n++]=b;continue;}if(st[b]!==1)continue;const k=b*6;
    if(touch[b]&1){const p=headP[b],r=cnt[b]===1?Math.max(H[p*3],H[p*3+1],H[p*3+2]):2,sp=V[k]*V[k]+V[k+1]*V[k+1]+V[k+2]*V[k+2]+(V[k+3]*V[k+3]+V[k+4]*V[k+4]+V[k+5]*V[k+5])*r*r,age=ageOf(b);
      if(sp<.5||age>9){const f=age>11?.8:sp<.06?.9:age>9?.94:.97;V[k+3]*=f;V[k+4]*=f;V[k+5]*=f;V[k]*=f;V[k+2]*=f;}
      const th=T.sleepSpeed+Math.max(0,age-4)*.05;if(sp<th*th){calmT[b]+=dt;if(calmT[b]>T.sleepTime&&(lift[b]*IM[b]>g*.35||calmT[b]>.9||age>10)&&!qs){st[b]=2;V.fill(0,k,k+6);gridDirty=true;refresh(b);continue;}}else calmT[b]*=.5;}else calmT[b]=0;
    if(!(BX[b*3+1]>g0-6)||Math.abs(BX[b*3])>400||Math.abs(BX[b*3+2])>400){for(let p=headP[b];p>=0;){const q2=nextP[p];if(shape[p])shards--;body[p]=-1;p=q2;}changed++;gone(b);continue;}
    refresh(b);if(cnt[b]===1){const deep=g0-.05-BB[headP[b]*6+1];if(deep>0){BX[b*3+1]+=deep;refresh(b);}}else for(let p=headP[b];p>=0;p=nextP[p])if(BB[p*6+1]<g0-.3){crushList.push(p);if(cnt[b]<12){BX[b*3+1]+=g0-.05-BB[p*6+1];refresh(b);}}worldInertia(b);nmv+=cnt[b];act[n++]=b;
    if(woke[b]&&(BX[b*3]-SP[b*3])**2+(BX[b*3+1]-SP[b*3+1])**2+(BX[b*3+2]-SP[b*3+2])**2>.02){woke[b]=0;for(let p=headP[b];p>=0;p=nextP[p])wakeBoxes.push(p);}}nAct=n;
  // what sleeps must lie on something: a few are asked each step
  {const up=[];for(let b=1+w.steps%30;b<nBody;b+=30)if(st[b]===2){if(cnt[b]===1){const p=headP[b],deep=g0-BB[p*6+1];if(deep>.015){BX[b*3+1]+=Math.min(.05,deep-.01);refresh(b);gridDirty=true;}}if(!held(b))up.push(b);}for(const b of up)wake(b);}
  // too many: the smallest turn to dust first
  if(nAct>T.moving){const c=[];for(let q=0;q<nAct;q++){const b=act[q];if(st[b]===1&&cnt[b]===1&&M[mat[headP[b]]].brittle)c.push(headP[b]);}c.sort((a,d)=>vol(a)-vol(d)||a-d);const k=Math.min(c.length,nAct-T.moving,90);for(let i=0;i<k;i++)crumble(c[i]);if(k){let n2=0;for(let q=0;q<nAct;q++)if(st[act[q]]!==-2)act[n2++]=act[q];nAct=n2;}}
  for(let b=1;b<nBody;b++)if(st[b]===-2){st[b]=-1;freeB.push(b);}
  if(nmv)wasMoving=true;else if(wasMoving&&!nAct){let quiet=true;for(const s of structs){const l=lists[s.body];if(l&&l.busy>60&&l.ratio>1)quiet=false;}if(quiet){wasMoving=false;say('settled',[0,0,0],{});}}
  const S=w.stats;S.moving=nmv;S.movingBodies=nAct;S.contacts=nc;S.shards=shards;const t4=now();w.ms.load=t1-t0;w.ms.find=t2-t1;w.ms.solve=t3-t2;w.ms.rest=t4-t3;w.ms.all=t4-t0;void moving;};
const MIN_BLOW=55;
function held(b){for(let p=headP[b];p>=0;p=nextP[p]){const o=p*6;if(BB[o+1]<g0+.05)return true;let yes=false;near(BB[o]-.02,BB[o+1]-.05,BB[o+2]-.02,BB[o+3]+.02,BB[o+4],BB[o+5]+.02,q=>{if(!yes&&body[q]!==b&&touchBoxes(p,q,.04)&&ony<.3)yes=true;});if(yes)return true;}return false;}
function wakeNear(){for(const b of wakeL)wake(b);wakeL.length=0;if(!wakeBoxes.length)return;const seen=wakeBoxes.splice(0);if(seen.length>1500){for(let b=1;b<nBody;b++)if(st[b]===2)wake(b);return;}
  const up=[];for(const p of seen){const o=p*6;near(BB[o]-.02,(BB[o+1]+BB[o+4])/2,BB[o+2]-.02,BB[o+3]+.02,BB[o+4]+.08,BB[o+5]+.02,q=>{const b=body[q];if(st[b]===2)up.push(b);});}for(const b of up)wake(b);}
let rest=0;w.advance=function(sec,most){rest+=Math.min(sec,.1);let n=0;while(rest>=dt&&n<(most||3)){w.step();rest-=dt;n++;}if(rest>dt)rest=0;return n;};

// ---------- building ----------
/* plan: {pieces:[{pos, size, mat, role, anchored, quat, skin, info}], bonds:[{a,b,...}] or nothing: then faces that touch hold together} */
w.build=function(plan,o){o=o||{};const s=structs.length,yaw=o.yaw||0,b=newBody(),ids=[];st[b]=0;headP[b]=-1;cnt[b]=0;IM[b]=0;lists[b]=null;home[b]=s;bdirty[b]=0;BX.set(o.at||[0,0,0],b*3);BQ.set([0,Math.sin(yaw/2),0,Math.cos(yaw/2)],b*4);V.fill(0,b*6,b*6+6);
  const S={id:s,body:b,at:(o.at||[0,0,0]).slice(),yaw,plan,first:pn.n,mass:0,pieces:0,size:plan.size||[10,10,10]};structs.push(S);
  for(const q of plan.pieces){const p=newPiece(q);if(p<0)break;owner[p]=s;info[p]=Object.assign({role:q.role||'wall'},q.info);cap[p]=-1;addTo(b,p);S.mass+=mass[p];ids.push(p);}S.pieces=ids.length;
  const J=T.joints,jf=(a,c)=>{const x=J[info[a].role]||J.wall,y=J[info[c].role]||J.wall;return [Math.min(x[0],y[0]),Math.min(x[1],y[1])];};
  if(plan.bonds)for(const q of plan.bonds){const a=ids[q.a],c=ids[q.b],j=jf(a,c),pt=q.at;bond(a,c,{la:[0,1,2].map(i=>pt[i]-L[a*7+i]),lb:[0,1,2].map(i=>pt[i]-L[c*7+i]),n:q.n,e:q.e,d1:q.d1,area:q.area,strength:j[0]*(q.strength||1),stiffness:j[1]*(q.stiffness||1)});}
  if(!plan.bonds||plan.auto)autoBond(ids,jf);
  refresh(b);
  // a piece that touches nothing would fall for ever: it is held where it is, and counted
  {mark++;let n=0;const go=()=>{while(n){const p=stack[--n];for(let q=bondHead[p];q>=0;q=bN[q]){const c=q&1?bA[q>>1]:bB[q>>1];if(label[c]!==mark){label[c]=mark;stack[n++]=c;}}}};for(const p of ids)if(anchored[p]){label[p]=mark;stack[n++]=p;}go();S.floating=0;for(const p of ids)if(label[p]!==mark){S.floating++;anchored[p]=1;label[p]=mark;stack[n++]=p;go();}}
  const l=stand(b);l.busy=0;weight(b,l);startCG(l,U,FL);runCG(l,U,1500);S.rounds=Math.log10(l.rr/l.ff);const sf=o.safety||plan.safety||T.safety;let weak=0;
  for(const i of l.bonds){const r=ratio(i,U)*sf/noise[i]**0;if(r>1){weak++;for(let c=9;c<12;c++)BS[i*12+c]*=r;}else{const v=ratio(i,U)*(o.over||plan.over||T.over),f=Math.max(T.least,Math.min(1,v));thin[i]=f;for(let c=9;c<12;c++)BS[i*12+c]*=f;}}
  S.strengthened=weak/l.bonds.length;for(const p of ids){cap[p]=-1;for(let c=0;c<6;c++)U0[p*6+c]=U[p*6+c];}l.fresh=true;l.busy=0;gridDirty=true;changed++;return s;};
function autoBond(ids,jf){const C=2.6,G=new Map(),key=(x,y,z)=>x*1e6+y*1e3+z,ext=p=>{const m=F64(9),o=p*7;qmat(L[o+3],L[o+4],L[o+5],L[o+6],m,0);return [0,1,2].map(c=>Math.abs(m[c])*H[p*3]+Math.abs(m[3+c])*H[p*3+1]+Math.abs(m[6+c])*H[p*3+2]);},E=new Map(ids.map(p=>[p,ext(p)]));
  for(const p of ids){const h=E.get(p),l=[0,1,2].map(c=>[Math.floor((L[p*7+c]-h[c]-.03)/C),Math.floor((L[p*7+c]+h[c]+.03)/C)]),seen=new Set();
    for(let x=l[0][0];x<=l[0][1];x++)for(let y=l[1][0];y<=l[1][1];y++)for(let z=l[2][0];z<=l[2][1];z++){const k=key(x+400,y+400,z+400);let g=G.get(k);if(!g)G.set(k,g=[]);
      for(const q of g){if(seen.has(q))continue;seen.add(q);const hq=E.get(q),lo=[0,1,2].map(c=>Math.max(L[p*7+c]-h[c],L[q*7+c]-hq[c])),hi=[0,1,2].map(c=>Math.min(L[p*7+c]+h[c],L[q*7+c]+hq[c])),ov=hi.map((v,c)=>v-lo[c]);
        let ax=0;for(let c=1;c<3;c++)if(ov[c]<ov[ax])ax=c;const u=(ax+1)%3,v=(ax+2)%3;if(ov[ax]<-.025||ov[ax]>.06||ov[u]<.03||ov[v]<.03)continue;
        const n=[0,0,0],e=[0,0,0];n[ax]=L[p*7+ax]>L[q*7+ax]?1:-1;e[u]=1;const mid=[0,1,2].map(c=>(lo[c]+hi[c])/2),j=jf(q,p);bond(q,p,{la:mid.map((m,c)=>m-L[q*7+c]),lb:mid.map((m,c)=>m-L[p*7+c]),n,e,d1:ov[u],area:ov[u]*ov[v],strength:j[0],stiffness:j[1]});}
      g.push(p);}}}
// a loose thing on the street: a car, a bench. It sleeps until something touches it
w.add=function(o){const p=newPiece({pos:o.pos,size:o.size,mat:o.mat||'wood',mass:o.mass,info:Object.assign({role:o.role||'thing',flat:o.size[1]/2*(o.flat||.42)},o.info)});const b=newBody(),y=(o.yaw||0)/2;owner[p]=-1;cap[p]=-1;st[b]=2;headP[b]=-1;cnt[b]=0;home[b]=-1;calmT[b]=0;since[b]=w.time;lists[b]=null;BX.set(o.pos,b*3);BQ.set([0,Math.sin(y),0,Math.cos(y)],b*4);V.fill(0,b*6,b*6+6);L.set([0,0,0,0,0,0,1],p*7);IM[b]=1/mass[p];addTo(b,p);inertia(b);worldInertia(b);refresh(b);gridDirty=true;return p;};

// ---------- what can be done to it ----------
const around=(c,r,f)=>{const L1=[];for(let p=0;p<pn.n;p++){if(body[p]<0||st[body[p]]===3)continue;const o=p*12,dx=c[0]-W[o],dy=c[1]-W[o+1],dz=c[2]-W[o+2];let d2=0,m2=dx*dx+dy*dy+dz*dz;for(let k=0;k<3;k++){const v=Math.abs(dx*W[o+3+k*3]+dy*W[o+4+k*3]+dz*W[o+5+k*3])-H[p*3+k];if(v>0)d2+=v*v;}if(d2<r*r)L1.push([p,Math.sqrt(d2),Math.sqrt(m2)]);}for(const e of L1)f(e[0],e[1],e[2]);};
function tear(c,r,dir,power,cone){bigT=w.time;const torn=[],free=[];
  around(c,r*1.15,(p,d,m)=>{const mt=M[mat[p]];if(mt.brittle>1||info[p]&&info[p].role==='thing')return;const big=Math.max(H[p*3],H[p*3+1],H[p*3+2]);if(m>r*.5&&big>.35&&gen[p]<1&&(cnt[body[p]]>1||st[body[p]]===0))torn.push(p);});
  for(const p of torn)shatter(p,true);
  around(c,r*1.1,(p,d,m)=>{if(M[mat[p]].brittle>1||info[p]&&info[p].role==='thing')return;if(m<r*(.82+.3*R())&&!(anchored[p]&&r<1.2))free.push([p,m]);});
  for(const [p] of free)for(let l=bondHead[p];l>=0;l=bN[l])if(!dead(l>>1))snap(l>>1);
  // what stays near is cracked; only houses that were touched have their load looked at again
  const near3=new Set();around(c,r*2.5,(p,d,m)=>{if(owner[p]>=0&&st[body[p]]===0)near3.add(owner[p]);for(let l=bondHead[p];l>=0;l=bN[l]){const i=l>>1;if(l&1||dead(i))continue;const f=T.shock*power*(1-m/(r*2.7))*noise[i];if(f>0&&dmg[i]<f){dmg[i]=Math.min(.92,f);soften(i);const q=lists[body[p]];if(q){q.fresh=true;}}}});
  for(let b=1;b<nBody;b++)if(bdirty[b])regroup(b);
  for(const s of near3){const b=structs[s].body,l=lists[b]||listOf(b);l.fresh=true;l.busy=240;}
  for(const [p,m] of free){const b=body[p];if(b<0)continue;if(st[b]===2)wake(b);if(st[b]!==1)continue;const o=p*12,x=W[o]-c[0],y=W[o+1]-c[1],z=W[o+2]-c[2],l=Math.max(.3,m),k=b*6;let v=Math.min(24,power*(9+R()*7)*Math.pow(1.3-m/(r*1.35),1.2)*Math.pow(300/(300+1/IM[b]),.33));
    let ux=x/l,uy=y/l+.18,uz=z/l;if(dir){ux=ux*.55+dir[0]*cone;uy=uy*.55+dir[1]*cone;uz=uz*.55+dir[2]*cone;}V[k]+=ux*v;V[k+1]+=uy*v;V[k+2]+=uz*v;for(let j=3;j<6;j++)V[k+j]+=(R()-.5)*v*.7;}
  return free.length;}
w.blast=function(c,power,r){power=power===undefined?1:power;r=r||3;const n=tear(c,r,null,power,0);
  around(c,r*3.4,(p,d)=>{if(M[mat[p]].brittle>1&&R()<1.35-d/(r*3.4))glassOut(p);});
  around(c,r*3,(p,d,m)=>{const b=body[p];if(b<0||st[b]===0||m<r*.8)return;if(st[b]===2)wake(b);if(st[b]!==1||cnt[b]>30)return;const k=b*6,o=p*12,v=power*5*(1-m/(r*3.2))*Math.min(1,500*IM[b]);V[k]+=(W[o]-c[0])/m*v;V[k+1]+=((W[o+1]-c[1])/m+.35)*v;V[k+2]+=(W[o+2]-c[2])/m*v;});
  say('dust',c.slice(),{amount:r*1.5,dir:[0,1,0],mat:'concrete',size:r,blast:1});regroupAll();changed++;return n;};
w.hit=function(c,dir,energy,r){r=r||1.2;const d=unit(dir),n=tear([c[0]+d[0]*r*.4,c[1]+d[1]*r*.4,c[2]+d[2]*r*.4],r,d,Math.min(1.6,Math.cbrt(energy/3e5)),1);around(c,r*2,(p,e)=>{if(M[mat[p]].brittle>1)glassOut(p);});regroupAll();say('dust',c.slice(),{amount:r*.6,dir:d.map(x=>-x),mat:'concrete',size:r});changed++;return n;};
/* a blade or beam that passes once from 'from' to 'to': bonds and pieces within 'width' of the line come apart */
w.cut=function(from,to,width){const r=width||.18,d=[to[0]-from[0],to[1]-from[1],to[2]-from[2]],len=Math.hypot(...d),u=unit(d),hitP=[];let n=0;
  const seg=(p,g)=>{const o=p*12;let a=0,b=len;for(let k=0;k<3;k++){const x=W[o+3+k*3],y=W[o+4+k*3],z=W[o+5+k*3],e=(W[o]-from[0])*x+(W[o+1]-from[1])*y+(W[o+2]-from[2])*z,f=u[0]*x+u[1]*y+u[2]*z,h=H[p*3+k]+g;if(Math.abs(f)<1e-6){if(Math.abs(e)>h)return -1;continue;}let t1=(e-h)/f,t2=(e+h)/f;if(t1>t2){const t=t1;t1=t2;t2=t;}if(t1>a)a=t1;if(t2<b)b=t2;if(a>b)return -1;}return (a+b)/2;};
  for(let p=0;p<pn.n;p++){if(body[p]<0||st[body[p]]===3)continue;const t=seg(p,r*.4);if(t>=0)hitP.push([p,t]);}
  for(const [p,t] of hitP){if(body[p]<0)continue;const q=[from[0]+u[0]*t,from[1]+u[1]*t,from[2]+u[2]*t];if(M[mat[p]].brittle>1){glassOut(p);n++;continue;}const b=body[p];if(st[b]===2)wake(b);
    const kids=Math.max(H[p*3],H[p*3+1],H[p*3+2])>.45&&gen[p]<2?shatter(p,true):null;for(const k of kids||[p]){if(body[k]<0)continue;if(kids&&seg(k,r)<0)continue;for(let l=bondHead[k];l>=0;l=bN[l])if(!dead(l>>1)){snap(l>>1);n++;}}
    say('cut',q,{mat:MATS[mat[p]]});}
  for(const [p] of hitP)if(owner[p]>=0){const b=structs[owner[p]].body;if(st[b]===0){const l=lists[b]||listOf(b);l.fresh=true;l.busy=240;}}regroupAll();changed++;return n;};
w.quake=function(strength,seconds,hertz){quakeQ={strength:(strength===undefined?.35:strength)*T.gravity,seconds:seconds||6,hertz:hertz||1.6,t0:w.time};for(let b=1;b<nBody;b++)if(st[b]===2&&cnt[b]===1&&R()<.3)wake(b);};
w.shaking=()=>quakeQ?quakeNow(0):null;
// things moved from outside that push their way in
w.pusher=function(o){const p=newPiece({pos:o.pos||[0,-50,0],size:o.size,mat:'steel',mass:o.mass||8000,info:{role:'pusher'}}),b=newBody();owner[p]=-1;cap[p]=1e12;st[b]=3;headP[b]=-1;cnt[b]=0;IM[b]=0;home[b]=-1;lists[b]=null;BX.set(o.pos||[0,-50,0],b*3);BQ.set([0,0,0,1],b*4);V.fill(0,b*6,b*6+6);L.set([0,0,0,0,0,0,1],p*7);addTo(b,p);refresh(b);
  const r={piece:p,body:b,lost:0,mass:o.mass||8000,on:!!o.pos,move:(pos,yaw)=>{const k=b*6,x=b*3;if(r.on)for(let c=0;c<3;c++)V[k+c]=(pos[c]-BX[x+c])/dt;const l=Math.hypot(V[k],V[k+1],V[k+2]);if(l>60)V.fill(0,k,k+3);BX.set(pos,x);const y=(yaw||0)/2;BQ.set([0,Math.sin(y),0,Math.cos(y)],b*4);refresh(b);r.on=true;},off:()=>{r.on=false;BX[b*3+1]=-50;V.fill(0,b*6,b*6+6);refresh(b);}};pushers.push(r);return r;};
function push(){for(const r of pushers){if(!r.on)continue;const p=r.piece,b=r.body,k=b*6,o=p*6,v=Math.hypot(V[k],V[k+1],V[k+2]),free=[];
    if(v>.3){let E=.5*r.mass*v*v;near(BB[o],BB[o+1],BB[o+2],BB[o+3],BB[o+4],BB[o+5],q=>{const bq=body[q];if(st[bq]===0){if(touchBoxes(p,q,.02)&&E>0){const e=capOf(q)*.035+.5*mass[q]*v*v*.5;if(e<E){E-=e;r.lost+=e;free.push(q);}else{r.lost+=E;E=0;}}}else if(st[bq]===2)wakeL.push(bq);});
      for(const q of free){if(body[q]<0)continue;if(M[mat[q]].brittle>1){glassOut(q);continue;}for(let l=bondHead[q];l>=0;l=bN[l])if(!dead(l>>1))snap(l>>1);}
      if(free.length){regroupAll();const at0=[BX[b*3],BX[b*3+1],BX[b*3+2]];say('impact',at0,{mass:r.mass,speed:v,mat:'steel',ram:1});for(const q of free){const c=body[q];if(c<0||st[c]!==1||cnt[c]>1)continue;for(let j=0;j<3;j++)V[c*6+j]+=V[k+j]*(.7+.3*R());if(gen[q]<1&&R()<.7)shatter(q,false,v*.15);}for(const s of structs){const l=lists[s.body];if(l){l.fresh=true;l.busy=240;}}}
      wakeNear();}
    // loose things touching it are pushed: it takes part in the contacts as something that nothing can stop
    for(let q=0;q<nAct;q++){const c=act[q];if(st[c]!==1)continue;for(let i=headP[c];i>=0;i=nextP[i]){const e=i*6;if(BB[e]>BB[o+3]+.2||BB[e+3]<BB[o]-.2||BB[e+1]>BB[o+4]+.2||BB[e+4]<BB[o+1]-.2||BB[e+2]>BB[o+5]+.2||BB[e+5]<BB[o+2]-.2)continue;const n=touchBoxes(p,i,.02);if(n){extra.push([p,i]);}}}}}
const extra=[];

// ---------- questions ----------
w.solid=function(x,y,z){if(y<g0)return true;let yes=false;const test=p=>{const o=p*12,dx=x-W[o],dy=y-W[o+1],dz=z-W[o+2];for(let k=0;k<3;k++)if(Math.abs(dx*W[o+3+k*3]+dy*W[o+4+k*3]+dz*W[o+5+k*3])>H[p*3+k])return;yes=p+1;};near(x-.001,y-.001,z-.001,x+.001,y+.001,z+.001,test);if(!yes)for(let q=0;q<nAct&&!yes;q++)for(let p=headP[act[q]];p>=0&&!yes;p=nextP[p])test(p);return yes?yes-1||true:false;};
w.ray=function(from,dir,far){const d=unit(dir);let best=far||200,hit=null;if(d[1]<0){const t=(g0-from[1])/d[1];if(t>0&&t<best){best=t;hit={piece:-1,normal:[0,1,0]};}}
  for(let p=0;p<pn.n;p++){if(body[p]<0||st[body[p]]===3)continue;const o=p*12,h=p*3,x=W[o]-from[0],y=W[o+1]-from[1],z=W[o+2]-from[2],t=x*d[0]+y*d[1]+z*d[2],r2=H[h]**2+H[h+1]**2+H[h+2]**2,c2=x*x+y*y+z*z-t*t;if(c2>r2||t-Math.sqrt(r2)>best||t<-Math.sqrt(r2))continue;
    let a=0,b=best,ax=-1,s=0,ok=true;for(let k=0;k<3;k++){const ux=W[o+3+k*3],uy=W[o+4+k*3],uz=W[o+5+k*3],e=x*ux+y*uy+z*uz,f=d[0]*ux+d[1]*uy+d[2]*uz;if(Math.abs(f)<1e-8){if(Math.abs(e)>H[h+k]){ok=false;break;}continue;}let t1=(e-H[h+k])/f,t2=(e+H[h+k])/f,sg=-1;if(t1>t2){const q=t1;t1=t2;t2=q;sg=1;}if(t1>a){a=t1;ax=k;s=f>0?-1:1;}void sg;if(t2<b)b=t2;if(a>b){ok=false;break;}}
    if(ok&&ax>=0&&a<best){best=a;hit={piece:p,normal:[W[o+3+ax*3]*s,W[o+4+ax*3]*s,W[o+5+ax*3]*s]};}}
  if(!hit)return null;hit.dist=best;hit.pos=[from[0]+d[0]*best,from[1]+d[1]*best,from[2]+d[2]*best];if(hit.piece>=0)hit.mat=MATS[mat[hit.piece]];return hit;};
w.destroyed=function(s){let all=0,up=0;for(const S of structs){if(s!==undefined&&S.id!==s)continue;all+=S.mass;for(let p=headP[S.body];p>=0;p=nextP[p])up+=mass[p];}const gone=all?1-up/all:0;return gone<1e-9?0:gone;};
w.drain=()=>events.splice(0);
w.count=()=>{let a=0,s=0,z=0,m=0;for(let p=0;p<pn.n;p++){const b=body[p];if(b<0)continue;a++;if(st[b]===0)s++;else if(st[b]===2)z++;else m++;}Object.assign(w.stats,{alive:a,standing:s,asleep:z,moving:m});return w.stats;};
w.energy=()=>{let e=0;for(let p=0;p<pn.n;p++){const b=body[p];if(b<0||st[b]===3)continue;e+=mass[p]*T.gravity*(W[p*12+1]-g0);if(st[b]===1){const k=b*6;speed(p,b,va);e+=.5*mass[p]*(va[0]**2+va[1]**2+va[2]**2);const m=mass[p]*2/9*(H[p*3]**2+H[p*3+1]**2+H[p*3+2]**2);e+=.5*m*(V[k+3]**2+V[k+4]**2+V[k+5]**2);}}return e;};
w.hash=()=>{let h=0;for(let p=0;p<pn.n;p++)if(body[p]>=0){h=Math.imul(h^Math.round(W[p*12]*1e4),16777619);h=Math.imul(h^Math.round(W[p*12+1]*1e4),16777619);h=Math.imul(h^Math.round(W[p*12+2]*1e4)+p,16777619);}return h>>>0;};
w.top=s=>{let y=0;for(const p of [headP[structs[s].body]])for(let q=p;q>=0;q=nextP[q])if(BB[q*6+4]>y)y=BB[q*6+4];return y;};
// for drawing and testing: the raw tables. W: 12 numbers per piece, middle and the three own axes; H: half sizes; draw a shard (shape>0) with x and y divided by BreakKit.SHRINK
w.raw={W,H,BB,body,state:st,shape,mat,skin,info,gen,mass,owner,V,BX,cnt,headP,nextP,lists,ratio:i=>ratio(i,U),dmg,bA,bB,BS,U,U0,anchored,bondHead,bN,vol,get n(){return pn.n;},get nb(){return nb;},get changed(){return changed;},snap,regroupAll,judgeAll:s=>{const l=listOf(structs[s].body);l.fresh=true;l.busy=240;},carry};
return w;}

// ---------- builders: they only write lists of pieces ----------
const B={};
B.wall=function(o){o=Object.assign({length:8,height:3,thick:.3,mat:'brick',block:[1.2,.6],openings:[],seed:1,role:'wall'},o);const r=rng(o.seed),P=[],cuts=(a,b,step,extra,off)=>{const C=[a,b,...extra.filter(x=>x>a+.01&&x<b-.01)].sort((x,y)=>x-y),out=[];for(let i=0;i<C.length-1;i++){out.push(C[i]);const l=C[i+1]-C[i],n=Math.max(1,Math.round(l/step));for(let k=1;k<n;k++)out.push(C[i]+l*(k+(n>1?off*.5*(k<n?1:0):0)*.8)/n);}out.push(b);return out;};
  const ys=cuts(0,o.height,o.block[1],o.openings.flatMap(q=>[q.y,q.y+q.h]),0);
  for(let j=0;j<ys.length-1;j++){const y0=ys[j],y1=ys[j+1],m=(y0+y1)/2,here=o.openings.filter(q=>m>q.y&&m<q.y+q.h),xs=cuts(-o.length/2,o.length/2,o.block[0],here.flatMap(q=>[q.x-q.w/2,q.x+q.w/2]),j%2?.5:-.5*r());
    for(let i=0;i<xs.length-1;i++){const x=(xs[i]+xs[i+1])/2;if(here.some(q=>Math.abs(x-q.x)<q.w/2))continue;P.push({pos:[x,m,0],size:[xs[i+1]-xs[i],y1-y0,o.thick],mat:o.mat,role:o.role,anchored:j===0,skin:1,info:{paint:o.paint}});}}
  return {pieces:P,size:[o.length,o.height,o.thick]};};

/* a house on pillars. floors, bays [along x, along z], bay [metres], height of a floor; the front looks along +z.
   Every load has its own way: slab -> beams -> pillars -> ground. The outer wall and the inner walls only hang on to them. */
B.frame=function(o){o=Object.assign({floors:4,bays:[4,3],bay:[4.2,4.6],height:3.2,ground:0,style:'plain',seed:1,pillar:.42,slab:.2,facade:'concrete',windows:.58,inner:.45,stuff:true,parapet:true,shop:false},o);const r=rng(o.seed*7+3),P=[],[nx,nz]=o.bays,[bx,bz]=o.bay,X=nx*bx,Z=nz*bz,c=o.pillar,gh=o.ground||o.height,yOf=f=>f===0?0:gh+(f-1)*o.height,sl=o.slab,bh=.42,bw=.3;
  const add=(x,y,z,sx,sy,sz,mat,role,e)=>{P.push(Object.assign({pos:[x,y,z],size:[sx,sy,sz],mat,role},e));return P.length-1;},px=i=>-X/2+i*bx,pz=j=>-Z/2+j*bz;
  const ft=o.facade==='glass'?.12:.22,out=c/2; // the slab ends flush with the pillars, the outer wall stands in front
  const cx=[-X/2-out],cz=[-Z/2-out];for(let i=0;i<nx;i++)cx.push(px(i)+bx*r.r(.24,.34),px(i)+bx*r.r(.68,.78));cx.push(X/2+out);for(let j=0;j<nz;j++)cz.push(pz(j)+bz*r.r(.24,.34),pz(j)+bz*r.r(.68,.78));cz.push(Z/2+out);
  for(let f=0;f<o.floors;f++){const y0=yOf(f),h=f===0?gh:o.height,y1=y0+h,top=y1-sl,mid=y0+(h-sl)*r.r(.42,.55),info={floor:f};
    for(let i=0;i<=nx;i++)for(let j=0;j<=nz;j++){const w2=c*(f===0?1.12:1);add(px(i),(y0+mid)/2,pz(j),w2,mid-y0,w2,'concrete','pillar',{anchored:f===0,info});add(px(i),(mid+top)/2,pz(j),c,top-mid,c,'concrete','pillar',{info});}
    for(let a=0;a<cx.length-1;a++)for(let b=0;b<cz.length-1;b++)add((cx[a]+cx[a+1])/2,y1-sl/2,(cz[b]+cz[b+1])/2,cx[a+1]-cx[a],sl,cz[b+1]-cz[b],'concrete','slab',{info});
    for(let j=0;j<=nz;j++)for(let i=0;i<nx;i++){const a=px(i)+c/2,b=px(i+1)-c/2,m=a+(b-a)*r.r(.38,.62);add((a+m)/2,top-bh/2,pz(j),m-a,bh,bw,'concrete','beam',{info});add((m+b)/2,top-bh/2,pz(j),b-m,bh,bw,'concrete','beam',{info});}
    for(let i=0;i<=nx;i++)for(let j=0;j<nz;j++){const a=pz(j)+c/2,b=pz(j+1)-c/2,m=a+(b-a)*r.r(.38,.62);add(px(i),top-bh/2,(a+m)/2,bw,bh,m-a,'concrete','beam',{info});add(px(i),top-bh/2,(m+b)/2,bw,bh,b-m,'concrete','beam',{info});}
    // outer wall: under the window, beside it, above it, the glass
    const sides=[{n:nx,b:bx,ax:0,s:1},{n:nx,b:bx,ax:0,s:-1},{n:nz,b:bz,ax:2,s:1},{n:nz,b:bz,ax:2,s:-1}];
    sides.forEach((S,si)=>{const len=S.n*S.b+2*out+(S.ax===0?2*ft:0),off=(S.ax===0?Z:X)/2+out+ft/2,per=o.perBay||2,n=S.n*per,w=len/n,shop=o.shop&&f===0&&(si===0||si===2),sill=shop?.45:o.facade==='glass'?.0:f===0?1:.85,wh=shop?h-1.25:o.facade==='glass'?h-.55:f===0?1.5:1.55,ww=shop?w*.86:o.facade==='glass'?w-.02:w*o.windows;
      const put=(u,y,su,sy,mat,role,e)=>{const pos=S.ax===0?[u,y,S.s*off]:[S.s*off,y,u];return add(...pos,S.ax===0?su:role==='glass'?.06:ft,sy,S.ax===0?(role==='glass'?.06:ft):su,mat,role,Object.assign({skin:S.s},e));};
      const fm=o.facade==='glass'?'steel':o.facade,I=k=>({info:{floor:f,side:si,part:k}}),A=f===0?{anchored:true}:{};
      if(sill>0)for(let k=0;k<n;k++){const door=f===0&&!shop&&si===0&&k===(n>>1);const u=-len/2+w*(k+.5);if(!door)put(u,y0+sill/2,w,sill,fm,'facade',Object.assign(I('sill'),A));}
      const lt=y1-(y0+sill+wh);for(let k=0;k<n;k++){const u=-len/2+w*(k+.5);put(u,y1-lt/2,w,lt,fm,'facade',I('lintel'));}
      const g=(w-ww);for(let k=0;k<=n;k++){const u=-len/2+w*k,e0=k===0?g/4:k===n?-g/4:0,s=k===0||k===n?g/2:g;if(g>.05)put(u+e0,y0+sill+wh/2,s,wh,fm,'facade',I('pier'));}
      for(let k=0;k<n;k++){const u=-len/2+w*(k+.5);put(u,y0+sill+wh/2,ww-.004,wh-.004,'glass','glass',I(shop?'shop':'window'));}});
    // inner walls under the beams, some with a door
    const iw=.12,low=top-bh;if(o.inner)for(let k=0;k<2;k++)for(let i=0;i<(k?nx-1:nx);i++)for(let j=0;j<(k?nz:nz-1);j++){if(r()>o.inner*(f===0?.5:1))continue;const span=(k?bz:bx)-c*1.12-.02,u0=(k?pz(j):px(i))+c*.56+.01,line=k?px(i+1):pz(j+1),n=3;for(let q=0;q<n;q++){if(q===1&&r()<.55)continue;const u=u0+span*(q+.5)/n,s=span/n-.004,hh=low-y0;if(k)add(line,y0+hh/2,u,iw,hh-.004,s,'plaster','inner',{info:{floor:f,part:'inner'}});else add(u,y0+hh/2,line,s,hh-.004,iw,'plaster','inner',{info:{floor:f,part:'inner'}});}}
    if(o.stuff&&f>0)for(let i=0;i<nx;i++)for(let j=0;j<nz;j++){if(r()<.3||o.core&&i===Math.floor(nx/2)&&j===Math.floor(nz/2))continue;const x=px(i)+bx*r.r(.35,.6),z=pz(j)+bz*r.r(.35,.65),kind=r()<.55?'bed':'closet',s=kind==='bed'?[1.5,.5,2]:[1.1,1.7,.5];add(x,y0+s[1]/2+.002,z,...s,kind==='bed'?'cloth':'wood','stuff',{info:{floor:f,part:kind},mass:kind==='bed'?70:80});}
    if(o.core){const i=Math.floor(nx/2),x0=px(i)+c/2+.25,x1=px(i+1)-c/2-.25,zc=pz(Math.floor(nz/2)),z0=zc+c/2+.25,z1=zc+bz-c/2-.25,t=.22;for(const s of [0,1])for(const yy of [0,1]){const hh=(h-sl)/2;add((x0+x1)/2,y0+hh*(yy+.5),s?z1:z0,x1-x0-2*t,hh,t,'concrete','core',{anchored:f===0&&!yy,info});add(s?x1-t/2:x0+t/2,y0+hh*(yy+.5),(z0+z1)/2,t,hh,z1-z0+t,'concrete','core',{anchored:f===0&&!yy,info});}}}
  const yt=yOf(o.floors-1)+(o.floors===1?gh:o.height),W2=X+2*out+2*ft,D2=Z+2*out+2*ft;
  if(o.parapet){const ph=o.parapetHeight||.75,n=nx*2,m=nz*2,add2=(x,z,sx,sz,sk)=>add(x,yt+ph/2,z,sx,ph,sz,o.facade==='glass'?'steel':o.facade,'facade',{skin:sk,info:{floor:o.floors,part:'parapet'}});for(let k=0;k<n;k++){const w=W2/n,u=-W2/2+w*(k+.5);add2(u,D2/2-ft/2-.0,w,ft,1);add2(u,-D2/2+ft/2,w,ft,-1);}for(let k=0;k<m;k++){const w=(D2-2*ft)/m,u=-D2/2+ft+w*(k+.5);add2(W2/2-ft/2,u,ft,w,1);add2(-W2/2+ft/2,u,ft,w,-1);}}
  if(o.roofStuff!==false){const n=2+(r()*3|0);for(let k=0;k<n;k++){const s=[r.r(1.2,2.2),r.r(.8,1.5),r.r(1.1,1.8)];add(X*(k/n-.38)+r(),yt+s[1]/2+.002,Z*r.r(-.25,.2),...s,'steel','roof',{info:{part:'box'},mass:s[0]*s[1]*s[2]*180});}}
  if(o.sign){const S=o.sign,n=S.length,sz=1.5,z=D2/2-.75,w=sz*.92;for(let k=0;k<n;k++){const u=(k-(n-1)/2)*w;add(u,yt+.6,z,.16,1.2,.16,'steel','roof',{info:{part:'post'}});add(u,yt+1.2+sz/2,z,w-.03,sz,.2,'steel','roof',{info:{part:'letter',letter:S[k]},mass:90,skin:1});}}
  return {pieces:P,size:[W2,yt,D2],floors:o.floors,options:o};};

// round chimney or tower out of rings of blocks, laid like bricks
B.tower=function(o){o=Object.assign({height:22,radius:1.9,top:1.35,sides:10,ring:1,wall:.34,mat:'brick',seed:1},o);const P=[],bonds=[],n=o.sides,m=Math.round(o.height/o.ring),da=2*Math.PI/n,rAt=y=>o.radius+(o.top-o.radius)*y/o.height;
  for(let j=0;j<m;j++)for(let i=0;i<n;i++){const y=(j+.5)*o.ring,R=rAt(y)-o.wall/2,a=(i+(j%2)*.5)*da,w=2*R*Math.tan(da/2)*.985;P.push({pos:[Math.sin(a)*R,y,Math.cos(a)*R],quat:[0,Math.sin(a/2),0,Math.cos(a/2)],size:[w,o.ring,o.wall],mat:o.mat,role:'wall',anchored:j===0,skin:1,info:{part:'ring',ring:j,of:m}});}
  for(let j=0;j<m;j++)for(let i=0;i<n;i++){const a=(i+(j%2)*.5+.5)*da,y=(j+.5)*o.ring,R=rAt(y)-o.wall/2;bonds.push({a:j*n+i,b:j*n+(i+1)%n,at:[Math.sin(a)*R,y,Math.cos(a)*R],n:[Math.cos(a),0,-Math.sin(a)],e:[0,1,0],d1:o.ring,area:o.ring*o.wall});
      if(j<m-1){const y1=(j+1)*o.ring,R1=rAt(y1)-o.wall/2;for(const s of [-1,1]){const a2=(i+(j%2)*.5+s*.25)*da,k=(j%2)?(s>0?(i+1)%n:i):(s>0?i:(i+n-1)%n);bonds.push({a:j*n+i,b:(j+1)*n+k,at:[Math.sin(a2)*R1,y1,Math.cos(a2)*R1],n:[0,1,0],e:[Math.cos(a2),0,-Math.sin(a2)],d1:R1*da/2,area:R1*da/2*o.wall});}}}
  return {pieces:P,bonds,size:[o.radius*2,o.height,o.radius*2]};};
// water tower: a round tank on legs with cross bars
B.tank=function(o){o=Object.assign({height:12,legs:6,radius:2.6,tank:3.4,seed:1},o);const P=[],n=o.legs,add=(x,y,z,s,mat,role,e)=>P.push(Object.assign({pos:[x,y,z],size:s,mat,role},e)),R=o.radius*.72,q=a=>({quat:[0,Math.sin(a/2),0,Math.cos(a/2)]}),lv=3;
  for(let i=0;i<4;i++){const x=(i&1?1:-1)*R,z=(i&2?1:-1)*R;for(let k=0;k<lv;k++){const h=o.height/lv;add(x,h*(k+.5),z,[.3,h,.3],'steel','pillar',{anchored:k===0,info:{part:'leg'}});}}
  for(let k=1;k<=lv;k++){const y=o.height/lv*k-.3;for(const s of [-1,1]){add(0,y,s*R,[2*R-.3,.2,.2],'steel','beam',{info:{part:'bar'}});add(s*R,y,0,[.2,.2,2*R-.3],'steel','beam',{info:{part:'bar'}});}}
  const D=o.radius*2,g=3;for(let i=0;i<g;i++)for(let j=0;j<g;j++)add((i-1)*D/g,o.height+.15,(j-1)*D/g,[D/g,.3,D/g],'steel','slab',{info:{part:'floor'}});
  for(let k=0;k<2;k++)for(let i=0;i<g;i++)for(let j=0;j<g;j++)add((i-1)*D/g,o.height+.3+o.tank/2*(k+.5),(j-1)*D/g,[D/g,o.tank/2,D/g],'wood','wall',{mass:1500,info:{part:'tank',i:i-1,j:j-1,k}});
  void q;void n;return {pieces:P,size:[D,o.height+o.tank,D]};};
B.bridge=function(o){o=Object.assign({span:12,spans:3,width:6,height:5,seed:1},o);const P=[],r=rng(o.seed),L=o.span*o.spans,add=(x,y,z,s,role,e)=>P.push(Object.assign({pos:[x,y,z],size:s,mat:'concrete',role},e)),g=.7,d=.3,yb=o.height;
  for(let i=0;i<=o.spans;i++){const x=-L/2+i*o.span,e=i===0||i===o.spans,xx=x+(i===0?.5:i===o.spans?-.5:0);for(const z of [-1,1])for(let k=0;k<2;k++)add(xx,(yb-g-.5)*(k+.5)/2,z*o.width*.3,[.9,(yb-g-.5)/2,.9],'pillar',{anchored:k===0});add(xx,yb-g-.25,0,[1,.5,o.width],'beam',{anchored:e});}
  const n=Math.round(L/2.4);for(const z of [-1,1]){let x=-L/2;for(let k=0;k<n;k++){const w=L/n;add(x+w/2,yb-g/2,z*o.width*.3,[w,g,.5],'beam');x+=w;}}
  for(let k=0;k<n;k++)for(let j=0;j<3;j++)add(-L/2+L/n*(k+.5),yb+d/2,(j-1)*o.width/3,[L/n,d,o.width/3],'slab');
  for(let k=0;k<n;k++)for(const z of [-1,1])add(-L/2+L/n*(k+.5),yb+d+.4,z*(o.width/2-.1),[L/n-.01,.8,.2],'facade',{skin:z});void r;return {pieces:P,size:[L,yb+1.2,o.width]};};
Object.assign(BreakKit,B,{TABLE,SHAPES,PATTERNS,SHRINK,materials:MATS,rng});
if(typeof module!=='undefined'&&module.exports)module.exports=BreakKit;root.BreakKit=BreakKit;
})(typeof window!=='undefined'?window:globalThis);
