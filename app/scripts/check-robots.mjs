// 배포 전 로봇 검사: 폰에 나가기 전에 로봇 파일이 모두 정상인지 확인한다.
//  1) robots/index.json 의 각 항목: 파일이 있는지, version(sha1 앞 10자리) · size(글자 수)가 실제 파일과 맞는지
//  2) www/(prepare.mjs 결과)를 띄워 크롬에서 로봇을 하나씩 열어 보고, 오류 없이 화면에 나오는지
// 하나라도 실패하면 종료 코드 1 → GitHub Actions에서 배포(APK · 로봇 업데이트)를 막는다.
// 사용법: node scripts/prepare.mjs && node scripts/check-robots.mjs [로봇id ...]
import { readFileSync, existsSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { resolve, dirname, extname, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const robotsDir = resolve(root, 'robots');
const www = resolve(root, 'www');
const only = process.argv.slice(2);
const fails = [];
const fail = (id, why) => { fails.push(`${id}: ${why}`); console.log(`  ✗ ${id} — ${why}`); };

// ── 1) index.json 검사 ──
const index = JSON.parse(readFileSync(resolve(robotsDir, 'index.json'), 'utf8'));
if (!Array.isArray(index.robots) || !index.robots.length) throw new Error('index.json에 robots 목록이 없음');
const ids = new Set();
console.log('index.json 검사');
for (const r of index.robots) {
  if (ids.has(r.id)) fail(r.id, 'id가 겹침');
  ids.add(r.id);
  const f = resolve(robotsDir, r.file || '');
  if (!r.file || !existsSync(f)) { fail(r.id, `파일 없음 (${r.file})`); continue; }
  const code = readFileSync(f, 'utf8');
  const ver = createHash('sha1').update(code).digest('hex').slice(0, 10);
  if (r.version !== ver) fail(r.id, `version 불일치 (index ${r.version} · 실제 ${ver})`);
  if (r.level !== undefined && ![1, 2, 3, 4, 5, 6].includes(r.level)) fail(r.id, `level은 1 ~ 6여야 함 (지금 ${r.level})`);
  if (r.kind !== undefined && r.kind !== 'battle') fail(r.id, `kind는 "battle"만 가능 (지금 ${r.kind})`);
  if (['bot', 'hammer', 'bigbot', 'gatling', 'scorpion'].includes(r.id) && r.kind !== 'battle') fail(r.id, '배틀봇 갈래 표시(kind: "battle")가 빠짐');
  if (r.size !== code.length) fail(r.id, `size 불일치 (index ${r.size} · 실제 ${code.length})`);
}
if (!fails.length) console.log(`  ✓ ${index.robots.length}개 항목 일치`);

// ── 2) 크롬에서 실제로 열어 보기 ──
if (!existsSync(resolve(www, 'index.html'))) throw new Error('www/ 가 없음: 먼저 node scripts/prepare.mjs');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.png': 'image/png' };
const server = createServer((req, res) => {
  const p = normalize(decodeURIComponent(req.url.split('?')[0])).replace(/^(\.\.[/\\])+/, '');
  const f = resolve(www, '.' + (p === '/' ? '/index.html' : p));
  if (!f.startsWith(www) || !existsSync(f) || statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': TYPES[extname(f)] || 'application/octet-stream' });
  res.end(readFileSync(f));
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const base = `http://127.0.0.1:${server.address().port}/`;

const { chromium } = createRequire(import.meta.url)('playwright');
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const list = index.robots.filter((r) => !only.length || only.includes(r.id));
console.log(`로봇 열기 검사 (${list.length}개)`);
try {
  for (const r of list) {
    const t0 = Date.now();
    const ctx = await browser.newContext({ viewport: { width: 412, height: 915 } });
    // GitHub 쪽 자동 업데이트를 막아, 이번 커밋의 로봇 파일만 검사한다
    await ctx.route(/raw\.githubusercontent\.com|api\.github\.com/, (route) => route.abort());
    const page = await ctx.newPage();
    const errs = [];
    page.on('pageerror', (e) => errs.push(String(e.message || e).split('\n')[0]));
    page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource|ERR_FAILED|로봇 업데이트 확인 실패/.test(m.text())) errs.push(m.text().split('\n')[0]); });
    try {
      await page.goto(base + 'index.html#' + r.id, { waitUntil: 'load' });
      // 열림 = 조립 화면이 보이고 로딩 표시가 사라짐. 실패하면 앱이 목록 화면으로 돌아간다.
      await page.waitForFunction(() => {
        const v = document.querySelector('#viewer'), h = document.querySelector('#home'), l = document.querySelector('#loading');
        return (h && !h.hidden) || (v && !v.hidden && l && l.hidden && document.querySelector('#viewer canvas'));
      }, null, { timeout: 90000 });
      await page.waitForTimeout(1500); // 첫 동작(조립 재생 · 기능 화면)에서 나는 오류까지 잡기
      const ok = await page.evaluate(() => !document.querySelector('#viewer').hidden && document.querySelector('#home').hidden);
      if (!ok) fail(r.id, '열지 못하고 목록으로 돌아감');
      else if (errs.length) fail(r.id, `오류: ${errs.slice(0, 3).join(' | ')}`);
      else console.log(`  ✓ ${r.id} (${r.name}) ${((Date.now() - t0) / 1000).toFixed(1)}초`);
    } catch (e) {
      fail(r.id, `시간 초과 또는 오류: ${String(e.message || e).split('\n')[0]}${errs.length ? ' | ' + errs[0] : ''}`);
    } finally {
      await ctx.close();
    }
  }
} finally {
  await browser.close();
  server.close();
}

if (fails.length) {
  console.log(`\n실패 ${fails.length}건 — 배포하지 않습니다.\n- ${fails.join('\n- ')}`);
  process.exit(1);
}
console.log('\n모든 로봇 통과');
