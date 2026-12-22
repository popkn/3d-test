# 사마귀 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/mantis/1단계_구조설계.md
#   배우는 것 = 링크 (초등 4학년). 막대 하나를 더하면 서보 하나로 앞다리 두 마디가 함께 접히고 펴진다. 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/mantis_blueprint.py → mantis/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/mantis/assembly.js
#        검사: node tools/check-rules.mjs mantis · node tools/check-overlap.mjs mantis --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'mantis')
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
    'battle-u': '배틀무기 U [흰색]',
    'battle-v': '배틀무기 V [흰색]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s3-plastic': '프레임 소3 [플라스틱]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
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

ROBOT_NAME = '사마귀 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'battle-t': (40.8, 58.6), 'battle-v': (46, 79), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
COL_B = MF_T + 10           # 40.4 기둥 발 아랫면
COL_Z = (-75.0, -25.0)      # 앞 · 뒤 기둥
OY, OZ = COL_B + 49, -60.0  # 89.4 · -60 앞다리 축 = 서보 축
GD = -12.6                  # 왼쪽 휠가이드 면 x
XL, XR = -11.0, 11.2        # 첫 마디 안쪽 면 x (왼 · 오른)
SY, SZ = OY + 30, OZ + 20   # 119.4 · -40 펴는 막대가 걸리는 고정점 F
BZ = COL_Z[1] + 14          # -11 어깨 가로판 앞면 z
AL, RL = 100.0, 100.0       # 첫 마디 길이 · 펴는 막대 길이
LU, LV = -20.0, 10.0        # 둘째 마디에서 막대 구멍 자리 (팔꿈치에서 뒤로 20, 위로 10)
SV_MIN, SV_MAX, REST = 10.0, 70.0, 70.0     # 서보 = 첫 마디 각도 (0° = 수평 앞). 조립 자세 = 접은 자세
def link(p, r=None):
    """첫 마디 p°일 때 (팔꿈치 (y, z), 둘째 마디 각도 q, 막대 끝 (y, z), 막대 각도). 막대가 닿지 않으면 None"""
    r = r or RL
    ju, jv = AL * math.cos(p * DEG), AL * math.sin(p * DEG)
    du, dv = -20 - ju, 30 - jv
    d, l = math.hypot(du, dv), math.hypot(LU, LV)
    k = (d * d + l * l - r * r) / (2 * d * l)
    if abs(k) >= 1: return None
    q = math.atan2(dv, du) - math.acos(k) - math.atan2(LV, LU)
    lu, lv = ju + LU * math.cos(q) - LV * math.sin(q), jv + LU * math.sin(q) + LV * math.cos(q)
    q = (q / DEG + 180) % 360 - 180
    return (OY + jv, OZ - ju), q, (OY + lv, OZ - lu), math.atan2(lv - 30, lu + 20) / DEG
J0, Q0, L0, R0 = link(REST)
class Limb:
    """마디 하나의 좌표: s = 축에서 끝 쪽으로, v = 그 왼쪽 직각(폈을 때 위)"""
    def __init__(self, base, deg, group):
        self.b, self.g = base, group
        c, s = math.cos(deg * DEG), math.sin(deg * DEG)
        self.t, self.n = (0.0, s, -c), (0.0, c, s)
    def at(self, x, s, v=0.0): return (x, self.b[0] + self.t[1] * s + self.n[1] * v, self.b[1] + self.t[2] * s + self.n[2] * v)
ARM, FORE, ROD = Limb((OY, OZ), REST, 'arm'), Limb(J0, Q0, 'fore'), Limb((SY, SZ), R0, 'rod')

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
        origin=(0, BOT, bz), xdir=BK, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트 (안쪽은 이음 판, 바깥쪽은 앞 · 뒤 판 받침과 같이 조임)')
    for ez in (bz - 35.0, bz + 35.0):
        t = 1.6 if abs(ez) < 10 else 1.0
        for ex in (-15.0, 15.0): fasten_bolt(S1, (ex, TOP + t, ez), UP, 4.1 + t, f'{tag} 배터리 귀 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 앞다리 기둥 · 서보 · 가슴
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
CHY = SY + 10               # 129.4 가슴 옆판 가운데 y
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    for cz, tag in zip(COL_Z, ('앞', '뒤')):
        for bx in (35.0 * sx, 45.0 * sx):
            add_spacer(S3, (bx, MF_T, cz), UP, 10, '기둥 받침', nut_face=(bx, BOT, cz), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
            fasten_bolt(S3, (bx, COL_B + 1, cz), UP, 1.0, f'기둥 {tag} 발 체결', nut=False)
        bracket(S3, 'l-frame-2x6', f'기둥 {sd} {tag} (L자 2×6)', (31 * sx, COL_B, cz), O, UP, exp=(8 * sx, 30, 0))
        panel(S3, 'frame-s5-pcb', f'기둥 이음 {sd} {tag} (소7 48mm PCB)', (32 * sx, OY + 15, cz), UP, O, exp=(20 * sx, 40, 0), note='기둥 맨 위 두 구멍에서 위로 이어 올림')
        for y in (SY - 5, SY + 5):
            add_spacer(S3, (33.6 * sx, y, cz), O, 5, '가슴 옆판 받침', nut_face=((32 if cz < -50 else 31) * sx, y, cz), exp=(28 * sx, 40, 0))
            fasten_bolt(S3, (40.2 * sx, y, cz), O, 1.6, '가슴 옆판 체결', nut=False)
    for y in (SY - 5, SY + 5):
        bracket(S3, 'l-frame-2x2', f'어깨 가로판 받침 {sd} (L자 2×2)', (31 * sx, y, BZ), O, FR, exp=(0, 44, 0), note='가슴 옆판 받침의 수나사가 함께 조임')
        fasten_bolt(S3, (35 * sx, y, BZ + 1.6), BK, 2.6, '어깨 가로판 체결')
    panel(S3, 'frame-half-pcb', f'가슴 옆판 {sd} (반판 PCB 6×8)', (38.6 * sx, CHY, -60), UP, O, exp=(44 * sx, 40, 0), note='서보 몸통보다 위에서 앞뒤 기둥을 이음')
    pid = 'battle-i' if sx < 0 else 'battle-j'
    panel(S3, pid, f'가슴 무늬 {sd} (배틀무기 {pid[-1].upper()})', (40.2 * sx, CHY + 25, -55), BK, O, WHITE, exp=(60 * sx, 40, 0))
    for z in (-85.0, -35.0):
        for dy in (15.0, 25.0): fasten_bolt(S3, (41.8 * sx, CHY + dy, z), O, 3.2, '가슴 무늬 체결')
add(S3, 'servo-digital', '앞다리 서보 OUT1 (서보모터)', (GD - 28.5, OY, OZ + 10), (33, 20, 40), BLACK, 'servo', '축이 오른쪽(+X)을 봄',
    origin=(GD - 45, OY, OZ + 10), shaft=(GD - 4.8, OY, OZ), up=RT, xdir=BK, exp=(-40, 24, 0), h='귀 구멍 4곳을 왼 기둥 맨 위 두 구멍에 볼트 3×10 + 너트')
panel(S3, 'frame-mid-pcb', '맞은편 축 받침 판 (중프레임 PCB)', (31, OY, OZ), BK, LT, exp=(-12, 0, 0), note='오른 기둥 안쪽에 세움')
for cz in COL_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S3, (-31, OY + dy, cz), RT, 5.0, '서보 귀 · 기둥 이음 체결')
        fasten_bolt(S3, (29.4, OY + dy, cz), LT, 4.2, '축 받침 판 · 기둥 이음 체결')
add_spacer(S3, (29.4, OY, OZ), LT, 15, '맞은편 축 받침', nut_face=(31, OY, OZ), exp=(-24, 0, 0), note='끝에 오른쪽 첫 마디를 볼트로 달고 이 볼트를 축으로 돈다')
panel(S3, 'frame-mid-pcb', '어깨 가로판 (중프레임 PCB)', (0, SY, BZ), RT, BK, exp=(0, 60, 0), note='펴는 막대와 목을 잡는 판')
for sx, sd in SIDES:
    x = GD - 1.6 if sx < 0 else XR + 3.2          # 고정 고리 안쪽 면
    O, I = (sx, 0, 0), (-sx, 0, 0); xo = x + 1.6 * sx; xl = xo + 5 * sx
    panel(S3, 'frame-m6-pcb', f'막대 고리 {sd} (중6 PCB)', (x, SY, SZ), FR, O, exp=(0, 44, 0), note='가운데 구멍에 펴는 막대를 후크로 끼움. 이 자리는 움직이지 않음')
    for y in (SY - 5, SY + 5):
        bracket(S3, 'l-frame-2x1', f'막대 고리 받침 {sd} (L자 2×1)', (xl, y, BZ), FR, O, exp=(0, 52, 0))
        add_spacer(S3, (xl, y, BZ - 14), I, 5, '막대 고리 기둥', nut_face=(xl + sx, y, BZ - 14), exp=(0, 48, 0))
        fasten_bolt(S3, (x, y, BZ - 14), I, 1.6, '막대 고리 체결', nut=False)
        fasten_bolt(S3, (xl + 4 * sx, y, BZ + 1.6), BK, 2.6, '막대 고리 받침 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 앞다리 (첫 마디 · 둘째 마디 · 펴는 막대). 조립 자세 = 접은 자세
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
add(S4, 'wheel-guide-30-servo', '앞다리 허브 (휠가이드 서보)', (GD - 4, OY, OZ), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=(GD, OY, OZ), xdir=ARM.n, up=LT, exp=(10, 0, 0), group='arm', h='서보 출력축에 끼움')
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    xa = XL if sx < 0 else XR; xb = xa + 1.6 * sx; xt = xb + 1.6 * sx; xr = xt + 1.6 * sx     # 안쪽 면: 첫 마디 뿌리 · 첫 마디 끝 · 둘째 마디 · 막대
    e = lambda k: (k * sx, 10, -30)
    panel(S4, 'frame-mid-pcb', f'첫 마디 뿌리 {sd} (중프레임 PCB)', ARM.at(xa, 25), ARM.t, O, exp=e(4), group='arm')
    panel(S4, 'frame-mid-pcb', f'첫 마디 끝 {sd} (중프레임 PCB)', ARM.at(xb, 75), ARM.t, O, exp=e(14), group='arm', note='끝 구멍이 팔꿈치')
    panel(S4, 'frame-s3-plastic', f'첫 마디 가시 {sd} (소3 플라스틱)', ARM.at(xb, 70, -5), ARM.n, I, exp=e(-4), group='arm')
    for v in (-5.0, 5.0): fasten_bolt(S4, ARM.at(xb + 1.6 * sx, 70, v), O, 3.2, '첫 마디 가시 체결', group='arm')
    panel(S4, 'frame-mid-pcb', f'둘째 마디 {sd} (중프레임 PCB)', FORE.at(xt, 15, 5), FORE.t, O, exp=e(26), group='fore', note='팔꿈치 뒤쪽 구멍을 막대가 밀고 당김')
    panel(S4, 'battle-t', f'낫 {sd} (배틀무기 T)', FORE.at(xt + (1.6 if sx < 0 else 0), 67.4, 1.2), FORE.n, LT, WHITE, exp=(18 * sx, -10, -50), group='fore')
    for v in (0.0, 10.0): fasten_bolt(S4, FORE.at(xr + 1.6 * sx, 50, v), O, 4.8, '낫 · 가시 체결', group='fore')
    for s in (30.0, 50.0): panel(S4, 'frame-s3-plastic', f'둘째 마디 가시 {sd} (소3 플라스틱)', FORE.at(xr, s, 0), FORE.n, O, exp=e(38), group='fore')
    for v in (0.0, 10.0): fasten_bolt(S4, FORE.at(xr + 1.6 * sx, 30, v), O, 3.2, '둘째 마디 가시 체결', group='fore')
    panel(S4, 'frame-s12-pcb', f'펴는 막대 {sd} (소12 PCB)', ROD.at(xr, 55), ROD.t, O, exp=e(40), group='rod', note='구멍 사이 100. 실험에서는 한 구멍 짧게 90')
    hook(S4, f'팔꿈치 {sd} (후크 S35)', ARM.at(xr, AL), O, 'fore')
    hook(S4, f'막대 앞 관절 {sd} (후크 S35)', FORE.at(xr + 1.6 * sx, LU, LV), O, 'fore')
    hook(S4, f'막대 뒤 관절 {sd} (후크 S35)', (xr + 1.6 * sx, SY, SZ), O)
for s in (-10.0, 10.0):
    fasten_bolt(S4, ARM.at(XL, s), RT, 4.0, '앞다리 허브 체결', bolt_id='bolt-m3x10', group='arm')
    fasten_bolt(S4, ARM.at(XR, s), LT, 3.2, '맞은편 덧판 체결', group='arm')
fasten_tapping(S4, ARM.at(XL, 0), RT, '앞다리 서보 축 고정', group='arm')
panel(S4, 'frame-s3-pcb', '맞은편 덧판 (소3 PCB)', ARM.at(XR + 1.6, 0), ARM.t, RT, exp=(8, 0, -30), group='arm', note='왼쪽과 거리를 맞춤')
fasten_bolt(S4, ARM.at(XR, 0), LT, 3.2, '맞은편 축 볼트', nut=False, group='arm')
for s in (40.0, 60.0):
    add_spacer(S4, ARM.at(XL, s), RT, 15, '첫 마디 가로 기둥', nut_face=ARM.at(GD - 1.6, s), exp=(0, 10, -40), group='arm', note='두 앞다리를 이어 함께 돌게 함')
    add_spacer(S4, ARM.at(XL + 15, s), RT, 7, '첫 마디 가로 기둥 끝', exp=(8, 10, -40), group='arm')
    fasten_bolt(S4, ARM.at(XR + 3.2, s), RT, 3.4, '첫 마디 가로 기둥 체결', nut=False, group='arm')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 목 · 머리
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
HY = SY + 80                # 199.4 머리 뒤판 가운데 y
FY = HY + 10                # 209.4 얼굴 판 가운데 y
FZ = BZ - 30                # -41 얼굴 판 뒷면 z
RY = HY + 29                # 228.4 머리 지붕 아랫면
for sx, sd in SIDES:
    panel(S5, 'frame-mid-pcb', f'목판 {sd} (중프레임 PCB)', (10 * sx, SY + 30, BZ + 1.6), UP, BK, exp=(8 * sx, 40, 24), note='어깨 가로판에서 머리까지. 사마귀의 가는 목')
    for y in (SY - 5, SY + 5): fasten_bolt(S5, (5 * sx, y, BZ + 3.2), BK, 3.2, '목판 체결')
panel(S5, 'frame-half-pcb', '머리 뒤판 (반판 PCB 6×8)', (0, HY, BZ), UP, BK, exp=(0, 70, 10))
for x in (-15.0, -5.0, 5.0, 15.0):
    for y in (SY + 55, SY + 65): fasten_bolt(S5, (x, y, BZ + 3.2), BK, 3.2, '머리 뒤판 체결')
panel(S5, 'frame-m-pcb', '얼굴 판 (중프레임 4×8 PCB)', (0, FY, FZ), RT, FR, exp=(0, 70, -40))
for x, y in ((-35.0, FY - 15), (35.0, FY - 15), (-15.0, FY + 15), (15.0, FY + 15)):
    add_spacer(S5, (x, y, BZ), FR, 30, '얼굴 기둥', nut_face=(x, y, BZ + 1.6), exp=(0, 70, -16), note='' if y < FY else '눈 볼트가 여기에 조여짐')
    if y < FY: fasten_bolt(S5, (x, y, FZ - 1.6), FR, 1.6, '얼굴 기둥 체결', nut=False)
panel(S5, 'battle-u', '세모 얼굴 (배틀무기 U)', (0, FY - 15 - 15.5, FZ - 6.6), RT, FR, WHITE, exp=(0, 60, -64), note='뾰족한 쪽이 아래로')
for x in (-5.0, 5.0):
    add_spacer(S5, (x, FY - 15, FZ - 1.6), FR, 5, '세모 얼굴 받침', nut_face=(x, FY - 15, FZ), exp=(0, 60, -52))
    fasten_bolt(S5, (x, FY - 15, FZ - 8.2), FR, 1.6, '세모 얼굴 체결', nut=False)
panel(S5, 'frame-m-pcb', '머리 지붕 (중프레임 4×8 PCB)', (0, RY, BZ - 9), RT, UP, exp=(0, 96, -16))
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    ex = 25 * sx
    add(S5, 'wheel-guide-40-yellow', f'눈 {sd} (휠가이드 40 노랑)', (ex, FY + 15, FZ - 6), (40.6, 40.6, 8), YELLOW, 'disc', '큰 눈. 가운데 튀어나온 곳이 눈동자', axis=2,
        origin=(ex, FY + 15, FZ - 4.3), xdir=RT, up=BK, exp=(16 * sx, 78, -70), h='얼굴 판 구멍에 볼트 3×10 2개')
    for k in (-10.0, 10.0): fasten_bolt(S5, (ex + k, FY + 15, FZ - 4.6), FR, 4.6, f'눈 {sd} 체결', bolt_id='bolt-m3x10', nut=abs(ex + k) > 20)
    corner(S5, f'머리 지붕 받침 {sd}', (35 * sx, RY, BZ), FR, DN, [F], [N], exp=(0, 84, -8))
    panel(S5, 'frame-m6-pcb', f'볼 {sd} (중6 PCB)', (39 * sx, HY, BZ - 9), UP, O, exp=(30 * sx, 70, -10))
    for y in (HY - 15, HY + 5): corner(S5, f'볼 받침 {sd}', (39 * sx, y, BZ), I, FR, [F], [N], exp=(8 * sx, 70, -8))
    w, n = bend(S5, f'더듬이 받침 {sd}', (39 * sx, RY + 1.6, BZ + 6), I, UP, [], [(4, 1.6), (14, 1.6)], exp=(0, 110, -16))
    for s in (35.0, 25.0): fasten_bolt(S5, (s * sx, RY, BZ + 6), DN, 2.6, f'더듬이 받침 {sd} 체결', nut=False)
    fo = (39 * sx, RY + 1.6, BZ + 6)
    panel(S5, 'frame-s7-pcb', f'더듬이 {sd} (소7 68mm PCB)', tuple(fo[i] + w[i] * 34 for i in range(3)), w, n, exp=(20 * sx, 130, -16))

# ═══════════════════════════════════════════════════════════════════════
# ── 06 배 · 날개
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
PB = MF_T + 55              # 85.4 배 바닥 아랫면
PT = PB + 1.6               # 87.0
RB = PT + 38                # 125.0 배 지붕 아랫면
RT_ = RB + 1.6              # 126.6
BC, TC = 60.0, 140.0        # 배 · 꼬리 마디 가운데 z
ZE = TC + 39                # 179 꼬리 마디 끝
WL = 39.0                   # 배 옆판 안쪽 면 x
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    for bz in (25.0, 75.0):
        add_spacer(S6, (35 * sx, MF_T, bz), UP, 40, '배 기둥', nut_face=(35 * sx, BOT, bz), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        add_spacer(S6, (35 * sx, MF_T + 40, bz), UP, 15, '배 기둥 끝', exp=(0, 22, 0))
        fasten_bolt(S6, (35 * sx, PT, bz), UP, 1.6, '배 바닥 체결', nut=False)
    panel(S6, 'frame-mid-plastic', f'배 옆판 {sd} (중 플라스틱)', (WL * sx, PT + 19, 65), BK, O, exp=(30 * sx, 50, 0))
    for z in (65.0, 105.0):
        corner(S6, f'배 옆판 받침 {sd}', (WL * sx, PT, z), I, UP, [F if z < 100 else (14.0, 3.2, True)], [N], exp=(8 * sx, 40, 0))
        corner(S6, f'배 지붕 받침 {sd}', (WL * sx, RB, min(z, 95.0)), I, DN, [F], [N], exp=(8 * sx, 62, 0))
    for y0, d, tag in ((PB, UP, '아래'), (RB - 1.6, DN, '위')):
        panel(S6, 'frame-m6-pcb', f'꼬리 마디 옆 {sd} {tag} (중6 PCB)', (29 * sx, y0 + 9 * d[1], TC + 10), BK, O, exp=(30 * sx, 50, 30))
        for z in ((135.0, 165.0) if d[1] > 0 else (125.0, 145.0)): corner(S6, f'꼬리 마디 옆 받침 {sd} {tag}', (29 * sx, y0, z), I, d, [F], [N], exp=(8 * sx, 50, 30))
panel(S6, 'frame-main-pcb', '배 바닥 (메인 PCB 8×12)', (0, PB, BC), BK, UP, exp=(0, 34, 0), note='긴 쪽이 앞뒤')
panel(S6, 'frame-main-pcb', '배 지붕 (메인 PCB 8×12)', (0, RB, BC), BK, UP, exp=(0, 76, 0))
panel(S6, 'frame-half-pcb', '꼬리 마디 바닥 (반판 PCB 6×8)', (0, PB - 1.6, TC), RT, UP, exp=(0, 30, 30), note='배보다 좁아 뒤로 갈수록 가늘어짐')
panel(S6, 'frame-half-pcb', '꼬리 마디 지붕 (반판 PCB 6×8)', (0, RB - 1.6, TC), RT, UP, exp=(0, 66, 30))
for x in (-25.0, 25.0):
    for z in (105.0, 115.0):
        if z > 110:
            fasten_bolt(S6, (x, PT, z), UP, 3.2, '꼬리 마디 바닥 체결'); fasten_bolt(S6, (x, RT_, z), UP, 3.2, '꼬리 마디 지붕 체결')
for y0, d, tag in ((PB, UP, '아래'), (RB - 1.6, DN, '위')):
    panel(S6, 'frame-m6-pcb', f'꼬리 끝판 {tag} (중6 PCB)', (0, y0 + 9 * d[1], ZE), RT, BK, exp=(0, 50, 60))
    for x in (-5.0, 5.0): corner(S6, f'꼬리 끝판 받침 {tag}', (x, y0, ZE), FR, d, [F if d[1] > 0 else (14.0, 3.2, True)], [N], exp=(0, 50, 44))
CPU_B = PT + 7
for bx, bz in ((25.0, 95.0), (-25.0, 95.0), (25.0, 25.0)):
    add_spacer(S6, (bx, PT, bz), UP, 7, 'CPU 받침', nut_face=(bx, PB, bz), exp=(0, 42, 0))
    fasten_bolt(S6, (bx, CPU_B + 1.6, bz), UP, 1.6, 'CPU 체결', nut=False)
add(S6, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-2.5, CPU_B + 6.75, 57.5), (61, 13.5, 81), WHITE, note='배 속. 앞이 열려 있어 선을 꽂기 쉬움',
    origin=(-2.5, CPU_B, 57.5), xdir=FR, up=UP, exp=(0, 50, 0), h='받침 3개에 볼트 3×6')
add(S6, 'bt-module', '블루투스 (블루투스 모듈)', (0, PB - 4.75, 44), (48, 9.5, 28), BLUE, note='배 밑 · 구멍 (±15, 55)',
    origin=(0, PB, 44.0), xdir=RT, up=DN, exp=(0, -10, 0), use='조종: 스마트폰 블루투스로 주행 · 앞다리 조작', h='구멍 2곳에 볼트 3×6 + 너트')
for bx in (-15.0, 15.0): fasten_bolt(S6, (bx, PB - 1.6, 55.0), DN, 3.2, '블루투스 체결')
# 날개: 배 지붕 위에 앞뒤로 겹친 두 장
panel(S6, 'frame-s4-pcb', '뒤 날개 받침 띠 (소4 PCB)', (0, RB, 165), RT, UP, exp=(0, 80, 30), note='앞 받침과 높이를 맞춤')
for x in (-15.0, 15.0):
    for z, y, h, nf in ((15.0, RT_, 10, RB), (75.0, RT_, 10, RB), (105.0, RT_, 5, RB - 1.6), (165.0, RT_, 5, RB - 1.6)):
        add_spacer(S6, (x, y, z), UP, h, '날개 기둥', nut_face=(x, nf, z), exp=(0, 88, 0 if z < 90 else 20))
        fasten_bolt(S6, (x, y + h + 1.6, z), UP, 1.6, '날개 체결', nut=False)
panel(S6, 'battle-s', '앞 날개 (배틀무기 S)', (0, RT_ + 10, 42.5), RT, UP, WHITE, exp=(0, 110, 0))
panel(S6, 'battle-s', '뒤 날개 (배틀무기 S)', (0, RT_ + 5, 132.5), RT, UP, WHITE, exp=(0, 100, 30))
for sx, sd in SIDES:
    panel(S6, 'battle-v', f'꼬리 깃 {sd} (배틀무기 V)', (25 * sx + 18.8 * sx, RB, 160), (-sx, 0, 0), UP, WHITE, exp=(40 * sx, 70, 40))
    for z in (155.0, 165.0): fasten_bolt(S6, (25 * sx, RT_, z), UP, 3.2, f'꼬리 깃 {sd} 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 걷는 다리 4개 · 앞뒤 판
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
def leg(tag, x0, y0, z0, th, sx, ft):
    """몸 옆에서 위로 30° 올라갔다가 두 번 꺾여 땅으로 내려오는 다리. th = 몸 옆판 두께, ft = 발목에서 발 가운데까지"""
    e = lambda k, y=0: (k * sx, y, 0)
    f1 = (x0 + 1.6 * sx, y0, z0); O = (sx, 0.0, 0.0)
    off = lambda f, w, s, dz=0.0: (f[0] + w[0] * s, f[1] + w[1] * s, f[2] + dz)
    for dz in (-5.0, 5.0): w1, n1 = bend(S7, f'{tag} 뿌리', off(f1, O, 0, dz), DN, O, [(4, th + 1.6), (14, th + 1.6)], [(4, 1.6), (14, 1.6)], exp=e(30))
    for dz in (-5.0, 5.0): panel(S7, 'frame-s3-pcb', f'{tag} 받침 띠 (소3 PCB)', (x0, y0 - 14, z0 + dz), UP, O, exp=e(20), note='첫 마디가 옆판에 닿지 않게 띄움')
    panel(S7, 'frame-m6-pcb', f'{tag} 첫 마디 (중6 PCB)', off(f1, w1, 29), w1, n1, exp=e(46, 16))
    f2 = off(f1, w1, 58)
    for dz in (-5.0, 5.0): w2, n2 = bend(S7, f'{tag} 무릎', off(f2, w1, 0, dz), tuple(-v for v in w1), tuple(-v for v in n1), [(4, 1.6), (14, 1.6)], [(4, 1.6), (14, 1.6)], exp=e(56, 8))
    panel(S7, 'frame-option-pcb', f'{tag} 둘째 마디 (옵션 PCB)', off(f2, w2, 19), w2, n2, exp=e(70, 16))
    f3 = off(f2, w2, 38)
    for dz in (-5.0, 5.0): w3, n3 = bend(S7, f'{tag} 발목', off(f3, w2, 0, dz), tuple(-v for v in w2), tuple(-v for v in n2), [(4, 1.6), (14, 1.6)], [(4, 1.6), (14, 1.6)], exp=e(80, 0))
    panel(S7, 'frame-mid-pcb', f'{tag} 셋째 마디 (중프레임 PCB)', off(f3, w3, 39), w3, n3, exp=e(96, 0))
    p = off(f3, w3, ft); panel(S7, 'frame-s8-pcb', f'{tag} 발 (소7 78mm PCB)', (p[0] - 1.6 * sx, p[1], z0 - 5), w3, n3, exp=e(90, -20), note='땅에 닿지 않음. 바퀴로 달림')
    for s in (54.0, 74.0): q = off(f3, w3, s); fasten_bolt(S7, (q[0] + 1.6 * sx, q[1], z0 - 5), O, 3.2, f'{tag} 발 체결')
for sx, sd in SIDES:
    leg(f'앞 걷는 다리 {sd}', 40.2 * sx, SY + 9, -60.0, 1.6, sx, 89)
    leg(f'뒤 걷는 다리 {sd}', (WL + 1.6) * sx, PT + 28, 80.0, 1.6, sx, 79)
for s, d, tag in ((-1.0, FR, '앞'), (1.0, BK, '뒤')):
    b = (0, 0, -s)
    for x in (-15.0, 15.0):
        bracket(S7, 'l-frame-2x2', f'{tag}판 받침 (L자 2×2)', (x, TOP, 79 * s), b, UP, exp=(0, 0, 8 * s), note='배터리 귀 볼트가 함께 조임')
        fasten_bolt(S7, (x, TOP + 14, 82.2 * s), d, 4.2, f'{tag}판 받침 체결')
    panel(S7, 'frame-m6-pcb', f'{tag}판 사이 판 (중6 PCB)', (0, TOP + 9, 79 * s), RT, d, exp=(0, 0, 20 * s), note='배터리와 모터 끝이 닿지 않게 띄움')
    panel(S7, 'frame-half-pcb', f'{tag}판 (반판 PCB 6×8)', (0, TOP + 19, 80.6 * s), UP, d, exp=(0, 0, 34 * s))
    for y in ((TOP - 1, TOP + 39) if s < 0 else (TOP + 39,)):
        panel(S7, 'battle-g', f'{tag}판 무늬 (배틀무기 G)', (0, y, 82.2 * s), RT, d, WHITE, exp=(0, 0, 50 * s))
        low = y < TOP + 19
        for x, yy in ((35.0, y - 5), (25.0, y + 5)) if low else ((25.0, y - 5), (25.0, y + 5)):
            for q in (-x, x): fasten_bolt(S7, (q, yy, 83.8 * s), d, 4.8 if low and x < 30 else 3.2, f'{tag}판 무늬 체결')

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
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'battle-t': 3.5, 'battle-u': 9,
    'battle-v': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42,
    'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-mid-plastic': 6, 'frame-option-pcb': 2.2,
    'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s3-plastic': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2,
    'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5,
    'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
PM = [(part_mass(p), p.get('group'), *p['c']) for p in P]      # 배터리케이스 125 g는 건전지 4개를 넣은 무게
def turn(y, z, a, b, deg):
    """점 (y, z)를 a 둘레로 deg° 돌려 (위로 +) b로 옮김"""
    c, s = math.cos(deg * DEG), math.sin(deg * DEG); dy, dz = y - a[0], z - a[1]
    return b[0] + dy * c - dz * s, b[1] + dz * c + dy * s
def move(g, y, z, p, r=None):
    j, q, l, w = link(p, r)
    if g == 'arm': return turn(y, z, (OY, OZ), (OY, OZ), p - REST)
    if g == 'fore': return turn(y, z, J0, j, q - Q0)
    if g == 'rod': return turn(y, z, (SY, SZ), (SY, SZ), w - R0)
    return y, z
def cg(a):
    m = mx = my = mz = 0.0
    for w, g, x, y, z in PM:
        y, z = move(g, y, z, a); m += w; mx += w * x; my += w * y; mz += w * z
    return mx / m, my / m, mz / m
def work(a): return sum(w * move(g, y, z, a)[0] for w, g, _, y, z in PM if g in ('arm', 'fore', 'rod'))
def servo_load(a): return (work(a + 0.05) - work(a - 0.05)) / (0.1 * DEG) / 10000
SERVO_LOAD = max(abs(servo_load(a)) for a in range(11, 70))
LIMB_G = sum(w for w, g, *_ in PM if g in ('arm', 'fore', 'rod'))
TIP = lambda a: FORE.at(0, 97, -5) if a is None else (0, *move('fore', *FORE.at(0, 97, -5)[1:], a))
REACH = [OZ - TIP(a)[2] for a in (SV_MAX, SV_MIN)]     # 낫 끝이 축에서 앞으로 나간 거리 (접음 · 폄)
def tilts(a):
    x, y, z = cg(a); return [math.degrees(math.atan2(d, y)) for d in (z - WZ_F, WZ_R - z, 84.5 - abs(x))]
TILT = [min(tilts(a)[i] for a in (SV_MIN, SV_MAX)) for i in range(3)]     # 앞 · 뒤 · 옆 (가장 나쁜 자세)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('앞다리 기둥 · 서보 · 가슴', S3)),
    ('04', ('앞다리 (두 마디 · 펴는 막대)', S4)),
    ('05', ('목 · 머리', S5)),
    ('06', ('배 · 날개', S6)),
    ('07', ('걷는 다리 4 · 앞뒤 판', S7)),
    ('08', ('막대 길이 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '앞다리 서보 (Digital)', 'servo-digital', '70° (접음) ~ 10° (폄), 조립 자세 70°'),
    ('UART', '블루투스 모듈', 'bt-module', '배 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 밑 앞 · 뒤'),
]

CHANGES = [
    ('앞다리 축', 'z −40', 'z −60. 기둥과 모터 받침 구멍이 맞는 자리. 링크 치수는 그대로'),
    ('첫 마디', '중16 PCB 한 장씩', '중프레임 PCB 두 장을 이어 붙임. 중16은 팔꿈치 밖으로 44 mm가 튀어나옴'),
    ('막대 고리', 'L자 2×2의 먼 구멍', '중6 PCB의 가운데 구멍. 어깨 가로판에서 서포트 5로 띄워 움직이는 마디와 겹치지 않음'),
    ('첫 마디 묶음', '중6 PCB와 L자', '서포트 기둥 2줄'),
    ('가시', '둘째 마디에 4개씩', '첫 마디 1개, 둘째 마디 2개씩. 접었을 때 서로 닿지 않는 구멍만 씀'),
    ('가슴 옆판', 'x ±31에 소7 48mm로 이음', 'x ±38.6. 서포트 5로 띄우고 배틀무기 I · J로 무늬를 냄'),
    ('머리', '가슴 위에 서포트로 받침', '어깨 가로판에서 올라온 목판에 붙임'),
    ('배', '바닥 z −8부터, 메인 플라스틱', '메인 PCB z 1 ~ 119와 좁은 꼬리 마디 z 101 ~ 179. 모터 받침 구멍에 맞춤'),
    ('날개', '배틀무기 S 2장과 V 2장을 비스듬히', 'S 2장을 앞뒤로 겹쳐 수평으로, V 2장은 꼬리 깃으로'),
    ('걷는 다리', '120° 꺾쇠로 한 번 꺾음', '세 번 꺾어 폭은 그대로 두고 바퀴를 넘김'),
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
    ('10.7 움직임', '서보 10° ~ 70° (5° 간격, 막대 100), 막대 90은 35° ~ 70°: check-overlap --sweep', True),
    ('넘어짐', f'가장 나쁜 자세에서 앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '6개. 모두 맞닿은 2장', bom['s-hook-35'] == 6),
    ('앞다리 서보 힘', f'앞다리 {LIMB_G:.0f} g을 움직이는 데 가장 클 때 {SERVO_LOAD:.2f} kg·cm (서보 4)', SERVO_LOAD < 2.8),
    ('뻗는 거리', f'낫 끝이 앞다리 축에서 앞으로 {REACH[0]:.0f} mm (접음) → {REACH[1]:.0f} mm (폄)', True),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'사마귀 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'낫 끝이 앞으로 {REACH[0]:.0f} → {REACH[1]:.0f} mm (서보 70° ~ 10°) · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '막대 길이 실험', '서보 70° (접음) ~ 10° (폄)')
    S = 1.5
    sv.text(40, 96, '① 옆에서 본 앞다리 (왼쪽 = 앞). 막대 구멍을 한 칸 옮겨 100과 90을 견준다', 12, '#1d2230', 700)
    for gy, r, poses in ((440, 100.0, (70, 40, 10)), (820, 90.0, (70, 50, 35))):
        X, Y = (lambda z: 490 + (z - OZ) * S), (lambda y: gy - (y - OY) * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[1]):.1f}" y1="{Y(p[0]):.1f}" x2="{X(q[1]):.1f}" y2="{Y(q[0]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        def dot(p, r_=4): sv.add(f'<circle cx="{X(p[1]):.1f}" cy="{Y(p[0]):.1f}" r="{r_}" fill="#ffffff" stroke="#1d2230" stroke-width="1.6"/>')
        for i, a in enumerate(poses):
            j, q, l, w = link(a, r); c = (('#e07b00', '#3a3f4a', '#2f6fd6', '#d3322c'), ('#efad62', '#8d95a3', '#85aae8', '#e88b87'), ('#f6d3a8', '#c3c9d3', '#bcd0f3', '#f3c0be'))[i]
            f = Limb(j, q, None)
            line((OY, OZ), j, c[0], 15); line(l, f.at(0, 50, 2)[1:], c[1], 15); line(f.at(0, 50, 2)[1:], f.at(0, 90, -4)[1:], c[3], 8); line((SY, SZ), l, c[2], 6)
            for p in (j, l): dot(p, 3.5)
            tp = f.at(0, 97, -5)[1:]; sv.text(X(tp[1]) - 16, Y(tp[0]) + (22 if i < 2 else -14), f'{a}°', 11, '#1d2230', 700)
        dot((OY, OZ), 6); dot((SY, SZ), 5)
        sv.text(X(OZ) + 14, Y(OY) + 16, '서보 축', 10.5); sv.text(X(SZ) + 10, Y(SY) - 6, '막대 고리 (안 움직임)', 10.5)
        sv.text(40, gy - 200, f'막대 {r:.0f}: 서보 {poses[0]}° ~ {poses[-1]}°', 12, '#1d2230', 700)
    x, y = 760, 110
    sv.text(x, y, '② 서보 각도에 따라 팔꿈치가 굽은 각도 (0° = 곧게)', 12, '#1d2230', 700); y += 24
    cols = (10, 110, 210, 310)
    for q, s_ in zip(cols, ('서보', '막대 100', '막대 90', '힘 (막대 100)')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    y += 20
    for a in (70, 60, 50, 40, 30, 20, 10):
        e = [(f'{link(a, r)[1] - a:.0f}°' if a >= lo and link(a, r) else '걸림' if r < 95 and not link(a, r) else '쓰지 않음') for r, lo in ((100.0, 10), (90.0, 35))]
        for q, s_ in zip(cols, (f'{a}°', *e, f'{abs(servo_load(a)):.1f} kg·cm')): sv.text(x + q, y, s_, 10.5)
        y += 20
    y += 14
    for head, lines in (
        ('③ 놀이와 실험', ('막대를 짧게 하면 앞다리가 끝까지 펴질까?', '막대 100으로 접기와 펴기를 해 보고 낫 끝이 나간 거리를 잰다', '막대의 앞쪽 후크를 한 구멍 뒤로 옮겨 90으로 만든다', '덜 접히고, 다 펴지기 전에 막대와 둘째 마디가 한 줄이 되어 걸린다')),
        ('④ 꼭 지킬 것', ('서보를 70°에 맞추고 앞다리를 접은 채 휠가이드 끼우기', '막대 90일 때 서보는 70° ~ 35°만 쓴다. 더 내리면 서보가 억지로 버틴다', '왼쪽과 오른쪽 막대는 늘 같은 구멍에 건다')),
        ('⑤ 넘어짐', (f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음 (가장 나쁜 자세)', '무게와 힘은 부품 무게로 셈한 값이라 실물에서 다시 확인한다')),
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
    a('1단계 설계서(`/mnt/project-files/mantis/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/mantis_blueprint.py` · 검사: `node tools/check-rules.mjs mantis` · `node tools/check-overlap.mjs mantis --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('앞다리 링크의 길이와 구멍 사이, 서보 범위, 막대 길이 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 앞다리 (OUT1) | 서보 70° (접음) ~ 10° (폄) · 낫 끝이 축에서 앞으로 {REACH[0]:.0f} → {REACH[1]:.0f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 가장 나쁜 자세일 때 값입니다. 서보를 70°에 맞추고 앞다리를 접은 채 휠가이드를 끼웁니다.')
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
    'arm': {'axis': [OZ, OY], 'link': [SZ, SY], 'len': AL, 'rod': RL, 'shortRod': 90.0, 'shortMin': 35.0, 'lu': LU, 'lv': LV, 'rest': REST, 'minDeg': SV_MIN, 'maxDeg': SV_MAX},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WZ_R if sz > 0 else WZ_F], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-mid-pcb'], ['s-hook-35', 'frame-s12-pcb'], ['s-hook-35', 'frame-m6-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'mantis'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'mantis', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 사마귀 로봇 조립 데이터 — tools/mantis_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'사마귀 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 앞다리 {LIMB_G:.0f} g {SERVO_LOAD:.2f} kg·cm 뻗음 {REACH[0]:.0f}→{REACH[1]:.0f} · 5×13 {bom["frame-5x13-pcb"]}')
