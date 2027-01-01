/* Story scenes, written by Lexi. Each line: who speaks, what they say, the face if it isn't the normal one, and a cue if something happens on stage as it starts.
   {cue,ms} on its own is a moment without words. Cues: CUES in src/dialogue.js. {class} becomes knight, rogue or mage. Change words here; nothing else needs to change. */
"use strict";
const PORTRAIT={bg:'art/portraits/background.png',miku:'art/portraits/knight.png','miku-gross':'art/portraits/knight-gross.png','miku-yell':'art/portraits/knight-yell.png','miku-smug':'art/portraits/knight-smug.png',
  'miku-happy':'art/portraits/knight-happy.png','miku-unsure':'art/portraits/knight-unsure.png','miku-laugh':'art/portraits/knight-laugh.png','miku-embarrassed':'art/portraits/knight-embarrassed.png',
  keys:'art/portraits/key-master.png','keys-yell':'art/portraits/key-master-yell.png','keys-defeat':'art/portraits/key-master-defeat.png',
  ratthew:'art/portraits/ratthew.png','ratthew-yell':'art/portraits/ratthew-yell.png','ratthew-defeat':'art/portraits/ratthew-defeat.png',
  choir:'art/portraits/choirmaster.png','choir-yell':'art/portraits/choirmaster-yell.png','choir-defeat':'art/portraits/choirmaster-defeat.png',
  /* stand-ins cut from the fight art, until Lexi draws these portraits */
  minions:'art/portraits/rat-minions.png',saint:'art/portraits/drowned-saint.png',saint2:'art/portraits/saint-unveiled.png',dryad:'art/portraits/dryad.png',shaman:'art/portraits/ruin-shaman.png',
  rattrick:'art/portraits/rattrick.png',king:'art/portraits/fairy-king.png',master:'art/portraits/quest-master.png',godfrey:'art/portraits/godfrey.png'};
/* Pictures that only appear in scenes: tools/story_art.py */
const STORY={loser:'art/story/loser.png',poof:'art/story/poof.png',amulet:'art/story/amulet.png',hold:'art/story/king-amulet.png'};
/* side = where the portrait stands, so two speakers look at each other. */
const SPEAKER={miku:{n:'Miku',side:'left'},keys:{n:'Keeper of the Keys',side:'right'},ratthew:{n:'Ratthew',side:'right'},minions:{n:'Rat Minions',side:'right'},
  choir:{n:'The Choirmaster',side:'right'},saint:{n:'The Drowned Saint',side:'right'},saint2:{n:'The Saint Unveiled',side:'right'},
  dryad:{n:'The Dryad',side:'right'},shaman:{n:'The Ruin Shaman',side:'right'},rattrick:{n:'Rattrick',side:'right'},king:{n:'The Fae Prince',side:'right'},master:{n:'Quest Master',side:'right'},godfrey:{n:'Godfrey',side:'right'}};
/* Which scene belongs to which monster: before the fight, at half its health, after its defeat. saint2 is the Saint's second phase. */
const FIGHT_SCENES={warden:{start:'keyholder',end:'keyholderEnd'},gate:{start:'ratthew',half:'ratthewHalf',end:'ratthewEnd'},
  choir:{start:'choirmaster',end:'choirmasterEnd'},saint:{start:'saint'},saint2:{start:'unveiled',end:'unveiledEnd'},
  golem:{start:'dryad',end:'dryadEnd'},shaman:{start:'shaman',end:'shamanEnd'},bloom:{start:'rattrick',end:'rattrickEnd'},king:{start:'king',end:'kingEnd'}};
/* The first fight on a floor. */
const FLOOR_SCENES={2:'floor2',3:'floor3',4:'fae'};
/* Back in the pub after a defeat, until the amulet is hers: who beat her counts first, then the floor. Which one is due: deathScene in src/dialogue.js. */
const DEATH_SCENES={by:{gate:'diedRatthew',saint:'diedSaint',saint2:'diedUnveiled',shaman:'diedShaman',king:'diedPrince'},on:{1:'died1',2:'died2',3:'died3',4:'died4'}};
/* What Godfrey says when she comes in after the first visit: before her first improvement, and after it (one of these, never the same twice in a row). */
const SMITH_SCENES={before:'smithReady',after:['smithWell','smithHot','smithHolding'],final:'smithFinal'};
const SCENES={
  /* in the pub: the first talk with the quest master, or the first time she heads for the door */
  quest:[
    ['master',"Miku, I just posted a new quest on the board."],
    ['miku',"Ooh, spill the tea, sis.","smug"],
    ['master',"I told you to stop that."],
    ['master',"The Duke had some amulet stolen."],
    ['miku',"That seems boring...","gross"],
    ['master',"Well, apparently it has magical significance. They tracked something to the old undercroft."],
    ['miku',"Really?"],
    ['master',"Just do me a favor and take this seal. It's dangerous down there."],
    ['miku',"What's this?"],
    ['master',"If you're close to death, it teleports you back here so the healer can take care of you."],
    ['miku',"Thanks dog, that's handy!","happy"]],
  /* the first visit to the smithy */
  godfrey:[
    ['miku',"Howdy, Godfrey!","happy"],
    ['godfrey',"How fares it, {class}?"],
    ['miku',"Oh just dandy.","smug"],
    ['godfrey',"Listen, it's time to fix the piece of junk. Bring me 10 embers. I'll fix it into a proper weapon."],
    ['miku',"Really? Only 10 embers?"],
    ['godfrey',"A {class} needs a proper sword."]],
  /* later visits to the smithy */
  smithReady:[
    ['godfrey',"You ready to shine that sword up, {class}?"]],
  smithWell:[
    ['godfrey',"Well met, {class}. I'm at your service."]],
  smithHot:[
    ['godfrey',"The forge is hot today."]],
  smithHolding:[
    ['godfrey',"Still holding up, {class}?"]],
  /* right after a weapon reaches its final form */
  smithFinal:[
    ['godfrey',"Now that's a weapon!"]],
  /* back in the pub after a defeat. This one comes back every time there is no other, the rest play once. */
  again:[
    ['master',"Feeling better? Good luck, {class}. Be careful down there."]],
  died1:[
    ['master',"Not so easy being a hero is it?"],
    ['miku',"Stuff it.","gross"]],
  diedRatthew:[
    ['master',"I see you met the big cheese."],
    ['miku',"Ratthew?"],
    ['master',"Yeah he's one tough rat."],
    ['miku',"WHY DIDN'T YOU TELL ME?!","yell"],
    ['master',"This is your adventure, not mine! I've been in the Undercroft, but I can't spoil the fun!"],
    ['miku',"...","embarrassed"]],
  died2:[
    ['master',"Have you dried your boots yet?"],
    ['miku',"I think I found a crab in one!","laugh"]],
  /* by the Drowned Saint: the first if Miku has never seen the second form, the other if she has. Only one of them ever plays. */
  diedSaint:[
    ['master',"Not religious?"],
    ['miku',"...you're such an ass.","gross"],
    ['master',"Did you see the second form?"],
    ['miku',"SECOND FORM?!","yell"]],
  diedUnveiled:[
    ['master',"Not religious?"],
    ['miku',"...you're such an ass.","gross"],
    ['master',"Did you see the second form?"],
    ['miku',"It scared the shit out of me!","embarrassed"],
    ['master',"Keep at it!"]],
  died3:[
    ['miku',"There's a city beneath the city?"],
    ['master',"Aye, it's Old Verndale. There is heavy magic down there."],
    ['master',"It was a settlement of a time long past. Back when humans co-existed with other magic folk."],
    ['miku',"Like giant rats?","smug"],
    ['master',"Hahahaha!"]],
  diedShaman:[
    ['miku',"Quest Master...","unsure"],
    ['master',"Yes, Miku?"],
    ['miku',"Should we be doing this?","unsure"],
    ['master',"It's not our place to ask."],
    ['miku',"..."],
    ['master',"Look, Miku. You have a quest to achieve. There are reasons the undercroft is sealed."],
    ['master',"Maybe you will learn, maybe you won't. But your job is to retrieve the amulet."],
    ['miku',"...Alright...","unsure"]],
  died4:[
    ['miku',"OLD VERNDALE WAS BUILT ABOVE FAIRY REALM?!","yell"],
    ['master',"I see you're nearing the end!"],
    ['miku',"AND THERE ARE FAIRY RATS?!","yell"],
    ['master',"Oh, that's a new one. Weird!"],
    ['miku',"I'm so done with this.","gross"]],
  diedPrince:[
    ['miku',"He's strong."],
    ['master',"Incredibly."],
    ['master',"I do question how he retrieved the amulet though. The fae should be contained to the undercroft."],
    ['miku',"Oh, it was Rattrick."],
    ['master',"Who?"],
    ['miku',"Ratthew's brother."],
    ['master',"The twink?"],
    ['miku',"Uh, yeah? I think?","unsure"],
    ['master',"The rats and the fairies. Interesting."]],
  /* the first chamber of the dungeon, always against a Rat Vagrant */
  delving:[
    ['miku',"Uhg it's so gross down here....","gross"],
    ['miku',"FUCKING HELL LOOK AT THE SIZE OF THAT RAT!","yell"],
    ['miku',"...."],
    ['miku',"Let's just find this stupid amulet."]],
  /* before the Keeper of the Keys fight */
  keyholder:[
    ['miku',"...Why the hell did I do this...","unsure"],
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
    ['miku',"Uhhh...are you Ratthew?","unsure"],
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
    ['miku',"Calm down, you are only the first boss of the dungeon!","laugh"]],
  ratthewEnd:[
    ['ratthew',"Damnit. To be beaten by a lowly peasant like you.","defeat"],
    ['miku',"Where is the amulet?"],
    ['ratthew',"Not with me child. This will not be the last time we meet.","defeat"],
    ['miku',"Yes it will be, now move out of my way.","smug"]],
  /* the first fight on Floor 2 */
  floor2:[
    ['miku',"Well, at least it's not as gross as the sewer?","unsure"]],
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
    ['miku',"Well that doesn't seem too saintly.","unsure"]],
  saint:[
    ['saint',"Leave now. You can't be here."],
    ['miku',"Fuck off, you can't tell me what to do.","yell"],
    ['saint',"No profanity in the church. YOU. MUST. LEAVE."],
    ['miku',"I ain't leaving without the amulet, so fork it over.","smug"]],
  /* when she rises again */
  unveiled:[
    ['saint2',"You cannot kill that which is already dead!"],
    ['miku',"Watch me!","smug"]],
  unveiledEnd:[
    ['saint2',"I underestimated you. To beat Ratthew. To defeat me."],
    ['saint2',"It's been a long while since I've had a formidable opponent."],
    ['miku',"Aww, don't blow smoke up my ass.","embarrassed"],
    ['saint2',"LANGUAGE!"],
    ['miku',"Fine. Now where is the amulet?"],
    ['saint2',"I saw another rat with it."],
    ['miku',"Not Ratthew?","gross"],
    ['saint2',"Not Ratthew."],
    ['miku',"Not Ratthew..."]],
  /* the first fight on Floor 3 */
  floor3:[
    ['miku',"Where am I now?","unsure"],
    ['miku',"A city under the city?"]],
  dryad:[
    ['dryad',"Go no further, {class}."],
    ['miku',"Dryads still exist?"],
    ['dryad',"Yes, and you of the upper world are not welcome."],
    ['miku',"Listen, all I need is an amulet."],
    ['miku',"I think a rat took it? Or maybe a fairy?","unsure"],
    ['dryad',"Fae business is not mine, {class}."],
    ['dryad',"I suppose we battle then. I will not show restraint."],
    ['miku',"I can respect that.","smug"]],
  dryadEnd:[
    ['miku',"...You were tougher than any I've met. May our paths never cross again."],
    ['dryad',"Finish it."],
    ['miku',"I'm only looking for an amulet."],
    ['miku',"Goodbye, dryad."]],
  shaman:[
    ['shaman',"Impressive you have made it this far."],
    ['shaman',"Few humans have since decades past."],
    ['miku',"You look pretty human to me."],
    ['shaman',"In appearance, yes."],
    ['shaman',"But I gave that spirit up long ago."],
    ['miku',"Listen. I just want to get the amulet."],
    ['miku',"We don't have to fight."],
    ['shaman',"A human that doesn't want to fight? Yet it is you in our house with a sword."],
    ['miku',"..."]],
  shamanEnd:[
    ['shaman',"All is temporary."],
    ['miku',"Can you not speak in riddles?","gross"],
    ['shaman',"Continue through the door. One day you will understand."],
    ['miku',"Brier protect you, shaman."]],
  /* the first fight on Floor 4: Rattrick stands there as a shadow, shows himself, and leaves her with fireworks that spell LOSER */
  fae:[
    ['miku',"The realm of the fairies.","","shadow"],
    ['miku',"What the fuck...","gross"],
    ['miku',"Is that a...","gross"],
    ['rattrick',"It is I, Rattrick!","","reveal"],
    ['miku',"Give me the amulet.","yell"],
    ['rattrick',"Suck my nuts!"],
    {cue:'loser',ms:3200}],
  rattrick:[
    ['rattrick',"You put up a good fight!"],
    ['miku',"Give. Me. The. Amulet.","yell"],
    ['rattrick',"I don't have it!"],
    ['miku',"What?"],
    ['rattrick',"I gave it to my sweet, sweet baby boy of a prince."],
    ['miku',"....What.","gross"],
    ['rattrick',"He made me a fairy instead of my fugly brother Ratthew!"],
    ['rattrick',"In exchange, I agreed to steal shit for him!"],
    ['rattrick',"And kill!"]],
  /* he lies on the ground; then the fireworks, and he is gone */
  rattrickEnd:[
    ['rattrick',"Beaten? Me?"],
    ['miku',"Along with your brother.","smug"],
    ['rattrick',"Only temporary."],
    ['rattrick',"SUCK IT!"],
    {cue:'again',ms:3200},
    ['miku',"I fucking hate it here.","gross"]],
  king:[
    ['king',"It's been a long time since I've had a human in my woods."],
    ['king',"Over a decade?"],
    ['miku',"The amulet. Give it to me."],
    ['king',"This?","","hold"],
    ['king',"You defeated them all. I will not underestimate you."],
    ['miku',"..."]],
  kingEnd:[
    ['king',"Well deserved."],
    {cue:'toss',ms:1100},
    ['miku',"THE AMULET THANK FUCK!","happy"],
    ['king',"See you next time, {class}."]]
};
