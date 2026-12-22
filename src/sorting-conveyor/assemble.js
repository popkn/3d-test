import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';

// 분류 컨베이어 조립 (도면: tools/sorting_conveyor_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 돌림판을 똑바로 둔 자세 기준
// - 움직이는 묶음: aim (돌림판 · 입구 모터 · 센서), inL · inR (입구 바퀴, 돌림판 안에서 돎), outC · outL · outR (출구 바퀴), boxW · boxB (흰 상자 · 검은 상자)
// - 실험(되돌리는 때 바꾸기)은 부품을 바꾸지 않는다: linkage.js의 passTimes · result
// - 상자는 실제 부품으로 조립한 것이다. 전선은 만들지 않는다 (규칙 10.8 · 10.9)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const T = TRACK.sort;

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

export async function buildSortingConveyor(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  const world = ([a, t], y = 0) => [t, y, -a];         // a = 서보 축에서 나가는 쪽으로, t = 오른쪽으로
  pivot('aim');
  for (const [k, p] of Object.entries(TRACK.wheels)) pivot(k).position.set(...world(p));
  for (const [k, p] of Object.entries(TRACK.boxAt)) pivot(k).position.set(...world(p));
  const base = Object.fromEntries(Object.entries(pivots).map(([k, g]) => [k, g.position.clone()]));      // 조립 자세에서 묶음의 자리
  pivots.aim.add(pivots.inL, pivots.inR);

  const servos = [], wheelHubs = [];
  const MOTOR_WHEEL = [[/^입구 모터 왼/, 'inL'], [/^입구 모터 오른/, 'inR'], [/^출구 모터 가운데/, 'outC'], [/^출구 모터 왼/, 'outL'], [/^출구 모터 오른/, 'outR']];

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos.push(handles);      // [길 바꾸기]
    // 바퀴 모터 허브(모델 축 +Y)가 세계 Y를 볼 때의 부호
    for (const { hub } of (a.id.startsWith('dc-motor') && handles?.hubs) || []) {
      const v = new THREE.Vector3(0, 1, 0).applyQuaternion(hub.quaternion.clone().premultiply(h.quaternion));
      wheelHubs.push({ spin: hub.userData.spin, sign: Math.sign(v.y), k: MOTOR_WHEEL.find(([re]) => re.test(a.n))[1] });
    }
    (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(base[a.group]);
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
  for (const g of Object.values(pivots)) if (!g.parent) root.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true;
  let aimDeg = 0;
  const wheelDeg = { inL: 0, inR: 0, outC: 0, outL: 0, outR: 0 }, boxes = {};
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  const spin = (i, deg) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = deg * DEG; };

  // 돌림판의 겨눔 각 (°): 0 = 똑바로, - = 왼쪽(검은 길), + = 오른쪽(흰 길). TRACK.sort.aim까지
  function setAim(deg) {
    aimDeg = Math.max(-T.aim, Math.min(T.aim, deg));
    pivots.aim.rotation.y = -aimDeg * DEG;
    spin(0, -aimDeg);
    moved();
    return aimDeg;
  }

  // 바퀴 다섯 개를 돌린 각 (°, 위에서 보아 시계 반대 방향 +). 상자를 앞으로 보낼 때 왼쪽에 닿는 바퀴는 +, 오른쪽에 닿는 바퀴는 -
  function setWheels(deg) {
    for (const k of Object.keys(wheelDeg)) if (deg[k] !== undefined) pivots[k].rotation.y = (wheelDeg[k] = deg[k]) * DEG;
    for (const m of wheelHubs) m.spin.rotation.y = m.sign * wheelDeg[m.k] * DEG;
    moved();
  }

  // 상자의 자리. k = 'W'(흰) · 'B'(검은), dist = 서보 축에서 상자 가운데까지(뒤가 -), deg = 상자의 방향(setAim과 같은 부호), lift = 높이 (통 안에서는 TRACK.sort.binDrop)
  function setBox(k, dist, deg, lift = 0) {
    const g = pivots[`box${k}`], r = deg * DEG;
    boxes[k] = { dist, deg, lift };
    g.position.set(...world([dist * Math.cos(r), dist * Math.sin(r)], lift));
    g.rotation.y = -r;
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
  function reset() { explode = 0; setAim(-T.aim); setWheels({ inL: 0, inR: 0, outC: 0, outL: 0, outR: 0 }); setBox('B', T.start, -T.aim); setBox('W', T.end, T.aim, T.binDrop); applyPose(); }

  reset();
  return {
    root, groups, order, pivots,
    setAim, setWheels, setBox, setExplode, showBolts, setGuides, setHidden, reset,
    getAim: () => aimDeg,
    getWheels: () => ({ ...wheelDeg }),
    getBox: (k) => ({ ...boxes[k] }),
    count: ASSEMBLY.length,
  };
}
