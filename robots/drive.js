// 네 바퀴(왼쪽 둘 · 오른쪽 둘) 차가 바닥을 달리는 계산. 왼쪽과 오른쪽 바퀴가 굴러간 거리에서 자리를 구하므로 바퀴가 미끄러지지 않는다
const DEG = Math.PI / 180;
const norm = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const HOME = { x: 0, z: 0, yaw: 0 };

// 자리 { x, z, yaw } (yaw: + = 오른쪽)에서 왼쪽 바퀴가 l, 오른쪽 바퀴가 r만큼 굴렀을 때의 새 자리. half = 좌우 바퀴 사이의 절반
export function travel(p, l, r, half) {
  const s = (l + r) / 2, a = (l - r) / (2 * half), yaw = p.yaw + a;
  if (Math.abs(a) < 1e-9) return { x: p.x + s * Math.sin(yaw), z: p.z - s * Math.cos(yaw), yaw };
  const R = s / a;
  return { x: p.x + R * (Math.cos(p.yaw) - Math.cos(yaw)), z: p.z + R * (Math.sin(p.yaw) - Math.sin(yaw)), yaw };
}

// 동작을 차례로 쌓아 두고 하나씩 달린다. e = { root, setWheels(왼, 오른) }, top = 빠르기(mm/초), accel = 출발하고 멈출 때(mm/초²)
export function makeDriver(e, { half, top, accel = 500, snap = 45 }) {
  let plan = [], from = HOME, now = HOME, goal = HOME, gone = 0, speed = 0, base = [0, 0], rolled = [0, 0];
  const place = () => { e.root.position.set(now.x, 0, now.z); e.root.rotation.y = -now.yaw; };
  const d = {
    add(l, r) {
      if (Math.max(Math.abs(l), Math.abs(r)) < 0.01) return;
      plan.push([l, r]);
      goal = travel(goal, l, r, half);
    },
    straight: (s) => d.add(s, s),
    turn: (deg) => d.add(half * deg * DEG, -half * deg * DEG),
    // 처음 자리로 돌아와 앞을 본다
    home() {
      const far = Math.hypot(goal.x, goal.z);
      if (far > 0.5) { d.turn(norm(Math.atan2(-goal.x, goal.z) - goal.yaw) / DEG); d.straight(far); }
      d.turn(norm(-goal.yaw) / DEG);
    },
    after: (s) => travel(goal, s, s, half),           // 남은 동작을 마치고 s만큼 더 가면 설 자리
    get left() { return plan.length; },
    get at() { return now; },
    get rolled() { return rolled; },
    update(dt) {
      const m = plan[0];
      if (!m) return false;
      const far = Math.max(Math.abs(m[0]), Math.abs(m[1]));
      speed = Math.min(speed + accel * dt, top, Math.sqrt(2 * accel * (far - gone)) + 4);
      gone = Math.min(far, gone + speed * dt);
      const k = gone / far;
      now = travel(from, m[0] * k, m[1] * k, half);
      rolled = [base[0] + m[0] * k, base[1] + m[1] * k];
      if (k === 1) {
        plan.shift();
        base = rolled;
        gone = speed = 0;
        if (!plan.length) {                            // 계산 오차가 쌓이지 않게 가까운 각과 처음 자리로 맞춘다
          const near = Math.hypot(now.x, now.z) < 0.5;
          goal = now = { x: near ? 0 : now.x, z: near ? 0 : now.z, yaw: Math.round(norm(now.yaw) / (snap * DEG)) * snap * DEG };
        }
        from = now;
      }
      e.setWheels(...rolled);
      place();
      return true;
    },
    reset() {
      plan = [];
      from = now = goal = HOME;
      gone = speed = 0;
      base = [0, 0]; rolled = [0, 0];
      place();
    },
  };
  return d;
}
