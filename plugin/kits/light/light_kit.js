/* light_kit.js: light and surfaces for small browser games. Plain WebGL2, no libraries, no files to load. MIT licence.
   const kit = LightKit(canvas, {quality:2, auto:true});
   const m = kit.mesh(LightKit.box(4,.1,3,.01), {color:'#7a5232', rough:.75, noise:.6, bump:'planks', dir:'x', size:.14, wet:.5});
   m.place([{pos:[0,1,0], rot:[0,.3,0], scale:1, color:'#fff'}, ...]);     // one entry or a thousand: always instanced
   kit.sun({dir:[-.4,.5,-.7], color:'#9db8ff', power:1.2});  kit.sky({zenith,horizon,ground,power});  kit.light({pos,color,power,radius});
   kit.water({y:0, color:'#0b3a44'});  kit.fog({color, density, height});  kit.camera({eye, target, fov});  kit.render(seconds);
   Outdoors (costs nothing until asked for; every option is explained at the top of land.html):
   const land = kit.land({size:480, height:(x,z)=>m, cover:(x,z)=>({road,field,snow,grass}), colors:{ground:['#4c5a24','#8a8f46']}, grass:{tall:.4}, horizon:2400});
   land.at(x,z)  land.normal(x,z)  land.track(x,z,yaw,halfWidth,halfLength,depth)  land.burn(x,z,r)  kit.sun({range:24, far:200})  kit.sky({clouds:.5, shade:.5})  materials: bump:'tiles', bump:'plaster', mud:.7
   merge([{mesh, pos, rot, scale, color}, ...]): the colours of the parts are MULTIPLIED by the material's. If they bring their own, leave the material white (no color).
   kit.set('ao', false);   names: noise bump roughness ao shadows translucency reflection caustics rim fog bloom aces
   Units are metres; colours are '#rrggbb' or [r,g,b] as seen on screen (sRGB), light power is free (HDR). */
(function (root) {
'use strict';
const TECH = ['noise','bump','roughness','ao','shadows','translucency','reflection','caustics','rim','fog','bloom','aces'];
const KIND = {none:0, planks:1, bricks:2, stone:3, metal:4, paper:5, cloth:6, bark:7, tiles:8, plaster:9};
const MAXL = 12;
const LEVEL = [ // scale = picture size, taps = shadow samples, pcss = penumbra grows with distance, far = second shadow map, grass = tufts per side
  {scale:.6,  msaa:4, shadow:1024, taps:5,  pcss:0, ao:0,  refl:.3, bloom:4, shaft:0,  lights:8,  far:1024, grass:100},
  {scale:.8,  msaa:2, shadow:1024, taps:8,  pcss:0, ao:7,  refl:.4, bloom:4, shaft:0,  lights:10, far:1024, grass:160},
  {scale:1,   msaa:4, shadow:2048, taps:16, pcss:1, ao:12, refl:.5, bloom:6, shaft:12, lights:12, far:2048, grass:250},
  {scale:1,   msaa:4, shadow:4096, taps:28, pcss:1, ao:20, refl:1,  bloom:6, shaft:24, lights:12, far:4096, grass:330}];

// ---------- small maths ----------
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]], dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>{const l=Math.hypot(a[0],a[1],a[2])||1;return [a[0]/l,a[1]/l,a[2]/l];};
function mul(a,b){const o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)o[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];return o;}
function view(e,r,u,f){return new Float32Array([r[0],u[0],-f[0],0, r[1],u[1],-f[1],0, r[2],u[2],-f[2],0, -dot(r,e),-dot(u,e),dot(f,e),1]);}
function basis(f,up){f=norm(f);let r=cross(f,up||[0,1,0]);if(Math.hypot(...r)<1e-4)r=[1,0,0];r=norm(r);return [r,cross(r,f),f];}
const s2l=x=>x<=.04045?x/12.92:Math.pow((x+.055)/1.055,2.4);
function col(c,k){k=k===undefined?1:k;if(c===undefined)c=[1,1,1];
  return rawCol(c).slice(0,3).map(x=>s2l(x)*k);}
function matrix(o){const p=o.pos||[0,0,0],r=o.rot||[0,0,0],s=typeof o.scale==='number'?[o.scale,o.scale,o.scale]:o.scale||[1,1,1];
  const cx=Math.cos(r[0]),sx=Math.sin(r[0]),cy=Math.cos(r[1]),sy=Math.sin(r[1]),cz=Math.cos(r[2]),sz=Math.sin(r[2]); // turn z, then x, then y
  return [(cy*cz+sy*sx*sz)*s[0],cx*sz*s[0],(-sy*cz+cy*sx*sz)*s[0],0, (-cy*sz+sy*sx*cz)*s[1],cx*cz*s[1],(sy*sz+cy*sx*cz)*s[1],0,
          sy*cx*s[2],-sx*s[2],cy*cx*s[2],0, p[0],p[1],p[2],1];}

// ---------- meshes: {pos, nor, col?, idx} ----------
function finish(g){const {pos:p,nor:n,idx:t}=g; // every triangle turned to agree with its normals, so winding can never be wrong
  for(let i=0;i<t.length;i+=3){const [a,b,c]=[t[i]*3,t[i+1]*3,t[i+2]*3];
    const k=cross([p[b]-p[a],p[b+1]-p[a+1],p[b+2]-p[a+2]],[p[c]-p[a],p[c+1]-p[a+1],p[c+2]-p[a+2]]);
    if(k[0]*(n[a]+n[b]+n[c])+k[1]*(n[a+1]+n[b+1]+n[c+1])+k[2]*(n[a+2]+n[b+2]+n[c+2])<0){const q=t[i+1];t[i+1]=t[i+2];t[i+2]=q;}}
  return g;}
function box(w,h,d,bevel){const H=[w/2,h/2,d/2],b=Math.min(bevel===undefined?.01:bevel,H[0]*.98,H[1]*.98,H[2]*.98),pos=[],nor=[],idx=[],S=[-1,1];
  const id=(a,s)=>a*8+(s[a]>0?4:0)+(s[(a+1)%3]>0?2:0)+(s[(a+2)%3]>0?1:0);
  for(let a=0;a<3;a++)for(const s of S)for(const u of S)for(const v of S){const q=[0,0,0],n=[0,0,0],i=(a+1)%3,j=(a+2)%3;
    q[a]=s*H[a];q[i]=u*(H[i]-b);q[j]=v*(H[j]-b);n[a]=s;pos.push(...q);nor.push(...n);}
  for(let a=0;a<3;a++){for(let s=0;s<2;s++){const k=a*8+s*4;idx.push(k,k+1,k+2,k+2,k+1,k+3);}
    if(b>0){const i=(a+1)%3,j=(a+2)%3;for(const x of S)for(const y of S){const m=[0,0,0],q=[0,0,0];m[a]=q[a]=x;m[i]=q[i]=y;m[j]=-1;q[j]=1;
      const A=id(a,m),B=id(a,q),C=id(i,m),D=id(i,q);idx.push(A,B,C,C,B,D);}}}
  if(b>0)for(const x of S)for(const y of S)for(const z of S){const s=[x,y,z];idx.push(id(0,s),id(1,s),id(2,s));}
  return finish({pos,nor,idx});}
function lathe(profile,seg){seg=seg||24;const pos=[],nor=[],idx=[],n=profile.length; // profile: [[radius,y],...] from bottom to top
  for(let i=0;i<n;i++){const a=profile[Math.max(0,i-1)],b=profile[Math.min(n-1,i+1)],l=Math.hypot(b[1]-a[1],b[0]-a[0])||1,nr=(b[1]-a[1])/l,ny=-(b[0]-a[0])/l;
    for(let j=0;j<=seg;j++){const t=j/seg*Math.PI*2,c=Math.cos(t),s=Math.sin(t);pos.push(profile[i][0]*c,profile[i][1],profile[i][0]*s);nor.push(nr*c,ny,nr*s);}}
  for(let i=0;i<n-1;i++)for(let j=0;j<seg;j++){const k=i*(seg+1)+j;idx.push(k,k+1,k+seg+1,k+1,k+seg+2,k+seg+1);}
  return finish({pos,nor,idx});}
function cylinder(r0,r1,h,seg,bevel){const b=bevel===undefined?Math.min(r0,r1,h)*.08:bevel,y=h/2,e=1e-4; // doubled points keep the caps flat
  return lathe([[0,-y],[Math.max(r0-b-e,0),-y],[Math.max(r0-b,0),-y],[r0,-y+b],[r0-(r0-r1)*.02,-y+b+h*.02],[r1+(r0-r1)*.02,y-b-h*.02],[r1,y-b],[Math.max(r1-b,0),y],[Math.max(r1-b-e,0),y],[0,y]],seg);}
function sphere(r,seg){seg=seg||24;const p=[];for(let i=0;i<=seg/2;i++){const a=i/(seg/2)*Math.PI-Math.PI/2;p.push([Math.max(0,Math.cos(a)*r),Math.sin(a)*r]);}return lathe(p,seg);}
function plane(w,d,nx,nz,height){nx=nx||1;nz=nz||1;height=height||(()=>0);const pos=[],nor=[],idx=[],e=Math.min(w/nx,d/nz)*.5;
  for(let j=0;j<=nz;j++)for(let i=0;i<=nx;i++){const x=(i/nx-.5)*w,z=(j/nz-.5)*d;pos.push(x,height(x,z),z);nor.push(...norm([height(x-e,z)-height(x+e,z),2*e,height(x,z-e)-height(x,z+e)]));}
  for(let j=0;j<nz;j++)for(let i=0;i<nx;i++){const k=j*(nx+1)+i;idx.push(k,k+nx+1,k+1,k+1,k+nx+1,k+nx+2);}
  return finish({pos,nor,idx});}
function tube(path,r,seg){seg=seg||8;const pos=[],nor=[],idx=[],n=path.length;let u=null; // rope, wire, neon
  for(let i=0;i<n;i++){const f=norm(sub(path[Math.min(n-1,i+1)],path[Math.max(0,i-1)]));if(!u)u=norm(cross(f,Math.abs(f[1])<.9?[0,1,0]:[1,0,0]));
    const v=norm(cross(f,u));u=cross(v,f);for(let j=0;j<=seg;j++){const t=j/seg*Math.PI*2,q=[0,1,2].map(k=>u[k]*Math.cos(t)+v[k]*Math.sin(t));pos.push(...path[i].map((x,k)=>x+q[k]*r));nor.push(...q);}}
  for(let i=0;i<n-1;i++)for(let j=0;j<seg;j++){const k=i*(seg+1)+j;idx.push(k,k+1,k+seg+1,k+1,k+seg+2,k+seg+1);}
  return finish({pos,nor,idx});}
function merge(parts){const o={pos:[],nor:[],col:[],idx:[]}; // [{mesh, pos, rot, scale, color}] into one mesh: fewer draw calls
  for(const q of parts){const m=matrix(q),g=q.mesh,k=o.pos.length/3,c=q.color?[].concat(q.color).length===3?q.color:q.color:null,cc=c?rawCol(c):null;
    const s=[0,1,2].map(i=>m[i*4]**2+m[i*4+1]**2+m[i*4+2]**2);
    for(let i=0;i<g.pos.length;i+=3){const p=g.pos.slice?g.pos.slice(i,i+3):[g.pos[i],g.pos[i+1],g.pos[i+2]],n=[g.nor[i]/s[0],g.nor[i+1]/s[1],g.nor[i+2]/s[2]];
      for(let r=0;r<3;r++)o.pos.push(m[r]*p[0]+m[4+r]*p[1]+m[8+r]*p[2]+m[12+r]);
      o.nor.push(...norm([0,1,2].map(r=>m[r]*n[0]+m[4+r]*n[1]+m[8+r]*n[2])));
      if(cc)o.col.push(...cc);else if(g.col&&g.col.length)o.col.push(g.col[i],g.col[i+1],g.col[i+2]);else o.col.push(1,1,1);}
    for(const i of g.idx)o.idx.push(i+k);}
  return o;}
function normals(g){const m=new Map(),k=i=>[0,1,2].map(j=>Math.round(g.pos[i*3+j]*1e4)).join(),t=g.idx; // smooth normals for a mesh of your own; the winding must already be right
  for(let i=0;i<t.length;i+=3){const p=[0,1,2].map(j=>g.pos.slice(t[i+j]*3,t[i+j]*3+3)),n=cross(sub(p[1],p[0]),sub(p[2],p[0]));for(let j=0;j<3;j++){const q=k(t[i+j]),o=m.get(q)||[0,0,0];m.set(q,o.map((x,a)=>x+n[a]));}}
  g.nor=[];for(let i=0;i<g.pos.length/3;i++)g.nor.push(...norm(m.get(k(i))||[0,1,0]));return g;}
function rawCol(c){if(typeof c!=='string')return c;let h=c.replace('#','');if(h.length===3)h=h.replace(/./g,'$&$&');return [0,2,4].map(i=>parseInt(h.substr(i,2),16)/255);}

// ---------- one tiling 64x64x64 noise volume, made here: r coarse cloud, g fine cloud, b cell distance, a distance to cell border ----------
let NOISE=null;
function noiseVolume(){if(NOISE)return NOISE;const S=64,out=new Float32Array(S*S*S*4);let sd=7;const rnd=()=>{sd=(sd*1103515245+12345)&0x7fffffff;return sd/0x7fffffff;};
  const cloud=(ch,f0,oct)=>{for(let o=0,a=1;o<oct;o++,a*=.5){const f=f0<<o,L=new Float32Array(f*f*f).map(rnd),i0=[],i1=[],w=[];
      for(let i=0;i<S;i++){const x=i/S*f,k=Math.floor(x),t=x-k;i0.push(k%f);i1.push((k+1)%f);w.push(t*t*t*(t*(t*6-15)+10));}
      let q=ch;for(let z=0;z<S;z++)for(let y=0;y<S;y++){const A=(i0[z]*f+i0[y])*f,B=(i0[z]*f+i1[y])*f,C=(i1[z]*f+i0[y])*f,D=(i1[z]*f+i1[y])*f,wy=w[y],wz=w[z];
        for(let x=0;x<S;x++,q+=4){const p=i0[x],r=i1[x],wx=w[x],a0=L[A+p]+(L[A+r]-L[A+p])*wx,b0=L[B+p]+(L[B+r]-L[B+p])*wx,c0=L[C+p]+(L[C+r]-L[C+p])*wx,d0=L[D+p]+(L[D+r]-L[D+p])*wx;
          const m=a0+(b0-a0)*wy,n=c0+(d0-c0)*wy;out[q]+=a*(m+(n-m)*wz);}}}
    let lo=9,hi=-9;for(let q=ch;q<out.length;q+=4){lo=Math.min(lo,out[q]);hi=Math.max(hi,out[q]);}for(let q=ch;q<out.length;q+=4)out[q]=(out[q]-lo)/(hi-lo);};
  cloud(0,4,3);cloud(1,8,3);
  const F=6,P=[];for(let i=0;i<F*F*F;i++)P.push([rnd(),rnd(),rnd()]);
  let q=0;for(let z=0;z<S;z++)for(let y=0;y<S;y++)for(let x=0;x<S;x++,q+=4){const X=x/S*F,Y=y/S*F,Z=z/S*F,cx=X|0,cy=Y|0,cz=Z|0;let a=9,b=9;
    for(let k=-1;k<2;k++)for(let j=-1;j<2;j++)for(let i=-1;i<2;i++){const p=P[(((cz+k+F)%F)*F+(cy+j+F)%F)*F+(cx+i+F)%F],dx=cx+i+p[0]-X,dy=cy+j+p[1]-Y,dz=cz+k+p[2]-Z,d=dx*dx+dy*dy+dz*dz;if(d<a){b=a;a=d;}else if(d<b)b=d;}
    a=Math.sqrt(a);b=Math.sqrt(b);out[q+2]=Math.min(1,a);out[q+3]=Math.min(1,b-a);}
  return NOISE=out;}

// ---------- shaders ----------
const HEAD='#version 300 es\nprecision highp float;precision highp int;precision highp sampler3D;precision highp sampler2DShadow;\n#define SS smoothstep\n';
const TRI=HEAD+'out vec2 uv;void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,1,1);}';
const ENC=`
vec3 ENC(vec3 c){c=min(max(c,0.),vec3(60.));c/=1.+max(c.r,max(c.g,c.b));
#ifdef LDR
return sqrt(c);
#else
return c;
#endif
}
vec3 DEC(vec3 c){
#ifdef LDR
c*=c;
#endif
return c/max(1.-max(c.r,max(c.g,c.b)),.012);}
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
`;
const COMMON=ENC+`
uniform int uOn,uNL;uniform vec3 uEye,uSun,uSunC,uDisc,uZen,uHor,uGnd,uFogC,uFogP,uRimC;uniform float uTime,uWaterY,uHalo,uGlow,uSkyD,uFar;
uniform vec4 uLP[${MAXL}];uniform vec3 uLC[${MAXL}],uLT[${MAXL}];
uniform sampler3D uNoise;
bool on(int b){return (uOn&(1<<b))!=0;}
vec4 nz(float x,float y,float z){return textureLod(uNoise,vec3(x,y,z),0.);}
vec3 envSky(vec3 r){vec3 c=mix(uHor,uZen,pow(clamp(r.y,0.,1.),.55));return r.y<0.?mix(uHor,uGnd,min(1.,-r.y*5.)):c;}
// fog that thins with height, tinted towards the sun, plus the closed-form glow of every lamp in the haze
vec3 fogged(vec3 c,vec3 rd,float d){if(!on(9))return c;
  float k=rd.y*uFogP.y;float a=uFogP.x*exp(-uFogP.y*max(uEye.y-uFogP.z,0.));float od=abs(k)<1e-5?d:(1.-exp(-clamp(k*d,-8.,60.)))/k;
  float f=1.-exp(-a*od);vec3 fc=uFogC+uSunC*uGlow*pow(max(dot(rd,uDisc),0.),10.);
  c=mix(c,fc,f);
  for(int i=0;i<uNL;i++){vec3 q=uEye-uLP[i].xyz;float b=dot(rd,q),s=1./sqrt(max(dot(q,q)-b*b,.05));c+=uLC[i]*uHalo*s*(atan((d+b)*s)-atan(b*s));}
  return c;}
vec3 skyAt(vec3 d){float m=max(dot(d,uDisc),0.);return envSky(vec3(d.x,max(d.y,0.),d.z))+uSunC*(.10*pow(m,40.)+.25*pow(m,600.));}
#ifdef OUT
vec3 away(vec3 c,vec3 d,float s){return uFar>0.?mix(c,fogged(skyAt(d),d,uSkyD),SS(uFar*.35,uFar*.95,s)):c;} // far things turn into the sky behind them: no line at the horizon
#endif
`;
const VERT=`
layout(location=0) in vec3 aP;layout(location=1) in vec3 aN;layout(location=2) in vec3 aC;
layout(location=3) in vec4 i0;layout(location=4) in vec4 i1;layout(location=5) in vec4 i2;layout(location=6) in vec4 i3;layout(location=7) in vec4 iT;
uniform mat4 uVP;uniform float uSway,uTime;
vec3 place(out vec3 s){vec3 w=(mat4(i0,i1,i2,i3)*vec4(aP,1)).xyz;s=vec3(length(i0.xyz),length(i1.xyz),length(i2.xyz));
  if(uSway>0.){float k=uSway*max(0.,aP.y*s.y);w.x+=k*sin(uTime*1.3+i3.x*2.+i3.z);w.z+=k*.6*sin(uTime*.9+i3.z*3.);}return w;}
`;
const SCENE_V=HEAD+VERT+`
out vec3 vW,vN,vC,vL,vLN;flat out mat3 vR;flat out float vS;
void main(){vec3 s;vW=place(s);mat3 m=mat3(i0.xyz/s.x,i1.xyz/s.y,i2.xyz/s.z);vR=m;vLN=aN/s;vN=m*vLN;vC=aC*iT.rgb;vS=iT.a;vL=aP*s;gl_Position=uVP*vec4(vW,1);}`;
const DEPTH_V=HEAD+VERT+`
out vec3 vN;void main(){vec3 s;vec3 w=place(s);vN=mat3(i0.xyz/s.x,i1.xyz/s.y,i2.xyz/s.z)*(aN/s);gl_Position=uVP*vec4(w,1);}`;
const DEPTH_F=HEAD+'in vec3 vN;uniform mat3 uV3;out vec4 o;void main(){vec3 n=normalize(uV3*vN);o=vec4((gl_FrontFacing?n:-n)*.5+.5,1);}';

const SURFACE=`
uniform sampler2DShadow uShadow;uniform sampler2D uShadowRaw;uniform mat4 uSM;uniform vec4 uSP;uniform vec2 uSQ; // uSP: texel (m), width (m), depth (m), light size; uSQ: taps, pcss
vec2 vogel(int i,float n,float r){float a=float(i)*2.39996+r;return sqrt((float(i)+.5)/n)*vec2(cos(a),sin(a));}
#ifdef OUT
uniform sampler2DShadow uShadow2;uniform mat4 uSM2;uniform vec3 uSP2;uniform vec2 uCl; // uSP2: like uSP; uCl: clouds, shade
float beyond(vec3 w,vec3 n){if(uSP2.x<=0.)return 1.;float c=clamp(dot(n,uSun),.08,1.),sl=sqrt(1.-c*c),tn=min(sl/c,6.);vec3 s=(uSM2*vec4(w+n*uSP2.x*(.5+1.5*sl),1)).xyz*.5+.5;
  vec2 e=abs(s.xy-.5);float m=max(e.x,e.y);if(m>.495||s.z>1.)return 1.;float r=ign(gl_FragCoord.xy)*6.283,a=0.;
  for(int i=0;i<6;i++){vec2 o=vogel(i,6.,r)*1.5*uSP2.x/uSP2.y;a+=texture(uShadow2,vec3(s.xy+o,s.z-length(o)*uSP2.y*tn/uSP2.z-.0002));}return mix(a/6.,1.,SS(.43,.495,m));}
float shade(vec3 w){if(uCl.y<=0.)return 1.;vec2 p=mat2(.82,.57,-.57,.82)*(w.xz-uSun.xz/max(uSun.y,.2)*w.y)*.0021+uTime*vec2(.008,.003);
  return 1.-uCl.y*SS(.76-.5*uCl.x,.92-.5*uCl.x,nz(p.x,p.y,.31).r*.7+nz(p.y*2.7,p.x*2.7,.6).r*.3);}
const float EDGE=.36;
#else
float beyond(vec3 w,vec3 n){return 1.;}
const float EDGE=.44;
#endif
float sunlight(vec3 w,vec3 n){if(!on(4))return 1.;
  float c=clamp(dot(n,uSun),.05,1.),sl=sqrt(1.-c*c);vec3 s=(uSM*vec4(w+n*uSP.x*(.6+1.6*sl),1)).xyz*.5+.5;
  vec2 e=abs(s.xy-.5);if(max(e.x,e.y)>.495||s.z>1.)return beyond(w,n);
  float r=ign(gl_FragCoord.xy)*6.283,pen=1.6*uSP.x/uSP.y,tn=min(sl/c,5.);
  if(uSQ.y>.5){float b=0.,k=0.,R=.24/uSP.y;for(int i=0;i<12;i++){vec2 o=vogel(i,12.,r)*R;float z=texture(uShadowRaw,s.xy+o).r;if(z<s.z-length(o)*uSP.y*tn/uSP.z-.0006){b+=z;k++;}}
    if(k>.5)pen=clamp((s.z-b/k)*uSP.z*uSP.w/uSP.y,pen,R);}
  float a=0.,m=uSQ.x;for(int i=0;i<int(m);i++){vec2 o=vogel(i,m,r)*pen;a+=texture(uShadow,vec3(s.xy+o,s.z-length(o)*uSP.y*tn/uSP.z-.0004));}
  float ed=SS(EDGE,.495,max(e.x,e.y));return ed>0.?mix(a/m,beyond(w,n),ed):a/m;}
// light through moving water: seven ripples bend it, and it gathers where neighbouring rays cross (1 / determinant of the bending); red, green and blue bend a little differently
vec3 caustic(vec3 w,float deep){vec2 p=w.xz+uSun.xz/max(uSun.y,.3)*deep;p+=textureLod(uNoise,vec3(p*.13,uTime*.012),0.).rg*1.4;vec3 h=vec3(0);
  for(int i=0;i<7;i++){float a=float(i)*2.4+.3,k=4.2+1.9*float(i);vec2 u=vec2(cos(a),sin(a));h+=vec3(u.x*u.x,u.x*u.y,u.y*u.y)*sin(dot(p,u)*k+uTime*sqrt(k)*.6);}
  vec3 f=mix(.18,.52,SS(0.,.55,deep))*vec3(.95,1.,1.05);return min(1./(abs(1.+f*(h.x+h.z)+f*f*(h.x*h.z-h.y*h.y))+.10),vec3(7));}
`;
const SCENE_F=HEAD+COMMON+SURFACE+`
in vec3 vW,vN,vC,vL,vLN;flat in mat3 vR;flat in float vS;out vec4 o;
uniform vec3 uBase,uEmis,uDir;uniform vec4 uM0,uM1;uniform int uKind;uniform float uClipY,uAoDirect,uDetail,uRimP; // uM0 rough metal noise size; uM1 bump wet transl spare
uniform sampler2D uAO;uniform vec4 uAOs;
const mat3 TURN=mat3(.36,.48,-.8,-.8,.6,0,.48,.64,.6)*mat3(.8253,.5647,0,-.5647,.8253,0,0,0,1); // a crooked cut through the volume: flat ground never meets the same tile again
float px;vec4 N3(vec3 q,float f){return textureLod(uNoise,TURN*q*f+vS,max(0.,log2(px*f*64.)));}
float hash(float n){return fract(sin(n*91.345+vS*37.)*47453.5);}
vec2 fw; // pixel size along both joint directions: a joint thinner than a pixel is widened and weakened, or it breaks up into dots
float gap(float x,float w,float f){float k=max(w,f);return 1.-(1.-SS(0.,k,.5-abs(fract(x)-.5)))*min(1.,w/k);} // 0 in the joint, 1 on the board
// height in metres at local point p, ax = the axis the face looks along
float H(vec3 p,vec3 ax){
  if(uKind==1){vec3 cr=vec3(1)-uDir-ax;if(cr.x+cr.y+cr.z<.5)return .0015*N3(p,3.).g;float q=dot(p,cr)/uM0.w,id=floor(q),a=dot(p,uDir)/(uM0.w*13.)+hash(id);
    float g=gap(q,.045,fw.x)*gap(a,.0035,fw.y/13.);vec3 s=p*(1.-uDir*.93);return .009*g+.0022*N3(s+hash(id),5.).r+.0011*N3(s,14.).g+.0015*g*sin(hash(id+3.)*6.3+fract(q)*3.);}
  if(uKind==2){vec3 cr=vec3(0,1,0);vec3 al=ax.y>.5?vec3(1,0,0):vec3(1)-cr-ax;float q=ax.y>.5?p.z/uM0.w:p.y/uM0.w,id=floor(q),a=dot(p,al)/(uM0.w*2.6)+.5*mod(id,2.);
    return .012*gap(q,.1,fw.x)*gap(a,.04,fw.y/2.6)+.004*N3(p,2.5).g;}
  if(uKind==3){vec4 n=N3(p,1.1/uM0.w*.2);return uM0.w*(.10*n.r+.05*N3(p,.55/uM0.w).g+.03*min(n.a*4.,1.));}
  if(uKind==4)return .0012*N3(p,1.7).r+.0004*N3(p*(1.-uDir*.96),18.).g;
  if(uKind==5)return .010*sqrt(abs(sin(p.y/uM0.w*3.14159)))+.0012*N3(p,6.).g;
  if(uKind==6)return .0007*(sin(p.x*900.)*sin((p.y+p.z)*900.))*step(px,.001)+.012*N3(p*vec3(1,.15,1),.8).r;
  if(uKind==7)return .02*N3(p*vec3(1,.12,1),2.2).g+.008*N3(p*vec3(1,.3,1),6.).r;
#ifdef OUT
  if(uKind==8){vec3 cr=vec3(1)-uDir-ax;if(cr.x+cr.y+cr.z<.5)return .002*N3(p,3.).g;float q=dot(p,cr)/uM0.w*((vR*cr).y<0.?-1.:1.),id=floor(q),a=dot(p,uDir)/(uM0.w*1.15)+.5*mod(id,2.);return .14*uM0.w*fract(-q)*gap(a,.05,fw.y/1.15)+.006*N3(p,3.).g;} // rows along dir, each on top of the one below
  if(uKind==9)return .010*N3(p,.8).g+.004*N3(p,3.).r;
#endif
  return .0012*N3(p,4.).g;}
#ifdef OUT
uniform vec4 uMud;
#endif
#ifdef LAND
uniform sampler2D uMarks,uSplat;uniform vec4 uLand;uniform vec2 uFur;uniform vec3 uCol[11]; // uLand: half size, wet, rock, bare; uCol: pairs of ground, field, road, rock, soil, then snow
vec4 sp;float ml;
float furrow(vec2 p){return sp.g*sin(dot(p,uFur))*SS(.28,.04,px);}
float G(vec2 p){vec3 q=vec3(p.x,.3,p.y);return .05*N3(q,.35).g+.02*N3(q,1.4).g+.007*N3(q,5.).g+.085*furrow(p)-.10*textureLod(uMarks,p/(2.*uLand.x)+.5,ml).r*(.7+.6*N3(q,1.9).r);}
#define TWO(i,k) mix(uCol[i],uCol[i+1],k)
#endif
void light(vec3 n,vec3 V,vec3 L,vec3 Ls,vec3 E,vec3 alb,float tr,float a,vec3 F0,inout vec3 dif,inout vec3 spe){ // Ls: direction for the highlight, which knows the lamp has a size
  float nl=dot(n,L),w=tr*.5;dif+=E*alb*max(0.,(nl+w)/(1.+w))*(1.-tr*.35);
  if(tr>0.){float th=.75+.5*N3(vL,2.).r;dif+=E*tr*th*alb*(alb*.6+.4)*(max(0.,-nl)+.8*pow(max(0.,dot(-V,L)),5.));}
  float ns=max(0.,dot(n,Ls));if(ns<=0.)return;vec3 h=normalize(V+Ls);float nh=max(0.,dot(n,h)),nv=max(.04,dot(n,V)),a2=a*a,d=nh*nh*(a2-1.)+1.;
  float D=a2/(3.14159*d*d),k=a*.5,G=.25/((ns*(1.-k)+k)*(nv*(1.-k)+k));spe+=E*ns*min(D*G,900.)*(F0+(1.-F0)*pow(1.-max(0.,dot(h,V)),5.));}
float aoAt(float z){if(!on(3)||uAOs.z<.5)return 1.;vec2 p=gl_FragCoord.xy*uAOs.xy-.5;ivec2 b=ivec2(floor(p));vec2 f=fract(p);float s=0.,t=0.; // half size to full size without bleeding over edges
  for(int j=0;j<2;j++)for(int i=0;i<2;i++){vec3 q=texelFetch(uAO,b+ivec2(i,j),0).rgb;float d=(q.g+q.b/255.)*uAOs.w,k=(i==0?1.-f.x:f.x)*(j==0?1.-f.y:f.y)/(.01+abs(d-z)/z*12.)+1e-5;s+=q.r*k;t+=k;}return s/t;}
void main(){if(vW.y<uClipY)discard;
  vec3 V=uEye-vW;float dist=length(V);V/=dist;vec3 g=normalize(vN),ln=normalize(vLN);if(!gl_FrontFacing){g=-g;ln=-ln;}
  px=sqrt(max(length(dFdx(vL))*length(dFdy(vL)),1e-9));
  vec3 al=abs(ln),ax=al.y>=al.x&&al.y>=al.z?vec3(0,1,0):al.x>al.z?vec3(1,0,0):vec3(0,0,1);
  vec3 c0=uKind==2?(ax.y>.5?vec3(0,0,1):vec3(0,1,0)):max(vec3(1)-uDir-ax,0.),c1=uKind==2?max(vec3(1)-c0-ax,0.):uDir;fw=vec2(fwidth(dot(vL,c0)),fwidth(dot(vL,c1)))/uM0.w;
  bool under=vW.y<uWaterY;vec3 alb=vC*uBase,n=g;float rough=uM0.x,wet=0.,h=0.,pud=0.;
#ifdef LAND
  float gw,sn;vec3 q=vec3(vW.x,0,vW.z);px=mix(px,max(length(dFdx(vW)),length(dFdy(vW))),.4);
  {vec2 u=vW.xz/(2.*uLand.x)+.5;sp=texture(uSplat,u);vec2 mk=texture(uMarks,u).rg;ml=log2(max(px*float(textureSize(uMarks,0).x)/(2.*uLand.x),1.));if(max(abs(vW.x),abs(vW.z))>uLand.x){sp=vec4(vC,1);mk=vec2(0);} // past the edge the points carry the cover
    vec4 z=N3(q,.007),a=N3(q,.045),b=N3(q+7.,.31),c=N3(q+3.,2.1),f=N3(q,7.);float t=clamp(z.r*.8+a.r*.7+b.g*.5-.5,0.,1.);
    float rd=SS(.32,.62,sp.r+(b.g-.5)*.35+(c.g-.5)*.25),fd=SS(.35,.6,sp.g+(c.g-.5)*.4),st=uLand.z*SS(.88,.76,g.y+(b.r-.5)*.15);
    vec3 soil=TWO(8,b.g)*(.6+.8*f.g);alb=mix(TWO(0,t)*(.6+.8*c.g),soil,SS(.50,.66,b.r*.45+a.g*.35+z.g*.4-.1-.1*t)*uLand.w);
    alb=mix(alb,TWO(6,b.g)*(.55+.9*c.g),st);alb=mix(alb,TWO(2,b.g)*(.6+.8*f.g),fd);alb=mix(alb,TWO(4,c.g)*(.55+.9*f.r),rd);
    float w=min(px*.25,.3);sn=SS(.42-w,.60+w,sp.b*(.62+.75*b.r)+(c.g-.5)*.3-rd*.12+.1*furrow(vW.xz))*(1.-SS(.12,.45,mk.r))*(1.-st*.9);
    alb=mix(alb,soil*.62,SS(.10,.75,mk.r)*(.85-.35*rd));alb=mix(alb,uCol[10]*(.86+.28*c.g),sn);alb=mix(alb,vec3(.012),mk.g*.93*(.6+.5*c.g));
    gw=clamp((rd*.75+SS(.3,.8,mk.r)*.9+fd*.35)*(1.-sn),0.,1.);}
  if(on(1)&&uDetail>0.&&dist<140.){float e=max(.03,px*.9),k=G(vW.xz);vec2 d=(vec2(G(vW.xz+vec2(e,0)),G(vW.xz+vec2(0,e)))-k)/e*(1.-SS(50.,140.,dist))*mix(1.,.45,sn);n=normalize(g-vec3(d.x,0,d.y));}
#else
  // 1 noise: grain and blotches in the colour, fixed to the object (never to the screen)
  if(on(0)&&uM0.z>0.){vec3 s=uKind==1||uKind==4?1.-uDir*.93:vec3(1);float v=(N3(vL,.7).r-.5)*.9+(N3(vL*s,5.).g-.5)*1.1+(N3(vL*s,17.).r-.5)*.5;
    if(uKind==1){vec3 cr=vec3(1)-uDir-ax;v+=(hash(floor(dot(vL,cr)/uM0.w))-.5)*.8;}alb*=max(.15,1.+uM0.z*v);alb=mix(alb,alb*vec3(1.08,.99,.88),uM0.z*(N3(vL,.4).g-.3));
#ifdef OUT
    if(uKind==8){vec3 cr=max(vec3(1)-uDir-ax,0.);float id=floor(dot(vL,cr)/uM0.w*((vR*cr).y<0.?-1.:1.));alb*=1.+uM0.z*1.1*(hash(id*7.+floor(dot(vL,uDir)/(uM0.w*1.15)+.5*mod(id,2.)))-.5);}
    if(uKind==9)alb*=1.-uM0.z*.6*SS(.45,.8,N3(vL*vec3(1,.12,1),1.1).r);
#endif
    }
  // 2 bump: tilt the normal by the slope of H, measured in the object's own space
  if(on(1)&&uM1.x>0.&&uDetail>0.){float e=max(.0015,px*.8);h=H(vL,ax);vec3 d=vec3(H(vL+vec3(e,0,0),ax),H(vL+vec3(0,e,0),ax),H(vL+vec3(0,0,e),ax))-h;d=d/e*uM1.x;d-=ln*dot(d,ln);n=normalize(vR*normalize(ln-d));
    if(uKind==1)alb*=mix(1.,.35+.65*SS(.001,.008,h),.8);if(uKind==5)alb*=.72+28.*h;}
#endif
  // 3 roughness: puddles lie in low places, damp wood around them, dry boards between
  if(on(2)){rough=clamp(rough*(.8+.4*N3(vL,2.3).r),.05,1.);
#ifdef LAND
    {float m=N3(q+3.1,.13).r*.7+N3(q,.7).g*.3,k=uLand.y;wet=max(k*gw*SS(.35,.62,m),SS(.45,.05,vW.y-uWaterY-m*.3));pud=SS(.95-.35*k,1.03-.35*k,m)*SS(.45,.8,gw)*SS(.94,.99,g.y)*float(!under);
      alb*=mix(1.,.42,max(wet*.8,pud));rough=mix(mix(rough,.52,wet),.05,pud);n=normalize(mix(n,g,pud*.96));if(under)alb/=.7;}
#else
    if(uM1.y>0.&&!under){float m=N3(vec3(vW.x,0,vW.z)+3.1,.16).r*.75+N3(vec3(vW.x,0,vW.z),.8).g*.25;float up=SS(.6,.95,g.y);
      wet=SS(.98-uM1.y,1.12-uM1.y,m+.1)*mix(.5,1.,up);pud=SS(1.10-uM1.y,1.17-uM1.y,m+.09-h*4.)*up;
      alb*=mix(1.,.5,max(wet,pud));rough=mix(mix(rough,rough*.5,wet),.07,pud);n=normalize(mix(n,g,pud*.93));}
#endif
    if(under){alb*=.7;rough=.35;}}
#ifdef OUT
  if(uM1.w>0.){float k=clamp(uM1.w*SS(1.,.2,vL.y/uMud.w+(N3(vL,.9).r-.5)*1.2)*(.45+.75*N3(vL,3.).g),0.,.93),up=max(0.,g.y);alb=mix(alb,uMud.rgb*(.6+.7*N3(vL,8.).g),k);rough=mix(rough,.92,k);alb=mix(alb,uMud.rgb*1.5,up*up*.25*uM1.w*N3(vL,1.7).r);}
#endif
  float nv=max(dot(n,V),.001);vec3 dn=dFdx(n),dm=dFdy(n);float a=rough*rough;a=sqrt(min(1.,a*a+min(.18,.6*(dot(dn,dn)+dot(dm,dm))))); // calms sparkling bumps
  vec3 F0=mix(vec3(mix(.04,.025,pud)),alb,uM0.y);vec3 dA=alb*(1.-uM0.y);float tr=on(5)?uM1.z:0.;
  float ao=aoAt(1./gl_FragCoord.w),aod=mix(1.,ao,uAoDirect);vec3 dif=vec3(0),spe=vec3(0),ca=vec3(1);
  float deep=max(0.,uWaterY-vW.y);if(under){ca=vec3(.8);if(on(7)){float k=SS(0.,.12,deep)*exp(-deep*.45-dist*.035);ca=mix(ca,.12+.62*caustic(vW,deep),k);}ca*=exp(-deep*vec3(.55,.18,.14));}
  float sh=dot(uSunC,vec3(1))>0.?sunlight(vW,g):0.;
#ifdef OUT
  sh*=shade(vW);
#endif
  light(n,V,uSun,uSun,uSunC*sh*ca,dA,tr,a,F0,dif,spe);
  vec3 R=reflect(-V,n);
  for(int i=0;i<uNL;i++){vec3 c=uLP[i].xyz-vW,t=uLT[i],cd=c;float tt=dot(t,t); // t: half a tube, for neon
    if(tt>0.){cd=c+t*clamp(-dot(c,t)/tt,-1.,1.);vec3 q=t-dot(t,R)*R;c+=t*clamp(-dot(c,q)/max(dot(q,q),1e-4),-1.,1.);}
    float d2=dot(cd,cd),d=sqrt(d2),rr=uLP[i].w;float win=1.-pow(min(d/rr,1.),4.);if(win<=0.)continue;
    vec3 b=dot(c,R)*R-c;vec3 ls=normalize(c+b*min(1.,.10/max(length(b),1e-4))); // lamp of 10 cm, so a puddle shows a disc and not a dot
    light(n,V,cd/d,ls,uLC[i]*win*win/(d2+.012)*ca*aod,dA,tr,a,F0,dif,spe);}
  vec3 sk=mix(uGnd,mix(uZen,uHor,.45),n.y*.5+.5);dif+=dA*sk*ao*(under?exp(-deep*vec3(.6,.25,.2)):vec3(1));
  vec4 br=rough*vec4(-1,-.0275,-.572,.022)+vec4(1,.0425,1.04,-.04);float a4=min(br.x*br.x,exp2(-9.28*nv))*br.x+br.y;vec2 AB=vec2(-1.04,1.04)*a4+br.zw;
  vec3 en=mix(envSky(R),sk,rough*rough);spe+=en*(F0*AB.x+AB.y)*ao*(under?.2:1.);
  vec3 c=dif+spe+uEmis*vC;
  // 9 rim: only on upright or curved sides; flat ground seen at a low angle would turn milky
  if(on(8)&&!under)c+=uRimC*uRimP*pow(1.-max(dot(g,V),0.),3.5)*(1.-SS(.75,.98,abs(g.y)))*(.35+.65*max(0.,dot(g,uSun)*.6+.4))*ao*(.25+alb*1.5);
  if(!under)c=fogged(c,-V,dist);
#ifdef OUT
  c=away(c,-V,dist);
#endif
  o=vec4(ENC(c),clamp((vW.y-uWaterY)/3.,0.,1.));}`;

const SKY_F=HEAD+COMMON+`in vec2 uv;out vec4 o;uniform vec3 uR,uU,uF;uniform float uStars,uDiscS;uniform vec2 uCl;
#ifdef CLOUDS
float cl(vec2 a,vec2 o){vec2 b=a*3.1+.2-o*2.5;a-=o;return nz(a.x,a.y,.31).r*.62+nz(b.x,b.y,.6).r*.27;}
#endif
void main(){vec2 q=uv*2.-1.;vec3 d=normalize(uF+uR*q.x+uU*q.y),c=skyAt(d);float m=dot(d,uDisc);
  if(uStars>0.&&d.y>0.){vec3 p=d*150.,g=floor(p);float r=fract(sin(dot(g,vec3(12.99,78.23,37.72)))*43758.5);if(r>.992)c+=uStars*SS(.38,0.,length(p-g-.5))*fract(r*911.)*SS(.02,.35,d.y)*(.7+.3*sin(uTime*2.+r*999.));}
#ifdef CLOUDS
  if(d.y>.005){vec2 a=mat2(.82,.57,-.57,.82)*d.xz/(d.y+.11)*.052+uTime*vec2(.0011,.0004);a.x*=.42;float q=cl(a,vec2(0))+nz(a.x*8.3,a.y*8.3,.1).g*.14,lo=.72-.6*uCl.x;
    c=mix(c,mix(uHor*.62+uZen*.18,uHor*.75+uSunC*(.17+.42*pow(max(m,0.),6.)),clamp(.55+(q-cl(a,uDisc.xz*.012)-.07)*4.2,0.,1.)),SS(lo,lo+.22,q)*SS(0.,.12,d.y)*.86);}
#endif
  c=fogged(c,d,uSkyD);float r=acos(clamp(m,-1.,1.))/uDiscS;if(uDiscS>0.&&r<1.05){float s=texture(uNoise,d*2.7).r;c=mix(c,uSunC*1.5*(.35+.95*s),SS(1.05,.93,r)*exp(-uFogP.x*8.));}
  o=vec4(ENC(c),1);}`;

// grass: a square of tufts round the eye. A tuft belongs to its place on the ground, not to the square, so nothing jumps when that moves; far tufts only get lower
const GRASS_V=HEAD+COMMON+`uniform mat4 uVP;uniform sampler2D uHeight,uSplat,uMarks;uniform vec4 uLand,uGr;uniform vec3 uGe,uBl[3];uniform vec2 uFoc; // uGr: tufts per side, spacing, height, reach; uGe: the eye
out vec3 vW,vC;out float vT;flat out vec3 vNn;
#define T(x,y) texelFetch(uHeight,min(i+ivec2(x,y),ivec2(m)),0).r
float hgt(vec2 p){float m=float(textureSize(uHeight,0).x-1);vec2 q=(p/(2.*uLand.x)+.5)*m,f=fract(q);ivec2 i=ivec2(q);float b=T(1,0),c=T(0,1);if(f.x+f.y<1.){float a=T(0,0);return a+f.x*(b-a)+f.y*(c-a);}float d=T(1,1);return d+(1.-f.x)*(c-d)+(1.-f.y)*(b-d);}
vec4 h4(vec2 p){vec4 q=fract(vec4(p.xyxy)*vec4(.1031,.1030,.0973,.1099));q+=dot(q,q.wzxy+33.33);return fract((q.xxyz+q.yzzw)*q.zywx);}
void main(){int n=int(uGr.x),id=gl_InstanceID;gl_Position=vec4(2,2,2,1);vec2 p=vec2(id%n,id/n)-uGr.x*.5+floor(uFoc/uGr.y),c=mod(p,4096.);vec4 h=h4(c+5.);p=(p+h.xy)*uGr.y;if(max(abs(p.x),abs(p.y))>uLand.x*.99)return;
  vec2 u=p/(2.*uLand.x)+.5,mk=textureLod(uMarks,u,0.).rg;float y=hgt(p),d=length(vec3(p.x,y,p.y)-uGe),n1=nz(p.x*.07,p.y*.07,.2).r,n2=nz(p.x*.02,p.y*.02,.7).r;
  float s=(.35+.95*h.z*h.z)*(.45+1.2*n1)*SS(uGr.w,uGr.w*.55,d+h.w*.12*uGr.w)*SS(.1,.7,textureLod(uSplat,u,0.).a+(n1-.5)*.4)*(1.-.85*SS(.08,.35,mk.r))*(1.-mk.g);if(s<.06||y<uWaterY+.04)return;
  int bl=gl_VertexID/7,k=clamp(gl_VertexID%7-1,0,4);vec4 g=h4(c*1.7+float(bl)*17.3+9.);float an=g.x*6.283,t=k<2?0.:k<4?.55:1.,H=uGr.z*s*(.6+.8*g.y),w=(k==4?0.:(k&1)==0?-1.:1.)*.0085*(1.+d*.045)*(1.-t*.55);
  vec2 a=vec2(cos(an),sin(an)),l=a*(.18+.75*g.z)*H*t*t+vec2(.26,.11)*(sin(uTime*1.7+p.x*.22+p.y*.13+g.w)*.5+sin(uTime*3.9+p.x*.9+g.w*6.)*.2)*t*t*H;
  vW=vec3(p.x+(g.z-.5)*.22+l.x-a.y*w,y-.03+H*t*(1.-.25*g.z),p.y+(g.w-.5)*.22+l.y+a.x*w);vT=t;vC=mix(mix(uBl[0],uBl[1],clamp(n2*1.6-.45+g.x*.35,0.,1.)),uBl[2],g.y*g.y*.6);vNn=normalize(vec3(a.x*.5,1.1,a.y*.5));gl_Position=uVP*vec4(vW,1);}`;
const GRASS_F=HEAD+COMMON+SURFACE+`in vec3 vW,vC;in float vT;flat in vec3 vNn;out vec4 o;
void main(){vec3 V=uEye-vW;float d=length(V);V/=d;vec3 E=uSunC*sunlight(vW,vec3(0,1,0))*shade(vW)*(.55*max(0.,dot(vNn,uSun))+.18+.9*vT*pow(max(0.,dot(-V,uSun)),3.))+mix(uGnd,mix(uZen,uHor,.45),.85);
  for(int i=0;i<uNL;i++){vec3 c=uLP[i].xyz-vW;float d2=dot(c,c),q=1.-pow(min(sqrt(d2)/uLP[i].w,1.),4.);E+=uLC[i]*q*q/(d2+.3)*.6;}
  o=vec4(ENC(fogged(vC*E*(.32+.80*vT),-V,d)),clamp((vW.y-uWaterY)/3.,0.,1.));}`;

const WATER_V=HEAD+'uniform mat4 uVP;uniform vec3 uEye;uniform float uWaterY;uniform vec2 uNF;out vec3 vW;void main(){vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1)*2.-1.;float r=max(600.,uNF.y);vW=vec3(uEye.x+p.x*r,uWaterY,uEye.z+p.y*r);gl_Position=uVP*vec4(vW,1);}';
const WATER_F=HEAD+COMMON+`in vec3 vW;out vec4 o;uniform sampler2D uScene,uDepth,uRefl;uniform vec2 uRes,uNF;uniform vec3 uWC,uAbs,uWv; // uWv: height, size, speed
float lin(float d){return uNF.x*uNF.y/(uNF.y-d*(uNF.y-uNF.x));}
float wh(vec2 p,float l){float t=uTime*uWv.z;return textureLod(uNoise,vec3(p*.11+vec2(t*.013,t*.008),t*.012),l).r+.45*textureLod(uNoise,vec3(p.yx*.31-vec2(t*.021,-t*.017),t*.02),l+1.4).r+.16*textureLod(uNoise,vec3(p*.83+t*.03,t*.05),l+2.8).g;}
void main(){vec2 s=gl_FragCoord.xy/uRes;vec3 V=uEye-vW;float dist=length(V),zw=1./gl_FragCoord.w;V/=dist;
  vec2 p=vW.xz/uWv.y;float l=log2(max(1.,dist*.011*64.*.11/uWv.y*3.)),e=.10*exp2(l);float h=wh(p,l);vec2 gr=vec2(wh(p+vec2(e,0),l)-h,wh(p+vec2(0,e),l)-h)/e*uWv.x;gr/=1.+dist*.018;
  vec3 n=normalize(vec3(-gr.x,1,-gr.y));
  float z=lin(texture(uDepth,s).r);if(z<zw)for(int i=0;i<4;i++){vec2 q=s+(vec2(i&1,i>>1)*2.-1.)*1.5/uRes;float y=lin(texture(uDepth,q).r);if(y>zw){z=y;s=q;break;}} // at an object's edge the depth may be the object's: take a neighbour, or the edge turns jagged
#ifdef OUT
  if(z<=zw){o=texelFetch(uScene,ivec2(gl_FragCoord.xy),0);return;} // dry land, and it has its fog already
#endif
  float th=(z-zw)*dist/zw;vec2 ro=n.xz*vec2(1,.7)*.07*min(th,1.2)/max(zw*.35,1.);float z2=lin(texture(uDepth,s+ro).r);if(z2>zw){z=z2;}else ro=vec2(0);
  float t2=(z-zw)*dist/zw;vec3 un=DEC(texture(uScene,s+ro).rgb),T=exp(-t2*uAbs);vec3 body=uWC*(uZen+uHor+uSunC*.12);un=un*T+body*(1.-T);
  float nv=max(dot(n,V),.0),F=.02+.98*pow(1.-nv,5.);F=mix(F,.6,.35*SS(.5,1.,F));vec3 r=reflect(-V,n);r.y=abs(r.y);vec3 rc;
  if(on(6)){float hh=texture(uRefl,s).a;hh=max(hh,texture(uRefl,s+vec2(0,-.012)).a*.6);float k=(.12+.88*min(1.,hh*2.2))/(1.+dist*.02); // a: height of the mirrored thing, so its foot stays at its foot
    vec2 of=vec2(n.x,n.z*1.6)*.19*k;rc=vec3(0);for(int i=0;i<7;i++){float j=(float(i)-3.)*.0062*k;rc+=DEC(texture(uRefl,clamp(s+of+vec2(0,j),.001,.999)).rgb);}rc/=7.;}
  else rc=fogged(envSky(r),r,uSkyD);
  vec3 hv=normalize(V+uDisc);float nh=max(dot(n,hv),0.);vec3 c=mix(un,rc,F)+uSunC*F*.9*pow(nh,900.)*8.;
  c=fogged(mix(DEC(texture(uScene,s).rgb),c,SS(0.,.05,th)),-V,dist); // what lies under water carries no fog yet: fog the mix, or a dark seam runs along the shore
#ifdef OUT
  c=away(c,-V,dist);
#endif
  o=vec4(ENC(c),1);}`;

const AO_F=HEAD+ENC+`in vec2 uv;out vec4 o;uniform sampler2D uDepth,uNrm;uniform vec2 uNF,uTan,uRes;uniform vec4 uA; // radius, strength, samples, depth range
float lin(float d){return uNF.x*uNF.y/(uNF.y-d*(uNF.y-uNF.x));}
vec3 P(vec2 u){float z=lin(texture(uDepth,u).r);return vec3((u*2.-1.)*uTan*z,-z);}
void main(){vec3 p=P(uv);float z=-p.z,R=uA.x,k=clamp(z/uA.w,0.,1.),kk=floor(k*255.)/255.;vec2 pk=vec2(kk,(k-kk)*255.);if(z>uA.w*.9){o=vec4(1,pk,1);return;}
  vec3 n=normalize(texture(uNrm,uv).xyz*2.-1.);float rp=min(R*.5*uRes.y/(uTan.y*z),uRes.y*.22),f0=ign(gl_FragCoord.xy)*6.283,s=0.;int N=int(uA.z);
  for(int i=0;i<N;i++){float a=(float(i)+.5)/uA.z,t=float(i)*2.39996*1.7+f0;vec3 v=P(uv+vec2(cos(t),sin(t))*a*rp/uRes)-p;float vv=dot(v,v),vn=dot(v,n)-.012-.0022*z,f=max(R*R-vv,0.)/(R*R);s+=f*f*f*max(vn/(vv+.004),0.)*R;}
  float a=max(0.,1.-uA.y*6.*s/uA.z);o=vec4(mix(a,1.,SS(.5,.9,z/uA.w)),pk,1);}`;
const BLUR_F=HEAD+`in vec2 uv;out vec4 o;uniform sampler2D uSrc;uniform vec2 uStep;
void main(){vec3 c=texture(uSrc,uv).rgb;float z=c.g+c.b/255.,s=c.r*.3,t=.3;for(int i=-3;i<=3;i++){if(i==0)continue;vec3 q=texture(uSrc,uv+uStep*float(i)).rgb;float w=(.3-.06*abs(float(i)))*max(0.,1.-abs(q.g+q.b/255.-z)/z*26.);s+=q.r*w;t+=w;}o=vec4(s/t,c.gb,1);}`;
const SHAFT_F=HEAD+COMMON+SURFACE+`in vec2 uv;out vec4 o;uniform vec3 uR,uU,uF;uniform sampler2D uDepth;uniform vec2 uNF;uniform float uN,uPow;
void main(){vec2 q=uv*2.-1.;vec3 d=uF+uR*q.x+uU*q.y;float z=uNF.x*uNF.y/(uNF.y-texture(uDepth,uv).r*(uNF.y-uNF.x)),m=min(z,uSP.y*.8),s=0.,j=ign(gl_FragCoord.xy);
  for(int i=0;i<int(uN);i++){float t=(float(i)+j)/uN*m;vec3 w=uEye+d*t;if(w.y<uWaterY)break;vec3 k=(uSM*vec4(w,1)).xyz*.5+.5;s+=texture(uShadow,vec3(k.xy,k.z-.001))*exp(-uFogP.y*(w.y-uFogP.z));}
  float g=.25+.75*pow(max(dot(normalize(d),uDisc),0.),6.);o=vec4(ENC(uSunC*uPow*g*(1.-exp(-uFogP.x*s/uN*m))),1);}`;
const DOWN_F=HEAD+ENC+`in vec2 uv;out vec4 o;uniform sampler2D uSrc;uniform vec2 uPx;uniform vec3 uTh; // threshold, first?, exposure
vec3 S(vec2 d){vec3 c=DEC(texture(uSrc,uv+d*uPx).rgb);if(uTh.y>.5){float b=max(c.r,max(c.g,c.b))*uTh.z,k=clamp((b-uTh.x*.6)/(uTh.x*.8),0.,1.);c*=k*k*max(b-uTh.x*.4,0.)/max(b,1e-4);c/=1.+.25*b;}return c;}
void main(){vec3 c=S(vec2(0))*.25;c+=(S(vec2(-1,-1))+S(vec2(1,-1))+S(vec2(-1,1))+S(vec2(1,1)))*.125;c+=(S(vec2(-2,0))+S(vec2(2,0))+S(vec2(0,2))+S(vec2(0,-2)))*.0625;o=vec4(ENC(c),1);}`;
const UP_F=HEAD+ENC+`in vec2 uv;out vec4 o;uniform sampler2D uSrc,uAdd;uniform vec2 uPx;uniform float uK;
void main(){vec3 c=vec3(0);for(int j=-1;j<2;j++)for(int i=-1;i<2;i++)c+=DEC(texture(uSrc,uv+vec2(i,j)*uPx).rgb)*float((2-abs(i))*(2-abs(j)));o=vec4(ENC(DEC(texture(uAdd,uv).rgb)+c/16.*uK),1);}`;
const FINAL_F=HEAD+ENC+`in vec2 uv;out vec4 o;uniform sampler2D uScene,uBloom,uShaft;uniform vec4 uG;uniform vec2 uSpx; // exposure, bloom, aces?, vignette
vec3 aces(vec3 v){v=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*v;vec3 a=v*(v+.0245786)-.000090537,b=v*(.983729*v+.432951)+.238081;
  return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*(a/b),0.,1.);}
void main(){vec3 c=DEC(texture(uScene,uv).rgb);if(uSpx.x>0.){vec3 s=vec3(0);for(int j=0;j<2;j++)for(int i=0;i<2;i++)s+=DEC(texture(uShaft,uv+(vec2(i,j)*2.-1.)*uSpx).rgb);c+=s*.25;}
  if(uG.y>0.)c+=DEC(texture(uBloom,uv).rgb)*uG.y;c*=uG.x*(1.-uG.w*pow(length(uv-.5)*1.35,2.6));
  c=uG.z>.5?aces(c/.6):clamp(c,0.,1.);c=mix(c*12.92,1.055*pow(max(c,1e-5),vec3(1./2.4))-.055,step(.0031308,c));o=vec4(c+(ign(gl_FragCoord.xy)-.5)/255.,1);}`;

const UNIT={uNoise:0,uShadow:1,uShadowRaw:2,uAO:3,uScene:4,uDepth:5,uRefl:6,uSrc:7,uAdd:8,uNrm:9,uBloom:10,uShaft:11,uShadow2:13,uMarks:14,uHeight:16,uSplat:17}; // 12: fx_kit, 15: making textures

// ---------- the kit ----------
function LightKit(canvas,opt){
  opt=Object.assign({quality:2,auto:true,maxDpr:1.5,noFloat:false,targetFps:50,onQuality:null,onLost:null},opt);
  const gl=canvas.getContext('webgl2',{antialias:false,alpha:false,depth:false,stencil:false,powerPreference:'high-performance',preserveDrawingBuffer:!!opt.keep});
  if(!gl)return null;const T2=gl.TEXTURE_2D; // the page must show its own 2D fallback or a message
  const st={on:{},level:Math.max(0,Math.min(3,opt.quality)),lost:false,time:0,fixed:null,top:0,out:false};st.top=st.level;TECH.forEach(t=>st.on[t]=true);
  const S={sun:{dir:norm([.4,.8,.3]),color:[1,1,1],size:.045,center:null,range:14,far:0,disc:null,discSize:0},sky:{},rim:{},fog:null,water:null,cam:{eye:[0,2,6],target:[0,1,0],fov:45,near:.1,far:500},
    look:{exposure:1,bloom:.12,threshold:1,vignette:.35,ao:1,aoRadius:.55,aoOnLamps:.55}};
  const lights=[],meshes=[];let G=null,W=0,HH=0,land=null,frames=[],last=0,span=0,cool=0,slow=0,good=0,rose=false,failed=false;
  const kit={gl,meshes,lights,look:S.look,names:TECH,ms:null,passes:{},info:{},epoch:0,overlay:null}; // overlay: a function that draws see-through things, see render()

  function program(vs,fs,def){const p=gl.createProgram();[[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]].forEach(([t,s])=>{s=s.replace('es\n','es\n'+(G.ldr?'#define LDR\n':'')+(def||''));
      const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);gl.attachShader(p,h);p['s'+t]=h;});
    gl.linkProgram(p);return p;}
  function ready(p){if(p.u)return p;if(!gl.getProgramParameter(p,gl.LINK_STATUS)&&!gl.isContextLost()){const l=[gl.VERTEX_SHADER,gl.FRAGMENT_SHADER].map(t=>gl.getShaderInfoLog(p['s'+t])).join('\n')+gl.getProgramInfoLog(p);throw new Error('light_kit shader: '+l);}
    p.u={};gl.useProgram(p);const n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS)||0;
    for(let i=0;i<n;i++){const a=gl.getActiveUniform(p,i),k=a.name.replace('[0]',''),l=gl.getUniformLocation(p,a.name);
      p.u[k]={[gl.FLOAT]:v=>gl.uniform1f(l,v),[gl.INT]:v=>gl.uniform1i(l,v),[gl.FLOAT_VEC2]:v=>gl.uniform2fv(l,v),[gl.FLOAT_VEC3]:v=>gl.uniform3fv(l,v),[gl.FLOAT_VEC4]:v=>gl.uniform4fv(l,v),[gl.FLOAT_MAT3]:v=>gl.uniformMatrix3fv(l,false,v),[gl.FLOAT_MAT4]:v=>gl.uniformMatrix4fv(l,false,v)}[a.type]||(v=>gl.uniform1i(l,v));
      if(k in UNIT)gl.uniform1i(l,UNIT[k]);}
    return p;}
  const need=(n,...a)=>G.p[n]||(G.p[n]=ready(program(...a))),OUT='#define OUT\n'; // made when first asked for: other games never carry them
  function programs(){const P=G.p,o=st.out;return {scene:o?need('sceneO',SCENE_V,SCENE_F,OUT):P.scene,water:o?need('waterO',WATER_V,WATER_F,OUT):P.water,sky:S.sky.clouds>0?need('skyC',TRI,SKY_F,'#define CLOUDS\n'):P.sky,land:land&&need('land',SCENE_V,SCENE_F,OUT+'#define LAND\n'),grass:land&&land.grass&&need('grass',GRASS_V,GRASS_F,OUT)};}
  const outdoors=()=>{st.out=true;if(G&&!st.lost)programs();};
  function use(p,vals){ready(p);gl.useProgram(p);for(const k in vals)if(p.u[k])p.u[k](vals[k]);return p;}
  function tex(w,h,f,filter,mip){const t=gl.createTexture();gl.activeTexture(gl.TEXTURE15);gl.bindTexture(T2,t);gl.texStorage2D(T2,mip?1+Math.floor(Math.log2(w)):1,f,w,h);const an=mip&&gl.getExtension('EXT_texture_filter_anisotropic');if(an)gl.texParameterf(T2,an.TEXTURE_MAX_ANISOTROPY_EXT,4);
    [['MIN_FILTER',mip?gl.LINEAR_MIPMAP_LINEAR:filter||gl.LINEAR],['MAG_FILTER',filter||gl.LINEAR],['WRAP_S',gl.CLAMP_TO_EDGE],['WRAP_T',gl.CLAMP_TO_EDGE]].forEach(a=>gl.texParameteri(T2,gl['TEXTURE_'+a[0]],a[1]));return t;}
  function target(w,h,f,depth){w=Math.max(1,Math.round(w));h=Math.max(1,Math.round(h));const r={w,h,fb:gl.createFramebuffer(),t:f?tex(w,h,f):null,d:depth?tex(w,h,gl.DEPTH_COMPONENT24,gl.NEAREST):null};
    gl.bindFramebuffer(gl.FRAMEBUFFER,r.fb);if(r.t)gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,T2,r.t,0);else{gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);}
    if(r.d)gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,T2,r.d,0);r.ok=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;return r;}
  function drop(r){if(!r)return;if(r.t)gl.deleteTexture(r.t);if(r.d)gl.deleteTexture(r.d);if(r.rc)gl.deleteRenderbuffer(r.rc);if(r.rd)gl.deleteRenderbuffer(r.rd);gl.deleteFramebuffer(r.fb);}
  function bind(u,t,sampler){gl.activeTexture(gl.TEXTURE0+u);gl.bindTexture(T2,t);gl.bindSampler(u,sampler||null);}
  function to(r){gl.bindFramebuffer(gl.FRAMEBUFFER,r?r.fb:null);gl.viewport(0,0,r?r.w:canvas.width,r?r.h:canvas.height);}

  function boot(){ // everything the graphics card holds; called again after a lost context
    G={ldr:false};const ext=!opt.noFloat&&(gl.getExtension('EXT_color_buffer_float')||gl.getExtension('EXT_color_buffer_half_float'));G.ldr=!ext;
    G.fmt=ext?gl.RGBA16F:gl.RGBA8;let probe=target(4,4,G.fmt);if(!probe.ok&&ext){G.ldr=true;G.fmt=gl.RGBA8;}drop(probe);
    G.timer=gl.getExtension('EXT_disjoint_timer_query_webgl2');const dbg=gl.getExtension('WEBGL_debug_renderer_info');
    G.samples=Math.min(4,...(gl.getInternalformatParameter(gl.RENDERBUFFER,G.fmt,gl.SAMPLES)||[0]).slice(0,1));
    kit.info={gpu:dbg?gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL):'?',hdr:!G.ldr,timer:!!G.timer,msaa:G.samples};
    G.p={scene:program(SCENE_V,SCENE_F),depth:program(DEPTH_V,DEPTH_F),sky:program(TRI,SKY_F),water:program(WATER_V,WATER_F),ao:program(TRI,AO_F),blur:program(TRI,BLUR_F),shaft:program(TRI,SHAFT_F),down:program(TRI,DOWN_F),up:program(TRI,UP_F),final:program(TRI,FINAL_F)};
    G.empty=gl.createVertexArray();const nt=G.noise=gl.createTexture();gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_3D,nt);const v=noiseVolume();
    if(G.ldr)gl.texImage3D(gl.TEXTURE_3D,0,gl.RGBA8,64,64,64,0,gl.RGBA,gl.UNSIGNED_BYTE,Uint8Array.from(v,x=>x*255+.5));else gl.texImage3D(gl.TEXTURE_3D,0,gl.RGBA16F,64,64,64,0,gl.RGBA,gl.FLOAT,v);
    gl.generateMipmap(gl.TEXTURE_3D);gl.texParameteri(gl.TEXTURE_3D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_3D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    G.cmp=gl.createSampler();[[gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE],[gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL],[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]].forEach(a=>gl.samplerParameteri(G.cmp,...a));
    W=0;G.q=[];meshes.forEach(upload);if(land)land.boot();kit.epoch++;}
  function sizes(){const L=LEVEL[st.level],dpr=Math.min(root.devicePixelRatio||1,opt.maxDpr);let w=st.fixed?st.fixed[0]:Math.round((canvas.clientWidth||canvas.width)*dpr),h=st.fixed?st.fixed[1]:Math.round((canvas.clientHeight||canvas.height)*dpr);
    w=Math.max(16,w);h=Math.max(16,h);const far=S.sun.far>0?L.far:0;if(far!==G.far){drop(G.sm2);G.sm2=far?target(far,far,null,true):null;G.far=far;}if(w===W&&h===HH&&G.level===st.level)return;W=w;HH=h;G.level=st.level;if(canvas.width!==w)canvas.width=w;if(canvas.height!==h)canvas.height=h;
    [G.main,G.res,G.pre,G.ao1,G.ao2,G.refl,G.shaft,G.sm,...(G.bloom||[]),...(G.up||[])].forEach(drop);
    const rw=Math.max(8,Math.round(w*L.scale)),rh=Math.max(8,Math.round(h*L.scale)),ms=Math.min(L.msaa,G.samples);
    const m=G.main={w:rw,h:rh,fb:gl.createFramebuffer(),rc:gl.createRenderbuffer(),rd:gl.createRenderbuffer()};gl.bindFramebuffer(gl.FRAMEBUFFER,m.fb);
    gl.bindRenderbuffer(gl.RENDERBUFFER,m.rc);gl.renderbufferStorageMultisample(gl.RENDERBUFFER,ms,G.fmt,rw,rh);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.RENDERBUFFER,m.rc);
    gl.bindRenderbuffer(gl.RENDERBUFFER,m.rd);gl.renderbufferStorageMultisample(gl.RENDERBUFFER,ms,gl.DEPTH_COMPONENT24,rw,rh);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,m.rd);
    G.res=target(rw,rh,G.fmt,true);G.pre=target(rw/2,rh/2,gl.RGBA8,true);G.ao1=target(rw/2,rh/2,gl.RGBA8);G.ao2=target(rw/2,rh/2,gl.RGBA8);G.refl=target(rw*L.refl,rh*L.refl,G.fmt,true);G.shaft=target(rw/4,rh/4,G.fmt);G.sm=target(L.shadow,L.shadow,null,true);
    G.bloom=[];G.up=[];for(let i=0,a=rw/2,b=rh/2;i<L.bloom&&Math.min(a,b)>=4;i++,a/=2,b/=2){G.bloom.push(target(a,b,G.fmt));G.up.push(target(a,b,G.fmt));}}
  function upload(m){const g=m.geo,n=g.pos.length/3;m.vao=gl.createVertexArray();gl.bindVertexArray(m.vao);
    const buf=(d,l,s)=>{const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,d,gl.STATIC_DRAW);gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,s,gl.FLOAT,false,0,0);return b;};
    const c=new Float32Array(n*3).fill(1);if(g.raw)c.set(g.raw);else if(g.col&&g.col.length===n*3)for(let i=0;i<c.length;i++)c[i]=s2l(g.col[i]);
    m.bufs=[buf(new Float32Array(g.pos),0,3),buf(new Float32Array(g.nor),1,3),buf(c,2,3)];
    m.ib=gl.createBuffer();gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,m.ib);m.count=g.idx.length;gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(g.idx),gl.STATIC_DRAW);
    m.inst=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,m.inst);for(let i=0;i<5;i++){gl.enableVertexAttribArray(3+i);gl.vertexAttribPointer(3+i,4,gl.FLOAT,false,80,i*16);gl.vertexAttribDivisor(3+i,1);}
    gl.bindVertexArray(null);m.dirty=true;}
  function draw(p,filter,mat){for(const m of meshes){if(!m.visible||!m.n||(filter&&!filter(m.mat)))continue;if(m.dirty){gl.bindBuffer(gl.ARRAY_BUFFER,m.inst);gl.bufferData(gl.ARRAY_BUFFER,m.data,gl.DYNAMIC_DRAW);m.dirty=false;}
      const a=m.mat;p.u.uSway&&p.u.uSway(a.sway||0);if(mat){use(p,a.u);if(p.u.uMud)p.u.uMud([...(a.mudColor?col(a.mudColor):land?land.soil:[.125,.092,.062]),a.mudTo||1.2]);}if(a.twoSided)gl.disable(gl.CULL_FACE);else gl.enable(gl.CULL_FACE);
      gl.bindVertexArray(m.vao);gl.drawElementsInstanced(gl.TRIANGLES,m.count,gl.UNSIGNED_INT,0,m.n);}}
  const full=()=>{gl.disable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);gl.bindVertexArray(G.empty);gl.drawArrays(gl.TRIANGLES,0,3);};
  const prep=m=>{const c=m.color===undefined?'#fff':m.color,k=KIND[m.bump]||0;if(m.mud||k>7)outdoors();m.u={uBase:col(c),uEmis:m.emissive?col(m.emissive,m.power===undefined?1:m.power):[0,0,0],uDir:{x:[1,0,0],y:[0,1,0],z:[0,0,1]}[m.dir||'x'],uKind:k,
    uM0:[m.rough===undefined?.7:m.rough,m.metal||0,m.noise===undefined?.4:m.noise,m.size||[1,.14,.09,.5,1,.05,1,1,.21,1][k]],uM1:[m.bumpStrength===undefined?(k?1:.6):m.bumpStrength,m.wet||0,m.translucent||0,m.mud||0],uRimP:m.rim===undefined?1:m.rim};return m;};

  // public
  kit.mesh=(geo,mat)=>{const m={geo,mat:prep(Object.assign({},mat)),visible:true,n:0,data:new Float32Array(0)};
    m.place=list=>{list=Array.isArray(list)?list:[list];m.n=list.length;if(m.data.length!==m.n*20)m.data=new Float32Array(m.n*20);list.forEach((o,i)=>{m.data.set(o.matrix||matrix(o),i*20);m.data.set(col(o.color||'#fff'),i*20+16);m.data[i*20+19]=o.seed===undefined?(i*.618034)%1:o.seed;});m.dirty=true;return m;};
    m.material=x=>{prep(Object.assign(m.mat,x));return m;};m.remove=()=>{const i=meshes.indexOf(m);if(i>=0)meshes.splice(i,1);[...m.bufs||[],m.ib,m.inst].forEach(b=>gl.deleteBuffer(b));gl.deleteVertexArray(m.vao);};
    meshes.push(m);m.place({});if(!st.lost)upload(m);return m;};
  kit.light=o=>{const l=Object.assign({pos:[0,1,0],color:'#fff',power:1,radius:8,to:null,priority:0},o);l.remove=()=>lights.splice(lights.indexOf(l),1);lights.push(l);return l;}; // to: other end, for a neon tube; priority: who stays when a low quality level allows fewer lamps
  kit.sun=o=>{Object.assign(S.sun,o);if(S.sun.far>0)outdoors(); // range: metres with fine shadows, far: with coarse ones beyond; center:[x,y,z] holds the fine ones there, say at an aeroplane
   S.sun.dir=norm(S.sun.dir);if(o.dir||o.color||o.power!==undefined)S.sun.c=col(S.sun.color,o.power===undefined?1:o.power);return kit;};
  kit.sky=o=>{const k=o.power===undefined?1:o.power;S.sky={zen:col(o.zenith||'#3a6ea8',k),hor:col(o.horizon||'#a8c4d8',k),gnd:col(o.ground||'#4a4438',k),stars:o.stars||0,clouds:o.clouds||0,shade:o.clouds&&o.shade||0};if(o.clouds&&!st.lost)programs();return kit;}; // clouds, and the shade they throw on the land: 0 to 1
  kit.rim=o=>{S.rim=col(o.color||'#fff',o.power===undefined?1:o.power);return kit;};
  kit.fog=o=>{ // sky: metres of fog before the sky; if left out 500, outdoors 120, or a blue day turns grey
    S.fog=o&&Object.assign({color:'#8899aa',power:1,density:.02,height:.15,base:0,halo:.02,glow:.3,shafts:1},o);return kit;};
  kit.water=o=>{S.water=o&&Object.assign({y:0,color:'#0d3b44',clarity:2.5,waves:.035,size:1,speed:1},o);return kit;};
  kit.camera=o=>{Object.assign(S.cam,o);return kit;};
  kit.set=(n,v)=>{if(!(n in st.on))throw new Error('light_kit: no technique "'+n+'", only '+TECH.join(' '));st.on[n]=v===undefined?!st.on[n]:!!v;return kit;};
  kit.get=n=>st.on[n];kit.quality=(n,auto)=>{if(n!==undefined){st.top=st.level=Math.max(0,Math.min(3,n));opt.auto=!!auto;frames.length=span=slow=good=0;rose=failed=false;}return st.level;};kit.fixedSize=(w,h)=>{st.fixed=w?[w,h]:null;return kit;};
  // the options are explained in land.html
  const EARTH=['#4a3828','#735a42'],LAND={size:200,cells:0,height:()=>0,cover:()=>({}),colors:{},grass:null,wet:0,bare:.6,furrow:.3,horizon:0},BLADES={tall:.4,spacing:.28,colors:null},PAINT={ground:['#4f5c28','#8b8c4a'],field:EARTH,road:['#70675a','#96907f'],rock:null,soil:EARTH,snow:'#dde4ec'};
  const over=(a,b,what)=>{for(const k in b)if(!(k in a))throw new Error('light_kit: '+what+' knows no "'+k+'", only '+Object.keys(a).join(' '));return Object.assign({},a,b);},c01=x=>x>0?x<1?x:1:0;
  kit.land=o=>{o=over(LAND,o,'land');const h=o.size/2,N=o.cells||Math.max(2,Math.min(256,Math.round(h))),C=o.size/N,M=N+1,HT=new Float32Array(M*M),SN=Math.min(768,Math.ceil(o.size*2)),SP=new Uint8Array(SN*SN*4),MN=o.size>250?2048:1024,S=MN/o.size;
    const MK=new Uint8Array(MN*MN*2);let tx={},lo=0,hi=MN-1,stale=0;for(let k=0;k<M*M;k++)HT[k]=o.height(k%M*C-h,(k/M|0)*C-h);
    const at=(x,z)=>{let u=(x+h)/C,v=(z+h)/C;if(!(u>=0&&v>=0&&u<=N&&v<=N)){const y=o.horizon?+o.height(x,z):NaN;if(y===y)return y;u=c01(u/N)*N;v=c01(v/N)*N;}
      const i=Math.min(N-1,u|0),j=Math.min(N-1,v|0),f=u-i,g=v-j,k=j*M+i,a=HT[k],b=HT[k+1],c=HT[k+M],d=HT[k+M+1];return f+g<1?a+f*(b-a)+g*(c-a):d+(1-f)*(c-d)+(1-g)*(b-d);}; // the very triangles that are drawn: nothing floats or sinks
    const normal=(x,z,e)=>{e=e||C;return norm([at(x-e,z)-at(x+e,z),2*e,at(x,z-e)-at(x,z+e)]);},pos=[],nor=[],idx=[],add=(x,z,e)=>{pos.push(x,at(x,z),z);nor.push(...normal(x,z,e));};
    for(let k=0;k<M*M;k++)add(k%M*C-h,(k/M|0)*C-h);for(let k=0;k<N*M;k++)if(k%M<N)idx.push(k,k+M,k+1,k+1,k+M,k+M+1);
    // the far country grows out of the edge, point by point, and gets coarser: no gap and no step
    let ring=Array.from({length:4*N},(_,k)=>{const s=k/N|0,i=k%N;return [i,i*M+N,N*M+N-i,(N-i)*M][s];});const edge=ring.map(k=>[pos[k*3],pos[k*3+2]]);
    for(let q=h,d=C;q<o.horizon;d*=1.18){q+=d;const t=c01((q/h-1)/2),b=pos.length/3;for(const [x,z] of edge){const l=q*(1-t)/h+q*t/Math.hypot(x,z);add(x*l,z*l,d);}
      ring=ring.map((a,k)=>{const n=(k+1)%ring.length;idx.push(a,ring[n],b+k,ring[n],b+n,b+k);return b+k;});}
    const raw=new Float32Array(pos.length),lay=(x,z,k,A,m)=>{const c=o.cover(x,z),r=c01(c.road),f=c01(c.field),s=c01(c.snow);A[k]=r*m;A[k+1]=f*m;A[k+2]=s*m;return c.grass===undefined?(1-r)*(1-f)*(1-s):c01(c.grass);};
    for(let k=0;k<SN*SN;k++)SP[k*4+3]=255*lay((k%SN+.5)/SN*o.size-h,((k/SN|0)+.5)/SN*o.size-h,k*4,SP,255);for(let k=0;k<pos.length;k+=3)lay(pos[k],pos[k+2],k,raw,1);
    const put=(t,y,w,H,f,ty,d)=>{gl.activeTexture(gl.TEXTURE15);gl.bindTexture(T2,t);gl.texSubImage2D(T2,0,0,y,w,H,f,ty,d);};
    // f says how deep and how burnt, so many metres from the middle
    const mark=(x,z,r,f)=>{const X=(x+h)*S-.5,Z=(z+h)*S-.5,R=r*S+1,m=v=>Math.max(0,Math.min(MN-1,Math.round(v))),a=m(X-R),b=m(Z-R),c=m(X+R),d=m(Z+R);if(!(c>a&&d>b))return L;
      for(let j=b;j<=d;j++)for(let i=a;i<=c;i++){const v=f((i-X)/S,(j-Z)/S),k=(j*MN+i)*2;MK[k]=Math.max(MK[k],v[0]*255);MK[k+1]=Math.max(MK[k+1],v[1]*255);}
      if(Math.max(hi,d)-Math.min(lo,b)>200)L.flush();lo=Math.min(lo,b);hi=Math.max(hi,d);return L;};
    const L={horizon:o.horizon,at,normal,size:o.size,eye:null,
      track:(x,z,yaw,w,l,depth)=>{const s=Math.sin(yaw),c=Math.cos(yaw),e=Math.max(1/S,.08),D=depth===undefined?.7:c01(depth);return mark(x,z,Math.hypot(w,l)+e,(a,b)=>[D*c01((w-Math.abs(a*c-b*s))/e+.75)*c01((l-Math.abs(a*s+b*c))/e+.5),0]);},
      burn:(x,z,r)=>mark(x,z,r*1.4,(a,b)=>{const t=Math.atan2(a,b),v=c01(1.7-Math.hypot(a,b)/r*(1.5+.2*Math.sin(t*3+x)+.15*Math.sin(t*7+z)+.12*Math.sin(t*13)));return [v*.7,v*.9];}),
      clear:()=>{MK.fill(0);lo=0;hi=MN-1;return L;},focus:(x,z)=>{L.eye=x===undefined?null:[x,at(x,z),z];return L;},
      set:x=>{o=over(o,x,'land');const c=over(PAINT,o.colors,'land.colors'),two=v=>(typeof v==='string'||v[0]>=0?[v,v]:v).map(q=>col(q)),A=[c.ground,c.field,c.road,c.rock||'#777',c.soil].flatMap(two),g=L.grass=o.grass&&over(BLADES,o.grass,'grass'),b=g&&g.colors?two(g.colors):[A[0],A[1],A[1].map(v=>v*1.7)];
        L.soil=A[8].map((v,i)=>(v+A[9][i])/2);L.u={uCol:new Float32Array([...A,col(c.snow)].flat()),uLand:[h,o.wet,c.rock?1:0,o.bare],uFur:[Math.cos(o.furrow)*5.2,Math.sin(o.furrow)*5.2],uBl:new Float32Array([b[0],b[1],b[2]||b[1]].flat())};
        if(!st.lost)programs();return L;},
      boot:()=>{tx={height:tex(M,M,gl.R32F,gl.NEAREST),splat:tex(SN,SN,gl.RGBA8,0,true),marks:tex(MN,MN,gl.RG8,0,true)};put(tx.height,0,M,M,gl.RED,gl.FLOAT,HT);put(tx.splat,0,SN,SN,gl.RGBA,gl.UNSIGNED_BYTE,SP);gl.generateMipmap(T2);lo=0;hi=MN-1;},
      flush:()=>{if(hi<lo)return;stale=stale||last;put(tx.marks,lo,MN,hi-lo+1,gl.RG,gl.UNSIGNED_BYTE,MK.subarray(lo*MN*2,(hi+1)*MN*2));lo=1e9;hi=-1;},
      bind:()=>{L.flush();bind(14,tx.marks);if(stale&&last-stale>150){stale=0;gl.generateMipmap(T2);}bind(16,tx.height);bind(17,tx.splat);},
      remove:()=>{if(land!==L)return;land=null;L.mesh.remove();for(const k in tx)gl.deleteTexture(tx[k]);}};
    L.set({});if(land)land.remove();L.mesh=kit.mesh(finish({pos,nor,idx,raw}),{rough:.93,rim:0,isLand:true});land=L;if(!st.lost)L.boot();outdoors();return L;};
  kit.sun({dir:[.4,.8,.3],color:'#fff4e0',power:2.5});kit.sky({});kit.rim({color:'#bcd4ff',power:.4});

  let seg=null;function mark(name){if(!kit.profile||!G.timer)return;if(seg)gl.endQuery(G.timer.TIME_ELAPSED_EXT);seg=null;if(name){const q=gl.createQuery();gl.beginQuery(G.timer.TIME_ELAPSED_EXT,q);G.q.push([name,q]);seg=q;}else collect();}
  function collect(){while(G.q.length&&gl.getQueryParameter(G.q[0][1],gl.QUERY_RESULT_AVAILABLE)){const [n,q]=G.q.shift(),v=gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6;gl.deleteQuery(q);if(!gl.getParameter(G.timer.GPU_DISJOINT_EXT))(kit.passes[n]=kit.passes[n]||[]).push(v);}}
  kit.collect=()=>{if(G.timer)collect();return G.q.length;};

  // slow for 3 s on end: a level down; good for 40 s: a try upwards; slow after such a try: down for good
  function adapt(){const now=performance.now(),d=now-last;last=now;if(!opt.auto||d>1500||d<=0){frames.length=span=slow=0;return;}frames.push(d);span+=d;if(span<1000||frames.length<5)return;
    const bad=frames.sort((a,b)=>a-b)[frames.length*2/3|0]>1000/opt.targetFps*1.12;frames.length=span=0;if(cool>0){cool--;return;}if(bad){slow++;good=0;}else{good++;slow=0;}
    const to=slow>2?st.level-1:good>39&&!failed?st.level+1:st.level;if(to<0||to>st.top||to===st.level)return;if(to>st.level)rose=true;else if(rose)failed=true;
    st.level=to;cool=1;slow=good=0;opt.onQuality&&opt.onQuality(to);}

  kit.render=function(t){st.time=t||0;if(st.lost||gl.isContextLost())return false;adapt();sizes();
    const L=LEVEL[st.level],P=Object.assign({},G.p,programs()),c=S.cam,O=st.on,w=S.water,fog=S.fog,sun=S.sun;const lit=lights.filter(l=>l.power>0).sort((a,b)=>b.priority-a.priority).slice(0,Math.min(L.lights,MAXL));
    const [r,u,f]=basis(sub(c.target,c.eye)),ty=Math.tan(c.fov*Math.PI/360),tx=ty*W/HH,n=c.near,q=land&&land.horizon?Math.max(c.far,land.horizon+land.size):c.far;
    const proj=new Float32Array([1/tx,0,0,0, 0,1/ty,0,0, 0,0,-(q+n)/(q-n),-1, 0,0,-2*q*n/(q-n),0]),V=view(c.eye,r,u,f),VP=mul(proj,V),wy=w?w.y:-1e6;
    const near=R=>{const t=land?Math.max(R*.75,-f[1]*(c.eye[1]-land.at(c.eye[0],c.eye[2]))):R*.75,p=c.eye.map((x,i)=>x+f[i]*t);if(land)p[1]=land.at(p[0],p[2]);return p;}; // over land it lies on the ground, also for a camera high up
    // sun box: moves in whole shadow texels, so edges do not crawl when the camera moves
    const [sr,su,sf]=basis(sun.dir.map(x=>-x)),sunBox=(R,size,ce)=>{const tl=2*R/size,D=R*4,sx=Math.round(dot(sr,ce)/tl)*tl,sy=Math.round(dot(su,ce)/tl)*tl,sz=dot(sf,ce)-D/2;
      return [new Float32Array([sr[0]/R,su[0]/R,2*sf[0]/D,0, sr[1]/R,su[1]/R,2*sf[1]/D,0, sr[2]/R,su[2]/R,2*sf[2]/D,0, -sx/R,-sy/R,-2*sz/D-1,1]),[tl,2*R,D]];};
    const [SM,Z]=sunBox(sun.range,L.shadow,sun.center||near(sun.range)),fx=c.eye[0]+f[0]*sun.far*.55,fz=c.eye[2]+f[2]*sun.far*.55,F=G.sm2&&sunBox(sun.far,L.far,[fx,land?land.at(fx,fz):Math.min(c.eye[1],c.target[1]),fz]);
    let mask=0;TECH.forEach((k,i)=>{if(O[k])mask|=1<<i;});if(!fog)mask&=~(1<<9);const useAO=O.ao&&L.ao>0,sunOn=dot(sun.c,[1,1,1])>0,shadows=O.shadows&&sunOn,mirror=O.reflection&&w&&c.eye[1]>wy;
    const lp=new Float32Array(MAXL*4),lc=new Float32Array(MAXL*3),lt=new Float32Array(MAXL*3);lit.forEach((l,i)=>{const b=l.to||l.pos;lp.set([(l.pos[0]+b[0])/2,(l.pos[1]+b[1])/2,(l.pos[2]+b[2])/2,l.radius],i*4);lc.set(col(l.color,l.power),i*3);if(l.to)lt.set([(b[0]-l.pos[0])/2,(b[1]-l.pos[1])/2,(b[2]-l.pos[2])/2],i*3);});
    const all={uOn:mask,uNL:lit.length,uLP:lp,uLC:lc,uLT:lt,uEye:c.eye,uSun:sun.dir,uSunC:sun.c,uDisc:norm(sun.disc||sun.dir),uZen:S.sky.zen,uHor:S.sky.hor,uGnd:S.sky.gnd,uTime:st.time,uWaterY:wy,uRimC:S.rim,
      uFogC:fog?col(fog.color,fog.power):[0,0,0],uFogP:fog?[fog.density,fog.height,fog.base]:[0,1,0],uHalo:fog?fog.halo:0,uGlow:fog?fog.glow:0,uSM:SM,uSP:[...Z,sun.size],uSQ:[L.taps,L.pcss],uSM2:F?F[0]:SM,uSP2:F?F[1]:[0,1,1],uCl:[S.sky.clouds,S.sky.shade],uSkyD:fog&&fog.sky||(st.out?120:500),uFar:land&&land.horizon?land.horizon-land.size*.7:0,uAoDirect:S.look.aoOnLamps,uDetail:1,uClipY:-1e9,uNF:[n,q]};
    const rays={uR:r.map(x=>x*tx),uU:u.map(x=>x*ty),uF:f};
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_3D,G.noise);gl.bindSampler(0,null);gl.disable(gl.BLEND);gl.cullFace(gl.BACK);gl.frontFace(gl.CCW);gl.depthFunc(gl.LEQUAL);gl.depthMask(true);gl.clearColor(0,0,0,1);
    for(const k of [1,2,3,4,5,6,7,8,9,10,11,13])bind(k,null);if(land){land.bind();Object.assign(all,land.u);}

    if(shadows){mark('shadow');to(G.sm);gl.enable(gl.DEPTH_TEST);gl.clear(gl.DEPTH_BUFFER_BIT);use(P.depth,{uVP:SM,uTime:st.time,uV3:[1,0,0,0,1,0,0,0,1]});gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(1.5,2);draw(P.depth,m=>m.castShadow!==false);
      if(F){mark('far shadow');to(G.sm2);gl.clear(gl.DEPTH_BUFFER_BIT);use(P.depth,{uVP:F[0]});draw(P.depth,m=>m.castShadow!==false&&m.castShadow!=='near');}gl.disable(gl.POLYGON_OFFSET_FILL);}
    bind(1,G.sm.d,G.cmp);bind(2,G.sm.d);if(st.out)bind(13,(F?G.sm2:G.sm).d,G.cmp);
    if(useAO){mark('ao');to(G.pre);gl.enable(gl.DEPTH_TEST);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);use(P.depth,{uVP:VP,uTime:st.time,uV3:[V[0],V[1],V[2],V[4],V[5],V[6],V[8],V[9],V[10]]});draw(P.depth,m=>m.ao!==false);
      bind(5,G.pre.d);bind(9,G.pre.t);to(G.ao1);use(P.ao,{uNF:[n,q],uTan:[tx,ty],uRes:[G.ao1.w,G.ao1.h],uA:[S.look.aoRadius,S.look.ao,L.ao,60]});full();
      bind(7,G.ao1.t);to(G.ao2);use(P.blur,{uStep:[1/G.ao1.w,0]});full();bind(7,G.ao2.t);to(G.ao1);use(P.blur,{uStep:[0,1/G.ao1.h]});full();bind(3,G.ao1.t);}
    all.uAOs=[G.ao1.w/G.main.w,G.ao1.h/G.main.h,0,60];

    if(mirror){mark('reflection');const m=new Float32Array([1,0,0,0, 0,-1,0,0, 0,0,1,0, 0,2*wy,0,1]),fl=v=>[v[0],-v[1],v[2]],eye=[c.eye[0],2*wy-c.eye[1],c.eye[2]];to(G.refl);gl.enable(gl.DEPTH_TEST);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.frontFace(gl.CW);
      use(P.scene,Object.assign({},all,{uVP:mul(proj,mul(V,m)),uEye:eye,uClipY:wy-.015,uSQ:[4,0],uDetail:L.refl>.45?1:0}));draw(P.scene,m=>m.reflect!==false&&!m.isLand,true);if(land){use(P.land,Object.assign({},all,{uVP:mul(proj,mul(V,m)),uEye:eye,uClipY:wy-.015,uSQ:[4,0],uDetail:0}));draw(P.land,m=>m.isLand,true);}gl.frontFace(gl.CCW);
      use(P.sky,Object.assign({},all,{uEye:eye,uR:fl(rays.uR),uU:fl(rays.uU),uF:fl(rays.uF),uStars:0,uDiscS:sun.discSize}));gl.enable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);gl.bindVertexArray(G.empty);gl.drawArrays(gl.TRIANGLES,0,3);}

    mark('surfaces');to(G.main);gl.enable(gl.DEPTH_TEST);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);all.uAOs[2]=useAO?1:0;use(P.scene,Object.assign({uVP:VP},all));draw(P.scene,m=>!m.isLand,true);
    if(land){const g=land.grass,k=L.grass,R=g?k*g.spacing/2:0,a=land.eye,fl=Math.hypot(f[0],f[2]);if(g&&(a||c.eye[1]-land.at(c.eye[0],c.eye[2])<R*1.3)){mark('grass');use(P.grass,Object.assign({uVP:VP,uGr:[k,g.spacing,g.tall,a?R:R*1.3],uGe:a||c.eye,uFoc:a?[a[0],a[2]]:[c.eye[0]+f[0]/(fl||1)*R*.5,c.eye[2]+f[2]/(fl||1)*R*.5]},all,{uSQ:[Math.min(5,L.taps),0]}));gl.disable(gl.CULL_FACE);gl.bindVertexArray(G.empty);gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,28,k*k);}
      mark('land');use(P.land,Object.assign({uVP:VP},all));draw(P.land,m=>m.isLand,true);mark('sky');}
    use(P.sky,Object.assign({uStars:S.sky.stars,uDiscS:sun.discSize},all,rays));gl.disable(gl.CULL_FACE);gl.bindVertexArray(G.empty);gl.drawArrays(gl.TRIANGLES,0,3);
    const resolve=b=>{gl.bindFramebuffer(gl.READ_FRAMEBUFFER,G.main.fb);gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,G.res.fb);gl.blitFramebuffer(0,0,G.main.w,G.main.h,0,0,G.main.w,G.main.h,b,gl.NEAREST);};
    bind(4,null);bind(5,null);resolve(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    if(w&&c.eye[1]>wy){mark('water');to(G.main);bind(4,G.res.t);bind(5,G.res.d);bind(6,G.refl.t);gl.enable(gl.DEPTH_TEST);const cl=w.clarity;use(P.water,Object.assign({uVP:VP,uRes:[G.main.w,G.main.h],uWC:col(w.color),uAbs:[1.9/cl,.75/cl,.6/cl],uWv:[w.waves*10,w.size,w.speed]},all));gl.bindVertexArray(G.empty);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);bind(4,null);resolve(gl.COLOR_BUFFER_BIT);}
    // see-through things (smoke, fire, rain) come here: after water, before shafts, bloom and tone mapping. The function gets the picture so far and its depth, and returns the texture to go on with
    let seen=G.res;if(kit.overlay){mark('overlay');bind(4,G.res.t);bind(5,G.res.d);seen=kit.overlay({scene:G.res,uniforms:all,rays,VP,right:r,up:u,forward:f,eye:c.eye,near:n,far:q,ldr:G.ldr,format:G.fmt,level:st.level,time:st.time})||G.res;gl.disable(gl.BLEND);gl.depthMask(true);}
    bind(4,seen.t);bind(5,G.res.d);const shafts=O.fog&&fog&&fog.shafts>0&&shadows&&L.shaft>0;
    if(shafts){mark('shafts');to(G.shaft);use(P.shaft,Object.assign({uN:L.shaft,uPow:fog.shafts},all,rays));full();bind(11,G.shaft.t);}
    if(O.bloom&&S.look.bloom>0){mark('bloom');let src=seen,B=G.bloom;B.forEach((b,i)=>{bind(7,src.t);to(b);use(P.down,{uPx:[1/src.w,1/src.h],uTh:[S.look.threshold,i?0:1,S.look.exposure]});full();src=b;});
      let up=B[B.length-1];for(let i=B.length-2;i>=0;i--){bind(7,up.t);bind(8,B[i].t);to(G.up[i]);use(P.up,{uPx:[1/up.w,1/up.h],uK:.85});full();up=G.up[i];}bind(10,up.t);}
    mark('final');to(null);use(P.final,{uG:[S.look.exposure,O.bloom?S.look.bloom:0,O.aces?1:0,S.look.vignette],uSpx:shafts?[.5/G.shaft.w,.5/G.shaft.h]:[0,0]});full();mark(null);return true;};

  Object.assign(kit,{tools:{program,use,target,drop,bind,to,full,mark:n=>mark(n)},glsl:{HEAD,TRI,ENC,COMMON,SURFACE}}); // for add-ons; kit.epoch counts up when everything on the card must be made again
  canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();st.lost=true;opt.onLost&&opt.onLost(true);});
  canvas.addEventListener('webglcontextrestored',()=>{st.lost=false;[ 'main','res','pre','ao1','ao2','refl','shaft','sm','sm2','bloom','up'].forEach(k=>G[k]=null);boot();opt.onLost&&opt.onLost(false);});
  boot();Object.values(G.p).forEach(ready);return kit;}
Object.assign(LightKit,{box,cylinder,sphere,plane,lathe,tube,merge,normals,matrix,mul,names:TECH});
if(typeof module!=='undefined'&&module.exports)module.exports=LightKit;root.LightKit=LightKit;
})(typeof window!=='undefined'?window:globalThis);
