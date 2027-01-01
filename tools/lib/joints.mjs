// 관절 검사(check-overlap.mjs --joints): 묶음 사이를 잇는 핀, 같은 묶음 안에서 볼트 하나로만 이어진 덩어리, 모터 · 서보 축의 방향을 적는다. 브라우저 안에서 돈다.
export const PROBE = async ({ cfg }) => {
  const THREE = await import('three'); const D = await import(cfg.data), M = await import(cfg.mod);
  const conn = (await import('/src/catalog/connectors.js')).default;
  const e = await M[cfg.fn]((id) => import(`/src/catalog/parts/${id}/model.js`), cfg.arg);
  const A = [...D.default.filter((a) => a.tp === undefined), ...(D.EXPERIMENT || []).map((x) => ({ ...x, X: 1 }))];
  const V = (a) => new THREE.Vector3(...a);
  const per = {}, L = []; let ex = 0;
  for (const a of A) { let h; if (a.X) h = e.extra?.[ex++]; else { per[a.s] ??= 0; do h = e.order[a.s][per[a.s]++]; while (h?.userData.id === 'caterpillar-link'); } if (!h) { L.push('no holder ' + a.n); continue; } a.h = h; if (h.userData.name !== a.n) L.push('MISMATCH ' + a.n); }
  e.reset(); if (cfg.exp) { e.setExperiment(true); } e.root.updateMatrixWorld(true);
  const P = A.filter((a) => a.h), G = (a) => a.group || '-';
  for (const a of P) { a.inv = a.h.matrixWorld.clone().invert(); const p = new THREE.Vector3().setFromMatrixPosition(a.h.matrixWorld); if (0 && a.o && p.distanceTo(V(a.o)) > 0.05 && !a.swap && !a.X) L.push(`rest≠data ${a.n} ${p.distanceTo(V(a.o)).toFixed(2)}`); }
  for (const a of P) { a.vis = a.h.visible; const m = a.h.matrixWorld, up0 = V(a.up || [0, 1, 0]);
    if (a.o) { const q = new THREE.Quaternion().setFromRotationMatrix(m); if (a.xdir) a.wx = new THREE.Vector3(1, 0, 0).applyQuaternion(q); a.wu = new THREE.Vector3(0, 1, 0).applyQuaternion(q); const o0 = V(a.o), wo = new THREE.Vector3().setFromMatrixPosition(m);
      const X0 = a.xdir ? V(a.xdir) : null; const d = V(a.c).sub(o0); a.wo = wo; a.wc = wo.clone().addScaledVector(a.wu, d.dot(up0)); if (X0) { const Z0 = new THREE.Vector3().crossVectors(X0, up0), wz = new THREE.Vector3().crossVectors(a.wx, a.wu); a.wc.addScaledVector(a.wx, d.dot(X0)).addScaledVector(wz, d.dot(Z0)); } } }
  const FID = /^(bolt|nut|cap-nut|support-spacer|s-hook)/;
  const pins = P.filter((a) => a.vis && FID.test(a.id)), solids = P.filter((a) => a.vis && !FID.test(a.id));
  for (const a of pins) {
    a.ax = a.wu ? a.wu.clone() : a.up ? V(a.up).normalize() : new THREE.Vector3(...[0, 1, 2].map((i) => +(i === (a.axis ?? 1))));
    const cc = a.wc || V(a.c); let lo, hi;
    if (a.id === 'support-spacer') { const b = a.wo.clone(); lo = 0; hi = a.length + 6; a.p0 = b; }
    else { a.p0 = cc; const len = a.id === 's-hook-35' ? 8 : a.id.startsWith('nut') ? 2.4 : a.id === 'cap-nut-m3' ? 5 : a.id === 'bolt-m3x6' ? 7.5 : 11.5; lo = -len / 2; hi = len / 2; }
    a.lo = lo; a.hi = hi;
  }
  for (const s of solids) {
    const def = conn[s.id]; s.H = [];
    if (!def || !s.o) { if (s.group) L.push('no conn ' + s.id); continue; }
    const u = s.wu, x = s.wx || new THREE.Vector3(1, 0, 0).applyQuaternion(s.h.getWorldQuaternion(new THREE.Quaternion())), z = new THREE.Vector3().crossVectors(x, u), off = def.off || [0, 0, 0];
    for (const c of def.c) { let [px, py, pz] = c.p.map((v, i) => v - off[i]); const ca = c.a || [0, 1, 0];
      s.H.push({ p: s.wo.clone().addScaledVector(x, px).addScaledVector(u, py).addScaledVector(z, pz), n: new THREE.Vector3().addScaledVector(x, ca[0]).addScaledVector(u, ca[1]).addScaledVector(z, ca[2]), t: c.t, th: def.thick || 1.6 }); }
  }
  // pin–solid and pin–pin contacts
  const E = [];
  for (const b of pins) {
    for (const s of solids) for (const h of s.H) {
      if (h.t === 'SERVO' || Math.abs(h.n.dot(b.ax)) < 0.95) continue;
      const d = h.p.clone().sub(b.p0), t = d.dot(b.ax), r = d.addScaledVector(b.ax, -t).length();
      if (r < 1.7 && t > b.lo - 2 && t < b.hi + 2) E.push({ a: b, b: s, h, r });
    }
    for (const c of pins) if (c !== b && P.indexOf(c) > P.indexOf(b) && Math.abs(c.ax.dot(b.ax)) > 0.98) {
      const f = (x, k) => x.p0.clone().addScaledVector(x.ax, x[k]); const o = f(c, 'lo').sub(b.p0), t1 = o.dot(b.ax), r = o.clone().addScaledVector(b.ax, -t1).length(), t2 = f(c, 'hi').sub(b.p0).dot(b.ax);
      if (r < 0.8 && Math.max(t1, t2) > b.lo - 0.4 && Math.min(t1, t2) < b.hi + 0.4) E.push({ a: b, b: c, r });
    }
  }
  // stacks = connected pins; hyperedge
  const par = new Map(P.map((p) => [p, p])); const find = (x) => { while (par.get(x) !== x) x = par.get(x); return x; };
  for (const q of E) if (!q.h) par.set(find(q.a), find(q.b));
  const stacks = new Map(); for (const b of pins) { const k = find(b); (stacks.get(k) || stacks.set(k, { pins: [], sol: new Map() }).get(k)).pins.push(b); }
  for (const q of E) if (q.h) stacks.get(find(q.a)).sol.set(q.b, q.h);
  const J = [];
  for (const s of stacks.values()) { const gs = new Set([...s.pins, ...s.sol.keys()].map(G)); if (gs.size > 1) J.push(s); }
  L.push('JOINTS'); 
  J.forEach((s, i) => { s.i = i; const m = {}; for (const x of [...s.pins, ...s.sol.keys()]) (m[G(x)] ??= []).push(x.id.replace('frame-', '') + (x.length ? x.length : '')); L.push(` ${i} @${s.pins[0].p0.toArray().map((v) => v.toFixed(0))} ` + Object.entries(m).map(([k, v]) => `${k}{${v.join(',')}}`).join(' | ')); });
  // rigidity in groups: clusters need ≥2 distinct axes (or 1 = swivel)
  const byG = {}; for (const s of solids) (byG[G(s)] ??= []).push(s);
  for (const [g, list] of Object.entries(byG)) {
    const cl = new Map(list.map((s) => [s, s])); const f = (x) => { while (cl.get(x) !== x) x = cl.get(x); return x; };
    let ch = true; const links = [...stacks.values()].map((s) => ({ s, m: [...s.sol.keys()].filter((x) => G(x) === g) })).filter((l) => l.m.length > 1 && l.s.pins.some((p) => G(p) === g && p.id !== 's-hook-35'));
    while (ch) { ch = false; const cnt = new Map(); for (const l of links) { const c = [...new Set(l.m.map(f))]; for (let i = 0; i < c.length; i++) for (let j = i + 1; j < c.length; j++) { const k = [P.indexOf(c[i]), P.indexOf(c[j])].sort((x, y) => x - y).join(); const v = cnt.get(k) || cnt.set(k, { c: [c[i], c[j]], pts: [] }).get(k); const p = l.s.pins[0].p0, ax = l.s.pins[0].ax; if (!v.pts.some((q) => { const d = p.clone().sub(q.p); return d.addScaledVector(q.ax, -d.dot(q.ax)).length() < 1; })) v.pts.push({ p, ax }); } } for (const v of cnt.values()) if (v.pts.length > 1 && f(v.c[0]) !== f(v.c[1])) { cl.set(f(v.c[0]), f(v.c[1])); ch = true; break; } }
    const cs = {}; for (const s of list) (cs[P.indexOf(f(s))] ??= []).push(s); const v = Object.values(cs).sort((a, b) => b.length - a.length);
    if (v.length > 1 && g !== '-') L.push(`LOOSE ${g}: ${v.length} clusters, main ${v[0].length}; rest: ` + v.slice(1, 14).map((c) => `[${c.map((x) => x.n + '/' + x.id).slice(0, 3).join(' + ')}${c.length > 3 ? '…' + c.length : ''}]`).join(' '));
  }
  // whole-robot disconnected parts (any contact incl. hinge)
  { const q = new Map(solids.map((s) => [s, s])); const f = (x) => { while (q.get(x) !== x) x = q.get(x); return x; };
    for (const s of stacks.values()) { const k = [...s.sol.keys()]; for (const x of k) q.set(f(x), f(k[0])); }
    const m = {}; for (const s of solids) (m[P.indexOf(f(s))] ??= []).push(s); const v = Object.values(m).sort((a, b) => b.length - a.length);
    L.push('ISLANDS main ' + v[0].length + ': ' + v.slice(1).map((c) => c.map((x) => x.n + '/' + G(x)).slice(0, 4).join('+') + (c.length > 4 ? '…' + c.length : '')).join(' ; ')); }
  // hubs
  const HUB = /^wheel-(guide-|50-|80-|set-)/, hubs = [];
  for (const m of P.filter((a) => /^(servo-digital|dc-motor)/.test(a.id))) {
    const top = m.wo.clone().addScaledVector(m.wx, -10).addScaledVector(m.wu, 37); let n = null;
    for (const h of P.filter((a) => HUB.test(a.id))) { const d = top.distanceTo(h.wc || V(h.c)); if (!n || d < n.d) n = { d, h }; }
    const sp = []; m.h.traverse((o) => { if (o.userData?.spin?.isObject3D) sp.push(o.userData.spin); });
    hubs.push({ m, h: n.h, sp }); L.push(`DRIVE ${m.n} → ${n.h.n} grp ${G(n.h)} d=${n.d.toFixed(1)} motorGrp ${G(m)} spins ${sp.length}`);
    for (const s of sp) s.userData._q0 = s.getWorldQuaternion(new THREE.Quaternion());
    n.h._q0 = n.h.h.getWorldQuaternion(new THREE.Quaternion());
  }
  if (cfg.exp) return L.join('\n');
  const poses = new Function('e', 'D', cfg.poses)(e, D); const worst = new Map(), mv = {}, hubw = new Map();
  L.push('poses ' + poses.length);
  for (const p of poses) {
    p.set(); e.root.updateMatrixWorld(true);
    const T = (a) => a.h.matrixWorld.clone().multiply(a.inv);
    for (const s of J) {
      const all = [...s.pins, ...s.sol.keys()].filter((x) => x.h.visible); if (all.length < 2) continue;
      const ref = s.pins.find((x) => x.h.visible && x.id === 's-hook-35') || s.pins.find((x) => x.h.visible); if (!ref) continue;
      const Tr = T(ref), c0 = ref.p0.clone().applyMatrix4(Tr), ax = ref.ax.clone().transformDirection(Tr);
      for (const x of all) { const p0 = s.sol.get(x)?.p || x.p0; const d = p0.clone().applyMatrix4(T(x)).sub(c0); const al = d.dot(ax), al0 = p0.clone().sub(ref.p0).dot(ref.ax); const r = Math.max(d.addScaledVector(ax, -al).length(), Math.abs(al - al0));
        const k = `J${s.i} ${ref.n} ↔ ${x.n}`; if (r > (worst.get(k)?.r ?? 1.2)) worst.set(k, { r, l: p.label }); }
    }
    for (const b of hubs) { const q = b.h.h.getWorldQuaternion(new THREE.Quaternion()).multiply(b.h._q0.clone().invert()); const near = Math.min(...b.sp.map((s) => { const r = s.getWorldQuaternion(new THREE.Quaternion()).multiply(s.userData._q0.clone().invert()); return r.angleTo(q) * 57.3; })); if (near > (hubw.get(b.m.n)?.r ?? 1)) hubw.set(b.m.n, { r: near, l: p.label }); }
  }
  e.reset();
  for (const [k, v] of worst) L.push(`!! OFF ${k}: ${v.r.toFixed(1)} mm @ ${v.l}`);
  for (const [k, v] of hubw) L.push(`!! HUB ${k}: ${v.r.toFixed(0)}° @ ${v.l}`);
  return L.join('\n');
};
