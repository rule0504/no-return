#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6.0 몹·중간보스·보스 모션 시트 생성기 — 전 50종(일반 몹 26 · 중간보스 16 · 보스 8)의
   걷기 8프레임(4×2) + 공격 8프레임(4×2) 크로마키 시트를 `images --edit` 로 생성한다.

   사용법:
     python3 tools/gen_mob_v260.py --list
     python3 tools/gen_mob_v260.py [--workers=N] [--force] [key ...]        (key 지정 시 해당 몹만)
     python3 tools/gen_mob_v260.py walk:skeleton atk:skeleton
     python3 tools/gen_mob_v260.py --missing          (= 원본이 없는 작업만)
"""
import os, sys, subprocess, time, glob
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(BASE))          # /workspace
OUT = os.path.join(WS, 'work', 'murim-shots', 'v260')
EDIT = os.path.join(BASE, 'art_src', 'v260', 'edit')
os.makedirs(OUT, exist_ok=True); os.makedirs(EDIT, exist_ok=True)

# ---------------- 50종 스프라이트 키 메타 (key → (SPR_H, tier, source)) ----------------
# tier: 'mob' 일반(소형·표준) / 'heavy' 일반 대형·엘리트 / 'mb' 중간보스 / 'boss' 보스
KEYS = {
  'skeleton':        (68,  'mob',   'art_src/skeleton.webp'),
  'grave_wraith':    (70,  'mob',   'art_src/v6/grave_wraith.webp'),
  'coffin_bearer':   (104, 'heavy', 'art_src/v6/coffin_bearer.webp'),
  'ghoul':           (62,  'mob',   'art_src/ghoul.webp'),
  'maggot':          (66,  'mob',   'art_src/v6/maggot.webp'),
  'pus_abomination': (104, 'heavy', 'art_src/v6/pus_abomination.webp'),
  'cultist':         (88,  'mob',   'art_src/v22/cultist.webp'),
  'zealot':          (74,  'mob',   'art_src/v6/zealot.webp'),
  'flesh_hound':     (92,  'heavy', 'art_src/v6/flesh_hound.webp'),
  'flesh_giant':     (96,  'mob',   'art_src/v6/flesh_giant.webp'),   # ENEMIES.brute 스프라이트 키
  'coin_specter':    (92,  'mob',   'art_src/v22/coin_specter.webp'),
  'gold_exec':       (106, 'heavy', 'art_src/v6/gold_exec.webp'),
  'drowned_crawler': (70,  'mob',   'art_src/v6/drowned_crawler.webp'),
  'barnacle_leech':  (74,  'mob',   'art_src/v6/barnacle_leech.webp'),
  'abyss_diver':     (108, 'heavy', 'art_src/v6/abyss_diver.webp'),
  'blood_leech':     (68,  'mob',   'art_src/v6/blood_leech.webp'),
  'flayed_torso':    (68,  'mob',   'art_src/v6/flayed_torso.webp'),
  'meat_choir':      (106, 'heavy', 'art_src/v6/meat_choir.webp'),
  'iron_penitent':   (76,  'mob',   'art_src/v6/iron_penitent.webp'),
  'saw_puppet':      (78,  'mob',   'art_src/v6/saw_puppet.webp'),
  'iron_maiden':     (106, 'heavy', 'art_src/v6/iron_maiden.webp'),
  'void_shade':      (74,  'mob',   'art_src/v6/void_shade.webp'),
  'rift_stalker':    (76,  'mob',   'art_src/v6/rift_stalker.webp'),
  'bell_herald':     (110, 'heavy', 'art_src/v6/bell_herald.webp'),
  'bone_warlock':    (92,  'mob',   'art_src/v22/bone_warlock.webp'),
  'stalker':         (88,  'mob',   'art_src/stalker.webp'),
  'mb_iron_maiden':  (124, 'mb',    'art_src/v22/mb_iron_maiden.webp'),
  'mb_bone_necro':   (124, 'mb',    'art_src/v22/mb_bone_necro.webp'),
  'mb_plague_pus':   (128, 'mb',    'art_src/v22/mb_plague_pus.webp'),
  'mb_rat_chimera':  (118, 'mb',    'art_src/v22/mb_rat_chimera.webp'),
  'mb_blood_zealot': (124, 'mb',    'art_src/v22/mb_blood_zealot.webp'),
  'mb_flayed_cerb':  (122, 'mb',    'art_src/v22/mb_flayed_cerb.webp'),
  'mb_gold_exec':    (128, 'mb',    'art_src/v22/mb_gold_exec.webp'),
  'mb_vault_gargoyle': (124, 'mb',  'art_src/v22/mb_vault_gargoyle.webp'),
  'mb_anchor_diver': (130, 'mb',    'art_src/v22/mb_anchor_diver.webp'),
  'mb_kraken_jailer': (126, 'mb',   'art_src/v22/mb_kraken_jailer.webp'),
  'mb_bone_weaver':  (124, 'mb',    'art_src/v22/mb_bone_weaver.webp'),
  'mb_leech_queen':  (128, 'mb',    'art_src/v22/mb_leech_queen.webp'),
  'mb_iron_torturer': (130, 'mb',   'art_src/v22/mb_iron_torturer.webp'),
  'mb_brazier_golem': (130, 'mb',   'art_src/v22/mb_brazier_golem.webp'),
  'mb_void_exec':    (130, 'mb',    'art_src/v22/mb_void_exec.webp'),
  'mb_eye_herald':   (128, 'mb',    'art_src/v22/mb_eye_herald.webp'),
  'boss_chain':      (188, 'boss',  'art_src/boss_chain.webp'),
  'boss_flesh':      (168, 'boss',  'art_src/boss_flesh.webp'),
  'boss_eye':        (236, 'boss',  'art_src/v5/boss_eye.webp'),
  'boss_void':       (248, 'boss',  'art_src/v5/boss_void.webp'),
  'boss_drowned':    (190, 'boss',  'art_src/v6/boss_drowned.webp'),
  'boss_choir':      (204, 'boss',  'art_src/v6/boss_choir.webp'),
  'boss_seraph':     (232, 'boss',  'art_src/v6/boss_seraph.webp'),
  'boss_unmaker':    (244, 'boss',  'art_src/v6/boss_unmaker.webp'),
}
ORDER = list(KEYS.keys())

# ---------------- 개체 묘사 (영문 · 참조 이미지의 디자인을 그대로 잇는다) ----------------
DESC = {
  'skeleton': "an undead skeleton foot soldier with a cracked bare skull, glowing red eyes in dark sockets, a ragged dark tattered shoulder cloak, battered rusted iron shoulder pauldrons, a rusty notched short sword in one hand and a round wooden iron-rimmed shield on the other arm, bare bony legs and feet",
  'grave_wraith': "a gaunt grave wraith: a skeletal corpse face with hollow dark eyes under a tattered black hood, ragged black burial robes dissolving into ghostly black smoke tendrils at the bottom, long bony arms reaching forward with clawed fingers",
  'coffin_bearer': "a hunched pale undead coffin bearer: a thin corpse-grey ghoul with glowing red eyes and a gaping jaw, straining under a huge battered wooden coffin strapped upright on its back, ragged brown loincloth, long bony limbs",
  'ghoul': "a crouched feral ghoul: emaciated pale grey-green corpse flesh, a bald head with glowing red eyes and a gaping fanged mouth, long clawed hands, hunched forward on bent legs",
  'maggot': "a huge bloated pale-green acid maggot larva: a thick segmented whitish-green worm body with a gaping round toothed maw dripping green acid at the front, short clawed stubs along its body",
  'pus_abomination': "a grotesque plague pus abomination: a mountain of sickly yellow-green infected fat and boils, a bloated lumpy giant with a small snarling head sunk into its shoulders, pustules and dripping sores all over its body, heavy arms",
  'cultist': "a gaunt blood cultist priest: a skeleton-faced figure in tattered crimson-and-bone-white robes with a crown of thorns on his head, holding an open old book in one hand and raising the other hand in a ritual gesture",
  'zealot': "a blood zealot: a figure in dark crimson robes wearing a tall golden crown mitre set with burning lit candles, gaunt pale face, holding a heavy spiked mace in one hand and a spiked iron flail in the other",
  'flesh_hound': "a skinless flayed flesh hound: exposed raw red muscle and sinew, a snarling dog-like skull head with bared fangs, long skeletal clawed limbs and ragged trailing flesh tendrils",
  'flesh_giant': "a hulking muscular flesh giant: a huge bald pale-skinned brute with a brutish scowling face, massive bare chest and shoulders, a ragged leather loincloth, gripping a big heavy wooden club",
  'coin_specter': "a floating hooded coin specter: a specter in tattered dark brown-black robes studded with gold coins, a shadowed hood with glowing eyes, two glowing violet-pink ghost flames swirling around both outstretched hands",
  'gold_exec': "an armored golden executioner: dark gothic black plate armor with a spiked crowned helm, gold trim and chains, holding a huge blood-stained golden great-axe",
  'drowned_crawler': "a bloated drowned corpse crawler: pale blue-grey waterlogged swollen skin, a skull-like face with dark eye sockets, iron chains wrapped around its body, long arms reaching forward as it drags itself on all fours",
  'barnacle_leech': "a pale worm-like abyss leech covered in barnacles and sea parasites: a segmented white-grey sinuous body, a round gaping toothed maw at the front with small tentacle fringes",
  'abyss_diver': "a heavy deep-sea diver in an old brass-and-iron armored diving suit: round helmet with a glowing orange-red porthole, riveted plates, chains and fittings, wielding a huge rusty anchor hook on a chain",
  'blood_leech': "a crimson blood leech: a thick shiny blood-red segmented worm reared up in an S-shape, a huge round toothed lamprey maw gaping at the front, wet glistening rings along its body",
  'flayed_torso': "a skinless flayed torso horror: a human upper body stripped of skin showing raw red muscle, a bald skull-like snarling head, dragging itself forward on two long clawed arms",
  'meat_choir': "a grotesque hanging meat choir: a dense cluster of fused pale screaming faces and many reaching hands strung together on iron chains, a shrieking mass of flesh with open mouths",
  'iron_penitent': "a gaunt iron penitent: a thin emaciated bare-chested figure in a rusted iron hood and iron mask, rough ragged loincloth, holding a long barbed iron whip in one hand",
  'saw_puppet': "a rusty mechanical skeleton puppet: an exposed iron-rod skeleton body, round metal skull with glowing eye sockets, holding a spinning toothed circular buzz-saw blade in its hand",
  'iron_maiden': "a screaming iron maiden wheel: a huge spiked iron torture wheel ring, jagged iron spikes around its rim, a bloodied trapped victim bound inside the wheel frame",
  'void_shade': "a floating void shade wraith: a ragged black smoky hooded cloak with a pale white screaming skull-like mask face and dark hollow eyes, wispy shadow tendrils trailing from the bottom",
  'rift_stalker': "a skinless faceless rift stalker: a pale purple-grey flayed hunched humanoid beast with no face, elongated limbs, crawling low on all fours with claws dug into the ground",
  'bell_herald': "an abyssal bell herald: a tall hooded figure draped in dark tattered robes holding a heavy old bronze bell aloft, many pale skeletal hands reaching out from its robes, shadowed hood",
  'bone_warlock': "a hooded skeleton black sorcerer: a dark tattered black hooded robe with an exposed ribcage, a gas-mask-like skull face with glowing red eyes, holding a skull-topped bone staff",
  'stalker': "a floating shadow stalker: a small dark hooded wraith with glowing violet eyes, wispy black smoke tendrils trailing like a tail, ragged cloak",
  'mb_iron_maiden': "a towering iron-maiden coffin warden: heavy riveted dark-brown iron armor, a tall iron maiden spiked mask helm with a narrow vertical slit, iron chains and a spiked iron ball flail in its hand",
  'mb_bone_necro': "a hooded bone-bell necromancer: a skeleton necromancer in ragged dark robes with a sickly green ghostly glow, holding a tall crooked staff hung with small bells and a lantern",
  'mb_plague_pus': "a gigantic bloated plague pus colossus: yellow-green rotting fat flesh, a huge swollen belly, a small snarling head, boils and pustules, holding a burning iron censer on a chain",
  'mb_rat_chimera': "a monstrous sewer rat chimera: several snarling rat heads fused together on a huge thick-furred mutated rat body, a long bald whip tail, clawed paws, bony spikes along its back",
  'mb_blood_zealot': "a blood altar high-zealot: a tall priest in crimson and gold robes with a tall spiked golden crown mitre, gaunt face, holding a blooded ritual knife and an ornate gold censer",
  'mb_flayed_cerb': "a skinless three-headed flayed cerberus hound: exposed raw red muscle, three snarling skull-like hound heads on long necks, a spiked iron collar, four clawed legs and a tail",
  'mb_gold_exec': "a towering golden spike executioner: blackened plate armor with gold trim and a spiked golden crown helm, glowing eyes, holding a huge golden executioner greatsword",
  'mb_vault_gargoyle': "a crouching stone vault gargoyle: a horned demonic stone gargoyle with big bat wings, crouched on a cracked stone treasure pedestal surrounded by scattered gold coins and a chest",
  'mb_anchor_diver': "a massive abyssal anchor diver: a deep-sea diver in heavy brass-iron diving armor with a round glowing orange helmet, gripping a huge rusty anchor on a chain",
  'mb_kraken_jailer': "a drowned kraken jailer: a tall hooded robed figure with octopus tentacles for a face and tentacles coiling around its arms, holding a lantern in one hand and chains in the other",
  'mb_bone_weaver': "a skeletal bone weaver: a human skeleton fused into the body of a giant spider made of ribcages and bone, many long bone spider legs, a grinning skull",
  'mb_leech_queen': "a massive crimson leech matriarch: a giant segmented blood-red worm body reared up, a huge round ring of sharp teeth for a maw, dark spines and horns along its back",
  'mb_iron_torturer': "a hulking iron torturer: a huge muscular bare-chested figure in a rusted iron cage-mask helm, leather straps and iron chains, carrying a heavy spiked iron torture wheel-flail",
  'mb_brazier_golem': "a hulking blazing brazier golem: a heavy iron furnace automaton with a flaming brazier of fire for a head, a glowing molten furnace grille in its chest, heavy iron fists with flames in the palms",
  'mb_void_exec': "a void rift executioner: a tall dark hooded knight in black spiked armor with a glowing purple void rift burning in its chest, holding a long dark greatsword",
  'mb_eye_herald': "an eldritch eye herald: a robed dark gold-green cultist with a radiant golden sun-crown halo behind its head and a giant single eyeball in place of a face, holding a tall staff",
  'boss_chain': "the Chain Executioner: a massive armored executioner in black plate armor, a horned iron helm with a snarling fanged skull visor, a tattered crimson cape, wielding an enormous blood-stained cleaver-greatsword",
  'boss_flesh': "the Plague Flesh Lord: a colossal bloated mound of sickly green-yellow decaying flesh dotted with many eyes and gaping mouths, lumpy pustules and thick stumpy limbs",
  'boss_eye': "the Abyssal Eye Colossus: a huge round heap of abyssal purple flesh dominated by one giant glowing red eye in the center, many smaller eyes and purple tentacles around it, a fanged maw beneath",
  'boss_void': "the Void King of Coins: a tall gaunt skeletal king in dark tattered royal robes and a golden crown, holding up a glowing golden coin-sun orb in one raised hand, dark mist at his feet",
  'boss_drowned': "the Drowned Chain Wraith: a tall gaunt drowned skeletal figure draped in seaweed and heavy hanging iron chains, a crowned skull head, hollow glowing eyes",
  'boss_choir': "the Shrieking Flesh Amalgam: a towering pyramid of fused raw red screaming flesh and faces, a huge gaping screaming head at the top, many reaching hands",
  'boss_seraph': "the Biomechanical Torture Seraph: a floating winged skeletal angel with many blood-stained metal blade feathers for wings, exposed glowing ribs, a golden halo, hanging chains",
  'boss_unmaker': "the Hollow Unmaker: a towering hulking void entity in a tattered black robe, a dark hood over an exposed ribcage of glowing red ribs, black shadow tentacle tendrils reaching out",
}

# ---------------- 걷기 모션 종류 (전부 '낮고 묵직하게 · 통통 튀지 않게') ----------------
WALK = {
 'biped': "The 8 frames show a slow, heavy looping 8-frame walk cycle toward the right: frame 1 the front foot is planted flat with the full weight sinking onto it; frame 2 the heavy mass rolls forward over that leg, head and shoulders dipping low; frame 3 the back leg drags forward in a low deliberate step; frame 4 the weight settles mid-stride, shoulders level and steady; frame 5 the opposite foot lands and plants heavily forward; frame 6 the body's mass rolls forward again, cloth, armor and gear lagging behind; frame 7 the trailing leg drags up to meet the front; frame 8 back toward the starting stance. The body stays LOW and grounded, the head and shoulders barely bob, heavy stomping footfalls with a slow menacing rhythm — no bouncing, no skipping, no hopping, no light trotting, no dancing.",
 'stalk': "The 8 frames show a low, creeping 8-frame predatory stalk toward the right: crouched low on bent legs, long clawed arms hanging forward, shoulders rolling with each long deliberate step, head locked forward and low, the weight sinking heavily into each footfall, the body kept low and grounded with a slow menacing drag to every step — no bouncing, no hopping, no skipping, no dancing.",
 'quad': "The 8 frames show a low, heavy 8-frame prowling walk cycle toward the right: frame 1 the front paw plants firmly, shoulders hunched low; frame 2 the body's weight rolls forward over the front leg; frame 3 the opposite forelimb reaches out and takes a heavy grip of the ground; frame 4 the weight settles low in the shoulders; frame 5 a hind leg drives forward and plants heavily; frame 6 shoulders and head thrust forward low with the stride; frame 7 the trailing limb drags up; frame 8 back toward the starting pose. The creature stays crouched low to the ground, spine hunched, head lowered, each step heavy and sure — no bouncing, no prancing, no hopping, no dancing.",
 'serp': "The 8 frames show a heavy 8-frame slithering crawl cycle toward the right: the coils bunch and tighten behind, then the thick body surges forward along the ground, the weight dragging and sliding forward in slow low waves, the front of the body lifting only slightly as it pushes ahead — smooth, heavy, grounded, no bouncing, no hopping, no dancing.",
 'crawl': "The 8 frames show a heavy 8-frame crawling drag cycle toward the right: it hauls its upper body forward on its long arms, claws digging into the ground and pulling the rest of its body along behind in a slow dragging surge, the torso sinking low between reaching pulls, head thrust forward low — grounded and weighty, no bouncing, no hopping, no dancing.",
 'float': "The 8 frames show a slow 8-frame gliding hover cycle toward the right: the creature drifts forward smoothly with a heavy, ominous sway, its tattered robes and smoke trailing behind, the body sinking and rising only a little like a slow heavy weight suspended in air — calm, oppressive, no bouncing, no dancing, no hopping.",
 'wheel': "The 8 frames show an 8-frame heavy rolling cycle toward the right: the great spiked iron torture wheel turns slowly and heavily, the whole frame lurching forward a little with each turn, spikes and chains rattling, the bound victim shifting with the rotation — ponderous rolling weight, no bouncing, no dancing.",
 'blob': "The 8 frames show a heavy 8-frame laboring shambling cycle toward the right: the whole bloated mass leans and heaves forward, dragging its bulk step by step with a slow rolling weight shift from one side to the other, its flesh, mouths and tendrils wobbling heavily and lagging behind the movement, rising only a little — slow, weighty, grounded, no bouncing, no hopping, no dancing.",
 'winged': "The 8 frames show an 8-frame heavy hovering wing-beat cycle toward the right: the creature hangs in the air and drifts forward while its wings beat slowly and powerfully down and up, the body bobbing only slightly with each beat, feathers and cloth trailing — heavy, weighty, ominous, no light fluttering, no bouncing, no dancing.",
 'spider': "The 8 frames show a heavy 8-frame scuttling walk cycle toward the right: the long bone legs lift and plant one after another with slow, deliberate precision, the body hanging low between the legs and shifting its weight smoothly forward, each leg planting firmly — heavy, creepy crawling, no bouncing, no hopping, no dancing.",
}

# ---------------- 공격 모션 종류 (선딜 → 묵직한 타격 → 회수) ----------------
ATK = {
 'slam': "The 8 frames show a HEAVY OVERHEAD SLAM attack with {obj}: frame 1 ready stance; frame 2 the arms begin lifting {obj} as the torso coils back; frame 3 {obj} is raised high overhead, back arched, full powerful wind-up; frame 4 hanging peak at the very top, muscles tense, all the weight coiled; frame 5 explosive downward strike, the body lunging forward mid-swing; frame 6 crushing impact, {obj} smashed down in front of it, deep crouched follow-through; frame 7 holding the low follow-through, weight heavy on the front foot; frame 8 recovering up toward the ready stance. A huge committed overhead arc with overwhelming force and weight.",
 'cleave': "The 8 frames show a HEAVY WIDE CLEAVING SWING with {obj}: frame 1 ready stance; frame 2 {obj} drawn far back over the shoulder, torso twisting away; frame 3 full wind-up, {obj} pulled back high, weight loaded on the back leg; frame 4 hanging peak, coiled tight; frame 5 {obj} crashes forward in a huge wide sweeping arc, the body lunging into it; frame 6 full follow-through, {obj} swung through low across the front, body twisted; frame 7 holding the low follow-through; frame 8 recovering to the stance. A broad, devastating, weighty arc.",
 'claw': "The 8 frames show a HEAVY LUNGING CLAW STRIKE: frame 1 crouched ready stance; frame 2 the body coils down and back, claws drawn in; frame 3 deep crouch wind-up, muscles loaded; frame 4 peak of the coil; frame 5 explosive lunge forward with both clawed arms sweeping down and across; frame 6 full follow-through, body stretched far forward; frame 7 low crouched follow-through; frame 8 pulling back up to the ready stance. Vicious, heavy, committed.",
 'bite': "The 8 frames show a HEAVY LUNGING BITE: frame 1 ready pose; frame 2 the head and body pull back and rear up; frame 3 full wind-up, jaws opened wide, body coiled; frame 4 peak of the coil; frame 5 explosive lunge forward, jaws snapping shut; frame 6 full follow-through, body stretched forward; frame 7 low hold; frame 8 pulling back to the ready pose.",
 'cast': "The 8 frames show a HEAVY DARK SPELL-CAST with {obj}: frame 1 ready stance; frame 2 the arms draw in and gather power, body coiling back; frame 3 {obj} raised high overhead, back arched, full wind-up with surging dark energy; frame 4 hanging peak at the top, energy at maximum; frame 5 {obj} thrust forward and down in a big forceful release; frame 6 full follow-through, body leaning forward after the release; frame 7 holding the extended follow-through; frame 8 recovering to the stance. Grand, heavy, overwhelming.",
 'stomp': "The 8 frames show a HEAVY GROUND SLAM with the whole body: frame 1 ready; frame 2 rising up tall and drawing back, arms or bulk lifted high; frame 3 full wind-up at the peak; frame 4 hanging peak; frame 5 crashing down, slamming the full body weight into the ground; frame 6 impact, compressed low on the ground, everything splayed out from the shock; frame 7 holding the crushed low pose; frame 8 rising back to the stance.",
 'wheel': "The 8 frames show a HEAVY ROLLING RAM: frame 1 ready, the spiked wheel set; frame 2 the wheel leans back and coils; frame 3 full wind-up, pulled back; frame 4 peak; frame 5 the wheel lunges forward, rolling and crashing ahead with the full weight; frame 6 follow-through, wheel spun forward low; frame 7 holding; frame 8 recovering back to the ready pose.",
 'scream': "The 8 frames show a MASSIVE SHRIEKING SCREAM BLAST: frame 1 ready; frame 2 drawing breath and pulling inward, compressing; frame 3 the head thrown back in a deep wind-up; frame 4 peaked back; frame 5 the head snaps forward with a huge roaring scream, mouths wide open, a ringing shockwave; frame 6 full follow-through of the scream; frame 7 holding the scream; frame 8 returning to rest.",
 'wing': "The 8 frames show a HEAVY WING BLADE SWEEP: frame 1 ready with wings folded; frame 2 the wings draw back and up; frame 3 both wings raised high in full wind-up; frame 4 hanging peak; frame 5 the wings sweep forward and down in a huge slashing arc; frame 6 full follow-through, wings swung low across the front; frame 7 holding the low pose; frame 8 folding the wings back to rest.",
}

# ---------------- 개체별 걷기 종류 / 공격 종류 + 공격 소품 ----------------
SPEC = {
 'skeleton':        ('biped', 'slam', 'its rusty short sword'),
 'grave_wraith':    ('float', 'claw', None),
 'coffin_bearer':   ('biped', 'slam', 'the huge wooden coffin on its back'),
 'ghoul':           ('stalk', 'claw', None),
 'maggot':          ('serp', 'bite', None),
 'pus_abomination': ('blob', 'stomp', None),
 'cultist':         ('biped', 'cast', 'the open book and both hands'),
 'zealot':          ('biped', 'slam', 'its spiked flail'),
 'flesh_hound':     ('quad', 'claw', None),
 'flesh_giant':     ('biped', 'slam', 'its heavy wooden club'),
 'coin_specter':    ('float', 'cast', 'both burning violet-flame hands'),
 'gold_exec':       ('biped', 'cleave', 'its huge golden great-axe'),
 'drowned_crawler': ('crawl', 'claw', None),
 'barnacle_leech':  ('serp', 'bite', None),
 'abyss_diver':     ('biped', 'slam', 'the huge anchor on its chain'),
 'blood_leech':     ('serp', 'bite', None),
 'flayed_torso':    ('crawl', 'claw', None),
 'meat_choir':      ('float', 'scream', None),
 'iron_penitent':   ('biped', 'slam', 'the long barbed iron whip'),
 'saw_puppet':      ('stalk', 'cleave', 'the spinning buzz-saw blade'),
 'iron_maiden':     ('wheel', 'wheel', None),
 'void_shade':      ('float', 'claw', None),
 'rift_stalker':    ('crawl', 'claw', None),
 'bell_herald':     ('float', 'cast', 'the heavy bronze bell'),
 'bone_warlock':    ('biped', 'cast', 'its skull-topped bone staff'),
 'stalker':         ('float', 'claw', None),
 'mb_iron_maiden':  ('biped', 'slam', 'the spiked iron ball flail'),
 'mb_bone_necro':   ('biped', 'cast', 'the crooked bell-hung staff'),
 'mb_plague_pus':   ('blob', 'stomp', None),
 'mb_rat_chimera':  ('quad', 'claw', None),
 'mb_blood_zealot': ('biped', 'cast', 'the golden censer and ritual knife'),
 'mb_flayed_cerb':  ('quad', 'bite', None),
 'mb_gold_exec':    ('biped', 'cleave', 'its huge golden executioner greatsword'),
 'mb_vault_gargoyle': ('winged', 'wing', None),
 'mb_anchor_diver': ('biped', 'slam', 'the huge rusty anchor on its chain'),
 'mb_kraken_jailer': ('float', 'claw', None),
 'mb_bone_weaver':  ('spider', 'claw', None),
 'mb_leech_queen':  ('serp', 'bite', None),
 'mb_iron_torturer': ('biped', 'slam', 'the heavy spiked iron torture wheel'),
 'mb_brazier_golem': ('biped', 'stomp', None),
 'mb_void_exec':    ('biped', 'cleave', 'its long dark greatsword'),
 'mb_eye_herald':   ('biped', 'cast', 'its tall staff'),
 'boss_chain':      ('biped', 'cleave', 'its enormous blood-stained cleaver-greatsword'),
 'boss_flesh':      ('blob', 'stomp', None),
 'boss_eye':        ('blob', 'cast', 'its mass of purple tentacles'),
 'boss_void':       ('biped', 'cast', 'the glowing golden coin-sun orb'),
 'boss_drowned':    ('float', 'slam', 'its heavy hanging iron chains'),
 'boss_choir':      ('blob', 'scream', None),
 'boss_seraph':     ('winged', 'wing', None),
 'boss_unmaker':    ('float', 'stomp', None),
}

# ---------------- 프롬프트 템플릿 (v2.5.9 hero 시트와 같은 문법 · 크로마키 녹색) ----------------
PREFIX = ("Sprite animation sheet, 4 columns x 2 rows grid = 8 separate frames of the SAME creature from the reference image: {desc}. "
          "Keep the exact creature design, proportions, colors, silhouette and chunky bold black ink outline + 2D cel shading of the reference image. "
          "Replace the background with flat pure chroma-key green #00FF00 everywhere, edge to edge, no ground, no floor, no cast shadow, no text, no labels, no borders, no grid lines. ")
SUFFIX = (" Reading order left to right: top row frames 1-4, bottom row frames 5-8. Every frame shows the full creature, same scale, centered in its own cell, evenly spaced, "
          "same three-quarter view facing slightly to the right, same lighting. Leave clear empty green space between neighboring frames; creatures must never touch or overlap each other.")


def base_path(key):
    return os.path.join(EDIT, 'base_%s.png' % key)


def build_base(key):
    """기존 단일 정지 스프라이트를 1280×720 순수 크로마키 녹색 캔버스 중앙에 합성한 --edit 베이스."""
    out = base_path(key)
    if os.path.exists(out):
        return out
    src = os.path.join(BASE, KEYS[key][2])
    im = Image.open(src).convert('RGBA')
    w, h = im.size
    TARGET_H = 600.0
    sc = TARGET_H / float(h)
    if w * sc > 1150:
        sc = 1150.0 / float(w)
    nw, nh = max(1, int(round(w * sc))), max(1, int(round(h * sc)))
    big = im.resize((nw, nh), Image.LANCZOS)
    CW, CH = 1280, 720
    canvas = Image.new('RGBA', (CW, CH), (0, 255, 0, 255))
    ox = (CW - nw) // 2
    oy = int(CH * 0.94 - nh)
    canvas.alpha_composite(big, (ox, max(0, oy)))
    canvas.convert('RGB').save(out)
    return out


def prompt_for(kind, key):
    desc = DESC[key]
    wk, ak, obj = SPEC[key]
    if kind == 'walk':
        body = WALK[wk]
    else:
        body = ATK[ak].format(obj=obj or 'the arms')
    return PREFIX.format(desc=desc) + body + SUFFIX


def out_path(kind, key):
    return os.path.join(OUT, '%s8_%s.png' % (kind, key))


def jobs(sel=None, missing_only=False):
    out = []
    for k in ORDER:
        for kind in ('walk', 'atk'):
            jid = '%s:%s' % (kind, k)
            if sel and not (k in sel or jid in sel):
                continue
            if missing_only and os.path.exists(out_path(kind, k)):
                continue
            out.append((jid, kind, k))
    return out


def run(job, force=False):
    jid, kind, key = job
    dst = out_path(kind, key)
    if os.path.exists(dst) and not force:
        return jid + ' skip'
    base = build_base(key)
    pr = prompt_for(kind, key)
    cmd = ['images', pr, '--edit', os.path.relpath(base, WS), '--out', os.path.relpath(dst, WS)]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=WS, timeout=290)
    if not os.path.exists(dst):
        return jid + ' FAIL ' + (r.stdout[-200:] + ' ' + r.stderr[-200:]).strip().replace('\n', ' ')
    try:
        Image.open(dst).verify()
    except Exception as e:
        os.remove(dst); return jid + ' BADPNG %r' % (e,)
    return '%s ok %dKB' % (jid, os.path.getsize(dst) // 1024)


def main():
    args = sys.argv[1:]
    workers = 3
    force = '--force' in args
    missing_only = '--missing' in args
    if '--list' in args:
        for k in ORDER:
            wk, ak, obj = SPEC[k]
            print('%-20s %-6s %-4d walk=%-7s atk=%-7s %s' % (k, KEYS[k][1], KEYS[k][0], wk, ak, obj or ''))
        print(len(ORDER), 'keys,', len(ORDER) * 2, 'sheets')
        return
    for a in args:
        if a.startswith('--workers='):
            workers = int(a.split('=')[1])
    sel = [a for a in args if not a.startswith('--')]
    js = jobs(sel or None, missing_only)
    print('jobs:', len(js), 'workers:', workers, flush=True)
    t0 = time.time()
    if workers <= 1:
        for j in js:
            print(run(j, force), flush=True)
    else:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            for res in ex.map(lambda j: run(j, force), js):
                print(res, flush=True)
    print('done', len(js), 'in %.1fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
