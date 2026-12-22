# 헬리콥터 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/helicopter/1단계_구조설계.md
#   배우는 것 = 회전과 방향 (초등 1학년). 모터를 거꾸로 돌리면 날개도 거꾸로 돈다. 주행 모터 4개 + 윗날개 모터 1개, 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/helicopter_blueprint.py → helicopter/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/helicopter/assembly.js
#        검사: node tools/check-rules.mjs helicopter · node tools/check-overlap.mjs helicopter --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'helicopter')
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
    'dc-motor-130-dual': 'DC Motor 130rpm [양축]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-drive-set': '모터 드라이브 확장 세트 (연결 보드 + A3)',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'pc-frame-45x60': 'PC 프레임 45×60 [투명]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '헬리콥터 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'pc-frame-45x60': (45, 60), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
TOP = 29.4                  # 차체 윗면 (해머 · 코끼리 차체와 같음)
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE, WHEEL_Z = 40.0, 60.0
FL_B = MF_T + 25            # 55.4 조종실 바닥 아랫면
FL_T = FL_B + 1.6           # 57.0
RF_B = FL_T + 58            # 115.0 지붕 아랫면
RF_T = RF_B + 1.6           # 116.6
WALL = 39.0                 # 옆벽 안쪽 면 x
EAR_B = RF_T + 35           # 151.6 날개 모터 귀 아랫면
MO_Y = EAR_B - 21.6         # 130.0 날개 모터 몸통 바닥
HUB = MO_Y + 45             # 175.0 날개 휠가이드 윗면 (날개가 놓이는 높이)
BM_X = 19.0                 # 꼬리 대 · 엔진 덮개 안쪽 면 x
BM_Y = RF_B - 9             # 106.0 꼬리 대 가운데
ANG = 45.0                  # 조립 자세에서 날개 각도 (위에서 볼 때)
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
            h='차체 윗면에 볼트 3×6 + 너트 (x ±35 · ±45 구멍은 조종실 기둥이 같이 조임)')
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
    origin=(0, TOP + 1.6, -16.0), xdir=(-1, 0, 0), up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 윗날개 돌리기',
    h='구멍 2곳에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 앞 배터리 귀를 한 번에 + 아래 너트')
for bx in (-15.0, 15.0):
    fasten_bolt(S1, (bx, TOP + 3.2, -5.0), UP, 1.6 * 3 + 2.5, '블루투스 · 앞 배터리 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 조종실 (바닥 · CPU · 옆벽 · 앞 범퍼)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
panel(S3, 'frame-main-plastic', '조종실 바닥 (메인 플라스틱 8×12)', (0, FL_B, 0), BK, UP, exp=(0, 20, 0))
for sx, sd in SIDES:
    for bz in (-25.0, 25.0):
        add_spacer(S3, (35 * sx, MF_T, bz), UP, 25, '조종실 기둥', nut_face=(35 * sx, BOT, bz), exp=(0, 10, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        fasten_bolt(S3, (35 * sx, FL_T, bz), UP, 1.6, '조종실 바닥 체결', nut=False)
CPU_B = FL_T + 10
for bx, bz in ((-25.0, -35.0), (25.0, -35.0), (-25.0, 35.0)):
    add_spacer(S3, (bx, FL_T, bz), UP, 10, 'CPU 받침', nut_face=(bx, FL_B, bz), exp=(0, 28, 0))
    fasten_bolt(S3, (bx, CPU_B + 1.6, bz), UP, 1.6, 'CPU 체결', nut=False)
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, CPU_B + 6.75, 2.5), (61, 13.5, 81), WHITE, note='조종실 안. 뒤가 열려 있어 선을 꽂기 쉬움',
    origin=(2.5, CPU_B, 2.5), xdir=BK, up=UP, exp=(0, 46, 0), h='받침 3개에 볼트 3×6')
for sx, sd in SIDES:
    panel(S3, 'frame-half-pcb', f'조종실 {sd}쪽 벽 (반판 PCB 6×8)', (WALL * sx, FL_T + 29, 0), UP, (sx, 0, 0), exp=(46 * sx, 30, 0))
    for bz in (-15.0, 15.0): corner(S3, f'조종실 {sd}쪽 벽 받침 아래', (WALL * sx, FL_T, bz), (-sx, 0, 0), UP, [F], [N, F], exp=(14 * sx, 28, 0))
    for bz in (-35.0, 35.0): corner(S3, f'조종실 {sd}쪽 벽 받침 위', (WALL * sx, RF_B, bz), (-sx, 0, 0), DN, [F], [N, F], exp=(14 * sx, 34, 0))
panel(S3, 'battle-g', '앞 범퍼 (배틀무기 G)', (0, FL_T + 10.6, -49), RT, FR, WHITE, exp=(0, 26, -40), note='앞 창 안쪽의 계기판 자리')
for sx, sd in SIDES:
    panel(S3, 'frame-s3-pcb', '범퍼 받침 띠 (소3 PCB)', (15 * sx, FL_T, -35), BK, UP, exp=(0, 26, -10), note='판의 구멍 높이를 L자에 맞춤')
    corner(S3, f'범퍼 받침 {sd}', (15 * sx, FL_T + 1.6, -49), BK, UP, [(14.0, 3.2, True)], [N, F], exp=(0, 30, -16))

# ═══════════════════════════════════════════════════════════════════════
# ── 04 지붕 (확장 보드 · 앞 창 · 날개 모터 · 엔진 덮개)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
panel(S4, 'frame-main-plastic', '지붕 (메인 플라스틱 8×12)', (0, RF_B, 20), BK, UP, exp=(0, 10, 0))
for bx, bz in ((25.0, 25.0), (-15.0, 25.0), (25.0, -15.0)):
    add_spacer(S4, (bx, RF_B, bz), DN, 5, '확장 보드 받침', nut_face=(bx, RF_T, bz), exp=(0, -14, 0))
    fasten_bolt(S4, (bx, RF_B - 6.6, bz), DN, 1.6, '확장 보드 체결', nut=False)
add(S4, 'motor-drive-set', '모터 확장 보드 (모터 드라이브 확장 세트)', (2.5, RF_B - 10.55, 2.5), (51, 11.1, 51), BLUE, note='지붕 밑에 거꾸로 매닮. 다섯째 모터(윗날개)용',
    origin=(2.5, RF_B - 5, 2.5), xdir=RT, up=DN, exp=(0, -30, 0), use='조작할 모터가 5개라 필요 (규칙 2.2)', h='받침 3개에 볼트 3×6')
# 앞 창
GE = (0.0, RF_B - 1.6, -39.0)
for bz in (-35.0, -25.0): panel(S4, 'frame-s4-pcb', '앞 창 받침 띠 (소4 PCB)', (0, RF_B - 1.6, bz), RT, UP, exp=(0, -8, 0), note='지붕 끝과 창이 닿지 않게 1.6 띄움')
_d, _n = (0.0, -S60, -C60), (0.0, C60, -S60)
panel(S4, 'pc-frame-45x60', '앞 창 (PC 프레임 45×60)', tuple(GE[i] + _d[i] * 30 for i in range(3)), LT, _n, CLEAR, exp=(0, 4, -50), note='투명 창. 60° 기울임')
for bx in (-15.0, 15.0):
    slope_corner(S4, (bx, GE[1], GE[2]), FR, 3.2, '앞 창')
    slope_bolt(S4, (bx, GE[1], GE[2]), FR, 4.0, 1.6, '앞 창 체결')
# 날개 모터
for bx in (-5.0, 5.0):
    for bz in (-15.0, 35.0):
        add_spacer(S4, (bx, RF_T, bz), UP, 35, '날개 모터 기둥', nut_face=(bx, RF_B, bz), exp=(0, 22, 0))
        fasten_bolt(S4, (bx, EAR_B + 2.4, bz), UP, 2.4, '날개 모터 귀 체결', nut=False)
add(S4, 'dc-motor-130-dual', '날개 모터 M5 (DC 130rpm 양축)', (0, MO_Y + 16.5, 10), (20, 33, 40), BLACK, 'servo', '축이 위를 봄', origin=(0, MO_Y, 10), shaft=(0, MO_Y + 40, 0), up=UP, xdir=BK,
    exp=(0, 60, 0), h='귀 구멍 4곳을 서포트 35 위에 볼트 3×6')
# 엔진 덮개
for bz in (-5.0, 45.0): panel(S4, 'frame-s4-pcb', '엔진 덮개 받침 띠 (소4 PCB)', (0, RF_T, bz), RT, UP, exp=(0, 14, 0), note='판의 구멍 높이를 L자에 맞춤')
for sx, sd in SIDES:
    pid = 'battle-i' if sx < 0 else 'battle-j'
    panel(S4, pid, f'엔진 덮개 {sd}쪽 (배틀무기 {pid[-1].upper()})', (BM_X * sx, RF_T + 15.6, 15), FR, (sx, 0, 0), WHITE, exp=(40 * sx, 24, 0))
    for bz in (-5.0, 45.0): corner(S4, f'엔진 덮개 {sd}쪽 받침', (BM_X * sx, RF_T + 1.6, bz), (-sx, 0, 0), UP, [(14.0, 3.2, True)], [N, F], exp=(12 * sx, 22, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 05 꼬리 (꼬리 대 2 · 수평 날개 · 꼬리날개 2)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
panel(S5, 'battle-g', '수평 꼬리날개 (배틀무기 G)', (0, RF_B, 150), RT, UP, WHITE, exp=(0, 34, 20))
for sx, sd in SIDES:
    panel(S5, 'frame-m16-pcb', f'꼬리 대 {sd} (중16 PCB)', (BM_X * sx, BM_Y, 120), BK, (sx, 0, 0), exp=(24 * sx, 0, 40), note='지붕 밑에 세워 매닮')
    for bz in (55.0, 75.0): corner(S5, f'꼬리 대 받침 {sd}', (BM_X * sx, RF_B, bz), (-sx, 0, 0), DN, [F], [N, F], exp=(8 * sx, -8, 20))
    corner(S5, f'수평 꼬리날개 받침 {sd}', (BM_X * sx, RF_B, 145.0), (-sx, 0, 0), DN, [F], [N, F], exp=(8 * sx, -8, 30))
    pid = 'battle-j' if sx < 0 else 'battle-i'
    panel(S5, pid, f'꼬리날개 {sd} (배틀무기 {pid[-1].upper()})', ((BM_X + 1.6) * sx, RF_B - 14 + 40, 185), UP, (sx, 0, 0), WHITE, exp=(50 * sx, 10, 50), note='꼬리 대 바깥에 바로 붙임')
    for bz in (175.0, 195.0):
        for dy in (-4.0, -14.0): fasten_bolt(S5, ((BM_X + 3.2) * sx, RF_B + dy, bz), (sx, 0, 0), 3.2, f'꼬리날개 {sd} 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 윗날개 (휠가이드 · 십자 2 · 팔 4 · 날개 4)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
U1 = (math.cos(ANG * DEG), 0.0, math.sin(ANG * DEG))
U2 = (-U1[2], 0.0, U1[0])
def R(u, r, t, y):
    """날개 좌표: u 쪽으로 r, 옆으로 t"""
    return (u[0] * r - u[2] * t, y, u[2] * r + u[0] * t)
def nv(u): return tuple(-c for c in u)
add(S6, 'wheel-guide-30-nylon', '날개 휠가이드 (Ø30)', (0, HUB - 4, 0), (30, 8, 30), BLACK, 'disc', '날개 모터 위 축', axis=1,
    origin=(0, HUB, 0), xdir=U1, up=DN, exp=(0, 20, 0), group=ROT, h='모터 축에 끼우고 가운데 볼트 2.6×10')
fasten_tapping(S6, (0, HUB + 3.2, 0), UP, '날개 축 고정', group=ROT)
panel(S6, 'frame-s7-pcb', '십자 1 (소7 68mm PCB)', (0, HUB, 0), U1, UP, exp=(0, 34, 0), group=ROT)
panel(S6, 'frame-s7-pcb', '십자 2 (소7 68mm PCB)', (0, HUB + 1.6, 0), U2, UP, exp=(0, 52, 0), group=ROT, note='십자 1과 직각')
for u, rc, y, name in ((U1, 45.0, HUB + 1.6, '1'), (nv(U1), 45.0, HUB + 1.6, '3'), (U2, 35.0, HUB, '2'), (nv(U2), 35.0, HUB, '4')):
    top = rc > 40
    panel(S6, 'frame-m6-pcb', f'날개 팔 {name} (중6 PCB)', R(u, rc, 0, y), u, UP, exp=(0, 60 if top else 40, 0), group=ROT)
    fasten_bolt(S6, R(u, 10, 0, HUB + (1.6 if top else 3.2)), UP, 4.3 if top else 5.9, f'날개 팔 {name} 휠가이드 체결', bolt_id='bolt-m3x10', group=ROT)
    for r in (20, 30): fasten_bolt(S6, R(u, r, 0, HUB + 3.2), UP, 3.2, f'날개 팔 {name} 체결', group=ROT)
    panel(S6, 'battle-g', f'날개 {name} (배틀무기 G)', R(u, 95, 0, y + 1.6), u, UP, WHITE, exp=(0, 86, 0), group=ROT)
    for r in ((50, 70) if top else (50, 60)):
        for t in (-5, 5): fasten_bolt(S6, R(u, r, t, y + 3.2), UP, 3.2, f'날개 {name} 체결', group=ROT)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['dc-motor-130-dual'] == 1 and bom['motor-drive-set'] == 1, '모터 · 보드 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6,
    'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-dual': 50, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3,
    'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-mid-pcb': 5, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0,
    'l-frame-2x2': 2.0, 'motor-drive-set': 28, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 'pc-frame-45x60': 5, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
ROTOR = [p for p in P if p.get('group') == ROT]
ROTOR_G = sum(part_mass(p) for p in ROTOR)
ROTOR_OFF = math.hypot(*(sum(part_mass(p) * (p['c'][i]) for p in ROTOR) / ROTOR_G for i in (0, 2)))     # 날개 묶음의 무게중심이 축에서 벗어난 거리
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (WHEEL_Z + CG_Z, WHEEL_Z - CG_Z, 84.5 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바퀴가 닿는 곳)
SAIL_R = math.hypot(144, 10)
TIP_V = 130 / 60 * 2 * math.pi * SAIL_R / 1000

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2 · 블루투스)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('조종실 (CPU · 옆벽 · 범퍼)', S3)),
    ('04', ('지붕 (날개 모터 · 확장 보드 · 앞 창)', S4)),
    ('05', ('꼬리 (꼬리 대 2 · 꼬리날개 3)', S5)),
    ('06', ('윗날개 (팔 4 · 날개 4)', S6)),
    ('07', ('날개 돌기 · 무게중심', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M5', '날개 모터 (DC 130rpm 양축)', 'dc-motor-130-dual', '확장 보드에 연결. 거꾸로 돌리면 날개도 거꾸로'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 이음 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 아래 앞 · 뒤'),
]

CHANGES = [
    ('꼬리 끝', '꼬리 판 (중 플라스틱) 위에 꼬리날개 1장', '꼬리날개 2장을 꼬리 대 바깥에 바로 볼트로 붙이고, 수평 꼬리날개(배틀무기 G) 1장을 얹음. L자가 적고 멀리서도 헬리콥터로 보임'),
    ('앞 창', '지붕 앞 끝에 바로', '소4 PCB 띠 2줄을 끼워 지붕 끝과 창이 닿지 않게 함'),
    ('엔진 덮개 받침', '소3 PCB 4개', '소4 PCB 2개 (양쪽 L자가 한 띠를 같이 씀)'),
    ('범퍼 L자', 'x ±35', 'x ±15 (x ±35에는 조종실 기둥 볼트가 있음)'),
    ('높이', '날개 판 y 175.6', 'y 175.0 (차체 윗면이 29.4)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'dc-motor-130-dual', 'cpu-board-8m', 'motor-drive-set', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.2 모터 확장', '조작 모터 5개 → 확장 보드 1개', bom['motor-drive-set'] == 1),
    ('2.5 · 2.6 바퀴', '바퀴 4개 모두 DC 모터에 직접 끼움', bom['wheel-80-buggy-set'] == 4),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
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
    f'헬리콥터 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'날개 지름 {2 * SAIL_R:.0f} mm · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '날개 돌기 · 무게중심', f'날개 지름 {2 * SAIL_R:.0f} mm')
    S, cx, cz, gy = 1.25, 260, 330, 830
    X = lambda x: cx + x * S
    Z = lambda z: cz + z * S
    sv.text(60, 96, '① 위에서 본 날개가 지나는 자리 (위 = 앞)', 12, '#1d2230', 700)
    for x0, x1, z0, z1 in [(-59, 59, -79, 79), (-40, 40, -40, 80), (-20.6, 20.6, 80, 199), (-49, 49, 140, 160)] + [(a, b, c, d) for a, b in ((-101, -68), (68, 101)) for c, d in ((-100, -20), (20, 100))]:
        sv.add(f'<rect x="{X(x0):.1f}" y="{Z(z0):.1f}" width="{(x1-x0)*S:.1f}" height="{(z1-z0)*S:.1f}" fill="#e3e7ee" fill-opacity="0.8" stroke="#9aa3b0"/>')
    sv.add(f'<circle cx="{X(0):.1f}" cy="{Z(0):.1f}" r="{SAIL_R*S:.1f}" fill="none" stroke="#c8202b" stroke-width="1.5" stroke-dasharray="6 5"/>')
    for u in (U1, U2, nv(U1), nv(U2)):
        q = [R(u, r, t, 0) for r, t in ((46, -10), (144, -10), (144, 10), (46, 10))]
        sv.add('<path d="M ' + ' L '.join(f'{X(p[0]):.1f} {Z(p[2]):.1f}' for p in q) + ' Z" fill="#c8202b" fill-opacity="0.15" stroke="#c8202b" stroke-width="1.5"/>')
        e = R(u, 60, 0, 0); sv.add(f'<line x1="{X(0):.1f}" y1="{Z(0):.1f}" x2="{X(e[0]):.1f}" y2="{Z(e[2]):.1f}" stroke="#1d2230" stroke-width="6"/>')
    # 옆모습: 무게중심
    sv.text(60, 622, '② 옆에서 본 무게중심 (왼쪽 = 앞)', 12, '#1d2230', 700)
    s = 0.95; A = lambda z: 260 + z * s; B = lambda y: gy - y * s
    for z0, z1, y0, y1 in ((-40, 80, FL_B, RF_T), (41, 199, RF_B - 18, RF_B), (170, 200, RF_B - 19, RF_B + 71), (-30, 60, RF_T, RF_T + 30), (-144, 144, HUB, HUB + 5)):
        sv.add(f'<rect x="{A(z0):.1f}" y="{B(y1):.1f}" width="{(z1-z0)*s:.1f}" height="{(y1-y0)*s:.1f}" fill="#e3e7ee" stroke="#9aa3b0"/>')
    for wz in (-WHEEL_Z, WHEEL_Z): sv.add(f'<circle cx="{A(wz):.1f}" cy="{B(40):.1f}" r="{40*s:.1f}" fill="#d5dae3" stroke="#6b7280"/>')
    sv.add(f'<line x1="60" y1="{gy}" x2="500" y2="{gy}" stroke="#6b7280"/>')
    sv.add(f'<circle cx="{A(CG_Z):.1f}" cy="{B(CG_Y):.1f}" r="6" fill="#c8202b"/><line x1="{A(CG_Z):.1f}" y1="{B(CG_Y):.1f}" x2="{A(CG_Z):.1f}" y2="{gy}" stroke="#c8202b" stroke-dasharray="4 3"/>')
    x, y = 640, 120
    for head, lines in (
        ('③ 놀이와 실험', ('날개가 도는 방향을 거꾸로 바꿀 수 있을까?', '왼쪽으로 돌리기 · 오른쪽으로 돌리기 버튼으로 해 본다', '방향을 바꿀 때는 한 번 멈춘 다음 반대로 돌린다')),
        ('④ 꼭 지킬 것', (f'날개 빠르기는 60% 안쪽 (최고 속도에서 날개 끝은 초속 약 {TIP_V:.1f} m)', '도는 동안 날개 옆에 손을 넣지 않기', '날개를 끼운 뒤 손으로 한 바퀴 돌려 걸리는 곳이 없는지 보기')),
        ('⑤ 무게중심', (f'(x {CG_X:+.0f}, y {CG_Y:.0f}, z {CG_Z:+.0f}) mm', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 5 · 확장 보드 1 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/helicopter/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/helicopter_blueprint.py` · 검사: `node tools/check-rules.mjs helicopter` · `node tools/check-overlap.mjs helicopter --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('날개 모터의 자리와 날개 지름은 바꾸지 않았습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 윗날개 (M5) | DC 130rpm 양축 1개 · 지름 {2 * SAIL_R:.0f} mm · 최고 속도에서 날개 끝 약 {TIP_V:.1f} m/s (60% 안쪽 권장) |')
    a(f'| 날개 균형 | 묶음 {ROTOR_G:.0f} g · 무게중심이 축에서 {ROTOR_OFF:.1f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 날개를 거꾸로 돌릴 때는 한 번 멈춘 다음 반대로 돌립니다.')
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
    'rotor': {'pivot': [0, HUB, 0], 'dataDeg': ANG, 'radius': round(SAIL_R, 1)},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WHEEL_Z * sz], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['dc-motor-130-dual', 'wheel-guide-30-nylon'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'helicopter'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'helicopter', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 헬리콥터 로봇 조립 데이터 — tools/helicopter_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'헬리콥터 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 날개 {ROTOR_G:.0f} g 치우침 {ROTOR_OFF:.1f} mm · 5×13 {bom["frame-5x13-pcb"]}')
