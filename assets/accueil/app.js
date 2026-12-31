{
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],SITE='/',IMG='/assets/accueil/img/';
const esc=s=>String(s??'').replace(/(\d) (?=\d{3})/g,'$1\u00a0').replace(/ (?=[$?!:;»%])/g,'\u00a0').replace(/« /g,'«\u00a0').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const mq=matchMedia('(prefers-reduced-motion:reduce)');const coupe=()=>{try{return localStorage.getItem('gtv_motion')==='off'}catch(e){return false}};let calme=mq.matches||coupe();
const html=document.documentElement;html.classList.add('js');
const ROT={haut:0,droite:90,bas:180,gauche:270};
const key=d=>`<span class="k" title="${d}"><svg viewBox="0 0 24 24" aria-hidden="true" style="transform:rotate(${ROT[d]}deg)"><path d="M12 20V4M5 11l7-7 7 7"/></svg></span>`;
const num=l=>l.codes.length?`<span class="num ${l.codes.map(c=>c[1]).join('').length>9?'l':''}">${l.codes.map(c=>esc(c[1])).join('<br>')}</span>`:'<span class="num none">Change à chaque partie</span>';
const FICHE=SITE+'gta-6-codes-coffres.html';


/* ---- le voyage en 3D ---- */
const EX=['brooks','semer la police','thrax','tank','gagner de l\'argent'];let ei=0,ec=0;
const type=()=>{const w=EX[ei%EX.length];ec++;if(ec>w.length+16){ec=0;ei++}else $('.ex').textContent=w.slice(0,ec)||'\u00a0'};
const voy=$('.voyage'),st=$('.stage'),cap=$$('.cap p'),clip=$('.hublot video'),etiq=$('#etiq'),cl=(v,a,b)=>Math.min(1,Math.max(0,(v-a)/(b-a))),ez=t=>t*t*(3-2*t);
let sc3=null,p=0,pl=0,vis=true,cibleId=null;
setInterval(()=>{if(!calme&&vis&&p<.05&&!document.hidden&&!$('dialog[open]'))type()},110);
const lire=()=>{const r=voy.getBoundingClientRect();p=cl(-r.top,0,r.height-innerHeight);if(calme)p=[0,.27,.6,.76,1][Math.min(4,Math.round(p*4))]};
const pose=()=>{const s=p<.06?0:p<.36?1:p<.64?2:p<.84?3:4;if(st.dataset.step!=s)st.dataset.step=s;const h=ez(cl(p,.86,.97));st.style.setProperty('--h',h);st.style.setProperty('--hero',1-cl(p,.015,.06));
 if(h>.02&&!$('dialog[open]')&&!calme){if(clip.paused)clip.play().catch(()=>{})}else if(!clip.paused)clip.pause();$('.giga').textContent='6823'.slice(0,Math.floor(cl(p,.47,.585)*3.99+(p>=.47)))};
const T0=performance.now();let dernier=0,sale=true;
const boucle=now=>{requestAnimationFrame(boucle);if(!vis||document.hidden||$('dialog[open]'))return;lire();if(calme){if(!sale&&p===pl)return}pl=p;sale=false;pose();if(!sc3||p>.98){etiq.hidden=true;return}
 const q=sc3.dessin(p,(now-T0)/1000,calme);if(q&&cibleId&&p<.3){etiq.hidden=false;const W=st.clientWidth;etiq.style.transform=`translate(${Math.min(W-etiq.offsetWidth-12,q[0]+16)}px,${q[1]-etiq.offsetHeight/2}px)`}else etiq.hidden=true};
requestAnimationFrame(boucle);
new IntersectionObserver(([e])=>{vis=e.isIntersecting},{rootMargin:'60px'}).observe(voy);
const dockVoir=()=>$('.dock').classList.toggle('on',scrollY>innerHeight*.35);addEventListener('scroll',dockVoir,{passive:true});dockVoir();
addEventListener('resize',()=>{sc3&&sc3.taille();sale=true});
addEventListener('pointermove',e=>{if(e.pointerType==='mouse'&&sc3)sc3.souris(e.clientX/innerWidth*2-1,e.clientY/innerHeight*2-1)},{passive:true});
const lance=()=>import('./scene.js'+new URL(import.meta.url).search).then(m=>m.creer($('#ciel'),['noflushers','brooks','casa','cascara','sunrise','hailes','evergreen','burg','1010','kingpin'].map(i=>LIEUX.find(l=>l.id===i)).concat(LIEUX.filter(l=>l.x!=null&&l.codes.length&&!['noflushers','brooks','casa','cascara','sunrise','hailes','evergreen','burg','1010','kingpin'].includes(l.id))),l=>{cibleId=l.id;$('span',etiq).textContent=l.nom;$('b',etiq).textContent=l.codes[l.codes.length-1][1];if(!calme)etiq.animate({opacity:[0,0,1]},{duration:1500})})).then(s=>{sc3=s;sale=true;html.classList.add('pret')}).catch(e=>{console.warn('3D indisponible',e);html.classList.add('sans3d')});
if(navigator.connection&&navigator.connection.saveData)html.classList.add('sans3d');else{const pret=()=>(window.requestIdleCallback||(f=>setTimeout(f,200)))(lance,{timeout:1500});document.readyState==='complete'?pret():addEventListener('load',pret)}
etiq.addEventListener('click',()=>{open('codes',etiq);const b=$(`[data-l="${cibleId}"]`,$('#l-codes'));if(b){if(b.nextElementSibling.hidden)b.click();b.scrollIntoView({block:'center'})}});

/* ---- pile, nouveautés, plan ---- */
{const vues=$$('.vue');const voir=k=>vues.forEach((v,i)=>{v.classList.toggle('on',i===k);v.classList.toggle('av',i<k);const m=$('video',v);if(m)i===k&&!calme?m.play().catch(()=>{}):m.pause()});
const io=new IntersectionObserver(es=>es.forEach(e=>e.isIntersecting&&voir($$('#prises li').indexOf(e.target))),{rootMargin:'-55% 0px -44% 0px'});$$('#prises li').forEach(l=>io.observe(l));new IntersectionObserver(([e])=>{if(!e.isIntersecting)$$('.vue video').forEach(m=>m.pause())}).observe($('.butin'))}
const lien=a=>SITE+'actus/'+a.s+'.html';

/* ---- ouverture des portes ---- */
const PORTES=['codes','carte','triche','tutos','chercher'];
const open=(id,from,pop)=>{const d=$('#'+id);if(d.open)return;const cur=$('dialog[open]');if(cur)cur.close();d.showModal();d.scrollTop=0;
 if(!pop)history[cur||history.state?.porte?'replaceState':'pushState']({porte:id},'','#'+id); // le bouton retour du téléphone referme la porte
 if(!calme&&from){const r=from.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2,q=Math.hypot(Math.max(x,innerWidth-x),Math.max(y,innerHeight-y));d.animate({clipPath:[`ellipse(0px 0px at ${x}px ${y}px)`,`ellipse(${q*1.45}px ${q*1.2}px at ${x}px ${y}px)`]},{duration:620,easing:'cubic-bezier(.6,0,.1,1)'})}
 if(id==='carte')map.init();if(id==='chercher')$('#q').focus();else $('.x',d).focus({preventScroll:true})};
$$('[data-open]').forEach(b=>b.addEventListener('click',e=>{if(e.ctrlKey||e.metaKey||e.shiftKey)return;e.preventDefault();open(b.dataset.open,b)}));
$$('dialog').forEach(d=>{$('.x',d).addEventListener('click',()=>d.close());d.addEventListener('close',()=>{stop();sale=true;if(!$('dialog[open]')&&history.state?.porte===d.id)history.back()})});
addEventListener('popstate',()=>{const s=history.state?.porte,cur=$('dialog[open]');if(s){if(!cur||cur.id!==s)open(s,null,true)}else if(cur)cur.close()});

/* ---- codes ---- */
const zoneDe=l=>['Port Gellhorn','Vice City','Grassrivers','Ambrosia','Key Lento'].find(z=>l.zone.includes(z))||'Ailleurs';let zone='';
const Z=['','Vice City','Port Gellhorn','Grassrivers','Ambrosia','Key Lento','Ailleurs'];
$('#zones').innerHTML=Z.map(z=>`<button data-z="${z}" aria-pressed="${!z}">${z||'Tout Leonida'}</button>`).join('');
const rang={gang:0,garage:1,coffre:2,porte:3,mission:4,change:5};
// fond net : tuiles de 64 unités de la carte, les mêmes que la page des codes
const tuiles=(x0,y0,x1,y1,k,vues)=>{let h='';for(let y=Math.max(0,Math.floor(y0/64));y<=Math.min(29,Math.floor(y1/64));y++)for(let x=Math.max(0,Math.floor(x0/64));x<=Math.min(21,Math.floor(x1/64));x++){const c=x+'-'+y;if(vues){if(vues.has(c))continue;vues.add(c)}h+=`<img src="/assets/carte-tuiles/${c}.webp" alt="" draggable="false" style="position:absolute;max-width:none;left:${x*64*k}px;top:${y*64*k}px;width:${Math.min(64,1354-x*64)*k+.4}px;height:${Math.min(64,1891-y*64)*k+.4}px">`}return h};
const mini=l=>{if(l.x==null)return'<p>Emplacement exact pas encore confirmé.</p>';const k=3.2;return`<div class="mini" data-x="${l.x}" data-y="${l.y}"><div class="tu" style="left:calc(50% - ${l.x*k}px);top:calc(50% - ${l.y*k}px)">${tuiles(l.x-95,l.y-45,l.x+95,l.y+45,k)}</div><i class="pin"></i></div>`};
const fiche=l=>`${mini(l)}<div>${l.codes.length>1?`<p>${l.codes.map(c=>esc(c[0])+' : <b style="display:inline">'+esc(c[1])+'</b>').join('<br>')}</p>`:''}<p>${esc(l.ou||'')}</p>${l.gain?`<p>${esc(l.gain)}</p>`:''}${l.vu?'<p>Code tapé dans notre partie.</p>':''}<p><a href="${FICHE}">La fiche complète</a></p></div>`;
const rowsCodes=L=>L.map(l=>`<div class="row"><button data-l="${l.id}" aria-expanded="false"><span><b>${esc(l.nom)}</b><small>${esc(l.zone)}</small></span>${num(l)}</button><div class="more-in" hidden></div></div>`).join('');
const drawCodes=()=>{const q=norm($('#q-codes').value.trim()),L=LIEUX.filter(l=>(!zone||zoneDe(l)===zone)&&norm(l.nom+' '+l.zone+' '+l.codes.flat().join(' ')).includes(q)).sort((a,b)=>b.vu-a.vu||rang[a.cat]-rang[b.cat]);
 $('#l-codes').innerHTML=L.length?rowsCodes(L):'<p>Aucun lieu avec ce nom. Essaie le quartier, ou touche « Tout Leonida ».</p>'};
$('#q-codes').addEventListener('input',drawCodes);
$('#zones').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;zone=b.dataset.z;$$('button',$('#zones')).forEach(x=>x.setAttribute('aria-pressed',x===b));drawCodes()});
document.addEventListener('click',e=>{const b=e.target.closest('[data-l]');if(!b)return;const m=b.nextElementSibling,o=m.hidden;if(o&&!m.innerHTML)m.innerHTML=fiche(LIEUX.find(l=>l.id===b.dataset.l));m.hidden=!o;b.setAttribute('aria-expanded',o);if(o&&!calme)m.animate({opacity:[0,1],transform:['translateY(-14px)','none']},{duration:260,easing:'ease-out'})});
drawCodes();

/* ---- triche ---- */
let timer=0;const stop=()=>{clearInterval(timer);$('#play').hidden=true};
const rowT=t=>`<div class="row"><button data-t="${t.id}"><span><b>${esc(t.name)}</b><small>Code de triche</small></span><span class="arrows">${t.code.map(key).join('')}</span></button></div>`;
const drawT=()=>{const q=norm($('#q-triche').value.trim()),L=TRICHE.filter(t=>norm(t.name+' '+(t.effect||'')).includes(q));$('#l-triche').innerHTML=L.length?L.map(rowT).join(''):'<p>Aucun code avec ce mot.</p>'};
$('#q-triche').addEventListener('input',drawT);drawT();
const joue=t=>{const P=$('#play');P.hidden=false;P.innerHTML=`<h3>${esc(t.name)}</h3><div class="seq" role="img" aria-label="${t.code.join(', ')}">${t.code.map(key).join('')}</div><p>${esc(t.effect||'')}${t.unlock?' À débloquer : '+esc(t.unlock):''}</p><div class="act"><button>Rejouer</button><button>Fermer</button></div>`;
 const K=$$('.seq .k',P),[a,b]=$$('.act button',P);const go=()=>{clearInterval(timer);if(calme){K.forEach(k=>k.classList.add('done'));return}let i=-1;const f=()=>{i++;K.forEach((k,j)=>{k.classList.toggle('on',j===i);k.classList.toggle('done',j<i)});if(i>=K.length)clearInterval(timer)};f();timer=setInterval(f,620)};
 a.onclick=go;b.onclick=stop;go()};
document.addEventListener('click',e=>{const b=e.target.closest('[data-t]');if(b){if(!$('#triche').open)open('triche',b);joue(TRICHE.find(t=>t.id===b.dataset.t))}});

/* ---- recherche ---- */
const tout=$('#l-q').innerHTML;
const cherche=()=>{const q=norm($('#q').value.trim()),B=$('#l-q');if(q.length<2){B.innerHTML=tout;return}
 const W=q.split(/\s+/).filter(w=>w.length>1&&!['de','la','le','les','du','des','un','une'].includes(w)),ok=s=>{s=norm(s);return W.length&&W.every(w=>s.includes(w))};
 const c=LIEUX.filter(l=>ok(l.nom+' '+l.zone+' '+(l.gain||'')+' '+l.codes.flat().join(' '))).sort((a,b)=>b.vu-a.vu).slice(0,6),t=TRICHE.filter(t=>ok(t.name)).slice(0,4),a=ARTICLES.filter(a=>ok(a.t+' '+a.s.replace(/-/g,' '))).slice(0,8);
 B.innerHTML=rowsCodes(c)+t.map(rowT).join('')+a.map(x=>`<div class="row"><a class="res" href="${lien(x)}"><span><b>${esc(x.t)}</b></span></a></div>`).join('')||'<p>Rien pour ces mots. Essaie plus court, par exemple « coffre » ou « argent ».</p>'};
$('#q').addEventListener('input',cherche);

/* ---- carte ---- */
const map={ok:0,s:1,x:0,y:0,init(){const B=$('#mapbox'),w=B.clientWidth,h=B.clientHeight;if(!this.ok){this.ok=1;const M=$('.mw');
  M.insertAdjacentHTML('beforeend',LIEUX.filter(l=>l.x!=null).map(l=>`<button class="mp" data-m="${l.id}" style="left:${l.x}px;top:${l.y}px" aria-label="${esc(l.nom)}"><span>${esc(l.codes[0]?.[1]||'?')}</span></button>`).join(''));
  $('img',M).insertAdjacentHTML('afterend','<div class="tu" style="left:0;top:0"></div>');
  const P=new Map;let moved=0,d0=0;
  B.addEventListener('pointerdown',e=>{if(e.target.closest('.zoom,.card'))return;P.set(e.pointerId,[e.clientX,e.clientY]);moved=0;d0=0});
  addEventListener('pointermove',e=>{const p=P.get(e.pointerId);if(!p)return;const n=[e.clientX,e.clientY],R=B.getBoundingClientRect();
   if(P.size===1){this.x+=n[0]-p[0];this.y+=n[1]-p[1]}P.set(e.pointerId,n);moved+=Math.hypot(n[0]-p[0],n[1]-p[1]);
   if(P.size===2){const[a,b]=[...P.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(d0)this.z(d/d0,(a[0]+b[0])/2-R.left,(a[1]+b[1])/2-R.top);d0=d}this.p()});
  const up=e=>{P.delete(e.pointerId);d0=0};addEventListener('pointerup',up);addEventListener('pointercancel',up);
  B.addEventListener('wheel',e=>{e.preventDefault();const R=B.getBoundingClientRect();this.z(Math.exp(-e.deltaY*.002),e.clientX-R.left,e.clientY-R.top);this.p()},{passive:false});
  B.addEventListener('click',e=>{const z=e.target.closest('[data-z]'),m=e.target.closest('[data-m]');if(z)this.fly(this.s*z.dataset.z);else if(m&&moved<8)this.show(m.dataset.m);else if(!e.target.closest('.card')&&moved<8)$('#mcard').hidden=true})}
  this.s=Math.max(w/1354,h/1891);this.x=(w-1354*this.s)/2;this.y=(h-1891*this.s)/2;this.p()},
 z(f,cx,cy){const n=Math.min(9,Math.max(.25,this.s*f));f=n/this.s;this.x=cx-(cx-this.x)*f;this.y=cy-(cy-this.y)*f;this.s=n},
 p(){const M=$('.mw');M.style.transform=`translate(${this.x}px,${this.y}px) scale(${this.s})`;M.style.setProperty('--k',1/this.s);M.classList.toggle('near',this.s>2.4);clearTimeout(this.t);if(this.s>1.8)this.t=setTimeout(()=>{const B=$('#mapbox'),s=this.s;$('.tu',M).insertAdjacentHTML('beforeend',tuiles(-this.x/s,-this.y/s,(B.clientWidth-this.x)/s,(B.clientHeight-this.y)/s,1,this.vues))},120)},vues:new Set,
 fly(s,X,Y){const B=$('#mapbox'),w=B.clientWidth,h=B.clientHeight;s=Math.min(9,Math.max(.25,s));const cx=X??(w/2-this.x)/this.s,cy=Y??(h/2-this.y)/this.s,o=[this.s,this.x,this.y],ox=(w/2-o[1])/o[0],oy=(h/2-o[2])/o[0],t0=performance.now();
  const st=t=>{const k=calme?1:ez(cl(t-t0,0,650));this.s=o[0]*Math.pow(s/o[0],k);const a=ox+(cx-ox)*k,b=oy+(cy-oy)*k;this.x=w/2-a*this.s;this.y=h/2-b*this.s;this.p();if(k<1)requestAnimationFrame(st)};requestAnimationFrame(st)},
 show(id){const l=LIEUX.find(l=>l.id===id),C=$('#mcard');$$('.mp').forEach(m=>m.classList.toggle('on',m.dataset.m===id));C.hidden=false;C.innerHTML=`<b>${esc(l.nom)}</b><div>${num(l)}</div><p>${esc(l.ou||l.zone)}${l.exact===false?' Position approximative.':''}</p>`;this.fly(Math.max(3.6,this.s),l.x,l.y+18)}};

/* ---- couper les animations ---- */
const setCalme=v=>{calme=v;if(v)$$('video').forEach(m=>m.pause());html.classList.toggle('calme',v);$('#calme').setAttribute('aria-pressed',v);$('#calme').textContent=v?'Remettre les animations':'Couper les animations';if(v)$('.ex').textContent='Un lieu, une voiture, un problème';sale=true};
$('#calme').addEventListener('click',()=>{setCalme(!calme);try{localStorage.setItem('gtv_motion',calme?'off':'on')}catch(e){}});mq.addEventListener('change',e=>setCalme(e.matches||coupe()));if(calme)setCalme(true);

/* ---- secrets cochés (même mémoire que la page des secrets) ---- */
try{const n=Object.keys(JSON.parse(localStorage.getItem('gtv_secrets')||'{}')||{}).length,a=$('#n-secrets');if(n)a.textContent+=`, ${n} déjà ${n>1?'trouvés':'trouvé'}`}catch(e){}

/* ---- newsletter ---- */
$('#nl-form').addEventListener('submit',e=>{e.preventDefault();const f=e.target,m=$('#nl-msg'),i=$('#email'),c=$('#consent'),b=$('button',f),mal=(x,t)=>{m.textContent=t;x.setAttribute('aria-invalid','true');x.focus()};
 [i,c].forEach(x=>x.removeAttribute('aria-invalid'));
 if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(i.value.trim()))return mal(i,'Entre une adresse email valide (ex : prenom@exemple.fr).');
 if(!c.checked)return mal(c,'Coche la case de consentement pour t\'inscrire.');
 b.disabled=true;m.textContent='Inscription…';
 fetch('https://formsubmit.co/ajax/gtastucevice@gmail.com',{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify({_template:'table',_captcha:'false',email:i.value.trim(),_subject:'Inscription au Brief de Vice',type:'newsletter'})}).then(r=>r.json()).then(j=>{if(String(j.success)!=='true')throw j;m.textContent='C\'est noté ! Premier Brief de Vice vendredi.';f.reset()}).catch(()=>{m.textContent='Oups, ça n\'a pas marché. Réessaie dans un instant.'}).finally(()=>b.disabled=false)});

/* ---- anciennes adresses de l'accueil : index.html#guides, #chasse, #codes… ---- */
{const h=location.hash.slice(1),porte=h==='guides'?'tutos':h;
if(h==='chasse'||h==='proposer'||h.startsWith('egg-'))location.replace('/gta-6-easter-eggs.html#'+h);
else if(PORTES.includes(porte)){history.replaceState(null,'',location.pathname+location.search);open(porte)}}
}
