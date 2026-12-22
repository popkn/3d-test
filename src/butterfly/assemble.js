import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import { solveWing } from './linkage.js';

// 나비 조립 (도면: tools/butterfly_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 모두 기본 자세 기준
// - 움직이는 묶음: crank (서보 허브 · 돌리는 막대), rodR · rodL (미는 막대), wingR · wingL (날개), 바퀴 4개 (wheel_FL …)
// - 경첩(hinge-3x3)은 bend(°)만큼 접고, bendBy가 있으면 그 날개를 따라 접힌다
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const WING = TRACK.wing;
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

export async function buildButterfly(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  const rest = solveWing(WING.minDeg, WING);
  pivot('crank').position.set(...WING.crank, 0);
  for (const [k, sx] of [['R', 1], ['L', -1]]) {
    pivot(`wing${k}`).position.set(sx * WING.hinge[0], WING.hinge[1], 0);
    pivot(`rod${k}`).position.set(...rest[k].pin, 0);
  }

  for (const [k, w] of Object.entries(WHEELS)) {
    const g = pivot(k);
    g.position.set(...w.pivot);
    g.userData.side = w.side;
  }

  const driveHubs = [], hinges = [];
  let wingServo = null;

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') wingServo = handles;
    if (handles?.pivot && a.bend !== undefined) {
      hinges.push({ pivot: handles.pivot, by: a.bendBy });
      handles.pivot.rotation.z = a.bend * DEG;
    }
    // 바퀴 모터 허브(모델 축 +Y)가 세계 X를 볼 때의 부호
    for (const { hub } of (a.id.startsWith('dc-motor') && handles?.hubs) || []) {
      const v = new THREE.Vector3(0, 1, 0).applyQuaternion(hub.quaternion.clone().premultiply(h.quaternion));
      driveHubs.push({ spin: hub.userData.spin, sign: Math.sign(v.x), side: Math.sign(a.o[0]) });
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

  // 실험: 오른쪽 미는 막대를 소7 68mm에서 소7 78mm로 바꾼다. 아래 후크는 그대로, 위 후크는 늘어난 만큼 옮긴다
  const EXP_WING = { ...WING, R: { ...WING.R, len: WING.expLenR } };
  const rodPlate = items.find((it) => it.a.group === 'rodR' && it.a.id === 'frame-s7-pcb');
  const rodTopHook = items.filter((it) => it.a.group === 'rodR' && it.a.id === 's-hook-35').sort((a, b) => b.a.o[1] - a.a.o[1])[0];
  const rodGrow = new THREE.Vector3(...rodPlate.a.xdir).multiplyScalar(WING.expLenR - WING.R.len);
  const shortRod = rodPlate.h.children[0];
  let longRod = null, experiment = false;

  let explode = 0, boltsPref = true, guidesOn = true;
  let wingDeg = WING.minDeg, wheelDist = [0, 0];
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 날개 서보 각도 (°, 0 = 폄, 28 = 접음). TRACK.wing의 범위 안으로 자른다
  function setWings(deg) {
    wingDeg = Math.max(WING.minDeg, Math.min(experiment ? WING.expMaxDeg : WING.maxDeg, deg));
    const s = solveWing(wingDeg, experiment ? EXP_WING : WING);
    const a = (wingDeg - WING.minDeg) * DEG;
    pivots.crank.rotation.z = a;
    for (const [k, sx] of [['R', 1], ['L', -1]]) {
      pivots[`wing${k}`].rotation.z = sx * (s[k].open - rest[k].open) * DEG;
      const rod = pivots[`rod${k}`];
      rod.position.set(...s[k].pin, 0);
      rod.rotation.z = s[k].rod - rest[k].rod;
      for (const h of hinges) if (h.by === `wing${k}`) h.pivot.rotation.z = s[k].open * DEG;
    }
    if (wingServo?.hub?.userData?.spin) wingServo.hub.userData.spin.rotation.y = -a;
    moved();
    return wingDeg;
  }

  // 실험 켜기 · 끄기. 켜면 오른쪽 날개만 더 올라가고, 서보는 TRACK.wing.expMaxDeg까지만 돈다
  function setExperiment(on) {
    if (!!on === experiment) return;
    experiment = !!on;
    if (experiment && !longRod) {
      longRod = mods['frame-s8-pcb'].build().object3d;
      hideDemo(longRod);
      longRod.position.x += rodGrow.length() / 2;
    }
    rodPlate.h.remove(experiment ? shortRod : longRod);
    rodPlate.h.add(experiment ? longRod : shortRod);
    rodTopHook.p0.addScaledVector(rodGrow, experiment ? 1 : -1);
    setWings(wingDeg);
    applyPose();
  }

  // 바퀴: dl · dr = 왼쪽 · 오른쪽이 굴러간 거리(mm, + = 앞 −Z로)
  function setWheels(dl, dr) {
    wheelDist = [dl, dr];
    const ang = (side) => -(side > 0 ? dr : dl) / WHEEL_R;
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
  function reset() { explode = 0; setExperiment(false); setWings(WING.minDeg); setWheels(0, 0); applyPose(); }

  reset();
  return {
    root, groups, order, pivots,
    setWings, setExperiment, setWheels, setExplode, showBolts, setGuides, setHidden, reset,
    getWings: () => wingDeg, getWingOpen: () => { const s = solveWing(wingDeg, experiment ? EXP_WING : WING); return { R: s.R.open, L: s.L.open }; },
    getWheels: () => [...wheelDist],
    count: ASSEMBLY.length,
  };
}
