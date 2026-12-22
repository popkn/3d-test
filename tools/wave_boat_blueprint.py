# 파도 타는 배 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/wave-boat/1단계_구조설계.md
#   배우는 것 = 두 크랭크의 박자(위상)에 따라 합친 움직임이 달라진다. 같으면 오르내리고 반대면 기운다 (중학교 2학년). DC 모터 2개, 바퀴 · 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/wave_boat_blueprint.py → wave-boat/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/wave-boat/assembly.js
#        검사: node tools/check-rules.mjs wave-boat · node tools/check-overlap.mjs wave-boat --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'wave-boat')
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
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'support-spacer': '서포트',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '파도 타는 배'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'battle-t': (40.8, 58.6), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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

# ── 기준 치수 (세계 좌표: X 오른쪽(뱃머리), Y 위, 앞(보는 쪽) = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
ENDS = ((-1.0, '앞'), (1.0, '뒤'))
LEG = 25.0                  # 바닥 판 아랫면
FL = LEG + 1.6              # 26.6 바닥 윗면. 기둥 구멍 줄: FL + 4 + 10k
MB = FL + 20                # 46.6 모터 받침 아랫면
AY = MB + 10.6              # 57.2 크랭크 축 높이
AX = (-60.0, 50.0)          # 두 크랭크 축의 x (사이 110)
RA, ROD, HP = 20.0, 60.0, 55.0      # 크랭크 핀 반지름 · 미는 막대 · 배 가운데에서 막대가 걸리는 자리까지
PV, ARM = (-105.0, FL + 94), 100.0  # 길잡이 팔의 기둥 쪽 축 (−105, 120.6) · 팔 길이
ZB, ZR, ZK, ZM = -0.6, 1.0, 9.6, 31.0       # 배 바닥 막대 · 미는 막대 · 크랭크 판의 앞면, 모터 귀 받침 면
HS = 29.0                   # 배 옆판 안쪽 면 |z|. 바깥으로 1.6씩: 옆판, 길잡이 팔(30.6), 기둥(32.2)
def crank(i, t): return AX[i] + RA * math.cos(t * DEG), AY + RA * math.sin(t * DEG)
def solve(t1, t2):
    """두 크랭크가 t1° · t2°(오른쪽 0°, 위 90°)일 때 배 가운데의 자리와 기울기 (x, y, 라디안)"""
    c = (crank(0, t1), crank(1, t2)); v = [-5.0, (c[0][1] + c[1][1]) / 2 + ROD - 3, math.atan2(c[1][1] - c[0][1], 110)]
    def f(v):
        x, y, a = v; k, s = HP * math.cos(a), HP * math.sin(a)
        return (math.hypot(x - k - c[0][0], y - s - c[0][1]) - ROD, math.hypot(x + k - c[1][0], y + s - c[1][1]) - ROD, math.hypot(x - PV[0], y - PV[1]) - ARM)
    for _ in range(30):
        e = f(v)
        if max(map(abs, e)) < 1e-9: break
        m = [[0.0] * 3 + [-e[i]] for i in range(3)]
        for j in range(3):
            w = list(v); w[j] += 1e-6; g = f(w)
            for i in range(3): m[i][j] = (g[i] - e[i]) / 1e-6
        for i in range(3):
            k = max(range(i, 3), key=lambda q: abs(m[q][i])); m[i], m[k] = m[k], m[i]
            for q in range(3):
                if q != i: d = m[q][i] / m[i][i]; m[q] = [a - d * b for a, b in zip(m[q], m[i])]
        v = [v[i] + m[i][3] / m[i][i] for i in range(3)]
    return tuple(v)
REST = 90.0                 # 조립 자세: 두 크랭크가 모두 위
HX, HY, _ = solve(REST, REST)       # 배 가운데 (바닥 막대의 가운데 구멍)
def H(u, v, z): return (HX + u, HY + v, z)      # 배 좌표: u 뱃머리 쪽, v 위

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
for sx, sd in SIDES:
    for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
        panel(S1, 'frame-main-pcb', f'바닥 {sd} {tag} (메인 PCB 8×12)', (60 * sx, LEG, 40 * sz), RT, UP, exp=(20 * sx, 0, 20 * sz))
    panel(S1, 'frame-mid-pcb', f'바닥 앞뒤 이음 판 {sd} (중프레임 PCB)', (60 * sx, FL, 0), RT, UP, exp=(20 * sx, 16, 0), note='앞뒤 메인을 위에서 이음')
    for x in (35.0 * sx, 85.0 * sx):
        for z in (-5.0, 5.0): fasten_bolt(S1, (x, FL + 1.6, z), UP, 3.2, f'바닥 앞뒤 이음 {sd} 체결')
for sz, tag in ((-1.0, '앞'), (1.0, '뒤')):
    panel(S1, 'frame-mid-pcb', f'바닥 좌우 이음 판 {tag} (중프레임 PCB)', (0, LEG, 40 * sz), BK, DN, exp=(0, -16, 20 * sz), note='왼쪽과 오른쪽 메인을 밑에서 이음')
    for x in (-5.0, 5.0):
        for z in ((35.0, 65.0) if sz < 0 else (15.0, 65.0)): fasten_bolt(S1, (x, FL, z * sz), UP, 3.2, f'바닥 좌우 이음 {tag} 체결')
    for x in (-115.0, -15.0, 15.0, 115.0): add_spacer(S1, (x, LEG, 75 * sz), DN, 25, '발', nut_face=(x, FL, 75 * sz), exp=(0, -24, 0))
for bx, tag in ((-60.0, '왼'), (60.0, '오른')):
    add(S1, 'battery-case-4aa', f'배터리 {tag} (배터리케이스 AA 4개)', (bx, LEG - 14.4, -30), (58, 18.8, 79.6), BLACK, note='바닥 밑 앞쪽. 뒤에 있는 모터와 균형을 맞춤',
        origin=(bx, LEG - 5, -30), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (bx - 15, bx + 15):
        for z in (-65.0, 5.0):
            top = FL + (1.6 if z > 0 else 0)
            add_spacer(S1, (x, LEG, z), DN, 5, '배터리 기둥', nut_face=(x, top, z), exp=(0, -14, 0))
            fasten_bolt(S1, (x, LEG - 7.5, z), DN, 2.5, f'배터리 {tag} 귀 체결', nut=False)
for x, z in ((25.0, 25.0), (25.0, 75.0), (95.0, 75.0)):
    add_spacer(S1, (x, LEG, z), DN, 10, 'CPU 받침', nut_face=(x, FL, z), exp=(0, -14, 0))
    fasten_bolt(S1, (x, LEG - 11.6, z), DN, 1.6, 'CPU 체결', nut=False)
add(S1, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (62.5, LEG - 16.75, 47.5), (81, 13.5, 61), WHITE, note='바닥 밑 오른쪽 뒤',
    origin=(62.5, LEG - 10, 47.5), xdir=RT, up=DN, exp=(0, -44, 0), h='받침 3개에 볼트 3×6')
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (5, FL + 4.75, 46), (48, 9.5, 28), BLUE, note='두 모터 사이',
    origin=(5, FL, 46), xdir=RT, up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 두 크랭크를 함께 · 따로 돌리기', h='구멍 2곳에 볼트 3×6 + 너트')
for x, t in ((-5.0, 4.8), (15.0, 3.2)): fasten_bolt(S1, (x, FL + 1.6, 35.0), UP, t, '블루투스 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 크랭크 (모터 2 · 미는 막대 2)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
def bar(sheet, pid, name, a, b, z, first, **kw):
    """두 점 a → b (x, y)를 잇는 띠. first = 띠 가운데에서 a 구멍까지, z = 앞면"""
    d = math.dist(a, b); u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d, 0.0)
    panel(sheet, pid, name, (a[0] + u[0] * first, a[1] + u[1] * first, z), u, BK, **kw)
for i, (tag, port) in enumerate((('왼', 'M1'), ('오른', 'M2'))):
    ax = AX[i]; ck, rd = 'crank' + 'LR'[i], 'rod' + 'LR'[i]; A0 = lambda z, r=0.0: (ax, AY + r, z)
    for bx in (ax - 15, ax + 35):
        add(S2, 'motor-frame-3x3', f'모터 받침 {tag} (모터프레임 3×3)', (bx, MB + 14, ZM + 14), (8, 28, 28), METAL, note='서포트 20 위',
            origin=(bx, MB, ZM), xdir=FR, up=UP, exp=(0, 24, 20), h='서포트 암나사에 볼트 3×6')
        for z in (45.0, 55.0):
            add_spacer(S2, (bx, FL, z), UP, 20, f'모터 기둥 {tag}', nut_face=(bx, LEG, z), exp=(0, 12, 20))
            fasten_bolt(S2, (bx, MB + 1, z), UP, 1.0, f'모터 받침 {tag} 체결', nut=False)
        for dy in (-5, 5): fasten_bolt(S2, (bx, AY + dy, ZM), FR, 3.4, f'모터 귀 {tag} 체결')
    add(S2, 'dc-motor-130-rs', f'{tag} 모터 {port} (DC 130rpm)', (ax + 10, AY, ZM + 8.5), (40, 20, 33), BLACK, 'servo', '두 모터는 따로 돎',
        origin=(ax + 10, AY, ZM + 25), shaft=(ax, AY, ZM - 15), up=FR, xdir=RT, exp=(0, 20, 44), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트')
    add(S2, 'wheel-guide-30-nylon', f'크랭크 허브 {tag} (휠가이드 Ø30)', A0(ZK + 5.6), (30, 30, 8), BLACK, 'disc', '모터 축에 끼움', axis=2,
        origin=A0(ZK + 1.6), xdir=UP, up=BK, exp=(0, 30, 14), group=ck, h='모터 축에 끼움')
    panel(S2, 'frame-s5-pcb', f'크랭크 판 {tag} (소7 48mm PCB)', A0(ZK), UP, BK, exp=(0, 30, 6), group=ck, note='가운데가 축, 끝 구멍(20)이 크랭크 핀')
    fasten_tapping(S2, A0(ZK), FR, f'크랭크 {tag} 축 고정', group=ck)
    for r in (-10.0, 10.0): fasten_bolt(S2, A0(ZK, r), FR, 4.6, f'크랭크 판 {tag} 체결', group=ck)
    add_spacer(S2, A0(ZK, RA), FR, 7, f'크랭크 핀 {tag}', nut_face=A0(ZK + 1.6, RA), exp=(0, 30, -6), group=ck)
    add_spacer(S2, A0(ZR, RA), FR, 5, f'크랭크 핀 뚜껑 {tag}', exp=(0, 30, -24), group=ck, note='수나사가 미는 막대를 지나 뒤 서포트에. 막대가 돌 만큼만 조임')
    hp = (HX + (-HP, HP)[i], HY)
    bar(S2, 'frame-s7-pcb', f'미는 막대 {tag} (소7 68mm PCB)', crank(i, REST), hp, ZR, 30, exp=(0, 20, -14), group=rd, note='크랭크 핀과 배 사이 60')
    hook(S2, f'미는 막대 고리 {tag} (후크 S35)', (*hp, ZB), FR, 'hull')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 길잡이 팔 · 팔 기둥
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
AD = ((HX - PV[0]) / ARM, (HY - PV[1]) / ARM, 0.0); AN = (-AD[1], AD[0], 0.0)      # 팔 방향 · 팔의 위
at = lambda s, n, z: (PV[0] + AD[0] * s + AN[0] * n, PV[1] + AD[1] * s + AN[1] * n, z)
for q, tag in ENDS:
    O, I = (0.0, 0.0, q), (0.0, 0.0, -q); e = lambda y=0, d=30: (-20, y, d * q)
    panel(S3, 'frame-s12-pcb', f'길잡이 팔 {tag} (소12 PCB)', at(45, 0, (HS + 1.6) * q), AD, O, exp=(0, 0, 30 * q), group='arm', note='기둥과 배 가운데를 잇는 길이 100')
    panel(S3, 'frame-s3-pcb', f'팔 맞춤 띠 {tag} (소3 PCB)', at(20, 0, HS * q), AD, O, exp=(0, 0, 18 * q), group='arm')
    for s in (10.0, 20.0): corner(S3, f'팔 이음 {tag}', at(s, -14, HS * q), I, AN, [F], [(14.0, 3.2, True)], exp=(0, 0, 8 * q), group='arm')
    hook(S3, f'팔 고리 {tag} 기둥 쪽 (후크 S35)', (*PV, (HS + 4.8) * q), O)
    hook(S3, f'팔 고리 {tag} 배 쪽 (후크 S35)', H(0, 0, (HS + 3.2) * q), O, 'hull')
    for n in (0, 1): panel(S3, 'frame-mid-pcb', f'팔 기둥 {tag} 안 {n + 1} (중프레임 PCB)', (-110, FL + 39, (HS + 1.6 * n) * q), UP, O, exp=e(d=24 + 8 * n))
    panel(S3, 'frame-mid-pcb', f'팔 기둥 {tag} 바깥 (중프레임 PCB)', (-110, FL + 59, (HS + 3.2) * q), UP, O, exp=e(10, 44), note='맨 위에 길잡이 팔의 축')
    corner(S3, f'팔 기둥 {tag} 밑', (-105, FL, HS * q), I, UP, [F], [(4.0, 3.2, True)], exp=e(-8, 10))
    for y, t in ((24, 4.8), (54, 4.8)): corner(S3, f'팔 기둥 {tag} 모서리', (-119, FL + y, HS * q), I, RT, [F], [(4.0, t, True)], exp=e(0, 10))
    for x, y in ((-105, 34), (-115, 34), (-105, 64), (-115, 64)): fasten_bolt(S3, (x, FL + y, (HS + 4.8) * q), O, 4.8, f'팔 기둥 {tag} 체결', bolt_id=M10)
panel(S3, 'frame-m6-pcb', '팔 이음 판 (중6 PCB)', at(15, -15.6, 0), BK, AN, exp=(0, -10, 0), group='arm', note='두 팔을 한 몸으로 묶어 배가 옆으로 눕지 않게 함')
panel(S3, 'frame-half-pcb', '기둥 이음 판 (반판 PCB 6×8)', (-119, FL + 39, 0), BK, LT, exp=(-50, 0, 0), note='두 기둥을 묶음')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 배 몸 (바닥 · 갑판 · 옆판)
# ═══════════════════════════════════════════════════════════════════════
S4, HU = '04', 'hull'
def hp_(sheet, pid, name, u, v, z, xdir, up, e, **kw): panel(sheet, pid, name, H(u, v, z), xdir, up, exp=e, group=HU, **kw)
for v, n in ((0, '아래'), (10, '위')): hp_(S4, 'frame-s12-pcb', f'배 바닥 막대 {n} (소12 PCB)', 0, v, ZB, RT, BK, (0, 30 + v, -10), note='아래 줄 양 끝 구멍(±55)에 미는 막대가 걸림' if v == 0 else '')
for u in (-25.0, -15.0, 15.0): corner(S4, '배 바닥 막대', H(u, 14, ZR), BK, DN, [F], [N, F], exp=(0, 44, 0), group=HU)
for u in (-45.0, 45.0): corner(S4, '배 바닥 막대 끝', H(u, 14, ZB), FR, DN, [F], [N], exp=(0, 44, 0), group=HU)        # 미는 막대가 뒤로 지나가서 앞쪽에
for u in (-50, -20, 20, 50): hp_(S4, 'frame-m6-pcb', '배 바닥 (중6 PCB)', u, 14, 0, BK, UP, (u * .2, 54, 0))
for z in (-25.0, 25.0):        # 길잡이 팔이 옆판 뒤쪽을 스쳐 지나가므로 뒤쪽 바닥은 옆판 대신 긴 띠로 묶음
    hp_(S4, 'frame-s12-pcb', '배 바닥 이음 띠 (소12 PCB)', 0, 15.6, z, RT, UP, (0, 66, 0))
    for u in (-55.0, -45.0, -25.0, -15.0, 15.0, 45.0): fasten_bolt(S4, H(u, 17.2, z), UP, 3.2, '배 바닥 이음 체결', group=HU)
hp_(S4, 'frame-half-pcb', '갑판 (반판 PCB 6×8)', 0, 44, 0, BK, UP, (0, 90, 0))
for q, tag in ENDS:
    O, I = (0.0, 0.0, q), (0.0, 0.0, -q); e = lambda d, y=70: (0, y, d * q)
    hp_(S4, 'frame-half-pcb', f'배 옆판 {tag} (반판 PCB 6×8)', 0, 25, HS * q, UP, O, e(50), note='아래 가운데 구멍에 길잡이 팔이 걸림')
    for s, t in ((-1, '꼬리 쪽'), (1, '머리 쪽')): hp_(S4, 'frame-m6-pcb', f'배 옆판 {tag} {t} (중6 PCB)', 50 * s, 25, HS * q, UP, O, (10 * s, 70, 50 * q))
    for u in (25.0, 55.0): corner(S4, f'배 바닥 {tag}', H(u, 14, HS * q), I, DN, [F], [N], exp=e(20, 50), group=HU)
    for u in (-25.0, -5.0, 15.0): corner(S4, f'갑판 {tag}', H(u, 44, HS * q), I, DN, [F], [N], exp=e(20, 84), group=HU)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 뱃머리 · 꼬리 선실
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
for s, t, C, v0 in ((1, '뱃머리', 60, 26), (-1, '꼬리 선실', 50, 46)):
    vt = v0 + 38        # v0 = 옆판 아래 끝, vt = 윗갑판 아랫면. C = 가운데의 u
    for q, tag in ENDS:
        O, I = (0.0, 0.0, q), (0.0, 0.0, -q); e = lambda d, y=100: (30 * s, y, d * q)
        hp_(S5, 'frame-m-pcb', f'{t} 옆판 {tag} (중프레임 4×8 PCB)', C * s, v0 + 19, (HS + 1.6) * q, RT, O, e(60))
        hp_(S5, 'frame-s8-pcb', f'{t} 맞춤 띠 {tag} (소7 78mm PCB)', C * s, vt - 4, HS * q, RT, O, e(48))
        hp_(S5, 'battle-g', f'{t} 뱃전 {tag} (배틀무기 G)', (C - 10) * s, vt + (-9 if s > 0 else 1), (HS + 3.2) * q, RT, O, e(76), color=WHITE)
        for u in ((25, 45, 65) if s > 0 else (15, 35, 65)): corner(S5, f'{t} 윗갑판 {tag}', H(u * s, vt, HS * q), I, DN, [F], [(4.0, 4.8, True)], exp=e(20, 116), group=HU)
        for u in (25, 55) if s > 0 else (35, 55): fasten_bolt(S5, H(u * s, v0 + 4, (HS + 3.2) * q), O, 3.2, f'{t} 옆판 {tag} 체결', group=HU)
    hp_(S5, 'frame-half-pcb', f'{t} 윗갑판 (반판 PCB 6×8)', C * s, vt, 0, BK, UP, (30 * s, 134, 0))
# 뾰족한 뱃머리: 120도 L자로 두 흰 판을 가운데로 모음
for q, tag in ENDS:
    I = (0.0, 0.0, -q); W = (0.5, 0.0, -S60 * q); NO = (S60, 0.0, 0.5 * q)      # 판이 뻗는 쪽 · 판의 바깥쪽
    F0 = H(99, 0, HS * q); wp = lambda d, v, out=0.0: (F0[0] + W[0] * d + NO[0] * out, HY + v, F0[2] + W[2] * d + NO[2] * out)
    panel(S5, 'battle-i' if q < 0 else 'battle-j', f'뱃머리 물막이 {tag} (배틀무기 {"I" if q < 0 else "J"})', wp(14, 50), UP, NO, WHITE, exp=(70, 100, 30 * q), group=HU, note='120도 L자로 꺾어 뾰족하게 모음')
    hp_(S5, 'frame-s4-pcb', f'뱃머리 맞춤 띠 {tag} (소4 PCB)', 80, 30, HS * q, RT, (0.0, 0.0, q), (30, 100, 40 * q))
    for v, t in ((30, 3.2), (60, 4.8)):
        bracket(S5, 'l-frame-120-2x2', f'뱃머리 {tag} (L자 120° 2×2)', wp(0, v), LT, I, exp=(40, 100, 20 * q), group=HU)

        for u in (95, 85): fasten_bolt(S5, H(u, v, (HS + t) * q), (0.0, 0.0, q), t + 1.0, f'뱃머리 {tag} 옆 체결', nut=False, group=HU, bolt_id=M10 if v == 60 else None)
        for d in (4.0, 14.0): fasten_bolt(S5, wp(d, v, 1.6), NO, 2.6, f'뱃머리 {tag} 물막이 체결', nut=False, group=HU)
# 꼬리 끝판
for q, tag in ENDS:
    corner(S5, f'꼬리 선실 끝판 {tag}', H(-89, 84, 15 * q), RT, DN, [F], [N], exp=(-50, 116, 0), group=HU)
    hp_(S5, 'frame-s4-pcb', f'꼬리 선실 끝판 이음 띠 {tag} (소4 PCB)', -89, 65, 25 * q, UP, RT, (-44, 100, 0))
    for v in (4, 14, 24, 34): fasten_bolt(S5, H(-90.6, 46 + v, 25 * q), LT, 3.2, '꼬리 선실 끝판 체결', group=HU)
    eye(S5, f'선실 창 {tag}', H(-55, 50, 0)[:2], RT, (HS + 3.2) * q, (1.6, 3.2), (-30, 100, 70 * q), group=HU, d=(0.0, 0.0, q))
for v in (9, 29): hp_(S5, 'frame-m6-pcb', '꼬리 선실 끝판 (중6 PCB)', -89, 46 + v, 0, BK, LT, (-70, 100, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 06 돛대 · 돛
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
def mast(name, u, v, ks):
    """갑판 윗면 v에 선 돛대. ks = L자 2×6에 조이는 구멍 번호"""
    bracket(S6, 'l-frame-2x6', f'{name} 받침 (L자 2×6)', H(u, v, ZR), BK, UP, exp=(0, 150, 14), group=HU)
    fasten_bolt(S6, H(u, v - 1.6, 14 + ZR), DN, 2.6, f'{name} 받침 체결', group=HU)
    hp_(S6, 'frame-s12-pcb', f'{name} (소12 PCB)', u, v + 59, ZB, UP, BK, (0, 170, 0))
    for k in ks: fasten_bolt(S6, H(u, v + 4 + 10 * k, ZB), FR, 2.6, f'{name} 체결', group=HU)
MV = 45.6; mk = lambda k: MV + 4 + 10 * k
mast('큰 돛대', 5, MV, (0, 1, 3, 5))
hp_(S6, 'frame-s8-pcb', '큰 돛대 위 (소7 78mm PCB)', 5, mk(10.5), ZR, UP, BK, (0, 190, 10))
hp_(S6, 'frame-s3-pcb', '큰 돛대 끝 맞춤 띠 (소3 PCB)', 5, mk(13), ZB, UP, BK, (0, 190, -4))
for k in (7, 9): fasten_bolt(S6, H(5, mk(k), ZB), FR, 3.2, '큰 돛대 이음 체결', group=HU)
for k, us in ((6, (-10.0, 20.0)), (12, (-10.0, 20.0))):
    hp_(S6, 'frame-s7-pcb', '활대 (소7 68mm PCB)', 5, mk(k), ZB, RT, FR, (0, 170, -14), note='돛을 거는 가로 막대')
    fasten_bolt(S6, H(5, mk(k), ZB - 1.6), FR, 3.2 if k == 6 else 4.8, '활대 체결', group=HU, bolt_id=None if k == 6 else M10)
    for u in us:
        add_spacer(S6, H(u, mk(k), ZB - 1.6), FR, 5, '돛 기둥', nut_face=H(u, mk(k), ZB), exp=(0, 170, -26), group=HU)
        fasten_bolt(S6, H(u, mk(k), ZB - 8.2), FR, 1.6, '돛 체결', nut=False, group=HU)
hp_(S6, 'battle-s', '큰 돛 (배틀무기 S)', 5, mk(6) + 32.5, ZB - 6.6, LT, FR, (0, 170, -44), color=WHITE)
for k in (13, 14): fasten_bolt(S6, H(5, mk(k), ZB), FR, 3.2, '큰 돛대 끝 체결', group=HU)
fk = lambda k: 65.6 + 4 + 10 * k
mast('앞 돛대', 75, 65.6, (0, 1))
hp_(S6, 'battle-u', '앞 돛 (배틀무기 U)', 75 + 15.5, fk(5) + 5, ZB, UP, FR, (0, 170, -24), color=WHITE)
for k in (5, 6): fasten_bolt(S6, H(75, fk(k), ZB - 1.6), FR, 4.2 if k == 5 else 3.2, '앞 돛 체결', group=HU, bolt_id=M10 if k == 5 else None)
hp_(S6, 'battle-t', '깃발 (배틀무기 T)', 75 - 17.4, fk(10) + 1.2, ZR, UP, BK, (0, 200, 24), color=WHITE)
for k in (10, 11): fasten_bolt(S6, H(75, fk(k), ZB), FR, 3.2, '깃발 체결', group=HU)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 방파제 · 항구 벽
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
for sx, sd in SIDES:
    panel(S7, 'battle-g', f'앞 방파제 {sd} (배틀무기 G)', (60 * sx, FL + 9, -79), RT, FR, WHITE, exp=(10 * sx, 0, -50))
    for x in (25.0, 95.0): corner(S7, f'앞 방파제 {sd}', (x * sx, FL, -79), BK, UP, [F], [N], exp=(10 * sx, 0, -26))
    pid = 'battle-i' if sx < 0 else 'battle-j'
    panel(S7, pid, f'뒤 방파제 {sd} (배틀무기 {pid[-1].upper()})', (55 * sx, FL + 15.6, -55), RT, FR, WHITE, exp=(10 * sx, 20, -30), note='크랭크가 보이게 낮게 세움')
    panel(S7, 'frame-s8-pcb', f'뒤 방파제 받침 띠 {sd} (소7 78mm PCB)', (60 * sx, FL, -41), RT, UP, exp=(10 * sx, 0, -16))
    for x in (35.0, 75.0): corner(S7, f'뒤 방파제 {sd}', (x * sx, FL + 1.6, -55), BK, UP, [(14.0, 3.2, True)], [N], exp=(10 * sx, 0, -16))
for x in (-80.0, 0.0, 80.0):
    panel(S7, 'frame-m-pcb', '항구 뒷벽 (중프레임 4×8 PCB)', (x, FL + 19, 79), RT, BK, exp=(0, 0, 60))
    for dx in (-35.0, 35.0) if x == 0 else (-25.0, 25.0): corner(S7, '항구 뒷벽', (x + dx, FL, 79), FR, UP, [F], [N], exp=(0, 0, 30))
for x in (-40.0, 40.0):
    panel(S7, 'frame-option-pcb', '뒷벽 이음 판 (옵션 PCB)', (x, FL + 34 - 5, 80.6), RT, BK, exp=(0, 0, 76))
    for dx in (-5.0, 5.0): fasten_bolt(S7, (x + dx, FL + 34, 82.2), BK, 3.2, '뒷벽 이음 체결')
for z in (-40.0, 40.0):
    panel(S7, 'frame-m-pcb', '항구 옆벽 (중프레임 4×8 PCB)', (119, FL + 19, z), BK, RT, exp=(50, 0, 0))
    for dz in (15.0, 55.0): corner(S7, '항구 옆벽', (119, FL, math.copysign(dz, z)), LT, UP, [F], [N], exp=(24, 0, 0))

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
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'battle-t': 3.5, 'battle-u': 9,
    'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18,
    'frame-m-pcb': 7, 'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7,
    'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0,
    'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (75 + CG_Z, 75 - CG_Z, 115 - abs(CG_X))]     # 앞 · 뒤 · 옆 (바깥 발)
HULL = [p for p in P if p.get('group') == 'hull']
HULL_G = sum(part_mass(p) for p in HULL)
HCX, HCY, HCZ = (sum(p['c'][i] * part_mass(p) for p in HULL) / HULL_G - (HX, HY, 0)[i] for i in range(3))      # 배 무게중심 (배 좌표)
def lift(t1, t2): x, y, a = solve(t1, t2); return y + HCX * math.sin(a) + HCY * math.cos(a)        # 배 무게중심의 높이
MID = HY - RA               # 같은 박자로 돌 때 가운데 높이
def swing(ph):
    """박자 차이가 ph°일 때 한 바퀴 동안 (가장 낮은, 높은 높이, 가장 큰 기울기 °)"""
    v = [solve(t, t + ph) for t in range(0, 360, 5)]
    return min(q[1] for q in v) - MID, max(q[1] for q in v) - MID, max(abs(q[2]) for q in v) / DEG
PHASE = {ph: swing(ph) for ph in (0, 90, 180)}
TORQUE = max(abs(lift(t + .5, t + ph) - lift(t - .5, t + ph)) / DEG * HULL_G / 1e4 for ph in range(0, 360, 15) for t in range(0, 360, 5))      # 모터 하나가 드는 힘 (kg·cm, 마찰 뺌)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 4장 바닥 · 센서 0)', None)),
    ('01', ('바닥 (메인 PCB 4장 · 배터리 2 · CPU)', S1)),
    ('02', ('크랭크 (모터 2 · 미는 막대 2)', S2)),
    ('03', ('길잡이 팔 · 팔 기둥', S3)),
    ('04', ('배 몸 (바닥 · 갑판 · 옆판)', S4)),
    ('05', ('뱃머리 · 꼬리 선실', S5)),
    ('06', ('돛대 · 돛', S6)),
    ('07', ('방파제 · 항구 벽', S7)),
    ('08', ('두 크랭크의 박자와 배의 움직임', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 크랭크 모터', 'dc-motor-130-rs', '꼬리 쪽을 밀어 올림. M2와 따로 돎'),
    ('M2', '오른쪽 크랭크 모터', 'dc-motor-130-rs', '뱃머리 쪽을 밀어 올림. M1과 따로 돎'),
    ('UART', '블루투스 모듈', 'bt-module', '두 모터 사이 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 밑 앞쪽'),
]

CHANGES = [
    ('크랭크 축', '(±55, 57.6)', '(−60, 57.2)와 (50, 57.2). 바닥 구멍에 맞춤. 두 축 사이 110은 같음'),
    ('길잡이 팔의 축', '(−100, 117.6)', '(−105, 120.6). 기둥 구멍에 맞춤. 팔 길이 100은 같음'),
    ('배 가운데', 'x 0', 'x −5. 크랭크와 함께 왼쪽으로 5 옮김'),
    ('배 바닥 막대', '중16 프레임 1장', '소12 프레임 2장을 위아래로'),
    ('두 팔 잇기', '서포트 40과 20', '중6 프레임을 L자로 가로질러 붙임. 팔이 비틀리지 않음'),
    ('배 옆 폭', '60', '옆판 바깥까지 61, 팔은 그 바로 바깥'),
    ('배 무게', '0.36 ~ 0.4 kg', f'{HULL_G / 1000:.2f} kg. 모터 하나에 최대 {TORQUE:.2f} kg·cm (설계 0.45)'),
    ('방파제', '한 줄로 낮게', '앞은 낮게, 뒤는 조금 높게 두 줄로. 뒤와 옆에 항구 벽'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'sensor-touch', 'servo-digital', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 바닥', '메인 PCB 4장을 이음 판 4장으로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.6 모터', 'DC 모터 2개가 배 하나를 나눠 듦', bom['dc-motor-130-rs'] == 2),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '0개', not any(k.startswith('sensor') for k in bom)),
    ('10.7 움직임', '박자 차이 0 · 90 · 180 · 270°로 한 바퀴 (15° 간격): check-overlap --sweep', True),
    ('같은 박자', f'높이 {PHASE[0][0]:+.0f} ~ {PHASE[0][1]:+.0f} mm · 기울기 {PHASE[0][2]:.0f}°', PHASE[0][2] < 1),
    ('반대 박자', f'높이 {PHASE[180][0]:+.0f} ~ {PHASE[180][1]:+.0f} mm · 기울기 ±{PHASE[180][2]:.0f}°', PHASE[180][2] > 15),
    ('배 무게', f'{HULL_G:.0f} g · 모터 하나에 최대 {TORQUE:.2f} kg·cm (마찰 뺌)', TORQUE < 0.8),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '6개. 모두 맞닿은 2장', bom['s-hook-35'] == 6),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'파도 타는 배 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'모터 2개로 배를 {PHASE[0][0]:+.0f} ~ {PHASE[0][1]:+.0f} mm 오르내리거나 ±{PHASE[180][2]:.0f}° 기울임 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '두 크랭크의 박자와 배의 움직임', '왼쪽 크랭크 M1 · 오른쪽 크랭크 M2')
    S = 1.05
    def view(cx, gy, t1, t2, cap):
        X, Y = (lambda x: cx + x * S), (lambda y: gy - y * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        x, y, a = solve(t1, t2); f = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
        ps = [f(*q) for q in ((-59, -4), (59, -4), (59, 26), (99, 26), (99, 5), (115, 5), (115, 95), (99, 95), (99, 65), (20, 65), (20, 46), (-11, 46), (-11, 85), (-89, 85), (-89, 46), (-59, 46))]
        sv.add(f'<polygon points="{" ".join(f"{X(p[0]):.1f},{Y(p[1]):.1f}" for p in ps)}" fill="#e3e8ef" stroke="#1d2230" stroke-width="1"/>')
        line((-118, FL), (118, FL), '#5b6474', 4); line((PV[0], FL), PV, '#9aa3b2', 5); line(PV, (x, y), '#2fae67', 6)
        dots = [PV, (x, y)]
        for i, t_ in enumerate((t1, t2)):
            o, c, h = (AX[i], AY), crank(i, t_), f((-HP, HP)[i], 0)
            line(o, c, '#d9542b', 8); line(c, h, '#2f6fd6', 6); dots += [o, c, h]
        for p in dots: sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="3" fill="#ffffff" stroke="#1d2230" stroke-width="1.3"/>')
        sv.text(cx, gy + 4, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 앞뒤로 비춰 본 링크. 주황 = 크랭크, 파랑 = 미는 막대, 초록 = 길잡이 팔', 12, '#1d2230', 700)
    view(210, 370, 90, 90, '같은 박자: 가장 높을 때'); view(590, 370, 270, 270, '같은 박자: 가장 낮을 때')
    view(210, 650, 270, 90, '반대 박자: 뱃머리가 들림'); view(590, 650, 90, 270, '반대 박자: 뱃머리가 숙임')
    x, y = 40, 710
    sv.text(x, y, '② 박자 차이와 배의 움직임 (한 바퀴 동안)', 12, '#1d2230', 700); y += 24
    cols = (0, 130, 330)
    for q, s_ in zip(cols, ('박자 차이', '배 가운데 높이', '앞뒤 기울기')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for ph, v in PHASE.items():
        y += 20
        for q, s_ in zip(cols, (f'{ph}°', f'{v[0]:+.0f} ~ {v[1]:+.0f} mm', f'±{v[2]:.0f}°')): sv.text(x + q, y, s_, 10.5)
    x, y = 850, 110
    for head, lines in (
        ('③ 왜 박자에 따라 달라질까', ('두 크랭크가 배의 앞과 뒤를 따로 밀어 올린다', '같이 올라가면 배 전체가 오르내린다', '하나가 오를 때 하나가 내리면 가운데는 그대로 있고 배가 기운다')),
        ('④ 실험: 박자를 같게, 반대로', ('M1을 멈추고 M2만 돌려 두 크랭크가 같은 쪽을 보게 한다', '함께 돌려 오르내리는지 본다', 'M2만 반 바퀴 더 돌려 반대쪽을 보게 하고 다시 함께 돌린다', '각도 센서가 없으니 눈으로 맞춘다')),
        ('⑤ 박자가 어긋나는 까닭', ('두 모터의 빠르기가 조금씩 달라 박자가 서서히 어긋난다', '오르내리던 배가 점점 기울다가 다시 나란해진다', '몇 바퀴 만에 어긋나는지 세어 본다')),
        ('⑥ 꼭 지킬 것', ('후크가 걸린 자리는 헐겁게 돌아야 한다', '크랭크 핀은 막대가 돌 만큼만 조인다', '1분에 30 ~ 40바퀴로 천천히 돌린다')),
        ('⑦ 무게', (f'배 {HULL_G:.0f} g, 모터 하나에 최대 {TORQUE:.2f} kg·cm (마찰을 뺀 셈)', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 23
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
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
    a('1단계 설계서(`/mnt/project-files/wave-boat/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/wave_boat_blueprint.py` · 검사: `node tools/check-rules.mjs wave-boat` · `node tools/check-overlap.mjs wave-boat --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('크랭크 반지름 20, 미는 막대 60, 팔 길이 100, 박자를 바꾸는 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 배 (M1 · M2) | 같은 박자 {PHASE[0][0]:+.0f} ~ {PHASE[0][1]:+.0f} mm · 반대 박자 ±{PHASE[180][2]:.0f}° · 배 무게 {HULL_G:.0f} g · 모터 하나에 최대 {TORQUE:.2f} kg·cm (계산값) |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 배가 가장 높을 때의 값입니다.')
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
    'boat': {'axes': [[x, AY] for x in AX], 'crank': RA, 'rod': ROD, 'half': HP, 'pivot': list(PV), 'arm': ARM, 'rest': REST, 'hull': [HX, HY], 'mid': MID,
             'hullG': round(HULL_G), 'hullCg': [round(HCX, 1), round(HCY, 1), round(HCZ, 1)], 'torque': round(TORQUE, 2)},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['s-hook-35', 'frame-s3-pcb'], ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s12-pcb'], ['s-hook-35', 'frame-mid-pcb'], ['s-hook-35', 'frame-half-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'wave-boat'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'wave-boat', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 파도 타는 배 조립 데이터 — tools/wave_boat_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'파도 타는 배 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 배 {HULL_G:.0f} g ({HCX:+.1f}, {HCY:.1f}, {HCZ:+.1f}) · {TORQUE:.2f} kg·cm · {PHASE}')
