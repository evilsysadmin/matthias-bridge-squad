"""Browser smoke test. Requires `pip install playwright` and Chromium installed."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
HTML = (ROOT / 'index.html').read_text(encoding='utf-8')
# The deterministic stepper exists only in the in-memory test page, not in the game.
TEST_HTML = HTML.replace(
    'mainMenu();requestAnimationFrame(frame);',
    '''mainMenu();
    window.__testBridgeDepth__ = () => {
      start(1);
      const positions=bridgeSupportPositions(0),later=bridgeSupportPositions(3);
      const anchored=positions.every(z=>z%22===0)&&later.every(z=>z%22===0);
      const bounded=positions.length<=8&&later.length<=8;
      const render=world=>{
        game.world=world;ctx.fillStyle='#10232a';ctx.fillRect(0,0,W,H);
        drawBackground();drawBridge();return canvas.toDataURL();
      };
      const first=render(0),next=render(3);
      const moving=first!==next;
      const before=projected(1.6,20);
      drawBridge();const after=projected(1.6,20);
      const stable=JSON.stringify(before)===JSON.stringify(after)&&game.world===3;
      mainMenu();return {anchored,bounded,moving,stable};
    };
    window.__testBridgeGrid__ = (world, step) => bridgeGrid(world, step);
    window.__testBridgePixels__ = () => {
      drawBackground();drawBridge();
      const colors = new Set();
      for(const x of [.06,.12,.25,.5,.75,.88,.94]){
        for(const y of [.53,.62,.72,.82,.92]){
          const pixel=ctx.getImageData(Math.floor(W*x*DPR),Math.floor(H*y*DPR),1,1).data;
          colors.add(Array.from(pixel).join(','));
        }
      }
      return colors.size;
    };
    window.__testGateVisual__ = (op,troops,other,forecast) => gateVisual(op,troops,other,forecast);
    window.__testGateArt__ = () => {
      start(1);
      const gate=game.groups[0];
      // Fixed projection and frame: compare the benefit and penalty artwork.
      game.world=gate.z-10;
      const render=()=>{
        ctx.fillStyle='#10232a';ctx.fillRect(0,0,W,H);
        drawGate(gate);
        return canvas.toDataURL();
      };
      const benefit=render();
      gate.left={op:'−',n:5};
      const penalty=render();
      gate.used=true;
      const spent=render();
      mainMenu();
      return new Set([benefit,penalty,spent]).size;
    };
    window.__testCombatArt__ = () => {
      start(1);
      const x=game.x,z=game.world+5;
      ctx.fillStyle='#10232a';ctx.fillRect(0,0,W,H);
      const before=canvas.toDataURL();
      blast(x,z,'#ffb78b',18);
      const kinds=[...new Set(fx.map(p=>p.kind))].sort();
      drawFloatingAndFx(.016);
      const changed=canvas.toDataURL()!==before;
      for(let i=0;i<30;i++)blast(x,z,'#ffb78b',70);
      const bounded=fx.length<=180;
      drawFloatingAndFx(2);
      const expired=fx.length===0;
      mainMenu();
      return {kinds,changed,bounded,expired};
    };
    window.__testSceneryArt__ = () => {
      const signatures=[],sectors=[];
      for(let n=1;n<=12;n++){
        const art=document.createElement('canvas');
        art.width=240;art.height=180;
        paintScenery(art.getContext('2d'),n,240,180);
        signatures.push(art.toDataURL());sectors.push(sceneryProfile(n)[0]);
      }
      start(1);drawBackground();
      const first=backdropCache;drawBackground();
      const reused=first===backdropCache;
      start(4);drawBackground();
      const replaced=first!==backdropCache;
      const sized=backdropCache.width===Math.round(W*DPR)&&backdropCache.height===Math.round(H*DPR);
      start(1);mainMenu();
      return {unique:new Set(signatures).size,sectors,reused,replaced,sized};
    };
    window.__testHudBossArmor__ = () => {
      start(1);state='boss';game.bossPhase=1;
      game.bossHp=game.bossHP*.42;hudUpdate();
    };
    window.__testDebriefLoss__ = () => {
      start(1);game.troops=0;game.hero=true;endMenu(false);
    };
    window.__testBossArrival__ = () => {
      start(4);
      for(const o of [...game.groups,...game.objects])o.used=true;
      game.world=game.length-14-.01;game.x=0;targetX=0;
      update(.05);
      const entered=state==='boss' && bossArrivalActive() &&
        ui.bossBar.dataset.intro==='true' && ui.bossArrivalTag.textContent.includes('Artillería pesada');
      const hp=game.bossHp;targetX=.5;update(.05);
      const live=game.x>0 && game.bossHp<hp;
      game.bossPhase=2;hudUpdate();
      const dangerWins=ui.bossBar.dataset.intro==='false' &&
        ui.boss.dataset.kind==='danger';
      game.bossPhase=1;game.elapsed=game.bossIntroAt+1.6+.01;hudUpdate();
      const expired=ui.bossBar.dataset.intro==='false' && ui.bossArrivalTag.textContent==='';
      start(1);
      const reset=game.bossIntroAt===null && ui.bossBar.hidden;
      mainMenu();
      return {entered,live,dangerWins,expired,reset};
    };
    window.__testLiveFire__ = () => {
      start(2);
      const enemy=game.objects.find(o=>o.type==='enemy');
      const cage=game.objects.find(o=>o.type==='cage');
      for(const o of [...game.groups,...game.objects])o.used=true;
      game.speed=0;enemy.used=false;
      game.world=enemy.z-10;game.x=enemy.x;targetX=enemy.x;
      const hp=enemy.hp;update(.05);
      const enemyFire=enemy.hp<hp && game.fireTargets.some(o=>o.kind==='enemy');
      game.x=-enemy.x;targetX=game.x;update(.05);
      const noAim=game.fireTargets.length===0 && squadFirePulse(0)===null;
      enemy.used=true;cage.used=false;
      game.world=cage.z-10;game.x=cage.x;targetX=cage.x;
      const cageHp=cage.hp;update(.05);
      const cageFire=cage.hp<cageHp && game.fireTargets.some(o=>o.kind==='cage');
      state='boss';game.bossPhase=1;game.world=game.length-14;
      game.x=0;targetX=0;const bossHp=game.bossHp;update(.05);
      const bossFire=game.bossHp<bossHp && game.fireTargets.some(o=>o.kind==='boss');
      game.elapsed=0;
      const pulse=squadFirePulse(0);
      ctx.fillStyle='#10232a';ctx.fillRect(0,0,W,H);
      const before=canvas.toDataURL();drawSquadTracers(7);
      const rendered=!!pulse && before!==canvas.toDataURL();
      state='paused';const pause=squadFirePulse(0)===null;
      start(1);const reset=game.fireTargets.length===0;
      mainMenu();
      return {enemyFire,noAim,cageFire,bossFire,rendered,pause,reset};
    };
    window.__testBarrelChain__ = () => {
      start(7);
      const built=game.objects.some(a=>a.variant==='barrel'&&game.objects.some(b=>a!==b&&b.variant==='barrel'&&Math.abs(a.z-b.z)<=7&&Math.abs(a.x-b.x)<=3.5));
      for(const g of game.groups)g.used=true;
      const barrel=(z,x)=>({type:'hazard',variant:'barrel',z,x,hp:12,maxHp:12,used:false,destroyed:false});
      const enemy=(z,x,hp)=>({type:'enemy',z,x,hp,maxHp:hp,used:false,shotTimer:.9,aimX:0,reload:0});
      const a=barrel(60,-1.62),b=barrel(66,1.62),c=barrel(72,-1.62);
      const victim=enemy(77,1.62,35),tough=enemy(54,1.62,80),far=enemy(90,1.62,35);
      const depot={...barrel(61,1.62),demolition:1},spikes={...barrel(62,1.62),variant:'spikes'};
      const cage={type:'cage',z:63,x:1.62,hp:30,used:false},crate={type:'crate',z:63,x:1.62,hp:25,used:false};
      const dormant={...enemy(65,1.62,10),wave:2};
      game.objects=[a,b,c,victim,tough,far,depot,spikes,cage,crate,dormant];
      game.world=45;game.speed=0;game.troops=30;game.x=a.x;targetX=a.x;
      // Use the real firing path. Keep other independent fire out of the fixture.
      shootBarrel(a,.5,15);
      const chain=[a,b,c].every(o=>o.used&&o.destroyed&&o.hp===0);
      const kill=victim.used&&victim.hp===0&&victim.shotTimer===0&&victim.aimX===null&&game.kills===1;
      const damage=tough.hp===35&&!tough.used&&far.hp===35;
      const protectedObjects=depot.hp===12&&spikes.hp===12&&cage.hp===30&&crate.hp===25&&dormant.hp===10;
      const reward=game.score===450;
      detonateBarrel(a);detonateBarrel(b);retireEnemy(victim);
      const once=game.score===450&&game.kills===1&&game.troops===30;
      start(7);const reset=game.objects.filter(o=>o.variant==='barrel').every(o=>!o.destroyed&&o.hp===o.maxHp);
      mainMenu();return {built,chain,kill,damage,protectedObjects,reward,once,reset};
    };
    window.__testBarrelCombat__ = () => {
      start(2);
      const barrel=game.objects.find(o=>o.type==='hazard');
      for(const o of [...game.groups,...game.objects])o.used=true;
      Object.assign(barrel,{used:false,variant:'barrel',hp:12,maxHp:12,destroyed:false});
      game.speed=0;game.troops=30;game.world=barrel.z-15;
      game.x=-barrel.x;targetX=game.x;update(.05);
      const offLane=barrel.hp===12;
      const paintWarning=()=>{ctx.fillStyle='#182a30';ctx.fillRect(0,0,W,H);drawTacticalWarnings();return canvas.toDataURL();};
      const hazardWarning=paintWarning();
      barrel.used=true;const clearWarning=paintWarning();barrel.used=false;
      const warningVisible=hazardWarning!==clearWarning;
      game.x=barrel.x;targetX=game.x;update(.05);
      const hit=barrel.hp<12&&game.fireTargets.some(o=>o.kind==='barrel');
      for(let i=0;i<30;i++)update(.05);
      const destroyed=barrel.used&&barrel.destroyed&&barrel.hp===0&&game.score===100;
      const before=game.troops;game.world=barrel.z;update(.05);
      const safeCross=game.troops===before&&game.score===100;
      Object.assign(barrel,{used:false,destroyed:false,variant:'barrel',hp:12});
      game.world=barrel.z-.3;update(.05);
      const tooLate=barrel.used&&!barrel.destroyed&&game.troops===before-barrel.strength;
      Object.assign(barrel,{used:false,destroyed:false,variant:'spikes',hp:12});
      game.world=barrel.z-10;update(.05);
      const spikesNotShootable=barrel.hp===12&&!game.fireTargets.some(o=>o.kind==='barrel');
      game.x=-barrel.x;targetX=game.x;game.world=barrel.z-.3;
      const survivors=game.troops;update(.05);
      const dodge=barrel.used&&game.troops===survivors&&game.score===130;
      start(2);const fresh=game.objects.filter(o=>o.variant==='barrel').every(o=>o.hp===o.maxHp&&!o.destroyed);
      mainMenu();return {offLane,warningVisible,hit,destroyed,safeCross,tooLate,spikesNotShootable,dodge,fresh};
    };
    window.__testFinalBossParts__ = () => {
      const previous=JSON.parse(JSON.stringify(progress));
      try{
        start(12);
        const parts=game.bossParts;
        const setup=parts.length===2&&parts.every(p=>p.hp===105)&&bossVolleyDamage()===9;
        for(const o of [...game.groups,...game.objects])o.used=true;
        game.speed=0;game.troops=100;game.world=game.length-32;game.x=0;targetX=0;
        const hull=game.bossHp;update(.05);
        const shieldedApproach=game.bossHp===hull&&game.fireTargets.length===0;
        game.x=parts[0].x;targetX=game.x;update(.05);
        const earlyPart=parts[0].hp<105&&parts[1].hp===105&&game.bossHp===hull;
        state='boss';game.world=game.length-14;game.bossPhase=1;
        game.x=0;targetX=0;update(.05);
        const shieldedFinal=game.bossHp===hull;
        game.x=parts[0].x;targetX=game.x;
        for(let i=0;i<40;i++)update(.05);
        const one=parts[0].hp===0&&parts[1].hp===105&&bossVolleyDamage()===6&&game.bossHp===hull;
        game.x=parts[1].x;targetX=game.x;
        for(let i=0;i<50;i++)update(.05);
        const both=liveBossParts().length===0&&bossVolleyDamage()===3&&game.bossHp===hull;
        const score=game.score;game.x=0;targetX=0;update(.05);
        const core=game.bossHp<hull&&game.score===score;
        game.bossHp=.01;update(.05);
        const win=state==='won'&&progress.wins===previous.wins+1;
        start(12);const reset=game.bossParts.every(p=>p.hp===105);
        start(1);const ordinary=game.bossParts.length===0&&bossVolleyDamage()===4;
        return {setup,shieldedApproach,earlyPart,shieldedFinal,one,both,core,win,reset,ordinary};
      }finally{progress=previous;save(PROGRESS_KEY,progress);selectedStage=1;mainMenu();}
    };
    window.__testArmamentCrate__ = () => {
      start(3);
      const crate=game.objects.find(o=>o.type==='crate');
      for(const o of [...game.groups,...game.objects])if(o!==crate)o.used=true;
      game.speed=0;game.troops=30;game.world=crate.z-40;game.x=crate.x;targetX=game.x;
      const hp=crate.hp,atk=game.attack;
      update(.05);const far=crate.hp===hp&&game.attack===atk;
      game.world=crate.z-15;game.x=-crate.x;targetX=game.x;update(.05);
      const wrongLane=crate.hp===hp&&game.attack===atk;
      game.x=crate.x;targetX=game.x;update(.05);
      const hit=crate.hp<hp&&game.attack===atk&&game.fireTargets.some(o=>o.kind==='crate');
      for(let i=0;i<30;i++)update(.05);
      const opened=crate.opened&&crate.used&&crate.hp===0&&game.attack===+(atk+crate.bonus).toFixed(2);
      const earned=game.attack;
      for(let i=0;i<40;i++)update(.05);
      game.world=crate.z;update(.05);
      const once=game.attack===earned;
      start(3);const fresh=game.objects.find(o=>o.type==='crate');
      const reset=!fresh.used&&!fresh.opened&&fresh.hp===fresh.maxHp&&game.attack===1;
      for(const o of [...game.groups,...game.objects])if(o!==fresh)o.used=true;
      game.speed=0;game.world=fresh.z-.3;game.x=fresh.x;targetX=game.x;update(.05);
      const missed=fresh.used&&!fresh.opened&&game.attack===1;
      mainMenu();return {far,wrongLane,hit,opened,once,reset,missed};
    };
    window.__testEscortMission__ = () => {
      const previous=JSON.parse(JSON.stringify(progress));
      try{
        start(6);
        const threats=game.objects.filter(o=>o.convoyThreat);
        const plan=game.objective==='escort'&&missionIntel(game).escort&&!missionIntel(game).boss&&threats.length===3&&
          !game.renderOrder.some(o=>o.type==='boss');
        for(const o of [...game.groups,...game.objects])if(!o.convoyThreat)o.used=true;
        const first=threats[0];game.speed=0;game.troops=60;game.heroGuard=true;
        game.world=first.z-20;game.x=-first.x;targetX=game.x;update(.05);
        const warning=first.shotTimer>0&&sentryDirective().includes('CONVOY EN MIRA');
        game.x=first.x;targetX=game.x;
        for(let i=0;i<30;i++)update(.05);
        const protectedByFire=first.used&&game.convoyHp===100&&game.heroGuard;
        const second=threats[1];game.world=second.z-20;game.x=-second.x;targetX=game.x;
        const before=game.troops;
        for(let i=0;i<40;i++)update(.05);
        const hit=game.convoyHp===60&&game.troops===before&&game.heroGuard&&game.convoyHits===1;
        for(let i=0;i<40;i++)update(.05);
        const once=game.convoyHp===60;
        for(const o of threats)o.used=true;
        game.world=game.length-14-.01;game.speed=10;update(.05);
        const success=state==='won'&&game.bossDestroyedAt===null&&progress.wins===previous.wins+1;
        start(6);const reset=game.convoyHp===100&&game.convoyHits===0;
        for(const o of [...game.groups,...game.objects])if(!o.convoyThreat)o.used=true;
        game.speed=0;game.heroGuard=true;
        for(const o of game.objects.filter(o=>o.convoyThreat)){
          game.world=o.z-20;game.x=-o.x;targetX=game.x;
          for(let i=0;i<40&&state==='playing';i++)update(.05);
          o.used=true;
        }
        const lost=state==='lost'&&game.convoyHp===0&&game.troops>0&&game.heroGuard&&progress.wins===previous.wins+1;
        return {plan,warning,protectedByFire,hit,once,success,reset,lost};
      }finally{progress=previous;save(PROGRESS_KEY,progress);selectedStage=1;mainMenu();}
    };
    window.__testSurvivalMission__ = () => {
      const previous=JSON.parse(JSON.stringify(progress));
      try{
        start(10);
        const plan=game.objective==='survival'&&!missionIntel(game).boss&&missionIntel(game).waves===3&&
          game.renderOrder.some(o=>o.type==='defense')&&!game.renderOrder.some(o=>o.type==='boss');
        const waves=game.objects.filter(o=>o.wave);
        const dormant=waves.every(o=>!waveVisible(o));
        for(const o of [...game.groups,...game.objects])if(!o.wave)o.used=true;
        game.world=game.length-14-.01;game.speed=10;game.troops=100;
        update(.05);
        const entered=state==='playing'&&game.survivalActive&&game.survivalWave===1&&waves.filter(waveVisible).length===1;
        const world=game.world,first=waves[0],hp=first.hp;game.x=first.x;targetX=first.x;
        update(.05);
        const shot=first.hp<hp&&game.fireTargets.some(o=>o.kind==='enemy');
        const timer=game.survivalClock;state='paused';update(1);
        const paused=game.survivalClock===timer;state='playing';
        for(let i=0;i<80;i++)update(.05);
        const second=game.survivalWave===2&&game.survivalCleared===1&&game.world===world&&waves.filter(waveVisible).length===1;
        for(let i=0;i<80;i++)update(.05);
        const third=game.survivalWave===3&&game.survivalCleared===2&&waves.filter(waveVisible).length===2;
        for(let i=0;i<80;i++)update(.05);
        const success=state==='won'&&game.survivalCleared===3&&game.bossDestroyedAt===null&&
          progress.wins===previous.wins+1;
        start(10);const reset=!game.survivalActive&&game.survivalWave===0&&game.survivalCleared===0;
        for(const o of [...game.groups,...game.objects])if(!o.wave)o.used=true;
        game.world=game.length-14-.01;game.speed=10;game.troops=1;game.x=3;targetX=3;
        update(.05);
        for(let i=0;i<40&&state==='playing';i++)update(.05);
        const lost=state==='lost'&&game.survivalCleared===0&&progress.wins===previous.wins+1;
        return {plan,dormant,entered,shot,paused,second,third,success,reset,lost};
      }finally{progress=previous;save(PROGRESS_KEY,progress);selectedStage=1;mainMenu();}
    };
    window.__testDemolitionMission__ = () => {
      const previous=JSON.parse(JSON.stringify(progress));
      try{
        start(8);
        const targets=game.objects.filter(o=>o.demolition);
        const plan=game.objective==='demolition'&&targets.length===2&&targets[0].x<0&&targets[1].x>0&&missionIntel(game).demolitions===2;
        for(const o of [...game.groups,...game.objects])if(!o.demolition)o.used=true;
        const [first,second]=targets;
        game.speed=0;game.world=first.z-10;game.troops=60;
        game.x=-first.x;targetX=game.x;update(.05);
        const offLane=first.hp===first.maxHp&&demolitionProgress(game).done===0;
        game.x=first.x;targetX=game.x;
        for(let i=0;i<30;i++)update(.05);
        const firstHit=first.destroyed&&demolitionProgress(game).done===1&&bossDirective().label.includes('DERECHA');
        game.world=second.z-.3;game.x=-second.x;targetX=game.x;update(.05);
        const missed=state==='lost'&&game.troops>0&&progress.wins===previous.wins&&demolitionProgress(game).missed;
        start(8);const fresh=game.objects.filter(o=>o.demolition);
        const reset=fresh.every(o=>!o.used&&!o.destroyed&&o.hp===o.maxHp);
        for(const o of [...game.groups,...game.objects])if(!o.demolition)o.used=true;
        game.speed=0;game.troops=60;
        for(const o of fresh){
          game.world=o.z-10;game.x=o.x;targetX=o.x;
          for(let i=0;i<30;i++)update(.05);
        }
        const complete=demolitionProgress(game).done===2&&game.score===500;
        game.world=game.length-14-.01;game.speed=10;update(.05);
        const boss=state==='boss'&&game.bossHp>0;
        return {plan,offLane,firstHit,missed,reset,complete,boss};
      }finally{progress=previous;save(PROGRESS_KEY,progress);selectedStage=1;mainMenu();}
    };
    window.__testExtractionMission__ = () => {
      const previous=JSON.parse(JSON.stringify(progress));
      try{
        start(5);
        const plan=game.objective==='extraction'&&!missionIntel(game).boss&&
          game.renderOrder.some(o=>o.type==='extraction')&&!game.renderOrder.some(o=>o.type==='boss');
        const directive=bossDirective().label.includes('LIBERA AL HÉROE');
        for(const o of [...game.groups,...game.objects])o.used=true;
        game.world=game.length-30;game.speed=0;game.x=0;targetX=0;
        const hp=game.bossHp;update(.05);
        const noPhantomBoss=game.bossHp===hp&&!game.fireTargets.some(o=>o.kind==='boss');
        game.world=game.length-14-.01;game.speed=10;update(.05);
        const fail=state==='lost'&&game.troops>0&&progress.wins===previous.wins;
        start(5);
        for(const o of [...game.groups,...game.objects])o.used=true;
        game.hero=true;game.heroGuard=false;
        const evacuation=bossDirective().label.includes('EXTRACCIÓN');
        game.world=game.length-14-.01;game.speed=10;update(.05);
        const success=state==='won'&&game.bossDestroyedAt===null&&
          progress.wins===previous.wins+1&&missionDebrief(true).awards[0].detail==='Héroe evacuado';
        start(4);const assault=game.objective==='assault'&&missionIntel(game).boss;
        return {plan,directive,noPhantomBoss,fail,evacuation,success,assault};
      }finally{progress=previous;save(PROGRESS_KEY,progress);selectedStage=1;mainMenu();}
    };
    window.__testDebtGate__ = () => {
      start(5);
      const gate=game.groups.find(g=>g.left.op==='−'),initial=gate.left.n;
      for(const o of [...game.groups,...game.objects])o.used=true;
      gate.used=false;game.world=gate.z-15;game.speed=0;game.troops=30;
      game.x=1.72;targetX=game.x;update(.5);
      const offLane=gate.left.n===initial;
      game.x=-1.72;targetX=game.x;update(.2);
      const partial=gate.left.op==='−'&&gate.left.n===initial-1&&
        gateOutcome(30,gate.left)===30-initial+1;
      const realTarget=game.fireTargets.some(o=>o.kind==='gate');
      for(let i=0;i<60;i++)update(.05);
      const redeemed=gate.left.op==='+'&&gate.left.n===8&&gate.left.redeemed===true;
      const forecast=nextGateForecast().label.includes('IZQ +8');
      for(let i=0;i<60;i++)update(.05);
      const noFarm=gate.left.n===8;
      game.speed=10;game.world=gate.z-.01;const before=game.troops;update(.05);
      const crossing=gate.used&&game.troops===before+8;
      start(5);
      const fresh=game.groups.find(g=>g.left.op==='−');
      const reset=fresh.left.n===initial&&!fresh.left.redeemed;
      mainMenu();return {offLane,partial,realTarget,redeemed,forecast,noFarm,crossing,reset};
    };
    window.__testApproachFire__ = () => {
      start(1);
      const gate=game.groups[0],base=gate.left.n,right=gate.right.n;
      game.speed=0;game.world=gate.z-15;game.x=-1.72;targetX=game.x;
      game.troops=30;
      for(let i=0;i<60;i++)update(.05);
      const gateCapped=gate.left.n===base+6&&gate.left.recruited===6;
      const oppositeUntouched=gate.right.n===right;
      const forecastLive=nextGateForecast().label.includes('+'+(base+6));
      game.x=1.72;targetX=game.x;
      for(let i=0;i<60;i++)update(.05);
      const multiplierUntouched=gate.right.n===right;
      game.x=-1.72;targetX=game.x;game.speed=10;game.world=gate.z-.01;
      const troops=game.troops;update(.05);
      const actualReward=game.troops===troops+base+6;
      for(const o of [...game.groups,...game.objects])o.used=true;
      game.world=game.length-60;game.speed=0;game.x=0;targetX=0;
      const hp=game.bossHp;update(.05);
      const outOfRange=game.bossHp===hp;
      game.world=game.length-35;game.x=3;targetX=3;update(.05);
      const offLane=game.bossHp===hp;
      game.x=0;targetX=0;update(.05);
      const earlyFire=game.bossHp<hp&&game.fireTargets.some(o=>o.kind==='boss');
      for(let i=0;i<1000;i++)update(.05);
      const floor=game.bossHp===game.bossHP*.55&&state==='playing';
      start(1);const reset=game.groups[0].left.n===base&&game.bossHp===game.bossHP;
      mainMenu();return {gateCapped,oppositeUntouched,forecastLive,multiplierUntouched,actualReward,outOfRange,offLane,earlyFire,floor,reset};
    };
    window.__testRecruitmentArt__ = () => {
      start(1);
      const gate=game.groups[0],cage=game.objects.find(o=>o.type==='cage');
      for(const o of [...game.groups,...game.objects])o.used=true;
      gate.used=false;gate.left={op:'+',n:11};game.x=-1.65;targetX=game.x;
      game.world=gate.z-.01;const before=game.troops;
      update(.05);
      const recruited=game.troops===before+11 && game.recruitment?.gained===11 &&
        game.recruitment.source==='gate' && recruitmentProgress()===0;
      const saved=game.recruitment;
      noteRecruitment(game.troops,'gate');
      const noFake=game.recruitment===saved;
      game.elapsed+=.7;const expired=recruitmentProgress()===1;
      game.troops=119;cage.used=false;cage.hp=0;game.world=cage.z-10;
      game.x=cage.x;targetX=cage.x;
      update(.05);
      const rescue=game.troops===120 && game.hero && game.heroGuard &&
        game.recruitment?.gained===1 && game.recruitment.source==='rescue' &&
        cage.liberated && cage.releasedAt===game.elapsed;
      const capped=game.recruitment.from===54 && game.recruitment.to===54;
      const render=()=>{
        ctx.fillStyle='#10232a';ctx.fillRect(0,0,W,H);drawCage(cage);
        return canvas.toDataURL();
      };
      const opening=render();game.elapsed+=.9;const opened=render();
      const different=opening!==opened;
      start(1);const reset=game.recruitment===null;
      mainMenu();
      return {recruited,noFake,expired,rescue,capped,different,reset};
    };
    window.__testFieldArt__ = () => {
      start(2);
      const z=game.world+10,x=0;
      const render=(draw,object)=>{
        ctx.fillStyle='#10232a';ctx.fillRect(0,0,W,H);draw(object);
        return canvas.toDataURL();
      };
      const barrel={x,z,variant:'barrel',used:false},spikes={...barrel,variant:'spikes'};
      const crate={x,z,used:false,bonus:.45};
      const sentry={x,z,used:false,hp:30,maxHp:30,shotTimer:0,aimX:null};
      const images=[render(drawHazard,barrel),render(drawHazard,spikes),
        render(drawCrate,crate),render(drawEnemy,sentry)];
      const distinct=new Set(images).size===4;
      const spent=render(drawCrate,{...crate,used:true})!==images[2];
      const warning=render(drawEnemy,{...sentry,shotTimer:.5,aimX:1.6})!==images[3];
      const damaged=render(drawEnemy,{...sentry,hp:12})!==images[3];
      const reward=render(drawCrate,{...crate,bonus:.60})!==images[2];
      mainMenu();
      return {distinct,spent,warning,damaged,reward};
    };
    window.__testCombatSound__ = () => {
      start(1);
      const silent=combatSoundCue()===null;
      game.fireTargets=[{kind:'enemy',x:0,z:10}];
      const first=combatSoundCue()==='fire';
      const limited=combatSoundCue()===null;
      game.elapsed+=.19;
      game.fireTargets=[{kind:'boss',x:0,z:10}];
      const metal=combatSoundCue()==='metal';
      game.elapsed+=.19;state='paused';
      const paused=combatSoundCue()===null;
      const previousMuted=settings.muted;
      settings.muted=true;
      const before=activeVoices;
      audio('fire');audio('wreck');
      const muted=activeVoices===before;
      start(1);
      const reset=game.nextFireSoundAt===0 && game.fireTargets.length===0;
      settings.muted=previousMuted;
      mainMenu();
      return {silent,first,limited,metal,paused,muted,reset};
    };
    window.__testMusicScore__ = () => {
      const signatures=sectorScores.map((_,sector)=>JSON.stringify(Array.from({length:64},(_,i)=>musicPhrase(sector,i))));
      const distinct=new Set(signatures).size===4;
      const varied=JSON.stringify(musicPhrase(0,1))!==JSON.stringify(musicPhrase(0,65));
      const valid=sectorScores.every((_,sector)=>Array.from({length:256},(_,i)=>musicPhrase(sector,i)).every(p=>p.duration>0 && [p.bass,p.melody,...p.chord].every(n=>n===null||Number.isFinite(n))));
      const prev={...settings};settings.musicMuted=false;settings.musicVolume=.35;
      start(1);const allowed=musicAllowed();
      settings.muted=true;const independent=musicAllowed();
      settings.musicMuted=true;const muted=!musicAllowed();
      settings.musicMuted=false;settings.musicVolume=0;const zero=!musicAllowed();
      settings.musicVolume=.35;state='paused';const pause=!musicAllowed();
      state='auth-blocked';const auth=!musicAllowed();
      stopMusic();const stopped=musicSector===-1&&musicBeat===0&&musicVoices.size===0;
      Object.assign(settings,prev);mainMenu();
      return {distinct,varied,valid,allowed,independent,muted,zero,pause,auth,stopped};
    };
    window.__testDeployment__ = () => {
      start(4);
      const initial=!ui.deployment.hidden&&ui.deploymentNumber.textContent==='DESPLIEGUE · 04'&&
        ui.deploymentSector.textContent===sectorNames[1]&&ui.deploymentTitle.textContent===stageNames[3];
      const before=game.world;targetX=0;update(.05);
      const live=game.world>before&&game.x>-1.65;
      updateDeployment('warning');const priority=ui.deployment.hidden;
      start(1);game.elapsed=2.41;hudUpdate();const expired=ui.deployment.hidden;
      start(1);pauseMenu();state='playing';hideScreen();hudUpdate();const noReplay=ui.deployment.hidden;
      start(2);const retry=!ui.deployment.hidden&&ui.deploymentTitle.textContent===stageNames[1];
      mainMenu();const menu=ui.deployment.hidden;
      return {initial,live,priority,expired,noReplay,retry,menu};
    };
    window.__testCommanderGesture__ = () => {
      start(2);
      const advance=commanderGesture(game,state)==='advance';
      game.elapsed=2.5;const expired=commanderGesture(game,state)==='';
      const troops=game.troops;
      game.troops+=3;noteRecruitment(troops,'gate');
      const reinforce=commanderGesture(game,state)==='reinforce';
      casualty(2,'');const rally=commanderGesture(game,state)==='rally';
      game.elapsed+=.8;state='boss';game.bossPhase=1;game.bossIntroAt=game.elapsed;
      const target=commanderGesture(game,state)==='target';
      game.bossPhase=2;game.bossAim=game.x;
      const danger=commanderGesture(game,state)==='';
      game.bossPhase=1;
      const paint=()=>{ctx.fillStyle='#182a30';ctx.fillRect(0,0,W,H);drawCommanderGesture();return canvas.toDataURL();};
      const pointing=paint();
      state='paused';const pause=commanderGesture(game,state)===''&&pointing!==paint();
      state='won';game.bossDestroyedAt=null;const noFake=commanderGesture(game,state)==='';
      game.bossDestroyedAt=t;const victory=commanderGesture(game,state)==='victory'&&paint()!==pointing;
      start(2);const reset=commanderGesture(game,state)==='advance'&&!game.troopChange;
      mainMenu();return {advance,expired,reinforce,rally,target,danger,pause,noFake,victory,reset};
    };
    window.__testMatthiasPortrait__ = () => {
      const distinct=new Set(Object.keys(matthiasFaces).map(matthiasArt)).size===4;
      start(1);
      const neutral=ui.toastPortrait.dataset.mood==='neutral';
      say('test',1,'alert');
      const alert=ui.toastPortrait.dataset.mood==='alert'&&!!ui.toastPortrait.querySelector('svg');
      const node=ui.toastPortrait.firstElementChild;
      say('test again',1,'alert');
      const reused=ui.toastPortrait.firstElementChild===node;
      say('test',1,'stern');const stern=ui.toastPortrait.dataset.mood==='stern';
      start(1);const reset=ui.toastPortrait.dataset.mood==='neutral';
      endMenu(false);const loss=ui.modal.querySelector('.debrief-quote .matthias-portrait').dataset.mood==='stern';
      mainMenu();const hq=!!ui.modal.querySelector('.hq-commander .matthias-portrait svg');
      return {distinct,neutral,alert,reused,stern,reset,loss,hq};
    };
    window.__testBossWreck__ = () => {
      start(1);state='boss';game.world=game.length-14;game.bossPhase=1;
      game.bossHp=.01;game.x=0;targetX=0;
      // Use the real victory path with a disposable copy of campaign progress.
      const saved=JSON.parse(JSON.stringify(progress));
      // set_content runs on an opaque origin: storage can be denied.
      let savedRaw=null,storageAvailable=false;
      try{savedRaw=localStorage.getItem(PROGRESS_KEY);storageAvailable=true;}catch{}
      const initialWins=progress.wins;
      try{
        update(.05);
        const immediate=state==='won'&&progress.wins===initialWins+1&&game.bossHp===0;
        const preview=document.querySelector('#wreckPreview');
        drawWorld(0);const first=preview?.toDataURL();
        t+=.7;drawWorld(0);const changed=first!==preview?.toDataURL();
        t+=.8;drawWorld(0);const settled=game.bossPreviewDone;
        update(.05);const once=progress.wins===initialWins+1;
        start(1);const reset=game.bossDestroyedAt===null&&!game.bossPreviewDone;
        mainMenu();
        return {immediate,preview:!!preview,changed,settled,once,reset};
      }finally{
        progress=saved;
        if(storageAvailable){try{if(savedRaw===null)localStorage.removeItem(PROGRESS_KEY);else localStorage.setItem(PROGRESS_KEY,savedRaw);}catch{}}
        mainMenu();
      }
    };
    window.__testAtmosphere__ = () => {
      const sectors=Object.keys(atmosphereProfiles);
      const distinct=new Set(sectors.map(s=>JSON.stringify(atmosphereLayout(s,0,false,false)))).size===4;
      const moving=sectors.every(s=>JSON.stringify(atmosphereLayout(s,0,false,false))!==JSON.stringify(atmosphereLayout(s,10,false,false)));
      const reduced=sectors.every(s=>JSON.stringify(atmosphereLayout(s,0,false,true))===JSON.stringify(atmosphereLayout(s,10,false,true)));
      const bounded=sectors.every(s=>atmosphereLayout(s,0,true,false).length<=8&&atmosphereLayout(s,0,false,false).length<=12);
      const cached=sectors.every(s=>atmosphereSprite(s)===atmosphereSprite(s));
      start(7);drawBackground();
      const before=canvas.toDataURL(),world=game.world;
      const pixel=Array.from(ctx.getImageData(Math.floor(W*.5*DPR),Math.floor(H*.2*DPR),1,1).data).join(',');
      drawAtmosphere();
      const visible=before!==canvas.toDataURL();
      const clear=pixel===Array.from(ctx.getImageData(Math.floor(W*.5*DPR),Math.floor(H*.2*DPR),1,1).data).join(',');
      const stable=game.world===world&&game.elapsed===0;
      mainMenu();return {distinct,moving,reduced,bounded,cached,visible,clear,stable};
    };
    window.__testRenderBudget__ = () => {
      const order=Array.from({length:12},(_,i)=>{
        start(i+1);
        const original=[...game.groups,...game.objects].sort((a,b)=>b.z-a.z);
        return game.renderOrder.length===original.length+1&&
          game.renderOrder[0].type===([5,6].includes(i+1)?'extraction':i+1===10?'defense':'boss')&&
          game.renderOrder[0].z===([5,6].includes(i+1)?game.length-8:i+1===10?game.length+10:game.length)&&
          original.every((o,j)=>game.renderOrder[j+1]===o);
      }).every(Boolean);
      start(2);const list=game.renderOrder;
      const gate=game.groups[0];gate.used=true;
      const live=list.includes(gate)&&list.find(o=>o===gate).used;
      drawWorld(0);drawWorld(0);
      const reused=game.renderOrder===list;
      const ranges=[['gate',-.6,125],['enemy',-1,130],['boss',-1,140]].every(([type,min,max])=>
        objectInView({type,z:min},0)&&objectInView({type,z:max},0)&&
        !objectInView({type,z:min-.01},0)&&!objectInView({type,z:max+.01},0));
      const cadence=renderInterval('playing',false,true)===0&&renderInterval('boss',false,true)===0&&
        renderInterval('won',true,true)===0&&renderInterval('paused',false,true)===100&&renderInterval('menu',false,false)===50;
      const node=document.createElement('span');
      setHudText(node,12);setHudAttr(node,'aria-valuenow',12);
      const child=node.firstChild;
      setHudText(node,12);setHudAttr(node,'aria-valuenow',12);
      const stable=node.firstChild===child&&node.getAttribute('aria-valuenow')==='12';
      setHudText(node,13);setHudAttr(node,'aria-valuenow',13);
      const changed=node.textContent==='13'&&node.getAttribute('aria-valuenow')==='13';
      mainMenu();return {order,live,reused,ranges,cadence,stable,changed};
    };
    window.__testBridgeCache__ = () => {
      start(1);
      const profile=sceneryProfile(game.n);
      const water=bridgeWaterStrip(profile[4],profile[5]);
      const waterReused=water===bridgeWaterStrip(profile[4],profile[5])&&water.width===1;
      const differentWater=water!==bridgeWaterStrip('#112233','#334455');
      bridgePreviousKey='';bridgeDeckKey='';bridgeDeckCache=null;
      game.world=0;drawBackground();drawBridge();
      const movingDirect=bridgeDeckCache===null;
      const direct=Array.from(ctx.getImageData(Math.floor(W*.53*DPR),Math.floor(H*.79*DPR),1,1).data).join(',');
      drawBackground();drawBridge();
      const cached=bridgeDeckCache;
      const cachedPixel=Array.from(ctx.getImageData(Math.floor(W*.53*DPR),Math.floor(H*.79*DPR),1,1).data).join(',');
      drawBackground();drawBridge();
      const reused=!!cached&&bridgeDeckCache===cached;
      const sameDeck=direct===cachedPixel;
      game.world=3;drawBackground();drawBridge();
      const noMovingAllocation=bridgeDeckCache===cached;
      drawBackground();drawBridge();
      const rebuilt=bridgeDeckCache!==cached&&bridgeDeckKey===bridgeGeometryKey(3,profile[0]);
      const resizedKey=bridgeGeometryKey(3,profile[0]);
      const oldW=W;W+=1;const resizeInvalidates=bridgeGeometryKey(3,profile[0])!==resizedKey;W=oldW;
      const sectorInvalidates=bridgeGeometryKey(3,'night')!==resizedKey;
      const stable=game.world===3&&game.elapsed===0;
      mainMenu();return {waterReused,differentWater,movingDirect,reused,sameDeck,noMovingAllocation,rebuilt,resizeInvalidates,sectorInvalidates,stable};
    };
    window.__testFrameDiagnostics__ = () => {
      const ring=perfRing();
      for(let i=1;i<=100;i++)perfPush(ring,i);
      const s=perfSummary(ring);
      const percentiles=s.mean===50.5&&s.p50===50&&s.p95===95&&s.p99===99;
      for(let i=101;i<=300;i++)perfPush(ring,i);
      const bounded=ring.count===240&&perfSummary(ring).p50===180;
      perfPush(ring,NaN);perfPush(ring,-1);
      const invalidIgnored=ring.count===240&&perfSummary(ring).p99===298;
      start(1);
      const disabled=!perfEnabled&&!perfAllowed()&&document.querySelector('#perfPanel').hidden;
      setPerfEnabled(true);
      perfBegin(1000);perfBegin(1016);perfPush(perfDraw,4);perfPush(perfUpdate,1);perfPush(perfRender,16);
      perfEnd(1500);
      const displayed=document.querySelector('#perfValues').textContent.includes('62.5')&&
        document.querySelector('#perfValues').textContent.includes('4.0 ms');
      state='paused';perfBegin(1600);
      const modeReset=perfFrame.count===0&&perfDraw.count===0;
      state='auth-blocked';const authHidden=!perfAllowed();perfBegin(1700);
      const hidden=document.querySelector('#perfPanel').hidden;
      setPerfEnabled(false);mainMenu();
      const reset=!perfEnabled&&perfFrame.count===0&&perfDraw.count===0;
      return {percentiles,bounded,invalidIgnored,disabled,displayed,modeReset,authHidden,hidden,reset};
    };
    window.__testAdaptiveQuality__ = () => {
      let q={level:2,bad:0,good:0};
      const step=(mean,ratio)=>q=qualityDecision(q.level,q.bad,q.good,mean,ratio);
      step(32,.6);step(32,.6);const slowDown=q.level===2;
      step(32,.6);const reduced=q.level===1;
      for(let i=0;i<3;i++)step(32,.6);const floor=q.level===0;
      for(let i=0;i<7;i++)step(16,.01);const conservative=q.level===0;
      step(16,.01);const recovered=q.level===1;
      step(32,.6);step(20,.10);step(32,.6);const hysteresis=q.level===1&&q.bad===1;
      const previous=settings.graphics;
      try{
        setGraphicsMode('high');const high=qualityBudget().name==='Alta';
        setGraphicsMode('low');const low=qualityBudget().name==='Ligera';
        setGraphicsMode('auto');start(1);
        for(let ms=0;ms<=3300;ms+=33)sampleQuality(ms);
        const auto=adaptiveLevel===1;
        sampleQuality(10000);const gap=qualityBad===0&&qualityGood===0&&qualityWindow.count===0;
        state='paused';sampleQuality(10033);const pause=qualityLast===null;
        const world=game.world,troops=game.troops;
        drawWorld(0);const stable=game.world===world&&game.troops===troops;
        return {slowDown,reduced,floor,conservative,recovered,hysteresis,high,low,auto,gap,pause,stable};
      }finally{setGraphicsMode(previous);mainMenu();}
    };
    window.__testWarningLayer__ = () => {
      const previous=settings.graphics;
      const paint=()=>{
        ctx.fillStyle='#182a30';ctx.fillRect(0,0,W,H);
        drawTacticalWarnings();return canvas.toDataURL();
      };
      try{
        start(2);const enemy=game.objects.find(o=>o.type==='enemy');
        // Isolate sentry and artillery from the new independent hazard layer.
        for(const o of game.objects)if(o.type==='hazard')o.used=true;
        game.world=enemy.z-12;enemy.shotTimer=.7;enemy.aimX=-1.65;
        setGraphicsMode('high');const sentry=paint();
        setGraphicsMode('low');const parity=sentry===paint();
        game.x=2.8;const fixed=sentry===paint();
        enemy.used=true;const absent=paint();const retired=absent!==sentry;
        state='boss';game.world=game.length-14;game.bossPhase=2;game.bossAim=0;
        const artillery=paint();
        setGraphicsMode('high');const bossParity=artillery===paint();
        game.x=2.8;const bossFixed=artillery===paint();
        state='paused';const cleared=paint()===absent;
        const stable=game.bossPhase===2&&game.bossAim===0&&enemy.aimX===-1.65;
        return {parity,fixed,retired,bossParity,bossFixed,cleared,stable,visible:artillery!==absent};
      }finally{setGraphicsMode(previous);mainMenu();}
    };
    window.__testSquadImpact__ = () => {
      start(2);game.troops=20;game.heroGuard=true;
      casualty(3,'',true);
      const shield=game.troops===20&&!game.lossCue&&!game.troopChange&&!game.heroGuard;
      casualty(3,'');
      const loss=game.troops===17&&game.lossCue.lost===3&&game.lossCue.fragments.length===3&&game.lossCue.source==='hit';
      hudUpdate();const lossHud=ui.count.parentElement.dataset.change==='loss';
      const draw=()=>{ctx.fillStyle='#10232a';ctx.fillRect(0,0,W,H);drawLossCue();return canvas.toDataURL();};
      const first=draw();game.elapsed=.6;const expired=first!==draw();
      game.elapsed=.8;hudUpdate();const resetHud=ui.count.parentElement.dataset.change==='';
      game.troops=100;casualty(10,'');const capped=game.lossCue.lost===10&&game.lossCue.fragments.length===0;
      casualty(60,'');const bounded=game.troops===30&&game.lossCue.fragments.length===6;
      applyGate({op:'÷',n:2});
      const gate=game.troops===15&&game.lossCue.source==='gate'&&game.lossCue.lost===15;
      const before=game.troops;applyGate({op:'+',n:20});noteRecruitment(before,'gate');
      hudUpdate();const gain=game.troops===35&&game.troopChange.amount===20&&ui.count.parentElement.dataset.change==='gain';
      casualty(5,'');const truncated=game.recruitment.to===30;
      start(2);hudUpdate();const retry=!game.lossCue&&!game.troopChange&&ui.count.parentElement.dataset.change==='';
      mainMenu();return {shield,loss,lossHud,expired,resetHud,capped,bounded,gate,gain,truncated,retry};
    };
    window.__testSentryAnimation__ = () => {
      start(2);const o=game.objects.find(o=>o.type==='enemy');
      game.world=o.z-25;game.x=2.8;targetX=2.8;
      const idle=sentryPose(o,game.elapsed).kind==='idle';
      update(.05);const aiming=sentryPose(o,game.elapsed).kind==='aim';
      const fixed=o.aimX;
      game.x=fixed<0?2.8:-2.8;targetX=game.x;
      o.shotTimer=.01;update(.05);
      const fired=o.firedAt===game.elapsed&&sentryPose(o,game.elapsed).kind==='fire';
      const reduced=sentryPose(o,game.elapsed,true).recoil===0;
      const paint=()=>{ctx.fillStyle='#182a30';ctx.fillRect(0,0,W,H);drawEnemy(o);return canvas.toDataURL();};
      const flash=paint();game.elapsed+=.3;const reload=sentryPose(o,game.elapsed).kind==='reload'&&flash!==paint();
      o.hp=0;update(.05);const killed=o.used&&o.destroyedAt===game.elapsed&&sentryPose(o,game.elapsed).kind==='wreck';
      const first=paint();game.elapsed+=.6;const settled=sentryPose(o,game.elapsed).age===1;
      const wreck=paint();const distinct=visualReducedMotion||first!==wreck;
      const stable=game.kills===1&&o.shotTimer===0&&o.aimX===null;
      start(2);const fresh=game.objects.find(o=>o.type==='enemy');const reset=fresh.firedAt===null&&fresh.destroyedAt===null;
      mainMenu();return {idle,aiming,fired,reduced,reload,killed,settled,distinct,stable,reset};
    };
    window.__testBossArtillery__ = () => {
      start(4);state='boss';game.world=game.length-14;game.bossPhase=1;
      game.bossClock=game.bossFire-1.01;game.troops=20;game.x=0;targetX=0;
      update(.05);const locked=game.bossPhase===2&&game.bossAim===0;
      const charge=bossArtilleryPose(game.bossPhase,.8);
      const early=bossArtilleryPose(game.bossPhase,.1);
      const charging=charge.kind==='charge'&&charge.charge>early.charge&&charge.recoil===0;
      const paint=(n,pose)=>{
        ctx.fillStyle='#182a30';ctx.fillRect(0,0,W,H);
        ctx.save();ctx.translate(W*.5,H*.7);
        paintBoss(65,0,n,pose.kind==='charge',pose);paintBossArtillery(65,n,pose);ctx.restore();
        return canvas.toDataURL();
      };
      const visible=[1,4,7,10].every(n=>paint(n,early)!==paint(n,charge)&&paint(n,charge)!==paint(n,bossArtilleryPose(3,0)));
      const before=game.troops;
      game.x=2.8;targetX=2.8;game.bossClock=.99;update(.05);
      const resolved=game.bossPhase===3&&game.bossAim===0&&game.troops===before;
      const fired=bossArtilleryPose(game.bossPhase,game.bossClock);
      const recoil=fired.kind==='impact'&&fired.recoil===1&&bossArtilleryPose(3,.3).recoil<fired.recoil&&bossArtilleryPose(3,0,true).recoil===0;
      const impact=()=>{ctx.fillStyle='#182a30';ctx.fillRect(0,0,W,H);drawBossImpact();return canvas.toDataURL();};
      const first=impact();game.x=-2.8;const fixed=first===impact();
      game.bossClock=.3;const expanding=first!==impact();
      game.bossClock=.46;update(.05);const recovered=game.bossPhase===1&&bossArtilleryPose(1,0).kind==='idle';
      const noImpact=impact()!==first;
      start(4);const reset=game.bossPhase===0&&bossArtilleryPose(0,0).kind==='idle';
      mainMenu();return {locked,charging,visible,resolved,recoil,fixed,expanding,recovered,noImpact,reset};
    };
    window.__testSectorHandoff__ = () => {
      const pairs=[[3,4,'canyon'],[6,7,'industry'],[9,10,'night']];
      const boundaries=pairs.every(([from,to,key])=>sectorHandoff(from,to)?.sector===key);
      const invalid=[[1,2],[4,5],[12,13],[3,3],[3,7],[null,4]].every(([from,to])=>sectorHandoff(from,to)===null);
      const previous=JSON.parse(JSON.stringify(progress));
      const paint=()=>{
        const card=ui.modal.querySelector('.sector-handoff'),art=card?.querySelector('canvas');
        return !!art&&art.getContext('2d').getImageData(10,10,1,1).data[3]>0;
      };
      try{
        start(3);endMenu(true);
        const preview=ui.modal.querySelector('.sector-handoff')?.dataset.sector==='canyon'&&paint();
        const saved=JSON.stringify(progress);
        ui.modal.querySelector('[data-action="next"]').click();
        const next=game.n===4&&state==='playing'&&ui.deployment.dataset.handoff==='true'&&
          ui.deploymentNumber.textContent==='NUEVO SECTOR · 04'&&JSON.stringify(progress)===saved;
        const before=game.world;update(.05);const live=game.world>before;
        updateDeployment('warning');const priority=ui.deployment.hidden;
        start(4);const retry=ui.deployment.dataset.handoff==='false'&&ui.deploymentNumber.textContent==='DESPLIEGUE · 04';
        endMenu(false);const loss=!ui.modal.querySelector('.sector-handoff');
        start(1);endMenu(true);const same=!ui.modal.querySelector('.sector-handoff');
        start(12);endMenu(true);const final=!ui.modal.querySelector('.sector-handoff');
        return {boundaries,invalid,preview,next,live,priority,retry,loss,same,final};
      }finally{progress=previous;save(PROGRESS_KEY,progress);mainMenu();}
    };
    window.__testCampaignFinale__ = () => {
      const previous=JSON.parse(JSON.stringify(progress));
      try{
        progress={unlocked:12,stars:Array(12).fill(0),best:Array(12).fill(0),wins:0};
        start(12);endMenu(true);
        const card=()=>ui.modal.querySelector('.campaign-finale');
        const partial=card()?.dataset.complete==='false'&&card()?.dataset.perfect==='false'&&card().textContent.includes('1/12');
        const art=card()?.querySelector('canvas');
        const painted=!!art&&art.getContext('2d').getImageData(10,10,1,1).data[3]>0;
        progress.stars=Array(12).fill(1);progress.best=Array(12).fill(100);
        start(12);endMenu(true);
        const complete=card()?.dataset.complete==='true'&&card()?.dataset.perfect==='false';
        const stats=campaignFinaleStats(progress);
        const records=stats.bestTotal===progress.best.reduce((a,b)=>a+b,0)&&stats.sectors.length===4;
        progress.stars=Array(12).fill(3);
        start(12);endMenu(true);
        const perfect=card()?.dataset.perfect==='true'&&card().textContent.includes('36/36');
        const unchanged=campaignFinaleStats(progress).stars===36&&progress.unlocked===12;
        mainMenu();const hq=!!ui.modal.querySelector('.finale-complete');
        start(12);endMenu(false);const loss=!card();
        start(1);endMenu(true);const normal=!card();
        return {partial,painted,complete,records,perfect,unchanged,hq,loss,normal};
      }finally{progress=previous;save(PROGRESS_KEY,progress);mainMenu();}
    };
    window.__testReplayTargets__ = () => {
      const previous=JSON.parse(JSON.stringify(progress));
      try{
        progress={unlocked:3,stars:[2,3,...Array(10).fill(0)],best:[1200,2400,...Array(10).fill(0)],wins:2};
        const types=[1,2,3,4].map(n=>replayTarget(n).kind).join(',')==='stars,record,first,locked';
        selectedStage=1;mainMenu();
        const home=ui.modal.querySelector('.replay-brief')?.dataset.target==='stars'&&ui.modal.querySelector('.replay-brief').textContent.includes((1200).toLocaleString('es-ES'));
        selectedStage=2;levelsMenu();
        const map=ui.modal.querySelector('.replay-brief')?.dataset.target==='record';
        selectedStage=3;mainMenu();const noFirst=!ui.modal.querySelector('.replay-brief');
        start(1);game.troops=30;game.hero=true;game.score=2000;
        endMenu(true);const delta=ui.modal.querySelector('.replay-delta');
        const improvement=delta?.dataset.starGain==='1'&&Number(delta?.dataset.scoreDelta)>0&&progress.stars[0]===3;
        const best=progress.best[0];
        start(1);game.troops=7;game.hero=false;game.score=0;endMenu(true);
        const lower=Number(ui.modal.querySelector('.replay-delta')?.dataset.scoreDelta)<0&&progress.best[0]===best&&progress.stars[0]===3;
        start(1);endMenu(false);const loss=!ui.modal.querySelector('.replay-delta');
        return {types,home,map,noFirst,improvement,lower,loss};
      }finally{progress=previous;save(PROGRESS_KEY,progress);selectedStage=1;mainMenu();}
    };
    window.__testMissionIntel__ = () => {
      const previous=JSON.parse(JSON.stringify(progress));
      const selected=selectedStage;
      try{
        const accurate=Array.from({length:12},(_,i)=>{
          const data=levelData(i+1),intel=missionIntel(data);
          return intel.sentries===data.objects.filter(o=>o.type==='enemy').length&&
            intel.hazards===data.objects.filter(o=>o.type==='hazard').length&&
            intel.supplies===data.objects.filter(o=>o.type==='crate').length&&
            intel.rescue===data.objects.some(o=>o.type==='cage')&&
            intel.penalties===data.groups.some(g=>[g.left,g.right].some(o=>['−','÷'].includes(o.op)))&&
            intel.multiply===data.groups.some(g=>[g.left,g.right].some(o=>o.op==='×'));
        }).every(Boolean);
        progress.unlocked=1;selectedStage=1;mainMenu();
        const card=()=>ui.modal.querySelector('.mission-intel');
        const intro=!!card()&&!card().open&&!card().querySelector('[data-kind="sentry"]')&&!card().querySelector('[data-kind="penalty"]');
        const locked=missionIntelMarkup(2)==='';
        progress.unlocked=12;selectedStage=7;levelsMenu();
        const advanced=!!card()?.querySelector('[data-kind="sentry"]')&&!!card()?.querySelector('[data-kind="penalty"]')&&!!card()?.querySelector('[data-kind="supplies"]');
        const noSpoilers=!card().querySelector('[data-x],[data-z],[data-lane],[data-order]');
        card().querySelector('summary').click();const open=card().open;
        const before=JSON.stringify(progress);
        const snapshot=JSON.stringify(levelData(7));missionIntelMarkup(7);
        const stable=before===JSON.stringify(progress)&&snapshot===JSON.stringify(levelData(7));
        start(7);const play=state==='playing'&&game.n===7&&ui.screen.hidden;
        return {accurate,intro,locked,advanced,noSpoilers,open,stable,play};
      }finally{progress=previous;selectedStage=selected;mainMenu();}
    };
    window.__testFormationMarch__ = () => {
      start(2);
      const poses=Array.from({length:16},(_,i)=>marchPose(i*.5,0,true));
      const frames=new Set(poses.map(p=>p.frame)).size===4;
      const stagger=JSON.stringify(marchPose(5,0,true))!==JSON.stringify(marchPose(5,7,true));
      const bounded=poses.every(p=>p.frame>=0&&p.frame<4&&p.bob>=-.055&&p.bob<=0&&Math.abs(p.sway)<=.025);
      const staticPose=JSON.stringify(marchPose(0,0,false));
      const staticModes=[marchPose(10,4,false),marchPose(10,4,true,true)].every(p=>JSON.stringify(p)===staticPose);
      const q={x:100,y:100},s=25,pose=marchPose(5,2,true),muzzle=soldierMuzzle(q,s,pose,2);
      const aligned=Math.abs(muzzle.x-(100+25*(.65+pose.sway)-2))<.00001;
      const stableWorld=game.world,stableX=game.x,troops=game.troops;
      const draw=()=>{ctx.fillStyle='#182a30';ctx.fillRect(0,0,W,H);drawSoldier(game.x,game.world+3.8,0);return canvas.toDataURL();};
      const first=draw();t+=1;const noWallClock=first===draw();
      game.world+=1.3;const moving=visualReducedMotion||first!==draw();
      game.world=stableWorld;const unchanged=game.x===stableX&&game.troops===troops;
      mainMenu();return {frames,stagger,bounded,staticModes,aligned,noWallClock,moving,unchanged};
    };
    window.__testLateralManeuver__ = () => {
      start(2);targetX=3;
      const before=game.x;update(.05);
      const right=game.x>before&&game.lateralLean>0&&currentSoldierPose(0).tilt>=0;
      const sameMovement=Math.abs(game.x-lerp(before,3,1-Math.exp(-11*.05)))<1e-8;
      for(let i=0;i<5;i++){targetX=-3;update(.05);}
      const left=game.lateralLean<0;
      targetX=game.x;const prior=Math.abs(game.lateralLean);
      for(let i=0;i<10;i++)update(.05);
      const recover=Math.abs(game.lateralLean)<prior;
      const bounded=Math.abs(nextLateralLean(0,100,.05))<=1&&Math.abs(nextLateralLean(0,-100,.05))<=1;
      const reduced=maneuverPose(10,0,true,true,true,1);
      const paused=maneuverPose(10,0,false,false,false,1);
      const staticPose=reduced.tilt===0&&reduced.compression===1&&paused.tilt===0&&paused.compression===1;
      const pose=maneuverPose(0,0,false,true,false,1);
      const muzzle=soldierMuzzle({x:100,y:100},25,pose,0);
      const x=25*.65,y=25*(-.63)*pose.compression;
      const aligned=Math.abs(muzzle.x-(100+x*Math.cos(pose.tilt)-y*Math.sin(pose.tilt)))<1e-8;
      const paint=lean=>{game.lateralLean=lean;ctx.fillStyle='#182a30';ctx.fillRect(0,0,W,H);drawSoldier(game.x,game.world+3.8,0);return canvas.toDataURL();};
      const different=visualReducedMotion||paint(-1)!==paint(1);
      start(2);const reset=game.lateralLean===0;
      mainMenu();return {right,sameMovement,left,recover,bounded,staticPose,aligned,different,reset};
    };
    window.__testBossCombatStance__ = () => {
      start(4);state='boss';game.world=game.length-14;game.bossPhase=1;
      game.x=0;targetX=0;update(.05);
      const aiming=currentSoldierPose(0);
      const aim=aiming.stance==='aim'&&aiming.weaponOffset<0&&currentSoldierPose(-1).stance==='march';
      game.bossPhase=2;game.bossAim=0;game.bossClock=.2;
      const braced=currentSoldierPose(0);
      const guard=braced.stance==='guard'&&braced.compression<aiming.compression&&currentSoldierPose(-1).stance==='guard';
      game.x=2.8;targetX=2.8;update(.05);
      const evaded=currentSoldierPose(0).stance!=='guard';
      game.fireTargets=[];const noTarget=currentSoldierPose(0).stance==='march';
      const signatures=['march','aim','guard'].map(stance=>pawnSprite('troop',1,stance).toDataURL());
      const distinct=new Set(signatures).size===3;
      const cache=pawnSprite('troop',1,'aim')===pawnSprite('troop',1,'aim')&&pawnCombatSprites.size<=6;
      const muzzle=soldierMuzzle({x:0,y:0},25,aiming,0);
      const aligned=Math.abs(muzzle.y-25*(-.63+aiming.weaponOffset)*aiming.compression)<1e-8;
      state='paused';const pause=currentSoldierPose(0).stance==='march';
      start(4);const reset=currentSoldierPose(0).stance==='march';
      mainMenu();return {aim,guard,evaded,noTarget,distinct,cache,aligned,pause,reset};
    };
    window.__testBossSound__ = () => {
      const events=['charge','fire','wreck'];
      const distinct=events.every(event=>new Set([1,4,7,10].map(n=>JSON.stringify(bossSoundPlan(n,event)))).size===4);
      const bounded=Array.from({length:12},(_,i)=>events.every(event=>{
        const plan=bossSoundPlan(i+1,event);
        return plan.length>=2&&plan.length<=3&&plan.every(v=>v.args.slice(0,3).every(x=>Number.isFinite(x)&&x>0));
      })).every(Boolean);
      start(4);state='boss';game.world=game.length-14;game.bossPhase=1;
      game.bossClock=game.bossFire-1.01;game.x=2.8;targetX=2.8;game.troops=20;
      const original=audio,cues=[],saved=JSON.parse(JSON.stringify(progress));
      try{
        audio=what=>cues.push(what);
        update(.05);update(.05);
        const charge=game.bossPhase===2&&cues.filter(x=>x==='boss-charge').length===1;
        game.x=-2.8;targetX=-2.8;game.bossClock=.99;update(.05);update(.05);
        const fire=game.bossPhase===3&&cues.filter(x=>x==='boss-fire').length===1&&!cues.includes('impact');
        state='paused';update(.05);const pause=cues.filter(x=>x.startsWith('boss-')).length===2;
        state='boss';game.x=0;targetX=0;game.bossHp=.01;update(.05);
        const wreck=state==='won'&&cues.filter(x=>x==='boss-wreck').length===1&&cues.includes('win')&&!cues.includes('wreck');
        const noRepeat=cues.filter(x=>x.startsWith('boss-')).length===3;
        return {distinct,bounded,charge,fire,pause,wreck,noRepeat};
      }finally{audio=original;progress=saved;save(PROGRESS_KEY,progress);mainMenu();}
    };
    window.__testStart__ = n => start(n);
    window.__testShowResult__ = (n,troops,hero,won=true) => {
      start(n);game.troops=troops;game.hero=hero;endMenu(won);
    };
    window.__testStep__ = (seconds, x, tacticalBoss=false) => {
      if(x !== undefined){targetX=x;game.x=x;}
      for(let i=0;i<seconds*20;i++){
        if(state!=="playing" && state!=="boss")break;
        if(state==="playing" && tacticalBoss){
          // Play the actual lane-changing mechanics: when a sentry
          // acquires a fixed aim point, steer away and stay out until
          // the volley resolves. No teleporting or damage bypass.
          const sentry=game.objects.find(o=>o.type==='enemy' &&
             !o.used && o.shotTimer>0 && o.aimX!==null);
          const objective=game.objects.find(o=>(o.demolition||o.convoyThreat&&!o.convoyFired)&&!o.used&&o.z-game.world>0&&o.z-game.world<=28);
          targetX=objective?objective.x:sentry?(sentry.aimX>=0?-2.85:2.85):x;
        }else if(state==="boss" && tacticalBoss){
          // Fire down the center unless a red marker locks that lane;
          // then move across the telegraphed artillery footprint.
          const desired=game.bossPhase===2
            ? (game.bossAim>=0?-2.85:2.85) : (liveBossParts()[0]?.x??0);
          targetX=desired;
          game.x=desired;
        }
        t+=.05;update(.05);
      }
    };
    // Test-only sentry fixture: deterministic fixed target inside the
    // actual game update path, never inserted into production HTML.
    window.__testSetupSentry__ = () => {
      start(2);
      const o=game.objects.find(o=>o.type==='enemy');
      game.world=o.z-27;
      game.speed=0;game.x=0;targetX=0;game.troops=18;
      o.hp=999;o.maxHp=999;
    };
    window.__testSentryState__ = () => {
      const o=game.objects.find(o=>o.type==='enemy');
      return {aimX:o.aimX,windup:o.shotTimer,reload:o.reload,
              used:o.used,troops:game.troops,score:game.score};
    };
    window.__testKillSentry__ = () => {
      game.objects.find(o=>o.type==='enemy').hp=0;
    };
    // Use real cage liberation and combat update paths: fixtures only
    // position the squad, never skip the rescue/impact mechanics.
    window.__testSetupRescue__ = () => {
      start(2);
      const cage=game.objects.find(o=>o.type==='cage');
      game.world=cage.z-5;game.speed=0;
      game.x=cage.x;targetX=cage.x;game.troops=45;
      cage.hp=1;
    };
    window.__testGrantEscort__ = () => {
      game.hero=true;game.heroGuard=true;
      hudUpdate();
    };
    window.__testSetupHazardWithEscort__ = () => {
      start(2);
      const hazard=game.objects.find(o=>o.type==='hazard');
      // Already passed gates must not fire again when a test fixture jumps
      // forward in the same level; otherwise the previous gate adds troops
      // while the hazard subtracts them and masks the real casualty.
      for(const gate of game.groups)if(gate.z<hazard.z)gate.used=true;
      game.world=hazard.z-.3;game.speed=0;
      game.x=hazard.x;targetX=hazard.x;game.troops=25;
      game.hero=true;game.heroGuard=true;
      hudUpdate();
      // Return fixture baseline atomically before requestAnimationFrame
      // can run between separate Playwright evaluate calls.
      return game.troops;
    };
    window.__testBossDamageArt__ = () => {
      const counts=[];
      for(const n of [1,4,7,10]){
        const signatures=[];
        for(const ratio of [1,.75,.50,.25,0]){
          ctx.fillStyle='#10232a';ctx.fillRect(0,0,W,H);
          ctx.save();ctx.translate(W/2,H*.65);
          paintBoss(65,0,n,true);paintBossDamage(65,n,ratio,.42);
          ctx.restore();signatures.push(canvas.toDataURL());
        }
        counts.push(new Set(signatures).size);
      }
      return {counts,stages:[1,.76,.75,.51,.5,.26,.25,.01,0].map(bossDamageStage)};
    };
    window.__testBossArt__ = () => {
      // Render each real boss in isolation on the game canvas, comparing
      // output while holding the camera, lighting and animation phase fixed.
      const signatures=[],families=[];
      ctx.save();
      for(let n=1;n<=12;n++){
        ctx.fillStyle='#10232a';ctx.fillRect(0,0,W,H);
        ctx.save();ctx.translate(W/2,H*.65);paintBoss(65,0,n);ctx.restore();
        signatures.push(canvas.toDataURL());families.push(bossAppearance(n).family);
      }
      ctx.restore();
      return {unique:new Set(signatures).size,families};
    };
    window.__testSetupBossWithEscort__ = () => {
      start(4);
      game.world=game.length-14;game.speed=0;
      game.x=0;targetX=0;game.troops=30;
      game.bossHp=99999;game.bossPhase=2;game.bossClock=.97;game.bossAim=0;
      game.hero=true;game.heroGuard=true;
      state='boss';hudUpdate();
    };
    // Exercise cached sprite artwork without relying on the current camera.
    window.__testPawnArt__ = () => {
      const roles=['troop','commander','escort'];
      const sprites=roles.map(role=>pawnSprite(role,1));
      const signatures=sprites.map(sprite=>{
        const pixels=sprite.getContext('2d').getImageData(0,0,sprite.width,sprite.height).data;
        const colors=new Set();let opaque=0;
        for(let i=0;i<pixels.length;i+=4){
          if(pixels[i+3]===255){opaque++;colors.add(pixels.slice(i,i+3).join(','));}
        }
        return {opaque,colors:colors.size,signature:sprite.toDataURL()};
      });
      const cacheReuse=pawnSprite('troop',1)===sprites[0];
      const motion=pawnSprite('troop',0).toDataURL()!==pawnSprite('troop',2).toDataURL();
      for(const role of roles)for(let frame=0;frame<4;frame++)pawnSprite(role,frame);
      return {unique:new Set(signatures.map(s=>s.signature)).size,
              minOpaque:Math.min(...signatures.map(s=>s.opaque)),
              minColors:Math.min(...signatures.map(s=>s.colors)),
              cacheReuse,motion,cacheSize:pawnSprites.size};
    };
    // The HUD is closure-private in production; expose a deterministic visual
    // fixture only in this in-memory test document.
    window.__testSetBossDirective__ = x => {
      state='boss';game.bossPhase=1;game.bossClock=0;game.x=x;targetX=x;
      hudUpdate();
    };
    requestAnimationFrame(frame);'''
)

with sync_playwright() as p:
    browser_args = {'headless': True, 'args': ['--no-sandbox']}
    if which('chromium'):
        browser_args['executable_path'] = which('chromium')
    browser = p.chromium.launch(**browser_args)
    # Dedicated menu layout checks on narrow handsets.
    for width in (360,390,430):
        layout = browser.new_page(viewport={'width':width,'height':800}, is_mobile=True, has_touch=True)
        layout_errors=[]
        layout.on('pageerror', lambda e: layout_errors.append(str(e)))
        layout.set_content(HTML)
        assert layout.locator('.hq-mission').is_visible()
        assert 'SARGENTO CHATARRA' in layout.locator('.hq-mission').inner_text()
        assert layout.locator('.hq-stat').count() == 3
        assert layout.locator('.hq-controls').get_attribute('open') is None
        layout.locator('.hq-controls summary').click()
        assert layout.locator('.hq-controls').get_attribute('open') is not None
        for view in ('menu','select'):
            if view == 'select':
                layout.locator('[data-action="levels"]').click()
                assert layout.locator('.sector-card').count() == 4
                assert layout.locator('button.level').count() == 12
                assert layout.locator('button.level[aria-pressed="true"]').count() == 1
                assert layout.locator('button.level:not([disabled])').count() == 1
                assert layout.locator('.sector-card canvas').count() == 4
            assert layout.evaluate("""() => {
                const modal=document.querySelector('#modal');
                const r=modal.getBoundingClientRect();
                return r.left>=-1 && r.right<=innerWidth+1 &&
                    modal.scrollWidth<=modal.clientWidth+1 &&
                    document.documentElement.scrollWidth<=innerWidth+1;
            }"""), (width,view)
        layout.locator('[data-action="menu"]').click()
        assert layout.locator('.hq-mission').is_visible()
        assert not layout_errors, layout_errors
        layout.close()
    for width,height in [(1440,900),(390,844)]:
        page = browser.new_page(viewport={'width':width,'height':height})
        errors=[]
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.set_content(TEST_HTML)
        assert page.title() == 'Matthias Bridge Squad — ShadowOps'
        boss_sound = page.evaluate('__testBossSound__()')
        assert all(boss_sound.values()), boss_sound
        stance = page.evaluate('__testBossCombatStance__()')
        assert all(stance.values()), stance
        maneuver = page.evaluate('__testLateralManeuver__()')
        assert all(maneuver.values()), maneuver
        march = page.evaluate('__testFormationMarch__()')
        assert all(march.values()), march
        intel = page.evaluate('__testMissionIntel__()')
        assert all(intel.values()), intel
        replay_targets = page.evaluate('__testReplayTargets__()')
        assert all(replay_targets.values()), replay_targets
        finale = page.evaluate('__testCampaignFinale__()')
        assert all(finale.values()), finale
        handoff = page.evaluate('__testSectorHandoff__()')
        assert all(handoff.values()), handoff
        artillery = page.evaluate('__testBossArtillery__()')
        assert all(artillery.values()), artillery
        sentry_animation = page.evaluate('__testSentryAnimation__()')
        assert all(sentry_animation.values()), sentry_animation
        impact = page.evaluate('__testSquadImpact__()')
        assert all(impact.values()), impact
        warnings = page.evaluate('__testWarningLayer__()')
        assert all(warnings.values()), warnings
        quality = page.evaluate('__testAdaptiveQuality__()')
        assert all(quality.values()), quality
        page.locator('.audio-settings summary').click()
        page.locator('[data-graphics]').select_option('low')
        assert page.locator('[data-graphics]').input_value() == 'low'
        page.locator('[data-graphics]').select_option('auto')
        page.locator('.audio-settings summary').click()
        diagnostics = page.evaluate('__testFrameDiagnostics__()')
        assert all(diagnostics.values()), diagnostics
        assert page.locator('#perfPanel').is_hidden()
        page.locator('.audio-settings summary').click()
        page.locator('[data-diagnostics]').check()
        assert page.locator('#perfPanel').is_visible()
        page.locator('[data-diagnostics]').uncheck()
        assert page.locator('#perfPanel').is_hidden()
        page.locator('.audio-settings summary').click()
        bridge_cache = page.evaluate('__testBridgeCache__()')
        assert all(bridge_cache.values()), bridge_cache
        render_budget = page.evaluate('__testRenderBudget__()')
        assert all(render_budget.values()), render_budget
        atmosphere = page.evaluate('__testAtmosphere__()')
        assert all(atmosphere.values()), atmosphere
        wreck = page.evaluate('__testBossWreck__()')
        assert all(wreck.values()), wreck
        portrait = page.evaluate('__testMatthiasPortrait__()')
        assert all(portrait.values()), portrait
        deployment = page.evaluate('__testDeployment__()')
        assert all(deployment.values()), deployment
        gestures = page.evaluate('__testCommanderGesture__()')
        assert all(gestures.values()), gestures
        depth = page.evaluate('__testBridgeDepth__()')
        assert all(depth.values()), depth
        score = page.evaluate('__testMusicScore__()')
        assert all(score.values()), score
        page.locator('.audio-settings summary').click()
        page.locator('[data-audio="musicMuted"]').check()
        assert not page.locator('[data-audio="muted"]').is_checked()
        page.locator('[data-audio="musicMuted"]').uncheck()
        page.locator('#musicVolume').fill('42')
        assert page.locator('#sfxVolume').input_value() == '70'
        page.locator('#musicVolume').fill('35')
        page.locator('.audio-settings summary').click()
        combat_sound = page.evaluate('__testCombatSound__()')
        assert all(combat_sound.values()), combat_sound
        field_art = page.evaluate('__testFieldArt__()')
        assert all(field_art.values()), field_art
        recruitment = page.evaluate('__testRecruitmentArt__()')
        assert all(recruitment.values()), recruitment
        fire = page.evaluate('__testLiveFire__()')
        assert all(fire.values()), fire
        barrel_chain=page.evaluate('__testBarrelChain__()')
        assert all(barrel_chain.values()), barrel_chain
        barrel_combat=page.evaluate('__testBarrelCombat__()')
        assert all(barrel_combat.values()), barrel_combat
        final_boss=page.evaluate('__testFinalBossParts__()')
        assert all(final_boss.values()), final_boss
        armament=page.evaluate('__testArmamentCrate__()')
        assert all(armament.values()), armament
        escort=page.evaluate('__testEscortMission__()')
        assert all(escort.values()), escort
        survival=page.evaluate('__testSurvivalMission__()')
        assert all(survival.values()), survival
        demolition=page.evaluate('__testDemolitionMission__()')
        assert all(demolition.values()), demolition
        extraction=page.evaluate('__testExtractionMission__()')
        assert all(extraction.values()), extraction
        debt_gate=page.evaluate('__testDebtGate__()')
        assert all(debt_gate.values()), debt_gate
        approach_fire=page.evaluate('__testApproachFire__()')
        assert all(approach_fire.values()), approach_fire
        arrival=page.evaluate('__testBossArrival__()')
        assert all(arrival.values()), arrival
        # Read the initial HUD synchronously before any animation frame can advance it.
        assert page.evaluate("""() => {
            __testStart__(1);
            return document.querySelector('#routePercent').textContent==='0%' &&
                document.querySelector('#hudBossBar').hidden;
        }""")
        assert page.locator('#muteBtn').get_attribute('aria-pressed') == 'false'
        assert page.evaluate("""() => {
            const hud=document.querySelector('#hud');
            const top=hud.querySelector('.top').getBoundingClientRect();
            const bottom=hud.querySelector('.bottom').getBoundingClientRect();
            const pause=document.querySelector('#pauseBtn').getBoundingClientRect();
            return top.left>=0 && top.right<=innerWidth &&
                bottom.left>=0 && bottom.right<=innerWidth &&
                pause.width>=44 && pause.height>=44 && bottom.top>top.bottom;
        }""")
        assert page.evaluate("""() => {
            __testHudBossArmor__();
            return !document.querySelector('#hudBossBar').hidden &&
                document.querySelector('#hudBossPercent').textContent==='42%' &&
                document.querySelector('.bossbar-track').getAttribute('aria-valuenow')==='42';
        }""")
        page.evaluate('__testStart__(1)')
        assert page.locator('#hudBossBar').is_hidden()
        page.keyboard.press('Escape')
        page.locator('[data-action="menu"]').click()
        scenery = page.evaluate('__testSceneryArt__()')
        assert scenery['unique'] == 12, scenery
        assert scenery['sectors'] == ['estuary']*3+['canyon']*3+['industry']*3+['night']*3, scenery
        assert scenery['reused'] and scenery['replaced'] and scenery['sized'], scenery
        combat_art = page.evaluate('__testCombatArt__()')
        assert combat_art == {'kinds':['ring','smoke','spark'],
                              'changed':True,'bounded':True,'expired':True}, combat_art
        # Gate advice must follow actual arithmetic, including capped ties.
        assert page.evaluate('__testGateVisual__({op:"+",n:11},7,{op:"×",n:2},true)') == {
            'result':18, 'good':True, 'recommended':True, 'equal':False}
        assert page.evaluate('__testGateVisual__({op:"×",n:3},110,{op:"+",n:30},true)')['equal']
        assert not page.evaluate('__testGateVisual__({op:"+",n:11},7,{op:"×",n:2},false)')['recommended']
        assert not page.evaluate('__testGateVisual__({op:"−",n:5},7,{op:"×",n:2},true)')['good']
        assert page.evaluate('__testGateArt__()') == 3
        art = page.evaluate('__testPawnArt__()')
        assert art['unique'] == 3 and art['minOpaque'] > 1000 and art['minColors'] > 12, art
        assert art['cacheReuse'] and art['motion'] and art['cacheSize'] == 12, art
        assert page.evaluate('__MBS_TEST__.getState()') == 'menu'
        # World-space deck seams cannot slide with a small camera movement.
        assert page.evaluate('__testBridgeGrid__(0,4)') == 148
        assert page.evaluate('__testBridgeGrid__(1,4)') == 148
        assert page.evaluate('__testBridgeGrid__(2,4)') == 152
        assert page.evaluate('__testBridgeGrid__(0,11)') == page.evaluate('__testBridgeGrid__(2,11)')
        # Exercise the real Canvas renderer on desktop and mobile, including
        # its water, deck, side strips and rail geometry.
        assert page.evaluate('__testBridgePixels__()') >= 8
        page.locator('[data-action="levels"]').click()
        assert page.locator('button.level').count() == 12
        assert page.locator('.sector-card').count() == 4
        assert page.locator('#selectedName').inner_text() == '1. El primer puente'
        assert page.locator('button.level:not([disabled])').count() == 1
        assert '18 tropas' in page.locator('#starTarget').inner_text()
        page.locator('[data-action="play"]').click()
        assert page.evaluate('__MBS_TEST__.getState()') == 'playing'
        # Pointer coordinates must map to the leader's projected position,
        # on both narrow phones and wide desktop viewports.
        projected_scale = min(width * .115, height * .145) / (1 + 5.5 * .042)
        page.mouse.move(width / 2 + projected_scale * 1.65, height * .75)
        page.evaluate('__testStep__(1)')
        assert abs(page.evaluate('__MBS_TEST__.getSnapshot().x') - 1.65) < .03
        # The next gate's real outcomes are repeated in the HUD while there
        # is still time to steer, rather than relying on tiny perspective text.
        assert page.locator('#gatePreview').is_visible()
        preview = page.locator('#gatePreview').inner_text()
        assert 'PUERTA' in preview and 'IZQ' in preview and 'DER' in preview
        assert 'MEJOR: IZQ' in preview, preview
        # The mathematical forecast must use the exact gameplay operation.
        assert page.evaluate('__MBS_TEST__.gateOutcome(7, {op:"+", n:11})') == 18
        assert page.evaluate('__MBS_TEST__.gateOutcome(7, {op:"×", n:2})') == 14
        assert page.evaluate('__MBS_TEST__.gateOutcome(110, {op:"×", n:3})') == 120
        assert page.evaluate('__MBS_TEST__.gateOutcome(9, {op:"÷", n:2})') == 4
        assert page.evaluate('__MBS_TEST__.gateOutcome(9, {op:"−", n:99})') == 1
        # Boss auto-fire is now an actual lane mechanic: it cannot deal
        # any damage from the outside railing and peaks at center.
        damage_art = page.evaluate('__testBossDamageArt__()')
        assert damage_art['counts'] == [5,5,5,5], damage_art
        assert damage_art['stages'] == [0,0,1,1,2,2,3,3,4], damage_art
        boss_art = page.evaluate('__testBossArt__()')
        assert boss_art['unique'] == 12, boss_art
        assert boss_art['families'] == [0]*3+[1]*3+[2]*3+[3]*3, boss_art
        assert page.evaluate('__MBS_TEST__.bossAimFactor(0)') == 1
        assert page.evaluate('__MBS_TEST__.bossAimFactor(-3.05)') == 0
        assert 0 < page.evaluate('__MBS_TEST__.bossAimFactor(1.65)') < 1
        page.keyboard.press('p')
        assert page.evaluate('__MBS_TEST__.getState()') == 'paused'
        page.locator('[data-action="resume"]').click()
        assert page.evaluate('__MBS_TEST__.getState()') == 'playing'
        page.evaluate('__testStep__(45,-1.65,true)')
        assert page.evaluate('__MBS_TEST__.getState()') == 'won'
        assert page.evaluate('__MBS_TEST__.getProgress().unlocked') == 2
        assert page.evaluate('__MBS_TEST__.getProgress().stars[0]') == 3
        assert page.locator('.debrief-award[data-earned="true"]').count() == 3
        assert page.locator('.debrief-record').inner_text() == 'NUEVO RÉCORD'
        assert page.locator('.debrief-stars .stars').get_attribute('aria-label') == '3 de 3 estrellas'
        assert page.locator('.debrief-intel').is_visible()
        assert page.locator('#starAudit').get_attribute('data-met') == 'true'
        assert 'Estrella de supervivientes: ' in page.locator('#starAudit').inner_text()
        # R from victory replays the same operation without erasing progress.
        before_replay = page.evaluate('__MBS_TEST__.getProgress()')
        page.keyboard.press('r')
        assert page.evaluate('__MBS_TEST__.getState()') == 'playing'
        assert page.evaluate('__MBS_TEST__.getSnapshot().level') == 1
        assert page.evaluate('__MBS_TEST__.getProgress()') == before_replay
        page.evaluate('__testStep__(45,-1.65,true)')
        assert page.evaluate('__MBS_TEST__.getState()') == 'won'
        assert page.evaluate('__MBS_TEST__.getProgress().wins') == before_replay['wins'] + 1
        # A near miss needs an actionable delta, not an unexplained 2★.
        page.evaluate('__testShowResult__(1,15,true)')
        assert page.locator('#starAudit').get_attribute('data-met') == 'false'
        assert '15/18' in page.locator('#starAudit').inner_text()
        assert 'faltaron 3' in page.locator('#starAudit').inner_text()
        assert page.locator('.debrief-award[data-earned="true"]').count() == 2
        assert page.locator('.debrief-stars .stars').get_attribute('aria-label') == '2 de 3 estrellas'
        saved = page.evaluate('__MBS_TEST__.getProgress()')
        page.evaluate('__testDebriefLoss__()')
        assert page.locator('.debrief-award[data-earned="true"]').count() == 0
        assert page.locator('.debrief-stars .stars').get_attribute('aria-label') == '0 de 3 estrellas'
        assert page.locator('.debrief-record').inner_text() == 'REAGRUPAMIENTO'
        assert page.evaluate('__MBS_TEST__.getProgress()') == saved
        assert page.evaluate("""() => {
            const m=document.querySelector('#modal');
            return m.scrollWidth<=m.clientWidth+1 && m.getBoundingClientRect().right<=innerWidth+1;
        }""")
        # The record is persisted for replay motivation and must be visible
        # from the real level selector, not only on the immediately prior
        # victory panel.
        page.locator('[data-action="levels"]').click()
        first_level = page.locator('button.level[data-level="1"]')
        assert 'MEJOR ' in first_level.inner_text()
        assert page.locator('button.level[data-level="2"]').is_enabled()
        page.locator('button.level[data-level="2"]').click()
        assert '20 tropas' in page.locator('#starTarget').inner_text()
        page.locator('[data-action="play"]').click()
        assert page.evaluate('__MBS_TEST__.getSnapshot().level') == 2
        assert not errors, errors
        page.close()
        print('OK viewport', width, height, 'campaign unlock, 3-star victory, pause, navigation')
    page=browser.new_page()
    page.set_content(TEST_HTML)
    for level in range(1,13):
        outcomes=[]
        for side in (-1.65,1.65):
            page.evaluate('n => __testStart__(n)',level)
            page.evaluate('side => __testStep__(65, side, true)',side)
            outcomes.append(page.evaluate('__MBS_TEST__.getState()'))
        assert 'won' in outcomes, (level,outcomes)
    print('OK all 12 levels have at least one winning route with intentional boss aim/dodge')
    page.evaluate('__testStart__(1)')
    page.evaluate('__testStep__(20, -3.05)')
    assert page.evaluate('__MBS_TEST__.getState()') == 'boss', 'lane boss must start'
    # Reset the visual fixture to phase one: the approach duration varies by
    # route, while these assertions deliberately cover the two firing cues.
    page.evaluate('__testSetBossDirective__(-3.05)')
    assert page.locator('#gatePreview').is_hidden(), 'gate forecast must not distract during boss phase'
    assert page.locator('#bossDirective').is_visible()
    assert 'FUERA DE ALCANCE' in page.locator('#bossDirective').inner_text()
    before = page.evaluate('__MBS_TEST__.getSnapshot().bossHp')
    page.evaluate('__testStep__(0.6,-3.05)')
    assert page.evaluate('__MBS_TEST__.getSnapshot().bossHp') == before, 'outside lane must not damage boss'
    page.evaluate('__testSetBossDirective__(0)')
    assert 'EN MIRA' in page.locator('#bossDirective').inner_text()
    page.evaluate('__testStep__(0.6,0)')
    assert page.evaluate('__MBS_TEST__.getSnapshot().bossHp') < before, 'center firing must damage boss'
    print('OK boss requires center firing lane while leaving room to dodge')
    # A mid-level sentry must place an advance red warning on the
    # current lane. Staying still causes casualties; moving after the
    # lock dodges, and killing the sentry interrupts an armed shot.
    page.evaluate('__testSetupSentry__()')
    page.evaluate('__testStep__(.1,0)')
    warning=page.evaluate('__testSentryState__()')
    assert warning['aimX']==0 and 0 < warning['windup'] <= 1, warning
    assert page.locator('#threatDirective').is_visible()
    assert 'TIRADOR FIJANDO' in page.locator('#threatDirective').inner_text()
    assert 'DERECHA' in page.locator('#threatDirective').inner_text()
    before=warning['troops']
    page.evaluate('__testStep__(1.1,0)')
    hit=page.evaluate('__testSentryState__()')
    assert hit['troops'] < before and hit['windup']==0, (warning,hit)
    assert page.locator('#threatDirective').is_hidden()
    print('OK mid-level sentry telegraphs and damages a stationary squad')

    page.evaluate('__testSetupSentry__()')
    page.evaluate('__testStep__(.1,0)')
    troops=page.evaluate('__testSentryState__().troops')
    page.evaluate('__testStep__(1.1,3.05)')
    dodged=page.evaluate('__testSentryState__()')
    assert dodged['troops']==troops and dodged['score']>=35, dodged
    assert dodged['aimX'] is None and dodged['windup']==0
    assert page.locator('#threatDirective').is_hidden()
    print('OK dodging the fixed red marker preserves troops')

    page.evaluate('__testSetupSentry__()')
    page.evaluate('__testStep__(.1,0)')
    troops=page.evaluate('__testSentryState__().troops')
    page.evaluate('__testKillSentry__()')
    page.evaluate('__testStep__(1.1,0)')
    neutralized=page.evaluate('__testSentryState__()')
    assert neutralized['troops']==troops and neutralized['used']
    assert neutralized['windup']==0 and neutralized['aimX'] is None
    print('OK neutralizing a sentry cancels its pending attack')


    # Rescuing the prisoner now matters in combat: one ranged hit can
    # be intercepted. The actual cage, sentry and boss update paths are used.
    for width,height in [(1440,900),(390,844)]:
        escort_page=browser.new_page(viewport={'width':width,'height':height})
        escort_page.set_content(TEST_HTML)
        assert escort_page.locator('#heroGuard').is_hidden()
        escort_page.evaluate('__testSetupRescue__()')
        escort_page.evaluate('__testStep__(.1)')
        rescue=escort_page.evaluate('__MBS_TEST__.getSnapshot()')
        assert rescue['hero'] and rescue['heroGuard'] and rescue['heroBlocks']==0, rescue
        assert escort_page.locator('#heroGuard').is_visible()
        assert 'ESCUDO LISTO' in escort_page.locator('#heroGuard').inner_text()
        assert escort_page.evaluate("document.documentElement.scrollWidth <= innerWidth"), 'escort HUD overflows horizontally'
        escort_page.evaluate('__testSetupSentry__()')
        escort_page.evaluate('__testGrantEscort__()')
        troops=escort_page.evaluate('__MBS_TEST__.getSnapshot().troops')
        escort_page.evaluate('__testStep__(.1,0)')
        escort_page.evaluate('__testStep__(1.1,0)')
        blocked=escort_page.evaluate('__MBS_TEST__.getSnapshot()')
        assert blocked['troops']==troops and blocked['heroBlocks']==1 and not blocked['heroGuard'], blocked
        assert escort_page.locator('#heroGuard').is_hidden(), 'used shield must vanish'
        # The same sentry's second volley must actually hurt after the escort
        # spends its only charge (no recurring invulnerability).
        escort_page.evaluate('__testStep__(2.3,0)')
        escort_page.evaluate('__testStep__(1.1,0)')
        second=escort_page.evaluate('__MBS_TEST__.getSnapshot()')
        assert second['troops'] < troops and second['heroBlocks']==1, second
        # Capture the pre-impact fixture baseline inside the same JS turn:
        # background requestAnimationFrame may already hit the hazard before
        # a second Playwright evaluate() reads the snapshot.
        before=escort_page.evaluate('__testSetupHazardWithEscort__()')
        assert before==25, before
        escort_page.evaluate('__testStep__(.1)')
        hazard=escort_page.evaluate('__MBS_TEST__.getSnapshot()')
        assert hazard['troops'] < before and hazard['heroGuard'] and hazard['heroBlocks']==0, hazard
        escort_page.evaluate('__testSetupBossWithEscort__()')
        before=escort_page.evaluate('__MBS_TEST__.getSnapshot().troops')
        escort_page.evaluate('__testStep__(.1,0)')
        boss=escort_page.evaluate('__MBS_TEST__.getSnapshot()')
        assert boss['troops']==before and boss['heroBlocks']==1 and not boss['heroGuard'], boss
        escort_page.evaluate('__testStart__(2)')
        assert not escort_page.evaluate('__MBS_TEST__.getSnapshot().heroGuard'), 'retry must reset shield'
        escort_page.close()
        print('OK hero rescue, single sentry/boss interception and hazard vulnerability at', width)

    # Simulate the production edge JSON endpoint on the exact host. These are
    # browser-isolation tests, NOT proof of a live ShadowOps ID deployment.
    from json import dumps
    protected='https://bridgesquad.shadowops.dpdns.org'
    subject_a='123e4567-e89b-42d3-a456-426614174000'
    subject_b='123e4567-e89b-42d3-a456-426614174001'
    from time import time
    current={'sub':subject_a,'active':True,'token_status':200,'token_subject':None,
             'exchanges':0,'checks':0}
    profile=browser.new_page()
    profile.route(protected+'/', lambda route: route.fulfill(status=200,body=HTML,content_type='text/html'))
    def identity_route(route):
        is_exchange=route.request.method=='POST'
        if not current['active']:
            route.fulfill(status=401,body='{"error":"authentication_required"}',content_type='application/json')
        elif is_exchange:
            body=route.request.post_data_json
            assert body=={'token':'synthetic-ephemeral-test-token'}
            assert route.request.headers.get('origin')==protected
            current['exchanges']+=1
            sub=current['token_subject'] or current['sub']
            route.fulfill(status=200,body=dumps({'identity':'bridgesquad','subject':sub,
                 'expires_at':int(time())+118}),content_type='application/json')
        else:
            current['checks']+=1
            route.fulfill(status=200,body=dumps({'identity':'bridgesquad',
                 'subject':current['sub'],'expires_at':int(time())+70}),
                 content_type='application/json')
    profile.route(protected+'/api/bridgesquad/session', identity_route)
    cors={'Access-Control-Allow-Origin':protected,'Access-Control-Allow-Credentials':'true',
          'Access-Control-Allow-Headers':'Content-Type','Access-Control-Allow-Methods':'POST, OPTIONS'}
    def token_route(route):
        if route.request.method=='OPTIONS':
            route.fulfill(status=204,headers=cors)
        elif current['token_status']!=200:
            route.fulfill(status=current['token_status'],headers=cors,
                          body='{"error":"authentication_required"}',content_type='application/json')
        else:
            route.fulfill(status=200,headers=cors,
                          body='{"token":"synthetic-ephemeral-test-token"}',content_type='application/json')
    profile.route('https://id.shadowops.dpdns.org/api/identity/token',token_route)
    profile.goto(protected+'/')
    profile.wait_for_function("window.__MBS_TEST__ && __MBS_TEST__.getState()==='menu'")
    # Production-only navigation enters IdP's explicit logout confirmation.
    # Local development never displays the production sign-out link.
    signout_url='https://id.shadowops.dpdns.org/logout?app=bridgesquad'
    assert page.locator('a[href="'+signout_url+'"]').count()==0
    signout_link='a[href="'+signout_url+'"]'
    assert profile.locator(signout_link).count()==1, 'signed-in menu needs a logout/account-switch link'
    profile.locator('[data-action="play"]').click()
    profile.keyboard.press('p')
    assert profile.evaluate('__MBS_TEST__.getState()')=='paused'
    assert profile.locator(signout_link).count()==1, 'pause must provide logout without losing the menu'
    profile.locator('[data-action="menu"]').click()
    profile.route(signout_url, lambda route: route.fulfill(status=200,
        body='<html><title>Simulated Identity signout confirmation</title></html>',
        content_type='text/html'))
    profile.locator(signout_link).click()
    assert profile.url==signout_url, 'logout must navigate to exact production IdP'
    profile.go_back()
    profile.wait_for_function("window.__MBS_TEST__ && __MBS_TEST__.getState()==='menu'")
    profile.evaluate("(s) => localStorage.setItem('shadowops.mbs.progress.v1:'+s,JSON.stringify({unlocked:9,stars:[3],wins:8}))",subject_a)
    profile.reload()
    profile.wait_for_function("window.__MBS_TEST__ && __MBS_TEST__.getProgress().unlocked===9")
    current['sub']=subject_b
    profile.reload()
    profile.wait_for_function("window.__MBS_TEST__ && __MBS_TEST__.getState()==='menu'")
    assert profile.evaluate('__MBS_TEST__.getProgress().unlocked') == 1, 'another account must not inherit progress'
    current['sub']=subject_a
    profile.reload()
    profile.wait_for_function("window.__MBS_TEST__ && __MBS_TEST__.getProgress().unlocked===9")
    # A short-lived edge cookie must renew seamlessly without navigating or
    # restarting the active level. IdP returns a transient bearer token; only
    # the new HttpOnly Worker cookie persists (the browser script never saves JWTs).
    profile.locator('[data-action="play"]').click()
    assert profile.evaluate('__MBS_TEST__.getState()')=='playing'
    old_exp=profile.evaluate('__MBS_TEST__.getIdentity().expiresAt')
    profile.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    profile.wait_for_function("(previous) => __MBS_TEST__.getIdentity().expiresAt > previous",arg=old_exp)
    assert profile.evaluate('__MBS_TEST__.getState()')=='playing'
    assert current['exchanges']>=1
    assert profile.evaluate("Object.keys(localStorage).filter(k=>k.includes('token')||k.includes('jwt'))")==[]
    print('OK production session renews from ShadowOps ID without losing the active level')

    # A signed-in IdP switching subjects during renewal must NOT migrate,
    # overwrite or reuse the previous account's campaign.
    current['token_subject']=subject_b
    profile.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    profile.wait_for_function("__MBS_TEST__.getState()==='auth-blocked'")
    assert not profile.evaluate('__MBS_TEST__.getIdentity().verified')
    assert profile.evaluate("(sub) => JSON.parse(localStorage.getItem('shadowops.mbs.progress.v1:'+sub)).unlocked",subject_a)==9
    print('OK changed account during renewal locks old campaign without save crossover')

    # An explicitly revoked IdP session must lock the currently open game,
    # not just protect the next HTML navigation.
    current['token_subject']=None
    current['sub']=subject_a
    profile.reload()
    profile.wait_for_function("__MBS_TEST__.getState()==='menu'")
    current['token_status']=401
    profile.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    profile.wait_for_function("__MBS_TEST__.getState()==='auth-blocked'")
    current['token_status']=200

    current['active']=False
    profile.reload()
    profile.wait_for_function("window.__MBS_TEST__ && __MBS_TEST__.getState()==='auth-blocked'")
    print('OK production bootstrap, renewal, account isolation and revoked-session lock')
    profile.close()

    # Staging host is pinned to id-staging only; never the production issuer.
    staging='https://staging.bridgesquad.shadowops.dpdns.org'
    stage_issuer='https://id-staging.shadowops.dpdns.org'
    seen=[]
    stage=browser.new_page()
    stage.route(staging+'/', lambda route: route.fulfill(status=200,body=HTML,content_type='text/html'))
    def stage_session(route):
        if route.request.method=='POST':
            assert route.request.headers.get('origin')==staging
            route.fulfill(status=200,body=dumps({'identity':'bridgesquad','subject':subject_a,
                 'expires_at':int(time())+118}),content_type='application/json')
        else:
            route.fulfill(status=200,body=dumps({'identity':'bridgesquad','subject':subject_a,
                 'expires_at':int(time())+70}),content_type='application/json')
    stage.route(staging+'/api/bridgesquad/session', stage_session)
    stage_cors=dict(cors,**{'Access-Control-Allow-Origin':staging})
    def stage_token(route):
        seen.append(route.request.url)
        route.fulfill(status=204 if route.request.method=='OPTIONS' else 200,headers=stage_cors,
                      body='' if route.request.method=='OPTIONS' else '{"token":"synthetic-ephemeral-test-token"}',
                      content_type='application/json')
    stage.route(stage_issuer+'/api/identity/token', stage_token)
    def forbidden(route):
        seen.append('FORBIDDEN '+route.request.url)
        route.abort()
    stage.route('https://id.shadowops.dpdns.org/**', forbidden)
    stage.goto(staging+'/')
    stage.wait_for_function("window.__MBS_TEST__ && __MBS_TEST__.getState()==='menu'")
    assert stage.locator('a[href="'+stage_issuer+'/logout?app=bridgesquad"]').count()==1, 'staging logout must use id-staging'
    assert stage.locator('a[href="'+signout_url+'"]').count()==0, 'staging must never link production logout'
    stage.evaluate("(s) => localStorage.setItem('shadowops.mbs.progress.v1:'+s,JSON.stringify({unlocked:7,stars:[2],wins:3}))",subject_a)
    stage.reload()
    stage.wait_for_function("window.__MBS_TEST__ && __MBS_TEST__.getProgress().unlocked===7")
    assert not any(u.startswith('FORBIDDEN') for u in seen), seen
    print('OK staging host pinned to id-staging: account save, logout link, no production issuer calls')
    stage.close()
    browser.close()
