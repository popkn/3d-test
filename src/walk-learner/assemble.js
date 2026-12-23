import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { ARM, GRID, ROLL, REST, grip, poses, servo, stand } from './linkage.js';

// 걸음을 스스로 배우는 로봇 조립 (도면: tools/walk_learner_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 몸이 반듯하고 팔이 가운데 자세인 때 기준
// - 움직이는 묶음은 linkage.js의 poses()가 정한다. 몸(body)이 뒤 굴림대 축을 가운데로 기울고, 나머지 묶음은 모두 몸에 붙어 있다
//   발이나 바퀴가 바닥보다 아래로 가는 자세에서는 그만큼 몸이 저절로 들린다
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);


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

export async function buildWalkLearner(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const P0 = poses(), names = Object.keys(P0);
  const world = (p) => p;
  const pivots = {};
  for (const k of names) {
    const g = pivots[k] = new THREE.Group(), p = world(P0[k].p);
    g.userData.home = new THREE.Vector3(p[0], p[1], p[2]);
    g.position.copy(g.userData.home);
  }
  for (const k of names) if (P0[k].in) { pivots[k].position.sub(pivots[P0[k].in].userData.home); pivots[P0[k].in].add(pivots[k]); }
  const motors = [], servos = [];
  const extra = [];          // 실험에서 바꿔 끼우는 부품 (조립 순서에는 넣지 않음)
  for (const a of [...ASSEMBLY, ...EXPERIMENT]) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos.push(handles);
    for (const { hub } of (a.id.startsWith('dc-motor') && handles?.hubs) || []) {      // 허브(모델 축 +Y)가 보는 쪽
      const v = new THREE.Vector3(0, 1, 0).applyQuaternion(hub.quaternion.clone().premultiply(h.quaternion));
      motors.push({ spin: hub.userData.spin, x: Math.sign(v.x + v.y + v.z), by: a.role });
    }
    if (EXPERIMENT.includes(a)) extra.push(h); else (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(parent.userData.home);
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
  for (const k of names) if (!P0[k].in) root.add(pivots[k]);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true;
  const HOME = { ...REST };
  const now = { ...HOME };
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 지금 값(now)대로 모든 묶음을 놓는다. 몸에 붙은 묶음의 p는 몸이 반듯할 때의 자리이므로 몸의 조립 자리를 뺀다
  const turn = (P, k) => P[k].a - P0[k].a;
  const v3 = new THREE.Vector3();
  function place() {
    const P = poses(now);
    for (const k of names) {
      const g = pivots[k], q = P[k];
      g.position.copy(v3.set(...world(q.p)));
      if (q.in) g.position.sub(pivots[q.in].userData.home);
      g.rotation[q.axis] = turn(P, k) * DEG;
    }
    const spin = { wheels: now.wheel - HOME.wheel, crank3: turn(P, 'crank3'), crank4: turn(P, 'crank4') };
    for (const m of motors) m.spin.rotation.y = m.x * spin[m.by] * DEG;
    const horn = (i, a) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = a * DEG; };      // 부품 차례: 발 서보 2 (왼쪽을 봄), 어깨 서보 1 (오른쪽을 봄)
    horn(0, -turn(P, 'crank2')); horn(1, turn(P, 'upper'));
    moved();
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const LAST = GRID.n - 1;
  /** 자세 칸: i 위팔 0(위) ~ 4(아래), j 발 막대 0(앞) ~ 4(뒤). 칸 사이의 소수도 됨 */
  const setPose = (i, j) => { Object.assign(now, servo(clamp(i, 0, LAST), clamp(j, 0, LAST))); place(); };
  /** 어깨 높이 (모터 4): 0 낮게 ~ 1 높게 */
  const setShoulder = (k) => { now.h = clamp(k, 0, 1); place(); };
  /** 되돌아가는 바퀴 (모터 3): 0 올림 ~ 1 내림. 내리면 앞 굴림대가 들림 */
  const setWheels = (k) => { now.w = clamp(k, 0, 1); place(); };
  /** 바퀴 (모터 1 · 2)를 돌린 각 (°, 뒤로 갈 때 +) */
  const setSpin = (a) => { now.wheel = a; place(); };
  /** 로봇이 앞으로 나아간 거리 (mm). 굴림대가 함께 돎 */
  const setX = (x) => { now.x = x; place(); };
  /** 지금 자세에서 발이 땅에 닿아 있으면 그 값, 아니면 null. 자세를 조금씩 바꿀 때 (앞의 값 − 뒤의 값)만큼 앞으로 나아감 */
  const footGrip = (s = {}) => grip({ ...now, ...s });
  /** 몸이 기운 각과 앞을 받치는 것: { tilt, on: 'roller' | 'foot' | 'wheel' } */
  const state = (s = {}) => { const { tilt, on } = stand({ ...now, ...s }); return { tilt, on }; };
  const shown = () => true;

  function applyPose() {
    const t = explode;
    const showBoltNow = boltsPref || t > 0.001;
    root.updateMatrixWorld(true);
    const segs = [];
    for (const it of items) {
      const vis = !hidden[it.a.s] && (!it.fastener || showBoltNow) && shown(it.a);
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
  function reset() { explode = 0; Object.assign(now, HOME); place(); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setPose, setShoulder, setWheels, setSpin, setX, footGrip, state, setExplode, showBolts, setGuides, setHidden, reset,
    servo, GRID, ARM, ROLL,
    get: () => ({ ...now }),
    count: ASSEMBLY.length,
  };
}
