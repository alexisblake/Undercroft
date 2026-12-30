/* The pub: the home screen. One long room that slides left and right behind a phone screen (art and positions: tools/pub.py). */
"use strict";
const PUB={room:'art/pub/pub.png',table:'art/pub/table.png',fire:'art/pub/fire.png',master:'art/pub/people/questmaster.png',heroes:{}};
for(const [k,n,mask] of [['runaway','knight',1],['cutpurse','rogue',0],['ashbound','mage',1]]){const f=p=>Object.assign({src:`art/pub/people/${n}-${p}.png`},mask?{mask:`art/pub/people/${n}-${p}-mask.png`}:{});PUB.heroes[k]={standing:f('standing'),seated:f('seated')};}
/* Inside each 192px canvas: the middle, the row under the feet, and the row where the table cuts a seated hero. */
const PUBAT={runaway:[89,180,120],cutpurse:[92,179,124],ashbound:[99,183,122]};
function pubHero(k,pose,x,base,flip){   // base: the floor under the feet, or the table's back edge
  const p=PUB.heroes[k][pose],[mid,feet,cut]=PUBAT[k],y=base+1-(pose==='seated'?cut:feet),shut=!unlocked(k),url=shut?p.src:tint(k,hs(k).look,p.src,p.mask,0,()=>document.querySelectorAll('.pub .who'));
  const label=shut?`${HEROES[k].n}, locked`:pose==='seated'?`Play as ${heroName(k)}`:`${heroName(k)}, picked. More about this hero`;
  return `${pose==='standing'?`<i class="shade" style="left:${x-38}px;top:${base-6}px"></i>`:''}<i class="who ${pose} ${k}${shut?' shut':''}${flip?' flip':''}" style="left:${x-(flip?192-mid:mid)}px;top:${y}px;background-image:url(${url})"></i>
    <button class="spot" style="left:${x-46}px;top:${pose==='seated'?y+18:y+20}px;width:92px;height:${pose==='seated'?104:160}px" data-act="${pose==='seated'?'pick:'+k:'more'}" aria-label="${label}"></button>`;
}
function pubBox(k){
  const H=HEROES[k],h=hs(k);
  if(S.locked&&!unlocked(S.locked)){const L=HEROES[S.locked];return `<b>${L.n}</b><div>${L.blurb}</div><div class="muted">Unlocks at Renown ${L.renown}. You have ${renown()}.</div>`;}
  if(S.ask)return `<b>Down to the dungeon?</b><div class="one">${heroName(k)} goes with the ${weaponName(k)}.</div><div class="row"><button class="btn" data-act="${heatOpen()?'pact':'start'}:${k}">Descend</button><button class="btn ghost" data-act="stay">Not yet</button></div>`;
  const top=`<div class="line"><b>${heroName(k)}</b><span class="bar" role="img" aria-label="${h.xp} of ${need(h.level)} XP"><i style="width:${h.xp/need(h.level)*100}%"></i></span><span>Lv${h.level}</span></div>`;
  if(S.more)return `${top}<div>${perkLine(k)?'Upgrades: '+perkLine(k)+'.':'No upgrades yet.'}</div><div class="muted">${h.xp}/${need(h.level)} XP. Runs ${h.runs}, wins ${h.wins}, deepest ${h.best}.${heatOpen()?` Best Heat ${h.heatBest||0}.`:''}</div>`;
  return `${top}<div>${H.blurb}</div><div class="muted">${heroMaxHP(k)} HP. ${weaponName(k)}.</div>`;
}
function pub(){
  const k=picked(),[a,b]=Object.keys(HEROES).filter(x=>x!==k);
  const spot=(act,x,y,w,h,label)=>`<button class="spot" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px" data-act="${act}" aria-label="${label}"></button>`;
  const tag=(x,y,t)=>`<span class="tag" style="left:${x}px;top:${y}px" aria-hidden="true">${t}</span>`;
  return `<div class="pub"><h1>Undercroft</h1><div class="view" id="pubview"><div class="room" style="background-image:url(${PUB.room})">
    <i class="fire" style="background-image:url(${PUB.fire})"></i>
    ${pubHero(a,'seated',82,500)}${pubHero(b,'seated',212,500,1)}
    <img class="table" src="${PUB.table}" alt="">
    ${pubHero(k,'standing',440,446)}
    <i class="shade" style="left:544px;top:432px"></i><i class="who standing master" style="left:481px;top:259px;background-image:url(${PUB.master})"></i><i class="hint" aria-hidden="true"></i>
    ${spot('arms:'+k,0,146,46,160,'Weapons')}${spot('arms:'+k,91,146,34,160,'Weapons')}${spot('cust:'+k,46,172,45,100,'Style')}
    ${spot('board',178,172,164,118,'Notice board: news, rules, cards and monsters')}
    ${spot('ask',636,172,132,224,'Door to the dungeon')}${spot('ask',536,266,92,166,'Quest master')}
    ${tag(4,304,'Weapons')}${tag(70,270,'Style')}${tag(260,288,'Notices')}
  </div></div>
  <button class="slide l" data-act="slide:-1" aria-label="Look left"></button><button class="slide r" data-act="slide:1" aria-label="Look right"></button>
  <div class="tbox pubbox" role="status"><div class="lines">${pubBox(k)}</div></div></div>`;
}
/* After every redraw: keep the view where it was. It opens at the hearth, the right end. */
function pubReady(){
  const v=document.getElementById('pubview'),ends=()=>{S.pubX=v.scrollLeft;const max=v.scrollWidth-v.clientWidth;v.parentNode.classList.toggle('atl',S.pubX<8);v.parentNode.classList.toggle('atr',S.pubX>max-8);};
  v.scrollLeft=S.pubX==null?9999:S.pubX;ends();v.addEventListener('scroll',ends,{passive:true});
}
function pubSlide(d){const v=document.getElementById('pubview');v.scrollTo({left:d<0?0:v.scrollWidth,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'});}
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
