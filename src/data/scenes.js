/* Story scenes, written by Lexi. Each line: who speaks, what they say, and the face if it isn't the normal one. Change words here; nothing else needs to change. */
"use strict";
const PORTRAIT={bg:'art/portraits/background.png',miku:'art/portraits/knight.png','miku-gross':'art/portraits/knight-gross.png','miku-yell':'art/portraits/knight-yell.png','miku-smug':'art/portraits/knight-smug.png',
  keys:'art/portraits/key-master.png','keys-yell':'art/portraits/key-master-yell.png','keys-defeat':'art/portraits/key-master-defeat.png',
  ratthew:'art/portraits/ratthew.png','ratthew-yell':'art/portraits/ratthew-yell.png','ratthew-defeat':'art/portraits/ratthew-defeat.png',
  choir:'art/portraits/choirmaster.png','choir-yell':'art/portraits/choirmaster-yell.png','choir-defeat':'art/portraits/choirmaster-defeat.png',
  /* stand-ins cut from the fight art, until Lexi draws these portraits */
  minions:'art/portraits/rat-minions.png',saint:'art/portraits/drowned-saint.png',saint2:'art/portraits/saint-unveiled.png'};
/* side = where the portrait stands, so two speakers look at each other. */
const SPEAKER={miku:{n:'Miku',side:'left'},keys:{n:'Keeper of the Keys',side:'right'},ratthew:{n:'Ratthew',side:'right'},minions:{n:'Rat Minions',side:'right'},
  choir:{n:'The Choirmaster',side:'right'},saint:{n:'The Drowned Saint',side:'right'},saint2:{n:'The Saint Unveiled',side:'right'}};
/* Which scene belongs to which monster: before the fight, at half its health, after its defeat. saint2 is the Saint's second phase. */
const FIGHT_SCENES={warden:{start:'keyholder',end:'keyholderEnd'},gate:{start:'ratthew',half:'ratthewHalf',end:'ratthewEnd'},
  choir:{start:'choirmaster',end:'choirmasterEnd'},saint:{start:'saint'},saint2:{start:'unveiled',end:'unveiledEnd'}};
const SCENES={
  /* the first chamber of the dungeon, always against a Rat Vagrant */
  delving:[
    ['miku',"Uhg it's so gross down here....","gross"],
    ['miku',"FUCKING HELL LOOK AT THE SIZE OF THAT RAT!","yell"],
    ['miku',"...."],
    ['miku',"Let's just find this stupid amulet."]],
  /* before the Keeper of the Keys fight */
  keyholder:[
    ['miku',"...Why the hell did I do this..."],
    ['keys',"...."],
    ['miku',"...."],
    ['keys',"Kill me."],
    ['miku',"What the hell are you supposed to be?","gross"],
    ['keys',"The keeper of the keys. You must free me of this hell."],
    ['miku',"Can't you just give me the key?","smug"],
    ['keys',"NOOOOO","yell"]],
  /* after his defeat */
  keyholderEnd:[
    ['keys',"....well....done....","defeat"],
    ['miku',"Stop being so weird!","yell"],
    ['keys',"... send my regards....to Ratthew...","defeat"],
    ['miku',"RATTHEW??","yell"]],
  /* before Ratthew, the Rat King. A speech too long for the box is split over two taps. */
  ratthew:[
    ['miku',"Does this sewer ever end?","gross"],
    ['ratthew',"WHO GOES THERE?","yell"],
    ['miku',"GAH WHAT THE FUCK?","yell"],
    ['ratthew',"Silence, peasant!"],
    ['miku',"Uhhh...are you Ratthew?"],
    ['ratthew',"You are in the presence of KING Ratthew, first of his name, destroyer of cheddar."],
    ['minions',"LONG SHALL HE REIGN."],
    ['miku',"Suuuure.","smug"],
    ['ratthew',"Insolence! How did you arrive at my palace?","yell"],
    ['miku',"Your palace is a disgusting sewer?","gross"],
    ['miku',"I killed the weirdo with the keys?"],
    ['ratthew',"Not my gimp!","yell"],
    ['miku',"Rigggght. Well anyways, I'm looking for an amulet.","gross"],
    ['ratthew',"I knew you worked for the fairies, from the second I saw your puny shadow creep across my floor."],
    ['ratthew',"Stand back minions, I'll handle the interloper myself!"],
    ['miku',"Eek!","yell"]],
  /* once he is down to half his health */
  ratthewHalf:[
    ['ratthew',"You are strong, peasant. But it is time to feel my rat-th!","yell"],
    ['miku',"Calm down, you are only the first boss of the dungeon!","smug"]],
  ratthewEnd:[
    ['ratthew',"Damnit. To be beaten by a lowly peasant like you.","defeat"],
    ['miku',"Where is the amulet?"],
    ['ratthew',"Not with me child. This will not be the last time we meet.","defeat"],
    ['miku',"Yes it will be, now move out of my way.","smug"]],
  /* the first fight on Floor 2 */
  floor2:[
    ['miku',"Well, at least it's not as gross as the sewer?"]],
  choirmaster:[
    ['miku',"Is that music?"],
    ['miku',"It sounds awful!","gross"],
    ['choir',"Are you here for the recital?"],
    ['miku',"No, I'm looking for the Duke's amulet, have you seen it?"],
    ['choir',"Unfortunately, you don't have a choice."],
    ['choir',"You will join us, alive or not!","yell"],
    ['miku',"Does no one listen in this place?","yell"]],
  choirmasterEnd:[
    ['choir',"My last song...","defeat"],
    ['miku',"Probably a good thing?","smug"],
    ['choir',"The amulet you seek is further down. Watch out for the Saint. She does not forgive.","defeat"],
    ['miku',"Well that doesn't seem too saintly."]],
  saint:[
    ['saint',"Leave now. You can't be here."],
    ['miku',"Fuck off, you can't tell me what to do. Do you have a recently acquired amulet?","yell"],
    ['saint',"No profanity in the church. YOU. MUST. LEAVE."],
    ['miku',"I ain't leaving without the amulet, so fork it over.","smug"]],
  /* when she rises again */
  unveiled:[
    ['saint2',"You cannot kill that which is already dead!"],
    ['miku',"Watch me!","smug"]],
  unveiledEnd:[
    ['saint2',"I underestimated you. To beat Ratthew. To defeat me."],
    ['saint2',"It's been a long while since I've had a formidable opponent."],
    ['miku',"Aww, don't blow smoke up my ass.","smug"],
    ['saint2',"LANGUAGE!"],
    ['miku',"Fine. Now where is the amulet?"],
    ['saint2',"I saw another rat with it."],
    ['miku',"Not Ratthew?","gross"],
    ['saint2',"Not Ratthew."]]
};
