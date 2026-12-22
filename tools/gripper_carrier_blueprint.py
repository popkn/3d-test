# 집게 운반차 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/gripper-carrier/1단계_구조설계.md
#   배우는 것 = 길이가 같은 다리 두 개(평행사변형)로 잡으면 집게 판이 기울지 않는다 (중학교 1학년). 서보 1개가 집게를 여닫고 바퀴 4개로 옮긴다. 센서 0개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/gripper_carrier_blueprint.py → gripper-carrier/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/gripper-carrier/assembly.js
#        검사: node tools/check-rules.mjs gripper-carrier · node tools/check-overlap.mjs gripper-carrier --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'gripper-carrier')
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
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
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
    'l-frame-2x6': '프레임 2×6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'pc-frame-45x60': 'PC 프레임 45×60 [투명]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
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

ROBOT_NAME = '집게 운반차'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'pc-frame-45x60': (45, 60), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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

# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞(집게) = −Z)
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
DB = MF_T + 30              # 60.4 짐칸 바닥 아랫면
DT = DB + 1.6               # 62.0 짐칸 바닥 윗면
PB = DT + 25                # 87.0 다리 받침 아랫면
HF = PB + 1.6               # 88.6 다리 받침 윗면 = 다리 밑면
DECK = TOP + 8.6            # 38.0 서보 받침 판 밑면
EAR = DECK + 28.2           # 66.2 서보 귀 밑면
HR = EAR + 23.4             # 89.6 서보 막대 밑면 (다리 받침 위를 1 mm 떠서 지나감)
PZ, SZ = -45.0, -80.0       # 다리 축 · 서보 축의 z
PO, PI_ = 55.0, 35.0        # 바깥 · 안쪽 다리 축의 x
LEG, LV, RA = 60.0, 30.0, 25.0      # 다리 축에서 집게 바까지 · 미는 막대까지, 서보 막대 구멍
RODS = {'R': 55.0, 'L': 50.0}
S_CLOSE, S_OPEN = 79, 29    # 서보: 막대 앞 구멍이 오른쪽 0°, 앞 90°
def horn(k, s):
    """서보 막대 끝 (x, z)"""
    a = s * DEG; q = 1.0 if k == 'R' else -1.0
    return q * RA * math.cos(a), SZ - q * RA * math.sin(a)
def leg(k, s):
    """서보 s°일 때 다리가 바깥으로 벌어진 각 (°)"""
    sx = 1.0 if k == 'R' else -1.0; h = horn(k, s); rod = RODS[k]
    dx, dy = sx * h[0] - PO, PZ - h[1]; d = math.hypot(dx, dy)
    return 90 - (math.atan2(dy, dx) - math.acos((LV * LV + d * d - rod * rod) / (2 * LV * d))) / DEG
REST = float(S_CLOSE)       # 조립 자세 = 오므림
class Leg:
    """다리 좌표: at(x0, y, r) = 축 x0에서 다리를 따라 앞으로 r"""
    def __init__(self, sx, m): self.sx, self.t = sx, (sx * math.sin(m * DEG), 0.0, -math.cos(m * DEG))
    def at(self, x0, y, r): return (self.sx * x0 + self.t[0] * r, y, PZ + self.t[2] * r)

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
def eye(sheet, name, c, along, zf, stacks, e, group=None):
    """노란 눈무늬: 서포트 10 두 개 위에 노란 휠가이드 + 검은 휠가이드. c = 가운데 (x, y), stacks = 두 구멍의 판 두께"""
    for s, t in zip((-10.0, 10.0), stacks):
        p = (c[0] + along[0] * s, c[1] + along[1] * s)
        add_spacer(sheet, (*p, zf), FR, 10, f'{name} 기둥', nut_face=(*p, zf + t), exp=pl(e, (FR, 10)), group=group)
        fasten_bolt(sheet, (*p, zf - 16), FR, 6.0, f'{name} 체결', nut=False, bolt_id=M10, group=group)
    disc(sheet, 'wheel-guide-40-yellow', f'{name} (휠가이드 40 노랑)', (*c, zf - 10), FR, along, YELLOW, pl(e, (FR, 22)), group=group)
    disc(sheet, 'wheel-guide-30-nylon', f'{name} 가운데 (휠가이드 Ø30)', (*c, zf - 13), FR, along, BLACK, pl(e, (FR, 34)), group=group)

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
        origin=(0, BOT, bz), xdir=BK, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳. 앞 배터리는 서보 받침 기둥에, 나머지는 볼트 3×10 + 너트')
    for ez in (bz - 35.0, bz + 35.0):
        t = {5.0: 3.2}.get(ez, 0.0)
        for ex in (-15.0, 15.0):
            if ez < 0: fasten_bolt(S1, (ex, BOT - 2.5, ez), DN, 5.7 if ez < -9 else 5.7, f'{tag} 배터리 귀 체결', bolt_id=M10, nut=False)
            else: fasten_bolt(S1, (ex, TOP + t, ez), UP, 4.1 + t, f'{tag} 배터리 귀 체결', bolt_id=M10)
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 6.35, 16), (48, 9.5, 28), BLUE, note='이음 판 위 뒤쪽',
    origin=(0, TOP + 1.6, 16.0), xdir=RT, up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 집게 조작', h='구멍 2곳에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 뒤 배터리 귀를 한 번에')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 서보 · 받침 · 보드
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
panel(S3, 'frame-5x13-pcb', '서보 받침 판 (프레임 5×13 PCB)', (0, DECK, -50), BK, UP, exp=(0, 14, -10), note='차체 앞으로 내민 판')
panel(S3, 'frame-s4-pcb', '서보 받침 높임 띠 (소4 PCB)', (0, TOP, -75), RT, UP, exp=(0, 6, 0), note='이음 판 두께만큼 높임')
for x in (-15.0, 15.0):
    for z, y in ((-75.0, TOP + 1.6), (-5.0, TOP + 1.6)):
        add_spacer(S3, (x, DECK, z), DN, 7, '서보 받침 기둥', nut_face=(x, DECK + 1.6, z), exp=(0, 10, 0), note='아래에서 배터리 귀 볼트가 조임')
for z in (-95.0, -45.0): panel(S3, 'frame-s4-pcb', '서보 높임 띠 (소4 PCB)', (0, DECK + 1.6, z), RT, UP, exp=(0, 17, -10), note='서보 막대가 다리 받침 위를 지나가게 높임')
for x in (-5.0, 5.0):
    for z in (-95.0, -45.0):
        add_spacer(S3, (x, DECK + 3.2, z), UP, 25, '서보 기둥', nut_face=(x, DECK, z), exp=(0, 20, -10))
        fasten_bolt(S3, (x, EAR + 2.4, z), UP, 2.4, '서보 귀 체결', nut=False)
add(S3, 'servo-digital', '집게 서보 OUT1 (서보모터)', (0, HR - 28.5, -70), (20, 33, 40), BLACK, 'servo', '축이 위를 봄',
    origin=(0, HR - 45, -70), shaft=(0, HR - 4.8, SZ), up=UP, xdir=FR, exp=(0, 36, -10), h='귀 구멍 4곳을 서보 기둥 위에 볼트 3×6')
panel(S3, 'frame-s12-pcb', '앞 기둥 이음 띠 (소12 PCB)', (0, DB, -25), RT, UP, exp=(0, 26, 0), note='앞 기둥 두 개를 잇고 짐칸 바닥과 높이를 맞춤')
panel(S3, 'frame-main-plastic', '짐칸 바닥 (메인 플라스틱 8×12)', (0, DB, 60), RT, UP, exp=(0, 26, 10))
for x in (-45.0, 45.0):
    fasten_bolt(S3, (x, MF_T, -75), UP, 2.6, '앞 모터 받침 체결')
    for z in (-25.0, 25.0, 75.0):
        add_spacer(S3, (x, MF_T, z), UP, 30, '아래 기둥', nut_face=(x, BOT, z), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        if z > 50: fasten_bolt(S3, (x, DT, z), UP, 1.6, '짐칸 바닥 체결', nut=False); continue
        add_spacer(S3, (x, DT, z), UP, 25, '위 기둥', exp=(0, 32, 0), note='수나사가 가운데 판을 눌러 아래 기둥에 조여짐')
        fasten_bolt(S3, (x, HF, z), UP, 1.6, '다리 받침 체결', nut=False)
panel(S3, 'frame-main-pcb', '다리 받침 (메인 PCB 8×12)', (0, PB, -10), RT, UP, exp=(0, 44, 0), note='앞쪽 구멍 네 개가 집게 다리의 축. 운전실 바닥')
for bx, bz in ((-25.0, 25.0), (25.0, 95.0), (-25.0, 95.0)):
    add_spacer(S3, (bx, DB, bz), DN, 5, 'CPU 받침', nut_face=(bx, DT, bz), exp=(0, 10, 10))
    fasten_bolt(S3, (bx, DB - 6.6, bz), DN, 1.6, 'CPU 체결', nut=False)
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, DB - 11.75, 57.5), (61, 13.5, 81), WHITE, note='짐칸 바닥 밑에 거꾸로 매닮. 뒤에서 선을 꽂음',
    origin=(2.5, DB - 5, 57.5), xdir=FR, up=DN, exp=(0, 2, 10), h='받침 3개에 볼트 3×6')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 집게 링크 (서보 막대 · 미는 막대 2 · 다리 4 · 집게 바 2)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
BAR = {}
add(S4, 'wheel-guide-30-servo', '집게 허브 (휠가이드 서보)', (0, HR - 4, SZ), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=(0, HR, SZ), xdir=(math.cos(REST * DEG), 0.0, -math.sin(REST * DEG)), up=DN, exp=(0, 50, -10), group='rotor', h='서보 출력축에 끼움')
_a = REST * DEG; HD = (math.cos(_a), 0.0, -math.sin(_a))       # 서보 막대의 앞쪽 구멍 방향
panel(S4, 'frame-s7-pcb', '서보 막대 (소7 68mm PCB)', (0, HR, SZ), HD, UP, exp=(0, 60, -10), group='rotor', note='앞 구멍은 오른쪽, 뒤 구멍은 왼쪽 다리를 밀고 당김')
for s in (-10.0, 10.0): fasten_bolt(S4, (HD[0] * s, HR + 1.6, SZ + HD[2] * s), UP, 4.0, '집게 허브 체결', bolt_id=M10, group='rotor')
fasten_tapping(S4, (0, HR + 1.6, SZ), UP, '집게 서보 축 고정', group='rotor')
for sx, sd in SIDES:
    k = 'L' if sx < 0 else 'R'; C = Leg(sx, leg(k, REST)); gb = f'bar{k}'; X = lambda x, y, z: (x * sx, y, z)
    for x0, nm, g in ((PO, '바깥', f'out{k}'), (PI_, '안쪽', f'in{k}')):
        swap = {'swap': 'inner'} if x0 == PI_ else {}
        panel(S4, 'frame-s8-pcb', f'{nm} 다리 {sd} (소7 78mm PCB)', C.at(x0, HF, 35), C.t, UP, exp=X(10, 54, -10), group=g, note='맨 뒤 구멍이 축').update(swap)
        hook(S4, f'{nm} 다리 축 {sd} (후크 S35)', C.at(x0, HF + 1.6, 0), UP, g).update(swap)
        hook(S4, f'{nm} 다리 끝 {sd} (후크 S35)', C.at(x0, HF + 1.6, LEG), UP, g).update(swap)
    T_ = C.at(PO, HF, LEG); bx, bz = T_[0] - 5 * sx, T_[2] - 35; BAR[k] = (bx, bz)
    panel(S4, 'frame-half-pcb', f'집게 바 {sd} (반판 PCB 6×8)', (bx, HF - 1.6, bz), RT, UP, exp=X(16, 40, -40), group=gb, note='다리 밑에 붙음. 다리 두 개가 늘 나란하게 잡아 줌')
    p, q = horn(k, REST), C.at(PO, HF, LV); L_ = RODS[k]; sl = (HR - HF) / L_; u = ((p[0] - q[0]) / L_, sl, (p[1] - q[2]) / L_); ru = (-u[0] * sl, 1.0, -u[2] * sl); y = HF + 1.6
    d = 30.0 if k == 'R' else 25.0
    panel(S4, 'frame-s7-pcb', f'미는 막대 {sd} (소7 68mm PCB)', (q[0] + u[0] * d, y + sl * d, q[2] + u[2] * d), u, ru, exp=X(6, 70, -10), group=f'rod{k}', note=f'구멍 사이 {L_:.0f}')
    hook(S4, f'막대 안쪽 고리 {sd} (후크 S35)', (p[0], HR + 3.2, p[1]), UP, 'rotor')
    hook(S4, f'막대 바깥 고리 {sd} (후크 S35)', (q[0], y + 1.6, q[2]), UP, f'out{k}')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 집는 판
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
for sx, sd in SIDES:
    k = 'L' if sx < 0 else 'R'; g = f'bar{k}'; O, I = (sx, 0, 0), (-sx, 0, 0); bx, bz = BAR[k]; X = lambda x, y, z: (x * sx, y, z)
    fx = bx - 19 * sx; yp = PB - 29                             # 판 바깥 면 x · 판 가운데 y
    panel(S5, 'frame-half-pcb', f'집는 판 {sd} (반판 PCB 6×8)', (fx, yp, bz), UP, I, exp=X(0, -10, -50), group=g, note='상자에 닿는 넓은 판. 늘 나란함')
    for z in (-25.0, -5.0, 15.0): corner(S5, f'집는 판 {sd}', (fx, PB, bz + z), O, DN, [F if z > 10 else (14.0, 3.2, True)], [N, F], exp=X(10, 10, -46), group=g)
    pid = 'battle-j' if sx < 0 else 'battle-i'
    panel(S5, pid, f'집게 윗판 {sd} (배틀무기 {pid[-1].upper()})', (bx + 5 * sx, HF, bz - 35), BK, UP, WHITE, exp=X(20, 56, -50), group=g, note='하얀 윗판. 앞으로 뾰족하게 나옴')
    for z in (-25.0, -5.0): fasten_bolt(S5, (bx + 15 * sx, HF + 1.6, bz + z), UP, 3.2, f'집게 윗판 {sd} 체결', group=g)
    for dy, t, rows in ((-10.0, '위', (-15.0, -5.0)), (-30.0, '아래', (-25.0,))):
        panel(S5, 'battle-g', f'집게 바깥 판 {sd} {t} (배틀무기 G)', (fx, yp + dy, bz - 10), BK, O, WHITE, exp=X(30, dy, -50), group=g, note='앞으로 나온 끝이 상자를 가운데로 모음')
        for r in rows:
            for z in (-35.0, 5.0, 25.0): fasten_bolt(S5, (fx + 1.6 * sx, yp + r, bz + z), O, 3.2, f'집게 바깥 판 {sd} 체결', group=g)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 운전실
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
CZ, HC = 10.0, HF + 1.6     # 운전실 가운데 z, 벽 밑면 y 90.2
R1, R2, R3, R4 = (HC + v for v in (4.0, 14.0, 24.0, 34.0))
CF, CB = CZ - 39, CZ + 39   # 앞벽 · 뒷벽 안쪽 면
RF = R4 + 44                # 지붕 기둥 L자 윗면
for x, z, xd in ((0.0, CF + 14, RT), (-25.0, CZ, BK), (25.0, CZ, BK)):
    panel(S6, 'frame-s4-pcb' if x == 0 else 'frame-s7-pcb', '운전실 밑 띠 (' + ('소4 PCB)' if x == 0 else '소7 68mm PCB)'), (x, HF, z), xd, UP, exp=(0, 60, 0), note='벽을 다리 받침에서 1.6 띄움')
def wall(nm, o, xd, up, exp, tag=''):
    """중프레임 두 장을 위아래로 쌓은 벽. o(y) = 바깥으로 1.6 안쪽 면의 가운데"""
    for y, t in ((HC + 9, '아래'), (HC + 29, '위')): panel(S6, 'frame-mid-pcb', f'{nm} {t} (중프레임 PCB)', o(y), xd, up, exp=exp)
    panel(S6, 'pc-frame-45x60', f'{nm} 창 (PC 프레임 45×60)', tuple(v + w * 1.6 for v, w in zip(o(R3 + 26), up)), _vcross(up, UP), up, CLEAR, exp=tuple(v * 1.6 for v in exp), note='투명 창. 아래 가장자리 구멍에만 볼트')
for nm, z, up, e in (('앞벽', CF, FR, (0, 70, -24)), ('뒷벽', CB, BK, (0, 70, 24))):
    wall(nm, lambda y: (0, y, z), RT, up, e); s = up[2]
    panel(S6, 'battle-g', f'{nm} 띠 (배틀무기 G)', (0, HC + 9, z + 1.6 * s), RT, up, WHITE, exp=(0, 70, 40 * s), note='하얀 띠')
    for x in (-5.0, 5.0):
        panel(S6, 'frame-s4-pcb', f'{nm} 이음 띠 (소4 PCB)', (x, HC + 19, z - 1.6 * s), UP, up, exp=(0, 70, 14 * s))
        for y, t in ((R1, 4.8), (R2, 4.8), (R3, 4.8), (R4, 3.2)):
            if y == R4: continue
            fasten_bolt(S6, (x, y, z + 3.2 * s), up, t, f'{nm} 체결')
    for x in (-15.0, 15.0): fasten_bolt(S6, (x, R3, z + 3.2 * s), up, 3.2, f'{nm} 창 체결')
for x in (-15.0, 15.0): corner(S6, '앞벽 밑', (x, HC, CF), BK, UP, [(14.0, 3.2, True)], [(4.0, 3.2, True)], exp=(0, 64, -10), keep_base=False)
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0); X = lambda x, y, z: (x * sx, y, z)
    wall(f'옆벽 {sd}', lambda y: X(39, y, CZ), BK, O, X(24, 70, 0))
    for z in (5.0, 15.0):
        panel(S6, 'frame-s4-pcb', f'옆벽 이음 띠 {sd} (소4 PCB)', X(39, HC + 19, z), UP, I, exp=X(14, 70, 0))
        for y, t in ((R1, 3.2), (R2, 3.2), (R3, 4.8)): fasten_bolt(S6, X(42.2 if y == R3 else 40.6, y, z), O, t, f'옆벽 {sd} 체결')
    for z in (CZ - 15, CZ + 15): fasten_bolt(S6, X(42.2, R3, z), O, 3.2, f'옆벽 {sd} 창 체결')
    for z in (-5.0, 25.0): corner(S6, f'옆벽 밑 {sd}', X(39, HC, z), I, UP, [(14.0, 3.2, True)], [N], exp=X(10, 64, 0))
    for z, d, nm in ((CF, BK, '앞'), (CB, FR, '뒤')):
        for y in (R1, R2): corner(S6, f'운전실 모서리 {nm} {sd}', X(39, y, z), I, d, [(14.0, 3.2, True)], [N], exp=X(12, 70, 8 * d[2]))
    for z in (CZ - 35, CZ + 35):
        bracket(S6, 'l-frame-2x6', f'지붕 기둥 {sd} (L자 2×6)', X(39, RF, z), I, DN, exp=X(12, 84, 0))
        for y in (R3, R4): fasten_bolt(S6, X(40.6, y, z), O, 2.6, f'지붕 기둥 {sd} 체결')
        fasten_bolt(S6, X(35, RF + 4.8, z), UP, 5.8, f'지붕 {sd} 체결', bolt_id=M10)
    for n in (0, 1): panel(S6, 'frame-s8-pcb', f'지붕 밑 띠 {sd} (소7 78mm PCB)', X(35, RF + 1.6 * n, CZ), BK, UP, exp=X(8, 92 + 6 * n, 0), note='지붕을 창 위로 띄움')
panel(S6, 'frame-main-plastic', '지붕 (메인 플라스틱 8×12)', (0, RF + 3.2, CZ), BK, UP, exp=(0, 110, 0), note='앞뒤로 나와 햇빛을 가림')
RT_ = RF + 4.8              # 지붕 윗면
panel(S6, 'battle-s', '지붕 덮개 (배틀무기 S)', (0, RT_ + 5, CZ - 2.5), LT, UP, WHITE, exp=(0, 134, 0), note='넓은 쪽이 앞')
for x in (-15.0, 15.0):
    for z in (CZ - 35, CZ + 25):
        add_spacer(S6, (x, RT_, z), UP, 5, '지붕 덮개 기둥', nut_face=(x, RF + 3.2, z), exp=(0, 122, 0))
        fasten_bolt(S6, (x, RT_ + 6.6, z), UP, 1.6, '지붕 덮개 체결', nut=False)
# 운전석
for x in (-5.0, 5.0):
    for z in (5.0, 15.0): add_spacer(S6, (x, HF, z), UP, 15, '의자 다리', nut_face=(x, PB, z), exp=(0, 56, 0)); fasten_bolt(S6, (x, HF + 16.6, z), UP, 1.6, '의자 체결', nut=False)
panel(S6, 'frame-option-pcb', '의자 (옵션 PCB)', (0, HF + 15, 10), RT, UP, exp=(0, 60, 0))
for x in (-15.0, 15.0): corner(S6, '의자 등받이 받침', (x, HF + 16.6, 19), FR, UP, [N], [F], exp=(0, 62, 6), keep_base=True)
panel(S6, 'frame-option-pcb', '의자 등받이 (옵션 PCB)', (0, HF + 16.6 + 9, 19), RT, BK, exp=(0, 62, 14))
# 지붕 앞 등
for sx, sd in SIDES:
    x = 25 * sx; zf = CZ - 59
    corner(S6, f'지붕 등 받침 {sd}', (x, RT_, zf), BK, UP, [F], [], exp=(0, 124, -14))
    panel(S6, 'frame-s3-pcb', f'지붕 등 띠 {sd} (소3 PCB)', (x, RT_ + 14, zf), UP, FR, exp=(0, 124, -20))
    eye(S6, f'지붕 등 {sd}', (x, RT_ + 14), UP, zf - 1.6, (2.6, 1.6), (0, 124, -26))

# ═══════════════════════════════════════════════════════════════════════
# ── 07 짐칸 · 옆 발판
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0); X = lambda x, y, z: (x * sx, y, z)
    # 옆 발판
    for z in (-35.0, -15.0, 15.0): corner(S7, f'옆 띠 {sd}', X(59, PB, z), I, DN, [N], [F], exp=X(16, 20, 0), keep_base=True)
    panel(S7, 'battle-g', f'옆 띠 {sd} (배틀무기 G)', X(59, PB - 9, -10), BK, O, WHITE, exp=X(34, 20, 0), note='하얀 띠')
    for z in (-5.0, 5.0):
        panel(S7, 'frame-s5-pcb', f'발판 걸이 {sd} (소7 48mm PCB)', X(59, PB - 24, z), UP, I, exp=X(20, 14, 0))
        for y in (4, 14, 24, 34): fasten_bolt(S7, X(60.6, PB - y, z), O, 3.2, f'발판 걸이 {sd} 체결')
    panel(S7, 'frame-option-pcb', f'옆 발판 {sd} (옵션 PCB)', X(59, PB - 29, 0), BK, O, exp=X(34, 6, 0))
    # 짐칸 난간
    bracket(S7, 'l-frame-2x6', f'난간 기둥 옆 {sd} (L자 2×6)', X(59, DT, 65), I, UP, exp=X(18, 30, 0))
    fasten_bolt(S7, X(55, DB, 65), DN, 2.6, f'난간 기둥 옆 {sd} 바닥 체결')
    for d in (14, 34, 54): fasten_bolt(S7, X(61.6 if d == 14 else 60.6, DT + d, 65), O, 3.6 if d == 14 else 2.6, f'난간 옆 {sd} 체결')
    for z, t in ((65.0, 3.6), (85.0, 2.6)):
        corner(S7, f'바퀴 덮개 받침 {sd}', X(60.6, DT + 28, z), O, DN, [(14.0, 1.6, True)], [], exp=X(28, 24, 0))
        fasten_bolt(S7, X(61.6, DT + 24, z), O, t, f'바퀴 덮개 받침 {sd} 벽 체결')
    for y, t in ((9, '아래'), (29, '가운데')): panel(S7, 'frame-option-pcb', f'난간 옆 {sd} {t} (옵션 PCB)', X(59, DT + y, 80), BK, O, exp=X(26, 30, 0))
    panel(S7, 'frame-s4-pcb', f'난간 옆 {sd} 위 (소4 PCB)', X(59, DT + 54, 80), BK, O, exp=X(26, 40, 0))
    pid = 'battle-i' if sx < 0 else 'battle-j'
    panel(S7, pid, f'뒤 바퀴 덮개 {sd} (배틀무기 {pid[-1].upper()})', X(84.6, DT + 28, 55), BK, UP, WHITE, exp=X(44, 40, 0), note='하얀 흙받이')
    for x in (15.0, 35.0):
        bracket(S7, 'l-frame-2x6', '난간 기둥 뒤 (L자 2×6)', X(x, DT, 99), FR, UP, exp=(0, 30, 18))
        fasten_bolt(S7, X(x, DB, 95), DN, 2.6, '난간 기둥 뒤 바닥 체결')
        for d in (14, 24, 34, 54):
            if (x, d) != (35.0, 24): fasten_bolt(S7, X(x, DT + d, 100.6), BK, 2.6, '난간 뒤 체결')
    for y, t in ((9, '아래'), (29, '가운데')): panel(S7, 'frame-m6-pcb', f'난간 뒤 {sd} {t} (중6 PCB)', X(30, DT + y, 99), RT, BK, exp=X(4, 30, 30))
    for x in (35.0, 55.0):
        add_spacer(S7, X(x, DT + 24, 100.6), BK, 5, f'뒤 등 기둥 {sd}', nut_face=X(x, DT + 24, 98 if x < 40 else 99), exp=X(4, 30, 44))
        fasten_bolt(S7, X(x, DT + 24, 108.6), BK, 3.0, f'뒤 등 {sd} 체결', nut=False)
    disc(S7, 'wheel-guide-30-servo', f'뒤 등 {sd} (휠가이드 서보)', X(45, DT + 24, 105.6), BK, RT, WHITE, X(6, 30, 60), '하얀 뒤 등')
    for y in (4, 34, 54): corner(S7, f'난간 모서리 {sd}', X(59, DT + y, 99), I, FR, [F], [N], exp=X(18, 30, 18))
panel(S7, 'frame-s12-pcb', '난간 뒤 위 (소12 PCB)', (0, DT + 54, 99), RT, BK, exp=(0, 40, 30))

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
# 실험 부품: 바깥 다리의 맨 앞 구멍과 집게 바를 잇는 볼트 (부품 수에는 넣지 않음)
_n0 = len(P)
for sx, k, sd in ((-1.0, 'L', '왼'), (1.0, 'R', '오른')): fasten_bolt(S4, (BAR[k][0] + 5 * sx, HF + 1.6, BAR[k][1] + 25), UP, 3.2, f'실험 볼트 {sd}', group=f'bar{k}')
EXP = P[_n0:]; del P[_n0:]
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8,
    'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-5x13-pcb': 14, 'frame-half-pcb': 18, 'frame-m6-pcb': 3.3,
    'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'motor-frame-3x3': 4.5,
    'nut-m3': 0.4, 'pc-frame-45x60': 5, 's-hook-35': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
    'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (CG_Z - WZ_F, WZ_R - CG_Z, 84.5 - abs(CG_X))]     # 앞 · 뒤 · 옆
ANG = {s: (leg('R', s), leg('L', s)) for s in range(S_OPEN, S_CLOSE + 1)}
FACE0 = {k: abs(BAR[k][0]) - 19 - 1.6 for k in 'RL'}      # 조립 자세에서 집는 면의 x
def gap(s): return sum(FACE0[k] + LEG * (math.sin(leg(k, s) * DEG) - math.sin(leg(k, REST) * DEG)) for k in 'RL')
DIFF = max(abs(a - b) for a, b in ANG.values())
JAW_G = sum(part_mass(p) for p in P if p.get('group') == 'barR')
LOW = PB - 58 - 11          # 바깥 판 아래 끝 높이

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('서보 · 다리 받침 · 보드', S3)),
    ('04', ('집게 링크 (서보 1 · 다리 4 · 막대 3)', S4)),
    ('05', ('집는 판 2', S5)),
    ('06', ('운전실', S6)),
    ('07', ('짐칸 · 옆 발판', S7)),
    ('08', ('나란한 집게 · 벌어지는 집게 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '집게 서보 (Digital)', 'servo-digital', '79° (오므림) ~ 29° (벌림). 상자에 닿은 뒤 5° 넘게 더 조이지 않음'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 이음 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 밑 앞 · 뒤'),
]

CHANGES = [
    ('다리 축 · 서보 축', 'z −50 · −85', 'z −45 · −80. 서로의 거리는 같아서 링크 계산은 그대로임'),
    ('다리가 놓인 높이', '89.2', '88.6. 서보 막대는 1.0 높은 89.6. 막대가 다리 받침 위를 지나감'),
    ('서보 받침 판', '중프레임 PCB', '프레임 5×13 PCB 1장. 배터리 귀 볼트 네 곳에 걸려 앞으로 내민 힘을 버팀'),
    ('집게 바', '중프레임 4×8', '반판 PCB 6×8. 4×8은 가운데가 뚫려 실험용 구멍이 없음'),
    ('집는 판 바깥', '서포트 5로 띄운 배틀무기 G', '바로 붙인 배틀무기 G 두 장. 벌렸을 때 바퀴와 닿지 않음'),
    ('운전실', '앞면 z −45까지', 'z −32부터. 다리의 뒤 끝과 후크가 지나갈 자리를 비움'),
    ('앞 바퀴 덮개 · 아래 전조등', '있음', '없음. 벌어지는 집게가 지나가는 자리라 지붕 등으로 옮김'),
    ('보드', 'CPU를 짐칸 바닥 위에', 'CPU는 짐칸 바닥 밑. 짐칸이 비어 짐을 실을 수 있음'),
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
    ('3.1 5×13 프레임', '1개 (서보 받침)', bom['frame-5x13-pcb'] == 1),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '0개', not any(k.startswith('sensor') for k in bom)),
    ('10.7 움직임', '집게 서보 79° ~ 29° (2.5° 간격) × 기본 · 실험: check-overlap --sweep', True),
    ('나란함', f'같은 서보 각도에서 좌우 다리의 차이 {DIFF:.1f}° 안쪽. 판은 늘 나란함', DIFF < 1.5),
    ('잡는 폭', f'{gap(S_CLOSE):.0f} ~ {gap(S_OPEN):.0f} mm', gap(S_OPEN) > 100),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '12개. 모두 맞닿은 2장', bom['s-hook-35'] == 12),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'집게 운반차 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'서보 1개로 집게 판 두 장을 나란히 {gap(S_CLOSE):.0f} ~ {gap(S_OPEN):.0f} mm로 여닫음 · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '나란한 집게 · 벌어지는 집게 실험', '집게 서보 79° (오므림) ~ 29° (벌림)')
    S = 1.15
    def view(cx, gy, s, exp, cap):
        X, Y = (lambda x: cx + x * S), (lambda z: gy + (z + 45) * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        dots = [(0, SZ)]; sv.add(f'<rect x="{X(-59):.1f}" y="{Y(-49):.1f}" width="{118 * S:.1f}" height="{40 * S:.1f}" fill="#c9d1dc"/>')
        for k, sx in (('R', 1.0), ('L', -1.0)):
            m = leg(k, s); f = lambda x0, r: (sx * (x0 + r * math.sin(m * DEG)), PZ - r * math.cos(m * DEG)); o = f(PO, LEG)
            b = m * DEG if exp else 0.0; c, d = math.cos(b), math.sin(b)
            g = lambda v, w: (o[0] + sx * (v * c + w * d), o[1] + v * d - w * c)      # v = 바깥, w = 앞
            pts = ' '.join(f'{X(p[0]):.1f},{Y(p[1]):.1f}' for p in (g(-34, -4), g(24, -4), g(24, 74), g(-34, 74)))
            sv.add(f'<polygon points="{pts}" fill="#49a07a" fill-opacity=".55" stroke="#2b6b50"/>'); line(g(-25, -4), g(-25, 74), '#1d2230', 4)
            line(f(PO, 0), f(PO, 70), '#e0a800', 8); dots += [f(PO, 0), o]
            if exp: dots.append(f(PO, 70))
            else: line(f(PI_, 0), f(PI_, 70), '#e0a800', 8); dots += [f(PI_, 0), f(PI_, LEG)]
            h = horn(k, s); line(h, f(PO, LV), '#2f6fd6', 6); dots += [h, f(PO, LV)]
        line(horn('R', s), horn('L', s), '#d9542b', 8)
        for p in dots: sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="3" fill="#ffffff" stroke="#1d2230" stroke-width="1.3"/>')
        sv.text(cx, gy + 62, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 위에서 본 집게. 노랑 = 다리, 초록 = 집게 바, 검정 = 집는 판, 주황 = 서보 막대, 파랑 = 미는 막대', 12, '#1d2230', 700)
    view(200, 320, 79, False, f'오므림 {gap(79):.0f} mm'); view(580, 320, 29, False, f'벌림 {gap(29):.0f} mm (기본: 나란하다)')
    view(200, 610, 71, True, '실험: 다리를 똑바로 두고 볼트를 더 끼움'); view(580, 610, 40, True, '실험: 벌리면 판이 기운다')
    x, y = 40, 730
    sv.text(x, y, '② 서보 각도와 다리 각도, 집는 판 사이', 12, '#1d2230', 700); y += 24
    cols = (0, 90, 200, 310, 440)
    for q, s_ in zip(cols, ('서보', '오른쪽 다리', '왼쪽 다리', '판 사이', '실험에서 판의 기울기')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for s in (79, 69, 59, 49, 39, 29):
        y += 20; r, l = ANG[s]
        for q, s_ in zip(cols, (f'{s}°', f'{r:+.1f}°', f'{l:+.1f}°', f'{gap(s):.0f} mm', f'{r:+.0f}° / {l:+.0f}°')): sv.text(x + q, y, s_, 10.5)
    x, y = 850, 110
    for head, lines in (
        ('③ 왜 판이 기울지 않을까', ('두 다리의 길이가 같고, 축 사이와 끝 사이도 같다', '네 점이 늘 평행사변형이라 집게 바는 방향이 바뀌지 않는다', '다리가 둥글게 돌아서 벌리면 집게가 조금 뒤로 물러난다')),
        ('④ 실험: 어느 집게가 상자를 덜 놓칠까?', ('안쪽 다리 두 개를 빼고, 바깥 다리 끝 구멍에 볼트를 하나 더 끼운다', '집게 바가 다리와 한 몸이 되어 벌린 만큼 판이 기운다', '폭 80 mm보다 넓은 상자로 비교한다. 56 mm쯤에서는 차이가 없다', '기운 판은 상자의 뒤쪽 모서리만 눌러 상자를 앞으로 밀어낸다')),
        ('⑤ 꼭 지킬 것', ('서보를 79°에 맞추고 집게를 오므린 채 허브를 끼운다', '상자에 닿은 뒤에는 5° 넘게 더 조이지 않는다', f'집게는 바닥에서 {LOW:.0f} mm 떠 있다. 상자를 들지 않고 끌고 간다', '후크는 다리가 가볍게 돌 만큼만 끼운다')),
        ('⑥ 무게와 넘어짐', (f'한쪽 집게 {JAW_G:.0f} g (다리 제외)', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '무게로 셈한 값이다. 집게가 처지는지는 실물에서 확인한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 23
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
    a('1단계 설계서(`/mnt/project-files/gripper-carrier/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/gripper_carrier_blueprint.py` · 검사: `node tools/check-rules.mjs gripper-carrier` · `node tools/check-overlap.mjs gripper-carrier --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('다리 길이, 막대 길이, 서보 각도, 안쪽 다리를 빼는 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 집게 (OUT1) | 서보 79° (오므림) ~ 29° (벌림) · 판 사이 {gap(S_CLOSE):.0f} ~ {gap(S_OPEN):.0f} mm · 바닥에서 {LOW:.0f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 집게를 오므린 값입니다. 상자는 들지 않고 바닥에서 끌고 갑니다.')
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
    'grip': {'y': HF, 'pivotZ': PZ, 'servoZ': SZ, 'outer': PO, 'inner': PI_, 'leg': LEG, 'lever': LV, 'horn': RA, 'rods': RODS, 'close': S_CLOSE, 'open': S_OPEN,
             'faceX': {k: round(FACE0[k], 2) for k in 'RL'}},
    'gapMm': [round(gap(S_CLOSE)), round(gap(S_OPEN))],
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WZ_R if sz > 0 else WZ_F], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s3-pcb'], ['s-hook-35', 'frame-s5-pcb'],
        ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-main-pcb'], ['s-hook-35', 'frame-half-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'gripper-carrier'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'gripper-carrier', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 집게 운반차 조립 데이터 — tools/gripper_carrier_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('// 실험 모드에서 swap: \'inner\' 부품(안쪽 다리)을 떼고 더 끼우는 볼트\nexport const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'집게 운반차 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 판 사이 {gap(S_CLOSE):.0f} ~ {gap(S_OPEN):.0f} · 좌우 차 {DIFF:.1f}')
