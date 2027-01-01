# 로보로보 완성 로봇 (main)

로보로보 부품으로 만든 **완성 로봇**을 보여 주는 안드로이드 앱입니다.
- 이 브랜치(`main`): 앱 + 완성 로봇 파일만
- 부품 87개 · 조립 규칙 · 도면 · 로봇 제작 도구: **`parts` 브랜치**

## 앱 받기
휴대폰에서 내려받아 설치합니다 (처음 한 번 "출처를 알 수 없는 앱 설치" 허용):
https://github.com/popkn/3d-test/releases/download/android-latest/roborobo-assembly.apk

## 자동 업데이트
- `main`에 푸시하면 GitHub Actions가 먼저 로봇을 모두 크롬에서 열어 검사합니다 (`app/scripts/check-robots.mjs`). 하나라도 실패하면 아무것도 배포하지 않습니다.
- 통과한 로봇 파일만 `live` 브랜치에 올라갑니다. 앱을 열면 `live`의 `robots/index.json`을 확인해서, 새 로봇 · 바뀐 로봇만 받아 휴대폰에 저장합니다 (다음부터는 인터넷 없이 열림).
- 앱 화면 · 기능 코드가 바뀌었을 때만 APK를 새로 만듭니다 (로봇만 바뀌면 건너뜀). 새 APK가 나오면 앱 아래에 "새 앱 버전이 있어요" 카드가 뜨고, **설치**를 누르면 내려받아 덮어쓰기 설치합니다.
- 인터넷이 없으면 저장해 둔 로봇, 그것도 없으면 APK에 들어 있는 기본 로봇을 씁니다.
- GitHub 쪽 캐시 때문에 올린 뒤 5분쯤 늦게 보일 수 있습니다.

## 로봇 추가하기
제작 규칙은 `parts` 브랜치의 [README](https://github.com/popkn/3d-test/blob/parts/README.md)에 모아 두었고, 배포 전 검사는 [4단계 문서](docs/stage4-optimization.md)에 있습니다.

1. `parts` 브랜치에서 로봇을 만들고 `node tools/build-robots.mjs <출력 폴더>` → 로봇 파일 + `index.json`
2. 그 파일들을 이 브랜치의 `app/robots/`에 넣고 푸시
3. 완성 사진 · 조립도도 새로 만들어 같이 올립니다: `node app/scripts/sheets.mjs` · `cd app && node scripts/prepare.mjs && node scripts/thumbs.cjs`
4. 검사를 통과하면 휴대폰 앱이 다음에 열릴 때 자동으로 받습니다. 푸시 전에 직접 검사하려면: `cd app && npm ci && node scripts/prepare.mjs && node scripts/check-robots.mjs` (Playwright 필요)

## 폴더
| 폴더 | 내용 |
|---|---|
| `app/shell/` | 앱 화면 (모바일 디자인) · 로봇 불러오기 · 자동 업데이트 |
| `app/robots/` | 완성 로봇 파일 (로봇마다 JS 하나: 조립 데이터 + 쓰인 부품 모양 + 기능) |
| `app/robots/sheets/` | 로봇별 조립도 (도면 SVG · `parts` 브랜치에서 `node app/scripts/sheets.mjs`로 가져옴) |
| `app/robots/thumbs/` | 첫 화면 카드의 완성 사진 (`node app/scripts/thumbs.cjs`로 앱 화면에서 찍음) |
| `app/web/native.js` | 안드로이드 연결 (뒤로 가기 · 공유 · 바깥 링크) |
| `app/android/` | 안드로이드 프로젝트 (Capacitor) |
| `.github/workflows/android-apk.yml` | 푸시하면 APK 빌드 → Releases |
