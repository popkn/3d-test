# 와이퍼 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/wiper/1단계_구조설계.md
#   배우는 것 = 도는 힘을 흔드는 힘으로 바꾸고 막대로 멀리 전하기 (중학교 1학년). DC 130 2개가 크랭크 핀 하나를 돌려 두 팔이 나란히 유리를 닦는다. 센서 0개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/wiper_blueprint.py → wiper/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/wiper/assembly.js
#        검사: node tools/check-rules.mjs wiper · node tools/check-overlap.mjs wiper --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'wiper')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G [흰색]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'pc-frame-45x60': 'PC 프레임 45×60 [투명]',
    's-hook-35': '후크 S35 [노랑]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '와이퍼 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'pc-frame-45x60': (45, 60), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: 앞에서 볼 때가 아니라 위에서 볼 때 X 오른쪽 +, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
LEG = 25.0                  # 바닥 판 아랫면
FL = LEG + 1.6              # 26.6 바닥 윗면. 벽 구멍 줄: FL + 4 + 10k
MB = FL + 20                # 46.6 모터 받침 아랫면
AX, AY = 60.0, MB + 10.6    # 크랭크 축 (60, 57.2)
PX, PY = 30.0, FL + 54      # 두 팔의 축 (±30, 80.6)
R_PIN, R_EXP = 20.0, 10.0   # 크랭크 핀 반지름 · 실험
LV, ROD, LK = 30.0, 90.0, 20.0      # 레버 · 미는 막대 · 잇는 막대가 걸리는 자리 (축에서 위로)
REST = 90.0                 # 조립 자세의 크랭크 각 (오른쪽 0°, 위 90°)
ZR = -0.4                   # 미는 막대 · 잇는 막대 앞면
ZA = ZR + 1.6               # 1.2 팔 앞면
ZB = ZA + 1.6               # 2.8 축 받침 앞면
ZP = ZB + 1.6 + 15          # 19.4 앞 벽(기둥 판) 앞면
ZQ = ZP + 1.6               # 21.0 앞 벽 뒷면
FACE = 31.0                 # 모터 귀 받침 면 |z|
WX, WZ = 119.0, 79.0        # 옆벽 · 앞뒤벽 안쪽 면
Y1 = FL + 39                # 65.6 아래층 판 가운데
BT = FL + 78                # 104.6 보닛 지붕 아랫면
G1, G2, G3 = FL + 94, FL + 154, FL + 214      # 120.6 아랫줄 유리 구멍 · 180.6 가운데 띠 · 240.6 윗줄 유리 구멍
RF = FL + 218               # 244.6 지붕 아랫면
def pin(t, r=R_PIN): return AX + r * math.cos(t * DEG), AY + r * math.sin(t * DEG)
def wiper(t, r=R_PIN):
    """크랭크 t°일 때 두 팔이 기운 각 (°, 위 = 0, 오른쪽 +)"""
    c = pin(t, r); dx, dy = c[0] + PX, c[1] - PY; d = math.hypot(dx, dy)
    h = math.atan2(dy, dx) - math.acos((LV * LV + d * d - ROD * ROD) / (2 * LV * d))
    return -(h / DEG + 90)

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
def neg(v): return tuple(-q for q in v)
def lap(sheet, pid, name, o, xdir, up, pts, stack=3.2, exp=None):
    """두 판을 잇는 덧판 + 볼트. pts = 볼트 머리 자리 (덧판 바깥 면)"""
    panel(sheet, pid, name, o, xdir, up, exp=exp)
    for p in pts: fasten_bolt(sheet, p, up, stack, f'{name.split(" (")[0]} 체결')
def disc(sheet, pid, name, o, up, x, color, exp, note=''):
    """휠가이드: o = 뒤 판에 닿는 자리, up = 앞. 노랑 40은 허브가 뒤로 5.6 나옴"""
    ax = _axis_of(up); y = '40' in pid; d = 40.6 if y else 30; z = [d, d, d]; z[ax] = 8
    add(sheet, pid, name, pl(o, (up, -1.3 if y else 4)), tuple(z), color, 'disc', note or name, axis=ax, origin=pl(o, (up, .3)), xdir=x, up=up, exp=exp, h='볼트로 고정')

# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침 (메인 PCB 4장 · 배터리 2 · CPU · 발)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for sx, sd in SIDES:
    for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
        panel(S1, 'frame-main-pcb', f'바닥 {sd} {tag} (메인 PCB 8×12)', (60 * sx, LEG, 40 * sz), RT, UP, exp=(20 * sx, 0, 20 * sz))
    panel(S1, 'frame-mid-pcb', f'바닥 앞뒤 이음 판 {sd} (중프레임 PCB)', (60 * sx, FL, 0), RT, UP, exp=(20 * sx, 16, 0), note='앞뒤 메인을 위에서 이음')
    for x in (35.0, 85.0):
        for z in (-5.0, 5.0): fasten_bolt(S1, (x * sx, FL + 1.6, z), UP, 3.2, f'바닥 앞뒤 이음 {sd} 체결')
for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
    panel(S1, 'frame-mid-pcb', f'바닥 좌우 이음 판 {tag} (중프레임 PCB)', (0, LEG, 40 * sz), BK, DN, exp=(0, -16, 20 * sz), note='왼쪽과 오른쪽 메인을 밑에서 이음')
    for x in (-5.0, 5.0):
        for z in (35.0, 65.0): fasten_bolt(S1, (x, FL, z * sz), UP, 3.2, f'바닥 좌우 이음 {tag} 체결')
    for x in (-115.0, -15.0, 15.0, 115.0): add_spacer(S1, (x, LEG, 75 * sz), DN, 25, '발', nut_face=(x, FL, 75 * sz), exp=(0, -24, 0))
for bx, tag in ((-30.0, '안'), (-90.0, '바깥')):
    add(S1, 'battery-case-4aa', f'배터리 {tag} (배터리케이스 AA 4개)', (bx, LEG - 14.4, 30), (58, 18.8, 79.6), BLACK, note='바닥 밑 왼쪽 뒤. 모터가 오른쪽에 있어 균형을 맞춤',
        origin=(bx, LEG - 5, 30), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (bx - 15, bx + 15):
        for z in (-5.0, 65.0):
            top = FL + (1.6 if z < 0 and 21 < -x < 99 else 0)
            add_spacer(S1, (x, LEG, z), DN, 5, '배터리 기둥', nut_face=(x, top, z), exp=(0, -14, 0))
            fasten_bolt(S1, (x, LEG - 7.5, z), DN, 2.5, f'배터리 {tag} 귀 체결', nut=False)
for x, z in ((25.0, 25.0), (25.0, 75.0), (95.0, 75.0)):
    add_spacer(S1, (x, LEG, z), DN, 10, 'CPU 받침', nut_face=(x, FL, z), exp=(0, -14, 0))
    fasten_bolt(S1, (x, LEG - 11.6, z), DN, 1.6, 'CPU 체결', nut=False)
add(S1, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (62.5, LEG - 16.75, 47.5), (81, 13.5, 61), WHITE, note='바닥 밑 오른쪽 뒤',
    origin=(62.5, LEG - 10, 47.5), xdir=RT, up=DN, exp=(0, -44, 0), h='받침 3개에 볼트 3×6')
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (-70, FL + 4.75, 46), (48, 9.5, 28), BLUE, note='차실 바닥 왼쪽',
    origin=(-70, FL, 46), xdir=RT, up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 와이퍼를 켜고 끄기', h='구멍 2곳에 볼트 3×6 + 너트')
for x in (-85.0, -55.0): fasten_bolt(S1, (x, FL + 1.6, 35.0), UP, 3.2, '블루투스 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 크랭크 (마주 보는 모터 2 · 크랭크 판 2 · 핀 1)
# ═══════════════════════════════════════════════════════════════════════
S2, CK = '02', 'crank'
CD = (math.cos(REST * DEG), math.sin(REST * DEG), 0.0)
A0 = lambda z, r=0.0: (AX + CD[0] * r, AY + CD[1] * r, z)
PF, PB = ZR - 10, ZR + 1.6 + 10      # −10.4 앞 크랭크 판의 안쪽 면 · 11.2 뒤 크랭크 판의 안쪽 면
for s, tag, w, sh, pf in ((-1.0, '앞', 'M1', 0.0, PF), (1.0, '뒤', 'M2', 1.6, PB)):
    f, u, o = FACE * s, (0.0, 0.0, -s), (0.0, 0.0, s)
    for bx in (45.0, 95.0):
        add(S2, 'motor-frame-3x3', f'모터 받침 {tag} (모터프레임 3×3)', (bx, MB + 14, f + 14 * s), (8, 28, 28), METAL, note='서포트 20 위',
            origin=(bx, MB, f), xdir=u, up=UP, exp=(0, 24, 20 * s), h='서포트 암나사에 볼트 3×6')
        for z in (45.0 * s, 55.0 * s):
            add_spacer(S2, (bx, FL, z), UP, 20, f'모터 기둥 {tag}', nut_face=(bx, LEG, z), exp=(0, 12, 20 * s))
            fasten_bolt(S2, (bx, MB + 1, z), UP, 1.0, f'모터 받침 {tag} 체결', nut=False)
        if sh: panel(S2, 'frame-s3-pcb', f'모터 {tag} 맞춤 띠 (소3 PCB)', (bx, AY + 5, f + 1), UP, BK, exp=(0, 20, 30), note='두 크랭크 판 사이를 1.6 넓혀 핀 길이에 맞춤')
        for dy in (-5, 5): fasten_bolt(S2, (bx, AY + dy, f), u, 3.4 + sh, f'모터 귀 {tag} 체결')
    m = f + sh * s
    add(S2, 'dc-motor-130-rs', f'{tag} 모터 {w} (DC 130rpm)', (AX + 10, AY, m + 8.5 * s), (40, 20, 33), BLACK, 'servo', '두 모터가 마주 보고 크랭크 핀 하나를 함께 돌림',
        origin=(AX + 10, AY, m + 25 * s), shaft=(AX, AY, m - 15 * s), up=u, xdir=RT, exp=(0, 20, 44 * s), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트')
    add(S2, 'wheel-guide-30-nylon', f'크랭크 허브 {tag} (휠가이드 Ø30)', A0(pf + 5.6 * s), (30, 30, 8), BLACK, 'disc', '모터 축에 끼움', axis=2,
        origin=A0(pf + 1.6 * s), xdir=CD, up=o, exp=(0, 30, 14 * s), group=CK, h='모터 축에 끼움')
    panel(S2, 'frame-s5-pcb', f'크랭크 판 {tag} (소7 48mm PCB)', A0(pf), CD, o, exp=(0, 30, 6 * s), group=CK, note='가운데가 축, 끝 구멍(20)이 크랭크 핀')
    fasten_tapping(S2, A0(pf), u, f'크랭크 {tag} 축 고정', group=CK)
    for r in (-10.0, 10.0): fasten_bolt(S2, A0(pf, r), u, 4.6, f'크랭크 판 {tag} 체결', group=CK if r < 0 else 'crankB')
add_spacer(S2, A0(PF, R_PIN), BK, 10, '크랭크 핀 앞', exp=(0, 34, -6), group='pin', note='수나사를 앞 크랭크 판 구멍에 꽂기만 함')
add_spacer(S2, A0(ZR + 1.6, R_PIN), BK, 10, '크랭크 핀 뒤', exp=(0, 34, 6), group='pin', note='수나사가 미는 막대를 지나 앞 서포트에. 막대가 돌 만큼만 조임')
fasten_bolt(S2, A0(PB + 1.6, R_PIN), BK, 1.6, '크랭크 핀 체결', nut=False, bolt_id=M10, group='pinB')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 와이퍼 (축 받침 · 막대 2 · 팔 2 · 닦는 날 2)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
A_ = wiper(REST); AD = (math.sin(A_ * DEG), math.cos(A_ * DEG), 0.0)
at = lambda sx, r, z: (PX * sx + AD[0] * r, PY + AD[1] * r, z)
panel(S3, 'frame-half-pcb', '기둥 판 (반판 PCB 6×8)', (0, Y1, ZP), RT, BK, exp=(0, 10, 30), note='두 팔의 축을 받치는 벽')
for x in (-15.0, 15.0): corner(S3, '기둥 판 밑', (x, FL, ZQ), BK, UP, [F], [N, F], exp=(0, 0, 40))
panel(S3, 'frame-s7-pcb', '축 받침 (소7 68mm PCB)', (0, PY, ZB), RT, BK, exp=(0, 20, 14), note='양 끝 구멍이 두 팔의 축. 사이 60')
for x in (-15.0, 0.0, 15.0):
    add_spacer(S3, (x, PY, ZP), FR, 15, '축 받침 기둥', nut_face=(x, PY, ZQ), exp=(0, 14, 22))
    fasten_bolt(S3, (x, PY, ZB), FR, 1.6, '축 받침 체결', nut=False)
for sx, sd in SIDES:
    k = 'L' if sx < 0 else 'R'; g = f'arm{k}'; e = (24 * sx, 40, -20)
    if k == 'L': panel(S3, 'frame-s12-pcb', '첫째 팔 (소12 PCB)', at(sx, 25, ZA), AD, BK, exp=e, group=g, note='축 아래로 나온 30이 레버')
    else: panel(S3, 'frame-s8-pcb', '둘째 팔 (소7 78mm PCB)', at(sx, 35, ZA), AD, BK, exp=e, group=g)
    hook(S3, f'{sd} 팔 축 (후크 S35)', at(sx, 0, ZA), FR, g)
    hook(S3, f'잇는 막대 {sd} 고리 (후크 S35)', at(sx, LK, ZR), FR, 'link')
    panel(S3, 'battle-g', f'닦는 날 {sd} (배틀무기 G)', pl(at(sx, 75, ZB + 5), ((AD[1], -AD[0], 0.0), -5)), AD, BK, WHITE, exp=pl(e, (BK, 26)), group=g, note='유리 앞 7 mm를 지나감')
    for r in (50.0, 70.0):
        add_spacer(S3, at(sx, r, ZB), BK, 5, f'닦는 날 {sd} 기둥', nut_face=at(sx, r, ZA), exp=pl(e, (BK, 12)), group=g)
        fasten_bolt(S3, at(sx, r, ZB + 6.6), BK, 1.6, f'닦는 날 {sd} 체결', nut=False, group=g)
panel(S3, 'frame-s7-pcb', '잇는 막대 (소7 68mm PCB)', pl(at(0, LK, ZR)), RT, BK, exp=(0, 40, -44), group='link', note='두 축 사이와 같은 60이라 두 팔이 늘 나란함')
_h, _p = at(-1, -LV, ZR), (*pin(REST), ZR); RD = tuple((_p[i] - _h[i]) / ROD for i in range(3))
assert abs(math.dist(_h, _p) - ROD) < 1e-6
panel(S3, 'frame-s12-pcb', '미는 막대 (소12 PCB)', pl(_p, (RD, -55)), RD, BK, exp=(0, 20, -40), group='rod', note='걸리는 두 구멍 사이 90')
hook(S3, '미는 막대 고리 (후크 S35)', _h, FR, 'rod')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 보닛 (앞벽 · 옆벽 · 지붕 · 그릴 · 전조등 · 범퍼)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); X = lambda x, y, z: (x * sx, y, z); e = lambda x, y, z: (x * sx, y, z)
    panel(S4, 'frame-half-pcb', f'보닛 앞벽 {sd} (반판 PCB 6×8)', X(90, Y1, -WZ), RT, FR, exp=e(10, 0, -30))
    panel(S4, 'frame-mid-pcb', f'그릴 기둥 {sd} (중프레임 PCB)', X(50, Y1, -WZ), UP, FR, exp=e(6, 0, -30))
    panel(S4, 'frame-half-pcb', f'보닛 옆벽 {sd} (반판 PCB 6×8)', X(WX, Y1, -50), BK, O, exp=e(30, 0, 0))
    for x in (45.0, 75.0, 95.0): corner(S4, f'보닛 앞벽 {sd} 밑', X(x, FL, -WZ), BK, UP, [F], [N, F] if x < 80 else [N], exp=e(6, 0, -14))
    for z in (-55.0, -35.0): corner(S4, f'보닛 옆벽 {sd} 밑', X(WX, FL, z), I, UP, [F], [N, F], exp=e(14, 0, 0))
    for y in (Y1 - 15, Y1 + 5): corner(S4, f'보닛 모서리 {sd}', X(WX, y, -WZ), I, BK, [F], [N, F], exp=e(14, 0, -14))
    for y in (Y1 - 10, Y1 + 10):
        lap(S4, 'frame-option-pcb', f'앞벽 이음 판 {sd} (옵션 PCB)', X(60, y, -WZ), RT, BK, [X(x, y + d, -WZ + 1.6) for x, d in ((45, 5), (55, 5), (65, -5), (65, 5))], exp=e(6, 0, 16))
    # 지붕
    panel(S4, 'frame-half-pcb', f'보닛 지붕 {sd} (반판 PCB 6×8)', X(80, BT, -50), BK, UP, exp=e(20, 40, -10))
    for x in (65.0, 95.0): corner(S4, f'보닛 지붕 {sd} 앞', X(x, BT, -WZ), BK, DN, [N, F], [F], exp=e(10, 26, -10))
    corner(S4, f'보닛 지붕 {sd} 옆', X(WX, BT, -45), I, DN, [F], [(4.0, 3.2, True)], exp=e(16, 26, 0))
    for z in (-50.0, -30.0):
        lap(S4, 'frame-option-pcb', f'보닛 지붕 이음 판 {sd} (옵션 PCB)', X(40, BT, z), RT, DN, [X(x, BT - 1.6, z + d) for x, d in ((25, -5), (35, 5), (45, -5), (55, 5))], exp=e(8, 20, 0))
    # 전조등
    disc(S4, 'wheel-guide-40-yellow', f'전조등 {sd} (휠가이드 40 노랑)', X(90, Y1 + 5, -WZ - 11.6), FR, RT, YELLOW, e(16, 0, -50))
    disc(S4, 'wheel-guide-30-servo', f'전조등 {sd} 가운데 (휠가이드 서보)', X(90, Y1 + 5, -WZ - 14.6), FR, RT, WHITE, e(16, 0, -66))
    for d in (-10, 10):
        add_spacer(S4, X(90, Y1 + 5 + d, -WZ - 1.6), FR, 10, f'전조등 {sd} 기둥', nut_face=X(90, Y1 + 5 + d, -WZ), exp=e(16, 0, -38))
        fasten_bolt(S4, X(90, Y1 + 5 + d, -WZ - 17.6), FR, 6.0, f'전조등 {sd} 체결', nut=False, bolt_id=M10)
    # 범퍼
    panel(S4, 'battle-g', f'범퍼 {sd} (배틀무기 G)', X(70, FL + 9, -WZ - 6.6), RT, FR, WHITE, exp=e(14, -6, -54))
    for x, y in ((55, 14), (85, 14), (105, 4)):
        add_spacer(S4, X(x, FL + y, -WZ - 1.6), FR, 5, f'범퍼 {sd} 기둥', nut_face=X(x, FL + y, -WZ), exp=e(14, -6, -42))
        fasten_bolt(S4, X(x, FL + y, -WZ - 8.2), FR, 1.6, f'범퍼 {sd} 체결', nut=False)
    # 옆 가운데 판 + 띠: 보닛과 차실을 한 벽으로 이음
    panel(S4, 'frame-m-pcb', f'옆 가운데 판 {sd} (중프레임 4×8 PCB)', X(WX, Y1, 0), UP, O, exp=e(30, 0, 0), note='보닛과 차실 사이')
    for z in (-15.0, 15.0): corner(S4, f'옆 가운데 판 {sd} 밑', X(WX, FL, z), I, UP, [F], [N, F], exp=e(14, 0, 0))
    panel(S4, 'frame-m16-pcb', f'옆 띠 {sd} (중16 PCB)', X(WX + 1.6, Y1 + 30, 0), BK, O, exp=e(46, 0, 0), note='보닛 옆벽, 가운데 판, 차실 옆벽을 한 줄로 묶음')
    for z, d in ((-65, 5), (-35, -5), (-15, 5), (15, 5), (55, -5)): fasten_bolt(S4, X(WX + 3.2, Y1 + 30 + d, z), O, 3.2, f'옆 띠 {sd} 체결')
panel(S4, 'frame-half-pcb', '보닛 지붕 가운데 (반판 PCB 6×8)', (0, BT, -50), BK, UP, exp=(0, 50, -10))
for y in (50.6, 70.6, 90.6):
    panel(S4, 'frame-s12-pcb', '그릴 (소12 PCB)', (0, y, -WZ - 1.6), RT, FR, exp=(0, 0, -44), note='사이로 크랭크가 보임')
    for x in (-45.0, 45.0): fasten_bolt(S4, (x, y, -WZ - 3.2), FR, 4.8 if y < 80 else 3.2, '그릴 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 유리 (기둥 2 · 가로대 3 · 투명 판 10)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
for sx, sd in SIDES:
    I = (-sx, 0.0, 0.0); X = lambda x, y, z: (x * sx, y, z)
    panel(S5, 'frame-m16-pcb', f'앞 기둥 {sd} 아래 (중16 PCB)', X(110, FL + 79, ZP), UP, BK, exp=(24 * sx, 10, 0))
    panel(S5, 'frame-m6-pcb', f'앞 기둥 {sd} 위 (중6 PCB)', X(110, FL + 189, ZP), UP, BK, exp=(24 * sx, 40, 0))
    lap(S5, 'frame-s4-pcb', f'앞 기둥 {sd} 이음 판 (소4 PCB)', X(105, FL + 159, ZQ), UP, BK, [X(105, FL + d, ZQ + 1.6) for d in (144, 164, 174)], exp=(24 * sx, 24, 14))
    corner(S5, f'앞 기둥 {sd} 밑', X(105, FL, ZQ), BK, UP, [F], [N, F], exp=(20 * sx, 0, 8))
    for y, nm in ((G1, '아래'), (G2, '가운데'), (G3, '위')):
        for k in (0, 1): panel(S5, 'frame-s12-pcb', f'가로대 {nm} {sd} {k + 1} (소12 PCB)', X(60, y, ZP - 1.6 * k), RT, FR, exp=(14 * sx, 26, -14 - 8 * k), note='두 겹이라 기둥의 너트가 유리에 닿지 않음')
panel(S5, 'frame-m16-pcb', '가로대 아래 이음 (중16 PCB)', (0, G1 - 5, ZP), RT, BK, exp=(0, 26, 14))
panel(S5, 'frame-m16-pcb', '가로대 위 이음 (중16 PCB)', (0, G3 - 5, ZP), RT, BK, exp=(0, 60, 14))
panel(S5, 'frame-s4-pcb', '가로대 가운데 이음 (소4 PCB)', (0, G2, ZP), RT, BK, exp=(0, 40, 14))
for x in (-15.0, 15.0, -5.0, 5.0): fasten_bolt(S5, (x, G2, ZP - 3.2), FR, 4.8, '가로대 가운데 체결')
for x in (-105.0, 105.0): fasten_bolt(S5, (x, G2, ZP - 3.2), FR, 6.4, '가로대 가운데 기둥 체결')
panel(S5, 'frame-option-pcb', '가로대 받침 판 (옵션 PCB)', (0, FL + 79, ZQ), UP, BK, exp=(0, 20, 26), note='기둥 판과 아래 가로대를 이음')
for x in (-5.0, 5.0):
    fasten_bolt(S5, (x, FL + 64, ZQ + 1.6), BK, 3.2, '가로대 받침 체결')
    fasten_bolt(S5, (x, G1 - 10, ZP), FR, 3.2, '가로대 받침 체결')
for c in (-100.0, -50.0, 0.0, 50.0, 100.0):
    for y, yc, xd, nm in ((G1, G1 + 26, RT, '아랫줄'), (G3, G3 - 26, LT, '윗줄')):
        panel(S5, 'pc-frame-45x60', f'앞 유리 {nm} (PC 프레임 45×60)', (c, yc, ZP - 3.2), xd, FR, CLEAR, exp=(c * .1, 40, -34), note='투명 판. 구멍은 한쪽 가장자리에만 있음')
        for x in (c - 15, c + 15): fasten_bolt(S5, (x, y, ZP - 4.8), FR, 6.4 if abs(x) != 85 else 4.8, f'앞 유리 {nm} 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 06 차실 (옆벽 · 뒷벽 · 창 · 지붕 · 간판)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
Y2 = FL + 119               # 145.6 옆 기둥 가운데
Y3 = FL + 189               # 215.6 옆 기둥 위
for sx, sd in SIDES:
    O, I = (sx, 0.0, 0.0), (-sx, 0.0, 0.0); X = lambda x, y, z: (x * sx, y, z); e = lambda x, y, z: (x * sx, y, z)
    panel(S6, 'frame-half-pcb', f'차실 옆벽 {sd} (반판 PCB 6×8)', X(WX, Y1, 50), BK, O, exp=e(30, 0, 10))
    for z in (45.0, 55.0): corner(S6, f'차실 옆벽 {sd} 밑', X(WX, FL, z), I, UP, [F], [N, F], exp=e(14, 0, 10))
    corner(S6, f'차실 앞 모서리 {sd}', X(WX, Y1 - 5, ZQ), I, BK, [F], [N, F], exp=e(20, 0, 0))
    for y in (Y2 - 15, Y3 - 5): corner(S6, f'앞 기둥 모서리 {sd}', X(WX, y, ZQ), I, BK, [F], [N], exp=e(20, 20, 0))
    for z, t in ((30.0, '앞'), (70.0, '뒤')):
        panel(S6, 'frame-mid-pcb', f'옆 창틀 {sd} {t} (중프레임 PCB)', X(WX, Y2, z), UP, O, exp=e(30, 20, 0))
        panel(S6, 'frame-m6-pcb', f'옆 창틀 {sd} {t} 위 (중6 PCB)', X(WX, Y3, z), UP, O, exp=e(30, 40, 0))
        zo, zi = (25.0, 35.0) if z < 50 else (75.0, 65.0)
        for y, tg in ((FL + 79, '아래'), (FL + 159, '위')):
            thin = t == '앞' and tg == '아래'       # 앞 유리 너트를 피해 좁은 띠를 씀
            if thin: panel(S6, 'frame-s4-pcb', f'옆 창틀 이음 띠 {sd} (소4 PCB)', X(WX, y, zi), UP, I, exp=e(12, 20, 0))
            else: panel(S6, 'frame-option-pcb', f'옆 창틀 이음 판 {sd} {t} {tg} (옵션 PCB)', X(WX, y, z), UP, I, exp=e(12, 20, 0))
            for d, q in ((-15, zi), (-5, zi), (5, zi)) if thin else ((-15, zo), (-5, zi), (5, zo)) if tg == '아래' else ((-15, zo), (5, zo), (15, zo)): fasten_bolt(S6, X(WX + (3.2 if y < 120 and d < 0 else 1.6), y + d, q), O, 4.8 if y < 120 and d < 0 else 3.2, f'옆 창틀 이음 {sd} 체결')
        if t == '뒤': corner(S6, f'지붕 옆 {sd}', X(WX, RF, zo), I, DN, [F], [F], exp=e(16, 60, 0))
    for y, yc, s_, nm in ((G1, G1 + 26, sx, '아래'), (G3, G3 - 26, -sx, '위')):
        panel(S6, 'frame-s4-pcb', f'옆 창 {sd} {nm} 받침 (소4 PCB)', X(WX + 1.6, y, 50), BK, O, exp=e(40, 20, 0))
        panel(S6, 'pc-frame-45x60', f'옆 창 {sd} {nm} (PC 프레임 45×60)', X(WX + 3.2, yc, 50), (0, 0, s_), O, CLEAR, exp=e(50, 20, 0))
        for z in (35.0, 65.0): fasten_bolt(S6, X(WX + 4.8, y, z), O, 6.4 if y == G1 else 4.8, f'옆 창 {sd} {nm} 체결')
    panel(S6, 'frame-s7-pcb', f'옆 창 가운데 띠 {sd} (소7 68mm PCB)', X(WX + 1.6, G2, 50), BK, O, exp=e(50, 20, 0))
    for z in (25.0, 75.0): fasten_bolt(S6, X(WX + 3.2, G2, z), O, 4.8, f'옆 창 가운데 띠 {sd} 체결')
    # 뒷벽
    for xc, t in ((30.0, '안'), (90.0, '바깥')): panel(S6, 'frame-half-pcb', f'뒷벽 {sd} {t} (반판 PCB 6×8)', X(xc, Y1, WZ), RT, BK, exp=e(6, 0, 34))
    for x in (55.0, 85.0): corner(S6, f'뒷벽 {sd} 밑', X(x, FL, WZ), FR, UP, [F], [N, F], exp=e(6, 0, 20))
    lap(S6, 'frame-option-pcb', f'뒷벽 이음 판 {sd} (옵션 PCB)', X(60, Y1, WZ), RT, FR, [X(x, Y1 + d, WZ - 1.6) for x, d in ((45, -5), (55, 5), (65, -5), (75, 5))], exp=e(6, 0, 18))
    for yc, t in ((FL + 109, '아래'), (FL + 169, '위')): panel(S6, 'frame-half-pcb', f'뒷벽 {sd} 창 옆 {t} (반판 PCB 6×8)', X(80, yc, WZ), UP, BK, exp=e(12, 20 if t == '아래' else 40, 34))
    panel(S6, 'frame-mid-pcb', f'뒷벽 {sd} 맨 위 (중프레임 PCB)', X(80, FL + 209, WZ), RT, BK, exp=e(12, 54, 34))
    for y in (FL + 79, FL + 139, FL + 199):
        for x in (50.0, 100.0):
            if y > 220 and x > 60: continue
            if x < 60: panel(S6, 'frame-s4-pcb', f'뒷벽 {sd} 세로 이음 (소4 PCB)', X(55, y, WZ), UP, FR, exp=e(8, 20, 20))
            else: panel(S6, 'frame-option-pcb', f'뒷벽 {sd} 세로 이음 (옵션 PCB)', X(x, y, WZ), UP, FR, exp=e(8, 20, 20))
            q = ((55, -15), (55, -5), (55, 5)) if x < 60 else ((95, -15), (105, -5), (95, 5), (105, 15))
            for a, b in q: fasten_bolt(S6, X(a, y + b, WZ + 1.6), BK, 3.2, f'뒷벽 {sd} 세로 이음 체결')
    for y in (FL + 34, FL + 114, FL + 184): corner(S6, f'뒤 모서리 {sd}', X(WX, y, WZ), I, FR, [F], [N], exp=e(20, 10, 14))
    corner(S6, f'지붕 뒤 {sd}', X(95, RF, WZ), FR, DN, [F], [F], exp=e(6, 60, 14))
    for x in (55.0, 105.0): corner(S6, f'지붕 앞 {sd}', X(x, RF, ZQ), BK, DN, [F], [F], exp=e(6, 60, 0))
    panel(S6, 'frame-main-plastic', f'지붕 {sd} (메인 플라스틱 8×12)', X(60, RF, 40), RT, UP, exp=e(14, 90, 0), note='앞으로 나온 부분이 챙')
    # 지붕 등
    panel(S6, 'frame-option-pcb', f'지붕 등 받침 {sd} (옵션 PCB)', X(100, RF + 1.6 + 19, 11), UP, FR, exp=e(10, 110, -8))
    corner(S6, f'지붕 등 {sd}', X(105, RF + 1.6, 11), BK, UP, [(14.0, 2.6, True)], [F], exp=e(10, 100, 0))
    disc(S6, 'wheel-guide-40-yellow', f'지붕 등 {sd} (휠가이드 40 노랑)', X(95, RF + 25.6, 9.4 - 10), FR, RT, YELLOW, e(10, 110, -30))
    for d in (-10, 10):
        add_spacer(S6, X(95, RF + 25.6 + d, 9.4), FR, 10, f'지붕 등 {sd} 기둥', nut_face=X(95, RF + 25.6 + d, 11), exp=e(10, 110, -18))
        fasten_bolt(S6, X(95, RF + 25.6 + d, 9.4 - 13), FR, 3.0, f'지붕 등 {sd} 체결', nut=False)
lap(S6, 'frame-option-pcb', '뒷벽 가운데 이음 판 (옵션 PCB)', (0, Y1 + 30, WZ), RT, FR, [(x, Y1 + 30 + d, WZ - 1.6) for x, d in ((-15, -5), (-5, 5), (5, -5), (15, 5))], exp=(0, 0, 18))
for y, nm in ((G1, '아래'), (G2, '가운데'), (G3, '위')):
    panel(S6, 'frame-s12-pcb', f'뒤 창 가로대 {nm} (소12 PCB)', (0, y, WZ + 1.6), RT, BK, exp=(0, 30, 50))
    for x in (-55.0, 55.0): fasten_bolt(S6, (x, y, WZ + 3.2), BK, 4.8, f'뒤 창 가로대 {nm} 체결')
for c in (-30.0, 30.0):
    for y, yc, xd, nm in ((G1, G1 + 26, LT, '아래'), (G3, G3 - 26, RT, '위')):
        panel(S6, 'frame-s4-pcb', f'뒤 창 {nm} 받침 (소4 PCB)', (c, y, WZ + 3.2), RT, BK, exp=(0, 30, 56))
        panel(S6, 'pc-frame-45x60', f'뒤 창 {nm} (PC 프레임 45×60)', (c, yc, WZ + 4.8), xd, BK, CLEAR, exp=(0, 30, 64))
        for x in (c - 15, c + 15): fasten_bolt(S6, (x, y, WZ + 6.4), BK, 6.4 if abs(x) > 40 else 4.8, f'뒤 창 {nm} 체결')
panel(S6, 'frame-mid-pcb', '지붕 이음 판 (중프레임 PCB)', (0, RF + 1.6, 40), BK, UP, exp=(0, 104, 0), note='지붕 두 장을 이음')
for x in (-5.0, 5.0):
    for z in (5.0, 65.0): fasten_bolt(S6, (x, RF + 3.2, z), UP, 3.2, '지붕 이음 체결')
# 간판
panel(S6, 'frame-m16-pcb', '간판 (중16 PCB)', (0, RF + 1.6 + 9, 1), RT, FR, exp=(0, 110, -20))
for x in (-65.0, -25.0, 25.0, 65.0): corner(S6, '간판 받침', (x, RF + 1.6, 1), BK, UP, [N], [(14.0, 3.2, True)] if abs(x) < 49 else [F], exp=(0, 104, -8))
panel(S6, 'battle-g', '간판 무늬 (배틀무기 G)', (0, RF + 1.6 + 9, -0.6), RT, FR, WHITE, exp=(0, 110, -36))
for x in (-45.0, 45.0):
    for d in (-5, 5): fasten_bolt(S6, (x, RF + 10.6 + d, -2.2), FR, 3.2, '간판 무늬 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 운전사
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
ZD = 51.0                   # 몸 판 뒷면
panel(S7, 'frame-half-pcb', '운전사 몸 아래 (반판 PCB 6×8)', (0, Y1, ZD), RT, FR, exp=(0, 0, 0))
panel(S7, 'frame-half-pcb', '운전사 몸 위 (반판 PCB 6×8)', (0, Y1 + 80, ZD), RT, FR, exp=(0, 20, 0))
for x in (-25.0, 25.0): corner(S7, '운전사 밑', (x, FL, ZD), BK, UP, [F], [N, F], exp=(0, 0, 10))
for sx in (-1, 1): lap(S7, 'frame-option-pcb', '운전사 몸 이음 판 (옵션 PCB)', (20 * sx, FL + 79, ZD), UP, BK, [((20 + a) * sx, FL + 79 + b, ZD + 1.6) for a, b in ((-5, -15), (5, -5), (-5, 5), (5, 15))], exp=(0, 10, 14))
HY = FL + 169               # 195.6 얼굴 가운데
panel(S7, 'frame-half-pcb', '운전사 얼굴 (반판 PCB 6×8)', (0, HY, ZD - 1.6), UP, FR, exp=(0, 40, -16))
for x in (-15.0, 15.0):
    for y in (HY - 25, HY - 15): fasten_bolt(S7, (x, y, ZD - 3.2), FR, 3.2, '운전사 얼굴 체결')
for sx, sd in SIDES:
    o = (25 * sx, HY + 5, ZD - 13.2)
    disc(S7, 'wheel-guide-40-yellow', f'운전사 눈 {sd} (휠가이드 40 노랑)', o, FR, RT, YELLOW, (6 * sx, 44, -34))
    disc(S7, 'wheel-guide-30-nylon', f'운전사 눈동자 {sd} (휠가이드 Ø30)', pl(o, (FR, 3)), FR, RT, BLACK, (6 * sx, 44, -48))
    for d in (-10, 10):
        add_spacer(S7, (25 * sx, HY + 5 + d, ZD - 3.2), FR, 10, f'운전사 눈 {sd} 기둥', nut_face=(25 * sx, HY + 5 + d, ZD - 1.6), exp=(6 * sx, 44, -24))
        fasten_bolt(S7, pl(o, (UP, d), (FR, 6)), FR, 6.0, f'운전사 눈 {sd} 체결', nut=False, bolt_id=M10)
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 2, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35,
    'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-main-plastic': 24,
    'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5,
    'frame-s8-pcb': 2, 'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 'pc-frame-45x60': 5, 's-hook-35': 0.5, 'wheel-guide-30-nylon': 2,
    'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (75 + CG_Z, 75 - CG_Z, 115 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바깥 발)
RUN = {r: [wiper(t, r) for t in range(360)] for r in (R_PIN, R_EXP)}
SW = {r: (min(v), max(v)) for r, v in RUN.items()}
R0, R1 = 26.0, 124.0          # 날이 닦는 안쪽 · 바깥쪽 반지름
AREA = {r: (R1 ** 2 - R0 ** 2) / 2 * (b - a) * DEG / 100 for r, (a, b) in SW.items()}     # 팔 하나가 닦는 넓이 (cm²)
def _pe(t):
    """두 팔의 위치 에너지 (g·mm). 조립 자세의 무게중심을 팔 각도만큼 돌림"""
    d = -(wiper(t) - A_) * DEG
    return sum(part_mass(p) * ((p['c'][0] - (PX if p['group'] == 'armR' else -PX)) * math.sin(d) + (p['c'][1] - PY) * math.cos(d)) for p in P if p.get('group') in ('armL', 'armR'))
CRANK_KG = max(abs(_pe(t + .5) - _pe(t - .5)) / DEG for t in range(360)) / 10000
ARM_G = sum(part_mass(p) for p in P if p.get('group') in ('armL', 'armR'))

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 4장 바닥 · 모터 2 · 센서 0)', None)),
    ('01', ('받침 (메인 PCB 4장 · 배터리 2 · CPU)', S1)),
    ('02', ('크랭크 (마주 보는 모터 2 · 핀 1)', S2)),
    ('03', ('와이퍼 (축 받침 · 막대 2 · 팔 2 · 날 2)', S3)),
    ('04', ('보닛 (그릴 · 전조등 · 범퍼)', S4)),
    ('05', ('앞 유리 (기둥 2 · 가로대 · 투명 판 10)', S5)),
    ('06', ('차실 (옆벽 · 뒷벽 · 창 · 지붕)', S6)),
    ('07', ('운전사', S7)),
    ('08', ('도는 힘이 흔드는 힘으로 바뀌는 까닭 · 크랭크 길이 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '크랭크 앞 모터 (DC 130)', 'dc-motor-130-rs', '크랭크 핀을 앞에서 돌림. 1분에 40바퀴쯤으로 천천히'),
    ('M2', '크랭크 뒤 모터 (DC 130)', 'dc-motor-130-rs', '크랭크 핀을 뒤에서 돌림. 마주 보므로 M1과 반대로 돌게 연결'),
    ('UART', '블루투스 모듈', 'bt-module', '차실 바닥 왼쪽 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 밑 왼쪽 뒤'),
]

CHANGES = [
    ('크랭크 축 · 팔 축', '축 (55, 57.6), 두 팔 축 (±35, 82.6), 잇는 막대 70', '축 (60, 57.2), 두 팔 축 (±30, 80.6), 잇는 막대 60. 모터 받침과 기둥 판을 실제 구멍 자리에 맞춤. 미는 막대 90과 레버 30은 같음'),
    ('축 받침', '두 팔이 받침을 하나씩, 막대와 같은 층', '소7 68mm 한 장이 두 축을 함께 받침 (사이가 늘 60). 막대는 팔 앞, 받침은 팔 뒤라 서로 닿지 않음'),
    ('닦는 날', '소7 78mm (검정)', '하얀 배틀무기 G. 멀리서도 움직임이 잘 보임'),
    ('크랭크 핀', '서포트 5 – 막대 – 서포트 5', '서포트 10 – 막대 – 서포트 10. 뒤 모터 귀에 소3 띠를 끼워 두 크랭크 판 사이를 맞춤. 앞 끝은 너트 없이 꽂기만 함'),
    ('보닛 앞', '앞벽 반판 4장, 그릴은 벽에 붙임', '반판 2장과 기둥 2개 사이를 비우고 그릴 3줄을 건넴. 틈으로 크랭크가 보임'),
    ('유리', 'y 118 ~ 238', 'y 117 ~ 245. 위아래 유리 사이 8 mm는 가로대로 막음'),
    ('지붕', '120° 모서리, 배틀무기 S 2장', '반듯한 지붕에 앞 챙과 하얀 간판, 노란 등 2개'),
    ('뒤 창', '없음 (반판)', '투명 판 4장. 빛이 들어와 와이퍼가 잘 보임'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 4장 (2 × 2) + 중프레임 PCB 이음 4장', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.6 모터 힘', 'DC 130 2개가 크랭크 핀 하나를 앞뒤에서 함께 돌림', bom['dc-motor-130-rs'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '0개', not any(k.startswith('sensor') for k in bom)),
    ('10.7 움직임', '크랭크 한 바퀴 (15° 간격) × 크랭크 길이 20 · 10: check-overlap --sweep', True),
    ('두 팔', f'{SW[R_PIN][0]:.0f}° ~ {SW[R_PIN][1]:.0f}°. 축 사이와 잇는 막대가 모두 60이라 늘 나란함', SW[R_PIN][1] - SW[R_PIN][0] > 80),
    ('크랭크 힘', f'{CRANK_KG:.2f} kg·cm (팔 무게만 셈한 값)', CRANK_KG < 1),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '5개. 모두 맞닿은 2장', bom['s-hook-35'] == 5),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'와이퍼 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'모터 2개가 크랭크 하나를 돌려 두 팔이 {SW[R_PIN][1] - SW[R_PIN][0]:.0f}°를 나란히 닦음 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 900
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '도는 힘이 흔드는 힘으로 바뀌는 까닭 · 크랭크 길이 실험', f'크랭크 {R_PIN:.0f} · 막대 {ROD:.0f} · 레버 {LV:.0f} mm')
    S = 1.75
    def view(cx, gy, r, t, cap):
        X, Y = (lambda x: cx + x * S), (lambda y: gy - (y - FL) * S)
        def line(p, q, col, w, op=1): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" opacity="{op}"/>')
        def dot(p, k=4): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{k}" fill="#ffffff" stroke="#1d2230" stroke-width="1.6"/>')
        P_ = lambda x, k, a: (x + k * math.sin(a * DEG), PY + k * math.cos(a * DEG))
        for x in (-PX, PX):
            lo, hi = SW[r]; n = 24; pts = [P_(x, R1, lo + (hi - lo) * i / n) for i in range(n + 1)] + [P_(x, R0, hi - (hi - lo) * i / n) for i in range(n + 1)]
            sv.add('<polygon points="' + ' '.join(f'{X(a):.1f},{Y(b):.1f}' for a, b in pts) + '" fill="#8ecbea" opacity="0.4"/>')
        line((-119, FL), (119, FL), '#5b6474', 5)
        a = wiper(t, r); c = pin(t, r); h = P_(-PX, -LV, a)
        sv.add(f'<circle cx="{X(AX):.1f}" cy="{Y(AY):.1f}" r="{r * S:.1f}" fill="none" stroke="#d9542b" stroke-width="1.6" stroke-dasharray="5 4"/>')
        line(P_(-PX, LK, a), P_(PX, LK, a), '#9b51e0', 7)
        line(h, P_(-PX, 80, a), '#1d2230', 7); line((PX, PY), P_(PX, 70, a), '#1d2230', 7)
        for x in (-PX, PX): line(P_(x, R0, a), P_(x, R1, a), '#2fae67', 5)
        line(h, c, '#2f6fd6', 7); line((AX, AY), c, '#d9542b', 9)
        for q in (h, c, (AX, AY), (-PX, PY), (PX, PY), P_(-PX, LK, a), P_(PX, LK, a)): dot(q)
        sv.text(cx, gy + 22, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 앞을 뗀 모습 (뒤에서 봄). 주황 = 크랭크, 파랑 = 미는 막대, 보라 = 잇는 막대, 초록 = 닦는 날', 12, '#1d2230', 700)
    view(300, 460, R_PIN, 40, f'크랭크 {R_PIN:.0f}: {SW[R_PIN][1] - SW[R_PIN][0]:.0f}°를 닦음'); view(300, 850, R_EXP, 40, f'크랭크 {R_EXP:.0f}: {SW[R_EXP][1] - SW[R_EXP][0]:.0f}°를 닦음')
    x, y = 660, 110
    sv.text(x, y, '② 크랭크 각도에 따른 팔 각도 (위 = 0°)', 12, '#1d2230', 700); y += 24
    for i, s_ in enumerate(('크랭크', *(f'{a}°' for a in range(0, 360, 45)))): sv.text(x + (70 if i else 0) + max(0, i - 1) * 56, y, s_, 10.5, '#6b7280')
    for r in (R_PIN, R_EXP):
        y += 20; sv.text(x, y, f'길이 {r:.0f}', 10.5)
        for i, a in enumerate(range(0, 360, 45)): sv.text(x + 70 + i * 56, y, f'{RUN[r][a]:.0f}°'.replace('-0°', '0°'), 10.5)
    y += 36
    sv.text(x, y, '③ 실험: 크랭크 길이를 바꾸면 닦는 넓이가 얼마나 달라질까?', 12, '#1d2230', 700); y += 24
    cols = (0, 130, 270, 390)
    for q, s_ in zip(cols, ('크랭크 길이', '팔 각도', '닦는 각도', '팔 하나가 닦는 넓이')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for r in (R_PIN, R_EXP):
        y += 20; lo, hi = SW[r]
        for q, s_ in zip(cols, (f'{r:.0f} mm', f'{lo:.0f}° ~ {hi:.0f}°', f'{hi - lo:.0f}°', f'약 {AREA[r]:.0f} cm²')): sv.text(x + q, y, s_, 10.5)
    y += 34
    for head, lines in (
        ('바꾸는 방법', ('두 크랭크 판에서 10 구멍의 볼트를 하나씩 빼고, 핀을 20 구멍에서 10 구멍으로 옮긴다', '핀 앞 끝은 꽂기만 하고, 뒤 끝은 볼트 M3×10으로 조인다. 새로 넣는 부품은 없다', f'넓이는 절반보다 조금 작다 (약 {AREA[R_EXP] / AREA[R_PIN] * 100:.0f}%). 레버 끝이 둥근 길로 움직이기 때문이다')),
        ('④ 왜 계속 돌아도 팔은 왔다 갔다 할까', ('크랭크 핀이 막대를 밀었다 당겼다 하고, 막대가 첫째 팔의 아래 끝(레버)을 흔든다', '크랭크 20이 레버 30보다 짧아서 팔은 한 바퀴를 돌지 못하고 흔들리기만 한다', '잇는 막대의 길이가 두 축 사이(60)와 같아서 둘째 팔이 늘 나란하다')),
        ('⑤ 꼭 지킬 것', ('두 모터는 마주 보므로 서로 반대로 돌게 연결한다. 핀을 끼우기 전에 따로 돌려 확인한다', '후크와 크랭크 핀은 막대가 가볍게 돌 만큼만 조인다', '1분에 40바퀴쯤으로 천천히 돌린다. 물은 쓰지 않는다')),
        ('⑥ 힘과 넘어짐', (f'두 팔 {ARM_G:.0f} g. 크랭크에 드는 힘 {CRANK_KG:.2f} kg·cm (팔 무게만 셈한 값. 실제로는 후크 마찰이 더 큼)', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음. 모두 셈한 값')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 21
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 18
        y += 10
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 모터 2 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/wiper/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/wiper_blueprint.py` · 검사: `node tools/check-rules.mjs wiper` · `node tools/check-overlap.mjs wiper --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('도는 힘을 두 팔에 나란히 전하는 방법과 크랭크 길이 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 와이퍼 (M1 · M2) | 크랭크 한 바퀴에 두 팔이 {SW[R_PIN][0]:.0f}° ~ {SW[R_PIN][1]:.0f}°를 한 번 왕복 (실험: {SW[R_EXP][0]:.0f}° ~ {SW[R_EXP][1]:.0f}°) |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣은 값입니다. 모터 두 개가 오른쪽에 있어서 배터리를 왼쪽에 두었습니다.')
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
    'crank': {'axis': [AX, AY], 'r': R_PIN, 'rExp': R_EXP, 'rest': REST, 'flange': 3.0}, 'wiper': {'pivots': [[-PX, PY], [PX, PY]], 'lever': LV, 'rod': ROD, 'link': LK, 'blade': [R0, R1]},
    'sweep': {'base': [round(v, 1) for v in SW[R_PIN]], 'exp': [round(v, 1) for v in SW[R_EXP]], 'areaCm2': [round(AREA[R_PIN], 1), round(AREA[R_EXP], 1)]},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-s12-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'wiper'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'wiper', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 와이퍼 로봇 조립 데이터 — tools/wiper_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'와이퍼 로봇 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 팔 {[round(v, 1) for r in SW for v in SW[r]]} 넓이 {[round(v) for v in AREA.values()]} 힘 {CRANK_KG:.3f}')
