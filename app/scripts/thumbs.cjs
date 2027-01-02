// 첫 화면 카드에 쓰는 완성 로봇 사진(robots/thumbs/<id>.jpg)을 앱 화면에서 직접 찍어 만든다.
// 사용법: node scripts/prepare.mjs && node scripts/thumbs.cjs   (Playwright + Chromium 필요)
// 로봇을 새로 올리거나 모양이 바뀌면 다시 찍어서 같이 올린다.
const { chromium } = require('playwright');
const http = require('node:http'), fs = require('node:fs'), path = require('node:path');

const root = path.resolve(__dirname, '..'), www = path.join(root, 'www'), out = path.join(root, 'robots/thumbs');
const only = process.argv.slice(2);
// 완성 상태 그대로는 무슨 로봇인지 잘 안 보이는 로봇: 기능 조작에서 버튼을 눌러 자세를 잡고 찍는다
// press = 누를 버튼 (없으면 기능 조작의 첫 자세 그대로), barMax = 끝까지 올릴 조절바 (keys를 주면 그 칸 수만큼만), wait = 움직임이 끝날 때까지(ms)
// near = 전체를 넣지 않고 기능 조작의 구도 그대로 찍을 때 카메라 거리의 배수 (계단처럼 로봇보다 큰 것이 딸린 로봇)
const POSE = {
  owl: { wait: 2500 },
  lighthouse: { press: '세 번 깜빡이기', wait: 9000 },
  'street-sweeper': { wait: 2500 },
  'engine-v6': { wait: 2500 },
  'formula-car': { press: ['앞 날개', '옆 날개', '뒤 날개'], wait: 3500 },
  'engine-v2': { wait: 2500 },
  'easy-formula-car': { wait: 2500 },
  'toy-chainsaw': { wait: 2500 },
  'hero-mask': { wait: 2500 },
  'robot-glove': { press: '잡기', wait: 4000 },
  elephant: { press: '코 말기', wait: 8000 },
  penguin: { barMax: 'wings', wait: 3000 },
  crocodile: { wait: 1000 },
  excavator: { press: '들어 올리기', wait: 5000 },
  'long-neck-dino': { barMax: 'neck', wait: 5000 },
  'fire-truck': { press: '중간 35°', wait: 6000 },
  'scissor-lift': { press: '발판 올리기', wait: 6000 },
  crab: { press: '집게 벌리기', wait: 3000 },
  drawbridge: { press: '다리 올리기', wait: 7000 },
  peacock: { barMax: 'tail', wait: 6000 },
  'gripper-carrier': { barMax: 'grip', wait: 6000 },
  chameleon: { barMax: 'push', wait: 6000 },
  'stair-climber': { barMax: 'step', keys: 40, wait: 15000, near: 0.52 },
  'robot-hand': { barMax: 's2', wait: 5000 },
};
// 카메라 방향: 완성 로봇은 모두 앞쪽(-z)이 사진에서 대각선 왼쪽을 보게 찍는다 (SU 요청 2026-12-22). 높이는 로봇마다 정해 둔 값을 그대로 쓴다.
// 메커니즘(fnOnly)과 처음부터 왼쪽을 보는 기차는 원래 방향 그대로 찍는다.
const FACE_LEFT = [-0.8, -1], KEEP_DIR = ['train'];
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg' };
const server = http.createServer((q, s) => {
  let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html';
  fs.readFile(path.join(www, p), (e, d) => { if (e) { s.writeHead(404); s.end(); } else { s.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' }); s.end(d); } });
}).listen(0);

(async () => {
  const url = `http://localhost:${server.address().port}/`;
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1200, height: 900 }, deviceScaleFactor: 1 });
  await p.route(/raw\.githubusercontent|fonts\.g/, (r) => r.abort());
  await p.goto(url);
  await p.waitForSelector('.card');
  // 첫 화면은 갈래(완성 로봇 · 메커니즘 연구)마다 카드가 따로 나오므로 목록은 index.json에서 읽는다
  const list = JSON.parse(fs.readFileSync(path.join(www, 'robots/index.json'), 'utf8')).robots, all = list.map((r) => r.id);
  const faceLeft = (id) => !KEEP_DIR.includes(id) && !list.find((r) => r.id === id).fnOnly;
  const ids = all.filter((id) => !only.length || only.includes(id));
  for (const id of ids) {
    await p.goto(url + '#' + id);
    await p.waitForFunction(() => document.querySelector('#loading').hidden && window.__mode, null, { timeout: 120000 });
    await p.waitForTimeout(800);
    // 조립 단계가 있으면 완성 상태(마지막 단계), 없으면 기능 조작 화면 그대로
    const pose = POSE[id];
    if (pose) {
      for (const t of [pose.press || []].flat()) await p.getByRole('button', { name: t, exact: true }).click();      // 여러 개면 차례로 누름
      if (pose.barMax) {
        // 조절바는 화살표 키로 한 칸씩 움직인다 (끝에서는 더 올라가지 않음)
        await p.evaluate(({ id, keys }) => {
          const bar = document.querySelector(`[data-bar="${id}"]`);
          for (let i = 0; i < keys; i++) bar.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
        }, { id: pose.barMax, keys: pose.keys || 200 });
      }
      await p.waitForTimeout(pose.wait);
    } else if (await p.isVisible('#modeSw [data-to="asm"]')) {
      await p.click('#modeSw [data-to="asm"]');
      await p.waitForTimeout(300);
      await p.evaluate(() => { const s = window.__state; s.play = false; s.goal = null; s.T = 1e9; });
      await p.click('#last');
      await p.waitForTimeout(1500);
    }
    await p.addStyleTag({ content: '.hud,.ttlbar,.trc,.topsw,.now,.drop,.toast,.tip,.loading,.sheets{display:none!important}' });
    // 로봇이 화면 밖으로 나가지 않게 카메라를 뒤로 뺀 뒤, 로봇 둘레만 잘라 4:3으로 맞춘다
    await p.evaluate(({ face, far }) => {
      const v = window.__getView(), t = v.controls.target;
      if (face) {
        const d = v.camera.position.clone().sub(t), k = Math.hypot(d.x, d.z) / Math.hypot(...face);
        v.camera.position.set(t.x + face[0] * k, v.camera.position.y, t.z + face[1] * k);
      }
      v.camera.position.sub(t).multiplyScalar(far).add(t);
      v.camera.far *= 2; v.camera.updateProjectionMatrix();
      v.controls.maxDistance *= 3; v.controls.update();
      v.renderer.shadowMap.needsUpdate = true;
      v.renderer.render(v.scene, v.camera);
    }, { face: faceLeft(id) ? FACE_LEFT : null, far: pose?.near || 1.7 });
    await p.waitForTimeout(1200);
    const png = (await p.screenshot({ type: 'png' })).toString('base64');
    const jpg = await p.evaluate(async ({ src, near }) => {
      const img = new Image(); img.src = 'data:image/png;base64,' + src; await img.decode();
      const W = img.width, H = img.height, c = document.createElement('canvas'); c.width = W; c.height = H;
      const g = c.getContext('2d'); g.drawImage(img, 0, 0);
      const d = g.getImageData(0, 0, W, H).data, bg = [0xef, 0xed, 0xe9];
      let x0 = W, y0 = H, x1 = 0, y1 = 0;
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        const k = (y * W + x) * 4;
        if (Math.abs(d[k] - bg[0]) + Math.abs(d[k + 1] - bg[1]) + Math.abs(d[k + 2] - bg[2]) > 60) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
      }
      if (near) { x0 = y0 = 0; x1 = W / 1.16; y1 = H / 1.16; }
      let w = (x1 - x0) * 1.16, h = (y1 - y0) * 1.16;
      if (w / h > 4 / 3) h = w * 3 / 4; else w = h * 4 / 3;
      const cx = near ? W / 2 : (x0 + x1) / 2, cy = near ? H / 2 : (y0 + y1) / 2;
      const o = document.createElement('canvas'); o.width = 480; o.height = 360;
      const og = o.getContext('2d'); og.fillStyle = '#efede9'; og.fillRect(0, 0, 480, 360);
      og.drawImage(c, cx - w / 2, cy - h / 2, w, h, 0, 0, 480, 360);
      if (near) for (const [x, y] of [[90, 0], [0, 270]]) {      // 사진 끝에서 잘린 곳(왼쪽과 아래)은 배경으로 흐려지게
        const f = x ? og.createLinearGradient(0, 0, x, 0) : og.createLinearGradient(0, 360, 0, y);
        f.addColorStop(0, '#efede9'); f.addColorStop(1, 'rgba(239,237,233,0)');
        og.fillStyle = f; og.fillRect(0, 0, 480, 360);
      }
      return o.toDataURL('image/jpeg', 0.84).split(',')[1];
    }, { src: png, near: !!pose?.near });
    fs.writeFileSync(path.join(out, id + '.jpg'), Buffer.from(jpg, 'base64'));
    console.log('찍음', id);
    await p.reload();
  }
  await b.close();
  server.close();
})().catch((e) => { console.error(e); process.exit(1); });
