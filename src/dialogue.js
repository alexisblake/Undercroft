/* Dialogue: a scene plays in the information box, with the speaker's portrait. Tap to finish a line, tap again for the next. */
"use strict";
let talkTimer=0;
/* Scenes are the Knight's story, and each plays once per save. */
function sceneDue(id){return run.hero==='runaway'&&!(meta.scenes||{})[id];}
/* The scene of this monster at this moment (start, half, end), or nothing if there is none or it has been seen. */
function fightScene(m,when){const id=(FIGHT_SCENES[m]||{})[when];return id&&sceneDue(id)?id:'';}
/* Some bosses talk once they are down to half their health: after the blow has played, before anyone acts again. */
function halfTalk(){
  const f=run.fight,m=f.m;if(m.hp<=0||m.hp>m.max/2||!fightScene(m.id,'half'))return;
  S.lock=1;setTimeout(()=>{S.lock=0;if(run.fight===f&&S.screen==='fight'&&!S.dlg)talk(fightScene(m.id,'half'));},1200);
}
function talk(id,then){S.dlg={id,i:0,shown:0,then};document.body.classList.add('talking');renderDock();drawTalk();typeOn();}
function talkLine(){const [who,x,face]=SCENES[S.dlg.id][S.dlg.i];return {who,x,face:PORTRAIT[who+'-'+face]||PORTRAIT[who],name:who==='miku'&&(hs('runaway').name||'').trim()||SPEAKER[who].n,shout:/[A-Z]{4}/.test(x)&&x===x.toUpperCase()};}
function drawTalk(){
  const old=document.querySelector('.arena + .tbox');if(!old||!S.dlg)return;
  const L=talkLine(),b=document.createElement('button');
  b.className=`tbox talk ${SPEAKER[L.who].side}${L.shout?' shout':''}`;b.dataset.act='talk';b.setAttribute('aria-label',L.name+': '+L.x);
  b.innerHTML=`<span class="face" style="background-image:url(${L.face}),url(${PORTRAIT.bg})"></span><span class="say" aria-hidden="true"><b>${esc(L.name)}</b><span><span class="said"></span><span class="unsaid"></span></span></span><i class="more" aria-hidden="true"></i>`;
  old.replaceWith(b);b.focus({preventScroll:true});showTalk();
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
  const d=S.dlg,L=SCENES[d.id];
  if(d.shown<L[d.i][1].length){d.shown=L[d.i][1].length;typeOn();return;}
  if(++d.i>=L.length)return endTalk();
  d.shown=0;drawTalk();typeOn();
}
function endTalk(){
  const d=S.dlg;stopTalk();
  meta.scenes=Object.assign({},meta.scenes,{[d.id]:1});save();
  if(d.then)d.then();else render();
}
function stopTalk(){clearTimeout(talkTimer);S.dlg=null;document.body.classList.remove('talking');}
