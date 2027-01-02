import { buildSmallCar } from '../assembly/smallCar.js';
import ASSEMBLY, { TRACK } from './assembly.js';

// 몬스터 버기카 조립 (도면: tools/buggy_monster_blueprint.py). 장면은 공용 조립기가 만든다
export const buildBuggyMonster = (loadPart, onProgress, opts) => buildSmallCar(ASSEMBLY, TRACK, loadPart, onProgress, opts);
