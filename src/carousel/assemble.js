import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import { armAngle } from './linkage.js';

// 회전목마 조립 (도면: tools/carousel_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 회전 0°, 판을 기울인 상태 기준
// - 움직이는 묶음: rotor (허브 · 축 이음), arm1 ~ 4 (팔), roll1 ~ 4 (굴림 바퀴), link1 ~ 4 (위 링크), horse1 ~ 4 (말), plate (기울어진 판, 실험에서만)
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const C = TRACK.carousel;
const HALF_PI = Math.PI / 2;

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

export async function buildCarousel(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  pivot('rotor');
  pivot('plate').position.set(0, C.tiltY, 0);
  // 말 k가 phi에 있을 때 팔이 들린 각 q의 방향 틀: 바깥으로 뻗는 팔(X), 팔 위쪽(Y), 도는 쪽(Z)
  const frame = (phi, q, out) => {
    const c = Math.cos(phi), s = Math.sin(phi), cq = Math.cos(q), sq = Math.sin(q);
    return out.setFromRotationMatrix(new THREE.Matrix4().makeBasis(
      new THREE.Vector3(c * cq, sq, s * cq), new THREE.Vector3(-c * sq, cq, -s * sq), new THREE.Vector3(-s, 0, c)));
  };
  const arms = [0, 1, 2, 3].map((k) => {
    const g = { k: k + 1, phi: k * HALF_PI, inv: new THREE.Quaternion() };
    for (const n of ['arm', 'link', 'roll', 'horse']) g[n] = pivot(`${n}${k + 1}`);
    g.inv.copy(frame(g.phi, armAngle(g.phi, C), new THREE.Quaternion())).invert();
    return g;
  });
  function placeArm(g, turn, flat) {
    const phi = g.phi + turn, q = armAngle(phi, C, flat), c = Math.cos(phi), s = Math.sin(phi);
    const at = (o, r, y) => o.position.set(c * r, y, s * r);
    const cq = Math.cos(q), sq = Math.sin(q);
    frame(phi, q, g.arm.quaternion).multiply(g.inv);
    g.link.quaternion.copy(g.arm.quaternion);
    at(g.arm, C.pivotR, C.pivotY); at(g.link, C.pivotR, C.pivotY + C.link);
    at(g.roll, C.pivotR + C.rollA * cq + C.rollD * sq, C.pivotY + C.rollA * sq - C.rollD * cq);
    // 굴림: 판 위를 미끄러지지 않고 구름
    g.roll.quaternion.setFromAxisAngle(new THREE.Vector3(c * cq, sq, s * cq), turn * (C.pivotR + C.rollA) / C.rollR).multiply(g.arm.quaternion);
    at(g.horse, C.pivotR + C.arm * cq, C.pivotY + C.arm * sq);
    g.horse.rotation.y = -turn;
    g.rise = C.arm * sq;
  }
  for (const g of arms) placeArm(g, 0, false);

  const motorHubs = [];

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    // 모터 허브(모델 축 +Y)가 세계 위를 보면 +1, 아래를 보면 −1
    for (const { hub } of (a.id.startsWith('dc-motor') && handles?.hubs) || []) {
      const v = new THREE.Vector3(0, 1, 0).applyQuaternion(hub.quaternion.clone().premultiply(h.quaternion));
      motorHubs.push({ spin: hub.userData.spin, sign: Math.sign(v.y) });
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
  let turnDeg = 0, experiment = false;
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 말들이 돈 각도 (°, + = 말이 바라보는 쪽 = 위에서 볼 때 시계 방향). 끝없이 커져도 된다
  function setTurn(deg) {
    turnDeg = deg;
    const turn = deg * DEG;
    pivots.rotor.rotation.y = -turn;
    for (const m of motorHubs) m.spin.rotation.y = -m.sign * turn;
    for (const g of arms) placeArm(g, turn, experiment);
    moved();
    return arms.map((g) => g.rise);
  }

  // 실험: 판의 낮은 쪽 볼트를 L자의 위 구멍으로 옮겨 판을 평평하게 (부품은 같음)
  function setExperiment(on) {
    experiment = !!on;
    pivots.plate.position.y = experiment ? C.flatY : C.tiltY;
    pivots.plate.rotation.x = experiment ? C.tiltDeg * DEG : 0;
    return setTurn(turnDeg);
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
  function reset() { explode = 0; turnDeg = 0; setExperiment(false); applyPose(); }

  reset();
  return {
    root, groups, order, pivots,
    setTurn, setExperiment, setExplode, showBolts, setGuides, setHidden, reset,
    getTurn: () => turnDeg,
    getRises: () => arms.map((g) => g.rise),
    count: ASSEMBLY.length,
  };
}
