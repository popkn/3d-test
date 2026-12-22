# 세 손가락 집게 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/three-finger-gripper/1단계_구조설계.md
#   배우는 것 = 힘 나누기: 자유롭게 기우는 막대 하나로 두 손가락이 함께 닿음 (중학교 3학년). 서보 2개, 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/three_finger_gripper_blueprint.py → three-finger-gripper/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/three-finger-gripper/assembly.js
#        검사: node tools/check-rules.mjs three-finger-gripper · node tools/check-overlap.mjs three-finger-gripper --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'three-finger-gripper')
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
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '세 손가락 집게'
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

# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞(물건 쪽) = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
LEG = 25.0                  # 받침 판 아랫면
FL = LEG + 1.6              # 26.6 받침 윗면. 세운 판의 구멍 줄: FL + 4 + 10k
HY = FL + 48.4              # 75.0 서보 2 허브 윗면 = 옆 손가락 1층의 아랫면. 층은 1.6씩 올라감
UZ = -25.0                  # 옆 손가락 축의 z. 축은 (±45, UZ), 서보 2 축은 (−10, UZ + 55)
HX = -9.0                   # 서보 1 허브의 왼쪽 면 = 엄지 1층의 오른쪽 면. 층은 왼쪽으로 1.6씩
S1Y, S1Z = FL + 139, -20.0  # 서보 1 축
XW = HX + 48.4              # 39.4 서보 1 벽의 왼쪽 면
RF = FL + 158               # 지붕 아랫면
PAD = 5.6                   # 손가락 가운데 줄에서 손끝 판 안쪽 면까지
OBJ_U, OBJ_R, BUMP = 55.0, 20.3, 34.0       # 물건: 손가락 축에서 앞으로 · 원판 반지름 · 왼쪽으로 튀어나온 끝
G_OPEN, G_MAX, G_LOCK, T_MAX = 10.0, 56.0, 35.0, 50.0       # 서보 2: 벌림 · 물건이 없을 때 끝 · 실험에서 끝, 서보 1 끝
def meet(a, ra, b, rb, side):
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy)
    k = (ra * ra - rb * rb + d * d) / (2 * d); h = math.sqrt(max(0.0, ra * ra - k * k))
    return (a[0] + (k * dx - side * h * dy) / d, a[1] + (k * dy + side * h * dx) / d)
def ang(a, b): return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
def on(q, a, p): c, s = math.cos(a * DEG), math.sin(a * DEG); return (q[0] + c * p[0] - s * p[1], q[1] + s * p[0] + c * p[1])
S2, PV, ARM, HALF, LINK, LR = (-55.0, -10.0), 45.0, 30.0, 20.0, 40.0, math.hypot(10, 20)
def side(s, d, b):
    """옆 손가락 하나 (s = 1 오른쪽, −1 왼쪽). d = 서보 2 각, b = 힘 나누는 막대의 기울기. 돌려주는 값 = 막대 끝, 오므린 각, 이음 막대 각"""
    c = on(S2, d, (ARM, 0)); e = on(c, b, (0, HALF * s)); p = (0.0, PV * s); q = meet(p, LR, e, LINK, s)
    a = -s * (ang(p, q) + s * math.degrees(math.atan2(20, 10))); a = (a + 180) % 360 - 180
    return e, a, ang(e, q)
def solve_b(f):
    lo, hi = -30.0, 30.0; fl = f(lo)
    for _ in range(50):
        m = (lo + hi) / 2
        if (f(m) > 0) == (fl > 0): lo = m
        else: hi = m
    return (lo + hi) / 2
def grip(d, stop=(99, 99), lock=False):
    """서보 2가 d°일 때 두 손가락 (왼, 오른). stop = 물건에 닿아 더 못 가는 오므린 각. 둘 다 닿거나 (고정했을 때) 하나라도 닿으면 full"""
    cl = lambda b: (side(-1, d, b)[1], side(1, d, b)[1])
    b = 0.0 if lock else solve_b(lambda b: cl(b)[0] - cl(b)[1]); a = cl(b); full = False
    over = [a[i] > stop[i] for i in (0, 1)]
    if lock: full = any(over)
    elif any(over):
        i = 0 if a[0] - stop[0] > a[1] - stop[1] else 1
        b = solve_b(lambda b: cl(b)[i] - stop[i]); a = cl(b); full = a[1 - i] > stop[1 - i]
    return dict(d=d, b=b, L=a[0], R=a[1], full=full)
def touch(u, x, r=0.0):
    """손끝 판이 (앞 u, 가운데에서 x) 자리에 반지름 r인 것에 닿는 오므린 각"""
    lo, hi = -12.0, 60.0
    for _ in range(50):
        m = (lo + hi) / 2
        if (PV - x) * math.cos(m * DEG) - u * math.sin(m * DEG) - PAD > r: lo = m
        else: hi = m
    return lo
STOP = (min(touch(OBJ_U + 4, BUMP), touch(OBJ_U, 0, OBJ_R)), touch(OBJ_U, 0, OBJ_R))      # 왼쪽은 튀어나온 끝에 먼저 닿음
def closed(lock):
    d = G_OPEN
    while not grip(d, STOP, lock)['full']: d += .05
    return d - .05
def thumb(t):
    """엄지: 서보 1이 t°일 때 끝마디 뿌리, 끝마디 각, 엇갈린 막대 각"""
    k = on((0, 0), t, (60, 0)); g = (10.0, 30.0); r = math.hypot(20, 10); q = meet(k, r, g, 50, 1)
    return k, (ang(k, q) - math.degrees(math.atan2(-10, -20)) + 180) % 360 - 180, ang(g, q)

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
P1 = '01'
for z, tag in ((-80.0, '앞'), (0.0, '가운데'), (80.0, '뒤')):
    panel(P1, 'frame-main-pcb', f'받침 {tag} (메인 PCB 8×12)', (0, LEG, z), RT, UP, exp=(0, 0, z * .3))
for x in (-30.0, 20.0):
    panel(P1, 'frame-mid-pcb', '받침 이음 판 앞 (중프레임 PCB)', (x, FL, -40), BK, UP, exp=(0, 12, 0), note='메인 두 장을 위에서 이음')
    for q in (-25.0, -15.0, 15.0, 25.0): fasten_bolt(P1, (x + (5 if q in (-25.0, 15.0) else -5), FL + 1.6, -40 + q), UP, 3.2, '받침 이음 앞 체결')
for sx, sd in SIDES:
    panel(P1, 'frame-mid-pcb', f'받침 이음 판 뒤 {sd} (중프레임 PCB)', (30 * sx, LEG, 40), BK, DN, exp=(0, -14, 0), note='메인 두 장을 밑에서 이음. 배터리와 바닥 사이 틈에 들어감')
    for x, z in ((35, 15), (25, 25), (35, 55), (25, 65)): fasten_bolt(P1, (x * sx, FL, z), UP, 3.2, f'받침 이음 뒤 {sd} 체결')
    for z in (-115.0, -45.0, 25.0, 115.0): add_spacer(P1, (55 * sx, LEG, z), DN, 25, '발', nut_face=(55 * sx, FL, z), exp=(0, -24, 0))
    add(P1, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', (30 * sx, LEG - 14.4, 80), (58, 18.8, 79.6), BLACK, note='받침 밑 뒤쪽. 앞으로 나간 손가락과 균형을 맞춤',
        origin=(30 * sx, LEG - 5, 80), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍을 서포트 5에 볼트 3×6')
    for x in (15.0 * sx, 45.0 * sx):
        for z in (45.0, 115.0) if x != -15 else (115.0,):
            add_spacer(P1, (x, LEG, z), DN, 5, '배터리 기둥', nut_face=(x, FL, z), exp=(0, -14, 0)); fasten_bolt(P1, (x, LEG - 7.5, z), DN, 2.5, f'배터리 {sd} 귀 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 02 옆 손가락 두 개 (서보 2 · 힘 나누는 막대)
# ═══════════════════════════════════════════════════════════════════════
P2 = '02'
LY = lambda n: HY + 1.6 * (n - 1)                      # 옆 손가락 n층 판의 아랫면
AT = lambda p, y: (p[1], y, UZ - p[0])                 # 옆 손가락 좌표 (앞 u, 오른쪽 v) → 세계 좌표
def flat(pid, name, q, a, c, n, turn=0.0, **kw):
    r = (a + turn) * DEG; panel(P2, pid, name, AT(on(q, a, c), LY(n)), (math.sin(r), 0.0, -math.cos(r)), UP, **kw)
def joint(name, q, a, p, hi, group): return hook(P2, f'{name} (후크 S35)', AT(on(q, a, p), LY(hi + 1)), UP, group)
G0 = grip(G_OPEN); C0 = on(S2, G_OPEN, (ARM, 0))
add(P2, 'servo-digital', '옆 손가락 서보 OUT2 (서보모터)', (-10, HY - 28.5, UZ + 45), (20, 33, 40), BLACK, 'servo', '축이 위를 봄',
    origin=(-10, HY - 45, UZ + 45), shaft=(-10, HY - 4.8, UZ + 55), up=UP, xdir=FR, exp=(0, 20, 30), h='귀 구멍 4곳을 서보 기둥에 볼트 3×6')
for z in (UZ + 20, UZ + 70):
    for x in (-15, -5):
        add_spacer(P2, (x, FL, z), UP, 25, '서보 2 기둥', nut_face=(x, LEG, z), exp=(0, 10, 0)); fasten_bolt(P2, (x, HY - 21.0, z), UP, 2.4, '서보 2 귀 체결', nut=False)
D2 = (math.sin(G_OPEN * DEG), 0.0, -math.cos(G_OPEN * DEG))
add(P2, 'wheel-guide-30-servo', '서보 2 허브 (휠가이드 서보)', (-10, HY - 4, UZ + 55), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=(-10, HY, UZ + 55), xdir=D2, up=DN, exp=(0, 36, 30), group='crank2', h='서보 출력축에 끼움')
flat('frame-s5-pcb', '서보 2 팔 (소7 48mm PCB)', S2, G_OPEN, (10, 0), 1, exp=(0, 48, 30), group='crank2', note='축에서 30 떨어진 구멍에 힘 나누는 막대')
for s in (-10, 10): fasten_bolt(P2, AT(on(S2, G_OPEN, (s, 0)), LY(2)), UP, 4.0, '서보 2 허브 체결', bolt_id=M10, group='crank2')
fasten_tapping(P2, AT(S2, LY(2)), UP, '서보 2 축 고정', group='crank2')
flat('frame-s7-pcb', '힘 나누는 막대 (소7 68mm PCB)', C0, G0['b'], (0, 0), 2, 90, exp=(0, 66, 20), group='bar', note='서보 팔 끝에서 자유롭게 기울어 두 손가락에 힘을 나눔')
joint('힘 나누는 막대 가운데', C0, 0, (0, 0), 2, 'bar')
panel(P2, 'frame-m6-pcb', '고정 막대 받침 (중6 PCB)', AT((-80, 20), FL + 50), FR, UP, exp=(20, 20, 20), note='실험에서 고정 막대의 한끝을 거는 자리')
for x in (15.0, 25.0):
    add_spacer(P2, (x, FL, 55), UP, 25, '고정 막대 기둥', nut_face=(x, LEG - (1.6 if x > 20 else 0), 55), exp=(10, 6, 12)); add_spacer(P2, (x, FL + 25, 55), UP, 25, '고정 막대 기둥', exp=(14, 12, 16))
    fasten_bolt(P2, (x, FL + 51.6, 55), UP, 1.6, '고정 막대 받침 체결', nut=False)
for s, k, sd in ((-1.0, 'L', '왼'), (1.0, 'R', '오른')):
    e, a, l = side(s, G_OPEN, G0['b']); q, r, g = (0.0, PV * s), -s * a, f'f{k}'
    flat('frame-option-pcb', f'손가락 축 받침 {sd} (옵션 PCB)', (0, 0), 0, (-5, 60 * s), 0, 90, exp=(16 * s, 16, 0))
    panel(P2, 'frame-s3-pcb', f'손가락 축 받침 {sd} 높임 띠 (소3 PCB)', AT((-10, 55 * s), LY(-1)), RT, UP, exp=(16 * s, 10, 0))
    for v in (45, 55):
        x, z = v * s, UZ + 10
        add_spacer(P2, (x, FL, z), UP, 25, f'손가락 기둥 {sd}', nut_face=(x, LEG, z), exp=(8 * s, 4, 0)); add_spacer(P2, (x, FL + 25, z), UP, 20, f'손가락 기둥 {sd}', exp=(12 * s, 8, 0))
        fasten_bolt(P2, (x, LY(1), z), UP, 3.2, f'손가락 축 받침 {sd} 체결', nut=False)
    flat('frame-s5-pcb', f'이음 막대 {sd} (소7 48mm PCB)', e, l, (20, 0), 1, exp=(10 * s, 40, 6), group=f'l{k}')
    flat('frame-s8-pcb', f'{sd} 손가락 (소7 78mm PCB)', q, r, (35, 0), 1, exp=(30 * s, 34, -20), group=g)
    flat('frame-option-pcb', f'{sd} 손가락 손잡이 (옵션 PCB)', q, r, (15, -5 * s), 2, 90, exp=(30 * s, 48, -20), group=g, note='이음 막대가 이 끝을 당김')
    for u in (10, 20): fasten_bolt(P2, AT(on(q, r, (u, 0)), LY(3)), UP, 3.2, f'{sd} 손가락 손잡이 체결', group=g)
    W = lambda u, v, y=0.0: AT(on(q, r, (u, v * s)), y); inn = tuple(b_ - a_ for a_, b_ in zip(W(0, 0), W(0, -1))); out = tuple(-c for c in inn); ln = tuple(b_ - a_ for a_, b_ in zip(W(0, 0), W(1, 0)))
    for u in (40, 50): corner(P2, f'손끝 판 {sd}', W(u, -4, LY(2)), out, UP, [N], [F], exp=(40 * s, 44, -40), group=g)
    panel(P2, 'frame-option-pcb', f'손끝 판 {sd} (옵션 PCB)', W(55, -4, LY(2) + 9), ln, inn, exp=(18 * s, 44, -40), group=g, note='물건에 닿는 넓은 면')
    joint(f'{sd} 손가락 축', q, 0, (0, 0), 1, g); joint(f'{sd} 손잡이', q, r, (10, -20 * s), 2, g); joint(f'{sd} 이음 막대', e, 0, (0, 0), 2, 'bar')
_n = len(P)
flat('frame-s5-pcb', '고정 막대 (소7 48mm PCB)', (-55, 20), G_OPEN, (10, 0), 3, exp=(24, 60, 30), group='lock', note='실험: 서보 팔과 나란히 달아 힘 나누는 막대를 못 기울게 함')
joint('고정 막대 뒤 끝', (-55, 20), 0, (0, 0), 3, 'lock'); joint('고정 막대 앞 끝', (-55, 20), G_OPEN, (30, 0), 3, 'lock')
for _p in P[_n:]: _p['added'] = True

# ═══════════════════════════════════════════════════════════════════════
# ── 03 엄지 (서보 1)
# ═══════════════════════════════════════════════════════════════════════
P3 = '03'
TX = lambda n: HX - 1.6 * (n - 1)                      # 엄지 n층 판의 오른쪽 면
TH = lambda p, x: (x, S1Y - p[1], S1Z - p[0])          # 엄지 좌표 (앞 u, 아래 v) → 세계 좌표
def upr(pid, name, q, a, c, n, turn=0.0, **kw):
    r = (a + turn) * DEG; panel(P3, pid, name, TH(on(q, a, c), TX(n)), (0.0, -math.sin(r), -math.cos(r)), LT, **kw)
K, A2, AC = thumb(0.0)
add(P3, 'servo-digital', '엄지 서보 OUT1 (서보모터)', (HX + 28.5, S1Y, S1Z + 10), (33, 20, 40), BLACK, 'servo', '축이 왼쪽을 봄',
    origin=(HX + 45, S1Y, S1Z + 10), shaft=(HX + 4.8, S1Y, S1Z), up=LT, xdir=BK, exp=(10, 0, -40), h='귀 구멍 4곳을 서보 기둥에 볼트 3×6')
for z in (S1Z - 15, S1Z + 35):
    for y in (S1Y - 5, S1Y + 5):
        add_spacer(P3, (XW, y, z), LT, 25, '서보 1 기둥', nut_face=(XW + 1.6, y, z), exp=(16, 0, -20)); fasten_bolt(P3, (HX + 21.0, y, z), LT, 2.4, '서보 1 귀 체결', nut=False)
add(P3, 'wheel-guide-30-servo', '서보 1 허브 (휠가이드 서보)', (HX + 4, S1Y, S1Z), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=(HX, S1Y, S1Z), xdir=FR, up=RT, exp=(-10, 0, -40), group='crank1', h='서보 출력축에 끼움')
upr('frame-s8-pcb', '엄지 첫째 마디 (소7 78mm PCB)', (0, 0), 0, (25, 0), 1, exp=(-30, 0, -50), group='crank1', note='서보 팔이 그대로 첫째 마디')
for s in (-10, 10): fasten_bolt(P3, TH((s, 0), TX(2)), LT, 4.0, '서보 1 허브 체결', bolt_id=M10, group='crank1')
fasten_tapping(P3, TH((0, 0), TX(2)), LT, '서보 1 축 고정', group='crank1')
upr('frame-m6-pcb', '엇갈린 막대 받침 (중6 PCB)', (0, 0), 0, (-15, 35), 0, exp=(-6, -14, -20), note='엄지에서 움직이지 않는 끝')
for u in (-40, -15):
    _, y, z = TH((u, 30), 0)
    add_spacer(P3, (XW, y, z), LT, 25, '엄지 받침 기둥', nut_face=(XW + 1.6, y, z), exp=(10, -10, -10)); add_spacer(P3, (XW - 25, y, z), LT, 20, '엄지 받침 기둥', exp=(4, -10, -14))
    panel(P3, 'frame-s3-pcb', '엇갈린 막대 받침 높임 띠 (소3 PCB)', (XW - 45, y, z), UP, LT, exp=(-2, -12, -17))
    fasten_bolt(P3, (TX(1), y, z), LT, 3.2, '엇갈린 막대 받침 체결', nut=False)
upr('frame-s7-pcb', '엇갈린 막대 (소7 68mm PCB)', (10, 30), AC, (30, 0), -1, exp=(10, -16, -50), group='c1', note='첫째 마디의 굽힘을 끝마디로 넘김')
upr('frame-m6-pcb', '엄지 끝마디 (중6 PCB)', K, A2, (5, -5), 0, exp=(-20, 0, -80), group='ph2')
for v in (-10, 0):
    w = lambda u, x=0.0: TH(on(K, A2, (u, v)), x)
    corner(P3, '엄지 손끝 판', w(34, TX(0)), tuple(a_ - b_ for a_, b_ in zip(w(0), w(1))), RT, [N], [F], exp=(0, 0, -92), group='ph2')
panel(P3, 'frame-option-pcb', '엄지 손끝 판 (옵션 PCB)', TH(on(K, A2, (34, -5)), TX(0) + 9), RT, FR, exp=(0, 0, -106), group='ph2', note='물건 위를 누르는 넓은 면')
hook(P3, '엄지 마디 (후크 S35)', TH(K, TX(2)), LT, 'ph2'); hook(P3, '엇갈린 막대 뒤 끝 (후크 S35)', TH((10, 30), TX(1)), LT, 'c1'); hook(P3, '엇갈린 막대 앞 끝 (후크 S35)', TH(on(K, A2, (-20, -10)), TX(1)), LT, 'ph2')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 문 모양 기둥 · 지붕
# ═══════════════════════════════════════════════════════════════════════
P4 = '04'
for sx, sd in SIDES:
    O, I, w = (sx, 0.0, 0.0), (-sx, 0.0, 0.0), 59 * sx
    panel(P4, 'frame-main-pcb', f'기둥 {sd} (메인 PCB 8×12)', (w, FL + 59, 40), UP, O, exp=(40 * sx, 0, 0))
    panel(P4, 'frame-m-pcb', f'기둥 {sd} 위 (중프레임 4×8 PCB)', (w, FL + 139, 40), BK, O, exp=(40 * sx, 20, 0))
    for z in (20.0, 50.0):
        panel(P4, 'frame-option-pcb', f'기둥 {sd} 이음 판 (옵션 PCB)', (w, FL + 119, z), UP, I, exp=(24 * sx, 10, 0))
        for y in (104, 124):
            for q in (-5, 5): fasten_bolt(P4, (w + 1.6 * sx, FL + y, z + q), O, 3.2, f'기둥 {sd} 이음 체결')
    panel(P4, 'frame-m16-pcb', f'기둥 앞 띠 {sd} (중16 PCB)', (50 * sx, FL + 79, 1), UP, FR, exp=(20 * sx, 0, -40))
    for y in (24, 64, 94, 144): corner(P4, f'기둥 앞 {sd}', (w, FL + y, 1), BK, I, [N], [F], exp=(12 * sx, 0, -10))
    for z in (15.0, 35.0, 55.0, 65.0): corner(P4, f'기둥 밑 {sd}', (w, FL, z), I, UP, [F], [N], exp=(12 * sx, -8, 0))
    for z in (35.0, 75.0): corner(P4, f'지붕 {sd}', (w, RF, z), I, DN, [F], [N], exp=(12 * sx, 26, 0))
    for y in (74, 104, 124): corner(P4, f'기둥 뒤 {sd}', (w, FL + y, 79), FR, I, [N], [F], exp=(12 * sx, 0, 14))
    panel(P4, 'battle-s', f'기둥 간판 {sd} (배틀무기 S)', (w + 6.6 * sx, FL + 66.5, 40), BK if sx < 0 else FR, O, WHITE, exp=(70 * sx, 0, 0))
    for y in (94, 34):
        for z in (25.0, 55.0): add_spacer(P4, (w + 1.6 * sx, FL + y, z), O, 5, f'기둥 간판 받침 {sd}', nut_face=(w, FL + y, z), exp=(50 * sx, 0, 0)); fasten_bolt(P4, (w + 8.2 * sx, FL + y, z), O, 1.6, f'기둥 간판 {sd} 체결', nut=False)
panel(P4, 'frame-main-pcb', '지붕 (메인 PCB 8×12)', (0, RF, 40), RT, UP, exp=(0, 40, 0))
panel(P4, 'frame-main-pcb', '엄지 서보 벽 (메인 PCB 8×12)', (XW + 1.6, S1Y - 30, 20), BK, LT, exp=(24, 0, -20), note='지붕과 뒤판에 매달려 앞으로 나감')
for z in (25.0, 55.0, 65.0): corner(P4, '엄지 서보 벽 위', (XW + 1.6, RF, z), RT, DN, [N], [F], exp=(16, 30, 0))
panel(P4, 'frame-main-pcb', '뒤판 (메인 PCB 8×12)', (0, S1Y - 30, 79), RT, BK, exp=(0, 0, 40), note='두 기둥과 서보 벽을 뒤에서 붙잡음')
for y in (84, 114, 134): corner(P4, '엄지 서보 벽 뒤', (XW + 1.6, FL + y, 79), FR, RT, [F], [N], exp=(16, 0, 20))

# ═══════════════════════════════════════════════════════════════════════
# ── 05 받침대 · 연습용 물건
# ═══════════════════════════════════════════════════════════════════════
P5 = '05'
ST = FL + 39.6
panel(P5, 'frame-main-pcb', '받침대 판 (메인 PCB 8×12)', (0, ST - 1.6, -80), RT, UP, exp=(0, 20, -20))
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    panel(P5, 'frame-m-pcb', f'받침대 옆판 {sd} (중프레임 4×8 PCB)', (59 * sx, FL + 19, -80), BK, O, exp=(26 * sx, 0, -20))
    for z in (-105.0, -65.0): corner(P5, f'받침대 옆판 밑 {sd}', (59 * sx, FL, z), I, UP, [F], [N], exp=(8 * sx, -6, -20)); corner(P5, f'받침대 옆판 위 {sd}', (59 * sx, ST - 1.6, z), I, DN, [F], [N], exp=(8 * sx, 10, -20))
panel(P5, 'battle-g', '받침대 앞 띠 (배틀무기 G)', (0, FL + 19, -119), RT, FR, WHITE, exp=(0, 0, -46))
for x in (-35.0, 35.0): corner(P5, '받침대 앞 띠', (x, FL, -119), BK, UP, [N], [F], exp=(0, 0, -34))
OZ, RY = UZ - OBJ_U, ST + 10                           # 물건 가운데 z · 아래 원판의 밑면
disc(P5, 'wheel-guide-40-yellow', '물건 아래 원판 (휠가이드 40 노랑)', (0, RY, OZ), UP, RT, YELLOW, (0, 40, -30), group='obj')
panel(P5, 'frame-s5-pcb', '물건 튀어나온 띠 (소7 48mm PCB)', (-10, RY + 3.0, OZ), RT, UP, exp=(-20, 50, -30), group='obj', note='왼쪽으로 14 튀어나와 울퉁불퉁한 물건이 됨')
disc(P5, 'wheel-guide-40-yellow', '물건 위 원판 (휠가이드 40 노랑)', (0, RY + 14.6, OZ), UP, RT, YELLOW, (0, 74, -30), group='obj')
for x, z in ((-10, 0), (10, 0), (0, -10), (0, 10)): add_spacer(P5, (x, RY, OZ + z), DN, 10, '물건 다리', nut_face=None if x else (x, RY + 3.0, OZ + z), exp=(0, 30, -30), group='obj')
for x in (-10, 10): add_spacer(P5, (x, RY + 14.6, OZ), DN, 10, '물건 가운데 기둥', nut_face=(x, RY + 17.6, OZ), exp=(0, 62, -30), group='obj')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 전기
# ═══════════════════════════════════════════════════════════════════════
P6 = '06'
for x, z in ((-35.0, 115.0), (-35.0, 65.0), (35.0, 65.0)):
    add_spacer(P6, (x, FL, z), UP, 10, 'CPU 받침', nut_face=(x, LEG - (1.6 if z < 79 else 0), z), exp=(0, 8, 20)); fasten_bolt(P6, (x, FL + 11.6, z), UP, 1.6, 'CPU 체결', nut=False)
add(P6, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, FL + 16.75, 92.5), (81, 13.5, 61), WHITE, note='뒤쪽 바닥',
    origin=(2.5, FL + 10, 92.5), xdir=RT, up=UP, exp=(0, 20, 50), h='받침 3개에 볼트 3×6')
add(P6, 'bt-module', '블루투스 (블루투스 모듈)', (5, FL + 9.75, -84), (48, 9.5, 28), BLUE, note='받침대 밑',
    origin=(5, FL + 5, -84), xdir=RT, up=UP, exp=(0, 12, -40), use='조종: 스마트폰 블루투스로 물건 크기 고르기 · 잡기 · 놓기', h='서포트 5 위에 볼트 3×6')
for x in (-5.0, 15.0): add_spacer(P6, (x, FL, -95), UP, 5, '블루투스 받침', nut_face=(x, LEG, -95), exp=(0, 6, -30)); fasten_bolt(P6, (x, FL + 6.6, -95), UP, 1.6, '블루투스 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
# 실험 부품: 고정 막대와 후크 2개 (부품 수에는 넣지 않음)
EXP = [p for p in P if p.pop('added', False)]; P[:] = [p for p in P if not any(p is q for q in EXP)]
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['servo-digital'] == 2 and not any(k.startswith('sensor') for k in bom), '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10,
    'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5,
    'frame-option-pcb': 2.2, 'frame-s3-pcb': 0.7, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0,
    'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (115 + CG_Z, 115 - CG_Z, 55 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바깥 발)
G_FREE, G_FIX = closed(False), closed(True)       # 물건에 닿아 멈추는 서보 2 각: 자유로울 때 · 막대를 고정했을 때
K_FREE, K_FIX = grip(G_FREE, STOP), grip(G_FIX, STOP, True)
def gap(k): a = k['R'] * DEG; return PV * math.cos(a) - OBJ_U * math.sin(a) - PAD - OBJ_R      # 오른 손끝 판과 물건 사이
def pad_low(t):
    k, a, _ = thumb(t); return S1Y - max(on(k, a, (u, v))[1] for u in (34.0, 35.6) for v in (-14.0, 4.0))
OBJ_TOP, T_HOLD = RY + 17.6 + 4.6, 0.0             # 물건 맨 위(너트 끝) · 엄지가 닿는 서보 1 각
while pad_low(T_HOLD) > OBJ_TOP: T_HOLD += .05
SIZE = [(2 * r, next(d / 10 for d in range(100, 600) if grip(d / 10)['L'] >= touch(OBJ_U, 0, r))) for r in (30, 25, 20, 15)]
def push(kg=3.0):
    """서보 2가 kg·cm를 낼 때 손끝 판 가운데가 미는 힘 (kg, 한 손가락, 마찰 뺌)"""
    a, b = grip(G_FREE - .5), grip(G_FREE + .5); return kg * 10 * DEG / (2 * OBJ_U * (b['L'] - a['L']) * DEG)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 3장 받침)', None)),
    ('01', ('받침 (메인 PCB 3장 · 배터리 2)', P1)),
    ('02', ('옆 손가락 두 개 (서보 1 · 힘 나누는 막대)', P2)),
    ('03', ('엄지 (서보 1)', P3)),
    ('04', ('문 모양 기둥 · 지붕', P4)),
    ('05', ('받침대 · 연습용 물건', P5)),
    ('06', ('전기', P6)),
    ('07', ('힘 나누기 · 막대를 고정하는 실험', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '엄지 서보 (Digital)', 'servo-digital', f'0° (들어 올림) ~ {T_MAX:.0f}°. 물건에 닿는 각 {T_HOLD:.0f}°'),
    ('OUT2', '옆 손가락 서보 (Digital)', 'servo-digital', f'{G_OPEN:.0f}° (벌림) ~ {G_MAX:.0f}°. 연습용 물건에 두 손가락이 닿는 각 {G_FREE:.0f}°'),
    ('UART', '블루투스 모듈', 'bt-module', '받침대 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 밑 뒤쪽'),
]

CHANGES = [
    ('서보 2 축과 손가락 축', '서보 (x −5, z 30), 손가락 축 ±40', f'서보 (x {S2[1]:.0f}, z {UZ - S2[0]:.0f}), 손가락 축 ±{PV:.0f}. 받침판의 구멍 줄에 맞춤. 막대 길이는 그대로'),
    ('옆 손가락 서보 범위', '6 ~ 58°', f'{G_OPEN:.0f} ~ {G_MAX:.0f}°'),
    ('손끝 판', '손가락 막대 옆에 손잡이 판', '옆 손가락과 엄지 끝에 옵션 PCB를 세워 달아 물건을 넓게 누름'),
    ('엄지 서보 축', 'y 150, z −15', f'y {S1Y:.1f}, z {S1Z:.0f}. 물건에 닿는 각 {T_HOLD:.0f}°'),
    ('물건 크기와 서보 각', '60: 46° · 50: 49° · 40: 52° · 30: 56°', ' · '.join(f'{r_:.0f}: {d:.0f}°' for r_, d in SIZE)),
    ('연습용 물건', '약 10 튀어나옴, L자 2개', f'{BUMP - OBJ_R:.0f} 튀어나옴, 소7 48mm PCB 띠'),
    ('고정했을 때 남는 틈', '약 10 mm', f'{gap(K_FIX):.0f} mm. 자유로우면 막대가 {K_FREE["b"]:.0f}° 기울어 틈 0'),
    ('고정 막대 받침', '서보 2 축에서 오른쪽 30 (x 25, z 30)', f'같은 자리 관계 (x 20, z {UZ + 55:.0f}). 실험에서는 서보를 {G_LOCK:.0f}°까지만 돌림'),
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
    ('5.2 관절', f"후크 {bom['s-hook-35']}개 (실험에서 2개 더). 하나에 판 2장씩", bom['s-hook-35'] == 10),
    ('7.1 센서', '0개', True),
    ('10.7 움직임', '엄지와 옆 손가락을 짝지은 자세, 물건을 잡는 길, 고정 막대를 단 길: check-overlap --sweep', True),
    ('두 손가락이 함께 닿음', f'막대가 {K_FREE["b"]:.0f}° 기울어 왼쪽 {K_FREE["L"]:.0f}° · 오른쪽 {K_FREE["R"]:.0f}°에서 둘 다 닿음', abs(gap(K_FREE)) < .5),
    ('막대를 고정하면', f'왼쪽만 닿고 오른쪽에 {gap(K_FIX):.0f} mm 틈', gap(K_FIX) > 8),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('10.8 · 10.9', '3D에 전선 없음. 연습용 물건은 실제 부품으로 조립한 것', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'세 손가락 집게 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '옆 손가락 두 개와 엄지로 물건을 감싸 잡음 · 서보 2개 · 센서 없음',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '힘 나누기 · 막대를 고정하는 실험', f'옆 손가락 서보 {G_OPEN:.0f} ~ {G_MAX:.0f}° · 엄지 서보 0 ~ {T_MAX:.0f}°')
    S = 1.35
    def mk(X, Y):
        def line(p, q, col, w): sv.add(f'<line x1="{X(p):.1f}" y1="{Y(p):.1f}" x2="{X(q):.1f}" y2="{Y(q):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        def dot(p): sv.add(f'<circle cx="{X(p):.1f}" cy="{Y(p):.1f}" r="2.8" fill="#ffffff" stroke="#1d2230" stroke-width="1.2"/>')
        return line, dot
    def view(cx, gy, k, lock, cap, obj=True):
        X, Y = (lambda p: cx + p[1] * S), (lambda p: gy - (p[0] + 70) * S); line, dot = mk(X, Y); dots = [S2]
        if obj:
            line((OBJ_U, -30), (OBJ_U, 10), '#b98a00', 11); sv.add(f'<circle cx="{X((0, 0)):.1f}" cy="{Y((OBJ_U, 0)):.1f}" r="{OBJ_R * S:.1f}" fill="#ffe08a" stroke="#b98a00" stroke-width="1.5"/>')
        c = on(S2, k['d'], (ARM, 0))
        for s, a in ((-1, k['L']), (1, k['R'])):
            e = on(c, k['b'], (0, HALF * s)); p = (0.0, PV * s); q = on(p, -s * a, (10, -20 * s))
            line(e, q, '#e0a800', 7); line(p, on(p, -s * a, (74, 0)), '#2f6fd6', 9); line(on(p, -s * a, (15, 0)), on(p, -s * a, (15, -20 * s)), '#2f6fd6', 8); line(on(p, -s * a, (38, -5 * s)), on(p, -s * a, (72, -5 * s)), '#1d2230', 3); dots += [e, q, p]
        line(on(c, k['b'], (0, -30)), on(c, k['b'], (0, 30)), '#8a4fc7', 8); line(S2, c, '#d9542b', 8); dots.append(c)
        if lock: e = on(c, 0, (0, 30)); line((-55, 20), e, '#d9322b', 6); dots += [(-55, 20), e]
        for p in dots: dot(p)
        sv.text(cx, gy + 22, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 위에서 본 옆 손가락 (위쪽 = 앞). 주황 = 서보 팔, 보라 = 힘 나누는 막대, 노랑 = 이음 막대, 파랑 = 손가락', 12, '#1d2230', 700)
    view(150, 350, grip(G_OPEN), False, f'벌림 (서보 {G_OPEN:.0f}°)'); view(400, 350, K_FREE, False, f'자유로우면 둘 다 닿음 ({G_FREE:.0f}°)'); view(650, 350, K_FIX, True, f'고정하면 오른쪽에 {gap(K_FIX):.0f} mm 틈')
    sv.text(40, 410, '② 옆에서 본 엄지 (오른쪽 = 앞). 주황 = 첫째 마디, 빨강 = 끝마디, 초록 = 엇갈린 막대', 12, '#1d2230', 700)
    for i, (t, cap) in enumerate(((0.0, '들어 올림 0°'), (T_HOLD, f'물건에 닿음 {T_HOLD:.0f}°'), (T_MAX, f'끝까지 {T_MAX:.0f}°'))):
        cx, gy = 100 + 250 * i, 500; X, Y = (lambda p: cx + p[0] * S), (lambda p: gy + p[1] * S); line, dot = mk(X, Y)
        k, a, c = thumb(t); q = on(k, a, (-20, -10)); o = OBJ_U + UZ * 0 + (S1Z - UZ)      # 엄지 축에서 물건 가운데까지
        if i < 2:
            for w_ in (-10, 10): line((o + w_, S1Y - OBJ_TOP + 1), (o + w_, S1Y - OBJ_TOP + 8), '#8b93a5', 6)
            for dy in (2, 12): line((o - OBJ_R, S1Y - OBJ_TOP + 6 + dy), (o + OBJ_R, S1Y - OBJ_TOP + 6 + dy), '#e0b100', 4)
        line((10, 30), q, '#2fae67', 6); line((0, 0), k, '#d9542b', 9); line(q, k, '#d9322b', 8); line(k, on(k, a, (32, -5)), '#d9322b', 9); line(on(k, a, (35, -14)), on(k, a, (35, 4)), '#1d2230', 4)
        for p in ((0, 0), (10, 30), q, k): dot(p)
        sv.text(cx + 50, 645, cap, 11.5, '#1d2230', 700, 'middle')
    x, y = 40, 690
    sv.text(x, y, '③ 물건 크기와 옆 손가락 서보 각 (가운데에 놓인 둥근 물건)', 12, '#1d2230', 700); y += 22
    for r_, d in SIZE: sv.text(x + 10, y, f'지름 {r_:.0f} mm: {d:.0f}°', 10.5); y += 20
    x, y = 850, 110
    for head, lines in (
        ('④ 힘은 어떻게 나뉠까', ('보라 막대는 서보 팔 끝에서 자유롭게 기운다', '한 손가락이 먼저 닿으면 막대가 기울어 다른 손가락이 더 간다', '두 손가락이 다 닿으면 서보 힘이 반씩 나뉜다', f'서보가 3 kg·cm를 낼 때 손끝 힘은 하나에 {push():.1f} kg (마찰 뺀 값)')),
        ('⑤ 실험: 막대를 고정하면 울퉁불퉁한 물건을 잡을까?', ('고정 막대를 서보 팔과 나란히 후크 2개로 단다', '그러면 보라 막대가 기울지 못한다', f'튀어나온 쪽만 닿고 다른 손가락에 {gap(K_FIX):.0f} mm 틈이 남는다', '물건이 가운데로 밀리지 않게 엄지로 먼저 누른다')),
        ('⑥ 꼭 지킬 것', ('엄지가 먼저 가볍게 누르고, 그다음 옆 손가락을 오므린다', '닿은 뒤에는 서보를 3도 넘게 더 돌리지 않는다', '물건이 없을 때 엄지는 옆 손가락을 벌린 채 끝까지 내린다', '첫 각도(도면의 자세)에 맞춘 채 서보 허브를 끼운다')),
        ('⑦ 넘어짐', (f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '힘과 무게는 셈한 값이라 실물에서 다시 확인한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/three-finger-gripper/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/three_finger_gripper_blueprint.py` · 검사: `node tools/check-rules.mjs three-finger-gripper` · `node tools/check-overlap.mjs three-finger-gripper --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('두 메커니즘의 막대 길이와 층, 힘 나누는 막대를 자유롭게 두거나 고정하는 실험은 설계와 같습니다. 옆 손가락 축과 서보의 자리는 받침 구멍에 맞춰 5 mm씩 옮겼습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 엄지 (OUT1) | 0 ~ {T_MAX:.0f}° · 물건에 닿는 각 {T_HOLD:.0f}° |')
    a(f'| 옆 손가락 (OUT2) | {G_OPEN:.0f}° (벌림) ~ {G_MAX:.0f}° · 물건에 닿는 각 {G_FREE:.0f}° (고정하면 {G_FIX:.0f}°에서 한쪽만) |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 연습용 물건을 받침대에 둔 값입니다.')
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
    # 옆 손가락 좌표 = 두 손가락 축의 가운데에서 [앞으로 u, 오른쪽 v], 엄지 좌표 = 서보 1 축에서 [앞으로 u, 아래로 v]
    'grip': {'z': UZ, 'servo': list(S2), 'pivot': PV, 'arm': ARM, 'half': HALF, 'link': LINK, 'ear': [10, 20], 'pad': PAD, 'open': G_OPEN, 'max': G_MAX, 'lockMax': G_LOCK, 'lock': [-55, 20], 'reach': OBJ_U},
    'thumb': {'axis': [round(S1Y, 2), S1Z], 'len': 60, 'ground': [10, 30], 'link': 50, 'tail': [-20, -10], 'max': T_MAX, 'hold': round(T_HOLD, 1)},
    'object': {'at': [0, round(ST, 2), OZ], 'r': OBJ_R, 'bump': BUMP, 'stop': [round(v, 3) for v in STOP], 'free': round(G_FREE, 1), 'fixed': round(G_FIX, 1), 'gap': round(gap(K_FIX), 1)},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-s5-pcb'], ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-option-pcb'], ['s-hook-35', 'frame-m6-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'three-finger-gripper'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'three-finger-gripper', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 세 손가락 집게 조립 데이터 — tools/three_finger_gripper_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('// 실험 모드에서 더 다는 고정 막대\nexport const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'세 손가락 집게 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 자유 {G_FREE:.1f} {K_FREE} · 고정 {G_FIX:.1f} {K_FIX} 틈 {gap(K_FIX):.1f} · 엄지 {T_HOLD:.1f} · 크기 {SIZE} · 힘 {push():.2f}')
