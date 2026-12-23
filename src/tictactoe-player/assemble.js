import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { BOARD, FEED, JAW, LIFT, PIECE, RAISE, REST, arm, cell, eyeAt, feed, gripAt, onBoard, poses, queue, readAt, toEye, toGrip, tray } from './linkage.js';

// 틱택토 두는 로봇 조립 (도면: tools/tictactoe_player_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 팔을 올리고 판이 평평한 자세 기준
// - 움직이는 묶음은 linkage.js의 poses()가 정한다: 받침판 plat과 평행 팔, 위팔 upL · upR, 긴 막대 barL · barR, 집게 lever, 놀이판 board, 밀판 slider, 말 p0 ~ p9
// - 말도 조립 부품이다 (규칙 10.9.5). 하나하나 따로 옮긴다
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

export async function buildTictactoePlayer(loadPart, onProgress, { merge = false } = {}) {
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
    const horn = (i, a) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = a * DEG; };      // 두 서보 모두 위를 본다
    horn(0, turn(P, 'upL')); horn(1, turn(P, 'upR'));
    moved();
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const set = (k, v) => { now[k] = v; place(); return v; };

  const mix = (a, b, k) => a + (b - a) * clamp(k, 0, 1);
  /** 두 서보의 각 (°, 오른쪽 0 · 사람 쪽 90). 두 막대가 만날 수 없는 각이면 그대로 두고 false */
  const setArm = (a, b) => { if (!arm(a, b)) return false; now.a = a; now.b = b; place(); return true; };
  /** 집게를 [x, d] 위에 / 색 센서의 창을 [x, d] 위에. 닿지 않으면 false */
  const setGrip = (x, d) => { const s = toGrip([x, d]); return !!s && setArm(s.a, s.b); };
  const setEye = (x, d) => { const s = toEye([x, d]); return !!s && setArm(s.a, s.b); };
  /** 받침판 (모터 1): 0 내림 ~ 1 올림 (크랭크 각이 고르게 도는 비율) */
  const setRaise = (k) => set('raise', mix(RAISE.down, RAISE.up, k));
  /** 집게 (모터 2): 0 폄 ~ 1 말의 기둥에 닿음 */
  const setJaw = (k) => set('jaw', mix(JAW.open, JAW.closed, k));
  /** 말 내주는 밀판 (모터 3): 0 뒤 ~ 1 다 민 자리 */
  const setFeed = (k) => set('feed', mix(FEED.back, FEED.push, k));
  /** 놀이판 (모터 4): 0 평평 ~ 1 다 기울임 */
  const setBoard = (k) => set('board', mix(BOARD.flat, BOARD.dump, k));
  /** 말 하나를 [x, d, h]에 (h = 밑면의 높이, 받침 윗면이 0), tilt = 판과 함께 기운 각. i = 0 ~ 4 노란 말, 5 ~ 9 흰 말 */
  const setPiece = (i, x, d, h, tilt = 0) => { now.pieces = now.pieces.map((p, j) => (j === i ? [x, d, h, tilt] : p)); place(); };
  /** 말을 놀이판 위에: [x, d] = 판이 평평할 때의 자리, lift = 판에서 뜬 높이. 지금 판이 기운 만큼 함께 기운다 */
  const setPieceOnBoard = (i, x, d, lift = 0) => { const t = tilt(), [e, h] = onBoard([d, BOARD.top + lift], t); setPiece(i, x, e, h, t); };
  const tilt = () => (poses(now).board.a + 90);
  /** 집은 말의 자리 [x, d, h]: 지금 팔 자세에서 집게가 문 말의 밑면 가운데 */
  const held = () => { const P = poses(now), [x, d] = gripAt(arm(now.a, now.b)); return [x, d - P.plat.p[2], BOARD.top + P.plat.p[1]]; };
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
    setArm, setGrip, setEye, setRaise, setJaw, setFeed, setBoard, setPiece, setPieceOnBoard, held, tilt, setExplode, showBolts, setGuides, setHidden, reset,
    cell, queue, tray, toGrip, toEye, readAt, gripAt, eyeAt, feedEdge: () => feed(now.feed).edge, PIECE, BOARD, FEED,
    get: () => ({ ...now }),
    count: ASSEMBLY.length,
  };
}
