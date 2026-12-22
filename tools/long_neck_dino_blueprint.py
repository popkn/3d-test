# 목 긴 공룡 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/long-neck-dino/1단계_구조설계.md
#   배우는 것 = 무게중심 (초등 3학년). 긴 꼬리가 긴 목과 균형을 맞춘다. 서보 1이 평행한 막대로 목을, 서보 2가 꼬리를 움직인다. 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/long_neck_dino_blueprint.py → long-neck-dino/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/long-neck-dino/assembly.js
#        검사: node tools/check-rules.mjs long-neck-dino · node tools/check-overlap.mjs long-neck-dino --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'long-neck-dino')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G [흰색]',
    'battle-t': '배틀무기 T',
    'battle-u': '배틀무기 U [흰색]',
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
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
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
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '목 긴 공룡 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'battle-t': (40.8, 58.6), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
WZ_F, WZ_R = -30.0, 60.0    # 앞바퀴 축 (= 받침점) · 뒷바퀴 축
COL_B = MF_T + 10           # 40.4 기둥 발 아랫면
OY, OZ = COL_B + 49, -50.0  # 89.4 목 서보 축
NL = 140.0                  # 목 팔 · 수평 막대 길이
OB, OH = 20.0, 30.0         # 수평 막대 축 = 목 축에서 뒤로 20, 위로 30
GD = -12.6                  # 왼팔 바깥 면 = 휠가이드 면 x
XL, XR = -11.0, 11.2        # 머리 옆판 바깥 면 (왼 · 오른) = 팔 안쪽 면
NECK_MIN, NECK_MAX = -5.0, 70.0     # 목 서보: 0° = 목이 수평, + = 위로
TAIL_MIN, TAIL_MAX = -25.0, 25.0    # 꼬리 서보: 0° = 곧게
SY, SZ = OY + OH, OZ + OB   # 119.4 · -30 수평 막대 축
BZ = -1.0                   # 어깨 가로판 앞면 z
CH = 38.4                   # 가슴판 가운데 y
TZ = 60.0                   # 꼬리 서보 축 z
TA = TOP + 25 + 23.4        # 77.8 꼬리 휠가이드 면 = 아래 팔 아랫면
PB = MF_T + 55              # 85.4 몸통 바닥 아랫면
PT = PB + 1.6               # 87.0
RB = PT + 1.6 + 40          # 128.6 등판 아랫면
XB = RB - 5 - 1.6           # 122.0 꼬리 위 가로대 아랫면
RT_ = RB + 1.6              # 130.2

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
    mz = 50.0 if sz > 0 else -40.0        # 앞 모터는 뒤집어 앞바퀴 축을 z -30으로 (받침점을 무게중심 가까이)
    gzs = (mz - 25.0, mz + 25.0)
    for gz in gzs:
        add(S2, 'motor-frame-3x3', f'{label} 모터 받침 (모터프레임 3×3)', (45 * sx, TOP + 14.0, gz), (28, 28, 8), METAL,
            note=f'세운 다리 x [{58*sx:+.0f},{59*sx:+.0f}] · 바닥 구멍 x {35*sx:+.0f}/{45*sx:+.0f}/{55*sx:+.0f} · z {gz:+.0f}',
            origin=(59 * sx, TOP, gz), xdir=(sx, 0, 0), up=(0, 1, 0), exp=(18 * sx, 16, 0),
            h='차체 윗면에 볼트 3×6 + 너트 (x ±35 · ±45 구멍은 기둥이 같이 조임)')
        for bx in (55,):
            fasten_bolt(S2, (bx * sx, MF_T, gz), (0, 1, 0), 2.6, f'{label} 모터 받침 체결')
    add(S2, 'dc-motor-130-rs', f'{label} 구동 모터 {port} (DC 130rpm)', (50.5 * sx, AXLE, mz), (33, 20, 40), BLACK, 'servo',
        f'몸통 x [{34*sx:+.0f},{67*sx:+.0f}] · y [30, 50] · z [{mz-20:+.0f},{mz+20:+.0f}] · 축 z {mz+10:+.0f}',
        origin=(34.0 * sx, AXLE, mz), shaft=(72.0 * sx, AXLE, mz + 10.0), up=(sx, 0, 0),
        xdir=(0, 0, -1), exp=(34 * sx, 8, 0),
        h='귀 구멍 4곳을 모터 받침 세운 다리 구멍에 볼트 3×6 + 너트')
    for gz in gzs:
        for dy in (-5, 5):
            fasten_bolt(S2, (59.0 * sx, AXLE + dy, gz), (sx, 0, 0), 3.4, f'{label} 모터 귀 체결')
    wz = WZ_R if sz > 0 else WZ_F
    add(S2, 'wheel-80-buggy-set', f'{label} 바퀴 {port} (버기 바퀴 Ø80)', (84.5 * sx, AXLE, wz), (33, 80, 80), BLACK, 'disc',
        f'모터 축 직결 · x [{68*sx:+.0f},{101*sx:+.0f}] · 지면 y 0', axis=0,
        origin=(84.5 * sx, 0.0, wz), xdir=(0, 0, -sx), up=(0, 1, 0), exp=(60 * sx, 0, 0), group=grp,
        h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S2, (101.0 * sx, AXLE, wz), (sx, 0, 0), f'{label} 바퀴 축 고정', group=grp)

add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, BOT - 4.75, -16), (48, 9.5, 28), BLUE, note='차체 밑 · 구멍 (±15, -5)',
    origin=(0, BOT, -16.0), xdir=RT, up=DN, exp=(0, -26, 0), use='조종: 스마트폰 블루투스로 주행 · 목 · 꼬리 조작', h='구멍 2곳에 볼트 3×10 + 너트')
for bx in (-15.0, 15.0): fasten_bolt(S1, (bx, BOT - 1.6, -5.0), DN, 4.8, '블루투스 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 가슴 · 어깨 (배터리 · 목 서보 기둥 4 · 어깨 가로판)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
panel(S3, 'frame-half-pcb', '가슴판 (반판 PCB 6×8)', (0, CH, -79), UP, FR, exp=(0, 0, -30))
for x in (-25.0, -5.0, 5.0, 25.0): corner(S3, '가슴판 받침', (x, TOP, -79), BK, UP, [F], [N, F], exp=(0, 10, -14))
CB = (-85.6, -108.1)         # 가슴 배터리 두 개의 바닥 면 z
CF = -130.6                 # 가슴 덮개 안쪽 면 z
for x in (-35.0, 35.0):
    for dy in (-15.0, 15.0):
        add_spacer(S3, (x, CH + dy, -80.6), FR, 5, '가슴 배터리 기둥', nut_face=(x, CH + dy, -79), exp=(0, 0, -40))
        add_spacer(S3, (x, CH + dy, CB[0] - 2.5), FR, 20, '가슴 배터리 사이 기둥', exp=(0, 0, -76), note='안쪽 배터리 귀를 함께 조임')
        add_spacer(S3, (x, CH + dy, CB[1] - 2.5), FR, 20, '가슴 덮개 기둥', exp=(0, 0, -112), note='바깥 배터리 귀를 함께 조임')
        fasten_bolt(S3, (x, CH + dy, CF - 1.6), FR, 1.6, '가슴 덮개 체결', nut=False)
for z, tag, e in ((CB[0], '안', -58), (CB[1], '바깥', -94)):
    add(S3, 'battery-case-4aa', f'가슴 배터리 {tag} (배터리케이스 AA 4개)', (0, CH, z - 9.4), (79.6, 58, 18.8), BLACK, note='무거운 배터리를 앞에 두어 꼬리와 균형을 맞춤',
        origin=(0, CH, z), xdir=RT, up=FR, exp=(0, 0, e), h='귀 구멍 4곳을 서포트 사이에')
panel(S3, 'frame-m-pcb', '가슴 덮개 (중프레임 4×8 PCB)', (0, CH, CF), RT, FR, exp=(0, 0, -132))
panel(S3, 'battle-u', '가슴 무늬 (배틀무기 U)', (0, CH + 15 - 15.5, CF - 6.6), RT, FR, WHITE, exp=(0, 0, -152))
for x in (-5.0, 5.0): 
    add_spacer(S3, (x, CH + 15, CF - 1.6), FR, 5, '가슴 무늬 받침', nut_face=(x, CH + 15, CF), exp=(0, 0, -142))
    fasten_bolt(S3, (x, CH + 15, CF - 8.2), FR, 1.6, '가슴 무늬 체결', nut=False)
COL_Z = (OZ - 15, OZ + 35)  # -65 · -15
for sx, sd in SIDES:
    for cz, tag in zip(COL_Z, ('앞', '뒤')):
        for bx in (35.0 * sx, 45.0 * sx):
            add_spacer(S3, (bx, MF_T, cz), UP, 10, '기둥 받침', nut_face=(bx, BOT, cz), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
            fasten_bolt(S3, (bx, COL_B + 1, cz), UP, 1.0, f'기둥 {tag} 발 체결', nut=False)
        bracket(S3, 'l-frame-2x6', f'기둥 {sd} {tag} (L자 2×6)', (31 * sx, COL_B, cz), (sx, 0, 0), UP, exp=(8 * sx, 30, 0))
        panel(S3, 'frame-s5-pcb', f'기둥 이음 {sd} {tag} (소7 48mm PCB)', (32 * sx, OY + 15, cz), UP, (sx, 0, 0), exp=(20 * sx, 40, 0), note='기둥 맨 위 두 구멍에서 위로 이어 올림')
        for y in (SY - 5, SY + 5):
            add_spacer(S3, (33.6 * sx, y, cz), (sx, 0, 0), 5, '어깨판 받침', nut_face=((32 if cz < -20 else 31) * sx, y, cz), exp=(28 * sx, 40, 0))
            fasten_bolt(S3, (40.2 * sx, y, cz), (sx, 0, 0), 1.6, '어깨판 체결', nut=False)
    for y in (SY - 5, SY + 5):
        bracket(S3, 'l-frame-2x2', f'어깨 가로판 받침 {sd} (L자 2×2)', (31 * sx, y, BZ), (sx, 0, 0), FR, exp=(0, 44, 0), note='어깨판 받침의 수나사가 함께 조임')
        fasten_bolt(S3, (35 * sx, y, BZ + 1.6), BK, 2.6, '어깨 가로판 체결')
    panel(S3, 'frame-mid-pcb', f'어깨판 {sd} (중프레임 PCB)', (38.6 * sx, SY, -50), BK, (sx, 0, 0), exp=(44 * sx, 40, 0), note='서보 몸통보다 위에서 앞뒤 기둥을 이음')
add(S3, 'servo-digital', '목 서보 OUT1 (서보모터)', (GD - 28.5, OY, OZ + 10), (33, 20, 40), BLACK, 'servo', '축이 오른쪽(+X)을 봄',
    origin=(GD - 45, OY, OZ + 10), shaft=(GD - 4.8, OY, OZ), up=RT, xdir=BK, exp=(-40, 24, 0), h='귀 구멍 4곳을 왼 기둥 맨 위 두 구멍에 볼트 3×10 + 너트')
panel(S3, 'frame-mid-pcb', '오른쪽 축 받침 판 (중프레임 PCB)', (31, OY, OZ), BK, LT, exp=(-12, 0, 0), note='오른 기둥 안쪽에 세움')
for cz in COL_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S3, (-31, OY + dy, cz), RT, 5.0, '서보 귀 · 기둥 이음 체결')
        fasten_bolt(S3, (29.4, OY + dy, cz), LT, 4.2, '축 받침 판 · 기둥 이음 체결')
add_spacer(S3, (29.4, OY, OZ), LT, 15, '오른쪽 축 받침', nut_face=(31, OY, OZ), exp=(-24, 0, 0), note='끝에 오른팔을 볼트로 달고 이 볼트를 축으로 돈다')
panel(S3, 'frame-mid-pcb', '어깨 가로판 (중프레임 PCB)', (0, SY, BZ), RT, BK, exp=(0, 60, 0), note='수평 막대를 잡는 판')
for sx, sd, x in ((-1.0, '왼', XL), (1.0, '오른', XR)):
    xi = x - 1.6 * sx
    panel(S3, 'frame-m6-pcb', f'수평 막대 고리 {sd} (중6 PCB)', (x, SY, SZ), FR, (-sx, 0, 0), exp=(0, 44, 0), note='가운데 구멍에 수평 막대를 후크로 끼움')
    for y in (SY - 5, SY + 5):
        bracket(S3, 'l-frame-2x1', f'수평 막대 고리 받침 {sd} (L자 2×1)', (xi, y, BZ), FR, (-sx, 0, 0), exp=(0, 52, 0))
        fasten_bolt(S3, (x, y, BZ - 14), (sx, 0, 0), 2.6, '수평 막대 고리 체결')
        fasten_bolt(S3, (xi - 4 * sx, y, BZ + 1.6), BK, 2.6, '수평 막대 고리 받침 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 목 · 머리 (팔 2 · 수평 막대 2 · 머리). 조립 자세 = 목이 수평
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
A, K, G = 'neck', 'link', 'head'
HZ = OZ - NL                # -190 머리 아래 관절 z (조립 자세)
def hd(x, c, v): return (x, OY + v + 15, HZ - c - 15)      # 머리 좌표: c = 앞으로, v = 위로 (옆판 가운데 기준)
add(S4, 'wheel-guide-30-servo', '목 허브 (휠가이드 서보)', (GD - 4, OY, OZ), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=(GD, OY, OZ), xdir=UP, up=LT, exp=(10, 0, 0), group=A, h='서보 출력축에 끼움')
for sx, sd, x in ((-1.0, '왼', GD), (1.0, '오른', XR)):
    o = x if sx < 0 else x + 1.6            # 팔 · 막대의 바깥 면
    panel(S4, 'frame-m16-pcb', f'목 팔 {sd} (중16 PCB)', (x, OY, OZ - 65), FR, RT, exp=(0, 0, -40), group=A, note='둘째 구멍 = 축, 끝 구멍 = 머리')
    panel(S4, 'frame-m16-pcb', f'수평 막대 {sd} (중16 PCB)', (x, SY, SZ - 75), FR, RT, exp=(0, 30, -40), group=K, note='팔과 길이가 같아 머리가 늘 앞을 봄')
    panel(S4, 'battle-g', f'목덜미 무늬 {sd} (배틀무기 G)', (o, SY, SZ - 75), FR, (sx, 0, 0), WHITE, exp=(10 * sx, 30, -40), group=K)
    for d in (50.0, 100.0): fasten_bolt(S4, (o + 1.6 * sx, SY + (5 if d < 90 else -5), SZ - d), (sx, 0, 0), 3.2, '목덜미 무늬 체결', group=K)
    hook(S4, f'머리 아래 관절 {sd} (후크 S35)', (o, OY, HZ), (sx, 0, 0), G)
    hook(S4, f'머리 위 관절 {sd} (후크 S35)', (o, SY, HZ + OB), (sx, 0, 0), G)
    hook(S4, f'수평 막대 뒤 관절 {sd} (후크 S35)', (o, SY, SZ), (sx, 0, 0))
    px = XL if sx < 0 else XR; xi = px - 1.6 * sx
    panel(S4, 'frame-m-pcb', f'머리 옆판 {sd} (중프레임 4×8 PCB)', hd(px, 0, 0), FR, (-sx, 0, 0), exp=(0, 0, -90), group=G)
    for v, u in ((19.0, DN), (-19.0, UP)):
        bracket(S4, 'l-frame-2x1', f'머리 받침 {sd} (L자 2×1)', hd(xi, 35, v), u, (-sx, 0, 0), exp=(0, 0, -100), group=G)
        fasten_bolt(S4, hd(px, 35, v + 14 * u[1]), (sx, 0, 0), 2.6, '머리 옆판 체결', group=G)
        fasten_bolt(S4, hd(xi - 4 * sx, 35, v - 1.6 * u[1]), tuple(-q for q in u), 2.6, '머리 받침 체결', group=G)
    add(S4, 'wheel-guide-30-servo', f'눈 {sd} (휠가이드 서보)', hd(px + 4 * sx, 15, 15), (8, 30, 30), WHITE, 'disc', '흰 눈', axis=0,
        origin=hd(px, 15, 15), xdir=FR, up=(sx, 0, 0), exp=(24 * sx, 0, -90), group=G, h='머리 옆판 구멍에 볼트 3×10 2개')
    for c in (5.0, 25.0): fasten_bolt(S4, hd(px + 2.7 * sx, c, 15), (sx, 0, 0), 4.3, f'눈 {sd} 체결', bolt_id='bolt-m3x10', group=G)
corner(S4, '머리 윗판 받침', hd(XL + 1.6, -5, 19), RT, DN, [F], [N], exp=(0, 0, -100), group=G)
panel(S4, 'frame-mid-pcb', '머리 윗판 (중프레임 PCB)', hd(0, 30, 19), FR, UP, exp=(0, 30, -110), group=G, note='주둥이까지 길게')
panel(S4, 'battle-u', '아래턱 (배틀무기 U)', (0, OY - 5.6, HZ - 50 - 15.5), RT, UP, WHITE, exp=(0, -20, -120), group=G, note='앞으로 뾰족한 이빨')
for dz in (-10.0, 10.0):
    fasten_bolt(S4, (XL, OY, OZ + dz), RT, 4.0, '목 허브 체결', bolt_id='bolt-m3x10', group=A)
    fasten_bolt(S4, (XR, OY, OZ + dz), LT, 3.2, '오른팔 덧판 체결', group=A)
fasten_tapping(S4, (XL, OY, OZ), RT, '목 서보 축 고정', group=A)
panel(S4, 'frame-s3-pcb', '오른팔 덧판 (소3 PCB)', (XR + 1.6, OY, OZ), FR, RT, exp=(8, 0, -40), group=A, note='왼팔과 거리를 맞춤')
fasten_bolt(S4, (XR, OY, OZ), LT, 3.2, '오른팔 축 볼트', nut=False, group=A)
panel(S4, 'frame-s5-pcb', '목 안쪽 띠 (소7 48mm PCB)', (XR, OY, OZ - 70), FR, LT, exp=(-6, 0, -50), group=A, note='목 가로 기둥과 오른팔 사이를 메움')
for r in (50.0, 70.0, 90.0):
    add_spacer(S4, (XL, OY, OZ - r), RT, 20, '목 가로 기둥', nut_face=(GD, OY, OZ - r), exp=(0, 0, -50), group=A, note='두 팔을 이음')
    fasten_bolt(S4, (XR + 1.6, OY, OZ - r), RT, 3.8, '목 가로 기둥 체결', nut=False, group=A)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 꼬리 (서보 · 팔 위아래 · 꼬리 몸). 조립 자세 = 곧게
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
T = 'tail'
def tl(x, y, p): return (x, y, TZ + p)
for bx in (-5.0, 5.0):
    for bz in (25.0, 75.0):
        add_spacer(S5, (bx, TOP, bz), UP, 25, '꼬리 서보 기둥', nut_face=(bx, BOT, bz), exp=(0, 10, 0))
        fasten_bolt(S5, (bx, TOP + 27.4, bz), UP, 2.4, '꼬리 서보 귀 체결', nut=False)
add(S5, 'servo-digital', '꼬리 서보 OUT2 (서보모터)', (0, TA - 28.5, TZ - 10), (20, 33, 40), BLACK, 'servo', '축이 위를 봄',
    origin=(0, TA - 45, TZ - 10), shaft=(0, TA - 4.8, TZ), up=UP, xdir=FR, exp=(0, 24, 0), h='귀 구멍 4곳을 서포트 25에 볼트 3×6')
add(S5, 'wheel-guide-30-servo', '꼬리 허브 (휠가이드 서보)', tl(0, TA - 4, 0), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1,
    origin=tl(0, TA, 0), xdir=BK, up=DN, exp=(0, 30, 0), group=T, h='서보 출력축에 끼움')
UA = XB - 1.6               # 120.4 위 팔 아랫면
panel(S5, 'frame-m6-pcb', '꼬리 아래 팔 (중6 PCB)', tl(0, TA, 15), BK, UP, exp=(0, 36, 10), group=T)
panel(S5, 'frame-m6-pcb', '꼬리 위 팔 (중6 PCB)', tl(0, UA, 15), BK, UP, exp=(0, 44, 10), group=T, note='무거운 꼬리를 위에서도 잡아 서보 축이 휘지 않음')
hook(S5, '꼬리 위 관절 (후크 S35)', tl(0, XB + 1.6, 0), UP)
for p in (-10.0, 10.0): fasten_bolt(S5, tl(0, TA + 1.6, p), UP, 4.3, '꼬리 허브 체결', bolt_id='bolt-m3x10', group=T)
fasten_tapping(S5, tl(0, TA + 1.6, 0), UP, '꼬리 서보 축 고정', group=T)
panel(S5, 'frame-option-pcb', '꼬리 아래 이음 판 (옵션 PCB)', tl(0, TA + 1.6, 45), BK, UP, exp=(0, 36, 40), group=T)
panel(S5, 'frame-option-pcb', '꼬리 위 이음 판 (옵션 PCB)', tl(0, UA - 1.6, 45), BK, UP, exp=(0, 44, 40), group=T)
for x, p in ((-5.0, 30.0), (5.0, 40.0)):
    fasten_bolt(S5, tl(x, TA + 3.2, p), UP, 3.2, '꼬리 떼는 볼트 아래', group=T)
    fasten_bolt(S5, tl(x, UA + 1.6, p), UP, 3.2, '꼬리 떼는 볼트 위', group=T)
TB, TT = TA + 3.2, UA - 1.6     # 81.0 · 118.8 꼬리 몸 아래 · 위
for sx, sd in SIDES:
    p = 50.0 if sx < 0 else 60.0
    corner(S5, f'꼬리 받침 아래 {sd}', tl(9 * sx, TB, p), (-sx, 0, 0), UP, [F], [N], exp=(0, 36, 50), group=T)
    corner(S5, f'꼬리 받침 위 {sd}', tl(9 * sx, TT, p), (-sx, 0, 0), DN, [F], [N], exp=(0, 44, 50), group=T)
    panel(S5, 'frame-m-pcb', f'꼬리 몸 {sd} (중프레임 4×8 PCB)', tl(9 * sx, TB + 19, 75), BK, (sx, 0, 0), exp=(20 * sx, 40, 60), group=T)
    panel(S5, 'battle-g', f'꼬리 옆 무늬 {sd} (배틀무기 G)', tl(9 * sx, TB + 19, 155), BK, (-sx, 0, 0), WHITE, exp=(14 * sx, 40, 90), group=T)
    for dy in (-5.0, 5.0): fasten_bolt(S5, tl(10.6 * sx, TB + 19 + dy, 110), (sx, 0, 0), 3.2, '꼬리 옆 무늬 체결', group=T)
    panel(S5, 'battle-t', f'꼬리 끝 {sd} (배틀무기 T)', tl(9 if sx > 0 else -10.6, TB + 14 + 17.4, 198.8), FR, RT, WHITE, exp=(10 * sx, 50, 120), group=T, note='위로 휜 꼬리 끝')
    for p in (190.0, 200.0): fasten_bolt(S5, tl(10.6 * sx, TB + 14, p), (sx, 0, 0), 3.2, '꼬리 끝 체결', group=T)
for p in (130.0, 150.0, 170.0):
    add_spacer(S5, tl(-7.4, TB + 24, p), RT, 15, '꼬리 가로 기둥', nut_face=tl(-9, TB + 24, p), exp=(0, 40, 90), group=T)
    fasten_bolt(S5, tl(9, TB + 24, p), RT, 1.6, '꼬리 가로 기둥 체결', nut=False, group=T)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 몸통 (바닥 · CPU · 등 · 옆구리 비늘)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
for sx, sd in SIDES:
    for bx, bz in ((35.0, 25.0), (45.0, 25.0), (35.0, 75.0), (45.0, 75.0)):
        add_spacer(S6, (bx * sx, MF_T, bz), UP, 40, '몸통 기둥', nut_face=(bx * sx, BOT, bz), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        add_spacer(S6, (bx * sx, MF_T + 40, bz), UP, 15, '몸통 기둥 끝', exp=(0, 22, 0))
        if (bx, bz) != (45.0, 25.0): fasten_bolt(S6, (bx * sx, PT, bz), UP, 1.6, '몸통 바닥 체결', nut=False)
    for bz in (25.0, 65.0):
        add_spacer(S6, (45 * sx, PT + 1.6, bz), UP, 40, '등 기둥', nut_face=(45 * sx, PB, bz) if bz > 30 else None, exp=(0, 70, 0), note='엉덩이 판 · 몸통 바닥을 함께 조임')
        fasten_bolt(S6, (45 * sx, RT_, bz), UP, 1.6, '등판 체결', nut=False)
panel(S6, 'frame-main-pcb', '몸통 바닥 (메인 PCB 8×12)', (0, PB, 40), RT, UP, exp=(0, 44, 0))
CPU_B = PT + 5
for bx, bz in ((25.0, 75.0), (-25.0, 75.0), (25.0, 5.0)):
    add_spacer(S6, (bx, PT, bz), UP, 5, 'CPU 받침', nut_face=(bx, PB, bz), exp=(0, 52, 0))
    fasten_bolt(S6, (bx, CPU_B + 1.6, bz), UP, 1.6, 'CPU 체결', nut=False)
add(S6, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-2.5, CPU_B + 6.75, 37.5), (61, 13.5, 81), WHITE, note='등 아래 몸통 속. 뒤가 열려 있어 선을 꽂기 쉬움',
    origin=(-2.5, CPU_B, 37.5), xdir=FR, up=UP, exp=(0, 60, 0), h='받침 3개에 볼트 3×6')
panel(S6, 'frame-main-pcb', '등판 (메인 PCB 8×12)', (0, RB, 40), RT, UP, exp=(0, 92, 0))
panel(S6, 'frame-mid-pcb', '꼬리 위 가로대 (중프레임 PCB)', (0, XB, 60), RT, UP, exp=(0, 80, 0), note='가운데 구멍에 꼬리 위 팔을 후크로 매닮')
for x in (-25.0, 25.0):
    for z in (55.0, 65.0):
        add_spacer(S6, (x, RB, z), DN, 5, '꼬리 위 가로대 받침', nut_face=(x, RT_, z), exp=(0, 86, 0))
        fasten_bolt(S6, (x, XB, z), DN, 1.6, '꼬리 위 가로대 체결', nut=False)
def side_scale(sx, sd):
    e, h = (59 * sx, RB, 40), (sx, 0.0, 0.0)
    at = lambda z: (59 * sx, RB, z)
    slope(S6, 'frame-mid-pcb', f'옆구리 {sd} 위 (중프레임 PCB)', e, h, 9.0)
    slope(S6, 'battle-g', f'옆구리 {sd} 아래 (배틀무기 G)', e, h, 29.0, WHITE)
    d = (C60 * sx, -S60, 0.0); n = (S60 * sx, C60, 0.0)
    for z in (5.0, 35.0, 55.0, 75.0):
        slope_corner(S6, at(z), h, 1.6, f'옆구리 {sd}')
        slope(S6, 'frame-s4-pcb', f'옆구리 {sd} 비늘 (소4 PCB)', at(z), h, 19.0, lift=1.6, along=False)
        for s in (4.0, 14.0, 24.0, 34.0):
            p = at(z); fasten_bolt(S6, tuple(p[i] + d[i] * s + n[i] * 3.2 for i in range(3)), n, 3.2, f'옆구리 {sd} 비늘 체결', nut=s > 20)
for sx, sd in SIDES: side_scale(sx, sd)
# 등 비늘: 등판 위로 두 겹
for x in (-15.0, 15.0):
    for z in (5.0, 35.0, 65.0):
        add_spacer(S6, (x, RT_, z), UP, 5, '등 비늘 받침', nut_face=(x, RB, z), exp=(0, 102, 0))
panel(S6, 'frame-m-pcb', '등 비늘 (중프레임 4×8 PCB)', (0, RT_ + 5, 40), BK, UP, exp=(0, 112, 0))
for x in (-15.0, 15.0):
    for z in (5.0, 35.0, 65.0): fasten_bolt(S6, (x, RT_ + 6.6, z), UP, 1.6, '등 비늘 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 다리 4개 (바퀴 덮개 · 다리 · 발)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
LX = 109.0                  # 다리 안쪽 면 x
LY0 = PT - 78               # 9.0 다리 아래 끝
for sx, sd in SIDES:
    O = (sx, 0, 0); I = (-sx, 0, 0)
    panel(S7, 'frame-half-pcb', f'엉덩이 판 {sd} (반판 PCB 6×8)', (80 * sx, PT, 40), RT, UP, exp=(50 * sx, 50, 0))
    panel(S7, 'frame-m-pcb', f'어깨 덮개 {sd} (중프레임 4×8 PCB)', (90 * sx, PT, -40), BK, UP, exp=(50 * sx, 50, 0), note='앞바퀴 위')
    for z in (15.0, 45.0, 65.0): fasten_bolt(S7, (55 * sx, PT + 1.6, z), UP, 3.2, f'엉덩이 판 {sd} 체결')
    panel(S7, 'frame-mid-pcb', f'덮개 이음 판 {sd} 안 (중프레임 PCB)', (80 * sx, PT + 1.6, 0), BK, UP, exp=(50 * sx, 60, 0))
    panel(S7, 'frame-s4-pcb', f'덮개 이음 판 {sd} 밖 (소4 PCB)', (105 * sx, PT + 1.6, 10), BK, UP, exp=(50 * sx, 60, 0))
    for x, z in ((75.0, -35.0), (75.0, -15.0), (75.0, 15.0), (85.0, 35.0), (105.0, -5.0), (105.0, 15.0), (105.0, 25.0)): fasten_bolt(S7, (x * sx, PT + 3.2, z), UP, 3.2, f'덮개 이음 판 {sd} 체결')
    for c, tag in ((WZ_F, '앞'), (WZ_R, '뒤')):
        panel(S7, 'frame-m-pcb', f'{tag}다리 {sd} (중프레임 4×8 PCB)', (LX * sx, PT - 39, c), UP, O, exp=(80 * sx, 20, 0), note='창으로 바퀴가 보임')
        for dz in (-15.0, 15.0):
            corner(S7, f'{tag}다리 받침 {sd}', (LX * sx, PT, c + dz), I, DN, [N], [F], exp=(50 * sx, 40, 0))
            corner(S7, f'{tag}발 받침 {sd}', ((LX + 1.6) * sx, LY0, c + dz), O, UP, [F], [N], exp=(96 * sx, 10, 0))
        panel(S7, 'frame-option-plastic', f'{tag}발 {sd} (옵션 플라스틱)', ((LX + 10.6) * sx, LY0 - 1.6, c), BK, UP, exp=(100 * sx, 0, 0))
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-t': 3.5, 'battle-u': 6, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6,
    'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3,
    'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2,
    'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5,
    'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
def neck_move(g, a):
    """목을 a°로 들 때 묶음 g의 부품 자리를 옮기는 함수 (y, z)"""
    c, s_ = math.cos(a * DEG), math.sin(a * DEG)
    if g == 'head': return lambda y, z: (y + NL * s_, z + NL * (1 - c))
    y0, z0 = (OY, OZ) if g == 'neck' else (SY, SZ)
    return lambda y, z: (y0 + (y - y0) * c + (z0 - z) * s_, z0 - (z0 - z) * c + (y - y0) * s_)
TAIL_OFF = [p for p in P if p.get('group') == 'tail' and p['c'][2] > TZ + 25]        # 떼는 볼트 4개를 풀면 떨어지는 꼬리
def cg(a=0.0, tail=True):
    """목을 a°로 들었을 때 (무게, y, z)"""
    off = set() if tail else {id(p) for p in TAIL_OFF}; m = my = mz = 0.0
    for p in P:
        if id(p) in off: continue
        g, w = p.get('group'), part_mass(p); y, z = p['c'][1], p['c'][2]
        if g in ('neck', 'link', 'head'): y, z = neck_move(g, a)(y, z)
        m += w; my += w * y; mz += w * z
    return m, my / m, mz / m
def servo_load(a):
    e = lambda v: sum(part_mass(p) * neck_move(p['group'], v)(p['c'][1], p['c'][2])[0] for p in P if p.get('group') in ('neck', 'link', 'head'))
    return (e(a + 0.5) - e(a - 0.5)) / DEG / 10000
NECK_G, HEAD_G = (sum(part_mass(p) for p in P if p.get('group') in g) for g in (('neck', 'link'), ('head',)))
TAIL_G = sum(part_mass(p) for p in TAIL_OFF)
SERVO_LOAD = max(servo_load(a) for a in range(int(NECK_MIN), int(NECK_MAX) + 1))
# 건전지(23 g × 8)를 넣고 목을 −5°로 숙였을 때: 입에 얼마를 매달면 앞바퀴를 받침점으로 기우는가
CELLS = [(23 * 4, 0.0, CH, z - 9.4) for z in CB]
def cgc(a=0.0, tail=True):
    m, y, z = cg(a, tail); t = m + sum(c[0] for c in CELLS)
    return t, (m * y + sum(c[0] * c[2] for c in CELLS)) / t, (m * z + sum(c[0] * c[3] for c in CELLS)) / t
MOUTH = WZ_F - (neck_move('head', NECK_MIN)(0, HZ - 50)[1])       # 입에서 앞바퀴 축까지 거리
BAL = {(t, a): (cgc(a, t)[2] - WZ_F, math.degrees(math.atan2(cgc(a, t)[2] - WZ_F, cgc(a, t)[1]))) for t in (True, False) for a in (70, 30, -5)}
BITE = {t: cgc(-5, t)[0] * BAL[t, -5][0] / MOUTH for t in (True, False)}
TILT = [BAL[True, -5][1], math.degrees(math.atan2(WZ_R - cg(70)[2], cg(70)[1])), math.degrees(math.atan2(84.5 - abs(CG_X), CG_Y))]     # 앞 (목 숙임) · 뒤 (목 듦) · 옆

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 블루투스)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('가슴 · 어깨 (배터리 · 목 서보 기둥 · 어깨 가로판)', S3)),
    ('04', ('목 · 머리 (팔 2 · 수평 막대 2 · 머리)', S4)),
    ('05', ('꼬리 (서보 · 위아래 팔 · 꼬리 몸)', S5)),
    ('06', ('몸통 (바닥 · CPU · 등 · 옆구리 비늘)', S6)),
    ('07', ('다리 (바퀴 덮개 · 다리 4 · 발 4)', S7)),
    ('08', ('목 들기 · 꼬리 균형 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '목 서보 (Digital)', 'servo-digital', '−5° (숙임) ~ +70° (듦), 조립 자세 0° (목이 수평)'),
    ('OUT2', '꼬리 서보 (Digital)', 'servo-digital', '−25° ~ +25°, 조립 자세 0° (곧게)'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '가슴 앞 (앞뒤로 두 개)'),
]

CHANGES = [
    ('배터리', '2개를 차체 앞 끝에 나란히 세움', '가슴 앞에 두 개를 앞뒤로 겹쳐 세움 (z −86 ~ −127)'),
    ('목 팔 · 머리 옆판', '왼 x −11, 오른 9.4', '왼 −12.6, 오른 11.2 (지게차와 같음)'),
    ('수평 막대 구멍', '−65와 75', '−75와 65. 뒤 끝이 어깨 가로판에 닿지 않게'),
    ('몸통 바닥 · 등', '메인 플라스틱 y 88, 등 y 118', '메인 PCB 2장, 바닥 y 85.4, 등판 y 128.6. 꼬리 위 가로대는 등판 밑에 매닮'),
    ('옆구리', '반판 4장 + 배틀무기 S', '60° 비탈: 중프레임 + 흰 배틀무기 G를 소4 비늘 4개로 이음'),
    ('다리', 'x 104', 'x 109. 바퀴 덮개 두 장(뒤 반판, 앞 중프레임 4×8)을 이어 앞뒤 다리를 바퀴 바로 앞에 둠. 발톱은 뺌'),
    ('꼬리', 'ㅁ자 2 + 중프레임 4', 'ㅁ자 2 + 흰 배틀무기 G 2 + T 2. 위아래 팔에서 볼트 4개로 뗌'),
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
    ('10.7 움직임', '목 −5° ~ +70° (5° 간격) × 꼬리 −25° ~ +25°: check-overlap --sweep', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° (목을 숙였을 때) 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 6),
    ('5.2 후크 S35', '7개. 모두 맞닿은 2장', bom['s-hook-35'] == 7),
    ('목 서보 힘', f'목 {NECK_G:.0f} g · 머리 {HEAD_G:.0f} g을 드는 데 최대 {SERVO_LOAD:.2f} kg·cm (서보 4)', SERVO_LOAD < 2.4),
    ('꼬리 균형 실험', f'목을 숙이고 입에 매달 수 있는 무게: 꼬리 있을 때 {BITE[True]:.0f} g, 떼면 {max(0, BITE[False]):.0f} g', BITE[True] > 45 and BITE[False] < 23),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'목 긴 공룡 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'목 −5° ~ 70° · 꼬리 ±25° · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1400, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '목 들기 · 꼬리 균형 실험', '목 서보 −5° (숙임) ~ +70° (듦)')
    S, cx, gy = 1.2, 385, 440
    X, Y = (lambda z: cx + z * S), (lambda y: gy - y * S)
    def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
    def dot(p, r=4, f='#ffffff'): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r}" fill="{f}" stroke="#1d2230" stroke-width="1.6"/>')
    def body(tail):
        for z0, z1, y0, y1 in ((-79, 79, BOT, TOP), (-104, -86, CH - 29, CH + 29), (-127, -108, CH - 29, CH + 29), (-60, -20, OY - 10, OY + 10), (-79, -1, SY - 9, SY + 9), (1, 79, PB, PT), (1, 79, PT, RT_)):
            sv.add(f'<rect x="{X(z0):.1f}" y="{Y(y1):.1f}" width="{(z1-z0)*S:.1f}" height="{max(2, (y1-y0)*S):.1f}" fill="#e3e7ee" stroke="#9aa3b0"/>')
        if tail:
            pts = ((TZ, TA), (TZ + 36, TB), (TZ + 114, TB), (TZ + 206, TB + 9), (TZ + 215, TB + 55), (TZ + 190, TB + 29), (TZ + 114, TT), (TZ + 36, TT), (TZ, XB))
            sv.add('<polygon points="' + ' '.join(f'{X(z):.1f},{Y(y):.1f}' for z, y in pts) + '" fill="#c9d0dc" stroke="#6b7280"/>')
        for wz in (WZ_F, WZ_R): sv.add(f'<circle cx="{X(wz):.1f}" cy="{Y(40):.1f}" r="{40*S:.1f}" fill="#d5dae3" fill-opacity="0.85" stroke="#6b7280"/>')
        sv.add(f'<line x1="30" y1="{gy}" x2="730" y2="{gy}" stroke="#6b7280"/>')
    def neck(a, c1, c2, c3):
        dz, dy = -NL * math.cos(a * DEG), NL * math.sin(a * DEG)
        h = lambda c, v: (OZ + dz - c - 15, OY + dy + v + 15)
        sv.add('<polygon points="' + ' '.join(f'{X(h(*q)[0]):.1f},{Y(h(*q)[1]):.1f}' for q in ((-39, -19), (35, -19), (73, -20), (39, -8), (80, 19), (-10, 20), (-39, 19))) + f'" fill="{c3}"/>')
        line((OZ, OY), (OZ + dz, OY + dy), c1, 9); line((SZ, SY), (SZ + dz, SY + dy), c2, 9)
        for p in ((OZ, OY), (OZ + dz, OY + dy), (SZ, SY), (SZ + dz, SY + dy)): dot(p)
    sv.text(40, 96, '① 옆에서 본 목 링크 (왼쪽 = 앞. 흐리게 = 듦, 진하게 = 숙임)', 12, '#1d2230', 700)
    body(True); neck(70, '#f3c48f', '#a9c4f1', '#c4c9d2'); neck(-5, '#e07b00', '#2f6fd6', '#1d2230')
    gy = 850
    sv.text(40, 500, '② 목을 숙인 자세의 무게중심 (초록 = 꼬리 있음, 빨강 = 꼬리 뗌)', 12, '#1d2230', 700)
    body(True); neck(-5, '#e07b00', '#2f6fd6', '#1d2230')
    sv.add(f'<path d="M {X(WZ_F):.1f} {gy} l -11 20 h 22 z" fill="#1d2230"/>')
    for t, col in ((True, '#1f9d55'), (False, '#c8202b')):
        _, y_, z_ = cgc(-5, t); sv.add(f'<line x1="{X(z_):.1f}" y1="{Y(y_):.1f}" x2="{X(z_):.1f}" y2="{gy}" stroke="{col}" stroke-dasharray="4 3"/>'); dot((z_, y_), 6, col)
    x, y = 790, 110
    sv.text(x, y, '③ 무게중심이 앞바퀴(받침점)에서 얼마나 뒤에 있나', 12, '#1d2230', 700); y += 24
    for t, tag in ((True, '꼬리 있음'), (False, '꼬리 뗌')):
        for a in (70, 30, -5):
            d, ang = BAL[t, a]
            sv.text(x + 10, y, tag, 10.5); sv.text(x + 100, y, f'목 {a:+d}°', 10.5); sv.text(x + 180, y, f'{d:+.1f} mm', 10.5); sv.text(x + 260, y, f'앞으로 {ang:.0f}°까지 버팀' if d > 0 else '앞으로 기운다', 10.5, '#1d2230' if d > 0 else '#c8202b'); y += 20
    y += 14
    for head, lines in (
        ('④ 놀이와 실험', ('입에 종이컵을 매달고 목을 숙인 뒤 건전지(23 g)를 하나씩 넣는다', f'뒷바퀴가 들리는 무게: 꼬리 있음 약 {BITE[True]:.0f} g, 꼬리 떼면 거의 0 g', '꼬리 팔 위아래의 볼트 4개를 풀어 꼬리를 뗀다', '왜 꼬리가 있으면 더 무거운 먹이를 물 수 있을까?', '부품 무게로 셈한 값이라 실물에서 다시 확인한다')),
        ('⑤ 꼭 지킬 것', ('서보를 0°에 맞추고 목을 수평으로 한 채 휠가이드 끼우기', '위아래 목 막대는 꼭 같은 길이 (중16)', '달릴 때는 목을 30° 이상 들고 천천히. 꼬리를 뗀 채로 달리지 않기', f'목 서보에 걸리는 힘 {SERVO_LOAD:.1f} kg·cm (서보 4)')),
        ('⑥ 넘어짐', (f'앞 {TILT[0]:.0f}° (목을 숙였을 때) · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음',)),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/long-neck-dino/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/long_neck_dino_blueprint.py` · 검사: `node tools/check-rules.mjs long-neck-dino` · `node tools/check-overlap.mjs long-neck-dino --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('평행한 막대로 머리를 늘 앞으로 향하게 하는 방법과 꼬리 균형 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 목 (OUT1) · 꼬리 (OUT2) | 목 −5° ~ +70° · 꼬리 −25° ~ +25° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 앞쪽은 목을 숙였을 때 값입니다. 서보를 0°에 맞추고 목을 수평으로, 꼬리를 곧게 한 채 휠가이드를 끼웁니다.')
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
    'neck': {'axis': [OZ, OY], 'link': [SZ, SY], 'arm': NL, 'minDeg': NECK_MIN, 'maxDeg': NECK_MAX},
    'tail': {'axis': [0, TZ], 'minDeg': TAIL_MIN, 'maxDeg': TAIL_MAX, 'offZ': TZ + 25},
    'bite': [round(BITE[True]), round(BITE[False])],
    'balance': {f'{"tail" if t else "none"}|{a}': round(v[0], 1) for (t, a), v in BAL.items()},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WZ_R if sz > 0 else WZ_F], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-m16-pcb'], ['s-hook-35', 'frame-mid-pcb'], ['s-hook-35', 'frame-m6-pcb'], ['s-hook-35', 'frame-m-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'long-neck-dino'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'long-neck-dino', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 목 긴 공룡 로봇 조립 데이터 — tools/long_neck_dino_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'목 긴 공룡 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 목 {NECK_G:.0f} 머리 {HEAD_G:.0f} 꼬리 {TAIL_G:.0f} g {SERVO_LOAD:.2f} kg·cm · 먹이 {BITE[True]:.0f}/{BITE[False]:.0f} g · 균형 {[(k, round(v[0], 1)) for k, v in BAL.items()]} · 5×13 {bom["frame-5x13-pcb"]}')
