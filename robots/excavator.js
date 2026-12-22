import * as THREE from 'three';
import { buildExcavator, EXPLODE, ARM, BUCKET } from '../src/excavator/assemble.js';
import { SHEETS, TRACK } from '../src/excavator/assembly.js';
import { SCENES } from '../src/excavator/linkage.js';
import { setHighlight } from '../src/assembly/render.js';
import { detailAdapter, partBounds, V3 } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'excavator', name: '굴착기 로봇', mods: 7 };

const DEG = Math.PI / 180;
// 궤도: DC 모터 130 rpm의 70%, 1초에 걸쳐 출발 · 정지
const TRACK_SPEED = 0.7 * 130 / 60 * Math.PI * 2 * TRACK.r;   // mm/s
// 서보는 초당 360°까지 돌 수 있지만, 지레가 움직이는 모습이 보이게 천천히 돌린다
const ARM_SPEED = 45;       // °/s
const BUCKET_SPEED = 100;   // °/s
const HOLD = 0.4;           // 동작 사이에 멈추는 시간 (초)
const TEST_RATE = 0.3;      // 조립 중 움직임 시험 단계의 재생 속도 (단계/초)

// 지레 계산 (excavator/BLUEPRINT.md 3장과 같은 식): 팔과 버킷이 수평일 때, 추는 버킷 축에서 45 mm 앞, 마찰 제외
const SERVO_MAX = 4000;     // g·cm
const LOAD_AHEAD = 45;      // mm
const LOADS = [0, 50, 100, 150];                               // 추 무게 (g)
const lever = (short) => TRACK.lever[short ? 1 : 0];           // [긴 팔, 짧은 팔]
const forcePct = (short, grams) => (lever(short).own + grams * (lever(short).L + LOAD_AHEAD) / 10) / SERVO_MAX * 100;

// target 쪽으로 speed(°/s) 안에서 움직이고, 가까워지면 부드럽게 멈춘다
function approach(now, target, speed, dt) {
  const d = target - now, a = Math.abs(d);
  const s = Math.min(a, Math.min(speed, a * 8 + 4) * dt);
  return a - s < 0.01 ? target : now + Math.sign(d) * s;
}

export async function makeAdapter(ctx) {
  const e = await buildExcavator(loadPart, ctx.onProgress, { merge: true });
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const last = (k) => e.order[k][e.order[k].length - 1];
  let testing = null;
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [0.95, 0.5, -0.8], fit: 1.5, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 궤도 모터', match: /^왼 구동 모터 \(/ },
      { port: 'M2', label: '오른쪽 궤도 모터', match: /^오른 구동 모터 \(/ },
      { port: 'OUT1', label: '팔 서보', match: /^팔 서보 OUT1/ },
      { port: 'OUT2', label: '버킷 서보', match: /^버킷 서보 OUT2/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스/ },
      { port: '전원', label: '배터리케이스 → CPU 전원', match: /^배터리케이스 \(/ },
    ],
    // 움직이는 부분을 다 조립한 바로 다음에 한 번 움직여 본다 (규칙 10.6)
    extraSteps: [
      {
        id: 'tracks', afterHolder: last('02'), focusPt: new V3(TRACK.x, TRACK.yc, 0),
        name: '★ 궤도 시험: 뒤 모터가 톱니 휠을 돌리면 궤도가 따라 돈다', short: '02 · ★ 궤도 시험',
      },
      {
        id: 'arm', afterHolder: last('04'), focusPt: new V3(...TRACK.arm.pivot),
        name: '★ 지레 시험: 팔 서보 축이 받침점이고, 팔 끝의 버킷을 들어 올린다', short: '04 · ★ 지레 시험',
      },
    ],
    onTestStep(ts, phase) {
      const id = ts ? ts.testId : null;
      if (testing !== id) { e.setTracks(0, 0); e.setArm(ARM.rest); e.setBucket(BUCKET.rest); }
      testing = id;
      const k = Math.sin(Math.PI * phase) ** 2;       // 갔다가 제자리로
      if (id === 'tracks') e.setTracks(120 * k, 120 * k);
      if (id === 'arm') { e.setArm(ARM.max * k); e.setBucket(60 * k); }
    },
  });
  // 첫 구도에 가장 낮은 팔과 가장 높은 팔까지 들어오게 한다
  for (const deg of [ARM.min, ARM.max]) {
    e.setArm(deg);
    ad.full.union(partBounds(e.root));
  }
  e.reset();
  const { rate, getManual } = ad;
  Object.defineProperty(ad, 'rate', { get: () => (testing ? TEST_RATE : rate) });
  ad.getManual = () => { testing = null; e.reset(); return getManual(); };
  ad.fn = excavatorFn(e);
  return ad;
}

// ── 추: 버킷 안에서 미끄러지고, 버킷을 기울이면 앞 끝을 넘어 떨어지는 쇠 정육면체 ──
// 버킷 좌표: 원점 = 버킷 서보 축, v = 앞, w = 위. 바닥은 v 49까지 평평하고 그 앞은 위로 굽는다 (grab 모델 치수)
const FLOOR = { w: -57, wall: 2.4, back: 9, flat: 49, rv: 36, rw: 34, x: -38 };
const STEEL = 0.00785;      // g/mm³
const GRAVITY = 4000;       // mm/s² (떨어지는 모습이 보이게 실제보다 느리게)
const FRICTION = Math.tan(20 * DEG);
const SPILL = 60;           // 굽은 앞 끝을 이 각도(°)만큼 올라가면 넘어간다

function createLoad(e) {
  const cube = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: 0xf5b301, metalness: 0.35, roughness: 0.45 }));
  cube.castShadow = cube.receiveShadow = true;
  cube.userData.noBounds = true;
  cube.visible = false;
  e.root.add(cube);
  const vel = new THREE.Vector3(), prev = new THREE.Vector3(), flat = new THREE.Quaternion();
  const curve = Math.PI / 2 * (FLOOR.rv + FLOOR.rw) / 2;    // 굽은 부분의 길이 (근사)
  let state = 'none', size = 0, q = 0, speed = 0, t = 0;

  // 바닥을 따라 q(mm)만큼 간 자리에 놓는다. 돌려주는 값 = 그 자리 바닥이 버킷에 대해 들린 각(rad)
  function place() {
    const a = Math.max(0, q - FLOOR.flat) / curve * Math.PI / 2;
    const slope = Math.atan2(FLOOR.rw * Math.sin(a), FLOOR.rv * Math.cos(a));
    const off = FLOOR.wall + size / 2 + Math.min(1, a * 4) * size * size / (8 * FLOOR.rw);   // 굽은 면에서는 모서리가 닿아 조금 뜬다
    const v = (q > FLOOR.flat ? FLOOR.flat + FLOOR.rv * Math.sin(a) : q) - Math.sin(slope) * off;
    const w = FLOOR.w + FLOOR.rw * (1 - Math.cos(a)) + Math.cos(slope) * off;
    cube.position.set(FLOOR.x, w, -v);
    cube.rotation.set(slope, 0, 0);
    return slope;
  }
  return {
    get inBucket() { return state === 'bucket'; },
    get busy() { return state === 'fall' || state === 'ground'; },
    put(grams) {
      size = Math.cbrt(grams / STEEL);
      cube.scale.setScalar(size);
      cube.userData.name = `추 ${grams} g`;
      e.pivots.bucket.add(cube);
      q = FLOOR.flat - size / 2;
      speed = 0;
      place();
      cube.visible = true;
      state = 'bucket';
    },
    remove() { cube.visible = false; state = 'none'; },
    // 움직였으면 true
    update(dt) {
      if (state === 'bucket') {
        const slope = place();
        const tilt = -(e.getBeta() * DEG + slope);                      // + = 앞으로 내리막
        const spilling = slope > SPILL * DEG;
        const pull = GRAVITY * Math.sin(tilt), hold = GRAVITY * Math.cos(tilt) * FRICTION;
        if (spilling) speed = Math.max(speed, 180);
        else if (speed === 0) speed = Math.abs(pull) > hold ? Math.sign(pull) * 1e-3 : 0;
        else {
          const s = speed + (pull - Math.sign(speed) * hold) * dt;
          speed = Math.sign(s) !== Math.sign(speed) ? 0 : Math.max(-250, Math.min(250, s));
        }
        if (speed === 0) return false;
        cube.getWorldPosition(prev);
        q += speed * dt;
        const back = FLOOR.back + FLOOR.wall + size / 2;
        if (q <= back) { q = back; speed = 0; }
        place();
        if (q >= FLOOR.flat + curve) {
          e.root.attach(cube);
          vel.copy(cube.position).sub(prev).divideScalar(Math.max(dt, 1e-3)).clampLength(0, 250);
          state = 'fall';
        }
        return true;
      }
      if (state === 'fall') {
        vel.y -= GRAVITY * dt;
        cube.position.addScaledVector(vel, dt);
        cube.quaternion.slerp(flat, Math.min(1, dt * 12));
        if (cube.position.y <= size / 2) { cube.position.y = size / 2; cube.quaternion.identity(); state = 'ground'; t = 0; }
        return true;
      }
      if (state === 'ground') {                                          // 잠시 두었다가 치운다
        t += dt;
        if (t < 1.2) return false;
        const k = 1 - (t - 1.2) / 0.3;
        if (k <= 0) this.remove();
        else { cube.scale.setScalar(size * k); cube.position.y = size * k / 2; }
        return true;
      }
      return false;
    },
  };
}

// 기능 조작: 펼침 = 추 고르기 · 동작 버튼 · 접힘 = 조절바
// 지레 실험: 같은 추를 긴 팔(125 mm)과 짧은 팔(105 mm)로 들어 본다. 모터 힘이 모자라면 팔이 멈춘다
function excavatorFn(e) {
  const load = createLoad(e);
  const armPlate = e.items.find((it) => it.a.id === 'frame-m16-pcb').h;
  const v = { load: '0', short: false, roll: false, arm: ARM.rest, bucket: BUCKET.rest };
  const live = { arm: ARM.rest, bucket: BUCKET.rest };
  let steps = [], held = 0, dist = 0, speed = 0;
  const low = () => (v.short ? ARM.expMin : ARM.min);
  const grams = () => Number(v.load);

  // 동작 = 자세를 차례로 지나는 단계 { theta: 팔 각, beta: 버킷 절대각, done: 도착해서 할 일 }
  const scoop = () => [
    { theta: 0, beta: SCENES.퍼담기.beta },
    { theta: v.short ? ARM.expMin : SCENES.퍼담기.theta, beta: SCENES.퍼담기.beta, done: () => { if (grams()) load.put(grams()); } },
  ];
  const lift = () => [
    ...(grams() && !load.inBucket ? scoop() : []),
    { theta: null, beta: SCENES.담아올리기.beta },                       // 먼저 말아서 담고, 그다음에 올린다
    { ...SCENES.담아올리기 },
  ];
  const dump = () => [{ theta: SCENES.쏟기.theta, beta: null }, { ...SCENES.쏟기 }];
  // 팔 길이 바꾸기: 버킷을 비우고 팔을 수평으로 둔 다음 두 칸 옮겨 꽂는다
  const swap = () => (v.short === e.getExperiment() ? [] : [
    { theta: 0, beta: 0, done: () => { e.setExperiment(v.short); setHighlight(armPlate, true); } },
    { theta: 0, beta: 0, done: () => setHighlight(armPlate, false) },
  ]);
  function run(list) {
    setHighlight(armPlate, false);
    const change = swap();
    if (change.length) load.remove();
    steps = [...change, ...list];
    held = 0;
  }
  function note() {
    const g = grams(), arm = v.short ? '짧은 팔' : '긴 팔', p = Math.round(forcePct(v.short, g));
    if (!g) return `지레: 모터 축이 받침점이에요. 짐이 받침점에서 멀수록 힘이 더 들어요. 추를 고르고 ${v.short ? '긴 팔' : '짧은 팔'}과 비교해 보세요.`;
    const say = p > 100 ? '못 들어요. 짧은 팔로 바꿔 보세요!' : p > 60 ? '들지만 힘들어요.' : '가볍게 들어요.';
    return `${arm}(${lever(v.short).L} mm)로 ${g} g: 모터 힘의 ${p}%가 필요해서 ${say} (마찰을 뺀 계산값)`;
  }

  return {
    title: '',
    get items() {
      return [
        { type: 'seg', id: 'load', label: '버킷에 담는 추', wide: true, options: LOADS.map((g) => [String(g), g ? `${g} g` : '없음']) },
        { type: 'actions', items: [{ id: 'scoop', label: '퍼 담기' }, { id: 'lift', label: '들어 올리기', hot: true }, { id: 'dump', label: '쏟기' }] },
        { type: 'toggles', items: [{ id: 'short', label: '짧은 팔로 바꾸기' }, { id: 'roll', label: '궤도 굴리기' }] },
        { type: 'note', text: note() },
        { type: 'bar', id: 'arm', label: '팔', col: 'ca', min: low(), max: ARM.max, step: 1, fmt: (x) => `${Math.round(x)}°` },
        { type: 'bar', id: 'bucket', label: '버킷', col: 'cb', min: BUCKET.min, max: BUCKET.max, step: 1, fmt: (x) => `${Math.round(x)}°` },
      ];
    },
    v,
    set(id, x) {
      if (id === 'load') { v.load = x; load.remove(); run(scoop()); return 'rebuild'; }
      if (id === 'scoop') { load.remove(); run(scoop()); return; }
      if (id === 'lift') { run(lift()); return; }
      if (id === 'dump') { run(dump()); return; }
      if (id === 'roll') { v.roll = !!x; return; }
      if (id === 'short') {
        v.short = !!x;
        v.arm = ARM.rest; v.bucket = BUCKET.rest;
        run(grams() ? scoop() : []);
        return 'rebuild';                              // 팔 조절바의 범위와 설명이 바뀐다
      }
      if (id === 'arm' || id === 'bucket') {
        if (steps.length) { v.arm = live.arm; v.bucket = live.bucket; }   // 하던 동작을 그 자리에서 멈춘다
        v[id] = x;
        run([]);
      }
    },
    update(dt) {
      let moved = false;
      const step = steps[0];
      if (step) {
        step.theta ??= live.arm;
        step.beta ??= e.getBeta();
        v.arm = step.theta;
        v.bucket = Math.max(BUCKET.min, Math.min(BUCKET.max, step.beta - step.theta));
      }
      // 모터 힘이 모자라면 팔 무게와 추를 버틸 수 있는 각까지만 올라간다
      let theta = v.arm, slow = 1;
      if (load.inBucket) {
        const p = forcePct(e.getExperiment(), grams()) / 100;
        if (p > 1) theta = Math.min(theta, -Math.acos(1 / p) / DEG);
        slow = Math.max(0.4, 1.2 - p * 0.7);           // 무거울수록 천천히
      }
      const before = live.bucket;
      if (live.arm !== theta) {
        live.arm = e.setArm(approach(live.arm, theta, ARM_SPEED * slow, dt));
        moved = true;
      }
      // 버킷: 동작 중에는 땅에 대한 각도를 맞추고, 조절바로는 팔에 대한 각도를 맞춘다. 추가 있으면 뒤로 넘기지 않는다
      let rel = step ? step.beta - live.arm : v.bucket;
      if (load.inBucket) rel = Math.min(rel, 90 - live.arm);
      rel = Math.max(e.minRel(live.arm), Math.min(BUCKET.max, rel));
      live.bucket = e.setBucket(approach(live.bucket, rel, BUCKET_SPEED, dt));
      if (live.bucket !== before) moved = true;

      if (step && live.arm === theta && Math.abs(live.bucket - rel) < 0.01) {
        held += dt;
        if (held > HOLD) { held = 0; steps.shift(); step.done?.(); moved = true; }
      }
      if (load.update(dt)) moved = true;

      const want = v.roll ? TRACK_SPEED : 0;
      if (speed !== want) speed += Math.sign(want - speed) * Math.min(Math.abs(want - speed), TRACK_SPEED * dt);
      if (speed > 0) {
        dist += speed * dt;
        e.setTracks(dist, dist);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['팔', `${Math.round(live.arm)}°`],
      ['버킷', `${Math.round(e.getBeta())}°`],
      ['모터 힘', `${Math.round(forcePct(e.getExperiment(), load.inBucket ? grams() : 0))}%`],
      ['궤도', `${(speed / 1000).toFixed(2)} m/s`],
    ],
    busy: () => steps.length > 0 || speed > 0 || load.busy,
    exit() {
      Object.assign(v, { load: '0', short: false, roll: false, arm: ARM.rest, bucket: BUCKET.rest });
      Object.assign(live, { arm: ARM.rest, bucket: BUCKET.rest });
      steps = [];
      held = dist = speed = 0;
      load.remove();
      setHighlight(armPlate, false);
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
