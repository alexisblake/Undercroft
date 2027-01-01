/* The opening: shown once, when the game is opened. The view lowers from the moon to the pub's street, then a tap goes inside.
   Art and positions: tools/opening.py. */
"use strict";
const OPENING={pic:'art/opening/opening.png',sign:'art/opening/sign.png',stars:'art/opening/stars.png',windows:'art/opening/windows.png',grate:'art/opening/grate.png',smoke:'art/opening/smoke.png'};
function opening(){
  const i=n=>`<i class="${n}" style="background-image:url(${OPENING[n]})"></i>`;
  return `<div class="opening${S.landed?' landed':''}"><div class="scene" style="background-image:url(${OPENING.pic})">${['stars','smoke','windows','grate','sign'].map(i).join('')}<h1>Undercroft</h1></div>
    <span class="tap" aria-hidden="true">Tap to start</span><button data-act="begin" aria-label="Start"></button></div>`;
}
function land(){const o=document.querySelector('.opening');S.landed=1;if(o)o.classList.add('landed');}
/* The first tap skips the way down, the next one opens the door. */
function begin(){
  if(!S.landed)return land();
  const o=document.querySelector('.opening');if(!o||o.classList.contains('leave'))return;
  o.classList.add('leave');setTimeout(()=>{if(S.screen==='title'){S.screen='home';render();pubTalk();}},350);
}
document.addEventListener('animationend',e=>{if(e.animationName==='lower')land();});
