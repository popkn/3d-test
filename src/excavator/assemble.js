import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import {
  ARM_DEFAULTS, BUCKET_DEFAULTS, minRel, clampArm, clampRel, trackFrame as trackFrameOf,
} from './linkage.js';

// 굴착기 로봇 조립 (도면: tools/excavator_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 모두 팔 θ 0° · 버킷 β 0° 기준
// - 움직이는 묶음: 톱니 휠 4개(spr_*) · 팔 서보 휠가이드 묶음(armhub) · 팔(arm, 버킷 서보 포함) ·
//   버킷(bucket, 팔 안에 달려 팔과 함께 움직임), 무한궤도 고리 2줄
// - 팔: 팔 서보 축 둘레로 θ, 버킷: 팔 끝의 버킷 축 둘레로 rel = β − θ (팔이 낮으면 아래 한계가 올라간다)
// - 지레 실험: 팔(arm)만 팔 축 쪽으로 expShift만큼 옮겨 꽂은 상태 (armhub는 그대로)
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 모양이 안 변하는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer', 'caterpillar-link', 'caterpillar-rubber']);

// 궤도 축 중심에서 마디 · 러버 모델 원점까지의 거리 (도면 생성기 track_links와 같음)
const LINK_OFF = { 'caterpillar-link': 27.0, 'caterpillar-rubber': 33.0 };

const ARM_CFG = { ...ARM_DEFAULTS, ...TRACK.arm };
const BKT = { ...BUCKET_DEFAULTS, ...TRACK.bucket };
const REL_FLOOR = Math.min(...BKT.minRel.map((p) => p[1]));
export const ARM = { rest: ARM_CFG.restDeg, min: ARM_CFG.minDeg, max: ARM_CFG.maxDeg, expMin: ARM_CFG.expMinDeg, shift: ARM_CFG.expShift };
export const BUCKET = { rest: BKT.restDeg, min: REL_FLOOR, max: BKT.maxRel, s: BKT.s };

// 분해 보기: 도면 번호별로 밀어낼 방향 (mm). 여기 없는 번호는 그 도면이 로봇 중심에서 벗어난 쪽으로 자동
export const EXPLODE = TRACK.explode || {};

export const trackFrame = (d) => trackFrameOf(d, TRACK);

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

// 모터 · 서보의 축(모델 +Y)이 세계 −X를 보면 −1: 허브를 반대로 돌린다
function axisSignX(holder) {
  return Math.sign(new THREE.Vector3(0, 1, 0).applyQuaternion(holder.quaternion).x) || 1;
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

export async function buildExcavator(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹. home = 조립 자세에서의 피벗 세계 위치
  const pivots = {}, home = {};
  const pivot = (k, pos, parent) => {
    const g = pivots[k] = new THREE.Group();
    home[k] = new THREE.Vector3(...pos);
    g.position.copy(home[k]);
    if (parent) { g.position.sub(home[parent]); pivots[parent].add(g); }
    return g;
  };
  const sprockets = [];
  for (const [end, z] of [['rear', TRACK.zr], ['front', TRACK.zf]]) {
    for (const [sd, side] of [['L', -1], ['R', 1]]) sprockets.push({ g: pivot(`spr_${sd}_${end}`, [side * TRACK.x, TRACK.yc + (end === "front" ? 0.4 : 0), z]), side });
  }
  const P = ARM_CFG.pivot;
  pivot('armhub', P);
  pivot('arm', P);
  pivot('bucket', [P[0], P[1], P[2] - BKT.s], 'arm');   // 버킷 축은 팔 위 s = 125 (팔이 옮겨 가면 같이 감)

  // 무한궤도 고리: 마디 + 러버를 한 덩어리로 (분해 보기 · 겹침 검사에서 한 부품). 원점 = 고리 가운데
  const links = [], loops = {};
  function trackLoop(side, sheet) {
    if (loops[side]) return loops[side];
    const g = new THREE.Group();
    const name = `${side < 0 ? '왼' : '오른'} 무한궤도 (마디 ${TRACK.n} + 러버 ${TRACK.n})`;
    const exp = [side * 82, 0, 0];
    g.userData = { name, id: 'caterpillar-link', sheet, fastener: false, up: null, expDir: exp };
    g.position.set(side * TRACK.x, TRACK.yc, (TRACK.zf + TRACK.zr) / 2);
    const parent = groups[sheet] ??= new THREE.Group();
    parent.add(g);
    (order[sheet] ??= []).push(g);
    items.push({ h: g, a: { s: sheet, n: name, id: 'caterpillar-link', exp }, parent, p0: g.position.clone(), q0: g.quaternion.clone() });
    return (loops[side] = { g, at: g.position.clone() });
  }

  const driveHubs = [];
  const servos = {};   // arm · bucket: { spin, sign }

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);

    if (a.tp !== undefined) {
      const side = Math.sign((a.o || a.c)[0]);
      const loop = trackLoop(side, a.s);
      loop.g.add(h);
      links.push({ h, a, d0: a.tp, side, at: loop.at, rOff: LINK_OFF[a.id] });
      continue;
    }

    if (a.id === 'dc-motor-130-rs' && handles?.hubs?.[0]?.hub?.userData?.spin) {
      driveHubs.push({ spin: handles.hubs[0].hub.userData.spin, side: Math.sign(a.o[0]), sign: axisSignX(h) });
    }
    if (a.id === 'servo-digital') {
      const spin = (handles?.hub || handles?.hubs?.[0]?.hub)?.userData?.spin;
      // 팔에 실린 서보 = 버킷 서보, 몸통에 있는 서보 = 팔 서보
      if (spin) servos[a.group === 'arm' ? 'bucket' : 'arm'] = { spin, sign: axisSignX(h) };
    }

    let parent = groups[a.s] ??= new THREE.Group();
    (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(home[a.group]);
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
  for (const g of Object.values(pivots)) if (!g.parent) root.add(g);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true, experiment = false;
  let armDeg = ARM.rest, relWant = BUCKET.rest, relDeg = BUCKET.rest;
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();
  const trX = new THREE.Vector3(), trY = new THREE.Vector3(), trZ = new THREE.Vector3(), trM = new THREE.Matrix4();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 궤도: dl · dr = 왼쪽 · 오른쪽이 굴러간 거리(mm, + = 앞 −Z로). 마디 · 러버 · 톱니 휠 · 모터 허브가 같이 돈다
  function placeLinks(dl, dr) {
    for (const L of links) {
      const f = trackFrame(L.d0 + (L.side > 0 ? dr : dl));
      L.h.position.set(TRACK.x * L.side, f.ya + f.ny * L.rOff, f.za + f.nz * L.rOff).sub(L.at);
      trX.set(0, f.ty, f.tz);
      trY.set(0, f.ny, f.nz);
      trZ.crossVectors(trX, trY);
      L.h.quaternion.setFromRotationMatrix(trM.makeBasis(trX, trY, trZ));
    }
  }
  function setTracks(dl, dr) {
    placeLinks(dl, dr);
    for (const sp of sprockets) sp.g.rotation.x = -(sp.side > 0 ? dr : dl) / TRACK.r;
    for (const dh of driveHubs) dh.spin.rotation.y = -(dh.side > 0 ? dr : dl) / TRACK.r * dh.sign;
    moved();
  }

  // 도면의 마디 자리와 경로식이 어긋나면 알려 준다 (생성기와 여기 식이 달라진 것)
  placeLinks(0, 0);
  const off = Math.max(0, ...links.filter((L) => L.a.o).map((L) => w0.set(...L.a.o).distanceTo(w1.copy(L.h.position).add(L.at))));
  if (off > 0.1) console.warn(`궤도 마디 자리가 도면과 ${off.toFixed(2)} mm 어긋남`);

  // 팔 · 버킷의 지금 상태를 묶음에 반영
  function applyJoints() {
    relDeg = clampRel(relWant, armDeg, BKT);
    const th = armDeg * DEG;
    const shift = experiment ? ARM.shift : 0;
    pivots.armhub.rotation.x = th;
    pivots.arm.rotation.x = th;
    // 실험: 팔을 따라 팔 축 쪽으로 (팔 끝 방향 = (0, sinθ, −cosθ)의 반대)
    pivots.arm.position.set(home.arm.x, home.arm.y - shift * Math.sin(th), home.arm.z + shift * Math.cos(th));
    pivots.bucket.rotation.x = relDeg * DEG;
    if (servos.arm) servos.arm.spin.rotation.y = servos.arm.sign * th;
    if (servos.bucket) servos.bucket.spin.rotation.y = servos.bucket.sign * relDeg * DEG;
    moved();
  }

  // 팔 각 θ (앞 수평 0°, 위 +). 낮추면 버킷이 한계만큼 따라 올라간다
  function setArm(deg) {
    armDeg = clampArm(deg, experiment, ARM_CFG);
    applyJoints();
    return armDeg;
  }

  // 버킷 서보 각 rel = β − θ. 바라는 값을 기억해 두고, 지금 팔 각에서 되는 값(돌려주는 값)까지만 간다
  function setBucket(rel) {
    relWant = Math.max(REL_FLOOR, Math.min(BUCKET.max, rel));
    applyJoints();
    return relDeg;
  }

  function setExperiment(on) {
    experiment = !!on;
    setArm(armDeg);
    return experiment;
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
  function reset() {
    explode = 0;
    experiment = false;
    setTracks(0, 0);
    armDeg = ARM.rest;
    relWant = BUCKET.rest;
    applyJoints();
    applyPose();
  }

  reset();
  return {
    root, groups, order, items, pivots,
    setArm, setBucket, setExperiment, setTracks, setExplode, showBolts, setGuides, setHidden, reset,
    getArm: () => armDeg, getExperiment: () => experiment,
    getBucket: () => relDeg,                  // 지금 서보 각 rel
    getBucketRequest: () => relWant,          // 바라는 rel (팔을 올리면 여기로 돌아감)
    getBeta: () => armDeg + relDeg,           // 버킷 절대각 β
    minRel: (theta = armDeg) => minRel(theta, BKT),
    count: ASSEMBLY.length,
  };
}
