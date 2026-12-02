import { buildEngine } from '../src/engine/assemble.js';
import { SHEETS } from '../src/engine/assembly.js';
import { detailAdapter } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'engine', name: '직렬 2기통 OHC 엔진', mods: 5 };

export async function makeAdapter(ctx) {
  const e = await buildEngine(loadPart, ctx.onProgress);
  const keys = Object.keys(SHEETS).filter((k) => e.order[k]);
  const ad = detailAdapter(e.root, keys.map((k) => ({ no: k, name: SHEETS[k], holders: e.order[k] })), {
    frameOpts: { dir: [-0.45, 0.35, -1.25], fit: 1.18, minDist: 20 },
    count: e.count,
    granular: true,
    hasBolts: true,
    guides: true,
    highlight: true,
    rate: 4,
    moduleDir: {
      '01': [0, -45, 0],
      '02': [0, 10, 45],
      '03': [0, -25, -80],
      '04': [0, 15, -120],
      '05': [0, 75, -95],
    },
  });
  ad.engine = e;
  ad.mechSteps = e.mechSteps.map((m) => ({ ...m, step1: ad.stepOfHolder(m.h) }));
  ad.fn = engineFn(e);
  return ad;
}

// 기능 조작: 펼침 = 시동/역회전/슬로우 버튼 · 접힘 = 크랭크 각도(0~720°) & RPM 조절바
function engineFn(e) {
  const v = { run: true, rev: false, slow: false, rpm: 65, deg: 30 };
  const live = { rpm: 0, deg: 30 };
  return {
    title: '',
    items: [
      { type: 'toggles', items: [{ id: 'run', label: '엔진 시동' }, { id: 'rev', label: '역회전' }, { id: 'slow', label: '슬로우' }] },
      { type: 'bar', id: 'rpm', label: '회전수', col: 'ca', min: 15, max: 130, step: 5, fmt: (x) => `${Math.round(x)} rpm` },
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
      const scale = v.slow ? 0.25 : 1;
      const targetRpm = v.run ? v.rpm : 0;
      if (Math.abs(targetRpm - live.rpm) > 0.2) {
        live.rpm += Math.sign(targetRpm - live.rpm) * Math.min(Math.abs(targetRpm - live.rpm), dt * 160);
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
      return [
        ['RPM', live.rpm > 1 ? `${live.rpm.toFixed(0)} rpm` : '정지', live.rpm > 1 ? 'ok' : ''],
        ['#1/#2', st ? `${st.stroke1} / ${st.stroke2}` : '-'],
        ['점화', st?.spark1 ? '⚡#1 RED' : st?.spark2 ? '⚡#2 ORG' : '대기'],
      ];
    },
    busy: () => live.rpm > 1,
    exit() {
      Object.assign(v, { run: false, rev: false, slow: false, rpm: 65, deg: 30 });
      Object.assign(live, { rpm: 0, deg: 30 });
      e.reset();
    },
  };
}
