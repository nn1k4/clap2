---
name: flamingo-na-kaggle-acc3
description: "Третий аккаунт Kaggle (ealexina) — под Flamingo; план заменить HF-Space-ротацию Flamingo на Kaggle, чтобы не простаивать"
metadata:
  node_type: memory
  type: project
  originSessionId: 005f8790-bfc6-4661-b557-39c53f4d92fd
  modified: 2026-11-05T19:21:04.755Z
---

05.11.2026 Laimis завёл третий аккаунт Kaggle `ealexina` (ключ `kaggle.json`, chmod 600, не печатать)
под Audio Flamingo Next. В прогон анализа базы (`baza_na_kaggle.py`) его не подключать.

Решение Laimis («отлично. следи за этим»): если AF-Next на Kaggle работает, перенести шаг Flamingo прохода базы
с публичных HF Space (квота ZeroGPU → простои) на Kaggle acc3. Партиями по любимости, вывод — домой до следующего push.

Два назначения acc3 (подтверждено Laimis 05.11.2026):
1) шаг Flamingo прохода базы;
2) рецензии дублей. Когда Laimis просит сгенерировать трек (как Divano), Flamingo слушает дубли, а судья
   по `prompts/uho_laimis/PROMPT_UHO_LAIMIS_v2_po_recenziyam.md` выносит вердикт. Это прокси, решает ухо Laimis.
Приоритет у рецензий дублей: проход базы на acc3 ставить на паузу, не пушить следующую партию.

**Why:** ротация через Space упирается в квоту и простаивает.

**How to apply:**
- Ноутбук: `env/kaggle/acc3-uho/nb/run.py`, модель `nvidia/audio-flamingo-next-hf` (8.3B, fp16, 2×T4).
- На T4 стандартный SDPA уходит в OOM на 4-минутном аудио. mem-efficient SDPA даёт «Invalid backend».
  Рабочее решение — своё блочное внимание `chunked`, зарегистрированное через AttentionInterface.
- Классы: `MusicFlamingoForConditionalGeneration` (AutoModel без generate). Процессор принимает 1 аудио на 1 текст.
- Перед переносом сверить ответы с имеющимися Space-ответами (`baza/0048_era_divano/flamingo/*_audio_flamingo_next.json`).

Связано: [[generaciya-na-kaggle]], [[massovyy-prohod-bazy]].
