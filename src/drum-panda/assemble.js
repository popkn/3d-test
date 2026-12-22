import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import { leverAngle, stickAngle, armPoint, pinPoint } from './linkage.js';

// 드럼 치는 판다 조립 (도면: tools/drum_panda_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 크랭크 TRACK.crank.rest° 기준
// - 움직이는 묶음: crank (휠가이드 2 · 핀), rodR · rodL (막대), armR · armL (레버 · 팔), stickR · stickL (북채), foot (눌리는 발바닥)
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const T = TRACK;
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

export async function buildDrumPanda(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  // 크랭크 t°일 때 막대 · 팔 · 북채의 각도와 회전 중심
  function solve(t, experiment) {
    const out = {};
    for (const k of ['R', 'L']) {
      const front = k === 'L' && !experiment;
      const arm = leverAngle(t, front, T), stick = stickAngle(arm, T);
      const pin = pinPoint(t, T), top = armPoint(front ? T.arm.q : -T.arm.q, 0, arm, T);
      out[k] = { arm, stick, pin, rod: Math.atan2(top[1] - pin[1], top[0] - pin[0]) / DEG, hand: armPoint(...T.arm.stickAt, arm, T) };
    }
    return out;
  }
  const rest = solve(T.crank.rest, false);
  pivot('crank').position.set(0, T.crank.axisY, 0);
  for (const k of ['R', 'L']) {
    pivot(`arm${k}`).position.set(0, T.arm.axisY, 0);
    pivot(`rod${k}`).position.set(0, rest[k].pin[1], -rest[k].pin[0]);
    pivot(`stick${k}`).position.set(0, rest[k].hand[1], -rest[k].hand[0]);
  }
  pivot('foot').position.set(0, ...T.foot.axis);

  const crankHubs = [];
  let footHinge = null, sensor = null;

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.bendBy === 'foot') { footHinge = handles.pivot; footHinge.rotation.z = a.bend * DEG; }     // 경첩: 아래 날개가 발바닥을 따라 접힘
    if (a.id === 'sensor-touch') sensor = handles;
    // 모터 허브(모델 축 +Y)가 세계 X를 볼 때의 부호
    for (const { hub } of (a.id.startsWith('dc-motor') && handles?.hubs) || []) {
      const v = new THREE.Vector3(0, 1, 0).applyQuaternion(hub.quaternion.clone().premultiply(h.quaternion));
      crankHubs.push({ spin: hub.userData.spin, sign: Math.sign(v.x) });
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

  let explode = 0, boltsPref = true, guidesOn = true;
  let crankDeg = T.crank.rest, experiment = false, footPress = 0;
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 크랭크 각도 (°, 몇 바퀴든. 핀이 앞 = 0, 위 = 90)
  function setCrank(t) {
    crankDeg = t;
    const now = solve(t, experiment);
    pivots.crank.rotation.x = (t - T.crank.rest) * DEG;
    for (const k of ['R', 'L']) {
      const p = now[k], q = rest[k];
      pivots[`arm${k}`].rotation.x = (p.arm - q.arm) * DEG;
      pivots[`rod${k}`].position.set(0, p.pin[1], -p.pin[0]);
      pivots[`rod${k}`].rotation.x = (p.rod - q.rod) * DEG;
      pivots[`stick${k}`].position.set(0, p.hand[1], -p.hand[0]);
      pivots[`stick${k}`].rotation.x = (p.stick - q.stick) * DEG;
    }
    for (const m of crankHubs) m.spin.rotation.y = m.sign * (t - T.crank.rest) * DEG;
    moved();
    return { R: now.R.arm, L: now.L.arm };
  }

  // 실험: 왼팔 막대의 위쪽 고리를 어깨 앞 구멍에서 뒤 구멍으로 옮김 (부품은 같음). 두 팔이 함께 친다
  function setExperiment(on) { experiment = !!on; return setCrank(crankDeg); }

  // 발바닥 누르기 0 ~ 1 (1 = 버튼이 눌림)
  function setFoot(p) {
    footPress = Math.max(0, Math.min(1, p));
    const deg = T.foot.restDeg + (T.foot.pressDeg - T.foot.restDeg) * footPress;
    pivots.foot.rotation.x = (deg - T.foot.restDeg) * DEG;
    if (footHinge) footHinge.rotation.z = -deg * DEG;
    const stem = sensor?.sw?.children.find((c) => c.geometry?.parameters?.radiusTop === 3.4);   // 둥근 버튼: 실제 0.25 mm
    if (stem) stem.position.y = 5.8 - 0.25 * footPress;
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
  function reset() { explode = 0; setExperiment(false); setCrank(T.crank.rest); setFoot(0); applyPose(); }

  reset();
  return {
    root, groups, order, pivots,
    setCrank, setExperiment, setFoot, setExplode, showBolts, setGuides, setHidden, reset,
    getCrank: () => crankDeg, getFoot: () => footPress,
    getArms: () => { const s = solve(crankDeg, experiment); return { R: s.R.arm, L: s.L.arm }; },
    count: ASSEMBLY.length,
  };
}
