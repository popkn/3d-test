// 종이비행기 발사대의 팔과 고무줄 계산. 도면 생성기(tools/easy_plane_launcher_blueprint.py)와 3D 장면이 함께 쓴다 (치수는 여기 한 곳에만 있음).
// 자리 (f, h) (mm). f = 앞(비행기가 나가는 쪽), h = 바닥판 윗면에서 위로, s = 로봇의 왼쪽. 세계 좌표는 [−s, h + LIFT, −f]
const DEG = Math.PI / 180;

export const LIFT = 5 + 1.6;                                     // 뒤 발 5, 바닥판
export const FEET = { back: -145, front: 135, up: 50 };          // 발의 앞뒤 자리, 앞발이 더 높은 만큼
export const TILT = Math.atan2(FEET.up, FEET.front - FEET.back) / DEG;   // 로봇 전체가 위를 보는 각 (약 10°)
// 팔: 축의 높이, 손가락 끝, 센서를 누르는 가로 기둥까지. edge = 고무줄이 걸리는 뒷모서리, 안쪽부터 [축에서 끝까지, 팔의 가운데 줄에서 뒤로, 옆으로]: 팔, 묶음판, 손가락 너트, 손가락
export const ARM = { h: 80.6, tip: 73, tail: 40, edge: [[64, 4, 20.1], [65.6, 4, 19], [68, 2.9, 7.4], [73, 1.5, 6]] };
export const DECK = 138.2;                                      // 판의 윗면
// 고무줄: 가운데의 높이, 굵기의 반, 기둥의 옆 자리, 세기 셋의 기둥 자리 [앞]
export const BAND = { h: 139, r: 0.75, side: 45, posts: [5, 15, 25] };
// 팔이 돈 각 t (°): 0 = 아래에서 쉼, 180 = 곧게 위, 커지는 쪽이 도는 쪽(위쪽이 앞에서 뒤로 감). 한 바퀴(360) = 한 발
export const WAIT = 212.5;                                      // 접촉 센서가 눌려 멈추고 기다리는 자리
const norm = (t) => 180 - (((t % 360) + 360) % 360);            // 팔의 각: 위 = 0, 앞 = +

/** 팔의 각 a에서 높이 BAND.h의 고무줄이 걸리는 자리 { f, s }. 팔이 뒤로 숙을수록 팔 끝 쪽으로 미끄러져 손가락에 이르고, 손가락 끝을 벗어나면 null */
function edge(a) {
  const c = Math.cos(a * DEG), n = Math.sin(a * DEG), y = BAND.h - ARM.h;
  for (const [end, q, s] of ARM.edge) { const w = q + BAND.r, r = (y - w * n) / c; if (r <= end) return { f: r * n - w * c, s }; }
  return null;
}
// 고무줄이 손가락에서 벗어나는 자리
export const RELEASE = (() => { let t = 190; while (edge(180 - t)) t += 0.1; return Math.round(t * 10) / 10; })();

/** 팔이 돈 각 t, 고무줄 기둥의 자리 post → 고무줄 가운데의 앞뒤 자리 f, 팔에 걸린 폭의 반 s, held = 팔이 당기는 중 */
export function band(t, post) {
  const a = norm(t), e = Math.abs(a) < 50 ? edge(a) : null;
  return e && e.f < post ? { ...e, held: true } : { f: post, s: 0, held: false };
}

// 조립 자세: 팔이 곧게 위, 고무줄 기둥은 가운데 구멍
export const REST = { arm: 180, band: 1 };
/** 모든 묶음: 이름 → { axis, p: 세계 좌표, a }. arm = 팔이 돈 각 t (°), band = 고무줄 기둥의 구멍 0 약하게 ~ 2 세게 */
export function poses(s = {}) {
  const q = { ...REST, ...s };
  return {
    arm: { axis: 'x', p: [0, ARM.h + LIFT, 0], a: q.arm - 180 },
    post: { axis: 'x', p: [0, LIFT, -(BAND.posts[0] + 10 * q.band)], a: 0 },
  };
}
