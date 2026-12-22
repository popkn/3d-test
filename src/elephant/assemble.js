import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import { TRUNK_DEFAULTS, EAR_DEFAULTS, createTrunkSolver, solveEar } from './linkage.js';

// 코끼리 로봇 조립 (도면: tools/elephant_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 모두 기본 자세 기준
// - 움직이는 묶음: 바퀴 4개, 코 3마디(trunk1 ~ 3) · 코 로드 2개(bar1 · bar2), 귀 서보 크랭크(crank) ·
//   귀 2개(earR · earL) · 귀 로드 2개(ebarR · ebarL), 꼬리(tail, 손으로만 움직임)
// - 코: 서보 1개가 1번 마디를 돌리면 로드 두 개가 2 · 3번 마디를 따라 접는다 (각은 앞 수평 0°, 위 +)
// - 실험 모드: 2번 로드의 앞 끝을 C에서 Cexp로 옮겨 끼운 상태
// - 경첩(hinge-3x3)은 bend(°)만큼 접고, bendBy가 있으면 그 관절을 따라 접힌다
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const TRK = { ...TRUNK_DEFAULTS, ...TRACK.trunk };
const EAR = { ...EAR_DEFAULTS, ...TRACK.ear };
export const TRUNK = { rest: TRK.restDeg[0], min: TRK.minDeg, max: TRK.maxDeg, expMin: TRK.expMinDeg };
export const EARS = { rest: EAR.restDeg, min: EAR.minDeg, max: EAR.maxDeg };
export const TAIL = { rest: 0, min: -20, max: 20 };

// 분해 보기: 도면 번호별로 밀어낼 방향 (mm). 여기 없는 번호는 그 도면이 로봇 중심에서 벗어난 쪽으로 자동
export const EXPLODE = TRACK.explode || {};

function autoExplode() {
  const all = new THREE.Vector3(), sum = {}, v = new THREE.Vector3();
  for (const a of ASSEMBLY) {
    v.set(...(a.c || a.o));
    all.add(v);
    const s = sum[a.s] ??= { p: new THREE.Vector3(), n: 0 };
    s.p.add(v); s.n++;
  }
  all.divideScalar(ASSEMBLY.length);
  return Object.fromEntries(Object.entries(sum).map(([k, s]) => [k, s.p.divideScalar(s.n).sub(all).multiplyScalar(0.5).toArray()]));
}

function hideDemo(obj) {
  obj.traverse((o) => { if (o !== obj && o.userData?.noBounds) o.visible = false; });
}

function setBasisQuat(q, xdir, up) {
  const X = new THREE.Vector3(...xdir).normalize();
  const Y = new THREE.Vector3(...up).normalize();
  const Z = new THREE.Vector3().crossVectors(X, Y).normalize();
  q.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Y, Z));
}

function buildStatic(a, mods, shared) {
  const key = `${a.id}|${a.length || ''}`;
  if (!shared.has(key)) {
    const model = mods[a.id].build();
    hideDemo(model.object3d);
    if (a.length && model.handles?.setLength) model.handles.setLength(a.length);
    shared.set(key, mergeStatic(model.object3d));
  }
  return shared.get(key).clone();
}

function placePart(a, mods, shared) {
  const ud = {
    name: a.n, id: a.id, sheet: a.s,
    fastener: !!a.fastener || FASTENER_IDS.has(a.id),
    up: a.up ? [...a.up] : null,
    expDir: a.exp ? [...a.exp] : null,
  };
  if (!a.o) {
    const h = makeHolder(a, mods);
    h.userData = { ...h.userData, ...ud };
    return { holder: h, handles: null };
  }
  let model;
  if (shared && STATIC_IDS.has(a.id)) {
    model = { object3d: buildStatic(a, mods, shared) };
  } else {
    model = mods[a.id].build();
    hideDemo(model.object3d);
    if (a.id === 'support-spacer' && a.length && model.handles?.setLength) model.handles.setLength(a.length);
  }
  const holder = new THREE.Group();
  holder.userData = ud;
  holder.add(model.object3d);
  if (a.xdir && a.up) setBasisQuat(holder.quaternion, a.xdir, a.up);
  else if (a.up) holder.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(...a.up).normalize());
  holder.position.set(...a.o);
  return { holder, handles: model.handles || null };
}

export async function buildElephant(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 코 · 귀의 기본 자세 (배치 기준). 여기서부터 달라진 만큼만 돌린다
  const solveTrunk = createTrunkSolver(TRK);
  const trunkRest = solveTrunk(TRK.restDeg[0], false);
  const earRest = solveEar(EAR.restDeg, EAR);
  const restOpen = EAR.restOpen || [earRest.b.R, earRest.b.L];

  // 코 평면 (f, v) → 세계 위치
  const O = TRK.pivot;
  const trunkWorld = (g, p) => g.position.set(O[0], O[1] + p[1], O[2] - p[0]);
  const dirX = (from, to) => Math.atan2(to[1] - from[1], to[0] - from[0]);    // 코 평면 방향 (+ = 세계 X축 회전)
  const dirY = (from, to) => Math.atan2(to[0] - from[0], to[1] - from[1]);    // XZ 방향 (+ = 세계 Y축 회전)
  const turn = (now, rest) => Math.atan2(Math.sin(now - rest), Math.cos(now - rest));

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  for (const [k, pos] of Object.entries(TRACK.wheels)) {
    const g = pivot(k); g.position.set(...pos); g.userData.side = Math.sign(pos[0]);
  }
  trunkWorld(pivot('trunk1'), [0, 0]);
  trunkWorld(pivot('trunk2'), trunkRest.P2);
  trunkWorld(pivot('trunk3'), trunkRest.P3);
  trunkWorld(pivot('bar1'), trunkRest.A);
  trunkWorld(pivot('bar2'), trunkRest.C);
  const crankY = EAR.crank[1];
  pivot('crank').position.set(...EAR.crank);
  pivot('earR').position.set(...EAR.hinge);
  pivot('earL').position.set(-EAR.hinge[0], EAR.hinge[1], EAR.hinge[2]);
  pivot('ebarR').position.set(earRest.H.R[0], crankY, earRest.H.R[1]);
  pivot('ebarL').position.set(earRest.H.L[0], crankY, earRest.H.L[1]);
  pivot('tail').position.set(...TRACK.tail.pivot);

  const driveHubs = [], hinges = [];
  let trunkServo = null, earServo = null;

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'dc-motor-130-rs' && handles?.hubs?.[0]?.hub?.userData?.spin) {
      driveHubs.push({ spin: handles.hubs[0].hub.userData.spin, side: Math.sign(a.o[0]) });
    }
    if (a.id === 'servo-digital') {
      const spin = (handles?.hub || handles?.hubs?.[0]?.hub)?.userData?.spin;
      // 서보 축(모델 +Y)이 향한 쪽: 좌우면 코 서보, 위아래면 귀 서보
      const axis = new THREE.Vector3(0, 1, 0).applyQuaternion(h.quaternion);
      if (spin && Math.abs(axis.x) > 0.9) trunkServo = { spin, sign: Math.sign(axis.x) };
      else if (spin && Math.abs(axis.y) > 0.9) earServo = { spin, sign: Math.sign(axis.y) };
    }
    if (handles?.pivot && a.bend !== undefined) {
      // 경첩 축(모델 +Z)이 세계 −X면 꼬리를 따라 접는 방향이 반대
      const axis = new THREE.Vector3(0, 0, 1).applyQuaternion(h.quaternion);
      hinges.push({ pivot: handles.pivot, bend: a.bend, by: a.bendBy, sign: axis.x < -0.5 ? -1 : 1 });
      handles.pivot.rotation.z = a.bend * DEG;
    }
    (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(parent.position);
    }
    parent.add(h);
    items.push({ h, a, parent, p0: h.position.clone(), q0: h.quaternion.clone() });
  }

  const sheetOff = { ...autoExplode(), ...EXPLODE };
  for (const it of items) {
    const { a } = it;
    const expW = new THREE.Vector3(...(sheetOff[a.s] || [0, 0, 0]));
    if (a.exp) {
      if (a.fastener) {
        const dir = new THREE.Vector3(...a.exp).normalize();
        const proj = expW.dot(dir);
        if (proj < 0) expW.addScaledVector(dir, -proj);
        expW.addScaledVector(dir, 30);
      } else {
        expW.add(new THREE.Vector3(...a.exp));
      }
    }
    const isThread = !!a.fastener && FASTENER_IDS.has(a.id);
    it.expW = expW;
    it.fastener = !!a.fastener;
    it.spinAxisLocal = isThread ? new THREE.Vector3(0, 1, 0) : null;
  }
  for (const g of Object.values(groups)) root.add(g);
  for (const g of Object.values(pivots)) root.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true, experiment = false;
  let trunkDeg = TRUNK.rest, earDeg = EARS.rest, tailDeg = TAIL.rest;
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const bendHinges = (by, deg) => {
    for (const hg of hinges) if (hg.by === by) hg.pivot.rotation.z = deg * DEG;
  };
  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 코 각도 = 1번 마디 각 (앞 수평 0°, 아래 −). 서보 허브도 같이 돈다
  function setTrunk(deg) {
    trunkDeg = clamp(deg, experiment ? TRUNK.expMin : TRUNK.min, TRUNK.max);
    const s = solveTrunk(trunkDeg, experiment);
    const [th1, th2, th3] = s.th;
    pivots.trunk1.rotation.x = (th1 - trunkRest.th[0]) * DEG;
    trunkWorld(pivots.trunk2, s.P2);
    pivots.trunk2.rotation.x = (th2 - trunkRest.th[1]) * DEG;
    trunkWorld(pivots.trunk3, s.P3);
    pivots.trunk3.rotation.x = (th3 - trunkRest.th[2]) * DEG;
    pivots.bar1.rotation.x = turn(dirX(s.A, s.B1), dirX(trunkRest.A, trunkRest.B1));
    trunkWorld(pivots.bar2, s.C);
    pivots.bar2.rotation.x = turn(dirX(s.C, s.B2), dirX(trunkRest.C, trunkRest.B2));
    bendHinges('trunk2', th2 - th1);
    bendHinges('trunk3', th3 - th2);
    if (trunkServo) trunkServo.spin.rotation.y = trunkServo.sign * (th1 - trunkRest.th[0]) * DEG;
    moved();
    return trunkDeg;
  }

  function setExperiment(on) {
    experiment = !!on;
    setTrunk(trunkDeg);
    return experiment;
  }

  // 귀 서보 각 (+ = 크랭크 앞 구멍이 +x로). 양쪽 귀가 함께 벌어진다
  function setEars(deg) {
    earDeg = clamp(deg, EARS.min, EARS.max);
    const s = solveEar(earDeg, EAR);
    const a = -(earDeg - EAR.restDeg) * DEG;
    pivots.crank.rotation.y = a;
    pivots.earR.rotation.y = (s.b.R - restOpen[0]) * DEG;
    pivots.earL.rotation.y = -(s.b.L - restOpen[1]) * DEG;
    for (const k of ['R', 'L']) {
      const g = pivots[`ebar${k}`];
      g.position.set(s.H[k][0], crankY, s.H[k][1]);
      g.rotation.y = turn(dirY(s.H[k], s.tab[k]), dirY(earRest.H[k], earRest.tab[k]));
    }
    bendHinges('earR', s.b.R);
    bendHinges('earL', s.b.L);
    if (earServo) earServo.spin.rotation.y = earServo.sign * a;
    moved();
    return earDeg;
  }

  // 꼬리: 서보 없이 경첩에서 흔들리는 각 (세계 X축)
  function setTail(deg) {
    tailDeg = clamp(deg, TAIL.min, TAIL.max);
    pivots.tail.rotation.x = tailDeg * DEG;
    for (const hg of hinges) if (hg.by === 'tail') hg.pivot.rotation.z = (hg.bend + hg.sign * tailDeg) * DEG;
    moved();
    return tailDeg;
  }

  // 바퀴: dl · dr = 왼쪽 · 오른쪽이 굴러간 거리(mm, + = 앞으로)
  function setWheels(dl, dr) {
    for (const k of Object.keys(TRACK.wheels)) {
      const g = pivots[k];
      g.rotation.x = -(g.userData.side > 0 ? dr : dl) / TRACK.wheelR;
    }
    for (const dh of driveHubs) dh.spin.rotation.y = -(dh.side > 0 ? dr : dl) / TRACK.wheelR * dh.side;
  }

  function applyPose() {
    const t = explode;
    const showBoltNow = boltsPref || t > 0.001;
    root.updateMatrixWorld(true);
    const segs = [];
    for (const it of items) {
      const vis = !hidden[it.a.s] && (!it.fastener || showBoltNow);
      it.h.visible = vis;
      if (t <= 0.0001) {
        it.h.position.copy(it.p0);
        it.h.quaternion.copy(it.q0);
      } else {
        it.parent.getWorldQuaternion(invQ).invert();
        locOff.copy(it.expW).multiplyScalar(t).applyQuaternion(invQ);
        it.h.position.copy(it.p0).add(locOff);
        if (it.fastener && it.spinAxisLocal) {
          const turns = (it.expW.length() * t) / (BOLT_PITCH * 20);
          qSpin.setFromAxisAngle(it.spinAxisLocal, turns * TWO_PI);
          it.h.quaternion.copy(it.q0).multiply(qSpin);
        } else {
          it.h.quaternion.copy(it.q0);
        }
        if (guidesOn && vis && it.expW.lengthSq() > 4) {
          w0.copy(it.p0).applyMatrix4(it.parent.matrixWorld);
          w1.copy(it.h.position).applyMatrix4(it.parent.matrixWorld);
          if (w0.distanceToSquared(w1) > 1) segs.push([w0.x, w0.y, w0.z, w1.x, w1.y, w1.z]);
        }
      }
    }
    guide.update(segs);
  }

  function setExplode(t) { explode = Math.max(0, Math.min(1, t)); applyPose(); }
  function showBolts(on) { boltsPref = !!on; applyPose(); }
  function setGuides(on) { guidesOn = !!on; applyPose(); }
  function setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); }
  function resetPose() {
    experiment = false;
    setWheels(0, 0);
    setTrunk(TRUNK.rest);
    setEars(EARS.rest);
    setTail(TAIL.rest);
  }
  function reset() { explode = 0; resetPose(); applyPose(); }

  reset();
  return {
    root, groups, order, pivots,
    setTrunk, setExperiment, setEars, setTail, setWheels, setExplode, showBolts, setGuides, setHidden, reset,
    getTrunk: () => trunkDeg, getExperiment: () => experiment, getEars: () => earDeg, getTail: () => tailDeg,
    count: ASSEMBLY.length,
  };
}
