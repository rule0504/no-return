/* ============================================================
   돌이킬 수 없는 길 (NO RETURN) — data.js
   ============================================================ */
'use strict';
const GAME = { ko: '돌이킬 수 없는 길', en: 'NO RETURN', ver: '1.0.0' };

/* ---------------- 4 floors ---------------- */
const FLOORS = {
  1: { ko: '사슬의 회랑', en: 'HALL OF CHAINS', rooms: [6, 7], tag: '#f2e2c2' },
  2: { ko: '역병의 수몰고', en: 'PLAGUE CISTERN', rooms: [6, 7], tag: '#c8e0a0' },
  3: { ko: '심연의 전당', en: 'ABYSSAL HALL', rooms: [8, 10], tag: '#c9b0ff' },
  4: { ko: '황금의 나락', en: 'GOLDEN ABYSS', rooms: [10, 12], tag: '#ffd76b' }
};
const SAVE_KEY = 'no-return-save-v1';

const ST = ['STR', 'SPD', 'VIT', 'GREED', 'SANITY'];
const ST_KO = { STR: '근력', SPD: '공속', VIT: '생명', GREED: '탐욕', SANITY: '정신' };
const ST_DESC = {
  STR: '피해 +6%',
  SPD: '공격속도 +5% · 이동 +2%',
  VIT: '최대 HP +10',
  GREED: '치명 +3% · 코인 +6%',
  SANITY: '공포·광기 저항 +6% · 극복 +2%'
};
const STAT_MAX = 7;
const LV_COST = [40, 80, 140, 220, 320, 450, 600];
const CLASS_COST = 200;
const UPG_KEYS = ['STR', 'SPD', 'VIT', 'GREED', 'SANITY'];
const UPG_COST = [30, 55, 90, 140, 200, 280, 380];
const UPG_MAX = 7;
const UPG_DESC = {
  STR: '피해 +2%', SPD: '공격속도 +1.5% · 이동 +0.8%', VIT: '최대 HP +3',
  GREED: '치명 +1% · 코인 +2.5%', SANITY: '공포·광기 저항 +2%'
};
const UPG_KO = { STR: '근력 단련', SPD: '속도 수련', VIT: '생명 연마', GREED: '탐욕 각성', SANITY: '정신 집중' };

/* ---------------- 12 classes (all unlockable at 200 GEM) ---------------- */
const CLASSES = [
  { id: 'exec', ko: '집행관', en: 'EXECUTIONER', base: { STR: 2, SPD: 1, VIT: 1, GREED: 0, SANITY: 1 }, weapon: 'greatsword',
    skill: { name: '단두대 처형', desc: '전방에 거대한 도끼를 내려찍는다. 처치 시 HP 2 회복, 광기 +2.', cd: 9 },
    pal: { cloak: '#3a2c33', cloak2: '#1d1418', hood: '#2a1e24', trim: '#8a2a2e', glow: '#ffd9a0', eye: '#ffe7b0' }, head: 'hood' },
  { id: 'powder', ko: '화약공', en: 'POWDER-SMITH', base: { STR: 1, SPD: 0, VIT: 1, GREED: 2, SANITY: 1 }, weapon: 'shotgun',
    skill: { name: '유황 지뢰', desc: '폭발 지뢰 3개를 심는다. 폭발이 어둠을 잠시 밝힌다.', cd: 10 },
    pal: { cloak: '#4a3a26', cloak2: '#261b10', hood: '#3a2a1a', trim: '#d98a2a', glow: '#ffb44a', eye: '#ffd27a' }, head: 'goggles' },
  { id: 'flag', ko: '고행자', en: 'FLAGELLANT', base: { STR: 2, SPD: 0, VIT: 2, GREED: 0, SANITY: 1 }, weapon: 'whip',
    skill: { name: '속죄의 가시', desc: 'HP 5%를 자해하고 주위를 휘두른다. 2명 이상 적중 시 잃은 HP를 흡수하고 공포 -5.', cd: 8 },
    pal: { cloak: '#5a4a44', cloak2: '#2c211e', hood: '#6b564c', trim: '#a41c26', glow: '#ff7a70', eye: '#ffd9d0' }, head: 'bandage' },
  { id: 'plague', ko: '역병의사', en: 'PLAGUE DOCTOR', base: { STR: 1, SPD: 1, VIT: 1, GREED: 0, SANITY: 2 }, weapon: 'throwing_axes',
    skill: { name: '역병 플라스크', desc: '광역 독안개를 뿌린다. 적을 중독시키고 이동을 크게 둔화시킨다.', cd: 8 },
    pal: { cloak: '#243430', cloak2: '#101a18', hood: '#1c2a27', trim: '#6fae6a', glow: '#9be27a', eye: '#d4ffb0' }, head: 'beak' },
  { id: 'abyss', ko: '심연술사', en: 'ABYSSALIST', base: { STR: 0, SPD: 1, VIT: 1, GREED: 1, SANITY: 2 }, weapon: 'bone_staff',
    skill: { name: '공허 촉수', desc: '바닥 촉수가 적을 속박한다. 내 공포가 높을수록 피해가 커진다.', cd: 11 },
    pal: { cloak: '#2e2248', cloak2: '#150e26', hood: '#241a3c', trim: '#9a6bff', glow: '#b48bff', eye: '#d9c2ff' }, head: 'tentacle' },
  { id: 'grave', ko: '도굴꾼', en: 'GRAVEROBBER', base: { STR: 1, SPD: 3, VIT: 0, GREED: 1, SANITY: 0 }, weapon: 'twin_daggers',
    skill: { name: '연막 도약', desc: '무적 상태로 도약한다. 적중한 적을 표식해 코인을 더 떨어뜨린다.', cd: 7 },
    pal: { cloak: '#2e3a30', cloak2: '#141c16', hood: '#243026', trim: '#c9a45c', glow: '#ffe08a', eye: '#fff0b8' }, head: 'bandana' },
  { id: 'wraith', ko: '망령총수', en: 'WRAITH GUNSLINGER', base: { STR: 2, SPD: 2, VIT: 0, GREED: 1, SANITY: 0 }, weapon: 'revolver',
    skill: { name: '팬 해머', desc: '부채꼴로 6연발 관통 사격. 치명타 시 탄창이 즉시 재장전된다.', cd: 9 },
    pal: { cloak: '#2c2a38', cloak2: '#15141d', hood: '#22202e', trim: '#8a8fb0', glow: '#bfe0ff', eye: '#e6f4ff' }, head: 'hat' },
  { id: 'inq', ko: '이단심문관', en: 'INQUISITOR', base: { STR: 2, SPD: 0, VIT: 1, GREED: 0, SANITY: 2 }, weapon: 'halberd',
    skill: { name: '심판의 성화', desc: '성스러운 불기둥으로 강타한다. 횃불 광휘 +25% 회복, 어둠의 적 노출.', cd: 12 },
    pal: { cloak: '#4a3830', cloak2: '#231a16', hood: '#3a2c26', trim: '#e0b44a', glow: '#ffe08a', eye: '#fff2c4' }, head: 'crown' },
  { id: 'iron', ko: '철가면', en: 'IRON MASK', base: { STR: 1, SPD: 0, VIT: 2, GREED: 1, SANITY: 1 }, weapon: 'axe',
    skill: { name: '쇠사슬 돌진', desc: '전방으로 돌진해 적을 쓸어낸다. 3초간 받는 피해 -60%.', cd: 8 },
    pal: { cloak: '#38383c', cloak2: '#1a1a1d', hood: '#2c2c30', trim: '#8c8f96', glow: '#d6dae0', eye: '#f0f3f7' }, head: 'mask' },
  { id: 'fortune', ko: '점술사', en: 'FORTUNE TELLER', base: { STR: 0, SPD: 1, VIT: 1, GREED: 1, SANITY: 2 }, weapon: 'tarot',
    skill: { name: '피의 타로', desc: '저주 카드 3장을 던진다. 출혈·공포·약화 중 하나가 무작위로 폭발한다.', cd: 8 },
    pal: { cloak: '#3c2842', cloak2: '#1c1220', hood: '#2c1c32', trim: '#c95a8a', glow: '#ff8ac0', eye: '#ffd0e6' }, head: 'veil' },
  { id: 'hound', ko: '사냥개', en: 'HOUNDMASTER', base: { STR: 1, SPD: 2, VIT: 1, GREED: 0, SANITY: 1 }, weapon: 'harpoon',
    skill: { name: '광견 돌격', desc: '핏빛 사냥개 2마리를 소환한다. 어둠 속 적을 추적하며 출혈을 입힌다.', cd: 12 },
    pal: { cloak: '#3e2e22', cloak2: '#1e1610', hood: '#30241a', trim: '#b04a2a', glow: '#ff9a5a', eye: '#ffd2a8' }, head: 'fur' },
  { id: 'bank', ko: '파산자', en: 'BANKRUPT', base: { STR: 1, SPD: 1, VIT: 0, GREED: 3, SANITY: 0 }, weapon: 'mace',
    skill: { name: '코인 산탄', desc: '보유 코인 일부를 흩뿌려 폭딜한다. 코인이 많을수록 강해진다.', cd: 8 },
    pal: { cloak: '#4a3e2a', cloak2: '#231c10', hood: '#3a2f1e', trim: '#e0b44a', glow: '#ffd76b', eye: '#fff0b0' }, head: 'tophat' }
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
  greed: { ko: '탐욕의 피', desc: '처치 코인 +30%. 받는 피해 +15%.', col: '#ffd76b', dmgMul: 1.1 }
};

/* ---------------- 18 weapon types ---------------- */
const WTYPES = {
  /* melee */
  greatsword: { ko: '대검', en: 'GREATSWORD', cat: 'melee', dmg: 24, cd: 0.52, range: 108, arc: 1.75, kb: 100, desc: '넓고 묵직한 베기' },
  cleaver: { ko: '도살도', en: 'HEAVY CLEAVER', cat: 'melee', dmg: 21, cd: 0.42, range: 90, arc: 1.5, kb: 60, desc: '빠른 도살 참격' },
  twin_daggers: { ko: '쌍단검', en: 'TWIN DAGGERS', cat: 'melee', dmg: 10, cd: 0.19, range: 70, arc: 1.15, kb: 24, desc: '초근접 연속 베기' },
  mace: { ko: '가시 철퇴', en: 'SPIKED MACE', cat: 'melee', dmg: 28, cd: 0.62, range: 96, arc: 1.25, kb: 220, desc: '강한 넉백과 기절' },
  axe: { ko: '처형인 도끼', en: 'EXECUTIONER AXE', cat: 'melee', dmg: 26, cd: 0.55, range: 100, arc: 1.55, kb: 90, desc: '처형용 큰 도끼' },
  rapier: { ko: '핏빛 레이피어', en: 'BLOOD RAPIER', cat: 'melee', dmg: 17, cd: 0.28, range: 126, arc: 0.5, kb: 30, desc: '길고 빠른 찌르기' },
  /* mid */
  shotgun: { ko: '더블배럴 샷건', en: 'DOUBLE-BARREL SHOTGUN', cat: 'mid', dmg: 8, cd: 0.62, mag: 2, reload: 1.1, pellets: 5, spread: 0.5, range: 300, pspd: 900, life: 0.34, kb: 50, desc: '탄창 2발 근중거리 산탄' },
  whip: { ko: '철제 사슬채찍', en: 'IRON CHAIN WHIP', cat: 'mid', dmg: 13, cd: 0.36, range: 176, arc: 0.42, kb: 70, desc: '긴 사거리 채찍' },
  harpoon: { ko: '작살창', en: 'HARPOON SPEAR', cat: 'mid', dmg: 20, cd: 0.7, range: 290, arc: 0.12, pull: 150, pspd: 760, life: 0.55, kb: 40, desc: '적을 끌어당기는 작살' },
  halberd: { ko: '톱니 할버드', en: 'SERRATED HALBERD', cat: 'mid', dmg: 20, cd: 0.48, range: 134, arc: 1.9, kb: 120, desc: '넓은 중거리 휘두르기' },
  flamer: { ko: '유황 화염방사기', en: 'BRIMSTONE FLAMER', cat: 'mid', dmg: 5, cd: 0.09, mag: 12, reload: 1.4, range: 190, arc: 0.7, desc: '탄창 12발 화염 분사' },
  throwing_axes: { ko: '투척 도끼', en: 'THROWING AXES', cat: 'mid', dmg: 16, cd: 0.4, mag: 4, reload: 0.9, range: 350, pspd: 780, life: 0.6, kb: 30, desc: '탄창 4개 회전 투척' },
  /* long */
  revolver: { ko: '플린트락 리볼버', en: 'FLINTLOCK REVOLVER', cat: 'long', dmg: 14, cd: 0.26, mag: 6, reload: 1.0, range: 430, pspd: 880, life: 0.62, kb: 24, desc: '탄창 6발 연사 권총' },
  musket: { ko: '장총 머스켓', en: 'LONG MUSKET', cat: 'long', dmg: 40, cd: 0.95, mag: 1, reload: 1.3, range: 620, pspd: 1350, life: 0.7, pierce: 3, kb: 110, desc: '탄창 1발 관통 저격' },
  bone_staff: { ko: '해골 지팡이', en: 'BONE STAFF', cat: 'long', dmg: 12, cd: 0.38, range: 390, pspd: 520, life: 1.3, homing: 3.4, desc: '유도 해골탄' },
  grimoire: { ko: '피의 마도서', en: 'BLOOD GRIMOIRE', cat: 'long', dmg: 9, cd: 0.5, range: 360, bolts: 3, spread: 0.32, pspd: 700, life: 0.62, desc: '3갈래 핏빛 탄' },
  crossbow: { ko: '심연 석궁', en: 'ABYSSAL CROSSBOW', cat: 'long', dmg: 22, cd: 0.55, mag: 3, reload: 1.15, range: 480, pspd: 1050, life: 0.6, pierce: 2, kb: 60, desc: '탄창 3발 관통 볼트' },
  tarot: { ko: '저주 타로 덱', en: 'CURSED TAROT DECK', cat: 'long', dmg: 13, cd: 0.45, range: 320, pspd: 620, life: 0.9, bounce: 2, desc: '적 사이를 튕기는 카드' }
};
const WT_IDS = Object.keys(WTYPES);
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
  { id: 'moth', ko: '죽음나방', desc: '피격 시 25% 확률로 공포 -10' }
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
  { id: 'silent_sanctuary', ko: '침묵의 성소', icon: '🕯️', relics: ['bone', 'candle'], desc: '공포 50% 이상일 때 이동속도 +10%, 캠프·고해소 정화량 +15%' }
];
const SYNERGY_MAP = {};
SYNERGIES.forEach(s => SYNERGY_MAP[s.id] = s);

/* ---------------- room types ---------------- */
const ROOMS = {
  battle:    { ko: '전투', en: 'BATTLE', tag: 't-battle', desc: '몬스터가 도사린다. 처치하면 코인과 아이템이 떨어진다.', icon: 'skull' },
  treasure:  { ko: '보물·무기', en: 'TREASURE', tag: 't-treasure', desc: '상자에서 새 무기·코인·유물을 얻을 수 있다.', icon: 'chest' },
  camp:      { ko: '캠프', en: 'CAMP', tag: 't-camp', desc: '공포 0 정화 · 횃불 회복 · HP 회복 · 코인 강화.', icon: 'campfire' },
  confession:{ ko: '피의 고해소', en: 'CONFESSION', tag: 't-confession', desc: '광기를 정화하거나 코인·버프로 치환한다.', icon: 'confession' },
  altar:     { ko: '젬 추출 제단', en: 'GEM ALTAR', tag: 't-altar', desc: '300 코인을 바쳐 10 GEM을 추출한다.', icon: 'altar' },
  rift:      { ko: '공허 균열', en: 'VOID RIFT', tag: 't-rift', desc: '고위험 엘리트 전투. 살아남으면 8~15 GEM.', icon: 'rift' },
  boss:      { ko: '층 보스', en: 'FLOOR BOSS', tag: 't-boss', desc: '층의 주인이 기다린다.', icon: 'boss' }
};
const BOSSES = {
  1: { id: 'boss_chain', ko: '사슬 집행자', en: 'CHAIN EXECUTIONER', gem: 10 },
  2: { id: 'boss_flesh', ko: '역병 살덩이 군주', en: 'PLAGUE FLESH LORD', gem: 20 },
  3: { id: 'boss_eye', ko: '심연의 눈알 거수', en: 'ABYSSAL EYE COLOSSUS', gem: 35 },
  4: { id: 'boss_void', ko: '동전의 공허왕', en: 'VOID KING OF COINS', gem: 60 }
};
const ROOM_DOOR_POOL = ['battle', 'battle', 'battle', 'treasure', 'treasure', 'camp', 'confession', 'altar', 'rift'];
/* 층별 특화 방 풀 — 3층은 심연 의식(고해소·제단·균열), 4층은 탐욕(보물·제단·균열) 비중↑ */
const FLOOR_ROOM_POOLS = {
  1: ROOM_DOOR_POOL,
  2: ['battle', 'battle', 'battle', 'treasure', 'treasure', 'camp', 'confession', 'altar', 'rift', 'rift'],
  3: ['battle', 'battle', 'battle', 'treasure', 'camp', 'confession', 'confession', 'altar', 'rift', 'rift'],
  4: ['battle', 'battle', 'battle', 'treasure', 'treasure', 'treasure', 'camp', 'altar', 'altar', 'rift', 'rift']
};
const FLOOR_ENEMY_POOLS = {
  1: [['skeleton', 0.45], ['ghoul', 0.30], ['cultist', 0.25]],
  2: [['skeleton', 0.26], ['ghoul', 0.28], ['cultist', 0.24], ['brute', 0.22]],
  3: [['ghoul', 0.22], ['cultist', 0.30], ['brute', 0.26], ['stalker', 0.22]],
  4: [['cultist', 0.20], ['brute', 0.38], ['ghoul', 0.14], ['stalker', 0.28]]
};

/* ---------------- enemy templates (v1.2 하드코어 밸런스: 대폭 상향) ---------------- */
const ENEMIES = {
  skeleton: { ko: '뼈 병사', hp: 62, spd: 82, dmg: 12, r: 16, atkCd: 1.05, windup: 0.34, reach: 48, coins: [4, 7], kind: 'melee' },
  ghoul:    { ko: '시체 흡혈귀', hp: 44, spd: 138, dmg: 11, r: 15, atkCd: 0.85, windup: 0.24, reach: 44, coins: [4, 7], kind: 'melee' },
  cultist:  { ko: '핏빛 광신도', hp: 46, spd: 64, dmg: 12, r: 15, atkCd: 1.65, windup: 0.42, reach: 280, coins: [5, 9], kind: 'ranged', bspd: 265 },
  brute:    { ko: '사슬 거인', hp: 180, spd: 60, dmg: 24, r: 23, atkCd: 1.35, windup: 0.5, reach: 64, coins: [14, 22], kind: 'melee', elite: true },
  stalker:  { ko: '추적자', hp: 120, spd: 104, dmg: 17, r: 17, atkCd: 1.05, windup: 0.3, reach: 48, coins: [10, 17], kind: 'stalker' },
  boss_chain: { ko: '사슬 집행자', hp: 1100, spd: 68, dmg: 26, r: 36, atkCd: 1.25, windup: 0.5, reach: 98, coins: [60, 85], kind: 'boss', boss: 1 },
  boss_flesh: { ko: '역병 살덩이 군주', hp: 1900, spd: 46, dmg: 28, r: 44, atkCd: 1.35, windup: 0.55, reach: 118, coins: [85, 120], kind: 'boss', boss: 2 },
  boss_eye:   { ko: '심연의 눈알 거수', hp: 3200, spd: 52, dmg: 34, r: 52, atkCd: 1.25, windup: 0.55, reach: 112, coins: [120, 160], kind: 'boss', boss: 3 },
  boss_void:  { ko: '동전의 공허왕', hp: 4600, spd: 58, dmg: 40, r: 50, atkCd: 1.2, windup: 0.5, reach: 118, coins: [150, 200], kind: 'boss', boss: 4 }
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
  tarot:         { muzzle: 'tarot',     hit: 'arcane', col: '#ff8ac0' }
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
  /* enemy */
  ebolt:         { k: 'box', fwd: 11, back: 15, hw: 12.8 },
  chain:         { k: 'box', fwd: 14.2, back: 22.5, hw: 14 },
  eye:           { k: 'circle', r: 12.5 },
  gold:          { k: 'circle', r: 11.5 },
  acid:          { k: 'circle', r: 12.5 }
};

/* 보스 단발 피해 상한(최대 HP 대비) — 풀강화 한 방으로 보스 체력이 뭉텅이로 날아가지 않게 */
const BOSS_HIT_CAP = 0.07;
