import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import { pose, solve } from './linkage.js';

// 짐 쌓는 로봇 팔 조립 (도면: tools/palletizer_arm_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 포크가 놓는 자리 상자 밑에서 기다리는 자세 기준
// - 움직이는 묶음: crank · crank2 (서보 1 · 2 팔), elbow (팔꿈치 판), lv1 · lv2 (나란한 막대), rod (긴 막대), fore (팔뚝), plate (짐판 · 포크), box1 ~ box3 (상자)
// - 실험(곧게 올리기)은 부품을 바꾸지 않는다: linkage.js의 liftAngles
// - 상자는 실제 부품으로 조립한 것이다. 전선은 만들지 않는다 (규칙 10.8 · 10.9)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const T = TRACK.arm;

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

export async function buildPalletizerArm(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  const world = ([h, f]) => [0, T.axis[0] + h, T.axis[1] - f];
  // 묶음마다 [도는 점, 각(°)]. 각은 위에서 앞으로 기운 정도
  const place = (k) => ({
    crank: [T.servo[0], k.t1], crank2: [T.servo[1], k.t2], elbow: [k.e, 0], lv1: [[10, 30], k.t1], rod: [k.p, k.rod],
    fore: [k.a, k.fore], lv2: [[k.e[0] + 50, k.e[1]], k.fore], plate: [k.pin, 0],
  });
  const rest = place(pose(...T.rest, T));
  for (const [k, [p]] of Object.entries(rest)) pivot(k).position.set(...world(p));
  for (const [k, [y, z]] of Object.entries(TRACK.box.at)) pivot(k).position.set(TRACK.box.x, y, z);

  const servos = [];

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos.push(handles);      // [서보]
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

  let explode = 0, boltsPref = true, guidesOn = true;
  let now = pose(...T.rest, T);
  const boxes = {};
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  const spin = (i, deg) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = deg * DEG; };

  // 두 서보의 팔 각도 (°, 0 = 위, + = 앞. 서보에 넣는 값은 t1 + 90 · t2 + 180). 돌려주는 값 = 짐판 핀의 자리 [높이, 앞으로]
  function setServos(t1, t2) {
    now = pose(t1, t2, T);
    for (const [k, [p, a]] of Object.entries(place(now))) {
      pivots[k].position.set(...world(p));
      pivots[k].rotation.x = -(a - rest[k][1]) * DEG;
    }
    spin(0, t1 - T.rest[0]);
    spin(1, t2 - T.rest[1]);
    moved();
    return now.pin;
  }

  // 짐판 핀을 서보 1 축에서 위로 h, 앞으로 f인 자리에. TRACK.arm.h · f 구역 안으로 막는다. 돌려주는 값 = 두 서보의 팔 각도
  function setPin(h, f) {
    const lim = (v, [a, b]) => Math.max(a, Math.min(b, v)), q = solve(lim(h, T.h), lim(f, T.f), T);
    setServos(...q);
    return q;
  }

  // 상자 n(1 ~ 3)의 자리. y = 다리 끝 높이(TRACK.box.floor = 받침대 위), z = 상자 가운데
  function setBox(n, y, z) {
    boxes[n] = [y, z];
    pivots[`box${n}`].position.set(TRACK.box.x, y, z);
    moved();
  }

  // 포크가 상자 n을 받치고 있을 때 상자를 포크에 맞춘다
  const carryBox = (n) => setBox(n, TRACK.box.floor + now.pin[0] - T.carry[0], T.axis[1] - now.pin[1] - TRACK.box.ahead);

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
  function reset() { explode = 0; setServos(...T.rest); for (const [k, p] of Object.entries(TRACK.box.at)) setBox(+k.slice(3), ...p); applyPose(); }

  reset();
  return {
    root, groups, order, pivots,
    setServos, setPin, setBox, carryBox, setExplode, showBolts, setGuides, setHidden, reset,
    getPose: () => now,
    getBox: (n) => boxes[n],
    count: ASSEMBLY.length,
  };
}
