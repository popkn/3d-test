import { buildSimple } from '../assembly/simple.js';
import ASSEMBLY, { TRACK } from './assembly.js';

// 바람개비 꽃밭 (도면: tools/pinwheel_garden_blueprint.py). 꽃 셋이 저마다 모터 축에 바로 달려 돈다
const DEG = Math.PI / 180;

export async function buildPinwheelGarden(loadPart, onProgress, opts) {
  const e = await buildSimple(ASSEMBLY, TRACK, loadPart, onProgress, opts);
  let now = [0, 0, 0];
  // 꽃마다 돈 각(°): 가운데 · 왼쪽 · 오른쪽. + = 앞에서 보아 왼쪽(시계 반대)으로
  function setFlowers(c, l, r) {
    now = [c, l, r];
    ['flowerC', 'flowerL', 'flowerR'].forEach((k, i) => e.turn(k, now[i] * DEG));
    e.moved();
  }
  return { ...e, setFlowers, getFlowers: () => [...now], reset() { e.setExplode(0); setFlowers(0, 0, 0); } };
}
