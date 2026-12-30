/* Hero art, hair/cloak recolors, animation timing, which animation each card plays, and backgrounds. */
"use strict";
const IMG={};
Object.assign(SPRITES,{"i_sword":{"p":{"m":"#d8dce8","g":"#F2B31C"},"r":["......kk",".....kmk","....kmk.","k..kmk..",".kkmk...","..kgk...",".kgkk...","kk......"]},"i_shield":{"p":{"t":"#1FA6A0","g":"#F2B31C"},"r":["kkkkkkkk","kttggttk","kttggttk","kggggggk","kttggttk",".kttttk.","..kttk..","...kk..."]},"i_bolt":{"p":{"y":"#F2B31C"},"r":["....kkk.","...kyyk.","..kyyk..",".kyyyykk","kkkyyyk.","..kyyk..","..kyk...","..kk...."]},"i_target":{"p":{"p":"#F0508C"},"r":["..kkkk..",".kppppk.","kppwwppk","kpwkkwpk","kpwkkwpk","kppwwppk",".kppppk.","..kkkk.."]},"i_dagger":{"p":{"m":"#d8dce8","g":"#F2B31C"},"r":["k......k","mk....km",".mk..km.","..mkkm..","..kmmk..",".gk..kg.","gk....kg","k......k"]}});
Object.assign(SPRITES,{"i_q":{"p":{"y":"#F2B31C"},"r":["..kkkk..",".kyyyyk.","kyykkyyk",".kk.kyyk","...kyyk.","...kyk..","........","...kyk.."]}});
Object.assign(SPRITES,{"i_spear":{"p":{"m":"#d8dce8","w":"#f8f8f8","b":"#8a5a2a"},"r":["......kk",".....kmk","....kmk.","...kbk..","..kbk...",".kbk....","kbk.....","kk......"]},"i_snow":{"p":{"c":"#8fe6f0"},"r":["...k....","k.kck.k.",".kcck...","kcckcck.",".kcck...","k.kck.k.","...k....","........"]},"i_orb":{"p":{"b":"#9fb8ff","p":"#7B4BA8","g":"#F2B31C"},"r":["..kkkk..",".kbwbbk.","kbwbbbbk","kbbbbpbk","kbbbpbbk",".kbbbbk.","..kkkk..",".kggggk."]}});
const LOOKS={
  skin:['#f7d7b5','#f2c29a','#d9a066','#a86b3c','#6b4226'],
  hair:['#7a4a24','#2a1b1b','#e8c04a','#c0402a','#e8e8f0','#F0508C','#1FA6A0','#7B4BA8'],
  outfit:['#3868d0','#F0508C','#1FA6A0','#F2B31C','#7B4BA8','#3a8a4a','#c04828','#404050'],
};
const PARTS={runaway:{skin:'s',hair:'h',outfit:'c',outfit2:'d'},cutpurse:{skin:'s',hair:'x',outfit:'p',outfit2:'q'},ashbound:{skin:'s',hair:'a',outfit:'r'}};
function hexAdj(hex,f){
  let r=parseInt(hex.slice(1,3),16)/255,g=parseInt(hex.slice(3,5),16)/255,b=parseInt(hex.slice(5,7),16)/255;
  const mx=Math.max(r,g,b),mn=Math.min(r,g,b);let h=0,sat=0,l=(mx+mn)/2;
  if(mx!==mn){const d=mx-mn;sat=l>.5?d/(2-mx-mn):d/(mx+mn);h=mx===r?(g-b)/d+(g<b?6:0):mx===g?(b-r)/d+2:(r-g)/d+4;h/=6;}
  l=Math.max(0,Math.min(1,l+f));
  const q=l<.5?l*(1+sat):l+sat-l*sat,pp=2*l-q;
  const hue=t=>{if(t<0)t+=1;if(t>1)t-=1;return t<1/6?pp+(q-pp)*6*t:t<1/2?q:t<2/3?pp+(q-pp)*(2/3-t)*6:pp;};
  const to=v=>Math.round(v*255).toString(16).padStart(2,'0');
  return sat===0?'#'+to(l)+to(l)+to(l):'#'+to(hue(h+1/3))+to(hue(h))+to(hue(h-1/3));
}
function lookPal(hero,look){
  const P=PARTS[hero],o={};if(!P||!look)return o;
  if(look.skin!=null&&P.skin)o[P.skin]=LOOKS.skin[look.skin];
  if(look.hair!=null&&P.hair)o[P.hair]=LOOKS.hair[look.hair];
  if(look.outfit!=null&&P.outfit){o[P.outfit]=LOOKS.outfit[look.outfit];if(P.outfit2)o[P.outfit2]=hexAdj(LOOKS.outfit[look.outfit],-.18);}
  return o;
}
/* 16x16 art is doubled to 32x32 with Scale2x (rounds diagonals), outlines thinned back to 1px, then lit from the top-left. */
function scale2x(g){
  const h=g.length,w=g[0].length,o=Array.from({length:h*2},()=>Array(w*2).fill('.'));
  const at=(y,x)=>(y>=0&&y<h&&x>=0&&x<w)?g[y][x]:'.';
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
    const P=g[y][x],A=at(y-1,x),B=at(y,x+1),C=at(y,x-1),D=at(y+1,x);
    o[2*y][2*x]=(C===A&&C!==D&&A!==B)?A:P;o[2*y][2*x+1]=(A===B&&A!==C&&B!==D)?B:P;
    o[2*y+1][2*x]=(D===C&&D!==B&&C!==A)?C:P;o[2*y+1][2*x+1]=(B===D&&B!==A&&D!==C)?D:P;
  }
  const n=o.length,m=o[0].length,t=o.map(r=>r.slice());
  for(let y=0;y<n;y++)for(let x=0;x<m;x++){
    if(o[y][x]!=='k')continue;
    const ns=[[y-1,x],[y+1,x],[y,x-1],[y,x+1]].map(([a,b])=>(a>=0&&a<n&&b>=0&&b<m)?o[a][b]:'.');
    if(ns.includes('.')&&!ns.some(c=>c!=='.'&&c!=='k'))t[y][x]='.';
  }
  return t;
}
function spriteURL(key,over){
  const ck=key+'|'+JSON.stringify(over||{});
  if(ck in IMG)return IMG[ck];
  try{
    const d=SPRITES[key];let g=d.r.map(r=>[...r]);const big=g.length===16;if(big)g=scale2x(g);
    const n=g.length,c=document.createElement('canvas');c.width=n;c.height=n;const x=c.getContext('2d');
    const p=Object.assign({k:'#1a1a2e',w:'#f8f8f8'},d.p,over||{}),edge=ch=>ch==='.'||ch==='k';
    for(let y=0;y<n;y++)for(let i=0;i<n;i++){const ch=g[y][i];if(ch==='.')continue;let col=p[ch];
      if(big&&ch!=='k'){const dn=y<n-1?g[y+1][i]:'.',upc=y>0?g[y-1][i]:'.',lf=i>0?g[y][i-1]:'.';
        if(edge(dn))col=hexAdj(col,-.14);else if(edge(upc)||edge(lf))col=hexAdj(col,.12);}
      x.fillStyle=col;x.fillRect(i,y,1,1);}
    IMG[ck]=c.toDataURL();
  }catch(e){IMG[ck]='';}
  return IMG[ck];
}
/* Hero art: the Runaway's portrait plus 6-frame animation strips for the Cutpurse and Ashbound.
   Customization recolors by hue band so the same looks apply to every piece of hero art. */
const ART={
  runaway:{sets:{base:{spin:{src:'art/heroes/knight/spin.png',n:8},fire:{src:'art/heroes/knight/fire.png',n:17},eye:{src:'art/heroes/knight/eye.png',n:17},hurt:{src:'art/heroes/knight/hurt.png',n:9},idle:{src:'art/heroes/knight/idle.png',n:9},yell:{src:'art/heroes/knight/yell.png',n:9},heal:{src:'art/heroes/knight/heal.png',n:17},win:{src:'art/heroes/knight/win.png',n:13},atk:{src:'art/heroes/knight/atk.png',n:13},thorn:{src:'art/heroes/knight/thorn.png',n:17},breathe:{src:'art/heroes/knight/breathe.png',n:5},guard:{src:'art/heroes/knight/guard.png',n:9},dead:{src:'art/heroes/knight/dead.png',n:6}}},get anims(){return this.sets[weaponLook('runaway')]||this.sets.base;},src:'',frames:9,w:128,h:128,pix:1,cx:.48,rw:96,sw:192,
    cls:(h,s,l)=>(h>=245&&h<=295&&s>.08&&s<.4&&l>.7)?'hair':(h>=222&&h<=255&&s>.25&&l>.1&&l<.45)?'outfit':(h>=12&&h<=35&&s>.3&&l>.75)?'skin':null},
  cutpurse:{anims:{spin:{src:'art/heroes/rogue/spin.png',n:8},ultdef:{src:'art/heroes/rogue/ultdef.png',n:17},atk:{src:'art/heroes/rogue/atk.png',n:9},thorn:{src:'art/heroes/rogue/thorn.png',n:13},ultatk:{src:'art/heroes/rogue/ultatk.png',n:17},fire:{src:'art/heroes/rogue/fire.png',n:9},guard:{src:'art/heroes/rogue/guard.png',n:9},idle:{src:'art/heroes/rogue/idle.png',n:5},eye:{src:'art/heroes/rogue/eye.png',n:13},hurt:{src:'art/heroes/rogue/hurt.png',n:9},heal:{src:'art/heroes/rogue/heal.png',n:9},win:{src:'art/heroes/rogue/win.png',n:13},dead:{src:'art/heroes/rogue/dead.png',n:13}},src:'',frames:9,w:128,h:128,pix:1,cx:.48,rw:96,sw:192,
    cls:()=>null},
  ashbound:{src:'art/heroes/ashbound/portrait.png',frames:6,w:51,h:47,maskRef:{hair:.75,skin:.85,outfit:.32},
    cls:(h,s,l)=>((h>=300||h<5)&&s>.35&&l>.55&&l<.9)?'hair':(h>=250&&h<=285&&s>.3&&l>.28&&l<.68)?'outfit':(h>=12&&h<=35&&s>.25&&l>.72)?'skin':null},
};
/* A hero can have a full set of strips per weapon form: art/heroes/knight/<form>/<animation>.png. Forms without a set use the base art. */
const SET_FRAMES={idle:8,breathe:8,spin:8,atk:13,guard:7,hurt:7,yell:9,win:12,dead:6,fire:15,thorn:15,eye:15,heal:15};
const WEAPON_SETS={runaway:{blade:['rusted-blade','knights-sword','oathkeeper','dawnbreaker'],shield:['iron-broadsword','wardens-broadsword','truthteller','the-last-bastion'],
  spear:['rapier','duelists-rapier','seventh-cloud','sky-piercer']}};   // weapon line -> folder for each form, in order (missing forms use the base art)
for(const f of Object.values(WEAPON_SETS.runaway).flat()){const o=ART.runaway.sets[f]={};for(const a in SET_FRAMES)o[a]={src:`art/heroes/knight/${f}/${a}.png`,n:SET_FRAMES[a]};}
/* The set to show: the weapon a run started with, or the equipped one on the menu screens. */
function weaponLook(k){
  const inRun=run&&run.hero===k&&!['home','board','custom','arms','pact'].includes(S.screen),id=inRun?run.weapon:curWeapon(k).id;
  return ((WEAPON_SETS[k]||{})[id]||[])[inRun?run.wtier:tierOf(wxp(k,id))]||'base';
}
/* Which pixels are hair and skin, per set (made by tools/color_mask.py): one row per animation.
   255 = hair, 64 = skin, 32 = cloth in an odd shade, 128 = never recolored (outlines, eyes), 0 = the outfit color may apply.
   Her cloth, sword and slash trail share shades with her hair and skin, so shade alone can't tell them apart. */
const MASK_ROWS=['idle','breathe','spin','atk','guard','hurt','yell','win','dead','fire','thorn','eye','heal'];
for(const f in ART.runaway.sets)ART.runaway.sets[f].idle.mask=`art/heroes/knight/${f==='base'?'':f+'/'}color-mask.png`;
const MASK_REF={hair:.84,skin:.87,outfit:.28};   // lightness of her main hair and skin shades: these become the chosen color, the rest shade around them
const KNIGHT_CHIBI='art/heroes/knight/chibi.png';
const artImg={};
function rgb2hsl(r,g,b){r/=255;g/=255;b/=255;const mx=Math.max(r,g,b),mn=Math.min(r,g,b);let h=0,s=0,l=(mx+mn)/2;
  if(mx!==mn){const d=mx-mn;s=l>.5?d/(2-mx-mn):d/(mx+mn);h=mx===r?(g-b)/d+(g<b?6:0):mx===g?(b-r)/d+2:(r-g)/d+4;h*=60;}return [h,s,l];}
function hsl2rgb(h,s,l){h/=360;if(s===0){const v=Math.round(l*255);return [v,v,v];}
  const q=l<.5?l*(1+s):l+s-l*s,p=2*l-q,f=t=>{if(t<0)t+=1;if(t>1)t-=1;return t<1/6?p+(q-p)*6*t:t<1/2?q:t<2/3?p+(q-p)*(2/3-t)*6:p;};
  return [f(h+1/3),f(h),f(h-1/3)].map(v=>Math.round(v*255));}
function hexHsl(hex){return rgb2hsl(parseInt(hex.slice(1,3),16),parseInt(hex.slice(3,5),16),parseInt(hex.slice(5,7),16));}
function artURL(k,look,an){
  const A0=ART[k],set=A0.anims,A=set?{src:(set[an||'idle']||set.idle).src,mask:set.idle.mask}:A0;
  return tint(k,look,A.src,A.mask,set&&-A0.h*MASK_ROWS.indexOf(set[an]?an:'idle'),()=>set?document.querySelectorAll(`[data-hk="${k}"]`):null);
}
/* A picture in the hero's chosen colors. my = where its row starts in the mask; users = the elements showing it now (null: redraw the screen). */
function tint(k,look,src,maskSrc,my,users){
  const ik=k+'|'+src;look=look||{};
  if(!Object.keys(look).length)return src;
  const key='art|'+ik+'|'+JSON.stringify(look),ref0=ART[k].maskRef||MASK_REF;
  if(key in IMG)return IMG[key];
  if(!artImg[ik]){try{const im=new Image(),mk=maskSrc?new Image():null;let wait=mk?2:1;artImg[ik]={im,mk,ready:false};const loaded=()=>{if(--wait)return;artImg[ik].ready=true;const L=users();if(!L)return render();
    /* Recolor strips in place: a full redraw here would cut the running animation short. */
    L.forEach(e=>{if(e.style.backgroundImage.includes(src))e.style.backgroundImage=`url(${tint(k,look,src,maskSrc,my,users)})`;});};im.onload=loaded;if(mk){mk.onload=loaded;mk.src=maskSrc;}im.src=src;}catch(e){}return src;}
  if(!artImg[ik].ready)return src;
  try{
    const im=artImg[ik].im,c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);
    const d=x.getImageData(0,0,c.width,c.height),a=d.data,tgt={};
    if(look.hair!=null)tgt.hair=hexHsl(LOOKS.hair[look.hair]);
    if(look.outfit!=null)tgt.outfit=hexHsl(LOOKS.outfit[look.outfit]);
    if(look.skin!=null)tgt.skin=hexHsl(LOOKS.skin[look.skin]);
    let mask=null;
    if(artImg[ik].mk){x.clearRect(0,0,c.width,c.height);x.drawImage(artImg[ik].mk,0,my||0);mask=x.getImageData(0,0,c.width,c.height).data;}
    const cls=new Array(a.length/4),sum={},cnt={};
    for(let i=0;i<a.length;i+=4){if(a[i+3]<20)continue;const [h,s,l]=rgb2hsl(a[i],a[i+1],a[i+2]);let q=ART[k].cls(h,s,l);
      if(mask)q=mask[i]>200?'hair':mask[i]>100?null:mask[i]>40?'skin':mask[i]>20||q==='outfit'?'outfit':null;
      if(q&&tgt[q]){cls[i/4]=[q,l,h];sum[q]=(sum[q]||0)+l;cnt[q]=(cnt[q]||0)+1;}}
    for(let i=0;i<a.length;i+=4){const q=cls[i/4];if(!q)continue;const T=tgt[q[0]],ref=sum[q[0]]/cnt[q[0]];
      let nl=q[1]+(T[2]-ref)*.9;
      const mr=mask&&ref0[q[0]];if(mr){const mid=mr+(T[2]-mr)*.9;nl=q[1]<mr?mid*Math.pow(q[1]/mr,1.3):mid+(q[1]-mr)*.9;}   // shadows scale, so dark colors keep their strands
      nl=Math.max(0,Math.min(1,nl));const pale=mask&&q[0]!=='skin'&&T[2]>.85&&q[1]<mr;   // near-white hair and cloth get soft shadows, not neon ones
      const blush=mask&&q[0]==='skin'?Math.max(-5,Math.min(0,(q[2]>180?q[2]-360:q[2])-24)):0;   // cheeks stay a little rosier than the rest
      const [r,g,b]=hsl2rgb((T[0]+blush+360)%360,Math.max(pale?Math.min(T[1],.3):mask&&q[0]==='skin'?T[1]*Math.min(1,Math.pow(q[1]/ref0.skin,2.5)):T[1],.05),nl);a[i]=r;a[i+1]=g;a[i+2]=b;}
    x.putImageData(d,0,0);IMG[key]=c.toDataURL();return IMG[key];
  }catch(e){return src;}
}
function stripHTML(k,cls,extra,an){const A=ART[k];if(A.anims){const a2=A.anims[an]?an:'idle',n=A.anims[a2].n;return `<div data-hk="${k}" class="strip n${n} anim-${a2} ${cls||''}" style="background-size:${n*100}% 100%;aspect-ratio:${A.w}/${A.h};background-image:url(${artURL(k,hs(k).look,a2)});image-rendering:${A.pix?'pixelated':'auto'};${A.pix?heroAnimCSS(a2,n):''}${extra||''}" role="img" aria-label="${HEROES[k].n}"></div>`;}return `<div class="strip f${A.frames} ${cls||''}" style="background-size:${A.frames*100}% 100%;aspect-ratio:${A.w}/${A.h};background-image:url(${artURL(k,hs(k).look)});${extra||''}" role="img" aria-label="${HEROES[k].n}"></div>`;}
function esc(t){return String(t).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);}
function heroName(k){const n=(hs(k).name||'').trim();return n?esc(n)+' the '+HEROES[k].n.replace('The ',''):HEROES[k].n;}
/* Hero animation timing: ms per frame; looping states keep playing, one-shots hand back to idle. */
const HANIM_MS={ultatk:70,ultdef:70,sing:80,taunt:80,smash:70,summon:80,idle:130,breathe:170,spin:170,win:110,atk:70,fire:70,eye:75,thorn:70,heal:75,yell:80,guard:80,hurt:70,dead:220};
const HANIM_LOOP={idle:1,breathe:1,spin:1,win:1};
function heroAnimCSS(a,n){const d=((HANIM_MS[a]||90)*n/1000).toFixed(2);return `animation:run${n} ${d}s steps(1,end) ${HANIM_LOOP[a]?'infinite':(a==='dead'?'forwards':'')};`;}
function heroRest(k){return run&&run.fight&&run.hero===k&&run.hp<=run.max*.3&&ART[k].anims.breathe?'breathe':'idle';}
/* Which animation a card plays, by what the card does. */
function heroAnimFor(c,dealt){
  if(c.ult)return (c.dmg||c.fin||c.bs)?'ultatk':'ultdef';
  if(c.heal||c.steal)return 'heal';
  if(c.burn||c.fan||c.stoke||c.forge)return 'fire';
  if(c.weak||c.exp)return 'eye';
  if(c.thorns||c.tb||c.grow||c.hedge||c.vines||c.iron)return 'thorn';
  if(dealt>0||c.dmg||c.fin||c.bs||c.slam!=null||c.ifa)return 'atk';
  if(c.str||c.extra||c.focus)return 'yell';
  if(c.blk)return 'guard';
  return 'yell';
}
function pixStyle(k){return ART[k].pix?'image-rendering:pixelated;image-rendering:crisp-edges;':'';}
function portrait(k,cls){if(ART[k].anims)return stripHTML(k,cls,'','idle');return ART[k].frames>1?stripHTML(k,cls):`<img class="chibi ${cls||''}" src="${artURL(k,hs(k).look)}" alt="" style="${pixStyle(k)}">`;}
function battleHero(k,anim){if(ART[k].anims)return stripHTML(k,'',ART[k].pix?'position:absolute;left:-6px;bottom:-8px;width:128px':'position:absolute;left:-10px;bottom:-4px;width:170px',S.heroAnim||(S.flash?'hurt':heroRest(k)));return ART[k].frames>1?stripHTML(k,anim?'atk':'',ART[k].pix?`position:absolute;left:0;bottom:-2px;width:${ART[k].w*ART[k].pix}px`:'position:absolute;left:4px;bottom:-2px;width:94%'):`<img class="chibi" src="${artURL(k,hs(k).look)}" alt="${HEROES[k].n}" style="position:absolute;left:10px;bottom:0;height:${ART[k].pix?'99px':'92%'};width:auto;${pixStyle(k)}">`;}
/* Lexi's icons (tools/icons.py), in three fixed sizes so their pixels are never stretched: 18, 36 and 66. Icons not listed here
   still use the old 8x8 drawings. */
const ICONART={};
for(const n of ['flame','eye','sela','rose','anvil','attack','shield','heal','feather','target','skull','curse','multi','card'])ICONART[n]={18:`art/icons/${n}-18.png`,30:`art/icons/${n}-30.png`,36:`art/icons/${n}-36.png`,72:`art/icons/${n}.png`};
/* doors and statuses only, never on a card */
for(const n of ['weak','door','well','purge','key','shop'])ICONART[n]={18:`art/icons/${n}-18.png`,36:`art/icons/${n}-36.png`};
ICONART.heart={18:'art/icons/heart-18.png',36:'art/icons/heart-36.png'};ICONART.ember=ICONART.flame;
function px(key,cls,alt,over){return `<img class="px-img ${cls||''}" src="${spriteURL(key,over)}" alt="${alt||''}" ${alt?'':'aria-hidden="true"'}>`;}
function heroPx(k,cls,alt){return px(k,cls,alt,lookPal(k,hs(k).look));}
/* Scene backdrops: drawn once at 128x80, two frames for torch flicker and water. */
/* Fight backgrounds, one per floor: a still picture plus a 4-frame strip of only the moving pixels (tools/backgrounds.py). */
const BGS=[null,...[1,2,3,4].map(n=>({src:`art/backgrounds/floor${n}.png`,fx:`art/backgrounds/floor${n}-fx.png`}))];
function bgHTML(layer){const b=BGS[layer];return `<img class="bg" src="${b.src}" alt=""><i class="bgfx f${layer}" style="background-image:url(${b.fx})"></i>`;}
