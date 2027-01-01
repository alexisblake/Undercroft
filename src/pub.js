/* The pub: the home screen. One long room that slides left and right behind a phone screen (art and positions: tools/pub.py). */
"use strict";
const MOVERS=['knight','rogue','mage'];   // who has walk and rise strips; anyone else would jump from place to place
const PUB={room:'art/pub/pub.png',table:'art/pub/table.png',fire:'art/pub/fire.png',master:'art/pub/people/questmaster.png',smith:'art/pub/people/smith.png',heroes:{}};
for(const [k,n] of [['runaway','knight'],['cutpurse','rogue'],['ashbound','mage']]){const f=p=>({src:`art/pub/people/${n}-${p}.png`,mask:`art/pub/people/${n}-${p}-mask.png`});PUB.heroes[k]={standing:f('standing'),seated:f('seated')};if(MOVERS.includes(n))Object.assign(PUB.heroes[k],{walk:f('walk'),rise:f('rise'),behind:f('behind'),away:f('away')});}
/* Inside each 192px canvas: the middle, the row under the feet, and the row where the table cuts a seated hero. */
const PUBAT={runaway:[89,180,120],cutpurse:[92,179,124],ashbound:[99,183,122]},BEHINDAT={runaway:93,cutpurse:96,ashbound:96};      // BEHINDAT: the middle when seen from behind
/* Where everyone is. S.cast: hero -> {pose: seated, rise, sink, walk or standing; seat; x, y (floor under the feet); flip (faces left); back (seen from behind); f (frame); path; then}.
   It outlives redraws, so a walk goes on while the box below changes. */
const HEARTH=[440,446],SEATS=[[82,0],[212,1]],BACK=490,EDGE=500,CORNER=[340,488],PUBDOOR=[688,434],SMITH=[148,424],FLOOR={l:44,r:726,t:424,b:592},SPEED=108,STEP=60,RISE=11,WALK=12,AWAY=10;
const FRAMES={walk:WALK,rise:RISE,away:AWAY,standing:2,behind:2,seated:1};
/* Close to the wall in front of the weapons, the notice board or the door they look at it, with their back to us. */
const looksAt=(x,y)=>y<452&&(x<120||(x>175&&x<345)||x>640)?1:0;
function cast(){
  const k=picked();if(S.cast&&S.cast[k].seat==null)return S.cast;
  S.cast={[k]:{pose:'standing',x:HEARTH[0],y:HEARTH[1],flip:0}};Object.keys(HEROES).filter(x=>x!==k).forEach((x,i)=>{S.cast[x]=sit(i);});return S.cast;
}
const sit=i=>({pose:'seated',seat:i,x:SEATS[i][0],y:BACK,flip:SEATS[i][1]});
const canWalk=k=>!!PUB.heroes[k].walk&&!matchMedia('(prefers-reduced-motion:reduce)').matches;
/* Position and picture of one hero right now. Seated heroes and those getting up are cut off at the table's back edge. */
function pubFrame(k){
  const c=S.cast[k],[side,feet,cut]=PUBAT[k],low=EDGE+1-cut,high=c.y+1-feet,x=Math.round(c.x),up=c.pose==='rise'||c.pose==='sink';
  const back=c.back&&PUB.heroes[k].away,strip=up?'rise':back&&c.pose==='walk'?'away':back&&c.pose==='standing'?'behind':c.pose,i=c.pose==='sink'?RISE-1-c.f:(c.f||0)%FRAMES[strip],behind=strip==='away'||strip==='behind',flip=!behind&&c.flip,mid=behind?BEHINDAT[k]:side,top=Math.round(c.pose==='seated'?low:up?low+(high-low)*Math.min(1,Math.max(0,(i-3)/(RISE-4))):high);
  return {strip,i,x,top,flip,left:x-(flip?192-mid:mid),h:up?Math.min(192,EDGE-top):192,z:c.pose==='seated'||up?EDGE:Math.round(c.y)};
}
function pubHero(k){
  const c=S.cast[k],F=pubFrame(k),shut=!unlocked(k),users=()=>document.querySelectorAll('.pub .who'),url=p=>shut?p.src:tint(k,hs(k).look,p.src,p.mask,0,users),main=k===picked();
  if(canWalk(k))for(const s of ['walk','rise','behind','away'])url(PUB.heroes[k][s]);     // colored ahead of time, so the first step is right
  const label=shut?`${HEROES[k].n}, locked`:main?`${heroName(k)}, picked. More about this hero`:`Play as ${heroName(k)}`,sits=c.pose==='seated';
  return `<i class="shade" data-shade="${k}" style="left:${F.x-38}px;top:${Math.round(c.y)-6}px;z-index:${F.z-1}"${sits||F.strip==='rise'?' hidden':''}></i><i class="who ${F.strip} ${k}${shut?' shut':''}${F.flip?' flip':''}" data-who="${k}" style="left:${F.left}px;top:${F.top}px;height:${F.h}px;z-index:${F.z};${['walk','away','rise'].includes(F.strip)?`background-position-x:${-192*F.i}px;`:''}background-image:url(${url(PUB.heroes[k][F.strip])})"></i>
    <button class="spot" data-spot="${k}" style="left:${F.x-(main?34:46)}px;top:${F.top+(sits?18:20)}px;width:${main?68:92}px;${main||!sits?'z-index:899;':''}height:${sits?104:160}px" data-act="${main?'more':'pick:'+k}" aria-label="${label}"></button>`;
}
/* Walking: SPEED (pixels a second) and STEP (ms a frame) belong together, 6.5px a frame, or her boots slide. Two open areas: the strip along the wall and behind the table, and the floor right of the table; between them the way leads past the table's corner. */
function route(from,to){
  const strip=p=>p[1]<=BACK,right=p=>p[0]>=CORNER[0]-5;
  return (strip(from)&&strip(to))||(right(from)&&right(to))?[to]:[CORNER,to];
}
function spotFor(x,y){       // the nearest place where she can stand
  x=Math.max(FLOOR.l,Math.min(FLOOR.r,x));y=Math.max(FLOOR.t,Math.min(FLOOR.b,y));
  if(x<CORNER[0]&&y>BACK){if(x>300)x=CORNER[0];else y=BACK;}
  if(Math.abs(x-582)<66&&y<500)x=x<582?516:648;       // beside the quest master, not on top of him
  if(Math.abs(x-SMITH[0])<56&&y<476)x=SMITH[0]+(x<SMITH[0]?-56:56);     // nor on top of the smith
  return [x,y];
}
function send(k,to,then){
  const c=cast()[k];if(!canWalk(k)){Object.assign(c,{pose:'standing',x:to[0],y:to[1],back:looksAt(...to),path:null,then:null});then&&then();render();return;}
  if(c.pose==='seated'||c.pose==='sink'){c.f=c.pose==='sink'?RISE-1-c.f:0;c.pose='rise';c.next=[to,then];}
  else if(c.pose==='rise')c.next=[to,then];
  else{c.path=route([c.x,c.y],to);c.then=then;if(c.pose!=='walk'){c.pose='walk';c.f=0;}turn(c);}
  c.t=0;pubRun();
}
function turn(c){            // mostly upward: away from us; otherwise sideways
  const dx=c.path[0][0]-c.x,dy=c.path[0][1]-c.y;if(Math.abs(dx)>1)c.flip=dx<0?1:0;c.back=dy<-1&&-dy>=Math.abs(dx)?1:0;
}
function seat(k,i){
  const c=cast()[k];if(!canWalk(k)){S.cast[k]=sit(i);return;}
  c.seat=i;send(k,[SEATS[i][0],BACK],()=>{Object.assign(c,{pose:'sink',f:0,t:0,flip:SEATS[i][1],path:null});});
}
function pickHero(k){        // the two swap places: she goes to the hearth, the other one takes her chair
  const was=picked(),c=cast(),i=c[k].seat;if(was===k)return;
  c[k].seat=null;meta.hero=k;save();S.follow=1;seat(was,i);send(k,HEARTH);
}
function descend(k){         // off to the door; the next tap skips the way
  const go=()=>{S.leaving=null;S.cast=null;S.pubX=null;startRun(k);};S.ask=0;
  if(!canWalk(k)||k!==picked())return go();
  S.leaving=go;S.follow=1;send(k,PUBDOOR,()=>setTimeout(()=>{if(S.leaving===go)go();},350));render();
}
function pubMove(dt){
  let after=[];
  for(const k in S.cast){
    const c=S.cast[k];if(c.pose!=='walk'&&c.pose!=='rise'&&c.pose!=='sink')continue;
    c.t=(c.t||0)+dt;let steps=0;const step=c.pose==='walk'?STEP:80;while(c.t>=step){c.t-=step;steps++;}
    if(c.pose!=='walk'){
      c.f+=steps;if(c.f<RISE)continue;
      if(c.pose==='sink')S.cast[k]=sit(c.seat);
      else{c.pose='standing';c.f=0;const [to,then]=c.next;c.next=null;send(k,to,then);}
      continue;
    }
    c.f=(c.f+steps)%(WALK*AWAY);let left=SPEED*(c.back?.75:1)*dt/1000;     // away from us the floor is foreshortened
    while(left>0&&c.path.length){const [x,y]=c.path[0],d=Math.hypot(x-c.x,y-c.y);if(d<=left){c.x=x;c.y=y;c.path.shift();left-=d;if(c.path.length)turn(c);}else{c.x+=(x-c.x)*left/d;c.y+=(y-c.y)*left/d;left=0;}}
    if(!c.path.length){c.pose='standing';c.f=0;c.path=null;c.back=looksAt(c.x,c.y);const t=c.then;c.then=null;if(t)after.push(t);}
  }
  after.forEach(t=>t());
}
const pubBusy=()=>Object.values(S.cast||{}).some(c=>c.pose==='walk'||c.pose==='rise'||c.pose==='sink');
function pubRun(){
  if(S.pubOn)return;S.pubOn=1;let last=performance.now();
  const tick=now=>{
    if(S.screen!=='home'||!S.cast||!(pubBusy()||S.follow)){S.pubOn=0;return;}
    const dt=Math.min(60,Math.max(0,now-last)),pose=k=>S.cast[k].pose+pubFrame(k).strip,before={};for(const k in S.cast)before[k]=pose(k);last=now;pubMove(dt);
    if(S.screen!=='home'||!S.cast){S.pubOn=0;return;}
    for(const k in S.cast)before[k]===pose(k)?pubDraw(k):pubRedraw(k);
    if(S.follow&&pubFollow(dt)&&!pubBusy())S.follow=0;
    requestAnimationFrame(tick);
  };requestAnimationFrame(tick);
}
/* Someone stands up, sits down or sets off: swap only that person's picture. The box, the buttons and a swipe in progress are left alone. */
function pubRedraw(k){
  const t=document.createElement('template');t.innerHTML=pubHero(k);
  for(const q of ['shade','who']){const o=document.querySelector(`[data-${q}="${k}"]`);if(o)o.replaceWith(t.content.querySelector(`[data-${q}]`));}
  const b=document.querySelector(`[data-spot="${k}"]`);if(b)b.style.cssText=t.content.querySelector('[data-spot]').style.cssText;
}
/* Now and then one of the heroes at the table gets up, goes somewhere, looks around and comes back to her chair. She keeps her seat meanwhile. */
const STROLLS=[[70,430],[255,428],[395,565],[676,572],[690,440]];      // weapons, notice board, open floor, blue rug, door
const soon=(a,b)=>performance.now()+a+Math.random()*(b-a);
function stroll(){
  if(S.screen!=='home'||S.leaving||!S.cast||document.hidden)return;
  const now=performance.now(),s=S.stroll;
  if(s){
    const c=S.cast[s.k];
    if(c.seat==null||c.pose==='seated'){S.stroll=null;S.strollNext=soon(9000,20000);}       // back again, or picked on the way
    else if(c.pose==='standing'){if(!s.until)s.until=soon(3000,7000);else if(now>s.until){seat(s.k,c.seat);pubRedraw(s.k);}}
    return;
  }
  if(S.strollNext==null)S.strollNext=soon(6000,12000);
  if(now<S.strollNext)return;
  const any=a=>a[Math.floor(Math.random()*a.length)],me=S.cast[picked()],k=any(Object.keys(S.cast).filter(x=>S.cast[x].pose==='seated'&&unlocked(x)&&canWalk(x)));if(!k)return;
  S.stroll={k};send(k,any(STROLLS.filter(p=>Math.hypot(p[0]-me.x,p[1]-me.y)>110)));pubRedraw(k);
}
setInterval(stroll,500);
/* Between redraws only positions change. */
function pubDraw(k){
  const c=S.cast[k],w=document.querySelector(`[data-who="${k}"]`);if(!w||c.pose==='seated'||c.pose==='standing')return;
  const F=pubFrame(k),s=document.querySelector(`[data-shade="${k}"]`).style,b=document.querySelector(`[data-spot="${k}"]`).style;
  w.classList.toggle('flip',!!F.flip);Object.assign(w.style,{left:F.left+'px',top:F.top+'px',height:F.h+'px',zIndex:F.z,backgroundPositionX:-192*F.i+'px'});
  s.left=F.x-38+'px';s.top=Math.round(c.y)-6+'px';s.zIndex=F.z-1;b.left=F.x-(k===picked()?34:46)+'px';b.top=F.top+20+'px';
}
/* The view goes along with the picked hero, until a finger moves it. True once it has caught up. */
function pubFollow(dt){
  const v=document.getElementById('pubview'),max=v.scrollWidth-v.clientWidth;if(max<=0)return 1;
  const to=Math.max(0,Math.min(max,S.cast[picked()].x-v.clientWidth/2)),at=S.camX!=null&&Math.abs(S.camX-v.scrollLeft)<2?S.camX:v.scrollLeft,d=to-at;
  S.camX=Math.abs(d)<.5?to:at+d*Math.min(1,dt/260);v.scrollLeft=S.pubX=S.camX;return S.camX===to;
}
function pubWalkTo(e){       // a tap on the room
  const r=document.querySelector('.pub .room').getBoundingClientRect(),k=picked();
  if(!PUB.heroes[k].walk)return;
  S.follow=1;S.ask=S.more=S.locked=0;send(k,spotFor(e.clientX-r.left,e.clientY-r.top));render();
}
function pubBox(k){
  const H=HEROES[k],h=hs(k);
  if(S.locked&&!unlocked(S.locked)){const L=HEROES[S.locked];return `<b>${L.n}</b><div>${L.blurb}</div><div class="muted">Unlocks at Renown ${L.renown}. You have ${renown()}.</div>`;}
  const go=`<button class="btn" data-act="${heatOpen()?'pact':'start'}:${k}">Descend</button>`,wait=h.pending>0?' <b class="wait">An upgrade is waiting.</b>':'';
  const top=`<div class="line"><b>${heroName(k)}</b><span>Lv${h.level}</span>${emb(h.bank)}</div>`;
  if(S.ask==='master')return `${top}<div class="one">${wait||(canTrain(k)?`Next level: ${trainCost(k)} Embers.`:'Fully trained.')}</div><div class="row">${go}<button class="btn${wait?'':' ghost'}" data-act="train:${k}">Train</button></div>`;
  if(S.ask)return `<b>Down to the dungeon?</b><div class="one">${heroName(k)} goes with the ${noThe(weaponName(k))}.</div><div class="row">${go}<button class="btn ghost" data-act="stay">Not yet</button></div>`;
  if(S.more)return `${top}<div>${perkLine(k)?'Upgrades: '+perkLine(k)+'.':'No upgrades yet.'}</div><div class="muted">Runs ${h.runs}, wins ${h.wins}, deepest ${h.best}.${heatOpen()?` Best Heat ${h.heatBest||0}.`:''}</div>`;
  return `${top}<div>${H.blurb}${wait}</div><div class="muted">${heroMaxHP(k)} HP. ${weaponName(k)}.</div>`;
}
function pub(){
  const k=picked();cast();
  const spot=(act,x,y,w,h,label)=>`<button class="spot" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px" data-act="${act}" aria-label="${label}"></button>`;
  const tag=(x,y,t)=>`<span class="tag" style="left:${x}px;top:${y}px" aria-hidden="true">${t}</span>`;
  return `<div class="pub"><div class="view" id="pubview"><div class="room" data-act="walk" style="background-image:url(${PUB.room})">
    <i class="fire" style="background-image:url(${PUB.fire})"></i>
    <img class="table" src="${PUB.table}" alt="">
    <i class="shade" style="left:544px;top:432px;z-index:437"></i><i class="who standing master" style="z-index:438;left:481px;top:259px;background-image:url(${PUB.master})"></i><i class="hint" aria-hidden="true"></i>
    <i class="shade" style="left:${SMITH[0]-46}px;top:${SMITH[1]-6}px;width:92px;z-index:${SMITH[1]-1}"></i><i class="who standing smith" style="z-index:${SMITH[1]};left:${SMITH[0]-94}px;top:${SMITH[1]+1-180}px;background-image:url(${PUB.smith})"></i>
    ${spot('arms:'+k,0,146,46,160,'Weapons')}${spot('arms:'+k,91,146,34,160,'Weapons')}${spot('cust:'+k,46,172,45,100,'Style')}
    ${spot('board',178,172,164,118,'Notice board: news, rules, cards and monsters')}
    ${spot('smith:'+k,SMITH[0]-36,262,72,138,'Godfrey, the smith')}
    ${spot('ask:door',636,172,132,224,'Door to the dungeon')}${spot('ask:master',536,266,92,166,'Quest master')}
    ${Object.keys(HEROES).filter(x=>x!==k).map(pubHero).join('')}${pubHero(k)}
    ${tag(4,304,'Weapons')}${tag(70,270,'Style')}${tag(260,288,'Notices')}${tag(SMITH[0],244,'Smith')}
  </div></div>
  <button class="slide l" data-act="slide:-1" aria-label="Look left"></button><button class="slide r" data-act="slide:1" aria-label="Look right"></button>
  <div class="tbox pubbox" role="status"><div class="lines">${pubBox(k)}</div></div></div>`;
}
/* After every redraw: keep the view where it was. It opens at the hearth, the right end. */
function pubReady(){
  const v=document.getElementById('pubview'),ends=()=>{S.pubX=v.scrollLeft;const max=v.scrollWidth-v.clientWidth;v.parentNode.classList.toggle('atl',S.pubX<8);v.parentNode.classList.toggle('atr',S.pubX>max-8);};
  v.scrollLeft=S.pubX==null?9999:S.pubX;ends();v.addEventListener('scroll',ends,{passive:true});for(const t of ['pointerdown','wheel'])v.addEventListener(t,()=>{S.follow=0;},{passive:true});if(pubBusy())pubRun();
}
function pubSlide(d){S.follow=0;const v=document.getElementById('pubview');v.scrollTo({left:d<0?0:v.scrollWidth,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'});}
/* The notice board: story and progress, the rules, and everything there is to find. */
function board(){
  const T=S.tab,rn=renown();
  const news=()=>`<div class="story"><p class="px" style="color:var(--pink)">The Duke\u2019s Amulet</p><p>You\u2019re a traveler, passing through a town with a problem. The Duke\u2019s amulet has been stolen and carried down beneath the streets: through the underbelly, the sewers, and the ruins of the old city, all the way to the court of the Fairy King. Only a duel will win it back.</p><p class="muted">Deepest discovered: ${LAYERS[Math.min(4,meta.depth)].n}.${meta.clears?' Amulet recovered '+meta.clears+(meta.clears>1?' times.':' time.'):''}</p></div>
    <div class="box" style="margin-top:12px"><h3>Renown ${rn}</h3><p class="muted">Every level any hero gains adds 1 Renown. Renown unlocks new heroes.</p>${Object.keys(HEROES).filter(k=>!unlocked(k)).map(k=>`<p>${HEROES[k].n} unlocks at Renown ${HEROES[k].renown}.</p>`).join('')}</div>
    <p class="muted" style="margin-top:18px">${S.saveMode==='cloud'?'Progress saves to your Claude account after each run.':'Progress saves in this browser after each run.'} A run abandoned midway is lost.</p>
    <p><button class="btn ghost" data-act="reset">${S.resetArm?'Tap again to erase':'Reset progress'}</button></p>`;
  return `<div class="row" style="justify-content:space-between"><h2>Notice board</h2><button class="btn" data-act="home">Back</button></div>
  <div class="tabs" role="group">${[['news','News'],['rules','Rules'],['cards','Cards and monsters']].map(([t,n])=>`<button data-act="tab:${t}" aria-pressed="${T===t}">${n}</button>`).join('')}</div>
  ${T==='cards'?almanac():T==='rules'?rulesHTML():news()}<p style="margin-top:20px"><button class="btn" data-act="home">Back to the pub</button></p>`;
}
