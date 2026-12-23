/* ============================================================
   돌이킬 수 없는 길 (NO RETURN) — data.js
   ============================================================ */
'use strict';
const GAME = { ko: '돌이킬 수 없는 길', en: 'NO RETURN', ver: '2.6.5' };

/* ---------------- 8 floors (1~4층 리뉴얼 + 5~8층 [진·심연]) ---------------- */
const FLOORS = {
  1: { ko: '잊힌 납골당', en: 'FORGOTTEN OSSUARY', rooms: [6, 7], tag: '#f2e2c2' },
  2: { ko: '역병 하수구', en: 'PLAGUE SEWER', rooms: [6, 7], tag: '#c8e0a0' },
  3: { ko: '피의 광신전', en: 'BLOOD TEMPLE', rooms: [8, 10], tag: '#ff9a8a' },
  4: { ko: '공허의 왕좌', en: 'VOID THRONE', rooms: [10, 12], tag: '#ffd76b' },
  5: { ko: '침수된 철제 감옥', en: 'DROWNED IRON VAULT', rooms: [10, 12], tag: '#6fd6c8' },
  6: { ko: '피부 벗겨진 카타콤', en: 'FLAYED CATACOMBS', rooms: [10, 12], tag: '#e0503a' },
  7: { ko: '철의 고문 제단', en: 'IRON TORTURE CHANCEL', rooms: [11, 13], tag: '#d99a4a' },
  8: { ko: '공허의 밑바닥', en: 'THE VOID ABYSSUM', rooms: [11, 13], tag: '#b48bff' }
};
/* v2.0 [진·심연] 해금 구조 — 4층 보스를 1회 이상 처치하면 영구 해금 */
const ABYSS_CFG = { unlockFloor: 4, floors: [5, 6, 7, 8], firstFloor: 5 };
const SAVE_KEY = 'no-return-save-v1';

const ST = ['STR', 'SPD', 'VIT', 'GREED', 'SANITY'];
const ST_KO = { STR: '근력', SPD: '공속', VIT: '생명', GREED: '탐욕', SANITY: '정신' };
const ST_DESC = {
  STR: '피해 +6%',
  SPD: '공격속도 +5% · 이동 +2%',
  VIT: '최대 HP +20 · 받는 피해 -2%',
  GREED: '치명 +3% · 코인 +6%',
  SANITY: '공포·광기 저항 +6% · 극복 +2% · Q 스킬 피해 +4% · Q 쿨타임 -2%'
};
/* v2.1 스탯·레벨업 체계 — 최대 스탯 칸 10, 로비 기본 자유 포인트 2, 최대 Lv.10 (레벨업 젬 비용 완화) */
const STAT_MAX = 10;
const LV_COST = [30, 50, 80, 120, 170, 230, 300, 380, 470];   // Lv.1→10 (기존 40→600보다 각 구간 부담 완화)
const MAX_LEVEL = LV_COST.length + 1;                         // 10
const FREE_PTS_BASE = 2;                                      // 로비 기본 자유 배분 포인트 (기존 3 → 2)
const CLASS_COST = 200;
const UPG_KEYS = ['STR', 'SPD', 'VIT', 'GREED', 'SANITY'];
const UPG_COST = [30, 55, 90, 140, 200, 280, 380, 500, 650, 830];
const UPG_MAX = 10;
/* v2.1 인런 코인 강화 효율 1/3 → 1/2 (로비 스탯의 절반) */
const UPG_DESC = {
  STR: '피해 +3%', SPD: '공격속도 +2.5% · 이동 +1%', VIT: '최대 HP +10 · 받는 피해 -1%',
  GREED: '치명 +1.5% · 코인 +3%', SANITY: '공포·광기 저항 +3% · Q 스킬 피해 +2% · Q 쿨타임 -1%'
};
/* v2.1 레벨업 고유 스킬(Q) 성장 — 레벨당 피해 계수 +7% · 쿨타임 -3.5% (최소 60%) */
const SKILL_LV_CFG = { dmgPer: 0.07, cdPer: 0.035, cdMin: 0.60 };
/* v2.5.9 정신(SANITY) 스탯 Q 스킬 특화 — 로비 포인트당 Q 피해 +4% · Q 쿨타임 -2%, 인런 '정신 집중'(UPG_DESC.SANITY)은 절반 효율(회당 +2% · -1%).
   쿨타임 감소 배율은 안전 하한 SANITY_Q_CFG.cdMin(0.45) 아래로 내려가지 않는다. */
const SANITY_Q_CFG = { dmgPer: 0.04, cdPer: 0.02, upgDmgPer: 0.02, upgCdPer: 0.01, cdMin: 0.45 };
/* v2.1 보호막(실드) — 최대치 90, 성물(소모품) 1개당 충전량 10 */
const SHIELD_MAX = 90;
const SHIELD_CHARGE = 10;
/* v2.6.1 생명(VIT) 상향 — 로비 VIT 1당 받는 피해 -2% · 인런 생명 연마(upg.VIT) 1당 -1%, 합산 감쇄율 상한 35% */
const VIT_DMG_CUT = { perLob: 0.02, perUpg: 0.01, cap: 0.35 };
/* v2.1.2: 플레이어 기본 체력 150 (v2.6.1 최대 HP = 150 + VIT×20 — 기존 VIT×10에서 상향) */
const PLAYER_BASE_HP = 150;
const UPG_KO = { STR: '근력 단련', SPD: '속도 수련', VIT: '생명 연마', GREED: '탐욕 각성', SANITY: '정신 집중' };

/* ---------------- 12 classes (all unlockable at 200 GEM) ---------------- */
const CLASSES = [
  { id: 'exec', ko: '집행관', en: 'EXECUTIONER', base: { STR: 3, SPD: 1, VIT: 2, GREED: 0, SANITY: 2 }, weapon: 'greatsword',
    skill: { name: '단두대 처형', short: '단두대', desc: '전방에 거대한 도끼를 내려찍는다. 처치 시 HP 2 회복, 광기 +2.', cd: 9 },
    pal: { cloak: '#3a2c33', cloak2: '#1d1418', hood: '#2a1e24', trim: '#8a2a2e', glow: '#ffd9a0', eye: '#ffe7b0' }, head: 'hood' },
  { id: 'powder', ko: '화약공', en: 'POWDER-SMITH', base: { STR: 1, SPD: 1, VIT: 1, GREED: 3, SANITY: 2 }, weapon: 'shotgun',
    skill: { name: '유황 지뢰', short: '지뢰', desc: '폭발 지뢰 3개를 심는다. 폭발이 어둠을 잠시 밝힌다.', cd: 10 },
    pal: { cloak: '#4a3a26', cloak2: '#261b10', hood: '#3a2a1a', trim: '#d98a2a', glow: '#ffb44a', eye: '#ffd27a' }, head: 'goggles' },
  { id: 'flag', ko: '고행자', en: 'FLAGELLANT', base: { STR: 2, SPD: 1, VIT: 3, GREED: 0, SANITY: 2 }, weapon: 'whip',
    skill: { name: '속죄의 가시', short: '속죄가시', desc: 'HP 5%를 자해하고 주위를 휘두른다. 2명 이상 적중 시 잃은 HP를 흡수하고 공포 -5.', cd: 8 },
    pal: { cloak: '#5a4a44', cloak2: '#2c211e', hood: '#6b564c', trim: '#a41c26', glow: '#ff7a70', eye: '#ffd9d0' }, head: 'bandage' },
  { id: 'plague', ko: '역병의사', en: 'PLAGUE DOCTOR', base: { STR: 1, SPD: 2, VIT: 1, GREED: 1, SANITY: 3 }, weapon: 'throwing_axes',
    skill: { name: '역병 플라스크', short: '플라스크', desc: '광역 독안개를 뿌린다. 적을 중독시키고 이동을 크게 둔화시킨다.', cd: 8 },
    pal: { cloak: '#243430', cloak2: '#101a18', hood: '#1c2a27', trim: '#6fae6a', glow: '#9be27a', eye: '#d4ffb0' }, head: 'beak' },
  { id: 'abyss', ko: '심연술사', en: 'ABYSSALIST', base: { STR: 1, SPD: 1, VIT: 2, GREED: 1, SANITY: 3 }, weapon: 'bone_staff',
    skill: { name: '공허 촉수', short: '공허촉수', desc: '바닥 촉수가 적을 속박한다. 내 공포가 높을수록 피해가 커진다.', cd: 11 },
    pal: { cloak: '#2e2248', cloak2: '#150e26', hood: '#241a3c', trim: '#9a6bff', glow: '#b48bff', eye: '#d9c2ff' }, head: 'tentacle' },
  { id: 'grave', ko: '도굴꾼', en: 'GRAVEROBBER', base: { STR: 1, SPD: 4, VIT: 0, GREED: 2, SANITY: 1 }, weapon: 'twin_daggers',
    skill: { name: '연막 도약', short: '연막도약', desc: '무적 상태로 도약한다. 적중한 적을 표식해 코인을 더 떨어뜨린다.', cd: 7 },
    pal: { cloak: '#2e3a30', cloak2: '#141c16', hood: '#243026', trim: '#c9a45c', glow: '#ffe08a', eye: '#fff0b8' }, head: 'bandana' },
  { id: 'wraith', ko: '망령총수', en: 'WRAITH GUNSLINGER', base: { STR: 2, SPD: 3, VIT: 1, GREED: 1, SANITY: 1 }, weapon: 'revolver',
    skill: { name: '팬 해머', short: '팬해머', desc: '부채꼴로 6연발 관통 사격. 치명타 시 탄창이 즉시 재장전된다.', cd: 9 },
    pal: { cloak: '#2c2a38', cloak2: '#15141d', hood: '#22202e', trim: '#8a8fb0', glow: '#bfe0ff', eye: '#e6f4ff' }, head: 'hat' },
  { id: 'inq', ko: '이단심문관', en: 'INQUISITOR', base: { STR: 3, SPD: 0, VIT: 2, GREED: 0, SANITY: 3 }, weapon: 'halberd',
    skill: { name: '심판의 성화', short: '심판성화', desc: '성스러운 불기둥으로 강타한다. 횃불 광휘 +25% 회복, 어둠의 적 노출.', cd: 12 },
    pal: { cloak: '#4a3830', cloak2: '#231a16', hood: '#3a2c26', trim: '#e0b44a', glow: '#ffe08a', eye: '#fff2c4' }, head: 'crown' },
  { id: 'iron', ko: '철가면', en: 'IRON MASK', base: { STR: 2, SPD: 0, VIT: 3, GREED: 1, SANITY: 2 }, weapon: 'axe',
    skill: { name: '쇠사슬 돌진', short: '쇠사슬', desc: '전방으로 돌진해 적을 쓸어낸다. 3초간 받는 피해 -60%.', cd: 8 },
    pal: { cloak: '#38383c', cloak2: '#1a1a1d', hood: '#2c2c30', trim: '#8c8f96', glow: '#d6dae0', eye: '#f0f3f7' }, head: 'mask' },
  { id: 'fortune', ko: '점술사', en: 'FORTUNE TELLER', base: { STR: 0, SPD: 1, VIT: 2, GREED: 2, SANITY: 3 }, weapon: 'tarot',
    skill: { name: '피의 타로', short: '피의타로', desc: '저주 카드 3장을 던진다. 출혈·공포·약화 중 하나가 무작위로 폭발한다.', cd: 8 },
    pal: { cloak: '#3c2842', cloak2: '#1c1220', hood: '#2c1c32', trim: '#c95a8a', glow: '#ff8ac0', eye: '#ffd0e6' }, head: 'veil' },
  { id: 'hound', ko: '사냥개', en: 'HOUNDMASTER', base: { STR: 2, SPD: 3, VIT: 1, GREED: 0, SANITY: 2 }, weapon: 'harpoon',
    skill: { name: '광견 돌격', short: '광견돌격', desc: '핏빛 사냥개 2마리를 소환한다. 어둠 속 적을 추적하며 출혈을 입힌다.', cd: 12 },
    pal: { cloak: '#3e2e22', cloak2: '#1e1610', hood: '#30241a', trim: '#b04a2a', glow: '#ff9a5a', eye: '#ffd2a8' }, head: 'fur' },
  { id: 'bank', ko: '파산자', en: 'BANKRUPT', base: { STR: 1, SPD: 1, VIT: 1, GREED: 4, SANITY: 1 }, weapon: 'mace',
    skill: { name: '코인 산탄', short: '코인산탄', desc: '보유 코인 일부를 흩뿌려 폭딜한다. 코인이 많을수록 강해진다.', cd: 8 },
    pal: { cloak: '#4a3e2a', cloak2: '#231c10', hood: '#3a2f1e', trim: '#e0b44a', glow: '#ffd76b', eye: '#fff0b0' }, head: 'tophat' },
  /* v2.4.0 신규 5직업 (총 17직업, 로비 200 GEM 해금) */
  { id: 'tormentor', ko: '태엽 고문관', en: 'CLOCKWORK TORMENTOR', base: { STR: 3, SPD: 2, VIT: 2, GREED: 0, SANITY: 1 }, weapon: 'chainsaw',
    skill: { name: '과열 태엽 폭발', short: '태엽폭발', desc: '주변 360° 적을 밀쳐내며 2.5초 둔화. 5초간 내 공격속도 +35% 가속.', cd: 10 },
    pal: { cloak: '#5a3e24', cloak2: '#2a1c0e', hood: '#7a5a2e', trim: '#d99a3a', glow: '#ffcf6e', eye: '#ffe7b0' }, head: 'clockwork' },
  { id: 'violinist', ko: '저주받은 악사', en: 'CURSED VIOLINIST', base: { STR: 1, SPD: 2, VIT: 1, GREED: 1, SANITY: 3 }, weapon: 'horn_cannon',
    skill: { name: '광기의 진혼곡', short: '진혼곡', desc: '광역 음파를 울려 범위 내 적을 2초간 혼란·둔화. 내 공포·광기 중 높은 게이지 12% 진정.', cd: 11 },
    pal: { cloak: '#3a2830', cloak2: '#1a1014', hood: '#2a1c22', trim: '#b04a52', glow: '#ff8a8a', eye: '#ffd9d9' }, head: 'bandage' },
  { id: 'mirror_witch', ko: '깨진 거울 마녀', en: 'BROKEN MIRROR WITCH', base: { STR: 1, SPD: 1, VIT: 2, GREED: 1, SANITY: 3 }, weapon: 'kaleidoscope',
    skill: { name: '거울 프리즘 방벽', short: '프리즘방벽', desc: '3.5초간 회전하는 거울 파편 방벽을 전개해 적의 원거리 탄막을 반사하고 스친 적에게 파편 피해를 준다.', cd: 12 },
    pal: { cloak: '#3a3e5a', cloak2: '#1a1c2c', hood: '#2c3048', trim: '#9fd6e8', glow: '#bfeaff', eye: '#e6f6ff' }, head: 'veil' },
  { id: 'leech_host', ko: '거머리 숙주', en: 'LEECH HOST', base: { STR: 2, SPD: 1, VIT: 3, GREED: 0, SANITY: 2 }, weapon: 'leech_hive',
    skill: { name: '피거머리 대발생', short: '피거머리', desc: '굶주린 피거머리 떼를 풀어 4초간 주변 적에게 달라붙어 지속 출혈 피해. 회복은 틱당 2, 1회당 최대 12(최대 HP 8%)로 엄격히 제한.', cd: 12 },
    pal: { cloak: '#4a3e30', cloak2: '#221a12', hood: '#6a5a42', trim: '#b03a3a', glow: '#ff8a7a', eye: '#ffe0d8' }, head: 'bandage' },
  { id: 'jester', ko: '미친 광대', en: 'MAD JESTER', base: { STR: 3, SPD: 2, VIT: 1, GREED: 1, SANITY: 1 }, weapon: 'jester_scythe',
    skill: { name: '광기의 대낫 원무', short: '대낫원무', desc: '제자리에서 전방 240° 거대한 핏빛 초승달 호를 크게 휘쓸어 베고 출혈을 남긴다. 적중한 적 수만큼 3초간 치명타·공속 보너스, 광기 +4.', cd: 11 },
    pal: { cloak: '#6a1c22', cloak2: '#221014', hood: '#4a1418', trim: '#d9ae4a', glow: '#ff5a5a', eye: '#ffe0a0' }, head: 'jester' },
  /* v2.5.3 신규 5직업 (총 22직업, 로비 200 GEM 해금) */
  { id: 'bloodmoon', ko: '혈월의 윤무자', en: 'BLOODMOON DANCER', base: { STR: 2, SPD: 3, VIT: 1, GREED: 1, SANITY: 1 }, weapon: 'chakram',
    skill: { name: '혈월 분열 난무', short: '혈월분열', desc: '전방에 거대 혈월 차크람을 던져 5갈래로 분열시킨다. 갈래마다 던전 벽에서 최대 2회 바운스(반사)한 뒤 모두 플레이어에게 회수되며 경로의 적을 관통하고 출혈을 입힌다.', cd: 11 },
    pal: { cloak: '#2c2a30', cloak2: '#15141a', hood: '#232228', trim: '#c2282f', glow: '#ff4a4a', eye: '#ff3a3a' }, head: 'hood' },
  { id: 'ash_keeper', ko: '재의 등불지기', en: 'ASH KEEPER', base: { STR: 2, SPD: 1, VIT: 3, GREED: 0, SANITY: 2 }, weapon: 'brazier_flail',
    skill: { name: '꺼지지 않는 업화', short: '업화등불', desc: '바닥에 등불을 꽂아 주변 어둠을 강하게 밝힌다. 횃불 +20% 회복 · 공포 -12% 정화, 불꽃 고리 파동으로 주변 적에게 피해와 화상을 입히고 6초간 시야를 넓힌다.', cd: 11 },
    pal: { cloak: '#4a4038', cloak2: '#221c18', hood: '#3a322c', trim: '#d9a03a', glow: '#ffb14a', eye: '#ffd27a' }, head: 'bandage' },
  { id: 'chain_warden', ko: '무덤 사슬잡이', en: 'CHAIN WARDEN', base: { STR: 4, SPD: 0, VIT: 3, GREED: 0, SANITY: 1 }, weapon: 'meteor_hammer',
    skill: { name: '사슬 지옥 회오리', short: '사슬회오리', desc: '360° 거대한 사슬 철구 회오리로 주변 적들을 중앙으로 끌어당긴 뒤(보스 제외) 강하게 내려찍어 기절시킨다.', cd: 12 },
    pal: { cloak: '#3a3632', cloak2: '#1a1716', hood: '#2c2824', trim: '#8a6a4a', glow: '#d9a45c', eye: '#ffd9a0' }, head: 'hood' },
  { id: 'bone_collector', ko: '백골 수집가', en: 'BONE COLLECTOR', base: { STR: 3, SPD: 2, VIT: 1, GREED: 1, SANITY: 1 }, weapon: 'bone_boomerang',
    skill: { name: '해골 뼈무덤', short: '뼈무덤', desc: '뼈가시 덫을 세워 범위 안 적을 지속 피해·둔화시키고, 영혼불 자폭 해골 3마리를 소환해 적을 추격·폭발시킨다.', cd: 12 },
    pal: { cloak: '#4a3c2a', cloak2: '#211a12', hood: '#3a2f20', trim: '#d9cdb2', glow: '#9be27a', eye: '#d9ffb0' }, head: 'fur' },
  { id: 'thorn_chainer', ko: '가시사슬 형벌자', en: 'THORN CHAINER', base: { STR: 3, SPD: 2, VIT: 1, GREED: 0, SANITY: 2 }, weapon: 'kusarigama',
    skill: { name: '혈사슬 오망진', short: '혈사슬', desc: '던전 바닥에 거대한 핏빛 사슬 오망성 결계를 순식간에 쳐, 결계 범위 안 모든 적을 X자 교차 절단하고 강한 출혈을 남긴다.', cd: 11 },
    pal: { cloak: '#2c2a2e', cloak2: '#141216', hood: '#232126', trim: '#c2282f', glow: '#ff4a4a', eye: '#ff5a5a' }, head: 'crown' },
  /* v2.5.4 신규 23번째 직업 (총 23직업, 로비 200 GEM 해금) */
  { id: 'cursed_tailor', ko: '저주 재단사', en: 'CURSED TAILOR', base: { STR: 2, SPD: 2, VIT: 2, GREED: 0, SANITY: 2 }, weapon: 'giant_shears',
    skill: { name: '싹둑 난도질', short: '싹둑난도질', desc: '전방 부채꼴로 초고속 4연속 가위질(0.10초 간격)을 퍼붓고 피격한 적을 붉은 실로 꿰매 2.5초 둔화시킨다. 중앙선(±20°) 적중 시 피해 +35%·치명타 데미지 +50%, 마지막 4타에는 중앙을 가르는 거대 백금-진홍 X자 일섬 폭발이 터진다.', cd: 11 },
    pal: { cloak: '#2a2428', cloak2: '#141014', hood: '#221c20', trim: '#c2282f', glow: '#ff3a4a', eye: '#ffe0d8' }, head: 'none' },
  /* v2.5.6 신규 6직업 (총 29직업, 로비 200 GEM 해금) */
  { id: 'blood_knight', ko: '참상의 서약 기사', en: 'OATHBOUND BLOOD KNIGHT', base: { STR: 3, SPD: 1, VIT: 3, GREED: 1, SANITY: 0 }, weapon: 'spiral_lance',
    skill: { name: '피의 성창 투창', short: '피의성창', desc: '전방 목표 지점으로 거대한 핏빛 성창을 투척한다. 착탄 지점에 핏빛 충격파와 창가시가 솟구치며 범위 내 적을 3초간 붉은 사슬로 속박(이동 정지)하고 출혈을 입힌다.', cd: 11 },
    pal: { cloak: '#7a1c22', cloak2: '#2a1014', hood: '#8a8f96', trim: '#c2282f', glow: '#ff3a3a', eye: '#ff3a3a' }, head: 'mask' },
  { id: 'horn_halberdier', ko: '검은 뿔 폴암 기사', en: 'BLACK-HORN HALBERDIER', base: { STR: 3, SPD: 0, VIT: 3, GREED: 0, SANITY: 2 }, weapon: 'double_halberd',
    skill: { name: '쌍월 파천참', short: '쌍월참', desc: '360° 거대한 쌍월 회전 베기로 주변을 쓸어낸 뒤, 전방 지면에 거대한 초승달 파쇄 폭발을 일으킨다. 광역 넉백과 강한 출혈을 남긴다.', cd: 11 },
    pal: { cloak: '#3a1a1e', cloak2: '#160c0e', hood: '#4a4a50', trim: '#c2282f', glow: '#ff5a3a', eye: '#ffd27a' }, head: 'mask' },
  { id: 'blind_iaido', ko: '맹인 납도 검객', en: 'BLIND IAIDO MASTER', base: { STR: 3, SPD: 3, VIT: 1, GREED: 0, SANITY: 1 }, weapon: 'parry_katana',
    skill: { name: '심안 발도 · 납도', short: '심안발도', desc: '1.5초간 발도 태세에 들어가 이동·평타 베기·탄막 패링이 가능하며 벤 적에게 발도 표식을 각인한다. Q 재입력 또는 1.5초 만료 시 칼집에 찰칵 납도하며 그동안 벤 적과 패링 자리에 참격이 일제히 폭발한다(패링 성공 시 피해 대폭 증가). 쿨타임은 납도 후 시작.', cd: 10 },
    pal: { cloak: '#3a2c22', cloak2: '#1a120e', hood: '#2a2018', trim: '#a41c26', glow: '#ff3a4a', eye: '#ffd9d0' }, head: 'bandana' },
  { id: 'monster_butcher', ko: '괴물 도축자', en: 'MONSTER BUTCHER', base: { STR: 3, SPD: 2, VIT: 2, GREED: 1, SANITY: 0 }, weapon: 'cleaver',
    skill: { name: '광란의 도축 난도질', short: '광란난도질', desc: '왼손 보조 도축칼과 오른손 도살도로 전방에 8연속 초고속 교차 난도질(0.06초 간격)을 퍼붓는다. 광역 출혈을 입히고 이 기술로 적을 처치할 때마다 HP를 회복한다.', cd: 10 },
    pal: { cloak: '#4a3a28', cloak2: '#20180e', hood: '#5a4a36', trim: '#a41c26', glow: '#ff8a5a', eye: '#ffe0c8' }, head: 'hood' },
  { id: 'blood_brawler', ko: '핏빛 광투사', en: 'BLOOD BRAWLER', base: { STR: 4, SPD: 3, VIT: 1, GREED: 0, SANITY: 0 }, weapon: 'gauntlet',
    skill: { name: '철혈 연타 · 파쇄권', short: '파쇄권', desc: '전방에 6연속 초고속 주먹 잔상 러시를 퍼붓고, 마지막 일격으로 정권 충격파를 폭발시켜 강한 넉백(보스 제외)과 1.2초 기절을 남긴다.', cd: 10 },
    pal: { cloak: '#4a2a22', cloak2: '#1e1210', hood: '#3a241c', trim: '#8a8f96', glow: '#ff5a4a', eye: '#ffe0c8' }, head: 'none' },
  { id: 'mask_duelist', ko: '가면 무도회 결투사', en: 'MASQUERADE DUELIST', base: { STR: 2, SPD: 3, VIT: 1, GREED: 1, SANITY: 1 }, weapon: 'rapier',
    skill: { name: '심홍 결투 인장', short: '결투인장', desc: '원형 스텝으로 전방과 주변 적을 스치며 심장에 붉은 장미 인장을 각인한다. 0.4초 뒤 모든 인장이 동시에 관통 폭발하며 강한 출혈을 남긴다.', cd: 11 },
    pal: { cloak: '#7a1c28', cloak2: '#2a0e14', hood: '#2a2838', trim: '#d9ae4a', glow: '#ff3a5a', eye: '#ff3a4a' }, head: 'hat' },
  /* v2.5.7 2차 신규 5직업 (총 34직업 · 34무기 1:1 고유 주인 완성, 로비 200 GEM 해금) */
  { id: 'sulfur_pyro', ko: '유황 방화광', en: 'SULFUR PYRO', base: { STR: 2, SPD: 1, VIT: 3, GREED: 0, SANITY: 2 }, weapon: 'flamer',
    skill: { name: '유황 용광로 폭발', short: '용광로', desc: '등 뒤 유황 탱크 압력을 방출해 주변 360° 거대 유황 화염 고리 폭발을 일으키고, 지면에 3초간 유황 불장판을 남긴다(0.4초마다 지속 피해·화상 도트·둔화).', cd: 11 },
    pal: { cloak: '#3a2c22', cloak2: '#1a120c', hood: '#2e2318', trim: '#ff8a2a', glow: '#ffb43a', eye: '#ffd27a' }, head: 'mask' },
  { id: 'forbidden_scribe', ko: '금서 서기관', en: 'FORBIDDEN SCRIBE', base: { STR: 1, SPD: 1, VIT: 2, GREED: 1, SANITY: 3 }, weapon: 'grimoire',
    skill: { name: '금서 해방 · 심연 촉수', short: '금서해방', desc: '전방과 주변에 거대한 피·보라빛 금서 환영을 펼치고 여러 갈래 심연 촉수를 소환해 범위 내 적을 강타한다. 출혈과 1.8초 속박을 남긴다.', cd: 11 },
    pal: { cloak: '#2e2438', cloak2: '#140f1e', hood: '#241b30', trim: '#c2282f', glow: '#ff3a5a', eye: '#ff3a4a' }, head: 'veil' },
  { id: 'citadel_arbalist', ko: '성채 석궁병', en: 'CITADEL ARBALIST', base: { STR: 3, SPD: 0, VIT: 3, GREED: 0, SANITY: 2 }, weapon: 'crossbow',
    skill: { name: '공성 철창포', short: '철창포', desc: '거대한 공성 철창을 직선으로 발사해 경로 상의 적을 모조리 관통·강하게 넉백시킨다. 벽이나 사거리 끝에 착탄하면 충격파 파편이 광역으로 폭발한다.', cd: 10 },
    pal: { cloak: '#4a4c5a', cloak2: '#1e2028', hood: '#5a5e6a', trim: '#9a6bff', glow: '#c59bff', eye: '#e6d9ff' }, head: 'mask' },
  { id: 'freischutz', ko: '마탄의 사수', en: 'FREISCHUTZ', base: { STR: 2, SPD: 3, VIT: 1, GREED: 1, SANITY: 1 }, weapon: 'musket',
    skill: { name: '일곱 번째 마탄', short: '마탄', desc: '푸른·진홍빛 악마의 마탄 1발을 발사해 방 안의 적들 사이를 최대 7번 자동 도탄 연쇄 추적 관통한다. 7번째 타격은 거대한 푸른·진홍 악마 불꽃 광역 폭발로 터진다.', cd: 11 },
    pal: { cloak: '#1e2a3a', cloak2: '#0c121c', hood: '#2a2420', trim: '#3ab6d9', glow: '#66c8ff', eye: '#7fe0ff' }, head: 'hat' },
  { id: 'heavy_gunner', ko: '중갑 탄약수', en: 'HEAVY GUNNER', base: { STR: 3, SPD: 1, VIT: 3, GREED: 0, SANITY: 1 }, weapon: 'gatling',
    skill: { name: '과열 탄막 폭풍', short: '탄막폭풍', desc: '3초간 회전 총열을 풀가동해 전방 부채꼴로 초고속 황동 탄환과 붉은 예광탄을 대량 난사한다(탄피 연출·넉백·화상). 시전 중 받는 피해가 35% 감소한다.', cd: 12 },
    pal: { cloak: '#4a3e30', cloak2: '#201a12', hood: '#5a5040', trim: '#d9a03a', glow: '#ffcf6e', eye: '#ffe7b0' }, head: 'goggles' },
  /* v2.5.9 5대 극단 화신 — 스탯 하나만 10(MAX) · 나머지 0 (기본 합 10pt 예외, 로비 200 GEM 해금) */
  { id: 'ruin_avatar', ko: '파괴의 화신', en: 'AVATAR OF RUIN', base: { STR: 10, SPD: 0, VIT: 0, GREED: 0, SANITY: 0 }, weapon: 'ruin_maul',
    skill: { name: '대지 붕괴 · 단죄의 일격', short: '대지붕괴', desc: '전방 지면을 내려찍어 거대한 붉은 용암 균열과 바위 파편을 일으킨다. 범위 내 적에게 광역 초고딜과 강한 넉백을 가한다.', cd: 11 },
    pal: { cloak: '#3a2622', cloak2: '#1a0e0c', hood: '#2a1c18', trim: '#ff6a2a', glow: '#ff8a3a', eye: '#ffb14a' }, head: 'crown' },
  { id: 'gale_avatar', ko: '질풍의 화신', en: 'AVATAR OF GALE', base: { STR: 0, SPD: 10, VIT: 0, GREED: 0, SANITY: 0 }, weapon: 'wind_claws',
    skill: { name: '무한 잔영 난무', short: '잔영난무', desc: '5방향 청록 잔영을 남기며 초고속으로 왕복 횡단해 범위 내 적을 5단으로 베고 출혈을 입힌다.', cd: 9 },
    pal: { cloak: '#1e2c34', cloak2: '#0c1418', hood: '#16222a', trim: '#3ad6d0', glow: '#5af0e6', eye: '#9ffcf4' }, head: 'bandana' },
  { id: 'immortal_avatar', ko: '불멸의 화신', en: 'AVATAR OF IMMORTALITY', base: { STR: 0, SPD: 0, VIT: 10, GREED: 0, SANITY: 0 }, weapon: 'blood_tower_shield',
    skill: { name: '피의 요새 · 불멸의 포효', short: '피의요새', desc: '최대 HP 비례 보호막을 얻으며 포효해 주변 적을 강하게 밀쳐내고, 잃은 HP에 비례하는 피의 가시 충격파를 폭발시킨다.', cd: 11 },
    pal: { cloak: '#4a4038', cloak2: '#201a16', hood: '#5a5248', trim: '#c2282f', glow: '#ff4a3a', eye: '#ff5a4a' }, head: 'mask' },
  { id: 'desire_avatar', ko: '욕망의 화신', en: 'AVATAR OF DESIRE', base: { STR: 0, SPD: 0, VIT: 0, GREED: 10, SANITY: 0 }, weapon: 'avarice_scales',
    skill: { name: '욕망의 태엽 슬롯', short: '태엽슬롯', desc: '고딕 흑철 태엽 슬롯 제단을 내려찍어 광역 충격파를 일으킨다. 0.5초 뒤 3릴이 멈추며 룬 조합(왕관·성배·해골)에 따라 후속 폭발이 터진다 — 트리플 왕관 2.6배·100% 치명·금화 대량, 트리플 성배 1.85배·HP 회복·공포 -10%, 해골 2일치 1.85배·트리플 1.65배·강출혈, 불일치 1.35배·광기 +3.', cd: 11 },
    passive: { name: '탐욕의 저울', desc: '보유 코인 50개당 피해 +6% (최대 8스택 = +48%)' },
    pal: { cloak: '#5a1c22', cloak2: '#240c10', hood: '#6a2428', trim: '#e0b44a', glow: '#ffd76b', eye: '#ffe08a' }, head: 'hood' },
  { id: 'mind_avatar', ko: '깨달음의 화신', en: 'AVATAR OF ENLIGHTENMENT', base: { STR: 0, SPD: 0, VIT: 0, GREED: 0, SANITY: 10 }, weapon: 'halo_wheel',
    skill: { name: '정화의 천벌', short: '정화천벌', desc: '하늘에서 순백·황금빛 정화 빛기둥과 마법진이 강림해 광역 피해를 입히고 1.5초 기절시킨다. 공포·광기 -15%, 횃불 +35% 회복.', cd: 11 },
    pal: { cloak: '#e6e0d2', cloak2: '#8a8478', hood: '#f0ead8', trim: '#e0b44a', glow: '#ffe9a0', eye: '#fff4c8' }, head: 'veil' },
  /* v2.6.2 40번째 신규 직업 — 무명의 노기사(전용 무기 고정 · 4단계 자체 연마) · 2/2/2/2/2 10pt 예외 */
  { id: 'nameless_knight', ko: '무명의 노기사', en: 'NAMELESS KNIGHT', base: { STR: 2, SPD: 2, VIT: 2, GREED: 2, SANITY: 2 }, weapon: 'oath_steel_sword',
    skill: { name: '백전노장의 검무 · 호위 일섬', short: '호위일섬', desc: '시전 즉시 반경 150px의 적 투사체를 모두 베어 떨어뜨리고(상쇄) 조준 방향으로 짧게 파고들며 고속 정밀 강철 연참을 날린다(1~2단계 2연참 · 3~4단계 3연속 난무 + 출혈·경직). 4초간 호위 태세 — 본인 받는 피해 -35%, 주변 220px 파티원도 받는 피해 -25%.', cd: 10 },
    passive: { name: '이뤄지지 못한 기사도', desc: '체력이 50% 이하이거나 주변 220px 이내에 생존한 파티원이 있으면 받는 피해 -10% · 치명타 확률 +15%' },
    pal: { cloak: '#3a342c', cloak2: '#1a1612', hood: '#4a443a', trim: '#9aa6b2', glow: '#e6eef5', eye: '#f2f6fa' }, head: 'none' },
  /* v2.6.4 41번째 신규 직업 — 불탄 대장간 견습공 (STR 5 · VIT 5 · 10pt, 200 GEM 해금) */
  { id: 'burnt_blacksmith', ko: '불탄 대장간 견습공', en: 'BURNT FORGE APPRENTICE', base: { STR: 5, SPD: 0, VIT: 5, GREED: 0, SANITY: 0 }, weapon: 'cross_peen_hammer',
    skill: { name: '화덕 불티 강타', short: '불티강타', desc: '조준 방향으로 짧게 도약해 바닥을 강하게 내리찍어, 마법 오라 없이 순수한 붉은 쇳가루 불꽃·불티 충격파(반경 140px)를 터뜨린다. 광역 피해와 화상, 1.4초 기절, 강한 넉백을 가한다.', cd: 10 },
    pal: { cloak: '#4a3424', cloak2: '#20140c', hood: '#5a3f2a', trim: '#ff7a2a', glow: '#ffb43a', eye: '#ffe0a0' }, head: 'none' },
  /* v2.6.4 42번째 신규 직업 — 성당 시계탑 시계지기 (SPD 6 · SANITY 4 · 10pt, 200 GEM 해금) */
  { id: 'clock_keeper', ko: '성당 시계탑 시계지기', en: 'CATHEDRAL CLOCK KEEPER', base: { STR: 0, SPD: 6, VIT: 0, GREED: 0, SANITY: 4 }, weapon: 'cathedral_clock_hand',
    skill: { name: '자정의 12연타', short: '12연타', desc: '마법 원반·룬 없이 순수 물리적인 12연속 시계방향 초고속 찌르기·베기 난타를 퍼붓는다. 주변 반경 155px 내 적들을 12틱에 걸쳐 고속 연타하고 출혈을 입히며, 바닥에 칼끝이 긁힌 선 12가닥과 황동·강철 스파크만 남긴다.', cd: 9.5 },
    pal: { cloak: '#2a2c32', cloak2: '#121318', hood: '#3a3d44', trim: '#d9b45a', glow: '#ffe08a', eye: '#bfe6ee' }, head: 'hood' },
  /* v2.6.5 43번째 신규 직업 — 탈영한 성벽 궁수 (SPD 7 · VIT 3 · 10pt, 200 GEM 해금) */
  { id: 'longbow_archer', ko: '탈영한 성벽 궁수', en: 'DESERTER WALL ARCHER', base: { STR: 0, SPD: 7, VIT: 3, GREED: 0, SANITY: 0 }, weapon: 'wall_longbow',
    skill: { name: '성벽의 화살비', short: '화살비', desc: '조준 방향 전방 190px 지점 반경 120px에 붉은·강철 화살을 수직 낙하시킨다. 8틱 다단히트하며 출혈과 둔화를 입힌다. 마법 룬·오라 없이 순수 강철 화살과 먹선뿐.', cd: 10 },
    pal: { cloak: '#4a4030', cloak2: '#1c1812', hood: '#5a4e38', trim: '#9a8248', glow: '#ffd27a', eye: '#e8d8a8' }, head: 'hood' }
];
const CLASS_MAP = {};
CLASSES.forEach(c => CLASS_MAP[c.id] = c);

/* ---------------- weapon rarity / curses ---------------- */
const RARITY = [
  { ko: '일반', en: 'IRON', dmg: 1.0, cd: 1.0, col: '#a9adb5', col2: '#6d727b', glow: '#00000000', tag: 'r0' },
  { ko: '희귀', en: 'SILVER', dmg: 1.35, cd: 0.95, col: '#dbe6f5', col2: '#8ea3c0', glow: '#9fc4ff66', tag: 'r1' },
  { ko: '영웅', en: 'CRIMSON', dmg: 1.8, cd: 0.9, col: '#ff7a6a', col2: '#a01c22', glow: '#ff3b3baa', tag: 'r2' },
  { ko: '심연', en: 'ABYSSAL', dmg: 2.4, cd: 0.84, col: '#c59bff', col2: '#5a2ca8', glow: '#9a6bffcc', tag: 'r3' }
];
const CURSES = {
  madness: { ko: '광기 각인', desc: '공격마다 광기 +0.5. 세 번째 공격마다 추가 참격.', col: '#c58bff', dmgMul: 1.25 },
  torch: { ko: '횃불 포식', desc: '횃불 소모 2배. 어둠 속 적에게 피해 2배.', col: '#ffb14a', dmgMul: 1.0 },
  greed: { ko: '탐욕의 피', desc: '처치 코인 +30%. 받는 피해 +15%.', col: '#ffd76b', dmgMul: 1.1 },
  /* v2.2 개성 있는 저주 6종 추가 (총 9종) */
  leech:  { ko: '흡혈의 갈증', desc: '처치 시 HP +2 흡혈. 대신 5초마다 HP -1.', col: '#c2282f', dmgMul: 1.1 },
  double: { ko: '쌍둥이 칼날', desc: '25% 확률로 2연타. 대신 공격 속도 -15% · 탄창 -1.', col: '#d9c2ff', dmgMul: 1.0, cdMul: 1.15, magSub: 1 },
  terror: { ko: '공포의 속삭임', desc: '공포 1%당 피해 +0.35%. 대신 공포 상승량 +20%.', col: '#b48bff', dmgMul: 1.15 },
  cruel:  { ko: '잔혹한 계약', desc: '치명타 피해 +30%. 대신 치명타 시 광기 +2.', col: '#ff7a6a', dmgMul: 1.15 },
  hunger: { ko: '굶주린 대가', desc: '적중 시 10% 확률로 HP -1. 대신 공격 속도 +12%.', col: '#e0503a', dmgMul: 1.1, cdMul: 0.88 },
  brittle:{ ko: '유리 심장', desc: '피해 +25%. 대신 받는 피해 +15%.', col: '#ffe08a', dmgMul: 1.25 }
};
const CURSE_IDS = Object.keys(CURSES);
/* v2.2 무기 저주 확대 — 등급별 저주 확률 */
const CURSE_CHANCE = { common: 0.14, rare: 0.32 };
/* v2.2 보스·중간보스 노히트/속전 보너스 */
const BONUS_CFG = {
  miniboss: { nohit: 4, nohitCoin: 30, speed: 3, speedCoin: 25 },
  boss:     { nohit: 5, nohitCoin: 50, speed: 3, speedCoin: 40 },
  speedSec: 30
};
/* v2.2 중간보스 처치 보상 */
const MINIBOSS_CFG = { gemMin: 3, gemMax: 5, weaponMinRarity: 2, curseChance: 0.4 };

/* ---------------- 18 weapon types ---------------- */
const WTYPES = {
  /* melee */
  greatsword: { ko: '대검', en: 'GREATSWORD', cat: 'melee', dmg: 36, cd: 0.78, range: 108, arc: 1.75, kb: 130, desc: '넓고 묵직한 베기' },
  cleaver: { ko: '도살도', en: 'HEAVY CLEAVER', cat: 'melee', dmg: 32, cd: 0.62, range: 90, arc: 1.5, kb: 80, desc: '무거운 도살 참격' },
  twin_daggers: { ko: '쌍단검', en: 'TWIN DAGGERS', cat: 'melee', dmg: 17, cd: 0.24, range: 84, arc: 1.15, kb: 32, critBonus: 0.20, bleed: [2.5, 2.2], step: 15, desc: '고속 연타 · 전진 스텝 · 출혈 · 치명타 +20%' },
  mace: { ko: '가시 철퇴', en: 'SPIKED MACE', cat: 'melee', dmg: 40, cd: 0.82, range: 96, arc: 1.25, kb: 260, desc: '강한 넉백과 기절' },
  axe: { ko: '처형인 도끼', en: 'EXECUTIONER AXE', cat: 'melee', dmg: 40, cd: 0.75, range: 100, arc: 1.55, kb: 125, desc: '처형용 큰 도끼' },
  rapier: { ko: '핏빛 레이피어', en: 'BLOOD RAPIER', cat: 'melee', dmg: 20, cd: 0.42, range: 104, arc: 0.42, kb: 38, desc: '길고 빠른 찌르기' },
  /* v2.4.0 신규 이색 무기 — 근접 */
  chainsaw: { ko: '태엽 전기톱', en: 'CLOCKWORK CHAINSAW', cat: 'melee', dmg: 9, cd: 0.16, range: 118, arc: 1.15, kb: 14, bleed: [3.0, 2.4], desc: '긴 톱날 리치 연속 다단 절단 · 출혈' },
  gauntlet: { ko: '피 묻은 가시 권갑', en: 'BLOODSTAINED SPIKED GAUNTLETS', cat: 'melee', dmg: 13, cd: 0.24, range: 64, arc: 1.05, kb: 26, twinWield: true, smashEvery: 3, smashMul: 2.4, smashKb: 230, desc: '초근거리 좌·우 펀치 연타 · 3타째 강한 넉백 강타' },
  jester_scythe: { ko: '광대의 곡예 대낫창', en: "JESTER'S ACROBAT SCYTHE", cat: 'melee', dmg: 34, cd: 0.66, range: 126, arc: 5.0, kb: 110, bleed: [3, 2.6], desc: '넓은 광역 회전 베기 · 출혈' },
  parry_katana: { ko: '카타나', en: 'PARRY KATANA', cat: 'melee', dmg: 44, cd: 1.45, range: 150, arc: 2.2, kb: 130, bleed: [4, 2.6], deflectMax: 999, iaido: true, desc: '묵직한 단발 발도참 · 출혈 · 탄막 무제한 패링 (납도 쿨 1.45초)' },
  /* mid */
  shotgun: { ko: '더블배럴 샷건', en: 'DOUBLE-BARREL SHOTGUN', cat: 'mid', dmg: 9, cd: 0.58, mag: 3, reload: 1.15, pellets: 6, spread: 0.42, range: 320, pspd: 900, life: 0.34, kb: 50, desc: '탄창 3발 근중거리 산탄' },
  whip: { ko: '철제 사슬채찍', en: 'IRON CHAIN WHIP', cat: 'mid', dmg: 24, cd: 0.5, range: 185, arc: 0.5, kb: 95, desc: '긴 사거리 채찍' },
  harpoon: { ko: '작살창', en: 'HARPOON SPEAR', cat: 'mid', dmg: 26, cd: 0.62, range: 300, arc: 0.12, pull: 170, pspd: 760, life: 0.55, kb: 40, desc: '적을 끌어당기는 작살' },
  halberd: { ko: '톱니 할버드', en: 'SERRATED HALBERD', cat: 'mid', dmg: 32, cd: 0.68, range: 134, arc: 1.95, kb: 150, desc: '넓은 중거리 휘두르기' },
  flamer: { ko: '유황 화염방사기', en: 'BRIMSTONE FLAMER', cat: 'mid', dmg: 8, cd: 0.18, mag: 16, reload: 1.7, range: 205, arc: 0.66, desc: '탄창 16발 화염 분사 · 연소' },
  throwing_axes: { ko: '투척 도끼', en: 'THROWING AXES', cat: 'mid', dmg: 19, cd: 0.36, mag: 5, reload: 0.85, range: 350, pspd: 780, life: 0.6, kb: 30, desc: '탄창 5개 회전 투척' },
  /* v2.4.0 신규 이색 무기 — 중거리 */
  kaleidoscope: { ko: '굴절 만화경', en: 'REFRACTION KALEIDOSCOPE', cat: 'mid', dmg: 16, cd: 0.42, range: 340, pspd: 720, life: 0.52, kb: 24, chain: 3, desc: '적중 시 빛줄기가 꺾여 주변 2~3마리 연쇄 타격' },
  leech_hive: { ko: '기생 혈포대', en: 'LEECH HIVE LAUNCHER', cat: 'mid', dmg: 12, cd: 0.5, range: 330, pspd: 640, life: 0.56, kb: 18, leech: true, desc: '살아있는 피거머리 발사 · 달라붙어 지속 피해 · 소량 흡혈' },
  brazier_flail: { ko: '사슬 고문 화로', en: 'CHAINED TORTURE BRAZIER', cat: 'mid', dmg: 30, cd: 0.72, range: 128, arc: 1.75, kb: 140, burn: true, ember: true, desc: '사슬 화로를 크게 휘둘러 넓은 타격 · 연소 · 짧은 불티 장판' },
  /* long */
  revolver: { ko: '플린트락 리볼버', en: 'FLINTLOCK REVOLVER', cat: 'long', dmg: 14, cd: 0.26, mag: 6, reload: 1.0, range: 430, pspd: 880, life: 0.62, kb: 24, desc: '탄창 6발 연사 권총' },
  musket: { ko: '장총 머스켓', en: 'LONG MUSKET', cat: 'long', dmg: 52, cd: 0.8, mag: 1, reload: 1.1, range: 620, pspd: 1350, life: 0.7, pierce: 3, kb: 110, desc: '탄창 1발 관통 저격' },
  bone_staff: { ko: '해골 지팡이', en: 'BONE STAFF', cat: 'long', dmg: 14, cd: 0.34, range: 400, pspd: 520, life: 1.3, homing: 3.8, desc: '유도 해골탄' },
  grimoire: { ko: '피의 마도서', en: 'BLOOD GRIMOIRE', cat: 'long', dmg: 11, cd: 0.44, range: 360, bolts: 3, spread: 0.3, pspd: 700, life: 0.62, desc: '3갈래 핏빛 탄' },
  crossbow: { ko: '심연 석궁', en: 'ABYSSAL CROSSBOW', cat: 'long', dmg: 27, cd: 0.48, mag: 4, reload: 1.0, range: 480, pspd: 1050, life: 0.6, pierce: 2, kb: 60, desc: '탄창 4발 관통 볼트' },
  tarot: { ko: '저주 타로 덱', en: 'CURSED TAROT DECK', cat: 'long', dmg: 17, cd: 0.38, range: 340, pspd: 620, life: 0.9, bounce: 3, desc: '적 사이를 튕기는 카드' },
  /* v2.4.0 신규 이색 무기 — 원거리 */
  horn_cannon: { ko: '비명의 나팔포', en: 'SCREAMING HORN CANNON', cat: 'long', dmg: 22, cd: 0.55, mag: 4, reload: 1.25, range: 460, pspd: 560, life: 0.9, pierce: 9, kb: 45, grow: true, desc: '점점 넓어지며 적을 관통하는 붉은 음파 고리' },
  gatling: { ko: '태엽 개틀링 기관총', en: 'CLOCKWORK GATLING', cat: 'long', dmg: 6, cd: 0.07, mag: 60, reload: 3.2, range: 400, pspd: 900, life: 0.5, kb: 12, gatling: true, desc: '초고속 다총열 연사 · 연사 중 이동 -22% · 탄창 60발 / 긴 재장전 3.2초' },
  /* v2.5.3 신규 이색 공용 무기 4종 */
  chakram: { ko: '혈월 차크람', en: 'BLOODMOON CHAKRAM', cat: 'mid', dmg: 18, cd: 0.48, range: 260, pspd: 760, kb: 26, pierce: 99, boomerang: true, spinBack: 0.30, bleed: [2.5, 2.2], desc: '일직선으로 적을 관통해 최대 사거리까지 날아가 0.3초 회전 후 되돌아오는 왕복 2타 · 출혈' },
  meteor_hammer: { ko: '철제 유성추', en: 'IRON METEOR HAMMER', cat: 'mid', dmg: 26, cd: 0.72, range: 128, arc: 1.45, kb: 220, knock: 22, stun: 0.45, stunChance: 0.55, chainTrail: true, desc: '사슬 철구를 넓게 휘둘러 강한 넉백 · 55% 확률 기절(0.45초)' },
  bone_boomerang: { ko: '뼈톱 부메랑', en: 'BONE-SAW BOOMERANG', cat: 'mid', dmg: 14, cd: 0.42, range: 230, pspd: 780, kb: 18, pierce: 99, boomerang: true, curve: true, spinBack: 0.12, bleed: [2.0, 2.0], desc: '곡선 궤적으로 다수 적을 훑고 돌아오는 부메랑 · 출혈' },
  kusarigama: { ko: '눈알 룬 사슬낫', en: 'EYE-RUNE KUSARIGAMA', cat: 'melee', dmg: 19, cd: 0.46, range: 132, arc: 1.35, kb: 70, critBonus: 0.12, bleed: [2.5, 2.2], chainStage: true, desc: '낫 베기 + 사슬 연장 2단 타격 · 출혈 · 치명타 +12%' },
  /* v2.5.4 신규 32번째 공용 무기 — 중앙선(±20°) 적중 시 피해 +35% · 치명타 데미지 +50% */
  giant_shears: { ko: '고딕 대가위', en: 'GOTHIC GRAND SHEARS', cat: 'melee', dmg: 22, cd: 0.56, range: 124, arc: 1.35, kb: 90, bleed: [2.5, 2.2], sweetArc: 0.34, sweetMul: 1.35, sweetCritAdd: 0.50, desc: '중앙선(±20°) 적중 시 피해 +35% · 치명타 데미지 +50% · 진홍 X자 섬광 · 출혈' },
  /* v2.5.6 신규 이색 무기 2종 (33·34번째) */
  spiral_lance: { ko: '나선 랜스', en: 'SPIRAL LANCE', cat: 'melee', dmg: 24, cd: 0.62, range: 165, arc: 0.42, kb: 70, pierce: 99, shieldBreak: true, sonic: true, desc: '초장거리 직선 일렬 관통 찌르기 · 방패 무시 관통 · 소닉 충격파 고리 2겹 · 송곳 나선 찌르기' },
  double_halberd: { ko: '쌍월 방천화극', en: 'TWIN-MOON HALBERD', cat: 'melee', dmg: 22, cd: 0.54, range: 138, arc: 1.5, kb: 110, bleed: [2.2, 2.0], comboStep: 3, comboThrust: { range: 165, arc: 0.45, mul: 1.35 }, desc: '3연격 콤보 — 1타 횡베기 → 2타 역베기 → 3타 장거리 직선 관통 찌르기(사거리 165 · 피해 1.35배) · 출혈' },
  /* v2.5.9 5대 극단 화신의 시작 무기 5종 (35~39번째) */
  ruin_maul: { ko: '흑요석 파쇄 망치', en: 'OBSIDIAN RUIN MAUL', cat: 'melee', dmg: 32, cd: 0.78, range: 132, arc: 1.45, kb: 260, desc: '느리지만 초고딜 파쇄 강타 · 강한 넉백' },
  wind_claws: { ko: '질풍의 3지 클로', en: 'GALE TRIPLE CLAWS', cat: 'melee', dmg: 14, cd: 0.22, range: 86, arc: 1.25, kb: 26, desc: '초고속 3줄기 청록 발톱 연타' },
  blood_tower_shield: { ko: '피의 성채 대방패', en: 'BLOOD TOWER SHIELD', cat: 'melee', dmg: 22, cd: 0.60, range: 118, arc: 1.65, kb: 300, desc: '거대 가시 대방패 밀치기 · 강한 넉백' },
  avarice_scales: { ko: '탐욕의 황금 대저울', en: 'GOLDEN SCALES OF AVARICE', cat: 'melee', dmg: 29, cd: 0.48, range: 135, arc: 1.45, kb: 110, critCoin: 3, desc: '탐욕의 황금 대저울 휘두르기 · 치명타 적중 시 추가 코인 드롭 보너스' },
  halo_wheel: { ko: '성흔의 만다라 광륜', en: 'HALO WHEEL OF THE MANDALA', cat: 'long', dmg: 20, cd: 0.48, range: 340, pspd: 760, life: 0.62, kb: 30, pierce: 2, proj: true, desc: '회전 황금 성흔 고리 원거리 투사체 · 2체 관통' },
  /* v2.6.2 40번째 전용 무기 — 서약의 강철검(무명의 노기사 전용 · 교체 불가 · 4단계 자체 연마) */
  oath_steel_sword: { ko: '서약의 강철검', en: 'OATH STEEL SWORD', cat: 'melee', dmg: 27, cd: 0.44, range: 122, arc: 1.45, kb: 95, desc: '평생 갈고닦은 한 손 강철 검술 — 교체 불가 · 처치·분해로 연마해 4단계까지 승급 (4단계 평타 궤적 탄 상쇄)' },
  /* v2.6.4 41번째 전용/시작 무기 — 달궈진 쐐기 망치 (공용 드롭 포함) */
  cross_peen_hammer: { ko: '달궈진 쐐기 망치', en: 'HEATED CROSS-PEEN HAMMER', cat: 'melee', dmg: 31, cd: 0.58, range: 124, arc: 1.48, kb: 220, burn: [3.5, 2.0], desc: '한쪽은 평평하고 반대쪽은 뾰족한 쐐기형(크로스핀) 대장간 망치 · 평타 적중 시 짧은 화상(불씨) 틱 · 강한 넉백' },
  /* v2.6.4 42번째 전용/시작 무기 — 성당 대분침 (공용 드롭 포함) */
  cathedral_clock_hand: { ko: '성당 대분침', en: 'CATHEDRAL MINUTE HAND', cat: 'melee', dmg: 24, cd: 0.34, range: 126, arc: 1.35, kb: 55, desc: '비대칭 반화살촉 황동·흑철 시계바늘 — 초침처럼 끊김 없는 고속 찌르기·베기(thrust 계열)' },
  /* v2.6.5 43번째 전용/시작 무기 — 성벽의 장궁 (활 차지 사격 · 공용 드롭 포함) */
  wall_longbow: { ko: '성벽의 장궁', en: 'BATTLEMENT LONGBOW', cat: 'long', dmg: 19, cd: 0.38, range: 470, pspd: 1080, life: 0.55, pierce: 1, kb: 36, charge: true, desc: '짧게 탭/클릭=속사(공 19 · 0.38초 · 관통 없음) · 꾹 눌러 시위를 당겨(최대 0.7초 풀차지) 속도·사거리·피해 최대 2.1배(공 40 상당) · 풀차지 화살은 적 3체 일직선 관통' }
};
const WT_IDS = Object.keys(WTYPES);
/* v2.6.2 전용 무기(oath_steel_sword)는 드롭 풀에서 제외 — 다른 직업·일반 상자·무기 모달에 나오지 않는다 */
const DROP_WEAPON_POOL = WT_IDS.filter(t => t !== 'oath_steel_sword');
const CAT_KO = { melee: '근거리', mid: '중거리', long: '원거리' };

/* ---------------- 18 relics ---------------- */
const RELICS = [
  { id: 'chalice', ko: '핏빛 성배', desc: '적 10명 처치마다 HP 2 회복' },
  { id: 'plate', ko: '강철 성물함', desc: '받는 피해 -12%' },
  { id: 'lantern', ko: '망자의 등불', desc: '횃불 소모 -20%, 광휘 반경 +12%' },
  { id: 'dice', ko: '탐욕의 주사위', desc: '획득 코인 +25%' },
  { id: 'seal', ko: '살점 인장', desc: '최대 HP +12 (즉시 회복)' },
  { id: 'mask', ko: '광인의 가면', desc: '광기 25% 이상일 때 피해 +18%' },
  { id: 'eye', ko: '공포의 눈', desc: '공포 40% 이하일 때 이동속도 +10%' },
  { id: 'claw', ko: '처형인의 손톱', desc: '치명타 피해 +45%' },
  { id: 'bone', ko: '뼈 부적', desc: '피격 시 공포 상승 -25%' },
  { id: 'candle', ko: '성스러운 양초', desc: '캠프·고해소 정화 효과 +35%' },
  { id: 'coin', ko: '저주받은 동전', desc: '코인 +15%, 피격 시 광기 +1' },
  { id: 'gear', ko: '이중 톱니', desc: '공격 속도 +12%' },
  { id: 'hand', ko: '굶은 손아귀', desc: '처치 시 15% 확률로 시체 폭발(광역 12 피해)' },
  { id: 'ring', ko: '핏방울 반지', desc: 'HP 30% 이하일 때 피해 +25%' },
  { id: 'shroud', ko: '부러진 수의', desc: '치명타를 1회 버티고 부활(HP 40%, 판당 1회)' },
  { id: 'mirror', ko: '거울 조각', desc: '피격 시 주변 적에게 10 피해 반사' },
  { id: 'hunter', ko: '사냥꾼의 눈', desc: '원거리 탄속 +18%, 사거리 +8%' },
  { id: 'fang', ko: '탐욕의 이빨', desc: '상자·제단에서 얻는 코인 +30%' },
  { id: 'nail', ko: '피 묻은 못', desc: '근접 무기 피해 +15%' },
  { id: 'scope', ko: '저격수의 렌즈', desc: '중·원거리 무기 피해 +15%' },
  { id: 'hourglass', ko: '모래시계', desc: '횃불이 50% 이하일 때 이동속도 +12%' },
  { id: 'wick', ko: '꺼져가는 심지', desc: '횃불이 20% 이하일 때 피해 +25%' },
  { id: 'skull', ko: '광대의 해골', desc: '적 처치 시 20% 확률로 코인 +2' },
  { id: 'feather', ko: '까마귀 깃털', desc: '구르기 쿨타임 -20%' },
  { id: 'emblem', ko: '성자의 휘장', desc: '공포 임계점 극복 확률 +15%' },
  { id: 'censer', ko: '녹슨 향로', desc: '방에 들어설 때마다 횃불 +4' },
  { id: 'ledger', ko: '탐욕의 장부', desc: '코인 강화 비용 -12%' },
  { id: 'viper', ko: '독사의 이빨', desc: '공격 적중 시 15% 확률로 중독 (초당 2, 3초)' },
  { id: 'bulwark', ko: '가시 박힌 방패', desc: '구르기 시작 시 주변 적에게 14 피해' },
  { id: 'bloodmoon', ko: '핏빛 월광', desc: '광기 60% 이상일 때 치명타 확률 +12%' },
  { id: 'moth', ko: '죽음나방', desc: '피격 시 25% 확률로 공포 -10' },
  /* v2.4.0 신규 유물 6종 (총 37종) — 특수 3종 + 일반 3종 */
  { id: 'torn_map', ko: '찢어진 지도 조각', glyph: '🧭', special: true, desc: '다음 방 선택지가 3갈래 → 4갈래로 늘어난다 (문·미니맵·UI 정상 동작)' },
  { id: 'pack', ko: '도굴꾼의 등짐', glyph: '🎒', special: true, desc: '무기 스왑 슬롯이 2칸 → 3칸으로 확장된다 (PC 1/2/3 · 모바일 3슬롯)' },
  { id: 'rigged_dice', ko: '속임수 주사위', glyph: '🎲', special: true, desc: '보스의 축복 3택과 기묘 이벤트 선택지를 층당 1회 리롤할 수 있다' },
  { id: 'clotted_vial', ko: '굳은 피의 병', glyph: '🩸', desc: '출혈 피해 +35%' },
  { id: 'clock_spring', ko: '녹슨 태엽 스프링', glyph: '🔩', desc: '고유 스킬(Q) 쿨타임 -15%' },
  { id: 'brimstone_ember', ko: '유황 불씨', glyph: '🔥', desc: '화염·연소 도트 피해 +40% · 지속 +1초' }
];
const RELIC_MAP = {};
RELICS.forEach(r => RELIC_MAP[r.id] = r);

/* ---------------- v1.3 확정 유물 시너지 10종 (특정 유물 2종 보유 시 자동 발동) ---------------- */
const SYNERGIES = [
  { id: 'blood_rite', ko: '피의 성배 의식', icon: '🩸', relics: ['chalice', 'ring'], desc: '출혈 피해 +35%, 8킬마다 HP +1 추가 회복' },
  { id: 'dark_lantern', ko: '꺼지지 않는 등불', icon: '🕯️', relics: ['lantern', 'wick'], desc: '어둠 속 적 피해 +20%, 어둠의 추적자 출현 지연 (대신 횃불 소모 +10%)' },
  { id: 'mad_vow', ko: '광인의 서약', icon: '⛓️', relics: ['mask', 'coin'], desc: '광폭 지속 +1.5초, 공속 +15% (대신 받는 피해 +15%)' },
  { id: 'steel_shroud', ko: '강철의 수의', icon: '🛡️', relics: ['plate', 'shroud'], desc: '층당 1회 피격 피해 50% 감쇠' },
  { id: 'hunter_barrel', ko: '사냥꾼의 눈과 총열', icon: '🎯', relics: ['hunter', 'scope'], desc: '치명타 시 주변 25% 핏빛 파열, 탄속 +15%' },
  { id: 'dead_gold', ko: '망자의 황금률', icon: '🪙', relics: ['dice', 'fang'], desc: '코인 +15%, 보스 처치 시 젬 +1, 유해 회수 시 공포 -5' },
  { id: 'exec_nail', ko: '처형인의 대못', icon: '🔪', relics: ['claw', 'nail'], desc: '근접 치명타 시 1.5초 출혈 + 처치 시 구르기 쿨 -0.4초' },
  { id: 'light_gear', ko: '가벼운 톱니날개', icon: '⚡', relics: ['gear', 'feather'], desc: '구르기 직후 1.5초간 공속 +25% (구르기 쿨 +10%)' },
  { id: 'ghost_mirror', ko: '망령의 부서진 거울', icon: '💀', relics: ['hand', 'mirror'], desc: '시체 폭발 반경 +25%, 피격 반사 피해 +6' },
  { id: 'silent_sanctuary', ko: '침묵의 성소', icon: '🕯️', relics: ['bone', 'candle'], desc: '공포 50% 이상일 때 이동속도 +10%, 캠프·고해소 정화량 +15%' },
  /* v2.4.0 신규 유물 시너지 11종 (총 21종) — 대형/장비 연동 6종 + 소형 2유물 5종 */
  { id: 'blood_crusade', ko: '피의 대성전', icon: '🩸', relics: ['chalice', 'ring', 'seal', 'nail'], desc: '모든 근접 공격에 출혈 부여 · 5킬마다 HP +2 · 피해 +20%' },
  { id: 'crimson_banquet', ko: '핏빛 광기의 연회', icon: '🌕', relics: ['mask', 'bloodmoon', 'coin'], curseWeapon: true, desc: '광기 50% 이상일 때 치명타 확률 100% · 광폭 지속 +2초 (저주 무기 1개 이상 장착)' },
  { id: 'grim_collector', ko: '죽음의 수집가', icon: '💀', relics: ['dice', 'skull', 'fang', 'pack'], minWeapons: 3, desc: '3슬롯 가득 장착 시 보유 코인 100당 피해 +4% · 보스 젬 +2' },
  { id: 'cursed_reflector', ko: '저주 반사경', icon: '🪞', relics: ['mirror', 'shroud', 'plate'], weapons: ['kaleidoscope', 'grimoire', 'tarot'], desc: '반사 피해 3배 · 피격 시 30% 확률로 적 탄막 반사 (만화경·마도서·타로 중 1종 장착)' },
  { id: 'brimstone_hell', ko: '유황 지옥불', icon: '🔥', relics: ['brimstone_ember', 'viper'], weapons: ['flamer', 'leech_hive', 'brazier_flail'], desc: '연소+독 겹친 적 매 틱 폭발(8) · 처치 시 주변 전이 (화염방사기·혈포대·화로 중 1종 장착)' },
  { id: 'blood_coagulate', ko: '혈액 응고', icon: '🩸', relics: ['clotted_vial', 'chalice'], weapons: ['jester_scythe', 'cleaver'], desc: '출혈 적 타격 시 보호막 +2 · 출혈 적 피해 +18% (대낫창·도살도 중 1종 장착)' },
  { id: 'moth_flame', ko: '어둠의 나방불', icon: '🦋', relics: ['brimstone_ember', 'moth'], desc: '공포 감소 발동 시 주변 적에게 화염 폭발(14) + 연소' },
  { id: 'spring_charge', ko: '태엽 방패 돌격', icon: '🔩', relics: ['clock_spring', 'bulwark'], desc: '구르기 충돌 피해 2배(28) · 적중 시 Q 쿨타임 -0.8초' },
  { id: 'blood_pressure', ko: '혈압 과부하', icon: '🩸', relics: ['clotted_vial', 'seal'], desc: '최대 HP +15 추가 · 피격 시 주변 적 2초 출혈 반격' },
  { id: 'clockwork_rush', ko: '시한부 광속', icon: '⏳', relics: ['clock_spring', 'hourglass'], desc: '횃불 50% 이하일 때 Q 쿨타임 추가 -15% · 이동속도 +8%' },
  { id: 'blood_discount', ko: '피의 할인', icon: '🪙', relics: ['ledger', 'skull'], desc: '코인 강화 시 15% 확률로 무료 1회 추가 상승' }
];
const SYNERGY_MAP = {};
SYNERGIES.forEach(s => SYNERGY_MAP[s.id] = s);

/* ---------------- v2.2 보스의 축복 12종 ----------------
   층 보스(1·2·3층, 해금 이후 4층, 5~7층) 처치 시 축복 3택 중 1개를 고른다. 이미 얻은 축복은 후보에서 제외된다. */
const BLESSINGS = [
  { id: 'blood_butcher', ko: '피의 도살자', en: 'BLOOD BUTCHER', icon: 'bless_blood_butcher', col: '#d6453a', stat: { STR: 2 }, dmg: 0.08,
    effect: '근력 +2 · 근접/원거리 피해 +8%', desc: '근력 +2 · 근접/원거리 피해 +8%' },
  { id: 'gale_step', ko: '질풍의 발걸음', en: 'GALE STRIDE', icon: 'bless_gale_step', col: '#8fd6e8', stat: { SPD: 2 }, move: 0.08, rollCd: 0.12,
    effect: '공속 +2 · 이동속도 +8% · 구르기 쿨 -12%', desc: '공속 +2 · 이동속도 +8% · 구르기 쿨 -12%' },
  { id: 'iron_heart', ko: '강철 심장', en: 'IRON HEART', icon: 'bless_iron_heart', col: '#c9d2dc', stat: { VIT: 2 }, maxHp: 25, shield: 15,
    effect: '생명 +2 (최대 HP +25 & 즉시 25 회복) · 보호막 +15', desc: '생명 +2 (최대 HP +25 & 즉시 25 회복) · 보호막 +15' },
  { id: 'gold_grace', ko: '금화의 축복', en: 'GILDED GRACE', icon: 'bless_gold_grace', col: '#ffd76b', stat: { GREED: 2 }, crit: 0.06, coin: 0.20,
    effect: '탐욕 +2 · 치명타 +6% · 코인 획득 +20%', desc: '탐욕 +2 · 치명타 +6% · 코인 획득 +20%' },
  { id: 'third_eye', ko: '심연의 제3의 눈', en: 'ABYSSAL THIRD EYE', icon: 'bless_third_eye', col: '#b48bff', stat: { SANITY: 2 }, fearMadDown: 0.18, overcome: 0.12, frenzy: 0.10,
    effect: '정신 +2 · 공포/광기 상승량 -18% · 극복/광폭 보정↑', desc: '정신 +2 · 공포/광기 상승량 -18% · 극복/광폭 보정↑' },
  { id: 'blood_chalice', ko: '피의 성배', en: 'BLOOD CHALICE', icon: 'bless_blood_chalice', col: '#e0503a', lifesteal: { normal: 2, elite: 12 },
    effect: '적 처치 시 HP +2 흡혈 (보스·엘리트 +12)', desc: '적 처치 시 HP +2 흡혈 (보스·엘리트 +12)' },
  { id: 'chain_bulwark', ko: '사슬 철벽', en: 'CHAIN BULWARK', icon: 'bless_chain_bulwark', col: '#c9c2b0', barrier: { cd: 18, invuln: 1.2 }, dr: 0.10,
    effect: '피격 시 1회성 무적 방어막(쿨 18초) · 받는 피해 -10%', desc: '피격 시 1회성 무적 방어막(쿨 18초) · 받는 피해 -10%' },
  { id: 'undying_lamp', ko: '꺼지지 않는 등불', en: 'UNDYING LAMP', icon: 'bless_undying_lamp', col: '#ffb14a', torchDrain: 0.35, darkDmg: 0.15,
    effect: '횃불 소모 속도 -35% · 어둠 속 피해 +15%', desc: '횃불 소모 속도 -35% · 어둠 속 피해 +15%' },
  { id: 'twin_hourglass', ko: '쌍둥이 모래시계', en: 'TWIN HOURGLASS', icon: 'bless_twin_hourglass', col: '#e6c27a', skillCd: 0.18, reload: 0.20,
    effect: 'Q 고유 스킬 쿨타임 -18% · 재장전 속도 +20%', desc: 'Q 고유 스킬 쿨타임 -18% · 재장전 속도 +20%' },
  { id: 'thorn_crown', ko: '가시 면류관', en: 'THORN CROWN', icon: 'bless_thorn_crown', col: '#ffcf5a', thorns: 18, madDmg: 0.04,
    effect: '피격 시 주변 적에게 가시 피해(18) 반사 · 광기 10%마다 피해 +4%', desc: '피격 시 주변 적에게 가시 피해(18) 반사 · 광기 10%마다 피해 +4%' },
  { id: 'cursed_dice', ko: '저주받은 주사위', en: 'CURSED DICE', icon: 'bless_cursed_dice', col: '#ff8a6a', critDmgMul: 2.25, maxHpPct: -0.10,
    effect: '치명타 피해 배율 1.8× → 2.25× (단, 최대 HP -10%)', desc: '치명타 피해 배율 1.8× → 2.25× (단, 최대 HP -10%)' },
  { id: 'abyss_gauntlet', ko: '심연의 건틀릿', en: 'ABYSSAL GAUNTLET', icon: 'bless_abyss_gauntlet', col: '#9a6bff', bossEliteDmg: 0.18, pierce: 1,
    effect: '보스·엘리트 대상 피해 +18% · 투사체 관통 +1', desc: '보스·엘리트 대상 피해 +18% · 투사체 관통 +1' }
];
const BLESSING_MAP = {};
BLESSINGS.forEach(b => BLESSING_MAP[b.id] = b);

/* ---------------- v2.2 중간보스 16종 (층당 2종 중 1종 랜덤 출몰) ---------------- */
const MINIBOSS_BY_FLOOR = {
  1: ['mb_iron_maiden', 'mb_bone_necro'],
  2: ['mb_plague_pus', 'mb_rat_chimera'],
  3: ['mb_blood_zealot', 'mb_flayed_cerb'],
  4: ['mb_gold_exec', 'mb_vault_gargoyle'],
  5: ['mb_anchor_diver', 'mb_kraken_jailer'],
  6: ['mb_bone_weaver', 'mb_leech_queen'],
  7: ['mb_iron_torturer', 'mb_brazier_golem'],
  8: ['mb_void_exec', 'mb_eye_herald']
};
/* v2.2 기묘 이벤트 6종 — 비전투/탐험 방에 가끔 등장하는 선택지 오브젝트 */
const EVENT_CFG = { chance: 0.32, rooms: ['treasure', 'camp', 'altar', 'confession'] };
const EVENTS = [
  { id: 'blood_pact', ko: '피의 계약', en: 'BLOOD PACT', glyph: '🩸', col: '#c2282f',
    desc: '벽에 박힌 핏빛 문서가 속삭인다 — “최대 체력의 15%를 바치면, 이번 판 내내 피해가 15% 커진다.”',
    accept: '계약을 맺는다', acceptSub: '최대 HP -15% · 이번 판 피해 +15%', decline: '무시하고 지나간다' },
  { id: 'dark_candle', ko: '어둠의 촛불', en: 'DARK CANDLE', glyph: '🕯️', col: '#ffb14a',
    desc: '검은 촛농이 흐르는 촛불이 꺼져 가고 있다. 불을 손에 옮기면 어둠이 잠시 물러난다.',
    accept: '불을 옮긴다', acceptSub: '횃불 +45 · 광휘 6초 · 공포 +12%', decline: '그냥 둔다' },
  { id: 'cursed_chalice', ko: '저주받은 성배', en: 'CURSED CHALICE', glyph: '🏆', col: '#e0503a',
    desc: '핏빛으로 반쯤 찬 성배가 놓여 있다. 마시면 살이 차오르지만, 머릿속에 무언가가 깃든다.',
    accept: '성배를 마신다', acceptSub: 'HP 30% 회복 · 코인 +30 · 광기 +18%', decline: '지나간다' },
  { id: 'whispering_mirror', ko: '속삭이는 거울', en: 'WHISPERING MIRROR', glyph: '🪞', col: '#b48bff',
    desc: '깨진 거울 속 얼굴이 웃는다. 손을 대면 잊고 있던 유물 하나가 손에 쥐어진다.',
    accept: '거울에 손을 댄다', acceptSub: '유물 1종 획득 · 공포 +20%', decline: '돌아선다' },
  { id: 'greed_scale', ko: '탐욕의 저울', en: 'SCALE OF GREED', glyph: '⚖️', col: '#ffd76b',
    desc: '금화가 수북이 쌓인 저울이 기울어져 있다. 50코인을 걸면 운이 좋으면 두 배로 돌아온다.',
    accept: '50코인을 건다', acceptSub: '성공 시 +50코인 · 실패 시 50코인 잃고 광기 +10%', decline: '지나간다' },
  { id: 'bleeding_altar', ko: '피 흘리는 제단', en: 'BLEEDING ALTAR', glyph: '🩸', col: '#9a6bff',
    desc: '작은 제단 위로 피가 흐른다. 코인 90개와 피 조금을 바치면 GEM 3개를 정제할 수 있다.',
    accept: '제물을 바친다', acceptSub: '코인 -90 · HP -8% → +3 GEM', decline: '지나간다' }
];
const EVENT_MAP = {};
EVENTS.forEach(e => EVENT_MAP[e.id] = e);

/* ---------------- room types ---------------- */
const ROOMS = {
  battle:    { ko: '전투', en: 'BATTLE', tag: 't-battle', desc: '몬스터가 도사린다. 처치하면 코인과 아이템이 떨어진다.', icon: 'skull' },
  treasure:  { ko: '보물·무기', en: 'TREASURE', tag: 't-treasure', desc: '상자에서 새 무기·코인·유물을 얻을 수 있다.', icon: 'chest' },
  camp:      { ko: '캠프', en: 'CAMP', tag: 't-camp', desc: '진입 즉시 공포 0 정화 · 횃불 100% · HP 12% 회복 · 코인 강화.', icon: 'campfire' },
  confession:{ ko: '피의 고해소', en: 'CONFESSION', tag: 't-confession', desc: '광기를 씻어 HP 8% 회복, 또는 HP 10%·공포 +10%의 대가로 코인·힘과 치환한다.', icon: 'confession' },
  altar:     { ko: '젬 추출 제단', en: 'GEM ALTAR', tag: 't-altar', desc: '300 코인을 바쳐 10 GEM을 추출한다.', icon: 'altar' },
  rift:      { ko: '공허 균열', en: 'VOID RIFT', tag: 't-rift', desc: '고위험 엘리트 전투. 살아남으면 8~15 GEM.', icon: 'rift' },
  boss:      { ko: '층 보스', en: 'FLOOR BOSS', tag: 't-boss', desc: '층의 주인이 기다린다.', icon: 'boss' },
  miniboss:  { ko: '중간보스', en: 'MINIBOSS', tag: 't-boss', desc: '층의 절반 — 강력한 수문장이 기다린다. 처치하면 유물·고등급 무기·GEM을 확정 획득.', icon: 'boss' }
};
const BOSSES = {
  1: { id: 'boss_chain', ko: '사슬 집행자', en: 'CHAIN EXECUTIONER', gem: 10 },
  2: { id: 'boss_flesh', ko: '역병 살덩이 군주', en: 'PLAGUE FLESH LORD', gem: 20 },
  3: { id: 'boss_eye', ko: '심연의 눈알 거수', en: 'ABYSSAL EYE COLOSSUS', gem: 35 },
  4: { id: 'boss_void', ko: '동전의 공허왕', en: 'VOID KING OF COINS', gem: 60 },
  5: { id: 'boss_drowned', ko: '익사한 사슬 망령', en: 'DROWNED CHAIN WRAITH', gem: 80 },
  6: { id: 'boss_choir', ko: '비명 지르는 살점 덩어리', en: 'SHRIEKING FLESH AMALGAM', gem: 110 },
  7: { id: 'boss_seraph', ko: '생체 고문 세라핌', en: 'BIOMECHANICAL TORTURE SERAPH', gem: 150 },
  8: { id: 'boss_unmaker', ko: '공허의 소멸자', en: 'THE HOLLOW UNMAKER', gem: 200 }
};
const ROOM_DOOR_POOL = ['battle', 'battle', 'battle', 'treasure', 'treasure', 'camp', 'confession', 'altar', 'rift'];
/* 층별 특화 방 풀 — 3층은 심연 의식(고해소·제단·균열), 4층은 탐욕(보물·제단·균열) 비중↑ */
const FLOOR_ROOM_POOLS = {
  1: ROOM_DOOR_POOL,
  2: ['battle', 'battle', 'battle', 'treasure', 'treasure', 'camp', 'confession', 'altar', 'rift', 'rift'],
  3: ['battle', 'battle', 'battle', 'treasure', 'camp', 'confession', 'confession', 'altar', 'rift', 'rift'],
  4: ['battle', 'battle', 'battle', 'treasure', 'treasure', 'treasure', 'camp', 'altar', 'altar', 'rift', 'rift'],
  5: ['battle', 'battle', 'battle', 'treasure', 'treasure', 'camp', 'confession', 'altar', 'rift', 'rift'],
  6: ['battle', 'battle', 'battle', 'treasure', 'camp', 'confession', 'confession', 'altar', 'rift', 'rift'],
  7: ['battle', 'battle', 'battle', 'treasure', 'treasure', 'camp', 'altar', 'altar', 'rift', 'rift'],
  8: ['battle', 'battle', 'battle', 'battle', 'treasure', 'camp', 'confession', 'altar', 'rift', 'rift']
};
/* v2.0 층별 고유 잡몹 2종 (1~8층) */
const FLOOR_ENEMY_POOLS = {
  1: [['skeleton', 0.55], ['grave_wraith', 0.45]],
  2: [['ghoul', 0.50], ['maggot', 0.50]],
  3: [['cultist', 0.50], ['zealot', 0.50]],
  4: [['brute', 0.50], ['coin_specter', 0.50]],
  5: [['drowned_crawler', 0.55], ['barnacle_leech', 0.45]],
  6: [['blood_leech', 0.45], ['bone_warlock', 0.55]],
  7: [['iron_penitent', 0.50], ['saw_puppet', 0.50]],
  8: [['void_shade', 0.50], ['rift_stalker', 0.50]]
};
/* v2.0 층 전용 엘리트 1종 + 난입 확률 */
const FLOOR_ELITES = {
  1: 'coffin_bearer', 2: 'pus_abomination', 3: 'flesh_hound', 4: 'gold_exec',
  5: 'abyss_diver', 6: 'meat_choir', 7: 'iron_maiden', 8: 'bell_herald'
};
const ELITE_CFG = { baseChance: 0.30, perFloor: 0.0, maxChance: 0.42, riftChance: 0.70 };
/* v2.0 층별 환경 함정 (예고 → 발동 주기) */
const FLOOR_TRAPS = {
  1: { kind: 'spike', ko: '바닥 가시 함정', count: [2, 3], r: 52, dmg: 12, cycle: 2.8, warn: 0.75, active: 0.35, col: '#c9c2b0' },
  2: { kind: 'acid', ko: '산성 독웅덩이', count: [2, 4], r: 62, dmg: 9, cycle: 3.2, warn: 0.85, active: 1.15, col: '#9bdc4a', fear: 3 },
  3: { kind: 'rune', ko: '저주 핏빛 룬', count: [2, 4], r: 58, dmg: 14, cycle: 3.0, warn: 0.8, active: 0.4, col: '#c2282f', fear: 6 },
  4: { kind: 'voidrift', ko: '공허 균열', count: [2, 4], r: 56, dmg: 15, cycle: 2.7, warn: 0.72, active: 0.42, col: '#b48bff', pull: 95 },
  5: { kind: 'cage', ko: '물속 가시 철창', count: [3, 4], r: 56, dmg: 17, cycle: 2.5, warn: 0.68, active: 0.4, col: '#6fd6c8' },
  6: { kind: 'pendulum', ko: '진자 도끼·피구덩이', count: [3, 4], r: 60, dmg: 18, cycle: 2.4, warn: 0.66, active: 0.42, col: '#e0503a', pull: 110, fear: 4 },
  7: { kind: 'sawfloor', ko: '고문 가시·톱니 바닥', count: [3, 5], r: 58, dmg: 20, cycle: 2.3, warn: 0.62, active: 0.45, col: '#d99a4a' },
  8: { kind: 'vortex', ko: '심연 소용돌이 중력 균열', count: [3, 5], r: 64, dmg: 22, cycle: 2.2, warn: 0.6, active: 0.48, col: '#b48bff', pull: 160, fear: 5 }
};
/* v2.0 층별 환경 연출 (독안개·핏빛 재 등 앰비언트 파티클 + 발자국 바닥 질감) */
const FLOOR_AMB = {
  1: { kind: 'dust', col: '#8a7a68', col2: '#2c2420', rate: 0.10, foot: '#4a3f38' },
  2: { kind: 'fog', col: '#7fae5a', col2: '#1e3a1c', rate: 0.13, foot: '#3e6a34' },
  3: { kind: 'ash', col: '#c2282f', col2: '#4a0c12', rate: 0.13, foot: '#6a121a' },
  4: { kind: 'ash', col: '#d9a53a', col2: '#5a3e12', rate: 0.09, foot: '#5a4318' },
  5: { kind: 'water', col: '#6fd6c8', col2: '#1a3e44', rate: 0.12, foot: '#2a6a70' },
  6: { kind: 'ash', col: '#e0503a', col2: '#4a0c12', rate: 0.12, foot: '#7a1a18' },
  7: { kind: 'ember', col: '#ffb14a', col2: '#fff2c4', rate: 0.14, foot: '#3a3028' },
  8: { kind: 'void', col: '#b48bff', col2: '#24103e', rate: 0.12, foot: '#3a2460' }
};

/* ---------------- enemy templates (v2.0: 1~8층 층별 고유 몹·엘리트·보스) ---------------- */
const ENEMIES = {
  /* 1층 [잊힌 납골당] */
  skeleton:     { ko: '뼈 병사', hp: 62, spd: 82, dmg: 12, r: 16, atkCd: 1.05, windup: 0.34, reach: 48, coins: [4, 7], kind: 'melee' },
  grave_wraith: { ko: '묘지 망령', hp: 44, spd: 126, dmg: 11, r: 15, atkCd: 0.95, windup: 0.28, reach: 46, coins: [4, 7], kind: 'melee' },
  coffin_bearer: { ko: '저주받은 관지기', hp: 220, spd: 58, dmg: 22, r: 24, atkCd: 1.35, windup: 0.5, reach: 62, coins: [20, 30], kind: 'melee', elite: true },
  /* 2층 [역병 하수구] */
  ghoul:        { ko: '구울', hp: 44, spd: 138, dmg: 11, r: 15, atkCd: 0.85, windup: 0.24, reach: 44, coins: [4, 7], kind: 'melee' },
  maggot:       { ko: '산성 구더기', hp: 56, spd: 66, dmg: 11, r: 16, atkCd: 1.75, windup: 0.46, reach: 250, coins: [6, 10], kind: 'ranged', bspd: 240, proj: 'acid' },
  pus_abomination: { ko: '역병 종기 괴수', hp: 280, spd: 52, dmg: 24, r: 26, atkCd: 1.5, windup: 0.55, reach: 70, coins: [24, 34], kind: 'melee', elite: true },
  /* 3층 [피의 광신전] */
  cultist:      { ko: '피의 광신도', hp: 46, spd: 64, dmg: 12, r: 15, atkCd: 1.65, windup: 0.42, reach: 280, coins: [5, 9], kind: 'ranged', bspd: 265 },
  zealot:       { ko: '촛대 광신자', hp: 68, spd: 84, dmg: 15, r: 16, atkCd: 1.25, windup: 0.36, reach: 56, coins: [7, 11], kind: 'melee' },
  flesh_hound:  { ko: '살점폭발 사냥개', hp: 240, spd: 124, dmg: 22, r: 22, atkCd: 1.05, windup: 0.28, reach: 56, coins: [24, 34], kind: 'melee', elite: true },
  /* 4층 [공허의 왕좌] */
  brute:        { ko: '살덩이 거인', hp: 180, spd: 60, dmg: 24, r: 23, atkCd: 1.35, windup: 0.5, reach: 64, coins: [14, 22], kind: 'melee' },
  coin_specter: { ko: '저주 동전망령', hp: 78, spd: 80, dmg: 15, r: 16, atkCd: 1.5, windup: 0.42, reach: 265, coins: [12, 18], kind: 'ranged', bspd: 255, proj: 'gold' },
  gold_exec:    { ko: '황금 가시 집행자', hp: 340, spd: 62, dmg: 26, r: 25, atkCd: 1.3, windup: 0.5, reach: 78, coins: [30, 42], kind: 'melee', elite: true },
  /* 5층 [침수된 철제 감옥] */
  drowned_crawler: { ko: '익사한 사슬 기괴체', hp: 96, spd: 86, dmg: 17, r: 17, atkCd: 1.15, windup: 0.36, reach: 54, coins: [10, 15], kind: 'melee' },
  barnacle_leech:  { ko: '창백한 따개비 거머리', hp: 84, spd: 74, dmg: 15, r: 17, atkCd: 1.6, windup: 0.46, reach: 220, coins: [10, 15], kind: 'ranged', bspd: 240, proj: 'brine' },
  abyss_diver:     { ko: '닻 박힌 심해 잠수부', hp: 480, spd: 56, dmg: 28, r: 27, atkCd: 1.45, windup: 0.55, reach: 80, coins: [34, 46], kind: 'melee', elite: true },
  /* 6층 [피부 벗겨진 카타콤] */
  blood_leech:   { ko: '혈거머리', hp: 108, spd: 98, dmg: 19, r: 17, atkCd: 1.1, windup: 0.32, reach: 52, coins: [12, 17], kind: 'melee' },
  flayed_torso:  { ko: '피부 벗겨진 상체 기괴체', hp: 120, spd: 90, dmg: 20, r: 18, atkCd: 1.2, windup: 0.36, reach: 56, coins: [12, 18], kind: 'melee' },
  meat_choir:    { ko: '매달린 살점 합창단', hp: 520, spd: 48, dmg: 30, r: 28, atkCd: 1.55, windup: 0.55, reach: 240, coins: [38, 50], kind: 'ranged', bspd: 230, proj: 'ebolt', fan: 3, elite: true },
  /* 7층 [철의 고문 제단] */
  iron_penitent: { ko: '철가시 고행자', hp: 126, spd: 92, dmg: 21, r: 17, atkCd: 1.1, windup: 0.34, reach: 58, coins: [13, 19], kind: 'melee' },
  saw_puppet:    { ko: '녹슨 톱니 인형', hp: 112, spd: 100, dmg: 20, r: 17, atkCd: 0.95, windup: 0.28, reach: 54, coins: [13, 19], kind: 'melee' },
  iron_maiden:   { ko: '비명 지르는 아이언 메이든 바퀴', hp: 580, spd: 70, dmg: 32, r: 28, atkCd: 1.35, windup: 0.5, reach: 84, coins: [42, 56], kind: 'melee', elite: true },
  /* 8층 [공허의 밑바닥] */
  void_shade:   { ko: '공허의 망령', hp: 136, spd: 112, dmg: 23, r: 17, atkCd: 1.0, windup: 0.3, reach: 54, coins: [15, 21], kind: 'melee' },
  rift_stalker: { ko: '얼굴 없는 균열 추적자', hp: 150, spd: 108, dmg: 25, r: 18, atkCd: 0.95, windup: 0.28, reach: 56, coins: [15, 22], kind: 'melee' },
  bell_herald:  { ko: '심연의 종 선구자', hp: 660, spd: 54, dmg: 34, r: 28, atkCd: 1.5, windup: 0.55, reach: 260, coins: [48, 64], kind: 'ranged', bspd: 235, proj: 'voidorb', fan: 5, elite: true },
  /* v2.2 다크 마법사형 몹 3종 — A 피의 광신도(cultist 스프라이트 교체) · B 해골 흑마술사(신규) · C 저주 동전망령(coin_specter 스프라이트 교체) */
  bone_warlock: { ko: '해골 흑마술사', hp: 112, spd: 74, dmg: 19, r: 17, atkCd: 1.7, windup: 0.46, reach: 270, coins: [13, 19], kind: 'ranged', bspd: 250, proj: 'ebolt', fan: 3 },
  /* ============ v2.2 중간보스 16종 (층당 2종 중 1종 랜덤 출몰) ============ */
  /* 1층 — 철처녀 관지기 / 뼈종 네크로맨서 */
  mb_iron_maiden: { ko: '철처녀 관지기', en: 'IRON-MAIDEN COFFIN WARDEN', hp: 480, spd: 66, dmg: 20, r: 28, atkCd: 1.2, windup: 0.5, reach: 86, coins: [36, 48], kind: 'miniboss', miniboss: true, ai: ['slam', 'dash', 'zone'], proj: 'chain', bspd: 250, zone: 'flesh', zcol: '#c2282f', col: '#d6453a' },
  mb_bone_necro:  { ko: '뼈종 네크로맨서', en: 'BONE-BELL NECROMANCER', hp: 440, spd: 56, dmg: 18, r: 26, atkCd: 1.25, windup: 0.5, reach: 250, coins: [36, 48], kind: 'miniboss', miniboss: true, ai: ['fan', 'summon', 'ring'], proj: 'ebolt', bspd: 235, col: '#8fe0a0' },
  /* 2층 — 역병 종기 거수 / 하수구 쥐 키메라 */
  mb_plague_pus:  { ko: '역병 종기 거수', en: 'PLAGUE PUS COLOSSUS', hp: 660, spd: 50, dmg: 24, r: 30, atkCd: 1.3, windup: 0.52, reach: 92, coins: [46, 60], kind: 'miniboss', miniboss: true, ai: ['slam', 'zone', 'fan'], proj: 'acid', bspd: 240, zone: 'plague', zcol: '#9bdc4a', col: '#9bdc4a' },
  mb_rat_chimera: { ko: '하수구 쥐 키메라', en: 'SEWER RAT CHIMERA', hp: 600, spd: 96, dmg: 22, r: 27, atkCd: 1.1, windup: 0.46, reach: 80, coins: [46, 60], kind: 'miniboss', miniboss: true, ai: ['dash', 'fan', 'summon'], proj: 'acid', bspd: 250, col: '#c9b46a' },
  /* 3층 — 피의 제단 대광신자 / 가죽 벗겨진 삼두견 */
  mb_blood_zealot: { ko: '피의 제단 대광신자', en: 'BLOOD ALTAR HIGH-ZEALOT', hp: 820, spd: 76, dmg: 28, r: 27, atkCd: 1.25, windup: 0.5, reach: 260, coins: [56, 72], kind: 'miniboss', miniboss: true, ai: ['fan', 'ring', 'zone'], proj: 'ebolt', bspd: 250, zone: 'flesh', zcol: '#e0503a', col: '#ff5a4a' },
  mb_flayed_cerb:  { ko: '가죽 벗겨진 삼두견', en: 'FLAYED CERBERUS HOUND', hp: 780, spd: 112, dmg: 27, r: 28, atkCd: 1.05, windup: 0.42, reach: 84, coins: [56, 72], kind: 'miniboss', miniboss: true, ai: ['dash', 'slam', 'fan'], proj: 'blade', bspd: 265, col: '#e0503a' },
  /* 4층 — 황금 가시 집행자 / 저주받은 금고 가고일 */
  mb_gold_exec:    { ko: '황금 가시 집행자', en: 'GOLDEN SPIKE EXECUTIONER', hp: 1040, spd: 70, dmg: 32, r: 29, atkCd: 1.2, windup: 0.52, reach: 92, coins: [66, 84], kind: 'miniboss', miniboss: true, ai: ['slam', 'ring', 'line'], col: '#ffd76b' },
  mb_vault_gargoyle:{ ko: '저주받은 금고 가고일', en: 'CURSED VAULT GARGOYLE', hp: 980, spd: 58, dmg: 30, r: 30, atkCd: 1.3, windup: 0.5, reach: 250, coins: [66, 84], kind: 'miniboss', miniboss: true, ai: ['fan', 'summon', 'ring'], proj: 'gold', bspd: 245, col: '#b48bff' },
  /* 5층 — 심해 닻 잠수부 / 익사한 크라켄 간수 */
  mb_anchor_diver: { ko: '심해 닻 잠수부', en: 'ABYSSAL ANCHOR DIVER', hp: 1280, spd: 64, dmg: 38, r: 30, atkCd: 1.2, windup: 0.52, reach: 94, coins: [80, 100], kind: 'miniboss', miniboss: true, ai: ['dash', 'slam', 'fan'], proj: 'brine', bspd: 250, col: '#5ad6e0' },
  mb_kraken_jailer: { ko: '익사한 크라켄 간수', en: 'DROWNED KRAKEN JAILER', hp: 1220, spd: 60, dmg: 36, r: 29, atkCd: 1.3, windup: 0.5, reach: 250, coins: [80, 100], kind: 'miniboss', miniboss: true, ai: ['fan', 'zone', 'ring'], proj: 'brine', bspd: 240, zone: 'brine', zcol: '#4fc6d0', col: '#4fc6d0' },
  /* 6층 — 뼈 거미 직공 / 진홍 거머리 여왕 */
  mb_bone_weaver: { ko: '뼈 거미 직공', en: 'FLAYED BONE WEAVER', hp: 1520, spd: 104, dmg: 43, r: 28, atkCd: 1.05, windup: 0.42, reach: 250, coins: [92, 114], kind: 'miniboss', miniboss: true, ai: ['ring', 'dash', 'fan'], proj: 'blade', bspd: 260, col: '#e6d8c0' },
  mb_leech_queen: { ko: '진홍 거머리 여왕', en: 'CRIMSON LEECH MATRIARCH', hp: 1600, spd: 62, dmg: 42, r: 31, atkCd: 1.25, windup: 0.5, reach: 96, coins: [92, 114], kind: 'miniboss', miniboss: true, ai: ['slam', 'zone', 'summon'], proj: 'ebolt', bspd: 240, zone: 'flesh', zcol: '#e0503a', col: '#c2282f' },
  /* 7층 — 철톱 고문관 / 타오르는 화로 골렘 */
  mb_iron_torturer: { ko: '철톱 고문관', en: 'IRON SAW TORTURER', hp: 1860, spd: 78, dmg: 48, r: 30, atkCd: 1.15, windup: 0.48, reach: 92, coins: [104, 128], kind: 'miniboss', miniboss: true, ai: ['dash', 'slam', 'fan'], proj: 'blade', bspd: 270, col: '#d99a4a' },
  mb_brazier_golem: { ko: '타오르는 화로 골렘', en: 'BLAZING BRAZIER GOLEM', hp: 1940, spd: 54, dmg: 47, r: 32, atkCd: 1.3, windup: 0.52, reach: 250, coins: [104, 128], kind: 'miniboss', miniboss: true, ai: ['ring', 'zone', 'slam'], proj: 'ebolt', bspd: 245, zone: 'flesh', zcol: '#ff8a3a', col: '#ff8a3a' },
  /* 8층 — 공허 균열 집행자 / 심연의 눈 전령 */
  mb_void_exec:    { ko: '공허 균열 집행자', en: 'VOID RIFT EXECUTIONER', hp: 2260, spd: 86, dmg: 54, r: 30, atkCd: 1.1, windup: 0.46, reach: 92, coins: [118, 146], kind: 'miniboss', miniboss: true, ai: ['line', 'dash', 'ring'], proj: 'voidorb', bspd: 255, col: '#b48bff' },
  mb_eye_herald:   { ko: '심연의 눈 전령', en: 'ELDRITCH EYE HERALD', hp: 2200, spd: 60, dmg: 52, r: 30, atkCd: 1.3, windup: 0.5, reach: 260, coins: [118, 146], kind: 'miniboss', miniboss: true, ai: ['fan', 'ring', 'summon'], proj: 'voidorb', bspd: 240, col: '#b48bff' },
  /* 어둠의 추적자 */
  stalker:  { ko: '추적자', hp: 120, spd: 104, dmg: 17, r: 17, atkCd: 1.05, windup: 0.3, reach: 48, coins: [10, 17], kind: 'stalker' },
  /* 보스 1~4층 */
  boss_chain: { ko: '사슬 집행자', hp: 1100, spd: 68, dmg: 26, r: 36, atkCd: 1.25, windup: 0.5, reach: 98, coins: [60, 85], kind: 'boss', boss: 1 },
  boss_flesh: { ko: '역병 살덩이 군주', hp: 1900, spd: 46, dmg: 28, r: 44, atkCd: 1.35, windup: 0.55, reach: 118, coins: [85, 120], kind: 'boss', boss: 2 },
  boss_eye:   { ko: '심연의 눈알 거수', hp: 3200, spd: 52, dmg: 34, r: 52, atkCd: 1.25, windup: 0.55, reach: 112, coins: [120, 160], kind: 'boss', boss: 3 },
  boss_void:  { ko: '동전의 공허왕', hp: 4600, spd: 58, dmg: 40, r: 50, atkCd: 1.2, windup: 0.5, reach: 118, coins: [150, 200], kind: 'boss', boss: 4 },
  /* 보스 5~8층 [진·심연] */
  boss_drowned: { ko: '익사한 사슬 망령', hp: 6000, spd: 54, dmg: 42, r: 46, atkCd: 1.2, windup: 0.5, reach: 120, coins: [200, 260], kind: 'boss', boss: 5 },
  boss_choir:   { ko: '비명 지르는 살점 덩어리', hp: 7200, spd: 44, dmg: 46, r: 52, atkCd: 1.3, windup: 0.55, reach: 130, coins: [240, 300], kind: 'boss', boss: 6 },
  boss_seraph:  { ko: '생체 고문 세라핌', hp: 8600, spd: 58, dmg: 50, r: 50, atkCd: 1.2, windup: 0.5, reach: 130, coins: [280, 350], kind: 'boss', boss: 7 },
  boss_unmaker: { ko: '공허의 소멸자', hp: 10000, spd: 52, dmg: 54, r: 54, atkCd: 1.15, windup: 0.5, reach: 140, coins: [320, 420], kind: 'boss', boss: 8 }
};

/* ---------------- weapon attack identity (v1.2 — 종류별 이펙트 완전 분리) ----------------
   style/muzzle/flame = 공격 이펙트 정체성, hit = 타격 이펙트 종류, col = 타격 포인트 색.
   실제 판정 범위(사거리·각도)는 WTYPES 의 range/arc 및 PROJ_SHAPE 를 그대로 사용한다. */
const WEAPON_FX = {
  greatsword:    { style: 'greatsword', hit: 'slash',  col: '#c2282f' },
  cleaver:       { style: 'cleaver',    hit: 'slash',  col: '#a81c24' },
  twin_daggers:  { style: 'twin',       hit: 'pierce', col: '#d9cdb2' },
  mace:          { style: 'blunt',      hit: 'blunt',  col: '#c9a45c' },
  axe:           { style: 'axe',        hit: 'slash',  col: '#7a1018' },
  rapier:        { style: 'rapier',     hit: 'pierce', col: '#cfd8e2' },
  whip:          { style: 'whip',       hit: 'lash',   col: '#8a8f96' },
  halberd:       { style: 'halberd',    hit: 'slash',  col: '#9aa8b8' },
  shotgun:       { muzzle: 'shotgun',   hit: 'gun',    col: '#ffd76b' },
  flamer:        { flame: true,         hit: 'flame',  col: '#ff8a3a' },
  harpoon:       { muzzle: 'harpoon',   hit: 'pierce', col: '#b0c0cc' },
  throwing_axes: { muzzle: 'throw',     hit: 'slash',  col: '#d9cdb2' },
  revolver:      { muzzle: 'revolver',  hit: 'gun',    col: '#ffd76b' },
  musket:        { muzzle: 'musket',    hit: 'gun',    col: '#ffe08a' },
  bone_staff:    { muzzle: 'bone',      hit: 'arcane', col: '#b48bff' },
  grimoire:      { muzzle: 'grimoire',  hit: 'arcane', col: '#ff5a5a' },
  crossbow:      { muzzle: 'crossbow',  hit: 'bolt',   col: '#c59bff' },
  tarot:         { muzzle: 'tarot',     hit: 'arcane', col: '#ff8ac0' },
  /* v2.4.0 신규 이색 무기 9종 */
  chainsaw:      { style: 'chainsaw',   hit: 'slash',  col: '#d9a45a' },
  gauntlet:      { style: 'twin',       hit: 'blunt',  col: '#e0c8a0' },
  jester_scythe: { style: 'jester',     hit: 'slash',  col: '#ff3a4a' },
  parry_katana:  { style: 'katana',     hit: 'pierce', col: '#ff8a8a' },
  brazier_flail: { style: 'greatsword', hit: 'flame',  col: '#ff8a3a' },
  kaleidoscope:  { muzzle: 'kaleido',   hit: 'arcane', col: '#8fe8ff' },
  leech_hive:    { muzzle: 'leech',     hit: 'pierce', col: '#e04a5a' },
  horn_cannon:   { muzzle: 'horn',      hit: 'arcane', col: '#ff3a5a' },
  gatling:       { muzzle: 'gatling',   hit: 'gun',    col: '#ffd76b' },
  /* v2.5.3 신규 무기 4종 */
  chakram:       { muzzle: 'chakram',   hit: 'slash',  col: '#ff4a5a' },
  meteor_hammer: { style: 'blunt',      hit: 'blunt',  col: '#d9a45c' },
  bone_boomerang:{ muzzle: 'boomerang', hit: 'slash',  col: '#e6dcc2' },
  kusarigama:    { style: 'whip',       hit: 'slash',  col: '#ff5a5a' },
  /* v2.5.4 신규 무기 — 고딕 대가위: 전용 X자 가위질 궤적(shears) + 중앙선 진홍 섬광 */
  giant_shears:  { style: 'shears',     hit: 'slash',  col: '#e6e0d6' },
  /* v2.5.6 신규 무기 2종 — 나선 랜스(송곳 찌르기 궤적 · 소닉 충격파 고리 2겹) · 쌍월 방천화극(쌍월 베기) */
  spiral_lance:  { style: 'lance',      hit: 'pierce', col: '#ff5a6a' },
  double_halberd:{ style: 'moonhalberd', hit: 'slash', col: '#e6e0d6' },
  /* v2.5.9 신규 무기 5종 */
  ruin_maul:        { style: 'maul',   hit: 'blunt',  col: '#ff7a3a' },
  wind_claws:       { style: 'twin',   hit: 'slash',  col: '#7fe6e0' },
  blood_tower_shield:{ style: 'blunt', hit: 'blunt',  col: '#d9a45c' },
  avarice_scales:   { style: 'scales', hit: 'blunt',  col: '#ffd76b' },
  halo_wheel:       { muzzle: 'halo',  hit: 'arcane', col: '#ffe08a' },
  /* v2.6.2 전용 무기 — 서약의 강철검: 마법·오라 없는 순수 백철/은빛 검선 */
  oath_steel_sword: { style: 'oath', hit: 'slash', col: '#dfe9f2' },
  /* v2.6.4 신규 무기 2종 — 달궈진 쐐기 망치(붉은 쇳가루 불티 내려찍기) · 성당 대분침(황동·흑철 시계바늘 찌르기) */
  cross_peen_hammer:    { style: 'forge', hit: 'blunt', col: '#ff8a3a' },
  cathedral_clock_hand: { style: 'clock', hit: 'slash', col: '#f0d68a' },
  /* v2.6.5 성벽의 장궁 — 강철 화살촉(bolt) · 황갈 주목 활 시위 톤 */
  wall_longbow:         { muzzle: 'bow', hit: 'bolt', col: '#e8c66a' }
};

/* ---------------- projectile hit shapes (1:1 — 그려지는 실루엣과 동일한 판정 도형) ---------------- */
const PROJ_SHAPE = {
  /* player — box: fwd/back(진행축 ±)/hw(횡반폭), circle: r */
  pellet:        { k: 'box', fwd: 10, back: 9, hw: 3.8 },
  revolver:      { k: 'box', fwd: 12, back: 22.5, hw: 4.6 },
  musket:        { k: 'box', fwd: 27.5, back: 27.5, hw: 6.5 },
  crossbow:      { k: 'box', fwd: 29.5, back: 25, hw: 8 },
  harpoon:       { k: 'box', fwd: 31.5, back: 28.8, hw: 11 },
  throwing_axes: { k: 'circle', r: 18 },
  bone_staff:    { k: 'circle', r: 15 },
  grimoire:      { k: 'circle', r: 11.5 },
  tarot:         { k: 'circle', r: 17 },
  coin:          { k: 'circle', r: 12.5 },
  /* v2.4.0 신규 투사체 */
  kaleidoscope:  { k: 'circle', r: 13 },
  /* v2.5.3 신규 투사체 — 차크람(혈월 차크람·혈월 분열 난무) · 뼈톱 부메랑 */
  chakram:       { k: 'circle', r: 17 },
  bone_boomerang:{ k: 'circle', r: 17 },
  leech_hive:    { k: 'circle', r: 12 },
  horn_cannon:   { k: 'circle', r: 15 },
  gatling:       { k: 'box', fwd: 14, back: 10, hw: 3.2 },
  /* v2.5.9 신규 투사체 — 성흔의 만다라 광륜(회전 황금 성흔 고리) */
  halo_wheel:    { k: 'circle', r: 16 },
  /* v2.6.5 신규 투사체 — 성벽의 장궁 화살(긴 강철 촉 화살 · 차지 시 확대) */
  wall_longbow:  { k: 'box', fwd: 28, back: 24, hw: 5.2 },
  /* enemy */
  ebolt:         { k: 'box', fwd: 11, back: 15, hw: 12.8 },
  chain:         { k: 'box', fwd: 14.2, back: 22.5, hw: 14 },
  eye:           { k: 'circle', r: 12.5 },
  gold:          { k: 'circle', r: 11.5 },
  acid:          { k: 'circle', r: 12.5 },
  /* v2.0 심연 보스·몹 투사체 */
  brine:         { k: 'circle', r: 12 },
  blade:         { k: 'box', fwd: 15, back: 18, hw: 7.5 },
  voidorb:       { k: 'circle', r: 13 }
};

/* ---------------- v2.3.4 무기 유형별 장착 그립/자세 (한 손 파지 통일 + 7계열 idle 자세) ----------------
   v2.3.4: 양손 일체형 파츠 11종의 두 번째 손을 제거해 '한 손 + 무기'로 통일 — twoHand 는 전 무기 false.
   pose = 무기 7계열(heavy 대검·도끼·철퇴·도살도 · twin 쌍단검 · thrust 레이피어·할버드·작살 · gun 총기 5종 ·
          cast 해골 지팡이·마도서·타로 · lash 채찍 · throw 투척 도끼)의 평소 들기 자세.
   tilt = 평소 무기 각도(rad, 우향 기준) · crouch = 평소 웅크림(px) · lean = 평소 몸통 기울기(rad) · sc = 크기 배율.
   · heavy : 어깨 위/뒤로 비스듬히 걸친다(조준 방향과 무관한 어깨걸침 각도)
   · twin  : 몸 앞쪽 낮게 두 자루를 X자로 엇갈려 쥔다(보조 손 각도 TWIN_OFF_TILT)
   · thrust: 앞으로 낮고 길게 수평으로 겨눈다(aim + 얕은 각도, 살짝 웅크려 낮게)
   · gun   : 허리·가슴 높이에서 조준선과 나란히 수평 정조준(aim)
   · cast  : 지팡이는 몸 옆에 비스듬히 세워들고, 마도서·타로는 가슴 앞에 펼쳐 든다
   · lash  : 채찍을 몸 옆 낮게 감아 든다
   · throw : 투척 도끼를 어깨 위로 들어 올려 던질 준비 */
const TWIN_OFF_TILT = 0.56;
const WEAPON_POSE = {
  greatsword:    { pose: 'heavy',  twoHand: false, tilt: -2.26, px: 8,  py: -46, sc: 1.0,  lean: 0.02,  crouch: 0 },
  cleaver:       { pose: 'heavy',  twoHand: false, tilt: -2.38, px: 8,  py: -42, sc: 1.0,  lean: 0.02,  crouch: 0 },
  axe:           { pose: 'heavy',  twoHand: false, tilt: -2.12, px: 8,  py: -44, sc: 1.0,  lean: 0.02,  crouch: 0 },
  mace:          { pose: 'heavy',  twoHand: false, tilt: -2.44, px: 9,  py: -38, sc: 1.0,  lean: 0.03,  crouch: 0 },
  twin_daggers:  { pose: 'twin',   twoHand: false, tilt: -0.36, px: 10, py: -30, sc: 1.0,  lean: 0.06,  crouch: 5 },
  rapier:        { pose: 'thrust', twoHand: false, tilt: -0.08, px: 12, py: -38, sc: 1.0,  lean: -0.02, crouch: 2 },
  halberd:       { pose: 'thrust', twoHand: false, tilt: -0.12, px: 10, py: -38, sc: 1.0,  lean: -0.03, crouch: 3 },
  harpoon:       { pose: 'thrust', twoHand: false, tilt: -0.05, px: 10, py: -38, sc: 1.0,  lean: -0.035,crouch: 2 },
  whip:          { pose: 'lash',   twoHand: false, tilt: -0.42, px: 11, py: -35, sc: 1.0,  lean: 0.04,  crouch: 1 },
  bone_staff:    { pose: 'cast',   twoHand: false, tilt: -1.05, px: 11, py: -36, sc: 1.0,  lean: 0.01,  crouch: 0 },
  shotgun:       { pose: 'gun',    twoHand: false, tilt: 0.0,   px: 11, py: -40, sc: 1.0,  lean: 0.0,   crouch: 0 },
  musket:        { pose: 'gun',    twoHand: false, tilt: -0.01, px: 10, py: -41, sc: 1.0,  lean: 0.0,   crouch: 0 },
  revolver:      { pose: 'gun',    twoHand: false, tilt: 0.0,   px: 12, py: -40, sc: 1.0,  lean: 0.0,   crouch: 0 },
  crossbow:      { pose: 'gun',    twoHand: false, tilt: -0.02, px: 10, py: -39, sc: 1.0,  lean: 0.0,   crouch: 0 },
  flamer:        { pose: 'gun',    twoHand: false, tilt: 0.01,  px: 11, py: -38, sc: 1.0,  lean: 0.0,   crouch: 0 },
  throwing_axes: { pose: 'throw',  twoHand: false, tilt: -1.22, px: 12, py: -42, sc: 1.0,  lean: -0.03, crouch: 0 },
  grimoire:      { pose: 'cast',   twoHand: false, tilt: -0.36, px: 13, py: -34, sc: 1.0,  lean: 0.03,  crouch: 0 },
  tarot:         { pose: 'cast',   twoHand: false, tilt: -0.42, px: 13, py: -34, sc: 1.0,  lean: 0.03,  crouch: 0 },
  /* v2.4.0 신규 무기 9종 */
  chainsaw:      { pose: 'gun',    twoHand: false, tilt: 0.02,  px: 10, py: -36, sc: 1.0,  lean: 0.01,  crouch: 2 },
  gauntlet:      { pose: 'twin',   twoHand: false, tilt: -0.16, px: 10, py: -30, sc: 1.0,  lean: 0.06,  crouch: 5 },
  jester_scythe: { pose: 'thrust', twoHand: false, tilt: -0.22, px: 10, py: -38, sc: 1.0,  lean: -0.03, crouch: 3 },
  parry_katana:  { pose: 'thrust', twoHand: false, tilt: -0.14, px: 11, py: -34, sc: 1.0,  lean: 0.02,  crouch: 4 },
  brazier_flail: { pose: 'heavy',  twoHand: false, tilt: -2.18, px: 9,  py: -42, sc: 1.0,  lean: 0.02,  crouch: 0 },
  kaleidoscope:  { pose: 'cast',   twoHand: false, tilt: -0.52, px: 12, py: -34, sc: 1.0,  lean: 0.02,  crouch: 0 },
  leech_hive:    { pose: 'gun',    twoHand: false, tilt: 0.02,  px: 11, py: -36, sc: 1.0,  lean: 0.0,   crouch: 0 },
  horn_cannon:   { pose: 'gun',    twoHand: false, tilt: -0.04, px: 10, py: -38, sc: 1.0,  lean: 0.0,   crouch: 0 },
  gatling:       { pose: 'gun',    twoHand: false, tilt: 0.0,   px: 10, py: -37, sc: 1.0,  lean: 0.0,   crouch: 2 },
  /* v2.5.3 신규 무기 4종 */
  chakram:       { pose: 'throw',  twoHand: false, tilt: -1.05, px: 12, py: -40, sc: 1.0,  lean: -0.02, crouch: 1 },
  meteor_hammer: { pose: 'heavy',  twoHand: false, tilt: -2.22, px: 9,  py: -42, sc: 1.0,  lean: 0.02,  crouch: 0 },
  bone_boomerang:{ pose: 'throw',  twoHand: false, tilt: -1.16, px: 12, py: -41, sc: 1.0,  lean: -0.02, crouch: 0 },
  kusarigama:    { pose: 'thrust', twoHand: false, tilt: -0.24, px: 10, py: -38, sc: 1.0,  lean: -0.02, crouch: 3 },
  /* v2.5.4 신규 무기 1종 */
  giant_shears:  { pose: 'heavy',  twoHand: false, tilt: -2.30, px: 8,  py: -44, sc: 1.0,  lean: 0.02,  crouch: 0 },
  /* v2.5.6 신규 무기 2종 */
  spiral_lance:  { pose: 'thrust', twoHand: false, tilt: -0.10, px: 10, py: -38, sc: 1.0,  lean: -0.03, crouch: 3 },
  double_halberd:{ pose: 'heavy',  twoHand: false, tilt: -2.20, px: 8,  py: -44, sc: 1.0,  lean: 0.02,  crouch: 0 },
  /* v2.5.9 신규 무기 5종 */
  ruin_maul:     { pose: 'heavy',  twoHand: false, tilt: -2.34, px: 8,  py: -44, sc: 1.0,  lean: 0.02,  crouch: 0 },
  wind_claws:    { pose: 'twin',   twoHand: false, tilt: -0.30, px: 10, py: -30, sc: 1.0,  lean: 0.06,  crouch: 5 },
  blood_tower_shield: { pose: 'heavy', twoHand: false, tilt: -2.28, px: 8, py: -42, sc: 1.0, lean: 0.02, crouch: 0 },
  avarice_scales:{ pose: 'heavy',  twoHand: false, tilt: -2.18, px: 8,  py: -44, sc: 1.0,  lean: 0.02,  crouch: 0 },
  halo_wheel:    { pose: 'cast',   twoHand: false, tilt: -0.56, px: 11, py: -34, sc: 1.0,  lean: 0.02,  crouch: 0 },
  /* v2.6.2 전용 무기 1종 */
  oath_steel_sword: { pose: 'heavy', twoHand: false, tilt: -2.22, px: 8,  py: -44, sc: 1.0,  lean: 0.02,  crouch: 0 },
  /* v2.6.4 신규 무기 2종 */
  cross_peen_hammer:    { pose: 'heavy',  twoHand: false, tilt: -2.28, px: 9,  py: -42, sc: 1.0,  lean: 0.02,  crouch: 0 },
  cathedral_clock_hand: { pose: 'thrust', twoHand: false, tilt: -0.10, px: 12, py: -38, sc: 1.0,  lean: -0.02, crouch: 2 },
  /* v2.6.5 성벽의 장궁 — 활을 앞으로 수평으로 들어 조준(gun 계열 자세) */
  wall_longbow:         { pose: 'gun',    twoHand: false, tilt: -0.02, px: 10, py: -39, sc: 1.0,  lean: 0.0,   crouch: 0 }
};

/* v2.3.1 고퀄 먹선·셀음영 무기 스프라이트 메타 (art_src/v231/w_<type>.webp, 긴 변 320px)
   grip = 손으로 쥐는 지점(스프라이트 px), grip2 = 원본 양손 파지 시 보조 손 위치(순수 무기 참고 메타),
   len = H=96 캐릭터 기준 화면 길이(등급 0) — v2.3.4: 2등신 SD 체형에 맞게 전 무기 크기 비율 보정(특히 지팡이·할버드·작살·대검·머스킷·산탄총) */
const WEAPON_SPRITE = {
  greatsword:    { key: 'w_greatsword',    w: 320, h: 88,  grip: [62, 46],   grip2: [28, 46],   len: 82 },
  axe:           { key: 'w_axe',           w: 320, h: 120, grip: [86, 62],   grip2: [40, 62],   len: 80 },
  mace:          { key: 'w_mace',          w: 320, h: 99,  grip: [84, 62],   grip2: [38, 62],   len: 70 },
  cleaver:       { key: 'w_cleaver',       w: 320, h: 97,  grip: [78, 50],   grip2: [32, 50],   len: 72 },
  twin_daggers:  { key: 'w_twin_daggers',  w: 320, h: 76,  grip: [68, 46],   grip2: null,       len: 50 },
  halberd:       { key: 'w_halberd',       w: 320, h: 75,  grip: [162, 39],  grip2: [58, 39],   len: 102 },
  harpoon:       { key: 'w_harpoon',       w: 320, h: 48,  grip: [142, 26],  grip2: [42, 26],   len: 90 },
  rapier:        { key: 'w_rapier',        w: 320, h: 77,  grip: [42, 42],   grip2: null,       len: 84 },
  revolver:      { key: 'w_revolver',      w: 320, h: 149, grip: [58, 105],  grip2: null,       len: 46 },
  shotgun:       { key: 'w_shotgun',       w: 320, h: 93,  grip: [100, 48],  grip2: [205, 46],  len: 64 },
  musket:        { key: 'w_musket',        w: 320, h: 73,  grip: [112, 40],  grip2: [198, 34],  len: 96 },
  crossbow:      { key: 'w_crossbow',      w: 320, h: 173, grip: [112, 108], grip2: [192, 104], len: 68 },
  flamer:        { key: 'w_flamer',        w: 320, h: 118, grip: [62, 80],   grip2: [168, 78],  len: 76 },
  bone_staff:    { key: 'w_bone_staff',    w: 320, h: 70,  grip: [75, 33],   grip2: [32, 45],   len: 86 },
  grimoire:      { key: 'w_grimoire',      w: 320, h: 227, grip: [55, 165],  grip2: null,       len: 56 },
  tarot:         { key: 'w_tarot',         w: 320, h: 296, grip: [92, 222],  grip2: null,       len: 52 },
  whip:          { key: 'w_whip',          w: 320, h: 60,  grip: [55, 36],   grip2: null,       len: 88 },
  throwing_axes: { key: 'w_throwing_axes', w: 320, h: 129, grip: [82, 44],   grip2: null,       len: 42 },
  /* v2.4.0 신규 무기 9종 — 스프라이트 실측 후 w/h/grip/len 확정 */
  chainsaw: { key: 'w_chainsaw', w: 320, h: 95, grip: [36, 58], grip2: null, len: 60 },
  gauntlet: { key: 'w_gauntlet', w: 320, h: 175, grip: [160, 96], grip2: null, len: 48 },
  jester_scythe: { key: 'w_jester_scythe', w: 320, h: 166, grip: [68, 78], grip2: null, len: 100 },
  parry_katana: { key: 'w_parry_katana', w: 320, h: 78, grip: [92, 44], grip2: null, len: 104 },
  brazier_flail: { key: 'w_brazier_flail', w: 320, h: 108, grip: [33, 79], grip2: null, len: 78 },
  kaleidoscope: { key: 'w_kaleidoscope', w: 320, h: 136, grip: [60, 67], grip2: null, len: 54 },
  leech_hive: { key: 'w_leech_hive', w: 320, h: 118, grip: [46, 74], grip2: null, len: 58 },
  horn_cannon: { key: 'w_horn_cannon', w: 320, h: 144, grip: [52, 76], grip2: null, len: 94 },
  gatling: { key: 'w_gatling', w: 320, h: 140, grip: [86, 52], grip2: null, len: 98 },
  /* v2.5.3 신규 무기 4종 — 스프라이트 실측 후 w/h/grip/len 확정 */
  chakram: { key: 'w_chakram', w: 320, h: 320, grip: [40, 166], grip2: null, len: 44 },
  meteor_hammer: { key: 'w_meteor_hammer', w: 320, h: 108, grip: [64, 54], grip2: null, len: 92 },
  bone_boomerang: { key: 'w_bone_boomerang', w: 320, h: 136, grip: [128, 48], grip2: null, len: 66 },
  kusarigama: { key: 'w_kusarigama', w: 320, h: 177, grip: [135, 72], grip2: null, len: 74 },
  /* v2.5.4 신규 무기 1종 — 스프라이트 실측 후 w/h/grip/len 확정 */
  giant_shears: { key: 'w_giant_shears', w: 320, h: 147, grip: [48, 88], grip2: null, len: 62 },
  /* v2.5.6 신규 무기 2종 — 스프라이트 실측 후 w/h/grip/len 확정 */
  spiral_lance: { key: 'w_spiral_lance', w: 320, h: 60, grip: [112, 29], grip2: null, len: 101 },
  double_halberd: { key: 'w_double_halberd', w: 320, h: 89, grip: [110, 44], grip2: null, len: 89 },
  /* v2.5.9 실측 — w_ 스프라이트 실측 후 w/h/grip/len 확정 */
  ruin_maul: { key: 'w_ruin_maul', w: 320, h: 152, grip: [80, 75], grip2: null, len: 103 },
  wind_claws: { key: 'w_wind_claws', w: 320, h: 144, grip: [6, 77], grip2: null, len: 63 },
  blood_tower_shield: { key: 'w_blood_tower_shield', w: 170, h: 320, grip: [24, 152], grip2: null, len: 59 },
  avarice_scales: { key: 'w_avarice_scales', w: 320, h: 129, grip: [125, 62], grip2: null, len: 95 },
  halo_wheel: { key: 'w_halo_wheel', w: 320, h: 312, grip: [14, 150], grip2: null, len: 57 },
  /* v2.6.2 실측 — w_ 스프라이트 실측 후 w/h/grip/len 확정 */
  oath_steel_sword: { key: 'w_oath_steel_sword', w: 320, h: 102, grip: [44, 41], grip2: null, len: 91 },
  /* v2.6.4 실측 — w_ 스프라이트 실측 후 w/h/grip/len 확정 */
  cross_peen_hammer: { key: 'w_cross_peen_hammer', w: 320, h: 157, grip: [116, 76], grip2: null, len: 97 },
  cathedral_clock_hand: { key: 'w_cathedral_clock_hand', w: 320, h: 50, grip: [76, 25], grip2: null, len: 93 },
  /* v2.6.5 실측 — w_ 스프라이트 실측 후 w/h/grip/len 확정 */
  wall_longbow: { key: 'w_wall_longbow', w: 148, h: 320, grip: [83, 160], grip2: null, len: 40 }
};

/* v2.3.2 '손+무기' 일체형 파츠 메타 (art_src/v232/hw_<type>.webp, 긴 변 320px)
   v2.3.4: 양손 11종은 두 번째 손을 제거한 '주 손 1개 + 무기' 일체형 파츠(한 손 파지 통일), 쌍단검은 손 1개 + 단검 1자루(양손에 각 1개).
   grip = 주 손 파지 피벗(파츠 px — 캐릭터 주 손 위치 _handX/_handY 에 그대로 안착),
   s = w_<type> 대비 파츠의 무기 배율(표시 크기 보정 k = k_w / s) — v2.5.2: 전 27종 SD 체형(키 96px) 비례 보정,
       과대했던 카드(tarot)·마도서(grimoire)·나팔포(horn_cannon)·석궁·개틀링·권갑·대낫창·카타나·화염방사기·도살도·레이피어·리볼버·머스킷·혈포대를 s↑(전체 파츠 축소)로 손에 맞게 조정
   align = 파츠 그림 안에서 w_<type> 이 놓인 실측 배율(v2.5.2 이전 s 값 — 파츠↔w_ 정합 QA 전용, 미기재 시 s 사용),
   len = w_ 무기 화면 길이(등급 0),
   off = 파츠 캔버스 안에서 w_<type> 이 놓인 픽셀 오프셋(정합 실측 — QA 손 픽셀 검증용) */
const HAND_WEAPON_SPRITE = {
  greatsword:    { key: 'hw_greatsword',    w: 320, h: 114, grip: [ 76,  46], s: 0.995, len: 82,  off: [ 1, 1] },
  axe:           { key: 'hw_axe',           w: 320, h: 130, grip: [ 62,  58], s: 1.000, len: 80,  off: [-1, 1] },
  mace:          { key: 'hw_mace',          w: 320, h: 138, grip: [ 62,  52], s: 0.990, len: 70,  off: [ 2, 1] },
  cleaver:       { key: 'hw_cleaver',       w: 320, h: 156, grip: [100,  48], s: 1.060, align: 0.995, len: 72,  off: [ 1, 1] },
  twin_daggers:  { key: 'hw_twin_daggers',  w: 320, h: 130, grip: [ 60,  46], s: 1.000, len: 50,  off: [ 0, 1] },
  halberd:       { key: 'hw_halberd',       w: 320, h:  82, grip: [162,  45], s: 0.995, len: 102, off: [ 1, 6] },
  harpoon:       { key: 'hw_harpoon',       w: 320, h:  96, grip: [160,  28], s: 0.995, len: 90,  off: [ 1, 1] },
  rapier:        { key: 'hw_rapier',        w: 320, h:  92, grip: [ 52,  58], s: 1.040, align: 0.980, len: 84,  off: [ 8, 16] },
  revolver:      { key: 'hw_revolver',      w: 320, h: 156, grip: [ 76, 102], s: 0.900, align: 0.880, len: 46,  off: [38, 1] },
  shotgun:       { key: 'hw_shotgun',       w: 320, h: 107, grip: [ 86,  62], s: 0.995, len: 64,  off: [ 1, 1] },
  musket:        { key: 'hw_musket',        w: 320, h:  85, grip: [ 82,  46], s: 1.045, align: 0.995, len: 96,  off: [ 1, 1] },
  crossbow:      { key: 'hw_crossbow',      w: 320, h: 175, grip: [112, 106], s: 1.250, align: 1.000, len: 68,  off: [ 0, 1] },
  flamer:        { key: 'hw_flamer',        w: 320, h: 125, grip: [ 86,  62], s: 1.020, align: 0.895, len: 76,  off: [33, 1] },
  bone_staff:    { key: 'hw_bone_staff',    w: 320, h: 79,  grip: [ 77,  44], s: 0.964, len: 86,  off: [ 6, 6] },
  grimoire:      { key: 'hw_grimoire',      w: 320, h: 197, grip: [ 56, 122], s: 1.430, align: 0.860, len: 56,  off: [44, 1] },
  tarot:         { key: 'hw_tarot',         w: 253, h: 320, grip: [ 98, 220], s: 1.420, align: 0.780, len: 52,  off: [ 2, 2] },
  whip:          { key: 'hw_whip',          w: 320, h: 111, grip: [ 55,  40], s: 1.000, len: 88,  off: [ 0, 1] },
  throwing_axes: { key: 'hw_throwing_axes', w: 320, h: 164, grip: [ 86,  48], s: 1.000, len: 42,  off: [ 0, 17] },
  /* v2.4.0 신규 무기 9종 — 파츠 실측 후 w/h/grip/s/off 확정 (긴 변 320px) */
  chainsaw: { key: 'hw_chainsaw', w: 320, h: 87, grip: [36, 44], s: 0.890, len: 60, off: [35, 1] },
  gauntlet: { key: 'hw_gauntlet', w: 320, h: 157, grip: [177, 90], s: 1.190, align: 0.894, len: 48, off: [34, 0] },
  jester_scythe: { key: 'hw_jester_scythe', w: 320, h: 167, grip: [68, 78], s: 1.100, align: 0.993, len: 100, off: [1, 1] },
  parry_katana: { key: 'hw_parry_katana', w: 320, h: 92, grip: [58, 50], s: 1.100, align: 0.993, len: 104, off: [1, 2] },
  brazier_flail: { key: 'hw_brazier_flail', w: 320, h: 129, grip: [56, 76], s: 0.994, len: 78, off: [1, 1] },
  kaleidoscope: { key: 'hw_kaleidoscope', w: 320, h: 154, grip: [102, 60], s: 0.898, len: 54, off: [27, 0] },
  leech_hive: { key: 'hw_leech_hive', w: 320, h: 107, grip: [78, 66], s: 1.035, align: 0.880, len: 58, off: [37, 1] },
  horn_cannon: { key: 'hw_horn_cannon', w: 320, h: 204, grip: [100, 132], s: 1.410, align: 0.960, len: 94, off: [13, 3] },
  gatling: { key: 'hw_gatling', w: 320, h: 126, grip: [34, 44], s: 1.080, align: 0.887, len: 98, off: [35, 1] },
  /* v2.5.3 신규 무기 4종 — 파츠 실측 후 w/h/grip/s/off 확정 (긴 변 320px) */
  chakram: { key: 'hw_chakram', w: 320, h: 287, grip: [ 72, 148], s: 0.886, len: 44, off: [36, 1] },
  meteor_hammer: { key: 'hw_meteor_hammer', w: 320, h: 132, grip: [ 65,  54], s: 0.991, len: 92, off: [2, 0] },
  bone_boomerang: { key: 'hw_bone_boomerang', w: 320, h: 204, grip: [128,  49], s: 0.994, len: 66, off: [1, 1] },
  kusarigama: { key: 'hw_kusarigama', w: 320, h: 178, grip: [135,  72], s: 0.993, len: 74, off: [1, 1] },
  /* v2.5.4 신규 무기 1종 — 파츠 실측 후 w/h/grip/s/off 확정 (긴 변 320px) */
  giant_shears: { key: 'hw_giant_shears', w: 320, h: 129, grip: [ 84,  77], s: 0.8611, len: 62, off: [43, 1] },
  /* v2.5.6 신규 무기 2종 — 파츠 실측 후 w/h/grip/s/off 확정 (긴 변 320px) */
  spiral_lance: { key: 'hw_spiral_lance', w: 320, h: 113, grip: [112, 30], s: 0.9952, len: 101, off: [1, 1] },
  double_halberd: { key: 'hw_double_halberd', w: 320, h: 115, grip: [110, 46], s: 0.994, len: 89, off: [1, 2] },
  /* v2.5.9 실측 — 파츠 실측 후 w/h/grip/s/off 확정 (긴 변 320px) */
  ruin_maul: { key: 'hw_ruin_maul', w: 320, h: 164, grip: [80, 76], s: 0.9928, len: 103, off: [1, 1] },
  wind_claws: { key: 'hw_wind_claws', w: 320, h: 125, grip: [51, 67], s: 0.8522, len: 63, off: [46, 1] },
  blood_tower_shield: { key: 'hw_blood_tower_shield', w: 207, h: 320, grip: [62, 152], s: 0.9940, len: 59, off: [38, 1] },
  avarice_scales: { key: 'hw_avarice_scales', w: 320, h: 130, grip: [125, 62], s: 0.9980, len: 95, off: [0, 0] },
  halo_wheel: { key: 'hw_halo_wheel', w: 320, h: 270, grip: [56, 129], s: 0.8620, len: 57, off: [44, 0] },
  /* v2.6.2 실측 — 파츠 실측 후 w/h/grip/s/off 확정 (긴 변 320px) */
  oath_steel_sword: { key: 'hw_oath_steel_sword', w: 320, h: 109, grip: [45, 42], s: 0.9980, len: 91, off: [1, 1] },
  /* v2.6.4 실측 — 파츠 실측 후 w/h/grip/s/off 확정 (긴 변 320px) */
  cross_peen_hammer: { key: 'hw_cross_peen_hammer', w: 320, h: 186, grip: [116, 76], s: 0.9928, len: 97, off: [1, 1] },
  cathedral_clock_hand: { key: 'hw_cathedral_clock_hand', w: 320, h: 99, grip: [76, 26], s: 0.9940, len: 93, off: [1, 1] },
  /* v2.6.5 실측 — 파츠 실측 후 w/h/grip/s/off 확정 (긴 변 320px) */
  wall_longbow: { key: 'hw_wall_longbow', w: 84, h: 320, grip: [59, 160], s: 0.9928, len: 40, off: [30, 1] }
};

/* v2.3.0 무기 쥔 손 좌표 — H=96 렌더 기준 픽셀(몸통 중심 x 앞쪽+, 발바닥 기준 위쪽 y+).
   idle = 로비 hero 초상(인게임 대기와 동일 이미지)의 오른손, w = 24프레임 시트 걷기 0..11, a = 공격 0..11.
   (프레임 실측 + 오버레이 검수 보정 — tools/measure_hand_anchor.py) */
const HAND_ANCHOR = {
  exec    : { idle: [14,33],
             w: [[21.0,30.0],[16.0,32.5],[11.6,36.7],[13.5,36.8],[18.5,30.6],[21.0,30.3],[21.0,30.0],[16.0,34.7],[12.2,25.3],[14.1,37.8],[18.5,29.1],[21.0,30.6]],
             a: [[17.9,28.1],[18.5,39.9],[-6.0,50.0],[9.0,71.0],[28.0,35.4],[30.5,38.5],[22.3,33.3],[16.0,29.0],[24.8,26.5],[22.9,29.7],[21.0,30.6],[17.9,28.7]] },
  powder  : { idle: [25,31],
             w: [[16.0,34.1],[17.9,30.6],[19.1,32.2],[26.7,32.5],[13.5,31.4],[24.2,29.4],[17.2,31.9],[19.8,29.4],[19.8,35.4],[24.8,32.8],[12.8,32.8],[23.6,29.4]],
             a: [[22.9,28.7],[18.5,39.5],[21.7,40.4],[23.0,56.0],[28.0,44.8],[23.0,56.0],[28.0,48.3],[28.6,47.1],[22.0,56.0],[33.0,52.1],[23.0,56.0],[22.3,28.7]] },
  flag    : { idle: [14,29],
             w: [[16.6,25.6],[9.7,22.4],[10.3,25.9],[11.6,25.1],[15.3,26.5],[16.6,25.9],[17.2,24.6],[12.2,25.9],[11.6,28.7],[8.4,19.6],[16.0,25.9],[16.6,25.6]],
             a: [[14.1,27.5],[17.9,39.0],[21.0,28.7],[19.8,27.5],[14.7,35.5],[21.0,47.1],[18.5,38.6],[21.0,28.7],[19.1,27.2],[15.3,36.5],[21.0,47.1],[14.1,27.5]] },
  plague  : { idle: [15,30],
             w: [[21.0,33.5],[18.5,27.8],[14.7,33.8],[19.1,34.1],[12.2,20.2],[19.8,33.2],[20.4,32.8],[16.0,33.8],[17.9,36.9],[14.1,21.5],[14.1,20.8],[19.8,36.0]],
             a: [[16.0,32.5],[16.0,33.2],[25.5,38.2],[25.5,46.4],[29.9,47.4],[17.2,44.8],[26.1,38.5],[25.5,45.8],[29.9,47.4],[17.9,44.5],[25.5,38.5],[16.6,32.5]] },
  abyss   : { idle: [21,32],
             w: [[24.8,31.3],[16.6,23.7],[20.4,29.7],[20.4,31.3],[26.7,32.8],[27.3,32.5],[23.0,34.0],[17.2,34.7],[22.3,36.9],[24.2,39.2],[25.5,20.0],[26.1,37.3]],
             a: [[24.8,31.6],[26.1,48.9],[20.0,41.0],[30.0,42.0],[26.1,24.3],[34.9,53.7],[34.9,59.1],[32.0,46.0],[33.0,46.0],[32.4,48.3],[24.0,33.0],[24.2,35.4]] },
  grave   : { idle: [17,33],
             w: [[21.0,30.9],[14.7,25.6],[16.0,30.3],[14.7,30.8],[19.8,30.6],[20.4,30.6],[11.6,30.6],[17.9,30.3],[11.6,23.4],[11.6,23.3],[14.7,30.9],[12.2,33.2]],
             a: [[19.1,43.3],[17.2,34.7],[15.3,43.6],[21.7,54.9],[31.8,42.3],[31.1,46.7],[17.9,31.3],[15.3,48.3],[22.9,39.8],[29.9,47.7],[6.5,22.5],[19.8,43.3]] },
  wraith  : { idle: [20,38],
             w: [[20.4,34.1],[17.9,29.9],[19.1,33.8],[20.4,36.6],[12.2,40.3],[19.1,34.1],[17.2,32.0],[19.1,32.8],[19.8,36.0],[16.0,33.2],[18.5,34.1],[21.7,34.1]],
             a: [[19.1,34.7],[22.0,51.0],[22.0,66.0],[23.0,52.0],[22.0,66.0],[23.0,52.0],[22.0,66.0],[17.2,46.7],[13.5,27.5],[14.0,46.0],[22.0,66.0],[19.1,34.1]] },
  inq     : { idle: [17,33],
             w: [[17.9,28.4],[16.6,26.8],[16.0,29.4],[17.9,30.0],[10.9,35.0],[18.5,29.1],[10.9,34.9],[14.1,31.6],[15.3,31.3],[17.2,29.7],[10.3,37.0],[17.2,28.7]],
             a: [[18.5,42.9],[12.0,25.0],[26.1,38.5],[22.9,41.7],[21.7,42.9],[19.8,43.6],[10.0,32.0],[19.8,36.9],[4.0,62.0],[21.7,24.9],[20.4,30.6],[17.9,42.6]] },
  iron    : { idle: [22,35],
             w: [[23.6,32.2],[20.4,36.0],[21.0,35.7],[33.0,39.8],[16.0,39.2],[26.1,33.5],[20.4,35.7],[21.0,35.1],[32.4,39.2],[26.1,36.3],[18.5,37.3],[23.6,33.2]],
             a: [[21.7,31.9],[18.0,22.0],[23.6,55.6],[0.0,73.0],[0.0,73.0],[8.0,14.0],[8.0,10.0],[12.0,14.0],[26.7,35.7],[26.1,40.7],[25.5,39.5],[21.7,34.7]] },
  fortune : { idle: [18,30],
             w: [[10.9,25.4],[14.1,24.2],[16.6,20.8],[19.8,23.7],[17.9,30.3],[18.5,29.1],[13.5,20.5],[16.0,20.8],[21.7,24.0],[11.6,27.7],[18.5,30.0],[19.1,31.6]],
             a: [[19.1,21.5],[12.0,40.0],[13.0,43.0],[12.0,42.0],[29.2,52.8],[24.8,36.3],[17.0,34.0],[27.3,52.7],[22.3,32.4],[28.6,46.9],[24.2,25.9],[19.1,21.5]] },
  hound   : { idle: [20,29],
             w: [[22.3,29.1],[24.8,26.5],[16.6,29.1],[17.9,30.9],[21.7,29.1],[15.3,27.5],[16.6,29.1],[16.6,28.7],[16.6,31.9],[21.7,33.8],[17.2,28.7],[17.2,29.7]],
             a: [[22.3,28.1],[28.6,37.6],[29.2,35.1],[33.0,47.1],[31.8,32.8],[24.8,44.2],[22.9,44.2],[18.5,44.5],[28.6,37.6],[28.6,35.7],[33.7,47.4],[20.4,27.8]] },
  bank    : { idle: [14,24],
             w: [[16.0,24.3],[10.3,19.3],[12.2,24.9],[12.2,26.2],[16.0,24.7],[14.0,24.0],[11.6,24.3],[12.2,24.6],[13.5,25.3],[16.0,24.9],[14.0,24.0],[9.7,26.1]],
             a: [[14.7,23.1],[10.3,23.7],[17.0,50.0],[12.0,55.0],[7.0,55.0],[12.0,12.0],[6.0,8.0],[8.0,7.0],[19.8,38.2],[18.5,30.9],[17.2,25.8],[14.1,25.9]] },
  tormentor: { idle: [19, 33], w: [[22.3,30.9],[17.2,35.4],[17.9,41.1],[21.0,30.0],[24.2,31.6],[22.9,29.7],[22.3,30.3],[18.5,29.1],[24.2,32.8],[23.6,32.2],[18.5,39.8],[21.7,30.9]], a: [[19.8,27.8],[18.5,37.3],[16.0,37.9],[27.3,38.5],[26.1,34.7],[28.0,40.4],[26.1,39.8],[18.5,38.5],[18.5,38.5],[17.2,39.2],[23.6,36.0],[19.8,28.4]] },
  violinist: { idle: [14, 30], w: [[18.5,25.9],[16.0,32.0],[16.0,31.0],[20.4,29.7],[17.2,26.5],[16.6,26.5],[15.0,31.0],[15.0,31.0],[15.0,32.0],[18.5,26.5],[18.5,25.3],[16.0,26.5]], a: [[15.0,30.0],[12.0,55.0],[12.0,55.0],[23.6,47.4],[27.3,52.4],[22.9,46.1],[27.3,49.3],[27.3,51.2],[23.6,46.1],[22.3,32.8],[17.9,25.3],[14.1,30.3]] },
  mirror_witch: { idle: [16, 32], w: [[21.7,34.1],[17.0,36.0],[17.0,36.0],[21.0,35.0],[20.4,36.0],[20.4,33.5],[17.9,37.9],[18.0,36.0],[21.0,35.0],[20.0,34.0],[18.5,39.8],[19.1,37.9]], a: [[16.0,35.0],[20.4,53.1],[18.0,48.0],[25.5,77.7],[21.0,46.1],[29.9,53.7],[29.9,53.7],[29.9,54.3],[29.9,47.4],[28.0,43.6],[19.8,35.4],[16.0,35.0]] },
  leech_host: { idle: [20, 30], w: [[22.0,29.0],[24.0,29.0],[23.0,29.0],[21.0,30.0],[21.0,31.0],[24.0,28.0],[24.0,29.0],[23.0,29.0],[23.0,30.0],[22.0,30.0],[21.0,29.0],[22.0,28.0]], a: [[22.0,30.0],[24.8,32.2],[20.0,32.0],[20.0,32.0],[34.9,47.4],[30.5,48.0],[30.5,51.8],[30.5,52.4],[28.0,44.2],[28.6,42.3],[28.6,42.3],[22.0,30.0]] },
  jester: { idle: [17, 32], w: [[21.0,32.2],[21.0,32.0],[22.0,32.0],[22.0,32.0],[21.7,30.9],[22.9,30.9],[21.0,32.0],[22.0,32.0],[22.0,32.0],[21.0,32.0],[21.0,32.2],[21.0,32.0]], a: [[18.0,32.0],[12.0,42.0],[29.2,41.7],[25.5,54.3],[28.6,36.0],[24.8,54.9],[26.7,53.7],[19.1,65.1],[26.0,36.0],[25.0,36.0],[20.0,34.0],[18.0,32.0]]  },
  /* v2.5.3 신규 5직업 */
  bloodmoon: { idle: [24, 39], w: [[19.1,32.2],[14.1,30.9],[15.3,36.6],[16.6,38.5],[11.6,34.1],[17.2,36.6],[12.2,33.5],[14.1,36],[17.2,37.3],[10.9,27.8],[10.9,26.5],[17.2,37.9]], a: [[16,36],[20.4,39.8],[22.3,41.1],[21.7,49.3],[24.8,39.8],[27.3,51.8],[26.1,41.1],[23.6,36],[21.7,32.2],[21,34.1],[13.5,47.4],[15.3,36.6]] },
  ash_keeper: { idle: [20, 35], w: [[18.5,34.1],[15.3,41.1],[17.9,44.8],[20.4,37.9],[20.4,36],[20.4,35.4],[14.1,42.9],[17.9,43.6],[17.2,46.1],[19.1,35.4],[21.7,35.4],[20.4,34.7]], a: [[17.9,34.1],[14.7,50.5],[11.6,51.8],[13.5,50.5],[15.3,28.4],[26.7,55.6],[18.5,55.6],[16.6,44.8],[16.6,44.2],[21,46.1],[21,55.6],[17.9,34.1]] },
  chain_warden: { idle: [26, 36], w: [[25.5,37.9],[19.8,30.3],[23.6,35.4],[24.8,38.5],[14.7,34.7],[26.7,36],[19.8,30.9],[23.6,35.4],[24.2,37.3],[14.7,36],[26.1,35.4],[25.5,37.3]], a: [[25.5,36.6],[15.3,51.8],[15.3,51.8],[16,51.8],[16.6,29.1],[28,34.1],[26.1,34.1],[23.6,34.7],[28,36.6],[28,39.8],[26.7,47.4],[25.5,36.6]] },
  bone_collector: { idle: [23, 25], w: [[19.8,27.2],[17.9,47.4],[17.2,46.1],[21,27.2],[16,48.6],[19.8,27.2],[17.9,46.1],[17.9,46.1],[21,29.1],[21,29.1],[15.3,52.4],[20.4,27.8]], a: [[18.5,26.5],[24.8,28.4],[25.5,30.9],[26.1,39.8],[28.6,45.5],[29.2,36.6],[26.1,29.7],[28,32.8],[21.7,27.2],[23.6,29.7],[21.7,43.6],[18.5,26.5]] },
  thorn_chainer: { idle: [23, 36], w: [[22.3,35.4],[19.8,29.1],[21,37.3],[19.1,33.5],[22.9,35.4],[22.3,35.4],[19.8,29.7],[21,33.5],[22.3,36.6],[22.3,35.4],[15.3,34.7],[22.9,35.4]], a: [[21,34.7],[20.4,37.9],[22.9,46.7],[22.9,42.3],[23.6,34.7],[26.7,54.3],[27.3,61.9],[31.8,59.4],[32.4,53.7],[24.2,32.2],[22.3,33.5],[21.7,34.7]] },
  /* v2.5.4 신규 23번째 직업 — 신규 1직업 */
  cursed_tailor: { idle: [12, 31], w: [[18.5,32.8],[14.1,27.8],[14.1,31.0],[17.2,37.9],[12.5,21.5],[18.5,32.8],[14.0,29.0],[14.0,27.0],[16.6,33.5],[17.2,32.8],[14.0,24.0],[17.2,32.2]], a: [[13.5,30.0],[26.1,39.8],[26.1,51.2],[26.7,51.2],[26.7,48.0],[21.0,54.9],[20.4,37.3],[17.2,37.9],[21.7,32.2],[24.8,39.2],[21.0,36.0],[13.5,30.0]] },
  /* v2.5.6 신규 직업 — 실측 HAND_ANCHOR (v2.5.6 1차: blood_knight·horn_halberdier·blind_iaido) */
  blood_knight: { idle: [14, 33], w: [[17.0,36.0],[18.3,37.9],[22.1,32.2],[20.2,37.9],[15.1,34.1],[25.2,32.2],[17.6,37.9],[23.3,31.6],[20.2,37.9],[25.9,35.4],[25.2,32.2],[24.6,32.8]], a: [[20.2,30.3],[12.0,27.2],[24.6,48.6],[32.2,49.3],[30.9,46.1],[30.9,48.6],[30.9,54.3],[-22.0,58.0],[-22.0,58.0],[24.0,36.0],[23.3,35.4],[20.8,34.1]] },
  horn_halberdier: { idle: [16, 33], w: [[25.2,31.6],[25.2,30.3],[18.3,30.3],[18.9,37.9],[14.5,37.9],[15.1,37.9],[17.6,27.2],[24.6,30.9],[21.4,36.0],[16.4,37.9],[24.0,32.2],[22.7,31.6]], a: [[24.6,32.8],[21.4,26.5],[-14.0,36.0],[-16.0,46.0],[-16.0,46.0],[12.0,34.0],[14.0,35.0],[11.0,37.0],[18.3,37.9],[29.0,37.9],[18.9,26.5],[24.0,33.5]] },
  blind_iaido: { idle: [14, 32], w: [[20.8,36.0],[16.4,26.5],[15.7,34.7],[22.1,37.9],[13.2,35.4],[20.8,34.7],[15.1,27.2],[17.6,35.4],[21.4,37.9],[14.5,26.5],[15.7,33.5],[20.2,36.6]], a: [[14.5,26.5],[13.9,26.5],[-4.0,27.0],[-4.0,27.0],[35.4,56.2],[32.2,55.6],[32.8,55.6],[17.0,50.0],[17.0,51.0],[14.5,34.7],[17.0,30.9],[15.1,26.5]] },
  monster_butcher: { idle: [14, 32], w: [[25.2,34.7],[23.0,35.0],[24.6,32.2],[24.6,34.7],[24.0,33.5],[24.0,32.8],[17.6,37.9],[23.3,32.2],[24.0,33.5],[23.3,34.1],[24.0,32.2],[20.8,32.2]], a: [[22.1,30.3],[13.9,26.5],[10.0,51.0],[13.0,73.0],[16.0,72.0],[26.5,23.4],[25.2,23.4],[18.9,25.9],[25.2,31.6],[25.9,35.4],[25.0,54.0],[22.1,35.4]] },
  blood_brawler: { idle: [16, 34], w: [[22.7,31.6],[20.0,35.0],[19.0,36.0],[20.0,34.0],[19.0,35.0],[19.0,36.0],[18.0,35.0],[20.0,36.0],[20.0,38.0],[18.0,36.0],[18.0,36.0],[22.0,32.0]], a: [[24.0,55.0],[25.0,55.0],[32.2,54.3],[24.6,48.6],[23.3,45.5],[21.4,53.7],[22.7,49.9],[25.2,41.7],[24.0,37.3],[28.0,45.0],[22.0,51.0],[17.0,57.0]] },
  mask_duelist: { idle: [14, 32], w: [[13.0,33.0],[12.6,31.6],[15.1,34.1],[14.5,36.0],[18.3,32.2],[18.9,31.6],[13.0,32.0],[13.9,33.5],[15.1,36.0],[18.3,35.4],[13.0,32.0],[12.0,34.0]], a: [[15.7,36.0],[17.6,32.8],[29.6,52.4],[32.8,46.7],[33.4,46.1],[33.4,46.1],[33.4,46.1],[30.3,46.7],[24.6,34.7],[22.1,34.1],[15.1,35.4],[15.7,36.0]] },
  /* v2.5.7 2차 신규 5직업 — 실측 HAND_ANCHOR */
  sulfur_pyro: { idle: [20, 33], w: [[15.7,37.9],[21.4,30.3],[20.2,34.1],[24.0,35.4],[14.5,37.9],[15.7,37.9],[15.7,37.9],[21.4,32.8],[20.8,33.5],[25.9,36.0],[25.9,34.7],[15.7,37.9]], a: [[24.8,34.7],[19.1,42.3],[19.8,48.6],[18.5,48.0],[17.9,49.9],[19.1,47.4],[17.2,54.3],[18.5,53.7],[21.0,44.8],[20.4,44.2],[26.1,36.0],[22.3,34.1]] },
  forbidden_scribe: { idle: [13, 27], w: [[18.9,27.8],[12.0,35.4],[13.9,30.9],[15.7,27.8],[13.2,37.9],[18.9,27.2],[12.6,36.0],[13.2,37.9],[17.0,29.1],[18.3,28.4],[12.0,36.6],[11.3,37.3]], a: [[16.0,28.4],[19.1,42.3],[19.1,42.3],[20.4,55.6],[28.6,55.6],[24.2,54.9],[25.5,54.3],[22.9,52.4],[22.3,29.1],[16.0,41.1],[17.9,27.8],[16.6,27.8]] },
  citadel_arbalist: { idle: [21, 34], w: [[15.7,35.4],[18.3,32.2],[22.1,32.8],[23.3,35.4],[24.6,34.7],[24.6,34.7],[15.7,35.4],[21.4,32.8],[22.7,34.1],[22.7,34.7],[24.0,34.7],[15.1,37.9]], a: [[19.8,34.7],[23.6,53.7],[22.3,60.0],[22.3,61.3],[25.5,61.3],[24.2,42.9],[23.6,44.2],[24.2,43.6],[25.5,59.4],[24.8,37.9],[22.3,36.0],[20.4,33.5]] },
  freischutz: { idle: [16, 31], w: [[22.1,30.9],[18.3,29.7],[17.6,29.7],[21.4,34.1],[12.6,26.5],[21.4,30.9],[15.1,26.5],[17.0,29.1],[18.9,34.1],[20.2,35.4],[22.1,34.7],[13.9,26.5]], a: [[16.0,31.0],[28.6,61.3],[26.7,58.7],[26.1,58.1],[24.8,59.4],[24.8,41.7],[25.5,36.6],[24.2,52.4],[27.3,60.0],[27.3,59.4],[23.6,32.8],[16.0,31.0]] },
  heavy_gunner: { idle: [23, 35], w: [[17.6,37.9],[18.9,37.9],[26.5,34.7],[27.1,37.3],[27.1,35.4],[27.1,34.7],[18.3,37.9],[27.7,34.1],[19.5,34.7],[27.1,35.4],[17.6,37.9],[17.6,36.6]], a: [[28.0,34.7],[27.3,37.9],[28.0,47.4],[26.7,46.1],[26.7,45.5],[26.7,45.5],[26.7,45.5],[26.7,45.5],[26.7,44.8],[26.7,44.8],[25.5,36.6],[23.6,34.7]] },
  /* v2.5.9 5대 극단 화신 — 실측 HAND_ANCHOR */
  ruin_avatar: { idle: [26, 30], w: [[21.7,54.9],[22.3,42.9],[23.6,37.9],[24.8,39.2],[24.8,29.1],[21.0,54.3],[21.0,63.2],[23.6,36.6],[22.9,39.2],[27.3,32.2],[24.8,30.9],[21.0,63.2]], a: [[26.1,29.1],[24.2,60.0],[26.7,55.6],[21.7,72.6],[22.3,74.5],[31.1,47.4],[28.0,45.5],[29.2,25.9],[29.9,29.7],[28.0,37.3],[28.0,39.2],[26.1,29.1]] },
  gale_avatar: { idle: [24, 35], w: [[20.4,34.7],[15.7,29.1],[16.6,32.8],[16.0,34.7],[10.7,27.2],[20.4,34.1],[15.7,27.2],[19.1,33.5],[16.6,37.9],[12.0,30.9],[12.0,29.1],[19.1,37.3]], a: [[24.8,32.2],[27.3,36.6],[28.6,53.1],[24.2,37.9],[22.9,47.4],[29.2,57.5],[18.3,45.5],[33.0,55.6],[19.1,41.7],[23.6,47.4],[23.6,56.2],[24.8,35.4]] },
  immortal_avatar: { idle: [24, 34], w: [[22.9,32.8],[17.6,37.9],[22.9,31.6],[21.7,38.5],[25.5,34.1],[24.8,33.5],[18.3,37.9],[21.0,30.9],[22.3,34.1],[22.9,33.5],[25.5,34.1],[22.9,32.8]], a: [[26.1,54.9],[26.7,42.3],[27.3,54.3],[32.4,46.7],[34.9,51.8],[33.0,49.9],[27.3,52.4],[25.5,48.6],[26.7,33.5],[26.1,34.7],[26.1,60.6],[22.3,32.2]] },
  desire_avatar: { idle: [23, 31], w: [[25.5,33.5],[17.6,34.7],[21.0,34.7],[19.1,37.9],[15.1,37.9],[24.8,32.8],[17.0,26.5],[18.3,37.9],[21.0,42.3],[21.7,36.6],[23.6,36.0],[22.9,35.4]], a: [[20.4,32.8],[1.0,38.0],[-12.0,65.0],[-14.0,67.0],[-12.0,66.0],[22.3,39.2],[-25.0,48.0],[-24.0,50.0],[21.7,46.7],[21.0,46.1],[25.5,46.7],[21.0,31.6]] },
  mind_avatar: { idle: [15, 35], w: [[18.5,31.6],[12.0,34.1],[14.1,34.1],[15.1,35.4],[18.5,32.2],[18.5,30.3],[10.7,27.2],[13.5,33.5],[14.1,36.0],[13.5,35.4],[10.7,34.1],[10.1,27.8]], a: [[14.1,33.5],[21.7,47.4],[16.0,48.6],[19.8,76.4],[16.6,44.8],[26.1,51.2],[26.1,55.6],[26.7,51.8],[25.5,45.5],[24.2,38.5],[13.9,37.9],[14.1,33.5]] },
  /* v2.6.2 무명의 노기사 — 실측 HAND_ANCHOR */
  nameless_knight: { idle: [21, 29], w: [[24.2,34.1],[18.5,29.1],[18.5,30.9],[27.3,37.3],[21.7,34.7],[22.9,33.5],[15.0,29.0],[19.1,31.6],[22.9,34.1],[12.0,29.0],[15.0,28.0],[18.5,30.9]], a: [[19.8,30.9],[7.0,37.0],[24.8,38.5],[8.0,42.0],[30.5,48.0],[27.3,38.5],[28.0,30.0],[26.7,32.8],[18.0,35.0],[21.0,44.2],[19.8,42.9],[20.4,30.9]] },
  /* v2.6.4 불탄 대장간 견습공·성당 시계탑 시계지기 — 실측 HAND_ANCHOR */
  burnt_blacksmith: { idle: [21, 30], w: [[11.0,37.0],[13.5,27.8],[16.6,30.9],[22.9,36.6],[1.0,34.0],[21.7,35.4],[12.8,39.2],[17.9,32.2],[22.9,36.6],[1.0,36.0],[21.7,36.0],[21.0,36.0]], a: [[16.0,37.0],[5.0,33.0],[-9.0,66.0],[-10.0,70.0],[-8.0,73.0],[22.0,31.0],[15.0,27.0],[13.0,25.0],[-2.0,38.0],[18.0,45.0],[18.0,58.0],[20.0,43.0]] },
  clock_keeper: { idle: [16, 32], w: [[12.0,32.0],[13.0,30.0],[15.3,34.1],[13.0,35.0],[18.5,36.0],[17.9,34.7],[12.0,30.0],[15.3,33.5],[14.0,27.0],[18.5,34.1],[12.2,33.5],[16.0,34.1]], a: [[17.0,51.0],[11.0,34.0],[30.0,50.0],[15.0,39.0],[25.0,51.0],[18.0,53.0],[19.0,42.0],[21.0,36.0],[19.0,32.0],[21.0,59.0],[14.0,36.0],[19.0,47.0]] },
  /* v2.6.5 탈영한 성벽 궁수 — 실측 HAND_ANCHOR */
  longbow_archer: { idle: [21, 30], w: [[12.8,48.6],[14.1,39.8],[16.0,34.1],[16.0,36.0],[10.7,27.2],[19.1,32.2],[13.5,30.9],[16.0,34.1],[17.2,35.4],[11.3,33.5],[12.0,37.9],[12.8,32.2]], a: [[17.2,34.1],[29.9,49.3],[30.5,60.0],[29.9,61.9],[29.9,62.5],[29.9,62.5],[28.0,46.1],[24.2,31.6],[22.3,32.8],[18.5,31.6],[17.9,34.1],[17.2,30.3]] }};
/* v2.5.1 전 17직업 무기 계열 변형 공격 시트(atk12_<cls>_<fam>) 전용 손 좌표 12프레임 — HAND_ANCHOR_FAM[cls][fam]
   · fam ∈ {heavy, thrust, gun, cast} (자기 계열은 sheet24 공격 줄 사용 / twin→thrust · lash→heavy · throw→cast 매핑)
   · exec 의 twin/thrust/gun/cast 는 v2.3.0 실측값 그대로, 나머지 52시트는 tools/measure_hand_anchor_v251.py 실측+육안 보정 */
const ATK_FAM_VARIANT = { heavy: 'heavy', thrust: 'thrust', gun: 'gun', cast: 'cast', twin: 'thrust', lash: 'heavy', throw: 'cast' };
const HAND_ANCHOR_FAM = {
  exec: { thrust: [[17.2,27.8],[14.1,42.2],[24.2,34.1],[31.1,43.9],[31.8,45.5],[30.5,45.5],[30.5,48.9],[14.7,43.6],[18.5,40.4],[22.3,34.1],[19.8,29.4],[17.2,30.0]], gun: [[18.5,30.0],[17.2,48.9],[17.0,56.0],[17.2,48.3],[17.0,56.0],[17.2,48.9],[22.9,37.6],[19.1,42.3],[20.4,43.6],[12.0,48.0],[22.3,31.6],[19.1,30.0]], cast: [[17.9,28.4],[22.3,44.8],[21.0,46.1],[14.0,64.0],[22.3,36.0],[28.6,48.6],[30.5,48.9],[30.5,50.5],[28.6,51.5],[27.3,38.9],[19.8,30.6],[17.9,28.1]], twin: [[21.0,47.7],[22.3,35.4],[27.3,45.2],[26.7,37.3],[26.1,46.1],[27.3,43.6],[30.5,41.1],[22.3,22.3],[18.5,24.6],[26.7,33.8],[21.7,38.8],[21.0,48.3]] },
  powder: { heavy: [[22.3,29.1],[12.0,38.0],[4.0,84.0],[1.0,84.0],[0.0,83.0],[20.4,25.3],[21.7,28.4],[19.1,29.7],[27.3,25.9],[26.1,30.9],[24.8,30.9],[22.3,29.7]], thrust: [[22.9,31.6],[13.5,28.4],[28.0,37.3],[34.3,46.7],[35.6,46.1],[33.0,46.7],[31.8,48.0],[21.0,45.5],[16.0,47.4],[22.3,34.7],[22.9,33.5],[23.6,32.8]], cast: [[21.0,28.4],[21.7,51.8],[19.1,43.6],[-3.8,82.8],[24.8,37.3],[30.5,50.5],[34.3,54.3],[33.0,54.3],[31.1,53.7],[32.4,44.2],[21.7,45.5],[21.0,30.9]] },
  flag: { heavy: [[12.2,29.7],[16.6,51.8],[21.0,58.7],[9.7,66.3],[14.7,66.9],[26.7,19.6],[22.3,29.7],[15.3,8.2],[22.3,49.9],[19.1,28.4],[18.5,41.7],[12.8,28.4]], thrust: [[11.6,29.7],[10.9,51.8],[28.6,43.6],[34.9,42.3],[33.7,42.3],[31.8,42.3],[31.8,42.3],[16.6,55.6],[15.3,51.8],[16.0,28.4],[12.2,29.7],[12.2,28.4]], gun: [[12.8,29.1],[22.9,51.2],[21.7,65.1],[22.9,51.2],[21.0,65.1],[22.3,51.8],[21.0,67.6],[22.9,54.3],[22.9,53.7],[17.2,71.4],[17.9,31.6],[13.5,29.7]], cast: [[14.1,28.4],[19.1,51.2],[16.6,49.3],[23.6,75.8],[21.0,39.8],[28.6,49.3],[29.9,53.1],[30.5,51.2],[29.2,44.2],[26.1,39.8],[19.8,40.4],[14.7,29.1]] },
  plague: { heavy: [[16.0,33.5],[15.0,37.0],[-8.2,79.6],[3.8,83.4],[9.5,89.7],[20.4,20.8],[19.8,17.1],[19.1,12.0],[20.0,36.0],[22.3,34.7],[18.0,35.0],[16.0,32.8]], thrust: [[19.1,37.9],[10.0,30.0],[29.2,38.5],[31.1,44.8],[31.1,43.6],[28.6,43.6],[29.2,43.6],[14.7,51.2],[14.0,38.0],[19.1,34.7],[19.1,32.2],[15.3,33.5]], gun: [[16.0,34.7],[22.3,60.0],[25.5,67.6],[22.9,57.5],[25.5,67.6],[22.9,57.5],[25.5,67.6],[22.9,57.5],[22.9,56.2],[25.5,67.6],[25.5,38.5],[16.6,34.7]], cast: [[16.0,31.6],[26.1,46.7],[20.4,46.7],[-6.3,80.3],[24.2,43.6],[29.9,53.1],[29.2,53.1],[28.6,52.4],[29.9,51.8],[28.6,41.1],[16.0,44.8],[15.3,33.5]] },
  abyss: { heavy: [[26.7,36.0],[21.7,29.7],[-3.2,88.5],[6.3,90.4],[-18.3,90.4],[33.7,24.0],[29.2,19.6],[31.1,17.7],[30.5,34.7],[31.1,40.4],[29.2,42.9],[26.7,38.5]], thrust: [[18.5,48.0],[17.9,28.4],[33.7,51.2],[34.9,51.8],[35.6,51.2],[34.9,51.2],[35.6,54.3],[15.0,37.0],[30.5,39.8],[28.6,35.4],[26.1,35.4],[26.1,33.5]], gun: [[26.7,35.4],[31.8,66.3],[31.1,65.7],[31.8,66.3],[31.1,65.7],[31.8,66.3],[31.0,66.0],[31.8,68.8],[31.8,70.1],[31.0,66.0],[28.0,39.8],[27.3,37.9]] },
  grave: { heavy: [[16.0,30.3],[16.6,31.6],[-7.6,80.9],[-8.2,79.6],[7.6,82.2],[23.6,23.4],[17.2,29.7],[17.9,15.8],[19.1,28.4],[22.9,31.6],[21.7,40.4],[15.3,30.3]], thrust: [[10.9,47.4],[9.7,47.4],[25.5,30.9],[34.3,43.6],[35.6,44.2],[31.1,45.5],[31.1,48.6],[16.6,40.4],[18.5,32.8],[19.1,32.8],[17.2,31.6],[15.3,29.1]], gun: [[16.0,30.9],[22.3,58.1],[23.6,66.9],[21.7,58.1],[23.6,66.9],[21.7,58.1],[23.6,66.9],[21.7,58.1],[21.7,58.7],[22.9,70.1],[19.1,31.6],[16.0,30.9]], cast: [[16.6,30.3],[21.7,51.8],[17.9,49.9],[-5.7,83.4],[15.3,38.5],[29.9,53.1],[29.9,49.9],[30.5,50.5],[29.9,44.8],[28.6,42.3],[22.9,49.3],[16.0,30.9]] },
  wraith: { heavy: [[18.5,34.1],[13.5,49.9],[-3.2,77.1],[-10.1,84.1],[-7.6,84.1],[24.2,17.1],[24.2,17.7],[21.7,17.1],[20.4,31.6],[21.7,36.6],[19.8,51.8],[18.5,36.0]], thrust: [[18.5,36.0],[12.8,28.4],[31.8,49.3],[31.8,49.3],[32.4,47.4],[31.8,46.7],[32.4,46.7],[17.2,49.3],[14.1,28.4],[19.8,34.1],[19.1,35.4],[18.5,35.4]], cast: [[18.5,36.0],[17.2,46.1],[17.9,47.4],[1.3,84.1],[19.8,44.8],[29.2,54.9],[29.9,54.9],[29.2,55.6],[28.0,52.4],[28.6,44.2],[17.9,51.8],[18.5,34.7]] },
  inq: { heavy: [[17.2,29.1],[14.1,36.0],[17.2,53.1],[12.8,62.5],[14.1,63.8],[23.6,20.8],[22.9,27.2],[17.2,15.2],[20.4,28.4],[19.8,32.8],[20.4,42.9],[17.2,31.6]], gun: [[16.6,28.4],[17.2,50.5],[21.0,58.7],[16.6,50.5],[21.0,60.0],[16.6,50.5],[21.0,61.9],[16.6,53.1],[16.6,53.1],[20.4,65.1],[17.9,31.6],[16.6,30.9]], cast: [[17.9,30.3],[25.5,47.4],[16.6,41.7],[24.8,75.8],[16.0,37.9],[27.3,53.7],[28.0,51.8],[27.3,51.2],[27.3,51.8],[27.3,40.4],[22.9,41.1],[18.5,30.3]] },
  iron: { thrust: [[21.7,36.0],[15.3,49.9],[24.8,41.7],[32.4,42.9],[35.6,45.5],[31.1,45.5],[24.2,46.7],[21.0,55.6],[19.1,48.0],[22.3,39.8],[22.9,42.3],[22.3,41.7]], gun: [[22.3,32.8],[23.6,59.4],[25.5,62.5],[23.6,58.7],[25.5,62.5],[23.6,58.7],[25.5,66.3],[23.6,61.9],[22.9,61.9],[26.1,68.8],[24.2,36.6],[22.3,34.7]], cast: [[21.0,30.9],[26.1,51.2],[19.1,44.8],[-1.9,76.5],[26.1,46.1],[32.4,49.9],[30.5,55.6],[32.4,54.3],[30.5,54.3],[31.8,51.2],[23.6,49.9],[20.4,35.4]] },
  fortune: { heavy: [[16.0,29.7],[14.7,28.4],[-6.9,82.2],[-6.9,81.5],[-6.9,82.2],[17.2,8.8],[22.9,19.6],[22.3,17.1],[23.6,34.1],[20.4,41.7],[20.4,44.2],[16.6,29.1]], thrust: [[15.3,30.9],[17.2,28.4],[22.3,44.8],[28.6,48.6],[33.0,48.0],[32.4,46.7],[21.7,26.5],[18.0,44.0],[21.0,31.6],[18.5,30.3],[16.0,30.3],[15.3,30.9]], gun: [[15.3,29.7],[22.3,54.9],[22.3,61.3],[21.7,54.3],[22.9,59.4],[21.7,54.3],[22.3,63.2],[21.7,58.1],[21.7,58.1],[22.9,68.8],[22.9,32.8],[16.0,29.1]] },
  hound: { heavy: [[19.8,29.7],[20.4,49.9],[3.8,87.2],[3.2,86.6],[5.7,85.3],[19.1,18.3],[19.1,18.3],[21.0,17.7],[25.5,28.4],[24.2,33.5],[21.7,30.9],[19.8,29.7]], gun: [[21.0,31.6],[26.1,58.7],[26.7,66.9],[25.5,58.7],[26.1,71.4],[26.1,58.7],[26.7,69.5],[25.5,59.4],[26.1,58.7],[25.5,77.1],[25.5,32.2],[21.0,31.6]], cast: [[19.8,30.9],[24.2,51.2],[19.1,43.6],[3.8,88.5],[24.2,42.3],[32.4,53.1],[32.4,55.6],[32.4,55.6],[31.8,54.9],[29.9,37.9],[24.2,48.6],[19.8,33.5]] },
  bank: { thrust: [[15.3,28.4],[9.0,40.0],[28.6,37.3],[30.5,39.8],[33.0,41.7],[24.8,46.1],[14.0,44.0],[10.0,42.0],[10.0,40.0],[14.7,28.4],[13.5,28.4],[13.5,28.4]], gun: [[12.8,30.3],[20.4,46.7],[20.4,50.5],[19.8,47.4],[21.0,50.5],[19.8,46.7],[21.0,51.2],[19.8,49.3],[19.8,49.3],[20.4,56.2],[18.0,32.0],[13.5,29.7]], cast: [[12.2,29.7],[19.1,41.7],[17.2,42.3],[-5.1,82.2],[17.9,38.5],[28.0,43.6],[29.2,42.3],[28.0,41.7],[27.3,40.4],[26.1,34.7],[18.5,35.4],[12.2,29.7]] },
  tormentor: { heavy: [[19.8,29.1],[15.3,47.4],[-7.6,81.5],[-8.8,81.5],[-9.5,82.2],[28.0,18.9],[29.9,15.2],[28.6,17.1],[26.7,28.4],[24.8,36.6],[23.6,37.9],[19.8,29.7]], thrust: [[19.1,42.9],[12.2,46.7],[29.2,44.8],[33.0,41.7],[34.3,44.8],[33.7,46.1],[33.7,46.1],[13.5,44.8],[13.5,44.8],[19.8,43.6],[19.1,30.3],[19.1,29.1]], cast: [[19.8,28.4],[26.7,42.9],[19.1,42.3],[-6.9,80.9],[21.7,40.4],[32.4,51.2],[33.0,53.1],[33.7,48.0],[33.0,51.2],[30.5,39.2],[19.8,44.2],[19.8,30.9]] },
  violinist: { heavy: [[14.1,33.5],[20.4,30.3],[-6.9,84.1],[-7.6,83.4],[-4.4,84.1],[18.5,25.9],[16.0,7.6],[14.7,7.6],[20.4,28.4],[20.4,29.7],[19.1,39.8],[14.7,30.9]], thrust: [[12.8,32.2],[9.7,37.3],[29.9,42.3],[32.4,42.9],[31.8,44.8],[31.1,46.1],[31.1,46.7],[13.5,55.6],[16.0,38.5],[19.1,28.4],[15.3,28.4],[13.5,29.1]], cast: [[14.1,30.9],[21.0,49.9],[18.5,47.4],[-3.8,85.9],[19.1,44.2],[31.1,54.3],[29.9,53.7],[29.9,53.1],[28.6,49.9],[28.0,40.4],[20.4,51.2],[14.1,33.5]] },
  mirror_witch: { heavy: [[17.9,42.3],[18.5,28.4],[-8.2,90.4],[-7.6,90.4],[-7.6,90.4],[21.0,15.8],[22.3,13.9],[22.3,13.9],[26.1,36.6],[25.5,41.1],[22.9,48.0],[18.5,41.1]], thrust: [[14.7,48.6],[17.2,51.8],[35.6,52.4],[36.2,52.4],[35.6,52.4],[32.4,53.1],[31.8,53.1],[15.0,45.0],[24.2,40.4],[20.4,37.3],[21.0,37.3],[14.7,49.3]], gun: [[17.9,43.6],[23.6,66.9],[27.3,80.2],[22.9,66.9],[27.3,80.2],[23.6,66.9],[27.3,80.2],[22.9,66.9],[22.9,66.9],[23.6,83.4],[22.3,58.1],[17.9,43.6]] },
  leech_host: { heavy: [[22.3,28.4],[25.5,29.1],[-2.5,84.1],[-8.2,85.3],[1.3,85.3],[34.3,18.9],[28.0,8.8],[19.8,20.8],[26.1,51.8],[27.3,36.6],[26.1,41.1],[22.9,29.7]], thrust: [[21.7,36.0],[10.3,42.3],[33.0,39.8],[37.5,40.4],[37.5,42.9],[36.8,43.6],[37.5,42.9],[13.5,53.7],[16.0,51.8],[24.2,30.3],[21.0,36.0],[21.7,28.4]], cast: [[23.6,28.4],[29.2,48.0],[24.2,49.9],[1.3,89.1],[22.9,47.4],[34.9,48.6],[35.6,54.9],[35.6,51.2],[34.9,51.8],[33.0,46.7],[24.2,48.0],[22.9,29.7]] },
  jester: { heavy: [[17.2,32.8],[15.3,49.3],[4.4,85.9],[3.8,86.6],[0.0,85.9],[20.4,7.6],[19.8,7.6],[17.9,7.6],[19.8,29.1],[21.7,36.0],[21.7,45.5],[17.9,30.9]], thrust: [[12.8,51.8],[8.4,29.1],[15.3,45.5],[33.7,44.2],[34.9,47.4],[32.4,47.4],[32.4,48.0],[15.3,47.4],[12.8,48.6],[17.2,31.6],[17.2,30.3],[16.6,29.7]], gun: [[17.9,31.6],[24.8,60.0],[23.6,69.5],[23.6,60.0],[24.2,70.1],[23.6,60.0],[23.6,69.5],[24.2,60.0],[24.2,60.0],[24.2,72.0],[21.7,34.1],[17.9,32.8]], cast: [[17.2,30.9],[21.7,50.5],[16.6,41.1],[5.1,82.8],[22.9,39.8],[29.9,53.1],[30.5,52.4],[30.5,51.8],[29.2,50.5],[26.7,42.9],[22.3,44.8],[17.2,30.9]] },
  bloodmoon: { heavy: [[16,32.2],[14.7,36],[1.3,80.9],[5.7,82.2],[8.8,80.9],[21.7,25.3],[21,24],[17.9,17.1],[22.3,28.4],[22.3,31.6],[21,50.5],[15.3,37.3]], thrust: [[14.1,33.5],[9,29.7],[25.5,39.2],[31.8,42.9],[32.4,45.5],[28.6,44.8],[28.6,50.5],[19.1,45.5],[16,44.8],[18.5,35.4],[16.6,35.4],[14.1,38.5]], gun: [[17.2,37.9],[22.3,61.9],[24.2,73.3],[22.3,61.9],[24.2,73.3],[22.3,61.9],[24.8,71.4],[22.3,61.9],[22.3,61.9],[24.8,72.6],[19.8,40.4],[16,39.2]], cast: [[16.6,37.3],[17.2,51.8],[16,46.7],[-6.3,82.8],[21,40.4],[29.9,54.3],[31.1,54.3],[28.6,55.6],[28,54.3],[27.3,46.1],[22.9,50.5],[16,32.2]] },
  ash_keeper: { thrust: [[17.2,43.6],[10.3,46.1],[27.3,46.7],[31.8,46.1],[31.8,45.5],[28.6,48.6],[28.6,48.6],[19.1,49.9],[12.2,50.5],[19.8,38.5],[19.1,33.5],[17.2,42.9]], gun: [[17.9,33.5],[21,63.8],[24.8,62.5],[21,62.5],[24.2,66.9],[20.4,63.8],[23.6,66.9],[21,63.2],[21,63.2],[24.2,73.9],[20.4,34.7],[17.9,34.1]], cast: [[17.2,32.8],[17.2,46.1],[16.6,46.7],[-3.2,81.5],[21,46.7],[28,55.6],[29.2,55.6],[28,54.3],[28,55.6],[30.5,39.8],[17.9,47.4],[17.9,32.8]] },
  chain_warden: { thrust: [[24.8,35.4],[16.6,51.8],[32.4,47.4],[36.2,51.8],[36.8,51.2],[31.8,51.2],[31.8,51.8],[12.8,29.1],[26.1,42.3],[26.1,36],[25.5,30.3],[24.2,35.4]], gun: [[25.5,37.3],[24.2,65.7],[26.7,71.4],[28.6,63.8],[26.7,70.1],[29.2,64.4],[26.7,70.1],[28.6,64.4],[28,63.8],[26.1,76.4],[26.1,37.3],[25.5,36.6]], cast: [[25.5,36],[29.9,49.3],[20.4,48.6],[-16.4,90.4],[26.1,47.4],[32.4,55.6],[30.5,55.6],[32.4,55.6],[31.1,54.3],[31.8,49.9],[28,47.4],[25.5,36]] },
  bone_collector: { heavy: [[17.2,29.1],[17.9,48.6],[0,89.1],[-5.7,87.8],[-2.5,89.1],[22.3,20.2],[21.7,29.7],[17.9,29.7],[18.5,48],[19.1,40.4],[25.5,31.6],[17.2,28.4]], thrust: [[16.6,28.4],[12.8,43.6],[27.3,41.7],[34.9,41.1],[35.6,42.3],[31.1,42.3],[29.2,41.1],[14.1,44.8],[16.6,44.2],[20.4,28.4],[19.8,29.1],[16.6,28.4]], gun: [[16.6,46.7],[21.7,50.5],[23.6,61.3],[21.7,50.5],[22.9,61.9],[21,51.2],[22.9,62.5],[21.7,50.5],[21,50.5],[23.6,61.9],[22.3,27.2],[16.6,46.7]], cast: [[17.2,28.4],[22.9,45.5],[17.2,42.3],[-5.1,83.4],[22.3,38.5],[31.8,49.9],[33,46.1],[31.1,46.1],[30.5,46.1],[29.9,44.2],[21.7,39.8],[16.6,28.4]] },
  thorn_chainer: { heavy: [[20.4,34.7],[16,49.9],[1.9,84.1],[-0.6,86.6],[-2.5,89.1],[19.8,7.6],[22.9,15.2],[18.5,22.7],[23.6,30.9],[25.5,36],[22.3,46.7],[21,33.5]], thrust: [[18.5,32.2],[13.5,36],[26.7,46.1],[34.9,46.1],[32.4,48.6],[29.2,51.8],[27.3,48.6],[19.8,47.4],[13.5,46.1],[17.9,34.1],[19.1,31.6],[18.5,33.5]], gun: [[20.4,34.1],[22.9,61.3],[24.2,65.7],[22.3,61.3],[23.6,65.1],[22.3,61.3],[24.2,65.7],[22.3,61.3],[22.3,61.3],[22.9,68.2],[23.6,31.6],[21,34.7]], cast: [[19.8,36],[22.9,49.9],[16.6,44.8],[-0.6,80.9],[23.6,40.4],[29.9,53.1],[31.1,53.7],[30.5,52.4],[30.5,50.5],[30.5,42.3],[21.7,49.3],[20.4,33.5]] },
  cursed_tailor: { thrust: [[12.8,29.7],[10.9,51.8],[29.2,48.0],[29.9,49.3],[31.1,50.5],[29.9,51.8],[29.9,54.9],[20.4,44.8],[17.2,38.5],[17.2,36.6],[17.2,35.4],[13.5,32.2]], gun: [[16.6,33.5],[22.9,65.7],[24.8,76.4],[22.9,65.7],[24.2,76.4],[22.9,65.7],[24.8,76.4],[22.9,66.3],[22.9,65.7],[23.6,77.7],[22.3,36.0],[16.6,33.5]], cast: [[15.3,31.6],[19.8,51.8],[16.0,48.6],[24.0,82.0],[21.7,51.8],[29.2,55.6],[30.5,55.6],[29.2,53.7],[29.2,49.9],[28.0,51.8],[21.7,36.6],[15.3,32.2]] },
  /* v2.5.6 신규 직업 — 실측 HAND_ANCHOR_FAM (1차 3직업) */
  blood_knight: { heavy: [[22.3,34.1],[19.8,51.2],[-3.8,81.5],[9.5,85.3],[8.8,85.3],[21.7,29.7],[21.0,18.9],[19.1,29.7],[26.1,30.9],[28.0,36.0],[24.8,39.2],[22.3,32.2]], gun: [[22.3,32.2],[24.8,61.9],[27.3,68.8],[28.6,60.0],[27.3,68.2],[28.6,59.4],[26.7,68.8],[28.6,60.0],[28.0,60.6],[26.7,71.4],[25.5,63.2],[22.3,32.8]], cast: [[19.8,29.7],[24.2,46.1],[22.9,47.4],[24.6,79.6],[19.1,41.1],[33.7,51.8],[34.9,54.3],[34.3,54.9],[29.9,43.6],[28.6,48.0],[22.9,36.6],[20.4,32.2]] },
  horn_halberdier: { thrust: [[22.9,32.2],[16.0,51.8],[29.2,39.8],[38.1,53.1],[36.8,53.1],[31.8,53.1],[33.0,55.6],[18.5,55.6],[16.0,29.7],[24.8,37.3],[22.9,35.4],[22.9,34.7]], gun: [[23.6,34.1],[28.6,62.5],[26.1,73.9],[28.6,62.5],[26.1,73.9],[28.6,62.5],[26.1,74.5],[28.0,63.2],[28.6,63.2],[26.7,79.6],[28.0,48.0],[23.6,33.5]], cast: [[23.6,33.5],[26.7,51.8],[21.7,48.0],[9.5,87.8],[22.3,43.6],[31.8,55.6],[31.8,54.9],[31.8,55.6],[30.5,48.0],[32.4,44.8],[29.2,44.2],[23.6,32.2]] },
  blind_iaido: { heavy: [[17.2,35.4],[17.2,40.4],[-3.8,84.1],[1.3,89.1],[-6.9,90.4],[20.4,23.4],[20.4,22.7],[20.4,14.5],[22.9,30.9],[22.9,39.2],[21.0,36.0],[17.9,35.4]], thrust: [[13.5,46.7],[12.8,28.4],[26.7,41.1],[29.2,50.5],[32.4,51.2],[31.1,50.5],[31.8,50.5],[18.5,26.5],[16.6,28.4],[21.0,36.0],[19.1,35.4],[12.8,48.6]], gun: [[17.9,35.4],[22.9,65.7],[24.2,73.9],[23.6,65.7],[23.6,75.8],[22.9,65.7],[24.2,75.8],[23.6,66.3],[23.6,66.3],[23.6,77.7],[29.9,46.7],[17.9,36.0]], cast: [[16.6,34.1],[18.5,51.8],[16.0,46.7],[18.3,84.7],[21.7,45.5],[28.6,55.6],[30.5,55.6],[32.4,55.6],[28.6,40.4],[28.6,42.9],[16.6,48.6],[16.6,34.1]] },
  monster_butcher: { thrust: [[21.7,32.2],[18.5,51.2],[24.8,46.1],[32.4,52.4],[34.3,54.3],[31.8,54.3],[30.5,53.7],[16.0,55.6],[12.8,28.4],[27.3,33.5],[25.5,34.1],[21.7,32.8]], gun: [[21.7,32.2],[23.6,60.6],[26.7,66.9],[22.9,58.1],[27.3,65.7],[23.6,60.0],[28.0,65.1],[22.9,60.0],[23.6,58.7],[25.5,70.7],[24.8,34.1],[21.7,31.6]], cast: [[22.3,32.8],[25.5,51.8],[20.4,48.6],[-5.1,84.7],[22.3,41.1],[31.1,53.7],[32.4,53.7],[33.0,55.6],[33.0,55.6],[32.4,41.7],[22.9,48.6],[22.3,33.5]] },
  blood_brawler: { heavy: [[19.1,35.4],[14.1,51.8],[0.6,80.3],[3.8,85.9],[3.8,86.6],[18.5,29.7],[19.1,7.6],[18.5,29.7],[22.3,28.4],[24.2,34.7],[22.3,49.9],[19.1,35.4]], thrust: [[19.1,35.4],[12.2,51.8],[29.9,48.0],[40.6,53.1],[41.9,54.9],[31.8,53.1],[29.2,54.3],[16.6,54.9],[22.9,41.1],[22.9,40.4],[19.1,35.4],[18.5,35.4]], gun: [[19.8,30.9],[25.5,64.4],[26.1,71.4],[25.5,64.4],[26.1,71.4],[25.5,64.4],[26.1,71.4],[26.1,64.4],[26.1,64.4],[24.2,79.6],[24.8,34.1],[19.8,36.0]], cast: [[19.1,29.1],[24.2,51.8],[19.8,51.8],[0.0,82.8],[23.6,44.8],[31.8,54.3],[29.2,55.6],[30.5,54.9],[26.7,45.5],[26.1,49.9],[19.1,31.6],[19.1,31.6]] },
  mask_duelist: { heavy: [[15.3,35.4],[14.1,37.3],[-6.3,80.3],[-5.7,79.6],[3.2,79.6],[17.9,15.2],[17.9,22.7],[16.0,22.7],[22.3,30.3],[19.8,36.0],[19.1,36.0],[14.7,34.7]], gun: [[15.3,35.4],[19.8,58.7],[21.0,61.3],[19.8,58.7],[21.7,62.5],[19.8,58.7],[21.7,61.3],[19.8,58.7],[19.8,59.4],[21.7,66.3],[18.5,74.5],[15.3,35.4]], cast: [[15.3,34.7],[21.7,51.8],[16.0,34.1],[-14.5,83.4],[21.0,44.8],[28.0,54.9],[29.2,53.7],[27.3,55.6],[26.7,55.6],[26.7,45.5],[15.3,48.0],[14.7,35.4]] },
  /* v2.5.7 2차 신규 5직업 — 실측 HAND_ANCHOR_FAM */
  sulfur_pyro: { heavy: [[21.0,31.6],[21.7,36.0],[-6.3,81.5],[0.0,88.5],[-1.3,89.7],[21.0,29.7],[17.9,25.3],[24.2,17.1],[26.1,30.3],[26.1,37.3],[25.5,51.8],[21.7,31.6]], thrust: [[21.7,32.2],[19.1,46.7],[28.0,39.2],[33.0,50.5],[31.8,49.9],[29.9,50.5],[29.9,50.5],[22.3,48.6],[16.6,51.2],[25.5,34.1],[21.7,32.2],[21.7,32.2]], cast: [[21.0,32.8],[26.7,51.8],[20.4,46.7],[-3.2,83.4],[26.7,40.4],[31.1,53.7],[33.0,53.1],[31.1,51.8],[29.9,50.5],[32.4,45.5],[22.9,45.5],[21.7,32.2]] },
  forbidden_scribe: { heavy: [[14.1,30.3],[17.2,32.2],[-3.2,84.1],[-9.5,84.1],[-13.3,83.4],[24.2,27.2],[20.4,14.5],[18.5,16.4],[18.5,29.1],[21.0,29.7],[18.5,36.6],[14.1,30.3]], thrust: [[14.1,30.3],[7.8,34.7],[25.5,45.5],[29.2,44.2],[28.6,43.6],[26.7,45.5],[27.3,46.1],[15.3,32.8],[17.2,32.8],[17.2,28.4],[15.3,28.4],[13.5,30.3]], gun: [[15.3,28.4],[22.3,54.3],[22.9,58.1],[22.3,53.7],[22.9,58.1],[22.3,54.3],[22.9,58.1],[22.3,54.3],[22.3,54.3],[24.2,65.7],[17.9,28.4],[15.3,31.6]] },
  citadel_arbalist: { heavy: [[19.1,32.8],[16.6,43.6],[-3.8,83.4],[0.6,86.6],[-5.1,88.5],[19.1,20.2],[21.7,8.8],[21.0,8.2],[24.8,32.8],[24.8,40.4],[24.2,44.2],[19.1,34.7]], thrust: [[19.8,34.7],[17.2,46.1],[29.9,49.9],[29.2,53.1],[32.4,55.6],[31.1,55.6],[30.5,55.6],[16.0,55.6],[18.5,48.0],[23.6,35.4],[19.8,32.8],[19.8,33.5]], cast: [[20.4,33.5],[26.1,51.8],[20.4,48.6],[-4.4,85.3],[25.5,48.6],[30.5,55.6],[29.2,55.6],[33.7,55.6],[29.2,44.8],[31.8,45.5],[26.1,41.1],[20.4,34.1]] },
  freischutz: { heavy: [[19.1,31.6],[16.6,37.9],[2.5,87.2],[13.3,89.7],[-2.5,90.4],[19.8,15.2],[21.0,13.9],[20.4,13.9],[23.6,29.1],[24.2,34.7],[21.7,44.2],[19.1,31.6]], thrust: [[19.1,30.9],[11.6,44.2],[30.5,49.3],[33.7,48.0],[33.7,50.5],[31.1,53.1],[27.3,49.9],[16.0,27.2],[18.5,47.4],[21.0,34.1],[20.4,32.2],[19.1,31.6]], cast: [[19.8,30.9],[18.5,45.5],[17.9,45.5],[1.3,88.5],[24.2,42.9],[30.5,53.7],[31.1,53.7],[31.8,55.6],[29.9,39.2],[29.2,40.4],[22.9,51.2],[19.8,30.3]] },
  heavy_gunner: { heavy: [[22.9,34.7],[19.8,44.2],[-3.8,84.1],[-17.1,90.4],[-15.8,90.4],[24.2,29.7],[24.2,29.7],[23.6,29.7],[26.1,33.5],[27.3,39.2],[26.1,37.9],[22.9,33.5]], thrust: [[20.4,30.3],[18.5,48.6],[31.8,37.3],[36.8,48.0],[34.3,50.5],[33.7,50.5],[33.0,55.6],[28.0,55.6],[25.5,39.8],[25.5,39.8],[21.7,39.2],[20.4,36.0]], cast: [[23.6,34.7],[28.0,51.8],[22.3,50.5],[26.5,88.5],[26.7,44.8],[32.4,55.6],[22.3,55.6],[21.7,55.6],[28.6,55.6],[29.2,51.8],[27.3,49.3],[23.6,39.2]] },
  /* v2.5.9 5대 극단 화신 — 실측 HAND_ANCHOR_FAM */
  ruin_avatar: { thrust: [[21.7,33.5],[20.4,50.5],[26.1,45.5],[34.9,48.0],[34.3,48.0],[30.5,49.3],[29.2,48.6],[23.6,49.3],[21.7,46.1],[25.5,28.4],[22.3,33.5],[21.7,32.8]], gun: [[24.2,36.6],[28.6,59.4],[26.1,69.5],[28.6,59.4],[26.1,69.5],[28.6,59.4],[25.5,68.8],[28.6,59.4],[28.0,59.4],[26.7,70.7],[27.3,30.9],[24.2,36.0]], cast: [[25.5,29.1],[29.2,48.6],[24.2,43.6],[31.0,73.0],[28.6,39.2],[33.0,52.4],[32.4,52.4],[31.8,49.3],[29.9,39.8],[30.5,40.4],[28.0,37.9],[26.1,29.1]] },
  gale_avatar: { heavy: [[19.8,37.3],[16.0,51.2],[26.0,60.0],[-3.2,90.4],[0.6,90.4],[21.0,24.0],[19.8,24.0],[19.1,22.1],[26.1,32.8],[24.2,42.3],[21.0,51.8],[19.8,37.3]], thrust: [[19.8,34.7],[1.0,44.0],[33.7,49.3],[36.8,51.8],[36.8,51.8],[34.9,52.4],[34.9,53.1],[17.9,55.6],[16.6,50.5],[22.3,39.2],[14.1,49.9],[19.1,36.0]], gun: [[20.4,36.6],[24.8,68.2],[25.5,73.3],[24.8,68.2],[26.1,73.3],[24.2,67.6],[26.1,71.4],[24.2,67.6],[24.2,67.6],[24.2,76.4],[24.8,39.2],[19.8,37.3]], cast: [[19.1,36.6],[17.9,51.8],[16.6,51.8],[25.9,88.5],[24.8,46.7],[29.2,55.6],[29.9,55.6],[21.7,55.6],[29.2,52.4],[30.5,48.6],[17.9,50.5],[19.1,36.0]] },
  immortal_avatar: { thrust: [[19.8,41.7],[12.8,48.0],[26.1,35.4],[33.7,42.9],[34.9,45.5],[31.8,46.7],[32.4,50.5],[12.2,27.2],[21.0,37.9],[22.3,36.0],[19.8,44.2],[19.1,44.8]], gun: [[22.9,32.2],[21.7,59.4],[26.7,66.3],[21.0,59.4],[27.3,66.3],[21.0,59.4],[26.7,65.1],[21.7,59.4],[21.0,60.0],[26.7,67.6],[21.7,58.1],[22.9,32.2]], cast: [[22.9,32.2],[26.1,50.5],[19.1,47.4],[24.0,84.7],[24.8,47.4],[30.5,55.6],[29.2,55.6],[28.0,55.6],[29.2,48.0],[32.4,46.1],[23.6,49.3],[22.9,34.7]] },
  desire_avatar: { thrust: [[18.5,32.2],[-11.0,43.0],[31.1,42.3],[34.3,49.3],[33.7,43.6],[30.5,43.6],[30.5,44.2],[17.2,45.5],[17.2,43.6],[21.0,30.3],[20.4,29.7],[18.5,31.6]], gun: [[24.2,32.2],[24.8,63.2],[20.4,61.9],[24.2,60.0],[19.8,61.9],[24.2,62.5],[20.4,61.9],[24.8,62.5],[24.8,62.5],[17.2,65.1],[23.6,46.7],[24.2,37.3]], cast: [[22.3,34.7],[26.1,51.8],[24.2,51.8],[26.0,77.0],[22.9,44.8],[29.2,54.3],[29.2,54.9],[29.9,54.3],[29.9,52.4],[30.5,42.9],[27.3,46.1],[22.3,34.1]] },
  mind_avatar: { heavy: [[15.3,35.4],[11.6,44.2],[21.0,63.0],[11.0,86.0],[5.0,90.0],[19.8,24.0],[19.1,11.4],[18.5,11.4],[22.9,32.2],[21.0,41.1],[17.9,43.6],[15.3,35.4]], thrust: [[9.7,38.5],[7.8,42.9],[22.9,45.5],[28.6,48.6],[28.0,47.4],[26.1,48.0],[26.1,49.3],[9.0,26.5],[0.0,33.0],[19.1,30.3],[17.2,29.7],[13.5,32.8]], gun: [[15.3,36.0],[20.4,58.7],[19.1,66.3],[20.4,58.7],[19.1,68.2],[21.0,58.7],[19.1,68.2],[21.0,58.7],[21.0,58.7],[27.0,66.0],[15.3,36.0],[15.3,36.0]] },
  /* v2.6.2 무명의 노기사 — 실측 HAND_ANCHOR_FAM */
  nameless_knight: { thrust: [[25.5,45.5],[16.6,28.4],[28.6,49.9],[26.7,39.8],[31.1,43.6],[30.5,44.2],[29.9,44.8],[12.8,54.3],[18.5,50.5],[24.8,45.5],[22.9,45.5],[26.1,44.8]], gun: [[21.0,32.2],[20.4,60.0],[23.6,66.3],[20.4,60.0],[23.6,66.3],[19.8,60.0],[23.6,66.9],[20.4,60.0],[20.4,60.0],[22.9,69.5],[23.6,33.5],[21.0,32.8]], cast: [[19.8,30.9],[22.3,47.4],[18.5,44.8],[13.0,79.0],[25.5,40.4],[29.9,51.8],[29.9,51.8],[31.1,51.2],[29.9,49.3],[29.2,41.7],[25.5,46.1],[19.8,30.9]] },
  /* v2.6.4 불탄 대장간 견습공·성당 시계탑 시계지기 — 실측 HAND_ANCHOR_FAM */
  burnt_blacksmith: { thrust: [[16.6,30.9],[-5.0,40.0],[17.0,44.0],[38.1,54.3],[42.5,55.6],[36.8,55.6],[34.9,55.6],[8.0,54.0],[14.1,44.8],[21.7,34.7],[19.1,33.5],[16.6,32.8]], gun: [[17.9,32.2],[24.2,61.9],[22.3,70.1],[24.2,61.9],[22.3,67.6],[23.6,61.9],[22.3,69.5],[23.6,61.3],[23.6,61.3],[21.0,73.3],[21.0,32.8],[17.9,31.6]], cast: [[17.2,31.6],[22.3,49.9],[16.6,45.5],[-15.0,75.0],[21.0,45.5],[31.1,51.2],[31.1,54.9],[30.5,53.7],[29.9,54.9],[28.0,38.5],[17.2,46.1],[17.2,30.9]] },
  clock_keeper: { heavy: [[15.3,34.7],[0.0,45.0],[15.0,65.0],[1.0,86.0],[-5.0,83.0],[18.5,21.5],[17.9,21.5],[16.6,21.5],[16.0,34.1],[20.4,39.8],[19.1,51.8],[15.3,34.1]], gun: [[15.3,34.7],[19.1,64.4],[22.3,65.7],[18.5,65.1],[22.9,65.7],[18.5,65.1],[22.9,65.7],[19.1,64.4],[17.9,64.4],[22.3,72.0],[19.8,37.9],[15.3,34.1]], cast: [[15.3,35.4],[18.5,51.8],[16.6,51.8],[-13.0,78.0],[20.4,51.8],[24.8,55.6],[27.3,55.6],[26.1,55.6],[30.5,55.6],[29.9,46.7],[16.0,51.8],[15.3,35.4]] },
  /* v2.6.5 탈영한 성벽 궁수 — 실측 HAND_ANCHOR_FAM */
  longbow_archer: { heavy: [[16.6,29.7],[14.7,39.8],[24.6,51.8],[10.0,86.0],[11.0,86.0],[17.9,20.8],[17.9,20.2],[22.9,17.1],[21.7,29.7],[22.3,39.2],[22.9,48.0],[16.0,33.5]], thrust: [[14.1,44.8],[14.7,32.2],[30.5,45.5],[31.8,48.0],[33.0,50.5],[32.4,52.4],[31.8,53.1],[11.6,50.5],[14.7,48.0],[21.0,35.4],[21.7,33.5],[16.6,30.3]], cast: [[17.2,33.5],[24.2,51.8],[19.8,51.8],[12.0,84.0],[22.3,44.8],[31.8,54.9],[31.1,54.3],[33.7,54.9],[30.5,52.4],[30.5,43.6],[17.9,48.0],[17.2,32.2]] }
};

/* ---------------- v2.3.0 무기 7계열(family) 공격 모션 차별화 ----------------
   heavy 대검·중무기 내려찍기 · twin 쌍단검 교차 연격 · thrust 장창·할버드 찌르기 · gun 조준 사격·반동
   cast 마법 시전·방출 · lash 채찍 휘두르기 · throw 도끼 투척 */
const WEAPON_FAMILY = {
  greatsword: 'heavy', cleaver: 'heavy', axe: 'heavy', mace: 'heavy',
  twin_daggers: 'twin',
  halberd: 'thrust', rapier: 'thrust', harpoon: 'thrust',
  shotgun: 'gun', revolver: 'gun', musket: 'gun', crossbow: 'gun', flamer: 'gun',
  bone_staff: 'cast', grimoire: 'cast', tarot: 'cast',
  whip: 'lash', throwing_axes: 'throw',
  /* v2.4.0 신규 9종 */
  chainsaw: 'gun', gauntlet: 'twin', jester_scythe: 'lash', parry_katana: 'lash', brazier_flail: 'heavy',
  kaleidoscope: 'cast', leech_hive: 'gun', horn_cannon: 'gun', gatling: 'gun',
  /* v2.5.3 신규 4종 */
  chakram: 'throw', meteor_hammer: 'heavy', bone_boomerang: 'throw', kusarigama: 'lash',
  /* v2.5.4 신규 1종 */
  giant_shears: 'heavy',
  /* v2.5.6 신규 2종 */
  spiral_lance: 'thrust', double_halberd: 'heavy',
  /* v2.5.9 신규 5종 */
  ruin_maul: 'heavy', wind_claws: 'twin', blood_tower_shield: 'heavy', avarice_scales: 'heavy', halo_wheel: 'cast',
  /* v2.6.2 전용 무기 1종 */
  oath_steel_sword: 'heavy',
  /* v2.6.4 신규 무기 2종 */
  cross_peen_hammer: 'heavy', cathedral_clock_hand: 'thrust',
  /* v2.6.5 신규 무기 1종 */
  wall_longbow: 'gun'
};
const CLASS_FAMILY = { exec: 'heavy', powder: 'gun', flag: 'lash', plague: 'throw', abyss: 'cast', grave: 'twin', wraith: 'gun', inq: 'thrust', iron: 'heavy', fortune: 'cast', hound: 'thrust', bank: 'heavy',
  tormentor: 'gun', violinist: 'gun', mirror_witch: 'cast', leech_host: 'gun', jester: 'lash',
  bloodmoon: 'throw', ash_keeper: 'heavy', chain_warden: 'heavy', bone_collector: 'throw', thorn_chainer: 'lash',
  cursed_tailor: 'heavy',
  blood_knight: 'thrust', horn_halberdier: 'heavy', blind_iaido: 'lash', monster_butcher: 'heavy', blood_brawler: 'twin', mask_duelist: 'thrust',
  sulfur_pyro: 'gun', forbidden_scribe: 'cast', citadel_arbalist: 'gun', freischutz: 'gun', heavy_gunner: 'gun',
  ruin_avatar: 'heavy', gale_avatar: 'twin', immortal_avatar: 'heavy', desire_avatar: 'heavy', mind_avatar: 'cast',
  nameless_knight: 'heavy',
  burnt_blacksmith: 'heavy', clock_keeper: 'thrust',
  longbow_archer: 'gun' };
function weaponFamily(wtype) { return (typeof WEAPON_FAMILY !== 'undefined' && WEAPON_FAMILY[wtype]) || 'heavy'; }

/* v2.3.4 베테랑다운 묵직한 공격 타임라인 — fr[i] = i번 프레임이 시작되는 공격 진행률 k(0..1).
   windupK(뒤로 단단히 젖힘 끝) → impactK(타격 순간: 히트스톱·흔들림·지면 반응) → holdK(굳게 버티기 끝 → 흔들림 없이 복귀).
   arm = [windup, impact] 메인 손·무기 각도(조준선 기준), arm2 = 쌍단검 보조 손 궤적(반대 사선 X 교차),
   lungeW = windup 후퇴(음수), lunge = impact 전진, lean = impact 몸통 기울기, leanW = windup 기울기 비율,
   lift = [windup, impact] 몸통 수직 오프셋(px, 음수 위) — 계열마다 몸통 기울기·스쿼시/스트레치·전진 폭이 뚜렷이 다르다. */
const FAMILY_MOTION = {
  heavy:  { name: 'heavy',  ko: '중무기 내려찍기', durMul: 1.12, minDur: 0.42, maxDur: 0.56, lunge: 10.5, lungeW: -4.2, lean: 0.13, leanW: 0.85, lift: [-2.0, 1.8], windupK: 0.40, impactK: 0.40, holdK: 0.60, hitstop: 0.045, shake: 2.6, step: 'slam',
            arm: [-1.34, 0.58], fr: [0, .06, .13, .21, .31, .40, .48, .56, .64, .72, .82, .92, 1.01] },
  twin:   { name: 'twin',   ko: '쌍단검 교차 연격', durMul: 0.80, minDur: 0.26, maxDur: 0.34, lunge: 6.5,  lungeW: -1.6, lean: 0.07, leanW: 0.85, lift: [0.4, 1.6], windupK: 0.16, impactK: 0.16, holdK: 0.62, hitstop: 0.022, shake: 1.4, step: 'dash',
            arm: [-0.56, 0.52], arm2: [0.56, -0.52], fr: [0, .04, .09, .14, .20, .27, .34, .42, .50, .58, .70, .84, 1.01] },
  thrust: { name: 'thrust', ko: '장창 찌르기', durMul: 1.00, minDur: 0.36, maxDur: 0.46, lunge: 15.0, lungeW: -4.8, lean: 0.17, leanW: 0.65, lift: [1.2, -0.8], windupK: 0.30, impactK: 0.30, holdK: 0.60, hitstop: 0.034, shake: 2.4, step: 'skid',
            arm: [-0.34, 0.12], fr: [0, .08, .18, .30, .37, .45, .53, .60, .70, .80, .88, .95, 1.01] },
  gun:    { name: 'gun',    ko: '총기 사격·반동', durMul: 0.86, minDur: 0.28, maxDur: 0.38, lunge: -1.2, lungeW: -0.3, lean: 0.015, leanW: 0.5, lift: [0, 0], windupK: 0.20, impactK: 0.20, holdK: 0.46, hitstop: 0.010, shake: 0.8, step: 'brace',
            arm: [-0.03, -0.28], fr: [0, .07, .20, .40, .50, .58, .66, .74, .80, .86, .90, .95, 1.01] },
  cast:   { name: 'cast',   ko: '마법 시전·방출', durMul: 1.08, minDur: 0.40, maxDur: 0.54, lunge: 1.6,  lungeW: -2.2, lean: 0.05, leanW: 0.9,  lift: [0.5, -3.2], windupK: 0.46, impactK: 0.46, holdK: 0.72, hitstop: 0.022, shake: 1.6, step: 'plant',
            arm: [-0.98, 0.26], fr: [0, .08, .16, .24, .34, .46, .54, .60, .66, .72, .82, .90, 1.01] },
  lash:   { name: 'lash',   ko: '채찍 휘두르기', durMul: 0.98, minDur: 0.32, maxDur: 0.44, lunge: 4.5,  lungeW: -2.4, lean: 0.09, leanW: 0.7,  lift: [-1.6, 1.2], windupK: 0.34, impactK: 0.34, holdK: 0.62, hitstop: 0.028, shake: 2.1, step: 'whip',
            arm: [-1.52, 0.80], fr: [0, .08, .16, .24, .34, .42, .48, .54, .62, .70, .82, .91, 1.01] },
  throw:  { name: 'throw',  ko: '도끼 투척', durMul: 0.92, minDur: 0.30, maxDur: 0.40, lunge: 3.2,  lungeW: -2.8, lean: 0.11, leanW: 0.8,  lift: [-1.2, 0.9], windupK: 0.28, impactK: 0.28, holdK: 0.52, hitstop: 0.024, shake: 1.6, step: 'shift',
            arm: [-1.04, 0.50], fr: [0, .08, .18, .28, .38, .48, .56, .64, .72, .80, .88, .95, 1.01] }
};
/* v2.3.4 계열별 몸통 반응 — 공격 중 몸통 기울기 회전 배율(rot), 가로 스케일(sx), 세로 스쿼시/스트레치(sy).
   heavy 묵직하게 찌부러지며 내려찍기 · twin 낮게 파고들기 · thrust 길게 뻗기 · gun 단단히 버티기 ·
   cast 위로 솟구치며 시전 · lash 허리 회전 · throw 체중 싣기. */
const FAMILY_BODY = {
  heavy:  { rot: 0.95, sx: 0.50, sy: 0.32 },
  twin:   { rot: 0.80, sx: 0.30, sy: 0.45 },
  thrust: { rot: 1.45, sx: 0.62, sy: 0.16 },
  gun:    { rot: 0.45, sx: 0.15, sy: 0.05 },
  cast:   { rot: 0.85, sx: 0.20, sy: -0.35 },
  lash:   { rot: 1.15, sx: 0.40, sy: 0.25 },
  throw:  { rot: 1.25, sx: 0.35, sy: 0.20 }
};
function familyMotion(wtypeOrFam) {
  if (typeof FAMILY_MOTION === 'undefined') return null;
  if (FAMILY_MOTION[wtypeOrFam]) return FAMILY_MOTION[wtypeOrFam];
  const f = (typeof WEAPON_FAMILY !== 'undefined' && WEAPON_FAMILY[wtypeOrFam]) || 'heavy';
  return FAMILY_MOTION[f] || FAMILY_MOTION.heavy;
}

/* ---------------- v2.3.4 1·2층 난이도 상향 ----------------
   입문 구간(1·2층)이라도 방심하면 피가 깎이도록: 보스·중간보스 제외 1·2층 등장 몹 스폰 배율에
   체력 +27%(1.27배) · 공격력 +2.5(고정 가산)를 적용한다. 3층 이후와 보스는 기존 밸런스 유지. */
const EARLY_FLOOR_BOOST = { maxFloor: 2, hpMul: 1.27, dmgAdd: 2.5 };

/* ---------------- v2.3.4 1~8층 전 보스 2페이즈 각성 ----------------
   체력 30% 이하(hp <= maxHp * 0.30) 도달 시 1회 발동: e.p2 = true · 각성 파동 이펙트 · 경고 문구 · 공격 쿨타임/패턴 가속 · 층별 강화 패턴.
   cols[type] = [주 색, 보조 색, 강조 색] — 1·3·5·6층 붉은/혈진, 2층 역병 녹색, 4·8층 보라·금빛 공허, 7층 금빛 성광. */
const BOSS_P2 = {
  hpFrac: 0.30, cdMul: 0.78, patternMul: 0.82,
  msg: '⚠️ {ko} 2페이즈 각성!',
  cols: {
    boss_chain:   ['#ff3a3a', '#c2282f', '#ff7a5a'],
    boss_flesh:   ['#9bdc4a', '#4a8a20', '#d7ff8a'],
    boss_eye:     ['#9a5cff', '#5a2aa8', '#c9a0ff'],
    boss_void:    ['#b48bff', '#ffd76b', '#d9c2ff'],
    boss_drowned: ['#4fc6d0', '#ff5a4a', '#8fe6ee'],
    boss_choir:   ['#e0503a', '#8a1a14', '#ff9a7a'],
    boss_seraph:  ['#ffcf5a', '#ff7a3a', '#fff2c4'],
    boss_unmaker: ['#b48bff', '#ffd76b', '#e0ceff']
  }
};

/* ---------------- v2.1 근접 스윙 투사체 상쇄 (⚔️ A안) ----------------
   한 번 휘두르기로 베어낼 수 있는 적 탄의 상한(max)과 탄 내구도 소모량(power).
   무거운 무기 = 최대 3발 · 내구도 2씩(강력한 패링) / 중거리 근접 = 최대 2발 / 빠른 무기 = 최대 1발.
   보스 탄막·광선(beam)·보스 거대 탄은 parryable=false 로 상쇄 불가. */
const PARRY_CFG = {
  heavy: { max: 3, power: 2, types: ['greatsword', 'cleaver', 'axe', 'mace', 'brazier_flail', 'jester_scythe', 'meteor_hammer', 'giant_shears', 'double_halberd'] },
  oath4: { max: 999, power: 99, types: ['oath_steel_sword'] },   // v2.6.2 서약의 강철검 4단계 — 평타 궤적 안 적 투사체 전부 상쇄
  mid:   { max: 2, power: 1, types: ['halberd', 'whip', 'chainsaw', 'kusarigama', 'spiral_lance'] },
  fast:  { max: 1, power: 1, types: ['twin_daggers', 'rapier', 'gauntlet'] },
  unlimited: { max: 999, power: 99, types: ['parry_katana'] }
};
function parryProfile(wtype) {
  /* v2.6.2 — oath4(서약의 강철검 4단계 전용 상쇄)는 연마 단계를 아는 doAttack 이 직접 판정하므로 여기서는 제외 */
  for (const k in PARRY_CFG) { if (k === 'oath4') continue; if (PARRY_CFG[k].types.indexOf(wtype) >= 0) return { kind: k, max: PARRY_CFG[k].max, power: PARRY_CFG[k].power }; }
  return null;
}

/* 보스 단발 피해 상한(최대 HP 대비) — 풀강화 한 방으로 보스 체력이 뭉텅이로 날아가지 않게 */
const BOSS_HIT_CAP = 0.07;

/* v2.3.3 화염방사기 연소(burn) 도트 — 적중한 적에게 부여·갱신, 0.5초마다 tick 피해. 보스 단발 7% 상한은 그대로 적용된다 */
const BURN_DOT = { dps: 3, dur: 2.6, tick: 0.5, col: '#ff9a3a' };


/* ---------------- v2.4.0 신규 시스템 상수 ---------------- */
const BLESS_MAX = 3;                 // 보스의 축복 최대 장착 종류 (교체 불가 · 종류당 최대 Lv.3 중첩)
const BLESS_MAX_STACK = 3;
/* 출혈(burn과 별개의 붉은 도트) — 0.5초마다 tick, clotted_vial +35% · blood_rite +35% */
const BLEED_DOT = { tick: 0.5, col: '#ff4a5a', dotCol: '#ff7a86' };
/* v2.4.0 피거머리 흡혈 엄격 제한 — 무기: 내부 쿨 1.0s · 8초 창당 최대 4HP / Q 스킬: 틱당 2 · 1회당 최대 12HP(또는 최대 HP 8%) */
const LEECH_CFG = {
  tick: 0.5,
  weaponTickHeal: 1, weaponHealCd: 1.0, weaponWindow: 8.0, weaponWindowMax: 4,
  skillTickHeal: 2, skillMaxHpPct: 0.08, skillMaxCap: 12, skillDur: 4.0, skillR: 170
};
/* v2.4.0 사슬 고문 화로 — 바닥 불티 장판 2초 */
const EMBER_CFG = { dur: 2.0, r: 70, tick: 0.5, dmg: 8, burnDps: 3, burnDur: 2.0 };
/* v2.4.0 태엽 개틀링 — 연사 중 이동속도 소폭 감소 · 공속 하한 0.06s */
const GATLING_CFG = { moveMul: 0.78, spinKeep: 0.35, minCd: 0.06 };

/* v2.5.4 고딕 대가위(giant_shears) 중앙선 스위트스팟 · 저주 재단사(cursed_tailor) Q 「싹둑 난도질」 */
const SHEARS_CFG = { sweetArc: 0.34, sweetMul: 1.35, sweetCritAdd: 0.50,   // |angleDiff| <= 0.34rad(±20°) → 피해 ×1.35 · 치명타 배율 +0.50
  qHits: 4, qInterval: 0.10, qRange: 124, qArc: 1.35, qMul: 0.42, qAdd: 3, qSlow: 2.5, bleed: [2.5, 2.2] };

/* ============================================================
   v2.5.6 신규 6직업 Q 스킬 설정
   ============================================================ */
/* ① 참상의 서약 기사(blood_knight) Q 「피의 성창 투창」 — 전방 목표 지점으로 거대 성창 투척 비행 → 착탄 시 핏빛 충격파 폭발
      + 창가시 솟구침 + 범위 내 적 3초간 붉은 사슬 속박(이동 정지) & 출혈 */
const LANCE_CFG = { dist: 190, fly: 0.26, r: 108, dmgMul: 1.55, add: 12, root: 3.0, bleed: [4.0, 3.2], kb: 130, spikes: 6 };
/* ② 검은 뿔 폴암 기사(horn_halberdier) Q 「쌍월 파천참」 — 360° 거대 쌍월 회전 베기 후 전방 지면에 거대 초승달 파쇄 폭발(광역 넉백 + 강출혈) */
const CLEAVE_CFG = { spinR: 156, spinArc: Math.PI * 2, spinMul: 1.05, spinAdd: 8, spinBleed: [3.0, 2.6], spinKb: 90,
  delay: 0.20, dist: 130, R: 146, arc: 1.25, mul: 1.35, add: 10, bleed: [4.5, 3.4], kb: 300 };
/* ③ 맹인 납도 검객(blind_iaido) Q 「심안 발도 · 납도」 — 1.5초 발도 태세(이동·평타·패링 가능 · 발도 표식) → Q 재입력/만료 시 납도
      + 벤 적·패링 자리 참격 일제 폭발(패링 성공 시 피해 대폭 증가) → 납도 후 쿨타임 시작 */
const IAIDO_CFG = { stance: 1.5, R: 150, arc: 1.6, mul: 1.25, add: 10, parryBase: 1.5, parryPer: 0.5, parryMax: 3.0, parryFxR: 66, bleed: [3.5, 2.8], burstR: 74 };
/* ④ 괴물 도축자(monster_butcher) Q 「광란의 도축 난도질」 — 전방 8연속 초고속 교차 난도질(0.06초 간격) + 광역 출혈 + 처치 시 HP 회복 */
const BUTCHER_CFG = { hits: 8, interval: 0.06, R: 112, arc: 1.6, mul: 0.30, add: 2, bleed: [3.0, 2.6], heal: 4, kb: 26 };
/* ⑤ 핏빛 광투사(blood_brawler) Q 「철혈 연타 · 파쇄권」 — 전방 6연속 주먹 잔상 러시 후 마지막 정권 충격파 폭발(강한 넉백 + 1.2초 기절) */
const BRAWLER_CFG = { hits: 6, interval: 0.05, R: 90, arc: 0.92, mul: 0.34, add: 2, kb: 8,
  finalR: 118, finalArc: 0.95, finalMul: 1.25, finalAdd: 8, finalKb: 320, stun: 1.2 };
/* ⑥ 가면 무도회 결투사(mask_duelist) Q 「심홍 결투 인장」 — 원형 스텝으로 전방/주변 적에 장미 인장 각인 → 0.4초 뒤 동시 관통 폭발 + 강출혈 */
const ROSE_CFG = { R: 148, delay: 0.4, step: 46, mul: 1.35, add: 10, bleed: [4.0, 3.4], kb: 110, maxTargets: 12 };

/* ============================================================
   v2.5.7 2차 신규 5직업 Q 스킬 설정
   ============================================================ */
/* ⑦ 유황 방화광(sulfur_pyro) Q 「유황 용광로 폭발」 — 360° 유황 화염 고리 폭발 + 지면 3초 유황 불장판(0.4초마다 지속 피해·화상·둔화) */
const PYRO_CFG = { R: 168, mul: 1.35, add: 10, kb: 190, burn: [4.0, 2.8], zoneR: 150, zoneDur: 3.0, zoneTick: 0.4, zoneMul: 0.30, zoneAdd: 2, zoneBurn: [3.2, 2.4], slow: 1.2 };
/* ⑧ 금서 서기관(forbidden_scribe) Q 「금서 해방 · 심연 촉수」 — 거대 금서 환영 + 여러 갈래 심연 촉수 강타·출혈·1.8초 속박 */
const SCRIBE_CFG = { R: 172, dist: 92, mul: 1.50, add: 12, bleed: [4.0, 3.2], root: 1.8, kb: 120, tentacles: 7, dur: 1.1 };
/* ⑨ 성채 석궁병(citadel_arbalist) Q 「공성 철창포」 — 거대 공성 철창 직선 관통·강넉백 + 벽/사거리 끝 착탄 시 충격파 파편 광역 폭발 */
const ARBALIST_CFG = { maxDist: 520, fly: 0.22, pathR: 34, mul: 1.55, add: 12, kb: 320, r: 118, endMul: 1.15, endAdd: 8, endKb: 260 };
/* ⑩ 마탄의 사수(freischutz) Q 「일곱 번째 마탄」 — 방 안 적들 사이 최대 7번 자동 도탄 연쇄 추적 관통, 7번째 타격은 푸른·진홍 악마 불꽃 광역 폭발 */
const FREISCHUTZ_CFG = { hits: 7, interval: 0.10, seekR: 460, mul: 0.62, add: 4, finalR: 138, finalMul: 1.45, finalAdd: 14, finalKb: 160 };
/* ⑪ 중갑 탄약수(heavy_gunner) Q 「과열 탄막 폭풍」 — 3초간 전방 부채꼴 초고속 황동 탄환·붉은 예광탄 난사(탄피·넉백·화상) + 시전 중 피해 35% 감소 */
const GUNNER_CFG = { dur: 3.0, iv: 0.055, R: 420, spd: 960, arc: 0.66, mul: 0.20, add: 1, kb: 24, burn: [3.0, 2.0], dr: 0.35 };

/* v2.5.9 5대 극단 화신 Q 스킬 설정 */
const RUIN_Q_CFG = { dist: 96, R: 150, mul: 2.0, add: 16, kb: 320, bleed: [3.5, 2.8], riftR: 124 };
const GALE_Q_CFG = { R: 138, dirs: 5, hits: 5, interval: 0.055, mul: 0.46, add: 3, bleed: [3.2, 2.6], dash: 54, dashT: 0.10, backT: 0.16 };
const IMMORTAL_Q_CFG = { R: 142, shieldPct: 0.30, mul: 1.15, add: 8, lostMul: 1.25, kb: 340, bleed: [3.5, 2.8] };
const DESIRE_Q_CFG = { dist: 132, R1: 132, mul1: 1.55, add1: 14, kb1: 50, spin: 0.5, R2: 180, mul2: 1.0, add2: 10, kb2: 150, crownMul: 2.6, chaliceMul: 1.85, skull3Mul: 1.65, skull2Mul: 1.85, mismatchMul: 1.35, coins: 14, fearCut: 10, madAdd: 3, bleed: [5.0, 3.6], healPct: 0.08 };
/* v2.6.1 욕망의 화신(desire_avatar) 고유 패시브 「탐욕의 저울」 — 보유 코인(run.coins) 50개당 피해 +6% (최대 8스택 = +48%) */
const DESIRE_PASSIVE_CFG = { coinStep: 50, pct: 0.06, maxStacks: 8 };

/* ============================================================
   v2.6.2 무명의 노기사(nameless_knight) · 전용 무기 서약의 강철검(oath_steel_sword) 설정
   ============================================================ */
/* 고유 패시브 「이뤄지지 못한 기사도」 — 체력 50% 이하이거나 반경 220px 이내 생존 파티원이 있으면
   받는 피해 추가 -10% (VIT 감쇄와 별도/곱연산) · 치명타 확률 +15% */
const OATH_PASSIVE_CFG = { hpFrac: 0.50, partyR: 220, dmgCut: 0.10, critAdd: 0.15 };
/* 4단계 자체 연마 승급 — run.swordTier(1~4) · run.swordXp · 필요 XP 누적 임계값 [0,100,260,480] */
const OATH_SWORD_CFG = {
  tierNames: ['낡은 철검', '잘 닦인 강철검', '다마스커스 명검', '백은 극한의 명검'],
  xpNeed: [0, 100, 260, 480],
  dmgMul: [1.0, 1.25, 1.55, 1.90],
  spdAdd: [0.0, 0.0, 0.12, 0.20],     // 공속 +12% / +20%
  critAdd: [0.0, 0.0, 0.10, 0.20],    // 치명타 확률 +10% / +20%
  rangeAdd: [0, 10, 18, 26],          // range 122 → 132 → 140 → 148
  killXp: { normal: 6, elite: 25, boss: 60 },
  dismantleXp: [25, 40, 60, 85],      // 무기 분해(연마 흡수) — 일반/희귀/영웅/심연
  dismantleCoin: [4, 7, 11, 16]
};
/* Q 「백전노장의 검무 · 호위 일섬」 (쿨 10s, 순수 강철 검술 — 마법·오라 없음)
   ① 시전 즉시 반경 150px 적 투사체 전부 상쇄 ② 조준 방향 짧은 파고들기 + 정밀 연참(1~2단계 2연참 / 3~4단계 3연속)
   ③ 4초간 호위 태세 — 본인 받는 피해 -35% · 반경 220px 파티원 받는 피해 -25% */
const OATH_Q_CFG = { deflectR: 150, dash: 62, range: 132, arc: 1.25, hits12: 2, hits34: 3, interval: 0.09,
  mul: 0.62, add: 5, bleed: [3.2, 2.6], stagger: 0.30, kb: 70, guardDur: 4.0, selfDr: 0.35, wardR: 220, partyDr: 0.25 };
const MIND_Q_CFG = { dist: 70, R: 140, mul: 1.65, add: 14, stun: 1.5, purity: 15, torchGain: 35 };

/* ============================================================
   v2.6.4 41번째 직업 불탄 대장간 견습공(burnt_blacksmith) · 무기 달궈진 쐐기 망치(cross_peen_hammer) 설정
   ============================================================ */
/* Q 「화덕 불티 강타」 (쿨 10s) — 조준 방향으로 80px 짧게 도약해 바닥을 내리찍는다.
   마법 오라 없이 순수 붉은 쇳가루 불꽃·불티 충격파(반경 140px) → 광역 피해 + 화상 + 1.4초 기절 + 강한 넉백 */
const BLACKSMITH_Q_CFG = { dash: 80, R: 140, mul: 1.55, add: 12, burn: [4.5, 3.0], stun: 1.4, kb: 320 };

/* ============================================================
   v2.6.4 42번째 직업 성당 시계탑 시계지기(clock_keeper) · 무기 성당 대분침(cathedral_clock_hand) 설정
   ============================================================ */
/* Q 「자정의 12연타」 (쿨 9.5s) — 반경 155px 내 적들을 12틱에 걸쳐 시계방향 초고속 찌르기·베기 난타 + 출혈.
   마법 원반·룬 없음: 바닥에 칼끝 긁힌 선 12가닥과 황동·강철 스파크만 남기는 순수 물리 연타.
   틱당 ×0.32 (+2) — 단일 대상 총 12틱 ≈ 무기 기본 피해의 6배 이하(완만한 계수) */
const CLOCK_Q_CFG = { R: 155, hits: 12, interval: 0.05, mul: 0.32, add: 2, bleed: [3.2, 2.6], kb: 36, arc: 0.62, spiral: 0.24, scratch: 12 };

/* ============================================================
   v2.6.5 43번째 직업 탈영한 성벽 궁수(longbow_archer) · 무기 성벽의 장궁(wall_longbow) 설정
   ============================================================ */
/* 활 차지 사격 — 짧게 탭/클릭(tapK 0.12초 미만)은 속사(k=0: 공 19 · 관통 없음).
   꾹 누르면 최대 maxT 0.7초까지 시위를 당겨 k(0..1) 만큼 피해(최대 2.1배=공 40 상당) · 속도(×1.5) · 사거리(×1.35) 상승.
   k>=0.5 는 2체 관통(pierceMid), 풀차지(k>=0.92)는 적 3체 일직선 관통(pierceFull). */
const WALL_LONGBOW_CFG = { maxT: 0.7, tapK: 0.12, dmgMul: 2.1, spdMul: 1.5, rangeMul: 1.35, pierceMidK: 0.5, pierceFullK: 0.92, pierceMid: 2, pierceFull: 3 };

/* Q 「성벽의 화살비」 (쿨 10s) — 조준 방향 전방 dist 190px 지점 반경 R 120px 구역에 붉은·강철 화살이 수직 낙하.
   8틱(0.24초 간격, 총 1.92초) 다단히트 + 출혈 3.0×2.4초 + 둔화 1.5초. 틱당 ×0.38 (+4) — 8틱 총합도 완만. 화살 32발(틱당 4발)이 1.9초 동안 쉬지 않고 수직 낙하. */
const LONGBOW_Q_CFG = { dist: 190, R: 120, ticks: 8, interval: 0.24, mul: 0.38, add: 4, bleed: [3.0, 2.4], slow: 1.5, kb: 16, arrows: 32, fallT: 0.24, stickT: 0.54 };

/* v2.6.0 몹·중간보스·보스 모션 시트 메타 (tools/pack_mob_v260.py 생성)
   ch = 셀 안 캐릭터 최대 높이(px) · wf = 걷기 8프레임 초당 프레임 · ah = 공격 후 회수 홀드(초) */
const MOB_MOTION = {"skeleton":{"ch":88,"wf":6.2,"ah":0.3},"grave_wraith":{"ch":91,"wf":6.5,"ah":0.3},"coffin_bearer":{"ch":121,"wf":5.0,"ah":0.36},"ghoul":{"ch":84,"wf":7.0,"ah":0.3},"maggot":{"ch":76,"wf":5.5,"ah":0.3},"pus_abomination":{"ch":121,"wf":4.6,"ah":0.36},"cultist":{"ch":114,"wf":6.0,"ah":0.3},"zealot":{"ch":96,"wf":6.2,"ah":0.3},"flesh_hound":{"ch":112,"wf":7.0,"ah":0.36},"flesh_giant":{"ch":116,"wf":6.4,"ah":0.3},"coin_specter":{"ch":116,"wf":6.4,"ah":0.3},"gold_exec":{"ch":123,"wf":5.2,"ah":0.36},"drowned_crawler":{"ch":91,"wf":6.5,"ah":0.3},"barnacle_leech":{"ch":96,"wf":5.5,"ah":0.3},"abyss_diver":{"ch":125,"wf":4.8,"ah":0.36},"blood_leech":{"ch":88,"wf":6.5,"ah":0.3},"flayed_torso":{"ch":88,"wf":6.0,"ah":0.3},"meat_choir":{"ch":123,"wf":4.2,"ah":0.36},"iron_penitent":{"ch":99,"wf":6.0,"ah":0.3},"saw_puppet":{"ch":101,"wf":7.0,"ah":0.3},"iron_maiden":{"ch":123,"wf":4.4,"ah":0.36},"void_shade":{"ch":96,"wf":7.0,"ah":0.3},"rift_stalker":{"ch":99,"wf":7.0,"ah":0.3},"bell_herald":{"ch":128,"wf":4.4,"ah":0.36},"bone_warlock":{"ch":116,"wf":6.4,"ah":0.3},"stalker":{"ch":114,"wf":7.5,"ah":0.3},"mb_iron_maiden":{"ch":144,"wf":4.1,"ah":0.44},"mb_bone_necro":{"ch":144,"wf":4.1,"ah":0.44},"mb_plague_pus":{"ch":148,"wf":4.1,"ah":0.44},"mb_rat_chimera":{"ch":137,"wf":4.8,"ah":0.44},"mb_blood_zealot":{"ch":144,"wf":4.1,"ah":0.44},"mb_flayed_cerb":{"ch":142,"wf":4.8,"ah":0.44},"mb_gold_exec":{"ch":148,"wf":4.1,"ah":0.44},"mb_vault_gargoyle":{"ch":144,"wf":4.1,"ah":0.44},"mb_anchor_diver":{"ch":151,"wf":4.1,"ah":0.44},"mb_kraken_jailer":{"ch":146,"wf":4.1,"ah":0.44},"mb_bone_weaver":{"ch":144,"wf":4.8,"ah":0.44},"mb_leech_queen":{"ch":148,"wf":4.1,"ah":0.44},"mb_iron_torturer":{"ch":151,"wf":4.2,"ah":0.44},"mb_brazier_golem":{"ch":151,"wf":4.1,"ah":0.44},"mb_void_exec":{"ch":151,"wf":4.1,"ah":0.44},"mb_eye_herald":{"ch":148,"wf":4.1,"ah":0.44},"boss_chain":{"ch":207,"wf":3.2,"ah":0.56},"boss_flesh":{"ch":196,"wf":2.6,"ah":0.56},"boss_eye":{"ch":252,"wf":2.6,"ah":0.56},"boss_void":{"ch":252,"wf":2.8,"ah":0.56},"boss_drowned":{"ch":209,"wf":3.0,"ah":0.56},"boss_choir":{"ch":224,"wf":2.4,"ah":0.56},"boss_seraph":{"ch":252,"wf":2.8,"ah":0.56},"boss_unmaker":{"ch":252,"wf":3.0,"ah":0.56}};
