import * as THREE from 'three';
import { buildMechLab, SERVO_PART_IDS } from '../src/mechlab/assemble.js';
import { GUIDES, TIERS_BY_GUIDE, MECH_BY_CODE } from '../src/mechlab/catalog.js';
import { principleText } from '../src/mechlab/principle.js';
import { partBounds } from './lib.js';
import { loadPart } from 'virtual:parts';

export const meta = { id: 'mechlab', name: '서보 메커니즘', mods: 5, fnOnly: true };

export async function makeAdapter(ctx) {
  const lab = await buildMechLab(loadPart, ctx.onProgress, {
    filter: (sp) => sp.robot === 'servo',
    partIds: SERVO_PART_IDS,
    initialCode: 'M01',
  });
  lab.setPrinciple(true);
  lab.root.updateMatrixWorld(true);
  const full = partBounds(lab.rigs.M01.root);

  const state = {
    guide: 'servo',
    tier: '1',
    code: 'M01',
    deg: MECH_BY_CODE.M01.rest,
    auto: true,
    slow: false,
    why: true,   // 원리 보기 (색 · 번호 · 화살표)
  };

  const frameFor = (code) => {
    const sp = MECH_BY_CODE[code];
    if (state.why) return lab.rigs[code].principle.frame();   // 원리 보기: 움직이는 부분을 크게
    const box = partBounds(lab.rigs[code].root);
    const dir = sp.rig === 'H' ? [0.15, 1.35, 0.95] : sp.rig === 'V_WEDGE' ? [1.05, 0.55, -0.7] : [0.35, 0.35, -1.25];
    return { box, opts: { dir, fit: 1.25, minDist: 20 } };
  };

  const ad = {
    root: lab.root,
    N: 1,
    rate: 1,
    hasBolts: false,
    fnOnly: true,
    frameOpts: frameFor('M01').opts,
    full: frameFor('M01').box,
    count: lab.count,
    mods: TIERS_BY_GUIDE.servo.map((t) => ({ no: `★${t.tier}`, name: t.title, short: t.label })),
    pose() {},
    setExplode() {},
    setHidden() {},
    stepName: () => '서보 메커니즘 전용 (서보 가이드 15종 · 휠 가이드 15종)',
    stepShort: () => '서보 메커니즘',
    modOfStep: () => 0,
    focus: () => full.getCenter(new THREE.Vector3()),
  };

  let phase = 0;

  const tiersNow = () => TIERS_BY_GUIDE[state.guide] || TIERS_BY_GUIDE.servo;

  const selectCode = (code) => {
    state.code = code;
    const sp = lab.select(code);
    state.deg = sp.rest;
    phase = 0;
    if (ctx?.view) {
      const f = frameFor(code);
      ctx.view.frame(f.box, f.opts);
    }
  };

  const buildItems = () => {
    const tiers = tiersNow();
    const tierObj = tiers.find((t) => String(t.tier) === state.tier) || tiers[0];
    const sp = MECH_BY_CODE[state.code];
    return [
      { type: 'seg', id: 'guide', label: '가이드', wide: true, options: GUIDES.map((g) => [g.id, g.label]) },
      { type: 'seg', id: 'tier', label: '난이도', wide: true, options: tiers.map((t) => [String(t.tier), t.label]) },
      { type: 'seg', id: 'code', label: '코드', wide: true, options: tierObj.codes.map((c) => [c, MECH_BY_CODE[c].short]) },
      ...(state.why ? [{ type: 'note', text: principleText(MECH_BY_CODE[state.code]) }] : []),
      { type: 'toggles', items: [{ id: 'auto', label: '자동 왕복' }, { id: 'slow', label: '슬로우' }, { id: 'why', label: '원리 보기' }] },
      { type: 'bar', id: 'deg', label: '서보 각도', min: sp.range[0], max: sp.range[1], step: 1, fmt: (x) => `${Math.round(x)}°` },
    ];
  };

  const fn = {
    get title() {
      const sp = MECH_BY_CODE[state.code];
      return `${sp.code} · ${sp.name}`;
    },
    get items() {
      return buildItems();
    },
    v: state,
    live: state,
    set(id, val) {
      if (id === 'guide') {
        if (state.guide === val) return;
        state.guide = val;
        state.tier = '1';
        selectCode(tiersNow()[0].codes[0]);
        return 'rebuild';
      }
      if (id === 'tier') {
        state.tier = String(val);
        const tierObj = tiersNow().find((t) => String(t.tier) === state.tier) || tiersNow()[0];
        selectCode(tierObj.codes[0]);
        return 'rebuild';
      }
      if (id === 'code') {
        selectCode(val);
        return 'rebuild';
      }
      if (id === 'deg') {
        state.auto = false;
        const dir = Number(val) < state.deg ? -1 : 1;
        state.deg = Number(val);
        lab.setAngle(state.deg, dir);
        return;
      }
      state[id] = val;
      if (id === 'why') {
        lab.setPrinciple(!!val);
        if (ctx?.view) {
          const f = frameFor(state.code);
          ctx.view.frame(f.box, f.opts);
        }
        return 'rebuild';
      }
    },
    update(dt) {
      if (!state.auto) return false;
      const sp = MECH_BY_CODE[state.code];
      const [lo, hi] = sp.range;
      phase += dt * (state.slow ? 0.55 : 1.75);
      state.deg = lo + (0.5 - 0.5 * Math.cos(phase)) * (hi - lo);
      lab.setAngle(state.deg, Math.sin(phase) < 0 ? -1 : 1);
      return true;
    },
    stats() {
      const { spec, deg, res } = lab.getActive();
      return [
        ['코드', `${spec.code} (★${spec.tier})`],
        ['S후크', `${spec.hooks}개`],
        ['서보', `${deg.toFixed(0)}°`],
        [res?.statLabel || '출력', res?.statVal || '-'],
        ['오차', `${(res?.err ?? 0).toFixed(3)} mm`, 'ok'],
      ];
    },
    busy: () => state.auto,
    exit() {
      state.guide = 'servo';
      state.tier = '1';
      state.auto = true;
      state.slow = false;
      selectCode('M01');
    },
  };

  ad.fn = fn;
  return ad;
}
