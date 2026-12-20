/* ============================================================
   돌이킬 수 없는 길 (NO RETURN) — ornaments.js
   Inline SVG art for gothic iron UI frames, crests and rules.
   Installed as CSS custom properties at boot.
   ============================================================ */
'use strict';
const OM = {
  /* 9-slice ornate riveted iron frame (slice 32 of 96) */
  frame: `<svg xmlns='http://www.w3.org/2000/svg' width='96' height='96' viewBox='0 0 96 96'>
<defs>
<linearGradient id='bg' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#957d68'/><stop offset='.16' stop-color='#524145'/><stop offset='.55' stop-color='#2b2124'/><stop offset='1' stop-color='#110b0e'/></linearGradient>
<linearGradient id='cp' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#907864'/><stop offset='.5' stop-color='#43353a'/><stop offset='1' stop-color='#1c1418'/></linearGradient>
</defs>
<path d='M7 0 H89 L96 7 V89 L89 96 H7 L0 89 V7 Z' fill='#050305'/>
<path fill-rule='evenodd' d='M9 4 H87 L92 9 V87 L87 92 H9 L4 87 V9 Z M13 13 V83 H83 V13 Z' fill='url(#bg)'/>
<path d='M12.5 12.5 H83.5 V83.5 H12.5 Z' fill='none' stroke='#050305' stroke-width='2.6'/>
<path d='M15 15 H80' stroke='#e6cc9e' stroke-opacity='.5' stroke-width='1.3' fill='none'/>
<path d='M15 15 V80' stroke='#e6cc9e' stroke-opacity='.32' stroke-width='1.3' fill='none'/>
<path d='M81 81 H16' stroke='#000' stroke-opacity='.55' stroke-width='1.6' fill='none'/>
<path d='M81 81 V16' stroke='#000' stroke-opacity='.55' stroke-width='1.6' fill='none'/>
<g fill='url(#cp)' stroke='#050305' stroke-width='2.4' stroke-linejoin='round'>
<path d='M0 0 H29 L22 7 H11 L7 11 V22 L0 29 Z'/>
<path d='M96 0 H67 L74 7 H85 L89 11 V22 L96 29 Z'/>
<path d='M0 96 H29 L22 89 H11 L7 85 V74 L0 67 Z'/>
<path d='M96 96 H67 L74 89 H85 L89 85 V74 L96 67 Z'/>
</g>
<g fill='#f0d9aa' opacity='.65'>
<path d='M1.5 1.5 L9.5 3.2 L3.2 9.5 Z'/>
<path d='M94.5 1.5 L86.5 3.2 L92.8 9.5 Z'/>
<path d='M1.5 94.5 L9.5 92.8 L3.2 86.5 Z'/>
<path d='M94.5 94.5 L86.5 92.8 L92.8 86.5 Z'/>
</g>
<g stroke='#050305' stroke-width='1.7'>
<circle cx='10.5' cy='10.5' r='3.4' fill='#b79c7a'/><circle cx='85.5' cy='10.5' r='3.4' fill='#b79c7a'/>
<circle cx='10.5' cy='85.5' r='3.4' fill='#b79c7a'/><circle cx='85.5' cy='85.5' r='3.4' fill='#b79c7a'/>
</g>
<g fill='#fff2d4' opacity='.8'>
<circle cx='9.4' cy='9.4' r='1'/><circle cx='84.4' cy='9.4' r='1'/>
<circle cx='9.4' cy='84.4' r='1'/><circle cx='84.4' cy='84.4' r='1'/>
</g>
</svg>`,

  /* 9-slice light frame for buttons / tiles / sockets (slice 14 of 48) */
  frameSm: `<svg xmlns='http://www.w3.org/2000/svg' width='48' height='48' viewBox='0 0 48 48'>
<defs><linearGradient id='g' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#8a7460'/><stop offset='.35' stop-color='#46383c'/><stop offset='1' stop-color='#140e11'/></linearGradient></defs>
<path d='M4 0 H44 L48 4 V44 L44 48 H4 L0 44 V4 Z' fill='#050305'/>
<path fill-rule='evenodd' d='M4 2 H44 L46 4 V44 L44 46 H4 L2 44 V4 Z M7 7 V41 H41 V7 Z' fill='url(#g)'/>
<path d='M7 7 H41 V41 H7 Z' fill='none' stroke='#050305' stroke-width='1.7'/>
<path d='M8.5 8.5 H38' stroke='#f0d9aa' stroke-opacity='.48' stroke-width='1' fill='none'/>
<path d='M39.5 39.5 H10' stroke='#000' stroke-opacity='.55' stroke-width='1.1' fill='none'/>
<g stroke='#050305' stroke-width='1.2'>
<circle cx='5.4' cy='5.4' r='1.9' fill='#c2a884'/><circle cx='42.6' cy='5.4' r='1.9' fill='#c2a884'/>
<circle cx='5.4' cy='42.6' r='1.9' fill='#c2a884'/><circle cx='42.6' cy='42.6' r='1.9' fill='#c2a884'/>
</g>
</svg>`,

  /* horned skull crest */
  crest: `<svg xmlns='http://www.w3.org/2000/svg' width='64' height='64' viewBox='0 0 64 64'>
<path d='M18 24 C6 23 3 13 8 5 C11 13 16 17 25 18 Z' fill='#b79c7a' stroke='#050305' stroke-width='2.6' stroke-linejoin='round'/>
<path d='M46 24 C58 23 61 13 56 5 C53 13 48 17 39 18 Z' fill='#b79c7a' stroke='#050305' stroke-width='2.6' stroke-linejoin='round'/>
<path d='M32 10 L37 18 H27 Z' fill='#d9b872' stroke='#050305' stroke-width='2'/>
<path d='M20 27 C20 14 44 14 44 27 C44 34 40 36 38 39 L38 48 H26 L26 39 C24 36 20 34 20 27 Z' fill='#e6d8c0' stroke='#050305' stroke-width='2.8' stroke-linejoin='round'/>
<path d='M33 16 C40 17 43 21 43 27 C43 33 40 35 38 38 L38 47 H33 Z' fill='#b9a88c' opacity='.75'/>
<ellipse cx='26.6' cy='28' rx='4.2' ry='4.8' fill='#140c10'/><ellipse cx='37.4' cy='28' rx='4.2' ry='4.8' fill='#140c10'/>
<circle cx='26.8' cy='28.4' r='1.8' fill='#ff4a3a'/><circle cx='37.2' cy='28.4' r='1.8' fill='#ff4a3a'/>
<path d='M32 33 L29.4 38 H34.6 Z' fill='#140c10'/>
<path d='M26 42 V48 M29 42 V48 M32 42 V48 M35 42 V48 M38 42 V48' stroke='#140c10' stroke-width='1.6'/>
</svg>`,

  /* gothic divider rule */
  rule: `<svg xmlns='http://www.w3.org/2000/svg' width='320' height='16' viewBox='0 0 320 16'>
<path d='M4 8 H136 M184 8 H316' stroke='#7a6450' stroke-width='1.6'/>
<path d='M4 9.5 H136 M184 9.5 H316' stroke='#000' stroke-opacity='.6' stroke-width='1'/>
<path d='M160 1 L169 8 L160 15 L151 8 Z' fill='#c2282f' stroke='#050305' stroke-width='2'/>
<path d='M160 4 L164 8 L160 12 L156 8 Z' fill='#ff6a5c'/>
<path d='M144 8 L151 4 V12 Z M176 8 L169 4 V12 Z' fill='#8a7260' stroke='#050305' stroke-width='1.4'/>
</svg>`,

  /* spiked gothic heading plate (stretchable horizontal, 9-slice: slice 42) */
  plate: `<svg xmlns='http://www.w3.org/2000/svg' width='240' height='44' viewBox='0 0 240 44'>
<defs><linearGradient id='p' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#4a3a3e'/><stop offset='.45' stop-color='#2a2023'/><stop offset='1' stop-color='#120c0f'/></linearGradient></defs>
<path d='M0 22 L12 6 H20 V2 H220 V6 H228 L240 22 L228 38 H220 V42 H20 V38 H12 Z' fill='#050305'/>
<path d='M6 22 L15 9 H24 V5 H216 V9 H225 L234 22 L225 35 H216 V39 H24 V35 H15 Z' fill='url(#p)' stroke='#8a7260' stroke-width='1.6'/>
<path d='M24 5.5 H216' stroke='#e6cc9e' stroke-opacity='.45' stroke-width='1.2'/>
<circle cx='17' cy='22' r='2.4' fill='#c2a884' stroke='#050305' stroke-width='1.2'/>
<circle cx='223' cy='22' r='2.4' fill='#c2a884' stroke='#050305' stroke-width='1.2'/>
</svg>`,

  /* spiked collar heading plate (stretchable, slice 34) */
  plateSm: `<svg xmlns='http://www.w3.org/2000/svg' width='180' height='36' viewBox='0 0 180 36'>
<defs><linearGradient id='p' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#524145'/><stop offset='.5' stop-color='#2c2225'/><stop offset='1' stop-color='#140e11'/></linearGradient></defs>
<path d='M0 18 L10 4 H170 L180 18 L170 32 H10 Z' fill='#050305'/>
<path d='M5 18 L12 7 H168 L175 18 L168 29 H12 Z' fill='url(#p)' stroke='#8a7260' stroke-width='1.6'/>
<path d='M13 7.5 H167' stroke='#e6cc9e' stroke-opacity='.45' stroke-width='1.1'/>
<circle cx='12' cy='18' r='2' fill='#c2a884' stroke='#050305' stroke-width='1'/>
<circle cx='168' cy='18' r='2' fill='#c2a884' stroke='#050305' stroke-width='1'/>
</svg>`,

  /* parchment edge mask for minimap (irregular deckled sheet) */
  parch: `<svg xmlns='http://www.w3.org/2000/svg' width='210' height='140' viewBox='0 0 210 140' preserveAspectRatio='none'>
<defs>
<linearGradient id='pp' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#e2cfa4'/><stop offset='.45' stop-color='#cdb98f'/><stop offset='1' stop-color='#9c8256'/></linearGradient>
</defs>
<path d='M8 4 L24 2 L44 5 L70 1 L98 4 L124 1 L150 5 L176 2 L200 5 L206 16 L203 34 L207 58 L204 82 L207 104 L203 122 L197 135 L176 137 L152 134 L126 138 L98 135 L72 138 L46 134 L24 137 L7 133 L3 118 L6 96 L2 72 L5 50 L1 28 Z' fill='url(#pp)' stroke='#3a2614' stroke-width='2.4'/>
<path d='M8 4 L24 2 L44 5 L70 1 L98 4 L124 1 L150 5 L176 2 L200 5 L206 16 L203 34 L207 58 L204 82 L207 104 L203 122 L197 135 L176 137 L152 134 L126 138 L98 135 L72 138 L46 134 L24 137 L7 133 L3 118 L6 96 L2 72 L5 50 L1 28 Z' fill='none' stroke='#f4e6c0' stroke-opacity='.35' stroke-width='1.2' transform='translate(1.5,1.5)'/>
</svg>`,

  /* blood splatter overlay tile */
  blood: `<svg xmlns='http://www.w3.org/2000/svg' width='220' height='160' viewBox='0 0 220 160'>
<g fill='#6a0c16' opacity='.55'>
<path d='M30 26 C42 18 62 22 66 32 C70 42 52 48 40 44 C28 40 20 34 30 26 Z'/>
<circle cx='76' cy='20' r='4'/><circle cx='88' cy='34' r='2.6'/><circle cx='20' cy='48' r='3.2'/>
<path d='M150 118 C166 108 190 112 194 124 C198 138 172 146 156 138 C142 132 138 126 150 118 Z'/>
<circle cx='128' cy='142' r='3.6'/><circle cx='204' cy='104' r='3'/><circle cx='114' cy='120' r='2.2'/>
<path d='M16 132 C22 128 34 130 36 136 C38 142 26 146 20 144 C14 142 10 136 16 132 Z'/>
</g>
</svg>`
};
function installOrnaments() {
  const rs = document.documentElement.style;
  for (const k in OM) {
    rs.setProperty('--om-' + k.toLowerCase(), 'url("data:image/svg+xml,' + encodeURIComponent(OM[k].replace(/\s+/g, ' ')) + '")');
  }
}
