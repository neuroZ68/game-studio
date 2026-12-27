/* fx_kit.js: explosions, particles and impacts on top of light_kit.js. Plain WebGL2, no libraries, no files to load. MIT licence.
   const fx = FxKit(kit, {ground:(x,z)=>0, isWater:(x,z)=>false, wind:[.6,0,.2]});
   const h = fx.play('boom', {pos:[0,0,0], dir:[0,1,0], along:[0,0,-1], scale:1});   // dir: surface normal, along: flight of the shell
   fx.play('cannon', {pos:muzzle, dir:barrel, scale:1});   // a gun of some 90 mm; 'muzzle' is a rifle
   fx.play('tracer', {pos:from, to:target, speed:800, drop:9.8});   // m/s and m/s2; left out: 240 and a straight line. It leaves so that it arrives at 'to', after distance / speed seconds
   h.pos[0] = 3; h.stop();                       // endless ones (fire, chimney, wheelDust, rain) can be moved and ended
   each frame: fx.update(dt);  kit.camera({eye: eye + fx.shake.x ...});  kit.render(t);
   fx.layer('smoke', false)  fx.reduced = true  fx.puff = .5 (how much sun smoke and dust take; left out: less by itself when the sun is stronger than 2.3)
   fx.onSound = (name, delay, distance, gain, pos) => ...  fx.onHit = (kind, x,y,z, speed) => ...
   Metres and seconds. Particles here are looks, not game rules: damage and penetration belong elsewhere. Needs light_kit.js with kit.overlay. */
(function (root) {
'use strict';
const TEX={puff:0,wisp:4,flame:6,spark:8,flash:9,ring:10,drop:11,soft:12,shard:13},TEXN={puff:4,wisp:2,flame:2},LAYERS=14,TS=128;

/* ---------- THE TABLE. One line per layer, in the order in which it starts.
   at start (s) | over how long it is given off (s), 0 = all at once, 'on' = until stop() | n how many (with 'on': per second) | tex picture
   as  p particle (default), bits solid chips, light, shock, mark, shake, sound
   way 'face' to the camera, 'long' drawn out along its flight, 'flat' lying on the ground | add: adds light (true) or covers (false)
   go  where to: n surface normal, r mirrored flight, a along the flight, b back, up | cone half angle in degrees, 'disc' = all round, along the surface
   speed m/s | drag 1/s | lift m/s2 (negative falls) | life s | size [start, end] m | grow 1 even, 3 fast at first
   heat glow at start: for covering ones 1 = yellow-white fire, .4 = dark red; for adding ones plain brightness | cool: how fast it fades over the life
   color [start, end] | alpha | erode [start, end]: the picture is eaten away from its thin parts | from radius of the source | up metres above the source, or 'ground'; reach: with 'ground', nothing if the source is higher than that */
const RECIPES={
boom:[
 {layer:'light',as:'light',at:0,color:'#ffae62',power:160,radius:55,fall:[.07,.42],up:2.2},
 {layer:'flash',at:0,n:1,tex:'flash',add:true,size:[3.2,6],life:[.075,.075],heat:16,cool:3,color:['#fff2d8','#ffc27a'],up:1.2},
 {layer:'flash',at:0,n:1,tex:'soft',add:true,size:[6,10],life:[.18,.18],heat:.9,cool:3,color:['#ffb060','#ff7a30'],up:1.4},
 {layer:'fireball',at:0,n:46,tex:'puff',go:'up',cone:92,speed:[4,19],drag:5.2,lift:3,life:[.55,1.25],size:[.7,2.5],heat:1.2,cool:2.7,color:['#2c2520','#1d1916'],alpha:1,erode:[.02,.7],spin:1.3,from:.5,up:.5},
 {layer:'fireball',at:.04,over:.12,n:18,tex:'puff',go:'up',cone:24,speed:[9,17],drag:3.2,lift:3,life:[.7,1.4],size:[.6,2.3],heat:1.15,cool:2.6,color:['#2c2520','#1d1916'],alpha:1,erode:[.02,.7],spin:1.3,from:.4,up:.6},
 {layer:'blast',as:'shock',at:0,speed:85,life:.32,width:1.6,power:.030},
 {layer:'sparks',at:0,n:150,tex:'spark',way:'long',add:true,go:'up',cone:86,speed:[9,38],drag:1.2,lift:-9.8,life:[.5,2],size:[.026,.012],stretch:.032,heat:6.4,cool:2.6,color:['#ffb458','#ff3c08'],bounce:.35,up:.4},
 {layer:'debris',as:'bits',at:.01,n:32,go:'up',cone:66,speed:[7,20],size:[.08,.27],life:[5,8],color:['#4a3c30','#6b5a48','#38322c'],trail:'trail',trailFor:1.3,bounce:.35},
 {layer:'dust',at:.03,n:60,tex:'wisp',cone:'disc',speed:[6,25],drag:2.7,lift:.12,life:[1.7,4],size:[.6,3],color:['#a58a68','#8f7b60'],alpha:.4,erode:[.05,.8],spin:.5,from:1,up:.3},
 {layer:'smoke',at:.09,over:.9,n:70,tex:'puff',go:'up',cone:62,speed:[1.5,5.5],drag:1.5,lift:1.6,life:[2.6,5.6],size:[1.2,3.7],heat:.62,cool:11,color:['#2b2622','#8d847a'],alpha:.92,erode:[.02,.95],spin:.55,turb:.9,from:1.3,up:1.3},
 {layer:'scorch',as:'mark',at:.05,size:3.3,life:90,ember:3.2},
 {layer:'falling',as:'bits',at:.02,n:70,go:'up',cone:24,speed:[11,19],size:[.025,.07],life:[6,8],color:['#5a4836','#3e342a'],puff:true,bounce:.2},
 {layer:'falling',at:.5,over:1.8,n:46,tex:'spark',way:'long',add:true,go:'up',cone:70,speed:[1,3.4],drag:.6,lift:.7,life:[1.2,3.2],size:[.022,.014],stretch:.03,heat:2.2,cool:2,color:['#ffb458','#ff3c08'],turb:3,from:1.6,up:2},
 {as:'shake',layer:'shake',at:0,power:1,reach:75},{as:'sound',layer:'sound',at:0,name:'boom',power:1}],
grenade:[
 {layer:'light',as:'light',at:0,color:'#ffc48a',power:50,radius:28,fall:[.04,.16],up:.8},
 {layer:'flash',at:0,n:1,tex:'flash',add:true,size:[1.364,2.48],life:[.05,.05],heat:11.2,cool:2,color:['#fff2d8','#ffd09a'],up:.4},
 {layer:'fireball',at:0,n:14,tex:'puff',go:'up',cone:95,speed:[3,10],drag:7,lift:1,life:[.18,.4],size:[.3,1],heat:1.2,cool:3,color:['#4a443e','#6a625a'],alpha:1,erode:[.05,.75],from:.2,up:.3},
 {layer:'blast',as:'shock',at:0,speed:80,life:.16,width:.9,power:.018},
 {layer:'sparks',at:0,n:60,tex:'spark',way:'long',add:true,go:'up',cone:88,speed:[12,40],drag:2,lift:-9.8,life:[.2,.7],size:[.016,.008],stretch:.025,heat:4.9,cool:3,color:['#ffb458','#ff3c08'],bounce:.3,up:.2},
 {layer:'dust',at:.01,n:30,tex:'wisp',cone:'disc',speed:[3,13],drag:3.6,lift:.1,life:[1,2.4],size:[.35,1.7],color:['#a58a68','#8f7b60'],alpha:.6,erode:[.05,.8],from:.4,up:.2},
 {layer:'smoke',at:.03,over:.1,n:22,tex:'puff',go:'up',cone:70,speed:[1,5],drag:2.4,lift:.7,life:[1.4,3],size:[.4,1.6],heat:.3,cool:14,color:['#5a524a','#8a8278'],alpha:.8,erode:[.05,.88],spin:.6,turb:.5,from:.4,up:.5},
 {layer:'debris',as:'bits',at:0,n:26,go:'up',cone:70,speed:[5,14],size:[.02,.06],life:[3,5],color:['#5a4836','#3e342a'],bounce:.3},
 {layer:'scorch',as:'mark',at:.02,size:1.1,life:60},{as:'shake',layer:'shake',at:0,power:.55,reach:35},{as:'sound',layer:'sound',at:0,name:'crack',power:.7}],
muzzle:[
 {layer:'light',as:'light',at:0,color:'#ffc27a',power:14,radius:12,fall:[.018,.03],up:0,ahead:.3},
 {layer:'flash',at:0,n:2,tex:'flash',add:true,size:[0.099,0.248],life:[.035,.045],heat:6.16,cool:1,color:['#fff0cc','#ffb050'],ahead:.10},
 {layer:'flash',at:0,n:4,tex:'flame',way:'long',add:true,cone:7,speed:[5,12],life:[.03,.05],size:[.07,.13],stretch:.045,heat:16,cool:1,color:['#ffe2a8','#ff9a40'],ahead:.05},
 {layer:'sparks',at:0,n:9,tex:'spark',way:'long',add:true,cone:16,speed:[8,26],drag:3,lift:-9.8,life:[.08,.3],size:[.007,.004],stretch:.02,heat:3.4,cool:2,color:['#ffb458','#ff3c08']},
 {layer:'smoke',at:.015,over:.05,n:7,tex:'wisp',cone:12,speed:[1.5,5],drag:5,lift:.35,life:[.5,1.3],size:[.08,.6],color:['#b8b0a4','#a8a298'],alpha:.28,erode:[.05,.85],turb:.3},
 {layer:'debris',as:'bits',at:.02,n:1,go:'side',cone:14,speed:[2,3],size:[.012,.014],shape:'case',life:[4,5],color:['#d8a848'],bounce:.45},
 {as:'sound',layer:'sound',at:0,name:'shot',power:.5}],
cannon:[
 {layer:'light',as:'light',at:0,color:'#ffb56a',power:95,radius:34,fall:[.035,.10],ahead:1.2},
 {layer:'flash',at:0,n:1,tex:'flash',add:true,size:[1.6,2.7],life:[.06,.06],heat:13,cool:2,color:['#fff2d8','#ffb866'],ahead:.6},
 {layer:'flash',at:0,n:8,tex:'flame',way:'long',add:true,cone:9,speed:[24,58],drag:6,life:[.06,.11],size:[.28,.5],stretch:.045,heat:12,cool:1,color:['#ffe2a8','#ff8a30'],ahead:.3},
 {layer:'fireball',at:0,n:16,tex:'puff',cone:16,speed:[8,34],drag:7.5,lift:1,life:[.18,.42],size:[.28,1.15],heat:1.25,cool:3,color:['#4a443e','#7a7066'],erode:[.04,.75],ahead:.2},
 {layer:'blast',as:'shock',at:0,speed:60,life:.16,width:1.1,power:.018},
 {layer:'sparks',at:0,n:34,tex:'spark',way:'long',add:true,cone:18,speed:[18,70],drag:2.6,lift:-9.8,life:[.15,.6],size:[.016,.008],stretch:.02,heat:5,cool:2.4,color:['#ffb458','#ff3c08']},
 {layer:'smoke',at:.02,over:.10,n:26,tex:'puff',cone:15,speed:[3,22],drag:3.6,lift:.5,life:[1.2,3.2],size:[.45,2.3],heat:.1,cool:20,color:['#a59d92','#c4beb4'],alpha:.40,erode:[.05,.9],spin:.5,turb:.5},
 {layer:'dust',at:.03,n:44,tex:'wisp',cone:'disc',go:'up',speed:[4,17],drag:3.2,lift:.15,life:[1,2.8],size:[.5,2.4],color:['#a89a84','#c2b7a4'],alpha:.42,erode:[.05,.85],up:'ground',from:1.6,reach:4},
 {as:'shake',layer:'shake',at:0,power:.6,reach:45},{as:'sound',layer:'sound',at:0,name:'cannon',power:.9}],
tracer:[
 {layer:'flash',at:0,n:1,tex:'spark',way:'long',add:true,cone:0,speed:[240,240],life:[.4,.4],size:[.03,.03],stretch:.011,heat:11.5,cool:.4,color:['#ffb458','#ff3c08'],stopAt:true},
 {layer:'smoke',at:0,over:'path',n:70,tex:'soft',way:'long',go:'a',cone:0,speed:[.02,.03],stretch:34,windy:0,life:[.4,1],size:[.02,.10],color:['#d8d0c4','#c0b8ac'],alpha:.16}],
hitWood:[
 {layer:'debris',as:'bits',at:0,n:12,cone:42,speed:[2,8],size:[.012,.03],shape:'sliver',life:[3,5],color:['#c79a62','#a5784c','#e0bd86'],bounce:.25},
 {layer:'dust',at:0,n:9,tex:'wisp',cone:34,speed:[1,5],drag:6,lift:.1,life:[.5,1.2],size:[.05,.5],color:['#c8a878','#b89a70'],alpha:.5,erode:[.05,.85]},
 {layer:'scorch',as:'mark',at:0,size:.035,kind:1,color:'#1a120a',edge:'#e0bd86',life:90},{as:'sound',layer:'sound',at:0,name:'knock',power:.3}],
hitStone:[
 {layer:'flash',at:0,n:1,tex:'flash',add:true,size:[0.05,0.124],life:[.03,.03],heat:3.36,color:['#ffe6c0','#ffb060']},
 {layer:'sparks',at:0,n:8,tex:'spark',way:'long',add:true,cone:65,speed:[4,14],drag:2,lift:-9.8,life:[.08,.35],size:[.006,.003],stretch:.02,heat:3,cool:2,color:['#ffb458','#ff3c08'],bounce:.3},
 {layer:'debris',as:'bits',at:0,n:14,cone:55,speed:[2,9],size:[.01,.035],life:[3,5],color:['#a8a29a','#8a857e','#c0bab0'],bounce:.35},
 {layer:'dust',at:0,n:14,tex:'wisp',cone:32,speed:[1.5,8],drag:6,lift:.05,life:[.6,1.6],size:[.06,.75],color:['#c4beb4','#aaa49a'],alpha:.62,erode:[.03,.85]},
 {layer:'scorch',as:'mark',at:0,size:.05,kind:1,color:'#4a4640',edge:'#d8d2c8',life:90},{as:'sound',layer:'sound',at:0,name:'crack',power:.3}],
hitMetal:[
 {layer:'light',as:'light',at:0,color:'#ffd49a',power:2,radius:6,fall:[.02,.05],up:0,ahead:.45},
 {layer:'flash',at:0,n:1,tex:'flash',add:true,size:[0.087,0.211],life:[.035,.035],heat:7.28,color:['#fff4dc','#ffc070']},
 {layer:'sparks',at:0,n:34,tex:'spark',way:'long',add:true,go:'r',cone:46,speed:[5,22],drag:1.6,lift:-9.8,life:[.15,.8],size:[.008,.004],stretch:.022,heat:5.6,cool:2.4,color:['#ffb458','#ff3c08'],bounce:.45},
 {layer:'smoke',at:0,n:4,tex:'wisp',cone:30,speed:[.4,2],drag:5,lift:.3,life:[.4,.9],size:[.04,.35],color:['#b8b4ae','#9a968f'],alpha:.25,erode:[.05,.85]},
 {layer:'scorch',as:'mark',at:0,size:.03,kind:1,color:'#0c0c0c',edge:'#d8dce0',life:90,ember:.25},{as:'sound',layer:'sound',at:0,name:'ping',power:.35}],
hitEarth:[
 {layer:'debris',as:'bits',at:0,n:18,cone:24,speed:[2.5,8],size:[.012,.04],life:[3,5],color:['#5a4836','#3e342a','#6e5a42'],bounce:.12},
 {layer:'dust',at:0,n:20,tex:'wisp',cone:13,speed:[1.5,8],drag:4.4,lift:-1.5,life:[.4,1],size:[.05,.34],color:['#6e5a42','#8a7456'],alpha:.85,erode:[.05,.85]},
 {layer:'dust',at:.03,n:8,tex:'wisp',cone:50,speed:[.6,2.5],drag:3,lift:.1,life:[1,2.2],size:[.15,.95],color:['#a58a68','#96805f'],alpha:.4,erode:[.05,.85]},
 {layer:'scorch',as:'mark',at:0,size:.10,kind:1,color:'#2a2018',edge:'#4a3a2a',life:60},{as:'sound',layer:'sound',at:0,name:'thud',power:.3}],
hitWater:[
 {layer:'dust',at:0,n:16,tex:'drop',cone:6,speed:[1.5,6.5],drag:.8,lift:-9.8,life:[.4,.95],size:[.05,.20],color:['#c4d2da','#aebfc9'],alpha:.7,erode:[.0,.75]},
 {layer:'sparks',at:0,n:22,tex:'drop',cone:26,speed:[2,5.5],lift:-9.8,life:[.4,1],size:[.02,.05],color:['#e8f2f6','#d0e0e8'],alpha:.9,erode:[0,.5]},
 {layer:'ring',at:.02,n:1,tex:'ring',way:'flat',cone:0,speed:[0,0],life:[1.3,1.3],size:[.08,1],grow:1.6,color:['#dfeaf0','#b8ccd8'],alpha:.5,up:.015},
 {layer:'ring',at:.22,n:1,tex:'ring',way:'flat',cone:0,speed:[0,0],life:[1.2,1.2],size:[.05,.7],grow:1.6,color:['#dfeaf0','#b8ccd8'],alpha:.35,up:.015},{as:'sound',layer:'sound',at:0,name:'plop',power:.25}],
shellBounce:[
 {layer:'light',as:'light',at:0,color:'#ffd49a',power:40,radius:16,fall:[.03,.09],up:0,ahead:.4},
 {layer:'flash',at:0,n:1,tex:'flash',add:true,size:[0.372,0.93],life:[.05,.05],heat:10.08,color:['#fff4dc','#ffc070']},
 {layer:'flash',at:0,n:1,tex:'spark',way:'long',add:true,go:'r',cone:3,speed:[110,110],life:[.5,.5],size:[.05,.03],stretch:.014,heat:7.5,cool:1.5,color:['#ffb458','#ff3c08'],lift:-6},
 {layer:'sparks',at:0,n:90,tex:'spark',way:'long',add:true,go:'r',cone:22,speed:[10,45],drag:1.6,lift:-9.8,life:[.2,1.1],size:[.014,.006],stretch:.022,heat:6.4,cool:2.4,color:['#ffb458','#ff3c08'],bounce:.45},
 {layer:'sparks',at:0,n:40,tex:'spark',way:'long',add:true,cone:75,speed:[4,16],drag:1.6,lift:-9.8,life:[.2,.8],size:[.010,.005],stretch:.022,heat:4.9,cool:2.4,color:['#ffb458','#ff3c08'],bounce:.45},
 {layer:'smoke',at:0,n:10,tex:'wisp',go:'r',cone:30,speed:[1,8],drag:5,lift:.4,life:[.6,1.5],size:[.15,1.1],color:['#a8a49c','#8f8b84'],alpha:.4,erode:[.05,.85]},
 {layer:'scorch',as:'mark',at:0,size:.16,kind:1,color:'#8f979c',edge:'#2a2c2e',life:90,ember:.5},{as:'shake',layer:'shake',at:0,power:.25,reach:25},{as:'sound',layer:'sound',at:0,name:'clang',power:.8}],
shellThrough:[
 {layer:'light',as:'light',at:0,color:'#ffd49a',power:55,radius:16,fall:[.03,.12],up:0,ahead:.4},
 {layer:'flash',at:0,n:1,tex:'flash',add:true,size:[0.31,0.744],life:[.05,.05],heat:11.2,color:['#fff4dc','#ffc070']},
 {layer:'sparks',at:0,n:46,tex:'spark',way:'long',add:true,go:'b',cone:34,speed:[5,20],drag:1.8,lift:-9.8,life:[.15,.7],size:[.012,.005],stretch:.022,heat:5.6,cool:2.4,color:['#ffb458','#ff3c08'],bounce:.4},
 {layer:'sparks',at:.012,n:130,tex:'spark',way:'long',add:true,go:'a',cone:17,speed:[12,55],drag:1.6,lift:-9.8,life:[.2,1.1],size:[.016,.007],stretch:.024,heat:7.1,cool:2.2,color:['#ffb458','#ff3c08'],bounce:.4,exit:true},
 {layer:'debris',as:'bits',at:.012,n:12,go:'a',cone:20,speed:[8,24],size:[.03,.09],life:[4,6],color:['#3a3c3e','#55585a'],trail:'trail',trailFor:.5,bounce:.4,exit:true},
 {layer:'fireball',at:.02,n:10,tex:'puff',go:'a',cone:16,speed:[3,14],drag:6,lift:1,life:[.25,.5],size:[.25,1],heat:1.1,cool:3,color:['#2c2520','#3a332d'],alpha:1,erode:[.05,.75],exit:true},
 {layer:'smoke',at:.12,over:2.6,n:34,tex:'puff',cone:16,speed:[.6,1.8],drag:1.2,lift:1,life:[1,2.4],size:[.12,1],color:['#1c1a18','#4a4641'],alpha:.75,erode:[.04,.88],turb:.4,from:.03},
 {layer:'smoke',at:.05,n:14,tex:'puff',go:'a',cone:24,speed:[2,9],drag:3.2,lift:.8,life:[1,2.6],size:[.3,1.7],color:['#26221f','#55504a'],alpha:.8,erode:[.04,.88],turb:.4,exit:true},
 {layer:'scorch',as:'mark',at:0,size:.13,kind:1,color:'#050505',edge:'#6a6e72',life:90,ember:2.6},{as:'shake',layer:'shake',at:0,power:.3,reach:25},{as:'sound',layer:'sound',at:0,name:'clang',power:1}],
shellBlow:[
 {layer:'light',as:'light',at:0,color:'#ffae62',power:130,radius:45,fall:[.06,.9],up:1.2},
 {layer:'flash',at:0,n:1,tex:'flash',add:true,size:[2.4,4.6],life:[.06,.06],heat:16,cool:3,color:['#fff2d8','#ffc27a'],up:.6},
 {layer:'fireball',at:0,n:26,tex:'puff',go:'up',cone:85,speed:[4,15],drag:5.5,lift:3,life:[.4,.9],size:[.5,1.8],heat:1.3,cool:2.8,color:['#2c2520','#1d1916'],alpha:1,erode:[.02,.7],spin:1.2,from:.5,up:.4},
 {layer:'fireball',at:.10,over:1.5,n:120,tex:'puff',go:'up',cone:7,speed:[13,22],drag:1.5,lift:4,life:[.35,.8],size:[.25,1.7],heat:1.4,cool:2.3,color:['#2c2520','#1a1614'],alpha:.95,erode:[.02,.75],spin:1.4,from:.16,up:.9},
 {layer:'blast',as:'shock',at:0,speed:85,life:.28,width:1.3,power:.026},
 {layer:'sparks',at:0,over:.5,n:190,tex:'spark',way:'long',add:true,go:'up',cone:60,speed:[8,32],drag:1.2,lift:-9.8,life:[.5,1.8],size:[.020,.010],stretch:.028,heat:6,cool:2.4,color:['#ffb458','#ff3c08'],bounce:.4,up:.8},
 {layer:'debris',as:'bits',at:.01,n:26,go:'up',cone:60,speed:[7,18],size:[.05,.2],life:[5,8],color:['#2e3032','#45484a','#4a4f3a'],trail:'trail',trailFor:1.1,bounce:.35,up:.6},
 {layer:'dust',at:.04,n:34,tex:'wisp',cone:'disc',speed:[5,17],drag:2.8,lift:.12,life:[1.5,3.4],size:[.5,2.6],color:['#a58a68','#8f7b60'],alpha:.5,erode:[.05,.8],from:1.4,up:'ground'},
 {layer:'smoke',at:.35,over:5,n:120,tex:'puff',go:'up',cone:22,speed:[2,5],drag:.9,lift:1.5,life:[2.8,5.4],size:[.7,3.2],heat:.6,cool:12,color:['#1c1917','#6a625a'],alpha:.95,erode:[.02,.88],spin:.5,turb:.9,from:.5,up:.8},
 {as:'shake',layer:'shake',at:0,power:.9,reach:65},{as:'sound',layer:'sound',at:0,name:'boom',power:.9}],
fire:[
 {layer:'light',as:'light',at:0,over:'on',color:'#ff9a48',power:3.4,radius:11,flicker:.35,up:.9},
 {layer:'fireball',at:0,over:'on',n:46,tex:'flame',go:'up',cone:10,speed:[.6,1.5],drag:.6,lift:2.6,life:[.45,.95],size:[.38,.16],grow:1,heat:1.0,cool:1.7,color:['#2a1c12','#1a120c'],alpha:.9,erode:[.02,.8],turb:1.2,from:.26,up:.12,spin:.25,upright:true},
 {layer:'fireball',at:0,over:'on',n:9,tex:'soft',add:true,go:'up',cone:10,speed:[.1,.4],life:[.3,.5],size:[.8,1],heat:.55,cool:1,color:['#ff8a3a','#ff6a20'],from:.1,up:.35},
 {layer:'sparks',at:0,over:'on',n:11,tex:'spark',way:'long',add:true,go:'up',cone:24,speed:[1,2.6],drag:.4,lift:1.6,life:[.8,2.2],size:[.010,.006],stretch:.03,heat:3.4,cool:2,color:['#ffb458','#ff3c08'],turb:3.5,from:.2,up:.4},
 {layer:'smoke',at:.2,over:'on',n:9,tex:'puff',go:'up',cone:12,speed:[1,1.8],drag:.4,lift:.7,life:[2,4],size:[.35,1.9],color:['#1a1715','#4a453f'],alpha:.5,erode:[.05,.9],spin:.4,turb:.5,from:.18,up:1.1}],
chimney:[
 {layer:'smoke',at:0,over:'on',n:9,tex:'puff',go:'up',cone:8,speed:[.8,1.4],drag:.35,lift:.32,life:[4,7.5],size:[.16,1.7],grow:1.4,color:['#8d8880','#b8b2a8'],alpha:.55,erode:[.04,.92],spin:.35,turb:.35,windy:1,from:.05}],
wheelDust:[
 {layer:'dust',at:0,over:'on',n:34,tex:'wisp',cone:48,speed:[.6,2.6],drag:2.2,lift:.12,life:[.9,2.6],size:[.18,1.5],color:['#b0946e','#9c8566'],alpha:.42,erode:[.05,.85],spin:.6,from:.12,up:.05},
 {layer:'debris',at:0,over:'on',n:22,tex:'shard',cone:30,speed:[2,5],lift:-9.8,life:[.3,.7],size:[.012,.010],color:['#5a4836','#4a3c2e'],alpha:1,bounce:.2,spin:9}],
splash:[
 {layer:'dust',at:0,n:44,tex:'drop',go:'up',cone:8,speed:[3,12],drag:.7,lift:-9.8,life:[.7,1.8],size:[.25,.95],color:['#c4d2da','#a8bac4'],alpha:.7,erode:[0,.8],from:.2},
 {layer:'dust',at:.02,n:40,tex:'wisp',go:'up',cone:24,speed:[2,10],drag:2,lift:-3.5,life:[.8,1.9],size:[.3,1.5],color:['#ccd8de','#b4c4cc'],alpha:.45,erode:[.05,.85],from:.4},
 {layer:'sparks',at:0,n:90,tex:'drop',go:'up',cone:46,speed:[3,10],drag:.3,lift:-9.8,life:[.7,1.8],size:[.03,.10],color:['#eef6fa','#d0e0e8'],alpha:.9,erode:[0,.4],from:.3},
 ...[0,.18,.42].map((t,i)=>({layer:'ring',at:.03+t,n:1,tex:'ring',way:'flat',cone:0,speed:[0,0],life:[2.4,2.4],size:[.4,4.2-i],grow:1.7,color:['#e4eef2','#b0c4d0'],alpha:.6-.14*i,up:.02})),
 {layer:'ring',at:.1,n:16,tex:'wisp',way:'flat',cone:'disc',speed:[1,3.4],drag:2,life:[1.6,3.2],size:[.4,1.3],color:['#eef4f6','#d0dce2'],alpha:.4,erode:[.1,.9],up:.02,from:.4},{as:'sound',layer:'sound',at:0,name:'splash',power:.5}],
wireSparks:[
 {layer:'light',as:'light',at:0,over:'on',color:'#a8ccff',power:9,radius:10,pulse:true,up:0},
 {layer:'flash',at:0,over:'on',n:26,tex:'flash',add:true,cone:180,speed:[0,.3],life:[.03,.05],size:[0.062,0.211],heat:7.28,cool:1,color:['#dcebff','#8ab8ff'],pulse:true},
 {layer:'sparks',at:0,over:'on',n:420,tex:'spark',way:'long',add:true,cone:62,speed:[1.5,7],drag:.5,lift:-9.8,life:[.5,1.4],size:[.007,.004],stretch:.022,heat:5.6,cool:2.2,color:['#ffb458','#ff3c08'],bounce:.42,pulse:true},
 {layer:'smoke',at:0,over:'on',n:22,tex:'wisp',go:'up',cone:30,speed:[.2,.7],drag:2,lift:.4,life:[.8,1.6],size:[.05,.45],color:['#b0b4ba','#9a9ea4'],alpha:.28,erode:[.05,.88],pulse:true}],
magic:[
 {layer:'light',as:'light',at:0,color:'#9a6cff',power:30,radius:14,fall:[.25,.7],rise:.35,up:1},
 {layer:'sparks',at:0,n:90,tex:'spark',way:'long',add:true,cone:180,inward:1.9,life:[.30,.36],size:[.018,.03],stretch:.03,heat:2.34,cool:-1,color:['#4ad8ff','#c89aff'],up:1},
 {layer:'flash',at:.34,n:1,tex:'flash',add:true,size:[0.744,1.86],life:[.10,.10],heat:5.6,cool:2,color:['#f0e4ff','#a070ff'],up:1},
 {layer:'ring',at:.34,n:1,tex:'ring',way:'flat',add:true,cone:0,speed:[0,0],life:[.6,.6],size:[.3,3.4],heat:7,cool:3,color:['#c8a8ff','#5a48ff'],up:.05},
 {layer:'blast',as:'shock',at:.34,speed:14,life:.35,width:.7,power:.022,up:1},
 {layer:'sparks',at:.34,n:130,tex:'spark',way:'long',add:true,cone:180,speed:[2,11],drag:2.8,lift:.6,life:[.6,1.9],size:[.020,.008],stretch:.03,heat:4.68,cool:2.4,color:['#e8d4ff','#4a7cff'],turb:4,up:1},
 {layer:'smoke',at:.36,n:18,tex:'wisp',add:true,cone:180,speed:[.6,3.4],drag:2.4,lift:.4,life:[.8,2],size:[.5,2.1],heat:.55,cool:2.4,color:['#8a5cff','#3a5cff'],erode:[.05,.85],spin:.8,up:1},{as:'sound',layer:'sound',at:.34,name:'chime',power:.5}],
rain:[
 {layer:'rain',at:0,over:'on',n:1500,tex:'spark',way:'long',go:'down',cone:1.5,speed:[8.5,10.5],life:[1.4,1.4],size:[.006,.006],stretch:.034,add:true,heat:.42,cool:0,color:['#b8c8dc','#b8c8dc'],alpha:1,box:[13,7,13],hit:'drip',windy:.35}],
beginner:[ // the usual first try, kept for comparison
 {layer:'fireball',at:0,n:140,tex:'soft',add:true,cone:180,speed:[1,6],life:[1.2,1.8],size:[.5,.5],grow:1,heat:1.6,cool:1.2,color:['#ff8a00','#ff5a00'],up:1.5}]
};
const SMALL={ // given off by bits, chips and rain on their way
 trail:{tex:'wisp',cone:180,speed:[0,.7],drag:1.5,lift:.4,life:[.35,1.5],size:[.07,.55],heat:.6,cool:14,color:['#4a433c','#8d857b'],alpha:.42,erode:[.02,.9],spin:.8,turb:.6,layer:'debris'},
 puff:{tex:'wisp',go:'up',cone:60,speed:[.3,1],drag:3,lift:.1,life:[.4,1],size:[.06,.42],color:['#a58a68','#96805f'],alpha:.4,erode:[.05,.85],layer:'falling'},
 drip:{tex:'ring',way:'flat',cone:0,speed:[0,0],life:[.24,.38],size:[.02,.16],grow:1.5,add:true,heat:.6,cool:1,color:['#c8d6e4','#a8b8c8'],alpha:1,up:.012,layer:'rain'},
 drop:{tex:'drop',go:'up',cone:20,add:true,speed:[.5,1.1],lift:-9.8,life:[.10,.2],size:[.02,.07],heat:.5,cool:1,color:['#c8d6e4','#a8b8c8'],alpha:1,layer:'rain'},
 plop:{tex:'drop',go:'up',cone:14,speed:[1.5,3.5],lift:-9.8,life:[.3,.6],size:[.05,.22],color:['#dfeaf0','#c8d8e2'],alpha:.7,erode:[0,.7],layer:'falling'}};

// ---------- pictures made in code: r,g = fake normal, b = inner detail, a = thickness ----------
let ART=null;
function art(){if(ART)return ART;const S=TS,out=new Uint8Array(S*S*4*LAYERS);let sd=5;const R=()=>{sd=(Math.imul(sd,1664525)+1013904223)|0;return (sd>>>0)/4294967296;};
  const cloud=(f,oct,sx)=>{const o=new Float32Array(S*S);let amp=1,sum=0;for(let k=0;k<oct;k++,f*=2,amp*=.5){sum+=amp;const fx=f*(sx||1),L=new Float32Array(fx*f).map(R);for(let y=0;y<S;y++)for(let x=0;x<S;x++){const X=x/S*fx,Y=y/S*f,i=X|0,j=Y|0,u=X-i,v=Y-j,a=u*u*(3-2*u),b=v*v*(3-2*v),i1=(i+1)%fx,j1=(j+1)%f;o[y*S+x]+=amp*((L[j*fx+i]*(1-a)+L[j*fx+i1]*a)*(1-b)+(L[j1*fx+i]*(1-a)+L[j1*fx+i1]*a)*b);}}for(let i=0;i<o.length;i++)o[i]/=sum;return o;};
  const blur=(h,r)=>{let a=h;for(let p=0;p<2;p++){const b=new Float32Array(S*S),dx=p?0:1,dy=p?1:0;for(let y=0;y<S;y++)for(let x=0;x<S;x++){let s=0,n=0;for(let k=-r;k<=r;k++){const X=x+k*dx,Y=y+k*dy;if(X>=0&&Y>=0&&X<S&&Y<S){s+=a[Y*S+X];n++;}}b[y*S+x]=s/n;}a=b;}return a;};
  const put=(l,f)=>{for(let y=0;y<S;y++)for(let x=0;x<S;x++){const q=f(x,y,(x+.5)/S*2-1,(y+.5)/S*2-1),i=(l*S*S+y*S+x)*4;for(let k=0;k<4;k++)out[i+k]=Math.max(0,Math.min(255,(k<2?q[k]*.5+.5:q[k])*255+.5));}};
  const sm=(a,b,x)=>{x=Math.max(0,Math.min(1,(x-a)/(b-a)));return x*x*(3-2*x);};
  for(let v=0;v<4;v++){ // smoke puff: a heap of balls on balls, like a cauliflower; its height gives normal, creases and thickness
    const B=[[0,0,0,.46]];for(let i=0;i<30;i++){const a=R()*6.283,z=R()*1.3-.3,q=Math.sqrt(Math.max(0,1-z*z)),r=.13+R()*.13,d=.40+R()*.16;B.push([Math.cos(a)*q*d,Math.sin(a)*q*d,z*d,r]);}
    for(let i=0,n=B.length;i<110;i++){const p=B[1+Math.floor(R()*(n-1))],a=R()*6.283,z=R()*1.5-.5,q=Math.sqrt(Math.max(0,1-z*z)),d=p[3]*.86;B.push([p[0]+Math.cos(a)*q*d,p[1]+Math.sin(a)*q*d,p[2]+z*d,p[3]*(.32+R()*.28)]);}
    let H=new Float32Array(S*S);const N=cloud(8,4);for(let y=0;y<S;y++)for(let x=0;x<S;x++){const X=((x+.5)/S*2-1)*.94,Y=((y+.5)/S*2-1)*.94;let h=0;for(const b of B){const d=b[3]*b[3]-(X-b[0])**2-(Y-b[1])**2;if(d>0){const t=b[2]+Math.sqrt(d)+.35;if(t>h)h=t;}}H[y*S+x]=h+(h>0?(N[y*S+x]-.5)*.10:0);}
    H=blur(H,1);const W=blur(H,7);put(v,(x,y,u,w)=>{const i=y*S+x,xl=H[y*S+Math.max(0,x-1)],xr=H[y*S+Math.min(S-1,x+1)],yl=H[Math.max(0,y-1)*S+x],yr=H[Math.min(S-1,y+1)*S+x],k=S/3.2,nx=(xl-xr)*k,ny=(yl-yr)*k,l=Math.hypot(nx,ny,1),r=Math.hypot(u,w);
      return [nx/l,ny/l,.46+(H[i]-W[i])*3.2+(N[i]-.5)*.55,sm(.0,.95,H[i])*(1-sm(.80,.99,r))*(.72+.56*N[i])];});}
  for(let v=0;v<2;v++){const N=cloud(4,5),M=cloud(8,4),B=blur(N,2);put(4+v,(x,y,u,w)=>{const i=y*S+x,r=Math.hypot(u*(1+.2*v),w),k=S*.09,nx=(B[y*S+Math.max(0,x-1)]-B[y*S+Math.min(S-1,x+1)])*k+u*.6,ny=(B[Math.max(0,y-1)*S+x]-B[Math.min(S-1,y+1)*S+x])*k+w*.6,l=Math.hypot(nx,ny,1);return [nx/l,ny/l,.2+.65*M[i],sm(1,.15,r+(N[i]-.5)*1.15)*(.35+.9*M[i])];});}
  for(let v=0;v<2;v++){const N=cloud(4,4,1),M=cloud(4,4,3);put(6+v,(x,y,u,w)=>{const i=y*S+x,t=(w+1)/2,c=(N[i]-.5)*1.1*t,q=.74*Math.pow(Math.sin(Math.PI*Math.min(1,Math.pow(t+.02,.62))),.9)*(1-.45*t)+.02,d=1-Math.abs(u+c)/q;return [0,0,Math.max(0,Math.min(1,d))*(.55+.6*M[i])*(1.15-.6*t),sm(0,.7,d)*sm(0,.10,t)*sm(1,.8,t)*(.6+.6*M[i])];});}
  put(8,(x,y,u,w)=>{const a=Math.exp(-u*u*7)*Math.pow(Math.max(0,1-w*w),.7)*(1-u*u);return [0,0,1,a];});
  const spikes=Array.from({length:13},()=>[R()*6.283,.35+R()*.65,8+R()*22]);put(9,(x,y,u,w)=>{const r=Math.hypot(u,w),a=Math.atan2(w,u);let s=Math.exp(-r*r*16)*1.2+Math.exp(-r*4.2)*.35;for(const p of spikes){let d=Math.abs(a-p[0])%6.2832;if(d>Math.PI)d=6.2832-d;s+=Math.exp(-Math.pow(d*p[2]*(r+.12),2)*.5)*Math.max(0,1-r/p[1])*.75;}return [0,0,1,Math.min(1,s)*sm(1,.8,r)];});
  {const N=cloud(8,3);put(10,(x,y,u,w)=>{const r=Math.hypot(u,w);return [u*.5,w*.5,1,Math.exp(-(((r-.84)/.055)**2))*(.55+.7*N[y*S+x])+.35*Math.exp(-(((r-.68)/.05)**2))*N[y*S+x]];});}
  {const D=Array.from({length:120},()=>{const a=R()*6.283,d=Math.sqrt(R())*.92;return [Math.cos(a)*d,Math.sin(a)*d*(.9),.014+R()*R()*.075];});put(11,(x,y,u,w)=>{let n=[0,0],a=0;for(const p of D){const X=(u-p[0])/p[2],Y=(w-p[1])/p[2]*.72,r=X*X+Y*Y;if(r<1&&1-r>a){a=1-r;n=[X,Y];}}return [n[0]*.9,n[1]*.9,.4+.6*a,Math.min(1,a*2.2)];});}
  put(12,(x,y,u,w)=>{const r=Math.min(1,Math.hypot(u,w));return [0,0,1,Math.pow(1-r,2)*(1+2*r)*(1-r*.2)];});
  {const P=Array.from({length:6},(_,i)=>[(i+R()*.7)/6*6.283,.55+R()*.4,R()*1.4-.7,R()*1.4-.7]);put(13,(x,y,u,w)=>{let a=Math.atan2(w,u);if(a<0)a+=6.283;let k=5;for(let i=0;i<6;i++)if(a>=P[i][0])k=i;if(a<P[0][0])k=5;const p=P[k],q=P[(k+1)%6],px=Math.cos(p[0])*p[1],py=Math.sin(p[0])*p[1],qx=Math.cos(q[0])*q[1],qy=Math.sin(q[0])*q[1],e=(qx-px)*(w-py)-(qy-py)*(u-px);return [p[2],p[3],.8,e>0?1:0];});}
  return ART=out;}

// ---------- the kit ----------
const lin=x=>x<=.04045?x/12.92:Math.pow((x+.055)/1.055,2.4);
const hex=c=>{const h=c.replace('#','');return [0,2,4].map(i=>lin(parseInt(h.substr(i,2),16)/255));};
const P=36,MAXBITS=360,SLOTS=96,MARKS=24,SHOCKS=4,CLOUDS=6;
// one particle: 0-2 place 3-5 speed 6 age 7 life 8,9 size 10 grow 11 turn 12 spin 13 alpha 14,15 erode 16 heat 17 cool 18-20 colour 21-23 end colour 24 drag 25 lift 26 picture and way 27 bounce 28 owner 29 stretch 30 turbulence 31 seed 32 windy 33 soft 34 hits 35 near-stop
function FxKit(kit,opt){
  opt=Object.assign({max:5000,ground:()=>0,isWater:()=>false,wind:[.5,0,.15],seed:3,scale:null},opt);
  const gl=kit.gl,T=kit.tools,MAX=opt.max;let sd=opt.seed;const R=()=>{sd=(Math.imul(sd,1664525)+1013904223)|0;return (sd>>>0)/4294967296;};
  const D=new Float32Array(MAX*P),order=new Uint16Array(MAX),swap=new Uint16Array(MAX),key=new Uint16Array(MAX),free=new Uint16Array(MAX),cnt=new Uint32Array(256),inst=new Float32Array(MAX*16);
  let live=0,nfree=MAX,now=0;for(let i=0;i<MAX;i++)free[i]=MAX-1-i;
  const off={},fx={count:0,bits:0,recipes:RECIPES,shake:{x:0,y:0,z:0,roll:0},reduced:false,maxFlashes:3,onSound:null,onHit:null,js:0,dropped:0,scale:opt.scale,wind:opt.wind,time:0};
  // recipes made ready once: colours to linear light, defaults filled in
  const ready=(l)=>{const o=Object.assign({as:'p',layer:'',at:0,over:0,n:1,tex:'puff',way:'face',add:false,go:'n',cone:180,speed:[0,0],drag:0,lift:0,life:[1,1],size:[.1,.1],grow:3,heat:0,cool:3,alpha:1,erode:[0,0],spin:0,turb:0,bounce:0,stretch:0,from:0,up:0,ahead:0,windy:-1,color:['#fff','#fff']},l);
    const c=[].concat(o.color);if(o.as==='p'||o.as==='light'){o.c0=hex(c[0].length<6?'#ffffff':c[0]);o.c1=hex((c[1]||c[0]).length<6?'#ffffff':c[1]||c[0]);}else o.cs=c.map(x=>hex(x.length<6?'#ffffff':x));
    o.id=TEX[o.tex]+32*({face:0,long:1,flat:2}[o.way])+(o.add?128:0)+(o.upright?256:0);o.kinds=TEXN[o.tex]||1;o.cos=typeof o.cone==='number'?Math.cos(o.cone*Math.PI/180):0;o.disc=o.cone==='disc';if(o.windy<0)o.windy=o.add||o.lift<-3?0:.55;o.edgeC=o.edge?hex(o.edge):[0,0,0];return o;};
  const book={};for(const k in RECIPES)book[k]=RECIPES[k].map(ready);const small={};for(const k in SMALL)small[k]=ready(SMALL[k]);
  fx.define=(name,layers)=>{RECIPES[name]=layers;book[name]=layers.map(ready);return fx;};

  // ---- giving off particles ----
  let ox=0,oy=0,oz=0; // direction found by aim()
  function aim(nx,ny,nz,l){if(l.disc){ // all round, along the surface
      let ax=Math.abs(ny)<.9?0:1,ay=Math.abs(ny)<.9?1:0,ux=ay*nz,uy=-ax*nz,uz=ax*ny-ay*nx,k=1/Math.hypot(ux,uy,uz);ux*=k;uy*=k;uz*=k;const vx=ny*uz-nz*uy,vy=nz*ux-nx*uz,vz=nx*uy-ny*ux,a=R()*6.2832,c=Math.cos(a),s=Math.sin(a),e=.02+R()*.16;ox=ux*c+vx*s+nx*e;oy=uy*c+vy*s+ny*e;oz=uz*c+vz*s+nz*e;return;}
    if(l.cone===0){ox=nx;oy=ny;oz=nz;return;}
    const z=1-R()*(1-l.cos),q=Math.sqrt(Math.max(0,1-z*z)),a=R()*6.2832,c=Math.cos(a)*q,s=Math.sin(a)*q,ax=Math.abs(ny)<.9?0:1,ay=1-ax;let ux=ay*nz,uy=-ax*nz,uz=ax*ny-ay*nx,k=1/Math.hypot(ux,uy,uz);ux*=k;uy*=k;uz*=k;
    ox=nx*z+ux*c+(ny*uz-nz*uy)*s;oy=ny*z+uy*c+(nz*ux-nx*uz)*s;oz=nz*z+uz*c+(nx*uy-ny*ux)*s;}
  function emit(l,x,y,z,nx,ny,nz,slot,k,dim,age){if(!nfree){fx.dropped++;return -1;}const i=free[--nfree];order[live++]=i;const o=i*P;aim(nx,ny,nz,l);const v=(l.speed[0]+R()*(l.speed[1]-l.speed[0]))*k,r=l.from*k*Math.cbrt(R());
    let a=R()*6.2832,h=R()*2-1,q=Math.sqrt(1-h*h)*r;D[o]=x+Math.cos(a)*q;D[o+1]=y+Math.abs(h)*r;D[o+2]=z+Math.sin(a)*q;D[o+3]=ox*v;D[o+4]=oy*v;D[o+5]=oz*v;
    D[o+6]=0;D[o+7]=(l.life[0]+R()*(l.life[1]-l.life[0]))*Math.sqrt(k);if(l.inward){D[o]+=ox*l.inward*k;D[o+1]+=oy*l.inward*k;D[o+2]+=oz*l.inward*k;const w=-l.inward*k/D[o+7];D[o+3]=ox*w;D[o+4]=oy*w;D[o+5]=oz*w;}
    const j=(l.n>1?.75+R()*.5:1)*k;D[o+8]=l.size[0]*j;D[o+9]=l.size[1]*j;D[o+10]=l.grow;D[o+11]=l.upright?(R()-.5)*.5:R()*6.2832;D[o+12]=l.spin*(R()*2-1);D[o+13]=l.alpha;D[o+14]=l.erode[0];D[o+15]=l.erode[1];D[o+16]=l.heat*dim*(l.add?1:.85+R()*.3);D[o+17]=l.cool;
    const t=l.add?1:.82+R()*.36;for(let c=0;c<3;c++){D[o+18+c]=l.c0[c]*t;D[o+21+c]=l.c1[c]*t;}
    D[o+24]=l.drag;D[o+25]=l.lift;D[o+26]=l.id+(l.kinds>1?Math.floor(R()*l.kinds):0);D[o+27]=l.bounce;D[o+28]=slot;D[o+29]=l.stretch;D[o+30]=l.turb*k;D[o+31]=R()*100;D[o+32]=l.windy;D[o+33]=l.way==='flat'?.006:Math.min(1.2,.35*D[o+9]+.02);D[o+34]=l.hit==='drip'?1:0;D[o+35]=0;
    if(slot>=0)slots[slot].alive++;if(age>0)step(o,age);return o;}

  // ---- running effects ----
  const slots=[];for(let i=0;i<SLOTS;i++){const s={i,busy:false,on:false,alive:0,t:0,name:'',list:null,pos:[0,0,0],dir:[0,1,0],along:[0,-1,0],to:null,scale:1,dim:1,done:new Float32Array(20),light:null,lightL:null,cx:0,cy:0,cz:0,rad:1,sx:0,sy:0,sz:0,sr:0,sn:0,pulse:0,thick:2.4,len:0};s.stop=()=>{s.on=false;};slots.push(s);}
  const flashes=new Float32Array(8);let nf=0;
  const lamps=[];for(let i=0;i<5;i++)lamps.push({h:kit.light({pos:[0,0,0],color:'#ffffff',power:0,radius:10,priority:9}),s:null}); // the light kit takes twelve lamps: five are kept for effects
  const shocks=new Float32Array(SHOCKS*8),marks=new Float32Array(MARKS*4),markA=new Float32Array(MARKS*4),markB=new Float32Array(MARKS*4),markT=new Float32Array(MARKS*3);let nm=0,ns=0; // markT: born, life, ember
  const queue=[];for(let i=0;i<32;i++)queue.push({t:-1,kind:0,name:'',a:0,d:0,pos:null});
  const eye=[0,2,8];let trauma=0;
  fx.play=(name,o)=>{const list=book[name];if(!list)throw new Error('fx_kit: no effect "'+name+'", only '+Object.keys(book).join(' '));const s=slots.find(q=>!q.busy);if(!s){fx.dropped++;return slots[0];}
    o=o||{};s.busy=true;s.on=true;s.name=name;s.list=list;s.t=0;s.alive=0;s.scale=o.scale||1;s.thick=o.thick||2.4;s.pulse=0;s.next=0;s.lightL=null;s.done.fill(0);for(let c=0;c<3;c++){s.pos[c]=(o.pos||[0,0,0])[c];s.dir[c]=(o.dir||[0,1,0])[c];s.along[c]=(o.along||[-s.dir[0],-s.dir[1],-s.dir[2]])[c];}
    s.speed=o.speed||240;s.drop=o.drop||0;s.to=o.to||null;if(s.to){let l=0;for(let c=0;c<3;c++){s.along[c]=s.to[c]-s.pos[c];l+=s.along[c]**2;}l=Math.sqrt(l);s.len=l;for(let c=0;c<3;c++)s.dir[c]=s.along[c]=s.along[c]/l;}
    s.cx=s.pos[0];s.cy=s.pos[1];s.cz=s.pos[2];s.rad=1;const d=Math.hypot(s.pos[0]-eye[0],s.pos[1]-eye[1],s.pos[2]-eye[2]);
    // at most three bright flashes in any second; a fourth keeps its smoke and sparks and loses most of its light
    s.dim=fx.reduced?.2:1;const L=list.find(l=>l.as==='light'&&l.over!=='on');if(L&&L.power*s.scale*s.scale/(d*d+4)>.25){let n=0;for(let i=0;i<8;i++)if(flashes[i]>0&&now-flashes[i]<1)n++;if(n>=fx.maxFlashes)s.dim*=.12;else{flashes[nf]=now+1e-6;nf=(nf+1)%8;}}
    begin(s,0);return s;};
  fx.stopAll=()=>{for(const s of slots)s.on=false;};fx.clear=()=>{fx.stopAll();for(let i=0;i<live;i++)free[nfree++]=order[i];live=0;for(const s of slots){s.busy=false;s.alive=0;}for(const l of lamps){l.h.power=0;l.s=null;}nb=0;nm=0;markT.fill(0);shocks.fill(0);trauma=0;for(const q of queue)q.t=-1;flashes.fill(0);now=0;};
  fx.layer=(n,v)=>{off[n]=!v;return fx;};fx.isOn=n=>!off[n];fx.reseed=n=>{sd=n;};
  let dx=0,dy=0,dz=0;function way(s,l){const n=s.dir,a=s.along;if(l.go==='up'){dx=0;dy=1;dz=0;}else if(l.go==='down'){dx=0;dy=-1;dz=0;}else if(l.go==='a'){dx=a[0];dy=a[1];dz=a[2];}else if(l.go==='b'){dx=-a[0];dy=-a[1];dz=-a[2];}else if(l.go==='side'){dx=-n[2]*.8;dy=.6;dz=n[0]*.8;}
    else if(l.go==='r'){const k=2*(n[0]*a[0]+n[1]*a[1]+n[2]*a[2]);dx=a[0]-n[0]*k;dy=a[1]-n[1]*k;dz=a[2]-n[2]*k;const q=1/(Math.hypot(dx,dy,dz)||1);dx*=q;dy*=q;dz*=q;}else{dx=n[0];dy=n[1];dz=n[2];}}
  function tell(kind,name,a,d,s){const q=queue.find(x=>x.t<0);if(!q)return;q.t=now+d/343;q.kind=kind;q.name=name;q.a=a;q.d=d;q.pos=s.pos;}
  function begin(s,dt){ // everything of effect s that falls into this step
    const t0=s.t,t1=s.t+dt,k=s.scale,L=s.list;let busy=false;
    for(let j=0;j<L.length;j++){const l=L[j];if(off[l.layer]){if(l.over==='on'&&s.on)busy=true;continue;}
      const endless=l.over==='on',path=l.over==='path',from=l.at;if(t1<from){busy=true;continue;}if(l.reach&&l.up==='ground'&&s.pos[1]-opt.ground(s.pos[0],s.pos[2])>l.reach*k)continue;
      const up=l.up==='ground'?opt.ground(s.pos[0],s.pos[2])-s.pos[1]+.3:l.up*k;way(s,l);const ex=l.exit?s.thick:0,px=s.pos[0]+s.along[0]*ex+s.dir[0]*l.ahead*k,py=s.pos[1]+s.along[1]*ex+s.dir[1]*l.ahead*k+up,pz=s.pos[2]+s.along[2]*ex+s.dir[2]*l.ahead*k;
      if(l.as==='p'){let want;const span=path?s.len/s.speed:l.over;if(endless){if(!s.on)continue;busy=true;if(l.pulse&&s.pulse<=0)continue;s.done[j]+=l.n*dt*(fx.density||1);want=Math.floor(s.done[j]);s.done[j]-=want;}
          else{const f=span>0?Math.min(1,(t1-from)/span):1;want=Math.floor(l.n*f+1e-6)-s.done[j];s.done[j]+=want;if(f<1)busy=true;}
        for(let i=0;i<want;i++){const lag=span>0||endless?R()*dt:t1-from;let x=px,y=py,z=pz;let bend=0;if(path){const f=(s.done[j]-want+i+R())/l.n*s.len,t=f/s.speed,T=s.len/s.speed;x+=s.along[0]*f;y+=s.along[1]*f+s.drop*t*(T-t)/2;z+=s.along[2]*f;bend=s.drop*(T/2-t)/s.speed;}
          if(l.box){const w=l.box;x=eye[0]+fwd[0]*w[0]*.55+(R()-.5)*w[0];z=eye[2]+fwd[2]*w[2]*.55+(R()-.5)*w[2];y=eye[1]+R()*w[1]*.6+w[1]*.3;}
          const o=emit(l,x,y,z,dx,dy+bend,dz,s.i,k,l.add&&l.layer==='flash'?s.dim:fx.reduced&&l.layer==='fireball'?.72:1,l.stopAt?0:Math.min(lag,.2));if(o>=0&&path)D[o+29]*=Math.max(1,s.len/l.n/.75); // a long shot is not a dotted line
          if(o>=0&&l.stopAt){const T=D[o+7]=s.len/s.speed;for(let c=0;c<3;c++)D[o+3+c]=s.along[c]*s.speed;D[o+4]+=s.drop*T/2;D[o+25]=-s.drop;if(lag>0)step(o,Math.min(lag,.2));}}}
      else if(l.as==='light'){busy=busy||s.on&&endless;if(!s.lightL||s.lightL!==l){s.lightL=l;const e=lamps.find(q=>!q.s)||lamps.reduce((a,b)=>a.h.power<b.h.power?a:b);e.s=s;s.light=e;}}
      else if(s.done[j]===0){s.done[j]=1;
        if(l.as==='bits')for(let i=0;i<l.n;i++)chip(l,px,py,pz,dx,dy,dz,k);
        else if(l.as==='shock'){if(!fx.reduced){const q=ns*8;ns=(ns+1)%SHOCKS;shocks[q]=px;shocks[q+1]=py+.6*k;shocks[q+2]=pz;shocks[q+3]=now-(t1-from);shocks[q+4]=l.speed*k;shocks[q+5]=l.life;shocks[q+6]=l.width*k;shocks[q+7]=l.power;}}
        else if(l.as==='mark'){const q=nm;nm=(nm+1)%MARKS;marks[q*4]=s.pos[0];marks[q*4+1]=s.pos[1];marks[q*4+2]=s.pos[2];marks[q*4+3]=l.size*k;const c=l.kind?l.cs[0]:null;markA[q*4]=c?c[0]:.012;markA[q*4+1]=c?c[1]:.010;markA[q*4+2]=c?c[2]:.008;markA[q*4+3]=l.kind||0;markB[q*4]=l.edgeC[0];markB[q*4+1]=l.edgeC[1];markB[q*4+2]=l.edgeC[2];markT[q*3]=now;markT[q*3+1]=l.life;markT[q*3+2]=l.ember||0;}
        else{const d=Math.hypot(s.pos[0]-eye[0],s.pos[1]-eye[1],s.pos[2]-eye[2]);if(l.as==='shake')tell(1,'',l.power*Math.pow(Math.max(0,1-d/(l.reach*k)),2),d,s);else tell(2,l.name,l.power/(1+d*.05),d,s);}}}
    s.t=t1;if(!busy&&!s.alive&&!s.light)s.busy=false;}

  // ---- solid chips: real little boxes in the light kit, so they are lit, shaded and throw shadows ----
  const B=new Float32Array(MAXBITS*24);let nb=0; // 0-2 place 3-5 speed 6-8 axis 9 angle 10 turn speed 11-13 size 14 age 15 life 16-18 colour 19 bounce 20 trail left 21 trail clock 22 puff 23 shape
  const K=root.LightKit,rockish=K.box(1,1,1,.12);for(let i=0;i<rockish.pos.length;i++)rockish.pos[i]*=1+.22*Math.sin(i*12.9);K.normals(rockish);
  const mesh=[kit.mesh(rockish,{rough:.85,noise:.5}),kit.mesh(K.box(1,1,1,.05),{rough:.6,noise:.4})];for(const m of mesh){m.data=new Float32Array(MAXBITS*20);m.n=0;}
  function chip(l,x,y,z,nx,ny,nz,k){if(nb>=MAXBITS){fx.dropped++;return;}const o=nb++*24;aim(nx,ny,nz,l);const v=(l.speed[0]+R()*(l.speed[1]-l.speed[0]))*Math.sqrt(k),s=(l.size[0]+R()*R()*(l.size[1]-l.size[0]))*k,c=l.cs[Math.floor(R()*l.cs.length)],t=.8+R()*.4;
    B[o]=x+ox*.1;B[o+1]=y+oy*.1;B[o+2]=z+oz*.1;B[o+3]=ox*v;B[o+4]=oy*v;B[o+5]=oz*v;const a=R()*6.283,h=R()*2-1,q=Math.sqrt(1-h*h);B[o+6]=Math.cos(a)*q;B[o+7]=h;B[o+8]=Math.sin(a)*q;B[o+9]=R()*6;B[o+10]=(6+R()*16)*(s>.15?.6:1);
    const f=l.shape==='sliver'?[.28,.22,3.2+R()*2.6]:l.shape==='case'?[.8,.8,3.4]:[1,.6+R()*.4,.7+R()*.6];B[o+11]=s*f[0];B[o+12]=s*f[1];B[o+13]=s*f[2];B[o+14]=0;B[o+15]=l.life[0]+R()*(l.life[1]-l.life[0]);B[o+16]=c[0]*t;B[o+17]=c[1]*t;B[o+18]=c[2]*t;B[o+19]=l.bounce;B[o+20]=l.trail&&R()<.45?l.trailFor*(.3+R()*.7):0;B[o+21]=0;B[o+22]=l.puff?1:0;B[o+23]=l.shape?1:0;}
  function runBits(dt){let w0=0,w1=0;for(let i=0;i<nb;i++){let o=i*24;B[o+14]+=dt;if(B[o+14]>B[o+15]){nb--;if(i<nb)B.copyWithin(o,nb*24,nb*24+24);i--;continue;}
      if(B[o+10]!==0||B[o+4]!==0){B[o+4]-=9.81*dt;const k=1/(1+.12*dt);B[o+3]*=k;B[o+5]*=k;B[o]+=B[o+3]*dt;B[o+1]+=B[o+4]*dt;B[o+2]+=B[o+5]*dt;B[o+9]+=B[o+10]*dt;const g=opt.ground(B[o],B[o+2])+Math.min(B[o+11],B[o+12],B[o+13])*.45;
        if(B[o+1]<g){const hit=-B[o+4];if(opt.isWater(B[o],B[o+2])){if(hit>1)for(let c=0;c<3;c++)emit(small.plop,B[o],g,B[o+2],0,1,0,-1,1,1,0);B[o+14]=1e9;continue;}
          B[o+1]=g;if(hit>1.4){if(fx.onHit)fx.onHit('bit',B[o],g,B[o+2],hit);if(B[o+22]>0){B[o+22]=0;emit(small.puff,B[o],g,B[o+2],0,1,0,-1,1,1,0);}B[o+4]=hit*B[o+19];B[o+3]*=.62;B[o+5]*=.62;B[o+10]*=.6;}else{B[o+3]=B[o+4]=B[o+5]=0;B[o+10]=0;}}}
      if(B[o+20]>0){B[o+20]-=dt;B[o+21]+=dt;while(B[o+21]>0){B[o+21]-=.008+R()*.030;const q=emit(small.trail,B[o],B[o+1],B[o+2],0,1,0,-1,Math.min(1.5,.6+B[o+11]*3)*(.5+R()),B[o+14]<.5?1:.2,0);if(q>=0){D[q]-=B[o+3]*B[o+21];D[q+1]-=B[o+4]*B[o+21];D[q+2]-=B[o+5]*B[o+21];}}}
      const m=B[o+23]?mesh[1].data:mesh[0].data,e=(B[o+23]?w1++:w0++)*20,left=B[o+15]-B[o+14],f=left<.5?left*2:1,x=B[o+6],y=B[o+7],z=B[o+8],c=Math.cos(B[o+9]),s=Math.sin(B[o+9]),t=1-c,a=B[o+11]*f,b=B[o+12]*f,d=B[o+13]*f;
      m[e]=(t*x*x+c)*a;m[e+1]=(t*x*y+s*z)*a;m[e+2]=(t*x*z-s*y)*a;m[e+3]=0;m[e+4]=(t*x*y-s*z)*b;m[e+5]=(t*y*y+c)*b;m[e+6]=(t*y*z+s*x)*b;m[e+7]=0;m[e+8]=(t*x*z+s*y)*d;m[e+9]=(t*y*z-s*x)*d;m[e+10]=(t*z*z+c)*d;m[e+11]=0;m[e+12]=B[o];m[e+13]=B[o+1];m[e+14]=B[o+2];m[e+15]=1;m[e+16]=B[o+16];m[e+17]=B[o+17];m[e+18]=B[o+18];m[e+19]=x*.5+.5;}
    mesh[0].n=w0;mesh[1].n=w1;mesh[0].dirty=mesh[1].dirty=true;fx.bits=nb;}

  // ---- one particle, one step ----
  function step(o,dt){D[o+6]+=dt;if(D[o+6]>=D[o+7])return false;const w=D[o+32],k=1/(1+D[o+24]*dt),wx=fx.wind[0]*w,wy=fx.wind[1]*w,wz=fx.wind[2]*w,kw=w>0?Math.min(1,(.35+D[o+24])*dt):0;
    D[o+3]*=k;D[o+4]=D[o+4]*k+D[o+25]*dt;D[o+5]*=k;if(kw>0){D[o+3]+=wx*kw;D[o+4]+=wy*kw;D[o+5]+=wz*kw;}
    const tb=D[o+30];if(tb>0){const q=D[o+31],x=D[o],y=D[o+1],z=D[o+2],n=now*1.1;D[o+3]+=tb*dt*(Math.sin(y*1.7+n+q)+Math.sin(z*.9-n*.7));D[o+4]+=tb*dt*.6*Math.sin(x*1.5+z*1.1+n*.8+q);D[o+5]+=tb*dt*(Math.cos(y*1.4-n+q)+Math.sin(x*.8+n*.6));}
    D[o]+=D[o+3]*dt;D[o+1]+=D[o+4]*dt;D[o+2]+=D[o+5]*dt;D[o+11]+=D[o+12]*dt;
    if(D[o+27]>0){const g=opt.ground(D[o],D[o+2])+.01;if(D[o+1]<g){D[o+1]=g;if(D[o+4]<0){D[o+4]*=-D[o+27];D[o+3]*=.6;D[o+5]*=.6;}}}
    else if(D[o+34]>0){const g=opt.ground(D[o],D[o+2]);if(D[o+1]<g){D[o+6]=D[o+7];if(R()<.6){emit(small.drip,D[o],g+.035,D[o+2],0,1,0,-1,1,1,0);emit(small.drop,D[o],g+.02,D[o+2],0,1,0,-1,1,1,0);}return false;}}
    else if(D[o+25]>-3&&!(D[o+26]&96)){const u=D[o+6]/D[o+7],g=opt.ground(D[o],D[o+2])+(D[o+8]+(D[o+9]-D[o+8])*u)*.32;if(D[o+1]<g){D[o+1]+=(g-D[o+1])*Math.min(1,dt*8);if(D[o+4]<0)D[o+4]=0;}} // smoke is pushed up out of the ground, not cut by it
    else if(D[o+25]<=-3&&D[o+1]<opt.ground(D[o],D[o+2])-.1)return false;
    return true;}
  fx.update=dt=>{const T0=performance.now();dt=Math.min(dt,.05);if(dt<=0)return;now+=dt;fx.time=now;
    for(const s of slots)if(s.busy){if(s.pulse!==undefined&&s.list.some(isPulse)){s.next=(s.next||0)-dt;s.pulse-=dt;if(s.next<=0){s.pulse=.07+R()*.11;s.next=.42+R()*.8;}}s.sx=s.sy=s.sz=s.sr=s.sb=0;s.sn=0;begin(s,dt);}
    let n=0,m=live;for(let i=0;i<m;i++){const id=order[i],o=id*P;if(step(o,dt)){order[n++]=id;const q=D[o+28];if(q>=0&&!(D[o+26]&224)){const s=slots[q],x=D[o]-s.cx,y=D[o+1]-s.cy,z=D[o+2]-s.cz;s.sx+=D[o];s.sy+=D[o+1];s.sz+=D[o+2];s.sr+=x*x+y*y+z*z;s.sn++;s.sb+=D[o+9]*D[o+13];}}else{free[nfree++]=id;if(D[o+28]>=0)slots[D[o+28]].alive--;}}
    for(let i=m;i<live;i++)order[n++]=order[i];live=n;
    for(const s of slots)if(s.busy&&s.sn>0){const k=1/s.sn;s.rad=Math.sqrt(s.sr*k)*1.25+.05;s.cx=s.sx*k;s.cy=s.sy*k;s.cz=s.sz*k;}
    for(const e of lamps){const s=e.s;if(!s)continue;const l=s.lightL;let p=0;if(!off[l.layer]){if(l.over==='on'){if(s.on){p=l.power*(l.pulse?(s.pulse>0?.5+.5*R():0):1-(l.flicker||0)*(.5+.5*Math.sin(now*11+s.i)*Math.sin(now*7.3)));}}
        else{const t=s.t-l.at,r=l.rise||0;if(t<r)p=l.power*Math.pow(t/r,3)*.5;else p=l.power*s.scale*s.scale*(.8*Math.exp(-(t-r)/l.fall[0])+.2*Math.exp(-(t-r)/l.fall[1]));if(t>r+l.fall[1]*7)p=-1;}}else if(!s.on||l.over!=='on')p=-1;
      if(p<0||l.over==='on'&&!s.on){e.h.power=0;e.s=null;s.light=null;continue;}p*=s.dim;e.h.power=p;e.h.radius=l.radius*s.scale;e.h.color=l.srgb||(l.srgb=[].concat(l.color)[0]);e.h.pos[0]=s.pos[0]+s.dir[0]*l.ahead;e.h.pos[1]=s.pos[1]+s.dir[1]*l.ahead+l.up*s.scale;e.h.pos[2]=s.pos[2]+s.dir[2]*l.ahead;}
    runBits(dt);
    for(const q of queue)if(q.t>=0&&now>=q.t){q.t=-1;if(q.kind===1){if(!fx.reduced&&!off.shake)trauma=Math.min(1,trauma+q.a);}else if(fx.onSound&&!off.sound)fx.onSound(q.name,q.d/343,q.d,q.a,q.pos);}
    trauma=Math.max(0,trauma-dt*1.5*(.4+trauma));const a=trauma*trauma;fx.shake.x=a*.26*wob(1);fx.shake.y=a*.22*wob(2);fx.shake.z=a*.12*wob(3);fx.shake.roll=a*.035*wob(4);
    fx.count=live;fx.js=fx.js*.9+.1*(performance.now()-T0);};
  const isPulse=l=>l.pulse,wob=i=>Math.sin(now*(31+i*4.7)+i*2)*.6+Math.sin(now*(19+i*6.1)+i)*.4,fwd=[0,0,-1];

  // ---- drawing ----
  const G=kit.glsl;let g=null,mine={};
  const VS=G.HEAD+G.COMMON+`
layout(location=0) in vec4 a0;layout(location=1) in vec4 a1;layout(location=2) in vec4 a2;layout(location=3) in vec4 a3; // place size | axis turn | colour alpha | heat picture erode soft
uniform mat4 uVP,uSM;uniform vec3 uRt,uUp,uFw;uniform float uPixel,uPuff;uniform sampler2D uShadowRaw;
out vec2 vT;out float vZ;out vec3 vP;flat out vec4 vC,vH;flat out vec3 vR,vU,vA,vSun,vLc,vLd,vFs;flat out float vFt,vSize;flat out ivec2 vI;
void main(){vec2 c=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.;int t=int(a3.y+.5),way=(t>>5)&3;vec3 p=a0.xyz,X,Y,A=vec3(0),v=p-uEye;float s=a0.w,dist=length(v),al=a2.a;v/=dist;
  if(way==1){float L=length(a1.xyz);vec3 d=a1.xyz/max(L,1e-6);X=cross(d,v);float q=length(X);X=q>1e-3?X/q:uRt;Y=d;float w=max(s,dist*uPixel*.8);al*=s/w;X*=w;Y*=max(L,w); // a line thinner than a pixel is widened and dimmed, or it breaks into dots
  }else{float a=a1.w,C=cos(a),S=sin(a);vec3 u=way==2?vec3(1,0,0):uRt,w=way==2?vec3(0,0,-1):uUp;if((t&256)!=0){w=normalize(vec3(0,1,0)-v*v.y*.7);u=normalize(cross(v,w));}X=(u*C+w*S)*s;Y=(w*C-u*S)*s;A=a1.xyz;}
  vec3 q=p+X*c.x+Y*c.y;gl_Position=uVP*vec4(q,1);vP=q;vT=c*.5+.5;vZ=dot(q-uEye,uFw);vR=normalize(X);vU=normalize(Y);vA=A;vC=vec4(a2.rgb,al);vH=a3;vI=ivec2(t&31,t);vSize=s;
  // light once per puff, not per pixel: sun with its shadow, the lamps gathered into one colour and one direction, the fog
  vec3 h=(uSM*vec4(p,1)).xyz*.5+.5;float sh=1.;if(on(4)&&all(lessThan(abs(h-.5),vec3(.49)))){ivec2 m=textureSize(uShadowRaw,0),b=ivec2(h.xy*vec2(m));sh=0.;for(int i=0;i<4;i++)sh+=.25*step(h.z-.003,texelFetch(uShadowRaw,b+ivec2(i&1,i>>1)*5-2,0).r);} // raw depth, compared by hand: a comparing shadow sampler in a vertex shader brought the browser's graphics process down
 vSun=uSunC*sh*uPuff;
  vec3 lc=vec3(0),ld=vec3(0,1e-4,0);for(int i=0;i<uNL;i++){vec3 b=uLP[i].xyz-p;float d2=dot(b,b),d=sqrt(d2),k=1.-pow(min(d/uLP[i].w,1.),4.);vec3 e=uLC[i]*k*k/(d2+.3+s*s*.5);lc+=e;ld+=b/max(d,1e-3)*dot(e,vec3(.33));}vLc=lc;vLd=normalize(ld)*min(1.,length(ld)/max(dot(lc,vec3(.33)),1e-4));
  vec3 f0=fogged(vec3(0),v,dist);vFs=f0;vFt=clamp(fogged(vec3(1),v,dist).r-f0.r,0.,1.);}`;
  const FS=G.HEAD+G.COMMON+`
in vec2 vT;in float vZ;in vec3 vP;flat in vec4 vC,vH;flat in vec3 vR,vU,vA,vSun,vLc,vLd,vFs;flat in float vFt,vSize;flat in ivec2 vI;out vec4 o;
uniform highp sampler2DArray uTex;uniform sampler2D uDepth;uniform vec2 uRes,uNF;uniform vec3 uFw;uniform float uRange;
vec3 fire(float h){h=max(h,0.);return vec3(1.,.46*h,.17*h*h*h)*h*h*6.;} // dark red, orange, yellow, white: temperature, not a colour picked by hand
void main(){vec4 t=texture(uTex,vec3(vT,float(vI.x)));bool add=(vI.y&128)!=0;
  if(!add&&vSize>.12){vec4 n=textureLod(uNoise,vP*.42-vec3(0,uTime*.05,0)+vA*.2,max(0.,log2(length(dFdx(vP))*27.)));float k=min(1.,vSize*.9);t.a*=1.+k*((n.g-.5)*1.1+(n.r-.5)*.7);t.b=clamp(t.b+k*(n.g-.5)*.75,0.,1.);t.xy+=k*(n.rg-.5)*.35;} // a stretched picture turns smooth: fine structure comes from the noise volume, fixed in the air
  float a=smoothstep(vH.z,vH.z+.30+.60*vH.z,t.a)*vC.a;if(add&&vH.z<=0.)a=t.a*vC.a;if(a<.004)discard;
  float zs=texture(uDepth,gl_FragCoord.xy/uRes).r;zs=uNF.x*uNF.y/(uNF.y-zs*(uNF.y-uNF.x));bool face=(vI.y&96)==0;float z=vZ-(face?t.a*vSize*.45:0.); // the puff bulges towards the eye
  a*=clamp((zs-z)/vH.w,0.,1.)*smoothstep(.12,1.1,vZ);if(a<.003)discard;
  float a1=floor(vSize*977.)+floor(vH.z*131.)*5.;vec3 c;if(add)c=vC.rgb*vH.x*a;
  else{vec3 V=normalize(-uFw),n=t.xyz*2.-1.;n.z=sqrt(max(0.,1.-dot(n.xy,n.xy)));vec3 N=normalize(vR*n.x+vU*n.y+V*n.z*.8+vA*1.15);
    float w=max(0.,(dot(N,uSun)+.35)/1.35),deep=.55+.75*t.b;vec3 E=vSun*(w*w*1.7+1.2*pow(max(0.,dot(normalize(vA+uFw*.7),uSun)),4.)*(1.-a*.8));
    E+=mix(uGnd,mix(uZen,uHor,.45),N.y*.5+.5);E+=vLc*(.30+.70*max(0.,dot(N,vLd)));c=vC.rgb*E*deep;
    float h=vH.x*(.30+1.15*t.b+.25*(t.a-.5));c+=fire(h)*step(.02,vH.x);c=(c*vFt+vFs)*a;o=vec4(c/uRange,a);
#ifdef LDR
    o.rgb+=(vec3(ign(gl_FragCoord.xy+a1),ign(gl_FragCoord.yx+a1+7.),ign(gl_FragCoord.xy+a1+31.))-.5)/255.; // 8 bit: thin dark smoke would turn green and purple in steps
#endif
    return;}
  o=vec4(c*vFt/uRange,0.);}`;
  const MIX=G.HEAD+G.COMMON+`
in vec2 uv;out vec4 o;uniform sampler2D uScene,uDepth,uSrc;uniform vec2 uNF,uLow;uniform vec3 uR,uU,uF;uniform float uRange;uniform int uNM;
uniform vec4 uMark[${MARKS}],uMarkA[${MARKS}],uMarkB[${MARKS}],uShock[${SHOCKS}],uCloud[${CLOUDS}];uniform vec2 uShockB[${SHOCKS}];uniform vec2 uCloudA[${CLOUDS}];
float lin(float d){return uNF.x*uNF.y/(uNF.y-d*(uNF.y-uNF.x));}
void main(){vec2 q=uv*2.-1.;vec3 d=uF+uR*q.x+uU*q.y;float z=lin(texture(uDepth,uv).r),L=length(d);vec2 s=uv;
  for(int i=0;i<${SHOCKS};i++){if(uShockB[i].y<=0.)continue;vec3 c=uShock[i].xyz-uEye;float b=dot(c,d)/dot(d,d);vec3 near=d*b-c;float r=length(near),k=(r-uShock[i].w)/uShockB[i].x;if(b<0.||z<b*.75)continue; // the ray grazes a thin shell of squeezed air
    float f=exp(-k*k*4.)*uShockB[i].y;vec3 n=near/max(r,1e-3);s+=vec2(dot(n,normalize(uR)),dot(n,normalize(uU)))*f*vec2(1.,length(uR)/length(uU))*sign(-k+.3);}
  if(s!=uv){s=clamp(s,.001,.999);z=lin(texture(uDepth,s).r);d=uF+uR*(s.x*2.-1.)+uU*(s.y*2.-1.);}
  vec3 c=DEC(texture(uScene,s).rgb),w=uEye+d*z;float T=exp(-uFogP.x*z*.8);
  if(z<uNF.y*.9){for(int i=0;i<uNM;i++){vec3 b=w-uMark[i].xyz;float R=uMark[i].w,r=length(b)/R;if(r>1.35)continue;float n=textureLod(uNoise,b/R*.32+float(i)*.37,1.).r,m=textureLod(uNoise,b/R*.9,1.).g;
      if(uMarkA[i].w<.5){float k=1.-smoothstep(.25,1.15,r+(n-.5)*.9);c=mix(c,c*.10+uMarkA[i].rgb*.3,k*.92*T);c+=vec3(1.,.22,.03)*2.6*uMarkB[i].w*pow(m,5.)*k*step(r,.8);}
      else{float k=1.-smoothstep(.35,.55,r+(n-.5)*.35),e=(1.-smoothstep(.6,1.1,r+(m-.5)*.7))*(1.-k);float y=dot(c,vec3(.3,.6,.1));c=mix(c,(uMarkB[i].rgb*2.2+.1)*(y+.02),e*.7*T);c=mix(c,uMarkA[i].rgb*(y*1.6+.01),k*T);c+=vec3(1.,.30,.05)*7.*uMarkB[i].w*k;}}
    if(on(4))for(int i=0;i<${CLOUDS};i++){if(uCloudA[i].x<=0.)continue;vec3 b=uCloud[i].xyz-w;float h=dot(b,uSun);if(h<0.)continue;float r=length(b-uSun*h)/uCloud[i].w;c*=1.-uCloudA[i].x*(1.-smoothstep(.2,1.25,r))*smoothstep(0.,uCloud[i].w,h);}} // the smoke's own shadow on the ground
  vec4 f=texture(uSrc,s);if(uLow.x>0.){ // small picture: take the neighbour that lies at the same depth, or smoke leaves a halo round posts
    float best=1e9;vec4 pick=f;float e=0.;for(int j=0;j<4;j++){vec2 p=s+(vec2(j&1,j>>1)-.5)*uLow;float y=lin(texture(uDepth,p).r),k=abs(y-z);e=max(e,k);if(k<best){best=k;pick=texture(uSrc,p);}}if(e>z*.08)f=pick;}
  c=c*(1.-min(f.a,1.))+f.rgb*uRange;o=vec4(ENC(c),1);}`;
  function boot(){g={epoch:kit.epoch,p:T.program(VS,FS),m:T.program(G.TRI,MIX),w:0,h:0};g.vao=gl.createVertexArray();gl.bindVertexArray(g.vao);g.buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,g.buf);gl.bufferData(gl.ARRAY_BUFFER,inst.byteLength,gl.DYNAMIC_DRAW);
    for(let i=0;i<4;i++){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,4,gl.FLOAT,false,64,i*16);gl.vertexAttribDivisor(i,1);}gl.bindVertexArray(null);
    g.tex=gl.createTexture();gl.activeTexture(gl.TEXTURE12);gl.bindTexture(gl.TEXTURE_2D_ARRAY,g.tex);gl.texImage3D(gl.TEXTURE_2D_ARRAY,0,gl.RGBA8,TS,TS,LAYERS,0,gl.RGBA,gl.UNSIGNED_BYTE,art());gl.generateMipmap(gl.TEXTURE_2D_ARRAY);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);}
  const mk={uMark:marks,uMarkA:markA,uMarkB:markB,uShock:new Float32Array(SHOCKS*4),uShockB:new Float32Array(SHOCKS*2),uCloud:new Float32Array(CLOUDS*4),uCloudA:new Float32Array(CLOUDS*2),uNM:0,uRange:1,uLow:[0,0]};
  function sortFar(ex,ey,ez,f){ // far to near, by counting (two passes of 8 bits): stable, so two puffs at the same depth never flicker
    let lo=1e9,hi=-1e9;for(let i=0;i<live;i++){const o=order[i]*P,z=(D[o]-ex)*f[0]+(D[o+1]-ey)*f[1]+(D[o+2]-ez)*f[2];if(z<lo)lo=z;if(z>hi)hi=z;}const k=65535/Math.max(hi-lo,1e-3);
    for(let i=0;i<live;i++){const id=order[i],o=id*P;key[id]=65535-((D[o]-ex)*f[0]+(D[o+1]-ey)*f[1]+(D[o+2]-ez)*f[2]-lo)*k;}
    let a=order,b=swap;for(let sh=0;sh<16;sh+=8){cnt.fill(0);for(let i=0;i<live;i++)cnt[(key[a[i]]>>sh)&255]++;let s=0;for(let i=0;i<256;i++){const c=cnt[i];cnt[i]=s;s+=c;}for(let i=0;i<live;i++)b[cnt[(key[a[i]]>>sh)&255]++]=a[i];const t=a;a=b;b=t;}}
  function fill(){for(let i=0;i<live;i++){const o=order[i]*P,e=i*16,u=D[o+6]/D[o+7],s=D[o+8]+(D[o+9]-D[o+8])*(1-Math.pow(1-u,D[o+10])),id=D[o+26],q=D[o+28],long=(id&96)===32,add=id&128;
      inst[e]=D[o];inst[e+1]=D[o+1];inst[e+2]=D[o+2];inst[e+3]=s;
      if(long){const k=D[o+29]*.5;inst[e+4]=D[o+3]*k;inst[e+5]=D[o+4]*k;inst[e+6]=D[o+5]*k;}
      else if(q>=0){const w=slots[q],pic=id&31,k=(pic===4||pic===5||pic===11?.42:1)/w.rad;let x=(D[o]-w.cx)*k,y=(D[o+1]-w.cy)*k,z=(D[o+2]-w.cz)*k;const l=Math.hypot(x,y,z);if(l>1){x/=l;y/=l;z/=l;}inst[e+4]=x;inst[e+5]=y;inst[e+6]=z;}else inst[e+4]=inst[e+5]=inst[e+6]=0; // where in the cloud: gives the whole cloud a lit and a dark side
      inst[e+7]=D[o+11];for(let c=0;c<3;c++)inst[e+8+c]=D[o+18+c]+(D[o+21+c]-D[o+18+c])*u;const late=u>.7?1-(u-.7)/.3:1;
      inst[e+11]=D[o+13]*(add?1:Math.min(1,u*14+.25)*late);inst[e+12]=D[o+16]*Math.exp(-u*D[o+17])*(add?late:1);inst[e+13]=id;inst[e+14]=D[o+14]+(D[o+15]-D[o+14])*u;inst[e+15]=D[o+33];}}
  kit.overlay=c=>{for(let i=0;i<3;i++){eye[i]=c.eye[i];fwd[i]=c.forward[i];}if(!g||g.epoch!==kit.epoch)boot();const q=fx.scale||(c.level<2?.5:1),w=Math.max(4,Math.round(c.scene.w*q)),h=Math.max(4,Math.round(c.scene.h*q));
    if(g.w!==c.scene.w||g.h!==c.scene.h||g.q!==q){if(g.a){T.drop(g.a);T.drop(g.b);}g.w=c.scene.w;g.h=c.scene.h;g.q=q;g.a=T.target(w,h,c.format);g.b=T.target(g.w,g.h,c.format);}
    const range=mk.uRange=c.ldr?3:1;gl.disable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);T.to(g.a);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);
    const first=!g.warm;if(first){g.warm=true;if(!live)inst.fill(0,0,16);} // one invisible particle at the start, or the first explosion of the game costs a slow frame while the card prepares
    if(live||first){if(live){sortFar(eye[0],eye[1],eye[2],fwd);fill();}gl.bindBuffer(gl.ARRAY_BUFFER,g.buf);gl.bufferSubData(gl.ARRAY_BUFFER,0,inst,0,(live||1)*16);
      gl.activeTexture(gl.TEXTURE12);gl.bindTexture(gl.TEXTURE_2D_ARRAY,g.tex);T.use(g.p,c.uniforms);mine.uPuff=fx.puff||Math.min(1,2.3/Math.max(...c.uniforms.uSunC,.01));mine.uVP=c.VP;mine.uRt=c.right;mine.uUp=c.up;mine.uFw=c.forward;mine.uTex=12;mine.uRange=range;mine.uPixel=2*Math.hypot(...c.rays.uU)/h;mine.uRes=g.res||(g.res=[w,h]);g.res[0]=w;g.res[1]=h;T.use(g.p,mine);
      gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.bindVertexArray(g.vao);gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,live||1);gl.disable(gl.BLEND);}
    let nq=0;for(let i=0;i<MARKS;i++){const t=markT[i*3+1]>0?now-markT[i*3]:1e9;if(t<markT[i*3+1])nq=i+1;else marks[i*4+3]=1e-6;markB[i*4+3]=markT[i*3+2]>0&&t<markT[i*3+2]?Math.pow(1-t/markT[i*3+2],1.5):0;}mk.uNM=nq;
    for(let i=0;i<SHOCKS;i++){const o=i*8,t=now-shocks[o+3],l=shocks[o+5],v=t<l&&l>0?1-t/l:0;for(let k=0;k<3;k++)mk.uShock[i*4+k]=shocks[o+k];mk.uShock[i*4+3]=shocks[o+4]*l*(1-Math.pow(1-Math.min(1,t/l),1.5))*.66;mk.uShockB[i*2]=shocks[o+6];mk.uShockB[i*2+1]=v*v*shocks[o+7];}
    let nc=0;mk.uCloudA.fill(0);for(const s of slots)if(s.busy&&s.sn>9&&s.rad>.7&&s.sb>s.sn*.3&&nc<CLOUDS){mk.uCloud[nc*4]=s.cx;mk.uCloud[nc*4+1]=s.cy;mk.uCloud[nc*4+2]=s.cz;mk.uCloud[nc*4+3]=s.rad*1.2;mk.uCloudA[nc++*2]=Math.min(.55,s.sn/90);}
    T.to(g.b);T.bind(7,g.a.t);if(!g.low)g.low=[0,0];g.low[0]=q<1?1/w:0;g.low[1]=q<1?1/h:0;mk.uLow=g.low;T.use(g.m,c.uniforms);T.use(g.m,c.rays);T.use(g.m,mk);T.full();T.bind(7,null);return g.b;};
  return fx;}
FxKit.recipes=RECIPES;FxKit.art=()=>({size:TS,layers:LAYERS,data:art(),index:TEX});
if(typeof module!=='undefined'&&module.exports)module.exports=FxKit;root.FxKit=FxKit;
})(typeof window!=='undefined'?window:globalThis);
