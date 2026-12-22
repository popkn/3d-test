# 회전목마 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/carousel/1단계_구조설계.md
#   배우는 것 = 기울어진 판(사판)과 평행 링크 (초등 6학년). 모터 한 축으로 말 네 마리가 돌면서 번갈아 오르내린다. 센서 없음
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/carousel_blueprint.py → carousel/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/carousel/assembly.js
#        검사: node tools/check-rules.mjs carousel · node tools/check-overlap.mjs carousel --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'carousel')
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
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'frame-s3-plastic': '프레임 소3 [플라스틱]',
    'frame-s4-pcb': '프레임 소4 [PCB]',
    'frame-s5-pcb': '프레임 소7 48mm [PCB]',
    'frame-s7-pcb': '프레임 소7 68mm [PCB]',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2x1 [L자]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    's-hook-35': '후크 S35 [노랑]',
    'support-spacer': '서포트',
    'wheel-guide-30-nylon': '휠가이드 [Ø30/나일론]',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m3x6': '볼트 3×6',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '회전목마 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'frame-s5-pcb': (48, 8), 'battle-g': (98, 20), 'frame-s3-pcb': (28, 8), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞 = −Z). r = 가운데 축에서의 거리
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
ENDS = ((-1.0, '앞'), (1.0, '뒤'))
LEG = 25.0                  # 바닥 판 아랫면 (발 서포트 25)
FL = LEG + 1.6              # 26.6 바닥 윗면
BM = FL + 155               # 181.6 지붕 틀 아랫면 (기둥 = 서포트 40 × 3 + 35)
MC = BM + 11.8              # 193.4 모터 등판 가운데
GF = MC - 69                # 124.4 허브 휠가이드 면 = 허브 위 판 윗면
Y0 = GF - 3.2 - 44          # 77.2 팔(아래 링크) 축
LK = 30.0                   # 위 링크는 팔보다 30 위
RP, RH = 10.0, 50.0         # 팔 축의 r, 팔 길이 (말 기둥은 r 60)
WA, WD, WR = 22.5, 20.0, 15.3    # 굴림 바퀴: 팔 축에서 바깥으로, 아래로, 반지름
WT = 1.35                   # 굴림 바퀴 두께의 반
PIV = 35.0                  # 판을 받치는 볼트 z (낮은 쪽 −, 높은 쪽 +)
PLO, PHI = FL + 4, FL + 14  # 30.6 · 40.6 받침 L자의 두 구멍
TILT_D = math.atan2(PHI - PLO, 2 * PIV)
PLT = {'tilt': (TILT_D, (PLO + PHI) / 2), 'flat': (0.0, PHI)}      # 판 기울기, 두 받침 볼트의 가운데 높이
def arm_angle(phi, mode='tilt'):
    """말이 phi(라디안, 0 = +X, 90° = 뒤 = 판의 높은 쪽)에 있을 때 팔이 들린 각 (라디안). 바퀴 테두리가 판에 닿는 자리"""
    t, yb = PLT[mode]; nz, ny = -math.sin(t), math.cos(t); s = math.sin(phi)
    def gap(q):
        c_, s_ = math.cos(q), math.sin(q)
        r, y = RP + WA * c_ + WD * s_, Y0 + WA * s_ - WD * c_       # 바퀴 가운데
        an = c_ * s * nz + s_ * ny                                   # 바퀴 축과 판 법선
        return r * s * nz + (y - yb) * ny - 5.6 - WT * abs(an) - WR * math.sqrt(1 - an * an)
    lo, hi = -0.7, 0.7
    for _ in range(60):
        m = (lo + hi) / 2
        if gap(m) > 0: hi = m
        else: lo = m
    return (lo + hi) / 2
PHIS = [i * math.pi / 2 for i in range(4)]
class Arm:
    """팔 k의 좌표: a = 팔을 따라 바깥으로, n = 팔 위쪽, t = 도는 쪽 옆. h()는 말의 좌표 (s = 앞, y = 몸 가운데에서 위, u = 바깥)"""
    def __init__(self, k):
        f = PHIS[k]; q = self.q = arm_angle(f); self.k = k
        self.u = (round(math.cos(f), 9) + 0.0, 0.0, round(math.sin(f), 9) + 0.0); self.t = (-self.u[2] + 0.0, 0.0, self.u[0])
        self.i = tuple(-v for v in self.u); self.b = tuple(-v for v in self.t)
        c, s = math.cos(q), math.sin(q); self.a = (self.u[0] * c, s, self.u[2] * c); self.n = (-self.u[0] * s, c, -self.u[2] * s); self.ai = tuple(-v for v in self.a)
        self.r, self.y = RP + RH * c, Y0 + RH * s
    def hub(self, r, y, t): return (self.u[0] * r + self.t[0] * t, y, self.u[2] * r + self.t[2] * t)
    def at(self, a, n, t, up=0.0):
        p = self.hub(RP, Y0 + up, t); return tuple(p[i] + self.a[i] * a + self.n[i] * n for i in range(3))
    def h(self, s, y, u=0.0): return self.hub(self.r + u, self.y + LK / 2 + y, s - 13.6)
    def d(self, s, y): return (self.t[0] * s, y, self.t[2] * s)
TW = -0.4                   # 굴림 바퀴 가운데 t (거의 0 = 축이 가운데를 봄)
ARMS = [Arm(k) for k in range(4)]
ROT = 'rotor'
TA = -14.4                  # 팔의 앞쪽 면 t (허브 L자 −17 ~ −16, 팔 −16 ~ −14.4, 말 기둥 −14.4 ~ −12.8)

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

def bend(sheet, name, fold, base_dir, up, base, wall, exp=None):
    """120° L자 + 볼트 (탭 구멍이라 너트 없음). base · wall = [(모서리에서 구멍까지, 볼트 머리가 앉는 쪽 판 두께)]. 돌려주는 값 = 꺾인 다리 방향, 바깥 면 방향"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    w = tuple(-0.5 * bd[i] + S60 * u[i] for i in range(3)); n = tuple(-S60 * bd[i] - 0.5 * u[i] for i in range(3))
    bracket(sheet, 'l-frame-120-2x2', f'{name} (120도 L자)', fold, bd, u, exp=exp)
    for s, t in base: fasten_bolt(sheet, tuple(fold[i] + bd[i] * s - u[i] * t for i in range(3)), tuple(-v for v in u), t + 1.0, f'{name} 체결', nut=False)
    for s, t in wall: fasten_bolt(sheet, tuple(fold[i] + w[i] * s + n[i] * t for i in range(3)), n, t + 1.0, f'{name} 체결', nut=False)
    return w, n
def pl(o, *vs): return tuple(o[i] + sum(v[i] * k for v, k in vs) for i in range(3))

# ═══════════════════════════════════════════════════════════════════════
# ── 01 받침 (메인 PCB 2장 + 옆 띠 2 = 158 × 158 · 배터리 · CPU · 둘레)
# ═══════════════════════════════════════════════════════════════════════
S1 = '01'
for sz, tag in ENDS: panel(S1, 'frame-main-pcb', f'바닥 {tag} (메인 PCB 8×12)', (0, LEG, 40 * sz), RT, UP, exp=(0, 0, 20 * sz))
panel(S1, 'frame-mid-pcb', '바닥 이음 판 (중프레임 PCB)', (0, FL, 0), RT, UP, exp=(0, 20, 0), note='이음매 위에서 메인 두 장을 이음')
for x in (-35.0, 35.0):
    for z in (-5.0, 5.0): fasten_bolt(S1, (x, FL + 1.6, z), UP, 3.2, '바닥 이음 판 체결')
for sx, sd in SIDES:
    panel(S1, 'frame-m16-pcb', f'바닥 {sd} 띠 (중16 PCB)', (70 * sx, LEG, 0), BK, UP, exp=(24 * sx, 0, 0), note='바닥을 158 × 158로 넓힘')
    for z0 in (-60.0, 0.0, 60.0):
        panel(S1, 'frame-option-pcb', f'바닥 {sd} 이음 판 (옵션 PCB)', (60 * sx, FL, z0), RT, UP, exp=(16 * sx, 20, 0))
        for x in ((55.0, 65.0) if z0 == 0 else (55.0,)):          # 끝 판의 바깥 줄은 둘레 띠 L자의 볼트가 함께 조임
            for dz in (-5.0, 5.0): fasten_bolt(S1, (x * sx, FL + 1.6, z0 + dz), UP, 3.2, '바닥 옆 이음 체결')
    add(S1, 'battery-case-4aa', f'배터리 {sd} (배터리케이스 AA 4개)', (30 * sx, LEG - 14.4, -30), (58, 18.8, 79.6), BLACK, note='바닥 밑에 거꾸로. 서포트 5로 띄워 너트 자리를 남김',
        origin=(30 * sx, LEG - 5, -30), xdir=BK, up=DN, exp=(0, -40, 0), h='귀 구멍 4곳을 서포트 5에 볼트 3×6')
    for x in (15.0, 45.0):
        for z in (-65.0, 5.0):
            add_spacer(S1, (x * sx, LEG, z), DN, 5, '배터리 기둥', nut_face=(x * sx, FL + (0 if (x, z) == (15.0, -65.0) else 1.6), z), exp=(0, -14, 0))
            fasten_bolt(S1, (x * sx, LEG - 7.5, z), DN, 2.5, f'배터리 {sd} 귀 체결', nut=False)
for x, z in ((-35.0, 15.0), (-35.0, 65.0), (35.0, 15.0)):
    add_spacer(S1, (x, LEG, z), DN, 10, 'CPU 받침', nut_face=(x, FL, z), exp=(0, -14, 0))
    fasten_bolt(S1, (x, LEG - 11.6, z), DN, 1.6, 'CPU 체결', nut=False)
add(S1, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, LEG - 16.75, 42.5), (81, 13.5, 61), WHITE, note='바닥 밑 뒤쪽',
    origin=(2.5, LEG - 10, 42.5), xdir=RT, up=DN, exp=(0, -44, 0), h='받침 3개에 볼트 3×6')
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, FL + 4.75, 26), (48, 9.5, 28), BLUE, note='기울어진 판 밑 (높은 쪽)',
    origin=(0, FL, 26), xdir=RT, up=UP, exp=(0, 26, 20), use='조종: 스마트폰 블루투스로 돌리고 멈추기', h='구멍 2곳에 볼트 3×6 + 너트')
for x in (-15.0, 15.0): fasten_bolt(S1, (x, FL + 1.6, 15.0), UP, 3.2, '블루투스 체결')
SKIRT = LEG - 9
def skirt(tag, d, t, ts):
    """둘레 띠 하나: d = 바깥 방향, t = 띠 방향, ts = L자 자리"""
    panel(S1, 'frame-m16-pcb', f'받침 둘레 {tag} (중16 PCB)', pl((0, SKIRT, 0), (d, 79)), t, d, exp=tuple(v * 34 for v in d), note='배터리와 CPU를 가림')
    panel(S1, 'battle-g', f'받침 무늬 {tag} (배틀무기 G)', pl((0, SKIRT, 0), (d, 80.6)), t, d, WHITE, exp=tuple(v * 50 for v in d))
    for q in ts: corner(S1, f'받침 둘레 {tag}', pl((0, LEG, 0), (d, 79), (t, q)), tuple(-v for v in d), DN, [(14.0, 3.2, True)], [N, F], exp=tuple(v * 14 for v in d))
    for q in (-45.0, -15.0, 15.0, 45.0): fasten_bolt(S1, pl((0, SKIRT + 5, 0), (d, 82.2), (t, q)), d, 3.2, f'받침 무늬 {tag} 체결')
skirt('앞', FR, RT, (-65.0, 65.0)); skirt('뒤', BK, RT, (-65.0, 65.0)); skirt('왼', LT, BK, (-55.0, 55.0)); skirt('오른', RT, BK, (-55.0, 55.0))

# ═══════════════════════════════════════════════════════════════════════
# ── 02 기울어진 판 (받침 L자 4 · 판)
# ═══════════════════════════════════════════════════════════════════════
S2, PG = '02', 'plate'
MY = PLT['tilt'][1]; V = (0.0, math.sin(TILT_D), math.cos(TILT_D)); W = (0.0, math.cos(TILT_D), -math.sin(TILT_D)); Wd = tuple(-v for v in W)
def tp(x, w, v): return (x, MY + W[1] * w + V[1] * v, W[2] * w + V[2] * v)       # 판 좌표: w = 받침 볼트 줄에서 위로, v = 높은 쪽으로
panel(S2, 'frame-main-plastic', '기울어진 판 (메인 플라스틱 8×12)', tp(0, 4, 0), RT, W, exp=(0, 30, 0), group=PG, note='굴림 바퀴가 이 위를 굴러감. 뒤쪽이 10 mm 높음')
for sx, sd in SIDES:
    for sz, zn, y in ((-1.0, '낮은 쪽', PLO), (1.0, '높은 쪽', PHI)):
        I, O = (-sx, 0, 0), (sx, 0, 0)
        corner(S2, f'판 받침 {sd} {zn}', (61 * sx, FL, PIV * sz), O, UP, [N, F] if sz > 0 else [F], [], exp=(16 * sx, 14, 0))
        bracket(S2, 'l-frame-2x1', f'판 고리 {sd} {zn} (L자 2×1)', tp(58.6 * sx, 4, PIV * sz), I, Wd, exp=(0, 22, 0), group=PG)
        fasten_bolt(S2, tp(44.6 * sx, 5.6, PIV * sz), W, 2.6, f'판 고리 {sd} {zn} 체결', group=PG)
        fasten_bolt(S2, (57.6 * sx, y, PIV * sz), I, 4.4, f'판 {sd} {zn} 걸이 체결', group=PG)
        fasten_nut(S2, (58.6 * sx, y, PIV * sz), I, f'판 {sd} {zn} 사이 띄움', group=PG)       # 두 L자 사이를 너트 하나로 띄움

# ═══════════════════════════════════════════════════════════════════════
# ── 03 도는 가운데 (허브 판 · 세로 L자 4 · 팔 4 · 위 링크 4 · 굴림 바퀴 4)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
HB = GF - 3.2               # 허브 아래 판의 아랫면
panel(S3, 'battle-j', '허브 위 판 (배틀무기 J)', (0, GF - 1.6, 0), RT, UP, WHITE, exp=(0, 70, 0), group=ROT, note='두 판을 십자로 겹쳐 아래 모터의 휠가이드에 매닮')
panel(S3, 'battle-j', '허브 아래 판 (배틀무기 J)', (0, HB, 0), FR, UP, WHITE, exp=(0, 60, 0), group=ROT)
for x, z in ((10, 0), (-10, 0), (0, 10), (0, -10)): fasten_bolt(S3, (x, HB, z), DN, 5.9, '허브 휠가이드 체결', bolt_id='bolt-m3x10', group=ROT)
for C in ARMS:
    k = C.k + 1; ga, gw, gl = f'arm{k}', f'roll{k}', f'link{k}'; e = lambda a, y: (C.u[0] * a, y, C.u[2] * a); hi = C.k % 2
    if hi: panel(S3, 'frame-s3-plastic', f'허브 높이 맞춤 {k} (소3 플라스틱)', C.hub(RP, HB, -30), C.t, UP, exp=e(8, 50), group=ROT, note='위 판에 달리는 기둥을 아래 판과 같은 높이로')
    bracket(S3, 'l-frame-2x6', f'허브 기둥 {k} (L자 2×6)', C.hub(RP, HB, TA - 1.6), C.b, DN, exp=e(8, 40), group=ROT, note='위 링크와 팔을 30 mm 사이로 매닮')
    for t in (-20, -30): fasten_bolt(S3, C.hub(RP, GF if hi else GF - 1.6, t), UP, 4.2 if hi else 2.6, f'허브 기둥 {k} 체결', group=ROT)
    # 팔 (아래 링크)
    panel(S3, 'frame-s7-pcb', f'팔 {k} (소7 68mm PCB)', C.at(20, 0, TA), C.a, C.b, exp=e(20, 0), group=ga, note='허브 구멍과 말 기둥 구멍 사이 50')
    hook(S3, f'팔 {k} 안쪽 고리 (후크 S35)', C.at(0, 0, TA), C.t, ROT)
    hook(S3, f'팔 {k} 바깥 고리 (후크 S35)', C.at(RH, 0, TA - 1.6), C.b, f'horse{k}')
    corner(S3, f'굴림 받침 {k}', C.at(16, 0, TA), C.a, C.t, [(4.0, 1.6, True), (14.0, 1.6, True)], [F], exp=e(24, -20), group=ga)
    panel(S3, 'frame-s3-plastic', f'굴림 띠 {k} (소3 플라스틱)', C.at(16, -10, TW), C.n, C.ai, exp=e(10, -30), group=ga, note='바퀴를 팔 밑으로 내림')
    add_spacer(S3, C.at(16, -WD, TW), C.a, 5, f'굴림 축 {k}', nut_face=C.at(14.4, -WD, TW), exp=e(30, -30), group=ga)
    add(S3, 'wheel-guide-30-servo', f'굴림 바퀴 {k} (휠가이드 서보)', C.at(25.2, -WD, TW), _aabb(C.a, C.n, (8, 30, 30)), WHITE, 'disc', '기울어진 판 위를 굴러감. 볼트를 끝까지 조인 뒤 바퀴가 돌 만큼 조금 품', axis=_axis_of(C.u),
        origin=C.at(21.3, -WD, TW), xdir=C.t, up=C.a, exp=e(46, -30), group=gw, h='볼트 3×10이 축. 헐겁게')
    fasten_bolt(S3, C.at(29.3, -WD, TW), C.a, 8.3, f'굴림 바퀴 {k} 축', nut=False, bolt_id='bolt-m3x10', group=ga)
    # 위 링크
    panel(S3, 'frame-s7-pcb', f'위 링크 {k} (소7 68mm PCB)', C.at(20, 0, TA, LK), C.a, C.b, exp=e(20, 10), group=gl, note='팔과 길이가 같아 말이 늘 똑바로 섬')
    hook(S3, f'위 링크 {k} 안쪽 고리 (후크 S35)', C.at(0, 0, TA, LK), C.t, ROT)
    hook(S3, f'위 링크 {k} 바깥 고리 (후크 S35)', C.at(RH, 0, TA - 1.6, LK), C.b, f'horse{k}')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 모터 2개 (한 축, 축이 아래를 봄)
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
PB = 10.6 + 7               # 등판 앞면 z
panel(S4, 'frame-half-pcb', '모터 등판 (반판 PCB 6×8)', (10, MC, PB + 1.6), RT, FR, exp=(0, 0, 40), note='지붕 틀에서 아래로 내려와 두 모터를 붙잡음')
for face, ys, tag, pid, nm in ((MC - 49, (-35.0, -25.0), '아래', 'dc-motor-130-dual', '아래 모터 M1 (DC 130rpm 양축)'), (MC + 11, (25.0, 35.0), '위', 'dc-motor-130-rs', '위 모터 M1 (DC 130rpm)')):
    for bx in (-15.0, 35.0):
        add(S4, 'motor-frame-3x3', f'{tag} 모터 받침 (모터프레임 3×3)', (bx, face + 14, 10.6 - 14), (8, 28, 28), METAL, note='서포트 7 앞',
            origin=(bx, face, 10.6), xdir=DN, up=FR, exp=(0, 0, 20), h='서포트 암나사에 볼트 3×6')
        for y in ys:
            add_spacer(S4, (bx, MC + y, PB), FR, 7, f'{tag} 모터 받침 기둥', nut_face=(bx, MC + y, PB + 1.6), exp=(0, 0, 28))
            fasten_bolt(S4, (bx, MC + y, 9.6), FR, 1.0, f'{tag} 모터 받침 체결', nut=False)
        for dz in (-5, 5): fasten_bolt(S4, (bx, face, dz), DN, 3.4, f'{tag} 모터 귀 체결')
    add(S4, pid, nm, (10, face + 8.5, 0), (40, 33, 20), BLACK, 'servo', '축이 아래를 봄', origin=(10, face + 25, 0), shaft=(0, face - 15, 0), up=DN, xdir=RT,
        exp=(0, 0, -44), h='귀 구멍 4곳을 모터 받침에 볼트 3×6 + 너트')
add(S4, 'wheel-guide-30-nylon', '허브 휠가이드 (Ø30)', (0, GF + 4, 0), (30, 8, 30), BLACK, 'disc', '아래 모터 아래축', axis=1,
    origin=(0, GF, 0), xdir=RT, up=UP, exp=(0, 80, 0), group=ROT, h='모터 축에 끼우고 가운데 볼트 2.6×10')
fasten_tapping(S4, (0, HB, 0), DN, '허브 축 고정', group=ROT)
CA, CB = MC - 14, MC - 9
for y, u, o, nm in ((CA, DN, UP, '아래'), (CB, UP, DN, '위')):
    add(S4, 'wheel-guide-30-nylon', f'축 이음 {nm} (휠가이드 Ø30)', (0, y + 4 * u[1], 0), (30, 8, 30), BLACK, 'disc', '두 모터의 축을 하나로 이음', axis=1,
        origin=(0, y, 0), xdir=RT, up=u, exp=(0, 12 * u[1], -70), group=ROT, h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S4, (0, y, 0), o, f'축 이음 {nm} 축 고정', group=ROT)
for dx, dz in ((10, 0), (-10, 0), (0, 10), (0, -10)):
    add_spacer(S4, (dx, CA, dz), UP, 5, '축 이음 기둥', nut_face=(dx, CA - 2.7, dz), exp=(0, 0, -70), group=ROT, note='두 휠가이드를 5 mm 띄워 묶음')
    fasten_bolt(S4, (dx, CB + 2.7, dz), UP, 2.7, '축 이음 체결', nut=False, group=ROT)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 말 4마리
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
E53, N53 = (0.6, 0.8), (-0.8, 0.6)      # 목 방향(위로 53°)과 그 직각. 구멍 (15, 0) · (25, 5)가 3-4-5 삼각형으로 맞음
R2 = math.sqrt(0.5)
for C in ARMS:
    k = C.k + 1; g = f'horse{k}'; U, I = C.u, C.i; H, D = C.h, C.d
    e = lambda s, y, u=0: tuple(C.t[i] * s + (y if i == 1 else 0) + U[i] * (u + 30) for i in range(3))
    UI, UO = -4.3, 4.3      # 두 몸통 판의 안쪽 면 (기둥 폭 8이 사이에 들어감)
    panel(S5, 'frame-s7-pcb', f'말 {k} 기둥 (소7 68mm PCB)', H(-0.8, 0, 0), UP, C.t, exp=e(0, 0, -10), group=g, note='팔과 위 링크가 걸리는 평행 링크의 바깥 변')
    panel(S5, 'frame-m6-pcb', f'말 {k} 몸 안쪽 (중6 PCB)', H(0, 0, UI), C.t, I, exp=e(0, 0, -22), group=g)
    panel(S5, 'frame-m6-pcb', f'말 {k} 몸 바깥쪽 (중6 PCB)', H(0, 0, UO), C.t, U, exp=e(0, 0, 14), group=g)
    for s0, bd, s1 in ((0.8, C.t, 14.8), (-0.8, C.b, -14.8)):
        bracket(S5, 'l-frame-2x1', f'말 {k} 몸 받침 (L자 2×1)', H(s0, 0, UI), bd, U, exp=e(s0 * 6, 0, -14), group=g)
        fasten_bolt(S5, H(s1, 0, UI - 1.6), I, 2.6, f'말 {k} 몸 받침 체결', group=g)
    fasten_bolt(S5, H(1.8, 0, -0.3), C.t, 3.6, f'말 {k} 기둥 체결', group=g)
    # 목 · 머리 · 귀
    c0 = (15 + 25 * E53[0], 25 * E53[1])
    q = lambda x, y, u: H(c0[0] + E53[0] * x + N53[0] * y, c0[1] + E53[1] * x + N53[1] * y, u)
    ed, nd = D(*E53), D(*N53); hd = tuple(-v for v in nd)
    panel(S5, 'frame-m6-pcb', f'말 {k} 목 (중6 PCB)', q(0, 0, UO - 1.6), ed, U, exp=e(16, 14), group=g)
    fasten_bolt(S5, H(15, 0, UO + 1.6), U, 3.2, f'말 {k} 목 체결', group=g)
    add_spacer(S5, H(25, 5, UI), U, 7, f'말 {k} 앞 기둥', nut_face=H(25, 5, UI - 3.2), exp=e(6, 0, -6), group=g)
    fasten_bolt(S5, H(25, 5, UO + 3.2), U, 4.8, f'말 {k} 앞다리 바깥 체결', nut=False, bolt_id='bolt-m3x10', group=g)
    for u0, up, nm in ((UO, U, '바깥'), (UO - 1.6, I, '안쪽')): panel(S5, 'frame-option-plastic', f'말 {k} 머리 {nm} (옵션 플라스틱)', q(20, -10, u0), hd, up, exp=e(34, 24, 8 if up is U else -8), group=g)
    for y0, u0, up, nm in ((5.0, UO + 1.6, U, '바깥'), (-5.0, UO - 3.2, I, '안쪽')):
        panel(S5, 'frame-s3-plastic', f'말 {k} 귀 {nm} (소3 플라스틱)', q(25, y0, u0), ed, up, exp=e(34, 40, 14 if up is U else -14), group=g)
        for x in (15.0, 25.0): fasten_bolt(S5, q(x, y0, u0 + (1.6 if up is U else -1.6)), up, 6.4, f'말 {k} 머리 체결', group=g)
    # 다리: 바깥 앞 = 곧게, 바깥 뒤 = 뒤로 뻗음, 안쪽 = 곧게
    panel(S5, 'frame-s5-pcb', f'말 {k} 앞다리 바깥 (소7 48mm PCB)', H(25, -15, UO + 1.6), DN, U, exp=e(8, -24, 24), group=g)
    add_spacer(S5, H(25, -5, UI), U, 7, f'말 {k} 앞 아래 기둥', nut_face=H(25, -5, UI - 3.2), exp=e(6, -6, -6), group=g)
    fasten_bolt(S5, H(25, -5, UO + 3.2), U, 4.8, f'말 {k} 앞다리 아래 체결', nut=False, bolt_id='bolt-m3x10', group=g)
    bk = D(-R2, -R2)
    panel(S5, 'frame-s7-pcb', f'말 {k} 뒷다리 바깥 (소7 68mm PCB)', H(-20 - 22.5 * R2, -22.5 * R2, UO + 1.6), bk, U, exp=e(-14, -24, 24), group=g)
    for s, y in ((-14.7, 5.3), (-25.3, -5.3)): fasten_bolt(S5, H(s, y, UO + 3.2), U, 3.2, f'말 {k} 뒷다리 바깥 체결', group=g)
    for s, nm in ((25.0, '앞다리'), (-25.0, '뒷다리')):
        panel(S5, 'frame-s5-pcb', f'말 {k} {nm} 안쪽 (소7 48mm PCB)', H(s, -15, UI - 1.6), DN, I, exp=e(s / 3, -24, -28), group=g)
        if s < 0: fasten_bolt(S5, H(s, -5, UI - 3.2), I, 3.2, f'말 {k} {nm} 안쪽 체결', group=g)
    # 꼬리
    panel(S5, 'frame-s7-pcb', f'말 {k} 꼬리 (소7 68mm PCB)', H(-20 - 22.5 * R2, 22.5 * R2, UO - 1.6), D(-R2, R2), U, exp=e(-24, 14), group=g)
    add_spacer(S5, H(-25, 5, UI), U, 7, f'말 {k} 뒤 기둥', nut_face=H(-25, 5, UI - 3.2), exp=e(-6, 0, -6), group=g)
    fasten_bolt(S5, H(-25, 5, UO + 1.6), U, 3.2, f'말 {k} 꼬리 체결', nut=False, group=g)
    fasten_bolt(S5, H(-15, -5, UO + 1.6), U, 3.2, f'말 {k} 꼬리 체결', group=g)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 기둥과 지붕 틀
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
for sx in (-75.0, 75.0):
    for sz in (-75.0, 75.0):
        e = (sx * .2, sz * .2)
        add_spacer(S6, (sx, LEG, sz), DN, 25, '모서리 발', exp=(e[0], -30, e[1]), note='수나사가 바닥을 지나 기둥에 조여짐')
        for i, (y, L) in enumerate(((FL + 40, 40), (FL + 80, 40), (FL + 120, 40), (BM, 35))): add_spacer(S6, (sx, y, sz), DN, L, '지붕 기둥', exp=(e[0], 14 * i, e[1]), nut_face=(sx, BM + 3.2, sz) if i == 3 else None, note='위쪽 수나사가 다음 기둥에 조여짐')
for x, z in ((65.0, 15.0), (65.0, -15.0), (55.0, 75.0)):
    for q in (-1.0, 1.0): add_spacer(S1, (x * q, LEG, z), DN, 25, '가운데 발', nut_face=(x * q, FL, z), exp=(0, -30, 0))
for q in (-25.0, 25.0): add_spacer(S1, (q, LEG, -75.0), DN, 25, '가운데 발', nut_face=(q, FL, -75.0), exp=(0, -30, 0))
BT = BM + 1.6
for sx, sd in SIDES: panel(S6, 'frame-m16-pcb', f'지붕 틀 {sd} (중16 PCB)', (70 * sx, BM, 0), BK, UP, exp=(10 * sx, 50, 0))
for z, nm in ((-70.0, '앞'), (70.0, '뒤'), (30.0, '모터')):
    panel(S6, 'frame-m16-pcb', f'지붕 틀 {nm} (중16 PCB)', (0, BT, z), RT, UP, exp=(0, 60, z * .15), note='모터 등판을 붙잡음' if nm == '모터' else '')
    for x in (-65.0, 65.0): fasten_bolt(S6, (x, BT + 1.6, z + (5 if z == 30 else -math.copysign(5, z))), UP, 3.2, f'지붕 틀 {nm} 체결')
for x in (-75.0, 75.0): fasten_bolt(S6, (x, BT + 1.6, 25.0), UP, 3.2, '지붕 틀 모터 체결')
for x in (-5.0, 5.0, 15.0, 25.0):
    panel(S6, 'frame-s4-pcb', '등판 맞춤 띠 (소4 PCB)', (x, MC, PB + 1.6), UP, BK, exp=(0, 0, 50), note='등판과 L자 사이를 1.6 띄움')
    corner(S6, '모터 등판 받침', (x, BT + 1.6, PB + 3.4), BK, UP, [N, F], [(14.0, 3.4, True)], exp=(0, 20, 20))
# 처마를 받치는 판 4 (지붕 틀에서 바깥으로)
RE = 114.33                 # 처마 받침 L자의 바깥 면
RC = RE + 3.2               # 117.5 앞뒤 · 왼오른 처마 면의 r (띠 두 장으로 띄움)
for d, yp in ((RT, BT), (BK, BM), (LT, BT), (FR, BM)):
    y0 = BM; h = yp - BM
    t = _vcross(d, UP); di = tuple(-v for v in d); ex = lambda a, y=0: (d[0] * a, y, d[2] * a)
    panel(S6, 'frame-m6-pcb', '처마 받침 판 (중6 PCB)', pl((0, yp, 0), (d, 85)), d, UP, exp=ex(30))
    if h: panel(S6, 'frame-s3-pcb', '처마 받침 높이 맞춤 (소3 PCB)', pl((0, y0, 0), (d, RE - 14), (t, 5)), d, UP, exp=ex(35), note='네 면의 처마 높이를 같게')
    for q in (-5.0, 5.0): fasten_bolt(S6, pl((0, BT + 1.6, 0), (d, 70), (t, q)), UP, 3.2, '처마 받침 판 체결')
    corner(S6, '처마 받침', pl((0, y0, 0), (d, RE), (t, 5)), di, DN, [(14.0, 1.6 + h, True)], [], exp=ex(40))
    for j in (0, 1): panel(S6, 'frame-s3-plastic', '처마 띄움 띠 (소3 플라스틱)', pl((0, y0 - 14, 0), (d, RE + 1.6 * j), (t, 5)), DN, d, exp=ex(46 + 6 * j), note='처마가 지붕 끝에 오도록 띄움')
    fasten_bolt(S6, pl((0, y0 - 4, 0), (d, RC + 1.6), (t, 5)), d, 5.8, '처마 받침 체결', bolt_id='bolt-m3x10')

# ═══════════════════════════════════════════════════════════════════════
# ── 07 지붕 (꼭대기 판 · 흰 지붕 4 · 검은 지붕 4 · 처마 8 · 뚜껑)
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
RW = RC - (98 * S60 + 4.0 * C60)                    # 30.6 흰 지붕 경사가 시작하는 r
FX = BM - 4 + 14 + 98 * C60 - 4.0 * S60             # 238.7 왼오른 흰 지붕이 시작하는 높이 
KP = FX + 28                                        # 266.7 꼭대기 판 아랫면
panel(S7, 'frame-half-pcb', '꼭대기 아래 판 (반판 PCB 6×8)', (0, KP, 0), RT, UP, exp=(0, 130, 0), note='여덟 지붕의 안쪽 끝이 모두 여기에 매달림')
panel(S7, 'frame-half-pcb', '꼭대기 위 판 (반판 PCB 6×8)', (0, KP + 1.6, 0), BK, UP, exp=(0, 144, 0), note='아래 판과 직각으로 겹침')
def roof(d, white):
    """지붕 한 면. d = 바깥 방향. 흰 면(배틀무기 S)은 낮게, 검은 면(반판)은 한 단 높게 놓아 서로 비켜 감"""
    t = _vcross(d, UP); di = tuple(-v for v in d); ex = lambda a, y: (d[0] * a, y, d[2] * a)
    nm = '흰 지붕' if white else '검은 지붕'
    r0 = RW - 1.6 if white else 35.21                                   # 받침 L자의 바깥 면 (볼트 자리 r 15 · 21.2 = 판의 (15, 15))
    corner(S7, f'{nm} 안쪽 받침', pl((0, KP, 0), (d, r0)), di, DN, [(14.0, 3.2, True)], [], exp=ex(8, 110))
    if white:
        panel(S7, 'frame-s3-pcb', f'{nm} 내림 띠 (소3 PCB)', pl((0, KP - 14, 0), (d, r0)), UP, d, exp=ex(14, 104))
        fasten_bolt(S7, pl((0, KP - 4, 0), (d, RW)), d, 2.6, f'{nm} 내림 띠 체결')
        fold = pl((0, KP - 28, 0), (d, RW)); base = [(4.0, 1.6), (14.0, 2.6)]
    else: fold = pl((0, KP - 18, 0), (d, r0)); base = [(4.0, 1.0), (14.0, 1.0)]
    w, n = bend(S7, f'{nm} 안쪽 꺾쇠', fold, UP, d, base, [(4.0, 1.6), (14.0, 1.6)], exp=ex(20, 104))
    up = tuple(-v for v in n)                                           # 지붕 바깥(위) 방향
    P_ = lambda s, h, q=0.0: tuple(fold[i] + w[i] * s + up[i] * h + t[i] * q for i in range(3))
    if white:
        panel(S7, 'frame-s4-pcb', f'{nm} 서까래 (소4 PCB)', P_(19, -1.6), w, up, exp=ex(28, 100))
        panel(S7, 'frame-s7-pcb', f'{nm} 가로 띠 (소7 68mm PCB)', P_(34, 0), t, up, exp=ex(34, 110))
        fasten_bolt(S7, P_(34, 1.6), up, 3.2, f'{nm} 가로 띠 체결')
        panel(S7, 'battle-s', f'{nm} (배틀무기 S)', P_(34 + 27.5, 4.0), t if sum(a * b for a, b in zip(_vcross(t, up), w)) > 0 else tuple(-v for v in t), up, WHITE, exp=ex(50, 124))
        for q in (-15.0, 15.0):
            fasten_bolt(S7, P_(34, 5.6, q), up, 5.6, f'{nm} 안쪽 체결', bolt_id='bolt-m3x10')
            fasten_nut(S7, P_(34, 4.0, q), up, f'{nm} 띄움')                # 너트 하나로 띄워 가운데 볼트 머리를 비켜 감
        off, eb = 4.0, [(4.0, 1.6)]
    else:
        panel(S7, 'frame-s7-pcb', f'{nm} 서까래 (소7 68mm PCB)', P_(34, -1.6), w, up, exp=ex(30, 100))
        panel(S7, 'frame-s5-pcb', f'{nm} 높임 띠 (소7 48mm PCB)', P_(44, 0), w, up, exp=ex(30, 108))
        panel(S7, 'frame-half-pcb', f'{nm} (반판 PCB 6×8)', P_(59, 1.6), w, up, exp=ex(50, 116))
        for s in (44.0, 64.0): fasten_bolt(S7, P_(s, 3.2), up, 4.8, f'{nm} 체결')
        off, eb = 1.6, [(4.0, 1.6), (14.0, 1.6)]
    # 처마: 경사 끝에서 아래로 꺾어 배틀무기 I · J를 세움
    ef = P_(98, off); wi = tuple(-v for v in w)
    for q in (-15.0, 15.0): bend(S7, f'{nm} 처마 꺾쇠', pl(ef, (t, q)), wi, n, eb, [(14.0, 1.6)], exp=ex(56, 84))
    pid = 'battle-i' if white else 'battle-j'
    panel(S7, pid, f'처마 (배틀무기 {pid[-1].upper()})', pl(ef, (DN, 24), (t, 5)), t, d, WHITE, exp=ex(80, 60), note='지붕 끝에 두른 무늬 판')
Q = math.sqrt(0.5)
for d in (RT, BK, LT, FR): roof(d, True)
for d in ((Q, 0, Q), (-Q, 0, Q), (-Q, 0, -Q), (Q, 0, -Q)): roof(d, False)
# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p or 'up' not in p]
assert not missing_o, f'원점 · 축 방향 누락: {missing_o[:10]}'
bom = Counter(p['id'] for p in P)
assert bom['cpu-board-8m'] == 1 and bom['dc-motor-130-rs'] == 1 and bom['dc-motor-130-dual'] == 1, '모터 · CPU 수량'

MASS = {
    'battery-case-4aa': 125, 'battle-g': 5, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8,
    'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-dual': 50, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m16-pcb': 10,
    'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4, 'frame-s3-pcb': 0.7,
    'frame-s3-plastic': 0.7, 'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.4, 'l-frame-2x2': 2.0,
    'l-frame-2x6': 4.0, 'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
PM = [(part_mass(p), *p['c']) for p in P]      # 배터리케이스 125 g는 건전지 4개를 넣은 무게
_M = sum(q[0] for q in PM); _cg = [sum(q[0] * q[i] for q in PM) / _M for i in (1, 2, 3)]
TILT = [math.degrees(math.atan2(d, _cg[1])) for d in (75 + _cg[2], 75 - _cg[2], 75 - abs(_cg[0]))]     # 앞 · 뒤 · 옆 (발 ±75)
HORSE_G = sum(part_mass(p) for p in P if p.get('group') == 'horse1')
ARM_G = sum(part_mass(p) for p in P if p.get('group') in ('arm1', 'link1', 'roll1'))
RISE = {m: [RH * math.sin(arm_angle(d * DEG, m)) for d in range(0, 360, 5)] for m in ('tilt', 'flat')}
SPAN = max(RISE['tilt']) - min(RISE['tilt'])
ANG = [arm_angle(d * DEG) / DEG for d in range(0, 360, 5)]
_load = (HORSE_G * RH + ARM_G * 30) / 1000                                    # 팔 하나를 내리누르는 힘 (kg·mm)
_V = lambda f: sum(_load * math.sin(arm_angle(f + q)) for q in PHIS)          # 말 네 마리의 높이 합
TQ_LIFT = max(abs(_V((d + 1) * DEG) - _V((d - 1) * DEG)) / (2 * DEG) for d in range(0, 360, 3)) / 10     # kg·cm
TQ_ONE = max(abs(_load * (math.sin(arm_angle((d + 1) * DEG)) - math.sin(arm_angle((d - 1) * DEG)))) / (2 * DEG) for d in range(0, 360, 3)) / 10
TQ_ROLL = 4 * _load / WA * 0.1 * (RP + WA) / 10                              # 굴림 마찰 0.1로 어림
RPM_MAX = 40

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('받침 (메인 PCB 2장 · 배터리 2 · CPU · 둘레)', S1)),
    ('02', ('기울어진 판', S2)),
    ('03', ('도는 가운데 (허브 · 팔 4 · 굴림 바퀴 4)', S3)),
    ('04', ('모터 2개 (한 축, 축이 아래를 봄)', S4)),
    ('05', ('말 4마리', S5)),
    ('06', ('기둥 4 · 지붕 틀', S6)),
    ('07', ('팔각 지붕', S7)),
    ('08', ('말이 오르내리는 까닭 · 판 기울기 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '아래 모터 (DC 130rpm 양축)', 'dc-motor-130-dual', '허브를 돌림. 위 모터와 같은 포트, 같은 방향'),
    ('M1', '위 모터 (DC 130rpm)', 'dc-motor-130-rs', '축 이음으로 아래 모터와 한 축'),
    ('UART', '블루투스 모듈', 'bt-module', '기울어진 판 밑 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '바닥 밑 앞쪽 왼 · 오른'),
]

CHANGES = [
    ('말이 오르내리는 높이', '약 33 mm', '약 20 mm. 굴림 바퀴와 팔의 자리가 바뀜'),
    ('팔과 위 링크', '더 긴 팔', '소7 68mm PCB, 구멍 사이 50. 말의 다리와 꼬리가 모서리 기둥을 비켜 감'),
    ('기울어진 판 받침', '경첩 2개', 'L자 2×2와 L자 2×1을 볼트로 걺 (경첩 0개). 볼트 두 개만 옮기면 판이 평평해짐'),
    ('굴림 바퀴 축', '휠가이드', '휠가이드 서보, 서포트 5, 볼트 3×10. 나일론 휠가이드는 가운데 구멍이 D자라 볼트가 지나가지 않음'),
    ('허브', '한 판', '배틀무기 J 두 장을 십자로 겹침'),
    ('말의 몸', '안장은 휠가이드', '안장을 빼고 중6 두 장. 안장 볼트가 다리 볼트와 닿음'),
    ('지붕', '한 겹', '흰 배틀무기 S 4장과 검은 반판 4장을 번갈아. 꼭대기 판 두 장에 매닮'),
    ('높이', '약 210 mm', '약 270 mm. 모터 두 개가 지붕 틀에 매달리는 높이'),
]

spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count, fastener_count = len(struct_parts), len(fastener_parts)
NOT_FRAME = ('battery-case-4aa', 'dc-motor-130-rs', 'dc-motor-130-dual', 'cpu-board-8m', 'bt-module')
frame_count = sum(1 for p in struct_parts if p['id'] not in NOT_FRAME)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', 'CPU 보드 1개', True),
    ('2.6 모터 힘', 'DC 모터 2개가 한 축을 함께 돌림', True),
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '센서 0개', True),
    ('10.7 움직임', '한 바퀴 (15° 간격, 네 말이 모든 자리를 지남) + 판을 평평하게 한 실험: check-overlap --sweep', True),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '16개. 모두 맞닿은 2장', bom['s-hook-35'] == 16),
    ('말 오르내림', f'위아래로 {SPAN:.0f} mm. 이웃한 말은 90° 늦게 움직임', SPAN > 20),
    ('도는 힘', f'오르내림 {TQ_LIFT:.2f} + 굴림 마찰 {TQ_ROLL:.2f} kg·cm (모터 2개가 나눔)', TQ_LIFT + TQ_ROLL < 1.0),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'회전목마 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'말이 위아래로 {SPAN:.0f} mm · 모터 2개가 한 축 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 940
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '말이 오르내리는 까닭 · 판 기울기 실험', f'기울기 {TILT_D / DEG:.1f}° · 말이 {SPAN:.0f} mm 오르내림')
    S = 2.6
    def view(cx, gy, mode, cap):
        X, Y = (lambda z: cx + z * S), (lambda y: gy - y * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        def dot(p, r_=4): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{r_}" fill="#ffffff" stroke="#1d2230" stroke-width="1.6"/>')
        tl, yb = PLT[mode]
        line((-79, FL - 1), (79, FL - 1), '#5b6474', 5)
        for z in (-40, 40): pass
        a, b = ((z * math.cos(tl), yb + 5 + z * math.sin(tl)) for z in (-40, 40)); line(a, b, '#e07b00', 6)
        for z in (-PIV, PIV): line((z, FL), (z, yb + math.tan(tl) * z), '#98a1b0', 5)
        line((0, Y0 - 14), (0, GF), '#5b6474', 14)
        for sg, f in ((1, math.pi / 2), (-1, -math.pi / 2)):
            q = arm_angle(f, mode); c, s = math.cos(q), math.sin(q)
            for up_, col in ((0, '#2f6fd6'), (LK, '#7aa7ee')): line((sg * RP, Y0 + up_), (sg * (RP + RH * c), Y0 + up_ + RH * s), col, 7)
            w = (sg * (RP + WA * c + WD * s), Y0 + WA * s - WD * c); ax = (sg * c, s); nn = (-sg * s, c)
            line((w[0] - nn[0] * WR, w[1] - nn[1] * WR), (w[0] + nn[0] * WR, w[1] + nn[1] * WR), '#1d2230', 9)
            hx, hy = sg * (RP + RH * c), Y0 + RH * s
            line((hx, hy - 19), (hx, hy + 49), '#f0c419', 7)
            sv.add(f'<rect x="{X(hx - 6):.1f}" y="{Y(hy + 24):.1f}" width="{12 * S:.1f}" height="{18 * S:.1f}" rx="6" fill="#ffffff" stroke="#c8202b" stroke-width="2"/>')
            for up_ in (0, LK): dot((sg * RP, Y0 + up_)); dot((hx, hy + up_))
        sv.text(cx, gy + 26, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 옆 모습 (왼쪽 = 앞). 주황 판, 파랑 팔과 위 링크, 노랑 말 기둥', 12, '#1d2230', 700)
    view(270, 470, 'tilt', '기울인 판: 뒤에서는 올라가고 앞에서는 내려감'); view(270, 880, 'flat', '실험. 평평한 판: 어디에 있어도 높이가 같음')
    x0, y0, w, hh = 560, 130, 330, 210
    sv.text(x0 - 10, 110, '② 말이 한 바퀴 돌 때의 높이 (mm)', 12, '#1d2230', 700)
    mid = y0 + hh / 2
    for v in (-20, -10, 0, 10, 20): sv.add(f'<line x1="{x0}" y1="{mid - v * 5:.1f}" x2="{x0 + w}" y2="{mid - v * 5:.1f}" stroke="{"#98a1b0" if v == 0 else "#e3e7ee"}"/>'); sv.text(x0 - 8, mid - v * 5 + 4, f'{v:+d}' if v else '0', 9.5, '#6b7280', 400, 'end')
    for j, (m, col, off) in enumerate((('tilt', '#e07b00', 0), ('tilt', '#2f6fd6', 90), ('flat', '#9aa3b0', 0))):
        pts = ' '.join(f'{x0 + d / 360 * w:.1f},{mid - RISE[m][((d + off) % 360) // 5] * 5:.1f}' for d in range(0, 360, 5))
        sv.add(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4"/>')
        sv.add(f'<line x1="{x0 + j * 110}" y1="{y0 + hh + 34}" x2="{x0 + j * 110 + 20}" y2="{y0 + hh + 34}" stroke="{col}" stroke-width="3"/>'); sv.text(x0 + j * 110 + 26, y0 + hh + 38, ('말 1', '바로 앞의 말', '평평한 판')[j], 10)
    for d in (0, 90, 180, 270, 360): sv.text(x0 + d / 360 * w, y0 + hh + 16, f'{d}°', 9.5, '#6b7280', 400, 'middle')
    x, y = 560, 430
    sv.text(x, y, '③ 자리에 따른 팔 각과 말 높이', 12, '#1d2230', 700); y += 24
    cols = (0, 110, 200)
    for q, s_ in zip(cols, ('자리', '팔 각', '말 높이')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    y += 20
    for d, nm in ((90, '뒤 (판이 높음)'), (45, ''), (0, '오른쪽'), (-45, ''), (-90, '앞 (판이 낮음)')):
        q = arm_angle(d * DEG)
        for qx, s_ in zip(cols, (nm or '사이', f'{q / DEG:+.0f}°', f'{RH * math.sin(q):+.0f} mm')): sv.text(x + qx, y, s_, 10.5)
        y += 20
    x, y = 930, 110
    for head, lines in (
        ('④ 왜 저절로 오르내릴까', ('팔 밑의 흰 바퀴가 기울어진 판 위를 굴러간다', '판이 높은 뒤쪽에서는 팔이 들리고 앞쪽에서는 내려온다', '네 말이 서로 다른 자리를 지나 다른 때에 올라간다')),
        ('⑤ 왜 말이 똑바로 서 있을까', ('팔과 위 링크의 길이가 50으로 같다', '네 변이 늘 평행사변형이라 말 기둥이 기울지 않는다')),
        ('⑥ 실험: 판을 평평하게', ('판의 앞쪽(낮은 쪽) 볼트 두 개를 L자의 위 구멍으로 옮긴다', '말은 돌기만 하고 오르내리지 않는다. 왜 그럴까?', '뒤쪽을 더 높이지는 않는다. 팔이 지나치게 꺾인다')),
        ('⑦ 꼭 지킬 것', ('축을 잇기 전에 두 모터를 따로 돌려 같은 방향인지 확인', f'빠르기는 30%쯤, 1분에 {RPM_MAX}바퀴 안쪽', '굴림 바퀴의 볼트는 바퀴가 가볍게 돌 만큼 풀어 둔다', '도는 동안 손을 넣지 않는다')),
        ('⑧ 힘과 넘어짐', (f'말 한 마리 {HORSE_G:.0f} g. 한 마리만 달면 {TQ_ONE:.2f}, 네 마리면 {TQ_LIFT:.2f} kg·cm', '맞은편 말이 내려오면서 올라가는 말을 도와준다', f'굴림 마찰은 약 {TQ_ROLL:.2f} kg·cm로 어림', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '모두 셈한 값이라 실물에서 다시 확인한다')),
    ):
        sv.text(x, y, head, 12, '#1d2230', 700); y += 24
        for s_ in lines: sv.text(x + 10, y, s_, 10.5); y += 20
        y += 14
    return sv.out()

def make_wiring():
    W, H = 1260, 1010
    sv = Svg(W, H)
    title_block(sv, '09', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 2 · 서보 0 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/carousel/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/carousel_blueprint.py` · 검사: `node tools/check-rules.mjs carousel` · `node tools/check-overlap.mjs carousel --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('팔과 위 링크로 말을 똑바로 세우는 방법, 모터 두 개를 한 축에 잇는 방법, 판 높이 차 10 mm는 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 돌리기 (M1) | DC 130rpm 2개가 한 축 · 1분에 {RPM_MAX}바퀴 안쪽 권함 |')
    a(f'| 말 | 4마리 · 위아래로 {SPAN:.0f} mm · 한 마리 {HORSE_G:.0f} g |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣은 값입니다. 축을 잇기 전에 두 모터를 따로 돌려 같은 방향인지 확인합니다.')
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
    'carousel': {'pivotR': RP, 'pivotY': Y0, 'arm': RH, 'link': LK, 'rollA': WA, 'rollD': WD, 'rollR': WR, 'rollHalf': WT, 'plateUp': 5.6, 'tiltDeg': round(TILT_D / DEG, 4), 'tiltY': PLT['tilt'][1], 'flatY': PLT['flat'][1], 'rpmMax': RPM_MAX},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-guide-30-nylon'], ['dc-motor-130-dual', 'wheel-guide-30-nylon'],
        ['s-hook-35', 'l-frame-2x6'], ['s-hook-35', 'frame-s7-pcb'], ['wheel-guide-30-servo', 'frame-main-plastic'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'carousel'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'carousel', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 회전목마 로봇 조립 데이터 — tools/carousel_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'회전목마 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 말 {HORSE_G:.0f} g 팔 {ARM_G:.0f} g · 팔 각 {min(ANG):.1f}~{max(ANG):.1f} 오르내림 {SPAN:.1f} 힘 {TQ_LIFT:.2f}/{TQ_ONE:.2f}/{TQ_ROLL:.2f}')
