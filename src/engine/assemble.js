import * as THREE from 'three';
import { STATIC_PARTS, ENG, ENGINE_PART_IDS, SHEETS } from './assembly.js';

// 로보로보 7호 60° V6 6기통 400RPM 4행정 엔진 로봇 (ROBO-V6 400R)
// 6×DC 400RPM + 6×노란 Ø40 크랭크(120° 등간격) + 6×커넥팅로드(L1) + 6×3D 스테인리스 피스톤(L2)
// 12×120° L자 60° V-뱅크 오픈 실린더 블록 + 듀얼 실린더 헤드/밸브커버 + V-밸리 인테이크 + 배기 헤더 + 점화 LED 4기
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

export function solveEngine(deg720) {
  const { crankX, crankY, crankR: R, rodL: L, cylinders } = ENG;
  const cyls = [];
  let maxErr = 0;
  for (const c of cylinders) {
    const { u, n } = bankUV(c.side);
    const p = (((deg720 - c.phase) % 720) + 720) % 720;
    const phi = p * DEG;
    const cx = c.side * crankX;
    const cy = crankY;
    const ps = R * Math.cos(phi);
    const pd = R * Math.sin(phi);
    const px = cx + ps * u[0] + pd * n[0];
    const py = cy + ps * u[1] + pd * n[1];
    const sH = ps + Math.sqrt(Math.max(0, L * L - pd * pd));
    const hx = cx + sH * u[0];
    const hy = cy + sH * u[1];
    const err = Math.abs(Math.hypot(hx - px, hy - py) - L);
    if (err > maxErr) maxErr = err;
    const spark = (p < 26 || p > 694) ? 1 : 0;
    cyls.push({
      idx: c.idx, bay: c.bay, side: c.side, phase720: p,
      crankRad: Math.atan2(py - cy, px - cx),
      C: [cx, cy], P: [px, py], H: [hx, hy], u, n, sH,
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

  // 1. 정적 부품 (MOD 01, 02, 03 모터, 05 60° V-뱅크 · 헤드 · 인테이크 · 배기 · LED)
  for (const p of STATIC_PARTS) {
    const { g, handles } = makePart(mods, p.id, p.n, p.o, p.xdir, p.up, p.length, { fastener: p.fastener, ax: p.ax });
    root.add(g);
    push(p.mod, g);
    if (p.tag && handles?.led) ledHandles[p.tag] = handles.led;
  }

  // 2. MOD 03 & MOD 04 동적부: 6기통 노란 Ø40 크랭크 + 규칙 5.5 크랭크핀 + 커넥팅로드 + 3D 스테인리스 피스톤
  const dynCyls = [];
  for (const c of ENG.cylinders) {
    const zw = ENG.zBays[c.bay];
    const zWg = zw + ENG.zWgOff;     // zw - 46.6
    const zCrk1 = zw + ENG.zCrk1Off; // zw - 51.6
    const zCrk2 = zw + ENG.zCrk2Off; // zw - 53.2
    const cx = c.side * ENG.crankX;
    const cy = ENG.crankY;
    const tag = `#${c.idx} (${c.side < 0 ? '좌' : '우'})`;

    // MOD 03: 크랭크 피벗 (노란 Ø40 휠가이드 + 중심 M2.6 허브볼트 + r=10 서포트 5 + 후면 M3×6 + 전면 캡너트)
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

    // MOD 04: 커넥팅로드(소7, L1) + 피스톤 스커트(소4 플라스틱, L2) + S후크(2장 밀착) + 3D 스테인리스 크라운(L자 6×6) + 체결볼트/돔
    const rod = push('04', makePart(mods, 'frame-s7-pcb', `실린더 ${tag} 커넥팅로드 (소7 · L1)`,
      [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
    const skirt = push('04', makePart(mods, 'frame-s4-plastic', `실린더 ${tag} 피스톤 스커트 (소4 ABS · L2)`,
      [0, 0, 0], [1, 0, 0], [0, 0, -1], null, { ax: [0, 0, -1] }).g);
    const hook = push('04', makePart(mods, 's-hook-35', `실린더 ${tag} 손목핀 (후크 S35 · 2장 밀착)`,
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
    root.add(rod, skirt, hook, crown, crBolt1, crNut1, crBolt2, crNut2, domeBt, domeCap);

    dynCyls.push({ c, zCrk1, zCrk2, pv, rod, skirt, hook, crown, crBolt1, crNut1, crBolt2, crNut2, domeBt, domeCap });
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
      const [hx, hy] = st.H;
      const [ux, uy] = st.u;
      const { zCrk1, zCrk2 } = dc;

      // 1) 노란 Ø40 크랭크 회전
      dc.pv.rotation.z = st.crankRad;

      // 2) 커넥팅로드 (소7, L=60, CRANK L1)
      placeBarV(dc.rod, st.P, st.H, 1, -30, zCrk1);

      // 3) 피스톤 스커트 (소4 플라스틱, hole -5 @ H, CRANK L2)
      dc.skirt.position.set(hx + 5 * ux, hy + 5 * uy, zCrk2);
      setBasis(dc.skirt, [ux, uy, 0], [0, 0, -1]);

      // 4) S후크 손목핀 (머리 전면 zCrk2 - 1.6, 2장 3.20mm 밀착)
      dc.hook.position.set(hx, hy, zCrk2 - 1.6);
      setBasis(dc.hook, [1, 0, 0], [0, 0, -1]);

      // 5) 3D 스테인리스 피스톤 크라운 (L자 6×6, 후면 zCrk2, H+24에서 시작)
      dc.crown.position.set(hx + 24 * ux, hy + 24 * uy, zCrk2);
      setBasis(dc.crown, [ux, uy, 0], [0, 0, 1]);

      // 6) 크라운 체결 볼트(후면 머리 zCrk2+1.0, dir_in=-Z -> o.z=zCrk2-5.0) + 전면 너트(zCrk2-1.6)
      dc.crBolt1.position.set(hx + 10 * ux, hy + 10 * uy, zCrk2 - 5.0);
      dc.crNut1.position.set(hx + 10 * ux, hy + 10 * uy, zCrk2 - 1.6);
      dc.crBolt2.position.set(hx + 20 * ux, hy + 20 * uy, zCrk2 - 5.0);
      dc.crNut2.position.set(hx + 20 * ux, hy + 20 * uy, zCrk2 - 1.6);

      // 7) 피스톤 크라운 중앙 돔 (s=H+24, z=zCrk2+14, 볼트 아래 s=H+23 dir_in=+u -> o=H+29, 캡너트 위 s=H+24 -> o=H+30)
      const nu = [-ux, -uy, 0];
      dc.domeBt.position.set(hx + 29 * ux, hy + 29 * uy, zCrk2 + 14.0);
      setUpOnly(dc.domeBt, nu);
      dc.domeCap.position.set(hx + 30 * ux, hy + 30 * uy, zCrk2 + 14.0);
      setUpOnly(dc.domeCap, nu);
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
    { h: dynCyls[0].crown, title: '60° V6 커넥팅로드 · 3D 스테인리스 피스톤', note: '60mm 커넥팅로드(L1)와 소4 ABS 스커트(L2)를 후크 S35(정확히 2장 3.20mm)로 직결하고, 상단에 L자 6×6 18×18mm 3D 크라운 + 캡너트 돔을 강결' },
    { h: order['05'][0], title: '120° L자 60° V-뱅크 · 실린더 헤드 · 배기/흡기', note: '12개의 120° L자 프레임으로 정확한 60° V-뱅크 오픈 실린더 블록을 형성하고 듀얼 밸브커버, V-밸리 ITB 인테이크, 3-into-1 배기 헤더 및 점화 LED 4기를 통합' },
  ];

  return {
    root, order, count, mechSteps,
    setCrankDeg,
    getState: () => lastSol,
    reset: () => setCrankDeg(30, false),
  };
}
