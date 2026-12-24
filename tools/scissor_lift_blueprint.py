# 고소작업차 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/scissor-lift/1단계_구조설계.md
#   배우는 것 = X자 링크 (초등 4학년). 서보 하나가 X자 두 층을 펴서 발판을 수평으로 올린다. 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/scissor_lift_blueprint.py → scissor-lift/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/scissor-lift/assembly.js
#        검사: node tools/check-rules.mjs scissor-lift · node tools/check-overlap.mjs scissor-lift --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'scissor-lift')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G [흰색]',
    'battle-i': '배틀무기 I [흰색]',
    'battle-j': '배틀무기 J [흰색]',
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
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '고소작업차 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
TOP = 29.4                  # 차체 윗면
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE = 40.0
WHEEL_Z = 60.0
WZ_F, WZ_R = -60.0, 60.0
DB = MF_T + 25              # 55.4 갑판 아랫면 (폭 78이라 모터 받침 안쪽)
DT = DB + 1.6               # 57.0 갑판 윗면
AY, AZ = DT + 20.6, -50.0   # 77.6 · -50 고정 축 = 서보 축
XI, XO = 29.0, 30.6         # X자 막대 안쪽 면 · 바깥쪽 면이 시작하는 x (좌우 대칭, 두께 1.6씩)
GF = XI - 1.6               # 27.4 서보 휠가이드 면
BL = 100.0                  # 막대의 핀 간격 (가운데 핀은 50)
SV_MIN, SV_MAX, REST = 12.0, 52.0, 12.0     # 서보 = 돌리는 막대 각도 (0° = 수평). 조립 자세 = 내린 자세
HANG = 15.6                 # 위쪽 핀에서 발판 아랫면까지
VC = DB - 9                 # 46.4 앞판 · 뒤판 가운데 y
def link(a):
    """각도 a°일 때 핀 자리 (y, z). A = 고정 축, M1 · M2 = 가운데 핀, F1 · R1 = 1층 위 앞 · 뒤, F2 · R2 = 2층 위 앞 · 뒤, R0 = 아래 원판"""
    h, w = BL * math.sin(a * DEG), BL * math.cos(a * DEG)
    q = lambda k, z: (AY + h * k, AZ + w * z)
    return dict(A=q(0, 0), R0=q(0, 1), M1=q(0.5, 0.5), F1=q(1, 0), R1=q(1, 1), M2=q(1.5, 0.5), F2=q(2, 0), R2=q(2, 1))
K = link(REST)
PY = K['F2'][0] + HANG      # 발판 아랫면 (조립 자세)
PT = PY + 1.6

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
            h='차체 윗면에 볼트 3×6 + 너트 (x ±35 · ±45 구멍은 기둥이 같이 조임)')
        for bx in (55,):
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

for bz, tag in ((-40.0, '앞'), (40.0, '뒤')):
    add(S1, 'battery-case-4aa', f'{tag} 배터리 (배터리케이스 AA 4개)', (0, BOT - 9.4, bz), (58, 18.8, 79.6), BLACK, note='차체 밑에 거꾸로. 무게중심을 낮춤',
        origin=(0, BOT, bz), xdir=BK, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트 (안쪽 2곳은 이음 판과 같이 조임)')
    for ez in (bz - 35.0, bz + 35.0):
        t = 1.6 if abs(ez) < 10 else 0.0
        for ex in (-15.0, 15.0): fasten_bolt(S1, (ex, TOP + t, ez), UP, 4.1 + t, f'{tag} 배터리 귀 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 갑판 · 서보 · 고정 축
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
U1, D1, U2, D2, PL = 'up1', 'dn1', 'up2', 'dn2', 'lift'
panel(S3, 'frame-main-pcb', '갑판 뒤 (메인 PCB 8×12)', (0, DB, 20), BK, UP, exp=(0, 30, 14), note='긴 쪽이 앞뒤. 아래 원판이 이 위를 미끄러짐')
panel(S3, 'frame-half-pcb', '갑판 앞 (반판 PCB 6×8)', (0, DB, -70), BK, UP, exp=(0, 30, -14))
panel(S3, 'frame-mid-pcb', '갑판 이음 판 (중프레임 PCB)', (0, DB - 1.6, -40), RT, UP, exp=(0, 20, 0))
for x in (-35.0, 35.0):
    for z in (-45.0, -35.0): fasten_bolt(S3, (x, DT, z), UP, 3.2, '갑판 이음 판 체결')
    for z in (-75.0, -25.0, 25.0, 75.0):
        add_spacer(S3, (x, MF_T, z), UP, 25, '갑판 기둥', nut_face=(x, BOT, z), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        fasten_bolt(S3, (x, DT, z), UP, 1.6, '갑판 체결', nut=False)
add(S3, 'bt-module', '블루투스 (블루투스 모듈)', (0, DB - 4.75, 44), (48, 9.5, 28), BLUE, note='갑판 뒤쪽 밑 · 구멍 (±5, 55). 아래 원판이 지나는 길을 비움',
    origin=(0, DB, 44.0), xdir=RT, up=DN, exp=(0, -16, 0), use='조종: 스마트폰 블루투스로 주행 · 발판 올리기', h='구멍 2곳에 볼트 3×6 + 너트')
for bx in (-5.0, 5.0): fasten_bolt(S3, (bx, DB - 1.6, 55.0), DN, 3.2, '블루투스 체결')
for z in (AZ - 15, AZ + 35):
    panel(S3, 'frame-s4-pcb', '서보 받침 띠 (소4 PCB)', (0, DT, z), RT, UP, exp=(0, 40, 0), note='서보 축을 아래 원판 가운데와 같은 높이로')
    bracket(S3, 'l-frame-2x6', '서보 기둥 (L자 2×6)', (9, DT + 1.6, z), LT, UP, exp=(14, 48, 0))
    fasten_bolt(S3, (-5, DT + 2.6, z), UP, 4.2, '서보 기둥 발 체결')
    panel(S3, 'frame-s3-pcb', '서보 귀 받침 띠 (소3 PCB)', (GF - 21, AY + 5, z), UP, RT, exp=(8, 48, 0))
    for dy in (-5.0, 5.0): fasten_bolt(S3, (GF - 23.4, AY + dy, z), LT, 5.0, '서보 귀 체결', bolt_id='bolt-m3x10')
add(S3, 'servo-digital', '올리기 서보 OUT1 (서보모터)', (GF - 28.5, AY, AZ + 10), (33, 20, 40), BLACK, 'servo', '축이 오른쪽(+X)을 봄. X자 두 개 사이에 뉨',
    origin=(GF - 45, AY, AZ + 10), shaft=(GF - 4.8, AY, AZ), up=RT, xdir=BK, exp=(-20, 48, 0), h='귀 구멍 4곳을 기둥 구멍에 볼트 3×10 + 너트')
panel(S3, 'frame-m6-pcb', '고정 축 받침 판 (중6 PCB)', (-20, DT + 5, AZ), BK, UP, exp=(0, 44, 0), note='가운데 구멍 줄이 서보 축과 같은 z')
for z in (AZ - 15, AZ + 15):
    add_spacer(S3, (-25, DT, z), UP, 5, '고정 축 받침 기둥', nut_face=(-25, DB - (1.6 if z > AZ else 0), z), exp=(0, 36, 0))
    fasten_bolt(S3, (-25, DT + 6.6, z), UP, 1.6, '고정 축 받침 판 체결', nut=False)
corner(S3, '고정 축 받침', (-XI, DT + 6.6, AZ), RT, UP, [N, F], [], exp=(-10, 52, 0), keep_base=True)
hook(S3, '고정 축 핀 (후크 S35)', (-XI + 1, AY, AZ), RT)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 X자 링크 (막대 8 · 좌우 묶음 · 미끄럼 원판 4)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
def bar(name, sx, outer, p4, p14, group, note=''):
    """소12 막대. p4 = 끝이 짧은 쪽 핀, p14 = 끝이 긴 쪽 핀 (y, z). 구멍 −55 · −5 · 45를 씀"""
    xd = (0.0, (p14[0] - p4[0]) / BL, (p14[1] - p4[1]) / BL)
    c = tuple(p4[i] + xd[i + 1] * 55 for i in (0, 1))
    panel(S4, 'frame-s12-pcb', f'{name} (소12 PCB)', ((XO if outer else XI) * sx, *c), xd, (sx, 0, 0), exp=(20 * sx if outer else 8 * sx, 80, 0), group=group, note=note)
SU, CU = math.sin(REST * DEG), math.cos(REST * DEG)
neg = lambda v: tuple(-q for q in v)
UX, UN = (0.0, SU, CU), (0.0, CU, -SU)      # 돌리는 막대 방향 · 막대에 수직(위)
def ub(x, r, v=0.0): return (x, AY + r * SU + v * CU, AZ + r * CU - v * SU)     # 돌리는 막대 좌표: r = 축에서 뒤로, v = 위로
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    panel(S4, 'frame-m16-pcb', f'돌리는 막대 {sd} (중16 PCB)', ub(XI * sx, 65), UX, O, exp=(8 * sx, 70, 0), group=U1, note='셋째 구멍 −65가 축, −15가 가운데 핀, 35가 끝 핀')
    bar(f'1층 막대 {sd}', sx, True, K['F1'], K['R0'], D1, '아래 끝에 미끄럼 원판')
    bar(f'2층 안쪽 막대 {sd}', sx, False, K['F1'], K['R2'], U2, '위 끝에 미끄럼 원판')
    bar(f'2층 바깥 막대 {sd}', sx, True, K['F2'], K['R1'], D2)
    for pn, g, nm in (('M1', U1, '1층 가운데'), ('R1', U1, '1층 뒤 위'), ('F1', D1, '1층 앞 위'), ('M2', U2, '2층 가운데'), ('F2', PL, '발판 앞')):
        hook(S4, f'{nm} 핀 {sd} (후크 S35)', (XI * sx, *K[pn]), I, g)
    # 좌우 묶음 L자
    for rr in (130, 140): corner(S4, f'좌우 묶음 받침 {sd}', ub(XI * sx, rr, 9), I, neg(UN), [F], [F], exp=(0, 74, 0), group=U1)
panel(S4, 'frame-m6-pcb', '좌우 묶음 판 (중6 PCB)', ub(0, 135, 9), RT, UN, exp=(0, 60, 0), group=U1, note='좌우 돌리는 막대를 한 몸으로 묶음')
add(S4, 'wheel-guide-30-servo', '올리기 허브 (휠가이드 서보)', (GF - 4, AY, AZ), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=(GF, AY, AZ), xdir=UX, up=LT, exp=(0, 70, 0), group=U1, h='서보 출력축에 끼움')
panel(S4, 'frame-s3-pcb', '허브 받침 띠 (소3 PCB)', ub(GF, 0), UX, RT, exp=(4, 70, 0), group=U1)
for r in (-10.0, 10.0): fasten_bolt(S4, ub(XO, r), RT, 5.6, '올리기 허브 체결', bolt_id='bolt-m3x10', group=U1)
fasten_tapping(S4, ub(XO, 0), RT, '올리기 서보 축 고정', group=U1)
# 미끄럼 원판: 휠가이드를 막대 끝에 볼트 두 개로 고정한다. 돌지 않고 둥근 테두리가 미끄러진다 (축 없음, 규칙 2.7).
#   원판 가운데 = 핀 자리라서 막대가 기울어도 바닥까지 늘 반지름이고, 발판 높이가 그대로다
def along(p, q): return (0.0, (q[0] - p[0]) / BL, (q[1] - p[1]) / BL)
D1X, U2X = along(K['F1'], K['R0']), along(K['F1'], K['R2'])
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    pt = lambda x, pn, d, r: (x * sx, K[pn][0] + d[1] * r, K[pn][1] + d[2] * r)
    add(S4, 'wheel-guide-40-yellow', f'아래 원판 {sd} (휠가이드 Ø40)', pt(16.75, 'R0', D1X, 0), (8.3, 40, 40), YELLOW, 'disc', '갑판 위를 미끄러짐', axis=0,
        origin=pt(15.3, 'R0', D1X, 0), xdir=D1X, up=I, exp=(-6 * sx, 60, 20), group=D1, h='서포트 두 개에 너트로 고정. 돌지 않음')
    for r in (-10.0, 10.0):
        add_spacer(S4, pt(15.6, 'R0', D1X, r), O, 15, f'아래 원판 기둥 {sd}', nut_face=pt(12.6, 'R0', D1X, r), exp=(4 * sx, 60, 20), group=D1)
        fasten_bolt(S4, pt(XO + 1.6, 'R0', D1X, r), O, 1.6, f'아래 원판 기둥 {sd} 체결', nut=False, group=D1)
    add(S4, 'wheel-guide-30-nylon', f'위 원판 {sd} (휠가이드 Ø30)', pt(24.85, 'R2', U2X, 0), (8.3, 30, 30), BLACK, 'disc', '발판 밑을 미끄러짐', axis=0,
        origin=pt(XI - 0.3, 'R2', U2X, 0), xdir=U2X, up=I, exp=(-6 * sx, 100, 20), group=U2, h='막대 안쪽 면에 볼트 3×10 두 개와 너트로 고정. 돌지 않음')
    for r in (-10.0, 10.0): fasten_bolt(S4, pt(XO, 'R2', U2X, r), O, 4.6, f'위 원판 {sd} 체결', bolt_id='bolt-m3x10', group=U2)
# 누름판: 서보가 뒤쪽 막대를 들 때 앞쪽 무게가 아래 원판을 위로 민다(약 160 ~ 190 g). 원판 위 1.4에서 막는다
for x in (-5.0, 5.0):
    for z in (-5.0, 65.0):
        add_spacer(S3, (x, DT, z), UP, 35, '누름판 기둥 아래', nut_face=(x, DB, z), exp=(0, 40, 0))
        add_spacer(S3, (x, DT + 35, z), UP, 7, '누름판 기둥 위', exp=(0, 50, 0))
        fasten_bolt(S3, (x, DT + 43.6, z), UP, 1.6, '누름판 체결', nut=False)
panel(S3, 'frame-m-pcb', '누름판 (중판 PCB 4×8)', (0, DT + 42, 30), BK, UP, exp=(0, 60, 0), note='아래 원판이 위로 들리지 않게 막음')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 발판 (바닥 · 난간 · 앞 고정)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
PZ = -5.0
panel(S5, 'frame-main-plastic', '발판 바닥 (메인 플라스틱)', (0, PY, PZ), BK, UP, exp=(0, 130, 0), group=PL, note='늘 수평으로 오르내림')
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    panel(S5, 'frame-option-pcb', f'발판 고리 받침 판 {sd} (옵션 PCB)', (20 * sx, PY - 1.6, AZ + 5), BK, UP, exp=(0, 120, 0), group=PL)
    panel(S5, 'frame-option-pcb', f'발판 고리 판 {sd} (옵션 PCB)', (XI * sx, PY - 10.6, AZ + 5), BK, O, exp=(8 * sx, 110, 0), group=PL, note='X자 맨 위 앞 핀이 걸리는 판')
    for z in (AZ - 10, AZ + 10):
        bracket(S5, 'l-frame-2x1', f'발판 고리 받침 {sd} (L자 2×1)', (XI * sx, PY - 1.6, z), I, DN, exp=(0, 114, 0), group=PL)
        fasten_bolt(S5, (15 * sx, PY - 2.6, z), DN, 4.2, f'발판 고리 받침 {sd} 체결', group=PL)
        fasten_bolt(S5, (XO * sx, PY - 5.6, z), O, 2.6, f'발판 고리 판 {sd} 체결', group=PL)
    panel(S5, 'battle-g', f'난간 {sd} (배틀무기 G)', (39 * sx, PT + 19, PZ), BK, O, WHITE, exp=(30 * sx, 140, 0), group=PL)
    for z in (-20.0, 30.0): corner(S5, f'난간 받침 {sd}', (39 * sx, PT, z), I, UP, [N], [F], exp=(12 * sx, 136, 0), group=PL)
    for z, d, tag in ((-64.0, BK, '앞'), (54.0, FR, '뒤')): corner(S5, f'{tag} 난간 받침', (35 * sx, PT, z), d, UP, [N], [F], exp=(0, 136, -8 if d == BK else 8), group=PL)
for z, d, tag in ((-64.0, FR, '앞'), (54.0, BK, '뒤')): panel(S5, 'frame-s8-pcb', f'{tag} 난간 (소7 78mm PCB)', (0, PT + 14, z), RT, d, exp=(0, 140, 30 * d[2]), group=PL)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 앞 상자 · 옆 발디딤 · 바퀴 덮개
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
ZF, ZR = -99.0, 80.6        # 앞판 · 뒤판 안쪽 면
FY = VC + 39                # 85.4 바퀴 덮개 · 앞 덮개 아랫면
panel(S6, 'frame-main-pcb', '앞판 (메인 PCB 8×12)', (0, VC, ZF), RT, FR, exp=(0, 0, -40))
for x in (-25.0, 25.0):
    corner(S6, '앞판 받침', (x * 0.6, DB, ZF), BK, DN, [F], [N, F], exp=(0, 0, -16))
    corner(S6, '앞 덮개 받침', (x, FY, ZF), BK, DN, [F], [N, F], exp=(0, 20, -16))
panel(S6, 'frame-mid-pcb', '앞 덮개 (중프레임 PCB)', (0, FY, -90), RT, UP, exp=(0, 40, -16))
panel(S6, 'battle-g', '앞 범퍼 무늬 (배틀무기 G)', (0, VC - 20, ZF - 1.6), RT, FR, WHITE, exp=(0, 0, -60))
for x in (-35.0, 35.0):
    for dy in (-5.0, 5.0): fasten_bolt(S6, (x, VC - 20 + dy, ZF - 3.2), FR, 3.2, '앞 범퍼 무늬 체결')
def lamp(name, x, y, z, d, exp, tall=False):
    add(S6, 'wheel-guide-30-servo', f'{name} (휠가이드 서보)', (x, y, z + 4 * d[2]), (30, 30, 8), WHITE, 'disc', name, axis=2, origin=(x, y, z), xdir=RT, up=d, exp=exp, h='판 구멍에 볼트 3×10 2개')
    for k in (-10.0, 10.0): fasten_bolt(S6, (x if tall else x + k, y + k if tall else y, z + 2.7 * d[2]), d, 4.3, f'{name} 체결', bolt_id='bolt-m3x10')
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    lamp(f'전조등 {sd}', 45 * sx, VC + 15, ZF - 1.6, FR, (0, 0, -70), tall=True)
    panel(S6, 'frame-option-pcb', f'앞 상자 옆판 {sd} (옵션 PCB)', (39 * sx, DT + 9, -80), BK, O, exp=(20 * sx, 20, -10))
    for z in (-95.0, -85.0): corner(S6, f'앞 상자 옆판 받침 {sd}', (39 * sx, DT, z), I, UP, [N], [F], exp=(8 * sx, 24, -10))
    for z0, tag, pid in ((-55.0, '앞', 'battle-i' if sx < 0 else 'battle-j'), (55.0, '뒤', 'battle-j' if sx < 0 else 'battle-i')):
        panel(S6, 'frame-mid-plastic', f'바퀴 덮개 {sd} {tag} (중 플라스틱)', (80 * sx, FY + 1.6, z0), BK, UP, exp=(40 * sx, 46, 0))
        panel(S6, pid, f'바퀴 덮개 무늬 {sd} {tag} (배틀무기 {pid[-1].upper()})', (75 * sx, FY + 3.2, z0), BK, UP, WHITE, exp=(40 * sx, 60, 0))
        for z in (z0 - 10, z0 + 10): fasten_bolt(S6, (85 * sx, FY + 4.8, z), UP, 3.2, f'바퀴 덮개 무늬 {sd} 체결')
        for z in (math.copysign(25, z0), math.copysign(75, z0)):
            add_spacer(S6, (45 * sx, MF_T, z), UP, 40, '바퀴 덮개 기둥 아래', nut_face=(45 * sx, BOT, z), exp=(10 * sx, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
            add_spacer(S6, (45 * sx, MF_T + 40, z), UP, 15, '바퀴 덮개 기둥 위', exp=(10 * sx, 24, 0))
            panel(S6, 'frame-s4-pcb', f'바퀴 덮개 받침 띠 {sd} (소4 PCB)', (60 * sx, FY, z), RT, UP, exp=(26 * sx, 36, 0), note='덮개를 바퀴 위로 내밂')
            fasten_bolt(S6, (45 * sx, FY + 1.6, z), UP, 1.6, f'바퀴 덮개 받침 띠 {sd} 체결', nut=False)
            fasten_bolt(S6, (75 * sx, FY + 4.8, z), UP, 4.8, f'바퀴 덮개 {sd} 체결')
    # 바퀴 사이 발디딤 세 칸
    panel(S6, 'frame-option-pcb', f'아래 발디딤 {sd} (옵션 PCB)', (70 * sx, TOP, 0), RT, UP, exp=(36 * sx, 0, 0), note='발판에 오르는 계단')
    panel(S6, 'frame-option-pcb', f'가운데 발디딤 {sd} (옵션 PCB)', (70 * sx, TOP + 26.6, 0), RT, UP, exp=(36 * sx, 20, 0))
    panel(S6, 'frame-option-pcb', f'위 발디딤 {sd} (옵션 PCB)', (70 * sx, TOP + 53.2, 0), RT, UP, exp=(36 * sx, 40, 0))
    for z in (-5.0, 5.0):
        fasten_bolt(S6, (55 * sx, TOP + 1.6, z), UP, 3.2, f'아래 발디딤 {sd} 체결')
        for x in (65.0, 85.0):
            add_spacer(S6, (x * sx, TOP + 1.6, z), UP, 25, f'발디딤 기둥 {sd}', nut_face=(x * sx, TOP, z), exp=(36 * sx, 10, 0))
            add_spacer(S6, (x * sx, TOP + 28.2, z), UP, 25, f'발디딤 기둥 {sd}', exp=(36 * sx, 30, 0), note='수나사가 가운데 발디딤을 지나 아래 기둥에 들어감')
            fasten_bolt(S6, (x * sx, TOP + 54.8, z), UP, 1.6, f'위 발디딤 {sd} 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 뒤 제어함 (CPU)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
panel(S7, 'frame-main-pcb', '뒤판 (메인 PCB 8×12)', (0, VC, ZR), RT, BK, exp=(0, 0, 30))
panel(S7, 'frame-m6-pcb', '뒤판 사이 판 (중6 PCB)', (0, VC, 79), RT, BK, exp=(0, 0, 22), note='배터리와 모터 끝이 뒤판에 닿지 않게 띄움')
for x in (-25.0, 25.0): corner(S7, '뒤판 받침', (x, DB, 79), FR, DN, [F], [(4, 3.2, True), (14, 3.2, True)], exp=(0, 0, 14))
CX, CY = 2.5, VC + 2.5
for x, y in ((CX - 37.5, CY - 27.5), (CX - 37.5, CY + 22.5), (CX + 32.5, CY - 27.5)):
    add_spacer(S7, (x, y, ZR + 1.6), BK, 10, 'CPU 받침', nut_face=(x, y, ZR), exp=(0, 0, 40))
    fasten_bolt(S7, (x, y, ZR + 13.2), BK, 1.6, 'CPU 체결', nut=False)
add(S7, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (CX, CY, ZR + 18.35), (81, 61, 13.5), WHITE, note='뒤 제어함 안. 옆 틈으로 선이 나감',
    origin=(CX, CY, ZR + 11.6), xdir=RT, up=BK, exp=(0, 0, 56), h='받침 3개에 볼트 3×6')
panel(S7, 'frame-main-pcb', '제어함 뚜껑 (메인 PCB 8×12)', (0, VC, ZR + 31.6), RT, BK, exp=(0, 0, 100))
for x in (-55.0, 55.0):
    for dy in (-35.0, 25.0):
        add_spacer(S7, (x, VC + dy, ZR + 1.6), BK, 30, '제어함 기둥', nut_face=(x, VC + dy, ZR), exp=(0, 0, 40))
        fasten_bolt(S7, (x, VC + dy, ZR + 33.2), BK, 1.6, '제어함 뚜껑 체결', nut=False)
panel(S7, 'battle-g', '뒤 무늬 (배틀무기 G)', (0, VC + 20, ZR + 33.2), RT, BK, WHITE, exp=(0, 0, 116))
for x in (-35.0, 35.0):
    for dy in (-5.0, 5.0): fasten_bolt(S7, (x, VC + 20 + dy, ZR + 34.8), BK, 3.2, '뒤 무늬 체결')
for sx, sd in SIDES: lamp(f'뒤 등 {sd}', 45 * sx, VC - 15, ZR + 33.2, BK, (0, 0, 120))
for sx, sd in SIDES:
    panel(S7, 'frame-mid-pcb', f'제어함 옆판 {sd} (중프레임 PCB)', (59 * sx, VC, ZR + 10.6), UP, (sx, 0, 0), exp=(24 * sx, 0, 60), note='뚜껑과의 틈으로 선이 나감')
    for dy in (-15.0, 15.0): corner(S7, f'제어함 옆판 받침 {sd}', (59 * sx, VC + dy, ZR + 1.6), (-sx, 0, 0), BK, [F], [N, F], exp=(8 * sx, 0, 50))
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6,
    'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m-pcb': 9, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28,
    'frame-main-plastic': 24, 'frame-mid-pcb': 5, 'frame-mid-plastic': 6, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4,
    's-hook-35': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
PM = [(part_mass(p), p.get('group'), *p['c']) for p in P]      # 배터리케이스 125 g는 건전지 4개를 넣은 무게
PIN = dict(up1='A', dn1='R0', up2='F1', dn2='R1', lift='F2')     # 묶음마다 기준 핀
def move(g, y, z, a, load=False):
    """조립 자세의 점 (y, z)가 서보 a°일 때 가는 자리"""
    if g not in PIN: return y, z
    (y0, z0), (y1, z1) = K[PIN[g]], link(a)[PIN[g]]
    t = (a - REST) * DEG * (1 if g in ('up1', 'up2') else -1 if g in ('dn1', 'dn2') else 0)
    dy, dz = y - y0, z - z0
    return y1 + dy * math.cos(t) + dz * math.sin(t), z1 + dz * math.cos(t) - dy * math.sin(t)
def cg(a, load=0.0):
    """서보 a°, 발판 짐 load g일 때 (x, y, z). 건전지 8개를 넣은 값"""
    m = mx = my = mz = 0.0
    for w, g, x, y, z in PM + [(load, 'lift', 0.0, PT + 7, PZ)]:
        y, z = move(g, y, z, a); m += w; mx += w * x; my += w * y; mz += w * z
    return mx / m, my / m, mz / m
def work(a, load, one):     # 위치 에너지 (g·mm). one = 1층만 쌓고 발판을 F1 · R1에 단 경우
    e = 0.0
    for w, g, _, y, z in PM + [(load, 'lift', 0.0, PT, PZ)]:
        if g not in PIN or (one and g in ('up2', 'dn2')): continue
        dy = move(g, y, z, a)[0]
        e += w * (dy - (BL * math.sin(a * DEG) if one and g == 'lift' else 0))
    return e
def servo_load(a, load=0.0, one=False): return (work(a + 0.05, load, one) - work(a - 0.05, load, one)) / (0.1 * DEG) / 10000
FRICTION = 0.05                # 원판이 미끄러지는 데 더 드는 힘 (마찰 계수 0.3, 12°일 때. 1단계 계산 calc/force.py)
SERVO_LOAD = servo_load(SV_MIN) + FRICTION
LIFT_G = sum(part_mass(p) for p in P if p.get('group') == 'lift'); LINK_G = sum(part_mass(p) for p in P if p.get('group') in PIN) - LIFT_G
RISE = link(SV_MAX)['F2'][0] - link(SV_MIN)['F2'][0]
def top_y(a, one=False): return link(a)['F1' if one else 'F2'][0] + HANG + 1.6
def tilts(a, load=0.0):
    x, y, z = cg(a, load); return [math.degrees(math.atan2(d, y)) for d in (z - WZ_F, WZ_R - z, 84.5 - abs(x))]
TILT = [min(tilts(a, l)[i] for a in (SV_MIN, SV_MAX) for l in (0, 24)) for i in range(3)]     # 앞 · 뒤 · 옆 (가장 나쁜 자세)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('갑판 · 서보 · 고정 축', S3)),
    ('04', ('X자 링크 (막대 8 · 미끄럼 원판 4)', S4)),
    ('05', ('발판 (바닥 · 난간 · 고리)', S5)),
    ('06', ('앞 상자 · 발디딤 · 바퀴 덮개', S6)),
    ('07', ('뒤 제어함 (CPU)', S7)),
    ('08', ('X자 한 층 더 쌓기 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '올리기 서보 (Digital)', 'servo-digital', '12° (내림) ~ 52° (올림), 조립 자세 12°'),
    ('UART', '블루투스 모듈', 'bt-module', '갑판 뒤쪽 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 밑 앞 · 뒤'),
]

CHANGES = [
    ('고정 축', 'y 76, z −45', 'y 77.6, z −50. 서보 귀와 아래 원판이 갑판에 맞는 자리'),
    ('갑판', '메인 플라스틱 2장', '메인 PCB와 반판 PCB를 긴 쪽이 앞뒤로. 폭 78이라 모터 받침 안쪽에 들어감'),
    ('X자 폭', 'x 30.0부터', 'x 29.0부터. 좌우 묶음 L자가 구멍에 맞음. 좌우 묶음은 돌리는 막대 뒤 끝 위쪽'),
    ('돌리는 막대 구멍', '−55 · −5 · 45', '−65 · −15 · 35. 올렸을 때 앞 꼬리가 갑판에 닿지 않게. 왼쪽 막대도 중16'),
    ('굴림', '축에 끼운 휠가이드', '축 없이 막대 끝에 볼트로 고정한 원판이 미끄러짐 (규칙 2.7). 아래 원판은 갑판 위 누름판이 들리지 않게 막음'),
    ('서보 범위', '12 ~ 55°', '12 ~ 52°. 아래 원판이 서보 귀 볼트에 닿지 않게'),
    ('발판 고정', 'L자 2×2에 후크', '옵션 PCB에 후크, 그 판을 L자 2×1로 매닮. 뒤 원판과 높이가 같음'),
    ('난간', '서포트와 소12 · 소7 78mm', '배틀무기 G 2장과 소7 78mm 2장. 가볍게'),
    ('CPU', '세로로 세움', '가로로 세워 뒤판과 뚜껑 사이에. 돌리는 막대 뒤 끝이 위로 지나감'),
    ('옆판', '갑판 옆 배틀무기', '바퀴 덮개 4장과 바퀴 사이 발디딤으로 바꿈. 갑판 옆은 X자 핀이 지나감'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'servo-digital', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.5 · 2.6 바퀴', '바퀴 4개 모두 DC 모터에 직접 끼움', bom['wheel-80-buggy-set'] == 4),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', '서보 12° ~ 52° (약 5° 간격): check-overlap --sweep', True),
    ('넘어짐', f'가장 나쁜 자세에서 앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('2.7 축', '축 0개. 움직이는 끝은 막대에 고정한 원판이 미끄러짐', bom['shaft-75'] == 0),
    ('5.2 후크 S35', '11개. 모두 맞닿은 2장', bom['s-hook-35'] == 11),
    ('올리기 서보 힘', f'발판 {LIFT_G:.0f} g · 링크 {LINK_G:.0f} g을 내린 자세에서 드는 데 {SERVO_LOAD:.2f} kg·cm (서보 4)', SERVO_LOAD < 2.8),
    ('오르는 높이', f'발판이 {RISE:.0f} mm 올라감. 핀 간격 100이 모두 같아 늘 수평', True),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'고소작업차 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'발판 {RISE:.0f} mm 오르내림 (서보 12° ~ 52°) · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '08', 'X자 한 층 더 쌓기 실험', '서보 12° (내림) ~ 52° (올림)')
    S, gy = 1.25, 600
    sv.text(40, 96, '① 옆에서 본 X자 (왼쪽 = 앞). 왼쪽 그림은 1층, 오른쪽 그림은 2층', 12, '#1d2230', 700)
    for cx, one in ((190, True), (500, False)):
        X, Y = (lambda z: cx + z * S), (lambda y: gy - y * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[1]):.1f}" y1="{Y(p[0]):.1f}" x2="{X(q[1]):.1f}" y2="{Y(q[0]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        def dot(p, r=4, f='#ffffff'): sv.add(f'<circle cx="{X(p[1]):.1f}" cy="{Y(p[0]):.1f}" r="{r}" fill="{f}" stroke="#1d2230" stroke-width="1.6"/>')
        for z0, z1, y0, y1 in ((-79, 79, BOT, TOP), (-99, 79, DB, DT), (ZR, ZR + 33, VC - 39, VC + 39), (ZF - 3, ZF, VC - 39, VC + 39)):
            sv.add(f'<rect x="{X(z0):.1f}" y="{Y(y1):.1f}" width="{(z1-z0)*S:.1f}" height="{max(2, (y1-y0)*S):.1f}" fill="#e3e7ee" stroke="#9aa3b0"/>')
        for wz in (WZ_F, WZ_R): sv.add(f'<circle cx="{X(wz):.1f}" cy="{Y(40):.1f}" r="{40*S:.1f}" fill="#d5dae3" fill-opacity="0.85" stroke="#6b7280"/>')
        for a, c1, c2, op in ((SV_MIN, '#f3c48f', '#b9cdf0', 1), (SV_MAX, '#e07b00', '#2f6fd6', 1)):
            k = link(a); f, r = ('F1', 'R1') if one else ('F2', 'R2')
            sv.add(f'<circle cx="{X(k["R0"][1]):.1f}" cy="{Y(AY):.1f}" r="{20*S:.1f}" fill="#f2b705" fill-opacity="{0.35 if a == SV_MIN else 0.9}" stroke="#1d2230"/>')
            line(k['A'], k['R1'], c1, 9); line(k['R0'], k['F1'], c2, 7)
            if not one: line(k['F1'], k['R2'], c2, 7); line(k['R1'], k['F2'], c2, 7)
            y = k[f][0] + HANG
            sv.add(f'<circle cx="{X(k[r][1]):.1f}" cy="{Y(k[r][0]):.1f}" r="{15*S:.1f}" fill="#3a3f4a" fill-opacity="{0.3 if a == SV_MIN else 1}"/>')
            line((y, k[f][1]), k[f], '#6b7280', 4); line((y + 1, -65), (y + 1, 55), '#1d2230' if a == SV_MAX else '#9aa3b0', 4)
            for n in (('A', 'R0', 'M1', 'F1', 'R1') if one else ('A', 'R0', 'M1', 'F1', 'R1', 'M2', 'F2', 'R2')): dot(k[n], 3)
            sv.text(X(-65) if a == SV_MAX else X(58), Y(y) - 8 if a == SV_MAX else Y(y) + 4, f'{a:.0f}°: 땅에서 {top_y(a, one):.0f} mm' if a == SV_MAX else f'{a:.0f}°: {top_y(a, one):.0f} mm', 10.5, '#1d2230', 700)
        sv.add(f'<line x1="{cx-145}" y1="{gy}" x2="{cx+155}" y2="{gy}" stroke="#6b7280"/>')
        sv.text(cx - 60, gy + 26, f'{1 if one else 2}층: {top_y(SV_MAX, one) - top_y(SV_MIN, one):.0f} mm 올라감', 12, '#1d2230', 700)
    x, y = 730, 110
    sv.text(x, y, '② 서보 각도에 따른 높이(mm)와 힘(kg·cm, 서보 4)', 12, '#1d2230', 700); y += 24
    cols = (10, 90, 170, 250, 330, 420)
    for q, s_ in zip(cols, ('각도', '1층 높이', '1층 힘', '2층 높이', '2층 힘', '2층 + AA 1개')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    y += 20
    for a in (12, 25, 40, 52):
        for q, s_ in zip(cols, (f'{a}°', f'{top_y(a, True):.0f}', f'{servo_load(a, 0, True):.1f}', f'{top_y(a):.0f}', f'{servo_load(a):.1f}', f'{servo_load(a, 23):.1f}')): sv.text(x + q, y, s_, 10.5)
        y += 20
    y += 14
    for head, lines in (
        ('③ 놀이와 실험', ('X자를 한 층 더 쌓으면 얼마나 더 높이 올라갈까?', '서보를 끝까지 올리며 1층 위 핀이 올라간 높이를 자로 잰다', '2층 위 핀이 올라간 높이도 잰다. 두 배가 된다', '힘도 두 배쯤 든다. 그래서 3층은 만들지 않는다', '짐은 AA 건전지 1개까지. 부품 무게로 셈한 값이라 실물에서 다시 확인한다')),
        ('④ 꼭 지킬 것', ('서보를 12°에 맞추고 X자를 내린 채 휠가이드 끼우기', '서보는 12° 아래로 내리지 않는다 (막대가 거의 누우면 다시 올리기 힘들다)', '원판이 닿는 갑판 위와 발판 밑, 원판 테두리를 깨끗하게 닦아 잘 미끄러지게 한다', '발판을 올린 채로는 천천히 달린다')),
        ('⑤ 넘어짐', (f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음 (가장 나쁜 자세)',)),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 1 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/scissor-lift/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/scissor_lift_blueprint.py` · 검사: `node tools/check-rules.mjs scissor-lift` · `node tools/check-overlap.mjs scissor-lift --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('서보 하나로 X자 두 층을 펴는 방법, 막대 길이, 서보 범위와 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 발판 올리기 (OUT1) | 서보 12° ~ 52° · 발판 윗면 {top_y(SV_MIN):.0f} ~ {top_y(SV_MAX):.0f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 가장 나쁜 자세일 때 값입니다. 서보를 12°에 맞추고 X자를 내린 채 휠가이드를 끼웁니다.')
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
    'lift': {'axis': [AZ, AY], 'len': BL, 'rest': REST, 'minDeg': SV_MIN, 'maxDeg': SV_MAX},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WZ_R if sz > 0 else WZ_F], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-m16-pcb'], ['s-hook-35', 'frame-s12-pcb'], ['s-hook-35', 'frame-option-pcb'], ['s-hook-35', 'l-frame-2x2'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'scissor-lift'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'scissor-lift', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 고소작업차 로봇 조립 데이터 — tools/scissor_lift_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'고소작업차 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 발판 {LIFT_G:.0f} 링크 {LINK_G:.0f} g {SERVO_LOAD:.2f} kg·cm 오름 {RISE:.0f} · 5×13 {bom["frame-5x13-pcb"]}')
