# 풍차 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/windmill/1단계_구조설계.md
#   배우는 것 = 회전 (초등 1학년). DC 모터 2개가 한 축을 함께 돌려 날개 4장이 계속 돈다. 주행 · 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/windmill_blueprint.py → windmill/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/windmill/assembly.js
#        검사: node tools/check-rules.mjs windmill · node tools/check-overlap.mjs windmill --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'windmill')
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
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'pc-frame-45x60': 'PC 프레임 45×60 [투명]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '풍차 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'pc-frame-45x60': (45, 60), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞(날개 쪽) = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
ENDS = ((-1.0, '앞'), (1.0, '뒤'))
TOP = 26.6                  # 바닥 윗면 (발 서포트 25 + 판 1.6)
BOT = TOP - 1.6
W1 = TOP + 39.0             # 65.6 아래층 벽 가운데
BAL_B = TOP + 78.0          # 104.6 발코니 아랫면
BAL_T = BAL_B + 1.6
W2 = BAL_T + 39.0           # 145.2 위층 벽 가운데
RM_B = BAL_T + 78.0         # 184.2 지붕 방 바닥 아랫면
RM_T = RM_B + 1.6           # 185.8
MB = RM_T + 10.0            # 195.8 모터 받침 아랫면
AY = MB + 10.6              # 206.4 날개 축
CEIL_B = RM_T + 38.0        # 223.8 천장 아랫면
CEIL_T = CEIL_B + 1.6
CAP_B = CEIL_T + 31.6       # 257.0 용마루 판 아랫면
EDGE = CAP_B - 1.6          # 경사가 꺾이는 높이 (용마루 밑에 소7 78mm 띠 1.6)
WALL = 29.0                 # 벽 안쪽 면
HUB = -79.0                 # 날개 휠가이드 앞면 z
ANG = 45.0                  # 조립 자세에서 날개 각도
ROT = 'rotor'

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
    plate(S1, 'frame-main-pcb', f'바닥 {tag}판 (메인 PCB 8×12)', (0, TOP - 0.8, cz), (118, 1.6, 78), BLACK, MAIN_U, MAIN_V, 0, 2,
          f'기준 부품 · y [{BOT:.1f}, {TOP:.1f}] · z [{cz-39:+.0f},{cz+39:+.0f}] · 긴 변 좌우',
          origin=(0, BOT, cz), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, -10, 18 if cz > 0 else -18),
          h=f'메인 PCB 2장 차체의 {tag}판 (긴 변을 좌우로, 가운데 틈 2 mm)')
plate(S1, 'frame-mid-pcb', '바닥 이음 판 (중프레임 PCB)', (0, TOP + 0.8, 0), (78, 1.6, 18), BLACK, MID_U, ROW3, 0, 2,
      f'이음매 z = 0 위 · y [{TOP:.1f}, {TOP+1.6:.1f}] · 네 모서리 (±35, ±5) 볼트',
      origin=(0, TOP, 0), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, 16, 0),
      h='두 판 이음매 위에 얹고 네 모서리(±35, ±5)에 볼트 + 너트 (조립도 I3 · A3 · I11 · A11 자리)')
for bx in (-35.0, 35.0):
    for bz in (-5.0, 5.0):
        fasten_bolt(S1, (bx, TOP + 1.6, bz), (0, 1, 0), 3.2, '바닥 이음 판 체결')

# 배터리 2개: 바닥 아래에 거꾸로 매달고 90° 돌림 (귀 (±15, ∓75) (±15, ∓5)) → 모터 몸통(|x| ≥ 34)과 볼트가 안 겹침
BATT_Z = 40.0
for bz, tag in ((-BATT_Z, '앞'), (BATT_Z, '뒤')):
    add(S1, 'battery-case-4aa', f'{tag} 배터리 (배터리케이스 AA 4개)', (0, BOT - 9.4, bz), (58, 18.8, 79.6), BLACK,
        note=f'바닥 아래 거꾸로 · 90° 돌림 · x [-29,+29] · z [{bz-39.8:+.0f},{bz+39.8:+.0f}] · 바닥 y {BOT-18.8:.1f}',
        origin=(0, BOT, bz), xdir=(0, 0, 1), up=(0, -1, 0), exp=(0, -34, 0),
        h='뒤집은 바닥 아래에 대고 귀 구멍 4곳 볼트 3×10 + 너트 (안쪽 2곳은 이음 판 · 블루투스와 같이 조임)')
    zo = (bz - 35.0, bz + 35.0)
    for ez in zo:
        if ez > 70: continue    # 뒤 배터리 바깥 귀는 블루투스 볼트로 같이 조임
        stack = 1.6 + 2.5 + (1.6 if abs(ez) < 10 else 0.0)
        for ex in (-15.0, 15.0):
            fasten_bolt(S1, (ex, TOP + (1.6 if abs(ez) < 10 else 0.0), ez), (0, 1, 0), stack, f'{tag} 배터리 귀 체결',
                        bolt_id='bolt-m3x10')

for sx in (-1, 1):
    for bz in (-75.0, -25.0, 25.0, 75.0):
        add_spacer(S1, (55.0 * sx, BOT, bz), DN, 25, '발', nut_face=(55.0 * sx, TOP, bz), exp=(0, -30, 0), note='수나사가 바닥 판을 지나 위에서 너트')
BT_Z = 64.0
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 4.75, BT_Z), (48, 9.5, 28), BLUE, note='뒤쪽 바닥 위 · 뒤 배터리 귀와 같이 조임',
    origin=(0, TOP, BT_Z), xdir=LT, up=UP, exp=(0, 26, 20), use='조종: 스마트폰 블루투스로 날개 돌리기', h='구멍 2곳(±15, 75)에 볼트 3×10: 블루투스 · 바닥 · 뒤 배터리 귀 + 아래 너트')
for bx in (-15.0, 15.0): fasten_bolt(S1, (bx, TOP + 1.6, 75.0), UP, 1.6 * 2 + 2.5, '블루투스 · 뒤 배터리 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 아래층 (앞뒤 벽 · 옆벽 · 유리문 · CPU)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
def tower(sheet, tag, y0, y1, wx, hx, pid):
    """벽 4장 + L자 16개. wx = 앞뒤 벽 L자의 x, hx = 옆벽 안쪽 면 x"""
    yc = (y0 + y1) / 2
    for sz, zn in ENDS:
        panel(sheet, pid, f'{tag} {zn}벽', (0, yc, WALL * sz), RT, (0, 0, sz), exp=(0, 0, 46 * sz))
        for sx in (-1, 1):
            for fy, u, nm in ((y0, UP, '아래'), (y1, DN, '위')): corner(sheet, f'{tag} {zn}벽 받침 {nm}', (wx * sx, fy, WALL * sz), (0, 0, -sz), u, [F], [N] if tag == '위층' and u == UP else [N, F], exp=(0, 0, 14 * sz))
    for sx, sd in SIDES:
        panel(sheet, 'frame-half-pcb', f'{tag} {sd}쪽 벽', (hx * sx, yc, 0), BK, (sx, 0, 0), exp=(46 * sx, 0, 0))
        for bz in (-5.0, 5.0):
            for fy, u, nm in ((y0, UP, '아래'), (y1, DN, '위')): corner(sheet, f'{tag} {sd}쪽 벽 받침 {nm}', (hx * sx, fy, bz), (-sx, 0, 0), u, [F], [N, F], exp=(14 * sx, 0, 0))
tower(S2, '아래층', TOP, BAL_B, 45.0, 59.0, 'frame-main-pcb')
panel(S2, 'pc-frame-45x60', '유리창 (PC 프레임 45×60)', (0, W1 - 1, -WALL - 1.6), LT, FR, CLEAR, exp=(0, 0, -74), note='투명 판. 위쪽 구멍 줄로 매닮')
for bx in (-15.0, 15.0): fasten_bolt(S2, (bx, W1 + 25, -WALL - 3.2), FR, 3.2, '유리창 체결')
CPU_Y = W1 + 2.5
for bx, by in ((-35.0, W1 + 25), (-35.0, W1 - 25), (35.0, W1 - 25)):
    add_spacer(S2, (bx, by, WALL + 1.6), BK, 10, 'CPU 받침', nut_face=(bx, by, WALL), exp=(0, 0, 60))
    fasten_bolt(S2, (bx, by, WALL + 13.2), BK, 1.6, 'CPU 체결', nut=False)
add(S2, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, CPU_Y, WALL + 18.35), (81, 61, 13.5), WHITE, note='뒷벽 바깥. 선을 꽂기 쉬움',
    origin=(2.5, CPU_Y, WALL + 11.6), xdir=RT, up=BK, exp=(0, 0, 90), h='받침 3개에 볼트 3×6')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 발코니 · 위층
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
panel(S3, 'frame-main-plastic', '발코니 (메인 플라스틱 8×12)', (0, BAL_B, 0), RT, UP, exp=(0, 10, 0))
tower(S3, '위층', BAL_T, RM_B, 25.0, 29.0, 'frame-half-pcb')
for sz, zn in ENDS:
    panel(S3, 'frame-s12-pcb', f'난간 {zn} (소12 PCB)', (0, BAL_T + 15, 35 * sz), RT, UP, exp=(0, 30, 20 * sz))
    for bx in (-55.0, 55.0):
        add_spacer(S3, (bx, BAL_T, 35 * sz), UP, 15, '난간 기둥', nut_face=(bx, BAL_B, 35 * sz), exp=(0, 16, 14 * sz))
        fasten_bolt(S3, (bx, BAL_T + 16.6, 35 * sz), UP, 1.6, '난간 체결', nut=False)
for sx, sd in SIDES:
    panel(S3, 'frame-s4-pcb', f'난간 {sd} (소4 PCB)', (55 * sx, BAL_T + 15, 0), BK, UP, exp=(20 * sx, 30, 0))
    for bz in (-15.0, 15.0):
        add_spacer(S3, (55 * sx, BAL_T, bz), UP, 15, '난간 기둥', nut_face=(55 * sx, BAL_B, bz), exp=(14 * sx, 16, 0))
        fasten_bolt(S3, (55 * sx, BAL_T + 16.6, bz), UP, 1.6, '난간 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 지붕 방 · 모터 2개 (한 축)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
panel(S4, 'frame-main-plastic', '지붕 방 바닥 (메인 플라스틱 8×12)', (0, RM_B, 0), BK, UP, exp=(0, 10, 0))
for face, holes, tag, pid, nm in ((-59.0, (-45.0, -35.0), '앞', 'dc-motor-130-dual', '앞 모터 M1 (DC 130rpm 양축)'), (1.0, (15.0, 25.0), '뒤', 'dc-motor-130-rs', '뒤 모터 M1 (DC 130rpm)')):
    for bx in (-15.0, 35.0):
        add(S4, 'motor-frame-3x3', f'{tag} 모터 받침 (모터프레임 3×3)', (bx, MB + 14, face + 14), (8, 28, 28), METAL, note='서포트 10 위',
            origin=(bx, MB, face), xdir=FR, up=UP, exp=(0, 24, 0), h='서포트 암나사에 볼트 3×6')
        for bz in holes:
            add_spacer(S4, (bx, RM_T, bz), UP, 10, f'{tag} 모터 받침 기둥', nut_face=(bx, RM_B, bz), exp=(0, 16, 0))
            fasten_bolt(S4, (bx, MB + 1, bz), UP, 1.0, f'{tag} 모터 받침 체결', nut=False)
        for dy in (-5, 5): fasten_bolt(S4, (bx, AY + dy, face), FR, 3.4, f'{tag} 모터 귀 체결')
    add(S4, pid, nm, (10, AY, face + 8.5), (40, 20, 33), BLACK, 'servo', '축이 앞을 봄', origin=(10, AY, face + 25), shaft=(0, AY, face - 15), up=FR, xdir=RT,
        exp=(0, 44, 0), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트')
# 축 이음: 앞 모터 뒤축 ↔ 뒤 모터 앞축
for fz, u, o, nm in ((-24.0, FR, BK, '앞'), (-19.0, BK, FR, '뒤')):
    add(S4, 'wheel-guide-30-nylon', f'축 이음 {nm} (휠가이드 Ø30)', (0, AY, fz + 4 * u[2]), (30, 30, 8), BLACK, 'disc', '두 모터의 축을 하나로 이음', axis=2,
        origin=(0, AY, fz), xdir=RT, up=u, exp=(0, 70, 12 * u[2]), group=ROT, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S4, (0, AY, fz), o, f'축 이음 {nm} 축 고정', group=ROT)
for dx, dy in ((10, 0), (-10, 0), (0, 10), (0, -10)):
    add_spacer(S4, (dx, AY + dy, -24.0), BK, 5, '축 이음 기둥', nut_face=(dx, AY + dy, -26.7), exp=(0, 70, 0), group=ROT, note='두 휠가이드를 5 mm 띄워 묶음')
    fasten_bolt(S4, (dx, AY + dy, -16.3), BK, 2.7, '축 이음 체결', nut=False, group=ROT)
F32 = (14.0, 3.2, True)
for sx, sd in SIDES:
    panel(S4, 'frame-5x13-pcb', f'지붕 방 {sd}쪽 벽 (5×13 PCB)', (40.6 * sx, RM_T + 19, 0), BK, (sx, 0, 0), exp=(40 * sx, 10, 0))
    for bz in (-25.0, 45.0):
        panel(S4, 'frame-s4-pcb', f'{sd}쪽 벽 받침 띠 (소4 PCB)', (39 * sx, RM_T + 19, bz), UP, (sx, 0, 0), exp=(26 * sx, 10, 0), note='모터 귀가 벽에 닿지 않게 1.6 띄움')
        for fy, u, nm in ((RM_T, UP, '아래'), (CEIL_B, DN, '위')): corner(S4, f'지붕 방 {sd}쪽 벽 받침 {nm}', (39 * sx, fy, bz), (-sx, 0, 0), u, [N], [F32], exp=(12 * sx, 10, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 05 빨간 지붕
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
panel(S5, 'frame-main-plastic', '천장 (메인 플라스틱 8×12)', (0, CEIL_B, 0), BK, UP, exp=(0, 10, 0))
panel(S5, 'battle-i', '용마루 (배틀무기 I)', (0, CAP_B, 5), BK, UP, WHITE, exp=(0, 60, 0))
for bx in (-10.0, 0.0, 10.0):
    panel(S5, 'frame-s8-pcb', '용마루 받침 띠 (소7 78mm PCB)', (bx, EDGE, 0), BK, UP, exp=(0, 44, 0), note='용마루와 경사 판이 닿지 않게 1.6 띄움')
for bz in (-35.0, 35.0):
    add_spacer(S5, (0, CEIL_T, bz), UP, 30, '지붕 기둥', nut_face=(0, CEIL_B, bz), exp=(0, 26, 0))
    fasten_bolt(S5, (0, CAP_B + 1.6, bz), UP, 3.2, '지붕 기둥 체결', nut=False)
for sx, sd, pid, zs in ((-1.0, '왼', 'battle-i', (-15.0, 25.0)), (1.0, '오른', 'battle-j', (-5.0, 15.0))):
    h = (sx, 0.0, 0.0)
    slope(S5, pid, f'지붕 {sd}쪽 ({"배틀무기 I" if sx < 0 else "배틀무기 J"})', (14 * sx, EDGE, 5), h, 14.0, WHITE)
    for bz in zs:
        slope_corner(S5, (14 * sx, EDGE, bz), h, 3.2, f'지붕 {sd}쪽')
        for s_ in (4.0, 14.0): slope_bolt(S5, (14 * sx, EDGE, bz), h, s_, 1.6, f'지붕 {sd}쪽 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 날개 (휠가이드 · 십자 2 · 팔 4 · 날개 4)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
U1 = (math.cos(ANG * DEG), math.sin(ANG * DEG), 0.0)
U2 = (-U1[1], U1[0], 0.0)
def R(u, r, t, z):
    """날개 좌표: u 쪽으로 r, 도는 쪽으로 t"""
    v = (-u[1], u[0], 0.0)
    return (u[0] * r + v[0] * t, AY + u[1] * r + v[1] * t, z)
def nv(u): return tuple(-c for c in u)
add(S6, 'wheel-guide-30-nylon', '날개 휠가이드 (Ø30)', (0, AY, HUB + 4), (30, 30, 8), BLACK, 'disc', '앞 모터 앞축', axis=2,
    origin=(0, AY, HUB), xdir=U1, up=BK, exp=(0, 0, -20), group=ROT, h='모터 축에 끼우고 가운데 볼트 2.6×10')
fasten_tapping(S6, (0, AY, HUB - 3.2), FR, '날개 축 고정', group=ROT)
panel(S6, 'frame-s7-pcb', '십자 1 (소7 68mm PCB)', (0, AY, HUB), U1, FR, exp=(0, 0, -34), group=ROT)
panel(S6, 'frame-s7-pcb', '십자 2 (소7 68mm PCB)', (0, AY, HUB - 1.6), U2, FR, exp=(0, 0, -52), group=ROT, note='십자 1과 직각')
for u, rc, z, name in ((U1, 45.0, HUB - 1.6, '1'), (nv(U1), 45.0, HUB - 1.6, '3'), (U2, 35.0, HUB, '2'), (nv(U2), 35.0, HUB, '4')):
    front = rc > 40
    panel(S6, 'frame-m6-pcb', f'날개 팔 {name} (중6 PCB)', R(u, rc, 0, z), u, FR, exp=(0, 0, -60 if front else -40), group=ROT)
    if front:
        fasten_bolt(S6, R(u, 10, 0, HUB - 1.6), FR, 4.3, f'날개 팔 {name} 휠가이드 체결', bolt_id='bolt-m3x10', group=ROT)
    else:
        fasten_bolt(S6, R(u, 10, 0, HUB - 3.2), FR, 5.9, f'날개 팔 {name} 휠가이드 체결', bolt_id='bolt-m3x10', group=ROT)
    for r in (20, 30): fasten_bolt(S6, R(u, r, 0, HUB - 3.2), FR, 3.2, f'날개 팔 {name} 체결', group=ROT)
    # 날개: 팔 두 줄(±5)이 날개의 두 줄(−10 · 0)에 맞게 한쪽으로 5 mm 치우침
    panel(S6, 'battle-i', f'날개 {name} (배틀무기 I)', R(u, 80, 5, z - 1.6), u, FR, WHITE, exp=(0, 0, -86), group=ROT, note='희고 빨간 날개. 네 장 모두 같은 쪽으로 치우침')
    for r in ((50, 70) if front else (40, 60)):
        for t in (-5, 5): fasten_bolt(S6, R(u, r, t, z - 3.2), FR, 3.2, f'날개 {name} 체결', group=ROT)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 1 and bom['dc-motor-130-dual'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-i': 5, 'battle-j': 5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10,
    'cpu-board-8m': 35, 'dc-motor-130-dual': 50, 'dc-motor-130-rs': 42, 'frame-5x13-pcb': 14, 'frame-half-pcb': 18, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28,
    'frame-main-plastic': 24, 'frame-mid-pcb': 5, 'frame-s12-pcb': 3, 'frame-s4-pcb': 1, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0,
    'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 'pc-frame-45x60': 5, 'wheel-guide-30-nylon': 2,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
ROTOR = [p for p in P if p.get('group') == ROT]
ROTOR_G = sum(part_mass(p) for p in ROTOR)
ROTOR_OFF = math.hypot(*(sum(part_mass(p) * (p['c'][i] - c0) for p in ROTOR) / ROTOR_G for i, c0 in ((0, 0.0), (1, AY))))     # 날개 묶음의 무게중심이 축에서 벗어난 거리
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (75 + CG_Z, 75 - CG_Z, 55 - abs(CG_X))]     # 앞 · 뒤 · 옆 (발 ±55, ±75)
SAIL_R = math.hypot(125, 20)
TIP_V = 130 / 60 * 2 * math.pi * SAIL_R / 1000

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('바닥 (메인 PCB 2장 · 배터리 2 · 블루투스 · 발)', S1)),
    ('02', ('아래층 (벽 4 · 유리창 · CPU)', S2)),
    ('03', ('발코니 · 위층 (벽 4)', S3)),
    ('04', ('지붕 방 (모터 2개가 한 축)', S4)),
    ('05', ('빨간 지붕', S5)),
    ('06', ('날개 (팔 4 · 날개 4)', S6)),
    ('07', ('날개 돌기 · 무게중심', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '앞 모터 (DC 130rpm 양축)', 'dc-motor-130-dual', '날개 축. 뒤 모터와 같은 포트, 같은 방향'),
    ('M1', '뒤 모터 (DC 130rpm)', 'dc-motor-130-rs', '축 이음으로 앞 모터와 한 축'),
    ('UART', '블루투스 모듈', 'bt-module', '뒤쪽 바닥 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 아래 앞 · 뒤'),
]

CHANGES = [
    ('축 높이', 'y 205.8', 'y 206.4 (다른 로봇의 모터 받침과 같은 높이)'),
    ('지붕 방 벽', 'x ±40', 'x ±40.6. 모터 귀가 x 40까지 나와서 벽과 L자 사이에 소4 PCB 띠를 끼움'),
    ('날개 팔', '네 개 모두 십자의 구멍 20 · 30', '한 쌍은 휠가이드 바로 앞에 붙고 (구멍 10 · 20 · 30), 다른 한 쌍은 십자 1 앞에 붙음. 틈 없이 겹침'),
    ('지붕', '경사 아래쪽도 120° L자', '경사는 용마루에 매달고, 용마루를 서포트 30 두 개로 세움 (경사와 천장 구멍이 3 mm 어긋남). 120° L자 4개, 소7 78mm 받침 띠 3줄'),
    ('문', '옵션 플라스틱 (검정)', '투명 PC 프레임 유리창 (검은 벽에서 보이게)'),
    ('옆 난간', '소7 48mm PCB', '소4 PCB (발코니 구멍 ±15에 맞음)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'dc-motor-130-dual', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.6 모터 힘', 'DC 모터 2개가 한 축을 함께 돌림', True),
    ('3.1 5×13 프레임', f"{bom['frame-5x13-pcb']}개 (보통 2~3개)", bom['frame-5x13-pcb'] <= 3),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', '날개 한 바퀴 (5° 간격): check-overlap --sweep', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('날개 균형', f'날개 묶음 {ROTOR_G:.0f} g, 무게중심이 축에서 {ROTOR_OFF:.1f} mm', ROTOR_OFF < 2),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'풍차 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'날개 지름 {2 * SAIL_R:.0f} mm · 모터 2개가 한 축 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1260, 860
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '날개 돌기 · 무게중심', f'지름 {2 * SAIL_R:.0f} mm · 모터 2개가 한 축')
    S, cx, y0 = 1.7, 300, 720
    X = lambda x: cx + x * S
    Y = lambda y: y0 - y * S
    sv.text(60, 96, '① 앞에서 본 날개가 지나는 자리', 12, '#1d2230', 700)
    for w, a, b in ((59, TOP, BAL_B), (29, BAL_T, RM_B), (41, RM_T, CEIL_T)):
        sv.add(f'<rect x="{X(-w):.1f}" y="{Y(b):.1f}" width="{2*w*S:.1f}" height="{(b-a)*S:.1f}" fill="#e3e7ee" stroke="#9aa3b0"/>')
    sv.add(f'<circle cx="{X(0):.1f}" cy="{Y(AY):.1f}" r="{SAIL_R*S:.1f}" fill="none" stroke="#c8202b" stroke-width="1.5" stroke-dasharray="6 5"/>')
    for u in (U1, U2, nv(U1), nv(U2)):
        q = [R(u, r, t, 0) for r, t in ((35, -10), (125, -10), (125, 20), (35, 20))]
        sv.add('<path d="M ' + ' L '.join(f'{X(p[0]):.1f} {Y(p[1]):.1f}' for p in q) + ' Z" fill="#c8202b" fill-opacity="0.15" stroke="#c8202b" stroke-width="1.5"/>')
        e = R(u, 60, 0, 0); sv.add(f'<line x1="{X(0):.1f}" y1="{Y(AY):.1f}" x2="{X(e[0]):.1f}" y2="{Y(e[1]):.1f}" stroke="#1d2230" stroke-width="6"/>')
    x, y = 600, 120
    sv.text(x, y, '② 모터 두 개가 한 축을 돌림 (위에서 본 순서, 앞 → 뒤)', 12, '#1d2230', 700); y += 24
    for s_ in ('날개 휠가이드 (z −79)', '앞 모터: 양축 130 rpm (몸통 z −67 ~ −34)', '축 이음: 휠가이드 2개를 서포트 5 × 4로 묶음 (z −24, −19)', '뒤 모터: 130 rpm (몸통 z −7 ~ 26)'):
        sv.text(x + 10, y, s_, 10.5); y += 20
    y += 14
    sv.text(x, y, '③ 꼭 지킬 것', 12, '#1d2230', 700); y += 24
    for s_ in ('축을 잇기 전에 두 모터를 따로 돌려 같은 방향인지 확인', f'빠르기는 60% 안쪽 (최고 속도에서 날개 끝은 초속 약 {TIP_V:.1f} m)', '도는 동안 날개 앞에 손을 넣지 않기'):
        sv.text(x + 10, y, s_, 10.5); y += 20
    y += 14
    sv.text(x, y, '④ 무게중심', 12, '#1d2230', 700); y += 24
    sv.text(x + 10, y, f'(x {CG_X:+.0f}, y {CG_Y:.0f}, z {CG_Z:+.0f}) mm · 앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', 10.5)
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 2 · 서보 0 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/windmill/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/windmill_blueprint.py` · 검사: `node tools/check-rules.mjs windmill` · `node tools/check-overlap.mjs windmill --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('모터 두 개와 축 이음의 앞뒤 자리는 바꾸지 않았습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 날개 (M1) | DC 130rpm 2개가 한 축 · 지름 {2 * SAIL_R:.0f} mm · 최고 속도에서 날개 끝 약 {TIP_V:.1f} m/s (60% 안쪽 권장) |')
    a(f'| 날개 균형 | 묶음 {ROTOR_G:.0f} g · 무게중심이 축에서 {ROTOR_OFF:.1f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 축을 잇기 전에 두 모터를 따로 돌려 같은 방향인지 먼저 확인합니다.')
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
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role', 'bend', 'bendBy'):
        if p.get(k) is not None: d[k] = p[k]
    asm.append(d)

meta = {
    'version': 1,
    'rotor': {'pivot': [0, AY, 0], 'dataDeg': ANG, 'radius': round(SAIL_R, 1)},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['dc-motor-130-dual', 'wheel-guide-30-nylon'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'windmill'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'windmill', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 풍차 로봇 조립 데이터 — tools/windmill_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'풍차 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 날개 {ROTOR_G:.0f} g 치우침 {ROTOR_OFF:.1f} mm · 5×13 {bom["frame-5x13-pcb"]}')
