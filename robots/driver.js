// 바퀴 로봇의 기능 조작 공용: 앞으로 · 뒤로 · 왼쪽 · 오른쪽 · 길 달리기 (상어 · 오리)
// 길을 따로 그리지 않는다. 왼쪽과 오른쪽 바퀴가 굴러간 거리에서 로봇의 자리를 계산하므로 바퀴가 미끄러지지 않는다

const DEG = Math.PI / 180;
const ACCEL = 500;          // 출발하고 멈출 때 (mm/초²)
const WAIT = 3;             // 미리 눌러 둘 수 있는 동작의 수
const HOME = { x: 0, z: 0, yaw: 0 };
export const norm = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// 자리 { x, z, yaw } (yaw: + = 오른쪽)에서 왼쪽 바퀴가 l, 오른쪽 바퀴가 r만큼 굴렀을 때의 새 자리
export function travel(p, l, r, half) {
  const s = (l + r) / 2, a = (l - r) / (2 * half), yaw = p.yaw + a;
  if (Math.abs(a) < 1e-9) return { x: p.x + s * Math.sin(yaw), z: p.z - s * Math.cos(yaw), yaw };
  const R = s / a;          // 도는 동그라미의 반지름
  return { x: p.x + R * (Math.cos(p.yaw) - Math.cos(yaw)), z: p.z + R * (Math.sin(p.yaw) - Math.sin(yaw)), yaw };
}

// half = 좌우 바퀴 사이의 절반, top = 가장 빠를 때(mm/초), step = 한 번에 가는 거리, turn = 한 번에 도는 각(°),
// far · corner = 가운데에서 앞뒤 · 옆으로, 모서리 쪽으로 갈 수 있는 거리, route = 길 [[반지름, 각(°, + = 오른쪽)], ...] (제자리로 돌아와야 함)
export function makeDriver(e, { half, top, step, turn, far, corner, route }) {
  let plan = [], from = HOME, now = HOME, goal = HOME;  // 남은 동작 { l, r, top } · 시작한 자리 · 지금 자리 · 다 마친 자리
  let gone = 0, speed = 0;                              // 더 많이 구르는 바퀴가 굴러간 거리와 빠르기
  let base = [0, 0], rolled = [0, 0], touring = false;

  function add(l, r, v = top / 2, flow = false) {
    if (Math.max(Math.abs(l), Math.abs(r)) < 0.01) return;
    plan.push({ l, r, top: v, flow });                  // flow = 멈추지 않고 다음 동작으로 이어 감
    goal = travel(goal, l, r, half);
  }
  const spin = (a) => add(a * half, -a * half);
  const fits = (d) => { const p = travel(goal, d, d, half); return Math.max(Math.abs(p.x), Math.abs(p.z)) < far && Math.hypot(p.x, p.z) < corner; };
  const free = () => !touring && plan.length < WAIT;
  const can = { fwd: () => free() && fits(step), back: () => free() && fits(-step), left: free, right: free, tour: () => !touring && !plan.length };
  const act = {
    fwd: () => add(step, step),
    back: () => add(-step, -step),
    left: () => spin(-turn * DEG),
    right: () => spin(turn * DEG),
    tour() {
      const d = Math.hypot(goal.x, goal.z);
      if (d > 0.5) {                                    // 가운데로 돌아간다. 적게 도는 쪽으로 돌아서 앞이나 뒤로
        const to = norm(Math.atan2(-goal.x, goal.z) - goal.yaw), rear = Math.abs(to) > Math.PI / 2 + 0.01;
        spin(rear ? norm(to + Math.PI) : to);
        add(rear ? -d : d, rear ? -d : d);
      }
      spin(norm(-goal.yaw));
      route.forEach(([R, deg], i) => {
        const a = Math.abs(deg) * DEG, out = (R + half) * a, inn = (R - half) * a;
        add(deg > 0 ? out : inn, deg > 0 ? inn : out, top * 0.8, i < route.length - 1);
      });
      touring = true;
    },
  };
  function put() {
    e.setWheels(...rolled);
    e.root.position.set(now.x, 0, now.z);
    e.root.rotation.y = -now.yaw;
  }

  return {
    act(id) { if (can[id]?.()) act[id](); },
    // 지금 누를 수 없는 단추를 흐리게
    lights() {
      if (typeof document === 'undefined') return;
      for (const s of document.querySelectorAll('[data-drive]')) {
        const b = s.closest('button'), off = !can[s.dataset.drive]();
        if (!b || b.disabled === off) continue;
        b.disabled = off;
        b.style.opacity = off ? 0.4 : '';
      }
    },
    button: (id, text, extra) => ({ id, label: `<span data-drive="${id}">${text}</span>`, ...extra }),
    // dt초만큼 달린다. 움직였으면 true
    run(dt) {
      const m = plan[0];
      if (!m) return false;
      const long = Math.max(Math.abs(m.l), Math.abs(m.r));
      speed = Math.min(speed + ACCEL * dt, m.top, m.flow ? Infinity : Math.sqrt(2 * ACCEL * (long - gone)) + 4);
      gone = Math.min(long, gone + speed * dt);
      const k = gone / long;
      now = travel(from, m.l * k, m.r * k, half);
      rolled = [base[0] + m.l * k, base[1] + m.r * k];
      if (k === 1) {
        plan.shift();
        base = rolled;
        gone = 0;
        if (!m.flow) speed = 0;
        if (!plan.length) {                             // 계산 오차가 쌓이지 않게 가까운 각으로 맞춘다
          const t = turn * DEG;
          now = touring ? HOME : { x: now.x, z: now.z, yaw: Math.round(norm(now.yaw) / t) * t };
          goal = now;
          touring = false;
        }
        from = now;
      }
      put();
      return true;
    },
    moving: () => plan.length > 0,
    touring: () => touring,
    stats: () => [
      ['왼쪽 바퀴', `${Math.round(rolled[0])} mm`],
      ['오른쪽 바퀴', `${Math.round(rolled[1])} mm`],
      ['자리', `${Math.round(now.x)}, ${Math.round(now.z)}, ${Math.round(now.yaw / DEG)}°`],
    ],
    reset() {
      plan = [];
      from = now = goal = HOME;
      gone = speed = 0;
      base = [0, 0]; rolled = [0, 0];
      touring = false;
      put();
    },
  };
}
