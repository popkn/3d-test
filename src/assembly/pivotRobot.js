import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from './render.js';
import { BOLT_PITCH } from './solver.js';
import { mergeStatic } from './merge.js';

// 움직이는 묶음이 몇 개인 간단한 로봇을 만드는 공용 조립기 (상어 · 오리, 난이도 1)
// - 배치 목록(assembly.js)의 group마다 TRACK.pivots[group] = [x, y, z]에 피벗을 두고, 부품을 그 안에 넣는다
// - turn(묶음, 축, 각, 옮김)으로 묶음을 피벗에서 돌린다. 바퀴는 setWheels(왼, 오른)
// - TRACK.horns = { 서보 이름 앞부분: 묶음 } 이면 서보 축도 그 묶음과 함께 돈다 (turnHorn)
// - 전선은 만들지 않는다 (규칙 10.8)

const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

// 분해 보기: 도면 번호별로 밀어낼 방향 (mm). 로봇 중심에서 벗어난 쪽으로
function autoExplode(ASSEMBLY) {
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

export async function buildPivotRobot({ ASSEMBLY, TRACK, EXPLODE = {} }, loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  for (const [k, pos] of Object.entries(TRACK.wheels)) {
    const g = pivot(k); g.position.set(...pos); g.userData.side = Math.sign(pos[0]);
  }
  for (const [k, pos] of Object.entries(TRACK.pivots)) pivot(k).position.set(...pos);
  const home = Object.fromEntries(Object.keys(TRACK.pivots).map((k) => [k, pivots[k].position.clone()]));
  const horns = [];
  const driveHubs = [];

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'dc-motor-130-rs' && handles?.hubs?.[0]?.hub?.userData?.spin) {
      driveHubs.push({ spin: handles.hubs[0].hub.userData.spin, side: Math.sign(a.o[0]) });
    }
    if (a.id === 'servo-digital') horns.push({ name: a.n, arm: handles.arm });
    (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(parent.position);
    }
    parent.add(h);
    items.push({ h, a, parent, p0: h.position.clone(), q0: h.quaternion.clone() });
  }

  const sheetOff = { ...autoExplode(ASSEMBLY), ...EXPLODE };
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
  let rolled = [0, 0];
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  // 바퀴: dl · dr = 왼쪽 · 오른쪽이 굴러간 거리(mm, + = 앞으로)
  function setWheels(dl, dr) {
    rolled = [dl, dr];
    for (const k of Object.keys(TRACK.wheels)) {
      const g = pivots[k];
      g.rotation.x = -(g.userData.side > 0 ? dr : dl) / TRACK.wheelR;
    }
    for (const dh of driveHubs) dh.spin.rotation.y = -(dh.side > 0 ? dr : dl) / TRACK.wheelR * dh.side;
    if (explode > 0.0001) applyPose();
  }

  // 묶음을 피벗에서 축(x · y · z) 둘레로 deg° 돌린다. move = 피벗이 옮겨 간 거리 [x, y, z]
  function turn(k, axis, deg, move) {
    const g = pivots[k];
    g.rotation[axis] = deg * Math.PI / 180;
    if (move) g.position.copy(home[k]).add(w0.set(...move));
  }
  // 이름이 name으로 시작하는 서보의 흰 축을 deg° 돌린다 (서보의 위 방향 기준)
  function turnHorn(name, deg) {
    for (const h of horns) if (h.name.startsWith(name)) h.arm.rotation.y = deg * Math.PI / 180;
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
  // 제자리에서 deg° 도는 데 필요한 만큼 바퀴를 굴린 거리 [왼, 오른] (+ = 오른쪽으로 돎)
  const turnFor = (deg) => { const d = TRACK.halfTrack * deg * Math.PI / 180; return [d, -d]; };

  return {
    root, groups, order, pivots,
    setWheels, turnFor, turn, turnHorn, setExplode, showBolts, setGuides, setHidden,
    refresh: () => { if (explode > 0.0001) applyPose(); },
    settle: () => { explode = 0; setWheels(0, 0); applyPose(); },
    getWheels: () => [...rolled],
    count: ASSEMBLY.length,
  };
}
