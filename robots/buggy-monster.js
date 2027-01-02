import { buildBuggyMonster } from '../src/buggy-monster/assemble.js';
import { SHEETS, TRACK } from '../src/buggy-monster/assembly.js';
import { smallCarAdapter } from './small-car.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'buggy-monster', name: '몬스터 버기카', mods: 6 };

const OPEN = TRACK.jawMax;  // 다 벌린 입 (°)
const SNAP = 110;           // 입이 움직이는 빠르기 (°/초)
const CHOMP = 1.1;          // 달리는 동안 한 번 벌렸다 다무는 시간 (초)

// 입: 서보가 정한 각까지 돌고 멈춘다. 한 바퀴 달리는 동안에는 쉬지 않고 냠냠거린다
function mouth(e) {
  const v = { jaw: false };
  let deg = 0, chomp = -1;
  return {
    v,
    items: [{ type: 'toggles', items: [{ id: 'jaw', label: '입 벌리기' }] }],
    set(id, x) { v.jaw = !!x; },
    lap(on) { chomp = on ? 0 : -1; },
    update(dt) {
      let to = v.jaw ? OPEN : 0;
      if (chomp >= 0) { chomp += dt; to = chomp % CHOMP < CHOMP / 2 ? OPEN : 0; }
      if (deg === to) return false;
      deg += Math.sign(to - deg) * Math.min(Math.abs(to - deg), SNAP * dt);
      e.setTurn('jaw', deg);
      return true;
    },
    stats: () => [['입', `${Math.round(deg)}°`]],
    busy: () => chomp >= 0 || deg !== (v.jaw ? OPEN : 0),
    reset() { v.jaw = false; deg = 0; chomp = -1; },
  };
}

export async function makeAdapter(ctx) {
  const e = await buildBuggyMonster(loadPart, ctx.onProgress, { merge: true });
  return smallCarAdapter(e, {
    TRACK, SHEETS, top: 400, lapName: '냠냠 한 바퀴', extra: mouth,
    wiring: [{ port: 'OUT1', label: '입 서보모터', match: /^입 서보 OUT1/ }],
    test: { turn: 'jaw', after: '03', name: '입 시험: 서보모터가 아래턱을 벌렸다가 다시 다문다', short: '입 시험', at: (t, wave) => OPEN * wave(t) },
  });
}
