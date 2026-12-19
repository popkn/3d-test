import { buildHammer, EXPLODE, HAMMER } from '../src/hammer/assemble.js';
import { SHEETS, TRACK } from '../src/hammer/assembly.js';
import { detailAdapter } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'hammer', name: '배틀로봇 썬더 해머', mods: 5 };

// 규격 속도: DC 모터 130 rpm (버기 바퀴 Ø80), 서보 60 rpm = 초당 360°
const WHEEL_SPEED = 130 / 60 * Math.PI * 2 * TRACK.wheelR;   // mm/s
const SERVO_SPEED = 360;                                      // °/s

export async function makeAdapter(ctx) {
  const e = await buildHammer(loadPart, ctx.onProgress);
  e.reset();
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.9, 0.7, -1], fit: 1.25, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: EXPLODE,
    // 조립도 마지막 페이지: 전선 연결 (포트 → 부품)
    wiring: [
      { port: 'M1', label: '왼쪽 앞 바퀴 모터', match: /^왼 앞 구동 모터/ },
      { port: 'M1', label: '왼쪽 뒤 바퀴 모터', match: /^왼 뒤 구동 모터/ },
      { port: 'M2', label: '오른쪽 앞 바퀴 모터', match: /^오른 앞 구동 모터/ },
      { port: 'M2', label: '오른쪽 뒤 바퀴 모터', match: /^오른 뒤 구동 모터/ },
      { port: 'OUT1', label: '망치 서보', match: /^망치 서보/ },
      { port: 'UART', label: '블루투스 모듈', match: /^블루투스/ },
      { port: '전원', label: '앞 배터리케이스 → CPU 전원', match: /^앞 배터리/ },
      { port: '전원', label: '뒤 배터리케이스 → CPU 전원', match: /^뒤 배터리/ },
    ],
  });
  ad.fn = hammerFn(e);
  return ad;
}

// 기능 조작: 펼침 = ON/OFF 버튼 · 접힘 = 조절바
// 망치는 서보 속도(초당 360°)로 목표 각도를 따라가고, 바퀴는 제자리에서 130 rpm으로 돈다
function hammerFn(e) {
  const v = { raise: false, wheelsOn: false, angle: HAMMER.rest };
  const live = { angle: HAMMER.rest };
  let demo = null;          // 내려치기 데모: 젖히기 → 때리기 → 기본 자세 순서로 목표를 바꾼다
  let dl = 0, dr = 0;
  const seq = () => [HAMMER.back, HAMMER.strike, HAMMER.rest];
  return {
    title: '',
    items: [
      { type: 'toggles', items: [{ id: 'raise', label: '망치 젖히기' }, { id: 'wheelsOn', label: '바퀴 돌리기' }] },
      { type: 'actions', items: [{ id: 'strike', label: '🔨 내려치기', hot: true }] },
      { type: 'bar', id: 'angle', label: '망치 각도', col: 'ca', min: HAMMER.strike, max: HAMMER.back, step: 1, fmt: (x) => `${Math.round(x)}°` },
    ],
    v,
    set(id, x) {
      if (id === 'strike') {
        demo = { list: seq(), i: 0, hold: 0 };
        return;
      }
      if (id === 'raise') {
        v.raise = !!x;
        v.angle = v.raise ? HAMMER.back : HAMMER.rest;
        demo = null;
        return;
      }
      if (id === 'wheelsOn') {
        v.wheelsOn = !!x;
        return;
      }
      if (id === 'angle') {
        v.angle = x;
        v.raise = x >= HAMMER.back - 0.5;
        demo = null;
      }
    },
    update(dt) {
      let moved = false;
      let target = v.angle;
      if (demo) {
        target = demo.list[demo.i];
        if (Math.abs(live.angle - target) < 0.5) {
          demo.hold += dt;
          if (demo.hold > 0.25) { demo.i++; demo.hold = 0; }
          if (demo.i >= demo.list.length) { demo = null; target = v.angle; }
        }
      }
      const d = target - live.angle;
      if (Math.abs(d) > 0.01) {
        live.angle += Math.sign(d) * Math.min(Math.abs(d), SERVO_SPEED * dt);
        live.angle = e.setHammer(live.angle);
        moved = true;
      }
      if (v.wheelsOn) {
        dl += WHEEL_SPEED * dt;
        dr += WHEEL_SPEED * dt;
        e.setWheels(dl, dr);
        moved = true;
      }
      return moved;
    },
    live,
    stats: () => [
      ['망치', `${live.angle.toFixed(0)}°`],
      ['바퀴', v.wheelsOn ? '130 rpm' : '정지'],
    ],
    busy: () => !!demo || v.wheelsOn,
    exit() {
      Object.assign(v, { raise: false, wheelsOn: false, angle: HAMMER.rest });
      live.angle = HAMMER.rest;
      demo = null;
      dl = dr = 0;
      e.reset();
      e.root.rotation.y = 0;
    },
  };
}
