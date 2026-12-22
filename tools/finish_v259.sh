#!/bin/sh
# v2.5.9 남은 아트 파이프라인 — 이미지 크레딧 복구 후 이어서 실행할 것 (작업 재개용).
# 사용:  cd work/no-return && sh tools/finish_v259.sh [단계...]   (인자 없으면 아트 1~5단계만)
#   step1 w_ 5종 생성 + finalize (art_src/v231/w_*.webp)
#   step2 hw 5종 생성 (w_ 가 있어야 --edit 기준으로 쓴다)
#   step3 walk/own/변형 atk12 26장 생성
#   step4 finalize + gen_atk12_v259.py all (sheet24_<cls>.webp 5 · atk12_<cls>_<fam>.webp 16 · art_src/v232/hw_<wt>.webp 5)
#   step5 실측 도구: sel_helper → measure_hand_anchor → measure_hw → (tools/v259_weapon_sprite.json 사람 확정) → apply_v259_meta
#   step6 pack_assets + build + QA 21파트 + shot_v259
set -e
cd "$(dirname "$0")/.."
STEPS="${*:-1 2 3 4 5}"

for st in $STEPS; do
  case "$st" in
    1)
      python3 tools/gen_v259_art.py --workers=3 w:ruin_maul w:wind_claws w:blood_tower_shield w:avarice_scales w:halo_wheel
      python3 tools/gen_v259_art.py --finalize
      ;;
    2)
      python3 tools/gen_v259_art.py --workers=3 ruin_maul:hw wind_claws:hw blood_tower_shield:hw avarice_scales:hw halo_wheel:hw
      ;;
    3)
      python3 tools/gen_v259_art.py --workers=3 \
        ruin_avatar:walk ruin_avatar:own ruin_avatar:thrust ruin_avatar:gun ruin_avatar:cast \
        gale_avatar:walk gale_avatar:own gale_avatar:heavy gale_avatar:thrust gale_avatar:gun gale_avatar:cast \
        immortal_avatar:walk immortal_avatar:own immortal_avatar:thrust immortal_avatar:gun immortal_avatar:cast \
        desire_avatar:walk desire_avatar:own desire_avatar:thrust desire_avatar:gun desire_avatar:cast \
        mind_avatar:walk mind_avatar:own mind_avatar:heavy mind_avatar:thrust mind_avatar:gun
      ;;
    4)
      python3 tools/gen_v259_art.py --finalize
      python3 tools/gen_atk12_v259.py all
      ;;
    5)
      python3 tools/sel_helper_v259.py
      python3 tools/measure_hand_anchor_v259.py
      python3 tools/measure_hw_v259.py
      echo "-> tools/v259_weapon_sprite.json (w_ 실측 w/h/grip/len) 을 확인·작성한 뒤: python3 tools/apply_v259_meta.py"
      [ -f tools/v259_weapon_sprite.json ] && python3 tools/apply_v259_meta.py
      ;;
    6)
      python3 tools/pack_assets.py && python3 build.py
      for part in p1 p2 p3 pv pw px py pz paa pab pac pad pae paf pag pah pai paj pak pal pam; do
        echo "==== $part ===="; python3 tools/qa_split.py "$part" | grep -E "FAIL|SUMMARY" || true
      done
      python3 tools/shot_v259.py
      ;;
    *) echo "unknown step $st"; exit 2;;
  esac
done
