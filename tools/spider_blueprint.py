# 거미 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/spider/1단계_구조설계.md
#   배우는 것 = 크랭크 다리 여러 개의 박자와 자동 제어 (초등 6학년). 다리 링크는 걷는 거북이와 같고, 한쪽마다 모터 2개가 크랭크축 하나를 양 끝에서 돌린다
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/spider_blueprint.py → spider/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/spider/assembly.js
#        검사: node tools/check-rules.mjs spider · node tools/check-overlap.mjs spider --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'spider')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-i': '배틀무기 I [흰색]',
    'battle-j': '배틀무기 J [흰색]',
    'battle-s': '배틀무기 S',
    'battle-t': '배틀무기 T',
    'battle-u': '배틀무기 U [흰색]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s4-plastic': '프레임 소4 [플라스틱]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    's-nut-blue': 'S 너트 [파랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '거미 로봇'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#3a7bd5', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#c79a00', '08': '#6b7280', '09': '#2fae67'})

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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-t': (40.8, 58.6), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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


# ═══════════════════════════════════════════════════════════════════════
# ── 공통 치수 (mm). 원점 = 바닥 위 가운데, 앞 = −Z = +u, v = 크랭크 축에서 위로, x > 0 = 오른쪽
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((1.0, '오른', 'R'), (-1.0, '왼', 'L'))
CR, CP, RK, RF, COFF = 10.0, 60.0, 30.0, (50.0, 30.0), (-10.0, 0.0)     # 크랭크 · 다리 판 구멍 간격 · 로커 · 앞 로커 고정점 · 뒷다리 거는 구멍
REST_R, REST_L = 90.0, 270.0          # 조립 자세의 안쪽 핀(핀 1) 각. 바깥쪽 핀(핀 2)은 90° 앞섬
PH = 90.0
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
REST = {'R1': solve_side(REST_R), 'R2': solve_side(REST_R + PH), 'L1': solve_side(REST_L), 'L2': solve_side(REST_L + PH)}
def sole_low(S):
    pts = [add2(S[a], rot2((sg * 55 + du, SOLE_V - h), S[t])) for a, t, sg in (('A', 'tf', 1), ('C', 'tr', -1)) for du, h in ((-20, 0), (20, 0), (-5, 1.5), (5, 1.5))]
    return min(p[1] for p in pts)
AXIS_Y = round(-min(sole_low(S) for S in REST.values()), 1)     # 조립 자세에서 가장 낮은 발이 바닥에 닿는 높이
def W(x, u, v): return (x, v + AXIS_Y, -u)
def Yp(x, u, y): return (x, y, -u)
CH_B, CH_T = 39.0, 40.6             # 차체 v
BM_T = CH_T + 1.6                   # 42.2 가로 보 윗면
BEAMS = (70.0, 20.0, -30.0, -70.0)  # 가로 보(중16) 네 줄의 u
MOT_U = -10.0                       # 모터 가운데 u: 무게중심을 조금 뒤로
# 크랭크축 층 (|x|, 안쪽에서 바깥으로)
GA = 50.7                           # 모터 A 휠가이드 면
PA = GA + 10                        # 60.7 핀 1의 다리 판 안쪽 면
GM = PA + 1.6 + 0.55 + 15           # 77.85 가운데 휠가이드 안쪽 면
PB_ = GM + 2.7 + 15                 # 95.55 핀 2의 다리 판 안쪽 면
GB = PB_ + 1.6 + 0.55 + 10          # 107.7 모터 B 휠가이드 면
POST_A, POST_B, POST_G = 41.0, 119.0, 79.0      # 모터 A · 모터 B · 다리 안내 기둥의 면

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

def s_nut(sheet, pt, out, name, group=None):
    """S 너트: 열린 쪽이 pt에 닿고 둥근 머리가 out 쪽. 수나사가 헐겁게 돌 만큼만 조인다"""
    d = add(sheet, 's-nut-blue', f'{name} (S 너트)', tuple(pt[i] + out[i] * 3 for i in range(3)), (6, 6.4, 6.4), BLUE, 'capnut', '둥근 머리가 바깥', axis=_axis_of(out),
            origin=tuple(pt[i] + out[i] * 6 for i in range(3)), up=tuple(-v for v in out), exp=tuple(v * 1.0 for v in out), fastener=True, h='수나사에 끝까지 돌려 끼우되 판은 돌아가게 둠')
    if group is not None: d['group'] = group

def bend(sheet, name, fold, base_dir, up, base, wall, exp=None, group=None):
    """120° L자 + 볼트 (탭 구멍이라 너트 없음). base · wall = [(모서리에서 구멍까지, 볼트 머리가 앉는 쪽 판 두께)]. 돌려주는 값 = 꺾인 다리 방향, 바깥 면 방향"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    w = tuple(-0.5 * bd[i] + S60 * u[i] for i in range(3)); n = tuple(-S60 * bd[i] - 0.5 * u[i] for i in range(3))
    bracket(sheet, 'l-frame-120-2x2', f'{name} (120도 L자)', fold, bd, u, exp=exp, group=group)
    for s, t in base: fasten_bolt(sheet, tuple(fold[i] + bd[i] * s - u[i] * t for i in range(3)), tuple(-v for v in u), t + 1.0, f'{name} 체결', nut=False, group=group)
    for s, t in wall: fasten_bolt(sheet, tuple(fold[i] + w[i] * s + n[i] * t for i in range(3)), n, t + 1.0, f'{name} 체결', nut=False, group=group)
    return w, n
def pl(o, *vs): return tuple(o[i] + sum(v[i] * k for v, k in vs) for i in range(3))
M10 = 'bolt-m3x10'
USED = set()
def deck(x, u):
    """차체 구멍 (x, u)의 윗면 v (이음 판이나 가로 보가 얹힌 곳은 1.6 높음)"""
    if abs(u) < 9 and abs(x) < 39: return BM_T
    return BM_T if any(abs(u - b) <= 9 for b in BEAMS) and 1 < abs(x) < 159 else CH_T
def chassis_bolt(sheet, x, u, below, label, nut=True):
    """차체 위에서 아래로 넣는 볼트. below = 차체 밑에 함께 물리는 두께"""
    USED.add((x, u)); t = deck(x, u) - CH_B + below
    fasten_bolt(sheet, W(x, u, deck(x, u)), UP, t, label, nut=nut, bolt_id=M10 if t + 2.4 > 5.9 and nut else None)

# ═══════════════════════════════════════════════════════════════════════
# ── 01 차체 (메인 PCB 2장 + 양옆 반판 4장 + 가로 보 8 · 배터리 · 블루투스)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for sg, tag in ((1, '앞'), (-1, '뒤')):
    panel(S1, 'frame-main-pcb', f'차체 {tag}판 (메인 PCB 8×12)', W(0, 40 * sg, CH_B), RT, UP, exp=(0, 0, -20 * sg))
    for sx, sd, tg in SIDES: panel(S1, 'frame-half-pcb', f'차체 {sd} {tag} 옆판 (반판 PCB 6×8)', W(90 * sx, 40 * sg, CH_B), RT, UP, exp=(26 * sx, 0, -20 * sg), note='다리 묶음이 매달리는 옆 차체')
panel(S1, 'frame-mid-pcb', '차체 이음 판 (중프레임 PCB)', W(0, 0, CH_T), RT, UP, exp=(0, 16, 0), note='이음매 위에서 메인 두 장을 이음')
for x in (-35.0, 35.0):
    for u in (-5.0, 5.0): chassis_bolt(S1, x, u, 0, '차체 이음 판 체결')
for sx, sd, tg in SIDES:
    for b in BEAMS: panel(S1, 'frame-m16-pcb', f'가로 보 {sd} (중16 PCB)', W(80 * sx, b, CH_T), RT, UP, exp=(14 * sx, 16, 0), note='메인과 옆 차체를 이어 바깥 모터의 무게를 버팀')
# 배터리: 하나는 차체 밑 가운데, 하나는 차체 위 뒤쪽
for nm, cu, up, y0 in (('아래', 0.0, DN, CH_B), ('위', -40.0, UP, BM_T)):
    s = up[1]
    add(S1, 'battery-case-4aa', f'배터리 {nm} (배터리케이스 AA 4개)', W(0, cu, y0 + s * 14.4), (58, 18.8, 79.6), BLACK, note='차체 밑 안쪽 모터 위' if s < 0 else '배 속',
        origin=W(0, cu, y0 + s * 5), xdir=BK, up=up, exp=(0, 34 * s, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (-15.0, 15.0):
        for u in (cu - 35, cu + 35):
            USED.add((x, u)); add_spacer(S1, W(x, u, y0), up, 5, f'배터리 {nm} 받침', nut_face=W(x, u, deck(x, u) if s < 0 else CH_B), exp=(0, 14 * s, 0))
            fasten_bolt(S1, W(x, u, y0 + 7.5 * s), up, 2.5, f'배터리 {nm} 체결', nut=False)
# ═══════════════════════════════════════════════════════════════════════
# ── 02 크랭크축 (한쪽에 모터 2개 · 휠가이드 3개 · 핀 2개) · 03 다리 (안쪽 묶음 · 바깥쪽 묶음)
# ═══════════════════════════════════════════════════════════════════════
S2, S3, S4 = '02', '03', '04'
def legs(sx, sd, tg, inner):
    """걷는 다리 한 묶음 (앞다리 + 뒷다리 + 로커 2 + 고정 옆판). 거북이의 층 순서를 그대로 쓰고, 바깥쪽 묶음은 안팎을 뒤집음"""
    j = '1' if inner else '2'; sh = S3 if inner else S4; key = tg + j; S = REST[key]; wh = '안' if inner else '밖'
    o = sx if inner else -sx                                    # 이 묶음에서 층이 쌓이는 쪽
    f = (lambda t: PA + (t - 37.5)) if inner else (lambda t: PB_ + 1.6 - (t - 37.5))
    O, I = (o, 0.0, 0.0), (-o, 0.0, 0.0)
    X = lambda t, u, v: W(f(t) * sx, u, v)
    Z = lambda x, u, v: W(x * sx, u, v)
    ex = lambda d, dy=0: (d * o + (0 if inner else 60 * sx), dy, 0)
    F1, R1 = 39.1, 40.7
    n0 = f'{sd}{wh}'
    # 고정 옆판: 로커가 도는 두 고정점
    px, pf = (POST_A, (-sx, 0.0, 0.0)) if inner else (POST_B, (sx, 0.0, 0.0))        # L자 벽 면, 벽에서 옆판 쪽
    back = tuple(-c for c in pf)
    panel(sh, 'frame-m16-pcb', f'{n0} 옆판 (중16 PCB)', Z(px, -5, 30), FR, pf, exp=ex(-20), note='로커 고정점 두 개를 잡음')
    for bu in (-5.0, 40.0):
        bracket(sh, 'l-frame-2x2', f'{n0} 옆판 걸이 (L자 2×2)', Z(px, bu, CH_B), back, DN, exp=ex(-8, -8))
        for h in ((45.0, 55.0) if inner else (105.0, 115.0)): chassis_bolt(sh, h * sx, bu, 1.0, f'{n0} 옆판 걸이 바닥 체결')
        for bv in (25.0,): fasten_bolt(sh, pl(Z(px, bu, bv), (pf, 1.6)), pf, 2.6, f'{n0} 옆판 체결')
    for (ru, rv), L, tag, x_end in ((RF, 15 if inner else 20, '앞', f(35.6)), (S['Rr'], 20 if inner else 25, '뒤', f(40.6))):
        if inner:
            fasten_nut(sh, Z(px, ru, rv), pf, f'{n0} {tag} 로커 핀 띄움'); base = px + 2.4 + L
            fasten_bolt(sh, pl(Z(px, ru, rv), (pf, 1.6)), pf, 4.0, f'{n0} {tag} 로커 핀 체결', nut=False, bolt_id=M10)
        else:
            base = px - L
            fasten_bolt(sh, pl(Z(px, ru, rv), (pf, 1.6)), pf, 1.6, f'{n0} {tag} 로커 핀 체결', nut=False)
        add_spacer(sh, Z(base, ru, rv), pf, L, f'{n0} {tag} 로커 핀', exp=ex(-10), note='수나사가 다리 쪽. 로커가 여기서 돈다')
        s_nut(sh, pl(Z(x_end, ru, rv), (O, 1.8)), O, f'{n0} {tag} 로커 핀 막음')
    A = S['A']
    for tag, g, anchor, t, x1, cu, lo, li, head_out in (('앞', f'F{j}_{tg}', A, S['tf'], F1, 20.0, 60.0, 50.0, False), ('뒤', f'R{j}_{tg}', S['C'], S['tr'], R1, -40.0, -50.0, -60.0, True)):
        P2 = lambda x, u, v: X(x, *add2(anchor, rot2((u, v), t)))
        fu, fv = (0.0, math.sin(t), -math.cos(t)), (0.0, math.cos(t), math.sin(t)); nfv = tuple(-c for c in fv)
        x0 = x1 - 1.6; nm = f'{n0} {tag}다리'; e0 = 40 if tag == '앞' else 54
        panel(sh, 'frame-mid-plastic', f'{nm} 판 (중 플라스틱)', P2(x1, cu, -5), fu, I, exp=ex(e0), group=g, note='크랭크 핀이 흔들고 로커가 길을 잡아 줌')
        for fx, bu, where in ((x1 + 1, lo, '바깥'), (x0, li, '안')):          # 두 기둥의 발을 모두 안쪽으로 꺾어 발판을 10 mm 비킴
            bracket(sh, 'l-frame-2x6', f'{nm} 기둥 {where} (L자 2×6)', P2(fx, bu, SOLE_V + 1.6), I, fv, exp=ex(e0 + (10 if where == '바깥' else -10), -10), group=g)
        panel(sh, 'frame-option-plastic', f'{nm} 살 (옵션 플라스틱)', P2(x1, (lo + li) / 2, -35), fu, I, exp=ex(e0), group=g, note='두 기둥 사이에 끼워 다리를 굵고 단단하게')
        for bu, out in ((lo, True), (li, False)):
            for bv, nn in ((-10.0, '기둥'), (-20.0, '기둥'), (-30.0, '살'), (-40.0, '살')):
                if head_out: fasten_bolt(sh, P2(x1 + (1 if out else 0), bu, bv), O, 2.6, f'{nm} {nn} 체결', group=g)
                else: fasten_bolt(sh, P2(x0 - (0 if out else 1), bu, bv), I, 2.6, f'{nm} {nn} 체결', group=g)
        for fx, bu, cx, pu, where in ((x1 + 1, lo, x1 - 8, lo + 5, '앞'), (x0, li, x0 - 9, li - 5, '뒤')):
            panel(sh, 'frame-option-plastic', f'{nm} 발판 {where} (옵션 플라스틱)', P2(cx, pu, SOLE_V), RT, fv, exp=ex(e0, -30), group=g, note='넓은 발바닥. 안쪽 발과 바깥쪽 발이 서로 비켜 감')
            for d in (4.0, 14.0): fasten_bolt(sh, P2(fx - d, bu, SOLE_V), nfv, 2.6, f'{nm} 발판 체결', group=g)
    for tag, g, B, R, x_in, xh, xo in (('앞', f'rf{j}_{tg}', S['Bf'], RF, 35.6, F1, 20), ('뒤', f'rr{j}_{tg}', S['Br'], S['Rr'], 40.6, 42.2, 70)):
        mid = ((B[0] + R[0]) / 2, (B[1] + R[1]) / 2); d = ((B[0] - R[0]) / RK, (B[1] - R[1]) / RK)
        panel(sh, 'frame-s4-plastic', f'{n0} {tag} 로커 (소4 플라스틱)', X(x_in, *mid), (0.0, d[1], -d[0]), O, exp=ex(xo), group=g, note='다리 판 끝을 둥글게 움직이게 잡음')
        hook(sh, f'{n0} {tag} 로커 관절 (후크 S35)', X(xh, *B), O, group=f'F{j}_{tg}' if tag == '앞' else f'R{j}_{tg}')
    hook(sh, f'{n0} 앞뒤 다리 관절 (후크 S35)', X(R1, *S['C']), O, group=f'F{j}_{tg}')

for sx, sd, tg in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    X = lambda x, u, v: W(x * sx, u, v)
    g = f'crank_{tg}'; A1, A2 = REST[tg + '1']['A'], REST[tg + '2']['A']; port = 'M2' if tg == 'R' else 'M1'
    dirv = lambda A: (0.0, A[1] / CR, -A[0] / CR)
    # 모터 A (안쪽, 축이 바깥) · 모터 B (바깥쪽, 축이 안쪽)
    for nm, post, back, inn in (('안쪽', POST_A, O, True), ('바깥', POST_B, I, False)):
        nb = tuple(-c for c in back)                               # 기둥에서 모터 쪽
        face = pl(X(post, 0, 0), (nb, 1.6)) if inn else X(post, 0, 0)
        for eu in (MOT_U + 25, MOT_U - 25):
            bracket(S2, 'l-frame-2x6', f'{sd} {nm} 모터 기둥 (L자 2×6)', X(post, eu, CH_B), back, DN, exp=(0, -20, 0))
            for h in ((45.0, 55.0) if inn else (115.0, 105.0)): chassis_bolt(S2, h * sx, eu, 1.0, f'{sd} {nm} 모터 기둥 체결')
            if inn:
                panel(S2, 'frame-option-pcb', f'{sd} 안쪽 모터 받침 판 (옵션 PCB)', X(post, eu + (5 if eu > 0 else -5), -10), UP, nb, exp=(-14 * sx, -20, 0), note='기둥을 두껍게 하고 모터 자리를 맞춤')
                fasten_bolt(S2, pl(X(post, eu, -15), (back, 1.0)), back, 2.6, f'{sd} 안쪽 모터 받침 판 체결')
            for bv in (-5.0, 5.0):
                if inn:        # 볼트 머리가 휠가이드 쪽, 서포트 수나사가 모터 귀를 지나 너트로
                    b0 = pl(X(post, eu, bv), (nb, 11.6))
                    fasten_bolt(S2, pl(X(post, eu, bv), (back, 1.0)), back, 2.6, f'{sd} 안쪽 모터 받침 체결', nut=False)
                    add_spacer(S2, b0, back, 10, f'{sd} 안쪽 모터 받침', nut_face=pl(b0, (nb, 2.4)), exp=tuple(c * 16 for c in nb))
                else:
                    b0 = X(post, eu, bv)
                    add_spacer(S2, b0, nb, 10, f'{sd} 바깥 모터 받침', nut_face=pl(b0, (back, 1.0)), exp=tuple(c * 16 for c in nb))
                    fasten_bolt(S2, pl(b0, (nb, 12.4)), nb, 2.4, f'{sd} 바깥 모터 귀 체결', nut=False)
        gx = GA if inn else GB
        ob = pl(X(gx, MOT_U, 0), (nb, 45.3))
        add(S2, 'dc-motor-130-rs', f'{sd} {nm} 모터 {port} (DC 130rpm)', pl(ob, (back, 16.5)), (33, 20, 40), BLACK, 'servo', '축이 바깥을 봄' if inn else '축이 안쪽을 봄. 두 모터가 한 크랭크축을 돌림',
            origin=ob, shaft=X(gx, 0, 0), up=back, xdir=BK, exp=tuple(c * 50 for c in nb), h='귀 구멍 4곳을 서포트 10에 볼트 3×6')
        A = A1 if inn else A2
        add(S2, 'wheel-guide-30-nylon', f'{sd} {nm} 크랭크 (휠가이드 Ø30)', pl(X(gx, 0, 0), (nb, 4)), (8, 30, 30), BLACK, 'disc', '모터 축에 끼움', axis=0,
            origin=X(gx, 0, 0), xdir=dirv(A), up=nb, exp=tuple(c * 20 for c in nb), group=g, h='모터 축에 끼우고 가운데 볼트 2.6×10')
        fasten_tapping(S2, X(gx, 0, 0), back, f'{sd} {nm} 크랭크 축 고정', group=g)
    # 핀 1 (안쪽 다리) → 가운데 휠가이드 → 핀 2 (바깥쪽 다리, 90° 앞섬)
    fasten_bolt(S2, X(GA - 2.7, *A1), I, 2.7, f'{sd} 핀 1 체결', nut=False, group=g)
    add_spacer(S2, X(PA, *A1), I, 10, f'{sd} 핀 1 안', exp=(10 * sx, 0, 0), group=g, note='축에서 10 mm. 안쪽 다리를 밀고 당기는 핀')
    add_spacer(S2, X(GM, *A1), I, 15, f'{sd} 핀 1 밖', exp=(20 * sx, 0, 0), group=g)
    fasten_nut(S2, X(GM + 2.7, *A1), I, f'{sd} 핀 1 끝', group=g)
    add(S2, 'wheel-guide-30-nylon', f'{sd} 가운데 크랭크 (휠가이드 Ø30)', X(GM + 4, 0, 0), (8, 30, 30), BLACK, 'disc', '두 핀을 90° 어긋나게 이음. 축 구멍은 비워 둠', axis=0,
        origin=X(GM, 0, 0), xdir=dirv(A1), up=O, exp=(30 * sx, 0, 0), group=g, h='두 구멍에 핀 1의 수나사와 핀 2의 볼트')
    fasten_bolt(S2, X(GM, *A2), I, 2.7, f'{sd} 핀 2 체결', nut=False, group=g)
    add_spacer(S2, X(PB_, *A2), I, 15, f'{sd} 핀 2 안', exp=(40 * sx, 0, 0), group=g, note='바깥쪽 다리를 미는 핀')
    add_spacer(S2, X(GB, *A2), I, 10, f'{sd} 핀 2 밖', exp=(50 * sx, 0, 0), group=g)
    fasten_nut(S2, X(GB + 2.7, *A2), I, f'{sd} 핀 2 끝', group=g)
    legs(sx, sd, tg, True); legs(sx, sd, tg, False)
    # 다리 안내대: 두 묶음 사이의 기둥 4개가 양쪽 띠를 함께 잡음
    for bu in (75.0, 25.0, -25.0, -75.0):
        bracket(S3, 'l-frame-2x6', f'{sd} 안내 기둥 (L자 2×6)', X(POST_G, bu, CH_B), I, DN, exp=(0, -30, 0))
        for h in (75.0, 65.0): chassis_bolt(S3, h * sx, bu, 1.0, f'{sd} 안내 기둥 체결')
        add_spacer(S3, X(POST_G - 1, bu, -15), I, 7, f'{sd} 안내 띠 받침 안', exp=(-10 * sx, -30, 0), note='수나사가 기둥을 지나 바깥 받침에 조여짐')
        add_spacer(S3, X(POST_G + 7, bu, -15), I, 7, f'{sd} 안내 띠 받침 밖', nut_face=X(POST_G + 8.6, bu, -15), exp=(10 * sx, -30, 0))
        fasten_bolt(S3, X(POST_G - 9.6, bu, -15), I, 1.6, f'{sd} 안내 띠 안 체결', nut=False)
    for cu, tag in ((50.0, '앞'), (-50.0, '뒤')):
        panel(S3, 'frame-m6-pcb', f'{sd} 안내 띠 안 {tag} (중6 PCB)', X(POST_G - 8, cu, -20), FR, I, exp=(-20 * sx, -44, 0), note='안쪽 다리가 바깥으로 눕는 것을 막음')
        panel(S3, 'frame-m6-pcb', f'{sd} 안내 띠 밖 {tag} (중6 PCB)', X(POST_G + 7, cu, -20), FR, O, exp=(20 * sx, -44, 0), note='바깥쪽 다리가 안으로 눕는 것을 막음')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 큰 다리 8개 (몸에 고정. 위로 꺾여 바깥으로 뻗은 거미 다리 모양)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
def arch(nm, fx, fu, dx, du, y0, base, e):
    """큰 다리: L자 2 → 120도 L자 2 (30도 위로) → 윗마디 중6 → 무릎 L자 2 → 아랫마디 중프레임 + 발끝 소7. base(q) = L자마다 바닥 볼트 [(거리, 판 두께, 너트)]"""
    D, T, y = (dx, 0.0, -du), (du, 0.0, dx), y0 + AXIS_Y; nD = tuple(-c for c in D)
    at = lambda h, q: pl(Yp(fx, fu, y + h), (T, q))
    for q in (-5.0, 5.0):
        corner(S5, f'{nm} 받침', at(0, q), nD, UP, base(q), [], exp=e(4, 20))
        w, n = bend(S5, f'{nm} 엉덩이', at(18, q), DN, D, [(4.0, 1.0), (14.0, 1.0)], [(4.0, 1.6), (14.0, 1.6)], exp=e(14, 26))
    f0 = at(18, 0); P_ = lambda s, h, k, q=0.0: pl(f0, (w, s), (n, h), (T, q)); nn = tuple(-c for c in n)       # nn = 무릎에서 아래로
    panel(S5, 'frame-m6-pcb', f'{nm} 윗마디 (중6 PCB)', P_(29, 0, 0), w, n, exp=e(24, 34))
    for q in (-5.0, 5.0): corner(S5, f'{nm} 무릎', P_(58, 0, 0, q), tuple(-c for c in w), nn, [F], [F], exp=e(34, 34))
    panel(S5, 'frame-mid-pcb', f'{nm} 아랫마디 (중프레임 PCB)', P_(58, -39, 0), nn, w, exp=e(48, 30))
    panel(S5, 'frame-s7-pcb', f'{nm} 발끝 (소7 68mm PCB)', P_(59.6, -93, 0), nn, w, exp=e(58, 20), note='끝이 가늘어지는 다리')
    for s in (-63.0, -73.0): fasten_bolt(S5, P_(61.2, s, 0), w, 3.2, f'{nm} 발끝 체결')
for sx, sd, tg in SIDES:
    for b, h, tag in ((20.0, (95.0, 85.0), '둘째'), (-30.0, (95.0, 85.0), '셋째')):
        for u in (b - 5, b + 5): USED.update(((x * sx, u) for x in h))
        arch(f'{sd} {tag} 다리', 99 * sx, b, sx, 0.0, BM_T, lambda q: [(14.0, 3.2, True)], lambda a, y: (a * sx, y, 0))
    for su, tag in ((1.0, '첫째'), (-1.0, '넷째')):
        # 37도 벌린 받침 판: 구멍 (−15, 5) · (15, −5)가 차체 구멍 (85, 65) · (115, 75)에 맞음
        dx, du = 0.8 * sx, 0.6 * su; c = (100.0 * sx, 70.0 * su); nx, nu = -0.6 * sx, 0.8 * su
        lp = lambda p, q, v: W(c[0] + dx * p + nx * q, c[1] + du * p + nu * q, v)
        panel(S5, 'frame-m6-pcb', f'{sd} {tag} 다리 받침 판 (중6 PCB)', lp(0, 0, BM_T), (dx, 0.0, -du), UP, exp=(20 * sx, 24, -14 * su), note='구멍 두 개로 37도 벌려 붙임')
        USED.update(((85.0 * sx, 65.0 * su), (115.0 * sx, 75.0 * su)))
        fasten_bolt(S5, lp(-15, 5, BM_T + 1.6), UP, 4.8, f'{sd} {tag} 다리 받침 판 체결', bolt_id=M10)
        base = lambda q, sx=sx, su=su: [(14.0, 1.6, True)] if q * (-1.0 if sx * su > 0 else 1.0) > 0 else [(14.0, 4.8, True)]
        arch(f'{sd} {tag} 다리', c[0] + dx * 29, c[1] + du * 29, dx, du, BM_T + 1.6, base, lambda a, y, dx=dx, du=du: (a * dx, y, -a * du))

# ═══════════════════════════════════════════════════════════════════════
# ── 06 배 (바닥 판 · CPU · 지붕 · 경사 옆판)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
D1 = BM_T + 40; D1T = D1 + 1.6      # 배 바닥 판 · 머리 윗판의 아랫면
D2 = D1T + 30; D2T = D2 + 1.6       # 배 지붕
DU = -50.0
for x in (-35.0, 35.0):
    for u in (-25.0, -65.0): USED.add((x, u)); add_spacer(S6, W(x, u, BM_T), UP, 40, '배 기둥', nut_face=W(x, u, CH_B), exp=(0, 30, 0)); fasten_bolt(S6, W(x, u, D1T), UP, 1.6, '배 바닥 체결', nut=False)
    for u in (5.0, -95.0): add_spacer(S6, W(x, u, D1T), UP, 30, '지붕 기둥', nut_face=W(x, u, D1), exp=(0, 60, 0)); fasten_bolt(S6, W(x, u, D2T), UP, 1.6, '지붕 체결', nut=False)
panel(S6, 'frame-main-plastic', '배 바닥 판 (메인 플라스틱 8×12)', W(0, DU, D1), BK, UP, exp=(0, 46, 0))
panel(S6, 'frame-main-plastic', '배 지붕 (메인 플라스틱 8×12)', W(0, DU, D2), BK, UP, exp=(0, 90, 0))
for x, u in ((25.0, -85.0), (-25.0, -85.0), (25.0, -15.0)):
    add_spacer(S6, W(x, u, D1T), UP, 10, 'CPU 받침', nut_face=W(x, u, D1), exp=(0, 52, 0))
    fasten_bolt(S6, W(x, u, D1T + 11.6), UP, 1.6, 'CPU 체결', nut=False)
add(S6, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', W(-2.5, -47.5, D1T + 16.75), (61, 13.5, 81), WHITE, note='배 속',
    origin=W(-2.5, -47.5, D1T + 10), xdir=FR, up=UP, exp=(0, 70, 0), h='받침 3개에 볼트 3×6')
panel(S6, 'battle-s', '등 무늬 (배틀무기 S)', W(0, DU + 2.5, D2T + 5), LT, UP, WHITE, exp=(0, 112, 0), note='거미 등의 무늬. 받침 4개로 지붕 볼트 위에 띄움')
for x in (-15.0, 15.0):
    for u in (-75.0, -15.0):
        add_spacer(S6, W(x, u, D2T), UP, 5, '등 무늬 받침', nut_face=W(x, u, D2), exp=(0, 100, 0))
        fasten_bolt(S6, W(x, u, D2T + 6.6), UP, 1.6, '등 무늬 체결', nut=False)
def flank(nm, edge, d, t, qs, pq, pid, hang, e):
    """지붕 가장자리에서 비스듬히(60도) 내려오는 옆판. edge = 지붕 아랫면 모서리, d = 바깥, t = 가장자리 방향, qs = L자 자리, pq = 판 가운데 자리"""
    di = tuple(-v for v in d); w = n = None
    for q in qs: w, n = bend(S6, f'{nm} 받침', pl(edge, (t, q)), di, DN, [(4.0, 1.6), (14.0, 1.6)], [(4.0, 1.6), (14.0, 1.6)], exp=tuple(v * 14 for v in e))
    out = []
    for q in pq:
        P_ = lambda s, h, k=0.0, q=q: pl(edge, (t, q + k), (w, s), (n, h))
        panel(S6, pid, f'{nm} (반판 PCB 6×8)' , P_(hang, 0), t if hang == 39 else w, n, exp=tuple(v * 40 for v in e)); out.append(P_)
    return w, n, out
for sx, sd, tg in SIDES:
    O = (sx, 0, 0)
    w, n, (P1, P2_) = flank(f'배 {sd} 옆판', W(39 * sx, DU, D2), O, FR, (-35.0, -15.0, 15.0, 35.0), (-30.0, 30.0), 'frame-half-pcb', 39, (sx, .6, 0))
    pid = 'battle-i' if sx > 0 else 'battle-j'
    Q = lambda k, s, h: pl(W(39 * sx, DU, D2), (FR, k), (w, s), (n, h))
    panel(S6, pid, f'배 {sd} 무늬 (배틀무기 {pid[-1].upper()})', Q(0, 44, 1.6), FR, n, WHITE, exp=(56 * sx, 30, 0), note='두 옆판을 이어 줌')
    for k in (-30.0, 30.0):
        for s in (34.0, 44.0): fasten_bolt(S6, Q(k, s, 3.2), n, 3.2, f'배 {sd} 무늬 체결')
w, n, (P1,) = flank('배 꽁무니', W(0, DU - 59, D2), BK, RT, (-15.0, 15.0), (0.0,), 'frame-half-pcb', 29, (0, .5, 1))
panel(S6, 'battle-u', '꽁무니 무늬 (배틀무기 U)', P1(39.5, 1.6), LT, n, WHITE, exp=(0, 30, 60))
for q in (-5.0, 5.0): fasten_bolt(S6, P1(24, 3.2, q), n, 3.2, '꽁무니 무늬 체결')
panel(S6, 'frame-mid-pcb', '배 앞막이 (중프레임 PCB)', W(0, DU + 59, D2 - 9), RT, FR, exp=(0, 60, -20))
for x in (-15.0, 15.0): corner(S6, '배 앞막이 받침', W(x, DU + 59, D2), BK, DN, [F], [N, F], exp=(0, 54, -10))

# ═══════════════════════════════════════════════════════════════════════
# ── 07 머리 (윗판 · 얼굴 · 눈 4 · 송곳니 2 · 적외선 센서)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
HU = 50.0; FU = HU + 29             # 얼굴 판 뒷면 u = 79
FV = D1 - 29                        # 얼굴 판 가운데 v
FO = FU + 1.6
for x in (-35.0, 35.0):
    for u in (25.0, 75.0): USED.add((x, u)); add_spacer(S7, W(x, u, BM_T), UP, 40, '머리 기둥', nut_face=W(x, u, CH_B), exp=(0, 20, -10)); fasten_bolt(S7, W(x, u, D1T), UP, 1.6, '머리 윗판 체결', nut=False)
panel(S7, 'frame-half-pcb', '머리 윗판 (반판 PCB 6×8)', W(0, HU, D1), FR, UP, exp=(0, 40, -10))
add(S7, 'bt-module', '블루투스 (블루투스 모듈)', W(6, 40, D1 - 4.75), (28, 9.5, 48), BLUE, note='머리 윗판 밑',
    origin=W(6, 40, D1), xdir=BK, up=DN, exp=(0, 20, 0), use='조종: 스마트폰 블루투스로 걷기와 돌기', h='구멍 2곳에 볼트 3×6 + 너트')
for u in (25.0, 55.0): fasten_bolt(S7, W(-5, u, D1 - 1.6), DN, 3.2, '블루투스 체결')
panel(S7, 'frame-half-pcb', '얼굴 (반판 PCB 6×8)', W(0, FU, FV), UP, FR, exp=(0, 0, -40))
for x in (-25.0, 25.0): corner(S7, '얼굴 받침', W(x, FU, D1), BK, DN, [F], [], exp=(0, 20, -20))
panel(S7, 'frame-mid-pcb', '턱 (중프레임 PCB)', W(0, FU, FV - 30), RT, BK, exp=(0, -20, -30), note='송곳니와 센서 아래쪽을 잡음')
for x in (-35.0, 35.0): fasten_bolt(S7, W(x, FO, FV - 25), FR, 3.2, '턱 체결')
for sx, sd, tg in SIDES:
    ex = 25.0 * sx
    add(S7, 'wheel-guide-40-yellow', f'큰 눈 {sd} (휠가이드 40 노랑)', W(ex, FO + 4.4, FV + 15), (40.6, 40.6, 8), YELLOW, 'disc', '큰 눈. 가운데 튀어나온 곳이 눈동자', axis=2,
        origin=W(ex, FO + 2.7, FV + 15), xdir=RT, up=BK, exp=(12 * sx, 0, -70), h='얼굴 구멍에 볼트 3×10 2개')
    for k in (-10.0, 10.0): fasten_bolt(S7, W(ex, FO + 3.0, FV + 15 + k), FR, 5.6 if k > 0 else 4.6, f'큰 눈 {sd} 체결', bolt_id=M10)
    # 이마: 중프레임 두 장을 앞의 소4 띠로 이음
    corner(S7, f'이마 받침 {sd}', W(5 * sx, FU, D1T), BK, UP, [N], [(14.0, 3.2, True)], exp=(0, 54, -20), keep_base=True)
    panel(S7, 'frame-s4-pcb', f'이마 띠 {sd} (소4 PCB)', W(5 * sx, FO, D1T + 19), UP, FR, exp=(0, 54, -56), note='이마 두 장을 하나로 이음')
    for v in (24.0, 34.0): fasten_bolt(S7, W(5 * sx, FO + 1.6, D1T + v), FR, 3.2, f'이마 띠 {sd} 체결')
    add(S7, 'wheel-guide-30-servo', f'작은 눈 {sd} (휠가이드 서보)', W(ex, FO + 4, D1T + 34), (30, 30, 8), WHITE, 'disc', '작은 흰 눈', axis=2,
        origin=W(ex, FO, D1T + 34), xdir=UP, up=FR, exp=(14 * sx, 50, -76), h='이마 구멍에 볼트 3×10 2개')
    for k in (-10.0, 10.0): fasten_bolt(S7, W(ex + k, FO + 2.7, D1T + 34), FR, 4.3, f'작은 눈 {sd} 체결', bolt_id=M10)
    # 송곳니: 턱 앞에 붙여 끝이 가운데로 휨
    lay = FU
    panel(S7, 'battle-t', f'송곳니 {sd} (배틀무기 T)', W(26.2 * sx, lay + (0 if sx > 0 else 1.6), FV - 35 - 25.4), (sx, 0, 0), FR if sx > 0 else BK, WHITE, exp=(16 * sx, -50, -30), note='안으로 휜 송곳니')
    for x in (25.0, 35.0): fasten_bolt(S7, W(x * sx, FO, FV - 35), FR, 3.2, f'송곳니 {sd} 체결')
    # 볼: 윗판 옆에서 비스듬히 내려오는 판
    di = (-sx, 0, 0); ed = W(39 * sx, 45, D1)
    for u in (35.0, 55.0): w, n = bend(S7, f'볼 {sd} 받침', W(39 * sx, u, D1), di, DN, [(4.0, 1.6), (14.0, 1.6)], [(4.0, 3.2), (14.0, 3.2)], exp=(10 * sx, 30, 0))
    ed = W(39 * sx, HU, D1)
    for u in (-15.0, 5.0):
        panel(S7, 'frame-s4-pcb', f'볼 {sd} 이음 띠 (소4 PCB)', pl(ed, (w, 19), (FR, u)), w, n, exp=(22 * sx, 24, 0))
        for q in (24.0, 34.0): fasten_bolt(S7, pl(ed, (w, q), (FR, u), (n, 3.2)), n, 3.2, f'볼 {sd} 체결')
    for q in (9.0, 29.0): panel(S7, 'frame-m6-pcb', f'볼 {sd} (중6 PCB)', pl(ed, (w, q), (n, 1.6)), FR, n, exp=(34 * sx, 20, 0), note='머리 옆을 비스듬히 감쌈')
for v in (9.0, 29.0): panel(S7, 'frame-mid-pcb', '이마 (중프레임 PCB)', W(0, FU, D1T + v), RT, FR, exp=(0, 54, -40))
# 적외선 센서: 턱 앞, 송곳니 사이. 위쪽 구멍 두 개로 붙임
SV_ = FV - 36
add(S7, 'sensor-ir-tr', '적외선 센서 (적외선 센서 보드 TR)', W(5, FO + 14.5, SV_), (48, 28, 9), GREEN, note='앞을 봄',
    origin=W(5, FO + 10, SV_), xdir=RT, up=FR, exp=(0, -10, -90), use='앞을 막은 물체를 알아채고 피하기 동작을 시작한다', h='서포트 2개 위에 볼트 3×6')
for x in (-15.0, 25.0):
    add_spacer(S7, W(x, FO, FV - 25), FR, 10, '센서 받침', nut_face=W(x, FU - 1.6, FV - 25), exp=(0, -10, -60))
    fasten_bolt(S7, W(x, FO + 11.6, FV - 25), FR, 1.6, '센서 체결', nut=False)

def under_plate(x, u):
    """비스듬한 다리 받침 판(중6) 밑이나 바로 옆이라 볼트 머리가 닿는 자리"""
    dx, du = abs(x) - 100, abs(u) - 70
    return abs(.8 * dx + .6 * du) < 29 + 3.5 and abs(-.6 * dx + .8 * du) < 9 + 3.5
# 가로 보: 다른 부품이 쓰지 않은 구멍으로 메인과 옆 차체에 조임
for sx, sd, tg in SIDES:
    for b in BEAMS:
        for lo, hi, n in ((5, 55, 2), (65, 115, 2)):
            free = [(x * sx, b + d) for x, d in ((hi, -5), (lo + 20, 5), (hi, 5), (lo, -5), (lo + 10, 5), (hi - 10, -5), (hi - 10, 5), (lo + 20, -5)) if (x * sx, b + d) not in USED and lo <= x <= hi and not under_plate(x * sx, b + d)]
            for x, u in free[:n]: chassis_bolt(S1, x, u, 0, f'가로 보 {sd} 체결')
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['sensor-ir-tr'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'battle-t': 3.5, 'battle-u': 9, 'bolt-m26x10': 0.7,
    'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m16-pcb': 10,
    'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-mid-pcb': 5, 'frame-mid-plastic': 6, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4,
    'frame-s4-pcb': 1, 'frame-s4-plastic': 0.9, 'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'nut-m3': 0.4,
    's-hook-35': 0.5, 's-nut-blue': 0.5, 'sensor-ir-tr': 9, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
PM = [(part_mass(p), *p['c']) for p in P]      # 배터리케이스 125 g는 건전지 4개를 넣은 무게
_M = sum(q[0] for q in PM); _cg = [sum(q[0] * q[i] for q in PM) / _M for i in (1, 2, 3)]
FULL_G = _M
LEG_G = sum(part_mass(p) for p in P if p.get('group') and p['group'][:2] in ('F1', 'R1', 'F2', 'R2')) / 8
WALK = dict(tilt=2.6, go=(49, 73), yaw=(19, 35), bob=2.9)      # /mnt/project-files/spider/wip/walk.mjs: 좌우 박자 12가지 × 한 바퀴를 셈한 값
SPEED = 130 / 60 * WALK['go'][0] / 1000

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 1)', None)),
    ('01', ('차체 (메인 PCB 2장 · 옆 차체 · 가로 보 · 배터리 2)', S1)),
    ('02', ('크랭크축 (모터 4 · 휠가이드 6 · 핀 4)', S2)),
    ('03', ('안쪽 걷는 다리 4 · 안내대', S3)),
    ('04', ('바깥쪽 걷는 다리 4', S4)),
    ('05', ('큰 다리 8', S5)),
    ('06', ('배 (CPU · 지붕 · 옆판)', S6)),
    ('07', ('머리 (눈 4 · 송곳니 2 · 적외선 센서)', S7)),
    ('08', ('걸음 네 장면 · 좌우 따로 돌리기 · 피하기 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 안쪽 · 바깥 모터 (DC 130rpm × 2)', 'dc-motor-130-rs', '왼쪽 다리 4개. 마주 보므로 한 개는 전선을 뒤집어 같은 쪽으로 돌게'),
    ('M2', '오른쪽 안쪽 · 바깥 모터 (DC 130rpm × 2)', 'dc-motor-130-rs', '오른쪽 다리 4개. 마찬가지로 한 개는 전선을 뒤집음'),
    ('IN1', '적외선 센서', 'sensor-ir-tr', '앞을 막은 물체를 알아채면 멈추기 → 뒤로 → 돌기'),
    ('UART', '블루투스 모듈', 'bt-module', '머리 속 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 밑 가운데 · 배 속'),
]

CHANGES = [
    ('크기', '340 × 225 × 185', '438 × 321 × 201. 큰 다리가 위로 솟았다가 바깥으로 길게 내려와 거미다운 모습이 됨'),
    ('큰 다리', '윗마디만 장식', '몸에 고정한 큰 다리 8개. 앞뒤 한 쌍은 37도 벌림. 걷는 다리 8개는 몸 밑에 따로 있음'),
    ('배터리', '차체 위 가운데 2개', '차체 밑 가운데와 차체 위 뒤쪽에 하나씩'),
    ('안쪽 묶음 옆판', '모터 A 쪽 x 51', 'x 41. 안쪽 · 바깥 옆판 모두 중16 PCB'),
    ('무게', '1.69 kg', '2.13 kg (건전지 포함). 실물에서 힘이 모자라면 큰 다리 끝부터 가볍게'),
    ('피하기 실험', '벽 앞에서 뒤로 1바퀴', '폭 20 cm 안쪽 상자 앞에서 뒤로 3바퀴. 큰 다리가 길어져 도는 데 더 넓은 자리가 필요함'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'cpu-board-8m', 'bt-module', 'sensor-ir-tr')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.6 모터 힘', '한쪽마다 DC 모터 2개가 크랭크축 하나를 양 끝에서 돌림 (모두 4개)', True),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '적외선 1개: 앞을 막은 물체를 알아채고 피함', bom['sensor-ir-tr'] == 1),
    ('10.7 움직임', '한 바퀴 (10° 간격, 왼쪽과 오른쪽 모두): check-overlap --sweep', True),
    ('걷기', f"좌우 박자 12가지 모두 섬 · 기울기 {WALK['tilt']:.1f}° 안 · 한 바퀴 {WALK['go'][0]:.0f}~{WALK['go'][1]:.0f} mm", True),
    ('5.2 후크 S35', '12개. 모두 맞닿은 2장', bom['s-hook-35'] == 12),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'거미 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f"걷는 다리 8개 · 크랭크 한 바퀴에 {WALK['go'][0]:.0f}~{WALK['go'][1]:.0f} mm · 센서 1개",
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '걸음 네 장면 · 좌우 따로 돌리기 · 피하기 실험', f'크랭크 반지름 {CR:.0f} mm · 두 핀 사이 {PH:.0f}°')
    sv.text(40, 96, '① 오른쪽 다리 4개 (오른쪽 = 앞). 진한 색 = 안쪽 다리(핀 1), 흐린 색 = 바깥쪽 다리(핀 2), 빨강 = 크랭크', 12, '#1d2230', 700)
    S = 1.35
    for k, deg in enumerate((0, 90, 180, 270)):
        ox, oy = (200 if k % 2 == 0 else 560), 220 + (k // 2) * 220
        X, Y = (lambda u: ox + u * S), (lambda v: oy - v * S)
        line = lambda a, b, col, w: sv.add(f'<line x1="{X(a[0]):.1f}" y1="{Y(a[1]):.1f}" x2="{X(b[0]):.1f}" y2="{Y(b[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        line((-120, -AXIS_Y), (120, -AXIS_Y), '#1d2230', 1.2)
        for off, cf, cr, w0 in ((PH, '#a9dcc0', '#b3cbef', 7), (0, '#2fae67', '#2f6fd0', 7)):
            T = solve_side(deg + off)
            for a, tt, B, R, sg, col in (('A', 'tf', T['Bf'], RF, 1, cf), ('C', 'tr', T['Br'], T['Rr'], -1, cr)):
                q = lambda u, v: add2(T[a], rot2((u, v), T[tt]))
                line(T[a], B, col, w0); line(q(sg * 55, 0), q(sg * 55, SOLE_V), col, w0); line(q(sg * 55 - 20, SOLE_V), q(sg * 55 + 20, SOLE_V), col, 5)
                line(R, B, '#e0a800' if off == 0 else '#f0dc9a', 5)
            line((0, 0), T['A'], '#c8202b' if off == 0 else '#e79aa0', 5)
        sv.text(ox, oy + 118, f'크랭크 {deg}°', 11.5, '#1d2230', 700, 'middle')
    y = 630
    sv.text(40, y, '② 피하기 실험: 앞이 막혔을 때 어떤 순서로 움직여야 빠져나올까? (머리 앞 상자를 센서가 30 mm에서 알아챈 경우)', 12, '#1d2230', 700); y += 30
    for q, s_ in zip((50, 300, 470), ('순서', '돌기 전 센서 앞 빈 곳', '결과')): sv.text(q, y, s_, 10.5, '#6b7280')
    y += 22
    for row in (('멈추기 → 돌기', '30 mm', '큰 앞다리가 상자를 침'), ('멈추기 → 뒤로 1바퀴 → 돌기', f"{30 + WALK['go'][0]:.0f} mm 이상", '아직 모자람 (약 171 mm 필요)'), ('멈추기 → 뒤로 3바퀴 → 돌기', f"{30 + 3 * WALK['go'][0]:.0f} mm 이상", '돌아서 빠져나옴')):
        for q, s_ in zip((50, 300, 470), row): sv.text(q, y, s_, 11)
        y += 22
    sv.text(50, y, '실물로 해 봅니다. 돌 때 큰 다리 끝이 반지름 약 269 mm의 원을 그립니다. 넓은 벽은 다리 끝(센서보다 63 mm 앞)이 먼저 닿으니 폭 20 cm 안쪽 상자로 합니다.', 10.5, '#6b7280')
    x, y = 780, 110
    for head, lines in (
        ('③ 왜 다리가 8개일까', ('한쪽에 앞뒤 다리 두 벌이 있고, 두 벌은 크랭크 4분의 1바퀴씩 어긋난다', '어느 순간에도 땅을 딛는 발이 있어 좌우 박자가 달라도 선다', f"몸 기울기는 {WALK['tilt']:.1f}° 안쪽")),
        ('④ 좌우를 따로 돌리면', (f"둘 다 앞으로: 크랭크 한 바퀴에 {WALK['go'][0]:.0f}~{WALK['go'][1]:.0f} mm 앞으로", f"서로 반대로: 한 바퀴에 {WALK['yaw'][0]:.0f}~{WALK['yaw'][1]:.0f}° 제자리에서 돎", '좌우 박자는 맞추지 않아도 된다')),
        ('⑤ 왜 두 핀이 90°일까', ('두 핀과 축이 삼각형이라 축이 접히지 않는다', '180°로 달면 세 점이 한 줄이 되어 힘이 잘 전해지지 않는다', '모터 두 개가 양 끝에서 함께 돌린다')),
        ('⑥ 꼭 지킬 것', ('가운데 휠가이드를 잇기 전에 두 모터를 따로 돌려 같은 쪽으로 도는지 확인', '핀 1을 가운데 휠가이드 구멍에, 핀 2를 옆 구멍(90°)에 단다', '로커와 후크는 손으로 돌려 가볍게 움직이는지 본다')),
        ('⑦ 적외선 센서', ('턱 앞에서 앞을 본다. 알아채는 거리는 실물로 재어 프로그램에 넣는다', '알아채면 멈추기 → 뒤로 → 돌기 → 다시 앞으로')),
        ('⑧ 무게', (f'건전지까지 약 {FULL_G:.0f} g. 무게중심은 가운데에서 {abs(_cg[2]):.0f} mm {"뒤" if _cg[2] > 0 else "앞"}', '셈한 값이다. 실물에서 힘이 모자라면 큰 다리 끝(소7 68mm)부터 떼어 가볍게 한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 22
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 19
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 0 · 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/spider/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/spider_blueprint.py` · 검사: `node tools/check-rules.mjs spider` · `node tools/check-overlap.mjs spider --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('다리 링크 치수, 두 핀 90°, 한쪽에 모터 두 개가 크랭크축 하나를 양 끝에서 돌리는 방법은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f"| 걷기 (M1 · M2) | 크랭크 한 바퀴에 {WALK['go'][0]:.0f}~{WALK['go'][1]:.0f} mm · 제자리 돌기 {WALK['yaw'][0]:.0f}~{WALK['yaw'][1]:.0f}° |")
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f"건전지까지 약 {FULL_G:.0f} g이고, 무게중심은 크랭크 축에서 {abs(_cg[2]):.0f} mm {'뒤' if _cg[2] > 0 else '앞'}, 높이 {_cg[1]:.0f} mm입니다. 이 값으로 좌우 박자 12가지의 한 바퀴를 모두 셈해 넘어지는 자세가 없음을 확인했습니다. 가운데 휠가이드를 잇기 전에 두 모터를 따로 돌려 같은 쪽으로 도는지 확인합니다.")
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
open(os.path.join(SHEETS, '08.svg'), 'w', encoding='utf-8').write(make_motion())
open(os.path.join(SHEETS, '09.svg'), 'w', encoding='utf-8').write(make_wiring())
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
    'walk': {'axisY': AXIS_Y, 'r': CR, 'c': CP, 'k': RK, 'R': list(RF), 'coff': list(COFF), 'restDeg': REST_R, 'delta': REST_L - REST_R, 'pin2': PH},
    'sole': {'fx': 55, 'fz': -SOLE_V, 'len': 40, 'wid': 40, 'head': 1.8, 'xf1': round(PA + 1.6 - 8.5, 2), 'xr1': round(PA + 3.2 - 8.5, 2), 'xf2': round(PB_ + 8.5, 2), 'xr2': round(PB_ - 1.6 + 8.5, 2)},
    'cgFull': [round(v, 1) for v in _cg], 'fullG': round(FULL_G), 'gait': WALK,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['s-hook-35', 'frame-mid-plastic'], ['s-hook-35', 'frame-s4-plastic'], ['support-spacer', 'frame-s4-plastic'],
        ['support-spacer', 'wheel-guide-30-nylon'],     # 서포트 밑동이 휠가이드의 너트 자리(육각 테두리)에 들어앉음
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'spider'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'spider', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 거미 로봇 조립 데이터 — tools/spider_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'거미 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · 건전지 포함 {FULL_G:.0f} g CG {[round(v, 1) for v in _cg]} · 축 {AXIS_Y}')
