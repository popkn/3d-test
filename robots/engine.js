import { buildEngine } from '../src/engine/assemble.js';
import { SHEETS } from '../src/engine/assembly.js';
import { detailAdapter } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'engine', name: 'V6 6기통 400RPM 엔진', mods: 5 };

export async function makeAdapter(ctx) {
  const e = await buildEngine(loadPart, ctx.onProgress);
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.85, 0.55, -1.15], fit: 1.16, minDist: 25 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: {
      '01': [0, -55, 0],
      '02': [0, -10, 45],
      '03': [0, -15, -75],
      '04': [0, 35, -105],
      '05': [0, 85, 0],
    },
  });
  ad.engine = e;
  ad.mechSteps = e.mechSteps.map((m) => ({ ...m, step1: ad.stepOfHolder(m.h) }));
  ad.fn = engineFn(e);
  return ad;
}

// 기능 조작: 시동/역회전/슬로우(1/6배속 피스톤 파동 관찰) + 30~400 RPM 레드라인 & 0~720° 크랭크각
function engineFn(e) {
  const v = { run: true, rev: false, slow: false, rpm: 320, deg: 30 };
  const live = { rpm: 0, deg: 30 };
  return {
    title: '',
    items: [
      { type: 'toggles', items: [{ id: 'run', label: 'V6 시동' }, { id: 'rev', label: '역회전' }, { id: 'slow', label: '슬로우(1/6)' }] },
      { type: 'bar', id: 'rpm', label: '회전수', col: 'ca', min: 30, max: 400, step: 10, fmt: (x) => `${Math.round(x)} rpm` },
      { type: 'bar', id: 'deg', label: '크랭크각', col: 'cb', min: 0, max: 720, step: 1, fmt: (x) => `${Math.round(x)}°` },
    ],
    v,
    live,
    set(id, x) {
      if (id === 'deg') {
        v.run = false;
        v.deg = Number(x);
        live.deg = v.deg;
        live.rpm = 0;
        e.setCrankDeg(live.deg, false);
        return;
      }
      v[id] = x;
    },
    update(dt) {
      const scale = v.slow ? (1 / 6) : 1;
      const targetRpm = v.run ? v.rpm : 0;
      if (Math.abs(targetRpm - live.rpm) > 0.2) {
        live.rpm += Math.sign(targetRpm - live.rpm) * Math.min(Math.abs(targetRpm - live.rpm), dt * 420);
      }
      if (live.rpm > 0.3) {
        const dir = v.rev ? -1 : 1;
        live.deg = ((live.deg + dir * live.rpm * 6 * dt * scale) % 720 + 720) % 720;
        v.deg = live.deg;
        e.setCrankDeg(live.deg, true);
        return true;
      }
      return false;
    },
    stats() {
      const st = e.getState();
      const effRpm = v.slow ? live.rpm / 6 : live.rpm;
      return [
        ['RPM', live.rpm > 1 ? `${live.rpm.toFixed(0)} rpm${v.slow ? ' (1/6)' : ''}` : '정지', live.rpm > 1 ? 'ok' : ''],
        ['점화순서', st?.firingIdx ? `⚡#${st.firingIdx} 폭발` : '1-2-3-4-5-6'],
        ['#1/#2/#3', st ? `${st.cyls[0].stroke}·${st.cyls[1].stroke}·${st.cyls[2].stroke}` : '-'],
      ];
    },
    busy: () => live.rpm > 1,
    exit() {
      Object.assign(v, { run: false, rev: false, slow: false, rpm: 320, deg: 30 });
      Object.assign(live, { rpm: 0, deg: 30 });
      e.reset();
    },
  };
}
