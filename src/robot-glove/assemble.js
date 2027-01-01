import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';

import { DOORS, FINGER, FZ, LIFT, PINCH, REST, poses } from './linkage.js';

// 손에 끼는 로봇 장갑 조립 (도면: tools/robot_glove_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 손가락을 모두 편 때 기준
// - 움직이는 묶음은 linkage.js의 poses()가 정한다. 모두 좌우로 누운 축 둘레로 돈다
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

export async function buildRobotGlove(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const P0 = poses(), names = Object.keys(P0);
  const pivots = {};
  for (const k of names) {
    const g = pivots[k] = new THREE.Group(), p = P0[k].p;
    g.userData.home = new THREE.Vector3(-(P0[k].z || 0), LIFT - p[1], -p[0]);
    g.position.copy(g.userData.home);
  }
  const motors = [], servos = [], hinges = [];
  const extra = [];          // 실험에서 바꿔 끼우는 부품 (조립 순서에는 넣지 않음)
  for (const a of [...ASSEMBLY, ...EXPERIMENT]) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos.push(handles);
    if (a.bendBy) hinges.push({ pivot: handles.pivot, by: a.bendBy });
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
  for (const k of names) root.add(pivots[k]);

  // 소모품: 고무줄 (부품표와 개수에 넣지 않음, 규칙 10.9). 손가락을 접는 넷: 첫 마디 뒤의 꼬리에서 손등 위의 걸이 봉으로. 늘 접는 쪽으로 당긴다
  const props = new THREE.Group(), BM = new THREE.MeshStandardMaterial({ color: 0xe0457b, roughness: 0.7 }), TAIL = [-10, 5], PEG = [-30, -60];
  const bands = FZ.map((z0, i) => {
    const m = new THREE.Mesh(new THREE.BufferGeometry(), BM); m.userData.z = [z0 + 10.2, z0 + 10.2]; m.castShadow = true; props.add(m); return m;
  });
  const thumbBand = new THREE.Mesh(new THREE.BufferGeometry(), BM); thumbBand.castShadow = true; props.add(thumbBand);
  // 엄지의 작은 고무줄: 검지 팔의 미는 핀과 지렛대의 걸이를 묶어, 핀이 물러나면 엄지가 따라온다
  function ringThumb(P) {
    const on = (g, x, y) => { const a = P[g].a * DEG, [u, v] = P[g].p; return [u + x * Math.cos(a) - y * Math.sin(a), v + x * Math.sin(a) + y * Math.cos(a)]; };
    const p = on('ta', 20, -30), q = on('armI', -20, 0), d = Math.hypot(q[0] - p[0], q[1] - p[1]), e = [(q[0] - p[0]) / d, (q[1] - p[1]) / d], pts = [];
    for (const [c, s] of [[q, 1], [p, -1]]) for (const h of [-90, -45, 0, 45, 90]) { const x = 4 * Math.cos(h * DEG) * s, y = 4 * Math.sin(h * DEG) * s; pts.push(new THREE.Vector3(-91, LIFT - (c[1] + e[1] * x + e[0] * y), -(c[0] + e[0] * x - e[1] * y))); }
    thumbBand.geometry.dispose(); thumbBand.geometry = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true, 'centripetal'), 60, 0.7, 8, true);
  }
  root.add(props);
  function band(m, t) {
    const a = t * DEG, p = [TAIL[0] * Math.cos(a) - TAIL[1] * Math.sin(a), TAIL[0] * Math.sin(a) + TAIL[1] * Math.cos(a)], q = PEG, d = Math.hypot(q[0] - p[0], q[1] - p[1]), n = [-(q[1] - p[1]) / d, (q[0] - p[0]) / d], e = [(q[0] - p[0]) / d, (q[1] - p[1]) / d], pts = [];
    const put = (c, z, r, k, f) => pts.push(new THREE.Vector3(-z, LIFT - (c[1] + n[1] * r * k + e[1] * r * f), -(c[0] + n[0] * r * k + e[0] * r * f)));
    for (const [k, f] of [[1, 0], [0.7, -0.7], [0, -1], [-0.7, -0.7], [-1, 0]]) put(p, m.userData.z[0], 2.3, k, f);
    for (const [k, f] of [[-1, 0], [-0.7, 0.7], [0, 1], [0.7, 0.7], [1, 0]]) put(q, m.userData.z[1], 4, k, f);
    m.geometry.dispose(); m.geometry = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true, 'centripetal'), 90, 0.7, 8, true);
  }

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let propsOn = true, explode = 0, boltsPref = true, guidesOn = true;
  const now = { ...REST, f: [...REST.f], doors: [...REST.doors], latches: [...REST.latches] };
  const hidden = {}, drawn = [];
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 지금 값(now)대로 모든 묶음을 놓는다
  const turn = (P, k) => P[k].a - P0[k].a;
  function place() {
    const P = poses(now);
    for (const k of names) {
      const g = pivots[k], [u, v] = P[k].p;
      g.position.set(-(P[k].z || 0), LIFT - v, -u);
      if (P[k].ax) g.rotation[P[k].ax] = turn(P, k) * DEG; else g.rotation.x = -turn(P, k) * DEG;
    }
    const horn = (i, a) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = a * DEG; };      // 부품 차례: 세 손가락 서보(왼쪽을 봄), 검지 서보
    horn(0, -turn(P, 'hornA')); horn(1, turn(P, 'hornI'));
    for (const h of hinges) h.pivot.rotation.z = P[h.by].a * DEG;
    now.f.forEach((t, i) => { if (drawn[i] !== t) band(bands[i], drawn[i] = t); });      // 그대로면 다시 만들지 않음
    if (drawn[4] !== now.armI) { drawn[4] = now.armI; ringThumb(P); }
    props.visible = propsOn && explode < 0.0001;
    moved();
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), deg = (k, max = FINGER.fist) => FINGER.open + (max - FINGER.open) * clamp(k, 0, 1);
  /** 여럿을 한꺼번에: index(검지와 엄지) = 0 폄 ~ 1 집기(엄지와 만남), others = 0 폄 ~ 1 잡기, doors = 문 셋 [손목, 팔 앞, 팔 뒤] (setDoors 값). stop = 물건에 닿아 멈춘 각 [새끼, 약지, 중지, 검지] (봉만 더 앞으로 간다) */
  const setAll = ({ index, others, stop, doors }) => {
    doors?.forEach(door);
    if (others !== undefined) now.armA = deg(others);
    if (index !== undefined) now.armI = deg(index, PINCH.t);
    now.f = [now.armA, now.armA, now.armA, now.armI].map((t, i) => Math.min(t, stop?.[i] ?? 99));
    place();
  };
  /** 검지와 엄지 (서보 1) · 중지와 약지와 새끼 (서보 2): 0 폄 ~ 1 접음 */
  const setIndex = (k) => setAll({ index: k }), setOthers = (k) => setAll({ others: k });
  /** 잡기에서 검지가 서는 자리 (setIndex 값). 다른 손가락과 같은 각 */
  const GRAB_AT = (FINGER.fist - FINGER.open) / (PINCH.t - FINGER.open);
  /** 팔 밑의 문: 0 잠금 ~ 1 활짝. 앞의 절반은 돌림쇠가 풀리고, 뒤의 절반은 문이 아래로 열린다. only = 문 하나만 (0 손목, 1 팔 앞, 2 팔 뒤) */
  const DOOR_MAX = 95, door = (k, i) => { now.latches[i] = (DOORS[i].open || 90) * clamp(2 * k, 0, 1); now.doors[i] = DOOR_MAX * clamp(2 * k - 1, 0, 1); };
  const setDoors = (k, only) => { for (const i of only === undefined ? [0, 1, 2] : [only]) door(k, i); place(); };
  const showProps = (on) => { propsOn = !!on; props.visible = propsOn && explode < 0.0001; };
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
    props.visible = propsOn && t <= 0.0001;
  }

  function setExplode(t) { explode = Math.max(0, Math.min(1, t)); applyPose(); }
  function showBolts(on) { boltsPref = !!on; applyPose(); }
  function setGuides(on) { guidesOn = !!on; applyPose(); }
  function setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); }
  function reset() { explode = 0; Object.assign(now, REST, { f: [...REST.f], doors: [...REST.doors], latches: [...REST.latches] }); place(); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setIndex, setOthers, setAll, showProps, setExplode, showBolts, setGuides, setHidden, reset,
    LIFT, GRAB_AT, setDoors, props,
    get: () => ({ ...now, f: [...now.f] }),
    count: ASSEMBLY.length,
  };
}
