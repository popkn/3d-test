import * as THREE from 'three';
import { STATIC_PARTS, ENG, ENGINE_PART_IDS, SHEETS } from './assembly.js';

// 로보로보 7호 60° V6 6기통 400RPM 4행정 엔진 로봇 (ROBO-V6 400R · Grounded 4-Bar Rocker)
// 모든 6개 피스톤/펌프가 V-밸리 상단 고정 회전축 G=(±15, 173.4)에 물리적 직결된 진짜 1-DOF 그라쇼프 4절 링크!
const DEG = Math.PI / 180;
const SQRT3_2 = Math.sqrt(3) / 2;
const UP_Y = new THREE.Vector3(0, 1, 0);

export { ENGINE_PART_IDS, SHEETS };

function bankUV(side) {
  return { u: [side * 0.5, SQRT3_2], n: [side * SQRT3_2, -0.5] };
}

function strokeLabel(phaseDeg) {
  const p = ((phaseDeg % 720) + 720) % 720;
  if (p < 180) return '폭발';
  if (p < 360) return '배기';
  if (p < 540) return '흡입';
  return '압축';
}

function circleInter(x1, y1, r1, x2, y2, r2, sgn) {
  const dx = x2 - x1, dy = y2 - y1;
  const d = Math.hypot(dx, dy);
  if (d < 1e-9 || d > r1 + r2 + 1e-5 || d < Math.abs(r1 - r2) - 1e-5) return [x1, y1];
  const a = (r1 * r1 - r2 * r2 + d * d) / (2 * d);
  const h = Math.sqrt(Math.max(0, r1 * r1 - a * a));
  return [x1 + (a * dx) / d - (sgn * h * dy) / d, y1 + (a * dy) / d + (sgn * h * dx) / d];
}

export function solveEngine(deg720) {
  const { crankX, crankY, crankR: R, rodL: L, pivotX, pivotY, rockerL: Lr, cylinders } = ENG;
  const cyls = [];
  let maxErr = 0;
  for (const c of cylinders) {
    const { u, n } = bankUV(c.side);
    const p = (((deg720 - c.phase) % 720) + 720) % 720;
    const phi = p * DEG;
    const cx = c.side * crankX;
    const cy = crankY;
    const gx = c.side * pivotX;
    const gy = pivotY;
    const ps = R * Math.cos(phi);
    const pd = R * Math.sin(phi);
    const px = cx + ps * u[0] + pd * n[0];
    const py = cy + ps * u[1] + pd * n[1];

    // 1-DOF 그라쇼프 4절 링크 교점 H (외측 브랜치)
    const h1 = circleInter(px, py, L, gx, gy, Lr, +1);
    const h2 = circleInter(px, py, L, gx, gy, Lr, -1);
    const H = (c.side * h1[0] > c.side * h2[0]) ? h1 : h2;
    const [hx, hy] = H;
    const rdx = (hx - gx) / Lr, rdy = (hy - gy) / Lr;
    const rux = -c.side * rdy, ruy = c.side * rdx;

    const sH = (hx - cx) * u[0] + (hy - cy) * u[1];
    const err = Math.max(
      Math.abs(Math.hypot(hx - px, hy - py) - L),
      Math.abs(Math.hypot(hx - gx, hy - gy) - Lr),
    );
    if (err > maxErr) maxErr = err;
    const spark = (p < 26 || p > 694) ? 1 : 0;
    cyls.push({
      idx: c.idx, bay: c.bay, side: c.side, phase720: p,
      crankRad: Math.atan2(py - cy, px - cx),
      C: [cx, cy], P: [px, py], G: [gx, gy], H: [hx, hy],
      rDir: [rdx, rdy], rUp: [rux, ruy], sH,
      stroke: strokeLabel(p), spark,
    });
  }
  const firing = cyls.find((x) => x.spark);
  return {
    deg720,
    cyls,
    sparkBay: [
      (cyls[0].spark || cyls[1].spark) ? 1 : 0,
      (cyls[2].spark || cyls[3].spark) ? 1 : 0,
      (cyls[4].spark || cyls[5].spark) ? 1 : 0,
    ],
    firingIdx: firing ? firing.idx : 0,
    err: maxErr,
  };
}

function hideDemo(obj) {
  obj.traverse((o) => { if (o !== obj && o.userData?.noBounds) o.visible = false; });
}

const _X = new THREE.Vector3(), _Y = new THREE.Vector3(), _Z = new THREE.Vector3(), _M = new THREE.Matrix4();
function setBasis(obj, xdir, up) {
  _X.set(xdir[0], xdir[1], xdir[2]).normalize();
  _Y.set(up[0], up[1], up[2]).normalize();
  _Z.crossVectors(_X, _Y).normalize();
  _M.makeBasis(_X, _Y, _Z);
  obj.quaternion.setFromRotationMatrix(_M);
}

function setUpOnly(obj, up) {
  _Y.set(up[0], up[1], up[2]).normalize();
  if (_Y.y < -0.9999) obj.quaternion.setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI);
  else obj.quaternion.setFromUnitVectors(UP_Y, _Y);
}

function makePart(mods, pid, name, o, xdir, up, length, extra = {}) {
  const m = mods[pid].build();
  hideDemo(m.object3d);
  if (pid === 'support-spacer' && length && m.handles?.setLength) m.handles.setLength(length);
  const g = new THREE.Group();
  g.userData = { id: pid, name, fastener: !!extra.fastener, axis: extra.ax || up || [0, 0, -1] };
  g.add(m.object3d);
  if (xdir && up) setBasis(g, xdir, up);
  else if (up) setUpOnly(g, up);
  if (o) g.position.set(o[0], o[1], o[2]);
  return { g, handles: m.handles || null };
}

function placeBarV(holder, pA, pB, layer, h0, zBase) {
  const dx = pB[0] - pA[0], dy = pB[1] - pA[1];
  const len = Math.hypot(dx, dy) || 1;
  const ux = dx / len, uy = dy / len;
  holder.position.set(pA[0] - h0 * ux, pA[1] - h0 * uy, zBase - 1.6 * (layer - 1));
  setBasis(holder, [ux, uy, 0], [0, 0, -1]);
}

function setLedGlow(ledHandle, level) {
  if (!ledHandle) return;
  if (typeof ledHandle.userData?.setLevel === 'function') {
    ledHandle.userData.setLevel(level);
    return;
  }
  if (typeof ledHandle.setLit === 'function') { ledHandle.setLit(level); return; }
  ledHandle.traverse((o) => {
    if (o.isMesh && o.material && 'emissiveIntensity' in o.material) {
      o.material.emissiveIntensity = level > 0.05 ? 0.35 + level * 2.2 : 0.05;
    }
  });
}

export async function buildEngine(loadPart, onProgress) {
  const mods = {};
  for (let i = 0; i < ENGINE_PART_IDS.length; i++) {
    const id = ENGINE_PART_IDS[i];
    mods[id] = await loadPart(id);
    if (onProgress) onProgress((i + 1) / ENGINE_PART_IDS.length);
  }

  const root = new THREE.Group();
  const order = { '01': [], '02': [], '03': [], '04': [], '05': [] };
  const push = (mod, g) => { order[mod].push(g); return g; };

  const ledHandles = { sparkBay0: null, sparkBay1: null, sparkBay2: null, status: null };

  // 1. 정적 부품 (MOD 01, 02, 03 모터, 04 고정 회전축 G 페데스탈/베어링, 05 60° V-뱅크 · 헤드 · 배기 · LED)
  for (const p of STATIC_PARTS) {
    const { g, handles } = makePart(mods, p.id, p.n, p.o, p.xdir, p.up, p.length, { fastener: p.fastener, ax: p.ax });
    root.add(g);
    push(p.mod, g);
    if (p.tag && handles?.led) ledHandles[p.tag] = handles.led;
  }

  // 2. MOD 03 & MOD 04 동적부: 6기통 노란 Ø40 크랭크 + 커넥팅로드(L1) + 고정 회전축 G 로커 펌프(L2) + 3D 스테인리스 피스톤 크라운
  const dynCyls = [];
  for (const c of ENG.cylinders) {
    const zw = ENG.zBays[c.bay];
    const zWg = zw + ENG.zWgOff;     // zw - 46.4
    const zCrk1 = zw + ENG.zCrk1Off; // zw - 51.4
    const zCrk2 = zw + ENG.zCrk2Off; // zw - 53.0 (고정 회전축 G 서포트 5 끝단과 0.0000mm 정합!)
    const cx = c.side * ENG.crankX;
    const cy = ENG.crankY;
    const tag = `#${c.idx} (${c.side < 0 ? '좌' : '우'})`;

    // MOD 03: 노란 Ø40 크랭크 피벗 + 허브볼트 + 규칙 5.5 L=5 크랭크핀 저널 + 후면 볼트 + 전면 캡너트
    const pv = new THREE.Group();
    pv.position.set(cx, cy, zWg);
    root.add(pv);
    const wg = makePart(mods, 'wheel-guide-40-yellow', `크랭크 ${tag} 노란 Ø40 카운터웨이트`,
      [0, 0, 2.7], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g;
    const bt = makePart(mods, 'bolt-m26x10', `크랭크 ${tag} 허브 축 볼트`,
      [0, 0, 10.0], null, [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g;
    const pinSp = makePart(mods, 'support-spacer', `크랭크 ${tag} 크랭크핀 저널 (서포트 5)`,
      [ENG.crankR, 0, 0], null, [0, 0, -1], 5, { ax: [0, 0, -1] }).g;
    const pinBt = makePart(mods, 'bolt-m3x6', `크랭크 ${tag} 크랭크핀 후면 볼트`,
      [ENG.crankR, 0, -3.0], null, [0, 0, 1], null, { fastener: true, ax: [0, 0, 1] }).g;
    const pinCap = makePart(mods, 'cap-nut-m3', `크랭크 ${tag} 크랭크핀 캡너트`,
      [ENG.crankR, 0, -12.6], null, [0, 0, 1], null, { fastener: true, ax: [0, 0, -1] }).g;
    pv.add(wg, bt, pinSp, pinBt, pinCap);
    push('03', wg);
    push('03', bt);
    push('03', pinSp);
    push('03', pinBt);
    push('03', pinCap);

    // MOD 04: 커넥팅로드(L1) + 고정 회전축 G 로커 펌프 암(L2) + S후크(2장 밀착) + L자 6×6 3D 크라운 + 체결볼트/돔
    const rod = push('04', makePart(mods, 'frame-s7-pcb', `실린더 ${tag} 커넥팅로드 (소7 68mm · L1)`,
      [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
    const rocker = push('04', makePart(mods, 'frame-s7-pcb', `실린더 ${tag} 고정 회전축 로커 펌프 (소7 68mm · L2)`,
      [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
    const hook = push('04', makePart(mods, 's-hook-35', `실린더 ${tag} 손목핀 H (후크 S35 · 2장 밀착)`,
      [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
    const crown = push('04', makePart(mods, 'l-frame-6x6', `실린더 ${tag} 3D 스테인리스 피스톤 크라운 (L자 6×6)`,
      [0, 0, 0], [1, 0, 0], [0, 0, 1], null, { ax: [0, 0, 1] }).g);
    const crBolt1 = push('04', makePart(mods, 'bolt-m3x6', `실린더 ${tag} 크라운 고정 볼트 #1`,
      [0, 0, 0], null, [0, 0, 1], null, { fastener: true, ax: [0, 0, 1] }).g);
    const crNut1 = push('04', makePart(mods, 'nut-m3', `실린더 ${tag} 크라운 고정 너트 #1`,
      [0, 0, 0], null, [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
    const crBolt2 = push('04', makePart(mods, 'bolt-m3x6', `실린더 ${tag} 크라운 고정 볼트 #2`,
      [0, 0, 0], null, [0, 0, 1], null, { fastener: true, ax: [0, 0, 1] }).g);
    const crNut2 = push('04', makePart(mods, 'nut-m3', `실린더 ${tag} 크라운 고정 너트 #2`,
      [0, 0, 0], null, [0, 0, -1], null, { fastener: true, ax: [0, 0, -1] }).g);
    const domeBt = push('04', makePart(mods, 'bolt-m3x6', `실린더 ${tag} 피스톤 돔 볼트`,
      [0, 0, 0], null, [0, -1, 0], null, { fastener: true, ax: [0, -1, 0] }).g);
    const domeCap = push('04', makePart(mods, 'cap-nut-m3', `실린더 ${tag} 피스톤 크라운 돔 캡너트`,
      [0, 0, 0], null, [0, -1, 0], null, { fastener: true, ax: [0, 1, 0] }).g);
    root.add(rod, rocker, hook, crown, crBolt1, crNut1, crBolt2, crNut2, domeBt, domeCap);

    dynCyls.push({ c, zCrk1, zCrk2, pv, rod, rocker, hook, crown, crBolt1, crNut1, crBolt2, crNut2, domeBt, domeCap });
  }

  let curDeg = 30;
  let lastSol = null;
  function setCrankDeg(deg720, running = false) {
    curDeg = ((deg720 % 720) + 720) % 720;
    const r = solveEngine(curDeg);
    lastSol = r;

    for (let i = 0; i < dynCyls.length; i++) {
      const dc = dynCyls[i];
      const st = r.cyls[i];
      const [gx, gy] = st.G;
      const [hx, hy] = st.H;
      const [rdx, rdy] = st.rDir;
      const [rux, ruy] = st.rUp;
      const { zCrk1, zCrk2 } = dc;

      // 1) 노란 Ø40 크랭크 회전
      dc.pv.rotation.z = st.crankRad;

      // 2) 커넥팅로드 (소7 68mm, L=60, CRANK L1: hole -30 @ P, +30 @ H)
      placeBarV(dc.rod, st.P, st.H, 1, -30, zCrk1);

      // 3) 고정 회전축 로커 펌프 암 (소7 68mm, L=50, CRANK L2: hole -25 @ G, +25 @ H)
      placeBarV(dc.rocker, st.G, st.H, 2, -25, zCrk1);

      // 4) S후크 손목핀 H (머리 전면 zCrk2 - 1.6, 로드+로커 3.20mm 2장 밀착)
      dc.hook.position.set(hx, hy, zCrk2 - 1.6);
      setBasis(dc.hook, [1, 0, 0], [0, 0, -1]);

      // 5) 3D 스테인리스 피스톤 크라운 (L자 6×6, 로커 암 후면 zCrk2, t=25(hole 0) & t=35(hole +10) 2볼트 강결)
      //    mid M = G + 30*rDir, crown top at M + 14*rUp (xdir = rUp, up = +Z → base holes x_l=-14, z_l=±5 = t=25,35!)
      const mx = gx + 30 * rdx, my = gy + 30 * rdy;
      dc.crown.position.set(mx + 14 * rux, my + 14 * ruy, zCrk2);
      setBasis(dc.crown, [rux, ruy, 0], [0, 0, 1]);

      // 6) 크라운 체결 볼트(후면 머리 zCrk2+1.0, dir_in=-Z -> o.z=zCrk2-5.0) + 전면 너트(zCrk2-1.6)
      const b1x = gx + 25 * rdx, b1y = gy + 25 * rdy;
      const b2x = gx + 35 * rdx, b2y = gy + 35 * rdy;
      dc.crBolt1.position.set(b1x, b1y, zCrk2 - 5.0);
      dc.crNut1.position.set(b1x, b1y, zCrk2 - 1.6);
      dc.crBolt2.position.set(b2x, b2y, zCrk2 - 5.0);
      dc.crNut2.position.set(b2x, b2y, zCrk2 - 1.6);

      // 7) 피스톤 크라운 중앙 돔 (crown top M+14*rUp, z=zCrk2+14, dir_out=+rUp)
      const nru = [-rux, -ruy, 0];
      dc.domeBt.position.set(mx + 19 * rux, my + 19 * ruy, zCrk2 + 14.0);
      setUpOnly(dc.domeBt, nru);
      dc.domeCap.position.set(mx + 20 * rux, my + 20 * ruy, zCrk2 + 14.0);
      setUpOnly(dc.domeCap, nru);
    }

    setLedGlow(ledHandles.sparkBay0, r.sparkBay[0]);
    setLedGlow(ledHandles.sparkBay1, r.sparkBay[1]);
    setLedGlow(ledHandles.sparkBay2, r.sparkBay[2]);
    setLedGlow(ledHandles.status, running ? 1 : 0.25);
    return r;
  }

  setCrankDeg(30, false);

  const count = Object.values(order).reduce((s, arr) => s + arr.length, 0);
  const mechSteps = [
    { h: dynCyls[0].pv.children[0], title: '6기통 400RPM 노란 Ø40 크랭크 카운터웨이트', note: '6개의 DC 400RPM 모터 축에 Ø40 노란 휠가이드를 120° 등간격(0°~600°)으로 배치하고 규칙 5.5 L=5 서포트 크랭크핀 저널로 허브볼트를 +3.65mm 회피' },
    { h: dynCyls[0].rocker, title: '고정 회전축(G) 1-DOF 4절 로커 펌프 · 3D 피스톤', note: '각 펌프 암의 한쪽 끝을 V-밸리 상단 고정 회전축 G(L자 2×2 + 서포트 5 + 캡너트)에 직결하고 반대쪽 H를 후크 S35(2장 3.20mm)로 커넥팅로드와 연결해 공중 부양 없는 1-DOF 4절 왕복 펌프 구현' },
    { h: order['05'][0], title: '120° L자 60° V-뱅크 · 실린더 헤드 · 배기/흡기', note: '6개의 120° L자 프레임으로 정확한 60° V-뱅크 오픈 실린더 블록을 형성하고 듀얼 밸브커버, V-밸리 로커 브릿지, 3-into-1 배기 헤더 및 점화 LED 4기를 통합' },
  ];

  return {
    root, order, count, mechSteps,
    setCrankDeg,
    getState: () => lastSol,
    reset: () => setCrankDeg(30, false),
  };
}
