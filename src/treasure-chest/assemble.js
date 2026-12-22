import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import { solveChest } from './linkage.js';

// 보물상자 조립 (도면: tools/treasure_chest_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 모두 기본 자세 기준
// - 움직이는 묶음: crank (서보 허브 · 돌리는 막대), rodLid · rodTray (미는 막대), lid (뚜껑), tray (보물 받침)
// - 경첩(hinge-3x3)은 bend(°)만큼 접고, bendBy가 있으면 그 묶음을 따라 접힌다
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const CHEST = TRACK.chest;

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

export async function buildTreasureChest(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  const rest = solveChest(0, CHEST);
  pivot('crank').position.set(0, CHEST.crank[1], CHEST.crank[0]);
  for (const [k, rod] of [['lid', 'rodLid'], ['tray', 'rodTray']]) {
    pivot(k).position.set(0, CHEST[k].axis[1], CHEST[k].axis[0]);
    pivot(rod).position.set(0, rest[k].pin[1], rest[k].pin[0]);
  }

  const hinges = [];
  let lidServo = null;

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') lidServo = handles;
    if (handles?.pivot && a.bend !== undefined) {
      hinges.push({ pivot: handles.pivot, by: a.bendBy, bend: a.bend });
      handles.pivot.rotation.z = a.bend * DEG;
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
  let servoDeg = 0;
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  // 실험: 왼쪽 뚜껑 경첩(띠 · 볼트까지)을 뗀다. 뚜껑은 오른쪽 경첩에만 매달려 왼쪽이 처진다.
  // 처지는 각(TWIST)은 눈에 보이게 정한 어림값이고 힘으로 계산한 값이 아니다
  const TWIST = 4;
  const leftHinge = new Set(items.filter(({ a }) => a.n.startsWith('뚜껑 경첩') && a.o[0] < 0));
  const hingeX = items.find(({ a }) => a.id === 'hinge-3x3' && a.bendBy === 'lid' && a.o[0] > 0).a.o[0];
  const lidPos = pivots.lid.position.clone(), sag = new THREE.Vector3();
  const qTilt = new THREE.Quaternion(), X_AXIS = new THREE.Vector3(1, 0, 0);
  let experiment = false;

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 서보 각도 (°, 0 = 닫힘, 40 = 열림). 뚜껑과 보물 받침이 함께 움직인다. TRACK.chest의 범위 안으로 자른다
  function setLid(deg) {
    servoDeg = Math.max(CHEST.minDeg, Math.min(CHEST.maxDeg, deg));
    const s = solveChest(servoDeg, CHEST);
    pivots.crank.rotation.x = -servoDeg * DEG;
    for (const [k, rod] of [['lid', 'rodLid'], ['tray', 'rodTray']]) {
      const open = s[k].open - rest[k].open;
      pivots[k].rotation.x = -CHEST[k].side * open * DEG;
      pivots[rod].position.set(0, s[k].pin[1], s[k].pin[0]);
      pivots[rod].rotation.set(-(s[k].rod - rest[k].rod), 0, 0);
      // 뚜껑 경첩은 열리는 쪽이 +, 받침 경첩은 90°로 접혔다가 펴진다
      for (const h of hinges) if (h.by === k) h.pivot.rotation.z = (h.bend - CHEST[k].side * open) * DEG;
    }
    // 오른쪽 경첩을 가운데로 뚜껑 판 안에서 기울인다. 닫혀 있을 때는 벽에 얹혀 반듯하다
    const lid = pivots.lid, tw = experiment ? TWIST * DEG * Math.sin(lid.rotation.x) : 0;
    lid.rotation.y = tw;
    // 뚜껑 막대는 관절이 헐거워 기울기의 절반만큼 따라 눕는다 (뚜껑 판에 수직인 축 둘레)
    qTilt.setFromAxisAngle(sag.set(0, 1, 0).applyAxisAngle(X_AXIS, lid.rotation.x), tw / 2);
    pivots.rodLid.quaternion.premultiply(qTilt);
    lid.position.copy(lidPos).add(sag.set(hingeX, 0, 0)).sub(sag.set(hingeX, 0, 0).applyEuler(lid.rotation));
    if (lidServo?.hub?.userData?.spin) lidServo.hub.userData.spin.rotation.y = servoDeg * DEG;
    moved();
    return servoDeg;
  }

  function setExperiment(on) {
    experiment = !!on;
    setLid(servoDeg);
    applyPose();
  }

  function applyPose() {
    const t = explode;
    const showBoltNow = boltsPref || t > 0.001;
    root.updateMatrixWorld(true);
    const segs = [];
    for (const it of items) {
      const vis = !hidden[it.a.s] && !(experiment && leftHinge.has(it)) && (!it.fastener || showBoltNow);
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
  function reset() { explode = 0; experiment = false; setLid(0); applyPose(); }

  reset();
  return {
    root, groups, order, pivots,
    setLid, setExperiment, setExplode, showBolts, setGuides, setHidden, reset,
    getLid: () => servoDeg, getOpen: () => { const s = solveChest(servoDeg, CHEST); return { lid: s.lid.open, tray: s.tray.open }; },
    count: ASSEMBLY.length,
  };
}
