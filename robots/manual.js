import * as THREE from 'three';
import { partBounds } from '../src/viewer/scene.js';

// 공식 조립도 방식 페이지 만들기 (ASSEMBLY_RULES.md 13장 · docs/stage-2-modeling.md "조립도")
// 로보로보 공식 조립도(InvertBot · SpaceBot)처럼 한 페이지 = 한 단계:
//   ① 단계 번호  ② 이번에 필요한 부품과 수량  ③ "끼우기" 그림 (새 부품을 체결 방향으로 띄우고 가이드선)
//   ④ "완성" 그림 (새 볼트 자리에 동그라미 + 메인 프레임 구멍 좌표 A~I · 1~13)
// 그림은 앱이 로봇 3D 모델로 바로 그린다 (파일 저장 없음). 이 모듈은 부품 위치 · 표시할 점만 정한다.

const V3 = THREE.Vector3;
// 메인 프레임 구멍 좌표: 긴 쪽 1~13, 짧은 쪽 A~I (가운데 5 mm 사이 줄도 한 칸으로 셈, 공식 인쇄와 같음)
const G13 = [-55, -45, -35, -25, -15, -5, 0, 5, 15, 25, 35, 45, 55];
const G9 = [-35, -25, -15, -5, 0, 5, 15, 25, 35];
const ROWS = 'ABCDEFGHI';
const GRID_PARTS = new Set(['frame-main-pcb', 'frame-main-plastic']);
const MAX_PARTS = 4, MAX_ITEMS = 26;        // 한 페이지에 새 구조 부품 4종류 · 전체 26개까지

// 표시 이름: 배치 이름 괄호 안의 부품 이름 (예: "차체 바닥판 왼 (메인 PCB 8×12)" → "메인 PCB 8×12")
const ID_NAMES = {
  'frame-main-pcb': '메인프레임 (PCB)', 'frame-main-plastic': '메인프레임 (플라스틱)', 'frame-mid-pcb': '중프레임 (PCB)',
  'frame-mid-plastic': '중프레임 (플라스틱)', 'frame-option-pcb': '옵션프레임 (PCB)', 'frame-big-main': '빅 메인프레임',
  'motor-frame-3x3': '모터프레임', 'battery-case-4aa': '배터리케이스', 'cpu-board-8m': 'CPU보드', 'bt-module': '블루투스 모듈',
  'servo-digital': '서보모터', 'dc-motor-130-rs': 'DC모터 130rpm', 'dc-motor-400-rs': 'DC모터 400rpm', 'dc-motor-130-dual': 'DC모터 양축',
  'bolt-m3x6': '볼트 3×6', 'bolt-m3x10': '볼트 3×10', 'bolt-m26x10': '볼트 2.6×10', 'motor-drive-set': '모터 드라이브 확장 세트',
  'caterpillar-wheel-guide': '휠가이드 (육각)', 'caterpillar-sprocket': '캐터필러 톱니 휠', 'axle-guide': '축가이드', 'shaft-75': '축 75mm',
  'caterpillar-link': '궤도 마디', 'caterpillar-rubber': '궤도 러버', 'caterpillar-track': '캐터필러 (마디 + 러버)',
  'led-board-red-s': 'LED 보드 (빨강)', 'led-board-green-s': 'LED 보드 (초록)', 'led-board-orange-s': 'LED 보드 (주황)',
  'buzzer-board-s': '부저 보드', 'sensor-touch': '접촉 센서', 'sensor-ir-tr': '적외선 센서', 'sensor-color': '컬러 센서',
  'rgb-led-bright': 'RGB LED 보드', 'grab': '그랩 (집게)', 'l-frame-2x2': 'L자 2×2', 'l-frame-2x6': 'L자 2×6', 'l-frame-2x1': 'L자 2×1',
  'wheel-guide-30-servo': '휠가이드 (서보)', 'wheel-guide-30-nylon': '휠가이드 Ø30', 'wheel-guide-40-yellow': '휠가이드 Ø40',
};
export function partLabel(name = '', id = '') {
  const track = name.match(/마디\s*(\d+)(?:\s*\+\s*[^\d+)]*(\d+))?/);
  if (track) return `궤도 한 줄 (마디 ${track[1]} + 러버 ${track[2] || track[1]})`;
  if (ID_NAMES[id]) return ID_NAMES[id];
  const m = name.match(/\(([^()]*)\)\s*$/);
  let s = (m ? m[1] : name).split(/[,·]/)[0].trim();
  if (/^서포트\s*\d/.test(s)) s = s.replace(/^서포트\s*(\d+(?:\.\d+)?)/, '서포트 $1mm');
  if (id === 'nut-m3') s = '너트 M3';
  if (id === 'cap-nut-m3') s = '캡너트 M3';
  return s || id;
}

function localBox(h) {
  h.updateMatrixWorld(true);
  const inv = h.matrixWorld.clone().invert(), box = new THREE.Box3(), tmp = new THREE.Box3(), m = new THREE.Matrix4();
  h.traverse((o) => {
    if (!o.isMesh || o.userData.noBounds) return;
    if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
    m.multiplyMatrices(inv, o.matrixWorld);
    box.union(tmp.copy(o.geometry.boundingBox).applyMatrix4(m));
  });
  return box;
}
const nearest = (arr, x) => { let k = 0; for (let i = 1; i < arr.length; i++) if (Math.abs(arr[i] - x) < Math.abs(arr[k] - x)) k = i; return k; };

export function makeManual({ root, steps, items, modules, frameOpts = {}, wiring = [], explodeScale = 1.8 }) {
  // ── 단계 묶기: 구조 부품(1~4종) + 그 부품을 거는 볼트 · 너트 = 한 페이지
  const pages = [];
  let pg = null;
  const close = () => { if (pg && pg.items.length) pages.push(pg); pg = null; };
  for (const s of steps) {
    if (s.isTest || !s.items.length) continue;
    const kinds = pg ? new Set(pg.items.filter((it) => !it.fastener).map((it) => it.h.userData.id)) : null;
    // 같은 부품을 같은 방법으로 여러 번 다는 것(서포트+너트 ×4 등)은 한 페이지로 ("같은 방법으로 4개")
    const again = !s.fastener && kinds && kinds.has(s.items[0].h.userData.id);
    if (pg && (pg.mi !== s.mi
      || (!s.fastener && pg.hasFast && !again)
      || (!s.fastener && !kinds.has(s.items[0].h.userData.id) && kinds.size >= MAX_PARTS)
      || pg.items.length + s.items.length > MAX_ITEMS)) close();
    if (!pg) pg = { mi: s.mi, items: [], hasFast: false };
    pg.items.push(...s.items);
    if (s.fastener) pg.hasFast = true;
  }
  close();
  // 서포트만 세우는 페이지는 그 위에 올리는 다음 페이지와 합친다 (공식: "배터리케이스 + 40mm서포트" 한 단계)
  for (let k = pages.length - 2; k >= 0; k--) {
    const a = pages[k], b = pages[k + 1];
    const onlySp = a.items.every((it) => it.fastener || it.h.userData.id === 'support-spacer');
    if (onlySp && a.mi === b.mi && a.items.length + b.items.length <= MAX_ITEMS + 6) { a.items.push(...b.items); pages.splice(k + 1, 1); }
  }

  // 부품 상자 (완성 자세 기준) · 볼트 머리 방향
  root.updateMatrixWorld(true);
  for (const it of items) {
    it.box = partBounds(it.h);
    it.dir = (it.expDir && it.expDir.lengthSq() > 1e-6 ? it.expDir.clone() : it.come.clone()).normalize();
  }
  const plates = items.filter((it) => GRID_PARTS.has(it.h.userData.id)).map((it) => {
    const lb = localBox(it.h), size = lb.getSize(new V3()), c = lb.getCenter(new V3());
    const ax = [0, 1, 2].sort((a, b) => size.getComponent(a) - size.getComponent(b));   // 얇은 축 · 짧은 축 · 긴 축
    return { it, c, n: ax[0], short: ax[1], long: ax[2], inv: it.h.matrixWorld.clone().invert(), page: -1 };
  });

  const pageOf = new Map();
  pages.forEach((p, i) => {
    p.no = i + 1;
    for (const it of p.items) pageOf.set(it, i);
    const cnt = new Map();
    for (const it of p.items) {
      const k = partLabel(it.h.userData.name, it.h.userData.id);
      const e = cnt.get(k) || { name: k, count: 0, fastener: it.fastener, first: it };
      e.count++;
      cnt.set(k, e);
    }
    p.need = [...cnt.values()].sort((a, b) => a.fastener - b.fastener);
    p.module = modules[p.mi];
    // 아래에서 끼우는 부품이 많으면 뒤집어 본다 (공식 조립도도 바닥 작업은 뒤집은 그림)
    const parts = p.items.filter((it) => !it.fastener);
    const ups = (parts.length ? parts : p.items).map((it) => it.dir.y);
    p.bottom = ups.reduce((a, b) => a + b, 0) / ups.length < -0.35;
  });
  for (const pl of plates) pl.page = pageOf.get(pl.it) ?? -1;

  // 띄운 위치: 부품은 체결 방향으로 크게, 볼트는 자기가 지나가는 새 부품보다 더 바깥으로
  function offsets(p) {
    const off = new Map();
    const parts = p.items.filter((it) => !it.fastener);
    for (const it of parts) off.set(it, it.come.clone().multiplyScalar(explodeScale));
    for (const it of p.items) {
      if (!it.fastener) continue;
      let extra = 0;
      for (const q of parts) {
        const o = off.get(q), along = o.dot(it.dir);
        if (along > 1 && q.box.clone().expandByScalar(8).containsPoint(it.c)) extra = Math.max(extra, along);
      }
      off.set(it, it.dir.clone().multiplyScalar(24 * explodeScale + extra));
    }
    return off;
  }

  function place(it, o) {
    if (it.place) { it.place(o ? o.clone().applyQuaternion(it.inv) : null); return; }
    if (!o) { it.h.position.copy(it.p0); it.h.quaternion.copy(it.q0); return; }
    it.h.position.copy(it.p0).add(o.clone().applyQuaternion(it.inv));
    it.h.quaternion.copy(it.q0);
  }

  // 볼트 머리 (머리 방향 끝 점)
  const headOf = (it) => {
    const h = it.box.getSize(new V3()), d = it.dir;
    return it.c.clone().addScaledVector(d, (Math.abs(d.x) * h.x + Math.abs(d.y) * h.y + Math.abs(d.z) * h.z) / 2);
  };

  // 메인 프레임 구멍 이름
  function holeName(p, pt, pageIdx) {
    let best = null;
    for (const pl of plates) {
      if (pl.page > pageIdx || pl.page < 0) continue;
      const l = pt.clone().applyMatrix4(pl.inv).sub(pl.c);
      if (Math.abs(l.getComponent(pl.n)) > 14) continue;
      const u = l.getComponent(pl.long), v = l.getComponent(pl.short);
      const i = nearest(G13, u), j = nearest(G9, v);
      const err = Math.hypot(G13[i] - u, G9[j] - v);
      if (err < 2.2 && (!best || err < best.err)) best = { err, name: `${ROWS[j]}${i + 1}`, pl };
    }
    return best;
  }

  return {
    pages: pages.map((p) => ({ no: p.no, module: p.module.no, moduleName: p.module.name.split(' (')[0], need: p.need.map(({ name, count, fastener }) => ({ name, count, fastener })), bottom: p.bottom })),
    wiring: wiring.length > 0,
    wiringPages: Math.ceil(wiring.length / 8),   // 한 페이지에 포트 8개까지
    // 보는 방향: 기본 방향 + 이번 부품이 붙는 쪽(앞 · 뒤 · 왼 · 오른)이 보이는 대각선을 고른다
    camDir(i) {
      const d0 = new V3(...(frameOpts.dir || [-0.75, 0.8, 1])).normalize();
      const p = pages[i];
      if (!p) return d0;
      if (p.cam) return p.cam.clone();
      const y = p.bottom ? -Math.abs(d0.y) : Math.abs(d0.y);
      const cc = new V3(), pc = new V3();
      let np = 0;
      for (const it of p.items) cc.add(it.c);
      cc.multiplyScalar(1 / p.items.length);
      for (const it of items) if ((pageOf.get(it) ?? 1e9) < i) { pc.add(it.c); np++; }
      const rel = np ? cc.clone().sub(pc.multiplyScalar(1 / np)).setY(0) : new V3();
      const h0 = Math.hypot(d0.x, d0.z) || 1;
      let best = null, bs = -1e9;
      for (const [sx, sz] of [[Math.sign(d0.x) || -1, Math.sign(d0.z) || 1], [-(Math.sign(d0.x) || -1), Math.sign(d0.z) || 1], [Math.sign(d0.x) || -1, -(Math.sign(d0.z) || 1)], [-(Math.sign(d0.x) || -1), -(Math.sign(d0.z) || 1)]]) {
        const d = new V3(Math.abs(d0.x) * sx, y, Math.abs(d0.z) * sz).normalize();
        const hz = new V3(d.x, 0, d.z).normalize();
        const sc = (rel.length() > 8 ? hz.dot(rel.clone().normalize()) : 0) + 0.35 * (hz.x * d0.x + hz.z * d0.z) / h0;
        if (sc > bs) { bs = sc; best = d; }
      }
      p.cam = best;
      return best.clone();
    },
    // which: 'parts' (끼우기) | 'done' (완성) | 'cover' (표지) | 'wiring' (전선)
    pose(i, which, chunk = 0) {
      const p = pages[i];
      const ann = { guides: [], labels: [], rings: [], holes: [], corners: [], focus: new THREE.Box3() };
      const off = which === 'parts' ? offsets(p) : new Map();
      const offF = which === 'parts' || !p ? off : offsets(p);   // 두 그림의 크기를 비슷하게 (완성은 조금 더 확대)
      for (const it of items) {
        const k = pageOf.get(it) ?? 1e9;
        const vis = which === 'cover' || which === 'wiring' ? true : k <= i;
        it.h.visible = vis;
        place(it, k === i ? off.get(it) : null);
      }
      root.updateMatrixWorld(true);
      if (which === 'cover' || which === 'wiring') {
        for (const it of items) ann.focus.union(it.box);
        if (which === 'wiring') {
          for (const w of wiring.slice(chunk * 8, chunk * 8 + 8)) {
            const it = items.find((x) => !x.fastener && w.match.test(x.h.userData.name || ''));
            if (it) ann.labels.push({ text: w.port, sub: w.label, at: partBounds(it.h).getCenter(new V3()), kind: 'port' });
          }
        }
        return ann;
      }
      // 화면 맞춤: 이번 부품(띄운 자리 + 제자리) 중심, 앞 단계 부품은 너무 크지 않으면 같이
      const cur = new THREE.Box3(), prev = new THREE.Box3();
      for (const it of p.items) {
        cur.union(it.box);
        const o = offF.get(it);
        if (o) cur.union(it.box.clone().translate(o));
      }
      for (const it of items) if ((pageOf.get(it) ?? 1e9) < i) prev.union(it.box);
      ann.focus.copy(cur);
      if (!prev.isEmpty()) {
        const dc = cur.getSize(new V3()).length(), all = prev.clone().union(cur), dp = all.getSize(new V3()).length();
        if (dp < dc * 2.6) ann.focus.copy(all);
        else {
          // 앞 단계 덩어리가 아주 크면: 이번 부품 둘레를 넉넉히 (어디에 붙는지 보이게)
          const want = Math.max(dc * 1.4, dp * 0.4), grow = Math.max(0, (want - dc) / 2 / Math.sqrt(3));
          ann.focus.expandByScalar(grow).intersect(all);
        }
      }
      if (which === 'done') {
        // 끼우기 그림과 같은 틀에서 이번 부품 쪽으로 1.35배 확대
        const fin = new THREE.Box3();
        for (const it of p.items) fin.union(it.box);
        const size = ann.focus.getSize(new V3()).multiplyScalar(0.74), c = ann.focus.getCenter(new V3()).lerp(fin.getCenter(new V3()), 0.6);
        ann.focus.setFromCenterAndSize(c, size).union(fin);
      }
      const camD = this.camDir(i);
      if (which === 'parts') {
        const seen = new Set();
        for (const it of p.items) {
          const o = off.get(it);
          if (!o) continue;
          const from = it.c.clone().add(o);
          ann.guides.push({ a: it.fastener ? headOf(it).add(o) : from, b: it.fastener ? it.c.clone().addScaledVector(it.dir, -it.box.getSize(new V3()).length() * 0.4) : it.c.clone(), bolt: it.fastener });
          const k = partLabel(it.h.userData.name, it.h.userData.id);
          if (!seen.has(k)) {
            seen.add(k);
            const e = p.need.find((x) => x.name === k);
            ann.labels.push({ text: `${k} ×${e.count}`, at: from, kind: it.fastener ? 'bolt' : 'part' });
          }
        }
      } else {
        const named = new Set(), shown = new Set();
        for (const it of p.items) {
          if (!it.fastener) continue;
          if (it.dir.dot(camD) < 0.15) continue;      // 반대편(아래)에서 끼우는 너트는 안 보이므로 표시 안 함
          const hd = headOf(it);
          ann.rings.push({ at: hd, dir: it.dir.clone() });
          const hn = holeName(p, it.c, i);
          if (hn && !named.has(hn.name + hn.pl.it.h.uuid)) {
            named.add(hn.name + hn.pl.it.h.uuid);
            ann.holes.push({ text: hn.name, at: hd });
            shown.add(hn.pl);
          }
        }
        // 구멍 이름을 쓴 판에는 A1 · I13 모서리 표시 (실제 판의 인쇄와 방향 맞추기)
        for (const pl of shown) {
          const m = pl.it.h.matrixWorld, mk = (u, v) => {
            const l = pl.c.clone();
            l.setComponent(pl.long, l.getComponent(pl.long) + u);
            l.setComponent(pl.short, l.getComponent(pl.short) + v);
            l.setComponent(pl.n, l.getComponent(pl.n) + 1);
            return l.applyMatrix4(m);
          };
          ann.corners.push({ text: 'A1', at: mk(G13[0], G9[0]) }, { text: 'I13', at: mk(G13[12], G9[8]) });
        }
      }
      return ann;
    },
    // 원래 자리로 (조립 단계 화면으로 돌아갈 때)
    reset() {
      for (const it of items) { it.h.visible = true; place(it, null); it.moved = false; }
      root.updateMatrixWorld(true);
    },
  };
}

// detailAdapter를 쓰지 않는 로봇(기차 · 타이탄)용: 조립 순서대로 놓인 홀더 목록으로 조립도를 만든다.
// list = [{ h, mi, fastener, dir }] (dir = 끼우는 방향, 월드 좌표 · 없으면 모듈 가운데에서 바깥쪽)
// 홀더가 완성 자세에 있을 때 부른다.
export function manualFromList(root, list, modules, opts = {}) {
  root.updateMatrixWorld(true);
  const all = partBounds(root).getCenter(new V3());
  const mc = modules.map((m, mi) => {
    const its = list.filter((x) => x.mi === mi);
    const c = new V3();
    for (const x of its) c.add(partBounds(x.h).getCenter(new V3()));
    return its.length ? c.multiplyScalar(1 / its.length) : all.clone();
  });
  const items = [], steps = [];
  const q = new THREE.Quaternion();
  for (const x of list) {
    const c = partBounds(x.h).getCenter(new V3());
    x.h.parent.getWorldQuaternion(q).invert();
    let dir = x.dir ? new V3(...(x.dir.isVector3 ? x.dir.toArray() : x.dir)) : null;
    if (!dir || dir.lengthSq() < 1e-6) {
      const v = c.clone().sub(mc[x.mi]);
      dir = v.setY(Math.abs(v.y) * 0.6 + 26);
    }
    dir.normalize();
    const it = { place: x.place, h: x.h, mi: x.mi, c, p0: x.h.position.clone(), q0: x.h.quaternion.clone(), inv: q.clone(), fastener: !!x.fastener, expDir: dir.clone(), come: dir.clone().multiplyScalar(x.fastener ? 24 : 44) };
    items.push(it);
    const last = steps[steps.length - 1];
    if (last && last.mi === x.mi && ((it.fastener && last.fastener) || (!it.fastener && !last.fastener && last.id === x.h.userData.id))) last.items.push(it);
    else steps.push({ mi: x.mi, fastener: it.fastener, id: x.h.userData.id, items: [it] });
  }
  return makeManual({ root, steps, items, modules, ...opts });
}
