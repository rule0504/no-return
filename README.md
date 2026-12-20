# 🕯️ 돌이킬 수 없는 길 (NO RETURN) — v1.2 하드코어 완성판

> 굵은 먹선 + 검붉은 핏빛 브러시, **45도 탑다운(쿼터뷰) 다크 하드코어 액션 로그라이크**
> 12직업 · 1~4층 던전 · 보스 4종 · 유물 31종 · 오프라인 PWA

- **픽클 미니앱**: `pickle://mini-app?id=5d15d564-31d3-4135-8bcc-8e2a7d1a0a82` (source: `work/no-return-mini/index.html`, 빌드 결과의 바이트 동일 사본)
- **GitHub Pages (PWA)**: <https://rule0504.github.io/no-return/> — `manifest.json`(fullscreen·landscape·`/no-return/` 스코프·32-bit RGBA 다크 아이콘) + `sw.js` 오프라인 캐시 포함, 로비 `📲 앱 설치`·`⛶ 전체화면` 버튼으로 홈 화면 설치형·주소창 없는 전체화면으로 바로 사용 가능. 미니앱은 기존처럼 단일 HTML(`index.html`)로 동작한다.
- 단일 HTML5 Canvas 게임: [`index.html`](index.html) 하나만 있으면 동작 (외부 라이브러리·외부 폰트 0개 — 65종 스프라이트·텍스처·이펙트가 `src/assets.js`에 WebP data URI로 내장, 약 4.8MB).

## v1.2 하드코어 업데이트 (실플레이 피드백 3건 + 후속 지시)

### 1) 모바일 스와이프/스크롤 복구 (가로 · 세로 90도 회전)
- 스크롤을 막던 `html,body{touch-action:none}`을 `manipulation`으로 바꾸고, `canvas#game`과 전투 조이스틱/버튼 영역만 `touch-action:none`을 유지했다. 모달 `.mBody`·로비 패널·도감 그리드는 `touch-action: pan-x pan-y` + `overscroll-behavior: contain` + `-webkit-overflow-scrolling:touch`.
- 세로 90도 회전(`body.rot`)에서는 화면 이동량의 축이 로컬 세로축과 다르므로, `installTouchScroll()`가 손가락 이동을 로컬 세로 스크롤로 변환(가로: 위로 밀기 → 아래로 / 회전: 화면 오른쪽으로 밀기 → 아래로)하고 관성 감쇠를 적용한다. 휠 스크롤은 두 방향 모두 네이티브로 동작.
- 작은 가로 화면(예: 640×280)에서도 로비 우측 스탯 패널·직업 그리드가 오버플로 시 스크롤된다(하단 유물 도감 버튼까지 접근 가능).

### 2) 공격 이펙트 ↔ 실제 타격 판정 1:1 정합
- **근접 8종**: `WEAPON_FX`의 8가지 참격 스타일(greatsword·cleaver·twin·blunt·axe·rapier·whip·halberd)이 `fx_brush_slash` 원본 픽셀을 판정 섹터(반지름 `range`, ±`arc/2`)로 정확히 재매핑한 스프라이트를 그린다(잉크 외곽 = 판정 외곽). 타격 판정은 `sectorHitsCircle(pc, aim, range, arc)` 원-섹터 교차.
- **화염방사기**: 부채꼴 판정 섹터와 동일한 `flamecone` 이펙트(섹터 클립 안 불꽃 혀 7개).
- **원거리 9종**: 탄의 판정 도형(`PROJ_SHAPE`: 상자 fwd/back/hw 또는 원 r)이 그려진 실루엣과 일치하며, 사거리 `range`는 총구에서 탄 선단까지의 실제 최대 도달 거리(수명 = `(range - 선단길이)/속도`). 총구 이펙트 좌표 = 발사체 시작 좌표.
- **Q 스킬 12종**: 판정 원/섹터/투사체와 이펙트 반지름을 1:1로 맞추고(단두대 r150·가시 r135·독안개 r118·촉수 r165·성화 r110·연막 r90·쇠사슬 섹터 190×1.4rad·지뢰 r92 등) 스킬 이펙트는 판정 도형으로 클립된다. 보스 기습 예고 폭발·황금 가시 고리·레이저 폭도 시각 두께/외곽과 판정을 일치시켰다.

### 3) 몹·보스 하드코어 난이도 상향
- 일반 몹 HP·공격력·이동/공격 속도·탄속 상향: 뼈 병사 62HP·12뎀, 구울 44HP·138속도, 광신도 46HP·탄속 265(2층부터 3갈래 부채꼴), 살덩이 거인 180HP·24뎀, 추적자 120HP·104속도.
- **보스 HP/공격력/패턴**: 사슬 집행자 1100HP·26뎀(패턴 2.4초→광폭 1.6초, 사슬 10~12발, 50%/25% 소환), 역병 살덩이 군주 1900HP·28뎀(2.1초→1.5초, 산성 링 18발, 웅덩이 4개, 구울 3마리·최대 10), 심연의 눈알 거수 3200HP·34뎀(2.0초→1.35초, 눈알 링 18발 + 나선 0.12초 간격, 암흑 장막 횃불 -28·7초, 레이저 빔 7줄기), 동전의 공허왕 4600HP·40뎀(1.65초→1.15초, 코인 링 20~22발, 코인 흡수 20~31개·4배 회복, 황금 고리 2겹(0.45초 지연), 코인 연발 7 + 강타). 1-1 첫 방은 기본 무기로 뼈 병사 3방 내외·피격 9회 버티는 수준으로 즉사 억제.

### 4) 무기 비주얼·이펙트 차별화 & 스킬/스탯 밸런스
- **18종 무기 완전 차별화**: 근접 8종은 참격 실루엣·궤적·잉크·핏빛 색이 각각 다르고(대검 핏빛 브러시·도끼/클리버 붉은 도끼날·쌍단검 가위 X·둔기 회백 충격·창 뾰족 찌르기·채찍 사슬 고리·할버드 거친 회색 스매시), 화염방사기는 부채꼴 화염, 원거리 7종은 총구 kind/색과 탄 실루엣·타격 이펙트 종류(slash/pierce/blunt/lash/gun/bolt/arcane/flame)가 전부 다르다. 작살·투척도끼는 총구 화염 없이 고유 투척체.
- **다크 던전 무기 톤**: `WMETAL` 4등급 팔레트(녹슨 철·저채도 은·핏빛 영웅·심연 보라) + 세로 금속 그라디언트, 거친 먹선 균열(`_wCrack`), 말라붙은 핏자국(`_wBlood`), 녹 반점(`_wRust`), 톱니·이음쇠·문양 디테일. 들고 있는 무기·바닥 드랍(핏웅덩이)·무기 비교/HUD 아이콘(먹빛 접지+핏자국)이 모두 동일 렌더러 `drawWeaponShape`를 공유.
- **스킬·스탯 계수 하향**: 12직업 Q 스킬 계수 전면 하향(단일 대상 무기 기본 피해의 약 2~5.5배), 스탯 배수 완만화(근력 +6%·업그레이드 +2%, 공속 +5%/+1.5%, 탐욕 치명 +3%·코인 +6%, 정신 저항 +6% 상한 55%, 극복 +2%). **보스 단발 피해 상한 7%(`BOSS_HIT_CAP`)** 로 풀강화 일격·스킬도 보스 HP 2칸(20~30%) 이상을 한 번에 깎지 못한다.

### 5) PWA 설치·전체화면
- `manifest.json`: `id`/`start_url`/`scope` = `/no-return/`, `display: fullscreen`, `display_override`, `orientation: landscape`. 아이콘 192/512/180을 8-bit 팔레트 PNG → 표준 32-bit RGBA PNG로 변환(WebAPK 호환).
- 로비 헤더 `📲 앱 설치` 버튼: `beforeinstallprompt` 캡처 후 클릭 시 `prompt()` 즉시 호출, 앱 설치(standalone/fullscreen·`appinstalled`) 상태면 숨김. 미지원 브라우저는 크롬 ⋮ → 앱 설치 / 홈 화면에 추가 안내 모달.
- 로비 `⛶ 전체화면` 및 전투 중 우상단 `⛶` 버튼: `document.documentElement.requestFullscreen({navigationUI:'hide'})` + `screen.orientation.lock('landscape')` 로 주소창을 숨기고 가로 화면 고정 시도, 전체화면 중엔 종료 토글.

## v1.0.0 주요 변경 (사용자 피드백 3대 교정 + 풀 콘텐츠)

### 1) 분위기·이펙트·모션 교정
- **좁고 암울한 황금빛 횃불 & 칠흑 어둠**: 횃불 광원 반경 최대 425→282px로 축소, 벽 횃불·오브젝트 빛도 작고 옅게. 어둠 오버레이 0.935→0.972 + 화면 외곽 상시 짙은 암전 비네팅. 광원 밖 몬스터는 실루엣과 **붉은 눈빛**만 반짝인다. 보스는 어둠 속에서도 윤곽이 겨우 드러난다.
- **단일 화풍 이펙트(구버전 코드 도형 전면 제거)**: `fxArcBand` 반투명 원호 밴드, 원형 충격파 스트로크, 사각형 파편(`debris`), 얇은 선 궤적(`line`, 투사체/사냥개 trail) 전부 삭제. 새로 뽑은 **먹선+셀음영 스프라이트 15종**(`fx_brush_slash` 거친 먹물+검붉은 핏빛 브러시 검기, `fx_rune_blood` 핏빛 의식진, `fx_death`, `fx_wave_*` 4종, `fx_muzzle`, `fx_flame`, `fx_thorns`, `fx_guillotine`, `fx_pillar`, `fx_crack` + 보스 2종)만 사용. 네온/사이언 빛·화려한 마법진 제거.
- **묵직하고 절제된 모션**: 걷기 바운스 3.8→1.8px, 스쿼시·스트레치 0, 기울임 0.055→0.014. 구르기 = 빙글빙글 회전·도약 제거 → 낮게 숙여 미끄러지는 웅크림 대쉬 + 어두운 잔상 최대 3겹. 공격 = 백스윙·전진 런지·총기 반동·무기 잔상·흰 림 플래시를 짧고 무게감 있게 축소.
- **고밀도 어두운 석조 바닥**: 방 베이크 전체에 `saturate(0.42) brightness(0.66) contrast(1.16)` 저채도·저명도 그레이딩 + 층별 흑갈/독흑녹/흑보라/흑금 톤 + 외곽 암전.
- **굳은 피 철제 HUD**: 좌상단 해골 핏병 플레이트에 굳은 피 스플래터·핏방울과 아래 가시 철제 장식, 하단 무기 슬롯에 가시 크라운·혈흔, HP 게이지 핏빛 강화.

### 2) 12직업 전수 완성 & 차별화
집행관 · 화약공 · 고행자 · 역병의사 · 심연술사 · 도굴꾼 · 망령총수 · 이단심문관 · 철가면 · 점술사 · 사냥개 · 파산자 — 전원 고유 시작 무기 12종, 기본 스탯 5pt, 고유 Q 스킬(단두대 강타·유황 지뢰·속죄의 가시·역병 플라스크·공허 촉수·연막 도약·팬 해머·심판의 성화·쇠사슬 돌진·피의 타로·광견 돌격·코인 산탄)이 전부 스프라이트 이펙트로 동작.

### 3) 1~4층 던전 + 보스 4종
- **1층 사슬의 회랑** (6~7방) → 보스 「사슬 집행자」 +10 GEM
- **2층 역병의 수몰고** (6~7방) → 보스 「역병 살덩이 군주」 +20 GEM
- **3층 심연의 전당** (8~10방 랜덤) → 보스 **「심연의 눈알 거수」** +35 GEM: ① 18방향 눈알 탄막 + 나선 추적탄 ② **암흑 장막**(횃불 -28, 광원 반감 7초) ③ 부챗살 레이저 빔 7줄기 예고→발사. 고퀄 먹선+셀음영 스프라이트 내장.
- **4층 황금의 나락** (10~12방 랜덤) → 최종 보스 **「동전의 공허왕」** +60 GEM: ① 20~22방향 황금 코인 탄막 ② **플레이어 코인 흡수**(코인 20~31개 강탈 + 4배 체력 회복) ③ **황금 가시 충격파** 고리 2겹(0.45초 지연) ④ 코인 연발 7 + 근접 강타 예고. 처치 시 **최종 엔딩/승리 정산 모달**.
- 층별 특화 방 풀(3층 의식·균열, 4층 보물·제단·균열) + 층별 몬스터 풀(3층 추적자·사슬 거인, 4층 사슬 거인·추적자) + 난이도 스케일링. 보스는 층 배율에서 제외해 v1.2 하드코어 기준 HP 1100 / 1900 / 3200 / 4600, 단발 피해는 최대 HP의 7%로 상한.

### 4) 유물 도감 31종 + `???` 블라인드
기존 18종 + 신규 13종(피 묻은 못·저격수의 렌즈·모래시계·꺼져가는 심지·광대의 해골·까마귀 깃털·성자의 휘장·녹슨 향로·탐욕의 장부·독사의 이빨·가시 박힌 방패·핏빛 월광·죽음나방) 전부 실제 효과 구현, 미발견 유물은 `???` 실루엣 잠금.

### 5) PWA 패키징
`manifest.json`(이름 `돌이킬 수 없는 길`, v1.2에서 `display: fullscreen`·`id/start_url/scope: /no-return/`·RGBA PNG 아이콘 192/512/180으로 갱신) + `sw.js`(문서 네트워크 우선·정적 자산 캐시 우선) + `icons/`. `index.html` 단일 파일 빌드는 그대로 유지.

## 플레이 방법

| | PC | 모바일 |
|---|---|---|
| 이동 | `WASD` / 방향키 | 좌하단 가상 조이스틱 |
| 조준·공격 | 마우스 조준 + 좌클릭(홀드) | 공격 버튼(자동 조준) |
| 구르기(무적) | `Space` | 구르기 버튼 |
| 고유 스킬 | `Q` | Q 버튼 |
| 상호작용 | `E` (상자·무기·유물·유해·문 앞 진입) | 하단 상호작용 힌트 탭 / 문·패널 탭 |
| 무기 교체 | `1` / `2` / `Tab` | SWAP 버튼 / 슬롯 카드 탭 |

세이브는 `localStorage`(`no-return-save-v1`)에 영구 저장됩니다.

## 구현된 확정 사양 요약

- **화풍 & 시점**: 굵은 먹선 + 2D 셀 음영, 45도 탑다운 쿼터뷰 고딕 석조 방, 2등신 SD 생존자 vs 기괴한 몬스터·보스. 어둠은 실제로 몬스터를 가리고 횃불 광원 밖은 붉은 눈빛만 보임.
- **로비**: 12직업 그리드(집행관 해금, 나머지 200 GEM), 5축 스탯 `STR/SPD/VIT/GREED/SANITY` MAX 7 · 기본 5pt+자유 3pt · Lv.1~8 젬 레벨업(40→80→140→220→320→450→600) · 무료 RESET · 유물 도감 31종(??? 블라인드).
- **생존**: 실드 자동회복 없음, 순수 HP + 심장 플라스크·캠프 회복, 룬석 즉시 1회성 방어막(45).
- **공포/광기**: 공포 100% → 75% 공황 / 25% 극복(정신 스탯·성자의 휘장), 코인 40 억누르기. 광기 100% → 75% 광폭 / 25% 무너짐.
- **던전 & 3갈래 문**: 방 클리어 → 3갈래 문(전투/보물·무기/캠프/피의 고해소/젬 추출 제단/공허 균열), 문 앞 인월드 안내 패널 → `E` → 「넘어가면 더 이상 돌아올 수 없다」 경고 모달 → 확정 시 이동·뒤쪽 문 봉쇄. 인런 코인 강화는 전투 중 `COMBAT LOCKED`.
- **무기**: 18종 무기 유형 × 4등급(일반 철→희귀 은→영웅 핏빛→심연 보라) × 저주 인장, 2슬롯·탄창·재장전·3열 스펙 비교.
- **사망/유해/젬**: 사망 시 코인 100:1 환전, 유해 남기기·다음 판 회수, 1-1 리셋. 젬: 보스 10/20/35/60 + 공허 균열 8~15 + 젬 제단 300코인→10 + 코인 환전.

## 🔐 계정 · 클라우드 저장 (Supabase)
- 로비 상단 **`☁ 로그인 / 계정 저장`** 버튼 → 로그인/회원가입 모달(기존 굳은 피·녹슨 철판 고딕 프레임). 로그인 후에는 **`👤 {아이디} · 동기화됨`** 배지 + 계정 모달(수동 동기화/로그아웃).
- 마나 던전과 **같은 Supabase 프로젝트·같은 아이디 규격** — 아이디는 `{id}@mana.dungeon.app`으로 매핑되며(이메일 직접 입력도 가능), 마나 던전 계정으로 그대로 로그인된다. 세션은 `localStorage['noReturn.sb.v1']`, 만료 시 `refresh_token` 자동 갱신(동시 호출 1회 공유).
- 저장은 전용 표 **`public.no_return_saves`**(`user_id uuid PK`, `username`, `save jsonb`, `updated_at`)만 사용 — 마나 던전 `player_saves`는 건드리지 않는다.
- 로그인·저장 시 **안전 병합**: 젬·총젬·`runs`/`kills`/`bestFloor`/`bestDepth`는 max(합산 충돌 없음), 해금 직업·유물 도감(`codex`)은 합집합, 직업 레벨은 max(배분은 레벨 높은 쪽, 동률이면 최신 `updated_at`), 유해는 층별 최대 코인. 빈/0 세이브가 로컬을 덮어쓰지 않는다.
- 자동 저장: 로비 스탯·해금·레벨업 변경(디바운스), 1-1 출정·방 이동·보스 처치·사망/승리 정산(즉시), `visibilitychange(hidden)`/`pagehide` 시 keepalive 백업. 로그아웃해도 로컬 플레이·기존 세이브는 그대로.
- Supabase 표 준비 SQL(사용자 실행):
```sql
create table if not exists public.no_return_saves (
  user_id uuid primary key references auth.users(id) on delete cascade,
  username text, save jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);
alter table public.no_return_saves enable row level security;
create policy "own nr save select" on public.no_return_saves for select using (auth.uid() = user_id);
create policy "own nr save insert" on public.no_return_saves for insert with check (auth.uid() = user_id);
create policy "own nr save update" on public.no_return_saves for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "own nr save delete" on public.no_return_saves for delete using (auth.uid() = user_id);
grant select, insert, update, delete on public.no_return_saves to anon, authenticated;
notify pgrst, 'reload schema';
```

## 스크린샷

| | |
|---|---|
| ![로비](shots/01_lobby.png) **로비 (1280×720)** | ![전투](shots/02_combat.png) **먹선+핏빛 브러시 검기·단두대 강타** |
| ![문 앞 안내](shots/03_doors.png) **좁은 황금빛 횃불·문 앞 안내 패널** | ![사망 정산](shots/04_death.png) **사망 정산** |
| ![모바일 가로 로비](shots/05_mobile_landscape_lobby.png) **모바일 가로 844×390 로비** | ![모바일 가로 전투](shots/06_mobile_landscape_combat.png) **모바일 가로 844×390 전투** |
| ![3층 보스](shots/07_boss3_eye.png) **3층 보스 「심연의 눈알 거수」 — 눈알 탄막** | ![4층 보스](shots/08_boss4_void.png) **4층 최종 보스 「동전의 공허왕」 — 황금 코인 탄막** |

| ![참격 갤러리 1](shots/_qa_weapon_fx_gallery.png) **v1.2 근접 4종 참격 이펙트** | ![참격 갤러리 2](shots/_qa_weapon_fx_gallery2.png) **v1.2 근접 4종 참격 이펙트** |
| ![다크 무기 비교](shots/_qa_weapon_compare_dark.png) **v1.2 다크 무기 비교 모달** | ![앱 설치 안내](shots/_qa_install_guide.png) **앱 설치 안내 모달 (PWA)** |
| ![모달 스크롤 가로](shots/_qa_scroll_modal_landscape.png) **모바일 가로 모달 스와이프 스크롤** | ![모달 스크롤 회전](shots/_qa_scroll_modal_portrait.png) **세로 90도 회전 모달 스와이프 스크롤** |

추가: `_qa_boss3_veil.png`(암흑 장막), `_qa_boss3_laser.png`(레이저 빔), `_qa_boss4_ring.png`(황금 가시 충격파), `_qa_victory.png`(최종 엔딩 정산), `_qa_slash_fx.png`, `_qa_roll_ghost.png`, `_qa_scroll_lobby_panel.png`, `_qa_login_portrait.png`, 모바일·모달 스샷 다수.

## 개발 · 검증

```
src/shell.html, style.css, ui.css, assets.js, data.js, ornaments.js, art.js, game.js, cloud.js, ui.js
  → python3 build.py → index.html   (단일 파일로 합쳐짐)
cp index.html ../no-return-mini/index.html

# 아트 재생성 (선택) — v5 보스·이펙트
python3 tools/gen_v5.py <name...>     # images CLI + PIL 크로마키 → art_src/v5/*.webp
python3 tools/pack_assets.py          # art_src/**/*.webp → src/assets.js (data URI)
```

- `qa.py`: Playwright(헤드리스 Chromium) 자동 검증 **500 체크 PASS · 콘솔/페이지 에러 0** — 로비·스탯·레벨업·해금 / 출정·전투·무기·유물·룬·심장 / 방 클리어·3갈래 문·문 앞 패널·경고·캠프·제단·보물·균열·고해소 / **보스 4종(1~4층)과 3층 눈알 거수의 눈알 탄막·암흑 장막·레이저 빔, 4층 공허왕의 코인 탄막·코인 흡수·황금 가시 충격파, 최종 승리 모달** / 공포·광기 분기·사망 정산·유해 / **12직업 전수 스탯 5pt·고유 무기·고유 Q 스킬 차별화** / **유물 31종 도감·신규 유물 효과 수치** / 모바일 844×390·세로 90도 회전 / UI 프레임·모달 닫기·상호작용 버튼·쿨타임 / **모션 톤다운·구버전 이펙트 제거·먹선 스프라이트 단일화·어둠 픽셀 휘도·바닥 그레이딩·HUD 혈흔/가시 CSS** / **PWA manifest·sw.js·서비스 워커 등록** / **v1.2: 모바일 가로·세로 90도 회전 터치/휠 스크롤 실측 이동량, 근접 8종·화염방사기·투사체 15종·Q 스킬 12종 이펙트↔판정 1:1 픽셀·경계 검증, 18종 무기 이펙트 시그니처 중복 0, 다크 무기 픽셀 휘도/핏자국 비율, 몹·보스 스탯·패턴 밀도, 스탯/스킬 계수·보스 단발 7% 상한, beforeinstallprompt 설치 버튼·안내 모달·fullscreen 버튼** / localStorage 지속성.
- 실행: `./run_qa.sh qa.py` (이 워크스페이스의 로컬 Chromium 라이브러리 경로를 잡아 주는 래퍼), 로그 `qa_last.log`.
- GitHub Pages: `rule0504/no-return` `main` 브랜치 루트(`/`)에서 배포.
