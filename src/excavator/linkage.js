// 굴착기 로봇의 계산 (순수 함수 — three.js 없음, node에서도 import 할 수 있다)
// - 팔: 팔 서보 축(pivot)을 받침점으로 YZ 평면에서 돈다. 팔 좌표 s = 축에서 팔 끝 쪽, t = 팔에 직각 위쪽.
//   θ = 0° 앞 수평(앞 = −Z), + = 끝이 올라감 (세계 X축 +회전)
//     y = py + s·sinθ + t·cosθ,  z = pz − (s·cosθ − t·sinθ)
// - 버킷: 각 β는 절대각 (0° = 바닥 수평, + = 앞 끝이 들림 = 담는 쪽). 서보 각 rel = β − θ
// - 지레 실험: 팔 판을 팔 축 쪽으로 expShift만큼 옮겨 꽂아 팔 길이가 125 → 105 mm
// - 궤도: 경로 위 거리 d → 축 중심 · 바깥 법선 · 진행 접선 (배틀로봇과 같은 식)
// - 기본 치수는 TRACK.arm / TRACK.bucket 값으로 덮어쓴다

const DEG = Math.PI / 180;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

export const ARM_DEFAULTS = {
  pivot: [21, 107.1, -30],   // 팔 서보 축
  restDeg: 0, minDeg: -22, maxDeg: 45,
  expMinDeg: -5,             // 짧은 팔은 더 내리면 버킷이 차체 앞에 닿는다
  expShift: 20,
};

export const BUCKET_DEFAULTS = {
  s: 125,                    // 버킷 축의 팔 좌표 (t = 0)
  restDeg: 0, maxRel: 90,
  // [팔 θ, rel 최소]: 팔이 낮으면 버킷이 땅에 닿는다. 사이는 직선, 바깥은 끝값
  minRel: [[-22, 20], [-20, 15], [-15, -5], [-10, -25], [-5, -70], [0, -75], [45, -75]],
};

// 앱의 기능 순서. theta = 팔 각, beta = 버킷 절대각 (서보 각 rel = beta − theta)
export const SCENES = {
  퍼담기: { theta: -22, beta: -2 },
  담아올리기: { theta: 45, beta: 60 },
  쏟기: { theta: 0, beta: -75 },
};

// 팔 θ에서 버킷 서보 각(rel)의 아래 한계
export function minRel(theta, bucket = BUCKET_DEFAULTS) {
  const T = bucket.minRel;
  if (theta <= T[0][0]) return T[0][1];
  for (let i = 1; i < T.length; i++) {
    const [x1, y1] = T[i];
    if (theta <= x1) {
      const [x0, y0] = T[i - 1];
      return y0 + (y1 - y0) * (theta - x0) / (x1 - x0);
    }
  }
  return T[T.length - 1][1];
}

// 팔 각을 움직임 범위 안으로 (실험 모드는 아래 한계가 다르다)
export function clampArm(theta, exp = false, arm = ARM_DEFAULTS) {
  return clamp(theta, exp ? arm.expMinDeg : arm.minDeg, arm.maxDeg);
}

// 버킷 서보 각을 팔 θ에서 되는 범위 안으로
export function clampRel(rel, theta, bucket = BUCKET_DEFAULTS) {
  return clamp(rel, minRel(theta, bucket), bucket.maxRel);
}

// 팔 좌표 (s, t) → 세계 [x, y, z]. s는 보통 상태 값이고, 실험 모드면 expShift만큼 축 쪽이 된다
export function armPoint(s, t, theta, exp = false, arm = ARM_DEFAULTS) {
  const [px, py, pz] = arm.pivot;
  const c = Math.cos(theta * DEG), n = Math.sin(theta * DEG);
  const u = exp ? s - arm.expShift : s;
  return [px, py + u * n + t * c, pz - (u * c - t * n)];
}

// 버킷 축(버킷이 도는 점)의 세계 위치. 축은 세계 X와 나란하다
export function bucketAxis(theta, exp = false, arm = ARM_DEFAULTS, bucket = BUCKET_DEFAULTS) {
  return armPoint(bucket.s, 0, theta, exp, arm);
}

// 궤도 한 바퀴 길이 (track = { zf, zr, r })
export function trackLength({ zf, zr, r }) {
  return 2 * (zr - zf) + 2 * Math.PI * r;
}

// 궤도 경로 위 거리 d → (축 중심 za/ya, 외향 법선 ny/nz, 진행 접선 ty/tz)
// d = 0은 (zf, 아래), 아래쪽을 따라 zr로 간 뒤 위로 돌아온다 (도면 생성기와 같음)
export function trackFrame(d, track) {
  const { zf, zr, yc, r } = track;
  const s = zr - zf, len = trackLength(track);
  d = ((d % len) + len) % len;
  if (d < s) return { za: zf + d, ya: yc, ny: -1, nz: 0, ty: 0, tz: 1 };
  if (d < s + Math.PI * r) {
    const th = (d - s) / r;
    return { za: zr, ya: yc, ny: -Math.cos(th), nz: Math.sin(th), ty: Math.sin(th), tz: Math.cos(th) };
  }
  if (d < 2 * s + Math.PI * r) return { za: zr - (d - s - Math.PI * r), ya: yc, ny: 1, nz: 0, ty: 0, tz: -1 };
  const th = (d - 2 * s - Math.PI * r) / r;
  return { za: zf, ya: yc, ny: Math.cos(th), nz: -Math.sin(th), ty: -Math.sin(th), tz: -Math.cos(th) };
}
