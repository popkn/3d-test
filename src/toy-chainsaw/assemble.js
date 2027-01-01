import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';

import { CHAIN, FRAME, HOLD, LEVER, LIFT, PULL, REST, RUN, STOP, chainFrame, chainLength, frame, poses } from './linkage.js';

// 장난감 전기톱 조립 (도면: tools/toy_chainsaw_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 사슬이 팽팽하고 돌 준비가 된 때 기준
// - 사슬은 마디 59와 고무 29를 한 덩어리로 두고, 경로를 따라 마디마다 놓는다
// - 움직이는 묶음은 linkage.js의 poses()가 정한다. 모두 좌우로 누운 축 둘레로 돈다
// - 전선은 만들지 않는다 (규칙 10.8)

const DEG = Math.PI / 180;
const TWO_PI = Math.PI * 2;
const FASTENER_IDS = new Set(['bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3', 'cap-nut-m3']);

// 수가 많고 움직이는 곳이 없는 부품. merge를 켜면(앱) 메시를 합치고 같은 부품끼리 모양을 같이 쓴다 (휴대폰 속도).
// 겹침 검사(tools/check-overlap.mjs)는 메시 하나하나의 모양을 재므로 합치지 않는다
const STATIC_IDS = new Set([...FASTENER_IDS, 'support-spacer']);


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

export async function buildToyChainsaw(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const P0 = poses(), names = Object.keys(P0);
  const pivots = {};
  for (const k of names) {
    const g = pivots[k] = new THREE.Group(), p = P0[k].p;
    g.userData.home = new THREE.Vector3(0, LIFT + p[1], -p[0]);
    g.position.copy(g.userData.home);
  }
  const motors = [], servos = {};
  // 사슬: 마디 + 고무를 한 덩어리로 (분해 보기 · 겹침 검사에서 한 부품)
  const links = [], LINK_OFF = { 'caterpillar-link': 27, 'caterpillar-rubber': 33 };
  let loop = null;
  const chainGroup = (sheet) => {
    if (loop) return loop;
    loop = new THREE.Group();
    loop.userData = { name: `사슬 (마디 ${CHAIN.n} + 고무 29)`, id: 'caterpillar-link', sheet, fastener: false, up: null, expDir: [90, 0, 0] };
    loop.position.set(CHAIN.z, LIFT, -CHAIN.front / 2);
    const parent = groups[sheet] ??= new THREE.Group();
    parent.add(loop); (order[sheet] ??= []).push(loop);
    items.push({ h: loop, a: { s: sheet, n: loop.userData.name, id: 'caterpillar-link', exp: [90, 0, 0] }, parent, p0: loop.position.clone(), q0: loop.quaternion.clone() });
    return loop;
  };
  const extra = [];          // 실험에서 바꿔 끼우는 부품 (조립 순서에는 넣지 않음)
  for (const a of [...ASSEMBLY, ...EXPERIMENT]) {
    const { holder: h, handles } = placePart(a, mods, shared);
    if (a.tp !== undefined) { chainGroup(a.s).add(h); links.push({ h, d0: a.tp, r: LINK_OFF[a.id] }); continue; }
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos[a.n.includes('멈춤') ? 'hold' : 'pull'] = handles;
    for (const { hub } of (a.id.startsWith('dc-motor') && handles?.hubs) || []) {      // 허브(모델 축 +Y)가 보는 쪽
      const v = new THREE.Vector3(0, 1, 0).applyQuaternion(hub.quaternion.clone().premultiply(h.quaternion));
      motors.push({ spin: hub.userData.spin, x: Math.sign(v.x + v.y + v.z), by: a.role });
    }
    if (EXPERIMENT.includes(a)) extra.push(h); else (order[a.s] ??= []).push(h);
    if (a.group) {
      if (!pivots[a.group]) throw new Error(`모르는 묶음: ${a.group} (${a.n})`);
      parent = pivots[a.group];
      h.position.sub(parent.userData.home);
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
  for (const k of names) root.add(pivots[k]);

  // 소모품: 고무줄 (부품표와 개수에 넣지 않음, 규칙 10.9)
  const props = new THREE.Group(), BM = new THREE.MeshStandardMaterial({ color: 0xe0457b, roughness: 0.7 });
  root.add(props);
  const newBand = () => { const m = new THREE.Mesh(new THREE.BufferGeometry(), BM); m.castShadow = true; props.add(m); return m; };
  /** 두 봉 p, q([x, y], 반지름 r)를 감는 고리를 z에 그린다. 늘어나지 않은 길이 len보다 짧으면 아래로 처진다 */
  function ring(m, p, q, z, r = 3.9, len = 0) {
    const d = Math.hypot(q[0] - p[0], q[1] - p[1]), e = [(q[0] - p[0]) / d, (q[1] - p[1]) / d], n = [-e[1], e[0]], pts = [];
    const put = (c, h, sag = 0) => pts.push(new THREE.Vector3(z, LIFT + c[1] + r * (e[1] * Math.cos(h) + n[1] * Math.sin(h)) - sag, -(c[0] + r * (e[0] * Math.cos(h) + n[0] * Math.sin(h)))));
    const sag = d < len ? Math.sqrt(len * len - d * d) / 2 : 0, mid = (t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
    for (const h of [-90, -45, 0, 45, 90]) put(q, h * DEG);
    if (sag) for (const t of [0.75, 0.5, 0.25]) put(mid(t), Math.PI / 2, sag * 4 * t * (1 - t));
    for (const h of [90, 135, 180, 225, 270]) put(p, h * DEG);
    if (sag) for (const t of [0.25, 0.5, 0.75]) put(mid(t), -Math.PI / 2, sag * 4 * t * (1 - t));
    m.geometry.dispose(); m.geometry = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true, 'centripetal'), 90, 0.9, 8, true);
  }
  const pullBand = newBand(), stopBand = newBand(), freeBand = newBand();
  /** 걸린 자리가 그대로면 다시 만들지 않는다 (사슬만 도는 동안은 셋 다 그대로) */
  const hang = (m, ...at) => { const key = JSON.stringify(at); if (m.userData.key !== key) { m.userData.key = key; ring(m, ...at); } };

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let propsOn = true, explode = 0, boltsPref = true, guidesOn = true;
  const now = { ...REST };
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 지금 값(now)대로 모든 묶음을 놓는다
  const turn = (P, k) => P[k].a - P0[k].a;
  const tX = new THREE.Vector3(), tY = new THREE.Vector3(), tZ = new THREE.Vector3(), tM = new THREE.Matrix4();
  function place() {
    const P = poses(now), f = frame(now.slide);
    for (const k of names) {
      const g = pivots[k], [x, y] = P[k].p;
      g.position.set(0, LIFT + y, -x);
      g.rotation.x = turn(P, k) * DEG;
    }
    const scale = chainLength(now.slide, f.drop) / chainLength(0, 0);
    for (const L of links) {
      const { c, n, t } = chainFrame(L.d0 * scale + now.run, now.slide, f.drop);
      L.h.position.set(0, c[1] + n[1] * L.r, CHAIN.front / 2 - c[0] - n[0] * L.r);
      tX.set(0, t[1], -t[0]); tY.set(0, n[1], -n[0]); tZ.crossVectors(tX, tY);
      L.h.quaternion.setFromRotationMatrix(tM.makeBasis(tX, tY, tZ));
    }
    for (const m of motors) m.spin.rotation.y = P.wheelF.a * DEG * m.x;      // 모든 사슬 모터가 같은 쪽으로 돈다
    if (servos.pull?.hub?.userData?.spin) servos.pull.hub.userData.spin.rotation.y = turn(P, 'pull') * DEG;
    const a = P.pull.a * DEG;
    hang(pullBand, [PULL.x + PULL.arm * Math.cos(a), PULL.y + PULL.arm * Math.sin(a)], [PULL.peg + now.slide, PULL.pegY - f.drop], 52, 3.9, 45);
    const on = (k, x, y) => { const q = P[k].a * DEG, [u, v] = P[k].p; return [u + x * Math.cos(q) - y * Math.sin(q), v + x * Math.sin(q) + y * Math.cos(q)]; };
    hang(stopBand, LEVER.post, on('lever', LEVER.tail, LEVER.tailY), -52.5, 3.9);
    hang(freeBand, on('hold', HOLD.arm, 0), on('lever', -LEVER.tail, LEVER.tailY), -54.5, 3.9, 45);
    if (servos.hold?.hub?.userData?.spin) servos.hold.hub.userData.spin.rotation.y = -turn(P, 'hold') * DEG;
    props.visible = propsOn && explode < 0.0001;
    moved();
  }
  /** 여럿을 한꺼번에: slide 틀(−5 ~ 5), pull 당김 서보의 팔(180 = 당김), run 사슬이 간 거리(mm), lever · grip · trig 세 지레의 각, hold 멈춤 푸는 서보의 팔(270 = 풂) */
  const setAll = (v) => { Object.assign(now, v); place(); };
  /** 자세: 'run' 돌기 · 'stop' 멈춤 */
  const setPose = (n) => setAll(n === 'stop' ? STOP : RUN);
  const showProps = (on) => { propsOn = !!on; props.visible = propsOn && explode < 0.0001; };
  const shown = () => true;

  function applyPose() {
    const t = explode;
    const showBoltNow = boltsPref || t > 0.001;
    root.updateMatrixWorld(true);
    const segs = [];
    for (const it of items) {
      const vis = !hidden[it.a.s] && (!it.fastener || showBoltNow) && shown(it.a);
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
    props.visible = propsOn && t <= 0.0001;
  }

  function setExplode(t) { explode = Math.max(0, Math.min(1, t)); applyPose(); }
  function showBolts(on) { boltsPref = !!on; applyPose(); }
  function setGuides(on) { guidesOn = !!on; applyPose(); }
  function setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); }
  function reset() { explode = 0; Object.assign(now, REST); place(); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setAll, setPose, showProps, setExplode, showBolts, setGuides, setHidden, reset,
    LIFT, CHAIN, FRAME, LEVER, STOP, RUN, props,
    get: () => ({ ...now }),
    count: ASSEMBLY.length,
  };
}
