# 상어 로봇 설계 생성기 (난이도 1)
#   배우는 것 = 상어는 꼬리를 옆으로 저어 헤엄친다 (범고래는 위아래). 서보 하나가 지렛대인 윗턱을 바로 여닫는다
# 사용법: python3 tools/shark_blueprint.py → shark/BLUEPRINT.md, src/shark/assembly.js
import os
RID, ROBOT_NAME = 'shark', '상어 로봇'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pivot_blueprint_lib.py'), encoding='utf-8').read())

# ── 기준 치수
AXLE, TRACK_X, WZ = 25.0, 59.0, 70.0                     # 바퀴 축의 높이, 바퀴 가운데 x, 앞뒤 바퀴 축 z
BOT = AXLE + 19.0; TOP = BOT + T                         # 차대 밑면 · 윗면. 모터 받침의 아래 두 구멍에 모터 귀가 맞는 높이
S1, S2, S3, S4, S5 = '01', '02', '03', '04', '05'
# ═══════════════════════════════════════════════════════════════════════
# ── 01 차대와 바퀴
# ═══════════════════════════════════════════════════════════════════════
for e, nm in ((-1, '앞'), (1, '뒤')): panel(S1, 'frame-main-pcb', f'차대 {nm} (메인 PCB 8×12)', (0, BOT, 60 * e), BK, UP, exp=(0, 0, 18 * e), note='긴 쪽이 앞뒤. 두 장을 앞뒤로 이음')
panel(S1, 'frame-mid-pcb', '차대 이음 (중프레임 PCB)', (0, TOP, 0), RT, UP, exp=(0, 14, 0), note='이음매를 따라 얹어 두 차대를 이음')
for sx, sd in SIDES:
    panel(S1, 'battle-t', f'가슴지느러미 {sd} (배틀무기 T)', (60.4 * sx, BOT - (T if sx < 0 else 0), 3.8), FR, UP if sx < 0 else DN, WHITE, exp=(20 * sx, -24, 0), note='옆으로 펼쳐 뒤로 젖힌 지느러미')
    for z in (-5, 5): fasten_bolt(S1, (35 * sx, TOP + T, z), UP, 3 * T, f'차대 이음 · 가슴지느러미 {sd} 체결')
WHEELS = {}
for e, fb in ((-1, '앞'), (1, '뒤')):
    for sx, sd in SIDES:
        nm = f'{sd} {fb}'; g = f'wheel{"F" if e < 0 else "R"}{"L" if sx < 0 else "R"}'; port = 'M1' if sx < 0 else 'M2'
        for z in (55 * e, 105 * e):
            add(S1, 'motor-frame-3x3', f'{nm} 모터 받침 (모터프레임 3×3)', (25 * sx, BOT - 14, z), (28, 28, 8), METAL, note='가로 다리는 차대 밑, 세운 다리에 모터 귀', origin=(39 * sx, BOT, z), xdir=(sx, 0, 0), up=DN, exp=(0, -14, 0), h='차대 밑에 볼트로 달고, 세운 다리에 모터 귀를 조임')
            for x in (15, 25):
                k = 1 if (x * sx, z) == (-15, -55) else 0          # 이 볼트는 턱 축 받침의 꺾쇠도 함께 조임
                fasten_bolt(S1, (x * sx, TOP + k, z), UP, T + 1 + k, f'{nm} 모터 받침 체결')
            for y in (AXLE - 5, AXLE + 5): fasten_bolt(S1, (41.4 * sx, y, z), (sx, 0, 0), 3.4, f'{nm} 모터 귀 체결')
        m = add(S1, 'dc-motor-130-rs', f'{nm} 모터 {port} (DC 130rpm)', (33.9 * sx, AXLE, 80 * e), (33, 20, 40), BLACK, 'servo', '누워서 축이 바깥을 봄', origin=(17.4 * sx, AXLE, 80 * e), shaft=(57.6 * sx, AXLE, WZ * e), up=(sx, 0, 0), xdir=(0, 0, e), exp=(20 * sx, -10, 0), h='귀 구멍 4곳을 모터 받침의 세운 다리에 볼트 3×6 + 너트')
        m['role'] = g
        add(S1, 'wheel-50-set', f'{nm} 바퀴 (바퀴 Ø50 세트)', (TRACK_X * sx, AXLE, WZ * e), (14, 50, 50), BLACK, 'disc', '모터 축에 바로 끼움', axis=0, origin=(TRACK_X * sx, 0, WZ * e), xdir=(0, 0, -sx), up=UP, exp=(44 * sx, -10, 0), group=g, h='모터 축에 끼우고 가운데 볼트 2.6×10')
        fasten_tapping(S1, ((TRACK_X + 7) * sx, AXLE, WZ * e), (sx, 0, 0), f'{nm} 바퀴 축 고정', group=g)
        WHEELS[g] = [TRACK_X * sx, AXLE, WZ * e]
# ═══════════════════════════════════════════════════════════════════════
# ── 02 전기 부품
# ═══════════════════════════════════════════════════════════════════════
add(S2, 'battery-case-4aa', '건전지 (배터리케이스 AA 4개)', (0, BOT - 9.4, 0), (58, 18.8, 79.6), BLACK, note='차대 밑 가운데에 거꾸로. 무거운 것을 낮게', origin=(0, BOT, 0), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 차대에 볼트 3×10 + 너트')
for sx in (-1, 1):
    for z in (-35, 35): fasten_bolt(S2, (15 * sx, TOP, z), UP, T + 2.5, '건전지 체결', bolt_id=M10)
CX, CZ, CB = -2.5, 2.5, TOP + 5                           # CPU 가운데와 밑면
for x, z in ((25, -35), (25, 35), (-25, -35)):
    fasten_bolt(S2, (x, BOT, z), DN, T, 'CPU 받침 체결', nut=False)
    add_spacer(S2, (x, CB, z), DN, 5, 'CPU 받침', exp=(0, 10, 0), note='나사 쪽이 위. 밑에서 볼트로 조임')
    fasten_nut(S2, (x, CB + T, z), DN, 'CPU 고정')
add(S2, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (CX, CB + 6.75, CZ), (61, 13.5, 81), GREEN, note='몸통 안 가운데', origin=(CX, CB, CZ), xdir=BK, up=UP, exp=(0, 26, 0), h='받침 셋의 나사에 끼움')
# ═══════════════════════════════════════════════════════════════════════
# ── 03 입 (서보 하나가 윗턱을 바로 여닫음)
#    서보 축과 왼쪽 후크가 한 줄(y YH, z ZH)에 있다. 조립 자세 = 윗턱이 수평
# ═══════════════════════════════════════════════════════════════════════
YH, ZH, GD = TOP + 19, -80.0, 19.0                        # 턱 축의 높이와 z, 서보 원판의 바깥 면 x
SJ = YH + 14; J = 'jaw'                                   # 윗턱 밑면
for z in (-95, -45):
    add(S3, 'motor-frame-3x3', '턱 서보 받침 (모터프레임 3×3)', (-15, TOP + 14, z), (28, 28, 8), METAL, origin=(-1, TOP, z), xdir=RT, up=UP, exp=(0, 14, 0), note='세운 다리에 서보 귀', h='차대 윗면에 볼트 3×6 + 너트')
    for x in (-5, -15): fasten_bolt(S3, (x, BOT, z), DN, T + 1, '턱 서보 받침 체결')
    for y in (YH - 5, YH + 5): fasten_bolt(S3, (-1, y, z), RT, 3.4, '턱 서보 귀 체결')
servo(S3, '턱 서보 OUT1', (-26, YH, ZH + 10), RT, BK, (-40, 20, 0), '귀 구멍 4곳을 받침의 세운 다리에 볼트 3×6 + 너트')
for z in (-65, -55):
    leg(S3, 'l-frame-2x2', '턱 왼쪽 축 받침 꺾쇠', (-29, TOP, z), RT, UP, exp=(0, 14, 0))
    if z == -65: fasten_bolt(S3, (-15, BOT, z), DN, T + 1, '턱 왼쪽 축 받침 꺾쇠 체결')
    fasten_bolt(S3, (-28, TOP + 14, z), RT, 1 + 2 * T, '턱 왼쪽 축 받침 체결')
panel(S3, 'frame-s3-pcb', '턱 왼쪽 축 받침 띄움 (소3 PCB)', (-29, TOP + 14, -55), BK, LT, exp=(-8, 14, 0), note='왼 팔의 두께만큼 띄움')
panel(S3, 'frame-m6-pcb', '턱 왼쪽 축 받침 (중6 PCB)', (-30.6, YH, ZH), BK, LT, exp=(-18, 14, 0), note='가운데 구멍에 왼 팔을 후크로 끼움')
add(S3, 'wheel-guide-30-servo', '턱 허브 (휠가이드 서보)', (GD - 4, YH, ZH), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=(GD, YH, ZH), xdir=UP, up=LT, exp=(10, 0, 0), group=J, h='서보 출력축에 끼움')
for z in (ZH - 10, ZH + 10): fasten_bolt(S3, (GD - 2.7, YH, z), LT, 2.7 + T, '턱 허브 체결', group=J)
fasten_tapping(S3, (GD + T, YH, ZH), RT, '턱 허브 축 고정', group=J)
ZR, ZF = ZH - 30, ZH - 100                                # 윗턱의 뒤 구멍 줄, 팔의 맨 앞 구멍
for sx, sd, xi, zc in ((-1, '왼', -29.0, ZH - 55), (1, '오른', GD, ZH - 45)):
    u = (float(sx), 0, 0)
    panel(S3, 'frame-s12-pcb', f'턱 팔 {sd} (소12 PCB)', (xi, YH, zc), FR, u, exp=(16 * sx, 0, -10), group=J, note='축에서 앞으로 뻗어 윗턱을 받침')
    if sx > 0: leg(S3, 'l-frame-2x2', '윗턱 뒤 꺾쇠', (xi, SJ, ZR), neg(u), DN, exp=(0, 10, -20), group=J)     # 왼쪽은 축 받침이 있어 볼트를 둘 자리가 없음
    if sx > 0: fasten_bolt(S3, (xi + T * sx, YH, ZR), u, T + 1, f'턱 팔 {sd} 체결', group=J)
    if sx > 0: fasten_bolt(S3, (15 * sx, SJ + T, ZR), UP, T + 1, '윗턱 뒤 체결', group=J)
    bracket(S3, 'l-frame-2x2', f'앞 이빨 받침 꺾쇠 {sd} (L자 2×2)', (xi, YH, ZF - 4), BK, neg(u), exp=(0, 0, -30), group=J)
    for z in (ZF, ZF + 10): fasten_bolt(S3, (xi + T * sx, YH, z), u, T + 1, f'앞 이빨 받침 꺾쇠 {sd} 체결', group=J)
    leg(S3, 'l-frame-2x1', f'윗턱 앞 꺾쇠 {sd}', (15 * sx, SJ, ZF - 4), BK, DN, exp=(0, 10, -34), group=J)
    fasten_bolt(S3, (15 * sx, SJ + T, ZF + 10), UP, T + 1, '윗턱 앞 체결', group=J)
    fasten_bolt(S3, (15 * sx, SJ - 4, ZF - 4 - T), FR, T + 1, '윗턱 앞 꺾쇠 체결', group=J)
hook(S3, '턱 왼쪽 관절', (-29, YH, ZH), RT, group=J)
panel(S3, 'frame-m6-pcb', '앞 이빨 받침 (중6 PCB)', (0, SJ - 9, ZF - 4), RT, FR, exp=(0, 0, -44), group=J, note='두 팔과 윗턱을 앞에서 이음')
fasten_bolt(S3, (-15, YH, ZF - 4 - T), FR, T + 1, '앞 이빨 받침 체결', group=J)
TC = YH - 15.5                                            # 세운 이빨의 가운데 높이
panel(S3, 'battle-u', '윗니 앞 (배틀무기 U)', (0, TC, ZF - 4 - T), RT, FR, WHITE, exp=(0, -10, -64), group=J, note='아래로 뾰족한 이빨')
fasten_bolt(S3, (5, YH, ZF - 4 - 2 * T), FR, 2 * T + 1, '윗니 앞 체결', group=J); fasten_bolt(S3, (-5, YH, ZF - 4 - 2 * T), FR, 2 * T, '윗니 앞 체결', group=J)
ZT = ZH - 75
panel(S3, 'battle-u', '윗니 왼 (배틀무기 U)', (-39 - T, TC, ZT), FR, LT, WHITE, exp=(-50, -10, -10), group=J)
panel(S3, 'battle-u', '윗니 오른 (배틀무기 U)', (GD + T + 20, TC, ZT), BK, RT, WHITE, exp=(50, -10, -10), group=J)
for z in (ZT - 5, ZT + 5):
    for sx, sd, x, L in ((-1, '왼', -29 - T, 10), (1, '오른', GD + T, 20)):
        add_spacer(S3, (x, YH, z), (sx, 0, 0), L, f'윗니 {sd} 받침', nut_face=(x - T * sx, YH, z), exp=(28 * sx, 0, -10), group=J, note='이빨이 차대 바깥으로 지나가게 벌림')
        fasten_bolt(S3, (x + (L + T) * sx, YH, z), (sx, 0, 0), T, f'윗니 {sd} 체결', nut=False, group=J)
panel(S3, 'battle-s', '윗턱 (배틀무기 S)', (0, SJ, ZH - 62.5), RT, UP, WHITE, exp=(0, 34, -20), group=J, note='앞이 좁은 주둥이')
panel(S3, 'frame-half-pcb', '아래턱 (반판 PCB 6×8)', (0, TOP, -140), RT, UP, exp=(0, 8, -40), note='차대 앞으로 60 나옴')
for x in (-5, 5): fasten_bolt(S3, (x, TOP + T, -105), UP, 2 * T, '아래턱 체결')
for x in (-25, 25): fasten_bolt(S3, (x, TOP + T, -115), UP, 2 * T, '아래턱 체결')
panel(S3, 'battle-u', '아랫니 (배틀무기 U)', (0, TOP + T, -150.5), RT, UP, WHITE, exp=(0, 18, -56), note='앞으로 뾰족한 이빨')
for x in (-5, 5): fasten_bolt(S3, (x, TOP + 2 * T, -135), UP, 2 * T, '아랫니 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 04 몸통
# ═══════════════════════════════════════════════════════════════════════
ZB, YW, DK = -30.0, TOP + 19, TOP + 38                    # 몸통 가운데 z, 옆벽 가운데 높이, 등판 밑면
for sx, sd in SIDES:
    u = (float(sx), 0, 0); xo = 39 * sx
    for z in (-25, 15):
        leg(S4, 'l-frame-2x2', f'옆벽 아래 꺾쇠 {sd}', (xo, TOP, z), neg(u), UP, exp=(0, 10, 0))
        fasten_bolt(S4, (25 * sx, BOT, z), DN, T + 1, f'옆벽 아래 꺾쇠 {sd} 체결')
        fasten_bolt(S4, (xo + 2 * T * sx, TOP + 4, z), u, 2 * T + 1, f'옆벽 · 배 무늬 {sd} 체결')
    panel(S4, 'frame-5x13-pcb', f'옆벽 {sd} (프레임 5×13 PCB)', (xo, YW, ZB), BK, u, exp=(30 * sx, 10, 0))
    panel(S4, 'battle-g', f'배 무늬 {sd} (배틀무기 G)', (xo + T * sx, TOP + 9, ZB), BK, u, WHITE, exp=(46 * sx, 10, 0), note='상어의 흰 배')
    fasten_bolt(S4, (xo + 2 * T * sx, TOP + 4, -75), u, 2 * T, f'배 무늬 {sd} 체결')
    for z in (-75, -55):
        add_spacer(S4, (xo + T * sx, YW + 5, z), u, 7, f'눈 받침 {sd}', nut_face=(xo, YW + 5, z), exp=(44 * sx, 10, 0), note='휠가이드 뒤의 허브가 들어갈 자리')
        fasten_bolt(S4, (xo + (T + 10) * sx, YW + 5, z), u, 3, f'눈 {sd} 체결', nut=False)
    add(S4, 'wheel-guide-40-yellow', f'눈 {sd} (휠가이드 Ø40 노랑)', (xo + 7 * sx, YW + 5, -65), (8, 40.6, 40.6), YELLOW, 'disc', '노란 눈', axis=0, origin=(xo + (T + 7.3) * sx, YW + 5, -65), xdir=UP, up=u, exp=(64 * sx, 10, 0), h='볼트 2개로 고정')
    for z in (-75, 25):
        leg(S4, 'l-frame-2x2', f'등판 꺾쇠 {sd}', (xo, DK, z), neg(u), DN, exp=(0, 20, 0))
        fasten_bolt(S4, (xo + T * sx, DK - 4, z), u, T + 1, f'옆벽 {sd} · 등판 꺾쇠 체결')
        fasten_bolt(S4, (25 * sx, DK + T, z), UP, T + 1, '등판 체결')
add(S4, 'bt-module', '블루투스 (블루투스 모듈)', (0, DK - 4.75, 4), (48, 9.5, 28), BLUE, note='등판 밑', origin=(0, DK, 4), xdir=RT, up=DN, exp=(0, 30, 0), use='조종: 스마트폰 블루투스로 헤엄치기 · 입 · 꼬리 조작', h='구멍 2곳에 볼트 3×10 + 너트')
for x in (-15, 15): fasten_bolt(S4, (x, DK + T, 15), UP, 2 * T, '블루투스 체결', bolt_id=M10)
panel(S4, 'frame-main-pcb', '등판 (메인 PCB 8×12)', (0, DK, ZB), BK, UP, exp=(0, 44, 0))
ZD = -20.0
leg(S4, 'l-frame-6x6', '등지느러미 꺾쇠', (1, DK + T, ZD), RT, UP, exp=(0, 56, 0))
panel(S4, 'battle-t', '등지느러미 (배틀무기 T)', (1 - T, DK + T + 31.4, ZD + 3.8), FR, RT, WHITE, exp=(-10, 74, 0), note='물 위로 솟는 지느러미')
for z in (ZD - 5, ZD + 5):
    fasten_bolt(S4, (5, DK, z), DN, T + 1, '등지느러미 꺾쇠 체결')
    fasten_bolt(S4, (1 - T, DK + T + 14, z), LT, T + 1, '등지느러미 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 05 꼬리 (서보 하나가 꼬리를 옆으로 저음)
# ═══════════════════════════════════════════════════════════════════════
ZC, ZP, K = 80.0, 70.0, 'tail'                            # 꼬리 서보의 가운데 z, 꼬리 축 z
TY = TOP + 45                                             # 꼬리대 밑면 = 서보 원판 윗면
for z in (ZC - 25, ZC + 25):
    for x in (-5, 5):
        add_spacer(S5, (x, TOP, z), UP, 20, '꼬리 서보 기둥', nut_face=(x, BOT, z), exp=(0, 14, 0))
        fasten_bolt(S5, (x, TOP + 24, z), UP, T + 2.4, '꼬리 서보 귀 체결', nut=False, bolt_id=M10)
    panel(S5, 'frame-s4-pcb', '꼬리 서보 받침 (소4 PCB)', (0, TOP + 20, z), RT, UP, exp=(0, 24, 0), note='귀의 높이를 맞춤')
servo(S5, '꼬리 서보 OUT2', (0, TOP, ZC), UP, BK, (0, 50, 0), '귀 구멍 4곳을 기둥 위에 볼트 3×10')
add(S5, 'wheel-guide-30-servo', '꼬리 허브 (휠가이드 서보)', (0, TY - 4, ZP), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=(0, TY, ZP), xdir=RT, up=DN, exp=(0, 64, 0), group=K, h='서보 출력축에 끼움')
panel(S5, 'frame-m16-pcb', '꼬리대 (중16 PCB)', (0, TY, ZP + 35), BK, UP, exp=(0, 74, 0), group=K, note='꼬리의 등뼈')
fasten_tapping(S5, (0, TY + T, ZP), UP, '꼬리 허브 축 고정', group=K)
fasten_bolt(S5, (0, TY + T, ZP + 10), UP, 2.7 + T, '꼬리 허브 체결', group=K)
fasten_bolt(S5, (0, TY + 2 * T, ZP - 10), UP, 2.7 + 2 * T, '꼬리 허브 · 꼬리 등 받침 체결', group=K)
fasten_bolt(S5, (0, TY + 2 * T, ZP + 50), UP, 2 * T, '꼬리 등 받침 체결', group=K)
YS = TY + 2 * T + 2.4
for z in (ZP - 10, ZP + 50):
    panel(S5, 'frame-s7-pcb', '꼬리 등 받침 (소7 68mm PCB)', (0, TY + T, z), RT, UP, exp=(0, 84, 0), group=K)
    for x in (-15, 15):
        fasten_nut(S5, (x, YS, z), UP, '꼬리 등 띄움', group=K)
        if z < ZP: fasten_bolt(S5, (x, TY + T, z), DN, 2 * T + 2.4, '꼬리 등 체결', bolt_id=M10, group=K)     # 밑이 허브라 얇은 머리를 밑에
        else: fasten_bolt(S5, (x, YS + T, z), UP, 2 * T + 2.4, '꼬리 등 체결', bolt_id=M10, group=K)
panel(S5, 'battle-s', '꼬리 등 (배틀무기 S)', (0, YS, ZP + 22.5), LT, UP, WHITE, exp=(0, 100, 0), group=K, note='뒤로 갈수록 좁은 몸')
ZF2 = ZP + 95
leg(S5, 'l-frame-6x6', '꼬리지느러미 위 꺾쇠', (4, TY + T, ZF2), LT, UP, exp=(0, 84, 20), group=K)
leg(S5, 'l-frame-6x6', '꼬리지느러미 아래 꺾쇠', (4, TY, ZF2), LT, DN, exp=(0, 54, 20), group=K)
panel(S5, 'battle-t', '꼬리지느러미 위 (배틀무기 T)', (4, TY + T + 31.4, ZF2 + 3.8), FR, RT, WHITE, exp=(20, 104, 30), group=K, note='세로로 선 상어 꼬리')
panel(S5, 'battle-t', '꼬리지느러미 아래 (배틀무기 T)', (4 + T, TY - 31.4, ZF2 + 3.8), FR, LT, WHITE, exp=(20, 34, 30), group=K)
for z in (ZF2 - 5, ZF2 + 5):
    fasten_bolt(S5, (0, TY + T + 1, z), UP, T + 2, '꼬리지느러미 꺾쇠 체결', group=K)
    fasten_bolt(S5, (4 + T, TY + T + 14, z), RT, T + 1, '꼬리지느러미 위 체결', group=K)
    fasten_bolt(S5, (4 + T, TY - 14, z), RT, T + 1, '꼬리지느러미 아래 체결', group=K)

# ═══════════════════════════════════════════════════════════════════════
# ── 검증 · 쓰기
# ═══════════════════════════════════════════════════════════════════════
MOVING = ('jaw', 'tail')
order_parts(MOVING)
bom = Counter(p['id'] for p in P)
M_ALL, CG_X, CG_Y, CG_Z = mass_cg(P)
MJ, _, _, JZ = mass_cg([p for p in P if p.get('group') == 'jaw']); MT, _, _, TZ = mass_cg([p for p in P if p.get('group') == 'tail'])
JAW_F = MJ / 1000 * (ZH - JZ) / 10                                       # 윗턱을 드는 힘 (kg·cm)
TAIL_I = sum(part_mass(p) / 1000 * ((p['c'][2] - ZP) / 1000) ** 2 for p in P if p.get('group') == 'tail')
TAIL_F = TAIL_I * math.radians(20) * (2 * math.pi * 1.0) ** 2 * 10.2   # 1초에 한 번, ±20°로 저을 때 (kg·cm)
SCRUB = 0.8 * M_ALL / 1000 * (2 * WZ) / (4 * 2 * TRACK_X) * 2.5        # 제자리에서 돌 때 모터 하나의 힘 (마찰 0.8)
TIP_S = math.atan((TRACK_X - abs(CG_X)) / CG_Y) / DEG; TIP_F = math.atan((WZ + CG_Z) / CG_Y) / DEG; TIP_B = math.atan((WZ - CG_Z) / CG_Y) / DEG
LOWEST = min(p['c'][1] - p['s'][1] / 2 for p in P if not p['id'].startswith(('wheel-50', 'bolt', 'nut')))
finish(
    OrderedDict([(S1, '차대와 바퀴'), (S2, '전기 부품'), (S3, '입'), (S4, '몸통'), (S5, '꼬리')]),
    {
        'wheels': WHEELS, 'wheelR': 25.0, 'halfTrack': TRACK_X,
        'pivots': {'jaw': [0, YH, ZH], 'tail': [0, TY, ZP]},
        'jaw': {'minDeg': -6, 'maxDeg': 24}, 'tail': {'minDeg': -20, 'maxDeg': 20},
        # 소12와 배틀무기 U: U의 네모 테두리만 겹침 (뾰족한 날 사이의 빈 곳)
        'allowedPairs': [['dc-motor-130-rs', 'wheel-50-set'], ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s12-pcb'], ['s-hook-35', 'frame-m6-pcb'], ['frame-s12-pcb', 'battle-u']],
    },
    [
        ('0장 기본 차체', '메인 프레임 2장을 앞뒤로 이음. 등판까지 3장', bom['frame-main-pcb'] == 3),
        ('2장 모터', 'DC 4 · 서보 2. 바퀴 넷 모두 모터 축에 바로 끼움', bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['wheel-50-set'] == 4),
        ('3.1 5×13 프레임 · 3.2 경첩', f"{bom['frame-5x13-pcb']}개 · 0개", bom['frame-5x13-pcb'] <= 4),
        ('7.1 센서', '없음 (기능에 필요하지 않음)', not any(k.startswith('sensor') for k in bom)),
        ('윗턱을 드는 힘', f'{JAW_F:.2f} kg·cm (윗턱 {MJ:.0f} g, 서보 4의 절반 안쪽)', JAW_F < 2),
        ('꼬리를 젓는 힘', f'{TAIL_F:.2f} kg·cm (꼬리 {MT:.0f} g, 1초에 한 번)', TAIL_F < 2),
        ('제자리에서 도는 힘', f'모터 하나에 {SCRUB:.2f} kg·cm', SCRUB < 1),
        ('넘어지지 않기', f'옆 {TIP_S:.0f}°, 앞 {TIP_F:.0f}°, 뒤 {TIP_B:.0f}°까지', min(TIP_S, TIP_F, TIP_B) > 35),
        ('바닥과의 틈', f'{LOWEST:.1f}', LOWEST > 5),
    ],
    [
        ('M1', '왼쪽 모터 둘', '왼 앞과 왼 뒤 바퀴'), ('M2', '오른쪽 모터 둘', '오른 앞과 오른 뒤 바퀴. 마주 보므로 앞으로 갈 때 도는 쪽은 반대'),
        ('OUT1', '턱 서보', '윗턱을 여닫음'), ('OUT2', '꼬리 서보', '꼬리를 옆으로 저음'), ('UART', '블루투스', '스마트폰 조종'), ('전원', '건전지', 'AA 4개'),
    ],
    ['상어는 꼬리를 **옆으로** 저어 헤엄치고, 범고래는 위아래로 젓습니다. 윗턱은 왼쪽이 후크, 오른쪽이 서보 축에 달린 지렛대입니다.'],
    ['- `setJaw(각)`: 윗턱. 0 = 수평, −6 = 다묾, 24 = 가장 크게 벌림', '- `setTail(각)`: 꼬리. ±20, + = 위에서 볼 때 시계 반대쪽', '- `setWheels(왼, 오른)`: 바퀴가 굴러간 거리(mm, + = 앞으로). 달리는 길은 어댑터가 `root`를 옮겨 만듦'],
)
