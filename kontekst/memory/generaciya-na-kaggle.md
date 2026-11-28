---
name: generaciya-na-kaggle
description: С 05.11.2026 YuE2 генерируем на Kaggle (T4, ~5 мин/дубль); дома — только если Kaggle недоступен
metadata:
  type: project
---

Решение Laimis 05.11.2026: «Дома больше ничего не рисуй. Будем создавать в Kaggle. Дома — в случае, если Kaggle недоступен».

**Why:** дома RX 580: ~50 мин на дубль и сбои видеопамяти (лечится только перезагрузкой Windows);
Kaggle T4: сборка yue2.cpp под CUDA 22 мин (один раз), дубль ~5 мин; 30 ч GPU в неделю бесплатно.

**How to apply:** аккаунт Kaggle `laimisilens`, ключ `kaggle.json` (legacy, создан агентом по
разрешению Laimis). Ноутбук `laimisilens/yue2-divano` — скрипт `run.py`
(правка device.hpp: Vulkan→CUDA; cmake -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75 -DGGML_CUDA_NO_VMM=ON;
libFLAC 1.5 из исходников; веса с HF + `yue2 convert`). Бинарник сохраняется в результатах (`bin/`).
Датасеты: `clap-treki` (аудио треков), `muscriptor-large` (веса из домашнего кэша — модель gated).
Журнал запуска виден на странице …/log?scriptVersionId=… в браузере, CLI отдаёт его только в конце.
Машинный анализ базы (все шаги `progon.py cpu`) — на Kaggle с 05.11.2026: `env/kaggle/ochered_analiz.py`
(партия = свой ноутбук analiz-NNN, 2 потока по картам, ≈18 мин сессии на трек, ≈30 треков на партию);
рецепт и сверка с домом — docs/BAZA_PROHOD.md §7. Правило Laimis: Kaggle — не хранилище, вывод скачивать, архивировать
в env/kaggle/vyhod/ и сливать в baza/ до следующего push того же ноутбука. Вторая учётка mikhails26
(KAGGLE_CONFIG_DIR=acc2) — ещё 2 GPU-сессии и 30 ч/нед. Flamingo и Gemini — дома (квоты).

08.11.2026: **частые запросы к Kaggle API → 429 на push у учётки** (laimisilens). Причина — ночные повторы push раз в минуту ×4 и опрос
статуса всех ноутбуков учётки. Срок снятия Kaggle не публикует. Правила:
- push при 429 или квоте — с экспоненциальной паузой от 30 мин до 8 ч;
- опрос статуса — раз в 5 мин;
- занятость слотов — только по своим `analiz-*`;
- не больше 2 партий на учётку;
- возврат учётки — проба CPU-push раз в 12 ч (`env/kaggle/vernut_laimisilens.sh`).
