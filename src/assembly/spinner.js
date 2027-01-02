// 모터 하나가 돌리는 묶음의 각도 계산: 천천히 빨라지고 천천히 멈춘다 (앱의 기능 조작용)
// max = 모터가 가장 빠를 때 1초에 도는 바퀴 수, ramp = 멈춤에서 가장 빠를 때까지 걸리는 시간 (초)
export function createSpinner({ max = 130 / 60, ramp = 1 } = {}) {
  const top = max * 360, acc = top / ramp;
  let deg = 0, speed = 0, goal = null;
  return {
    get deg() { return deg; },
    get speed() { return speed / 360; },
    get busy() { return goal !== null; },
    // 지금 자리에서 d도만큼 돌고 멈춘다 (pct = 가장 빠를 때의 %)
    go(d, pct = 30) { goal = { left: d, top: top * pct / 100 }; },
    halt() { goal = null; },
    reset() { deg = speed = 0; goal = null; },
    // pct = 계속 도는 빠르기 (%, − = 반대쪽). go 중에는 쓰지 않는다. 움직였으면 true
    step(dt, pct) {
      let want = top * pct / 100;
      if (goal) want = Math.sign(goal.left) * Math.min(goal.top, Math.sqrt(2 * acc * Math.abs(goal.left)) + 2);
      const s = acc * dt;
      speed = Math.abs(want - speed) <= s ? want : speed + Math.sign(want - speed) * s;
      if (!goal && !speed) return false;
      let d = speed * dt;
      if (goal) {
        if (Math.abs(d) >= Math.abs(goal.left) && d * goal.left >= 0) { d = goal.left; goal = null; speed = 0; } else goal.left -= d;
      }
      deg += d;
      return true;
    },
  };
}
