import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { EAR, poses } from './linkage.js';

// 연주하는 고양이 조립 (도면: tools/playing_cat_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 모든 동작이 0°인 자세 기준
// - 움직이는 묶음의 이름과 자리는 linkage.js의 poses()가 정한다 (cam 캠축, lever 받침 막대, upper · fore · rod · stay 앞발, key 건반, neckRod · head 고개, tail* 꼬리, foot* 뒷발, ear* 귀)
// - 실험: 센서 자리(부품 swap = sensor0 · sensor10 · sensor20), 원판 각도(swap = cam-step · cam-same). 전선은 만들지 않는다 (규칙 10.8)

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

export async function buildPlayingCat(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const REST = poses();
  const world = ([face, [p, y]]) => (face === 'side' ? [0, y, -p] : [-p, y, 0]);
  const pivots = {};
  for (const k of Object.keys(REST)) if (!REST[k][3]) (pivots[k] = new THREE.Group()).position.set(...world(REST[k]));
  // 머리에 달린 묶음(귀 · 서보 팔): 고개 0°로 적은 자리를 조립 자세의 고개 각만큼 돌려 머리 묶음 안에 둔다
  const headAt = new THREE.Vector3(...world(REST.head)), nod = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), REST.head[2] * DEG);
  const inHead = (p) => new THREE.Vector3(...world(p)).sub(headAt).setX(world(p)[0]).applyQuaternion(nod);
  const backAxis = new THREE.Vector3(0, 0, 1).applyQuaternion(nod), nested = Object.keys(REST).filter((k) => REST[k][3]);
  for (const k of nested) { pivots.head.add(pivots[k] = new THREE.Group()); pivots[k].position.copy(inHead(REST[k])); }

  const motors = [], servos = [], stems = [];
  const extra = [];          // 실험에서 바꿔 끼우는 부품 (조립 순서에는 넣지 않음)
  for (const a of [...ASSEMBLY, ...EXPERIMENT]) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos.push(handles);
    if (a.id === 'sensor-touch') stems.push({ side: Math.sign(a.o[0]), sw: handles?.sw });
    for (const { hub } of (a.id.startsWith('dc-motor') && handles?.hubs) || []) {      // 허브(모델 축 +Y)가 보는 쪽
      const v = new THREE.Vector3(0, 1, 0).applyQuaternion(hub.quaternion.clone().premultiply(h.quaternion));
      motors.push({ spin: hub.userData.spin, v, by: a.role });
    }
    if (EXPERIMENT.includes(a)) extra.push(h); else (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(parent.position);
      if (nested.includes(a.group)) h.position.sub(headAt);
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
  for (const [k, g] of Object.entries(pivots)) if (!nested.includes(k)) root.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true;
  const now = { cam: 0, tail: 0, foot: 0, ear: 0, sensor: 0, same: false };
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 지금 값(now)대로 모든 묶음을 놓는다
  function place() {
    const P = poses(now);
    for (const k of Object.keys(REST)) {
      const g = pivots[k], d = (P[k][2] - REST[k][2]) * DEG;
      if (P[k][3]) { g.position.copy(inHead(P[k])); g.quaternion.setFromAxisAngle(backAxis, -d); continue; }
      g.position.set(...world(P[k]));
      if (P[k][0] === 'side') g.rotation.x = d; else g.rotation.z = -d;
    }
    for (const m of motors) {
      const d = m.by === 'tail' ? -m.v.z * (P.tailCrank[2] - REST.tailCrank[2]) : m.v.x * (m.by === 'foot' ? P.footCrank[2] - REST.footCrank[2] : -now.cam);
      m.spin.rotation.y = d * DEG;
    }
    const horn = servos[0]?.hub?.userData?.spin; if (horn) horn.rotation.y = -(P.horn[2] - REST.horn[2]) * DEG;
    moved();
  }
  const set = (k, v) => { now[k] = v; place(); return v; };

  const setCam = (deg) => set('cam', deg);            // 캠축 (°, 몇 바퀴든): 두 앞발과 고개
  const setTail = (deg) => set('tail', deg);          // 꼬리 크랭크 (°): 쉬었다가 북을 침
  const setEars = (deg) => set('ear', Math.max(-EAR.max, Math.min(EAR.max, deg)));      // 귀 서보 (°, 가운데 0)
  const setFoot = (deg) => set('foot', deg);          // 뒷발 크랭크 (°): 앞으로 빠르게 차고 천천히 돌아옴

  const shown = (a) => !a.swap || a.swap === `sensor${now.sensor}` || a.swap === (now.same ? 'cam-same' : 'cam-step');
  // 실험 1: 센서를 처음 자리(건반 축에서 8 mm)에서 앞으로 d mm (0 · 10 · 20) 옮김
  function setSensor(d) { set('sensor', d); applyPose(); return d; }
  // 실험 2: 원판 3장을 모두 같은 각으로
  function setSame(on) { set('same', !!on); applyPose(); return now.same; }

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
  function reset() { explode = 0; Object.assign(now, { cam: 0, tail: 0, foot: 0, ear: 0, sensor: 0, same: false }); place(); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setCam, setTail, setFoot, setEars, setSensor, setSame, setExplode, showBolts, setGuides, setHidden, reset,
    get: () => ({ ...now }),
    count: ASSEMBLY.length,
  };
}
