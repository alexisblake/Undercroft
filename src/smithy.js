/* Godfrey's smithy, a place on the map. The room: tools/smithy.py. His list of upgrades is smithV in src/views.js. */
"use strict";
const SMITHY={room:'art/smithy/smithy.png',fire:'art/smithy/fire.png',lamp:'art/smithy/lamp.png',smith:'art/pub/people/smith.png'};
function smithy(){
  const k=picked();
  return `<div class="pub smithy"><div class="sheet" style="background-image:url(${SMITHY.room})"><i class="forge" style="background-image:url(${SMITHY.fire})"></i><i class="lamp" style="background-image:url(${SMITHY.lamp})"></i>
    <i class="shade"></i><i class="who standing smith" style="background-image:url(${SMITHY.smith})"></i><i class="hint" aria-hidden="true"></i><button class="spot" data-act="smith:${k}" aria-label="Godfrey, the smith"></button></div>
  <div class="tbox pubbox" role="status"><div class="lines"><div class="line"><b>Godfrey\u2019s smithy</b>${emb(hs(k).bank)}</div><div class="one">${heroName(k)} has the ${noThe(weaponName(k))}.</div>
    <div class="row"><button class="btn" data-act="smith:${k}">Improve weapons</button><button class="btn ghost" data-act="map">Back</button></div></div></div></div>`;
}
