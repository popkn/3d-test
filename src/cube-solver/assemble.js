import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { buildCube, run } from './cube.js';
import { FLIP, LIFT, PARK, REST, STROKE, TRAY, WALL, poses } from './linkage.js';

// 큐브 맞추는 로봇 조립 (도면: tools/cube_solver_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 벽을 열고 팔을 내린 자세 기준
// - 움직이는 묶음은 linkage.js의 poses()가 정한다: 접시 tray, 넘기는 팔 flip과 끝의 발톱 claw, 옆 벽 wallF(앞) · wallB(뒤), 색 센서 팔 scan, 밀대 push와 크랭크 · 막대
// - 전선은 만들지 않는다 (규칙 10.8). 큐브는 조립 부품이 아니라 cube.js가 따로 그린다 (규칙 10.9.6)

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

export async function buildCubeSolver(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const P0 = poses(), names = Object.keys(P0);
  const world = ([x, y, z]) => [x, y + LIFT, z];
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

  // 지금 값(now)대로 모든 묶음을 놓는다
  const turn = (P, k) => P[k].a - P0[k].a;
  function place() {
    const P = poses(now);
    for (const k of names) { pivots[k].position.set(...world(P[k].p)); pivots[k].rotation[P[k].axis] = turn(P, k) * DEG; }
    for (const m of motors) m.spin.rotation.y = m.x * turn(P, m.by) * DEG;
    const horn = (i, a) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = a * DEG; };      // 서보 1은 위, 서보 2는 뒤(+z)를 본다
    horn(0, turn(P, 'tray')); horn(1, turn(P, 'flip'));
    moved();
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const set = (k, v) => { now[k] = v; place(); return v; };

  /** 접시 (서보 1): 가운데에서 도는 각 (°, 위에서 보아 반시계가 +) */
  const setTray = (deg) => set('tray', clamp(deg, -TRAY.max - TRAY.over, TRAY.max + TRAY.over));
  /** 넘기는 팔 (서보 2): 쉬는 20° ~ 다 넘긴 82°. fold = 발톱이 접힌 각 (돌아올 때 큐브 위를 넘음. linkage.js folded) */
  const setFlip = (deg, fold = 0) => { now.fold = clamp(fold, 0, 90); return set('flip', clamp(deg, FLIP.rest, FLIP.end)); };
  /** 옆 벽 (모터 1 · 2): 0 열림 ~ 1 닫힘 */
  const setWall = (front, back = front) => { const f = (k) => WALL.open + (WALL.closed - WALL.open) * clamp(k, 0, 1); now.wallF = f(front); now.wallB = f(back); place(); };
  /** 색 센서 팔 (모터 3)의 크랭크 각 (°). PARK.front · PARK.back = 비킨 자리 */
  const setScan = (deg) => set('scan', deg);
  /** 밀대 (모터 4)의 크랭크 각 (°). STROKE.back = 뒤, STROKE.front = 다 민 자리 */
  const setPush = (deg) => set('push', deg);
  /** 큐브의 자세 (cube.js의 run().at(t).cube) */
  const setCube = (c) => cube.userData.show(c, LIFT);
  /** 동작의 차례(cube.js의 run)를 t(0 ~ length)만큼 진행한 모습 */
  function setRun(r, t) { const q = r.at(t); Object.assign(now, { tray: q.robot.tray, flip: q.robot.flip, fold: q.robot.fold, scan: q.robot.scan, push: q.robot.push }); setWall(q.robot.wall); setCube(q.cube); }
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

  function setExplode(t) { explode = Math.max(0, Math.min(1, t)); cube.visible = explode < 0.001; applyPose(); }
  function showBolts(on) { boltsPref = !!on; applyPose(); }
  function setGuides(on) { guidesOn = !!on; applyPose(); }
  function setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); }
  function reset() { explode = 0; Object.assign(now, HOME); cube.visible = true; setCube(START); place(); applyPose(); }

  // 큐브 (규칙 10.9.6). 조립 부품이 아니라서 items · order · count에 넣지 않는다. 분해 보기에서는 감춘다
  const cube = buildCube(), START = run([], { loaded: false }).at(0).cube;
  root.add(cube);

  reset();
  return {
    root, groups, order, extra, pivots,
    setTray, setFlip, setWall, setScan, setPush, setCube, setRun, cube, PARK, STROKE, setExplode, showBolts, setGuides, setHidden, reset,
    get: () => ({ ...now }),
    count: ASSEMBLY.length,
  };
}
