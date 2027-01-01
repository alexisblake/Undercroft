# Undercroft — project notes for Claude

Undercroft is Lexi's Hades-inspired pixel-art roguelite deckbuilder. Plain HTML/CSS/JavaScript, no build step:
open `index.html` through any static server and it runs. Lexi supplies the art (PixelLab generations from her
own drawings) and the design direction; Claude implements, balances, tests, and keeps this file current.

Lexi works in systems and sequences and wants dense, direct answers with honest trade-offs. She plans the
vision; Claude handles the details and executes.

## Standing rules
1. Never push straight to main. Every change goes on a branch and into a pull request; Lexi approves and merges.
2. Update this file whenever we make a decision (design, balance, art, naming, tooling), in the same branch as the change.
3. Ask Lexi before spending more than 5 PixelLab generations on one task. Say the estimate up front.

## Branch and preview workflow
- Branch from main (`feature/…`, `art/…`, `balance/…`, `fix/…`), commit, run the tests, push the branch, open a PR.
- Netlify builds a deploy preview for every PR (its own URL, posted on the PR). Lexi plays it there.
- Only main is the live site. Merging an approved PR is the only way anything goes live.
- `.githooks/pre-push` refuses pushes to main. New clones: run `git config core.hooksPath .githooks` once.

## Running and testing
- Play locally: `python3 -m http.server` in the repo root, then open http://localhost:8000
- Playtest picker: the Weapons screen lets you use any weapon at any form, only on localhost and Netlify previews
  (`CAN_TEST` in `src/data/weapons.js`), never on the live site. It is not saved; a reload clears it.
- Run the whole file once before pushing, not only parts of it. On GitHub, failed checks are printed as errors on the pull request. GitHub's Linux machine draws text a little
  wider than Lexi's Mac, so leave spare room: enemy names over 13 letters use the smaller size (PR 10, 2026-12-29). Text checks also wait for the web font.
- Tests: `pip install playwright && playwright install chromium`, then `python3 tests/test_game.py`.
  They also run on every push (GitHub Actions). Run them before every commit that touches `src/` or `art/`.
- Every `data-act` name has one meaning in `src/input.js`. The pub's door once shared the name `door` with the dungeon's doors, so every door led to the map (Lexi found it, 2027-01-01).
  The tests now check for doubles and play Floor 1 by tapping only. New flows need a test that taps, not one that calls the functions.
- Balance sim: `python3 tests/sim/run_sim.py` (maxed Knight, all lines, 1000 runs, ~1 min). Options: `--hero`,
  `--weapons`, `--runs`, `--seed`, `--bot smart|simple`, `--fresh` (no perks, first-form weapon), `--campaign N` (saves from scratch that spend the bank) with `--split levels`. It runs the real
  game code headless, so it never drifts from the rules. Two bots bracket a human: `smart` tries every play order
  (an expert), `simple` blocks when an attack is shown, otherwise hits hardest (a casual player). Same seed = same numbers.
  Story scenes are switched off there (2026-12-31): they wait for taps, so a run would never finish.

## Code layout
Classic `<script>` files loaded in order by `index.html`; they share one global scope (no modules, no bundler).
Order matters: a file may only use, at load time, things defined in files above it.
- `src/core.js` helpers · `src/data/*` cards, enemies, weapons, heroes, events, upgrades, pixel icons
- `src/art.js` hero art, recolors, animation timing (`HANIM_MS`), card→animation mapping (`heroAnimFor`)
- `src/sprites/enemies.js` `EANIM`: every enemy with real art · `src/sprites/legacy-enemies.js` old placeholders
- `src/data/scenes.js` story text · `src/dialogue.js` plays it in the information box
- `src/run.js` fight logic and run flow · `src/views.js` screens · `src/pub.js` the pub (home screen) and notice board · `src/map.js` the map, its places in `src/data/places.js` · `src/smithy.js` Godfrey's smithy · `src/opening.js` the opening · `src/input.js` clicks and animation hand-offs
- `src/boot.js` loads every art file into memory before the game starts (prevents flicker); then starts the game
- `css/style.css` all styles, including `@keyframes runN` used by an N-frame strip

## Art pipeline
1. Lexi sends a sheet: transparent PNG, one animation per row, equal cells, plus the row order ("row 2 = hurt").
2. `python3 tools/slice_sheet.py SHEET.png folder-name --rows "idle=8,hurt=2,atk=6,dead=5" --scale 0.5`
3. Paste the printed entry into `EANIM` (enemies) or `ART` (heroes) under the game's internal id; run the tests.

Size rules (one art pixel = one screen pixel in game):
- Lexi generates at 256×256. Regular mobs and heroes: `--scale 0.5` → 128 canvas (character 80–100px; heroes ~106px).
- Minibosses: 0.5 (105–120px tall). Bosses: `--scale 0.6667` → ~171 canvas, ~150px tall (soft but accepted),
  or a 320/384 source canvas at 0.5 if PixelLab allows. Sheets already drawn at game size: `--scale 1`.
- Arena is 236px tall; nothing taller than ~200px fits. Characters face left toward the hero (`noflip:1`).
- Prompts: 2px dark outline (survives halving), chunky details, 3/4 view facing left, soft cel shading, chibi.

Internal ids never change (save compatibility); names do. Id → current name:
rats=Rat Vagrant, moth=Ghost Moth, hound=Ghoulish Puppy, wisp=Wandering Wisp, knight=Bone Knight,
lurker=Dungeon Goblin, warden=Keeper of the Keys (miniboss; renamed 2026-12-29 from The Key Master, too close to The Choirmaster; "Keys" since 2026-12-31; art folder and older notes still say key-master), gate=Ratthew, the Rat King (Floor 1 boss),
eel=Gargoyle Frog, leech=Rat Zealot, siren=Drowned Siren, ooze=Lil Ooze, crab=Reliquary Crab, ghoul=Chapel Ghoul,
choir=The Choirmaster (miniboss), saint=The Drowned Saint → saint2=The Saint Unveiled (Floor 2 boss).
Floor 3: robber=Grave Robber, rubble=Rat Warlock, glyph=Hollow Kodama, sentry=Ruin Sentry, stonehound=Stone Hound, golem=The Dryad (miniboss), shaman=Ruin Shaman (boss).
Floor 4: pixies=Pixie Swarm, thornsprite=Corpse Bloom, changeling=Changeling, stag=Glamour Stag, moonmoth=Moon Moth, bloom=Rattrick, The Rat Fairy (miniboss), king=The Fae Prince (final boss; renamed 2026-12-31 from The Fairy King, art folder and older notes keep the old name).
Heroes: runaway=The Knight, cutpurse=The Rogue, ashbound=The Mage. Art folders use the names, not ids.

### Knight looks and paper doll (started 2026-12-27)
- Goal: one bald base in the in-game fighting pose, with hair and armor as swappable layers. Lexi picked the
  softer-faced base (`art/heroes/knight-paperdoll/source/base.png`).
- New gear: edit that exact base in PixelLab (`edit_image_pixen`, 1 generation each: "Add X only, change nothing
  else"). The body stays put, so the piece can be cut out by comparing it with the base.
- `python3 tools/paperdoll.py` cuts the layers and builds the idle strips (8 frames). Motion is made in code: every
  layer follows the same offsets, so no per-frame generations. Play and swap gear at `/tools/paperdoll.html`.
- Swords: Lexi's pencil sketches, cleaned to line art, then `edit_image_pixen` (1 generation each). The Oath line
  (Rusted Blade, Knight's Sword, Oathkeeper, Dawnbreaker; last two swapped 2026-12-27; **the sword Oathkeeper is called The Truthteller since 2026-12-31**, files keep the old name) is in `art/weapons/oath-line/` at 256, point up-right.
  `tools/paperdoll.py` shrinks them to 0.24 and puts them in her back fist.
- The Bulwark line (Iron Broadsword, Warden's Broadsword, Truthteller, The Last Bastion; renamed 2026-12-27; **the broadsword Truthteller is called The Oathkeeper since 2026-12-31**, files keep the old name) is in
  `art/weapons/bulwark-line/`, same format. Sketches were traced as symmetric shapes with flat colors, shaded with Pixen
  (4 generations), corrected by hand, then given a final Pixen pass each so the shading
  matches (decided 2026-12-27). Pixen drops thin facet lines and soft fades: darken those lines in the input first. Green marks this line (Oath is blue).
  Decided 2026-12-27: Truthteller and The Last Bastion both have the open green eye, the same gold and navy grips; The Last
  Bastion's gold base fades up the blade into Truthteller's silver, and its grip is two wraps longer than sketched so both
  fists fit.
- **Bulwark is wielded with two hands and no shield** (decided 2026-12-27). Starting still:
  `looks/twohand-iron-broadsword.png` (10 generations: `tools/twohand_pose.py` guide, then `edit_image` for the arms; the
  final sword was then placed back in by code). `paperdoll_look.py` and the shield prompts (guard) don't apply as they are.
  Raw frames: `looks/twohand-<form>-<animation>-256.png`. All four forms have their
  full set in the game (2026-12-27; 19 generations each, one shout redone). The other three starting stills were free:
  `python3 tools/twohand_pose.py --swap SWORD OUT.png` puts a new sword behind the hands already drawn. For the
  block, describe the sword tilting upright with hands at her belt; words like "wall" gave a double-ended blade.
- **Attacks strike toward the enemy, on the right** (Lexi, 2026-12-27). Say it in the prompt: the blade goes over the top of her
  head, comes down in front of her and stops level, pointing right. Without that, the slash and fire swung low behind her.
  With a long sword add "elbows bent, the whole sword stays inside the picture".
- The Riposte line (renamed 2026-12-27: Rapier, Duelist's Rapier, Seventh Cloud, Sky Piercer) is held in one hand like a
  fencer, no shield. Red-orange marks this line: the hilt is white on the Rapier, orange creeps up from the bottom on the
  Duelist's Rapier and Seventh Cloud, and Sky Piercer's is all orange.
- Rules all three lines share (2026-12-27): form 1 is plain iron with a brown leather grip; later forms get gold fittings and
  a dark navy grip (Dawnbreaker's is white); metal colors stay muted, blades have a center ridge and facet lines at the tip, outlines are thin navy.
  Always check new swords next to the other lines before showing them.
- Fencer starting still: `looks/fencer-rapier.png` (`tools/fencer_pose.py` guide, `edit_image` for the arms, 10 generations;
  then the elbow showing past the guard was erased, the exact sword put back, and the picture moved 24px left so the
  thrust fits). Attack = a level thrust to the right. For the parry, say the blade stands in the empty space right of her
  face with a clear gap: a thin blade vanishes in front of her hair. Thrust frames used: 1,2,2,7-16 (3-6 look like the
  sword changes hands).
- All four Riposte forms have their full set in the game (2026-12-27; 19 generations each, two moves redone). Raw frames:
  `looks/fencer-<form>-<animation>-256.png`. Other starting stills: `python3 tools/fencer_pose.py --swap SWORD OUT.png`, free.
  - Fire is a burning thrust to the right, not a ring: the ring sent the blade behind her.
  - Hurt: say "its blade keeps pointing up and to the right", or the sword flips backward (the Rapier's just dips).
  - Thrust frames for the other three: 1,1,2,2,8-16. Victory starts and ends on the still; its first and last frames get peach in the hair.
  - Sky Piercer's flames came in two oranges; all were set to the bright one.
- Thin blades: list the set in `THIN` in `tools/color_mask.py`. It finds the blade as a straight line, because its silver and the
  white guards share shades with her hair and skin. A rapier raised in front of her hair needs a line in `FIX`.
- Weapon tiles (2026-12-27): one 64px tile per Knight line in `art/weapons/tiles/` (`-128` = full-size original), listed in `WTILE` in
  `src/data/weapons.js`; Rogue and Mage lines still use the pixel icons. Recipe: crop a line's sword around its hilt (Oathkeeper,
  Truthteller, Sky Piercer), gold frame with studs, dithered glow in the line color (blue, green, red-orange). Pixen shades the sword
  (1 generation each) but cuts out the background, so frame and glow are added in code afterwards.
  The sword and shield's tile shows the Dawnbreaker, the broadsword's The Last Bastion (Lexi, 2026-12-31): `tools/weapon_tile.py` builds a tile from the finished sword at real size, no generations.
  `oath*.png` and `bulwark*.png` are the old tiles, used for their frame and glow.
- The style screen shows the hero standing in idle, not turning (decided 2026-12-27). The `spin` strips are unused for now; keep them.
- Shout prompt: "calling out loudly, only her body and hair move". "Fierce battle cry" drew a red slash.
- Plain gray blades share shades with her hair: list such a set in `IRON` in `tools/color_mask.py`.
  Silver blades go in `BLADE` instead, which finds the blade's outline. `FACE` and `LOCK` hold bits of face or hair cut off by a raised sword.
- Where the body bends in the idle (`HIP`, `KNEE`) must be rows without trim, or the trim vanishes on some frames.
- Draw order: ponytail-back, sword, body, armor, head, then ponytail-front or bob.
- Animation (decided 2026-12-27): PixelLab animates; Claude's code-made slash was tried and dropped. The game would swap
  whole animation sets per look (animating layers costs far more).
- **Start from Lexi's original Knight, not the bald base** (decided 2026-12-27). Pixen's redraws lost her: waist 29 → 41px,
  58 → 25 colors, flat gray hair. The bald base and its layers stay as an experiment only.
- `python3 tools/paperdoll_look.py SWORD` puts a sword in the original's hand (`source/original.png`, 256) by hand-made
  cut, no generations; nothing else on her changes. She keeps her armor, colors and shield.
- Recipe: `animate_image_pixminimax`, 16 frames = 2 generations, first and last frame = the still, same prompt and seed
  for every sword. Slash test with the Rusted Blade kept her frame, hair, shield and sword. Keep the 13 frames that move.
- **In the game: the Knight's art follows her sword.** Each Oath form has its own 13 strips in `art/heroes/knight/<form>/`
  (rusted-blade, knights-sword, oathkeeper, dawnbreaker), and so does each Bulwark form (iron-broadsword,
  wardens-broadsword, truthteller, the-last-bastion) and each Riposte form (rapier, duelists-rapier, seventh-cloud, sky-piercer).
  The base strips are only a fallback now.
  `WEAPON_SETS` in `src/art.js` maps weapon line -> folders; `ART.runaway.anims` picks the set (`weaponLook`). To add a
  line: make 13 strips with the frame counts in `SET_FRAMES`, add its folders to `WEAPON_SETS`. Boot loads them by itself.
- Raw 256 frames: `looks/original-<form>-<animation>-256.png`. Cost: 19 generations a set; 8 frames = 1, 12-16 = 2; 8 jobs at a time.
- Check each set for swapped shades: PixelLab sometimes trades hair (224,218,226) and skin (252,216,192), mostly in `dead`
  and the front frames of `spin`. Swap them back by hand in the affected patches; no generations needed.
- Prompts: PixelLab adds impact effects to words like "attack", "blow" or "lands", even when told "no effects". Describe
  only her movement and write "the air around her stays empty". For spells, describe the effect and that it fades completely.
  `dead` has no last frame pinned. `spin` came out turning the other way, so its frames are reversed.
- Thorn brambles are brown on every sword (decided 2026-12-27). PixelLab drew them red on three of the four, so they were
  recolored by hand to one brown range, from (14,8,8) to (240,204,150). Do the same for new sets.
- Custom colors (fixed 2026-12-27): her cloth, sword and slash trail share shades with her hair and skin, so each set has
  a `color-mask.png` that marks hair, skin and eyes pixel by pixel. After adding or changing any Knight strip run
  `python3 tools/color_mask.py <form> --preview DIR`, look at the preview, and correct frames in `FIX`/`KEEP` in that file.
  Outfit colors never touch outlines (dark rim, navy beside hair, sword edge); dark cloth shades stay dark (`MASK_REF` in
  `src/art.js`). Check new strips with the darkest skin and a bright outfit (orange, Pearl): both show stray pixels best.
  It also lists hair/skin shades PixelLab may have swapped; look at those frames and fix real ones in the strip.
- New hair or armor later: edit the original one piece at a time with a stronger model than Pixen (9-10 generations),
  and compare her proportions with the original before animating.

### Rogue and Mage base sets (2026-12-30, branch `art/rogue-mage-base-weapons`, 43 generations)
- Decided by Lexi: one base weapon each for now, **Chipped Shivs** (Rogue) and **Charred Stick** (Mage). Then she draws their weapons, and after that come the full lines.
  Until then every weapon of a hero shows her base set (`sets.base` of `cutpurse` and `ashbound` in `src/art.js`). New forms: add the folders to `WEAPON_SETS`, like the Knight's.
- Both are plain, like the Knight's first forms: chipped gray iron with brown leather grips; a crooked wooden staff with a burnt tip and a few embers (no flame while she stands: fire belongs to her spells).
- Fighting still, 1 generation: `edit_image_pixen` on the pub standing pose (192), output 256x256, which gives fight size by itself. Say where each fist and blade is and "no arm crosses her chest", or a hand goes missing.
  Then move it left so the attack has room (Rogue 28px, Mage 22px), feet on row 240 like the Knight's.
- Animations: the Knight's recipe and frame counts, 19 generations a hero. Only the tired breathing had to be redone: ask for a pose ("slumps down, bends forward, head hangs low, panting") and loop its middle frames.
- **An idle must not look like an attack** (Lexi, 2026-12-31): the Rogue's first still had her arm stretched out, so after a stab she seemed to freeze. She now rests with both daggers
  drawn in: raw attack frame 7 became the still of a new idle (2 generations), and her other strips start and end on it (`READY` in `tools/hero_set.py`). `source/chipped-shivs/still.png` is the old pose.
  Draw every new fighting still with the weapon drawn in, never at full reach.
- `python3 tools/hero_set.py` builds the game strips and color masks from the raw ones in `art/heroes/<hero>/source/<set>/`: frame choices (`SETS`), brown brambles, stray sparks, the Mage's tip.
  `--preview DIR` shows strips and mask. The Rogue's hair and hood share their navy, so hair is what lies inside the gold trim of the hood; `tools/pub.py` uses the same rule.
- The old Rogue strips (`art/heroes/rogue/*.png`, no hood, with ultimate rows) and the Mage's placeholder are kept but no longer loaded.
- Tests: a locked hero can't start a run, so unlock the Rogue and the Mage first (`meta.clears=1`), or the old run goes on unnoticed.

## Dialogue (2026-12-29, branch `feature/dialogue`)
- Lexi writes the scenes; keep her words and punctuation exactly. They live in `src/data/scenes.js` (lines, speakers, portraits); `src/dialogue.js` plays them.
- Scenes play in the information box, over the dimmed hand. The left speaker faces right and the right one faces left. Text types out (dots slower), a tap finishes
  the line, the next tap moves on, Skip ends the scene. Lines in all capitals are bigger and shake the portrait.
- The Knight's name is **Miku** in dialogue; a name typed on the style screen replaces it. Health bars still say The Knight.
- In the game: `delving` (first chamber; the first monster is always a Rat Vagrant then), `keyholder` (before the Keeper of the Keys), `keyholderEnd` (after his defeat, he stays
  on the ground while talking). Each plays once per save (`meta.scenes`) and only for the Knight. "Replay story scenes" on the Weapons screen (previews only) resets them.
- **Faces** (Lexi, 2026-12-29): third item of a line, e.g. `"gross"`, `"yell"`, `"smug"` (`knight-<face>.png`, key `miku-<face>` in `PORTRAIT`); none = normal. Recipe, 1 generation each:
  `edit_image_pixen` on the approved 96px portrait doubled to 192, output 96, "Change only her facial expression: ... Keep everything else exactly the same". Then copy only the
  changed face pixels onto the approved portrait, so hair and outline never move. Fixed by hand: inner brows down for disgust (it looked worried), a raised mouth corner for smug.
- More scenes for repeated runs are planned; Lexi writes them.
- **Miku has eight faces** (2027-01-01, 4 generations, no redos): normal, `gross`, `yell`, `smug`, and new `happy`, `unsure`, `laugh`, `embarrassed`. Two fixes in code: the happy one was lined up with the
  approved portrait before joining (its redraw had shifted), and the embarrassed blush was brought a third of the way back to her skin. Claude picked where the new ones appear; Lexi hasn't confirmed them.
- **Floors 1 and 2 are written and in the game** (2026-12-30, branch `feature/dialogue-floors-1-2`): Ratthew (before, at half health, after), first fight on Floor 2, The Choirmaster (before, after),
  the Drowned Saint (before), the Saint Unveiled (as she rises, after). Story so far: Miku looks for the Duke's amulet, Ratthew takes her for a servant of the fairies, and another rat, "not Ratthew", has the amulet: **it is Rattrick** (Lexi, 2026-12-30), the Floor 4 miniboss.
  - The halfway speech comes after the blow that brings him to half health; the fight waits (`halfTalk`). His summon still comes at the end of that turn.
  - Two speeches are too long for the box and are split over two taps, words unchanged. The Choirmaster's "Unfortunately, you don't have a choice." is split too, so she only yells on "You will join us, alive or not!" (Lexi, 2026-12-31). A line fits about four rows on a 360px phone (the tests measure every line).
  - Claude picked Miku's faces for these scenes from the four she has; Lexi hasn't confirmed them.
  - **Ratthew's portrait is final** (Lexi approved it 2026-12-30; 2 generations, from her sketch, usual recipe). Between the two generations, wrong colors were fixed in code on the 256 version
    (pink gums to ivory teeth, gray fur to lavender), so the 96px redraw started clean. By hand afterwards: his sideways glance, teeth, pointed cheek tuft. Pale lilac brows, as in his fight art.
  - **His eye shadow meets across the bridge of his nose, like on his sprite** (Lexi, 2026-12-31), in the sprite's shade (75,47,87), on all three faces. Only fur pixels were recolored, in code;
    PixelLab's three tries left a gap or swallowed his pale brows. Do the same for any new face of his.
  - **Ratthew and the Keeper of the Keys each have a yelling and a defeated face** (`yell`, `defeat`; Lexi approved all four 2026-12-30; 5 generations). Same recipe as Miku's faces, joined onto the
    approved portrait in code so crown, ear, collar and hood never move. Ratthew loses with a bitter grimace, no tear (Lexi turned down a sad, crying one). The Keeper is at peace: only his eyes and
    brows change, because PixelLab shaved a bald patch around his mouth. It also punches holes in his red hood, so never use its picture outside the face.
  - **The Choirmaster's portrait is final** (Lexi, 2026-12-31, branch `art/choirmaster-portrait`; 3 generations, plus 1 each for her `yell` and `defeat` faces). Both brows are angry (Lexi). The diamonds on her
    cheeks are dark teal fish scales (Claude's reading of the sketch). The first 96px redraw made her sad: draw brows and small marks clearly into the picture before the redraw, and name the mood in the prompt.
  - **Portraits of the Rat Minions and both Saints are stand-ins** (so are six later ones, see below): 96x96 cut straight from the 256 stills, no generations. Replace the files in `art/portraits/` when Lexi has drawn them.
- **Floors 3 and 4, the quest master and Godfrey are written and in the game** (2026-12-31, branch `feature/dialogue-floors-3-4`, 1 generation). Every boss and miniboss now talks.
  - `quest`: the first talk with the quest master, or the first time she heads for the door, so nobody misses it. `godfrey`: first visit to the smithy. Both play in the pub's own box (Skip sits above it); `sceneDue(id, picked())` outside the dungeon.
  - `{class}` in a line becomes knight, rogue or mage.
  - **Cues**: a fourth item in a line (`"shadow"`), or `{cue,ms}` alone for a moment without words, changes the scenery: `CUES` in `src/dialogue.js`. Rattrick stands in the monster's place as a shadow, shows himself, and leaves
    with fireworks that spell LOSER (first fight of Floor 4, and again from the ground after his defeat). The Fae Prince holds up the amulet, and throws it to her when he has lost.
  - `python3 tools/story_art.py` draws fireworks, puff, amulet and the stand-in portraits. Only the king's raised arm is from PixelLab (`floor4/fairy-king-amulet.png`). The amulet (gold, teal stone) is Claude's design, not confirmed.
  - **Six more stand-in portraits**, cut from the finished art: The Dryad, Ruin Shaman, Rattrick, Fairy King, quest master, Godfrey. Lexi draws the real ones.
  - Only spelling and capitals were corrected (Dryad, "all I need", "Goodbye"). Claude picked Miku's faces.
  - Story: Ratthew and Rattrick are brothers. The Fae Prince made Rattrick a fairy instead of Ratthew; in exchange he steals and kills for him, and gave him the amulet.
- **Repeat dialogue for the quest master and Godfrey** (2027-01-01, branch `feature/dialogue-pub`; Lexi's words, Claude picked Miku's faces).
  - After a defeat (`DEATH_SCENES`, `deathScene` in `src/dialogue.js`), until Miku has won the amulet (`kingEnd`): one scene per defeat, each once per save. Who beat her counts first (Ratthew, the Saint, the Shaman, the Prince), then the floor.
    It waits in `meta.fell` (saved) and plays by itself when she comes back to the pub; "Run again" only postpones it, and a later defeat with a scene of its own replaces it (it can come up again).
  - If no scene is left, "Feeling better?" plays the first time she talks to him after a defeat, never by itself.
  - The Saint's has two versions: has Miku ever seen the second form or not. Only one of them ever plays.
  - Claude's order where Lexi's notes left room: on Floor 4 the fairy rats come first, the Shaman's talk ("after or by") at the next defeat there. Once the Prince's talk has played, the Floor 4 one is skipped
    (he already knows Rattrick), and after either of those the Floor 3 one too.
  - Godfrey (`SMITH_SCENES`) says one line each time she comes in from the map: always the same one before her first improvement, then one of three, never the same twice running. "Now that's a weapon!" comes right after any weapon reaches form 4.
  - Knight only, like all scenes. Scenes of one line have no Skip button.
- New scene: add it to `SCENES`. For a monster's fight, name it in `FIGHT_SCENES` (start, half, end), nothing else needed; anywhere else use `if(sceneDue(id))talk(id,then)`. New speaker: `PORTRAIT` + `SPEAKER`.

## The pub (home screen; started 2026-12-29, branch `feature/pub`)
- Decided by Lexi: the home screen becomes a pub. A table with the other heroes, a side room for weapons and customization, and a quest
  master beside a door that leads to the dungeon (since 2026-12-29 a closed door to the outside, where it is night; not a cellar). The intro works like Stardew Valley's: the view lowers onto the outside of the pub, then tap to start.
- Order: main room first, then the opening. Lexi sees the room as a still before anything is built. About 15 to 25 generations in total; ask before each step.
- **One long room, 768x720, that slides left and right** behind a phone screen (Lexi, 2026-12-29). She wanted a second room against crowding, but two separate
  pictures read as two different places: beams, plaster and boards must be the same and line up all the way across.
  - Right end, opens first: hearth, the picked hero and the quest master standing in front of it, closed door to the outside (night in its window), a blue rug for a random visitor.
  - Left end: weapon rack and mirror (weapons, style), notice board, the table a little to the left on a wine red rug, the other heroes behind it from the chest up.
    Everyone is drawn at the same, bigger scale.
- **Opening**: 390x1440, one tall picture. Sky, moon and title at the top; at the bottom the pub with a swinging sign, lit windows, a door and a glowing cellar grate.
- Things to tap stay thumb-sized. The bottom strip stays plain (the 116px dialogue box covers it), nothing important in the top strip (shorter phones cut it off).
  Room and people are separate art, so the people can move.
- Suggestions, not final: a death lands you back in the pub (place for repeat-run dialogue). The opening plays only when the
  game is opened, a tap skips it. Tap a hero at the table to switch; the side room then belongs to that hero. Quest master or door starts a run in two taps
  at most. The notice board holds rules, all cards, monsters and pacts. Warm amber upstairs against the cold purple dungeon.
- **The quest master is a retired adventurer in his 40s** (Lexi, 2026-12-29): `source/people/questmaster-d.png`, the rugged one with green cloak, shoulder guard, bracers and keys, mirrored by `tools/pub.py`
  to face the heroes. No lantern (it forced a kitschy pose), small nose. **Lexi wants faces regenerated, never painted by hand.** Editing the first version kept its old face; starting again from the
  bald base with "Keep the same simple face: the same tiny nose, the same smooth clean skin" worked at once. The other `questmaster*` files in `source/people/` are rejected versions.
- To start with, the pub has the three heroes and the quest master; random visitors come later (Lexi, 2026-12-29).
- **In the game since 2026-12-29** (`src/pub.js`; styles at the end of `css/style.css`). `S.screen==='home'` is the pub, `'board'` the notice board.
  - The room is never scaled. Phones slide it sideways (swipe or arrow buttons; it opens at the hearth and remembers its place); from 768px wide all of it shows. It hangs on the bottom edge, so short
    phones lose ceiling and tall ones get darkness above.
  - Tap a hero at the table to pick them (`meta.hero`, saved); locked heroes are silhouettes. Tap the picked hero for upgrades and runs. Rack = weapons, mirror = style, both for the picked hero.
    The quest master asks first, then "Descend" starts the run (or opens the pacts once Heat is unlocked). Since 2027-01-01 the door leads to the map instead.
  - Notice board: News (story, party, reset progress), Rules, Cards and monsters. Claude's choice, not decided by Lexi yet.
  - The box at the bottom has plain interface text only. Lexi writes what the quest master says.
  - `tools/pub.py` also makes `fire.png` (4 frames), a second frame for everyone standing (one row at the waist drops out: `WAIST`), and the `-mask.png` files. Seated heroes sink 1px in CSS.
  - Style colors work in the pub for the Knight and the Mage (`tint` in `src/art.js`, shared with the fight strips), and since 2026-12-30 for the Rogue too.
- **Godfrey, the smith** (Lexi, 2026-12-31: a burly old man with a beard, white shirt, suspenders, dark pants). Faces right.
  Still: `source/people/smith.png`, 2 generations, started from the bald base like the quest master; the take made from the quest master (`smith-other-version.png`) came out slim and realistic.
  Approved by Lexi 2026-12-31; he breathes in code like the quest master. Since 2027-01-01 he stands in his own smithy on the map (Lexi), no longer in the pub.
- **Walking (started 2026-12-29, branch `feature/pub-walking`)**: Lexi wants the three heroes to get up from the table, sit down and walk around, and the picked hero to go where you tap.
  - Tap the floor (or a bare wall) and she walks there, the view follows until a finger slides it. Picking a hero swaps the two: one gets up and goes to the hearth, the other takes the free chair.
    "Descend" sends her to the door first; any tap skips that. Weapons, style and notice board still open at once, without walking there (Claude's choice).
  - Recipe, 2 generations a hero: `animate_image_pixminimax` at 192, 12 frames, 1 generation each. `walk` starts from the standing pose with no last frame ("walks to the right ... on the spot, ... a steady, repeating walk
    cycle"); frames 1-12 loop. `rise` goes from the seated pose to the standing one ("unfolds her arms, leans forward, pushes herself up"). Sitting down is `rise` backward, walking left is mirrored.
  - Raw strips (13 frames) go in `source/people/<hero>-walk.png` and `-rise.png`; `tools/pub.py` makes the game strips and color masks (it finds how far the head moved). Then add the hero to `MOVERS` in `src/pub.js`.
    All three heroes have theirs (2026-12-30; 6 generations, no redos). A new hero without strips would jump from place to place.
  - Things in their hands: the Mage slides her book into her satchel ("closes the book, lowers it to her hip and slides it into her satchel"). The Rogue put her mug on the floor and squatted behind the table, so
    her frames are lifted and the ones with the mug at her feet left out (`ROGUE_RISE`). Her hand stays on her hip while she walks.
  - **Strolling** (2026-12-30): one hero at the table at a time gets up by herself, first after 6-12 seconds, then every 9-20. She goes to the weapons, notice board, open floor, blue rug or door (`STROLLS`), waits 3-7 seconds and
    returns to her chair. Locked heroes stay seated, the picked one only moves on taps, nobody strolls with reduced motion. Tap a strolling hero to pick her.
    People changing pose redraw only themselves (`pubRedraw`), never the whole screen: a full `render()` could swallow a tap or stop a swipe.
  - `S.cast` holds where everyone is. The table is an obstacle (`route`); people are layered by the floor row under their feet.
  - **From behind** (2026-12-30, branch `feature/pub-back-views`, 8 generations): heroes look at the weapons, notice board and door with their backs to us (`looksAt`), and walk away from us when a stretch goes mostly upward
    (`turn`). Down and sideways use the side view. Two strips each: `behind` (still, breathing) and `away` (12 frames generated, the step repeats after 10, so 1-10 loop).
    - Still, 1 generation: `edit_image_pixen` on the standing pose, "Show this same character from behind ... Only the back of her head is visible, no face". Walk, 1 generation: "seen from behind, she walks straight away from the
      viewer ... on the spot ... always the same size".
    - The Knight took three stills. Her ponytail belongs on the right from behind. "Bare navy armor" gave her a bare back: avoid the word. Final still = hair of the third, armor, bow and ponytail of the second, joined in code.
- **The opening: in the game since 2026-12-29** (branch `feature/opening`, 4 generations, first try each; Lexi approved the still). `src/opening.js`, styles at the end of `css/style.css`, art from
  `python3 tools/opening.py` (`art/opening/`, originals in `source/`).
  - `S.screen==='title'`, set only in `boot.js`, so it plays when the game is opened and never again. The title stands under the moon, the view lowers by itself (1.8s wait, 5.5s down), then "Tap to start".
    The first tap skips the way down, the next one opens the pub. With reduced motion it cuts straight to the street.
  - The street with the pub is one 392x668 picture, the sky with the moon another; they meet in plain dark sky, brought to one color in code with 104 rows of empty sky in between.
    28 columns are added on each side in code (448x1440 in all), because big phones are up to 440px wide. On computers it stays that wide in the middle and its sides fade out.
  - Stars behind the title and behind "Tap to start" are removed in code.
  - The grate is a sewer grate in the street, glowing cold purple: the dungeon runs under the town (Lexi agreed). The sign shows a tankard, no words, because the pub has no name yet.
  - Everything that moves is made in code, one strip each: `stars` (4 frames), `windows` (4, with the lantern), `smoke` (12), `sign` (8), `grate` (one bright picture that fades in and out).
    The blank board that came with the street picture was removed and its iron bar made 14px longer.
- **The map** (2027-01-01, branch `feature/map`): the pub's door leads there, she still walks to it first. `S.screen==='map'`.
  - The current dungeon is already selected, so door and then "Descend" starts a run in two taps (pacts open from here once Heat is unlocked). Its box shows the deepest floor, amulets won and the best Heat of any hero.
    The pub and smithy pins open at once. Three locked pins are dark, without names or dates. The dungeon is called "The Undercroft" on the map for now (Lexi, 2027-01-01).
  - To add a dungeon, add a line to `PLACES`. Floors and saves are not split by dungeon yet; do that when the second one exists.
  - `python3 tools/map.py` draws `map.png` (448x720) and the pins in code, no generations. It reads the pin positions from `places.js` for the roads: run it again after moving one.
    Lexi likes this first version as a start (2027-01-01).
  - **The smithy** (approved by Lexi 2027-01-01; 2 generations, first try): `src/smithy.js`, `S.screen==='smithy'`, `python3 tools/smithy.py`. The room is one 448x448 picture (`art/smithy/source/`), because that is the largest size that
    costs 2 generations; ceiling, floor below, forge fire and lantern light are made in code. Godfrey left the pub for it. Tapping him or "Improve weapons" opens his list. The weapon rack stays in the pub (Claude's proposal).
- Open: the pub's name.
- **Room still made 2026-12-29** (25 generations; Lexi likes the one long room). `python3 tools/pub.py` builds `pub.png` and `table.png` in `art/pub/` from `source/`.
  - **Anything that must line up has to be generated in one picture.** `create_image_pixen` makes at most 262,144 pixels and 768 a side, so the whole wall is one 768x340 picture
    (`wall-raw.png`) and the floorboards another (`floor-raw.png`); they meet at y 396. Boards run left to right: boards pointing at a center can't work in a sliding view.
  - **Big things on the wall must be generated as part of it.** A hearth and door drawn in code looked added in (Lexi).
  - In code: floor made to recede (`ROWS`), its light spots evened out, light pools under the hearth and lanterns, dark ceiling with the braces carried on, plaster 20% darker.
  - Table and rugs are generated too (Lexi, 2026-12-29; code-drawn rugs are gone). `table.png` is the table standing on its wine red rug in one picture, so its shadow
    belongs to the rug; it is a layer of its own at x -6, y 466 (back edge y 499), with its magenta wood turned to the room's browns in code. The blue visitor rug is part of `pub.png`.
  - Pub characters are 1.5x fight size, about 160px tall (first try at fight size was too small).
  - **Heroes in the pub** (2026-12-29, 9 generations): Knight, Rogue and Mage, each standing and seated, no weapons, `art/pub/people/`, 192x192. One pose serves every weapon.
    - Lexi: the Rogue and the Mage are made **from the bald base** (`knight-paperdoll/source/base.png`), so all three share face, outline and proportions. Recipe, 1 generation:
      `edit_image_pixen` on the base, output 192x192, "Dress this same character as ..., and let her stand upright and relaxed, both feet flat on the ground", hair, clothes, "mouth closed",
      "Keep the same big head and small body chibi proportions, the same face shape, the same size and height of the body". The Knight comes from her own original.
    - Seated = the standing pose with "Change only her arms" (1 generation; the face stays pixel for pixel), cut off at the table edge in code (`SEATED`).
    - The Mage: long pink hair, violet star hat and cloak, plum tunic, satchel, from her old placeholder; she reads a book at the table. The Rogue now wears her hood up and smirks (Lexi: the hood stays).
      Since 2026-12-30 her fight art shows the hood too (`rogue-unhooded-*` in `source/people/` are the first pub poses, from the old look).
  - Middle and feet: picked hero x 440 y 446, quest master x 582 y 438, visitor x 676 y 600. Seated: x 84 and x 214, cut edge at y 500.
  - `source/` also keeps earlier single rooms: `first-room`, `hearth-raw`, `hearth-other-version`, `left-raw`. Not used.

## Loading screen and portraits (2026-12-27)
- Loading screen: Lexi's sketch of a flame that swells and shrinks, `art/ui/loading-flame.png` (8 frames of 36x48, shown at 2x, wisp colors).
  Drawn in code from the sketch, no generations. `boot.js` only updates the percent while loading, so the flame never restarts.
- Portraits are for dialogue: `art/portraits/`, 256 originals and Lexi's sketches in `source/`.
  Recipe, 1 generation: clean the pencil photo to white paper, shrink to 256, `edit_image_pixen` with "Turn this pencil drawing into a finished,
  fully colored pixel art character portrait... Keep the drawing exactly" plus a color list. Then swap its colors for the sprite's own
  and add a 2px dark navy outline in code.
- **Dialogue portraits are 96x96, redrawn at that size, never shrunk** (Lexi, 2026-12-29, branch `art/portraits`): `knight.png` and `key-master.png`. Halving the large
  version broke thin lines into specks. Recipe: large 256 portrait first (1 generation, kept in `source/` for big moments), square crop close on the face (hood, bow or
  crown may run off the edge, but keep what makes them recognizable), then `edit_image_pixen` to 96x96 output: "Redraw this same portrait as clean, small, low resolution
  pixel art... hair becomes a few large smooth locks, no thin lines, no stray pixels" (1 generation). Then by hand in code: pupils, warts, broken edges.
  - **Bold dark inner lines on everyone** (Lexi): face, jaw, bangs and big locks have a dark navy or plum line like the Key Master's, following the lines of her sketch.
    **Ask for the ink in the first coloring from the pencil sketch** ("dark navy ink outlines everywhere... every pencil line becomes a dark navy ink line"), then again in
    the 96px redraw. Inking over a softly colored portrait failed four times on the Knight: recolored pixels were jagged, hand-drawn curves lost Lexi's bangs.
  - The Knight (approved 2026-12-29; 5 generations, 9 for both portraits) mixes two regenerations in code: lines, bangs, bow and ponytail from the 96px redraw of
    `source/knight-256-inked.png`, eyes, blush, nose and mouth from the sketch drawn straight at 96px. `source/knight-256.png` is the older soft version.
  - After the redraw, in code: set hair to the shared silver tones, add a dark navy rim (about 2px) around the outside, even out the skin, darken the brows, fill see-through holes.
  - **Teal background behind every portrait** (Lexi, 2026-12-29): `art/portraits/background.png`. Navy or violet hides the Knight's ribbon. Portraits stay transparent;
    the dialogue box draws the background.
  - Show Lexi new portraits next to the finished ones, at 96px, before saving.
  - Lexi draws portraits facing the way the character faces in the game (monsters left), so two speakers look at each other.
  - Pixen drifts on small things: check brow and mouth colors, pupils, invented patches, and bare skin where the sketch has beard. The Key Master's cloak stays wine red.

## Animation rules (enemies)
- `idle` loops; one-shots return to idle via the `animationend` handler. Loops are phase-locked to a shared clock
  (`phaseLock`) so re-renders never restart them.
- Attack → `atk`; the enemy's single biggest attack (if it has more than one attack value) → `smash` when present.
- Guard (`b`) → `guard`, else `yell`. Power-up/howl (`s`) → `yell`. Weak song (`w`) → `sing`. Heal (`h`) → `heal`.
- Half-HP summon (Rat King) → `summon`, then two Rat Vagrant sprites appear behind him.
- Hero dies → enemy plays `taunt` if it has one. Missing `hurt` → flash-and-shake. Missing `dead` → fade out.
- Phase-2 bosses: phase 1 plays `dead`, the screen flashes white, then phase 2 takes over.
- Killing blow: the hero's attack plays fully before the enemy's defeat (input locked meanwhile, `S.lock`).
- Hero card animations: see `heroAnimFor`. Ultimates use `ultatk`/`ultdef` when the hero has them, else atk/guard.

## Design state
- Knight weapon lines (all swords), cards swapped 2026-12-31 so the shield defends and the broadsword attacks:
  - `blade` = sword and shield (Rusted Blade to Dawnbreaker), the defender: Hide, then Shield Shove and Shield Slam; final passive Bulwark (+1 Block per Block card).
  - `shield` = the two-handed broadsword (Iron Broadsword to The Last Bastion), **no shield, the attacker**: Rusty Swing and Parry, then Slash and Riposte;
    final passive Oath (first hit each fight +4). The id is only a leftover: ids never change, because saves use them.
  - `spear` = the rapiers, ending in Guard Break (shatter up to 5 enemy Guard and deal that much damage).
  - Only cards, passives and blurbs moved. Elsewhere in these notes "Oath line" and "Bulwark line" (also the art folders) still mean the ART: sword and shield, and broadsword.
    The passives keep their names (Lexi, 2026-12-31). She switched two sword names, **only the names** (confirmed 2026-12-31): `blade`, the Dawnbreaker path, defends, and its third form is **The Truthteller**;
    `shield`, The Last Bastion path, attacks, and its third form is **The Oathkeeper**. Art folders (`oathkeeper`, `truthteller`), tools and older notes keep the
    old names: folder `oathkeeper` is the sword called The Truthteller, and the other way round. Use `noThe()` for names after "the" or "your".
  - Shield strikes (`sh:1` on Shield Shove, Shield Slam, Shield Bash) play `guard` with a step forward (`.bash`) while she holds the sword and shield, no
    generations; with any other weapon they play `atk`.
  - Casual bot, seed 1, before → after: maxed Heat 0 unchanged (84–87%). First clear, median run: sword and shield 15 → 12, broadsword 15 → 18, rapier 15 → 11.
    The starting weapon is now the safer one. Rechecked with the Ember bank, see below.
- **The Ember bank** (2026-12-31, branch `feature/ember-bank`; replaces XP and weapon mastery). Embers left at the end of a run go into that hero's bank (`h.bank`, Heat bonus included) and are
  spent in the pub. Nothing levels by itself. Code: end of `src/shop.js`; screens `train` and `smith` in `src/views.js`.
  - Training, at the quest master: level costs 6, 10, 14, ... (`trainCost`), then choose 1 of up to 3 upgrades. The offer is saved (`h.opts`), so leaving neither loses nor rerolls it. Closed once all upgrades are owned.
    The quest master offers Descend and Train; the door only leads out.
  - **Godfrey, the smith**: each weapon line on its own, 10, 25, 50 Embers for forms 2, 3, 4 (`FORGE`, `h.forms`). The rack still equips for free.
  - Locked cards (`LOCKED` in `src/data/weapons.js`): the Knight finds Bulwark, Execute and Adrenaline only while the sword and shield, broadsword or rapier is equipped at form 2 or better, as played (Bare Hands counts).
    Rogue and Mage find all three; dedicated cards for their six lines come later. So the Gambler's Skull sometimes offers the Knight 2 rare cards instead of 3.
  - Old saves are converted in `toBank` (`src/state.js`), once: a save with `forms` is done. Leftover XP and the mastery above each form's old threshold go to the bank.
  - Casual bot, seed 1, 100 saves of 60 runs, buying whatever is cheapest: median first clear run 13 (sword and shield), 15 (broadsword), 13 (rapier); halfway 35 / 26 / 25%; maxed Heat 0 82–85%, Heat 8 14–32%.
    Prices stayed as planned. **Buying only hero levels first** (`--split levels`) moves the first clear to run 20–21: watch how testers spend.
- Balance targets (decided 2026-11-10), full-clear rate by progress:
  fresh hero, first runs 0–10% (first clear after roughly 8–15 runs) · halfway through upgrades 30–50% ·
  maxed, Heat 0 80–90% (losses still possible) · maxed, Heat ~8 ~30% (where the old 30% target belongs) ·
  maxed, Heat 16 5–10% (bragging rights).
  The targets describe a player on their first few pickups, not Lexi (~100 runs in, plays like the expert bot and
  clears fresh saves on run 1–2). Tune against the casual (simple) bot; the expert (smart) bot is the skill ceiling.
- Tuning pass 2026-11-10 (Knight, sim seed 1; "casual" / "expert" = simple / smart bot):
  Floors 3–4 multipliers raised to HP ×1.3 / ×1.4, attack ×1 (were ×1.2 / ×1.25, attack ×0.9) in `DEEP`.
  Execute 14 → 10 (upgraded 20 → 14); Adrenaline now exhausts. Measured on a fresh Knight (expert bot), adding
  Adrenaline + Execute + 2 Flicks to the starting deck took clears from 14% to 64%; now 43%.
  Pact Heat: Hardened Foes 3 (now +15% HP), Mighty Bosses 1 (now +10%), Swift Foes 3, Cruel Tide 2,
  Bare Hands 2, Lean Times 2, Cursed Deck 1 (now 2 Fleas), Starved 1 (now also one fewer blessing), Tight Purse 2.
  All Pacts = Heat 17. Casual-bot results after the card changes: first clear on run 15–16; runs 1–10 1–2%;
  halfway 33–62%; maxed Heat 0 84–87%; Heat 8 median 22–29%; Heat 16 ~0%.
  Expert bot before the card changes: first clear ~run 4, maxed Heat 0 99%, Heat 8 74–89%, Heat 16 7–27%.
  Starved still measures as ~free (the bots skip most cards).
- Each class has one weapon style (Knight swords, Rogue daggers, Mage staves), 12 weapons = 3 lines × 4 forms.
  **The Rogue and The Mage are locked until the amulet is won once; then both join at the same time** (Lexi, 2027-01-01). Renown is gone: it only unlocked heroes. `unlocked` in `src/state.js` looks at `meta.clears`.
  Old saves without a win lose access to them until then, but keep their levels and Embers.
- More dungeons are planned beyond the current four floors. Balance targets are tuned against the four floors
  that exist; re-run the sims and re-check every target whenever a dungeon is added.
- Floor rules: Floor 2 Rising Tide (+1 enemy attack from turn 4), Floor 3 Falling Stone.
- Zero-cost cards (Quick Draw, Sidestep, Flick) never use a play and can be played at any point in the turn,
  including after both plays are spent (decided 2026-11-10).

## Art order (decided 2026-12-27)
1. The Knight's swords: done (2026-12-27). All 12 have their own art and full animation set.
2. Monsters and bosses: redo all 31, on every floor, so style and colors match the Knight (decided 2026-12-27, branch `art/monsters`).
   The Knight's original (`art/heroes/knight-paperdoll/source/original.png`) is the reference for outlines, shading and palette.
   - Shared look: very dark navy outlines, cool violet shadows, silver, muted gold trim. Navy cloth stays the Knight's. Floor 1's
     accent is wine red. Lexi approved Floor 1's line weight and colors (2026-12-27): match them on every floor.
   - Eyes: PixelLab gives monsters full eye outlines and flicked lashes, which Lexi rejected. Repaint them by hand from the Knight's
     eye: one thick dark lash on top, tall iris fading lighter toward the bottom, no outline at the sides or below.
     That is for people and rats. The Ghoulish Puppy keeps the eyes of his old art (dark plum with a pale shine); the Wandering Wisp
     and Ghost Moth use the same eyes with a smaller shine, because a big one looks hollow on a pale face.
   - Approved Floor 1 stills (2026-12-27): Dungeon Goblin, Rat King "the schemer" (lavender fur, dark-ringed eyes, crooked grin),
     Key Master (the deranged sewer hermit). The Rat Vagrant keeps his eyepatch.
     All 8 Floor 1 stills are approved. The Rat King's legs were regenerated by PixelLab (hand-drawing them looked wrong). Check on every still that both feet stand on the ground.
   - Monster animation: same recipe as the Knight (first and last frame = the still). Monsters strike LEFT, toward the Knight. Cleaned
     256 frames go in `art/enemies/source/floor1/frames/`. Big reactions get speed lines from PixelLab: remove the loose specks.
   - Floor 1 is fully animated and in the game (2026-12-27; 74 generations for 8 monsters, eight redos). Lessons:
     - Leave about 40px of empty space on the left of a still before animating a reach or a fall, or the weapon gets cut off. The game canvas
       can be wider than tall (`w:148,h:128`); extra room goes on the left so the monster stays in place.
     - Lunges that stay in place get a few pixels of leftward shift per frame in code (moth, puppy). No generations needed.
     - "Swipe" drew a giant slash; "stretches his arm straight out to the left, the dagger pointing level" worked. Say which hand keeps what:
       the Rat King's flail turned into a different weapon when he raised it.
     - **Best recipe for a strong attack** (Key Master and Rat King, 2 generations each): first draw the moment of the hit with `edit_image_pixen`
       ("Change only his pose: he lunges toward the left..."), then animate 8 frames from the still to that picture. In code: hold the hit for 4 frames, then
       step back through frame 1 to the still. Use this for every attack from now on. Check the size: the Rat King came out at 83%,
       so his still was shrunk to match and the finished frames scaled back up. Drop any frame with a slash effect.
     - `pad` in `EANIM` = empty pixels on the left of a wide canvas; it keeps the shadow under the monster.
     - Defeats play at 220ms a frame, so keep 8-11 of the 16 frames. Flying monsters sink to the floor over the defeat.
     - Regular monsters `--scale 0.5`, Rat King 171 canvas. `drop` is the empty space under the feet minus 3px.
   - **Floor 2 accent: deep teal** (2026-12-27), with silver and muted gold. All 9 stills approved, fully animated and in the game
     (81 generations; sources and 256 frames in `art/enemies/source/floor2/`). Lessons:
     - Lil Ooze has a fish skeleton inside, no coin, no purple. The arena floor is the same teal, so he was lightened to sea green in code.
       Check every still against its floor's background color.
     - Lexi likes the lashes on the Drowned Saint: keep them. This is the exception to the no-lashes rule.
     - Every attack is hit pose first, then 8 frames toward it. Put the hit pose's feet on the still's ground line before animating.
     - Defeats: say "sinks straight down". "Folds down" made a somersault, and the crab floated up twice, so his is his hurt crouch joined to a fallen ending.
     - `drop` and `feet` in `EANIM` are both the empty space under the feet: `drop` puts the monster on the Knight's ground line, `feet` puts the
       shadow under it.
     The Choirmaster is a woman: a drowned spirit in torn choir robes with a baton and hymn book (Lexi's direction; replaces the planned sheet).
     The Saint Unveiled keeps wine red so phase 2 feels like a shock. The Reliquary Crab carries a small gold reliquary on its shell.
   - New people: start `edit_image_pixen` from the Knight's original ("same big head and small body chibi proportions"), mirrored so they face left.
     Starting from the Key Master gave a small head and a tall, realistic body.
   - **Floor 3: sandstone and rust, turquoise glow. Floor 4: orchid, silver lavender, dark violet** (2026-12-28). Stills in
     `art/enemies/source/floor3/` and `floor4/` (26 generations). All stills approved.
     - **Floor 3 is fully animated and in the game** (2026-12-28; 58 generations for 7 monsters). **So is Floor 4** (60 generations for 7 monsters).
     - Curses (`c`) play `sing`, like weakening songs. The Hollow Kodama and the Ruin Shaman have it.
     - Glow prompts ("eyes glow", "a glow spreads over her") flooded the Shaman's whole hair or body with color: those frames were dropped or blended back in code.
       Ask for a glow only on a small named part. Flames, lightning and roots are loose pieces, so the speck cleaner must not remove them.
     - Pose words are taken literally: antlers "like lances" gave the stag two metal lances. Say what the head does ("nose points down, forehead faces left").
     - Give wide monsters free space on the right too: the pixies' wings were cut off when they pulled back, so that move was redone.
     - Flying monsters: `drop` and `feet` are smaller than the empty space under them, so they hover above their shadow; in the defeat they sink to the floor.
     - Reducing a strip to one palette can swallow small colors (the Changeling's gold eyes turned orange): keep the original color where the reduction is far off.
     - The wilted Corpse Bloom came out orange and was recolored to faded mauve in code.
     - Rattrick faints like a bad actor when he loses, still grinning. The Fairy King guards with his folded wings.
     - Defeats drift sideways or upward even with "straight down" (kodama, Ruin Sentry): pin every frame to the ground line and re-center it in code.
     - **A rat on every floor** (Lexi, 2026-12-28): Rat Vagrant and Rat King, Rat Zealot, Rat Warlock, Rattrick, The Rat Fairy.
     - Lineup changes; the internal ids stay, and each takes over the old monster's moves. In the game: rubble = Rat Warlock, glyph = Hollow Kodama,
       golem = The Dryad (Floor 3 miniboss; Stoneskin is now Barkskin). thornsprite = Corpse Bloom (now a regular monster; the Thorn Sprite is gone), bloom = Rattrick, The Rat Fairy (Floor 4 miniboss).
     - Rattrick is a he: the ultimate rejection of the Rat King. Happy, flamboyant, cute, a silly trickster. Nothing sinister in his face. Final still: `floor4/rattrick.png`
       (white rat, magenta hat and coat, butterfly wings, star wand, dainty paws, big tail).
     - Lexi rejected "tribal" looks (crest, spear, loincloth) and cute smiles. The Dryad is calm and elegant: root gown, leaf circlet, no club.
     - The Grave Robber holds one long shovel with both hands, gripping the handle properly. Check this in every animation frame.
     - Recolored in code: lavender skin (Changeling, Fairy King), rust hair and pale wood skin (Dryad, who came out with the Knight's silver hair).
   - Restyle or redesign = `edit_image_pixen` on an old idle frame doubled to 256 (1 generation), which keeps proportions and pixel size
     consistent. Characters made from text alone (`create_image_pixen`) came out bigger, smoother and off style.
     256 stills: `art/enemies/source/floor1/`. New designs: Dungeon Goblin (hooded, dagger) and Key Master (old sewer hermit with a
     giant key). Lexi approves the stills of a floor before anything is animated.
3. Smaller pieces that round the game out (Lexi, 2026-12-28), in this order: backgrounds, opening screen, icons, portraits and dialogue.
   - **Backgrounds: done for all four floors** (2026-12-28, branch `art/backgrounds`, 9 generations). Floor 1 was redone too, so they are one set.
     - `create_image_pixen` at 560x240, all with one shared prompt: side view, empty scene, "a deep, wide floor of large flagstones seen in perspective
       covers the whole bottom quarter", a calm dark middle, dark navy outlines, violet shadows, plus the floor's colors. Without the deep floor, feet stand on its edge.
     - They are shown at their real size and never scaled, so their pixels match the characters'. A phone shows only the middle 356px; wide screens show up to 526px.
       Keep the area behind the enemy (right of the middle) quiet.
     - `python3 tools/backgrounds.py` builds `floorN.png` and `floorN-fx.png` (4 frames of only the moving pixels) from `source/`. Color fixes and movement
       (torches, candles, turquoise lights, lanterns) are all made there in code, no generations.
     - Floor 3 has plants breaking through (Lexi): ivy, ferns, moss, roots, a rust-leaved tree at the far right (wide screens only).
       "Rusty stains" looked like blood: ask for dry, clean stone with plain cracks.
     - Floor 1 monsters now have `feet`, so they stand on their shadows.
   - **Interface: the "Relic" look** (Lexi picked it 2026-12-28 over parchment and silver-glass versions; branch `feature/relic-ui`, no generations).
     Goal: Game Boy Advance / DS era, not 8-bit. Navy panels, beveled gold frames with corner studs, like the sword tiles.
     - `python3 tools/ui_art.py` draws everything in `art/ui/` (frames, cards, card back, piles, gems, wall). Change colors there, not in PNGs.
       One art pixel = one screen pixel. Frames are `border-image` with slice 8.
     - Lettering: Jersey 15, sentence case. **No gothic lettering** and no all-capitals text (Lexi).
     - One dark theme only; the old cream page and the light/dark switch are gone.
     - Health bars sit inside the scene, statuses under them. The enemy's next move is an icon and number above its head (beside it for tall
       enemies). `head:[x,y,left]` in `EANIM` = middle of the head, height of the top, left edge of the head; measure it for every new monster.
     - The information box is 116px so a 96px square portrait fits (Lexi). On screens under 695px tall it is 76px in fights; dialogue should still use the
       full height there, over dimmed cards.
     - Cards are 104x176 pictures: ivory stock (gold = rare), name ribbon, cost in the gem, parchment text. Red attack, blue defend, amber skill,
       purple boon, gray curse, gold ultimate, split = duo. The hand overlaps in an arc and scrolls from 5 cards on. Text must fit six lines of 14px: about 65 letters.
   - **Icons: Lexi draws them, Claude inks and colors them in code** (2026-12-28, branch `art/icons`; no generations in the final set).
     - The 14 card icons are in the game: flame = Ashka, burn and Embers; eye = Mora, Weak and Exposed cards; sela; rose = Brier and Thorns;
       anvil = Kest and Strength; attack (star); shield; heal (cross, any healing that isn't Sela's); feather = Adrenaline; target = Focus;
       skull = elites, bosses, pacts; curse; multi (two stars) = several hits; card = draw. HP uses the heart from Sela's charm.
     - They are **symbols**, like the loading flame, not little illustrations. Two PixelLab sets were rejected (24 generations): a flat one looked like
       MS Paint (thin even outline, wobbly lines), a textured one lost the sketches. Pixen coloring clean ink (3 more) kept the shapes but dropped Mora's
       rays and drifted in color from icon to icon.
     - Recipe for a new icon: trace the pencil sketch as clean, balanced curves in `tools/icons.py`, show Lexi the plain ink first, color last.
       Navy outline 2px, heavier at the lower right; light from the top left; two or three flat colors per part; one glow. No texture.
     - `python3 tools/icons.py` redraws each icon at its ring size (72 canvas, `SCALE` = how much of it is used) and makes 36 (doors, lists), 30 (duo cards)
       and 18px (statuses, enemy moves). Add new names to `SCALE` there and to `ICONART` in `src/art.js`.
   - **Cards: the symbol sits in a gold ring** over dark rays in the card type's color (Lexi picked it 2026-12-28 over ivory paper and plain navy).
     The old bright, dotted window fought the icons. Duo cards have two smaller rings (`DUO_RINGS` in `tools/ui_art.py`; same spots in `.card .art.two`),
     rares and ultimates have gold stock and four studs on the ring. Icons need clear space inside the ring: never fill it.
   - **Door and status icons** (Lexi's second sheet, 2026-12-28; same recipe, `SMALL` in `tools/icons.py`, only 36 and 18px): weak = broken sword (Weak status and
     weakening songs), door = eclipse sun (strange room), well = stone ring (also Rising Tide), purge = sliced card, key = skull key (miniboss), shop = scales
     (an Ember against a card). The snowflake stays only as the Mage frost staffs' weapon icon.
     - Still old 8x8 icons: the six trinkets, and Rogue and Mage weapon tiles.
4. Hairstyles last: every style needs its own set for every sword, so one style across all 12 swords is about 230 generations.

## Open threads
- No hero has ultimate rows now; ultimates play attack or guard. Rogue Brier weapon idea: thorns deal damage before the enemy attacks.
- Balance with the Ember bank (2026-12-31): halfway is a little low for the broadsword (~26%) and the rapier (~25%), target 30–50%.
  Heat 16 is ~0% for the casual bot (target 5–10%). Rogue and Mage not re-checked since the pass.
- Hosting: Netlify (`netlify.toml`, production = main, previews per PR). Previews confirmed working
  on PR 3 (2026-12-27); the claude.ai artifact can be retired as the playtest link.
- Repo visibility (decided 2026-11-10): public for now, since the game is mainly for Lexi; this makes branch
  protection free. If we decide to launch, switch to private + GitHub Pro. Everything in the repo, notes and
  history included, is publicly readable until then.
