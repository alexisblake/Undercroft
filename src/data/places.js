/* Places on the map. To add a dungeon, add a line; tools/map.py reads the positions for the roads (run it again after moving one). */
"use strict";
/* kind: pub, smithy or dungeon. x, y: the middle of the pin on the 448x720 map. locked: a dark pin without a name. */
const PLACES=[
  {id:'pub',kind:'pub',n:'The pub',tag:'Pub',x:206,y:420},
  {id:'smithy',kind:'smithy',n:'Godfrey\u2019s smithy',tag:'Smithy',x:318,y:372},
  {id:'undercroft',kind:'dungeon',n:'The Undercroft',tag:'The Undercroft',x:138,y:318},
  {id:'locked1',kind:'dungeon',x:118,y:176,locked:1},
  {id:'locked2',kind:'dungeon',x:326,y:204,locked:1},
  {id:'locked3',kind:'dungeon',x:140,y:536,locked:1},
];
