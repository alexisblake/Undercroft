/* Dialogue: a scene plays in the information box, with the speaker's portrait. Tap to finish a line, tap again for the next. */
"use strict";
let talkTimer=0;
/* Scenes are the Knight's story, and each plays once per save. k: the hero in the run, or the picked one outside the dungeon. */
function sceneDue(id,k=run.hero){return k==='runaway'&&!(meta.scenes||{})[id];}
/* The scene of this monster at this moment (start, half, end), or nothing if there is none or it has been seen. */
function fightScene(m,when){const id=(FIGHT_SCENES[m]||{})[when];return id&&sceneDue(id)?id:'';}
/* Some bosses talk once they are down to half their health: after the blow has played, before anyone acts again. */
function halfTalk(){
  const f=run.fight,m=f.m;if(m.hp<=0||m.hp>m.max/2||!fightScene(m.id,'half'))return;
  S.lock=1;setTimeout(()=>{S.lock=0;if(run.fight===f&&S.screen==='fight'&&!S.dlg)talk(fightScene(m.id,'half'));},1200);
}
/* After a defeat: the scene the quest master has for it, 'again' (his everyday line) if none is left, or nothing once the story has ended. */
function deathScene(layer,mon){
  if(!sceneDue('kingEnd'))return '';
  const seen=meta.scenes||{},due=id=>id&&sceneDue(id),late=seen.died4||seen.diedPrince;let by=DEATH_SCENES.by[mon],on=DEATH_SCENES.on[layer];
  if(by==='diedSaint'||by==='diedUnveiled')by=seen.diedSaint||seen.diedUnveiled?'':seen.unveiled?'diedUnveiled':by;
  if(due(by))return by;
  if(on==='died3'&&late||on==='died4'&&seen.diedPrince)on='';      // by then they have already talked about what comes later
  return due(on)?on:layer===4&&due('diedShaman')?'diedShaman':'again';
}
/* Saved as meta.fell until he has said it. His everyday line never pushes out a scene still waiting. */
function fallen(){const id=deathScene(run.layer,run.fight&&run.fight.m.id);if(id!=='again'||!meta.fell)meta.fell=id;}
/* She comes into the pub: he speaks up by himself if he has a scene. His everyday line waits until she talks to him. */
function pubTalk(){if(S.screen==='home'&&!S.dlg&&picked()==='runaway'&&meta.fell&&meta.fell!=='again')talk(meta.fell);}
/* What the quest master says first when she talks to him. */
function masterTalk(){if(sceneDue('quest',picked()))talk('quest');else if(picked()==='runaway'&&meta.fell)talk(meta.fell);}
/* She comes into the smithy. */
function smithTalk(){
  const k=picked();if(k!=='runaway')return;
  if(sceneDue('godfrey',k))return talk('godfrey');
  if(!Object.values(hs(k).forms).some(t=>t>0))return talk(SMITH_SCENES.before);
  S.smithLine=S.smithLine?rnd(SMITH_SCENES.after.filter(x=>x!==S.smithLine)):SMITH_SCENES.after[0];talk(S.smithLine);
}
function talk(id,then){S.dlg={id,i:0,shown:0,then};document.body.classList.add('talking');renderDock();drawTalk();typeOn();}
/* During a moment without words the last line stays in the box. */
function talkLine(){
  const L=SCENES[S.dlg.id];let i=S.dlg.i;while(!Array.isArray(L[i]))i--;
  const [who,t,face]=L[i],x=t.replace('{class}',HEROES[S.screen==='fight'?run.hero:picked()].n.replace('The ','').toLowerCase());return {who,x,face:PORTRAIT[who+'-'+face]||PORTRAIT[who],name:who==='miku'&&(hs('runaway').name||'').trim()||SPEAKER[who].n,shout:/[A-Z]{4}/.test(x)&&x===x.toUpperCase()};
}
function drawTalk(){
  const old=document.querySelector('.arena + .tbox, .pub > .tbox'),pub=old&&old.parentNode.matches('.pub');if(!old||!S.dlg)return;
  const L=talkLine(),b=document.createElement('button');
  b.className=`tbox talk ${pub?'pubbox ':''}${SPEAKER[L.who].side}${L.shout?' shout':''}`;b.dataset.act='talk';b.setAttribute('aria-label',L.name+': '+L.x);
  b.innerHTML=`<span class="face" style="background-image:url(${L.face}),url(${PORTRAIT.bg})"></span><span class="say" aria-hidden="true"><b>${esc(L.name)}</b><span><span class="said"></span><span class="unsaid"></span></span></span><i class="more" aria-hidden="true"></i>`;
  old.replaceWith(b);b.focus({preventScroll:true});showTalk();setStage();
  if(pub&&SCENES[S.dlg.id].length>1&&!document.querySelector('.pubskip'))b.insertAdjacentHTML('beforebegin','<button class="btn ghost pubskip" data-act="tskip">Skip</button>');
}
/* The rest of the line is already there, only invisible, so words never jump to the next row while typing. */
function showTalk(){
  const b=document.querySelector('.tbox.talk'),x=talkLine().x,n=S.dlg.shown;if(!b)return;
  b.querySelector('.said').textContent=x.slice(0,n);b.querySelector('.unsaid').textContent=x.slice(n);b.classList.toggle('done',n>=x.length);
}
function typeOn(){
  clearTimeout(talkTimer);const d=S.dlg;if(!d)return;const x=talkLine().x;
  if(matchMedia('(prefers-reduced-motion:reduce)').matches)d.shown=x.length;
  showTalk();if(d.shown>=x.length)return;
  talkTimer=setTimeout(()=>{if(S.dlg!==d)return;d.shown++;typeOn();},x[d.shown-1]==='.'?130:28);
}
function nextTalk(){
  const d=S.dlg,L=SCENES[d.id],full=talkLine().x.length;
  if(d.shown<full){d.shown=full;typeOn();return;}
  if(++d.i>=L.length)return endTalk();
  if(!Array.isArray(L[d.i])){         // it goes on by itself, or with a tap
    clearTimeout(talkTimer);document.querySelector('.tbox.talk').classList.remove('done');setStage();
    talkTimer=setTimeout(()=>{if(S.dlg===d)nextTalk();},L[d.i].ms);return;
  }
  d.shown=0;drawTalk();typeOn();
}
/* ---------- What happens in the scenery while they talk. Every cue builds its whole picture, so a redraw can start from any of them. ---------- */
/* Someone else, or another pose, in the monster's place. */
function guest(a,id,art){
  const old=a.querySelector('.guest');if(old)return old;
  const E=EANIM[id];a.classList.add('staged');
  a.querySelector('.fig.foe').insertAdjacentHTML('afterend',`<div class="fig foe guest" style="width:${eanimWidth(id)}px;bottom:calc(6% - ${E.drop||0}px)"><i class="shadow" style="left:${Math.round(E.pad+(E.w-E.pad)*.12)}px;bottom:${E.feet-4}px"></i><div class="figin">${art||eanimHTML(id,'idle')}</div></div>`);
  return a.querySelector('.guest');
}
function fireworks(a,who){        // he is gone in a puff, and the sky says LOSER
  a.classList.add('alone');who.classList.add('leaves');who.insertAdjacentHTML('beforeend',`<i class="poof" style="background-image:url(${STORY.poof})"></i>`);
  a.insertAdjacentHTML('beforeend',`<i class="loser" role="img" aria-label="Fireworks spell LOSER" style="background-image:url(${STORY.loser})"></i>`);
}
const CUES={
  shadow(a){a.classList.add('alone');guest(a,'bloom').classList.add('dark');},
  reveal(a){a.classList.add('alone');guest(a,'bloom').classList.remove('dark');},
  loser(a){
    a.classList.add('alone');const g=guest(a,'bloom');g.querySelector('.figin').innerHTML=eanimHTML('bloom','smash');g.classList.remove('dark');fireworks(a,g);
  },
  again(a){fireworks(a,a.querySelector('.fig.foe'));},       // after his defeat: from where he fell
  hold(a){guest(a,'king',`<img src="${STORY.hold}" width="${EANIM.king.w}" height="${EANIM.king.h}" alt="The Fae Prince holds up the amulet" style="display:block;image-rendering:pixelated">`);},
  toss(a){a.insertAdjacentHTML('beforeend',`<i class="amulet" role="img" aria-label="The Duke\u2019s amulet" style="background-image:url(${STORY.amulet})"></i>`);}
};
function setStage(){
  const a=document.querySelector('.arena'),L=SCENES[S.dlg.id];let cue='';for(let i=0;i<=S.dlg.i;i++)cue=(Array.isArray(L[i])?L[i][3]:L[i].cue)||cue;
  if(a&&cue&&a.dataset.cue!==cue){a.dataset.cue=cue;CUES[cue](a);}
}
function endTalk(){
  const d=S.dlg;stopTalk();
  meta.scenes=Object.assign({},meta.scenes,{[d.id]:1});if(meta.fell===d.id)meta.fell='';save();
  if(d.then)d.then();else render();
}
function stopTalk(){clearTimeout(talkTimer);S.dlg=null;document.body.classList.remove('talking');}
