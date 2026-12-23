import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { FRAMES, HOLD, MEAN, REST, THUMB, FINGERS, drive, gap, pinAt, poses, seat, thumbMin, yaw, ROLLER } from './linkage.js';

// 만능 로봇 손 조립 (도면: tools/feeling_hand_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 손목 수평, 손을 편 자세 기준
// - 움직이는 묶음의 이름 · 자리 · 붙어 있는 곳은 linkage.js의 poses()가 정한다. 손(hand) 안에 손가락 넷(A 검지 · B 중지 · C 약지 · D 새끼)의 마디, 캠축(cam), 받침틀(frame), 엄지를 실은 회전판(turn)이 있다
// - 잡을 롤러 두 개(큰 · 작은)는 setRoller로 하나씩 보인다 (부품 swap = thick · thin, 진짜 부품으로 만듦). 캠 핀의 자리는 setPins로 바꾼다 (swap = wave · pair). 전선은 만들지 않는다 (규칙 10.8)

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

export async function buildFeelingHand(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const P0 = poses(), names = Object.keys(P0);
  const world = ([u, v, x]) => [x, v, -u];
  const LIFT_Y = TRACK.lift, pivots = {};
  for (const k of names) {
    const g = pivots[k] = new THREE.Group(), p = world(P0[k].p);
    g.userData.home = new THREE.Vector3(p[0], p[1] + LIFT_Y, p[2]);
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
      motors.push({ spin: hub.userData.spin, x: v.x + v.y, by: a.role });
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
  const turn = (P, k) => (P[k].a - P0[k].a) * (P[k].axis === 'up' ? -1 : 1);      // 축(+X · +Y)을 따라 본 도는 각
  function place() {
    if (now.roller) now.palm = 1; else now.palm = 0;
    now.fingers = FINGERS.map((_, i) => drive(now.frame, pinAt(now.cam, i, now.pins)).a);      // 손가락 넷의 첫 마디 (°)
    now.touching = !!now.roller && Math.abs(yaw(now.yaw).a) < 3 && gap(now.thumb, seat(Math.max(...now.fingers), ROLLER[now.roller]), ROLLER[now.roller]).d < 0.05;
    const P = poses(now);
    for (const k of names) {
      const g = pivots[k], q = P[k], p = world(q.p);
      g.position.set(p[0], p[1] + LIFT_Y, p[2]);
      if (q.in) g.position.sub(pivots[q.in].userData.home);
      if (q.axis === 'up') g.rotation.y = turn(P, k) * DEG; else g.rotation.x = turn(P, k) * DEG;
    }
    for (const m of motors) m.spin.rotation.y = m.x * turn(P, m.by) * DEG;
    // 서보 1은 받침틀을 당기고, 서보 2는 엄지를 굽힌다. 두 축 모두 +X를 본다
    [turn(P, 'pull'), turn(P, 'th1')].forEach((d, i) => { const horn = servos[i]?.hub?.userData?.spin; if (horn) horn.rotation.y = d * DEG; });
    moved();
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const set = (k, v) => { now[k] = v; place(); return v; };

  const setFrame = (deg) => set('frame', clamp(deg, FRAMES.tight, FRAMES.open));   // 받침틀 (°, FRAMES.open 폄 ~ thick 잡음 ~ tight 꽉): 네 손가락을 함께
  const setCam = (deg) => set('cam', deg);                                          // 캠축 (°): 0 검지 · 90 중지 · 180 약지 · 270 새끼가 접힘, MEAN = 네 손가락이 고르게
  const setThumb = (deg) => set('thumb', clamp(deg, thumbMin(yaw(now.yaw).a), THUMB.open));      // 엄지 서보 (°, 80 폄 ~ 20 굽힘. 옆으로 돌리면 38까지)
  const setYaw = (deg) => { now.thumb = Math.max(now.thumb, thumbMin(yaw(deg).a)); return set('yaw', deg); };      // 엄지 옆 돌리기 크랭크 (°)
  const setWrist = (deg) => set('wrist', deg);                                      // 손목 크랭크 (°, 0 내림 ~ 180 듦)
  /** 캠 핀의 자리: 'wave' 하나씩 · 'pair' 둘씩 (실험) */
  function setPins(kind) { now.pins = kind === 'pair' ? 'pair' : 'wave'; place(); applyPose(); return now.pins; }
  const shown = (a) => !a.swap || a.swap === now.roller || a.swap === now.pins;
  // 롤러 올리기: 'thick' · 'thin' · null. 손바닥 지렛대가 눌린다. 엄지가 닿아 있는지는 get().touching
  function setRoller(kind) { set('roller', kind || null); applyPose(); return now.roller; }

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
    setFrame, setCam, setThumb, setYaw, setWrist, setRoller, setPins, FRAMES, HOLD, MEAN, setExplode, showBolts, setGuides, setHidden, reset,
    get: () => ({ ...now }),
    count: ASSEMBLY.length,
  };
}
