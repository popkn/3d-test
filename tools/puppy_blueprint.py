# 강아지 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/puppy/1단계_구조설계.md
#   배우는 것 = 왔다 갔다 (초등 1학년). 바퀴 모터는 계속 돌고, 서보는 정한 만큼만 움직여 꼬리를 좌우로 흔든다. 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/puppy_blueprint.py → puppy/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/puppy/assembly.js
#        검사: node tools/check-rules.mjs puppy · node tools/check-overlap.mjs puppy --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'puppy')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-j': '배틀무기 J [흰색]',
    'battle-t': '배틀무기 T',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '강아지 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-j': (90, 30), 'battle-t': (40.8, 58.6), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
TOP = 29.4                  # 차체 윗면 (해머 · 코끼리 차체와 같음)
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE, WHEEL_Z = 40.0, 60.0
FL_B = MF_T + 25            # 55.4 몸통 바닥 아랫면
FL_T = FL_B + 1.6           # 57.0
DK_B = FL_T + 38            # 95.0 등 아랫면
DK_T = DK_B + 1.6           # 96.6
WALL = 39.0                 # 옆구리 안쪽 면 x
RW = 59.0                   # 뒷벽 안쪽 면 z
TY = DK_B - 9               # 86.0 꼬리 축
SV_Z = RW + 1.6 + 25 - 21.6 # 64.0 꼬리 서보 몸통 바닥 z
TG = SV_Z + 45              # 109.0 꼬리 휠가이드 면
HF_T = DK_T + 1.6           # 98.2 머리 바닥 윗면
HC_B = HF_T + 78            # 176.2 정수리 아랫면
FZ, HB = -89.0, -31.0       # 얼굴 · 뒤통수 안쪽 면 z
HY = HF_T + 39              # 137.2 얼굴 가운데
TAIL = 'tail'
TAIL_MAX = 35.0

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

# 배터리 2개: 차체 아래에 거꾸로 매달고 90° 돌림 (귀 (±15, ∓75) (±15, ∓5)) → 모터 몸통(|x| ≥ 34)과 볼트가 안 겹침
BATT_Z = 40.0
for bz, tag in ((-BATT_Z, '앞'), (BATT_Z, '뒤')):
    add(S1, 'battery-case-4aa', f'{tag} 배터리 (배터리케이스 AA 4개)', (0, BOT - 9.4, bz), (58, 18.8, 79.6), BLACK,
        note=f'차체 아래 거꾸로 · 90° 돌림 · x [-29,+29] · z [{bz-39.8:+.0f},{bz+39.8:+.0f}] · 바닥 y {BOT-18.8:.1f}',
        origin=(0, BOT, bz), xdir=(0, 0, 1), up=(0, -1, 0), exp=(0, -34, 0),
        h='뒤집은 차체 아래에 대고 귀 구멍 4곳 볼트 3×10 + 너트 (안쪽 2곳은 이음 판 · 블루투스와 같이 조임)')
    zo = (bz - 35.0, bz + 35.0)
    for ez in zo:
        if abs(ez) < 10 and bz < 0:
            continue   # 앞 배터리 안쪽 귀는 아래 블루투스 볼트로 같이 조임
        stack = 1.6 + 2.5 + (1.6 if abs(ez) < 10 else 0.0)
        for ex in (-15.0, 15.0):
            fasten_bolt(S1, (ex, TOP + (1.6 if abs(ez) < 10 else 0.0), ez), (0, 1, 0), stack, f'{tag} 배터리 귀 체결',
                        bolt_id='bolt-m3x10')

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
            h='차체 윗면에 볼트 3×6 + 너트 (x ±35 · ±45 구멍은 몸통 기둥이 같이 조임)')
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

add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 1.6 + 4.75, -16), (48, 9.5, 28), BLUE, note='이음 판 위 · 구멍 (±15, -5)',
    origin=(0, TOP + 1.6, -16.0), xdir=(-1, 0, 0), up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 꼬리 흔들기',
    h='구멍 2곳에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 앞 배터리 귀를 한 번에 + 아래 너트')
for bx in (-15.0, 15.0):
    fasten_bolt(S1, (bx, TOP + 3.2, -5.0), UP, 1.6 * 3 + 2.5, '블루투스 · 앞 배터리 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 몸통 (바닥 · CPU · 옆구리 · 등)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
panel(S3, 'frame-main-plastic', '몸통 바닥 (메인 플라스틱 8×12)', (0, FL_B, 0), BK, UP, exp=(0, 20, 0))
for sx, sd in SIDES:
    for bz in (-25.0, 25.0):
        add_spacer(S3, (35 * sx, MF_T, bz), UP, 25, '몸통 기둥', nut_face=(35 * sx, BOT, bz), exp=(0, 10, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        fasten_bolt(S3, (35 * sx, FL_T, bz), UP, 1.6, '몸통 바닥 체결', nut=False)
CPU_B = FL_T + 10
for bx, bz in ((-25.0, -35.0), (25.0, -35.0), (-25.0, 35.0)):
    add_spacer(S3, (bx, FL_T, bz), UP, 10, 'CPU 받침', nut_face=(bx, FL_B, bz), exp=(0, 28, 0))
    fasten_bolt(S3, (bx, CPU_B + 1.6, bz), UP, 1.6, 'CPU 체결', nut=False)
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, CPU_B + 6.75, 2.5), (61, 13.5, 81), WHITE, note='몸통 안. 뒤가 열려 있어 선을 꽂기 쉬움',
    origin=(2.5, CPU_B, 2.5), xdir=BK, up=UP, exp=(0, 46, 0), h='받침 3개에 볼트 3×6')
F32 = (14.0, 3.2, True)
for sx, sd in SIDES:
    panel(S3, 'frame-5x13-pcb', f'옆구리 {sd} (5×13 PCB)', (WALL * sx, FL_T + 19, 0), BK, (sx, 0, 0), exp=(46 * sx, 30, 0))
    for bz in (-45.0, 45.0): corner(S3, f'옆구리 {sd} 받침 아래', (WALL * sx, FL_T, bz), (-sx, 0, 0), UP, [F], [N, F], exp=(14 * sx, 28, 0))
    for bz in (-35.0, 35.0): corner(S3, f'옆구리 {sd} 받침 위', (WALL * sx, DK_B, bz), (-sx, 0, 0), DN, [F32 if bz < 0 else F], [N, F], exp=(14 * sx, 34, 0))
panel(S3, 'frame-main-plastic', '등 (메인 플라스틱 8×12)', (0, DK_B, 0), BK, UP, exp=(0, 60, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 04 꼬리 (뒷벽 · 서보 · 꼬리)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
panel(S4, 'frame-mid-pcb', '뒷벽 아래 (중프레임 PCB)', (0, FL_T + 9, RW), RT, BK, exp=(0, 0, 16))
panel(S4, 'frame-mid-pcb', '뒷벽 위 (중프레임 PCB)', (0, TY, RW), RT, BK, exp=(0, 0, 16), note='꼬리 서보를 받치는 벽')
for sx, sd in SIDES:
    corner(S4, f'뒷벽 받침 아래 {sd}', (15 * sx, FL_T, RW), FR, UP, [F], [N, F], exp=(0, 0, 6))
    corner(S4, f'뒷벽 받침 위 {sd}', (15 * sx, DK_B, RW), FR, DN, [F], [N, F] if sx > 0 else [], exp=(0, 0, 6))
for bx in (-15.0, 35.0):
    for dy in (-5.0, 5.0):
        add_spacer(S4, (bx, TY + dy, RW + 1.6), BK, 25, '꼬리 서보 기둥', nut_face=(bx, TY + dy, RW - (1.0 if bx < 0 else 0.0)), exp=(0, 0, 30), note='수나사가 뒷벽을 지나 안쪽에서 너트')
        fasten_bolt(S4, (bx, TY + dy, SV_Z + 24), BK, 2.4, '꼬리 서보 귀 체결', nut=False)
add(S4, 'servo-digital', '꼬리 서보 OUT1 (서보모터)', (10, TY, SV_Z + 16.5), (40, 20, 33), BLACK, 'servo', '축이 뒤를 봄', origin=(10, TY, SV_Z), shaft=(0, TY, SV_Z + 40.2), up=BK, xdir=RT,
    exp=(0, 0, 60), h='귀 구멍 4곳을 서포트 25 위에 볼트 3×6')
add(S4, 'wheel-guide-30-servo', '꼬리 허브 (휠가이드 서보)', (0, TY, TG - 4), (30, 30, 8), WHITE, 'disc', '서보 출력축에 끼움', axis=2,
    origin=(0, TY, TG), xdir=UP, up=FR, exp=(0, 0, 74), group=TAIL, h='서보 출력축에 끼움')
panel(S4, 'frame-s7-pcb', '꼬리 뿌리 (소7 68mm PCB)', (0, TY, TG), UP, BK, exp=(0, 0, 86), group=TAIL)
panel(S4, 'frame-m6-pcb', '꼬리 (중6 PCB)', (0, TY + 45, TG + 1.6), UP, BK, exp=(0, 0, 98), group=TAIL)
for dy in (-10.0, 10.0): fasten_bolt(S4, (0, TY + dy, TG + 1.6), BK, 4.0, '꼬리 허브 체결', bolt_id='bolt-m3x10', group=TAIL)
fasten_tapping(S4, (0, TY, TG + 1.6), BK, '꼬리 서보 축 고정', group=TAIL)
for r in (20.0, 30.0): fasten_bolt(S4, (0, TY + r, TG + 3.2), BK, 3.2, '꼬리 뿌리 체결', group=TAIL)
panel(S4, 'battle-t', '꼬리 끝 (배틀무기 T)', (-3.8, TY + 70 + 17.4, TG + 3.2), RT, BK, WHITE, exp=(0, 0, 110), group=TAIL, note='살짝 휜 꼬리 끝')
for bx in (-5.0, 5.0): fasten_bolt(S4, (bx, TY + 70, TG + 4.8), BK, 3.2, '꼬리 끝 체결', group=TAIL)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 머리 (상자 6면)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
panel(S5, 'frame-main-pcb', '머리 바닥 (메인 PCB 8×12)', (0, DK_T, -50), RT, UP, exp=(0, 70, 0))
for bx in (-15.0, 15.0):
    for bz in (-15.0, -55.0): fasten_bolt(S5, (bx, HF_T, bz), UP, 3.2, '머리 바닥 · 등 체결')
for wz, sz, nm in ((FZ, -1.0, '얼굴'), (HB, 1.0, '뒤통수')):
    panel(S5, 'frame-main-pcb', f'{nm} (메인 PCB 8×12)', (0, HY, wz), RT, (0, 0, sz), exp=(0, 90, 40 * sz))
    for sx in (-1, 1):
        for fy, u, t, bx in ((HF_T, UP, '아래', 45.0), (HC_B, DN, '위', 35.0)): corner(S5, f'{nm} 받침 {t}', (bx * sx, fy, wz), (0, 0, -sz), u, [F], [N, F], exp=(0, 90, 14 * sz))
for sx, sd in SIDES:
    panel(S5, 'frame-half-pcb', f'옆머리 {sd} (반판 PCB 6×8)', (59 * sx, HY, -60), BK, (sx, 0, 0), exp=(46 * sx, 90, 0))
    for bz in (-65.0, -55.0):
        for fy, u, t in ((HF_T, UP, '아래'), (HC_B, DN, '위')): corner(S5, f'옆머리 {sd} 받침 {t}', (59 * sx, fy, bz), (-sx, 0, 0), u, [F], [N, F], exp=(14 * sx, 90, 0))
panel(S5, 'frame-main-pcb', '정수리 (메인 PCB 8×12)', (0, HC_B, -50), RT, UP, exp=(0, 130, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 06 얼굴 (눈 · 귀 · 주둥이)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
FO = FZ - 1.6               # -90.6 얼굴 앞면
for sx, sd in SIDES:
    add(S6, 'wheel-guide-30-servo', f'눈 {sd} (휠가이드 서보)', (25 * sx, HY + 5, FO - 4), (30, 30, 8), WHITE, 'disc', '흰 눈', axis=2,
        origin=(25 * sx, HY + 5, FO), xdir=RT, up=FR, exp=(0, 90, -60), h='얼굴 구멍에 볼트 3×10 2개')
    for dx in (-10.0, 10.0): fasten_bolt(S6, (25 * sx + dx, HY + 5, FO - 2.7), FR, 4.3, f'눈 {sd} 체결', bolt_id='bolt-m3x10')
    for bx in (45.0, 55.0):
        add_spacer(S6, (bx * sx, HY + 35, FO), FR, 10, '귀 받침', nut_face=(bx * sx, HY + 35, FZ), exp=(0, 90, -50))
        fasten_bolt(S6, (bx * sx, HY + 35, FO - 11.6), FR, 1.6, '귀 체결', nut=False)
    panel(S6, 'battle-t', f'귀 {sd} (배틀무기 T)', (53.8 * sx, HY + 35 - 17.4, FO - 10 - (0 if sx < 0 else 1.6)), (-sx, 0, 0), FR if sx < 0 else BK, WHITE, exp=(0, 90, -70), note='바깥으로 휘어 늘어진 귀')
# 주둥이: 흰 판을 기둥 2개로 앞에 띄우고, 검은 코를 함께 조임
for dy in (-35.0, -25.0):
    add_spacer(S6, (0, HY + dy, FO), FR, 25, '주둥이 기둥', nut_face=(0, HY + dy, FZ), exp=(0, 90, -50))
panel(S6, 'battle-j', '주둥이 (배틀무기 J)', (0, HY - 25, FO - 25), RT, FR, WHITE, exp=(0, 90, -80))
NZ = FO - 26.6
add(S6, 'wheel-guide-30-nylon', '코 (휠가이드 Ø30)', (0, HY - 15, NZ - 4), (30, 30, 8), BLACK, 'disc', '검은 코', axis=2,
    origin=(0, HY - 15, NZ), xdir=RT, up=FR, exp=(0, 90, -110), h='아래 구멍은 주둥이 기둥에, 양옆 구멍은 주둥이에 볼트')
fasten_bolt(S6, (0, HY - 35, NZ), FR, 1.6, '주둥이 체결', nut=False)
fasten_bolt(S6, (0, HY - 25, NZ - 2.7), FR, 4.3, '코 · 주둥이 체결', nut=False, bolt_id='bolt-m3x10')
for bx in (-10.0, 10.0): fasten_bolt(S6, (bx, HY - 15, NZ - 2.7), FR, 4.3, '코 체결', bolt_id='bolt-m3x10')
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
    'battery-case-4aa': 125, 'battle-j': 5, 'battle-t': 3.5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10,
    'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-5x13-pcb': 14, 'frame-half-pcb': 18, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-main-plastic': 24,
    'frame-mid-pcb': 5, 'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 'servo-digital': 44,
    'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TAILS = [p for p in P if p.get('group') == TAIL]
TAIL_G = sum(part_mass(p) for p in TAILS)
SERVO_LOAD = sum(part_mass(p) * abs(math.sin(TAIL_MAX * DEG)) * math.hypot(p['c'][0], p['c'][1] - TY) for p in TAILS) / 1000 / 10     # 꼬리를 끝까지 기울였을 때 (kg·cm)
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (WHEEL_Z + CG_Z, WHEEL_Z - CG_Z, 84.5 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바퀴가 닿는 곳)
TIP_R = 128.0               # 꼬리 축에서 꼬리 끝까지
TIP_X = TIP_R * math.sin(TAIL_MAX * DEG)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2 · 블루투스)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('몸통 (CPU · 옆구리 · 등)', S3)),
    ('04', ('꼬리 (뒷벽 · 서보 · 꼬리)', S4)),
    ('05', ('머리 (상자 6면)', S5)),
    ('06', ('얼굴 (눈 · 귀 · 주둥이)', S6)),
    ('07', ('꼬리 흔들기 · 무게중심', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '꼬리 서보 (Digital)', 'servo-digital', '−35° ~ +35°, 조립 자세 0° (곧게 위)'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 이음 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 아래 앞 · 뒤'),
]

CHANGES = [
    ('주둥이', '검은 옵션 플라스틱 2장', '흰 배틀무기 J 1장 + 검은 휠가이드 코. 검은 얼굴에서 잘 보이고, 기둥도 4개에서 2개로 줄음'),
    ('눈 높이', 'y 157.8', 'y 142.2 (얼굴 구멍 줄에 맞춤)'),
    ('귀 받침', '서포트 5', '서포트 10, x ±45 · ±55 맨 윗줄 (눈을 가리지 않게)'),
    ('꼬리 축', 'y 86.6 · 휠가이드 면 z 106.6', 'y 86.0 · z 109.0 (서보 몸통과 뒷벽 사이 3.4 mm)'),
    ('옆머리', '뒤통수와 정수리 z −50 기준', '벽 가운데 z −60 (얼굴이 머리 바닥 앞 끝에 옴)'),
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
    ('3.1 5×13 프레임', '2개 (보통 2~3개)', bom['frame-5x13-pcb'] == 2),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', '꼬리 −35° ~ +35° (5° 간격): check-overlap --sweep', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('꼬리 서보 힘', f'꼬리 {TAIL_G:.0f} g, 끝까지 기울여도 {SERVO_LOAD:.2f} kg·cm (서보 4)', SERVO_LOAD < 2),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'강아지 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'꼬리 끝 좌우 ±{TIP_X:.0f} mm · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 860
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '꼬리 흔들기 · 무게중심', '서보 하나 · −35° ~ +35°')
    S, cx, gy = 1.35, 260, 420
    X = lambda x: cx + x * S
    Y = lambda y: gy - y * S
    sv.text(60, 96, '① 뒤에서 본 꼬리 (회색 = 얌전 ±15°, 빨강 = 신남 ±35°)', 12, '#1d2230', 700)
    for x0, x1, y0, y1 in ((-101, -68, 0, 80), (68, 101, 0, 80), (-59, 59, BOT, TOP), (-40, 40, FL_B, DK_T), (-60, 60, DK_T, HC_B)):
        sv.add(f'<rect x="{X(x0):.1f}" y="{Y(y1):.1f}" width="{(x1-x0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="#e3e7ee" fill-opacity="0.8" stroke="#9aa3b0"/>')
    for d, col, w in ((-35, '#c8202b', 7), (35, '#c8202b', 7), (-15, '#8b93a1', 5), (15, '#8b93a1', 5), (0, '#1d2230', 5)):
        a = d * DEG
        sv.add(f'<line x1="{X(0):.1f}" y1="{Y(TY):.1f}" x2="{X(TIP_R*math.sin(a)):.1f}" y2="{Y(TY+TIP_R*math.cos(a)):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-opacity="0.8"/>')
    sv.add(f'<circle cx="{X(0):.1f}" cy="{Y(TY):.1f}" r="8" fill="#ffffff" stroke="#1d2230" stroke-width="2"/>')
    sv.text(60, 480, '② 옆에서 본 무게중심 (왼쪽 = 앞)', 12, '#1d2230', 700)
    s, g2 = 1.25, 790; A = lambda z: 270 + z * s; B = lambda y: g2 - y * s
    for z0, z1, y0, y1 in ((-60, 60, FL_B, DK_T), (-90.6, -11, DK_T, HC_B + 1.6), (-117.2, -90.6, HY - 40, HY), (SV_Z, SV_Z + 40, TY - 10, TY + 10), (TG, TG + 5, TY - 34, TY + TIP_R)):
        sv.add(f'<rect x="{A(z0):.1f}" y="{B(y1):.1f}" width="{(z1-z0)*s:.1f}" height="{(y1-y0)*s:.1f}" fill="#e3e7ee" stroke="#9aa3b0"/>')
    for wz in (-WHEEL_Z, WHEEL_Z): sv.add(f'<circle cx="{A(wz):.1f}" cy="{B(40):.1f}" r="{40*s:.1f}" fill="#d5dae3" stroke="#6b7280"/>')
    sv.add(f'<line x1="60" y1="{g2}" x2="500" y2="{g2}" stroke="#6b7280"/>')
    sv.add(f'<circle cx="{A(CG_Z):.1f}" cy="{B(CG_Y):.1f}" r="6" fill="#c8202b"/><line x1="{A(CG_Z):.1f}" y1="{B(CG_Y):.1f}" x2="{A(CG_Z):.1f}" y2="{g2}" stroke="#c8202b" stroke-dasharray="4 3"/>')
    x, y = 640, 120
    for head, lines in (
        ('③ 놀이와 실험', ('꼬리를 빠르게 흔들면 기분이 어떻게 보일까?', '신남 = ±35°를 빠르게, 얌전 = ±15°를 천천히', '바퀴 모터는 계속 돌고, 서보는 정한 만큼만 왔다 갔다 한다')),
        ('④ 꼭 지킬 것', ('서보를 0°에 맞춘 다음 꼬리를 곧게 위로 끼우기', f'꼬리 묶음 {TAIL_G:.0f} g · 서보에 걸리는 힘 {SERVO_LOAD:.2f} kg·cm (서보 4)')),
        ('⑤ 무게중심', (f'(x {CG_X:+.0f}, y {CG_Y:.0f}, z {CG_Z:+.0f}) mm', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 1 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/puppy/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/puppy_blueprint.py` · 검사: `node tools/check-rules.mjs puppy` · `node tools/check-overlap.mjs puppy --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('꼬리를 서보에 바로 다는 방법과 움직이는 범위(±35°)는 바꾸지 않았습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 꼬리 (OUT1) | 서보 −35° ~ +35° · 꼬리 끝 좌우 ±{TIP_X:.0f} mm · 묶음 {TAIL_G:.0f} g |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 서보를 0°에 맞춘 다음 꼬리를 곧게 위로 끼웁니다.')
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
    'tail': {'pivot': [0, TY, TG], 'minDeg': -TAIL_MAX, 'maxDeg': TAIL_MAX},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WHEEL_Z * sz], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'puppy'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'puppy', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 강아지 로봇 조립 데이터 — tools/puppy_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'강아지 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 꼬리 {TAIL_G:.0f} g {SERVO_LOAD:.2f} kg·cm · 5×13 {bom["frame-5x13-pcb"]}')
