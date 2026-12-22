import * as THREE from 'three';
import { mergeStatic } from '../assembly/merge.js';
import { FORCE } from '../motor1/build.js';

// 회전 전달 메커니즘(rotary.js)의 공통 도구: 부품 놓기 · 색 · 번호 · 회전/이동 화살표 · 카메라.
// 색 · 번호 · 화살표 모양은 motor1/build.js와 같게 한다. 부품 배치는 xdir(모델 +X) · up(모델 +Y) 세계 방향으로 한다.

export const DEG = Math.PI / 180;
export const Y = [0, 1, 0];
const V = (a) => new THREE.Vector3(...a);
const Yup = new THREE.Vector3(0, 1, 0);
const FASTENER = /^(bolt|nut|cap-nut|s-nut)/;

// 삼각파 왕복: t(도)에 따라 0 → +amp → −amp → 0 (도). 빠르기는 언제나 1° / 1°
export function swing(t, amp) {
  const u = ((t / (4 * amp)) % 1 + 1) % 1;
  return amp * (u < 0.25 ? 4 * u : u < 0.75 ? 2 - 4 * u : 4 * u - 4);
}
// 왕복 중 지금 나아가는 쪽 (+1 / −1)
export const swingSign = (t, amp) => { const u = ((t / (4 * amp)) % 1 + 1) % 1; return u < 0.25 || u >= 0.75 ? 1 : -1; };

const mats = {};
const flatMat = (key, color, rough = 0.5) => (mats[key] ??= new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0 }));
export const overlay = (color) => new THREE.MeshBasicMaterial({ color, toneMapped: false, depthTest: false, transparent: true });

function badge(no, color) {
  const c = document.createElement('canvas');
  c.width = c.height = 96;
  const g = c.getContext('2d');
  g.beginPath(); g.arc(48, 48, 44, 0, 7); g.fillStyle = '#fff'; g.fill();
  g.beginPath(); g.arc(48, 48, 37, 0, 7); g.fillStyle = `#${new THREE.Color(color).getHexString()}`; g.fill();
  g.fillStyle = '#fff'; g.font = '700 52px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText(no, 48, 51);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, toneMapped: false }));
  s.scale.setScalar(11);
  s.renderOrder = 20;
  return s;
}

const cone = (mat) => new THREE.Mesh(new THREE.ConeGeometry(3.6, 7.5, 16).translate(0, 3.75, 0), mat);

export function createRig(mods, { merge = true } = {}) {
  const root = new THREE.Group();
  const holders = [];      // 겹침 검사용 부품 목록
  const statics = [];      // 움직이지 않는 부품 (합쳐 그린다)
  const swaps = [];        // [메시, 원래 재질, 색 재질]
  const marks = new THREE.Group();
  marks.userData.noBounds = true;
  root.add(marks);
  root.userData.home = new THREE.Vector3();

  // 움직이는 묶음: at = 처음 자세의 세계 위치 (부품 좌표는 언제나 세계 좌표로 준다)
  function pivot(at, parent = root) {
    const g = new THREE.Group();
    g.userData.home = V(at);
    g.position.copy(g.userData.home).sub(parent.userData.home);
    parent.add(g);
    return g;
  }
  function holder(parent, id, name, at) {
    const g = new THREE.Group();
    g.userData = { id, name, fastener: FASTENER.test(id) };
    g.position.copy(V(at)).sub(parent.userData.home);
    parent.add(g);
    holders.push(g);
    if (parent === root) statics.push(g);
    return g;
  }
  function model(id, len) {
    const m = mods[id].build();
    m.object3d.traverse((o) => { if (o !== m.object3d && o.userData?.noBounds) o.visible = false; });
    if (len) m.handles.setLength(len);
    return m;
  }
  function orient(o, x, up) {
    const Yv = V(up).normalize();
    if (!x) { o.quaternion.setFromUnitVectors(Yup, Yv); return; }
    const Xv = V(x).normalize(), Zv = new THREE.Vector3().crossVectors(Xv, Yv);
    o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(Xv, Yv, Zv));
  }
  // o = 모델 원점의 세계 위치
  function put(parent, id, name, o, { x, up = Y, len } = {}) {
    const m = model(id, len);
    const g = holder(parent, id, name, o);
    g.add(m.object3d);
    orient(g, x, up);
    g.userData.handles = m.handles;
    return g;
  }
  const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];

  // 서포트: 위가 평평하게(수나사가 아래로) / 수나사가 위로
  const post = (parent, name, x, top, z, len) => put(parent, 'support-spacer', name, [x, top, z], { up: [0, -1, 0], len });
  const studUp = (parent, name, x, bottom, z, len) => put(parent, 'support-spacer', name, [x, bottom, z], { len });
  // 볼트: at = 머리 밑면, up = 머리 쪽 방향 (길이만큼 반대쪽으로 들어간다). 너트: at = 한쪽 면, up = 두께 방향
  const bolt = (parent, id, name, at, up = Y) => put(parent, id, name, add(at, up, -(id === 'bolt-m3x6' ? 6 : 10)), { up });
  const nut = (parent, name, at, up = Y) => put(parent, 'nut-m3', name, at, { up });
  // 바퀴: 모델 축 = Z, 가운데 높이 = 반지름 자리(25 · 40). c = 가운데, axis = 축 방향
  function wheel(parent, id, name, c, axis, upDir = Math.abs(axis[1]) > 0.5 ? [0, 0, -1] : Y) {
    const x = new THREE.Vector3().crossVectors(V(upDir), V(axis)).toArray();
    return put(parent, id, name, add(c, upDir, -(id === 'wheel-80-buggy-set' ? 40 : 25)), { x, up: upDir });
  }

  // 바닥판 (빅 메인) + 다리 4개. 윗면 높이를 돌려준다
  function bench(legs) {
    for (const x of [-75, 75]) for (const z of [-55, 55]) {
      studUp(root, '벤치 다리 (서포트)', x, 0, z, legs);
      nut(root, '벤치 다리 너트', [x, legs + 1.6, z]);
    }
    put(root, 'frame-big-main', '바닥판 (빅 메인)', [0, legs, 0]);
    return legs + 1.6;
  }
  // 모터프레임 3×3 두 개를 판 가장자리에 세우고 모터 귀를 붙인다 (굴착기 · 배틀봇과 같은 방법).
  // T = 판 윗면, face = 판 가장자리, out = 축이 나가는 방향, mid = 모터 가운데의 가장자리 방향 좌표. 축 높이 = T + 19
  // lift = 모터프레임 밑에 쌓는 서포트 길이들 (예: [10, 5]) → 축 높이 = T + 합 + 19
  // flip = 모터를 축 둘레로 180° 돌려 축이 가장자리 반대쪽 끝에 오게 (mid − 10 ↔ mid + 10)
  function edgeMotor(T, { out, face, mid, parent = root, lift = [], flip = false, id = 'dc-motor-130-rs' }) {
    const alongX = out[0] === 0;                  // 가장자리가 X 방향(앞 · 뒤)인지 Z 방향(왼 · 오른)인지
    const at = (d, e, y) => (alongX ? [e, y, face * out[2] - out[2] * d] : [face * out[0] - out[0] * d, y, e]);   // d = 바깥면에서 안쪽으로
    const up = lift.reduce((a, b) => a + b, 0), B = T + up;   // B = 모터프레임 바닥
    for (const s of [-25, 25]) {
      put(parent, 'motor-frame-3x3', '모터프레임', at(0, mid + s, B), { x: out });
      for (const d of [4, 14]) {
        if (!up) {
          bolt(parent, 'bolt-m3x6', '모터프레임 볼트', at(d, mid + s, T + 1));
          nut(parent, '모터프레임 너트', at(d, mid + s, T - 4));
          continue;
        }
        // 판 밑에서 볼트 → 서포트 암나사, 맨 위 수나사는 모터프레임을 지나 너트
        bolt(parent, 'bolt-m3x6', '모터 기둥 볼트', at(d, mid + s, T - 1.6), [0, -1, 0]);
        let y = T;
        for (const len of lift) { const [px, py, pz] = at(d, mid + s, y); studUp(parent, `모터 기둥 (서포트 ${len})`, px, py, pz, len); y += len; }
        nut(parent, '모터 기둥 너트', at(d, mid + s, B + 1));
      }
      for (const h of [14, 24]) {
        const e = mid + s * 1.02;
        bolt(parent, 'bolt-m3x6', '모터 귀 볼트', at(0, e, B + h), out);
        nut(parent, '모터 귀 너트', at(3.4, e, B + h), out.map((v) => -v));
      }
    }
    const x = alongX ? [flip ? -1 : 1, 0, 0] : [0, 0, flip ? 1 : -1];
    const o = alongX ? [mid, B + 19, face * out[2] - out[2] * 25] : [face * out[0] - out[0] * 25, B + 19, mid];
    return put(parent, id, 'DC 모터', o, { x, up: out });
  }
  // 모터 허브(육각 + 흰 표시선)를 돌린다
  const hubSpin = (motor) => motor.userData.handles.hubs[0].hub.userData.spin;

  // ── 색 ── keep(mesh): 칠하지 않을 메시. 검은 타이어 · 무늬(텍스처)가 있는 면은 그대로 둔다
  const dark = (m) => !Array.isArray(m.material) && m.material.color && m.material.color.r + m.material.color.g + m.material.color.b < 0.06;
  const inFastener = (o) => { for (let p = o; p; p = p.parent) if (p.userData?.id) return p.userData.fastener; return false; };
  function paint(obj, force, keep = dark) {
    const mat = force === 'ghost' ? flatMat('ghost', 0xd3d0c9, 0.9) : force === 'post' ? flatMat('post', 0xa9a69f, 0.8) : flatMat(force, FORCE[force].color);
    obj.traverse((m) => {
      if (!m.isMesh || (m.material.map && m.material.transparent) || inFastener(m) || keep(m)) return;
      swap(m, mat);
    });
  }
  function swap(m, mat) {
    const to = Array.isArray(m.material) ? m.material.map(() => mat) : mat, at = swaps.findIndex((x) => x[0] === m);
    if (at < 0) swaps.push([m, m.material, to]); else swaps[at][2] = to;
  }
  // 고정 부품: 바닥판은 옅게, 기둥 · 볼트는 회색, 모터는 그대로. 축 받침 쪽은 guide(길을 잡는 힘)
  function paintStatics(guides = []) {
    for (const s of statics) {
      const id = s.userData.id;
      if (id.startsWith('dc-motor')) continue;
      const force = guides.includes(s) ? 'guide' : id === 'frame-big-main' ? 'ghost' : 'post';
      if (s.userData.fastener) s.traverse((m) => { if (m.isMesh) swap(m, flatMat('post', 0xa9a69f, 0.8)); });
      else paint(s, force, () => false);
    }
  }

  // ── 번호 · 화살표 ──
  function number(no, force, at) {
    const s = badge(String(no), FORCE[force].color);
    s.position.set(...at);
    marks.add(s);
    return s;
  }
  // 도는 빠르기 화살표: axis 둘레의 호. set(k): k = 빠르기 비 (−1 ~ 1, 부호 = 오른손 방향) → 호 길이
  function spinArrow(force, at, axis, radius = 18, start = 0) {
    const mat = overlay(FORCE[force].color);
    const holderG = new THREE.Group(), flip = new THREE.Group();
    holderG.position.set(...at);
    holderG.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), V(axis).normalize());
    holderG.rotateZ(start);      // 호가 시작하는 자리
    const arc = new THREE.Mesh(new THREE.BufferGeometry(), mat), tip = cone(mat);
    arc.renderOrder = tip.renderOrder = 15;
    flip.add(arc, tip);
    holderG.add(flip);
    marks.add(holderG);
    let shown = -1;
    return {
      group: holderG,
      set(k) {
        holderG.visible = Math.abs(k) > 0.02;
        if (!holderG.visible) return;
        const a = Math.round((0.3 + 2.4 * Math.min(1, Math.abs(k))) * 20) / 20;
        if (a !== shown) {
          shown = a;
          arc.geometry.dispose();
          arc.geometry = new THREE.TorusGeometry(radius, 1.2, 8, 48, a);
          tip.position.set(radius * Math.cos(a), radius * Math.sin(a), 0);
          tip.rotation.z = a;
        }
        flip.scale.y = Math.sign(k);
      },
    };
  }
  // 움직이는 빠르기 화살표: set(위치, 방향, k)
  function moveArrow(force) {
    const mat = overlay(FORCE[force].color), g = new THREE.Group();
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.3, 1, 12).translate(0, 0.5, 0), mat), head = cone(mat);
    shaft.renderOrder = head.renderOrder = 15;
    g.add(shaft, head);
    marks.add(g);
    return {
      set(at, dir, k) {
        g.visible = k > 0.02;
        if (!g.visible) return;
        const L = 4 + 24 * Math.min(1, k);
        g.position.set(...at);
        g.quaternion.setFromUnitVectors(Yup, V(dir).normalize());
        shaft.scale.y = L;
        head.position.y = L;
      },
    };
  }
  // 지나가는 길 (닫히지 않은 선)
  let pathLine = null;
  function path(force, pts) {
    if (pathLine) { marks.remove(pathLine); pathLine.geometry.dispose(); pathLine = null; }
    if (!pts || pts.length < 2) return;
    const q = pts.map((p) => V(p));
    if (new THREE.Box3().setFromPoints(q).getSize(new THREE.Vector3()).length() < 2) return;
    pathLine = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(q), q.length * 2, 0.7, 5, false), overlay(FORCE[force].color));
    pathLine.renderOrder = 14;
    marks.add(pathLine);
  }

  // 고정 부품은 재질마다 한 덩어리로 합친다 (색을 켠 것 · 끈 것 한 벌씩, 처음 쓸 때 만든다).
  // rigid(pivot): 함께 움직이는 묶음(차체 · 바퀴)도 그 안에서 합친다. 모터 허브는 바퀴 속에 숨어 함께 합쳐도 된다.
  // 합친 뒤에는 holder가 화면에서 빠지므로 부품 상자(partsBox)는 합치기 전에 잰다.
  const rigids = [{ group: root, still: {}, plain: null }];
  const rigid = (g) => { rigids.push({ group: g, still: {}, plain: null }); return g; };
  const mergeable = (s) => { let ok = true; s.traverse((m) => { if (Array.isArray(m.material) || m.isInstancedMesh) ok = false; }); return ok; };
  function stillOf(r, on) {
    if (r.still[on]) return;
    r.plain ??= holders.filter((h) => h.parent === r.group && mergeable(h));
    const g = new THREE.Group();
    r.group.add(g);
    r.plain.forEach((s) => g.add(s));
    r.still[on] = mergeStatic(g);
    r.group.remove(g);
    r.group.add(r.still[on]);
  }
  function setColor(on) {
    marks.visible = on;
    for (const [m, a, b] of swaps) m.material = on ? b : a;
    if (!merge) return;
    for (const r of rigids) {
      stillOf(r, on);
      for (const k of [true, false]) if (r.still[k]) r.still[k].visible = k === on;
    }
  }

  return { root, holders, statics, rigid, pivot, holder, model, put, post, studUp, bolt, nut, wheel, bench, edgeMotor, hubSpin, paint, paintStatics, number, spinArrow, moveArrow, path, setColor };
}

// 카메라: 세로 화면 폭에 차고, 아래 조작판에 가리지 않게 위쪽에 놓는다 (motor1/build.js와 같은 계산)
export function frameBox(box, dirA) {
  const dir = V(dirA).normalize(), t = Math.tan(17.5 * DEG);
  const size = box.getSize(new THREE.Vector3()), right = Yup.clone().cross(dir).normalize(), up = dir.clone().cross(right);
  const ext = (a) => Math.abs(a.x) * size.x + Math.abs(a.y) * size.y + Math.abs(a.z) * size.z;
  const asp = Math.min(1.8, innerWidth / Math.max(1, innerHeight));
  const dist = Math.max(ext(right) / 2 / (t * asp), ext(up) / 2 / (t * 0.42)) + ext(dir) / 2;
  box.translate(up.multiplyScalar(-dist * t * 0.33));
  return { box, opts: { dir: dir.toArray(), fit: dist * Math.sin(17.5 * DEG) / (size.length() / 2), minDist: 20 } };
}
// 부품(화살표 제외)을 모두 담는 상자
export function partsBox(holders) {
  const box = new THREE.Box3(), tmp = new THREE.Box3();
  for (const h of holders) {
    h.updateWorldMatrix(true, true);
    (function walk(o) {
      if (!o.visible) return;
      if (o.isMesh && !o.isInstancedMesh) {
        if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
        box.union(tmp.copy(o.geometry.boundingBox).applyMatrix4(o.matrixWorld));
      }
      o.children.forEach(walk);
    })(h);
  }
  return box;
}
