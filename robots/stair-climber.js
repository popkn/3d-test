import * as THREE from 'three';
import { buildStairClimber, EXPLODE } from '../src/stair-climber/assemble.js';
import DATA, { SHEETS } from '../src/stair-climber/assembly.js';
import { LIFTS, lift, SERVO, STAIRS, START, STEPS } from '../src/stair-climber/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'stair-climber', name: '계단 오르는 로봇', mods: 6 };

const DRIVE_SPEED = 45;     // 바퀴로 가는 빠르기 (mm/s). 바퀴가 1분에 17바퀴쯤 돈다
const SERVO_SPEED = 70;     // 승강 서보의 빠르기 (°/s)
const SWAP_TIME = 1.4;      // 배터리를 옮겨 다는 시간 (초)
const SCRUB_SPEED = 3;      // 차례 막대를 끌 때 따라가는 빠르기 (동작/초)
const TEST_RATE = 0.2;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)
const ALL_RATE = 0.03;      // 마지막 "오르기" 시험은 두 칸을 다 올라 더 천천히
const LAST = STEPS.length, PER = LAST / STAIRS.tops.length;     // 동작 수, 한 칸의 동작 수
const TRIAL = 45;           // 바퀴 시험에서 가는 거리 (mm)

// 다음 동작 단추에 쓰는 이름
const NAMES = { drive: '앞으로', frontUp: '앞바퀴 들기', bodyUp: '몸 올리기', rearUp: '뒷바퀴 들기', rearDown: '뒷바퀴 내리기' };
// 배터리 자리마다 미는 바퀴에 실리는 무게: 앞바퀴를 들고 갈 때 뒷바퀴, 뒷바퀴를 들고 갈 때 앞바퀴 (도면의 계산값)
const LOAD = { front: '24% · 27%', back: '34% · 14%' };

const F_MAX = SERVO.front.up - SERVO.front.down, R_MAX = SERVO.rear.up - SERVO.rear.flat;      // 평지에서 바퀴를 드는 서보 각 (°)
const FLAT = lift('F', SERVO.front.down).w;
const frontMm = (f) => lift('F', f).w - FLAT, rearMm = (r) => lift('R', r).w - FLAT;           // 평지로 설 때보다 바퀴가 올라간 높이
const mm = (x) => `${Math.round(x) || 0} mm`;

// 동작마다 걸리는 시간 (초): 가는 거리 또는 서보가 도는 각에서
const TIME = STEPS.map((s, i) => {
  const a = STEPS[i - 1] || { x: START, f: SERVO.front.down, r: SERVO.rear.flat };
  return Math.max(0.6, Math.abs(s.x - a.x) / DRIVE_SPEED, Math.abs(s.f - a.f) / SERVO_SPEED, Math.abs(s.r - a.r) / SERVO_SPEED);
});
// 동작의 처음과 끝에서 느려진다 (k = 동작 안의 자리 0 ~ 1)
const pace = (k) => Math.min(1.2, 0.12 + 7 * Math.min(k, 1 - k));

// 천천히 멈추며 목표로 간다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildStairClimber(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]).sort();
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-1, 0.5, -0.5], fit: 1.42, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞바퀴 모터', match: /^앞바퀴 모터 왼 M1/ },
      { port: 'M2', label: '오른쪽 앞바퀴 모터', match: /^앞바퀴 모터 오른 M2/ },
      { port: 'M3', label: '왼쪽 뒷바퀴 모터', match: /^뒤바퀴 모터 왼 M3/ },
      { port: 'M4', label: '오른쪽 뒷바퀴 모터', match: /^뒤바퀴 모터 오른 M4/ },
      { port: 'OUT1', label: '앞 승강 서보', match: /^앞 승강 서보 1 OUT1/ },
      { port: 'OUT2', label: '뒤 승강 서보', match: /^뒤 승강 서보 2 OUT2/ },
      { port: 'IN1', label: '앞 적외선 센서 (턱이 왔는지)', match: /^앞 적외선 센서 IN1/ },
      { port: 'IN2', label: '배 밑 적외선 센서 (윗단에 올라왔는지)', match: /^배 밑 적외선 센서 IN2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스 \(/ },
      { port: '전원', label: '왼쪽 배터리케이스 → CPU 전원', match: /^배터리 왼 \(/ },
      { port: '전원', label: '오른쪽 배터리케이스 → CPU 전원', match: /^배터리 오른 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'front', afterHolder: last('01'), focusPt: new V3(0, LIFTS.F.P[1], -60),
        name: '★ 앞 승강 시험: 서보 1이 나란한 두 팔로 앞바퀴를 들어 올린다', short: '01 · ★ 앞 승강 시험',
      },
      {
        id: 'rear', afterHolder: last('02'), focusPt: new V3(0, LIFTS.R.P[1], 60),
        name: '★ 뒤 승강 시험: 서보 2가 뒷바퀴를 들어 올린다', short: '02 · ★ 뒤 승강 시험',
      },
      {
        id: 'drive', afterHolder: last('04'), focusPt: new V3(0, 60, 0),
        name: '★ 바퀴 시험: 모터 네 개가 바퀴를 돌려 앞으로 갔다가 돌아온다', short: '04 · ★ 바퀴 시험',
      },
      {
        id: 'all', afterHolder: last('06'), focusPt: new V3(0, 60, -(STEPS[LAST - 1].x - START) / 2),
        name: '★ 오르기 시험: 한 쌍씩 바퀴를 들어 계단 두 칸을 오른다', short: '06 · ★ 오르기 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing === id && !id) return;
      testing = id;
      const swing = Math.sin(Math.PI * phase) ** 2;     // 갔다가 제자리로
      e.setClimb(id === 'all' ? climbAt(phase) : 0);
      if (id === 'front') e.setFront(SERVO.front.down + F_MAX * swing);
      if (id === 'rear') e.setRear(SERVO.rear.flat + R_MAX * swing);
      if (id === 'drive') e.setX(START + TRIAL * swing);
    },
  });
  // 기능 조작은 로봇을 따라가며 보여 준다 (stairFn). 그래서 구도는 로봇과 바로 앞 계단에 맞춘다
  ad.full.copy(new THREE.Box3(new V3(-118, -130, -230), new V3(118, 170, 170)));
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing === 'all' ? ALL_RATE : testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = stairFn(e);
  return ad;
}

// 시험 시간(0 ~ 1)을 동작마다 걸리는 시간대로 나눈 차례 p
function climbAt(phase) {
  let t = phase * TIME.reduce((a, b) => a + b, 0);
  for (let i = 0; i < LAST; i++) {
    if (t < TIME[i]) { const k = t / TIME[i]; return i + k * k * (3 - 2 * k); }
    t -= TIME[i];
  }
  return LAST;
}

// 기능 조작: 펼침 = 한 칸 오르기 · 다음 동작 · 승강 · 배터리 자리 실험, 접힘 = 조절바
function stairFn(e) {
  const zero = { step: 0, high: 0, front: 0, rear: 0 };       // step 차례 · high 몸이 올라간 높이 (mm) · front, rear 평지에서 든 서보 각 (°)
  const v = { ...zero, battery: 'front' };
  const live = { ...zero };                                   // 지금 값
  const shown = { ...zero };                                  // 조절바에 보이는 값
  const want = { step: 0, front: 0, rear: 0 };
  let scrub = false;                                          // 차례 막대로 끄는 중
  let battery = 'front', swap = -1;                           // battery: 지금 달린 자리 · swap: 옮기는 중이면 지난 시간
  let on = false, lit = false;
  const count = {}, packs = [...e.extra];                     // 옮겨 다는 배터리와 기둥, 볼트
  for (const a of DATA) {
    const i = count[a.s] = (count[a.s] ?? -1) + 1;
    if (a.swap) packs.push(e.order[a.s][i]);
  }
  function light(x) {
    if (lit === x) return;
    lit = x;
    for (const h of packs) setHighlight(h, x);
  }
  // 네 바퀴로 평평하게 서 있는 차례인지 (칸마다 처음과 첫 동작). 바퀴는 이때만 따로 든다
  const level = (p) => p >= LAST || p % PER <= 1;
  const settle = (p) => (level(p) ? p : Math.ceil(p / PER) * PER);
  function raise(k, x) {
    want[k] = x;
    if (x > 0) { scrub = false; want.step = settle(want.step); }      // 오르는 중이면 그 칸을 마저 오른 다음에 든다
  }
  const go = (p) => { scrub = false; want.front = want.rear = 0; want.step = Math.min(LAST, p); };
  const at = () => Math.round(want.step * 1000) / 1000;

  // 지금 값대로 놓는다. 로봇이 앞으로 간 만큼 전체를 뒤로 밀어 화면이 로봇을 따라가는 것처럼 보이게 한다
  function place() {
    e.setClimb(live.step);
    if (live.front) e.setFront(SERVO.front.down + live.front);
    if (live.rear) e.setRear(SERVO.rear.flat + live.rear);
    const now = e.get();
    e.root.position.z = now.x - START;
    live.high = Math.max(0, now.height - high0);
    Object.assign(shown, live);                               // 오르는 동안에는 막대가 실제로 든 높이를 보여 준다
    if (!live.front) shown.front = Math.max(0, now.f - SERVO.front.down);
    if (!live.rear) shown.rear = Math.max(0, now.r - SERVO.rear.flat);
    Object.assign(v, shown);
  }
  const high0 = e.get().height;

  return {
    title: '',
    get items() {
      const p = at(), top = p >= LAST;
      return [
        { type: 'actions', items: [
          top ? { id: 'home', label: '처음으로', hot: true } : { id: 'climb', label: '한 칸 오르기', hot: true },
          top ? { id: 'climb', label: '다시 오르기' } : { id: 'home', label: '처음으로' },
        ] },
        { type: 'actions', items: [{ id: 'next', label: `다음 동작: ${NAMES[STEPS[top ? 0 : Math.floor(p)].id]}` }] },
        { type: 'actions', items: [
          { id: 'liftF', label: want.front > F_MAX / 2 ? '앞 승강 내리기' : '앞 승강 올리기' },
          { id: 'liftR', label: want.rear > R_MAX / 2 ? '뒤 승강 내리기' : '뒤 승강 올리기' },
        ] },
        { type: 'seg', id: 'battery', label: `배터리 자리 (미는 바퀴에 실리는 무게 ${LOAD[v.battery]})`, wide: true, options: [['front', '앞'], ['back', '가운데']] },
        { type: 'bar', id: 'step', label: '차례', col: 'ca', min: 0, max: LAST, step: 0.1, fmt: (x) => `${Math.min(LAST, Math.ceil(x - 0.001))} / ${LAST}` },
        { type: 'bar', id: 'high', label: '몸 높이', col: 'cb', min: 0, max: STAIRS.tops[STAIRS.tops.length - 1] + 2, step: 1, fmt: mm },
        { type: 'bar', id: 'front', label: '앞바퀴 들기', col: 'ca', min: 0, max: F_MAX, step: 1, fmt: (x) => mm(frontMm(SERVO.front.down + x)) },
        { type: 'bar', id: 'rear', label: '뒷바퀴 들기', col: 'cb', min: 0, max: R_MAX, step: 1, fmt: (x) => mm(rearMm(SERVO.rear.flat + x)) },
      ];
    },
    v,
    set(id, x) {
      if (id === 'high') return;                              // 보여 주기만 한다
      if (id === 'step') { scrub = true; want.front = want.rear = 0; want.step = x; return; }
      if (id === 'front' || id === 'rear') { raise(id, x); return; }
      if (id === 'liftF') raise('front', want.front > F_MAX / 2 ? 0 : F_MAX);
      if (id === 'liftR') raise('rear', want.rear > R_MAX / 2 ? 0 : R_MAX);
      if (id === 'home' || (at() >= LAST && (id === 'climb' || id === 'next'))) {     // 로봇을 계단 앞에 다시 놓는다
        go(0);
        live.step = live.front = live.rear = 0;
        on = false;
      }
      if (id === 'climb') go((Math.floor(at() / PER) + 1) * PER);
      if (id === 'next') go(Math.floor(at()) + 1);
      if (id === 'battery') v.battery = x;
      return 'rebuild';
    },
    update(dt) {
      let moved = !on;
      on = true;
      if (battery !== v.battery || swap >= 0) {               // 배터리를 옮기는 동안에는 멈춰 선다
        if (swap < 0) swap = 0;
        light(true);
        swap += dt;
        if (swap > SWAP_TIME / 2 && battery !== v.battery) { battery = v.battery; e.setBattery(battery); }
        if (swap > SWAP_TIME) { swap = -1; light(false); }
        moved = true;
      } else if (live.step !== want.step) {
        for (const k of ['front', 'rear']) live[k] = approach(live[k], 0, SERVO_SPEED, dt);     // 들고 있던 바퀴부터 내린다
        if (!live.front && !live.rear) {
          const d = want.step - live.step;
          if (scrub || d < 0) live.step += Math.sign(d) * Math.min(Math.abs(d), SCRUB_SPEED * dt);
          else {
            const i = Math.min(LAST - 1, Math.floor(live.step + 1e-6)), k = Math.max(0, live.step - i);
            live.step = Math.min(want.step, i + 1, live.step + (pace(k) / TIME[i]) * dt);
          }
        }
        moved = true;
      } else {
        for (const k of ['front', 'rear']) {
          if (live[k] === want[k]) continue;
          live[k] = approach(live[k], want[k], SERVO_SPEED, dt);
          moved = true;
        }
      }
      if (moved) place();
      return moved;
    },
    live: shown,
    stats: () => {
      const now = e.get();
      return [
        ['차례', `${live.step.toFixed(1)} / ${LAST}`],
        ['몸', mm(live.high)],
        ['앞바퀴', mm(frontMm(now.f))],
        ['뒷바퀴', mm(rearMm(now.r))],
      ];
    },
    busy: () => swap >= 0 || battery !== v.battery || ['step', 'front', 'rear'].some((k) => live[k] !== want[k]),
    exit() {
      light(false);
      Object.assign(v, zero, { battery: 'front' });
      Object.assign(live, zero);
      Object.assign(shown, zero);
      want.step = want.front = want.rear = 0;
      battery = 'front';
      swap = -1;
      scrub = on = false;
      e.root.position.z = 0;
      e.reset();
    },
  };
}
