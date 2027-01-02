import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from './render.js';
import { BOLT_PITCH } from './solver.js';
import { mergeStatic } from './merge.js';

// 간단한 로봇(난이도 1)이 함께 쓰는 조립 틀. 배치 목록(assembly.js)을 실측 origin · xdir · up으로 놓고, 분해 · 볼트 표시 · 가이드선을 맡는다.
// 로봇마다 다른 것은 움직이는 묶음(TRACK.pivots)과 그 묶음을 돌리는 함수뿐이다.
//   TRACK.pivots = { 묶음: [x, y, z] 또는 { at: [x, y, z], in: '부모 묶음' } }   (세계 좌표. 부모가 먼저 나와야 한다)
//   돌려주는 rig.pivots[묶음]의 rotation을 바꾼 뒤 rig.moved()를 부른다. rig.spins[부품 이름의 앞부분] = 모터 · 서보의 도는 축

const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);
// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합친다. 겹침 검사는 메시 하나하나를 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

function autoExplode(list) {
  const all = new THREE.Vector3(), sum = {}, v = new THREE.Vector3();
  for (const a of list) {
    v.set(...(a.c || a.o));
    all.add(v);
    const s = sum[a.s] ??= { p: new THREE.Vector3(), n: 0 };
    s.p.add(v); s.n++;
  }
  all.divideScalar(list.length);
  return Object.fromEntries(Object.entries(sum).map(([k, s]) => [k, s.p.divideScalar(s.n).sub(all).multiplyScalar(0.5).toArray()]));
}

const hideDemo = (obj) => obj.traverse((o) => { if (o !== obj && o.userData?.noBounds) o.visible = false; });

function setBasisQuat(q, xdir, up) {
  const X = new THREE.Vector3(...xdir).normalize(), Y = new THREE.Vector3(...up).normalize();
  q.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, Y, new THREE.Vector3().crossVectors(X, Y).normalize()));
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
    if (a.length && model.handles?.setLength) model.handles.setLength(a.length);
  }
  const holder = new THREE.Group();
  holder.userData = ud;
  holder.add(model.object3d);
  if (a.xdir && a.up) setBasisQuat(holder.quaternion, a.xdir, a.up);
  else if (a.up) holder.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(...a.up).normalize());
  holder.position.set(...a.o);
  return { holder, handles: model.handles || null };
}

export async function buildRig(ASSEMBLY, TRACK, loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {}, items = [], spins = {}, handlesOf = {};
  const shared = merge ? new Map() : null;

  const pivots = {}, at = {};
  for (const [k, p] of Object.entries(TRACK.pivots)) {
    const g = pivots[k] = new THREE.Group(), pos = new THREE.Vector3(...(Array.isArray(p) ? p : p.at)), dad = p.in && pivots[p.in];
    at[k] = pos;
    g.position.copy(pos);
    if (dad) g.position.sub(at[p.in]);
    (dad || root).add(g);
  }

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    const spin = (handles?.hubs?.[0]?.hub || handles?.hub)?.userData?.spin;
    if (spin) spins[a.n] = spin;
    if (handles) handlesOf[a.n] = handles;
    let parent = groups[a.s] ??= new THREE.Group();
    (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(at[a.group]);
    }
    parent.add(h);
    items.push({ h, a, parent, p0: h.position.clone(), q0: h.quaternion.clone() });
  }

  const sheetOff = { ...autoExplode(ASSEMBLY), ...TRACK.explode };
  for (const it of items) {
    const { a } = it;
    const expW = new THREE.Vector3(...(sheetOff[a.s] || [0, 0, 0]));
    if (a.exp) {
      if (a.fastener) {
        const dir = new THREE.Vector3(...a.exp).normalize(), proj = expW.dot(dir);
        if (proj < 0) expW.addScaledVector(dir, -proj);
        expW.addScaledVector(dir, 30);
      } else {
        expW.add(new THREE.Vector3(...a.exp));
      }
    }
    it.expW = expW;
    it.fastener = !!a.fastener;
    it.screw = !!a.fastener && FASTENER_IDS.has(a.id);
  }
  for (const g of Object.values(groups)) root.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true;
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0);
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  function applyPose() {
    const t = explode, showBoltNow = boltsPref || t > 0.001, segs = [];
    root.updateMatrixWorld(true);
    for (const it of items) {
      const vis = !hidden[it.a.s] && (!it.fastener || showBoltNow);
      it.h.visible = vis;
      it.h.position.copy(it.p0);
      it.h.quaternion.copy(it.q0);
      if (t <= 0.0001) continue;
      it.parent.getWorldQuaternion(invQ).invert();
      it.h.position.add(locOff.copy(it.expW).multiplyScalar(t).applyQuaternion(invQ));
      if (it.screw) it.h.quaternion.multiply(qSpin.setFromAxisAngle(Y, (it.expW.length() * t) / (BOLT_PITCH * 20) * TWO_PI));
      if (guidesOn && vis && it.expW.lengthSq() > 4) {
        w0.copy(it.p0).applyMatrix4(it.parent.matrixWorld);
        w1.copy(it.h.position).applyMatrix4(it.parent.matrixWorld);
        if (w0.distanceToSquared(w1) > 1) segs.push([w0.x, w0.y, w0.z, w1.x, w1.y, w1.z]);
      }
    }
    guide.update(segs);
  }

  const find = (map) => (name) => { const k = Object.keys(map).find((n) => n.startsWith(name)); if (!k) throw new Error(`없는 부품: ${name}`); return map[k]; };
  return {
    root, groups, order, pivots, count: ASSEMBLY.length,
    spin: find(spins), handles: find(handlesOf),
    moved() { if (explode > 0.0001) applyPose(); },
    clear() { explode = 0; applyPose(); },
    setExplode(t) { explode = Math.max(0, Math.min(1, t)); applyPose(); },
    showBolts(on) { boltsPref = !!on; applyPose(); },
    setGuides(on) { guidesOn = !!on; applyPose(); },
    setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); },
  };
}
