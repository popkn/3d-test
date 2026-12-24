# 굴착기 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/excavator/1단계_구조설계.md
#   배우는 것 = 지레. 서보 1개로 팔을 들고, 서보 1개로 버킷을 돌리고, 캐터필러로 달린다.
#   움직임 식은 src/excavator/linkage.js와 같다. 조립 자세 = 팔 0° · 버킷 0°
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/excavator_blueprint.py → excavator/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/excavator/assembly.js
#        검사: node tools/check-rules.mjs excavator · node tools/check-overlap.mjs excavator --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'excavator')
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
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'servo-digital': 'Servo Motor [Digital]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'caterpillar-sprocket': '캐터필러 휠 (톱니)',
    'caterpillar-wheel-guide': '캐터필러 휠가이드 [육각]',
    'caterpillar-link': '캐터필러 (마디)',
    'caterpillar-rubber': '캐터필러 러버',
    'shaft-75': '축 75mm [Ø3]',
    'axle-guide': '축가이드',
    'grab': '그랩 [플라스틱]',
    'support-spacer': '서포트',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'bolt-m3x6': '볼트 3×6',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '굴착기 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수
# ═══════════════════════════════════════════════════════════════════════
TOP = 16.5                  # 차체 윗면
BOT = TOP - 1.6
YC = TOP + 19.0             # 35.5 궤도 축 높이
R_PATH = 31.5               # 궤도 마디 중심 반지름
ZF, ZR, TRACK_X = -60.0, 60.0, 79.0
DECK_B = TOP + 40.0         # 56.5
DECK_T = DECK_B + 1.6       # 58.1
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
# 팔 (1단계 2절). 조립 자세 = 팔 0°, 버킷 0°. 팔 좌표 s = 축에서 앞쪽
OX, OY, OZ = 21.0, 107.1, -30.0     # 팔 휠가이드 면 · 축
ARM_L, EXP_SHIFT = 125.0, 20.0
AX0, AX1 = OX - 1.6, OX             # 팔 판 x [19.4, 21.0]
ARM_REST, ARM_MIN, ARM_MAX, ARM_EXP_MIN = 0.0, -22.0, 45.0, -5.0
REL_MAX = 90.0
MIN_REL = [(-22, 20), (-20, 15), (-15, -5), (-10, -25), (-5, -70), (0, -75), (45, -75)]
def min_rel(th):
    if th <= MIN_REL[0][0]: return MIN_REL[0][1]
    for (a, b), (c, d) in zip(MIN_REL, MIN_REL[1:]):
        if th <= c: return b + (d - b) * (th - a) / (c - a)
    return MIN_REL[-1][1]
BZ = OZ - ARM_L                     # -155 버킷 서보 축
GX = -29.0                          # 버킷 휠가이드 면
HX = GX - 7.0                       # -36 버킷 걸이 안쪽 면
BK_X = HX + 19.0                    # -17 버킷 가운데
FLOOR_W = -57.0                     # 버킷 바닥 (서보 축에서 아래로)
CAB_L, CAB_R, CAB_F, CAB_K, CAB_T = -39.0, -1.0, -69.0, -1.0, DECK_T + 78   # 운전석 안쪽 면 · 천장 아랫면 136.1
ENG_X, ENG_F, ENG_K, ENG_T = 59.0, 11.0, 89.0, DECK_T + 38                  # 엔진실 안쪽 면 · 지붕 아랫면 96.1
FEN_B = DECK_T + 25                 # 83.1 앞 궤도 덮개 아랫면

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

# ═══════════════════════════════════════════════════════════════════════
# ── 01 차체 (메인 PCB 2장 + 중프레임 이음 + 배터리)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for sz, side in ((-1, '앞'), (1, '뒤')):
    plate(S1, 'frame-main-pcb', f'차체 바닥판 {side} (메인 PCB 8×12)', (0, TOP - 0.8, 40.0 * sz), (118, 1.6, 78), BLACK, MAIN_U, MAIN_V, 0, 2,
          f'기준 부품 · y [{BOT:.1f}, {TOP:.1f}] · z [{40*sz-39:+.0f},{40*sz+39:+.0f}] · 긴 변 좌우',
          origin=(0, BOT, 40.0 * sz), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, -18, 24 * sz),
          h=f'메인 PCB 2장 차체의 {side}판 (긴 변을 좌우로, 가운데 틈 2 mm)')
panel(S1, 'frame-mid-pcb', '차체 이음 판 (중프레임 PCB)', (0, TOP, 0), (1, 0, 0), (0, 1, 0), exp=(0, 14, 0), note='이음매 z = 0 위 · 네 모서리 볼트',
      h='두 바닥판 이음매 위에 얹고 네 모서리(x ±35, z ±5)에 볼트 + 너트')
for bx in (-35.0, 35.0):
    for bz in (-5.0, 5.0):
        fasten_bolt(S1, (bx, TOP + 1.6, bz), (0, 1, 0), 3.2, '차체 이음 판 체결')
BATT_Y = TOP + 5.0
for bx in (-35, 35):
    for bz in (-15, 15):
        add_spacer(S1, (bx, TOP, bz), (0, 1, 0), 5, '배터리 받침', nut_face=(bx, BOT, bz), exp=(0, 10, 0))
add(S1, 'battery-case-4aa', '배터리케이스 (AA 4개, 6V)', (0, BATT_Y + 9.4, 0.0), (79.6, 18.8, 58), BLACK,
    note=f'차체 한가운데 낮은 자리 · z [-29,+29] · 바닥 y {BATT_Y:.1f}',
    origin=(0, BATT_Y, 0.0), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, 24, 0), h='받침 서포트 4개 암나사에 귀 구멍 볼트 3×6')
for bx in (-35, 35):
    for bz in (-15, 15):
        fasten_bolt(S1, (bx, BATT_Y + 2.5, bz), (0, 1, 0), 2.5, '배터리케이스 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 02 무한궤도 구동부 (DC 130rpm × 2 · 앞뒤 축 간격 120 mm)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
def track_links():
    """궤도 마디 정확한 외향 법선 (ny, nz) · 진행 접선 (ty, tz) · 원점 계산."""
    S_len = ZR - ZF  # 120 mm
    L_tot = 2 * S_len + 2 * math.pi * R_PATH
    n = round(L_tot / 10.0)  # 마디 10 mm 피치 → 44마디
    step = L_tot / n
    out = []
    for i in range(n):
        d = i * step
        if d < S_len:
            za, ya = ZF + d, YC
            ny, nz, ty, tz, a = -1.0, 0.0, 0.0, 1.0, 0.0
        elif d < S_len + math.pi * R_PATH:
            th = (d - S_len) / R_PATH
            za, ya = ZR, YC
            ny, nz = -math.cos(th), math.sin(th)
            ty, tz = math.sin(th), math.cos(th)
            a = th / DEG
        elif d < 2 * S_len + math.pi * R_PATH:
            za, ya = ZR - (d - S_len - math.pi * R_PATH), YC
            ny, nz, ty, tz, a = 1.0, 0.0, 0.0, -1.0, 180.0
        else:
            th = (d - 2 * S_len - math.pi * R_PATH) / R_PATH
            za, ya = ZF, YC
            ny, nz = math.cos(th), -math.sin(th)
            ty, tz = -math.sin(th), -math.cos(th)
            a = 180.0 + th / DEG
        out.append((za, ya, ny, nz, ty, tz, a, d))
    return out

LINKS = track_links()

for sx, mport, side in ((-1, 'M1', '왼'), (1, 'M2', '오른')):
    stag = 'R' if sx > 0 else 'L'
    # ① 뒤 구동 모터 받침 motor-frame-3x3 × 2 (z = ZR−35 · ZR+15)
    for gz, tag in ((ZR - 35, '앞'), (ZR + 15, '뒤')):
        add(S2, 'motor-frame-3x3', f'{side} 구동 모터 받침 {tag} (모터프레임 3×3)', (45 * sx, TOP + 14.0, gz), (28, 28, 8), METAL,
            note=f'바닥 구멍 x={45*sx:+.0f},{55*sx:+.0f} · 세운 다리 x=[{58*sx:+.0f},{59*sx:+.0f}] · 구멍 y=30.5/40.5',
            origin=(59.0 * sx, TOP, gz), xdir=(sx, 0, 0), up=(0, 1, 0), exp=(20 * sx, 16, 0), h='바닥판 긴 쪽 가장자리에 볼트 3×6 + 너트 2벌')
        for dx in (45, 55):
            fasten_bolt(S2, (dx * sx, TOP + 1.0, gz), (0, 1, 0), 2.6, f'{side} 구동 모터 받침 {tag} 바닥 체결')

    # ② 뒤 구동 모터 DC 130rpm
    add(S2, 'dc-motor-130-rs', f'{side} 구동 모터 (DC 130rpm, {mport})', (50.5 * sx, YC, ZR - 10.0), (33, 20, 40), BLACK, 'servo',
        f'귀 x=[{55.6*sx:+.1f},{58.0*sx:+.1f}] 세운 다리 0.0 mm 밀착 · 몸통 x=[{34*sx:+.0f},{67*sx:+.0f}] · 축 z={ZR:+.0f}',
        origin=(34.0 * sx, YC, ZR - 10.0), shaft=(74.2 * sx, YC, ZR), up=(sx, 0, 0), xdir=(0, 0, -1), exp=(34 * sx, 0, 0),
        h='귀 구멍 4곳을 모터프레임 2·3번 구멍(y=30.5/40.5)에 볼트 3×6 + 너트')
    for gz in (ZR - 35, ZR + 15):
        for dy in (-5, 5):
            fasten_bolt(S2, (59.0 * sx, YC + dy, gz), (sx, 0, 0), 3.4, f'{side} 구동 모터 귀 체결')

    # ③ 뒤 구동 휠가이드[육각] + 톱니 휠(Ø60) + 축 고정 볼트 2.6×10 (모두 축 (YC=35.5, ZR) 동축)
    grp_r = f'spr_{stag}_rear'
    add(S2, 'caterpillar-wheel-guide', f'{side} 뒤 구동 휠가이드 [육각]', (80.0 * sx, YC, ZR), (26, 30, 30), WHITE, 'disc',
        f'x=[{67*sx:+.0f},{93*sx:+.0f}] · 모터 육각축(±69..±74.2) 5.2 mm 직결 · 바깥 Ø30 플랜지 궤도 이탈 방지', axis=0,
        origin=(93.0 * sx, YC, ZR), xdir=(0, 0, sx), up=(-sx, 0, 0), exp=(54 * sx, 0, 0), group=grp_r,
        h='모터 육각 허브에 끝까지 밀어 끼움')
    add(S2, 'caterpillar-sprocket', f'{side} 뒤 구동 휠 (캐터필러 톱니 휠)', (TRACK_X * sx, YC, ZR), (10, 60, 60), WHITE, 'disc',
        f'x=[{(TRACK_X-5)*sx:+.0f},{(TRACK_X+5)*sx:+.0f}] · 휠가이드 육각 몸통에 동축 결합', axis=0,
        origin=(TRACK_X * sx, YC - 30.0, ZR), xdir=(0, 0, -sx), up=(0, 1, 0), exp=(64 * sx, 0, 0), group=grp_r,
        h='휠가이드 육각 몸통에 끼워 정렬')
    fasten_tapping(S2, (93.0 * sx, YC, ZR), (sx, 0, 0), f'{side} 뒤 구동 휠 축 고정', group=grp_r)

    # ④ 앞 아이들러 축 받침: 서포트 7+7=14 mm 4기둥(±45/±55, ZF±5) → axle-guide 바닥 y=30.5 → 축 높이 30.5+5=35.5=YC!
    for ax_x in (45, 55):
        for ax_z in (ZF - 5, ZF + 5):
            add_spacer(S2, (ax_x * sx, TOP, ax_z), (0, 1, 0), 7, f'{side} 앞 축 받침 아래 기둥',
                       nut_face=(ax_x * sx, BOT, ax_z), exp=(20 * sx, 10, -10), note='y [16.5, 23.5]')
            add_spacer(S2, (ax_x * sx, TOP + 7.0, ax_z), (0, 1, 0), 7, f'{side} 앞 축 받침 위 기둥',
                       nut_face=None, exp=(20 * sx, 18, -10), note='7+7=14 mm → y=30.5 (축가이드 축=35.5=YC!)')
    add(S2, 'axle-guide', f'{side} 앞 아이들러 축가이드', (50.0 * sx, TOP + 14.4 + 4.75, ZF), (28, 9.5, 18), BLUE,
        note=f'서포트 14 mm 위(하부 베벨 y=30.5 밀착) · Ø3 축 구멍 y=35.9 · 4볼트 체결',
        origin=(50.0 * sx, TOP + 14.4, ZF), xdir=(1, 0, 0), up=(0, 1, 0), exp=(24 * sx, 24, -14),
        h='4개 구멍(±45/±55, z=-65/-55)을 서포트 7+7 암나사에 볼트 3×6')
    for ax_x in (45, 55):
        for ax_z in (ZF - 5, ZF + 5):
            fasten_bolt(S2, (ax_x * sx, TOP + 14.4 + 2.9, ax_z), (0, 1, 0), 3.3, f'{side} 앞 축가이드 체결', nut=False)

    # ⑤ 앞 아이들러 축(shaft-75: x=[±24, ±99]) + 휠가이드[육각] + 톱니 휠(Ø60) (규칙 2.5 궤도 종동륜). 축은 축가이드 구멍의 한가운데 (규칙 2.7.5)
    YF = YC + 0.4
    add(S2, 'shaft-75', f'{side} 앞 아이들러 축 (75mm Ø3)', (61.5 * sx, YF, ZF), (75, 3, 3), METAL, 'cyl',
        f'x=[{24*sx:+.0f},{99*sx:+.0f}] · 축가이드 보어(±44..±56) 관통 · y={YF:.1f} 구멍 한가운데', axis=0,
        origin=(61.5 * sx, YF, ZF), xdir=(1, 0, 0), up=(0, 1, 0), exp=(44 * sx, 0, -18),
        h='축가이드 Ø3 구멍을 관통해 바깥으로 끼움')
    grp_f = f'spr_{stag}_front'
    add(S2, 'caterpillar-wheel-guide', f'{side} 앞 아이들러 휠가이드 [육각]', (80.0 * sx, YF, ZF), (26, 30, 30), WHITE, 'disc',
        f'x=[{67*sx:+.0f},{93*sx:+.0f}] · 앞 축 동축 장착 · Ø30 플랜지 궤도 이탈 방지', axis=0,
        origin=(93.0 * sx, YF, ZF), xdir=(0, 0, sx), up=(-sx, 0, 0), exp=(54 * sx, 0, -18), group=grp_f,
        h='앞 아이들러 축에 끼움')
    add(S2, 'caterpillar-sprocket', f'{side} 앞 아이들러 휠 (캐터필러 톱니 휠)', (TRACK_X * sx, YF, ZF), (10, 60, 60), WHITE, 'disc',
        f'x=[{(TRACK_X-5)*sx:+.0f},{(TRACK_X+5)*sx:+.0f}] · 궤도 순환용 종동륜 (규칙 2.5 예외)', axis=0,
        origin=(TRACK_X * sx, YF - 30.0, ZF), xdir=(0, 0, -sx), up=(0, 1, 0), exp=(64 * sx, 0, -18), group=grp_f,
        h='앞 휠가이드에 동축 장착')

    # ⑥ 무한궤도 마디 + 러버 36개 (실측 원점·접선·외향 법선 명시 → 최하단 러버 y=0.00 mm!)
    for za, ya, ny, nz, ty, tz, a, d in LINKS:
        th = a * DEG
        sy_l = abs(3.0 * math.cos(th)) + abs(10.0 * math.sin(th))
        sz_l = abs(10.0 * math.cos(th)) + abs(3.0 * math.sin(th))
        sy_r = abs(2.5 * math.cos(th)) + abs(7.5 * math.sin(th))
        sz_r = abs(7.5 * math.cos(th)) + abs(2.5 * math.sin(th))
        # link model: plate is at y_local ∈ [3.0, 6.0], lug at [0, 3.0] → root at r=27.0 puts plate at r=30..33!
        lo = (TRACK_X * sx, ya + ny * 27.0, za + nz * 27.0)
        lc = (TRACK_X * sx, ya + ny * 31.5, za + nz * 31.5)
        ro = (TRACK_X * sx, ya + ny * 33.0, za + nz * 33.0)
        rc = (TRACK_X * sx, ya + ny * 34.25, za + nz * 34.25)
        add(S2, 'caterpillar-link', '궤도 마디', lc, (22, sy_l, sz_l), BLACK,
            note='10 mm 피치 · r [30, 33]', origin=lo, xdir=(0, ty, tz), up=(0, ny, nz), tp=round(d, 2), exp=(82 * sx, 0, 0))
        add(S2, 'caterpillar-rubber', '궤도 러버', rc, (18, sy_r, sz_r), BLUE,
            note='마디 바깥면 · r [33, 35.5] → 최하단 y=0.0', origin=ro, xdir=(0, ty, tz), up=(0, ny, nz), tp=round(d, 2), exp=(90 * sx, 0, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 03 상판 (기둥 8개 · 메인 플라스틱 2장) · 차체 앞뒤 막음판
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
POSTS = [(bx, bz) for bx in (-25.0, 25.0) for bz in (-75.0, -45.0, 45.0, 75.0)]
for bx, bz in POSTS:
    add_spacer(S3, (bx, TOP, bz), (0, 1, 0), 40, '상판 기둥', nut_face=(bx, BOT, bz), exp=(0, 20, 0))
for cz, tag in ((-40.0, '앞'), (40.0, '뒤')):
    panel(S3, 'frame-main-plastic', f'상판 {tag} (메인 플라스틱 8×12)', (0, DECK_B, cz), (1, 0, 0), (0, 1, 0), exp=(0, 40, 0), note='기둥 8개 위')
panel(S3, 'frame-mid-pcb', '상판 이음 판 (중프레임 PCB)', (0, DECK_B, 0), (1, 0, 0), (0, -1, 0), exp=(0, 24, 0), note='상판 두 장의 이음매 아래')
CAB_POST = (-25.0, -45.0)       # 운전석 L자 볼트가 같이 조이는 기둥
for bx, bz in POSTS:
    if (bx, bz) != CAB_POST: fasten_bolt(S3, (bx, DECK_T, bz), (0, 1, 0), 1.6, '상판 기둥 체결', nut=False)
for bz in (-5.0, 5.0):
    fasten_bolt(S3, (35.0, DECK_T, bz), (0, 1, 0), 3.2, '상판 이음 체결')     # 왼쪽 두 곳은 운전석 L자가 같이 조임
for bx in (-35.0, -15.0, 15.0, 35.0):
    corner(S3, '차체 앞 막음 받침', (bx, TOP, -79.0), (0, 0, 1), UP, [N, F], [F], exp=(0, 10, -10))
panel(S3, 'frame-5x13-pcb', '차체 앞 막음판 (5×13 PCB)', (0, YC, -79.0), (1, 0, 0), (0, 0, -1), exp=(0, 0, -30), note='바닥판과 상판 사이를 막음')
# 뒤는 모터 귀(z 80)를 비켜 폭 78로, 판 두 장 사이 틈으로 모터 열이 빠짐
for bx in (-15.0, -5.0, 5.0, 15.0):
    corner(S3, '차체 뒤 막음 아래 받침', (bx, TOP, 79.0), (0, 0, -1), UP, [N, F], [N, F], exp=(0, 10, 10))
    corner(S3, '차체 뒤 막음 위 받침', (bx, DECK_B, 79.0), (0, 0, -1), DN, [N, F], [N, F], exp=(0, 26, 10))
for y0, tag in ((TOP + 9, '아래'), (DECK_B - 9, '위')):
    panel(S3, 'frame-mid-pcb', f'차체 뒤 막음판 {tag} (중프레임 PCB)', (0, y0, 79.0), (1, 0, 0), (0, 0, 1), exp=(0, 0, 30), note='두 장 사이 틈으로 모터 열이 빠짐')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 팔 · 버킷 (서보 2 · 중16 PCB 팔 · 그랩 버킷)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
ARM_FOOT_Z = (-45.0, 5.0)
for bz, tag in zip(ARM_FOOT_Z, ('앞', '뒤')):
    bracket(S4, 'l-frame-2x6', f'팔 받침 기둥 {tag} (L자 2×6)', (41.0, DECK_T, bz), (1, 0, 0), (0, 1, 0), exp=(10, 24, 0), note='세운 다리 x [41, 42]')
    for bx in (45.0, 55.0):
        fasten_bolt(S4, (bx, DECK_T + 1, bz), (0, 1, 0), 2.6, f'팔 받침 기둥 {tag} 체결')
panel(S4, 'frame-m6-pcb', '받침 묶음 판 (중6 PCB)', (41.0, DECK_T + 29, -20.0), (0, 0, 1), (-1, 0, 0), exp=(-14, 20, 0), note='두 기둥을 묶어 흔들리지 않게 함')
for bz in ARM_FOOT_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S4, (39.4, DECK_T + 29 + dy, bz), (-1, 0, 0), 2.6, '받침 묶음 체결')
add(S4, 'servo-digital', '팔 서보 OUT1 (서보모터)', (49.5, OY, -20.0), (33, 20, 40), BLACK, 'servo',
    f'귀 = 기둥 맨 위 구멍 · 출력축 -X (y {OY:.1f}, z {OZ:.0f})',
    origin=(66.0, OY, -20.0), shaft=(25.8, OY, OZ), up=(-1, 0, 0), xdir=(0, 0, 1), exp=(34, 20, 0),
    h='귀 구멍 4곳을 기둥 맨 위 두 구멍에 볼트 3×6 + 너트')
for bz in ARM_FOOT_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S4, (41.0, OY + dy, bz), (-1, 0, 0), 3.4, '팔 서보 귀 체결')
add(S4, 'wheel-guide-30-servo', '팔 허브 (휠가이드 서보)', (OX + 4.0, OY, OZ), (8, 30, 30), WHITE, 'disc', '받침점. 서보 출력축에 끼움', axis=0,
    origin=(OX, OY, OZ), xdir=(0, 0, 1), up=(1, 0, 0), exp=(16, 14, 0), group='armhub', h='서보 출력축에 끼움')
for ds in (-10.0, 10.0):
    fasten_bolt(S4, (AX0, OY, OZ - ds), (-1, 0, 0), 4.0, '팔 허브 체결', bolt_id='bolt-m3x10', group='armhub')
fasten_tapping(S4, (AX0, OY, OZ), (-1, 0, 0), '팔 서보 축 고정', group='armhub')
def az(s): return OZ - s        # 팔 좌표 s → z (조립 자세)
panel(S4, 'frame-m16-pcb', '팔 (중16 PCB)', (AX1, OY, az(65)), (0, 0, -1), (-1, 0, 0), exp=(0, 40, -10), group='arm',
      note=f'받침점 = 구멍 -65 (실험: -45) · 버킷 축까지 {ARM_L:.0f} mm', h='휠가이드 ±10 구멍에 볼트 3×10 + 너트. 두 칸 옮기면 짧은 팔')
OUT_X = AX1 + 10                # 팔 바깥 덮개 안쪽 면
for s in (50.0, 80.0, 100.0, 120.0):
    for dt in (-5.0, 5.0):
        add_spacer(S4, (OUT_X, OY + dt, az(s)), (-1, 0, 0), 10, '팔 바깥 받침', nut_face=(OUT_X + 1.6, OY + dt, az(s)), exp=(8, 40, -10), group='arm')
        if s < 90:
            add_spacer(S4, (AX0, OY + dt, az(s)), (-1, 0, 0), 10, '팔 안쪽 받침', exp=(-10, 40, -10), group='arm', note='수나사가 팔을 지나 바깥 받침 암나사로')
            fasten_bolt(S4, (AX0 - 11.6, OY + dt, az(s)), (-1, 0, 0), 1.6, '팔 안쪽 판 체결', nut=False, group='arm')
        else:
            fasten_bolt(S4, (AX0, OY + dt, az(s)), (-1, 0, 0), 1.6, '팔 바깥 받침 체결', nut=False, group='arm')
panel(S4, 'frame-mid-plastic', '팔 바깥 판 (중 플라스틱)', (OUT_X, OY, az(90)), (0, 0, -1), (1, 0, 0), exp=(22, 40, -10), group='arm', note='팔이 휘지 않게 두 겹으로 묶음')
panel(S4, 'frame-option-plastic', '팔 안쪽 판 (옵션 플라스틱)', (AX0 - 10, OY, az(65)), (0, 0, -1), (-1, 0, 0), exp=(-22, 40, -10), group='arm', note='팔이 휘지 않게 두 겹으로 묶음')
for s in (90.0, 140.0):
    for dt in (-5.0, 5.0):
        add_spacer(S4, (AX0, OY + dt, az(s)), (-1, 0, 0), 25, '버킷 서보 받침', nut_face=(AX1, OY + dt, az(s)), exp=(-14, 40, -20), group='arm')
        fasten_bolt(S4, (AX0 - 27.4, OY + dt, az(s)), (-1, 0, 0), 2.4, '버킷 서보 귀 체결', nut=False, group='arm')
add(S4, 'servo-digital', '버킷 서보 OUT2 (서보모터)', (-0.5, OY, az(115)), (33, 20, 40), BLACK, 'servo', f'출력축 -X (z {BZ:.0f})',
    origin=(GX + 45, OY, az(115)), shaft=(GX + 4.8, OY, BZ), up=(-1, 0, 0), xdir=(0, 0, 1), exp=(-30, 40, -20), group='arm',
    h='귀 구멍 4곳을 서포트 25 암나사에 볼트 3×6')
BK = 'bucket'
add(S4, 'wheel-guide-30-servo', '버킷 허브 (휠가이드 서보)', (GX + 4, OY, BZ), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=(GX, OY, BZ), xdir=(0, 0, 1), up=(1, 0, 0), exp=(-44, 30, -20), group=BK, h='서보 출력축에 끼움')
fasten_tapping(S4, (GX, OY, BZ), (-1, 0, 0), '버킷 서보 축 고정', group=BK)
for dw in (-10.0, 10.0):
    add_spacer(S4, (GX, OY + dw, BZ), (-1, 0, 0), 7, '버킷 걸이 받침', nut_face=(GX + 2.4, OY + dw, BZ), exp=(-54, 30, -20), group=BK, note='버킷 L자가 서보 몸통을 비켜 가게 띄움')
    fasten_bolt(S4, (HX - 1.6, OY + dw, BZ), (-1, 0, 0), 1.6, '버킷 걸이 체결', nut=False, group=BK)
panel(S4, 'frame-m6-pcb', '버킷 걸이 (중6 PCB)', (HX, OY - 15, BZ), (0, -1, 0), (-1, 0, 0), exp=(-64, 30, -20), group=BK, note='허브에서 아래로 내려와 버킷을 잡음')
BACK_Z = BZ - 9                 # 버킷 뒷벽 바깥 면
for dw in (-30.0, -40.0):
    corner(S4, '버킷 받침', (HX, OY + dw, BACK_Z), (0, 0, 1), (1, 0, 0), [F], [(14.0, 2.4, True)], exp=(-50, 10, -30), group=BK)
add(S4, 'grab', '버킷 (그랩)', (BK_X, OY + FLOOR_W + 17, BACK_Z - 38), (50, 34, 76), GRAY, note='뒷벽 구멍을 받침 2개에 연결',
    origin=(BK_X, OY + FLOOR_W, BACK_Z - 38), xdir=(-1, 0, 0), up=(0, 1, 0), exp=(-30, 0, -60), group=BK, h='뒷벽 구멍을 받침 L자에 볼트 3×6 + 너트')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 운전석 (ㅁ자 프레임 창틀 6장 · 지붕)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
CX, CY = (CAB_L + CAB_R) / 2, DECK_T + 39
def cab_l(name, x, z, out, floor, door, both=True, keep_base=False):
    """운전석 벽 하나의 아래 · 위 L자. out = 벽 바깥 방향, floor = 바닥 볼트 [(거리, 두께, 너트)], door = 아래 문이 겹침"""
    bd = tuple(-v for v in out)
    t = 3.2 if door else 1.6
    corner(S5, f'{name} 아래 받침', (x, DECK_T, z), bd, UP, floor, [(4.0, t, True)] + ([(14.0, t, True)] if both else []), exp=(0, 14, 0), keep_base=keep_base)
    corner(S5, f'{name} 위 받침', (x, CAB_T, z), bd, DN, [N, F], [N] + ([F] if both else []), exp=(0, 50, 0))
SEAM_N, SEAM_F = (4.0, 3.2, True), (14.0, 3.2, True)      # 상판 이음 판까지 같이 조임
for bx in (-35.0, -15.0, -5.0):
    edge = bx != -15.0
    cab_l('운전석 앞', bx, CAB_F, (0, 0, -1), [N, F], True, both=edge)
    cab_l('운전석 뒤', bx, CAB_K, (0, 0, 1), [SEAM_N, F], False, both=edge, keep_base=bx == -35.0)
panel(S5, 'frame-m-pcb', '운전석 앞 창 (ㅁ자 PCB)', (CX, CY, CAB_F), UP, (0, 0, -1), exp=(0, 20, -30), note='앞 창틀')
panel(S5, 'frame-option-pcb', '운전석 앞 아래 막음 (옵션 PCB)', (CX, DECK_T + 9, CAB_F - 1.6), (1, 0, 0), (0, 0, -1), exp=(0, 20, -44), note='창 아래를 막음')
panel(S5, 'frame-m-pcb', '운전석 뒤 창 (ㅁ자 PCB)', (CX, CY, CAB_K), UP, (0, 0, 1), exp=(0, 60, 20), note='뒤 창틀')
for sx, sd, x in ((-1.0, '왼', CAB_L), (1.0, '오른', CAB_R)):
    o = (sx, 0, 0)
    for bz in (-45.0, -35.0, -25.0, 5.0):
        edge = bz != -45.0
        seam = bz == 5.0
        post = sx < 0 and bz == CAB_POST[1]
        cab_l(f'운전석 {sd}', x, bz, o, [SEAM_N, SEAM_F] if seam else [] if post else [N, F], True, both=edge, keep_base=seam and sx < 0)
        if post: fasten_bolt(S5, (CAB_POST[0], DECK_T + 1, bz), UP, 2.6, '운전석 왼 아래 받침 · 상판 기둥 체결', nut=False)
    for cz, tag in ((-50.0, '앞'), (-10.0, '뒤')):
        panel(S5, 'frame-m-pcb', f'운전석 {sd} {tag} 창 (ㅁ자 PCB)', (x, CY, cz), UP, o, exp=(30 * sx, 20, 0), note='옆 창틀')
        panel(S5, 'frame-option-pcb', f'운전석 {sd} {tag} 아래 문 (옵션 PCB)', (x + 1.6 * sx, DECK_T + 9, cz), (0, 0, 1), o, exp=(44 * sx, 20, 0), note='창 아래를 막음')
panel(S5, 'frame-mid-plastic', '운전석 지붕 (중 플라스틱)', (CX, CAB_T, -25.0), (0, 0, 1), UP, exp=(0, 70, 0), note=f'y {CAB_T:.1f}')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 엔진실 · 무게추 (CPU · 블루투스)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
BT_Z, CPU_Z = 26.0, 47.5
add(S6, 'bt-module', '블루투스 (블루투스 모듈)', (0, DECK_T + 4.75, BT_Z), (48, 9.5, 28), BLUE, note='상판 위 · 구멍 (±15, 15)',
    origin=(0, DECK_T, BT_Z), xdir=(1, 0, 0), up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 팔 · 버킷 조작', h='구멍 2곳에 볼트 3×10 + 아래 너트')
for bx in (-15.0, 15.0):
    fasten_bolt(S6, (bx, DECK_T + 2.5, BT_Z - 11), UP, 4.1, '블루투스 체결', bolt_id='bolt-m3x10')
CPU_POSTS = [(-35.0, 25.0), (-35.0, 75.0), (35.0, 75.0)]
for bx, bz in CPU_POSTS:
    add_spacer(S6, (bx, DECK_T, bz), UP, 20, 'CPU 받침', nut_face=(bx, DECK_B, bz), exp=(0, 20, 0))
    fasten_bolt(S6, (bx, DECK_T + 21.6, bz), UP, 1.6, 'CPU 체결', nut=False)
add(S6, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, DECK_T + 26.75, CPU_Z), (81, 13.5, 61), WHITE, note='엔진실 안',
    origin=(2.5, DECK_T + 20, CPU_Z), xdir=(1, 0, 0), up=UP, exp=(0, 40, 0), h='받침 3개 암나사에 볼트 3×6')
EY = DECK_T + 19                # 77.1 벽 가운데
SLAT = 3.2
for sx, sd in SIDES:
    o, inn, fx = (sx, 0, 0), (-sx, 0, 0), ENG_X * sx
    # 옆벽: ㅁ자 프레임 + 가로 살 2개 = 통풍구
    for bz in (35.0, 65.0):
        corner(S6, f'엔진실 {sd} 옆벽 아래 받침', (fx, DECK_T, bz), inn, UP, [N, F], [N], exp=(0, 10, 0))
        corner(S6, f'엔진실 {sd} 옆벽 위 받침', (fx, ENG_T, bz), inn, DN, [N, F], [N], exp=(0, 50, 0))
    panel(S6, 'frame-m-pcb', f'엔진실 {sd} 옆벽 (ㅁ자 PCB)', (fx, EY, 50.0), (0, 0, 1), o, exp=(30 * sx, 0, 0), note='통풍구 틀')
    for dy in (-5.0, 5.0):
        panel(S6, 'frame-s8-pcb', f'엔진실 {sd} 통풍구 살 (소7 78mm PCB)', (fx + 1.6 * sx, EY + dy, 50.0), (0, 0, 1), o, exp=(44 * sx, 0, 0), note='CPU 열이 빠지는 틈')
    # 앞 · 뒤 모서리: 옆벽 · 살 · 앞벽(뒷벽)을 한 번에
    for z, dz, dy, tag in ((ENG_F, -1.0, 5.0, '앞'), (ENG_K, 1.0, -5.0, '뒤')):
        corner(S6, f'엔진실 {sd} {tag} 모서리', (fx, EY + dy, z), (0, 0, -dz), inn, [], [F], exp=(0, 20, 10 * dz))
    # 앞벽
    for y0, tag in ((DECK_T + 9, '아래'), (DECK_T + 29, '위')):
        panel(S6, 'frame-m6-pcb', f'엔진실 앞벽 {sd} {tag} (중6 PCB)', (30.0 * sx, y0, ENG_F), (1, 0, 0), (0, 0, -1), exp=(0, 16, -20), note='운전석과 엔진실을 나눔')
    corner(S6, f'엔진실 앞벽 {sd} 아래 받침', (45.0 * sx, DECK_T, ENG_F), (0, 0, 1), UP, [N, F], [N], exp=(0, 10, 0))
    corner(S6, f'엔진실 앞벽 {sd} 위 받침', (35.0 * sx, ENG_T, ENG_F), (0, 0, 1), DN, [N, F], [N], exp=(0, 50, 0))
    corner(S6, f'엔진실 뒷벽 {sd} 위 받침', (45.0 * sx, ENG_T, ENG_K), (0, 0, -1), DN, [N, F], [N], exp=(0, 50, 0))
    corner(S6, f'엔진실 뒷벽 {sd} 가운데 받침', (15.0 * sx, ENG_T, ENG_K), (0, 0, -1), DN, [N, F], [N], exp=(0, 50, 0))
panel(S6, 'frame-main-plastic', '엔진실 지붕 (메인 플라스틱 8×12)', (0, ENG_T, 50.0), (1, 0, 0), UP, exp=(0, 60, 0), note=f'y {ENG_T:.1f} · z [10, 90]')
HOOD = [(bx, bz) for bx in (-25.0, 25.0) for bz in (35.0, 65.0)]
for bx, bz in HOOD:
    add_spacer(S6, (bx, ENG_T + 1.6, bz), UP, 7, '엔진 덮개 받침', nut_face=(bx, ENG_T, bz), exp=(0, 72, 0))
    fasten_bolt(S6, (bx, ENG_T + 10.2, bz), UP, 1.6, '엔진 덮개 체결', nut=False)
panel(S6, 'frame-half-pcb', '엔진 덮개 (반판 PCB 6×8)', (0, ENG_T + 8.6, 50.0), (0, 0, 1), UP, exp=(0, 84, 0), note='지붕 위 한 단')
# 무게추: 팔 무게와 맞서는 판 묶음
CW = [(bx, EY + dy) for bx in (-35.0, 35.0) for dy in (-15.0, 15.0)]
W1, W2 = ENG_K + 1.6 + 10, ENG_K + 1.6 + 10 + 11.6
panel(S6, 'frame-5x13-pcb', '엔진실 뒷벽 = 무게추 1 (5×13 PCB)', (0, EY, ENG_K), (1, 0, 0), (0, 0, 1), exp=(0, 0, 30), note='팔 무게와 맞서는 무게추')
panel(S6, 'frame-5x13-pcb', '무게추 2 (5×13 PCB)', (0, EY, W1), (1, 0, 0), (0, 0, 1), exp=(0, 0, 50), note='팔 무게와 맞서는 무게추')
for y0, tag in ((EY - 10, '아래'), (EY + 10, '위')):
    panel(S6, 'frame-mid-pcb', f'무게추 3 {tag} (중프레임 PCB)', (0, y0, W2), (1, 0, 0), (0, 0, 1), exp=(0, 0, 70), note='뒤로 갈수록 좁아지는 꼬리')
for bx, by in CW:
    add_spacer(S6, (bx, by, ENG_K + 1.6), (0, 0, 1), 10, '무게추 받침 1', nut_face=(bx, by, ENG_K), exp=(0, 0, 40))
    add_spacer(S6, (bx, by, W1 + 1.6), (0, 0, 1), 10, '무게추 받침 2', exp=(0, 0, 60), note='수나사가 무게추 2를 지나 앞 서포트 암나사로')
    fasten_bolt(S6, (bx, by, W2 + 1.6), (0, 0, 1), 1.6, '무게추 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 궤도 덮개 (앞 = 서포트 위, 뒤 = 엔진실 옆벽에 L자)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
for sx, sd in SIDES:
    for bz in (-75.0, -25.0, -15.0):
        add_spacer(S7, (55.0 * sx, DECK_T, bz), UP, 25, f'궤도 덮개 {sd} 기둥', nut_face=(55.0 * sx, DECK_B, bz), exp=(10 * sx, 14, 0))
        fasten_bolt(S7, (55.0 * sx, FEN_B + 1.6, bz), UP, 1.6, f'궤도 덮개 {sd} 체결', nut=False)
    panel(S7, 'frame-mid-plastic', f'궤도 덮개 {sd} 앞 (중 플라스틱)', (70.0 * sx, FEN_B, -45.0), (0, 0, 1), UP, exp=(24 * sx, 24, 0), note='궤도에 손 · 흙이 끼지 않게 덮음')
    fx, fy = (ENG_X + SLAT) * sx, DECK_T + 28
    for bz, corner_y in ((ENG_F + 4, EY + 5), (ENG_K - 4, EY - 5)):     # 발판 받침 · 통풍구 살 · 옆벽 (모서리 L자까지)을 한 볼트로
        corner(S7, f'궤도 덮개 {sd} 뒤 받침', (fx, fy, bz), (sx, 0, 0), DN, [F], [], exp=(24 * sx, 8, 0))
        for by in (EY - 5, EY + 5):
            fasten_bolt(S7, (fx + 1.0 * sx, by, bz), (sx, 0, 0), SLAT + (2 if by == corner_y else 1), f'궤도 덮개 {sd} 뒤 받침 벽 체결')
    panel(S7, 'frame-mid-pcb', f'궤도 덮개 {sd} 뒤 발판 (중프레임 PCB)', (fx + 9 * sx, fy, 50.0), (0, 0, 1), UP, exp=(30 * sx, 24, 0), note='통풍구 살에 단 발판')
# 팔 서보 덮개: 오른쪽 궤도 덮개 위에 세워 서보를 옆 · 위 · 앞에서 감쌈
FEN_T = FEN_B + 1.6             # 84.7
HS_X, HS_Z, HS_T = 69.4, -40.0, FEN_T + 38      # 옆판 안쪽 면 · 가운데 · 지붕 아랫면 122.7
for bz in (-65.0, -15.0):
    corner(S7, '서보 덮개 아래 받침', (HS_X + 1.6, FEN_T, bz), (1, 0, 0), UP, [N, F], [N], exp=(20, 40, 0))
for bz in (-55.0, -15.0):
    corner(S7, '서보 덮개 위 받침', (HS_X, HS_T, bz), (-1, 0, 0), DN, [N, F], [N], exp=(20, 60, 0))
panel(S7, 'frame-m-pcb', '서보 덮개 옆 (ㅁ자 PCB)', (HS_X, FEN_T + 19, HS_Z), (0, 0, 1), (1, 0, 0), exp=(50, 40, 0), note='팔 서보를 옆에서 감쌈')
panel(S7, 'frame-s8-pcb', '서보 덮개 통풍구 살 (소7 78mm PCB)', (HS_X + 1.6, FEN_T + 24, HS_Z), (0, 0, 1), (1, 0, 0), exp=(64, 40, 0), note='서보 열이 빠지는 틈')
for bz in (-75.0, -5.0):
    fasten_bolt(S7, (HS_X + 3.2, FEN_T + 24, bz), (1, 0, 0), 3.2, '서보 덮개 통풍구 살 체결')
panel(S7, 'frame-mid-pcb', '서보 덮개 지붕 (중프레임 PCB)', (HS_X - 9, HS_T, HS_Z), (0, 0, 1), UP, exp=(20, 80, 0), note='팔이 지나는 자리(x 35 안쪽)는 비움')
panel(S7, 'frame-option-pcb', '서보 덮개 앞 (옵션 PCB)', (HS_X - 9, FEN_T + 19, HS_Z - 39), UP, (0, 0, -1), exp=(20, 40, -30), note='앞에서 튀는 흙을 막음')
corner(S7, '서보 덮개 앞 위 받침', (HS_X - 14, HS_T, HS_Z - 39), (0, 0, 1), DN, [N, F], [N, F], exp=(10, 60, -10))
corner(S7, '서보 덮개 앞 아래 받침', (HS_X - 4.4, FEN_T, HS_Z - 39), (0, 0, 1), UP, [N, F], [N, F], exp=(10, 36, -10))

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심 · 넘어짐 여유 · 지레 실험
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 2 and bom['servo-digital'] == 2 and bom['caterpillar-link'] == 88, '모터 · CPU · 궤도 수량'

MASS = {
    'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-half-pcb': 18, 'frame-5x13-pcb': 14, 'frame-m-pcb': 7, 'frame-mid-plastic': 6, 'frame-mid-pcb': 5, 'frame-m6-pcb': 3.3,
    'frame-m16-pcb': 10, 'frame-s8-pcb': 2, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'axle-guide': 5, 'shaft-75': 4.5,
    'battery-case-4aa': 125, 'dc-motor-130-rs': 42, 'servo-digital': 44, 'cpu-board-8m': 35, 'bt-module': 10, 'motor-frame-3x3': 4.5,
    'caterpillar-link': 1.5, 'caterpillar-rubber': 0.6, 'caterpillar-sprocket': 12, 'caterpillar-wheel-guide': 6, 'grab': 25,   # 그랩은 실물 확인 전이라 넉넉히
    'wheel-guide-30-servo': 2.5, 'bolt-m3x6': 0.6, 'bolt-m3x10': 0.8, 'bolt-m26x10': 0.7, 'nut-m3': 0.4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
SERVO_T = 4.0 * 10 * 1000      # 서보 최대 힘 4 kg·cm = 40000 g·mm (1단계와 같은 셈법)
LOAD_V = 45.0                  # 짐 자리: 버킷 축에서 앞으로 45 mm
def arm_pt(s, t, th, exp):
    s -= EXP_SHIFT if exp else 0.0
    return (OY + s * math.sin(th) + t * math.cos(th), OZ - (s * math.cos(th) - t * math.sin(th)))
def moved(p, th, rel, exp):
    """조립 자세의 부품 가운데 점 → 팔 θ, 버킷 (팔 기준) rel 자세 (라디안)"""
    x, y, z = p['c']; g = p.get('group')
    if g == 'armhub': return (x,) + arm_pt(OZ - z, y - OY, th, False)
    if g == 'arm': return (x,) + arm_pt(OZ - z, y - OY, th, exp)
    if g == 'bucket': return bucket_pt(x, BZ - z, y - OY, th, rel, exp)
    return (x, y, z)
def bucket_pt(x, v, w, th, rel, exp):
    s, t = v * math.cos(rel) - w * math.sin(rel), v * math.sin(rel) + w * math.cos(rel)
    return (x,) + arm_pt(ARM_L + s, t, th, exp)
TOTAL_G = sum(part_mass(p) for p in P)
ARM_G = sum(part_mass(p) for p in P if p.get('group') in ('armhub', 'arm', 'bucket'))
def pose(deg, beta, exp, load=0.0):
    """무게중심 · 앞뒤 버팀 · 팔 서보 힘 (g·mm). 버킷은 절대각 beta (한계 안으로)"""
    rel = max(min_rel(deg), min(REL_MAX, beta - deg)); th, r = deg * DEG, rel * DEG
    items = [(moved(p, th, r, exp), part_mass(p), p.get('group') in ('armhub', 'arm', 'bucket')) for p in P]
    if load: items.append((bucket_pt(BK_X, LOAD_V, FLOOR_W + 12, th, r, exp), load, True))
    M = sum(m for _, m, _ in items)
    c = tuple(sum(q[i] * m for q, m, _ in items) / M for i in range(3))
    tq = sum((OZ - q[2]) * m for q, m, mv in items if mv)
    return dict(deg=deg, rel=rel, exp=exp, load=load, cg=c, front=M * (c[2] - ZF) / SERVO_T, rear=M * (ZR - c[2]) / SERVO_T, torque=tq)
TIP = [pose(d, 0.0, e, w) for e, ds in ((False, (ARM_MIN, 0.0, 45.0)), (True, (ARM_EXP_MIN, 0.0, 45.0))) for d in ds for w in (0.0, 100.0)]
MIN_FRONT, MIN_REAR = min(t['front'] for t in TIP), min(t['rear'] for t in TIP)
CG_X, CG_Y, CG_Z = pose(0.0, 0.0, False)['cg']
def lever(exp):
    L = ARM_L - (EXP_SHIFT if exp else 0.0); own = pose(0.0, 0.0, exp)['torque']
    return dict(L=L, own=own / 10, limit=(SERVO_T - own) / (L + LOAD_V), advise=(0.6 * SERVO_T - own) / (L + LOAD_V))
LEVER = [lever(False), lever(True)]
ARM_OK = LEVER[0]['advise'] > 0

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 차체 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 중프레임 이음 · 배터리)', S1)),
    ('02', ('무한궤도 (DC 130 × 2 · 마디 44 × 2)', S2)),
    ('03', ('상판 (기둥 8 · 메인 플라스틱 2장 · 앞뒤 막음판)', S3)),
    ('04', ('팔 · 버킷 (서보 2 · 중16 팔 · 그랩)', S4)),
    ('05', ('운전석 (ㅁ자 창틀 6장 · 지붕)', S5)),
    ('06', ('엔진실 · 무게추 (CPU · 블루투스)', S6)),
    ('07', ('궤도 덮개 (앞 · 뒤)', S7)),
    ('08', ('팔 움직임 범위 · 지레 실험 · 무게중심', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 구동 모터 (DC 130rpm)', 'dc-motor-130-rs', '왼쪽 캐터필러'),
    ('M2', '오른쪽 구동 모터 (DC 130rpm)', 'dc-motor-130-rs', '오른쪽 캐터필러'),
    ('OUT1', '팔 서보 (Digital)', 'servo-digital', f'{ARM_MIN:+.0f}° (내림) ~ {ARM_MAX:+.0f}° (올림), 조립 자세 0° · 짧은 팔 실험은 {ARM_EXP_MIN:+.0f}°부터'),
    ('OUT2', '버킷 서보 (Digital)', 'servo-digital', f'팔 기준 {MIN_REL[-1][1]:+.0f}° (쏟기) ~ {REL_MAX:+.0f}° (담기), 조립 자세 0° · 팔이 낮으면 한계가 줄어듦'),
    ('UART', '블루투스 모듈', 'bt-module', '엔진실 상판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 1 (6V)', 'battery-case-4aa', '차체 한가운데 (전압 스위치 6V)'),
]

CHANGES = [
    ('버킷 걸이', '이전: 허브에 바로 붙임, 휠가이드 면 x -26.6', '이번: 허브에서 서포트 7로 띄움, 휠가이드 면 x -29. 바로 붙이면 버킷을 젖힐 때 받침 L자가 버킷 서보 몸통과 부딪힘'),
    ('버킷 높이', '이전: 바닥이 서보 축 아래 47 mm', '이번: 57 mm (그랩 뒷벽 구멍 한 줄 위에 체결). 47이면 버킷을 25° 넘게 말아 올릴 때 서보 귀와 부딪힘'),
    ('버킷 각도', '이전: 팔 기준 -60° ~ +90°', '이번: -75° ~ +90°. 그랩 앞 끝이 위로 굽어서 -60°로는 짐이 턱에 걸려 안 쏟아짐'),
    ('팔 최저 각도', '이전: -25°', '이번: -22°. 버킷이 10 mm 내려와서 이 각도에서 바닥이 땅에 닿기 직전'),
    ('짧은 팔 실험', '이전: 세 칸(95 mm), 팔 -10°부터', '이번: 두 칸(105 mm), 팔 -5°부터. 세 칸이면 팔 뒤 끝이 엔진실 벽 · 지붕과 부딪힘'),
    ('팔 보강', '이전: 옵션 플라스틱 2장', '이번: 바깥은 중 플라스틱(90 × 40), 안쪽은 옵션 플라스틱. 두 겹 팔'),
    ('운전석', '이전: x -49 ~ -11, 오른쪽은 반판', '이번: 10 mm 안쪽(x -39 ~ -1), 네 면 모두 ㅁ자 창틀. 왼쪽 궤도 덮개 기둥 자리를 만듦'),
    ('엔진실 지붕', '이전: 서포트 기둥 4개 이상, y 98', '이번: 기둥 없이 네 벽이 받침, y 96.1. 벽 구멍 줄과 L자 구멍을 맞춤'),
    ('무게추', '이전: 5×13 PCB 4장', '이번: 5×13 PCB 2장 + 중프레임 2장, 뒤로 갈수록 좁아짐'),
    ('궤도 덮개', '이전: 5×13 PCB 한 장으로 앞뒤를 덮음', '이번: 앞은 중 플라스틱 + 기둥 3개, 뒤는 엔진실 옆벽에 단 발판. 한 장이면 엔진실 벽과 겹침'),
    ('팔 서보 덮개', '이전: 없음 (서보가 드러남)', '이번: 오른쪽 궤도 덮개 위에 옆 · 위 · 앞을 감싸는 덮개'),
    ('차체 뒤', '이전: 5×13 PCB', '이번: 중프레임 PCB 2장. 5×13는 모터 귀와 1 mm 겹침'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'servo-digital', 'cpu-board-8m', 'bt-module', 'caterpillar-link', 'caterpillar-rubber', 'caterpillar-sprocket', 'caterpillar-wheel-guide')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))
SPEED = 130 / 60 * math.pi * 0.071

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.1 · 2.5 모터 · 궤도', 'DC 130 × 2 (M1 왼쪽 · M2 오른쪽) 뒤 구동, 앞은 궤도 종동륜 · 서보 × 2 (OUT1 팔 · OUT2 버킷)', True),
    ('7.1 센서', '0개 (블루투스는 조종용)', True),
    ('10.7 움직임', f'팔 {ARM_MIN:+.0f}° ~ {ARM_MAX:+.0f}° × 버킷 한계 표 · 짧은 팔 {ARM_EXP_MIN:+.0f}° ~ {ARM_MAX:+.0f}°: check-overlap --sweep', True),
    ('넘어짐 여유', f'앞 최소 {MIN_FRONT:.2f} · 뒤 최소 {MIN_REAR:.2f} (짐 100 g까지, 기준 1.2)', min(MIN_FRONT, MIN_REAR) >= 1.2),
    ('팔 서보 힘', f'팔 자체 {LEVER[0]["own"]:.0f} g·cm (서보 4000) · 권장 짐 긴 팔 {LEVER[0]["advise"]:.0f} g, 짧은 팔 {LEVER[1]["advise"]:.0f} g', ARM_OK),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'굴착기 로봇 · 뼈대 부품 {frame_count} (전자 · 궤도 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개 · 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'지레: 긴 팔 {LEVER[0]["L"]:.0f} mm 권장 짐 {LEVER[0]["advise"]:.0f} g · 짧은 팔 {LEVER[1]["L"]:.0f} mm 권장 짐 {LEVER[1]["advise"]:.0f} g',
    f'넘어짐 여유: 앞 {MIN_FRONT:.2f} 이상 · 뒤 {MIN_REAR:.2f} 이상 · 속도 약 {SPEED:.2f} m/s',
]
def pose_name(t): return f'{"짧은 팔" if t["exp"] else "긴 팔"} {t["deg"]:.0f}° · 짐 {t["load"]:.0f} g'

def make_motion():
    W, H = 1260, 1060
    sv = Svg(W, H)
    title_block(sv, '08', '팔 움직임 범위 · 지레 실험 · 무게중심', f'받침점 (y {OY:.1f}, z {OZ:+.0f}) · 팔 {ARM_MIN:+.0f}° ~ {ARM_MAX:+.0f}°')
    S, ox, oy = 1.65, 760, 590
    X = lambda z: ox + z * S
    Y = lambda y: oy - y * S
    sv.text(60, 96, '① 오른쪽에서 본 모습 (왼쪽 = 앞) · 회색 = 몸통, 색 = 팔과 버킷 자세', 12, '#1d2230', 700)
    sv.add(f'<line x1="{X(-300):.0f}" y1="{Y(0):.0f}" x2="{X(200):.0f}" y2="{Y(0):.0f}" stroke="#1d2230" stroke-width="1.2"/>')
    for p in P:
        if p.get('group') in ('armhub', 'arm', 'bucket') or p.get('fastener'): continue
        c, s = p['c'], p['s']
        sv.add(f'<rect x="{X(c[2]-s[2]/2):.1f}" y="{Y(c[1]+s[1]/2):.1f}" width="{s[2]*S:.1f}" height="{s[1]*S:.1f}" fill="#d5dae2" fill-opacity="0.35" stroke="#9aa3b0" stroke-width="0.4"/>')
    grab = [(9, FLOOR_W + 34), (9, FLOOR_W), (49, FLOOR_W)] + [(49 + 36 * math.sin(k / 8 * math.pi / 2), FLOOR_W + 34 * (1 - math.cos(k / 8 * math.pi / 2))) for k in range(1, 9)]
    for deg, beta, name, col in ((-22, -2, '퍼 담기', '#2fae67'), (45, 60, '담아 올리기', '#c8202b'), (0, -75, '쏟기', '#f08a24')):
        th, r = deg * DEG, (beta - deg) * DEG
        a, b = arm_pt(0, 0, th, False), arm_pt(ARM_L, 0, th, False)
        sv.add(f'<line x1="{X(a[1]):.1f}" y1="{Y(a[0]):.1f}" x2="{X(b[1]):.1f}" y2="{Y(b[0]):.1f}" stroke="{col}" stroke-width="10" stroke-linecap="round" stroke-opacity="0.75"/>')
        pts = [bucket_pt(0, v, w, th, r, False)[1:] for v, w in grab]
        sv.add('<path d="M ' + ' L '.join(f'{X(z):.1f} {Y(y):.1f}' for y, z in pts) + f'" fill="{col}" fill-opacity="0.18" stroke="{col}" stroke-width="3"/>')
        ty, tz = b if name == '쏟기' else pts[-1]      # 쏟기는 버킷이 겹치므로 팔 끝에 이름표
        sv.text(X(tz) - 8, Y(ty) - 8, f'{name} (팔 {deg}° · 버킷 {beta}°)', 11, col, 700, 'end')
    sv.add(f'<circle cx="{X(CG_Z):.1f}" cy="{Y(CG_Y):.1f}" r="5" fill="#1d2230"/>')
    sv.text(X(CG_Z) + 9, Y(CG_Y) + 4, '무게중심', 10, '#1d2230')
    y = 630
    sv.text(60, y, '② 팔이 낮을 때 버킷 각도(팔 기준)의 최소 한계 · 사이는 직선으로 이음', 12, '#1d2230', 700); y += 20
    sv.text(70, y, '   '.join(f'팔 {a}°: {b}°' for a, b in MIN_REL), 10.5); y += 26
    sv.text(60, y, '③ 지레 실험: 팔을 휠가이드에 두 칸 옮겨 꽂으면 (서보 4 kg·cm, 짐은 버킷 가운데, 마찰 제외)', 12, '#1d2230', 700); y += 18
    for t in LEVER:
        sv.text(70, y, f'팔 {t["L"]:.0f} mm: 팔 자체에 {t["own"]:.0f} g·cm · 버틸 수 있는 짐 {t["limit"]:.0f} g · 권장 짐(힘 60%) {t["advise"]:.0f} g', 10.5); y += 18
    y += 10
    sv.text(60, y, '④ 넘어짐 여유 = 무게 × (무게중심 ↔ 접지 끝 z ±60) ÷ 서보 최대 힘 · 1보다 크면 안 넘어짐 (버킷 바닥 수평)', 12, '#1d2230', 700); y += 12
    sv.add(f'<rect x="60" y="{y}" width="1140" height="20" fill="#1d2230"/>')
    xs = [70, 420, 700, 860]
    for x, t in zip(xs, ['자세', '무게중심 (y, z)', '앞', '뒤']): sv.text(x, y + 14, t, 10, '#fff', 700)
    y += 20
    for i, t in enumerate(TIP):
        if i % 2 == 0: sv.add(f'<rect x="60" y="{y}" width="1140" height="20" fill="#eef2f7"/>')
        for x, v in zip(xs, (pose_name(t), f'({t["cg"][1]:.1f}, {t["cg"][2]:+.1f})', f'{t["front"]:.2f}', f'{t["rear"]:.2f}')): sv.text(x, y + 14, v, 10)
        y += 20
    return sv.out()

def make_wiring():
    W, H = 1260, 960
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 2 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/excavator/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/excavator_blueprint.py` · 검사: `node tools/check-rules.mjs excavator` · `node tools/check-overlap.mjs excavator --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('받침점 자리, 긴 팔 길이(125 mm)와 구멍은 바꾸지 않았습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (팔 수평) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 구동 | DC 130rpm × 2 + 캐터필러 · 약 {SPEED:.2f} m/s |')
    a(f'| 팔 (OUT1) | {ARM_MIN:+.0f}° ~ {ARM_MAX:+.0f}° · 움직이는 무게 {ARM_G:.0f} g |')
    a(f'| 버킷 (OUT2) | 팔 기준 최대 {REL_MAX:+.0f}°, 최소는 3장 표 |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 · 궤도 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 움직임 한계 · 지레 실험 · 넘어짐 여유'); a('')
    a('팔이 낮으면 버킷이 땅에, 짧은 팔을 내리면 차체 앞에 닿으므로 버킷 각도(팔 기준)의 최소를 함께 지킵니다. 사이는 직선으로 잇습니다.'); a('')
    a('| 팔 | ' + ' | '.join(f'{t}°' for t, _ in MIN_REL) + ' |'); a('|---' * (len(MIN_REL) + 1) + '|')
    a('| 버킷 최소 | ' + ' | '.join(f'{r}°' for _, r in MIN_REL) + ' |'); a('')
    a('| 팔 길이 | 팔 자체에 드는 힘 | 버틸 수 있는 짐 | 권장 짐 (힘 60%) |'); a('|---|---|---|---|')
    for t in LEVER: a(f'| {t["L"]:.0f} mm | {t["own"]:.0f} g·cm | {t["limit"]:.0f} g | {t["advise"]:.0f} g |')
    a(''); a('서보 최대 힘 4 kg·cm, 팔 수평, 짐은 버킷 축에서 45 mm 앞, 마찰 제외. 그랩은 25 g으로 넉넉히 잡았고 실물에서 재어 봐야 합니다.'); a('')
    a('넘어짐 여유 = 로봇 무게 × (무게중심 ↔ 접지 끝 z ±60) ÷ 서보 최대 힘.'); a('')
    a('| 자세 | 무게중심 (y, z) | 앞 | 뒤 |'); a('|---|---|---|---|')
    for t in TIP: a(f'| {pose_name(t)} | ({t["cg"][1]:.1f}, {t["cg"][2]:+.1f}) | {t["front"]:.2f} | {t["rear"]:.2f} |')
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
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'tp'):
        if p.get(k) is not None: d[k] = p[k]
    asm.append(d)

meta = {
    'version': 1,
    'x': TRACK_X, 'yc': YC, 'zf': ZF, 'zr': ZR, 'r': R_PATH, 'n': len(LINKS),
    'arm': {'pivot': [OX, OY, OZ], 'restDeg': ARM_REST, 'minDeg': ARM_MIN, 'maxDeg': ARM_MAX, 'expMinDeg': ARM_EXP_MIN, 'expShift': EXP_SHIFT},
    'bucket': {'s': ARM_L, 'restDeg': 0, 'maxRel': REL_MAX, 'minRel': [list(t) for t in MIN_REL]},
    'lever': [{k: round(v, 1) for k, v in t.items()} for t in LEVER],
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)],
    'tipMin': {'front': round(MIN_FRONT, 2), 'rear': round(MIN_REAR, 2)},
    'allowedPairs': [
        ['dc-motor-130-rs', 'caterpillar-wheel-guide'], ['caterpillar-wheel-guide', 'caterpillar-sprocket'], ['caterpillar-sprocket', 'caterpillar-link'],
        ['caterpillar-link', 'caterpillar-rubber'], ['axle-guide', 'shaft-75'], ['shaft-75', 'caterpillar-wheel-guide'], ['shaft-75', 'caterpillar-sprocket'],
        ['servo-digital', 'wheel-guide-30-servo'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'excavator'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'excavator', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 굴착기 로봇 조립 데이터 — tools/excavator_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'굴착기 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · 팔 {ARM_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 여유 앞 {MIN_FRONT:.2f} 뒤 {MIN_REAR:.2f}')
for t in LEVER: print(f'  팔 {t["L"]:.0f} mm · 자체 {t["own"]:.0f} g·cm · 한계 {t["limit"]:.0f} g · 권장 {t["advise"]:.0f} g')
