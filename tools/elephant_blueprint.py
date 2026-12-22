# 코끼리 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/elephant/1단계_구조설계.md
#   배우는 것 = 링크. 서보 1개로 코 3마디를 말고, 서보 1개로 두 귀를 함께 펄럭이고, 바퀴 4개로 굴러간다.
#   링크 풀이는 src/elephant/linkage.js와 같은 식 (solve_trunk · solve_ear)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/elephant_blueprint.py → elephant/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/elephant/assembly.js
#        검사: node tools/check-rules.mjs elephant · node tools/check-overlap.mjs elephant --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'elephant')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'hinge-3x3': '경첩 3×3',
    's-hook-35': '후크 S35 [노랑]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'servo-digital': 'Servo Motor [Digital]',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'battle-s': '배틀무기 S',
    'battle-t': '배틀무기 T',
    'support-spacer': '서포트',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'bolt-m3x6': '볼트 3×6',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '코끼리 로봇'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#3a7bd5', '03': '#0aa5a5', '04': '#6b7280', '05': '#9b51e0', '06': '#e8432a', '07': '#f08a24', '08': '#2fae67'})

DEG = math.pi / 180
MAIN_U = [0, 10, 20, 30, 40, 50, 55, 60, 70, 80, 90, 100, 110]
MAIN_V = [0, 10, 20, 30, 35, 40, 50, 60, 70]
ROW3 = [0, 5, 10]

# ── 기준 축 수학 유틸리티
def _vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _vscale(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def _vcross(a, b): return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])
def _vnorm(a):
    ln = math.sqrt(a[0]*a[0] + a[1]*a[1] + a[2]*a[2]) or 1.0
    return (a[0] / ln, a[1] / ln, a[2] / ln)
def _to_world(o, xd, up, loc):
    zd = _vcross(xd, up)
    return (o[0] + xd[0]*loc[0] + up[0]*loc[1] + zd[0]*loc[2],
            o[1] + xd[1]*loc[0] + up[1]*loc[1] + zd[1]*loc[2],
            o[2] + xd[2]*loc[0] + up[2]*loc[1] + zd[2]*loc[2])

# ── 체결 부품 헬퍼 (규칙 10.1 · 10.2: 공중 고정 0 · 동축 정렬 100% · 볼트 길이 자동 검증)
def _axis_of(v):
    av = [abs(x) for x in v]
    return av.index(max(av))

def _size_along(ax, d, length):
    s = [d, d, d]; s[ax] = length; return tuple(s)

def fasten_bolt(sheet, pt_head, head_dir, stack_t, label, nut=True, bolt_id=None, group=None):
    hd = _vnorm(head_dir)
    ax = _axis_of(hd)
    need = stack_t + (2.4 if nut else 3.0)
    if bolt_id is None:
        if need <= 6.0 + 1e-6: bolt_id = 'bolt-m3x6'
        elif need <= 10.0 + 1e-6: bolt_id = 'bolt-m3x10'
        else: raise ValueError(f'{label}: 겹친 두께 {stack_t:.1f} mm — 볼트 길이 초과')
    blen = 6.0 if bolt_id == 'bolt-m3x6' else 10.0
    bnm = '볼트 3×6' if bolt_id == 'bolt-m3x6' else '볼트 M3×10'
    bo = tuple(pt_head[i] - hd[i] * blen for i in range(3))
    bc = tuple(pt_head[i] + hd[i] * (1.5 - blen) / 2.0 for i in range(3))
    b = add(sheet, bolt_id, f'{label} ({bnm})', bc, _size_along(ax, 6.3, blen + 1.5), BOLT_COL, 'bolt',
            f'두께 {stack_t:.1f} mm · {bnm} 체결', axis=ax, origin=bo, up=hd, exp=hd, fastener=True,
            h=f'{bnm} 체결 (두께 {stack_t:.1f} mm)')
    if group is not None: b['group'] = group
    if nut:
        no = tuple(pt_head[i] - hd[i] * (stack_t + 2.4) for i in range(3))
        nc = tuple(pt_head[i] - hd[i] * (stack_t + 1.2) for i in range(3))
        n = add(sheet, 'nut-m3', f'{label} (M3 너트)', nc, _size_along(ax, 5.8, 2.4), NUT_COL, 'nut',
                'M3 너트 반대면 체결', axis=ax, origin=no, up=hd, exp=tuple(-d for d in hd), fastener=True,
                h='M3 너트 체결')
        if group is not None: n['group'] = group

def fasten_nut(sheet, pt_face, stud_dir, label, group=None):
    sd = _vnorm(stud_dir)
    ax = _axis_of(sd)
    no = tuple(pt_face[i] - sd[i] * 2.4 for i in range(3))
    nc = tuple(pt_face[i] - sd[i] * 1.2 for i in range(3))
    n = add(sheet, 'nut-m3', f'{label} (M3 너트)', nc, _size_along(ax, 5.8, 2.4), NUT_COL, 'nut',
            '서포트 수나사 M3 너트 고정', axis=ax, origin=no, up=sd, exp=tuple(-d for d in sd), fastener=True,
            h='서포트 수나사에 M3 너트')
    if group is not None: n['group'] = group

def fasten_tapping(sheet, pt_face, out_dir, label, group=None):
    od = _vnorm(out_dir)
    ax = _axis_of(od)
    bo = tuple(pt_face[i] - od[i] * 10.0 for i in range(3))
    bc = tuple(pt_face[i] - od[i] * 4.1 for i in range(3))
    b = add(sheet, 'bolt-m26x10', f'{label} (볼트 2.6×10)', bc, _size_along(ax, 7.4, 11.8), BOLT_COL, 'bolt',
            '축 중심 와셔붙이 볼트 2.6×10', axis=ax, origin=bo, up=od, exp=od, fastener=True,
            h='축 허브 중심에 볼트 2.6×10')
    if group is not None: b['group'] = group

def add_spacer(sheet, base_pt, up_dir, length, label, nut_face=None, exp=None, group=None, note=''):
    """서포트 배치: 수나사가 base_pt에서 -up_dir 방향으로 관통(nut_face에서 너트 체결), 암나사가 base_pt + up_dir*length."""
    ud = _vnorm(up_dir)
    ax = _axis_of(ud)
    o = tuple(base_pt[i] + ud[i] * length for i in range(3))
    c = tuple(base_pt[i] + ud[i] * (length / 2.0) for i in range(3))
    sp_up = tuple(-d for d in ud)  # 모델 +Y = 수나사 쪽(-ud)
    d = add(sheet, 'support-spacer', f'{label} (서포트 {length})', c, _size_along(ax, 6.4, length), METAL, 'cyl',
            note or f'길이 {length} mm · 암나사 바깥쪽', axis=ax, length=length, origin=o, up=sp_up,
            exp=exp or tuple(d * 18 for d in ud), h=f'서포트 {length} mm 관통 후 반대면 M3 너트')
    if group is not None: d['group'] = group
    if nut_face is not None:
        fasten_nut(sheet, nut_face, ud, f'{label} 고정', group=group)
    return d


# ── 부품의 실제 구멍 자리 (src/catalog spec.js)
import re as _re
_HOLE_CACHE = {}
def part_holes(pid):
    if pid not in _HOLE_CACHE:
        t = open(os.path.join(ROOT, 'src', 'catalog', 'parts', pid, 'spec.js'), encoding='utf-8').read()
        m = _re.search(r'"holes": (\[\[.*?\]\]),', t)
        _HOLE_CACHE[pid] = [(h[0], h[1], h[2]) for h in json.loads(m.group(1))]
    return _HOLE_CACHE[pid]

def holes_world(pid, origin, xdir, up):
    xd, u = _vnorm(xdir), _vnorm(up)
    return [_to_world(origin, xd, u, h) for h in part_holes(pid)]

# ── 몸통 도우미: 판 · L자를 모델 원점(판 = 아랫면 가운데, L자 = 꺾인 모서리)으로 놓고, 볼트 자리는 실제 구멍에서 찾는다
PLATE = {   # 길이(xdir) × 폭
    'frame-main-pcb': (118, 78), 'frame-main-plastic': (120, 80), 'frame-half-pcb': (58, 78), 'frame-5x13-pcb': (118, 38),
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18),
    'frame-option-pcb': (38, 18), 'frame-s7-pcb': (68, 8), 'battle-s': (81.3, 92), 'battle-t': (40.8, 58.6),
}
S60, C60 = math.sin(60 * DEG), math.cos(60 * DEG)
def _aabb(xd, u, dims):
    zd = _vcross(xd, u)
    return tuple(abs(xd[i]) * dims[0] + abs(u[i]) * dims[1] + abs(zd[i]) * dims[2] for i in range(3))
def panel(sheet, pid, name, origin, xdir, up, color=BLACK, exp=None, note='', group=None, h='구멍마다 볼트 + 너트'):
    xd, u = _vnorm(xdir), _vnorm(up)
    lx, lz = PLATE[pid]
    c = tuple(origin[i] + u[i] * 0.8 for i in range(3))
    kw = {}
    if max(abs(v) for v in u) > 0.999:
        kw = dict(holes=[(q[0], q[1], q[2]) for q in holes_world(pid, origin, xd, u)], normal=_axis_of(u))
    d = add(sheet, pid, name, c, _aabb(xd, u, (lx, 1.6, lz)), color, 'plate' if kw else 'box', note or name, origin=origin, xdir=xd, up=u,
            exp=exp or tuple(v * 24 for v in u), h=h, **kw)
    if group is not None: d['group'] = group
    return d
def bracket(sheet, pid, name, fold, base_dir, up, exp=None, note='', group=None):
    """L자. fold = 꺾인 바깥 모서리, base_dir = 바닥 다리가 뻗는 쪽, up = 바닥 다리에 수직(안쪽 = 볼트 · 너트 쪽)"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    xd = tuple(-v for v in bd)
    if pid == 'l-frame-120-2x2': lo, hi = (-18, 0), (9, S60 * 18)
    else: lo, hi = (-18, 0), (0, 58 if pid == 'l-frame-2x6' else 18)
    mid = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0)
    d = add(sheet, pid, name, _to_world(fold, xd, u, mid), _aabb(xd, u, (hi[0] - lo[0], hi[1] - lo[1], 8)), METAL,
               note=note or name, origin=fold, xdir=xd, up=u, exp=exp or tuple(v * 10 for v in u), h='볼트 3×6으로 두 판을 직각으로 이음' if '120' not in pid else 'M3 탭 구멍이라 너트 없이 볼트 3×6')
    if group is not None: d['group'] = group
    return d

def slope(sheet, pid, name, edge, h, sm, color=BLACK, lift=0.0, along=True, group=None):
    """60° 경사판. edge = 꺾인 선의 가운데 점(윗판 아랫면 끝), h = 바깥쪽 수평 방향, sm = 꺾인 선에서 판 가운데까지 거리"""
    d = (C60 * h[0], -S60, C60 * h[2]); n = (S60 * h[0], C60, S60 * h[2])
    o = tuple(edge[i] + d[i] * sm + n[i] * lift for i in range(3))
    long_ax = (abs(h[2]), 0, abs(h[0])) if along else d
    return panel(sheet, pid, name, o, long_ax, n, color, exp=(26 * h[0], 14, 26 * h[2]), note='60° 경사판', group=group)

def slope_bolt(sheet, edge_pt, h, s, stack, label, nut=False):
    d = (C60 * h[0], -S60, C60 * h[2]); n = (S60 * h[0], C60, S60 * h[2])
    fasten_bolt(sheet, tuple(edge_pt[i] + d[i] * s + n[i] * 1.6 for i in range(3)), n, stack, label, nut=nut)

def slope_corner(sheet, edge_pt, h, top_stack, label, first=4.0):
    """120° L자 하나: 윗판 밑에 바닥 다리, 경사판 안쪽에 꺾인 다리. 탭 구멍이라 너트 없이 볼트 4개"""
    bracket(sheet, 'l-frame-120-2x2', f'{label} 꺾쇠 (120도 L자)', edge_pt, tuple(-v for v in h), (0, -1, 0), exp=(0, -10, 0))
    for s in (first, first + 10.0):
        fasten_bolt(sheet, (edge_pt[0] - h[0] * s, edge_pt[1] + top_stack, edge_pt[2] - h[2] * s), (0, 1, 0), top_stack, f'{label} 꺾쇠 체결', nut=False)

def hook(sheet, name, pt, up, group=None):
    """후크 S35: 머리 밑면 = pt, 머리 = up 쪽. 맞닿은 판 2장을 꿰어 도는 관절 (규칙 5.2)"""
    u = _vnorm(up)
    d = add(sheet, 's-hook-35', name, tuple(pt[i] - u[i] * 2.1 for i in range(3)), _aabb((u[1], u[2], u[0]), u, (6.5, 8.0, 6.5)), YELLOW, 'cyl',
            '맞닿은 두 판의 구멍에 눌러 끼움 (돌아가는 관절)', axis=_axis_of(u), origin=tuple(pt), up=u, exp=tuple(v * 14 for v in u),
            h='맞닿은 두 판의 구멍에 딱 소리가 날 때까지 눌러 끼움')
    if group is not None: d['group'] = group
    return d

def hinge(sheet, name, origin, xdir, up, bend=0.0, bend_by=None, group=None, exp=None):
    xd, u = _vnorm(xdir), _vnorm(up)
    d = add(sheet, 'hinge-3x3', name, tuple(origin[i] + u[i] * 3 for i in range(3)), _aabb(xd, u, (23, 6, 18.4)), METAL,
            note='날개마다 볼트, 가운데 핀을 축으로 돈다', origin=tuple(origin), xdir=xd, up=u, exp=exp or tuple(v * 14 for v in u), h='두 판에 날개를 하나씩 볼트로 고정')
    d['bend'] = round(bend, 4)
    if bend_by: d['bendBy'] = bend_by
    if group is not None: d['group'] = group
    return d

# ═══════════════════════════════════════════════════════════════════════
# ── 기준 치수
# ═══════════════════════════════════════════════════════════════════════
TOP = 29.4                  # 차체 윗면 (해머 차체와 같음)
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE, WHEEL_Z = 40.0, 60.0
CPU_B = MF_T + 20           # 50.4
SHIM_B = MF_T + 40          # 70.4 기둥 묶음 판 아랫면 (CPU 보드 두께 1.6과 짝을 맞춰 모든 기둥 높이를 같게 함)
DECK_B = MF_T + 96.6        # 127.0 등판 아랫면 = 20 + CPU 1.6 + 40 + 35 = 40 + 판 1.6 + 40 + 15
DECK_T = DECK_B + 1.6       # 128.6
HB_T = DECK_T + 1.6         # 130.2 머리 받침 윗면
SIDE_X = 59.0               # 옆구리 안쪽 면
LEG_X = SIDE_X + 1.6 + 45   # 105.6 다리 안쪽 면 (서포트 40 + 5)
CROWN_B = HB_T + 80         # 210.2 정수리 아랫면
HUMP_B = DECK_T + 20        # 148.6 등 혹 아랫면
SIDES = ((-1.0, '왼'), (1.0, '오른'))

# 코 (1단계 2절). 코 평면 좌표 (f 앞, v 위), 마디 좌표 (s 코끝 쪽, t 말리는 쪽)
OX, OY, OZ = 0.2, HB_T + 49.0, -120.0      # 서보 축. y 179.2 = 기둥 위 두 구멍(174.2 · 184.2) 가운데
TRK = dict(A=(10.0, 0.0), P2=(55.0, -1.0), L2=40.0, lever2=(5.0, -18.6), rod1=60.0, C=(70.0, 10.0), Cexp=(60.0, 10.0), lever3=(5.0, -28.6), rod2=50.0)
TRUNK_REST, TRUNK_MIN, TRUNK_MAX, TRUNK_EXP_MIN = -70.0, -70.0, 0.0, -60.0

def rot2(p, a): c, s = math.cos(a), math.sin(a); return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)
def add2(a, b): return (a[0] + b[0], a[1] + b[1])
def solve4(anchor, pivot, lever, r, prev):
    """pivot에서 도는 레버 끝이 anchor에서 r만큼 떨어지는 각도 중 prev에 가까운 것"""
    w = (anchor[0] - pivot[0], anchor[1] - pivot[1]); d, l = math.hypot(*w), math.hypot(*lever)
    k = (d * d + l * l - r * r) / (2 * d * l)
    base, a = math.atan2(w[1], w[0]) - math.atan2(lever[1], lever[0]), math.acos(k)
    c = [prev + ((x - prev + math.pi) % (2 * math.pi) - math.pi) for x in (base + a, base - a)]
    return min(c, key=lambda x: abs(x - prev))
def solve_trunk(deg, C=None):
    C = C or TRK['C']
    c, e = -83 * DEG, (-98 if C == TRK['C'] else -108) * DEG
    a = TRUNK_MIN
    while True:
        f = a * DEG
        p2 = rot2(TRK['P2'], f); c = solve4(TRK['A'], p2, TRK['lever2'], TRK['rod1'], c)
        p3 = add2(p2, rot2((TRK['L2'], 0), c)); cw = rot2(C, f); e = solve4(cw, p3, TRK['lever3'], TRK['rod2'], e)
        if a >= deg - 1e-9: break
        a = min(deg, a + 1)
    return dict(th=(f, c, e), P=((0.0, 0.0), p2, p3), B1=add2(p2, rot2(TRK['lever2'], c)), C=cw, B2=add2(p3, rot2(TRK['lever3'], e)))
REST = solve_trunk(TRUNK_REST)

# 귀 (1단계 6절). 위에서 본 평면 (x, z)
EAR_HX, EAR_HZ = 62.0, -70.0     # 귀 경첩 축
EAR = dict(R=20.0, cz=-40.0, tab=(43.4, -45.0), rod=60.0)
EAR_REST, EAR_MIN, EAR_MAX = 0.0, -15.0, 45.0
def solve_ear(deg, side):
    """귀가 벌어진 각도(°). side +1 = 오른귀(앞 구멍), -1 = 왼귀(뒷 구멍, 좌우를 뒤집어 푼다)"""
    a = deg * DEG
    h = (EAR['R'] * math.sin(a), EAR['cz'] - side * EAR['R'] * math.cos(a))
    t = (EAR['tab'][0] - EAR_HX, EAR['tab'][1] - EAR_HZ)
    lo, hi = 0.0, 75 * DEG
    def dist(b):
        x, z = t[0] * math.cos(b) + t[1] * math.sin(b), -t[0] * math.sin(b) + t[1] * math.cos(b)
        return math.hypot(EAR_HX + x - h[0], EAR_HZ + z - h[1]) - EAR['rod']
    assert dist(lo) * dist(hi) < 0, '귀 링크 풀이 범위 밖'
    for _ in range(60):
        m = (lo + hi) / 2
        if dist(lo) * dist(m) <= 0: hi = m
        else: lo = m
    return (lo + hi) / 2 / DEG
EAR_OPEN = {1: solve_ear(EAR_REST, 1), -1: solve_ear(EAR_REST, -1)}

# ═══════════════════════════════════════════════════════════════════════
# ── 01 차체 (메인 PCB 2장 + 중프레임 이음 + 배터리 2개 아래) — 해머와 같음
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for cz, tag in ((-40.0, '앞'), (40.0, '뒤')):
    plate(S1, 'frame-main-pcb', f'차체 {tag}판 (메인 PCB 8×12)', (0, TOP - 0.8, cz), (118, 1.6, 78), BLACK, MAIN_U, MAIN_V, 0, 2,
          f'기준 부품 · y [{BOT:.1f}, {TOP:.1f}] · z [{cz-39:+.0f},{cz+39:+.0f}] · 긴 변 좌우',
          origin=(0, BOT, cz), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, -10, 18 if cz > 0 else -18),
          h=f'메인 PCB 2장 차체의 {tag}판 (긴 변을 좌우로, 가운데 틈 2 mm)')
plate(S1, 'frame-mid-pcb', '차체 이음 판 (중프레임 PCB)', (0, TOP + 0.8, 0), (78, 1.6, 18), BLACK, MID_U, ROW3, 0, 2,
      f'이음매 z = 0 위 · y [{TOP:.1f}, {TOP+1.6:.1f}] · 네 모서리 (±35, ±5) 볼트',
      origin=(0, TOP, 0), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, 16, 0),
      h='두 판 이음매 위에 얹고 네 모서리(±35, ±5)에 볼트 + 너트 (조립도 I3 · A3 · I11 · A11 자리)')
for bx in (-35.0, 35.0):
    for bz in (-5.0, 5.0):
        fasten_bolt(S1, (bx, TOP + 1.6, bz), (0, 1, 0), 3.2, '차체 이음 판 체결')

# 배터리 2개: 차체 아래에 거꾸로 매달고 90° 돌림 (귀 (±15, ∓75) (±15, ∓5)) → 모터 몸통(|x| ≥ 34)과 볼트가 안 겹침
BATT_Z = 40.0
for bz, tag in ((-BATT_Z, '앞'), (BATT_Z, '뒤')):
    add(S1, 'battery-case-4aa', f'{tag} 배터리 (배터리케이스 AA 4개)', (0, BOT - 9.4, bz), (58, 18.8, 79.6), BLACK,
        note=f'차체 아래 거꾸로 · 90° 돌림 · x [-29,+29] · z [{bz-39.8:+.0f},{bz+39.8:+.0f}] · 바닥 y {BOT-18.8:.1f}',
        origin=(0, BOT, bz), xdir=(0, 0, 1), up=(0, -1, 0), exp=(0, -34, 0),
        h='뒤집은 차체 아래에 대고 귀 구멍 4곳 볼트 3×10 + 너트 (안쪽 2곳은 이음 판 · 블루투스와 같이 조임)')
    zo = (bz - 35.0, bz + 35.0)
    for ez in zo:
        if abs(ez) < 10 and bz < 0:
            continue   # 앞 배터리 안쪽 귀는 05 블루투스 볼트로 같이 조임
        stack = 1.6 + 2.5 + (1.6 if abs(ez) < 10 else 0.0)
        for ex in (-15.0, 15.0):
            fasten_bolt(S1, (ex, TOP + (1.6 if abs(ez) < 10 else 0.0), ez), (0, 1, 0), stack, f'{tag} 배터리 귀 체결',
                        bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 구동 (DC 130 × 4 · 모터프레임 × 8 · 버기 바퀴 × 4)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
DRIVE = [  # (sx, sz, 이름, 포트, 묶음)
    (-1, -1, '왼 앞', 'M1', 'wheel_FL'), (-1, 1, '왼 뒤', 'M1', 'wheel_RL'),
    (1, -1, '오른 앞', 'M2', 'wheel_FR'), (1, 1, '오른 뒤', 'M2', 'wheel_RR'),
]
for sx, sz, label, port, grp in DRIVE:
    mz = 50.0 * sz
    gzs = (mz - 25.0, mz + 25.0)
    for gz in gzs:
        add(S2, 'motor-frame-3x3', f'{label} 모터 받침 (모터프레임 3×3)', (45 * sx, TOP + 14.0, gz), (28, 28, 8), METAL,
            note=f'세운 다리 x [{58*sx:+.0f},{59*sx:+.0f}] · 바닥 구멍 x {35*sx:+.0f}/{45*sx:+.0f}/{55*sx:+.0f} · z {gz:+.0f}',
            origin=(59 * sx, TOP, gz), xdir=(sx, 0, 0), up=(0, 1, 0), exp=(18 * sx, 16, 0),
            h='차체 윗면에 볼트 3×6 + 너트 (x ±35 구멍은 03 몸통 기둥이 같이 조임)')
        for bx in (45, 55):
            fasten_bolt(S2, (bx * sx, MF_T, gz), (0, 1, 0), 2.6, f'{label} 모터 받침 체결')
    add(S2, 'dc-motor-130-rs', f'{label} 구동 모터 {port} (DC 130rpm)', (50.5 * sx, AXLE, mz), (33, 20, 40), BLACK, 'servo',
        f'몸통 x [{34*sx:+.0f},{67*sx:+.0f}] · y [30, 50] · z [{mz-20:+.0f},{mz+20:+.0f}] · 축 z {WHEEL_Z*sz:+.0f}',
        origin=(34.0 * sx, AXLE, mz), shaft=(72.0 * sx, AXLE, mz - 10.0 * (1 if sz < 0 else -1)), up=(sx, 0, 0),
        xdir=(0, 0, 1 if sz < 0 else -1), exp=(34 * sx, 8, 0),
        h='귀 구멍 4곳을 모터 받침 세운 다리 구멍에 볼트 3×6 + 너트')
    for gz in gzs:
        for dy in (-5, 5):
            fasten_bolt(S2, (59.0 * sx, AXLE + dy, gz), (sx, 0, 0), 3.4, f'{label} 모터 귀 체결')
    wz = WHEEL_Z * sz
    add(S2, 'wheel-80-buggy-set', f'{label} 바퀴 {port} (버기 바퀴 Ø80)', (84.5 * sx, AXLE, wz), (33, 80, 80), BLACK, 'disc',
        f'모터 축 직결 · x [{68*sx:+.0f},{101*sx:+.0f}] · 지면 y 0', axis=0,
        origin=(84.5 * sx, 0.0, wz), xdir=(0, 0, -sx), up=(0, 1, 0), exp=(60 * sx, 0, 0), group=grp,
        h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S2, (101.0 * sx, AXLE, wz), (sx, 0, 0), f'{label} 바퀴 축 고정', group=grp)

# ═══════════════════════════════════════════════════════════════════════
# ── 03 전자부 · 몸통 기둥 7개 (서포트를 이어 96.6 mm)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
CPU_CX, CPU_CZ = 2.5, 47.5
CPU_POSTS = [(-35.0, 25.0), (-35.0, 75.0), (35.0, 75.0)]
BODY_POSTS = [(-35.0, -75.0), (35.0, -75.0), (-35.0, -25.0), (35.0, -25.0)]     # (35, 25)는 CPU 보드가 지나가서 비움
POSTS = CPU_POSTS + BODY_POSTS
BT_Z = -16.0
add(S3, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 1.6 + 4.75, BT_Z), (48, 9.5, 28), BLUE,
    note=f'이음 판 위 · 구멍 (±15, -5) = 이음 판 · 앞 배터리 귀',
    origin=(0, TOP + 1.6, BT_Z), xdir=(-1, 0, 0), up=(0, 1, 0), exp=(0, 26, 0), use='조종 — 스마트폰 블루투스로 주행 · 코 · 귀 조작',
    h='구멍 2곳(±15, -5)에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 앞 배터리 귀를 한 번에 + 아래 너트')
for bx in (-15.0, 15.0):
    fasten_bolt(S3, (bx, TOP + 3.2, -5.0), (0, 1, 0), 1.6 * 3 + 2.5, '블루투스 · 앞 배터리 체결', bolt_id='bolt-m3x10')
for bx, bz in CPU_POSTS:
    add_spacer(S3, (bx, MF_T, bz), (0, 1, 0), 20, 'CPU 받침 기둥', nut_face=(bx, BOT, bz), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (CPU_CX, CPU_B + 6.75, CPU_CZ), (81, 13.5, 61), WHITE,
    note=f'뒤 모터 위 · y [{CPU_B:.1f},{CPU_B+13.5:.1f}] · 기둥 3개 사이에 끼움',
    origin=(CPU_CX, CPU_B, CPU_CZ), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, 30, 0),
    h='받침 3개 위에 얹고 위 기둥 수나사로 같이 조임')
for bx, bz in CPU_POSTS:
    add_spacer(S3, (bx, CPU_B + 1.6, bz), (0, 1, 0), 40, 'CPU 위 기둥', exp=(0, 40, 0), note='수나사가 CPU 보드 구멍을 지나 아래 기둥 암나사로')
    add_spacer(S3, (bx, CPU_B + 41.6, bz), (0, 1, 0), 35, 'CPU 위 기둥 끝', exp=(0, 56, 0), note='아래 기둥 암나사에 이어 끼움')
for bx, bz in BODY_POSTS:
    add_spacer(S3, (bx, MF_T, bz), (0, 1, 0), 40, '몸통 기둥', nut_face=(bx, BOT, bz), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
for bz, tag in ((-75.0, '앞'), (-25.0, '가운데')):
    panel(S3, 'frame-mid-pcb', f'기둥 묶음 판 {tag} (중프레임 PCB)', (0, SHIM_B, bz), (1, 0, 0), (0, 1, 0), exp=(0, 30, 0),
          note='왼 · 오른 기둥을 묶어 흔들리지 않게 함 · 두께 1.6이 CPU 보드 두께와 짝', h='기둥 위에 얹고 위 기둥 수나사로 같이 조임')
for bx, bz in BODY_POSTS:
    add_spacer(S3, (bx, SHIM_B + 1.6, bz), (0, 1, 0), 40, '몸통 기둥 위', exp=(0, 40, 0), note='수나사가 묶음 판을 지나 아래 기둥 암나사로')
    add_spacer(S3, (bx, SHIM_B + 41.6, bz), (0, 1, 0), 15, '몸통 기둥 끝', exp=(0, 56, 0), note='아래 기둥 암나사에 이어 끼움')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 몸통 · 다리 · 꼬리
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
for cz, tag in ((-40.0, '앞'), (40.0, '뒤')):
    panel(S4, 'frame-main-plastic', f'등판 {tag} (메인 플라스틱 8×12)', (0, DECK_B, cz), (1, 0, 0), (0, 1, 0), exp=(0, 30, 0), note='기둥 7개 위')
panel(S4, 'frame-mid-pcb', '등판 이음 판 (중프레임 PCB)', (0, DECK_B, 0), (1, 0, 0), (0, -1, 0), exp=(0, -14, 0), note='등판 두 장의 이음매 아래')
for bx in (-35.0, 35.0):
    for bz in (-5.0, 5.0):
        fasten_bolt(S4, (bx, DECK_T, bz), (0, 1, 0), 3.2, '등판 이음 체결')
# 옆구리: 등판 밑 L자에 매달림
for sx, sd in SIDES:
    for bz in (-15.0, 15.0):
        bracket(S4, 'l-frame-2x2', f'옆구리 받침 {sd} (L자 2×2)', (SIDE_X * sx, DECK_B, bz), (-sx, 0, 0), (0, -1, 0), exp=(0, -14, 0))
        for bx in (45.0, 55.0):
            fasten_bolt(S4, (bx * sx, DECK_T, bz), (0, 1, 0), 2.6, f'옆구리 받침 {sd} 체결')
    panel(S4, 'frame-5x13-pcb', f'옆구리 {sd} (5×13 PCB)', (SIDE_X * sx, DECK_B - 19, 0), (0, 0, 1), (sx, 0, 0), exp=(24 * sx, 0, 0), note='y [89, 127] · z [-59, 59]')
    for bz in (-15.0, 15.0):
        fasten_bolt(S4, ((SIDE_X + 1.6) * sx, DECK_B - 14, bz), (sx, 0, 0), 2.6, f'옆구리 {sd} 체결')
# 다리: 옆구리에서 서포트 40 + 5로 바퀴 바깥까지 나감. 겉판을 15 mm 띄워 두툼한 다리
LEG_CY = DECK_B - 59            # 68 → 다리 판 y [9, 127]
SHELL_X = LEG_X + 1.6 + 15      # 122.2
SHELL_CY = LEG_CY - 5           # 63 → y [18, 108]
for sx, sd in SIDES:
    for cz, tag in ((-50.0, '앞'), (50.0, '뒤')):
        nm = f'{sd} {tag}'
        spots = [(y, z) for y in (DECK_B - 4, DECK_B - 24) for z in (cz - 5, cz + 5)]
        for y, z in spots:
            add_spacer(S4, ((SIDE_X + 1.6) * sx, y, z), (sx, 0, 0), 40, f'{nm} 다리 기둥', nut_face=(SIDE_X * sx, y, z), note='옆구리에서 바퀴 위로 나감')
            add_spacer(S4, ((SIDE_X + 41.6) * sx, y, z), (sx, 0, 0), 5, f'{nm} 다리 기둥 끝', exp=(30 * sx, 0, 0), note='기둥 암나사에 이어 끼움')
        panel(S4, 'frame-5x13-pcb', f'{nm} 다리 (5×13 PCB)', (LEG_X * sx, LEG_CY, cz), (0, 1, 0), (sx, 0, 0), exp=(44 * sx, 0, 0), note='세로 · y [9, 127] · 바퀴 바깥')
        for y, z in spots:
            fasten_bolt(S4, ((LEG_X + 1.6) * sx, y, z), (sx, 0, 0), 1.6, f'{nm} 다리 체결', nut=False)
        corners = [(y, z) for y in (SHELL_CY - 40, SHELL_CY + 40) for z in (cz - 15, cz + 15)]
        for y, z in corners:
            add_spacer(S4, ((LEG_X + 1.6) * sx, y, z), (sx, 0, 0), 15, f'{nm} 다리 겉판 받침', nut_face=(LEG_X * sx, y, z), exp=(56 * sx, 0, 0), note='다리를 두툼하게')
        panel(S4, 'frame-mid-plastic', f'{nm} 다리 겉판 (중 플라스틱)', (SHELL_X * sx, SHELL_CY, cz), (0, 1, 0), (sx, 0, 0), exp=(76 * sx, 0, 0), note='y [18, 108]')
        panel(S4, 'frame-option-plastic', f'{nm} 발 (옵션 플라스틱)', ((SHELL_X + 1.6) * sx, SHELL_CY - 35, cz), (0, 0, 1), (sx, 0, 0), exp=(90 * sx, 0, 0), note='발 부분을 한 겹 더')
        for y, z in corners:
            foot = y < SHELL_CY
            fasten_bolt(S4, ((SHELL_X + (3.2 if foot else 1.6)) * sx, y, z), (sx, 0, 0), 3.2 if foot else 1.6, f'{nm} 다리 겉판 체결', nut=False)
        for z in (cz - 5, cz + 5):
            fasten_bolt(S4, ((SHELL_X + 3.2) * sx, SHELL_CY - 30, z), (sx, 0, 0), 3.2, f'{nm} 발 체결')
# 가슴판 · 엉덩이판
for sz, tag in ((-1.0, '가슴판'), (1.0, '엉덩이판')):
    for bx in (-15.0, 15.0):
        bracket(S4, 'l-frame-2x2', f'{tag} 받침 (L자 2×2)', (bx, DECK_B, 79.0 * sz), (0, 0, -sz), (0, -1, 0), exp=(0, -14, 0))
        for bz in (65.0, 75.0):
            fasten_bolt(S4, (bx, DECK_T, bz * sz), (0, 1, 0), 2.6, f'{tag} 받침 체결')
    panel(S4, 'frame-5x13-pcb', f'{tag} (5×13 PCB)', (0, DECK_B - 19, 79.0 * sz), (1, 0, 0), (0, 0, sz), exp=(0, 0, 24 * sz), note='y [89, 127] · x [-59, 59]')
    for bx in (-15.0, 15.0):
        fasten_bolt(S4, (bx, DECK_B - 14, 80.6 * sz), (0, 0, sz), 2.6, f'{tag} 체결')
# 가슴 아래판: 앞 기둥 묶음 판 밑 L자에 / 엉덩이 아래판: 옵션 PCB로 엉덩이판에 이어 붙임
for bx in (-25.0, 25.0):
    bracket(S4, 'l-frame-2x2', '가슴 아래판 받침 (L자 2×2)', (bx, SHIM_B, -84.0), (0, 0, 1), (0, -1, 0), exp=(0, -14, 0))
    for bz in (-80.0, -70.0):
        fasten_bolt(S4, (bx, SHIM_B + 1.6, bz), (0, 1, 0), 2.6, '가슴 아래판 받침 체결')
panel(S4, 'frame-5x13-pcb', '가슴 아래판 (5×13 PCB)', (0, SHIM_B + 1, -84.0), (1, 0, 0), (0, 0, -1), exp=(0, 0, -34), note='y [52, 90] · 가슴판 아래로 이어지는 앞면')
for bx in (-25.0, 25.0):
    fasten_bolt(S4, (bx, SHIM_B - 14, -85.6), (0, 0, -1), 2.6, '가슴 아래판 체결')
for sx, sd in SIDES:
    panel(S4, 'frame-option-pcb', f'엉덩이 이음 판 {sd} (옵션 PCB)', (20.0 * sx, DECK_B - 39, 79.0), (0, 1, 0), (0, 0, -1), exp=(0, 0, -14), note='엉덩이판과 아래판을 안쪽에서 이음')
panel(S4, 'frame-5x13-pcb', '엉덩이 아래판 (5×13 PCB)', (0, DECK_B - 57.8, 79.0), (1, 0, 0), (0, 0, 1), exp=(0, 0, 34), note='y [50, 88] · 뒤 모터 귀 위')
for sx in (-1, 1):
    for bx, dy in ((25.0, 24), (15.0, 34), (15.0, 44), (25.0, 54)):
        fasten_bolt(S4, (bx * sx, DECK_B - dy, 80.6), (0, 0, 1), 3.2, '엉덩이 이음 체결')
# 어깨 덮개: 다리 안쪽 L자 위에 얹혀 바퀴 위를 덮음 (몸통이 다리까지 이어져 보임)
for sx, sd in SIDES:
    for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
        for bz in (35.0, 65.0):
            bracket(S4, 'l-frame-2x2', f'어깨 받침 {sd} {tag} (L자 2×2)', (LEG_X * sx, DECK_B, bz * sz), (-sx, 0, 0), (0, -1, 0), exp=(20 * sx, -14, 0))
            fasten_bolt(S4, ((LEG_X + 1.6) * sx, DECK_B - 14, bz * sz), (sx, 0, 0), 2.6, f'어깨 받침 {sd} {tag} 체결')
        panel(S4, 'frame-mid-plastic', f'어깨 덮개 {sd} {tag} (중 플라스틱)', (86.6 * sx, DECK_B, 45.0 * sz), (0, 0, 1), (0, 1, 0), exp=(40 * sx, 30, 0), note='바퀴 위를 덮는 넓은 몸통 · |x| [67, 107]')
        for bz in (35.0, 65.0):
            for bx in (LEG_X - 14, LEG_X - 4):
                fasten_bolt(S4, (bx * sx, DECK_T, bz * sz), (0, 1, 0), 2.6, f'어깨 덮개 {sd} {tag} 체결')
# 등 혹: 등판 뒤 위에 한 단, 둘레를 60° 경사판으로 둥글림, 위에 한 단 더
REAR_POSTS = [(bx, bz) for bx in (-35.0, 35.0) for bz in (25.0, 75.0)]
FRONT_POSTS = [(bx, bz) for bx in (-35.0, 35.0) for bz in (-75.0, -25.0)]
for bx, bz in REAR_POSTS:
    add_spacer(S4, (bx, DECK_T, bz), (0, 1, 0), 20, '등 혹 기둥', nut_face=None if (bx, bz) in POSTS else (bx, DECK_B, bz), exp=(0, 34, 0),
               note='수나사가 등판을 지나 몸통 기둥 암나사(또는 아래 너트)로')
HE = {'왼': ((-59.0, HUMP_B, 40.0), (-1, 0, 0)), '오른': ((59.0, HUMP_B, 40.0), (1, 0, 0)), '뒤': ((0, HUMP_B, 79.0), (0, 0, 1)), '앞': ((0, HUMP_B, 1.0), (0, 0, -1))}
panel(S4, 'frame-main-pcb', '등 혹 판 (메인 PCB 8×12)', (0, HUMP_B, 40.0), (1, 0, 0), (0, 1, 0), exp=(0, 60, 0), note=f'y {HUMP_B:.1f}')
for bx, bz in REAR_POSTS:
    fasten_bolt(S4, (bx, HUMP_B + 1.6, bz), (0, 1, 0), 1.6, '등 혹 체결', nut=False)
for tag, (edge, h) in HE.items():
    offs = (-25.0, 25.0) if h[0] else ((-15.0, 15.0) if h[2] < 0 else (-25.0, 25.0))
    pts = [(edge[0], edge[1], edge[2] + o) if h[0] else (edge[0] + o, edge[1], edge[2]) for o in offs]
    for e in pts:
        slope_corner(S4, e, h, 1.6, f'등 경사 {tag}')
    slope(S4, 'frame-mid-pcb', f'등 경사 {tag} (중프레임 PCB)', edge, h, 9.0)
    for e in pts:
        for s in (4.0, 14.0):
            slope_bolt(S4, e, h, s, 1.6, f'등 경사 {tag} 체결')
for bx in (-25.0, 25.0):
    for bz in (25.0, 55.0):
        add_spacer(S4, (bx, HUMP_B + 1.6, bz), (0, 1, 0), 10, '등 꼭대기 받침', nut_face=(bx, HUMP_B, bz), exp=(0, 74, 0))
panel(S4, 'frame-half-pcb', '등 꼭대기 (반판 PCB 6×8)', (0, HUMP_B + 11.6, 40.0), (0, 0, 1), (0, 1, 0), exp=(0, 92, 0), note='등을 둥글게 한 단 더')
for bx in (-25.0, 25.0):
    for bz in (25.0, 55.0):
        fasten_bolt(S4, (bx, HUMP_B + 13.2, bz), (0, 1, 0), 1.6, '등 꼭대기 체결', nut=False)
# 꼬리: 엉덩이판 L자 밑에 경첩, 소7 68mm이 매달려 흔들린다
TAIL_Z = 99.6
TG = 'tail'
bracket(S4, 'l-frame-2x2', '꼬리 받침 (L자 2×2)', (0, DECK_B, 80.6), (0, -1, 0), (0, 0, 1), exp=(0, 0, 20))
for y in (DECK_B - 4, DECK_B - 14):
    fasten_bolt(S4, (0, y, 81.6), (0, 0, 1), 2.6, '꼬리 받침 체결')
hinge(S4, '꼬리 경첩 (경첩 3×3)', (0, DECK_B - 1, TAIL_Z), (0, 0, 1), (0, -1, 0), 90.0, 'tail', exp=(0, -14, 10))
fasten_bolt(S4, (0, DECK_B, TAIL_Z - 5), (0, 1, 0), 2.0, '꼬리 경첩 체결')
panel(S4, 'frame-s7-pcb', '꼬리 (소7 68mm PCB)', (0, DECK_B - 39, TAIL_Z + 3), (0, -1, 0), (0, 0, 1), exp=(0, -10, 24), note='움직일 때 흔들림', group=TG)
fasten_bolt(S4, (0, DECK_B - 9, TAIL_Z + 4.6), (0, 0, 1), 2.6, '꼬리 체결', group=TG)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 머리 뼈대 (머리 받침 · 기둥 · 코 서보 · 막대 1 고정판)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
COL_Z = (-135.0, -85.0)
for sx, sd in SIDES:
    panel(S5, 'frame-5x13-pcb', f'머리 받침 {sd} (5×13 PCB)', (40.0 * sx, DECK_T, -80.0), (0, 0, 1), (0, 1, 0), exp=(0, 26, -20),
          note='등판 앞에서 60 mm 나옴 · 가운데 42 mm는 코 자리')
for bx, bz in FRONT_POSTS:
    fasten_bolt(S5, (bx, HB_T, bz), (0, 1, 0), 3.2, '머리 받침 · 등판 체결', nut=False)
for sx, sd in SIDES:
    for cz, tag in zip(COL_Z, ('앞', '뒤')):
        bracket(S5, 'l-frame-2x6', f'머리 기둥 {sd} {tag} (L자 2×6)', (31.0 * sx, HB_T, cz), (sx, 0, 0), (0, 1, 0), exp=(6 * sx, 30, 0), note=f'세운 다리 x [{31*sx:+.0f},{32*sx:+.0f}]')
        for bx in (35.0, 45.0):
            fasten_bolt(S5, (bx * sx, HB_T + 1, cz), (0, 1, 0), 2.6, f'머리 기둥 {sd} {tag} 체결')
add(S5, 'servo-digital', '코 서보 OUT1 (서보모터)', (39.5, OY, -110.0), (33, 20, 40), BLACK, 'servo',
    f'몸통 x [23, 56] · y [{OY-10:.1f}, {OY+10:.1f}] · z [-130, -90] · 귀 = 오른 기둥 맨 위 구멍 · 출력축 -X (y {OY:.1f}, z {OZ:.0f})',
    origin=(56.0, OY, -110.0), shaft=(15.8, OY, OZ), up=(-1, 0, 0), xdir=(0, 0, 1), exp=(34, 20, 0),
    h='귀 구멍 4곳을 오른 기둥 맨 위 두 구멍에 볼트 3×6 + 너트')
for cz in COL_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S5, (31.0, OY + dy, cz), (-1, 0, 0), 3.4, '코 서보 귀 체결')
panel(S5, 'frame-m6-pcb', '왼쪽 기둥 묶음 판 (중6 PCB)', (-32.0, OY, -110.0), (0, 0, 1), (-1, 0, 0), exp=(-18, 0, 0), note='왼 기둥 바깥 · 고정판을 받침')
for cz in COL_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S5, (-33.6, OY + dy, cz), (-1, 0, 0), 2.6, '왼쪽 기둥 묶음 체결')
for dy in (-5.0, 5.0):
    add_spacer(S5, (-32.0, OY + dy, -105.0), (1, 0, 0), 20, '코 고정판 받침', nut_face=(-33.6, OY + dy, -105.0), exp=(8, 24, 0), note='묶음 판에서 안쪽으로')
panel(S5, 'frame-m6-pcb', '코 고정판 (중6 PCB)', (-12.0, OY, -105.0), (0, 0, 1), (1, 0, 0), exp=(6, 40, 0),
      note=f'막대 1이 걸리는 고정점 A = 앞 끝 구멍 (y {OY:.1f}, z -130)')
for dy in (-5.0, 5.0):
    fasten_bolt(S5, (-10.4, OY + dy, -105.0), (1, 0, 0), 1.6, '코 고정판 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 코 (마디 3 · 경첩 2 · 막대 2 · 후크 4)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
def W2(p, x): return (x, OY + p[1], OZ - p[0])              # 코 평면 (f, v) → 월드
def Dir(a): return (0.0, math.sin(a), -math.cos(a))
def seg(k, s, t, x): return W2(add2(REST['P'][k], rot2((s, t), REST['th'][k])), x)
def sS(k): return Dir(REST['th'][k])                        # 코끝 쪽
def sT(k): return Dir(REST['th'][k] + math.pi / 2)          # 말리는 쪽
def neg(v): return tuple(-c for c in v)
G1, G2, G3 = 'trunk1', 'trunk2', 'trunk3'
RX = OX + 9.0               # 9.2 = 마디 판 오른쪽 가장자리 = 팔 판 안쪽 면
LX = OX - 9.0               # -8.8
R1, R2 = RX + 1.6, RX + 3.2 # 10.8 팔 판 바깥 면(= 막대 2 안쪽) · 12.4
# 팔
add(S6, 'wheel-guide-30-servo', '코 허브 (휠가이드 서보)', (R1 + 4.0, OY, OZ), (8.0, 30, 30), WHITE, 'disc',
    f'평평한 면 x {R1:.1f} · 코 서보 축에 0.2 mm 더 깊게 끼움', axis=0, origin=(R1, OY, OZ), xdir=sS(0), up=(1, 0, 0), exp=(6, 0, -30), group=G1,
    h='서보 출력축에 끼움 (끝까지)')
panel(S6, 'frame-mid-plastic', '코 팔 판 (중 플라스틱)', seg(0, 30, 5, RX), sS(0), (1, 0, 0), exp=(-20, 0, -30), group=G1,
      note='서보가 직접 돌리는 첫 마디의 옆판', h='휠가이드 ±10 구멍에 볼트 3×10 + 너트, 가운데 구멍으로 서보 축에 볼트 2.6×10')
for s in (-10.0, 10.0):
    fasten_bolt(S6, seg(0, s, 0, RX), (-1, 0, 0), 4.0, '코 팔 허브 체결', bolt_id='bolt-m3x10', group=G1)
fasten_tapping(S6, seg(0, 0, 0, RX), (-1, 0, 0), '코 팔 서보 축 고정', group=G1)
# 마디 1
for s in (20.0, 30.0):
    bracket(S6, 'l-frame-2x2', '코 마디 1 받침 (L자 2×2)', seg(0, s, -4.0, RX), (-1, 0, 0), sT(0), exp=(-24, 0, -30), group=G1)
    fasten_bolt(S6, seg(0, s, 10.0, R1), (1, 0, 0), 2.6, '코 팔 · 마디 1 체결', group=G1)
panel(S6, 'frame-option-pcb', '코 마디 1 (옵션 PCB)', seg(0, 35, -5.6, OX), sS(0), sT(0), exp=(-20, -14, -20), group=G1, note='앞을 보는 첫 마디')
for s in (20.0, 30.0):
    for dx in (-5.0, 5.0):
        fasten_bolt(S6, seg(0, s, -5.6, OX + dx), neg(sT(0)), 2.6, '코 마디 1 체결', group=G1)
th = [v / DEG for v in REST['th']]
hinge(S6, '코 경첩 1 (경첩 3×3)', seg(0, 55, -4.0, OX), sS(0), sT(0), th[1] - th[0], G2, group=G1, exp=(0, -10, -30))
for dx in (-5.0, 5.0):
    fasten_bolt(S6, seg(0, 50, -3.0, OX + dx), sT(0), 2.6, '코 경첩 1 위 체결', group=G1)
# 마디 2
panel(S6, 'frame-option-pcb', '코 마디 2 (옵션 PCB)', seg(1, 20, -4.6, OX), sS(1), sT(1), exp=(0, -34, -10), group=G2, note='경첩 축 사이 40 mm')
bracket(S6, 'l-frame-2x2', '코 마디 2 레버 (L자 2×2)', seg(1, 5, -4.6, LX), (1, 0, 0), neg(sT(1)), exp=(0, -34, 20), group=G2, note='막대 1이 미는 레버 · 바깥 구멍')
for dx in (-5.0, 5.0):
    fasten_bolt(S6, seg(1, 5, -2.0, OX + dx), sT(1), 3.6, '코 경첩 1 아래 · 레버 체결', group=G2)
hinge(S6, '코 경첩 2 (경첩 3×3)', seg(1, 40, -3.0, OX), sS(1), sT(1), th[2] - th[1], G3, group=G2, exp=(0, -40, -30))
for dx in (-5.0, 5.0):
    fasten_bolt(S6, seg(1, 35, -2.0, OX + dx), sT(1), 2.6, '코 경첩 2 위 체결', group=G2)
# 마디 3
panel(S6, 'frame-m6-pcb', '코 마디 3 (중6 PCB)', seg(2, 30, -4.6, OX), sS(2), sT(2), exp=(0, -56, 0), group=G3, note='경첩에서 코끝까지 60 mm')
for dx in (-5.0, 5.0):
    fasten_bolt(S6, seg(2, 5, -2.0, OX + dx), sT(2), 2.6, '코 경첩 2 아래 체결', group=G3)
for s in (15.0, 25.0):
    bracket(S6, 'l-frame-2x2', '코 마디 3 레버 받침 (L자 2×2)', seg(2, s, -4.6, RX), (-1, 0, 0), neg(sT(2)), exp=(0, -56, 20), group=G3)
    for dx in (-5.0, 5.0):
        fasten_bolt(S6, seg(2, s, -3.0, OX + dx), sT(2), 2.6, '코 마디 3 레버 받침 체결', group=G3)
panel(S6, 'frame-option-pcb', '코 마디 3 레버 (옵션 PCB)', seg(2, 20, -23.6, RX), sS(2), (1, 0, 0), exp=(26, -56, 20), group=G3, note='막대 2가 당기는 레버 · 모서리 구멍 (s 5, t -28.6)')
for s in (15.0, 25.0):
    fasten_bolt(S6, seg(2, s, -18.6, R1), (1, 0, 0), 2.6, '코 마디 3 레버 체결', group=G3)
# 코끝: 앞뒤에 한 겹씩 띄워 도톰하게
for sg, tag in ((1, '앞'), (-1, '뒤')):
    face = -3.0 if sg > 0 else -4.6
    n = sT(2) if sg > 0 else neg(sT(2))
    dxs = (-5.0, 5.0)
    ss = (35.0, 55.0) if sg > 0 else (45.0,)
    for s in ss:
        for dx in dxs:
            add_spacer(S6, seg(2, s, face, OX + dx), n, 5, f'코끝 {tag} 받침', nut_face=seg(2, s, -4.6 if sg > 0 else -3.0, OX + dx), group=G3, exp=tuple(-60 * (i == 1) + v * 12 for i, v in enumerate(n)))
    panel(S6, 'frame-option-plastic', f'코끝 {tag} 판 (옵션 플라스틱)', seg(2, 50, face + sg * 5, OX), sS(2), n, exp=tuple(-60 * (i == 1) + v * 24 for i, v in enumerate(n)), group=G3, note='도톰한 코끝')
    for s in ss:
        for dx in dxs:
            fasten_bolt(S6, seg(2, s, face + sg * 6.6, OX + dx), n, 1.6, f'코끝 {tag} 체결', nut=False, group=G3)
# 막대와 후크
def rod(name, a, b, x, group, exp, note):
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    panel(S6, 'frame-s7-pcb', name, W2(m, x), Dir(math.atan2(b[1] - a[1], b[0] - a[0])), (1, 0, 0), exp=exp, group=group, note=note, h='양 끝을 후크로 끼움 (돌아가는 관절)')
rod('코 막대 1 (소7 68mm PCB)', TRK['A'], REST['B1'], LX - 1.6, 'bar1', (-20, 0, 0), '고정판 A ↔ 마디 2 레버 · 구멍 ±30 = 60 mm')
hook(S6, '막대 1 위 관절 (후크 S35)', W2(TRK['A'], LX - 3.2), (-1, 0, 0), 'bar1')
hook(S6, '막대 1 아래 관절 (후크 S35)', W2(REST['B1'], LX - 1.6), (-1, 0, 0), 'bar1')
rod('코 막대 2 (소7 68mm PCB)', REST['C'], REST['B2'], R1, 'bar2', (24, 0, 0), '팔 판 C ↔ 마디 3 레버 · 구멍 ±25 = 50 mm')
hook(S6, '막대 2 위 관절 (후크 S35)', W2(REST['C'], R2), (1, 0, 0), 'bar2')
hook(S6, '막대 2 아래 관절 (후크 S35)', W2(REST['B2'], R2), (1, 0, 0), 'bar2')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 귀 (서보 · 돌리는 막대 · 미는 막대 2 · 경첩 4 · 귀 2)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
panel(S7, 'frame-mid-pcb', '귀 서보 받침 판 (중프레임 PCB)', (0, DECK_T, -50.0), (0, 0, 1), (0, 1, 0), exp=(0, 20, 0), note='등판 위 가운데')
EAR_SY = HB_T + 25 - 21.6       # 133.6 서보 몸통 바닥 (귀 밑면 155.2 = 서포트 20 + 5 위)
CRANK_Y = EAR_SY + 45.0         # 178.6 돌리는 막대 아랫면
for bx in (-5.0, 5.0):
    for bz in (-75.0, -25.0):
        add_spacer(S7, (bx, HB_T, bz), (0, 1, 0), 20, '귀 서보 기둥', nut_face=(bx, DECK_B, bz), exp=(0, 30, 0), note='수나사가 받침 판 · 등판을 지나 아래 너트')
        add_spacer(S7, (bx, HB_T + 20, bz), (0, 1, 0), 5, '귀 서보 기둥 끝', exp=(0, 42, 0), note='기둥 암나사에 이어 끼움')
add(S7, 'servo-digital', '귀 서보 OUT2 (서보모터)', (0, EAR_SY + 16.5, -50.0), (20, 33, 40), BLACK, 'servo',
    f'세움 · 출력축 위쪽 (0, ·, -40)', origin=(0, EAR_SY, -50.0), shaft=(0, EAR_SY + 40.2, -40.0), up=(0, 1, 0), xdir=(0, 0, -1), exp=(0, 60, 0),
    h='귀 구멍 4곳을 기둥 위에 얹고 볼트 3×6')
for bx in (-5.0, 5.0):
    for bz in (-75.0, -25.0):
        fasten_bolt(S7, (bx, EAR_SY + 24, bz), (0, 1, 0), 2.4, '귀 서보 체결', nut=False)
CG_ = 'crank'
add(S7, 'wheel-guide-30-servo', '귀 허브 (휠가이드 서보)', (0, CRANK_Y - 4, -40.0), (30, 8, 30), WHITE, 'disc', f'평평한 면 y {CRANK_Y:.1f}', axis=1,
    origin=(0, CRANK_Y, -40.0), xdir=(0, 0, 1), up=(0, -1, 0), exp=(0, 74, 0), group=CG_, h='서보 출력축에 끼움')
panel(S7, 'frame-s7-pcb', '귀 돌리는 막대 (소7 68mm PCB)', (0, CRANK_Y, -40.0), (0, 0, 1), (0, 1, 0), exp=(0, 86, 0), group=CG_, note='앞 구멍 = 오른귀, 뒤 구멍 = 왼귀',
      h='휠가이드 ±10 구멍에 볼트 3×10 + 너트, 가운데로 서보 축에 볼트 2.6×10')
for dz in (-10.0, 10.0):
    fasten_bolt(S7, (0, CRANK_Y + 1.6, -40.0 + dz), (0, 1, 0), 4.0, '귀 돌리는 막대 체결', bolt_id='bolt-m3x10', group=CG_)
fasten_tapping(S7, (0, CRANK_Y + 1.6, -40.0), (0, 1, 0), '귀 서보 축 고정', group=CG_)
EAR_CY = HB_T + 50.6            # 180.8 귀 판 가운데 y
def ear_pt(sx, x, y, z):
    """귀가 닫힌 자세의 점(x는 바깥 +)을 기본 자세로 돌림"""
    b = EAR_OPEN[int(sx)] * DEG
    dx, dz = x - EAR_HX, z - EAR_HZ
    return (sx * (EAR_HX + dx * math.cos(b) + dz * math.sin(b)), y, EAR_HZ - dx * math.sin(b) + dz * math.cos(b))
def ear_dir(sx, x, y, z):
    b = EAR_OPEN[int(sx)] * DEG
    return (sx * (x * math.cos(b) + z * math.sin(b)), y, -x * math.sin(b) + z * math.cos(b))
for sx, sd in SIDES:
    EG, BG = ('earR', 'ebarR') if sx > 0 else ('earL', 'ebarL')
    panel(S7, 'frame-option-pcb', f'귀 기둥 받침 판 {sd} (옵션 PCB)', (50.0 * sx, HB_T, -60.0), (0, 0, 1), (0, 1, 0), exp=(0, 24, 0), note='머리 받침 위')
    bracket(S7, 'l-frame-2x6', f'귀 기둥 {sd} (L자 2×6)', (59.0 * sx, HB_T + 1.6, -75.0), (-sx, 0, 0), (0, 1, 0), exp=(0, 36, 0), note='귀 경첩 2개를 다는 기둥')
    for bx in (45.0, 55.0):
        fasten_bolt(S7, (bx * sx, HB_T + 2.6, -75.0), (0, 1, 0), 5.8, f'귀 기둥 {sd} 체결')
    fasten_bolt(S7, (45.0 * sx, HB_T + 1.6, -45.0), (0, 1, 0), 4.8, f'귀 기둥 받침 판 {sd} 체결')     # x 55는 다리 기둥 너트 자리라 비움
    for hy in (EAR_CY - 30, EAR_CY):
        hinge(S7, f'귀 경첩 {sd} (경첩 3×3)', (59.0 * sx, hy, EAR_HZ), (0, 0, 1), (sx, 0, 0), EAR_OPEN[int(sx)], EG, exp=(24 * sx, 0, 0))
        for dy in (-5.0, 5.0):
            fasten_bolt(S7, (60.0 * sx, hy + dy, -75.0), (sx, 0, 0), 2.0, f'귀 경첩 {sd} 기둥 쪽 체결')
    out, fwd = ear_dir(sx, 1, 0, 0), ear_dir(sx, 0, 0, 1)
    panel(S7, 'frame-half-pcb', f'{sd}쪽 귀 (반판 PCB 6×8)', ear_pt(sx, 57.4, EAR_CY, -40.0), fwd, out, exp=(40 * sx, 0, 14), group=EG, note='경첩 바깥 날개에 달려 벌어짐')
    for hy in (EAR_CY - 30, EAR_CY):
        for dy in (-5.0, 5.0):
            fasten_bolt(S7, ear_pt(sx, 60.0, hy + dy, -65.0), out, 2.6, f'귀 경첩 {sd} 귀 쪽 체결', group=EG)
    bracket(S7, 'l-frame-2x2', f'{sd}쪽 귀 손잡이 (L자 2×2)', ear_pt(sx, 57.4, CRANK_Y + 3.2, -45.0), neg(out), (0, 1, 0), exp=(-10 * sx, 14, 0), group=EG, note='미는 막대가 걸리는 자리')
    for y in (CRANK_Y + 7.2, CRANK_Y + 17.2):
        fasten_bolt(S7, ear_pt(sx, 59.0, y, -45.0), out, 2.6, f'{sd}쪽 귀 손잡이 체결', group=EG)
    SCY = EAR_CY + 2.5          # 배틀무기 S: 넓은 쪽이 위
    spots = [(y, z) for y in (SCY - 27.5, SCY + 32.5) for z in (-45.0, -15.0)]
    for y, z in spots:
        add_spacer(S7, ear_pt(sx, 59.0, y, z), out, 7, f'{sd}쪽 귀 겉판 받침', nut_face=ear_pt(sx, 57.4, y, z), exp=(52 * sx, 0, 16), group=EG)
    panel(S7, 'battle-s', f'{sd}쪽 귀 겉판 (배틀무기 S)', ear_pt(sx, 66.0, SCY, -30.0), (fwd if sx > 0 else neg(fwd)), out, WHITE, exp=(66 * sx, 0, 20), group=EG, note='넓고 하얀 귀')
    for y, z in spots:
        fasten_bolt(S7, ear_pt(sx, 67.6, y, z), out, 1.6, f'{sd}쪽 귀 겉판 체결', nut=False, group=EG)
    a = (0.0, -40.0 - 20.0 * sx); bx_, _, bz_ = ear_pt(sx, 43.4, 0, -45.0)
    dl = math.hypot(bx_ - a[0], bz_ - a[1]); assert abs(dl - 60) < 1e-3, dl
    panel(S7, 'frame-s7-pcb', f'귀 미는 막대 {sd} (소7 68mm PCB)', ((a[0] + bx_) / 2, CRANK_Y + 1.6, (a[1] + bz_) / 2), (bx_ - a[0], 0, bz_ - a[1]), (0, 1, 0), exp=(0, 100, 0), group=BG,
          note='돌리는 막대 ↔ 귀 손잡이 · 구멍 ±30 = 60 mm', h='양 끝을 후크로 끼움')
    hook(S7, f'귀 막대 안쪽 관절 {sd} (후크 S35)', (a[0], CRANK_Y + 3.2, a[1]), (0, 1, 0), BG)
    hook(S7, f'귀 막대 바깥 관절 {sd} (후크 S35)', (bx_, CRANK_Y + 4.2, bz_), (0, 1, 0), BG)

# ═══════════════════════════════════════════════════════════════════════
# ── 08 머리 덮개 (정수리 · 볼 · 이마 · 엄니)
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
CROWN_Z, FACE_Z, BROW_Z = -110.0, -140.2, -150.0      # 볼 안쪽 면은 코 서보 귀(z -140)를 비켜 감
CROWN_POSTS = [(-25.0, -75.0), (25.0, -75.0)]      # 앞쪽은 옆머리 판 두 장이 받침
for bx, bz in CROWN_POSTS:
    add_spacer(S8, (bx, HB_T, bz), (0, 1, 0), 40, '정수리 기둥', nut_face=(bx, DECK_B, bz), exp=(0, 30, 0), note='머리 받침에서 위로')
    add_spacer(S8, (bx, HB_T + 40, bz), (0, 1, 0), 40, '정수리 기둥 위', exp=(0, 44, 0), note='기둥 암나사에 이어 끼움')
CHEEK_CY = CROWN_B - 1.6 - 59   # 149.6 → y [90.6, 208.6]
for sx, sd in SIDES:
    bracket(S8, 'l-frame-2x2', f'볼 아래 받침 {sd} (L자 2×2)', (25.0 * sx, DECK_T, FACE_Z), (0, 0, 1), (0, -1, 0), exp=(0, -16, 0))
    for bz in (-135.0, -125.0):
        fasten_bolt(S8, (25.0 * sx, HB_T, bz), (0, 1, 0), 2.6, f'볼 아래 받침 {sd} 체결')
    panel(S8, 'frame-5x13-pcb', f'볼 {sd} (5×13 PCB)', (40.0 * sx, CHEEK_CY, FACE_Z), (0, 1, 0), (0, 0, -1), exp=(0, 0, -34), note='얼굴 앞면 · 가운데 42 mm 틈으로 코가 나옴')
    fasten_bolt(S8, (25.0 * sx, DECK_T - 14, FACE_Z - 1.6), (0, 0, -1), 2.6, f'볼 {sd} 아래 체결')
# 옆머리: 머리 받침과 정수리를 잇는 옆판 (정수리를 받치고 옆을 채움)
WALL_CY = CROWN_B - 45.2        # 165.0 → y [120, 210]
WALL_Z = (-115.0, -95.0)
for sx, sd in SIDES:
    for bz in WALL_Z:
        bracket(S8, 'l-frame-2x2', f'옆머리 아래 받침 {sd} (L자 2×2)', (59.0 * sx, HB_T, bz), (-sx, 0, 0), (0, 1, 0), exp=(0, 16, 0))
        for bx in (45.0, 55.0):
            fasten_bolt(S8, (bx * sx, HB_T + 1, bz), (0, 1, 0), 2.6, f'옆머리 아래 받침 {sd} 체결')
    panel(S8, 'frame-mid-plastic', f'옆머리 {sd} (중 플라스틱)', (59.0 * sx, WALL_CY, -110.0), (0, 1, 0), (sx, 0, 0), exp=(30 * sx, 0, 0), note='y [120, 210] · z [-130, -90]')
    for bz in WALL_Z:
        fasten_bolt(S8, (60.6 * sx, HB_T + 14, bz), (sx, 0, 0), 2.6, f'옆머리 {sd} 아래 체결')
        bracket(S8, 'l-frame-2x2', f'옆머리 위 받침 {sd} (L자 2×2)', (59.0 * sx, CROWN_B, bz), (-sx, 0, 0), (0, -1, 0), exp=(-14 * sx, 20, 0))
        fasten_bolt(S8, (60.6 * sx, CROWN_B - 14, bz), (sx, 0, 0), 2.6, f'옆머리 {sd} 위 체결')
panel(S8, 'frame-main-plastic', '정수리 (메인 플라스틱 8×12)', (0, CROWN_B, CROWN_Z), (1, 0, 0), (0, 1, 0), exp=(0, 60, 0), note=f'y {CROWN_B:.1f} · z [-150, -70]')
for bx, bz in CROWN_POSTS:
    fasten_bolt(S8, (bx, CROWN_B + 1.6, bz), (0, 1, 0), 1.6, '정수리 체결', nut=False)
for sx, sd in SIDES:
    for bz in WALL_Z:
        for bx in (45.0, 55.0):
            fasten_bolt(S8, (bx * sx, CROWN_B + 1.6, bz), (0, 1, 0), 2.6, f'옆머리 위 받침 {sd} 체결')
    for bx in (25.0, 45.0):
        bracket(S8, 'l-frame-2x2', f'볼 위 받침 {sd} (L자 2×2)', (bx * sx, CROWN_B, FACE_Z), (0, 0, 1), (0, -1, 0), exp=(0, 44, 10))
        for bz in (-135.0, -125.0):
            fasten_bolt(S8, (bx * sx, CROWN_B + 1.6, bz), (0, 1, 0), 2.6, f'볼 위 받침 {sd} 체결')
        fasten_bolt(S8, (bx * sx, CROWN_B - 14, FACE_Z - 1.6), (0, 0, -1), 2.6, f'볼 {sd} 위 체결')
    edge, h = (40.0 * sx, CROWN_B, BROW_Z), (0, 0, -1)
    for bx in (35.0, 55.0):
        slope_corner(S8, (bx * sx, CROWN_B, BROW_Z), h, 1.6, f'이마 {sd}', first=5.0)
    slope(S8, 'frame-option-plastic', f'이마 {sd} (옵션 플라스틱)', edge, h, 10.0)
    for bx in (35.0, 55.0):
        for s in (5.0, 15.0):
            slope_bolt(S8, (bx * sx, CROWN_B, BROW_Z), h, s, 1.6, f'이마 {sd} 체결')
# 정수리 위 한 단: 둥근 머리
DOME_SPOTS = [(bx, bz) for bx in (-25.0, 25.0) for bz in (-115.0, -85.0)]
for bx, bz in DOME_SPOTS:
    add_spacer(S8, (bx, CROWN_B + 1.6, bz), (0, 1, 0), 10, '머리 꼭대기 받침', nut_face=(bx, CROWN_B, bz), exp=(0, 74, 0))
panel(S8, 'frame-half-pcb', '머리 꼭대기 (반판 PCB 6×8)', (0, CROWN_B + 11.6, -100.0), (0, 0, 1), (0, 1, 0), exp=(0, 92, 0), note='머리를 둥글게 한 단 더')
for bx, bz in DOME_SPOTS:
    fasten_bolt(S8, (bx, CROWN_B + 13.2, bz), (0, 1, 0), 1.6, '머리 꼭대기 체결', nut=False)
# 엄니: 볼 아래쪽에서 앞으로
TUSK_Y = CHEEK_CY - 40          # 109.6
for sx, sd in SIDES:
    for dy in (-5.0, 5.0):
        bracket(S8, 'l-frame-2x2', f'엄니 받침 {sd} (L자 2×2)', (31.0 * sx, TUSK_Y + dy, FACE_Z - 1.6), (sx, 0, 0), (0, 0, -1), exp=(0, 0, -44))
        for bx in (35.0, 45.0):
            fasten_bolt(S8, (bx * sx, TUSK_Y + dy, FACE_Z - 2.6), (0, 0, -1), 2.6, f'엄니 받침 {sd} 체결')
    panel(S8, 'battle-t', f'엄니 {sd} (배틀무기 T)', (29.4 if sx > 0 else -31.0, TUSK_Y + 3.8, FACE_Z - 1.6 - 9 - 21.4), (0, -1, 0), (1, 0, 0), WHITE, exp=(-10 * sx, 0, -60), note='위로 굽은 하얀 엄니')
    for dy in (-5.0, 5.0):
        for dz in (5.0, 13.0):
            fasten_bolt(S8, (29.4 * sx, TUSK_Y + dy, FACE_Z - 1.6 - dz), (-sx, 0, 0), 2.6, f'엄니 {sd} 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심 · 넘어짐 여유 · 코 서보 힘
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['wheel-80-buggy-set'] == 4, '모터 · CPU · 바퀴 수량'

MASS = {
    'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-half-pcb': 18, 'frame-5x13-pcb': 14, 'frame-mid-plastic': 6, 'frame-mid-pcb': 5, 'frame-m6-pcb': 3.3,
    'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4, 'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'hinge-3x3': 3.5, 's-hook-35': 0.5,
    'battery-case-4aa': 125, 'dc-motor-130-rs': 42, 'servo-digital': 44, 'cpu-board-8m': 35, 'bt-module': 10, 'motor-frame-3x3': 4.5, 'wheel-80-buggy-set': 45,
    'wheel-guide-30-servo': 2.5, 'battle-s': 17, 'battle-t': 3.5, 'bolt-m3x6': 0.6, 'bolt-m3x10': 0.8, 'bolt-m26x10': 0.7, 'nut-m3': 0.4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TRUNK_GROUPS = (G1, G2, G3, 'bar1', 'bar2')

def trunk_move(p, pose):
    """기본 자세의 부품 가운데 점을 코 자세 pose로 옮김"""
    g = p['group']; q = (OZ - p['c'][2], p['c'][1] - OY)
    if g in (G1, G2, G3):
        k = (G1, G2, G3).index(g)
        a, b, da = REST['P'][k], pose['P'][k], pose['th'][k] - REST['th'][k]
    else:
        ends = (lambda r: (TRK['A'], r['B1'])) if g == 'bar1' else (lambda r: (r['C'], r['B2']))
        (a, a2), (b, b2) = ends(REST), ends(pose)
        da = math.atan2(b2[1] - b[1], b2[0] - b[0]) - math.atan2(a2[1] - a[1], a2[0] - a[0])
    r = add2(b, rot2((q[0] - a[0], q[1] - a[1]), da))
    return (p['c'][0], OY + r[1], OZ - r[0])

TOTAL_G = sum(part_mass(p) for p in P)
TRUNK_G = sum(part_mass(p) for p in P if p.get('group') in TRUNK_GROUPS)
def cg_at(deg):
    pose, sm = solve_trunk(deg), [0.0, 0.0, 0.0]
    tv = 0.0
    for p in P:
        moving = p.get('group') in TRUNK_GROUPS
        c, m = (trunk_move(p, pose) if moving else p['c']), part_mass(p)
        if moving: tv += m * c[1]
        for i in range(3): sm[i] += m * c[i]
    return tuple(v / TOTAL_G for v in sm), tv, pose
SERVO_T = 4.0 * 10 * 1000      # 서보 최대 힘 4 kg·cm = 40000 g·mm (1단계와 같은 셈법)
TIP = []
for deg in (-70.0, -50.0, -35.0, -20.0, 0.0):
    c, _, pose = cg_at(deg)
    tip = add2(pose['P'][2], rot2((70, -3.8), pose['th'][2]))
    TIP.append((deg, [v / DEG for v in pose['th']], (OY + tip[1], OZ - tip[0]), c, TOTAL_G * (c[2] + WHEEL_Z) / SERVO_T, TOTAL_G * (WHEEL_Z - c[2]) / SERVO_T, math.degrees(math.atan((c[2] + WHEEL_Z) / c[1]))))
MIN_FRONT, MIN_REAR = min(t[4] for t in TIP), min(t[5] for t in TIP)
CG_X, CG_Y, CG_Z = TIP[0][3]
# 코를 드는 힘 = 위치 에너지 변화 ÷ 서보 각도 (가상 일, 마찰 제외)
_v = [cg_at(d)[1] for d in range(-70, 1)]
TORQUE = max((b - a) / DEG for a, b in zip(_v, _v[1:])) / 10     # g·cm
FRONT_OK = MIN_FRONT >= 1.2

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 차체 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 중프레임 이음 · 배터리 2개 아래)', S1)),
    ('02', ('구동 (DC 130 × 4 · 버기 바퀴 × 4)', S2)),
    ('03', ('전자부 · 몸통 기둥 7개 (CPU · 블루투스)', S3)),
    ('04', ('몸통 · 다리 · 꼬리 (등판 · 옆구리 · 다리 4 · 등 혹)', S4)),
    ('05', ('머리 뼈대 (기둥 4 · 코 서보 · 막대 1 고정판)', S5)),
    ('06', ('코 링크 (마디 3 · 경첩 2 · 막대 2 · 후크 4)', S6)),
    ('07', ('귀 링크 (서보 1 → 두 귀 · 경첩 4 · 후크 4)', S7)),
    ('08', ('머리 덮개 (정수리 · 볼 · 이마 · 엄니)', S8)),
    ('09', ('코 동작 범위 · 무게중심 · 넘어짐 여유', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 구동 모터 2개 (DC 130rpm)', 'dc-motor-130-rs', '왼 앞 + 왼 뒤 바퀴 (같은 쪽 두 모터를 한 포트에)'),
    ('M2', '오른쪽 구동 모터 2개 (DC 130rpm)', 'dc-motor-130-rs', '오른 앞 + 오른 뒤 바퀴'),
    ('OUT1', '코 서보 (Digital)', 'servo-digital', f'{TRUNK_MIN:+.0f}° (코 내림, 기본) ~ {TRUNK_MAX:+.0f}° (코 말아 올림) · 구멍 실험 때는 {TRUNK_EXP_MIN:+.0f}°부터'),
    ('OUT2', '귀 서보 (Digital)', 'servo-digital', f'{EAR_MIN:+.0f}° (접음) ~ {EAR_MAX:+.0f}° (폄), 기본 {EAR_REST:+.0f}°'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 가운데 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2 (12V)', 'battery-case-4aa', '차체 아래 앞 · 뒤 (전압 스위치 12V)'),
]

CHANGES = [
    ('몸통 기둥', '이전: 8개, 95 mm (CPU 보드 두께 빠짐)', '이번: 7개, 96.6 mm = 20 + CPU 1.6 + 40 + 35 / 40 + 묶음 판 1.6 + 40 + 15 ((35, 25)는 CPU 보드가 지나가서 뺌). 그래서 등판 위가 모두 1.6 mm 높아짐 (링크 치수는 그대로)'),
    ('막대 1 고정판', '이전: 세로 중6, 앞 왼 기둥에 서포트 7+7+5', '이번: 가로 중6, 왼 기둥 묶음 판에서 서포트 20 × 2. 세로로 두면 막대 1이 고정 볼트 머리를 지나감. 고정점 A 자리는 같음'),
    ('마디 3 레버', '이전: L자 2×2 하나 + 소3 PCB (s 5)', '이번: L자 2×2 둘(s 15 · 25) + 옵션 PCB. 소3은 막대 2가 볼트 머리 위를 지나감. 후크 자리 (5, -28.6)은 같음'),
    ('정수리 · 볼', '이전: 정수리 y 203.6', '이번: y 210.2, z -150 ~ -70 (팔 판 모서리가 y 208.4까지 올라옴). 앞쪽 받침은 서보와 부딪히는 서포트 대신 옆머리 판'),
    ('귀 서보 받침', '이전: 서포트 15 + 7 + 7', '이번: 중프레임 PCB 받침 판 + 서포트 20 + 5 (휠가이드 면 높이를 맞춤)'),
    ('엄니', '이전: 소7 80mm 플라스틱 (검정 막대)', '이번: 배틀무기 T (하얗고 위로 굽은 모양)'),
    ('다리', '이전: 판 1장 + 덮개', '이번: 겉판을 서포트 15로 띄워 두툼하게, 발은 한 겹 더'),
    ('몸통 채우기', '이전: 옆구리와 다리 사이가 비어 있음', '이번: 바퀴 위를 덮는 어깨 덮개 4장, 가슴 · 엉덩이 아래판'),
    ('등 · 머리', '이전: 등 혹 1단 + 옆 · 뒤 경사', '이번: 앞 · 뒤 · 옆 60° 경사 + 등 꼭대기 한 단, 머리 꼭대기 한 단 (둥근 실루엣)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
STRUCT_IDS = [p for p in struct_parts if p['id'] not in ('battery-case-4aa', 'dc-motor-130-rs', 'servo-digital', 'cpu-board-8m', 'bt-module', 'wheel-80-buggy-set')]
frame_count = len(STRUCT_IDS)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))
SPEED = 130 / 60 * math.pi * 0.080

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.1 · 2.5 모터 · 바퀴', 'DC 130 × 4 (같은 쪽 2개씩 M1 · M2) · 바퀴 4개 모두 모터 구동 · 서보 × 2 (OUT1 코 · OUT2 귀)', True),
    ('5.2 후크', '8개 모두 맞닿은 판 2장만 이음', True),
    ('7.1 센서', '0개 (블루투스는 조종용)', True),
    ('10.7 움직임', '코 -70° ~ 0° · 귀 -15° ~ +45° · 구멍 실험 자세: check-overlap --sweep', True),
    ('넘어짐 여유', f'앞 최소 {MIN_FRONT:.2f} · 뒤 최소 {MIN_REAR:.2f} (기준 1.2)', FRONT_OK),
    ('코 서보 힘', f'최대 {TORQUE:.0f} g·cm (서보 4000 g·cm의 1/{4000/TORQUE:.1f})', TORQUE < 2000),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'코끼리 로봇 · 뼈대 부품 {frame_count} (전자 · 바퀴 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개 · 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'코: 서보 70° → 코끝 마디 {TIP[-1][1][2]-TIP[0][1][2]:.0f}° (경첩 2 · 막대 2) · 드는 힘 {TORQUE:.0f} g·cm (서보 4000)',
    f'넘어짐 여유: 앞 {MIN_FRONT:.2f} 이상 · 뒤 {MIN_REAR:.2f} 이상 · 속도 약 {SPEED:.2f} m/s',
]

def make_motion():
    W, H = 1260, 1000
    sv = Svg(W, H)
    title_block(sv, '09', '코 동작 범위 · 무게중심 · 넘어짐 여유', f'서보 축 (y {OY:.1f}, z {OZ:+.0f}) · {TRUNK_MIN:+.0f}° ~ {TRUNK_MAX:+.0f}°')
    S, ox, oy = 2.0, 640, 700
    X = lambda z: ox + z * S
    Y = lambda y: oy - y * S
    sv.text(60, 96, '① 오른쪽에서 본 모습 (왼쪽 = 앞) · 회색 = 몸통, 색 = 코 자세', 12, '#1d2230', 700)
    sv.add(f'<line x1="{X(-300):.0f}" y1="{Y(0):.0f}" x2="{X(200):.0f}" y2="{Y(0):.0f}" stroke="#1d2230" stroke-width="1.2"/>')
    for p in P:
        if p.get('group') in TRUNK_GROUPS or p.get('fastener'): continue
        c, s = p['c'], p['s']
        sv.add(f'<rect x="{X(c[2]-s[2]/2):.1f}" y="{Y(c[1]+s[1]/2):.1f}" width="{s[2]*S:.1f}" height="{s[1]*S:.1f}" fill="#d5dae2" fill-opacity="0.35" stroke="#9aa3b0" stroke-width="0.4"/>')
    cols = ('#c8202b', '#f08a24', '#2fae67', '#2f6fe0', '#9b51e0')
    for (deg, *_), col in zip(TIP, cols):
        q = solve_trunk(deg)
        end = add2(q['P'][2], rot2((60, -3.8), q['th'][2]))
        line = lambda a, b, w: sv.add(f'<line x1="{X(OZ-a[0]):.1f}" y1="{Y(OY+a[1]):.1f}" x2="{X(OZ-b[0]):.1f}" y2="{Y(OY+b[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-opacity="0.75"/>')
        for a, b, w in ((q['P'][0], q['P'][1], 9), (q['P'][1], q['P'][2], 7), (q['P'][2], end, 7), (TRK['A'], q['B1'], 2.5), (q['C'], q['B2'], 2.5)): line(a, b, w)
        sv.text(X(OZ - end[0]) - 6, Y(OY + end[1]) - 6, f'{deg:+.0f}°', 11, col, 700, 'end')
    sv.add(f'<circle cx="{X(CG_Z):.1f}" cy="{Y(CG_Y):.1f}" r="5" fill="#1d2230"/>')
    sv.text(X(CG_Z) + 9, Y(CG_Y) + 4, '무게중심', 10, '#1d2230')
    y = 750
    sv.text(60, y, '② 넘어짐 여유 = 로봇 무게 × (무게중심 ↔ 바퀴 접지 거리) ÷ 서보 최대 힘 (4 kg·cm) · 1보다 크면 안 넘어짐', 12, '#1d2230', 700); y += 16
    sv.add(f'<rect x="60" y="{y}" width="1140" height="22" fill="#1d2230"/>')
    xs = [70, 170, 400, 580, 760, 860, 960]
    for x, t in zip(xs, ['코 서보', '마디 각도 1 · 2 · 3', '코끝 (y, z)', '무게중심 (y, z)', '앞', '뒤', '앞으로 기울여도 되는 각도']): sv.text(x, y + 15, t, 10, '#fff', 700)
    y += 22
    for i, (deg, ths, tip, c, fr, rr, ang) in enumerate(TIP):
        if i % 2 == 0: sv.add(f'<rect x="60" y="{y}" width="1140" height="24" fill="#eef2f7"/>')
        for x, t in zip(xs, (f'{deg:+.0f}°', ' · '.join(f'{v:.0f}°' for v in ths), f'({tip[0]:.0f}, {tip[1]:+.0f})', f'({c[1]:.1f}, {c[2]:+.1f})', f'{fr:.2f}', f'{rr:.2f}', f'{ang:.1f}°')): sv.text(x, y + 16, t, 10)
        y += 24
    return sv.out()

def make_wiring():
    W, H = 1260, 960
    sv = Svg(W, H)
    title_block(sv, '10', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
    ox, y = 50, 96
    sv.text(ox, y, '① 자동 검증', 12.2, '#1d2230', 700); y += 16
    for r, v, ok in RULES:
        sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="25" fill="#f7f9fc" stroke="#d5dde8"/>')
        sv.text(ox + 10, y + 17, ('✔ ' if ok else '✘ ') + r, 10.2, GREEN if ok else RED, 700)
        sv.text(ox + 300, y + 17, v, 9.8)
        y += 27
    y += 22
    sv.text(ox, y, '② CPU 포트 (규칙 10.8: 3D 전선 없음)', 12.2, '#1d2230', 700); y += 14
    sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="22" fill="#1d2230"/>')
    for x, t in ((60, '포트'), (160, '부품'), (520, '자리 · 역할')): sv.text(x, y + 15, t, 10, '#fff', 700)
    y += 22
    for i, w in enumerate(WIRING):
        if i % 2 == 0: sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="24" fill="#eef2f7"/>')
        sv.add(f'<rect x="58" y="{y + 4}" width="58" height="16" rx="3" fill="{YELLOW}"/>')
        sv.text(87, y + 15, w[0], 9.0, '#1d2230', 700, 'middle')
        sv.text(160, y + 15, w[1], 10.0, '#1d2230', 700)
        sv.text(520, y + 15, w[3], 9.6)
        y += 24
    y += 24
    sv.text(ox, y, '③ 1단계 설계에서 바뀐 점', 12.2, '#1d2230', 700); y += 16
    for i, (k, b, c) in enumerate(CHANGES):
        if i % 2 == 0: sv.add(f'<rect x="{ox}" y="{y}" width="1160" height="36" fill="#eef2f7"/>')
        sv.text(ox + 10, y + 15, f'{k} · {b}', 9.8, '#1d2230', 700)
        sv.text(ox + 10, y + 30, c[:118], 8.9, '#2fae67', 600)
        y += 38
    return sv.out()

def make_md(all_items):
    o = []; a = o.append
    a(f'# {ROBOT_NAME} 설계도면'); a('')
    a('1단계 설계서(`/mnt/project-files/elephant/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/elephant_blueprint.py` · 검사: `node tools/check-rules.mjs elephant` · `node tools/check-overlap.mjs elephant --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('코 링크(2절)와 귀 링크(6절)의 구멍 사이 치수는 바꾸지 않았습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (코 내림) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 구동 | DC 130rpm × 4 + 버기 바퀴 Ø80 × 4 · 약 {SPEED:.2f} m/s |')
    a(f'| 코 (OUT1) | 서보 {TRUNK_MIN:+.0f}° ~ {TRUNK_MAX:+.0f}°, 코끝 마디 {TIP[0][1][2]:.0f}° ~ {TIP[-1][1][2]:.0f}° · 움직이는 무게 {TRUNK_G:.0f} g · 드는 힘 최대 {TORQUE:.0f} g·cm (서보의 1/{4000/TORQUE:.1f}, 마찰 제외) |')
    a(f'| 귀 (OUT2) | 서보 {EAR_MIN:+.0f}° ~ {EAR_MAX:+.0f}°, 오른귀 {solve_ear(EAR_MIN,1):.0f}° ~ {solve_ear(EAR_MAX,1):.0f}° · 왼귀 {solve_ear(EAR_MIN,-1):.0f}° ~ {solve_ear(EAR_MAX,-1):.0f}° |')
    a(f'| 구멍 실험 | 막대 2의 팔 쪽 구멍을 s 70 → s 60으로 옮김, 서보 {TRUNK_EXP_MIN:+.0f}° ~ {TRUNK_MAX:+.0f}°만 사용 |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 · 바퀴 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심 · 넘어짐 여유'); a('')
    a('넘어짐 여유 = 로봇 무게 × (무게중심 ↔ 접지점 거리) ÷ 서보 최대 힘(4 kg·cm). 바퀴 접지 z = ±60.'); a('')
    a('| 코 서보 | 마디 각도 | 코끝 (y, z) | 무게중심 (y, z) | 앞 | 뒤 | 앞으로 기울여도 되는 각도 |'); a('|---|---|---|---|---|---|---|')
    for deg, ths, tip, c, fr, rr, ang in TIP:
        a(f'| {deg:+.0f}° | {", ".join(f"{v:.0f}" for v in ths)} | ({tip[0]:.0f}, {tip[1]:+.0f}) | ({c[1]:.1f}, {c[2]:+.1f}) | {fr:.2f} | {rr:.2f} | {ang:.1f}° |')
    a(''); a('## 4. 검증'); a('')
    a('| 항목 | 결과 | 판정 |'); a('|---|---|---|')
    for r, v, ok in RULES: a(f'| {r} | {v} | {"✔" if ok else "✘"} |')
    a(''); a('## 5. 도면'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        a(f'### 도면 {no} · {title}'); a(''); a(f'![도면 {no}](sheets/{no}.svg)'); a('')
    a('## 6. 부품 배치'); a('')
    a('좌표는 부품 중심(mm, 원점 = 지면 위 로봇 가운데, X 오른쪽, Y 위, 앞 = −Z).'); a('')
    for no, (title, grp) in SHEET_INFO.items():
        if not grp: continue
        a(f'### {no} {title}'); a('')
        a('| 번호 | 부품 | id | 중심 (X, Y, Z) | 크기 | 메모 |'); a('|---|---|---|---|---|---|')
        for p in sheet_parts(grp):
            if p.get('fastener'): continue
            c, s = p['c'], p['s']
            n = all_items.get(no, {}).get(key(p), ('·',))[0]
            a(f"| {n} | {p['name']} | `{p['id']}` | ({c[0]:g}, {c[1]:.1f}, {c[2]:.1f}) | {s[0]:.1f} × {s[1]:.1f} × {s[2]:.1f} | {p['note']} |")
        a('')
    a('## 7. 조립 순서'); a('')
    a('| 도면 | 파트 | 체결 부품 |'); a('|---|---|---|')
    for sh, nm, how, d in STEPS: a(f"| {sh} | {nm} | {', '.join(f'{NAMES[k]} × {v}' for k, v in d.items()) or '—'} |")
    a(''); a('## 8. 포트'); a('')
    a('| 포트 | 부품 | 역할 |'); a('|---|---|---|')
    for w in WIRING: a(f'| {w[0]} | {w[1]} | {w[3]} |')
    a(''); a('## 9. 부품표 (BOM)'); a('')
    a('| 부품 id | 이름 | 수량 |'); a('|---|---|---|')
    for pid, n in sorted(bom.items(), key=lambda kv: (kv[0].startswith(('bolt', 'nut', 'cap')), kv[0])):
        extra = ' (' + ' · '.join(f'{k} mm × {v}' for k, v in sorted(spacers.items())) + ')' if pid == 'support-spacer' else ''
        a(f'| `{pid}` | {NAMES[pid]}{extra} | {n} |')
    a(f'| | **합계** | **{sum(bom.values())}** |'); a('')
    return '\n'.join(o)

os.makedirs(SHEETS, exist_ok=True)
all_items = {}
open(os.path.join(SHEETS, '00.svg'), 'w', encoding='utf-8').write(make_overall())
for no, (title, grp) in SHEET_INFO.items():
    if grp:
        svg, items = make_sheet(no)
        all_items[no] = items
        open(os.path.join(SHEETS, f'{no}.svg'), 'w', encoding='utf-8').write(svg)
open(os.path.join(SHEETS, '09.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '10.svg'), 'w', encoding='utf-8').write(make_wiring())
open(os.path.join(OUT, 'BLUEPRINT.md'), 'w', encoding='utf-8').write(make_md(all_items))

html = ['<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<title>{ROBOT_NAME} 설계도면</title><style>body{{margin:0;background:#e9edf3;font-family:"Noto Sans KR",sans-serif}}nav{{position:sticky;top:0;background:#1d2230;padding:10px 16px;display:flex;gap:8px;flex-wrap:wrap;z-index:1}}'
        'nav a{color:#fff;text-decoration:none;font-size:13px;padding:4px 8px;border-radius:4px;background:#2f3a52}section{padding:16px}section svg{width:100%;height:auto;background:#fff;box-shadow:0 1px 4px rgba(0,0,0,.15)}</style></head><body><nav>']
for no, (title, grp) in SHEET_INFO.items():
    html.append(f'<a href="#s{no}">{no} {title}</a>')
html.append('</nav>')
for no in SHEET_INFO:
    html.append(f'<section id="s{no}">' + open(os.path.join(SHEETS, f'{no}.svg'), encoding='utf-8').read() + '</section>')
html.append('</body></html>')
open(os.path.join(OUT, 'blueprint.html'), 'w', encoding='utf-8').write('\n'.join(html))

def _r3(v): return [round(float(x), 3) for x in v]
asm = []
for p in P:
    d = {'s': p['sheet'], 'id': p['id'], 'n': p['name'], 'c': _r3(p['c']), 'z': _r3(p['s']), 'o': _r3(p['origin'])}
    if p.get('h'): d['h'] = p['h']
    for k in ('up', 'xdir', 'exp'):
        if p.get(k) is not None: d[k] = [round(float(x), 5) for x in p[k]] if k != 'exp' else _r3(p[k])
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'bend', 'bendBy'):
        if p.get(k) is not None: d[k] = p[k]
    asm.append(d)

HOOKED = ('frame-s7-pcb', 'frame-m6-pcb', 'frame-mid-plastic', 'frame-option-pcb', 'l-frame-2x2')
meta = {
    'version': 1,
    'trunk': dict({k: (list(v) if isinstance(v, tuple) else v) for k, v in TRK.items()}, pivot=[OX, OY, OZ], restDeg=[round(v / DEG, 4) for v in REST['th']],
                  minDeg=TRUNK_MIN, maxDeg=TRUNK_MAX, expMinDeg=TRUNK_EXP_MIN),
    'ear': {'crank': [0, CRANK_Y, EAR['cz']], 'R': EAR['R'], 'hinge': [EAR_HX, EAR_CY, EAR_HZ], 'tab': list(EAR['tab']), 'rod': EAR['rod'],
            'minDeg': EAR_MIN, 'maxDeg': EAR_MAX, 'restDeg': EAR_REST, 'restOpen': [round(EAR_OPEN[1], 4), round(EAR_OPEN[-1], 4)]},
    'tail': {'pivot': [0, DECK_B - 4, TAIL_Z]},
    'wheels': {'wheel_FL': [-84.5, AXLE, -WHEEL_Z], 'wheel_RL': [-84.5, AXLE, WHEEL_Z], 'wheel_FR': [84.5, AXLE, -WHEEL_Z], 'wheel_RR': [84.5, AXLE, WHEEL_Z]},
    'wheelR': 40.0,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)],
    'tipMin': {'front': round(MIN_FRONT, 2), 'rear': round(MIN_REAR, 2)}, 'trunkTorqueGcm': round(TORQUE),
    'allowedPairs': [['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo']] + [['s-hook-35', x] for x in HOOKED],
}
os.makedirs(os.path.join(ROOT, 'src', 'elephant'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'elephant', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 코끼리 로봇 조립 데이터 — tools/elephant_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'코끼리 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · 코 {TRUNK_G:.0f} g · 드는 힘 {TORQUE:.0f} g·cm')
for t in TIP: print(f'  코 {t[0]:+4.0f}° CG ({t[3][0]:+.1f}, {t[3][1]:.1f}, {t[3][2]:+.1f}) 앞 {t[4]:.2f} 뒤 {t[5]:.2f} 기울기 {t[6]:.1f}°')
