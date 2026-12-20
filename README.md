# 🕯️ 돌이킬 수 없는 길 (NO RETURN) — v1.0.0 정식 완성판

> 굵은 먹선 + 검붉은 핏빛 브러시, **45도 탑다운(쿼터뷰) 다크 하드코어 액션 로그라이크**
> 12직업 · 1~4층 던전 · 보스 4종 · 유물 31종 · 오프라인 PWA

- **픽클 미니앱**: `pickle://mini-app?id=5d15d564-31d3-4135-8bcc-8e2a7d1a0a82` (source: `work/no-return-mini/index.html`, 빌드 결과의 바이트 동일 사본)
- **GitHub Pages (PWA)**: <https://rule0504.github.io/no-return/> — `manifest.json`(standalone·landscape·다크 아이콘) + `sw.js` 오프라인 캐시 포함, 홈 화면 설치형으로 바로 사용 가능. 미니앱은 기존처럼 단일 HTML(`index.html`)로 동작한다.
- 단일 HTML5 Canvas 게임: [`index.html`](index.html) 하나만 있으면 동작 (외부 라이브러리·외부 폰트 0개 — 65종 스프라이트·텍스처·이펙트가 `src/assets.js`에 WebP data URI로 내장, 약 4.8MB).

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
- **3층 심연의 전당** (8~10방 랜덤) → 보스 **「심연의 눈알 거수」** +35 GEM: ① 14방향 눈알 탄막 + 나선 추적탄 ② **암흑 장막**(횃불 -22, 광원 반감 6초) ③ 부챗살 레이저 빔 5줄기 예고→발사. 고퀄 먹선+셀음영 스프라이트 내장.
- **4층 황금의 나락** (10~12방 랜덤) → 최종 보스 **「동전의 공허왕」** +60 GEM: ① 16방향 황금 코인 탄막 ② **플레이어 코인 흡수**(코인 강탈 + 체력 회복) ③ **황금 가시 충격파** 고리 ④ 코인 연발+근접 강타. 처치 시 **최종 엔딩/승리 정산 모달**.
- 층별 특화 방 풀(3층 의식·균열, 4층 보물·제단·균열) + 층별 몬스터 풀(3층 추적자·사슬 거인, 4층 사슬 거인·추적자) + 난이도 스케일링. 보스는 층 배율에서 제외해 HP 520 / 920 / 1550 / 2300.

### 4) 유물 도감 31종 + `???` 블라인드
기존 18종 + 신규 13종(피 묻은 못·저격수의 렌즈·모래시계·꺼져가는 심지·광대의 해골·까마귀 깃털·성자의 휘장·녹슨 향로·탐욕의 장부·독사의 이빨·가시 박힌 방패·핏빛 월광·죽음나방) 전부 실제 효과 구현, 미발견 유물은 `???` 실루엣 잠금.

### 5) PWA 패키징
`manifest.json`(이름 `돌이킬 수 없는 길`, `display: standalone`, `orientation: landscape`, `theme_color #0b0709`, 다크 고딕 아이콘 192/512/180) + `sw.js`(문서 네트워크 우선·정적 자산 캐시 우선) + `icons/`. `index.html` 단일 파일 빌드는 그대로 유지.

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

추가: `shots/_qa_boss3_veil.png`(암흑 장막), `_qa_boss3_laser.png`(레이저 빔 5줄기), `_qa_boss4_ring.png`(황금 가시 충격파), `_qa_victory.png`(최종 엔딩 정산), `_qa_slash_fx.png`, `_qa_roll_ghost.png`, 모바일·모달 스샷 다수.

## 개발 · 검증

```
src/shell.html, style.css, ui.css, assets.js, data.js, ornaments.js, art.js, game.js, cloud.js, ui.js
  → python3 build.py → index.html   (단일 파일로 합쳐짐)
cp index.html ../no-return-mini/index.html

# 아트 재생성 (선택) — v5 보스·이펙트
python3 tools/gen_v5.py <name...>     # images CLI + PIL 크로마키 → art_src/v5/*.webp
python3 tools/pack_assets.py          # art_src/**/*.webp → src/assets.js (data URI)
```

- `qa.py`: Playwright(헤드리스 Chromium) 자동 검증 **426 체크 PASS · 콘솔/페이지 에러 0** — 로비·스탯·레벨업·해금 / 출정·전투·무기·유물·룬·심장 / 방 클리어·3갈래 문·문 앞 패널·경고·캠프·제단·보물·균열·고해소 / **보스 4종(1~4층)과 3층 눈알 거수의 눈알 탄막·암흑 장막·레이저 빔, 4층 공허왕의 코인 탄막·코인 흡수·황금 가시 충격파, 최종 승리 모달** / 공포·광기 분기·사망 정산·유해 / **12직업 전수 스탯 5pt·고유 무기·고유 Q 스킬 차별화** / **유물 31종 도감·신규 유물 효과 수치** / 모바일 844×390·세로 90도 회전 / UI 프레임·모달 닫기·상호작용 버튼·쿨타임 / **모션 톤다운·구버전 이펙트 제거·먹선 스프라이트 단일화·어둠 픽셀 휘도·바닥 그레이딩·HUD 혈흔/가시 CSS** / **PWA manifest·sw.js·서비스 워커 등록** / localStorage 지속성.
- 실행: `./run_qa.sh qa.py` (이 워크스페이스의 로컬 Chromium 라이브러리 경로를 잡아 주는 래퍼), 로그 `qa_last.log`.
- GitHub Pages: `rule0504/no-return` `main` 브랜치 루트(`/`)에서 배포.
