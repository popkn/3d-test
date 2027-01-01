import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';
import { CHAIN, LIFT, REST, chainAt, chainFrame, firing, poses } from './linkage.js';

// 밸브가 움직이는 4기통 엔진 조립 (도면: tools/engine_v2_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 크랭크 0°(1번과 4번 피스톤이 맨 아래) 기준
// - 움직이는 묶음은 linkage.js의 poses()가 정한다. 사슬은 마디 36과 고무 7을 한 덩어리로 두고 마디마다 놓는다
// - 전선은 만들지 않는다 (규칙 10.8). 고무줄은 조립 부품이 아니라 따로 그린다 (규칙 10.9.6)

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

export async function buildEngineV2(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const P0 = poses(), names = Object.keys(P0), world = (p) => new THREE.Vector3(-p[0], LIFT + p[1], -(p[2] || 0));
  const pivots = {};
  for (const k of names) {
    const g = pivots[k] = new THREE.Group();
    g.userData.home = world(P0[k].p);
  }
  const motors = [];
  // 사슬: 마디 + 고무를 한 덩어리로 (분해 보기 · 겹침 검사에서 한 부품)
  const links = [], loops = {};
  const chainGroup = (w, a) => {
    if (loops[w]) return loops[w];
    const g = loops[w] = new THREE.Group(), parent = groups[a.s] ??= new THREE.Group(), name = `사슬 ${w === 'front' ? '앞' : '뒤'} (마디 ${CHAIN.n} + 캠 고무 ${CHAIN.lobe})`;
    g.userData = { name, id: 'caterpillar-link', sheet: a.s, fastener: false, up: null, expDir: [...a.exp] };
    g.position.set(0, LIFT, a.o[2]); parent.add(g); (order[a.s] ??= []).push(g);
    items.push({ h: g, a: { s: a.s, n: name, id: 'caterpillar-link', exp: a.exp }, parent, p0: g.position.clone(), q0: g.quaternion.clone() });
    return g;
  };
  const extra = [];          // 실험에서 바꿔 끼우는 부품 (조립 순서에는 넣지 않음)
  for (const a of [...ASSEMBLY, ...EXPERIMENT]) {
    const { holder: h, handles } = placePart(a, mods, shared);
    if (a.id.startsWith('caterpillar-link') || a.id === 'caterpillar-rubber') { const [w, i] = a.role.split(':'); chainGroup(w, a).add(h); h.position.z = 0; links.push({ h, w, i: +i, r: a.id === 'caterpillar-link' ? 27 : 33 }); continue; }
    let parent = groups[a.s] ??= new THREE.Group();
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
    items.push({ h, a, handles, parent, p0: h.position.clone(), q0: h.quaternion.clone() });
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

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true;
  const now = { ...REST };
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 고무줄: 앞뒤마다 왼쪽과 오른쪽의 따라가는 기둥을 함께 감아 사슬에 붙어 있게 한다 (3D에만 그림)
  const rubber = new THREE.Group(), rubberMat = new THREE.MeshStandardMaterial({ color: 0xd9a066, roughness: 0.6 });
  rubber.name = 'rubber-band'; root.add(rubber);
  const bands = [['FL', 'FR', -126.3], ['RL', 'RR', 126.3]].map(([l, r, z]) => { const m = new THREE.Mesh(new THREE.BufferGeometry(), rubberMat); m.castShadow = true; rubber.add(m); return { m, l, r, z }; });
  function stretch(P) {
    for (const b of bands) {
      const p = world(P['s' + b.l].p), q = world(P['s' + b.r].p), d = Math.hypot(q.x - p.x, q.y - p.y), e = [(q.x - p.x) / d, (q.y - p.y) / d], R = 3.9, pts = [];
      for (const [c, h0] of [[q, -90], [p, 90]]) for (let i = 0; i <= 8; i++) { const h = (h0 + 22.5 * i) * DEG, u = R * Math.cos(h), v = R * Math.sin(h); pts.push(new THREE.Vector3(c.x + u * e[0] - v * e[1], c.y + u * e[1] + v * e[0], b.z)); }
      const path = new THREE.CurvePath(); pts.forEach((s, i) => path.add(new THREE.LineCurve3(s, pts[(i + 1) % pts.length])));
      b.m.geometry.dispose(); b.m.geometry = new THREE.TubeGeometry(path, 80, 0.7, 6, true);
    }
  }

  // 지금 값(now)대로 모든 묶음을 놓는다
  const turn = (P, k) => P[k].a - P0[k].a;
  const tX = new THREE.Vector3(), tY = new THREE.Vector3(), tZ = new THREE.Vector3(), tM = new THREE.Matrix4();
  function place() {
    const P = poses(now);
    for (const k of names) { const g = pivots[k]; g.position.copy(world(P[k].p)); g.rotation.z = -turn(P, k) * DEG; }      // 앞에서 본 각. 세계의 z는 뒤쪽이라 부호가 바뀜
    for (const L of links) {
      const { c, n, t } = chainFrame(chainAt(L.w, now.t, L.i));
      L.h.position.set(-(c[0] + n[0] * L.r), c[1] + n[1] * L.r, 0);
      tX.set(-t[0], t[1], 0); tY.set(-n[0], n[1], 0); tZ.crossVectors(tX, tY);
      L.h.quaternion.setFromRotationMatrix(tM.makeBasis(tX, tY, tZ));
    }
    for (const m of motors) m.spin.rotation.y = -m.x * turn(P, m.by) * DEG;
    stretch(P);
    moved();
  }
  /** t = 크랭크 각(도, 720에 한 번 되풀이), fan = 바람개비 각(도) */
  const setAll = (o) => { Object.assign(now, o); place(); };
  // 점화등 1~4번 (실제 LED처럼 밝기만 바꿈)
  const lamps = [1, 2, 3, 4].map((n) => items.find((it) => it.a.id === 'led-board-red-s' && it.a.n.startsWith(`${n}번 점화등`))?.handles?.led?.userData);
  /** n번 점화등만 켠다. 0이면 모두 끔 */
  const setLamp = (n) => lamps.forEach((l, i) => l?.setLevel(i + 1 === n ? 1 : 0));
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
  }

  function setExplode(t) { explode = Math.max(0, Math.min(1, t)); rubber.visible = explode < 0.001; applyPose(); }
  function showBolts(on) { boltsPref = !!on; applyPose(); }
  function setGuides(on) { guidesOn = !!on; applyPose(); }
  function setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); }
  function reset() { explode = 0; Object.assign(now, REST); rubber.visible = true; setLamp(0); place(); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setAll, firing, setLamp, setExplode, showBolts, setGuides, setHidden, reset,
    LIFT, get: () => ({ ...now }),
    count: ASSEMBLY.length,
  };
}
