# 몬스터 버기카 설계도면 생성기 (난이도 1). 1단계 설계서: /mnt/project-files/buggy-monster/1단계_구조설계.md
#   배우는 것 = 서보 하나로 지레(아래턱)를 정한 각까지 내렸다 올리기, 왼쪽과 오른쪽 바퀴의 빠르기로 방향 바꾸기
# 사용법: python3 tools/buggy_monster_blueprint.py
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RID, ROBOT_NAME = 'buggy-monster', '몬스터 버기카'
exec(open(os.path.join(ROOT, 'tools', 'small_car_lib.py'), encoding='utf-8').read())
SHEET_INFO = OrderedDict([('00', ('전체 조립도', None)), ('01', ('차대와 버기 바퀴', '01')), ('02', ('전기 부품', '02')), ('03', ('큰 입', '03')), ('04', ('몸통과 눈', '04'))])
W = 'wheel-80-buggy-set'

BOT, TOP = chassis(W, {-75: (25, 35), -25: (25, 35), 25: (25, 45), 75: (25, 35)})
BB = TOP + 40; BT = BB + T                               # 몸판의 밑면 · 윗면
# ═══ 02 전기 부품
battery(0, TOP, 40, T, below={(-1, -15): 1, (1, -15): 1})
cpu(BT, 47.5, BB, [(35, 35, 0), (35, 65, 0), (-35, 75, 0)])
bluetooth(BOT, TOP)
# ═══ 03 큰 입: 서보 축에 단 지레 끝에 아래턱
JY, JZ = TOP + 19, -60.0                                 # 입의 축
PIVOTS['jaw'] = [0, JY, JZ]; J = dict(group='jaw')
for z in (-25, -75):
    add('03', 'motor-frame-3x3', '입 서보 받침 (모터프레임 3×3)', (-5, TOP + 14, z), (28, 28, 8), METAL, note='차대 위에 섬', origin=(9, TOP, z), xdir=RT, up=UP, exp=(0, 14, 0), h='차대에 볼트로 세우고 서보 귀를 조임')
    for x in (-5, -15): fasten_bolt('03', (x, BOT, z), DN, T + 1, '입 서보 받침 체결')
    for y in (JY - 5, JY + 5): fasten_bolt('03', (11.4, y, z), RT, 3.4, '입 서보 귀 체결')
SO = 9 - 21.6; DF = SO + 45                              # 서보의 뒤끝 x, 원판의 바깥 면 x
m = add('03', 'servo-digital', '입 서보 OUT1 (서보모터)', (SO + 16.5, JY, -50), (33, 20, 40), BLACK, 'servo', '누워서 축이 오른쪽을 봄', origin=(SO, JY, -50), shaft=(SO + 40.2, JY, JZ), up=RT, xdir=BK, exp=(-20, 30, 0), h='귀 구멍 4곳을 받침의 세운 다리에 볼트 3×6 + 너트')
m['role'] = 'jaw'
d = disc30('03', '입 원판', (DF, JY, JZ), RT, FR, 'jaw', (14, 0, 0)); d.update(id='wheel-guide-30-servo', name='입 원판 (휠가이드 Ø30 서보)', color=WHITE)
panel('03', 'frame-s3-pcb', '턱 띄움 (소3 PCB)', (DF, JY, JZ), FR, RT, exp=(24, 0, 0), note='턱의 구멍을 가운데에 맞춤', **J)
panel('03', 'frame-s7-pcb', '턱 지레 (소7 68mm PCB)', (DF + T, JY, JZ - 10), FR, RT, exp=(34, 0, 0), note='축에서 앞으로 40 뻗은 지레', **J)
for z in (JZ + 10, JZ - 10): fasten_bolt('03', (DF + 2 * T, JY, z), RT, 2 * T + 2.7, '턱 지레 체결', bolt_id=M10, **J)
fasten_tapping('03', (DF + 2 * T, JY, JZ), RT, '입 원판 축 고정', **J)
JF = JZ - 44                                             # 아래턱 판의 뒷면 z
bracket('03', 'l-frame-2x6', '아래턱 꺾쇠 (L자 2×6)', (DF + T, JY, JF), BK, LT, exp=(20, 0, -20), **J)
for z in (4, 14): fasten_bolt('03', (DF + 2 * T, JY, JF + z), RT, T + 1, '아래턱 꺾쇠 체결', **J)
panel('03', 'battle-j', '아래턱 (배틀무기 J)', (0, JY - 10, JF), RT, FR, WHITE, exp=(0, 0, -50), note='입을 벌리면 앞이 내려감', **J)
for x in (20, -10): fasten_bolt('03', (x, JY, JF - T), FR, T + 1, '아래턱 체결', **J)
# ═══ 04 몸통과 눈
panel('04', 'frame-big-main', '몸판 (빅 메인 PCB)', (0, BB, 0), BK, UP, exp=(0, 30, 0), note='전기 부품 위를 덮고 얼굴과 지붕을 받침')
for sx, sd in SIDES:
    for z in (-75, -5, 75):
        add_spacer('04', (55 * sx, TOP, z), UP, 40, f'몸판 기둥 {sd}', nut_face=(55 * sx, BOT, z), exp=(0, 16, 0))
        fasten_bolt('04', (55 * sx, BT + (T if z != -5 else 0), z), UP, 2 * T if z != -5 else T, f'몸판 기둥 {sd} 체결', nut=False)
    for z, fb, ends in ((-55, '앞', (-35,)), (55, '뒤', ())):
        a = sx * (1 if z < 0 else -1)
        panel('04', 'battle-i' if a > 0 else 'battle-j', f'흙받이 {sd} {fb} (배틀무기 {"I" if a > 0 else "J"})', (65 * sx, BT, z), FR if z < 0 else BK, UP, WHITE, exp=(30 * sx, 30, 0), note='바퀴 위를 가림')
        for q in ends: fasten_bolt('04', (55 * sx, BT + T, q), UP, 2 * T, f'흙받이 {sd} {fb} 체결')
panel('04', 'battle-g', '윗입술 (배틀무기 G)', (0, BB - T, -80), RT, UP, WHITE, exp=(0, -10, -40), note='몸판 밑에 붙어 앞으로 나옴')
for x in (-35, 35): fasten_bolt('04', (x, BT, -75), UP, 2 * T, '윗입술 체결')
FZ = -69.0                                               # 얼굴판의 뒷면 z
for sx, sd in SIDES: corner('04', f'얼굴 꺾쇠 {sd}', (35 * sx, BT, FZ), BK, UP, [F], [N, F], exp=(0, 16, 0))
panel('04', 'frame-m-pcb', '얼굴판 (ㅁ자 PCB)', (0, BT + 19, FZ), RT, FR, exp=(0, 30, -20))
for sx, sd in SIDES:
    f = eye('04', f'눈 {sd}', (25 * sx, BT + 34, FZ - T), FR, [(-10, 0, 0), (10, 0, 0)], exp=(0, 30, -50))
    o = pl(f, (FR, 2.7)); panel('04', 'frame-s3-pcb', f'눈동자 {sd} (소3 PCB)', o, UP, FR, exp=(0, 30, -76), note='세로로 선 눈동자')
    for y in (-10, 10): fasten_bolt('04', pl(o, (UP, y), (FR, T)), FR, T + 2.7, f'눈동자 {sd} 체결', bolt_id=M10)
for sx, sd in SIDES:
    for z in (25, 55): add_spacer('04', (55 * sx, BT + T, z), UP, 40, f'지붕 기둥 {sd}', nut_face=(55 * sx, BB, z), exp=(0, 40, 0)); fasten_bolt('04', (55 * sx, BT + 2 * T + 40, z), UP, T, f'지붕 기둥 {sd} 체결', nut=False)
RF = BT + T + 40
panel('04', 'frame-5x13-pcb', '지붕 (5×13 PCB)', (0, RF, 40), RT, UP, exp=(0, 70, 0))
panel('04', 'battle-g', '지붕 무늬 (배틀무기 G)', (0, RF + T, 30), RT, UP, WHITE, exp=(0, 90, 0))
for x in (-35, 35): fasten_bolt('04', (x, RF + 2 * T, 25), UP, 2 * T, '지붕 무늬 체결')
for sx, sd in SIDES:
    panel('04', 'battle-v', f'앞 덮개 {sd} (배틀무기 V)', (23.8 * sx, BT, -10), (-sx, 0, 0), UP, WHITE, exp=(20 * sx, 50, 0), note='빨간 덮개 두 장이 마주 봄')
    for z in (-15, -5): fasten_bolt('04', (5 * sx, BT + T, z), UP, 2 * T, f'앞 덮개 {sd} 체결')

finish(W,
    wiring=[('M1', '왼쪽 모터 둘', '왼 앞과 왼 뒤 바퀴가 늘 같이 돎'), ('M2', '오른쪽 모터 둘', '오른 앞과 오른 뒤 바퀴'), ('OUT1', '입 서보', '입을 벌리고 다묾'), ('UART', '블루투스 모듈', '스마트폰 조종'), ('BATT', '건전지 케이스', '차대 위 뒤쪽')],
    changes=[
        ('입', '서보 축에 지레를 달고 지레 끝에 아래턱을 붙임. 막대와 경첩이 없어 부품이 적음. 30°까지 벌림'),
        ('아래턱 꺾쇠', 'L자 2×6 하나. 작은 L자는 볼트 네 개의 너트가 모서리에서 부딪힘'),
        ('눈동자', '소7 48mm보다 짧은 소3 PCB를 노란 원판에 세로로 붙임'),
        ('몸통 높이', '차대에서 40. 35에서는 서보와 몸통 판 사이가 모자람'),
        ('바퀴', '버기 바퀴 Ø80. 모터 꺾쇠의 먼 구멍(14 · 24)을 써서 차대와 모터 사이에 9를 비움'),
    ], rules=[], notes=['서보 하나가 지레 끝의 아래턱을 내렸다 올린다'],
    funcs=['`setWheels(왼, 오른)`: 왼쪽 둘과 오른쪽 둘이 굴러간 거리(mm, + = 앞으로)', '`turnFor(각)`: 제자리에서 그 각(°, + = 오른쪽)만큼 도는 데 필요한 `[왼, 오른]` 거리', "`setTurn('jaw', 각)`: 0 = 다문 입, 30 = 다 벌린 입"],
    meta=dict(turns={'jaw': {'axis': 'x', 'sign': -1}}, jawMax=30, allowedPairs=[['servo-digital', 'wheel-guide-30-servo']]), draw=os.environ.get('DRAW') != '0')
