import * as THREE from 'three';
import { loadModules } from '../eagle/assemble.js';
import { createGuideLines } from './render.js';
import { BOLT_PITCH } from './solver.js';
import { mergeStatic } from './merge.js';

// 바퀴 넷 달린 작은 차의 공용 조립기 (몬스터 버기카 · 아이스크림 트럭. 도면: tools/small_car_lib.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦)
// - 바퀴(wheelFL · wheelFR · wheelRL · wheelRR)는 저마다 모터 축에 바로 달렸고, 왼쪽 둘과 오른쪽 둘이 함께 돈다
// - 바퀴 말고 움직이는 묶음(입, 아이스크림)은 TRACK.pivots의 축 자리에 둔 그룹이다. TRACK.turns에 축과 도는 쪽을 적는다

const TWO_PI = Math.PI * 2, DEG = Math.PI / 180;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3']);
// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도)
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const hideDemo = (obj) => obj.traverse((o) => { if (o !== obj && o.userData?.noBounds) o.visible = false; });
const unit = (v) => new THREE.Vector3(...v).normalize();

function buildStatic(a, mods, shared) {
  const key = `${a.id}|${a.length || ''}`;
  if (!shared.has(key)) {
    const model = mods[a.id].build();
    hideDemo(model.object3d);
    if (a.length) model.handles?.setLength?.(a.length);
    shared.set(key, mergeStatic(model.object3d));
  }
  return shared.get(key).clone();
}

function placePart(a, mods, shared) {
  const holder = new THREE.Group();
  holder.userData = { name: a.n, id: a.id, sheet: a.s, fastener: !!a.fastener, up: [...a.up], expDir: a.exp ? [...a.exp] : null };
  let handles = null;
  if (shared && STATIC_IDS.has(a.id)) holder.add(buildStatic(a, mods, shared));
  else {
    const model = mods[a.id].build();
    hideDemo(model.object3d);
    if (a.length) model.handles?.setLength?.(a.length);
    holder.add(model.object3d);
    handles = model.handles || null;
  }
  const Y = unit(a.up);
  if (a.xdir) {
    const X = unit(a.xdir);
    holder.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Y, new THREE.Vector3().crossVectors(X, Y)));
  } else holder.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), Y);
  holder.position.set(...a.o);
  return { holder, handles };
}

// 분해 보기: 도면 번호마다 로봇 가운데에서 벗어난 쪽으로 밀어낸다
function autoExplode(list) {
  const all = new THREE.Vector3(), sum = {}, v = new THREE.Vector3();
  for (const a of list) {
    all.add(v.set(...a.c));
    const s = sum[a.s] ??= { p: new THREE.Vector3(), n: 0 };
    s.p.add(v); s.n++;
  }
  all.divideScalar(list.length);
  return Object.fromEntries(Object.entries(sum).map(([k, s]) => [k, s.p.divideScalar(s.n).sub(all).multiplyScalar(0.5).toArray()]));
}

export async function buildSmallCar(ASSEMBLY, TRACK, loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group(), groups = {}, order = {}, items = [], pivots = {}, hubs = [];
  const shared = merge ? new Map() : null;
  for (const [k, pos] of Object.entries(TRACK.pivots)) { const g = pivots[k] = new THREE.Group(); g.position.set(...pos); }

  const explodeDir = { ...autoExplode(ASSEMBLY), ...TRACK.explode };
  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    const spin = (handles?.hub || handles?.hubs?.[0]?.hub)?.userData?.spin;
    if (a.role && spin) hubs.push({ spin, role: a.role, side: Math.sign(a.o[0]) });
    (order[a.s] ??= []).push(h);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.group) { parent = pivots[a.group]; h.position.sub(parent.position); }
    parent.add(h);
    const expW = new THREE.Vector3(...explodeDir[a.s]);
    if (a.exp && a.fastener) {
      const dir = unit(a.exp), proj = expW.dot(dir);
      if (proj < 0) expW.addScaledVector(dir, -proj);
      expW.addScaledVector(dir, 30);
    } else if (a.exp) expW.add(new THREE.Vector3(...a.exp));
    items.push({ h, a, parent, p0: h.position.clone(), q0: h.quaternion.clone(), expW, fastener: !!a.fastener });
  }
  for (const g of [...Object.values(groups), ...Object.values(pivots)]) root.add(g);
  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true, rolled = [0, 0];
  const hidden = {}, turned = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion(), yAxis = new THREE.Vector3(0, 1, 0);
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  // 바퀴: dl · dr = 왼쪽 · 오른쪽이 굴러간 거리(mm, + = 앞으로)
  function setWheels(dl, dr) {
    rolled = [dl, dr];
    for (const k of Object.keys(pivots)) if (k.startsWith('wheel')) pivots[k].rotation.x = -(k.endsWith('R') ? dr : dl) / TRACK.wheelR;
    for (const s of hubs) if (s.role.startsWith('wheel')) s.spin.rotation.y = -(s.side > 0 ? dr : dl) / TRACK.wheelR * s.side;
    if (explode > 0.0001) applyPose();
  }
  // 입 · 아이스크림: 조립한 자세에서 deg°만큼
  function setTurn(name, deg) {
    const t = TRACK.turns[name];
    turned[name] = deg;
    pivots[name].rotation[t.axis] = deg * t.sign * DEG;
    for (const s of hubs) if (s.role === name) s.spin.rotation.y = deg * t.sign * (t.hub || 1) * DEG;
    if (explode > 0.0001) applyPose();
  }

  function applyPose() {
    const t = explode, showBolts = boltsPref || t > 0.001, segs = [];
    root.updateMatrixWorld(true);
    for (const it of items) {
      const vis = it.h.visible = !hidden[it.a.s] && (!it.fastener || showBolts);
      it.h.position.copy(it.p0);
      it.h.quaternion.copy(it.q0);
      if (t <= 0.0001) continue;
      it.parent.getWorldQuaternion(invQ).invert();
      it.h.position.add(locOff.copy(it.expW).multiplyScalar(t).applyQuaternion(invQ));
      if (it.fastener) it.h.quaternion.multiply(qSpin.setFromAxisAngle(yAxis, it.expW.length() * t / (BOLT_PITCH * 20) * TWO_PI));
      if (!guidesOn || !vis || it.expW.lengthSq() <= 4) continue;
      w0.copy(it.p0).applyMatrix4(it.parent.matrixWorld);
      w1.copy(it.h.position).applyMatrix4(it.parent.matrixWorld);
      if (w0.distanceToSquared(w1) > 1) segs.push([w0.x, w0.y, w0.z, w1.x, w1.y, w1.z]);
    }
    guide.update(segs);
  }
  function reset() {
    explode = 0;
    setWheels(0, 0);
    for (const k of Object.keys(TRACK.turns || {})) setTurn(k, 0);
    applyPose();
  }
  reset();
  return {
    root, groups, order, pivots, explodeDir, setWheels, setTurn, reset,
    setExplode(t) { explode = Math.max(0, Math.min(1, t)); applyPose(); },
    showBolts(on) { boltsPref = !!on; applyPose(); },
    setGuides(on) { guidesOn = !!on; applyPose(); },
    setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); },
    // 제자리에서 deg° 도는 데 필요한 만큼 바퀴를 굴린 거리 [왼, 오른] (+ = 오른쪽으로 돎)
    turnFor: (deg) => [TRACK.halfTrack * deg * DEG, -TRACK.halfTrack * deg * DEG],
    getWheels: () => [...rolled], getTurn: (k) => turned[k] || 0, count: ASSEMBLY.length,
  };
}
