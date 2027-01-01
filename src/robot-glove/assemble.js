import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';

import { FINGER, FZ, LIFT, PINCH, REST, poses } from './linkage.js';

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


// 손과 팔을 밑에서 감싸는 고무줄 넷이 지나는 자리 [u, v, z] (10살 손에 끼워 잰 것). 양 끝은 갈비의 걸이 봉
const WRAPS = [
  [[-90,39.6,-52.5],[-90.0,45.5,-43.9],[-90.0,47.5,-35.3],[-90.0,49.5,-26.7],[-90.0,51.5,-18.2],[-90.0,53.1,-9.5],[-90.0,53.1,-0.7],[-90.0,53.1,8.1],[-90.0,52.5,16.9],[-90.0,50.2,25.4],[-90.0,48.0,34.0],[-90.0,45.7,42.5],[-90,39.6,51.0]],
  [[-50,39.6,-52.5],[-53.3,45.9,-43.7],[-56.6,48.3,-34.9],[-59.8,50.8,-26.2],[-63.2,52.0,-17.3],[-66.6,51.8,-8.2],[-69.9,51.5,0.9],[-73.3,51.2,9.9],[-76.7,51.0,19.0],[-80.1,49.8,27.9],[-83.4,47.7,36.8],[-86.7,45.6,45.6],[-90,39.6,54.5]],
  [[-130,49.6,-42.5],[-130.0,55.1,-35.4],[-130.0,56.8,-28.4],[-130.0,58.4,-21.3],[-130.0,60.1,-14.3],[-130.0,61.5,-7.2],[-130.0,61.6,0.0],[-130.0,61.6,7.3],[-130.0,60.7,14.5],[-130.0,58.9,21.5],[-130.0,57.1,28.5],[-130.0,55.3,35.5],[-130,49.6,42.5]],
  [[-210,69.6,-42.5],[-210.0,74.9,-35.4],[-210.0,76.3,-28.3],[-210.0,77.7,-21.3],[-210.0,79.1,-14.2],[-210.0,80.5,-7.1],[-210.0,81.4,0.0],[-210.0,81.0,7.2],[-210.0,79.6,14.3],[-210.0,78.1,21.3],[-210.0,76.5,28.4],[-210.0,75.0,35.4],[-210,69.6,42.5]],
];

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
    g.userData.home = new THREE.Vector3(0, LIFT - p[1], -p[0]);
    g.position.copy(g.userData.home);
  }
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
  for (const k of names) root.add(pivots[k]);

  // 소모품: 고무줄 (부품표와 개수에 넣지 않음, 규칙 10.9). 손가락을 접는 넷: 첫 마디 뒤의 꼬리에서 손등 위의 걸이 봉으로. 늘 접는 쪽으로 당긴다
  const props = new THREE.Group(), BM = new THREE.MeshStandardMaterial({ color: 0xe0457b, roughness: 0.7 }), TAIL = [-10, 5], PEG = [-30, -60];
  const bands = FZ.map((z0, i) => {
    const m = new THREE.Mesh(new THREE.BufferGeometry(), BM); m.userData.z = [z0 + 10.2, z0 + 10.2]; m.castShadow = true; props.add(m); return m;
  });
  for (const w of WRAPS) {      // 갈비의 양옆으로 갈라져 지나는 고리
    const n = w.length - 1, pts = [], put = (k, side, r, up = 0) => pts.push(new THREE.Vector3(-w[k][2], LIFT - w[k][1] + up, -(w[k][0] + side * r)));
    for (const side of [1, -1]) {
      const a = side > 0 ? 0 : n, b = n - a, d = Math.sign(b - a);
      put(a, side, 3.9); for (let k = a + d; k !== b; k += d) put(k, side, 5.4); put(b, side, 3.9); put(b, 0, 0, 3.9);
    }
    const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true, 'centripetal'), 160, 0.9, 8, true), BM); m.castShadow = true; props.add(m);
  }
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
  const now = { ...REST, f: [...REST.f] };
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 지금 값(now)대로 모든 묶음을 놓는다
  const turn = (P, k) => P[k].a - P0[k].a;
  function place() {
    const P = poses(now);
    for (const k of names) {
      const g = pivots[k], [u, v] = P[k].p;
      g.position.set(0, LIFT - v, -u);
      g.rotation.x = -turn(P, k) * DEG;
    }
    const horn = (i, a) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = a * DEG; };      // 부품 차례: 세 손가락 서보(왼쪽을 봄), 검지 서보
    horn(0, -turn(P, 'hornA')); horn(1, turn(P, 'hornI'));
    now.f.forEach((t, i) => band(bands[i], t)); ringThumb(P);
    props.visible = propsOn && explode < 0.0001;
    moved();
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), deg = (k) => FINGER.open + (FINGER.fist - FINGER.open) * clamp(k, 0, 1);
  /** 여럿을 한꺼번에: index(검지와 엄지) · others = 0 폄 ~ 1 접음. stop = 물건에 닿아 멈춘 각 [새끼, 약지, 중지, 검지] (봉만 더 앞으로 간다) */
  const setAll = ({ index, others, stop }) => {
    if (others !== undefined) now.armA = deg(others);
    if (index !== undefined) now.armI = deg(index);
    now.f = [now.armA, now.armA, now.armA, now.armI].map((t, i) => Math.min(t, stop?.[i] ?? 99));
    place();
  };
  /** 검지와 엄지 (서보 1) · 중지와 약지와 새끼 (서보 2): 0 폄 ~ 1 접음 */
  const setIndex = (k) => setAll({ index: k }), setOthers = (k) => setAll({ others: k });
  /** 검지와 엄지로 집기: 검지가 엄지와 만나는 자리 (setIndex 값) */
  const PINCH_AT = (PINCH.t - FINGER.open) / (FINGER.fist - FINGER.open);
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
  function reset() { explode = 0; Object.assign(now, REST, { f: [...REST.f] }); place(); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setIndex, setOthers, setAll, showProps, setExplode, showBolts, setGuides, setHidden, reset,
    LIFT, PINCH_AT, props,
    get: () => ({ ...now, f: [...now.f] }),
    count: ASSEMBLY.length,
  };
}
