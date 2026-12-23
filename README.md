# ⚔️ 돌이킬 수 없는 길 (NO RETURN) — v2.6.5 43번째 「탈영한 성벽 궁수」 + 43번째 무기 「성벽의 장궁」 (활 차지 사격 · Q 「성벽의 화살비」)

> 굵은 먹선 + 검붉은 핏빛 브러시, **45도 탑다운(쿼터뷰) 다크 하드코어 액션 로그라이크**
> **43직업**(걷기 12 + 공격 12 = **24프레임 멀티 프레임 모션**) · **전 층 몹 50종(일반 26 · 중간보스 16 · 보스 8) 걷기 8 + 공격 8 = 16프레임 모션** · 무기 **43종**(7계열 모션 차별화 · 한 손 일체형 파츠 · 시작 무기 1:1 고유 · 활 차지 사격) · 1~8층 던전(+[진·심연]) · 보스 8종 · **중간보스 16종** · 층별 몹 24종/엘리트 8종 · **보스의 축복 12종(최대 3슬롯 · 교체 불가 · Lv.3 중첩)** · **기묘 이벤트 6종** · **무기 저주 9종** · 유물 37종 · **유물 시너지 21종** · 무기 43종 도감 · 오프라인 PWA

- **픽클 미니앱**: `pickle://mini-app?id=5d15d564-31d3-4135-8bcc-8e2a7d1a0a82` (source: `work/no-return-mini/index.html`, 빌드 결과의 바이트 동일 사본)
- **GitHub Pages (PWA)**: <https://rule0504.github.io/no-return/> — `manifest.json`(fullscreen·landscape·`/no-return/` 스코프·32-bit RGBA 다크 아이콘) + `sw.js` 오프라인 캐시 포함, 로비 `📲 앱 설치`·`⛶ 전체화면` 버튼으로 홈 화면 설치형·주소창 없는 전체화면으로 바로 사용 가능. 미니앱은 기존처럼 단일 HTML(`index.html`)로 동작한다.
- 단일 HTML5 Canvas 게임: [`index.html`](index.html) 하나만 있으면 동작 (외부 라이브러리·외부 폰트 0개 — 스프라이트·텍스처·이펙트가 `src/assets.js`에 WebP data URI로 내장).

## v2.6.5 43번째 「탈영한 성벽 궁수」 + 43번째 무기 「성벽의 장궁」 (활 차지 사격 · Q 「성벽의 화살비」)

> 배포 범위: **GitHub `rule0504/no-return` `main` → GitHub Pages(<https://rule0504.github.io/no-return/>) 웹앱 전용**. **픽클 미니앱(`mini-app` · `work/no-return-mini/index.html`)은 수정·배포하지 않는다.**

### 1. 43번째 직업 · 「탈영한 성벽 궁수」 (`longbow_archer`, 200 GEM)
- **스탯**: `STR 0 · SPD 7 · VIT 3 · GREED 0 · SANITY 0` (총합 10pt · 최대 HP 210 = 150 + VIT 3×20 · Q 쿨 10s)
- **서사**: *"굶주린 성벽을 지키라는 미친 영주의 명령을 거부하고 장궁 하나만 메고 도망쳐 나온 탈영병"*
- **분류**: `CLASS_FAMILY = 'gun'` (활은 gun 계열 조준 자세 · 시트는 자기 고유 `atk12_longbow_archer` = 활 당겨 쏘기 12프레임 + 변형 `heavy` · `thrust` · `cast`) · `WEAPON_POSE.wall_longbow = gun` · 스킬 아이콘 `paintSkillIcon` case `longbow_archer`(장궁 활대·시위 + 수직 낙하 화살 3발) · 가이드 ㉑ v2.6.5 카드(총 22장) · `43 CLASSES` 배지 · `fitClassTileNames` 그대로(「탈영한 성벽 궁수」 8자 한 줄 수납).

### 2. 43번째 무기 · 「성벽의 장궁」 (`wall_longbow`, 공용 드롭 포함)
- `cat: 'long' · dmg 19 · cd 0.38 · range 470 · pspd 1080 · life 0.55 · pierce 1 · kb 36 · charge: true` · `WEAPON_FX = { muzzle: 'bow', hit: 'bolt', col: '#e8c66a' }` · `PROJ_SHAPE = box(fwd 28 · back 24 · hw 5.2)` · 드롭 풀 42종(oath_steel_sword만 제외).
- **활(장궁) 차지 사격 시스템 (`WALL_LONGBOW_CFG = { maxT: 0.7, tapK: 0.12, dmgMul: 2.1, spdMul: 1.5, rangeMul: 1.35, pierceMidK: 0.5, pierceFullK: 0.92, pierceMid: 2, pierceFull: 3 }`)**:
  - **짧게 탭/클릭(홀드 < 0.12초, `doAttack()` 직접 호출 포함) = 속사(k=0)**: 공 19 · spd 1080 · range 470 · 관통 없음(1체) · SPD 7(+35%)로 공격 주기 0.281초.
  - **꾹 누르기(시위 당기기)**: `updateRun` 이 `player.bowCharge.t` 를 0.7초까지 누적 → 떼는 순간 `releaseBowCharge()` 가 `k = clamp((t-0.12)/(0.7-0.12), 0, 1)` 로 발사. 피해 **최대 2.1배(공 40 상당)** · 속도 ×1.5(1620) · 사거리 ×1.35(634.5) · **k≥0.5 는 2체 관통 · 풀차지(k≥0.92)는 적 3체 일직선 관통**(풀차지 금빛 링 + 「풀차지 관통!」 + 화살촉 금빛 셋광 · 화살 크기 확대 · 속도만 빨라지는 게 아니라 사거리도 늘어난다).
  - **차지 게이지**: `drawBowCharge` — 캐릭터 몸통 둘레 원호 게이지(강철 `#d6dae0` → 놋쇠 `#f0c25a` → 풀차지 금빛 `#ffe07a` + 게이지 끝 화살촉 번쩍임).
  - **조작**: PC 마우스 좌클릭 홀드 / `F` 키 홀드, 모바일 터치 공격 버튼 홀드(`App.touchFire` — `ui.js` 에서 장궁일 때 pointerdown 즉시 발사를 건너뛰고 `updateRun` 차지에 맡김) 모두 동작 · 쿨다운 중엔 새 차지 시작 안 함 · 무기 교체(`swapWeapon`) 시 차지 해제 · `sfx('bow')` · `muzzleFx('bow')`.
  - **화살 외형**: `drawProjectile case 'wall_longbow'` — 목간 자루 + 강철 화살촉 + 깃털(먹선+셀음영), 차지한 만큼 커지고 k≥0.5 는 뒤쪽 잔상 + 풀차지 금빛 촉광.

### 3. Q 스킬 · 「성벽의 화살비」 (`LONGBOW_Q_CFG = { dist: 190, R: 120, ticks: 8, interval: 0.24, mul: 0.38, add: 4, bleed: [3.0, 2.4], slow: 1.5, kb: 16, arrows: 32, fallT: 0.24, stickT: 0.54 }`)
- 쿨 **10초**. 조준 방향 전방 **190px** 지점 반경 **120px** 구역(앞쪽 ±0.55rad 안에 적이 있으면 그 적 중심으로 보정 — 모바일 자동조준 대응 · 벽 안쪽 클램프)에 붉은·강철 화살 **32발**이 **수직 낙하**(`arrowFall` fx — 스프라이트 drawImage 전용: 먹선 화살 스프라이트가 t 0~-1.87초 지연 배치로 떨어지고 바닥에 꽂혀 잠시 남는다).
- **8틱**(0.24초 간격, 총 1.92초) 다단히트 — 틱당 ×0.38 (+4) → 8틱 총합도 기본 피해의 6.8배 이하(완만) · 적중 시마다 **출혈 3.0×2.4초** + **둔화 1.5초** · 넉백 16 · 마법 룬·오라 없음(강철·핏빛 ring + muzzle bow + 강철 스파크뿐) · 스킬 설명 토스트 없음(머리 위 「성벽의 화살비!」 플로팅만).

### 4. 아트 · 파티 동기화 · 버전
- **아트** (`tools/gen_v265_art.py` · `gen_atk12_v265.py` · `measure_hw_v265.py` · `measure_hand_anchor_v265.py` · `apply_v265_meta.py`): 시안 `work/murim-shots/no_return_longbow_archer_skill.png` / `no_return_longbow_q_compare.png`(좌측 화살비) 기반 — hero `longbow_archer.webp`(291×560) · `sheet24_longbow_archer`(6×4 768×616 · 걷기 12 + 활 당겨 쏘기 12) · 변형 `atk12_longbow_archer_{heavy,thrust,cast}`(6×2) · `w_wall_longbow`(148×320 — 세로로 길고 얇은 장궁을 투명 패딩해 `len 40` 으로 그려지는 높이 ≈100px · grip `[83,160]`) · `hw_wall_longbow`(84×320 · grip `[59,160]` · s 0.9928 · off `[30,1]`) · `HAND_ANCHOR.longbow_archer`(idle `[21,30]` + w/a 12프레임) · `HAND_ANCHOR_FAM.longbow_archer`(heavy/thrust/cast 12프레임) · len 43종 모두 상이 · `pack_assets.py` 543 에셋.
- **파티 동기화 (`src/party.js`)**: `partyOnAttack` 이 7번째 원소로 차지 정도 `charge` 를 전송 → `partyRemoteAttack`/`partyRemoteAttackFx` 가 `chargeK` 로 속도·사거리·화살(noHit 시각 투사체)을 재생하고 풀차지면 금빛 링 + muzzle bow(전부 remote) · `partyRemoteSkillFx case 'longbow_archer'` 가 반경 120 링 2겹 + arrowFall 32발(지연 t 음수, 전부 remote:true · 룬 0).
- **버전**: `GAME.ver = '2.6.5'` · `sw.js` CACHE `no-return-v2.6.5` · `manifest.json` description 「43직업 … 43번째 탈영한 성벽 궁수·성벽의 장궁(활 차지 사격)·성벽의 화살비 …」 · `shell.html` 「43 CLASSES」.
- **`qa.py` AS 섹션(v2.6.5, 9체크)** + `tools/qa_split.py` `pas` 파트: AS1 버전·카탈로그(43직업/43무기·직업 스탯·무기 수치·CFG·드롭 풀 42종) · AS2 아트 에셋·실측 메타 · AS3 로비·가이드 ㉑(22장) · AS4 인게임 시작(HP 210·무기 수치·Q 쿨 10s) · AS5 평타 속사(탁 · k=0 · 관통 1 · 피해 19 · 0.281s · muzzle bow) · AS6 활 차지 사격(짧은 홀드 k=0 / 중간 0.46s k 0.586 관통 2 피해 31 / 풀차지 0.7s k 1 관통 3 spd 1620 range 635 피해 40 금빛 링 · 터치 홀드 · 교체 해제 · 쿨다운 중 차지 금지) · AS7 「성벽의 화살비」(전방 190 · 반경 120 · 8틱 24… 32발 · 출혈·둔화 · 적 중심 보정 · 방향 다르면 미적중 · 총 피해 완만 · 룬 0 · 토스트 0) · AS8 파티 동기화(chargeK 0.95 → spd 1593 range 626 금빛 링 / 원격 Q arrowFall 32 + ring 2 전부 remote) · AS9 스크린샷·콘솔 에러 0.
- 기존 QA 갱신: 42→43 / 2.6.4→2.6.5 전반 · 개수 의존 체크(타일 43·잠금 42·무기 43·도감 43·시트 43·atk12 140장·301조합·draws 172·origin 86·가이드 22장·무기 분류 21/12/10·드롭 풀 42) · `A7c`/`M2` 스탯 예외 · `M5` 신규 시그니처(arrowFall+ring+pending) · `Y2c` CLASS_FAMILY `longbow_archer:'gun'` · `AR3` ⑳ 카드 문구 유지.
- **전 27파트 1,436체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)**: p1 380 · p2 338 · p3 44 · pv 71 · pw 9 · px 58 · py 29 · pz 23 · paa 14 · pab 47 · pac 57 · pad 53 · pae 12 · paf 56 · pag 59 · pah 38 · pai 22 · paj 26 · pak 14 · pal 10 · pam 18 · pan 12 · pao 9 · pap 10 · paq 9 · par 9 · pas 9.
- 검수 이미지: `shots/_qa_v265_lobby_longbow_archer.png` · `shots/_qa_v265_longbow_Q.png` · `shots/_qa_v265_longbow_charge.png` · 라이브 `shots/_v265_live_lobby_longbow_archer.png` · `shots/_v265_live_longbow_Q.png` · `shots/_v265_live_longbow_charge.png`.

## v2.6.4 41번째 「불탄 대장간 견습공」 · 42번째 「성당 시계탑 시계지기」 + 전용/시작 무기 2종

> 배포 범위: **GitHub `rule0504/no-return` `main` → GitHub Pages(<https://rule0504.github.io/no-return/>) 웹앱 전용**. **픽클 미니앱(`mini-app` · `work/no-return-mini/index.html`)은 수정·배포하지 않는다.**

### 1. 41번째 직업 · 「불탄 대장간 견습공」 (`burnt_blacksmith`, 200 GEM)
- **스탯**: `STR 5 · SPD 0 · VIT 5 · GREED 0 · SANITY 0` (총합 10pt · 최대 HP 250)
- **서사**: *"전쟁과 불길에 스승의 대장간을 잃고 홀로 살아남아, 시뻘건 쇠망치로 괴물의 뼈를 두드리는 그을린 견습공"*
- **전용/시작 무기 · 「달궈진 쐐기 망치」 (`cross_peen_hammer`, 41번째 · 공용 드롭 포함)** — 한쪽은 평평하고 반대쪽은 뾰족한 쐐기형(크로스핀) 대장간 망치.
  - `cat: 'melee', dmg: 31, cd: 0.58, range: 124, arc: 1.48, kb: 220, burn: [3.5, 2.0]` · 평타 적중 시 짧은 화상(불씨) 틱 부여 · `WEAPON_FX.style 'forge'` → `SLASH_STYLE.ember`(slam·cracks) · `heavy` 계열.
- **Q 스킬 · 「화덕 불티 강타」 (`cd: 10s`)** — 조준 방향으로 80px 짧게 도약해 바닥을 강하게 내리찍어, 마법 오라 없이 순수 **붉은 쇳가루 불꽃·불티 충격파**(반경 140px)를 터뜨린다. 광역 피해 + **화상(4.5×3.0초)** + **1.4초 기절**(보스 면제·엘리트 50%) + **강한 넉백(320)**. 이펙트: `crack`·`shockwave`·`ring`·`forge` 참격 + ember/spark/dust/smoke(룬·오라 0).
- **CFG**: `BLACKSMITH_Q_CFG = { dash: 80, R: 140, mul: 1.55, add: 12, burn: [4.5, 3.0], stun: 1.4, kb: 320 }`

### 2. 42번째 직업 · 「성당 시계탑 시계지기」 (`clock_keeper`, 200 GEM)
- **스탯**: `STR 0 · SPD 6 · VIT 0 · GREED 0 · SANITY 4` (총합 10pt · 최대 HP 150 · Q 쿨 9.5×0.92=8.74s)
- **서사**: *"무너진 대성당 시계탑에서 떼어 온 거대한 분침을 쥔 채, 초침처럼 끊김 없는 쾌속 연격으로 어둠을 베는 시계지기"*
- **전용/시작 무기 · 「성당 대분침」 (`cathedral_clock_hand`, 42번째 · 공용 드롭 포함)** — 한쪽 면은 일자로 뻗고 반대쪽 끝에만 화살촉 미늘이 달린 비대칭 반화살촉 황동·흑철 시계바늘(투각 문양 + 원형 축 구멍).
  - `cat: 'melee', dmg: 24, cd: 0.34, range: 126, arc: 1.35, kb: 55` · 고속 찌르기/베기 `thrust` 계열 · `WEAPON_FX.style 'clock'` → `SLASH_STYLE.brass`(crescent·needle·sheen).
- **Q 스킬 · 「자정의 12연타」 (`cd: 9.5s`)** — 마법 원반·룬 없이 **순수 물리 12연속 시계방향 초고속 찌르기·베기 난타**. 반경 155px 내 적들을 0.05초 간격 12틱(12방향 30° 등간격 시계방향 `slash(clock)`)에 걸쳐 고속 연타, 바닥에 칼끝이 긁힌 선 12가닥(`scratch` 스프라이트 · 먹선+황동/강철 교대+흰 심)과 황동·강철 스파크만 남긴다. 적중 시 **출혈(3.2×2.6초)** · 틱당 ×0.32(+2) → 단일 대상 총 피해 ≈ 무기 기본 피해의 6배 이하(완만).
- **CFG**: `CLOCK_Q_CFG = { R: 155, hits: 12, interval: 0.05, mul: 0.32, add: 2, bleed: [3.2, 2.6], kb: 36, arc: 0.62, spiral: 0.24, scratch: 12 }`

### 3. 아트 · 파티 동기화 · 버전 · QA
- **아트**(`tools/gen_v264_art.py` → `images` 생성 · `pack_assets.py` 536 에셋): 로비 초상화 `burnt_blacksmith.webp`(277×560) · `clock_keeper.webp`(236×560), `sheet24_burnt_blacksmith`(672×616) · `sheet24_clock_keeper`(1008×616) — 걷기 12 + 공격 12(24프레임, 6×4), 변형 공격 시트 `atk12_burnt_blacksmith_{thrust,gun,cast}` · `atk12_clock_keeper_{heavy,gun,cast}` 6장, 무기 `w_cross_peen_hammer`(320×157) · `w_cathedral_clock_hand`(320×50), 일체형 파츠 `hw_cross_peen_hammer`(320×186) · `hw_cathedral_clock_hand`(320×99).
- **실측 메타**(`tools/measure_hw_v264.py` · `tools/measure_hand_anchor_v264.py` · `tools/apply_v264_meta.py`): `WEAPON_SPRITE` cross_peen_hammer `grip [116,76] len 97` · cathedral_clock_hand `grip [76,25] len 93`(len 42종 모두 상이) · `HAND_WEAPON_SPRITE` s 0.9928/0.9940 · `HAND_ANCHOR` 12+12프레임 × 2직업 · `HAND_ANCHOR_FAM` burnt_blacksmith `{thrust,gun,cast}` · clock_keeper `{heavy,gun,cast}` 12프레임씩 · `WEAPON_POSE`(heavy tilt -2.28 · thrust tilt -0.10) · `CLASS_FAMILY`·`WEAPON_FAMILY` heavy/thrust.
- **파티 동기화**(`src/party.js`): 원격 평타 `partyRemoteAttackFx` — `cross_peen_hammer`(forge 참격·불티·스파크) · `cathedral_clock_hand`(clock 참격·황동 스파크) isArc/slashDur 포함. 원격 Q `partyRemoteSkillFx` — `case 'burnt_blacksmith'`(crack·shockwave·ring(flat)·forge 참격·ember/spark/dust/smoke) · `case 'clock_keeper'`(12방향 시계방향 clock 참격 12 + scratch 12 + 황동/강철 스파크, t 0~-0.55 지연) 전부 `remote:true` 시각 전용.
- **로비/가이드**: 42직업 타일(마지막 42번째 `clock_keeper`, `42 CLASSES` 배지) · `fitClassTileNames` compact 절대배치에서 scaleX 시 중앙 정렬 보정(11자 「성당 시계탑 시계지기」 한 줄 수납) · 게임 가이드 **⑳ v2.6.4 카드** 추가(총 21장).
- **버전**: `GAME.ver = '2.6.4'` · `sw.js` CACHE `no-return-v2.6.4` · `manifest.json` description 「42직업 … 욕망의 화신 상향 … 무명의 노기사 … 41번째 불탄 대장간 견습공·달궈진 쐐기 망치 · 42번째 성당 시계탑 시계지기·성당 대분침 …」 · `shell.html` 「42 CLASSES」.
- **`qa.py` AR 섹션(v2.6.4, 9체크)** + `tools/qa_split.py` `par` 파트: AR1 버전·카탈로그(42직업/42무기·두 직업 스탯·무기 수치·CFG·SLASH_STYLE·드롭 풀 41종) · AR2 아트 에셋·실측 메타 · AR3 로비·가이드 ⑳(21장) · AR4 인게임 시작(HP 250/150·무기 수치·Q 쿨 10/8.74) · AR5 평타(forge 화상 틱·clock 고속) · AR6 「화덕 불티 강타」(80px 도약·반경 140·화상·1.4초 기절·넉백 320·보스 기절 면제·룬 0) · AR7 「자정의 12연타」(12틱 시계방향·scratch 12·출혈·총 피해 완만) · AR8 파티 동기화 · AR9 스크린샷·콘솔 에러 0.
- 기존 QA 갱신: 40→42 / 2.6.3→2.6.4 전반 · 개수 의존 체크(타일·무기·도감·시트·atk12 137장·294조합·가이드 21장) · `A7c`/`M2` 스탯 예외 2직업 추가 · `Q3a` 참격 스타일 19종(초승달 20·slam 5) · `M5`/`P6h` 신규 2직업 시그니처.
- **전 26파트 1,427체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)**: p1 380 · p2 338 · p3 44 · pv 71 · pw 9 · px 58 · py 29 · pz 23 · paa 14 · pab 47 · pac 57 · pad 53 · pae 12 · paf 56 · pag 59 · pah 38 · pai 22 · paj 26 · pak 14 · pal 10 · pam 18 · pan 12 · pao 9 · pap 10 · paq 9 · par 9.
- 검수 이미지: `shots/_qa_v264_lobby_blacksmith.png` · `shots/_qa_v264_lobby_clock_keeper.png` · `shots/_qa_v264_blacksmith_Q.png` · `shots/_qa_v264_clock_keeper_Q.png` · `shots/_v264_probe/sheet.png`(인게임 대기·공격 4컷).

## v2.6.3 모바일(컴팩트) 좌상단 상태창 컴팩트 축소 · 긴 버프 칩 문구 압축

> 배포 범위: **GitHub `rule0504/no-return` `main` → GitHub Pages(<https://rule0504.github.io/no-return/>) 웹앱 전용**. 사용자 지시(`#26676` + `#26687` **"상태창만 줄여"**)에 따라 **픽클 미니앱(`mini-app` · `work/no-return-mini/index.html`)은 수정·배포하지 않는다.**

### 1. 모바일(compact) 좌상단 상태창 `#hudTL`만 컴팩트 축소 (`src/ui.css`)
- `body.compact #hudTL`: `max-width: 50%` → **`min(300px, 36vw)`** · `left:4px; top:3px`.
- `body.compact .hudPlate`: 프레임 `7→6px` · 패딩 `2px 5px 2px 2px` · `gap:2px` · `.hudRow gap:1px`.
- `body.compact .vialWrap`: **54→42px** (마진 -5/-3/-5/-4) · `.bars gap:1.5px`.
- `body.compact .barRow`: `13px 1fr` gap 2 · `.barIco` 16→**13px** (svg 9.5px) · `.bar` 높이 12→**10px** (`min-width:56px` · border 2px) · `.hpRow .bar` 15→**12px**.
- `body.compact .barTxt` 7.5→7px · `.barTag` 6→5.5px · `#hudCounts` gap 7→5 · `.count` 12.5→**11.5px** · `.icoCoin` 11px · `.icoGem` 8×10.5px · `#hudFloor` 8.5→8px.
- 실측(동일 4칩+시너지 3 시나리오, `tools/measure_hud_v263.py`): **844×390 422×154.2(65,072px²) → 300×128.5(38,550px²) = 면적 -40.8%** · **667×375 333.5×171.2(57,095px²) → 240.1×142.3(34,166px²) = 면적 -40.2%** (폭 -29~28% · 높이 -17%).
- **건드리지 않은 것**: 조이스틱 134×134 · 터치 버튼(`#touchBtns` 176×158 · Q 60 · 공격 82 · 구르기 56 · 스왑 58) · 우상단 미니맵(`#hudTR`/`#miniWrap` 128×90.6) · 코인 강화/내 빌드(`#hudBR` 132×114) · 데스크톱(!compact: `#hudTL` 372px · 핏병 86px · 게이지 19/23px · 프레임 10px · 칩 10.5px) — 전부 v2.6.2와 동일.

### 2. 긴 버프 칩 문구 압축 (`src/ui.js`)
- `chipOathPassive`(무명의 노기사): 대기 **`기사도 대기`** · 발동 **`기사도 발동 · 감쇄10% 치명+15%`** (기존 `'🛡 이뤄지지 못한 기사도 발동 · 받는 피해 -10% · 치명 +15%'`의 15~27자 → 5~20자). 전체 설명은 `title` 툴팁에 그대로.
- `chipOathSword`: **`서약검 1단계 · 0/100`** (단계별 XP 그대로) · 4단계 MAX **`서약검 4단계 · 극한`**. `title` 에 단계 이름(낡은 철검·백은 극한의 명검 등)과 연마 XP, 상세 수치는 [내 빌드]와 무기 슬롯(`.slotName`/`.slotRar`)에 유지.
- `chipAvariceDesire`(「탐욕의 저울 +18% (3/8)」) 등 다른 칩 문구는 그대로(AO4 호환).
- **컴팩트 칩 1줄 말줄임** (`body.compact .buffChip`): `font-size:7.5px; line-height:1.3; padding:0 4px; max-width:100%; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; display:inline-block`. `#buffRow gap:2px` · `#synRow` gap 3px/margin 0 · `.synChip` 7.5px.
- 게임 가이드 **⑲ v2.6.3 카드** 추가(총 20장).

### 3. 버전 · QA · 배포
- `GAME.ver = '2.6.3'` · `sw.js` CACHE `no-return-v2.6.3` · `manifest.json` description 에 「모바일 상태창 컴팩트 축소」 추가.
- `qa.py` **AQ 섹션(v2.6.3, 9체크)** + `tools/qa_split.py` `paq` 파트: AQ1 버전·sw·manifest·가이드 ⑲(20장) · AQ2 844×390 `#hudTL` 면적 40.8%↓·최대 폭·핏병 42px·게이지 10/12px·프레임 6px · AQ3 조이스틱/터치/미니맵/hudBR 크기 불변 + 겹침 0 · AQ4 컴팩트 칩 4개 1줄 말줄임(nowrap/hidden/ellipsis)·압축 문구·7.5px·title 툴팁 · AQ5 긴 칩 말줄임 실측(넘치는 문구 scrollWidth>clientWidth · 광대의 원무 1줄 · 탐욕의 저울 칩 호환) · AQ6 667×375 면적 40.2%↓·36vw · AQ7 데스크톱 1280×720 기존 비율 유지 · AQ8 칩 문구 변형(대기/발동/1단계/4단계 극한) · AQ9 에러 0.
- 기존 QA 갱신: 버전 고정값 `2.6.3` 전반 · `AP4`/`AP5`/`AP6` 새 칩 문구(`기사도 대기`, `기사도 발동 · 감쇄10% 치명+15%`, `서약검 N단계 · XP`/`서약검 4단계 · 극한`) + title 툴팁 확인 · `AO2`/`AP3` 가이드 카드 수 19→20.
- **전 25파트 1,418체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)**: p1 380 · p2 338 · p3 44 · pv 71 · pw 9 · px 58 · py 29 · pz 23 · paa 14 · pab 47 · pac 57 · pad 53 · pae 12 · paf 56 · pag 59 · pah 38 · pai 22 · paj 26 · pak 14 · pal 10 · pam 18 · pan 12 · pao 9 · pap 10 · paq 9.
- 검수 이미지: `shots/_qa_v263_hud_844x390.png` · `shots/_qa_v263_hud_667x375.png` (무명의 노기사 4칩 + 시너지 3 최대 폭 시나리오).

## v2.6.2 40번째 신규 직업 「무명의 노기사」 · 40번째 전용 무기 「서약의 강철검」(교체 불가 · 4단계 자체 연마)

> 배포 범위: **GitHub `rule0504/no-return` `main` → GitHub Pages(<https://rule0504.github.io/no-return/>) 웹앱 전용**. 사용자 지시(`#25309`)에 따라 **픽클 미니앱(`mini-app` · `work/no-return-mini/index.html`)은 수정·배포하지 않는다.**

### 1. 신규 직업 · 「무명의 노기사」(`nameless_knight`, 40번째 · 200 GEM 해금)
- **스탯**: `STR 2 · SPD 2 · VIT 2 · GREED 2 · SANITY 2` (합 10pt — 5대 극단 화신에 이은 2/2/2/2/2 예외).
- **서사**: *"기사가 될 재능도 작위도 얻지 못한 채 늙었지만, 평생 갈고닦은 칼 실력과 기사도만은 놓지 않은 백발의 종자"* (백발·회색 수염·검은 안대·낡은 강철 판금·회갈색 털 망토 — V8 시안 `work/murim-shots/no_return_nameless_guardian_v8_preview.png` 톤, 마법·오라 없음).
- **고유 패시브 「이뤄지지 못한 기사도」** (`OATH_PASSIVE_CFG = { hpFrac: 0.50, partyR: 220, dmgCut: 0.10, critAdd: 0.15 }`): 체력 **50% 이하**이거나 반경 **220px 이내 생존 파티원**이 있으면 `hurtPlayer`에서 받는 피해 추가 **-10%**(VIT 감쇄와 별도 곱연산) · `critChance`에서 치명타 확률 **+15%**(상한 0.65+0.15). HUD 칩 `chipOathPassive`(발동/대기) · 내 빌드 창 `buildPassive`에 상태·체력·파티원 근접 여부 표시.
- **Q 「백전노장의 검무 · 호위 일섬」**(쿨 10초 · SANITY 2 → 9.6초, 마법·오라·둥근 돔 금지 — 순수 강철 검술 `SLASH_STYLE.oath = { pal:'steel', crescent:1, sheen:1, drops:2 }`):
  1. 시전 즉시 반경 **150px 적 투사체 전부 상쇄**(사방으로 스치는 백철/은빛 검선 호 + 스파크, ring·돔·폭발 fx 0),
  2. 조준 방향 짧게 파고들기(`dash 62px`) + 고속 정밀 강철 연참 — **1~2단계 2연참 / 3~4단계 3연속 난무**(마지막 일격 ×1.25 + 비보스 **경직 0.3초**, 전 타 **출혈 3.2×2.6**),
  3. **4초간 호위 태세** — 본인 받는 피해 **-35%** · 반경 **220px 파티원 받는 피해 -25%**(`party.js` `skl` 수신 시 로컬 파티원에게 `buffs.oathWard`, HUD 칩 `chipOathWard`).
  - `src/party.js`: `partyRemoteAttackFx` isArc에 `oath_steel_sword` 추가 · `partyRemoteSkillFx` `case 'nameless_knight'`(원격 검선 호 + 파티원 호위 경감, 둥근 돔 없음).

### 2. 전용 무기 · 「서약의 강철검」(`oath_steel_sword`, 40번째 · 교체 불가 · 4단계 자체 연마)
- **교체 불가**: `swapWeapon` 가드(슬롯 1 고정 · 도굴꾼의 등짐을 들어도 무기 교체 불가) · `openWeaponModal`은 무명의 노기사 전용 **「무기 분해 · 연마 흡수」** 모달(`data-testid="oathAbsorb"`, SWAP 버튼 없음) · 상호작용 힌트 `[무기] 분해 → 연마 흡수` · 드롭 풀 `DROP_WEAPON_POOL`에서 제외(다른 직업·상자·바닥에 안 나옴).
- **분해 연마 XP + 코인**(`oathDismantleWeapon`): 일반(r0) **+25XP/+4코인** · 고급(r1) **+40/+7** · 희귀(r2) **+60/+11** · 심연(r3) **+85/+16**. 적 처치로도 연마 XP(일반 +6 · 엘리트/중간보스 +25 · 보스 +60).
- **4단계 자체 연마**(`run.swordTier` 1~4 · `run.swordXp` · `OATH_SWORD_CFG.xpNeed [0,100,260,480]`) — `wStats`에서 티어 배율 적용:

| 단계 | 이름 | 필요 XP | 피해 | 공속 | 치명 | 사거리 |
|---|---|---|---|---|---|---|
| 1 | 낡은 철검 | 0 | 27 | cd 0.44 | — | 122 (arc 1.45 · kb 95) |
| 2 | 잘 닦인 강철검 | 100 | ×1.25 (33.8) | cd 0.44 | — | 132 (+10) |
| 3 | 다마스커스 명검 | 260 | ×1.55 (41.9) | +12% (cd 0.393) | +10% | 140 (+18) |
| 4 | 백은 극한의 명검 | 480 | ×1.90 (51.3) | +20% (cd 0.367) | +20% | 148 (+26) |

- **4단계 평타 탄 상쇄** (`PARRY_CFG.oath4 = { max: 999, power: 99 }` · `parryProfile`에서 제외하고 `doAttack`이 `oathT4`로 직접 판정): 평타 궤적 안의 적 투사체를 `parryable:false` 포함 전부 베어 떨어뜨림.
- **시각 구분**: `oathTierImg(key, img, tier)` — 2단계 은빛 광택 · 3단계 다마스커스 물결 · 4단계 백은 명검 톤(스프라이트 픽셀 변화). HUD 슬롯 `.slotName`「서약의 강철검 N단계 · XP x/need」· `.slotRar`「강철검 N단계 · 이름」· 칩 `chipOathSword` · 내 빌드 `buildOathSword` · 승급 토스트.

### 3. 아트 파이프라인 (`tools/gen_v262_art.py` → `gen_atk12_v262.py` → 실측 → `apply_v262_meta.py`)
- 생성 8장(`images` / `images --edit`, 약 2분): hero `art_src/nameless_knight.webp`(315×560) · w `art_src/v231/w_oath_steel_sword.webp`(320×102) · hw `art_src/v232/hw_oath_steel_sword.webp`(320×109) · `art_src/v24/sheet24_nameless_knight.webp`(6×4, 768×616) · 변형 `atk12_nameless_knight_{thrust,gun,cast}.webp`(6×2).
- 실측 메타(`src/data.js`): `WEAPON_SPRITE.oath_steel_sword = { w:320, h:102, grip:[44,41], len:91 }` · `HAND_WEAPON_SPRITE = { w:320, h:109, grip:[45,42], s:0.998, len:91, off:[1,1] }` · `HAND_ANCHOR.nameless_knight`(idle [21,29] · w/a 12프레임, 8프레임 수동 보정 `tools/anchors_sel_v262.json`) · `HAND_ANCHOR_FAM.nameless_knight`(thrust/gun/cast 12프레임) · `WEAPON_FAMILY/CLASS_FAMILY = heavy` · `WEAPON_POSE.oath_steel_sword = { pose:'heavy', tilt:-2.22, px:8, py:-44 }`. len 40종 모두 상이(91).

### 4. 버전 · QA · 배포
- `GAME.ver = '2.6.2'` · `sw.js` CACHE `no-return-v2.6.2` · `manifest.json` description "40직업 … 욕망의 화신 상향 … 무명의 노기사·서약의 강철검(4단계 연마)" · `shell.html` "40 CLASSES" · 게임 가이드 **⑱ v2.6.2 카드** 추가(총 19장).
- **전 40직업 Q 시전 설명 `toast(...)` 제거**: `src/game.js`의 Q 헬퍼·`useSkill` 안 스킬 시전 토스트 32개 호출 삭제(머리 위 `addText` 플로팅 유지, 유물·GEM·축복 등 시스템 토스트 유지) → QA `AP7c`로 40/40 미노출 확인.
- `qa.py` **AP 섹션(v2.6.2, 10체크)** + `tools/qa_split.py` `pap` 파트: AP1 버전·카탈로그·CFG · AP2 아트 에셋·실측 메타 · AP3 로비·가이드⑱(19장) · AP4 인게임 시작(HP 190 · 27/0.44/122 · 쿨 9.6 · 슬롯/칩) · AP5 패시브(50%·파티원 220px·×0.90 별도 곱연산·치명 +15%·HUD/빌드) · AP6 교체 불가·분해 보상·4단계 승급 수치·처치 XP·4단계 톤 · AP7 Q(150px 전탄 상쇄·62px 대시·2연참/3연속+출혈·경직·호위 -35%/-25%·4단계 평타 탄 상쇄) · AP7b 파티 동기화 · AP7c 전 40직업 토스트 미노출 · AP9 에러 0.
- 기존 QA 갱신: 39→40 카운트 전반(melee 19/12/9 · 참격 스타일 19종·17분리 · 131 atk12 시트 · 280조합 · len/anchors 40 · 로비 40타일 10줄 4×10 마지막 무명의 노기사 · 가이드 19장 · AM1 nAtk 131 · AE2 131 · Z/S/W/Y/AC/AF/AG/AH/AJ/AK 40 등) · A3 잠금 39 · A7c/M2 10pt 예외 · M5 nameless_knight 시그니처.
- **전 24파트 1,409체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)**: p1 380 · p2 338 · p3 44 · pv 71 · pw 9 · px 58 · py 29 · pz 23 · paa 14 · pab 47 · pac 57 · pad 53 · pae 12 · paf 56 · pag 59 · pah 38 · pai 22 · paj 26 · pak 14 · pal 10 · pam 18 · pan 12 · pao 9 · pap 10.
- 검수 이미지: `shots/_qa_v262_nameless_lobby.png` · `_qa_v262_nameless_Q.png`(적탄 상쇄 검선 호 + 호위 태세 칩) · `_qa_v262_nameless_tier4.png`(4단계 백은 명검) · `shots/_v262_anchor/`(손 좌표 오버레이 8장).

## v2.6.1 욕망의 화신 상향 · 생명(VIT) 상향

> 배포 범위: **GitHub `rule0504/no-return` `main` → GitHub Pages(<https://rule0504.github.io/no-return/>) 웹앱 전용**. 사용자 지시(`#25309`)에 따라 **픽클 미니앱(`mini-app` · `work/no-return-mini/index.html`)은 갱신하지 않는다.**

### 1. 욕망의 화신(`desire_avatar`) 상향 (`src/data.js` · `src/game.js` · `src/ui.js`)
- **전용 무기 `avarice_scales`(탐욕의 황금 대저울)**: `dmg 23→29` · `cd 0.56→0.48` → 초당 DPS **41.1→60.4** (치명타 35% · 근접 평균 대비 충분한 손맛). 치명타 추가 코인 드롭 등 기존 특성 유지.
- **Q 「욕망의 태엽 슬롯」 `DESIRE_Q_CFG` 배율**: `mul1 1.25→1.55` · `add1 10→14` · `mismatchMul 1.0→1.35` · `skull3Mul 1.3→1.65` · `skull2Mul 1.6→1.85` · `chaliceMul 1.5→1.85` · `crownMul 2.2→2.6`. (`dist 132` · `kb1 50` · `R2 180` · `q_slot r 82` 등 v2.6.0 값 유지. `desireSlotResult`/`desireAvatarQCast` 폴백 상수도 동일하게 갱신.)
- **고유 패시브 「탐욕의 저울」** (`DESIRE_PASSIVE_CFG = { coinStep: 50, pct: 0.06, maxStacks: 8 }`): `calcDamage`에서 `player.cls === 'desire_avatar'`일 때 `m *= 1 + Math.min(8, Math.floor((run.coins || 0) / 50)) * 0.06` 곱연산 — **보유 코인 50개당 피해 +6% (최대 8스택 = +48%)**. `desireGreedStacks()` 헬퍼.
- **UI 반영**: 로비 직업 설명(`CLASS_MAP.desire_avatar.passive` + `skill.desc` 새 배율), HUD 버프 줄에 현재 스택 칩 `탐욕의 저울 +18% (3/8)` (`data-testid="chipAvariceDesire"`), [내 빌드] 창 패시브 줄(`data-testid="buildPassive"`), 게임 가이드 **⑰ v2.6.1 카드**.
- 실측(코인 0 → 400): 평타 29 → 43 · Q 1타 59 → 87 · 왕관×3 2타 154 → 228 · `calcDamage(100)` 100→148(8스택 캡) · 다른 직업 무영향.

### 2. 생명(VIT) 상향 (`src/data.js` · `src/game.js` · `src/ui.js`)
- **최대 HP**: `startRun` `maxHp = PLAYER_BASE_HP(150) + stats.VIT * 20` (기존 `* 10`). 인런 코인 강화 `upg.VIT`는 1/2 효율로 **최대 HP +10**/칸 (기존 +5, `buyUpgrade`의 본 강화·피의 할인 추가 상승 모두 +10).
- **받는 피해 감소** (`VIT_DMG_CUT = { perLob: 0.02, perUpg: 0.01, cap: 0.35 }` · `vitDamageCut()`): `hurtPlayer`에서 `dmg *= 1 - Math.min(0.35, player.stats.VIT * 0.02 + run.upg.VIT * 0.01)` — VIT 1당 **-2%**, `upg.VIT` 1당 **-1%**, 합산 최대 **35%** 캡. 다른 피해 배율(plate · 사슬 철벽 · 유리 심장 등)과 곱연산.
- **UI 문구**: `ST_DESC.VIT` "최대 HP +20 · 받는 피해 -2%" · `UPG_DESC.VIT` "최대 HP +10 · 받는 피해 -1%" · 로비 스탯 힌트 · 코인 강화 모달(UPG_DESC 자동) · 가이드 ⑰.
- 실측: 불멸의 화신 VIT 10 → 최대 HP 350 · 피해 100→80 / +upg 10 → 70 / VIT 20(40%)은 35% 캡 → 65 / 철가면 VIT 3 → 94 / 욕망의 화신 VIT 0 → 100.

### 3. 버전 · QA · 배포
- `GAME.ver = '2.6.1'` · `sw.js` CACHE `no-return-v2.6.1` · `manifest.json` description "…욕망의 화신 상향…". `python3 build.py` → `index.html` 36,416,226 chars(약 36.4MB).
- `qa.py` **AO 섹션(v2.6.1, 9체크)** + `tools/qa_split.py` `pao` 파트: AO1 버전·수치(sw·manifest·무기 29/0.48·DESIRE_Q_CFG 전수·DESIRE_PASSIVE_CFG·VIT_DMG_CUT·ST_DESC/UPG_DESC) · AO2 로비 설명·스탯 힌트·가이드 ⑰ · AO3 패시브 calcDamage 스택/캡/곱연산/타 직업 무영향 · AO4 HUD 스택 칩·내 빌드 · AO5 대저울 평타·공속 실측 · AO6 태엽 슬롯 1타·2타 실데미지 · AO7 VIT 최대 HP 39직업 전수·배분·upg +10 · AO8 VIT 받는 피해 감소 실측·35% 캡·plate 곱연산 · AO9 콘솔/페이지 에러 0.
- 기존 QA 갱신: 버전 고정값 2.6.1 · AM1 `crownMul` 2.6 · AM4d/AM4e 욕망 Q 새 배율 · AM5a 대저울 29/0.48 · AM4c 불멸의 화신 VIT 10 최대 HP 350→보호막 상한 90 · S1c/S1d/S14 VIT +20/+10 · VIT 피해 감소 반영 피격 수치(Q7c·Q7d · V2g · V2k · V7b · V7q · AK2f).
- **전 23파트 1,399체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)**: p1 380 · p2 338 · p3 44 · pv 71 · pw 9 · px 58 · py 29 · pz 23 · paa 14 · pab 47 · pac 57 · pad 53 · pae 12 · paf 56 · pag 59 · pah 38 · pai 22 · paj 26 · pak 14 · pal 10 · pam 18 · pan 12 · pao 9.
- 검수 이미지: `shots/_qa_v261_desire_hud.png`(욕망의 화신 HUD 「탐욕의 저울 +18% (3/8)」 칩 · HP 150/150 · 코인 150).

## v2.6.0 전 층 몹·중간보스·보스 8프레임 모션 · 욕망의 화신 Q 재조정 · 폰 모달/3슬롯 UI 수정

> 배포 범위: **GitHub `rule0504/no-return` `main` → GitHub Pages(<https://rule0504.github.io/no-return/>) 웹앱 전용**. 사용자 지시에 따라 **픽클 미니앱(`mini-app`)은 갱신하지 않는다.**

### 1. 모션 스프라이트 시트 — 50키 × (walk8_ + atk8_) = 100장 (WebP, 5,220KB)
- 확정 시안 `work/murim-shots/no_return_mob_skeleton_sheet_dark.png` · `no_return_boss_cleric_sheet_dark.png`(플레이어 24프레임 시트와 같은 먹선·셀음영 다크 판타지 톤) 기준, 기존 정지 스프라이트(`art_src/v260/edit/base_<key>.png` — 기존 스프라이트를 초록 캔버스에 얹은 `--edit` 베이스)로 `images --edit` 생성.
- 생성 파이프라인: `tools/gen_mob_v260.py`(키 50종 · 걷기 종류 10[`biped/stalk/quad/serp/crawl/float/wheel/blob/winged/spider`] · 공격 종류 9[`slam/cleave/claw/bite/cast/stomp/wheel/scream/wing`] · 4×2 그리드 · 크로마 그린 · `--missing` 이어하기) → `tools/pack_mob_v260.py`(크로마 그린 전면 제거 · 4×2 셀 정수 분할 · 셀 경계 침범 잘라내기 · 발바닥 기준선·발 중심 정렬 · 체급별 셀 높이 · WebP Q70) → `art_src/v260/{walk8,atk8}_<key>.webp` 100장 + `art_src/v260/motion_meta.json` → `tools/pack_assets.py`(v260 디렉토리 추가) → `src/data.js` `MOB_MOTION` 50키 주입.
- **키 50종 전수**: 일반 26(`skeleton · grave_wraith · coffin_bearer · ghoul · maggot · pus_abomination · cultist · zealot · flesh_hound · flesh_giant(brute 스프라이트 키) · coin_specter · gold_exec · drowned_crawler · barnacle_leech · abyss_diver · blood_leech · flayed_torso · meat_choir · iron_penitent · saw_puppet · iron_maiden · void_shade · rift_stalker · bell_herald · bone_warlock · stalker`) · 중간보스 16(`mb_iron_maiden · mb_bone_necro · mb_plague_pus · mb_rat_chimera · mb_blood_zealot · mb_flayed_cerb · mb_gold_exec · mb_vault_gargoyle · mb_anchor_diver · mb_kraken_jailer · mb_bone_weaver · mb_leech_queen · mb_iron_torturer · mb_brazier_golem · mb_void_exec · mb_eye_herald`) · 보스 8(`boss_chain · boss_flesh · boss_eye · boss_void · boss_drowned · boss_choir · boss_seraph · boss_unmaker`).
- `MOB_MOTION[key] = { ch(셀 높이 px), wf(걷기 프레임/초), ah(공격 후 회수 홀드 초) }` — 체급이 무거울수록 느리고 묵직하다(사용자 지시: 가볍게 통통 튀지 않게).

| 체급 | 셀 높이 ch | 걷기 wf (8프레임 1바퀴) | 공격 회수 홀드 ah |
|---|---|---|---|
| 일반 몹 19키 | 76~116 | 5.5~7.5 fps (평균 6.45 · 1.07~1.45초) | 0.30s |
| 대형·엘리트 8키(coffin_bearer·pus_abomination·flesh_hound·gold_exec·abyss_diver·meat_choir·iron_maiden·bell_herald) | 121~128 | 4.2~5.2 fps (평균 4.66) | 0.36s |
| 중간보스 16키 | 137~151 | 4.1~4.8 fps (평균 4.24) | 0.44s |
| 보스 8키 | 196~252 | 2.4~3.2 fps (평균 2.80 · 1바퀴 2.5~3.3초) | 0.56s |

### 2. 렌더링 · 게임 로직 (`src/art.js` · `src/game.js` · `src/party.js` · `src/data.js`)
- `src/art.js`: `enemyMotionInfo(e)`(키→walk8_/atk8_ 시트·MOB_MOTION) · `enemyMotionFrame(e)` → `{sheet:'walk'|'atk', idx}` — **공격 선딜(`atkAnim>0`) 0→4프레임**(`floor(p*5)`, p=1-atkAnim/atkDur) → **타격 후 회수 홀드(`atkHold>0`) 5→7프레임**(5+floor(q*3)) → **이동 중(`moving`) 걷기 0→7 루프**(`floor(walkT*wf)%8`) → 정지 시 0번(중립). 시트 미로드 시 기존 정지 스프라이트 폴백.
- `updateEnemyAnim(dt)` — 모든 몹·중간보스·보스 AI를 건드리지 않고 `atkAnim` 상승(새 공격: `atkDur` 기록·`atkHold` 초기화)·0 하강(타격 순간: `atkHold = atkHoldDur = MOB_MOTION[key].ah`)을 감지해 일괄 재생. `game.js` `updateEnemies(dt)` 직후 호출.
- `drawEnemy`: `enemyMotionFrame(e)` 가 있으면 4×2 시트에서 `(idx%4, floor(idx/4))` 셀을 `h * mfh/ch` 비율로 그린다(기존 bob·lunge 는 시트 경로에서 0 · `facing` 좌우 반전·피격 플래시·엘리트/보스 오라 유지). 2페이즈 각성 등 기존 연출 그대로.
- `src/party.js`: 스냅샷에 이동 비트 `f|=64` + `s[10]=atkDur` 추가 → 게스트(`partyMakeGuestEnemy`/`partyApplyEnemySnapshot`)가 같은 걷기/공격 모션 재생. 게스트는 8Hz 스냅샷 사이에도 `atkAnim` 을 로컬 감소(`partyGuestUpdateEnemies`)시켜 프레임이 고르게 흐르고, `atkDur` 가 바뀐 스냅샷을 새 공격으로 판정. 구버전 호스트(비트 없음)도 `tx/ty` 거리(>1.2px)로 이동 감지.
- `GAME.ver = '2.6.0'` · `sw.js` CACHE `no-return-v2.6.0` · `manifest.json` description "전 층 몹·보스 8프레임 모션". `index.html` 36.4MB(이전 29.3MB 대비 +모션 5.2MB).

### 3. 욕망의 화신 Q 「욕망의 태엽 슬롯」 재조정 (`DESIRE_Q_CFG`)
- `dist: 84→132`(제단이 플레이어 앞쪽으로 더 멀리 낙하) · `kb1: 250→50`(1타 넉백 대폭 약화 — 몹이 2타 범위에 남는다) · `R2: 150→180`(2타 3릴 폭발 반경) · 제단 `q_slot r: 118→82` → `W0=168.1 · H0≈279.3` · 위로 조준 시 제단 중심 `ty ≤ ROOM.F.y1+90` 클램프(제단 지붕이 화면 밖으로 잘리지 않음). 그 외 3릴 확률표(왕관×3 2.2배 확정 치명·금화 14 / 성배×3 회복・공포 -10 / 해골 강출혈 / 불일치 광기 +3) 불변.

### 4. 폰 UI 수정 — 축복·무기 모달 세로 잘림 · 3슬롯(도굴꾼의 등짐) 겹침 · 250ms 관통 가드 (`src/ui.css` · `src/ui.js`)
- `.modal.blessing, .modal.weapon { max-height: calc(100% - 16px) }` (+`body.compact/.rot/.tiny` 동일) · `.mBody { overflow-y:auto; min-height:0 }` · `body.compact .modalBack{padding:8px}`.
- `body.compact` 축복 카드 축소(캔버스 112px · 이름 12.5px · 효과 9.5px · 여백) → 3택/3종 보유+속임수 주사위 리롤 상태도 **스크롤 없이 한눈에**(844×390: modal 326px · mBody 292/292, 667×375 동일).
- 무기 비교 3슬롯: 2열로 접히던 `@media (max-width:700px)` → **560px** 로 낮춰 667×375·844×390 에서 **4열 유지** + `body.compact .modal.weapon` 카드·캔버스(46/40px)·글자·버튼(34px) 축소 → SWAP 1~3·떠난다 모두 화면 안(667×375: modal 282px · mBody 248/248).
- 모달 열림 중 터치 레이어 숨김: `body.modalOpen #touch{display:none}` → 모달 떠난다 버튼과 우하단 상호작용/구르기/Q 버튼 **rect 교차 0**.
- 도굴꾼의 등짐(`hasPack`) 3슬롯 하단 스트립: `body.compact.touchMode.hasPack #hudBL` 슬롯 52×60·간격 3px(tiny 44×52) · `#interactHint` 를 스트립 위(bottom 76/66px)로 올려 **겹침 0**.
- **250ms 관통 가드**: `closeModals()` 가 모달을 실제로 닫으면 `App.modalGuardUntil = performance.now() + 250` 기록 → `#tAttack`(상호작용/공격)·`tRoll`·`tSkill`·`tSwap`·슬롯 클릭·`btnDoors`·`interactHint`·캔버스 터치 문 진입(`pointerdown`)이 250ms 동안 무시된다.('떠난다' 직후 같은 자리 연속 탭·문 진입 탭이 관통하지 않는다.)

### 5. QA · 스크린샷 · 검증
- `qa.py` **AN 섹션(v2.6.0)** + `tools/qa_split.py` `pan` 파트(11체크): AN1 버전·카탈로그(50키 전수 매핑·보스 8·중간보스 16·층별 몹 16·엘리트 8) · AN2 100장 WebP 디코드·4×2·800프레임 비어있음/잘림/키잉실패 0 · AN3 체급별 템포 규칙 · AN4 인게임 실측(뼈 병사·심해 잠수부·철처녀 관지기·사슬 집행자 걷기 0~7 순환·사이클≈8/fps·공격 0→7·타격 idx 5·회수 홀드 0.30/0.36/0.44/0.56) · AN5 `drawEnemy` 픽셀 해시 실측 · AN6 파티 게스트 동기화 · AN7 욕망 Q 새 수치·클램프·1타 후 R2 잔류 · AN8 폰 UI 844×390·667×375(모달 비잘림·4열·터치 숨김·스트립 겹침 0·250ms 관통 무시 후 정상 동작) · AN9 문 진입 탭 250ms 가드 · AN10 콘솔/페이지 에러 0.
- 기존 QA 버전 고정값을 2.6.0 으로 갱신, AM4d(욕망 Q) 체크를 새 수치(kb1 50 → 실측 ≤90 · q_slot r 82 · dist 132 · R2 180)로 갱신.
- **전 22파트 1,389체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)**.
- 검수 이미지: `shots/_v260_motion_strips.png`(12키 걷기 8|공격 8 패킹 스트립 몽타주) · `shots/_v260_ingame_motion_montage.png` · `shots/_qa_v260_mobs_ingame.png` · `shots/_qa_v260_miniboss_ingame.png` · `shots/_qa_v260_boss_ingame.png` · `shots/_qa_v260_desire_Q.png` · `shots/_qa_v260_bless|blessfull|weapon|weapon3_{844x390,667x375}.png`.
- 재현 도구: `tools/gen_mob_v260.py` · `tools/pack_mob_v260.py` · `tools/shot_v260.py` · `tools/smoke_v260.py`(인게임 프레임 전환 스모크).

## v2.5.9 5대 극단 화신(39직업) · 신규 무기 5종(39무기) · 정신(SANITY) Q 특화

### 1. 정신(`SANITY`) 스탯 · 인런 `정신 집중` 상향 (`src/data.js` · `src/game.js` · `src/ui.js`)
- 로비 스탯 `SANITY`(`ST_DESC.SANITY`): 기존 `공포·광기 저항 +6% · 극복 +2%` + **Q 스킬 피해 +4% · Q 스킬 쿨타임 -2%** (포인트당).
- 인런 코인 강화 `UPG_DESC.SANITY` (`정신 집중`): 절반 효율 — 회당 **Q 스킬 피해 +2% · Q 스킬 쿨타임 -1%**.
- `SANITY_Q_CFG = { dmgPer: 0.04, cdPer: 0.02, upgDmgPer: 0.02, upgCdPer: 0.01, cdMin: 0.45 }` · `sanitySkillDmgMul()` / `sanitySkillCdMul()`(쿨 감소 하한 0.45) → `useSkill` 쿨·Q 피해 계산(`calcSkillDmg` 경로)에 실제 반영, `skillCdMax` 에도 적용(전 직업 Q 쿨이 SANITY 만큼 짧아짐 — 예: 집행관 9→8.64s·SANITY 10 7.2s).

### 2. 신규 무기 5종 (`WTYPES` 34 → 39)
| 무기 | 계열 | 피해 · 주기 · 사거리 · 원호 · 넉백 | 특징 | w_ 실측 (w×h · grip · len) | hw_ 실측 (w×h · grip · s · off) |
|---|---|---|---|---|---|
| `ruin_maul` 흑요석 파쇄 망치 | melee/heavy | 32 · 0.78s · 132 · 1.45rad · 260 | 초고딜 파쇄 내려찍기 · 참격 스타일 `maul`(핏빛 균열) | 320×152 · [80,75] · 103 | 320×164 · [80,76] · 0.9928 · [1,1] |
| `wind_claws` 질풍의 3지 클로 | melee/twin | 14 · 0.22s · 86 · 1.25rad · 26 | 초고속 3줄기 청록 발톱 연타(twin) | 320×144 · [6,77] · 63 | 320×125 · [51,67] · 0.8522 · [46,1] |
| `blood_tower_shield` 피의 성채 대방패 | melee/heavy | 22 · 0.60s · 118 · 1.65rad · 300 | 거대 가시 대방패 밀치기 | 170×320 · [24,152] · 59 | 207×320 · [62,152] · 0.9940 · [38,1] |
| `avarice_scales` 탐욕의 황금 대저울 | melee/heavy | 23 · 0.56s · 135 · 1.45rad · 110 | 치명타 적중 시에만 추가 코인 드롭(`critCoin: 3` → 3코인·총 9) · 참격 스타일 `scales`(황금 초승달) | 320×129 · [125,62] · 95 | 320×130 · [125,62] · 0.9980 · [0,0] |
| `halo_wheel` 성흔의 만다라 광륜 | ranged/cast | 20 · 0.48s · 340 · 투사체 | 회전 황금 성흔 고리 발사(r16 · 관통 2 · 수명 (340-16)/760 · `PROJ_SHAPE.halo_wheel` · 총구 `halo`) | 320×312 · [14,150] · 57 | 320×270 · [56,129] · 0.8620 · [44,0] |

### 3. 신규 5대 극단 화신 (`CLASSES` 34 → 39 · 스탯 하나만 10 · 나머지 0)
| 직업 | 스탯 10 | 시작 무기 | Q 스킬 (쿨) | 효과 |
|---|---|---|---|---|
| `ruin_avatar` 파괴의 화신 | STR | `ruin_maul` | 「대지 붕괴 · 단죄의 일격」(11s) | `q_ruin_slam` 전방 지면 내려찍기(폭발 r150 · 균열 r124) + `crack` + `shockwave` · 광역 초고딜+강넉백(≥250)+출혈 |
| `gale_avatar` 질풍의 화신 | SPD | `wind_claws` | 「무한 잔영 난무」(9s) | 5방향 청록 잔영 `q_gale` 5장 + 5단 베기(0.055초 간격)+출혈 · 왕복 횡단 후 원위치 복귀 |
| `immortal_avatar` 불멸의 화신 | VIT | `blood_tower_shield` | 「피의 요새 · 불멸의 포효」(11s) | 최대 HP 30% 보호막(상한 90) + `thornring` 가시 충격파 · 주변 적 강넉백(≥290) · 잃은 HP 비례 추가 피해 · 출혈 |
| `desire_avatar` 욕망의 화신 | GREED | `avarice_scales` | 「욕망의 태엽 슬롯」(11s · 2단계) | 1타: 고딕 흑철 태엽 슬롯 제단(`fx_slot_altar` 337×560) 강림 낙하 충격파+넉백 → 0.5초 뒤 3릴 멈춤 후속 폭발 — 👑×3 2.2배·확정 치명·금화 14 / 🍷×3 1.5배+HP 회복+공포 -10 / 💀×3 1.3배 강출혈 · 💀2일치 1.6배 강출혈 / 불일치 1.0배·광기 +3 |
| `mind_avatar` 깨달음의 화신 | SANITY | `halo_wheel` | 「정화의 천벌」(11s · SANITY 10 → 8.8s) | 하늘에서 `q_purify` 정화 빛기둥 + 성스러운 룬(rune holy) · 광역 피해 · 1.5초 기절 · 공포·광기 -15% · 횃불 +35% 회복 |

- 아트: hero 5장(560px) · `sheet24_<cls>` 5장(6×4 · 24프레임) · 변형 `atk12_<cls>_<fam>` 16장(총 128장) · `HAND_ANCHOR` 12+12 / `HAND_ANCHOR_FAM` 실측(오버레이 검수 `shots/_v259_anchor/`) · `w_`/`hw_` 5종 · 욕망의 태엽 슬롯 심볼 `fx_slot_altar`(337×560) · `fx_slot_crown`(247×230) · `fx_slot_chalice`(149×230) · `fx_slot_skull`(151×230) · `paintSkillIcon` 5종 · 지도 아트 `SLASH_PALS.gold` + `SLASH_STYLE.scales/maul`(참격 스타일 16종).
- 생성 파이프라인: `tools/gen_v259_art.py`(hero·w·fx·hw·walk·own·atk 변형 생성 + `--finalize` 크로마키) · `tools/gen_atk12_v259.py`(sheet24/atk12/hw 패킹) · `tools/sel_helper_v259.py` → `tools/measure_hand_anchor_v259.py` → `tools/measure_hw_v259.py` → `tools/v259_weapon_sprite.json` + `tools/anchors_sel_v259.json` → `tools/apply_v259_meta.py` → `tools/pack_assets.py` · `build.py` · `tools/shot_v259.py` · `tools/finish_v259.sh`.

### 4. 파티 · UI · QA · 배포
- `src/party.js`: 5대 화신 원격 Q 이펙트(`q_ruin_slam` · `q_gale`×5+slash · `thornring` · `q_slot` · `q_purify`+rune · 모두 `remote: true`·피해 0) · `halo_wheel` 원격 투사체(시각 전용) · `ruin_maul` 원격 참격.
- `src/shell.html` 「39 CLASSES」 · `manifest.json` 39직업 · `GAME.ver = '2.5.9'` · `sw.js` `no-return-v2.5.9` · 게임 가이드 ⑮ 카드 · 로비 4열 39타일(10줄 `[4×9, 3]`, 마지막 카드 깨달음의 화신) 내부 세로 스크롤 유지(1200×800 · 844×390 폰 가로 검증).
- `qa.py` **AM 섹션 18체크 신규**(버전·카탈로그 39/39·신규 스프라이트 · 화신 정의/아이콘/가이드 ⑮ · SANITY 실제 반영(로비 ×1.40·인런 ×1.20·둘 다 ×1.60 · 쿨 하한 0.45) · 화신 Q 5종 실동작(욕망 2단계 3릴 판정표 포함) · 신규 무기 5종 수치/치명타 코인/halo 투사체/wind_claws 연타 · 파티 원격 · 39직업 로비 2뷰포트 · Q 실렌더 스냅샷 5장 · 콘솔 에러 0) + 전 파트 39직업/39무기 갱신(39앵커 · atk12 128장 · 273조합 · 참격 스타일 16종). SANITY 가 전 직업 Q 쿨·피해에 반영되므로 기존 수치/반올림 여유 갱신(S2a/S2b · AJ3b/AJ3c/AJ3g · AK2 · P5c · V2i · AH3e · AG7a/AH6a 마지막 카드).
- **전 21파트 1,378체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)** (`p1 p2 p3 pv pw px py pz paa pab pac pad pae paf pag pah pai paj pak pal pam`).
- 핵심 검수 스샷: `shots/_v259_avatars_5Q_montage.png` · `shots/_qa_v259_<cls>_Q.png` 5장 · `shots/_v259_<cls>_Q_closeup.png` 5장 · `shots/_qa_v259_lobby_1200x800.png` · `shots/_qa_v259_lobby_844x390.png` · `shots/_qa_v252_all27_scale.png` · `shots/_v259_anchor/`.
- `index.html` 재빌드(약 29.2MB) · `rule0504/no-return` `main` 커밋·푸시 + GitHub Pages 배포. **사용자 지시(`#25309`)에 따라 픽클 미니앱은 업데이트하지 않음.**

## v2.5.8 촉수 2종 · 금서 고퀄 먹선·셀음영 스프라이트 교체

- 참고 시안 `work/murim-shots/no_return_tentacles_hq_v2_preview.png` — 기존 코드 곡선/단순 실루엣 도형을 `images` CLI 로 뽑은 고퀄 먹선·셀음영 스프라이트로 교체(강한 디스필 크로마키 → `art_src/v258/*.webp` → `src/assets.js` WebP data URI 내장, 5종).
- **심연술사(`abyss`) Q 「심연의 촉수」** (`drawTentacles` → `drawTentacleCluster('void')`):
  - `fx_void_rune` (461×460) — 깨진 돌바닥 느낌의 보라 엘드리치 룬 마법진/균열. 지면에 눌러 그린 타원(scale 1, 0.64)으로 천천히 회전하며, `rune` fx 가 색상별로 선택(어비스 `#b48bff` → `fx_void_rune`, 금서 서기관 `#ff3a5a` → `fx_crimson_rune`, 그 외 `fx_rune_blood`).
  - `fx_void_tentacles` (795×640) — 빨판이 선명한 흑보라 공허 촉수 다발. 한 장의 스프라이트를 가로 띠 18줄로 잘라 줄마다 사인파로 좌우로 흔들어(꿈틀거림) + 호흡 스케일 + 기울기, 등장 0.30초 팽창·종료 0.45초 페이드.
  - 구 `createRadialGradient` 공허 웅덩이 · `bezierCurveTo` 코드 촉수 · `_circ` 빨판 도형 전부 제거.
- **금서 서기관(`forbidden_scribe`) Q 「금서 해방 · 심연 촉수」**:
  - `q_tome`: 분홍 실루엣(`tintSprite('w_grimoire')`) · 코드 눈/별 도형 제거 → `fx_grimoire_tome` (882×560, 쇠사슬·자물쇠 가죽 표지 · 피 묻은 양피지 · 진홍 룬 문자)가 지면에서 떠올라 좌우로 펼쳐지듯 열리며 부유(`sx 0.64→1.0 + 오버슈트`, `sy 0.84→1.0`, 기울기 흔들림). 뒤에 `fx_crimson_rune` 반투명 후광.
  - `q_tentacles`: `fx_crimson_tentacles` (620×640, 가시 돋친 진홍·흑색 촉수 다발 + 핏빛 웅덩이)가 핏빛 룬 `fx_crimson_rune` (458×460, 가시 원형 룬 마법진) 위로 솟구쳐 꿈틀거림(`drawTentacleCluster('crimson')`).
  - fx push 순서를 `q_tentacles` → `q_tome` 으로 바꿔 금서가 촉수 다발 위로 떠오르게 함(본게임 `scribeQCast` · 파티 `src/party.js` 동일).
- **파티 원격(`src/party.js`)**: `abyss` 원격에 `q_void_tentacles` 추가(공허 룬 + 촉수 스프라이트가 동일하게 재생), `forbidden_scribe` 원격은 `rune`(#ff3a5a→`fx_crimson_rune`) + `q_tentacles` → `q_tome` 순서.
- `GAME.ver = '2.5.8'` · `sw.js` `no-return-v2.5.8` · `tools/pack_assets.py` 에 `art_src/v258/*.webp` 추가 · `tools/gen_v258_art.py`(생성+`--finalize` 디스필 크로마키) · `tools/shot_v258.py`.
- `qa.py` **AL 섹션 10체크 신규** — AL1 버전·스프라이트 5종 내장, AL2a~e N3 구 도형 금지(코드 곡선·분홍 실루엣 제거, 스프라이트 `drawImage` 전용), AL3/AL4 심연술사·금서 서기관 Q 실렌더 픽셀(보라/진홍 계열) + 프레임 간 꿈틀거림 차, AL5 파티 원격, AL6 콘솔 에러 0. 전 파트 버전 문자열 2.5.8 갱신.
- **전 20파트 1,360체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)** (`p1 p2 p3 pv pw px py pz paa pab pac pad pae paf pag pah pai paj pak pal`).
- 핵심 검수 스샷: `shots/_v258_ingame_tentacles_2classes.png` · `shots/_qa_v258_abyss_Q.png` · `shots/_qa_v258_forbidden_scribe_Q.png` · `shots/_v258_{abyss,forbidden_scribe}_Q_closeup.png`.
- `index.html` 재빌드·`rule0504/no-return` `main` 커밋·푸시 + GitHub Pages 배포. **사용자 지시(`#25309`)에 따라 픽클 미니앱은 업데이트하지 않음.**

## v2.5.7 2차 신규 5직업 — 29 → 34직업 · 34무기 1:1 고유 주인 완성

### 1. 신규 5직업 (`CLASSES` 29 → 34 · 기본 스탯 합 8 유지)
| 직업 | 시작 무기 | 계열 | Q 스킬 (쿨) | 효과 |
|---|---|---|---|---|
| `sulfur_pyro` 유황 방화광 | 화염방사기 (`flamer`) | gun | 「유황 용광로 폭발」(11s) | 등 뒤 유황 탱크 압력 방출 — 360° 거대 유황 화염 고리 폭발(반경 168 · 넉백 · 화상) + 지면 3초 **유황 불장판**(반경 150 · 0.4초 틱 지속 피해·화상·둔화) |
| `forbidden_scribe` 금서 서기관 | 금지된 마도서 (`grimoire`) | cast | 「금서 해방 · 심연 촉수」(11s) | 전방/주변(중심 92 · 반경 172) 피·보라빛 금서 환영(`q_tome`) + 심연 촉수 여러 갈래 강타(`q_tentacles`) · 범위 출혈 · **1.8초 속박** |
| `citadel_arbalist` 성채 석궁병 | 연발 쇠뇌 (`crossbow`) | gun | 「공성 철창포」(10s) | 거대 공성 철창 1발 직선 발사(최대 520 · 경로 반경 34) — 경로 상 적 전원 관통 · 강한 넉백(320) → 0.22초 뒤 벽/사거리 끝 착탄 충격파 파편 광역 폭발(반경 118) |
| `freischutz` 마탄의 사수 | 장총 머스켓 (`musket`) | gun | 「일곱 번째 마탄」(11s) | 푸른·진홍 악마의 마탄 1발 — 방 안 적들 사이 **최대 7번 자동 도탄** 연쇄 추적 관통(0.10초 간격) → 7번째 타격은 푸른·진홍 악마 불꽃 광역 폭발(반경 138) · 적이 1~2명이어도 남은 도탄을 소진(같은 적에게 되튕김) |
| `heavy_gunner` 중갑 탄약수 | 태엽 개틀링 기관총 (`gatling`) | gun | 「과열 탄막 폭풍」(12s) | 3초간 회전 총열 풀가동 — 전방 부채꼴(±0.66rad · 사거리 420) 황동 탄환·붉은 예광탄 0.055초 간격 난사(탄피·넉백·화상) · **시전 중 받는 피해 35% 감소** |

- 각 직업: hero(560px) · `sheet24_<cls>` 24프레임(6×4) · 변형 공격 시트 `atk12_<cls>_<fam>` 15장(3계열 × 5직업 · 총 112장) · 실측 `HAND_ANCHOR`(idle + 걷기 12 + 공격 12) / `HAND_ANCHOR_FAM`(변형 12프레임) — red-dot 검수 `shots/_v257_anchor/` · `paintSkillIcon` 전용 문양 5종 · `party.js` 원격 Q 이펙트(`remote: true`, 피해 0).
- 신규 스킬 설정: `PYRO_CFG` · `SCRIBE_CFG` · `ARBALIST_CFG` · `FREISCHUTZ_CFG` · `GUNNER_CFG` · `drawFx` `q_sulfuring`/`q_tome`/`q_tentacles`/`q_siege`/`q_chain`/`q_devilburst` · `updateZones` `sulfurfire` 불장판 · `hurtPlayer` `gunnerGuard` 35% 감소.
- 시작 무기 34종이 34직업에 **1:1 고유**로 대응(신규 무기 없음 — 기존 화염방사기·마도서·석궁·머스켓·개틀링의 주인 확정).

### 2. 로비 34직업 UI — 4열 유지 + 타일 확대 + 내부 세로 스크롤 (`src/ui.css` · `src/style.css` · `src/ui.js`)
- `#classGrid` 4열(`repeat(4,1fr)`) 유지 · 34타일(9줄)은 패널 안에서 **세로 스크롤**(`overflow-y:auto`) — 일반 뷰포트 타일 최소 **80px**, 폰 가로 compact **62px**(`fitClassTileNames()` 기본 13px / 10px).
- 잠금 **`200 GEM` 배지**는 타일 우상단 모서리에 작게 고정(자물쇠 아이콘 숨김) — 캐릭터 얼굴·직업명을 가리지 않음 · `[던전 출정]`·`[👥 파티 플레이]` 버튼과 패널은 종전처럼 화면 안.

### 3. QA · 배포
- `GAME.ver = '2.5.7'` · `sw.js` `no-return-v2.5.7` · `shell.html` 「34 CLASSES」 · `manifest.json` 34직업 · 게임 가이드 ⑭ 카드.
- `qa.py` **AK 섹션 14체크 신규**(v2.5.7 카탈로그 · 신규 5직업 메타/아이콘 · 가이드 ⑭ · 5직업 Q 실동작 · 파티 원격 Q · 34직업 스크롤 로비) + 전 파트 카운트 갱신(34직업 · 112 시트 · 238조합 · 34앵커) + 로비 검사(AF1/AJ5/AG6/AH5/AG7/AH6/J5/X7)를 **「4열 유지 + 타일 최소 높이 + #classGrid 내부 세로 스크롤 + 패널/버튼 겹침 0」** 기준으로 갱신.
- **전 19파트 1,350체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)** (`p1 p2 p3 pv pw px py pz paa pab pac pad pae paf pag pah pai paj pak`).
- `python3 build.py` → index.html 약 24.2MB(25,398,550 chars). `rule0504/no-return` `main` 커밋·푸시 + GitHub Pages(`https://rule0504.github.io/no-return/`) 배포. **사용자 지시(`#25309`)에 따라 픽클 미니앱 업데이트는 생략.**
- 핵심 검수 스샷: `shots/_v257_ingame_5classes.png` · `shots/_v257_heroes_review.png` · `shots/_qa_v257_lobby_{1200x800,1024x600,844x390_phone,844x390_scrolled}.png` · `shots/_qa_v257_<cls>_Q.png` · `shots/_v257_anchor/`.

## v2.5.6 1차 신규 6직업 · 신규 무기 2종 · 카타나 이름 변경 — 29직업 · 34무기

### 1. 무기 변경 · 신규 무기 2종 (`src/data.js` · `src/game.js` · `src/art.js` · `src/party.js` · `src/ui.js`)
- `parry_katana` 한글명 **「패링 카타나」→「카타나」** (en `PARRY KATANA` 유지 · 도감/설명 갱신).
- **33번째 `spiral_lance` 나선 랜스** — `melee`/`thrust` 계열 · 피해 24 · 주기 0.62s · 사거리 165 · 원호 0.42rad · **방패 무시 관통**(`shieldBreak`) · **소닉 충격파 고리 2겹** · parry `mid`. 검기 스타일 `lance`(핏빛 나선 교차 호 + 송곳 찌르기). 아트 `w_spiral_lance`(320×60 · grip [112,29] · len 101) · `hw_spiral_lance`(320×113 · grip [112,30] · s 0.9952 · off [1,1]).
- **34번째 `double_halberd` 쌍월 방천화극** — `melee`/`heavy` 계열 · 피해 22 · 주기 0.54s · 사거리 138 · 원호 1.5rad · **3연격 콤보**(1타 횡베기 → 2타 역베기 → 3타 직선 관통 찌르기: range 165 · arc 0.45 · 1.35배 · style `lance`) · 출혈 [2.2, 2.0] · parry `heavy`. 검기 스타일 `moonhalberd`. 아트 `w_double_halberd`(320×89 · grip [110,44] · len 89) · `hw_double_halberd`(320×115 · grip [110,46] · s 0.994 · off [1,2]).

### 2. 신규 6직업 (`CLASSES` 23 → 29 · 기본 스탯 합 8 유지)
| 직업 | 시작 무기 | 계열 | Q 스킬 (쿨) | 효과 |
|---|---|---|---|---|
| `blood_knight` 참상의 서약 기사 | 나선 랜스 | thrust | 「피의 성창 투창」(11s) | 0.26s 비행 후 착탄 폭발(반경 108) · 3초 사슬 속박(이동 정지) · 출혈 · 창가시 솟구침 |
| `horn_halberdier` 검은 뿔 폴암 기사 | 쌍월 방천화극 | heavy | 「쌍월 파천참」(11s) | 즉시 360° 쌍월 회전 베기 → 0.2s 후 전방 지면 초승달 파쇄 폭발(넉백 300 · 강출혈) |
| `blind_iaido` 맹인 납도 검객 | 카타나 | lash | 「심안 발도 · 납도」(10s) | 발도 태세 1.5초(쿨 0 유지 · 이동·평타·패링 가능 · 벤 적 발도 표식) → Q 재입력/만료 시 납도로 표식 적 일제 참격 폭발(패링 성공 1회당 배율 +0.5, 최대 3.0배) → **납도 후 쿨 시작** |
| `monster_butcher` 괴물 도축자 | 도살도 | heavy | 「광란의 도축 난도질」(10s) | 전방 8연속 교차 난도질(0.06s 간격 · 원호 1.6rad) · 광역 출혈 · 처치 시 HP +4 |
| `blood_brawler` 핏빛 광투사 | 피 묻은 가시 권갑 | twin | 「철혈 연타 · 파쇄권」(10s) | 6연속 주먹 잔상 러시 + 마지막 정권 충격파(넉백 320 · 1.2초 기절, 보스 제외) |
| `mask_duelist` 가면 무도회 결투사 | 핏빛 레이피어 | thrust | 「심홍 결투 인장」(11s) | 원형 스텝 46px으로 주변 적 장미 인장 각인 → 0.4s 후 일제 관통 폭발 · 강출혈 |

- 각 직업: hero(560px) · `sheet24_<cls>` 24프레임(6×4) · 변형 공격 시트 `atk12_<cls>_<fam>` 20장(총 97장) · 실측 `HAND_ANCHOR`(idle+걷기 12+공격 12) / `HAND_ANCHOR_FAM`(변형 12프레임) — red-dot 검수 `shots/_v256_anchor/` · `paintSkillIcon` 전용 문양 · `party.js` 원격 공격/스킬 이펙트(`remote: true`, 피해 0).
- 신규 스킬 설정: `LANCE_CFG` · `CLEAVE_CFG` · `IAIDO_CFG` · `BUTCHER_CFG` · `BRAWLER_CFG` · `ROSE_CFG` · `drawFx` `q_lance`/`q_fist`/`rose`.

### 3. 로비 29직업 UI · QA · 배포
- `src/shell.html` 「29 CLASSES」 · `manifest.json` 29직업 · `src/ui.css`/#classGrid 8줄 대응(비-compact `minmax(48px,1fr)` · compact `minmax(36px,1fr)` gap 3px · 자물쇠 아이콘 숨김 + 가격 배지 직업명 위 고정) · `fitClassTileNames()` 최소 글자 크기에서도 넘치는 긴 이름(「가면 무도회 결투사」 등)은 가로 `scaleX`로 한 줄 수납 → 1200×800 · 1024×600 · 844×390 폰 가로 모두 스크롤 없이 패널 안.
- `GAME.ver = '2.5.6'` · `sw.js` `no-return-v2.5.6` · 게임 가이드 ⑬ 카드 · 무기 도감 34종(방패 무시 관통·소닉 충격파 고리 2겹 / 3연격 콤보 1.35배 문구).
- QA: `qa.py` **AJ 섹션 26체크 신규**(카탈로그 · 신규 2무기 실동작 · 6직업 Q 실동작 · 파티 원격 이펙트 · 로비 3뷰포트) + 전체 **18파트 1,336체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)**.
- `python3 build.py` → index.html 22,818,920 chars(약 22.8MB — 20MB 미니앱 한도를 넘으면 GitHub Pages 배포만 수행). `rule0504/no-return` `main` 커밋·푸시 + GitHub Pages(`https://rule0504.github.io/no-return/`) 배포. **사용자 지시(`#25309`)에 따라 픽클 미니앱 업데이트는 생략.**

## v2.5.5 시너지 HUD 1줄 압축 배지 — 0개 비움 · 1~2개 칩 1줄 · 3개↑ `[✦ 시너지 N]` 단일 배지 · 탭 상세

좌상단 시너지 HUD(`#synRow`)가 시너지가 늘어날수록 여러 줄로 쌓여 전투 화면을 가리던 문제를 해결(v2.5.5).

### 1. 1줄 압축 배지 (`src/ui.js` · `src/ui.css`)
- 활성 시너지 **0개**: `#synRow` 비움.
- 활성 시너지 **1~2개**: 기존처럼 아이콘+이름 칩 표시하되 `flex-wrap: nowrap; overflow: hidden`으로 1줄 고정. 각 칩 클릭/탭 → `openRelicSheet()` 상세 창(내 빌드: 축복·유물·시너지).
- 활성 시너지 **3개 이상**: `<button type="button" class="synChip synSummary" data-testid="syn-summary">✦ 시너지 N</button>` 단일 배지 1개로 통합 — 21개 전부 활성화해도 1줄 배지 1개만 표시돼 전투 화면을 가리지 않음.
- `#synRow`·`.synChip`·`.synSummary`에 `pointer-events: auto; cursor: pointer; touch-action: manipulation` 적용, 클릭/터치 시 `openRelicSheet()` 연결(`App.modal`이 열려 있지 않을 때 동작).
- `GAME.ver = '2.5.5'`, `sw.js` `no-return-v2.5.5`.

### 2. QA · 배포
- `qa.py` 신규 **AI 섹션 22체크**: AI1 버전·스타일 · AI2 0개 비움 / 1개 칩 / 2개 칩 1줄 / 8개 `✦ 시너지 8` 단일 버튼 / 21개 `✦ 시너지 21` 1줄 배지 · AI3 칩·배지 클릭 → 상세 모달(시너지 8종·유물 13종 / 21종·유물 37종) · 다른 모달 열려 있을 때 무시 · 닫기 후 재열림 · AI4 폰 가로(844×390 터치) 8개 배지·탭 모달·2개 칩 1줄·21개 배지.
- `tools/qa_split.py` 전체 **17파트 1,456체크 100% PASS (FAIL 0 · 콘솔/페이지 에러 0)** (`qa_last.log`) — 기존 `pah` 38 + 신규 `pai` 22.
- 스크린샷 `shots/_qa_v255_*`: `syn_2_chips` · `syn_8_badge` · `syn_8_modal` · `syn_21_badge` · `syn_21_modal` · `mobile_844x390_8syn` · `mobile_modal`.
- `python3 build.py` → **index.html 19,750,932 bytes (19.75MB)** — 20MB 미니앱 한도 내. GitHub `rule0504/no-return` `main` 커밋·푸시 + 픽클 미니앱 `5d15d564-31d3-4135-8bcc-8e2a7d1a0a82` 업데이트(`no-return-save-v1` 보존).

## v2.5.4 신규 23번째 직업 「저주 재단사」(`cursed_tailor`) · 32번째 공용 무기 「고딕 대가위」(`giant_shears`) · 중앙선 스위트스팟 · 23직업 로비

신규 직업 1종 + 신규 공용 무기 1종(총 **23직업 · 32무기**). 사용자 확정 사양(`#24399`)대로 고딕 대가위 공격 각도 정중앙(±0.34rad ≈ ±20°)에 적중하면 **피해 +35% · 치명타 발생 시 치명타 데미지 +50%(치명타 배율 1.8 → 2.3)** 와 **진홍 X자 섬광**이 터진다.

### 1. 신규 32번째 공용 무기 「고딕 대가위」 `giant_shears` (`src/data.js` · `src/game.js` · `src/art.js` · `src/party.js`)
- 분류/계열 `melee` / `heavy` · 피해 `22` · 공격 주기 `0.56s` · 사거리 `124` · 원호 `1.35rad` · 넉백 `90` · 출혈 `[2.5, 2.2]`.
- **중앙선(스위트스팟) 판정**: 공격 각도와 `enemyHit` 몸통 중심 각도의 차이 `|angleDiff| <= 0.34rad` 인 적에게 `피해 ×1.35`, 치명타면 추가로 치명타 배율 `+0.50`(×2.3). 조건: `WTYPES.giant_shears.sweetArc/sweetMul/sweetCritAdd` · `SHEARS_CFG`.
- **X자 가위질 궤적**: 메인 강철 호(arc 1.35 · range 124) + 반대 방향 교차 호(arc 0.783 · `t: -0.025`) 2장(`style: 'shears'`, steel 팔레트 · `SLASH_STYLE.shears`). 중앙선 적중 시 ±45° **진홍 X자 섬광**(katana 참격 2호 · range 40 · arc 0.5) + 링 + `"중앙선!"` 문구(한 스윙 1회).
- 아트: `w_giant_shears`(320×147) · `hw_giant_shears`(320×129 · 손+무기 일체형) WebP 생성·내장. `WEAPON_SPRITE`(`grip [48,88]` · `len 62` — 기존 31종과 중복 없는 32종 전부 상이) · `HAND_WEAPON_SPRITE`(`grip [84,77]` · `s 0.8611` · `off [43,1]` · `len 62`) 실측 등록 · `WEAPON_POSE` heavy · `WEAPON_FX` shears · `PARRY_CFG` heavy · `WEAPON_FAMILY` heavy · 무기 도감 특성 문구(중앙선 ±19.5° · +35% · 치명타 데미지 +50% · 진홍 X자 섬광).

### 2. 신규 23번째 직업 「저주 재단사」 `cursed_tailor` (`src/data.js` · `src/game.js` · `src/art.js` · `src/ui.js`)
- 시작 무기 `giant_shears`(23직업 전원 고유 시작 무기 불변식 유지) · 기본 스탯 `STR 2 · SPD 2 · VIT 2 · GREED 0 · SANITY 2`(합 8 — 기존 22직업 규격과 동일) · 계열 `heavy` · 가이드 ⑫ 카드 추가.
- **Q 「싹둑 난도질」 (쿨 11s)**: 전방 부채꼴(r 124 · 원호 1.35rad) **초고속 4연속 가위질** — 즉시 1타 + `0.10s` 간격 지연 큐 3타(`player.shearsQ` → `updateRun`), 타당 메인 호 + 교차 호 2장. 짝수 타 **청빙**(`shears_ice` — `SLASH_PALS.frost` 신규) · 홀수 타 **진홍**(`shears_blood` — blood 팔레트) 초승달 궤적 교대.
- 피격 적을 **붉은 실로 꿰매 2.5초 둔화**(`thread` fx — `fx_thorns` 스프라이트를 대상까지 늘여 잇는 스프라이트 전용 렌더 + `fx_hit` 바늘땀 · 적 몸 위 "꿰매짐" 표시).
- Q도 같은 중앙선 판정(±0.34rad) 적용: 피해 `×1.35` · 치명타 시 치명타 배율 `+0.50` · 중앙선 적중마다 진홍 X자 섬광. **마지막 4타**에는 중앙을 가르는 **거대 백금-진홍 X자 일섬**(`shears` 은백 팔레트 참격 + `katana` 진홍 참격 · ±45° · range 86 · arc 0.62) + 폭발(r 118) + 충격파.
- 아트: `hero_cursed_tailor`(246×560 — 창백한 맨얼굴·다크서클·붉은 실 흉터·헝클어진 검은 머리·높은 깃 다크 빅토리아 재단사 코트·어깨의 붉은 실타래 3개·노란 줄자·가죽 장갑) · `sheet24_cursed_tailor`(6×4 24프레임 696×616) · `atk12_cursed_tailor_{thrust,gun,cast}`(6×2 변형 시트 3장 — heavy는 기본 시트 사용) · `HAND_ANCHOR`/`HAND_ANCHOR_FAM` 실측 등록 + red-dot 육안 검수(`shots/_v254_anchor/`) · `paintSkillIcon` 전용 가위·실 문양.

### 3. 파티 동기화 (`src/party.js`)
- `partyRemoteAttackFx`: `giant_shears` 1회 X자 싹둑(shears 2호) + 중앙 진홍 X자 섬광(katana 2호) + 링 (`remote: true` · 피해 0).
- `partyRemoteSkillFx`: `cursed_tailor` Q 4연속 청빙·진홍 가위질(0.10초 간격 8호) + 붉은 실(thread 3가닥) + 마지막 4타 백금-진홍 X자 일섬 + 폭발·충격파·링 (`remote: true` · 피해 0).
- `partyRemoteAttack`: 공격 이벤트(`atk`)에 실린 무기(type·등급·저주)로 원격 파티원 무기를 즉시 동기화(0.5초 주기 `st` 대기 제거).

### 4. UI · 도감 · QA · 배포
- `src/shell.html` 로비 배지 `"23 CLASSES"` · `manifest.json` 23직업 · 가이드 ⑫ 카드 · 무기 도감 32종(근 12/중 12/원 8) · 23직업 6줄 유지(4·4·4·4·4·3 = 마지막 줄 3칸) — 1200×800 · 1024×600 · 844×390 · 844×360 · 915×412 · 800×360에서 카드 이름 한 줄·겹침 0·버튼 잘림 0 검증.
- `qa.py` 신규 **AH 섹션 38체크**: AH1 카탈로그/에셋/메타/가이드/도감 · AH2 고딕 대가위 중앙선 피해 ×1.35 · 치명타 배율 +0.50(2.3×) · 경계 |angleDiff| ≤ 0.34(0.32/0.33 중앙선 vs 0.36 일반) · 진홍 X자 섬광 · X자 가위질 궤적 · 출혈 · AH3 Q 4타 0.10초 간격(0·0.1·0.2·0.3초) · 사거리/원호 밖 무영향 · 둔화 2.5초 및 해제 · 청·홍 초승달 8호 · 붉은 실 · 마지막 4타 백금-진홍 X자 일섬 + 폭발 + 충격파 · 중앙선 ×1.35/×2.3 · AH4 파티 원격 Q·공격(remote·피해 0) · AH5 23직업 로비 6뷰포트(6줄 4·4·4·4·4·3) · AH6 폰 가로 스크롤·탭 선택(저주 재단사 · 「싹둑 난도질」). 기존 QA 카운트류를 23직업·32무기(근 12/중 12/원 8 · atk12 77장 · 23×7=161조합 · 아이콘 128 · 슬래시 스타일 12종 · 참격 무기 14종)에 맞춰 갱신.
- `tools/qa_split.py` 전체 **16파트 1434체크 PASS** (`p1` 380 · `p2` 338 · `p3r` 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29 · `pz` 23 · `paa` 14 · `pab` 47 · `pac` 57 · `pad` 53 · `pae` 12 · `paf` 56 · `pag` 59 · **`pah` 38**), 콘솔/페이지 에러 0 (`qa_last.log`).
- 스크린샷 `shots/_qa_v254_*`: `cursed_tailor_montage`(hero·시트·평타 중앙선·Q 청빙/진홍/일섬·무기 아트) · `cursed_tailor_idle_hand` · `cursed_tailor_attack` · `cursed_tailor_Q_thread` · `cursed_tailor_Q_red` · `cursed_tailor_Q_burst` · `lobby_1200x800_selected` · QA 자동 `lobby_1200x800·1024x600·844x390(+scrolled·selected)` · red-dot 검수 `shots/_v254_anchor/`.
- 아트 도구: `tools/gen_v254_art.py` · `tools/gen_atk12_v254.py` · `tools/measure_hand_anchor_v254.py`(`tools/anchors_sel_v254.json`) · `tools/measure_hw_v254.py` · `tools/shot_v254.py`.
- `GAME.ver = '2.5.4'`, `sw.js` `no-return-v2.5.4`, `python3 build.py` → **index.html 19.75MB**(19,749,293 bytes — 20MB 미니앱 한도 내) → 픽클 미니앱(`5d15d564-31d3-4135-8bcc-8e2a7d1a0a82`, 저장값 `no-return-save-v1` 보존)·GitHub `rule0504/no-return` `main` 배포.

## v2.5.3 신규 5직업(혈월의 윤무자·재의 등불지기·무덤 사슬잡이·백골 수집가·가시사슬 형벌자) · 공용 무기 4종 · 22직업 로비 · 보물방→중간보스 문 수정

신규 직업 5종 + 신규 공용 무기 4종(총 **22직업 · 31무기**), 폰 가로 로비에서 잘리던 `[👥 파티 플레이]` 버튼 수정, 보물방 다음 문이 중간보스로 이어지지 않던 버그 수정을 반영.

### 1. 신규 공용 무기 4종 (`src/data.js` · `src/game.js` · `src/art.js` · `src/party.js`)
| 무기 | 분류·계열 | 피해 / 주기 / 사거리 | 특성 |
|---|---|---|---|
| **혈월 차크람** `chakram` | mid · throw | 18 / 0.48s / 260 | 일직선 관통 비행 → 최대 사거리에서 **0.30초 회전 대기** → 플레이어로 **회수**(왕복 2타 · 회수 시 `hitIds` 초기화로 다시 적중) · 출혈 2.5/2.2초 · 다중 관통 |
| **철제 유성추** `meteor_hammer` | mid · heavy | 26 / 0.72s / 128 (원호 1.45rad) | 넓은 사슬 원호 강타 · 강한 넉백(kb 220 · knock 22) · **55% 확률 기절 0.45초**(엘리트 절반 · 보스 면제) · 사슬 궤적 ring 이펙트 · blunt 내려찍기 |
| **뼈톱 부메랑** `bone_boomerang` | mid · throw | 14 / 0.42s / 230 | **곡선 궤적**(비행 중 진행 방향 1.9rad/s 회전 · `curve`)으로 다수 적을 훑고 돌아오는 부메랑 · 출혈 2.0/2.0초 · 다중 관통 |
| **눈알 룬 사슬낫** `kusarigama` | melee · lash | 19 / 0.46s / 132 (원호 1.35rad) | 1단 낫 베기(whip 참격) 직후 **2단 사슬 연장 타격**(사거리 1.28배 ≈169px · 62% 피해 · 출혈) · 출혈 2.5/2.2초 · **치명타 +12%** |
- **부메랑 궤적**(`updateProjectiles`): `boom` 투사체는 `out → (spin: spinBack초) → back` 상태 기계로 움직인다. `back`에서는 플레이어를 향해 되돌아오며 `hitIds`가 비워져 같은 적을 한 번 더 벤다(왕복 2타). 벽에 닿으면 일반 부메랑은 바로 회수, 분열 갈래(`qChild`)는 최대 2회 반사(`bounced`) 후 회수. 수명은 `shoot()`에서 `비행×2 + spinBack + 0.6초`로 연장.
- **기절 상태이상**(`spawnEnemy` `stun: 0` · `updateEnemies`): 기절 중인 비보스 적은 이동도 공격도 하지 못한다(`e.stun -= dt` · `if (e.stun > 0 && !e.boss) continue`).
- 아트: 각 무기 `w_<type>`(아이콘·바닥 드롭·투사체 · 320px WebP) + `hw_<type>`(손+무기 일체형 파츠 · 320px) 생성·내장, `WEAPON_SPRITE`·`HAND_WEAPON_SPRITE` 실측 등록(grip · s · off · len 44/92/66/74 — 전 31종 길이 상이) · `WEAPON_POSE`(throw/heavy/throw/thrust) · `WEAPON_FX`(chakram·bone_boomerang은 `muzzleFx('chakram'/'boomerang')`, meteor_hammer `blunt`, kusarigama `whip`) · `PROJ_SHAPE`(circle r17) · `PARRY_CFG`(meteor_hammer heavy · kusarigama mid).
- 무기 도감(`src/ui.js`)에 새 특성(왕복 2타 · 곡선 궤적 · 기절 확률/시간 · 치명타 보정 · 사슬 2단) 표시, 가이드 ⑪ 카드 추가, `manifest.json`·로비 배지 `22 CLASSES`.

### 2. 신규 5직업 (`CLASSES` 17 → 22직업)
| 직업 | 기본 무기 | 스탯 합 | Q 스킬 | 핵심 동작 |
|---|---|---|---|---|
| **혈월의 윤무자** `bloodmoon` (BLOODMOON DANCER) | 혈월 차크람 | 8 (STR2·SPD3·VIT1·GREED1·SAN1) | **혈월 분열 난무** (11s) | 전방에 거대 혈월 차크람(r22) 투척 → 110px 비행 후 **5갈래 분열**(±0.26rad 간격 · 각 0.55× 피해 · r18) → 던전 벽에서 **최대 2회 바운스** → 전부 플레이어로 **일괄 회수** · 경로의 적 관통 + 강한 출혈(3.2/2.8초) |
| **재의 등불지기** `ash_keeper` (ASH KEEPER) | 사슬 고문 화로 `brazier_flail` | 8 (STR2·SPD1·VIT3·SN2) | **꺼지지 않는 업화** (11s) | 등불 기둥을 꽂아 반지름 158 불꽃 고리 파동(피해 + 화상 4/2.6초) · **횃불 +20%** · **공포 −12%**(상한 100%·하한 0%) · `lightT 6초` 시야 확보 |
| **무덤 사슬잡이** `chain_warden` (CHAIN WARDEN) | 철제 유성추 | 8 (STR4·VIT3·SAN1) | **사슬 지옥 회오리** (12s) | 360° 회오리(반지름 190)로 주변 적을 중앙(46px)으로 **끌어당긴 뒤**(보스 제외 · 엘리트 50%) 반지름 150 강타 + **기절 1.15초**(엘리트 0.7 · 보스 면제) |
| **백골 수집가** `bone_collector` (BONE COLLECTOR) | 뼈톱 부메랑 | 8 (STR3·SPD2·VIT1·GR1·SAN1) | **해골 뼈무덤** (12s) | 전방에 **뼈가시 덫**(반지름 118 · 5초 지속 피해 · 둔화 1.2초) + **영혼불 해골 3마리** 소환(가장 가까운 적 추적 → 닿거나 6초 수명 만료 시 폭발 r74 · 화상 3/2초) |
| **가시사슬 형벌자** `thorn_chainer` (THORN CHAINER) | 눈알 룬 사슬낫 | 8 (STR3·SPD2·VIT1·SAN2) | **혈사슬 오망진** (11s) | 전방 96px에 반지름 172 **핏빛 오망성 룬** → 범위 내 모든 적 **X자 교차 절단**(katana 4방향 slash) + 강한 출혈(4.0/3.4초) |
- 아트: 직업마다 로비 초상 `hero_<cls>`(`<cls>.webp`) · 6×4 24프레임 `sheet24_<cls>` · 계열 변형 공격 시트 `atk12_<cls>_<fam>` 18장(bloodmoon·bone_collector·thorn_chainer 4종 / ash_keeper·chain_warden 3종) 생성·내장. `HAND_ANCHOR` 신규 5직업(실측 + 육안 검수) · `HAND_ANCHOR_FAM` 신규 5직업 · `CLASS_FAMILY`(bloodmoon throw · ash_keeper/chain_warden heavy · bone_collector throw · thorn_chainer lash) · `FAMILY_MOTION` 7계열 그대로 호환.
- **사슬낫 2단**(`applyChainStage` · `player.chainQ`): `doAttack`이 0.10초 지연 큐를 넣고 `updateRun`이 처리해 1단 베기 뒤 중거리(whip) 연장 궤적을 추가 타격한다.
- **영혼불 해골**(`skulls` · `updateSkulls` · `drawSkull`): `enterRoom`에서 초기화, `updateRun`에서 갱신, `ents`에 합류해 y 정렬 렌더.
- **Q 아이콘**(`art.js paintSkillIcon`): 신규 5직업 전용 문양(초승달 톱니 · 등불 불꽃 · 사슬 나선 · 해골+가시 · 오망성) 추가.

### 3. 파티 동기화 (`src/party.js`)
- `partyRemoteSkillFx`에 신규 5직업 Q 시각 이펙트 추가 — bloodmoon(5갈래 분열 차크람 시각 투사체 `boom`) · ash_keeper(등불 기둥·불꽃 고리·룬) · chain_warden(360° 충격파·slash 6.28) · bone_collector(뼈가시 덫 crack + 영혼불 폭발 3연발) · thorn_chainer(오망성 rune + X자 katana slash 4방향). 전부 `remote: true` 시각 전용.
- `partyRemoteAttackFx`에 신규 4무기 추가 — chakram(회수 궤적 `boom` 시각 투사체 noHit·피해 0) · bone_boomerang(곡선 `curve` boom 시각 투사체) · meteor_hammer(blunt slash + 사슬 궤적 ring) · kusarigama(1단 whip slash + 2단 사슬 연장 whip slash 1.28×). 원격 시각 투사체도 `updateProjectiles`의 `boom` 상태 기계로 fly→spin→back 회수 궤적을 그대로 재생하고 적 피해는 0.

### 4. 로비 22직업(6줄) UI — 폰 가로 `[👥 파티 플레이]` 잘림 수정 (`src/ui.css` · `src/ui.js` · `src/shell.html`)
- **원인**: 좌측 직업 그리드가 17→22장(5줄→6줄)으로 늘면서 타일 높이가 낮아져(≈78~85px) 비-compact에서 잠금 가격 배지와 직업명이 겹쳤고, 폰 가로(844×390, 상태바 감안 시 ≈360px) compact 중앙 패널에서 `[👥 파티 플레이]` 버튼 하단이 화면 밖으로 잘렸다.
- **수정**: 비-compact 잠금 오버레이를 상단 정렬(`justify-content:flex-start` · 자물쇠 12px)로 바꿔 낮은 타일에서도 이름과 겹치지 않게 함. compact는 타일 높이 48px(`grid-auto-rows:48px`)로 22장 6줄이 스크롤 없이 들어오고(더 낮은 화면은 그리드 스크롤), 중앙 패널은 `#btnParty` 38px 컴팩트 스타일·`#heroSkill .hsScale` 숨김·`#btnLevelUp` 축소·gaps 2px로 압축해 **360px 높이에서도 [던전 1-1 출정]·[👥 파티 플레이]가 모두 화면 안**에 들어온다. `fitClassTileNames` 최소 글자 크기를 compact 6px로 낮춰 긴 이름(가시사슬 형벌자)도 한 줄·타일 안에 유지.
- 검수 뷰포트: 1200×800 · 1024×600 · 844×390 · 844×360 · 915×412 · 800×360 (+ 실제 스크롤→마지막 카드 탭 동작).

### 5. 보물방 → 중간보스 단일 문 버그 수정 (`src/game.js enterRoom`)
- **원인**: `enterRoom`의 `treasure` 분기가 `depth >= roomsPerFloor`(보스 문)만 처리하고 `depth + 1 === minibossDepth()`(중간보스 문)를 빠뜨려, 보물방 클리어 뒤에는 일반 3갈래(찢어진 지도면 4갈래) 문이 열렸다.
- **수정**: `afterClear()`와 동일하게 `run.depth + 1 === minibossDepth()`면 단일 `[{ type:'miniboss', idx:0, x: doorXs3()[1], sealed:false }]` 문을 만든다(torn_map `doorCount=4`여도 단일 문). 일반 보물방은 기존 `rollDoors()` 유지.

### 6. 에셋 크기 최적화 (미니앱 20MB 한도)
- 신규 에셋 추가로 단일 `index.html`이 23.0MB까지 커져 20MB 미니앱 한도에 걸릴 상황 → `atk12_*`(74장 q58) · `sheet24_*`(22장 q66) · 60KB 이상 대형 배경/보스 WebP(q72)를 재압축해 **index.html 19.28MB**로 내림(치수 불변 · `HAND_WEAPON_SPRITE`/`WEAPON_SPRITE` 픽셀 검증 전부 유지). 원본은 `work/no-return` 밖 `work/no-return-art-bak/v253_bak/`에 보관.
- 신규 아트 생성 도구 `tools/gen_v253_art.py` · `tools/gen_atk12_v253.py`(NEW5 · HW9) · `tools/measure_hand_anchor_v253.py`(`tools/anchors_sel_v253.json`) · `tools/measure_hw_v253.py`.

### 7. 검증 · 배포
- `qa.py` 신규 **AG 섹션 59체크**: AG1 카탈로그/에셋/메타/손 좌표 · AG2 신규 무기 4종 실동작(차크람 spin 0.3초·왕복 2타·출혈 · 뼈톱 곡선 궤적 · 유성추 넓은 원호·넉백·기절/기절 정지/보스 면제 · 사슬낫 2단 168px) · AG3 신규 5직업 Q 실동작(분열 5·바운스 2·회수 · 횃불 +20/공포 −12 · 끌어당김+기절 · 뼈가시 덫+해골 3 자폭 · 오망진 X자+강출혈) · AG4 파티 원격 Q 5·공격 4 + 원격 boom 궤적 재생(피해 0) · AG5 보물방→중간보스 문 회귀(일반·doorCount=4·일반 보물방·마지막 방·2층·afterClear 좌표 일치) · AG6 22직업 로비 6뷰포트(이름 한 줄·겹침 0·버튼 2개 화면 안·"22 CLASSES" 배지) · AG7 폰 가로 스크롤→마지막 카드 탭 선택.
- `tools/qa_split.py` 전체 **15파트 1396체크 PASS** (`p1` 380 · `p2` 338 · `p3r` 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29 · `pz` 23 · `paa` 14 · `pab` 47 · `pac` 57 · `pad` 53 · `pae` 12 · `paf` 56 · **`pag` 59**), 콘솔/페이지 에러 0. 기존 QA 카운트류를 22직업·31무기(근 11/중 12/원 8 · atk12 74장 · 22×7=154조합 · 아이콘 124)에 맞춰 갱신.
- 스크린샷 `shots/_qa_v253_*`: `new5_classes_montage`(직업별 대기·공격·Q) · `new4_weapons_montage`(무기별 공격·투사체) · 직업별 `_qa_v253_<cls>_<idle|attack|Q>.png` · `lobby_1200x800·1024x600·844x390(+scrolled·selected)`.
- `GAME.ver = '2.5.3'`, `sw.js` `no-return-v2.5.3`, `python3 build.py` → 미니앱(`5d15d564-31d3-4135-8bcc-8e2a7d1a0a82`, 저장값 `no-return-save-v1` 보존)·GitHub `rule0504/no-return` `main` 배포(index.html **19.28MB** — 20MB 한도 이내).

## v2.5.2 디벗(3:2) 화면 잘림 · 파티 공유 무기 드롭/원격 전투 이펙트 · 교체 드롭 · 전투 중 상호작용 차단 · 빈사 무제한 · 무기 크기 · 쌍단검/전기톱 V2

사용자가 디벗(태블릿 3:2) 실플레이 중 제보한 수정 사항(`#23980` 등)과 확정된 추가 지시 4건(파티 빈사 무제한 · 전 27종 무기 크기 · 파티 원격 공격/스킬 이펙트 `#24041` · 쌍단검/전기톱 V2 밸런스)을 모두 반영.

1. **디벗(태블릿 3:2·4:3·16:10) 상·하단 화면 잘림 해결 (`#23980`)** — `src/style.css`·`src/ui.css`·`src/ui.js`
   - **원인**: 픽클 미니앱(Android 엣지투엣지 웹뷰)은 화면 전체에 앱을 그리면서 상단 상태바/오버레이(≈52px)와 하단 내비 스트립(≈24px)이 그 위를 덮는데, `#app`이 `inset:0`으로 화면 끝까지 배치되어 로비 헤더(`#lobbyHead`)와 인게임 상단 HUD(HP바·미니맵)·하단 무기 슬롯이 그 아래로 잘렸다. 또 3:2(1200×800)·1024×600에서 좌측 직업 카드 이름이 2줄로 깨져 가격 배지와 겹쳤고, 터치 태블릿에는 하단 슬롯 스트립이 보이지 않았다.
   - **안전 영역 실측 + 폴백**: `#safeProbe`로 `env(safe-area-inset-*)`을 실측(`readSafeInsets()`)하고, Android 웹뷰에서 env()가 0이어도 화면이 상태바·내비에 덮인 조건(`Android UA + |screen-inner|<70 + 전체화면 모드 아님`)이면 상단 52px·하단 24px(화면 전체 덮음 시)을 자동 적용. `#app`을 `left/right/top/bottom: var(--sal/sar/sat/sab)`로 안쪽 배치하고 논리 해상도 `App.W/H`도 안전 영역만큼 축소. 세로 회전(90°)도 안전 영역 안에 들어가도록 `translate(ins.r + vh, ins.t) rotate(90deg)`.
   - **레이아웃**: `compact` 기준을 `vh <= 640`으로 올려 소형 디벗(1024×600)이 검증된 컴팩트 레이아웃을 쓰고, 컴팩트 타일(56px)에서 가격 배지·직업명이 겹치지 않게 가격은 아래 정렬·이름은 맨 아래 한 줄 고정(`body.compact .classTile`). 일반 폭에서는 `fitClassTileNames()`가 카드 이름을 타일 폭에 맞춰 한 줄로 줄이고, `narrowHead`(vw<1280)에서는 헤더 라벨을 정리. 터치 태블릿(`touchMode && vw≥960 && vh≥560` → `body.touchWide`)에는 좌측 하단 조이스틱 위에 무기 슬롯 1·2 스트립(`#hudBL`)을 표시하고 중복 `#hudBtns`는 숨김.
   - 검수 뷰포트: 1200×800(3:2, 터치/비터치) · 1024×600(소형) · 1024×680 · 1180×820 · 1280×720 · 390×844 세로 회전 · 844×390 가로 — 로비 헤더·17직업 카드 이름·인게임 HUD(HP바·미니맵·슬롯 1·2·Q·구르기·조이스틱·공격 버튼) 전부 화면 안, 겹침 0. 상태바 52/내비 24px는 CDP `setSafeAreaInsetsOverride`로 실측 에뮬레이션, Android 엣지투엣지 폴백은 UA 에뮬레이션으로 검증.
2. **파티 동일 바닥 무기 드롭 동기화** — `src/party.js`·`src/game.js`·`src/ui.js`
   - 파티 런의 바닥 무기(저주받은 엘리트·상자·중간보스 드롭, 교체 드롭)는 **호스트가 결정**한다: 호스트가 `spawnFloorWeapon`으로 `dropId`(예: `host52-3`)를 붙여 `drop` 이벤트로 브로드캐스트 → 게스트는 같은 위치·`type`·등급·저주·`dropId`로 표시. 게스트의 `spawnFloorWeapon`은 로컬 랜덤을 만들지 않고 no-op.
   - 게스트가 연 상자(`chest`)·교체 드롭 요청(`dropreq`)은 호스트가 대신 생성해 브로드캐스트. 누군가 줍거나 교체하면 `pickup` 이벤트(게스트→호스트→전원 재중계 / 호스트→게스트 직접)로 모두의 화면에서 같은 `dropId`가 제거된다.
3. **무기 교체 시 기존 무기 바닥 드롭(솔로·파티 공통)** — `src/ui.js` `openWeaponModal`·`src/game.js` `dropWeaponAtFeet`·`src/party.js`
   - SWAP 시 기존 슬롯 무기를 등급·저주 그대로 `dropWeaponAtFeet`이 발밑 옆(±46px, `faceDir` 방향, 방 경계 클램프)에 드롭. 0.4초 줍기 유예(`lockT`)로 재줍기 무한 루프 방지. 파티에서는 솔로 호스트는 `drop`, 게스트는 `dropreq` → 호스트가 같은 무기를 `dropId`로 전원에게 드롭 → 다른 파티원이 주워 쓸 수 있다.
4. **전투 중에는 무기·상자·비전투 오브젝트 상호작용 차단(계속 공격)** — `src/game.js` `inCombatNow()`·`nearestInteractTarget()`
   - 전투 방이 클리어되지 않아 적이 살아 있는 동안(`inCombatNow`)에는 바닥 무기·상자·유해·기둥·이벤트 등과의 상호작용 프롬프트/버튼 전환을 막는다 → 터치 공격 버튼이 `[상호작용]`으로 바뀌지 않고 `[공격]`을 유지해 바닥 무기 위를 지나가도 계속 공격이 나간다. **전투 중 허용되는 유일한 상호작용은 아군 빈사 부활(`revive`)**. 제단·고해소·보물방처럼 적이 없는 비전투 방은 클리어 전이어도 정상 상호작용. 방 클리어 후에는 정상적으로 무기 비교·교체.
5. **파티 빈사(전투불능) 무제한 대기** — `src/party.js`·`src/ui.js`
   - 15초 만료 사망/파티 이탈을 제거(`PARTY_CFG.downSec` 삭제, `downT`는 항상 0). 쓰러진 파티원은 방이 끝날 때까지 계속 빈사로 대기 → 아군 E(1.1초 채널) 부활, 또는 살아남은 아군이 방을 클리어하고 다음 방으로 넘어가면 HP 30%로 자동 소생. 전원이 동시에 빈사면 기존과 동일하게 즉시 전멸. HUD 카드 `☠ 빈사 — 부활 대기`, 파티 모달·게임 가이드 ⑩ 문구 갱신.
6. **전 27종 무기 인게임 크기(SD 체형 비례) 보정** — `src/data.js` `HAND_WEAPON_SPRITE`
   - 사용자 제보("무기들 중 일부가 너무 커서 캐릭터랑 맞지 않는게 있어 카드 같이 말이야")에 따라 27종 전부를 점검하고, 캐릭터(높이 96px) 대비 크게 그려지던 **14종을 축소**: 타로 카드(표시 길이 77.5→28.6px) · 혈빛 마도서(46.6→33.7) · 비명의 나팔포(72.6→64.0) · 심연 석궁(68.0→54.4) · 가시 권갑(44.6→36.1) · 태엽 개틀링(80.4→80.5) · 광대 대낫창(90.3→90.3) · 패링 카타나(93.9→93.9) · 화염방사기 · 도살도 · 레이피어 · 리볼버 · 머스킷 · 기생 혈포대 — `s` 배율을 올려 축소하고, 파츠 내부 정합 실측값은 `align`으로 보존해 기존 파지 정합 QA 유효. 27종 인게임 몽타주 `shots/_qa_v252_all27_scale.png`로 육안 검수.
7. **파티 원격 공격 모션·투사체·Q 스킬 이펙트 (`#24041`)** — `src/party.js`·`src/game.js`
   - `st`에 현재 든 무기 `type·등급·저주`를 실어 `drawPartyMember`가 원격 파티원도 로컬과 같은 24프레임/계열 변형 공격 시트·손 앵커·`hw_` 일체형 파츠 무기를 들고 그리게 함.
   - 공격 시 `atk` 이벤트(`[wType, rarity, curse, aim, swingDir, crit]`) → 수신 측 `partyRemoteAttack`: 원격 파티원의 **공격 몸통 시트·무기 휘두름 모션 + 검기 궤적(`slash·remote`) + 시각 전용 투사체(`noHit·remote`, 총구 화염·탄환)** 재생. 원거리 무기는 무기별 총구 위치·탄 형태(샷건 6산탄·마도서 3갈래·타로·나팔포 확산 고리 등)를 그대로 재현.
   - Q 스킬 발동 시 `skl` 이벤트(`[cls, aim, x, y]`) → 수신 측 `partyRemoteSkillFx`: 전 17직업의 고유 Q 시각 이펙트(집행관 단두대·화약공 지뢰·고행자 가시 고리·역병의사 플라스크·심연 촉수 룬·도굴꾼 연막·망령총수 6연발·이단심문관 성화 기둥·철가면 돌진 참격·점술사 타로·사냥개 소환진·파산자 코인·태엽 고문관 폭발·광대 대낫 원무 등) 재생.
   - **중복 피해 없음**: 원격 이펙트는 시각 전용(투사체 `noHit` → `updateProjectiles`가 충돌 판정 건너뜀, 스킬은 `fx`만 push). 실제 피해는 기존처럼 쏜 측 판정 + `dmg` 중계로만 처리 — QA에서 게스트가 받은 적 피해가 호스트 1회 판정과 같은 것을 실측.
8. **쌍단검·태엽 전기톱 V2 밸런스 개편** — `src/data.js`·`src/game.js`
   - **쌍단검**: `cd 0.30→0.24` · `dmg 16→17` · `range 70→84` · 치명타 보정 `critBonus: +0.20`(`doAttack`이 `critChance() + W.critBonus`로 판정) · 출혈 `[2.5, 2.2]` · 공격 시 전진 스텝 15px(전방 적 몸통·벽 경계를 뚫지 않고 정지) · 설명 문구 갱신.
   - **태엽 전기톱**: `range 86→118(+37%)` · `arc 0.95→1.15` · `dmg 8→9` · 출혈 `[3.0, 2.4]`. 검기 궤적(range 118)과 절삭 불티(0.72·0.94×range)가 연장된 톱날 끝까지 뻗도록 맞춤.
   - `qa.py` 기존 밸런스 테스트(S3c/d/g/h/i·AC3a·P3c·Y6a/b)를 새 수치·전진 스텝에 맞춰 갱신(충돌 없이 PASS).
9. **검증 · 배포**
   - `tools/qa_split.py` 전체 **14파트 1337체크 PASS** (`p1` 380 · `p2` 338 · `p3r` 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29 · `pz` 23 · `paa` 14 · `pab` 47 · `pac` 57 · `pad` 53 · `pae` 12 · **`paf` 56**), 콘솔/페이지 에러 0.
   - `qa.py` 신규 **AF 섹션 56체크**: AF1 디벗 3:2/4:3/16:10/1024×600/1280×720 로비·인게임 경계(헤더·카드 이름 한 줄·HUD·슬롯·터치 버튼·겹침 0) + AF1d/g 안전 영역 CDP 실측(52/24px) 및 Android 엣지투엣지 폴백 · AF2 파티 공유 무기 드롭(호스트 드롭·호스트/게스트 상자·게스트/호스트 교체 pickup/dropreq·중간보스 드롭 동일 dropId) · AF3 솔로 교체 드롭+0.4초 유예+재줍기 · AF4 전투 중 상호작용 차단·공격 버튼 유지(계속 공격)·클리어 후 정상 교체 · AF5 빈사 무제한 대기·전투 중 부활만 허용·다음 방 HP 30% 자동 소생·전원 빈사 전멸·모달/가이드 ⑩ 문구 · AF6 전 27종 무기 크기 실측+몽타주 · AF7 쌍단검/전기톱 V2 수치·치명 보너스 실동작·출혈·전진 스텝·연장 리치 이펙트/판정. `pad` AD 섹션에 AD2j2(빈사 무제한)·AD2m2~m6(원격 무기 동기화·atk 검기·리볼버 탄환·Q 스킬 이펙트·중복 피해 0) 추가.
   - 스크린샷 `shots/_qa_v252_*`: `lobby/game_1200x800(±touch)·1024x600(±touch)·1024x680·1180x820` · `safearea_lobby/game_1200x800` · `party_drop_sync` · `party_fx(_atk/_gun)` · `party_downed_wait` · `combat_interact_block` · `all27_scale` — 전부 육안 검수.
   - `GAME.ver = '2.5.2'`, `sw.js` `no-return-v2.5.2`, `python3 build.py` → 미니앱(`5d15d564-31d3-4135-8bcc-8e2a7d1a0a82`, 저장값 `no-return-save-v1` 보존)·GitHub `rule0504/no-return` `main` 배포(파일 크기: index.html 19.80MB — 미니앱 페이지 한도 20MB 이내).

## v2.5.1 대검 각도 반전 수정 · 전 17직업 무기 계열별 몸통 공격 시트 · 신규 5직업/9무기 고퀄 재제작

`handoffs/🎨-돌이킬-수-없는-길-v2-5-1-전17직업-모션-칼날각도-고퀄화/plan.md` 의 v2.5.1 아트·모션 일괄 개편을 반영.

1. **대검·근접무기 '손잡이(폼멜) 먼저' 각도 반전 버그 수정 (`#23846`)** — `src/game.js` `drawPlayerWeapon`
   - **원인**: 공격 중 수직 휘두름 궤적(heavy·twin·lash·throw)이 `ap.dir`을 곱하고 있었는데, 이는 수평 슬래시 이펙트용으로 매 타격마다 ±1로 **번갈아 뒤집히는 `swingDir`** 값이었다 → 2번째 휘두름마다(그리고 좌향에서) 궤적이 상하 반전되어 손(피벗)이 앞으로 나가는 동안 칼끝이 몸 뒤로 꺾이고 폼멜이 먼저 앞으로 나가는 자세가 됐다. gun·thrust·cast 는 좌우 반전이 없어 좌향에서 같은 문제가 있었다.
   - **수정**: 수직 궤적의 좌우 대칭 기준을 **조준선의 좌우** `adir = cos(atkAnim.aim) >= 0 ? 1 : -1` 로 고정.
     - 우향(aim≈0): `ang = aim + arm` — windup 은 칼끝을 위로 젖혀 들고(arm<0) → impact 는 전방 아래로 내려찍기(arm>0, 호 폭 110°).
     - 좌향(aim≈π): `ang = aim − arm` — 우향 궤적의 정확한 좌우 거울상. `gun` 은 반동이 양쪽 모두 총구를 위로 튀기고, `thrust`·`cast` 도 좌향에서 대칭. 쌍단검 보조 손(`oa`)도 같은 `adir` 적용.
     - 대기 자세(어깨걸침 tilt −2.12~−2.44rad)는 그대로 — windup(−1.34rad)으로 이어져 자연스럽게 어깨에서 들어 올려 내려찍는다.
2. **전 17직업 무기 계열별 몸통 공격 시트 `atk12_<cls>_<fam>` 56장** (`tools/gen_v251_sheets.py` → `tools/gen_atk12_v251.py`)
   - 기존에는 `exec`만 계열 변형 시트(`atk12_exec_*`)를 썼고 나머지 16직업은 기본 공격 1벌뿐이라 다른 무기를 들어도 몸통 포즈가 같았다. 이제 **모든 직업이 현재 든 무기 계열에 맞는 12프레임 몸통 공격 시트**를 쓴다.
   - **신규 52장**(`heavy` 휘둘러 내려찍기 · `thrust` 장창 찌르기 · `gun` 조준 사격·반동 · `cast` 시전·방출)을 `images --edit`(로비 초상 `base_<cls>.png` 초록 크로마키 기반, 빈손 마임)로 생성 → 초록 키잉·연결요소 분리·발 기준선 정렬·`sheet24_<cls>.json` 과 같은 `scale` 로 6×2 WebP(q80, 장당 49~76KB = 총 3.4MB) 내장 (`art_src/v24/atk12_<cls>_<fam>.webp`).
   - **자기 계열은 기존 고유 모션 유지**: `CLASS_FAMILY[cls]` 와 같은 계열(집행관 heavy · 화약공/망령총수/태고문관/악사/숙주 gun · 고행자/광대 lash · 역병의사 throw · 심연술사/점술사/거울 마녀 cast · 도굴꾼 twin · 이단심문관/사냥개 thrust · 철가면/파산자 heavy)은 `sheet24_<cls>` 공격 줄(rows 2-3)을 쓴다. 나머지 계열은 `ATK_FAM_VARIANT` 로 매핑: **twin→thrust · lash→heavy · throw→cast** (집행관 twin 은 전용 `atk12_exec_twin` 우선, `exec` 의 throw 도 `atk12_exec_cast` 사용).
   - **손 좌표**: `HAND_ANCHOR_FAM` 을 `HAND_ANCHOR_FAM[cls][fam]`(중첩)으로 확장해 56시트 × 12프레임 전부 실측(`tools/measure_hand_anchor_v251.py` — 계열·프레임 구간별 후보 A/F/L/M/H/B 선택 + 육안 보정 20시트). `playerFrameSheet`·`playerHandAnchor` 에 `atk12VariantFam(cls, fam)` · `atk12VariantSheet(cls, fam)` 추가 — 시트·손 좌표가 없으면 자동으로 `sheet24` 공격 줄 폴백.
3. **v2.4.0 신규 5직업 24프레임 시트 & 신규 9무기 `hw_` 파츠 AI 고퀄 교체**
   - **신규 5직업**(`tormentor`·`violinist`·`mirror_witch`·`leech_host`·`jester`): 크레딧 소진으로 절차 퍼펫 합성했던 `sheet24_<cls>` 를 로비 초상 `--edit` 기반 **AI 고퀄 시트**(걷기 12 + 자기 계열 공격 12, 6×4 WebP, 셀 118~142×154~159px)로 교체. `HAND_ANCHOR` 걷기·공격 24프레임 재실측 + 육안 보정.
   - **신규 9무기**(`chainsaw`·`horn_cannon`·`kaleidoscope`·`leech_hive`·`jester_scythe`·`gauntlet`·`brazier_flail`·`parry_katana`·`gatling`): 기존 손 잘라 붙인 합성 파츠를 `images --edit`(순수 무기 `w_` 베이스) **고퀄 먹선·셀음영 한 손 파츠**(긴 변 320px)로 교체. `tools/measure_hw_v251.py` 로 `w_` 정합 `s`·`off` 를 템플릿 매칭 실측하고 `grip` = 실제 **손바닥 중심**(가려진 손 위치와 일치). `kaleidoscope`·`horn_cannon` 은 길게 흘러내린 소매 커프스를 `tools/trim_hw_v251.py` 로 정리. `HAND_WEAPON_SPRITE` 9종 갱신 · 한 손 파지·우향/좌향 방향 정합 유지.
4. **검증·배포**
   - `tools/qa_split.py` 전체 **13파트 1275체크 PASS** (`p1` 380 · `p2` 338 · `p3r` 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29 · `pz` 23 · `paa` 14 · `pab` 47 · `pac` 57 · `pad` 47 · **`pae` 12**), 콘솔/페이지 에러 0. `qa.py` 신규 **AE 섹션 12체크**: AE1a/b/c 각도 반전 수정(7계열 × 스윙 패리티 ±1 × 우향·좌향 거울상·대검 방향 규칙) · AE2/2b 변형 시트 56장 로드·구성 · AE3/3b/3c 17직업×7계열 119조합 변형 선택·매핑·손 좌표 · AE4 신규 5직업 AI 시트 · AE5 신규 9무기 hw_ 정합·한 손 · AE6 스크린샷 · AE7 에러 0. 기존 체크 갱신: AB4i(각도식 adir) · Y1f/Y4b/Y6b(HAND_ANCHOR_FAM 중첩·exec throw→cast) · W3(신규 5직업 재실측 손 좌표 범위) · AA1/AA1a/AA1b(손 픽셀 = 피벗 반경 48px — AI 재작화 외곽 지터 제외 · 권갑 예외) · 버전 문자열(v2.5.1·sw 캐시).
   - 신규 스크린샷 `shots/_qa_v251_*`: 대검 우향/좌향 windup·impact × 스윙 패리티 8장 + 몽타주 `_qa_v251_sword_arc.png` · 직업별 계열 변형 6장 + `_qa_v251_variants.png` · 신규 5직업 5장 + `_qa_v251_new5.png` · 신규 9무기 우향 idle/좌향 공격 18장 + `_qa_v251_new9_hw.png` — 전부 육안 검수.
   - `GAME.ver = '2.5.1'`, `sw.js` `no-return-v2.5.1`, `python3 build.py` → 미니앱(`5d15d564-31d3-4135-8bcc-8e2a7d1a0a82`, 저장값 `no-return-save-v1` 보존)·GitHub `rule0504/no-return` `main` 배포(파일 크기: index.html 19.77MB — 미니앱 페이지 한도 20MB 이내).

## v2.5.0 2~4인 실시간 파티 플레이 · 전 층 대형 방(1.8x/2.4x) · 인원별 몹 HP 배율 · 랭킹 모드 분리

사용자와 확정한 v2.5.0(`handoffs/👥-돌이킬-수-없는-길-v2-5-0-2-4인-파티-대형방-랭킹분리/plan.md`, 참고 시안 `work/murim-shots/no_return_party_coop_preview.png` · `no_return_party_room_scale_preview.png`)을 반영. **솔로 플레이는 기존 그대로(100%)**, 새 흐름은 전부 파티 전용.

1. **로비 [👥 파티 플레이] → 파티 모달 · 대기실** (`src/shell.html` `#btnParty`, `src/party.js` `openPartyModal`·`openPartyLobbyModal`·`refreshPartyLobbyUI`, `src/ui.css` 파티 UI)
   - **[방 만들기]**: 4~6자리(4자리) 초대 코드 생성 → 파티 대기실(초대 코드 큰 표시 · 참가자 카드: 초상화·이름·직업·방장 ♛·준비 상태 · 빈 자리 안내 · 최대 4인).
   - **[코드로 참가]**: 4~6자리 숫자 입력 → 같은 실시간 채널 입장 → 호스트 대기실에 즉시 반영(입장/준비/퇴장 토스트).
   - 파티원은 **[준비 완료]**, 방장은 모두 준비되면 **[출격 (n인)]** 활성화 → 방장이 출격을 확정하면 전원 동시 출정.
2. **실시간 통신 — Supabase Realtime 순수 WebSocket (Phoenix 채널, `src/party.js` `PartyRT`)** — SDK 0, 마나 던전 실시간 마을과 같은 프로젝트·같은 publishable 키 (`realtime:no-return-party-<코드>` 토픽).
   - **트래픽 최소화**: 위치 `pos` **12Hz 이하 스로틀**(변한 값만 · 정지 시 1초 하트비트 · `[x,y,aim,moving,down]` 배열) · 상태 `st` 2Hz · 몹 스냅샷 `es` 8Hz(호스트→게스트, `[uid,type,x,y,hp,maxHp,flags,r,atk,name]` 압축 배열 + 적 위험 장판/텔레그래프) · **이벤트성 브로드캐스트**: `hello`/`lobby`/`ready`/`start`/`room`/`clear`/`kill`/`shot`(적 탄 발사)/`dmg`(게스트→호스트 타격 피해)/`hit`(호스트→원격 피격)/`rev`(부활)/`wipe`(전멸)/`bye`. QA AD2g 실측: 1.2초 연속 이동에 `pos` 14회 · `es` 11회 · 총 28메시지.
3. **협동 전투 동기화 — 호스트(Host) 권위** (`src/game.js` `enterRoom`·`afterClear`·`updateEnemies`·`damageEnemy`·`killEnemy`·`shootEnemy` 훅)
   - 호스트가 몹 스폰·AI·방 시드·**문 선택 확정**·보스/보상·층 이동을 주도. 게스트의 `confirmDoor`/`nextFloor`는 차단(문·계단 상호작용 시 “방장이 …” 안내).
   - 각 클라이언트는 자기 이동·공격·스킬을 즉시 로컬 반영, 원격 파티원은 `pos` 보간(`lerp`, 14/s)으로 부드럽게 렌더 (`drawPartyMember` — 걷기 24프레임 시트 · 이름 · HP 바 · 빈사 실루엣/카운트다운 · 어둠 오라).
   - 게스트 타격은 로컬 몹(스냅샷 사본)에 즉시 피해 → 90ms 마다 `dmg` 합산 전송 → 호스트가 권위 HP에 반영·처치 → `kill` 이벤트로 게스트도 보상/연출. 적 탄은 `shot` 이벤트로 게스트에도 생성(게스트가 피격·패링 가능), 호스트의 일반·엘리트 몹은 **가장 가까운 파티원(원격 포함)** 을 추격한다(원격 피격은 `hit` 이벤트 → 게스트 `hurtPlayer`). 보스/중간보스 패턴의 위험 장판·텔레그래프도 스냅샷으로 게스트에 표시.
   - **파티 HUD** (`#partyHud`): 방 코드 · 인원 수 · 파티원 카드(초상화·이름·직업·HP 바·생존/위험/빈사 카운트다운, 내 카드 강조).
4. **빈사(다운) · 부활 · 전멸** (`partyDownPlayer`·`partyDownTick`·`partyStartRevive`·`partyReviveSelf`·`partyCheckWipe`·`partyWipe`)
   - HP 0 → 사망 대신 **빈사 15초**: 이동·공격·구르기·스킬 불가(빈사 중 추가 피해 없음). 아군이 가까이(≈96px) 다가가 **E 상호작용**(HOLD 1.1초 채널) → 상대 클라이언트에 `rev` → **HP 30%** 로 부활(+1.6초 무적).
   - **다음 방 진입 시** 빈사 아군 자동 소생(HP 30%). 15초 안에 아무도 부활시키지 못하면 그 파티원은 사망 정산. **파티원 전원 빈사 → 전멸(게임 오버, 양쪽 사망 모달)**.
   - 낙오 대비: 파티원 이탈(`bye`/presence)·혼자 남아도 진행 가능, 재접속은 방 코드 재입장(로비).
5. **전 층(1~8층) 인원별 대형 방 + 카메라 추적** (`src/art.js` `ROOM` getter·`paintRoomBg` 기준 960×600 굽기·`drawDoor`/`drawWallTorches`/`drawBackGate` 배율 래퍼, `src/game.js` `RX()`·`partyRoomScale`·`roomScaleCache`)
   - **솔로 1.0x(960×600 그대로)** · **2~3인 1.8x(1728×1080)** · **4인 2.4x(2304×1440)**. `ROOM.W/H/F`·3/4갈래 문·횃불·기둥·시작/중앙/스폰/함정/오브젝트/보스 계단 좌표가 전부 배율에 비례하고, 배경 캔버스도 `1200×800×배율` 해상도로 다시 구워 선명도를 유지한다.
   - 모든 방 타입(일반 전투·보물·캠프·고해소·제단·균열·보스·중간보스)에 전 층 적용. 1.8x/2.4x 에서 **카메라가 내 캐릭터를 부드럽게 추적**(지수 보간 9/s)하고 방 경계에서 클램프된다. 횃불 어둠 오버레이의 벽 등불·문·내 시야·**파티원 시야**도 배율 좌표로 정상 렌더.
6. **인원별 몹·엘리트·중간보스·보스 HP 스케일링** (`PARTY_HP_SCALE`, `spawnEnemy`)
   - **솔로 1.0x / 2인 1.8x / 3인 2.5x / 4인 3.2x** — 1~8층 일반 몹·엘리트·중간보스·보스 모두 `maxHp`/`hp`에 배율 적용(저주받은 엘리트·균열 엘리트 등 2차 배율도 그 위에 곱). 보스 2페이즈 각성(`hp <= maxHp*0.30`)·분노(50%)도 스케일된 `maxHp` 기준으로 정상 동작.
7. **랭킹 모드 분리 — 솔로 / 2인 / 3인 / 4인** (`src/cloud.js` `rankPartyOf`·`rankDedupe`·`rankEntryOf`·`recordRunResult`·`sbRankPush`, `src/game.js` `save.rankings`·`defaultSave`, `src/ui.js` `openRankingsModal` 탭 `.rankTab`)
   - 로컬 랭킹(`no-return-rankings-v1` + `save.rankings` 미러)과 Supabase `no_return_rankings` 모두 **`party_size`(1~4)** 기록. 모달에 **[솔로][2인][3인][4인] 4개 탭** — 모드별 최고 기록 1건만 표시·서로 섞이지 않음(기존 `party_size` 없는 옛 행은 솔로=1로 간주).
   - **Supabase 하위 호환**: `party_size` 포함 INSERT/PATCH 가 400/42703(컬럼 없음)으로 실패하면 기존 컬럼 포맷으로 자동 폴백(칼럼 없음이 “표 없음”으로 오판되지 않게 `sbIsNoRankTable` 보정) → 랭킹 업로드가 깨지지 않는다.

### Supabase SQL (권장 — 컬럼이 아직 없을 때 한 번 실행)
```sql
ALTER TABLE public.no_return_rankings ADD COLUMN IF NOT EXISTS party_size int DEFAULT 1;
```
(컬럼이 없어도 위 폴백으로 업로드는 계속된다. Realtime 채널은 공개 broadcast/presence 채널이며 표·스키마 변경이 필요 없다.)

### v2.5.0 검증·배포
- `qa.py` 신규 **AD 섹션 47체크**: 파티 모달/대기실/초대 코드 · Playwright `expose_function` 브리지 + 인메모리 목 WebSocket(`window.__NR_PARTY_WS`)으로 **호스트↔게스트 2페이지 실시간 동기화**(입장→준비→출격→스냅샷·위치/피해/처치/클리어 문/방 전환 시드/빈사·부활·전멸) · 통신 12Hz 스로틀 실측 · 1.0x/1.8x/2.4x 방 크기·좌표·배경 해상도 · 8층×8방 타입 카메라 추적/클램프 · HP 배율 1.0/1.8/2.5/3.2 · 보스 2페이즈 30% 각성 · 랭킹 4탭 분리 · Supabase 42703 폴백 · 솔로 유지 · 콘솔 에러 0.
- `tools/qa_split.py` 전체 **12파트 1263체크 PASS** (`p1` 380 · `p2` 338 · `p3r` 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29 · `pz` 23 · `paa` 14 · `pab` 47 · `pac` 57 · `pad` 47). 기존 체크 갱신: 버전 문자열(v2.5.0·sw 캐시) · S12e(래퍼 `drawWallTorchesInner` 기준·왼쪽 방향 측정) · V1a/X1a/X1b/Y1a/Z1a/AA1a/AB1a/`ver13` 버전 2.5.0.
- 신규 스크린샷 `shots/_qa_v250_*.png`: `party_modal` · `party_lobby_host` · `party_lobby_ready` · `party_2p_battle` · `party_2p_guest_view` · `party_down_revive` · `party_wipe` · `party_4p_battle` · `rank_tab1..4` · `solo_room`.
- `GAME.ver = '2.5.0'`, `sw.js` `no-return-v2.5.0`, 게임 가이드 ⑩ v2.5.0 파티 항목 갱신, `python3 build.py` → 미니앱(`5d15d564-31d3-4135-8bcc-8e2a7d1a0a82`, 저장값 `no-return-save-v1` 보존)·GitHub `rule0504/no-return` `main` 배포.

## v2.4.0 신규 5직업 · 신규 무기 9종 · 유물 6종 · 시너지 11종 · 축복 3슬롯 3중첩 · 4갈래 문 · 3슬롯 스왑 · 모바일 조이스틱 확대

사용자가 확정한 v2.4.0 대확장(`handoffs/🎭-돌이킬-수-없는-길-v2-4-0-신규-5직업-이색무기5-유물6-시너지/plan.md`)과 추가 지시(해골 지팡이 손 방향 수정 · 신규 무기 5→9종 확장)를 반영. 최종 카탈로그 **17직업 · 27무기 · 37유물 · 21시너지 · 12축복**.

1. **신규 5직업 + 24프레임 시트 + 고유 스킬(Q)** (`art_src/{tormentor,violinist,mirror_witch,leech_host,jester}.webp`, `sheet24_<cls>`, `HAND_ANCHOR` 실측, `src/data.js`, `src/game.js` `useSkill`)
   - ⚙️ **태엽 고문관(`tormentor` · `chainsaw`) Q 「과열 태엽 폭발」**: 주변 360° 적 밀쳐내기 + 2.5초 둔화 + 5초 공속 +35% 버프.
   - 🎻 **저주받은 악사(`violinist` · `horn_cannon`) Q 「광기의 진혼곡」**: 광역 음파로 2초 혼란·둔화 + 공포·광기 중 높은 게이지 12% 진정.
   - 🪞 **깨진 거울 마녀(`mirror_witch` · `kaleidoscope`) Q 「거울 프리즘 방벽」**: 3.5초 회전 거울 파편 방벽 — 적 탄막 반사(보스형 `parryable:false` 포함) + 스친 적 파편 피해.
   - 🪱 **거머리 숙주(`leech_host` · `leech_hive`) Q 「피거머리 대발생」**: 4초 피거머리 떼 출혈 장판 · 틱당 회복 2 · 1회 최대 총 회복 `min(12, 최대 HP 8%)` 엄격 제한.
   - 🃏 **미친 광대(`jester` · `jester_scythe`) Q 「광기의 대낫 원무」**: 제자리 전방 240° 핏빛 초승달 베기 + 출혈 + 적중 수만큼 3초 치명/공속 보너스(적중당 치명 +8%·공속 +6%) + 광기 +4. 얼굴은 해골 가면이 아닌 인간 광대(충혈된 풀린 눈·비틀린 웃음).
2. **신규 공용 무기 9종 — `w_`·`hw_`(한 손만)·4등급 아이콘·도감·이펙트·메커니즘** (총 27종, 7계열 매핑)
   - `chainsaw` 태엽 전기톱(근접 · 0.16s 연속 다단 + 출혈 2.5/2.2s) · `horn_cannon` 비명의 나팔포(원거리 · 확장 관통 음파 고리 · 탄창 4) · `kaleidoscope` 굴절 만화경(중거리 · 적중 시 2~3마리 빛줄기 연쇄) · `leech_hive` 기생 혈포대(중거리 · 부착 출혈 + 흡혈 엄격 상한 — 내부 쿨 1.0s · 8초 창 최대 4HP) · `jester_scythe` 광대의 곡예 대낫창(근접 · arc 5.0 넓은 광역 + 출혈) · `gauntlet` 피 묻은 가시 권갑(쌍수 · 3타째 강타 ×2.4 · 넉백) · `brazier_flail` 사슬 고문 화로(연소 + 2초 불티 장판) · `parry_katana` 패링 카타나(단발 발도참 · 납도 쿨 1.45s · 탄막 무제한 패링) · `gatling` 태엽 개틀링(0.07s 초고속 연사 · 탄창 60 · 재장전 3.2s · 연사 중 이동 -22%). 전 27종 `len` 서로 상이. `hw_bone_staff`는 오른손 방향으로 재합성(원본은 `art_src/v240_raw/` 백업) · `hw_gauntlet`은 소매 커프스 포함.
3. **신규 유물 6종** (총 37종, 블라인드 도감)
   - 🧭 `torn_map` 찢어진 지도 조각 — 방 선택지 3→4갈래(모달 4갈래 · 인월드 문 4개 `[150,370,590,810]` · 미니맵 4노드 · 클리어 후 인런 획득 시 즉시 확장) · 🎒 `pack` 도굴꾼의 등짐 — 무기 슬롯 2→3칸(PC 1/2/3 · Tab · 모바일 하단 3슬롯 스트립 · 무기 비교 모달 4카드+SWAP3) · 🎲 `rigged_dice` 속임수 주사위 — 보스의 축복·기묘 이벤트 층당 1회 리롤.
   - 🩸 `clotted_vial` 굳은 피의 병(출혈 +35%) · 🔩 `clock_spring` 녹슨 태엽 스프링(Q 쿨 -15%) · 🔥 `brimstone_ember` 유황 불씨(화염·연소 +40% · +1초).
4. **신규 유물 시너지 11종** (총 21종, `save.synergies` 영구 도감 기록)
   - `blood_crusade` · `crimson_banquet` · `grim_collector` · `cursed_reflector` · `brimstone_hell` · `blood_coagulate` · `moth_flame` · `spring_charge` · `blood_pressure` · `clockwork_rush` · `blood_discount` — 유물·무기·저주 조건(`relics`/`weapons`/`curseWeapon`/`minWeapons`)과 효과 수치 전부 QA AC8에서 실측.
5. **보스의 축복 3슬롯 · 교체 불가 · 최대 Lv.3 중첩** (`BLESS_MAX=3`, `BLESS_MAX_STACK=3`, `blessLv`·`blessMul`·`applyBlessing`·`rollBlessingChoices`·`offerBossBlessing`, UI `openBlessingModal`·`openBuildModal`)
   - 최대 3종류 · 4번째 새 축복은 차단(슬롯 유지) · 같은 축복 재선택 시 Lv.1→2→3 배율 상승 · 3슬롯 가득 후 후보는 보유 축복(Lv.3 미만)에서만 · 모두 Lv.3이면 코인 +60 · GEM +1 · 최대 HP 15% 회복 대체 보상. 축복 모달 `보유 중인 축복 (n/3)`·`Lv.X → Lv.Y` 배지·리롤 버튼, `[내 빌드]` `Lv.X/3` 배지. 게임 가이드도 v2.4.0 규칙으로 갱신.
6. **모바일 조이스틱 확대** — 베이스 156px·스틱 68px(컴팩트 134/60), `#joy::before`(inset -14px) 터치 히트 반경 확대, `pack` 획득 시 하단 중앙 3슬롯 스트립과 터치 버튼/HUD 겹침 0.
7. **검증·배포**: `qa.py` 신규 **AC 섹션 57체크** 추가(카탈로그 17/27/37/21/12 · 신규 5직업 Q 실측 · 무기 9종 메커니즘·밸런스 · 유물 6종 · 4갈래 문 UI/인월드/미니맵 · 3슬롯 스왑/모달 · 축복 3슬롯/교체불가/3중첩/필터/대체보상/모달/빌드창/리롤 · 시너지 11종 실측 · 모바일 조이스틱/3슬롯 겹침 0 · 스크린샷 40여 장 · 콘솔 에러 0). 기존 QA 카운트·규칙 갱신(`p1` E16a 축복 3종 검증 등). **전체 1216체크 PASS** (`p1` 380 · `p2` 338 · `p3r` 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29 · `pz` 23 · `paa` 14 · `pab` 47 · `pac` 57). `GAME.ver = '2.4.0'`, `sw.js` 캐시 `no-return-v2.4.0`, 미니앱(`5d15d564-31d3-4135-8bcc-8e2a7d1a0a82`, 저장값 `no-return-save-v1` 보존)·GitHub `main` 배포. `_qa_v240_*.png` 실제 인게임 스크린샷으로 신규 5직업 Q·무기 9종·4갈래 문·3슬롯 UI/모달·축복 3슬롯/중첩 모달·내 빌드·모바일 조이스틱·우향/좌향 손 방향 시트 육안 검수 완료.

## v2.3.4 한 손 파지 통일 · 무기별 공격 자세 · 베테랑 묵직 모션 · 1·2층 상향 · 보스 2페이즈 각성

사용자가 v2.3.3(`c9d3597`)을 직접 플레이해 보내온 스크린샷(사냥꾼+해골 지팡이에서 두 번째 손이 허공에 둥둥 뜨는 문제)과 추가 피드백(`#23018`·`#23035`·`#23049`·`#23069`·`cht_01macmte5gghnqs8kcfk0ah3bd:1`·`#23123`·`#23175`·확정 시안 `work/murim-shots/no_return_boss_p2_preview.png`)을 반영.

1. **양손 무기 11종 '두 번째 손' 완전 제거 — 한 손 파지 통일 + 크기 비율 보정 (`tools/clean_hw_v234.py`, `art_src/v232/hw_<type>.webp`, `HAND_WEAPON_SPRITE`, `WEAPON_POSE`, `WEAPON_SPRITE`, `src/assets.js` 재패킹)**
   - 대상: 대검·도끼·철퇴·도살도·할버드·작살·해골 지팡이·산탄총·머스킷·석궁·화염방사기(양손 11종). 각 파츠의 보조 손 자리에서 ① 순수 무기(`w_<type>`) 실루엣 밖으로 튀어나온 손 픽셀을 지우고 ② 무기 위를 덮은 손가락·장갑 픽셀을 같은 위치·배율로 정렬한 `w_`(자루·총열)로 복원(마스크 팽창·페더링) → **주 손 1개 + 무기**만 남는 일체형 파츠. 캔버스 크기·주 손 피벗 좌표계 유지, 원본은 `art_src/v232/v233_bak/`에 백업. 쌍단검은 기존대로 손 1개+단검 1자루 파츠를 양손에 각 1개 배치.
   - `WEAPON_POSE.twoHand` 전 무기 `false`(폴백 3레이어도 대검 등이 주 손 1개만 그린다) · `HAND_WEAPON_SPRITE`의 `off`/`s`를 손 제외 영역 정합 실측값으로 갱신.
   - **크기 비율 보정(2등신 SD 체형)**: `WEAPON_SPRITE.len = HAND_WEAPON_SPRITE.len` 18종 전부 재조정 — 대검 100→82 · 할버드 134→102 · 작살 118→90 · 해골 지팡이 112→86 · 머스킷 122→96 · 산탄총 82→64 · 석궁 80→68 · 도끼 96→80 · 도살도 86→72 · 철퇴 84→70 · 화염방사기 90→76 · 레이피어 104→84 · 채찍 98→88 · 마도서 64→56 · 타로 52→52 · 리볼버 46 유지 · 쌍단검 50 유지 · 투척 도끼 44→42(18종 길이 모두 상이, 최대 102px).
2. **전 12직업 '무기 7계열' 대기·공격 자세 확실히 차별화 (`WEAPON_POSE`·`FAMILY_MOTION`·`FAMILY_BODY`·`TWIN_OFF_TILT`, `drawPlayerWeapon`·`drawPlayer`·`playerAtkPhase`·`playerAtkBodyFx`·`playerBodyFx`)**
   - `WEAPON_POSE`를 7계열 pose/tilt/crouch/lean으로 재설계 — **heavy**(대검 −2.26 · 도살도 −2.38 · 도끼 −2.12 · 철퇴 −2.44; 어깨 위/뒤 어깨걸침, 조준과 무관) · **twin**(낮게 웅크려 두 자루 X 교차, 주 −0.36 / 보조 +0.56) · **thrust**(레이피어 −0.08 · 할버드 −0.12 · 작살 −0.05; 낮고 길게 수평 겨눔) · **gun**(리볼버·산탄총·머스킷·석궁·화염방사기 수평 정조준) · **cast**(해골 지팡이 −1.05 세워들기 · 마도서 −0.36 / 타로 −0.42 펼쳐들기) · **lash**(채찍 −0.42 감아들기) · **throw**(투척 도끼 −1.22 어깨 위 들어올리기). 정지 중에는 `WEAPON_POSE.lean`만큼 몸통 기울임(걷기·공격 중 미적용).
   - 공격: `FAMILY_MOTION`에 `arm2`(쌍단검 보조 손), `lungeW`, `leanW`, `lift[windup,impact]` 추가 + `FAMILY_BODY`(계열별 몸통 회전 배율·가로 스케일·세로 스쿼시/스트레치)로 **12직업 × 7계열 전부** 공격 폼이 달라진다 — heavy 크게 젖혀 내려찍고 찌부러지며 몸이 내려앉음 · twin 주 손→보조 손이 번갈아 X자 사선 긋기 · thrust 몸을 숙여 +15 깊이 찔러 뻗고 가로로 늘어남 · gun 각도 회전 없이 직선 반동만·몸통 고정 · cast 매개체를 머리 위로 치켜올렸다 방출하며 몸이 솟구침(−3.2px) · lash 크게 감았다 길게 채찍질(−1.52→+0.80) · throw 어깨 위로 들어 던지기.
   - `drawPlayerWeapon` 계열별 각도 매핑 유지·정리(heavy/twin/lash/throw `arm×dir×amp` · thrust `arm×0.55` · cast `arm×0.90` · gun `arm`) · 쌍단검 보조 손 각도는 `ap.arm2`를 그대로 재생 · 공격 중 `sway` 0(평소 호흡·걷기 흔들림도 0.032→0.022rad·0.0035rad 로 절제).
3. **베테랑다운 묵직한 한 방 — 잔떨림·되튀김 제거 (`playerAtkPhase`·`drawPlayer`·`doAttack`·`updateRun`)**
   - `playerAtkPhase` 전면 재작성: 모든 계열이 **단조(monotone) 곡선**만 사용 — `windup` easeOut 으로 단단히 젖혀 정지 → `strike` 창 앞 55%에서 easeOut 으로 단번에 꽂고 정확히 멈춰 `hold` 동안 완전 정지(변화량 ≤0.001) → `recover` smoothstep 으로 오버슈트 없이 복귀. thrust 의 사인 잔떨림(`Math.sin(k*120)`), twin 의 사인 왕복(`Math.sin(q*PI*2.35)`) 제거. gun 은 v2.3.3 단조 감쇠 유지·화염방사기 고정 자세 유지.
   - `drawPlayer`의 `recoilT` 별도 킥 제거(같은 프레임에서 recoilT 값을 바꿔도 손 좌표 불변 — 이중 되튀김 0) · 공격 중 `sway` 미적용(App.time 을 바꿔도 무기 각도 동일).
   - 카메라 흔들림 절제: 검기 공격 시작 `App.shake` heavy 3.4→2.0 / 일반 1.6→1.0 · 명중 crit 7→4.0 · heavy 5→2.8 · 일반 2.5→1.5 · `FAMILY_MOTION.shake` heavy 3.6→2.6 · thrust 3.4→2.4 · twin 2.2→1.4 · cast 2.4→1.6 · lash 3.1→2.1 · throw 2.4→1.6(gun 0.8 유지).
4. **1·2층 난이도 상향 (`EARLY_FLOOR_BOOST`, `spawnEnemy`)**
   - `EARLY_FLOOR_BOOST = { maxFloor: 2, hpMul: 1.27, dmgAdd: 2.5 }` — 보스·중간보스 제외 1·2층 등장 몹 스폰 배율에 **체력 +27% · 공격력 +2.5** 적용(3층 이후·보스는 기존 밸런스 유지). 예: 1층 뼈 병사 HP 62→79 · 공격 12→14.5 / 묘지 망령 44→56 · 11→13.5 / 2층 구울 44→87 · 11→16.8 / 산성 구더기 56→110 · 11→16.8.
5. **1~8층 전 보스(8종) 2페이즈 각성 — 체력 30% 이하 (`BOSS_P2`, `checkBossP2`·`bossP2Cols`·`bossP2Mul`·`bossP2Cd`, `damageEnemy`, 8개 `updateBoss*`, `drawFx` 틴트, `drawEnemy` 각성 오라)**
   - `hp <= maxHp * 0.30` 도달 순간(피격 즉시·처치 전) `e.p2 = true` 1회 전환 · 경고 문구 **`⚠️ [보스명] 2페이즈 각성!`**(보스 머리 위 큰 글씨 + 상단 토스트) · 각성 파동(보스 컨셉 색 물결 고리 `ring` + `shockwave` + 바닥 `rune` + 틴트 강조 고리 + 불티·연기) · 흔들림 5·히트스톱 0.05 · 각성 오라(회전 룬 링) · 즉시 가속(`patternT ≤0.35` · `atkCd ≤ def.atkCd×0.78`).
   - 지속 가속: 각성 후 패턴 주기 ×0.82 · 공격 쿨다운 ×0.78(돌진 속도·지속시간도 강화) + 층별 패턴 밀도 강화 — 1층 사슬 집행자 반대편 8발 추가·부채꼴 16발 · 2층 역병 살덩이 24+12발·웅덩이 6개·구울 4마리 · 3층 눈알 24+10발·나선 2.4초·0.09초 간격 3발·광선 9줄기 · 4층 공허왕 30+12발·충격파 고리 3겹·연발 11발 · 5층 익사 망령 20+8발·고리 7발·웅덩이 5개·강타 11발 · 6층 살점 덩어리 고리 3겹·24발+10연발·육편 3마리·웅덩이 6개 · 7층 세라핌 칼날 날개 34발·후광 3겹·톱니 4개·못 4연+11발 · 8층 소멸자 32+12발·균열 4개·광선 9줄기·손아귀 4연+13발.
   - 보스 컨셉 색 8종: 1층 붉은 `#ff3a3a` · 2층 역병 녹색 `#9bdc4a` · 3층 보라 `#9a5cff` · 4층 보라·금빛 · 5층 청록·혈진 `#4fc6d0`/`#ff5a4a` · 6층 혈진 `#e0503a` · 7층 금빛 `#ffcf5a` · 8층 보라·금빛 `#b48bff`/`#ffd76b`. (50% 이하 기존 `rage` 연출은 그대로 유지, 2페이즈 각성은 30%에서 별도 발동.)
6. **검증·배포**: `qa.py` **AB 섹션 47체크** 추가(버전 2.3.4 · 양손 11종 두 번째 손 제거 픽셀 실측(실루엣 밖 손 픽셀 ≤40 · 두 번째 손 자리 w_ 복원 madHint · 주 손 250px+) · 크기 비율 len/len÷s 보정 · 대기 7계열 자세(all 18종·aim 추종/어깨걸침 고정·몸통 lean) · 12직업×7계열=84조합 공격 시그니처 동일성·차별성·실제 무기 각도 오차 ≤0.02rad · 베테랑 단조 곡선(방향 전환 ≤2·hold 정지·recover 오버슈트 0·공격 중 sway 0·recoilT 이중 킥 0·shake 상한) · 1·2층 상향 실수치·3·4층·보스 불변 · 8보스 2페이즈 각성(31% 1페 유지·30% 발동·문구·각성 파동 색·즉시/지속 가속·패턴 밀도·오라) · `_qa_v234_*.png` 43장(사냥꾼/심연술사+해골 지팡이 · 집행관/이단심문관+할버드 · 화약공+산탄총 · 7계열 공격 스샷 · 12직업 공격 스샷 · 8보스 각성) · 콘솔 에러 0). 기존 Y5c·Y6a/b·W4b·R5j/k·S12b·Q5d·Z1a/d/e/h·Z3b·Z5a·AA1a 버전·체크 갱신. **전체 1148체크 PASS · 콘솔/페이지 에러 0** (`p1` 380 · `p2` 327 · `p3r` 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29 · `pz` 23 · `paa` 14 · `pab` 신규 AB 47). `GAME.ver = '2.3.4'`, `sw.js` 캐시 `no-return-v2.3.4`, 미니앱·GitHub `main` 배포.

## v2.3.3 손목 정리·총기 반동 안정화·화염방사기 버프

사용자가 v2.3.2(`3b36f16`)를 직접 플레이해 제보한 3가지(손·무기 어긋남 / 총 쏠 때 진동이 춤추는 느낌 / 화염방사기 버프)를 수정.

1. **손목 정리 — 아래팔·커프스 컷 + 그립=손바닥 중심 (`tools/trim_hw_v233.py`, `art_src/v232/hw_<type>.webp`, `HAND_WEAPON_SPRITE`)**
   - v2.3.2 일체형 파츠 18종에 손목 선 밖으로 길게 삐져나온 아래팔·깔때기 커프스가 남아 잘린 손목이 허공에 붕 뜨던 문제 → `tools/trim_hw_v233.py`의 `TRIM_WRIST`(손별 손목 선·팔 방향·반폭·둥근 단면) 규칙으로 커프스를 잘라내고, 절단면에 먹선을 그어 마감(절단으로 떨어져 나온 티끌 조각도 정리). 캔버스 크기는 유지해 `off` 정합 좌표계 보존. `tools/gen_hw_v232.py` 후처리에도 같은 트림을 넣어 재생성 시 동일 결과.
   - `HAND_WEAPON_SPRITE.grip`을 기존 `w_` 그립 좌표에서 **주 손 손바닥 중심**으로 18종 재정렬(대검 61→76 · 도끼 85→62 · 철퇴 84→62 · 도살도 77→100 · 작살 142→160 · 리볼버 89→76 · 산탄총 100→86 · 머스켓 112→82 · 화염방사기 88→86 · 해골 지팡이 75→62 · 마도서 91→56 · 타로 74→98 · 투척 도끼 82→86 등) → 캐릭터 손 좌표(`_handX/_handY`)에 장갑 손바닥이 정확히 맞물림.
2. **총기 반동 진동 안정화 (`FAMILY_MOTION.gun`, `playerAtkPhase`, `updateRun`, `doAttack`)**
   - `FAMILY_MOTION.gun`: shake 3.0→0.8 · lunge -2.6→-1.2 · lean 0.04→0.015 · arm[-0.06,-0.40]→[-0.03,-0.28] · hitstop 0.020→0.010.
   - `playerAtkPhase` gun 분기에서 왕복 코사인 진동(`Math.cos(post*PI*3.2/4)`)을 제거해 **발사 순간 한 번 튀고 단조 감쇠하는 직선 반동**만 남김. 화염방사기(연속 분사)는 `arm -0.14` 고정의 굳게 버틴 자세(발마다 흔들림 0).
   - `updateRun` impact: 화염방사기는 발마다 화면 흔들림·히트스톱 0(누적 진동 방지), 총기 impact shake 0.8×0.6 · hitstop 0.010. `doAttack` 1발 흔들림: 샷건 4.5→1.6 · 머스켓 7→2.6 · 리볼버 0.7 · 석궁 0.5 · 머스켓 히트스톱 0.03→0.016. `drawPlayer`/`drawPlayerWeapon` 반동 kick도 머스켓 4.2→2.6 · 샷건 3.4→2.0 · 리볼버 2.0→1.1 등으로 축소.
3. **화염방사기 버프 (`WTYPES.flamer`, `BURN_DOT`, `damageEnemy`, `updateEnemies`)**
   - `dmg 5→8` · `mag 12→16` · `range 180→205` · 설명 `탄창 16발 화염 분사 · 연소`.
   - **연소(burn) 도트**: `BURN_DOT = { dps: 3, dur: 2.6, tick: 0.5 }` — 화염방사기 직격(`opts.wtype==='flamer'`)한 적에게 부여·갱신, 0.5초마다 3 피해(총 15) + 불티 이펙트·주황 숫자·화염 타격 이펙트. 연소 틱은 `fromDot`이라 스스로 갱신하지 않고, 보스 단발 7% 상한(`BOSS_HIT_CAP`)은 직격·연소 틱 모두 그대로 적용.
4. **검증·배포**: `qa.py` **AA 섹션 14체크** 추가(버전 2.3.3 · 손 픽셀 400px+ 유지 / 손 픽셀 피벗 아래 50px 초과 침범 0(팔뚝 잘림 방지) / grip=손바닥 중심 편차 ≤20px / `FAMILY_MOTION.gun` 값·단조 감쇠(방향 전환 ≤1)·화염방사기 고정 자세 / 한 발·연사 maxShake·히트스톱·연속 분사 누적 0 / 화염방사기 수치·연소 부여·틱 2회·갱신·해제·보스 7% 상한 / `_qa_v233_*.png` 21장 / 콘솔 에러 0). 기존 S3f(화염방사기 버프 수치)·Z1h(손 픽셀 400px+) 갱신, 버전 가드 2.3.3. **전체 1101체크 PASS · 콘솔/페이지 에러 0** (`p1` 380 · `p2` 327 · `p3r` 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29 · `pz` 23 · `paa` 신규 AA 14).

## v2.3.2 '손+무기' 일체형 파츠 18종 · 코드 손가락 제거

사용자가 시안(`work/murim-shots/no_return_hand_weapon_integrated_sheet.png` · `no_return_integrated_ingame_real.png`)을 보고 `"ㅇ"`로 확정한 **18종 '손+무기' 일체형 파츠 적용**. v2.3.1의 코드 손가락(둥근 마디)을 걷어내고, 손가락·손등·손목/장갑과 무기가 처음부터 한 그림(먹선·셀음영)으로 그려진 파츠를 무기 자루에 씌운다.

1. **18종 '손+무기' 일체형 파츠 (`art_src/v232/hw_<type>.webp` → `src/assets.js` 내장 `hw_<type>` 18키)**
   - `tools/gen_hw_v232.py`: 기존 `art_src/v231/w_<type>.webp`를 순수 초록(#00FF00) 캔버스에 확대 배치한 베이스를 `images` CLI `--edit`로 편집 — 무기 자체는 그대로 두고, 무기 계열에 어울리는 어두운 손·장갑(철제 건틀릿 · 가죽 장갑 · 붕대 손 · 창백한 손)이 자루를 꽉 감싸 쥔 모습을 **손목/아래팔 끝에서 깔끔히 끊긴 파츠**로 그린다(어깨·몸통 없음).
   - **양손 무기 11종**(대검·도끼·철퇴·도살도·할버드·작살·해골 지팡이·산탄총·머스켓·석궁·화염방사기)은 앞손+뒷손 두 손이 파츠에 함께 담김 · **쌍단검**은 한 손+단검 1자루 파츠를 양손에 하나씩 배치.
   - 초록 크로마키 + 스필 완화 → 고립 크롭 → 긴 변 320px WebP. **손 픽셀 포함 메타 `HAND_WEAPON_SPRITE`**(`key·w·h·grip(주 손 피벗 px — w_ 그립 좌표를 정합 변환)·s(w_ 대비 무기 배율)·len·off(w_ 정합 오프셋)`)를 `src/data.js`에 추가.
2. **인게임 합체 · 코드 손가락 제거 (`drawPlayerWeapon`·`drawWeaponShape`·`drawHandWeaponSprite`·`handWeaponSpriteInfo`)**
   - 들고 있는 무기는 `drawWeaponShape(..., {hw:true})` → `drawHandWeaponSprite`로 `hw_<type>`를 주 손 피벗에 그린다(무기 크기는 `k = k_w / s`로 v2.3.1과 동일, 등급 오라·잔불 이펙트 유지). 일체형 파츠가 로드돼 있으면 `wHandBack`/`wHandFront`/`drawWeaponArm`·보조 손 코드 레이어를 **한 번도 그리지 않는다**(양손 무기는 파츠 속 두 손으로).
   - 파츠가 아직 미로드일 때만 v2.3.1 3레이어(손등 뒤 → 무기 → 손가락 앞)로 폴백 — 기존 손 파지 코드는 폴백용으로만 남김.
   - **역할 분리**: 바닥 드랍 픽업 · 투척 도끼 투사체 · 슬롯/HUD/도감 아이콘(`paintWeaponIcon`)은 **손 없는 순수 무기 `w_<type>` 유지** — 아이콘·투사체에 잘린 손이 나오지 않는다.
3. **검증·배포**: `qa.py` **Z 섹션 23체크**로 갱신(v2.3.2 버전 · `w_` 18종 유지 + `hw_` 18종 로드·메타·손 픽셀 1000px+ / `hw` 주 손 피벗이 실제 손 알파 픽셀 위 · 18종×우향·좌향 원점=손 좌표 / 일체형 사용 시 코드 손가락 0회 · 미로드 폴백 3레이어 / 대기·공격 전부 `hw_`만(순수 무기 0회) · 투사체·픽업·아이콘 72개 전부 `w_`만 / 시안 포즈·미러 각도 / `_qa_v232_*.png` 13장 + 아이콘 검수 시트 육안 검증).

## v2.3.1 고퀄 무기 스프라이트 18종 · 손 파지 3레이어 교정

사용자가 시안(`work/murim-shots/no_return_weapon_grip_hq_preview.png` · `no_return_weapon_grip_ingame_preview.png`)을 보고 `"ㅇ"`로 확정한 **18종 고퀄 먹선·셀음영 무기 스프라이트 교체 + 손가락 파지 형태/각도 교정**을 실제 게임에 적용·검증·배포.

1. **18종 고퀄 먹선·셀음영 무기 스프라이트 (`art_src/v231/w_<type>.webp` → `src/assets.js` 내장 `w_<type>` 18키)**
   - `tools/gen_weapons_v231.py`: 캐릭터와 같은 화풍(굵은 검은 먹선 + 다크 고딕 셀음영 + 금속/나무/뼈/보석 질감 + 핏자국)을 `images` CLI로 무기별 1장씩 생성 → 초록(#00FF00) 크로마키(체인 고리·석궁 현 사이 구멍까지 제거 + 스필 완화) → 고립 크롭 → 긴 변 **320px WebP**(18종 5~30KB, 총 ~200KB).
   - 대상 18종 = `WTYPES` 전수: 대검 `greatsword` · 처형인 도끼 `axe` · 가시 철퇴 `mace` · 도살도 `cleaver` · 쌍단검 `twin_daggers`(한 자루 스프라이트를 손마다) · 톱니 할버드 `halberd` · 작살창 `harpoon` · 핏빛 레이피어 `rapier` · 플린트락 리볼버 `revolver` · 더블배럴 샷건 `shotgun` · 장총 머스켓 `musket` · 심연 석궁 `crossbow` · 유황 화염방사기 `flamer` · 해골 지팡이 `bone_staff` · 피의 마도서 `grimoire` · 저주 타로 덱 `tarot` · 철제 사슬채찍 `whip` · 투척 도끼 `throwing_axes`.
   - **그립 피벗·보조 손·길이 메타 `WEAPON_SPRITE`** (`src/data.js`): 무기별 `key·w·h·grip(손으로 쥐는 피벗 px)·grip2(양손 보조 손 위치 px)·len(H=96 캐릭터 기준 화면 길이 44~134px, 18종 모두 상이)`. `WEAPON_POSE` 18종 `sc` 1.0 기준으로 `drawWeaponSprite`가 `k = len / (w·0.86)` 배율로 그려 등급 0~3(`0.86+0.04·rarity`) 크기를 유지한다.
   - **적용 범위**: 인게임 손에 든 무기(`drawPlayerWeapon` → `drawWeaponShape` → `drawWeaponSprite` 우선, 미로드 시에만 기존 절차적 폴백) · 투척 도끼 투사체(`center` 모드, 판정 원 r18 안) · 바닥 드랍 픽업(`k 0.78`) · HUD·무기 비교·도감 아이콘(`paintWeaponIcon`: -PI/4.4 대각선 외곽 상자 맞춤 + 등급별 각인). **희귀도 오라·궤도 파편·외곽 발광·잔불/파편 유지**, 아이콘 등급 4종 외형 전부 구분.
2. **무기 쥔 손 3레이어 파지 + 시안 포즈 보정 (`drawWeaponArm`·`wHandBack`·`wHandFront`·`weaponGrip2World`, `WEAPON_POSE`)**
   - `drawWeaponArm`(뒤 레이어: **손등·손바닥**) → 무기 스프라이트 → `wHandFront`(앞 레이어: **자루를 세로로 감싸 쥔 네 손가락 마디 + 비스듬히 누르는 엄지**). 손가락이 자루 픽셀 위를 실제로 덮어 자루가 손 안에 꽉 쥐어져 보인다. 손목 가죽끈·셀 음영·손등 하이라이트는 클래스 팔레트(`pal.cloak/cloak2/hood/trim`) 혼합색.
   - **양손 무기 11종**(대검·도살도·도끼·철퇴·할버드·작살·해골 지팡이·산탄총·머스켓·석궁·화염방사기): `WEAPON_SPRITE.grip2`를 주 손 변환(회전·좌우 반전·스케일)으로 월드 좌표화(`weaponGrip2World`)해 보조 손도 손등(뒤)→자루→손가락(앞) 3레이어로 쥔다. 지팡이는 시안처럼 양손 대각선 파지(`twoHand: true`).
   - **시안 보정 포즈**: heavy(대검·도살도·도끼·철퇴) = 어깨에 걸친 대각선(blade up-back, 손은 가슴 앞 나란히 양손 파지 — 대검 -2.26 · 도살도 -2.36 · 도끼 -2.26 · 철퇴 -2.26) · pole(할버드 -0.80 · 작살 -0.58 · 레이피어 -0.26 · 해골 지팡이 -0.84 · 채찍 -0.32) = 자루 대각선 · twin(쌍단검 주 -0.34 / 보조 +0.55) = 양손 벌린 쌍수 자세 · gun = 조준 + 반동 · cast(마도서 -0.25 · 타로 -0.275 · 투척 도끼 -0.55) = 손에 살짝 기울여 듦.
   - 쌍단검은 손마다 손등→무기(solo)→손가락 순서로 정확히 1자루씩, `drawWeaponArm` 시그니처·팔 긋기 없음(장갑 손만) 유지.
3. **검증·배포**: `qa.py` **Z 섹션 18체크** 추가(버전·에셋 구조 18종 · `WEAPON_SPRITE` 그립/보조손/길이 메타 · 시안 보정 포즈 / 피벗·보조 손이 실제 자루 알파 픽셀 위 + 18종×우향·좌향 렌더 원점=손 좌표 0.06px / 손 3레이어 순서 스파이 + 손가락이 무기 픽셀을 덮고 손등이 무기 뒤에 가려짐 픽셀 실측 + 양손 보조 손 축 정렬 / 18종 대기·공격 전부 스프라이트(폴백 0) · 투척 도끼 투사체 center 모드 · 픽업 스프라이트 · 아이콘 18종×4등급 고유 / 시안 4종+12직업 기본 무기 각도·파지·좌향 미러 정합 · 콘솔 에러 0) + 기존 N15·S15a·V1a·X1a/X1b·Y1a 버전 가드 2.3.1 갱신 → **전체 1082체크 PASS · 콘솔/페이지 에러 0** (`p1` 380 · `p2` 327 · `p3r`(R+S) 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29 · `pz` 신규 Z 18). 스크린샷 `_qa_v231_exec_{greatsword,twin_daggers,halberd,revolver,bone_staff,grimoire,axe,greatsword_atk}.png`·`_qa_v231_abyss_bone_staff{,_left}.png`·`_qa_v231_powder_shotgun.png`·갤러리 `_qa_v231_gallery_{idle,pose,aim,icons}.png`·`_qa_v231_classes_idle.png`. `GAME.ver = '2.3.1'`, `sw.js` 캐시 `no-return-v2.3.1`, 미니앱·GitHub `main` 배포.

## v2.3.0 전 12직업 24프레임 · 무기 7계열 모션 차별화

시안(`work/murim-shots/` 6×2 크로마키 시트)을 크로마키·연결요소 분할·발 기준선 정렬해 24프레임 WebP 시트로 패킹하고 실제 게임에 적용.

1. **전 12직업 24프레임 시트 내장 (`sheet24_<cls>`, 6×4 그리드 — 624~852 × 616~660 px)**
   - 각 직업 **걷기 12프레임(rows 0-1) + 공격 12프레임(rows 2-3)**. 대기(`idle`)는 기존처럼 로비 `hero_<cls>` 원본과 100% 동일(IoU 1.0 · 픽셀 차 0).
   - `tools/gen_sheets_v24.py`: 테두리 연결 초록만 flood-fill 제거(캐릭터 내부의 역병의사 초록 고글 렌즈는 보존) · 비배경 연결요소를 무게중심 셀에 통째 배정해 **셀 경계로 넘어가는 망토 끝자락도 잘리지 않음**(`atk12_cast`, `atk12_sheet`, `walk12_hound`, `walk12_iron` 등) · 발 중심 x 정렬 · 점프(공중) 프레임 lift 유지 · 걷기 최대 높이 148px(v2.2.1과 동일 스케일).
   - 집행관 계열 변형 공격 시트 `atk12_exec_{twin,thrust,gun,cast}` (6×2) — 집행관이 twin/thrust/gun/cast 계열 무기를 들면 그 시트의 12프레임 자세·손 좌표(`HAND_ANCHOR_FAM`)로 동작.
2. **무기 7계열 모션 차별화 (`WEAPON_FAMILY` · `CLASS_FAMILY` · `FAMILY_MOTION`)**
   - 18종 무기 → 7계열: `heavy`(대검·도끼·메이스·클리버) · `twin`(쌍단검) · `thrust`(할버드·작살·레이피어) · `gun`(산탄총·리볼버·머스킷·석궁·화염방사기) · `cast`(뼈지팡이·마도서·타로) · `lash`(채찍) · `throw`(투척 도끼).
   - 계열마다 **12프레임 타임라인 `fr[0..12]`**(힘 모으기 → 폭발 전진/찌르기/내려찍기/발사/시전 → 잔심 버티기 → 묵직한 회수), **공격 시간**(heavy 0.42~0.56s / twin 0.26~0.34s / gun 0.28~0.38s / cast 0.40~0.54s…), **전진 거리**(thrust +14 > heavy +9.5 > twin +6.5 > lash +4.5 > throw +3.2 > cast +1.9 > gun 제자리 반동 −2.6), **무기 궤적 `arm`**(heavy 어깨 위−1.28→내려찍기+0.55 · twin 좌우 교차 진동 · thrust 조준선 유지 미세 떨림 · gun 총구 반동 · cast 들어올려 방출 · lash −1.5→+0.78 최대 궤적 · throw 귀 뒤→휘둘러 던지기), **타격 순간 처리**(impactK: 히트스톱 heavy 0.045 > thrust 0.034 > lash 0.028 > throw 0.024 > cast/twin 0.022 > gun 0.020 · 화면 흔들림 · 지면 반응 — 내려찍기 먼지/찌르기 발자국 활주/쌍단검 잔발/채찍 스냅/시전 굳게 딛기/투척 체중 이동).
3. **무기 파지 정밀 정합 (`HAND_ANCHOR` 24프레임 + `HAND_ANCHOR_FAM` 4×12)**
   - `tools/measure_hand_anchor.py`: 패킹된 시트에서 프레임별로 팔 높이 밴드의 앞쪽 돌출부(주먹)를 실측 + 오버레이 검수 보정(머리 위로 든 팔·바닥 강타 등 수동 보정). idle + 걷기 0..11 + 공격 0..11, 12직업 × 24 + 계열 변형 48 = **336점**.
   - `drawWeaponArm` 팔 중복 긋기 없음 유지(장갑 손만 얹음) · `drawPlayerWeapon` 계열별 궤적 · 쌍단검은 손마다 1자루(solo).
4. **검증·배포**: `qa.py` Y 섹션 29체크 추가(버전·시트 구조·7계열 매핑·걷기 12프레임 순환·공격 12프레임 순서(계열 변형 시트 포함)·7계열 모션 시그니처/타격 순간 발동·12직업×24프레임 파지 좌표 일치·소스 가드·스크린샷) + W/V/X 기존 체크를 24프레임 기준으로 갱신 → **전체 968체크 PASS · 콘솔/페이지 에러 0** (`p1` 380 · `p2` 327 · `p3r`(R+S) 190 · `pv` 71 · `pw` 9 · `px` 58 · `py` 29). 스크린샷 `_qa_v230_walk12_exec.png`·`_qa_v230_atk12_exec.png`·`_qa_v230_atk12_exec.png`·`_qa_v230_fam_{heavy,twin,thrust,gun,cast,lash,throw}.png`·`_qa_v230_cls_{11직업}.png`. `GAME.ver = '2.3.0'`, `sw.js` 캐시 `no-return-v2.3.0`, 미니앱·GitHub `main` 배포.

## v2.2.2 실플레이 버그 4건 수정 (축복 선택 불가 · 랭킹 업로드 · 태블릿/크롬북 상단 잘림 · 문 문양)

라이브 플레이 제보 4건을 Playwright로 직접 재현·원인 확인 후 한 번에 수정.

1. **🎲 보스의 축복 '선택 불가' — 모바일 공격 버튼 탭의 꼬리 클릭이 카드를 자동 선택하던 버그 (`ui.js` `openBlessingModal`·`installModalClickGuard`, `game.js` `applyBlessing`, `ui.css`)**
   - **원인(재현 확인)**: 터치는 손을 뗀 자리에서 호환 `click`을 새로 히트테스트해 보낸다. 공격 버튼(`#tAttack`) `pointerdown`에서 보스가 죽어 축복 모달이 같은 순간 열리면, 그 탭의 `click`이 손가락 바로 밑에 새로 생긴 `.blessCard`(대부분 화면에서 공격 버튼이 모달 카드 3번 위치와 겹침)에 떨어져 **축복이 저절로 골라져 버렸다** — 844×390처럼 공격 버튼이 모달 밖인 큰 화면만 정상, 667×375·640×360·360×740 등에서는 100% 재현.
   - **수정**: ① 모달이 열리기 전에 시작된 누름(`pointerdown`)이 만든 신뢰된 `click`은 전역 캡처 가드(`installModalClickGuard`)로 차단(다른 모달의 꼬리 클릭 자동확인도 함께 방지) ② 모달 열림 직후 **0.42초 입력 잠금**(연타로 엉뚱한 카드 선택 방지) ③ `click` 뿐 아니라 가벼운 `touchend` 탭도 선택으로 인정(±12px 이내, 스와이프 스크롤은 제외 — 지터·스크롤 인식으로 브라우저 click이 씹혀도 선택됨) ④ `picked` 1회 실행 가드.
   - **방어**: `applyBlessing` — `run.blessings` 누락 시 배열 생성, 이미 가진 축복 재호출은 `true`(모달 잠금 방지), 효과 적용 중 예외가 나도 기록은 남기고 `true` 반환. `openBlessingModal` — 리스너를 먼저 달고 아이콘은 try/catch로 나중에 그림, `applyBlessing`/`then` 예외에도 모달은 반드시 닫힘. `#modalRoot` z-index 40→60(터치 UI·토스트 위). 모바일 작은 화면(compact·tiny)에서 카드 3장이 한 화면에 들어오도록 축소, `body.rot .modal{max-height:96%}`(세로 회전에서 vh 초과 방지), `.blessCard{touch-action:manipulation}`·터치 기기 `:hover` 변형 제외.
2. **🏆 '6층까지 갔는데 랭킹 업로드 안 됨' — 도달 층보다 `cleared` 우선이던 비교 버그 (`cloud.js` `rankCmp`·`rankSort`·`rankBetter`·`recordRunResult`)**
   - **원인**: `rankBetter`가 `cleared`를 최우선으로 비교해, 4층을 깼던 계정(진·심연 해금 필수)이 그 뒤 5~7층에서 죽어도 `cleared:false` 기록이 밀려 `sbRankPush`가 `kept`로 끝나 **업로드되지 않았다**. 실제 Supabase `no_return_rankings` 테이블 응답(HTTP 200, 3행 — `rule100504`가 `best_floor 4·cleared true`·`updated_at 01:49Z`에서 멈춤)과 일치.
   - **수정**: 기록 비교를 **도달 층 → 클리어 → 도달 방 → 처치** 순(`rankCmp`)으로 통일 — 6층 사망(cleared false) > 4층 클리어, 같은 층이면 클리어 우선, 8층 진 클리어가 최상위. 서버 행은 기존처럼 최고 행 1건 PATCH. `sbIsNoRankTable`이 401 토큰 만료를 '표 없음'으로 오진하던 것 수정. 사망·승리 정산 모달에 **[생존 랭킹] 업로드 상태 줄**(`#rankNote` — 업로드 완료/이미 더 좋은 기록/실패 사유).
3. **📐 디벗(태블릿·크롬북)에서 화면 위가 짤리던 문제 — 로비 헤더 넘침 (`ui.css`, `ui.js` `resize` `narrowHead`)**
   - **원인**: 비컴팩트(높이>540) 로비 헤더가 1024×600 등에서 폭이 모자라 `#lobbyHead`가 155px로 부풀고 타이틀 '돌이킬 수 없는 길'이 글자 단위로 세로 찢어지며 오른쪽 버튼이 화면 밖으로 나갔다(1280에서도 타이틀 2줄).
   - **수정**: 타이틀·배지·버튼·툴바 `white-space:nowrap`·`flex:0 0 auto`, 1280~1439 폭에서 글자·패딩 축소, **1280 미만(`body.narrowHead`)에서는 툴바 버튼 라벨을 숨겨 아이콘만**으로 한 줄 수납. 1280 이하에서는 하단 키보드 힌트바를 숨겨 HUD와 겹침 제거. 1024×600·1024×560·960×540·1280×800·1366×768 모두 헤더 58px 한 줄·넘침 0.
4. **🚪 다음 방 문 문양이 사라져 보이던 문제 (`art.js` `paintDoorIcon`·`drawDoor`·`drawDoorEmblem`, `game.js` `render`·`drawDarkness`, `ui.js` `openDoorsModal`)**
   - **원인**: ① v2.2 중간보스 문(`miniboss`)이 `paintDoorIcon`·문 색상표에 빠져 **문양 없이 빈 원**으로 그려짐(문 모달 제목도 '앞쪽 3갈래 문'으로 오표시) ② 새 방 전투 중 닫힌 문 3개는 어둠 오버레이에 완전히 덮여 사라져 보임 ③ 클리어 후 문 문양이 어둠에 60%만 드러남.
   - **수정**: 중간보스 문양(교차 칼날+뿔 달린 해골·주황 #ff8a4a, `drawDoorEmblem`) 추가 + 모달 제목 '중간보스의 문', 문 위 방 문양을 **어둠 오버레이 위에서 다시 그려** 늘 선명, 전투 중 닫힌 철문 3개도 약한 어둠 구멍으로 자물쇠·철문이 보이게, 열린 문 빛 구멍 88/0.72로 확대.
5. **검증·배포**: `qa.py` **X 섹션 58체크** 추가(PC·844×390·390×844·360×740·640×360 실제 공격 버튼 탭 보스 처치 → 자동선택 0·연타 차단·스와이프 비선택·카드 터치 선택 / applyBlessing·아이콘 예외 방어 / 랭킹 모킹 업로드: 4층 클리어 행→6층 사망 PATCH·rankNote / 디벗 5해상도 헤더·HUD·모달 수납 / 문 아이콘 8종 픽셀·어둠 위 문양·닫힌 문·중간보스 문) → **전체 939체크 PASS · 콘솔/페이지 에러 0**(`p1` 380 + `p23` 559(W·X 포함) · `pw` 9). 스크린샷 `_qa_v222_bless_{land844,port390,port360,land640,1024x600,1280x800,960x540,1024x560,1366x768}.png`·`_qa_v222_lobby_{1024x600,1280x800,960x540,1024x560,1366x768}.png`·`_qa_v222_doors_cleared.png`·`_qa_v222_miniboss_door.png`. `GAME.ver = '2.2.2'`, `sw.js` 캐시 `no-return-v2.2.2`, 미니앱·GitHub `main` 배포.

## v2.2.1 로비↔인게임 캐릭터 완전 일치 · 무기 파지 다듬기

v2.2.0 플레이 직후 "캐릭 선택이랑 좀 달라졌고 무기랑 어색해 이거 좀 더 다듬어" 피드백 반영.

1. **로비 `hero_<cls>` ↔ 인게임 `sheet_<cls>` 완전 일치 재생성 (`tools/gen_sheets_v221.py` → `art_src/v221/`)**
   - 로비 초상(2등신 통통 SD 생존자)을 초록 배경 베이스로 저장해 `images --edit`의 기준 이미지로 주고, **로비와 같은 비율·얼굴·후드·의상·색감을 그대로 유지한** 4×2 8프레임 시트를 12직업 전부 다시 생성(윗줄 걷기 4프레임 · 아랫줄 뒤로 모으기→전진→내려찍기→회수 4프레임 · 양손 빈손).
   - 크로마키는 **테두리 flood-fill** 방식 — 역병의사 렌즈처럼 캐릭터 안의 초록빛 발광은 보존. 프레임은 **발밑 기준선 + 발 중심 가로 정렬**로 몸통 흔들림 제거, 프레임 높이 148px WebP(`sheet_<cls>`) → `pack_assets.py`가 v22 구 시트를 건너뛰고 v221 시트를 내장.
   - **인게임 대기(idle)는 로비 초상 `GFX[cls]`를 그대로 그린다** (`drawPlayerSheetFrame` — `fr.part === 'idle'` 이면 hero 이미지). 로비 캐릭터와 인게임 대기 캐릭터가 같은 이미지(알파 마스크 IoU 1.0)이고, 걷기·공격 프레임도 같은 2등신 SD로 이어진다.
2. **무기 파지·팔 겹침 교정 (`data.js` `HAND_ANCHOR`, `game.js` `playerHandAnchor`·`drawPlayerWeapon`·`drawWeaponArm`)**
   - 시트·hero에 양팔이 이미 그려져 있으므로 **팔을 다시 긋던 `drawWeaponArm`의 어깨→팔꿈치→손목 선 제거** — 파지점에 작은 **장갑 손(+ 두 손 무기는 자루 위 보조 손)**만 얹는다. 쌍단검 보조 팔도 제거하고 반대 손 좌표에 dagger 하나만.
   - 12직업 × 8프레임 각각의 **무기 쥔 손 좌표**(`HAND_ANCHOR`: idle + walk 0..3 + atk 0..3)를 잰 뒤, `drawPlayer`가 스프라이트와 똑같은 변환(스쿼시·기울기·전진·장갑 bob)을 손 좌표에 적용해 `player._handX/_handY`(보조 손 `_hand2X/_hand2Y`)를 계산하고 무기·장갑이 그 지점에 찍힌다.
   - 자세별 각도: heavy(대검·도살도·도끼·철퇴) 어깨 대각선/내려찍기 스윙 · pole(할버드·작살창·레이피어·채찍·뼈지팡이) 대각선 · gun 조준 방향 · cast(마도서·타로·투척 도끼) 손에 살짝 기울임 · twin 양손 역수. 반동(kick)도 손 좌표에 포함되어 이중 보정 제거.
3. **검증 · 배포**: `qa.py`에 **W 섹션 9체크** 추가(시트·hero 로드 / idle=hero 픽셀 IoU 1.0 12직업 / HAND_ANCHOR 12직업 / 걷기·공격 4프레임 파지점 일치 / 무기 5종 파지·무기 1자루 / 팔 긋기 제거 소스 가드) + 버전 가드 갱신 → **전체 881체크 PASS · 콘솔/페이지 에러 0**. 검수 스크린샷 `_qa_v221_lobby.png`·`_qa_v221_idle_zoom.png`·`_qa_v221_grip_{greatsword,twin_daggers,revolver,halberd,grimoire}.png`·`_qa_v221_walk1.png`·`_qa_v221_atk_strike.png`·`_qa_v221_lobby_vs_game.png`. `GAME.ver = '2.2.1'`, `sw.js` 캐시 `no-return-v2.2.1`, 미니앱·GitHub `main` 배포.

## v2.2.0 대확장 (보스의 축복 12종 · 중간보스 16종 · 멀티 프레임 모션 · 내 빌드 · 기묘 이벤트 · 저주 확대)

사용자가 시안까지 보고 확정한 9가지 요소를 모두 구현한 대확장판.

1. **🎲 보스 처치 3택 스탯 축복 12종 (`data.js` `BLESSINGS`, `game.js` `applyBlessing`, `ui.js` `openBlessingModal`)**
   - 층 보스 처치 시(1·2·3층, 해금 이후 4층, 5~7층) **`[보스의 축복]` 3택 모달**이 열리고, 하나를 고르면 그 뒤에 하강 계단(`spawnStairs`)이 열린다(계단 열림과 충돌 없음). 4층 첫 처치([진·심연] 해금)·8층 진 엔딩 승리 시엔 **엔딩 우선**(축복 없음).
   - 시안 시트(`no_return_blessings_12_sheet.png`) 아이콘 12종을 내장하고, 카드마다 **아이콘 + 이름 + 정확한 효과 설명/수치**를 표시. 이미 얻은 축복은 후보에서 제외(12종 모두 얻으면 후보 0). `run.blessings` 저장 + `save.blessings` 영구 기록 → **도감 '축복 도감' 탭**(미획득 ??? 블라인드) · **[내 빌드] 창** · HUD에 반영.
   - 12종: 피의 도살자(근력 +2·피해 +8%) · 질풍의 발걸음(공속 +2·이동 +8%·구르기 쿨 -12%) · 강철 심장(생명 +2·최대 HP +25&즉시 25 회복·보호막 +15) · 금화의 축복(탐욕 +2·치명 +6%·코인 +20%) · 심연의 제3의 눈(정신 +2·공포/광기 상승 -18%·극복/광폭 보정↑) · 피의 성배(처치 시 HP +2, 보스·엘리트 +12) · 사슬 철벽(피격 시 1회성 무적 방벽 쿨 18초·받는 피해 -10%) · 꺼지지 않는 등불(횃불 소모 -35%·어둠 속 피해 +15%) · 쌍둥이 모래시계(Q 쿨 -18%·재장전 +20%) · 가시 면류관(피격 시 가시 18 반사·광기 10%마다 피해 +4%) · 저주받은 주사위(치명 배율 1.8×→2.25×, 최대 HP -10%) · 심연의 건틀릿(보스·엘리트 대상 +18%·관통 +1).
2. **💀 1~8층 중간보스 16종 (`data.js` `MINIBOSS_BY_FLOOR`, `game.js` `enterRoom('miniboss')`·`updateMiniboss`·`onMinibossKilled`, `ui.js` `#mbBar`)**
   - 각 층 **절반 지점**(`Math.floor(roomsPerFloor/2)`) 직전 클리어 시 가운데 단일 **중간보스 문**이 열리고, 들어가면 층당 2종 중 1종이 랜덤 출현. 미니맵에 **'중' 글리프·주황색**으로 표시.
   - 16종(1층 철처녀 관지기/뼈종 네크로맨서 … 8층 공허 균열 집행자/심연의 눈 전령) 전용 아트 16종을 `images` CLI → 크로마키 → WebP로 `src/assets.js`에 내장. 각자 전용 AI 패턴 3종 이상(돌진 `dash` · 부채꼴 `fan` · 원형 `ring` · 소환 `summon` · 장판 `zone` · 강타 `slam` · 광선 `line`)을 순환(HP 50% 이하 광폭).
   - **상단 전용 `MINIBOSS` 철제 HP바**(`#mbBar`, 보스 바와 분리) · 미니맵 · 처치 시 **미확인 유물 1종 + 고등급(영웅/심연) 무기 1정 + 심장 + 추가 코인 + 3~5 GEM 확정 드랍**.
3. **🎨 다크 마법사형 몹 3종 리디자인**: A **피의 광신도**(`cultist`, 3층) · B **해골 흑마술사**(`bone_warlock` 신규 원거리 3갈래, 6층 풀) · C **저주 동전망령**(`coin_specter`, 4층) — 시안 B안·A안·C안 그대로 고퀄 먹선·셀 음영 스프라이트로 교체.
4. **⚔️ 묵직한 다크 판타지 멀티 프레임 모션 (12직업 4×2 8프레임 시트)**
   - 전 직업 **4×2 스프라이트 시트**(윗줄 걷기 4프레임 `walk_0..3` / 아랫줄 공격 4프레임 `atk_0 windup → atk_1 lunge → atk_2 strike → atk_3 recover`)를 `images` CLI(solid `#00ff00`) → 크로마키 → 프레임별 bottom-center 정렬 → 프레임 높이 148px WebP(`sheet_<cls>`)로 내장. 집행관은 사용자가 확정한 시안 시트를 그대로 사용.
   - 걷기는 한 발 한 발 묵직하게 프레임 전환 + 발자국·먼지·미세 카메라 썸, 공격은 `playerAtkPhase`(windup→strike→recover)와 시트 프레임을 연동하고 내려찍기 순간 미세 히트스톺·카메라 펀치·발밑 먼지를 넣는다. 손에 쥔 분리 무기(`drawPlayerWeapon`)도 각 프레임 자세(어깨걸침·양손·조준·캐스팅)에 따라 함께 움직인다.
5. **📜 인게임 [내 빌드] 통합 확인창 (`ui.js` `openBuildModal`)**: 우하단 **[유물 확인] → [내 빌드]** — 현재 판의 **보스의 축복(아이콘·이름·수치) + 유물 + 활성 시너지(+기묘 이벤트 보정)**를 한 화면에 모아 본다.
6. **👁️ 어둠 속 적 공격 가독성**: 어둠 오버레이 **위에** 붉은 바닥 텔레그래프(강타 원·돌진 예고선)를 발광 재렌더(`drawTelegraph(c,tg,true)`), 적 예비동작 시 **눈빛·무기 발광 + 붉은 고리**(`drawEnemy`·render), 중간보스/보스는 어둠 속에서도 윤곽이 드러난다(`drawDarkness`).
7. **🕯️ 기묘 이벤트 6종 · 🩸 무기 저주 6종 추가 · 🏆 노히트/속전 보너스**
   - **기묘 이벤트**: 비전투/탐험 방(보물·캠프·제단·고해소)에 32% 확률로 등장하는 선택지 오브젝트 6종 — 피의 계약(최대 HP -15% → 이번 판 피해 +15%) · 어둠의 촛불(횃불 +45·광휘 6초·공포 +12%) · 저주받은 성배(HP 30% 회복·코인 +30·광기 +18%) · 속삭이는 거울(유물 1종·공포 +20%) · 탐욕의 저울(50코인 도박) · 피 흘리는 제단(코인 -90·HP -8% → +3 GEM). E로 상호작용 → 수락/거절 모달.
   - **무기 저주 9종**(기존 3 + 신규 6): 흡혈의 갈증(처치 HP +2·5초마다 -1) · 쌍둥이 칼날(25% 2연타·공속 -15%·탄창 -1) · 공포의 속삭임(공포 1%당 +0.35%·공포 상승 +20%) · 잔혹한 계약(치명타 피해 +30%·치명타 시 광기 +2) · 굶주린 대가(적중 시 10% HP -1·공속 +12%) · 유리 심장(피해 +25%·받는 피해 +15%). `rollWeapon` 저주 풀 확대.
   - **노히트/속전 보너스**: 보스·중간보스 전투 중 **무피격** 또는 **30초 이내** 격파 시 추가 **+3~8 GEM & 추가 코인 + 배너**(중간보스: 노히트 +4 / 속전 +3 / 둘 다 +7, 보스: 노히트 +5 / 속전 +3 / 둘 다 +8). `run.fight { t, hits }` 추적·`hurtPlayer` 피격 카운트·정산 내역(`gemLog.bonus`) 반영.
8. **QA · 검증 · 배포**: `qa.py`에 **V 섹션 71체크** 추가(축복 12종 데이터·효과 수치·3택 흐름·엔딩 우선 / 중간보스 16종 데이터·배치·HP바·패턴 전수·보상 / 마법사 3종 / 멀티 프레임 걷기·공격 전환 / 내 빌드·축복 도감 / 어둠 속 텔레그래프 픽셀 발광 / 이벤트 6종·저주 6종 실동작) + 기존 회귀 갱신 → **전체 872체크 PASS · 콘솔/페이지 에러 0**. `GAME.ver = '2.2.0'`, `sw.js` 캐시 `no-return-v2.2.0`, 미니앱·GitHub `main` 배포.

## v2.1.3 실플레이 수정 (캠프 방 자동 휴식 · 피의 고해소 밸런스)

v2.1.2 실플레이 후기 피드백 2건 — 캠프 방에서 모닥불 E → [불가에서 쉰다]를 눌러야 했던 번거로움 / 피의 고해소 1번보다 2번이 완전 상위 호환이라 1번을 고를 이유가 없었던 문제 — 을 반영한 수정판.

1. **캠프 방 진입 즉시 자동 휴식 (`game.js` `autoCampRest` · `enterRoom`, `ui.js` `openCampModal`)**
   - 캠프 방(`camp`)에 **진입하는 순간 자동으로 휴식이 1회 발동**한다 — `player.fear = 0` · `fearLock = false` · `torch = 100` · `buffs.panic = 0` → `healPlayer(Math.round(maxHp × campPct(12%) × candleMul()))` → `sfx('potion')` → 금빛 토스트 `캠프에서 공포를 정화하고 횃불을 지폈다` → 모닥불 `used = true` → `afterClear()`로 **3갈래 문 자동 오픈**.
   - 모닥불(`campfire`)은 조명·불길 애니메이션 연출로 그대로 남고, 모닥불 앞 `E` → **캠프 모달(코인 강화 전용 · [불가를 떠난다])**. 강제 휴식 버튼 `[불가에서 쉰다]`는 제거했고, 우하단 `[코인 강화]` 버튼으로도 언제든 강화 모달을 열 수 있다. 자동 휴식은 방 진입 1회만(모닥불 재상호작용·모달 닫힘으로 추가 회복 불가).
2. **피의 고해소 1번 ↔ 2번 밸런스 조정 — 🩸 피의 대가 (`ui.js` `openConfessionModal`, `game.js` `HEAL_CFG`)**
   - **1번 `[광기를 씻어낸다]` (안전 정화)**: 광기 0% + **HP 8% 회복** — `HEAL_CFG.confessionPurifyPct(0.08) × candleMul()` (기본 8% · 성스러운 양초 ×1.35 · 침묵의 성소 ×1.15). 기존 양초 보유 시 4%(`confessionCandlePct`) 대체.
   - **2번 `[피의 대가로 치환]` (하이리스크 도박)**: 광기 0% + 코인 `Math.round(madness × 3 × candleMul())` + 12초 피해 +15% 버프. **대가: HP 10% 희생**(`Math.max(1, player.hp - Math.round(maxHp × 0.10))` — 최소 1 HP 보장으로 즉사 없음) **& 공포 +10%**(`addFear(10)` — 공포 100% 도달 시 공황/극복 임계 자동 발동).
   - 모달 `.mStatRow`(현재 광기 / 씻어낸다 HP +8% / 치환 보상 / 치환 대가 HP −10%·공포 +10%), 설명 `<p>`, 버튼 라벨·서브텍스트, 1페이지 가이드 신설 카드 `⑥ 캠프 · 피의 고해소`(기존 진·심연 카드는 ⑦), 방 설명(`ROOMS`)까지 새 규칙 반영.
3. **검증**: `qa.py` 갱신 — 캠프 방 진입 즉시 자동 휴식(공포 0·fearLock 해제·횃불 100%·공황 해제·HP 12%·토스트·potion 효과음·모닥불 used·3갈래 문 오픈·재휴식 없음·양초/성소 보정) + 피의 고해소 1번(HP 8% 회복 — 기본/양초/성소) · 2번(HP 10% 희생·공포 +10%·코인·12초 피해 +15% 버프·최소 1 HP·공포 92%→100% 임계 자동 발동) + 모달/가이드 문구·소스 가드 → **796/796 PASS · 콘솔/페이지 에러 0**(단일 셸 명령 300초 제한 때문에 A~N 376 · O~R 326 · S 94 로 나눠 연속 실행, 합계 796 PASS). 검수 스크린샷 `shots/_qa_v213_camp_auto.png`(캠프 진입 즉시 자동 휴식·3갈래 문 오픈), `shots/_qa_v213_confession.png`(피의 고해소 모달), `shots/_qa_v213_guide.png`(가이드 ⑥). PWA 서비스 워커 캐시 `no-return-v2.1.3` · `GAME.ver 2.1.3`. 검증 체크 796개.

## v2.1.2 실플레이 수정 (무기 공격 겹침 제거 · 보스 넉백/작살 끌기 면역 · 기본 체력 150)

v2.1 실플레이 후기 피드백 2건 — "무기 공격시 여러개 겹치는거 고치고 작살 보스도 밀쳐지는더 고쳐" — 을 반영한 수정판.

1. **무기 공격 시 여러 겹 보이던 문제 수정 (`game.js` `drawPlayerWeapon`, `doAttack`, `art.js` `drawWeaponShape`)**:
   - 원인: 공격 모션(strike·recover) 중 `drawPlayerWeapon`이 **무기 완전체 잔상을 1~3개 더 그려**(`nG = 1 + Math.min(2, rarity)`, 반투명 회전 복사본) 들고 있는 무기 위에 겹쳐, 대검·할버드·레이피어 등에서 같은 무기가 2~4자루 겹쳐 보였다. 등급 2·3은 `echo` 중복 검기 호(`over: true`)까지 겹쳐 이중 참격으로 보였다.
   - 수정: 공격 중 무기 잔상(고스트) 루프를 제거하고 **들고 있는 무기는 항상 정확히 1자루만** 그린다(쌍단검만 손마다 1자루 = 2자루, `drawWeaponShape(..., { solo: true })`로 한 손에 한 자루씩). 휘두름은 팔·손 관절 회전 + 몸통 런지 + **검기 호 1개(fx slash)** 만으로 표현한다. 등급 2·3의 중복 `echo` 검기 호 제거로 한 번 베기 = 검기 1개, 검기 지속시간 ≤ 공격 주기라 연속 공격에도 호가 겹치지 않는다.
2. **보스가 밀려나거나 끌려오던 문제 수정 (`game.js` `damageEnemy` · `updateEnemies` · `updateProjectiles`)**:
   - 원인: `damageEnemy`가 보스에게도 넉백 저항 0.12를 적용(`e.boss ? 0.12`)해 모든 타격이 보스를 조금씩 밀었고, 작살창의 `pull`(170×3 = 510)은 `!e.boss` 조건 없이 보스에게도 적용돼 보스를 앞으로 크게 밀쳐냈다.
   - 수정: 보스는 **일반 무기·스킬·작살 등 어떤 경로로도 넉백/끌기 없음** — `damageEnemy` 넉백 `!e.boss`, `updateEnemies` 물리 갱신에서 보스 `kbx/kby` 항상 0 고정, 작살 `pull` `!e.boss`. 보스 체력은 정상 감소하며 엘리트(50% 저항)·일반 몹 넉백은 그대로.
3. **플레이어 기본 체력 100 → 150**: `maxHp = PLAYER_BASE_HP(150) + stats.VIT×10` (`data.js` `PLAYER_BASE_HP`, `game.js` `startRun`). 인런 생명(VIT) 강화 +5·살점 인장 +12·물약 15% 등 추가 HP 누적·회복 계산은 그대로. 
4. **검증**: `qa.py`에 S13 회귀 10체크 + S14 기본 체력 150(12직업 전수·VIT 누적) 3체크 추가(보스 4종 넉백 면역·일반 몹 대조군·실제 작살창→보스 타격 위치 변화 0px·18종×4등급 공격 5구간 무기 드로우 1회(쌍단검 2)·검기 1개·연속 공격 비겹침·소스 가드) → **762/762 PASS · 콘솔/페이지 에러 0**. 검수 스크린샷 `shots/_qa_v211_attack_single.png`(대검 영웅 등급 휘두름 — 1자루+검기 1개), `shots/_qa_v211_harpoon_boss.png`(작살창 → 사슬 집행자 타격, 보스 밀림 없음). PWA 서비스 워커 캐시 `no-return-v2.1.2` · `GAME.ver 2.1.2`. 검증 체크 762개.

## v2.1 밸런스·스탯·UI 개편 (12종 수정 + 추가 확정)

1. **잠긴 캐릭터 미리보기 (로비)**: 잠긴 직업 타일을 클릭하면 해금 모달 없이 **미리보기 선택** 상태가 되어 고유 스킬(Q) 이름·설명·아이콘과 **기본 능력치 8pt 배분**을 먼저 확인할 수 있다. 해금 전에는 출격 버튼 대신 **[200 GEM 해금]** 버튼이 표시되고, 누르면 바로 구매·해금된다.
2. **스탯·레벨업 체계 개편**: 12직업 기본 능력치 총합 5pt → **8pt** 재분배, 로비 기본 자유 포인트 3 → **2pt**, 최대 스탯 칸 MAX 7 → **10칸**, 최대 레벨 **Lv.10**(비용 30→50→80→120→170→230→300→380→470 GEM, 기존보다 완화), 인런 코인 강화도 최대 10칸. 구버전 세이브는 로드/클라우드 병합 시 새 예산·상한으로 자동 정규화.
3. **인런 코인 스탯 강화 1/2 효율**: 근력 +3%, 공속 +2.5%·이동 +1%, 생명 +5, 탐욕 치명 +1.5%·코인 +3%, 정신 저항 +3% (로비 스탯의 정확히 절반).
4. **레벨업 고유 스킬(Q) 성장**: 레벨당 피해·효과 계수 **+7%**(Lv.10 ×1.63) · 쿨타임 **-3.5%**(Lv.10 ×0.685, 최소 60%). 로비 스킬 설명·툴팁·가이드에 수치 표시.
5. **근접 공격 투사체 상쇄 (⚔️ A안)**: 근접 스윙 판정 섹터 안의 적 탄을 베어낸다 — 스윙당 상한 **무거운 무기(대검·도살도·도끼·철퇴) 3발·내구도 2씩 / 할버드·채찍 2발·1 / 쌍단검·레이피어 1발·1**. 잡몹 일반 탄 1~2타, 엘리트·저주받은 자 탄 2~3타(피격 시 작아지고 금 가는 피드백 + 스파크 + `parry` 효과음 + `PARRY!`), **보스 탄막·광선(beam)·보스 거대 탄은 상쇄 불가**.
6. **생존 랭킹 유저당 최고 기록 1건**: 로컬 `no-return-rankings-v1`은 기존 중복 기록을 최고 1건만 남기도록 자동 정리, 서버 `no_return_rankings`도 같은 계정·유저명 중복 행을 표시에서 1건으로 합치고 갱신은 최고 행 PATCH(중복 POST 없음).
7. **공포 100% 자동 발동**: 40코인 억누르기 모달 제거. 광기처럼 **골드 해결 불가**, 100% 도달 순간 즉시 0% 초기화 + 75% 공황 / 25% 극복 자동 발동(정신 스탯·휘장 보정 유지). **광기 임계점 기본 확률은 50:50(광폭 50% / 무너짐 50%)**으로 조정(정신 스탯이 높을수록 무너짐↓).
8. **18종 무기 전체 밸런스**: 화염방사기(cd 0.18s·탄창 12·재장전 1.7s·버스트 27.8/지속 15.5 DPS)와 레이피어(cd 0.42s·사거리 104·각 0.42rad) 너프, 쌍단검 0.30s·대검 0.78s·도살도 0.62s·도끼 0.75s·철퇴 0.82s·할버드 0.68s·채찍 0.50s로 근접 공속 묵직화 + 단발 피해·넉백 보정(근접 6종 DPS 46~53 균형). 샷건(6펠릿·탄창 3·사거리 320)·머스켓(52딜·0.8s·재장전 1.1s)·석궁(탄창 4)·대검~채찍·마도서·타로·투척도끼·해골지팡이 상향. 공속 하한선 0.16s.
9. **보호막(실드)**: 최대치 **90**(SHIELD_MAX), 룬 성물(소모품) 1개당 충전량 **10**(SHIELD_CHARGE). 12초 만료 제거 — 부서질 때까지 유지, HUD `보호막 x/90` 표시.
10. **무기 스왑 슬롯 확대**: PC 96×106 · 컴팩트 70×80, 터치 SWAP 버튼 58×58.
11. **투척 도끼 등급·저주 외형**: 날아가는 투척 도끼가 현재 무기의 등급별 진화 외형(일반/희귀/영웅/심연)과 저주 오라(광기 보라·횃불 주황·탐욕 금빛)를 그대로 반영해 회전.
12. **HUD Q 스킬 버튼**: 직업별 고유 스킬 아이콘 + 짧은 스킬 이름(단두대·지뢰·속죄가시…)을 PC·터치 버튼에 표시, 쿨타임 숫자와 겹치지 않게 배치.
13. **무기 스왑 뒤에서 이어 장전**: 슬롯 1·2가 독립된 `ammo`/`reloadT`/`reloadMax`를 가지며, 스왑해도 원래 무기 장전이 백그라운드에서 계속된다(스왑 캔슬·즉시 만탄 불가). 비활성 슬롯에 `뒤에서 장전 x.xs` + 진행 바 표시.
14. **걷기 모션 톤다운 · 횃불 빛 안정화**: 발 들림·보폭·상체 bob·기울기·무기 흔들림을 절반 이하로 낮추고, 플레이어 시야 원은 고정 반경(밝기만 은은한 호흡), 벽 횃불·모닥불·보스/엘리트 광원의 빠른 고주파 흔들림을 제거해 미세·저주파 숨쉬기만 남겼다.
15. **보스 방 하강 계단 (수동 하강)**: 보스 격파 직후 자동 전환 모달이 뜨지 않고 방 위쪽 중앙에 **둥근 룬 나선형 돌계단** 스프라이트(`GFX.stairs`, images 생성 → 크로마키 → WebP, 굵은 먹선·셀 음영)가 열린다. 보상·인런 코인 강화를 여유 있게 마친 뒤 계단 앞에서 근접 안내(`다음 층으로 내려가기 · 되돌아갈 수 없음`)가 뜨면 `E`(상호작용)로 내려간다. 4층 보스(심연 해금 이후)는 **[안전 귀환 출구]**(`GFX.exit_gate` 고딕 아치)와 **[5층 진·심연 하강 계단]**(`GFX.stairs_abyss` 보랏빛 룬) 2개가 열려 직접 걸어가 선택한다(최종 8층은 진 엔딩 정산). 보스 방 벽 등불은 보스전 중 소등 상태(그을린 쇠등잔 실루엣)로 있다가 보스를 처치하는 순간 불티와 함께 점화(약 0.9초)되며 계단이 열린다.

## v2.0 대확장 (5~8층 [진·심연] · 층별 몹·함정 · 무거운 관절 모션 · 생존 랭킹 · 무기 18종 도감 · 1페이지 가이드)

### 1) 1~4층 리뉴얼 + 5~8층 [진·심연] 수직 하강
- **층 구성 (8층)**
  | 층 | 이름 | 잡몹 2종 | 전용 엘리트 | 환경/함정 | 보스 |
  |---|---|---|---|---|---|
  | 1 | 잊힌 납골당 | 뼈 병사 · 묘지 망령 | 저주받은 관지기 | 바닥 가시 함정 | 사슬 집행자 |
  | 2 | 역병 하수구 | 구울 · 산성 구더기 | 역병 종기 괴수 | 독안개 파티클 · 산성 독웅덩이 | 역병 살덩이 군주 |
  | 3 | 피의 광신전 | 피의 광신도 · 촛대 광신자 | 살점폭발 사냥개 | 핏빛 재 · 저주 핏빛 룬 | 심연의 눈알 거수 |
  | 4 | 공허의 왕좌 | 살덩이 거인 · 저주 동전망령 | 황금 가시 집행자 | 공허 균열 | 동전의 공허왕 |
  | 5 | 침수된 철제 감옥 | 익사한 사슬 기괴체 · 창백한 따개비 거머리 | 닻 박힌 심해 잠수부 | 물속 가시 철창 | 익사한 사슬 망령 |
  | 6 | 피부 벗겨진 카타콤 | 혈거머리 · 피부 벗겨진 상체 기괴체 | 매달린 살점 합창단 | 진자 도끼·피구덩이 | 비명 지르는 살점 덩어리 |
  | 7 | 철의 고문 제단 | 철가시 고행자 · 녹슨 톱니 인형 | 비명 지르는 아이언 메이든 바퀴 | 고문 가시·톱니 바닥 | 생체 고문 세라핌 |
  | 8 | 공허의 밑바닥 | 공허의 망령 · 얼굴 없는 균열 추적자 | 심연의 종 선구자 | 심연 소용돌이 중력 균열 | 공허의 소멸자 |
- **해금 구조**: 4층 「동전의 공허왕」 첫 처치 시 `save.abyssUnlocked = true`로 **[진·심연] 영구 해금**. 이후 판부터 4층 보스 처치 시 **[안전 귀환(정산)] / [5층 진·심연 강행]** 선택 모달. 8층 최종 보스 「공허의 소멸자」 격파 시 **진 엔딩**.
- **층별 환경 함정**: 방마다 2~5개, `잠김 → 예고(warn) → 발동(active, 1회 피해·공포·끌어당김)` 주기. 8종 고유 연출(가시·산성 웅덩이·핏빛 룬·공허 균열·가시 철창·진자 도끼·톱니 바닥·중력 소용돌이) + 층별 앰비언트 파티클(독안개·핏빛 재·금빛 재·물결·불티·공허 안개) + 바닥 톤(심해 청록·크림슨·녹슨 호박·칠흑 자줏빛).
- **신규 아트 25종** (`images` CLI 먹선+셀음영 → 크로마키 → WebP data URI): 1~4층 신규 몹·엘리트 9종 + 5~8층 몹 8·엘리트 4·보스 4종. 5~8층 보스 패턴: 익사한 사슬 망령(흑수 부챗살·갈고리 끌기·익사 소용돌이·사슬 폭풍·광폭 소환) / 비명 지르는 살점 덩어리(비명 충격파 고리 2겹·살점 파도·육편 소환·대강타+살점 웅덩이) / 생체 고문 세라핌(칼날 날개 부챗살·핏빛 후광·톱니 돌진·고문의 못 3연) / 공허의 소멸자(소멸 탄막 24+나선·중력 붕괴·소멸 광선 5줄기·공허의 손아귀·광폭 빛 삼킴).

### 2) 캐릭터 묵직한 3박자 걷기 & 무게감 있는 무기 관절 모션 (촐싹 금지)
- **걷기**: 왼발 딛기(beat 0) → 체중 이동(beat 1, 몸이 가라앉음) → 오른발 끌며 내딛기(beat 2) 3박자 저주파 보행(기본 속도에서 1사이클 ≈ 1.0초). 다리·발 오버레이(`drawPlayerLegs`)가 번갈아 들어올려지고 앞뒤로 내딛으며, 발 딛을 때마다 **층별 발자국 자국**(1층 먼지·2/5층 물결·3/6층 핏자국·4층 금빛 재·7층 쇠재·8층 공허 자국)이 바닥에 남는다.
- **공격**: `playerAtkPhase` 3단계 타임라인 — **뒤로 젖힘(windup) → 휘두름(strike, 몸 실림+전진) → 회수(recover)**. 무기 쥔 팔·손 관절 레이어(`drawWeaponArm`)가 어깨→팔꿈치→손목을 잇고, 궤적 잔상이 무게를 받친다.
- **무기 교체 그립/자세 (18종)**: 12직업 스프라이트를 **무기 없는 버전**으로 다시 뽑아(hand/무기 레이어 분리) 교체한 무기가 항상 새 모양·새 자세로 보인다. `WEAPON_POSE` — 대검·도살도·도끼·철퇴 **어깨걸침/낮은 양손(heavy)**, 쌍단검 **낮은 쌍수(twin, 보조손 역수 단검)**, 리볼버·샷건·머스켓·석궁·화염방사기 **조준 사격(gun)**, 할버드·작살창·채찍·지팡이·레이피어 **긴 자루 대각선 파지(pole)**, 투척도끼·마도서·타로 **한 손 응용(cast)**.

### 3) 🏆 생존 랭킹 (로컬 + Supabase `public.no_return_rankings`)
- 로비 상단 **`🏆 생존 랭킹`** 모달: 순위·유저명·직업·최고 도달 층/방·결과/원인·처치·시너지·날짜. 사망·승리·안전 귀환 시 로컬(`localStorage['no-return-rankings-v1']`)에 즉시 저장하고, 로그인 상태면 서버에 업서트(내 최고 기록보다 좋을 때만 POST/PATCH).
- 서버 표가 없거나(404/401) 권한이 없어도 **로컬 기록은 항상 표시**되고 상단에 `⚠️ 서버 랭킹 표 준비 필요` 안내만 뜬다 — 게임은 절대 멈추지 않는다.
- Supabase SQL Editor에서 실행할 SQL:
```sql
create table if not exists public.no_return_rankings (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete set null,
  username text,
  job_id text,
  best_floor int not null default 1,
  best_depth int not null default 1,
  cleared boolean not null default false,
  cause text,
  kills int not null default 0,
  updated_at timestamptz not null default now()
);
alter table public.no_return_rankings enable row level security;
create policy "nr rankings public read" on public.no_return_rankings for select using (true);
create policy "nr rankings self insert" on public.no_return_rankings for insert with check (auth.uid() = user_id);
create policy "nr rankings self update" on public.no_return_rankings for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
grant select on public.no_return_rankings to anon, authenticated;
grant insert, update on public.no_return_rankings to authenticated;
notify pgrst, 'reload schema';
```

### 4) 📖 게임 가이드 + 무기 18종 도감
- 로비 헤더 **`📖 게임 가이드`** — 1페이지 고딕 룰 카드(3갈래 문·퇴로 봉쇄 / 횃불 & 어둠의 추적자 / 공포 vs 광기 75:25 / 비전투 코인 강화 & 젬 영구 성장 / 4층 정복 → 5~8층 [진·심연] 해금 / 조작).
- 도감 3탭: **유물 / 시너지 / 무기 18종** — 무기 탭은 근·중·원 6/6/6 분류, 다크 아이콘·피해/주기/사거리/탄창·관통·유도 등 스탯·특성 표시.
- PWA 서비스 워커 캐시 `no-return-v2.0.0`으로 갱신.

## v1.3 업데이트 (실플레이 피드백 · 밸런스 · 시너지 10종)

### 1) 광기 · 공포 — 임계 발동 즉시 0% 초기화 + 지속 중 축적 차단
- 광기 100% 도달 순간 `madness = 0`으로 즉시 초기화하고 광폭(14초·시너지 시 +1.5초)/무너짐(10초)이 발동한다. 지속 중에는 `addMadness`가 차단되어 게이지가 다시 차오르지 않는다. 종료 시에도 한 번 더 0%로 확정하고 **안정 유예 6초**(`madGrace`, HUD `광기 안정` 칩) 동안 축적을 막는다.
- 공포 임계점(100%)도 공황/극복 발동 순간 `fear = 0` 즉시 초기화 + 지속 중 `addFear` 차단(코인 40 억누르기 선택지는 기존대로 공포 -55).
- 광기 상승량 전면 하향: 저주 무기 `광기 각인` 1.5→**0.5**/공격, 연속 처치 1.5×(streak−1)→**0.5×, 최대 +2.0**, 단두대 처형 처치 +5→**+2**, 저주받은 동전 피격 +2→**+1**, 피의 타로 공포 카드 +4→**+2**.

### 2) 근접 스윙 검기 — 무기 궤적을 따라 쓸려 나가는 초승달 호
- 휘두르는 근접 7종(greatsword·cleaver·twin·axe·rapier·whip·halberd)의 검기를 방사형 핏빛 폭발에서 **판정 섹터 외곽에 붙은 초승달 브러시 호(arc slash)**로 전면 교체. 원본 `fx_brush_slash` 붓결을 (각도,두께) 좌표로 재샘플링해 안쪽 빗살·먹선 외곽·핏빛 절단면·끝단 테이퍼를 가진다.
- 공격마다 **좌→우 / 우→좌 교대 스윙**(`swingDir`)을 하고, 검기 호도 같은 방향으로 시작(−A)→끝(+A)까지 `swingDur`에 맞춰 진행하며 남는다. 판정 섹터(반지름 `range`·±`arc/2`) 1:1 외곽은 그대로 유지(잉크 외곽 최대반지름 1.00·rimCoverage 1.0).
- 둔기(`blunt`, 가시 철퇴)만 내려찍기/충격파(방사형 + 균열) 스타일을 유지한다.

### 3) 회복량 전반 하향(하드코어)
- **심장 플라스크(물약) 최대 HP 28% → 15%**, 캠프 휴식 25% → **12%**, 핏빛 성배 8처치당 HP 3 → **10처치당 HP 2**, 단두대 처형 처치 회복 4 → **2**, 고해소 정화(양초) 8% → **4%**, 부러진 수의 부활 40% → **30%**, 살점 인장 최대 HP 18 → **12**. `HEAL_CFG`로 일원화했고 설명 문구·UI에도 반영.

### 4) 🔊 Web Audio 다크 절차적 효과음 + 음소거 토글
- 외부 오디오 파일 0 — `AudioContext` 오실레이터/필터드 노이즈 합성 **23종**: `swing`(검기 스윙) · `slam`(둔기 내려찍기) · `gun`/`crossbow`/`flame`/`cast`/`throw` · `hit`/`hurt` · `roll` · `coin`/`gem`/`potion`/`relic`/`chest` · `fear`/`madness`/`frenzy`/`collapse` · `bell`(보스 등장 저음 종) · `elite` · `door` · `click`.
- 첫 사용자 제스처(pointerdown·touchstart·keydown)에서 `AudioContext.resume()` 자동 호출. 로비 헤더(**🔊 효과음**)와 전투 HUD 우상단(**🔊/🔇**)에 음소거 토글을 추가했고 상태는 `localStorage['no-return-mute-v1']`에 저장된다.

### 5) 👹 저주받은 엘리트(중간보스) 몹 난입
- 일반 전투 방에 층별 확률(1층 **18%** → 2층 30% → 3층 42% → 4층 54%)로 난입, 3층부터 최대 **2마리**.
- 일반 몹 대비 크기 **1.35배**·HP **2.6배**·공격력 **1.35배**, 붉은/보라 먹선 오라 + 어둠 속 오라 노출, 머리 위 `[저주받은]`·`[피에 굶주린]`·`[썩어가는]`·`[심연에 물든]` 접두어 이름 + 황금 다이아 표식, 핑크 HP 바.
- 특수 패턴: **저주 돌진**(예고 후 4.2배속 돌진 타격) 또는 **5갈래 저주 탄막**. 처치 시 코인 **3.2배** + 75% 무기(보너스 등급) · 55% 유물 · 80% 심장 드랍.

### 6) 💠 확정 유물 시너지 10종 + 시너지 도감 + 인런 유물 확인
| 시너지 | 조합 유물 | 효과 |
|---|---|---|
| 🩸 피의 성배 의식 | 핏빛 성배 + 핏방울 반지 | 출혈 피해 +35%, 8킬마다 HP +1 추가 회복 |
| 🕯️ 꺼지지 않는 등불 | 망자의 등불 + 꺼져가는 심지 | 어둠 속 적 피해 +20%, 어둠의 추적자 출현 지연 (횃불 소모 +10%) |
| ⛓️ 광인의 서약 | 광인의 가면 + 저주받은 동전 | 광폭 지속 +1.5초, 공속 +15% (받는 피해 +15%) |
| 🛡️ 강철의 수의 | 강철 성물함 + 부러진 수의 | 층당 1회 피격 피해 50% 감쇠 |
| 🎯 사냥꾼의 눈과 총열 | 사냥꾼의 눈 + 저격수의 렌즈 | 치명타 시 주변 25% 핏빛 파열, 탄속 +15% |
| 🪙 망자의 황금률 | 탐욕의 주사위 + 탐욕의 이빨 | 코인 +15%, 보스 처치 시 젬 +1, 유해 회수 시 공포 -5 |
| 🔪 처형인의 대못 | 처형인의 손톱 + 피 묻은 못 | 근접 치명타 시 1.5초 출혈 + 처치 시 구르기 쿨 -0.4초 |
| ⚡ 가벼운 톱니날개 | 이중 톱니 + 까마귀 깃털 | 구르기 직후 1.5초간 공속 +25% (구르기 쿨 +10%) |
| 💀 망령의 부서진 거울 | 굶은 손아귀 + 거울 조각 | 시체 폭발 반경 +25%, 피격 반사 피해 +6 |
| 🕯️ 침묵의 성소 | 뼈 부적 + 성스러운 양초 | 공포 50% 이상일 때 이동속도 +10%, 캠프·고해소 정화량 +15% |
- 발동 시 토스트·링 이펙트·`시너지 · {이름}` 텍스트 + HUD **시너지 인장 배지**(`#synRow`). 발동 기록은 `save.synergies`에 영구 저장되고 클라우드 병합(`sbMergeSaves`)도 합집합으로 병합·정규화한다.
- **도감**: 유물 도감 카드에 해금된 유물은 이름+효과가 바로 보이고(미발견만 `???` 블라인드), **시너지 도감 탭(0/10)** 은 미발동 시너지를 `??? + ???` 블라인드로, 발동한 시너지는 이름·조합 유물 2종·효과를 영구 표시한다.
- **인런 유물 확인**: HUD 우하단 `유물 확인` 버튼(또는 유물 아이콘 탭/클릭) → 활성 시너지 + 보유 유물 이름·아이콘·정확한 효과 모달. 유물 목록에 마우스를 올리면 미니 패널이 바로 뜬다. 유물 픽업 모달도 아는 유물은 이름+효과 즉시 표시.
- PWA 서비스 워커 캐시 `no-return-v1.3.0`으로 갱신.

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

세이브는 `localStorage`(`no-return-save-v1`)에 영구 저장됩니다(발동한 시너지 `synergies` 포함).

## 구현된 확정 사양 요약

- **화풍 & 시점**: 굵은 먹선 + 2D 셀 음영, 45도 탑다운 쿼터뷰 고딕 석조 방, 2등신 SD 생존자 vs 기괴한 몬스터·보스. 어둠은 실제로 몬스터를 가리고 횃불 광원 밖은 붉은 눈빛만 보임.
- **로비**: 12직업 그리드(집행관 해금, 나머지 200 GEM · 잠긴 직업은 미리보기 후 [200 GEM 해금]), 5축 스탯 `STR/SPD/VIT/GREED/SANITY` **MAX 10** · **기본 8pt(직업별)+자유 2pt** · **Lv.1~10** 젬 레벨업(30→50→80→120→170→230→300→380→470) · 레벨업 시 고유 스킬(Q) 계수 +7%·쿨 -3.5% · 무료 RESET · 유물 도감 31종(??? 블라인드).
- **생존**: 자동회복 없음, 순수 HP + 심장 플라스크·캠프 회복, 룬 성물(소모품) = **보호막 +10 충전(최대 90)**, 근접 스윙으로 적 탄 상쇄(무거운 3발·내구도 2 / 중거리 2발 / 빠른 1발 · 보스 탄막·광선 불가), **첫 번째 무기 스왑(탭/교체)은 슬롯별 독립 탄창·뒤에서 이어 장전**.
- **공포/광기**: 둘 다 100% 도달 순간 **자동 발동 · 골드 해결 불가**, 즉시 0% 초기화. 공포 100% → 75% 공황 / 25% 극복(정신 스탯·성자의 휘장). 광기 100% → **50% 광폭 / 50% 무너짐**(정신 스탯이 높을수록 무너짐↓).
- **던전 & 3갈래 문**: 방 클리어 → 3갈래 문(전투/보물·무기/캠프/피의 고해소/젬 추출 제단/공허 균열), 문 앞 인월드 안내 패널 → `E` → 「넘어가면 더 이상 돌아올 수 없다」 경고 모달 → 확정 시 이동·뒤쪽 문 봉쇄. 인런 코인 강화는 전투 중 `COMBAT LOCKED`.
- **무기**: 18종 무기 유형 × 4등급(일반 철→희귀 은→영웅 핏빛→심연 보라) × 저주 인장, 2슬롯 독립 탄창·장전(스왑해도 백그라운드 장전 계속)·3열 스펙 비교, v2.1 전면 밸런스(근접 공속 하한 0.16s).
- **사망/유해/젬**: 사망 시 코인 100:1 환전, 유해 남기기·다음 판 회수, 1-1 리셋. 젬: 보스 10/20/35/60 + 공허 균열 8~15 + 젬 제단 300코인→10 + 코인 환전.

## 🔐 계정 · 클라우드 저장 (Supabase)
- 로비 상단 **`☁ 로그인 / 계정 저장`** 버튼 → 로그인/회원가입 모달(기존 굳은 피·녹슨 철판 고딕 프레임). 로그인 후에는 **`👤 {아이디} · 동기화됨`** 배지 + 계정 모달(수동 동기화/로그아웃).
- 마나 던전과 **같은 Supabase 프로젝트·같은 아이디 규격** — 아이디는 `{id}@mana.dungeon.app`으로 매핑되며(이메일 직접 입력도 가능), 마나 던전 계정으로 그대로 로그인된다. 세션은 `localStorage['noReturn.sb.v1']`, 만료 시 `refresh_token` 자동 갱신(동시 호출 1회 공유).
- 저장은 전용 표 **`public.no_return_saves`**(`user_id uuid PK`, `username`, `save jsonb`, `updated_at`)만 사용 — 마나 던전 `player_saves`는 건드리지 않는다.
- 로그인·저장 시 **안전 병합**: 젬·총젬·`runs`/`kills`/`bestFloor`/`bestDepth`는 max(합산 충돌 없음), 해금 직업·유물 도감(`codex`)은 합집합, 직업 레벨은 max(배분은 레벨 높은 쪽, 동률이면 최신 `updated_at`), 유해는 층별 최대 코인. 빈/0 세이브가 로컬을 덮어쓰지 않는다.
- 자동 저장: 로비 스탯·해금·레벨업 변경(디바운스), 1-1 출정·방 이동·보스 처치·사망/승리 정산(즉시), `visibilitychange(hidden)`/`pagehide` 시 keepalive 백업. 로그아웃해도 로컬 플레이·기존 세이브는 그대로.
- Supabase 표 준비 SQL(사용자 실행 — 클라우드 세이브용 `no_return_saves`, 랭킹용 `no_return_rankings`는 위 v2.0 섹션 참고):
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

추가(v2.0): `_qa_boss5.png`(익사한 사슬 망령), `_qa_boss8.png`(공허의 소멸자), `_qa_abyss_choice.png`([진·심연] 선택 모달), `_qa_victory_abyss.png`(진 엔딩), `_qa_rankings.png`(생존 랭킹), `_qa_codex_weapons.png`(무기 18종 도감), `_qa_guide.png`(게임 가이드), `_qa_walk_heavy.png`·`_qa_attack_swing.png`·`_qa_weapon_pose_*.png`(3박자 걷기·공격 스윙·무기 자세), `_qa_rankings_mobile.png`·`_qa_guide_mobile.png`.

추가(v2.1.1): `_qa_v211_attack_single.png`(대검 영웅 등급 휘두름 — 무기 1자루+검기 1개), `_qa_v211_harpoon_boss.png`(작살창 보스 타격).

추가(v2.2): `_qa_v22_blessing.png`(보스의 축복 3택 모달), `_qa_v22_miniboss.png`·`_qa_v22_miniboss_door.png`(중간보스 MINIBOSS 철제 HP바·단일 문), `_qa_v22_mages.png`(다크 마법사 3종), `_qa_v22_build.png`([내 빌드] 통합 창), `_qa_v22_telegraph.png`(칠흑 어둠 속 붉은 텔레그래프), `_qa_v22_event.png`·`_qa_v22_event_modal.png`(기묘 이벤트), `_qa_v22_motion_walk.png`·`_qa_v22_motion_atk.png`(멀티 프레임 걷기·공격).

추가(v2.1.3): `_qa_v213_camp_auto.png`(캠프 방 진입 즉시 자동 휴식 — 토스트·HP 12% 회복·3갈래 문 오픈), `_qa_v213_confession.png`(피의 고해소 모달 — 1번 HP 8% 회복 / 2번 대가 HP −10%·공포 +10%), `_qa_v213_guide.png`(1페이지 가이드 ⑥ 캠프·피의 고해소).

추가: `_qa_sword_swing_fx.png`(v1.3 대검 스윙 초승달 검기 호 — 실제 전투), `_qa_cursed_elite.png`(저주받은 엘리트 오라·접두어 표식), `_qa_relic_quick.png`(인런 보유 유물·활성 시너지 모달), `_qa_codex_synergy.png`(시너지 도감 블라인드), `_qa_boss3_veil.png`(암흑 장막), `_qa_boss3_laser.png`(레이저 빔), `_qa_boss4_ring.png`(황금 가시 충격파), `_qa_victory.png`(최종 엔딩 정산), `_qa_slash_fx.png`, `_qa_roll_ghost.png`, `_qa_scroll_lobby_panel.png`, `_qa_login_portrait.png`, 모바일·모달 스샷 다수.

## 개발 · 검증

```
src/shell.html, style.css, ui.css, assets.js, data.js, ornaments.js, art.js, game.js, cloud.js, ui.js
  → python3 build.py → index.html   (단일 파일로 합쳐짐)
cp index.html ../no-return-mini/index.html

# v2.2 아트 재생성(선택) — 중간보스 16종·마법사 3종
python3 tools/gen_v22.py        # images CLI + PIL 크로마키 → art_src/v22/*.webp
# v2.2.1 12직업 로비 일치 4×2 8프레임 시트 (hero --edit 기반) → art_src/v221/sheet_*.webp
python3 tools/gen_sheets_v221.py --bases --gen      # images --edit 생성(캐시 있으면 skip)
python3 tools/gen_sheets_v221.py --force            # 크로마키·정렬·WebP 재빌드
# v2.3.0 12직업 24프레임(걷기 12+공격 12) + 집행관 계열 시트 → art_src/v24/sheet24_*.webp · atk12_exec_*.webp
python3 tools/gen_sheets_v24.py            # work/murim-shots 6×2 원본 → 크로마키·정렬→ 패킹 (art_src/v24)
python3 tools/measure_hand_anchor.py       # 패킹된 시트에서 24프레임 손 좌표 실측 → _anchors_auto.json (수동 보정 포함)
python3 tools/probe_v230.py shots_v230 exec:greatsword   # 육안 검수용 6×4 몽타주 캡처
# v2.3.1 고퀄 무기 스프라이트 18종 → art_src/v231/w_<type>.webp (320px WebP)
python3 tools/gen_weapons_v231.py --workers=5   # images CLI 생성 → 초록 크로마키 → 고립 크롭 → WebP (raw 캐시 있으면 재사용)
python3 tools/gallery_v231.py shots/_gallery_v231_idle.png idle   # 18종 육안 검수 갤러리(idle|pose|aim)
# v2.3.2 '손+무기' 일체형 파츠 18종 → art_src/v232/hw_<type>.webp (320px WebP, w_ 기반 --edit)
python3 tools/gen_hw_v232.py --workers=4        # images CLI --edit(초록 캔버스 베이스) → 초록 크로마키 → 고립 크롭 → WebP + 손목 정리
# v2.3.3 손목 정리(아래팔·커프스 컷 + 먹선 마감) → art_src/v232/hw_<type>.webp 덮어쓰기(원본은 art_src/v232/v232_orig/ 백업)
python3 tools/trim_hw_v233.py                   # TRIM_WRIST 18종 손목 선 컷 → 단면 먹선 → 티끌 제거 → WebP
python3 tools/pack_assets.py    # art_src/**/*.webp → src/assets.js (v231·v232 포함)
python3 tools/probe_v233.py shots/_v233_probe exec:greatsword exec:flamer:no:0.5   # v2.3.3 인게임 육안 검수 클립
# v2.3.4 한 손 파지 통일 — 양손 11종 hw_<type>.webp 에서 두 번째 손 제거·w_ 자루 복원 (v2.3.3 원본은 art_src/v232/v233_bak/ 백업)
python3 tools/clean_hw_v234.py                  # 보조 손 rect 안 손 픽셀 제거 → 정렬 w_ 로 자루·총열 복원 → WebP(pack_assets 필수)
python3 tools/pack_assets.py && python3 build.py
# QA 분할 실행: ./run_qa.sh tools/qa_split.py p1 (A~N) · p2 (O~R) · p3r (R+S) · pv (v2.2 V) · pw (W) · px (X) · py (v2.3.0 Y) · pz (v2.3.2 Z) · paa (v2.3.3 AA) · pab (v2.3.4 AB) · … · pam (AM) · pan (AN) · pao (v2.6.1 AO) · pap (v2.6.2 AP) · paq (v2.6.3 AQ) · par (v2.6.4 AR) · pas (v2.6.5 AS)

# 아트 재생성 (선택) — v5 보스·이펙트
python3 tools/gen_v5.py <name...>     # images CLI + PIL 크로마키 → art_src/v5/*.webp
python3 tools/pack_assets.py          # art_src/**/*.webp → src/assets.js (data URI)
```

- `qa.py`: Playwright(헤드리스 Chromium) 자동 검증 **1,436 체크 PASS (27파트) · 콘솔/페이지 에러 0** — v2.6.5 AS 9 · v2.6.4 AR 9 · v2.6.3 AQ 9 · v2.6.2 AP 10 · v2.6.1 AO 9 · v2.6.0 AN 12 · AM 18 · AL 10 · AK 14 · AJ 26 · AI 22 · AH 38 · AG 59 · AF 56 · AE 12 · AD 53 · AC 57 · AB 47 · AA 14 · Z 23 · Y 29 · X 58 · W 9 · V 71 · S(p3) 44 · p1(A~N) 380 · p2(O~R) 338. 분할 실행: `./run_qa.sh tools/qa_split.py p1 p2 p3 pv pw px py pz paa pab pac pad pae paf pag pah pai paj pak pal pam pan pao pap paq par pas`.
- 실행: `./run_qa.sh qa.py` (이 워크스페이스의 로컬 Chromium 라이브러리 경로를 잡아 주는 래퍼), 로그 `qa_last.log`.
- GitHub Pages: `rule0504/no-return` `main` 브랜치 루트(`/`)에서 배포.
