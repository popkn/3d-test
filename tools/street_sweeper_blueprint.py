# 거리 청소차 설계도면 생성기 (ASSEMBLY_RULES.md)
# 1단계 설계서: /mnt/project-files/street-sweeper/1단계_구조설계.md
# 사용법: python3 tools/street_sweeper_blueprint.py → street-sweeper/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/street-sweeper/assembly.js
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROBOT_ID, ROBOT_NAME = 'street-sweeper', '거리 청소차'
exec(open(os.path.join(ROOT, 'tools', 'blueprint_kit.py'), encoding='utf-8').read())

# ── 기준 치수
TOP, AXLE, WHEEL_Z, WHEEL_X = 29.4, 40.0, 60.0, 84.5        # 차대 윗면, 바퀴 축의 높이 · 앞뒤 자리 · 가운데 x
BOT, D1 = TOP - T, TOP + T                                  # 차대 밑면, 차대 위 판 한 장의 윗면
S1, S2, S3, S4, S5 = '01', '02', '03', '04', '05'
# ═══════════════════════════════════════════════════════════════════════
# ── 01 차대와 바퀴
# ═══════════════════════════════════════════════════════════════════════
for e, nm in ((-1, '앞'), (1, '뒤')): panel(S1, 'frame-main-pcb', f'차대 {nm} (메인 PCB 8×12)', (0, BOT, 40 * e), RT, UP, exp=(0, -10, 18 * e), note='두 장을 앞뒤로 이음')
for sx, sd in SIDES:
    panel(S1, 'frame-option-pcb', f'차대 이음 {sd} (옵션 PCB 2×4)', (50 * sx, TOP, 0), BK, UP, exp=(0, 14, 0), note='두 차대에 걸쳐 잇는 판')
    panel(S1, 'frame-m16-pcb', f'솔 팔 {sd} (중16 PCB)', (20 * sx, TOP, -80), BK, UP, exp=(0, 16, -20), note='차대 앞으로 80 나와 솔을 닮')
    for z in (-15, 15): fasten_bolt(S1, (45 * sx, D1, z), UP, 2 * T, f'차대 이음 {sd} 체결')
for e, fb in ((-1, '앞'), (1, '뒤')):
    add(S1, 'battery-case-4aa', f'건전지 {fb} (배터리케이스 AA 4개)', (0, BOT - 9.4, 40 * e), (58, 18.8, 79.6), BLACK, note='차대 밑에 거꾸로. 무거운 것을 낮게', origin=(0, BOT, 40 * e), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 차대에 볼트 3×10 + 너트')
    for sx, sd in SIDES:
        g = f'wheel{"F" if e < 0 else "R"}{"L" if sx < 0 else "R"}'; port = 'M1' if sx < 0 else 'M2'; nm = f'{sd} {fb}'
        for z in (25 * e, 75 * e):
            add(S1, 'motor-frame-3x3', f'{nm} 모터 받침 (모터프레임 3×3)', (45 * sx, TOP + 14, z), (28, 28, 8), METAL, note='차대 위에 세움', origin=(59 * sx, TOP, z), xdir=(sx, 0, 0), up=UP, exp=(18 * sx, 16, 0), h='차대에 볼트 3×6 + 너트')
            for x in (45, 55): fasten_bolt(S1, (x * sx, TOP + 1, z), UP, T + 1, f'{nm} 모터 받침 체결')
            for y in (AXLE - 5, AXLE + 5): fasten_bolt(S1, (59 * sx, y, z), (sx, 0, 0), 3.4, f'{nm} 모터 귀 체결')
        add(S1, 'dc-motor-130-rs', f'{nm} 모터 {port} (DC 130rpm)', (50.5 * sx, AXLE, 50 * e), (33, 20, 40), BLACK, 'servo', '누워서 축이 바깥을 봄', origin=(34 * sx, AXLE, 50 * e), shaft=(72 * sx, AXLE, WHEEL_Z * e), up=(sx, 0, 0), xdir=(0, 0, -e), exp=(34 * sx, 8, 0), h='귀 구멍 4곳을 모터 받침의 세운 다리에 볼트 3×6 + 너트')['role'] = g
        add(S1, 'wheel-80-buggy-set', f'{nm} 바퀴 (버기 바퀴 Ø80)', (WHEEL_X * sx, AXLE, WHEEL_Z * e), (33, 80, 80), BLACK, 'disc', '모터 축에 바로 끼움', axis=0, origin=(WHEEL_X * sx, 0, WHEEL_Z * e), xdir=(0, 0, -sx), up=UP, exp=(60 * sx, 0, 0), group=g, h='모터 축에 끼우고 가운데 볼트 2.6×10')
        fasten_tapping(S1, ((WHEEL_X - 5) * sx, AXLE, WHEEL_Z * e), (sx, 0, 0), f'{nm} 바퀴 축 고정', group=g)
        PIVOTS[g] = [WHEEL_X * sx, AXLE, WHEEL_Z * e]
for sx in (-1, 1):
    for z in (5, 75): fasten_bolt(S1, (15 * sx, TOP, z), UP, T + 2.5, '건전지 뒤 체결', bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 02 둥근 솔
# ═══════════════════════════════════════════════════════════════════════
MZ, BX, BZ = -130.0, 50.0, -140.0                           # 솔 모터의 가운데 z, 솔 축의 x와 z
BARB = D1 + 5; BART = BARB + T; MB = BART + 24; DF = MB - 45    # 솔 받침의 밑면 · 윗면, 모터의 뒤끝, 휠가이드의 밑면
STB = DF - 5 - T                                            # 별 판의 밑면
for z, nm in ((-155, '앞'), (-105, '뒤')):
    panel(S2, 'frame-s12-pcb', f'솔 받침 {nm} (소12 PCB)', (0, BARB, z), RT, UP, exp=(0, 20, -20), note='좌우 솔 모터의 귀를 함께 받침')
    for sx, sd in SIDES:
        add_spacer(S2, (25 * sx, D1, z), UP, 5, f'솔 받침 {nm} 기둥', nut_face=(25 * sx, TOP, z), exp=(0, 10, -20))
        fasten_bolt(S2, (25 * sx, BART, z), UP, T, f'솔 받침 {nm} 체결', nut=False)
for sx, sd in SIDES:
    g = f'brush{"L" if sx < 0 else "R"}'; PIVOTS[g] = [BX * sx, DF, BZ]
    m = add(S2, 'dc-motor-400-rs', f'{sd} 솔 모터 {"M3" if sx < 0 else "M4"} (DC 400rpm)', (BX * sx, MB - 16.5, MZ), (20, 33, 40), BLACK, 'servo', '거꾸로 서서 축이 바닥을 봄', origin=(BX * sx, MB, MZ), shaft=(BX * sx, MB - 38, BZ), up=DN, xdir=BK, exp=(0, 50, -20), h='귀 구멍 4곳을 두 받침에 볼트 3×6 + 너트')
    m['role'] = 'weapon'
    for z in (-155, -105):
        for x in (45, 55): fasten_bolt(S2, (x * sx, BART + 2.4, z), UP, T + 2.4, f'{sd} 솔 모터 체결')
    disc30(S2, f'{sd} 솔 허브', (BX * sx, DF, BZ), DN, RT, g, (0, -20, -20))
    fasten_tapping(S2, (BX * sx, DF, BZ), DN, f'{sd} 솔 축 고정', group=g)
    for x in (-10, 10):
        add_spacer(S2, (BX * sx + x, DF, BZ), DN, 5, f'{sd} 솔 기둥', nut_face=(BX * sx + x, DF + 2.4, BZ), exp=(0, -30, -20), group=g)
        fasten_bolt(S2, (BX * sx + x, STB, BZ), DN, T, f'{sd} 솔 체결', nut=False, group=g)
    panel(S2, 'battle-u-set', f'{sd} 둥근 솔 (배틀무기 U 3장)', (BX * sx, STB, BZ), RT, UP, WHITE, exp=(0, -46, -20), group=g, note='별 조각 세 장이 둥근 솔이 됨')
    for s in (-1, 1):
        d = (.5, 0, s * 3 ** .5 / 2); y = STB + T if s > 0 else STB - T
        panel(S2, 'frame-s3-pcb', f'{sd} 솔 이음 {"위" if s > 0 else "밑"} (소3 PCB)', (BX * sx, y, BZ), d, UP, exp=(0, -38 if s > 0 else -60, -20), group=g, note='별 조각끼리 이어 줌')
        for k in (-10, 10): fasten_bolt(S2, (BX * sx + d[0] * k, STB + (2 * T if s > 0 else T), BZ + d[2] * k), UP, 2 * T, f'{sd} 솔 이음 체결', group=g)
# ═══════════════════════════════════════════════════════════════════════
# ── 03 전기 부품
# ═══════════════════════════════════════════════════════════════════════
add(S3, 'bt-module', '블루투스 (블루투스 모듈)', (0, D1 + 4.75, -16), (48, 9.5, 28), BLUE, note='솔 팔 위', origin=(0, D1, -16), xdir=LT, up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 솔 조작', h='구멍 2곳에 볼트 3×10: 블루투스 · 솔 팔 · 차대 · 앞 건전지를 한 번에')
for x in (-15, 15): fasten_bolt(S3, (x, D1 + T, -5), UP, 3 * T + 2.5, '블루투스 체결', bolt_id=M10)
CB = TOP + 21
for x, z in ((35, -25), (-35, -75), (35, -75)):
    add_spacer(S3, (x, TOP + 1, z), UP, 20, 'CPU 받침', nut_face=(x, BOT, z), note='수나사가 모터 받침과 차대를 지나 아래 너트')
    fasten_bolt(S3, (x, CB + T, z), UP, T, 'CPU 체결', nut=False)
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-2.5, CB + 6.75, -47.5), (81, 13.5, 61), GREEN, note='앞 바퀴 모터 위', origin=(-2.5, CB, -47.5), xdir=RT, up=UP, exp=(0, 26, 0), h='받침 셋 위에 얹고 볼트')
# ═══════════════════════════════════════════════════════════════════════
# ── 04 먼지 통
# ═══════════════════════════════════════════════════════════════════════
WC, RB = 100.0, 139.0                                       # 벽의 가운데 높이, 지붕의 밑면
for sx, sd in SIDES:
    u = (float(sx), 0, 0)
    for z in (-15, 15):
        bracket(S4, 'l-frame-2x6', f'벽 기둥 {sd} (L자 2×6)', (59 * sx, D1, z), neg(u), UP, exp=(0, 14, 0), note='차대 이음 판 위에 서서 벽을 받침')
        fasten_bolt(S4, (55 * sx, D1 + 1, z), UP, 2 * T + 1, f'벽 기둥 {sd} 바닥 체결')
        for y in (75,) if z < 0 else (75, 85): fasten_bolt(S4, (60.6 * sx, y, z), u, T + 1, f'벽 기둥 {sd} 벽 체결')
    panel(S4, 'frame-main-pcb', f'먼지 통 벽 {sd} (메인 PCB 8×12)', ((59 if sx > 0 else -60.6), WC, 10), BK, RT, exp=(50 * sx, 0, 0))
    for z in (-15, 45):
        for y in (85, 115):
            post = z == -15 and y == 85
            fasten_nut(S4, (63 * sx, y, z), u, f'옆 꽃판 {sd} 띄움'); fasten_bolt(S4, (64.6 * sx, y, z), u, 5.6 + post, f'옆 꽃판 {sd} 체결', bolt_id=M10)
    panel(S4, 'battle-s', f'옆 꽃판 {sd} (배틀무기 S)', (63 * sx, WC, 12.5), DN if sx > 0 else UP, u, WHITE, exp=(70 * sx, 0, 0), note='흰 옆면')
    for z in (-5, 55): corner(S4, f'지붕 꺾쇠 {sd}', (59 * sx, RB, z), neg(u), DN, [F], [N], exp=(0, 20, 0))
    corner(S4, f'뒷문 위 꺾쇠 {sd}', (59 * sx, 115, 69), neg(u), FR, [F], [N], exp=(0, 0, 20))
    bracket(S4, 'l-frame-2x2', f'뒷문 밑 꺾쇠 {sd} (L자 2×2)', (59 * sx, 75, 69), neg(u), FR, exp=(0, 0, 20))
    fasten_bolt(S4, (60.6 * sx, 75, 65), u, T + 1, f'뒷문 밑 꺾쇠 {sd} 벽 체결'); fasten_bolt(S4, (45 * sx, 75, 69 + 2 * T), BK, 2 * T + 1, f'뒷문 밑 꺾쇠 {sd} 문 체결')
panel(S4, 'frame-main-pcb', '먼지 통 지붕 (메인 PCB 8×12)', (0, RB, 30), RT, UP, exp=(0, 30, 0))
panel(S4, 'frame-main-pcb', '먼지 통 뒷문 (메인 PCB 8×12)', (0, WC, 69), RT, BK, exp=(0, 0, 40))
panel(S4, 'battle-g', '뒤 흰 띠 (배틀무기 G)', (0, 70, 69 + T), RT, BK, WHITE, exp=(0, 0, 60))
# ═══════════════════════════════════════════════════════════════════════
# ── 05 운전석
# ═══════════════════════════════════════════════════════════════════════
FP = -81.4                                                  # 앞판의 뒷면. 꺾쇠와의 사이에 너트 하나(2.4)
panel(S5, 'frame-5x13-pcb', '앞판 (5×13 PCB)', (0, 50, FP), RT, FR, exp=(0, 10, -40), note='CPU와 전등 너트 사이에 틈을 두려고 꺾쇠에서 2.4 띄움')
panel(S5, 'battle-g', '앞 흰 띠 (배틀무기 G)', (0, 70, FP - T), RT, FR, WHITE, exp=(0, 10, -60))
for x in (-35, 35): fasten_bolt(S5, (x, 65, FP - 2 * T), FR, 2 * T, '앞 흰 띠 체결')
panel(S5, 'frame-5x13-pcb', '운전석 지붕 (5×13 PCB)', (0, RB, -30), RT, UP, exp=(0, 30, -10))
for sx, sd in SIDES:
    u = (float(sx), 0, 0)
    bracket(S5, 'l-frame-2x2', f'앞판 꺾쇠 {sd} (L자 2×2)', (15 * sx, D1, -79), BK, UP, exp=(0, 14, 0))
    fasten_bolt(S5, (15 * sx, D1 + 1, -75), UP, 2 * T + 3.5, f'앞판 꺾쇠 {sd} · 앞 건전지 체결', bolt_id=M10)
    fasten_nut(S5, (15 * sx, 45, FP), FR, f'앞판 {sd} 띄움'); fasten_bolt(S5, (15 * sx, 45, FP - T), FR, T + 3.4, f'앞판 {sd} 체결', bolt_id=M10)
    add(S5, 'wheel-guide-30-servo', f'앞등 {sd} (휠가이드 Ø30 흰색)', (45 * sx, 45, FP - T - 4), (30, 30, 8), WHITE, 'disc', '흰 앞등', axis=2, origin=(45 * sx, 45, FP - T), xdir=RT, up=FR, exp=(0, 10, -66), h='구멍 2곳에 볼트')
    for x, y in ((45, 55), (45, 35)): fasten_bolt(S5, (x * sx, y, FP - T - 2.4), FR, T + 2.4, f'앞등 {sd} 체결', bolt_id=M10)
    for z in (-25, -15): corner(S5, f'운전석 지붕 꺾쇠 {sd}', (59 * sx, RB, z), neg(u), DN, [F], [N], exp=(0, 20, 0))
    for x in (15, 45):
        slope_corner(S5, (x * sx, RB, -49), FR, T, f'앞 유리 {sd}')
        slope_bolt(S5, (x * sx, RB, -49), FR, 4, T, f'앞 유리 {sd} 체결')
    slope(S5, 'pc-frame-45x60', f'앞 유리 {sd} (PC 프레임 45×60)', (30 * sx, RB, -49), FR, 30, CLEAR, along=False)
add(S5, 'led-board-orange-s', '알림 불 OUT1 (LED 보드 주황)', (0, RB + T + 8.4, -36.8), (22, 12, 32), ORANGE, note='솔이 돌 때 깜빡임', origin=(0, RB + T + 2.4, -36.8), xdir=RT, up=UP, exp=(0, 40, 0), use='알림: 솔이 도는 동안 깜빡여 가까이 오지 말라고 알림', h='볼트')
fasten_bolt(S5, (0, RB + T + 5.4, -25), UP, T + 5.4, '알림 불 체결', bolt_id=M10)
# 배틀무기 U의 뾰족 끝은 가운데에서 48.5, 두 축 사이는 100이라 실제 틈은 3.0 (검사는 별을 상자로 보아 1.6 겹친다고 함)
META = {'wheelR': 40.0, 'halfTrack': WHEEL_X, 'allowedPairs': [['dc-motor-130-rs', 'wheel-80-buggy-set'], ['dc-motor-400-rs', 'wheel-guide-30-nylon'], ['battle-u-set', 'battle-u-set']]}

# ═══════════════════════════════════════════════════════════════════════
# ── 도면 · 설명
# ═══════════════════════════════════════════════════════════════════════
LEARN = '둥근 솔 두 개를 서로 반대로 돌리면 먼지가 가운데로 모인다'
PARTS_SHEETS = {S1: '차대와 바퀴', S2: '둥근 솔', S3: '전기 부품', S4: '먼지 통', S5: '운전석'}
WIRING = [
    ('M1', '왼쪽 모터 둘 (DC 130)', 'dc-motor-130-rs', '왼 앞과 왼 뒤 바퀴. 한 포트에 함께 이음'),
    ('M2', '오른쪽 모터 둘 (DC 130)', 'dc-motor-130-rs', '오른 앞과 오른 뒤 바퀴. 마주 보므로 앞으로 갈 때 도는 쪽은 왼쪽과 반대'),
    ('M3', '왼 솔 모터 (DC 400)', 'dc-motor-400-rs', '왼쪽 둥근 솔'),
    ('M4', '오른 솔 모터 (DC 400)', 'dc-motor-400-rs', '오른쪽 둥근 솔. M3과 반대로 돎'),
    ('OUT1', 'LED 보드 (주황)', 'led-board-orange-s', '솔이 도는 동안 깜빡임'),
    ('UART', '블루투스 모듈', 'bt-module', '솔 팔 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차대 밑 앞뒤'),
]
CHANGES = [
    ('둥근 솔', '휠가이드와 막대 여섯', '배틀무기 U 세 장. 부품은 줄고 크기는 Ø97로 커짐'),
    ('솔 팔', '모터마다 따로 선 꺾쇠', '중16 판 둘과 소12 판 둘. 두 모터가 한 받침을 함께 씀'),
    ('앞등의 볼트', '(55, 45)', '(45, 55). 모터 귀의 볼트와 부딪혀 옮김'),
    ('앞판', '꺾쇠에 바로 붙임', '너트 하나만큼 띄움. CPU와 앞등의 너트 사이가 생김'),
    ('앞 유리', '세워서 닫음', '120° 꺾쇠로 기울임. 꺾쇠에 나사산이 있어 너트가 없음'),
]
def RULES_OWN():
    front = (WHEEL_Z + CG_Z) / CG_Y; low = min(p['c'][1] - p['s'][1] / 2 for p in P if not p['id'].startswith(('wheel-80', 'bolt', 'nut')))
    return [
        ('0장 기본 차체', '메인 프레임 2장을 앞뒤로 이음', True),
        ('2.5 바퀴', '버기 바퀴 넷 모두 모터 축에 바로 끼움', bom['wheel-80-buggy-set'] == bom['dc-motor-130-rs'] == 4),
        ('7.1 센서', '없음. LED는 솔이 도는 동안 알리는 불', True),
        ('앞으로 넘어지지 않기', f'앞바퀴 축에서 무게중심까지 {WHEEL_Z + CG_Z:.0f}. {math.atan(front) / DEG:.0f}°까지 안 넘어짐', front > .45),
        ('바닥과의 틈', f'솔 {STB:.1f} (볼트 머리까지 {low:.1f}), 건전지 {BOT - 18.8:.1f}', low > 3),
        ('10.7 움직임', '바퀴와 솔 한 바퀴: check-overlap --sweep', True),
    ]
FUNCTIONS = [
    '`setWheels(왼, 오른)`: 왼쪽 둘과 오른쪽 둘이 굴러간 거리(mm, + = 앞으로). 둘레 251에 한 바퀴',
    '`setBrush(각)`: 두 솔이 돈 각(rad). 앞쪽 가장자리가 저마다 가운데로 움직임',
    '`setLamp(켬)`: 지붕의 주황 불',
    '`turnFor(각)`: 제자리에서 그 각(°, + = 오른쪽)만큼 도는 데 필요한 `[왼, 오른]` 거리',
]
MOTION = [
    ('① 단추', ['앞으로 · 뒤로: 왼쪽과 오른쪽이 같은 빠르기', '왼쪽 · 오른쪽: 왼쪽과 오른쪽이 서로 반대로 돌아 제자리에서 돎', '솔 돌리기: M3과 M4가 서로 반대로 돌고 주황 불이 깜빡임. 다시 누르면 멈춤', '길 쓸기: 솔을 돌리며 앞으로 갔다가 돌아서 옆 줄을 쓸며 돌아옴']),
    ('② 왜 가운데로 모일까', ['왼쪽 솔은 앞쪽이 오른쪽으로, 오른쪽 솔은 앞쪽이 왼쪽으로 움직인다', '두 솔 사이로 들어온 것은 차 밑으로 쓸려 간다', '한쪽만 거꾸로 돌리면 먼지가 옆으로 흩어진다: 바꿔 보고 견주기']),
    ('③ 꼭 지킬 것', ['솔이 도는 동안 손가락을 가까이 대지 않는다', '솔의 높이는 서포트 길이로 바꿀 수 있다']),
]
RANK = {     # 받치는 것을 먼저, 덮는 것을 나중에
    S1: ('차대', '솔 팔', '건전지', '모터 받침', '모터 M', '바퀴'), S2: ('받침 앞 기둥', '받침 뒤 기둥', '솔 받침', '솔 모터', '솔 허브', '솔 기둥', '솔 이음 위', '둥근 솔', '솔 이음 밑'),
    S3: ('블루투스', 'CPU'), S4: ('벽 기둥', '먼지 통 벽', '옆 꽃판', '뒷문 밑', '뒷문 위', '먼지 통 뒷문', '뒤 흰 띠', '지붕 꺾쇠', '먼지 통 지붕'),
    S5: ('앞판 꺾쇠', '앞판', '앞 흰 띠', '앞등', '운전석 지붕 꺾쇠', '운전석 지붕', '꺾쇠 (120도', '앞 유리', '알림'),
}
def ORDER(p): return (p['sheet'], next((i for i, k in enumerate(RANK[p['sheet']]) if k in p['name']), 99))
exec(open(os.path.join(ROOT, 'tools', 'blueprint_finish.py'), encoding='utf-8').read())
