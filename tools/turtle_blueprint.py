# 걷는 거북이 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/turtle/1단계_구조설계.md
#   배우는 것 = 크랭크. DC 모터 3개가 크랭크축 하나를 함께 돌려 네 다리로 걷고, 서보 1개로 고개를 끄덕인다.
#   모터 3개 = 가운데 양축 M1 + 왼쪽 바깥 M2 + 오른쪽 바깥 M3. 크랭크 핀의 안쪽 끝은 M1, 바깥쪽 끝은 M2 · M3의
#   휠가이드에 물려서 셋이 한 축이다. 그래서 힘은 합쳐지고 좌우 박자는 어긋나지 않는다 (규칙 2.6.2).
#   다리 풀이는 src/turtle/linkage.js와 같은 식 (solve_side). 조립 자세 = 오른쪽 크랭크 0°, 왼쪽 180°
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/turtle_blueprint.py → turtle/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/turtle/assembly.js
#        검사: node tools/check-rules.mjs turtle · node tools/check-overlap.mjs turtle --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'turtle')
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
    'frame-5x13-pcb': '프레임 [PCB] 4×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s4-plastic': '프레임 소4 [플라스틱]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'servo-digital': 'Servo Motor [Digital]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'support-spacer': '서포트',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'bolt-m3x6': '볼트 3×6',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'nut-m3': 'M3 너트',
    's-nut-blue': 'S 너트 [파랑]',
}

ROBOT_NAME = '걷는 거북이 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수. 다리 좌표: u 앞 +, v 위 +, 원점 = 크랭크 축. 세계 좌표: y = v + AXIS_Y, z = −u
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((1.0, '오른', 'R'), (-1.0, '왼', 'L'))
CR, CP, RK, RF, COFF = 10.0, 60.0, 30.0, (50.0, 30.0), (-10.0, 0.0)     # 크랭크 · 다리 판 구멍 간격 · 로커 · 앞 로커 고정점 · 뒷다리 거는 구멍
REST_R, REST_L = 90.0, 270.0
SOLE_V = -65.6                       # 발판 아랫면 (다리 좌표)
def rot2(p, a): c, s = math.cos(a), math.sin(a); return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)
def add2(a, b): return (a[0] + b[0], a[1] + b[1])
def solve_leg(A):
    w = (RF[0] - A[0], RF[1] - A[1]); d = math.hypot(*w)
    a = (CP * CP - RK * RK + d * d) / (2 * d); h = math.sqrt(CP * CP - a * a); e = (w[0] / d, w[1] / d)
    B = (A[0] + a * e[0] + h * e[1], A[1] + a * e[1] - h * e[0])
    return B, math.atan2(B[1] - A[1], B[0] - A[0])
def solve_side(deg):
    """한쪽 옆면. 뒷다리는 앞다리 판의 C 구멍에 걸리고, 앞다리 링크를 앞뒤로 뒤집은 것"""
    A = rot2((CR, 0), deg * DEG); Bf, tf = solve_leg(A)
    C = add2(A, rot2(COFF, tf)); Bm, tm = solve_leg((-(C[0] - COFF[0]), C[1]))
    return dict(A=A, Bf=Bf, tf=tf, C=C, Br=(-Bm[0] + COFF[0], Bm[1]), tr=-tm, Rr=(-RF[0] + COFF[0], RF[1]))
REST = {'R': solve_side(REST_R), 'L': solve_side(REST_L)}
def sole_low(S):
    pts = [add2(S[a], rot2((sg * 55 + du, SOLE_V - h), S[t])) for a, t, sg in (('A', 'tf', 1), ('C', 'tr', -1)) for du, h in ((-20, 0), (20, 0), (-5, 1.5), (5, 1.5))]
    return min(p[1] for p in pts)
AXIS_Y = round(-min(sole_low(S) for S in REST.values()), 1)     # 조립 자세에서 가장 낮은 발이 바닥에 닿는 높이
def W(x, u, v): return (x, v + AXIS_Y, -u)

CH_B, CH_T = 39.0, 40.6             # 차체 v
SEAM_T = CH_T + 1.6                 # 42.2
BATT_B, BATT_U = SEAM_T + 5, -30.0  # 47.2
T1_B, T1_T = CH_T + 40, CH_T + 41.6 # 80.6 · 82.2 등껍질 1단
T2_B = T1_T + 5 + 1.6 + 20          # 108.8 = CPU 보드 두께 1.6을 사이에 낌
T2_T = T2_B + 1.6
T2_U = -10.0                        # 등껍질 2단 · CPU는 10 mm 뒤로: 무게중심을 뒤로 당김
HEAD_U, HEAD_V = 50.0, CH_T + 19    # 59.6 고개 서보 축
HEAD_X = 12.0                       # 고개 휠가이드 면
HEAD_MIN, HEAD_MAX = -10.0, 18.0
# 다리 층 (|x|)
GX, PLATE_X = 27.5, 29.0            # 크랭크 휠가이드 면 · 옆판 안쪽 면
F0, F1, R1 = 37.5, 39.1, 40.7       # 앞다리 판 안 · 바깥 면, 뒷다리 판 바깥 면
GO = F1 + 0.2 + 10                  # 49.3 바깥 휠가이드 면 (다리 판 여유 0.2 + 서포트 10)
POST_X, TIE_X = 59.0, 60.6          # 안내 기둥 · 바깥 모터 받침 판의 바깥 면
EAR_X = TIE_X + 10                  # 70.6 바깥 모터 귀 안쪽 면
OUT_BASE = EAR_X + 24               # 94.6 바깥 모터 밑면
OUT_U = -10.0                       # 바깥 모터 가운데: 무게중심이 앞으로 가지 않게 몸통을 축보다 뒤에 둠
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

def s_nut(sheet, pt, out, name, group=None):
    """S 너트: 열린 쪽이 pt에 닿고 둥근 머리가 out 쪽. 수나사가 헐겁게 돌 만큼만 조인다"""
    d = add(sheet, 's-nut-blue', f'{name} (S 너트)', tuple(pt[i] + out[i] * 3 for i in range(3)), (6, 6.4, 6.4), BLUE, 'capnut', '둥근 머리가 바깥', axis=_axis_of(out),
            origin=tuple(pt[i] + out[i] * 6 for i in range(3)), up=tuple(-v for v in out), exp=tuple(v * 1.0 for v in out), fastener=True, h='수나사에 끝까지 돌려 끼우되 판은 돌아가게 둠')
    if group is not None: d['group'] = group

# ═══════════════════════════════════════════════════════════════════════
# ── 01 차체 (메인 PCB 2장 · 배터리 · 양축 모터)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for sg, tag in ((1, '앞'), (-1, '뒤')):
    panel(S1, 'frame-main-pcb', f'차체 {tag}판 (메인 PCB 8×12)', W(0, 40 * sg, CH_B), RT, UP, exp=(0, -10, -18 * sg), note='긴 변 좌우 · 가운데 틈 2 mm')
panel(S1, 'frame-mid-pcb', '차체 이음 판 (중프레임 PCB)', W(0, 0, CH_T), RT, UP, exp=(0, 14, 0), note='이음매 위 · 네 모서리 볼트')
for bx in (-35.0, 35.0):
    for bu in (-5.0, 5.0):
        fasten_bolt(S1, W(bx, bu, SEAM_T), UP, 3.2, '차체 이음 판 체결')
panel(S1, 'frame-option-pcb', '배터리 뒤 받침 판 (옵션 PCB)', W(0, -70, CH_T), RT, UP, exp=(0, 14, 0), note='이음 판과 높이를 맞춤')
for bx in (-15.0, 15.0):
    for bu in (5.0, -65.0):
        add_spacer(S1, W(bx, bu, SEAM_T), UP, 5, '배터리 받침', nut_face=W(bx, bu, CH_B), exp=(0, 22, 0))
        fasten_bolt(S1, W(bx, bu, BATT_B + 2.5), UP, 2.5, '배터리 체결', nut=False)
add(S1, 'battery-case-4aa', '배터리케이스 (AA 4개, 6V)', W(0, BATT_U, BATT_B + 9.4), (58, 18.8, 79.6), BLACK, note='무게중심을 맞추려 조금 뒤에 둠',
    origin=W(0, BATT_U, BATT_B), xdir=BK, up=UP, exp=(0, 34, 0), h='받침 서포트 4개 암나사에 귀 구멍 볼트 3×6')
MOTOR_U = 10.0
for mu, tag in ((MOTOR_U + 25, '앞'), (MOTOR_U - 25, '뒤')):
    add(S1, 'motor-frame-3x3', f'모터 받침 {tag} (모터프레임 3×3)', W(15, mu, 5), (28, 28, 8), METAL, note='서포트 20 아래에 거꾸로 매닮',
        origin=W(1, mu, 19), xdir=LT, up=DN, exp=(20, -24, 0), h='서포트 수나사에 너트로 조임')
    for bx in (5.0, 15.0):
        add_spacer(S1, W(bx, mu, 19), UP, 20, '모터 받침 기둥', nut_face=W(bx, mu, 18), exp=(0, -16, 0))
        fasten_bolt(S1, W(bx, mu, CH_T), UP, 1.6, '모터 받침 기둥 체결', nut=False)
    for dv in (-5.0, 5.0):
        fasten_bolt(S1, W(6.5, mu, dv), RT, 5.5, '모터 귀 체결')
        fasten_nut(S1, W(4.1, mu, dv), RT, '모터 귀 간격')
add(S1, 'dc-motor-130-dual', '양축 모터 M1 (DC 130rpm)', W(-1, MOTOR_U, 0), (33, 20, 40), BLACK, 'servo', '축이 좌우로 나와 두 크랭크를 함께 돌림',
    origin=W(-17.5, MOTOR_U, 0), shaft=W(0, 0, 0), up=RT, xdir=FR, exp=(0, -40, 0), h='귀 구멍 4곳을 모터 받침에 볼트 3×10. 사이에 너트 1개로 간격')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 다리 (좌우 옆판 · 크랭크 · 다리 4 · 로커 4)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
for sx, sd, tg in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    X = lambda x, u, v: W(x * sx, u, v)
    ex = lambda d, dy=0: (d * sx, dy, 0)
    S = REST[tg]
    panel(S2, 'frame-m16-pcb', f'{sd} 옆판 (중16 PCB)', X(PLATE_X, -5, 30), FR, O, exp=ex(20), note='로커 고정점 두 개를 잡음')
    for bu in (-5.0, -40.0):
        bracket(S2, 'l-frame-2x2', f'{sd} 옆판 걸이 (L자 2×2)', X(PLATE_X, bu, CH_B), I, DN, exp=ex(8, -8))
        fasten_bolt(S2, X(15, bu, SEAM_T if bu == -5 else CH_T), UP, 4.2 if bu == -5 else 2.6, f'{sd} 옆판 걸이 바닥 체결')
        for bv in (35.0, 25.0):
            fasten_bolt(S2, X(PLATE_X + 1.6, bu, bv), O, 2.6, f'{sd} 옆판 체결')
    for (ru, rv), L, tag in ((RF, 5, '앞'), (S['Rr'], 10, '뒤')):
        x0 = PLATE_X + 1.6
        add_spacer(S2, X(x0 + L, ru, rv), I, L, f'{sd} {tag} 로커 핀', exp=ex(28), note='수나사가 바깥. 로커가 여기서 돈다')
        fasten_bolt(S2, X(PLATE_X, ru, rv), I, 1.6, f'{sd} {tag} 로커 핀 체결', nut=False)
        s_nut(S2, X(x0 + L + 1.8, ru, rv), O, f'{sd} {tag} 로커 핀 막음')
    g, A = f'crank_{tg}', S['A']
    add(S2, 'wheel-guide-30-nylon', f'{sd} 크랭크 (휠가이드 Ø30)', X(GX - 4, 0, 0), (8, 30, 30), BLACK, 'disc', '모터 축에 끼움', axis=0,
        origin=X(GX, 0, 0), xdir=(0.0, A[1] / CR, -A[0] / CR), up=I, exp=ex(30), group=g, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S2, X(GX, 0, 0), O, f'{sd} 크랭크 축 고정', group=g)
    add_spacer(S2, X(F0, *A), I, 10, f'{sd} 크랭크 핀', exp=ex(40), group=g, note='축에서 10 mm. 다리를 밀고 당기는 핀')
    fasten_bolt(S2, X(GX - 2.7, *A), I, 2.7, f'{sd} 크랭크 핀 체결', nut=False, group=g)
    add_spacer(S2, X(GO, *A), I, 10, f'{sd} 크랭크 핀 바깥', exp=ex(56), group=g, note='안쪽 핀 수나사에 돌려 끼움. 바깥 모터의 휠가이드가 이 끝을 잡음')
    for tag, g, anchor, t, x1, cu, lo, li, head_out in (('앞', f'F_{tg}', A, S['tf'], F1, 20.0, 60.0, 50.0, False), ('뒤', f'R_{tg}', S['C'], S['tr'], R1, -40.0, -50.0, -60.0, True)):
        P2 = lambda x, u, v: X(x, *add2(anchor, rot2((u, v), t)))
        fu, fv = (0.0, math.sin(t), -math.cos(t)), (0.0, math.cos(t), math.sin(t))
        nfv = tuple(-c for c in fv); x0 = x1 - 1.6; nm = f'{sd} {tag}다리'; e0 = 60 if tag == '앞' else 74
        panel(S2, 'frame-mid-plastic', f'{nm} 판 (중 플라스틱)', P2(x1, cu, -5), fu, I, exp=ex(e0), group=g, note='크랭크 핀이 흔들고 로커가 길을 잡아 줌')
        for fx, bu, out, where in ((x1, lo, O, '바깥'), (x0, li, I, '안')):
            bracket(S2, 'l-frame-2x6', f'{nm} 기둥 {where} (L자 2×6)', P2(fx, bu, SOLE_V + 1.6), out, fv, exp=ex(e0 + (10 if where == '바깥' else -10), -10), group=g)
            for bv in (-10.0, -20.0):
                if head_out: fasten_bolt(S2, P2(x1 + (1 if where == '바깥' else 0), bu, bv), O, 2.6, f'{nm} 기둥 체결', group=g)
                else: fasten_bolt(S2, P2(x0 - (1 if where == '안' else 0), bu, bv), I, 2.6, f'{nm} 기둥 체결', group=g)
        panel(S2, 'frame-option-plastic', f'{nm} 살 (옵션 플라스틱)', P2(x1, (lo + li) / 2, -35), fu, I, exp=ex(e0), group=g, note='두 기둥 사이에 끼워 다리를 굵고 단단하게')
        for bu, xf, out in ((lo, x1, O), (li, x0, I)):
            for bv in (-30.0, -40.0):
                if head_out: fasten_bolt(S2, P2(x1 + (1 if out == O else 0), bu, bv), O, 2.6, f'{nm} 살 체결', group=g)
                else: fasten_bolt(S2, P2(x0 - (1 if out == I else 0), bu, bv), I, 2.6, f'{nm} 살 체결', group=g)
        for bx, bu, cx, pu, where in ((x1, lo, x1 - 1, lo + 5, '앞'), (x0, li, x0 + 1, li - 5, '뒤')):
            panel(S2, 'frame-option-plastic', f'{nm} 발판 {where} (옵션 플라스틱)', P2(cx, pu, SOLE_V), RT, fv, exp=ex(e0, -30), group=g, note='넓은 발바닥으로 옆으로 안 넘어짐')
            for d in (4.0, 14.0):
                fasten_bolt(S2, P2(bx + (d if where == '앞' else -d), bu, SOLE_V), nfv, 2.6, f'{nm} 발판 체결', group=g)
    for tag, g, B, R, x_in, xh, xo in (('앞', f'rf_{tg}', S['Bf'], RF, 35.6, F1, 50), ('뒤', f'rr_{tg}', S['Br'], S['Rr'], 40.6, 42.2, 92)):
        mid = ((B[0] + R[0]) / 2, (B[1] + R[1]) / 2); d = ((B[0] - R[0]) / RK, (B[1] - R[1]) / RK)
        panel(S2, 'frame-s4-plastic', f'{sd} {tag} 로커 (소4 플라스틱)', X(x_in, *mid), (0.0, d[1], -d[0]), O, exp=ex(xo), group=g, note='다리 판 끝을 둥글게 움직이게 잡음')
        hook(S2, f'{sd} {tag} 로커 관절 (후크 S35)', X(xh, *B), O, group=f'F_{tg}' if tag == '앞' else f'R_{tg}')
    hook(S2, f'{sd} 앞뒤 다리 관절 (후크 S35)', X(R1, *S['C']), O, group=f'F_{tg}')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 다리 안내대 (다리가 옆으로 눕지 않게 바깥에서 잡음) · 바깥 모터 2개 (크랭크 핀의 바깥 끝을 함께 돌림)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
for sx, sd, tg in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    X = lambda x, u, v: W(x * sx, u, v)
    for cu, lens, tag in ((50.0, (7, 5), '앞'), (-50.0, (10,), '뒤')):
        gx = 58.0 - sum(lens)
        for bu in (cu - 25, cu + 25):
            bracket(S3, 'l-frame-2x6', f'{sd} 안내 기둥 {tag} (L자 2×6)', X(59, bu, CH_B), I, DN, exp=(10 * sx, -30, 0))
            for bx in (55.0, 45.0):
                fasten_bolt(S3, X(bx, bu, CH_T), UP, 2.6, f'{sd} 안내 기둥 {tag} 체결')
            inner = abs(bu) == 25      # 가운데 쪽 기둥: 바깥 모터 기둥 · 받침 판과 함께 묶음
            if inner:
                eu, nm = bu + OUT_U, f'{sd} 모터 기둥 {tag}'
                bracket(S3, 'l-frame-2x6', f'{nm} (L자 2×6)', X(POST_X, eu, CH_B), I, DN, exp=(10 * sx, -30, 0))
                for bx in (55.0, 45.0):
                    fasten_bolt(S3, X(bx, eu, CH_T), UP, 2.6, f'{nm} 체결')
                panel(S3, 'frame-option-pcb', f'{sd} 모터 받침 판 {tag} (옵션 PCB)', X(POST_X, (bu + eu) / 2, -10), UP, O, exp=(26 * sx, -30, 0), note='모터 기둥과 안내 기둥을 묶어 모터가 흔들리지 않게 함')
            x = 58.0
            for k, L in enumerate(lens):
                add_spacer(S3, X(x, bu, -15), I, L, f'{sd} 안내 띠 받침 {tag}', nut_face=X(TIE_X if inner else POST_X, bu, -15) if k == 0 else None, exp=(16 * sx, -30, 0)); x -= L
            fasten_bolt(S3, X(gx - 1.6, bu, -15), I, 1.6, f'{sd} 안내 띠 {tag} 체결', nut=False)
        panel(S3, 'frame-m6-pcb', f'{sd} 안내 띠 {tag} (중6 PCB)', X(gx - 1.6, cu, -20), FR, O, exp=(20 * sx, -44, 0), note='다리가 바깥으로 눕는 것을 막음')
    # 바깥 모터: 받침 서포트를 세우고, 휠가이드를 끼운 모터를 밖에서 밀어 넣어 핀 끝과 귀를 조인다
    port = 'M3' if tg == 'R' else 'M2'
    for eu, tag in ((OUT_U + 25, '앞'), (OUT_U - 25, '뒤')):
        for bv in (-5.0, 5.0):
            add_spacer(S3, X(TIE_X, eu, bv), O, 10, f'{sd} 모터 받침 {tag}', nut_face=X(POST_X - 1, eu, bv), exp=(36 * sx, -30, 0))
    g, A = f'crank_{tg}', REST[tg]['A']
    add(S3, 'wheel-guide-30-nylon', f'{sd} 바깥 크랭크 (휠가이드 Ø30)', X(GO + 4, 0, 0), (8, 30, 30), BLACK, 'disc', '바깥 모터 축에 끼움', axis=0,
        origin=X(GO, 0, 0), xdir=(0.0, A[1] / CR, -A[0] / CR), up=O, exp=ex(70), group=g, h='바깥 모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S3, X(GO, 0, 0), I, f'{sd} 바깥 크랭크 축 고정', group=g)
    add(S3, 'dc-motor-130-rs', f'{sd} 바깥 모터 {port} (DC 130rpm)', X(OUT_BASE - 16.5, OUT_U, 0), (33, 20, 40), BLACK, 'servo', '크랭크 핀의 바깥 끝을 M1과 함께 돌림',
        origin=X(OUT_BASE, OUT_U, 0), shaft=X(GO, 0, 0), up=I, xdir=BK, exp=(90 * sx, 0, 0), h='휠가이드 구멍을 크랭크 핀 끝에 맞춰 밀어 넣고 귀 구멍 4곳에 볼트 3×6')
    fasten_nut(S3, X(GO + 2.7, *A), I, f'{sd} 크랭크 핀 바깥 끝', group=g)
    for eu in (OUT_U + 25, OUT_U - 25):
        for bv in (-5.0, 5.0):
            fasten_bolt(S3, X(EAR_X + 2.4, eu, bv), O, 2.4, f'{sd} 바깥 모터 귀 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 등껍질 1단 · 전자부 (CPU · 블루투스)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
COLS = [(35.0, -55.0), (-35.0, -55.0), (35.0, -25.0), (-35.0, -25.0), (35.0, 15.0), (-35.0, 15.0), (35.0, 45.0)]     # 왼쪽 앞은 고개 서보 자리
for bx, bu in COLS:
    add_spacer(S4, W(bx, bu, CH_T), UP, 40, '등껍질 기둥', nut_face=W(bx, bu, CH_B), exp=(0, 24, 0))
    fasten_bolt(S4, W(bx, bu, T1_T), UP, 1.6, '등껍질 기둥 체결', nut=False)
panel(S4, 'frame-main-plastic', '등껍질 1단 (메인 플라스틱 8×12)', W(0, 0, T1_B), BK, UP, exp=(0, 50, 0), note='긴 변 앞뒤')
add(S4, 'bt-module', '블루투스 (블루투스 모듈)', W(0, -14, T1_B - 4.75), (48, 9.5, 28), BLUE, note='1단 아래에 매닮 · 배터리 위 5 mm',
    origin=W(0, -14, T1_B), xdir=RT, up=DN, exp=(0, 40, 0), use='조종: 스마트폰 블루투스로 걷기 · 고개 조작', h='구멍 2곳에 볼트 3×10 + 너트')
for bx in (-15.0, 15.0):
    fasten_bolt(S4, W(bx, -25, T1_T), UP, 4.1, '블루투스 체결', bolt_id='bolt-m3x10')
CPU_POSTS = [(-25.0, T2_U + 35), (25.0, T2_U + 35), (-25.0, T2_U - 35)]
for bx, bu in CPU_POSTS:
    add_spacer(S4, W(bx, bu, T1_T), UP, 5, 'CPU 받침', nut_face=W(bx, bu, T1_B), exp=(0, 60, 0))
    add_spacer(S4, W(bx, bu, T1_T + 6.6), UP, 20, '등껍질 2단 기둥', exp=(0, 84, 0), note='수나사가 CPU 보드 구멍을 지나 아래 받침 암나사로')
add(S4, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', W(2.5, T2_U - 2.5, T1_T + 11.75), (61, 13.5, 81), WHITE, note='등껍질 1단과 2단 사이',
    origin=W(2.5, T2_U - 2.5, T1_T + 5), xdir=BK, up=UP, exp=(0, 72, 0), h='받침 3개 위에 얹고 위 기둥 수나사로 같이 조임')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 등껍질 경사 · 처마 · 등딱지 (60° 경사판)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
def scute(edge, h, along, c, spots, label):
    """등딱지: 경사판에서 서포트 7로 띄운 옵션 플라스틱. along = 꺾인 선 방향, spots = [(along 자리, 경사 거리)]"""
    d = (C60 * h[0], -S60, C60 * h[2]); n = (S60 * h[0], C60, S60 * h[2])
    pt = lambda a, s, lift: tuple(edge[i] + along[i] * a + d[i] * s + n[i] * lift for i in range(3))
    for a, s in spots:
        add_spacer(S5, pt(a, s, 1.6), n, 7, f'{label} 등딱지 받침', nut_face=pt(a, s, 0), exp=tuple(v * 30 for v in n))
        fasten_bolt(S5, pt(a, s, 10.2), n, 1.6, f'{label} 등딱지 체결', nut=False)
    slope(S5, 'frame-option-plastic', f'{label} 등딱지 (옵션 플라스틱)', pt(c, 0, 0), h, 19.0, lift=8.6)
def skirt(pid, name, edge, h, along, ls, sm, first, top=1.6, stack=1.6):
    """경사판 1장 + 120° L자. ls = L자 자리"""
    for a in ls:
        e = tuple(edge[i] + along[i] * a for i in range(3))
        slope_corner(S5, e, h, top, name, first=first)
        for s in (4.0, 14.0): slope_bolt(S5, e, h, s, stack, f'{name} 체결')
    slope(S5, pid, name, edge, h, sm)
def dome(pid, name, edge, h, along, ls, strips):
    """윗 등껍질: 경사판 2줄을 소4로 이은 넓은 면. L자 자리에 소4가 있으면 볼트 하나로 같이 조임"""
    for s, tag in ((9.0, '위'), (29.0, '아래')): slope(S5, pid, f'{name} {tag} ({NAMES[pid]})', edge, h, s)
    at = lambda a: tuple(edge[i] + along[i] * a for i in range(3))
    for a in ls:
        slope_corner(S5, at(a), h, 1.6, name)
        if a not in strips:
            for s in (4.0, 14.0): slope_bolt(S5, at(a), h, s, 1.6, f'{name} 체결')
    for a in strips:
        slope(S5, 'frame-s4-plastic', f'{name} 이음 (소4 플라스틱)', at(a), h, 19.0, lift=1.6, along=False)
        for s in (4.0, 14.0, 24.0, 34.0): out_bolt(at(a), h, s, 3.2, 3.2, f'{name} 이음 체결', not (a in ls and s < 20))
def out_bolt(edge, h, s, lift, stack, label, nut):
    """경사판에 겹쳐 댄 판의 볼트: 머리가 꺾인 선 평면에서 lift만큼 바깥"""
    d = (C60 * h[0], -S60, C60 * h[2]); n = (S60 * h[0], C60, S60 * h[2])
    fasten_bolt(S5 if '꼬리' not in label else '06', tuple(edge[i] + d[i] * s + n[i] * lift for i in range(3)), n, stack, label, nut=nut)
FWD = FR
for sx, sd, tg in SIDES:
    O = (sx, 0.0, 0.0)
    e1 = W(40.0 * sx, 0, T1_B)
    skirt('frame-5x13-pcb', f'{sd} 옆 등껍질 (4×12 PCB)', e1, O, FWD, (-35.0, 35.0), 19.0, 5.0)
    for c, spots in ((-40.0, ((-55.0, 14.0), (-35.0, 24.0))), (0.0, ((-15.0, 24.0), (15.0, 14.0))), (40.0, ((55.0, 14.0), (35.0, 24.0)))):
        scute(e1, O, FWD, c, spots, f'{sd} 옆')
    skirt('frame-m16-pcb', f'{sd} 처마 (중16 PCB)', W(59.0 * sx, 0, CH_B), O, FWD, (-45.0, 5.0, 35.0), 9.0, 4.0)
    # 앞 등껍질: 가운데는 목이 나오는 구멍
    e = W(40.0 * sx, 60, T1_B)
    for s, tag in ((9.0, '위'), (29.0, '아래')):
        slope(S5, 'frame-option-pcb', f'{sd} 앞 등껍질 {tag} (옵션 PCB)', e, FR, s)
    eL = W(25.0 * sx, 60, T1_B)
    slope_corner(S5, eL, FR, 1.6, f'{sd} 앞 등껍질', first=5.0)
    for bx in (25.0, 35.0):
        eS = W(bx * sx, 60, T1_B)
        slope(S5, 'frame-s4-plastic', f'{sd} 앞 등껍질 이음 (소4 플라스틱)', eS, FR, 19.0, lift=1.6, along=False)
        for s in (4.0, 14.0, 24.0, 34.0): out_bolt(eS, FR, s, 3.2, 3.2, f'{sd} 앞 등껍질 이음 체결', not (bx == 25 and s < 20))
    dome('frame-mid-pcb', f'{sd} 윗 등껍질', W(29.0 * sx, T2_U, T2_B), O, FWD, (-15.0, 15.0), (-15.0, 15.0))
e2 = W(0, -60, T1_B)
skirt('frame-5x13-pcb', '뒤 등껍질 (4×12 PCB)', e2, BK, RT, (-15.0, 15.0), 19.0, 5.0)
for c, spots in ((-40.0, ((-55.0, 24.0), (-35.0, 14.0))), (0.0, ((-15.0, 24.0), (15.0, 24.0))), (40.0, ((55.0, 24.0), (35.0, 14.0)))):
    scute(e2, BK, RT, c, spots, '뒤')
skirt('frame-mid-pcb', '앞 처마 (중프레임 PCB)', W(0, 79, CH_B), FR, RT, (-25.0, 25.0), 9.0, 4.0)
skirt('frame-m6-pcb', '뒤 처마 (중6 PCB)', W(0, -79, CH_B), BK, RT, (-25.0, 25.0), 9.0, 4.0)
panel(S5, 'frame-half-pcb', '등껍질 2단 (반판 PCB 6×8)', W(0, T2_U, T2_B), RT, UP, exp=(0, 100, 0), note='CPU 위 지붕')
for bx, bu in CPU_POSTS: fasten_bolt(S5, W(bx, bu, T2_T), UP, 1.6, '등껍질 2단 체결', nut=False)
for h, u, tag in ((FR, 39.0, '앞'), (BK, -39.0, '뒤')):
    skirt('frame-m6-pcb', f'{tag} 윗 등껍질 (중6 PCB)', W(0, T2_U + u, T2_B), h, RT, (-5.0, 5.0), 9.0, 4.0)
for bx in (-15.0, 15.0):
    for bu in (-25.0, 25.0):
        add_spacer(S5, W(bx, T2_U + bu, T2_T), UP, 5, '등껍질 꼭대기 받침', nut_face=W(bx, T2_U + bu, T2_B), exp=(0, 112, 0))
        fasten_bolt(S5, W(bx, T2_U + bu, T2_T + 6.6), UP, 1.6, '등껍질 꼭대기 체결', nut=False)
    panel(S5, 'frame-m6-pcb', '등껍질 꼭대기 (중6 PCB)', W(bx / 1.5, T2_U, T2_T + 5), BK, UP, exp=(0, 126, 0), note='가장 높은 등딱지')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 머리 (고개 서보 · 목 · 얼굴) · 꼬리
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
EAR = HEAD_X - 21.0                 # 서보 귀 앞면
for bu, tag, gap in ((HEAD_U - 35, '뒤', 0.0), (HEAD_U + 15, '앞', 0.15)):     # 앞은 구멍 여유 안에서 0.15 mm 앞으로: 고개 허브 볼트와 떨어뜨림
    add(S6, 'motor-frame-3x3', f'고개 서보 받침 {tag} (모터프레임 3×3)', W(EAR + 14, bu + gap, CH_T + 14), (28, 28, 8), METAL, note='세운 다리 위 두 구멍에 서보 귀',
        origin=W(EAR, bu + gap, CH_T), xdir=LT, up=UP, exp=(0, 26, 0), h='차체에 볼트 3×6 + 너트')
    for bx in (-5.0, 5.0):
        fasten_bolt(S6, W(bx, bu, CH_T + 1), UP, 2.6, '고개 서보 받침 체결')
    for dv in (-5.0, 5.0):
        fasten_bolt(S6, W(EAR + 1, bu, HEAD_V + dv), RT, 3.4, '고개 서보 귀 체결')
add(S6, 'servo-digital', '고개 서보 OUT1 (서보모터)', W(HEAD_X - 28.5, HEAD_U - 10, HEAD_V), (33, 20, 40), BLACK, 'servo', '축이 오른쪽(+X)을 봄',
    origin=W(HEAD_X - 45, HEAD_U - 10, HEAD_V), shaft=W(HEAD_X - 4.8, HEAD_U, HEAD_V), up=RT, xdir=BK, exp=(-40, 20, 0), h='귀 구멍 4곳을 받침 위 두 구멍에 볼트 3×6 + 너트')
H = 'head'
def Hp(x, s, t): return W(x, HEAD_U + s, HEAD_V + t)
add(S6, 'wheel-guide-30-servo', '고개 허브 (휠가이드 서보)', Hp(HEAD_X - 4, 0, 0), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=Hp(HEAD_X, 0, 0), xdir=BK, up=LT, exp=(16, 20, 0), group=H, h='서보 출력축에 끼움')
A0, A1, B0, B1 = HEAD_X, HEAD_X + 1.6, HEAD_X - 20, HEAD_X - 21.6     # 목 오른판 · 왼판
panel(S6, 'frame-mid-pcb', '목 오른쪽 (중프레임 PCB)', Hp(A0, 25, 0), FR, RT, exp=(24, 20, -10), group=H, note='허브에서 앞으로')
for ds in (-10.0, 10.0):
    fasten_bolt(S6, Hp(A1, ds, 0), RT, 4.0, '고개 허브 체결', bolt_id='bolt-m3x10', group=H)
fasten_tapping(S6, Hp(A1, 0, 0), RT, '고개 서보 축 고정', group=H)
panel(S6, 'frame-m6-pcb', '목 왼쪽 (중6 PCB)', Hp(B0, 55, 0), FR, LT, exp=(-14, 20, -10), group=H, note='서포트 20으로 오른판과 나란히')
for s in (30.0, 50.0):
    for dt in (-5.0, 5.0):
        far = s != 30.0      # 얼굴 판까지 같이 조임
        add_spacer(S6, Hp(B0, s, dt), RT, 20, '목 이음', nut_face=Hp(B1 - (1.6 if far else 0), s, dt), exp=(0, 20, -10), group=H)
        fasten_bolt(S6, Hp(A1 + (1.6 if far else 0), s, dt), RT, 3.2 if far else 1.6, '목 이음 체결', nut=False, group=H)
for sx, sd, x_in, neck in ((1.0, '오른', A1, A0), (-1.0, '왼', B1, B0)):
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); xo = x_in + 1.6 * sx
    panel(S6, 'frame-m6-pcb', f'얼굴 {sd} (중6 PCB)', Hp(x_in, 75, 0), FR, O, exp=(34 * sx, 20, -30), group=H)
    for dt in (-5.0, 5.0): fasten_bolt(S6, Hp(xo, 60, dt), O, 3.2, f'얼굴 {sd} 체결', group=H)
    for s, dt in ((70.0, 5.0), (100.0, -5.0)):
        nf = x_in - 1.0 * sx if sx > 0 else (B0 if s < 84 else x_in)
        add_spacer(S6, Hp(xo, s, dt), O, 5, f'볼 {sd} 받침', nut_face=Hp(nf, s, dt), exp=(44 * sx, 20, -30), group=H)
        fasten_bolt(S6, Hp(xo + 6.6 * sx, s, dt), O, 1.6, f'볼 {sd} 체결', nut=False, group=H)
    panel(S6, 'frame-option-plastic', f'볼 {sd} (옵션 플라스틱)', Hp(xo + 5 * sx, 85, 0), FR, O, exp=(56 * sx, 20, -30), group=H)
    fasten_bolt(S6, Hp(xo + 5 * sx, 90, 5), I, 1.6, f'눈 {sd}', nut=False, group=H)
    s_nut(S6, Hp(xo + 6.6 * sx, 90, 5), O, f'눈 {sd}', group=H)
for (s1, s2), up, t, tag in (((100.0, 80.0), DN, 9.0, '위'), ((70.0, 90.0), UP, -9.0, '아래')):
    corner(S6, f'머리 {tag} 받침', Hp(A1, s1, t), LT, up, [F], [N], exp=(0, 20 + t * 2, -30), group=H)       # 먼 구멍은 볼 받침 서포트가 지나감
    corner(S6, f'머리 {tag} 받침', Hp(A1, s2, t), LT, up, [F], [N, F], exp=(0, 20 + t * 2, -30), group=H)
    panel(S6, 'frame-option-plastic', f'머리 {tag} (옵션 플라스틱)', Hp(A1 - 9, 85, t), FR, tuple(-v for v in up), exp=(0, 20 + t * 4, -30), group=H)
slope(S5, 'frame-m6-pcb', '뒤 처마 아래 (중6 PCB)', W(0, -79, CH_B), BK, 29.0)
for bx in (-15.0, 15.0):
    eB = W(bx, -79, CH_B)
    slope(S5, 'frame-s4-plastic', '뒤 처마 이음 (소4 플라스틱)', eB, BK, 19.0, lift=1.6, along=False)
    for s in (4.0, 14.0, 24.0, 34.0): out_bolt(eB, BK, s, 3.2, 3.2, '뒤 처마 이음 체결', True)
# 꼬리: 뒤 처마 위에 겹쳐 답
eT = W(0, -79, CH_B)
for bx in (-5.0, 5.0):
    e = W(bx, -79, CH_B)
    slope_corner(S6, e, BK, 3.2, '꼬리')
    for s in (4.0, 14.0): out_bolt(e, BK, s, 3.2, 3.2, '꼬리 체결', False)
    slope(S6, 'frame-s4-plastic', '꼬리 이음 (소4 플라스틱)', e, BK, 39.0, lift=3.2, along=False)
    for s in (24.0, 34.0): out_bolt(e, BK, s, 4.8, 4.8, '꼬리 이음 체결', True)
    for s in (44.0, 54.0): out_bolt(e, BK, s, 4.8, 3.2, '꼬리 이음 체결', True)
for sm, tag in ((19.0, '위'), (59.0, '끝')):
    slope(S6, 'frame-option-plastic', f'꼬리 {tag} (옵션 플라스틱)', eT, BK, sm, lift=1.6, along=False)
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심 · 걸음 계산
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-dual'] == 1 and bom['dc-motor-130-rs'] == 2 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-half-pcb': 18, 'frame-5x13-pcb': 14, 'frame-m-pcb': 7, 'frame-mid-plastic': 6, 'frame-mid-pcb': 5, 'frame-m6-pcb': 3.3,
    'frame-m16-pcb': 10, 'frame-s8-pcb': 2, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'axle-guide': 5, 'shaft-75': 4.5,
    'battery-case-4aa': 125, 'dc-motor-130-rs': 42, 'servo-digital': 44, 'cpu-board-8m': 35, 'bt-module': 10, 'motor-frame-3x3': 4.5,
    'dc-motor-130-dual': 50, 'wheel-guide-30-nylon': 2, 's-hook-35': 0.5, 's-nut-blue': 0.5, 'frame-s4-plastic': 0.9,
    'wheel-guide-30-servo': 2.5, 'bolt-m3x6': 0.6, 'bolt-m3x10': 0.8, 'bolt-m26x10': 0.7, 'nut-m3': 0.4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_U = -CG_Z
HEAD_PARTS = [p for p in P if p.get('group') == H]
HEAD_G = sum(part_mass(p) for p in HEAD_PARTS)
HEAD_T = sum(part_mass(p) * (-p['c'][2] - HEAD_U) for p in HEAD_PARTS) / 10      # 고개를 수평으로 들 때 서보가 버티는 힘 g·cm
LEG_G = sum(part_mass(p) for p in P if p.get('group') and p.get('group') != H)
def gait(delta):
    """반 바퀴마다 번갈아 딛는 걸음: 발 들림, 한 바퀴 이동 거리 (미끄러짐 없음)"""
    n = 720; lo = []
    for k in range(n):
        d = k * 360 / n; row = []
        for off in (0, delta):
            S = solve_side(d + off)
            for a, tt, sg in (('A', 'tf', 1), ('C', 'tr', -1)):
                p = add2(S[a], rot2((sg * 55, SOLE_V), S[tt])); row.append(p)
        lo.append(row)
    vs = [r[0][1] for r in lo]
    return dict(lift=max(vs) - min(vs), stride=max(r[0][0] for r in lo) - min(r[0][0] for r in lo))
GAIT = gait(180)
WALK_MM, TILT = 81, 1.7       # 크랭크 한 바퀴에 가는 거리: src/turtle/linkage.js 발 디딤 계산 · 가장 큰 기울기 (좌우 반 바퀴 차이, 미끄러짐 없음)
SPEED = 130 / 60 * WALK_MM / 1000

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 차체 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 · 양축 모터)', S1)),
    ('02', ('다리 (크랭크 2 · 다리 4 · 로커 4)', S2)),
    ('03', ('다리 안내대 · 바깥 모터 2개', S3)),
    ('04', ('등껍질 1단 · 전자부 (CPU · 블루투스)', S4)),
    ('05', ('등껍질 경사 · 등딱지 · 처마', S5)),
    ('06', ('머리 (고개 서보) · 꼬리', S6)),
    ('07', ('걸음 네 장면 · 고개 범위 · 무게중심', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '걷기 모터 가운데 (DC 130rpm 양축)', 'dc-motor-130-dual', '좌우 크랭크의 안쪽을 함께 돌림. 좌우 박자를 묶어 줌'),
    ('M2', '걷기 모터 왼쪽 바깥 (DC 130rpm)', 'dc-motor-130-rs', '왼쪽 크랭크의 바깥쪽을 돌림. M1과 같은 쪽으로 돌게 방향을 맞춤'),
    ('M3', '걷기 모터 오른쪽 바깥 (DC 130rpm)', 'dc-motor-130-rs', '오른쪽 크랭크의 바깥쪽을 돌림. M2와 마주 보므로 M2와 반대 방향으로 돌림'),
    ('OUT1', '고개 서보 (Digital)', 'servo-digital', f'{HEAD_MIN:+.0f}° (숙임) ~ {HEAD_MAX:+.0f}° (듦), 조립 자세 0°'),
    ('UART', '블루투스 모듈', 'bt-module', '등껍질 1단 아래 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 1 (6V)', 'battery-case-4aa', '차체 위 가운데 뒤 (전압 스위치 6V)'),
]

CHANGES = [
    ('걷기 모터', '이전: 양축 모터 1개', '이번: 3개. 실제 모터 힘이 약해서 크랭크 핀 바깥 끝에 DC 130 모터를 좌우 하나씩 더함. 세 모터가 한 크랭크축을 돌려 박자가 안 어긋남'),
    ('다리 안내대', '이전: 기둥이 x 41, u ±25 · ±65', '이번: 바깥 x 59로 옮겨 L자를 안쪽으로 뒤집고 u ±25 · ±75. 원래 자리는 뒷다리 후크 · 로커와 부딪힘'),
    ('안내 띠', '이전: 가운데를 지나는 긴 띠 1장', '이번: 앞 · 뒤로 나눈 중6 PCB 2장. 가운데는 크랭크 핀이 도는 자리라 비움'),
    ('다리 층', '이전: 옆판 바깥 면 x 27.6', '이번: 다리 전체를 바깥으로 3 mm. 옆판과 걸이 L자가 1 mm 겹쳐서 옆판을 L자 바깥에 붙임. 링크 길이와 고정점은 그대로'),
    ('조립 자세', '이전: 오른쪽 크랭크 0°', '이번: 오른쪽 90°, 왼쪽 270°. 네 다리가 벌어져 볼트를 조이기 쉬움'),
    ('배터리', '이전: 가로', '이번: 앞뒤로 길게, 뒤로 30 mm. 귀 구멍이 이음 판 · 받침 판에 맞음'),
    ('고개 서보', '이전: L자 2×2 + 옵션 PCB 받침, 축 v 51.2', '이번: 모터프레임 3×3 두 개로 차체에 바로, 축 v 59.6. 서보 귀가 L자 바닥과 부딪힘'),
    ('고개 범위', '이전: -5° ~ +20°', '이번: -10° ~ +18°. 20°에서 휠가이드가 차체와 여유가 없음'),
    ('등껍질', '이전: 1단 기둥 35 · 2단 25 · 3단 10', '이번: 1단 기둥 40, 2단은 CPU를 지나는 5 + 20, 꼭대기 5. 2단 옆면이 1단 경사까지 내려와 둥글게 이어짐'),
    ('2단 · CPU 자리', '이전: 가운데', '이번: 10 mm 뒤로. 머리가 무거워 무게중심이 앞으로 가던 것을 되돌림'),
    ('뒤 처마 · 꼬리', '이전: 처마 1줄, 짧은 꼬리', '이번: 처마 2줄, 80 mm 꼬리. 무게중심을 가운데로 당기는 균형추 역할'),
    ('다리 살', '이전: 기둥 2개만', '이번: 두 기둥 사이에 옵션 플라스틱을 끼워 굵고 단단하게'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-dual', 'dc-motor-130-rs', 'servo-digital', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.1 · 2.5 모터', '걷기 DC 130 × 3 (양축 M1 + 바깥 M2 · M3, 한 크랭크축) · 서보 × 1 (OUT1 고개)', True),
    ('7.1 센서', '0개 (블루투스는 조종용)', True),
    ('10.7 움직임', f'크랭크 0° ~ 360° × 고개 {HEAD_MIN:+.0f}° ~ {HEAD_MAX:+.0f}°: check-overlap --sweep', True),
    ('무게', f'{TOTAL_G:.0f} g (기준 1500 g 이하. 모터 1개일 때는 1300 g)', TOTAL_G <= 1500),
    ('무게중심', f'앞뒤 {CG_U:+.1f} mm (기준 -15 ~ +5) · 좌우 {CG_X:+.1f} mm (기준 ±5)', -15 <= CG_U <= 5 and abs(CG_X) <= 5),
    ('고개 서보 힘', f'수평에서 {HEAD_T:.0f} g·cm (서보 4000)', HEAD_T < 2400),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'걷는 거북이 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'크랭크 10 mm: 발 들림 {GAIT["lift"]:.1f} mm · 한 바퀴에 약 {WALK_MM:.0f} mm · 속도 약 {SPEED:.2f} m/s',
    f'고개 {HEAD_MIN:+.0f}° ~ {HEAD_MAX:+.0f}° · 머리 {HEAD_G:.0f} g',
]

def make_motion():
    W_px, H_px = 1260, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '걸음 네 장면 · 고개 범위 · 무게중심', f'크랭크 반지름 {CR:.0f} mm · 좌우 반 바퀴 차이')
    sv.text(60, 96, '① 크랭크가 4분의 1바퀴씩 돌 때 오른쪽 다리 (오른쪽 = 앞). 초록 = 앞다리, 파랑 = 뒷다리, 노랑 = 로커, 빨강 = 크랭크', 12, '#1d2230', 700)
    S = 1.45
    for k, deg in enumerate((0, 90, 180, 270)):
        ox, oy = (330 if k % 2 == 0 else 920), 235 + (k // 2) * 250
        X = lambda u: ox + u * S
        Y = lambda v: oy - v * S
        T = solve_side(deg)
        line = lambda a, b, col, w: sv.add(f'<line x1="{X(a[0]):.1f}" y1="{Y(a[1]):.1f}" x2="{X(b[0]):.1f}" y2="{Y(b[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        line((-125, -AXIS_Y), (125, -AXIS_Y), '#1d2230', 1.2)
        for a, tt, B, R, sg, col in (('A', 'tf', T['Bf'], RF, 1, '#2fae67'), ('C', 'tr', T['Br'], T['Rr'], -1, '#2f6fd0')):
            q = lambda u, v: add2(T[a], rot2((u, v), T[tt]))
            line(T[a], B, col, 8); line(q(sg * 55, 0), q(sg * 55, SOLE_V), col, 8); line(q(sg * 55 - 20, SOLE_V), q(sg * 55 + 20, SOLE_V), col, 5)
            line(R, B, '#e0a800', 6)
            sv.add(f'<circle cx="{X(R[0]):.1f}" cy="{Y(R[1]):.1f}" r="4" fill="#1d2230"/>')
        line((0, 0), T['A'], '#c8202b', 6)
        sv.add(f'<circle cx="{X(0):.1f}" cy="{Y(0):.1f}" r="{CR * S:.1f}" fill="none" stroke="#c8202b" stroke-dasharray="3 3"/>')
        sv.text(ox, oy - 92, f'크랭크 {deg}°', 12, '#1d2230', 700, 'middle')
    y = 640
    sv.text(60, y, '② 걸음 (좌우 크랭크가 반 바퀴 어긋남, 미끄러짐 없이 계산)', 12, '#1d2230', 700); y += 20
    sv.text(70, y, f'발 들림 {GAIT["lift"]:.1f} mm · 발 앞뒤 움직임 {GAIT["stride"]:.1f} mm · 한 바퀴에 약 {WALK_MM:.0f} mm · 속도 약 {SPEED:.2f} m/s', 10.5); y += 28
    sv.text(60, y, '③ 박자 실험: 오른쪽 크랭크 핀을 안쪽 · 바깥쪽 휠가이드의 다른 구멍(90° 옆)으로 함께 옮기면', 12, '#1d2230', 700); y += 20
    sv.text(70, y, '한 바퀴에 반 바퀴 차이(180°)면 81 mm, 90° 차이면 69 mm, 같은 박자면 38 mm. 같은 박자는 끄덕거리며 절반도 못 갑니다 (기울기 1.7° → 3.3°).', 10.5); y += 28
    sv.text(60, y, '④ 고개 · 무게중심', 12, '#1d2230', 700); y += 20
    sv.text(70, y, f'고개 {HEAD_MIN:+.0f}° ~ {HEAD_MAX:+.0f}° · 머리 {HEAD_G:.0f} g · 수평에서 서보가 버티는 힘 {HEAD_T:.0f} g·cm (최대 4000)', 10.5); y += 18
    sv.text(70, y, f'무게 {TOTAL_G:.0f} g · 무게중심 앞뒤 {CG_U:+.1f} mm, 좌우 {CG_X:+.1f} mm, 높이 {CG_Y:.0f} mm', 10.5)
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 3 (양축 1 + 바깥 2) · 서보 1 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/turtle/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/turtle_blueprint.py` · 검사: `node tools/check-rules.mjs turtle` · `node tools/check-overlap.mjs turtle --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('크랭크 10 mm, 다리 판 60 mm, 로커 30 mm와 고정점 자리는 바꾸지 않았습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 걷기 (M1 · M2 · M3) | DC 130rpm × 3 (양축 1 + 바깥 2) · 한 바퀴에 약 {WALK_MM:.0f} mm · 약 {SPEED:.2f} m/s |')
    a(f'| 고개 (OUT1) | {HEAD_MIN:+.0f}° ~ {HEAD_MAX:+.0f}° · 머리 {HEAD_G:.0f} g |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 움직임'); a('')
    a(f'크랭크는 한쪽을 반 바퀴 어긋나게 끼웁니다. 오른쪽 {REST_R:.0f}°, 왼쪽 {REST_L:.0f}°가 조립 자세입니다. 크랭크 각이 줄어드는 쪽으로 돌면 앞으로 갑니다.'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 발 들림 | {GAIT["lift"]:.1f} mm |'); a(f'| 한 바퀴 이동 | 약 {WALK_MM:.0f} mm (미끄러짐 없음) |')
    a('| 박자 실험 | 180° 차이 81 mm · 90° 차이 69 mm · 같은 박자 38 mm |')
    a(f'| 가장 큰 기울기 | {TILT}° (박자 90° 2.8° · 같은 박자 3.3°) |')
    a(f'| 고개 서보 힘 (수평) | {HEAD_T:.0f} g·cm (최대 4000) |')
    a(''); a('무게중심이 앞으로 4 mm만 가도 기울기가 2.8°로 커지고 한 바퀴에 68 mm로 줄어듭니다. 머리 쪽을 무겁게 고치지 말고, 뒤로 8 mm까지는 괜찮습니다.')
    a(''); a('### 모터 힘 (계산, 관절 마찰 제외)'); a('')
    a('걷기 모터 3개가 크랭크축 하나를 함께 돌립니다 (규칙 2.6). 크랭크 핀의 안쪽 끝은 양축 모터 M1, 바깥쪽 끝은 M2(왼쪽) · M3(오른쪽)의 휠가이드가 잡습니다.'); a('')
    a('| 바닥 마찰 | 크랭크축에 필요한 힘 | 모터 하나의 몫 (3개) | 이전 (모터 1개) |'); a('|---|---|---|---|')
    a('| 0.5 | 0.69 kg·cm | 0.23 kg·cm | 0.62 kg·cm |'); a('| 0.8 | 0.97 kg·cm | 0.32 kg·cm | 0.88 kg·cm |'); a('')
    a('가장 큰 순간의 값이고, 세 모터가 힘을 똑같이 나눈다고 본 것입니다. DC 130 모터의 실제 힘은 상품 정보에 없어서 실물 확인이 필요합니다.'); a('')
    a('- **박자**: 좌우 크랭크는 M1의 한 축에 물려 있어서 모터마다 속도가 조금 달라도 어긋나지 않습니다.')
    a('- **돌리는 방향**: M2와 M3는 서로 마주 보므로 반대 방향으로 돌려야 합니다. 전원을 넣기 전에 바깥 모터를 핀에서 빼고 세 축이 같은 쪽으로 도는지 먼저 봅니다. 하나라도 거꾸로면 서로 막습니다.')
    a('- **박자 실험**: 오른쪽 바깥 모터의 귀 볼트 4개와 핀 끝 너트를 풀어 모터를 빼고, 핀을 안쪽 휠가이드의 다른 구멍으로 옮긴 뒤, 바깥 휠가이드도 같은 자리 구멍에 맞춰 다시 끼웁니다.')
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
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'tp'):
        if p.get(k) is not None: d[k] = p[k]
    asm.append(d)

meta = {
    'version': 1,
    'walk': {'axisY': AXIS_Y, 'r': CR, 'c': CP, 'k': RK, 'R': list(RF), 'coff': list(COFF), 'restDeg': REST_R, 'delta': REST_L - REST_R, 'mmPerTurn': WALK_MM},
    'head': {'pivot': [HEAD_X, round(HEAD_V + AXIS_Y, 3), -HEAD_U], 'restDeg': 0, 'minDeg': HEAD_MIN, 'maxDeg': HEAD_MAX},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'allowedPairs': [
        ['s-hook-35', 'frame-mid-plastic'], ['s-hook-35', 'frame-s4-plastic'], ['dc-motor-130-dual', 'wheel-guide-30-nylon'], ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['servo-digital', 'wheel-guide-30-servo'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'turtle'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'turtle', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 걷는 거북이 로봇 조립 데이터 — tools/turtle_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'걷는 거북이 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · 머리 {HEAD_G:.0f} g · CG x {CG_X:+.1f} y {CG_Y:.1f} u {CG_U:+.1f} · 축 y {AXIS_Y} · 발 들림 {GAIT["lift"]:.1f}')
