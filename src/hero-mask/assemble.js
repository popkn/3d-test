import * as THREE from 'three';
import { loadModules, makeHolder } from '../eagle/assemble.js';
import { createGuideLines } from '../assembly/render.js';
import { BOLT_PITCH } from '../assembly/solver.js';
import { mergeStatic } from '../assembly/merge.js';
import ASSEMBLY, { EXPERIMENT, TRACK } from './assembly.js';

import { FACE, LIFT, REST, poses } from './linkage.js';

// 열리는 얼굴 가면 조립 (도면: tools/hero_mask_blueprint.py)
// - 부품은 모두 실측 origin · xdir · up으로 놓는다 (assembly.js, 생성기가 만듦). 배치는 닫고 눈을 뜬 때 기준
// - 움직이는 묶음은 linkage.js의 poses()가 정한다. 좌우로 누운 축이나 세로축 둘레로 돌고, 눈꺼풀 묶음은 얼굴판에 얹혀 함께 움직인다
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

export async function buildHeroMask(loadPart, onProgress, { merge = false } = {}) {
  const mods = await loadModules([...ASSEMBLY, ...EXPERIMENT], loadPart, onProgress);
  const root = new THREE.Group();
  const groups = {}, order = {};
  const items = [];
  const shared = merge ? new Map() : null;

  // 움직이는 묶음: 축의 자리에 둔 그룹
  const P0 = poses(), names = Object.keys(P0), world = (p) => new THREE.Vector3(p[2], LIFT + p[1], -p[0]);
  const pivots = {};
  for (const k of names) {
    const g = pivots[k] = new THREE.Group();
    g.userData.home = world(P0[k].p);
    g.userData.in = P0[k].in;
  }
  const motors = [], servos = [], hinges = [];
  const extra = [];          // 실험에서 바꿔 끼우는 부품 (조립 순서에는 넣지 않음)
  for (const a of [...ASSEMBLY, ...EXPERIMENT]) {
    const { holder: h, handles } = placePart(a, mods, shared);
    let parent = groups[a.s] ??= new THREE.Group();
    if (a.id === 'servo-digital') servos.push(handles);
    if (a.bendBy) hinges.push({ pivot: handles.pivot, by: a.bendBy });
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
  for (const k of names) (pivots[k].userData.in ? pivots[pivots[k].userData.in] : root).add(pivots[k]);

  // 눈의 불: LED 덮개와 그 앞을 비추는 빛 (실제 LED처럼 밝기만 바꿈)
  const lamps = items.filter((it) => it.a.id === 'rgb-led-bright').map((it) => it.handles);
  const EYE = new THREE.Color(0x59d8ff);

  const guide = createGuideLines(items.length, 0xef4444, 0.55);
  root.add(guide.object);

  let explode = 0, boltsPref = true, guidesOn = true, eyes = 1;
  const now = { ...REST };
  const hidden = {};
  const qSpin = new THREE.Quaternion(), invQ = new THREE.Quaternion();
  const locOff = new THREE.Vector3(), w0 = new THREE.Vector3(), w1 = new THREE.Vector3();

  const moved = () => { if (explode > 0.0001) applyPose(); };

  // 지금 값(now)대로 모든 묶음을 놓는다
  const turn = (P, k) => P[k].a - P0[k].a;
  function place() {
    const P = poses(now), inv = new THREE.Vector3();
    for (const k of names) {
      const g = pivots[k], up = P0[k].in;
      g.position.copy(world(P[k].p));
      if (up) g.position.sub(inv.copy(pivots[up].userData.home));       // 얼굴판에 얹힌 묶음: 자리와 각이 모두 얼굴판 기준
      if (P0[k].y) g.rotation.y = -turn(P, k) * DEG; else g.rotation.x = turn(P, k) * DEG;
    }
    for (const m of motors) m.spin.rotation.y = m.x * (m.by === 'jaw' ? turn(P, 'jcr') : m.by === 'lid' ? turn(P, 'lcr') : -turn(P, m.by)) * DEG;
    servos.forEach((h, i) => { const sp = h?.hub?.userData?.spin; if (sp) sp.rotation.y = (i ? -1 : 1) * turn(P, 'horn') * DEG; });      // 부품 차례: 오른쪽(바깥 = +z를 봄), 왼쪽
    for (const h of hinges) h.pivot.rotation.z = Math.abs(turn(P, h.by)) * DEG;                     // 볼의 경첩
    const on = eyes * Math.max(0, 1 - now.lid * 1.25);
    for (const l of lamps) { l.shellMat.emissive.copy(EYE); l.shellMat.emissiveIntensity = 1.6 * on; l.light.color.copy(EYE); l.light.intensity = 900 * on; }
    moved();
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  /** 여럿을 한꺼번에: face = 팔이 돈 각 0 닫힘 ~ 103 열림, jaw · cheek = 0 닫힘 ~ 1 열림 (cheekR · cheekL = 한쪽씩), lid = 0 뜸 ~ 1 감음, eyes = 눈의 불 0 ~ 1. 차례는 부르는 쪽이 지킨다 (setOpen 참고) */
  const setAll = ({ face, servo, jaw, cheek, cheekR, cheekL, lid, eyes: e }) => {
    if (face !== undefined) { now.face = clamp(face, 0, FACE.turn); now.servo = now.face; }
    if (servo !== undefined) now.servo = Math.min(now.face, clamp(servo, 0, FACE.turn));
    if (jaw !== undefined) now.jaw = clamp(jaw, 0, 1);
    if (cheek !== undefined) now.cheekR = now.cheekL = clamp(cheek, 0, 1);
    if (cheekR !== undefined) now.cheekR = clamp(cheekR, 0, 1);
    if (cheekL !== undefined) now.cheekL = clamp(cheekL, 0, 1);
    if (lid !== undefined) now.lid = clamp(lid, 0, 1);
    if (e !== undefined) eyes = clamp(e, 0, 1);
    place();
  };
  const setFace = (t) => setAll({ face: t }), setJaw = (k) => setAll({ jaw: k }), setCheeks = (k, side = 0) => setAll(side > 0 ? { cheekR: k } : side < 0 ? { cheekL: k } : { cheek: k }), setLids = (k) => setAll({ lid: k }), setEyes = (k) => setAll({ eyes: k });
  const ease = (t) => { const u = clamp(t, 0, 1); return u * u * (3 - 2 * u); };
  // 차례: 조각마다 시작과 끝 (초). 이마 덮개 둘은 얼굴판이 밀고 내려 준다
  const OPEN = { lid: [0, 0.3], jaw: [0.3, 0.7], cheekR: [0.7, 1.0], cheekL: [0.9, 1.2], face: [1.2, 2.4] };
  const SHUT = { face: [0, 1.2], cheekL: [1.3, 1.6], cheekR: [1.5, 1.8], jaw: [1.9, 2.3], lid: [2.4, 2.7] };      // 조각마다 끝에서 0.1초 쉼
  const CLOSE = 2.8;
  const at = (T, k, s) => ease((s - T[k][0]) / (T[k][1] - T[k][0]));
  /** 차례대로 열기: s = 0 ~ 2.4초. 눈꺼풀 → 턱 → 한쪽 볼 → 다른 쪽 볼 → 얼굴판(이마 덮개 1, 2가 따라 밀림) */
  const setOpen = (s) => setAll({ lid: at(OPEN, 'lid', s), eyes: 1 - clamp(s / 0.25, 0, 1), jaw: at(OPEN, 'jaw', s), cheekR: at(OPEN, 'cheekR', s), cheekL: at(OPEN, 'cheekL', s), face: FACE.turn * at(OPEN, 'face', s) });
  /** 차례대로 닫기: s = 0 ~ 2.8초. 거꾸로 */
  const setClose = (s) => setAll({ lid: 1 - at(SHUT, 'lid', s), eyes: clamp((s - 2.45) / 0.3, 0, 1), jaw: 1 - at(SHUT, 'jaw', s), cheekR: 1 - at(SHUT, 'cheekR', s), cheekL: 1 - at(SHUT, 'cheekL', s), face: FACE.turn * (1 - at(SHUT, 'face', s)) });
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

  function setExplode(t) { explode = Math.max(0, Math.min(1, t)); applyPose(); }
  function showBolts(on) { boltsPref = !!on; applyPose(); }
  function setGuides(on) { guidesOn = !!on; applyPose(); }
  function setHidden(sheet, hide) { hidden[sheet] = !!hide; applyPose(); }
  function reset() { explode = 0; Object.assign(now, REST); eyes = 1; place(); applyPose(); }

  reset();
  return {
    root, groups, order, extra, pivots,
    setFace, setJaw, setCheeks, setLids, setEyes, setOpen, setClose, setAll, setExplode, showBolts, setGuides, setHidden, reset,
    LIFT, TURN: FACE.turn, CLOSE,
    get: () => ({ ...now, eyes }),
    count: ASSEMBLY.length,
  };
}
