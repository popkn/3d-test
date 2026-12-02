# 로보로보 7호 직렬 2기통 4행정 OHC 엔진 로봇 (`ROBO-ENGINE I2-OHC`) 전문가 설계도

> **설계 표준:** KS B 0001 / ISO 128 삼각법 3면 투상도 · 단면도 A-A · 720° 4행정 기구학 · 모듈별 분해 조립도 · 3D 실물 렌더링 검증
> **기구학 · 3D CDR 검증:** 720° 전 구간 최대 폐루프 오차 **`0.000000 mm`** · 144포즈 3D OBB 충돌 **0건** · 실구멍 오차 **0건** · 전 후크 S35(`7개`) **100% 2장 3.20 mm 밀착** · 전선 **0개**

## 1. 핵심 메커니즘 아키텍처 (전 구동부 프레임 물리 연동)
1. **하부 360° 프레임 연동 듀얼 크랭크샤프트 (`MOD 03 · 04`)**
   - `dc-motor-130-rs` × 2 (`x = ±40, y = 60.6`) + `wheel-guide-30-nylon` × 2 + **규칙 5.5 `L=5` 서포트 크랭크핀 저널 + `cap-nut-m3` × 2** (허브 `M2.6×10` 볼트 머리 `+3.65 mm` 완전 회피)
   - `frame-s12-pcb` (`80 mm`, `CRANK L1`) **커플링 타이밍 바**로 두 크랭크를 물리적 직결
   - 커플링 바의 `±10 mm` 위치에서 `frame-s5-plastic` (저마찰 ABS, `40 mm`, `CRANK L2`) **커넥팅 로드 × 2** → `frame-s3-plastic` (저마찰 ABS, `CRANK L1`) **수직 피스톤 × 2** (`20.0 mm` 행정, `s-hook-35` × 4 전수 `3.20 mm` 2장 밀착)
2. **상부 프레임 연동 듀얼 서보 OHC 밸브 트레인 (`MOD 05`)**
   - `servo-digital` × 2 (`x = ±40, y = 150.6`) + `motor-guide` × 2 (**Hole A 1볼트 가이드라인 고정**) + 저마찰 ABS 캠 암 (`frame-s3-plastic` × 2)
   - 서보 #2에 `frame-s4-pcb` (`1.6 mm` 심 · 구멍 `35/45` 0.000 mm 정합) 적용 → **5절 폐루프 오버헤드 밸브 브릿지(`frame-s7-pcb` × 2, `S1-V1-C_cam-V2-S2`, `s-hook-35` × 3 전수 `3.20 mm`)**로 두 서보 완전 연결
   - 720° 4행정 위상에 맞춰 #1/#2 흡·배기 밸브 로커가 360° 등간격으로 교대 연동 개폐
3. **점화 계통 & 제어부 (`MOD 01 · 02 · 05`)**
   - `cpu-board-8m` (후면 수직 ECU, `z = +1.0`) + `battery-case-4aa` (하부 중앙 저중심 6V 전원, `M3×10` 볼트 4점 체결)
   - `led-board-red-s` (#1 폭발 0° TDC · 좌측 외향) · `led-board-orange-s` (#2 폭발 360° TDC · 우측 외향) · `led-board-green-s` (운전 상태 · 상단 중앙)

## 2. 도면 목차 (5 Sheets)
| Sheet | DWG No. | 도면명 | 파일 |
|---|---|---|---|
| 1 / 5 | DWG-ENG-001 | 전체 조립도 (3면 정투상도 · 풍선 콜아웃 · 정밀 BOM) | `sheets/sheet_01.svg` |
| 2 / 5 | DWG-ENG-002 | 단면도 A-A · Z층 적층 공차 · S후크/서보가이드 확대 상세도 | `sheets/sheet_02.svg` |
| 3 / 5 | DWG-ENG-003 | 기구학 벡터 선도 · 720° 4행정 타이밍 및 OHC 밸브 리프트 차트 | `sheets/sheet_03.svg` |
| 4 / 5 | DWG-ENG-004 | 모듈별 분해 조립도 (MOD 01 ~ MOD 05) 및 체결 체크리스트 | `sheets/sheet_04.svg` |
| 5 / 5 | DWG-ENG-005 | 3D 다각도·다위상 실물 렌더링 검증 및 충돌 검사 성적서 | `sheets/sheet_05.svg` |

## 3. 정밀 부품표 (총 197개)
| 부품 ID | 품명 | 규격 | 수량 |
|---|---|---|---:|
| `battery-case-4aa` | AA 4구 배터리케이스 (6V) | 74×62×18 · 6V | 1 |
| `bolt-m26x10` | M2.6×10 축 고정 볼트 | Ø2.6×10 · 와셔 | 4 |
| `bolt-m3x10` | M3×10 볼트 (배터리 귀 4.1T) | Ø3×10 · 강철 | 4 |
| `bolt-m3x6` | M3×6 볼트 | Ø3×6 · 강철 | 49 |
| `cap-nut-m3` | M3 캡너트 (크랭크핀 저널) | Ø5.5×6.0 · ABS 돔 | 2 |
| `cpu-board-8m` | CPU Board 8M (엔진 ECU) | 83×61×14 · ATmega8A | 1 |
| `dc-motor-130-rs` | 기어드 DC 모터 130rpm | 60×40×20 · 6V | 2 |
| `frame-big-main` | 빅 메인 PCB 프레임 | 158×118×1.6T · FR-4 | 2 |
| `frame-s12-pcb` | 소12 PCB (80mm 커플링 바) | 118×8×1.6T · L=80 | 1 |
| `frame-s3-plastic` | 소3 플라스틱 (피스톤/캠 암) | 30×8×1.6T · 저마찰 ABS | 4 |
| `frame-s4-pcb` | 소4 PCB (서보 #2 1.6mm 심) | 38×8×1.6T · FR-4 | 2 |
| `frame-s5-pcb` | 소5 PCB (실린더 슬리브 가이드) | 48×8×1.6T · L=40 | 3 |
| `frame-s5-plastic` | 소5 플라스틱 (커넥팅 로드) | 50×8×1.6T · 저마찰 ABS | 2 |
| `frame-s7-pcb` | 소7 PCB (OHC 브릿지/크로스바) | 68×8×1.6T · L=60 | 4 |
| `l-frame-2x6` | L자 2×6 보강 리브 프레임 | 18×58×1.0T · SUS | 2 |
| `led-board-green-s` | LED 보드 [초록/S] (운전상태) | 22×32×12 · OUT5 | 1 |
| `led-board-orange-s` | LED 보드 [주황/S] (#2 점화) | 22×32×12 · OUT4 | 1 |
| `led-board-red-s` | LED 보드 [빨강/S] (#1 점화) | 22×32×12 · OUT3 | 1 |
| `motor-guide` | 서보 가이드 (Hole A 고정) | 20×10.8×2.8T | 2 |
| `nut-m3` | M3 육각 너트 | 2.4T · 강철 | 55 |
| `s-hook-35` | 후크 S35 (2장 밀착 전용) | 유효 3.4 mm · 3.2T | 7 |
| `servo-digital` | 디지털 서보 모터 (OHC 밸브) | 60×40×20 · 180° | 2 |
| `support-spacer` | 서포트 스페이서 L=5mm | Ø6×5 | 2 |
| `support-spacer` | 서포트 스페이서 L=10mm | Ø6×10 | 14 |
| `support-spacer` | 서포트 스페이서 L=15mm | Ø6×15 | 4 |
| `support-spacer` | 서포트 스페이서 L=25mm | Ø6×25 | 23 |
| `wheel-guide-30-nylon` | Ø30 휠가이드 (크랭크 디스크) | Ø30×8 · D컷 ABS | 2 |
