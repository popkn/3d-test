# 쉬운 로봇(난이도 1) 도면 생성기가 함께 쓰는 뒷부분: 조립 차례, 검증표, 도면, BLUEPRINT.md, src/<로봇>/assembly.js
# 생성기가 먼저 정할 것: SHEET_INFO, ORDER(부품 → 정렬 값), WIRING, RULES(추가 줄), NOTES, DESIGN(항목 · 값 줄), MOVES(함수 설명 줄), MOTION(도면 07), META(TRACK에 넣을 값), SUPPORT(받치는 네모: x0, x1, z0, z1)
P.sort(key=ORDER)
P[:] = [q for sh in dict.fromkeys(p['sheet'] for p in P) for q in _with_fasteners([p for p in P if p['sheet'] == sh])]
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
assert all('origin' in p and 'up' in p for p in P), '원점 · 축 방향 누락'
bom = Counter(p['id'] for p in P)
TOTAL_G = sum(p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']] for p in P)
CG = [sum(p['c'][i] * (p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]) for p in P) / TOTAL_G for i in range(3)]
TIP = [math.atan(d / CG[1]) / DEG for d in (CG[0] - SUPPORT[0], SUPPORT[1] - CG[0], CG[2] - SUPPORT[2], SUPPORT[3] - CG[2])]      # 왼 · 오른 · 앞 · 뒤
EXT = [(min(p['c'][a] - p['s'][a] / 2 for p in P), max(p['c'][a] + p['s'][a] / 2 for p in P)) for a in range(3)]
W_, H_, L_ = (e[1] - e[0] for e in EXT)
spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
ELEC = ('battery-case-4aa', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-sound', 'dc-motor-130-rs')
frame_count = sum(1 for p in struct_parts if p['id'] not in ELEC)
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
RULES = [
    ('0장 기본 차체', '메인 프레임 2장을 이음', bom['frame-main-pcb'] == 2),
    ('1.1 CPU', 'CPU 보드 1개', bom['cpu-board-8m'] == 1),
    ('2 모터', f'DC {bom["dc-motor-130-rs"]}개 · 서보 {bom["servo-digital"]}개', bom['dc-motor-130-rs'] >= 2),
    ('2.7 축', '축 75 없음', bom['shaft-75'] == 0),
    ('3.1 5×13 프레임 · 3.2 경첩', f'{bom["frame-5x13-pcb"]}개 · {bom["hinge-3x3"]}개', bom['frame-5x13-pcb'] <= 3 and bom['hinge-3x3'] <= 3),
] + RULES + [
    ('넘어지지 않기', f'무게중심 ({CG[0]:+.0f}, {CG[1]:.0f}, {CG[2]:+.0f}). 왼 {TIP[0]:.0f}°, 오른 {TIP[1]:.0f}°, 앞 {TIP[2]:.0f}°, 뒤 {TIP[3]:.0f}°까지 안 넘어짐', min(TIP) > 20),
    ('무게', f'{TOTAL_G:.0f} g (건전지 4개 포함)', True),
    ('10.8 · 10.9', '3D에 전선 없음. 로봇 부품만', True),
]
STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if grp:
        sp = sheet_parts(grp)
        STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))
OVERALL_NOTES = [f'{ROBOT_NAME} · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개', f'약 {TOTAL_G:.0f} g'] + NOTES

def make_motion():
    sv = Svg(1300, 120 + 24 * max(len(MOTION['rows']), sum(len(b[1]) + 2 for b in MOTION['blocks'])) + 60)
    title_block(sv, '07', '움직임 · 프로그램', MOTION['sub'])
    for k, c in enumerate(MOTION['cols']): sv.text(40 + 170 * k, 120, c, 10, '#1d2230', 700)
    for i, row in enumerate(MOTION['rows']):
        for k, v in enumerate(row): sv.text(40 + 170 * k, 146 + 24 * i, v, 10.4)
    y = 92
    for head, lines in MOTION['blocks']:
        sv.text(760, y, head, 12.2, '#1d2230', 700); y += 23
        for t in lines: sv.text(770, y, t, 10.0); y += 20
        y += 14
    return sv.out()

def make_wiring():
    sv = Svg(1260, 210 + 27 * len(RULES) + 24 * len(WIRING))
    title_block(sv, '08', '포트 배정 · 검증표', f'{TOTAL_G:.0f} g')
    ox, y = 50, 96
    for r, v, ok in RULES:
        sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="25" fill="#f7f9fc" stroke="#d5dde8"/>')
        sv.text(ox + 10, y + 17, ('✔ ' if ok else '✘ ') + r, 10.2, GREEN if ok else RED, 700); sv.text(ox + 300, y + 17, v, 9.8)
        y += 27
    y += 30
    for w in WIRING:
        sv.add(f'<rect x="58" y="{y + 4}" width="58" height="16" rx="3" fill="{YELLOW}"/>')
        sv.text(87, y + 15, w[0], 9.0, '#1d2230', 700, 'middle'); sv.text(160, y + 15, w[1], 10.0, '#1d2230', 700); sv.text(520, y + 15, w[2], 9.6)
        y += 24
    return sv.out()

def make_md(all_items):
    o = []; a = o.append
    gen = f'tools/{RID.replace("-", "_")}_blueprint.py'
    a(f'# {ROBOT_NAME} 설계도면'); a('')
    a(f'난이도 1. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md)를 따릅니다. 다시 만들기: `python3 {gen}` · 검사: `node tools/check-rules.mjs {RID}` · `node tools/check-overlap.mjs {RID} --sweep`'); a('')
    a('## 1. 구조'); a(''); a('단위 mm, x 오른쪽, y 위, 앞 = −z, 원점은 바닥의 로봇 가운데.'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |'); a(f'| 무게 | {TOTAL_G:.0f} g (건전지 4개 포함) |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    for k, v in DESIGN: a(f'| {k} | {v} |')
    a(''); a('## 2. 장면을 움직이는 함수'); a('')
    for m in MOVES: a(f'- {m}')
    a(''); a('## 3. 검증'); a(''); a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 4. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items(): a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 5. 포트'); a(''); a('| 포트 | 부품 | 역할 |'); a('|---|---|---|')
    for w in WIRING: a(f'| {w[0]} | {w[1]} | {w[2]} |')
    a(''); a('## 6. 부품표 (BOM)'); a(''); a('| 부품 id | 이름 | 수량 |'); a('|---|---|---|')
    for pid, n in sorted(bom.items(), key=lambda kv: (kv[0].startswith(('bolt', 'nut')), kv[0])):
        extra = ' (' + ' · '.join(f'{k} mm × {v}' for k, v in sorted(spacers.items())) + ')' if pid == 'support-spacer' else ''
        a(f'| `{pid}` | {NAMES[pid]}{extra} | {n} |')
    a(f'| | **합계** | **{sum(bom.values())}** |'); a('')
    return '\n'.join(o)

os.makedirs(SHEETS, exist_ok=True)
all_items = {}
def _w(path, text): open(path, 'w', encoding='utf-8').write(text)
_w(os.path.join(SHEETS, '00.svg'), make_overall())
for no, (title, grp) in SHEET_INFO.items():
    if grp:
        svg, all_items[no] = make_sheet(no); _w(os.path.join(SHEETS, f'{no}.svg'), svg)
_w(os.path.join(SHEETS, '07.svg'), make_motion()); _w(os.path.join(SHEETS, '08.svg'), make_wiring())
_w(os.path.join(OUT, 'BLUEPRINT.md'), make_md(all_items))

def _r3(v): return [round(float(x), 3) for x in v]
def _pack(p):
    d = {'s': p['sheet'], 'id': p['id'], 'n': p['name'], 'c': _r3(p['c']), 'z': _r3(p['s']), 'o': _r3(p['origin'])}
    if p.get('h'): d['h'] = p['h']
    for k in ('up', 'xdir', 'exp'):
        if p.get(k) is not None: d[k] = [round(float(x), 5) for x in p[k]] if k != 'exp' else _r3(p[k])
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role'):
        if p.get(k) is not None: d[k] = p[k]
    return d
meta = {'version': 1, 'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count, 'massG': round(TOTAL_G), 'cg': [round(v, 1) for v in CG], 'floorY': 0, **META}
os.makedirs(os.path.join(ROOT, 'src', RID), exist_ok=True)
J = lambda v: json.dumps(v, ensure_ascii=False)
_w(os.path.join(ROOT, 'src', RID, 'assembly.js'), f'''// {ROBOT_NAME} 조립 데이터. tools/{RID.replace("-", "_")}_blueprint.py가 자동 생성 (직접 고치지 말 것)
export const SHEETS = {J({k: v[0] for k, v in SHEET_INFO.items() if v[1]})};
export const BOM = {J(dict(bom))};
export const BOM_TOTAL = {sum(bom.values())};
export const SPACERS = {J({str(k): v for k, v in sorted(spacers.items())})};
export const TRACK = {J(meta)};
export default {J([_pack(p) for p in P])};
''')
print(f'{ROBOT_NAME} 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · 무게중심 {[round(v) for v in CG]} · 넘어짐 {[round(v) for v in TIP]}')
print('실패한 항목:', [r for r, _, ok in RULES if not ok])
