import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { LIFT, REST, poses } from './linkage.js';
import { buildCube, solved } from './cube.js';

// 세 손 큐브 로봇 조립 (도면: tools/cube_solver_v2_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 세 집게가 큐브를 잡은 때 기준
// - 움직이는 묶음은 linkage.js의 poses()가 정한다. 집게는 저마다 받침판(car · lift)에 얹혀 함께 움직인다
// - 전선은 만들지 않는다 (규칙 10.8). 큐브와 고무줄은 조립 부품이 아니라 따로 그린다 (규칙 10.9.6)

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

export async function buildCubeSolverV2(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const P0 = poses(), names = Object.keys(P0), world = (p) => new THREE.Vector3(p[0], LIFT + p[1], p[2]);
  const pivots = {};
  for (const k of names) {
    const g = pivots[k] = new THREE.Group();
    g.userData.home = world(P0[k].p);
    g.userData.in = P0[k].in;
  }
  const motors = [], servos = [], servoBy = [], servoDir = [];
  const extra = [];          // 실험에서 바꿔 끼우는 부품 (조립 순서에는 넣지 않음)
  for (const a of [...ASSEMBLY, ...EXPERIMENT]) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') { servos.push(handles); servoBy.push(a.role); servoDir.push(Math.sign(a.up[0] + a.up[1] + a.up[2])); }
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
    items.push({ h, a, handles, parent, p0: h.position.clone(), q0: h.quaternion.clone() });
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
  for (const k of names) (pivots[k].userData.in ? pivots[pivots[k].userData.in] : root).add(pivots[k]);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true;
  const now = { ...REST };
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 고무줄: 왼쪽 연결판을 조이는 둘과, 집게 가로판에 감은 것 (3D에만 그림)
  const rubber = new THREE.Group(), rubberMat = new THREE.MeshStandardMaterial({ color: 0xd9a066, roughness: 0.6 });
  rubber.name = 'rubber-band'; root.add(rubber);
  const loop = (pts, r, seg = 72) => { const path = new THREE.CurvePath(); pts.forEach((q, i) => path.add(new THREE.LineCurve3(q, pts[(i + 1) % pts.length]))); return new THREE.TubeGeometry(path, seg, r, 6, true); };
  const pulls = TRACK.bands.map((b) => { const m = new THREE.Mesh(new THREE.BufferGeometry(), rubberMat); m.castShadow = true; rubber.add(m); return { m, a: world(b.a), b: world(b.b) }; });
  const axisZ = new THREE.Vector3(0, 0, 1), down_ = new THREE.Vector3();
  function stretch(P) {
    for (const { m, a, b } of pulls) {                                   // 연결판의 걸이에서 바닥의 걸이까지 한 바퀴 두른 고무줄
      const g = pivots.lnkL, q = a.clone().sub(g.userData.home).applyAxisAngle(axisZ, turn(P, 'lnkL') * DEG).add(g.position), d = down_.copy(b).sub(q).normalize(), n = new THREE.Vector3(-d.y, d.x, 0).normalize(), R = 3.9, pts = [];
      for (let i = 0; i <= 8; i++) { const t = Math.PI * i / 8; pts.push(q.clone().addScaledVector(n, R * Math.cos(t)).addScaledVector(d, -R * Math.sin(t))); }
      for (let i = 0; i <= 8; i++) { const t = Math.PI * i / 8; pts.push(b.clone().addScaledVector(axisZ, -R * Math.cos(t)).add(new THREE.Vector3(Math.sign(d.x) * R * Math.sin(t), 0, 0))); }      // 아래 걸이는 서 있어 앞뒤로 두른다
      m.geometry.dispose(); m.geometry = loop(pts, 0.75, 96);
    }
  }
  const wraps = [];
  for (const [k, sgn, axis] of [['gripR', -1, 'x'], ['gripL', 1, 'x'], ['gripB', -1, 'y']]) {
    const f = axis === 'y' ? TRACK.faceB : TRACK.face, r = (f - 28.7) / 2, c = f - r - 0.05;      // 가로판과 큐브 사이를 채우는 굵기
    for (const w of [-8, -5.4, 5.4, 8]) {
      const P = [[c, -8.6], [f - 0.5, -9.8], [f + 2.1, -9.8], [f + 2.5, -8.6], [f + 2.5, 8.6], [f + 2.1, 9.8], [f - 0.5, 9.8], [c, 8.6]];
      const m = new THREE.Mesh(loop(P.map(([u, v]) => (axis === 'x' ? world([sgn * u, v, w]) : world([v, -u, w + TRACK.jz]))), r), rubberMat);
      m.castShadow = true; m.position.sub(pivots[k].userData.home); pivots[k].add(m); wraps.push(m);
    }
  }

  // 지금 값(now)대로 모든 묶음을 놓는다
  const turn = (P, k) => P[k].a - P0[k].a;
  function place() {
    const P = poses(now);
    for (const k of names) {
      const g = pivots[k], up = P0[k].in;
      g.position.copy(up ? g.userData.home.clone().sub(pivots[up].userData.home) : world(P[k].p));       // 얹힌 묶음은 받침과 함께 움직임
      g.rotation[P0[k].ax] = turn(P, k) * DEG;
    }
    for (const m of motors) m.spin.rotation.y = m.x * turn(P, m.by) * DEG;
    servos.forEach((h, i) => { const sp = h?.hub?.userData?.spin; if (sp) sp.rotation.y = turn(P, servoBy[i]) * servoDir[i] * DEG; });
    stretch(P);
    moved();
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const LIMIT = { left: [0, 1], right: [0, 1], low: [0, 1], turnL: [0, 93.5], turnR: [0, 183], turnB: [0, 183] };
  /** 여럿을 한꺼번에: left · right = 0 잡음 ~ 1 벌림, low = 0 올림 ~ 1 내림, turnL 0 눕힘 ~ 90 세움, turnR · turnB 0 ~ 180 (층을 돌릴 때는 3° 더 갔다가 돌아옴). 지킬 것은 부르는 쪽이 지킨다 */
  const setAll = (o) => { for (const k in LIMIT) if (o[k] !== undefined) now[k] = clamp(o[k], ...LIMIT[k]); place(); };
  // 큐브: s = 조각 26개의 상태, layer = 도는 층 'L' | 'R' | 'D'와 각 a, roll = 통째로 구른 각(왼쪽과 오른쪽 집게가 함께, turnL과 같은 방향), spin = 밑 집게가 통째로 돌린 각, x · y · z = 잡힌 자리에서 벗어난 거리
  const cube = buildCube(), HELD = { s: solved(), layer: null, a: 0, roll: 0, spin: 0, x: 0, y: 0, z: 0 };
  root.add(cube);
  let held = { ...HELD };
  const setCube = (c) => { held = { ...HELD, ...c }; cube.userData.show(held, LIFT); };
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

  function setExplode(t) { explode = Math.max(0, Math.min(1, t)); cube.visible = rubber.visible = explode < 0.001; for (const m of wraps) m.visible = rubber.visible; applyPose(); }
  function showBolts(on) { boltsPref = !!on; applyPose(); }
  function setGuides(on) { guidesOn = !!on; applyPose(); }
  function setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); }
  function reset() { explode = 0; Object.assign(now, REST); cube.visible = rubber.visible = true; for (const m of wraps) m.visible = true; setCube({}); place(); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setAll, setCube, cube, setExplode, showBolts, setGuides, setHidden, reset,
    LIFT, get: () => ({ ...now }), getCube: () => ({ ...held }),
    count: ASSEMBLY.length,
  };
}
