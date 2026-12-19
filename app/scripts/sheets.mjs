// 조립도(도면 SVG)를 parts 브랜치에서 가져와 robots/sheets/<로봇 id>/ 에 넣고 robots/sheets/index.json을 만든다.
// 사용법 (저장소 안에서): git fetch origin parts && node app/scripts/sheets.mjs
// 앱은 로봇을 열면 이 목록의 도면을 "조립도" 화면에 보여 준다 (앱 안 기본본 → GitHub main 순서로 찾음).
import { execSync } from 'node:child_process';
import { mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { resolve, dirname, basename } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const out = resolve(root, 'robots/sheets');
const REF = process.env.PARTS_REF || 'origin/parts';
// 앱 로봇 id → parts 브랜치 폴더 · 쓸 도면 (없으면 폴더 전체)
const MAP = {
  eagle: { dir: 'eagle' },
  bot: { dir: 'battlebot' },
  train: { dir: 'train' },
  bigbot: { dir: 'bigbot' },
  gatling: { dir: 'gatling' },
  scorpion: { dir: 'scorpion' },
  mechlab: { dir: 'mechlab', pick: (f) => /^(00|00s|\d\d|s\d\d)\.svg$/.test(f) },
  motorlab: { dir: 'mechlab', pick: (f) => /^(00w|w\d\d)\.svg$/.test(f) },
  dualservo: { dir: 'dualservo' },
  engine: { dir: 'engine' },
};
const git = (c) => execSync(`git ${c}`, { cwd: root, maxBuffer: 64 << 20 }).toString();
const unxml = (t) => t.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&amp;/g, '&');
// 도면 제목: 위 띠의 두 번째 글자 (예: "전체 조립도")
const titleOf = (svg) => {
  const t = [...svg.matchAll(/<text[^>]*>([^<]+)<\/text>/g)].map((m) => unxml(m[1]).trim());
  const bar = t.find((x) => x.includes('|'));
  if (bar) return bar.split('|').pop().trim().replace(/\s*\(.*$/, '');      // "ROBO-V6 400R | 전체 조립도 (…)" 꼴
  return t.slice(1, 4).find((x) => x.length > 2) || t.find((x) => x.length > 2) || '';
};

rmSync(out, { recursive: true, force: true });
const index = { ref: REF, commit: git(`rev-parse ${REF}`).trim().slice(0, 10), robots: {} };
for (const [id, { dir, pick }] of Object.entries(MAP)) {
  const files = git(`ls-tree --full-tree --name-only ${REF} ${dir}/sheets/`).split('\n').filter(Boolean).map((p) => basename(p)).filter((f) => f.endsWith('.svg') && (!pick || pick(f))).sort((a, b) => {
    const k = (f) => { const n = f.replace(/^sheet_/, ''); return [/^00/.test(n) ? 0 : /^\d/.test(n) ? 1 : 2, n]; };   // 전체도(00…) → 번호만 → 글자 붙은 번호
    const [ga, na] = k(a), [gb, nb] = k(b);
    return ga - gb || na.localeCompare(nb, 'en', { numeric: true });
  });
  mkdirSync(resolve(out, id), { recursive: true });
  index.robots[id] = files.map((f) => {
    const svg = git(`show ${REF}:${dir}/sheets/${f}`);
    writeFileSync(resolve(out, id, f), svg);
    return { file: f, title: titleOf(svg) };
  });
  console.log(id, index.robots[id].length);
}
writeFileSync(resolve(out, 'index.json'), JSON.stringify(index, null, 1) + '\n');
