import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import { solveEar } from '../elephant/linkage.js';

// 펭귄 로봇 조립 (도면: tools/penguin_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 모두 기본 자세 기준
// - 움직이는 묶음: 바퀴 4개, 날개 서보 크랭크(crank), 날개 2개(earR · earL), 미는 막대 2개(ebarR · ebarL)
// - 날개 링크는 코끼리 귀와 같다(solveEar). 귀의 평면 (x, z)를 세워 펭귄의 (x, y = yBase − z)로 쓴다
// - 경첩(hinge-3x3)은 bend(°)만큼 접고, bendBy가 있으면 그 날개를 따라 접힌다
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const WING = TRACK.wing;
export const WINGS = { rest: WING.restDeg, min: WING.minDeg, max: WING.maxDeg };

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

export async function buildPenguin(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 날개의 기본 자세 (배치 기준). 여기서부터 달라진 만큼만 돌린다
  const wingRest = solveEar(WING.restDeg, WING);
  const restOpen = WING.restOpen || [wingRest.b.R, wingRest.b.L];
  const up = ([x, z]) => [x, WING.yBase - z, 0];                              // 링크 평면 → 세계 (앞뒤 z는 0에 둠)
  const dir = (from, to) => Math.atan2(to[0] - from[0], to[1] - from[1]);     // 링크 평면 방향 (+ = 세계 Z축 회전)
  const turn = (now, rest) => Math.atan2(Math.sin(now - rest), Math.cos(now - rest));

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹
  const pivots = {};
  const pivot = (k) => (pivots[k] = new THREE.Group());
  for (const [k, pos] of Object.entries(TRACK.wheels)) {
    const g = pivot(k); g.position.set(...pos); g.userData.side = Math.sign(pos[0]);
  }
  pivot('crank').position.set(...up([WING.crank[0], WING.crank[2]]));
  pivot('earR').position.set(...up([WING.hinge[0], WING.hinge[2]]));
  pivot('earL').position.set(...up([-WING.hinge[0], WING.hinge[2]]));
  pivot('ebarR').position.set(...up(wingRest.H.R));
  pivot('ebarL').position.set(...up(wingRest.H.L));

  const driveHubs = [], hinges = [];
  let wingServo = null;

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'dc-motor-130-rs' && handles?.hubs?.[0]?.hub?.userData?.spin) {
      driveHubs.push({ spin: handles.hubs[0].hub.userData.spin, side: Math.sign(a.o[0]) });
    }
    if (a.id === 'servo-digital') {
      const spin = (handles?.hub || handles?.hubs?.[0]?.hub)?.userData?.spin;
      const axis = new THREE.Vector3(0, 1, 0).applyQuaternion(h.quaternion);
      if (spin) wingServo = { spin, sign: Math.sign(axis.z) };
    }
    if (handles?.pivot && a.bend !== undefined) {
      hinges.push({ pivot: handles.pivot, by: a.bendBy });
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
  let wingDeg = WINGS.rest;
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const bendHinges = (by, deg) => {
    for (const hg of hinges) if (hg.by === by) hg.pivot.rotation.z = deg * DEG;
  };
  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 날개 서보 각 (+ = 두 날개를 함께 올림)
  function setWings(deg) {
    wingDeg = clamp(deg, WINGS.min, WINGS.max);
    const s = solveEar(wingDeg, WING);
    const a = -(wingDeg - WING.restDeg) * DEG;
    pivots.crank.rotation.z = a;
    pivots.earR.rotation.z = (s.b.R - restOpen[0]) * DEG;
    pivots.earL.rotation.z = -(s.b.L - restOpen[1]) * DEG;
    for (const k of ['R', 'L']) {
      const g = pivots[`ebar${k}`];
      g.position.set(...up(s.H[k]));
      g.rotation.z = turn(dir(s.H[k], s.tab[k]), dir(wingRest.H[k], wingRest.tab[k]));
    }
    bendHinges('earR', s.b.R);
    bendHinges('earL', s.b.L);
    if (wingServo) wingServo.spin.rotation.y = wingServo.sign * a;
    moved();
    return wingDeg;
  }

  // 바퀴: dl · dr = 왼쪽 · 오른쪽이 굴러간 거리(mm, + = 앞으로)
  function setWheels(dl, dr) {
    for (const k of Object.keys(TRACK.wheels)) {
      const g = pivots[k];
      g.rotation.x = -(g.userData.side > 0 ? dr : dl) / TRACK.wheelR;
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
  function resetPose() {
    setWheels(0, 0);
    setWings(WINGS.rest);
  }
  function reset() { explode = 0; resetPose(); applyPose(); }

  reset();
  return {
    root, groups, order, pivots,
    setWings, setWheels, setExplode, showBolts, setGuides, setHidden, reset,
    getWings: () => wingDeg, getWingOpen: () => solveEar(wingDeg, WING).b,
    count: ASSEMBLY.length,
  };
}
