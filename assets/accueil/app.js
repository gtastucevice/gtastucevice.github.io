{
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],SITE='/',IMG='/assets/accueil/img/';
const esc=s=>String(s??'').replace(/(\d) (?=\d{3})/g,'$1\u00a0').replace(/ (?=[$?!:;»%])/g,'\u00a0').replace(/« /g,'«\u00a0').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),norm=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const mq=matchMedia('(prefers-reduced-motion:reduce)');const coupe=()=>{try{return localStorage.getItem('gtv_motion')==='off'}catch(e){return false}};let calme=mq.matches||coupe();
const html=document.documentElement;let cur=null;html.classList.add('js');
const num=l=>l.codes.length?`<span class="num ${l.codes.map(c=>c[1]).join('').length>9?'l':''}">${l.codes.map(c=>esc(c[1])).join('<br>')}</span>`:'<span class="num none">Change à chaque partie</span>';
const cl=(v,a,b)=>Math.min(1,Math.max(0,(v-a)/(b-a))),ez=t=>t*t*(3-2*t);
const FICHE=SITE+'gta-6-codes-coffres.html';
/* ---- le décor : chaque appli a sa scène du jeu, en grand derrière le téléphone ---- */
const tel=$('#tel'),large=matchMedia('(min-width:820px)'),F=$('#fonds');let sc='accueil',tsc=0;
const CAD={argent:'50% 30%',voitures:'0 40%',police:'0 30%',braquages:'0 20%',codes:'10% 30%',triche:'0 30%',videos:'0 20%'};
const decor=k=>{if(!large.matches||k===sc)return;sc=k;const im=new Image;im.src='/assets/scenes/'+k+'.webp';im.alt='';im.style.objectPosition=CAD[k]||'50% 50%';im.className='s-'+k;
 im.decode().then(()=>{if(sc!==k)return;F.append(im);if(!calme)im.animate([{clipPath:'polygon(0 0,0 0,-24% 100%,-24% 100%)'},{clipPath:'polygon(0 0,124% 0,100% 100%,-24% 100%)'}],{duration:620,easing:'cubic-bezier(.7,0,.15,1)'});setTimeout(()=>{while(F.children.length>2)F.children[1].remove()},640)}).catch(()=>{})};
const vise=(k,d)=>{clearTimeout(tsc);tsc=setTimeout(()=>decor(k),d)};
$$('.app').forEach(a=>{a.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'&&!cur)vise(a.dataset.app,110)});a.addEventListener('focus',()=>{if(!cur)vise(a.dataset.app,110)})});
$('.maison').addEventListener('pointerleave',()=>{if(!cur)clearTimeout(tsc)});
addEventListener('pointermove',e=>{if(e.pointerType==='mouse'&&large.matches&&!calme){F.style.setProperty('--px',(.5-e.clientX/innerWidth)*22+'px');tel.style.setProperty('--ry',(e.clientX/innerWidth-.83)*7+'deg');tel.style.setProperty('--rx',(.5-e.clientY/innerHeight)*5+'deg');F.style.setProperty('--py',(.5-e.clientY/innerHeight)*14+'px')}},{passive:true});
/* ---- le téléphone est cliquable : un doigt tape sur trois applis, jusqu'au premier geste ---- */
{const D=$('#doigt'),M=$('.maison'),Q=['codes','triche','carte'];let n=0,t=0,stop=false;
 const arret=()=>{if(stop)return;stop=true;clearTimeout(t);D.hidden=true;$$('.app.tape').forEach(a=>a.classList.remove('tape'))};
 const pas=()=>{if(stop)return;if(cur||document.hidden||scrollY>innerHeight/2){t=setTimeout(pas,1500);return}
  if(n>=6){arret();return}const k=Q[n++%3],a=$(`.app[data-app="${k}"]`),b=$('.ic',a).getBoundingClientRect(),R=M.getBoundingClientRect();
  D.hidden=false;D.style.transform=`translate(${b.left-R.left+b.width*.5}px,${b.top-R.top+b.height*.5}px)`;
  t=setTimeout(()=>{D.classList.add('appuie');a.classList.add('tape');vise(k,0);t=setTimeout(()=>{D.classList.remove('appuie');a.classList.remove('tape');t=setTimeout(pas,1500)},420)},800)};
 if(!calme)t=setTimeout(pas,html.classList.contains('arr')?4200:1400);
 $('.scene').addEventListener('pointerdown',arret);$$('.app,.cher,.wid a').forEach(x=>x.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse')arret()}));addEventListener('keydown',arret,{once:true})}
/* ---- l'ouverture : des volets comme une jaquette, puis la scène ---- */
if(html.classList.contains('arr')){const fin=()=>{html.classList.remove('arr','go');$('#volets')?.remove()},go=()=>{if(html.classList.contains('go'))return;html.classList.add('go');setTimeout(fin,2300)};
 const f=large.matches?'':'-m',L=[1,2,3,4,5].map(i=>{const m=new Image;m.src=`/assets/scenes/v${i}${f}.webp`;return m.decode().catch(()=>{})});L.push($('#fonds img').decode().catch(()=>{}));
 Promise.race([Promise.all(L),new Promise(r=>setTimeout(r,1400))]).then(go);['pointerdown','keydown','wheel','touchstart'].forEach(t=>addEventListener(t,fin,{once:true,passive:true}))}else $('#volets')?.remove();
{const h=()=>{$('#heure').textContent=new Date().toLocaleTimeString('fr-FR',{hour:'2-digit',minute:'2-digit'})};h();setInterval(h,20000)}

/* ---- ouvrir et fermer une appli ; le bouton retour du navigateur la referme ---- */
let src=null;const fond=[$('.maison'),$('.gauche'),$('.brief'),$('.who'),$('footer')];
const montre=(k,de)=>{const e=k&&document.getElementById('e-'+k);if(e===cur)return;
 if(cur){const c=cur;if(e||calme)c.hidden=true;else{c.classList.add('ferme');setTimeout(()=>{if(c.classList.contains('ferme')){c.hidden=true;c.classList.remove('ferme')}},210)}}
 tel.classList.toggle('ouvert',!!e);html.classList.toggle('verrou',!!e);fond.forEach(f=>{f.inert=!!e});$('.barre').hidden=!e;cur=e||null;if(e&&k!=='chercher')vise(k,0);
 if(!e){if(src)src.focus({preventScroll:true});src=null;return}
 src=de||$(`.app[data-app="${k}"]`)||$('#q0');e.classList.remove('ferme');e.hidden=false;
 const p=large.matches?tel.getBoundingClientRect():{left:0,top:0},b=($('.ic',src)||src).getBoundingClientRect();e.style.setProperty('--ox',b.left+b.width/2-p.left+'px');e.style.setProperty('--oy',b.top+b.height/2-p.top+'px');
 const c=$('.cont',e);if(c)c.scrollTop=0;if(k==='carte')map.init();if(k==='chercher'){$('#q').value='';cherche();$('#q').focus({preventScroll:true})}else $('h2',e).focus({preventScroll:true})};
const ouvre=(k,de)=>{history[cur||history.state?.appli?'replaceState':'pushState']({appli:k},'','#'+k);montre(k,de)};
const retour=()=>{if(!cur)return;if(history.state?.appli)history.back();else montre(null)};
const simple=e=>!(e.ctrlKey||e.metaKey||e.shiftKey);
$$('[data-app]').forEach(a=>a.addEventListener('click',e=>{if(!simple(e))return;e.preventDefault();ouvre(a.dataset.app,a)}));
$('#q0').addEventListener('click',e=>{if(!simple(e))return;e.preventDefault();ouvre('chercher',e.currentTarget)});
$$('.ret,.ret2,.barre').forEach(b=>b.addEventListener('click',retour));addEventListener('keydown',e=>{if(e.key==='Escape')retour()});
addEventListener('popstate',()=>montre(history.state?.appli||null));

/* ---- pastille des actus : articles sortis aujourd'hui ---- */
{const d=new Date(),j=[d.getFullYear(),d.getMonth()+1,d.getDate()].map(x=>String(x).padStart(2,'0')).join('-'),n=$$(`#e-actus [data-jour="${j}"]`).length;if(n)$('.app[data-app=actus]').insertAdjacentHTML('beforeend',`<em class="bulle" style="font-style:normal">${n}<span class="sr"> ${n>1?'nouvelles':'nouvelle'}</span></em>`)}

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
document.addEventListener('click',e=>{const b=e.target.closest('[data-l]');if(!b)return;const m=b.nextElementSibling,o=m.hidden;if(o&&!m.innerHTML)m.innerHTML=fiche(LIEUX.find(l=>l.id===b.dataset.l));m.hidden=!o;b.setAttribute('aria-expanded',o);if(o&&!calme)m.animate({opacity:[0,1]},{duration:200})});
drawCodes();


/* ---- triche ---- */
const cat=c=>{$$('#cats button').forEach(b=>{const o=b.dataset.c===c;b.setAttribute('aria-pressed',o);if(o)b.parentNode.scrollLeft=b.offsetLeft-60});$$('.pan').forEach(p=>{p.hidden=p.dataset.p!==c})};
$$('#cats button').forEach(b=>b.addEventListener('click',()=>cat(b.dataset.c)));

/* ---- recherche ---- */
const lien=a=>SITE+'actus/'+a.s+'.html',tout=$('#l-q').innerHTML;
const cherche=()=>{const q=norm($('#q').value.trim()),B=$('#l-q');if(q.length<2){B.innerHTML=tout;return}
 const W=q.split(/\s+/).filter(w=>w.length>1&&!['de','la','le','les','du','des','un','une'].includes(w)),ok=s=>{s=norm(s);return W.length&&W.every(w=>s.includes(w))};
 const c=LIEUX.filter(l=>ok(l.nom+' '+l.zone+' '+(l.gain||'')+' '+l.codes.flat().join(' '))).sort((a,b)=>b.vu-a.vu).slice(0,6),t=TRICHE.filter(t=>ok(t.name)).slice(0,4),a=ARTICLES.filter(a=>ok(a.t+' '+a.s.replace(/-/g,' '))).slice(0,10);
 B.innerHTML=rowsCodes(c)+t.map(t=>`<div class="row"><button type="button" data-t="${t.id}"><span><b>${esc(t.name)}</b><small>Code de triche</small></span></button></div>`).join('')+a.map(x=>`<div class="row"><a href="${lien(x)}"><span><b>${esc(x.t)}</b></span></a></div>`).join('')||'<p class="note">Rien pour ces mots. Essaie plus court, par exemple « coffre » ou « argent ».</p>'};
$('#q').addEventListener('input',cherche);
$('#l-q').addEventListener('click',e=>{const b=e.target.closest('[data-t]');if(!b)return;const t=TRICHE.find(t=>t.id===b.dataset.t);ouvre('triche');cat(t.cat);$$('.tr.vu').forEach(x=>x.classList.remove('vu'));const f=$('#t-'+t.id);f.classList.add('vu');f.parentNode.parentNode.scrollTop=f.offsetTop-90});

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
const setCalme=v=>{calme=v;html.classList.toggle('calme',v);$('#calme').setAttribute('aria-pressed',v);$('#calme').textContent=v?'Remettre les animations':'Couper les animations'};
$('#calme').addEventListener('click',()=>{setCalme(!calme);try{localStorage.setItem('gtv_motion',calme?'off':'on')}catch(e){}});mq.addEventListener('change',e=>setCalme(e.matches||coupe()));if(calme)setCalme(true);

/* ---- newsletter ---- */
$('#nl-form').addEventListener('submit',e=>{e.preventDefault();const f=e.target,m=$('#nl-msg'),i=$('#email'),c=$('#consent'),b=$('button',f),mal=(x,t)=>{m.textContent=t;x.setAttribute('aria-invalid','true');x.focus()};
 [i,c].forEach(x=>x.removeAttribute('aria-invalid'));
 if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(i.value.trim()))return mal(i,'Entre une adresse email valide (ex : prenom@exemple.fr).');
 if(!c.checked)return mal(c,'Coche la case de consentement pour t\'inscrire.');
 b.disabled=true;m.textContent='Inscription…';
 fetch('https://formsubmit.co/ajax/gtastucevice@gmail.com',{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify({_template:'table',_captcha:'false',email:i.value.trim(),_subject:'Inscription au Brief de Vice',type:'newsletter'})}).then(r=>r.json()).then(j=>{if(String(j.success)!=='true')throw j;m.textContent='C\'est noté ! Premier Brief de Vice vendredi.';f.reset()}).catch(()=>{m.textContent='Oups, ça n\'a pas marché. Réessaie dans un instant.'}).finally(()=>b.disabled=false)});


/* ---- adresses avec # : #codes, #carte… ouvrent l'appli ; les anciennes sont redirigées ---- */
{const h=location.hash.slice(1),k=h==='rechercher'?'chercher':h;
if(h==='chasse'||h==='proposer'||h.startsWith('egg-'))location.replace('/gta-6-easter-eggs.html#'+h);
else if(h==='guides'||h==='tutos')location.replace('/actus.html?c=guide');
else if(k&&document.getElementById('e-'+k)){history.replaceState(null,'',location.pathname+location.search);ouvre(k)}}
}
