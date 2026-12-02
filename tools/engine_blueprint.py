"""
로보로보 7호 60° V6 6기통 400RPM 4행정 엔진 로봇 — "ROBO-V6 400R"
전문가용 KS/ISO 기계 설계도면(A3 5면) 및 3D 조립 단일 소스 생성기

핵심 메커니즘 아키텍처 (리얼 3D 60° V6 6기통 고회전 엔진):
  1. MOD 01 · 엔진 다이노 테스트 스탠드 · 전원 · 6모터 ECU 제어부:
     - 하부 238×118mm 다이노 베이스(frame-big-main + frame-main-pcb, 하부 frame-m16-pcb 스플라이스)
     - 6×서포트 10 방진 다리 + 6×서포트 30 엔진 마운트 기둥
     - 전면 DC 드라이브 확장 보드(motor-drive-set) + 중앙 CPU Board 8M + 후면 AA 4구 배터리팩(M3×10)
       → CPU 4 + 확장 보드 2 = 6개 DC 모터 완전 독립/동기 제어!
  2. MOD 02 · V6 크랭크케이스 데크 · 3열 메인 베어링 벌크헤드 · V-밸리 척추:
     - 상부 크랭크케이스 오일팬 데크(y=41.6..43.2) + 3열 횡방향 메인 베어링 벌크헤드(z_w=-10.6, +59.4, +129.4, 피치 70mm)
     - 6×L자 2×6 보강 리브 + 18×상단 L자 2×2 앵커 브래킷 + 중앙 V-밸리 척추 데크(frame-5x13-pcb × 2)
  3. MOD 03 · 6기통 400RPM 크랭크샤프트 · 노란 Ø40 카운터웨이트:
     - 6×DC 모터 400RPM (dc-motor-400-rs, 좌/우 뱅크 x=±30, y_crank=92.2, 3베이)
     - 6×노란 Ø40 크랭크 카운터웨이트(wheel-guide-40-yellow) — 60° V6 등간격 120° 점화 위상(0°/120°/240°/360°/480°/600°)
     - 6×규칙 5.5 L=5 서포트 크랭크핀 저널 + 후면 M3×6 + 전면 캡너트(허브볼트 +3.65mm 완전 회피)
  4. MOD 04 · 6기통 60° 커넥팅로드 · 3D 스테인리스 피스톤 어셈블리:
     - 6×60mm 커넥팅로드(frame-s7-pcb, CRANK L1, 행정 20mm, λ=R/L=0.167)
     - 6×후크 S35 손목핀(s-hook-35 — 정확히 2장 밀착 3.20mm ≤ 3.40mm, 간극 0.000mm)
     - 6×리얼 3D 피스톤(frame-s4-plastic 스커트 + l-frame-6x6 18×18mm 스테인리스 피스톤 헤드 크라운 + 중앙 캡너트 돔)
  5. MOD 05 · 60° V-뱅크 오픈 실린더 블록 · 실린더 헤드/밸브커버 · V-밸리 인테이크 · 배기 매니폴드 · 점화 LED:
     - 12×120° 스테인리스 L자(l-frame-120-2x2)로 좌(-30°)/우(+30°) 정확히 60° V-뱅크 구현
     - 좌/우 3-윈도우 오픈 컷어웨이 실린더 블록 + 60° 실린더 헤드 데크 + 16×크롬풍 캡너트 밸브커버
     - V-밸리 인테이크 플레넘 + 6×벨로시티 스택 + 3×점화 플러그 LED(빨강/주황/빨강) + 1×운전 상태 LED(초록)
     - 좌/우 외측 3-into-1 실버 배기 헤더 매니폴드

출력:
  - src/engine/assembly.js
  - engine/sheets/sheet_01.svg ~ sheet_05.svg
  - engine/BLUEPRINT.md
  - engine/blueprint.html
"""
import base64
import json
import math
import os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, 'engine')
SHEETS_DIR = os.path.join(OUT_DIR, 'sheets')
SRC_DIR = os.path.join(ROOT, 'src', 'engine')
os.makedirs(SHEETS_DIR, exist_ok=True)
os.makedirs(SRC_DIR, exist_ok=True)

DEG = math.pi / 180.0
SQRT3_2 = math.sqrt(3.0) / 2.0  # 0.8660254037844386

# ═══════════════════════════════════════════════════════════════════════
# ── V6 엔진 기준 좌표계 & 기구학 상수 (단위: mm)
# ═══════════════════════════════════════════════════════════════════════
Y_BASE = 10.0           # 다이노 테스트 스탠드 하판 바닥 (서포트 10 위, 두께 1.6 → 10.0..11.6)
Y_DECK = 41.6           # 크랭크케이스 오일팬 데크 바닥 (서포트 30 위, 두께 1.6 → 41.6..43.2)
Y_BULK_BOT = 43.2       # 벌크헤드 하단
Y_BULK_MID = 82.2       # 벌크헤드 중심 (78mm 높이 → 43.2..121.2)
Y_BULK_TOP = 121.2      # 벌크헤드 상단
Y_CRANK = 92.2          # 6개 크랭크축 중심 Y (모터 중심 y=82.2 + 10.0)
X_CRANK = 30.0          # 좌(-30) / 우(+30) 크랭크축 중심 X
R_CRANK = 10.0          # 크랭크 반경 (행정 20.0 mm)
L_ROD = 60.0            # 커넥팅로드 중심거리 (frame-s7-pcb: -30..+30)

Z_BAYS = [-10.6, 59.4, 129.4]     # 3열 벌크헤드 전면 Z (70.0 mm 피치)
# 6기통 60° V6 등간격 120° 점화 순서 (1-2-3-4-5-6):
#   #1(Bay1 L): 0°, #2(Bay1 R): 120°, #3(Bay2 L): 240°,
#   #4(Bay2 R): 360°, #5(Bay3 L): 480°, #6(Bay3 R): 600°
CYLINDERS = [
    {'idx': 1, 'bay': 0, 'side': -1, 'phase': 0.0,   'label': '#1 (앞-좌)'},
    {'idx': 2, 'bay': 0, 'side': +1, 'phase': 120.0, 'label': '#2 (앞-우)'},
    {'idx': 3, 'bay': 1, 'side': -1, 'phase': 240.0, 'label': '#3 (중-좌)'},
    {'idx': 4, 'bay': 1, 'side': +1, 'phase': 360.0, 'label': '#4 (중-우)'},
    {'idx': 5, 'bay': 2, 'side': -1, 'phase': 480.0, 'label': '#5 (뒤-좌)'},
    {'idx': 6, 'bay': 2, 'side': +1, 'phase': 600.0, 'label': '#6 (뒤-우)'},
]

# 60° V-뱅크 기하 상수 (l-frame-120-2x2, o=(±59, 121.2) 기준)
# u(s) = (s*0.5, SQRT3_2), n_out(s) = (s*SQRT3_2, -0.5)
D_OUTER_BASE = (59.0 - X_CRANK) * SQRT3_2 - (Y_BULK_TOP - Y_CRANK) * 0.5   # +10.6147 mm
S_OUTER_BASE = (59.0 - X_CRANK) * 0.5 + (Y_BULK_TOP - Y_CRANK) * SQRT3_2   # +39.6147 mm
S_LOWER_RAIL = S_OUTER_BASE + 9.0    # 48.6147 mm (holes at +43.615, +48.615, +53.615 -> 120° L자 탭 4,14와 0.000mm 정합!)
S_PILLAR_MID = S_LOWER_RAIL + 25.0   # 73.6147 mm (소7: -30..+30 -> 43.615..103.615)
S_UPPER_RAIL = S_LOWER_RAIL + 50.0   # 98.6147 mm (holes at 93.615, 98.615, 103.615)
S_HEAD_DECK  = S_UPPER_RAIL + 9.0    # 107.6147 mm (TDC 피스톤 돔 100.0 대비 +7.6mm 여유!)
D_HEAD_MID   = D_OUTER_BASE - 9.0    # +1.6147 mm (holes at -3.385, +1.615, +6.615 -> L자 2×2 바닥구멍과 0.000mm 정합!)

ENG = {
    'yBase': Y_BASE,
    'yDeck': Y_DECK,
    'yBulkBot': Y_BULK_BOT,
    'yBulkTop': Y_BULK_TOP,
    'crankY': Y_CRANK,
    'crankX': X_CRANK,
    'crankR': R_CRANK,
    'rodL': L_ROD,
    'zBays': Z_BAYS,
    'zWgOff': -46.6,
    'zCrk1Off': -51.6,
    'zCrk2Off': -53.2,
    'dOuterBase': round(D_OUTER_BASE, 4),
    'sOuterBase': round(S_OUTER_BASE, 4),
    'sHeadDeck': round(S_HEAD_DECK, 4),
    'cylinders': CYLINDERS,
}


def bank_uv(side):
    """side=-1(좌 뱅크), +1(우 뱅크) → (u_bank, n_out)."""
    return ((side * 0.5, SQRT3_2), (side * SQRT3_2, -0.5))


def bank_xy(side, s, d):
    """실린더 축 좌표 (s, d) → 월드 (X, Y)."""
    u, n = bank_uv(side)
    return (side * X_CRANK + s * u[0] + d * n[0], Y_CRANK + s * u[1] + d * n[1])


def stroke_name(phase_deg):
    p = phase_deg % 720.0
    if p < 180.0: return '폭발'
    if p < 360.0: return '배기'
    if p < 540.0: return '흡입'
    return '압축'


def solve_v6(deg720):
    """720° 4행정 크랭크 각도 → 6기통 60° V6 전 피스톤 · 커넥팅로드 · 점화 상태 해석."""
    cyl_states = []
    max_err = 0.0
    for c in CYLINDERS:
        side = c['side']
        u, n = bank_uv(side)
        p = (deg720 - c['phase']) % 720.0
        phi = p * DEG  # 0° = TDC (실린더 축 u 방향)
        cx, cy = side * X_CRANK, Y_CRANK
        # 크랭크핀 P = C + R*(cos(phi)*u + sin(phi)*n)
        ps = R_CRANK * math.cos(phi)
        pd = R_CRANK * math.sin(phi)
        px = cx + ps * u[0] + pd * n[0]
        py = cy + ps * u[1] + pd * n[1]
        # 손목핀 H = C + s_H * u
        sh = ps + math.sqrt(max(0.0, L_ROD * L_ROD - pd * pd))
        hx = cx + sh * u[0]
        hy = cy + sh * u[1]
        err = abs(math.hypot(hx - px, hy - py) - L_ROD)
        if err > max_err:
            max_err = err
        spark = 1 if (p < 26.0 or p > 694.0) else 0
        cyl_states.append({
            'idx': c['idx'], 'bay': c['bay'], 'side': side,
            'phase720': p, 'phi': phi,
            'C': (cx, cy), 'P': (px, py), 'H': (hx, hy),
            'sH': sh, 'stroke': stroke_name(p), 'spark': spark,
        })
    return {
        'deg720': deg720,
        'cyls': cyl_states,
        'sparkBay': [
            1 if (cyl_states[0]['spark'] or cyl_states[1]['spark']) else 0,
            1 if (cyl_states[2]['spark'] or cyl_states[3]['spark']) else 0,
            1 if (cyl_states[4]['spark'] or cyl_states[5]['spark']) else 0,
        ],
        'err': max_err,
    }


# ═══════════════════════════════════════════════════════════════════════
# ── 정적 조립 데이터 생성 (100% 실제 구멍 정합 · 볼트/너트/서포트 방향 엄격 준수)
# ═══════════════════════════════════════════════════════════════════════
SHEETS = {
    '01': 'MOD 01 · 엔진 다이노 스탠드 · 전원 · 6모터 ECU',
    '02': 'MOD 02 · V6 크랭크케이스 · 3열 벌크헤드 · V-척추',
    '03': 'MOD 03 · 6기통 400RPM 모터 · 노란 Ø40 크랭크',
    '04': 'MOD 04 · 6기통 커넥팅로드 · 3D 스테인리스 피스톤',
    '05': 'MOD 05 · 60° V-뱅크 실린더 · 헤드 · 인테이크 · 배기',
}

STATIC_PARTS = []


def _r3(v):
    return [round(float(x), 4) for x in v]


def add_part(mod, pid, name, o, up=(0, 1, 0), xdir=None, length=None, fastener=False, tag=None, ax=None):
    item = {'mod': mod, 'id': pid, 'n': name, 'o': _r3(o), 'up': _r3(up)}
    if xdir is not None:
        item['xdir'] = _r3(xdir)
    if length is not None:
        item['length'] = length
    if fastener:
        item['fastener'] = True
    if tag is not None:
        item['tag'] = tag
    item['ax'] = _r3(ax if ax is not None else up)
    STATIC_PARTS.append(item)


def add_bolt_vec(mod, name, p_head, dir_in, length=6):
    """머리 바닥면 p_head에서 dir_in 방향으로 나사가 들어가는 볼트 (local y=L이 머리 밑면)."""
    d = _unit(dir_in)
    up = (-d[0], -d[1], -d[2])
    o = (p_head[0] + d[0] * length, p_head[1] + d[1] * length, p_head[2] + d[2] * length)
    pid = 'bolt-m3x10' if length >= 10 else 'bolt-m3x6'
    add_part(mod, pid, name, o, up=up, fastener=True, ax=up)


def add_nut_vec(mod, name, p_face, dir_out):
    """p_face에서 dir_out 방향으로 앉는 M3 육각 너트 (local y=0..2.4)."""
    d = _unit(dir_out)
    add_part(mod, 'nut-m3', name, p_face, up=d, fastener=True, ax=d)


def add_capnut_vec(mod, name, p_face, dir_out):
    """p_face에서 dir_out 방향으로 돔이 향하는 M3 캡너트 (local y=6.0이 FEM 입구, y=0이 돔 끝)."""
    d = _unit(dir_out)
    up = (-d[0], -d[1], -d[2])
    o = (p_face[0] + d[0] * 6.0, p_face[1] + d[1] * 6.0, p_face[2] + d[2] * 6.0)
    add_part(mod, 'cap-nut-m3', name, o, up=up, fastener=True, ax=d)


def add_bolt_nut_vec(mod, name, p_head, dir_in, grip, length=6):
    """p_head에서 dir_in 방향으로 grip 두께를 관통해 반대면에 너트를 조이는 볼트+너트 세트."""
    d = _unit(dir_in)
    add_bolt_vec(mod, f'{name} (볼트)', p_head, d, length=length)
    p_back = (p_head[0] + d[0] * grip, p_head[1] + d[1] * grip, p_head[2] + d[2] * grip)
    add_nut_vec(mod, f'{name} (너트)', p_back, d)


def add_spacer_vec(mod, name, p_base, dir_up, length, plate_t=1.6, with_base_bolt=True):
    """p_base에서 dir_up 방향으로 서는 서포트(바닥 암나사, 상단 수나사). 아래 판(plate_t) 관통 M3×6 옵션."""
    d = _unit(dir_up)
    add_part(mod, 'support-spacer', f'{name} (서포트 {length})', p_base, up=d, length=length, ax=d)
    if with_base_bolt:
        p_head = (p_base[0] - d[0] * plate_t, p_base[1] - d[1] * plate_t, p_base[2] - d[2] * plate_t)
        add_bolt_vec(mod, f'{name} 고정 (볼트)', p_head, d, length=6)


def _unit(v):
    m = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
    return (v[0] / m, v[1] / m, v[2] / m)


def build_static_parts():
    STATIC_PARTS.clear()

    # ─────────────────────────────────────────────────────────────────
    # MOD 01: 엔진 다이노 테스트 스탠드 · 전원 · 6모터 ECU 제어부
    # ─────────────────────────────────────────────────────────────────
    # 1) 6×서포트 10 방진 다리 (바닥 y=0..10.0)
    stand_pts = [(-55, -75), (55, -75), (-55, 45), (55, 45), (-55, 155), (55, 155)]
    for x, z in stand_pts:
        add_part('01', 'support-spacer', '다이노 스탠드 방진 다리 (서포트 10)', (x, 0.0, z),
                 up=(0, 1, 0), length=10, ax=(0, -1, 0))

    # 2) 하부 다이노 베이스판 (238 × 118 mm: 앞 빅메인 z=0 + 뒤 메인 z=120, y=10.0..11.6)
    add_part('01', 'frame-big-main', '다이노 베이스 전방판 (빅 메인 PCB)', (0.0, Y_BASE, 0.0),
             up=(0, 1, 0), xdir=(0, 0, 1))
    add_part('01', 'frame-main-pcb', '다이노 베이스 후방판 (메인 PCB)', (0.0, Y_BASE, 120.0),
             up=(0, 1, 0), xdir=(1, 0, 0))
    # 방진 다리 상단 너트 (y=11.6) — 스탠드 기둥 6곳은 서포트 30으로 바로 연결하므로 별도 너트 대신 서포트 30을 안 겹치는 곳에 배치!
    # 기다려! 방진 다리(L=10) 수나사(y=10..16)가 바닥판(y=10..11.6)을 통과한 뒤, 그 위에 바로 서포트 30(암나사!)을 조이면
    # 서포트 10 수나사 + 판 1.6 + 서포트 30 암나사가 일직선으로 완벽 체결됨 (너트 불필요 & 수직 하중 직결)!
    # 단, 판 체결 명확성을 위해 스플라이스 레일을 먼저 바닥판 아래(y=8.4..10.0)에 볼트/너트 체결!
    for sx in (-50.0, 50.0):
        add_part('01', 'frame-m16-pcb', '다이노 베이스 하부 보강 스플라이스 (중16)', (sx, Y_BASE - 1.6, 80.0),
                 up=(0, 1, 0), xdir=(0, 0, 1), ax=(0, -1, 0))
        for bx in (sx - 5.0, sx + 5.0):
            for bz in (65.0, 75.0, 95.0, 135.0):
                add_bolt_nut_vec('01', '베이스 스플라이스 체결', (bx, Y_BASE - 1.6, bz), (0, 1, 0), 3.2, 6)

    # 3) 6모터 확장 드라이브 보드 (motor-drive-set, 50×17×50, 전면 y=11.6)
    #    o=(-22.5, 11.6, -47.5) → 4모서리 구멍 (-45,-65), (0,-65), (-45,-25), (0,-25) 0.000mm 정합!
    add_part('01', 'motor-drive-set', '6모터 확장 드라이브 보드 (Motor Drive Set)', (-22.5, Y_BASE + 1.6, -47.5),
             up=(0, 1, 0), xdir=(1, 0, 0))
    for bx, bz in ((-45.0, -65.0), (0.0, -65.0), (-45.0, -25.0), (0.0, -25.0)):
        add_bolt_nut_vec('01', '확장 드라이브 보드 체결', (bx, Y_BASE + 3.2, bz), (0, -1, 0), 3.2, 6)

    # 4) 엔진 ECU 제어기 (cpu-board-8m, 83×14×61, 중앙 y=11.6)
    #    o=(-2.5, 11.6, +27.5) → 4구멍 (-35, 0), (+35, 0), (-35, 55), (+35, 55) 0.000mm 정합!
    add_part('01', 'cpu-board-8m', '엔진 ECU 제어기 (CPU Board 8M)', (-2.5, Y_BASE + 1.6, 27.5),
             up=(0, 1, 0), xdir=(1, 0, 0))
    for bx, bz in ((-35.0, 0.0), (35.0, 0.0), (-35.0, 55.0), (35.0, 55.0)):
        add_bolt_nut_vec('01', '엔진 ECU 체결', (bx, Y_BASE + 3.2, bz), (0, -1, 0), 3.2, 6)

    # 5) 엔진 전원부 (battery-case-4aa, 74×18×62, 후면 y=11.6, 실물 귀 두께 2.5mm → M3×10!)
    #    o=(0, 11.6, 125.0) → 4구멍 (±35, 105), (±35, 145) 0.000mm 정합!
    add_part('01', 'battery-case-4aa', '엔진 전원부 (AA 4구 배터리팩)', (0.0, Y_BASE + 1.6, 125.0),
             up=(0, 1, 0), xdir=(1, 0, 0))
    for bx in (-35.0, 35.0):
        for bz in (105.0, 145.0):
            add_bolt_nut_vec('01', '배터리팩 체결', (bx, Y_BASE + 1.6 + 2.5, bz), (0, -1, 0), 4.1, 10)

    # 6) 6×엔진 마운트 기둥 (서포트 30, y=11.6..41.6) — 방진 다리(서포트 10) 수나사 직결!
    for x, z in stand_pts:
        add_part('01', 'support-spacer', '엔진 마운트 기둥 (서포트 30)', (x, Y_BASE + 1.6, z),
                 up=(0, 1, 0), length=30, ax=(0, 1, 0))

    # ─────────────────────────────────────────────────────────────────
    # MOD 02: V6 크랭크케이스 데크 · 3열 메인 베어링 벌크헤드 · V-밸리 척추
    # ─────────────────────────────────────────────────────────────────
    # 1) 크랭크케이스 오일팬 데크 (238 × 118 mm, y=41.6..43.2)
    add_part('02', 'frame-big-main', '크랭크케이스 전방 데크 (빅 메인 PCB)', (0.0, Y_DECK, 0.0),
             up=(0, 1, 0), xdir=(0, 0, 1))
    add_part('02', 'frame-main-pcb', '크랭크케이스 후방 데크 (메인 PCB)', (0.0, Y_DECK, 120.0),
             up=(0, 1, 0), xdir=(1, 0, 0))
    for x, z in stand_pts:
        add_nut_vec('02', '크랭크케이스 마운트 너트', (x, Y_DECK + 1.6, z), (0, 1, 0))
    # 하부 보강 스플라이스 (y=40.0..41.6, 기둥/전자부품 완전 회피!)
    for sx in (-50.0, 50.0):
        add_part('02', 'frame-m16-pcb', '크랭크케이스 하부 스플라이스 (중16)', (sx, Y_DECK - 1.6, 80.0),
                 up=(0, 1, 0), xdir=(0, 0, 1), ax=(0, -1, 0))
        for bx in (sx - 5.0, sx + 5.0):
            for bz in (65.0, 75.0, 95.0, 135.0):
                add_bolt_nut_vec('02', '크랭크케이스 스플라이스 체결', (bx, Y_DECK - 1.6, bz), (0, 1, 0), 3.2, 6)

    # 2) 3열 횡방향 메인 베어링 벌크헤드 (frame-main-pcb × 3, y=43.2..121.2)
    for b_idx, zw in enumerate(Z_BAYS):
        zb = zw + 1.6
        add_part('02', 'frame-main-pcb', f'메인 베어링 벌크헤드 #{b_idx + 1} (메인 PCB)',
                 (0.0, Y_BULK_MID, zw), up=(0, 0, 1), xdir=(1, 0, 0), ax=(0, 1, 0))
        # 하단 보강 리브: L자 2×6 × 2 (x=±55, 후면 zb → 바닥 구멍 zb+4, zb+14 = -5/+5, +65/+75, +135/+145 0.000mm!)
        for sx in (-55.0, 55.0):
            add_part('02', 'l-frame-2x6', f'벌크헤드 #{b_idx + 1} 보강 리브 (L자 2×6)',
                     (sx, Y_BULK_BOT, zb), up=(0, 1, 0), xdir=(0, 0, -1), ax=(0, 0, 1))
            for dz in (4.0, 14.0):
                add_bolt_nut_vec('02', f'벌크헤드 #{b_idx + 1} 리브 바닥 체결',
                                 (sx, Y_BULK_BOT + 1.0, zb + dz), (0, -1, 0), 2.6, 6)
            for yw in (57.2, 67.2, 77.2, 87.2, 97.2):  # 47.2 굽힘 모서리 너트 간섭 회피
                add_bolt_nut_vec('02', f'벌크헤드 #{b_idx + 1} 리브 벽면 체결',
                                 (sx, yw, zb + 1.0), (0, 0, -1), 2.6, 6)

        # 상단 앵커 브래킷: L자 2×2 × 6 (전면 zw, x=±55, ±45, ±15, y=121.2 → -Z 상단 플랜지!)
        #   수평 플랜지 체결은 모서리에서 14mm 떨어진 dz=14.0 구멍을 사용해 벽면 볼트(117.2)와 +8.3mm 완전 이격!
        for ax_x in (-55.0, -45.0, -15.0, 15.0, 45.0, 55.0):
            add_part('02', 'l-frame-2x2', f'벌크헤드 #{b_idx + 1} 상단 앵커 (L자 2×2)',
                     (ax_x, Y_BULK_TOP, zw), up=(0, -1, 0), xdir=(0, 0, 1), ax=(0, 0, -1))
            for yw in (107.2, 117.2):
                add_bolt_nut_vec('02', f'벌크헤드 #{b_idx + 1} 상단 앵커 체결',
                                 (ax_x, yw, zw - 1.0), (0, 0, 1), 2.6, 6)

    # 3) 중앙 V-밸리 크랭크케이스 척추 데크 (frame-5x13-pcb × 2, y=121.2..122.8, x∈[-19, +19])
    add_part('02', 'frame-5x13-pcb', 'V-밸리 크랭크케이스 전방 척추 (5×13 PCB)',
             (0.0, Y_BULK_TOP, -19.6), up=(0, 1, 0), xdir=(0, 0, 1))
    add_part('02', 'frame-5x13-pcb', 'V-밸리 크랭크케이스 후방 척추 (5×13 PCB)',
             (0.0, Y_BULK_TOP, 100.4), up=(0, 1, 0), xdir=(0, 0, 1))
    # 상단 앵커(x=±15, dz=14.0) ↔ 척추 데크 체결 (3열 × 좌우 = 6볼트 강결, 모서리 볼트 완전 회피!)
    for b_idx, zw in enumerate(Z_BAYS):
        for sx in (-15.0, 15.0):
            add_bolt_nut_vec('02', f'V-밸리 척추 #{b_idx + 1} 체결',
                             (sx, Y_BULK_TOP - 1.0, zw - 14.0), (0, 1, 0), 2.6, 6)
    # 전방/후방 척추 하부 스플라이스 (frame-s4-pcb × 2, x=±5, z_c=+40.4)
    for sx in (-5.0, 5.0):
        add_part('02', 'frame-s4-pcb', 'V-밸리 척추 스플라이스 (소4)',
                 (sx, Y_BULK_TOP - 1.6, 40.4), up=(0, 1, 0), xdir=(0, 0, 1), ax=(0, -1, 0))
        for bz in (25.4, 35.4, 45.4, 55.4):
            add_bolt_nut_vec('02', 'V-밸리 척추 스플라이스 체결',
                             (sx, Y_BULK_TOP - 1.6, bz), (0, 1, 0), 3.2, 6)

    # ─────────────────────────────────────────────────────────────────
    # MOD 03: 6기통 400RPM DC 모터 (노란 Ø40 크랭크는 동적부 assemble.js에서 생성)
    # ─────────────────────────────────────────────────────────────────
    for c in CYLINDERS:
        zw = Z_BAYS[c['bay']]
        mx = c['side'] * X_CRANK
        tag = f"#{c['idx']} ({'좌' if c['side'] < 0 else '우'})"
        for dx in (-5.0, 5.0):
            for dy in (-25.0, 25.0):
                hx, hy = mx + dx, Y_BULK_MID + dy
                add_spacer_vec('03', f'실린더 {tag} 모터 기둥', (hx, hy, zw), (0, 0, -1), 25, 1.6, True)
                add_nut_vec('03', f'실린더 {tag} 모터 전면 너트', (hx, hy, zw - 27.4), (0, 0, -1))
        add_part('03', 'dc-motor-400-rs', f'400RPM 크랭크 모터 {tag} (DC 400rpm)',
                 (mx, Y_BULK_MID, zw - 3.4), up=(0, 0, -1), xdir=(0, -1, 0), ax=(0, 0, -1))

    # ─────────────────────────────────────────────────────────────────
    # MOD 05: 60° V-뱅크 오픈 실린더 블록 · 실린더 헤드/밸브커버 · V-밸리 인테이크 · 배기 매니폴드 · LED
    # ─────────────────────────────────────────────────────────────────
    for side in (-1, +1):
        bname = '좌' if side < 0 else '우'
        u, n = bank_uv(side)
        u3 = (u[0], u[1], 0.0)
        n3 = (n[0], n[1], 0.0)
        nu3 = (-u[0], -u[1], 0.0)
        nn3 = (-n[0], -n[1], 0.0)

        # 1) 3×120° 스테인리스 L자 (l-frame-120-2x2, 좌/우 총 6기) — dz=14.0(모서리 볼트 +8.3mm 회피)에 2볼트(±45, ±55) 강결!
        for b_idx, zw in enumerate(Z_BAYS):
            za = zw - 14.0
            add_part('05', 'l-frame-120-2x2', f'{bname} 뱅크 60° 브래킷 #{b_idx + 1} (120° L자)',
                     (side * 59.0, Y_BULK_TOP, za), up=(0, 1, 0), xdir=(side, 0, 0), ax=(0, 1, 0))
            for bx in (side * 45.0, side * 55.0):
                add_bolt_vec('05', f'{bname} 60° 브래킷 바닥 체결 (볼트)',
                             (bx, Y_BULK_TOP - 1.0, za), (0, 1, 0), 6)

        # 2) 외측 60° 실린더 블록 하단 레일 (d=D_OUTER_BASE..+1.6, s=S_LOWER_RAIL)
        px, py = bank_xy(side, S_LOWER_RAIL, D_OUTER_BASE)
        add_part('05', 'frame-m16-pcb', f'{bname} 실린더 블록 하단 전방 레일 (중16)',
                 (px, py, 10.4), up=n3, xdir=(0, 0, 1), ax=n3)
        add_part('05', 'frame-m6-pcb', f'{bname} 실린더 블록 하단 후방 레일 (중6)',
                 (px, py, 120.4), up=n3, xdir=(0, 0, 1), ax=n3)
        for zw in Z_BAYS:
            za = zw - 14.0
            for s_h in (S_OUTER_BASE + 4.0, S_OUTER_BASE + 14.0):
                hx, hy = bank_xy(side, s_h, D_OUTER_BASE + 1.6)
                add_bolt_vec('05', f'{bname} 하단 레일 120° L자 탭 체결 (볼트)', (hx, hy, za), nn3, 6)
        # 하단 레일 스플라이스 (frame-s3-pcb, z=85.4 → [71.4..99.4], +65.4/+105.4 기둥과 +2.0mm 이격!)
        spx, spy = bank_xy(side, S_LOWER_RAIL, D_OUTER_BASE + 1.6)
        add_part('05', 'frame-s3-pcb', f'{bname} 하단 레일 스플라이스 (소3)',
                 (spx, spy, 85.4), up=n3, xdir=(0, 0, 1), ax=n3)
        for bz in (85.4, 95.4):
            hx, hy = bank_xy(side, S_LOWER_RAIL, D_OUTER_BASE + 3.2)
            add_bolt_nut_vec('05', f'{bname} 하단 스플라이스 체결', (hx, hy, bz), nn3, 3.2, 6)

        # 3) 외측 60° 실린더 블록 상단 레일 (d=D_OUTER_BASE..+1.6, s=S_UPPER_RAIL)
        ux, uy = bank_xy(side, S_UPPER_RAIL, D_OUTER_BASE)
        add_part('05', 'frame-m16-pcb', f'{bname} 실린더 블록 상단 전방 레일 (중16)',
                 (ux, uy, 10.4), up=n3, xdir=(0, 0, 1), ax=n3)
        add_part('05', 'frame-m6-pcb', f'{bname} 실린더 블록 상단 후방 레일 (중6)',
                 (ux, uy, 120.4), up=n3, xdir=(0, 0, 1), ax=n3)
        usx, usy = bank_xy(side, S_UPPER_RAIL, D_OUTER_BASE + 1.6)
        add_part('05', 'frame-s3-pcb', f'{bname} 상단 레일 스플라이스 (소3)',
                 (usx, usy, 85.4), up=n3, xdir=(0, 0, 1), ax=n3)
        for bz in (85.4, 95.4):
            hx, hy = bank_xy(side, S_UPPER_RAIL, D_OUTER_BASE + 3.2)
            add_bolt_nut_vec('05', f'{bname} 상단 스플라이스 체결', (hx, hy, bz), nn3, 3.2, 6)

        # 4) 6×오픈 컷어웨이 실린더 월 기둥 (frame-s7-pcb, d=D_OUTER_BASE+1.6..+3.2)
        pillar_zs = (-34.6, -4.6, 35.4, 65.4, 105.4, 135.4)
        pmx, pmy = bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 1.6)
        for pz in pillar_zs:
            add_part('05', 'frame-s7-pcb', f'{bname} 실린더 윈도우 기둥 (소7)',
                     (pmx, pmy, pz), up=n3, xdir=u3, ax=n3)
            for s_h in (S_LOWER_RAIL - 5.0, S_LOWER_RAIL + 5.0, S_UPPER_RAIL - 5.0, S_UPPER_RAIL + 5.0):
                hx, hy = bank_xy(side, s_h, D_OUTER_BASE + 3.2)
                add_bolt_nut_vec('05', f'{bname} 실린더 기둥 체결', (hx, hy, pz), nn3, 3.2, 6)

        # 5) 60° 실린더 헤드 데크 브래킷 (4×L자 2×2, 상단 레일 내측 z=-24.6, +45.4, +115.4, +145.4)
        head_l_zs = (-24.6, 45.4, 115.4, 145.4)
        hlx, hly = bank_xy(side, S_HEAD_DECK, D_OUTER_BASE)
        for hz in head_l_zs:
            add_part('05', 'l-frame-2x2', f'{bname} 실린더 헤드 브래킷 (L자 2×2)',
                     (hlx, hly, hz), up=nu3, xdir=n3, ax=nn3)
            for s_h in (S_UPPER_RAIL - 5.0, S_UPPER_RAIL + 5.0):
                hx, hy = bank_xy(side, s_h, D_OUTER_BASE - 1.0)
                add_bolt_nut_vec('05', f'{bname} 헤드 브래킷 벽 체결', (hx, hy, hz), n3, 2.6, 6)

        # 6) 60° 실린더 헤드 데크 (frame-m16-pcb + frame-m6-pcb, s=S_HEAD_DECK..+1.6, d_mid=D_HEAD_MID)
        hdx, hdy = bank_xy(side, S_HEAD_DECK, D_HEAD_MID)
        add_part('05', 'frame-m16-pcb', f'{bname} 실린더 헤드 전방 데크 (중16)',
                 (hdx, hdy, 10.4), up=u3, xdir=(0, 0, 1), ax=u3)
        add_part('05', 'frame-m6-pcb', f'{bname} 실린더 헤드 후방 데크 (중6)',
                 (hdx, hdy, 120.4), up=u3, xdir=(0, 0, 1), ax=u3)
        for hz in head_l_zs:
            # 모서리에서 14mm 떨어진 d_h = D_HEAD_MID - 5.0 (-3.385) 구멍 체결 → 벽면 볼트(+8.3mm) 완전 회피!
            d_h = D_HEAD_MID - 5.0
            hx, hy = bank_xy(side, S_HEAD_DECK - 1.0, d_h)
            add_bolt_nut_vec('05', f'{bname} 실린더 헤드 데크 체결', (hx, hy, hz), u3, 2.6, 6)
        # 헤드 데크 스플라이스 (frame-s3-pcb, z=85.4 → [71.4..99.4], 스터드와 완전 이격!)
        hsx, hsy = bank_xy(side, S_HEAD_DECK + 1.6, D_HEAD_MID)
        add_part('05', 'frame-s3-pcb', f'{bname} 실린더 헤드 스플라이스 (소3)',
                 (hsx, hsy, 85.4), up=u3, xdir=(0, 0, 1), ax=u3)
        for bz in (85.4, 95.4):
            hx, hy = bank_xy(side, S_HEAD_DECK + 3.2, D_HEAD_MID)
            add_bolt_nut_vec('05', f'{bname} 헤드 스플라이스 체결', (hx, hy, bz), nu3, 3.2, 6)

        # 7) 60° 로커/밸브 커버 (서포트 10 × 8 + 중16/중6 + 크롬풍 캡너트 × 8, 기둥/스플라이스 완전 이격!)
        vc_zs = (-54.6, 5.4, 55.4, 125.4)
        for vz in vc_zs:
            for d_h in (D_HEAD_MID - 5.0, D_HEAD_MID + 5.0):
                bx, by = bank_xy(side, S_HEAD_DECK + 1.6, d_h)
                add_spacer_vec('05', f'{bname} 밸브커버 스터드', (bx, by, vz), u3, 10, 1.6, True)
                tx, ty = bank_xy(side, S_HEAD_DECK + 13.2, d_h)
                add_capnut_vec('05', f'{bname} 밸브커버 캡너트', (tx, ty, vz), u3)
        vcx, vcy = bank_xy(side, S_HEAD_DECK + 11.6, D_HEAD_MID)
        add_part('05', 'frame-m16-pcb', f'{bname} 밸브 커버 전방 캡 (중16)',
                 (vcx, vcy, 10.4), up=u3, xdir=(0, 0, 1), ax=u3)
        add_part('05', 'frame-m6-pcb', f'{bname} 밸브 커버 후방 캡 (중6)',
                 (vcx, vcy, 120.4), up=u3, xdir=(0, 0, 1), ax=u3)
        vcsx, vcsy = bank_xy(side, S_HEAD_DECK + 10.0, D_HEAD_MID)
        add_part('05', 'frame-s3-pcb', f'{bname} 밸브 커버 스플라이스 (소3)',
                 (vcsx, vcsy, 85.4), up=u3, xdir=(0, 0, 1), ax=nu3)
        for bz in (85.4, 95.4):
            hx, hy = bank_xy(side, S_HEAD_DECK + 13.2, D_HEAD_MID)
            add_bolt_nut_vec('05', f'{bname} 밸브 커버 스플라이스 체결', (hx, hy, bz), nu3, 3.2, 6)

        # 8) 외측 3-into-1 배기 헤더 매니폴드 (실린더 기둥 z=-34.6, +35.4, +105.4 → 서포트 15 × 3 + 중16 콜렉터 + 캡너트 × 3)
        exh_zs = (-34.6, 35.4, 105.4)
        for ez in exh_zs:
            bx, by = bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 3.2)
            add_spacer_vec('05', f'{bname} 배기 헤더 런너', (bx, by, ez), n3, 15, 1.6, True)
            tx, ty = bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 3.2 + 15.0 + 1.6)
            add_capnut_vec('05', f'{bname} 배기 매니폴드 플랜지 캡너트', (tx, ty, ez), n3)
        exx, exy = bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 3.2 + 15.0)
        add_part('05', 'frame-m16-pcb', f'{bname} 3-into-1 배기 콜렉터 (중16)',
                 (exx, exy, 30.4), up=n3, xdir=(0, 0, 1), ax=n3)

    # 9) 중앙 V-밸리 인테이크 플레넘 · 6×벨로시티 스택 · 3×점화 플러그 LED + 1×상태 LED
    #    8×서포트 35 인테이크 런너 기둥 (z=-54.6, +15.4, +75.4, +145.4 → 벌크헤드 후면 너트와 +9.3mm 이격!)
    Y_PLENUM = Y_BULK_TOP + 1.6 + 35.0  # 157.8 mm
    for iz in (-54.6, 15.4, 75.4, 145.4):
        for sx in (-15.0, 15.0):
            add_spacer_vec('05', 'V-밸리 인테이크 런너 기둥', (sx, Y_BULK_TOP + 1.6, iz), (0, 1, 0), 35, 1.6, True)
            add_nut_vec('05', '인테이크 플레넘 고정 너트', (sx, Y_PLENUM + 1.6, iz), (0, 1, 0))
    add_part('05', 'frame-5x13-pcb', 'V-밸리 인테이크 플레넘 전방 (5×13 PCB)',
             (0.0, Y_PLENUM, -19.6), up=(0, 1, 0), xdir=(0, 0, 1))
    add_part('05', 'frame-5x13-pcb', 'V-밸리 인테이크 플레넘 후방 (5×13 PCB)',
             (0.0, Y_PLENUM, 100.4), up=(0, 1, 0), xdir=(0, 0, 1))
    for sx in (-5.0, 5.0):
        add_part('05', 'frame-s4-pcb', '인테이크 플레넘 스플라이스 (소4)',
                 (sx, Y_PLENUM - 1.6, 40.4), up=(0, 1, 0), xdir=(0, 0, 1), ax=(0, -1, 0))
        for bz in (25.4, 35.4, 45.4, 55.4):
            add_bolt_nut_vec('05', '인테이크 플레넘 스플라이스 체결', (sx, Y_PLENUM - 1.6, bz), (0, 1, 0), 3.2, 6)

    # 6×ITB 벨로시티 스택 (서포트 15 + 캡너트, x=±15, z=-64.6, +5.4, +65.4 — 런너/LED 완전 이격!)
    for v_idx, vz in enumerate((-64.6, 5.4, 65.4)):
        for sx in (-15.0, 15.0):
            add_spacer_vec('05', f'ITB 흡기 벨로시티 스택 #{v_idx + 1}', (sx, Y_PLENUM + 1.6, vz), (0, 1, 0), 15, 1.6, True)
            add_capnut_vec('05', f'흡기 벨로시티 스택 캡너트 #{v_idx + 1}', (sx, Y_PLENUM + 1.6 + 15.0, vz), (0, 1, 0))

    # 4×LED 보드 (CPU OUT1~4 ≤ 5):
    #   - OUT1: Bay 1 점화 LED (빨강, #1/#2), z_hole=-44.6 → board o.z = -44.6 + 11.8 = -32.8 (xdir=(-1,0,0), hole [0,3,+11.8]→z=-44.6)
    #   - OUT2: Bay 2 점화 LED (주황, #3/#4), z_hole=+15.4 → board o.z = +27.2
    #   - OUT3: Bay 3 점화 LED (빨강, #5/#6), z_hole=+85.4 → board o.z = +97.2
    #   - OUT4: 전면 운전 상태 LED (초록), z_hole=-74.6 → board o.z = -86.4 (xdir=(1,0,0), hole [0,3,+11.8]→z=-74.6)
    led_specs = [
        ('led-board-green-s',  '엔진 운전 상태 LED (초록 · OUT4)',       -74.6, -11.8, (1, 0, 0),  'status'),
        ('led-board-red-s',    'Bay 1 (#1/#2) 점화 플러그 LED (빨강 · OUT1)', -44.6, +11.8, (-1, 0, 0), 'sparkBay0'),
        ('led-board-orange-s', 'Bay 2 (#3/#4) 점화 플러그 LED (주황 · OUT2)',  15.4, +11.8, (-1, 0, 0), 'sparkBay1'),
        ('led-board-red-s',    'Bay 3 (#5/#6) 점화 플러그 LED (빨강 · OUT3)',  85.4, +11.8, (-1, 0, 0), 'sparkBay2'),
    ]
    for pid, name, zh, zoff, xdir, tag in led_specs:
        add_spacer_vec('05', f'{name} 스탠드오프', (0.0, Y_PLENUM + 1.6, zh), (0, 1, 0), 10, 1.6, True)
        add_part('05', pid, name, (0.0, Y_PLENUM + 11.6, zh + zoff), up=(0, 1, 0), xdir=xdir, tag=tag, ax=(0, 1, 0))
        add_nut_vec('05', f'{name} 고정 너트', (0.0, Y_PLENUM + 13.2, zh), (0, 1, 0))


# ═══════════════════════════════════════════════════════════════════════
# ── BOM 집계 (정적 + 동적 1:1 완전 일치)
# ═══════════════════════════════════════════════════════════════════════
PART_LABELS = {
    'frame-big-main':         ('빅 메인 프레임 (12×16 PCB)',     '158×118×1.6 mm · FR-4'),
    'frame-main-pcb':         ('메인 프레임 (8×12 PCB)',         '118×78×1.6 mm · FR-4'),
    'frame-5x13-pcb':         ('5×13 프레임 (PCB)',              '118×38×1.6 mm · FR-4'),
    'frame-m16-pcb':          ('중16 프레임 (2×16 PCB)',         '158×18×1.6 mm · FR-4'),
    'frame-m6-pcb':           ('중6 프레임 (2×6 PCB)',           '58×18×1.6 mm · FR-4'),
    'frame-s7-pcb':           ('소7 프레임 (1×7 PCB)',           '68×8×1.6 mm · 커넥팅로드/실린더 기둥'),
    'frame-s4-pcb':           ('소4 프레임 (1×4 PCB)',           '38×8×1.6 mm · 척추/플레넘 스플라이스'),
    'frame-s3-pcb':           ('소3 프레임 (1×3 PCB)',           '28×8×1.6 mm · 실린더/헤드 스플라이스'),
    'frame-s4-plastic':       ('소4 플라스틱 프레임',             '40×8×1.6 mm · 저마찰 ABS 피스톤 스커트'),
    'l-frame-2x6':            ('L자 프레임 2×6',                 '18×58×1.0 mm · SUS 304'),
    'l-frame-2x2':            ('L자 프레임 2×2',                 '18×18×1.0 mm · SUS 304'),
    'l-frame-6x6':            ('L자 프레임 6×6 (3D 피스톤 크라운)', '18×18×18 mm · SUS 304'),
    'l-frame-120-2x2':        ('120° L자 프레임 2×2 (M3 탭)',    '120° 절곡 · 60° V-뱅크 앵커 · SUS 304'),
    'dc-motor-400-rs':        ('DC 모터 400rpm',                 '60×40×20 mm · 6기통 고회전 구동'),
    'wheel-guide-40-yellow':  ('Ø40 노란 휠가이드',              'Ø40×8 mm · 크랭크 카운터웨이트'),
    'cpu-board-8m':           ('CPU 보드 8M (엔진 ECU)',         '83×61×14 mm · M1~M4 + OUT1~4'),
    'motor-drive-set':        ('DC 드라이브 보드 (확장)',        '50×50×17 mm · M5~M6 6모터 확장'),
    'battery-case-4aa':       ('AA 4구 배터리케이스 (6V)',       '74×62×18 mm · 전원부'),
    'led-board-red-s':        ('LED 보드 [S] 빨강',              'Bay 1/3 점화 플러그 LED'),
    'led-board-orange-s':     ('LED 보드 [S] 주황',              'Bay 2 점화 플러그 LED'),
    'led-board-green-s':      ('LED 보드 [S] 초록',              '엔진 운전 상태 LED'),
    's-hook-35':              ('후크 S35 (손목핀)',              '유효축 3.4 mm · 정확히 2장 밀착(3.2 mm)'),
    'bolt-m26x10':            ('M2.6×10 허브 볼트',              '크랭크축 중심 고정'),
    'bolt-m3x6':              ('M3×6 볼트',                      '표준 구조/서포트 체결'),
    'bolt-m3x10':             ('M3×10 볼트',                     '배터리팩 귀(2.5T) 전용'),
    'nut-m3':                 ('M3 육각 너트',                   'AF 5.5 · H 2.4 mm'),
    'cap-nut-m3':             ('M3 캡너트 (돔)',                 '크랭크핀 · 피스톤 돔 · 밸브커버 · 배기/흡기'),
    'support-spacer:5':       ('서포트 5 mm (크랭크핀 저널)',    'M3 암/수 · 허브볼트 +3.65mm 회피'),
    'support-spacer:10':      ('서포트 10 mm',                   '방진 다리 · 밸브커버 · LED 스탠드오프'),
    'support-spacer:15':      ('서포트 15 mm',                   '배기 헤더 런너 · ITB 흡기 벨로시티 스택'),
    'support-spacer:25':      ('서포트 25 mm',                   '400RPM 모터 마운트 기둥'),
    'support-spacer:30':      ('서포트 30 mm',                   '엔진 다이노 마운트 기둥'),
    'support-spacer:35':      ('서포트 35 mm',                   'V-밸리 인테이크 런너 기둥'),
}


def compute_bom():
    cnt = Counter()
    for p in STATIC_PARTS:
        key = f"support-spacer:{p['length']}" if p['id'] == 'support-spacer' else p['id']
        cnt[key] += 1
    # 동적부 (assemble.js 1:1 정확 집계):
    # MOD 03 × 6기통: wheel-guide-40-yellow(1) + bolt-m26x10(1) + support-spacer:5(1) + bolt-m3x6(1) + cap-nut-m3(1)
    cnt['wheel-guide-40-yellow'] += 6
    cnt['bolt-m26x10'] += 6
    cnt['support-spacer:5'] += 6
    cnt['bolt-m3x6'] += 6
    cnt['cap-nut-m3'] += 6
    # MOD 04 × 6기통: frame-s7-pcb(1) + frame-s4-plastic(1) + s-hook-35(1)
    #   + l-frame-6x6(1) + (bolt-m3x6 + nut-m3)×2 (크라운 2볼트) + bolt-m3x6(1) + cap-nut-m3(1) (크라운 중앙 돔)
    cnt['frame-s7-pcb'] += 6
    cnt['frame-s4-plastic'] += 6
    cnt['s-hook-35'] += 6
    cnt['l-frame-6x6'] += 6
    cnt['bolt-m3x6'] += 18
    cnt['nut-m3'] += 12
    cnt['cap-nut-m3'] += 6
    return cnt


def write_assembly_js(bom):
    ids = sorted({k.split(':')[0] for k in bom.keys()})
    js = [
        '// 자동 생성: python3 tools/engine_blueprint.py',
        '// 로보로보 7호 60° V6 6기통 400RPM 4행정 엔진 로봇 (ROBO-V6 400R)',
        f'export const SHEETS = {json.dumps(SHEETS, ensure_ascii=False, indent=2)};',
        f'export const ENG = {json.dumps(ENG, ensure_ascii=False, indent=2)};',
        f'export const ENGINE_PART_IDS = {json.dumps(ids, ensure_ascii=False)};',
        f'export const STATIC_PARTS = {json.dumps(STATIC_PARTS, ensure_ascii=False)};',
        'export default STATIC_PARTS;',
        '',
    ]
    out_path = os.path.join(SRC_DIR, 'assembly.js')
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(js))
    return out_path, ids


# ═══════════════════════════════════════════════════════════════════════
# ── KS B 0001 / ISO 128 A3 (1600×1131 px) 전문가용 설계도면 5면 생성
# ═══════════════════════════════════════════════════════════════════════
W, H = 1600, 1131


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def svg_defs():
    return '''<defs>
  <pattern id="hatchSteel" width="7" height="7" patternTransform="rotate(45)" patternUnits="userSpaceOnUse">
    <line x1="0" y1="0" x2="0" y2="7" stroke="#475569" stroke-width="0.9"/>
  </pattern>
  <pattern id="hatchPcb" width="6" height="6" patternTransform="rotate(-45)" patternUnits="userSpaceOnUse">
    <line x1="0" y1="0" x2="0" y2="6" stroke="#1e293b" stroke-width="0.7"/>
  </pattern>
  <pattern id="gridFine" width="20" height="20" patternUnits="userSpaceOnUse">
    <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#e2e8f0" stroke-width="0.45"/>
  </pattern>
  <marker id="arr" viewBox="0 0 10 6" refX="10" refY="3" markerWidth="8" markerHeight="5" orient="auto-start-reverse">
    <path d="M0,0 L10,3 L0,6 Z" fill="#1e3a8a"/>
  </marker>
  <marker id="arrRed" viewBox="0 0 10 6" refX="10" refY="3" markerWidth="8" markerHeight="5" orient="auto-start-reverse">
    <path d="M0,0 L10,3 L0,6 Z" fill="#dc2626"/>
  </marker>
  <marker id="dot" viewBox="0 0 6 6" refX="3" refY="3" markerWidth="5" markerHeight="5">
    <circle cx="3" cy="3" r="2.2" fill="#0f172a"/>
  </marker>
</defs>'''


def iso_sheet_frame(sheet_no, total_sheets, dwg_no, title_kr, title_en, scale_str, subtitle):
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Noto Sans KR, Pretendard, DejaVu Sans, sans-serif">',
        svg_defs(),
        f'<rect width="{W}" height="{H}" fill="#fcfcfd"/>',
        f'<rect x="18" y="18" width="{W-36}" height="{H-36}" fill="none" stroke="#0f172a" stroke-width="2.2"/>',
        f'<rect x="40" y="40" width="{W-80}" height="{H-80}" fill="none" stroke="#0f172a" stroke-width="1.3"/>',
    ]
    cw, rh = (W - 80) / 8, (H - 80) / 6
    for i in range(8):
        cx = 40 + (i + 0.5) * cw
        out.append(f'<text x="{cx:.1f}" y="33" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{i+1}</text>')
        out.append(f'<text x="{cx:.1f}" y="{H-25}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{i+1}</text>')
        if i > 0:
            x = 40 + i * cw
            out.append(f'<line x1="{x:.1f}" y1="18" x2="{x:.1f}" y2="40" stroke="#0f172a" stroke-width="0.9"/>')
            out.append(f'<line x1="{x:.1f}" y1="{H-40}" x2="{x:.1f}" y2="{H-18}" stroke="#0f172a" stroke-width="0.9"/>')
    for j, ch in enumerate('ABCDEF'):
        cy = 40 + (j + 0.5) * rh + 4
        out.append(f'<text x="29" y="{cy:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{ch}</text>')
        out.append(f'<text x="{W-29}" y="{cy:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">{ch}</text>')
        if j > 0:
            y = 40 + j * rh
            out.append(f'<line x1="18" y1="{y:.1f}" x2="40" y2="{y:.1f}" stroke="#0f172a" stroke-width="0.9"/>')
            out.append(f'<line x1="{W-40}" y1="{y:.1f}" x2="{W-18}" y2="{y:.1f}" stroke="#0f172a" stroke-width="0.9"/>')

    out.append(f'<rect x="40" y="40" width="{W-80}" height="34" fill="#0f172a"/>')
    out.append(f'<text x="54" y="62" font-size="14" font-weight="800" fill="#f8fafc">ROBO-V6 400R  |  {esc(title_kr)}</text>')
    out.append(f'<text x="{W-54}" y="61" text-anchor="end" font-size="11" fill="#93c5fd">{esc(subtitle)}</text>')

    tx, ty, tw, th = W - 540, H - 166, 500, 126
    out.append(f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>')
    for dy in (34, 68, 98):
        out.append(f'<line x1="{tx}" y1="{ty+dy}" x2="{tx+tw}" y2="{ty+dy}" stroke="#0f172a" stroke-width="1.1"/>')
    for dx in (145, 285, 400):
        out.append(f'<line x1="{tx+dx}" y1="{ty+68}" x2="{tx+dx}" y2="{ty+th}" stroke="#0f172a" stroke-width="1.0"/>')
    out.append(f'<text x="{tx+10}" y="{ty+13}" font-size="8.2" fill="#64748b">PROJECT / ASSEMBLY SYSTEM</text>')
    out.append(f'<text x="{tx+10}" y="{ty+28}" font-size="12" font-weight="800" fill="#0f172a">ROBOROBO KIT 7 · 60° V6 6기통 400RPM 4행정 엔진</text>')
    out.append(f'<text x="{tx+10}" y="{ty+46}" font-size="8.2" fill="#64748b">DRAWING TITLE</text>')
    out.append(f'<text x="{tx+10}" y="{ty+61}" font-size="9.6" font-weight="800" fill="#1e3a8a">{esc(title_en)} — {esc(title_kr.split("(")[0].strip())}</text>')
    out.append(f'<text x="{tx+8}" y="{ty+79}" font-size="7.8" fill="#64748b">DWG NO.</text>')
    out.append(f'<text x="{tx+8}" y="{ty+93}" font-size="10.8" font-weight="700" fill="#0f172a">{dwg_no}</text>')
    out.append(f'<text x="{tx+153}" y="{ty+79}" font-size="7.8" fill="#64748b">SCALE / UNITS</text>')
    out.append(f'<text x="{tx+153}" y="{ty+93}" font-size="10.5" font-weight="700" fill="#0f172a">{scale_str} (mm)</text>')
    out.append(f'<text x="{tx+292}" y="{ty+79}" font-size="7.8" fill="#64748b">3RD ANGLE</text>')
    px0, py0 = tx + 322, ty + 87
    out.append(f'<circle cx="{px0}" cy="{py0}" r="6.8" fill="none" stroke="#0f172a" stroke-width="1.1"/>')
    out.append(f'<circle cx="{px0}" cy="{py0}" r="3.4" fill="none" stroke="#0f172a" stroke-width="1.0"/>')
    out.append(f'<line x1="{px0-10}" y1="{py0}" x2="{px0+38}" y2="{py0}" stroke="#dc2626" stroke-width="0.6" stroke-dasharray="5,2,1,2"/>')
    out.append(f'<polygon points="{px0+13},{py0-4} {px0+31},{py0-7} {px0+31},{py0+7} {px0+13},{py0+4}" fill="none" stroke="#0f172a" stroke-width="1.1"/>')
    out.append(f'<text x="{tx+408}" y="{ty+79}" font-size="7.8" fill="#64748b">SHEET</text>')
    out.append(f'<text x="{tx+408}" y="{ty+93}" font-size="11.2" font-weight="800" fill="#0f172a">{sheet_no} / {total_sheets}</text>')
    out.append(f'<text x="{tx+8}" y="{ty+109}" font-size="7.8" fill="#64748b">GENERAL TOLERANCE</text>')
    out.append(f'<text x="{tx+8}" y="{ty+121}" font-size="8.8" font-weight="700" fill="#0f172a">LIN ±0.10 · ANG ±0.5°</text>')
    out.append(f'<text x="{tx+153}" y="{ty+109}" font-size="7.8" fill="#64748b">7-DISCIPLINE CDR</text>')
    out.append(f'<text x="{tx+153}" y="{ty+121}" font-size="8.5" font-weight="800" fill="#15803d">6×400RPM · 0 COL · 6×2T</text>')
    out.append(f'<text x="{tx+292}" y="{ty+109}" font-size="7.8" fill="#64748b">STANDARD</text>')
    out.append(f'<text x="{tx+292}" y="{ty+121}" font-size="8.8" font-weight="700" fill="#0f172a">KS B 0001 / ISO 128</text>')
    out.append(f'<text x="{tx+408}" y="{ty+109}" font-size="7.8" fill="#64748b">REV / SIZE</text>')
    out.append(f'<text x="{tx+408}" y="{ty+121}" font-size="9.5" font-weight="800" fill="#1e3a8a">REV B · A3</text>')
    return out


def dim_h(out, x1, x2, y, label, y_ref1=None, y_ref2=None, col='#1e3a8a'):
    if y_ref1 is not None:
        out.append(f'<line x1="{x1:.1f}" y1="{y_ref1:.1f}" x2="{x1:.1f}" y2="{y + (6 if y > y_ref1 else -6):.1f}" stroke="{col}" stroke-width="0.7" opacity="0.75"/>')
    if y_ref2 is not None:
        out.append(f'<line x1="{x2:.1f}" y1="{y_ref2:.1f}" x2="{x2:.1f}" y2="{y + (6 if y > y_ref2 else -6):.1f}" stroke="{col}" stroke-width="0.7" opacity="0.75"/>')
    out.append(f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="0.9" marker-start="url(#arr)" marker-end="url(#arr)"/>')
    mx = (x1 + x2) / 2.0
    tw = max(44, len(label) * 6.4 + 10)
    out.append(f'<rect x="{mx - tw/2:.1f}" y="{y - 8:.1f}" width="{tw:.1f}" height="15" fill="#fcfcfd"/>')
    out.append(f'<text x="{mx:.1f}" y="{y + 3.5:.1f}" text-anchor="middle" font-size="10" font-weight="700" fill="{col}">{esc(label)}</text>')


def dim_v(out, y1, y2, x, label, x_ref1=None, x_ref2=None, col='#1e3a8a'):
    if x_ref1 is not None:
        out.append(f'<line x1="{x_ref1:.1f}" y1="{y1:.1f}" x2="{x + (6 if x > x_ref1 else -6):.1f}" y2="{y1:.1f}" stroke="{col}" stroke-width="0.7" opacity="0.75"/>')
    if x_ref2 is not None:
        out.append(f'<line x1="{x_ref2:.1f}" y1="{y2:.1f}" x2="{x + (6 if x > x_ref2 else -6):.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="0.7" opacity="0.75"/>')
    out.append(f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="0.9" marker-start="url(#arr)" marker-end="url(#arr)"/>')
    my = (y1 + y2) / 2.0
    out.append(f'<g transform="translate({x - 5:.1f},{my:.1f}) rotate(-90)"><rect x="-32" y="-8" width="64" height="14" fill="#fcfcfd"/><text x="0" y="3" text-anchor="middle" font-size="10" font-weight="700" fill="{col}">{esc(label)}</text></g>')


def balloon(out, num, tx, ty, bx, by, col='#0f172a'):
    out.append(f'<line x1="{tx:.1f}" y1="{ty:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{col}" stroke-width="0.95" marker-start="url(#dot)"/>')
    out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="11" fill="#ffffff" stroke="{col}" stroke-width="1.3"/>')
    out.append(f'<text x="{bx:.1f}" y="{by+3.8:.1f}" text-anchor="middle" font-size="10" font-weight="800" fill="{col}">{num}</text>')


def draw_link_bar(out, p1, p2, w_px, fill, stroke='#0f172a', sw=1.4):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    L = math.hypot(dx, dy) or 1.0
    ang = math.degrees(math.atan2(dy, dx))
    r = w_px / 2.0
    out.append(f'<g transform="translate({p1[0]:.1f},{p1[1]:.1f}) rotate({ang:.2f})">'
               f'<rect x="{-r:.1f}" y="{-r:.1f}" width="{L + 2*r:.1f}" height="{w_px:.1f}" rx="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
               f'</g>')


def draw_v6_front(out, ox, oy, sc, deg720=30.0, show_balloons=False):
    """60° V6 정면도 (XY 단면 투영)."""
    st = solve_v6(deg720)
    def P(x, y): return (ox + x * sc, oy - y * sc)

    # 1) 다이노 스탠드 + 크랭크케이스 + 벌크헤드
    xL, yB = P(-59, Y_BASE + 1.6)
    out.append(f'<rect x="{xL:.1f}" y="{yB:.1f}" width="{118*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b" stroke="#0f172a"/>')
    for sx in (-55, 55):
        fx, fy = P(sx - 3, Y_BASE)
        out.append(f'<rect x="{fx:.1f}" y="{fy:.1f}" width="{6*sc:.1f}" height="{10*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
        mx, my = P(sx - 3, Y_DECK)
        out.append(f'<rect x="{mx:.1f}" y="{my:.1f}" width="{6*sc:.1f}" height="{30*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
    # 전자부품 실루엣 (배터리/CPU/확장보드)
    ex, ey = P(-40, Y_BASE + 19.6)
    out.append(f'<rect x="{ex:.1f}" y="{ey:.1f}" width="{80*sc:.1f}" height="{18*sc:.1f}" fill="#dcfce7" stroke="#15803d" stroke-width="1"/>')
    # 크랭크케이스 데크 + 벌크헤드
    dx0, dy0 = P(-59, Y_DECK + 1.6)
    out.append(f'<rect x="{dx0:.1f}" y="{dy0:.1f}" width="{118*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b" stroke="#0f172a"/>')
    bx0, by0 = P(-59, Y_BULK_TOP)
    out.append(f'<rect x="{bx0:.1f}" y="{by0:.1f}" width="{118*sc:.1f}" height="{78*sc:.1f}" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.3"/>')
    # V-밸리 척추 & 인테이크 플레넘
    vx0, vy0 = P(-19, Y_BULK_TOP + 1.6)
    out.append(f'<rect x="{vx0:.1f}" y="{vy0:.1f}" width="{38*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b"/>')
    Y_PLENUM = Y_BULK_TOP + 36.6
    for sx in (-15, 15):
        rx, ry = P(sx - 3, Y_PLENUM)
        out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{6*sc:.1f}" height="{35*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
        tx, ty = P(sx - 3, Y_PLENUM + 16.6)
        out.append(f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{6*sc:.1f}" height="{15*sc:.1f}" fill="#e2e8f0" stroke="#334155"/>')
        cx_t, cy_t = P(sx, Y_PLENUM + 19.6)
        out.append(f'<circle cx="{cx_t:.1f}" cy="{cy_t:.1f}" r="{3.2*sc:.1f}" fill="#94a3b8" stroke="#0f172a"/>')
    plx, ply = P(-19, Y_PLENUM + 1.6)
    out.append(f'<rect x="{plx:.1f}" y="{ply:.1f}" width="{38*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b" stroke="#0f172a"/>')
    # 중앙 점화 LED
    lx, ly = P(0, Y_PLENUM + 18)
    out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{4.5*sc:.1f}" fill="#ef4444" stroke="#991b1b" stroke-width="1.2"/>')

    # 좌/우 60° V-뱅크 구조 + 배기 헤더 + 밸브커버
    for side in (-1, +1):
        # 외측 실린더 벽 + 120° L자
        p1 = P(*bank_xy(side, S_OUTER_BASE, D_OUTER_BASE))
        p2 = P(*bank_xy(side, S_HEAD_DECK, D_OUTER_BASE))
        draw_link_bar(out, p1, p2, 3.2 * sc, '#334155', '#0f172a', 1.2)
        # 실린더 헤드 데크
        h1 = P(*bank_xy(side, S_HEAD_DECK + 0.8, D_HEAD_MID - 9))
        h2 = P(*bank_xy(side, S_HEAD_DECK + 0.8, D_HEAD_MID + 9))
        draw_link_bar(out, h1, h2, 2.8 * sc, '#1e293b', '#0f172a', 1.2)
        # 밸브 커버 캡
        v1 = P(*bank_xy(side, S_HEAD_DECK + 12.4, D_HEAD_MID - 9))
        v2 = P(*bank_xy(side, S_HEAD_DECK + 12.4, D_HEAD_MID + 9))
        draw_link_bar(out, v1, v2, 3.2 * sc, '#475569', '#0f172a', 1.3)
        # 배기 헤더 런너 + 콜렉터
        e1 = P(*bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 3.2))
        e2 = P(*bank_xy(side, S_PILLAR_MID, D_OUTER_BASE + 18.2))
        draw_link_bar(out, e1, e2, 5.5 * sc, '#cbd5e1', '#334155', 1.0)
        ex1 = P(*bank_xy(side, S_PILLAR_MID - 9, D_OUTER_BASE + 19.0))
        ex2 = P(*bank_xy(side, S_PILLAR_MID + 9, D_OUTER_BASE + 19.0))
        draw_link_bar(out, ex1, ex2, 3.0 * sc, '#1e293b', '#0f172a', 1.2)
        # 실린더 중심선
        c0 = P(side * X_CRANK, Y_CRANK)
        c1 = P(*bank_xy(side, S_HEAD_DECK + 24, 0))
        out.append(f'<line x1="{c0[0]:.1f}" y1="{c0[1]:.1f}" x2="{c1[0]:.1f}" y2="{c1[1]:.1f}" stroke="#dc2626" stroke-width="0.85" stroke-dasharray="6,3,1.5,3"/>')

    # Bay 1 (#1 좌, #2 우) 크랭크 + 커넥팅로드 + 3D 피스톤
    for c in st['cyls'][:2]:
        side = c['side']
        cx, cy = P(*c['C'])
        px, py = P(*c['P'])
        hx, hy = P(*c['H'])
        # 노란 Ø40 휠가이드
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{20*sc:.1f}" fill="#facc15" stroke="#a16207" stroke-width="1.5"/>')
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{4.2*sc:.1f}" fill="#475569" stroke="#0f172a"/>')
        # 커넥팅로드
        draw_link_bar(out, (px, py), (hx, hy), 7.5 * sc, '#3b82f6', '#1e3a8a', 1.3)
        # 크랭크핀 캡너트
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{3.6*sc:.1f}" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.2"/>')
        # 피스톤 스커트 + 3D 스테인리스 크라운
        u, _ = bank_uv(side)
        p_bot = P(c['H'][0] - 10 * u[0], c['H'][1] - 10 * u[1])
        p_top = P(c['H'][0] + 22 * u[0], c['H'][1] + 22 * u[1])
        draw_link_bar(out, p_bot, p_top, 8.0 * sc, '#334155', '#0f172a', 1.2)
        cr1 = P(*bank_xy(side, c['sH'] + 23.5, -9))
        cr2 = P(*bank_xy(side, c['sH'] + 23.5, +9))
        draw_link_bar(out, cr1, cr2, 3.8 * sc, '#cbd5e1', '#0f172a', 1.3)
        # 노란 S후크 손목핀
        out.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{3.2*sc:.1f}" fill="#eab308" stroke="#713f12" stroke-width="1.2"/>')

    # 60° V-각도 아크 표기
    c_mid = P(0, 40.2)
    out.append(f'<text x="{ox:.1f}" y="{oy - 208*sc:.1f}" text-anchor="middle" font-size="11" font-weight="800" fill="#dc2626">60° V-ANGLE (±30°)</text>')

    if show_balloons:
        balloon(out, '1', *P(0, Y_BASE), ox - 135, oy - 12)
        balloon(out, '2', *P(-55, Y_BULK_MID), ox - 165, oy - 110)
        balloon(out, '3', *P(-30, Y_CRANK), ox - 165, oy - 175)
        balloon(out, '4', *P(*bank_xy(-1, 78, 0)), ox - 165, oy - 260)
        balloon(out, '5', *P(*bank_xy(1, S_HEAD_DECK + 12, 0)), ox + 175, oy - 365)
        balloon(out, '6', *P(0, Y_PLENUM + 18), ox + 150, oy - 395)
        balloon(out, '7', *P(*bank_xy(1, S_PILLAR_MID, D_OUTER_BASE + 19)), ox + 195, oy - 245)


def draw_v6_side(out, ox, oy, sc, deg720=30.0):
    """60° V6 우측면도 (ZY 투영: 왼쪽 = 전면 -Z, 오른쪽 = 후면 +Z)."""
    st = solve_v6(deg720)
    def P(z, y): return (ox + z * sc, oy - y * sc)

    # 다이노 베이스 + 기둥 + 크랭크케이스 데크
    x0, y0 = P(-79, Y_BASE + 1.6)
    out.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{238*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b"/>')
    x1, y1 = P(-79, Y_DECK + 1.6)
    out.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{238*sc:.1f}" height="{1.6*sc:.1f}" fill="#1e293b"/>')
    for z in (-75, 45, 155):
        fx, fy = P(z - 3, Y_BASE)
        out.append(f'<rect x="{fx:.1f}" y="{fy:.1f}" width="{6*sc:.1f}" height="{10*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
        mx, my = P(z - 3, Y_DECK)
        out.append(f'<rect x="{mx:.1f}" y="{my:.1f}" width="{6*sc:.1f}" height="{30*sc:.1f}" fill="#cbd5e1" stroke="#334155"/>')
    # 전자부품 3종 (확장보드/CPU/배터리)
    for za, zb, col, lbl in ((-72.5, -22.5, '#dbeafe', 'A3 확장'), (-3, 58, '#dcfce7', 'CPU 8M'), (94, 156, '#fef3c7', 'AA×4')):
        rx, ry = P(za, Y_BASE + 18)
        out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{(zb-za)*sc:.1f}" height="{16.4*sc:.1f}" fill="{col}" stroke="#334155" stroke-width="0.9"/>')
        out.append(f'<text x="{(rx + (zb-za)*sc/2):.1f}" y="{ry + 11*sc:.1f}" text-anchor="middle" font-size="8.5" font-weight="700" fill="#0f172a">{lbl}</text>')

    # 3열 벌크헤드 + 3×400RPM 모터 + 노란 Ø40 크랭크 + 우측 뱅크 3기통(#2,#4,#6) 피스톤
    for b_idx, zw in enumerate(Z_BAYS):
        bx, by = P(zw, Y_BULK_TOP)
        out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{2.2*sc:.1f}" height="{78*sc:.1f}" fill="#334155"/>')
        # 400RPM 모터
        mx, my = P(zw - 36.4, 112.2)
        out.append(f'<rect x="{mx:.1f}" y="{my:.1f}" width="{33*sc:.1f}" height="{60*sc:.1f}" rx="3" fill="#475569" stroke="#0f172a"/>')
        out.append(f'<rect x="{mx + 5*sc:.1f}" y="{my + 18*sc:.1f}" width="{22*sc:.1f}" height="{20*sc:.1f}" fill="#22c55e" opacity="0.85"/>')
        out.append(f'<text x="{mx + 16*sc:.1f}" y="{my + 31*sc:.1f}" text-anchor="middle" font-size="7.5" font-weight="800" fill="#052e16">400</text>')
        # 노란 Ø40 크랭크 (측면 두께)
        wx, wy = P(zw - 46.6, Y_CRANK + 20)
        out.append(f'<rect x="{wx:.1f}" y="{wy:.1f}" width="{3.5*sc:.1f}" height="{40*sc:.1f}" fill="#facc15" stroke="#a16207"/>')
        # 우측 뱅크 피스톤 (#2, #4, #6)
        c = st['cyls'][b_idx * 2 + 1]
        z_crk2 = zw - 53.2
        _, py_top = bank_xy(1, c['sH'] + 24, 0)
        _, py_bot = bank_xy(1, c['sH'] - 10, 0)
        px0, py0 = P(z_crk2, py_top)
        out.append(f'<rect x="{px0:.1f}" y="{py0:.1f}" width="{18*sc:.1f}" height="{(py_top - py_bot)*sc:.1f}" fill="#cbd5e1" stroke="#0f172a" stroke-width="1.2"/>')
        out.append(f'<text x="{px0 + 9*sc:.1f}" y="{py0 - 4:.1f}" text-anchor="middle" font-size="8.5" font-weight="800" fill="#dc2626">#{c["idx"]}</text>')

    # 상단 실린더 블록 레일 + 밸브커버 + 배기 콜렉터
    _, y_low = bank_xy(1, S_LOWER_RAIL, D_OUTER_BASE)
    _, y_up = bank_xy(1, S_UPPER_RAIL, D_OUTER_BASE)
    _, y_vc = bank_xy(1, S_HEAD_DECK + 12.4, D_HEAD_MID)
    _, y_ex = bank_xy(1, S_PILLAR_MID, D_OUTER_BASE + 19)
    for yv, za, zb, h_mm, fill in (
        (y_low, -68.6, 149.4, 5, '#1e293b'),
        (y_up,  -68.6, 149.4, 5, '#1e293b'),
        (y_vc,  -68.6, 149.4, 7, '#475569'),
        (y_ex,  -48.6, 109.4, 6, '#94a3b8'),
    ):
        rx, ry = P(za, yv + h_mm / 2)
        out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{(zb-za)*sc:.1f}" height="{h_mm*sc:.1f}" fill="{fill}" stroke="#0f172a" stroke-width="0.9"/>')
    # 점화 LED 3기 + 상태 LED 1기
    Y_PLENUM = Y_BULK_TOP + 36.6
    for lz, col in ((-86.4, '#22c55e'), (-32.8, '#ef4444'), (27.2, '#f97316'), (97.2, '#ef4444')):
        lx, ly = P(lz, Y_PLENUM + 20)
        out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{4.2*sc:.1f}" fill="{col}" stroke="#0f172a"/>')


def build_sheet_01(bom):
    out = iso_sheet_frame(1, 5, 'DWG-V6-001', '전체 조립도 (정면/측면 투상도 · 60° V6 정밀 부품표)',
                          'GENERAL ASSEMBLY & BILL OF MATERIALS', '1 : 0.45',
                          '60° V6 6기통 400RPM 4행정 엔진 · 전선 0 · 7대 CDR 0건')
    out.append('<rect x="52" y="84" width="990" height="994" fill="url(#gridFine)" stroke="#cbd5e1"/>')
    out.append('<text x="68" y="106" font-size="12" font-weight="800" fill="#0f172a">FRONT ELEVATION (정면도 — 60° V-BANK 단면 · θ=30°)</text>')
    draw_v6_front(out, 320, 560, 1.82, deg720=30.0, show_balloons=True)
    dim_h(out, 320 - 59 * 1.82, 320 + 59 * 1.82, 586, '베이스 폭 118.0', 560, 560)
    dim_v(out, 560 - 200 * 1.82, 560, 108, '전고 202.0', 220, 220)

    out.append('<text x="68" y="636" font-size="12" font-weight="800" fill="#0f172a">RIGHT SIDE ELEVATION (우측면도 — 3열 70mm 피치 · 6×400RPM 모터 · 3-into-1 배기)</text>')
    draw_v6_side(out, 450, 1020, 1.72, deg720=30.0)
    dim_h(out, 450 - 79 * 1.72, 450 + 159 * 1.72, 1052, '전장 238.0 (3베이 × 70.0 피치)', 1020, 1020)

    # 우측 정밀 BOM 테이블
    bx, by, bw = 1056, 84, 492
    out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="868" fill="#ffffff" stroke="#0f172a" stroke-width="1.3"/>')
    out.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="28" fill="#1e3a8a"/>')
    out.append(f'<text x="{bx+10}" y="{by+18}" font-size="11" font-weight="800" fill="#ffffff">BILL OF MATERIALS (실물 3D 부품 1:1 정밀 집계)</text>')
    y = by + 44
    out.append(f'<text x="{bx+8}" y="{y}" font-size="9" font-weight="800" fill="#334155">NO</text>')
    out.append(f'<text x="{bx+34}" y="{y}" font-size="9" font-weight="800" fill="#334155">부품명 (KIT 7)</text>')
    out.append(f'<text x="{bx+260}" y="{y}" font-size="9" font-weight="800" fill="#334155">규격 / 역할</text>')
    out.append(f'<text x="{bx+bw-12}" y="{y}" text-anchor="end" font-size="9" font-weight="800" fill="#334155">수량</text>')
    out.append(f'<line x1="{bx}" y1="{y+5}" x2="{bx+bw}" y2="{y+5}" stroke="#0f172a" stroke-width="1"/>')
    y += 20
    total_qty = sum(bom.values())
    for idx, (k, q) in enumerate(sorted(bom.items(), key=lambda kv: (-kv[1], kv[0])), 1):
        lbl, note = PART_LABELS.get(k, (k, ''))
        if idx % 2 == 0:
            out.append(f'<rect x="{bx+1}" y="{y-12}" width="{bw-2}" height="21" fill="#f8fafc"/>')
        out.append(f'<text x="{bx+10}" y="{y}" font-size="8.6" font-weight="700" fill="#475569">{idx:02d}</text>')
        out.append(f'<text x="{bx+34}" y="{y}" font-size="8.8" font-weight="700" fill="#0f172a">{esc(lbl)}</text>')
        out.append(f'<text x="{bx+260}" y="{y}" font-size="8.0" fill="#475569">{esc(note[:28])}</text>')
        out.append(f'<text x="{bx+bw-12}" y="{y}" text-anchor="end" font-size="9.2" font-weight="800" fill="#1e3a8a">{q}</text>')
        y += 21.5
    out.append(f'<line x1="{bx}" y1="{by+836}" x2="{bx+bw}" y2="{by+836}" stroke="#0f172a" stroke-width="1.2"/>')
    out.append(f'<text x="{bx+12}" y="{by+856}" font-size="10.2" font-weight="800" fill="#0f172a">총 부품 수 (전선 0 · 6×400RPM · 6×S후크 2T)</text>')
    out.append(f'<text x="{bx+bw-12}" y="{by+856}" text-anchor="end" font-size="11.5" font-weight="800" fill="#dc2626">{total_qty} EA</text>')
    out.append('</svg>')
    return '\n'.join(out)


def build_sheet_02():
    out = iso_sheet_frame(2, 5, 'DWG-V6-002', '60° V6 실린더 단면도 · Z-축 공차 누적 스택업',
                          '60° V-BANK CROSS-SECTION & AXIAL STACKUP', '1 : 0.30',
                          '120° L자 60° 뱅크 · 18×18mm 3D 피스톤 크라운 · 70mm 베이 피치')
    out.append('<rect x="52" y="84" width="760" height="994" fill="url(#gridFine)" stroke="#cbd5e1"/>')
    out.append('<text x="68" y="108" font-size="12" font-weight="800" fill="#0f172a">SECTION A-A · 60° V-BANK &amp; PISTON BORE CLEARANCE (확대 단면도)</text>')
    draw_v6_front(out, 430, 880, 3.25, deg720=0.0, show_balloons=False)
    # 핵심 공차 주석 박스
    out.append('<rect x="830" y="84" width="718" height="430" fill="#ffffff" stroke="#0f172a" stroke-width="1.2"/>')
    out.append('<rect x="830" y="84" width="718" height="28" fill="#0f172a"/>')
    out.append('<text x="844" y="102" font-size="11" font-weight="800" fill="#ffffff">AXIAL Z-STACKUP (1개 베이 = 70.0 mm 피치 · 간섭 0.000 mm)</text>')
    rows = [
        ('벌크헤드 (메인 PCB 1.6T)',     'Z_w .. Z_w+1.6',       'Z_w = -10.6 / +59.4 / +129.4'),
        ('후면 보강 리브 (L자 2×6)',     'Z_b .. Z_b+1.0 (+너트)', '최대 돌출 Z_b+3.4 (다음 베이 캡너트와 +5.8mm 여유)'),
        ('400RPM 모터 기둥 (서포트 25)',  'Z_w-25.0 .. Z_w',      '4×서포트 25 + 후면 M3×6 + 전면 너트'),
        ('400RPM 모터 본체 (60×40×20)',   'Z_w-36.4 .. Z_w-3.4',  '벌크헤드와 +3.4mm 이격 · 출력축 Z_w-43.6'),
        ('노란 Ø40 크랭크 카운터웨이트',   'Z_w-46.6 .. Z_w-38.3', '허브-모터 +1.9mm · 전면 평면 Z_wg = Z_w-46.6'),
        ('규칙 5.5 크랭크핀 (서포트 5)',   'Z_w-51.6 .. Z_w-46.6', '중심 허브볼트(1.35mm) 대비 +3.65mm 완전 회피'),
        ('CRANK L1 · 커넥팅로드 (소7)',   'Z_w-53.2 .. Z_w-51.6', 'L=60.0mm · 캡너트 돔 끝 Z_w-59.2'),
        ('CRANK L2 · 3D 피스톤 어셈블리',  'Z_w-54.8 .. Z_w-35.2', '소4 스커트 + L자 6×6 18×18mm 크라운 + S후크(2T)'),
    ]
    yy = 136
    for lbl, rng, note in rows:
        out.append(f'<text x="844" y="{yy}" font-size="10.2" font-weight="800" fill="#0f172a">{esc(lbl)}</text>')
        out.append(f'<text x="1080" y="{yy}" font-size="9.8" font-weight="700" fill="#1d4ed8">{esc(rng)}</text>')
        out.append(f'<text x="1225" y="{yy}" font-size="9.2" fill="#334155">{esc(note)}</text>')
        out.append(f'<line x1="840" y1="{yy+10}" x2="1538" y2="{yy+10}" stroke="#e2e8f0"/>')
        yy += 46

    # 하단 V-뱅크 간극 검증표
    out.append('<rect x="830" y="530" width="718" height="390" fill="#ffffff" stroke="#0f172a" stroke-width="1.2"/>')
    out.append('<rect x="830" y="530" width="718" height="28" fill="#15803d"/>')
    out.append('<text x="844" y="548" font-size="11" font-weight="800" fill="#ffffff">60° V-BANK CLEARANCE &amp; FASTENER VERIFICATION</text>')
    checks = [
        '1. 좌/우 뱅크 축 각도: l-frame-120-2x2 (120° 절곡) → 수직 대비 ±30.0° = 정확히 60.0° V6',
        '2. 3D 피스톤 크라운(l-frame-6x6, d∈[-9, +9]) ↔ 외측 실린더 벽(d=+10.62): +1.62 mm 정밀 클리어런스',
        '3. 커넥팅로드(소7, s≥41에서 max|d|=7.45mm) ↔ 120° L자 내면(d=+9.62mm): +2.17 mm 여유',
        '4. TDC 피스톤 돔 최상단(s=100.0mm) ↔ 60° 실린더 헤드 데크(s=107.62mm): +7.62 mm 연소실 간극',
        '5. 모든 S후크(s-hook-35) 6개: 커넥팅로드(1.6T) + 피스톤 스커트(1.6T) = 3.20mm ≤ 3.40mm (간극 0.000mm)',
        '6. 배터리케이스(실물 귀 2.5T) 전용 M3×10 볼트 적용 (그립 4.1mm, 잉여 3.5mm ≤ 4.0mm)',
        '7. 6개 DC 400RPM 모터 제어: CPU Board 8M (M1~M4) + Motor Drive Set (M5~M6) = 6축 완전 제어',
        '8. 전선(케이블) 지오메트리 0건 (규칙 10.8) · 헛바퀴 0건 (규칙 2.5)',
    ]
    yy = 584
    for ch in checks:
        out.append(f'<text x="846" y="{yy}" font-size="10.2" font-weight="700" fill="#0f172a">{esc(ch)}</text>')
        yy += 40
    out.append('</svg>')
    return '\n'.join(out)


def build_sheet_03():
    out = iso_sheet_frame(3, 5, 'DWG-V6-003', '720° 4행정 점화 위상 · 변위 곡선',
                          '6-CYL 720° KINEMATICS & FIRING', 'GRAPH',
                          '점화 순서 1-2-3-4-5-6 · 120° 등간격 폭발 · 400RPM (초당 6.67회전)')
    # 상단 그래프: 6기통 피스톤 변위 s_H(deg) (0~720°)
    gx, gy, gw, gh = 90, 110, 1420, 410
    out.append(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="#ffffff" stroke="#0f172a" stroke-width="1.3"/>')
    out.append(f'<text x="{gx+12}" y="{gy+22}" font-size="11.5" font-weight="800" fill="#0f172a">PISTON STROKE DISPLACEMENT s_H(θ) — 6기통 120° 위상 파동 (BDC 50mm ↔ TDC 70mm, 행정 20mm)</text>')
    for deg in range(0, 721, 60):
        xx = gx + 55 + (deg / 720.0) * (gw - 90)
        out.append(f'<line x1="{xx:.1f}" y1="{gy+36}" x2="{xx:.1f}" y2="{gy+gh-36}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{xx:.1f}" y="{gy+gh-16}" text-anchor="middle" font-size="10" font-weight="700" fill="#334155">{deg}°</text>')
    colors = ['#dc2626', '#2563eb', '#ea580c', '#0891b2', '#7c3aed', '#16a34a']
    for ci_idx, c in enumerate(CYLINDERS):
        pts = []
        for deg in range(0, 721, 6):
            st = solve_v6(deg)['cyls'][ci_idx]
            xx = gx + 55 + (deg / 720.0) * (gw - 90)
            yy = gy + gh - 50 - ((st['sH'] - 50.0) / 20.0) * (gh - 110)
            pts.append(f'{xx:.1f},{yy:.1f}')
        out.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{colors[ci_idx]}" stroke-width="2.2"/>')
        lx = gx + 70 + ci_idx * 220
        out.append(f'<line x1="{lx}" y1="{gy+46}" x2="{lx+24}" y2="{gy+46}" stroke="{colors[ci_idx]}" stroke-width="3"/>')
        out.append(f'<text x="{lx+30}" y="{gy+50}" font-size="10" font-weight="800" fill="{colors[ci_idx]}">{esc(c["label"])} ({int(c["phase"])}°)</text>')

    # 하단 좌측: 720° 4행정 타이밍 차트 (6기통 바 차트)
    tx, ty, tw, th = 90, 545, 910, 480
    out.append(f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" fill="#ffffff" stroke="#0f172a" stroke-width="1.3"/>')
    out.append(f'<rect x="{tx}" y="{ty}" width="{tw}" height="28" fill="#1e3a8a"/>')
    out.append(f'<text x="{tx+12}" y="{ty+19}" font-size="11" font-weight="800" fill="#ffffff">720° 4-STROKE FIRING CHART (매 120°마다 연속 폭발 토크 발생)</text>')
    scols = {'폭발': ('#fecaca', '#b91c1c'), '배기': ('#fef3c7', '#92400e'), '흡입': ('#dbeafe', '#1d4ed8'), '압축': ('#dcfce7', '#15803d')}
    for ci_idx, c in enumerate(CYLINDERS):
        ry = ty + 54 + ci_idx * 64
        out.append(f'<text x="{tx+16}" y="{ry+24}" font-size="11" font-weight="800" fill="#0f172a">CYL #{c["idx"]}</text>')
        for step in range(4):
            seg_start = (c['phase'] + step * 180.0) % 720.0
            sname = ['폭발', '배기', '흡입', '압축'][step]
            bg, fg = scols[sname]
            segs = [(seg_start, seg_start + 180.0)] if seg_start + 180.0 <= 720.0 else [(seg_start, 720.0), (0.0, seg_start + 180.0 - 720.0)]
            for a, b in segs:
                x1 = tx + 96 + (a / 720.0) * (tw - 120)
                w1 = ((b - a) / 720.0) * (tw - 120)
                out.append(f'<rect x="{x1:.1f}" y="{ry}" width="{w1:.1f}" height="38" fill="{bg}" stroke="{fg}" stroke-width="1"/>')
                if w1 > 44:
                    out.append(f'<text x="{x1 + w1/2:.1f}" y="{ry+23}" text-anchor="middle" font-size="10" font-weight="800" fill="{fg}">{sname}</text>')
        fx = tx + 96 + (c['phase'] / 720.0) * (tw - 120)
        out.append(f'<circle cx="{fx:.1f}" cy="{ry+19}" r="7" fill="#dc2626" stroke="#ffffff" stroke-width="1.5"/>')

    # 하단 우측: 400RPM 성능 요약 카드
    px, py = 1020, 545
    out.append(f'<rect x="{px}" y="{py}" width="490" height="390" fill="#f8fafc" stroke="#0f172a" stroke-width="1.2"/>')
    out.append(f'<rect x="{px}" y="{py}" width="490" height="28" fill="#dc2626"/>')
    out.append(f'<text x="{px+12}" y="{py+19}" font-size="11" font-weight="800" fill="#ffffff">ROBO-V6 400R PERFORMANCE SPEC</text>')
    specs = [
        ('엔진 형식', '60° V6 6기통 4행정 오픈 컷어웨이'),
        ('구동 모터', 'DC 400 RPM (dc-motor-400-rs) × 6기'),
        ('최고 회전수', '400 RPM (6.67 rev/s · 초당 20회 폭발!)'),
        ('슬로우 모드', '1/6 배속 관찰 모드 (피스톤 파동/점화 관찰)'),
        ('보어 × 행정', '18.0 mm (3D 크라운) × 20.0 mm (R=10)'),
        ('커넥팅로드 비', 'L = 60.0 mm · λ = R/L = 0.1667'),
        ('점화 순서', '1 - 2 - 3 - 4 - 5 - 6 (120° 등간격)'),
        ('제어 아키텍처', 'CPU 8M (M1~4, OUT1~4) + A3 확장 (M5~6)'),
    ]
    yy = py + 58
    for k, v in specs:
        out.append(f'<text x="{px+16}" y="{yy}" font-size="10.2" font-weight="800" fill="#475569">{esc(k)}</text>')
        out.append(f'<text x="{px+145}" y="{yy}" font-size="10.5" font-weight="700" fill="#0f172a">{esc(v)}</text>')
        yy += 40
    out.append('</svg>')
    return '\n'.join(out)


def build_sheet_04():
    out = iso_sheet_frame(4, 5, 'DWG-V6-004', '핵심 메커니즘 확대 상세도 (크랭크핀 저널 · S후크 · 3D 피스톤)',
                          'MECHANISM DETAIL ZOOM-IN (RULE 10.6)', '2 : 1',
                          '규칙 5.5 L=5 크랭크핀 · 규칙 5.2 S후크 2장 밀착 · 3D 스테인리스 크라운')
    panels = [
        (60,  92, 470, 820, 'DETAIL A · 규칙 5.5 크랭크핀 저널 (허브볼트 회피)', '#1e3a8a'),
        (560, 92, 470, 820, 'DETAIL B · 규칙 5.2 S후크 2장 밀착 손목핀', '#b45309'),
        (1060,92, 480, 820, 'DETAIL C · 3D 스테인리스 피스톤 크라운 (L자 6×6)', '#15803d'),
    ]
    for x, y, w, h, title, col in panels:
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff" stroke="#0f172a" stroke-width="1.3"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="30" fill="{col}"/>')
        out.append(f'<text x="{x+12}" y="{y+20}" font-size="10.8" font-weight="800" fill="#ffffff">{esc(title)}</text>')

    # DETAIL A 도식 (라벨 겹침 0건 배치)
    ax, ay = 135, 290
    out.append(f'<rect x="{ax}" y="{ay}" width="32" height="240" fill="#facc15" stroke="#a16207" stroke-width="1.6"/>')
    out.append(f'<text x="{ax+16}" y="{ay-12}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#a16207">Ø40 노란 크랭크</text>')
    out.append(f'<rect x="{ax+32}" y="{ay+112}" width="16" height="24" fill="#64748b" stroke="#0f172a"/>')
    out.append(f'<line x1="{ax+48}" y1="{ay+124}" x2="{ax+162}" y2="{ay+148}" stroke="#475569" stroke-width="0.9"/>')
    out.append(f'<text x="{ax+166}" y="{ay+152}" font-size="9.2" font-weight="700" fill="#475569">허브볼트 M2.6 (1.35mm)</text>')
    out.append(f'<rect x="{ax+32}" y="{ay+24}" width="62" height="28" fill="#cbd5e1" stroke="#0f172a" stroke-width="1.4"/>')
    out.append(f'<text x="{ax+63}" y="{ay+42}" text-anchor="middle" font-size="9" font-weight="800" fill="#0f172a">서포트 5</text>')
    out.append(f'<rect x="{ax+94}" y="{ay+10}" width="22" height="190" fill="#3b82f6" stroke="#1e3a8a" stroke-width="1.5"/>')
    out.append(f'<text x="{ax+105}" y="{ay+220}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#1e3a8a">커넥팅로드 (L1)</text>')
    out.append(f'<path d="M {ax+116},{ay+22} L {ax+152},{ay+22} A 16,16 0 0,1 {ax+152},{ay+54} L {ax+116},{ay+54} Z" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.4"/>')
    out.append(f'<text x="{ax+146}" y="{ay+10}" font-size="9.2" font-weight="800" fill="#0f172a">캡너트 돔</text>')
    dim_h(out, ax + 48, ax + 94, ay + 84, '+3.65 mm 회피', ay + 112, ay + 52, '#dc2626')
    notes_a = [
        '• 거치부: 노란 Ø40 휠가이드 r=10mm 구멍 + 후면 M3×6 볼트',
        '• 이송부: 서포트 5 (L=5.0mm) 크랭크핀 저널',
        '• 충돌 방지: 중심 M2.6 허브볼트 머리(1.35mm)와 +3.65mm 영구 이격',
        '• 이탈 방지: 전면 M3 캡너트(FEM 내측, 돔 외측)로 축방향 고정',
    ]
    for i, t in enumerate(notes_a):
        out.append(f'<text x="76" y="{630 + i*34}" font-size="9.8" font-weight="700" fill="#0f172a">{esc(t)}</text>')

    # DETAIL B 도식 (라벨 상/하단 여유 확보)
    bx, by = 685, 290
    out.append(f'<rect x="{bx}" y="{by}" width="32" height="220" fill="#3b82f6" stroke="#1e3a8a" stroke-width="1.5"/>')
    out.append(f'<text x="{bx+8}" y="{by-30}" text-anchor="end" font-size="9.5" font-weight="800" fill="#1e3a8a">L1 로드 (1.6T)</text>')
    out.append(f'<line x1="{bx+16}" y1="{by}" x2="{bx+6}" y2="{by-24}" stroke="#1e3a8a" stroke-width="0.9"/>')
    out.append(f'<rect x="{bx+32}" y="{by-20}" width="32" height="240" fill="#334155" stroke="#0f172a" stroke-width="1.5"/>')
    out.append(f'<text x="{bx+54}" y="{by+242}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#0f172a">L2 피스톤 (1.6T)</text>')
    out.append(f'<rect x="{bx+64}" y="{by+78}" width="26" height="54" rx="4" fill="#eab308" stroke="#713f12" stroke-width="1.5"/>')
    out.append(f'<rect x="{bx-4}" y="{by+92}" width="68" height="26" fill="#facc15" stroke="#713f12" stroke-width="1.4"/>')
    out.append(f'<polygon points="{bx-4},{by+86} {bx-38},{by+105} {bx-4},{by+124}" fill="#eab308" stroke="#713f12" stroke-width="1.4"/>')
    dim_h(out, bx, bx + 64, by + 166, '합계 3.20 ≤ 3.40 mm', by + 120, by + 120, '#15803d')
    notes_b = [
        '• 규칙 5.2.1 엄수: S후크 6개 전부 정확히 2장 체결 (3장 적층 0건)',
        '• 규칙 5.2.2 엄수: L1(로드) ↔ L2(피스톤) 면 간극 0.000 mm 밀착',
        '• 유효 축 길이: 3.40 mm (체결 두께 1.6 + 1.6 = 3.20 mm, 여유 +0.20 mm)',
        '• 바브 간섭 검증: 노란 Ø40 크랭크 면과 +2.30 mm 여유 확보',
    ]
    for i, t in enumerate(notes_b):
        out.append(f'<text x="576" y="{630 + i*34}" font-size="9.8" font-weight="700" fill="#0f172a">{esc(t)}</text>')

    # DETAIL C 도식 (돔 라벨 상단 +14px 여유)
    cx, cy = 1230, 265
    out.append(f'<rect x="{cx-30}" y="{cy+90}" width="60" height="190" fill="#334155" stroke="#0f172a" stroke-width="1.5"/>')
    out.append(f'<rect x="{cx-90}" y="{cy+55}" width="180" height="35" fill="#cbd5e1" stroke="#0f172a" stroke-width="1.8"/>')
    out.append(f'<path d="M {cx-22},{cy+55} L {cx-22},{cy+26} A 22,22 0 0,1 {cx+22},{cy+26} L {cx+22},{cy+55} Z" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.5"/>')
    out.append(f'<circle cx="{cx}" cy="{cy+220}" r="14" fill="#eab308" stroke="#713f12" stroke-width="1.5"/>')
    out.append(f'<text x="{cx}" y="{cy-6}" text-anchor="middle" font-size="10" font-weight="800" fill="#15803d">중앙 캡너트 돔 (s=H+30)</text>')
    out.append(f'<text x="{cx}" y="{cy+77}" text-anchor="middle" font-size="10" font-weight="800" fill="#0f172a">18×18mm SUS 크라운 (L자 6×6)</text>')
    out.append(f'<text x="{cx}" y="{cy+224}" text-anchor="middle" font-size="8.5" font-weight="800" fill="#422006">S35</text>')
    dim_h(out, cx - 90, cx + 90, cy + 310, '3D 피스톤 헤드 폭 18.0 mm', cy + 90, cy + 90)
    notes_c = [
        '• 피스톤 스커트: frame-s4-plastic (H-10, H, H+10, H+20)',
        '• 3D 크라운: l-frame-6x6 (H+10, H+20 2볼트 강결 → 무회전)',
        '• 크라운 깊이: +Z 방향 18.0 mm 입체 헤드 + 중앙 캡너트 돔',
        '• 실린더 클리어런스: 외측 벽면(+10.62) 대비 +1.62 mm 정밀 런닝핏',
    ]
    for i, t in enumerate(notes_c):
        out.append(f'<text x="1076" y="{630 + i*34}" font-size="9.8" font-weight="700" fill="#0f172a">{esc(t)}</text>')

    out.append('</svg>')
    return '\n'.join(out)


def build_sheet_05():
    out = iso_sheet_frame(5, 5, 'DWG-V6-005', '모듈별 조립 시퀀스 (MOD 01 ~ MOD 05)',
                          'MODULAR ASSEMBLY SEQUENCE & EXPLODED GUIDE', 'SCHEMATIC',
                          '5개 모듈 순차 조립 · 연속 볼트/너트 1단계 그룹화 · 전 부품 완전 분해')
    mods = [
        ('MOD 01', '엔진 다이노 스탠드 · 전원 · 6모터 ECU', '#0f172a', [
            '1. 서포트 10 × 6 방진 다리 + 하부 다이노 베이스(빅메인 + 메인) 조립',
            '2. 하부 스플라이스(중16 × 2) M3×6 + 너트 16조 체결',
            '3. 전면 Motor Drive Set(M5~6) · 중앙 CPU 8M(M1~4) · 후면 배터리(M3×10) 장착',
            '4. 서포트 30 × 6 엔진 마운트 기둥을 방진 다리 수나사에 직결',
        ]),
        ('MOD 02', 'V6 크랭크케이스 · 3열 벌크헤드 · V-척추', '#1e3a8a', [
            '1. 크랭크케이스 오일팬 데크(238×118) + 하부 스플라이스 장착',
            '2. 3열 메인 베어링 벌크헤드(z=-10.6, +59.4, +129.4) + L자 2×6 리브 6기 체결',
            '3. 각 벌크헤드 상단 전면 L자 2×2 앵커 18기 체결 (볼트머리 내측)',
            '4. 중앙 V-밸리 척추 데크(5×13 × 2 + 소4 스플라이스) 체결',
        ]),
        ('MOD 03', '6기통 400RPM 모터 · 노란 Ø40 크랭크', '#b45309', [
            '1. 3열 벌크헤드 좌/우(x=±30, y=82.2)에 서포트 25 × 24기 설치',
            '2. 6×DC 400RPM 모터 장착 (전면 너트 24개)',
            '3. 6×노란 Ø40 휠가이드를 120° 등간격 위상(0°/120°/240°/360°/480°/600°)으로 축 결합',
            '4. M2.6×10 허브볼트 + r=10 서포트 5 크랭크핀 저널 + 후면 M3×6 장착',
        ]),
        ('MOD 04', '6기통 커넥팅로드 · 3D 스테인리스 피스톤', '#dc2626', [
            '1. 6×60mm 커넥팅로드(소7, CRANK L1)를 크랭크핀 저널에 끼우고 전면 캡너트 체결',
            '2. 6×피스톤 스커트(소4 플라스틱) + L자 6×6 3D 크라운 + 중앙 캡너트 돔 조립',
            '3. 6×후크 S35 손목핀으로 로드(L1)와 피스톤(L2)을 정확히 2장(3.20mm) 밀착 체결',
            '4. 0°~720° 수동 회전으로 6기통 등간격 피스톤 파동 · 0간섭 최종 확인',
        ]),
        ('MOD 05', '60° V-뱅크 실린더 · 헤드 · 인테이크 · 배기', '#15803d', [
            '1. 6×120° L자 브래킷 장착 → 좌/우 60° 오픈 컷어웨이 실린더 블록 프레임 조립',
            '2. 60° 실린더 헤드 데크 + 서포트 10 × 16 + 밸브커버 + 크롬풍 캡너트 × 16 체결',
            '3. 좌/우 외측 3-into-1 실버 배기 헤더 매니폴드 (서포트 15 × 6 + 중16 × 2) 장착',
            '4. V-밸리 인테이크 플레넘 + 6×ITB 벨로시티 스택 + 4×점화/운전 LED 장착 완료',
        ]),
    ]
    coords = [(64, 96, 470, 420), (565, 96, 470, 420), (1066, 96, 470, 420),
              (64, 540, 470, 420), (565, 540, 470, 420)]
    for (mno, mtitle, col, steps), (x, y, w, h) in zip(mods, coords):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#ffffff" stroke="{col}" stroke-width="1.8"/>')
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="38" rx="6" fill="{col}"/>')
        out.append(f'<text x="{x+14}" y="{y+24}" font-size="11.5" font-weight="800" fill="#ffffff">{mno} · {esc(mtitle)}</text>')
        yy = y + 72
        for st_line in steps:
            out.append(f'<text x="{x+16}" y="{yy}" font-size="10.2" font-weight="700" fill="#0f172a">{esc(st_line)}</text>')
            yy += 78
    out.append('</svg>')
    return '\n'.join(out)


def write_docs_and_sheets(bom):
    sheets = [
        ('sheet_01.svg', build_sheet_01(bom)),
        ('sheet_02.svg', build_sheet_02()),
        ('sheet_03.svg', build_sheet_03()),
        ('sheet_04.svg', build_sheet_04()),
        ('sheet_05.svg', build_sheet_05()),
    ]
    for fn, content in sheets:
        with open(os.path.join(SHEETS_DIR, fn), 'w', encoding='utf-8') as f:
            f.write(content)

    # BLUEPRINT.md
    total_qty = sum(bom.values())
    md = [
        '# ROBO-V6 400R — 60° V6 6기통 400RPM 4행정 엔진 설계도서',
        '',
        '로보로보 7호 키트 정품 부품만으로 구현한 **리얼 3D 60° V6 6기통 400RPM 4행정 컷어웨이 엔진**입니다.',
        '',
        '## 1. 핵심 제원',
        '| 항목 | 사양 |',
        '|---|---|',
        '| 엔진 형식 | 60° V6 6기통 4행정 오픈 컷어웨이 (좌 뱅크 #1·#3·#5 / 우 뱅크 #2·#4·#6) |',
        '| 구동 모터 | `dc-motor-400-rs` (400 RPM) × 6기 |',
        '| 제어부 | `cpu-board-8m` (M1~M4, OUT1~4) + `motor-drive-set` (M5~M6) |',
        '| 크랭크 · 행정 | 노란 Ø40 카운터웨이트 × 6 · 반경 `R=10 mm` · 행정 `20.0 mm` |',
        '| 커넥팅로드 · 피스톤 | `frame-s7-pcb` (`L=60 mm`, `λ=0.167`) + `l-frame-6x6` `18×18 mm` 3D 스테인리스 크라운 × 6 |',
        '| 점화 순서 | `1 - 2 - 3 - 4 - 5 - 6` (`120°` 등간격 4행정 폭발) |',
        '| S후크 손목핀 | `s-hook-35` × 6 (전량 정확히 2장 `3.20 mm ≤ 3.40 mm`, 간극 `0.000 mm`) |',
        f'| 총 부품 수 | **{total_qty} EA** (전선 `0`건 · 헛바퀴 `0`건) |',
        '',
        '## 2. KS/ISO A3 설계도면 5면',
        '- [Sheet 01 · 전체 조립도 & 정밀 BOM](sheets/sheet_01.svg)',
        '- [Sheet 02 · 60° V-뱅크 단면도 & Z-축 스택업](sheets/sheet_02.svg)',
        '- [Sheet 03 · 720° 4행정 6기통 변위 · 점화 타이밍](sheets/sheet_03.svg)',
        '- [Sheet 04 · 메커니즘 확대 상세도 (크랭크핀 · S후크 · 3D 피스톤)](sheets/sheet_04.svg)',
        '- [Sheet 05 · 모듈별 조립 시퀀스 (MOD 01~05)](sheets/sheet_05.svg)',
        '',
    ]
    with open(os.path.join(OUT_DIR, 'BLUEPRINT.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(md))

    # blueprint.html (5면 시트 뷰어)
    tabs_html = []
    for i, (fn, content) in enumerate(sheets, 1):
        b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
        tabs_html.append(f'<section class="sheet"><h2>Sheet 0{i} · {fn}</h2><img src="data:image/svg+xml;base64,{b64}" alt="{fn}"/></section>')
    html = f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>ROBO-V6 400R 설계도면</title>
<style>body{{margin:0;background:#0f172a;color:#f8fafc;font-family:sans-serif;padding:20px}}
.sheet{{max-width:1400px;margin:0 auto 28px;background:#1e293b;padding:14px;border-radius:10px}}
h2{{margin:0 0 10px;font-size:15px}}img{{width:100%;height:auto;border-radius:4px;background:#fff}}</style></head>
<body>{"".join(tabs_html)}</body></html>'''
    with open(os.path.join(OUT_DIR, 'blueprint.html'), 'w', encoding='utf-8') as f:
        f.write(html)


def main():
    build_static_parts()
    # 720° 전 구간 기구학 검증
    max_err = max(solve_v6(d)['err'] for d in range(0, 720, 5))
    assert max_err < 1e-9, f'V6 kinematics error too high: {max_err}'
    bom = compute_bom()
    asm_path, ids = write_assembly_js(bom)
    write_docs_and_sheets(bom)
    print(f'[OK] ROBO-V6 400R generated: {asm_path}')
    print(f'     Static parts: {len(STATIC_PARTS)} | Dynamic parts: {sum(bom.values()) - len(STATIC_PARTS)} | Total BOM: {sum(bom.values())} EA')
    print(f'     Part types: {len(ids)} | 720° max kinematic error: {max_err:.2e} mm')


if __name__ == '__main__':
    main()
