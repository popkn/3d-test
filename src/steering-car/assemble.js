import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { steerPose, wheelPose } from './linkage.js';

// 조향 자동차 조립 (도면: tools/steering_car_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 앞바퀴를 똑바로 둔 자세 기준
// - 움직이는 묶음: horn (서보 허브 · 막대), rod (미는 막대), tie (잇는 막대), knL · knR (앞바퀴 묶음), wheel_* (바퀴. 앞바퀴는 knL · knR 안에서 구름)
// - 실험(두 바퀴를 똑같이 꺾기): swap 'arm' 부품(조향 팔 · 잇는 막대)을 EXPERIMENT의 바깥 조향 팔과 긴 막대로 바꿈
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const T = TRACK.steer;
const WHEELS = TRACK.wheels;
const WHEEL_R = TRACK.wheelR;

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

export async function buildSteeringCar(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  const rest = wheelPose(0, T), dir = (a, b) => Math.atan2(a[1] - b[1], b[0] - a[0]);
  pivot('horn').position.set(T.servo[0], 0, T.servo[1]);
  pivot('rod').position.set(rest.joint[0], 0, rest.joint[1]);
  pivot('tie').position.set(rest.joint[0], 0, rest.joint[1]);
  pivot('knL').position.set(-T.pivot[0], 0, T.pivot[1]);
  pivot('knR').position.set(T.pivot[0], 0, T.pivot[1]);
  for (const [k, w] of Object.entries(WHEELS)) {
    const g = pivot(k);
    g.position.set(...w.pivot);
    g.userData.side = w.side;
  }
  const base = Object.fromEntries(Object.entries(pivots).map(([k, g]) => [k, g.position.clone()]));      // 조립 자세에서 묶음의 자리 (세계 좌표)
  for (const [w, k] of [['wheel_FL', 'knL'], ['wheel_FR', 'knR']]) {
    pivots[w].position.sub(base[k]);
    pivots[k].add(pivots[w]);
  }

  const driveHubs = [];
  const servos = [];

  const extra = [];          // 실험 모드 부품 (조립 순서에는 넣지 않음)
  for (const a of [...ASSEMBLY, ...EXPERIMENT]) {
    const added = EXPERIMENT.includes(a);
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos.push(handles);      // [조향]
    // 바퀴 모터 허브(모델 축 +Y)가 세계 X를 볼 때의 부호
    for (const { hub } of (a.id.startsWith('dc-motor') && handles?.hubs) || []) {
      const v = new THREE.Vector3(0, 1, 0).applyQuaternion(hub.quaternion.clone().premultiply(h.quaternion));
      driveHubs.push({ spin: hub.userData.spin, sign: Math.sign(v.x), side: Math.sign(a.o[0]) });
    }
    if (added) extra.push(h); else (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(base[a.group]);
    }
    parent.add(h);
    items.push({ h, a, mode: added ? 'added' : a.swap, parent, p0: h.position.clone(), q0: h.quaternion.clone() });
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
  for (const g of Object.values(pivots)) if (!g.parent) root.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true;
  let steerDeg = T.rest, experiment = false, wheelDist = [0, 0];
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  const spin = (i, deg) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = deg * DEG; };

  // 조향 서보 각도 (°, 93 = 왼쪽 끝, 약 123 = 똑바로, 157 = 오른쪽 끝). 돌려주는 값 = 왼 · 오른 바퀴가 꺾인 각 (°, + = 오른쪽)
  function setSteer(s) {
    steerDeg = Math.max(experiment ? T.expLeft : T.left, Math.min(T.right, s));
    const p = steerPose(steerDeg, T, experiment);
    pivots.horn.rotation.y = (steerDeg - T.rest) * DEG;
    pivots.knL.rotation.y = -p.left * DEG;
    pivots.knR.rotation.y = -p.right * DEG;
    pivots.tie.position.set(p.joint[0], 0, p.joint[1]);
    pivots.tie.rotation.y = dir(p.a, p.b);
    pivots.rod.position.set(p.joint[0], 0, p.joint[1]);
    pivots.rod.rotation.y = dir(p.joint, p.horn) - dir(rest.joint, rest.horn);
    spin(0, steerDeg - T.rest);
    moved();
    return { left: p.left, right: p.right };
  }

  // 실험: 조향 팔을 바깥 구멍으로 옮기고 구멍 사이 150인 막대로 바꿔 두 바퀴를 똑같이 꺾음
  function setExperiment(on) { experiment = !!on; const r = setSteer(steerDeg); applyPose(); return r; }

  // 바퀴: dl · dr = 왼쪽(M1) · 오른쪽(M2) 바퀴가 굴러간 거리(mm, + = 앞으로)
  function setWheels(dl, dr) {
    wheelDist = [dl, dr];
    const ang = (side) => -(side < 0 ? dl : dr) / WHEEL_R;
    for (const k of Object.keys(WHEELS)) pivots[k].rotation.x = ang(pivots[k].userData.side);
    for (const m of driveHubs) m.spin.rotation.y = m.sign * ang(m.side);
    moved();
  }

  function applyPose() {
    const t = explode;
    const showBoltNow = boltsPref || t > 0.001;
    root.updateMatrixWorld(true);
    const segs = [];
    for (const it of items) {
      const vis = !hidden[it.a.s] && (!it.fastener || showBoltNow) && (!it.mode || (it.mode === 'added') === experiment);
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
  function reset() { explode = 0; setExperiment(false); setSteer(T.rest); setWheels(0, 0); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setSteer, setExperiment, setWheels, setExplode, showBolts, setGuides, setHidden, reset,
    getSteer: () => steerDeg,
    getWheels: () => [...wheelDist],
    count: ASSEMBLY.length,
  };
}
