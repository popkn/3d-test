import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { gripPose, thumbPose, tipGap } from './linkage.js';

// 세 손가락 집게 조립 (도면: tools/three_finger_gripper_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 손가락을 모두 벌리고 엄지를 든 자세 기준
// - 움직이는 묶음: crank2 (서보 2 팔), bar (힘 나누는 막대), lL · lR (이음 막대), fL · fR (옆 손가락), lock (실험 고정 막대), crank1 (엄지 첫째 마디), c1 (엇갈린 막대), ph2 (끝마디), obj (연습용 물건)
// - 실험(막대 고정): EXPERIMENT의 고정 막대와 후크를 더 단다
// - 연습용 물건은 실제 부품으로 조립한 것이다. 전선은 만들지 않는다 (규칙 10.8 · 10.9)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const T = TRACK.grip;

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

export async function buildThreeFingerGripper(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  const H = TRACK.thumb, O = TRACK.object;
  const flat = ([u, v]) => [v, 0, T.z - u], upright = ([u, v]) => [0, H.axis[0] - v, H.axis[1] - u];
  // 묶음마다 [도는 점, 각(°)]
  const placeGrip = (k) => ({
    crank2: [T.servo, k.d], bar: [k.L.c, k.bar], lock: [T.lock, k.d],
    lL: [k.L.end, k.L.link], lR: [k.R.end, k.R.link], fL: [[0, -T.pivot], k.L.close], fR: [[0, T.pivot], -k.R.close],
  });
  const placeThumb = (k) => ({ crank1: [[0, 0], k.t], c1: [H.ground, k.link], ph2: [k.knee, k.tip] });
  const restGrip = placeGrip(gripPose(T.open, T)), restThumb = placeThumb(thumbPose(0, H));
  for (const [k, [p]] of Object.entries(restGrip)) pivot(k).position.set(...flat(p));
  for (const [k, [p]] of Object.entries(restThumb)) pivot(k).position.set(...upright(p));
  pivot('obj').position.set(...O.at);

  const servos = [];

  const extra = [];          // 실험 모드 부품 (조립 순서에는 넣지 않음)
  for (const a of [...ASSEMBLY, ...EXPERIMENT]) {
    const added = EXPERIMENT.includes(a);
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos.push(handles);      // [서보]
    if (added) extra.push(h); else (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(parent.position);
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
  for (const g of Object.values(pivots)) root.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true;
  let experiment = false, held = true, thumbDeg = 0, grip = gripPose(T.open, T);
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  const spin = (i, deg) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = deg * DEG; };

  // 옆 손가락 서보 각도 (°, 10 = 벌림). 물건이 있으면 손끝이 닿은 자리에서 멈춘다: 자유로우면 막대가 기울며 두 손가락이 다 닿을 때까지, 고정하면 하나라도 닿을 때까지
  // 돌려주는 값 = 서보 각, 막대 기울기, 두 손가락이 오므린 각, 물건과의 틈(mm, 물건이 있을 때)
  function setGrip(d) {
    const stop = held ? O.stop : null, end = experiment ? T.lockMax : T.max;
    d = Math.max(T.open, Math.min(end, d));
    let k = gripPose(d, T, stop, experiment);
    if (k.full) {
      let lo = T.open, hi = d;
      for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2; if (gripPose(m, T, stop, experiment).full) hi = m; else lo = m; }
      k = gripPose(lo, T, stop, experiment);
    }
    grip = k;
    for (const [n, [p, a]] of Object.entries(placeGrip(k))) {
      pivots[n].position.set(...flat(p));
      pivots[n].rotation.y = -(a - restGrip[n][1]) * DEG;
    }
    spin(0, k.d - T.open);
    moved();
    return getGrip();
  }

  function getGrip() {
    const g = { servo: grip.d, bar: grip.bar, left: grip.L.close, right: grip.R.close };
    if (held) {
      g.gapLeft = Math.max(0, Math.min(tipGap(g.left, T.reach + 4, O.bump, 0, T), tipGap(g.left, T.reach, 0, O.r, T)));
      g.gapRight = Math.max(0, tipGap(g.right, T.reach, 0, O.r, T));
    }
    return g;
  }

  // 엄지 서보 각도 (°, 0 = 들어 올림). 물건이 있으면 물건 위에서 멈춘다
  function setThumb(t) {
    thumbDeg = Math.max(0, Math.min(held ? H.hold : H.max, t));
    for (const [n, [p, a]] of Object.entries(placeThumb(thumbPose(thumbDeg, H)))) {
      pivots[n].position.set(...upright(p));
      pivots[n].rotation.x = -(a - restThumb[n][1]) * DEG;
    }
    spin(1, thumbDeg);
    moved();
    return thumbDeg;
  }

  // 연습용 물건을 놓거나 치움
  function setObject(on) {
    held = !!on;
    pivots.obj.visible = held;
    setThumb(thumbDeg);
    return setGrip(grip.d);
  }

  // 실험: 고정 막대를 달아 힘 나누는 막대가 기울지 못하게 함
  function setExperiment(on) {
    experiment = !!on;
    const r = setGrip(grip.d);
    applyPose();
    return r;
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
  function reset() { explode = 0; setExperiment(false); setObject(true); setThumb(0); setGrip(T.open); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setGrip, setThumb, setObject, setExperiment, setExplode, showBolts, setGuides, setHidden, reset,
    getGrip,
    getThumb: () => thumbDeg,
    count: ASSEMBLY.length,
  };
}
