import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import {
  WALK_DEFAULTS, HEAD_DEFAULTS, crankAngles, solveSide, sideFrames, clampHead,
  groundPose as groundPoseOf, travel as travelOf,
} from './linkage.js';

// 걷는 거북이 로봇 조립 (도면: tools/turtle_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 모두 조립 자세 기준
//   (오른쪽 크랭크 restDeg, 왼쪽 restDeg + 180, 고개 0°, 몸통 수평)
// - 움직이는 묶음: 크랭크(crank_L · R: 안쪽 · 바깥쪽 휠가이드와 그 사이의 크랭크 핀) · 앞다리(F_*) · 뒷다리(R_*) · 앞 로커(rf_*) ·
//   뒤 로커(rr_*) · 고개(head, 서보 허브와 함께). 묶음 없는 부품은 몸통에 고정
// - 걷기: 크랭크를 돌린 각(walk) 하나로 네 다리가 정해진다. 가운데 양축 모터와 바깥 모터 2개의 허브는 모두 한 축
// - 박자 실험: 오른쪽 핀을 휠가이드의 다른 구멍으로 (오른쪽 = 왼쪽 + delta)
// - 바닥에 놓기(setGround): 안쪽 몸통 묶음(body)만 높이 · 앞뒤 · 좌우 기울기를 따라 움직인다 (바깥 root는 그대로). 기본은 꺼짐
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3', 's-nut-blue']);

// 수가 많고 모양이 안 변하는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const WALK_CFG = { ...WALK_DEFAULTS, ...TRACK.walk };
const HEAD_CFG = { ...HEAD_DEFAULTS, pivot: [12, WALK_CFG.axisY + 54.6, -50], ...TRACK.head };
export const WALK = { rest: WALK_CFG.restDeg, delta: WALK_CFG.delta, axisY: WALK_CFG.axisY };
export const HEAD = { rest: HEAD_CFG.restDeg, min: HEAD_CFG.minDeg, max: HEAD_CFG.maxDeg, pivot: HEAD_CFG.pivot };

// 분해 보기: 도면 번호별로 밀어낼 방향 (mm). 여기 없는 번호는 그 도면이 로봇 중심에서 벗어난 쪽으로 자동
export const EXPLODE = TRACK.explode || {};

// 두 옆면의 움직이는 묶음 틀 { crank_L: { o: [u, v], a }, F_L: … }
function legFrames(walk, delta) {
  const th = crankAngles(walk, delta, WALK_CFG);
  const out = {};
  for (const sd of ['L', 'R']) {
    for (const [k, f] of Object.entries(sideFrames(solveSide(th[sd], WALK_CFG)))) out[`${k}_${sd}`] = f;
  }
  return out;
}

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

// 허브 · 서보 축(모델 +Y)이 세계 −X를 보면 −1: 반대로 돌린다
function axisSignX(obj) {
  return Math.sign(new THREE.Vector3(0, 1, 0).applyQuaternion(obj.getWorldQuaternion(new THREE.Quaternion())).x) || 1;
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

export async function buildTurtle(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const body = new THREE.Group();   // 바닥에 놓을 때 기울어지는 몸통 (root는 건드리지 않음)
  root.add(body);
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 틀의 원점(회전 중심)에 둔 그룹. home = 조립 자세에서의 피벗 세계 위치
  const pivots = {}, home = {};
  const pivot = (k, pos) => {
    const g = pivots[k] = new THREE.Group();
    home[k] = new THREE.Vector3(...pos);
    g.position.copy(home[k]);
    return g;
  };
  const REST = legFrames(0, 180);   // 조립 자세 (왼쪽 = 오른쪽 + 180)
  for (const [k, f] of Object.entries(REST)) pivot(k, [0, WALK_CFG.axisY + f.o[1], -f.o[0]]);
  pivot('head', HEAD_CFG.pivot);

  const motorHubs = [];   // { spin, sign }
  let headServo = null;

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);

    // 허브 방향은 몸통에 옮겨 넣기 전(세계 좌표)에 잰다
    if (a.id === 'dc-motor-130-dual' || a.id === 'dc-motor-130-rs') {
      for (const { hub } of handles?.hubs || []) {
        if (hub.userData.spin) motorHubs.push({ spin: hub.userData.spin, sign: axisSignX(hub) });
      }
    }
    if (a.id === 'servo-digital') {
      const hub = handles?.hub || handles?.hubs?.[0]?.hub;
      if (hub?.userData?.spin) headServo = { spin: hub.userData.spin, sign: axisSignX(hub) };
    }

    let parent = groups[a.s] ??= new THREE.Group();
    (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(home[a.group]);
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
  for (const g of Object.values(groups)) body.add(g);
  for (const g of Object.values(pivots)) body.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true, groundOn = false;
  let walkDeg = 0, phase = WALK_CFG.delta, headDeg = HEAD.rest;
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0), nrm = new THREE.Vector3(), cg = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 몸통: 무게중심을 가운데로 바닥 법선이 위를 보게 기울이고, 발이 바닥에 닿는 높이로 옮긴다
  function placeBody() {
    if (!groundOn) {
      body.position.set(0, 0, 0);
      body.quaternion.identity();
      return;
    }
    const g = groundPoseOf(walkDeg, phase, TRACK);
    body.quaternion.setFromUnitVectors(nrm.set(...g.n).normalize(), up);
    cg.set(...g.cg);
    body.position.copy(cg).applyQuaternion(body.quaternion).negate().add(cg);
    body.position.y += g.height;
  }

  // 걷기 · 고개의 지금 상태를 묶음에 반영
  function applyJoints() {
    for (const [k, f] of Object.entries(legFrames(walkDeg, phase))) {
      const g = pivots[k];
      g.position.set(0, WALK_CFG.axisY + f.o[1], -f.o[0]);
      g.rotation.x = (f.a - REST[k].a) * DEG;
    }
    for (const m of motorHubs) m.spin.rotation.y = m.sign * walkDeg * DEG;
    pivots.head.rotation.x = headDeg * DEG;
    if (headServo) headServo.spin.rotation.y = headServo.sign * headDeg * DEG;
    placeBody();
    moved();
  }

  // 크랭크를 조립 자세에서 deg° 돌린다 (+ = (u, v)에서 반시계. 계산상 + 쪽으로 돌리면 뒤로 간다)
  function setWalk(deg) {
    walkDeg = deg;
    applyJoints();
    return walkDeg;
  }

  // 박자 = 오른쪽 크랭크 − 왼쪽 (180 정상, 90 · 0 · 270 = 오른쪽 핀을 다른 구멍에)
  function setPhase(delta) {
    phase = delta;
    applyJoints();
    return phase;
  }

  function setHead(deg) {
    headDeg = clampHead(deg, HEAD_CFG);
    applyJoints();
    return headDeg;
  }

  function setGround(on) {
    groundOn = !!on;
    applyJoints();
    return groundOn;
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
          root.worldToLocal(w0.copy(it.p0).applyMatrix4(it.parent.matrixWorld));
          root.worldToLocal(w1.copy(it.h.position).applyMatrix4(it.parent.matrixWorld));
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
  function reset() {
    explode = 0;
    walkDeg = 0;
    phase = WALK_CFG.delta;
    headDeg = HEAD.rest;
    groundOn = false;
    applyJoints();
    applyPose();
  }

  reset();
  return {
    root, body, groups, order, items, pivots,
    setWalk, setPhase, setHead, setGround, setExplode, showBolts, setGuides, setHidden, reset,
    getWalk: () => walkDeg, getPhase: () => phase, getHead: () => headDeg, getGround: () => groundOn,
    // 바닥에 놓은 자세와 앞으로 간 거리 (mm, + = 앞 −Z). 인자를 빼면 지금 상태
    groundPose: (walk = walkDeg, delta = phase) => groundPoseOf(walk, delta, TRACK),
    travel: (walk = walkDeg, delta = phase) => travelOf(walk, delta, TRACK),
    count: ASSEMBLY.length,
  };
}
