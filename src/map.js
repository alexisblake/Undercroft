/* The map: where the pub's door leads. Places: src/data/places.js, pictures: tools/map.py. */
"use strict";
const MAPART={map:'art/map/map.png',pub:'art/map/pin-pub.png',smithy:'art/map/pin-smithy.png',dungeon:'art/map/pin-dungeon.png',locked:'art/map/pin-locked.png'};
const LIVE=PLACES.find(p=>p.kind==='dungeon'&&!p.locked).id;     // selected whenever the map opens
const bestHeat=()=>Math.max(0,...Object.keys(HEROES).map(k=>hs(k).heatBest||0));
function openMap(){S.screen='map';S.place=LIVE;S.news=null;render();}
/* A tap on a pin: the pub and the smithy open at once, a dungeon shows what is known about it. */
function goPlace(id){
  const p=PLACES.find(x=>x.id===id);if(!p)return;
  if(p.kind==='pub'){S.screen='home';S.ask=S.more=S.locked=0;S.cast=null;S.pubX=null;}
  else if(p.kind==='smithy')S.screen='smithy';
  else S.place=id;
  render();if(S.screen==='smithy'&&sceneDue('godfrey',picked()))talk('godfrey');
}
function mapBox(){
  const p=PLACES.find(x=>x.id===S.place),k=picked(),back='<button class="btn ghost" data-act="go:pub">Back to the pub</button>';
  if(p.locked)return `<b>Locked</b><div>This place is not open yet.</div><div class="row">${back}</div>`;
  return `<div class="line"><b>${p.n}</b>${heatOpen()?`<span>Best Heat ${bestHeat()}</span>`:''}</div><div class="one">Deepest: ${LAYERS[Math.min(4,meta.depth)].n}. Amulets won: ${meta.clears||0}.</div>
    <div class="row"><button class="btn" data-act="${heatOpen()?'pact':'start'}:${k}">Descend</button>${back}</div>`;
}
function mapV(){
  return `<div class="pub mapv"><div class="sheet" style="background-image:url(${MAPART.map})">
    ${PLACES.map(p=>`<button class="pin${S.place===p.id?' on':''}" style="left:${p.x-36}px;top:${p.y-36}px;background-image:url(${MAPART[p.locked?'locked':p.kind]})" data-act="go:${p.id}" aria-label="${p.locked?'Locked place':p.n}"${p.kind==='dungeon'?` aria-pressed="${S.place===p.id}"`:''}></button>${p.tag?`<span class="tag" style="left:${p.x}px;top:${p.y+33}px" aria-hidden="true">${p.tag}</span>`:''}`).join('')}
  </div><div class="tbox pubbox" role="status"><div class="lines">${mapBox()}</div></div></div>`;
}
