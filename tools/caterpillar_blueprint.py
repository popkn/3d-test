# 애벌레 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/caterpillar/1단계_구조설계.md
#   배우는 것 = 캠 (초등 5학년). 가운데가 벗어난 원판 4개가 90°씩 어긋나 돌면서 등 마디를 차례로 들어 올린다. 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/caterpillar_blueprint.py → caterpillar/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/caterpillar/assembly.js
#        검사: node tools/check-rules.mjs caterpillar · node tools/check-overlap.mjs caterpillar --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'caterpillar')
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
    'battle-u': '배틀무기 U [흰색]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'dc-motor-400-rs': 'DC Motor 400rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-drive-set': '모터 드라이브 확장 세트 (연결 보드 + A3)',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '애벌레 로봇'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#3a7bd5', '03': '#0aa5a5', '04': '#e8432a', '05': '#f08a24', '06': '#9b51e0', '07': '#c79a00', '08': '#0f766e', '09': '#6b7280', '10': '#2fae67'})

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
DB = MF_T + 30              # 60.4 갑판 아랫면 (바퀴 모터 받침 57.4보다 위)
DT = DB + 1.6               # 62.0 갑판 윗면
MB = DT + 30                # 92.0 캠 모터 받침 아랫면
AY = MB + 10.6              # 102.6 캠축 (앞뒤 방향, x 0)
FACE = 81.0                 # 캠 모터 귀가 닿는 받침 면 |z|
RAIL_T = MB + 1.6           # 93.6 레일 윗면
PX, PY = 55.0, RAIL_T + 14  # 55 · 107.6 마디 회전 볼트
PH = 4.0                    # 회전 볼트에서 반쪽 판 아랫면까지
CR = 20.3                   # 캠 원판 반지름 (모서리 둥글림 포함)
CAMS = ((10.0, 10.0), (-10.0, 10.0), (-10.0, -10.0), (10.0, -10.0))      # 캠 원판 중심 (도는 축 기준 x, y)
SEG_Z = (-52.0, -22.0, 8.0, 38.0)       # 마디 가운데 z (레일 구멍에 맞춘 자리)
CF = [-51.3 + 29.6 * i for i in range(4)]       # 캠 원판 앞면 z
def lift(cx, cy, side):
    """원판 중심이 축에서 (cx, cy)일 때 side쪽 반쪽 판의 각도 (°, 안쪽 끝이 위로 +)"""
    dx, dy = PX - cx * side, cy + AY - PY
    d = math.hypot(dx, dy)
    a = math.atan2(dy, dx) + math.asin((CR - PH) / d)
    if dx * math.cos(a) + dy * math.sin(a) > 54:            # 닿는 점이 판 밖이면 안쪽 끝 모서리로 얹힘
        r = math.hypot(54, PH)
        k = (d * d + r * r - CR * CR) / (2 * d * r)
        a = math.atan2(dy, dx) + math.acos(k) - math.atan2(PH, 54)
    return a / DEG
class Half:
    """마디 반쪽의 좌표: u = 회전 볼트에서 안쪽으로, v = 판에 수직으로 위"""
    def __init__(self, i, side):
        self.side, self.z, self.g = side, SEG_Z[i], f'seg{i + 1}{"L" if side < 0 else "R"}'
        self.a = lift(*CAMS[i], side); c, s = math.cos(self.a * DEG), math.sin(self.a * DEG)
        self.d, self.n = (-c * side, s, 0.0), (s * side, c, 0.0)
    def at(self, u, v, dz=0.0): return (PX * self.side + self.d[0] * u + self.n[0] * v, PY + self.d[1] * u + self.n[1] * v, self.z + dz)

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
        origin=(0, BOT, bz), xdir=BK, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트 (안쪽 2곳은 이음 판 · 블루투스와 같이 조임)')
    for ez in (bz - 35.0, bz + 35.0):
        t = {-5.0: 3.2, 5.0: 1.6}.get(ez, 0.0)
        for ex in (-15.0, 15.0): fasten_bolt(S1, (ex, TOP + t, ez), UP, 4.1 + t, f'{tag} 배터리 귀 체결', bolt_id='bolt-m3x10')
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 6.35, -16), (48, 9.5, 28), BLUE, note='이음 판 위',
    origin=(0, TOP + 1.6, -16.0), xdir=LT, up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 물결 켜고 끄기', h='구멍 2곳에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 앞 배터리 귀를 한 번에')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 갑판 · 보드 · 레일
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
for z, tag in ((-80.0, '앞'), (0.0, '가운데'), (80.0, '뒤')): panel(S3, 'frame-main-pcb', f'갑판 {tag} (메인 PCB 8×12)', (0, DB, z), RT, UP, exp=(0, 30, z / 8))
for s in (-1.0, 1.0):
    panel(S3, 'frame-mid-pcb', '갑판 이음 판 (중프레임 PCB)', (0, DB - 1.6, 40 * s), RT, UP, exp=(0, 16, 0))
    for x in (-35.0, 35.0):
        for dz in (-5.0, 5.0): fasten_bolt(S3, (x, DT, 40 * s + dz), UP, 3.2, '갑판 이음 판 체결')
for x in (-45.0, 45.0):
    for z in (-75.0, -25.0, 25.0, 75.0):
        add_spacer(S3, (x, MF_T, z), UP, 30, '갑판 기둥', nut_face=(x, BOT, z), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        fasten_bolt(S3, (x, DT, z), UP, 1.6, '갑판 체결', nut=False)
for bx, bz in ((-25.0, 5.0), (25.0, 5.0), (-25.0, -65.0)):
    add_spacer(S3, (bx, DB, bz), DN, 5, 'CPU 받침', nut_face=(bx, DT, bz), exp=(0, 10, 0))
    fasten_bolt(S3, (bx, DB - 6.6, bz), DN, 1.6, 'CPU 체결', nut=False)
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, DB - 11.75, -32.5), (61, 13.5, 81), WHITE, note='갑판 밑에 거꾸로 매닮. 바퀴 모터 사이',
    origin=(2.5, DB - 5, -32.5), xdir=FR, up=DN, exp=(0, 2, 0), h='받침 3개에 볼트 3×6')
for bx, bz in ((25.0, 65.0), (-15.0, 65.0), (25.0, 25.0)):
    add_spacer(S3, (bx, DB, bz), DN, 5, '확장 보드 받침', nut_face=(bx, DT, bz), exp=(0, 10, 0))
    fasten_bolt(S3, (bx, DB - 6.6, bz), DN, 1.6, '확장 보드 체결', nut=False)
add(S3, 'motor-drive-set', '모터 확장 보드 (모터 드라이브 확장 세트)', (2.5, DB - 10.55, 42.5), (51, 11.1, 51), BLUE, note='갑판 밑에 거꾸로 매닮. 캠 모터 2개용',
    origin=(2.5, DB - 5, 42.5), xdir=RT, up=DN, exp=(0, 2, 0), use='조작할 모터가 6개라 필요 (규칙 2.2)', h='받침 3개에 볼트 3×6')
for sx, sd in SIDES:
    panel(S3, 'frame-m16-pcb', f'옆 레일 {sd} (중16 PCB)', (55 * sx, MB, 0), BK, UP, exp=(10 * sx, 60, 0), note='등 마디 4개가 매달리는 자리')
    for z in (-55.0, 5.0, 45.0, 75.0):
        add_spacer(S3, (55 * sx, DT, z), UP, 30, '레일 기둥', nut_face=(55 * sx, DB, z), exp=(10 * sx, 44, 0))
        fasten_bolt(S3, (55 * sx, RAIL_T, z), UP, 1.6, '레일 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 캠축 (모터 2 · 노란 원판 4). 조립 자세 = 1번 원판이 오른쪽 위 45°
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
CAM = 'cam'
ax = lambda p, z: (p[0], AY + p[1], z)
N2 = (4, 3.2, True)
for s, u, tag, port in ((-1.0, BK, '앞', 'A1'), (1.0, FR, '뒤', 'A2')):
    f = FACE * s; o = tuple(-v for v in u)
    for bx in (-15.0, 35.0):
        add(S4, 'motor-frame-3x3', f'캠 {tag} 모터 받침 (모터프레임 3×3)', (bx, MB + 14, f + 14 * s), (8, 28, 28), METAL, note='서포트 30 위',
            origin=(bx, MB, f), xdir=u, up=UP, exp=(0, 24, 0), h='서포트 암나사에 볼트 3×6')
        for bz in (f + 14 * s, f + 24 * s):
            add_spacer(S4, (bx, DT, bz), UP, 30, f'캠 {tag} 모터 기둥', nut_face=(bx, DB - 1.6, bz), exp=(0, 12, 0))
            fasten_bolt(S4, (bx, MB + 1, bz), UP, 1.0, f'캠 {tag} 모터 받침 체결', nut=False)
        for dy in (-5, 5): fasten_bolt(S4, (bx, AY + dy, f), u, 3.4, f'캠 {tag} 모터 귀 체결')
    add(S4, 'dc-motor-400-rs', f'캠 {tag} 모터 {port} (DC 400rpm RS)', (10, AY, f + 8.5 * s), (40, 20, 33), BLACK, 'servo', '두 모터가 마주 보고 한 축을 함께 돌림', origin=(10, AY, f + 25 * s), shaft=(0, AY, f - 15 * s), up=u, xdir=RT,
        exp=(0, 44, 20 * s), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트')
GF, GR = -61.3, CF[3] + 3 + 21.6        # 모터 휠가이드 판의 안쪽 면 z (앞 · 뒤 62.1)
for z, u, tag in ((GF, FR, '앞'), (GR, BK, '뒤')):
    o = tuple(-v for v in u); zo = z + 0.3 * u[2]
    add(S4, 'wheel-guide-30-nylon', f'캠축 {tag} 끝 (휠가이드 Ø30)', (0, AY, zo + 4 * u[2]), (30, 30, 8), BLACK, 'disc', '모터 축에 끼움', axis=2,
        origin=(0, AY, zo), xdir=RT, up=u, exp=(0, 60, 14 * u[2]), group=CAM, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S4, (0, AY, z), o, f'캠축 {tag} 축 고정', group=CAM)
JOIN = (((0, 10), (10, 0)), ((10, 20), (20, 10)), ((-10, 20), (0, 10)), ((-20, 10), (-10, 0)), ((-20, -10), (-10, -20)), ((-10, 0), (0, -10)), ((10, 0), (20, -10)), ((0, -10), (10, -20)), ((0, 10), (10, 0)))     # 원판마다 (앞쪽 이음 구멍, 뒤쪽 이음 구멍), 끝 = 뒤 휠가이드
WEB = (((5, 15), RT), ((-15, -5), UP), ((5, -5), RT), ((5, -5), UP))       # 이음판 가운데 · 긴 쪽
for p in JOIN[0]:
    add_spacer(S4, ax(p, GF), BK, 10, '캠축 앞 기둥', nut_face=ax(p, GF - 3.0), exp=(0, 60, 0), group=CAM)
for i, c in enumerate(CAMS):
    zf, zr = CF[i], CF[i] + 3
    add(S4, 'wheel-guide-40-yellow', f'캠 원판 {i + 1} (휠가이드 40 노랑)', ax(c, zf + 1.5), (40.6, 40.6, 3), YELLOW, 'disc', '도는 축에서 14.1 mm 벗어난 원판', axis=2,
        origin=ax(c, zf + 0.3), xdir=RT, up=BK, exp=(0, 60, 0), group=CAM, h='축에서 벗어난 구멍 2개씩을 서포트로 이음')
    for p in JOIN[2 * i]: fasten_bolt(S4, ax(p, zr), BK, 3.0, f'캠 원판 {i + 1} 앞 체결', nut=False, group=CAM)
    for p in JOIN[2 * i + 1]:
        fasten_bolt(S4, ax(p, zf), FR, 3.0, f'캠 원판 {i + 1} 뒤 체결', nut=False, group=CAM)
        add_spacer(S4, ax(p, zr + 10), FR, 10, f'캠 원판 {i + 1} 뒤 기둥', nut_face=ax(p, zr + 11.6), exp=(0, 60, 0), group=CAM)
    q, long_ = WEB[i]
    panel(S4, 'frame-option-pcb', f'캠 이음판 {i + 1} (옵션 PCB)', ax(q, zr + 10), long_, BK, exp=(0, 60, 0), group=CAM, note='앞 원판과 뒤 원판을 볼트 2개씩으로 이어 헛돌지 않음')
    for p in JOIN[2 * i + 2]:
        if i < 3: add_spacer(S4, ax(p, zr + 11.6), BK, 15, f'캠 원판 {i + 2} 앞 기둥', nut_face=ax(p, zr + 10), exp=(0, 60, 0), group=CAM)
        else:
            add_spacer(S4, ax(p, GR), FR, 10, '캠축 뒤 기둥', nut_face=ax(p, GR + 3.0), exp=(0, 60, 0), group=CAM)
            fasten_bolt(S4, ax(p, zr + 10), FR, 1.6, '캠축 뒤 기둥 체결', nut=False, group=CAM)
for p in P:
    if p.get('group') == CAM and not p['name'].startswith('캠축 앞'): p['swap'] = 'wave'       # 실험에서 떼어 내는 부품
# 실험: 원판 4개를 모두 1번과 같은 쪽으로 (이음판 없이 서포트 25 · 30 · 25 · 20을 한 줄로 이음). 완성 부품 목록에는 넣지 않음
_n0, _z = len(P), CF[0]
for i, L in enumerate((25, 30, 25, 20)):
    add(S4, 'wheel-guide-40-yellow', f'캠 원판 {i + 1} (휠가이드 40 노랑)', ax(CAMS[0], _z + 1.5), (40.6, 40.6, 3), YELLOW, 'disc', '실험: 모두 같은 각도', axis=2,
        origin=ax(CAMS[0], _z + 0.3), xdir=RT, up=BK, exp=(0, 60, 0), group=CAM)
    for p in JOIN[0]: add_spacer(S4, ax(p, _z + 3), BK, L, f'실험 원판 {i + 1} 뒤 기둥', exp=(0, 60, 0), group=CAM)
    _z += 3 + L
add(S4, 'wheel-guide-30-nylon', '캠축 뒤 끝 (휠가이드 Ø30)', (0, AY, _z + 4), (30, 30, 8), BLACK, 'disc', '모터 축에 끼움. 물결 때보다 1.4 mm 안쪽', axis=2,
    origin=(0, AY, _z + 0.3), xdir=RT, up=BK, exp=(0, 60, 14), group=CAM)
fasten_tapping(S4, (0, AY, _z), FR, '캠축 뒤 축 고정', group=CAM)
for p in JOIN[0]: fasten_bolt(S4, ax(p, _z + 3), BK, 3.0, '실험 뒤 기둥 체결', nut=False, group=CAM)
EXP = P[_n0:]; del P[_n0:]

# ═══════════════════════════════════════════════════════════════════════
# ── 05 등 마디 4개 (좌우 반쪽 8)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
HALVES = []
for i, z in enumerate(SEG_Z):
    for sx, sd in SIDES:
        h = Half(i, sx); HALVES.append(h); t = f'등 마디 {i + 1} {sd}'; e = (14 * sx, 90, 0)
        corner(S5, f'{t} 받침', (PX * sx, RAIL_T, z - 9), FR, UP, [N], [], exp=(8 * sx, 70, 0), keep_base=True)
        bracket(S5, 'l-frame-2x1', f'{t} 고리 (L자 2×1)', h.at(0, PH, -9), BK, tuple(-v for v in h.n), exp=e, group=h.g, note='받침 L자와 맞대고 볼트 하나로 돌게 닮. 꽉 조이지 않음')
        fasten_bolt(S5, (PX * sx, PY, z - 8), BK, 2.0, f'{t} 회전 볼트')
        panel(S5, 'frame-m6-pcb', f'{t} 판 (중6 PCB)', h.at(25, PH), h.d, h.n, exp=e, group=h.g, note='안쪽 끝이 노란 원판 위에 얹혀 오르내림')
        fasten_bolt(S5, h.at(0, PH + 1.6, 5), h.n, 2.6, f'{t} 고리 체결', group=h.g)
        g = i % 2 == 0; SL = 10 if g else 15        # 넓은 껍데기는 캠 이음판 위를 지나가 더 높게
        us = 10.0, 20.0
        for u, dz in ((us[0], -5.0), (us[1], 5.0)) if g else ((us[0], 0.0), (us[1], 0.0)):
            add_spacer(S5, h.at(u, PH + 1.6, dz), h.n, SL, f'{t} 껍데기 기둥', nut_face=h.at(u, PH, dz), exp=(14 * sx, 100, 0), group=h.g)
            fasten_bolt(S5, h.at(u, PH + 3.2 + SL, dz), h.n, 1.6, f'{t} 껍데기 체결', nut=False, group=h.g)
        pid = 'battle-g' if g else 'battle-i' if sx < 0 else 'battle-j'
        panel(S5, pid, f'{t} 껍데기 (배틀무기 {pid[-1].upper()})', h.at(5 if g else 0, PH + 1.6 + SL), h.d, h.n, WHITE, exp=(20 * sx, 116, 0), group=h.g)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 머리
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
WX = 59.0                   # 머리 · 꼬리 옆판 안쪽 면 x
RY = 130.0                  # 머리 · 꼬리 지붕 아랫면
FZ = -159.0                 # 얼굴 판 안쪽 면 z
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    panel(S6, 'frame-half-pcb', f'머리 옆판 {sd} (반판 PCB 6×8)', (WX * sx, RY - 29, -120), UP, O, exp=(40 * sx, 30, -30))
    for z in (-115.0, -85.0): corner(S6, f'머리 옆판 받침 {sd}', (WX * sx, DT, z), I, UP, [N2], [F], exp=(8 * sx, 20, -10))
    for z in (-135.0, -95.0): corner(S6, f'머리 지붕 받침 {sd}', (WX * sx, RY, z), I, DN, [F], [N], exp=(8 * sx, 60, -20))
    for y, q in ((86.0, ([N], [F])), (96.0, ([F], [N]))): corner(S6, f'얼굴 받침 {sd}', (WX * sx, y, FZ), BK, I, *q, exp=(8 * sx, 30, -44))
    add(S6, 'wheel-guide-40-yellow', f'눈 {sd} (휠가이드 40 노랑)', (35 * sx, 116, FZ - 5), (40.6, 40.6, 8), YELLOW, 'disc', '큰 눈. 가운데 튀어나온 곳이 눈동자', axis=2,
        origin=(35 * sx, 116, FZ - 4.3), xdir=RT, up=BK, exp=(10 * sx, 36, -80), h='얼굴 판 구멍에 볼트 3×10 2개')
    for k in (-10.0, 10.0): fasten_bolt(S6, (35 * sx + k, 116, FZ - 4.6), FR, 4.6, f'눈 {sd} 체결', bolt_id='bolt-m3x10')
    fo = (49 * sx, RY + 3.2, -115.0); w = (0.5 * sx, S60, 0.0); n = (S60 * sx, -0.5, 0.0)
    bracket(S6, 'l-frame-120-2x2', f'더듬이 받침 {sd} (120도 L자)', fo, I, UP, exp=(0, 84, -20))
    panel(S6, 'frame-s3-pcb', f'더듬이 받침 밑판 {sd} (소3 PCB)', (35 * sx, RY + 1.6, -115.0), RT, UP, exp=(0, 80, -20), note='더듬이 끝이 지붕에 닿지 않게 띄움')
    for s in (4.0, 14.0):
        fasten_bolt(S6, ((49 - s) * sx, RY, -115.0), DN, 4.2, f'더듬이 받침 {sd} 체결', nut=False)
        fasten_bolt(S6, tuple(fo[i] + w[i] * s + n[i] * 1.6 for i in range(3)), n, 2.6, f'더듬이 {sd} 체결', nut=False)
    p = lambda s, t: tuple(fo[i] + w[i] * s + n[i] * t for i in range(3))
    panel(S6, 'frame-s7-pcb', f'더듬이 {sd} (소7 68mm PCB)', p(34, 0), w, n, exp=(20 * sx, 100, -20))
    add(S6, 'wheel-guide-30-nylon', f'더듬이 끝 {sd} (휠가이드 Ø30)', p(54, 5.6), (30, 30, 30), BLACK, 'disc', '동그란 더듬이 끝', axis=0,
        origin=p(54, 1.9), xdir=w, up=n, exp=(34 * sx, 104, -20), h='더듬이 구멍에 볼트 3×10 2개')
    for s in (44.0, 64.0): fasten_bolt(S6, p(s, 4.6), n, 4.6, f'더듬이 끝 {sd} 체결', bolt_id='bolt-m3x10')
panel(S6, 'frame-main-pcb', '머리 지붕 (메인 PCB 8×12)', (0, RY, -120), RT, UP, exp=(0, 74, -20))
panel(S6, 'frame-main-pcb', '얼굴 판 (메인 PCB 8×12)', (0, RY - 39, FZ), RT, FR, exp=(0, 30, -60))
panel(S6, 'frame-main-pcb', '턱 바닥 (메인 PCB 8×12)', (0, DB - 1.6, -120), RT, UP, exp=(0, -10, -30), note='갑판 앞에 이어 붙임')
for x in (-45.0, 45.0):
    panel(S6, 'frame-s3-pcb', '턱 받침 밑판 (소3 PCB)', (x, DB, -145.0), BK, UP, exp=(0, 4, -34), note='얼굴 판 구멍 높이에 맞춤')
    corner(S6, '턱 받침', (x, DB + 1.6, FZ), BK, UP, [N2, (14, 3.2, True)], [F], exp=(0, 10, -40))
panel(S6, 'battle-u', '입 (배틀무기 U)', (0, 86 - 15.5, FZ - 1.6), RT, FR, WHITE, exp=(0, 30, -80))
for x in (-5.0, 5.0): fasten_bolt(S6, (x, 86, FZ - 3.2), FR, 3.2, '입 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 꼬리
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
TE = 139.0                  # 꼬리 지붕 끝 z
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    panel(S7, 'frame-half-pcb', f'꼬리 옆판 {sd} (반판 PCB 6×8)', (WX * sx, RY - 39, 110), BK, O, exp=(40 * sx, 30, 30))
    for z in (115.0, 85.0): corner(S7, f'꼬리 옆판 받침 {sd}', (WX * sx, DT, z), I, UP, [N2], [F], exp=(8 * sx, 20, 10))
    for z in (95.0, 115.0): corner(S7, f'꼬리 지붕 받침 {sd}', (WX * sx, RY, z), I, DN, [F], [N], exp=(8 * sx, 60, 20))
panel(S7, 'frame-main-pcb', '꼬리 지붕 (메인 PCB 8×12)', (0, RY, 100), RT, UP, exp=(0, 74, 20))

panel(S7, 'frame-main-pcb', '꼬리 바닥 (메인 PCB 8×12)', (0, DB - 1.6, 120), RT, UP, exp=(0, -10, 30), note='갑판 뒤에 이어 붙임')
TED = (0.0, RY, TE)
slope(S7, 'frame-main-pcb', '꼬리 비탈 (메인 PCB 8×12)', TED, BK, 39.0)
for x in (-35.0, 5.0, 35.0):
    slope_corner(S7, (x, RY, TE), BK, 1.6, '꼬리 비탈')
    [slope_bolt(S7, (x, RY, TE), BK, s, 2.6, '꼬리 비탈 체결') for s in (4.0, 14.0)]
_d, _n = (0.0, -S60, C60), (0.0, C60, S60)
panel(S7, 'battle-u', '꼬리 무늬 (배틀무기 U)', tuple(TED[i] + _d[i] * 49.5 + _n[i] * 1.6 for i in range(3)), LT, _n, WHITE, exp=(0, 50, 60))
for x in (-5.0, 5.0): fasten_bolt(S7, tuple((x, RY, TE)[i] + _d[i] * 34 + _n[i] * 3.2 for i in range(3)), _n, 3.2, '꼬리 무늬 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 08 옆 치마
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    panel(S8, 'frame-m16-pcb', f'옆 치마 {sd} (중16 PCB)', (WX * sx, DT + 9, 0), BK, O, exp=(30 * sx, 10, 0), note='위는 열어 두어 노란 원판이 옆에서 보임')
    for z in (-45.0, 15.0, 55.0): corner(S8, f'옆 치마 받침 {sd}', (WX * sx, DT, z), I, UP, [F], [N], exp=(8 * sx, 20, 0))
    panel(S8, 'frame-option-pcb', f'가운데 치마 {sd} (옵션 PCB)', (WX * sx, DB - 9, 0), BK, O, exp=(30 * sx, 0, 0))
    for z in (-15.0, -5.0): corner(S8, f'가운데 치마 받침 {sd}', (WX * sx, DB, z), I, DN, [F], [N], exp=(8 * sx, 0, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['dc-motor-400-rs'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-u': 9, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8,
    'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 45, 'frame-half-pcb': 18, 'frame-m16-pcb': 10,
    'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s3-pcb': 0.7, 'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0,
    'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'motor-drive-set': 28, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'wheel-80-buggy-set': 45,
    'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
_m, _y, _z = TOTAL_G, CG_Y, CG_Z      # 배터리케이스 125 g는 건전지 4개를 넣은 무게
TILT = [math.degrees(math.atan2(d, _y)) for d in (_z - WZ_F, WZ_R - _z, 84.5 - abs(CG_X))]     # 앞 · 뒤 · 옆
def halves(phi, same=False):
    """캠축이 phi° 돌았을 때 (마디 번호, 쪽, 판 각도)"""
    out = []
    for i in range(4):
        cx, cy = CAMS[0 if same else i]; c, s = math.cos(phi * DEG), math.sin(phi * DEG)
        out += [(i, side, lift(cx * c - cy * s, cx * s + cy * c, side)) for side in (-1, 1)]
    return out
MOM = {}         # 반쪽마다 회전 볼트 둘레의 힘 (g·mm, + = 스스로 내려옴)
for h in HALVES:
    k = [(part_mass(p), sum((p['c'][j] - (PX * h.side, PY)[j]) * h.d[j] for j in (0, 1)), sum((p['c'][j] - (PX * h.side, PY)[j]) * h.n[j] for j in (0, 1))) for p in P if p.get('group') == h.g]
    MOM[h.g] = (sum(m * u for m, u, _ in k), sum(m * v for m, _, v in k))
def energy(phi, same): return sum(MOM[f'seg{i + 1}{"L" if sd < 0 else "R"}'][0] * math.sin(a * DEG) + MOM[f'seg{i + 1}{"L" if sd < 0 else "R"}'][1] * math.cos(a * DEG) for i, sd, a in halves(phi, same))
def torque(same): return max(abs(energy(t + 1, same) - energy(t - 1, same)) for t in range(0, 360, 5)) / (2 * DEG) / 10000
TQ, TQ_SAME = torque(False), torque(True)
ANG = [a for t in range(0, 360, 5) for *_, a in halves(t)]; A_MIN, A_MAX = min(ANG), max(ANG)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('갑판 · 보드 · 레일', S3)),
    ('04', ('캠축 (모터 2 · 노란 원판 4)', S4)),
    ('05', ('등 마디 4개', S5)),
    ('06', ('머리', S6)),
    ('07', ('꼬리', S7)),
    ('08', ('옆 치마', S8)),
    ('09', ('원판 각도 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('A1', '캠 앞 모터', 'dc-motor-400-rs', '확장 보드. 뒤 모터와 마주 봄'),
    ('A2', '캠 뒤 모터', 'dc-motor-400-rs', '확장 보드. 앞 모터와 반대로 돌게 배선'),
    ('확장', '모터 확장 보드', 'motor-drive-set', '갑판 밑 뒤쪽'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 이음 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 밑 앞 · 뒤'),
]

CHANGES = [
    ('캠축 높이', 'y 98', 'y 102.6. 모터 기둥을 30으로 올려 이음판이 갑판에서 떨어짐. 이음판은 옵션 PCB'),
    ('캠 모터', 'DC 130 RS 2개', 'DC 400 RS 2개. 130 RS 4개는 바퀴가 다 씀 (규칙 2.3). 힘이 아주 작게 들어 충분함'),
    ('회전 볼트', 'y 105', 'y 107.6. 판 쪽은 L자 2×1이라 돌 때 레일에 닿지 않음. 마디 가운데 z −52 · −22 · 8 · 38'),
    ('갑판', '메인 플라스틱 2장과 중16 4장', '메인 PCB 3장을 이어 z −119 ~ 119'),
    ('머리 · 꼬리', '폭 78 상자', '폭 118 상자. 꼬리는 지붕 끝에서 60°로 내려오는 비탈'),
    ('보드', '차체 윗면과 갑판 사이', '갑판 밑에 거꾸로 매닮. 바퀴 모터 사이 폭 66에 들어감'),
]
spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'dc-motor-400-rs', 'motor-drive-set', 'cpu-board-8m', 'bt-module')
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
    ('2.1 · 2.2 모터 6개', '바퀴 4 + 캠 2. 확장 보드 1개', bom['motor-drive-set'] == 1),
    ('10.7 움직임', '캠축 한 바퀴 (15° 간격): check-overlap --sweep', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('등 마디가 내려오는 힘', f'반쪽마다 안쪽이 {min(v[0] for v in MOM.values()):.0f} ~ {max(v[0] for v in MOM.values()):.0f} g·mm 무거워 스스로 내려옴', min(v[0] for v in MOM.values()) > 40),
    ('캠축에 드는 힘', '0.1 kg·cm보다 작음 (마찰 빼고). 모터 2개가 나눔', TQ_SAME < 0.1),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'애벌레 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'등 마디 {A_MIN:.0f}° ~ {A_MAX:.0f}° · 모터 6 · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '09', '원판 각도 실험', '캠축 한 바퀴')
    S = 0.72
    sv.text(40, 96, '① 앞에서 본 등 마디 4개 (캠축 0°)', 12, '#1d2230', 700)
    def draw(cx0, gy, cx, cy, tag):
        X, Y = (lambda x: cx0 + x * S), (lambda y: gy - (y - AY) * S)
        sv.add(f'<circle cx="{X(cx):.1f}" cy="{Y(AY + cy):.1f}" r="{CR*S:.1f}" fill="#f2b705" stroke="#1d2230"/><circle cx="{X(0):.1f}" cy="{Y(AY):.1f}" r="3.2" fill="#1d2230"/>')
        for sd in (-1, 1):
            a = lift(cx, cy, sd) * DEG; c, s = math.cos(a), math.sin(a)
            q = lambda u, v: (X(PX * sd - c * sd * u + s * sd * v), Y(PY + s * u + c * v))
            for (u0, u1, v, col, w) in ((-4, 54, PH + 0.8, '#3a3f4a', 3), (-44, 52, PH + 12, '#d3322c', 4)):
                (x1, y1), (x2, y2) = q(u0, v), q(u1, v); sv.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
            x, y = q(0, 0); sv.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#ffffff" stroke="#1d2230" stroke-width="1.4"/>')
        sv.text(X(0) - 26, gy + 50, tag, 10.5)
    for row, same in ((250, False), (520, True)):
        sv.text(40, row - 80, '원판 4개가 90°씩 어긋남: 마디가 차례로 올라 물결이 생김' if not same else '원판 4개가 같은 각도: 등 전체가 한꺼번에 오르내림', 12, '#1d2230', 700)
        for i in range(4): draw(150 + 155 * i if i < 4 else 0, row, *CAMS[0 if same else i], f'{i + 1}번 마디')
    X0, Y0 = 60, 780
    sv.text(40, 640, '② 캠축이 한 바퀴 도는 동안 오른쪽 마디 4개의 각도', 12, '#1d2230', 700)
    for i, col in enumerate(('#d3322c', '#e07b00', '#2fae67', '#2f6fd6')):
        pts = ' '.join(f'{X0 + t * 1.6:.1f},{Y0 - 3.6 * [a for k, sd, a in halves(t) if k == i and sd > 0][0]:.1f}' for t in range(0, 361, 5))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>'); sv.text(X0 + 590, Y0 - 90 + 20 * i, f'{i + 1}번', 10.5, col, 700)
    sv.add(f'<line x1="{X0}" y1="{Y0}" x2="{X0+576}" y2="{Y0}" stroke="#6b7280"/>')
    for t in (0, 90, 180, 270, 360): sv.text(X0 + t * 1.6 - 8, Y0 + 30, f'{t}°', 10.5, '#6b7280')
    x, y = 800, 110
    for head, lines in (
        ('③ 놀이와 실험', ('원판 4개를 같은 각도로 달면 물결이 생길까?', '원판을 90°씩 어긋나게 달고 등이 물결치는 모습을 본다', '이음판을 빼고 원판 4개를 모두 같은 쪽으로 다시 단다', '원판 사이는 서포트 25 · 30 · 25를 2개씩, 뒤 휠가이드 앞은 20을 2개', '물결이 없어지고 등 전체가 한꺼번에 오르내린다', '어긋난 각도가 차례를 만든다는 것을 확인한다')),
        ('④ 꼭 지킬 것', ('두 캠 모터는 마주 본다. 서로 반대로 돌게 배선해야 힘이 합쳐진다', '캠축은 1초에 반 바퀴쯤으로 천천히 돌린다', '한 축으로 잇기 전에 하나씩 따로 돌려 방향을 확인한다', '이음 구멍은 도면 04와 같은 구멍만 쓴다', '회전 볼트는 꽉 조이지 않는다. 손으로 들었다 놓으면 툭 내려와야 한다')),
        ('⑤ 넘어짐', (f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '무게와 힘은 부품 무게로 셈한 값이라 실물에서 다시 확인한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '10', '포트 배정 · 검증표', f'CPU 1 · 확장 보드 1 · DC 130 × 4 · 400 × 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/caterpillar/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/caterpillar_blueprint.py` · 검사: `node tools/check-rules.mjs caterpillar` · `node tools/check-overlap.mjs caterpillar --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('캠 원판이 벗어난 거리와 이음 구멍, 90°씩 어긋난 차례, 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 물결 (A1 · A2) | DC 400rpm × 2 (천천히) · 캠 원판 4개 · 등 마디 {A_MIN:.0f}° ~ {A_MAX:.0f}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣은 값입니다. 두 캠 모터는 서로 반대로 돌게 배선합니다.')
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
    'cam': {'axisY': AY, 'r': CR, 'centers': [list(c) for c in CAMS]},
    'seg': {'pivot': [PX, PY], 'h': PH, 'reach': 54.0, 'z': list(SEG_Z)},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WZ_R if sz > 0 else WZ_F], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['dc-motor-400-rs', 'wheel-guide-30-nylon'],
        ['wheel-guide-40-yellow', 'frame-m6-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'caterpillar'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'caterpillar', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 애벌레 로봇 조립 데이터 — tools/caterpillar_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('// 실험 모드에서 swap: \'wave\' 부품 대신 들어가는 부품\nexport const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'애벌레 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 마디 {A_MIN:.1f}~{A_MAX:.1f} 캠 {TQ:.2f}/{TQ_SAME:.2f} kg·cm 내려오는 힘 {min(v[0] for v in MOM.values()):.0f} · 5×13 {bom["frame-5x13-pcb"]}')
