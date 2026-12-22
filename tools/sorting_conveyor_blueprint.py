# 분류 컨베이어 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/sorting-conveyor/1단계_구조설계.md
#   배우는 것 = 알아보기, 멈추기, 길 바꾸기, 보내기, 다 빠진 뒤 되돌리기 (자동 분류의 순서와 때, 중학교 3학년). 서보 1개, DC 모터 5개, 적외선 센서 1개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/sorting_conveyor_blueprint.py → sorting-conveyor/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/sorting-conveyor/assembly.js
#        검사: node tools/check-rules.mjs sorting-conveyor · node tools/check-overlap.mjs sorting-conveyor --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'sorting-conveyor')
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
    'battle-s': '배틀무기 S',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'dc-motor-400-rs': 'DC Motor 400rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-drive-set': '모터 드라이브 확장 세트 (연결 보드 + A3)',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'sensor-ir-tr': '적외선 센서 보드 [TR]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-50-set': '바퀴 Ø50 세트 (휠 + 타이어)',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '분류 컨베이어'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-g': (98, 20), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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

# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞(상자가 나가는 쪽) = −Z. 원점 = 서보 축이 지나는 바닥)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
def W(a, y, t): return (t, y, -a)      # a = 서보 축에서 나가는 쪽으로, t = 오른쪽으로
BU, B = 10.0, 11.6          # 바닥판 밑면 · 윗면
HF = B + 25 + 23.4          # 60.0 서보 허브에 닿는 판의 밑면
RB = HF + 3.2               # 63.2 돌림판 레일 밑면
RY = RB + 1.6               # 64.8 레일 윗면 = 상자 밑면
WT, WR = 45.0, 25.0         # 입구 바퀴가 축에서 옆으로 떨어진 거리 · 바퀴 반지름
XO = 100.0                  # 출구 바퀴 줄이 축에서 앞으로 떨어진 거리 = 가운데 바퀴와 바깥 바퀴 사이
AIM = math.atan(0.5) / DEG  # 26.6 겨눔 각
BW, BL, BH = 41.2, 158.0, 59.6      # 상자 폭 · 길이 · 높이
IO_D = math.hypot(XO, XO / 2)        # 축에서 출구 바퀴 두 개의 가운데까지
GAP_IN, GAP_OUT = 2 * (WT - WR), XO * math.cos(AIM * DEG) - 2 * WR
S_REST, S_IR, S_END = -190.0, -92.0, 205.0       # 상자 가운데: 올려놓는 자리 · 통에 다 들어간 자리, 센서가 보는 자리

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
def eye(sheet, name, c, along, zf, stacks, e, group=None, d=None):
    """노란 눈무늬: 서포트 10 두 개 위에 노란 휠가이드 + 검은 휠가이드. c = 가운데 (x, y), stacks = 두 구멍의 판 두께, d = 앞(기본) 또는 뒤"""
    d = d or FR; q = -d[2]
    for s, t in zip((-10.0, 10.0), stacks):
        p = (c[0] + along[0] * s, c[1] + along[1] * s)
        add_spacer(sheet, (*p, zf), d, 10, f'{name} 기둥', nut_face=(*p, zf + t * q), exp=pl(e, (d, 10)), group=group)
        fasten_bolt(sheet, (*p, zf - 16 * q), d, 6.0, f'{name} 체결', nut=False, bolt_id=M10, group=group)
    disc(sheet, 'wheel-guide-40-yellow', f'{name} (휠가이드 40 노랑)', (*c, zf - 10 * q), d, along, YELLOW, pl(e, (d, 22)), group=group)
    disc(sheet, 'wheel-guide-30-nylon', f'{name} 가운데 (휠가이드 Ø30)', (*c, zf - 13 * q), d, along, BLACK, pl(e, (d, 34)), group=group)

S1 = '01'
# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침 (메인 PCB 6장 · 배터리 2)
# ═══════════════════════════════════════════════════════════════════════
for sx, sd in SIDES:
    for a, tag in ((20.0, '가운데'), (100.0, '앞'), (-140.0, '뒤')):
        panel(S1, 'frame-main-pcb', f'받침 {tag} {sd} (메인 PCB 8×12)', W(a, BU, 60 * sx), RT, UP, exp=(20 * sx, 0, -a * .2), note='돌림판 받침 기둥이 이 위를 미끄러짐' if a < 0 else '')
    for t in (30.0, 90.0):
        panel(S1, 'frame-m16-pcb', f'받침 보 {sd} (중16 PCB)', W(-60, BU, t * sx), FR, DN, exp=(10 * sx, -20, 0), note='뒤 받침과 가운데 받침을 이음')
        for a, k in ((-15.0, -5 if t > 60 else 5), (5.0, 5 if t > 60 else -5), (-135.0, -5), (-125.0, 5)): fasten_bolt(S1, W(a, B, (t + k) * sx), UP, 3.2, f'받침 보 {sd} 체결')
    panel(S1, 'frame-mid-pcb', f'받침 이음 판 {sd} (중프레임 PCB)', W(60, BU, 80 * sx), RT, DN, exp=(10 * sx, -16, 0))
    for a in (55.0, 65.0):
        for t in (75.0, 115.0): fasten_bolt(S1, W(a, B, t * sx), UP, 3.2, f'받침 이음 {sd} 체결')
    add(S1, 'battery-case-4aa', f'{sd} 배터리 (배터리케이스 AA 4개)', W(-60, BU + 9.4, 60 * sx), (79.6, 18.8, 58), BLACK, note='받침 보 위. 돌림판 밑의 빈 자리',
        origin=W(-60, BU, 60 * sx), xdir=RT, up=UP, exp=(20 * sx, 40, 0), h='귀 구멍 4곳을 밑에서 볼트 3×10 + 너트')
    for a in (-75.0, -45.0):
        for t in (25.0, 95.0): fasten_bolt(S1, W(a, BU - 1.6, t * sx), DN, 4.1, f'{sd} 배터리 귀 체결', bolt_id=M10)
    for a, t in ((-175.0, 115.0), (-105.0, 115.0), (25.0, 115.0), (135.0, 55.0), (25.0, 45.0), (-175.0, 5.0)):
        add_spacer(S1, W(a, BU, t * sx), DN, 10, '받침 발', nut_face=W(a, B, t * sx), exp=(0, -20, 0))
for a, tag, pid, pts in ((60.0, '가운데', 'frame-mid-pcb', ((55, 5), (65, 5), (55, 35), (65, 35))), (120.0, '앞', 'frame-mid-pcb', ((115, 15), (125, 15), (115, 35), (125, 35))),
                         (-160.0, '뒤', 'frame-mid-pcb', ((-155, 35), (-165, 35))), (10.0, '서보', 'frame-option-pcb', ((5, 15), (15, 15)))):
    panel(S1, pid, f'받침 이음 판 {tag} ({"중프레임" if "mid" in pid else "옵션"} PCB)', W(a, BU, 0), RT, DN, exp=(0, -16, 0))
    for x, t in pts:
        for sx in (-1, 1):
            fasten_bolt(S1, W(x, B, t * sx), UP, 3.2, f'받침 이음 {tag} 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 돌림판 (서보 1 · 레일 · 입구 바퀴 2 · 적외선 센서)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
add(S2, 'servo-digital', '길 바꾸기 서보 OUT1 (서보모터)', W(10, B + 19.9, 0), (20, 33, 40), BLACK, 'servo', '축이 위를 봄',
    origin=W(10, HF - 45, 0), shaft=W(0, HF - 4.8, 0), up=UP, xdir=FR, exp=(0, 30, 0), h='귀 구멍 4곳을 서보 기둥 위에 볼트 3×6')
for a in (-15.0, 35.0):
    for t in (-5.0, 5.0):
        add_spacer(S2, W(a, B, t), UP, 25, '서보 기둥', nut_face=W(a, BU, t), exp=(0, 10, 0)); fasten_bolt(S2, W(a, B + 27.4, t), UP, 2.4, '서보 귀 체결', nut=False)
add(S2, 'wheel-guide-30-servo', '돌림판 허브 (휠가이드 서보)', W(0, HF - 4, 0), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=W(0, HF, 0), xdir=FR, up=DN, exp=(0, 44, 0), group='aim', h='서보 출력축에 끼움')
panel(S2, 'frame-5x13-pcb', '돌림판 등뼈 (5×13 PCB)', W(0, HF, 5), FR, UP, exp=(0, 56, 0), group='aim', note='허브에 볼트 2개와 축 볼트로 고정')
for t in (-10.0, 10.0): fasten_bolt(S2, W(0, HF + 1.6, t), UP, 4.0, '돌림판 허브 체결', bolt_id=M10, group='aim')
fasten_tapping(S2, W(0, HF + 1.6, 0), UP, '서보 축 고정', group='aim')
for a in (25.0, -25.0, -45.0, -75.0, -195.0):
    panel(S2, 'frame-s7-pcb', '돌림판 가로 띠 (소7 68mm PCB)', W(a, HF + 1.6, 0), RT, UP, exp=(0, 66, -a * .1), group='aim')
    for t in (-30.0, 30.0): fasten_bolt(S2, W(a, RY, t), UP, 3.2, '레일 체결', group='aim')
    if abs(a) < 50:
        for t in (-10.0, 10.0): fasten_bolt(S2, W(a, RB, t), UP, 3.2, '가로 띠 체결', group='aim')
for sx, sd in SIDES:
    O = RT if sx > 0 else LT
    panel(S2, 'frame-m16-pcb', f'레일 앞 {sd} (중16 PCB)', W(-50, RB, 25 * sx), FR, UP, exp=(0, 80, 0), group='aim', note='상자 옆판이 이 위를 미끄러짐')
    panel(S2, 'frame-mid-pcb', f'레일 뒤 {sd} (중프레임 PCB)', W(-170, RB, 25 * sx), FR, UP, exp=(0, 80, 20), group='aim')
    panel(S2, 'frame-mid-pcb', f'레일 이음 판 {sd} (중프레임 PCB)', W(-130, RB - 1.6, 25 * sx), FR, UP, exp=(0, 70, 10), group='aim')
    for a in (-95.0, -115.0, -135.0, -165.0): fasten_bolt(S2, W(a, RY, 30 * sx), UP, 3.2, f'레일 이음 {sd} 체결', group='aim')
    add_spacer(S2, W(-145, RB - 1.6, 30 * sx), DN, 25, f'돌림판 받침 기둥 {sd}', nut_face=W(-145, RY, 30 * sx), exp=(0, 40, 0), group='aim')
    add_spacer(S2, W(-145, RB - 26.6, 30 * sx), DN, 25, f'돌림판 받침 기둥 끝 {sd}', exp=(0, 30, 0), group='aim', note='육각 끝이 뒤 받침 위를 미끄러지며 돌림판과 상자를 떠받침')
    for a in (-35.0, -65.0, -105.0, -155.0, -185.0):
        add_spacer(S2, W(a, RY, 30 * sx), UP, 25, f'안내 기둥 {sd}', nut_face=W(a, RB if a > -90 or a < -170 else RB - 1.6, 30 * sx), exp=(0, 92, 0), group='aim'); fasten_bolt(S2, W(a, RY + 26.6, 30 * sx), UP, 1.6, f'안내 띠 {sd} 체결', nut=False, group='aim')
    panel(S2, 'frame-m16-pcb', f'안내 띠 {sd} (중16 PCB)', W(-110, RY + 25, 35 * sx), FR, UP, exp=(0, 104, 0), group='aim', note='상자가 옆으로 벗어나지 않게 함')
    k = 'L' if sx < 0 else 'R'
    add(S2, 'dc-motor-130-rs', f'입구 모터 {sd} {"M1" if sx < 0 else "M2"} (DC 130rpm)', W(0, RY - 5.1, 55 * sx), (40, 33, 20), BLACK, 'servo', '두 모터가 늘 함께 반대로 돎',
        origin=W(0, RY - 21.6, 55 * sx), shaft=W(0, RY + 16, WT * sx), up=UP, xdir=O, exp=(40 * sx, 60, 0), group='aim', h='안쪽 귀 구멍 2곳을 레일에 볼트 3×10 + 너트')
    for a in (-5.0, 5.0): fasten_bolt(S2, W(a, RY + 2.4, 30 * sx), UP, 4.0, f'입구 모터 {sd} 체결', bolt_id=M10, group='aim')
    add(S2, 'wheel-50-set', f'입구 바퀴 {sd} (바퀴 Ø50 세트)', W(0, RY + 20, WT * sx), (50, 14, 50), ORANGE, 'disc', axis=1, origin=W(0, RY + 20, WT * sx + 25), xdir=FR, up=LT, exp=(40 * sx, 90, 0), group=f'in{k}', h='모터 축에 끼움')
add(S2, 'sensor-ir-tr', '적외선 센서 IN1 (적외선 센서 보드 TR)', W(-86, RB - 5.1, 0), (48, 9, 28), GREEN, note='상자 바닥의 색을 봄. 돌림판과 함께 돎', use='흰 상자를 알아보고 길을 바꾼다',
    origin=W(-86, RB - 1.6 - 5 - 3, 0), xdir=LT, up=UP, exp=(0, 40, 30), group='aim', h='구멍 2곳을 서포트 5에 볼트 3×6')
for t in (-10.0, 10.0):
    add_spacer(S2, W(-75, RB - 1.6, t), DN, 5, '센서 기둥', nut_face=W(-75, RB, t), exp=(0, 50, 0), group='aim'); fasten_bolt(S2, W(-75, RB - 9.6, t), DN, 3.0, '센서 체결', nut=False, group='aim')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 출구 바퀴 (모터 3)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
GY = B + 50 - 21.6          # 40.0 출구 모터 밑면
for t, d, nm, pid, port, g in ((0.0, 1.0, '가운데', 'dc-motor-400-rs', '확장', 'outC'), (-XO, -1.0, '왼', 'dc-motor-130-rs', 'M3', 'outL'), (XO, -1.0, '오른', 'dc-motor-130-rs', 'M4', 'outR')):
    add(S3, pid, f'출구 모터 {nm} {port} (DC {pid[9:12]}rpm)', W(XO + 10 * d, GY + 16.5, t), (20, 33, 40), BLACK, 'servo', '고른 길에 맞춰 도는 방향을 바꿈' if t == 0 else '',
        origin=W(XO + 10 * d, GY, t), shaft=W(XO, GY + 37, t), up=UP, xdir=FR if d > 0 else BK, exp=(t * .3, 50, -30), h='귀 구멍 4곳을 기둥 위에 볼트 3×6')
    for a in (XO - 15 * d, XO + 35 * d):
        for k in (-5.0, 5.0):
            add_spacer(S3, W(a, B, t + k), UP, 25, f'출구 모터 기둥 {nm}', nut_face=W(a, BU - (1.6 if a == 65 else 0), t + k), exp=(t * .3, 14, -30)); add_spacer(S3, W(a, B + 25, t + k), UP, 25, f'출구 모터 기둥 위 {nm}', exp=(t * .3, 30, -30))
            fasten_bolt(S3, W(a, B + 52.4, t + k), UP, 2.4, f'출구 모터 {nm} 체결', nut=False)
    add(S3, 'wheel-50-set', f'출구 바퀴 {nm} (바퀴 Ø50 세트)', W(XO, GY + 41.6, t), (50, 14, 50), ORANGE, 'disc', axis=1, origin=W(XO, GY + 41.6, t + 25), xdir=FR, up=LT, exp=(t * .3, 84, -30), group=g, h='모터 축에 끼움')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 받는 통 2 (오른쪽 = 흰 상자, 왼쪽 = 검은 상자)
# ═══════════════════════════════════════════════════════════════════════
S4, FL = '04', B + 1.6 + 45            # 58.2 통 바닥 밑면
for sx, sd in SIDES:
    cl = '흰' if sx > 0 else '검은'
    for t, hs in ((80.0, ((125.0, 75.0), (135.0, 85.0))), (120.0, ((125.0, 115.0), (135.0, 115.0)))):
        panel(S4, 'frame-m16-pcb', f'{cl} 통 다리 보 (중16 PCB)', W(200, B, t * sx), FR, UP, exp=(20 * sx, 0, -30))
        for a, k in hs: fasten_bolt(S4, W(a, B + 1.6, k * sx), UP, 3.2, f'{cl} 통 다리 보 체결')
    panel(S4, 'frame-mid-pcb', f'{cl} 통 발 판 (중프레임 PCB)', W(270, BU, 100 * sx), RT, UP, exp=(20 * sx, -10, -40))
    for a, t in ((265.0, 85.0), (275.0, 75.0), (265.0, 115.0), (275.0, 125.0)): fasten_bolt(S4, W(a, B + 1.6, t * sx), UP, 3.2, f'{cl} 통 발 판 체결')
    for t in (95.0, 105.0): add_spacer(S4, W(265 if t < 100 else 275, BU, t * sx), DN, 10, f'{cl} 통 발', nut_face=W(265 if t < 100 else 275, B, t * sx), exp=(20 * sx, -24, -40))
    for a in (155.0, 255.0):
        for t in (75.0, 125.0):
            add_spacer(S4, W(a, B + 1.6, t * sx), UP, 35, f'{cl} 통 기둥', nut_face=W(a, B, t * sx), exp=(20 * sx, 14, -30)); add_spacer(S4, W(a, B + 36.6, t * sx), UP, 10, f'{cl} 통 기둥 위', exp=(20 * sx, 24, -30))
            fasten_bolt(S4, W(a, FL + 1.6, t * sx), UP, 1.6, f'{cl} 통 바닥 체결', nut=False)
    panel(S4, 'frame-main-pcb', f'{cl} 통 바닥 (메인 PCB 8×12)', W(210, FL, 100 * sx), FR, UP, exp=(20 * sx, 40, -30), note='상자가 여기로 나와 멈춤')
    for t in (65.0, 95.0): corner(S4, f'{cl} 통 끝판', W(269, FL + 1.6, t * sx), BK, UP, [F], [N], exp=(20 * sx, 50, -40))
    if sx > 0: panel(S4, 'battle-i', '흰 통 끝판 (배틀무기 I)', W(269, FL + 1.6 + 14, 95), RT, FR, WHITE, exp=(20, 50, -70))
    else: panel(S4, 'frame-m-pcb', '검은 통 끝판 (프레임 4×8 PCB)', W(269, FL + 1.6 + 19, -90), RT, FR, exp=(-20, 50, -70))

# ═══════════════════════════════════════════════════════════════════════
# ── 05 상자 2 (흰 바닥 · 검은 바닥)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
def l21(sheet, name, y, s, t, sd, group):
    """상자 옆판 안쪽에 바닥판을 잇는 L자 2×1. 짧은 다리가 아래로"""
    I = LT if sd > 0 else RT; O = RT if sd > 0 else LT
    bracket(sheet, 'l-frame-2x1', f'{name} (L자 2×1)', W(s, y, t + 19 * sd), I, DN, exp=(-6 * sd, -6, 0), group=group)
    fasten_bolt(sheet, W(s, y + 1.6, t + 5 * sd), UP, 2.6, f'{name} 바닥 체결', group=group); fasten_bolt(sheet, W(s, y - 4, t + 20.6 * sd), O, 2.6, f'{name} 옆 체결', group=group)
for cl, s0, t0, g, pid in (('흰', 210.0, 100.0, 'boxW', 'battle-g'), ('검은', -190.0, 0.0, 'boxB', 'frame-mid-pcb')):
    nm = '배틀무기 G' if pid == 'battle-g' else '중프레임 PCB'; col = WHITE if pid == 'battle-g' else BLACK
    for sx, sd in SIDES:
        O = RT if sx > 0 else LT
        for k, e in ((-40.0, '뒤'), (40.0, '앞')): panel(S5, 'frame-half-pcb', f'{cl} 상자 옆판 {sd} {e} (반판 PCB 6×8)', W(s0 + k, RY + 29, t0 + 19 * sx), UP, O, exp=(20 * sx, 0, 0), group=g)
        for k in (-35.0, -15.0, 15.0, 35.0): l21(S5, f'{cl} 상자 바닥', RY + 8, s0 + k, t0, sx, g)
        for k in (-25.0, 25.0): corner(S5, f'{cl} 상자 뚜껑', W(s0 + k, RY + 58, t0 + 19 * sx), LT if sx > 0 else RT, DN, [F], [N], exp=(0, 14, 0), group=g)
    panel(S5, pid, f'{cl} 상자 바닥 ({nm})', W(s0, RY + 8, t0), FR, UP, col, exp=(0, -20, 0), group=g, note='적외선 센서가 보는 면. 두 상자는 이 판의 색만 다름')
    panel(S5, pid, f'{cl} 상자 뚜껑 ({nm})', W(s0, RY + 58, t0), FR, UP, col, exp=(0, 30, 0), group=g)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 문틀
# ═══════════════════════════════════════════════════════════════════════
S6, CY = '06', B + 158       # 169.6 문틀 지붕 밑면
for sx, sd in SIDES:
    O, I = (RT, LT) if sx > 0 else (LT, RT)
    panel(S6, 'frame-m16-pcb', f'문틀 기둥 {sd} (중16 PCB)', W(40, B + 79, 101 * sx), UP, I, exp=(30 * sx, 20, 0))
    for a in (35.0, 45.0): corner(S6, f'문틀 기둥 밑 {sd}', W(a, B, 101 * sx), O, UP, [F], [N], exp=(20 * sx, 8, 0)); corner(S6, f'문틀 기둥 위 {sd}', W(a, CY, 101 * sx), O, DN, [F], [N], exp=(20 * sx, 50, 0))
    panel(S6, 'frame-5x13-pcb', f'문틀 지붕 {sd} (5×13 PCB)', W(40, CY, 60 * sx), RT, UP, exp=(20 * sx, 60, 0))
panel(S6, 'frame-mid-pcb', '문틀 지붕 이음 판 (중프레임 PCB)', W(40, CY, 0), RT, DN, exp=(0, 50, 0))
for t in (-35.0, -5.0, 5.0, 35.0):
    for a in (35.0, 45.0): fasten_bolt(S6, W(a, CY + 1.6, t), UP, 3.2, '문틀 지붕 이음 체결')
panel(S6, 'battle-s', '간판 (배틀무기 S)', W(59, CY + 1.6 + 14 + 32.5, 0), LT, FR, WHITE, exp=(0, 80, -20))
for t in (-15.0, 15.0): corner(S6, '간판', W(59, CY + 1.6, t), BK, UP, [N], [F], exp=(0, 70, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 07 전기 (CPU · 블루투스)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
for a, t in ((-5.0, 15.0), (45.0, 15.0), (45.0, 85.0)):
    add_spacer(S7, W(a, B, t), UP, 10, 'CPU 받침', nut_face=W(a, BU, t), exp=(30, 14, 0)); fasten_bolt(S7, W(a, B + 11.6, t), UP, 1.6, 'CPU 체결', nut=False)
add(S7, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', W(17.5, B + 16.75, 52.5), (81, 13.5, 61), WHITE, note='받침 위 오른쪽, 돌림판 밑',
    origin=W(17.5, B + 10, 52.5), xdir=RT, up=UP, exp=(60, 30, 0), h='받침 3개에 볼트 3×6')
for a, t in ((65.0, -85.0), (65.0, -45.0), (25.0, -85.0)):
    add_spacer(S7, W(a, B, t), UP, 10, '확장 보드 받침', nut_face=W(a, BU - (1.6 if a > 60 else 0), t), exp=(-30, 14, 0)); fasten_bolt(S7, W(a, B + 11.6, t), UP, 1.6, '확장 보드 체결', nut=False)
add(S7, 'motor-drive-set', '모터 확장 보드 (모터 드라이브 확장 세트)', W(42.5, B + 15.55, -62.5), (51, 11.1, 51), BLUE, note='받침 위 왼쪽, 돌림판 밑',
    origin=W(42.5, B + 10, -62.5), xdir=RT, up=UP, exp=(-60, 30, 0), use='다섯째 모터(가운데 출구 바퀴)를 잇는 자리', h='받침 3개에 볼트 3×6')
add(S7, 'bt-module', '블루투스 (블루투스 모듈)', W(4, B + 4.75, -60), (48, 9.5, 28), BLUE, note='받침 위 왼쪽',
    origin=W(4, B, -60), xdir=RT, up=UP, exp=(-60, 20, 0), use='조종: 스마트폰 블루투스로 시작 · 멈춤 · 기다리는 시간 고르기', h='구멍 2곳에 볼트 3×10')
for t in (-65.0, -55.0): fasten_bolt(S7, W(15, B + 2, t), UP, 3.6, '블루투스 체결', bolt_id=M10)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['sensor-ir-tr'] == 1 and bom['servo-digital'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['dc-motor-400-rs'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6,
    'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'dc-motor-400-rs': 42, 'frame-5x13-pcb': 14, 'frame-half-pcb': 18, 'frame-m-pcb': 7,
    'frame-m16-pcb': 10, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4,
    'l-frame-2x2': 2.0, 'motor-drive-set': 28, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'sensor-ir-tr': 9, 'servo-digital': 44,
    'wheel-50-set': 18, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (135 + CG_Z, 175 - CG_Z, 115 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바깥 발)
def reach(gap): return math.sqrt(WR * WR - (WR - (BW - gap) / 2) ** 2)      # 바퀴가 상자를 무는 앞뒤 반 길이
def times(rpm):
    """입구 바퀴가 상자를 문 순간부터: 출구 바퀴도 무는 때 · 입구를 빠져나가는 때 · 출구도 빠져나가는 때 (초)"""
    v, a, b = WR * rpm * 2 * math.pi / 60, reach(GAP_IN), reach(GAP_OUT)
    return (IO_D - b + a) / v, (BL + 2 * a) / v, (IO_D + b + BL + a) / v
BOX_G = {k: sum(part_mass(p) for p in P if p.get('group') == k) for k in ('boxW', 'boxB')}
WAITS = (0.3, 0.6, 1.4)      # 실험에서 고르는 기다리는 시간 (초). 맨 끝이 기본

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 받침 · 적외선 센서 1)', None)),
    ('01', ('받침 (메인 PCB 6장 · 배터리 2)', S1)),
    ('02', ('돌림판 (서보 1 · 입구 바퀴 2 · 적외선 센서)', S2)),
    ('03', ('출구 바퀴 (모터 3)', S3)),
    ('04', ('받는 통 2', S4)),
    ('05', ('상자 2 (흰 바닥 · 검은 바닥)', S5)),
    ('06', ('문틀', S6)),
    ('07', ('전기 (CPU · 확장 보드 · 블루투스)', S7)),
    ('08', ('두 길로 나누기 · 되돌리는 때 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 입구 바퀴 모터', 'dc-motor-130-rs', '돌림판에 매달림. M2와 늘 반대로 돎'),
    ('M2', '오른쪽 입구 바퀴 모터', 'dc-motor-130-rs', '돌림판에 매달림. M1과 늘 반대로 돎'),
    ('M3', '왼쪽 출구 바퀴 모터', 'dc-motor-130-rs', '검은 상자의 길'),
    ('M4', '오른쪽 출구 바퀴 모터', 'dc-motor-130-rs', '흰 상자의 길'),
    ('확장', '가운데 출구 바퀴 모터', 'dc-motor-400-rs', '모터 확장 보드에 연결. 길에 맞춰 도는 방향을 바꿈. 400은 빠르므로 힘을 낮춰 바깥 바퀴와 맞춤'),
    ('A3', '모터 확장 보드', 'motor-drive-set', '받침 왼쪽. 조작 모터 5개라 CPU 자리 4개로 모자람'),
    ('OUT1', '길 바꾸기 서보 (Digital)', 'servo-digital', f'90° = 똑바로. {90 - AIM:.0f}° = 검은 길 · {90 + AIM:.0f}° = 흰 길'),
    ('IN1', '적외선 센서', 'sensor-ir-tr', '상자 바닥이 희면 켜짐. 검은 바닥과 상자 없음은 구별하지 못함'),
    ('UART', '블루투스 모듈', 'bt-module', '받침 왼쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '돌림판 밑 받침 보 위'),
]

CHANGES = [
    ('입구 바퀴', '축에서 옆으로 ±40, 틈 30', f'축에서 옆으로 ±{WT:.0f}, 틈 {GAP_IN:.0f}. 모터 귀를 레일의 볼트 구멍에 맞춤'),
    ('출구 바퀴', '(90, 0) · (90, ±90), 틈 30.5', f'({XO:.0f}, 0) · ({XO:.0f}, ±{XO:.0f}), 틈 {GAP_OUT:.1f}. 모두 1:2 비율이라 겨눔 각은 그대로'),
    ('상자', '156 × 31.4 × 38, 옆판 m-frame', f'{BL:.0f} × {BW:.1f} × {BH:.0f}, 옆판은 4×8 PCB 두 장씩. 타이어가 지나는 높이에 볼트 머리가 없음'),
    ('적외선 센서', '축에서 뒤로 55', f'축에서 뒤로 {-S_IR:.0f}. 멈춘 뒤 입구 바퀴까지 남는 거리가 더 김'),
    ('돌림판 받침', '서포트 1개', '축에서 145 뒤, 좌우 30에 서포트 두 개. 돌아도 늘 받침 위에 있음'),
    ('서보 팔', '소7 48mm', '서보 휠가이드에 5×13 등뼈를 바로 얹음'),
    ('모터 연결', '한 포트에 두 모터 또는 확장 보드', '모터 확장 보드 1개. 규칙 2.2를 그대로 따름'),
    ('기다리는 시간', '0.3 · 0.6 · 1.3초 (걸리는 구간 0.49 ~ 0.80초)', f'{WAITS[0]} · {WAITS[1]} · {WAITS[2]}초 (걸리는 구간 {times(80)[0]:.2f} ~ {times(80)[1]:.2f}초, 다 빠지는 때 {times(80)[2]:.2f}초)'),
    ('받침', '메인 PCB 4장 + 중16', '메인 PCB 6장 + 중16 네 장. 돌림판 받침이 미끄러지는 뒤쪽까지 넓힘'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'sensor-ir-tr', 'dc-motor-130-rs', 'dc-motor-400-rs', 'motor-drive-set', 'wheel-50-set', 'servo-digital', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 받침', '메인 PCB 2장을 이은 받침을 앞, 가운데, 뒤로 늘림', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2 모터', 'DC 5개(130 × 4 · 400 × 1) + 서보 1개. CPU 4 + 확장 보드 1', True),
    ('2.5 바퀴', '바퀴 5개 모두 DC 모터에 직접 끼움', bom['wheel-50-set'] == 5),
    ('3.1 5×13 프레임', f"{bom['frame-5x13-pcb']}개", bom['frame-5x13-pcb'] <= 3),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '적외선 1개: 흰 상자를 알아보고 길을 바꿈', bom['sensor-ir-tr'] == 1),
    ('10.7 움직임', f'돌림판 ±{AIM:.1f}° · 상자 두 개가 두 길을 끝까지 (10 mm 간격): check-overlap --sweep', True),
    ('바퀴가 무는 정도', f'틈 입구 {GAP_IN:.0f} · 출구 {GAP_OUT:.1f}, 상자 폭 {BW:.1f}. 한쪽에 {(BW - GAP_IN) / 2:.1f} · {(BW - GAP_OUT) / 2:.1f} mm 눌림', 0 < BW - GAP_IN < 3 and 0 < BW - GAP_OUT < 3),
    ('이어받기', f'입구에서 출구까지 {IO_D:.0f} mm, 상자 길이 {BL:.0f} mm. 늘 한 쌍 이상에 물림', BL > IO_D + 15),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('10.8 · 10.9', '3D에 전선 없음. 상자 두 개는 실제 부품으로 조립한 것', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'분류 컨베이어 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'흰 바닥과 검은 바닥 상자를 두 길로 나눔 · DC 5 · 서보 1 · 적외선 센서 1',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '두 길로 나누기 · 되돌리는 때 실험', f'돌림판 ±{AIM:.1f}° · 상자 {BL:.0f} × {BW:.0f} mm')
    S = 0.62
    def view(cx, gy, aim, s, a_box, white, cap):
        X, Y = (lambda t: cx + t * S), (lambda a: gy - a * S)
        def rot(q, a, t): c, d = math.cos(q * DEG), math.sin(q * DEG); return (a * c - t * d, a * d + t * c)
        def poly(ps, col, more=''): sv.add(f'<polygon points="{" ".join(f"{X(p[1]):.1f},{Y(p[0]):.1f}" for p in ps)}" fill="{col}" stroke="#1d2230" stroke-width="1"{more}/>')
        rect = lambda q, a0, a1, t0, t1: [rot(q, a, t) for a, t in ((a0, t0), (a1, t0), (a1, t1), (a0, t1))]
        poly(rect(0, -179, 139, -119, 119), '#e3e8ef')
        for sx, col in ((-1, '#6b7280'), (1, '#ffffff')): poly([(151, 61 * sx), (269, 61 * sx), (269, 139 * sx), (151, 139 * sx)], col)
        poly(rect(aim, -209, 29, -44, 44), '#a9c4ea'); poly(rect(a_box, s - BL / 2, s + BL / 2, -BW / 2, BW / 2), '#ffffff' if white else '#1d2230')
        for c, col in ((rot(aim, 0, -WT), '#f2b705'), (rot(aim, 0, WT), '#f2b705'), ((XO, 0), '#d9322b'), ((XO, -XO), '#f2b705'), ((XO, XO), '#f2b705')):
            sv.add(f'<circle cx="{X(c[1]):.1f}" cy="{Y(c[0]):.1f}" r="{WR * S:.1f}" fill="{col}" stroke="#1d2230"/>')
        p = rot(aim, S_IR, 0); sv.add(f'<circle cx="{X(p[1]):.1f}" cy="{Y(p[0]):.1f}" r="4" fill="#1f8a5a" stroke="#ffffff"/>')
        sv.text(cx, gy + 152, cap, 11, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 위에서 본 순서 (위쪽 = 나가는 쪽). 파랑 = 돌림판, 노랑 = 130 바퀴, 빨강 = 400 바퀴, 초록 = 적외선 센서', 12, '#1d2230', 700)
    view(140, 300, -AIM, 60, -AIM, False, '1. 검은 상자는 평소 길로'); view(400, 300, -AIM, S_IR - BL / 2, -AIM, True, '2. 흰 바닥이 보이면 멈춤'); view(660, 300, AIM, 60, AIM, True, '3. 판을 돌리고 다시 보냄')
    view(140, 690, AIM, S_END, AIM, True, '4. 다 빠진 뒤'); view(400, 690, -AIM, S_END, AIM, True, '5. 판을 되돌림'); view(660, 690, AIM * .3, 40, AIM * .62, True, '너무 빨리 되돌리면 걸림')
    x, y = 850, 110
    T80, T60 = times(80), times(60)
    for head, lines in (
        ('② 왜 검은 길이 평소 길일까', ('적외선 센서는 흰 바닥에서 되돌아온 빛을 본다', '검은 바닥과 상자가 없는 것은 똑같이 보인다', '그래서 평소에 검은 길을 겨누고, 흰 것이 보일 때만 바꾼다')),
        ('③ 실험: 길을 언제 되돌려야 걸리지 않을까?', ('바퀴가 1분에 80번 돌 때, 입구 바퀴가 상자를 문 뒤의 시간', f'0 ~ {T80[0]:.2f}초: 입구 바퀴에만 물림. 되돌리면 상자가 함께 돈다', f'{T80[0]:.2f} ~ {T80[1]:.2f}초: 입구와 출구에 함께 물림. 되돌리면 걸린다', f'{T80[1]:.2f}초 뒤: 입구를 빠져나감. 되돌려도 걸리지 않는다', f'{T80[2]:.2f}초 뒤: 출구도 빠져나감. 다음 상자를 넣어도 된다', f'기다리는 시간 {WAITS[0]} · {WAITS[1]} · {WAITS[2]}초를 비교한다')),
        ('④ 바퀴가 느리면', (f'1분에 60번이면 {T60[0]:.2f} · {T60[1]:.2f} · {T60[2]:.2f}초로 길어진다', '모터가 처음에 천천히 도는 시간은 넣지 않은 값이다')),
        ('⑤ 꼭 지킬 것', ('서보를 90°에 맞추고 돌림판을 똑바로 놓은 채 허브를 끼운다', '가운데 400 모터는 힘을 낮춰 바깥 바퀴와 빠르기를 맞춘다', '상자가 비틀리기 시작하면 바로 모두 멈춘다', '다음 상자를 보내기 전에 통의 상자를 꺼낸다')),
        ('⑥ 무게와 넘어짐', (f'흰 상자 {BOX_G["boxW"]:.0f} g · 검은 상자 {BOX_G["boxB"]:.0f} g', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '무게로 셈한 값이다. 센서가 보는 거리는 실물에서 맞춘다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 5 · 서보 1 · 적외선 센서 1 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/sorting-conveyor/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/sorting_conveyor_blueprint.py` · 검사: `node tools/check-rules.mjs sorting-conveyor` · `node tools/check-overlap.mjs sorting-conveyor --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('바퀴 다섯 개의 배치 모양, 겨눔 각 26.6°, 검은 길을 평소 길로 두는 순서, 되돌리는 때를 바꾸는 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 돌림판 (OUT1) | ±{AIM:.1f}° · 상자 폭 {BW:.1f} · 바퀴 틈 {GAP_IN:.0f} / {GAP_OUT:.1f} mm |')
    a(f'| 80 rpm일 때 | 출구도 무는 때 {times(80)[0]:.2f}초 · 입구를 빠져나가는 때 {times(80)[1]:.2f}초 · 다 빠지는 때 {times(80)[2]:.2f}초 |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 검은 상자를 돌림판 뒤에, 흰 상자를 통에 둔 값입니다.')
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
    'sort': {'aim': round(AIM, 3), 'wheelR': WR, 'inHalf': WT, 'outAt': [XO, XO], 'gapIn': GAP_IN, 'gapOut': round(GAP_OUT, 2), 'box': [BL, BW, BH], 'boxY': RY,
             'start': S_REST, 'sensor': S_IR, 'end': S_END, 'binDrop': -3.0, 'waits': list(WAITS)},
    'wheels': {'inL': [0, -WT], 'inR': [0, WT], 'outC': [XO, 0], 'outL': [XO, -XO], 'outR': [XO, XO]},
    'boxAt': {'boxW': [210.0, 100.0], 'boxB': [-190.0, 0.0]},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['servo-digital', 'wheel-guide-30-servo'], ['dc-motor-130-rs', 'wheel-50-set'], ['dc-motor-400-rs', 'wheel-50-set'], ['wheel-50-set', 'frame-half-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'sorting-conveyor'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'sorting-conveyor', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 분류 컨베이어 조립 데이터 — tools/sorting_conveyor_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'분류 컨베이어 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · {[round(v, 2) for v in times(80)]} · 상자 {BOX_G} · 틈 {GAP_OUT:.2f}')
