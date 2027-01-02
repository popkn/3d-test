# 부엉이 설계도면 생성기 (ASSEMBLY_RULES.md)
# 1단계 설계서: /mnt/project-files/owl/1단계_구조설계.md
# 사용법: python3 tools/owl_blueprint.py → owl/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/owl/assembly.js
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROBOT_ID, ROBOT_NAME = 'owl', '부엉이 로봇'
exec(open(os.path.join(ROOT, 'tools', 'blueprint_kit.py'), encoding='utf-8').read())

# ── 기준 치수
S1, S2, S3, S4, S5 = '01', '02', '03', '04', '05'
BOT = 13.1; TOP = BOT + T                                   # 바닥판 (발 = 볼트 머리 1.5 + 깃 1.6 + 서포트 10)
W = 59.0; WC = TOP + 39; SB = TOP + 78; ST = SB + T         # 벽의 안쪽 면까지, 벽의 가운데 높이, 어깨판의 밑면 · 윗면
NZ = -10.0                                                  # 머리가 도는 축의 z
SV = SB - 26.4; DF = SV + 45; HF = DF + 5; FT = HF + T      # 서보의 밑면, 휠가이드의 윗면, 머리 바닥의 밑면 · 윗면
FZ, BZ, HC = -24.0, 54.0, 15.0                              # 머리 바닥의 앞끝 · 뒤끝 · 가운데 z
MC = FT + 39; EY, EX = MC - 10, 50.0                        # 눈 모터의 가운데 높이, 눈의 높이와 x
MB = FZ + 26.4; EZ = MB - 50.5                              # 눈 모터의 뒷면 z, 눈 바퀴의 가운데 z
PIVOTS['head'] = [0, DF, NZ]
# ═══════════════════════════════════════════════════════════════════════
# ── 01 바닥과 발
# ═══════════════════════════════════════════════════════════════════════
for e, nm in ((-1, '앞'), (1, '뒤')):
    panel(S1, 'frame-main-pcb', f'바닥판 {nm} (메인 PCB 8×12)', (0, BOT, 40 * e), RT, UP, exp=(0, 0, 20 * e))
    for sx, sd in SIDES:
        for x in (35, 45):
            add_spacer(S1, (x * sx, BOT, 65 * e), DN, 10, f'{nm}발 {sd} 기둥', nut_face=(x * sx, TOP, 65 * e), exp=(0, -14, 14 * e))
            fasten_bolt(S1, (x * sx, 1.5, 65 * e), DN, T, f'{nm}발 {sd} 체결', nut=False)
        panel(S1, 'battle-u', f'{nm}발 {sd} (배틀무기 U)', (40 * sx, 1.5, (65 + 15.5) * e), RT if e < 0 else LT, UP, WHITE, exp=(0, -26, 24 * e), note='부채꼴 발')
for sx, sd in SIDES:
    panel(S1, 'frame-option-pcb', f'바닥 이음 {sd} (옵션 PCB 2×4)', (50 * sx, TOP, 0), BK, UP, exp=(0, 14, 0), note='두 바닥판에 걸쳐 잇는 판')
    for z in (-15, 15): fasten_bolt(S1, (45 * sx, TOP + T, z), UP, 2 * T, f'바닥 이음 {sd} 체결')
add(S1, 'battery-case-4aa', '건전지 (배터리케이스 AA 4개)', (0, TOP + 9.4, 0), (58, 18.8, 79.6), BLACK, note='몸통 바닥 가운데', origin=(0, TOP, 0), xdir=BK, up=UP, exp=(0, 30, 0), h='귀 구멍 4곳을 바닥판에 볼트 3×10 + 너트')
for x in (-15, 15):
    for z in (-35, 35): fasten_bolt(S1, (x, TOP + 2.5, z), UP, T + 2.5, '건전지 체결', bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 02 몸통
# ═══════════════════════════════════════════════════════════════════════
for e, nm, d in ((-1, '가슴', FR), (1, '등', BK)):
    panel(S2, 'frame-main-pcb', f'{nm}판 (메인 PCB 8×12)', (0, WC, W * e), RT, d, exp=(0, 0, 40 * e))
    for x in (-25, 25): corner(S2, f'{nm}판 밑 꺾쇠', (x, TOP, W * e), neg(d), UP, [F], [N], exp=(0, 14, 0))
    for x in (-25, 25) if e < 0 else (0,): corner(S2, f'{nm}판 위 꺾쇠', (x, SB, W * e), neg(d), DN, [F], [N], exp=(0, 14, 0))     # 가슴은 가운데에 깃털 기둥이 있어 둘로 나눔
for sx, sd in SIDES:
    u = (float(sx), 0, 0)
    panel(S2, 'frame-main-pcb', f'옆판 {sd} (메인 PCB 8×12)', (W * sx, WC, 0), BK, u, exp=(40 * sx, 0, 0))
    corner(S2, f'옆판 {sd} 밑 꺾쇠', (W * sx, TOP, 35), neg(u), UP, [F], [N], exp=(0, 14, 0))
    for z in (-35, 35): corner(S2, f'옆판 {sd} 위 꺾쇠', (W * sx, SB, z), neg(u), DN, [F], [N], exp=(0, 14, 0))
    for z, pid, k in ((-15 * sx, 'battle-i', 'I'), (15 * sx, 'battle-j', 'J')):
        o = ((W + T) * sx, WC - 5, z)
        panel(S2, pid, f'날개 {sd} (배틀무기 {k})', o, DN, u, WHITE, exp=(60 * sx, 0, 0), note='흰 날개깃')
        for y in (WC - 25, WC + 25): fasten_bolt(S2, ((W + 2 * T) * sx, y, z), u, 2 * T, f'날개 {sd} 체결')
for x, lift, nm in ((-40, 0, '왼'), (40, 0, '오른'), (0, 5, '가운데')):
    y = WC + (25 if lift else 0); z = -W - T - lift
    panel(S2, 'battle-u', f'가슴깃 {nm} (배틀무기 U)', (x, y - 15.5, z), RT, FR, WHITE, exp=(0, 0, -50 - 4 * lift), note='부채꼴 깃털')
    for dx in (-5, 5):
        if lift: add_spacer(S2, (x + dx, y, -W - T), FR, lift, f'가슴깃 {nm} 기둥', nut_face=(x + dx, y, -W), exp=(0, 0, -40))
        fasten_bolt(S2, (x + dx, y, z - T), FR, T if lift else 2 * T, f'가슴깃 {nm} 체결', nut=not lift)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 전기 부품
# ═══════════════════════════════════════════════════════════════════════
CX, CY, CB = 17.5, WC + 2.5, W + T + 5                      # CPU의 가운데 x · y, 밑면 z
for x, y in ((CX + 37.5, CY + 22.5), (CX + 37.5, CY - 27.5), (CX - 32.5, CY - 27.5)):
    add_spacer(S3, (x, y, W + T), BK, 5, 'CPU 받침', nut_face=(x, y, W), exp=(0, 0, 30))
    fasten_bolt(S3, (x, y, CB + T), BK, T, 'CPU 체결', nut=False)
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (CX, CY, CB + 6.75), (81, 61, 13.5), GREEN, note='등에 달아 전선을 꽂기 쉬움', origin=(CX, CY, CB), xdir=RT, up=BK, exp=(0, 0, 50), h='받침 셋 위에 얹고 볼트')
add(S3, 'bt-module', '블루투스 (블루투스 모듈)', (-44, WC, W + T + 4.75), (28, 48, 9.5), BLUE, note='등', origin=(-44, WC, W + T), xdir=UP, up=BK, exp=(0, 0, 50), use='조종: 스마트폰 블루투스로 머리와 눈 조작', h='구멍 2곳에 볼트 + 너트')
for y in (WC - 15, WC + 15): fasten_bolt(S3, (-55, y, W + 2 * T + 2), BK, 2 * T + 2, '블루투스 체결', bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 04 어깨와 목
# ═══════════════════════════════════════════════════════════════════════
for e, nm in ((-1, '앞'), (1, '뒤')):
    panel(S4, 'frame-5x13-pcb', f'어깨판 {nm} (5×13 PCB)', (0, SB, 40 * e), RT, UP, exp=(0, 20, 0), note='서보의 귀를 물고 몸통을 덮음')
    for x in (-5, 5): fasten_bolt(S4, (x, ST, 25 * e), UP, T + 2.4, '목 서보 체결')
add(S4, 'servo-digital', '목 서보 OUT1 (서보모터)', (0, SV + 16.5, 0), (20, 33, 40), BLACK, 'servo', '어깨판 밑에 매달림. 두 판 사이로 축이 나옴', origin=(0, SV, 0), shaft=(0, SV + 38, NZ), up=UP, xdir=BK, exp=(0, -30, 0), h='귀 구멍 4곳을 어깨판에 볼트 3×6 + 너트')
add(S4, 'wheel-guide-30-servo', '목 허브 (휠가이드 서보)', (0, DF - 4, NZ), (30, 8, 30), WHITE, 'disc', '서보 축에 끼움', axis=1, origin=(0, DF - .3, NZ), xdir=RT, up=DN, exp=(0, 24, 0), group='head', h='서보 축에 끼우고 가운데 볼트 2.6×10')
fasten_tapping(S4, (0, DF, NZ), UP, '목 축 고정', group='head')
for z in (-10, 10): add_spacer(S4, (0, DF, NZ + z), UP, 5, '목 기둥', nut_face=(0, DF - 2.4, NZ + z), exp=(0, 30, 0), group='head')
# ═══════════════════════════════════════════════════════════════════════
# ── 05 머리와 눈
# ═══════════════════════════════════════════════════════════════════════
n0 = len(P)
panel(S5, 'frame-main-pcb', '머리 바닥 (메인 PCB 8×12)', (0, HF, HC), RT, UP, exp=(0, 26, 0))
for z in (-10, 10): fasten_bolt(S5, (0, FT, NZ + z), UP, T, '머리 바닥 체결', nut=False)
for y, nm in ((MC - 30, '밑'), (MC + 30, '위')): panel(S5, 'frame-m16-pcb', f'눈 받침 {nm} (중16 PCB)', (0, y, FZ), RT, FR, exp=(0, 0, -20), note='두 눈 모터의 귀를 함께 받침')
for x in (-25, 25):
    corner(S5, '눈 받침 밑 꺾쇠', (x, FT, FZ), BK, UP, [F], [N], exp=(0, 14, 0))
    corner(S5, '눈 받침 위 꺾쇠', (x, FT + 78, FZ), BK, DN, [F], [N], exp=(0, 14, 0))
for sx, sd in SIDES:
    g = 'eyeL' if sx < 0 else 'eyeR'; PIVOTS[g] = {'at': [EX * sx, EY, EZ], 'in': 'head'}
    add(S5, 'dc-motor-130-rs', f'{sd} 눈 모터 {"M1" if sx < 0 else "M2"} (DC 130rpm)', (EX * sx, MC, MB - 16.5), (20, 40, 33), BLACK, 'servo', '세로로 서서 축이 앞을 봄', origin=(EX * sx, MC, MB), shaft=(EX * sx, EY, MB - 38), up=FR, xdir=UP, exp=(0, 0, 40), h='귀 구멍 4곳을 눈 받침 둘에 볼트 3×6 + 너트')
    for y in (MC - 25, MC + 25):
        for x in (EX - 5, EX + 5): fasten_bolt(S5, (x * sx, y, FZ - T), FR, T + 2.4, f'{sd} 눈 모터 체결')
    add(S5, 'wheel-80-buggy-set', f'{sd} 눈 (버기 바퀴 Ø80)', (EX * sx, EY, EZ), (80, 80, 33), ORANGE, 'disc', '크고 동그란 주황 눈', axis=2, origin=(EX * sx, EY - 40, EZ), xdir=LT, up=UP, exp=(0, 0, -60), group=g, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S5, (EX * sx, EY, EZ + 5), FR, f'{sd} 눈 축 고정', group=g)
    # 귀깃: 모터 볼트의 머리 위로 지나가게 너트 하나만큼 띄움
    up = FR if sx > 0 else BK; z = FZ - T - 2.4 - (0 if sx > 0 else T)
    panel(S5, 'battle-t', f'귀깃 {sd} (배틀무기 T)', (63.8 * sx, FT + 91.4, z), LT if sx > 0 else RT, up, WHITE, exp=(20 * sx, 30, -20), note='쫑긋한 귀')
    for x in (55, 65):
        fasten_nut(S5, (x * sx, FT + 74, FZ - T - 2.4), FR, f'귀깃 {sd} 띄움'); fasten_bolt(S5, (x * sx, FT + 74, FZ - 2 * T - 2.4), FR, 2 * T + 2.4, f'귀깃 {sd} 체결', bolt_id=M10)
    bracket(S5, 'l-frame-2x6', f'부리 팔 {sd} (L자 2×6)', (5 * sx, FT, FZ - T), UP, FR, exp=(0, 0, -40), note='두 눈 사이로 나와 부리를 닮')
    fasten_bolt(S5, (5 * sx, FT + 14, FZ - T - 1), FR, T + 1, f'부리 팔 {sd} 체결')
    corner(S5, f'부리 꺾쇠 {sd}', (5 * sx, FT, FZ - T - 58), BK, DN, [(14, 1, True)], [N], exp=(0, -10, -40))
    u = (float(sx), 0, 0); X = W + 2.4                     # 눈 모터가 벽 자리까지 나와 옆머리는 너트 하나만큼 바깥에
    panel(S5, 'frame-half-pcb', f'옆머리 {sd} (반판 PCB 6×8)', (X * sx, FT + 39, BZ - 29), BK, u, exp=(40 * sx, 0, 0))
    for y, v, d in ((FT, UP, '밑'), (FT + 78, DN, '위')):
        corner(S5, f'옆머리 {d} 꺾쇠 {sd}', (W * sx, y, 20), neg(u), v, [F], [], exp=(0, 14, 0)); h = y + 4 * v[1]
        fasten_nut(S5, (X * sx, h, 20), u, f'옆머리 {d} 띄움 {sd}'); fasten_bolt(S5, ((X + T) * sx, h, 20), u, T + 2.4 + 1, f'옆머리 {d} 체결 {sd}', bolt_id=M10)
    corner(S5, f'뒤통수 밑 꺾쇠 {sd}', (35 * sx, FT, BZ), FR, UP, [F], [N], exp=(0, 14, 0))
    corner(S5, f'뒤통수 위 꺾쇠 {sd}', (35 * sx, FT + 78, BZ), FR, DN, [F], [N], exp=(0, 14, 0))
panel(S5, 'battle-u', '부리 (배틀무기 U)', (0, FT + 11.5, FZ - T - 58), LT, FR, WHITE, exp=(0, 0, -70), note='뾰족한 쪽이 아래')
panel(S5, 'frame-main-pcb', '뒤통수 (메인 PCB 8×12)', (0, FT + 39, BZ), RT, BK, exp=(0, 0, 40))
panel(S5, 'frame-main-pcb', '머리 지붕 (메인 PCB 8×12)', (0, FT + 78, HC), RT, UP, exp=(0, 40, 0))
for p in P[n0:]: p.setdefault('group', 'head')
META = {'head': {'max': 80}, 'allowedPairs': [['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo']]}

# ═══════════════════════════════════════════════════════════════════════
# ── 도면 · 설명
# ═══════════════════════════════════════════════════════════════════════
LEARN = '서보는 정한 각도에 서고, 모터는 계속 돈다'
PARTS_SHEETS = {S1: '바닥과 발', S2: '몸통', S3: '전기 부품', S4: '어깨와 목', S5: '머리와 눈'}
WIRING = [
    ('M1', '왼 눈 모터 (DC 130)', 'dc-motor-130-rs', '왼쪽 눈 바퀴를 돌림'),
    ('M2', '오른 눈 모터 (DC 130)', 'dc-motor-130-rs', '오른쪽 눈 바퀴를 돌림'),
    ('OUT1', '목 서보 (Digital)', 'servo-digital', '머리를 좌우 80°까지 돌림'),
    ('UART', '블루투스 모듈', 'bt-module', '등 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 1', 'battery-case-4aa', '몸통 바닥 가운데'),
]
CHANGES = [
    ('몸통', '폭 158, 높이 118', '폭 118, 높이 78. 머리와 눈이 더 커 보이고 판이 줄어듦'),
    ('목 서보', '어깨판 위에 세움', '어깨판 두 장 사이에 매달음. 목이 짧아지고 서보가 안 보임'),
    ('부리', '노란 판을 비스듬히', '배틀무기 U를 뾰족한 쪽이 아래로'),
    ('가슴판의 위 꺾쇠', '가운데 하나', '양옆 둘. 가운데 깃털의 기둥과 겹침'),
    ('옆머리', '꺾쇠에 바로 붙임', '너트 하나만큼 바깥에. 눈 모터가 벽 자리까지 나옴'),
]
def RULES_OWN():
    hg, hx, hy, hz = mass_center([p for p in P if p.get('group')])
    reach = 65 - abs(CG_Z); tip = math.atan(min(reach, 45) / CG_Y) / DEG
    return [
        ('0장 기본 차체', '메인 프레임 2장을 앞뒤로 이음', True),
        ('2.5 바퀴', '눈 바퀴 둘 모두 모터 축에 바로 끼움', bom['wheel-80-buggy-set'] == DCS == 2),
        ('7.1 센서', '없음', True),
        ('머리의 균형', f'머리 {hg:.0f} g. 무게중심이 목 축에서 앞으로 {NZ - hz:.0f}', abs(hz - NZ) < 15),
        ('넘어지지 않기', f'발 기둥 안에서 {tip:.0f}°까지 안 넘어짐', tip > 20),
        ('눈과 어깨의 틈', f'{EY - 40 - ST:.1f}', EY - 40 - ST > 5),
        ('10.7 움직임', '머리 ±80° × 눈 한 바퀴: check-overlap --sweep', True),
    ]
FUNCTIONS = [
    '`setHead(각)`: 머리(°, + = 부엉이의 오른쪽). −80 ~ 80',
    '`setEyes(왼, 오른)`: 두 눈이 돈 각(rad, 앞에서 볼 때 + = 시계 방향)',
]
MOTION = [
    ('① 단추', ['머리 조절바: 서보가 그 각도로 가서 섬', '두리번두리번: 왼쪽, 오른쪽을 차례로 보고 가운데로', '눈 돌리기: 두 눈이 서로 반대로 빙글빙글', '깜짝 놀라기: 눈을 빠르게 돌리며 머리를 좌우로 빨리 흔듦']),
    ('② 서보와 모터의 다른 점', ['서보는 몇 도인지 알아서 정한 자리에 멈춘다', 'DC 모터는 자기 각도를 모르는 대신 끝없이 돈다']),
    ('③ 꼭 지킬 것', ['머리 전선은 80°까지 돌 수 있게 넉넉히 둔다', '머리를 손으로 억지로 돌리지 않는다']),
]
RANK = {     # 받치는 것을 먼저, 덮는 것을 나중에
    S1: ('바닥판', '바닥 이음', '건전지', '기둥', '발'), S2: ('밑 꺾쇠', '가슴판 (', '등판 (', '옆판 왼 (', '옆판 오른 (', '날개', '위 꺾쇠', '가슴깃 왼', '가슴깃 오른', '가운데 기둥', '가슴깃'),
    S3: ('CPU 받침', 'CPU 보드', '블루투스'), S4: ('어깨판', '목 서보', '목 허브', '목 기둥'),
    S5: ('머리 바닥', '눈 받침 밑 꺾쇠', '눈 받침 밑', '눈 모터', '눈 받침 위 (', '부리 팔', '부리 꺾쇠', '부리 (', '귀깃', '뒤통수 밑', '뒤통수 (', '옆머리 밑', '옆머리 왼', '옆머리 오른', '눈 받침 위 꺾쇠', '뒤통수 위', '옆머리 위', '머리 지붕', '눈 (버기'),
}
def ORDER(p): return (p['sheet'], next((i for i, k in enumerate(RANK[p['sheet']]) if k in p['name']), 99))
exec(open(os.path.join(ROOT, 'tools', 'blueprint_finish.py'), encoding='utf-8').read())
