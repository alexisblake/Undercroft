/* Story scenes, written by Lexi. Each line: who speaks, what they say, and the face if it isn't the normal one. Change words here; nothing else needs to change. */
"use strict";
const PORTRAIT={bg:'art/portraits/background.png',miku:'art/portraits/knight.png','miku-gross':'art/portraits/knight-gross.png','miku-yell':'art/portraits/knight-yell.png','miku-smug':'art/portraits/knight-smug.png',
  keys:'art/portraits/key-master.png'};
/* side = where the portrait stands, so two speakers look at each other. */
const SPEAKER={miku:{n:'Miku',side:'left'},keys:{n:'Keeper of the Key',side:'right'}};
const SCENES={
  /* the first chamber of the dungeon, always against a Rat Vagrant */
  delving:[
    ['miku',"Uhg it's so gross down here....","gross"],
    ['miku',"FUCKING HELL LOOK AT THE SIZE OF THAT RAT!","yell"],
    ['miku',"...."],
    ['miku',"Let's just find this stupid amulet."]],
  /* before the Keeper of the Key fight */
  keyholder:[
    ['miku',"...Why the hell did I do this..."],
    ['keys',"...."],
    ['miku',"...."],
    ['keys',"Kill me."],
    ['miku',"What the hell are you supposed to be?","gross"],
    ['keys',"The keeper of the keys. You must free me of this hell."],
    ['miku',"Can't you just give me the key?","smug"],
    ['keys',"NOOOOO"]],
  /* after his defeat */
  keyholderEnd:[
    ['keys',"....well....done...."],
    ['miku',"Stop being so weird!","yell"],
    ['keys',"... send my regards....to Ratthew..."],
    ['miku',"RATTHEW??","yell"]]
};
