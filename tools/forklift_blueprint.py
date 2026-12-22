# 지게차 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/forklift/1단계_구조설계.md
#   배우는 것 = 무게중심과 받침점 (초등 3학년). 앞바퀴가 받침점이고 뒤쪽 무게추가 짐과 맞선다. 서보 하나가 평행사변형 링크로 포크를 수평으로 든다. 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/forklift_blueprint.py → forklift/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/forklift/assembly.js
#        검사: node tools/check-rules.mjs forklift · node tools/check-overlap.mjs forklift --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'forklift')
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
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-5x13-pcb': '프레임 [PCB] 5×13',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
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

ROBOT_NAME = '지게차 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
TOP = 29.4                  # 차체 윗면 (해머 · 코끼리 차체와 같음)
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE = 40.0
WZ_F, WZ_R = -30.0, 60.0    # 앞바퀴 축 (= 받침점) · 뒷바퀴 축
COL_B = MF_T + 10           # 40.4 기둥 발 아랫면
OY, OZ = COL_B + 49, -50.0  # 89.4 서보 축
ARM = 60.0                  # 팔 · 수평 막대 길이 (소7 78mm 구멍 −25 ~ 35)
GAP = 35.0                  # 팔과 수평 막대의 간격 (평행사변형의 짧은 변)
GD = -12.6                  # 왼팔 바깥 면 = 휠가이드 면 x
XL, XR = -11.0, 11.2        # 포크 옆판 바깥 면 (왼 · 오른) = 팔 안쪽 면
SV_MIN, SV_MAX = -42.0, 40.0        # 서보: 0° = 팔이 수평, + = 위로
CB = OY + GAP + 24          # 148.4 위 가로대 아랫면
CN = CB + 1.6 + 5           # 155.0 머리 지붕 아랫면
FL_B = MF_T + 25            # 55.4 바닥 아랫면
FL_T = FL_B + 1.6           # 57.0
HD_B = FL_T + 38            # 95.0 엔진실 지붕 아랫면
HD_T = HD_B + 1.6           # 96.6
FD = HD_T + 5              # 101.6 바퀴 덮개 아랫면
BX = 100.0                  # 무게추 상자 가운데 z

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

add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 1.6 + 4.75, -16), (48, 9.5, 28), BLUE, note='이음 판 위 · 구멍 (±15, -5)',
    origin=(0, TOP + 1.6, -16.0), xdir=(-1, 0, 0), up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 포크 올리기',
    h='구멍 2곳에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 앞 배터리 귀를 한 번에 + 아래 너트')
for bx in (-15.0, 15.0):
    fasten_bolt(S1, (bx, TOP + 3.2, -5.0), UP, 1.6 * 3 + 2.5, '블루투스 · 앞 배터리 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 기둥 (서보 기둥 4 · 옆 창틀 · 위 가로대)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
COL_Z = (OZ - 15, OZ + 35)  # -65 · -15
for sx, sd in SIDES:
    for cz, tag in zip(COL_Z, ('앞', '뒤')):
        for bx in (35.0 * sx, 45.0 * sx):
            add_spacer(S3, (bx, MF_T, cz), UP, 10, '기둥 받침', nut_face=(bx, BOT, cz), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
            fasten_bolt(S3, (bx, COL_B + 1, cz), UP, 1.0, f'기둥 {tag} 발 체결', nut=False)
        bracket(S3, 'l-frame-2x6', f'기둥 {sd} {tag} (L자 2×6)', (31 * sx, COL_B, cz), (sx, 0, 0), UP, exp=(8 * sx, 30, 0))
        panel(S3, 'frame-s7-pcb', f'기둥 이음 {sd} {tag} (소7 68mm PCB)', (32 * sx, OY + 25, cz), UP, (sx, 0, 0), exp=(20 * sx, 40, 0), note='기둥 맨 위 두 구멍에서 위로 이어 올림')
        for y in (OY + 25, OY + 55):
            add_spacer(S3, (33.6 * sx, y, cz), (sx, 0, 0), 5, '창틀 받침', nut_face=(32 * sx, y, cz), exp=(28 * sx, 40, 0))
            fasten_bolt(S3, (40.2 * sx, y, cz), (sx, 0, 0), 1.6, '창틀 체결', nut=False)
    panel(S3, 'frame-m-pcb', f'옆 창틀 {sd} (중프레임 4×8 PCB)', (38.6 * sx, OY + 40, -40), BK, (sx, 0, 0), exp=(44 * sx, 40, 0), note='서보 몸통보다 위에서 앞뒤 기둥을 이음')
    for z in (-35.0, -25.0): corner(S3, f'가로대 받침 {sd}', (38.6 * sx, CB, z), (-sx, 0, 0), DN, [F], [N], exp=(14 * sx, 56, 0))
add(S3, 'servo-digital', '포크 서보 OUT1 (서보모터)', (GD - 28.5, OY, OZ + 10), (33, 20, 40), BLACK, 'servo', '축이 오른쪽(+X)을 봄',
    origin=(GD - 45, OY, OZ + 10), shaft=(GD - 4.8, OY, OZ), up=RT, xdir=BK, exp=(-40, 24, 0), h='귀 구멍 4곳을 왼 기둥 맨 위 두 구멍에 볼트 3×10 + 너트')
panel(S3, 'frame-mid-pcb', '오른쪽 축 받침 판 (중프레임 PCB)', (31, OY, OZ), BK, LT, exp=(-12, 0, 0), note='오른 기둥 안쪽에 세움')
for cz in COL_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S3, (-31, OY + dy, cz), RT, 5.0, '서보 귀 · 기둥 이음 체결')
        fasten_bolt(S3, (29.4, OY + dy, cz), LT, 4.2, '축 받침 판 · 기둥 이음 체결')
add_spacer(S3, (29.4, OY, OZ), LT, 15, '오른쪽 축 받침', nut_face=(31, OY, OZ), exp=(-24, 0, 0), note='끝에 오른팔을 볼트로 달고 이 볼트를 축으로 돈다')
for z, tag in ((OZ, '앞'), (-30.0, '뒤')):
    panel(S3, 'frame-m6-pcb', f'위 가로대 {tag} (중6 PCB)', (0, CB, z), RT, UP, exp=(0, 60, 0))
# 수평 막대를 거는 고리 판: 가로대 밑에 매달림
for sx, sd, x in ((-1.0, '왼', XL), (1.0, '오른', XR)):
    xi = x - 1.6 * sx
    panel(S3, 'frame-s3-pcb', f'수평 막대 고리 {sd} (소3 PCB)', (x, OY + GAP + 10, OZ), UP, (-sx, 0, 0), exp=(0, 44, 0), note='맨 아래 구멍에 수평 막대를 후크로 끼움')
    bracket(S3, 'l-frame-2x1', f'수평 막대 고리 받침 {sd} (L자 2×1)', (xi, CB, OZ), DN, (-sx, 0, 0), exp=(0, 52, 0))
    fasten_bolt(S3, (x, CB - 14, OZ), (sx, 0, 0), 2.6, '수평 막대 고리 체결')
    fasten_bolt(S3, (xi - 4 * sx, CB + 1.6, OZ), UP, 2.6, '수평 막대 고리 받침 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 포크 (팔 2 · 수평 막대 2 · 포크 틀). 조립 자세 = 팔이 수평
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
A, K, G = 'arm', 'link', 'fork'
CZ_ = OZ - ARM              # -110 포크 쪽 관절 z (조립 자세)
PF = CZ_ - 9                # -119 앞판 뒷면
add(S4, 'wheel-guide-30-servo', '팔 허브 (휠가이드 서보)', (GD - 4, OY, OZ), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=(GD, OY, OZ), xdir=UP, up=LT, exp=(10, 0, 0), group=A, h='서보 출력축에 끼움')
for sx, sd, x in ((-1.0, '왼', GD), (1.0, '오른', XR)):
    o = x if sx < 0 else x + 1.6            # 팔 · 막대의 바깥 면
    panel(S4, 'frame-s8-pcb', f'팔 {sd} (소7 78mm PCB)', (x, OY, OZ - 25), FR, RT, exp=(0, 0, -40), group=A, note='둘째 구멍 = 축, 끝 구멍 = 포크')
    panel(S4, 'frame-s8-pcb', f'수평 막대 {sd} (소7 78mm PCB)', (x, OY + GAP, OZ - 25), FR, RT, exp=(0, 20, -40), group=K, note='팔과 길이가 같아 포크가 늘 수평')
    hook(S4, f'포크 아래 관절 {sd} (후크 S35)', (o, OY, CZ_), (sx, 0, 0), G)
    hook(S4, f'포크 위 관절 {sd} (후크 S35)', (o, OY + GAP, CZ_), (sx, 0, 0), G)
    hook(S4, f'수평 막대 고정 관절 {sd} (후크 S35)', (o, OY + GAP, OZ), (sx, 0, 0))
    px = XL if sx < 0 else XR
    panel(S4, 'frame-mid-pcb', f'포크 옆판 {sd} (중프레임 PCB)', (px, OY, CZ_), UP, (-sx, 0, 0), exp=(0, 0, -80), group=G)
    for v in ((15.0, -15.0) if sx < 0 else (25.0, -25.0)):
        corner(S4, f'포크 옆판 받침 {sd}', (px - 1.6 * sx, OY + v, PF), (-sx, 0, 0), BK, [F], [N], exp=(0, 0, -100), group=G)
for dz in (-10.0, 10.0):
    fasten_bolt(S4, (XL, OY, OZ + dz), RT, 4.0, '팔 허브 체결', bolt_id='bolt-m3x10', group=A)
    fasten_bolt(S4, (XR, OY, OZ + dz), LT, 3.2, '오른팔 덧판 체결', group=A)
fasten_tapping(S4, (XL, OY, OZ), RT, '팔 서보 축 고정', group=A)
panel(S4, 'frame-s3-pcb', '오른팔 덧판 (소3 PCB)', (XR + 1.6, OY, OZ), FR, RT, exp=(8, 0, -40), group=A, note='왼팔과 거리를 맞춤')
fasten_bolt(S4, (XR, OY, OZ), LT, 3.2, '오른팔 축 볼트', nut=False, group=A)
panel(S4, 'frame-half-pcb', '포크 앞판 (반판 PCB 6×8)', (0, OY, PF), RT, FR, exp=(0, 0, -120), group=G)
TF = PF - 1.6               # -120.6 앞판 앞면
FT = OY - 39                # 50.4 포크 윗면 (조립 자세)
for sx, sd in SIDES:
    for x in (15.0, 25.0): corner(S4, f'포크 받침 {sd}', (x * sx, FT, TF), FR, UP, [F], [N] if x * sx == 15 else [N, F], exp=(0, 0, -140), group=G)
    panel(S4, 'frame-mid-pcb', f'포크 {sd} 뒤 (중프레임 PCB)', (20 * sx, FT - 1.6, TF - 39), FR, UP, exp=(0, 0, -160), group=G)
    panel(S4, 'frame-mid-pcb', f'포크 {sd} 앞 (중프레임 PCB)', (20 * sx, FT - 3.2, TF - 79), FR, UP, exp=(0, -6, -190), group=G)
    for z in (44.0, 74.0):
        for dx in (-5.0, 5.0): fasten_bolt(S4, (20 * sx + dx, FT, TF - z), UP, 3.2, '포크 이음 체결', group=G)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 운전석 · 엔진실 (바닥 · CPU · 의자 · 핸들 · 바퀴 덮개)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
panel(S5, 'frame-main-plastic', '바닥 (메인 플라스틱 8×12)', (0, FL_B, 60), BK, UP, exp=(0, 20, 20))
for sx, sd in SIDES:
    for z in (25.0, 75.0):
        add_spacer(S5, (35 * sx, MF_T, z), UP, 25, '바닥 기둥', nut_face=(35 * sx, BOT, z), exp=(0, 10, 10), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        fasten_bolt(S5, (35 * sx, FL_T, z), UP, 1.6, '바닥 체결', nut=False)
CPU_B = FL_T + 10
for bx, bz in ((25.0, 75.0), (-25.0, 75.0), (25.0, 5.0)):
    add_spacer(S5, (bx, FL_T, bz), UP, 10, 'CPU 받침', nut_face=(bx, FL_B, bz), exp=(0, 28, 20))
    fasten_bolt(S5, (bx, CPU_B + 1.6, bz), UP, 1.6, 'CPU 체결', nut=False)
add(S5, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-2.5, CPU_B + 6.75, 37.5), (61, 13.5, 81), WHITE, note='의자 밑 엔진실. 앞이 열려 있어 선을 꽂기 쉬움',
    origin=(-2.5, CPU_B, 37.5), xdir=FR, up=UP, exp=(0, 46, 20), h='받침 3개에 볼트 3×6')
for sx, sd in SIDES:
    panel(S5, 'frame-m-pcb', f'엔진실 옆벽 {sd} (중프레임 4×8 PCB)', (39 * sx, FL_T + 19, 40), BK, (sx, 0, 0), exp=(46 * sx, 30, 20))
    for z in (15.0, 45.0, 65.0): corner(S5, f'엔진실 옆벽 {sd} 받침 아래', (39 * sx, FL_T, z), (-sx, 0, 0), UP, [F], [N], exp=(14 * sx, 28, 20))
    for z in (15.0, 65.0): corner(S5, f'엔진실 옆벽 {sd} 받침 위', (39 * sx, HD_B, z), (-sx, 0, 0), DN, [F], [N], exp=(14 * sx, 34, 20))
panel(S5, 'frame-main-pcb', '엔진실 지붕 (메인 PCB 8×12)', (0, HD_B, 40), RT, UP, exp=(0, 60, 20))
# 의자
ST = HD_T + 10 + 1.6        # 108.2 앉는 판 윗면
for z in (40.0, 60.0):
    panel(S5, 'frame-option-pcb', '의자 앉는 판 (옵션 PCB)', (0, ST - 1.6, z), RT, UP, exp=(0, 90, 20))
    for sx in (-1, 1):
        for dz in (-5.0, 5.0):
            add_spacer(S5, (15 * sx, HD_T, z + dz), UP, 10, '의자 다리', nut_face=(15 * sx, HD_B, z + dz), exp=(0, 76, 20))
            fasten_bolt(S5, (15 * sx, ST, z + dz), UP, 1.6, '의자 앉는 판 체결', nut=False)
for i, tag in ((9.0, '아래'), (29.0, '위')): panel(S5, 'frame-option-pcb', f'의자 등받이 {tag} (옵션 PCB)', (0, ST + i, 69), RT, BK, exp=(0, 90, 44))
for x in (-5.0, 5.0): corner(S5, '의자 등받이 받침', (x, ST, 69), FR, UP, [F], [N, F], exp=(0, 96, 30))
for x in (-15.0, 15.0):
    panel(S5, 'frame-s4-pcb', '의자 등받이 이음 (소4 PCB)', (x, ST + 19, 70.6), UP, BK, exp=(0, 90, 54))
    for dy in (14.0, 24.0, 34.0): fasten_bolt(S5, (x, ST + dy, 69), FR, 3.2, '의자 등받이 체결')
# 핸들
for z in (5.0, 25.0): add_spacer(S5, (0, HD_T, z), UP, 20, '핸들 기둥', nut_face=(0, HD_B, z), exp=(0, 76, 0))
add(S5, 'wheel-guide-30-nylon', '핸들 (휠가이드 Ø30)', (0, HD_T + 24, 15), (30, 8, 30), BLACK, 'disc', '운전대', axis=1, origin=(0, HD_T + 20, 15), xdir=RT, up=UP, exp=(0, 100, 0), h='구멍 2곳을 핸들 기둥에 볼트 3×6')
for z in (5.0, 25.0): fasten_bolt(S5, (0, HD_T + 22.7, z), UP, 2.7, '핸들 체결', nut=False)
# 바퀴 덮개: 엔진실 지붕 옆으로 길게
for sx, sd in SIDES:
    for z in (5.0, 25.0, 45.0, 55.0):
        add_spacer(S5, (55 * sx, HD_T, z), UP, 5, f'바퀴 덮개 받침 {sd}', nut_face=(55 * sx, HD_B, z), exp=(40 * sx, 66, 0), note='서보 몸통보다 높게 띄움')
        fasten_bolt(S5, (55 * sx, FD + 1.6, z), UP, 1.6, f'바퀴 덮개 {sd} 체결', nut=False)
    panel(S5, 'frame-5x13-pcb', f'바퀴 덮개 {sd} (5×13 PCB)', (70 * sx, FD, 20), BK, UP, exp=(60 * sx, 70, 0), note='앞바퀴와 뒷바퀴를 함께 덮음')
    for h, tag in ((FR, '앞'), (BK, '뒤')):
        e = lambda x: (x * sx, FD, 20 + 59 * h[2])
        slope(S5, 'frame-option-pcb', f'바퀴 덮개 {sd} {tag} 비탈 (옵션 PCB)', e(80.0), h, 9.0)
        for x in (65.0, 85.0):
            bracket(S5, 'l-frame-120-2x2', f'바퀴 덮개 {tag} 꺾쇠 (120도 L자)', e(x), tuple(-v for v in h), DN, exp=(20 * sx, 60, 0))
            for q in (4.0, 14.0):       # 앞쪽 안 구멍은 무늬 판까지 함께 조임
                t = 3.2 if (tag == '앞' and q > 5) else 1.6
                fasten_bolt(S5, (x * sx, FD + t, 20 + (59 - q) * h[2]), UP, t, f'바퀴 덮개 {tag} 꺾쇠 체결', nut=False)
            for q in (4.0, 14.0): slope_bolt(S5, e(x), h, q, 1.6, f'바퀴 덮개 {tag} 비탈 체결')
    pid = 'battle-i' if sx > 0 else 'battle-j'
    panel(S5, pid, f'바퀴 덮개 무늬 {sd} (배틀무기 {pid[-1].upper()})', (75 * sx, FD + 1.6, 15), BK, UP, WHITE, exp=(60 * sx, 90, 0))
    for z in (-5.0, 15.0, 35.0): fasten_bolt(S5, (75 * sx, FD + 3.2, z), UP, 3.2, f'바퀴 덮개 무늬 {sd} 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 머리 지붕 (메인 PCB · 뒤 기둥 · 살 · 이름판)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
for z, xs in ((-55.0, (-25.0, 25.0)), (-45.0, (-25.0, 25.0)), (-35.0, (-5.0, 5.0)), (-25.0, (-5.0, 5.0))):
    for x in xs:
        add_spacer(S6, (x, CB + 1.6, z), UP, 5, '지붕 받침', nut_face=(x, CB, z), exp=(0, 74, 0))
        fasten_bolt(S6, (x, CN + 1.6, z), UP, 1.6, '지붕 체결', nut=False)
panel(S6, 'frame-main-pcb', '머리 지붕 (메인 PCB 8×12)', (0, CN, -10), BK, UP, exp=(0, 100, 0), note='떨어지는 짐에서 운전사를 지키는 지붕')
panel(S6, 'frame-mid-pcb', '지붕 뒤 가로대 (중프레임 PCB)', (0, CN - 1.6, 40), RT, UP, exp=(0, 84, 0))
for sx, sd in SIDES:
    panel(S6, 'frame-s3-pcb', f'뒤 기둥 발 {sd} (소3 PCB)', (35 * sx, HD_T, 45), BK, UP, exp=(0, 66, 0))
    for z in (35.0, 45.0):
        add_spacer(S6, (35 * sx, HD_T + 1.6, z), UP, 40, f'뒤 기둥 {sd} 아래', nut_face=(35 * sx, HD_B, z), exp=(0, 72, 0))
        add_spacer(S6, (35 * sx, HD_T + 41.6, z), UP, 15, f'뒤 기둥 {sd} 위', exp=(0, 78, 0), note='아래 기둥의 암나사에 돌려 끼움')
        fasten_bolt(S6, (35 * sx, CN + 1.6, z), UP, 3.2, '지붕 뒤 체결', nut=False)
    fasten_bolt(S6, (35 * sx, HD_T + 1.6, 55), UP, 3.2, '뒤 기둥 발 체결')
for z in (-45.0, -25.0, -5.0, 15.0):
    panel(S6, 'frame-s8-pcb', '지붕 살 (소7 78mm PCB)', (0, CN + 6.6, z), RT, UP, exp=(0, 124, 0))
    for x in (-35.0, 35.0):
        add_spacer(S6, (x, CN + 1.6, z), UP, 5, '지붕 살 받침', nut_face=(x, CN, z), exp=(0, 112, 0))
        fasten_bolt(S6, (x, CN + 8.2, z), UP, 1.6, '지붕 살 체결', nut=False)
for x in (-15.0, 15.0): corner(S6, '이름판 받침', (x, CN + 1.6, -69), BK, UP, [F], [N, F], exp=(0, 110, -10))
panel(S6, 'battle-g', '이름판 (배틀무기 G)', (0, CN + 10.6, -69), RT, FR, WHITE, exp=(0, 110, -40), note='지게차 앞 이마')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 무게추 상자 (위가 열린 상자 · 다 쓴 AA 건전지 6개를 세워 넣음)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
BT = FL_T + 1.6             # 58.6 상자 바닥 윗면
panel(S7, 'frame-m-pcb', '상자 바닥 (중프레임 4×8 PCB)', (0, FL_T, BX), RT, UP, exp=(0, 24, 70))
for x in (-15.0, 15.0):
    for z in (BX - 15, BX + 15): fasten_bolt(S7, (x, BT, z), UP, 3.2, '상자 바닥 체결')
for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
    panel(S7, 'frame-m-pcb', f'상자 {tag}벽 (중프레임 4×8 PCB)', (0, BT + 19, BX + 19 * sz), RT, (0, 0, sz), exp=(0, 30, 70 + 30 * sz), note='창으로 건전지가 보임')
T_ = lambda sz: 3.2 if sz > 0 else 1.6
for sx, sd in SIDES:
    for i, tag in ((9.0, '아래'), (29.0, '위')): panel(S7, 'frame-option-pcb', f'상자 옆벽 {sd} {tag} (옵션 PCB)', (39 * sx, BT + i, BX), BK, (sx, 0, 0), exp=(36 * sx, 30, 70))
    for z in (BX + 5,): corner(S7, f'상자 옆벽 {sd} 받침', (39 * sx, BT, z), (-sx, 0, 0), UP, [(4.0, 3.2, True)], [F], exp=(12 * sx, 30, 70))
    for sz in (-1.0, 1.0):
        z = BX + 15 * sz
        panel(S7, 'frame-s4-pcb', f'상자 모서리 띠 {sd} (소4 PCB)', (40.6 * sx, BT + 19, z), UP, (sx, 0, 0), exp=(48 * sx, 30, 70), note='옆벽 두 장을 이음')
        for dy in ((4.0, 14.0) if sz > 0 else (4.0, 34.0)): fasten_bolt(S7, (42.2 * sx, BT + dy, z), (sx, 0, 0), 3.2, '상자 모서리 띠 체결')
        if sz > 0: corner(S7, f'상자 모서리 {sd}', (39 * sx, BT + 34, BX + 19), (-sx, 0, 0), FR, [(14.0, 3.2, True)], [(4.0, 3.2, True)], exp=(12 * sx, 40, 80))
        for dy in ((24.0,) if sz > 0 else (14.0, 24.0)):
            corner(S7, f'상자 모서리 {sd}', (39 * sx, BT + dy, BX + 19 * sz), (-sx, 0, 0), (0, 0, -sz), [(4.0, T_(sz), True)], [(14.0, 1.6, True)], exp=(12 * sx, 40, 70 + 10 * sz))
panel(S7, 'battle-g', '뒤 이름판 (배틀무기 G)', (0, BT + 29, BX + 20.6), RT, BK, WHITE, exp=(0, 30, 130))
for x in (-5.0, 5.0): fasten_bolt(S7, (x, BT + 34, BX + 22.2), BK, 3.2, '뒤 이름판 체결')
AA_G, AA_C = 6 * 24.0, (0.0, BT + 29, BX)       # 다 쓴 AA 건전지 6개를 3개씩 2줄로 세움. 바닥 볼트 머리 위에 얹힘 (모델에는 그리지 않음)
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
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6,
    'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-5x13-pcb': 14, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m6-pcb': 3.3,
    'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s7-pcb': 1.5,
    'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4,
    's-hook-35': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
FORK_G = sum(part_mass(p) for p in P if p.get('group') == 'fork')
def servo_load(a, load=0.0):
    """포크와 짐을 드는 데 서보에 걸리는 힘 (kg·cm). 평행사변형이라 짐이 포크 어디에 있어도 같다"""
    c = math.cos(a * DEG); m = (FORK_G + load) * ARM * c
    for p in P:
        if p.get('group') in ('arm', 'link'):
            dz, dy = OZ - p['c'][2], p['c'][1] - (OY if p['group'] == 'arm' else OY + GAP)
            m += part_mass(p) * (dz * c - dy * math.sin(a * DEG))
    return m / 10000
def fork_dz(a): return ARM * (1 - math.cos(a * DEG))        # 팔이 a°일 때 포크가 뒤로 물러난 거리
def fork_y(a): return OY + ARM * math.sin(a * DEG) - 39     # 포크 윗면 높이
def cg(a=0.0, aa=0.0):
    """포크를 a°로 들고 건전지 aa g을 넣었을 때 (무게, y, z)"""
    m = TOTAL_G + aa; y = CG_Y * TOTAL_G + aa * AA_C[1]; z = CG_Z * TOTAL_G + aa * AA_C[2]
    return m, (y + FORK_G * ARM * math.sin(a * DEG)) / m, (z + FORK_G * fork_dz(a)) / m
def tip_load(aa, zl):
    """팔이 수평일 때 앞바퀴를 받침점으로 뒷바퀴가 뜨기 시작하는 짐의 무게 (g). zl = 짐의 자리 z"""
    m, _, z = cg(0.0, aa); return m * (z - WZ_F) / (WZ_F - zl)
LOAD_MID, LOAD_END = CZ_ - 52, CZ_ - 110
TIP = {(aa, tag): tip_load(aa, zl) for aa in (0.0, AA_G) for tag, zl in (('가운데', LOAD_MID), ('끝', LOAD_END))}
_m, _y, _z = cg(0.0, AA_G)
TILT = [math.degrees(math.atan2(d, _y)) for d in (_z - WZ_F, WZ_R - _z, 84.5 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바퀴가 닿는 곳, 건전지를 넣고 짐 없이)
SERVO_LOAD, SERVO_300 = servo_load(0), servo_load(0, 300)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2 · 블루투스)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('기둥 (서보 기둥 4 · 옆 창틀 · 위 가로대)', S3)),
    ('04', ('포크 (팔 2 · 수평 막대 2 · 포크 틀)', S4)),
    ('05', ('운전석 · 엔진실 (바닥 · CPU · 의자 · 바퀴 덮개)', S5)),
    ('06', ('머리 지붕 (지붕 · 뒤 기둥 · 이름판)', S6)),
    ('07', ('무게추 상자 (AA 건전지 6개)', S7)),
    ('08', ('포크 올리기 · 무게추 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '포크 서보 (Digital)', 'servo-digital', '−42° (내림) ~ +40° (올림), 조립 자세 0° (팔이 수평)'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 이음 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 아래 앞 · 뒤'),
]

CHANGES = [
    ('팔과 수평 막대 간격', '40 mm', '35 mm. 위 고리 L자와 가로대 구멍이 이 간격에서 맞음. 막대 길이는 60 그대로라 포크는 늘 수평'),
    ('팔 · 포크 옆판', '왼 x −11, 오른 9.4', '왼 −12.6, 오른 11.2. 기둥을 위로 잇는 소7 68mm을 서보 귀 사이에 끼워 1.6 옮김'),
    ('서보 범위', '−45° ~ +40°', '−42° ~ +40°. 포크 밑 볼트가 바닥에 닿지 않게'),
    ('기둥 옆판', '반판 PCB + ㅁ자', 'ㅁ자(중프레임 4×8) 한 장씩을 서포트 5 위에. 기둥 이음은 소7 48mm 대신 소7 68mm로 가로대까지'),
    ('머리 지붕', 'y 159 · 뒤 ㅁ자 기둥', 'y 155, 긴 쪽이 앞뒤. 뒤는 서포트 40 + 15 기둥 4개'),
    ('바퀴 덮개', '앞뒤 따로', '5×13 한 장씩으로 앞뒤 바퀴를 함께 덮음 (5×13 2개). 흰 배틀무기 I · J를 위에'),
    ('무게추 상자', '볼트 4개로 떼는 상자, z 102', '바닥 뒤 끝(z 100)의 위가 열린 상자. 상자를 떼지 않고 건전지만 넣고 뺌'),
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
    ('3.1 5×13 프레임', '2개 (바퀴 덮개)', bom['frame-5x13-pcb'] == 2),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', '서보 −42° ~ +40° (2.5° 간격): check-overlap --sweep', True),
    ('넘어짐', f'짐이 없을 때 앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '6개. 모두 맞닿은 2장', bom['s-hook-35'] == 6),
    ('포크 서보 힘', f'빈 포크 {SERVO_LOAD:.2f}, 짐 300 g에 {SERVO_300:.2f} kg·cm (서보 4)', SERVO_300 < 3),
    ('무게추 실험', f'포크 끝에서 넘어지기 시작하는 짐: 건전지 없이 {TIP[0.0, "끝"]:.0f} g, 6개 넣고 {TIP[AA_G, "끝"]:.0f} g', TIP[0.0, '끝'] < 300 < 350 < TIP[AA_G, '끝']),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'지게차 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'포크 높이 {fork_y(SV_MIN):.0f} ~ {fork_y(SV_MAX):.0f} mm · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '포크 올리기 · 무게추 실험', '서보 하나 · −42° (내림) ~ +40° (올림)')
    S, cx, gy = 1.35, 400, 430
    X, Y = (lambda z: cx + z * S), (lambda y: gy - y * S)
    def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
    def dot(p, r=4, f='#ffffff'): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r}" fill="{f}" stroke="#1d2230" stroke-width="1.6"/>')
    def body():
        for z0, z1, y0, y1 in ((-79, 79, BOT, TOP), (-79, -1, OY + 21, CB), (0, 120, FL_B, FL_T), (1, 79, FL_T, HD_B), (-39, 79, HD_B, HD_T), (-69, 49, CN, CN + 1.6), (32, 48, HD_T, CN), (31, 69, ST - 1.6, ST), (69, 71, ST, ST + 38), (81, 119, FL_T, BT + 38), (-60, -20, OY - 10, OY + 10)):
            sv.add(f'<rect x="{X(z0):.1f}" y="{Y(y1):.1f}" width="{(z1-z0)*S:.1f}" height="{max(2, (y1-y0)*S):.1f}" fill="#e3e7ee" stroke="#9aa3b0"/>')
        for wz in (WZ_F, WZ_R): sv.add(f'<circle cx="{X(wz):.1f}" cy="{Y(40):.1f}" r="{40*S:.1f}" fill="#d5dae3" fill-opacity="0.8" stroke="#6b7280"/>')
        sv.add(f'<line x1="40" y1="{gy}" x2="600" y2="{gy}" stroke="#6b7280"/>')
    def fork(a, col1, col2, col3):
        dz, dy = -ARM * math.cos(a * DEG), ARM * math.sin(a * DEG); z, y = OZ + dz, OY + dy
        line((z, y - 39), (z, y + 39), col3, 9); line((PF - CZ_ + z, y - 39), (PF - CZ_ + z, y + 39), col3, 3); line((TF - CZ_ + z, y - 40), (TF - CZ_ + z - 118, y - 42), col3, 4)
        line((OZ, OY), (z, y), col1, 7); line((OZ, OY + GAP), (z, y + GAP), col2, 7)
        for p in ((OZ, OY), (z, y), (OZ, OY + GAP), (z, y + GAP)): dot(p)
    sv.text(60, 96, '① 옆에서 본 링크 (왼쪽 = 앞. 흐리게 = 올림, 진하게 = 내림)', 12, '#1d2230', 700)
    body(); fork(SV_MAX, '#f3c48f', '#a9c4f1', '#c4c9d2'); fork(SV_MIN, '#e07b00', '#2f6fd6', '#1d2230')
    gy = 850
    sv.text(60, 480, '② 앞바퀴가 시소의 받침점 (팔이 수평일 때)', 12, '#1d2230', 700)
    body(); fork(0, '#e07b00', '#2f6fd6', '#1d2230')
    sv.add(f'<path d="M {X(WZ_F):.1f} {gy} l -11 20 h 22 z" fill="#c8202b"/>')
    fy = fork_y(0)
    sv.add(f'<rect x="{X(LOAD_END) - 20:.1f}" y="{Y(fy) - 60:.1f}" width="40" height="60" fill="#8fd0f0" stroke="#2f6fd6"/>'); sv.text(X(LOAD_END), Y(fy) - 26, '짐', 11, '#1d2230', 700, 'middle')
    for i in range(3):
        for k in range(2): sv.add(f'<circle cx="{X(BX - 10 + 10 * i):.1f}" cy="{Y(BT + 9 + 15 * k):.1f}" r="7" fill="#e0a800" stroke="#1d2230"/>')
    x, y = 690, 110
    sv.text(x, y, '③ 서보 각과 포크 높이 (포크는 늘 수평)', 12, '#1d2230', 700); y += 24
    for a in (-42, -20, 0, 20, 40):
        sv.text(x + 10, y, f'서보 {a:+d}°', 10.5); sv.text(x + 110, y, f'포크 윗면 {fork_y(a):.0f} mm', 10.5); y += 20
    y += 14
    sv.text(x, y, '④ 뒷바퀴가 뜨기 시작하는 짐의 무게', 12, '#1d2230', 700); y += 24
    for aa, tag in ((0.0, '건전지 없음'), (AA_G, '건전지 6개')):
        sv.text(x + 10, y, tag, 10.5); sv.text(x + 130, y, f'포크 가운데 {TIP[aa, "가운데"]:.0f} g', 10.5); sv.text(x + 300, y, f'포크 끝 {TIP[aa, "끝"]:.0f} g', 10.5); y += 20
    y += 14
    for head, lines in (
        ('⑤ 놀이와 실험', ('뒤쪽 무게추를 빼면 짐을 들 때 어떻게 될까?', '300 g쯤 되는 작은 물병을 포크 끝에 싣고 천천히 든다', '상자에 다 쓴 건전지 6개를 세워 넣었을 때와 뺐을 때를 견준다', '손을 가까이 대고 한다. 부품 무게로 셈한 값이라 실물에서 다시 잰다')),
        ('⑥ 꼭 지킬 것', ('서보를 0°에 맞추고 팔을 수평으로 한 채 휠가이드 끼우기', '위아래 막대는 꼭 같은 길이 (소7 78mm). 다르면 포크가 기운다', f'짐은 300 g까지. 서보에 걸리는 힘 {SERVO_300:.1f} kg·cm (서보 4)')),
        ('⑦ 무게중심 (건전지를 넣고 짐이 없을 때)', (f'(x {CG_X:+.0f}, y {_y:.0f}, z {_z:+.0f}) mm · {_m:.0f} g', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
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
    a('1단계 설계서(`/mnt/project-files/forklift/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/forklift_blueprint.py` · 검사: `node tools/check-rules.mjs forklift` · `node tools/check-overlap.mjs forklift --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('평행사변형 링크로 포크를 늘 수평으로 드는 방법, 앞바퀴를 받침점으로 쓰는 무게추 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 포크 (OUT1) | 서보 −42° ~ +40° · 포크 윗면 {fork_y(SV_MIN):.0f} ~ {fork_y(SV_MAX):.0f} mm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 6개를 상자에 넣고 짐이 없을 때 값입니다. 서보를 0°에 맞추고 팔을 수평으로 한 채 휠가이드를 끼웁니다.')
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
    'fork': {'axis': [OZ, OY], 'gap': GAP, 'arm': ARM, 'minDeg': SV_MIN, 'maxDeg': SV_MAX},
    'tip': {'aaG': AA_G, 'aaCenter': list(AA_C), 'loadG': {f'{int(aa)}|{tag}': round(v) for (aa, tag), v in TIP.items()}},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WZ_R if sz > 0 else WZ_F], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-mid-pcb'], ['s-hook-35', 'frame-s3-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'forklift'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'forklift', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 지게차 로봇 조립 데이터 — tools/forklift_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'지게차 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 포크 {fork_y(SV_MIN):.0f}~{fork_y(SV_MAX):.0f} {FORK_G:.0f} g {SERVO_LOAD:.2f}/{SERVO_300:.2f} kg·cm · 넘어지는 짐 {[(k, round(v)) for k, v in TIP.items()]} · 5×13 {bom["frame-5x13-pcb"]}')
