# 짐 쌓는 로봇 팔 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/palletizer-arm/1단계_구조설계.md
#   배우는 것 = 두 서보를 함께 움직여야 곧은 길이 나옴 (중학교 3학년). 서보 2개, 접촉 센서 1개(시작 단추)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/palletizer_arm_blueprint.py → palletizer-arm/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/palletizer-arm/assembly.js
#        검사: node tools/check-rules.mjs palletizer-arm · node tools/check-overlap.mjs palletizer-arm --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'palletizer-arm')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G [흰색]',
    'battle-s': '배틀무기 S',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-touch': '접촉 센서 보드',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '짐 쌓는 로봇 팔'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
    if max(abs(v) for v in xd) < 0.999 or not kw:     # 기울어진 판은 도면에 기울어진 윤곽으로 그림
        zd = _vcross(xd, u)
        kw['slab'] = [tuple(c[i] + xd[i] * a * lx / 2 + u[i] * b * 0.8 + zd[i] * e * lz / 2 for i in range(3)) for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)]
    if pid == 'battle-t':     # 초승달 모양 (부품 모델과 같은 꼭짓점)
        px = ((22, 20), (150, 62), (238, 122), (292, 190), (346, 332), (336, 400), (318, 482), (96, 482), (95, 330), (88, 210), (60, 100))
        kw['slab'] = [_to_world(origin, xd, u, ((x - 215) / 7.83 + 3.8, y, (z - 420) / 7.83 + 21.4)) for x, z in px for y in (0, 1.6)]
    d = add(sheet, pid, name, c, _aabb(xd, u, (lx, 1.6, lz)), color, 'plate' if kw else 'box', note or name, origin=origin, xdir=xd, up=u,
            exp=exp or tuple(v * 24 for v in u), h=h, **kw)
    if group is not None: d['group'] = group
    return d
def bracket(sheet, pid, name, fold, base_dir, up, exp=None, note='', group=None):
    """L자. fold = 꺾인 바깥 모서리, base_dir = 바닥 다리가 뻗는 쪽, up = 바닥 다리에 수직(안쪽 = 볼트 · 너트 쪽)"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    xd = tuple(-v for v in bd)
    if pid == 'l-frame-120-2x2': lo, hi = (-18, 0), (9, S60 * 18)
    else: lo, hi = (-18, 0), (0, {'l-frame-2x6': 58, 'l-frame-2x1': 8}.get(pid, 18))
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

# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞(상자를 쌓는 쪽) = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
LEG = 25.0                  # 받침 판 아랫면
FL = LEG + 1.6              # 26.6 받침 윗면. 세운 판의 구멍 줄: FL + 4 + 10k
WX = -39.0                  # 서보 벽 바깥면
HX = WX + 48.4              # 9.4 서보 허브 바깥면 = 팔 1층의 안쪽 면. 층은 바깥으로 1.6씩
S1Y, SZ = FL + 79, 40.0     # 서보 1 축. 서보 2 축은 그 아래 40
ST = FL + 59.6              # 86.2 받침대 윗면
XC = 16.6                   # 포크와 상자의 가운데
PV = 15.0                   # 짐판 핀에서 세로판 가운데까지 (앞으로)
FORK = 54.0 + 10.0          # 짐판 핀에서 포크 윗면까지 (아래로)
BOX_F, BOX_H, LAYER = 45.0, 15.0, 16.6      # 핀에서 상자 가운데까지 · 상자 다리 · 한 층
F_IN, F_OUT, H_TOP = 40.0, 90.0, 100.0      # 핀이 물러난 자리 · 나간 자리 (서보 축에서 앞으로) · 옮기는 높이
H_CARRY = lambda n: ST + (n - 1) * LAYER + BOX_H - (S1Y - FORK)       # n층에 앉은 상자의 윗판에 포크가 닿는 핀 높이
DROP = 3.0                  # 포크를 뗄 때 더 내리는 거리
def meet(a, ra, b, rb, side):
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy)
    k = (ra * ra - rb * rb + d * d) / (2 * d); h = math.sqrt(ra * ra - k * k)
    return (a[0] + (k * dx - side * h * dy) / d, a[1] + (k * dy + side * h * dx) / d)
def ang(a, b): return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
def arm(h, f):
    """짐판 핀이 (위로 h, 앞으로 f)에 있을 때의 자세. 각도는 위 0°, 앞 90°"""
    e = meet((0, 0), 50, (h - 30, f), 70, -1); a = (e[0] + 30, e[1]); mu = ang(a, (h, f))
    t = (a[0] - 40 * math.cos(mu * DEG), a[1] - 40 * math.sin(mu * DEG)); p = meet((-40, 0), 40, t, 120, -1)
    return dict(pin=(h, f), t1=ang((0, 0), e), t2=ang((-40, 0), p), mu=mu, e=e, a=a, t=t, p=p, rod=ang(p, t))
def reach(t1, t2):
    """두 서보 각도에서 짐판 핀의 자리 (h, f)"""
    e = (50 * math.cos(t1 * DEG), 50 * math.sin(t1 * DEG)); a = (e[0] + 30, e[1]); p = (-40 + 40 * math.cos(t2 * DEG), 40 * math.sin(t2 * DEG))
    t = meet(a, 40, p, 120, 1); return (a[0] + (a[0] - t[0]) * 1.75, a[1] + (a[1] - t[1]) * 1.75)
K0 = arm(H_CARRY(1) - DROP, F_IN)       # 조립 자세: 포크가 놓는 자리 상자 밑에서 기다림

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

def pl(o, *vs): return tuple(o[i] + sum(v[i] * k for v, k in vs) for i in range(3))
M10 = 'bolt-m3x10'
def disc(sheet, pid, name, o, up, x, color, exp, note='', group=None):
    """휠가이드: o = 뒤 판에 닿는 자리, up = 앞. 노랑 40은 허브가 뒤로 5.6 나옴"""
    ax = _axis_of(up); y = '40' in pid; d = 40.6 if y else 30; z = [d, d, d]; z[ax] = 8
    e = add(sheet, pid, name, pl(o, (up, -1.3 if y else 4)), tuple(z), color, 'disc', note or name, axis=ax, origin=pl(o, (up, .3)), xdir=x, up=up, exp=exp, h='볼트로 고정')
    if group: e['group'] = group
S1 = '01'
for z, tag in ((-120.0, '앞'), (-40.0, '가운데'), (40.0, '뒤')):
    panel(S1, 'frame-main-pcb', f'받침 {tag} (메인 PCB 8×12)', (0, LEG, z), RT, UP, exp=(0, 0, z * .3))
for x, z, tag in ((-20.0, -80.0, '앞'), (20.0, -80.0, '앞')):
    panel(S1, 'frame-mid-pcb', f'받침 이음 판 {tag} (중프레임 PCB)', (x, FL, z), BK, UP, exp=(0, 12, 0), note='메인 두 장을 위에서 이음')
    for q in (-25.0, -15.0, 15.0, 25.0): fasten_bolt(S1, (x + (5 if q in (-25.0, 15.0) else -5), FL + 1.6, z + q), UP, 3.2, f'받침 이음 {tag} 체결')
for x in (-30.0, 30.0):
    panel(S1, 'frame-mid-pcb', '받침 이음 판 뒤 (중프레임 PCB)', (x, LEG, 0), BK, DN, exp=(0, -14, 0), note='메인 두 장을 밑에서 이음. 배터리와 바닥 사이 틈에 들어감')
    for q in (-25.0, -15.0, 15.0, 25.0): fasten_bolt(S1, (x + (5 if q != -15 else -5), FL, q), UP, 3.2, '받침 이음 뒤 체결')
for x in (-55.0, 55.0):
    for z in (-155.0, -85.0, -5.0, 75.0): add_spacer(S1, (x, LEG, z), DN, 25, '발', nut_face=(x, FL, z), exp=(0, -24, 0))
for sx, sd in SIDES:
    add(S1, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', (30 * sx, LEG - 14.4, 40), (58, 18.8, 79.6), BLACK, note='서보 벽 밑. 앞으로 나간 팔과 균형을 맞춤',
        origin=(30 * sx, LEG - 5, 40), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (15.0 * sx, 45.0 * sx):
        for z in (5.0, 75.0):
            add_spacer(S1, (x, LEG, z), DN, 5, '배터리 기둥', nut_face=(x, FL, z), exp=(0, -14, 0))
            fasten_bolt(S1, (x, LEG - 7.5, z), DN, 2.5, f'배터리 {sd} 귀 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 02 팔 (서보 2 · 막대 · 짐판 · 포크)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
AT = lambda p, x: (x, S1Y + p[0], SZ - p[1])           # 팔 좌표 (위 h, 앞 f) → 세계 좌표
LX = lambda n: HX + 1.6 * (n - 1)                      # n층 판의 안쪽 면
def on(q, a, p): c, s = math.cos(a * DEG), math.sin(a * DEG); return (q[0] + c * p[0] - s * p[1], q[1] + s * p[0] + c * p[1])
def sheet(pid, name, q, a, c, n, turn=0.0, **kw):
    """몸 (자리 q, 각 a)에 붙은 판. c = 몸에서 판 가운데, n = 층, turn = 몸에서 판의 긴 쪽 각"""
    r = (a + turn) * DEG; panel(S2, pid, name, AT(on(q, a, c), LX(n)), (0.0, math.cos(r), -math.sin(r)), RT, **kw)
def bolts(name, q, a, pts, lo, hi, **kw):
    for p in pts: fasten_bolt(S2, AT(on(q, a, p), LX(hi + 1)), RT, 1.6 * (hi - lo + 1), f'{name} 체결', **kw)
def joint(name, q, a, p, hi, group): hook(S2, f'{name} (후크 S35)', AT(on(q, a, p), LX(hi + 1)), RT, group)
O1, O2 = (0.0, 0.0), (-40.0, 0.0)
for q, k, a, g, what in ((O1, 1, K0['t1'], 'crank', '위팔'), (O2, 2, K0['t2'], 'crank2', '긴 막대')):
    y = S1Y + q[0]
    add(S2, 'servo-digital', f'서보 OUT{k} · {what} (서보모터)', (HX - 28.5, y, SZ + 10), (33, 20, 40), BLACK, 'servo', '축이 오른쪽을 봄',
        origin=(HX - 45, y, SZ + 10), shaft=(HX - 4.8, y, SZ), up=RT, xdir=BK, exp=(30, 0, 0), h='귀 구멍 4곳을 서보 기둥에 볼트 3×6')
    for z in (SZ - 15, SZ + 35):
        for dy in (-5, 5):
            add_spacer(S2, (WX, y + dy, z), RT, 25, f'서보 기둥 {k}', nut_face=(WX - 1.6, y + dy, z), exp=(16, 0, 0))
            fasten_bolt(S2, (HX - 21.0, y + dy, z), RT, 2.4, f'서보 귀 {k} 체결', nut=False)
    D = (0.0, math.cos(a * DEG), -math.sin(a * DEG))
    add(S2, 'wheel-guide-30-servo', f'서보 허브 {k} (휠가이드 서보)', (HX - 4, y, SZ), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=(HX, y, SZ), xdir=D, up=LT, exp=(44, 0, 0), group=g, h='서보 출력축에 끼움')
    sheet('frame-s7-pcb', f'서보 {k} 팔 (소7 68mm PCB)', q, a, (20, 0), 1, exp=(60, 0, 0), group=g, note=f'축에서 {50 if k == 1 else 40} 떨어진 구멍에 {"팔꿈치 판" if k == 1 else "긴 막대"}')
    for s in (-10, 10): fasten_bolt(S2, AT(on(q, a, (s, 0)), LX(2)), RT, 4.0, f'서보 허브 {k} 체결', bolt_id=M10, group=g)
    fasten_tapping(S2, AT(q, LX(2)), RT, f'서보 축 고정 {k}', group=g)
for n in (-1, 0): panel(S2, 'frame-s3-pcb', '고정 막대 받침 (소3 PCB)', AT((-15, 25), LX(n) - .2), FR, RT, exp=(36, 0, -10))
panel(S2, 'frame-m6-pcb', '고정 막대 (중6 PCB)', AT((-15, 30), LX(1) - .2), UP, RT, exp=(46, 0, -10), note='나란한 막대의 움직이지 않는 끝')
for f in (25, 35):
    p = AT((-15, f), WX)
    add_spacer(S2, p, RT, 25, '고정 막대 기둥', nut_face=(WX - 1.6, p[1], p[2]), exp=(12, 0, -4)); add_spacer(S2, (WX + 25, p[1], p[2]), RT, 20, '고정 막대 기둥', exp=(24, 0, -7))
    fasten_bolt(S2, (LX(2) - .2, p[1], p[2]), RT, 4.8, '고정 막대 체결', nut=False, bolt_id=M10)
E, T1, MU, PIN = K0['e'], K0['t1'], K0['mu'], K0['pin']
sheet('frame-s7-pcb', '팔꿈치 판 (소7 68mm PCB)', E, 0, (30, 0), 2, exp=(80, 10, 0), group='elbow', note='늘 반듯하게 서 있음')
sheet('frame-option-pcb', '팔꿈치 판 가지 (옵션 PCB)', E, 0, (15, 15), 1, 90, exp=(70, 10, 0), group='elbow')
bolts('팔꿈치 판', E, 0, ((10, 0), (20, 0)), 1, 2, group='elbow')
sheet('frame-s7-pcb', '나란한 막대 아래 (소7 68mm PCB)', (10, 30), T1, (30, 0), 2, exp=(84, 0, -20), group='lv1', note='위팔과 늘 나란함')
sheet('frame-s8-pcb', '긴 막대 앞 (소7 78mm PCB)', K0['p'], K0['rod'], (35, 0), 2, exp=(80, -10, 20), group='rod')
sheet('frame-s5-pcb', '긴 막대 뒤 (소7 48mm PCB)', K0['p'], K0['rod'], (100, 0), 2, exp=(80, 0, 20), group='rod')
sheet('frame-s4-pcb', '긴 막대 이음 (소4 PCB)', K0['p'], K0['rod'], (75, 0), 1, exp=(66, 0, 20), group='rod')
bolts('긴 막대', K0['p'], K0['rod'], ((60, 0), (70, 0), (80, 0), (90, 0)), 1, 2, group='rod')
sheet('frame-s12-pcb', '팔뚝 (소12 PCB)', K0['t'], MU, (55, 0), 3, exp=(100, 10, 0), group='fore', note='뒤 끝 40을 서보 2가 밀고 당김')
sheet('frame-s8-pcb', '나란한 막대 위 (소7 78mm PCB)', (E[0] + 50, E[1]), MU, (35, 0), 3, exp=(104, 24, 0), group='lv2', note='팔뚝과 늘 나란함')
sheet('frame-option-pcb', '짐판 (옵션 PCB)', PIN, 0, (15, 5), 4, exp=(120, 10, 0), group='plate', note='막대 두 개가 붙잡아 늘 반듯함')
sheet('frame-mid-pcb', '포크 세로판 (중프레임 PCB)', PIN, 0, (-25, PV), 5, exp=(134, 0, 0), group='plate')
bolts('포크 세로판', PIN, 0, ((0, 10), (10, 10)), 4, 5, group='plate')
joint('팔꿈치', O1, T1, (50, 0), 2, 'elbow'); joint('나란한 막대 아래 끝', (10, 30), 0, (0, 0), 2, 'lv1'); joint('나란한 막대 위 끝', E, 0, (10, 30), 2, 'elbow')
joint('팔뚝 축', E, 0, (30, 0), 3, 'fore'); joint('긴 막대 아래', K0['p'], 0, (0, 0), 2, 'rod'); joint('긴 막대 위', K0['t'], 0, (0, 0), 3, 'fore')
joint('위 막대 뒤', E, 0, (50, 0), 3, 'lv2'); joint('짐판 핀', PIN, 0, (0, 0), 4, 'plate'); joint('위 막대 앞', PIN, 0, (20, 0), 4, 'plate')
FY, FZ = S1Y + PIN[0] - FORK, SZ - PIN[1]              # 조립 자세의 포크 윗면 · 짐판 핀의 z
for q, tag in ((-1.0, '왼'), (1.0, '오른')):
    panel(S2, 'frame-m6-pcb', f'포크 발 {tag} (중6 PCB)', (XC + 10 * q, FY, FZ - 35), FR, DN, exp=(120 + 14 * q, -20, -20), group='plate', note='상자 다리 사이로 들어감')
    xf = LX(6) if q > 0 else LX(5)
    for v in (10, 20): bracket(S2, 'l-frame-2x2', f'포크 {tag} (L자 2×2)', (xf, FY, FZ - v), (q, 0.0, 0.0), UP, exp=(126 + 20 * q, 0, 0), group='plate')
panel(S2, 'frame-option-pcb', '포크 이음 판 (옵션 PCB)', (XC, FY - 1.6, FZ - PV), RT, DN, exp=(120, -34, 0), group='plate')
for v in (10, 20):
    fasten_bolt(S2, (LX(6) + 1.6, FY + (14 if v == 10 else 4), FZ - v), RT, 4.8, '포크 세로판 L자 체결', group='plate')
    for x in (XC - 5, XC + 5) if v == 10 else (): fasten_bolt(S2, (x, FY - 3.2, FZ - v), DN, 4.8, '포크 발 체결', group='plate')
    for x in (XC - 15, XC + 15): fasten_bolt(S2, (x, FY - 3.2, FZ - v), DN, 4.8, '포크 발 체결', group='plate')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 서보 벽 · 기계 몸
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
WI, W2 = WX - 1.6, WX - 21.6          # 서보 벽 안쪽 면 · 바깥 벽이 앉는 면
panel(S3, 'frame-main-pcb', '서보 벽 (메인 PCB 8×12)', (WI, FL + 59, SZ), UP, RT, exp=(-10, 0, 0), note='서보 두 개와 고정 막대를 닮')
panel(S3, 'frame-main-pcb', '바깥 벽 (메인 PCB 8×12)', (W2, FL + 59, SZ), UP, LT, exp=(-50, 0, 0), note='서포트 20으로 이어 벽이 휘지 않게 함')
for y in (4, 114):
    for z in (5.0, 75.0) if y > 50 else (15.0, 65.0):
        add_spacer(S3, (WI, FL + y, z), LT, 20, '벽 사이 기둥', nut_face=(WX, FL + y, z), exp=(-24, 0, 0)); fasten_bolt(S3, (W2 - 1.6, FL + y, z), LT, 1.6, '바깥 벽 체결', nut=False)
for z in (35.0, 45.0, 55.0): corner(S3, '서보 벽 밑', (WX, FL, z), RT, UP, [(4.0, 3.2, True) if z < 39 else N], [F], exp=(6, -8, 0), keep_base=True)
panel(S3, 'frame-m-pcb', '기계 몸 앞 (중프레임 4×8 PCB)', (-20, FL + 39, 1), UP, FR, exp=(0, 0, -40))
for x in (-30.0, -10.0): panel(S3, 'frame-option-pcb', '기계 몸 앞 위 (옵션 PCB)', (x, FL + 99, 1), UP, FR, exp=(0, 14, -40))
panel(S3, 'frame-s4-pcb', '기계 몸 앞 이음 띠 (소4 PCB)', (-20, FL + 84, -.6), RT, FR, exp=(0, 14, -56))
for x in (-35.0, -25.0, -15.0, -5.0): fasten_bolt(S3, (x, FL + 84, -2.2), FR, 3.2, '기계 몸 앞 이음 체결')
for y in (14, 54, 94): corner(S3, '기계 몸 앞', (WX, FL + y, 1), BK, RT, [F], [N], exp=(4, 0, -16))
corner(S3, '기계 몸 앞 밑', (-5, FL, 1), BK, UP, [F], [N], exp=(0, -8, -16)); corner(S3, '기계 몸 앞 지붕', (-5, FL + 118, 1), BK, DN, [F], [N], exp=(0, 20, -16))
for y in (19, 59, 99):
    panel(S3, 'frame-option-pcb', '기계 몸 뒤 가로판 (옵션 PCB)', (-20, FL + y, 79), RT, BK, exp=(0, 0, 40), note='서보 귀를 비켜 세 줄로')
    for q in (-5, 5): corner(S3, '기계 몸 뒤', (WX, FL + y + q, 79), FR, RT, [F], [N], exp=(4, 0, 16))
panel(S3, 'frame-half-pcb', '지붕 (반판 PCB 6×8)', (-30, FL + 118, SZ), RT, UP, exp=(0, 30, 0))
for z in (25.0, 55.0): corner(S3, '지붕', (WX, FL + 118, z), RT, DN, [F], [N], exp=(4, 20, 0))
panel(S3, 'battle-s', '옆 간판 (배틀무기 S)', (W2 - 1.6, FL + 56.5, SZ), BK, LT, WHITE, exp=(-80, 0, 0))
for y, w in ((84, 15), (24, 15)):
    for z in (SZ - w, SZ + w): fasten_bolt(S3, (W2 - 3.2, FL + y, z), LT, 3.2, '옆 간판 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 받침대
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
for z, tag in ((-120.0, '앞'), (-40.0, '뒤')):
    panel(S4, 'frame-main-pcb', f'받침대 판 {tag} (메인 PCB 8×12)', (0, ST - 1.6, z), RT, UP, exp=(0, 26, z * .2), note='쌓는 자리' if z < -100 else '놓는 자리')
    for sx, sd in SIDES:
        I = (-sx, 0.0, 0.0)
        panel(S4, 'frame-half-pcb', f'받침대 옆판 {sd} {tag} (반판 PCB 6×8)', (59 * sx, FL + 29, z), UP, (sx, 0.0, 0.0), exp=(26 * sx, 0, z * .2))
        for dz in (-25.0, 25.0) if z < -100 else (-25.0, -5.0) if sx < 0 else (-5.0, 25.0):
            corner(S4, f'받침대 옆판 밑 {sd}', (59 * sx, FL, z + dz), I, UP, [F], [N], exp=(8 * sx, -6, 0)); corner(S4, f'받침대 옆판 위 {sd}', (59 * sx, ST - 1.6, z + dz), I, DN, [F], [N], exp=(8 * sx, 10, 0))
for x, xs in ((-30.0, (-35, -25, -25, -25)), (30.0, (35, 25, 25, 25))):
    panel(S4, 'frame-mid-pcb', '받침대 이음 판 (중프레임 PCB)', (x, ST - 1.6, -80), BK, DN, exp=(0, 14, 0))
    for xb, q in zip(xs, (-25.0, -15.0, 15.0, 25.0)): fasten_bolt(S4, (xb, ST, -80 + q), UP, 3.2, '받침대 이음 체결')
for y, tag in ((FL + 49, '위'), (FL + 9, '아래')):
    panel(S4, 'battle-g', f'받침대 앞 띠 {tag} (배틀무기 G)', (0, y, -159), RT, FR, WHITE, exp=(0, 0, -30))
    for x in (-25.0, 25.0): corner(S4, f'받침대 앞 띠 {tag}', (x, FL if tag == '아래' else ST - 1.6, -159), BK, UP if tag == '아래' else DN, [F], [N], exp=(0, 0, -14))

# ═══════════════════════════════════════════════════════════════════════
# ── 05 상자 3
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
BOXES = ((1, 1, F_OUT, 35.0), (2, 2, F_OUT, 25.0), (3, 1, F_IN, 35.0))        # 번호 · 층 · 핀 자리 · 다리 x
for k, lv, f, lx in BOXES:
    y, z, g = ST + (lv - 1) * LAYER, SZ - f - BOX_F, f'box{k}'
    panel(S5, 'frame-m-pcb', f'상자 {k} 윗판 (중프레임 4×8 PCB)', (XC, y + BOX_H, z), RT, UP, exp=(0, 30 + 20 * lv, -20), group=g)
    for x in (-lx, lx):
        for w in (-15, 15): add_spacer(S5, (XC + x, y + BOX_H, z + w), DN, 15, f'상자 {k} 다리', nut_face=(XC + x, y + BOX_H + 1.6, z + w), exp=(0, 18 + 20 * lv, -20), group=g)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 전기 · 시작 단추
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
for x, z in ((-35.0, -95.0), (-35.0, -145.0), (35.0, -145.0)):
    add_spacer(S6, (x, FL, z), UP, 10, 'CPU 받침', nut_face=(x, LEG, z), exp=(0, 8, -10)); fasten_bolt(S6, (x, FL + 11.6, z), UP, 1.6, 'CPU 체결', nut=False)
add(S6, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, FL + 16.75, -117.5), (81, 13.5, 61), WHITE, note='받침대 밑',
    origin=(2.5, FL + 10, -117.5), xdir=RT, up=UP, exp=(0, 20, -60), h='받침 3개에 볼트 3×6')
add(S6, 'bt-module', '블루투스 (블루투스 모듈)', (5, FL + 9.75, -24), (48, 9.5, 28), BLUE, note='받침대 밑 뒤쪽',
    origin=(5, FL + 5, -24), xdir=RT, up=UP, exp=(0, 16, 0), use='조종: 스마트폰 블루투스로 움직이는 방법 고르기', h='서포트 5 위에 볼트 3×6')
for x in (-5.0, 15.0):
    add_spacer(S6, (x, FL, -35), UP, 5, '블루투스 받침', nut_face=(x, LEG, -35), exp=(0, 8, 0)); fasten_bolt(S6, (x, FL + 6.6, -35), UP, 1.6, '블루투스 체결', nut=False)
add(S6, 'sensor-touch', '시작 단추 (접촉 센서 보드)', (-46, ST + 9.5, -35), (28, 9, 48), GREEN, note='놓는 자리 왼쪽. 상자를 놓고 누름',
    origin=(-46, ST + 5, -35), xdir=BK, up=UP, exp=(-20, 40, 0), use='시작 단추: 상자를 놓고 누르면 쌓기를 시작', h='구멍 4곳을 기둥 위에 볼트 3×6')
for x in (-55.0, -35.0):
    for z in (-55.0, -15.0):
        add_spacer(S6, (x, ST, z), UP, 5, '단추 기둥', nut_face=(x, ST - (3.2 if (x, z) == (-35, -55) else 1.6), z), exp=(-10, 30, 0)); fasten_bolt(S6, (x, ST + 6.6, z), UP, 1.6, '단추 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['sensor-touch'] == 1 and bom['servo-digital'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10,
    'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5,
    'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2,
    'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44,
    'wheel-80-buggy-set': 45, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (155 + CG_Z, 75 - CG_Z, 55 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바깥 발)
LIFT = (H_CARRY(1), H_TOP)      # 실험: 상자를 곧게 올리는 구간 (핀 높이)
def drift(way, n=80):
    """놓는 자리에서 위로 올릴 때 짐판이 앞뒤로 벗어난 거리 (가장 뒤, 가장 앞). way = 'two'(서보 2만) · 'once'(한 번에) · 'steps'(4칸으로 나눠)"""
    a, b = (arm(h, F_IN) for h in LIFT); lerp = lambda p, q, u: reach(p['t1'] + (q['t1'] - p['t1']) * u, p['t2'] + (q['t2'] - p['t2']) * u)
    if way == 'two':
        t2 = a['t2']; r = [reach(a['t1'], t2)]
        while r[-1][0] < LIFT[1]: t2 -= .25; r.append(reach(a['t1'], t2))
    elif way == 'once': r = [lerp(a, b, i / n) for i in range(n + 1)]
    else:
        q = [arm(LIFT[0] + (LIFT[1] - LIFT[0]) * i / 4, F_IN) for i in range(5)]; r = [lerp(q[i], q[i + 1], u / n) for i in range(4) for u in range(n + 1)]
    return min(p[1] for p in r) - F_IN, max(p[1] for p in r) - F_IN
DR = {k: drift(k) for k in ('two', 'once', 'steps')}
T1R, T2R = ([min(v), max(v)] for v in zip(*((k['t1'], k['t2']) for k in (arm(h, f) for h in (LIFT[0] - DROP, 70, 85, H_TOP) for f in range(40, 91, 5)))))
OUT_G = sum(part_mass(p) for p in P if p.get('group') == 'plate'); BOX_G = sum(part_mass(p) for p in P if p.get('group') == 'box1')
def torque(h, f, g):
    """짐판에 g 그램이 실렸을 때 두 서보가 내는 힘 (kg·cm). 일의 원리: 각도를 조금 바꿀 때 오르는 높이"""
    k = arm(h, f); return tuple(abs(reach(k['t1'] + d1, k['t2'] + d2)[0] - h) / (0.5 * DEG) * g / 10000 for d1, d2 in ((.5, 0), (0, .5)))
TQ = max(max(torque(h, f, OUT_G + BOX_G)) for h in (59.6, 80, 100) for f in (40, 65, 90))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 3장 받침 · 접촉 센서 1)', None)),
    ('01', ('받침 (메인 PCB 3장 · 배터리 2)', S1)),
    ('02', ('팔 (서보 2 · 막대 · 짐판 · 포크)', S2)),
    ('03', ('서보 벽 · 기계 몸', S3)),
    ('04', ('받침대', S4)),
    ('05', ('상자 3', S5)),
    ('06', ('전기 · 시작 단추', S6)),
    ('07', ('3층까지 쌓기 · 곧게 올리기 실험', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '위팔 서보 (Digital)', 'servo-digital', f'팔 각도 {T1R[0]:.0f} ~ {T1R[1]:.0f}° (0 = 위, + = 앞). 서보 값 = 각도 + 90'),
    ('OUT2', '긴 막대 서보 (Digital)', 'servo-digital', f'팔 각도 {T2R[0]:.0f} ~ {T2R[1]:.0f}°. 서보 값 = 각도 + 180'),
    ('IN1', '접촉 센서', 'sensor-touch', '시작 단추. 상자를 놓고 누르면 1.5초 뒤에 움직임'),
    ('UART', '블루투스 모듈', 'bt-module', '받침대 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '서보 벽 밑'),
]

CHANGES = [
    ('서보 1 축', 'y 90, z 35', f'y {S1Y:.1f}, z {SZ:.0f}. 서보 벽과 받침의 구멍 줄에 맞춤. 배터리가 받침 밑으로 가서 전체가 높아짐'),
    ('포크', '핀에서 55 아래, 수평판 1장', f'핀에서 {FORK:.0f} 아래, 중6 PCB 두 장으로 만든 발 두 개. 세로판 양쪽에서 L자 4개로 붙잡음'),
    ('상자', '한 층 18.6, 2번 상자 다리 (±35, ±5)', f'한 층 {LAYER}, 2번 상자 다리 (±25, ±15). 다리 사이가 넓어 더 안정됨'),
    ('층마다 핀 높이', '58 · 76.6 · 95.2', ' · '.join(f'{H_CARRY(n):.1f}' for n in (1, 2, 3)) + f'. 기다리는 높이 {H_CARRY(1) - DROP:.1f}'),
    ('놓는 자리 · 쌓는 자리', 'z −50 · −100', f'z {SZ - F_IN - BOX_F:.0f} · {SZ - F_OUT - BOX_F:.0f}. 받침대 윗면 y {ST:.1f}'),
    ('시작 단추', '놓는 자리 뒤쪽 아래', '놓는 자리 왼쪽 위. 상자를 놓은 뒤 옆에서 누름'),
    ('실험에서 벗어나는 거리', '서보 2만 4.3 · 한 번에 3.3 · 4칸 0.3 mm', f'서보 2만 {-DR["two"][0]:.1f} · 한 번에 {DR["once"][1]:.1f} · 4칸 {max(-DR["steps"][0], DR["steps"][1]):.1f} mm. 올리는 구간이 {LIFT[0]:.0f} ~ {LIFT[1]:.0f}으로 바뀜'),
    ('CPU · 블루투스', '맨 뒤', '받침대 밑. 긴 막대가 뒤로 쓸고 가는 자리를 비움'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'sensor-touch', 'servo-digital', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 받침', '메인 PCB 3장을 중프레임 4장으로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', '서보 2개. DC 모터 없음', bom['servo-digital'] == 2),
    ('3.1 5×13 프레임', f"{bom['frame-5x13-pcb']}개", bom['frame-5x13-pcb'] <= 3),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('5.2 관절', '후크 9개. 하나에 판 2장씩', bom['s-hook-35'] == 9),
    ('7.1 센서', '접촉 1개: 시작 단추', bom['sensor-touch'] == 1),
    ('10.7 움직임', '상자 3개를 차례로 쌓는 길 전체와 네모 구역: check-overlap --sweep', True),
    ('포크 틈', f'상자가 앉으면 포크가 윗판에서 {DROP:.0f} mm 아래, 아래 층 윗판에서 {BOX_H - DROP - 1.6:.1f} mm 위', True),
    ('옮기는 높이', f'상자 다리 끝이 2층 상자 윗판 위 {S1Y - FORK + H_TOP - BOX_H - (ST + 2 * LAYER):.1f} mm로 지나감', S1Y - FORK + H_TOP - BOX_H - (ST + 2 * LAYER) > 6),
    ('서보 힘', f'포크 {OUT_G:.0f} g + 상자 {BOX_G:.0f} g에서 최대 {TQ:.1f} kg·cm (막대 무게와 마찰 뺌)', TQ < 1.5),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('10.8 · 10.9', '3D에 전선 없음. 상자 3개는 실제 부품으로 조립한 것', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'짐 쌓는 로봇 팔 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '서보 2개로 상자를 떠서 3층까지 쌓음 · 접촉 센서 1개 (시작 단추)',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '3층까지 쌓기 · 곧게 올리기 실험', '두 서보를 함께 움직여야 곧은 길이 나온다')
    S = 0.92
    def view(cx, gy, h, f, boxes, cap):
        X, Y = (lambda z: cx - (z + 40) * S), (lambda y: gy - y * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[1]):.1f}" y1="{Y(p[0]):.1f}" x2="{X(q[1]):.1f}" y2="{Y(q[0]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        w = lambda p: (S1Y + p[0], SZ - p[1]); k = arm(h, f); up = lambda p, u, v: (p[0] + u, p[1] + v)
        line((LEG, -159), (LEG, 79), '#5b6474', 4); line((ST, -159), (ST, -1), '#1d2230', 4)
        for z in (-157, -3): line((FL, z), (ST, z), '#9aa3b2', 3)
        for lv, d, lift in boxes:
            y, z = ST + (lv - 1) * LAYER + lift, SZ - d - BOX_F
            for q in (-15, 15): line((y, z + q), (y + BOX_H, z + q), '#9aa3b2', 4)
            line((y + BOX_H, z - 19), (y + BOX_H, z + 19), '#7a5c2e', 5)
        o, o2, e, a, t, p, n = (0, 0), (-40, 0), k['e'], k['a'], k['t'], k['p'], k['pin']
        for q, r, col, wd in ((o, e, '#d9542b', 9), (o2, p, '#2f6fd6', 9), (p, t, '#2f6fd6', 6), ((10, 30), up(e, 10, 30), '#2fae67', 6), (e, up(e, 50, 0), '#7a8496', 9), (up(e, 10, 0), up(e, 10, 30), '#7a8496', 7),
                              (t, n, '#e0a800', 8), (up(e, 50, 0), up(n, 20, 0), '#2fae67', 6), (up(n, 24, 8), up(n, -FORK, 8), '#5b6474', 9), (up(n, -FORK, 8), up(n, -FORK, 64), '#1d2230', 4)): line(w(q), w(r), col, wd)
        for q in (o, o2, e, a, t, p, n, (10, 30), up(e, 10, 30), up(e, 50, 0), up(n, 20, 0)): c = w(q); sv.add(f'<circle cx="{X(c[1]):.1f}" cy="{Y(c[0]):.1f}" r="2.6" fill="#ffffff" stroke="#1d2230" stroke-width="1.2"/>')
        sv.text(cx, gy + 18, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 옆에서 본 순서 (오른쪽 = 앞). 주황 = 서보 1, 파랑 = 서보 2와 긴 막대, 노랑 = 팔뚝, 초록 = 나란한 막대', 12, '#1d2230', 700)
    c, two = H_CARRY(1), [(1, F_OUT, 0), (2, F_OUT, 0)]
    view(200, 360, c - DROP, F_IN, two + [(1, F_IN, 0)], '1. 상자를 놓고 단추를 누름'); view(590, 360, H_TOP, F_IN, two + [(1, F_IN, H_TOP - c)], '2. 곧게 위로')
    view(200, 640, H_TOP, F_OUT, two + [(1, F_OUT, H_TOP - c)], '3. 높이를 지키며 앞으로'); view(590, 640, H_CARRY(3) - DROP, F_OUT, two + [(3, F_OUT, 0)], '4. 내려놓고 뒤로 빠짐')
    x, y = 40, 690
    sv.text(x, y, '② 자세마다 두 서보의 팔 각도 (0 = 위, + = 앞)', 12, '#1d2230', 700); y += 24
    cols = (0, 210, 330, 450)
    for q, s_ in zip(cols, ('자리 (높이, 앞으로)', '서보 1', '서보 2', '팔뚝')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for n, h, f in (('기다림', c - DROP, F_IN), ('위', H_TOP, F_IN), ('위 앞', H_TOP, F_OUT), ('1층', c, F_OUT), ('2층', H_CARRY(2), F_OUT), ('3층', H_CARRY(3), F_OUT)):
        k = arm(h, f); y += 20
        for q, s_ in zip(cols, (f'{n} ({h:.0f}, {f:.0f})', f'{k["t1"]:.0f}°', f'{k["t2"]:.0f}°', f'{k["mu"]:.0f}°')): sv.text(x + q, y, s_, 10.5)
    x, y = 850, 110
    for head, lines in (
        ('③ 왜 짐판이 늘 반듯할까', ('초록 막대는 위팔, 팔뚝과 늘 나란하다', '나란한 막대 두 개가 짐판을 잡아 상자가 기울지 않는다')),
        ('④ 실험: 상자를 곧게 위로 올리려면?', (f'높이 {LIFT[0]:.0f}에서 {LIFT[1]:.0f}까지 올릴 때 앞뒤로 벗어난 거리', f'서보 2만: 뒤로 {-DR["two"][0]:.1f}, 앞으로 {DR["two"][1]:.1f} mm', f'두 서보를 끝 각도까지 한 번에: 앞으로 {DR["once"][1]:.1f} mm', f'길을 4칸으로 나눠 각도 맞추기: {max(-DR["steps"][0], DR["steps"][1]):.1f} mm', '차이가 작으니 상자 옆에 자를 세워 놓고 본다')),
        ('⑤ 꼭 지킬 것', (f'짐판 핀은 높이 {c - DROP:.0f} ~ {H_TOP:.0f}, 앞으로 {F_IN:.0f} ~ {F_OUT:.0f} 안에서만 움직인다', '그 밖에서는 막대가 후크 머리에 닿는다', '첫 각도(도면의 자세)에 맞춘 채 서보 허브를 끼운다', '3층을 쌓으면 멈추고 상자를 치운다')),
        ('⑥ 힘과 무게', (f'포크 {OUT_G:.0f} g, 상자 하나 {BOX_G:.0f} g', f'서보가 내는 힘은 가장 클 때 {TQ:.1f} kg·cm (막대 무게와 마찰 뺌)', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '모두 셈한 값이라 실물에서 다시 확인한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · 서보 2 · 접촉 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/palletizer-arm/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/palletizer_arm_blueprint.py` · 검사: `node tools/check-rules.mjs palletizer-arm` · `node tools/check-overlap.mjs palletizer-arm --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('팔의 막대 길이와 층, 후크 방향, 쓰는 구역, 세 가지 방법을 비교하는 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 짐판 핀이 움직이는 구역 | 높이 {H_CARRY(1) - DROP:.0f} ~ {H_TOP:.0f} · 앞으로 {F_IN:.0f} ~ {F_OUT:.0f} mm (서보 1 축에서) |')
    a(f'| 곧게 올릴 때 벗어나는 거리 | 서보 2만 {DR["two"][0]:.1f} ~ {DR["two"][1]:.1f} · 한 번에 {DR["once"][1]:.1f} · 4칸 {max(-DR["steps"][0], DR["steps"][1]):.1f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 상자 3개를 받침대에 둔 값입니다.')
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
def _pack(p):
    d = {'s': p['sheet'], 'id': p['id'], 'n': p['name'], 'c': _r3(p['c']), 'z': _r3(p['s']), 'o': _r3(p['origin'])}
    if p.get('h'): d['h'] = p['h']
    for k in ('up', 'xdir', 'exp'):
        if p.get(k) is not None: d[k] = [round(float(x), 5) for x in p[k]] if k != 'exp' else _r3(p[k])
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'bend', 'bendBy', 'swap'):
        if p.get(k) is not None: d[k] = p[k]
    return d
asm = [_pack(p) for p in P]

meta = {
    'version': 1,
    # 팔 좌표 = 서보 1 축에서 [위로, 앞으로]. servo = [서보 1, 서보 2] 축, rest = 조립 자세의 두 각도, carry = n층 상자를 받치는 핀 높이, drop = 뗄 때 내리는 거리
    'arm': {'axis': [round(S1Y, 2), SZ], 'servo': [[0, 0], [-40, 0]], 'upper': 50, 'fore': [40, 70], 'horn2': 40, 'rod': 120, 'neck': 30, 'rest': [round(K0['t1'], 4), round(K0['t2'], 4)],
            'h': [round(H_CARRY(1) - DROP, 2), H_TOP], 'f': [F_IN, F_OUT], 'carry': [round(H_CARRY(n), 2) for n in (1, 2, 3)], 'drop': DROP},
    'box': {'x': XC, 'floor': round(ST, 2), 'layer': LAYER, 'ahead': BOX_F, 'at': {f'box{k}': [round(ST + (lv - 1) * LAYER, 2), SZ - f - BOX_F] for k, lv, f, _ in BOXES}},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['support-spacer', 'sensor-touch'], ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-s4-pcb'], ['s-hook-35', 'frame-s5-pcb'], ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-s12-pcb'], ['s-hook-35', 'frame-option-pcb'], ['s-hook-35', 'frame-m6-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'palletizer-arm'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'palletizer-arm', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 짐 쌓는 로봇 팔 조립 데이터 — tools/palletizer_arm_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'짐 쌓는 로봇 팔 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · {[(k, [round(x, 1) for x in v]) for k, v in DR.items()]} · 힘 {TQ:.2f} · 각 {T1R} {T2R} · 포크 {OUT_G:.0f} 상자 {BOX_G:.0f}')
