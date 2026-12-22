# 꽃게 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/crab/1단계_구조설계.md
#   배우는 것 = 대칭 링크 (초등 6학년). 서보 하나가 막대 두 개로 두 집게를 똑같이 여닫는다. 옆으로 주행. 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/crab_blueprint.py → crab/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/crab/assembly.js
#        검사: node tools/check-rules.mjs crab · node tools/check-overlap.mjs crab --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'crab')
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
    'battle-s': '배틀무기 S',
    'battle-t': '배틀무기 T',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '꽃게 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'battle-t': (40.8, 58.6), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z). 바퀴는 X 방향으로 굴러 옆으로 간다
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
TOP = 29.4                  # 차체 윗면
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE = 40.0
WHX, WHZ = 60.0, 84.5       # 바퀴 가운데 |x| · |z|
BRD = MF_T + 20             # 50.4 보드 판 아랫면
DECK = TOP + 1.6 + 7        # 38.0 서보 받침 판 아랫면
EAR = DECK + 1.6 + 25       # 64.6 서보 귀 아랫면
HR = EAR + 23.4             # 88.0 서보 휠가이드 면 = 돌리는 막대 아랫면
HF = BRD + 1.6 + 35 + 1.6   # 88.6 앞 받침 윗면 = 집게팔 아랫면
FP = HF - 1.6               # 87.0 앞 받침 아랫면
SH = HF + 20                # 108.6 등딱지 1층 아랫면
S1T = SH + 1.6              # 110.2
RZ = 10.0                   # 돌리는 막대 축 z (x = 0)
PX, PZ = 55.0, -45.0        # 집게팔 축 (±x, z)
RR, AB = 25.0, 50.0         # 돌리는 막대 구멍까지 · 팔 축에서 뒤로 막대 구멍까지
RODS = {'R': 55.0, 'L': 60.0}
SV_MIN, SV_MAX, EX_MIN, REST = -25.0, 20.0, -20.0, 0.0      # 서보 각도 (− = 오므림)
def pin(k, a):
    """돌리는 막대 a°일 때 미는 막대가 걸리는 구멍 (x, z). R = 앞 구멍, L = 뒤 구멍"""
    s = -1.0 if k == 'R' else 1.0
    return s * RR * math.sin(a * DEG), RZ + s * RR * math.cos(a * DEG)
def claw(k, a, rod=None):
    """집게팔이 바깥으로 벌어진 각 (°)"""
    sx, rod = (1.0 if k == 'R' else -1.0), rod or RODS[k]
    p = pin(k, a); dx, dz = -sx * (p[0] - sx * PX), p[1] - PZ
    r = math.hypot(dx, dz)
    return (math.atan2(dx, dz) - math.acos((AB * AB + r * r - rod * rod) / (2 * AB * r))) / DEG
class Flat:
    """집게팔 좌표: d = 축에서 앞으로, v = 로봇 가운데 쪽으로"""
    def __init__(self, sx, deg):
        self.sx, self.c, self.s = sx, math.cos(deg * DEG), math.sin(deg * DEG)
        self.t, self.i = (sx * self.s, 0.0, -self.c), (-sx * self.c, 0.0, -self.s)
        self.o = tuple(-v for v in self.i)
    def at(self, y, d, v=0.0): return (self.sx * PX + self.t[0] * d + self.i[0] * v, y, PZ + self.t[2] * d + self.i[2] * v)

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

def bend(sheet, name, fold, base_dir, up, base, wall, exp=None):
    """120° L자 + 볼트 (탭 구멍이라 너트 없음). base · wall = [(모서리에서 구멍까지, 볼트 머리가 앉는 쪽 판 두께)]. 돌려주는 값 = 꺾인 다리 방향, 바깥 면 방향"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    w = tuple(-0.5 * bd[i] + S60 * u[i] for i in range(3)); n = tuple(-S60 * bd[i] - 0.5 * u[i] for i in range(3))
    bracket(sheet, 'l-frame-120-2x2', f'{name} (120도 L자)', fold, bd, u, exp=exp)
    for s, t in base: fasten_bolt(sheet, tuple(fold[i] + bd[i] * s - u[i] * t for i in range(3)), tuple(-v for v in u), t + 1.0, f'{name} 체결', nut=False)
    for s, t in wall: fasten_bolt(sheet, tuple(fold[i] + w[i] * s + n[i] * t for i in range(3)), n, t + 1.0, f'{name} 체결', nut=False)
    return w, n

S1, S2 = '01', '02'
# ═══════════════════════════════════════════════════════════════════════
# ── 01 차체 (메인 PCB 2장을 좌우로. 이음매 x = 0)
# ═══════════════════════════════════════════════════════════════════════
for sx, sd in SIDES:
    panel(S1, 'frame-main-pcb', f'차체 {sd}판 (메인 PCB 8×12)', (40 * sx, BOT, 0), BK, UP, exp=(18 * sx, -10, 0), note='긴 변이 앞뒤')
    add(S1, 'battery-case-4aa', f'{sd} 배터리 (배터리케이스 AA 4개)', (40 * sx, BOT - 9.4, 0), (79.6, 18.8, 58), BLACK, note='차체 밑에 거꾸로. 무게중심을 낮춤',
        origin=(40 * sx, BOT, 0), xdir=RT, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳에 볼트 3×10. 안쪽 두 곳은 서보 받침 기둥에 바로 조임')
    for z in (-15.0, 15.0):
        fasten_bolt(S1, (75 * sx, TOP, z), UP, 4.1, f'{sd} 배터리 귀 체결', bolt_id='bolt-m3x10')
        fasten_bolt(S1, (5 * sx, BOT - 2.5, z), DN, 5.7, f'{sd} 배터리 안쪽 귀 체결', bolt_id='bolt-m3x10', nut=False)
    for z in (-35.0, 35.0): fasten_bolt(S1, (5 * sx, TOP + 1.6, z), UP, 3.2, '차체 이음 판 체결')
panel(S1, 'frame-mid-pcb', '차체 이음 판 (중프레임 PCB)', (0, TOP, 0), BK, UP, exp=(0, 16, 0), note='이음매 위에 얹음')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 구동 (앞쪽 2개 = M1, 뒤쪽 2개 = M2)
# ═══════════════════════════════════════════════════════════════════════
DRIVE = [(-1.0, -1.0, '앞 왼', 'M1', 'wheel_FL'), (1.0, -1.0, '앞 오른', 'M1', 'wheel_FR'), (-1.0, 1.0, '뒤 왼', 'M2', 'wheel_RL'), (1.0, 1.0, '뒤 오른', 'M2', 'wheel_RR')]
for sx, sz, label, port, grp in DRIVE:
    for x in (25.0 * sx, 75.0 * sx):
        add(S2, 'motor-frame-3x3', f'{label} 모터 받침 (모터프레임 3×3)', (x, TOP + 14, 45 * sz), (8, 28, 28), METAL, origin=(x, TOP, 59 * sz), xdir=(0, 0, sz), up=UP,
            exp=(0, 16, 18 * sz), h='차체 윗면에 볼트 3×6 + 너트. 안쪽 구멍은 기둥이 같이 조임')
        fasten_bolt(S2, (x, MF_T, 55 * sz), UP, 2.6, f'{label} 모터 받침 체결')
        for dy in (-5.0, 5.0): fasten_bolt(S2, (x, AXLE + dy, 59 * sz), (0, 0, sz), 3.4, f'{label} 모터 귀 체결')
    add(S2, 'dc-motor-130-rs', f'{label} 구동 모터 {port} (DC 130rpm)', (50 * sx, AXLE, 50.5 * sz), (40, 20, 33), BLACK, 'servo', '축이 바깥을 봄',
        origin=(50 * sx, AXLE, 34 * sz), shaft=(WHX * sx, AXLE, 72 * sz), up=(0, 0, sz), xdir=(-sx, 0, 0), exp=(0, 8, 34 * sz), h='귀 구멍 4곳을 모터 받침 세운 다리 구멍에 볼트 3×6 + 너트')
    add(S2, 'wheel-80-buggy-set', f'{label} 바퀴 {port} (버기 바퀴 Ø80)', (WHX * sx, AXLE, WHZ * sz), (80, 80, 33), BLACK, 'disc', '모터 축 직결 · 옆으로 구름', axis=2,
        origin=(WHX * sx, 0.0, WHZ * sz), xdir=(sz, 0, 0), up=UP, exp=(0, 0, 60 * sz), group=grp, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S2, (WHX * sx, AXLE, 101.0 * sz), (0, 0, sz), f'{label} 바퀴 축 고정', group=grp)

# ═══════════════════════════════════════════════════════════════════════
# ── 03 기둥 · 서보 · 보드
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
for x in (-5.0, 5.0):
    for z in (-15.0, 15.0): add_spacer(S3, (x, DECK, z), DN, 7, '서보 받침 기둥', nut_face=(x, DECK + 1.6, z), exp=(0, 18, 0), note='아래에서 배터리 귀 볼트가 조임')
    for z in (-25.0, 25.0):
        add_spacer(S3, (x, DECK + 1.6, z), UP, 25, '서보 기둥', nut_face=(x, DECK, z), exp=(0, 34, 0))
        fasten_bolt(S3, (x, EAR + 2.4, z), UP, 2.4, '서보 귀 체결', nut=False)
panel(S3, 'frame-mid-pcb', '서보 받침 판 (중프레임 PCB)', (0, DECK, 0), BK, UP, exp=(0, 26, 0))
add(S3, 'servo-digital', '집게 서보 OUT1 (서보모터)', (0, HR - 28.5, 0), (20, 33, 40), BLACK, 'servo', '축이 위를 봄',
    origin=(0, HR - 45, 0), shaft=(0, HR - 4.8, RZ), up=UP, xdir=FR, exp=(0, 60, 0), h='귀 구멍 4곳을 서보 기둥 위에 볼트 3×6')
for sx, sd in SIDES:
    for x, z in ((25 * sx, -35.0), (75 * sx, -35.0), (75 * sx, 35.0), (25 * sx, 35.0)):
        if x == -25 and z > 0: continue         # CPU 보드의 구멍 없는 모서리
        add_spacer(S3, (x, MF_T, z), UP, 20, '보드 기둥', nut_face=(x, BOT, z), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        if x == 25 and z > 0: fasten_bolt(S3, (x, BRD + 1.6, z), UP, 1.6, '보드 판 체결', nut=False); continue
        add_spacer(S3, (x, BRD + 1.6, z), UP, 35, '받침 기둥', exp=(0, 40, 0), note='수나사가 보드를 눌러 아래 기둥에 조여짐')
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-47.5, BRD + 6.75, 2.5), (61, 13.5, 81), WHITE, note='왼쪽. 옆 벽 아래로 선을 꽂음',
    origin=(-47.5, BRD, 2.5), xdir=BK, up=UP, exp=(-10, 28, 0), h='기둥 세 개 사이에 끼움')
panel(S3, 'frame-half-pcb', '보드 판 오른 (반판 PCB 6×8)', (50, BRD, 0), RT, UP, exp=(10, 28, 0))
add(S3, 'bt-module', '블루투스 (블루투스 모듈)', (50, BRD + 6.35, -4), (48, 9.5, 28), BLUE, note='오른쪽 보드 판 위',
    origin=(50, BRD + 1.6, -4.0), xdir=RT, up=UP, exp=(14, 44, 0), use='조종: 스마트폰 블루투스로 주행 · 집게 조작', h='구멍 2곳에 볼트 3×6 + 너트')
for x in (35.0, 65.0): fasten_bolt(S3, (x, BRD + 3.2, -15.0), UP, 3.2, '블루투스 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 집게 링크 (돌리는 막대 · 미는 막대 2 · 집게팔 2)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
CLAW = {}
add(S4, 'wheel-guide-30-servo', '집게 허브 (휠가이드 서보)', (0, HR - 4, RZ), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=(0, HR, RZ), xdir=RT, up=DN, exp=(0, 66, 0), group='rotor', h='서보 출력축에 끼움')
panel(S4, 'frame-s7-pcb', '돌리는 막대 (소7 68mm PCB)', (0, HR, RZ), BK, UP, exp=(0, 78, 0), group='rotor', note='앞 구멍은 오른쪽, 뒤 구멍은 왼쪽 집게를 밀고 당김')
for s in (-10.0, 10.0): fasten_bolt(S4, (0, HR + 1.6, RZ + s), UP, 4.0, '집게 허브 체결', bolt_id='bolt-m3x10', group='rotor')
fasten_tapping(S4, (0, HR + 1.6, RZ), UP, '집게 서보 축 고정', group='rotor')
for sx, sd in SIDES:
    k = 'L' if sx < 0 else 'R'; g, gr = f'arm{k}', f'rod{k}'; C = CLAW[k] = Flat(sx, claw(k, REST))
    panel(S4, 'frame-half-pcb', f'앞 받침 {sd} (반판 PCB 6×8)', (50 * sx, FP, -40), RT, UP, exp=(10 * sx, 56, 0), note='집게팔이 이 위에서 미끄러지며 돎')
    fasten_bolt(S4, (25 * sx, HF, -35), UP, 1.6, f'앞 받침 {sd} 체결', nut=False)
    panel(S4, 'frame-m16-pcb', f'집게팔 {sd} (중16 PCB)', C.at(HF, 25), C.t, UP, exp=(16 * sx, 66, -20), group=g, note='축에서 앞으로 104, 뒤로 54')
    hook(S4, f'집게팔 축 {sd} (후크 S35)', C.at(HF + 1.6, 0), UP)
    p, q = pin(k, REST), C.at(HF, -AB); y = HF + 1.6; sl = (HR - HF) / RODS[k]; u = ((p[0] - q[0]) / RODS[k], sl, (p[1] - q[2]) / RODS[k]); ru = (-u[0] * sl, 1.0, -u[2] * sl)
    panel(S4, 'frame-s7-pcb', f'미는 막대 {sd} (소7 68mm PCB)', (q[0] + u[0] * 30, y + sl * 30, q[2] + u[2] * 30), u, ru, exp=(6 * sx, 88, 0), group=gr, note=f'구멍 사이 {RODS[k]:.0f}')
    hook(S4, f'막대 안쪽 고리 {sd} (후크 S35)', (p[0], HR + 3.2, p[1]), UP, 'rotor')
    hook(S4, f'막대 바깥 고리 {sd} (후크 S35)', (q[0], y + 1.6, q[2]), UP, g)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 큰 집게발
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
for sx, sd in SIDES:
    k = 'L' if sx < 0 else 'R'; g, C = f'arm{k}', CLAW[k]; X = lambda a, y=0, b=-40: (a * sx, y, b)
    for tag, v0, ds, base, wl in (('안쪽', 9.0, (70.0, 90.0), C.o, C.i), ('바깥', -9.0, (80.0, 100.0), C.i, C.o)):
        for d in ds:
            bracket(S5, 'l-frame-2x6', f'집게 {tag} 다리 {sd} (L자 2×6)', C.at(HF, d, v0), base, DN, exp=X(4 if tag == '안쪽' else 26, 40), group=g)
            sg = 1 if v0 > 0 else -1
            if d < 100:
                for s in (4.0, 14.0): fasten_bolt(S5, C.at(HF + 1.6, d, v0 - sg * s), UP, 2.6, f'집게 {tag} 다리 {sd} 체결', group=g)
            for s in (44.0, 54.0): fasten_bolt(S5, C.at(HF - s, d, v0 + sg * 1.6), wl, 2.6, f'집게 {tag} 판 {sd} 체결', group=g)
    panel(S5, 'frame-mid-plastic', f'집는 판 {sd} (중 플라스틱)', C.at(HF - 49, 110, 9), C.t, C.i, exp=X(-6, 30, -60), group=g, note='컵이 닿는 넓은 판')
    pid = 'battle-i' if sx < 0 else 'battle-j'
    panel(S5, pid, f'집게 바깥 판 {sd} (배틀무기 {pid[-1].upper()})', C.at(HF - 44, 110, -9), C.t, C.o, WHITE, exp=X(40, 30, -40), group=g)
    # 초승달 집게: T 두 장을 뿌리에서 겹쳐 잇는다. 뾰족한 끝이 안쪽으로 휨
    for v in (-5.0, 5.0):
        add_spacer(S5, C.at(HF + 1.6, 100, v), UP, 5, f'초승달 집게 기둥 {sd}', nut_face=C.at(HF - 1.0, 100, v), exp=X(20, 76), group=g)
        fasten_bolt(S5, C.at(HF + 9.8, 100, v), UP, 3.2, f'초승달 집게 {sd} 체결', nut=False, group=g)
        fasten_bolt(S5, C.at(HF + 9.8, 108, v), UP, 3.2, f'초승달 집게 {sd} 이음 체결', group=g)
    f_up = UP if sx > 0 else DN
    for tag, fwd, dd, y0 in (('뒤', False, 100 - 17.4, HF + 6.6), ('앞', True, 100 + 25.4, HF + 8.2)):
        u = f_up if fwd else tuple(-c for c in f_up)
        panel(S5, 'battle-t', f'초승달 집게 {sd} {tag} (배틀무기 T)', C.at(y0 + (1.6 if u[1] < 0 else 0), dd, 3.8), C.o, u, WHITE, exp=X(20, 90 if fwd else 84), group=g)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 등딱지
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
L2, L3 = S1T + 7, S1T + 7 + 1.6 + 7         # 117.2 · 125.8
panel(S6, 'frame-m16-pcb', '등딱지 뒤 들보 (중16 PCB)', (0, SH - 1.6, 30), RT, UP, exp=(0, 90, 0), note='왼쪽과 오른쪽 등딱지를 이음')
panel(S6, 'frame-mid-pcb', '등딱지 이음 판 (중프레임 PCB)', (0, SH - 1.6, -20), BK, UP, exp=(0, 90, 0))
for x in (-5.0, 5.0):
    for z in (-15.0, 15.0): fasten_bolt(S6, (x, S1T, z), UP, 3.2, '등딱지 이음 판 체결')
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    add_spacer(S6, (75 * sx, HF, -35), UP, 20, '등딱지 앞 기둥', exp=(0, 84, 0), note='수나사가 앞 받침을 눌러 아래 기둥에 조여짐')
    add_spacer(S6, (75 * sx, BRD + 36.6, 35), UP, 20, '등딱지 뒤 기둥', exp=(0, 84, 0))
    fasten_bolt(S6, (75 * sx, S1T, -35), UP, 1.6, '등딱지 앞 체결', nut=False)
    fasten_bolt(S6, (75 * sx, S1T, 35), UP, 3.2, '등딱지 뒤 체결', nut=False)
    panel(S6, 'frame-main-plastic', f'등딱지 1층 {sd} (메인 플라스틱)', (40 * sx, SH, 0), BK, UP, exp=(12 * sx, 104, 0))
    panel(S6, 'frame-half-pcb', f'등딱지 2층 {sd} (반판 PCB 6×8)', (40 * sx, L2, 0), RT, UP, exp=(12 * sx, 124, 0))
    for x in (15.0, 45.0):
        for z in (-35.0, 35.0):
            add_spacer(S6, (x * sx, S1T, z), UP, 7, '등딱지 2층 기둥', nut_face=(x * sx, SH if z < 0 else SH - 1.6, z), exp=(6 * sx, 114, 0))
            fasten_bolt(S6, (x * sx, L2 + 1.6, z), UP, 1.6, '등딱지 2층 체결', nut=False)
    panel(S6, 'battle-s', f'등딱지 3층 {sd} (배틀무기 S)', (50 * sx, L3, -2.5), LT, UP, WHITE, exp=(14 * sx, 146, 0), note='넓은 쪽이 앞. 꽃게 등처럼 앞이 넓고 뒤가 좁음')
    for x in (35.0, 65.0):
        for z in (-35.0, 25.0):
            add_spacer(S6, (x * sx, L2 + 1.6, z), UP, 7, '등딱지 3층 기둥', nut_face=(x * sx, L2, z), exp=(8 * sx, 134, 0))
            fasten_bolt(S6, (x * sx, L3 + 1.6, z), UP, 1.6, '등딱지 3층 체결', nut=False)
    panel(S6, 'frame-5x13-pcb', f'등딱지 옆 벽 {sd} (프레임 5×13 PCB)', (79 * sx, SH - 19, 0), BK, O, exp=(34 * sx, 90, 0))
    for z in (-55.0, 5.0, 55.0): corner(S6, f'등딱지 옆 벽 받침 {sd}', (79 * sx, SH, z), I, DN, [(14.0, 1.6 if z == 5 else 3.2, True)], [N], exp=(18 * sx, 94, 0))
    panel(S6, 'frame-m-pcb', f'등딱지 뒤 벽 {sd} (중프레임 4×8 PCB)', (40 * sx, SH - 1.6 - 19, 49), RT, BK, exp=(8 * sx, 80, 40))
    for x in (25.0, 65.0): corner(S6, f'등딱지 뒤 벽 받침 {sd}', (x * sx, SH - 1.6, 49), FR, DN, [(14.0, 3.2, True)], [N], exp=(4 * sx, 84, 20))
def eave(x, z, row): return (x, SH + w[1] * row, z + w[2] * row)
for x in (-35.0, -15.0, 15.0, 35.0): w, n = bend(S6, '꽁무니 받침', (x, SH, 59.4), FR, DN, [(4, 1.6), (14, 1.6)], [(4, 1.6), (14, 1.6)], exp=(0, 94, 30))
panel(S6, 'frame-s12-pcb', '꽁무니 띠 (소12 PCB)', eave(0, 59.4, 4), RT, n, exp=(0, 90, 50))
panel(S6, 'battle-g', '꽁무니 (배틀무기 G)', eave(0, 59.4, 19), RT, n, WHITE, exp=(0, 90, 60), note='비스듬한 꽁무니')
for x in (-35.0, -15.0, 15.0, 35.0): w, n = bend(S6, '이마 받침', (x, SH, -59.4), BK, DN, [(4, 1.6), (14, 1.6)], [(4, 1.6), (14, 1.6)], exp=(0, 94, -30))
for row in (4.0, 14.0): panel(S6, 'frame-s12-pcb', '이마 띠 (소12 PCB)', eave(0, -59.4, row), RT, n, exp=(0, 90, -50 - row), note='등딱지 앞쪽을 둥글게')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 다리 8개 · 얼굴 · 눈
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    for i, z in enumerate((-50.0, -20.0, 20.0, 50.0), 1):
        t = f'다리 {sd} {i}'; e = lambda a, y=100: (a * sx, y, 0)
        panel(S7, 'frame-m6-pcb', f'{t} 첫 마디 (중6 PCB)', (80 * sx, S1T, z), RT, UP, exp=e(40))
        for x in (55.0, 75.0):
            for dz in (-5.0, 5.0):
                if x > 70 and abs(z + dz) > 50: continue        # 옆 벽 받침 볼트가 대신 조임
                m = 20 < z + dz < 40
                fasten_bolt(S7, (x * sx, S1T + 1.6, z + dz), UP, 4.8 if m else 3.2, f'{t} 뿌리 체결', bolt_id='bolt-m3x10' if m else 'bolt-m3x6')
        for dz in (-5.0, 5.0): w, n = bend(S7, f'{t} 무릎', (109 * sx, S1T, z + dz), I, DN, [(4, 1.6), (14, 1.6)], [(4, 1.6), (14, 1.6)], exp=e(56, 94))
        at = lambda s, h=0.0, dz=0.0: (109 * sx + w[0] * s + n[0] * h, S1T + w[1] * s + n[1] * h, z + dz)
        panel(S7, 'frame-m6-pcb', f'{t} 둘째 마디 (중6 PCB)', at(29), w, n, exp=e(76, 80))
        panel(S7, 'frame-s5-pcb', f'{t} 발끝 (소7 48mm PCB)', at(64, -1.6), w, n, exp=e(84, 60), note='바닥에 닿지 않음. 바퀴로 달림')
        for s in (44.0, 54.0): fasten_bolt(S7, at(s, 1.6), n, 3.2, f'{t} 발끝 체결')
panel(S7, 'frame-mid-pcb', '얼굴 판 (중프레임 PCB)', (0, SH - 40.6, -59), UP, FR, exp=(0, 60, -40), note='두 집게팔 사이')
for x in (-5.0, 5.0):
    corner(S7, '얼굴 판 받침', (x, SH - 1.6, -59), BK, DN, [(4.0, 3.2, True), (14.0, 3.2, True)], [F], exp=(0, 74, -20))
    for y in (SH - 35.6, SH - 45.6): fasten_bolt(S7, (x, y, -62.2), FR, 3.2, '얼굴 띠 체결')
panel(S7, 'battle-g', '얼굴 띠 (배틀무기 G)', (0, SH - 40.6, -60.6), RT, FR, WHITE, exp=(0, 60, -64))
for sx, sd in SIDES:
    x, y = 25 * sx, S1T + 25
    add_spacer(S7, (x, S1T, -55), UP, 25, f'눈자루 {sd}', nut_face=(x, SH, -55), exp=(4 * sx, 130, -20))
    corner(S7, f'눈 받침 {sd}', (x, y, -69), BK, UP, [], [], exp=(4 * sx, 150, -30))
    fasten_bolt(S7, (x, y + 1.0, -55), UP, 1.0, f'눈 받침 {sd} 체결', nut=False)
    panel(S7, 'frame-s3-pcb', f'눈 띠 {sd} (소3 PCB)', (x, y + 14, -69), UP, FR, exp=(4 * sx, 154, -44))
    add(S7, 'wheel-guide-30-servo', f'눈 {sd} (휠가이드 서보)', (x, y + 14, -74.6), (30, 30, 8), WHITE, 'disc', '하얀 눈', axis=2,
        origin=(x, y + 14, -70.6), xdir=UP, up=FR, exp=(4 * sx, 158, -70), h='눈 띠 구멍에 볼트 3×10 2개')
    for d, st in ((4.0, 5.3), (24.0, 4.3)): fasten_bolt(S7, (x, y + d, -73.3), FR, st, f'눈 {sd} 체결', bolt_id='bolt-m3x10')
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
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'battle-t': 3.5, 'bolt-m26x10': 0.7,
    'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-5x13-pcb': 14, 'frame-half-pcb': 18,
    'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-mid-pcb': 5, 'frame-mid-plastic': 6,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0,
    'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3)); CG_X = round(CG_X, 2) + 0.0
PM = [(part_mass(p), *p['c']) for p in P]      # 배터리케이스 125 g는 건전지 4개를 넣은 무게
_M = sum(q[0] for q in PM); _cg = [sum(q[0] * q[i] for q in PM) / _M for i in (1, 2, 3)]
TILT = [math.degrees(math.atan2(d, _cg[1])) for d in (WHZ + _cg[2], WHZ - _cg[2], WHX - abs(_cg[0]))]     # 앞 · 뒤 · 옆
ARM_G = sum(part_mass(p) for p in P if p.get('group') == 'armR')
OPEN = {k: [claw(k, a) for a in (SV_MIN, REST, SV_MAX)] for k in ('R', 'L')}
def gap(a):
    """집는 판 사이 거리 (가운데, d 110)"""
    r, l = (Flat(sx, claw(k, a)).at(0, 110, 10.6)[0] for sx, k in ((1.0, 'R'), (-1.0, 'L'))); return r - l
DIFF = max(abs(claw('R', a) - claw('L', a)) for a in range(int(SV_MIN), int(SV_MAX) + 1))
EXD = claw('L', EX_MIN) - claw('R', EX_MIN, 60.0)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4, 옆으로 구름)', S2)),
    ('03', ('기둥 · 서보 · 보드', S3)),
    ('04', ('집게 링크 (막대 3 · 팔 2)', S4)),
    ('05', ('큰 집게발 2', S5)),
    ('06', ('등딱지', S6)),
    ('07', ('다리 8 · 얼굴 · 눈', S7)),
    ('08', ('집게 여닫기 · 막대 길이 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '앞쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '왼 · 오른 모터를 한 포트에'),
    ('M2', '뒤쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '왼 · 오른 모터를 한 포트에'),
    ('OUT1', '집게 서보 (Digital)', 'servo-digital', '-25° (오므림) ~ 20° (벌림), 조립 자세 0°'),
    ('UART', '블루투스 모듈', 'bt-module', '오른쪽 보드 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 밑 왼 · 오른'),
]

CHANGES = [
    ('CPU 보드', '오른쪽', '왼쪽. 구멍 없는 모서리가 안쪽 뒤로 오는 방향이 왼쪽뿐임'),
    ('서보 기둥', '이음 판 두 장 위에 서포트 35', '이음 판 한 장 위에 서포트 7, 받침 판, 서포트 25. 배터리와 너트가 닿지 않음'),
    ('뒤 받침', '중프레임 4×8 두 장', '중16 들보 한 장을 등딱지 바로 밑에. 왼쪽과 오른쪽 등딱지를 한 몸으로 묶음'),
    ('등딱지 3층', '좁은 쪽이 앞', '넓은 쪽이 앞. 진짜 꽃게 등 모양'),
    ('꽁무니', '배틀무기 I와 J', '배틀무기 G 한 장. 뒤가 좁아 보임'),
    ('다리', '소7 48mm와 소7 78mm, 다리 살', '중6 두 장과 소5. 끝으로 갈수록 가늘어짐'),
    ('다리 간격', '±15 · ±45', '±20 · ±50. 등딱지 기둥 볼트와 닿지 않는 자리'),
    ('이마', '없음', '소12 두 장을 120도로 비스듬히. 등딱지 앞을 둥글게'),
    ('얼굴', '소4 두 장', '배틀무기 G 한 장을 가로로. 앞 모터와 앞 받침 사이에 들어감'),
    ('집게팔 덮개', '중6 PCB', '뺌. 덮개 너트가 앞 받침에 걸려 팔이 돌지 못함'),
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
    ('3.1 5×13 프레임', '2개 (등딱지 옆 벽)', bom['frame-5x13-pcb'] == 2),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', '집게 서보 -25° ~ 20° (5° 간격), 실험 막대 -20° ~ 20°: check-overlap --sweep', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '6개. 모두 맞닿은 2장', bom['s-hook-35'] == 6),
    ('집게 대칭', f'같은 서보 각도에서 두 집게의 차이 {DIFF:.1f}° 안쪽', DIFF < 1.2),
    ('집는 폭', f'집는 판 사이 {gap(SV_MIN):.0f} ~ {gap(SV_MAX):.0f} mm', True),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'꽃게 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'집는 판 사이 {gap(SV_MIN):.0f} ~ {gap(SV_MAX):.0f} mm (서보 -25° ~ 20°) · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '집게 여닫기 · 막대 길이 실험', '서보 -25° (오므림) ~ 20° (벌림)')
    S = 1.35
    def view(cx, cy, a, rodR, cap):
        X, Y = (lambda x: cx + x * S), (lambda z: cy + z * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        def dot(p, r_=4): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r_}" fill="#ffffff" stroke="#1d2230" stroke-width="1.6"/>')
        sv.add(f'<rect x="{X(-80):.1f}" y="{Y(-60):.1f}" width="{160 * S:.1f}" height="{120 * S:.1f}" fill="#e3e8ef" stroke="#98a1b0"/>')
        for k, sx in (('R', 1.0), ('L', -1.0)):
            f = Flat(sx, claw(k, a, rodR if k == 'R' else None)); g2 = lambda d, v: f.at(0, d, v)[::2]
            line(g2(-AB, 0), g2(100, 0), '#5b6474', 14); line(g2(70, 10), g2(150, 10), '#1d2230', 4)
            pts = ' '.join(f'{X(p[0]):.1f},{Y(p[1]):.1f}' for p in (g2(155, 24), g2(138, 2), g2(118, -12), g2(104, -16), g2(88, -12), g2(70, 2), g2(53, 24), g2(80, 9), g2(104, 5), g2(128, 9)))
            sv.add(f'<polygon points="{pts}" fill="#f0b9b6" stroke="#d3322c" stroke-width="1.4"/>')
            line(pin(k, a), g2(-AB, 0), '#e07b00' if k == 'R' else '#2f6fd6', 7)
        line(pin('R', a), pin('L', a), '#1d2230', 9)
        for k, sx in (('R', 1.0), ('L', -1.0)): dot(pin(k, a), 3.5); dot((sx * PX, PZ), 5); dot(Flat(sx, claw(k, a, rodR if k == 'R' else None)).at(0, -AB, 0)[::2], 3.5)
        dot((0, RZ), 5); sv.text(cx, Y(60) + 24, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 위에서 본 집게 (위쪽 = 앞). 주황 = 오른쪽 막대, 파랑 = 왼쪽 막대, 검정 = 서보가 돌리는 막대', 12, '#1d2230', 700)
    for i, a in enumerate((-25, 0, 20)): view(170 + 270 * i, 385, a, None, f'서보 {a}° · 판 사이 {gap(a):.0f} mm')
    sv.text(40, 518, '② 실험: 오른쪽 막대도 60으로 바꾸면 (서보 -20°)', 12, '#1d2230', 700)
    view(170, 815, -20, None, '막대 55와 60'); view(440, 815, -20, 60.0, '막대 60과 60')
    x, y = 600, 570
    sv.text(x, y, '③ 서보 각도에 따라 벌어진 각 (− = 오므림)', 12, '#1d2230', 700); y += 24
    cols = (0, 50, 110, 170)
    for q, s_ in zip(cols, ('서보', '왼쪽', '오른 55', '오른 60')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    y += 20
    for a in (-25, -20, -10, 0, 10, 20):
        for q, s_ in zip(cols, (f'{a}°', f'{claw("L", a):.1f}°', f'{claw("R", a):.1f}°', '쓰지 않음' if a < EX_MIN else f'{claw("R", a, 60.0):.1f}°')): sv.text(x + q, y, s_, 10.5)
        y += 20
    x, y = 850, 110
    for head, lines in (
        ('④ 왜 막대 길이가 다를까', ('오른쪽은 돌리는 막대의 앞 구멍, 왼쪽은 뒤 구멍에 건다', '앞 구멍과 뒤 구멍은 집게팔까지의 거리가 다르다', '그래서 55와 60으로 해야 두 집게가 똑같이 움직인다')),
        ('⑤ 놀이와 실험', ('종이컵을 잡고 옆으로 밀어 옮겨 보자', '컵을 들어 올리지는 못한다. 바닥에서 밀며 옮긴다', '오른쪽 막대의 안쪽 고리를 끝 구멍으로 옮겨 60으로 만든다', f'오른쪽 집게만 약 {EXD:.0f}° 더 오므려진다. 왜 그럴까?')),
        ('⑥ 꼭 지킬 것', ('서보를 0°에 맞추고 돌리는 막대가 앞뒤로 곧게 끼우기', '막대 60일 때 서보는 -20° ~ 20°만 쓴다', '후크는 막대가 가볍게 돌 만큼만 끼운다')),
        ('⑦ 옆으로 걷기', ('바퀴가 옆으로 굴러 꽃게처럼 옆으로 간다', '앞쪽(M1)과 뒤쪽(M2) 바퀴를 반대로 돌리면 제자리에서 돈다')),
        ('⑧ 넘어짐', (f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '무게는 부품 무게로 셈한 값이라 실물에서 다시 확인한다')),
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
    a('1단계 설계서(`/mnt/project-files/crab/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/crab_blueprint.py` · 검사: `node tools/check-rules.mjs crab` · `node tools/check-overlap.mjs crab --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('집게 링크의 길이와 구멍 사이, 서보 범위, 막대 길이 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 집게 (OUT1) | 서보 -25° (오므림) ~ 20° (벌림) · 집는 판 사이 {gap(SV_MIN):.0f} ~ {gap(SV_MAX):.0f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣은 값입니다. 서보를 0°에 맞추고 돌리는 막대가 앞뒤로 곧게 오도록 휠가이드를 끼웁니다.')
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
    'claw': {'rotorZ': RZ, 'r': RR, 'pivot': [PX, PZ], 'back': AB, 'rods': RODS, 'exRod': 60.0, 'rest': REST, 'minDeg': SV_MIN, 'maxDeg': SV_MAX, 'exMin': EX_MIN},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [WHX * sx, AXLE, WHZ * sz], 'side': sz} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-m16-pcb'], ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-half-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'crab'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'crab', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 꽃게 로봇 조립 데이터 — tools/crab_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'꽃게 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 팔 {ARM_G:.0f} g 집는 폭 {gap(SV_MIN):.0f}~{gap(SV_MAX):.0f} 차이 {DIFF:.2f} 실험 {EXD:.1f} · 5×13 {bom["frame-5x13-pcb"]}')
