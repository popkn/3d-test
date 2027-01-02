# 바람개비 꽃밭 설계도면 생성기 (난이도 1). 배우는 것 = 센서가 신호를 주면 모터가 돈다
# 사용법: python3 tools/pinwheel_garden_blueprint.py → pinwheel-garden/BLUEPRINT.md, sheets/*.svg, src/pinwheel-garden/assembly.js
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RID, ROBOT_NAME = 'pinwheel-garden', '바람개비 꽃밭'
exec(open(os.path.join(ROOT, 'tools', 'lib', 'easy_head.py'), encoding='utf-8').read())

SIDES = ((1, '왼'), (-1, '오른'))                       # 꽃밭은 앞에서 보는 사람의 왼쪽 · 오른쪽으로 부른다
BASE = 30.0; TOP = BASE + T                              # 꽃밭 바닥판의 밑면 · 윗면
# ═════ 01 꽃밭 바닥
for sx, sd in SIDES: panel(S1, 'frame-main-pcb', f'바닥판 {sd} (메인 PCB 8×12)', (40 * sx, BASE, 0), BK, UP, exp=(18 * sx, 0, 0), note='긴 쪽이 앞뒤')
for s, nm in ((-1, '앞'), (1, '뒤')):
    panel(S1, 'frame-option-pcb', f'바닥판 이음 {nm} (옵션 PCB 2×4)', (0, TOP, 50 * s), RT, UP, exp=(0, 14, 0), note='두 바닥판에 걸침')
    for x in (-15, 15):
        for z in ((-45,) if s < 0 else (45, 55)): fasten_bolt(S1, (x, TOP + T, z), UP, 2 * T, f'바닥판 이음 {nm} 체결')
for sx in (-1, 1):
    for z in (-55, 55): add_spacer(S1, (75 * sx, BASE, z), DN, 30, '다리', nut_face=(75 * sx, TOP, z), exp=(0, -24, 0))
# 울타리: 판 끝에서 4 들어온 구멍에 꺾쇠를 달아 세운다
def fence(name, c, out, along, ks):
    """c = 판 가장자리의 가운데 (밑면), out = 바깥, along = 울타리의 긴 쪽, ks = 꺾쇠 자리"""
    for k in ks: l21(S1, f'{name} 꺾쇠', pl(c, (along, k)), neg(out), DN, T, T, exp=(0, -12, 0), far=True)
    panel(S1, 'battle-g', f'{name} (배틀무기 G)', pl(c, (UP, -9)), along, out, WHITE, exp=pl((0, 0, 0), (out, 26)), note='바닥판 둘레를 가림')
fence('앞 울타리', (0, BASE, -59), FR, RT, (-25, 25))
for sx, sd in SIDES: fence(f'{sd} 울타리', (79 * sx, BASE, 0), (float(sx), 0, 0), BK, (-45, 45))
# ═════ 02 전기 부품
BZ = 30.0
for x in (-35, 35):
    for z in (BZ - 15, BZ + 15):
        add_spacer(S2, (x, BASE, z), DN, 5, '건전지 받침', nut_face=(x, TOP, z), exp=(0, -10, 0))
        fasten_bolt(S2, (x, BASE - 5 - 2.5, z), DN, 2.5, '건전지 체결', nut=False)
add(S2, 'battery-case-4aa', '건전지 (배터리케이스 AA 4개)', (0, BASE - 14.4, BZ), (79.6, 18.8, 58), BLACK, note='바닥판 밑에 거꾸로. 꽃이 앞에 있어 뒤쪽에 둠', origin=(0, BASE - 5, BZ), xdir=RT, up=DN, exp=(0, -40, 0), h='받침 넷에 볼트 3×6')
CB = TOP + 10; CX, CZ = -2.5, 27.5
for x, z in ((35, 5), (35, 55), (-35, 55)):
    fasten_bolt(S2, (x, BASE, z), DN, T, 'CPU 받침 체결', nut=False)
    add_spacer(S2, (x, CB, z), DN, 10, 'CPU 받침', nut_face=(x, CB + T, z), exp=(0, 10, 0), note='나사 쪽이 위')
add(S2, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (CX, CB + 6.75, CZ), (81, 13.5, 61), GREEN, note='꽃 뒤. 스위치에 손이 닿음', origin=(CX, CB, CZ), xdir=RT, up=UP, exp=(0, 30, 10), h='받침 셋의 나사에 끼우고 너트')
SY = TOP + T + 2.4                                        # 소리 센서의 밑면. 납땜 핀이 닿지 않게 너트로 띄움
for x in (-15, 15):
    fasten_nut(S2, (x, SY, -55), UP, '소리 센서 띄움'); fasten_bolt(S2, (x, SY + 1.6, -55), UP, 1.6 + 2.4 + 2 * T, '소리 센서 체결', bolt_id=M10)
add(S2, 'sensor-sound', '소리 센서 IN1 (소리 센서)', (0, SY + 4.5, -44), (48, 9, 28), GREEN, note='꽃밭 앞 가운데', origin=(0, SY, -44), xdir=RT, up=UP, exp=(0, 26, -10), use='박수 소리를 들으면 꽃을 돌리기 시작한다', h='구멍 2곳에 볼트 3×10 + 너트')
# ═════ 03 · 04 꽃: 줄기 판 하나 + 모터 하나 + 꽃잎 넷
PIV = {}
def stem(sheet, nm, x, zf, pid, n, port, key):
    """줄기. zf = 판의 앞면, n = 맨 위 구멍이 바닥에서 몇 번째인지. 모터 귀 두 구멍을 맨 위 구멍에 조인다"""
    half = PLATE[pid][0] / 2; yh = TOP + 2 * half - 4; c = yh + 25; sh = c + 10; Pz = zf - 23.4
    for dx in (-5, 5): corner(sheet, f'{nm} 줄기 꺾쇠', (x + dx, TOP, zf + T), BK, UP, [F], [N, F], exp=(0, 8, 14))
    panel(sheet, pid, f'{nm} 줄기 ({n})', (x, TOP + half, zf), UP, BK, exp=(0, 26, 0), note='판 하나가 줄기. 모터의 아래 귀를 맨 위 구멍에')
    zo = zf + 21.6
    m = add(sheet, 'dc-motor-130-rs', f'{nm} 모터 {port} (DC 130rpm)', (x, c, zo - 16.5), (20, 60, 33), BLACK, 'servo', '축이 앞을 봄', origin=(x, c, zo), shaft=(x, sh, zo - 40.2), up=FR, xdir=DN, exp=(0, 30, -8), h='아래 귀 구멍 2곳을 줄기에 볼트 3×10 + 너트')
    m['role'] = key
    for dx in (-5, 5): fasten_bolt(sheet, (x + dx, yh, zf - 2.4), FR, 2.4 + T, f'{nm} 모터 체결', bolt_id='bolt-m3x10')
    PIV[key] = {'pos': [x, round(sh, 3), Pz], 'axis': [0, 0, -1]}
    return (x, sh, Pz)
def flower(sheet, nm, o, key, kind):
    """o = 꽃받침 판의 뒷면 가운데. 하프 PCB를 5 옆으로 밀면 구멍이 0과 ±10에 와서 휠가이드에 맞는다"""
    daisy = kind == 'daisy'
    a, b = LT, UP                                         # 앞에서 보아 오른쪽(−x) · 위
    at = lambda u, v, z: pl(o, (a, u), (b, v), (FR, z))
    add(sheet, 'wheel-guide-30-nylon', f'{nm} 허브 (휠가이드 Ø30)', pl(o, (BK, 4)), (30, 30, 8), BLACK, 'disc', '모터 축에 끼움', axis=2, origin=o, xdir=a, up=BK, exp=(0, 0, -16), group=key, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    panel(sheet, 'frame-half-pcb', f'{nm} 꽃받침 (하프 PCB)', at(5, 0, 0), a, FR, exp=(0, 0, -24), group=key, note='가운데에서 5 옆으로. 구멍 0과 ±10이 허브에 맞음')
    fasten_tapping(sheet, at(0, 0, T), FR, f'{nm} 축 고정', group=key)
    for u in (-10, 10):
        fasten_bolt(sheet, at(u, 0, -2.7), BK, 2.7 + T, f'{nm} 허브 체결', nut=False, bolt_id='bolt-m3x10', group=key)
        add_spacer(sheet, at(u, 0, T + 10), BK, 10, f'{nm} 꽃술 기둥', nut_face=at(u, 0, T + 13), exp=(0, 0, -34), group=key)
    disc(sheet, 'wheel-guide-40-yellow', f'{nm} 꽃술 (휠가이드 Ø40 노랑)', at(0, 0, T + 10), FR, a, YELLOW, (0, 0, -56), '꽃 가운데', group=key)
    pid, off = ('battle-u', 15.5) if daisy else ('battle-v', 18.8)
    for dr, nm2 in ((UP, '위'), (DN, '아래'), (RT, '왼'), (LT, '오른')):
        up = dr[1]                                        # 위아래는 서포트 5로 앞에 띄워 이웃한 꽃잎과 겹쳐 보이게 함
        r, k, sh, tang = (25, 5, 5 * up, a) if up else (20, 0, 0, b)
        c = pl(o, (FR, T + k), (dr, r), (tang, sh))
        x_ = _vcross(FR, neg(dr)) if daisy else neg(dr)   # U는 −z가, V는 −x가 바깥
        panel(sheet, pid, f'{nm} 꽃잎 {nm2} ({"배틀무기 U" if daisy else "배틀무기 V"})', pl(c, (dr, off)), x_, FR, WHITE if daisy else RED, exp=pl((0, 0, -44 if up else -30), (dr, 26)), group=key, note='서포트 위' if up else '')
        for t in (-5, 5):
            q = pl(c, (tang, t), (FR, T))                 # 꽃잎 앞면의 구멍
            if up:
                add_spacer(sheet, pl(q, (BK, T + 5)), FR, 5, f'{nm} 꽃잎 기둥', nut_face=pl(q, (BK, T + 5 + T)), exp=(0, 0, -30), group=key)
                fasten_bolt(sheet, q, FR, T, f'{nm} 꽃잎 {nm2} 체결', nut=False, group=key)
            else: fasten_bolt(sheet, q, FR, 2 * T, f'{nm} 꽃잎 {nm2} 체결', group=key)
o = stem(S3, '가운데 꽃', 0, -10.6, 'frame-m16-pcb', '중16 PCB', 'M1', 'flowerC'); flower(S3, '가운데 꽃', o, 'flowerC', 'poppy')
for sx, sd, f, face in ((-1, '오른', FR, -10.6), (1, '왼', BK, -9.0)):      # 줄기의 잎: 오른쪽은 줄기 앞면, 왼쪽은 뒷면. 구멍 둘이 위아래로
    y = TOP + (74 if sx > 0 else 44)
    panel(S3, 'battle-t', f'가운데 꽃 잎 {sd} (배틀무기 T)', (22.4 * sx, y - 1.2, face), DN, f, WHITE, exp=(34 * sx, 0, 10 * f[2]), note='줄기의 구멍 둘에 바로')
    for q in (y, y - 10): fasten_bolt(S3, (5 * sx, q, -10.6 - (T if sx < 0 else 0)), FR, 2 * T, f'가운데 꽃 잎 {sd} 체결')
o = stem(S4, '왼쪽 꽃', 70, -30.6, 'frame-mid-pcb', '중프레임 PCB', 'M2', 'flowerL'); flower(S4, '왼쪽 꽃', o, 'flowerL', 'daisy')
o = stem(S4, '오른쪽 꽃', -70, -20.6, 'frame-m6-pcb', '중6 PCB', 'M3', 'flowerR'); flower(S4, '오른쪽 꽃', o, 'flowerR', 'daisy')

SHEET_INFO = OrderedDict([('00', ('전체 조립도', None)), ('01', ('꽃밭 바닥', S1)), ('02', ('전기 부품', S2)), ('03', ('가운데 꽃', S3)), ('04', ('왼쪽 꽃과 오른쪽 꽃', S4)), ('07', ('움직임 · 프로그램', None)), ('08', ('포트 배정 · 검증표', None))])
def ORDER(p):
    if p['sheet'] in (S3, S4):        # 줄기와 모터 → 허브 → 꽃받침 → 꽃잎 → 꽃술
        side = 0 if p['name'].startswith(('가운데', '왼')) else 1
        return (p['sheet'], side, 0 if not p.get('group') else 1, p['c'][1] - p['s'][1] / 2 if not p.get('group') else -p['c'][2])
    return (p['sheet'], 0, 0, p['c'][1] - p['s'][1] / 2)
WIRING = [('M1', '가운데 꽃 모터 (DC 130)', '가운데 꽃. 오른쪽으로 돎'), ('M2', '왼쪽 꽃 모터 (DC 130)', '왼쪽 꽃. 왼쪽으로 돎'), ('M3', '오른쪽 꽃 모터 (DC 130)', '오른쪽 꽃. 오른쪽으로 돎'),
          ('IN1', '소리 센서', '박수 소리'), ('BATT', 'AA 배터리케이스 × 1', '바닥판 밑 뒤쪽')]
RULES = [('7.1 센서', '소리 센서 1개. 박수 소리를 들으면 꽃이 돈다', True), ('10.7 움직임', '꽃 셋 한 바퀴: check-overlap --sweep', True)]
NOTES = ['박수를 치면 꽃이 차례로 돈다']
DESIGN = [('배우는 것', '센서가 신호를 주면 모터가 돈다'), ('기능', '박수 치기(소리 센서) → 꽃 셋이 차례로 돌고 천천히 멈춤'), ('꽃', '모터 축에 바로. 하프 PCB를 5 옆으로 밀어 허브(±10)와 꽃잎(±5)의 구멍을 한 판에서 맞춤')]
MOVES = ['`setFlowers(가운데, 왼, 오른)`: 꽃마다 돈 각(°). 모터 축도 함께 돎', '묶음: `flowerC` · `flowerL` · `flowerR`']
MOTION = {'sub': '소리가 나면 꽃이 차례로 돈다', 'cols': ('할 일', '모터', '시간'), 'rows': (('박수를 기다림', '모두 멈춤', '소리가 날 때까지'), ('가운데 꽃 돌기', 'M1', '바로'), ('왼쪽 꽃 돌기', 'M2 (반대로)', '0.5초 뒤'), ('오른쪽 꽃 돌기', 'M3', '1초 뒤'), ('모두 멈추기', 'M1 · M2 · M3', '5초 뒤')),
          'blocks': [('해 보기', ('박수를 더 세게 쳐야 돌면 소리 센서의 나사를 돌려 맞춘다', '꽃마다 도는 쪽을 바꿔 본다'))]}
META = {'pivots': PIV, 'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon']]}
SUPPORT = (-75, 75, -55, 55)
exec(open(os.path.join(ROOT, 'tools', 'lib', 'easy_tail.py'), encoding='utf-8').read())
