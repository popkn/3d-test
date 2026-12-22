import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import { fan, hornPoint, onFeather } from './linkage.js';

// 공작새 로봇 조립 (도면: tools/peacock_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 꼬리를 접은 자세 기준
// - 움직이는 묶음: horn (서보 허브 · 팔), rodR · rodL (미는 막대), IR ~ OL (깃 6장), MOR · MOL · MIR · MIL (깃끼리 잇는 막대), 바퀴 4개 (wheel_FL …)
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const T = TRACK.tail;
const WHEELS = TRACK.wheels;
const WHEEL_R = TRACK.wheelR;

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

export async function buildPeacock(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  const SIDE = { R: 1, L: -1 };
  // 서보 t°일 때 한쪽 깃의 각과 막대 네 개의 [시작점, 방향(라디안)]
  function solve(k, t, experiment) {
    const s = SIDE[k], deg = fan(k, t, T, experiment);
    const at = (f, r) => { const [x, y] = onFeather(T.pivots[f], r, deg[f]); return [s * x, y]; };
    const bar = (a, b) => ({ p: a, dir: Math.atan2(b[1] - a[1], b[0] - a[0]) });
    const mi = experiment ? T.miX : T.mi;
    return { deg, rod: bar(hornPoint(k, t, T), at('M', T.lever)), MO: bar(at('M', T.mo[0]), at('O', T.mo[1])), MI: bar(at('M', mi[0]), at('I', mi[1])) };
  }
  const rest = { R: solve('R', 0, false), L: solve('L', 0, false) };
  pivot('horn').position.set(T.servo[0], T.y + T.servo[1], 0);
  for (const k of ['R', 'L']) {
    for (const f of ['I', 'M', 'O']) pivot(f + k).position.set(SIDE[k] * T.pivots[f][0], T.y + T.pivots[f][1], 0);
    for (const b of ['rod', 'MO', 'MI']) pivot(b + k).position.set(rest[k][b].p[0], T.y + rest[k][b].p[1], T.spineZ);
  }

  for (const [k, w] of Object.entries(WHEELS)) {
    const g = pivot(k);
    g.position.set(...w.pivot);
    g.userData.side = w.side;
  }

  const driveHubs = [];
  const servos = [];

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos.push(handles);      // [꼬리]
    // 바퀴 모터 허브(모델 축 +Y)가 세계 X를 볼 때의 부호
    for (const { hub } of (a.id.startsWith('dc-motor') && handles?.hubs) || []) {
      const v = new THREE.Vector3(0, 1, 0).applyQuaternion(hub.quaternion.clone().premultiply(h.quaternion));
      driveHubs.push({ spin: hub.userData.spin, sign: Math.sign(v.x), side: Math.sign(a.o[0]) });
    }
    (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(parent.position);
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
  for (const g of Object.values(pivots)) root.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true;
  let tailDeg = 0, experiment = false, wheelDist = [0, 0];
  const hidden = {};
  const qFlip = new THREE.Quaternion(), vAxis = new THREE.Vector3();
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  const spin = (i, deg) => { const h = servos[i]?.hub?.userData?.spin; if (h) h.rotation.y = deg * DEG; };

  // 꼬리 서보 각도 (°, 0 = 접음, 49 = 폄). 돌려주는 값 = 좌우 깃 세 장씩의 각
  function setTail(t) {
    tailDeg = Math.max(0, Math.min(T.sweep, t));
    const out = {};
    pivots.horn.rotation.z = tailDeg * DEG;
    for (const k of ['R', 'L']) {
      const now = solve(k, tailDeg, experiment);
      for (const f of ['I', 'M', 'O']) pivots[f + k].rotation.z = -SIDE[k] * (now.deg[f] - rest[k].deg[f]) * DEG;
      for (const b of ['rod', 'MO', 'MI']) {
        const g = pivots[b + k], turn = now[b].dir - rest[k][b].dir;
        g.position.set(now[b].p[0], T.y + now[b].p[1], T.spineZ);
        g.rotation.set(0, 0, turn);
        // 실험: 안쪽 막대를 깃대 뒤로 뒤집음 (막대 방향을 축으로 반 바퀴)
        if (b === 'MI' && experiment) g.quaternion.multiply(qFlip.setFromAxisAngle(vAxis.set(Math.cos(rest[k][b].dir), Math.sin(rest[k][b].dir), 0), Math.PI));
      }
      out[k] = now.deg;
    }
    spin(0, tailDeg);
    moved();
    return out;
  }

  // 실험: 중간 깃과 안쪽 깃을 잇는 막대를 깃대 뒤로 옮겨 한 칸 위 구멍에 이음 (부품은 같음)
  function setExperiment(on) { experiment = !!on; return setTail(tailDeg); }

  // 바퀴: dl · dr = 왼쪽(M1) · 오른쪽(M2) 바퀴가 굴러간 거리(mm, + = 앞으로)
  function setWheels(dl, dr) {
    wheelDist = [dl, dr];
    const ang = (side) => -(side < 0 ? dl : dr) / WHEEL_R;
    for (const k of Object.keys(WHEELS)) pivots[k].rotation.x = ang(pivots[k].userData.side);
    for (const m of driveHubs) m.spin.rotation.y = m.sign * ang(m.side);
    moved();
  }

  function applyPose() {
    const t = explode;
    const showBoltNow = boltsPref || t > 0.001;
    root.updateMatrixWorld(true);
    const segs = [];
    for (const it of items) {
      const vis = !hidden[it.a.s] && (!it.fastener || showBoltNow);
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
  function reset() { explode = 0; setExperiment(false); setTail(0); setWheels(0, 0); applyPose(); }

  reset();
  return {
    root, groups, order, pivots,
    setTail, setExperiment, setWheels, setExplode, showBolts, setGuides, setHidden, reset,
    getTail: () => tailDeg,
    getFeathers: () => ({ R: fan('R', tailDeg, T, experiment), L: fan('L', tailDeg, T, experiment) }),
    getWheels: () => [...wheelDist],
    count: ASSEMBLY.length,
  };
}
