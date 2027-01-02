// 부품 겹침(관통) 검사 — 실제 부품 3D 모델로 검사한다 (조립 데이터 상자 검사보다 정확).
// 사용법: node tools/check-overlap.mjs <로봇> [--sweep] [--tol 0.3]
//   준비: three가 필요하다. 저장소 밖 폴더에 `npm i three@0.186.1` 하고 THREE_DIR=<그 폴더>/node_modules/three 로 알려 주거나,
//         저장소 루트에서 `npm i --no-save three@0.186.1` (node_modules는 .gitignore에 있음).
//   Playwright(chromium)로 부품 모델을 실제로 만들어, 메시마다 방향 상자(OBB)를 잡고 다른 부품의 메시와 겹치는지 본다.
//   볼트 · 너트 · 캡너트는 구멍을 지나가므로 빼고, 서포트 수나사처럼 구멍을 지나는 가는 메시(지름 ≤ 3.4 mm)도 뺀다.
//   로봇 조립 데이터의 TRACK.allowedPairs(축 ↔ 허브처럼 끼워지는 짝)는 겹쳐도 된다.
//   둥근 메시(원판 · 원통)는 24각기둥, 나머지는 방향 상자로 근사하므로 0.5 mm 이하는 맞닿음으로 본다 (--tol로 바꿈).
//   --sweep: 움직이는 부품을 동작 범위 전체로 돌려 가며 다시 검사 (규칙 10.7, 2단계와 3단계 모두)
//   --no-allow: allowedPairs를 쓰지 않고 검사. 남은 곳이 모두 정말 끼워지는 짝인지 눈으로 본다 (규칙 12.3)
//   --bolts: 볼트 · 너트 · 후크 · 서포트가 다른 묶음의 부품과 닿는지 검사 (--sweep과 함께, 규칙 12.2)
//   --joints: 관절마다 꿰인 부품, 움직일 때 관절에서 벗어나는 짝(OFF), 모터 · 서보 축 방향을 적는다 (규칙 12.1)
import http from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { resolve, dirname, extname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { PAIRS } from './lib/pairs.mjs';
import { PROBE } from './lib/joints.mjs';

const { chromium } = createRequire(import.meta.url)('playwright');

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const robot = args.find((a) => !a.startsWith('--')) || 'battlebot';
const sweep = args.includes('--sweep');
const bolts = args.includes('--bolts'), joints = args.includes('--joints'), noAllow = args.includes('--no-allow');
const tol = args.includes('--tol') ? Number(args[args.indexOf('--tol') + 1]) : 0.5;

const ROBOTS = {
  'pinwheel-garden': {
    mod: '/src/pinwheel-garden/assemble.js', data: '/src/pinwheel-garden/assembly.js', fn: 'buildPinwheelGarden',
    // 움직임: 꽃 셋을 저마다 다른 빠르기로 한 바퀴 넘게 (가운데 7.5° 간격, 왼쪽은 반대로 2배, 오른쪽은 3배)
    poses: 'const P=[]; for(let a=0; a<360; a+=7.5) P.push({label:`꽃 ${a}°`, set:()=>e.setFlowers(a, -2*a, 3*a)}); return P;',
  },
  battlebot: {
    mod: '/src/battlebot/assemble.js', data: '/src/battlebot/assembly.js', fn: 'buildBattlebot',
    // 움직임: 웨지 0°~최대, 스피너 0°~360°
    poses: 'const P=[]; const M=D.TRACK.wedgeMaxDeg; for(let w=0;w<=M;w+=2) for(let s=0;s<360;s+=30) P.push({label:`웨지 ${w}° · 스피너 ${s}°`, set:()=>{e.setWedge(w); e.spinner.rotation.y=s*Math.PI/180;}}); return P;',
  },
  hammer: {
    mod: '/src/hammer/assemble.js', data: '/src/hammer/assembly.js', fn: 'buildHammer',
    // 움직임: 망치 끝 멈춤(stopDeg) ~ 젖히기(backDeg), 1° 간격
    poses: 'const P=[]; const T=D.TRACK; for(let d=T.stopDeg; d<=T.backDeg; d+=1) P.push({label:`망치 ${d}°`, set:()=>e.setHammer(d)}); return P;',
  },
  elephant: {
    mod: '/src/elephant/assemble.js', data: '/src/elephant/assembly.js', fn: 'buildElephant',
    // 움직임: 코 전 범위(2° 간격) × 귀 양 끝, 귀 전 범위(3° 간격) × 코 아래 · 가운데 · 위, 실험 모드 코 전 범위(2° 간격) × 귀 최대
    poses: 'const P=[]; const C={minDeg:-70, maxDeg:0, expMinDeg:-60, ...D.TRACK.trunk}, E={minDeg:-15, maxDeg:45, ...D.TRACK.ear}; const add=(t,a,x)=>P.push({label:`${x?"실험 모드 · ":""}코 ${t}° · 귀 ${a}°`, set:()=>{e.setExperiment(x); e.setTrunk(t); e.setEars(a);}}); for(let t=C.minDeg; t<=C.maxDeg; t+=2) for(const a of [E.minDeg,E.maxDeg]) add(t,a,false); for(let a=E.minDeg; a<=E.maxDeg; a+=3) for(const t of [C.minDeg,(C.minDeg+C.maxDeg)/2,C.maxDeg]) add(t,a,false); for(let t=C.expMinDeg; t<=C.maxDeg; t+=2) add(t,E.maxDeg,true); return P;',
  },
  turtle: {
    mod: '/src/turtle/assemble.js', data: '/src/turtle/assembly.js', fn: 'buildTurtle',
    // 움직임: 크랭크 한 바퀴(5° 간격, 고개 0° · 박자 180°), 박자 90° · 0°(15° 간격), 고개 전 범위(5° 간격 + 끝) × 크랭크 0 · 90 · 180 · 270°
    poses: 'const P=[]; const H={restDeg:0, minDeg:-5, maxDeg:20, ...D.TRACK.head}; const add=(d,w,h)=>P.push({label:`박자 ${d}° · 크랭크 ${w}° · 고개 ${h}°`, set:()=>{e.setPhase(d); e.setWalk(w); e.setHead(h);}}); for(let w=0; w<360; w+=5) add(180,w,H.restDeg); for(const d of [90,0]) for(let w=0; w<360; w+=15) add(d,w,H.restDeg); const hs=[]; for(let h=H.minDeg; h<H.maxDeg; h+=5) hs.push(h); hs.push(H.maxDeg); for(const h of hs) for(const w of [0,90,180,270]) add(180,w,h); return P;',
  },
  crocodile: {
    mod: '/src/crocodile/assemble.js', data: '/src/crocodile/assembly.js', fn: 'buildCrocodile',
    // 움직임: 턱 0 ~ 40°(2° 간격, 꼬리 0° · 혀 쉼), 꼬리 −20 ~ 20°(2° 간격, 턱 0°), 혀 눌림 0 ~ 1(5단계) × 턱 0 · 40°, 턱 · 꼬리 · 혀 끝끼리
    poses: 'const P=[]; const J={minDeg:0, maxDeg:40, ...D.TRACK.jaw}, T={minDeg:-20, maxDeg:20, ...D.TRACK.tail}; const add=(j,t,g)=>P.push({label:`턱 ${j}° · 꼬리 ${t}° · 혀 눌림 ${g}`, set:()=>{e.setJaw(j); e.setTail(t); e.setTongue(g);}}); for(let j=J.minDeg; j<=J.maxDeg; j+=2) add(j,0,0); for(let t=T.minDeg; t<=T.maxDeg; t+=2) add(0,t,0); for(let k=0; k<=5; k++) for(const j of [J.minDeg,J.maxDeg]) add(j,0,k/5); for(const j of [J.minDeg,J.maxDeg]) for(const t of [T.minDeg,T.maxDeg]) for(const g of [0,1]) add(j,t,g); return P;',
  },
  penguin: {
    mod: '/src/penguin/assemble.js', data: '/src/penguin/assembly.js', fn: 'buildPenguin',
    // 움직임: 날개 서보 전 범위 (2° 간격)
    poses: 'const P=[]; const W=D.TRACK.wing; for(let a=W.minDeg; a<=W.maxDeg; a+=2) P.push({label:`날개 서보 ${a}°`, set:()=>e.setWings(a)}); P.push({label:`날개 서보 ${W.maxDeg}°`, set:()=>e.setWings(W.maxDeg)}); return P;',
  },
  windmill: {
    mod: '/src/windmill/assemble.js', data: '/src/windmill/assembly.js', fn: 'buildWindmill',
    // 움직임: 날개 한 바퀴 (5° 간격)
    poses: 'const P=[]; for(let a=0; a<360; a+=5) P.push({label:`날개 ${a}°`, set:()=>e.setRotor(a)}); return P;',
  },
  helicopter: {
    mod: '/src/helicopter/assemble.js', data: '/src/helicopter/assembly.js', fn: 'buildHelicopter',
    // 움직임: 윗날개 한 바퀴 (5° 간격), 바퀴는 둥근 부품이라 그대로
    poses: 'const P=[]; for(let a=0; a<360; a+=5) P.push({label:`날개 ${a}°`, set:()=>e.setRotor(a)}); return P;',
  },
  puppy: {
    mod: '/src/puppy/assemble.js', data: '/src/puppy/assembly.js', fn: 'buildPuppy',
    // 움직임: 꼬리 −35 ~ 35° (5° 간격)
    poses: 'const P=[]; for(let a=D.TRACK.tail.minDeg; a<=D.TRACK.tail.maxDeg; a+=5) P.push({label:`꼬리 ${a}°`, set:()=>e.setTail(a)}); return P;',
  },
  ladybug: {
    mod: '/src/ladybug/assemble.js', data: '/src/ladybug/assembly.js', fn: 'buildLadybug',
    // 움직임: 등딱지 서보 0 ~ 30° (2.5° 간격)
    poses: 'const P=[]; for(let a=D.TRACK.shell.minDeg; a<=D.TRACK.shell.maxDeg; a+=2.5) P.push({label:`등딱지 서보 ${a}°`, set:()=>e.setShell(a)}); return P;',
  },
  orca: {
    mod: '/src/orca/assemble.js', data: '/src/orca/assembly.js', fn: 'buildOrca',
    // 움직임: 꼬리 서보 −20 ~ 25° (2.5° 간격)
    poses: 'const P=[]; for(let a=D.TRACK.tail.minDeg; a<=D.TRACK.tail.maxDeg; a+=2.5) P.push({label:`꼬리 서보 ${a}°`, set:()=>e.setTail(a)}); return P;',
  },
  butterfly: {
    mod: '/src/butterfly/assemble.js', data: '/src/butterfly/assembly.js', fn: 'buildButterfly',
    // 움직임: 날개 서보 0 ~ 28°, 실험 모드(오른쪽 막대 소7 78mm) 0 ~ 12° (2° 간격)
    poses: 'const P=[]; const W=D.TRACK.wing; for(const x of [false,true]) for(let a=W.minDeg; a<=(x?W.expMaxDeg:W.maxDeg); a+=2) P.push({label:`${x?"실험 모드 · ":""}날개 서보 ${a}°`, set:()=>{e.setExperiment(x); e.setWings(a);}}); return P;',
  },
  'treasure-chest': {
    mod: '/src/treasure-chest/assemble.js', data: '/src/treasure-chest/assembly.js', fn: 'buildTreasureChest',
    // 움직임: 뚜껑 서보 0 ~ 40° (2.5° 간격), 실험 모드(왼쪽 경첩 뗌)도 같은 범위
    poses: 'const P=[]; for(const x of [false,true]) for(let a=D.TRACK.chest.minDeg; a<=D.TRACK.chest.maxDeg; a+=2.5) P.push({label:`${x?"실험 모드 · ":""}뚜껑 서보 ${a}°`, set:()=>{e.setExperiment(x); e.setLid(a);}}); return P;',
  },
  forklift: {
    mod: '/src/forklift/assemble.js', data: '/src/forklift/assembly.js', fn: 'buildForklift',
    // 움직임: 포크 서보 −42 ~ +40° (2.5° 간격). 바퀴는 팔과 함께 돌림
    poses: 'const P=[], f=D.TRACK.fork; for(let a=f.minDeg; a<=f.maxDeg; a+=2.5) P.push({label:`포크 서보 ${a}°`, set:()=>{ e.setFork(a); e.setWheels(a, -a); }}); return P;',
  },
  'long-neck-dino': {
    mod: '/src/long-neck-dino/assemble.js', data: '/src/long-neck-dino/assembly.js', fn: 'buildLongNeckDino',
    // 움직임: 목 −5 ~ +70° (5° 간격, 바퀴도 함께 돌림) + 꼬리 ±25° (5° 간격). 목과 꼬리는 서로 닿지 않는 자리라 따로 돌림
    poses: 'const P=[], T=D.TRACK, z=()=>{ e.setNeck(0); e.setTail(0); }; for(let a=T.neck.minDeg; a<=T.neck.maxDeg; a+=5) P.push({label:`목 ${a}°`, set:()=>{ z(); e.setNeck(a); e.setWheels(a, -a); }}); for(let a=T.tail.minDeg; a<=T.tail.maxDeg; a+=5) P.push({label:`꼬리 ${a}°`, set:()=>{ z(); e.setTail(a); }}); return P;',
  },
  'fishing-bear': {
    mod: '/src/fishing-bear/assemble.js', data: '/src/fishing-bear/assembly.js', fn: 'buildFishingBear',
    // 움직임: 서보 0 ~ 50° (2.5° 간격). 고개와 물고기가 함께 움직인다. 실험 = 물고기를 낚싯대 안쪽 구멍에 단 모습
    poses: 'const P=[], A=D.TRACK.arm; for(const x of [false, true]) for(let a=A.minDeg; a<=A.maxDeg; a+=2.5) P.push({label:`${x?"안쪽 구멍 · ":""}팔 ${a}°`, set:()=>{ e.setExperiment(x); e.setArm(a); }}); return P;',
  },
  'fire-truck': {
    mod: '/src/fire-truck/assemble.js', data: '/src/fire-truck/assembly.js', fn: 'buildFireTruck',
    // 움직임: 세우기 0 ~ 70° × 돌리기 ±50° (10° 간격, 바퀴도 함께 돌림)
    poses: 'const P=[], T=D.TRACK; for(let u=T.ladder.minDeg; u<=T.ladder.maxDeg; u+=10) for(let a=T.turn.minDeg; a<=T.turn.maxDeg; a+=10) P.push({label:`세우기 ${u}° 돌리기 ${a}°`, set:()=>{ e.setLadder(u); e.setTurn(a); e.setWheels(a, -a); }}); return P;',
  },
  'scissor-lift': {
    mod: '/src/scissor-lift/assemble.js', data: '/src/scissor-lift/assembly.js', fn: 'buildScissorLift',
    // 움직임: 올리기 서보 12 ~ 52° (약 4° 간격, 바퀴도 함께 돌림)
    poses: 'const P=[], T=D.TRACK.lift, n=9; for(let i=0; i<=n; i++){ const a=T.minDeg+(T.maxDeg-T.minDeg)*i/n; P.push({label:`서보 ${Math.round(a)}°`, set:()=>{ e.setLift(a); e.setWheels(i*9, -i*9); }}); } return P;',
  },
  'mantis': {
    mod: '/src/mantis/assemble.js', data: '/src/mantis/assembly.js', fn: 'buildMantis',
    // 움직임: 앞다리 서보 10 ~ 70° (5° 간격, 바퀴도 함께 돌림) + 짧은 막대 35 ~ 70°
    poses: 'const P=[], A=D.TRACK.arm; for(let a=A.minDeg; a<=A.maxDeg; a+=5) P.push({label:`앞다리 ${a}°`, set:()=>{ e.setShortRod(false); e.setArm(a); e.setWheels(a, -a); }}); for(let a=A.shortMin; a<=A.maxDeg; a+=5) P.push({label:`짧은 막대 ${a}°`, set:()=>{ e.setShortRod(true); e.setArm(a); }}); return P;',
  },
  'caterpillar': {
    mod: '/src/caterpillar/assemble.js', data: '/src/caterpillar/assembly.js', fn: 'buildCaterpillar',
    // 움직임: 캠축 한 바퀴 (15° 간격, 바퀴도 함께 돌림) × 물결 · 실험(원판을 모두 같은 각도로)
    poses: 'const P=[]; for(const x of [false,true]) for(let a=0; a<360; a+=15) P.push({label:`${x?"실험 · ":""}캠 ${a}°`, set:()=>{ e.setExperiment(x); e.setCam(a); e.setWheels(a, a); }}); return P;',
  },
  'drum-panda': {
    mod: '/src/drum-panda/assemble.js', data: '/src/drum-panda/assembly.js', fn: 'buildDrumPanda',
    // 움직임: 크랭크 한 바퀴 (15° 간격) × 번갈아 치기 · 실험(함께 치기). 발바닥은 쉴 때와 눌렀을 때
    poses: 'const P=[]; for(const x of [false,true]) for(let a=0; a<360; a+=15) P.push({label:`${x?"실험 · ":""}크랭크 ${a}°`, set:()=>{ e.setExperiment(x); e.setCrank(a); e.setFoot((a/15)%2); }}); return P;',
  },
  'crab': {
    mod: '/src/crab/assemble.js', data: '/src/crab/assembly.js', fn: 'buildCrab',
    // 움직임: 집게 서보 −25 ~ 20° (5° 간격, 바퀴도 함께 돌림) + 실험(오른쪽 막대 60) −20 ~ 20°
    poses: 'const P=[], C=D.TRACK.claw; for(const x of [false,true]) for(let a=x?C.exMin:C.minDeg; a<=C.maxDeg; a+=5) P.push({label:`${x?"실험 · ":""}집게 서보 ${a}°`, set:()=>{ e.setExperiment(x); e.setClaw(a); e.setWheels(a*3, -a*3); }}); return P;',
  },
  spider: {
    mod: '/src/spider/assemble.js', data: '/src/spider/assembly.js', fn: 'buildSpider',
    // 움직임: 좌우 크랭크 한 바퀴 (10° 간격). 좌우 다리는 서로 멀어 박자와 상관없다
    poses: 'const P=[]; for(let w=0; w<360; w+=10) P.push({label:`크랭크 ${w}°`, set:()=>e.setCranks(w, w)}); return P;',
  },
  drawbridge: {
    mod: '/src/drawbridge/assemble.js', data: '/src/drawbridge/assembly.js', fn: 'buildDrawbridge',
    // 움직임: 다리 서보 −60 ~ 30° (5° 간격, 센서 세 자리를 번갈아), 다리를 다 올리고 배가 지나감 (10 mm 간격, 센서 세 자리)
    poses: 'const P=[], B=D.TRACK.bridge, T=D.TRACK.boat; let n=0; for(let a=B.minDeg; a<=B.maxDeg; a+=5){ const i=n++%3; P.push({label:`서보 ${a}°`, set:()=>{ e.setBoat(T.z); e.setSensor(i); e.setBridge(a); }}); } for(let z=T.min; z<=T.max; z+=10){ const i=n++%3; P.push({label:`배 z ${z}`, set:()=>{ e.setBridge(B.maxDeg); e.setSensor(i); e.setBoat(z); }}); } return P;',
  },
  wiper: {
    mod: '/src/wiper/assemble.js', data: '/src/wiper/assembly.js', fn: 'buildWiper',
    // 움직임: 크랭크 한 바퀴 (15° 간격) × 크랭크 길이 20 · 실험 10
    poses: 'const P=[]; for(const x of [false,true]) for(let a=0; a<360; a+=15) P.push({label:`${x?"실험 · ":""}크랭크 ${a}°`, set:()=>{ e.setExperiment(x); e.setCrank(a); }}); return P;',
  },
  peacock: {
    mod: '/src/peacock/assemble.js', data: '/src/peacock/assembly.js', fn: 'buildPeacock',
    // 움직임: 꼬리 서보 0 ~ 49° (3.5° 간격, 바퀴도 함께 돌림) × 기본 · 실험(안쪽 막대를 뒤로 옮겨 한 칸 위에)
    poses: 'const P=[]; for(const x of [false,true]) for(let a=0; a<=D.TRACK.tail.sweep; a+=3.5) P.push({label:`${x?"실험 · ":""}꼬리 ${a}°`, set:()=>{ e.setExperiment(x); e.setTail(a); e.setWheels(a*3, -a*3); }}); return P;',
  },
  'gripper-carrier': {
    mod: '/src/gripper-carrier/assemble.js', data: '/src/gripper-carrier/assembly.js', fn: 'buildGripperCarrier',
    // 움직임: 집게 서보 79 ~ 29° (2.5° 간격, 바퀴도 함께 돌림) × 기본 · 실험(안쪽 다리를 떼고 집게 바를 바깥 다리에 고정)
    poses: 'const P=[]; for(const x of [false,true]) for(let a=79; a>=29; a-=2.5) P.push({label:`${x?"실험 · ":""}집게 ${a}°`, set:()=>{ e.setExperiment(x); e.setGrip(a); e.setWheels(a*3, -a*3); }}); return P;',
  },
  'clay-press': {
    mod: '/src/clay-press/assemble.js', data: '/src/clay-press/assembly.js', fn: 'buildClayPress',
    // 움직임: 누름 서보 63 ~ 107° (2° 간격) × 기본 · 실험(받침을 10 올림, 판이 닿기 전까지)
    poses: 'const P=[], T=D.TRACK.press; for(const x of [false,true]) for(let a=T.upDeg; a<=(x?T.expDownDeg:T.downDeg); a+=2) P.push({label:`${x?"실험 · ":""}누름 ${a}°`, set:()=>{ e.setExperiment(x); e.setPress(a); }}); return P;',
  },
  'steering-car': {
    mod: '/src/steering-car/assemble.js', data: '/src/steering-car/assembly.js', fn: 'buildSteeringCar',
    // 움직임: 조향 서보 93 ~ 157° (4° 간격) × 기본 · 실험(두 바퀴를 똑같이 꺾기)
    poses: 'const P=[], T=D.TRACK.steer; for(const x of [false,true]) for(let a=T.left; a<=T.right; a+=4) P.push({label:`${x?"실험 · ":""}조향 ${a}°`, set:()=>{ e.setExperiment(x); e.setSteer(a); }}); return P;',
  },
  'wave-boat': {
    mod: '/src/wave-boat/assemble.js', data: '/src/wave-boat/assembly.js', fn: 'buildWaveBoat',
    // 움직임: 두 크랭크의 박자 차이 0 · 90 · 180 · 270° × 한 바퀴 (15° 간격)
    poses: 'const P=[]; for(const d of [0,90,180,270]) for(let a=0; a<360; a+=15) P.push({label:`크랭크 ${a}° · 박자 차이 ${d}°`, set:()=>e.setCranks(a, a+d)}); return P;',
  },
  'drawing-robot': {
    mod: '/src/drawing-robot/assemble.js', data: '/src/drawing-robot/assembly.js', fn: 'buildDrawingRobot',
    // 움직임: 그리는 네모 안 13 × 13자리 (5 mm 간격) + 꼭짓점만 이은 네모 (변마다 8자리)
    poses: 'const P=[], T=D.TRACK.draw, [x0,x1,d0,d1]=T.box; for(let x=x0; x<=x1; x+=5) for(let d=d0; d<=d1; d+=5) P.push({label:`펜 (${x}, ${d})`, set:()=>e.setPen(x,d)}); const c=[[x0,d0],[x1,d0],[x1,d1],[x0,d1],[x0,d0]].map((p)=>e.setPen(...p)); for(let i=0;i<4;i++) for(let k=1;k<8;k++) P.push({label:`꼭짓점만 ${i+1}변 ${k}/8`, set:()=>e.setArms(c[i].left+(c[i+1].left-c[i].left)*k/8, c[i].right+(c[i+1].right-c[i].right)*k/8)}); return P;',
  },
  chameleon: {
    mod: '/src/chameleon/assemble.js', data: '/src/chameleon/assembly.js', fn: 'buildChameleon',
    // 움직임: 두 혀 서보 16 ~ 44° (5° 간격, 차이 20° 안쪽) × X자 2칸 · 3칸(실험)
    poses: 'const P=[], T=D.TRACK.tongue; for(const x of [false,true]) for(let l=T.in; l<=T.out; l+=5) for(let r=T.in; r<=T.out; r+=5) if(Math.abs(l-r)<=T.aim) P.push({label:`${x?"실험 · ":""}혀 ${l}° ${r}°`, set:()=>{ e.setExperiment(x); e.setTongue(l,r); }}); return P;',
  },
  'sorting-conveyor': {
    mod: '/src/sorting-conveyor/assemble.js', data: '/src/sorting-conveyor/assembly.js', fn: 'buildSortingConveyor',
    // 움직임: 두 상자가 두 길을 끝까지 (10 mm 간격, 다른 상자는 제 통에) + 흰 상자를 멈춘 채 돌림판 ±26.6° (약 2.7° 간격)
    poses: 'const P=[], T=D.TRACK.sort; for(const [k,o,q] of [["B","W",-1],["W","B",1],["W","B",-1]]) for(let s=T.start; s<=(o==="B"&&q<0?T.sensor-T.box[0]/2:T.end); s+=10) P.push({label:`${k==="W"?"흰":"검은"} 상자 ${s}, 겨눔 ${q*26.6}°`, set:()=>{ e.setAim(q*T.aim); e.setBox(k,s,q*T.aim); e.setBox(o,T.end,o==="W"?T.aim:-T.aim,T.binDrop); }}); for(let i=-10;i<=10;i++) P.push({label:`돌림판 ${(i*T.aim/10).toFixed(1)}°`, set:()=>{ e.setAim(i*T.aim/10); e.setBox("W",T.sensor-T.box[0]/2,i*T.aim/10); e.setBox("B",T.end,-T.aim,T.binDrop); }}); return P;',
  },
  'palletizer-arm': {
    mod: '/src/palletizer-arm/assemble.js', data: '/src/palletizer-arm/assembly.js', fn: 'buildPalletizerArm',
    // 움직임: 상자 1 · 2 · 3을 차례로 1 · 2 · 3층에 쌓는 길 전체 (5 mm 간격) + 빈 포크로 네모 구역 전체 (10 mm 간격, 받침대 비움)
    poses: 'const P=[], T=D.TRACK.arm, B=D.TRACK.box, F=T.f, top=T.h[1], z=(f)=>T.axis[1]-f-B.ahead, far=(n)=>e.setBox(n,B.floor+400*n,z(F[1])); const line=(a,b)=>{ const k=Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])/5); return Array.from({length:k+1},(_,i)=>[a[0]+(b[0]-a[0])*i/k,a[1]+(b[1]-a[1])*i/k]); }; for(const n of [1,2,3]){ const c=T.carry[n-1], put=(m,s)=>{ for(const k of [1,2,3]) if(k!==n){ if(k<n) e.setBox(k,B.floor+(k-1)*B.layer,z(F[1])); else far(k); } if(s===0) e.setBox(n,B.floor,z(F[0])); if(s===1) e.carryBox(n); if(s===2) e.setBox(n,B.floor+(n-1)*B.layer,z(F[1])); }; for(const [s,a,b] of [[0,[T.h[0],F[0]],[T.carry[0],F[0]]],[1,[T.carry[0],F[0]],[top,F[0]]],[1,[top,F[0]],[top,F[1]]],[1,[top,F[1]],[c,F[1]]],[2,[c,F[1]],[c-T.drop,F[1]]],[2,[c-T.drop,F[1]],[c-T.drop,F[0]]]]) for(const [h,f] of line(a,b)) P.push({label:`${n}번 상자 단계 ${s}, 핀 (${h.toFixed(0)}, ${f.toFixed(0)})`, set:()=>{ e.setPin(h,f); put(n,s); }}); } for(let h=T.h[0];h<top+1;h+=10) for(let f=F[0];f<=F[1];f+=10) P.push({label:`빈 포크 (${h.toFixed(0)}, ${f})`, set:()=>{ e.setPin(Math.min(h,top),f); [1,2,3].forEach(far); }}); return P;',
  },
  'three-finger-gripper': {
    mod: '/src/three-finger-gripper/assemble.js', data: '/src/three-finger-gripper/assembly.js', fn: 'buildThreeFingerGripper',
    // 움직임: 물건을 잡는 길(엄지 → 옆 손가락, 2° 간격) + 물건 없이 엄지 0 ~ 50° × 옆 손가락 (엄지가 40°를 넘으면 벌린 채) + 고정 막대를 단 길
    poses: 'const P=[], G=D.TRACK.grip, H=D.TRACK.thumb, add=(o,x,t,g)=>P.push({label:`${x?"고정 · ":""}${o?"물건 · ":""}엄지 ${t}°, 옆 ${g}°`, set:()=>{ e.setExperiment(x); e.setObject(o); if(!o) e.pivots.obj.position.y=600; else e.pivots.obj.position.y=D.TRACK.object.at[1]; e.setThumb(t); e.setGrip(g); }}); for(const x of [false,true]){ for(let t=0;t<=H.hold;t+=4) add(true,x,t,G.open); for(let g=G.open;g<=44;g+=2) add(true,x,H.hold,g); for(let g=G.open;g<=(x?G.lockMax:G.max);g+=(x?2:3)) for(const t of (x?[0,30]:[0,10,20,30])) add(false,x,t,g); for(let t=40;t<=H.max;t+=5) add(false,x,t,G.open); } return P;',
  },
  'robot-hand': {
    mod: '/src/robot-hand/assemble.js', data: '/src/robot-hand/assembly.js', fn: 'buildRobotHand',
    // 움직임: 두 서보의 모든 짝 (약 6° 간격)
    poses: 'const P=[], n=10, {open:a, close:b}=D.TRACK.hand; for(let i=0;i<=n;i++) for(let j=0;j<=n;j++){ const x=a+(b-a)*i/n, y=a+(b-a)*j/n; P.push({label:`검지 ${x.toFixed(0)}°, 약지 ${y.toFixed(0)}°`, set:()=>e.setServos(x,y)}); } return P;',
  },
  'playing-cat': {
    mod: '/src/playing-cat/assemble.js', data: '/src/playing-cat/assembly.js', fn: 'buildPlayingCat',
    // 움직임: 캠축 한 바퀴 (5° 간격, 꼬리 · 뒷발은 같은 각), 꼬리 · 뒷발을 90 · 180 · 270° 어긋나게 (15° 간격), 귀 끝 · 끝 × 고개, 센서 실험 2가지와 같은 각도 실험 (15° 간격)
    poses: 'const P=[]; const add=(c,t,f,r=0,s=0,m=false)=>P.push({label:`캠 ${c}° · 꼬리 ${t}° · 뒷발 ${f}° · 귀 ${r}°${s?` · 센서 +${s}`:""}${m?" · 같은 각도":""}`, set:()=>{e.setSame(m);e.setSensor(s);e.setCam(c);e.setTail(t);e.setFoot(f);e.setEars(r);}}); for(let a=0;a<360;a+=5) add(a,a,a); for(const o of [90,180,270]) for(let a=0;a<360;a+=15) add(a,a+o,a-o); for(const r of [-20,-10,10,20]) for(let a=0;a<360;a+=30) add(a,0,0,r); for(let a=0;a<360;a+=15){ add(a,0,0,0,10); add(a,0,0,0,20); add(a,0,0,0,0,true); } return P;',
  },
  'walking-horse': {
    mod: '/src/walking-horse/assemble.js', data: '/src/walking-horse/assembly.js', fn: 'buildWalkingHorse',
    // 움직임: 걸음 3가지 × 한 바퀴 (5° 간격, 꼬리는 같은 각 · 고개는 양 끝을 번갈아), 잇는 막대를 뺐을 때 앞뒤 축의 어긋난 각 45° × 한 바퀴 (15° 간격)
    poses: 'const P=[]; const add=(g,c,t,r=0,d=null)=>P.push({label:`${g} ${c}° · 꼬리 ${t}° · 고개 ${r}°${d===null?"":` · 막대 없이 뒤 축 +${d}`}`, set:()=>{e.setGait(g);e.setTie(d===null);e.setDrift(d||0);e.setCam(c);e.setTail(t);e.setTurn(r);}}); let n=0; for(const g of ["walk","trot","pace"]) for(let a=0;a<360;a+=5) add(g,a,a,[-30,0,30][n++%3]); for(let d=45;d<360;d+=45) for(let a=0;a<360;a+=15) add("walk",a,0,0,d); return P;',
  },
  'vending-machine': {
    mod: '/src/vending-machine/assemble.js', data: '/src/vending-machine/assembly.js', fn: 'buildVendingMachine',
    // 움직임: 크랭크축 한 바퀴 (3° 간격), 상자가 온 뒤 승강대 (3° 간격), 문 (3° 간격, 승강대 아래 · 위), 상자가 나가는 길 (20단계), 두 번째 · 세 번째 상자 (10° 간격), 같은 각도 실험 (10° 간격, 상자가 걸리는 구간이라 상자는 뺌)
    poses: 'const P=[]; const T=D.TRACK; const add=(l,o={})=>P.push({label:l, set:()=>{const v={cam:0,sold:0,up:T.lift[0],roll:0,go:0,door:T.door[0],same:false,...o}; e.setSame(v.same); e.setSold(v.sold); e.setCam(v.cam); e.setLift(v.up); e.setRoll(v.roll); e.setDoor(v.door); e.setGo(v.go);}}); for(let c=0;c<360;c+=3) add(`크랭크축 ${c}°`,{cam:c}); for(let u=T.lift[0];u<=T.lift[1];u+=3) add(`승강대 ${u}°`,{cam:200,up:u}); add("승강대 위",{cam:200,up:T.lift[1]}); for(let d=T.door[0];d<=T.door[1];d+=3) for(const u of T.lift) add(`문 ${d}° · 승강대 ${u}°`,{cam:200,up:u,door:d}); for(let k=0;k<=20;k++) add(`나가기 ${k}/20`,{cam:200,up:T.lift[1],door:T.door[1],go:k/20,roll:k*18}); for(const s of [1,2]) for(let c=0;c<360;c+=10) add(`상자 ${s+1} · 크랭크축 ${c}°`,{cam:c,sold:s}); return P;',
  },
  'bottle-opener': {
    mod: '/src/bottle-opener/assemble.js', data: '/src/bottle-opener/assembly.js', fn: 'buildBottleOpener',
    // 움직임: 병 손 (25단계, 뚜껑 손은 벌림), 뚜껑 손 (25단계, 병 손은 잡음. 오므린 바퀴 모터 1이 벌린 턱의 자리를 쓰므로 병 손이 먼저 잡음), 바퀴와 뚜껑 (두 손으로 잡고 10단계), 올리고 미는 축 한 바퀴 (두 손을 벌리고 3° 간격), 캠을 90° 뒤로 단 실험 (반 바퀴)
    poses: 'const P=[]; const T=D.TRACK; const at=(r,k)=>r[0]+(r[1]-r[0])*k/24; const add=(l,o={})=>P.push({label:l, set:()=>{const v={hand:T.hand[0],jaw:T.jaw[0],spin:0,cam:0,same:false,...o}; e.setSame(v.same); e.setHand(v.hand); e.setJaw(v.jaw); e.setSpin(v.spin); e.setCam(v.cam);}}); for(let b=0;b<25;b++) add(`병 손 ${b}/24`,{jaw:at(T.jaw,b)}); for(let a=0;a<25;a++) add(`뚜껑 손 ${a}/24`,{hand:at(T.hand,a),jaw:T.jaw[1]}); for(let k=0;k<=10;k++) add(`돌리기 ${k}/10`,{hand:T.hand[1],jaw:T.jaw[1],spin:e.off*k/10}); for(let c=0;c<=360;c+=3) add(`올리고 밀기 ${c}°`,{cam:c,spin:e.off}); for(let c=0;c<=180;c+=6) add(`실험 ${c}°`,{cam:c,spin:e.off,same:true}); return P;',
  },
  'transformer-robot': {
    mod: '/src/transformer-robot/assemble.js', data: '/src/transformer-robot/assembly.js', fn: 'buildTransformerRobot',
    // 움직임: 몸 세우기 3° 간격 (팔 내림), 팔 들기 5° 간격 (다 일어선 자세), 머리를 고정한 실험
    poses: 'const P=[]; const T=D.TRACK; const add=(l,b,a,x)=>P.push({label:l, set:()=>{e.setFixed(!!x); e.setBody(b); e.setArm(a);}}); for(let b=0;b<=90;b+=3) add(`몸 ${b}°`,b,T.arm[0]); for(const b of [90]) for(let a=T.arm[0];a<=T.arm[1];a+=5) add(`몸 ${b}° 팔 ${a}°`,b,a); for(let b=0;b<=90;b+=15) add(`실험 ${b}°`,b,T.arm[0],true); return P;',
  },
  'biped-walker': {
    mod: '/src/biped-walker/assemble.js', data: '/src/biped-walker/assembly.js', fn: 'buildBipedWalker',
    // 움직임: 크랭크 한 바퀴(10° 간격), 양쪽으로 제자리 돌기 한 차례 전부 (동작 하나를 8로 나눔)
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let a=0;a<360;a+=10) add(`걷기 ${a}°`,()=>e.setWalk(a)); for(const d of [1,-1]) for(let k=0;k<=40;k++) add(`${d>0?"오른쪽":"왼쪽"} 돌기 ${k/8}`,()=>e.setTurn(k/8,d)); for(let a=0;a<360;a+=30) add(`실험 · 걷기 ${a}°`,()=>{e.setBar("short"); e.setWalk(a);}); return P;',
  },
  bigbot: { mod: '/src/bigbot/assemble.js', data: '/src/bigbot/assembly.js', fn: 'buildBigbot' },      // 볼트와 겹침까지 맞추기 전의 옛 도면. 축 중심만 본다
  'swing-rider': {
    mod: '/src/swing-rider/assemble.js', data: '/src/swing-rider/assembly.js', fn: 'buildSwingRider',
    // 움직임: 그네 -50 ~ 50°, 그네 끝과 가운데에서 다리 × 윗몸 × 몸 올리기, 몸 올리기와 멈추개를 끝에서 끝까지, 멈추개를 누른 채 흔들기
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let a=-50;a<=50;a+=5) add(`그네 ${a}`,()=>e.setSwing(a)); for(let k=0;k<=12;k++) for(const a of [-1,0,1]) add(`올리기 ${k}/12 다리 ${a} 윗몸 ${-a}`,()=>{e.setLift(k/12); e.setLeg(34*a); e.setTorso(-29*a);}); for(const w of [-50,-20,0,20,50]) for(const k of [0,0.5,1]) for(const a of [-34,-17,0,17,34]) for(const b of [-29,-15,0,15,29]) add(`그네 ${w} 올리기 ${k} 다리 ${a} 윗몸 ${b}`,()=>{e.setSwing(w); e.setLift(k); e.setLeg(a); e.setTorso(b);}); for(let k=0;k<=12;k++) for(const a of [-34,0,34]) add(`멈추개 ${k}/12 다리 ${a}`,()=>{e.setBrake(k/12); e.setLeg(a);}); for(let a=-50;a<=50;a+=5) add(`멈추개 누르고 그네 ${a}`,()=>{e.setSwing(a); e.setBrake(1);}); return P;',
  },
  'claw-servo': {
    mod: '/src/claw-servo/assemble.js', data: '/src/claw-servo/assembly.js', fn: 'buildClawServo',
    // 움직임: 손톱이 나오고 들어가기 × 주먹, 손목 한 바퀴 × 팔꿈치 × 손톱 × 주먹
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let k=0;k<=38;k++) add(`손톱 ${k*2.5}`,()=>{e.setClaws(k*2.5);}); for(let k=0;k<=12;k++) for(const c of [0,45,95]) add(`주먹 ${k}/12 손톱 ${c}`,()=>{e.setFist(k/12); e.setClaws(c);}); for(let m=0;m<360;m+=15) for(const a of [-5,0,10,20,30]) for(const h of [0,1]) add(`손목 ${m} 팔꿈치 ${a} 주먹 ${h}`,()=>{e.setWrist(m); e.setElbow(a); e.setFist(h); e.setClaws(m*95/345);}); return P;',
  },
  'claw-spring': {
    mod: '/src/claw-spring/assemble.js', data: '/src/claw-spring/assembly.js', fn: 'buildClawSpring',
    // 움직임: 크랭크 한 바퀴 × 손톱, 손톱이 차례로 나오기, 걸쇠, 주먹 × 밀대, 팔꿈치 × 주먹 × 손톱
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let m=0;m<360;m+=6) for(const o of [0,1]) add(`크랭크 ${m} 손톱 ${o}`,()=>{e.setSlide(o); e.setClaws(o*90.4,o*90.4,o*90.4); e.setCrank(m); e.rewind();}); for(let k=0;k<=12;k++) for(const w of [[0,0,1],[0,1,1],[1,1,1]]) add(`손톱 ${k}/12 ${w}`,()=>{e.setSlide([0.4,0.7,1][w[0]+w[1]]); e.setClaws(...w.map((q,i)=>q*(w[i-1]?1:k/12)*90.4)); e.setCrank(e.WAIT);}); for(let k=0;k<=12;k++) for(const m of [0,e.WAIT,e.BACK]) add(`주먹 ${k}/12 크랭크 ${m|0}`,()=>{e.setSlide(1); e.setClaws(90.4,90.4,90.4); e.setCrank(m); e.rewind(); e.setFist(k/12);}); for(let k=0;k<=10;k++) add(`걸쇠 ${k}/10`,()=>{e.setSlide(k/10); e.setClaws(90.4,90.4,90.4); e.setCrank(e.WAIT);}); for(let a=-5;a<=25;a+=2.5) for(const h of [0,0.5,1]) for(const m of [e.WAIT,e.BACK,120,300]) add(`팔꿈치 ${a} 주먹 ${h} 크랭크 ${m|0}`,()=>{e.setElbow(a); e.setFist(h); e.setSlide(1); e.setClaws(90.4,90.4,90.4); e.setCrank(m); e.rewind();}); return P;',
  },
  'wheel-plane-launcher': {
    mod: '/src/wheel-plane-launcher/assemble.js', data: '/src/wheel-plane-launcher/assembly.js', fn: 'buildWheelPlaneLauncher',
    // 움직임: 바퀴 돌기 한 칸(10°)과 살 한 칸(72°), 미는 팔 끝에서 끝까지
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let a=0;a<72;a+=2) add(`바퀴 ${a}`,()=>e.setWheels(a)); for(let k=0;k<=20;k++) add(`밀기 ${k}/20`,()=>e.setPush(k/20)); return P;',
  },
  shark: {
    mod: '/src/shark/assemble.js', data: '/src/shark/assembly.js', fn: 'buildShark',
    // 움직임: 윗턱 전 범위(2° 간격, 바퀴도 함께 돌림) × 꼬리 가운데, 꼬리 전 범위(4° 간격) × 입 다묾 · 벌림
    poses: 'const P=[], J=D.TRACK.jaw, T=D.TRACK.tail; for(let a=J.minDeg; a<=J.maxDeg; a+=2) P.push({label:`입 ${a}°`, set:()=>{ e.setTail(0); e.setJaw(a); e.setWheels(a*3, -a*3); }}); for(const j of [J.minDeg,J.maxDeg]) for(let a=T.minDeg; a<=T.maxDeg; a+=4) P.push({label:`입 ${j}° 꼬리 ${a}°`, set:()=>{ e.setJaw(j); e.setTail(a); }}); return P;',
  },
  lighthouse: {
    mod: '/src/lighthouse/assemble.js', data: '/src/lighthouse/assembly.js', fn: 'buildLighthouse',
    // 움직임: 빛 가리개 한 바퀴 (5° 간격)
    poses: 'const P=[]; for(let a=0;a<360;a+=5) P.push({label:`가리개 ${a}°`, set:()=>e.setRotor("shade",a)}); return P;',
  },
  snowflake: {
    mod: '/src/snowflake/assemble.js', data: '/src/snowflake/assembly.js', fn: 'buildSnowflake',
    // 움직임: 앞뒤 눈꽃을 서로 반대로 한 바퀴 (5° 간격)
    poses: 'const P=[]; for(let a=0;a<360;a+=5) P.push({label:`눈꽃 ${a}°`, set:()=>{e.setRotor("front",a); e.setRotor("rear",-a);}}); return P;',
  },
  'easy-formula-car': {
    mod: '/src/easy-formula-car/assemble.js', data: '/src/easy-formula-car/assembly.js', fn: 'buildEasyFormulaCar',
    // 움직임: 바퀴 한 바퀴 (15° 간격, 왼쪽과 오른쪽을 반대로)
    poses: 'const P=[]; for(let a=0;a<360;a+=15) P.push({label:`바퀴 ${a}°`, set:()=>{const d=a*Math.PI/180*D.TRACK.wheelR; e.setWheels(d,-d);}}); return P;',
  },
  'street-sweeper': {
    mod: '/src/street-sweeper/assemble.js', data: '/src/street-sweeper/assembly.js', fn: 'buildStreetSweeper',
    // 움직임: 바퀴 한 바퀴(왼쪽과 오른쪽을 반대로)와 솔 한 바퀴를 함께 (5° 간격)
    poses: 'const P=[]; for(let a=0;a<360;a+=5) P.push({label:`바퀴와 솔 ${a}°`, set:()=>{const r=a*Math.PI/180, d=r*D.TRACK.wheelR; e.setWheels(d,-d); e.setBrush(r);}}); return P;',
  },
  'ice-cream-truck': {
    mod: '/src/ice-cream-truck/assemble.js', data: '/src/ice-cream-truck/assembly.js', fn: 'buildIceCreamTruck',
    // 움직임: 아이스크림 한 바퀴 (10° 간격, 바퀴도 함께 한 바퀴. 왼쪽과 오른쪽을 반대로)
    poses: 'const P=[]; for(let a=0;a<360;a+=10) P.push({label:`아이스크림 ${a}°`, set:()=>{const d=a*Math.PI/180*D.TRACK.wheelR; e.setTurn("ice",a); e.setWheels(d,-d);}}); return P;',
  },
  'buggy-monster': {
    mod: '/src/buggy-monster/assemble.js', data: '/src/buggy-monster/assembly.js', fn: 'buildBuggyMonster',
    // 움직임: 입 0 ~ 30° (1.5° 간격, 바퀴도 함께 한 바퀴. 왼쪽과 오른쪽을 반대로)
    poses: 'const P=[]; for(let i=0;i<=20;i++) P.push({label:`입 ${i*1.5}° 바퀴 ${i*18}°`, set:()=>{const d=i*18*Math.PI/180*D.TRACK.wheelR; e.setTurn("jaw",i*1.5); e.setWheels(d,-d);}}); return P;',
  },
  owl: {
    mod: '/src/owl/assemble.js', data: '/src/owl/assembly.js', fn: 'buildOwl',
    // 움직임: 머리 전 범위 (3° 간격) × 눈 돌리기, 머리 세 자리 × 눈 한 바퀴 (15° 간격)
    poses: 'const P=[]; const M=D.TRACK.head.max; const add=(h,a)=>P.push({label:`머리 ${h}° · 눈 ${a}°`, set:()=>{e.setHead(h); e.setEyes(a*Math.PI/180,-a*Math.PI/180);}}); for(let h=-M;h<=M;h+=3) add(h,0); for(const h of [-M,0,M]) for(let a=0;a<360;a+=15) add(h,a); return P;',
  },
  'easy-plane-launcher': {
    mod: '/src/easy-plane-launcher/assemble.js', data: '/src/easy-plane-launcher/assembly.js', fn: 'buildEasyPlaneLauncher',
    // 움직임: 팔 한 바퀴 × 고무줄 기둥 세 자리
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let a=0;a<360;a+=3) for(const k of [0,1,2]) add(`팔 ${a} 세기 ${k}`,()=>{e.setArm(a); e.setBand(k);}); return P;',
  },
  'toy-chainsaw': {
    mod: '/src/toy-chainsaw/assemble.js', data: '/src/toy-chainsaw/assembly.js', fn: 'buildToyChainsaw',
    // 움직임: 틀을 앞뒤 끝까지 × 사슬이 한 마디 가는 동안, 크랭크 한 바퀴, 당김 서보의 팔, 멈춤 지레와 그 서보, 보호판을 밀어 멈춘 채 서보가 돌아오는 동안, 두 누름 지레
    poses: 'const P=[]; const add=(l,v)=>P.push({label:l, set:()=>{e.reset(); e.setAll(v);}}); const C=2*Math.PI*e.CHAIN.r; for(let s=-5;s<=5;s++) for(let r=0;r<4;r++) add(`틀 ${s} 사슬 ${r*2.5}`,{slide:s,run:r*2.5}); for(let i=0;i<36;i++) add(`크랭크 ${i*10}도`,{run:C*i/36}); for(let a=0;a<=180;a+=10) add(`당김 서보 ${a}도`,{pull:a,slide:5-a/36}); for(let i=0;i<=9;i++) for(const r of [0,5]) add(`멈춤 지레 ${i/2-.5}도 사슬 ${r}`,{lever:i/2-.5,hold:90+180*i/9,run:r}); for(let i=0;i<=6;i++) add(`보호판을 밀어 멈춤, 서보 ${90+30*i}도`,{lever:e.STOP.lever,hold:90+30*i}); for(let i=0;i<=5;i++) add(`누름 ${i}/5`,{grip:e.RUN.grip*i/5,trig:e.RUN.trig*i/5}); return P;',
  },
  'robot-glove': {
    mod: '/src/robot-glove/assemble.js', data: '/src/robot-glove/assembly.js', fn: 'buildRobotGlove',
    // 움직임: 네 손가락 35단계(엄지는 검지를 따라감), 검지와 나머지를 따로, 물건에 닿아 손가락만 멈춘 때. 검지는 엄지와 만나는 데까지. 팔 밑의 문 셋을 함께, 하나씩, 앱처럼 차례로
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); const M=1, G=e.GRAB_AT; for(let i=0;i<=35;i++) add(`모두 ${i}/35`,()=>e.setAll({index:G*i/35,others:i/35})); for(let i=0;i<=6;i++) for(let j=0;j<=6;j++) add(`검지 ${i}/6 나머지 ${j}/6`,()=>e.setAll({index:M*i/6,others:j/6})); for(const s of [5,12,18,25]) for(let i=0;i<=9;i++) add(`${s}도에서 멈춤, 봉 ${i}/9`,()=>e.setAll({index:M*i/9,others:i/9,stop:[s,s,s,s]})); for(let i=1;i<=24;i++) add(`문 ${i}/24`,()=>e.setDoors(i/24)); for(const d of [0,1,2]) for(let i=1;i<=8;i++) add(`문 ${d} ${i}/8`,()=>e.setDoors(i/8,d)); for(let i=1;i<30;i++) add(`문 차례로 ${i}/30`,()=>e.setAll({doors:[2,1,0].map(d=>Math.max(0,Math.min(1,(i/30*1.5-0.35*d)/0.8)))})); return P;',
  },
  'hero-mask': {
    mod: '/src/hero-mask/assemble.js', data: '/src/hero-mask/assembly.js', fn: 'buildHeroMask',
    // 움직임: 눈꺼풀 · 턱 · 볼 하나씩을 저마다 반 바퀴, 차례대로 열기 97단계와 닫기, 다 벌린 채 얼굴판과 이마 덮개 1°씩, 얼굴판이 멈추고 서보만 내려간 때
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let i=0;i<=20;i++){ add(`눈꺼풀 ${i}/20`,()=>e.setLids(i/20)); add(`턱 ${i}/20`,()=>e.setJaw(i/20)); for(const [n,k] of [["오른쪽",1],["왼쪽",-1]]) for(const j of [0,1]) add(`${n} 볼 ${i}/20 턱 ${j}`,()=>{e.setJaw(j);e.setCheeks(i/20,k);}); } for(let i=0;i<=96;i++) add(`열기 ${(i/40).toFixed(2)}초`,()=>e.setOpen(i/40)); for(let i=0;i<=40;i++) add(`닫기 ${(i*e.CLOSE/40).toFixed(2)}초`,()=>e.setClose(i*e.CLOSE/40)); for(let t=0;t<=e.TURN;t++) add(`얼굴판 ${t}도`,()=>e.setAll({jaw:1,cheek:1,lid:t%2,face:t})); for(const t of [30,60,e.TURN]) for(const s of [0,t/2]) add(`얼굴판 ${t}도에서 멈춤, 서보 ${s}도`,()=>e.setAll({jaw:1,cheek:1,face:t,servo:s})); return P;',
  },
  'wheel-plane-robot': {
    mod: '/src/wheel-plane-robot/assemble.js', data: '/src/wheel-plane-robot/assembly.js', fn: 'buildWheelPlaneRobot',
    // 움직임: 벌림에서 모음까지 × 바퀴 돌리기, 승강기 오르내리기 × 벌림 · 모음, 돌림판 좌우 × 벌림 · 모음 × 승강기 끝
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let i=0;i<=20;i++) for(const w of [0,8,16,24,32]) add(`모음 ${i}/20 바퀴 ${w}`,()=>e.setAll({grip:i/20,wheels:w})); for(let i=0;i<=35;i++) for(const g of [0,1]) add(`승강기 ${i}/35 모음 ${g}`,()=>e.setAll({rack:i/35,grip:g})); for(let t=-18;t<=18;t+=3) for(const r of [0,1]) for(const g of [0,1]) add(`좌우 ${t} 승강기 ${r} 모음 ${g}`,()=>e.setAll({turn:t,rack:r,grip:g})); return P;',
  },
  'plane-launcher': {
    mod: '/src/plane-launcher/assemble.js', data: '/src/plane-launcher/assembly.js', fn: 'buildPlaneLauncher',
    // 움직임: 크랭크 한 바퀴 × 힘 조절 끝과 가운데, 힘 조절 16단계 × 막대 자리, 승강기 오르내리기 × 돌림판 끝, 돌림판 좌우
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let m=0;m<360;m+=6) for(const k of [0,7.5,15]) add(`크랭크 ${m} 힘 ${k}`,()=>{e.setCrank(m); e.setForce(k);}); for(let k=0;k<=15;k++) for(const m of [0,90,180,270]) add(`힘 ${k} 크랭크 ${m}`,()=>{e.setForce(k); e.setCrank(m);}); for(let i=0;i<=35;i++) for(const m of [0,100]) add(`승강기 ${i}/35 크랭크 ${m}`,()=>{e.setRack(i/35); e.setCrank(m);}); for(let t=-18;t<=18;t+=3) for(const r of [0,1]) add(`좌우 ${t} 승강기 ${r}`,()=>{e.setTurn(t); e.setRack(r);}); return P;',
  },
  'rps-player': {
    mod: '/src/rps-player/assemble.js', data: '/src/rps-player/assembly.js', fn: 'buildRpsPlayer',
    // 움직임: 두 손가락 묶음 × 엄지 모든 섞임, 팔 한 바퀴 × 손 모양, 깃발 끝에서 끝까지 × 팔, 단추 누르기
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let i=0;i<=17;i++) for(const b of [0,1]) for(const t of [0,1]) { add(`검지 중지 ${i}/17 약지 새끼 ${b} 엄지 ${t}`,()=>e.setHand(i/17,b,t)); add(`검지 중지 ${b} 약지 새끼 ${i}/17 엄지 ${t}`,()=>e.setHand(b,i/17,t)); } for(let i=0;i<=20;i++) for(const k of [0,0.5,1]) add(`엄지 ${i}/20 손가락 ${k}`,()=>e.setHand(k,k,i/20)); for(let m=0;m<360;m+=15) for(const h of [[0,0,0],[1,0,0],[1,1,1],[0.5,0.5,0.5]]) add(`팔 ${m} 손 ${h}`,()=>{e.setShake(m); e.setHand(...h);}); for(let k=-10;k<=10;k++) for(const m of [0,90,180,270]) add(`깃발 ${k/10} 팔 ${m}`,()=>{e.setFlag(k/10); e.setShake(m); e.setHand(0,0,0);}); for(const i of [1,2,3]) add(`단추 ${i}`,()=>e.setButton(i,1)); return P;',
  },
  'walk-learner': {
    mod: '/src/walk-learner/assemble.js', data: '/src/walk-learner/assembly.js', fn: 'buildWalkLearner',
    // 움직임: 자세 25가지와 그 사이(반 칸) × 어깨 높이 낮게 · 가운데 · 높게, 자세마다 어깨 높이 바꾸기, 팔을 들고 바퀴 내리기, 바퀴와 굴림대 돌리기
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(const h of [0,0.5,1]) for(let i=0;i<=8;i++) for(let j=0;j<=8;j++) if(h!==0.5||(i%2===0&&j%2===0)) add(`높이 ${h} 자세 ${i/2},${j/2}`,()=>{e.setShoulder(h); e.setPose(i/2,j/2);}); for(let k=0;k<=24;k++) add(`어깨 높이 ${k}/24`,()=>{e.setPose(0,2); e.setShoulder(k/24);}); for(const h of [0,1]) for(let k=0;k<=24;k++) add(`바퀴 내리기 ${k}/24 높이 ${h}`,()=>{e.setShoulder(h); e.setPose(0,4); e.setWheels(k/24); e.setSpin(k*7);}); for(let x=0;x<24;x+=2) add(`굴림대 ${x} mm`,()=>e.setX(x)); return P;',
  },
  'warehouse-sorter': {
    mod: '/src/warehouse-sorter/assemble.js', data: '/src/warehouse-sorter/assembly.js', fn: 'buildWarehouseSorter',
    // 움직임: 칸마다 꺼내기(낮게 뻗음 · 들기 · 당김) · 넣기(다른 칸은 상자로 채움), 상자를 싣고 돌기, 층 바꾸기, 통로 달리기, 칸마다 색 읽기
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); const others=(i)=>[0,1,2,3,4,5].filter(j=>j!==i); const go=(i)=>{ const s=e.stand(i); e.setDrive(s.x<0?0:1); e.setTurn(s.turn); return e.LEVEL[s.floor]; }; const fill=(i,n=4)=>{ others(i).slice(0,n).forEach((c,k)=>e.setBox(k+1,e.cell(c))); }; for(let i=0;i<6;i++){ for(const k of [0,0.486,1,2,3,4,5,5.514,6]){ add(`칸 ${i} 낮게 뻗기 ${k}/6`,()=>{ fill(i); const l=go(i); e.setLift(l[0]); e.setFork(k/6); e.setBox(0,e.cell(i)); }); add(`칸 ${i} 들고 당기기 ${k}/6`,()=>{ fill(i); const l=go(i); e.setLift(l[1]); e.setFork(k/6); e.setBox(0,e.held()); }); } for(let k=1;k<5;k++) add(`칸 ${i} 들기 ${k}/5`,()=>{ fill(i); const l=go(i); e.setLift(l[0]+10*k/5); e.setFork(1); const h=e.held(), c=e.cell(i); e.setBox(0,h[1]>c[1]?h:c); }); add(`칸 ${i} 색 읽기`,()=>{ e.setBox(0,e.cell(i)); fill(i); const s=e.lookAt(i); e.setDrive(s.x<0?0:1); e.setTurn(s.turn); e.setLift(e.LEVEL[s.floor][0]); }); } for(const x of [0,1]) for(const h of [10,80]) for(let k=0;k<=12;k++) add(`상자 싣고 돌기 ${x} 높이 ${h} ${k*15}°`,()=>{ fill(5); e.setDrive(x); e.setLift(h); e.setTurn(k*15); e.setBox(0,e.held()); }); for(const h of [0,70]) for(let k=0;k<=12;k++) add(`빈 채 돌기 높이 ${h} ${k*15}°`,()=>{ fill(5); e.setBox(0,e.cell(5)); e.setLift(h); e.setTurn(k*15); }); for(const a of [0,180]) for(let k=0;k<=8;k++) add(`층 바꾸기 ${a}° ${k}/8`,()=>{ fill(5); e.setTurn(a); e.setLift(10*k); e.setBox(0,e.held()); }); for(const h of [10,80]) for(const a of [0,180]) for(let k=0;k<=5;k++) add(`달리기 ${h} ${a}° ${k}/5`,()=>{ fill(5); e.setTurn(a); e.setLift(h); e.setDrive(k/5); e.setBox(0,e.held()); }); return P;',
  },
  'tictactoe-player': {
    mod: '/src/tictactoe-player/assemble.js', data: '/src/tictactoe-player/assembly.js', fn: 'buildTictactoePlayer',
    // 움직임: 말이 가득한 판에서 아홉 칸과 집는 자리(올림 · 가운데 · 내림 × 집게 폄 · 오므림), 색 읽는 아홉 자리(올림), 받침판 · 집게 · 밀판 한 번씩, 빈 판 기울이기
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); const full=(s)=>{let y=1,w=5; for(let i=0;i<9;i++){ const q=e.cell(i); if(i===s) continue; if((i%2===0&&y<5)||w>9) e.setPieceOnBoard(y++,...q); else e.setPieceOnBoard(w++,...q);} }; for(let i=0;i<=9;i++) for(const r of [1,0.5,0]) for(const j of [0,1]) add(`${i<9?`칸 ${i}`:"집는 자리"} 높이 ${r} 집게 ${j}`,()=>{ if(i<9) full(i); const q=i<9?e.cell(i):[e.FEED.x,e.FEED.d]; e.setGrip(...q); e.setRaise(r); e.setJaw(j); if(i<9) e.setPiece(0,...q,e.BOARD.top); }); for(let i=0;i<=9;i++) add(`색 읽기 ${i}`,()=>{ full(-1); const s=e.readAt(i<9?e.cell(i):[e.FEED.x,e.FEED.d]); e.setArm(s.a,s.b); }); for(let k=0;k<=8;k++){ add(`올리기 ${k}/8`,()=>e.setRaise(k/8)); add(`집게 ${k}/8`,()=>e.setJaw(k/8)); add(`내주기 ${k}/8`,()=>{ e.setFeed(k/8); const f=e.feedEdge(), D=e.FEED.disc; e.setPiece(0,0,0,300); let x=e.queue(1)[1], y=e.queue(2)[1]; y=Math.min(y,f-D/2); x=Math.min(x,y-D/2-D/2); e.setPiece(1,e.FEED.x,x,e.BOARD.top); e.setPiece(2,e.FEED.x,y,e.BOARD.top); }); add(`판 ${k}/8`,()=>{ e.setBoard(k/8); let y=0,w=5; for(let i=0;i<9;i++) e.setPieceOnBoard(i%2?w++:y++,...e.cell(i)); }); } return P;',
  },
  'engine-v2': {
    mod: '/src/engine-v2/assemble.js', data: '/src/engine-v2/assembly.js', fn: 'buildEngineV2',
    // 움직임: 크랭크 두 바퀴(720° = 사슬 한 바퀴)를 7.5°마다. 바람개비는 따로 도니 다른 빠르기로 함께 돌림
    poses: 'const P=[]; for(let i=0;i<96;i++) P.push({label:`크랭크 ${i*7.5}°`, set:()=>{e.reset(); e.setAll({t:i*7.5, fan:i*11});}}); return P;',
  },
  'engine-v6': {
    mod: '/src/engine-v6/assemble.js', data: '/src/engine-v6/assembly.js', fn: 'buildEngineV6',
    // 움직임: 크랭크 한 바퀴를 7.5°마다. 덮개는 다른 빠르기로 여닫아 둘을 섞고, 끝에 덮개만 4씩 열고, 닫은 채로도 한 바퀴 돌린다
    poses: 'const P=[]; for(let i=0;i<48;i++) P.push({label:`크랭크 ${i*7.5}°, 덮개 ${(i*37)%101}`, set:()=>{e.reset(); e.setAll({t:i*7.5, lid:(i*37)%101});}}); for(let i=0;i<=25;i++) P.push({label:`덮개 ${i*4}`, set:()=>{e.reset(); e.setAll({t:90, lid:i*4});}}); for(let i=0;i<24;i++) P.push({label:`크랭크 ${i*15}°, 덮개 닫음`, set:()=>{e.reset(); e.setAll({t:i*15, lid:0});}}); return P;',
  },
  'formula-car': {
    mod: '/src/formula-car/assemble.js', data: '/src/formula-car/assembly.js', fn: 'buildFormulaCar',
    // 움직임: 조향 −24 ~ 20°, 앞 날개와 옆 날개 크랭크 반 바퀴, 뒤 날개 0 ~ 60°, 바퀴와 피스톤 한 바퀴를 하나씩, 그리고 섞은 자세 120가지
    poses: 'const P=[]; const add=(l,o)=>P.push({label:l, set:()=>{e.reset(); e.setAll(o);}}); for(let a=-24;a<=20;a+=4) add(`조향 ${a}°`,{steer:a}); for(let k=0;k<=180;k+=15){ add(`앞 날개 ${k}°`,{front:k}); add(`옆 날개 ${k}°`,{side:k}); add(`뒤 날개 ${k/4}°`,{rear:k/4}); } for(let w=0;w<360;w+=20) add(`바퀴 ${w}°`,{left:w,right:w}); let i=0; for(const s of [-24,-12,0,10,20]) for(const f of [0,90,180]) for(const d of [0,90,180,135]) for(const r of [0,45]) { i++; add(`섞음 조향 ${s} 앞 ${f} 옆 ${d} 뒤 ${r}`,{steer:s,front:f,side:d,rear:r,left:i*37%360,right:i*53%360}); } return P;',
  },
  'cube-solver-v2': {
    mod: '/src/cube-solver-v2/assemble.js', data: '/src/cube-solver-v2/assembly.js', fn: 'buildCubeSolverV2',
    // 움직임: 양옆과 밑을 저마다 벌리고 조이기 × 집게를 눕힘 · 세움, 세 집게가 층 돌리기(3° 더 감), 빼서 빈손으로 되돌리기, 통째로 굴리기와 돌리기
    poses: 'const P=[]; const add=(l,o)=>P.push({label:l, set:()=>{e.reset(); e.setAll(o);}}); for(let i=0;i<=16;i++){ const k=i/16; for(const t of [0,90]){ add(`왼쪽 벌리기 ${k} 집게 ${t}`,{left:k,turnL:t}); add(`오른쪽 벌리기 ${k} 집게 ${t}`,{right:k,turnR:t}); add(`밑 내리기 ${k} 집게 ${t}`,{low:k,turnB:t}); } add(`모두 벌리기 ${k}`,{left:k,right:k,low:k}); add(`왼쪽 세워 벌리고 밑 내리기 ${k}`,{left:1,right:1,turnL:90,turnR:90,low:k}); add(`왼쪽 면 ${k}`,{turnL:93.5*k}); add(`왼쪽 되돌리기 ${k}`,{left:1,turnL:93.5*k}); add(`통째로 굴리기 ${k}`,{low:1,turnL:90*k,turnR:90*k}); add(`통째로 굴리기 밑 옆 ${k}`,{low:1,turnB:90,turnL:90*k,turnR:90*k}); } for(let i=0;i<=24;i++){ const k=i/24; add(`오른쪽 면 ${k}`,{turnR:183*k}); add(`오른쪽 되돌리기 ${k}`,{right:1,turnR:180*k}); add(`밑 면 ${k}`,{turnB:183*k}); add(`밑 되돌리기 ${k}`,{low:1,turnB:180*k}); add(`통째로 돌리기 ${k}`,{left:1,right:1,turnB:180*k}); } for(let i=0;i<=12;i++){ const k=i/12; add(`이어 굴리기 ${k}`,{low:1,turnL:90*k,turnR:90+90*k}); add(`굴린 뒤 밑 올리기 ${k}`,{low:k,turnL:90,turnR:180}); add(`굴린 뒤 오른쪽 되돌리기 ${k}`,{right:1,turnL:90,turnR:180*k}); add(`굴린 뒤 왼쪽 되돌리기 ${k}`,{left:1,turnL:90*k,turnR:180}); add(`왼쪽 선 채 오른쪽 면 ${k}`,{turnL:90,turnR:183*k}); add(`오른쪽 180 밑 면 ${k}`,{turnR:180,turnB:183*k}); add(`오른쪽 선 채 왼쪽 면 ${k}`,{turnR:90,turnL:93.5*k}); add(`밑 180 오른쪽 면 ${k}`,{turnB:180,turnR:183*k}); add(`놓고 함께 눕히기 ${k}`,{left:1,right:1,turnL:90*k,turnR:180*k}); } return P;',
  },
  'cube-solver': {
    mod: '/src/cube-solver/assemble.js', data: '/src/cube-solver/assembly.js', fn: 'buildCubeSolver',
    // 움직임: 넘기는 팔(벽 열림), 벽 여닫기, 접시 돌리기(벽 열림 · 닫힘), 색 센서 팔 한 바퀴(접시 0 · 45°), 밀대 한 바퀴(센서는 뒤로 비킴)
    poses: 'const P=[]; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let a=20;a<=82;a+=2) add(`넘기기 ${a}°`,()=>e.setFlip(a)); for(let a=22;a<=82;a+=5) add(`발톱 접고 ${a}°`,()=>e.setFlip(a,60)); for(let k=0;k<=10;k++) add(`벽 ${k/10}`,()=>e.setWall(k/10)); for(const w of [0,1]) for(let a=-96;a<=96;a+=6) add(`접시 ${a}° 벽 ${w}`,()=>{e.setWall(w); e.setTray(a);}); for(let a=0;a<360;a+=15) add(`색 읽기 ${a}°`,()=>{e.setTray(a%30?45:0); e.setScan(a);}); for(let a=0;a<360;a+=10) add(`밀기 ${a}°`,()=>{e.setScan(e.PARK.back); e.setPush(a);}); return P;',
  },
  'stair-climber': {
    mod: '/src/stair-climber/assemble.js', data: '/src/stair-climber/assembly.js', fn: 'buildStairClimber',
    // 움직임: 앞뒤 승강을 끝에서 끝까지 (평지에서), 계단 두 칸을 오르는 차례 전부 (동작 하나를 8로 나눔)
    poses: 'const P=[]; const S=e.SERVO; const add=(l,f)=>P.push({label:l, set:()=>{e.reset(); f();}}); for(let k=0;k<=12;k++) add(`앞 승강 ${k}/12`,()=>e.setFront(S.front.down+(S.front.up-S.front.down)*k/12)); for(let k=0;k<=12;k++) add(`뒤 승강 ${k}/12`,()=>e.setRear(S.rear.down+(S.rear.up-S.rear.down)*k/12)); for(let k=0;k<=e.STEPS.length*8;k++) add(`차례 ${k/8}`,()=>e.setClimb(k/8)); add("실험 · 배터리 가운데",()=>e.setBattery("back")); return P;',
  },
  'feeling-hand': {
    mod: '/src/feeling-hand/assemble.js', data: '/src/feeling-hand/assembly.js', fn: 'buildFeelingHand',
    // 움직임: 캠축 한 바퀴(15° 간격, 손을 편 자리와 잡는 자리. 핀 자리 두 가지), 받침틀 전 범위, 엄지 굽히기 × 옆 돌리기, 손목 한 바퀴, 맞대기, 롤러 두 개 잡기
    poses: 'const P=[]; const F=e.FRAMES, H=e.HOLD, M=e.MEAN, R=e.get(); const add=(l,o={})=>P.push({label:l, set:()=>{e.reset(); e.setPins(o.x||"wave"); e.setRoller(o.r||null); if(o.f!=null) e.setFrame(o.f); if(o.c!=null) e.setCam(o.c); if(o.t!=null) e.setThumb(o.t); if(o.y!=null) e.setYaw(o.y); if(o.w!=null) e.setWrist(o.w);}}); add("편 손"); for(const [k,n] of [["open","편"],["thick","잡는"]]) for(let c=0;c<360;c+=15) add(`${n} 자리 캠 ${c}°`,{f:F[k],c}); for(let c=0;c<360;c+=45) add(`실험 캠 ${c}°`,{x:"pair",f:F.thick,c}); for(let k=0;k<=8;k++) add(`받침틀 ${k}/8`,{f:F.open+(F.tight-F.open)*k/8}); for(let y=0;y<360;y+=20) for(const t of [80,50,38,20]) add(`엄지 옆 ${y}° 굽힘 ${t}°`,{y,t}); for(let y=0;y<360;y+=45) add(`잡는 자리 엄지 옆 ${y}°`,{y,t:50,f:F.thick,c:y}); for(let w=0;w<360;w+=20) add(`손목 ${w}°`,{w}); for(let w=0;w<=180;w+=30) add(`꽉 잡은 손 손목 ${w}°`,{w,f:F.tight,t:45,y:90}); for(const r of ["thick","thin"]) for(let k=0;k<=4;k++) add(`롤러 ${r} ${k}`,{r,f:F.thick,t:80+(H[r]-80)*k/4}); return P;',
  },
  carousel: {
    mod: '/src/carousel/assemble.js', data: '/src/carousel/assembly.js', fn: 'buildCarousel',
    // 움직임: 15° 간격으로 90° (네 말이 똑같아서 한 바퀴의 모든 자리를 지남) + 판을 평평하게 한 실험
    poses: 'const P=[]; for(const x of [false,true]) for(let a=0; a<90; a+=15) P.push({label:`${x?"실험 · ":""}회전 ${a}°`, set:()=>{ e.setExperiment(x); e.setTurn(a); }}); return P;',
  },
  excavator: {
    mod: '/src/excavator/assemble.js', data: '/src/excavator/assembly.js', fn: 'buildExcavator',
    // 움직임: 팔 전 범위(5° 간격) × 버킷(그 팔 각의 최소 ~ 90°, 15° 간격 + 양 끝), 실험 모드 팔 전 범위 × 같은 버킷, 궤도 0 · 2.5 · 5 · 7.5 mm
    poses: 'const P=[]; const A={minDeg:-25, maxDeg:45, expMinDeg:-10, ...D.TRACK.arm}, M=D.TRACK.bucket?.maxRel??90; const rels=(t)=>{const L=[]; for(let r=e.minRel(t); r<M; r+=15) L.push(r); L.push(M); return L;}; const add=(t,r,x)=>P.push({label:`${x?"실험 모드 · ":""}팔 ${t}° · 버킷 ${r}°`, set:()=>{e.setExperiment(x); e.setArm(t); e.setBucket(r); e.setTracks(0,0);}}); for(let t=A.minDeg; t<=A.maxDeg; t+=5) for(const r of rels(t)) add(t,r,false); for(let t=A.expMinDeg; t<=A.maxDeg; t+=5) for(const r of rels(t)) add(t,r,true); for(const d of [0,2.5,5,7.5]) P.push({label:`궤도 ${d} mm`, set:()=>{e.setExperiment(false); e.setArm(0); e.setBucket(0); e.setTracks(d,d);}}); return P;',
  },
};
// 모터 1개 메커니즘: motor-A1 ~ motor-B3, 크랭크 한 바퀴(5° 간격)
for (const c of ['A1', 'A2', 'A3', 'A4', 'B1', 'B2', 'B3']) ROBOTS[`motor-${c}`] = {
  mod: '/src/motor1/build.js', data: '/src/motor1/mechs.js', fn: 'buildCheck', arg: c,
  poses: 'const P=[]; for(let d=0;d<360;d+=5) P.push({label:`크랭크 ${d}°`, set:()=>e.setAngle(d)}); return P;',
};
// 모터 메커니즘(막대 · 홈 · 캠): mech-L1 ~ mech-W4. 홈의 핀 · 캠 원판은 벽과 스치듯 붙어 있어 여기서 1 mm 안팎으로 잡힌다 (틈은 engine.js check가 따로 잰다)
for (const c of ['L1', 'L2', 'L3', 'L4', 'L6', 'L7', 'S1', 'S2', 'S3', 'W1', 'W2', 'W3', 'W4']) ROBOTS[`mech-${c}`] = {
  mod: '/src/motormech/build.js', data: '/src/motor1/mechs.js', fn: 'buildCheck', arg: c,
  poses: 'const P=[]; for(const v of e.samples(72)) P.push({label:`모터 ${v.map((x)=>Math.round(x)).join(" · ")}°`, set:()=>e.setDegs(v)}); return P;',
};
// 모터 + 서보 메커니즘: combo-A1 ~ combo-B4, 데모 한 바퀴 60자세
for (const c of ['A1', 'A2', 'A3', 'A4', 'A5', 'B1', 'B2', 'B3', 'B4']) ROBOTS[`combo-${c}`] = {
  mod: '/src/combo/build.js', data: '/src/combo/mechs.js', fn: 'buildCheck', arg: c,
  poses: 'const P=[]; for(let i=0;i<60;i++){const t=e.T*i/60; P.push({label:`데모 ${t.toFixed(1)}초`, set:()=>e.showDemo(t)});} return P;',
};
// 모터 2~6개 메커니즘: motor-C1 ~ motor-H2, 모터 각의 짝을 고르게 흩어 120가지
for (const c of ['C1', 'C2', 'C3', 'D1', 'D2', 'E1', 'E2', 'F1', 'F2', 'F3', 'G1', 'H1', 'H2']) ROBOTS[`motor-${c}`] = {
  mod: '/src/motor1/build.js', data: '/src/motor1/mechs.js', fn: 'buildCheck', arg: c,
  poses: 'return e.samples(120).map((v)=>({label:`모터 ${v.map((x)=>Math.round(x)).join(" · ")}°`, set:()=>e.setDegs(v)}));',
};
const cfg = ROBOTS[robot];
if (!cfg) { console.error(`모르는 로봇: ${robot} (가능: ${Object.keys(ROBOTS).join(', ')})`); process.exit(2); }

const threeDir = process.env.THREE_DIR || join(root, 'node_modules/three');
if (!existsSync(join(threeDir, 'build/three.module.js'))) { console.error(`three가 없어요: ${threeDir} (파일 맨 위 준비 참고)`); process.exit(2); }

const MIME = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.html': 'text/html' };
const server = http.createServer(async (req, res) => {
  const url = decodeURIComponent(req.url.split('?')[0]);
  if (url === '/__check.html') {
    res.writeHead(200, { 'content-type': 'text/html' });
    res.end(`<!doctype html><script type="importmap">{"imports":{"three":"/__three/build/three.module.js","three/addons/":"/__three/examples/jsm/"}}</script>`);
    return;
  }
  const file = url.startsWith('/__three/') ? join(threeDir, url.slice(9)) : join(root, url);
  try {
    if (!(await stat(file)).isFile()) throw 0;
    res.writeHead(200, { 'content-type': MIME[extname(file)] || 'application/octet-stream' });
    res.end(await readFile(file));
  } catch { res.writeHead(404); res.end(); }
});
await new Promise((r) => server.listen(0, r));
const base = `http://127.0.0.1:${server.address().port}`;

const browser = await chromium.launch();
const page = await browser.newPage();
const logs = [];
page.on('pageerror', (e) => logs.push(String(e)));
await page.goto(`${base}/__check.html`);
if (joints) {
  const text = await page.evaluate(PROBE, { cfg });
  await browser.close(); server.close();
  if (logs.length) console.error(logs.join('\n'));
  console.log(`=== ${robot}\n${String(text).split('\n').filter((l) => !/^(LOOSE|ISLANDS)/.test(l)).join('\n')}`);      // 고정은 check-loose가 본다
  process.exit(0);
}
const jp = bolts ? await page.evaluate(PAIRS, { cfg: { ...cfg, exp: false } }) : [];
if (bolts && /setExperiment/.test(cfg.poses || '')) jp.push(...await page.evaluate(PAIRS, { cfg: { ...cfg, exp: true } }));
const result = await page.evaluate(async ({ cfg, tol, sweep, bolts, noAllow, jp }) => {
  const THREE = await import('three');
  const D = await import(cfg.data);
  const M = await import(cfg.mod);
  const loadPart = (id) => import(`/src/catalog/parts/${id}/model.js`);
  const e = await M[cfg.fn](loadPart, cfg.arg);
  const FAST = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3', 's-nut-blue']);
  const allowed = new Set((noAllow || bolts ? [] : D.TRACK?.allowedPairs || []).flatMap(([a, b]) => [`${a}|${b}`, `${b}|${a}`]));
  // 부품 = order에 든 홀더 하나 (궤도 고리는 마디 전체를 한 부품으로)
  const holders = [...Object.values(e.order).flat().map((q) => q.h || q), ...(e.extra || [])].filter((h) => bolts || (!h.userData.fastener && !FAST.has(h.userData.id)));
  // --bolts: 묶음(움직이는 덩어리)이 다르고 한쪽이 체결 부품인 짝만 본다. 관절 핀이 꿰는 짝(jp)은 뺀다
  const jpSet = new Set(jp), groupOf = (h) => { for (const [k, g] of Object.entries(e.pivots || {})) if (h.parent === g) return k; return '-'; };
  const ownBolt = (a, b) => a.id === 'bolt-m26x10' && /^(servo|dc-motor)/.test(b.id);      // 모터 · 서보 축에 박는 볼트
  const isPin = (h) => h.userData.fastener || FAST.has(h.userData.id) || h.userData.id === 's-hook-35' || h.userData.id === 'support-spacer';
  // 자세마다 다시 모은다: 실험 모드에서 부품을 바꿔 끼우면(막대 길이 등) 메시도 바뀐다. 모양 재기는 메시마다 한 번만
  const measured = new Map();
  const meshesOf = (h) => {
    const meshes = [];
    if (!h.visible) return meshes;                      // 실험 모드에서 뗀 부품
    h.traverse((o) => {
      if (!o.isMesh || !o.geometry) return;
      for (let q = o; q && q !== h; q = q.parent) if (q.visible === false || q.userData?.noBounds) return;
      if (measured.has(o)) { meshes.push(...measured.get(o)); return; }
      measured.set(o, []);
      // 단면을 돌려 만든 부품(궤도 휠가이드 등)은 층마다 지름이 다르다 → 단면의 마디마다 원판 하나로 나눠 본다 (그 마디의 큰 반지름을 쓰므로 실제보다 작게 보지 않는다)
      const prof = o.geometry.type === 'LatheGeometry' && !(o.geometry.parameters.phiLength < 6.28) && o.geometry.parameters.points;
      // 만든 뒤 돌리거나 옮긴 모양(rotateX 등)은 단면의 좌표가 실제 꼭짓점과 다르다 → 상자가 단면과 맞을 때만 나눠 본다
      o.geometry.computeBoundingBox();
      const pr = prof && Math.max(...prof.map((v) => v.x)), gb = o.geometry.boundingBox;
      if (prof && Math.abs(gb.max.x - pr) < 0.05 * pr && Math.abs(gb.max.z - pr) < 0.05 * pr && Math.abs(gb.min.y - Math.min(...prof.map((v) => v.y))) < 0.05 && Math.abs(gb.max.y - Math.max(...prof.map((v) => v.y))) < 0.05) {
        for (let i = 1; i < prof.length; i++) {
          const [p, q] = [prof[i - 1], prof[i]], r = Math.max(p.x, q.x), lo = Math.min(p.y, q.y), hi = Math.max(p.y, q.y);
          if (hi - lo > 0.05) measured.get(o).push({ o, bb: new THREE.Box3(new THREE.Vector3(-r, lo, -r), new THREE.Vector3(r, hi, r)), round: 1 });
        }
        meshes.push(...measured.get(o));
        return;
      }
      o.geometry.computeBoundingBox();
      const bb = o.geometry.boundingBox;
      const sz = bb.getSize(new THREE.Vector3());
      const dims = [sz.x, sz.y, sz.z].sort((a, b) => a - b);
      // 구멍을 지나는 수나사 · 핀처럼 가는 메시는 뺀다 (지름 ≤ 3.4)
      if (!bolts && dims[1] <= 3.4 && /support-spacer|s-hook|shaft/.test(h.userData.id)) return;
      // 둥근 메시인지 (두 변이 같고, 모든 꼭짓점이 그 원 안에 있음) → 상자 대신 24각기둥으로 본다
      let round = -1;
      const hs = [sz.x, sz.y, sz.z];
      for (let k = 0; k < 3 && round < 0; k++) {
        const i = (k + 1) % 3, j = (k + 2) % 3;
        if (Math.abs(hs[i] - hs[j]) > 0.02 * hs[i] || hs[i] < 4) continue;
        const pos = o.geometry.attributes.position, ctr = bb.getCenter(new THREE.Vector3()).toArray();
        let maxR = 0;
        for (let v = 0; v < pos.count; v++) {
          const q = [pos.getX(v), pos.getY(v), pos.getZ(v)];
          maxR = Math.max(maxR, Math.hypot(q[i] - ctr[i], q[j] - ctr[j]));
        }
        if (maxR <= hs[i] / 2 * 1.02) round = k;
      }
      measured.set(o, [{ o, bb, round }]);
      meshes.push(...measured.get(o));
    });
    return meshes;
  };
  const parts = holders.map((h, ix) => ({ h, ix, g: bolts ? groupOf(h) : '', pin: bolts && isPin(h), id: h.userData.id, name: h.userData.name, meshes: meshesOf(h) }));
  // 두 방향 상자(OBB)의 겹친 깊이 (분리축 15개 중 가장 얕게 겹친 값, 떨어져 있으면 0)
  const ax = (m) => [0, 1, 2].map((i) => new THREE.Vector3().setFromMatrixColumn(m, i));
  function depthOf(A, B) {
    const axes = [...A.ax, ...B.ax];
    for (const a of A.ax) for (const b of B.ax) {
      const c = new THREE.Vector3().crossVectors(a, b);
      if (c.lengthSq() > 1e-6) axes.push(c.normalize());
    }
    const d = new THREE.Vector3().subVectors(B.c, A.c);
    let min = Infinity;
    for (const L of axes) {
      const ra = A.h[0] * Math.abs(A.ax[0].dot(L)) + A.h[1] * Math.abs(A.ax[1].dot(L)) + A.h[2] * Math.abs(A.ax[2].dot(L));
      const rb = B.h[0] * Math.abs(B.ax[0].dot(L)) + B.h[1] * Math.abs(B.ax[1].dot(L)) + B.h[2] * Math.abs(B.ax[2].dot(L));
      const o = ra + rb - Math.abs(d.dot(L));
      if (o <= 0) return 0;
      min = Math.min(min, o);
    }
    return min;
  }
  // 원통이 낀 쌍: 원통의 그림자 폭을 정확히 재서 24각기둥 근사가 남긴 가짜 겹침을 없앤다 (굴러가는 원판이 판에 맞닿은 경우 등)
  const reach = (O, L) => {
    if (O.round === undefined) return [0, 1, 2].reduce((t, i) => t + O.h[i] * Math.abs(O.ax[i].dot(L)), 0);
    const k = O.round, c = Math.min(1, Math.abs(O.ax[k].dot(L)));
    return O.h[k] * c + Math.max(O.h[(k + 1) % 3], O.h[(k + 2) % 3]) * Math.sqrt(1 - c * c);
  };
  function roundDepth(A, B) {
    const d = new THREE.Vector3().subVectors(B.c, A.c);
    let min = Infinity;
    for (const L of [...A.ax, ...B.ax]) min = Math.min(min, reach(A, L) + reach(B, L) - Math.abs(d.dot(L)));
    return Math.max(0, min);
  }
  function check(label) {
    e.root.updateMatrixWorld(true);
    const box = new THREE.Box3();
    for (const p of parts) {
      p.box = new THREE.Box3();
      p.meshes = meshesOf(p.h);
      p.obbs = p.meshes.map(({ o, bb, round }) => {
        const m = o.matrixWorld;
        const axs = ax(m);
        const sc = axs.map((v) => v.length());
        axs.forEach((v) => v.normalize());
        const sz = bb.getSize(new THREE.Vector3());
        box.copy(bb).applyMatrix4(m);
        p.box.union(box);
        const ob = { c: bb.getCenter(new THREE.Vector3()).applyMatrix4(m), ax: axs, h: [sz.x / 2 * sc[0], sz.y / 2 * sc[1], sz.z / 2 * sc[2]], name: o.name };
        // 원통 · 원판(두 변 길이가 같은 둥근 메시)은 상자 모서리가 튀어나와 가짜 겹침이 생긴다 →
        // 축 둘레로 15°씩 돌린 상자를 더 만들어 모든 상자와 겹칠 때만 겹침으로 본다 (24각기둥 근사)
        if (round >= 0) {
          const k = round;
          ob.round = k;
          const a1 = ob.ax[(k + 1) % 3], a2 = ob.ax[(k + 2) % 3];
          ob.alts = [15, 30, 45, 60, 75].map((deg) => {
            const c = Math.cos(deg * Math.PI / 180), n = Math.sin(deg * Math.PI / 180);
            const ax2 = []; ax2[k] = ob.ax[k];
            ax2[(k + 1) % 3] = a1.clone().multiplyScalar(c).addScaledVector(a2, n);
            ax2[(k + 2) % 3] = a2.clone().multiplyScalar(c).addScaledVector(a1, -n);
            return { c: ob.c, ax: ax2, h: ob.h };
          });
        }
        return ob;
      });
    }
    const hits = [];
    for (let i = 0; i < parts.length; i++) {
      for (let j = i + 1; j < parts.length; j++) {
        const a = parts[i], b = parts[j];
        if (bolts && (a.g === b.g || !(a.pin || b.pin) || jpSet.has(`${a.ix}|${b.ix}`) || ownBolt(a, b) || ownBolt(b, a))) continue;
        if (!a.box.intersectsBox(b.box)) continue;
        if (allowed.has(`${a.id}|${b.id}`)) continue;
        let depth = 0, why = '';
        for (const oa of a.obbs) for (const ob of b.obbs) {
          let d = depthOf(oa, ob);
          for (const qa of [oa, ...(oa.alts || [])]) for (const qb of [ob, ...(ob.alts || [])]) if (d > 0) d = Math.min(d, depthOf(qa, qb));
          if (d > 0 && (oa.round !== undefined || ob.round !== undefined)) d = Math.min(d, roundDepth(oa, ob));
          if (d > depth) { depth = d; why = `${oa.name || '?'}[${oa.h.map((x) => (2 * x).toFixed(1)).join('×')}] / ${ob.name || '?'}[${ob.h.map((x) => (2 * x).toFixed(1)).join('×')}]`; }
        }
        if (depth > tol) hits.push({ label, a: a.name, b: b.name, depth: Math.round(depth * 10) / 10, why });
      }
    }
    return hits;
  }
  // 축 75의 중심선과, 축이 지나는 둥근 부품(축가이드 구멍 · 휠가이드 · 바퀴)의 중심선이 한 줄인지 잰다 (실제 메시로)
  const axles = () => {
    e.root.updateMatrixWorld(true);
    const line = ({ o, bb }, k) => {
      const m = o.matrixWorld;
      return { c: bb.getCenter(new THREE.Vector3()).applyMatrix4(m), u: new THREE.Vector3().setFromMatrixColumn(m, k).normalize() };
    };
    const bore = (o) => ({ c: new THREE.Vector3().setFromMatrixPosition(o.matrixWorld), u: new THREE.Vector3().setFromMatrixColumn(o.matrixWorld, 0).normalize() });      // 축가이드의 구멍: 원점이 구멍 중심, 축이 x
    const rounds = parts.filter((p) => p.id !== 'shaft-75').flatMap((p) => meshesOf(p.h).filter((q) => q.round >= 0 || q.o.name === 'bore').map((q) => ({ p, ...(q.o.name === 'bore' ? bore(q.o) : line(q, q.round)) })));
    const res = [];
    for (const h of holders.filter((q) => q.userData.id === 'shaft-75')) {
      let rod = null;
      h.traverse((o) => { if (o.isMesh && (!rod || o.geometry.boundingSphere?.radius > rod.geometry.boundingSphere.radius)) { o.geometry.computeBoundingSphere(); rod = o; } });
      rod.geometry.computeBoundingBox();
      const L = line({ o: rod, bb: rod.geometry.boundingBox }, 1), off = new Map();      // 봉은 원기둥이라 길이 방향이 y
      for (const r of rounds) {
        if (Math.abs(r.u.dot(L.u)) < 0.99) continue;
        const d = r.c.clone().sub(L.c), t = d.dot(L.u), away = d.addScaledVector(L.u, -t).length();
        if (Math.abs(t) < 40 && away < 4) off.set(r.p, Math.max(off.get(r.p) || 0, away));      // 볼트 구멍(반지름 10)에 붙은 부품은 빼고
      }
      res.push({ name: h.userData.name, parts: [...off].map(([p, d]) => ({ name: p.name, off: Math.round(d * 100) / 100 })) });
    }
    return res;
  };
  const out = { axles: axles(), parts: parts.length, empty: parts.filter((p) => !p.meshes.length).map((p) => p.name), static: check('정지 자세') };
  if (sweep && cfg.poses) {
    const poses = new Function('e', 'D', cfg.poses)(e, D);
    const seen = new Map();
    for (const p of poses) {
      p.set();
      for (const h of check(p.label)) {
        const k = `${h.a}|${h.b}`;
        if (!seen.has(k) || seen.get(k).depth < h.depth) seen.set(k, h);
      }
    }
    e.reset();
    const st = new Set(out.static.map((h) => `${h.a}|${h.b}`));
    out.sweep = [...seen.values()].filter((h) => !st.has(`${h.a}|${h.b}`));
  }
  return out;
}, { cfg, tol, sweep, bolts, noAllow, jp });
await browser.close();
server.close();
if (logs.length) console.error(logs.join('\n'));

const fmt = (h) => `  ${h.a} ↔ ${h.b} (${h.depth} mm${h.label !== '정지 자세' ? ` · ${h.label}` : ''})${process.env.WHY ? '\n      ' + h.why : ''}`;
console.log(`${robot}: 부품 ${result.parts}개 검사 (${bolts ? '볼트 · 너트 · 후크 · 서포트가 다른 묶음에 닿는지' : `볼트 · 너트 제외${noAllow ? ' · 허용 목록 없이' : ''}`}, 접촉 허용 ${tol} mm)`);
if (result.empty.length) console.log(`메시 없는 부품 ${result.empty.length}개: ${result.empty.join(', ')}`);
// 규칙 2.7: 축은 축가이드와 바퀴 구멍의 한가운데에 있어야 한다 (0.15 mm까지 봄. 구멍은 축보다 지름이 0.2 큼)
const crooked = result.axles.flatMap((s) => s.parts.filter((p) => p.off > 0.15).map((p) => `  ${s.name} ↔ ${p.name} (중심이 ${p.off} mm 어긋남)`));
if (result.axles.length) console.log(`축 중심 어긋남 ${crooked.length}곳 (축 ${result.axles.length}개, 축이 지나는 부품 ${result.axles.reduce((t, s) => t + s.parts.length, 0)}개)${crooked.length ? ':\n' + crooked.join('\n') : ''}`);
console.log(`정지 자세 겹침 ${result.static.length}곳${result.static.length ? ':' : ''}`);
result.static.sort((a, b) => b.depth - a.depth).forEach((h) => console.log(fmt(h)));
if (result.sweep) {
  console.log(`동작 중 겹침 ${result.sweep.length}곳${result.sweep.length ? ':' : ''}`);
  result.sweep.sort((a, b) => b.depth - a.depth).forEach((h) => console.log(fmt(h)));
}
process.exit(result.static.length || result.sweep?.length || crooked.length ? 1 : 0);
