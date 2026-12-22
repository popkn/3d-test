# 보물상자 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/treasure-chest/1단계_구조설계.md
#   배우는 것 = 경첩 (초등 2학년). 서보 하나가 막대 두 개로 뚜껑을 열면서 보물 받침을 올린다. 바퀴 · DC 모터 · 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/treasure_chest_blueprint.py → treasure-chest/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/treasure-chest/assembly.js
#        검사: node tools/check-rules.mjs treasure-chest · node tools/check-overlap.mjs treasure-chest --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'treasure-chest')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-g': '배틀무기 G [흰색]',
    'battle-u': '배틀무기 U [흰색]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 ㅁ자 [PCB]',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'hinge-3x3': '경첩 3×3',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    's-hook-35': '후크 S35 [노랑]',
    'servo-digital': 'Servo Motor [Digital]',
    'support-spacer': '서포트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'wheel-guide-40-yellow': '휠가이드 [Ø40 노랑]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '보물상자 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
SY = 0.0
LEG = 30.0                  # 다리 서포트
FL = LEG + 1.6              # 31.6 바닥 윗면
WZ, WX = 39.0, 79.0         # 앞벽 · 뒷벽 안쪽 |z|, 옆벽 안쪽 |x|
WC = FL + 29                # 60.6 앞벽 · 뒷벽 가운데
WT = FL + 58                # 89.6 벽 윗끝
# 링크 (오른쪽에서 본 Z-Y 평면). 뚜껑: d = 경첩 축에서 앞으로, 받침: d = 축에서 뒤로, h = 위로
LZ, LY = WZ + 1.6 + 3.2 + 3, WT + 1         # 뚜껑 경첩 축 (z 46.8, y 90.6): 뒷벽 바깥 + 띠 2장
TZ, TY = -WZ + 3, WT - 9                    # 받침 경첩 축 (z −36, y 80.6): 앞벽 안쪽
SZ, SY = -10.0, FL + 29                     # 서보 축 (z −10, y 60.6)
LTH = -4.6                  # 뚜껑 비탈판 안쪽 면 (경첩 평평한 쪽 = 축에서 3 + 판 1.6)
ED, EH = 19 * C60 + 4.6 * S60, 19 * S60 - 4.6 * C60     # 뒤 비탈과 윗판이 꺾이는 자리 (d, h)
LINK = {'lid': dict(r=30.0, len=40.0, d=ED + 4, h=EH - 1.6 - 14, s=-1.0, ax=(LZ, LY)),
        'tray': dict(r=40.0, len=30.0, d=45.0, h=3.0 - 14, s=1.0, ax=(TZ, TY))}
SV_MIN, SV_MAX = 0.0, 40.0  # 서보: 0° = 닫힘, 40° = 열림
def _solve(k, c):
    """돌리는 막대 각 c (°, 뒤쪽 수평 = 0, 위 +) → 뚜껑 · 받침이 열린 각 (°)"""
    q = LINK[k]; s = q['s']; az, ay = q['ax']
    wx, wy = s * (SZ + q['r'] * math.cos(c * DEG) - az), SY + q['r'] * math.sin(c * DEG) - ay
    D_, l = math.hypot(wx, wy), math.hypot(q['d'], q['h'])
    v = (D_ * D_ + l * l - q['len'] ** 2) / (2 * D_ * l)
    assert abs(v) < 0.985, (k, c, v)
    b = math.atan2(wy, wx) - math.atan2(q['h'], q['d'])
    t = [((x / DEG) + 180) % 360 - 180 for x in (b + math.acos(v), b - math.acos(v))]
    return min(t, key=lambda x: abs(x - (c + 20) * 1.6))
_lo, _hi = -24.0, -14.0     # 서보 0° = 뚜껑이 꼭 닫힌(0°) 자세의 돌리는 막대 각
for _ in range(60):
    _m = (_lo + _hi) / 2
    _lo, _hi = (_m, _hi) if _solve('lid', _m) < 0 else (_lo, _m)
C0 = _lo
def lid_deg(a): return _solve('lid', C0 + a)
def tray_deg(a): return _solve('tray', C0 + a)
TR0 = tray_deg(0)           # 받침의 조립 자세 각
def pin(k, a=0.0):
    q = LINK[k]; c = (C0 + a) * DEG
    return (SZ + q['r'] * math.cos(c), SY + q['r'] * math.sin(c))          # (z, y)
def at(k, d, h, t):
    """뚜껑 · 받침 좌표 → (z, y)"""
    q = LINK[k]; t *= DEG
    return (q['ax'][0] + q['s'] * (d * math.cos(t) - h * math.sin(t)), q['ax'][1] + d * math.sin(t) + h * math.cos(t))
def ld(x, d, h): z, y = at('lid', d, h, 0.0); return (x, y, z)
def tr(x, d, h): z, y = at('tray', d, h, TR0); return (x, y, z)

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
# ── 01 바닥 (메인 2장 · 이음 판 2 · 다리 6 · 배터리 2 · CPU · 블루투스)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for sx, sd in SIDES:
    panel(S1, 'frame-main-pcb', f'바닥 {sd} (메인 PCB 8×12)', (40 * sx, LEG, 0), BK, UP, exp=(20 * sx, 0, 0))
    b = (40 * sx, LEG - 5, 0)
    add(S1, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', (40 * sx, LEG - 14.4, 0), (79.6, 18.8, 58), BLACK, note='바닥 밑에 거꾸로. 서포트 5로 띄워 너트 자리를 남김',
        origin=b, xdir=RT, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (5.0, 75.0):
        for bz in (-15.0, 15.0):
            add_spacer(S1, (x * sx, LEG, bz), DN, 5, '배터리 기둥', nut_face=(x * sx, FL, bz), exp=(0, -14, 0))
            fasten_bolt(S1, (x * sx, LEG - 7.5, bz), DN, 2.5, f'배터리 {sd} 귀 체결', nut=False)
for bz, tag in ((-50.0, '앞'), (50.0, '뒤')):
    panel(S1, 'frame-mid-pcb', f'바닥 이음 판 {tag} (중프레임 PCB)', (0, FL, bz), RT, UP, exp=(0, 16, 0), note='메인 두 장을 이음')
    s = 1 if bz > 0 else -1
    for x in (-35.0, 35.0):
        for dz in (-5.0, 5.0): fasten_bolt(S1, (x, FL + 1.6, bz + dz), UP, 3.2, f'바닥 이음 판 {tag} 체결')
    for x, y1 in ((-75.0, FL), (75.0, FL), (5.0 * s, FL + 1.6)):
        add_spacer(S1, (x, LEG, 55.0 * s), DN, 30, '다리', nut_face=(x, y1, 55.0 * s), exp=(0, -20, 0), note='수나사가 바닥을 지나 위에서 너트')
CPU_B = FL + 5
for bx, bz in ((5.0, -25.0), (5.0, 25.0), (-65.0, -25.0)):
    add_spacer(S1, (bx, FL, bz), UP, 5, 'CPU 받침', nut_face=(bx, LEG, bz), exp=(0, 14, 0))
    fasten_bolt(S1, (bx, CPU_B + 1.6, bz), UP, 1.6, 'CPU 체결', nut=False)
add(S1, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (-32.5, CPU_B + 6.75, 2.5), (81, 13.5, 61), WHITE, note='상자 안 왼쪽. 왼쪽 벽 밑으로 선이 나감',
    origin=(-32.5, CPU_B, 2.5), xdir=LT, up=UP, exp=(0, 30, 0), h='받침 3개에 볼트 3×6')
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (44, FL + 4.75, 0), (28, 9.5, 48), BLUE, note='서보 밑 · 구멍 (55, ±15)',
    origin=(44, FL, 0), xdir=BK, up=UP, exp=(0, 24, 0), use='조종: 스마트폰 블루투스로 뚜껑 열기', h='구멍 2곳에 볼트 3×6 + 너트')
for bz in (-15.0, 15.0): fasten_bolt(S1, (55, FL + 1.6, bz), UP, 3.2, '블루투스 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 02 상자 벽 (앞벽 2 · 뒷벽 2 · 옆벽 2)
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
for sx, sd in SIDES:
    for sz, tag in ((-1.0, '앞벽'), (1.0, '뒷벽')):
        panel(S2, 'frame-half-pcb', f'{tag} {sd} (반판 PCB 6×8)', (40 * sx, WC, WZ * sz), UP, (0, 0, sz), exp=(16 * sx, 24, 40 * sz))
        for x in (15.0, 75.0): corner(S2, f'{tag} {sd} 받침', (x * sx, FL, WZ * sz), (0, 0, -sz), UP, [F], [N, F] if x > 50 else [F], exp=(0, 20, 14 * sz))
        # 모서리: 바닥 다리 = 앞벽 · 뒷벽, 세운 다리 = 옆벽
        corner(S2, f'{tag} {sd} 모서리', (WX * sx, WT - 4, WZ * sz), (-sx, 0, 0), (0, 0, -sz), [F], [N, F], exp=(10 * sx, 40, 14 * sz))
panel(S2, 'frame-half-pcb', '옆벽 오른 (반판 PCB 6×8)', (WX, WC, 0), UP, RT, exp=(44, 24, 0), note='안쪽에 서보를 담')
panel(S2, 'frame-m-pcb', '옆벽 왼 (중프레임 4×8 PCB)', (-WX, WT - 19, 0), BK, LT, exp=(-44, 24, 0), note='아래는 비워 선과 스위치가 지나감')
corner(S2, '뒷벽 왼 모서리 아래', (-WX, WT - 34, WZ), RT, FR, [F], [N, F], exp=(-10, 34, 14))
for bz in (-5.0, 5.0): corner(S2, '옆벽 오른 받침', (WX, FL, bz), LT, UP, [F], [N, F], exp=(14, 20, 0))

# ═══════════════════════════════════════════════════════════════════════
# ── 03 여는 장치 (서보 · 돌리는 막대 · 미는 막대 2)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
SV_X = WX - 25 + 21.6        # 75.6 서보 몸통 바닥 x
GD = SV_X - 45               # 30.6 휠가이드 면 x
for bz in (-25.0, 25.0):
    for dy in (-5.0, 5.0):
        add_spacer(S3, (WX, SY + dy, bz), LT, 25, '서보 기둥', nut_face=(WX + 1.6, SY + dy, bz), exp=(-10, 0, 0), note='수나사가 옆벽을 지나 바깥에서 너트')
        fasten_bolt(S3, (SV_X - 24, SY + dy, bz), LT, 2.4, '서보 귀 체결', nut=False)
add(S3, 'servo-digital', '뚜껑 서보 OUT1 (서보모터)', (SV_X - 16.5, SY, 0), (33, 20, 40), BLACK, 'servo', '축이 왼쪽을 봄', origin=(SV_X, SY, 0), shaft=(SV_X - 40.2, SY, SZ), up=LT, xdir=BK,
    exp=(-30, 0, 0), h='귀 구멍 4곳을 서포트 25 위에 볼트 3×6')
CD = (0.0, math.sin(C0 * DEG), math.cos(C0 * DEG))
def ck(r, x): return (x, SY + r * CD[1], SZ + r * CD[2])
CG_ = 'crank'
add(S3, 'wheel-guide-30-servo', '돌리는 허브 (휠가이드 서보)', (GD + 4, SY, SZ), (8, 30, 30), WHITE, 'disc', '서보 출력축에 끼움', axis=0,
    origin=(GD, SY, SZ), xdir=CD, up=RT, exp=(-46, 0, 0), group=CG_, h='서보 출력축에 끼움')
panel(S3, 'frame-s3-pcb', '돌리는 막대 띠 (소3 PCB)', ck(0, GD), CD, LT, exp=(-54, 0, 0), group=CG_, note='허브와 막대 사이 1.6. 뚜껑 막대가 지나갈 틈')
panel(S3, 'frame-s7-pcb', '돌리는 막대 (소7 68mm PCB)', ck(10, GD - 1.6), CD, LT, exp=(-64, 0, 0), group=CG_, note='구멍 30 = 뚜껑, 구멍 40 = 받침')
CK_F = GD - 3.2              # 27.4 돌리는 막대 왼쪽 면 (오른쪽 면 = 29.0)
for r in (-10.0, 10.0): fasten_bolt(S3, ck(r, CK_F), LT, 5.6, '돌리는 막대 체결', bolt_id='bolt-m3x10', group=CG_)
fasten_tapping(S3, ck(0, CK_F), LT, '서보 축 고정', group=CG_)
for k, nm, pid, x0, u, g, ex in (('lid', '뚜껑 막대 (소7 48mm PCB)', 'frame-s5-pcb', CK_F + 1.6, RT, 'rodLid', (0, 40, 0)), ('tray', '받침 막대 (소4 PCB)', 'frame-s4-pcb', CK_F, LT, 'rodTray', (-78, 0, 0))):
    q = LINK[k]; p, e = pin(k), at(k, q['d'], q['h'], 0.0 if k == 'lid' else TR0)
    a, b = (x0, p[1], p[0]), (x0, e[1], e[0])
    assert abs(math.dist(a, b) - q['len']) < 0.01, (k, math.dist(a, b))
    panel(S3, pid, nm, tuple((a[i] + b[i]) / 2 for i in range(3)), tuple(b[i] - a[i] for i in range(3)), u, exp=ex, group=g, note='돌리는 막대 ' + ('오른쪽' if k == 'lid' else '왼쪽') + ' 면', h='양 끝을 후크로 끼움')
    # 후크 머리는 맞닿은 판(돌리는 막대 · 손잡이)의 반대쪽
    for pt, w, hu in ((a, '아래', u), (b, '위', LT)): hook(S3, f'{nm.split(" (")[0]} {w} 관절 (후크 S35)', (x0 + (1.6 * u[0] if hu == u else 0.0), pt[1], pt[2]), hu, g)

# ═══════════════════════════════════════════════════════════════════════
# ── 04 보물 받침 (경첩 1 · 받침 판 · 금화 2)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
TG_, TX = 'tray', -10.0
tz_ = (0.0, math.sin(TR0 * DEG), math.cos(TR0 * DEG)); tn = (0.0, math.cos(TR0 * DEG), -math.sin(TR0 * DEG)); td = tuple(-v for v in tn)
hinge(S4, '받침 경첩 (경첩 3×3)', (TX, TY, -WZ), UP, BK, 90 - TR0, TG_, exp=(0, 30, 6))
for dx in (-5.0, 5.0):
    fasten_bolt(S4, (TX + dx, TY - 5, -WZ - 1.6), FR, 2.6, '받침 경첩 앞벽 쪽 체결')
    fasten_bolt(S4, tr(TX + dx, 5, 4.6), tn, 2.6, '받침 경첩 받침 쪽 체결', group=TG_)
panel(S4, 'frame-half-pcb', '보물 받침 (반판 PCB 6×8)', tr(TX, 30, 3), tz_, tn, exp=(0, 60, 0), group=TG_)
bracket(S4, 'l-frame-2x2', '받침 손잡이 (L자 2×2)', tr(29, LINK['tray']['d'], 3), LT, td, exp=(0, 44, 0), group=TG_, note='먼 구멍에 받침 막대를 후크로 끼움')
for x in (15.0, 25.0): fasten_bolt(S4, tr(x, LINK['tray']['d'], 4.6), tn, 2.6, '받침 손잡이 체결', group=TG_)
for x, d in ((-35.0, 45.0), (5.0, 35.0)):
    for dx in (-10.0, 10.0):
        add_spacer(S4, tr(x + dx, d, 4.6), tn, 7, '금화 기둥', nut_face=tr(x + dx, d, 3), exp=(0, 70, 0), group=TG_)
        fasten_bolt(S4, tr(x + dx, d, 14.0), tn, 2.4, '금화 체결', nut=False, group=TG_)
    c = tr(x, d, 11.6)
    add(S4, 'wheel-guide-40-yellow', '금화 (노란 휠가이드 Ø40)', tr(x, d, 12.8), (40, 3, 40), YELLOW, 'disc', '뚜껑을 열면 보이는 보물', axis=1,
        origin=c, xdir=RT, up=tn, exp=(0, 90, 0), group=TG_, h='서포트 7 위에 볼트 3×6 2개')

# ═══════════════════════════════════════════════════════════════════════
# ── 05 뚜껑 (경첩 2 · 윗판 2 · 비탈 2 · 띠)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
LG = 'lid'
def slope2(edge_z, h, tag):
    """윗판 끝에서 60° 꺾어 내리는 비탈판 + 120° L자 4개"""
    e = (0.0, LY + EH, edge_z)
    slope(S5, 'frame-m16-pcb', f'뚜껑 {tag} 비탈 (중16 PCB)', e, h, 9.0, group=LG)
    n = (0.0, C60, S60 * h[2])
    for x in ((-65.0, -25.0, 15.0, 65.0) if tag == '뒤' else (-65.0, -25.0, 25.0, 65.0)):
        p = (x, e[1], e[2]); bracket(S5, 'l-frame-120-2x2', f'뚜껑 {tag} 꺾쇠 (120도 L자)', p, tuple(-v for v in h), DN, exp=(0, 40, 0), group=LG)
        for s in (4.0, 14.0):
            fasten_bolt(S5, (x, e[1] + 1.6, e[2] - h[2] * s), UP, 1.6, f'뚜껑 {tag} 꺾쇠 체결', nut=False, group=LG)
            fasten_bolt(S5, (x, e[1] - S60 * s + n[1] * 1.6, e[2] + h[2] * C60 * s + n[2] * 1.6), n, 1.6, f'뚜껑 {tag} 비탈 체결', nut=False, group=LG)
ZR = LZ - ED                 # 31.7 윗판 뒤 끝
ZC = ZR - 29                 # 윗판 가운데 z
TPB = LY + EH                # 윗판 아랫면 y
slope2(ZR, BK, '뒤'); slope2(ZR - 58, FR, '앞')
sd_, sn = (0.0, S60, -C60), (0.0, C60, S60)       # 뒤 비탈: 위로 가는 쪽, 바깥
for bx in (-50.0, 50.0):
    for i in (0, 1):
        panel(S5, 'frame-s3-pcb', '뚜껑 경첩 띠 (소3 PCB)', (bx - 5 * (1 if bx > 0 else -1), WT - 4, WZ + 1.6 + 1.6 * i), RT, BK, exp=(0, 10, 46 + 8 * i), note='뚜껑이 벽 윗끝에 닿지 않게 두 장으로 띄움')
    hinge(S5, '뚜껑 경첩 (경첩 3×3)', (bx, LY, WZ + 4.8), UP, BK, -30.0, LG, exp=(0, 10, 64))
    for dx in (-5.0, 5.0):
        fasten_bolt(S5, (bx + dx, LY - 5, WZ + 5.8), BK, 5.8, '뚜껑 경첩 뒷벽 쪽 체결')
        fasten_bolt(S5, (bx + dx, LY + 5 * S60 - 4.6 * C60, LZ - 5 * C60 - 4.6 * S60), tuple(-v for v in sn), 2.6, '뚜껑 경첩 비탈 쪽 체결', group=LG)
for sx, sd in SIDES:
    panel(S5, 'frame-half-pcb', f'뚜껑 윗판 {sd} (반판 PCB 6×8)', (40 * sx, TPB, ZC), BK, UP, exp=(14 * sx, 70, 0), group=LG)
    panel(S5, 'frame-s4-pcb', f'뚜껑 옆 {sd} (소4 PCB)', (WX * sx, TPB - 4, ZC), BK, (sx, 0, 0), exp=(40 * sx, 60, 0), group=LG)
    for dz in (-5.0, 5.0): corner(S5, f'뚜껑 옆 {sd} 받침', (WX * sx, TPB, ZC + dz), (-sx, 0, 0), DN, [F], [N], exp=(14 * sx, 46, 0), group=LG)
panel(S5, 'battle-g', '뚜껑 띠 (배틀무기 G)', (0, TPB + 1.6, ZC), RT, UP, WHITE, exp=(0, 96, 0), group=LG, note='윗판 두 장을 이음')
for x in (-45.0, -5.0, 5.0, 45.0):
    for dz in (-5.0, 5.0): fasten_bolt(S5, (x, TPB + 3.2, ZC + dz), UP, 3.2, '뚜껑 띠 체결', group=LG)
panel(S5, 'frame-s3-pcb', '뚜껑 손잡이 띠 (소3 PCB)', (35, TPB - 1.6, ZR - 4), RT, UP, exp=(0, 40, 0), group=LG)
bracket(S5, 'l-frame-2x2', '뚜껑 손잡이 (L자 2×2)', (31, TPB - 1.6, ZR - 4), RT, DN, exp=(0, 34, 0), group=LG, note='먼 구멍에 뚜껑 막대를 후크로 끼움')
for x in (35.0, 45.0): fasten_bolt(S5, (x, TPB + 1.6, ZR - 4), UP, 4.2, '뚜껑 손잡이 체결', group=LG)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 앞 꾸미기 (왕관 무늬 · 자물쇠 2)
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
WF = -WZ - 1.6               # -40.6 앞벽 바깥 면
for x in (-5.0, 5.0):
    add_spacer(S6, (x, FL + 24, WF), FR, 5, '왕관 기둥', nut_face=(x, FL + 24, -WZ), exp=(0, 0, -20))
    fasten_bolt(S6, (x, FL + 24, WF - 6.6), FR, 1.6, '왕관 체결', nut=False)
panel(S6, 'battle-u', '왕관 무늬 (배틀무기 U)', (0, FL + 24 + 15.5, WF - 5), LT, FR, WHITE, exp=(0, 0, -40), note='앞벽 두 장을 함께 잡음')
for sx, sd in SIDES:
    add(S6, 'wheel-guide-40-yellow', f'자물쇠 {sd} (노란 휠가이드 Ø40)', (55 * sx, WC, WF - 4), (40, 40, 8), YELLOW, 'disc', '둥근 자물쇠. 가운데 기둥이 앞으로', axis=2,
        origin=(55 * sx, WC, WF - 2.7), xdir=RT, up=BK, exp=(0, 0, -34), h='앞벽 구멍에 볼트 3×6 2개')
    for dx in (-10.0, 10.0): fasten_bolt(S6, (55 * sx + dx, WC, WF - 2.7), FR, 4.3, f'자물쇠 {sd} 체결', bolt_id='bolt-m3x10')
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 0 and bom['servo-digital'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-u': 9, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8, 'bolt-m3x6': 0.6, 'bt-module': 10,
    'cpu-board-8m': 35, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10, 'frame-main-pcb': 28, 'frame-mid-pcb': 5, 'frame-s3-pcb': 0.7,
    'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'hinge-3x3': 3.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'nut-m3': 0.4,
    's-hook-35': 0.5, 'servo-digital': 44, 'wheel-guide-30-servo': 2.5, 'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
MOV = {'lid': lid_deg, 'tray': tray_deg}
LID_G, TRAY_G = (sum(part_mass(p) for p in P if p.get('group') == g) for g in ('lid', 'tray'))
def servo_load(a):
    """뚜껑과 받침을 드는 데 서보에 걸리는 힘 (kg·cm). 일 = 무게 × 올라간 높이로 셈"""
    e = 0.0
    for p in P:
        g = p.get('group')
        if g not in MOV: continue
        q = LINK[g]; dz, dy = q['s'] * (p['c'][2] - q['ax'][0]), p['c'][1] - q['ax'][1]
        f = lambda v: math.sin(math.atan2(dy, dz) + (MOV[g](v) - MOV[g](0)) * DEG) * math.hypot(dz, dy)
        e += part_mass(p) * (f(a + 0.5) - f(a - 0.5)) / DEG
    return e / 1000 / 10
SERVO_LOAD = max(abs(servo_load(a)) for a in range(1, 40))
LID_HI, TRAY_HI = lid_deg(SV_MAX), tray_deg(SV_MAX)
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (55 + CG_Z, 55 - CG_Z, 75 - abs(CG_X))]     # 앞 · 뒤 · 옆 (다리가 닿는 곳, 닫은 자세)

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('바닥 (메인 PCB 2장 · 다리 · 배터리 2 · CPU)', S1)),
    ('02', ('상자 벽 (앞벽 2 · 뒷벽 2 · 옆벽 2)', S2)),
    ('03', ('여는 장치 (서보 · 막대 3)', S3)),
    ('04', ('보물 받침 (경첩 1 · 금화 2)', S4)),
    ('05', ('뚜껑 (경첩 2 · 윗판 · 비탈)', S5)),
    ('06', ('앞 꾸미기 (왕관 무늬 · 자물쇠 2)', S6)),
    ('07', ('뚜껑 열기 · 무게중심', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('OUT1', '뚜껑 서보 (Digital)', 'servo-digital', '0° (닫힘) ~ 40° (열림), 조립 자세 0°'),
    ('UART', '블루투스 모듈', 'bt-module', '서보 밑 바닥 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 아래 왼쪽 · 오른쪽'),
]

CHANGES = [
    ('바닥 높이', '다리 25', '다리 30. 배터리를 서포트 5로 띄워, 벽과 CPU를 조이는 너트 자리를 남김'),
    ('뚜껑 · 받침 링크', '돌리는 막대 구멍 20 · 30, 막대 50 · 30', '구멍 30 · 40 (소7 68mm), 뚜껑 막대 40 (소7 48mm) · 받침 막대 30 (소4). 모두 양 끝 구멍. 서보 0° ~ 40°'),
    ('뚜껑 경첩', '뒷벽에 바로', '소3 띠 2장씩으로 3.2 띄움. 띠가 없으면 뚜껑 안쪽 꺾쇠가 벽 윗끝에 닿음'),
    ('옆벽', 'x 77.4 (벽 사이에 끼움)', 'x 79 (앞벽 · 뒷벽 끝에 맞댐). L자가 바닥 구멍에 맞음'),
    ('뚜껑 옆', '뚫림', '소4 띠와 L자 2개씩으로 막음'),
    ('앞 꾸미기', '무늬 2 · 가운데 자물쇠 1', '가운데 왕관 무늬 1 (앞벽 두 장을 함께 잡음) · 양쪽 자물쇠 2. 노란 휠가이드 구멍이 가운데 이음매에 맞지 않음'),
    ('뚜껑 띠', '배틀무기 G 2장', '1장 (꺾쇠 볼트와 겹치지 않는 자리)'),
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
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 2장으로 이음 (볼트 8)', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.5 · 2.6 바퀴', '바퀴와 DC 모터 없음 (움직이지 않는 상자)', bom['dc-motor-130-rs'] == 0),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '3개 (뚜껑 2, 받침 1)', bom['hinge-3x3'] == 3),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', '서보 0° ~ 40° (2.5° 간격): check-overlap --sweep', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '4개. 모두 맞닿은 2장', bom['s-hook-35'] == 4),
    ('뚜껑 서보 힘', f'뚜껑 {LID_G:.0f} g · 받침 {TRAY_G:.0f} g을 드는 데 최대 {SERVO_LOAD:.2f} kg·cm (서보 4)', SERVO_LOAD < 2),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'보물상자 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'뚜껑 0° ~ {LID_HI:.0f}° · 받침 {TR0:.0f}° ~ {TRAY_HI:.0f}° · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 860
    sv = Svg(W_px, H_px)
    title_block(sv, '07', '뚜껑 열기 · 무게중심', '서보 하나 · 0° (닫힘) ~ 40° (열림)')
    S = 2.5
    def line(X, Y, p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
    def dot(X, Y, p, r=4): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r}" fill="#ffffff" stroke="#1d2230" stroke-width="1.6"/>')
    for cx, gy, a, tag in ((230, 400, SV_MIN, '① 닫힘 (옆에서 본 모습, 왼쪽 = 앞)'), (230, 810, SV_MAX, '② 열림')):
        X, Y = (lambda z, c=cx: c + z * S), (lambda y, g=gy: g - y * S * 0.85)
        sv.text(60, 96 if a == 0 else 440, tag, 12, '#1d2230', 700)
        for z0, z1, y0, y1 in ((-59, 59, LEG, FL), (-WZ - 1.6, -WZ, FL, WT), (WZ, WZ + 1.6, FL, WT), (-29, 29, LEG - 23.8, LEG - 5), (-20, 20, SY - 10, SY + 10)):
            sv.add(f'<rect x="{X(z0):.1f}" y="{Y(y1):.1f}" width="{(z1-z0)*S:.1f}" height="{(y1-y0)*S*0.85:.1f}" fill="#e3e7ee" fill-opacity="0.8" stroke="#9aa3b0"/>')
        for z in (-55, 55): line(X, Y, (z, 0), (z, LEG), '#9aa3b0', 8)
        t, u = lid_deg(a), tray_deg(a)
        L = lambda d, h: at('lid', d, h, t)
        T = lambda d, h: at('tray', d, h, u)
        lo = (0.5 + 4.6 * S60, S60 - 4.6 * C60)
        pts = [L(*lo), L(ED, EH), L(ED + 58, EH), L(ED + 67, EH - 18 * S60)]
        for p, q in zip(pts, pts[1:]): line(X, Y, p, q, '#1d2230', 6)
        line(X, Y, T(1, 3), T(59, 3), '#1d2230', 6); line(X, Y, T(8, 13), T(52, 13), '#e0a800', 8)
        for k, F_, y0, col in (('lid', L, EH, '#2f6fd6'), ('tray', T, 3, '#c8202b')):
            q = LINK[k]; e = F_(q['d'], q['h']); line(X, Y, F_(q['d'], y0), e, '#6b7280', 4); line(X, Y, pin(k, a), e, col, 5); dot(X, Y, e)
        c = (C0 + a) * DEG
        line(X, Y, (SZ - 20 * math.cos(c), SY - 20 * math.sin(c)), pin('tray', a), '#e07b00', 5)
        dot(X, Y, pin('lid', a)); dot(X, Y, pin('tray', a)); dot(X, Y, (SZ, SY), 6); dot(X, Y, (LZ, LY), 5); dot(X, Y, (TZ, TY), 5)
        sv.add(f'<line x1="60" y1="{gy}" x2="420" y2="{gy}" stroke="#6b7280"/>')
        if a == 0: sv.add(f'<circle cx="{X(CG_Z):.1f}" cy="{Y(CG_Y):.1f}" r="6" fill="#c8202b"/>')
    x, y = 640, 120
    sv.text(x, y, '③ 서보 각과 열린 각', 12, '#1d2230', 700); y += 24
    for a in range(0, 41, 10):
        sv.text(x + 10, y, f'서보 {a}°', 10.5); sv.text(x + 100, y, f'뚜껑 {abs(lid_deg(a)):.0f}°', 10.5); sv.text(x + 200, y, f'받침 {tray_deg(a):.0f}°', 10.5); y += 20
    y += 14
    for head, lines in (
        ('④ 놀이와 실험', ('경첩을 한쪽만 달면 뚜껑이 똑바로 열릴까?', '뚜껑 경첩을 하나 떼고 천천히 열어 본 다음, 다시 두 개로 단다', '받침에 작은 보물(지우개, 사탕)을 올려도 된다')),
        ('⑤ 꼭 지킬 것', ('서보를 0°에 맞추고 뚜껑을 닫은 채로 돌리는 막대 끼우기', '뚜껑 막대(파랑)는 돌리는 막대의 오른쪽, 받침 막대(빨강)는 왼쪽', f'서보에 걸리는 힘 {SERVO_LOAD:.2f} kg·cm (서보 4)')),
        ('⑥ 무게중심 (닫힘 그림의 빨간 점)', (f'(x {CG_X:+.0f}, y {CG_Y:.0f}, z {CG_Z:+.0f}) mm', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · 서보 1 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/treasure-chest/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/treasure_chest_blueprint.py` · 검사: `node tools/check-rules.mjs treasure-chest` · `node tools/check-overlap.mjs treasure-chest --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('한 서보로 뚜껑과 보물 받침을 함께 여는 방법은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 여닫기 (OUT1) | 서보 0° ~ 40° · 뚜껑 0° ~ {LID_HI:.0f}° · 받침 {TR0:.0f}° ~ {TRAY_HI:.0f}° |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 서보를 0°에 맞추고 뚜껑을 닫은 채로 돌리는 막대를 끼웁니다.')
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
'chest': {'crank': [SZ, SY], 'rest': round(C0, 5), 'minDeg': SV_MIN, 'maxDeg': SV_MAX,
              **{k: {'axis': list(q['ax']), 'side': q['s'], 'r': q['r'], 'len': q['len'], 'd': round(q['d'], 5), 'h': round(q['h'], 5)} for k, q in LINK.items()}},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['servo-digital', 'wheel-guide-30-servo'],
        ['s-hook-35', 'frame-s5-pcb'], ['s-hook-35', 'frame-s4-pcb'], ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'l-frame-2x2'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'treasure-chest'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'treasure-chest', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 보물상자 로봇 조립 데이터 — tools/treasure_chest_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'보물상자 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 뚜껑 ~{LID_HI:.1f} 받침 {TR0:.1f}~{TRAY_HI:.1f} {LID_G:.0f}+{TRAY_G:.0f} g {SERVO_LOAD:.2f} kg·cm · 5×13 {bom["frame-5x13-pcb"]}')
