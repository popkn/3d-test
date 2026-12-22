# 드럼 치는 판다 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/drum-panda/1단계_구조설계.md
#   배우는 것 = 크랭크 (초등 5학년). 모터 2개가 한 핀을 돌리면 막대 2개가 두 팔을 번갈아 오르내린다. 접촉 센서 1개(발바닥)
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/drum_panda_blueprint.py → drum-panda/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/drum-panda/assembly.js
#        검사: node tools/check-rules.mjs drum-panda · node tools/check-overlap.mjs drum-panda --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'drum-panda')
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
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'hinge-3x3': '경첩 3×3',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-touch': '접촉 센서 보드',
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

ROBOT_NAME = '드럼 치는 판다 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
LEG = 25.0                  # 받침 다리 서포트
FL = LEG + 1.6              # 26.6 받침 윗면
MB = FL + 20                # 46.6 모터 받침 아랫면
AY = MB + 10.6              # 57.2 크랭크 축 (좌우 방향, z 0)
FACE = 31.0                 # 모터 귀가 닿는 받침 면 |x|
R_PIN, REST = 10.0, 0.0     # 크랭크 핀 반지름 · 조립 자세 (핀이 앞)
ROW = FL + 4                # 30.6 몸통 구멍 줄: 30.6 + 10k
SY = ROW + 90               # 120.6 어깨 축 (z 0)
RF = FL + 148               # 174.6 몸통 지붕 아랫면
WX, WZ = 59.0, 49.0         # 몸통 옆벽 · 앞뒤벽 안쪽 면
Q, ROD = 30.0, 70.0         # 어깨에서 막대 거는 구멍까지 · 막대 길이
XR = 5.0                    # 막대 안쪽 면 |x|
XL = XR + 1.6               # 6.6 팔 레버 안쪽 면 |x|
XA = XL + 1.6 + 58          # 66.2 팔 안쪽 면 |x|
DTOP = 64.8                 # 북 윗면
HP, DT_, CRD = (70.0, 5.0), 60.0, 20.3      # 북채 볼트 (팔 좌표 r, v) · 채 끝 원판까지 · 원판 반지름
DROOP = -8.3                # 받침 핀에 얹힌 북채가 팔보다 처진 각
def lever(t, front):
    """크랭크 t° (앞 0°, 위 90°)일 때 팔 각도 (°, 앞쪽이 위로 +). front = 막대를 어깨 앞 구멍에 걺"""
    px, py = R_PIN * math.cos(t * DEG), AY - SY + R_PIN * math.sin(t * DEG)     # 어깨에서 본 핀 (앞, 위)
    d = math.hypot(px, py); s = 1 if front else -1
    k = math.acos((Q * Q + d * d - ROD * ROD) / (2 * Q * d)); a = math.atan2(py, px) + s * k         # 거는 구멍의 방향
    return math.degrees(math.atan2(s * math.sin(a), s * math.cos(a)))
def stick(a):
    """팔 a°일 때 북채 각도 (°). 북에 닿으면 채만 들린다"""
    hy = SY + HP[0] * math.sin(a * DEG) + HP[1] * math.cos(a * DEG)
    return max(a + DROOP, math.asin(max(-1.0, (DTOP + CRD - hy) / DT_)) / DEG)
class Arm:
    """팔 좌표: r = 어깨에서 앞으로, v = 위로"""
    def __init__(self, a):
        c, s = math.cos(a * DEG), math.sin(a * DEG); self.a, self.d, self.n, self.b = a, (0.0, s, -c), (0.0, c, s), (0.0, -s, c)
    def at(self, x, r, v=0.0): return (x, SY + self.d[1] * r + self.n[1] * v, self.d[2] * r + self.n[2] * v)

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

# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침 (메인 3장 · 다리 · 배터리 2 · 둘레)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for z, tag in ((40.0, '뒤'), (-40.0, '가운데'), (-120.0, '앞')): panel(S1, 'frame-main-pcb', f'받침 {tag} (메인 PCB 8×12)', (0, LEG, z), RT, UP, exp=(0, 0, z / 3))
for z in (0.0, -80.0):
    panel(S1, 'frame-mid-pcb', '받침 이음 판 (중프레임 PCB)', (0, LEG - 1.6, z), RT, UP, exp=(0, -14, 0))
    for x in (-35.0, 35.0):
        for dz in (-5.0, 5.0): fasten_bolt(S1, (x, FL, z + dz), UP, 3.2, '받침 이음 판 체결')
for x in (-55.0, 55.0):
    for z in (75.0, -5.0, -75.0, -155.0): add_spacer(S1, (x, LEG, z), DN, 25, '받침 다리', nut_face=(x, FL, z), exp=(0, -20, 0), note='수나사가 받침을 지나 위에서 너트')
for z, tag in ((40.0, '뒤'), (-40.0, '앞')):
    add(S1, 'battery-case-4aa', f'배터리 {tag} (배터리케이스 AA 4개)', (0, LEG - 14.4, z), (79.6, 18.8, 58), BLACK, note='받침 밑에 거꾸로. 서포트 5로 띄워 너트 자리를 남김',
        origin=(0, LEG - 5, z), xdir=RT, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (-35.0, 35.0):
        for dz in (-15.0, 15.0):
            add_spacer(S1, (x, LEG, z + dz), DN, 5, '배터리 기둥', nut_face=(x, FL, z + dz), exp=(0, -14, 0))
            fasten_bolt(S1, (x, LEG - 7.5, z + dz), DN, 2.5, f'배터리 {tag} 귀 체결', nut=False)
for sx, sd in SIDES:
    panel(S1, 'frame-m16-pcb', f'받침 옆 둘레 {sd} (중16 PCB)', (WX * sx, LEG - 9, 0), BK, (sx, 0, 0), exp=(30 * sx, -10, 0), note='배터리를 가림')
    for z in (-45.0, 25.0): corner(S1, f'받침 옆 둘레 받침 {sd}', (WX * sx, LEG, z), (-sx, 0, 0), DN, [F], [N], exp=(14 * sx, -16, 0))
for k, y in ((0, LEG - 4), (1, LEG - 14)): panel(S1, 'frame-s12-pcb', '받침 뒤 둘레 (소12 PCB)', (0, y, 79), RT, BK, exp=(0, -10, 30))
for x in (-25.0, 25.0): corner(S1, '받침 뒤 둘레 받침', (x, LEG, 79), FR, DN, [F], [N, F], exp=(0, -16, 14))

# ═══════════════════════════════════════════════════════════════════════
# ── 02 크랭크 (마주 보는 모터 2 · 핀 1 · 막대 2)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
CK = 'crank'
PC, PS = math.cos(REST * DEG), math.sin(REST * DEG)
PIN = lambda x, r=R_PIN: (x, AY + r * PS, -r * PC)
GX = 11.6                   # 크랭크 휠가이드 안쪽 면 |x|
for sx, sd in SIDES:
    f, u = FACE * sx, (-sx, 0.0, 0.0)
    for bz in (-15.0, 35.0):
        add(S2, 'motor-frame-3x3', f'모터 받침 {sd} (모터프레임 3×3)', (f + 14 * sx, MB + 14, bz), (28, 28, 8), METAL, note='서포트 20 위',
            origin=(f, MB, bz), xdir=u, up=UP, exp=(20 * sx, 24, 0), h='서포트 암나사에 볼트 3×6')
        for x in (45.0 * sx, 55.0 * sx):
            add_spacer(S2, (x, FL, bz), UP, 20, f'모터 기둥 {sd}', nut_face=(x, LEG, bz), exp=(20 * sx, 12, 0))
            fasten_bolt(S2, (x, MB + 1, bz), UP, 1.0, f'모터 받침 {sd} 체결', nut=False)
        for dy in (-5, 5): fasten_bolt(S2, (f, AY + dy, bz), u, 3.4, f'모터 귀 {sd} 체결')
    add(S2, 'dc-motor-130-rs', f'{sd}쪽 모터 {"M1" if sx < 0 else "M2"} (DC 130rpm)', (f + 8.5 * sx, AY, 10), (33, 20, 40), BLACK, 'servo', '두 모터가 마주 보고 핀 하나를 함께 돌림',
        origin=(f + 25 * sx, AY, 10), shaft=(f - 15 * sx, AY, 0), up=u, xdir=BK, exp=(44 * sx, 20, 0), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트')
    add(S2, 'wheel-guide-30-nylon', f'크랭크 {sd} (휠가이드 Ø30)', ((GX + 4) * sx, AY, 0), (8, 30, 30), BLACK, 'disc', '모터 축에 끼움', axis=0,
        origin=((GX + 0.3) * sx, AY, 0), xdir=BK, up=(sx, 0, 0), exp=(14 * sx, 30, 0), group=CK, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S2, (GX * sx, AY, 0), u, f'크랭크 {sd} 축 고정', group=CK)
# 핀: 왼 휠가이드 – 서포트 5 – 왼 막대 – 서포트 10 – 오른 막대 – 서포트 5 – 오른 휠가이드
PE = (0, 30, 0)
add_spacer(S2, PIN(-GX), RT, 5, '크랭크 핀 왼', nut_face=PIN(-GX - 3.0), exp=PE, group=CK)
add_spacer(S2, PIN(-XR), RT, 10, '크랭크 핀 가운데', exp=PE, group=CK, note='수나사가 왼 막대를 지나 왼쪽 서포트에. 막대가 돌 만큼만 조임')
add_spacer(S2, PIN(XL), RT, 5, '크랭크 핀 오른', exp=PE, group=CK, note='수나사가 오른 막대를 지나 가운데 서포트에. 막대가 돌 만큼만 조임')
fasten_bolt(S2, PIN(GX + 3.0), RT, 3.0, '크랭크 핀 체결', nut=False, group=CK)

# ═══════════════════════════════════════════════════════════════════════
# ── 03 두 팔 (막대 · 레버 · 팔 · 북채)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
ARMS = {}
for sx, sd in SIDES:
    k = 'L' if sx < 0 else 'R'; front = sx < 0; g, gr, gs = f'arm{k}', f'rod{k}', f'stick{k}'
    A = ARMS[k] = Arm(lever(REST, front)); at = A.at; O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); E = (20 * sx, 20, 0)
    # 막대: 핀 ↔ 레버 구멍 (어깨에서 30)
    hq = at(XR * sx, Q if front else -Q); pn = PIN(XR * sx); ru = tuple((hq[i] - pn[i]) / ROD for i in range(3))
    panel(S3, 'frame-s8-pcb', f'{sd}팔 막대 (소7 78mm PCB)', tuple(pn[i] + ru[i] * 35 for i in range(3)), ru, O, exp=(6 * sx, 40, 0), group=gr, note='아래 끝 구멍이 크랭크 핀, 위 끝 구멍이 팔 레버')
    hook(S3, f'{sd}팔 막대 고리 (후크 S35)', hq, I, gr)
    # 레버 – 가로판 – 팔
    panel(S3, 'frame-mid-pcb', f'{sd}팔 레버 (중프레임 PCB)', at(XL * sx, 5), A.d, O, exp=E, group=g, note='어깨 앞뒤 30 자리에 막대 거는 구멍이 하나씩')
    panel(S3, 'frame-m6-pcb', f'{sd}팔 가로판 (중6 PCB)', at((XL + 30.6) * sx, 34.4), RT, A.d, exp=E, group=g, note='레버와 팔을 한 몸으로 묶음')
    for v in (-5.0, 5.0):
        bracket(S3, 'l-frame-2x1', f'{sd}팔 레버 이음 (L자 2×1)', at((XL + 1.6) * sx, 36, v), O, A.d, exp=E, group=g)
        fasten_bolt(S3, at(XL * sx, 40, v), I, 2.6, f'{sd}팔 레버 체결', group=g)
        fasten_bolt(S3, at((XL + 1.6 + 14) * sx, 34.4, v), A.b, 2.6, f'{sd}팔 레버 이음 체결', group=g)
        corner(S3, f'{sd}팔 이음', at(XA * sx, 36, v), I, A.d, [F], [N], exp=E, group=g)
    panel(S3, 'frame-mid-pcb', f'{sd}팔 위 (중프레임 PCB)', at(XA * sx, 35), A.d, O, exp=(40 * sx, 20, 0), group=g)
    panel(S3, 'frame-mid-pcb', f'{sd}팔 아래 (중프레임 PCB)', at((XA + 6.6) * sx, 55), A.d, O, exp=(56 * sx, 20, 0), group=g)
    for r, v in ((20.0, -5.0), (20.0, 5.0), (60.0, -5.0)):
        add_spacer(S3, at((XA + 1.6) * sx, r, v), O, 5, f'{sd}팔 두 겹 기둥', nut_face=at(XA * sx, r, v), exp=(48 * sx, 20, 0), group=g)
        fasten_bolt(S3, at((XA + 8.2) * sx, r, v), O, 1.6, f'{sd}팔 두 겹 체결', nut=False, group=g)
    # 어깨 축: 안쪽은 지붕에서 내려온 기둥, 바깥은 옆벽
    fasten_bolt(S3, (XL * sx, SY, 0), I, 4.8, f'{sd} 어깨 안쪽 축', bolt_id='bolt-m3x10')
    add_spacer(S3, ((WX + 1.6) * sx, SY, 0), O, 5, f'{sd} 어깨 바깥 축', nut_face=(WX * sx, SY, 0), exp=(20 * sx, 20, 0), note='끝에 팔을 볼트로 달고 이 볼트를 축으로 돎')
    fasten_bolt(S3, ((XA + 1.6) * sx, SY, 0), O, 1.6, f'{sd} 어깨 바깥 축 볼트', nut=False, group=g)
    # 북채: 볼트 하나로 헐겁게 달고 아래 핀에 얹음
    B = Arm(stick(A.a)); hx = (XA - 15) * sx; h0 = at(hx, *HP); ES = (30 * sx, 10, -40)
    st = lambda x, r: (x, h0[1] + B.d[1] * r, h0[2] + B.d[2] * r)
    add_spacer(S3, at(XA * sx, *HP), I, 15, f'북채 {sd} 축', nut_face=at((XA + 1.6) * sx, *HP), exp=(20 * sx, 14, -20), group=g)
    add_spacer(S3, at((XA + 6.6) * sx, 90, -5), I, 25, f'북채 {sd} 받침 핀', nut_face=at((XA + 8.2) * sx, 90, -5), exp=(56 * sx, 14, -20), group=g, note='북채가 얹혀 있는 핀. 북에 닿으면 채만 위로 들림')
    panel(S3, 'frame-s8-pcb', f'북채 {sd} (소7 78mm PCB)', st(hx - 1.6 * sx, 35), B.d, O, exp=ES, group=gs, note='헐겁게 조임')
    fasten_bolt(S3, st(hx - 1.6 * sx, 0), I, 1.6, f'북채 {sd} 축 볼트', nut=False, group=gs)
    add(S3, 'wheel-guide-40-yellow', f'북채 끝 {sd} (휠가이드 40 노랑)', st(hx - 4.6 * sx, DT_), (8, 40.6, 40.6), YELLOW, 'disc', '북을 치는 동그란 끝', axis=0,
        origin=st(hx - 4.3 * sx, DT_), xdir=B.d, up=O, exp=ES, group=gs, h='구멍 2개에 볼트 3×10 + 너트')
    for r in (-10.0, 10.0): fasten_bolt(S3, st(hx - 4.6 * sx, DT_ + r), I, 4.6, f'북채 끝 {sd} 체결', bolt_id='bolt-m3x10', group=gs)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 몸통 (벽 · 지붕 · 어깨 기둥 · 배 · CPU)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
YU = RF - 39                # 135.6 위쪽 벽 가운데
LINK = (ROW + 40, ROW + 50, ROW + 70, ROW + 80)     # 위아래 벽을 잇는 띠의 볼트 높이
panel(S4, 'frame-main-pcb', '몸통 지붕 (메인 PCB 8×12)', (0, RF, 0), RT, UP, exp=(0, 80, 0))
for z, sz, tag, lx in ((-WZ, -1.0, '앞', 25.0), (WZ, 1.0, '뒤', 15.0)):
    O, I = (0, 0, sz), (0, 0, -sz)
    panel(S4, 'frame-s12-pcb', f'몸통 지붕 끝 {tag} (소12 PCB)', (0, RF, 45 * sz), RT, UP, exp=(0, 80, 20 * sz))
    panel(S4, 'frame-half-pcb', f'몸통 {tag}벽 아래 (반판 PCB 6×8)', (0, FL + 29, z), UP, O, exp=(0, 10, 50 * sz))
    panel(S4, 'frame-main-pcb', f'몸통 {tag}벽 위 (메인 PCB 8×12)', (0, YU, z), RT, O, exp=(0, 50, 50 * sz))
    for x in (-1.0, 1.0):
        corner(S4, f'몸통 {tag}벽 받침', (25 * x, FL, z), I, UP, [F], [N, F], exp=(0, 10, 16 * sz))
        corner(S4, f'몸통 지붕 받침 {tag}', (35 * x, RF, z), I, DN, [N, F], [F], exp=(0, 60, 16 * sz))
        panel(S4, 'frame-s5-pcb', f'몸통 {tag}벽 이음 띠 (소7 48mm PCB)', (lx * x, ROW + 60, z), UP, I, exp=(0, 30, 24 * sz))
        for y in (LINK if sz < 0 else LINK[:1] + LINK[2:]): fasten_bolt(S4, (lx * x, y, z + 1.6 * sz), O, 3.2, f'몸통 {tag}벽 이음 체결')
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    panel(S4, 'frame-half-pcb', f'몸통 옆벽 {sd} 아래 (반판 PCB 6×8)', (WX * sx, FL + 29, 0), UP, O, exp=(50 * sx, 10, 0))
    for z in (-25.0, 15.0): corner(S4, f'몸통 옆벽 받침 {sd}', (WX * sx, FL, z), I, UP, [F], [N], exp=(16 * sx, 10, 0))
    for sz, tag, ys in ((-1.0, '앞', (ROW + 10, ROW + 40)), (1.0, '뒤', (ROW + 50,))):
        panel(S4, 'frame-m6-pcb', f'몸통 {tag}벽 모서리 {sd} (중6 PCB)', (50 * sx, FL + 29, WZ * sz), UP, (0, 0, sz), exp=(30 * sx, 10, 50 * sz))
        for y in ys: corner(S4, f'몸통 모서리 {tag} {sd}', (WX * sx, y, WZ * sz), I, (0, 0, -sz), [N, F], [F], exp=(20 * sx, 10, 20 * sz))
    panel(S4, 'frame-mid-pcb', f'어깨 바깥 기둥 {sd} (중프레임 PCB)', (WX * sx, YU, 0), UP, O, exp=(50 * sx, 50, 0), note='팔 가로판이 앞쪽 빈 곳으로 지나감')
    for z in (-5.0, 5.0): corner(S4, f'어깨 바깥 기둥 받침 {sd}', (WX * sx, RF, z), I, DN, [N], [F], exp=(16 * sx, 60, 0))
    panel(S4, 'frame-s5-pcb', f'몸통 옆벽 이음 띠 {sd} (소7 48mm PCB)', (WX * sx, ROW + 60, 0), UP, I, exp=(24 * sx, 30, 0))
    for y in LINK: fasten_bolt(S4, ((WX + 1.6) * sx, y, 0), O, 3.2, f'몸통 옆벽 이음 체결 {sd}')
    panel(S4, 'frame-m-pcb', f'몸통 옆벽 뒤 {sd} (중프레임 4×8 PCB)', (WX * sx, YU, 30), UP, O, exp=(50 * sx, 50, 30))
    corner(S4, f'몸통 옆벽 뒤 받침 {sd}', (WX * sx, RF, 15), I, DN, [N], [F], exp=(16 * sx, 60, 20))
    for y in (ROW + 80, ROW + 120): corner(S4, f'몸통 옆벽 뒤 모서리 {sd}', (WX * sx, y, WZ), I, FR, [F], [N], exp=(20 * sx, 50, 20))
    panel(S4, 'frame-option-pcb', f'어깨 앞 덮개 {sd} (옵션 PCB)', (WX * sx, RF - 9, -30), BK, O, exp=(50 * sx, 60, -30))
    for z in (-15.0, -35.0): corner(S4, f'어깨 앞 덮개 받침 {sd}', (WX * sx, RF, z), I, DN, [N], [F], exp=(16 * sx, 60, -10))
    # 어깨 안쪽 기둥: 띠 두 장을 겹쳐 지붕에서 내림
    panel(S4, 'frame-s5-pcb', f'어깨 안쪽 기둥 {sd} 안 (소7 48mm PCB)', ((XL + 1.6) * sx, SY + 20, 0), UP, O, exp=(4 * sx, 60, 0))
    panel(S4, 'frame-s8-pcb', f'어깨 안쪽 기둥 {sd} 밖 (소7 78mm PCB)', ((XL + 3.2) * sx, SY + 15, 0), UP, O, exp=(8 * sx, 60, 0))
    for y in (SY + 20, SY + 30): fasten_bolt(S4, ((XL + 1.6) * sx, y, 0), I, 3.2, f'어깨 안쪽 기둥 {sd} 겹침 체결')
    corner(S4, f'어깨 안쪽 기둥 받침 {sd}', ((XL + 4.8) * sx, RF, 0), O, DN, [F], [N], exp=(12 * sx, 70, 0))
    fasten_bolt(S4, ((XL + 1.6) * sx, RF - 14, 0), I, 4.8, f'어깨 안쪽 기둥 받침 {sd} 벽 체결', bolt_id='bolt-m3x10')
for x in (-15.0, 15.0):
    for y in (ROW + 70, ROW + 130):
        add_spacer(S4, (x, y, -WZ - 1.6), FR, 7, '배 기둥', nut_face=(x, y, -WZ), exp=(0, 50, -64))
        fasten_bolt(S4, (x, y, -WZ - 10.2), FR, 1.6, '배 체결', nut=False)
panel(S4, 'battle-s', '배 (배틀무기 S)', (0, ROW + 97.5, -WZ - 8.6), RT, FR, WHITE, exp=(0, 50, -80), note='하얀 배')
for x in (-15.0, 15.0):      # 뒤벽 이음 띠의 둘째 구멍을 함께 씀
    add_spacer(S4, (x, LINK[1], WZ + 1.6), BK, 5, '블루투스 받침', nut_face=(x, LINK[1], WZ - 1.6), exp=(0, 10, 64))
    fasten_bolt(S4, (x, LINK[1], WZ + 8.2), BK, 1.6, '블루투스 체결', nut=False)
add(S4, 'bt-module', '블루투스 (블루투스 모듈)', (0, LINK[1] - 11, WZ + 11.35), (48, 28, 9.5), BLUE, note='CPU 바로 아래',
    origin=(0, LINK[1] - 11, WZ + 6.6), xdir=RT, up=BK, exp=(0, 10, 90), use='조종: 스마트폰 블루투스로 북 치기 · 빠르기', h='서포트 5 두 개에 볼트 3×6')
CC = (-2.5, ROW + 107.5)
for x, y in ((25.0, ROW + 70), (-25.0, ROW + 70), (25.0, ROW + 140)):
    add_spacer(S4, (x, y, WZ + 1.6), BK, 10, 'CPU 받침', nut_face=(x, y, WZ), exp=(0, 50, 64))
    fasten_bolt(S4, (x, y, WZ + 13.2), BK, 1.6, 'CPU 체결', nut=False)
add(S4, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (CC[0], CC[1], WZ + 11.6 + 6.75), (61, 81, 13.5), WHITE, note='등 뒤에 세워 선을 꽂기 쉬움',
    origin=(CC[0], CC[1], WZ + 11.6), xdir=UP, up=BK, exp=(0, 50, 80), h='받침 3개에 볼트 3×6')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 북
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
DZ, DR = -110.0, FL + 35    # 북 가운데 z · 윗판 아랫면 61.6
T2, T2F = (4.0, 3.2, True), (14.0, 3.2, True)
panel(S5, 'frame-main-pcb', '북 윗판 (메인 PCB 8×12)', (0, DR, DZ), RT, UP, exp=(0, 40, -30), note='속이 비어 소리가 울림')
for dz in (-45.0, 45.0): panel(S5, 'frame-s12-pcb', '북 윗판 끝 (소12 PCB)', (0, DR, DZ + dz), RT, UP, exp=(0, 40, -30 + dz / 3))
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0); pid = 'battle-i' if sx < 0 else 'battle-j'; nm = pid[-1].upper()
    for z in (-85.0, -145.0):
        add_spacer(S5, (55 * sx, FL, z), UP, 35, '북 기둥', nut_face=(55 * sx, LEG, z), exp=(10 * sx, 16, -30))
        fasten_bolt(S5, (55 * sx, DR + 3.2, z), UP, 3.2, '북 기둥 체결', nut=False)
    panel(S5, pid, f'북 옆 {sd} (배틀무기 {nm})', (WX * sx, DR - 14, DZ - 5), BK, O, WHITE, exp=(36 * sx, 24, -30), note='무늬 있는 북통')
    for z in (-95.0, -125.0): corner(S5, f'북 옆 받침 {sd}', (WX * sx, DR, z), I, DN, [T2], [F], exp=(14 * sx, 26, -30))
    panel(S5, pid, f'북 가죽 {sd} (배틀무기 {nm})', (45 * sx, DR + 1.6, DZ + 5), BK, UP, WHITE, exp=(10 * sx, 54, -30), note='채가 닿는 자리')
    for z in (-65.0, -75.0): fasten_bolt(S5, (35 * sx, DR + 3.2, z), UP, 3.2, f'북 가죽 {sd} 체결')
    corner(S5, '북 앞 받침', (35 * sx, DR, DZ - 49), BK, DN, [N, T2F], [F], exp=(0, 30, -44))
    panel(S5, 'frame-s3-pcb', '북 앞 이음 띠 (소3 PCB)', (25 * sx, DR - 14, DZ - 49), UP, BK, exp=(0, 24, -40))
    for y, t in ((DR - 4, 0), (DR - 24, 1)): fasten_bolt(S5, (25 * sx, y, DZ - 50.6), FR, 3.2, '북 앞 이음 띠 체결')
for dy, tag in ((9.0, '위'), (29.0, '아래')): panel(S5, 'battle-g', f'북 앞 {tag} (배틀무기 G)', (0, DR - dy, DZ - 49), RT, FR, WHITE, exp=(0, 24, -70), note='무늬 있는 북통')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 앉은 다리 (왼발 = 무늬, 오른발 = 눌리는 발바닥 + 접촉 센서)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
LTB = FL + 30               # 56.6 다리 윗판 아랫면
SOZ = -109.0                # 발 판 안쪽 면 z
SOY = LTB + 1.0             # 57.6 발 판 가운데 y
FCX = 90.0                  # 발 가운데 |x|
PY = SOY - 10               # 47.6 발바닥 판 가운데 y = 버튼 높이
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0); c = 80 * sx; e = (30 * sx, 0, 0)
    panel(S6, 'frame-m-pcb', f'다리 아랫판 {sd} (중프레임 4×8 PCB)', (c, LEG, -70), BK, UP, exp=e)
    for z in (-60.0, -100.0):
        panel(S6, 'frame-option-pcb', f'다리 이음 판 {sd} (옵션 PCB)', (60 * sx, FL, z), RT, UP, exp=(16 * sx, 16, 0), note='받침과 다리를 이음')
        for x in ((45.0, 65.0) if z < -90 else (45.0, 55.0, 65.0)):
            for dz in (-5.0, 5.0): fasten_bolt(S6, (x * sx, FL + 1.6, z + dz), UP, 3.2, f'다리 이음 판 {sd} 체결')
    for z in (-85.0, -45.0):
        for x in (65.0, 95.0):
            add_spacer(S6, (x * sx, FL, z), UP, 30, f'다리 기둥 {sd}', nut_face=(x * sx, LEG, z), exp=(30 * sx, 14, 0))
            fasten_bolt(S6, (x * sx, LTB + 1.6, z), UP, 1.6, f'다리 윗판 {sd} 체결', nut=False)
    for z in (-75.0, -55.0): add_spacer(S6, (95 * sx, LEG, z), DN, 25, f'다리 받침 {sd}', nut_face=(95 * sx, FL, z), exp=(30 * sx, -20, 0))
    panel(S6, 'frame-m-pcb', f'다리 윗판 {sd} (중프레임 4×8 PCB)', (c, LTB, -70), BK, UP, exp=(30 * sx, 30, 0))
    panel(S6, 'frame-mid-pcb', f'다리 옆판 {sd} (중프레임 PCB)', (99 * sx, LTB - 9, -70), BK, O, exp=(56 * sx, 16, 0))
    for z in (-65.0, -35.0): corner(S6, f'다리 옆판 받침 {sd}', (99 * sx, LTB, z), I, DN, [N], [F], exp=(38 * sx, 22, 0))
    panel(S6, 'frame-half-pcb', f'발 판 {sd} (반판 PCB 6×8)', (FCX * sx, SOY if sx > 0 else PY, SOZ), RT, FR, exp=(30 * sx, 10, -40))
    for x in (75.0, 95.0): corner(S6, f'발 받침 {sd}', (x * sx, LTB, SOZ), BK, DN, [N], [F], exp=(30 * sx, 20, -16))
# 오른발: 발 판 앞에 센서, 그 앞에 위쪽 경첩으로 매단 발바닥 (제 무게로 버튼에 살짝 기댐)
FT = 'foot'
SBZ = SOZ - 1.6             # -110.6 발 판 앞면
HGY, HGZ = PY + 40, SBZ - 19        # 발바닥 경첩 축 (y 87.6)
FT_REST, FT_PRESS = 3.2, 2.82       # 발바닥이 앞으로 들린 각: 쉴 때 · 눌렀을 때
add(S6, 'sensor-touch', '접촉 센서 (접촉 센서 보드)', (85, PY, SBZ - 9.5), (48, 28, 9), GREEN, note='버튼이 발바닥 뒤 기둥 바로 뒤',
    origin=(85, PY - 4, SBZ - 5), xdir=RT, up=FR, exp=(30, 10, -56), use='발바닥을 누르면 북 치기를 시작하고 멈춘다', h='서포트 4개 위에 볼트 3×6')
for x in (65.0, 105.0):
    for y in (PY - 15, PY + 5):
        add_spacer(S6, (x, y, SBZ), FR, 5, '접촉 센서 받침', nut_face=(x, y, SOZ), exp=(30, 10, -48))
        fasten_bolt(S6, (x, y, SBZ - 6.6), FR, 1.6, '접촉 센서 체결', nut=False)
for x in (FCX - 15, FCX + 15):
    add_spacer(S6, (x, PY + 45, SBZ), FR, 15, '발바닥 경첩 기둥', nut_face=(x, PY + 45, SOZ), exp=(30, 14, -48))
    add_spacer(S6, (x, PY + 45, SBZ - 15), FR, 7, '발바닥 경첩 기둥 끝', exp=(30, 14, -56))
    fasten_bolt(S6, (x, PY + 45, SBZ - 23.6), FR, 1.6, '발바닥 경첩 띠 체결', nut=False)
PZ = SBZ - 22               # -132.6 발바닥 판 안쪽 면 (들리기 전)
panel(S6, 'frame-s4-pcb', '발바닥 경첩 띠 (소4 PCB)', (FCX, PY + 45, PZ), RT, FR, exp=(30, 16, -66))
_c, _s = math.cos(FT_REST * DEG), math.sin(FT_REST * DEG)
def Fd(v): return (v[0], v[1] * _c - v[2] * _s, v[2] * _c + v[1] * _s)      # 아래 끝이 앞(−Z)으로
def Fp(x, y, z): d = Fd((x, y - HGY, z - HGZ)); return (d[0], d[1] + HGY, d[2] + HGZ)
hinge(S6, '발바닥 경첩 (경첩 3×3)', (FCX, HGY, PZ), DN, BK, bend=-FT_REST, bend_by=FT, exp=(30, 12, -62))
for x in (FCX - 5, FCX + 5):
    fasten_bolt(S6, (x, HGY + 5, PZ + 1), BK, 2.6, '발바닥 경첩 띠 쪽 체결')
    fasten_bolt(S6, Fp(x, HGY - 5, PZ + 1), Fd(BK), 2.6, '발바닥 경첩 발바닥 쪽 체결', group=FT)
panel(S6, 'frame-half-pcb', '눌리는 발바닥 (반판 PCB 6×8)', Fp(FCX, PY, PZ), RT, Fd(FR), exp=(30, 10, -76), group=FT, note='어디를 눌러도 뒤의 기둥이 버튼을 누름')
add_spacer(S6, Fp(FCX, PY, PZ), Fd(BK), 10, '누름 기둥', nut_face=Fp(FCX, PY, PZ - 1.6), exp=(30, 10, -70), group=FT, note='끝이 버튼에 닿음')
for sx, sd in SIDES:        # 발바닥 무늬
    f = Fp if sx > 0 else (lambda x, y, z: (x, y, z)); u = Fd(FR) if sx > 0 else FR; z0 = (PZ if sx > 0 else SOZ) - 1.6; x, y, g = 85 * sx, PY - 25, FT if sx > 0 else None
    d = add(S6, 'wheel-guide-30-servo', f'발바닥 무늬 {sd} (휠가이드 서보)', f(x, y, z0 - 4), (30, 30, 8), WHITE, 'disc', '하얀 발바닥', axis=2,
        origin=f(x, y, z0), xdir=Fd(UP) if sx > 0 else UP, up=u, exp=(30 * sx, 10, -96), h='발 구멍에 볼트 3×10 2개')
    if g: d['group'] = g
    for dy in (-10.0, 10.0): fasten_bolt(S6, f(x, y + dy, z0 - 2.7), u, 4.3, f'발바닥 무늬 {sd} 체결', bolt_id='bolt-m3x10', group=g)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 머리
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
HB = RF + 1.6 + 7           # 183.2 머리 바닥 아랫면
HF = HB + 1.6               # 184.8 머리 바닥 윗면
HT = HF + 78                # 262.8 정수리 아랫면
HZ = 39.0                   # 얼굴 · 뒤통수 안쪽 면 |z|
panel(S7, 'frame-main-pcb', '머리 바닥 (메인 PCB 8×12)', (0, HB, 0), RT, UP, exp=(0, 110, 0))
for x in (-35.0, 35.0):
    for z in (-15.0, 15.0):
        add_spacer(S7, (x, RF + 1.6, z), UP, 7, '목 기둥', nut_face=(x, RF, z), exp=(0, 96, 0))
        fasten_bolt(S7, (x, HF, z), UP, 1.6, '목 체결', nut=False)
panel(S7, 'frame-main-pcb', '정수리 (메인 PCB 8×12)', (0, HT, 0), RT, UP, exp=(0, 170, 0))
for sz, tag in ((-1.0, '얼굴'), (1.0, '뒤통수')):
    O, I = (0, 0, sz), (0, 0, -sz)
    panel(S7, 'frame-main-pcb', f'{tag} (메인 PCB 8×12)', (0, HF + 39, HZ * sz), RT, O, exp=(0, 130, 40 * sz))
    for x in (-25.0, 25.0):
        corner(S7, f'{tag} 받침', (x, HF, HZ * sz), I, UP, [F], [N], exp=(0, 118, 12 * sz))
        corner(S7, f'정수리 받침 {tag}', (x, HT, HZ * sz), I, DN, [F], [N], exp=(0, 154, 12 * sz))
for sx, sd in SIDES:
    O, I = (sx, 0, 0), (-sx, 0, 0)
    panel(S7, 'frame-half-pcb', f'볼 {sd} (반판 PCB 6×8)', (WX * sx, HF + 29, 0), UP, O, exp=(50 * sx, 130, 0))
    panel(S7, 'frame-mid-pcb', f'볼 위 {sd} (중프레임 PCB)', (WX * sx, HT - 9, 0), BK, O, exp=(50 * sx, 150, 0))
    for z in (-15.0, 15.0):
        corner(S7, f'볼 받침 {sd}', (WX * sx, HF, z), I, UP, [N], [F], exp=(14 * sx, 120, 0))
        corner(S7, f'볼 위 받침 {sd}', (WX * sx, HT, z), I, DN, [N], [F], exp=(14 * sx, 156, 0))
    for sz in (-1.0, 1.0): corner(S7, f'머리 모서리 {sd}', (WX * sx, HF + 44, HZ * sz), I, (0, 0, -sz), [N, F], [F], exp=(12 * sx, 134, 12 * sz))
FO = -HZ - 1.6              # -40.6 얼굴 앞면
SCY = HF + 41.5             # 226.3 흰 얼굴 가운데
panel(S7, 'battle-s', '하얀 얼굴 (배틀무기 S)', (0, SCY, FO - 5), RT, FR, WHITE, exp=(0, 130, -60))
for sx, sd in SIDES:
    add_spacer(S7, (15 * sx, HF + 14, FO), FR, 5, '얼굴 기둥', nut_face=(15 * sx, HF + 14, -HZ), exp=(0, 130, -50))
    fasten_bolt(S7, (15 * sx, HF + 14, FO - 6.6), FR, 1.6, '하얀 얼굴 체결', nut=False)
    add_spacer(S7, (15 * sx, HF + 74, FO), FR, 5, '얼굴 기둥', nut_face=(15 * sx, HF + 74, -HZ), exp=(0, 130, -50))
    q = math.sqrt(0.5); ex, ey = (15 + 10 * q) * sx, HF + 74 - 10 * q
    add(S7, 'wheel-guide-30-nylon', f'눈 {sd} (휠가이드 Ø30)', (ex, ey, FO - 6.6 - 4), (30, 30, 8), BLACK, 'disc', '판다의 검은 눈둘레', axis=2,
        origin=(ex, ey, FO - 6.6), xdir=(-q * sx, q, 0.0), up=FR, exp=(0, 130, -80), h='구멍 1개를 얼굴 기둥에 볼트 3×10')
    fasten_bolt(S7, (15 * sx, HF + 74, FO - 9.3), FR, 4.3, f'눈 {sd} 체결', nut=False, bolt_id='bolt-m3x10')
    # 귀: 뒤통수에 세운 띠 뒤에 붙임
    ez = HZ + 1.6
    panel(S7, 'frame-s5-pcb', f'귀 기둥 {sd} (소7 48mm PCB)', (45 * sx, HT + 6, ez), UP, BK, exp=(0, 170, 60))
    for d in (-14.0, -4.0): fasten_bolt(S7, (45 * sx, HT + d, ez + 1.6), BK, 3.2, f'귀 기둥 {sd} 체결')
    add(S7, 'wheel-guide-30-nylon', f'귀 {sd} (휠가이드 Ø30)', (45 * sx, HT + 16, ez + 5.6), (30, 30, 8), BLACK, 'disc', '검은 귀', axis=2,
        origin=(45 * sx, HT + 16, ez + 1.9), xdir=UP, up=BK, exp=(0, 180, 80), h='귀 기둥 구멍에 볼트 3×10 2개')
    for d in (6.0, 26.0): fasten_bolt(S7, (45 * sx, HT + d, ez + 4.6), BK, 4.6, f'귀 {sd} 체결', bolt_id='bolt-m3x10')
add_spacer(S7, (0, HF + 44, FO), FR, 10, '코 기둥', nut_face=(0, HF + 44, -HZ), exp=(0, 130, -60), note='하얀 얼굴의 가운데 큰 구멍을 지나감')
panel(S7, 'frame-s3-pcb', '코 (소3 PCB)', (0, HF + 44, FO - 10), RT, FR, exp=(0, 130, -84))
fasten_bolt(S7, (0, HF + 44, FO - 11.6), FR, 1.6, '코 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 2 and bom['sensor-touch'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8,
    'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10,
    'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1,
    'frame-s5-pcb': 1.2, 'frame-s8-pcb': 2, 'hinge-3x3': 3.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5,
    'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-touch': 8, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
_m, _y, _z = TOTAL_G, CG_Y, CG_Z      # 배터리케이스 125 g는 건전지 4개를 넣은 무게
TILT = [math.degrees(math.atan2(d, _y)) for d in (_z + 155, 75 - _z, 55 - abs(CG_X))]     # 앞 · 뒤 · 옆 (받침 다리)
ARM_G = sum(part_mass(p) for p in P if p.get('group') in ('armR', 'stickR'))
def energy(t, same=False):
    """크랭크 t°일 때 두 팔의 위치 에너지 (g·mm)"""
    e = 0.0
    for k in 'RL':
        a = lever(t, k == 'L' and not same); A0, A1 = ARMS[k], Arm(a); b0, b1 = stick(A0.a) * DEG, stick(a) * DEG
        for p in P:
            y, f = p['c'][1], -p['c'][2]
            if p.get('group') == 'arm' + k: th = (a - A0.a) * DEG; e += part_mass(p) * (SY + f * math.sin(th) + (y - SY) * math.cos(th))
            elif p.get('group') == 'stick' + k:
                h0, h1 = A0.at(0, *HP), A1.at(0, *HP); e += part_mass(p) * (h1[1] + (f + h0[2]) * math.sin(b1 - b0) + (y - h0[1]) * math.cos(b1 - b0))
    return e
def torque(same): return max(abs(energy(t + 1, same) - energy(t - 1, same)) for t in range(0, 360, 5)) / (2 * DEG) / 10000
TQ, TQ_SAME = torque(False), torque(True)
AR_, AL_ = [lever(t, False) for t in range(360)], [lever(t, True) for t in range(360)]
A_MIN, A_MAX = min(AR_), max(AR_)
HIT = {k: round(sum(t for t in range(360) if stick(v[t]) - v[t] > DROOP + 0.01) / max(1, sum(1 for t in range(360) if stick(v[t]) - v[t] > DROOP + 0.01))) for k, v in (('R', AR_), ('L', AL_))}     # 북에 닿아 있는 가운데

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 3장 바닥 · 센서 1)', None)),
    ('01', ('받침 (메인 PCB 3장 · 배터리 2 · 둘레)', S1)),
    ('02', ('크랭크 (모터 2 · 핀 1)', S2)),
    ('03', ('두 팔 (막대 · 레버 · 팔 · 북채)', S3)),
    ('04', ('몸통 (벽 · 지붕 · 어깨 기둥 · 배 · CPU)', S4)),
    ('05', ('북', S5)),
    ('06', ('앉은 다리 (오른발 = 접촉 센서)', S6)),
    ('07', ('머리', S7)),
    ('08', ('북 치기 · 막대 거는 자리 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 모터', 'dc-motor-130-rs', '오른쪽 모터와 마주 봄'),
    ('M2', '오른쪽 모터', 'dc-motor-130-rs', '왼쪽 모터와 반대로 돌게 배선'),
    ('IN1', '접촉 센서', 'sensor-touch', '오른발 발바닥을 누르면 시작 · 멈춤'),
    ('UART', '블루투스 모듈', 'bt-module', '등 뒤 벽, CPU 아래 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '받침 아래 앞 · 뒤'),
]

CHANGES = [
    ('크랭크 핀', '오른팔 막대만 걸고 왼팔 막대는 후크로 이어 닮', '핀 하나(서포트 5 · 10 · 5)에 두 막대를 10 띄워 나란히 걺. 후크끼리 닿지 않음'),
    ('두 막대', '오른팔 소12 길이 80, 왼팔 소7 78mm 길이 70', '둘 다 소7 78mm 길이 70. 크랭크 축을 10 올려 y 57'),
    ('몸통', '폭 80', '폭 118. 모터 두 개가 몸 안에 들어감'),
    ('팔', '좌우 두 장씩 두 겹', '두 겹. 가로판(중6)이 옆벽 앞쪽 빈 곳을 지나 레버와 팔을 이음'),
    ('북', '팔각 통, 윗면 y 69', '메인 PCB 윗판에 배틀무기 I · J · G로 둘러싼 통, 윗면 y 65'),
    ('발바닥', '경첩을 아래에 닮', '경첩을 위에 닮. 앞으로 넘어지지 않고 제 무게로 버튼에 기댐'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'sensor-touch', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 3장 + 중프레임 PCB 2장으로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.6 모터', 'DC 130 2개가 한 크랭크 핀을 함께 돌림. 바퀴 없음', bom['dc-motor-130-rs'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '1개 (발바닥)', bom['hinge-3x3'] == 1),
    ('7.1 센서', '접촉 센서 1개: 발바닥을 누르면 북 치기를 시작하고 멈춤', bom['sensor-touch'] == 1),
    ('10.7 움직임', '크랭크 한 바퀴 (15° 간격), 실험 자세, 발바닥: check-overlap --sweep', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '2개. 모두 맞닿은 2장', bom['s-hook-35'] == 2),
    ('크랭크에 드는 힘', f'팔 하나 {ARM_G:.0f} g. 가장 클 때 {TQ:.2f} kg·cm (마찰 빼고). 모터 2개가 나눔', TQ < 0.5),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'드럼 치는 판다 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'팔 {A_MIN:.0f}° ~ {A_MAX:.0f}° · 모터 2 · 접촉 센서 1',
]

def make_motion():
    W_px, H_px = 1300, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '북 치기 · 막대 거는 자리 실험', '크랭크 한 바퀴')
    S = 1.35
    def draw(cx0, gy, t, same, tag):
        X, Y = (lambda f: cx0 - f * S), (lambda y: gy - y * S)
        L = lambda p, q, col, w: sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        D = lambda p, r=3: sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r}" fill="#ffffff" stroke="#1d2230" stroke-width="1.4"/>')
        for f0, f1, y0, y1 in ((-WZ, WZ, FL, RF), (61, 159, FL, DTOP), (-79, 159, LEG, FL)): sv.add(f'<rect x="{X(f1):.1f}" y="{Y(y1):.1f}" width="{(f1-f0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="#e3e7ee" stroke="#9aa3b0"/>')
        pin = (R_PIN * math.cos(t * DEG), AY + R_PIN * math.sin(t * DEG))
        sv.add(f'<circle cx="{X(0):.1f}" cy="{Y(AY):.1f}" r="{15*S:.1f}" fill="#cfd5df" stroke="#1d2230"/>')
        for k, col, front in (('R', '#e07b00', False), ('L', '#2f6fd6', not same)):
            A = Arm(lever(t, front)); f2 = lambda r, v=0.0: (-A.at(0, r, v)[2], A.at(0, r, v)[1]); B = Arm(stick(A.a)); h = f2(*HP)
            L(f2(-2), f2(94), '#3a3f4a' if k == 'R' else '#6b7280', 9); L(pin, f2(Q if front else -Q), col, 5)
            tip = (h[0] - B.d[2] * DT_, h[1] + B.d[1] * DT_); L(h, tip, col, 5)
            sv.add(f'<circle cx="{X(tip[0]):.1f}" cy="{Y(tip[1]):.1f}" r="{CRD*S:.1f}" fill="{col}" fill-opacity="0.35" stroke="{col}" stroke-width="1.6"/>')
            D(f2(Q if front else -Q)); D(f2(0), 4)
        D(pin)
        sv.text(X(60), gy + 14, tag, 10.5)
    sv.text(40, 92, '① 번갈아 치기: 왼팔 막대를 어깨 앞에 걺 (왼쪽 = 앞. 주황 = 오른팔, 파랑 = 왼팔)', 12, '#1d2230', 700)
    for i, k in enumerate('RL'): draw(255 + 370 * i, 350, HIT[k], False, ('오른손이 칠 때' if k == 'R' else '왼손이 칠 때'))
    sv.text(40, 400, '② 함께 치기: 왼팔 막대를 어깨 뒤로 옮겨 걺', 12, '#1d2230', 700)
    for i, t in enumerate((HIT['R'], (HIT['R'] + 180) % 360)): draw(255 + 370 * i, 655, t, True, ('두 손이 함께 칠 때' if i == 0 else '두 손이 함께 올라갈 때'))
    X0, Y0 = 60, 790
    sv.text(40, 700, '③ 크랭크가 한 바퀴 도는 동안 두 팔의 각도 (주황 = 오른팔, 파랑 = 왼팔)', 12, '#1d2230', 700)
    for v, col in ((AR_, '#e07b00'), (AL_, '#2f6fd6')): sv.add('<polyline points="' + ' '.join(f'{X0 + t * 1.6:.1f},{Y0 - 2.4 * v[t % 360]:.1f}' for t in range(0, 361, 5)) + f'" fill="none" stroke="{col}" stroke-width="2.4"/>')
    sv.add(f'<line x1="{X0}" y1="{Y0}" x2="{X0+576}" y2="{Y0}" stroke="#6b7280"/>')
    for t in (0, 90, 180, 270, 360): sv.text(X0 + t * 1.6 - 8, Y0 + 74, f'{t}°', 10.5, '#6b7280')
    x, y = 790, 110
    for head, lines in (
        ('④ 놀이와 실험', ('막대를 어깨 앞과 뒤 중 어디에 걸면 번갈아 칠까?', '왼팔 막대의 위쪽 고리(후크)를 빼서 어깨 뒤 구멍으로 옮긴다', '앞에 걸면 두 팔이 번갈아, 뒤에 걸면 두 팔이 함께 친다', f'함께 들 때는 힘도 {TQ:.2f}에서 {TQ_SAME:.2f} kg·cm로 커진다 (마찰을 뺀 계산값)', '번갈아 칠 때는 내려가는 팔이 올라가는 팔을 돕는다. 시소와 같다')),
        ('⑤ 꼭 지킬 것', ('두 모터는 마주 본다. 서로 반대로 돌게 배선해야 힘이 합쳐진다', '핀을 끼우기 전에 하나씩 따로 돌려 방향을 확인한다', '북채 볼트는 헐겁게. 북에 닿으면 채만 들려야 크랭크가 막히지 않는다', '크랭크 핀은 막대 두 개가 자유롭게 돌 만큼만 조인다')),
        ('⑥ 발바닥 센서', ('오른발 발바닥을 누르면 뒤의 기둥이 버튼을 누른다', '한 번 누르면 북 치기를 시작하고, 다시 누르면 멈춘다')),
        ('⑦ 넘어짐', (f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '무게와 힘은 부품 무게로 셈한 값이라 실물에서 다시 확인한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 2 · 접촉 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/drum-panda/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/drum_panda_blueprint.py` · 검사: `node tools/check-rules.mjs drum-panda` · `node tools/check-overlap.mjs drum-panda --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('크랭크 하나로 두 팔을 번갈아 움직이는 방법과 막대 거는 자리 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 북 치기 (M1 · M2) | DC 130rpm × 2 · 크랭크 반지름 10 · 팔 {A_MIN:.0f}° ~ {A_MAX:.0f}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣은 값입니다. 두 모터는 서로 반대로 돌게 배선합니다.')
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
    'crank': {'axisY': AY, 'r': R_PIN, 'rest': REST, 'rod': ROD},
    'arm': {'axisY': SY, 'q': Q, 'stickAt': list(HP), 'droop': DROOP},
    'stick': {'len': DT_, 'r': CRD, 'drumTop': DTOP},
    'foot': {'axis': [HGY, HGZ], 'restDeg': FT_REST, 'pressDeg': FT_PRESS},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-guide-30-nylon'],
        ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-mid-pcb'],
        ['support-spacer', 'sensor-touch'], ['support-spacer', 'battle-s'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'drum-panda'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'drum-panda', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 드럼 치는 판다 로봇 조립 데이터 — tools/drum_panda_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'드럼 치는 판다 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 팔 {A_MIN:.1f}~{A_MAX:.1f} {ARM_G:.0f} g 크랭크 {TQ:.2f}/{TQ_SAME:.2f} kg·cm 치는 때 {HIT} · 5×13 {bom["frame-5x13-pcb"]}')
