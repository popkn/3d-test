import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { AIMS, BAND, CRANK0, DECK, FORCE, FORCES, LIFT, RACK, REST, ROCK, TILT, TURN, band, poses, rocker } from './linkage.js';
import { PLANE, createBand, createPlane } from './plane.js';

// 종이비행기 날리는 로봇 조립 (도면: tools/plane_launcher_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 팔이 곧게 서고, 손가락은 펴고, 엄지는 접고, 깃발은 곧게 선 때 기준
// - 움직이는 묶음은 linkage.js의 poses()가 정한다. 팔(arm)에 두 손가락 묶음(f1, f2)과 엄지(thumb)가 붙어 있다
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

export async function buildPlaneLauncher(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const tilt = new THREE.Group();          // 앞발이 높아 로봇 전체가 위를 봄
  tilt.rotation.x = TILT * DEG; tilt.position.y = 145 * Math.sin(TILT * DEG);
  root.add(tilt);
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const P0 = poses(), names = Object.keys(P0);
  const pivots = {};
  for (const k of names) {
    const g = pivots[k] = new THREE.Group(), p = P0[k].p;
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
  for (const g of Object.values(groups)) tilt.add(g);
  for (const k of names) if (!P0[k].in) tilt.add(pivots[k]);

  // 소모품: 고무줄과 비행기 네 대 (부품표와 개수에 넣지 않음, 규칙 10.9.6). 화면에 보이는 물건일 뿐이라 겹침 검사도 하지 않는다
  const props = new THREE.Group(), rubber = createBand({ side: FORCE.side, finger: BAND.finger, height: BAND.h + LIFT });
  const planes = [0xffffff, 0xffe08a, 0xa8d8ff, 0xffb3b3].map((c) => createPlane(c));
  props.add(rubber.mesh, ...planes);
  props.position.sub(pivots.turn.userData.home); pivots.turn.add(props);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let propsOn = true, explode = 0, boltsPref = true, guidesOn = true;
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
      g.position.copy(v3.set(...q.p));
      if (q.in) g.position.sub(pivots[q.in].userData.home);
      g.rotation[q.axis] = turn(P, k) * DEG;
    }
    // DC 모터: 허브(모델 축 +Y)가 보는 쪽으로 돈 각. 승강기 바퀴는 기둥을 물어 굴린다
    const spin = { pull: turn(P, 'crank'), liftL: turn(P, 'wheelL'), liftR: turn(P, 'wheelR') };
    for (const m of motors) m.spin.rotation.y = m.x * spin[m.by] * DEG;
    const horn = (i, a) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = a * DEG; };      // 부품 차례: 힘 서보 1, 좌우 서보 2
    horn(0, turn(P, 'horn1')); horn(1, -turn(P, 'horn2'));
    rubber.set(-(FORCE.post + now.force), -band(now.crank, FORCE.post + now.force));
    planes.forEach(putPlane);
    moved();
  }
  // 비행기 i (0 = 맨 아래 칸): 'shelf' 받침에 놓임(판에 닿으면 판에 앉음) · { f, h, s, pitch, yaw, roll } 날아가는 자리 (돌림판에서 본 홈 앞 벽, mm와 °) · null 없음
  const plane = [0, 1, 2, 3].map(() => 'shelf');
  function putPlane(m, i) {
    const q = plane[i];
    m.visible = !!q && propsOn && explode < 0.0001;
    if (!q) return;
    const shelf = RACK.low + RACK.travel * now.rack + RACK.pitch * i + RACK.top - PLANE.keel;
    const { f, h, s = 0, pitch = 0, yaw = 0, roll = 0 } = q === 'shelf' ? { f: BAND.wall, h: Math.max(shelf, DECK) } : q;
    m.visible &&= q !== 'shelf' || shelf > DECK - 6;               // 받침이 판 밑으로 내려가면 비행기는 이미 날아간 뒤
    m.position.set(-s, h + LIFT, -f);
    m.rotation.set(pitch * DEG, yaw * DEG, roll * DEG, 'YXZ');
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  /** 크랭크 (모터 1 · 2): 조립 자세에서 돈 각 (°). 한 바퀴 = 한 발 */
  const setCrank = (a) => { now.crank = CRANK0 + a; place(); };
  /** 힘 (서보 1): 0 약함 ~ 15 셈. 고무줄 기둥이 앞으로 감 */
  const setForce = (k) => { now.force = -18 + 36 * clamp(k, 0, FORCES - 1) / (FORCES - 1); place(); };
  /** 승강기 (모터 3 · 4): 0 가장 낮음 ~ 1 가장 높음 */
  const setRack = (k) => { now.rack = clamp(k, 0, 1); place(); };
  /** 좌우 (서보 2): 돌림판의 각 (°), + = 왼쪽 */
  const setTurn = (a) => { now.turn = clamp(a, -TURN.max, TURN.max); place(); };
  /** 넷을 한꺼번에. 값은 위 함수들과 같다. 앱은 화면마다 이것을 한 번만 부른다 (고무줄을 한 번만 다시 그림) */
  const setAll = ({ crank, force, rack, turn: t }) => {
    now.crank = CRANK0 + crank; now.force = -18 + 36 * clamp(force, 0, FORCES - 1) / (FORCES - 1);
    now.rack = clamp(rack, 0, 1); now.turn = clamp(t, -TURN.max, TURN.max); place();
  };
  /** 비행기 i의 자리. 'shelf' · { f, h, s, pitch, yaw, roll } · null */
  const setPlane = (i, q) => { plane[i] = q; putPlane(planes[i], i); };
  /** 비행기 i를 판에 앉히는 승강기 자리 (setRack 값). i = -1: 기다리는 자리 */
  const rackFor = (i) => (i < 0 ? 1 : (DECK + 20 - RACK.top - RACK.low - RACK.pitch * i) / RACK.travel);
  const showProps = (on) => { propsOn = !!on; rubber.mesh.visible = propsOn; planes.forEach(putPlane); };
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
        locOff.copy(it.expW).multiplyScalar(t).applyQuaternion(tilt.quaternion).applyQuaternion(invQ);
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
    rubber.mesh.visible = propsOn && t <= 0.0001; planes.forEach(putPlane);
  }

  function setExplode(t) { explode = Math.max(0, Math.min(1, t)); applyPose(); }
  function showBolts(on) { boltsPref = !!on; applyPose(); }
  function setGuides(on) { guidesOn = !!on; applyPose(); }
  function setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); }
  function reset() { explode = 0; plane.fill('shelf'); Object.assign(now, HOME); place(); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setCrank, setForce, setRack, setTurn, setAll, setPlane, rackFor, showProps, setExplode, showBolts, setGuides, setHidden, reset,
    AIMS, BAND, DECK, FORCE, FORCES, LIFT, PLANE, RACK, ROCK, TILT, TURN, props, planes, rocker: () => rocker(now.crank),
    get: () => ({ ...now }),
    count: ASSEMBLY.length,
  };
}
