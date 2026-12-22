import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import ASSEMBLY, { TRACK } from './assembly.js';

// 배틀로봇 "썬더 해머" 조립 (도면: hammer/BLUEPRINT.md · tools/hammer_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦)
// - 움직이는 묶음: 바퀴 4개(wheel_FL · wheel_RL = M1, wheel_FR · wheel_RR = M2), 망치(hammer, 회전축 X)
// - 망치 각도: 앞 수평 0°, 위 +. 기본 자세(assembly.js 배치) = TRACK.restDeg(+90°)
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);
export const HAMMER = { rest: TRACK.restDeg, back: TRACK.backDeg, strike: TRACK.strikeDeg, stop: TRACK.stopDeg };

export const EXPLODE = {
  '01': [0, -30, 0],
  '02': [0, 0, 0],
  '03': [-20, 50, -20],
  '04': [30, 90, -40],
  '05': [0, 70, 30],
  '06': [0, 0, 0],
};

function hideDemo(obj) {
  obj.traverse((o) => { if (o !== obj && o.userData?.noBounds) o.visible = false; });
}

function setBasisQuat(q, xdir, up) {
  const X = new THREE.Vector3(...xdir).normalize();
  const Y = new THREE.Vector3(...up).normalize();
  const Z = new THREE.Vector3().crossVectors(X, Y).normalize();
  q.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Y, Z));
}

function placePart(a, mods) {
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
  const model = mods[a.id].build();
  hideDemo(model.object3d);
  if (a.id === 'support-spacer' && a.length && model.handles?.setLength) model.handles.setLength(a.length);
  const holder = new THREE.Group();
  holder.userData = ud;
  holder.add(model.object3d);
  if (a.xdir && a.up) setBasisQuat(holder.quaternion, a.xdir, a.up);
  else if (a.up) holder.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(...a.up).normalize());
  holder.position.set(...a.o);
  return { holder, handles: model.handles || null };
}

export async function buildHammer(loadPart, onProgress) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹. 바퀴는 축 X로, 망치는 축 X로 돈다
  const pivots = {};
  for (const [k, pos] of Object.entries(TRACK.wheels)) {
    const g = new THREE.Group(); g.position.set(...pos); g.userData.side = Math.sign(pos[0]);
    pivots[k] = g;
  }
  const hammer = new THREE.Group(); hammer.position.set(...TRACK.pivot);
  pivots.hammer = hammer;

  const driveHubs = [];
  let servoHub = null;

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods);
    const g = groups[a.s] ??= new THREE.Group();
    let parent = g;
    if (a.id === 'dc-motor-130-rs' && handles?.hubs?.[0]?.hub?.userData?.spin) {
      driveHubs.push({ spin: handles.hubs[0].hub.userData.spin, side: Math.sign(a.o[0]) });
    }
    if (a.id === 'servo-digital' && handles?.hubs?.[0]?.hub?.userData?.spin) servoHub = handles.hubs[0].hub.userData.spin;
    (order[a.s] ??= []).push(h);
    if (a.group && pivots[a.group]) {
      parent = pivots[a.group];
      h.position.sub(parent.position);
    }
    parent.add(h);

    const po = EXPLODE[a.s] || [0, 0, 0];
    const expW = new THREE.Vector3(...po);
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
    items.push({
      h, a, parent,
      p0: h.position.clone(), q0: h.quaternion.clone(), expW,
      fastener: !!a.fastener,
      spinAxisLocal: isThread ? new THREE.Vector3(0, 1, 0) : null,
    });
  }
  for (const k of ['wheel_FL', 'wheel_RL', 'wheel_FR', 'wheel_RR']) groups['02'].add(pivots[k]);
  groups['04'].add(hammer);
  for (const g of Object.values(groups)) root.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true, hammerDeg = HAMMER.rest;
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  // 망치 각도 (앞 수평 0°, 위 +). 서보 허브도 같이 돈다
  function setHammer(deg) {
    hammerDeg = Math.max(HAMMER.stop, Math.min(HAMMER.back, deg));
    const a = (hammerDeg - HAMMER.rest) * DEG;
    hammer.rotation.x = a;
    if (servoHub) servoHub.rotation.y = a;   // 서보 축 = 모델 +Y = 월드 +X (망치와 같은 축)
    if (explode > 0.0001) applyPose();
    return hammerDeg;
  }

  // 바퀴: dl · dr = 왼쪽 · 오른쪽이 굴러간 거리(mm, + = 앞으로)
  function setWheels(dl, dr) {
    for (const [k, g] of Object.entries(pivots)) {
      if (k === 'hammer') continue;
      const d = g.userData.side > 0 ? dr : dl;
      g.rotation.x = -d / TRACK.wheelR;
    }
    for (const dh of driveHubs) dh.spin.rotation.y = -(dh.side > 0 ? dr : dl) / TRACK.wheelR * dh.side;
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
  function reset() { setWheels(0, 0); setHammer(HAMMER.rest); explode = 0; applyPose(); }

  setHammer(HAMMER.rest);
  setWheels(0, 0);
  applyPose();
  return {
    root, groups, order, hammer, pivots,
    setHammer, setWheels, setExplode, showBolts, setGuides, setHidden, reset,
    getHammer: () => hammerDeg,
    count: ASSEMBLY.length,
  };
}
