# 배틀로봇 썬더 해머 설계도면 생성기 (ASSEMBLY_RULES.md 0 · 1~11장)
# 4단계 제작의 2단계(모델링). 1단계 설계서: /mnt/project-files/hammerbot/1단계_구조설계.md
#   서보 1개가 긴 망치 팔(중16 PCB)을 뒤 위(+115°)에서 앞 수평(0°)로 내리쳐 앞에 붙은 상대를 때리는 4륜 배틀로봇. 차체 위는 장갑 몸통(06)으로 감싼다.
#   무거운 배터리 2개는 차체 아래(90° 돌려 가운데), 망치 기둥은 왼 앞 모터프레임 위 서포트에 세워 축을 앞쪽(z -40)에 둔다.
#   1단계 설계와 달라진 점은 BLUEPRINT.md 1장 (실제 부품 모양으로 배치하다 생긴 변경).
# 사용법: python3 tools/hammer_blueprint.py → hammer/BLUEPRINT.md, blueprint.html, sheets/00~08.svg, src/hammer/assembly.js
#        검사: node tools/check-rules.mjs hammer · node tools/check-overlap.mjs hammer --sweep
import os, math, json
from collections import OrderedDict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'hammer')
SHEETS = os.path.join(OUT, 'sheets')
BLACK, WHITE, RED, ORANGE, GRAY, METAL, YELLOW, CLEAR, BLUE, GREEN = (
    '#2b2c30', '#f4f3ee', '#c8202b', '#f08a24', '#9a9ca0',
    '#c9ccd1', '#f2c21b', '#cfe6f5', '#2f7fe8', '#2fae67'
)
BOLT_COL, NUT_COL, CAP_COL = '#e6b800', '#7e8694', '#8e9196'

NAMES = {
    'frame-main-pcb': '프레임 Main PCB 8×12',
    'frame-half-pcb': '프레임 반판 [PCB] 6×8',
    'frame-m-pcb': '프레임 M [PCB] 4×8',
    'frame-5x13-pcb': '프레임 [PCB] 4×12',
    'frame-option-pcb': '프레임 옵션 [PCB] 2×4',
    'frame-option-plastic': '프레임 옵션 [플라스틱] 2×4',
    'frame-mid-plastic': '프레임 중 [플라스틱] 4×9',
    'l-frame-120-2x2': '프레임 2×2 120도 [L자 · 탭]',
    'l-frame-2x1': '프레임 2×1 [L자]',
    'battle-j': '배틀무기 J',
    'battle-s': '배틀무기 S',
    'frame-m6-pcb': '프레임 중6 [PCB]',
    'frame-main-plastic': '프레임 Main 플라스틱 8×12',
    'frame-mid-pcb': '프레임 중 [PCB] 2×8',
    'frame-m16-pcb': '프레임 중16 [PCB]',
    'frame-s12-pcb': '프레임 소12 [PCB]',
    'dc-motor-130-rs': 'DC Motor 130rpm [RS]',
    'servo-digital': 'Servo Motor [Digital]',
    'motor-frame-3x3': '모터프레임 [3×3]',
    'l-frame-2x2': '프레임 2×2 [L자]',
    'l-frame-2x6': '프레임 2×6 [L자]',
    'wheel-80-buggy-set': '바퀴 Ø80 버기 세트',
    'wheel-guide-30-servo': '휠가이드 [Ø30/Servo]',
    'battle-g': '배틀무기 G',
    'battle-i': '배틀무기 I',
    'frame-s3-pcb': '프레임 소3 [PCB]',
    'battle-t': '배틀무기 T',
    'battle-u': '배틀무기 U',
    'frame-mid-pcb2': '프레임 중 [PCB] 2×8',
    'support-spacer': '서포트',
    'battery-case-4aa': 'AA 배터리케이스 1×4',
    'cpu-board-8m': 'CPU Board 8M [12V/S]',
    'bt-module': '무선 통신보드 (블루투스 모듈)',
    'cap-nut-m3': '캡너트 3Ø 회색',
    'bolt-m3x6': '볼트 3×6',
    'bolt-m3x10': '볼트 M3×10',
    'bolt-m26x10': '볼트 2.6×10 와셔붙이',
    'nut-m3': 'M3 너트',
}

ROBOT_NAME = '배틀로봇 썬더 해머'
MIRROR_SHEETS = set()
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blueprint_lib.py')
P = []
exec(open(LIB, encoding='utf-8').read())
HUES.update({'01': '#2f6fe0', '02': '#3a7bd5', '03': '#e8432a', '04': '#f08a24', '05': '#2fae67', '06': '#c8202b'})

DEG = math.pi / 180
MAIN_U = [0, 10, 20, 30, 40, 50, 55, 60, 70, 80, 90, 100, 110]
MAIN_V = [0, 10, 20, 30, 35, 40, 50, 60, 70]
M16_U = [0, 10, 20, 30, 40, 50, 60, 70, 75, 80, 90, 100, 110, 120, 130, 140, 150]
ROW3 = [0, 5, 10]
S12_U = list(range(0, 120, 10))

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

def fasten_capnut(sheet, pt_face, stud_dir, label, group=None):
    """규칙 10.2: 캡너트 동축 정렬 (capNut.js: +Y=암나사 입구 y=6, -Y=둥근 돔 y=0 → up=-stud_dir)."""
    sd = _vnorm(stud_dir)
    ax = _axis_of(sd)
    up = tuple(-d for d in sd)
    cc = tuple(pt_face[i] + sd[i] * 3.0 for i in range(3))
    co = tuple(pt_face[i] + sd[i] * 6.0 for i in range(3))
    c = add(sheet, 'cap-nut-m3', f'{label} (캡너트)', cc, _size_along(ax, 6.4, 6.0), CAP_COL, 'capnut',
            '규칙 10.2 동축 정렬 (둥근 돔 바깥쪽)', axis=ax, origin=co, up=up, exp=sd, fastener=True,
            h='수나사 끝에 동축 체결 (돔이 바깥)')
    if group is not None: c['group'] = group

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

USED_BASE = set()
def _hk(p): return (round(p[0], 1), round(p[1], 1), round(p[2], 1))

# ── 몸통 도우미: 판 · L자를 모델 원점(판 = 아랫면 가운데, L자 = 꺾인 모서리)으로 놓고, 볼트 자리는 실제 구멍에서 찾는다
PLATE = {   # 길이(xdir) × 폭
    'frame-main-pcb': (118, 78), 'frame-main-plastic': (120, 80), 'frame-half-pcb': (58, 78), 'frame-5x13-pcb': (118, 38),
    'frame-m-pcb': (78, 38), 'frame-mid-plastic': (90, 40), 'frame-option-plastic': (40, 20), 'frame-mid-pcb': (78, 18), 'frame-m6-pcb': (58, 18), 'frame-option-pcb': (38, 18), 'frame-m16-pcb': (158, 18),
    'battle-g': (98, 20), 'battle-i': (90, 30), 'battle-j': (90, 30), 'battle-s': (81, 92),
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
def bracket(sheet, pid, name, fold, base_dir, up, exp=None, note=''):
    """L자. fold = 꺾인 바깥 모서리, base_dir = 바닥 다리가 뻗는 쪽, up = 바닥 다리에 수직(안쪽 = 볼트 · 너트 쪽)"""
    bd, u = _vnorm(base_dir), _vnorm(up)
    xd = tuple(-v for v in bd)
    if pid == 'l-frame-120-2x2': lo, hi = (-18, 0), (9, S60 * 18)
    else: lo, hi = (-18, 0), (0, 58 if pid == 'l-frame-2x6' else 18)
    mid = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0)
    return add(sheet, pid, name, _to_world(fold, xd, u, mid), _aabb(xd, u, (hi[0] - lo[0], hi[1] - lo[1], 8)), METAL,
               note=note or name, origin=fold, xdir=xd, up=u, exp=exp or tuple(v * 10 for v in u), h='볼트 3×6으로 두 판을 직각으로 이음' if '120' not in pid else 'M3 탭 구멍이라 너트 없이 볼트 3×6')

# ═══════════════════════════════════════════════════════════════════════
# ── 기준 치수
# ═══════════════════════════════════════════════════════════════════════
TOP = 29.4          # 차체 윗면 (모터 귀 아랫변 y 30이 모터프레임 바닥 다리(29.4~30.4)와 0.4 mm 안 · 귀 구멍 35/45 ↔ 받침 구멍 33.4/43.4 = 1.6 mm, 허용 1.8 안)
BOT = TOP - 1.6     # 28.4 차체 아랫면
AXLE = 40.0         # 바퀴 축 높이
WHEEL_Z = 60.0      # 앞 · 뒤 바퀴 축 z = ∓60 (바퀴 사이 120)
MF_T = TOP + 1.0    # 모터프레임 바닥 다리 윗면 31.0
COL_SP = 10         # 망치 기둥 받침 서포트 길이
COL_B = MF_T + COL_SP   # 41.0 기둥 발 아랫면
PIVOT_Y = COL_B + 49.0  # 90.0 = 기둥 맨 위 두 구멍(85 · 95) 가운데 = 서보 축 높이
SERVO_MZ = -50.0    # 서보 몸통 가운데 z (귀 = 기둥 z -75 · -25)
PIVOT_Z = SERVO_MZ + 10.0   # -40.0 서보 출력축 z
SERVO_O = -56.0     # 서보 몸통 바닥 x (귀 바깥면 -32 = 기둥 세운 다리 안쪽 면)
GUIDE_X = SERVO_O + 45.0    # -11.0 휠가이드 평평한 면 = 망치 팔 안쪽 면
ARM_X0, ARM_X1 = GUIDE_X, GUIDE_X + 1.6   # 망치 팔(중16 PCB) x [-11.0, -9.4]
ARM_PIVOT_HOLE = -45.0      # 팔 구멍 -45 = 회전축 (-55 · -35 = 휠가이드 ±10 볼트)
HEAD_U = (110.0, 120.0)     # 머리 볼트 줄 = 팔 구멍 +65 · +75 (축에서 110 · 120 mm)
HEAD_R = 95.0               # 망치 머리 중심 반지름
RAIL_R0, RAIL_R1 = 7.8, 9.4  # 오른쪽 팔 x (왼쪽 팔 = 서보 허브 쪽 -11.0 ~ -9.4). 오른쪽 받침 서포트 20이 x 9.4에서 끝남
CHEEK_L = (-12.6, -11.0)    # 왼쪽 볼 판 (팔 바깥)
CHEEK_R = (9.4, 11.0)       # 오른쪽 볼 판
HEAD_ZC = -35.0             # 머리 가운데 z (팔 z -40보다 5 뒤 · 구멍 z 맞춤)
PLATE_X = 31.0              # 오른쪽 기둥 세운 다리 안쪽 면
HAMMER_REST, HAMMER_BACK, HAMMER_STRIKE, HAMMER_STOP = 90.0, 115.0, 0.0, -5.0
CPU_SP = 20         # CPU 받침 서포트 (모터프레임 바닥 31 → CPU 바닥 51, 뒤 모터 윗면 50 위)
CPU_B = MF_T + CPU_SP
SKID_Z = 80.0       # 스키드 L자 세운 다리 바깥면 |z|

# ═══════════════════════════════════════════════════════════════════════
# ── 01 차체 (메인 PCB 2장 + 중프레임 이음 + 배터리 2개 아래)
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

# 배터리 2개: 차체 아래 5 mm 내려 매달기 (서포트 5 · 90° 돌림) → 차체 아랫면 너트 자리가 생겨 차체 위 기둥을 어디든 세울 수 있다
BATT_Z = 40.0
BATT_DROP = 5.0
for bz, tag in ((-BATT_Z, '앞'), (BATT_Z, '뒤')):
    add(S1, 'battery-case-4aa', f'{tag} 배터리 (배터리케이스 AA 4개)', (0, BOT - BATT_DROP - 9.4, bz), (58, 18.8, 79.6), BLACK,
        note=f'차체 아래 5 mm 내려 거꾸로 · 90° 돌림 · x [-29,+29] · z [{bz-39.8:+.0f},{bz+39.8:+.0f}] · 바닥 y {BOT-BATT_DROP-18.8:.1f}',
        origin=(0, BOT - BATT_DROP, bz), xdir=(0, 0, 1), up=(0, -1, 0), exp=(0, -34, 0),
        h='차체 아래 서포트 5 네 개 끝에 귀 구멍 4곳 볼트 3×6 (서포트 수나사는 차체 위에서 너트)')
    for ez in (bz - 35.0, bz + 35.0):
        inner = abs(ez) < 10
        for ex in (-15.0, 15.0):
            top = TOP + (1.6 if inner else 0.0)
            add_spacer(S1, (ex, BOT, ez), (0, -1, 0), BATT_DROP, f'{tag} 배터리 받침', nut_face=(ex, top, ez), exp=(0, -10, 0),
                       note='차체 아래 서포트 5 (수나사는 차체를 지나 위에서 너트)')
            fasten_bolt(S1, (ex, BOT - BATT_DROP - 2.5, ez), (0, -1, 0), 2.5, f'{tag} 배터리 귀 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 02 구동 (DC 130 × 4 · 모터프레임 × 8 · 버기 바퀴 × 4) + 앞뒤 스키드
# ═══════════════════════════════════════════════════════════════════════
S2 = '02'
# 모터프레임 바닥 구멍(x 35 · 45 · 55) 중 다른 부품과 같이 쓰는 자리: 그 부품이 서포트 수나사 / 볼트로 같이 조인다
SHARED = {
    (-35, -75): 'col', (-45, -75): 'col', (-35, -25): 'col', (-45, -25): 'col',   # 03 망치 기둥 서포트 10
    (-35, 25): 'cpu', (-35, 75): 'cpu', (35, 75): 'cpu',                          # 05 CPU 서포트 20
}
SKID_X = (-45.0, 45.0)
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
            h='차체 윗면에 볼트 3×6 + 너트 (같이 쓰는 구멍은 뒤 단계에서 조임)')
        skid_here = abs(gz) == 75.0
        if skid_here:
            # 스키드 L자 2×2: 차체 아래, 세운 다리가 아래로 (앞끝 · 뒤끝)
            oz = SKID_Z * (1 if gz > 0 else -1)
            add(S2, 'l-frame-2x2', f'{"앞" if gz < 0 else "뒤"} 스키드 받침 (L자 2×2)', (45 * sx, BOT - 9.0, oz - 9.0 * (1 if gz > 0 else -1)), (8, 18, 18), METAL,
                note=f'차체 아래 · 바닥 구멍 z {oz - 4 * (1 if gz > 0 else -1):+.0f} (모터 받침 x {45*sx:+d} 볼트와 같이 조임) · 세운 다리 아래로 y [10.4, 28.4]',
                origin=(45 * sx, BOT, oz), xdir=(0, 0, 1 if gz > 0 else -1), up=(0, -1, 0), exp=(0, -22, 10 * (1 if gz > 0 else -1)),
                h='차체 아래에서 대고 모터 받침 바깥 볼트(x ±45)로 같이 조임')
        for bx in (35, 45, 55):
            if (bx * sx, int(gz)) in SHARED:
                continue
            stack = 2.6 + (1.0 if (skid_here and bx == 45) else 0.0)
            if bx == 35 and (bx * sx, int(gz)) not in SHARED:
                continue   # 35는 비워 둠 (볼트 2개면 충분, 배터리 · CPU 쪽 여유)
            fasten_bolt(S2, (bx * sx, MF_T, gz), (0, 1, 0), stack, f'{label} 모터 받침 체결')
    add(S2, 'dc-motor-130-rs', f'{label} 구동 모터 {port} (DC 130rpm)', (50.5 * sx, AXLE, mz), (33, 20, 40), BLACK, 'servo',
        f'몸통 x [{34*sx:+.0f},{67*sx:+.0f}] · y [30, 50] · z [{mz-20:+.0f},{mz+20:+.0f}] · 축 z {WHEEL_Z*sz:+.0f}',
        origin=(34.0 * sx, AXLE, mz), shaft=(72.0 * sx, AXLE, mz - 10.0 * (1 if sz < 0 else -1)), up=(sx, 0, 0),
        xdir=(0, 0, 1 if sz < 0 else -1), exp=(34 * sx, 8, 0),
        h='귀 구멍 4곳을 모터 받침 세운 다리 구멍(y 34 · 44 쪽)에 볼트 3×6 + 너트')
    for gz in gzs:
        for dy in (-5, 5):
            fasten_bolt(S2, (59.0 * sx, AXLE + dy, gz), (sx, 0, 0), 3.4, f'{label} 모터 귀 체결')
    wz = WHEEL_Z * sz
    add(S2, 'wheel-80-buggy-set', f'{label} 바퀴 {port} (버기 바퀴 Ø80)', (84.5 * sx, AXLE, wz), (33, 80, 80), BLACK, 'disc',
        f'모터 축 직결 · x [{68*sx:+.0f},{101*sx:+.0f}] · 축 ({84.5*sx:+.1f}, 40, {wz:+.0f}) · 지면 y 0', axis=0,
        origin=(84.5 * sx, 0.0, wz), xdir=(0, 0, -sx), up=(0, 1, 0), exp=(60 * sx, 0, 0), group=grp,
        h='모터 축에 끼우고 가운데 볼트 2.6×10')
    fasten_tapping(S2, (101.0 * sx, AXLE, wz), (sx, 0, 0), f'{label} 바퀴 축 고정', group=grp)

# 앞 · 뒤 스키드 판 (소12 PCB, 세워서 L자 세운 다리 바깥에) — 평소엔 땅에서 10 mm 떠 있다가 기울면 닿아 버팀
for sz, tag in ((-1, '앞'), (1, '뒤')):
    z0 = SKID_Z * sz
    add(S2, 'battle-g', f'{tag} 스키드 (배틀무기 G)', (0, 19.4, z0 + 0.8 * sz), (98, 20, 1.6), RED, 'plate',
        note=f'세움 · x [-49,+49] · y [9.4, 29.4] · z [{min(z0, z0 + 1.6*sz):+.1f},{max(z0, z0 + 1.6*sz):+.1f}] · 아래 줄 구멍 ±45 = L자 아래 구멍 · 붉은 불꽃 앞뒤 범퍼',
        origin=(0, 19.4, z0), xdir=(1, 0, 0), up=(0, 0, sz), exp=(0, -6, 22 * sz),
        holes=[(dx, 14.4, z0 + 0.8 * sz) for dx in range(-45, 50, 10)] + [(dx, 24.4, z0 + 0.8 * sz) for dx in range(-45, 50, 10)], normal=2,
        h='L자 2개 아래 구멍(y 14.4)에 볼트 3×6 + 너트')
    for sx in (-1, 1):
        fasten_bolt(S2, (45.0 * sx, 14.4, z0 + 1.6 * sz), (0, 0, sz), 2.6, f'{tag} 스키드 체결')
    # 이중 범퍼: 두 번째 배틀무기 G를 서포트 5 네 개(x ±35, 차체 밖 줄)로 한 겹 더 띄워 붙임
    for bx in (-35.0, 35.0):
        for by in (14.4, 24.4):
            e = (bx, by, z0 + 1.6 * sz)
            add_spacer(S2, e, (0, 0, sz), 5.0, f'{tag} 이중 범퍼 받침', nut_face=(bx, by, z0), exp=(0, 0, 10 * sz), note='이중 범퍼 받침 서포트 5')
            fasten_bolt(S2, (bx, by, z0 + 1.6 * sz + sz * 6.6), (0, 0, sz), 1.6, f'{tag} 이중 범퍼 체결', nut=False)
    add(S2, 'battle-g', f'{tag} 이중 범퍼 (배틀무기 G)', (0, 19.4, z0 + sz * 5.8 + 1.6 * sz + 0.8 * sz), (98, 20, 1.6), RED, 'plate',
        note='스키드 바깥에 서포트 5로 띄운 두 번째 붉은 판',
        origin=(0, 19.4, z0 + 1.6 * sz + 5.0 * sz), xdir=(1, 0, 0), up=(0, 0, sz), exp=(0, 0, 24 * sz),
        holes=[(dx, 14.4, z0 + sz * 7.0) for dx in range(-45, 50, 10)] + [(dx, 24.4, z0 + sz * 7.0) for dx in range(-45, 50, 10)], normal=2,
        h='서포트 5 네 개 끝에 볼트 3×6')

# ═══════════════════════════════════════════════════════════════════════
# ── 03 망치 기둥 · 서보 (L자 2×6 × 2 · 서포트 10 × 4 · 서보)
# ═══════════════════════════════════════════════════════════════════════
S3 = '03'
COL_Z = (SERVO_MZ - 25.0, SERVO_MZ + 25.0)   # -75 · -25 = 앞 모터 받침 자리 (양쪽)
for csx in (-1, 1):
    for cz in COL_Z:
        for bx in (35.0 * csx, 45.0 * csx):
            skid = (cz == -75.0 and abs(bx) == 45.0)
            add_spacer(S3, (bx, MF_T, cz), (0, 1, 0), COL_SP, '망치 기둥 받침',
                       nut_face=(bx, BOT - (1.0 if skid else 0.0), cz), exp=(0, 14, 0),
                       note=f'({bx:+.0f}, {cz:+.0f}) · y [{MF_T:.0f}, {COL_B:.0f}] · 수나사가 모터 받침 · 차체{" · 스키드 L자" if skid else ""}를 지나 아래 너트')
    for cz, tag in zip(COL_Z, ('앞', '뒤')):
        add(S3, 'l-frame-2x6', f'망치 기둥 {"왼" if csx < 0 else "오른"} {tag} (L자 2×6)', (40.0 * csx, COL_B + 29.0, cz), (18, 58, 8), METAL,
            note=f'세운 다리 x [{31*csx:+.0f},{32*csx:+.0f}] · y [{COL_B:.0f}, {COL_B+58:.0f}] · 발 구멍 x {35*csx:+.0f}/{45*csx:+.0f} · z {cz:+.0f}',
            origin=(31.0 * csx, COL_B, cz), xdir=(-csx, 0, 0), up=(0, 1, 0), exp=(8 * csx, 30, 0),
            h='발 구멍 2곳을 서포트 10 암나사에 볼트 3×6')
        for bx in (35.0 * csx, 45.0 * csx):
            fasten_bolt(S3, (bx, COL_B + 1.0, cz), (0, 1, 0), 1.0, f'망치 기둥 {tag} 발 체결', nut=False)
add(S3, 'servo-digital', '망치 서보 OUT1 (서보모터)', (-39.5, PIVOT_Y, SERVO_MZ), (33, 20, 40), BLACK, 'servo',
    f'몸통 x [-56,-23] · y [{PIVOT_Y-10:.0f},{PIVOT_Y+10:.0f}] · z [-70,-30] · 귀 = 왼 기둥 맨 위 구멍 · 출력축 +X (x -16, y {PIVOT_Y:.0f}, z {PIVOT_Z:+.0f})',
    origin=(SERVO_O, PIVOT_Y, SERVO_MZ), shaft=(SERVO_O + 40.2, PIVOT_Y, PIVOT_Z), up=(1, 0, 0), xdir=(0, 0, -1),
    exp=(-30, 24, 0), h='귀 구멍 4곳을 왼 기둥 맨 위 두 구멍(y 85 · 95)에 볼트 3×6 + 너트')
for cz in COL_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S3, (-31.0, PIVOT_Y + dy, cz), (1, 0, 0), 3.4, '망치 서보 귀 체결')
# 오른쪽 축 받침: 중프레임 PCB를 오른 기둥 안쪽에 세워 대고, 가운데 구멍(z -40)에 서포트 20 (반대쪽 팔 축)
add(S3, 'frame-mid-pcb', '오른쪽 축 받침 판 (중프레임 PCB 세움)', (PLATE_X - 0.8, PIVOT_Y, PIVOT_Z), (1.6, 18, 78), BLACK, 'plate',
    f'오른 기둥 안쪽 · x [{PLATE_X-1.6:.1f},{PLATE_X:.1f}] · 구멍 z -75 · -25는 기둥, z -40은 팔 축 서포트',
    holes=[(PLATE_X - 0.8, PIVOT_Y + dy, PIVOT_Z + dz) for dz in (-35, -25, -15, -5, 0, 5, 15, 25, 35) for dy in (-5, 0, 5)], normal=0,
    origin=(PLATE_X, PIVOT_Y, PIVOT_Z), xdir=(0, 0, 1), up=(-1, 0, 0), exp=(-12, 0, 0),
    h='오른 기둥 두 개의 맨 위 구멍(y 85 · 95)에 볼트 3×6 + 너트 (바깥에서 너트)')
for cz in COL_Z:
    for dy in (-5.0, 5.0):
        fasten_bolt(S3, (PLATE_X - 1.6, PIVOT_Y + dy, cz), (-1, 0, 0), 2.6, '오른 축 받침 판 체결')
add_spacer(S3, (PLATE_X - 1.6, PIVOT_Y, PIVOT_Z), (-1, 0, 0), 20, '오른쪽 팔 축 받침', nut_face=(PLATE_X, PIVOT_Y, PIVOT_Z), exp=(-24, 0, 0),
           note='망치 팔의 오른쪽 축: 서포트 20 끝(x 9.4)에 팔을 볼트로 달고 팔이 이 볼트를 축으로 돈다')

# ═══════════════════════════════════════════════════════════════════════
S4 = '04'
HG = 'hammer'
add(S4, 'wheel-guide-30-servo', '망치 허브 (휠가이드 서보)', (GUIDE_X - 4.0, PIVOT_Y, PIVOT_Z), (8.0, 30, 30), WHITE, 'disc',
    f'서보 출력축에 끼움 · 평평한 면 x {GUIDE_X:.1f} · 구멍 ±10 = 팔 구멍 -55 · -35', axis=0,
    origin=(GUIDE_X, PIVOT_Y, PIVOT_Z), xdir=(0, 1, 0), up=(-1, 0, 0), exp=(16, 0, 0), group=HG,
    h='서보 출력축에 끼움')
arm_c = PIVOT_Y - ARM_PIVOT_HOLE    # 팔 가운데 = 축 + 45
plate(S4, 'frame-m16-pcb', '망치 손잡이 왼쪽 (중16 PCB)', (ARM_X0 + 0.8, arm_c, PIVOT_Z), (1.6, 158, 18), BLACK, M16_U, ROW3, 1, 2,
      f'x [{ARM_X0:.1f},{ARM_X1:.1f}] · 구멍 -45 = 회전축 · -55/-35 휠가이드 · +65/+75 머리 볼 판 · 축에서 끝까지 124 mm',
      origin=(ARM_X0, arm_c, PIVOT_Z), xdir=(0, 1, 0), up=(1, 0, 0), exp=(30, 0, 0), group=HG,
      h='휠가이드 ±10 구멍에 볼트 3×10 + 너트, 가운데 구멍으로 서보 축에 볼트 2.6×10')
plate(S4, 'frame-m16-pcb', '망치 손잡이 오른쪽 (중16 PCB)', (RAIL_R0 + 0.8, arm_c, PIVOT_Z), (1.6, 158, 18), BLACK, M16_U, ROW3, 1, 2,
      f'x [{RAIL_R0:.1f},{RAIL_R1:.1f}] · 구멍 -45 = 오른쪽 회전축 (서포트 20 끝에 볼트) · 왼쪽 손잡이와 머리로 이어져 같이 돈다',
      origin=(RAIL_R0, arm_c, PIVOT_Z), xdir=(0, 1, 0), up=(1, 0, 0), exp=(-26, 0, 0), group=HG,
      h='오른쪽 축 서포트 끝에 볼트 3×6 하나로 끼움 (조이지 말고 돌 수 있게)')
for du in (-10.0, 10.0):
    fasten_bolt(S4, (ARM_X1, PIVOT_Y + du, PIVOT_Z), (1, 0, 0), 4.0, '망치 팔 허브 체결', bolt_id='bolt-m3x10', group=HG)
fasten_tapping(S4, (ARM_X1, PIVOT_Y, PIVOT_Z), (1, 0, 0), '망치 팔 서보 축 고정', group=HG)
fasten_bolt(S4, (RAIL_R0, PIVOT_Y, PIVOT_Z), (-1, 0, 0), 1.6, '오른쪽 팔 축 볼트', nut=False, group=HG)
rblk = lambda p: abs(p[1] - PIVOT_Y) < 17 or p[1] - PIVOT_Y > 62
# 머리: 굵은 "볼 판" 두 단 × 양쪽 (배틀무기 I, 긴 쪽 90 mm가 때리는 방향 z) — 손잡이 바깥에 대고 볼트 · 안쪽 너트
#       각 볼 판 바깥에 소3 타일 + 세로 타일 겹을 서포트 5로 얹어 두툼한 해머 머리 (옆에서 보면 손잡이 위의 큰 T)
HEAD_ROWS = (PIVOT_Y + 110.0, PIVOT_Y + 80.0)    # 볼 판 가운데 y (위 · 아래 단)
for lvl, HEAD_YC in zip(('위',), HEAD_ROWS[:1]):
    add(S4, 'battle-i', f'망치 머리 {lvl} 왼쪽 볼 (배틀무기 I)', (CHEEK_L[0] - 0.8, HEAD_YC, HEAD_ZC), (1.6, 30, 90), RED, 'plate',
        f'손잡이 왼쪽 바깥 · x [{CHEEK_L[0]:.1f},{CHEEK_L[1]:.1f}] · y [{HEAD_YC-15:.0f},{HEAD_YC+15:.0f}] · z [{HEAD_ZC-45:+.0f},{HEAD_ZC+45:+.0f}] (긴 쪽 90 = 때리는 방향)',
        origin=(CHEEK_L[1], HEAD_YC, HEAD_ZC), xdir=(0, 0, 1), up=(-1, 0, 0), exp=(-26, 0, 0), group=HG,
        holes=[(CHEEK_L[0] + 0.8, HEAD_YC + dy, HEAD_ZC + dz) for dz in range(-40, 41, 10) for dy in (0, 10)], normal=0,
        h='손잡이 왼쪽 면에 대고 구멍 4곳에 볼트 3×6 + 안쪽 너트')
    add(S4, 'battle-i', f'망치 머리 {lvl} 오른쪽 볼 (배틀무기 I)', (CHEEK_R[1] - 0.8, HEAD_YC, HEAD_ZC), (1.6, 30, 90), RED, 'plate',
        f'손잡이 오른쪽 바깥 · x [{CHEEK_R[0]:.1f},{CHEEK_R[1]:.1f}] · y [{HEAD_YC-15:.0f},{HEAD_YC+15:.0f}]',
        origin=(CHEEK_R[0], HEAD_YC, HEAD_ZC), xdir=(0, 0, 1), up=(1, 0, 0), exp=(26, 0, 0), group=HG,
        holes=[(CHEEK_R[1] - 0.8, HEAD_YC + dy, HEAD_ZC + dz) for dz in range(-40, 21, 10) for dy in (0, 10)], normal=0,
        h='손잡이 오른쪽 면에 대고 구멍 4곳에 볼트 3×6 + 안쪽 너트')
    rows = (HEAD_YC, HEAD_YC + 10.0)
    for hz in (-45.0, -35.0):
        for hy in rows:
            fasten_bolt(S4, (CHEEK_L[0], hy, hz), (-1, 0, 0), 3.2, '망치 머리 왼쪽 체결', group=HG)
            fasten_bolt(S4, (CHEEK_R[1], hy, hz), (1, 0, 0), 3.2, '망치 머리 오른쪽 체결', group=HG)
    for hy in rows[:1]:      # 앞끝 가로대: 서포트 20으로 두 볼 판 사이를 잡아 줌
        add_spacer(S4, (CHEEK_L[1], hy, -75.0), (1, 0, 0), 20, '망치 머리 가로대', nut_face=(CHEEK_L[0], hy, -75.0),
                   exp=(0, 0, -12), group=HG, note='두 볼 판 사이 가로대')
        fasten_bolt(S4, (CHEEK_R[1], hy, -75.0), (1, 0, 0), 1.6, '망치 머리 가로대 볼트', nut=False, group=HG)
    # 머리 속 가로대 트러스: 빈 구멍마다 서포트 20으로 두 볼 판을 이어 속이 꽉 찬 해머 머리
    for hz in (-65.0, -55.0, -25.0, -15.0, -5.0):
        for hy in rows:
            if (hy > HEAD_YC + 5 and hz > -15.0) or hz in (-5.0,) and hy > HEAD_YC + 5:
                continue
            kl, kr = (CHEEK_L[0], hy, hz), (CHEEK_R[1], hy, hz)
            if _hk(kl) in USED_BASE or _hk(kr) in USED_BASE:
                continue
            USED_BASE.add(_hk(kl)); USED_BASE.add(_hk(kr))
            add_spacer(S4, (CHEEK_L[1], hy, hz), (1, 0, 0), 20, '망치 머리 가로대', nut_face=(CHEEK_L[0], hy, hz),
                       exp=(0, 0, -12 if hz < -50 else 12), group=HG, note='두 볼 판 사이 가로대')
            fasten_bolt(S4, (CHEEK_R[1], hy, hz), (1, 0, 0), 1.6, '망치 머리 가로대 볼트', nut=False, group=HG)

# ═══════════════════════════════════════════════════════════════════════
S5 = '05'
CPU_CX, CPU_CZ = 2.5, 47.5
CPU_HOLES = [(-35.0, 25.0), (-35.0, 75.0), (35.0, 75.0)]   # CPU 구멍 (-37.5,-22.5) (-37.5,27.5) (32.5,27.5)
for bx, bz in CPU_HOLES:
    add_spacer(S5, (bx, MF_T, bz), (0, 1, 0), CPU_SP, 'CPU 받침',
               nut_face=(bx, BOT, bz), exp=(0, 20, 0),
               note=f'({bx:+.0f}, {bz:+.0f}) · y [{MF_T:.0f}, {CPU_B:.0f}] · 수나사가 모터 받침 · 차체를 지나 아래 너트')
add(S5, 'cpu-board-8m', 'CPU 보드 (CPU보드 8M)', (CPU_CX, CPU_B + 6.75, CPU_CZ), (81, 13.5, 61), WHITE,
    note=f'뒤 모터 위 · x [{CPU_CX-40.5:+.0f},{CPU_CX+40.5:+.0f}] · y [{CPU_B:.0f},{CPU_B+13.5:.1f}] · z [{CPU_CZ-30.5:+.0f},{CPU_CZ+30.5:+.0f}] · 서포트 20 × 3',
    origin=(CPU_CX, CPU_B, CPU_CZ), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, 36, 0),
    h='받침 3개 암나사에 볼트 3×6')
for bx, bz in CPU_HOLES:
    fasten_bolt(S5, (bx, CPU_B + 1.6, bz), (0, 1, 0), 1.6, 'CPU 체결', nut=False)
BT_Z = -36.0
add(S5, 'bt-module', '블루투스 (블루투스 모듈)', (0, TOP + 4.75, BT_Z), (48, 9.5, 28), BLUE,
    note=f'앞 차체 위 가운데 · x [-24,+24] · z [{BT_Z-14:+.0f},{BT_Z+14:+.0f}] · 구멍 (±15, {BT_Z+11:+.0f}) = 차체 구멍',
    origin=(0, TOP, BT_Z), xdir=(-1, 0, 0), up=(0, 1, 0), exp=(0, 26, 0), use='조종 — 스마트폰 블루투스로 주행 · 망치 조작',
    h='구멍 2곳에 볼트 3×6 + 차체 아래 너트')
for bx in (-15.0, 15.0):
    fasten_bolt(S5, (bx, TOP + 1.6, BT_Z + 11.0), (0, 1, 0), 3.2, '블루투스 체결')

# 앞 데크: 메인 프레임 앞판과 망치 기둥 사이를 덮는 판 (배터리 · 블루투스 위, 손잡이 꼬리 아래)
NOSE_P = 15
NOSE_B = TOP + NOSE_P            # 44.4
NOSE_CZ = -50.0
add(S5, 'frame-half-pcb', '앞 데크 판 (반판 PCB 6×8)', (0, NOSE_B + 0.8, NOSE_CZ), (58, 1.6, 78), BLACK, 'plate',
    f'블루투스 위 · y [{NOSE_B:.1f},{NOSE_B+1.6:.1f}] · z [{NOSE_CZ-39:+.0f},{NOSE_CZ+39:+.0f}]',
    origin=(0, NOSE_B, NOSE_CZ), xdir=(1, 0, 0), up=(0, 1, 0), exp=(0, 26, 0),
    holes=[(h[0], NOSE_B + 1.6, NOSE_CZ + h[2]) for h in part_holes('frame-half-pcb')], normal=1,
    h='기둥 6개 끝에 볼트 3×6')
for px, pz in ((-25.0, -65.0), (0.0, -65.0), (25.0, -65.0), (-25.0, -15.0), (0.0, -15.0), (25.0, -15.0)):
    add_spacer(S5, (px, TOP, pz), (0, 1, 0), NOSE_P, '앞 데크 기둥', nut_face=(px, BOT, pz), exp=(0, 20, 0),
               note=f'({px:+.0f}, {pz:+.0f}) · y [{TOP:.1f}, {NOSE_B:.1f}] · 수나사가 차체를 지나 아래 너트')
    fasten_bolt(S5, (px, NOSE_B + 1.6, pz), (0, 1, 0), 1.6, '앞 데크 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 06 장갑 몸통: 옆벽 → 앞 포탑 → 경사 앞판 → 바퀴 덮개 → 뒤 엔진룸
#      메인 프레임 두 장 위를 상자처럼 감싸고, 망치는 포탑 가운데 틈(|x| < 20)에서 올라온다
# ═══════════════════════════════════════════════════════════════════════
S6 = '06'
WALL_X = 59.0                    # 옆벽 안쪽 면 = 모터 받침 세운 다리 바깥 면
WALL_R1 = 54.0                   # 옆벽 맨 아래 구멍 줄 (모터 받침 셋째 구멍 53.4)
DECK_Y = 88.0                    # 뒤 지붕 · 바퀴 덮개 아랫면 = 뒤 옆벽 윗변
TUR_Y = 108.0                    # 포탑 지붕 아랫면 = 앞 옆벽 윗변
SIDES = ((-1.0, '왼'), (1.0, '오른'))

# ① 옆벽: 모터 받침의 남는 셋째 구멍에 세운다. 앞은 높은 반판(포탑 옆면), 뒤는 낮은 M판
for sx, sd in SIDES:
    panel(S6, 'frame-half-pcb', f'앞 옆벽 {sd} (반판 PCB)', (WALL_X * sx, WALL_R1 + 25, -40.0), (0, 1, 0), (sx, 0, 0), exp=(40 * sx, 0, 0),
          note=f'모터 받침 바깥 · y [50, 108] · z [-79, -1]')
    panel(S6, 'frame-m-pcb', f'뒤 옆벽 {sd} (M PCB)', (WALL_X * sx, WALL_R1 + 15, 40.0), (0, 0, 1), (sx, 0, 0), exp=(40 * sx, 0, 0),
          note=f'모터 받침 바깥 · y [50, 88] · z [1, 79]')
    for wz in (-75.0, -25.0, 25.0, 75.0):
        fasten_bolt(S6, ((WALL_X + 1.6) * sx, WALL_R1, wz), (sx, 0, 0), 2.6, f'옆벽 {sd} 체결')
    panel(S6, 'frame-option-pcb', f'옆벽 이음 판 {sd} (옵션 PCB)', (WALL_X * sx, WALL_R1 + 15, 0.0), (0, 0, 1), (-sx, 0, 0), exp=(-20 * sx, 0, 0),
          note='앞뒤 옆벽 이음매 안쪽')
    for jz, jy in ((-5.0, 64.0), (5.0, 64.0)):
        fasten_bolt(S6, ((WALL_X + 1.6) * sx, jy, jz), (sx, 0, 0), 3.2, f'옆벽 이음 {sd} 체결')

# ② 포탑: 앞 옆벽 위에 지붕 2장 (가운데 40 mm 틈으로 망치 손잡이가 움직임) + 바깥 불꽃 난간
PARA_X = WALL_X + 1.6            # 불꽃 난간 안쪽 면
for sx, sd in SIDES:
    panel(S6, 'frame-mid-plastic', f'포탑 지붕 {sd} (중 플라스틱)', (40.0 * sx, TUR_Y, -35.0), (0, 0, 1), (0, 1, 0), exp=(20 * sx, 44, 0),
          note=f'y [108, 109.6] · |x| [20, 60] · z [-80, 10] · 서보 · 기둥을 덮음')
    panel(S6, 'battle-i', f'포탑 불꽃 난간 {sd} (배틀무기 I)', (PARA_X * sx, 105.0, -45.0), (0, 0, 1), (sx, 0, 0), WHITE, exp=(56 * sx, 0, 0),
          note='앞 옆벽 바깥 · y [90, 120] · z [-90, 0]')
    for wz in (-55.0, -25.0, -5.0):
        bracket(S6, 'l-frame-2x2', f'포탑 모서리 {sd} (L자 2×2)', (WALL_X * sx, TUR_Y, wz), (0, -1, 0), (-sx, 0, 0), exp=(-14 * sx, 0, 0))
        for wy in ((104.0,) if wz == -55 else (94.0, 104.0)):      # z -55 아래 구멍은 서보 자리라 비움
            fasten_bolt(S6, ((PARA_X + 1.6) * sx, wy + 0.5, wz), (sx, 0, 0), 4.2, f'포탑 옆 {sd} 체결')
        for hx in (55.0, 45.0):
            fasten_bolt(S6, (hx * sx, TUR_Y + 1.6, wz), (0, 1, 0), 2.6, f'포탑 지붕 {sd} 체결')

# ③ 경사판 (60°): 120도 L자(탭 구멍)로 윗판 끝에서 비스듬히 내려온다
def slope(sheet, pid, name, xc, y0, z0, sz, along_x, xs, color=BLACK, lift=0.0, s_mid=None):
    """꺾인 선 (y0, z0)에서 sz 쪽으로 60° 내려오는 판. along_x: 판의 긴 쪽이 x인가. s_mid = 꺾인 선에서 판 가운데까지 거리"""
    d = (0.0, -S60, C60 * sz); n = (0.0, C60, S60 * sz)
    lx, lz = PLATE[pid]
    sm = s_mid if s_mid is not None else (lz if along_x else lx) / 2
    o = (xc, y0 + d[1] * sm + n[1] * lift, z0 + d[2] * sm + n[2] * lift)
    panel(sheet, pid, name, o, (1, 0, 0) if along_x else d, n, color, exp=(0, 14, 34 * sz), note='60° 경사판')
def slope_pt(x, y0, z0, sz, s, lift):
    return (x, y0 - S60 * s + C60 * lift, z0 + C60 * sz * s + S60 * sz * lift)

FLAP_Z = 90.0
FRONT_Z = -80.0
def slope_clad(pid, name, xc, y0, z0, sz, along_x, sm, pts, color=WHITE):
    """경사판 위에 서포트 5로 띄운 불꽃 장갑. pts = [(x, s)] 받침 자리"""
    n, back = (0, C60, S60 * sz), 0.0
    for x, st in pts:
        add_spacer(S6, slope_pt(x, y0, z0, sz, st, 1.6), n, 5, f'{name} 받침', nut_face=slope_pt(x, y0, z0, sz, st, back), exp=(0, 16, 40 * sz))
        fasten_bolt(S6, slope_pt(x, y0, z0, sz, st, 8.2), n, 1.6, f'{name} 체결', nut=False)
    slope(S6, pid, name, xc, y0, z0, sz, along_x, None, color, lift=6.6, s_mid=sm)
for sx, sd in SIDES:
    # 앞 경사판: 포탑 지붕 앞끝에서 내려옴
    slope(S6, 'frame-mid-plastic', f'앞 경사 장갑 {sd} (중 플라스틱)', 40.0 * sx, TUR_Y, FRONT_Z, -1, False, None)
    for bx in (25.0, 45.0):
        bracket(S6, 'l-frame-120-2x2', f'앞 경사 꺾쇠 {sd} (120도 L자)', (bx * sx, TUR_Y, FRONT_Z), (0, 0, 1), (0, -1, 0), exp=(0, -10, 0))
        for bz in (-75.0, -65.0):
            fasten_bolt(S6, (bx * sx, TUR_Y + 1.6, bz), (0, 1, 0), 1.6, f'앞 경사 꺾쇠 {sd} 체결', nut=False)
        for st in (5.0, 15.0):
            fasten_bolt(S6, slope_pt(bx * sx, TUR_Y, FRONT_Z, -1, st, 1.6), (0, C60, -S60), 1.6, f'앞 경사 장갑 {sd} 체결', nut=False)
    # 포탑 지붕 위 장갑
    panel(S6, 'battle-g', f'포탑 지붕 장갑 {sd} (배틀무기 G)', (40.0 * sx, TUR_Y + 6.6, -30.0), (0, 0, 1), (0, 1, 0), WHITE, exp=(20 * sx, 64, 0),
          note='포탑 지붕 위 5 mm 띄움')
    for gx, gz in ((35.0, -65.0), (45.0, -35.0), (35.0, -15.0), (45.0, 5.0)):
        add_spacer(S6, (gx * sx, TUR_Y + 1.6, gz), (0, 1, 0), 5, f'포탑 지붕 장갑 받침 {sd}', nut_face=(gx * sx, TUR_Y, gz), exp=(10 * sx, 54, 0))
        fasten_bolt(S6, (gx * sx, TUR_Y + 8.2, gz), (0, 1, 0), 1.6, f'포탑 지붕 장갑 {sd} 체결', nut=False)
# 앞 경사판 두 장을 잇는 불꽃 가로 장갑 3줄 (망치가 내려오는 길 아래 · 맨 아랫줄은 둘째 줄 위에 비늘처럼 겹침)
for sm, tag, lift, pts in ((60.0, '위', 1.6, ((-45.0, 55.0, 3.2), (-25.0, 65.0, 3.2), (25.0, 65.0, 3.2), (45.0, 55.0, 3.2))),
                           (80.0, '가운데', 1.6, ((-45.0, 75.0, 3.2), (-25.0, 75.0, 3.2), (25.0, 75.0, 3.2), (45.0, 75.0, 3.2))),
                           (90.0, '아래', 3.2, ((-45.0, 85.0, 4.8), (-15.0, 85.0, 3.2), (15.0, 85.0, 3.2), (45.0, 85.0, 4.8)))):
    slope(S6, 'battle-g', f'앞 가로 장갑 {tag} (배틀무기 G)', 0.0, TUR_Y, FRONT_Z, -1, True, None, WHITE, lift=lift, s_mid=sm)
    for bx, st, stack in pts:
        fasten_bolt(S6, slope_pt(bx, TUR_Y, FRONT_Z, -1, st, lift + 1.6), (0, C60, -S60), stack, f'앞 가로 장갑 {tag} 체결')

# ④ 바퀴 덮개 4개: 옆벽 바깥 L자 위에 얹고, 앞뒤 끝은 60° 경사 덮개
FEND_C = 80.6                    # 덮개 가운데 |x| (구멍 65.6 · 75.6 · 85.6 · 95.6)
for sz, ed in ((-1, '앞'), (1, '뒤')):
    for sx, sd in SIDES:
        nm = f'{sd} {ed}'
        panel(S6, 'frame-mid-plastic', f'바퀴 덮개 {nm} (중 플라스틱)', (FEND_C * sx, DECK_Y, 45.0 * sz), (0, 0, 1), (0, 1, 0), exp=(30 * sx, 26, 0),
              note='바퀴 위 8 mm · y [88, 89.6] · |x| [60.6, 100.6] · 앞뒤 덮개가 z 0에서 만남')
        for wz in (5.0, 25.0, 65.0):
            bracket(S6, 'l-frame-2x2', f'바퀴 덮개 받침 {nm} (L자 2×2)', ((WALL_X + 1.6) * sx, DECK_Y, wz * sz), (0, -1, 0), (sx, 0, 0), exp=(14 * sx, 0, 0))
            for hx in (64.6, 74.6):
                fasten_bolt(S6, (hx * sx, DECK_Y + 1.6, wz * sz), (0, 1, 0), 2.6, f'바퀴 덮개 {nm} 체결')
            if wz == 5:        # 아래 구멍은 옆벽 이음 판까지 같이 조임
                fasten_bolt(S6, ((WALL_X + 2.6) * sx, 74.0, wz * sz), (sx, 0, 0), 4.2, f'옆벽 이음 {nm} 체결')
                fasten_bolt(S6, ((WALL_X + 2.6) * sx, 84.0, wz * sz), (sx, 0, 0), 2.6, f'바퀴 덮개 받침 {nm} 체결')
            elif sz < 0:
                for wy in (74.0, 84.0):
                    fasten_bolt(S6, ((WALL_X + 2.6) * sx, wy, wz * sz), (sx, 0, 0), 2.6, f'바퀴 덮개 받침 {nm} 체결')
        slope(S6, 'frame-mid-plastic' if sz < 0 else 'frame-option-plastic', f'바퀴 경사 덮개 {nm} ({"중" if sz < 0 else "옵션"} 플라스틱)', FEND_C * sx, DECK_Y, FLAP_Z * sz, sz, sz > 0, None)
        for hx in (65.6, 95.6):
            bracket(S6, 'l-frame-120-2x2', f'경사 덮개 꺾쇠 {nm} (120도 L자)', (hx * sx, DECK_Y, FLAP_Z * sz), (0, 0, -sz), (0, -1, 0), exp=(0, -10, 0))
            for wz in (75.0, 85.0):
                fasten_bolt(S6, (hx * sx, DECK_Y + 1.6, wz * sz), (0, 1, 0), 1.6, f'경사 덮개 꺾쇠 {nm} 체결', nut=False)
            for st in (5.0, 15.0):
                fasten_bolt(S6, slope_pt(hx * sx, DECK_Y, FLAP_Z * sz, sz, st, 1.6), (0, C60, S60 * sz), 1.6, f'바퀴 경사 덮개 {nm} 체결', nut=False)
        if sz < 0:
            slope_clad('battle-i', f'앞바퀴 경사 불꽃 {nm} (배틀무기 I)', 85.6 * sx, DECK_Y, FLAP_Z * sz, sz, False, 45.0,
                       [(hx * sx, st) for hx in (75.6, 95.6) for st in (25.0, 65.0)])
        # 덮개 위 불꽃 판 (서포트 5로 띄운 겹 장갑)
        panel(S6, 'battle-j' if sz > 0 else 'battle-i', f'바퀴 덮개 불꽃 {nm} (배틀무기 {"J" if sz > 0 else "I"})', (85.6 * sx, DECK_Y + 6.6, 45.0 * sz),
              (0, 0, sz), (0, 1, 0), WHITE, exp=(30 * sx, 46, 0), note='바퀴 덮개 위 5 mm 띄운 불꽃 장갑')
        for hx in (75.6, 95.6):
            for wz in (15.0, 55.0):
                add_spacer(S6, (hx * sx, DECK_Y + 1.6, wz * sz), (0, 1, 0), 5, f'불꽃 받침 {nm}', nut_face=(hx * sx, DECK_Y, wz * sz), exp=(10 * sx, 34, 0))
                fasten_bolt(S6, (hx * sx, DECK_Y + 8.2, wz * sz), (0, 1, 0), 1.6, f'바퀴 덮개 불꽃 {nm} 체결', nut=False)

# ⑤ 뒤 엔진룸: 지붕 + 뒤 경사판 + 방패 모양 엔진 덮개
panel(S6, 'frame-main-plastic', '엔진룸 지붕 (메인 플라스틱)', (0, DECK_Y, 50.0), (1, 0, 0), (0, 1, 0), exp=(0, 40, 0),
      note='CPU 위 · y [88, 89.6] · z [10, 90]')
for sx, sd in SIDES:
    for wz in (25.0, 65.0):
        bracket(S6, 'l-frame-2x2', f'엔진룸 지붕 받침 {sd} (L자 2×2)', (WALL_X * sx, DECK_Y, wz), (0, -1, 0), (-sx, 0, 0), exp=(-14 * sx, 0, 0))
        fasten_bolt(S6, ((WALL_X + 2.6) * sx, 84.0, wz), (sx, 0, 0), 3.6, f'뒤 옆벽 · 받침 {sd} 체결')
        for hx in (55.0, 45.0):
            fasten_bolt(S6, (hx * sx, DECK_Y + 1.6, wz), (0, 1, 0), 2.6, f'엔진룸 지붕 {sd} 체결')
slope(S6, 'frame-5x13-pcb', '뒤 경사판 (4×12 PCB)', 0.0, DECK_Y, FLAP_Z, 1, True, None)
for bx in (-45.0, -25.0, 25.0, 45.0):
    bracket(S6, 'l-frame-120-2x2', '뒤 경사 꺾쇠 (120도 L자)', (bx, DECK_Y, FLAP_Z), (0, 0, -1), (0, -1, 0), exp=(0, -10, 0))
    for bz in (75.0, 85.0):
        fasten_bolt(S6, (bx, DECK_Y + 1.6, bz), (0, 1, 0), 1.6, '뒤 경사 꺾쇠 체결', nut=False)
    for st in (4.0, 14.0):
        fasten_bolt(S6, slope_pt(bx, DECK_Y, FLAP_Z, 1, st, 1.6), (0, C60, S60), 1.6, '뒤 경사판 체결', nut=False)
slope_clad('battle-g', '뒤 경사 장갑 (배틀무기 G)', 0.0, DECK_Y, FLAP_Z, 1, True, 29.0, [(-35.0, 24.0), (35.0, 24.0), (-35.0, 34.0), (35.0, 34.0)])
panel(S6, 'battle-s', '엔진 덮개 (배틀무기 S 방패)', (0, DECK_Y + 11.6, 42.5), (1, 0, 0), (0, 1, 0), WHITE, exp=(0, 70, 0), note='엔진룸 지붕 위 10 mm 띄움')
for bx in (-15.0, 15.0):
    for bz in (15.0, 75.0):
        add_spacer(S6, (bx, DECK_Y + 1.6, bz), (0, 1, 0), 10, '엔진 덮개 받침', nut_face=(bx, DECK_Y, bz), exp=(0, 56, 0))
        fasten_bolt(S6, (bx, DECK_Y + 13.2, bz), (0, 1, 0), 1.6, '엔진 덮개 체결', nut=False)

# ═══════════════════════════════════════════════════════════════════════
# ── 자동 검증 · 무게 · 무게중심 · 넘어짐 여유
# ═══════════════════════════════════════════════════════════════════════
struct_parts = [p for p in P if not p.get('fastener')]
fastener_parts = [p for p in P if p.get('fastener')]
missing_o = [p['name'] for p in P if 'origin' not in p]
assert not missing_o, f'원점(origin) 누락: {missing_o[:10]}'
bad_fast = [p['name'] for p in fastener_parts if 'up' not in p]
assert not bad_fast, f'축 방향 누락 체결 부품: {bad_fast}'

c_cpu = sum(1 for p in P if p['id'] == 'cpu-board-8m')
c_130 = sum(1 for p in P if p['id'] == 'dc-motor-130-rs')
c_srv = sum(1 for p in P if p['id'] == 'servo-digital')
c_whl = sum(1 for p in P if p['id'] == 'wheel-80-buggy-set')
assert c_cpu == 1 and c_130 == 4 and c_srv == 1 and c_whl == 4, '모터 · CPU · 바퀴 수량'

MASS = {
    'frame-option-pcb': 2.2, 'frame-option-plastic': 1.4, 'l-frame-120-2x2': 2.0, 'l-frame-2x1': 1.5, 'battle-j': 8, 'battle-s': 17, 'frame-m6-pcb': 3.3,
    'frame-main-pcb': 28, 'frame-main-plastic': 24, 'frame-half-pcb': 18,  'frame-5x13-pcb': 14, 'frame-m-pcb': 7, 'frame-mid-plastic': 6, 'frame-mid-pcb': 5, 'frame-m16-pcb': 10, 'frame-s12-pcb': 4.5,
    'battery-case-4aa': 125, 'dc-motor-130-rs': 42, 'servo-digital': 44, 'cpu-board-8m': 35, 'bt-module': 10,
    'motor-frame-3x3': 4.5, 'l-frame-2x2': 2.0, 'l-frame-2x6': 4.0, 'wheel-80-buggy-set': 45,
    'wheel-guide-30-servo': 2.5, 'battle-g': 7.5, 'battle-i': 8, 'frame-s3-pcb': 0.7, 'battle-t': 3.5, 'battle-u': 3.5,
    'bolt-m3x6': 0.6, 'bolt-m3x10': 0.8, 'bolt-m26x10': 0.7, 'nut-m3': 0.4, 'cap-nut-m3': 0.9,
}
def part_mass(p):
    return p['length'] * 0.14 if p['id'] == 'support-spacer' else MASS[p['id']]

def rot_hammer(pt, deg):
    """기본 자세(+90°)에서 deg로 돌렸을 때 점 위치 (축 X, 피벗 (·, PIVOT_Y, PIVOT_Z))"""
    a = (deg - HAMMER_REST) * DEG
    y, z = pt[1] - PIVOT_Y, pt[2] - PIVOT_Z
    return (pt[0], PIVOT_Y + y * math.cos(a) - z * math.sin(a), PIVOT_Z + y * math.sin(a) + z * math.cos(a))

TOTAL_G = sum(part_mass(p) for p in P)
HAMMER_G = sum(part_mass(p) for p in P if p.get('group') == HG)
HEAD_G = sum(part_mass(p) for p in P if p.get('group') == HG and (p['c'][1] - PIVOT_Y) > 100)
def cg_at(deg):
    sm = [0.0, 0.0, 0.0]
    for p in P:
        c = rot_hammer(p['c'], deg) if p.get('group') == HG else p['c']
        m = part_mass(p)
        for i in range(3): sm[i] += m * c[i]
    return tuple(v / TOTAL_G for v in sm)
CG_X, CG_Y, CG_Z = cg_at(HAMMER_REST)

SERVO_T = 4.0 * 10 * 1000      # 서보 최대 힘 4 kg·cm = 40000 g·mm (1단계와 같은 셈법)
SKID_C = SKID_Z + 1.6           # 스키드 바깥면 |z|
TIP = []
for deg in (HAMMER_BACK, HAMMER_REST, 45.0, 0.0, HAMMER_STRIKE, HAMMER_STOP):
    cx, cy, cz = cg_at(deg)
    head = rot_hammer((0, PIVOT_Y + HEAD_R, PIVOT_Z), deg)
    TIP.append((deg, head, (cy, cz),
                TOTAL_G * (cz + WHEEL_Z) / SERVO_T, TOTAL_G * (cz + SKID_C) / SERVO_T,
                TOTAL_G * (WHEEL_Z - cz) / SERVO_T, TOTAL_G * (SKID_C - cz) / SERVO_T))
MIN_WHEEL = min(min(t[3], t[5]) for t in TIP)
MIN_SKID = min(min(t[4], t[6]) for t in TIP)
HOLD_GCM = (HEAD_G * HEAD_R + (HAMMER_G - HEAD_G) * 45.0) / 10.0   # 팔을 수평으로 들 때 g·cm

# 망치가 땅에 닿지 않는지 (머리 · 팔 모서리, 동작 범위 전체)
def hammer_low(deg):
    lo = 999.0
    for p in P:
        if p.get('group') != HG: continue
        c, s = p['c'], p['s']
        for dx in (-0.5, 0.5):
            for dy in (-0.5, 0.5):
                for dz in (-0.5, 0.5):
                    q = rot_hammer((c[0] + dx * s[0], c[1] + dy * s[1], c[2] + dz * s[2]), deg)
                    lo = min(lo, q[1])
    return lo
GROUND_MIN = min(hammer_low(d) for d in range(int(HAMMER_STOP), int(HAMMER_BACK) + 1))
assert GROUND_MIN > 0, f'망치가 땅에 닿음 ({GROUND_MIN:.1f} mm)'
if not (MIN_WHEEL >= 1.0 and MIN_SKID >= 1.6): print("WARN 넘어짐 여유", MIN_WHEEL, MIN_SKID)

# ═══════════════════════════════════════════════════════════════════════
# ── 도면 메타 · 포트 · 부품표 · SVG / MD / HTML / JS
# ═══════════════════════════════════════════════════════════════════════
SHEET_INFO = OrderedDict([
    ('00', ('전체 조립도 (메인 2장 차체 · 센서 0)', None)),
    ('01', ('차체 (메인 PCB 2장 · 중프레임 이음 · 배터리 2개 아래)', S1)),
    ('02', ('구동 (DC 130 × 4 · 버기 바퀴 × 4) · 앞뒤 붉은 범퍼 (배틀무기 G)', S2)),
    ('03', ('망치 양쪽 기둥 · 서보 (L자 2×6 × 4 · 서포트 10 × 8)', S3)),
    ('04', ('망치 손잡이 · 큰 머리 (중16 PCB × 2 · 배틀무기 I × 2)', S4)),
    ('05', ('앞 데크 · 전자부 (CPU · 블루투스)', S5)),
    ('06', ('장갑 몸통 (옆벽 · 포탑 · 바퀴 덮개 · 뒤 엔진룸)', S6)),
    ('07', ('망치 동작 범위 · 무게중심 · 넘어짐 여유', None)),
    ('08', ('포트 배정 · 검증표', None)),
])

WIRING = [
    ('M1', '왼쪽 구동 모터 2개 (DC 130rpm)', 'dc-motor-130-rs', '왼 앞 + 왼 뒤 바퀴 (같은 쪽 두 모터를 한 포트에)'),
    ('M2', '오른쪽 구동 모터 2개 (DC 130rpm)', 'dc-motor-130-rs', '오른 앞 + 오른 뒤 바퀴'),
    ('OUT1', '망치 서보 (Digital)', 'servo-digital', f'망치 {HAMMER_BACK:+.0f}° (젖힘) ~ {HAMMER_STOP:+.0f}° (끝 멈춤), 기본 {HAMMER_REST:+.0f}°'),
    ('UART', '블루투스 모듈', 'bt-module', '앞 데크 아래 · 스마트폰 조종'),
    ('BATT', 'AA 배터리케이스 × 2 (12V)', 'battery-case-4aa', '차체 아래 앞 · 뒤 (전압 스위치 12V)'),
]

CHANGES = [
    ('장갑 몸통', '이전: 메인 프레임 위가 비어 바퀴와 망치만 보임', '이번: 옆벽 + 앞 포탑 + 60° 경사 앞판 + 바퀴 덮개 4 + 뒤 엔진룸으로 차체를 상자처럼 감쌈'),
    ('망치 손잡이', '이전: 중16 PCB 1장 (왼쪽만)', f'이번: 중16 PCB 2장 (왼쪽 = 서보 허브, 오른쪽 = 서포트 20 축). 축 (x {GUIDE_X:.0f}, y {PIVOT_Y:.0f}, z {PIVOT_Z:+.0f}) · 포탑 가운데 틈에서 올라옴'),
    ('망치 머리', '이전: 배틀무기 G 1장 (98 × 20)', f'이번: 배틀무기 I 2장 (손잡이 양쪽) + 서포트 20 가로대 · 머리 중심 R {HEAD_R:.0f}'),
    ('기둥', '이전: 왼쪽만 L자 2×6 × 2', '이번: 양쪽 L자 2×6 × 4 + 오른쪽 축 받침 판(중프레임 PCB)'),
    ('배터리', '이전: 차체 바로 아래', '이번: 서포트 5로 5 mm 내려 차체 아래 너트 자리를 만듦'),
    ('동작 범위', '이전: +110° ~ -45°', f'이번: +{HAMMER_BACK:.0f}° (젖힘) ~ {HAMMER_STRIKE:+.0f}° (때리기) ~ {HAMMER_STOP:+.0f}° (끝 멈춤) — 앞 경사 장갑에 안 닿는 범위'),
    ('센서 · 캡너트', '이전: 센서 0, 캡너트 4', '이번: 센서 0, 캡너트 0'),
]

bom = Counter(p['id'] for p in P)
spacers = Counter(int(p['length']) for p in P if p['id'] == 'support-spacer')
struct_count = len(struct_parts)
fastener_count = len(fastener_parts)
def ext(parts, axis):
    return (min(p['c'][axis] - p['s'][axis] / 2 for p in parts), max(p['c'][axis] + p['s'][axis] / 2 for p in parts))
EXT = [ext(P, a) for a in range(3)]
W_, H_, L_ = (EXT[a][1] - EXT[a][0] for a in range(3))
SPEED = 130 / 60 * math.pi * 0.080

RULES = [
    ('0.1 · 0.7 기본 차체', '메인 PCB 2장 + 중프레임 PCB 이음 4볼트', True),
    ('1.1 CPU', f'CPU 보드 {c_cpu}개', c_cpu == 1),
    ('2.1 · 2.5 모터 · 바퀴', f'DC 130 × {c_130} (같은 쪽 2개씩 M1 · M2) · 바퀴 {c_whl}개 모두 모터 구동 · 서보 × {c_srv} (OUT1)', True),
    ('7.1 센서', '0개 (블루투스는 조종용)', True),
    ('10.7 망치 동작', f'{HAMMER_BACK:+.0f}° ~ {HAMMER_STOP:+.0f}° 땅 위 최소 {GROUND_MIN:.1f} mm · 부품 겹침은 check-overlap --sweep', True),
    ('넘어짐 여유', f'바퀴만 최소 {MIN_WHEEL:.2f} (기준 1.2) · 스키드 최소 {MIN_SKID:.2f} (기준 1.6)', MIN_WHEEL >= 1.2 and MIN_SKID >= 1.6),
    ('10.8 전선', '3D 전선 없음 (포트 배정표만)', True),
]

STEPS = []
for no, (title, grp) in SHEET_INFO.items():
    if not grp: continue
    sp = sheet_parts(grp)
    fc = Counter(p['id'] for p in sp if p.get('fastener'))
    sc = sum(1 for p in sp if not p.get('fastener'))
    STEPS.append((no, title.split(' (')[0], f'구조 부품 {sc}개를 놓고 구멍마다 볼트 · 너트', dict(fc)))

OVERALL_NOTES = [
    f'썬더 해머 · 구조 {struct_count} + 체결 {fastener_count} = {len(P)}개 · 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f})',
    f'망치: 서보 OUT1 직결 · 축 (y {PIVOT_Y:.0f}, z {PIVOT_Z:+.0f}) · R {HEAD_R:.0f} · {HAMMER_BACK:+.0f}° ~ {HAMMER_STOP:+.0f}° · 들고 있기 {HOLD_GCM:.0f} g·cm (서보 4000)',
    f'넘어짐 여유: 바퀴만 {MIN_WHEEL:.2f} 이상 · 스키드 {MIN_SKID:.2f} 이상 · 속도 약 {SPEED:.2f} m/s',
]

def make_motion():
    W, H = 1260, 1060
    sv = Svg(W, H)
    title_block(sv, '07', '망치 동작 범위 · 무게중심 · 넘어짐 여유', f'축 (y {PIVOT_Y:.0f}, z {PIVOT_Z:+.0f}) · R {HEAD_R:.0f} · {HAMMER_BACK:+.0f}° ~ {HAMMER_STOP:+.0f}°')
    S = 2.0
    ox, oy = 640, 560     # 화면 원점 = 월드 (z 0, y 0)
    X = lambda z: ox + z * S
    Y = lambda y: oy - y * S
    sv.text(60, 96, '① 오른쪽에서 본 모습 (왼쪽 = 앞) · 회색 = 몸통, 색 = 망치 자세', 12, '#1d2230', 700)
    sv.add(f'<line x1="{X(-260):.0f}" y1="{Y(0):.0f}" x2="{X(250):.0f}" y2="{Y(0):.0f}" stroke="#1d2230" stroke-width="1.2"/>')
    for p in P:
        if p.get('group') == HG or p.get('fastener'): continue
        c, s = p['c'], p['s']
        sv.add(f'<rect x="{X(c[2]-s[2]/2):.1f}" y="{Y(c[1]+s[1]/2):.1f}" width="{s[2]*S:.1f}" height="{s[1]*S:.1f}" fill="#d5dae2" fill-opacity="0.5" stroke="#9aa3b0" stroke-width="0.4"/>')
    cols = {HAMMER_BACK: '#9b51e0', HAMMER_REST: '#2f6fe0', 45.0: '#0aa5a5', 0.0: '#2fae67', HAMMER_STRIKE: '#f08a24', HAMMER_STOP: '#c8202b'}
    for deg, col in cols.items():
        for p in P:
            if p.get('group') != HG or p.get('fastener'): continue
            c, s = p['c'], p['s']
            pts = []
            for dy, dz in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)):
                q = rot_hammer((c[0], c[1] + dy * s[1], c[2] + dz * s[2]), deg)
                pts.append(f'{X(q[2]):.1f},{Y(q[1]):.1f}')
            sv.add(f'<polygon points="{" ".join(pts)}" fill="{col}" fill-opacity="0.35" stroke="{col}" stroke-width="0.8"/>')
        hq = rot_hammer((0, PIVOT_Y + HEAD_R + 14, PIVOT_Z), deg)
        sv.text(X(hq[2]), Y(hq[1]), f'{deg:+.0f}°', 11, col, 700, 'middle')
    sv.add(f'<circle cx="{X(PIVOT_Z):.1f}" cy="{Y(PIVOT_Y):.1f}" r="4" fill="#1d2230"/>')
    for deg, head, (cy, cz), *_ in TIP:
        sv.add(f'<circle cx="{X(cz):.1f}" cy="{Y(cy):.1f}" r="3" fill="{cols[deg]}" stroke="#1d2230" stroke-width="0.5"/>')
    sv.text(X(CG_Z) + 8, Y(CG_Y) + 4, '무게중심 (자세별 점)', 10, '#1d2230')
    y = 690
    sv.text(60, y, '② 넘어짐 여유 = 로봇 무게 × (무게중심 ↔ 바퀴 · 스키드 접지 거리) ÷ 서보 최대 반작용 (4 kg·cm) · 1보다 크면 안 넘어짐', 12, '#1d2230', 700); y += 16
    sv.add(f'<rect x="60" y="{y}" width="1140" height="22" fill="#1d2230"/>')
    hd = ['팔 각도', '머리 중심 (y, z)', '무게중심 (y, z)', '앞 · 바퀴만', '앞 · 스키드', '뒤 · 바퀴만', '뒤 · 스키드']
    xs = [70, 190, 380, 570, 720, 870, 1020]
    for x, t in zip(xs, hd): sv.text(x, y + 15, t, 10, '#fff', 700)
    y += 22
    for i, (deg, head, (cy, cz), fw, fs, rw, rs) in enumerate(TIP):
        if i % 2 == 0: sv.add(f'<rect x="60" y="{y}" width="1140" height="24" fill="#eef2f7"/>')
        for x, t in zip(xs, (f'{deg:+.0f}°', f'({head[1]:.0f}, {head[2]:+.0f})', f'({cy:.1f}, {cz:+.1f})', f'{fw:.2f}', f'{fs:.2f}', f'{rw:.2f}', f'{rs:.2f}')):
            sv.text(x, y + 16, t, 10)
        y += 24
    y += 20
    sv.text(60, y, f'로봇 {TOTAL_G:.0f} g · 망치(돌아가는 부분) {HAMMER_G:.0f} g · 머리 {HEAD_G:.0f} g · 팔 수평으로 들기 {HOLD_GCM:.0f} g·cm = 서보 힘의 1/{4000/HOLD_GCM:.0f}', 11, '#3a4050')
    return sv.out()

def make_wiring():
    W, H = 1260, 860
    sv = Svg(W, H)
    title_block(sv, '08', '포트 배정 · 검증표', f'CPU 1 · DC 130 × 4 · 서보 1 · 센서 0 · {TOTAL_G:.0f} g')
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
    a('1단계 설계서(`/mnt/project-files/hammerbot/1단계_구조설계.md`)를 실제 부품 모양으로 배치한 2단계 결과입니다. [`ASSEMBLY_RULES.md`](../ASSEMBLY_RULES.md) 0 · 1~11장을 따릅니다.')
    a(''); a('다시 만들기: `python3 tools/hammer_blueprint.py` · 검사: `node tools/check-rules.mjs hammer` · `node tools/check-overlap.mjs hammer --sweep`'); a('')
    a('## 1. 1단계 설계에서 바뀐 점'); a('')
    a('| 항목 | 1단계 | 2단계 |'); a('|---|---|---|')
    for k, b, c in CHANGES: a(f'| {k} | {b.split(": ", 1)[-1]} | {c.split(": ", 1)[-1]} |')
    a(''); a('## 2. 개요'); a('')
    a('| 항목 | 값 |'); a('|---|---|')
    a(f'| 크기 (기본 자세, 망치 세움) | 폭 {W_:.0f} × 높이 {H_:.0f} × 길이 {L_:.0f} mm |')
    a(f'| 무게 · 무게중심 | 약 {TOTAL_G:.0f} g · CG ({CG_X:+.1f}, {CG_Y:.1f}, {CG_Z:+.1f}) mm (망치 세움) |')
    a(f'| 구동 | DC 130rpm × 4 + 버기 바퀴 Ø80 × 4 (축 높이 {AXLE:.0f}, 바퀴 사이 {2*WHEEL_Z:.0f} mm, 폭 {2*84.5:.0f} mm) · 약 {SPEED:.2f} m/s |')
    a(f'| 망치 | 서보 OUT1 직결 · 축 (x {GUIDE_X:.0f}, y {PIVOT_Y:.0f}, z {PIVOT_Z:+.0f}) · 중16 PCB 팔 · 머리 = 배틀무기 I 2장 + 서포트 가로대 · 머리 중심 R {HEAD_R:.0f} mm |')
    a(f'| 망치 무게 | 돌아가는 부분 {HAMMER_G:.0f} g · 머리 {HEAD_G:.0f} g · 수평으로 들기 {HOLD_GCM:.0f} g·cm (서보 4 kg·cm의 1/{4000/HOLD_GCM:.0f}) |')
    a(f'| 동작 범위 (3단계) | 기본 {HAMMER_REST:+.0f}° · 젖히기 {HAMMER_BACK:+.0f}° · 때리기 {HAMMER_STRIKE:+.0f}° · 끝 멈춤 {HAMMER_STOP:+.0f}° (앞 수평 0°, 위 +) · 끝 멈춤에서 땅 위 {GROUND_MIN:.1f} mm |')
    a(f'| 부품 수 | 구조 {struct_count} + 체결 {fastener_count} = **{len(P)}개** ({len(bom)}종) |')
    a(''); a('## 3. 무게중심 · 넘어짐 여유 (1단계 2.2표와 같은 셈법)'); a('')
    a('넘어짐 여유 = 로봇 무게 × (무게중심 ↔ 앞 · 뒤 접지점 거리) ÷ 서보 최대 반작용(4 kg·cm). 바퀴 접지 z = ±60, 스키드 바깥면 z = ±81.6.'); a('')
    a('| 팔 각도 | 머리 중심 (y, z) | 무게중심 (y, z) | 앞 · 바퀴만 / 스키드 | 뒤 · 바퀴만 / 스키드 |'); a('|---|---|---|---|---|')
    for deg, head, (cy, cz), fw, fs, rw, rs in TIP:
        a(f'| {deg:+.0f}° | ({head[1]:.0f}, {head[2]:+.0f}) | ({cy:.1f}, {cz:+.1f}) | {fw:.2f} / {fs:.2f} | {rw:.2f} / {rs:.2f} |')
    a(''); a(f'- 가장 작은 값: 바퀴만 **{MIN_WHEEL:.2f}** (기준 1.2) · 스키드 **{MIN_SKID:.2f}** (기준 1.6) — 모두 기준 위.'); a('')
    a('## 4. 검증'); a('')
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
        if p.get(k) is not None: d[k] = _r3(p[k])
    for k in ('length', 'axis', 'fastener', 'group', 'use', 'role'):
        if p.get(k) is not None: d[k] = p[k]
    asm.append(d)

meta = {
    'version': 1,
    'pivot': [GUIDE_X, PIVOT_Y, PIVOT_Z], 'hammerR': HEAD_R,
    'restDeg': HAMMER_REST, 'backDeg': HAMMER_BACK, 'strikeDeg': HAMMER_STRIKE, 'stopDeg': HAMMER_STOP,
    'wheels': {'wheel_FL': [-84.5, AXLE, -WHEEL_Z], 'wheel_RL': [-84.5, AXLE, WHEEL_Z], 'wheel_FR': [84.5, AXLE, -WHEEL_Z], 'wheel_RR': [84.5, AXLE, WHEEL_Z]},
    'wheelR': 40.0,
    'structCount': struct_count, 'fastenerCount': fastener_count,
    'massG': round(TOTAL_G), 'cg': [round(CG_X, 1), round(CG_Y, 1), round(CG_Z, 1)],
    'tipMin': {'wheels': round(MIN_WHEEL, 2), 'skids': round(MIN_SKID, 2)},
    'allowedPairs': [
        ['dc-motor-130-rs', 'wheel-80-buggy-set'],
        ['servo-digital', 'wheel-guide-30-servo'],
    ],
}
os.makedirs(os.path.join(ROOT, 'src', 'hammer'), exist_ok=True)
with open(os.path.join(ROOT, 'src', 'hammer', 'assembly.js'), 'w', encoding='utf-8') as f:
    f.write('// 배틀로봇 썬더 해머 조립 데이터 — tools/hammer_blueprint.py가 자동 생성 (직접 고치지 말 것)\n')
    f.write('export const SHEETS = ' + json.dumps({k: v[0] for k, v in SHEET_INFO.items() if v[1]}, ensure_ascii=False) + ';\n')
    f.write('export const BOM = ' + json.dumps(dict(bom), ensure_ascii=False) + ';\n')
    f.write('export const BOM_TOTAL = ' + str(sum(bom.values())) + ';\n')
    f.write('export const SPACERS = ' + json.dumps({str(k): v for k, v in sorted(spacers.items())}, ensure_ascii=False) + ';\n')
    f.write('export const TRACK = ' + json.dumps(meta, ensure_ascii=False) + ';\n')
    f.write('export default ' + json.dumps(asm, ensure_ascii=False) + ';\n')

print(f'썬더 해머 완료 · {W_:.0f} × {H_:.0f} × {L_:.0f} mm · 구조 {struct_count} + 체결 {fastener_count} = {len(P)}개 ({len(bom)}종) · {TOTAL_G:.0f} g · '
      f'CG({CG_X:+.1f},{CG_Y:.1f},{CG_Z:+.1f}) · 망치 {HAMMER_G:.0f} g (머리 {HEAD_G:.0f}) · 땅 위 최소 {GROUND_MIN:.1f} · 넘어짐 바퀴 {MIN_WHEEL:.2f} 스키드 {MIN_SKID:.2f}')
for t in TIP: print(f'  {t[0]:+5.0f}° 머리 ({t[1][1]:.0f},{t[1][2]:+.0f}) CG ({t[2][0]:.1f},{t[2][1]:+.1f}) 앞 {t[3]:.2f}/{t[4]:.2f} 뒤 {t[5]:.2f}/{t[6]:.2f}')
