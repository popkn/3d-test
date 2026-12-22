import * as THREE from 'three';
import { MECHS } from './mechs.js';
import { compile, solver, api, seams, legs, toWorld, layerY, T, SHEETS, ARM_L, PIN_L, FLOOR } from './engine.js';

// 모터 + 서보 메커니즘 9종: mechs-*.js의 판 · 관절 목록을 실제 부품 모델로 세우고, engine.js가 푼 위치로 움직인다.
export const PART_IDS = [
  'frame-big-main', ...Object.values(SHEETS).map((s) => s.id),
  'support-spacer', 'servo-digital', 'dc-motor-130-rs', 'wheel-guide-30-servo', 'wheel-guide-30-nylon', 'wheel-50-set',
  's-hook-35', 's-nut-blue', 'bolt-m3x6', 'bolt-m3x10', 'bolt-m26x10', 'nut-m3',
];
// 힘의 역할 색
export const ROLE = {
  motor: { dot: '🔴', color: 0xe5392f },   // 모터: 계속 도는 힘
  servo: { dot: '🟣', color: 0x8b46d9 },   // 서보: 자리(각도)를 정하는 힘
  carry: { dot: '🟡', color: 0xf0a01c },   // 힘을 전하는 막대
  out: { dot: '🔵', color: 0x2f7be6 },     // 일을 하는 부분
  guide: { dot: '🟢', color: 0x2ba56b },   // 길을 잡는 막대
  fix: { dot: '⚪', color: 0x7d7a74 },     // 움직이지 않는 판
};
export const stepsText = (m) => m.steps.map((s, i) => `${ROLE[s.role].dot} ${i + 1}. ${s.text}`).join(' → ');

const DEG = Math.PI / 180;
const UP = new THREE.Vector3(0, 1, 0);
const mats = new Map();
const flatMat = (color, basic) => {
  const k = `${color}${basic}`;
  if (!mats.has(k)) mats.set(k, basic ? new THREE.MeshBasicMaterial({ color, toneMapped: false, depthTest: false, transparent: true }) : new THREE.MeshStandardMaterial({ color, roughness: 0.5, metalness: 0 }));
  return mats.get(k);
};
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
  s.renderOrder = 20;
  return s;
}
function cone(color) {
  const m = new THREE.Mesh(new THREE.ConeGeometry(4.2, 8.5, 16).translate(0, 4, 0), flatMat(color, true));
  m.renderOrder = 15;
  return m;
}

function buildRig(m, mods) {
  const c = compile(m);
  if (c.errors.length) throw new Error(`${m.code}: ${c.errors.join(' / ')}`);
  const sv = solver(c), tool = api(c, sv);
  const root = new THREE.Group(), groups = {}, paint = [], holders = [];
  for (const n of Object.keys(c.bodies)) { groups[n] = new THREE.Group(); root.add(groups[n]); }
  const fixed = groups.ground;

  const add = (parent, id, pos, { up = 1, ry = 0, length } = {}) => {
    const mod = mods[id].build();
    mod.object3d.traverse((o) => { if (o !== mod.object3d && o.userData?.noBounds) o.visible = false; });
    if (length) mod.handles.setLength(length);
    const g = new THREE.Group();
    g.userData = { id, name: `${id} #${holders.length}` };
    holders.push(g);
    g.add(mod.object3d);
    g.rotation.set(up < 0 ? Math.PI : 0, up < 0 ? 0 : ry, 0);
    g.position.set(...pos);
    parent.add(g);
    return g;
  };
  const tint = (g, color, only) => g.traverse((o) => {
    if (o.isMesh && (!only || only(o))) paint.push([o, o.material, Array.isArray(o.material) ? o.material.map(() => flatMat(color)) : flatMat(color)]);
  });
  const post = (parent, [x, z], y, ls) => { for (const l of ls) { tint(add(parent, 'support-spacer', [x, y, z], { length: l }), 0xa9a69f); y += l; } };

  // ── 바닥판 · 다리 · 이음 판
  for (const [x, z] of c.boards) tint(add(fixed, 'frame-big-main', [x, 5, z]), 0xd3d0c9);
  for (const [x, z] of legs(c.boards)) { post(fixed, [x, z], 0, [5]); add(fixed, 'nut-m3', [x, FLOOR, z]); }
  for (const s of seams(c.boards, m.seamAt)) {
    tint(add(fixed, 'frame-option-pcb', [s.c[0], 3.4, s.c[1]], { ry: -s.a }), 0xa9a69f);
    for (const [x, z] of s.bolts) { add(fixed, 'bolt-m3x6', [x, FLOOR - 6, z]); add(fixed, 'nut-m3', [x, 1, z]); }
  }
  // ── 기둥
  for (const { p, hi } of c.stacks) {
    add(fixed, 'bolt-m3x6', [p[0], 11, p[1]], { up: -1 });
    post(fixed, p, FLOOR, [25, 25]);
    add(fixed, 'nut-m3', [p[0], layerY(hi + 1), p[1]]);
  }
  // ── 몸마다 판 · 고정 볼트 · 발
  for (const b of Object.values(c.bodies)) {
    const g = groups[b.name], color = b.drive ? ROLE[b.drive.type].color : b.name === 'ground' ? 0xa9a69f : ROLE[b.role].color;
    for (const s of b.sheets) tint(add(g, s.id, [s.c[0], layerY(s.L), s.c[1]], { ry: -s.a }), color);
    for (const f of b.fix) {
      const len = (f.hi - f.lo + 1) * T + 2.4 <= 6 ? 6 : 10;
      add(g, `bolt-m3x${len}`, [f.p[0], layerY(f.hi + 1) - len, f.p[1]]);
      add(g, 'nut-m3', [f.p[0], layerY(f.lo) - 2.4, f.p[1]]);
    }
    for (const f of b.feet) {
      const y = layerY(1) - 50;
      add(g, 'bolt-m3x6', [f[0], y + 6, f[1]], { up: -1 });
      post(g, f, y, [25, 25]);
      add(g, 'nut-m3', [f[0], layerY(2), f[1]]);
    }
  }
  // ── 모터 · 서보와 축에 끼운 것
  for (const d of c.drives) {
    const on = groups[d.on], g = groups[d.name], u = d.y0 - 10, color = ROLE[d.type].color;
    add(on, d.type === 'servo' ? 'servo-digital' : 'dc-motor-130-rs', [d.c[0], d.y0, d.c[1]], { ry: -d.rot });
    if (d.on === 'ground') for (const e of d.ears) {
      add(on, 'bolt-m3x6', [e[0], 11, e[1]], { up: -1 });
      post(on, e, FLOOR, u ? [25, 25] : [25]);
      add(on, 'nut-m3', [e[0], d.y0 + 24, e[1]]);
    } else for (const e of d.held) {
      add(on, 'bolt-m3x10', [e[0], layerY(d.top + 1) - 10, e[1]]);
      add(on, 'nut-m3', [e[0], layerY(d.top) - 4.8, e[1]]);
    }
    if (d.out === 'wheel') {
      // 바퀴 모델은 축이 z, 가운데 높이 25 → 눕혀서 축을 위로
      const w = add(g, 'wheel-50-set', [0, 51.6 + u, 25]);
      w.rotation.set(-Math.PI / 2, 0, 0);
      w.position.set(0, 51.6 + u, 25);
      tint(w, color, (o) => { for (let p = o; p; p = p.parent) if (p.userData?.noBounds === false) return true; return false; });
      add(g, 'bolt-m26x10', [0, 58.6 + u - 10, 0]);
      const line = new THREE.Mesh(new THREE.BoxGeometry(40, 0.6, 3), flatMat(0x3a3d42));   // 도는 것이 보이게 하는 줄무늬
      line.position.y = 58.9 + u;
      g.add(line);
      continue;
    }
    tint(add(g, d.type === 'servo' ? 'wheel-guide-30-servo' : 'wheel-guide-30-nylon', [0, 52.9 + u, 0], { up: -1 }), color);
    add(g, 'bolt-m26x10', [0, layerY(ARM_L) + T - 10, 0]);
    for (const p of d.armBolts) { add(g, 'bolt-m3x10', [p[0], layerY(ARM_L) + T - 10, p[1]]); add(g, 'nut-m3', [p[0], 48.1, p[1]]); }
  }
  for (const p of c.pins) {
    const g = groups[p.body];
    add(g, 'bolt-m3x6', [p.p[0], 59.2, p.p[1]], { up: -1 });
    add(g, 'support-spacer', [p.p[0], 54.8, p.p[1]], { length: 5 });
    add(g, 's-nut-blue', [p.p[0], layerY(PIN_L + p.n) + 6, p.p[1]], { up: -1 });
  }
  for (const j of c.joints) if (!j.pin) add(groups[j.A], 's-hook-35', [j.pa[0], j.head === 'up' ? layerY(j.lo + 2) : layerY(j.lo), j.pa[1]], { up: j.head === 'up' ? 1 : -1 });

  // ── 물체 (보여 주기용). 줄무늬로 도는 것이 보인다
  let obj = null, cap = null;
  if (m.object) {
    const O = m.object, h = O.y1 - O.y0;
    const mk = (geo, color) => { const x = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, roughness: 0.75 })); x.castShadow = x.receiveShadow = true; return x; };
    const round = (r, y0, y1, color, line) => {
      const g = new THREE.Group(), s = mk(new THREE.CylinderGeometry(r, r, y1 - y0, 48), color), t = mk(new THREE.BoxGeometry(r * 1.7, 0.6, 3), line);
      s.position.y = (y0 + y1) / 2; t.position.y = y1 + 0.3;
      g.add(s, t);
      return g;
    };
    if (O.shape === 'cyl') {
      obj = round(O.r, O.y0, O.y1, O.cap ? 0x8fc3b0 : 0xc79a6b, O.cap ? 0x8fc3b0 : 0x6b4a2b);
      if (O.cap) { cap = round(O.cap.r, O.cap.y0, O.cap.y1, 0xc79a6b, 0x6b4a2b); root.add(cap); }
    } else {
      obj = new THREE.Group();
      const s = mk(new THREE.BoxGeometry(O.w, h, O.d), 0xc79a6b), t = mk(new THREE.BoxGeometry(O.w * 0.8, 0.6, 3), 0x6b4a2b);
      s.position.y = (O.y0 + O.y1) / 2; t.position.y = O.y1 + 0.3;
      obj.add(s, t);
    }
    root.add(obj);
  }

  if (m.glass) {   // 닦을 유리판 (비쳐 보임)
    const G = m.glass, pane = new THREE.Mesh(new THREE.BoxGeometry(G.w, G.y1 - G.y0, G.d), new THREE.MeshStandardMaterial({ color: 0x9fd3ea, roughness: 0.1, transparent: true, opacity: 0.28, depthWrite: false }));
    pane.position.set(G.x, (G.y0 + G.y1) / 2, G.z);
    root.add(pane);
  }

  // ── 원리 표시: 번호 · 도는 방향(움직일 때만) · 끝이 움직이는 방향과 지나간 길
  const TOP = 92, marks = new THREE.Group();
  marks.userData.noBounds = true;
  root.add(marks);
  const P3 = (p, y = TOP) => new THREE.Vector3(p[0], y, p[1]);
  const box = new THREE.Box3(), trails = m.tips.map(() => []);
  for (let i = 0; i <= 160; i++) {
    const f = m.demo.at(m.demo.T * i / 160, tool), q = sv.goto(f.act).q;
    m.tips.forEach((t, k) => trails[k].push(P3(toWorld(q[t.body], t.p))));
    if (i % 8 === 0) {
      if (f.obj) { const p = P3([f.obj.x, f.obj.z], 70); box.expandByPoint(p.clone().addScalar(24)).expandByPoint(p.clone().addScalar(-24)); }
      for (const b of Object.values(c.bodies)) for (const s of b.sheets) for (const h of s.holes) box.expandByPoint(P3(toWorld(q[b.name], h), 60));
      for (const d of c.drives) { const p = P3(q[d.name], 70); box.expandByPoint(p.clone().addScalar(24)).expandByPoint(p.clone().addScalar(-24)); }
    }
  }
  for (const pts of trails) {
    const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: ROLE.out.color, transparent: true, opacity: 0.55, depthTest: false }));
    l.renderOrder = 14;
    marks.add(l);
  }
  // 손으로 돌릴 때 모터 방향: 데모에서 처음 도는 쪽
  const dirs = {};
  for (let i = 0; i < 160; i++) {
    const a = m.demo.at(m.demo.T * i / 160, tool).act, b = m.demo.at(m.demo.T * i / 160 + 0.02, tool).act;
    for (const d of c.drives) dirs[d.name] ||= Math.abs(b[d.name] - a[d.name]) > 0.05 ? Math.sign(b[d.name] - a[d.name]) : 0;
  }
  const size = Math.max(...box.getSize(new THREE.Vector3()).toArray()), k0 = Math.max(1, size / 190);
  const badges = m.steps.map((s, i) => { const b = badge(String(i + 1), ROLE[s.role].color); b.scale.setScalar(12 * k0); marks.add(b); return { b, at: s.at }; });
  const rings = c.drives.map((d) => {
    const g = new THREE.Group(), r = d.out === 'wheel' ? 18 : 24, arc = 1.5, color = ROLE[d.type].color;
    const ring = new THREE.Mesh(new THREE.TorusGeometry(r, 1.4, 8, 40, arc), flatMat(color, true)), tip = cone(color);
    ring.renderOrder = 15;
    tip.position.set(r * Math.cos(arc), r * Math.sin(arc), 0);
    tip.rotation.z = arc;
    g.add(ring, tip);
    g.rotation.x = Math.PI / 2;
    marks.add(g);
    return { g, d };
  });
  const arrows = m.tips.map((t) => {
    const g = new THREE.Group(), head = cone(ROLE.out.color);
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 1, 12).translate(0, 0.5, 0), flatMat(ROLE.out.color, true));
    shaft.renderOrder = 15;
    g.add(shaft, head);
    marks.add(g);
    return { g, shaft, head, t };
  });

  let on = false;
  // f = { act, obj }, next = 아주 조금 뒤의 act (화살표 방향용, 없으면 화살표를 숨김)
  function show(f, next, dt = 0.05) {
    const later = next && sv.goto(next).q, q = sv.goto(f.act).q;
    for (const [n, g] of Object.entries(groups)) if (n !== 'ground') { g.position.set(q[n][0], 0, q[n][1]); g.rotation.y = -q[n][2]; }
    if (obj) {
      obj.visible = !!f.obj;
      if (f.obj) { obj.position.set(f.obj.x, 0, f.obj.z); obj.rotation.y = -(f.obj.a || 0) * DEG; }
      if (cap) { cap.visible = !!f.obj; if (f.obj) { cap.position.set(f.obj.x, f.obj.capUp || 0, f.obj.z); cap.rotation.y = -(f.obj.capA || 0) * DEG; } }
    }
    if (on) {
      for (const { b, at } of badges) b.position.copy(P3(toWorld(q[at[0]], at[1]), TOP + 2));
      for (const { g, d } of rings) {
        const v = next ? (next[d.name] - f.act[d.name]) / dt : 0;
        g.visible = Math.abs(v) > 2;
        g.position.copy(P3(q[d.name]));
        g.scale.y = v < 0 ? -1 : 1;
      }
      for (const a of arrows) {
        a.g.visible = false;
        if (!later) continue;
        const p = toWorld(q[a.t.body], a.t.p), n = toWorld(later[a.t.body], a.t.p), v = [(n[0] - p[0]) / dt, (n[1] - p[1]) / dt], s = Math.hypot(...v);
        if (s < 2) continue;
        const L = Math.min(28, 6 + s * 0.3);
        a.g.visible = true;
        a.g.position.copy(P3(p));
        a.g.quaternion.setFromUnitVectors(UP, new THREE.Vector3(v[0], 0, v[1]).normalize());
        a.shaft.scale.y = L;
        a.head.position.y = L;
      }
    }
    return q;
  }
  const demo = (t) => { const f = m.demo.at(((t % m.demo.T) + m.demo.T) % m.demo.T, tool); return f; };
  function showDemo(t) {
    const tt = Math.min(((t % m.demo.T) + m.demo.T) % m.demo.T, m.demo.T - 0.06), f = demo(tt);
    show(f, demo(tt + 0.05).act);
    return f;
  }
  function setPrinciple(v) {
    on = v;
    marks.visible = v;
    for (const [o, a, b] of paint) o.material = v ? b : a;
  }
  // 카메라: 움직이는 부분이 화면 폭에 차고, 아래 조작판에 가리지 않게 위쪽에 놓는다. m.view = 화면 위쪽이 될 방향 [x, z]
  function frame() {
    const [vx, vz] = m.view || [0, -1], b = box.clone().expandByScalar(4);
    const dir = new THREE.Vector3(-vx * 0.6, 1.4, -vz * 0.6).normalize(), t = Math.tan(17.5 * DEG);
    const s = b.getSize(new THREE.Vector3()), right = UP.clone().cross(dir).normalize(), up = dir.clone().cross(right);
    const ext = (a) => Math.abs(a.x) * s.x + Math.abs(a.y) * s.y + Math.abs(a.z) * s.z;
    const asp = Math.min(1.8, innerWidth / Math.max(1, innerHeight));
    const dist = Math.max(ext(right) / 2 / (t * asp), ext(up) / 2 / (t * 0.42)) + ext(dir) / 2;
    b.translate(up.multiplyScalar(-dist * t * 0.33));
    return { box: b, opts: { dir: dir.toArray(), fit: (dist * Math.sin(17.5 * DEG)) / (s.length() / 2), minDist: 20 } };
  }
  setPrinciple(false);
  showDemo(0);
  return { root, show, showDemo, setPrinciple, frame, holders, dirs };
}

export async function buildCombo(loadPart, onProgress) {
  const mods = {};
  for (let i = 0; i < PART_IDS.length; i++) { mods[PART_IDS[i]] = await loadPart(PART_IDS[i]); onProgress?.((i + 1) / PART_IDS.length); }
  const root = new THREE.Group(), rigs = {};
  let code = null, why = true;
  return {
    root,
    select(k) {
      const m = MECHS.find((x) => x.code === k);
      if (!rigs[k]) { rigs[k] = buildRig(m, mods); root.add(rigs[k].root); }   // 고를 때 만든다 (처음 열 때 가볍게)
      for (const [n, r] of Object.entries(rigs)) r.root.visible = n === k;
      code = k;
      rigs[k].setPrinciple(why);
      return m;
    },
    show: (f, next, dt) => rigs[code].show(f, next, dt),
    showDemo: (t) => rigs[code].showDemo(t),
    setPrinciple(v) { why = v; rigs[code].setPrinciple(v); },
    frame: () => rigs[code].frame(),
    dirs: () => rigs[code].dirs,
  };
}

// 겹침 검사(tools/check-overlap.mjs)용: 한 메커니즘만 세운다. poses = 데모 한 바퀴 + 서보 끝 자세
export async function buildCheck(loadPart, code) {
  const mods = {};
  for (const id of PART_IDS) mods[id] = await loadPart(id);
  const m = MECHS.find((x) => x.code === code), r = buildRig(m, mods);
  return { root: r.root, order: { all: r.holders }, T: m.demo.T, showDemo: r.showDemo, reset: () => r.showDemo(0) };
}
