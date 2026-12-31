// Leonida vue de la soucoupe : ile en relief (carte d'origine), soucoupe de Vico, coffre qui monte dans le faisceau.
import * as T from './lib/three.module.min.js';
import {RoundedBoxGeometry} from './lib/RoundedBoxGeometry.js';
import ILE from './ile.js';
const X=x=>(x-677)/100,Z=y=>(y-945)/100,cl=(v,a,b)=>Math.min(1,Math.max(0,(v-a)/(b-a))),ez=t=>t*t*(3-2*t),mix=(a,b,t)=>a+(b-a)*t;
const ADD={blending:T.CustomBlending,blendSrc:T.OneFactor,blendDst:T.OneFactor,blendSrcAlpha:T.ZeroFactor,blendDstAlpha:T.OneFactor,premultipliedAlpha:true};
const V3=(...a)=>new T.Vector3(...a);
export async function creer(canvas,lieux,onScan){
 const R=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'high-performance'});
 R.toneMapping=T.ACESFilmicToneMapping;R.toneMappingExposure=1.12;
 const sc=new T.Scene,cam=new T.PerspectiveCamera(32,1,.05,200);
 // reflets : bandes de lumiere rose, jaune et menthe
 {const e=new T.Scene,b=(c,i,p,s)=>{const m=new T.Mesh(new T.BoxGeometry(...s),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(i)}));m.position.set(...p);e.add(m)};
  e.background=new T.Color('#2b1d4d');b('#FF3D7F',9,[-7,1,-3],[.3,3,7]);b('#ffd27a',12,[7,3,2],[.3,2.4,6]);b('#dffcf5',7,[0,8,0],[9,.2,5]);b('#7CF5DC',5,[0,-6,2],[7,.2,2]);b('#fff',7,[3,2,8],[1.2,4,.2]);
  const P=new T.PMREMGenerator(R);sc.environment=P.fromScene(e,.03).texture;sc.environmentIntensity=.75}
 const L=new T.TextureLoader,ld=(u,srgb)=>L.loadAsync(u).then(t=>{if(srgb)t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t});
 const [carte,relief,vico]=await Promise.all([ld('/assets/accueil/img/carte.webp',1),ld('/assets/accueil/img/relief.png'),ld('/assets/vico/tete.svg',1)]);
 const sun=new T.DirectionalLight('#fff0da',2);sun.position.set(9,8,5);sc.add(sun);const cle=new T.PointLight('#ffd9b0',9,9,1.6);cle.position.set(1.2,4.6,0);sc.add(cle);
 const rim=new T.DirectionalLight('#FF3D7F',2.6);rim.position.set(-10,-1.5,-6);sc.add(rim,new T.HemisphereLight('#cfe9ff','#4a2a80',.55));

 /* --- ile --- */
 const ile=new T.Group;sc.add(ile);
 const HM=1.15,cv=document.createElement('canvas');cv.width=512;cv.height=715;const cx=cv.getContext('2d',{willReadFrequently:true});cx.drawImage(relief.image,0,0);const px=cx.getImageData(0,0,512,715).data;
 const haut=(x,y)=>{const i=(Math.min(714,Math.max(0,y/1891*715|0))*512+Math.min(511,Math.max(0,x/1354*512|0)))*4;return px[i]/255*HM};
 const small=innerWidth<800,g=new T.PlaneGeometry(13.54,18.91,small?150:230,small?210:320);g.rotateX(-Math.PI/2);
 {const p=g.attributes.position;for(let i=0;i<p.count;i++)p.setY(i,haut(p.getX(i)*100+677,p.getZ(i)*100+945));g.computeVertexNormals()}
 const api0={};const u={det:{value:null},dOn:{value:0}};
 const mat=new T.MeshStandardMaterial({map:carte,color:'#8a8a8a',roughness:.9,metalness:0,emissiveMap:carte,emissive:'#fff',emissiveIntensity:.42,envMapIntensity:.12,toneMapped:false});
 mat.onBeforeCompile=s=>{Object.assign(s.uniforms,{ile:{value:relief},...u});
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform sampler2D ile,det;uniform float dOn;')
  .replace('#include <map_fragment>',`if(texture2D(ile,vMapUv).g<.5)discard;
   vec4 mc=texture2D(map,vMapUv);vec2 q=(vMapUv*vec2(1354.,1891.)-vec2(256.,1891.-704.))/vec2(320.,192.);
   if(dOn>0.&&q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.){vec2 b=smoothstep(vec2(0.),vec2(.06),q)*smoothstep(vec2(0.),vec2(.06),1.-q);mc=mix(mc,texture2D(det,q),b.x*b.y*dOn);}
   diffuseColor*=mc;`)
  .replace('#include <emissivemap_fragment>','totalEmissiveRadiance*=mc.rgb;')};
 ile.add(new T.Mesh(g,mat));
 // dessous : roche arrachee
 {const C=ILE.c.map(([x,y])=>[X(x),Z(y)]),n=C.length,LV=16,pos=[],col=[],id=[],mx=C.reduce((a,c)=>a+c[0],0)/n,mz=C.reduce((a,c)=>a+c[1],0)/n;
  const h=(a,b)=>{const s=Math.sin(a*127.1+b*311.7)*43758.5;return s-Math.floor(s)},c1=new T.Color('#0f93b0'),c2=new T.Color('#6a4a5e'),c3=new T.Color('#241634');
  for(let l=0;l<=LV;l++){const t=l/LV,k=l<2?1-l*.012:Math.pow(1-t,.62)*.98,dy=l<2?-.28*l:-.28-Math.pow(t,1.25)*7.2;
   for(let i=0;i<n;i++){const a=i/n*6.283,r=l<2?0:(h(Math.floor(i/3),l)-.5)*.26+Math.sin(a*7+l)*.05+Math.sin(a*17+l*2.1)*.04;const s=Math.max(.02,k*(1+r*(.4+t)));
    pos.push(mx*(1-t*.4)+(C[i][0]-mx)*s,dy+(l>1?(h(i>>2,l+9)-.5)*.75*t+Math.sin(a*5+1)*.6*t:0),mz+(C[i][1]-mz)*s);
    const c=l<2?c1:c2.clone().lerp(c3,Math.min(1,t*1.5+h(i>>2,l)*.25));col.push(c.r,c.g,c.b)}}
  for(let l=0;l<LV;l++)for(let i=0;i<n;i++){const j=(i+1)%n,a=l*n+i,b=l*n+j;id.push(a,b,a+n,b,b+n,a+n)}
  let G=new T.BufferGeometry;G.setAttribute('position',new T.Float32BufferAttribute(pos,3));G.setAttribute('color',new T.Float32BufferAttribute(col,3));G.setIndex(id);G=G.toNonIndexed();G.computeVertexNormals();
  ile.add(new T.Mesh(G,new T.MeshStandardMaterial({vertexColors:true,roughness:.9,flatShading:true,side:T.DoubleSide,envMapIntensity:.6})))}
 // villes
 {const N=ILE.v.length,I=new T.InstancedMesh(new T.BoxGeometry(1,1,1).translate(0,.5,0),new T.MeshStandardMaterial({roughness:.5,metalness:.1}),N),m=new T.Matrix4,q=new T.Quaternion,c=new T.Color;let n=0;
  const tours=[[951,1010,95,1.1],[1190,985,70,.45],[905,900,70,.35],[405,660,60,.12],[735,680,60,.15]];
  ILE.v.forEach(([x,y],i)=>{if(x>660&&x<860&&y>1000&&y<1170)return;const r=Math.abs(Math.sin(i*91.7)*999)%1;let h=.03+r*.06;for(const[a,b,s,k]of tours)h+=k*Math.exp(-((x-a)**2+(y-b)**2)/(2*s*s))*(.15+r*r);
   m.compose(V3(X(x),haut(x,y)-.02,Z(y)),q.setFromAxisAngle(V3(0,1,0),(i%5)*.03),V3(.045+r*.03,h,.045+((i*7)%10)*.004));I.setMatrixAt(n,m);I.setColorAt(n++,c.set(['#fff3dc','#ffd9c2','#e9e2f5','#ffc9d9','#d9f2ec'][i%5]).multiplyScalar(.75+r*.4))});I.count=n;ile.add(I)}
 // reperes des codes
 const pinM=new T.MeshBasicMaterial({color:'#FF3D7F'}),pins=new T.InstancedMesh(new T.OctahedronGeometry(.075),pinM,lieux.length);{const m=new T.Matrix4;lieux.forEach((l,i)=>{m.makeTranslation(X(l.x),haut(l.x,l.y)+.3,Z(l.y));pins.setMatrixAt(i,m)})}ile.add(pins);

 /* --- etoiles --- */
 {const p=[],c=[];for(let i=0;i<5200;i++){const v=V3(Math.sin(i*12.9)*1,Math.sin(i*78.2),Math.sin(i*37.7)).normalize().multiplyScalar(60+i%30);p.push(v.x,v.y,v.z);const k=.25+((i*17)%10)/12;c.push(k,k*(.9+(i%3)*.05),k)}
  const G=new T.BufferGeometry;G.setAttribute('position',new T.Float32BufferAttribute(p,3));G.setAttribute('color',new T.Float32BufferAttribute(c,3));sc.add(new T.Points(G,new T.PointsMaterial({size:2.1,sizeAttenuation:false,vertexColors:true})))}
 const halo=(c,s,o)=>{const k=document.createElement('canvas');k.width=k.height=128;const x=k.getContext('2d'),gr=x.createRadialGradient(64,64,0,64,64,64);gr.addColorStop(0,'#fff');gr.addColorStop(.25,'rgba(255,255,255,.35)');gr.addColorStop(1,'rgba(255,255,255,0)');x.fillStyle=gr;x.fillRect(0,0,128,128);const p=new T.Sprite(new T.SpriteMaterial({map:new T.CanvasTexture(k),color:c,transparent:true,opacity:o,...ADD,depthWrite:false}));p.scale.setScalar(s);return p};

 // planete lointaine, eclairee par la tranche
 {const k=document.createElement('canvas');k.width=512;k.height=256;const x=k.getContext('2d');for(let y=0;y<256;y++){const v=Math.sin(y*.09)+Math.sin(y*.23+1)*.6+Math.sin(y*.61)*.25;x.fillStyle=`hsl(${336+v*9} ${62+v*8}% ${46+v*9}%)`;x.fillRect(0,y,512,1)}const t=new T.CanvasTexture(k);t.colorSpace=T.SRGBColorSpace;
  const p=new T.Mesh(new T.SphereGeometry(9,72,48),new T.MeshStandardMaterial({map:t,color:'#8c7f96',roughness:1,envMapIntensity:0}));p.rotation.z=.4;sc.add(p);api0.pl=p}
 /* --- soucoupe --- */
 const sou=new T.Group;sc.add(sou);
 const metal=new T.MeshStandardMaterial({color:'#cfc8dc',metalness:1,roughness:.24,envMapIntensity:1.5}),noir=new T.MeshStandardMaterial({color:'#1b1326',metalness:.8,roughness:.4});
 const pr=[[0,-.2],[.34,-.2],[.4,-.16],[.62,-.13],[1.02,-.035],[1.08,0],[1.02,.03],[.72,.1],[.5,.17],[.42,.18]].map(a=>new T.Vector2(...a));
 sou.add(new T.Mesh(new T.LatheGeometry(pr,96),metal));
 const jo=new T.Mesh(new T.TorusGeometry(.44,.028,12,64).rotateX(Math.PI/2),noir);jo.position.y=.18;sou.add(jo);
 const lampes=[];for(let i=0;i<18;i++){const a=i/18*6.283,m=new T.Mesh(new T.SphereGeometry(.028,12,8),new T.MeshBasicMaterial({color:'#fff'}));m.position.set(Math.cos(a)*.86,-.095,Math.sin(a)*.86);sou.add(m);lampes.push(m)}
 const dome=new T.Mesh(new T.SphereGeometry(.42,40,20,0,6.283,0,1.57),new T.MeshPhysicalMaterial({color:'#bff5ea',roughness:.04,metalness:0,transparent:true,opacity:.2,envMapIntensity:3,clearcoat:1,side:T.DoubleSide,depthWrite:false}));dome.position.y=.18;dome.scale.y=1.05;sou.add(dome);
 const pil=new T.Sprite(new T.SpriteMaterial({map:vico,toneMapped:false}));pil.scale.set(.5,.44,1);pil.position.y=.36;sou.add(pil);
 const oeil=new T.Mesh(new T.CircleGeometry(.33,48).rotateX(Math.PI/2),new T.MeshBasicMaterial({color:new T.Color('#c9fff2')}));oeil.position.y=-.205;sou.add(oeil);
 // faisceau
 const fm=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,...ADD,uniforms:{t:{value:0},a:{value:1}},
  vertexShader:'varying vec2 v;varying vec3 n,w;void main(){v=uv;n=normalize(normalMatrix*normal);vec4 p=modelViewMatrix*vec4(position,1.);w=normalize(-p.xyz);gl_Position=projectionMatrix*p;}',
  fragmentShader:'varying vec2 v;varying vec3 n,w;uniform float t,a;void main(){float e=pow(abs(dot(normalize(n),w)),1.6);float r=.75+.25*sin(v.y*46.+t*5.);float f=mix(.28,.95,v.y);gl_FragColor=vec4(vec3(.42,.96,.84)*e*r*f*a,1.);}'});
 const fais=new T.Mesh(new T.CylinderGeometry(.3,.5,1,64,1,true).translate(0,-.5,0),fm);sou.add(fais);
 const tache=new T.Mesh(new T.RingGeometry(.4,.5,64).rotateX(-Math.PI/2),new T.MeshBasicMaterial({color:'#7CF5DC',transparent:true,opacity:.9,...ADD,depthTest:false}));sc.add(tache);
 const lum=new T.PointLight('#7CF5DC',1.6,2.6,1.4);sc.add(lum);

 /* --- coffre --- */
 const cof=new T.Group;sc.add(cof);
 const nc=document.createElement('canvas');nc.width=nc.height=256;{const x=nc.getContext('2d'),d=x.createImageData(256,256);for(let i=0;i<65536;i++){const r=150+Math.random()*60+(Math.sin(i/256*1.7)*14);d.data.set([r,r,r,255],i*4)}x.putImageData(d,0,0);x.globalAlpha=.5;x.strokeStyle='#444';for(let i=0;i<40;i++){x.lineWidth=Math.random()*1.4;x.beginPath();const a=Math.random()*256,b=Math.random()*256;x.moveTo(a,b);x.lineTo(a+Math.random()*50-25,b+Math.random()*16-8);x.stroke()}}
 const rug=new T.CanvasTexture(nc);rug.wrapS=rug.wrapT=T.RepeatWrapping;
 const acier=new T.MeshStandardMaterial({color:'#4b435a',metalness:.75,roughness:.75,roughnessMap:rug,bumpMap:rug,bumpScale:.35,envMapIntensity:1.5}),chrome=new T.MeshStandardMaterial({color:'#e8e2ee',metalness:1,roughness:.16,envMapIntensity:1.6}),ded=new T.MeshStandardMaterial({color:'#2a2036',metalness:.4,roughness:.7});
 const bx=(w,h,d,x,y,z,m,r=.03,p=cof)=>{const o=new T.Mesh(new RoundedBoxGeometry(w,h,d,4,r),m);o.position.set(x,y,z);p.add(o);return o};
 bx(1.6,.1,1.3,0,.95,0,acier);bx(1.6,.1,1.3,0,-.95,0,acier);bx(.1,1.9,1.3,-.75,0,0,acier);bx(.1,1.9,1.3,.75,0,0,acier);bx(1.5,1.9,.08,0,0,-.6,ded);
 [-.28,.32].forEach(y=>bx(1.42,.035,1.05,0,y,-.05,ded,.01));[[-.6,-1.06],[.6,-1.06]].forEach(([x,y])=>bx(.22,.16,1,x,y,0,noir,.04));
 const intL=new T.PointLight('#ffd27a',0,4,1.2);intL.position.set(0,.2,.35);cof.add(intL);
 const por=new T.Group;por.position.set(-.72,0,.66);cof.add(por);
 bx(1.46,1.82,.16,.73,0,.04,acier,.04,por);bx(1.26,1.62,.04,.73,0,.135,acier,.02,por);bx(1.3,1.66,.1,.73,0,-.07,ded,.02,por);
 [-.6,0,.6].forEach(y=>{const c=new T.Mesh(new T.CylinderGeometry(.045,.045,.2,24).rotateZ(1.5708),chrome);c.position.set(1.42,y,-.06);por.add(c)});
 [-.62,.62].forEach(y=>{const c=new T.Mesh(new T.CylinderGeometry(.05,.05,.3,24),chrome);c.position.set(-.02,y,.07);por.add(c)});
 const vol=new T.Group;vol.position.set(.5,-.18,.2);por.add(vol);
 {const h=new T.Mesh(new T.CylinderGeometry(.1,.12,.14,40).rotateX(1.5708),chrome);vol.add(h);for(let i=0;i<3;i++){const s=new T.Group;s.rotation.z=i*2.094+.5;const a=new T.Mesh(new T.CylinderGeometry(.026,.034,.34,20),chrome);a.position.set(0,.2,.05);const b=new T.Mesh(new T.SphereGeometry(.052,24,16),chrome);b.position.set(0,.38,.05);s.add(a,b);vol.add(s)}}
 const clav=new T.Group;clav.position.set(1.02,.3,.17);por.add(clav);bx(.44,.66,.07,0,0,0,noir,.03,clav);
 const lc=document.createElement('canvas');lc.width=256;lc.height=96;const lx=lc.getContext('2d'),lt=new T.CanvasTexture(lc);lt.colorSpace=T.SRGBColorSpace;let lcd=null;
 const ecr=t=>{if(t===lcd)return;lcd=t;lx.fillStyle='#d9f7a8';lx.fillRect(0,0,256,96);lx.fillStyle='#1a2410';lx.font='700 74px Archivo,Arial';lx.textAlign='center';lx.fillText(t.padEnd(4,'·'),128,74);lt.needsUpdate=true};
 const es=new T.Mesh(new T.PlaneGeometry(.35,.13),new T.MeshBasicMaterial({map:lt,toneMapped:false}));es.position.set(0,.22,.037);clav.add(es);
 const tch={};'123456789*0#'.split('').forEach((c,i)=>{const k=document.createElement('canvas');k.width=k.height=64;const x=k.getContext('2d');x.fillStyle='#d8d0e0';x.fillRect(0,0,64,64);x.fillStyle='#170A33';x.font='800 42px Archivo,Arial';x.textAlign='center';x.fillText(c,32,47);const t=new T.CanvasTexture(k);t.colorSpace=T.SRGBColorSpace;
  const b=new T.Mesh(new RoundedBoxGeometry(.095,.085,.04,3,.01),new T.MeshStandardMaterial({color:'#cfc6d8',roughness:.5}));b.position.set((i%3-1)*.118,.085-(i/3|0)*.104,.045);const f=new T.Mesh(new T.PlaneGeometry(.082,.074),new T.MeshStandardMaterial({map:t,emissiveMap:t,emissive:'#fff',emissiveIntensity:.25,roughness:.6}));f.position.z=.0205;b.add(f);clav.add(b);tch[c]=b});
 // billets en apesanteur
 const bc=document.createElement('canvas');bc.width=256;bc.height=112;{const x=bc.getContext('2d');x.fillStyle='#9fd8b4';x.fillRect(0,0,256,112);x.strokeStyle='#1f5c43';x.lineWidth=6;x.strokeRect(10,10,236,92);x.fillStyle='#1f5c43';x.beginPath();x.ellipse(128,56,34,38,0,0,7);x.fill();x.font='800 30px Archivo,Arial';x.fillText('100',18,44);x.fillText('100',180,96)}
 const bt=new T.CanvasTexture(bc);bt.colorSpace=T.SRGBColorSpace;const NB=90,bg=new T.PlaneGeometry(.3,.13,6,1);{const p=bg.attributes.position;for(let i=0;i<p.count;i++)p.setZ(i,Math.sin((p.getX(i)+.15)/.3*3.14)*.03);bg.computeVertexNormals()}
 const bil=new T.InstancedMesh(bg,new T.MeshStandardMaterial({map:bt,side:T.DoubleSide,roughness:.7}),NB);bil.frustumCulled=false;cof.add(bil);
 // liasses rangees
 const li=new T.MeshStandardMaterial({map:bt,roughness:.8});for(let i=0;i<14;i++)bx(.3,.075,.14,-.5+(i%4)*.33,(i<8?-.84:-.225)+(i>>2&1)*.08,.18-(i%3)*.05,li,.008);

 let W=0,H=0,land=true;const taille=()=>{const r=canvas.parentElement.getBoundingClientRect();W=r.width;H=r.height;land=W>H*.95;R.setPixelRatio(Math.min(devicePixelRatio,small?1.6:1.75));R.setSize(W,H,false);cam.aspect=W/H;cam.updateProjectionMatrix()};taille();
 const B=[397.7,612.1],bw=V3(X(B[0]),haut(...B),Z(B[1])),haut0=V3();
 let sx=0,sy=0,scan=0,tScan=0,cible=lieux[0],de=V3(X(lieux[0].x),0,Z(lieux[0].y)),posF=de.clone(),mxS=0,myS=0;
 const m4=new T.Matrix4,qq=new T.Quaternion,eu=new T.Euler,pA=V3(),pB=V3(),q1=V3(),tmp=V3();
 const api={taille,souris(x,y){mxS=x;myS=y},
 dessin(p,t,calme){
  const T0=calme?0:t,k=cl(p,.05,.27),a=ez(k),c=ez(cl(p,.3,.46)),o=ez(cl(p,.64,.76)),fin=ez(cl(p,.78,.93));
  sx+=(mxS-sx)*.05;sy+=(myS-sy)*.05;
  // ile qui bascule doucement, lisible
  const w=1-a;ile.rotation.set(Math.sin(T0*.23)*.02*w,(-.16+Math.sin(T0*.17)*.09+sx*.12)*w,Math.sin(T0*.3)*.025*w);ile.position.y=Math.sin(T0*.5)*.12*w;ile.updateMatrixWorld();
  // soucoupe : scanne les codes, puis se pose sur Brooks
  if(a<.02){if(t-tScan>3.4||!tScan){tScan=t;de.copy(posF);scan=(scan+1)%lieux.length;cible=lieux[scan];onScan(cible)}}
  tmp.set(X(cible.x),0,Z(cible.y));const v=calme?1:ez(cl(t-tScan,0,1.3));posF.lerpVectors(de,tmp,v);
  const fx=mix(posF.x,bw.x,ez(cl(a,0,.4))),fz=mix(posF.z,bw.z,ez(cl(a,0,.4))),fh=mix(haut(posF.x*100+677,posF.z*100+945),bw.y,a),alt=mix(2.35,2.3,a);
  haut0.set(fx,fh,fz);ile.localToWorld(haut0);const gS=mix(land?1.25:1.35,.62,a);
  sou.position.set(haut0.x,haut0.y+alt+c*1.35,haut0.z);sou.scale.setScalar(gS);sou.rotation.set((1-v)*(tmp.z-de.z)*.03,0,(1-v)*(de.x-tmp.x)*.04+Math.sin(T0*1.3)*.03);
  const lf=(sou.position.y-haut0.y)/gS-.2;fais.position.y=-.2;fais.scale.set(1,lf,1);fm.uniforms.t.value=T0;fm.uniforms.a.value=.5*(1-fin*.6);
  tache.position.copy(haut0).y+=.03;tache.scale.setScalar(gS*(1+Math.sin(T0*5)*.04));lum.position.copy(haut0).y+=.5;
  lampes.forEach((m,i)=>m.material.color.set(['#FF3D7F','#FFE45C','#ffffff'][i%3]).multiplyScalar(((i+Math.floor(T0*6))%3)?.5:1.7));
  // coffre
  cof.visible=c>0;const sz=.62;cof.scale.setScalar(sz*mix(.12,1,c));cof.position.set(bw.x,mix(bw.y,bw.y+2.15,c),bw.z);cof.rotation.set(Math.sin(T0*.8)*.03,mix(-5.2,-.38,c)+Math.sin(T0*.5)*.05*c+sx*.1,Math.sin(T0*.6)*.03);
  const CODE='6823',st=.47,ps=.038;let n=0;Object.values(tch).forEach(b=>b.position.z=.045);for(let i=0;i<4;i++){const s=st+i*ps;if(p>=s)n=i+1;const d=1-Math.min(1,Math.abs(p-s-.006)/.012);if(d>0)tch[CODE[i]].position.z=.045-.022*d}ecr(CODE.slice(0,n));
  vol.rotation.z=-ez(cl(p,.61,.67))*2.6;por.rotation.y=-o*1.95;intL.intensity=o*5;
  bil.visible=o>0;if(o>0){for(let i=0;i<NB;i++){const r=j=>{const s=Math.sin(i*12.99+j*78.2)*43758.5;return s-Math.floor(s)},s=ez(cl(p,.66+r(1)*.08,.98)),an=(r(2)-.5)*2.4,di=.5+r(3)*2.6;
    eu.set(r(4)*6+T0*(.2+r(5)*.4)+s*4,r(6)*6+T0*.25,r(7)*6);m4.compose(V3((r(8)-.5)*1+Math.sin(an)*di*s*1.1,(r(9)-.5)*1.3+(r(10)-.42)*2.2*s,.1+Math.cos(an)*di*s*1.25),qq.setFromEuler(eu),V3(1,1,1).multiplyScalar(s>0?1:.001));bil.setMatrixAt(i,m4)}bil.instanceMatrix.needsUpdate=true}
  // camera
  const y=cof.position.y;
  if(land){pA.set(0,14.2,20.5);q1.set(-4.5,-2.1,-.2)}else{pA.set(0,29,33);q1.set(0,-1.5,3.4)}
  pA.x+=q1.x*.5+sx*.8;pA.y+=sy*-.6;
  pB.set(bw.x+(land?1.6:.9),land?3.2:5.4,bw.z+(land?6.2:6.6));const tB=tmp.set(bw.x+(land?.35:0),land?1.25:.7,bw.z);
  pA.lerp(pB,a);q1.lerp(tB,a);
  if(c>0){pB.set(bw.x+(land?.1:0),bw.y+2.15-.35,bw.z+(land?4.5:7.3));pA.lerp(pB,c);tB.set(bw.x+(land?-.55:0),bw.y+2.15+(land?.12:-.42),bw.z);q1.lerp(tB,c)}
  if(fin>0){pB.set(cof.position.x-.02,y,cof.position.z+1.2);pA.lerp(pB,fin*.75);q1.lerp(tB.copy(cof.position),fin)}
  cam.position.copy(pA);cam.lookAt(q1);cam.updateMatrixWorld();cam.fov=32;u.dOn.value=cl(a,.3,.7);
  const P=api0.pl;tmp.set(land?-.72:.62,land?-.95:.93,-1);P.position.copy(tmp.set(tmp.x*cam.aspect*.287*62,tmp.y*.287*62,-62)).applyMatrix4(cam.matrixWorld);P.scale.setScalar(land?1.25:.62);P.material.opacity=1;
  R.render(sc,cam);
  if(a<.05){tmp.copy(haut0).project(cam);return[(tmp.x*.5+.5)*W,(.5-tmp.y*.5)*H]}return null},
 detail(){if(!u.det.value)ld('/assets/accueil/img/brooks-detail.webp',1).then(t=>{u.det.value=t})}};
 u.det.value=carte;ld('/assets/accueil/img/brooks-detail.webp',1).then(t=>{u.det.value=t});
 return api}
