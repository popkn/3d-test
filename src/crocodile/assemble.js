import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { TRACK } from './assembly.js';
import {
  JAW_DEFAULTS, TAIL_DEFAULTS, TONGUE_DEFAULTS, WHEEL_DEFAULTS,
  clampJaw, clampTail, clampPress, solveTail, tailDataPose, tongueAngle, wheelAngle,
} from './linkage.js';

// 악어 로봇 조립 (도면: tools/crocodile_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 모두 도면 자세 기준
//   (턱 0° 다묾, 꼬리 서보 0° · 마디 2는 data2Deg(곧게), 혀 dataDeg)
// - 움직이는 묶음: 바퀴 4개, 위턱(jaw), 꼬리 마디 1(tail1) · 마디 2(tail2, 마디 1에 달림), 꼬리 막대(rod), 혀(tongue).
//   묶음 없는 부품은 몸통에 고정
// - 꼬리: 서보 1개가 마디 1을 돌리면 엇갈린 막대가 마디 2를 한 번 더 꺾는다. 서보 0°에서도 마디 2는 계산값(약 −1°)
// - 혀: 누르면(0 → 1) restDeg에서 pressDeg로. 접촉 센서의 버튼도 혀가 내려간 만큼 들어간다
// - 경첩(hinge-3x3)은 bend(°)만큼 접고, bendBy('tail2' · 'tongue')가 있으면 그 관절을 따라 접힌다.
//   날개는 어느 쪽을 움직이는 판에 달아도 된다 (xdir을 보고 정함)
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3', 's-nut-blue']);

// 수가 많고 모양이 안 변하는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);

const JAW_CFG = { ...JAW_DEFAULTS, ...TRACK.jaw };
const TAIL_CFG = { ...TAIL_DEFAULTS, ...TRACK.tail };
const TONGUE_CFG = { ...TONGUE_DEFAULTS, ...TRACK.tongue };
const WHEELS = TRACK.wheels || WHEEL_DEFAULTS.wheels;
const WHEEL_R = TRACK.wheelR ?? WHEEL_DEFAULTS.wheelR;
const TONGUE_DATA = TONGUE_CFG.dataDeg ?? TONGUE_CFG.restDeg;   // 도면에 혀를 놓은 각
export const JAW = { rest: JAW_CFG.restDeg, min: JAW_CFG.minDeg, max: JAW_CFG.maxDeg, pivot: JAW_CFG.pivot };
export const TAIL = { rest: TAIL_CFG.restDeg, min: TAIL_CFG.minDeg, max: TAIL_CFG.maxDeg, pivot: TAIL_CFG.pivot };
export const TONGUE = { rest: TONGUE_CFG.restDeg, press: TONGUE_CFG.pressDeg, pivot: TONGUE_CFG.pivot };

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

// 모터의 축(모델 +Y)이 세계 −X를 보면 −1: 허브를 반대로 돌린다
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

// 경첩이 따라 접히는 관절: axis = 도는 축(세계), toward = 축에서 움직이는 판 쪽, at = 관절 축이 지나는 점
const JOINTS = {
  tail2: { axis: [0, 1, 0], toward: [0, 0, 1], at: () => { const [x, z] = tailDataPose(TAIL_CFG).hinge; return [x, null, z]; } },
  tongue: { axis: [1, 0, 0], toward: [0, 0, -1], at: () => [null, ...TONGUE_CFG.pivot] },
};

// 경첩 모델: 축 = 모델 (y 3, Z 방향), 뿌리 날개 = −X, handles.pivot의 날개 = +X.
// +X 날개가 움직이는 판 쪽이면 pivot만 돌리고, 아니면 모델 전체(swing)를 돌리고 pivot을 되돌린다
function makeHinge(a, holder, pivot) {
  pivot.rotation.z = a.bend * DEG;
  if (!a.bendBy) return null;
  const J = JOINTS[a.bendBy];
  if (!J) throw new Error(`모르는 경첩 관절: ${a.bendBy} (${a.n})`);
  const v = (x, y, z) => new THREE.Vector3(x, y, z).applyQuaternion(holder.quaternion);
  const pin = v(0, 0, 1).dot(new THREE.Vector3(...J.axis));
  if (Math.abs(pin) < 0.99) throw new Error(`경첩 핀이 ${a.bendBy} 관절 축과 나란하지 않아요 (${a.n})`);
  const center = v(0, 3, 0).add(holder.position).toArray();
  const off = Math.hypot(...J.at().map((c, i) => (c === null ? 0 : center[i] - c)));
  if (off > 0.1) console.warn(`${a.n}: 경첩 축이 ${a.bendBy} 관절 축과 ${off.toFixed(2)} mm 어긋남`);

  const swing = new THREE.Group();
  swing.position.set(0, 3, 0);
  const model = holder.children[0];
  model.position.y -= 3;
  swing.add(model);
  holder.add(swing);
  const pivotMoves = v(1, 0, 0).dot(new THREE.Vector3(...J.toward)) > 0;
  const inMoving = a.group === a.bendBy;          // 경첩이 이미 움직이는 묶음에 들어 있는지
  return {
    by: a.bendBy, pivot, swing, bend: a.bend, sign: Math.sign(pin),
    swingK: (pivotMoves ? 0 : 1) - (inMoving ? 1 : 0),
    pivotK: pivotMoves ? 1 : -1,
  };
}

export async function buildCrocodile(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules(ASSEMBLY, loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 피벗(회전 중심)에 둔 그룹. home = 도면 자세에서의 피벗 세계 위치
  const pivots = {}, home = {};
  const pivot = (k, pos, parent) => {
    const g = pivots[k] = new THREE.Group();
    home[k] = new THREE.Vector3(...pos);
    g.position.copy(home[k]);
    if (parent) { g.position.sub(home[parent]); pivots[parent].add(g); }
    return g;
  };
  for (const [k, pos] of Object.entries(WHEELS)) pivot(k, pos).userData.side = Math.sign(pos[0]);
  const tailData = tailDataPose(TAIL_CFG);
  pivot('jaw', JAW_CFG.pivot);
  pivot('tail1', [TAIL_CFG.pivot[0], 0, TAIL_CFG.pivot[1]]);
  pivot('tail2', [tailData.hinge[0], 0, tailData.hinge[1]], 'tail1');
  pivot('rod', [TAIL_CFG.anchor[0], 0, TAIL_CFG.anchor[1]]);
  pivot('tongue', [0, ...TONGUE_CFG.pivot]);

  const driveHubs = [], hinges = [], buttons = [];
  const servos = {};   // jaw · tail: { spin, sign }

  for (const a of ASSEMBLY) {
    const { holder: h, handles } = placePart(a, mods, shared);

    if (a.id === 'dc-motor-130-rs' && handles?.hubs?.[0]?.hub?.userData?.spin) {
      driveHubs.push({ spin: handles.hubs[0].hub.userData.spin, side: Math.sign(a.o[0]), sign: axisSignX(h) });
    }
    if (a.id === 'servo-digital') {
      const spin = (handles?.hub || handles?.hubs?.[0]?.hub)?.userData?.spin;
      // 서보 축(모델 +Y)이 향한 쪽: 좌우면 턱 서보, 위아래면 꼬리 서보
      const axis = new THREE.Vector3(0, 1, 0).applyQuaternion(h.quaternion);
      if (spin && Math.abs(axis.x) > 0.9) servos.jaw = { spin, sign: Math.sign(axis.x) };
      else if (spin && Math.abs(axis.y) > 0.9) servos.tail = { spin, sign: Math.sign(axis.y) };
    }
    if (handles?.pivot && a.bend !== undefined) {
      const hg = makeHinge(a, h, handles.pivot);
      if (hg) hinges.push(hg);
    }
    if (a.id === 'sensor-touch' && handles?.sw) {
      const stem = handles.sw.children.find((c) => c.geometry?.parameters?.radiusTop === 3.4);   // 둥근 버튼
      // reach = 혀 경첩 축에서 버튼까지 앞으로 잰 거리 (혀가 버튼 자리에서 내려가는 양을 정함)
      const at = handles.sw.position.clone().applyQuaternion(h.quaternion).add(h.position);
      if (stem) buttons.push({ stem, y0: stem.position.y, reach: TONGUE_CFG.pivot[1] - at.z });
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

  let explode = 0, boltsPref = true, guidesOn = true;
  let jawDeg = JAW.rest, tailDeg = TAIL.rest, press = 0;
  let wheelDist = [0, 0];
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  const bendHinges = (by, delta) => {
    for (const hg of hinges) {
      if (hg.by !== by) continue;
      hg.swing.rotation.z = hg.sign * hg.swingK * delta * DEG;
      hg.pivot.rotation.z = (hg.bend + hg.sign * hg.pivotK * delta) * DEG;
    }
  };

  // 턱 · 꼬리 · 혀의 지금 상태를 묶음에 반영
  function applyJoints() {
    pivots.jaw.rotation.x = jawDeg * DEG;
    if (servos.jaw) servos.jaw.spin.rotation.y = servos.jaw.sign * jawDeg * DEG;

    const t = solveTail(tailDeg, TAIL_CFG);
    pivots.tail1.rotation.y = t.servo * DEG;
    pivots.tail2.rotation.y = (t.rel - tailData.rel) * DEG;
    pivots.rod.rotation.y = (t.rodDeg - tailData.rodDeg) * DEG;
    bendHinges('tail2', t.rel - tailData.rel);
    if (servos.tail) servos.tail.spin.rotation.y = servos.tail.sign * t.servo * DEG;

    const ang = tongueAngle(press, TONGUE_CFG);
    pivots.tongue.rotation.x = (ang - TONGUE_DATA) * DEG;
    bendHinges('tongue', ang - TONGUE_DATA);
    for (const b of buttons) b.stem.position.y = b.y0 - Math.max(0, b.reach * (Math.sin(TONGUE_CFG.restDeg * DEG) - Math.sin(ang * DEG)));
    moved();
  }

  // 턱: 0° 다묾, + = 벌림 (0 ~ 40°)
  function setJaw(deg) {
    jawDeg = clampJaw(deg, JAW_CFG);
    applyJoints();
    return jawDeg;
  }

  // 꼬리 서보 각 (−20 ~ +20°, + = 꼬리 끝이 +X로)
  function setTail(deg) {
    tailDeg = clampTail(deg, TAIL_CFG);
    applyJoints();
    return tailDeg;
  }

  // 혀: 0 = 쉼, 1 = 접촉 센서 버튼을 누름
  function setTongue(t) {
    press = clampPress(t);
    applyJoints();
    return press;
  }

  // 바퀴: dl · dr = 왼쪽 · 오른쪽이 굴러간 거리(mm, + = 앞 −Z로)
  function setWheels(dl, dr) {
    wheelDist = [dl, dr];
    for (const k of Object.keys(WHEELS)) {
      const g = pivots[k];
      g.rotation.x = wheelAngle(g.userData.side > 0 ? dr : dl, WHEEL_R) * DEG;
    }
    for (const dh of driveHubs) dh.spin.rotation.y = wheelAngle(dh.side > 0 ? dr : dl, WHEEL_R) * DEG * dh.sign;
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
  function reset() {
    explode = 0;
    jawDeg = JAW.rest;
    tailDeg = TAIL.rest;
    press = 0;
    setWheels(0, 0);
    applyJoints();
    applyPose();
  }

  reset();
  return {
    root, groups, order, items, pivots,
    setJaw, setTail, setTongue, setWheels, setExplode, showBolts, setGuides, setHidden, reset,
    getJaw: () => jawDeg,
    getTail: () => tailDeg,                                  // 서보 각
    getTailPose: () => solveTail(tailDeg, TAIL_CFG),         // { servo, rel, total, hinge, lever, anchor, rodDeg }
    getTongue: () => press,                                  // 눌림 0 ~ 1
    getTongueDeg: () => tongueAngle(press, TONGUE_CFG),
    getWheels: () => [...wheelDist],
    count: ASSEMBLY.length,
  };
}
