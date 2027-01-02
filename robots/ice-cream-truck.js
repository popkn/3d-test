import { buildIceCreamTruck } from '../src/ice-cream-truck/assemble.js';
import { SHEETS, TRACK } from '../src/ice-cream-truck/assembly.js';
import { smallCarAdapter } from './small-car.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'ice-cream-truck', name: '아이스크림 트럭', mods: 6 };

const SPEED = 120;          // 아이스크림이 도는 빠르기 (°/초)
const RAMP = 200;           // 출발하고 멈출 때 (°/초²)

// 아이스크림: 모터가 세로 축을 돌린다. 한 바퀴 달리는 동안에는 늘 돌고, 멈추면 다시 앞을 본다
function iceCream(e) {
  const v = { ice: false };
  let deg = 0, speed = 0, lap = false;
  return {
    v,
    items: [{ type: 'toggles', items: [{ id: 'ice', label: '아이스크림 돌리기' }] }],
    set(id, x) { v.ice = !!x; },
    lap(on) { lap = on; },
    update(dt) {
      if (v.ice || lap) speed = Math.min(SPEED, speed + RAMP * dt);
      else if (!deg) return false;
      else {                                            // 앞을 보는 자리에 맞춰 천천히 멈춘다
        const left = 360 - deg;
        speed = Math.min(speed, Math.sqrt(2 * RAMP * left) + 3);
        if (left <= speed * dt) { deg = speed = 0; e.setTurn('ice', 0); return true; }
      }
      deg = (deg + speed * dt) % 360;
      e.setTurn('ice', deg);
      return true;
    },
    stats: () => [['아이스크림', `${Math.round(deg)}°`]],
    busy: () => lap || v.ice || deg !== 0,
    reset() { v.ice = lap = false; deg = speed = 0; },
  };
}

export async function makeAdapter(ctx) {
  const e = await buildIceCreamTruck(loadPart, ctx.onProgress, { merge: true });
  return smallCarAdapter(e, {
    TRACK, SHEETS, top: 340, lapName: '동네 한 바퀴', extra: iceCream,
    wiring: [
      { port: '확장', label: '모터 확장 보드 → CPU', match: /^모터 확장 보드 \(/ },
      { port: 'M3', label: '아이스크림 모터 (확장 보드)', match: /^아이스크림 모터 M3/ },
    ],
    test: { turn: 'ice', after: '04', name: '아이스크림 시험: 모터가 아이스크림을 한 바퀴 돌린다', short: '아이스크림 시험', at: (t) => 360 * t },
  });
}
