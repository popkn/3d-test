# 눈꽃 생성기 (난이도 1). 배우는 것 = 눈꽃은 60°씩 여섯 번 돌려도 같은 모양(육각 대칭)이고, 두 장이 반대로 돌면 무늬가 바뀐다
# 사용법: python3 tools/snowflake_blueprint.py → snowflake/BLUEPRINT.md, sheets/*.svg, src/snowflake/assembly.js
import os
ROBOT, ROBOT_NAME, FILE = 'snowflake', '반대로 도는 눈꽃', 'snowflake_blueprint.py'
BT_USE = '조종: 스마트폰 블루투스로 두 눈꽃의 방향과 빠르기 바꾸기'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'turning_robot_lib.py'), encoding='utf-8').read())
S1, S2, S3, S4, S5 = '01', '02', '03', '04', '05'
# ── 01 바닥: 중프레임 하나가 앞뒤 바닥판을 잇는다. 안쪽 건전지 받침의 너트도 이 판 위에 놓인다
base(S1, T)
panel(S1, 'frame-mid-pcb', '바닥 이음판 (중프레임 PCB)', (0, TOP, 0), RT, UP, exp=(0, 14, 0), note='앞뒤 바닥판을 이음')
for x in (-35, 35):
    for z in (-5, 5): fasten_bolt(S1, (x, TOP + T, z), UP, 2 * T, '바닥 이음 체결')
# ── 02 기둥: 세로 띠 넷과 앞뒤의 흰 판. 기둥의 구멍 높이 = TOP + 4 + 10k
MI = 29.0                                             # 기둥의 안쪽 면 |z|
AY = TOP + 139                                        # 도는 축의 높이
Y1, Y2 = TOP + 104, TOP + 154                         # 모터 귀의 높이 (아래, 위)
for e, nm in ENDS:
    u = (0.0, 0.0, float(e))
    for sx, sd in SIDES:
        panel(S2, 'frame-m16-pcb', f'기둥 {nm} {sd} (중16 PCB)', (20 * sx, TOP + 79, MI * e), UP, u, exp=_vscale(u, 30))
        for x in (15 * sx, 25 * sx):
            bracket(S2, 'l-frame-2x2', f'{nm} 기둥 꺾쇠 (L자 2×2)', (x, TOP, MI * e), neg(u), UP)
            fasten_bolt(S2, (x, BOT, 15 * e), DN, T + 1, f'{nm} 기둥 꺾쇠와 바닥 체결')
            fasten_bolt(S2, (x, TOP + 4, (MI + T) * e), u, T + 1, f'{nm} 기둥 체결')
    panel(S2, 'battle-s', f'기둥 장식판 {nm} (배틀무기 S)', (0, TOP + 56.5, (MI + T) * e), _vcross(u, DN), u, WHITE, exp=_vscale(u, 50), note='두 기둥을 하나로 묶음')
    for x in (-15, 15):
        for y in (TOP + 24, TOP + 84): fasten_bolt(S2, (x, y, (MI + 2 * T) * e), u, 2 * T, f'기둥 장식판 {nm} 체결')
# ── 03 모터 두 개: 등을 맞대고 앞뒤를 본다
MF = MI - T                                           # 모터 귀의 앞면 |z|
HUB = MF + 20                                         # 눈꽃 원판의 바깥 면 |z|
for i, (e, nm) in enumerate(ENDS):
    u = (0.0, 0.0, float(e)); g = ('front', 'rear')[i]
    for y, w in ((Y1 - 5, '아래'), (Y2 + 5, '위')): panel(S3, 'frame-m6-pcb', f'모터 받침 {nm} {w} (중6 PCB)', (0, y, MF * e), RT, u, exp=_vscale(u, 20), note='두 기둥을 잇고 모터 귀를 받침')
    for x in (-25, 25):
        for y in (Y1, Y2): fasten_bolt(S3, (x, y, (MI + T) * e), u, 2 * T, f'모터 받침 {nm} 체결')
    m = add(S3, 'dc-motor-130-rs', f'{nm} 눈꽃 모터 M{i + 1} (DC 130rpm)', (0, AY - 10, (MF - 24 + 16.5) * e), (20, 60, 33), BLACK, 'servo', f'축이 {nm}를 봄', origin=(0, AY - 10, (MF - 24) * e), shaft=(0, AY, (MF + 15) * e), up=u, xdir=DN, exp=(0, 60, 0), h='귀 구멍 4곳을 받침판에 볼트 3×10 + 너트')
    m['drives'] = g
    for x in (-5, 5):
        for y in (Y1, Y2): fasten_bolt(S3, (x, y, MI * e), u, T + 2.4, f'{nm} 모터 귀 체결', bolt_id=M10)
for sx, sd in SIDES:                                  # 54.8 = 너트 둘 + 서포트 30 + 서포트 20
    x, y = 25 * sx, Y2 + 10
    nut_shim(S3, (x, y, -MF), BK, '기둥 사이 띄움'); nut_shim(S3, (x, y, -MF + 2.4), BK, '기둥 사이 띄움')
    add_spacer(S3, (x, y, -MF + 4.8 + 30), FR, 30, f'기둥 사이 앞 {sd}', exp=(0, 40, 0), note='앞뒤 기둥의 꼭대기를 이음')
    add_spacer(S3, (x, y, MF), FR, 20, f'기둥 사이 뒤 {sd}', nut_face=(x, y, MI), exp=(0, 40, 0))
    fasten_bolt(S3, (x, y, -MI), FR, T + 4.8, '기둥 사이 체결', nut=False, bolt_id=M10)

# ── 04 · 05 눈꽃: w = 원판에서 바깥으로 잰 거리, a = 가운데에서 본 각도
def flake(sheet, g, e, nm):
    u = (0.0, 0.0, float(e)); O = (0, AY, HUB * e)
    dr = lambda a: (math.cos(a * DEG), math.sin(a * DEG), 0.0)
    at = lambda w, r=0, a=0, s=0: pl(O, (u, w), (dr(a), r), (dr(a + 90), s))
    disc30(sheet, f'{nm} 눈꽃 원판', O, u, RT, g, _vscale(u, 20))
    fasten_tapping(sheet, O, u, f'{nm} 눈꽃 축 고정', group=g)
    for a in (0, 180): add_spacer(sheet, at(0, 10, a), u, 5, f'{nm} 눈꽃 원판 기둥', nut_face=at(-2.7, 10, a), exp=_vscale(u, 30), group=g, note='가운데 볼트 머리가 들어갈 자리')
    def star(w):
        for a in (90, 210, 330):
            d = dr(a)
            panel(sheet, 'battle-u', f'{nm} 눈꽃 별 조각 (배틀무기 U)', at(w, 8.66 + 15.5, a), _vcross(u, neg(d)), u, WHITE, exp=pl((0, 0, 0), (u, 40), (d, 30)), group=g, note='세 장이면 뾰족 끝 12개')
    def bar(pid, w, a, t): panel(sheet, pid, f'{nm} 눈꽃 막대 ({t})', at(w, 0, a), dr(a), u, exp=_vscale(u, 30 + 2 * w), group=g, note='별 조각 두 장을 한 번에 묶음')
    return u, dr, at, star, bar
u, dr, at, star, bar = flake(S4, 'front', -1, '앞')
K = dict(group='front')
bar('frame-s3-pcb', 5, 0, '소3 PCB'); star(6.6); bar('frame-s3-pcb', 8.2, 60, '소3 PCB')
for a in (0, 180): fasten_bolt(S4, at(8.2, 10, a), u, 2 * T, '앞 눈꽃 막대와 별 체결', nut=False, bolt_id='bolt-m3x6', **K)
for a in (60, 240): fasten_bolt(S4, at(8.2 + T, 10, a), u, 2 * T, '앞 눈꽃 막대와 별 체결', **K)
for a in (120, 300):
    add_spacer(S4, at(8.2, 10, a), u, 5, '노란 꽃심 기둥', nut_face=at(6.6, 10, a), exp=_vscale(u, 50), **K)
    fasten_bolt(S4, at(16.2, 10, a), u, 3, '노란 꽃심 체결', nut=False, **K)
add(S4, 'wheel-guide-40-yellow', '노란 꽃심 (휠가이드 Ø40)', at(17.2), (40, 40, 8), YELLOW, 'disc', '눈꽃의 가운데', axis=2, origin=at(15.9), xdir=dr(120), up=neg(u), exp=_vscale(u, 70), h='볼트 3×6 두 개', **K)

u, dr, at, star, bar = flake(S5, 'rear', 1, '뒤')
K = dict(group='rear')
# 막대 셋이 가운데서 엇갈리므로 높이를 달리한다: A 5, 별 9, B 13, C 15.6
bar('frame-s7-pcb', 5, 0, '소7 68mm PCB'); star(9); bar('frame-s7-pcb', 13, 60, '소7 68mm PCB'); bar('frame-s7-pcb', 15.6, 120, '소7 68mm PCB')
for a in (0, 180):
    nut_shim(S5, at(6.6, 10, a), u, '뒤 눈꽃 별 띄움', **K)
    fasten_bolt(S5, at(10.6, 10, a), u, 2 * T + 2.4, '뒤 눈꽃 막대와 별 체결', nut=False, bolt_id=M10, **K)
for a in (60, 240):
    nut_shim(S5, at(10.6, 10, a), u, '뒤 눈꽃 막대 띄움', **K)
    fasten_bolt(S5, at(13 + T, 10, a), u, 2 * T + 2.4, '뒤 눈꽃 막대와 별 체결', bolt_id=M10, **K)
for a in (120, 300):
    add_spacer(S5, at(10.6, 10, a), u, 5, '뒤 눈꽃 막대 기둥', nut_face=at(9, 10, a), exp=_vscale(u, 50), **K)
    fasten_bolt(S5, at(15.6 + T, 10, a), u, T, '뒤 눈꽃 막대 체결', nut=False, **K)
# 팔 여섯: 중6은 막대의 바깥쪽(A만 모터 쪽), 부채는 중6의 모터 쪽(A만 바깥쪽)
for k in range(6):
    a = 60 * k; lvl = k % 3; b = (5, 13, 15.6)[lvl]
    sgn = -1 if lvl == 0 else 1
    v = u if sgn > 0 else neg(u)                      # 너트가 오는 쪽
    s0 = b if sgn > 0 else b + T                      # 막대에서 볼트 머리가 놓이는 면
    wm = b + T * sgn
    panel(S5, 'frame-m6-pcb', f'뒤 눈꽃 팔 {k + 1} (중6 PCB)', at(wm, 45, a), dr(a), u, exp=pl((0, 0, 0), (u, 50), (dr(a), 40)), **K)
    for r in (20, 30): fasten_bolt(S5, at(s0, r, a), neg(v), 2 * T, '뒤 눈꽃 팔과 막대 체결', **K)
    panel(S5, 'battle-u', f'뒤 눈꽃 가지 {k + 1} (배틀무기 U)', at(b, 60 + 15.5, a), _vcross(u, neg(dr(a))), u, WHITE, exp=pl((0, 0, 0), (u, 50), (dr(a), 70)), note='여섯 방향으로 뻗은 가지', **K)
    for s in (-5, 5): fasten_bolt(S5, at(s0, 60, a, s), neg(v), 2 * T, '뒤 눈꽃 가지 체결', **K)

def order(p):
    """바닥과 기둥은 낮은 것부터, 모터는 앞뒤 차례로, 눈꽃은 원판에서 바깥쪽으로"""
    if p['sheet'] in (S4, S5): return round(abs(p['c'][2]), 1)
    if p['sheet'] == S3: return ((0 if p['c'][2] < 0 else 4) + (0 if 'frame' in p['id'] else 1)) if p['id'] != 'support-spacer' else 9
    if p['sheet'] == S2: return (p['c'][2] > 0, p['id'] != 'l-frame-2x2', p['id'] == 'battle-s')
    return base_order(p)
finish([(S1, '바닥과 전기 부품'), (S2, '기둥'), (S3, '모터'), (S4, '앞 눈꽃'), (S5, '뒤 눈꽃')],
       order,
       [('M1', '앞 눈꽃 모터 (DC 130)', '앞 눈꽃을 돌림'), ('M2', '뒤 눈꽃 모터 (DC 130)', '뒤 눈꽃을 반대로 돌림'), ('UART', '블루투스 모듈', '스마트폰 조종'), ('BATT', 'AA 배터리케이스 × 1', '6 V')], [],
       lambda v: [('2 모터', 'DC 2개. 눈꽃마다 하나', v['bom']['dc-motor-130-rs'] == 2), ('7.1 센서', '없음', True),
                  ('눈꽃 무게', ' · '.join(f"{'앞' if g == 'front' else '뒤'} {m:.0f} g, 축에서 {math.hypot(d[0], d[1]):.1f} mm" for g, (m, d) in v['spin'].items()) + '. 여섯 방향이 같아 어느 각도에서도 멈춰 있음', all(math.hypot(d[0], d[1]) < 1 for m, d in v['spin'].values()))],
       {'axisY': AY, 'allowedPairs': [['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['battle-u', 'battle-u']]},
       {'front': (0, AY, -HUB), 'rear': (0, AY, HUB)},
       ['기둥: 중16 네 장을 세우고, 앞뒤 배틀무기 S가 두 장씩 묶는다. 꼭대기는 서포트 30 + 20이 앞뒤를 잇는다.', '모터: 등을 맞대고 앞과 뒤를 본다. 같은 쪽으로 돌려도 앞에서 보면 두 눈꽃이 서로 반대로 돈다.', '앞 눈꽃: 별 세 조각을 짧은 막대 둘과 노란 꽃심이 묶는다.', '뒤 눈꽃: 별 세 조각에 긴 막대 셋을 60°씩 돌려 겹치고, 막대 끝마다 팔과 부채를 단다.'],
       '눈꽃은 60°씩 여섯 번 돌려도 같은 모양이다. 두 장을 반대로 돌리면 겹친 무늬가 계속 바뀐다')
