# 카멜레온 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/chameleon/1단계_구조설계.md
#   배우는 것 = X자로 엮은 막대는 조금 오므려도 칸 수만큼 길게 뻗는다 (중학교 2학년). 서보 2개가 혀를 뻗고 겨누고, 바퀴 4개로 달린다. 센서 0개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/chameleon_blueprint.py → chameleon/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/chameleon/assembly.js
#        검사: node tools/check-rules.mjs chameleon · node tools/check-overlap.mjs chameleon --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'chameleon')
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
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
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

ROBOT_NAME = '카멜레온'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-g': (98, 20), 'battle-t': (40.8, 58.6), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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

# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞(혀) = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
TOP = 29.4                  # 차체 윗면
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE = 40.0
WHEEL_Z = 60.0
DB, DT = MF_T + 30, MF_T + 31.6     # 60.4 · 62.0 몸 바닥 (앞 끝이 아래턱). 벽 구멍 줄: DT + 4 + 10k
CF, CT = DT + 78, DT + 79.6         # 140.0 · 141.6 머리 천장 (서보가 매달린 판)
HY = CF - 35 - 23.4         # 81.6 서보 허브 아랫면 = 혀 1층의 윗면. 층은 1.6씩 내려감
SX, SZ = 40.0, -60.0        # 혀 서보 축 (±40, −60)
RA, HB = 40.0, 30.0         # 서보 팔 · X자 막대의 반 길이
A_IN, A_OUT = 16, 46        # 서보 팔이 안쪽으로 오므린 각 (앞 0°): 접음 · 폄
AIM = 20                    # 두 각의 차이 한도
def tongue(l, r, n=2):
    """왼 · 오른 팔이 안쪽으로 l° · r° 오므렸을 때의 혀. 점 = (x, 서보 축에서 앞으로 u)"""
    L = (-SX + RA * math.sin(l * DEG), RA * math.cos(l * DEG)); R = (SX - RA * math.sin(r * DEG), RA * math.cos(r * DEG))
    dx, dy = R[0] - L[0], R[1] - L[1]; w = math.hypot(dx, dy) / 2; h = math.sqrt(HB * HB - w * w); t = (dx / 2 / w, dy / 2 / w); v = (-t[1], t[0])
    at = lambda s, k: tuple((L[i] + R[i]) / 2 + v[i] * h * k + t[i] * w * s for i in (0, 1))
    b = {}
    for i in range(n): b[f'l{i}'] = (at(-1, 2 * i), at(1, 2 * i + 2)); b[f'r{i}'] = (at(1, 2 * i), at(-1, 2 * i + 2))      # l = 왼쪽에서 시작
    tip = at(0, 2 * n + 1); b['tipL'], b['tipR'] = (at(-1, 2 * n), tip), (at(1, 2 * n), tip)
    return dict(bars=b, tip=tip, w=w, h=h, aim=math.degrees(math.atan2(v[0], v[1])), L=L, R=R)
K0 = tongue(A_IN, A_IN); K3 = tongue(A_IN, A_IN, 3)       # 조립 자세 = 접음 · 실험(3칸)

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
        origin=(0, BOT, bz), xdir=BK, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳을 차체 위에서 볼트 3×10 + 너트')
    for ez in (bz - 35.0, bz + 35.0):
        t = {5.0: 3.2, -5.0: 1.6}.get(ez, 0.0)
        for ex in (-15.0, 15.0): fasten_bolt(S1, (ex, TOP + t, ez), UP, 4.1 + t, f'{tag} 배터리 귀 체결', bolt_id=M10)
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 6.35, 16), (48, 9.5, 28), BLUE, note='이음 판 위 뒤쪽',
    origin=(0, TOP + 1.6, 16.0), xdir=RT, up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 혀 조작', h='구멍 2곳에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 뒤 배터리 귀를 한 번에')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 몸 바닥 · CPU
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
for z, t in ((-90.0, '앞 (아래턱)'), (-10.0, '가운데'), (70.0, '뒤')): panel(S3, 'frame-main-pcb', f'몸 바닥 {t} (메인 PCB 8×12)', (0, DB, z), RT, UP, exp=(0, 26, z * .3))
for sx, sd in SIDES:
    for z in (-75.0, -25.0, 25.0, 75.0):
        x = 45.0 * sx; t = 0
        add_spacer(S3, (x, MF_T, z), UP, 30, '몸 바닥 기둥', nut_face=(x, BOT, z), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        fasten_bolt(S3, (x, DT, z), UP, 1.6, '몸 바닥 체결', nut=False)
for z in (-50.0, 30.0):
    panel(S3, 'frame-mid-pcb', '몸 바닥 이음 판 (중프레임 PCB)', (0, DB, z), RT, DN, exp=(0, 16, 0), note='몸 바닥 판을 밑에서 이음')
    for x in (-35.0, -5.0, 5.0, 35.0):
        for dz in (-5.0, 5.0): fasten_bolt(S3, (x, DT, z + dz), UP, 3.2, '몸 바닥 이음 체결')
for x, z in ((-25.0, -5.0), (25.0, -5.0), (25.0, 65.0)):
    add_spacer(S3, (x, DT, z), UP, 10, 'CPU 받침', nut_face=(x, DB, z), exp=(0, 36, 0))
    fasten_bolt(S3, (x, DT + 11.6, z), UP, 1.6, 'CPU 체결', nut=False)
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-2.5, DT + 16.75, 32.5), (61, 13.5, 81), WHITE, note='몸통 속',
    origin=(-2.5, DT + 10, 32.5), xdir=BK, up=UP, exp=(0, 60, 0), h='받침 3개에 볼트 3×6')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 혀 (서보 2 · 서보 팔 2 · X자 막대 4 · 혀 끝 2)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
W = lambda p, y: (p[0], y, SZ - p[1])          # 링크 좌표 (x, u) → 세계 좌표
Y1, Y2, Y3 = HY, HY - 1.6, HY - 3.2     # 막대 세 층의 윗면
def bar(pid, name, a, b, y, first, side=0.0, **kw):
    """두 점 a → b (x, u)를 잇는 띠. first = 띠 가운데에서 a 구멍까지, side = 옆으로 비킨 거리(진행 방향 왼쪽 +)"""
    d = math.dist(a, b); u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    panel(S4, pid, name, W((a[0] + u[0] * first - u[1] * side, a[1] + u[1] * first + u[0] * side), y), (u[0], 0.0, -u[1]), DN, **kw)
    return lambda s, v, y: W((a[0] + u[0] * s - u[1] * v, a[1] + u[1] * s + u[0] * v), y)
for sx, sd, e, g in ((-1.0, '왼', K0['L'], 'armL'), (1.0, '오른', K0['R'], 'armR')):
    X = SX * sx; o = (X, 0.0); D = ((e[0] - X) / RA, 0.0, -e[1] / RA)
    add(S4, 'servo-digital', f'혀 서보 {sd} OUT{1 if sx < 0 else 2} (서보모터)', (X, HY + 28.5, SZ + 10), (20, 33, 40), BLACK, 'servo', '축이 아래를 봄',
        origin=(X, HY + 45, SZ + 10), shaft=(X, HY + 4.8, SZ), up=DN, xdir=BK, exp=(10 * sx, 30, 0), h='귀 구멍 4곳을 서보 기둥에 볼트 3×6')
    for x in (X - 5, X + 5):
        for z in (SZ - 15, SZ + 35):
            add_spacer(S4, (x, CF, z), DN, 35, f'서보 기둥 {sd}', nut_face=(x, CT, z), exp=(0, 50, 0))
            fasten_bolt(S4, (x, HY + 21.0, z), DN, 2.4, f'서보 귀 {sd} 체결', nut=False)
    add(S4, 'wheel-guide-30-servo', f'서보 허브 {sd} (휠가이드 서보)', (X, HY + 4, SZ), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=(X, HY, SZ), xdir=D, up=UP, exp=(10 * sx, 14, 0), group=g, h='서보 출력축에 끼움')
    if sx < 0: at = bar('frame-s7-pcb', '왼 서보 팔 (소7 68mm PCB)', o, e, Y1, 20, exp=(-10, 6, -10), group=g, note='축에서 관절 구멍까지 40')
    else:
        at = bar('frame-option-pcb', '오른 서보 팔 (옵션 PCB)', o, e, Y1, 15, -5.0, exp=(10, 6, -10), group=g, note='끝을 한 층 낮춰 X자 막대 두 장이 위아래로 만나게 함')
        bar('frame-option-pcb', '오른 서보 팔 끝 (옵션 PCB)', o, e, Y2, 25, -5.0, exp=(10, 0, -14), group=g, note='축에서 관절 구멍까지 40')
        for v in (0, -10): fasten_bolt(S4, at(20, v, Y1), UP, 3.2, '오른 서보 팔 이음 체결', group=g)
    for s, v, t in ((-10, 0, 0.0), (10, 0, 0.0)) if sx < 0 else ((0, -10, 0.0), (10, 0, 1.6)): fasten_bolt(S4, at(s, v, Y2 - t), DN, 4.0 + t, f'서보 허브 {sd} 체결', bolt_id=M10, group=g)
    fasten_tapping(S4, W(o, Y2), DN, f'서보 축 고정 {sd}', group=g)
hook(S4, '왼 팔 관절 (후크 S35)', W(K0['L'], Y1), UP, 'armL'); hook(S4, '오른 팔 관절 (후크 S35)', W(K0['R'], Y2), UP, 'armR')
def cell(i, B):
    for k, nm, y in ((f'l{i}', '위', Y2), (f'r{i}', '아래', Y3)):
        bar('frame-s7-pcb', f'X자 막대 {i + 1}칸 {nm} (소7 68mm PCB)', *B[k], y, 30, exp=(0, -8 if y == Y2 else -20, -20 - 14 * i), group=k)
    m = tuple(sum(q) / 2 for q in zip(*B[f'l{i}']))
    for p, nm in ((m, '가운데'), (B[f'l{i}'][1], '오른 앞'), (B[f'r{i}'][1], '왼 앞')): hook(S4, f'X자 {i + 1}칸 {nm} (후크 S35)', W(p, Y2), UP, f'l{i}' if nm != '왼 앞' else f'r{i}')
for i in (0, 1): cell(i, K0['bars'])
for k, nm, y in (('tipL', '위', Y2), ('tipR', '아래', Y3)): bar('frame-s4-pcb', f'혀 끝 {nm} (소4 PCB)', *K0['bars'][k], y, 15, exp=(0, -8 if y == Y2 else -20, -56), group=k)
hook(S4, '혀 끝 (후크 S35)', W(K0['tip'], Y2), UP, 'tipL')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 머리 (눈 · 투구)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
panel(S5, 'frame-main-pcb', '머리 천장 (메인 PCB 8×12)', (0, CF, -50), RT, UP, exp=(0, 60, 0), note='혀 서보 두 개를 매닮')
S = lambda sx: ((sx, 0.0, 0.0), (-sx, 0.0, 0.0))
for sx, sd in SIDES:
    O, I = S(sx)
    panel(S5, 'frame-half-pcb', f'머리 옆판 {sd} (반판 PCB 6×8)', (59 * sx, DT + 39, -50), BK, O, exp=(34 * sx, 20, 0))
    for z in (-65.0, -35.0):
        corner(S5, f'머리 밑 {sd}', (59 * sx, DT, z), I, UP, [F], [N], exp=(12 * sx, 10, 0)); corner(S5, f'머리 위 {sd}', (59 * sx, CF, z), I, DN, [F], [N], exp=(12 * sx, 40, 0))
    for z in (-75.0, -55.0):
        add_spacer(S5, (60.6 * sx, DT + 54, z), O, 10, f'눈 기둥 {sd}', nut_face=(59 * sx, DT + 54, z), exp=(48 * sx, 20, 0))
        fasten_bolt(S5, (76.6 * sx, DT + 54, z), O, 6.0, f'눈 {sd} 체결', nut=False, bolt_id=M10)
    disc(S5, 'wheel-guide-40-yellow', f'눈 {sd} (휠가이드 40 노랑)', (70.6 * sx, DT + 54, -65), O, BK, YELLOW, (70 * sx, 20, 0))
    disc(S5, 'wheel-guide-30-nylon', f'눈동자 {sd} (휠가이드 Ø30)', (73.6 * sx, DT + 54, -65), O, BK, BLACK, (84 * sx, 20, 0))
ZN = -89.0; slope = lambda d, x, out=0.0: (x, CF - S60 * d + 0.5 * out, ZN - 0.5 * d - S60 * out); NO = (0.0, 0.5, -S60)      # 앞으로 비스듬히 내려오는 이마
panel(S5, 'frame-half-pcb', '이마 (반판 PCB 6×8)', slope(29, 0), (0.0, S60, 0.5), NO, exp=(0, 50, -40), note='120도 L자로 비스듬히 내려와 서보를 가림. 밑은 혀가 나오는 입')
for x in (-25.0, 25.0):
    bracket(S5, 'l-frame-120-2x2', '이마 (120도 L자)', (x, CF, ZN), BK, DN, exp=(0, 50, -14))
    for d in (4.0, 14.0):
        fasten_bolt(S5, (x, CT, ZN + d), UP, 2.6, '이마 위 체결', nut=False); fasten_bolt(S5, slope(d, x, 1.6), NO, 2.6, '이마 체결', nut=False)
panel(S5, 'battle-i', '콧등 (배틀무기 I)', slope(44, 5, 1.6), RT, NO, WHITE, exp=(0, 50, -60))
for x in (-25.0, 25.0): fasten_bolt(S5, slope(44, x, 3.2), NO, 3.2, '콧등 체결')
ZC = -41.0; NC = (0.0, -0.5, S60)
crest = lambda d, x, out=0.0, z0=ZC: (x, CT + S60 * d - 0.5 * out, z0 + 0.5 * d + S60 * out)       # 뒤로 선 투구
for pid, tag, z0, d0, xs in (('battle-s', '앞', ZC, 46.5, (-15.0, 15.0)), ('battle-u', '뒤', ZC + 30, 14 + 15.5, (-5.0, 5.0))):
    panel(S5, pid, f'투구 {tag} (배틀무기 {pid[-1].upper()})', crest(d0, 0, 0, z0), RT, NC, WHITE, exp=(0, 100, 20), note='120도 L자로 뒤로 비스듬히 섬')
    for x in xs:
        bracket(S5, 'l-frame-120-2x2', f'투구 {tag} (120도 L자)', (x, CT, z0), FR, UP, exp=(0, 80, 0))
        for d in (4.0, 14.0): fasten_bolt(S5, (x, CF, z0 - d), DN, 2.6, f'투구 {tag} 밑 체결', nut=False)
        fasten_bolt(S5, crest(14, x, 1.6, z0), NC, 2.6, f'투구 {tag} 체결', nut=False)
for sx, sd in SIDES:
    O, I = S(sx)
    panel(S5, 'frame-option-pcb', f'아래턱 옆 {sd} (옵션 PCB)', (59 * sx, DT + 9, -100), BK, O, exp=(30 * sx, 4, -20))
    for z in (-115.0, -95.0): corner(S5, f'아래턱 옆 {sd}', (59 * sx, DT, z), I, UP, [F], [N], exp=(12 * sx, 6, -10))
    panel(S5, 'frame-mid-pcb', f'목 옆판 {sd} (중프레임 PCB)', (59 * sx, DT + 39, -10), UP, O, exp=(40 * sx, 10, 0))
    for z in (-15.0, -5.0): corner(S5, f'목 밑 {sd}', (59 * sx, DT, z), I, UP, [F], [N], exp=(12 * sx, 6, 0))
    corner(S5, f'목 위 {sd}', (59 * sx, CF, -15), I, DN, [F], [N], exp=(12 * sx, 40, 0))
panel(S5, 'battle-g', '아랫입술 (배틀무기 G)', (0, DB, -130), RT, DN, WHITE, exp=(0, -14, -40), note='아래턱 앞 끝 밑에 붙임')
for x in (-35.0, -5.0, 5.0, 35.0): fasten_bolt(S5, (x, DT, -125), UP, 3.2, '아랫입술 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 몸통 (옆판 · 둥근 등)
# ═══════════════════════════════════════════════════════════════════════
S6, WT = '06', DT + 58           # WT = 120.0 몸통 옆판 윗면
for sx, sd in SIDES:
    O, I = S(sx)
    panel(S6, 'frame-half-pcb', f'몸통 옆판 {sd} (반판 PCB 6×8)', (59 * sx, DT + 29, 40), UP, O, exp=(40 * sx, 10, 10))
    for z in (5.0, 15.0, 35.0, 65.0): corner(S6, f'몸통 밑 {sd}', (59 * sx, DT, z), I, UP, [F], [N], exp=(12 * sx, 6, 10))
    pid = 'battle-i' if sx < 0 else 'battle-j'
    panel(S6, pid, f'옆 무늬 {sd} (배틀무기 {pid[-1].upper()})', (60.6 * sx, DT + 44, 45), BK, O, WHITE, exp=(56 * sx, 10, 10))
    R = (-S60 * sx, 0.5, 0.0); NR = (0.5 * sx, S60, 0.0)           # 등판이 올라가는 쪽 · 바깥쪽
    roof = lambda d, z, out=0.0: (59 * sx + R[0] * d + NR[0] * out, WT + R[1] * d + NR[1] * out, z)
    panel(S6, 'frame-half-pcb', f'등판 {sd} (반판 PCB 6×8)', roof(29, 40), R, NR, exp=(20 * sx, 60, 10))
    for z in (15.0, 45.0, 65.0):
        bracket(S6, 'l-frame-120-2x2', f'등판 {sd} (120도 L자)', (59 * sx, WT, z), DN, I, exp=(12 * sx, 40, 10))
        for d in (4.0, 14.0):
            fasten_bolt(S6, (62.2 * sx, WT - d, z), O, 4.2, f'등판 {sd} 옆 · 옆 무늬 체결', nut=False, bolt_id=M10); fasten_bolt(S6, roof(d, z, 1.6), NR, 2.6, f'등판 {sd} 체결', nut=False)
    panel(S6, 'battle-g', f'등줄 {sd} (배틀무기 G)', roof(59, 50, 1.6), BK, NR, WHITE, exp=(16 * sx, 80, 10))
    for z in (5.0, 45.0, 75.0): fasten_bolt(S6, roof(54, z, 3.2), NR, 3.2, f'등줄 {sd} 체결')
    panel(S6, 'battle-g', f'등 무늬 {sd} (배틀무기 G)', roof(29, 40, 1.6), BK, NR, WHITE, exp=(30 * sx, 80, 10))
    for z in (5.0, 35.0, 75.0): fasten_bolt(S6, roof(34, z, 3.2), NR, 3.2, f'등 무늬 {sd} 체결')
    panel(S6, 'frame-option-pcb', f'뒤 옆 {sd} (옵션 PCB)', (59 * sx, DT + 9, 100), BK, O, exp=(30 * sx, 4, 30))
    for z in (85.0, 95.0, 105.0): corner(S6, f'뒤 옆 {sd}', (59 * sx, DT, z), I, UP, [F], [N], exp=(12 * sx, 6, 20))
panel(S6, 'frame-half-pcb', '몸통 뒤판 (반판 PCB 6×8)', (0, DT + 29, 79), UP, BK, exp=(0, 10, 40))
for x in (-15.0, 5.0): corner(S6, '몸통 뒤판 밑', (x, DT, 79), FR, UP, [F], [N], exp=(0, 0, 14))

# ═══════════════════════════════════════════════════════════════════════
# ── 07 꼬리
# ═══════════════════════════════════════════════════════════════════════
S7, TZ = '07', 245.0
panel(S7, 'frame-m16-pcb', '꼬리 (중16 PCB)', (1, DT + 9, 170), BK, LT, exp=(0, 0, 60), note='세워서 뒤로 뻗음')
for z in (95.0, 105.0): corner(S7, '꼬리 밑', (1, DT, z), RT, UP, [F], [N], exp=(0, -6, 40))
panel(S7, 'frame-s12-pcb', '꼬리 끝 세움 띠 (소12 PCB)', (-0.6, DT + 59, TZ), UP, LT, exp=(-10, 0, 80))
for y in (4.0, 14.0): fasten_bolt(S7, (1, DT + y, TZ), RT, 3.2, '꼬리 끝 체결')
for x, y, d, u, tag in ((-2.2, 64 - 1.2, DN, LT, '아래'), (-0.6, 104 + 1.2, UP, RT, '위')):
    panel(S7, 'battle-t', f'말린 꼬리 {tag} (배틀무기 T)', (x, DT + y, TZ + 17.4), d, u, WHITE, exp=(16 * u[0], 0, 100))
for y in (54.0, 64.0): fasten_bolt(S7, (-0.6, DT + y, TZ), RT, 3.2, '말린 꼬리 아래 체결')
for y in (104.0, 114.0): fasten_bolt(S7, (1, DT + y, TZ), RT, 3.2, '말린 꼬리 위 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 08 다리 (바퀴 덮개)
# ═══════════════════════════════════════════════════════════════════════
S8, FY = '08', DT + 28       # 90.0 바퀴 덮개 밑면 (바퀴 꼭대기 80)
for sx, sd in SIDES:
    O, I = S(sx)
    for z, tag in ((-60.0, '앞'), (60.0, '뒤')):
        panel(S8, 'frame-m-pcb', f'{tag} 다리 {sd} (프레임 4×8 PCB)', (89.6 * sx, FY, z), BK, UP, exp=(46 * sx, 20, 0), note='바퀴 위를 덮음')
        for dz in (-15.0, 15.0, 5.0 if z < 0 else -5.0): corner(S8, f'{tag} 다리 {sd}', (60.6 * sx, FY, z + dz), O, DN, [F], [F], exp=(20 * sx, 10, 0))
        pid = 'battle-i' if sx < 0 else 'battle-j'
        panel(S8, pid, f'{tag} 다리 바깥 {sd} (배틀무기 {pid[-1].upper()})', (108.6 * sx, FY - 14, z + 5), BK, O, WHITE, exp=(66 * sx, 10, 0))
        for dz in (-25.0, 5.0, 25.0): corner(S8, f'{tag} 다리 바깥 {sd}', (108.6 * sx, FY, z + dz), I, DN, [N], [F], exp=(56 * sx, 10, 0))
    panel(S8, 'frame-option-pcb', f'옆구리 {sd} (옵션 PCB)', (59 * sx, TOP + 9, 0), BK, O, exp=(30 * sx, 0, 0))
    for z in (-5.0, 5.0): corner(S8, f'옆구리 {sd}', (59 * sx, TOP, z), I, UP, [F], [N], exp=(12 * sx, 0, 0))

for sz, tag, O, I in ((-1.0, '앞가슴', FR, BK), (1.0, '엉덩이', BK, FR)):
    pid = 'battle-i' if sz < 0 else 'battle-j'
    panel(S8, 'frame-m-pcb', f'{tag} (프레임 4×8 PCB)', (0, DB - 19, 99 * sz), RT, O, exp=(0, -6, 30 * sz), note='몸 바닥에서 아래로 늘어뜨려 배터리를 가림')
    for x in (-25.0, -5.0, 25.0): corner(S8, tag, (x, DB, 99 * sz), I, DN, [F], [N], exp=(0, -4, 14 * sz))
    panel(S8, pid, f'{tag} 무늬 (배틀무기 {pid[-1].upper()})', (5, DB - 24, 110.6 * sz), RT, O, WHITE, exp=(0, -6, 70 * sz), note='서포트 10으로 띄움')
    for x, y in ((-35.0, 24), (35.0, 24), (-25.0, 34), (25.0, 34)):
        add_spacer(S8, (x, DB - y, 100.6 * sz), O, 10, f'{tag} 기둥', nut_face=(x, DB - y, 99 * sz), exp=(0, -6, 50 * sz))
        fasten_bolt(S8, (x, DB - y, 112.2 * sz), O, 1.6, f'{tag} 무늬 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
# 실험 부품: 셋째 X자 칸 (부품 수에는 넣지 않음)
_n0 = len(P)
cell(2, K3['bars'])
EXP = P[_n0:]; del P[_n0:]
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'battle-t': 3.5, 'battle-u': 9,
    'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18,
    'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s4-pcb': 1,
    'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'servo-digital': 44,
    'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (CG_Z + WHEEL_Z, WHEEL_Z - CG_Z, 84.5 - abs(CG_X))]     # 앞 · 뒤 · 옆
TIP = {n: (tongue(A_IN, A_IN, n)['tip'][1], tongue(A_OUT, A_OUT, n)['tip'][1]) for n in (2, 3)}       # 서보 축에서 혀 끝까지: 접음 · 폄
SIDE = max(tongue(A_OUT, A_OUT - AIM)['tip'][0], -tongue(A_OUT, A_OUT - AIM)['tip'][0])                # 끝까지 겨눴을 때 혀 끝이 옆으로 간 거리
MOUTH = -(-50.0 - 59 - 20) + SZ        # 서보 축에서 아래턱 앞 끝까지
TONGUE_G = sum(part_mass(p) for p in P if p.get('group') and not p['group'].startswith('wheel'))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('몸 바닥 · CPU', S3)),
    ('04', ('혀 (서보 2 · X자 막대 4)', S4)),
    ('05', ('머리 (눈 · 투구)', S5)),
    ('06', ('몸통 (옆판 · 둥근 등)', S6)),
    ('07', ('말린 꼬리', S7)),
    ('08', ('다리 (바퀴 덮개) · 옆구리', S8)),
    ('09', ('늘어나는 혀 · X자 칸 더하기 실험', None)),
    ('10', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '왼쪽 혀 서보 (Digital)', 'servo-digital', f'안쪽으로 {A_IN}° (접음) ~ {A_OUT}° (폄)'),
    ('OUT2', '오른쪽 혀 서보 (Digital)', 'servo-digital', f'안쪽으로 {A_IN}° (접음) ~ {A_OUT}° (폄). 두 각의 차이는 {AIM}° 안쪽'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 이음 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 밑 앞 · 뒤'),
]

CHANGES = [
    ('혀 서보 축', '(±35, −60)', '(±40, −60). 머리 천장의 볼트 구멍 자리에 맞춤'),
    ('서보 팔', '왼쪽 소7 48mm · 오른쪽 옵션 PCB 2장을 90° 엇갈림', '왼쪽 소7 68mm · 오른쪽 옵션 PCB 2장을 곧게 겹침. 축에서 관절까지는 둘 다 40'),
    ('서보가 도는 각', '12 ~ 57° (차이 20° 안쪽)', f'{A_IN} ~ {A_OUT}° (차이 {AIM}° 안쪽)'),
    ('혀 길이', '72 ~ 158 mm · 옆으로 33', f'{TIP[2][0]:.0f} ~ {TIP[2][1]:.0f} mm · 옆으로 {SIDE:.0f}'),
    ('실험(3칸) 혀 길이', '89 ~ 215 mm', f'{TIP[3][0]:.0f} ~ {TIP[3][1]:.0f} mm. 막대의 층을 바꾸지 않고 한 칸만 더 끼우면 됨'),
    ('이마', '앞을 막지 않음', '120도 L자로 비스듬히 내려오는 판. 서보를 가리고 밑이 입이 됨'),
    ('꼬리', '중프레임 플라스틱 + 소12, 배틀무기 T 2개', '중16 PCB가 뒤로 뻗고 소12가 위로 서서 배틀무기 T 두 장이 말린 고리를 만듦'),
    ('바퀴 덮개', '바퀴 위에만', '위 판과 바깥 판으로 감싸 다리처럼 보이게 함'),
    ('앞가슴 · 엉덩이', '없음', '몸 바닥 앞뒤에서 늘어뜨린 판. 배터리를 가림'),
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
    ('3.1 5×13 프레임', f"{bom['frame-5x13-pcb']}개", bom['frame-5x13-pcb'] <= 3),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '0개', not any(k.startswith('sensor') for k in bom)),
    ('10.7 움직임', f'두 서보 {A_IN}° ~ {A_OUT}° (5° 간격, 차이 {AIM}° 안쪽) × 2칸 · 3칸: check-overlap --sweep', True),
    ('혀 길이', f'서보 축에서 {TIP[2][0]:.0f} ~ {TIP[2][1]:.0f} mm. 3칸이면 {TIP[3][0]:.0f} ~ {TIP[3][1]:.0f} mm', TIP[2][1] - TIP[2][0] > 70),
    ('겨누기', f'두 서보를 {AIM}° 다르게 하면 혀 끝이 옆으로 {SIDE:.0f} mm', SIDE > 25),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', f"{bom['s-hook-35']}개. 모두 맞닿은 2장", bom['s-hook-35'] == 9),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'카멜레온 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'서보 2개로 혀를 {TIP[2][0]:.0f} ~ {TIP[2][1]:.0f} mm로 뻗고 옆으로 {SIDE:.0f} mm 겨눔 · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '09', '늘어나는 혀 · X자 칸 더하기 실험', f'두 서보 {A_IN}° (접음) ~ {A_OUT}° (폄)')
    S = 1.05
    def view(cx, gy, l, r, n, cap):
        X, Y = (lambda x: cx + x * S), (lambda u: gy - u * S)
        k = tongue(l, r, n)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        sv.add(f'<rect x="{X(-59):.1f}" y="{Y(MOUTH):.1f}" width="{118 * S:.1f}" height="{(MOUTH + 20) * S:.1f}" fill="#e3e8ef"/>')
        line((-SX, 0), k['L'], '#d9542b', 9); line((SX, 0), k['R'], '#d9542b', 9)
        dots = [(-SX, 0), (SX, 0), k['L'], k['R'], k['tip']]
        for nm, (a, b) in k['bars'].items():
            line(a, b, '#2fae67' if nm.startswith('tip') else '#e0a800' if nm[0] == 'l' else '#2f6fd6', 7); dots += [a, b, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)] if not nm.startswith('tip') else [a, b]
        for p in dots: sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="3" fill="#ffffff" stroke="#1d2230" stroke-width="1.3"/>')
        sv.text(cx, gy + 44, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 위에서 본 혀 (위쪽이 앞). 주황 = 서보 팔, 노랑 · 파랑 = X자 막대, 초록 = 혀 끝, 회색 = 머리', 12, '#1d2230', 700)
    for i, (l, r, cap) in enumerate(((A_IN, A_IN, f'접음 {TIP[2][0]:.0f} mm'), (A_OUT, A_OUT, f'폄 {TIP[2][1]:.0f} mm'), (A_OUT, A_OUT - AIM, '옆으로 겨눔'))): view(140 + 240 * i, 340, l, r, 2, cap)
    for i, (l, r, cap) in enumerate(((A_IN, A_IN, f'실험(3칸): 접음 {TIP[3][0]:.0f} mm'), (A_OUT, A_OUT, f'실험(3칸): 폄 {TIP[3][1]:.0f} mm'), (A_OUT, A_OUT - AIM, '실험(3칸): 옆으로 겨눔'))): view(140 + 240 * i, 670, l, r, 3, cap)
    x, y = 40, 750
    sv.text(x, y, '② 두 서보를 같이 오므릴 때 혀 끝까지의 거리', 12, '#1d2230', 700); y += 24
    cols = (0, 130, 260, 390)
    for q, s_ in zip(cols, ('서보', '한 칸의 길이', '2칸 (기본)', '3칸 (실험)')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for a in range(A_IN, A_OUT + 1, 6):
        y += 20; k = tongue(a, a)
        for q, s_ in zip(cols, (f'{a}°', f'{2 * k["h"]:.0f} mm', f'{k["tip"][1]:.0f} mm', f'{tongue(a, a, 3)["tip"][1]:.0f} mm')): sv.text(x + q, y, s_, 10.5)
    x, y = 850, 110
    for head, lines in (
        ('③ 왜 조금 오므려도 길게 뻗을까', ('X자 한 칸은 옆으로 좁아진 만큼 앞으로 길어진다', '칸을 이으면 모든 칸이 한꺼번에 같은 만큼 길어진다', '그래서 뻗는 거리 = 한 칸이 길어진 거리 × 칸 수', '혀 끝의 짧은 막대는 반 칸만큼 더 간다')),
        ('④ 실험: 칸을 하나 더 이으면?', ('소7 68mm 2장과 후크 3개로 X자 한 칸을 더 만든다', f'서보는 똑같이 돌리는데 늘어나는 거리가 {TIP[2][1] - TIP[2][0]:.0f} mm에서 {TIP[3][1] - TIP[3][0]:.0f} mm가 된다', '대신 관절이 늘어 혀 끝이 더 처지고 흔들린다', '접었을 때도 혀 끝이 입 밖으로 나와 있다. 정상이다')),
        ('⑤ 꼭 지킬 것', (f'두 서보를 {A_IN}°에 맞추고 혀를 접은 채 허브를 끼운다', f'두 서보의 각도 차이는 {AIM}°를 넘기지 않는다', f'{A_OUT}°보다 더 오므리지 않는다. 겹침을 검사한 범위다', '달릴 때는 혀를 접는다')),
        ('⑥ 무게와 넘어짐', (f'혀 {TONGUE_G:.0f} g (서보 팔 포함)', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '무게로 셈한 값이다. 혀가 처지는 정도는 실물에서 잰다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '10', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/chameleon/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/chameleon_blueprint.py` · 검사: `node tools/check-rules.mjs chameleon` · `node tools/check-overlap.mjs chameleon --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('서보 두 개로 X자 두 칸짜리 혀를 뻗고 겨누는 방법, 막대 길이, 셋째 칸을 더하는 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 혀 (OUT1 · OUT2) | 두 서보 {A_IN} ~ {A_OUT}° · 서보 축에서 {TIP[2][0]:.0f} ~ {TIP[2][1]:.0f} mm · 옆으로 {SIDE:.0f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 혀를 접은 값입니다.')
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
    'tongue': {'servo': [SX, SZ], 'y': HY, 'arm': RA, 'half': HB, 'in': A_IN, 'out': A_OUT, 'aim': AIM, 'cells': 2},
    'reachMm': {str(n): [round(v) for v in TIP[n]] for n in TIP}, 'sideMm': round(SIDE),
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WHEEL_Z * sz], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s4-pcb'], ['s-hook-35', 'frame-option-pcb'], ['s-hook-35', 'frame-s5-pcb'],
        ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-main-pcb'], ['s-hook-35', 'frame-half-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'chameleon'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'chameleon', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 카멜레온 조립 데이터 — tools/chameleon_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('// 실험 모드에서 더 잇는 셋째 X자 칸\nexport const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'카멜레온 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 혀 {TIP} 옆 {SIDE:.0f} · 혀 무게 {TONGUE_G:.0f} · {[(k, v) for k, v in sorted(bom.items()) if k in ("frame-main-pcb", "frame-half-pcb", "battle-i")]}')
