# 아이스크림 트럭 설계도면 생성기 (난이도 1). 1단계 설계서: /mnt/project-files/ice-cream-truck/1단계_구조설계.md
#   배우는 것 = 세로로 선 축 하나가 그 위의 물건을 통째로 돌림, 왼쪽과 오른쪽 바퀴의 빠르기로 방향 바꾸기
# 사용법: python3 tools/ice_cream_truck_blueprint.py
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RID, ROBOT_NAME = 'ice-cream-truck', '아이스크림 트럭'
exec(open(os.path.join(ROOT, 'tools', 'small_car_lib.py'), encoding='utf-8').read())
SHEET_INFO = OrderedDict([('00', ('전체 조립도', None)), ('01', ('차대와 바퀴', '01')), ('02', ('전기 부품', '02')), ('03', ('가게 몸통', '03')), ('04', ('도는 아이스크림', '04'))])
W = 'wheel-50-set'

BOT, TOP = chassis(W, {-75: (25, 35), -25: (25, 45), 25: (25, 45), 75: (25, 45)})
# ═══ 02 전기 부품
battery(0, TOP, -40, T, below={(-1, 15): 1, (1, 15): 1})
cpu(TOP, 47.5, BOT, [(35, 45, 0), (35, 65, 0), (-35, 75, 1)])
bluetooth(BOT, TOP)
EB = TOP + 75                                            # 확장 보드는 지붕 밑 뒤쪽에 거꾸로 매닮
add('02', 'motor-drive-set', '모터 확장 보드 (모터 드라이브 확장 세트)', (2.5, EB - 5.55, 62.5), (51, 11.1, 51), BLUE, note='지붕 밑. 아이스크림 모터용', origin=(2.5, EB, 62.5), xdir=RT, up=DN, exp=(0, -20, 30), h='받침 3개의 나사에 끼우고 너트로 조임')
for x, z in ((-15, 85), (15, 85), (25, 45)):
    add_spacer('02', (x, EB, z), UP, 5, '모터 확장 보드 받침', exp=(0, -10, 0), note='나사 쪽이 아래. 지붕 위에서 볼트로 조임'); fasten_bolt('02', (x, EB + 5 + T, z), UP, T, '모터 확장 보드 받침 체결', nut=False); fasten_nut('02', (x, EB - T, z), UP, '모터 확장 보드 고정')
# ═══ 03 가게 몸통
RB = TOP + 80; RT_ = RB + T; GZ = 50.0                   # 지붕의 밑면 · 윗면, 지붕 두 장의 가운데 z (사이 틈 22로 모터 축이 나옴)
for sx, sd in SIDES:
    for z in (-75, 75):
        add_spacer('03', (55 * sx, TOP, z), UP, 40, f'지붕 기둥 아래 {sd}', nut_face=(55 * sx, BOT, z), exp=(0, 20, 0))
        add_spacer('03', (55 * sx, TOP + 40, z), UP, 40, f'지붕 기둥 위 {sd}', exp=(0, 40, 0), note='나사를 아래 기둥에 끼워 이음')
        fasten_bolt('03', (55 * sx, RT_, z), UP, T, f'지붕 기둥 {sd} 체결', nut=False)
    for z in (-35, 35): corner('03', f'판매대 꺾쇠 {sd}', (59 * sx, TOP, z), (-sx, 0, 0), UP, [F], [N, F], exp=(20 * sx, 10, 0))
    pid = 'battle-j' if sx < 0 else 'battle-i'
    panel('03', pid, f'판매대 {sd} (배틀무기 {pid[-1].upper()})', (59 * sx, TOP + 14, 5), BK, (sx, 0, 0), WHITE, exp=(50 * sx, 0, 0), note='창 아래의 옆판')
    panel('03', 'frame-m6-pcb', f'지붕 이음 {sd} (중6 PCB)', (35 * sx, RB - T, 0), BK, UP, exp=(0, 50, 0), note='지붕 두 장을 밑에서 이음')
    for z in (-25, -15, 15, 25): fasten_bolt('03', (35 * sx, RT_, z), UP, 2 * T, f'지붕 이음 {sd} 체결')
    for z in (-35, 35): slope_corner('03', (59 * sx, RB, z), (float(sx), 0, 0), T, f'차양 {sd}')
    slope('03', 'battle-i' if sx < 0 else 'battle-j', f'차양 {sd} (배틀무기 {"I" if sx < 0 else "J"})', (59 * sx, RB, 5), (float(sx), 0, 0), 14, WHITE)
    for z in (-35, 35):
        for s in (4, 14): slope_bolt('03', (59 * sx, RB, z), (float(sx), 0, 0), s, T, f'차양 {sd} 체결')
for e, nm in ((-1, '앞'), (1, '뒤')): panel('03', 'frame-main-pcb', f'지붕 {nm} (메인 PCB 8×12)', (0, RB, GZ * e), RT, UP, exp=(0, 70, 20 * e))
for sx, sd in SIDES:
    corner('03', f'앞 범퍼 꺾쇠 {sd}', (45 * sx, TOP, -79), BK, UP, [(14, T, True)], [N, F], exp=(0, 10, 0))
    corner('03', f'앞 유리 꺾쇠 {sd}', (35 * sx, RB, -89), BK, DN, [F], [N, (14, 2 * T, True)], exp=(0, 40, -20))
panel('03', 'battle-g', '앞 범퍼 (배틀무기 G)', (0, TOP + 9, -79), RT, FR, WHITE, exp=(0, 0, -40))
panel('03', 'frame-mid-pcb', '앞 유리 틀 (중프레임 PCB)', (0, RB - 9, -89), RT, FR, exp=(0, 30, -30))
for sx, sd in SIDES:
    panel('03', 'pc-frame-45x60', f'앞 유리 {sd} (PC프레임)', (30 * sx, RB - 40, -89 - T), LT, FR, CLEAR, exp=(10 * sx, 20, -50), note='투명한 판')
    fasten_bolt('03', (15 * sx, RB - 14, -89 - 2 * T), FR, 2 * T, f'앞 유리 {sd} 체결')
# ═══ 04 도는 아이스크림
MO = RB - 34.0; D0 = MO + 45; IC = dict(group='ice'); PIVOTS['ice'] = [0, D0, 0]
for x in (-5, 5):
    for z in (-35, 15):
        add_spacer('04', (x, MO + 24, z), UP, 10, '아이스크림 모터 기둥', nut_face=(x, MO + 21.6, z), exp=(0, -14, 0), note='모터를 지붕 밑에 매닮'); fasten_bolt('04', (x, RT_, z), UP, T, '아이스크림 모터 기둥 체결', nut=False)
m = add('04', 'dc-motor-400-rs', '아이스크림 모터 M3 (DC 400rpm)', (0, MO + 16.5, -10), (20, 33, 40), BLACK, 'servo', '축이 위를 봄. 천천히 돌림', origin=(0, MO, -10), shaft=(0, MO + 40.2, 0), up=UP, xdir=FR, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 10의 나사에 끼우고 너트로 조임'); m['role'] = 'ice'
disc30('04', '아이스크림 원판', (0, D0, 0), UP, RT, 'ice', (0, 20, 0))
panel('04', 'frame-s7-pcb', '받침 막대 (소7 68mm PCB)', (0, D0, 0), RT, UP, exp=(0, 34, 0), **IC)
for x in (-10, 10): fasten_bolt('04', (x, D0 + T, 0), UP, T + 2.7, '받침 막대 체결', bolt_id=M10, **IC)
fasten_tapping('04', (0, D0 + T, 0), UP, '아이스크림 원판 축 고정', **IC)
B = D0 + T                                               # 여기서부터 위로 잰다
for x in (-25, 25):
    bracket('04', 'l-frame-2x1', '컵 꺾쇠 (L자 2×1)', (x, B, -4), UP, BK, exp=(0, 44, 0), **IC)
    fasten_bolt('04', (x, D0, 0), DN, T + 1, '컵 꺾쇠 바닥 체결', **IC)
    fasten_bolt('04', (x, B + 14, -4 - T), FR, T + 1, '컵 꺾쇠 벽 체결', **IC)
panel('04', 'frame-mid-pcb', '컵 받침 (중프레임 PCB)', (0, B + 19, -4), RT, FR, exp=(0, 54, 0), **IC)
CZ = -4 - T - 2.4                                        # 컵의 뒷면 z
panel('04', 'battle-s', '아이스크림 컵 (배틀무기 S)', (0, B + 24 + 27.5, CZ), RT, FR, WHITE, exp=(0, 70, -30), **IC)
for x in (-15, 15): fasten_nut('04', (x, B + 24, CZ + 2.4), BK, '컵 띄움', **IC); fasten_bolt('04', (x, B + 24, CZ - T), FR, 2 * T + 2.4, '컵 아래 체결', bolt_id=M10, **IC)
S0 = B + 84                                              # 컵 위쪽 구멍의 높이
panel('04', 'frame-m-pcb', '아이스크림 틀 (ㅁ자 PCB)', (0, S0 + 15, CZ + T), RT, FR, exp=(0, 100, 20), **IC)
for x in (-15, 15): fasten_bolt('04', (x, S0, CZ - T), FR, 2 * T, '컵 위 체결', **IC)
for sx, sd in SIDES: eye('04', f'둥근 아이스크림 {sd}', (25 * sx, S0 + 30, CZ), FR, [(-10, 0, 0), (10, 0, 0)], group='ice', exp=(20 * sx, 110, -40))
panel('04', 'frame-m6-pcb', '아이스크림 기둥 (중6 PCB)', (0, S0 + 55, CZ), UP, FR, exp=(0, 120, -10), note='세로로 세움. 위 아이스크림을 받침', **IC)
for x in (-5, 5): fasten_bolt('04', (x, S0 + 30, CZ - T), FR, 2 * T, '아이스크림 기둥 체결', **IC)
eye('04', '둥근 아이스크림 위', (0, S0 + 60, CZ - T), FR, [(0, -10, 0), (0, 10, 0)], group='ice', exp=(0, 150, -60), L=10)

bom_has = lambda i: any(p['id'] == i for p in P)
finish(W,
    wiring=[('M1', '왼쪽 모터 둘', '왼 앞과 왼 뒤 바퀴가 늘 같이 돎'), ('M2', '오른쪽 모터 둘', '오른 앞과 오른 뒤 바퀴'), ('M3', '아이스크림 모터 (DC 400)', '모터 확장 보드. 지붕 위 아이스크림을 천천히 돌림'), ('UART', '블루투스 모듈', '스마트폰 조종'), ('BATT', '건전지 케이스', '차대 위 앞쪽')],
    changes=[
        ('아이스크림 모양', '노란 원판 셋을 아래 둘, 위 하나로 쌓음. 원판 둘만 나란히 두면 눈처럼 보였음'),
        ('컵', '배틀무기 S를 거꾸로 세워 넓은 쪽이 위. 끼우는 구멍 넷을 그대로 씀'),
        ('위 아이스크림', '서포트 10으로 아래 둘(서포트 7)보다 앞에 둠. 원판끼리 닿지 않게 겹쳐 보임'),
        ('지붕', '메인 프레임 두 장을 22 벌려 이음. 벌린 틈으로 모터 축이 올라옴'),
        ('모터 확장 보드', '조작하는 DC 모터가 5개라 규칙 2.2에 따라 하나 씀. 지붕 밑 뒤쪽'),
    ], rules=[('2.2 확장 보드', 'DC 5개 중 아이스크림 모터를 확장 보드에', bom_has('motor-drive-set'))], notes=['지붕 밑의 모터가 세로 축으로 아이스크림을 돌린다'],
    funcs=['`setWheels(왼, 오른)`: 왼쪽 둘과 오른쪽 둘이 굴러간 거리(mm, + = 앞으로)', '`turnFor(각)`: 제자리에서 그 각(°, + = 오른쪽)만큼 도는 데 필요한 `[왼, 오른]` 거리', "`setTurn('ice', 각)`: 아이스크림을 돌린 각"],
    meta=dict(turns={'ice': {'axis': 'y', 'sign': 1}}, allowedPairs=[['dc-motor-400-rs', 'wheel-guide-30-nylon']]), draw=os.environ.get('DRAW') != '0')
