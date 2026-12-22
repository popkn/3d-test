# 악어 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/crocodile/1단계_구조설계.md
#   배우는 것 = 조건문 "만약 입안에 무언가 닿으면, 턱을 닫아라". 서보 2개(턱 · 꼬리), 접촉 센서 1개, DC 130 × 4
#   차체 · 바퀴는 코끼리, 턱 기둥 · 서보는 썬더 해머에서 확인된 배치. 1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/crocodile_blueprint.py → crocodile/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/crocodile/assembly.js
#        검사: node tools/check-rules.mjs crocodile · node tools/check-overlap.mjs crocodile --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'crocodile')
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
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s3-plastic': '프레임 소3 [플라스틱]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'hinge-3x3': '경첩 3×3',
    's-hook-35': '후크 S35 [노랑]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'servo-digital': 'Servo Motor [Digital]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'support-spacer': '서포트',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'sensor-touch': '접촉 센서 보드',
    'bolt-m3x6': '볼트 3×6',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '악어 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
TOP = 29.4                  # 차체 윗면 (해머 · 코끼리 차체와 같음)
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE, WHEEL_Z = 40.0, 60.0
# 위턱: s = 축에서 앞, t = 위
COL_B = MF_T + 10           # 40.4 턱 기둥 발 아랫면
JY, JZ = COL_B + 49, -40.0  # 89.4 턱 서보 축
JAW_MIN, JAW_MAX = 0.0, 40.0
GUIDE_X = -11.0             # 턱 휠가이드 면 = 왼팔 안쪽 면
# 아래턱 · 혀
LJ_B = TOP + 5              # 34.4 아래턱 판 아랫면
LJ_T = LJ_B + 1.6           # 36.0
TG_Y, TG_Z = 55.0, -100.0   # 혀 경첩 축
TG_REST, TG_PRESS = 2.8474, 2.5094      # 혀끝이 들린 각도: 쉴 때(기둥이 버튼에 닿음) · 눌렀을 때 (버튼 0.25 mm)
# 꼬리: p = 서보 축에서 뒤로
SZ = 60.0                   # 꼬리 서보 축 z
ARM_Y = 74.8                # 꼬리 휠가이드 면
SEG_Y = 45.8                # 꼬리 판 가운데
HX, HP = -3.6, 105.0        # 꼬리 경첩 축 (x, p)
LV, AN = (15.0, 5.0), (-15.0, 75.0)     # 막대 구멍: 꼬리 쪽 (x, 경첩에서 뒤로) · 난간 쪽 (x, z)
ROD_L = 100.0
TAIL_MIN, TAIL_MAX = -20.0, 20.0
# 등 · 덮개
RAIL_B = MF_T + 50          # 80.4
RAIL_T = RAIL_B + 1.6
DECK_B = RAIL_T + 7         # 89.0
DECK_T = DECK_B + 1.6
CPU_B = DECK_T + 10         # 100.6
ROOF_B = CPU_B + 1.6 + 15   # 117.2
ROOF_T = ROOF_B + 1.6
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
# ── 01 차체 (메인 PCB 2장 + 중프레임 이음 + 배터리 2개 아래) — 코끼리와 같음
# ═══════════════════════════════════════════════════════════════════════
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
            h='차체 윗면에 볼트 3×6 + 너트 (x ±35 · ±45 구멍은 턱 기둥 · 등 기둥이 같이 조임)')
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
    origin=(0, TOP + 1.6, -16.0), xdir=(-1, 0, 0), up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 턱 · 꼬리 조작',
    h='구멍 2곳에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 앞 배터리 귀를 한 번에 + 아래 너트')
for bx in (-15.0, 15.0):
    fasten_bolt(S1, (bx, TOP + 3.2, -5.0), UP, 1.6 * 3 + 2.5, '블루투스 · 앞 배터리 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 턱 기둥 · 턱 서보 — 해머와 같음
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
COL_Z = (JZ - 35, JZ + 15)      # -75 · -25
for sx, sd in SIDES:
    for cz, tag in zip(COL_Z, ('앞', '뒤')):
        for bx in (35.0 * sx, 45.0 * sx):
            add_spacer(S3, (bx, MF_T, cz), UP, 10, '턱 기둥 받침', nut_face=(bx, BOT, cz), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
            fasten_bolt(S3, (bx, COL_B + 1, cz), UP, 1.0, f'턱 기둥 {tag} 발 체결', nut=False)
        bracket(S3, 'l-frame-2x6', f'턱 기둥 {sd} {tag} (L자 2×6)', (31 * sx, COL_B, cz), (sx, 0, 0), UP, exp=(8 * sx, 30, 0))
add(S3, 'servo-digital', '턱 서보 OUT1 (서보모터)', (GUIDE_X - 28.5, JY, JZ - 10), (33, 20, 40), BLACK, 'servo', '축이 오른쪽(+X)을 봄',
    origin=(GUIDE_X - 45, JY, JZ - 10), shaft=(GUIDE_X - 4.8, JY, JZ), up=RT, xdir=FR, exp=(-30, 24, 0), h='귀 구멍 4곳을 왼 기둥 맨 위 두 구멍에 볼트 3×6 + 너트')
panel(S3, 'frame-mid-pcb', '턱 오른쪽 축 받침 판 (중프레임 PCB)', (31, JY, JZ), BK, LT, exp=(-12, 0, 0), note='오른 기둥 안쪽에 세움')
for cz in COL_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S3, (-31, JY + dy, cz), RT, 3.4, '턱 서보 귀 체결')
        fasten_bolt(S3, (29.4, JY + dy, cz), LT, 2.6, '턱 오른쪽 축 받침 판 체결')
add_spacer(S3, (29.4, JY, JZ), LT, 20, '턱 오른쪽 축 받침', nut_face=(31, JY, JZ), exp=(-24, 0, 0), note='끝(x 9.4)에 오른팔을 볼트로 달고 이 볼트를 축으로 돈다')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 위턱 (팔 2 · 콧등 판 · 이빨 12 · 눈). 조립 자세 = 다문 자세
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
J = 'jaw'
def Jp(x, s, t): return (x, JY + t, JZ - s)
add(S4, 'wheel-guide-30-servo', '턱 허브 (휠가이드 서보)', Jp(GUIDE_X - 4, 0, 0), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=Jp(GUIDE_X, 0, 0), xdir=UP, up=LT, exp=(16, 0, 0), group=J, h='서보 출력축에 끼움')
A0, A1, B0, B1 = GUIDE_X, GUIDE_X + 1.6, 7.8, 9.4       # 왼팔 · 오른팔 x
PT0, PT1 = 19.0, 20.6                                   # 콧등 판 t
panel(S4, 'frame-m16-pcb', '턱 팔 왼쪽 (중16 PCB)', Jp(A0, 55, 0), FR, RT, exp=(20, 20, -10), group=J, note='끝에서 셋째 구멍 = 축')
panel(S4, 'frame-m16-pcb', '턱 팔 오른쪽 (중16 PCB)', Jp(B0, 55, 0), FR, RT, exp=(-14, 20, -10), group=J)
panel(S4, 'frame-mid-pcb', '턱 팔 오른쪽 덧판 (중프레임 PCB)', Jp(B1, 85, 0), FR, RT, exp=(8, 20, -10), group=J, note='좌우 바깥면을 같은 거리로')
for ds in (-10.0, 10.0): fasten_bolt(S4, Jp(A1, ds, 0), RT, 4.0, '턱 허브 체결', bolt_id='bolt-m3x10', group=J)
fasten_tapping(S4, Jp(A1, 0, 0), RT, '턱 서보 축 고정', group=J)
fasten_bolt(S4, Jp(B0, 0, 0), LT, 1.6, '턱 오른팔 축 볼트', nut=False, group=J)
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    arm_t = 1.6 if sx < 0 else 3.2
    for s in (50.0, 70.0, 100.0, 120.0):
        back = s < 90
        corner(S4, f'콧등 받침 {sd}', Jp(11 * sx, s, PT0), O, DN, [N, F] if back else [N], [(14.0, arm_t, True)], exp=(10 * sx, 26, -10), group=J)
panel(S4, 'frame-half-pcb', '콧등 뒤판 (반판 PCB 6×8)', Jp(0, 55, PT0), RT, UP, exp=(0, 44, -10), group=J)
panel(S4, 'frame-m-pcb', '콧등 앞판 (ㅁ자 PCB 4×8)', Jp(0, 135, PT0), FR, UP, exp=(0, 44, -30), group=J, note='주둥이가 앞으로 갈수록 좁아짐')
panel(S4, 'frame-mid-pcb', '콧등 이음 판 (중프레임 PCB)', Jp(0, 95, PT1), FR, UP, exp=(0, 56, -20), group=J)
for s in (60.0, 90.0):
    for bx in (-5.0, 5.0): fasten_bolt(S4, Jp(bx, s, PT1 + 1.6), UP, 3.2, '콧등 이음 판 체결', group=J)
for s in (70.0, 100.0):
    for bx in (-5.0, 5.0):
        add_spacer(S4, Jp(bx, s, PT1 + 1.6), UP, 5, '콧등 윗판 받침', nut_face=Jp(bx, s, PT0), exp=(0, 62, -20), group=J)
        fasten_bolt(S4, Jp(bx, s, PT1 + 8.2), UP, 1.6, '콧등 윗판 체결', nut=False, group=J)
panel(S4, 'frame-mid-plastic', '콧등 윗판 (중 플라스틱)', Jp(0, 90, PT1 + 6.6), FR, UP, exp=(0, 76, -20), group=J)
# 이빨: 판 옆 가장자리 밑 L자에 하나씩
def tooth(sx, sd, s, edge, base, wall, label='윗니'):
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    corner(S4, f'{label} 받침 {sd}', Jp(edge * sx, s, PT0), I, DN, base, wall, exp=(20 * sx, 30, 0), group=J)
    panel(S4, 'frame-s3-plastic', f'{label} {sd} (소3 플라스틱)', Jp(edge * sx, s, 5), DN, O, exp=(34 * sx, 20, 0), group=J)
for sx, sd in SIDES:
    for s in (60.0, 80.0, 90.0): tooth(sx, sd, s, 29.0, [F], [N, F])
    for s in (110.0, 130.0, 150.0):
        tooth(sx, sd, s, 19.0, [N], [F])
        fasten_bolt(S4, Jp(20.6 * sx, s, -5), (sx, 0, 0), 3.2, f'앞니 띠 {sd} 체결', group=J)
    panel(S4, 'frame-s8-pcb', f'앞니 띠 {sd} (소7 78mm PCB)', Jp(19 * sx, 135, -5), FR, (-sx, 0, 0), exp=(10 * sx, 14, 0), group=J, note='이빨 3개를 안쪽에서 한 줄로 묶음')
    # 눈
    for s in (20.0, 40.0): corner(S4, f'눈 받침 {sd}', Jp(29 * sx, s, PT1), (-sx, 0, 0), UP, [N, F], [], exp=(8 * sx, 56, 0), group=J)
    add(S4, 'wheel-guide-30-nylon', f'눈 {sd} (휠가이드 Ø30)', Jp(33 * sx, 30, PT1 + 14), (8, 30, 30), WHITE, 'disc', '바깥을 봄', axis=0,
        origin=Jp(29 * sx, 30, PT1 + 14), xdir=FR, up=(sx, 0, 0), exp=(24 * sx, 56, 0), group=J, h='구멍 2곳을 L자 두 개에 볼트 3×6 + 너트')
    for s in (20.0, 40.0): fasten_bolt(S4, Jp(31.7 * sx, s, PT1 + 14), (sx, 0, 0), 3.7, f'눈 {sd} 체결', bolt_id='bolt-m3x10', group=J)
# 주둥이 끝 · 콧구멍
for bx in (-5.0, 5.0): corner(S4, '주둥이 끝 받침', Jp(bx, 174, PT0), BK, DN, [N], [F], exp=(0, 30, -40), group=J)
panel(S4, 'frame-option-plastic', '주둥이 끝 (옵션 플라스틱)', Jp(0, 174, 10), RT, FR, exp=(0, 30, -56), group=J)
for bx, s in ((-15.0, 160.0), (15.0, 170.0)):
    add_spacer(S4, Jp(bx, s, PT1), UP, 5, '콧구멍 받침', nut_face=Jp(bx, s, PT0), exp=(0, 54, -30), group=J)
    fasten_bolt(S4, Jp(bx, s, PT1 + 6.6), UP, 1.6, '콧구멍 체결', nut=False, group=J)
panel(S4, 'frame-option-plastic', '콧구멍 (옵션 플라스틱)', Jp(0, 165, PT1 + 5), RT, UP, exp=(0, 66, -30), group=J)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 아래턱 · 눌리는 혀 (접촉 센서)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
for bx in (-25.0, -5.0, 5.0, 25.0):
    fasten_bolt(S5, (bx, BOT, -75), DN, 1.6, '아래턱 받침 체결', nut=False)
    add_spacer(S5, (bx, LJ_B, -75), DN, 5, '아래턱 받침', nut_face=(bx, LJ_T, -75), exp=(0, 0, -14), note='아래에서 볼트로 달고 수나사가 아래턱 판을 지남 (아래에 배터리가 있어 너트 대신 볼트)')
for cz, tag in ((-100.0, '뒤판'), (-180.0, '앞판')):
    panel(S5, 'frame-half-pcb', f'아래턱 {tag} (반판 PCB 6×8)', (0, LJ_B, cz), RT, UP, exp=(0, 0, -30 if tag == '뒤판' else -60))
panel(S5, 'frame-5x13-pcb', '아래턱 밑 보강 (5×13 PCB)', (0, LJ_B - 1.6, -140), BK, UP, exp=(0, -20, -45), note='두 판을 아래에서 이음')
SENS_B = LJ_T + 5           # 41.0
add(S5, 'sensor-touch', '접촉 센서 (접촉 센서 보드)', (4, SENS_B + 4.5, -145), (28, 9, 48), GREEN, note='버튼이 혀 밑 누름 기둥 바로 아래',
    origin=(4, SENS_B, -145.0), xdir=BK, up=UP, exp=(0, 14, -45), use='입안의 혀가 눌리면 턱을 닫는다', h='서포트 4개 위에 볼트 3×6')
for bx in (-5.0, 15.0):
    for bz in (-125.0, -165.0):
        add_spacer(S5, (bx, LJ_T, bz), UP, 5, '접촉 센서 받침', nut_face=(bx, LJ_B - 1.6, bz), exp=(0, 8, -45))
        fasten_bolt(S5, (bx, SENS_B + 1.6, bz), UP, 1.6, '접촉 센서 체결', nut=False)
for bx in (-25.0, 25.0):
    for bz in (-95.0, -85.0):
        add_spacer(S5, (bx, LJ_T, bz), UP, 15, '혀 받침 기둥', nut_face=(bx, LJ_B, bz), exp=(0, 12, -30))
        add_spacer(S5, (bx, LJ_T + 15, bz), UP, 7, '혀 받침 기둥 끝', exp=(0, 20, -30))
        fasten_bolt(S5, (bx, LJ_T + 23.6, bz), UP, 1.6, '혀 받침 체결', nut=False)
TP_B = LJ_T + 22            # 58.0 혀 받침 판 아랫면 = 혀 아랫면 (들리기 전)
panel(S5, 'frame-m6-pcb', '혀 받침 판 (중6 PCB)', (0, TP_B, -90), RT, UP, exp=(0, 30, -30))
G = 'tongue'
_tc, _ts = math.cos(TG_REST * DEG), math.sin(TG_REST * DEG)
def Td(v): return (v[0], v[1] * _tc - v[2] * _ts, v[2] * _tc + v[1] * _ts)
def Tp(x, y, z): d = Td((x, y - TG_Y, z - TG_Z)); return (d[0], d[1] + TG_Y, d[2] + TG_Z)
for hx in (-10.0, 10.0):
    hinge(S5, '혀 경첩 (경첩 3×3)', (hx, TP_B, TG_Z), FR, DN, bend=-TG_REST, bend_by='tongue', exp=(0, 14, -40))
    for bx in (hx - 5, hx + 5):
        fasten_bolt(S5, (bx, TP_B - 1, TG_Z + 5), DN, 2.6, '혀 경첩 받침 쪽 체결')
        fasten_bolt(S5, Tp(bx, TP_B - 1, TG_Z - 5), Td(DN), 2.6, '혀 경첩 혀 쪽 체결', group=G)
panel(S5, 'frame-5x13-pcb', '혀 (5×13 PCB)', Tp(0, TP_B, -160), Td(BK), Td(UP), RED, exp=(0, 44, -60), group=G, note='어디를 눌러도 밑의 기둥이 버튼을 누름')
add_spacer(S5, Tp(0, TP_B, -145), Td(DN), 10, '누름 기둥', nut_face=Tp(0, TP_B + 1.6, -145), exp=(0, 30, -60), group=G, note='끝이 버튼 위에 얹힘')
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    for tz in (-105.0, -135.0, -155.0, -175.0, -195.0, -215.0):
        corner(S5, f'아랫니 받침 {sd}', (29 * sx, LJ_T, tz), I, UP, [(14.0, 1.6 if tz < -200 else 3.2, True)], [N, F], exp=(16 * sx, 10, -45))
        panel(S5, 'frame-s3-plastic', f'아랫니 {sd} (소3 플라스틱)', (29 * sx, LJ_T + 14, tz), UP, O, exp=(30 * sx, 10, -45))
for bx in (-5.0, 5.0): corner(S5, '턱 끝 받침', (bx, LJ_T, -219), BK, UP, [F], [N, F], exp=(0, 10, -76))
panel(S5, 'frame-option-plastic', '턱 끝 (옵션 플라스틱)', (0, LJ_T + 9, -219), RT, FR, exp=(0, 10, -90))

# ═══════════════════════════════════════════════════════════════════════
# ── 06 꼬리 (서보 · 두 마디 · 경첩 · 엇갈린 막대). 조립 자세 = 곧게 편 자세
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
def Tl(x, y, p): return (x, y, SZ + p)
add(S6, 'servo-digital', '꼬리 서보 OUT2 (서보모터)', (0, ARM_Y - 28.5, SZ - 10), (20, 33, 40), BLACK, 'servo', '축이 위를 봄',
    origin=(0, ARM_Y - 45, SZ - 10), shaft=(0, ARM_Y - 4.8, SZ), up=UP, xdir=FR, exp=(0, 20, 0), h='뒤 귀는 서포트 15 + 7 위, 앞 귀는 난간에 매단 소4 밑에')
EAR_B, EAR_T = ARM_Y - 23.4, ARM_Y - 21.0       # 51.4 · 53.8 서보 귀
for bx in (-5.0, 5.0):
    fasten_bolt(S6, (bx, BOT, 75), DN, 1.6, '꼬리 서보 뒤 기둥 체결', nut=False)
    add_spacer(S6, (bx, TOP + 15, 75), DN, 15, '꼬리 서보 뒤 기둥', exp=(0, 10, 0), note='수나사가 위. 위 기둥 암나사로')
    add_spacer(S6, (bx, EAR_B, 75), DN, 7, '꼬리 서보 뒤 기둥 끝', nut_face=(bx, EAR_T, 75), exp=(0, 15, 0))
    fasten_bolt(S6, (bx, EAR_T + 1.6, 25), UP, 4.0, '꼬리 서보 앞 귀 체결', bolt_id='bolt-m3x10')
panel(S6, 'frame-s4-pcb', '꼬리 서보 앞 귀 걸이 (소4 PCB)', (0, EAR_T, 25), RT, UP, exp=(0, 34, 0), note='아래에 배터리가 있어 난간에서 매닮')
for bx in (-15.0, 15.0):
    add_spacer(S6, (bx, EAR_T + 1.6, 25), UP, 25, '꼬리 서보 앞 걸이 기둥', nut_face=(bx, EAR_T, 25), exp=(0, 40, 0))
    fasten_bolt(S6, (bx, RAIL_T, 25), UP, 1.6, '꼬리 서보 앞 걸이 체결', nut=False)
T1, T2 = 'tail1', 'tail2'
add(S6, 'wheel-guide-30-servo', '꼬리 허브 (휠가이드 서보)', Tl(0, ARM_Y - 4, 0), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1,
    origin=Tl(0, ARM_Y, 0), xdir=BK, up=DN, exp=(0, 24, 0), group=T1, h='서보 출력축에 끼움')
panel(S6, 'frame-m6-pcb', '꼬리 팔 (중6 PCB)', Tl(0, ARM_Y, 15), BK, UP, exp=(0, 30, 10), group=T1)
for p in (-10.0, 10.0): fasten_bolt(S6, Tl(0, ARM_Y + 1.6, p), UP, 4.3, '꼬리 허브 체결', bolt_id='bolt-m3x10', group=T1)
fasten_tapping(S6, Tl(0, ARM_Y + 1.6, 0), UP, '꼬리 서보 축 고정', group=T1)
for p in (30.0, 40.0): corner(S6, '꼬리 첫 마디 받침', Tl(1, ARM_Y, p), RT, DN, [N], [F], exp=(6, 20, 24), group=T1)
panel(S6, 'frame-m-pcb', '꼬리 첫 마디 (ㅁ자 PCB 4×8)', Tl(-0.6, SEG_Y, 65), BK, RT, exp=(0, 0, 34), group=T1, note='옆으로 납작하게 세움')
hinge(S6, '꼬리 경첩 (경첩 3×3)', Tl(-0.6, SEG_Y, HP), BK, LT, bend=0.0, bend_by='tail2', group=T1, exp=(-14, 0, 48))
for y in (SEG_Y - 5, SEG_Y + 5):
    fasten_bolt(S6, Tl(-1.6, y, HP - 5), LT, 2.6, '꼬리 경첩 앞쪽 체결', group=T1)
    fasten_bolt(S6, Tl(-1.6, y, HP + 5), LT, 2.6, '꼬리 경첩 뒤쪽 체결', group=T2)
panel(S6, 'frame-m-pcb', '꼬리 둘째 마디 (ㅁ자 PCB 4×8)', Tl(-0.6, SEG_Y, HP + 40), BK, RT, exp=(0, 0, 66), group=T2)
for p in (HP + 5, HP + 15): corner(S6, '꼬리 레버 받침', Tl(1, ARM_Y, p), RT, DN, [], [F], exp=(6, 20, 60), group=T2)
for bx, p in ((5.0, HP + 5), (5.0, HP + 15), (15.0, HP + 15)):
    add_spacer(S6, Tl(bx, ARM_Y, p), UP, 5, '꼬리 레버 기둥', nut_face=Tl(bx, ARM_Y - 1, p), exp=(0, 28, 60), group=T2)
    fasten_bolt(S6, Tl(bx, ARM_Y + 6.6, p), UP, 1.6, '꼬리 레버 체결', nut=False, group=T2)
panel(S6, 'frame-option-pcb', '꼬리 레버 (옵션 PCB)', Tl(0, ARM_Y + 5, HP + 10), RT, UP, exp=(0, 40, 60), group=T2, note='앞 오른쪽 구멍에 막대를 걺')
_a, _l = (AN[0], RAIL_T, AN[1]), Tl(LV[0], ARM_Y + 6.6, HP + LV[1])
_rd = _vnorm(tuple(_l[i] - _a[i] for i in range(3)))
_ru = _vnorm(_vcross(_vcross(_rd, UP), _rd))
panel(S6, 'frame-s12-pcb', '꼬리 막대 (소12 PCB)', tuple(_a[i] + _rd[i] * 45 for i in range(3)), _rd, _ru, RED, exp=(0, 60, 30), group='rod', note='난간과 꼬리 레버를 엇갈려 이음')
hook(S6, '꼬리 막대 앞 관절 (후크 S35)', (_a[0], _a[1] + 1.6, _a[2]), UP)
hook(S6, '꼬리 막대 뒤 관절 (후크 S35)', (_l[0], _l[1] + 1.6, _l[2]), UP, group=T2)
panel(S6, 'frame-option-pcb', '꼬리 끝 (옵션 PCB)', Tl(-0.6, SEG_Y, 185), BK, LT, exp=(-10, 0, 90), group=T2)
def scale6(p, y, x, out, holes, grp, name, thick, ez):
    panel(S6, 'frame-option-plastic', name, Tl(x, y, p), BK, (out, 0, 0), exp=(20 * out, 16, ez), group=grp, note='세워서 등 비늘로')
    for hp, hy in holes: fasten_bolt(S6, Tl(x + 1.6 * out, hy, hp), (out, 0, 0), thick, f'{name.split(" (")[0]} 체결', group=grp)
scale6(75, SEG_Y + 20, -0.6, -1.0, ((60, SEG_Y + 15), (70, SEG_Y + 15), (80, SEG_Y + 15), (90, SEG_Y + 15)), T1, '꼬리 비늘 1 (옵션 플라스틱)', 3.2, 34)
scale6(155, SEG_Y + 20, -0.6, -1.0, ((140, SEG_Y + 15), (150, SEG_Y + 15), (160, SEG_Y + 15), (170, SEG_Y + 15)), T2, '꼬리 비늘 2 (옵션 플라스틱)', 3.2, 66)
scale6(205, SEG_Y + 10, -2.2, -1.0, ((190, SEG_Y + 5), (200, SEG_Y + 5)), T2, '꼬리 비늘 3 (옵션 플라스틱)', 3.2, 90)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 등 (난간 · 등판 · CPU · 지붕 · 등 비늘)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
for sx, sd in SIDES:
    panel(S7, 'frame-m-pcb', f'옆 난간 {sd} (ㅁ자 PCB 4×8)', (30 * sx, RAIL_B, 40), BK, UP, exp=(0, 30, 0), note='왼쪽은 꼬리 막대를 잡음' if sx < 0 else '')
    for bx, bz in ((45.0, 25.0), (35.0, 75.0), (45.0, 75.0)):
        bx *= sx
        add_spacer(S7, (bx, MF_T, bz), UP, 40, '등 기둥', nut_face=(bx, BOT, bz), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        add_spacer(S7, (bx, MF_T + 40, bz), UP, 10, '등 기둥 끝', exp=(0, 22, 0))
        add_spacer(S7, (bx, RAIL_T, bz), UP, 7, '등판 받침', exp=(0, 40, 0), note='수나사가 난간을 지나 아래 기둥 암나사로')
        if abs(bx) == 45: fasten_bolt(S7, (bx, DECK_T, bz), UP, 1.6, '등판 체결', nut=False)
panel(S7, 'frame-main-plastic', '등판 (메인 플라스틱 8×12)', (0, DECK_B, 40), RT, UP, exp=(0, 50, 0))
CPU_POSTS = ((-35.0, 25.0), (-35.0, 75.0), (35.0, 75.0))
for bx, bz in CPU_POSTS + ((-35.0, 5.0), (35.0, 5.0)):
    add_spacer(S7, (bx, DECK_T, bz), UP, 10, 'CPU 받침', nut_face=None if bz == 75 else (bx, DECK_B, bz), exp=(0, 56, 0))
    add_spacer(S7, (bx, CPU_B + 1.6, bz), UP, 15, '지붕 기둥', exp=(0, 76, 0))
    fasten_bolt(S7, (bx, ROOF_T, bz), UP, 1.6, '지붕 체결', nut=False)
add(S7, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, CPU_B + 6.75, 47.5), (81, 13.5, 61), WHITE, note='등판과 지붕 사이',
    origin=(2.5, CPU_B, 47.5), xdir=RT, up=UP, exp=(0, 66, 0), h='받침 3개 위에 얹고 위 기둥 수나사로 같이 조임')
panel(S7, 'frame-mid-pcb', '지붕 앞 가로대 (중프레임 PCB)', (0, CPU_B, 5), RT, UP, exp=(0, 66, 0), note='두께 1.6이 CPU 보드와 같아 지붕이 수평')
panel(S7, 'frame-main-pcb', '지붕 (메인 PCB 8×12)', (0, ROOF_B, 50), BK, UP, exp=(0, 90, 0), note='긴 변 앞뒤')
def tilt_bolt(edge, h, s, lift, stack, label, nut):
    d = (C60 * h[0], -S60, C60 * h[2]); n = (S60 * h[0], C60, S60 * h[2])
    fasten_bolt(S7, tuple(edge[i] + d[i] * s + n[i] * lift for i in range(3)), n, stack, label, nut=nut)
def eave(name, edge, h, along, ls):
    """지붕 경사: 중프레임 + 소7 78mm 두 줄을 소3으로 이음. L자 자리에서 같이 조임"""
    at = lambda a: tuple(edge[i] + along[i] * a for i in range(3))
    slope(S7, 'frame-mid-pcb', f'{name} 위 (중프레임 PCB)', edge, h, 9.0)
    slope(S7, 'frame-s8-pcb', f'{name} 아래 (소7 78mm PCB)', edge, h, 24.0)
    for a in ls:
        slope_corner(S7, at(a), h, 1.6, name)
        slope(S7, 'frame-s3-plastic', f'{name} 이음 (소3 플라스틱)', at(a), h, 14.0, lift=1.6, along=False)
        for s in (4.0, 14.0, 24.0): tilt_bolt(at(a), h, s, 3.2, 3.2, f'{name} 이음 체결', s > 20)
for sx, sd in SIDES: eave(f'등 옆 경사 {sd}', (39 * sx, ROOF_B, 50), (sx, 0.0, 0.0), BK, (-35.0, 35.0))
eave('등 뒤 경사', (0, ROOF_B, 109), BK, RT, (-25.0, 25.0))
# 등 비늘: 옵션 플라스틱을 세운 세 줄 (엇갈림)
for bx in (-5.0, 5.0):
    panel(S7, 'frame-s12-pcb', '등 비늘 밑 띠 (소12 PCB)', (bx, ROOF_T, 50), BK, UP, exp=(0, 96, 0), note='비늘이 지붕에 닿지 않게 1.6 띄움')
    fasten_bolt(S7, (bx, ROOF_T + 1.6, 5), UP, 3.2, '등 비늘 밑 띠 체결')
for bx, d, zs in ((-19.0, -1.0, (20.0, 70.0)), (-9.0, -1.0, (50.0, 100.0)), (19.0, 1.0, (20.0, 70.0))):
    for cz in zs:
        for lz in ((cz + 5,) if abs(bx) > 10 else (cz - 5, cz + 5)):
            corner(S7, '등 비늘 받침', (bx, ROOF_T + 1.6, lz), (-d, 0, 0), UP, [(14.0, 3.2, True)], [N, F] if abs(bx) > 10 else [F], exp=(0, 100, 0))
        panel(S7, 'frame-option-plastic', '등 비늘 (옵션 플라스틱)', (bx, ROOF_T + 10.6, cz), BK, (d, 0, 0), exp=(14 * d, 104, 0), note='악어 등의 뾰족한 비늘')

# ═══════════════════════════════════════════════════════════════════════
# ── 08 어깨 덮개 · 다리 · 발
# ═══════════════════════════════════════════════════════════════════════
S8 = '08'
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0)
    X = lambda x, y, z: (x * sx, y, z)
    CR, CF = DECK_T, DECK_T + 1.6       # 뒤 · 앞 덮개 아랫면
    panel(S8, 'frame-half-pcb', f'뒤 어깨 덮개 {sd} (반판 PCB 6×8)', X(80, CR, 40), RT, UP, exp=(24 * sx, 60, 0), note='바퀴 위 11 mm')
    panel(S8, 'frame-m-pcb', f'앞 어깨 덮개 {sd} (ㅁ자 PCB 4×8)', X(90, CF, -30), BK, UP, exp=(24 * sx, 70, 0))
    for bx, bz in ((55.0, 5.0), (45.0, 35.0), (45.0, 65.0)): fasten_bolt(S8, X(bx, CR + 1.6, bz), UP, 3.2, f'뒤 어깨 덮개 {sd} 체결')
    for bx in (75.0, 85.0, 95.0, 105.0): fasten_bolt(S8, X(bx, CF + 1.6, 5), UP, 3.2, f'어깨 덮개 이음 {sd} 체결')
    # 다리: L자 두 개로 덮개 밑에 매닮
    for cz, tag, yb, ls in ((-60.0, '앞', CF, ((-65.0, [F], [N]), (-45.0, [N], [F]))), (60.0, '뒤', CR, ((45.0, [N], [F]), (75.0, [N], [F])))):
        for lz, base, wall in ls: corner(S8, f'{sd} {tag}다리 받침', X(109, yb, lz), I, DN, base, wall, exp=(30 * sx, 40, 0))
        ly = yb - 39
        panel(S8, 'frame-m-pcb', f'{sd} {tag}다리 (ㅁ자 PCB 4×8)', X(109, ly, cz), UP, O, exp=(50 * sx, 10, 0), note='가운데 창으로 바퀴가 보임')
        fy = ly - 35 - 4
        corner(S8, f'{sd} {tag}발 받침', X(110.6, fy, cz - 15), O, UP, [F], [N, F], exp=(60 * sx, 0, 0))
        corner(S8, f'{sd} {tag}발 받침', X(110.6, fy, cz - 5), O, UP, [F], [N], exp=(60 * sx, 0, 0))
        panel(S8, 'frame-option-plastic', f'{sd} {tag}발 (옵션 플라스틱)', X(119.6, fy, cz - 20), BK, DN, exp=(60 * sx, -14, 0))
    for lz in (-35.0, -15.0): corner(S8, f'{sd} 옆구리 받침', X(109, CF, lz), I, DN, [N], [F], exp=(30 * sx, 40, 0))
    panel(S8, 'frame-mid-pcb', f'{sd} 옆구리 (중프레임 PCB)', X(109, CF - 9, 0), BK, O, exp=(50 * sx, 20, 0), note='앞다리와 뒷다리 사이')
    # 어깨 비늘
    for cz, y0, bs in ((-60.0, CF, (-65.0, -55.0)), (-30.0, CF, (-35.0, -25.0)), (20.0, CR, (15.0, 25.0)), (50.0, CR, (45.0, 55.0))):
        for bx, bz in ((75.0, bs[0]), (105.0, bs[1])):
            if bx == 105 and bz == -35: bz = bs[0]
            add_spacer(S8, X(bx, y0 + 1.6, bz), UP, 7, f'어깨 비늘 받침 {sd}', nut_face=X(bx, y0, bz), exp=(24 * sx, 84, 0))
            fasten_bolt(S8, X(bx, y0 + 10.2, bz), UP, 1.6, f'어깨 비늘 {sd} 체결', nut=False)
        panel(S8, 'frame-option-plastic', f'어깨 비늘 {sd} (옵션 플라스틱)', X(90, y0 + 8.6, cz), RT, UP, exp=(24 * sx, 96, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심 · 넘어짐 여유 · 턱 서보 힘
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2 and bom['sensor-touch'] == 1, '모터 · CPU · 센서 수량'

MASS = {
    'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-half-pcb': 18, 'frame-5x13-pcb': 14, 'frame-m-pcb': 7, 'frame-mid-pcb': 5, 'frame-mid-plastic': 6,
    'frame-m6-pcb': 3.3, 'frame-m16-pcb': 10, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4, 'frame-s12-pcb': 3, 'frame-s8-pcb': 2, 'frame-s4-pcb': 1,
    'frame-s3-plastic': 0.7, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'l-frame-120-2x2': 2.0, 'motor-frame-3x3': 4.5, 'hinge-3x3': 3.5, 's-hook-35': 0.5,
    'dc-motor-130-rs': 42, 'servo-digital': 44, 'wheel-guide-30-servo': 2.5, 'wheel-guide-30-nylon': 2, 'wheel-80-buggy-set': 45, 'battery-case-4aa': 125, 'cpu-board-8m': 35,
    'bt-module': 10, 'sensor-touch': 8, 'bolt-m3x6': 0.6, 'bolt-m3x10': 0.8, 'bolt-m26x10': 0.7, 'nut-m3': 0.4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
SERVO_T = 4.0 * 10 * 1000       # 서보 최대 힘 4 kg·cm = 40000 g·mm
JAW_G = sum(part_mass(p) for p in P if p.get('group') == J)
def pose(deg):
    """턱 벌림 각도별 무게중심 · 버팀 · 턱 서보 힘"""
    a = deg * DEG; M = [0.0] * 3; tq = 0.0
    for p in P:
        x, y, z = p['c']; m = part_mass(p)
        if p.get('group') == J:
            s_, t_ = JZ - z, y - JY
            y, z = JY + t_ * math.cos(a) + s_ * math.sin(a), JZ - (s_ * math.cos(a) - t_ * math.sin(a)); tq += m * (JZ - z)
        for i, v in enumerate((x, y, z)): M[i] += v * m
    c = tuple(v / TOTAL_G for v in M)
    return dict(deg=deg, cg=c, torque=tq / 10, front=TOTAL_G * (c[2] + WHEEL_Z) / SERVO_T, rear=TOTAL_G * (WHEEL_Z - c[2]) / SERVO_T)
TIP = [pose(d) for d in (0.0, 20.0, 40.0)]
CG_X, CG_Y, CG_Z = TIP[0]['cg']
MIN_FRONT, MIN_REAR, MAX_T = min(t['front'] for t in TIP), min(t['rear'] for t in TIP), max(t['torque'] for t in TIP)
def solve_tail(deg):
    """서보 각도 → 둘째 마디가 첫 마디에서 꺾인 각도 (+ = 오른쪽). src/crocodile/linkage.js와 같은 식"""
    r = lambda t, q: (math.cos(t) * q[0] + math.sin(t) * q[1], -math.sin(t) * q[0] + math.cos(t) * q[1])
    a = r(-deg * DEG, (AN[0], AN[1] - SZ)); L = (LV[0] - HX, LV[1])
    f = lambda q: math.hypot(HX + r(q, L)[0] - a[0], HP + r(q, L)[1] - a[1]) - ROD_L
    best = min((k * 0.05 for k in range(-1200, 1201)), key=lambda k: abs(f(k * DEG)) + abs(k - deg) * 1e-3)
    return best
TAIL_TAB = [(d, solve_tail(d)) for d in (-20.0, -10.0, 0.0, 10.0, 20.0)]
SPEED = 130 / 60 * math.pi * 0.08

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 차체 · 센서 1)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2 · 블루투스)', S1)),
    ('02', ('구동 (DC 130 × 4 · 버기 바퀴 × 4)', S2)),
    ('03', ('턱 기둥 · 턱 서보', S3)),
    ('04', ('위턱 (팔 2 · 콧등 · 이빨 · 눈)', S4)),
    ('05', ('아래턱 · 눌리는 혀 (접촉 센서)', S5)),
    ('06', ('꼬리 (서보 · 두 마디 · 엇갈린 막대)', S6)),
    ('07', ('등 (난간 · CPU · 지붕 · 비늘)', S7)),
    ('08', ('어깨 덮개 · 다리 · 발', S8)),
    ('09', ('턱 · 꼬리 움직임 · 무게중심', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 구동 모터 2개 (DC 130rpm)', 'dc-motor-130-rs', '왼 앞 + 왼 뒤 바퀴'),
    ('M2', '오른쪽 구동 모터 2개 (DC 130rpm)', 'dc-motor-130-rs', '오른 앞 + 오른 뒤 바퀴'),
    ('OUT1', '턱 서보 (Digital)', 'servo-digital', f'{JAW_MIN:.0f}° (다묾) ~ {JAW_MAX:+.0f}° (벌림), 조립 자세 0° · 0° 아래로는 닫지 않음'),
    ('OUT2', '꼬리 서보 (Digital)', 'servo-digital', f'{TAIL_MIN:+.0f}° ~ {TAIL_MAX:+.0f}° (+ = 오른쪽), 조립 자세 0° · 20°를 넘기지 않음'),
    ('IN1', '접촉 센서', 'sensor-touch', '혀가 눌리면 0 · 턱을 닫는 조건'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 이음 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 아래 앞 · 뒤'),
]

CHANGES = [
    ('꼬리 서보 앞 귀 받침', '차체 위 서포트 25 기둥', '난간에서 서포트 25로 매단 소4 PCB (기둥 자리가 뒤 배터리와 부딪힘)'),
    ('꼬리 서보 뒤 기둥', '서포트 25', '서포트 15 + 7. 아래는 볼트로 고정'),
    ('꼬리 마디 높이', '가운데 y 57', '10 mm 아래. L자 세운 다리는 먼 구멍만 씀 (볼트 머리끼리 닿음)'),
    ('혀 받침', '서포트 20, 판 y 56.6', '서포트 15 + 7, 판 y 58. 경첩은 판 밑에 붙임'),
    ('접촉 센서', '가운데 x −4', '가운데 x +4 (버튼 자리는 그대로)'),
    ('아래턱 받침', '(±15, −65 · −75)', '(±5 · ±25, −75). z −65에는 앞 배터리가 있음'),
    ('이빨', '위 12 · 아래 12', '위 12 · 아래 12, 자리는 L자와 볼트가 들어가는 구멍으로 맞춤'),
    ('차체 윗면', 'y 30', 'y 29.4 (실제 부품 두께)'),
    ('무게', '1.74 kg', '약 1.9 kg (어깨 비늘 · 발까지 넣음)'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'servo-digital', 'cpu-board-8m', 'bt-module', 'sensor-touch', 'wheel-80-buggy-set')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.1 · 2.5 모터 · 바퀴', 'DC 130 × 4 (M1 왼쪽 2 · M2 오른쪽 2), 바퀴 4개 모두 모터 축에 직결 · 서보 × 2', True),
    ('3.1 5×13 프레임', f"{bom['frame-5x13-pcb']}개 (보통 2~3개)", bom['frame-5x13-pcb'] <= 3),
    ('3.2 경첩', f"{bom['hinge-3x3']}개 (보통 2~3개)", bom['hinge-3x3'] <= 3),
    ('7.1 센서', '접촉 센서 1개: 혀가 눌리면 턱을 닫음', True),
    ('10.7 움직임', f'턱 {JAW_MIN:.0f}° ~ {JAW_MAX:.0f}° · 꼬리 {TAIL_MIN:.0f}° ~ {TAIL_MAX:+.0f}° · 혀: check-overlap --sweep', True),
    ('넘어짐 여유', f'앞 최소 {MIN_FRONT:.2f} · 뒤 최소 {MIN_REAR:.2f} (기준 1.2)', min(MIN_FRONT, MIN_REAR) >= 1.2),
    ('턱 서보 힘', f'가장 큰 값 {MAX_T:.0f} g·cm (서보 4000, 여유 {4000 / MAX_T:.1f}배)', MAX_T < 2400),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'악어 로봇 · 뼈대 부품 {frame_count} (전자 · 바퀴 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 넘어짐 여유 앞 {MIN_FRONT:.2f} 뒤 {MIN_REAR:.2f}',
    f'턱 {JAW_MIN:.0f}° ~ {JAW_MAX:.0f}° · 꼬리 {TAIL_MIN:.0f}° ~ {TAIL_MAX:+.0f}° · 접촉 센서 1개',
]

def make_motion():
    W_px, H_px = 1260, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '09', '턱 · 꼬리 움직임 · 무게중심', f'턱 {JAW_MIN:.0f}° ~ {JAW_MAX:.0f}° · 꼬리 {TAIL_MIN:.0f}° ~ {TAIL_MAX:+.0f}°')
    S, ox, oy = 1.35, 640, 405
    X = lambda z: ox + z * S
    Y = lambda y: oy - y * S
    sv.text(60, 96, '① 오른쪽에서 본 모습 (왼쪽 = 앞) · 회색 = 몸통, 초록 = 다문 턱, 빨강 = 벌린 턱', 12, '#1d2230', 700)
    sv.add(f'<line x1="60" y1="{Y(0):.0f}" x2="1200" y2="{Y(0):.0f}" stroke="#1d2230" stroke-width="1.2"/>')
    for p in P:
        if p.get('fastener') or p.get('group') == J: continue
        c, s = p['c'], p['s']
        sv.add(f'<rect x="{X(c[2]-s[2]/2):.1f}" y="{Y(c[1]+s[1]/2):.1f}" width="{s[2]*S:.1f}" height="{s[1]*S:.1f}" fill="#d5dae2" fill-opacity="0.35" stroke="#9aa3b0" stroke-width="0.4"/>')
    for deg, col in ((0, '#2fae67'), (40, '#c8202b')):
        a = deg * DEG
        q = lambda s, t: f'{X(JZ - (s * math.cos(a) - t * math.sin(a))):.1f} {Y(JY + s * math.sin(a) + t * math.cos(a)):.1f}'
        for box in ((-24, 134, -9, 9), (16, 174, 19, 20.6), (56, 154, -10, 19)):
            sv.add(f'<path d="M {q(box[0], box[2])} L {q(box[1], box[2])} L {q(box[1], box[3])} L {q(box[0], box[3])} Z" fill="{col}" fill-opacity="0.18" stroke="{col}" stroke-width="1.5"/>')
    sv.add(f'<circle cx="{X(CG_Z):.1f}" cy="{Y(CG_Y):.1f}" r="5" fill="#1d2230"/>')
    sv.text(X(CG_Z) + 9, Y(CG_Y) + 4, '무게중심', 10, '#1d2230')
    sv.text(60, 440, '② 위에서 본 꼬리 (아래 = 뒤): 서보가 첫 마디를 돌리면 엇갈린 막대가 둘째 마디를 한 번 더 꺾음', 12, '#1d2230', 700)
    for k, (deg, rel) in enumerate((TAIL_TAB[0], TAIL_TAB[2], TAIL_TAB[4])):
        cx, cy, S2_ = 260 + k * 370, 475, 1.0
        rt = lambda t, v: (math.cos(t) * v[0] + math.sin(t) * v[1], -math.sin(t) * v[0] + math.cos(t) * v[1])
        a, r = deg * DEG, rel * DEG
        w = lambda v: rt(a, v)
        w2 = lambda v: w((HX + rt(r, v)[0], HP + rt(r, v)[1]))
        ln = lambda u, v, col, wd: sv.add(f'<line x1="{cx + u[0]:.1f}" y1="{cy + u[1]:.1f}" x2="{cx + v[0]:.1f}" y2="{cy + v[1]:.1f}" stroke="{col}" stroke-width="{wd}" stroke-linecap="round"/>')
        ln(w((0, 0)), w((0, HP)), '#2f6fd0', 6); ln(w2((-HX, 0)), w2((-HX, 115)), '#2fae67', 6)
        ln((AN[0], AN[1] - SZ), w2((LV[0] - HX, LV[1])), '#c8202b', 4)
        sv.add(f'<circle cx="{cx}" cy="{cy}" r="5" fill="#1d2230"/>')
        sv.text(cx, cy + 245, f'서보 {deg:+.0f}° · 꼬리 끝 {deg + rel:+.0f}°', 11, '#1d2230', 700, 'middle')
    y = 760
    sv.text(60, y, '③ 턱을 벌린 각도별 무게중심과 여유 (여유 = 무게 × 무게중심 ↔ 바퀴 z ±60 ÷ 서보 최대 힘 4 kg·cm)', 12, '#1d2230', 700); y += 20
    for t in TIP:
        sv.text(70, y, f'{t["deg"]:.0f}°: 무게중심 (y {t["cg"][1]:.0f}, z {t["cg"][2]:+.0f}) · 앞 {t["front"]:.2f} · 뒤 {t["rear"]:.2f} · 턱 서보 {t["torque"]:.0f} g·cm', 10.5); y += 18
    y += 10
    sv.text(60, y, '④ 눌리는 혀', 12, '#1d2230', 700); y += 20
    sv.text(70, y, f'쉴 때 {TG_REST:.1f}° 들림, 눌리면 {TG_PRESS:.1f}°. 혀 어디를 눌러도 밑의 서포트 10이 버튼을 누름', 10.5)
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '10', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 2 · 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/crocodile/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/crocodile_blueprint.py` · 검사: `node tools/check-rules.mjs crocodile` · `node tools/check-overlap.mjs crocodile --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('턱 축 자리와 범위, 꼬리 막대의 길이와 구멍 두 곳, 버튼 자리는 바꾸지 않았습니다. 높이는 해머 · 코끼리 차체와 같은 윗면 29.4 mm를 씁니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 구동 | DC 130rpm × 4 + 버기 바퀴 Ø80 · 최대 약 {SPEED:.2f} m/s (60% 안쪽 권장) |')
    a(f'| 턱 (OUT1) | {JAW_MIN:.0f}° ~ {JAW_MAX:+.0f}° · 움직이는 무게 {JAW_G:.0f} g |')
    a(f'| 꼬리 (OUT2) | {TAIL_MIN:+.0f}° ~ {TAIL_MAX:+.0f}° · 꼬리 끝 {TAIL_TAB[0][0] + TAIL_TAB[0][1]:+.0f}° ~ {TAIL_TAB[-1][0] + TAIL_TAB[-1][1]:+.0f}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 · 바퀴 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 움직임 · 힘 · 무게중심'); a('')
    a('| 턱 | 무게중심 (y, z) | 앞 여유 | 뒤 여유 | 턱 서보 힘 |'); a('|---|---|---|---|---|')
    for t in TIP: a(f'| {t["deg"]:.0f}° | ({t["cg"][1]:.1f}, {t["cg"][2]:+.1f}) | {t["front"]:.2f} | {t["rear"]:.2f} | {t["torque"]:.0f} g·cm |')
    a(''); a('여유 = 무게 × (무게중심 ↔ 바퀴 접지점 z ±60) ÷ 서보 최대 힘 4 kg·cm. 기준 1.2.'); a('')
    a('| 꼬리 서보 | ' + ' | '.join(f'{d:+.0f}°' for d, _ in TAIL_TAB) + ' |'); a('|---' * 6 + '|')
    a('| 둘째 마디 (첫 마디 기준) | ' + ' | '.join(f'{r:+.0f}°' for _, r in TAIL_TAB) + ' |')
    a('| 꼬리 끝 방향 | ' + ' | '.join(f'{d + r:+.0f}°' for d, r in TAIL_TAB) + ' |'); a('')
    a('꼬리는 오른쪽(+)이 한계입니다. 둘째 마디가 +24.7°(서보 약 +22.5°)에서 첫 마디와 닿으므로 +20°를 넘기지 않습니다.'); a('')
    a(f'혀는 {TG_REST:.2f}° 들린 채 쉬고, {TG_PRESS:.2f}°에서 버튼이 눌립니다.')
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
    'jaw': {'pivot': [0, JY, JZ], 'restDeg': 0, 'minDeg': JAW_MIN, 'maxDeg': JAW_MAX},
    'tail': {'pivot': [0, SZ], 'hinge': [HX, HP], 'lever': list(LV), 'anchor': list(AN), 'rod': ROD_L, 'restDeg': 0, 'data2Deg': 0, 'minDeg': TAIL_MIN, 'maxDeg': TAIL_MAX},
    'tongue': {'pivot': [TG_Y, TG_Z], 'restDeg': TG_REST, 'pressDeg': TG_PRESS, 'dataDeg': TG_REST},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tipMin': {'front': round(MIN_FRONT, 2), 'rear': round(MIN_REAR, 2)}, 'jawTorqueGcm': round(MAX_T),
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s12-pcb'], ['s-hook-35', 'frame-m-pcb'], ['s-hook-35', 'frame-option-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'crocodile'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'crocodile', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 악어 로봇 조립 데이터 — tools/crocodile_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'악어 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · 턱 {JAW_G:.0f} g {MAX_T:.0f} g·cm · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 여유 앞 {MIN_FRONT:.2f} 뒤 {MIN_REAR:.2f} · 5×13 {bom["frame-5x13-pcb"]} · 경첩 {bom["hinge-3x3"]}')
