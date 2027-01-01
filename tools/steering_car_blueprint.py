# 조향 자동차 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/steering-car/1단계_구조설계.md
#   배우는 것 = 길을 돌 때 안쪽 바퀴가 바깥 바퀴보다 더 꺾여야 덜 미끄러진다 (중학교 2학년). 서보 1개가 두 앞바퀴를 함께 꺾고 바퀴 4개로 달린다. 센서 0개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/steering_car_blueprint.py → steering-car/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/steering-car/assembly.js
#        검사: node tools/check-rules.mjs steering-car · node tools/check-overlap.mjs steering-car --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'steering-car')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G [흰색]',
    'battle-s': '배틀무기 S',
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
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'frame-s8-pcb': '프레임 소7 78mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'pc-frame-45x60': 'PC 프레임 45×60 [투명]',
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

ROBOT_NAME = '조향 자동차'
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

# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
ENDS = ((-1.0, '앞'), (1.0, '뒤'))
AXLE = 38.4                 # 바퀴 축 높이
LB = 16.2                   # 아래 보 밑면. 위로 1.6씩: 바퀴 묶음 아래 판 · 세로 보 17.8, 그 윗면 19.4
LT_ = LB + 3.2              # 19.4
UB = 56.0                   # 위 보 밑면 = 바퀴 묶음 위 판 윗면
UT = UB + 1.6               # 57.6 위 보 윗면 = 잇는 막대 · 서보 막대 밑면
BOT = UT + 10               # 67.6 차체 판 밑면
CT = BOT + 1.6              # 69.2 차체 판 윗면
KX, KZ = 75.0, 85.0         # 앞바퀴가 꺾이는 축 (바퀴 축은 5 뒤인 z ±80)
WX, WZ = KX + 29.5, 80.0    # 바퀴 가운데 · 바퀴 축
ARM_IN, ARM_BACK = 30.0, 60.0       # 조향 팔: 꺾이는 축에서 안쪽 · 뒤
SX, SZ, RA = -10.0, 10.0, 30.0      # 서보 축 · 서보 막대
TIE_H, ROD = 25.0, 55.0     # 잇는 막대에서 미는 막대가 걸리는 x · 미는 막대 길이
S_L, S_R = 93, 157          # 서보: 막대가 오른쪽 0°, 앞 90°. 왼쪽 끝 ~ 오른쪽 끝
def meet(a, ra, b, rb, near):
    """두 원이 만나는 점 가운데 near에 가까운 것 (x, z)"""
    dx, dz = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dz); k = (ra * ra - rb * rb + d * d) / (2 * d); h = math.sqrt(ra * ra - k * k)
    return min(((a[0] + (k * dx + q * h * dz) / d, a[1] + (k * dz - q * h * dx) / d) for q in (1, -1)), key=lambda p: math.dist(p, near))
def turned(x, v, t):
    """꺾이는 축 (x, −85)에서 v만큼 떨어진 점을 오른쪽(시계 방향)으로 t° 돌린 자리"""
    c, s = math.cos(t * DEG), math.sin(t * DEG); return (x + c * v[0] - s * v[1], -KZ + s * v[0] + c * v[1])
def tie(tl, equal=False):
    """왼 바퀴가 tl°일 때 {왼 · 오른 바퀴 각, 잇는 막대 양 끝, 미는 막대가 걸리는 점, 서보 각}"""
    di = 0.0 if equal else ARM_IN; ln = 2 * (KX - di); near = (KX - di, ARM_BACK - KZ); n = max(1, math.ceil(abs(tl) / 2))
    for i in range(1, n + 1):
        a = turned(-KX, (di, ARM_BACK), tl * i / n); near = meet((KX, -KZ), math.hypot(di, ARM_BACK), a, ln, near)
    b = near; tr = (math.atan2(b[1] + KZ, b[0] - KX) - math.atan2(ARM_BACK, -di)) / DEG
    f = (TIE_H + ln / 2) / ln; j = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
    o = (SX, SZ); dx, dz = o[0] - j[0], o[1] - j[1]; d = math.hypot(dx, dz); k = (ROD ** 2 - RA ** 2 + d * d) / (2 * d); h = math.sqrt(ROD ** 2 - k * k)
    p = (j[0] + (k * dx - h * dz) / d, j[1] + (k * dz + h * dx) / d)
    return dict(tl=tl, tr=tr, a=a, b=b, j=j, h=p, s=math.atan2(SZ - p[1], p[0] - SX) / DEG)
def steer(s, equal=False):
    """서보 s°일 때의 자세"""
    lo, hi = -30.0, 20.0
    for _ in range(40):
        m = (lo + hi) / 2
        try: v = tie(m, equal)['s']
        except ValueError: v = 999 if m > 0 else -999
        lo, hi = (m, hi) if v < s else (lo, m)
    return tie((lo + hi) / 2, equal)
K0 = tie(0.0); REST = K0['s']       # 조립 자세 = 똑바로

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

# ═══════════════════════════════════════════════════════════════════════
# ── 01 차체 뼈대 (메인 2장 · 가로 보 4 · 세로 보 2 · 배터리)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for sz, tag in ENDS:
    panel(S1, 'frame-main-pcb', f'차체 {tag}판 (메인 PCB 8×12)', (0, BOT, 60 * sz), BK, UP, exp=(0, 30, 16 * sz), note='긴 쪽이 앞뒤. 바퀴 묶음 위로 올린 좁은 차체')
    panel(S1, 'frame-m16-pcb', f'아래 보 {tag} (중16 PCB)', (0, LB, 80 * sz), RT, UP, exp=(0, -24, 0), note='양 끝에 바퀴 묶음이 걸림')
    panel(S1, 'frame-m16-pcb', f'위 보 {tag} (중16 PCB)', (0, UB, 80 * sz), RT, UP, exp=(0, 14, 0))
    if sz < 0:
        for n in (1, 2): panel(S1, 'frame-option-pcb', '보 맞춤 판 (옵션 PCB)', (0, UB - 1.6 * n, -80), RT, UP, exp=(0, 14 - 5 * n, 0), note='서포트 35에 3.2를 더함')
        posts = [(x, z) for x in (-15.0, 15.0) for z in (-85.0, -75.0)]
    else:
        for n in (1, 2): panel(S1, 'frame-s8-pcb', '보 맞춤 띠 (소7 78mm PCB)', (0, UB - 1.6 * n, 85), RT, UP, exp=(0, 14 - 5 * n, 0), note='서포트 35에 3.2를 더함')
        posts = [(x, 85.0) for x in (-35.0, -15.0, 15.0, 35.0)]
    for x, z in posts:
        add_spacer(S1, (x, LB + 1.6, z), UP, 35, f'보 기둥 {tag}', nut_face=(x, LB, z), exp=(0, -6, 0))
        fasten_bolt(S1, (x, UT, z), UP, 4.8, f'보 기둥 {tag} 체결', nut=False, bolt_id=M10)
    for x, z in ((-25.0, 85.0), (25.0, 85.0), (-25.0, 75.0), (25.0, 75.0), (-5.0, 85.0), (5.0, 85.0)):
        add_spacer(S1, (x, UT, z * sz), UP, 10, f'차체 기둥 {tag}', nut_face=(x, UB - (3.2 if z > 80 and (sz > 0 or abs(x) < 19) else 0), z * sz), exp=(0, 22, 0))
        fasten_bolt(S1, (x, CT, z * sz), UP, 1.6, f'차체 기둥 {tag} 체결', nut=False)
for sx, sd in SIDES:
    panel(S1, 'frame-mid-pcb', f'차체 이음 판 {sd} (중프레임 PCB)', (20 * sx, BOT, 0), BK, DN, exp=(0, 18, 0), note='앞뒤 메인을 밑에서 이음')
    for x, z in ((15, -35), (15, -5), (15, 5), (25, 5), (25, -5)): fasten_bolt(S1, (x * sx, CT, z), UP, 3.2, f'차체 이음 {sd} 체결')
    panel(S1, 'frame-m16-pcb', f'세로 보 {sd} (중16 PCB)', (30 * sx, LB + 1.6, 0), BK, UP, exp=(6 * sx, -14, 0), note='앞뒤 아래 보를 잇고 서보와 배터리를 받침')
    for x in (25, 35):
        for z in (-75.0, 75.0): fasten_bolt(S1, (x * sx, LB, z), DN, 3.2, f'세로 보 {sd} 체결')
B1, B2 = LT_ + 5, CT + 5
add(S1, 'battery-case-4aa', '아래 배터리 (배터리케이스 AA 4개)', (0, B1 + 9.4, 50), (79.6, 18.8, 58), BLACK, note='세로 보 위. 무게중심을 낮춤',
    origin=(0, B1, 50), xdir=RT, up=UP, exp=(0, -4, 30), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
for x in (-35.0, 35.0):
    for z in (35.0, 65.0):
        add_spacer(S1, (x, LT_, z), UP, 5, '아래 배터리 기둥', nut_face=(x, LT_ - 1.6, z), exp=(0, -8, 20))
        fasten_bolt(S1, (x, B1 + 2.5, z), UP, 2.5, '아래 배터리 귀 체결', nut=False)
add(S1, 'battery-case-4aa', '짐칸 배터리 (배터리케이스 AA 4개)', (0, B2 + 9.4, 70), (58, 18.8, 79.6), BLACK, note='짐칸 바닥',
    origin=(0, B2, 70), xdir=BK, up=UP, exp=(0, 50, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
for x in (-15.0, 15.0):
    for z in (35.0, 105.0):
        add_spacer(S1, (x, CT, z), UP, 5, '짐칸 배터리 기둥', nut_face=(x, BOT - (1.6 if z < 40 else 0), z), exp=(0, 40, 0))
        fasten_bolt(S1, (x, B2 + 2.5, z), UP, 2.5, '짐칸 배터리 귀 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 02 바퀴 묶음 4 (DC 130 × 4 · 앞 두 묶음은 후크를 축으로 꺾임)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
DRIVE = [(-1, -1, '왼 앞', 'M1', 'wheel_FL'), (-1, 1, '왼 뒤', 'M1', 'wheel_RL'), (1, -1, '오른 앞', 'M2', 'wheel_FR'), (1, 1, '오른 뒤', 'M2', 'wheel_RR')]
for sx, sz, label, port, grp in DRIVE:
    front = sz < 0; kg = ('knL' if sx < 0 else 'knR') if front else None
    Z = lambda rel: sz * (KZ - rel); at = lambda x, y, rel: (x * sx, y, Z(rel)); e = lambda y=0: (44 * sx, y, 0)
    panel(S2, 'frame-mid-pcb', f'{label} 아래 판 (중프레임 PCB)', at(70, LB + 1.6, 15), BK, UP, exp=e(-16), group=kg, note='아래 보 바로 위에 얹힘')
    if front: panel(S2, 'frame-m-pcb', f'{label} 위 판 (중프레임 4×8 PCB)', at(60, UB - 1.6, 15), BK, UP, exp=e(16), group=kg, note='위 보 바로 밑. 안쪽으로 조향 팔이 붙음')
    else: panel(S2, 'frame-mid-pcb', f'{label} 위 판 (중프레임 PCB)', at(70, UB - 1.6, 15), BK, UP, exp=e(16), note='위 보 바로 밑')
    for x, rel in ((65, -20), (75, -20), (75, 50)) + (() if front else ((65, 50),)):
        add_spacer(S2, at(x, LT_, rel), UP, 35, f'{label} 묶음 기둥', nut_face=at(x, LB + 1.6, rel), exp=e(), group=kg)
        fasten_bolt(S2, at(x, UB, rel), UP, 1.6, f'{label} 묶음 기둥 체결', nut=False, group=kg)
        if front and rel == 50: P[-1]['swap'] = 'arm'
    for rel in (-10, 40):
        add(S2, 'motor-frame-3x3', f'{label} 모터 받침 (모터프레임 3×3)', at(65, LT_ + 14, rel), (28, 28, 8), METAL, note='아래 판에 볼트로 고정',
            origin=at(79, LT_, rel), xdir=(sx, 0, 0), up=UP, exp=e(-6), h='아래 판에 볼트 3×6 + 너트')
        P[-1]['group'] = kg
        for x in (75,) if front and rel < 0 else (65, 75): fasten_bolt(S2, at(x, LT_ + 1, rel), UP, 2.6, f'{label} 모터 받침 체결', group=kg)
        for dy in (-5, 5): fasten_bolt(S2, at(79, AXLE + dy, rel), (sx, 0, 0), 3.4, f'{label} 모터 귀 체결', group=kg)
    add(S2, 'dc-motor-130-rs', f'{label} 구동 모터 {port} (DC 130rpm)', at(70.5, AXLE, 15), (33, 20, 40), BLACK, 'servo', '바퀴와 함께 꺾임' if front else '',
        origin=at(54, AXLE, 15), shaft=at(92, AXLE, 5), up=(sx, 0, 0), xdir=(0, 0, -sz), exp=e(), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트')
    P[-1]['group'] = kg
    add(S2, 'wheel-80-buggy-set', f'{label} 바퀴 {port} (버기 바퀴 Ø80)', at(WX, AXLE, 5), (33, 80, 80), BLACK, 'disc', '모터 축에 바로 끼움', axis=0,
        origin=at(WX, AXLE - 40, 5), xdir=(0, 0, -sx), up=UP, exp=(80 * sx, 0, 0), group=grp, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S2, at(WX - 5, AXLE, 5), (sx, 0, 0), f'{label} 바퀴 축 고정', group=grp)
    if front:
        hook(S2, f'{label} 꺾이는 축 위 (후크 S35)', at(KX, UT, 0), UP)
        hook(S2, f'{label} 꺾이는 축 아래 (후크 S35)', at(KX, LB, 0), DN)
    else:
        for x in (65, 75):
            for rel in (0, 10):
                fasten_bolt(S2, at(x, UT, rel), UP, 3.2, f'{label} 묶음 위 체결'); fasten_bolt(S2, at(x, LB, rel), DN, 3.2, f'{label} 묶음 아래 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 조향 (서보 1 · 막대 3)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
def bar(sheet, pid, name, a, b, y, first, **kw):
    """두 점 a → b (x, z)를 잇는 띠. first = 띠 가운데에서 a 구멍까지"""
    d = math.dist(a, b); u = ((b[0] - a[0]) / d, 0.0, (b[1] - a[1]) / d)
    panel(sheet, pid, name, (a[0] + u[0] * first, y, a[1] + u[2] * first), u, UP, **kw)
for sx, sd in SIDES:
    kg = 'knL' if sx < 0 else 'knR'
    panel(S3, 'frame-s3-pcb', f'조향 팔 {sd} (소3 PCB)', (45 * sx, UB, -35), BK, UP, exp=(20 * sx, 14, 0), group=kg, note='축에서 안쪽 30, 뒤 60 구멍에 잇는 막대가 걸림')['swap'] = 'arm'
    for z in (-45.0, -35.0):
        n = len(P); fasten_bolt(S3, (45 * sx, UT, z), UP, 3.2, f'조향 팔 {sd} 체결', group=kg)
        for p in P[n:]: p['swap'] = 'arm'
    hook(S3, f'잇는 막대 {sd} (후크 S35)', (45 * sx, UT + 1.6, ARM_BACK - KZ), UP, kg)['swap'] = 'arm'
panel(S3, 'frame-s12-pcb', '잇는 막대 (소12 PCB)', (0, UT, ARM_BACK - KZ), RT, UP, exp=(0, 22, 0), group='tie', note='두 앞바퀴를 함께 꺾음. 구멍 사이 90')['swap'] = 'arm'
HD = (math.cos(REST * DEG), 0.0, -math.sin(REST * DEG))
add(S3, 'servo-digital', '조향 서보 OUT1 (서보모터)', (0, UT - 28.5, SZ), (40, 33, 20), BLACK, 'servo', '축이 위를 봄',
    origin=(0, UT - 45, SZ), shaft=(SX, UT - 4.8, SZ), up=UP, xdir=RT, exp=(0, -34, 0), h='귀 구멍 4곳을 서보 기둥에 볼트 3×10')
for x in (-25.0, 25.0):
    for n in (1, 2, 3): panel(S3, 'frame-s3-pcb', '서보 맞춤 띠 (소3 PCB)', (x, UT - 23.4 - 1.6 * n, 5), BK, UP, exp=(0, -10 - 4 * n, 0), note='서보 높이를 4.8 올림')
    for z in (5.0, 15.0):
        add_spacer(S3, (x, LT_, z), UP, 10, '서보 기둥', nut_face=(x, LT_ - 1.6, z), exp=(0, -30, 0))
        fasten_bolt(S3, (x, UT - 21.0, z), UP, 7.2, '서보 귀 체결', nut=False, bolt_id=M10)
add(S3, 'wheel-guide-30-servo', '서보 허브 (휠가이드 서보)', (SX, UT - 4, SZ), (30, 8, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=1, origin=(SX, UT, SZ), xdir=HD, up=DN, exp=(0, 10, 0), group='horn', h='서보 출력축에 끼움')
panel(S3, 'frame-s5-pcb', '서보 막대 (소7 48mm PCB)', (SX + HD[0] * 10, UT, SZ + HD[2] * 10), HD, UP, exp=(0, 20, 0), group='horn', note='끝 구멍(30)이 미는 막대를 밂')
for r in (-10.0, 10.0): fasten_bolt(S3, (SX + HD[0] * r, UT + 1.6, SZ + HD[2] * r), UP, 4.0, '서보 허브 체결', bolt_id=M10, group='horn')
fasten_tapping(S3, (SX, UT + 1.6, SZ), UP, '서보 축 고정', group='horn')
bar(S3, 'frame-s7-pcb', '미는 막대 (소7 68mm PCB)', K0['j'], K0['h'], UT + 1.6, 25, exp=(0, 32, 0), group='rod', note='구멍 사이 55')
hook(S3, '미는 막대 고리 잇는 막대 쪽 (후크 S35)', (K0['j'][0], UT + 3.2, K0['j'][1]), UP, 'rod')
hook(S3, '미는 막대 고리 서보 쪽 (후크 S35)', (K0['h'][0], UT + 3.2, K0['h'][1]), UP, 'rod')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 앞 덮개 (CPU · 전조등)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
HT = CT + 38                # 107.2 옆판 윗면
def wall(sheet, name, z, zs, tops, e):
    """차체 옆판 두 장: 차체와 아래 L자, 덮개와 위 L자"""
    for sx, sd in SIDES:
        panel(sheet, 'frame-m-pcb', f'{name} 옆판 {sd} (중프레임 4×8 PCB)', (39 * sx, CT + 19, z), BK, (sx, 0, 0), exp=(34 * sx, e, 0))
        for c in zs: corner(sheet, f'{name} 옆판 {sd}', (39 * sx, CT, c), (-sx, 0, 0), UP, [(14.0, 3.2 if abs(c) < 39 else 1.6, True)], [(4.0, 3.2 if abs(c) < 39 else 1.6, True)], exp=(18 * sx, e, 0))
        for c in tops: corner(sheet, f'{name} 덮개 {sd}', (39 * sx, HT, c), (-sx, 0, 0), DN, [F], [N], exp=(18 * sx, e + 20, 0))
wall(S4, '앞', -80, (-95.0, -55.0), (-105.0, -75.0, -45.0), 24)
def face(sheet, name, sz, lamp):
    d = (0, 0, sz); i = (0, 0, -sz); z = 119 * sz
    panel(sheet, 'frame-m-pcb', f'{name} 판 (중프레임 4×8 PCB)', (0, CT + 19, z), RT, d, exp=(0, 24, 34 * sz))
    for x in (-5.0, 5.0): corner(sheet, f'{name} 판 아래', (x, CT, z), i, UP, [F], [(4.0, 3.2, True)], exp=(0, 24, 16 * sz))
    for x in (-5.0, 5.0): corner(sheet, f'{name} 판 위', (x, HT, z), i, DN, [F], [N], exp=(0, 40, 16 * sz))
    panel(sheet, 'battle-g', f'{name} 범퍼 (배틀무기 G)', (0, CT - 1, z + 1.6 * sz), RT, d, WHITE, exp=(0, 20, 60 * sz))
    for x in (-25.0, 25.0): fasten_bolt(sheet, (x, CT + 4, z + 3.2 * sz), d, 3.2, f'{name} 범퍼 체결')
    for x in (-35.0, 35.0): eye(sheet, lamp, (x, CT + 24), UP, z + 1.6 * sz, (1.6, 1.6), (0, 24, 40 * sz), d=d)
face(S4, '앞', -1.0, '전조등')
panel(S4, 'frame-half-pcb', '앞 덮개 (반판 PCB 6×8)', (0, HT, -90), BK, UP, exp=(0, 60, 0))
panel(S4, 'frame-mid-pcb', '앞 덮개 뒤쪽 (중프레임 PCB)', (0, HT, -50), RT, UP, exp=(0, 60, 0))
panel(S4, 'battle-s', '앞 덮개 장식 판 (배틀무기 S)', (0, HT + 11.6, -87.5), RT, UP, WHITE, exp=(0, 84, 0), note='앞 덮개 두 장을 이음')
for x in (-15.0, 15.0):
    for z in (-115.0, -55.0):
        add_spacer(S4, (x, HT + 1.6, z), UP, 10, '앞 덮개 기둥', nut_face=(x, HT, z), exp=(0, 72, 0))
        fasten_bolt(S4, (x, HT + 13.2, z), UP, 1.6, '앞 덮개 장식 체결', nut=False)
for x, z in ((-25.0, -105.0), (25.0, -105.0), (-25.0, -35.0)):
    add_spacer(S4, (x, CT, z), UP, 5, 'CPU 받침', nut_face=(x, BOT - (1.6 if z > -40 else 0), z), exp=(0, 24, 0))
    fasten_bolt(S4, (x, CT + 6.6, z), UP, 1.6, 'CPU 체결', nut=False)
add(S4, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, CT + 11.75, -67.5), (61, 13.5, 81), WHITE, note='앞 덮개 속',
    origin=(2.5, CT + 5, -67.5), xdir=BK, up=UP, exp=(0, 34, 0), h='받침 3개에 볼트 3×6')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 운전석 (앞 유리 · 핸들 · 의자 · 지붕)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
RF = CT + 108               # 177.2 지붕 아랫면
wall(S5, '운전석', 0, (-25.0, 25.0), (), 50)
for sx, sd in SIDES:
    O = (sx, 0.0, 0.0); e = lambda x, y: (x * sx, y, 0)
    for z, tag in ((-35.0, '앞'), (35.0, '뒤')):
        panel(S5, 'frame-s7-pcb', f'지붕 기둥 {sd} {tag} 위 (소7 68mm PCB)', (39 * sx, CT + 74, z), UP, O, exp=e(34, 80))
        panel(S5, 'frame-s7-pcb', f'지붕 기둥 {sd} {tag} 아래 (소7 68mm PCB)', (40.6 * sx, CT + 54, z), UP, O, exp=e(48, 64), note='옆판과 위 기둥을 이음')
        for y in (24, 34, 44, 64, 84): fasten_bolt(S5, (42.2 * sx, CT + y, z), O, 3.2, f'지붕 기둥 {sd} {tag} 체결')
        corner(S5, f'지붕 {sd} {tag}', (39 * sx, RF, z), (-sx, 0, 0), DN, [F], [N], exp=e(18, 100))
    panel(S5, 'battle-g', f'옆 띠 {sd} (배틀무기 G)', (40.6 * sx, CT + 9, 0), BK, O, WHITE, exp=e(58, 40), note='옆판 세 장을 한 줄로 이음')
    for z in (-45.0, -35.0, 35.0, 45.0): fasten_bolt(S5, (42.2 * sx, CT + 4, z), O, 3.2, f'옆 띠 {sd} 체결')
panel(S5, 'frame-half-pcb', '지붕 앞판 (반판 PCB 6×8)', (0, RF, -10), BK, UP, exp=(0, 124, 0))
panel(S5, 'frame-mid-pcb', '지붕 뒤판 (중프레임 PCB)', (0, RF, 30), RT, UP, exp=(0, 124, 0))
panel(S5, 'frame-mid-pcb', '지붕 이음 판 (중프레임 PCB)', (0, RF + 1.6, 20), RT, UP, exp=(0, 134, 0))
for x in (-25.0, -5.0, 5.0, 25.0):
    for z in (15.0, 25.0): fasten_bolt(S5, (x, RF + 3.2, z), UP, 3.2, '지붕 이음 체결')
panel(S5, 'battle-s', '하얀 지붕 (배틀무기 S)', (0, RF + 8.6, 2.5), RT, UP, WHITE, exp=(0, 154, 0))
for x in (-15.0, 15.0):
    for z in (-25.0, 35.0):
        add_spacer(S5, (x, RF + 1.6, z), UP, 7, '하얀 지붕 기둥', nut_face=(x, RF, z), exp=(0, 144, 0))
        fasten_bolt(S5, (x, RF + 10.2, z), UP, 1.6, '하얀 지붕 체결', nut=False)
panel(S5, 'pc-frame-45x60', '앞 유리 (PC 프레임 45×60)', (0, RF - 4 - 26, -39), LT, FR, CLEAR, exp=(0, 100, -30), note='지붕 앞에 매닮')
for x in (-5.0, 5.0): corner(S5, '앞 유리', (x, RF, -39), BK, DN, [F], [N], exp=(0, 110, -10))
panel(S5, 'frame-mid-pcb', '계기판 (중프레임 PCB)', (0, HT - 9, -41), RT, BK, exp=(0, 66, 12))
for x in (-5.0, 5.0): corner(S5, '계기판', (x, HT, -41), FR, DN, [N], [F], exp=(0, 60, 0))
panel(S5, 'frame-s5-pcb', '핸들 기둥 띠 (소7 48mm PCB)', (-15, HT + 6, -34.4), UP, BK, exp=(0, 74, 18))
for y in (-14, -4):
    add_spacer(S5, (-15, HT + y, -39.4), BK, 5, '핸들 띠 기둥', nut_face=(-15, HT + y, -41), exp=(0, 70, 14))
    fasten_bolt(S5, (-15, HT + y, -32.8), BK, 1.6, '핸들 기둥 띠 체결', nut=False)
for y in (6, 26):
    add_spacer(S5, (-15, HT + y, -32.8), BK, 5, '핸들 기둥', nut_face=(-15, HT + y, -34.4), exp=(0, 80, 26))
    fasten_bolt(S5, (-15, HT + y, -24.8), BK, 3.0, '핸들 체결', nut=False)
disc(S5, 'wheel-guide-30-nylon', '핸들 (휠가이드 Ø30)', (-15, HT + 16, -27.8), BK, RT, BLACK, (0, 80, 40))
SEAT = CT + 20
panel(S5, 'frame-m-pcb', '의자 바닥 (중프레임 4×8 PCB)', (0, SEAT, 0), RT, UP, exp=(0, 56, 0))
for x in (-35.0, 35.0):
    for z in (-15.0, 15.0):
        add_spacer(S5, (x, CT, z), UP, 20, '의자 기둥', nut_face=(x, BOT, z), exp=(0, 44, 0))
        fasten_bolt(S5, (x, SEAT + 1.6, z), UP, 1.6, '의자 체결', nut=False)
for x in (-30.0, -10.0, 10.0, 30.0):
    panel(S5, 'frame-option-pcb', '의자 등받이 (옵션 PCB)', (x, SEAT + 1.6 + 18, 19), UP, BK, exp=(0, 64, 14))
    corner(S5, '의자 등받이', (math.copysign(abs(x) - 5 if abs(x) > 20 else abs(x) + 5, x), SEAT + 1.6, 19), FR, UP, [N], [F], exp=(0, 60, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 06 짐칸 (뒷등 · 뒤 날개)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
wall(S6, '뒤', 80, (95.0, 55.0), (105.0, 75.0), 24)
face(S6, '뒤', 1.0, '뒷등')
panel(S6, 'frame-half-pcb', '짐칸 덮개 (반판 PCB 6×8)', (0, HT, 90), BK, UP, exp=(0, 60, 0))
for x in (-35.0, 35.0):
    for z in (85.0, 95.0):
        add_spacer(S6, (x, HT + 1.6, z), UP, 25, '뒤 날개 기둥', nut_face=(x, HT, z), exp=(0, 74, 0))
        fasten_bolt(S6, (x, HT + 28.2, z), UP, 1.6, '뒤 날개 체결', nut=False)
panel(S6, 'battle-g', '뒤 날개 (배틀무기 G)', (0, HT + 26.6, 90), RT, UP, WHITE, exp=(0, 90, 0))
add(S6, 'bt-module', '블루투스 (블루투스 모듈)', (0, HT + 6.6 + 4.75, 76), (48, 9.5, 28), BLUE, note='짐칸 덮개 위',
    origin=(0, HT + 6.6, 76), xdir=RT, up=UP, exp=(0, 74, 0), use='조종: 스마트폰 블루투스로 달리기 · 조향', h='서포트 5 두 개에 볼트 3×6')
for x in (-15.0, 15.0):
    add_spacer(S6, (x, HT + 1.6, 65.0), UP, 5, '블루투스 기둥', nut_face=(x, HT, 65.0), exp=(0, 66, 0))
    fasten_bolt(S6, (x, HT + 8.2, 65.0), UP, 1.6, '블루투스 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 바퀴 덮개 4
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
FT = CT + 30                # 99.2 바퀴 덮개 윗면
for sx, sz, label, _, _ in DRIVE:
    panel(S7, 'frame-m-pcb', f'{label} 바퀴 덮개 (중프레임 4×8 PCB)', (79.6 * sx, FT - 1.6, 80 * sz), RT, UP, exp=(60 * sx, 30, 0))
    for z in (65.0, 95.0): corner(S7, f'{label} 바퀴 덮개', (40.6 * sx, FT, z * sz), (sx, 0, 0), UP, [F], [N], exp=(40 * sx, 34, 0))
    panel(S7, 'battle-g', f'{label} 바퀴 덮개 띠 (배틀무기 G)', (99.6 * sx, FT, 80 * sz), BK, UP, WHITE, exp=(60 * sx, 44, 0))
    for x in (94.6, 104.6):
        for z in (65.0, 95.0): fasten_bolt(S7, (x * sx, FT + 1.6, z * sz), UP, 3.2, f'{label} 바퀴 덮개 띠 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
# 실험 부품: 조향 팔을 바깥 구멍으로 옮기고 구멍 사이 150인 막대로 바꿈 (부품 수에는 넣지 않음)
_n0 = len(P)
_z = ARM_BACK - KZ
for sx, sd in SIDES:
    kg = 'knL' if sx < 0 else 'knR'
    panel(S3, 'frame-option-pcb', f'바깥 조향 팔 {sd} (옵션 PCB)', (70 * sx, UB, -40), BK, UP, group=kg)
    for z in (-55.0, -45.0): fasten_bolt(S3, (75 * sx, UT, z), UP, 3.2, f'바깥 조향 팔 {sd} 체결', group=kg)
    fasten_bolt(S3, (75 * sx, UT, -35.0), UP, 3.2, f'바깥 조향 팔 {sd} 기둥 체결', nut=False, group=kg)
    hook(S3, f'긴 잇는 막대 {sd} (후크 S35)', (75 * sx, UT + 1.6, _z), UP, kg)
panel(S3, 'frame-s12-pcb', '긴 잇는 막대 오른 (소12 PCB)', (20, UT, _z), RT, UP, group='tie')
panel(S3, 'frame-s4-pcb', '긴 잇는 막대 왼 (소4 PCB)', (-60, UT, _z), RT, UP, group='tie')
panel(S3, 'frame-s4-pcb', '긴 잇는 막대 이음 띠 (소4 PCB)', (-40, UT + 1.6, _z), RT, UP, group='tie')
for x in (-55.0, -45.0, -35.0, -25.0): fasten_bolt(S3, (x, UT, _z), DN, 3.2, '긴 잇는 막대 이음 체결', group='tie')
EXP = P[_n0:]; del P[_n0:]
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 4 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10,
    'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-main-pcb': 28, 'frame-mid-pcb': 5,
    'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0,
    'l-frame-2x2': 2.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 'pc-frame-45x60': 5, 's-hook-35': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45,
    'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (CG_Z + WZ, WZ - CG_Z, WX - abs(CG_X))]     # 앞 · 뒤 · 옆
def ideal(out):
    """바깥 바퀴가 out°일 때 옆으로 미끄러지지 않는 안쪽 바퀴의 각 (°)"""
    return math.atan(1 / (1 / math.tan(out * DEG) - 2 * KX / (2 * WZ))) / DEG
def right_turn(out, equal=False): return tie(out, equal)['tr']      # 오른쪽으로 돌 때: 왼 = 바깥, 오른 = 안쪽
S_X = 121                   # 실험에서 왼쪽 끝 (더 돌리면 서보 막대가 긴 막대에 닿음)
END = {s: steer(s) for s in (S_L, S_R)}
OUTER = END[S_R]['tl']        # 가장 많이 꺾었을 때 바깥 바퀴
TURN_R = 2 * WZ / math.tan(OUTER * DEG) - KX       # 뒤 축 가운데가 도는 반지름
SLOW = (TURN_R - WX) / (TURN_R + WX)             # 다 꺾었을 때 안쪽 뒷바퀴 길 ÷ 바깥 뒷바퀴 길

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 차체 · 센서 0)', None)),
    ('01', ('차체 뼈대 (메인 PCB 2장 · 보 6 · 배터리 2)', S1)),
    ('02', ('바퀴 묶음 (모터 4 · 바퀴 4)', S2)),
    ('03', ('조향 (서보 1 · 막대 3)', S3)),
    ('04', ('앞 덮개 (CPU · 전조등)', S4)),
    ('05', ('운전석 · 지붕', S5)),
    ('06', ('짐칸 (뒷등 · 뒤 날개)', S6)),
    ('07', ('바퀴 덮개 4', S7)),
    ('08', ('안쪽 바퀴가 더 꺾이는 조향 · 똑같이 꺾기 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에. 앞 모터 선은 꺾일 만큼 여유를 둠'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에. 앞 모터 선은 꺾일 만큼 여유를 둠'),
    ('OUT1', '조향 서보 (Digital)', 'servo-digital', f'{S_L}° (왼쪽 끝) ~ {REST:.0f}° (똑바로) ~ {S_R}° (오른쪽 끝)'),
    ('UART', '블루투스 모듈', 'bt-module', '짐칸 덮개 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '세로 보 위 · 짐칸 바닥'),
]

CHANGES = [
    ('앞바퀴가 꺾이는 축 사이', '130', '150. 중16 프레임의 맨 끝 구멍에 걸어 보가 바퀴 안쪽에서 끝남'),
    ('꺾이는 축과 바퀴 축', '같은 자리', '꺾이는 축이 5 앞. 달리면 바퀴가 저절로 똑바로 돌아오려 함'),
    ('조향 팔', '안쪽 20, 뒤 40', '안쪽 30, 뒤 60. 축 사이가 넓어져 안쪽 바퀴를 더 꺾어야 함'),
    ('바퀴 묶음', '모터프레임 위아래', '아래 판과 위 판을 서포트 35로 이은 상자. 후크가 모터에 닿지 않게 아래 판을 17.8로 내림'),
    ('차체 판 밑면', '71.6', '67.6'),
    ('서보 축 · 막대', '(−20, 5) · 막대 30 · 미는 막대 55', '(−10, 10) · 막대 30 · 미는 막대 55'),
    ('서보가 도는 각', '79 ~ 124°', f'{S_L} ~ {S_R}°. 더 많이 도는 대신 힘이 덜 듦'),
    ('실험 막대', '중16 프레임', '소12 + 소4를 이은 막대 (구멍 사이 150). 중16은 넓어서 서보 막대와 닿음'),
    ('실험에서 도는 쪽', '양쪽', f'오른쪽만 (서보 {S_X} ~ {S_R}°). 왼쪽으로 많이 꺾으면 서보 막대가 긴 막대에 닿음'),
    ('배터리', '차체 밑에 두 개를 겹침', '하나는 세로 보 위, 하나는 짐칸. CPU는 앞 덮개 속'),
    ('앞 유리', '2장', '1장. 지붕 앞에 매닮'),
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
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장을 길게 잇고 중프레임 PCB 2장으로 이음', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.5 · 2.6 바퀴', '바퀴 4개 모두 DC 모터에 직접 끼움', bom['wheel-80-buggy-set'] == 4),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '0개', not any(k.startswith('sensor') for k in bom)),
    ('10.7 움직임', f'조향 서보 {S_L} ~ {S_R}° (4° 간격), 실험은 {S_X} ~ {S_R}°: check-overlap --sweep', True),
    ('안쪽 바퀴', f'바깥 {OUTER:.0f}°일 때 안쪽 {right_turn(OUTER):.1f}° (미끄러지지 않는 각 {ideal(OUTER):.1f}°)', abs(right_turn(OUTER) - ideal(OUTER)) < 1.5),
    ('좌우', f'왼쪽 끝 {-END[S_L]["tr"]:.1f}° / {-END[S_L]["tl"]:.1f}°, 오른쪽 끝 {END[S_R]["tl"]:.1f}° / {END[S_R]["tr"]:.1f}° (바깥 / 안쪽)', abs(END[S_L]['tl'] + END[S_R]['tr']) < 1.5),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '8개. 모두 맞닿은 2장', bom['s-hook-35'] == 8),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'조향 자동차 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'서보 1개로 두 앞바퀴를 함께 꺾음 (바깥 {OUTER:.0f}° · 안쪽 {right_turn(OUTER):.0f}°) · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '안쪽 바퀴가 더 꺾이는 조향 · 똑같이 꺾기 실험', f'조향 서보 {S_L}° (왼쪽) ~ {S_R}° (오른쪽)')
    S = 0.95
    def view(cx, gy, v, equal, cap):
        X, Y = (lambda x: cx + x * S), (lambda z: gy + z * S)
        def line(p, q, col, w, more=''): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"{more}/>')
        def poly(ps, col): sv.add(f'<polygon points="{" ".join(f"{X(p[0]):.1f},{Y(p[1]):.1f}" for p in ps)}" fill="{col}" stroke="#1d2230" stroke-width="1"/>')
        poly([(-39, -119), (39, -119), (39, 119), (-39, 119)], '#e3e8ef')
        for sx in (-1, 1): poly([(sx * (WX + a), WZ + b) for a, b in ((-16, -39), (16, -39), (16, 39), (-16, 39))], '#3a4152')
        dots = [(SX, SZ), v['h'], v['j'], v['a'], v['b']]
        for sx, t in ((-1, v['tl']), (1, v['tr'])):
            f = lambda a, b: turned(sx * KX, (sx * a, b), t)
            poly([f(WX - KX + a, 5 + b) for a, b in ((-16, -39), (16, -39), (16, 39), (-16, 39))], '#3a4152')
            line(f(0, 0), f(0 if equal else -ARM_IN, ARM_BACK), '#e0a800', 8); dots.append(f(0, 0))
        line(v['a'], v['b'], '#2fae67', 6); line(v['j'], v['h'], '#2f6fd6', 6); line((SX, SZ), v['h'], '#d9542b', 8)
        for p in dots: sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="3" fill="#ffffff" stroke="#1d2230" stroke-width="1.3"/>')
        sv.text(cx, gy + 140, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 위에서 본 조향 (위쪽이 앞). 노랑 = 조향 팔, 초록 = 잇는 막대, 파랑 = 미는 막대, 주황 = 서보 막대', 12, '#1d2230', 700)
    view(210, 250, K0, False, '똑바로'); view(590, 250, END[S_R], False, f'오른쪽 끝: 바깥 {OUTER:.0f}°, 안쪽 {right_turn(OUTER):.0f}°')
    view(210, 560, END[S_L], False, '왼쪽 끝'); view(590, 560, tie(OUTER, True), True, f'실험: 두 바퀴 모두 {OUTER:.0f}°')
    x, y = 40, 745
    sv.text(x, y, '② 오른쪽으로 돌 때 안쪽 바퀴의 각', 12, '#1d2230', 700); y += 24
    cols = (0, 110, 300, 450, 600)
    for q, s_ in zip(cols, ('바깥 바퀴', '미끄러지지 않는 각', '기본', '실험', '실험에서 어긋난 각')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for a in (5, 10, 13, 16):
        y += 20
        for q, s_ in zip(cols, (f'{a}°', f'{ideal(a):.1f}°', f'{right_turn(a):.1f}°', f'{right_turn(a, True):.1f}°', f'{ideal(a) - a:.1f}°')): sv.text(x + q, y, s_, 10.5)
    x, y = 850, 110
    for head, lines in (
        ('③ 왜 안쪽 바퀴가 더 꺾여야 할까', ('돌 때 네 바퀴는 한 점을 가운데로 둥글게 간다', '안쪽 바퀴는 그 점에 가까워 더 작은 원을 그린다', '작은 원을 그리려면 더 많이 꺾여야 한다', '조향 팔을 안쪽으로 기울여 두면 저절로 그렇게 된다')),
        ('④ 실험: 두 바퀴를 똑같이 꺾으면?', ('조향 팔을 바깥 구멍으로 옮기고 구멍 사이 150인 막대로 바꾼다', '두 바퀴가 나란히 꺾여 가운데 점이 하나로 모이지 않는다', f'다 꺾으면 안쪽 바퀴가 {ideal(OUTER) - OUTER:.0f}° 어긋나 옆으로 끌린다', f'오른쪽으로만 돈다. 서보를 {S_X}°보다 왼쪽으로 돌리지 않는다', '종이 위에서 천천히 돌며 바퀴 자국과 소리를 비교한다')),
        ('⑤ 꼭 지킬 것', (f'서보를 {REST:.0f}°에 맞추고 바퀴를 똑바로 둔 채 허브를 끼운다', '달리면서 꺾는다. 멈춘 채 꺾으면 바퀴가 끌려 힘이 많이 든다', f'다 꺾었을 때 안쪽 모터 속도는 바깥의 {SLOW:.2f}배로 줄인다', '앞 모터 선은 바퀴가 꺾일 만큼 여유를 둔다')),
        ('⑥ 무게와 넘어짐', (f'가장 작게 도는 반지름은 뒤 축 가운데에서 약 {TURN_R / 10:.0f} cm', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '셈한 값이다. 바퀴가 옆으로 기우는지는 실물에서 확인한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 23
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
    a('1단계 설계서(`/mnt/project-files/steering-car/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/steering_car_blueprint.py` · 검사: `node tools/check-rules.mjs steering-car` · `node tools/check-overlap.mjs steering-car --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('서보 하나로 두 앞바퀴를 함께 꺾는 방법, 앞뒤 축 거리 160, 두 바퀴를 똑같이 꺾는 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 조향 (OUT1) | 서보 {S_L} ~ {S_R}° · 바깥 바퀴 {OUTER:.0f}°, 안쪽 바퀴 {right_turn(OUTER):.0f}° · 도는 반지름 약 {TURN_R / 10:.0f} cm |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 앞바퀴를 똑바로 둔 값입니다.')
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
    'steer': {'pivot': [KX, -KZ], 'arm': [ARM_IN, ARM_BACK], 'servo': [SX, SZ], 'horn': RA, 'rod': ROD, 'tieAt': TIE_H,
              'rest': round(REST, 3), 'left': S_L, 'right': S_R, 'expLeft': S_X, 'wheelBase': 2 * WZ, 'track': 2 * WX},
    'wheels': {g: {'pivot': [WX * sx, AXLE, WZ * sz], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'wheelR': AXLE,
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s3-pcb'], ['s-hook-35', 'frame-s5-pcb'],
        ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-m16-pcb'], ['s-hook-35', 'frame-m-pcb'], ['s-hook-35', 'frame-mid-pcb'], ['s-hook-35', 'frame-option-pcb'], ['s-hook-35', 'frame-s12-pcb'], ['s-hook-35', 'frame-s4-pcb'], ['s-hook-35', 'frame-half-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'steering-car'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'steering-car', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 조향 자동차 조립 데이터 — tools/steering_car_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('// 실험 모드에서 swap: \'arm\' 부품(조향 팔 · 잇는 막대) 대신 들어가는 바깥 조향 팔과 긴 막대\nexport const EXPERIMENT = ' + json.dumps([_pack(p) for p in EXP], ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'조향 자동차 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 똑바로 {REST:.1f} · 왼 끝 {END[S_L]["tl"]:.1f}/{END[S_L]["tr"]:.1f} · 오른 끝 {OUTER:.1f}/{right_turn(OUTER):.1f} · 이상 {ideal(OUTER):.1f} · 반지름 {TURN_R:.0f} · 안쪽 속도 {SLOW:.2f}')
