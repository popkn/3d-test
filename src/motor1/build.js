import * as THREE from 'three';
import { MECHS, BY_CODE } from './mechs.js';
import { BARS, DISC, PIN_LVL, R, barEnds, barLen, lvlY, solve } from './engine.js';

// 모터 1개 메커니즘 7종을 실제 부품 모델로 조립하고, 힘의 종류마다 색을 칠한다. 위치 · 층은 engine.js 검사와 같은 값을 쓴다.
export const FORCE = {
  spin: { dot: '🔴', color: 0xe5392f },    // 돌리는 힘
  push: { dot: '🟡', color: 0xf0b41c },    // 밀고 당기는 힘
  push2: { dot: '🟠', color: 0xf07a1c },   // 두 번째로 이어지는 밀고 당기는 힘
  swing: { dot: '🔵', color: 0x2f7be6 },   // 흔드는 힘
  slide: { dot: '🟣', color: 0x8b4fd6 },   // 마지막에 나오는 움직임
  guide: { dot: '🟢', color: 0x2ba56b },   // 길을 잡는 힘
};

export const PART_IDS = [
  'frame-big-main', ...Object.keys(BARS), 'dc-motor-130-rs', 'wheel-guide-30-nylon', 'support-spacer',
  's-hook-35', 's-nut-blue', 'bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3',
];
const FAST = /^(bolt|nut|s-nut|s-hook)/;

export const stepsText = (m) => m.steps.map(([f, t], i) => `${FORCE[f].dot} ${i + 1}. ${t}`).join(' → ');

const Yup = new THREE.Vector3(0, 1, 0);
const mats = {};
const flatMat = (key, color, rough = 0.5) => (mats[key] ??= new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0 }));
const forceMat = (f) => flatMat(f, FORCE[f].color);
const overlay = (color) => new THREE.MeshBasicMaterial({ color, toneMapped: false, depthTest: false, transparent: true });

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

function buildOne(spec, mods) {
  const root = new THREE.Group();
  const holders = [];   // 겹침 검사(tools/check-motor1.mjs)용 부품 목록
  // up: 부품의 위쪽 방향(+1 위 / −1 아래), rot: Y축 둘레 각
  const put = (parent, id, n, [x, y, z], { up = 1, len, rot = 0, own = 'static' } = {}) => {
    const m = mods[id].build();
    m.object3d.traverse((o) => { if (o !== m.object3d && o.userData?.noBounds) o.visible = false; });
    if (len) m.handles.setLength(len);
    const g = new THREE.Group();
    g.add(m.object3d);
    g.position.set(x, y, z);
    if (up < 0) g.rotation.x = Math.PI; else g.rotation.y = rot;
    g.userData = { id, name: n, own, fastener: /^(bolt|nut|s-nut)/.test(id) };
    parent.add(g);
    holders.push(g);
    return g;
  };
  const post = (x, z, own) => {
    put(root, 'bolt-m3x6', '기둥 볼트', [x, 11, z], { up: -1, own });
    put(root, 'support-spacer', '기둥 (서포트 25)', [x, 6.6, z], { len: 25, own });
    put(root, 'support-spacer', '기둥 (서포트 25)', [x, 31.6, z], { len: 25, own });
  };
  const barAt = (parent, part, n, at, dir, y, own) => {
    const h = barLen(part) / 2;
    return put(parent, part, n, [at[0] + dir[0] * h, y, at[1] + dir[1] * h], { rot: -Math.atan2(dir[1], dir[0]), own });
  };

  // 벤치
  for (const x of [-75, 75]) for (const z of [-55, 55]) {
    put(root, 'support-spacer', '벤치 다리 (서포트 5)', [x, 0, z], { len: 5 });
    put(root, 'nut-m3', '벤치 다리 너트', [x, 6.6, z]);
  }
  put(root, 'frame-big-main', '바닥판 (빅 메인)', [0, 5, 0]);
  // 모터
  const [sx, sz] = spec.ground.S;
  for (const dx of [-15, 35]) for (const dz of [-5, 5]) {
    put(root, 'bolt-m3x6', '모터 기둥 볼트', [sx + dx, 11, sz + dz], { up: -1 });
    put(root, 'support-spacer', '모터 기둥 (서포트 25)', [sx + dx, 6.6, sz + dz], { len: 25 });
    put(root, 'nut-m3', '모터 기둥 너트', [sx + dx, 34, sz + dz]);
  }
  put(root, 'dc-motor-130-rs', 'DC 모터', [sx + 10, 10, sz]);
  // 받침
  for (const s of spec.supports) {
    barAt(root, s.part, `받침 ${s.id}`, s.at, s.dir, lvlY(0), s.id);
    for (const d of s.posts) {
      const x = s.at[0] + s.dir[0] * d, z = s.at[1] + s.dir[1] * d;
      post(x, z, s.id);
      put(root, 'nut-m3', '받침 너트', [x, lvlY(1), z], { own: s.id });
    }
  }
  // 레일: 받침 막대 + 양옆 서포트 5 mm(벽) + 덮개
  for (const x of spec.rail?.gates || []) {
    const { z, side } = spec.rail, z0 = z - side * 7.5;
    barAt(root, 'frame-s7-pcb', '레일 받침', [x, z0], [0, side], lvlY(0), 'rail');
    barAt(root, 'frame-s7-pcb', '레일 덮개', [x, z0], [0, side], lvlY(1) + 5, 'rail');
    for (const q of [z0, z0 + side * 15]) {
      post(x, q, 'rail');
      put(root, 'support-spacer', '레일 벽 (서포트 5)', [x, lvlY(1), q], { len: 5, own: 'rail' });
      put(root, 'nut-m3', '레일 너트', [x, lvlY(1) + 6.6, q], { own: 'rail' });
    }
  }
  const statics = [...root.children];

  // 크랭크: 원판 + 소4 막대 + 가운데 볼트 + M3 볼트 2 + 핀(서포트 5) + 핀 끝 S너트
  const crank = new THREE.Group();
  crank.position.set(sx, 0, sz);
  root.add(crank);
  const own = 'crank', nPin = spec.bars.filter((b) => b.pin).length;
  put(crank, 'wheel-guide-30-nylon', '휠가이드 Ø30', [0, DISC - 0.3, 0], { up: -1, own });
  barAt(crank, 'frame-s4-pcb', '크랭크 막대 (소4)', [-10, 0], [1, 0], DISC, own);
  put(crank, 'bolt-m26x10', '가운데 볼트', [0, DISC + 1.6 - 10, 0], { own });
  for (const d of [-10, 10]) {
    put(crank, 'bolt-m3x10', '크랭크 볼트', [d, DISC + 1.6 - 10, 0], { own });
    put(crank, 'nut-m3', '크랭크 너트', [d, 47.8, 0], { own });
  }
  put(crank, 'bolt-m3x6', '핀 볼트', [R, DISC + 6, 0], { up: -1, own });
  put(crank, 'support-spacer', '크랭크 핀 (서포트 5)', [R, DISC + 1.6, 0], { len: 5, own });
  put(crank, 's-nut-blue', '핀 끝 S너트', [R, lvlY(PIN_LVL + nPin) + 6, 0], { up: -1, own });

  const bars = spec.bars.map((b) => ({ b, g: put(root, b.part, b.name || b.id, [0, 0, 0], { own: b.id }) }));
  const hooks = spec.hooks.map((h) => ({ h, g: put(root, 's-hook-35', `후크 ${h.p}`, [0, 0, 0], { own: h.join.join('+') }) }));

  // ── 색 · 번호 · 화살표 ──
  const swaps = [];
  const paint = (o, mat) => o.traverse((m) => { if (m.isMesh) swaps.push([m, m.material, Array.isArray(m.material) ? m.material.map(() => mat) : mat]); });
  for (const s of statics) {
    const id = s.userData.id;
    if (id !== 'dc-motor-130-rs') paint(s, id === 'frame-big-main' ? flatMat('ghost', 0xd3d0c9, 0.9) : flatMat('post', 0xa9a69f, 0.8));
  }
  crank.children.forEach((c) => { if (!FAST.test(c.userData.id)) paint(c, forceMat('spin')); });
  bars.forEach(({ b, g }) => paint(g, spec.roles[b.id] ? forceMat(spec.roles[b.id]) : flatMat('post', 0xa9a69f, 0.8)));   // 역할이 없는 막대 = 고정 판

  const TOP = lvlY(4) + 6;
  const marks = new THREE.Group();
  marks.userData.noBounds = true;
  root.add(marks);
  const trace = [];
  for (let d = 0; d <= 360; d += 3) { const p = solve(spec, d)[spec.out]; trace.push(new THREE.Vector3(p[0], TOP - 3, p[1])); }
  const outColor = FORCE[spec.steps.at(-1)[0]].color;
  marks.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(trace.slice(0, -1), true), 240, 0.5, 6, true), overlay(outColor)));
  const numbers = spec.steps.map(([f], i) => {
    const s = badge(String(i + 1), FORCE[f].color);
    marks.add(s);
    return { s, bar: bars.filter(({ b }) => spec.roles[b.id] === f).sort((p, q) => barLen(q.b.part) - barLen(p.b.part))[0]?.b };
  });
  const cone = (c) => new THREE.Mesh(new THREE.ConeGeometry(4, 8, 16).translate(0, 4, 0), overlay(c));
  const RR = 27, ARC = 1.3;
  const spin = new THREE.Group();
  const tip = cone(FORCE.spin.color);
  tip.position.set(RR * Math.cos(ARC), RR * Math.sin(ARC), 0);
  tip.rotation.z = ARC;
  spin.add(new THREE.Mesh(new THREE.TorusGeometry(RR, 1.3, 8, 40, ARC), overlay(FORCE.spin.color)), tip);
  spin.position.set(sx, TOP, sz);
  spin.rotation.x = Math.PI / 2;
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.3, 1, 12).translate(0, 0.5, 0), overlay(outColor));
  const head = cone(outColor), arrow = new THREE.Group();
  arrow.add(shaft, head);
  marks.add(spin, arrow);
  marks.traverse((o) => { if (o.isMesh) o.renderOrder = 15; });

  const speed = (deg) => { const a = solve(spec, deg - 1)[spec.out], b = solve(spec, deg + 1)[spec.out]; return [(b[0] - a[0]) / 2, (b[1] - a[1]) / 2]; };
  let vmax = 0;
  for (let d = 0; d < 360; d += 3) vmax = Math.max(vmax, Math.hypot(...speed(d)));

  function setAngle(deg, dir = 1) {
    const pts = solve(spec, deg);
    crank.rotation.y = -deg * Math.PI / 180;
    for (const { b, g } of bars) {
      const [p, q] = barEnds(b, pts);
      g.position.set((p[0] + q[0]) / 2, lvlY(b.lvl), (p[1] + q[1]) / 2);
      g.rotation.y = -Math.atan2(q[1] - p[1], q[0] - p[0]);
    }
    for (const { h, g } of hooks) g.position.set(pts[h.p][0], lvlY(h.lvl) + 1.6, pts[h.p][1]);
    for (const { s, bar } of numbers) {
      let p = pts.S;
      if (bar) {
        const [a, b] = [pts[bar.a], pts[bar.b]];
        p = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        if (Math.hypot(p[0] - sx, p[1] - sz) < 16) p = [a[0] + (b[0] - a[0]) * 0.8, a[1] + (b[1] - a[1]) * 0.8];
      }
      s.position.set(p[0], TOP, p[1]);
    }
    spin.scale.y = dir;
    const v = speed(deg), k = Math.hypot(...v) / vmax;
    arrow.visible = k > 0.05;
    if (arrow.visible) {
      const L = 4 + 22 * k;
      arrow.position.set(pts[spec.out][0], TOP, pts[spec.out][1]);
      arrow.quaternion.setFromUnitVectors(Yup, new THREE.Vector3(v[0] * dir, 0, v[1] * dir).normalize());
      shaft.scale.y = L;
      head.position.y = L;
    }
  }
  function setColor(on) {
    marks.visible = on;
    for (const [m, a, b] of swaps) m.material = on ? b : a;
  }

  // 카메라: 움직이는 부분이 세로 화면 폭에 차고, 아래 조작판에 가리지 않게 위쪽에 놓는다
  function frame() {
    const box = new THREE.Box3();
    for (let d = 0; d < 360; d += 10) {
      const pts = solve(spec, d);
      box.expandByPoint(new THREE.Vector3(...[pts.C[0], 60, pts.C[1]]));
      for (const b of spec.bars) for (const e of barEnds(b, pts)) box.expandByPoint(new THREE.Vector3(e[0], 60, e[1]));
    }
    box.expandByScalar(12);
    const dir = new THREE.Vector3(0.05, 1.5, 0.6).normalize(), t = Math.tan(17.5 * Math.PI / 180);
    const size = box.getSize(new THREE.Vector3()), right = Yup.clone().cross(dir).normalize(), up = dir.clone().cross(right);
    const ext = (a) => Math.abs(a.x) * size.x + Math.abs(a.y) * size.y + Math.abs(a.z) * size.z;
    const asp = Math.min(1.8, innerWidth / Math.max(1, innerHeight));
    const dist = Math.max(ext(right) / 2 / (t * asp), ext(up) / 2 / (t * 0.42)) + ext(dir) / 2;
    box.translate(up.multiplyScalar(-dist * t * 0.33));
    return { box, opts: { dir: dir.toArray(), fit: dist * Math.sin(17.5 * Math.PI / 180) / (size.length() / 2), minDist: 20 } };
  }
  setAngle(0);
  return { root, holders, setAngle, setColor, frame };
}

export async function buildMotor1(loadPart, onProgress) {
  const mods = {};
  for (let i = 0; i < PART_IDS.length; i++) { mods[PART_IDS[i]] = await loadPart(PART_IDS[i]); onProgress?.((i + 1) / PART_IDS.length); }
  const root = new THREE.Group(), rigs = {};
  let code = null, colored = true;
  const rig = (c) => {
    if (!rigs[c]) { rigs[c] = buildOne(BY_CODE[c], mods); root.add(rigs[c].root); }
    return rigs[c];
  };
  function select(c) {
    code = c;
    rig(c).setColor(colored);
    for (const [k, r] of Object.entries(rigs)) r.root.visible = k === c;
    return BY_CODE[c];
  }
  select(MECHS[0].code);
  return {
    root, rig, select, count: MECHS.length,
    setAngle: (deg, dir) => rigs[code].setAngle(deg, dir),
    setColor: (on) => { colored = on; rigs[code].setColor(on); },
    frame: () => rigs[code].frame(),
  };
}

// tools/check-overlap.mjs motor-<코드> 용: 한 종류만 만든다
export async function buildCheck(loadPart, code) {
  const mods = {};
  for (const id of PART_IDS) mods[id] = await loadPart(id);
  const r = buildOne(BY_CODE[code], mods);
  return { root: r.root, order: { all: r.holders }, setAngle: r.setAngle, reset: () => r.setAngle(0) };
}
