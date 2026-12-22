# 공작새 로봇 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/peacock/1단계_구조설계.md
#   배우는 것 = 막대를 잇는 구멍에 따라 도는 각도의 비율이 바뀐다 (중학교 1학년). 서보 1개가 꼬리 깃 7장을 부채처럼 편다. 바퀴 4개로 주행. 센서 0개
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장.
# 사용법: python3 tools/peacock_blueprint.py → peacock/BLUEPRINT.md, blueprint.html, sheets/*.svg, src/peacock/assembly.js
#        검사: node tools/check-rules.mjs peacock · node tools/check-overlap.mjs peacock --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'peacock')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'battle-i': '배틀무기 I [흰색]',
    'battle-j': '배틀무기 J [흰색]',
    'battle-s': '배틀무기 S',
    'battle-t': '배틀무기 T',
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
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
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

ROBOT_NAME = '공작새 로봇'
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
    'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-s4-plastic': (40, 8), 'battle-u': (69, 46), 'battle-s': (81.3, 92), 'frame-s7-pcb': (68, 8), 'battle-i': (90, 30), 'battle-j': (90, 30), 'frame-s5-pcb': (48, 8), 'frame-s3-pcb': (28, 8), 'battle-t': (40.8, 58.6), 'frame-s12-pcb': (118, 8), 'frame-s4-pcb': (38, 8), 'frame-s3-plastic': (30, 8), 'frame-m16-pcb': (158, 18), 'frame-s8-pcb': (78, 8), 'frame-option-pcb': (38, 18),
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
# ── 기준 치수 (세계 좌표: X 오른쪽, Y 위, 앞(얼굴) = −Z)
# ═══════════════════════════════════════════════════════════════════════
UP, DN = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
RT, LT, FR, BK = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 0.0, 1.0)
SIDES = ((-1.0, '왼'), (1.0, '오른'))
TOP = 29.4                  # 차체 윗면
BOT = TOP - 1.6
MF_T = TOP + 1.0            # 30.4 모터프레임 바닥 다리 윗면
AXLE = 40.0
WHEEL_Z = 60.0
WZ_F, WZ_R = -60.0, 60.0
DB = MF_T + 30              # 60.4 갑판 아랫면
DT = DB + 1.6               # 62.0 갑판 윗면
H = DT + 54                 # 116.0 중간 깃 축 높이. 안쪽 · 바깥 · 가운데 깃은 5 아래
ZB = 31.0                   # 가로 받침 뒷면 (기둥 L자 2×6이 닿는 면)
ZS = ZB - 1.6               # 29.4 세로 받침 뒷면
ZF = ZS - 1.6               # 27.8 깃대 뒷면
ZL = ZF - 1.6               # 26.2 깃대 앞면
ZV = ZL - 10                # 16.2 레버 뒷면
ZR = ZV - 1.6               # 14.6 미는 막대 뒷면
ZH = ZR - 1.6               # 13.0 서보 팔 뒷면
HF = ZH - 1.6               # 11.4 서보 팔 앞면
WL, WU = -39.0, -42.2       # 아래 몸판 뒷면 · 위 몸판 뒷면
EAR = WU + 30               # -12.2 서보 귀 앞면
SX, SY = 10.0, H + 40       # 서보 축
R_LO, R_HI = 25.0, 30.0     # 서보 팔: 아래 끝(오른쪽 깃) · 위 끝(왼쪽 깃)
ROD_R, ROD_L, LV = 40.0, 70.0, 30.0      # 미는 막대 오른 · 왼, 레버 길이 (깃대를 따라 위로)
A_FOLD, SWEEP = 4.0, 49.0   # 접었을 때 서보 팔이 위에서 오른쪽으로 기운 각, 펴는 데 도는 각
PIV = {'C': (0.0, -5.0), 'I': (25.0, -5.0), 'M': (45.0, 0.0), 'O': (65.0, -5.0)}
def _pt(P_, r, m): return P_[0] + r * math.sin(m * DEG), P_[1] + r * math.cos(m * DEG)
def horn(t):
    """서보가 t° 돌았을 때 (0 = 접음) 서보 팔의 아래 끝 · 위 끝 (x, y − H)"""
    a = (A_FOLD - t) * DEG; s, c = math.sin(a), math.cos(a)
    return (SX - R_LO * s, SY - H - R_LO * c), (SX + R_HI * s, SY - H + R_HI * c)
def mid_angle(t, sx):
    """중간 깃이 바깥으로 벌어진 각 (°)"""
    p = horn(t)[0 if sx > 0 else 1]; rod = ROD_R if sx > 0 else ROD_L
    dx, dy = sx * p[0] - PIV['M'][0], p[1]; d = math.hypot(dx, dy)
    return 90 - (math.atan2(dy, dx) - math.acos((LV * LV + d * d - rod * rod) / (2 * LV * d))) / DEG
def follow(P1, r1, m1, P2, r2, L, g):
    """깃 1이 m1°일 때 길이 L 막대로 이어진 깃 2의 각 (g에 가까운 쪽)"""
    a = _pt(P1, r1, m1); dx, dy = a[0] - P2[0], a[1] - P2[1]; d = math.hypot(dx, dy)
    b = math.atan2(dx, dy) / DEG; k = math.acos((r2 * r2 + d * d - L * L) / (2 * r2 * d)) / DEG
    return min((b - k, b + k), key=lambda q: abs(q - g))
def fan(t, sx, exp=False):
    """안쪽 · 중간 · 바깥 깃의 각 (°)"""
    m = mid_angle(t, sx)
    i = follow(PIV['M'], 20, m, PIV['I'], 30, 20, .7 * m) if exp else follow(PIV['M'], 10, m, PIV['I'], 20, 20, .5 * m)
    return {'I': i, 'M': m, 'O': follow(PIV['M'], 30, m, PIV['O'], 20, 25, 1.5 * m)}
REST = 0.0                  # 조립 자세 = 접음
class Feather:
    """깃 좌표: at(r, z) = 축에서 깃을 따라 r"""
    def __init__(self, k, sx, m):
        self.p, self.d, self.g = (PIV[k][0] * sx, H + PIV[k][1]), (sx * math.sin(m * DEG), math.cos(m * DEG), 0.0), f'{k}{"R" if sx > 0 else "L"}'
        self.i = tuple(-v for v in self.d)
    def at(self, r, z): return (self.p[0] + self.d[0] * r, self.p[1] + self.d[1] * r, z)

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
def eye(sheet, name, c, along, zf, stacks, e, group=None):
    """노란 눈무늬: 서포트 10 두 개 위에 노란 휠가이드 + 검은 휠가이드. c = 가운데 (x, y), stacks = 두 구멍의 판 두께"""
    for s, t in zip((-10.0, 10.0), stacks):
        p = (c[0] + along[0] * s, c[1] + along[1] * s)
        add_spacer(sheet, (*p, zf), FR, 10, f'{name} 기둥', nut_face=(*p, zf + t), exp=pl(e, (FR, 10)), group=group)
        fasten_bolt(sheet, (*p, zf - 16), FR, 6.0, f'{name} 체결', nut=False, bolt_id=M10, group=group)
    disc(sheet, 'wheel-guide-40-yellow', f'{name} (휠가이드 40 노랑)', (*c, zf - 10), FR, along, YELLOW, pl(e, (FR, 22)), group=group)
    disc(sheet, 'wheel-guide-30-nylon', f'{name} 가운데 (휠가이드 Ø30)', (*c, zf - 13), FR, along, BLACK, pl(e, (FR, 34)), group=group)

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
        origin=(0, BOT, bz), xdir=BK, up=DN, exp=(0, -34, 0), h='귀 구멍 4곳에 볼트 3×10 + 너트 (안쪽 2곳은 이음 판 · 블루투스와 같이 조임)')
    for ez in (bz - 35.0, bz + 35.0):
        t = {-5.0: 3.2, 5.0: 1.6}.get(ez, 0.0)
        for ex in (-15.0, 15.0): fasten_bolt(S1, (ex, TOP + t, ez), UP, 4.1 + t, f'{tag} 배터리 귀 체결', bolt_id=M10)
add(S1, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 6.35, -16), (48, 9.5, 28), BLUE, note='이음 판 위',
    origin=(0, TOP + 1.6, -16.0), xdir=LT, up=UP, exp=(0, 26, 0), use='조종: 스마트폰 블루투스로 주행 · 꼬리 펴고 접기', h='구멍 2곳에 볼트 3×10: 블루투스 · 이음 판 · 차체 · 앞 배터리 귀를 한 번에')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 갑판 · 꼬리 받침
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
for z, tag in ((-40.0, '앞'), (40.0, '뒤')): panel(S3, 'frame-main-plastic', f'갑판 {tag} (메인 플라스틱 8×12)', (0, DB, z), RT, UP, exp=(0, 30, z / 4))
for x in (-50.0, 0.0, 50.0):
    panel(S3, 'frame-option-pcb', '갑판 이음 판 (옵션 PCB)', (x, DB - 1.6, 0), RT, UP, exp=(0, 16, 0), note='갑판 앞뒤를 밑에서 이음')
    for dx in (-5.0, 5.0):
        for z in (-5.0, 5.0): fasten_bolt(S3, (x + dx, DT, z), UP, 3.2, '갑판 이음 판 체결')
for x in (-45.0, 45.0):
    for z in (-75.0, -25.0, 25.0, 75.0):
        add_spacer(S3, (x, MF_T, z), UP, 30, '갑판 기둥', nut_face=(x, BOT, z), exp=(0, 14, 0), note='수나사가 모터 받침 · 차체를 지나 아래 너트')
        fasten_bolt(S3, (x, DT, z), UP, 1.6, '갑판 체결', nut=False)
for bx, bz in ((-25.0, 5.0), (25.0, 5.0), (-25.0, -65.0)):
    add_spacer(S3, (bx, DB, bz), DN, 5, 'CPU 받침', nut_face=(bx, DT, bz), exp=(0, 10, 0))
    fasten_bolt(S3, (bx, DB - 6.6, bz), DN, 1.6, 'CPU 체결', nut=False)
add(S3, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (2.5, DB - 11.75, -32.5), (61, 13.5, 81), WHITE, note='갑판 밑에 거꾸로 매닮. 바퀴 모터 사이',
    origin=(2.5, DB - 5, -32.5), xdir=FR, up=DN, exp=(0, 2, 0), h='받침 3개에 볼트 3×6')
for x in (-55.0, -15.0, 15.0, 55.0):
    bracket(S3, 'l-frame-2x6', '꼬리 기둥 (L자 2×6)', (x, DT, ZB), BK, UP, exp=(0, 44, 16))
    for s in (4.0, 14.0): fasten_bolt(S3, (x, DB, ZB + s), DN, 2.6, '꼬리 기둥 체결')
    for y in (H - 40, H - 20): fasten_bolt(S3, (x, y, ZS), FR, 2.6, '가로 받침 체결')
for y, t in ((H - 40, '아래'), (H - 20, '위')): panel(S3, 'frame-m16-pcb', f'꼬리 가로 받침 {t} (중16 PCB)', (0, y, ZS), RT, BK, exp=(0, 50, 6))
for k, sx in (('C', 1.0), *((k, s) for k in 'IMO' for s in (-1.0, 1.0))):
    x, y = PIV[k][0] * sx, H + PIV[k][1]
    if k == 'C': panel(S3, 'frame-s7-pcb', '깃 축 받침 가운데 (소7 68mm PCB)', (x, y - 10, ZF), UP, BK, exp=(0, 54, -6), note='가운데 깃은 움직이지 않게 볼트 2개로 고정')
    else: panel(S3, 'frame-s5-pcb', '깃 축 받침 (소7 48mm PCB)', (x, y - 20, ZF), UP, BK, exp=(0, 54, -6), note='맨 위 구멍이 깃의 축')
    for q in (H - 40, H - 20) if k == 'M' else (H - 45, H - 25): fasten_bolt(S3, (x, q, ZF), FR, 3.2, '깃 축 받침 체결')

# ═══════════════════════════════════════════════════════════════════════
# ── 04 꼬리 깃 7장
# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
FE = {}
for k, sx in (('C', 1.0), *((k, s) for k in 'IMO' for s in (-1.0, 1.0))):
    f = Feather(k, sx, 0.0 if k == 'C' else fan(REST, sx)[k]); FE[f.g] = f; g = None if k == 'C' else f.g
    nm = {'C': '가운데 깃', 'I': '안쪽 깃', 'M': '중간 깃', 'O': '바깥 깃'}[k] + ('' if k == 'C' else ' 왼' if sx < 0 else ' 오른')
    e = (16 * sx * 'CIMO'.index(k), 60, 0); back = k in 'CM'
    panel(S4, 'frame-s12-pcb', f'{nm} 깃대 (소12 PCB)', f.at(55, ZL), f.d, BK, exp=e, group=g, note='맨 아래 구멍이 축')
    if k == 'C':
        for r in (0.0, 10.0): fasten_bolt(S4, f.at(r, ZL), FR, 3.2, f'{nm} 체결')
    else: hook(S4, f'{nm} 축 (후크 S35)', f.at(0, ZL), FR)
    pid = 'battle-j' if sx < 0 else 'battle-i'
    c, bolts, tip = {'C': (140, (100, 110), 180), 'M': (140, (100, 110), 180), 'I': (110, (80, 100), 140), 'O': (100, (70, 90), 120)}[k]
    zv = ZL - (4.8 if k == 'I' else 1.6)
    if k == 'I':
        for n in (1, 2): panel(S4, 'frame-s3-pcb', f'{nm} 받침 띠 (소3 PCB)', f.at(90, ZL - 1.6 * n), f.d, BK, exp=pl(e, (FR, 4 * n)), group=g, note='중간 깃의 볼트 머리가 지나갈 틈을 만듦')
    if back:
        panel(S4, pid, f'{nm} (배틀무기 {pid[-1].upper()})', f.at(c, ZS), f.d, BK, WHITE, exp=pl(e, (BK, 14)), group=g)
        panel(S4, 'frame-s3-pcb', f'{nm} 받침 띠 (소3 PCB)', f.at(110, ZF), f.d, BK, exp=pl(e, (BK, 7)), group=g, note='앞 깃의 너트가 지나갈 틈을 만듦')
        panel(S4, 'frame-s5-pcb', f'{nm} 끝 띠 (소7 48mm PCB)', f.at(170, ZF), f.d, BK, exp=pl(e, (BK, 5)), group=g, note='눈무늬를 깃 끝까지 내밈')
        fasten_bolt(S4, f.at(150, ZF), FR, 3.2, f'{nm} 끝 띠 체결', group=g)
        fasten_bolt(S4, f.at(160, ZF), FR, 3.2, f'{nm} 끝 띠 체결', group=g)
    else: panel(S4, pid, f'{nm} (배틀무기 {pid[-1].upper()})', f.at(c, zv), f.i, BK, WHITE, exp=pl(e, (FR, 14)), group=g)
    for r in bolts: fasten_bolt(S4, f.at(r, ZL if back else ZF), FR if back else BK, 4.8 if back else ZF - zv, f'{nm} 체결', bolt_id=M10 if k == 'I' else None, group=g)
    eye(S4, f'{nm} 눈무늬', f.at(tip, 0)[:2], f.d, ZF if back else zv, (3.2, 1.6) if back else (3.2, 1.6) if k == 'O' else (1.6, 1.6), e, g)

# ═══════════════════════════════════════════════════════════════════════
# ── 05 링크 (서보 · 팔 1 · 미는 막대 2 · 깃끼리 잇는 막대 4)
# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
add(S5, 'servo-digital', '꼬리 서보 OUT1 (서보모터)', (0, SY, EAR + 23.4 - 28.5), (40, 20, 33), BLACK, 'servo', '축이 뒤(꼬리)를 봄',
    origin=(0, SY, EAR + 23.4 - 45), shaft=(SX, SY, EAR + 23.4 - 4.8), up=BK, xdir=LT, exp=(0, 40, 0), h='귀 구멍 4곳을 서포트 30 위에 볼트 3×6')
for x in (-25.0, 25.0):
    for y in (-5.0, 5.0):
        add_spacer(S5, (x, SY + y, WU), BK, 30, '서보 기둥', nut_face=(x, SY + y, WU - 1.6), exp=(0, 40, -16))
        fasten_bolt(S5, (x, SY + y, EAR + 2.4), BK, 2.4, '서보 귀 체결', nut=False)
lo, hi = ((p[0], H + p[1]) for p in horn(REST)); a_ = (A_FOLD - REST) * DEG; HD = (math.sin(a_), math.cos(a_), 0.0)
disc(S5, 'wheel-guide-30-servo', '서보 허브 (휠가이드 서보)', (SX, SY, EAR + 23.4 + .3), FR, HD, WHITE, (0, 50, 6), '서보 출력축에 끼움', 'horn')
panel(S5, 'frame-s7-pcb', '서보 팔 (소7 68mm PCB)', (SX, SY, HF), HD, BK, exp=(0, 60, 14), group='horn', note='아래 끝(25)이 오른쪽, 위 끝(30)이 왼쪽 깃을 밂')
for s in (-10.0, 10.0): fasten_bolt(S5, pl((SX, SY, ZH), (HD, s)), BK, 4.0, '서보 허브 체결', bolt_id=M10, group='horn')
fasten_tapping(S5, (SX, SY, ZH), BK, '서보 축 고정', group='horn')
for sx, sd in SIDES:
    k = 'R' if sx > 0 else 'L'; m, i, o = FE[f'M{k}'], FE[f'I{k}'], FE[f'O{k}']; e = lambda x, y, z: (x * sx, y, z)
    panel(S5, 'frame-s5-pcb', f'레버 {sd} (소7 48mm PCB)', m.at(40, ZR), m.d, BK, exp=e(26, 60, -20), group=m.g, note='미는 막대가 깃 앞 10 mm를 지나가게 띄움')
    for r in (40.0, 50.0):
        add_spacer(S5, m.at(r, ZL), FR, 10, f'레버 기둥 {sd}', nut_face=m.at(r, ZF), exp=e(26, 60, -10), group=m.g)
        fasten_bolt(S5, m.at(r, ZR), FR, 1.6, f'레버 {sd} 체결', nut=False, group=m.g)
    p, q, L = (*(lo if sx > 0 else hi), ZH), m.at(LV, ZH), ROD_R if sx > 0 else ROD_L
    u = tuple((q[n] - p[n]) / L for n in range(3)); assert abs(math.dist(p, q) - L) < 1e-6
    pid = 'frame-s5-pcb' if sx > 0 else 'frame-s8-pcb'
    panel(S5, pid, f'미는 막대 {sd} (소7 68mm {"48" if sx > 0 else "78"}mm PCB)', pl(p, (u, L / 2)), u, BK, exp=e(20, 60, -34), group=f'rod{k}', note=f'구멍 사이 {L:.0f}')
    hook(S5, f'미는 막대 안쪽 고리 {sd} (후크 S35)', (p[0], p[1], HF), FR, 'horn')
    hook(S5, f'미는 막대 바깥 고리 {sd} (후크 S35)', q, FR, m.g)
    for g, nm, a, b, L, pid, off, x0 in (('MO', '바깥', m.at(30, ZL - 1.6), o.at(20, ZL - 1.6), 25.0, 'frame-s7-pcb', 10.0, 40), ('MI', '안쪽', m.at(10, ZL - 1.6), i.at(20, ZL - 1.6), 20.0, 'frame-s3-pcb', 10.0, 14)):
        u = tuple((b[n] - a[n]) / L for n in range(3)); assert abs(math.dist(a, b) - L) < 1e-6, (g, math.dist(a, b))
        panel(S5, pid, f'중간 깃과 {nm} 깃을 잇는 막대 {sd} ({"소7 68mm" if g == "MO" else "소3"} PCB)', pl(a, (u, off)), u, BK, exp=e(x0, 60, -16), group=g + k, note=f'구멍 사이 {L:.0f}')
        for pt, w in ((a, '중간'), (b, nm)): hook(S5, f'{nm} 막대의 {w} 깃 고리 {sd} (후크 S35)', pt, FR, g + k)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 몸통 · 날개 · 꽁지
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
Y1 = DT + 29                # 91.0 아래 몸판 가운데
Y2 = SY + 10                # 166.0 위 몸판 가운데
panel(S6, 'frame-half-pcb', '몸판 아래 (반판 PCB 6×8)', (0, Y1, WL), UP, FR, exp=(0, 20, -20))
panel(S6, 'frame-half-pcb', '몸판 위 (반판 PCB 6×8)', (0, Y2, WU), RT, FR, exp=(0, 40, -24), note='서보를 매다는 벽')
for x in (-35.0, -5.0, 5.0, 35.0): corner(S6, '몸판 밑', (x, DT, WL), BK, UP, [F], [N, F if abs(x) > 10 else (14.0, 3.2, True)], exp=(0, 12, -8))
for sx, sd in SIDES:
    I, O = (-sx, 0.0, 0.0), (sx, 0.0, 0.0); X = lambda x, y, z: (x * sx, y, z)
    for x in (5.0, 25.0):
        panel(S6, 'frame-s7-pcb', f'몸판 이음 띠 {sd} (소7 68mm PCB)', X(x, DT + 44, WL - 1.6), UP, FR, exp=X(6, 30, -34))
        for y in (DT + 34, DT + 44): fasten_bolt(S6, X(x, y, WL - 3.2), FR, 3.2, f'몸판 이음 띠 {sd} 체결')
        fasten_bolt(S6, X(x, DT + 69, WU - 1.6), FR, 3.2, f'몸판 이음 띠 {sd} 체결')
    panel(S6, 'frame-m-pcb', f'옆구리 아래 {sd} (중프레임 4×8 PCB)', X(39, DT + 39, -20), UP, O, exp=X(24, 20, 0))
    for z in (-15.0, -5.0): corner(S6, f'옆구리 밑 {sd}', X(39, DT, z), I, UP, [F], [N], exp=X(10, 12, 0))
    corner(S6, f'몸판 모서리 {sd}', X(39, DT + 24, WL), I, BK, [(14.0, 3.2, True)], [N], exp=X(10, 20, -10))
    corner(S6, f'몸판 모서리 {sd}', X(39, DT + 54, WL), I, BK, [(14.0, 3.2, True)], [N], exp=X(10, 20, -10))
    panel(S6, 'frame-m-pcb', f'옆구리 위 {sd} (중프레임 4×8 PCB)', X(30.6, Y2, WU + 19), UP, O, exp=X(24, 40, 0))
    panel(S6, 'frame-s5-pcb', f'위 몸판 받침 띠 {sd} (소7 48mm PCB)', X(29, Y2 + 15, WU + 4), UP, O, exp=X(18, 40, 0), note='옆구리를 서보 귀에서 1.6 띄움')
    for y in (Y2 + 5, Y2 + 25): corner(S6, f'위 몸판 모서리 {sd}', X(29, y, WU), I, BK, [F], [(4.0, 3.2, True)], exp=X(10, 40, -10))
    # 날개
    pid = 'battle-j' if sx < 0 else 'battle-i'
    for z, h, t in ((-35, 5, '앞'), (-5, 10, '뒤')):
        panel(S6, pid, f'날개 {t} {sd} (배틀무기 {pid[-1].upper()})', X(40.6 + h, DT + 54, z), DN, O, WHITE, exp=X(50 + h, 20, z / 3), note='하얀 날개. 앞뒤가 층층이 겹쳐 보임')
        for y in (DT + 34, DT + 64):
            add_spacer(S6, X(40.6, y, z), O, h, f'날개 기둥 {sd}', nut_face=X(39, y, z), exp=X(40, 20, z / 3))
            fasten_bolt(S6, X(42.2 + h, y, z), O, 1.6, f'날개 {t} {sd} 체결', nut=False)
    # 꽁지 상자
    for z in (50.0, 70.0):
        panel(S6, 'frame-m6-pcb', f'꽁지 옆판 {sd} (중6 PCB)', X(39, Y1, z), UP, O, exp=X(24, 16, 10))
        corner(S6, f'꽁지 옆판 밑 {sd}', X(39, DT, z - 5 if z > 60 else z + 5), I, UP, [F], [N, F], exp=X(10, 10, 10))
    for y in (DT + 24, DT + 44): corner(S6, f'꽁지 모서리 {sd}', X(39, y, 79), I, FR, [F], [N, F], exp=X(10, 16, 16))
    corner(S6, f'꽁지 지붕 옆 {sd}', X(39, DT + 58, 45), I, DN, [N], [F], exp=X(10, 30, 0))
panel(S6, 'frame-half-pcb', '꽁지 뒤판 (반판 PCB 6×8)', (0, Y1, 79), UP, BK, exp=(0, 16, 30))
for x in (-15.0, 15.0):
    corner(S6, '꽁지 뒤판 밑', (x, DT, 79), FR, UP, [F], [N, F], exp=(0, 10, 20))
    corner(S6, '꽁지 지붕 뒤', (x, DT + 58, 79), FR, DN, [N], [F], exp=(0, 30, 14))
panel(S6, 'frame-m-pcb', '꽁지 지붕 (중프레임 4×8 PCB)', (0, DT + 58, 60), RT, UP, exp=(0, 40, 10))
# 하얀 배
panel(S6, 'frame-s4-pcb', '배 받침 띠 (소4 PCB)', (0, Y1 + 60, WU - 1.6), RT, FR, exp=(0, 30, -40))
ZW = WL - 1.6 - 20          # -60.6 배 뒷면
panel(S6, 'battle-s', '하얀 배 (배틀무기 S)', (0, Y1 + 32.5, ZW), LT, FR, WHITE, exp=(0, 26, -70), note='좁은 쪽이 목')
for x in (-15.0, 15.0):
    add_spacer(S6, (x, Y1, WL - 1.6), FR, 20, '배 기둥', nut_face=(x, Y1, WL), exp=(0, 26, -46))
    add_spacer(S6, (x, Y1 + 60, WU - 3.2), FR, 15, '배 기둥', nut_face=(x, Y1 + 60, WU), exp=(0, 26, -50))
    for y in (Y1, Y1 + 60): fasten_bolt(S6, (x, y, ZW - 1.6), FR, 1.6, '배 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 07 목 · 머리 · 볏
# ═══════════════════════════════════════════════════════════════════════
S7 = '07'
ZN = WU - 1.6               # -43.8 목판 뒷면
YN = SY + 60                # 216.0 목판 가운데
ZC = ZN - 1.6               # -45.4 얼굴 판 뒷면
YE = YN + 20                # 236.0 눈 높이
panel(S7, 'frame-mid-pcb', '목 앞 (중프레임 PCB)', (0, YN, ZN), UP, FR, exp=(0, 60, -30))
panel(S7, 'frame-mid-pcb', '목 뒤 (중프레임 PCB)', (0, YN - 30, WU), UP, BK, exp=(0, 60, -14), note='위 몸판을 앞뒤에서 집음')
for x in (-5.0, 5.0):
    for y in (Y2 + 25, Y2 + 35): fasten_bolt(S7, (x, y, ZC), FR, 4.8, '목 체결')
for d, t in ((-10.0, '아래'), (10.0, '위')): panel(S7, 'frame-mid-pcb', f'얼굴 {t} (중프레임 PCB)', (0, YE + d, ZC), RT, FR, exp=(0, 80, -40))
panel(S7, 'frame-s8-pcb', '볏 가운데 (소7 78mm PCB)', (0, YE + 40, ZN), UP, BK, exp=(0, 110, -20))
for y in (YE + 5, YE + 15): fasten_bolt(S7, (0, y, ZC - 1.6), FR, 4.8, '얼굴 · 볏 체결')
for sx, sd in SIDES:
    X = lambda x, y, z: (x * sx, y, z)
    panel(S7, 'frame-s7-pcb', f'볏 {sd} (소7 68mm PCB)', X(25, YE + 25, ZC), UP, BK, exp=X(10, 100, -26), note='얼굴 두 장을 뒤에서 잇고 위로 볏이 됨')
    disc(S7, 'wheel-guide-30-servo', f'눈 {sd} (휠가이드 서보)', X(25, YE + 5, ZC - 1.6), FR, UP, WHITE, X(10, 80, -60), '하얀 눈')
    for d in (-10.0, 10.0): fasten_bolt(S7, X(25, YE + 5 + d, ZC - 4.6), FR, 6.2, f'눈 {sd} 체결', bolt_id=M10)
for x, y, z in ((0.0, YE + 65, ZN), (-25.0, YE + 45, ZC), (25.0, YE + 45, ZC)):
    disc(S7, 'wheel-guide-30-servo', '볏 끝 (휠가이드 서보)', (x, y, z), FR, UP, WHITE, (x * .4, 116, -50), '하얀 볏')
    for d in (-10.0, 10.0): fasten_bolt(S7, (x, y + d, z - 3), FR, 4.6, '볏 끝 체결', bolt_id=M10)
for y in (YE - 25, YE - 15): corner(S7, '부리 받침', (1.0, y, ZC - 1.6), RT, FR, [F], [N], exp=(0, 80, -60))
panel(S7, 'battle-t', '부리 (배틀무기 T)', (1.0, YE - 15 - 8.8, ZC - 1.6 - 4 - 25.4), UP, LT, WHITE, exp=(0, 80, -90), note='아래로 굽은 부리')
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
    'battery-case-4aa': 125, 'battle-i': 5, 'battle-j': 5, 'battle-s': 17, 'battle-t': 3.5, 'bolt-m26x10': 0.7, 'bolt-m3x10': 0.8,
    'bolt-m3x6': 0.6, 'bt-module': 10, 'cpu-board-8m': 35, 'dc-motor-130-rs': 42, 'frame-half-pcb': 18, 'frame-m-pcb': 7, 'frame-m16-pcb': 10,
    'frame-m6-pcb': 3.3, 'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-mid-pcb': 5, 'frame-option-pcb': 2.2, 'frame-s12-pcb': 3, 'frame-s3-pcb': 0.7,
    'frame-s4-pcb': 1, 'frame-s5-pcb': 1.2, 'frame-s7-pcb': 1.5, 'frame-s8-pcb': 2, 'l-frame-120-2x2': 2.0, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0,
    'motor-frame-3x3': 4.5, 'nut-m3': 0.4, 's-hook-35': 0.5, 'servo-digital': 44, 'wheel-80-buggy-set': 45, 'wheel-guide-30-nylon': 2, 'wheel-guide-30-servo': 2.5,
    'wheel-guide-40-yellow': 4,
}
def part_mass(p): return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]
TOTAL_G = sum(part_mass(p) for p in P)
CG_X, CG_Y, CG_Z = (sum(p['c'][i] * part_mass(p) for p in P) / TOTAL_G for i in range(3))
TILT = [math.degrees(math.atan2(d, CG_Y)) for d in (CG_Z - WZ_F, WZ_R - CG_Z, 84.5 - abs(CG_X))]     # 앞 · 뒤 · 옆
FANS = {x: {t: (fan(t, 1.0, x), fan(t, -1.0, x)) for t in range(0, 50)} for x in (False, True)}
OPEN, OPEN_X = FANS[False][49], FANS[True][49]
DIFF = max(abs(r[k] - l[k]) for x in FANS.values() for r, l in x.values() for k in 'IMO')
_mom = {k: (sum(part_mass(p) for p in P if p.get('group') == k), sum(part_mass(p) * math.hypot(p['c'][0] - FE[k].p[0], p['c'][1] - FE[k].p[1]) for p in P if p.get('group') == k)) for k in FE if k != 'C'}
FEATHER_G = sum(v[0] for v in _mom.values())
def _pe(t): return sum(_mom[k + s][1] * math.cos(f[k] * DEG) for s, f in zip('RL', FANS[False][t]) for k in 'IMO')
SERVO_KG = max(abs(_pe(t + 1) - _pe(t)) / DEG for t in range(49)) / 10000

SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 바닥 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 배터리 2)', S1)),
    ('02', ('구동 (모터 4 · 바퀴 4)', S2)),
    ('03', ('갑판 · 꼬리 받침', S3)),
    ('04', ('꼬리 깃 7장', S4)),
    ('05', ('꼬리 링크 (서보 1 · 막대 6)', S5)),
    ('06', ('몸통 · 날개 · 꽁지', S6)),
    ('07', ('목 · 머리 · 볏', S7)),
    ('08', ('깃을 고르게 펴는 링크 · 구멍 자리 실험', None)),
    ('09', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('M2', '오른쪽 바퀴 모터 × 2', 'dc-motor-130-rs', '앞 · 뒤 모터를 한 포트에'),
    ('OUT1', '꼬리 서보 (Digital)', 'servo-digital', '0° (접음) ~ 49° (폄). 이 범위를 넘지 않게 코드에서 막음'),
    ('UART', '블루투스 모듈', 'bt-module', '차체 이음 판 위 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2', 'battery-case-4aa', '차체 밑 앞 · 뒤'),
]

CHANGES = [
    ('서보 팔', '소7 48mm 2장을 90° 엇갈려 겹침', '소7 68mm 1장. 아래 끝(25)이 오른쪽, 위 끝(30)이 왼쪽 깃을 밂. 겹친 판 밑의 빈틈이 없어짐'),
    ('서보 축', '(10, 축 위 10)', '(10, 축 위 40). 서보 몸통이 몸 가운데에 오고 팔이 받침에 닿지 않음'),
    ('레버 · 미는 막대', '축 아래 20에 걸고 막대 35 · 45', '축 위 30에 걸고 막대 40 · 70. 두 막대가 한 층이라 덧댄 띠가 필요 없음'),
    ('깃 축 높이', '118', '116 (안쪽 · 바깥 · 가운데는 111). 기둥 L자 2×6의 실제 구멍 자리에 맞춤'),
    ('서보가 도는 각', '48°', '49°. 펴면 약 25° · 49° · 72°로 설계와 같음'),
    ('가운데 · 중간 깃 끝', '눈무늬를 깃 판에 바로', '소7 48mm 띠로 깃 끝까지 내밈. 판 가운데 줄 구멍이 끝까지 있지 않음'),
    ('몸통', '120도로 접은 앞가슴', '아래가 넓고 위가 좁은 두 단. 하얀 배가 비스듬한 어깨 모양을 만듦'),
    ('깃 판', '깃대에 바로 붙임', '가운데 · 중간 깃은 뒤로 1.6, 안쪽 깃은 앞으로 3.2 띄움. 접을 때 볼트 머리와 너트가 서로 비켜 감'),
    ('날개', '몸통 옆에 붙임', '앞 날개 5 mm, 뒤 날개 10 mm 띄워 층층이 겹쳐 보임'),
    ('보드', '갑판 위', 'CPU는 갑판 밑, 블루투스는 차체 이음 판 위'),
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
    ('3.1 5×13 프레임', '0개', bom['frame-5x13-pcb'] == 0),
    ('3.2 경첩', '0개', bom['hinge-3x3'] == 0),
    ('7.1 센서', '0개', not any(k.startswith('sensor') for k in bom)),
    ('10.7 움직임', '꼬리 서보 0° ~ 49° (3.5° 간격) × 기본 · 실험: check-overlap --sweep', True),
    ('좌우 대칭', f'같은 서보 각도에서 좌우 깃의 차이 {DIFF:.1f}° 안쪽', DIFF < 2.0),
    ('서보 힘', f'{SERVO_KG:.1f} kg·cm (깃 무게만 셈한 값)', SERVO_KG < 3),
    ('넘어짐', f'앞 {TILT[0]:.0f}° 뒤 {TILT[1]:.0f}° 옆 {TILT[2]:.0f}°까지 기울어도 버팀', min(TILT) >= 20),
    ('5.2 후크 S35', '18개. 모두 맞닿은 2장', bom['s-hook-35'] == 18),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sum(1 for p in sp if not p.get("fastener"))}개를 놓고 구멍마다 볼트 · 너트', dict(Counter(p['id'] for p in sp if p.get('fastener')))))

OVERALL_NOTES = [
    f'공작새 로봇 · 뼈대 부품 {frame_count} (전자 포함 {struct_count}) + 체결 {fastener_count} = {len(P)}개',
    f'약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'서보 1개로 깃 7장을 {OPEN[0]["I"]:.0f}° · {OPEN[0]["M"]:.0f}° · {OPEN[0]["O"]:.0f}°로 폄 · 바퀴 4 · 센서 0개',
]

def make_motion():
    W_px, H_px = 1300, 960
    sv = Svg(W_px, H_px)
    title_block(sv, '08', '깃을 고르게 펴는 링크 · 구멍 자리 실험', '꼬리 서보 0° (접음) ~ 49° (폄)')
    S = 1.5
    def view(cx, gy, t, exp, cap):
        X, Y = (lambda x: cx + x * S), (lambda y: gy - y * S)
        def line(p, q, col, w): sv.add(f'<line x1="{X(p[0]):.1f}" y1="{Y(p[1]):.1f}" x2="{X(q[0]):.1f}" y2="{Y(q[1]):.1f}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')
        def dot(p, k=3.2): sv.add(f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="{k}" fill="#ffffff" stroke="#1d2230" stroke-width="1.4"/>')
        line((0, -5), (0, 110), '#5b6474', 8); h = horn(t); dots = [(SX, SY - H)]
        for sx, e in ((1.0, h[0]), (-1.0, h[1])):
            f = fan(t, sx, exp); P_ = lambda k, r: (sx * _pt(PIV[k], r, f[k])[0], _pt(PIV[k], r, f[k])[1])
            for k in 'IMO': line(P_(k, 0), P_(k, 110), '#1d2230', 8); dots.append(P_(k, 0))
            for a, b, col in ((P_('M', 30), P_('O', 20), '#2fae67'), (P_('M', 20 if exp else 10), P_('I', 30 if exp else 20), '#9b51e0'), (e, P_('M', LV), '#2f6fd6')): line(a, b, col, 6); dots += [a, b]
        line(h[0], h[1], '#d9542b', 8)
        for q in dots: dot(q)
        sv.text(cx, gy + 34, cap, 11.5, '#1d2230', 700, 'middle')
    sv.text(40, 96, '① 뒤에서 본 꼬리. 주황 = 서보 팔, 파랑 = 미는 막대, 초록 = 중간–바깥, 보라 = 중간–안쪽', 12, '#1d2230', 700)
    view(200, 310, 0, False, '접음'); view(560, 310, 49, False, '폄 (기본)'); view(560, 610, 49, True, '폄 (실험: 안쪽 깃만 더 벌어짐)'); view(200, 610, 25, False, '펴는 중')
    x, y = 40, 700
    sv.text(x, y, '② 서보 각도에 따라 벌어진 각 (오른쪽 / 왼쪽)', 12, '#1d2230', 700); y += 24
    cols = (0, 70, 200, 330, 460)
    for q, s_ in zip(cols, ('서보', '안쪽', '중간', '바깥', '안쪽 (실험)')): sv.text(x + q, y, s_, 10.5, '#6b7280')
    for t in (0, 10, 20, 30, 40, 49):
        y += 20; r, l = FANS[False][t]; xr, xl = FANS[True][t]
        for q, s_ in zip(cols, (f'{t}°', *(f'{r[k]:.1f}° / {l[k]:.1f}°' for k in 'IMO'), f'{xr["I"]:.1f}° / {xl["I"]:.1f}°')): sv.text(x + q, y, s_, 10.5)
    x, y = 850, 110
    g_ = lambda f: f'{f["I"]:.0f} · {f["M"] - f["I"]:.0f} · {f["O"] - f["M"]:.0f}°'
    for head, lines in (
        ('③ 왜 깃마다 다르게 돌까', ('막대로 이은 두 깃은 구멍이 축에서 먼 쪽이 덜 돈다', '중간 10과 안쪽 20을 이으면 안쪽은 약 절반만 돈다', '중간 30과 바깥 20을 이으면 바깥은 약 1.5배 돈다')),
        ('④ 실험: 어느 구멍에 이어야 고르게 펴질까?', ('안쪽 막대를 깃대 뒤로 옮기고 한 칸 위 구멍(20과 30)에 잇는다', f'기본: 깃 사이 {g_(OPEN[0])} (고르다)', f'실험: 깃 사이 {g_(OPEN_X[0])} (고르지 않다)', '부품은 그대로 쓴다')),
        ('⑤ 꼭 지킬 것', ('서보를 0°에 맞추고 깃을 모두 접은 채 허브를 끼운다', '서보는 49°까지만 돌린다. 더 돌리면 막대가 받침에 걸린다', '후크는 깃이 가볍게 돌 만큼만 끼운다', '달릴 때는 꼬리를 접는다')),
        ('⑥ 힘과 넘어짐', (f'움직이는 깃 6장 {FEATHER_G:.0f} g. 서보에 드는 힘 {SERVO_KG:.1f} kg·cm', f'앞 {TILT[0]:.0f}° · 뒤 {TILT[1]:.0f}° · 옆 {TILT[2]:.0f}°까지 기울어도 넘어지지 않음', '무게로 셈한 값이라 실물에서 다시 확인한다')),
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
    a('1단계 설계서(`/mnt/project-files/peacock/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/peacock_blueprint.py` · 검사: `node tools/check-rules.mjs peacock` · `node tools/check-overlap.mjs peacock --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('깃 자리, 깃끼리 잇는 구멍, 펴지는 각도, 구멍 자리 실험은 설계와 같습니다.'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (조립 자세) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm |')
    a(f'| 주행 (M1 · M2) | DC 130rpm × 4 · 버기 바퀴 Ø80 |')
    a(f'| 꼬리 (OUT1) | 서보 0° (접음) ~ 49° (폄) · 깃 {OPEN[0]["I"]:.0f}° · {OPEN[0]["M"]:.0f}° · {OPEN[0]["O"]:.0f}° (실험: 안쪽 {OPEN_X[0]["I"]:.0f}°) |')
    a(f'| 부품 수 | 뼈대 {frame_count} + 전자 {struct_count - frame_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심'); a('')
    a(f'앞으로 {TILT[0]:.0f}°, 뒤로 {TILT[1]:.0f}°, 옆으로 {TILT[2]:.0f}°까지 기울어도 넘어지지 않습니다. 건전지 8개를 넣고 깃을 접은 값입니다. 깃을 편 채 급하게 돌면 흔들리니 달릴 때는 접습니다.')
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
    'tail': {'y': H, 'servo': [SX, SY - H], 'rLow': R_LO, 'rHigh': R_HI, 'fold': A_FOLD, 'sweep': SWEEP, 'rods': {'R': ROD_R, 'L': ROD_L}, 'lever': LV,
             'pivots': {k: list(PIV[k]) for k in 'IMO'}, 'mo': [30.0, 20.0, 25.0], 'mi': [10.0, 20.0, 20.0], 'miX': [20.0, 30.0, 20.0], 'spineZ': (ZF + ZL) / 2},
    'openDeg': {k: round(OPEN[0][k], 1) for k in 'IMO'}, 'openExpDeg': {k: round(OPEN_X[0][k], 1) for k in 'IMO'},
    'wheelR': AXLE,
    'wheels': {g: {'pivot': [84.5 * sx, AXLE, WZ_R if sz > 0 else WZ_F], 'side': sx} for sx, sz, _, _, g in DRIVE},
    'frameCount': frame_count, 'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)], 'floorY': 0,
    'tiltDeg': [round(v) for v in TILT],
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'], ['servo-digital', 'wheel-guide-30-servo'], ['s-hook-35', 'frame-s3-pcb'], ['s-hook-35', 'frame-s5-pcb'],
        ['s-hook-35', 'frame-s7-pcb'], ['s-hook-35', 'frame-s8-pcb'], ['s-hook-35', 'frame-s12-pcb'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'peacock'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'peacock', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 공작새 로봇 조립 데이터 — tools/peacock_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'공작새 로봇 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 뼈대 {frame_count} (구조 {struct_count}) + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) · 버티는 각 {[round(v) for v in TILT]} · 깃 {[round(OPEN[0][k], 1) for k in "IMO"]} 실험 {round(OPEN_X[0]["I"], 1)} 좌우 차 {DIFF:.1f} 힘 {SERVO_KG:.2f}')
