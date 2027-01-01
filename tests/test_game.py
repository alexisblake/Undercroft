"""Undercroft smoke tests. Run: python3 tests/test_game.py  (needs: pip install playwright && playwright install chromium)

Checks that the game loads with no errors, every art file exists, every sprite strip
matches its frame count, every animation actually plays and hands back to idle, 0-cost cards are free,
the finishing blow plays before the enemy dies, and every enemy can be fought.
"""
import asyncio, functools, http.server, os, re, sys, threading
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILS = []

def check(ok, msg):
    print(('  ok   ' if ok else '  FAIL ') + msg)
    if not ok:
        FAILS.append(msg)
        if os.environ.get('GITHUB_ACTIONS'): print('::error::' + msg.replace('\n', ' ')[:900])   # shows on the pull request

def serve():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def end_headers(self):
            self.send_header('Cache-Control', 'no-store'); super().end_headers()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]

AUDIT = """() => {
  const out = [], box = document.createElement('div');
  box.style.cssText = 'position:fixed;left:0;top:0;width:128px'; document.body.appendChild(box);
  for (const k in EANIM) for (const a in EANIM[k].anims) {
    box.innerHTML = eanimHTML(k, a); const e = box.firstChild, n = EANIM[k].anims[a].n;
    const name = getComputedStyle(e).animationName;
    let back = 'n/a';
    if (a !== 'idle' && a !== 'dead') {
      e.dispatchEvent(new AnimationEvent('animationend', {bubbles: true}));
      back = getComputedStyle(e).animationName === 'run' + EANIM[k].anims.idle.n ? 'idle' : 'STUCK';
    }
    out.push([k, a, name === 'run' + n, back]);
  }
  for (const k in ART) for (let t = 0; t < (ART[k].sets ? 4 : 1); t++) if (ART[k].anims) { run.wtier = t; for (const a in ART[k].anims) {
    box.innerHTML = stripHTML(k, '', '', a); const e = box.querySelector('.strip') || box.firstChild;
    out.push([k, a, getComputedStyle(e).animationName === 'run' + ART[k].anims[a].n, 'n/a']);
  } }
  box.remove(); return out; }"""

DIMS = """async () => {
  const L = [], bad = [];
  for (const k in EANIM) { const E = EANIM[k]; for (const a in E.anims) L.push([k, a, E.anims[a], E.w / E.h]); }
  for (const k in ART) { const A = ART[k]; for (const [f, set] of A.sets ? Object.entries(A.sets) : A.anims ? [['', A.anims]] : []) for (const a in set) L.push([k + ' ' + f, a, set[a], A.w / A.h]); }
  for (const [k, a, s, r] of L) { const im = new Image(); im.src = s.src; await im.decode().catch(() => {});
    if (Math.abs(im.naturalWidth / im.naturalHeight - s.n * r) > 0.01) bad.push(k + '/' + a); }
  return [L.length, bad]; }"""

async def main():
    port = serve(); url = f'http://127.0.0.1:{port}/index.html'
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 390, 'height': 760})
        errs, missing = [], []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('response', lambda r: missing.append(r.url) if r.status >= 400 and '/art/' in r.url else None)
        await pg.goto(url)
        await pg.wait_for_function("typeof S!=='undefined' && S.screen==='title' && !!document.querySelector('.opening')", timeout=60000)
        await pg.click('[data-act="begin"]'); skipped = await pg.evaluate("()=>S.landed===1&&S.screen==='title'")   # one tap skips the way down, one goes inside
        await pg.click('[data-act="begin"]'); await pg.wait_for_function("S.screen==='home' && !!document.querySelector('.pub')", timeout=5000)
        await pg.evaluate("()=>{meta.scenes=Object.fromEntries(Object.keys(SCENES).map(k=>[k,1]))}")   # the other tests start in the fight itself
        await pg.evaluate("()=>{S.strollNext=Infinity}")   # nobody strolls by chance during the tests
        print('Load'); check(not errs, f'no script errors on load {errs[:2]}'); check(not missing, f'all art files found {missing[:3]}'); check(skipped, 'the opening comes first; one tap skips the way down, the next one opens the pub')

        print('The opening')
        bad = []
        for w, h in [(360, 640), (390, 844), (440, 956), (1200, 860)]:
            await pg.set_viewport_size({'width': w, 'height': h})
            r = await pg.evaluate("""()=>{S.screen='title';S.landed=0;render();const q=s=>document.querySelector('.opening '+s).getBoundingClientRect(),d=document.createRange();d.selectNodeContents(document.querySelector('.opening h1'));
              const a=d.getBoundingClientRect(),top=q('.scene').top;land();const s=q('.scene'),t=q('.tap'),roof=s.top+838;return [a.left>=8&&a.right<=innerWidth-8&&a.top>0&&a.bottom<innerHeight,Math.abs(top)<1,Math.abs(s.bottom-innerHeight)<1,innerWidth>448||(s.left<=0&&s.right>=innerWidth),t.top>=0&&t.top<roof]}""")
            if not all(r): bad.append([w, h, r])
        check(not bad, f'title, street and "Tap to start" sit right on every screen size {bad}')
        await pg.set_viewport_size({'width': 390, 'height': 760})
        sizes = await pg.evaluate("""async()=>{const out=[];for(const [k,w,h] of [['pic',448,1440],['stars',1792,860],['windows',1792,230],['smoke',768,104],['sign',512,64],['grate',448,108]]){const im=new Image();im.src=OPENING[k];await im.decode();if(im.width!==w||im.height!==h)out.push(k);}return out}""")
        await pg.evaluate("()=>{S.screen='title';S.landed=0;render()}"); await pg.wait_for_function("S.landed===1", timeout=12000)
        await pg.click('[data-act="begin"]'); await pg.wait_for_function("S.screen==='home'", timeout=5000)
        again = await pg.evaluate("()=>{S.screen='board';S.tab='news';render();document.querySelector('[data-act=\"home\"]').click();return S.screen}")
        check(not sizes and again == 'home', f'the view comes down by itself, and going back to the pub does not replay it {sizes} {again}')

        print('Sprite strips')
        n, bad = await pg.evaluate(DIMS); check(not bad, f'{n} strips match their frame counts {bad[:5]}')

        print('Animations')
        await pg.evaluate("()=>{startRun('runaway');enter({kind:'fight',mon:'rats'})}")
        rows = await pg.evaluate(AUDIT)
        dead = [f'{k}/{a}' for k, a, ok, _ in rows if not ok]
        stuck = [f'{k}/{a}' for k, a, _, back in rows if back == 'STUCK']
        check(not dead, f'{len(rows)} animations all play {dead[:6]}')
        check(not stuck, f'one-shot animations return to idle {stuck[:6]}')

        print('Knight art follows the sword')
        looks = await pg.evaluate("()=>{const o=[];for(const [w,t] of [['blade',0],['blade',1],['blade',2],['blade',3],['shield',0],['shield',1],['shield',2],['shield',3],['spear',0],['spear',1],['spear',2],['spear',3]]){run.weapon=w;run.wtier=t;o.push(weaponLook('runaway'));}run.weapon='blade';run.wtier=0;return o}")
        check(looks == ['rusted-blade', 'knights-sword', 'oathkeeper', 'dawnbreaker', 'iron-broadsword', 'wardens-broadsword', 'truthteller', 'the-last-bastion', 'rapier', 'duelists-rapier', 'seventh-cloud', 'sky-piercer'], f'each form shows its own set {looks}')
        swap = await pg.evaluate("""()=>{const W=WEAPONS.runaway,names=(w,t)=>Object.keys(w.kits[t]).map(c=>CARDS[c].n).join(),keep=run.weapon,seen={};
          for(const w of ['blade','shield','spear']){run.weapon=w;seen[w]=['shove','slam','shove+','slam+','bash','slash','riposte','rusty','parry'].map(c=>heroAnimFor(CARDS[c],1)).join();}run.weapon=keep;
          return {kits:[0,1].map(i=>[0,1,2].map(t=>names(W[i],t))),pass:[W[0].pass.bulwark,W[1].pass.oath],src:[CARDS.slash.src,CARDS.riposte.src],seen}}""")
        check(swap['kits'] == [['Hide,Shield Slam', 'Shield Shove,Shield Slam', 'Shield Shove+,Shield Slam+'], ['Rusty Swing,Parry', 'Slash,Riposte', 'Slash+,Riposte+']]
              and swap['pass'] == [1, 4] and set(swap['src']) == {'Warden\u2019s Broadsword'}, f'the shield cards belong to the sword and shield, the cuts to the broadsword {swap["kits"]} {swap["pass"]} {swap["src"]}')
        check(swap['seen']['blade'] == 'guard,guard,guard,guard,guard,atk,atk,atk,atk' and set(','.join([swap['seen']['shield'], swap['seen']['spear']]).split(',')) == {'atk'}, f'shield cards strike with the shield, and only when she has one {swap["seen"]}')
        bash = await pg.evaluate("""()=>{run.weapon='blade';const f=run.fight;f.plays=9;f.m.hp=f.m.max=99;f.m.blk=0;f.hand=['shove','slash'];play(0);const a=!!document.querySelector('.fig.me .bash .anim-guard');play(0);return [a,!!document.querySelector('.fig.me .bash')]}""")
        check(bash == [True, False], f'a shield strike steps toward the enemy, a slash does not {bash}')

        print('Rogue and Mage base sets')
        got = await pg.evaluate("""async()=>{const out={sets:[],bad:[]},px=async u=>{const im=new Image();im.src=u;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);return [x.getImageData(0,0,c.width,c.height).data,im.width];};
          for(const k of ['cutpurse','ashbound']){const s=ART[k].sets.base;out.sets.push(MASK_ROWS.every(a=>s[a]&&s[a].n===SET_FRAMES[a])&&Object.keys(s).length===13);
            const [m,mw]=await px(s.idle.mask);
            for(const an of ['idle','breathe','atk','fire','dead'])for(const [part,lo,hi] of [['hair',201,255],['skin',41,100],['outfit',21,40]]){let u;const row=MASK_ROWS.indexOf(an);
              for(let i=0;i<300&&!(u=tint(k,{[part]:3},s[an].src,s.idle.mask,-128*row,()=>[])).startsWith('data:');i++)await new Promise(r=>setTimeout(r,10));
              const [a,w]=await px(s[an].src),[b]=await px(u);let hit=0,leak=0;
              for(let i=0;i<a.length;i+=4)if(a[i]!==b[i]||a[i+1]!==b[i+1]||a[i+2]!==b[i+2]){const q=i/4,v=m[((row*128+Math.floor(q/w))*mw+q%w)*4];v>=lo&&v<=hi?hit++:leak++;}
              if(leak||hit<40*s[an].n)out.bad.push([k,an,part,hit,leak]);}}
          return out;}""")
        check(got == {'sets': [True, True], 'bad': []}, f'both have all 13 animations, and style colors stay on hair, skin and clothes {got}')

        reach = await pg.evaluate("""async()=>{const o={},s=ART.cutpurse.sets.base;for(const an of ['idle','atk']){const im=new Image();im.src=s[an].src;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=128;const x=c.getContext('2d');x.drawImage(im,0,0);const a=x.getImageData(0,0,c.width,128).data;
          o[an]=Array.from({length:s[an].n},(_,f)=>{let r=0;for(let y=0;y<128;y++)for(let q=0;q<128;q++)if(a[(y*c.width+f*128+q)*4+3]>127)r=Math.max(r,q);return r;});}return o;}""")
        check(max(reach['idle']) < 80 and max(reach['atk']) > 100 and reach['atk'][-1] < 80, f'the Rogue draws her daggers back in after a stab, and rests that way {reach}')

        print('Weapon tiles and style screen')
        got = await pg.evaluate("""async()=>{const out={};S.wh='runaway';S.screen='arms';render();const im=[...document.querySelectorAll('.wtile')];await Promise.all(im.map(i=>i.decode()));out.tiles=im.map(i=>i.naturalWidth);
          S.wh='cutpurse';render();out.rogue=document.querySelectorAll('.wtile').length;out.still=[];for(const k of ['runaway','cutpurse']){S.cust=k;S.screen='custom';render();out.still.push(!!document.querySelector('.cust .anim-idle')&&!document.querySelector('.cust .anim-spin'));}
          S.screen='home';render();return out;}""")
        check(got == {'tiles': [64, 64, 64], 'rogue': 0, 'still': [True, True]}, f'each Knight line has its tile, and heroes stand still on the style screen {got}')

        print('The pub')
        got = await pg.evaluate("""async()=>{const out={},save=JSON.stringify(meta),wait=ms=>new Promise(r=>setTimeout(r,ms)),tap=q=>document.querySelector(q).click(),v=()=>document.getElementById('pubview');meta.clears=0;meta.hero='runaway';hs('runaway').level=30;S.cast=null;
          const people=()=>[...document.querySelectorAll('.pub .who[data-who]')].map(e=>e.classList[2]+' '+e.classList[1]).sort().join();
          S.screen='home';S.pubX=null;render();out.right=v().scrollLeft>v().scrollWidth-v().clientWidth-2;out.start=people();
          v().scrollLeft=0;await wait(60);tap('[data-act="pick:ashbound"]');out.locked=meta.hero==='runaway'&&document.querySelector('.pubbox').textContent.includes('won the amulet')&&!!document.querySelector('.who.ashbound.shut')&&!!document.querySelector('.who.cutpurse.shut');tap('[data-act="pick:cutpurse"]');out.locked=out.locked&&meta.hero==='runaway';startRun('cutpurse');out.locked=out.locked&&S.screen==='home';hs('runaway').level=1;meta.clears=1;S.locked=0;render();out.locked=out.locked&&!document.querySelector('.who.shut');v().scrollLeft=0;await wait(60);
          out.stays=v().scrollLeft===0;tap('[data-act="pick:cutpurse"]');for(let i=0;i<150&&pubBusy();i++)await wait(100);out.rogue=people();out.saved=JSON.parse(localStorage.getItem(SAVE_KEY)).hero;
          out.goes=[];for(const [q,s] of [['[data-act^="arms:"]','arms'],['[data-act^="cust:"]','custom'],['[data-act="board"]','board']]){tap(q);out.goes.push(S.screen===s&&(s==='board'||(S.wh==='cutpurse')));if(s==='board')for(const t of ['rules','cards','news']){tap(`[data-act="tab:${t}"]`);out.goes.push(app.textContent.length>300);}tap('[data-act="home"]');}
          tap('[data-act="ask:master"]');out.goes.push(!!document.querySelector('.pubbox [data-act="pact:cutpurse"]'));tap('.pubbox [data-act="train:cutpurse"]');out.goes.push(S.screen==='train'&&S.th==='cutpurse');tap('[data-act="home"]');
          tap('[data-act="leave"]');out.door=S.screen==='home'&&S.cast.cutpurse.pose==='walk';tap('.pub .room');out.stay=S.screen==='map';tap('[data-act="pact:cutpurse"]');tap('[data-act="start:cutpurse"]');out.run=S.screen+' '+run.hero;S.screen='home';S.ask=0;
          hs('runaway').level=5;out.box=[];const fits=n=>{const b=document.querySelector('.pubbox'),l=b.querySelector('.lines');if(l.scrollHeight>b.clientHeight-8||l.scrollWidth>b.clientWidth)out.box.push(n);};
          for(const k in HEROES)for(const nm of ['','Wwwwwwwwwwwwww']){hs(k).name=nm;meta.hero=k;for(const wait of [0,2]){hs(k).pending=wait;hs(k).bank=9999;for(const m of ['','master','more']){S.ask=m==='more'?0:m;S.more=m==='more';render();fits(k+m+nm+wait);}}}S.ask=S.more=0;
          // chosen colors: they stay on the masked pixels, and never move the picture
          const px=async u=>{const im=new Image();im.src=u;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);return [x.getImageData(0,0,c.width,c.height).data,im.width,im.height];};out.tint=[];
          for(const k of ['runaway','ashbound'])for(const pose of ['standing','seated','walk','rise','behind','away']){const p=PUB.heroes[k][pose];if(!p)continue;let u;for(let i=0;i<300&&!(u=tint(k,{hair:3},p.src,p.mask,0,()=>[])).startsWith('data:');i++)await wait(10);
            const [a,w,h]=await px(p.src),[b]=await px(u),[m]=await px(p.mask);let leak=0,hit=0;for(let i=0;i<a.length;i+=4)if(a[i+3]>200&&(a[i]!==b[i]||a[i+1]!==b[i+1]||a[i+2]!==b[i+2]))m[i]>200?hit++:leak++;if(leak||hit<1500||h!==192||w!=={standing:384,seated:192,walk:192*WALK,rise:192*RISE,behind:384,away:192*AWAY}[pose])out.tint.push([k,pose,leak,hit,w,h]);}
          meta=JSON.parse(save);S.pubX=null;render();return out;}""")
        check(got['right'] and got['stays'] and got['start'] == 'ashbound seated,cutpurse seated,runaway standing' and got['rogue'] == 'ashbound seated,cutpurse standing,runaway seated' and got['saved'] == 'cutpurse',
              f'it opens at the hearth, and tapping a hero at the table swaps them {got}')
        check(got['locked'] and all(got['goes']) and got['stay'] and got['door'] and got['run'] == 'fight cutpurse', 'Rogue and Mage are locked until the first win, whatever the levels; rack, mirror, notice board and door all work')
        check(not got['box'] and not got['tint'], f"the box never overflows, and style colors stay on hair {got['box'][:4]} {got['tint']}")
        for w, h in [(360, 640), (390, 844), (1200, 860)]:
            await pg.set_viewport_size({'width': w, 'height': h}); await pg.evaluate("()=>{S.pubX=null;render()}")
            hidden = await pg.evaluate("()=>[...document.querySelectorAll('.pub .spot')].filter(e=>{e.scrollIntoView({inline:'center',block:'nearest'});const r=e.getBoundingClientRect(),t=document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2);return t!==e}).map(e=>e.getAttribute('aria-label'))")
            check(not hidden, f'everything in the pub can be tapped at {w}x{h} {hidden}')
        await pg.set_viewport_size({'width': 390, 'height': 760})

        print('Walking in the pub')
        got = await pg.evaluate("""()=>{const out={bad:[]},on=S.pubOn;meta.clears=1;S.screen='home';S.pubX=null;S.cast=null;render();S.pubOn=1;   // the clock is turned by hand here
          const run=()=>{let n=0;while(pubBusy()&&n++<4000){pubMove(16);const c=S.cast.runaway;if(c.pose==='walk'&&c.x<CORNER[0]-1&&c.y>BACK+1)out.bad.push(['through the table',Math.round(c.x),Math.round(c.y)]);}return n<4000;};
          for(let x=-40;x<820;x+=95)for(let y=150;y<720;y+=60){const p=spotFor(x,y);send('runaway',p);const c=S.cast.runaway;if(!run()||Math.hypot(c.x-p[0],c.y-p[1])>.01||c.pose!=='standing')out.bad.push(['not there',x,y,c.x,c.y,c.pose]);
            if((Math.abs(p[0]-582)<66&&p[1]<500)||p[0]<FLOOR.l||p[0]>FLOOR.r||p[1]<FLOOR.t||p[1]>FLOOR.b)out.bad.push(['bad spot',x,y,p]);}
          // from behind: at the wall things, and while walking mostly upward; never on the way down or sideways
          const strips=(to)=>{const s=new Set();send('runaway',to);let n=0;while(pubBusy()&&n++<4000){s.add(pubFrame('runaway').strip);pubMove(16);}return [...s,pubFrame('runaway').strip].join();};
          strips([430,590]);out.turns=[strips([440,460]),strips([430,590]),strips([700,590]),strips(PUBDOOR),strips([255,428]),strips([70,430]),strips([400,446])].join(' ');
          pickHero('cutpurse');run();render();const seated=S.cast.runaway;out.sits=seated.pose==='seated'&&seated.seat===0&&S.cast.cutpurse.pose==='standing';
          pickHero('runaway');const poses=new Set();let n=0;while(pubBusy()&&n++<4000){pubMove(16);poses.add(S.cast.runaway.pose);const F=pubFrame('runaway');if(F.strip==='rise'&&F.top+F.h>EDGE)out.bad.push(['legs through the table',F.i]);}
          out.up=[...poses].join()==='rise,walk,standing'&&S.cast.runaway.x===HEARTH[0]&&S.cast.cutpurse.pose==='seated';
          S.pubOn=0;S.cast=null;S.pubX=null;render();return out;}""")
        check(not got['bad'] and got['sits'] and got['up'], f"every tap on the floor is reached around the table; heroes sit down and get up {got['bad'][:4]} {got['sits']} {got['up']}")
        check(got['turns'] == 'away,standing walk,standing walk,standing away,behind walk,behind walk,behind walk,standing', f"heroes turn their backs walking up and at the wall {got['turns']}")
        box = await pg.evaluate("()=>{const r=document.querySelector('.pub .room').getBoundingClientRect();return [r.left,r.top]}")
        await pg.mouse.click(box[0] + 440, box[1] + 540); await pg.wait_for_function("S.cast.runaway.y===540&&!pubBusy()&&S.follow===0", timeout=8000)
        await pg.evaluate("()=>document.querySelector('.pub .room').dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:document.querySelector('.pub .room').getBoundingClientRect().left+60,clientY:document.querySelector('.pub .room').getBoundingClientRect().top+430}))")
        await pg.wait_for_function("S.cast.runaway.x===60&&!pubBusy()&&S.follow===0", timeout=12000)
        cam = await pg.evaluate("()=>document.getElementById('pubview').scrollLeft")
        await pg.evaluate("()=>{meta.clears=0;S.cast=null;S.pubX=null;S.ask='master';render();document.querySelector('[data-act=\"start:runaway\"]').click()}"); await pg.wait_for_timeout(150)
        way = await pg.evaluate("()=>S.screen+S.cast.runaway.pose"); await pg.mouse.click(200, 300)
        check(cam == 0 and way == 'homewalk' and await pg.evaluate("()=>S.screen==='fight'&&!S.leaving&&!S.cast"), f'a tap moves her and the view follows; a second tap skips the way to the door {cam} {way}')

        got = await pg.evaluate("""async()=>{const wait=ms=>new Promise(r=>setTimeout(r,ms)),out={},R=S.cast=null;S.screen='home';S.ask='master';S.pubX=0;render();S.pubOn=1;
          const btn=document.querySelector('[data-act^="start:"]'),turn=f=>{let n=0;const p=k=>S.cast[k].pose;while(pubBusy()&&n++<4000&&!(f&&f())){const b={};for(const k in S.cast)b[k]=p(k);pubMove(16);for(const k in S.cast)b[k]===p(k)?pubDraw(k):pubRedraw(k);}};
          S.strollNext=0;stroll();out.shut=!S.stroll;meta.clears=1;const luck=Math.random;Math.random=()=>0;      // locked heroes stay seated; after a win the first one at the table gets up
          S.strollNext=0;stroll();out.up=S.stroll&&S.stroll.k==='cutpurse'&&S.cast.cutpurse.pose==='rise'&&S.cast.ashbound.pose==='seated';
          turn();const c=S.cast.cutpurse;out.away=c.pose==='standing'&&c.seat===0&&!!document.querySelector('.who.cutpurse.'+(looksAt(c.x,c.y)?'behind':'standing'));stroll();S.stroll.until=1;stroll();turn();
          out.back=S.cast.cutpurse.pose==='seated'&&!!document.querySelector('.who.cutpurse.seated');stroll();out.done=!S.stroll;
          out.box=btn.isConnected&&btn===document.querySelector('[data-act^="start:"]');
          // picked while she is out: she goes to the hearth, and the Knight takes her chair
          S.strollNext=0;stroll();turn(()=>S.cast.cutpurse.pose==='walk');pickHero('cutpurse');stroll();turn();const p=S.cast;
          out.swap=!S.stroll&&p.cutpurse.x===HEARTH[0]&&p.cutpurse.seat===null&&p.runaway.pose==='seated'&&p.runaway.seat===0;
          pickHero('runaway');Math.random=luck;meta.clears=0;S.strollNext=Infinity;S.pubOn=0;S.ask=0;S.cast=null;S.pubX=null;render();return out;}""")
        check(all(got.values()) and len(got) == 7, f'heroes at the table stroll and come back, and the box stays untouched {got}')

        print('The map')
        got = await pg.evaluate("""()=>{const out={},keep=JSON.stringify(meta),tap=q=>document.querySelector(q).click(),txt=()=>document.querySelector('.pubbox').textContent;
          meta=freshMeta();meta.scenes={quest:1,godfrey:1,delving:1};S.screen='home';S.cast=null;S.ask=0;render();tap('[data-act="leave"]');S.leaving();out.open=S.screen==='map'&&S.place==='undercroft'&&txt().includes('The Underbelly')&&txt().includes('Amulets won: 0')&&!txt().includes('Heat');
          const shut=[...document.querySelectorAll('.pin')].filter(b=>b.getAttribute('aria-label')==='Locked place');out.locked=[shut.length,document.querySelectorAll('.mapv .tag').length];
          shut[0].click();out.shut=txt().includes('not open yet')&&!document.querySelector('[data-act^="start:"]');tap('[data-act="go:undercroft"]');
          tap('[data-act="go:smithy"]');if(S.dlg)endTalk();out.smithy=S.screen==='smithy'&&!!document.querySelector('.who.smith');tap('.spot[data-act="smith:runaway"]');out.list=S.screen==='smith'&&S.wh==='runaway';tap('[data-act="smithy"]');out.list=out.list&&S.screen==='smithy';tap('[data-act="map"]');out.back=S.screen==='map';tap('.pin[data-act="go:pub"]');out.pub=S.screen==='home'&&S.cast.runaway.x===HEARTH[0];
          meta.clears=2;meta.depth=4;hs('cutpurse').heatBest=6;openMap();out.known=txt().includes('The Fae Court')&&txt().includes('Amulets won: 2')&&txt().includes('Best Heat 6');
          tap('[data-act="pact:runaway"]');out.pact=S.screen==='pact';tap('[data-act="map"]');out.pact=out.pact&&S.screen==='map';tap('[data-act="pact:runaway"]');tap('[data-act="start:runaway"]');out.run=S.screen==='fight';S.dlg&&endTalk();
          const b=document.querySelector.bind(document);S.screen='map';render();const l=b('.pubbox .lines');out.fits=l.scrollHeight<=b('.pubbox').clientHeight-8&&l.scrollWidth<=b('.pubbox').clientWidth;hs('runaway').name='Wwwwwwwwwwwwww';hs('runaway').bank=9999;S.screen='smithy';render();const q=b('.pubbox .lines');out.fits=out.fits&&q.scrollHeight<=b('.pubbox').clientHeight-8&&q.scrollWidth<=b('.pubbox').clientWidth;
          meta=JSON.parse(keep);S.screen='home';S.cast=null;S.pubX=null;render();return out;}""")
        check(got.pop('locked') == [3, 3] and all(got.values()), f'the door opens the map, the dungeon is ready to enter, the pins lead to the pub and the smithy {got}')
        for w, h in [(360, 640), (390, 844), (1200, 860)]:
            await pg.set_viewport_size({'width': w, 'height': h})
            hidden = await pg.evaluate("()=>{openMap();return [...document.querySelectorAll('.pin')].filter(e=>{const r=e.getBoundingClientRect();return r.left<0||r.right>innerWidth||r.top<0||document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2)!==e||r.bottom>document.querySelector('.pubbox').getBoundingClientRect().top+8}).map(e=>e.dataset.act)}")
            check(not hidden, f'every place on the map can be tapped at {w}x{h} {hidden}')
            ok = await pg.evaluate("()=>{S.screen='smithy';render();const e=document.querySelector('.smithy .spot'),r=e.getBoundingClientRect(),x=document.querySelector('.smithy .who').getBoundingClientRect();return [r.top>=0&&document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2)===e,x.top+180<=document.querySelector('.pubbox').getBoundingClientRect().top]}")
            over = await pg.evaluate("""()=>{const keep=JSON.stringify(meta),bad=[],look=n=>{const b=document.querySelector('.pubbox'),l=b.querySelector('.lines');if(l.scrollHeight>b.clientHeight-8||l.scrollWidth>b.clientWidth)bad.push(n)};
              for(const nm of ['','Wwwwwwwwwwwwww']){hs(picked()).name=nm;hs(picked()).bank=9999;S.screen='smithy';render();look('smithy'+nm);for(const c of [0,12]){meta.clears=c;meta.depth=c?4:1;openMap();look('map'+c+nm);S.place='locked1';render();look('locked'+nm)}}
              meta=JSON.parse(keep);return bad}""")
            check(not over, f'the map and smithy boxes hold their text at {w}x{h} {over}')
            check(ok == [True, True], f'Godfrey stands free in his smithy and can be tapped at {w}x{h} {ok}')
        await pg.set_viewport_size({'width': 390, 'height': 760}); await pg.evaluate("()=>{S.screen='home';S.cast=null;S.pubX=null;render()}")

        print('The Ember bank')
        got = await pg.evaluate("""()=>{const out={},keep=JSON.stringify(meta),J=JSON.stringify,load=h=>{meta=freshMeta();applySave(JSON.parse(J({v:2,savedAt:5,heroes:{runaway:h}})));return hs('runaway');},
            tap=q=>{const b=document.querySelector(q);if(!b)return 'none';if(b.disabled)return 'off';b.click();return 'ok';},R='runaway';
          // old saves: nothing earned is lost, and loading the converted save again changes nothing
          const old=(h)=>{const a=load(h),s=[a.level,a.bank,a.pending,J(a.forms),J(a.perks),a.xp,a.wxp];const once=J(a),again=J(load(JSON.parse(once)));return [...s,once===again];};
          out.fresh=old({level:1,xp:0,pending:0,runs:0,wins:0,best:0,perks:{}});
          out.mid=old({level:5,xp:17,pending:0,runs:9,wins:0,best:12,perks:{tougher:2,medic:1,hedge:1},wxp:{blade:75,shield:19}});
          out.maxed=old({level:22,xp:100,pending:0,runs:99,wins:30,best:32,perks:{tougher:4,sharpen:3,fortify:2,hearth:1,hedge:1,medic:1},wxp:{blade:400,shield:140,spear:59}});
          S.th=R;S.screen='train';render();out.closed=tap('[data-act="level"]')+canTrain(R);
          out.pend=old({level:3,xp:4,pending:1,runs:4,wins:0,best:5,perks:{tougher:1},wxp:{blade:20}});
          // a pending upgrade is free, and the offer survives leaving and reloading
          S.screen='train';render();const offer=()=>[...document.querySelectorAll('[data-act^="perk:"]')].map(b=>b.dataset.act).join(),a=offer();let same=true;for(let i=0;i<12;i++){tap('[data-act="home"]');applySave(JSON.parse(J(meta)));S.screen='train';render();same=same&&offer()===a;}
          tap('[data-act^="perk:"]');let h=hs(R);out.free=[same,a.split(',').length,h.pending,h.bank,Object.values(h.perks).reduce((x,y)=>x+y,0)];
          // levels: 6, 10, 14 ...; paying is refused without the Embers; one at a time
          load({level:1,forms:{},bank:15,perks:{}});S.screen='train';render();out.buy=[tap('[data-act="level"]'),hs(R).bank,hs(R).level,hs(R).pending,tap('[data-act="level"]')];tap('[data-act^="perk:"]');out.buy.push(tap('[data-act="level"]'),hs(R).bank);
          hs(R).bank=10;render();tap('[data-act="level"]');out.news=app.textContent.includes('Iron Broadsword');
          // every level up to the last, then training closes
          hs(R).bank=9999;for(let i=0;i<40;i++){tap('[data-act^="perk:"]');tap('[data-act="level"]');}out.all=[hs(R).level,hs(R).pending,perksLeft(R),tap('[data-act="level"]')];
          // the smith
          load({level:3,forms:{},bank:85,perks:{}});S.wh=R;S.screen='smith';render();const f=()=>tap('[data-act="forge:blade"]');out.shows=app.textContent.includes('Bulwark')&&app.textContent.includes('Execute')&&!document.querySelector('[data-act="forge:spear"]')&&document.querySelectorAll('.formart').length===2&&document.querySelector('.formart').offsetWidth===128;
          out.names=WEAPONS.runaway.slice(0,2).map(w=>w.forms.slice(2).join()).join()+(WTILE.blade===ASSET_URL['art/weapons/tiles/dawnbreaker.png']&&WTILE.shield===ASSET_URL['art/weapons/tiles/the-last-bastion.png']);let said='';out.forge=[f(),hs(R).bank,f(),(said+=app.textContent,hs(R).bank),f(),(S.dlg&&endTalk(),said+=app.textContent,hs(R).bank),f(),tap('[data-act="forge:shield"]'),J(hs(R).forms)];
          out.said=said.includes('Your Knight\u2019s Sword is now the Truthteller.')&&said.includes('Your Truthteller is now the Dawnbreaker.')&&!/the The/i.test(said);
          // banking at the end of a run
          load({level:1,forms:{},bank:3,perks:{}});startRun(R);run.embers=20;run.heat=5;run.deck=['strike'];end(false);out.end=[hs(R).bank,hs(R).level,app.textContent.includes('banks 30 Embers')&&app.textContent.includes('33'),!!document.querySelector('[data-act^="perk:"]')];
          // locked cards, by hero, line, form and pact
          const pool=(k,w,t,bare)=>{meta=freshMeta();if(k!==R)meta.clears=1;hs('cutpurse').level=6;hs(R).level=6;hs(k).weapon=w;hs(k).forms={[w]:t};if(bare){meta.clears=1;hs(k).pacts=['bare'];}startRun(k);S.dlg&&endTalk();const s=new Set();for(let i=0;i<400;i++){lootPick(3).forEach(c=>s.add(c));lootPick(3,true).forEach(c=>s.add(c));makeShop().items.forEach(x=>s.add(x.id));}return Object.keys(LOCKED).filter(c=>s.has(c)).join();};
          out.loot=[pool(R,'blade',0),pool(R,'blade',1),pool(R,'shield',1),pool(R,'spear',3),pool(R,'blade',1,1),pool(R,'blade',2,1),pool('cutpurse','daggers',0),pool('ashbound','staff',0)];
          meta=freshMeta();meta.clears=1;hs('cutpurse').perks.fingers=1;startRun('cutpurse');out.fingers=run.deck.includes('adrenaline');
          meta=JSON.parse(keep);S.news=null;S.pubX=null;S.cast=null;S.screen='home';render();save();return out;}""")
        none = [None, None, True]
        check(got['fresh'] == [1, 0, 0, '{}', '{}'] + none and got['mid'] == [5, 17 + 15 + 19, 0, '{"blade":2,"shield":0}', '{"tougher":2,"medic":1,"hedge":1}'] + none
              and got['maxed'][:4] == [22, 100 + 260 + 0 + 39, 0, '{"blade":3,"shield":3,"spear":1}'] and got['maxed'][-1] and got['pend'][:4] == [3, 4, 1, '{"blade":1}'],
              f"old saves keep levels, upgrades and forms; leftovers go to the bank {[got[k] for k in ('fresh', 'mid', 'maxed', 'pend')]}")
        check(got['free'] == [True, 3, 0, 4, 2] and got['closed'] == 'nonefalse', f"a waiting upgrade is free, leaving never rerolls it, and a fully trained hero can't pay {got['free']} {got['closed']}")
        check(got['buy'] == ['ok', 9, 2, 1, 'none', 'off', 9] and got['news'] and got['all'] == [13, 0, 0, 'none'], f"levels cost 6, 10, 14, and unlock weapons {got['buy']} {got['news']} {got['all']}")
        check(got['shows'] and got['forge'] == ['ok', 75, 'ok', 50, 'ok', 0, 'none', 'off', '{"blade":3}'], f"the smith shows the next form and takes 10, 25, 50 {got['shows']} {got['forge']}")
        check(got['names'] == 'The Truthteller,Dawnbreaker,The Oathkeeper,The Last Bastion' + 'true' and got['said'], f"weapon names, and the Dawnbreaker and Last Bastion icons {got['names']} {got['said']}")
        check(got['end'] == [33, 1, True, False], f"a run only banks its Embers, with the Heat bonus {got['end']}")
        check(got['loot'] == ['', 'bulwark', 'execute', 'adrenaline', '', 'bulwark', 'bulwark,execute,adrenaline', 'bulwark,execute,adrenaline'] and got['fingers'], f"locked cards follow the Knight's weapon and the form played {got['loot']} {got['fingers']}")
        got = await pg.evaluate("""()=>{const bad=[],keep=JSON.stringify(meta);for(const k in HEROES)for(const t of [0,2,3])for(const p of [0,1]){const h=hs(k);h.level=6;h.bank=9999;h.pending=p;h.opts=null;h.perks={};WEAPONS[k].forEach(w=>{h.forms[w.id]=t;});S.wh=S.th=k;
          for(const s of ['smith','train','arms']){S.screen=s;render();if(document.documentElement.scrollWidth>innerWidth)bad.push([k,t,s]);}}meta=JSON.parse(keep);S.screen='home';render();return bad;}""")
        check(not got, f'the smith, training and weapons screens fit the width {got}')

        print('Playtest picker')
        got = await pg.evaluate("""()=>{const out=[];let same=true;S.wh='runaway';S.screen='arms';render();
          for(const b of [...document.querySelectorAll('[data-act^="testw:"]')].map(x=>x.dataset.act)){S.screen='arms';render();const keep=JSON.stringify(meta);document.querySelector(`[data-act="${b}"]`).click();same=same&&JSON.stringify(meta)===keep;
            startRun('runaway');const [id,t]=b.split(':')[1].split('.');out.push(run.weapon===id&&run.wtier===+t);}
          S.screen='arms';render();document.querySelector('[data-act="testw:off"]').click();startRun('runaway');
          return {n:out.length,ok:out.every(Boolean),same,off:run.weapon+run.wtier,hosts:['undercroftroguelite.netlify.app','deploy-preview-4--undercroftroguelite.netlify.app','deploy-preview-4--x.netlify.app.evil.com'].map(testHost)}}""")
        check(got['n'] == 12 and got['ok'] and got['off'] == 'blade0', f'every weapon and form can be picked and turned off again {got}')
        check(got['same'] and got['hosts'] == [False, True, False], 'picking leaves the save alone, and the live site has no picker')

        await pg.evaluate("()=>{hs('runaway').look={hair:3};startRun('runaway');enter({kind:'fight',mon:'rats'});const f=run.fight;f.m.hp=f.m.max=60;f.plays=2;f.hand[0]='strike';play(0)}")
        await pg.wait_for_timeout(300)
        first = await pg.evaluate("()=>{const e=document.querySelector('.fig.me [data-hk]');return [e.className,e.style.backgroundImage.slice(0,9)]}")
        await pg.evaluate("()=>{hs('runaway').look={}}")
        check('anim-atk' in first[0] and 'data' in first[1], f'a customized Knight is recolored without cutting her first attack short {first}')

        print('Custom colors')
        hair = await pg.evaluate("""async()=>{const bad=[],px=async u=>{const im=new Image();im.src=u;await im.decode();const c=document.createElement('canvas');c.width=im.width;c.height=im.height;const x=c.getContext('2d');x.drawImage(im,0,0);return [x.getImageData(0,0,c.width,c.height).data,c.width,c.height];};
          let n=0;const forms=[['blade',0],['blade',1],['blade',2],['blade',3],['shield',0],['shield',1],['shield',2],['shield',3],['spear',0],['spear',1],['spear',2],['spear',3]];
          for(const [w,t] of forms){run.weapon=w;run.wtier=t;const set=ART.runaway.anims,[m,mw,mh]=await px(set.idle.mask);if(mh!==128*MASK_ROWS.length)bad.push('mask size '+w+t);
            for(const an in set){let u;for(let i=0;i<300&&!(u=artURL('runaway',{hair:3},an)).startsWith('data:');i++)await new Promise(r=>setTimeout(r,10));
              const [a,W]=await px(set[an].src),[b]=await px(u),row=MASK_ROWS.indexOf(an);let leak=0,miss=0,hairN=0;
              for(let y=0;y<128;y++)for(let x=0;x<W;x++){const i=(y*W+x)*4,isHair=m[((row*128+y)*mw+x)*4]>200;if(a[i+3]<200)continue;
                const same=a[i]===b[i]&&a[i+1]===b[i+1]&&a[i+2]===b[i+2];if(isHair){hairN++;if(same||b[i]<=b[i+2])miss++;}else if(!same)leak++;}
              // the dark rim of the figure is outline, never cloth; and no pale specks left inside the skin
              let rim=0,speck=0;const mv=(x,y)=>m[((row*128+y)*mw+x)*4],al=(x,y)=>a[(y*W+x)*4+3];
              for(let y=1;y<127;y++)for(let x=1;x<W-1;x++){const i=(y*W+x)*4;if(a[i+3]<200||x%128<1||x%128>126)continue;const [h,s,l]=rgb2hsl(a[i],a[i+1],a[i+2]),v=mv(x,y);
                if((v<40)&&h>=222&&h<=255&&s>.25&&l>.1&&l<.26&&[[1,0],[-1,0],[0,1],[0,-1]].some(([p,q])=>al(x+p,y+q)<128))rim++;
                if(v<64&&l>.7&&l<.95){let k=0;for(let p=-1;p<2;p++)for(let q=-1;q<2;q++)if((p||q)&&mv(x+p,y+q)===64)k++;if(k>6)speck++;}}
              if(rim||speck>1)bad.push([w+t,an,'outline',rim,'specks',speck]);
              n++;if(row<0||leak||miss>hairN*.01||hairN<800)bad.push([w+t,an,leak,miss,hairN]);}
          // skin and outfit: they color their own pixels, and never the eyes or each other's
            for(const [look,want] of [[{skin:4},v=>v>40&&v<100],[{outfit:4},v=>v<40]]){let u;for(let i=0;i<300&&!(u=artURL('runaway',look,'idle')).startsWith('data:');i++)await new Promise(r=>setTimeout(r,10));
              const [a,W]=await px(set.idle.src),[b]=await px(u);let leak=0,hit=0,skin=0;
              for(let y=0;y<128;y++)for(let x=0;x<W;x++){const i=(y*W+x)*4,v=m[(y*mw+x)*4];if(a[i+3]<200)continue;if(v>40&&v<100)skin++;if(a[i]!==b[i]||a[i+1]!==b[i+1]||a[i+2]!==b[i+2])want(v)?hit++:leak++;}
              if(leak||hit<(look.skin!=null?skin*.98:1000)||skin<900)bad.push([w+t,JSON.stringify(look),leak,hit,skin]);}}
          run.weapon='blade';run.wtier=0;return [n,bad];}""")
        check(hair[0] == 156 and not hair[1], f'{hair[0]} Knight strips: hair, skin and outfit colors stay on their own pixels {hair[1][:4]}')

        print('Story scenes')
        await pg.evaluate("()=>{meta.scenes={};S.screen='home';render()}")
        say = "()=>{const b=document.querySelector('.tbox.talk');return b&&b.getAttribute('aria-label')}"
        async def scene():
            got = []
            while (await pg.evaluate("()=>!!S.dlg")) and len(got) < 20:
                if await pg.evaluate("()=>!Array.isArray(SCENES[S.dlg.id][S.dlg.i])"): await pg.click('.tbox.talk'); continue   # a moment without words: one tap skips it
                got.append(await pg.evaluate(say))
                await pg.click('.tbox.talk')   # the first tap finishes the line
                if not await pg.evaluate("()=>document.querySelector('.tbox.talk').classList.contains('done')"): got.append('NOT FINISHED')
                await pg.click('.tbox.talk')
            return got
        want = await pg.evaluate("()=>Object.fromEntries(Object.keys(SCENES).map(k=>[k,SCENES[k].filter(Array.isArray).map(([w,x])=>SPEAKER[w].n+': '+x.replace('{class}','knight'))]))")
        # the quest master speaks first: when she talks to him, or when she heads for the door
        await pg.click('[data-act="ask:master"]'); q1 = await scene()
        offer = await pg.evaluate("()=>[S.screen,S.ask,!!document.querySelector('[data-act=\"start:runaway\"]'),!!document.querySelector('.pubskip')]")
        await pg.evaluate("()=>{meta.scenes={};document.querySelector('[data-act=leave]').click()}"); q2 = await scene()
        await pg.wait_for_function("S.screen==='map'", timeout=8000)
        check(q1 == q2 == want['quest'] and offer == ['home', 'master', True, False], f'the quest master explains the quest once, by talk or at the door {len(q1)} {len(q2)} {offer}')
        await pg.click('[data-act="go:smithy"]'); g1 = await scene()
        again = await pg.evaluate("()=>{openMap();goPlace('smithy');const o=[S.screen,S.dlg&&S.dlg.id];stopTalk();render();return o}")
        check(g1 == want['godfrey'] and 'Godfrey: How fares it, knight?' in g1 and again == ['smithy', 'smithReady'], f'Godfrey explains himself on the first visit only {len(g1)} {again}')
        await pg.evaluate("()=>{meta.scenes={quest:1,godfrey:1};S.screen='home';S.ask=0;render()}")
        await pg.click('[data-act="ask:master"]'); await pg.click('[data-act="start:runaway"]')
        await pg.wait_for_function("S.screen==='fight'", timeout=8000)   # she walks to the door first
        foe = await pg.evaluate("()=>run.fight.m.id"); one = await scene()
        faces = await pg.evaluate('''async()=>{const bad=[],seen=[];for(const k in SCENES)for(const [w,x,f] of SCENES[k].filter(Array.isArray))if(f){seen.push(f);if(!PORTRAIT[w+'-'+f])bad.push(w+'-'+f);}
          for(const k in PORTRAIT){const im=new Image();im.src=PORTRAIT[k];await im.decode().catch(()=>{});if(im.naturalWidth!==96||im.naturalHeight!==96)bad.push(k);}
          const keep=S.dlg;S.dlg={id:'delving',i:1,shown:0};const yell=talkLine().face===PORTRAIT['miku-yell'];S.dlg.i=3;const calm=talkLine().face===PORTRAIT.miku;S.dlg=keep;return [seen.length,bad,yell,calm]}''')
        check(faces[0] >= 6 and not faces[1] and faces[2] and faces[3], f'every line shows its own face {faces}')
        check(foe == 'rats' and one == want['delving'], f'the first dungeon scene plays, against a rat {foe} {len(one)}')
        ready = await pg.evaluate("()=>[!!document.querySelector('[data-act=end]'),document.body.classList.contains('talking'),run.fight.hand.length,JSON.parse(localStorage.getItem(SAVE_KEY)).scenes]")
        check(ready == [True, False, 4, {'quest': 1, 'godfrey': 1, 'delving': 1}], f'then the fight starts, and the scene is remembered {ready}')
        await pg.evaluate("()=>{enter({kind:'fight',mon:'warden'})}"); two = await scene()
        # names are measured in the game's own lettering; the stand-in font is far wider, so wait for the real one
        font = await pg.evaluate("""async()=>{await Promise.race([document.fonts.load('17px "Jersey 15"').catch(()=>{}),new Promise(r=>setTimeout(r,15000))]);return [...document.fonts].some(f=>f.family.includes('Jersey')&&f.status==='loaded')}""")
        if font:
            cut = []
            for w in [360, 390]:
                await pg.set_viewport_size({'width': w, 'height': 760})
                cut += await pg.evaluate("()=>{const keep=run.fight.m.n,bad=[];for(const m of Object.values(MON))for(const n of m.mini||m.boss?[m.n]:[m.n,'Elite '+m.n]){run.fight.m.n=n;render();const e=document.querySelector('.plate.foe .pn span');if(e.scrollWidth>e.clientWidth)bad.push(innerWidth+' '+n);}run.fight.m.n=keep;render();return bad}")
            check(not cut, f'every enemy name fits its health bar, elites and narrow phones too {cut}')
        else: print('  skip enemy name widths: the web font did not load')
        await pg.evaluate("()=>{const f=run.fight;f.m.hp=1;f.m.blk=0;f.plays=2;f.hand[0]='strike';play(0)}")
        await pg.wait_for_function("()=>!!S.dlg", timeout=9000)
        fallen = await pg.evaluate("()=>[!!document.querySelector('.fig.foe .anim-dead'),!!run.fight]"); three = await scene()
        over = await pg.evaluate("()=>[S.screen,S.dying,run.fight]")
        check(two == want['keyholder'] and three == want['keyholderEnd'], f'the Keeper of the Keys talks before and after his fight {len(two)} {len(three)}')
        check(fallen == [True, True] and over == ['reward', 0, None], f'he stays down while he talks, then the reward comes {fallen} {over}')
        # every other boss scene, in the order a run meets them
        blow = "()=>{const f=run.fight;run.hp=run.max;f.m.hp=1;f.m.blk=0;f.plays=2;f.hand[0]='strike';play(0)}"
        talks = "()=>!!S.dlg&&!!document.querySelector('.tbox.talk')"
        await pg.evaluate("()=>{enter({kind:'fight',mon:'gate'})}"); r1 = await scene()
        await pg.evaluate("()=>{const f=run.fight;f.m.hp=f.m.max/2+1;f.m.blk=0;f.plays=2;f.hand[0]='strike';play(0)}")
        held = await pg.evaluate("()=>{const t=run.fight.turn;endTurn();return [S.lock,run.fight.turn===t,!!S.dlg]}")   # nobody acts until he has spoken
        await pg.wait_for_function(talks, timeout=5000); r2 = await scene()
        free = await pg.evaluate("()=>[S.lock,S.dlg,!!run.fight&&run.fight.m.hp>0]")
        await pg.evaluate("()=>{run.chamber=PLAN.length}"); await pg.evaluate(blow); await pg.wait_for_function(talks, timeout=9000); r3 = await scene()
        check([r1, r2, r3] == [want['ratthew'], want['ratthewHalf'], want['ratthewEnd']], f'Ratthew talks before, halfway through and after his fight {len(r1)} {len(r2)} {len(r3)}')
        check(held == [1, True, False] and free == [0, None, True], f'the fight waits for his halfway speech, then goes on {held} {free}')
        below = await pg.evaluate("()=>[run.layer,S.screen]")
        await pg.evaluate("()=>{enter({kind:'fight',mon:'eel'})}"); f2 = await scene()
        check(below == [2, 'doors'] and f2 == want['floor2'], f'Floor 2 opens with its own line {below} {f2}')
        await pg.evaluate("()=>{enter({kind:'fight',mon:'choir'})}"); c1 = await scene()
        await pg.evaluate(blow); await pg.wait_for_function(talks, timeout=9000); c2 = await scene()
        check([c1, c2] == [want['choirmaster'], want['choirmasterEnd']], f'The Choirmaster talks before and after her fight {len(c1)} {len(c2)}')
        await pg.evaluate("()=>{enter({kind:'fight',mon:'saint'});run.chamber=PLAN.length}"); s1 = await scene()
        await pg.evaluate(blow); await pg.wait_for_function(talks, timeout=9000)
        risen = await pg.evaluate("()=>run.fight.m.id"); s2 = await scene()
        await pg.evaluate(blow); await pg.wait_for_function(talks, timeout=9000); s3 = await scene()
        floor = await pg.evaluate("()=>[run.layer,S.screen]")
        check([s1, s2, s3] == [want['saint'], want['unveiled'], want['unveiledEnd']] and risen == 'saint2' and floor == [3, 'doors'], f'the Saint talks before her fight, unveiled, and after her defeat {len(s1)} {len(s2)} {len(s3)} {risen} {floor}')
        # Floors 3 and 4
        cue = "()=>{const a=document.querySelector('.arena');return [a.dataset.cue||'',!!a.querySelector('.guest'),!!a.querySelector('.guest.dark'),!!a.querySelector('.loser'),!!a.querySelector('.amulet')]}"
        async def upto(i):            # tap on to line i
            for _ in range(40):
                if await pg.evaluate(f"()=>!S.dlg||S.dlg.i>={i}"): break
                await pg.click('.tbox.talk')
            return await pg.evaluate(cue)
        await pg.evaluate("()=>{enter({kind:'fight',mon:'rubble'})}"); t1 = await scene()
        await pg.evaluate("()=>{enter({kind:'fight',mon:'golem'})}"); t2 = await scene()
        await pg.evaluate(blow); await pg.wait_for_function(talks, timeout=9000); t3 = await scene()
        await pg.evaluate("()=>{enter({kind:'fight',mon:'shaman'});run.chamber=PLAN.length}"); t4 = await scene()
        await pg.evaluate(blow); await pg.wait_for_function(talks, timeout=9000); t5 = await scene()
        down = await pg.evaluate("()=>[run.layer,S.screen]")
        check([t1, t2, t3, t4, t5] == [want[k] for k in ['floor3', 'dryad', 'dryadEnd', 'shaman', 'shamanEnd']] and down == [4, 'doors'], f'Floor 3, The Dryad and the Ruin Shaman talk {[len(t) for t in [t1, t2, t3, t4, t5]]} {down}')
        await pg.evaluate("()=>{enter({kind:'fight',mon:'bloom'})}"); b1 = await scene(); none = await pg.evaluate("()=>!!S.dlg||!!meta.scenes.fae")
        await pg.evaluate("()=>{enter({kind:'fight',mon:'pixies'})}")
        c = [await upto(i) for i in [0, 3, 6]]
        await pg.evaluate("()=>render()"); redraw = await pg.evaluate(cue)
        await pg.wait_for_function("()=>!S.dlg", timeout=6000); c.append(await pg.evaluate(cue))       # goes on without a tap
        check(not none and c == [['shadow', True, True, False, False], ['reveal', True, False, False, False], ['loser', True, False, True, False], ['', False, False, False, False]] and redraw == c[2],
              f'Rattrick is a shadow, shows himself, and leaves with fireworks {none} {c} {redraw}')
        await pg.evaluate("()=>{enter({kind:'fight',mon:'bloom'})}"); await pg.evaluate(blow); await pg.wait_for_function(talks, timeout=9000)
        lies = await pg.evaluate("()=>!!document.querySelector('.fig.foe .anim-dead')"); up = await upto(4)
        await pg.wait_for_function("()=>S.dlg&&S.dlg.i===5", timeout=6000)
        gone = await pg.evaluate("()=>getComputedStyle(document.querySelector('.fig.foe .figin')).visibility")
        await pg.evaluate("()=>{S.dlg.i=0;S.dlg.shown=0;drawTalk()}"); b2 = await scene(); after = await pg.evaluate("()=>S.screen")
        check([b1, b2] == [want['rattrick'], want['rattrickEnd']] and lies and up[0] == 'again' and up[3] and gone == 'hidden' and after == 'reward', f'Rattrick talks before his fight, and vanishes from the ground after it {len(b1)} {len(b2)} {lies} {up} {gone} {after}')
        await pg.evaluate("()=>{delete meta.scenes.fae;enter({kind:'fight',mon:'pixies'})}"); k0 = await scene()
        await pg.evaluate("()=>{enter({kind:'fight',mon:'king'});run.chamber=PLAN.length}"); held2 = await upto(3)
        await pg.evaluate("()=>{endTalk();delete meta.scenes.king;enter({kind:'fight',mon:'king'});run.chamber=PLAN.length;meta.clears=0}"); k1 = await scene()
        await pg.evaluate(blow); await pg.wait_for_function(talks, timeout=9000); thrown = await upto(1)
        await pg.wait_for_function("()=>S.dlg&&S.dlg.i===2", timeout=3000)
        await pg.evaluate("()=>{S.dlg.i=0;S.dlg.shown=0;drawTalk()}"); k2 = await scene()
        won = await pg.evaluate("()=>[S.screen,run.amulet]")
        party = await pg.evaluate("()=>{const first=app.textContent.includes('Your party is here'),open=unlocked('cutpurse')&&unlocked('ashbound');run.party=0;render();return [first,open,app.textContent.includes('Your party is here')]}")
        check(party == [True, True, False], f'the first win brings the Rogue and the Mage, and says so once {party}')
        check([k0, k1, k2] == [want['fae'], want['king'], want['kingEnd']] and held2[:2] == ['hold', True] and thrown[0] == 'toss' and thrown[4] and won == ['end', 1], f'The Fae Prince shows the amulet, and throws it to her when he loses {len(k0)} {len(k1)} {len(k2)} {held2} {thrown} {won}')
        await pg.evaluate("()=>{startRun('runaway');if(S.dlg)endTalk()}")
        # a halfway scene also comes when Burn does it at the end of a turn
        await pg.evaluate("()=>{delete meta.scenes.ratthewHalf;enter({kind:'fight',mon:'gate'});const f=run.fight;run.hp=run.max;f.m.hp=f.m.max/2+1;f.m.burn=3;endTurn()}")
        await pg.wait_for_function(talks, timeout=5000); check(await scene() == want['ratthewHalf'], 'the halfway speech also comes when Burn brings him there')
        if font:
            long = []
            for w in [360, 390]:
                await pg.set_viewport_size({'width': w, 'height': 640})
                long += await pg.evaluate("()=>{const bad=[];for(const k in SCENES)SCENES[k].forEach((l,i)=>{if(!Array.isArray(l))return;S.dlg={id:k,i,shown:0};drawTalk();const b=document.querySelector('.tbox.talk').getBoundingClientRect(),t=document.querySelector('.talk .say>span').getBoundingClientRect();if(t.bottom>b.bottom-4)bad.push(innerWidth+' '+l[1]);});stopTalk();render();return bad}")
                long += await pg.evaluate("()=>{const bad=[];for(const [at,k] of Object.keys(SCENES).filter(k=>/^(quest|again|died|godfrey|smith)/.test(k)).map(k=>[/^(godfrey|smith)/.test(k)?'smithy':'home',k])){S.screen=at;S.cast=null;render();SCENES[k].forEach((l,i)=>{S.dlg={id:k,i,shown:0};drawTalk();const b=document.querySelector('.tbox.talk').getBoundingClientRect(),t=document.querySelector('.talk .say>span').getBoundingClientRect();if(t.bottom>b.bottom-4)bad.push(at+innerWidth+' '+l[1]);});stopTalk();}S.screen='fight';render();return bad}")
            await pg.set_viewport_size({'width': 390, 'height': 760})
            check(not long, f'every line fits the dialogue box {long}')
        quiet = await pg.evaluate("()=>{const o=[];startRun('runaway');o.push(!!S.dlg);enter({kind:'fight',mon:'warden'});o.push(!!S.dlg);meta.scenes={};startRun('cutpurse');o.push(!!S.dlg);startRun('runaway');o.push(!!S.dlg);document.querySelector('[data-act=tskip]').click();o.push(!!S.dlg,!!meta.scenes.delving);return o}")
        check(quiet == [False, False, False, True, False, True], f'scenes play once, only for the Knight, and can be skipped {quiet}')
        # the quest master after a defeat
        got = await pg.evaluate('''()=>{const keep=JSON.stringify(meta),o={};
          const die=(layer,mon,seen)=>{meta.scenes=Object.fromEntries(['quest','delving',...(seen||[])].map(k=>[k,1]));meta.fell='';run={hero:'runaway',layer,fight:{m:{id:mon}}};fallen();return meta.fell;};
          o.first=[die(1,'rats'),die(1,'gate'),die(2,'eel'),die(2,'saint'),die(2,'saint2'),die(3,'rubble'),die(3,'shaman'),die(4,'pixies'),die(4,'king')];
          o.sawIt=die(2,'saint',['unveiled']);o.saintOnce=die(2,'saint2',['died2','diedSaint']);o.after=die(4,'pixies',['died4']);o.late=die(3,'rubble',['died4']);o.prince=die(4,'pixies',['diedPrince','diedShaman']);
          o.again=die(1,'gate',['died1','diedRatthew']);o.over=die(1,'rats',['kingEnd']);
          die(1,'gate');meta.scenes.died1=1;run.fight.m.id='rats';fallen();o.waits=meta.fell;
          applySave(JSON.parse(JSON.stringify(meta)));o.saved=meta.fell;
          run={hero:'cutpurse',layer:1,chamber:1,heat:0,embers:0,deck:[],fight:{m:{id:'rats'}}};meta.fell='';S.screen='home';end(false);o.rogue=meta.fell;
          meta=JSON.parse(keep);return o;}''')
        check(got == {'first': ['died1', 'diedRatthew', 'died2', 'diedSaint', 'diedUnveiled', 'died3', 'diedShaman', 'died4', 'diedPrince'], 'sawIt': 'diedUnveiled', 'saintOnce': 'again', 'after': 'diedShaman', 'late': 'again',
              'prince': 'again', 'again': 'again', 'over': '', 'waits': 'diedRatthew', 'saved': 'diedRatthew', 'rogue': ''}, f'every defeat has its own scene, once, until the amulet is won {got}')
        await pg.evaluate("()=>{meta.scenes={quest:1,delving:1};meta.fell='';meta.hero='runaway';S.cast=null;S.ask=0;startRun('runaway');run.hp=0;loseFight()}")
        await pg.wait_for_function("S.screen==='end'", timeout=9000)
        await pg.click('[data-act="home"]'); d1 = await scene(); still = await pg.evaluate("()=>[S.screen,meta.fell]")
        await pg.evaluate("()=>{startRun('runaway');run.hp=0;loseFight()}"); await pg.wait_for_function("S.screen==='end'", timeout=9000)
        await pg.click('[data-act="home"]'); silent = await pg.evaluate("()=>!S.dlg")
        await pg.click('[data-act="ask:master"]'); d2 = await scene(); offer = await pg.evaluate("()=>!!document.querySelector('[data-act=\"start:runaway\"],[data-act=\"pact:runaway\"]')")
        await pg.evaluate("()=>{S.ask=0;render()}"); await pg.click('[data-act="ask:master"]'); once = await pg.evaluate("()=>!S.dlg")
        check(d1 == want['died1'] and still == ['home', ''] and silent and d2 == want['again'] and 'Good luck, knight.' in d2[0] and offer and once, f'back in the pub he speaks up, later only when she talks to him, once per defeat {d1} {still} {silent} {d2} {offer} {once}')
        # Godfrey
        got = await pg.evaluate('''()=>{const keep=JSON.stringify(meta),o={},h=hs('runaway'),come=()=>{openMap();goPlace('smithy');const id=S.dlg&&S.dlg.id;if(S.dlg)endTalk();return id;};meta.scenes={godfrey:1};h.forms={};h.bank=99;h.level=9;S.smithLine='';
          o.before=[come(),come()];S.wh='runaway';S.screen='smith';forge('runaway','blade');o.quiet=[S.screen,S.dlg];const l=[];for(let i=0;i<30;i++)l.push(come());
          o.first=l[0];o.all=[...new Set(l)].sort();o.twice=l.some((x,i)=>i&&x===l[i-1]);h.forms.blade=2;S.screen='smith';forge('runaway','blade');o.final=[S.screen,S.dlg&&S.dlg.id];endTalk();o.back=[S.screen,app.textContent.includes('is now the Dawnbreaker')];
          hs('cutpurse').level=9;meta.clears=1;meta.hero='cutpurse';o.rogue=come();meta=JSON.parse(keep);S.screen='fight';startRun('runaway');if(S.dlg)endTalk();return o;}''')
        check(got == {'before': ['smithReady'] * 2, 'quiet': ['smith', None], 'first': 'smithWell', 'all': ['smithHolding', 'smithHot', 'smithWell'], 'twice': False, 'final': ['smithy', 'smithFinal'], 'back': ['smith', True], 'rogue': None},
              f'Godfrey greets her before and after her first improvement, and admires a final form {got}')
        await pg.evaluate("()=>{meta.scenes=Object.fromEntries(Object.keys(SCENES).map(k=>[k,1]))}")
        check(not errs, f'no script errors in the scenes {errs[:2]}')

        print('A floor by taps')      # only the fights are cut short; everything between them is tapped like a player does
        acts = re.findall(r"a==='(\w+)'", open(os.path.join(ROOT, 'src', 'input.js')).read())
        check(len(acts) > 30 and len(acts) == len(set(acts)), f'every tap action has one meaning {[k for k in set(acts) if acts.count(k) > 1]}')
        got = await pg.evaluate("""()=>{const keep=JSON.stringify(meta),bad=[],seen={};let floors=0;
          meta.scenes=Object.fromEntries(Object.keys(SCENES).map(k=>[k,1]));
          for(let r=0;r<20;r++){startRun('runaway');let n=0;
            while(run.layer===1&&n++<120){run.hp=run.max;if(S.dlg)endTalk();const at=S.screen;seen[at]=1;
              if(at==='fight'){winNow();continue;}
              const b=[...document.querySelectorAll('#app [data-act]')].filter(e=>!e.disabled&&!/^(buy|home|play)/.test(e.dataset.act));
              if(!b.length){bad.push('nothing to tap on '+at);break;}
              const e=b[Math.floor(Math.random()*b.length)],act=e.dataset.act;e.click();
              if(!['fight','reward','doors','shop','well','event'].includes(S.screen)||(at==='doors'&&S.screen==='doors')){bad.push(at+' '+act+' -> '+S.screen);break;}}
            if(run.layer===2)floors++;}
          meta=JSON.parse(keep);S.screen='home';S.cast=null;render();return {floors,bad:[...new Set(bad)],seen:Object.keys(seen).sort()};}""")
        check(got['floors'] == 20 and not got['bad'] and {'doors', 'fight', 'reward'} <= set(got['seen']), f'prizes and doors lead on through Floor 1, never out of the dungeon {got}')

        print('Zero-cost cards')
        r = await pg.evaluate("()=>{startRun('runaway');enter({kind:'fight',mon:'rats'});const f=run.fight;f.m.hp=99;f.plays=0;"
                              "f.hand=['flick','strike'];play(0);const free=f.hand.join()==='strike'&&f.m.hp===97;play(0);return [free,f.hand.includes('strike')]}")
        check(r == [True, True], f'a 0-cost card plays with no plays left; a 1-cost card does not {r}')

        print('Finishing blow')
        await pg.evaluate("()=>{startRun('runaway');enter({kind:'fight',mon:'rats'});const f=run.fight;f.m.hp=1;f.m.blk=0;f.plays=2;f.hand[0]='strike';play(0)}")
        mid = await pg.evaluate("()=>[document.querySelector('[data-hk]').className,S.dying||0]")
        await pg.wait_for_timeout(1600)
        after = await pg.evaluate("()=>S.dying||0")
        check('anim-atk' in mid[0] and mid[1] == 0 and after == 1, f'attack plays first, then the enemy dies {mid} -> {after}')

        print('Every enemy, all three heroes')      # one page per hero, side by side
        mons = await pg.evaluate("Object.keys(EANIM).filter(k=>k!=='saint2')")
        async def fights(hero):
            pg, errs = await b.new_page(viewport={'width': 390, 'height': 760}), []
            pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(url)
            await pg.wait_for_function("typeof S!=='undefined' && S.screen==='title'", timeout=60000)
            await pg.evaluate("()=>{S.screen='home';S.strollNext=Infinity;meta.scenes=Object.fromEntries(Object.keys(SCENES).map(k=>[k,1]));meta.clears=1}")   # one win unlocks the Rogue and the Mage
            for mon in mons:
                e0 = len(errs)
                await pg.evaluate(f"()=>{{startRun('{hero}');run.layer=MON2['{mon}']?2:1;enter({{kind:'fight',mon:'{mon}'}})}}")
                if await pg.evaluate("()=>run.hero+run.fight.m.id") != hero + mon: check(False, f'{hero} could not fight {mon}'); break
                for _ in range(4):
                    await pg.evaluate("()=>{const f=run.fight;if(!f||S.dying||S.lock)return;f.m.hp=Math.max(f.m.hp,40);f.plays=2;play(0)}")
                    await pg.wait_for_timeout(60)
                    await pg.evaluate("()=>{if(!run.fight||S.dying||S.lock)return;run.hp=99;endTurn()}")
                    await pg.wait_for_timeout(60)
                if len(errs) > e0: check(False, f'{hero} vs {mon}: {errs[e0]}')
            await pg.close(); return errs
        errs += sum(await asyncio.gather(*[fights(h) for h in ['runaway', 'cutpurse', 'ashbound']]), [])
        check(not errs, f'{len(mons)*3} fights ran with no script errors {errs[:2]}')

        print('Drowned Saint phase 2')
        await pg.evaluate("()=>{startRun('runaway');run.layer=2;enter({kind:'fight',mon:'saint'});const f=run.fight;f.m.hp=1;f.m.blk=0;f.plays=2;f.hand[0]='strike';play(0)}")
        await pg.wait_for_timeout(6500)
        check(await pg.evaluate("()=>run.fight&&run.fight.m.id==='saint2'"), 'the Saint rises as the Saint Unveiled')
        await b.close()
    print(f"\n{'ALL PASSED' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    sys.exit(1 if FAILS else 0)

asyncio.run(main())
