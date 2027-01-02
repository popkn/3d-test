import { buildSmallCar } from '../assembly/smallCar.js';
import ASSEMBLY, { TRACK } from './assembly.js';

// 아이스크림 트럭 조립 (도면: tools/ice_cream_truck_blueprint.py). 장면은 공용 조립기가 만든다
export const buildIceCreamTruck = (loadPart, onProgress, opts) => buildSmallCar(ASSEMBLY, TRACK, loadPart, onProgress, opts);
