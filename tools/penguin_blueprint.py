# 펭귄 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/penguin/1단계_구조설계.md
#   배우는 것 = 앞과 뒤, 위와 아래 (초등 1~2학년). 서보 1개로 두 날개를 함께 파닥이고, 바퀴 4개로 굴러간다.
#   날개 = 코끼리 귀 링크를 앞으로 눕힌 것. 1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/penguin_blueprint.py → penguin/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/penguin/assembly.js
#        검사: node tools/check-rules.mjs penguin · node tools/check-overlap.mjs penguin --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'penguin')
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
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'hinge-3x3': '경첩 3×3',
    's-hook-35': '후크 S35 [노랑]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'servo-digital': 'Servo Motor [Digital]',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'battle-s': '배틀무기 S',
    'support-spacer': '서포트',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'bolt-m3x6': '볼트 3×6',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'nut-m3': 'M3 너트',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'battle-u': '배틀무기 U [흰색]',
}

ROBOT_NAME = '펭귄 로봇'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#3a7bd5', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#6b7280', '08': '#2fae67'})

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
    'frame-main-pcb': (118, 78), 'frame-main-plastic': (120, 80), 'frame-half-pcb': (58, 78), 'frame-5x13-pcb': (118, 38), 'frame-m-pcb': (78, 38),
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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

# ═══════════════════════════════════════════════════════════════════════
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
def neg(v): return tuple(-c for c in v)
TOP = 29.4                  # 차체 윗면 (해머 · 코끼리 차체와 같음)
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE, WHEEL_Z = 40.0, 60.0
CPU_B = MF_T + 20           # 50.4
FOOT_B = TOP + 1.6          # 31.0 앞뒤 L자 2×6 바닥 (앞 = 소4 PCB, 뒤 = 차체 이음 판 위)
BEL = -79.0                 # 배 판 뒷면 z (앞면 −80.6)
BKZ = -0.8                  # 등 판 앞면 z (뒷면 +0.8)
ROOF_B = 219.0              # 어깨 지붕 아랫면
ROOF_T = ROOF_B + 1.6
FACE, HBK = -69.0, -11.0    # 얼굴 판 뒷면 · 뒤통수 판 앞면 z
CROWN = ROOF_T + 58.0       # 278.6 정수리 판 아랫면

# 날개: 코끼리 귀를 앞으로 눕힘. 코끼리 좌표 (x, y, z) → 펭귄 (x, 130 − z, y − 207.6)
WY, WZ = 130.0, -207.6
def W(x, y, z): return (x, WY - z, y + WZ)
def D(v): return (v[0], -v[2], v[1])
DECK_T, DECK_B, HB_T = 128.6, 127.0, 130.2
EAR_HX, EAR_HZ = 62.0, -70.0
EAR = dict(R=20.0, cz=-40.0, tab=(43.4, -45.0), rod=60.0)
EAR_REST, EAR_MIN, EAR_MAX = 0.0, -15.0, 45.0
def solve_ear(deg, side):
    """날개가 벌어진 각도(°). side +1 = 오른 날개(위 구멍), -1 = 왼 날개(아래 구멍, 좌우를 뒤집어 푼다)"""
    a = deg * DEG
    h = (EAR['R'] * math.sin(a), EAR['cz'] - side * EAR['R'] * math.cos(a))
    t = (EAR['tab'][0] - EAR_HX, EAR['tab'][1] - EAR_HZ)
    lo, hi = 0.0, 75 * DEG
    def dist(b):
        x, z = t[0] * math.cos(b) + t[1] * math.sin(b), -t[0] * math.sin(b) + t[1] * math.cos(b)
        return math.hypot(EAR_HX + x - h[0], EAR_HZ + z - h[1]) - EAR['rod']
    assert dist(lo) * dist(hi) < 0, '날개 링크 풀이 범위 밖'
    for _ in range(60):
        m = (lo + hi) / 2
        if dist(lo) * dist(m) <= 0: hi = m
        else: lo = m
    return (lo + hi) / 2 / DEG
EAR_OPEN = {1: solve_ear(EAR_REST, 1), -1: solve_ear(EAR_REST, -1)}

def corner(sheet, name, fold, base_dir, up, base, wall, exp=None, group=None, keep_base=False):
    """L자 2×2 + 볼트. base · wall = [(꺾인 모서리에서 구멍까지, 볼트 머리가 앉는 쪽 판 두께, 너트), ...]. 볼트 머리는 판 바깥쪽, 너트는 L자 안쪽.
    모서리에서 가까운 구멍 두 개를 함께 쓰면 너트끼리 부딪히므로 한쪽만 조인다 (보통 벽 쪽, keep_base면 바닥 쪽)"""
    if any(q[0] < 5 for q in base) and any(q[0] < 5 for q in wall):
        if keep_base: wall = [q for q in wall if q[0] > 5]
        else: base = [q for q in base if q[0] > 5]
    bd, u = _vnorm(base_dir), _vnorm(up)
    bracket(sheet, 'l-frame-2x2', f'{name} (L자 2×2)', fold, bd, u, exp=exp, group=group)
    for s, t, nut in base:
        fasten_bolt(sheet, tuple(fold[i] + bd[i] * s - u[i] * t for i in range(3)), tuple(-v for v in u), t + 1.0, f'{name} 바닥 체결', nut=nut, group=group)
    for s, t, nut in wall:
        fasten_bolt(sheet, tuple(fold[i] + u[i] * s - bd[i] * t for i in range(3)), tuple(-v for v in bd), t + 1.0, f'{name} 벽 체결', nut=nut, group=group)
N, F = (4.0, 1.6, True), (14.0, 1.6, True)      # 모서리에서 가까운 구멍 · 먼 구멍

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
        if ez < 10:
            continue   # 앞 배터리와 뒤 배터리 안쪽 귀는 블루투스 · 몸통 기둥 볼트로 같이 조임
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
            h='차체 윗면에 볼트 3×6 + 너트 (x ±35 구멍은 CPU 기둥이 같이 조임)')
        for bx in (45, 55):
            fasten_bolt(S2, (bx * sx, MF_T, gz), (0, 1, 0), 4.2 if gz == -75 else 2.6, f'{label} 모터 받침 체결')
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

add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 1.6 + 4.75, -16), (48, 9.5, 28), BLUE, note='이음 판 위 · 구멍 (±15, -5)',
    origin=(0, TOP + 1.6, -16.0), xdir=(-1, 0, 0), up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 날개 조작',
    h='구멍 2곳에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 앞 배터리 귀를 한 번에 + 아래 너트')
for bx in (-15.0, 15.0):
    fasten_bolt(S1, (bx, TOP + 3.2, -5.0), UP, 1.6 * 3 + 2.5, '블루투스 · 앞 배터리 체결', bolt_id='bolt-m3x10')

# 발: 흰 부채꼴 판 (물갈퀴)
for sx, sd in SIDES:
    panel(S1, 'frame-option-plastic', f'{sd}발목 (옵션 플라스틱)', (50 * sx, BOT - 1.6, -90), BK, UP, exp=(10 * sx, -16, -40), note='앞 모터 받침 볼트로 차체 밑에 같이 조임')
    panel(S1, 'battle-u', f'{sd}발 (배틀무기 U)', (50 * sx, BOT, -120.5), RT, UP, WHITE, exp=(10 * sx, 0, -60), note='물갈퀴 모양 흰 판')
    for bx in (45.0, 55.0): fasten_bolt(S1, (bx * sx, BOT + 1.6, -105), UP, 3.2, f'{sd}발 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 전자부 (CPU · 꼬리 덮개)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
CPU_POSTS = [(-35.0, 25.0), (-35.0, 75.0), (35.0, 75.0)]
for bx, bz in CPU_POSTS:
    add_spacer(S3, (bx, MF_T, bz), UP, 20, 'CPU 받침 기둥', nut_face=(bx, BOT, bz), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
    add_spacer(S3, (bx, CPU_B + 1.6, bz), UP, 15, '꼬리 덮개 기둥', exp=(0, 40, 0), note='수나사가 CPU 보드 구멍을 지나 아래 기둥 암나사로')
    fasten_bolt(S3, (bx, CPU_B + 18.2, bz), UP, 1.6, '꼬리 덮개 체결', nut=False)
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, CPU_B + 6.75, 47.5), (81, 13.5, 61), WHITE,
    note='뒤 모터 위 · 기둥 3개 사이에 끼움', origin=(2.5, CPU_B, 47.5), xdir=RT, up=UP, exp=(0, 30, 0),
    h='받침 3개 위에 얹고 위 기둥 수나사로 같이 조임')
panel(S3, 'frame-half-pcb', '꼬리 덮개 (반판 PCB 6×8)', (0, CPU_B + 16.6, 50), BK, UP, exp=(0, 60, 0), note='CPU를 덮는 꼬리')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 날개 (서보 1 · 돌리는 막대 · 미는 막대 2 · 경첩 2 · 날개 2) — 코끼리 귀를 눕혀 배 판 뒤에
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
panel(S4, 'frame-mid-pcb', '날개 서보 받침 판 (중프레임 PCB)', W(0, DECK_T, -50.0), D((0, 0, 1)), BK, exp=(0, 0, 20), note='배 판 뒤 가운데, 세로')
EAR_SY = HB_T + 25 - 21.6
CRANK_Y = EAR_SY + 45.0
for bx in (-5.0, 5.0):
    for bz in (-75.0, -25.0):
        add_spacer(S4, W(bx, HB_T, bz), BK, 20, '날개 서보 기둥', nut_face=W(bx, DECK_B, bz), exp=(0, 0, 30), note='수나사가 받침 판 · 배 판을 지나 앞에서 너트')
        add_spacer(S4, W(bx, HB_T + 20, bz), BK, 5, '날개 서보 기둥 끝', exp=(0, 0, 42), note='기둥 암나사에 이어 끼움')
        fasten_bolt(S4, W(bx, EAR_SY + 24, bz), BK, 2.4, '날개 서보 체결', nut=False)
add(S4, 'servo-digital', '날개 서보 OUT1 (서보모터)', W(0, EAR_SY + 16.5, -50.0), (20, 40, 33), BLACK, 'servo',
    '눕힘 · 출력축 뒤쪽', origin=W(0, EAR_SY, -50.0), shaft=W(0, EAR_SY + 40.2, -40.0), up=BK, xdir=UP, exp=(0, 0, 60),
    h='귀 구멍 4곳을 기둥 위에 얹고 볼트 3×6')
CG_ = 'crank'
add(S4, 'wheel-guide-30-servo', '날개 허브 (휠가이드 서보)', W(0, CRANK_Y - 4, -40.0), (30, 30, 8), WHITE, 'disc', '평평한 면이 뒤', axis=2,
    origin=W(0, CRANK_Y, -40.0), xdir=D((0, 0, 1)), up=FR, exp=(0, 0, 74), group=CG_, h='서보 출력축에 끼움')
panel(S4, 'frame-s7-pcb', '날개 돌리는 막대 (소7 68mm PCB)', W(0, CRANK_Y, -40.0), D((0, 0, 1)), BK, RED, exp=(0, 0, 86), group=CG_, note='위 구멍 = 오른 날개, 아래 구멍 = 왼 날개',
      h='휠가이드 ±10 구멍에 볼트 3×10 + 너트, 가운데로 서보 축에 볼트 2.6×10')
for dz in (-10.0, 10.0): fasten_bolt(S4, W(0, CRANK_Y + 1.6, -40.0 + dz), BK, 4.0, '날개 돌리는 막대 체결', bolt_id='bolt-m3x10', group=CG_)
fasten_tapping(S4, W(0, CRANK_Y + 1.6, -40.0), BK, '날개 서보 축 고정', group=CG_)
EAR_CY = HB_T + 50.6
def ear_pt(sx, x, y, z):
    """날개가 닫힌 자세의 점(코끼리 좌표, x는 바깥 +)을 기본 자세로 돌려 펭귄 좌표로"""
    b = EAR_OPEN[int(sx)] * DEG
    dx, dz = x - EAR_HX, z - EAR_HZ
    return W(sx * (EAR_HX + dx * math.cos(b) + dz * math.sin(b)), y, EAR_HZ - dx * math.sin(b) + dz * math.cos(b))
def ear_dir(sx, x, y, z):
    b = EAR_OPEN[int(sx)] * DEG
    return D((sx * (x * math.cos(b) + z * math.sin(b)), y, -x * math.sin(b) + z * math.cos(b)))
for sx, sd in SIDES:
    EG, BG = ('earR', 'ebarR') if sx > 0 else ('earL', 'ebarL')
    for y0 in (DECK_T, HB_T): panel(S4, 'frame-option-pcb', f'어깨 받침 판 {sd} (옵션 PCB)', W(50.0 * sx, y0, -60.0), D((0, 0, 1)), BK, exp=(0, 0, 14 + 8 * (y0 > 129)), note='배 판 뒤, 두 장 겹침')
    bracket(S4, 'l-frame-2x6', f'어깨 기둥 {sd} (L자 2×6)', W(59.0 * sx, HB_T + 1.6, -75.0), (-sx, 0, 0), BK, exp=(0, 0, 36), note='날개 경첩을 다는 기둥')
    for bx in (45.0, 55.0): fasten_bolt(S4, W(bx * sx, DECK_B, -75.0), FR, 5.8, f'어깨 기둥 {sd} 체결')
    fasten_bolt(S4, W(45.0 * sx, DECK_B, -45.0), FR, 4.8, f'어깨 받침 판 {sd} 체결')
    fasten_bolt(S4, W(55.0 * sx, DECK_B, -45.0), FR, 4.8, f'어깨 받침 판 {sd} 체결')
    hinge(S4, f'날개 경첩 {sd} (경첩 3×3)', W(59.0 * sx, EAR_CY, EAR_HZ), D((0, 0, 1)), (sx, 0, 0), EAR_OPEN[int(sx)], EG, exp=(24 * sx, 0, 0))
    for dy in (-5.0, 5.0): fasten_bolt(S4, W(60.0 * sx, EAR_CY + dy, -75.0), (sx, 0, 0), 2.0, f'날개 경첩 {sd} 기둥 쪽 체결')
    out, dwn = ear_dir(sx, 1, 0, 0), ear_dir(sx, 0, 0, 1)
    panel(S4, 'frame-5x13-pcb', f'{sd} 날개 (5×13 PCB)', ear_pt(sx, 57.4, EAR_CY, -10.0), dwn, out, exp=(40 * sx, 0, 0), group=EG, note='경첩에 달려 파닥임')
    for dy in (-5.0, 5.0): fasten_bolt(S4, ear_pt(sx, 60.0, EAR_CY + dy, -65.0), out, 2.6, f'날개 경첩 {sd} 날개 쪽 체결', group=EG)
    bracket(S4, 'l-frame-2x2', f'{sd} 날개 손잡이 (L자 2×2)', ear_pt(sx, 57.4, CRANK_Y + 3.2, -45.0), neg(out), BK, exp=(-10 * sx, 0, 14), group=EG, note='미는 막대가 걸리는 자리')
    for y in (CRANK_Y + 7.2, CRANK_Y + 17.2): fasten_bolt(S4, ear_pt(sx, 59.0, y, -45.0), out, 2.6, f'{sd} 날개 손잡이 체결', group=EG)
    a = W(0.0, CRANK_Y + 1.6, -40.0 - 20.0 * sx); e = ear_pt(sx, 43.4, CRANK_Y + 1.6, -45.0)
    assert abs(math.dist(a, e) - 60) < 1e-3
    panel(S4, 'frame-s7-pcb', f'날개 미는 막대 {sd} (소7 68mm PCB)', tuple((a[i] + e[i]) / 2 for i in range(3)), tuple(e[i] - a[i] for i in range(3)), BK, exp=(0, 0, 100), group=BG,
          note='돌리는 막대 ↔ 날개 손잡이 · 구멍 ±30 = 60 mm', h='양 끝을 후크로 끼움')
    hook(S4, f'날개 막대 안쪽 관절 {sd} (후크 S35)', (a[0], a[1], a[2] + 1.6), BK, BG)
    hook(S4, f'날개 막대 바깥 관절 {sd} (후크 S35)', (e[0], e[1], e[2] + 2.6), BK, BG)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 몸통 (배 2 · 흰 배 무늬 2 · 등 2 · 옆구리 2 · 어깨 지붕)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
panel(S5, 'frame-s4-pcb', '배 기둥 받침 (소4 PCB)', (0, TOP, -75), RT, UP, exp=(0, 14, -10), note='차체 이음 판과 같은 두께라 앞뒤 기둥 높이가 같음')
for cy, tag in ((100.0, '아래'), (180.0, '위')):
    panel(S5, 'frame-main-plastic', f'배 {tag} (메인 플라스틱 8×12)', (0, cy, BEL), RT, FR, exp=(0, 0, -40))
    panel(S5, 'frame-half-pcb', f'등 {tag} (반판 PCB 6×8)', (0, cy, BKZ), RT, BK, exp=(0, 0, 40))
for sx, sd in SIDES:
    panel(S5, 'frame-mid-pcb', f'배 이음 {sd} (중프레임 PCB)', (30 * sx, 140, BEL), UP, BK, exp=(0, 0, 14))
    for bx, by in ((25.0, 105.0), (35.0, 125.0), (25.0, 155.0), (35.0, 175.0)): fasten_bolt(S5, (bx * sx, by, BEL - 1.6), FR, 3.2, f'배 이음 {sd} 체결')
    # 배 · 등 기둥 (L자 2×6): 바닥은 배터리 귀 볼트와 같이 조임
    bracket(S5, 'l-frame-2x6', f'배 기둥 {sd} (L자 2×6)', (15 * sx, FOOT_B, BEL), BK, UP, exp=(0, 10, 0), note='바닥 볼트가 앞 배터리 귀까지 지남')
    fasten_bolt(S5, (15 * sx, FOOT_B + 1.0, BEL + 4), UP, 6.7, f'배 기둥 {sd} · 앞 배터리 체결')
    for by in (75.0, 85.0): fasten_bolt(S5, (15 * sx, by, BEL - 1.6), FR, 2.6, f'배 기둥 {sd} 벽 체결')
    bracket(S5, 'l-frame-2x6', f'등 기둥 {sd} (L자 2×6)', (15 * sx, FOOT_B, BKZ + 1.6), BK, UP, exp=(0, 10, 0), note='바닥 볼트가 이음 판 · 뒤 배터리 귀까지 지남')
    fasten_bolt(S5, (15 * sx, FOOT_B + 1.0, BKZ + 5.6), UP, 6.7, f'등 기둥 {sd} · 뒤 배터리 체결')
    for by in (65.0, 85.0): fasten_bolt(S5, (15 * sx, by, BKZ + 2.6), BK, 2.6, f'등 기둥 {sd} 벽 체결')
    # 옆구리
    for by in (75.0, 125.0): corner(S5, f'옆구리 받침 {sd}', (59 * sx, by, BEL), (-sx, 0, 0), BK, [F], [N], exp=(14 * sx, 0, 6))
    panel(S5, 'frame-m-pcb', f'옆구리 {sd} (ㅁ자 PCB 4×8)', (59 * sx, 100, -60), UP, (sx, 0, 0), exp=(34 * sx, 0, 0))
    # 어깨 지붕
    corner(S5, f'지붕 앞 받침 {sd}', (35 * sx, ROOF_B, BEL), BK, DN, [F], [N, F], exp=(0, 12, 0))
    corner(S5, f'지붕 뒤 받침 {sd}', (15 * sx, ROOF_B, BKZ), FR, DN, [F], [N, F], exp=(0, 12, 0))
panel(S5, 'frame-mid-pcb', '등 이음 (중프레임 PCB)', (0, 140, BKZ + 1.6), UP, BK, exp=(0, 0, 54))
for bx, by in ((-5.0, 105.0), (5.0, 125.0), (-5.0, 155.0), (5.0, 175.0)): fasten_bolt(S5, (bx, by, BKZ + 3.2), BK, 3.2, '등 이음 체결')
panel(S5, 'frame-main-pcb', '어깨 지붕 (메인 PCB 8×12)', (0, ROOF_B, -40), RT, UP, exp=(0, 26, 0))
# 흰 배: 배틀무기 S 두 장을 넓은 쪽끼리 맞대면 달걀 모양
for yc, zd, xd, rows, tag in ((92.5, UP, RT, (65.0, 125.0), '아래'), (187.5, DN, LT, (155.0, 215.0), '위')):
    panel(S5, 'battle-s', f'흰 배 {tag} (배틀무기 S)', (0, yc, BEL - 6.6), xd, FR, WHITE, exp=(0, 0, -70), note='넓은 쪽끼리 맞대 둥근 흰 배')
    for bx in (-15.0, 15.0):
        for by in rows:
            add_spacer(S5, (bx, by, BEL - 1.6), FR, 5, f'흰 배 받침 {tag}', nut_face=(bx, by, BEL + (1.0 if by == 65 else 0.0)), exp=(0, 0, -54))
            fasten_bolt(S5, (bx, by, BEL - 8.2), FR, 1.6, f'흰 배 {tag} 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 머리 (얼굴 · 뒤통수 · 정수리 · 옆머리 4 · 눈 2 · 부리)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
HY = ROOF_T + 29.0          # 249.6 얼굴 판 가운데
panel(S6, 'frame-half-pcb', '얼굴 (반판 PCB 6×8)', (0, HY, FACE), UP, FR, exp=(0, 30, -30))
panel(S6, 'frame-half-pcb', '뒤통수 (반판 PCB 6×8)', (0, HY, HBK), UP, BK, exp=(0, 30, 30))
panel(S6, 'frame-half-pcb', '정수리 (반판 PCB 6×8)', (0, CROWN, -40), BK, UP, exp=(0, 60, 0))
for sx, sd in SIDES:
    corner(S6, f'목 앞 받침 {sd}', (25 * sx, ROOF_T, FACE), BK, UP, [F], [N, F], exp=(0, 14, 0))
    corner(S6, f'목 뒤 받침 {sd}', (25 * sx, ROOF_T, HBK), FR, UP, [F], [N, F], exp=(0, 14, 0))
    corner(S6, f'정수리 앞 받침 {sd}', (5 * sx, CROWN, FACE), BK, DN, [F], [N, F], exp=(0, 40, 0))
    corner(S6, f'정수리 뒤 받침 {sd}', (5 * sx, CROWN, HBK), FR, DN, [F], [N, F], exp=(0, 40, 0))
    for yc, ry, tag in ((ROOF_T + 19, ROOF_T + 24, '아래'), (ROOF_T + 49, ROOF_T + 44, '위')):
        panel(S6, 'frame-m6-pcb', f'옆머리 {sd} {tag} (중6 PCB)', (39 * sx, yc, -40), BK, (sx, 0, 0), exp=(36 * sx, 30, 0))
        eye = tag == '위'       # 위 앞쪽 L자는 눈 볼트가 같이 조임
        corner(S6, f'옆머리 앞 받침 {sd}', (39 * sx, ry, FACE), (-sx, 0, 0), BK, [] if eye else [F], [F] if eye else [N, F], exp=(16 * sx, 30, 0))
        corner(S6, f'옆머리 뒤 받침 {sd}', (39 * sx, ry, HBK), (-sx, 0, 0), FR, [F], [N, F], exp=(16 * sx, 30, 0))
    add(S6, 'wheel-guide-30-servo', f'눈 {sd} (휠가이드 Ø30 흰색)', (25 * sx, ROOF_T + 44, FACE - 5.6), (30, 30, 8), WHITE, 'disc', '흰 눈', axis=2,
        origin=(25 * sx, ROOF_T + 44, FACE - 1.6), xdir=RT, up=FR, exp=(0, 30, -56), h='구멍 2곳에 볼트 3×10 + 너트')
    for bx, st in ((35.0, 5.0), (15.0, 4.0)): fasten_bolt(S6, (bx * sx, ROOF_T + 44, FACE - 4.0), FR, st, f'눈 {sd} 체결', bolt_id='bolt-m3x10')
    corner(S6, f'부리 받침 {sd}', (5 * sx, ROOF_T + 20, FACE - 1.6), FR, UP, [F], [N, F], exp=(0, 30, -44))
panel(S6, 'frame-option-plastic', '부리 (옵션 플라스틱)', (0, ROOF_T + 18.4, FACE - 30.6), BK, UP, exp=(0, 24, -70))

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심 · 넘어짐 여유
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-half-pcb': 18, 'frame-5x13-pcb': 14, 'frame-mid-pcb': 5, 'frame-m6-pcb': 3.3, 'frame-option-pcb': 2.2,
    'frame-option-plastic': 1.4, 'frame-s7-pcb': 1.5, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'hinge-3x3': 3.5, 's-hook-35': 0.5, 'motor-frame-3x3': 4.5,
    'dc-motor-130-rs': 42, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-servo': 2.5, 'battle-s': 17, 'battery-case-4aa': 125, 'cpu-board-8m': 35,
    'bt-module': 10, 'bolt-m3x6': 0.6, 'bolt-m3x10': 0.8, 'bolt-m26x10': 0.7, 'nut-m3': 0.4, 'frame-m-pcb': 7, 'frame-s4-pcb': 1,
    'battle-u': 6,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
SERVO_T = 4.0 * 10 * 1000       # 서보 최대 힘 4 kg·cm = 40000 g·mm
MIN_FRONT, MIN_REAR = TOTAL_G * (CG_Z + WHEEL_Z) / SERVO_T, TOTAL_G * (WHEEL_Z - CG_Z) / SERVO_T
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (CG_Z + WHEEL_Z, WHEEL_Z - CG_Z, 84.5)]     # 앞 · 뒤 · 옆으로 버티는 기울기
WING_TAB = [(float(d), solve_ear(d, 1), solve_ear(d, -1)) for d in range(-15, 46, 10)]
SPEED = 130 / 60 * math.pi * 0.08

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 차체 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2 · 블루투스 · 발 2)', S1)),
    ('02', ('구동 (DC 130 × 4 · 버기 바퀴 × 4)', S2)),
    ('03', ('전자부 (CPU · 꼬리 덮개)', S3)),
    ('04', ('날개 (서보 1 → 두 날개 · 경첩 2 · 후크 4)', S4)),
    ('05', ('몸통 (배 · 흰 배 · 등 · 어깨 지붕)', S5)),
    ('06', ('머리 (얼굴 · 눈 · 부리)', S6)),
    ('07', ('날개 움직임 · 무게중심', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 구동 모터 2개 (DC 130rpm)', 'dc-motor-130-rs', '왼 앞 + 왼 뒤 바퀴'),
    ('M2', '오른쪽 구동 모터 2개 (DC 130rpm)', 'dc-motor-130-rs', '오른 앞 + 오른 뒤 바퀴'),
    ('OUT1', '날개 서보 (Digital)', 'servo-digital', f'{EAR_MIN:+.0f}° (내림) ~ {EAR_MAX:+.0f}° (올림), 조립 자세 {EAR_REST:.0f}°'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 이음 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 아래 앞 · 뒤'),
]

CHANGES = [
    ('배 · 날개 자리', '배 뒷면 z −59', 'z −79 (앞으로 20 mm). z −55 · −45 구멍 아래에는 배터리가 있어 기둥을 조일 수 없어서, 배터리 귀 볼트 자리로 옮김'),
    ('흰 배', '흰 메인 플라스틱 2장', '실제 메인 플라스틱은 검정이라, 흰 배틀무기 S 2장을 넓은 쪽끼리 맞대 둥근 흰 배로 만듦'),
    ('발', '중 플라스틱 2장', '흰 배틀무기 U 2장 (물갈퀴 모양). 옵션 플라스틱으로 앞 모터 받침 볼트에 이음'),
    ('눈', '검은 휠가이드 (나일론)', '흰 휠가이드 (서보용). 검은 얼굴에서 잘 보임'),
    ('배 기둥 받침', '차체 위에 바로', '소4 PCB 1장을 깔아 앞뒤 기둥 높이를 맞춤'),
    ('부리', 'y 약 229', 'y 239. 흰 배 윗부분 위로 올림'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'servo-digital', 'cpu-board-8m', 'bt-module', 'wheel-80-buggy-set')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.1 · 2.5 · 2.6 모터 · 바퀴', 'DC 130 × 4 (M1 왼쪽 2 · M2 오른쪽 2), 바퀴 4개 모두 모터 축에 직결 · 서보 × 1', True),
    ('3.1 5×13 프레임', f"{bom['frame-5x13-pcb']}개 (보통 2~3개)", bom['frame-5x13-pcb'] <= 3),
    ('3.2 경첩', f"{bom['hinge-3x3']}개 (보통 2~3개)", bom['hinge-3x3'] <= 3),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', f'날개 서보 {EAR_MIN:+.0f}° ~ {EAR_MAX:+.0f}°: check-overlap --sweep', True),
    ('넘어짐 여유', f'앞 {MIN_FRONT:.2f} · 뒤 {MIN_REAR:.2f} (기준 1.2) · 앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(MIN_FRONT, MIN_REAR) >= 1.2),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'펭귄 로봇 · 뼈대 부품 {frame_count} (전자 · 바퀴 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 넘어짐 여유 앞 {MIN_FRONT:.2f} 뒤 {MIN_REAR:.2f}',
    f'날개 {WING_TAB[0][1]:.0f}° ~ {WING_TAB[-1][1]:.0f}° (서보 1개로 두 날개) · 센서 0개',
]

def make_motion():
    W_px, H_px = 1260, 860
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '날개 움직임 · 무게중심', f'서보 {EAR_MIN:+.0f}° ~ {EAR_MAX:+.0f}° · 서보 1개로 두 날개')
    sv.text(60, 96, '① 뒤에서 본 날개: 빨강 = 돌리는 막대, 초록 = 미는 막대, 파랑 = 날개 (서보가 돌면 두 날개가 함께 올라감)', 12, '#1d2230', 700)
    for k, deg in enumerate((EAR_MIN, 15.0, EAR_MAX)):
        cx, S = 230 + k * 400, 1.25
        X = lambda x: cx - x * S
        Y = lambda y: 440 - y * S
        ln = lambda u, v, col, wd: sv.add(f'<line x1="{X(u[0]):.1f}" y1="{Y(u[1]):.1f}" x2="{X(v[0]):.1f}" y2="{Y(v[1]):.1f}" stroke="{col}" stroke-width="{wd}" stroke-linecap="round"/>')
        sv.add(f'<rect x="{X(60):.1f}" y="{Y(220):.1f}" width="{120*S:.1f}" height="{160*S:.1f}" fill="#eef2f7" stroke="#9aa3b0"/>')
        a = deg * DEG
        ln((EAR['R'] * math.sin(a), 170 + EAR['R'] * math.cos(a)), (-EAR['R'] * math.sin(a), 170 - EAR['R'] * math.cos(a)), '#c8202b', 7)
        for sx in (1, -1):
            b = solve_ear(deg, sx) * DEG
            q = lambda x, z: (sx * (EAR_HX + (x - EAR_HX) * math.cos(b) + (z - EAR_HZ) * math.sin(b)), WY - (EAR_HZ - (x - EAR_HX) * math.sin(b) + (z - EAR_HZ) * math.cos(b)))
            ln(q(58, -69), q(58, 49), '#2f6fd0', 6)
            ln((sx * EAR['R'] * math.sin(a), 170 + sx * EAR['R'] * math.cos(a)), q(*EAR['tab']), '#2fae67', 5)
            ln(q(*EAR['tab']), q(58, EAR['tab'][1]), '#8a94a3', 4)
            sv.add(f'<circle cx="{X(sx * EAR_HX):.1f}" cy="{Y(WY - EAR_HZ):.1f}" r="5" fill="#1d2230"/>')
        sv.text(cx, 470, f'서보 {deg:+.0f}° · 오른 날개 {solve_ear(deg, 1):.0f}° · 왼 날개 {solve_ear(deg, -1):.0f}°', 11, '#1d2230', 700, 'middle')
    y = 520
    sv.text(60, y, '② 서보 각도와 날개 각도 (0° = 몸에 붙음)', 12, '#1d2230', 700); y += 22
    for d, r, l in WING_TAB:
        sv.text(70, y, f'서보 {d:+.0f}°: 오른 {r:.0f}° · 왼 {l:.0f}°', 10.5); y += 18
    y += 12
    sv.text(60, y, '③ 무게중심', 12, '#1d2230', 700); y += 22
    sv.text(70, y, f'(y {CG_Y:.0f}, z {CG_Z:+.0f}) mm · 앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', 10.5); y += 18
    sv.text(70, y, '키가 크므로 바퀴 속도는 60% 안쪽, 출발과 정지는 부드럽게', 10.5)
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 1 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/penguin/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/penguin_blueprint.py` · 검사: `node tools/check-rules.mjs penguin` · `node tools/check-overlap.mjs penguin --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('날개 링크의 구멍 사이 치수와 서보 범위는 바꾸지 않았습니다. 자리만 앞으로 20 mm, 위로 1 mm 옮겼습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 구동 | DC 130rpm × 4 + 버기 바퀴 Ø80 · 최대 약 {SPEED:.2f} m/s (60% 안쪽 권장) |')
    a(f'| 날개 (OUT1) | 서보 {EAR_MIN:+.0f}° ~ {EAR_MAX:+.0f}° · 오른 {WING_TAB[0][1]:.0f}° ~ {WING_TAB[-1][1]:.0f}° · 왼 {WING_TAB[0][2]:.0f}° ~ {WING_TAB[-1][2]:.0f}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 · 바퀴 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 움직임 · 무게중심'); a('')
    a('| 서보 | ' + ' | '.join(f'{d:+.0f}°' for d, _, _ in WING_TAB) + ' |'); a('|---' * (len(WING_TAB) + 1) + '|')
    a('| 오른 날개 (0° = 몸에 붙음) | ' + ' | '.join(f'{r:.0f}°' for _, r, _ in WING_TAB) + ' |')
    a('| 왼 날개 | ' + ' | '.join(f'{l:.0f}°' for _, _, l in WING_TAB) + ' |'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 키가 크므로 바퀴 속도는 60% 안쪽으로 씁니다.')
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
open(os.path.join(SHEETS, '07.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '08.svg'), 'w', encoding='utf-8').write(make_wiring())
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

meta = {
    'version': 1,
    'wing': {'crank': [0, 0, EAR['cz']], 'R': EAR['R'], 'hinge': [EAR_HX, 0, EAR_HZ], 'tab': list(EAR['tab']), 'rod': EAR['rod'],
             'minDeg': EAR_MIN, 'maxDeg': EAR_MAX, 'restDeg': EAR_REST, 'restOpen': [round(EAR_OPEN[1], 4), round(EAR_OPEN[-1], 4)], 'yBase': WY},
    'wheels': {'wheel_FL': [-84.5, AXLE, -WHEEL_Z], 'wheel_RL': [-84.5, AXLE, WHEEL_Z], 'wheel_FR': [84.5, AXLE, -WHEEL_Z], 'wheel_RR': [84.5, AXLE, WHEEL_Z]}, 'wheelR': 40,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tipMin': {'front': round(MIN_FRONT, 2), 'rear': round(MIN_REAR, 2)},
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'l-frame-2x2'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'penguin'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'penguin', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 펭귄 로봇 조립 데이터 — tools/penguin_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'펭귄 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 여유 앞 {MIN_FRONT:.2f} 뒤 {MIN_REAR:.2f} · 5×13 {bom["frame-5x13-pcb"]} · 경첩 {bom["hinge-3x3"]}')
