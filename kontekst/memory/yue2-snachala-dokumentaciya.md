---
name: yue2-snachala-dokumentaciya
description: "YuE2 по точной партитуре Pie Jesu «теряет мелодию, звучит отстойно»; Laimis: «ты не гуглил, как правильно генерить в YuE2» — до следующей генерации изучить документацию yue2.cpp"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 26322ae2-f321-40ee-9e23-893ca58be58d
  modified: 2026-11-26T05:57:36.276Z
---

26.11.2026: все дубли YuE2 по точной партитуре Pie Jesu (pie_jesu_tochno, pie_jesu_tochno2) Laimis забраковал: «теряет мелодию и звучит отстойно… похоже ты не гуглил и не интересовался даже, как правильно генерить музыку используя YuE2». Мой замер (82–94 % нот) этого не поймал — прибор по высоте не слышит «отстойно» и потерю мелодической линии на слух.

**Why:** я гонял YuE2 десятки раз, не прочитав его документацию (README, SPEC_*, docs/SCORE_RECIPES.md, COOKBOOK_STYLE_CHANGE.md в github.com/engival/yue2.cpp): параметры cfg/steps/guidance/semantic_keep, рекомендованные запросы, ограничения. ACE с теми же нотами спела «почти как оригинал».

**How to apply:** перед следующей генерацией YuE2 — прочитать документацию и рабочие примеры (docs/examples), найти, как другие получают точное следование партитуре, и только потом менять запрос; сверку нот не выдавать за оценку качества. Для точного следования нотам сейчас лучше ACE ([[acemusic-recept-po-partiture]]). Связано: [[partitura-reshaet-kto-poyot]].

**Найдено 26.11.2026 в README yue2.cpp (что я делал не так во ВСЕХ запусках):**
- `style` — это теги: короткий список через запятую (~100–150 знаков, примеры: «animated film musical, storybook, minor key, string section answering the vocal, pizzicato strings, female vocal, dramatic»). Я слал прозу на 700–1000 знаков с «no …» внутри — отрицания в позитивных тегах тянут названное (в т.ч. «no spoken or whispered words» → проговор/шёпот).
- Нежеланное — в `negative_style` (работает только при `cfg_scale` ≠ 1, лучше вместе с `"negative_lyrics": true`).
- Я всегда ставил `"cfg_scale": 1.0` = без guidance: теги и слова почти не толкают модель. Пример README: `"cfg_scale": 3, "negative_style": "…", "negative_lyrics": true`; есть `cfg_score` для фазы партитуры.
- То же у ACE-Step 1.5: описание ≤512 знаков (у acemusic.ai поле 1000, но модель — ACE-Step); я слал 900–990.
