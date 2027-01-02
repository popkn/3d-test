# 등대 생성기 (난이도 1). 배우는 것 = 등대는 불을 껐다 켜지 않는다. 빛을 가리는 판이 돌아서 멀리서 깜빡여 보인다
# 사용법: python3 tools/lighthouse_blueprint.py → lighthouse/BLUEPRINT.md, sheets/*.svg, src/lighthouse/assembly.js
import os
ROBOT, ROBOT_NAME, FILE = 'lighthouse', '빛이 도는 등대', 'lighthouse_blueprint.py'
BT_USE = '조종: 스마트폰 블루투스로 불빛 색과 도는 빠르기 바꾸기'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'turning_robot_lib.py'), encoding='utf-8').read())
S1, S2, S3, S4, S5 = '01', '02', '03', '04', '05'
ROT = 'shade'
# ── 01 바닥: 이음판(옵션 둘)은 옆벽의 꺾쇠가 함께 조인다
base(S1, T)
for sx, sd in SIDES:
    panel(S1, 'frame-option-pcb', f'바닥 이음 {sd} (옵션 PCB 2×4)', (30 * sx, TOP, 0), BK, UP, exp=(0, 14, 0), note='앞뒤 바닥판을 이음')
    for z in (-5, 5): fasten_bolt(S1, (25 * sx, TOP + T, z), UP, 2 * T, f'바닥 이음 {sd} 체결')
# ── 02 탑: 벽 네 장. 옆벽은 이음판 위라 앞뒤 벽보다 1.6 높다. 위의 격자도 같은 차례로 1.6 어긋나 꼭 맞는다
WX, WF = 39.0, 41.4                                   # 옆벽 · 앞뒤 벽의 안쪽 면 (앞뒤는 너트 하나만큼 밖. 모터 귀 자리)
LB = TOP + 14 + 60 + 14; XB = LB + T                  # 세로 띠 · 가로 띠의 밑면
def wall(nm, o, u): panel(S2, 'battle-s', f'탑 벽 {nm} (배틀무기 S)', o, _vcross(u, DN), u, WHITE, exp=_vscale(u, 46), note='아래가 넓은 벽')
for e, nm in ENDS:
    u = (0.0, 0.0, float(e))
    for x in (-15, 15):
        bracket(S2, 'l-frame-2x2', f'{nm}벽 아래 꺾쇠 (L자 2×2)', (x, TOP, WX * e), neg(u), UP)
        fasten_bolt(S2, (x, BOT, 25 * e), DN, T + 1, f'{nm}벽 아래 꺾쇠 체결')
        bracket(S2, 'l-frame-2x2', f'{nm}벽 위 꺾쇠 (L자 2×2)', (x, LB, WX * e), neg(u), DN)
        for y in (TOP + 14, TOP + 74):
            nut_shim(S2, (x, y, WX * e), u, f'{nm}벽 띄움')
            fasten_bolt(S2, (x, y, (WF + T) * e), u, T + 2.4 + 1, f'{nm}벽 체결', bolt_id='bolt-m3x10')
        fasten_bolt(S2, (x, XB + T, 35 * e), UP, 2 * T + 1, f'격자와 {nm}벽 꺾쇠 체결', bolt_id='bolt-m3x10')
    wall(nm, (0, TOP + 46.5, WF * e), u)
for sx, sd in SIDES:
    u = (float(sx), 0.0, 0.0); y0 = TOP + T
    for z in (-15, 15):
        bracket(S2, 'l-frame-2x2', f'{sd}벽 아래 꺾쇠 (L자 2×2)', (WX * sx, y0, z), neg(u), UP)
        fasten_bolt(S2, (35 * sx, BOT, z), DN, 2 * T + 1, f'{sd}벽 아래 꺾쇠 체결', bolt_id='bolt-m3x10')
        fasten_bolt(S2, ((WX + T) * sx, y0 + 14, z), u, T + 1, f'{sd}벽 체결')
    bracket(S2, 'l-frame-2x2', f'{sd}벽 위 꺾쇠 (L자 2×2)', (WX * sx, XB, -15), neg(u), DN)
    fasten_bolt(S2, (35 * sx, XB + T, -15), UP, T + 1, f'격자와 {sd}벽 꺾쇠 체결')
    fasten_bolt(S2, ((WX + T) * sx, y0 + 74, -15), u, T + 1, f'{sd}벽 체결')
    wall(sd, (WX * sx, y0 + 46.5, 0), u)
# ── 03 모터와 난간
for x in (-15, 15): panel(S3, 'frame-s8-pcb', '격자 세로 띠 (소7 78mm PCB)', (x, LB, 0), BK, UP, exp=(0, 16, 0), note='모터 몸통의 양옆')
for z in (-35, -15, 35): panel(S3, 'frame-s8-pcb', '격자 가로 띠 (소7 78mm PCB)', (0, XB, z), RT, UP, exp=(0, 26, 0), note='모터 귀와 난간을 받침')
for x in (-15, 15): fasten_bolt(S3, (x, XB + T, -15), UP, 2 * T, '격자 체결')
m = add(S3, 'dc-motor-130-rs', '빛 가리개 모터 M1 (DC 130rpm)', (0, XB - 24 + 16.5, 10), (20, 33, 60), BLACK, 'servo', '축이 위를 봄', origin=(0, XB - 24, 10), shaft=(0, XB + 15, 0), up=UP, xdir=BK, exp=(0, -50, 0), h='귀 구멍 4곳을 격자의 가로 띠 밑에 볼트 3×10 + 너트')
m['role'] = 'always'; m['drives'] = ROT
for z in (-15, 35):
    for x in (-5, 5): fasten_bolt(S3, (x, XB + T, z), UP, T + 2.4, '모터 귀 체결', bolt_id='bolt-m3x10')
GB = XB + T + 5; GT = GB + 2 * T                      # 난간의 밑면 · 윗면
for sx, sd in SIDES:
    for e, nm in ENDS:
        add_spacer(S3, (25 * sx, XB + T, 35 * e), UP, 5, '난간 받침', nut_face=(25 * sx, XB, 35 * e), exp=(0, 30, 0))
        fasten_bolt(S3, (25 * sx, GB + T, 35 * e), UP, T, '난간 체결', nut=False)
        fasten_bolt(S3, (45 * sx, GT, 45 * e), UP, 2 * T, '난간 모서리 체결')
for e, nm in ENDS: panel(S3, 'battle-g', f'난간 {nm} (배틀무기 G)', (0, GB, 40 * e), RT, UP, WHITE, exp=(0, 40, 16 * e), note='탑 위를 두르는 길')
for sx, sd in SIDES: panel(S3, 'battle-g', f'난간 {sd} (배틀무기 G)', (40 * sx, GB + T, 0), BK, UP, WHITE, exp=(16 * sx, 50, 0))
# ── 04 빛 가리개: 모터 축 → 원판 → 중6 → 부채 두 장
RY = XB + 20; RT_ = RY + T
disc30(S4, '가리개 원판', (0, RY, 0), UP, RT, ROT, (0, 20, 0))
panel(S4, 'frame-m6-pcb', '가리개 받침판 (중6 PCB)', (0, RY, 5), BK, UP, exp=(0, 34, 0), group=ROT, note='5만큼 밀어 원판의 구멍에 맞춤')
fasten_tapping(S4, (0, RT_, 0), UP, '가리개 축 고정', group=ROT)
for z in (-10, 10): fasten_bolt(S4, (0, RT_, z), UP, T + 2.7, '가리개 원판 체결', bolt_id='bolt-m3x10', group=ROT)
for e, nm in ENDS:
    u = (0.0, 0.0, float(e))
    for x in (-5, 5):
        add(S4, 'l-frame-2x1', f'{nm} 부채 꺾쇠 (L자 2×1)', (x, RT_ + 9, 20 * e), (8, 18, 8), METAL, note='긴 다리를 세움', origin=(x, RT_, 24 * e), xdir=DN, up=neg(u), exp=(0, 44, 0), h='볼트 3×6으로 두 판을 직각으로 이음')['group'] = ROT
        fasten_bolt(S4, (x, RY, 20 * e), DN, T + 1, f'{nm} 부채 꺾쇠 체결', group=ROT)
        fasten_bolt(S4, (x, RT_ + 14, (24 + T) * e), u, T + 1, f'{nm} 부채 체결', group=ROT)
    panel(S4, 'battle-u', f'빛 가리개 부채 {nm} (배틀무기 U)', (0, RT_ + 14 + 15.5, 24 * e), _vcross(u, DN), u, WHITE, exp=(0, 50, 30 * e), group=ROT, note='빛을 가리는 판')
# ── 05 등실과 지붕
C = GT + 70                                           # 천장의 밑면
for sx, sd in SIDES:
    for e, nm in ENDS:
        add_spacer(S5, (35 * sx, GT, 35 * e), UP, 40, '등실 기둥 아래', nut_face=(35 * sx, GB, 35 * e), exp=(0, 40, 0))
        add_spacer(S5, (35 * sx, GT + 40, 35 * e), UP, 30, '등실 기둥 위', exp=(0, 60, 0))
        fasten_bolt(S5, (35 * sx, C + T, 35 * e), UP, T, '천장 체결', nut=False)
for e, nm in ENDS:
    panel(S5, 'frame-s8-pcb', f'천장 띠 {nm} (소7 78mm PCB)', (0, C, 35 * e), RT, UP, exp=(0, 70, 0))
    for x in (-5, 5): fasten_bolt(S5, (x, C + 2 * T, 35 * e), UP, 2 * T, '천장 가운데판 체결')
panel(S5, 'frame-mid-pcb', '천장 가운데판 (중프레임 PCB)', (0, C + T, 0), BK, UP, exp=(0, 80, 0))
add(S5, 'rgb-led-bright', '등대 불빛 (RGB LED)', (-1, C + T - 10, 0), (22, 20, 18), WHITE, note='천장 가운데에 매닮. 돌지 않음', origin=(0, C + T, 0), xdir=LT, up=DN, exp=(0, -24, 0), use='등대 불빛: 가리개 안에서 늘 켜 둠', h='클립을 천장 가운데판에 끼움')
K = C + 2 * T + 30; K2 = K + 1 + T + 5                 # 아래 지붕 꺾쇠의 밑면 · 위 지붕 꺾쇠의 밑면
# 이웃한 잎은 부채꼴 사이의 빈 곳이 엇갈린다. 상자 검사는 겹친다고 나오지만 실제 모양끼리 만나는 삼각형은 0 (TRACK.allowedPairs)
def petal(h, fy, nm):
    """60° 지붕 잎: h = 바깥쪽, fy = 꺾인 선의 높이"""
    f = (19 * h[0], fy, 19 * h[2]); d = (C60 * h[0], -S60, C60 * h[2]); n = (S60 * h[0], C60, S60 * h[2]); l = (abs(h[2]), 0.0, abs(h[0]))
    for a in (-5, 5):
        q = pl(f, (l, a))
        bracket(S5, 'l-frame-120-2x2', f'지붕 {nm} 꺾쇠 (120도 L자)', q, neg(h), DN, exp=(0, 80, 0))
        nut_shim(S5, pl(q, (d, 4)), n, f'지붕 {nm} 띄움')
        fasten_bolt(S5, pl(q, (d, 4), (n, T + 2.4)), n, T + 2.4, f'지붕 {nm} 체결', nut=False, bolt_id='bolt-m3x6')
    panel(S5, 'battle-u', f'지붕 {nm} (배틀무기 U)', pl(f, (d, 19.5), (n, 2.4)), _vcross(n, neg(d)), n, WHITE, exp=(40 * h[0], 90, 40 * h[2]), note='60°로 기운 지붕')
for x in (-5, 5):
    for z in (-15, 15):
        add_spacer(S5, (x, K, z), DN, 30, '지붕 기둥', exp=(0, 76, 0), note='나사 쪽이 위')
        fasten_bolt(S5, (x, C + T, z), DN, T, '지붕 기둥 아래 체결', nut=False)
        fasten_nut(S5, (x, K + 1 + T, z), DN, '지붕 아래판 고정')
    for z in (-5, 5):
        add_spacer(S5, (x, K + 1 + T, z), UP, 5, '지붕 사이 기둥', nut_face=(x, K, z), exp=(0, 100, 0))
        fasten_bolt(S5, (x, K2 + 1 + T, z), UP, T + 1, '지붕 위판 체결', nut=False)
for e, nm in ENDS: petal((0.0, 0.0, float(e)), K + 1, nm)
panel(S5, 'frame-option-pcb', '지붕 아래판 (옵션 PCB 2×4)', (0, K + 1, 0), BK, UP, exp=(0, 92, 0))
for sx, sd in SIDES:
    petal((float(sx), 0.0, 0.0), K2 + 1, sd)
    for z in (-5, 5): fasten_bolt(S5, (15 * sx, K2 + 1 + T, z), UP, T, f'지붕 {sd} 꺾쇠 체결', nut=False)
panel(S5, 'frame-option-pcb', '지붕 위판 (옵션 PCB 2×4)', (0, K2 + 1, 0), RT, UP, exp=(0, 110, 0))

def order(p):
    """바닥과 지붕은 받치는 것부터, 나머지는 낮은 것부터"""
    if p['sheet'] == S1: return base_order(p)
    if p['sheet'] == S5: return by_name(p, '등실 기둥 아래', '등실 기둥 위', '천장 띠', '천장 가운데', '등대 불빛', '지붕 기둥', '지붕 앞 꺾쇠', '지붕 뒤 꺾쇠', '지붕 아래판', '지붕 앞', '지붕 뒤', '지붕 사이', '지붕 왼 꺾쇠', '지붕 오른 꺾쇠', '지붕 위판')
    return p['c'][1] - p['s'][1] / 2
finish([(S1, '바닥과 전기 부품'), (S2, '탑'), (S3, '모터와 난간'), (S4, '빛 가리개'), (S5, '등실과 지붕')],
       order,
       [('M1', '빛 가리개 모터 (DC 130)', '부채 두 장을 돌림'), ('OUT 1', 'RGB LED', '등대 불빛. 늘 켜 둠'), ('UART', '블루투스 모듈', '스마트폰 조종'), ('BATT', 'AA 배터리케이스 × 1', '6 V')], [],
       lambda v: [('2 모터', 'DC 1개. 부채 두 장만 도는 가벼운 장치(`always`)라 2.6의 "모터 2개"에 들지 않음', v['bom']['dc-motor-130-rs'] == 1), ('7.1 센서', '없음. LED 하나는 등대의 불', True),
                  ('가리개 무게', f"{v['spin'][ROT][0]:.0f} g. 세로 축으로 돌아 모터가 드는 힘이 거의 없음", v['spin'][ROT][0] < 60)],
       {'shadeTop': round(RT_ + 54), 'lamp': [0, C + T - 11, 0], 'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['battle-u', 'battle-u']]},
       {ROT: (0, RY, 0)},
       ['탑: 아래가 넓은 벽 네 장. 옆벽은 바닥 이음판 위에, 앞뒤 벽은 바닥판 위에 서서 높이가 1.6 다르고, 위의 격자도 두 층이라 꼭 맞는다.', '모터: 탑 안 꼭대기에 축을 위로 세워 격자에 매단다.', '불빛: 천장 가운데에 매달려 돌지 않는다. 그 둘레를 부채 두 장이 돈다. 전선이 꼬이지 않는다.', '지붕: 120° 꺾쇠로 60° 기운 잎 네 장. 두 높이로 나누어 꺾쇠끼리 부딪히지 않는다.'],
       '등대의 불은 늘 켜져 있고, 불을 가리는 판이 돌아서 멀리서는 깜빡여 보인다')
