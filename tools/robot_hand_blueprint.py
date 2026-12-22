# 로봇 손 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/robot-hand/1단계_구조설계.md
#   배우는 것 = 적은 모터로 많은 모양 만들기: 서보 2개를 짝지어 가위바위보 (중학교 3학년). 서보 2개, 접촉 센서 1개(시작 단추)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/robot_hand_blueprint.py → robot-hand/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/robot-hand/assembly.js
#        검사: node tools/check-rules.mjs robot-hand · node tools/check-overlap.mjs robot-hand --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'robot-hand')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-s': '배틀무기 S',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m16-pcb': '프레임 중16 [PCB]',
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

ROBOT_NAME = '로봇 손'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'frame-s5-pcb': (48, 8), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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

# ── 기준 치수 (세계 좌표: X 오른쪽 = 엄지 쪽, Y 위, 앞(손바닥 쪽) = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
LEG = 25.0                  # 받침 판 아랫면
FL = LEG + 1.6              # 26.6 받침 윗면
# 손 좌표: u = 손가락이 뻗는 쪽, v = 손바닥이 보는 앞쪽. 원점 = 손가락 뿌리 축. 손 전체를 뒤로 30° 젖힘
LEAN = 30.0
CU, SU = math.cos(LEAN * DEG), math.sin(LEAN * DEG)
U, V = (0.0, CU, SU), (0.0, SU, -CU)
MU, MV = tuple(-c for c in U), tuple(-c for c in V)
PF = 15.6                   # 손바닥 판 앞면 v (뒷면 14 = 손가락 고정 판의 앞 가장자리)
OY = FL + 1.6 + 164 * CU - PF * SU         # 162.4 뿌리 축 높이: 손바닥 판 아래 끝(u −164)이 받침 위 띠에 닿음
OZ = -71.0 + 82 + PF * CU                  # 24.5 뿌리 축 z: 앞 꺾쇠 볼트가 받침 구멍 z −75 · −85에 옴
def W(x, u, v): return (x, OY + u * CU + v * SU, OZ + u * SU - v * CU)
def D(a): c, s = math.cos(a * DEG), math.sin(a * DEG); return tuple(c * U[i] + s * V[i] for i in range(3))
XF = {'I': 59.0, 'M': 32.4, 'R': -4.2, 'P': -30.8}       # 검지 · 중지 · 약지 · 새끼 고정 판(층 0)의 왼쪽 면. 층은 오른쪽으로 1.6씩
FN = {'I': '검지', 'M': '중지', 'R': '약지', 'P': '새끼'}
S_MIN, S_MAX, S_MID = 206.0, 262.0, 234.0    # 서보 각: 폄 · 쥠 · 절반
def meet(a, ra, b, rb, side):
    dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy)
    k = (ra * ra - rb * rb + d * d) / (2 * d); h = math.sqrt(max(0.0, ra * ra - k * k))
    return (a[0] + (k * dx - side * h * dy) / d, a[1] + (k * dy + side * h * dx) / d)
def ang(a, b): return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
def on(q, a, p): c, s = math.cos(a * DEG), math.sin(a * DEG); return (q[0] + c * p[0] - s * p[1], q[1] + s * p[0] + c * p[1])
SV, TAX, EAR = (25.0, -25.0), (-70.0, 0.0), math.hypot(10, 10)        # 서보 축 · 엄지 축 · 마디 귀의 길이
def pose(d):
    """서보가 d°일 때 묶음마다 (기준 점, 각°)"""
    c = on(SV, d, (30, 0)); t = meet((0, 0), 30, c, 40, S1); a = ang(t, (0, 0))
    k = on((0, 0), a, (40, 0)); e = meet((0, 10), 40, k, EAR, S2); b = ang(k, e) + 135
    k2 = on(k, b, (40, 0)); g = on((0, 0), a, (40, 10)); f = meet(g, 40, k2, EAR, S3); h = ang(k2, f) + 135
    ct = on(SV, d, (40, 0)); l = meet(TAX, 30, ct, 90, S4)
    w = lambda x: (x + 180) % 360 - 180
    return {'crank': (SV, d), 'rod': (c, ang(c, t)), 'ph1': ((0.0, 0.0), w(a)), 'c1': ((0.0, 10.0), ang((0, 10), e)), 'ph2': (k, w(b)), 'c2': (g, ang(g, f)), 'ph3': (k2, h % 360),
            'trod': (ct, ang(ct, l)), 'lev': (TAX, ang(TAX, l) % 360)}
def _branch():
    global S1, S2, S3, S4
    want = {'ph1': 16.4, 'ph2': 43.0, 'ph3': 77.1, 'lev': 208.0}
    for S1, S2, S3, S4 in [(a, b, c, d) for a in (1, -1) for b in (1, -1) for c in (1, -1) for d in (1, -1)]:
        if all(abs((pose(206.0)[k][1] - v + 180) % 360 - 180) < 1.5 for k, v in want.items()): return
    raise SystemExit('자세 못 찾음')
_branch()
K0 = pose(S_MIN)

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
for sx, sd in SIDES:
    for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
        panel(P1, 'frame-mid-pcb', f'받침 이음 판 {tag} {sd} (중프레임 PCB)', (30 * sx, LEG, 40 * sz), BK, DN, exp=(0, -14, 0), note='메인 두 장을 밑에서 이음')
        for x, z in ((35, 15), (25, 25), (35, 55), (25, 65)): fasten_bolt(P1, (x * sx, FL, z * sz), UP, 3.2, f'받침 이음 {tag} {sd} 체결')
    for z in (-115.0, 25.0, 115.0): add_spacer(P1, (55 * sx, LEG, z), DN, 25, '발', nut_face=(55 * sx, FL, z), exp=(0, -24, 0))
    add(P1, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', (30 * sx, LEG - 14.4, -50), (58, 18.8, 79.6), BLACK, note='받침 밑 앞쪽. 뒤로 젖힌 손과 균형을 맞춤',
        origin=(30 * sx, LEG - 5, -50), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (15.0 * sx, 45.0 * sx):
        for z in (-85.0, -15.0):
            add_spacer(P1, (x, LEG, z), DN, 5, '배터리 기둥', nut_face=(x, FL, z), exp=(0, -14, 0)); fasten_bolt(P1, (x, LEG - 7.5, z), DN, 2.5, f'배터리 {sd} 귀 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 02 · 03 손가락 네 개 (서보 하나가 두 개씩)
# ═══════════════════════════════════════════════════════════════════════
P2, P3 = '02', '03'
KN = {'A': '검지 묶음', 'B': '약지 묶음'}
class Pair:
    """손가락 두 개와 서보 하나. d = 서보에 이어진 손가락(검지 · 약지), f = 함께 움직이는 손가락(중지 · 새끼)"""
    def __init__(s, key, sheet, d, f): s.key, s.sheet, s.d, s.f = key, sheet, d, f
    def x(s, n, f=None): return XF[f or s.d] + 1.6 * n              # 층 n 판의 왼쪽 면
    def g(s, b): return None if b == 'ground' else s.key + '_' + b
    def flat(s, pid, name, b, c, n, f=None, turn=0.0, note=''):
        q, a = ((0.0, 0.0), 0.0) if b == 'ground' else K0[b]
        return panel(s.sheet, pid, name, W(s.x(n, f), *on(q, a, c)), D(a + turn), RT, exp=pl((0, 0, 0), (RT, n * 7), (V, 0 if b == 'ground' else 24)), group=s.g(b), note=note)
    def bolt(s, name, b, p, lo, hi, f=None, nut=True):
        q, a = ((0.0, 0.0), 0.0) if b == 'ground' else K0[b]; t = (hi - lo + 1) * 1.6
        fasten_bolt(s.sheet, W(s.x(hi + 1, f), *on(q, a, p)), RT, t, name, nut=nut, bolt_id=M10 if t > 4 else None, group=s.g(b))
    def joint(s, name, b, p, lo, f=None, head='up'):
        q, a = ((0.0, 0.0), 0.0) if b == 'ground' else K0[b]
        hook(s.sheet, f'{name} (후크 S35)', W(s.x(lo + 2 if head == 'up' else lo, f), *on(q, a, p)), RT if head == 'up' else LT, s.g(b))
    def post(s, name, b, p, x, n, nut, bolt=None):
        q, a = ((0.0, 0.0), 0.0) if b == 'ground' else K0[b]
        add_spacer(s.sheet, W(x, *on(q, a, p)), RT, n, name, nut_face=W(x - nut, *on(q, a, p)), exp=(12, 0, 0), group=s.g(b))
        if bolt: fasten_bolt(s.sheet, W(x + n + bolt, *on(q, a, p)), RT, bolt, f'{name} 체결', nut=False, bolt_id=M10 if bolt > 4 else None, group=s.g(b))
    def finger(s, f):
        n, dr = FN[f], f == s.d
        if f == 'I': s.flat('frame-m16-pcb', f'{n} 고정 판 (중16 PCB)', 'ground', (-75, 5), 0, f, note='손가락 뿌리에서 받침까지 내려가 팔뚝의 뼈대가 됨')
        else: s.flat('frame-mid-pcb', f'{n} 고정 판 (중프레임 PCB)', 'ground', (-35, 5), 0, f, note='손가락 뿌리 축과 엇갈린 막대를 붙잡음')
        for l in (-1, -2): s.flat('frame-s3-pcb', f'{n} 고정 판 맞춤 띠 (소3 PCB)', 'ground', (-20, 10), l, f)
        s.flat('frame-s4-pcb', f'{n} 고정 판 끝 띠 (소4 PCB)', 'ground', (-15, 10), -3, f, note='끝 구멍에 엇갈린 막대가 걸림')
        for u in ((-10, -30) if dr else (-30,)): s.bolt(f'{n} 고정 띠 체결', 'ground', (u, 10), -3, 0, f)
        if dr: s.flat('frame-s8-pcb', f'{n} 첫 마디 (소7 78mm PCB)', 'ph1', (5, 0), 1, f, note='뒤로 뻗은 꼬리를 서보 막대가 밂')
        else: s.flat('frame-s5-pcb', f'{n} 첫 마디 (소7 48mm PCB)', 'ph1', (20, 0), 1, f)
        for l in (2, 3): s.flat('frame-s3-pcb', f'{n} 첫 마디 맞춤 띠 (소3 PCB)', 'ph1', (20, 0), l, f)
        s.flat('frame-option-pcb', f'{n} 첫 마디 바깥 판 (옵션 PCB)', 'ph1', (35, 5), 4, f, note='이웃 손가락과 서포트로 이어 한 몸이 됨')
        s.flat('frame-s5-pcb', f'{n} 둘째 마디 (소7 48mm PCB)', 'ph2', (20, 0), 0, f)
        for l in (-1, -2): s.flat('frame-s3-pcb', f'{n} 둘째 마디 맞춤 띠 (소3 PCB)', 'ph2', (20, 0), l, f)
        s.flat('frame-option-pcb', f'{n} 둘째 마디 바깥 판 (옵션 PCB)', 'ph2', (5, -5), -3, f)
        s.flat('frame-s4-pcb', f'{n} 끝마디 (소4 PCB)', 'ph3', (15, 0), 1, f)
        for l in (2, 3): s.flat('frame-s3-pcb', f'{n} 끝마디 맞춤 띠 (소3 PCB)', 'ph3', (20, 0), l, f)
        s.flat('frame-option-pcb', f'{n} 끝마디 바깥 판 (옵션 PCB)', 'ph3', (5, -5), 4, f)
        s.flat('frame-s5-pcb', f'{n} 엇갈린 막대 안쪽 (소7 48mm PCB)', 'c1', (20, 0), -4, f, note='첫 마디가 굽으면 둘째 마디를 더 굽힘')
        s.flat('frame-s5-pcb', f'{n} 엇갈린 막대 바깥쪽 (소7 48mm PCB)', 'c2', (20, 0), 5, f, note='둘째 마디가 굽으면 끝마디를 더 굽힘')
        for u in (20, 30): s.bolt(f'{n} 첫 마디 체결', 'ph1', (u, 0), 1, 4, f)
        for u in (10, 20): s.bolt(f'{n} 둘째 마디 체결', 'ph2', (u, 0), -3, 0, f); s.bolt(f'{n} 끝마디 체결', 'ph3', (u, 0), 1, 4, f)
        s.joint(f'{n} 뿌리 축', 'ground', (0, 0), 0, f); s.joint(f'{n} 첫째 관절', 'ph1', (40, 0), 0, f); s.joint(f'{n} 둘째 관절', 'ph2', (40, 0), 0, f)
        s.joint(f'{n} 안쪽 막대 뿌리', 'ground', (0, 10), -4, f); s.joint(f'{n} 안쪽 막대 끝', 'c1', (40, 0), -4, f)
        s.joint(f'{n} 바깥 막대 뿌리', 'ph1', (40, 10), 4, f); s.joint(f'{n} 바깥 막대 끝', 'c2', (40, 0), 4, f, 'down')
    def drive(s, arm, arm_name, arm_c, out):
        hx = s.x(1); wx = hx - 50.0; n = KN[s.key]                    # 허브 면 · 서보 벽의 왼쪽 면
        panel(s.sheet, 'frame-half-pcb', f'{n} 서보 벽 (반판 PCB 6×8)', W(wx, 15, -15), V, RT, exp=(-14, 0, 0), note='서보를 손등 쪽에 세워 붙잡음')
        for u in (-10, -20): s.post(f'{n} 서보 벽 기둥', 'ground', (u, 10), wx + 1.6, 15, 1.6, 6.4)
        for u in (-10, 40):
            for v in (-20, -30):
                add_spacer(s.sheet, W(wx + 1.6, u, v), RT, 25, f'{n} 서보 기둥', nut_face=W(wx, u, v), exp=(-8, 0, 0)); fasten_bolt(s.sheet, W(hx - 21.0, u, v), RT, 2.4, f'{n} 서보 귀 체결', nut=False)
        c = W(hx - 28.5, 15, -25)
        add(s.sheet, 'servo-digital', f'{n} 서보 {out} (서보모터)', c, (33, 40, 28), BLACK, 'servo', '축이 엄지 쪽을 봄',
            origin=W(hx - 45, 15, -25), shaft=W(hx - 4.8, *SV), up=RT, xdir=MU, exp=pl((0, 0, 0), (V, -40)), h='귀 구멍 4곳을 서보 기둥에 볼트 3×6')
        add(s.sheet, 'wheel-guide-30-servo', f'{n} 서보 허브 (휠가이드 서보)', W(hx - 4, *SV), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0, origin=W(hx, *SV), xdir=D(S_MIN), up=LT, exp=(10, 0, 0), group=s.g('crank'), h='서보 출력축에 끼움')
        s.flat(arm, f'{n} 서보 팔 ({arm_name})', 'crank', arm_c, 1, note='구멍 30에 첫 마디를 미는 막대' + (', 구멍 40에 엄지 막대' if s.key == 'B' else ''))
        for q in (-10, 10): fasten_bolt(s.sheet, W(s.x(2), *on(SV, S_MIN, (q, 0))), RT, 4.0, f'{n} 서보 허브 체결', bolt_id=M10, group=s.g('crank'))
        fasten_tapping(s.sheet, W(s.x(2), *SV), RT, f'{n} 서보 축 고정', group=s.g('crank'))
        s.flat('frame-s5-pcb', f'{n} 미는 막대 (소7 48mm PCB)', 'rod', (20, 0), 2)
        s.joint(f'{n} 서보 팔 끝', 'crank', (30, 0), 1); s.joint(f'{n} 첫 마디 꼬리', 'ph1', (-30, 0), 1)
        for u in (20, 30): s.post(f'{n} 이음 기둥', 'ph1', (u, 10), s.x(5, s.f), 25, 1.6, 1.6)
        for v in (10, 0): s.post(f'{n} 고정 판 기둥', 'ground', (-40, v), s.x(1, s.f), 25, 1.6, 1.6)
PA, PB = Pair('A', P2, 'I', 'M'), Pair('B', P3, 'R', 'P')
for f in 'IM': PA.finger(f)
PA.drive('frame-s5-pcb', '소7 48mm PCB', (10, 0), 'OUT1')
for f in 'RP': PB.finger(f)
PB.drive('frame-s7-pcb', '소7 68mm PCB', (20, 0), 'OUT2')
for v in (10, 0):
    add_spacer(P3, W(PB.x(1), -50, v), RT, 35, '두 묶음 기둥', nut_face=W(PB.x(0), -50, v), exp=(16, 0, 0)); fasten_bolt(P3, W(PA.x(1, 'M'), -50, v), RT, 1.6, '두 묶음 기둥 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 엄지 (서보 2가 약지 · 새끼와 함께 접음)
# ═══════════════════════════════════════════════════════════════════════
P4 = '04'
PB.sheet = P4
PB.flat('frame-s12-pcb', '엄지 막대 (소12 PCB)', 'trod', (35, 0), 0, note='서보 팔 구멍 40과 엄지 레버를 이음. 구멍 사이 90')
PB.flat('frame-option-pcb', '엄지 레버 (옵션 PCB)', 'lev', (15, 5), 1)
PB.joint('엄지 막대 뿌리', 'crank', (40, 0), 0); PB.joint('엄지 막대 끝', 'trod', (90, 0), 0); PB.joint('엄지 레버 축', 'ground', TAX, 0)
LV = lambda x, p: W(x, *on(TAX, K0['lev'][1], p)); LD = K0['lev'][1]; TX2 = PA.x(1); TX3 = TX2 + 16.6
panel(P4, 'frame-option-pcb', '엄지 축 맞춤 판 (옵션 PCB)', LV(PB.x(2), (15, 5)), D(LD), RT, exp=(6, 0, 0), group='B_lev')
for p in ((20, 0), (10, 10)):           # 서포트는 수나사가 오른쪽. 왼쪽 끝은 볼트 머리만 두어 엄지 막대가 지나갈 틈을 남김
    fasten_bolt(P4, LV(PB.x(1), p), LT, 3.2, '엄지 축 기둥 체결', nut=False, group='B_lev')
    for x, n in ((PB.x(3), 30), (PB.x(3) + 30, 30), (TX2 + 1.6, 15)): add_spacer(P4, LV(x + n, p), LT, n, '엄지 축 기둥' if n > 20 else '엄지 기둥', nut_face=LV(TX3 + 1.6, p) if n < 20 else None, exp=(20 if n > 20 else 40, 0, 0), group='B_lev', note='검지와 중지 아래로 지나감' if n > 20 else '')
panel(P4, 'frame-option-pcb', '엄지 뿌리 (옵션 PCB)', LV(TX2, (15, 5)), D(LD), RT, exp=(34, 0, 0), group='B_lev', note='끝 구멍이 엄지 축. 레버와 한 몸으로 돎')
hook(P4, '엄지 축 (후크 S35)', LV(TX2 + 1.6, (0, 0)), RT, 'B_lev')
TD, TN = D(LD + 180), D(LD - 90)            # 엄지가 뻗는 쪽 · 손바닥 쪽
panel(P4, 'frame-mid-pcb', '엄지 옆판 (중프레임 PCB)', LV(TX3, (-15, 5)), TD, RT, exp=(46, 0, 0), group='B_lev')
for r in (-30, -40): corner(P4, '엄지 판', LV(TX3 + 1.6, (r, -4)), RT, tuple(-c for c in TN), [F], [N, F], exp=pl((50, 0, 0), (TN, 10)), group='B_lev')
panel(P4, 'frame-m6-pcb', '엄지 (중6 PCB)', LV(TX3 + 1.6 + 9, (-45, -4)), TD, TN, exp=pl((50, 0, 0), (TN, 30)), group='B_lev', note='펴면 옆으로 서고, 쥐면 앞으로 접힘')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 손바닥 · 팔뚝
# ═══════════════════════════════════════════════════════════════════════
P5 = '05'
LX = -60.6                  # 왼쪽 팔뚝 뼈대의 왼쪽 면
for uc, tag in ((-45.0, '위'), (-125.0, '아래')):
    panel(P5, 'frame-main-pcb', f'손바닥 {tag} (메인 PCB 8×12)', W(0, uc, 14), RT, V, exp=pl((0, 0, 0), (V, 40 if uc > -90 else 30)), note='손가락 고정 판의 앞 가장자리에 닿음')
for sx, sd in SIDES:
    panel(P5, 'frame-mid-pcb', f'손바닥 이음 판 {sd} (중프레임 PCB)', W(30 * sx, -85, PF), U, V, exp=pl((0, 0, 0), (V, 54)), note='위아래 판을 이음')
    for x, u in ((25 if sx > 0 else -35, -70), (25 if sx > 0 else -35, -60), (35 * sx, -100), (25 * sx, -110)): fasten_bolt(P5, W(x, u, PF + 1.6), V, 3.2, f'손바닥 이음 {sd} 체결')
panel(P5, 'frame-m16-pcb', '새끼 쪽 뼈대 (중16 PCB)', W(LX, -75, 5), U, RT, exp=(-30, 0, 0), note='손바닥 판의 왼쪽 가장자리를 세움')
panel(P5, 'frame-s3-pcb', '새끼 쪽 뼈대 맞춤 띠 (소3 PCB)', W(LX + 1.6, -10, 0), U, RT, exp=(-24, 0, 0))
for u in (0, -10): add_spacer(P5, W(LX + 3.2, u, 0), RT, 5, '뼈대 기둥', nut_face=W(LX, u, 0), exp=(-18, 0, 0)); fasten_bolt(P5, W(LX + 9.8, u, 0), RT, 1.6, '뼈대 기둥 체결', nut=False)
for u in (-50, -100, -140): corner(P5, '검지 뼈대', W(XF['I'], u, 14), LT, MV, [F], [F], exp=pl((-10, 0, 0), (V, 20)))
for u in (-60, -100, -140): corner(P5, '새끼 쪽 뼈대', W(LX + 1.6, u, 14), RT, MV, [F], [F], exp=pl((10, 0, 0), (V, 20)))
for u in (-50, -70): corner(P5, '새끼 고정 판', W(PB.x(1, 'P'), u, 14), RT, MV, [F], [F], exp=pl((10, 0, 0), (V, 20)))
def bent(name, fold, bd, up, d2, base_t, wall_t, base_out):
    """120° L자 (탭 구멍이라 너트 없음). bd = 바닥 다리 쪽, d2 = 꺾인 다리 쪽, 나머지는 볼트 머리가 앉는 쪽"""
    bracket(P5, 'l-frame-120-2x2', f'{name} (120도 L자)', fold, bd, up, exp=pl((0, 0, 0), (bd, 16), (up, 8)))
    for s in (4.0, 14.0):
        fasten_bolt(P5, pl(fold, (bd, s), (up, -base_t)), tuple(-c for c in up), base_t, f'{name} 바닥 체결', nut=False)
        fasten_bolt(P5, pl(fold, (d2, s), (base_out, wall_t)), base_out, wall_t, f'{name} 벽 체결', nut=False)
for x in (-55.0, -5.0, 5.0, 55.0):
    panel(P5, 'frame-s3-pcb', '앞 꺾쇠 받침 띠 (소3 PCB)', (x, FL, -85), BK, UP, exp=(0, 10, -10), note='손바닥 판 아래 끝을 1.6 띄움')
    bent('손바닥 앞 꺾쇠', W(x, -164, PF), FR, UP, U, 3.2, 1.6, MV)
DK = W(0, -126, 12.4)[1]    # 59.5 덮개 아랫면
panel(P5, 'frame-mid-pcb', '덮개 꺾쇠 맞춤 판 (중프레임 PCB)', W(0, -135, 14), RT, MV, exp=pl((0, 0, 0), (V, 14)), note='덮개 구멍을 받침 구멍 줄에 맞춤')
for x in (-35.0, -15.0, 15.0, 35.0): bent('덮개 꺾쇠', W(x, -126, 12.4), BK, DN, MU, 1.6, 3.2, V)
panel(P5, 'frame-main-pcb', '손목 덮개 (메인 PCB 8×12)', (0, DK, -10), RT, UP, exp=(0, 26, 30), note='손바닥 판을 뒤에서 버팀. 엄지 막대가 이 위로 지나감')
for sx, sd in SIDES:
    for n in (0, 1): panel(P5, 'frame-s4-pcb', f'덮개 기둥 맞춤 띠 {sd} (소4 PCB)', (55 * sx, FL + 1.6 * n, 0), BK, UP, exp=(10 * sx, 6 + 5 * n, 10))
    for z in (-15.0, 15.0):
        add_spacer(P5, (55 * sx, FL + 3.2, z), UP, 30, f'덮개 기둥 {sd}', nut_face=(55 * sx, LEG, z), exp=(8 * sx, 14, 16)); fasten_bolt(P5, (55 * sx, DK + 1.6, z), UP, 1.6, f'덮개 기둥 {sd} 체결', nut=False)
panel(P5, 'battle-s', '손바닥 무늬 (배틀무기 S)', W(0, -62.5, PF + 5), RT, V, WHITE, exp=pl((0, 0, 0), (V, 80)), note='손바닥 가운데')
for x in (-15.0, 15.0):
    for u in (-30, -90): add_spacer(P5, W(x, u, PF), V, 5, '무늬 기둥', nut_face=W(x, u, 14), exp=pl((0, 0, 0), (V, 66))); fasten_bolt(P5, W(x, u, PF + 6.6), V, 1.6, '손바닥 무늬 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 전기 · 시작 단추
# ═══════════════════════════════════════════════════════════════════════
P6 = '06'
for x, z in ((-35.0, 115.0), (-35.0, 65.0), (35.0, 65.0)):
    add_spacer(P6, (x, FL, z), UP, 10, 'CPU 받침', nut_face=(x, LEG - (1.6 if z < 79 else 0), z), exp=(0, 8, 20)); fasten_bolt(P6, (x, FL + 11.6, z), UP, 1.6, 'CPU 체결', nut=False)
add(P6, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, FL + 16.75, 92.5), (81, 13.5, 61), WHITE, note='뒤쪽 바닥',
    origin=(2.5, FL + 10, 92.5), xdir=RT, up=UP, exp=(0, 20, 50), h='받침 3개에 볼트 3×6')
add(P6, 'bt-module', '블루투스 (블루투스 모듈)', (5, FL + 9.75, 16), (48, 9.5, 28), BLUE, note='손목 덮개 밑',
    origin=(5, FL + 5, 16), xdir=RT, up=UP, exp=(0, 12, 40), use='조종: 스마트폰 블루투스로 손 모양 고르기 · 가위바위보', h='서포트 5 위에 볼트 3×6')
for x in (-5.0, 15.0): add_spacer(P6, (x, FL, 5), UP, 5, '블루투스 받침', nut_face=(x, LEG, 5), exp=(0, 6, 30)); fasten_bolt(P6, (x, FL + 6.6, 5), UP, 1.6, '블루투스 체결', nut=False)
add(P6, 'sensor-touch', '시작 단추 (접촉 센서 보드)', (0, FL + 9.5, -104), (48, 9, 28), GREEN, note='앞쪽 가운데',
    origin=(0, FL + 5, -104), xdir=RT, up=UP, exp=(0, 20, -40), use='시작 단추: 누르면 가위바위보를 시작', h='기둥 위에 볼트 3×6')
for x in (-15.0, 15.0): add_spacer(P6, (x, FL, -115), UP, 5, '단추 기둥', nut_face=(x, LEG, -115), exp=(0, 8, -30)); fasten_bolt(P6, (x, FL + 6.6, -115), UP, 1.6, '단추 체결', nut=False)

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
    'battery-case-4aa': 125, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35,
    'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0,
    'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'servo-digital': 44, 'wheel-80-buggy-set': 45,
    'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (115 + CG_Z, 115 - CG_Z, 55 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바깥 발)
KM, KC = pose(S_MID), pose(S_MAX)       # 절반 · 쥔 자세
THUMB = (KC['lev'][1] - K0['lev'][1]) % 360
TIP = [on(k['ph3'][0], k['ph3'][1], (34, 0)) for k in (K0, KM, KC)]

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 5장 · 접촉 센서 1)', None)),
    ('01', ('받침 (메인 PCB 3장 · 배터리 2)', P1)),
    ('02', ('검지 · 중지 (서보 1)', P2)),
    ('03', ('약지 · 새끼 (서보 2)', P3)),
    ('04', ('엄지 (서보 2에 이어짐)', P4)),
    ('05', ('손바닥 · 팔뚝 · 손목 덮개', P5)),
    ('06', ('전기 · 시작 단추', P6)),
    ('07', ('손가락 링크 · 손 모양 만들기', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '검지 · 중지 서보 (Digital)', 'servo-digital', f'{S_MIN:.0f}° (폄) ~ {S_MAX:.0f}° (쥠)'),
    ('OUT2', '약지 · 새끼 · 엄지 서보 (Digital)', 'servo-digital', f'{S_MIN:.0f}° (폄) ~ {S_MAX:.0f}° (쥠)'),
    ('IN1', '접촉 센서', 'sensor-touch', '시작 단추. 누르면 가위바위보를 시작'),
    ('UART', '블루투스 모듈', 'bt-module', '손목 덮개 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 밑 앞쪽'),
]

CHANGES = [
    ('손가락 자리', '새끼 −55 · 약지 −30 · 중지 5 · 검지 30', '새끼 −30.8 · 약지 −4.2 · 중지 32.4 · 검지 59.0. 묶음 안 26.6, 묶음 사이 36.6. 서포트와 판 두께에 맞춤'),
    ('서보 범위', '206 ~ 265°, 절반 235°', f'{S_MIN:.0f} ~ {S_MAX:.0f}°, 절반 {S_MID:.0f}°. 더 쥐면 엄지 축 기둥이 중지 고정 판에 닿음'),
    ('엄지 축', '손목 앞을 가로지르는 중16 PCB', '서포트 기둥 두 줄. 검지 · 중지 고정 판 아래로 지나감. 엄지 레버는 약지 고정 판의 오른쪽(층 1)'),
    ('엄지', '120° L자로 바깥으로 벌림', f'손바닥과 나란한 넓은 판. 펴면 옆에 서고 쥐면 앞으로 {THUMB:.0f}° 접힘'),
    ('뿌리 축', 'y 165, z 20', f'y {OY:.1f}, z {OZ:.1f}'),
    ('손바닥', '옆판 4장과 손등 덮개', '메인 PCB 두 장을 이어 받침까지 내림. 양옆 중16 PCB가 뼈대. 손등은 비워 서보와 막대가 보임'),
    ('받침 상자', '손목 상자', '손목 덮개 한 장이 손바닥 판을 뒤에서 버팀. CPU는 뒤쪽 받침 위'),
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
    ('5.2 관절', f"후크 {bom['s-hook-35']}개. 하나에 판 2장씩", bom['s-hook-35'] == 36),
    ('7.1 센서', '접촉 1개: 시작 단추', bom['sensor-touch'] == 1),
    ('10.7 움직임', '두 서보의 모든 짝: check-overlap --sweep', True),
    ('손가락', f'서보가 {S_MAX - S_MIN:.0f}° 도는 동안 끝마디가 {KC["ph3"][1] - K0["ph3"][1]:.0f}° 굽음', KC['ph3'][1] - K0['ph3'][1] > 130),
    ('엄지', f'같은 서보가 엄지를 {THUMB:.0f}° 접음', 70 < THUMB < 90),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('10.8 · 10.9', '3D에 전선 없음. 설명용 물체 없음', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'로봇 손 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    '서보 2개로 다섯 손가락을 두 묶음으로 굽혀 가위바위보 · 접촉 센서 1개 (시작 단추)',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '손가락 링크 · 손 모양 만들기', f'두 서보 모두 {S_MIN:.0f}° (폄) ~ {S_MAX:.0f}° (쥠)')
    S = 1.05
    def view(cx, gy, k, cap):
        w = lambda p: W(0, *p); X, Y = (lambda p: cx - (w(p)[2] - 20) * S), (lambda p: gy - w(p)[1] * S)
        def line(p, q, col, wd): sv.add(f'<line x1="{X(p):.1f}" y1="{Y(p):.1f}" x2="{X(q):.1f}" y2="{Y(q):.1f}" stroke="{col}" stroke-width="{wd}" stroke-linecap="round"/>')
        P_ = lambda b, u, v=0: on(*k[b], (u, v))
        line((-160, 15), (-6, 15), '#5b6474', 5); line((-70, 0), (0, 0), '#aeb6c4', 5)
        for a, b, col, wd in ((P_('lev', 0), P_('lev', 30), '#8a4fc7', 7), (P_('lev', 0), P_('lev', -74), '#8a4fc7', 10), (P_('trod', 0), P_('trod', 90), '#c9a0ee', 5), (P_('crank', 0), P_('crank', 40), '#d9542b', 9), (P_('rod', 0), P_('rod', 40), '#e0a800', 6),
                              (P_('ph1', -30), P_('ph1', 40), '#2f6fd6', 9), (P_('ph2', 0), P_('ph2', 40), '#2f6fd6', 9), (P_('ph3', 0), P_('ph3', 34), '#2f6fd6', 9), (P_('c1', 0), P_('c1', 40), '#2fae67', 5), (P_('c2', 0), P_('c2', 40), '#2fae67', 5)): line(a, b, col, wd)
        for p in (SV, P_('crank', 30), P_('crank', 40), P_('lev', 0), P_('lev', 30), P_('ph1', 0), P_('ph1', -30), P_('ph2', 0), P_('ph3', 0), P_('c1', 0), P_('c1', 40), P_('c2', 0), P_('c2', 40)): sv.add(f'<circle cx="{X(p):.1f}" cy="{Y(p):.1f}" r="2.6" fill="#ffffff" stroke="#1d2230" stroke-width="1.2"/>')
        sv.text(cx, gy + 18, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 옆에서 본 손가락과 엄지 (오른쪽 = 앞). 주황 = 서보 팔, 노랑 = 미는 막대, 파랑 = 세 마디, 초록 = 엇갈린 막대, 보라 = 엄지', 12, '#1d2230', 700)
    for i, (k, cap) in enumerate(((K0, f'폄 {S_MIN:.0f}°'), (KM, f'절반 {S_MID:.0f}°'), (KC, f'쥠 {S_MAX:.0f}°'))): view(150 + 250 * i, 400, k, cap)
    x, y = 40, 450
    sv.text(x, y, '② 서보 각과 마디 각 (손바닥에서 앞으로 굽은 정도)', 12, '#1d2230', 700); y += 24
    cols = (0, 130, 250, 370, 490)
    for q, s_ in zip(cols, ('서보', '첫 마디', '둘째 마디', '끝마디', '엄지가 접힌 각')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for d in (206, 220, 234, 248, 262):
        k = pose(d); y += 20
        for q, s_ in zip(cols, (f'{d}°', f'{k["ph1"][1]:.0f}°', f'{k["ph2"][1]:.0f}°', f'{k["ph3"][1]:.0f}°', f'{(k["lev"][1] - K0["lev"][1]) % 360:.0f}°')): sv.text(x + q, y, s_, 10.5)
    y = 620
    sv.text(x, y, '③ 손 모양 (손바닥 쪽에서 본 그림). 주황 = 서보 1, 보라 = 서보 2', 12, '#1d2230', 700)
    for i, (nm, a, b) in enumerate((('바위', 0, 0), ('가위', 1, 0), ('보', 1, 1), ('네 번째 모양', 0, 1))):
        cx, gy = 130 + 190 * i, 800
        sv.add(f'<rect x="{cx - 48}" y="{gy - 40}" width="96" height="90" fill="#3a4150"/>')
        for j, (fx, on_, ln) in enumerate(((38, a, 80), (13, a, 86), (-13, b, 80), (-38, b, 68))):          # 손바닥 쪽에서 보면 엄지 쪽이 왼쪽
            h = ln if on_ else 24; sv.add(f'<rect x="{cx - fx - 9}" y="{gy - 40 - h}" width="18" height="{h}" fill="{"#d9542b" if j < 2 else "#8a4fc7"}"/>')
        x2, y2 = (cx - 88, gy - 34) if b else (cx - 58, gy + 4)
        sv.add(f'<line x1="{cx - 54}" y1="{gy + 26}" x2="{x2}" y2="{y2}" stroke="#8a4fc7" stroke-width="16"/>'); sv.text(cx, gy + 72, nm, 11.5, '#1d2230', 700, 'middle')
    x, y = 850, 110
    for head, lines in (
        ('④ 왜 세 마디가 함께 굽을까', ('초록 막대는 마디와 X자로 엇갈려 있다', '앞 마디가 굽으면 막대가 다음 마디를 더 많이 당긴다', f'서보는 {S_MAX - S_MIN:.0f}°만 돌지만 끝마디는 {KC["ph3"][1] - K0["ph3"][1]:.0f}° 굽는다')),
        ('⑤ 실험: 서보 2개로 손 모양을 몇 가지 만들까?', ('서보마다 폄 · 쥠 두 자리: 2 × 2 = 4가지', '서보마다 폄 · 절반 · 쥠 세 자리: 3 × 3 = 9가지', '모양 수는 더하지 않고 곱해서 늘어난다', '검지만 펴기는 못 만든다. 중지와 한 묶음이기 때문이다')),
        ('⑥ 가위바위보', ('단추를 누르면 바위에서 작게 두 번 흔든다', '가위 · 바위 · 보 가운데 하나를 아무렇게나 고른다', '3초 뒤에 바위로 돌아온다')),
        ('⑦ 꼭 지킬 것', (f'서보는 {S_MIN:.0f} ~ {S_MAX:.0f}° 안에서만 돌린다', '물건을 쥐는 손이 아니다. 손가락을 억지로 막지 않는다', f'첫 각도({S_MIN:.0f}°)에 맞춘 채 서보 허브를 끼운다', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음 (셈한 값)')),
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
    a('1단계 설계서(`/mnt/project-files/robot-hand/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/robot_hand_blueprint.py` · 검사: `node tools/check-rules.mjs robot-hand` · `node tools/check-overlap.mjs robot-hand --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('손가락과 엄지의 막대 길이, 서보 범위, 손을 젖힌 각, 두 묶음으로 나누는 방법은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 두 서보 | {S_MIN:.0f}° (폄) ~ {S_MAX:.0f}° (쥠) · 절반 {S_MID:.0f}° |')
    a(f'| 엄지 | {THUMB:.0f}° 접힘 |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 손을 편 값입니다.')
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
    # 손 좌표 = 손가락 뿌리 축에서 [손가락이 뻗는 쪽 u, 손바닥 앞쪽 v]. root = 뿌리 축의 [y, z], lean = 뒤로 젖힌 각, side = 링크가 꺾이는 쪽
    'hand': {'root': [round(OY, 3), round(OZ, 3)], 'lean': LEAN, 'servo': list(SV), 'open': S_MIN, 'half': S_MID, 'close': S_MAX, 'thumb': list(TAX), 'side': [S1, S2, S3, S4]},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['support-spacer', 'sensor-touch'], ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-s4-pcb'], ['s-hook-35', 'frame-s5-pcb'], ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-s12-pcb'], ['s-hook-35', 'frame-option-pcb'], ['s-hook-35', 'frame-mid-pcb'], ['s-hook-35', 'frame-m16-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'robot-hand'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'robot-hand', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 로봇 손 조립 데이터 — tools/robot_hand_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'로봇 손 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 엄지 {THUMB:.0f} · 끝 {TIP}')
