// 상자를 두 길로 나누는 분류 컨베이어의 때와 자리. 거리는 서보 축에서 잰 mm, 값은 assembly.js의 TRACK.sort (도면 생성기가 만듦)

/** 바퀴 두 개의 틈이 gap일 때 상자를 무는 앞뒤 반 길이 */
const reach = (gap, T) => Math.sqrt(T.wheelR ** 2 - (T.wheelR - (T.box[1] - gap) / 2) ** 2);

/** 바퀴가 1분에 rpm번 돌 때 상자의 빠르기 (mm/초) */
export const boxSpeed = (rpm, T) => (T.wheelR * rpm * 2 * Math.PI) / 60;

/** 입구 바퀴가 상자를 문 순간부터의 때 (초). both = 출구 바퀴도 묾, free = 입구를 빠져나감, done = 출구도 빠져나감 */
export function passTimes(rpm, T) {
  const v = boxSpeed(rpm, T), a = reach(T.gapIn, T), b = reach(T.gapOut, T), out = Math.hypot(T.outAt[0], T.outAt[1] / 2);
  return { both: (out - b + a) / v, free: (T.box[0] + 2 * a) / v, done: (out + b + T.box[0] + a) / v };
}

/** 다시 굴린 뒤 wait초에 판을 되돌리면 어떻게 되나: 'turn' 상자가 함께 돎 · 'jam' 걸림 · 'ok' 잘 나감 */
export function result(wait, rpm, T) {
  const t = passTimes(rpm, T);
  return wait < t.both ? 'turn' : wait < t.free ? 'jam' : 'ok';
}

/** 입구 바퀴가 상자를 문 순간 상자 가운데의 자리 (서보 축에서, 뒤가 -) */
export const gripStart = (T) => -(T.box[0] / 2 + reach(T.gapIn, T));
