---
name: acemusic-recept-po-partiture
description: "Как делать песню на acemusic.ai (ACE v1.1) по партитуре — рецепт Pie Jesu, который «звучит почти как оригинал», и ловушки"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 26322ae2-f321-40ee-9e23-893ca58be58d
  modified: 2026-11-26T06:40:09.560Z
---

26.11.2026 Laimis о https://acemusic.ai/song/q2gpjnpbqsmi: «звучит почти как оригинал». Рецепт — `per_track/2026-11-22_yue2_pilot_remont/acemusic_ref_pie_jesu/ZASHLO_q2gpjnpbqsmi/` (SCORE.abc, LYRICS.txt, STYLE.txt, README, SVERKA 94 %).

**Why:** первые два запуска я испортил: опустил партитуру на октаву и положил в строку мужские ответы хора → «голос то мужской, то женский». Сработало только когда ноты пошли прямо из MusicXML.

**How to apply:**
1. Перед первым create_song — get_skill lyrics/score-format/cover (сервис звук не принимает: «референс» = ноты; MusicXML не принимает — только ABC/MIDI).
2. Есть MusicXML → `tools/abc/mxl_v_abc.py` (строка = ведущий голос + партия хора того же регистра; без сдвига октавы — ACE, как YuE2, пишет голос на октаву выше звучания; проверено загрузкой своего дубля). Темп `Q:` — только целое.
3. Слова — целыми словами по частям в порядке `% частей` (`tools/abc/slova_ace_po_sekciyam.py`); стиль — проза с темпом/тональностью, «adult female soprano», роли инструментов, запреты «No …» работают слабо (см. п.5: инструмент, который не нужен, вообще не называть), концовка из белого списка.
4. Один запуск = 2 версии = 4 кредита (Free: 20/день, скачивание закрыто). Версии сильно разные (из 4 — одна 94 %, одна 83 %, две ушли со второго куплета). `get_song include_score` отдаёт РАСШИФРОВКУ спетого, не прочитанное — сверять её с нашими нотами (difflib по высотам) и называть Laimis лучшую версию до прослушивания.
5. Ударные: НЕ писать в описании ни drum/kick/beat/groove/pulse/pop, ни «no drums» — отрицание слабое и подтягивает барабаны; темп только в Q:; описывать, что звучит (пэды, бурдон, струнные), и состав в метках частей «[verse - choir over pads]». Шёпот в конце — «every word sung on pitch to the very end». (Divano 26.11: бочки и шёпот при «no drum kit»).
6. Скачанный Laimis файл — в dubli + `tools/analysis/sverka_s_partituroj.py`.
Связано: [[partitura-reshaet-kto-poyot]], [[yue2-snachala-dokumentaciya]].
