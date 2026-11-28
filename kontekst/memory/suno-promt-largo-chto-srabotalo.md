---
name: suno-promt-largo-chto-srabotalo
description: "Промпты Suno, которые зашли Laimis на Largo, и отложенный прогон с негативом на платной подписке"
metadata:
  node_type: memory
  type: project
  originSessionId: 005f8790-bfc6-4661-b557-39c53f4d92fd
  modified: 2026-11-03T01:51:39.986Z
---

**Largo BWV 1056, 03.11.2026.** Два дубля Suno зашли ([[suno-ne-kopiya-a-muzyka]]).
Оба сделаны по промптам агента, на БЕСПЛАТНОЙ подписке.

## Чем отличались два зашедших промпта

| | `style_suno_ref3.txt` (клип 421792e8) | `style_suno_ref4.txt` (клип 49b53b6f) |
|---|---|---|
| нижний слой | «**the group** sings short clipped detached dum» | «deep **contralto** voices … then fall completely silent» |
| средний | «other voices answer with staccato tu-tu» | «**mezzo** voices answer» |
| первая строка | «human voices only … nothing bowed, nothing played» | «for **female voices only** … nothing bowed, **no strings**» |
| длина | 992 знака | 1000 знаков |

Общее у обоих: `very slow and spacious`, `steady metronomic pulse that never drifts`,
`no rubato, no accelerating`, `long legato phrases`, `slow gentle vibrato`,
`dark warm top end`, **`Through-composed: each phrase new, nothing looped`**.
Лирика полная: 50 строк / 299 слогов, 49 строк из 50 различны.

## Что выяснилось про рычаги

- **Переключатель `Vocal Gender: Female` вырезает мужской вокал жёстче любого слова в промпте.**
  Именно он, а не негативы (их Laimis не вносил — поле платное). Laimis этому рад: мужской вокал
  ему не нужен, хотя в оригинале Swingle Singers басы есть.
- **`like a plucked double bass` притягивает смычковые.** В версии 2 эта фраза дала оркестровые
  струнные вместо низа. В ref3/ref4 убрана — струнных нет.
- Реверс-промпт Suno (её автоописание результата) назвал у ref3 «clipped **male** bass notes»
  и «**octave doubles**». Слова male в нашем промпте не было; доля низа приборно 0.144 и 0.154
  против 0.095 у оригинала — низа много. `octave doubles` (удвоение ведущей октавой) —
  приём свингловский, в промпте его не было: **попробовать заказать сознательно**.

## Отложено до платной подписки (слова Laimis 03.11.2026)

«когда будут деньги я еще с негативным промптом прогоню их и с правильными настройками»

Готово и лежит в `per_track/2026-09-22_swingle_singers_largo_bwv1056/suno/`:
- негативные стили — `exclude_suno_ref3.txt` (241 знак): струнные целиком, drums, percussion,
  beatbox, drone, sustained hum, pad, synthesizer, ambient, new age, big band, swing, looped phrase;
- промпты `style_suno_ref3.txt` / `style_suno_ref4.txt`, лирика `lyrics_suno_ref2.txt`.

Настройки на платной: модель **v6 Pro**, Max Mode **On**, Vocal Gender **Female**, Duration Auto,
Personalize My Taste **Off**, Weirdness **~15** (на бесплатной залипло на 50),
Style Influence выше середины, **Audio Influence НИЖЕ обычного (30–40)** — референс тянет за собой
свои дефекты: карусель из восьми фраз, плывущий пульс, разгон до 107 вместо 57.
