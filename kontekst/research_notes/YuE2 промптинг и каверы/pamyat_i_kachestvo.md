# YuE2 / yue2.cpp на слабой GPU: память и качество (Vulkan, Radeon RX 580)

> **Важно о источниках.** Основной источник — сам репозиторий `engival/yue2.cpp`
> (ветка по умолчанию — **`master`**, не `main`; все `raw.githubusercontent.com/.../main/...`
> дают 404). Репозиторий уже склонирован локально в `yue2cpp`, и
> приведённые ниже цитаты из спеков взяты оттуда (идентичны публичным файлам в `master`).
> **Числа по RX 580 — это собственные логи пользователя** из
> `pesnya{1,2b,3,4}.log`, а не данные автора: автор на Polaris
> не тестировал вообще. Я помечаю их как «измерено локально».
> На момент 01.11.2026 у репозитория 0 звёзд, нет issues/releases с обсуждением Polaris,
> и в вебе нет ни одного отчёта о YuE2 на RX 580 — см. раздел «Polaris».

---

## 1. Постадийная память: что именно занимает VRAM в AR, NAR, VAE

### Takeaway

Пик VRAM определяется **стадией NAR**, и он равен `вес AR + вес NAR + KV + velocity graph`
≈ 5.0 ГиБ констант плюс ~0.33 МиБ на каждый кадр песни. Стадия NAR грузит оба набора весов
потому, что ей нужны **сами per-layer K/V тензоры** AR-префикса, которых libllama не отдаёт
ни одним поддерживаемым API, — поэтому `yue2-nar` написан на чистом ggml и прогоняет
AR-prefill заново своими руками.

### Cited Findings

**Размеры файлов весов (на диске)**
- AR Q8_0 = 2 308 448 480 B; NAR F16 = 2 939 691 584 B; VAE F32 = 265 437 856 B — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Фактически резидентно в стадии NAR (измерено локально): `load: 628 tensors, 2195.1 MiB + 2803.5 MiB` = **4998.6 МиБ** (AR Q8_0 + NAR F16). NAR F16 совпадает с файлом байт-в-байт (2 939 691 584 B = 2803.5 МиБ); AR грузится на ~6 МиБ меньше файла, т.к. `lm_head` стадии 3 не нужен — «**Never used by stage 3: `lm_head`**» — [SPEC_NAR.md §1.7](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md); лог `pesnya1.log`
- Стадия VAE грузит отдельно и мало: `load: 173 tensors, 253.1 MiB` (измерено локально, `pesnya1.log`)
- Стадия AR (libllama) печатает свой KV отдельно: `context: 13686 tokens/slot x 1 slot, batch 580, KV ~1497 MiB/slot = 1.46 GiB` (измерено локально, `pesnya1.log`)

**Почему NAR грузит И AR-, И NAR-веса**
- «libllama could run the AR prefill (`llama_decode` over `ar_tokens` on the qwen3 graph), but stage 3 needs **the per-layer K and V tensors themselves**, and libllama offers no supported way to get them: `llama_get_embeddings*` returns only the final hidden state, and `llama_state_seq_get_data` serialises an internal, version-unstable cell layout … that we would have to parse and would silently break on a submodule bump.» — [SPEC_NAR.md §4.1](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- «**Decision: `yue2-nar` is raw ggml only. It does not link libllama.** It reads both GGUFs with `gguf_init_from_file` …» — [SPEC_NAR.md §4.1](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- «Stage-4 consequence, stated so nobody is surprised: the single binary will run the AR *generation* through libllama and then **re-run the prefix through the raw ggml prefill** to build the NAR's AR KV. That is one extra ~13 k-token prefill, about a second on Vulkan, in exchange for not depending on libllama internals.» — [SPEC_NAR.md §4.1](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- Архитектурная причина: внимание NAR идёт по сконкатенированному `[AR KV ; NAR KV]` без маски — `k, v = cat(ar_k, k), cat(ar_v, v)` → «keys/values `[ar_length + N, 8, 128]`», `attention(q, k, v, causal=False)` — «**NO MASK AT ALL**» — [SPEC_NAR.md §1.4](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- AR KV строится один раз на чанк и переиспользуется всеми вычислениями скорости: «**The AR KV is built once and reused unchanged for all 64 velocity evaluations of the chunk**… It is freed at `close()` between chunks.» — [SPEC_NAR.md §1.8](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)

**Формула KV и его масштабирование по длине песни**
- Документированная формула KV в NAR: `28 × 2 × S × 8 × 128 × 4` = **224 КиБ на токен** при F32 — [SPEC_NAR.md §4.5](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- `--kv-f16` переводит кэш в F16 → **112 КиБ на токен** (та же цифра приведена для AR-стадии: «**112 KiB per token per sequence** (28 layers × 8 kv heads × 128 × K+V × 2 B), about 1.5 GiB per slot at a full-length song's ~13.8k context, printed before anything is allocated») — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Размерности, по которым считается KV (подтверждено на всех 4 локальных прогонах):
  `ar_length = prefix + frames + 1`, `nar_length N = frames + 2`, **`S = ar_length + nar_length = prefix + 2·frames + 3`** — [SPEC_NAR.md §1.1/§1.4](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md); проверено на `pesnya1/2b/3/4.log`
- Кадровая частота: **25 кадров = 1 с звука** («25 Hz, so 4/4 at `Q:1/4=120` is 50 frames a bar»; «25 frames = 1 s») — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md). Локально подтверждено: 4028 кадров → 161.12 с (25.01 кадр/с).

**Velocity graph: точный закон (измерено локально, 4 из 4 прогонов)**
- Печать идёт из `ggml_gallocr_get_buffer_size` после `ggml_gallocr_alloc_graph` для Phase-B графа; при отказе — ровно то сообщение, что видел пользователь: `die("failed to allocate the velocity graph")` — [src/stage_nar.cpp:1134-1140](https://github.com/engival/yue2.cpp/blob/master/src/stage_nar.cpp)
- **Velocity graph = ровно 90 112 B (88 КиБ) на один кадр `nar_length`**, во всех четырёх прогонах без исключения:
  `1214×90112 = 104.33 МиБ`; `4030×90112 = 346.33 МиБ`; `5109×90112 = 439.05 МиБ`; `7997×90112 = 720 625 664 B = 687.24 МиБ` — последнее совпадает с сообщением об ошибке **бит-в-бит**: `Device memory allocation of size 720625664 failed` (измерено локально, `pesnya{4,1,3,2b}.log`)
- В пересчёте на звук: **88 КиБ/кадр × 25 кадр/с ≈ 2.15 МиБ на секунду звука**

**Сводная таблица всех локальных прогонов (RX 580 8 ГБ, авто-флаги `--kv-f16 --flash-attn --vk-f16-matmul`)**

| лог | кадры | звук, с | prefix | ar_len | N | S | kv, МиБ | velocity, МиБ | веса+kv+vel, МиБ | итог |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `pesnya4.log` | 1212 | 48.5 | 654 | 1867 | 1214 | 3081 | 350.6 | 104.3 | **5453.5** | OK |
| `pesnya1.log` | 4028 | 161.1 | 2169 | 6198 | 4030 | 10228 | 1199.8 | 346.3 | **6544.7** | OK |
| `pesnya3.log` | 5107 | 204.3 | 876 | 5984 | 5109 | 11093 | 1328.0 | 439.1 | **6765.7** | OK |
| `pesnya2b.log` | 7995 | ~319.8 | 2018 | 10014 | 7997 | 18011 | 2034.4 | 687.2 (не выделился) | **7720.2** | **OOM** |

(источник: собственные логи, `pesnya{1,2b,3,4}.log`)

**Про цифру «2034 МиБ»**
- В задании она отнесена к «161-секундной песне» — это **неверно**. 2034.4 МиБ KV относится к
  прогону на **7995 кадров (~320 с)** в `pesnya2b.log`. У 161-секундной песни (`pesnya1.log`,
  4028 кадров) KV = **1199.8 МиБ**. Производная не 12.6 МиБ/с, а **≈ 6.3 МиБ KV на секунду
  звука** (2·25·112 КиБ = 5.47 МиБ/с теоретически, плюс маска) — источник: те же логи.

### Inferences

- **Бюджет VRAM на стадии NAR** (единственная критичная): `4998.6 МиБ (веса) + 0.109375·S МиБ (KV f16) + маска внимания + 0.0859375·(frames+2) МиБ (velocity graph)`. Подставляя `S = prefix + 2·frames + 3` и типичный `prefix ≈ 1000…2200`, получается **≈ 0.30–0.33 МиБ на кадр**, т.е. **≈ 7.6–8.3 МиБ на секунду звука** поверх 5.0 ГиБ констант.
- Печатаемое `kv` **систематически выше** голой формулы `112 КиБ × S` на 2–9 %: 1118.7 vs 1199.8 (`pesnya1`), 1213.3 vs 1328.0 (`pesnya3`), 1969.4 vs 2034.4 (`pesnya2b`). Разница хорошо объясняется **буфером маски внимания**, который `kv_alloc` выделяет в том же буфере: при `--flash-attn` маска `[S × N]` в f16 даёт ровно 78.6 МиБ для `pesnya1` (1118.7 + 78.6 = 1197.3 ≈ 1199.8) и 108.1 МиБ для `pesnya3` (1213.3 + 108.1 = 1321.4 ≈ 1328.0). Код подтверждает наличие такого доп. аллока: `kv_alloc(kv, c, backend, p.flash_attn, …, S, N, !p.flash_attn && p.query_chunk > 0 && p.query_chunk < N ? N : 0)` — [src/stage_nar.cpp:1059-1062](https://github.com/engival/yue2.cpp/blob/master/src/stage_nar.cpp). **Это вывод-реконструкция, не цитата.**
- **Практический потолок RX 580 8 ГБ** лежит между 6766 МиБ (прошло) и 7720 МиБ (упало), т.е. доступно ~7.0–7.4 ГиБ из 8192 МиБ (остальное — рабочий стол Windows + драйвер). По наклону 0.33 МиБ/кадр это **≈ 5800–6500 кадров ≈ 230–260 с ≈ 3.8–4.3 минуты** в один чанк. **Оценка**, экстраполяция по 4 точкам.
- **3-минутная песня (4500 кадров) уже влезает в 8 ГБ одним куском без всяких ухищрений** — это прямо подтверждено успешным прогоном на 204 с / 5107 кадров (6765.7 МиБ). Проблема начинается после ~4 минут.
- Velocity graph **не зависел от `--query-chunk`** на этой карте: `pesnya2b` шёл с `--query-chunk 512` (без `--flash-attn`) и всё равно дал ровно 90 112 B/кадр. Это **противоречит** отчёту автора по Arc B70, где граф менялся с 2798.7 МиБ (`--query-chunk 8192`) до 611.7 МиБ (`--query-chunk 1024`) — [src/STATUS_NAR_PERF.md §2](https://github.com/engival/yue2.cpp/blob/master/src/STATUS_NAR_PERF.md). Наиболее вероятное объяснение: материализованные скоры на этом пути попадают в **KV-буфер**, а не в граф (см. `kv_alloc` выше). Конфликт отмечаю явно.

### Gaps

- Точная формула печатаемого `kv` (включая паддинг и маску) не документирована нигде в репозитории; я её реконструировал и остаточная невязка 0.5–2 % необъяснена.
- Автор нигде не приводит бюджет VRAM для карт < 24 ГБ: единственная таблица памяти — «§4.5 Memory at CONTEXT on a 24 GB card» (≈ 14.3 ГБ для полного контекста, ≈ 8.8 ГБ для 164-секундной `alley_swing_s1`) — [SPEC_NAR.md §4.5](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md). Для 8 ГБ ориентиров от автора нет.

---

## 2. Флаги: что они дают по памяти/скорости/качеству и что безопасно на карте БЕЗ fp16

### Takeaway

Главный вывод для RX 580: карта репортит `fp16: 0 | bf16: 0 | int dot: 0 | matrix cores: none`,
а вся «быстрая и неточная» ветка ggml-vulkan включается **только когда `device->fp16` истинно**.
Значит на Polaris `--vk-f16-matmul` ничего не портит (и скорее всего ничего не ускоряет),
а деградация до ~33 дБ, которой автор пугает, к этой карте **не относится** — мы и так на точном
пути. Из флагов памяти реально работают `--kv-f16` (×0.5 на KV) и `--context` (режет весь чанк);
`--query-chunk`/`--prefill-block` режут арену, а **не** velocity graph.

### Cited Findings

**Что репортит наша карта (измерено локально)**
- `ggml_vulkan: 0 = Radeon RX 580 Series (AMD proprietary driver) | uma: 0 | fp16: 0 | bf16: 0 | fp4: 0 | warp size: 64 | shared memory: 32768 | int dot: 0 | matrix cores: none` — `pesnya2b.log`

**Таблица флагов автора (дословно)** — [README.md, раздел «Flow-match the semantic tokens into a latent»](https://github.com/engival/yue2.cpp/blob/master/README.md)

| флаг | что делает (цитата) |
|---|---|
| `--kv-f16` | «F16 K/V cache. Halves it, and puts the attention matmuls on ggml-vulkan's f16 pipelines — the difference between 8 and 27 TFLOP/s on an Arc B70.» |
| `--vk-f16-matmul` | «Skips the `GGML_VK_DISABLE_F16`/`COOPMAT` guard, so Vulkan stages matmul operands as f16. Big speedup, **~33 dB instead of ~66**.» |
| `--query-chunk N` | «Query tile for the materialized-score path. `8192` (one tile) is fastest and needs **2.8 GB of arena at `N = 4111`**; `512`–`1024` trade **~10 %** for a quarter of that.» |
| `--flash-attn` | «`ggml_flash_attn_ext` instead of materialized scores. Wins on both cards with `--vk-f16-matmul`; on the Arc without it (scalar FA kernel) it loses to `--query-chunk`.» |
| `--weights f32` | «Widen F16 weights at load. **Needed only on `--device cpu`**, where ggml's F16 `mul_mat` rounds the activations too.» |

**Остальные флаги**
- `--steps N`: «the NAR's ODE step count: the default is **16**, the reference's `ode_steps` is **32**, and the NAR's time scales with it» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md). Метод — midpoint, **2 вычисления скорости на шаг**: «two graph evaluations per step, `mid = state − v1·dt/2`, `state = state − v2·dt`» — [SPEC_NAR.md §4.4](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md). Локально видно прямо: `steps 16` → `ode 675.736 s, 32 evals`.
- `--nar-f32`: «trades the fp16-staged matmuls for the exact ones; because ggml-vulkan reads that switch once per device init, **it applies to the AR as well, whose logits then shift — so `--nar-f32` yields a *different song*, not the same song rendered more precisely**» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md). Это же единственный переключатель, двигающий точность всего процесса, включая VAE.
- `--cpu` = `--device cpu`: «Every stage runs on Vulkan device `--gpu N` (default 0) and **never falls back to the CPU**: `--cpu` (= `--device cpu`) is the only way onto it, and a missing Vulkan device is an error.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- `--prefill-block` (по умолчанию **512**) — документирован только в спеке, не в README: «Because a single graph over up to ~13 k AR tokens would materialise a `16 × ar_len × ar_len` score matrix (**10 GB+**), run it **chunked**: blocks of `--prefill-block` (default 512) tokens, each block's graph reading the already-written `ar_k/ar_v[0 : block_end]` through `ggml_view_3d` and using a causal mask of shape `[ar_length_so_far, block]`» — [SPEC_NAR.md §4.4](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md). Память Phase-A: «Phase-A activations, block 512: scores `16 × 512 × 13562 × 4` ≈ 0.9 GB (**not live at the same time as Phase B**)» — [SPEC_NAR.md §4.5](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- `--query-chunk` математически безопасен: «**Query tiling is a memory measure only**: softmax is per-query-row, so tiling is mathematically identical, and on the CPU backend **bit-identical**. … Default `--query-chunk 1024`.» — [SPEC_NAR.md §4.4](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- `--frames N`: «truncate the codec to the first N frames (golden tests)» — [SPEC_NAR.md §4.2](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md). Отдельно `yue2 noise --seed N --frames T -o noise.npy` задаёт число кадров шума — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- `--threads N` присутствует в usage `yue2 nar`, но **нигде не описан**: `[--gpu N] [--cpu] [--threads N]` — [src/stage_nar.cpp:602](https://github.com/engival/yue2.cpp/blob/master/src/stage_nar.cpp). Единственное упоминание режима использования — в правилах прогона: «CPU model runs only if unavoidable: `--threads 4`, `nice -n 19`, q8_0, a few hundred frames, one at a time» — [SPEC_KEEP.md §6](https://github.com/engival/yue2.cpp/blob/master/SPEC_KEEP.md)
- `--context` (по умолчанию **24576**, допустимо `1..24576`) — см. раздел 5.

**Критично: где эти флаги вообще доступны**
- Полный usage `yue2 nar`: `[--steps 16] [--context 24576] [--query-chunk 1024] [--prefill-block 512] [--gpu N] [--cpu] [--threads N] [--frames N] [--flash-attn] [--kv-f16] [--dump-dir DIR] [--dump-kv-all] [--weights f16|f32] [--vk-f16-matmul] [--nar-lora …]` — [src/stage_nar.cpp:596-606](https://github.com/engival/yue2.cpp/blob/master/src/stage_nar.cpp)
- Ни `--context`, ни `--query-chunk`, ни `--prefill-block`, ни `--kv-f16`, ни `--flash-attn` **не парсятся** в `src/stage_song.cpp` / `src/yue2.cpp` (grep по этим файлам даёт только автоподбор, см. ниже) — [src/stage_song.cpp](https://github.com/engival/yue2.cpp/blob/master/src/stage_song.cpp). Пользователь уже упёрся в это на практике: чтобы задать `--query-chunk 512 --prefill-block 128 --kv-f16`, в `pesnya2b.sh` пришлось вызывать подкоманду `nar` отдельно.
- `yue2 song`/`batch` **сами** выбирают флаги NAR по имени устройства (`pick_nar_flags`): `nar.kv_f16 = true` всегда; `nar.vk_f16_matmul = !p.nar_f32`; для Intel — `--query-chunk 8192`, если нетайленые скоры (`S · N · 16 · 4`) влезают в 3 ГиБ, иначе остаётся дефолтный тайлинг с предупреждением; **для всех прочих (в т.ч. AMD) — `nar.flash_attn = true`** — [src/stage_song.cpp:235-274](https://github.com/engival/yue2.cpp/blob/master/src/stage_song.cpp). Локально это видно строкой `nar: Radeon RX 580 Series -> --kv-f16 --flash-attn --vk-f16-matmul`.
- `song` и `batch` **отказываются** принимать `--vk-f16-matmul`: «`song` and `batch` refuse `--vk-f16-matmul` (and the matching `request.json` key) rather than silently downgrading — the error names that command.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)

**Цифры SNR от автора (все против torch f32 CPU reference)**
- «the torch ROCm bf16 artifact is itself **35 dB** from it, so **~30 dB is inaudible here**» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- NAR, точный F32 путь, но AR в Q8_0: «**Q8_0 costs ~55 dB there**»; на fp16-staged пути «the staging error (~33 dB) already dominates and Q8_0 is free — measured **33.44 dB** vs F16's **32.71** on the full song — which is why `yue2 song` loads one Q8_0 file for both stages» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Полная таблица Arc B70, 4109 кадров (164.4 с), `--steps 32` — [src/STATUS_NAR_PERF.md §2](https://github.com/engival/yue2.cpp/blob/master/src/STATUS_NAR_PERF.md):

| вариант | prefill | с/eval | с/шаг | всего | SNR |
|---|---:|---:|---:|---:|---:|
| default (balanced tiles) | 6.90 s | 3.82 | 7.65 | **251.8 s** | 65.96 dB |
| `--kv-f16 --query-chunk 8192` | 6.80 s | 3.68 | 7.36 | 242.5 s | 62.59 dB |
| `--kv-f16 --vk-f16-matmul` | 3.62 s | 1.518 | 3.04 | 100.8 s | 32.71 dB |
| `--kv-f16 --vk-f16-matmul --query-chunk 8192` | 3.63 s | **1.377** | **2.75** | **92.0 s** | **32.71 dB** |
| 7900 XTX `--flash-attn --vk-f16-matmul` | 1.20 s | 0.79 | 1.59 | 52.0 s | 29.27 dB |
| torch ROCm bf16 | — | — | — | 46.4 s | 35.01 dB |

- Память того же лучшего варианта на Arc: «weights 4131.5 + 2803.5 MiB, KV **1179 MiB (was 2389)**, velocity graph **2798.7 MiB** → ≈ 10.9 GB of 32 GB. With the default `--query-chunk 1024` the graph is **611.7 MiB** → ≈ 8.7 GB.» — [src/STATUS_NAR_PERF.md §2](https://github.com/engival/yue2.cpp/blob/master/src/STATUS_NAR_PERF.md) (обратите внимание: KV 2389 → 1179 МиБ, т.е. `--kv-f16` действительно ровно вдвое)
- VAE: «That decode is **58.5 dB** from the exact-F32 one (**~40 dB at the worst burst**) and a listening test could not separate the two»; «`--device cpu` is bit-exact with the torch reference (tiling included), **Vulkan is within ~65–70 dB**» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Вердикт слепого прослушивания fp16-staged vs exact: «The residual is **broadband** and **uncorrelated with the music** … The impression it leaves on its own is "GSM-like": a thin codec hiss, not a defect in the material. … **No listener separated the two renders.**» — [docs/vulkan_burst_investigation.md, Addendum 2026-09-13](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)
- `--query-chunk 512` на Arc оказался **медленнее** и 1024, и 8192: «1.721 s/eval (slower than 1024 and 8192)» — [src/STATUS_NAR_PERF.md §4](https://github.com/engival/yue2.cpp/blob/master/src/STATUS_NAR_PERF.md)

**Измеренная скорость на RX 580 (локально)**
- AR: **27–29 ток/с** стабильно в обеих фазах (abc и semantic). Напр. `semantic: 5108 tokens in 186.17 s = 27.44 tok/s`; `abc: 1588 tokens in 56.19 s = 28.26 tok/s`. (Для сравнения, автор на 7900 XTX: «Q8_0 on the 7900 XTX: ~200 tokens/s in both phases (torch ROCm: 42 / 33)» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md).)
- NAR при `--steps 16` (32 eval): `3.547 s/eval` на 1212 кадрах; `21.117 s/eval` на 4028; `27.209 s/eval` на 5107. Итого NAR ≈ **4.4× медленнее реального времени** на длинных песнях (161 с звука → 702.7 с; 204 с → 894.4 с).
- VAE: 161 с звука за 12.4 с, 204 с за 15.6 с — **~13× быстрее реального времени**.
- Полное время: 48.5 с песня → 168 с; 161 с → 927 с (15.5 мин); 204 с → 1099 с (18.3 мин). Доля NAR = 76–81 % всего времени.
- (все — `pesnya{1,3,4}.log`)

### Inferences

- **`--vk-f16-matmul` на RX 580 — почти наверняка no-op.** Механизм, который он «разблокирует», описан так: ggml-vulkan «stages *both* operands as `float16_t` **whenever the device advertises fp16**», и «the scalar fallback is still fp16-staged, **since `FLOAT_TYPE` is `float16_t` whenever `device->fp16`**» — [docs/vulkan_burst_investigation.md](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md). Наша карта даёт `fp16: 0`, значит `FLOAT_TYPE` остаётся `float`, операнды не округляются, и **потери ~33 дБ у нас не возникают** — мы по умолчанию на точном пути (~66 дБ класс). Обратная сторона: обещанного «big speedup» тоже не будет. **Это вывод из кода/доки, не измерение**; подтвердить можно только прогоном `yue2 vae` на одном латенте с и без `--vk-f16-matmul` и `convert/compare.py`.
- Там же косвенное подтверждение из кода автора: «f16 accumulate for FA … `f32acc = !device->fp16`» — при `device->fp16 == 0` аккумуляция FA всегда f32 — [src/STATUS_NAR_PERF.md §4](https://github.com/engival/yue2.cpp/blob/master/src/STATUS_NAR_PERF.md).
- **`--kv-f16` — единственный «бесплатный» рычаг памяти, и он уже включён.** `song` ставит `kv_f16 = true` безусловно. Без него KV удвоился бы: для упавшего прогона на 7995 кадров это 2034 → **~4068 МиБ**, т.е. он не влез бы с огромным запасом. Снимать `--kv-f16` на 8 ГБ нельзя.
- **`--kv-f16` на RX 580 вряд ли даёт прирост скорости** (в отличие от Arc, где он перевёл матмулы на coopmat-конвейер с 8 → 27 TFLOP/s): у Polaris `matrix cores: none` и `fp16: 0`, f16-конвейера просто нет. Остаётся только эффект «вдвое меньше памяти». **Оценка.**
- **`--flash-attn` на RX 580: работает, но выигрыш не проверен.** Автор включает его для всего, что не Intel, и измерял только на 7900 XTX (где FA даёт 19.3 TFLOP/s). На Arc тот же путь дал 2.6 TFLOP/s и проиграл в 3 раза. Polaris по классу ближе к «нет специализированного железа», так что **риск, что FA здесь тоже медленнее материализованных скоров, реален и не измерен**. Прямой A/B на нашей карте не делался. **Оценка.**
- **Безопасный набор для 8 ГБ без fp16**, по приоритету: (1) оставить `--kv-f16`; (2) если не хватает — ронять `--context` (раздел 5); (3) `--query-chunk 512…1024` и `--prefill-block 128…256` — математически без потерь, цена ~10 % скорости, но на нашей карте они режут **не** velocity graph (см. раздел 1), поэтому от OOM на velocity graph **не спасают**; (4) `--steps 8` вместо 16 — экономит **только время** (вдвое), памяти не трогает, но ODE станет грубее (у reference вообще 32). `--nar-f32` на 8 ГБ **бесполезен и вреден**: памяти не экономит, а песню меняет.
- Экономии от `--weights f32` нет, наоборот: на GPU он только удвоит NAR-веса (2803 → ~5607 МиБ) и гарантированно вызовет OOM. Он нужен **исключительно** на `--cpu`.

### Gaps

- `--threads` нигде не документирован (ни README, ни SPEC_NAR, ни STATUS); его дефолт я не устанавливал.
- Нет ни одного измерения автора на устройстве с `fp16: 0` — все его две карты (7900 XTX, Arc B70) поддерживают fp16. Поэтому поведение Polaris-ветки ggml-vulkan в yue2.cpp **полностью не покрыто тестами автора**.
- Нет A/B `--flash-attn` vs `--query-chunk` на RX 580.

---

## 3. GGML_VK_DISABLE_F16 и GGML_VK_DISABLE_COOPMAT

### Takeaway

Это не флаги производительности, а **единственный способ заставить ggml-vulkan не округлять
операнды F32×F32-матмула до fp16**; нужны **обе** сразу, и yue2 выставляет их сам до загрузки
бэкенда. На карте с `fp16: 0` они ни на что не влияют, потому что округления и так нет.

### Cited Findings

- Корень проблемы: «**the Vulkan decode was never doing an F32 matmul.** ggml-vulkan's `mul_mm` shader stages *both* operands as `float16_t` whenever the device advertises fp16, and the `KHR_coopmat` path is fp16 by construction — **even for an `F32 x F32` `GGML_OP_MUL_MAT`**. Every Conv1d in this decoder is `im2col + mul_mat`, so every convolution was running with fp16 inputs (fp32 accumulate). Disabling both paths fixes it and costs ~3.5 % of wall time.» — [docs/vulkan_burst_investigation.md](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)
- Нужны обе: «`GGML_VK_DISABLE_F16=1` alone changes nothing (the coopmat pipeline is still fp16). `GGML_VK_DISABLE_COOPMAT=1` alone changes nothing (the scalar fallback is still fp16-staged, since `FLOAT_TYPE` is `float16_t` whenever `device->fp16`). **Both** are required» — [там же](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)

| env, 64-кадровое окно vs CPU | max abs | RMS |
|---|---:|---:|
| (default) | 3.229e-02 | 1.207e-03 |
| `GGML_VK_DISABLE_F16=1` | 3.229e-02 | 1.027e-03 |
| `GGML_VK_DISABLE_COOPMAT=1` | 3.854e-02 | 1.217e-03 |
| `GGML_VK_DISABLE_DOT2=1` | 3.229e-02 | 1.027e-03 |
| **обе F16 и COOPMAT** | **1.319e-04** | **4.259e-06** |

— [docs/vulkan_burst_investigation.md](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)

- Выигрыш по SNR от включения обеих (целые песни, VAE): `crooner_bigband_s1` 58.54 → **107.51 dB**; `death_metal_s2` 56.03 → **105.53 dB**; `alley_swing_s1` 64.30 → **111.42 dB**; 48-кадровый golden 69.42 → **117.13 dB**; на Intel Arc 59.65 → **102.73 dB** — [docs/vulkan_burst_investigation.md](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)
- Цена: «`crooner_bigband_s1` 8.40 s -> 8.68 s, `death_metal_s2` 12.42 s -> 12.85 s, `alley_swing_s1` 7.49 s -> 7.75 s (~3.5 %, still ~21x realtime). On the Arc it was slightly *faster* (16.64 s -> 15.82 s).» — [там же](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)
- Выставляются программой, а не пользователем: «`yue2-vae` sets both variables itself, **before `ggml_backend_load_all()`**, with `setenv(..., 0)` so an explicit value in the environment still wins. `--vk-f16-matmul` restores the old fast/lossy behaviour for comparisons.» — [там же](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)
- Читаются один раз, поэтому точность процессная: «ggml-vulkan reads these once, at device init, to fix matmul operand staging» / «ggml-vulkan fixes matmul operand staging at device init (`GGML_VK_DISABLE_F16`/`_COOPMAT`, read once), so **the VAE decodes at whatever precision the NAR is using** — fp16-staged by default.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Внутриграфового способа нет: «`ggml_mul_mat_set_prec(GGML_PREC_F32)` only selects the f32 *accumulator* … the operand staging is baked into which shader variant was compiled, and that is chosen from `device->fp16` at backend-init time.» — [там же](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)
- Автор считает это багом ggml: «this is arguably a ggml bug — an `F32 x F32` `MUL_MAT` silently losing ~10 bits of mantissa. It is invisible for LLM inference (weights are already quantized) and **lethal for a 40-layer audio VAE**.» — [там же](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)
- Отдельно измерено, что `GGML_VK_DISABLE_COOPMAT=1` **катастрофичен для скорости** там, где coopmat есть: «`GGML_VK_DISABLE_COOPMAT=1` on the best variant → 4.449 s/eval (**3.2× worse**). Coopmat is the whole f16 win.» — [src/STATUS_NAR_PERF.md §4](https://github.com/engival/yue2.cpp/blob/master/src/STATUS_NAR_PERF.md)

### Inferences

- **Выставлять эти переменные вручную на RX 580 не нужно и бессмысленно.** Обе работают через `device->fp16`/coopmat, а карта репортит `fp16: 0` и `matrix cores: none` — отключать нечего. Штраф в 3.2× за `DISABLE_COOPMAT` нам тоже не грозит по той же причине.
- **Следствие для рабочего процесса:** поскольку точность всего процесса фиксируется один раз, а `song` печатает `--vk-f16-matmul`, выглядит так, будто рендер идёт по «быстрому неточному» пути. На Polaris это надпись без последствий. Если нужна уверенность — сравнить `yue2 vae` на том же латенте с/без флага; при `fp16: 0` разница должна быть ровно 0 (бит-в-бит). **Это проверяемое предсказание, не измеренный факт.**

### Gaps

- В найденных документах нет явного утверждения автора «на устройстве без fp16 эти переменные не нужны» — вывод мой, из описания механизма.

---

## 4. Стадия NAR на CPU

### Takeaway

Единственная документированная цифра: короткий golden (`N = 130`) идёт на CPU **110.8 с против
11.2 с на Arc**, т.е. ~10× медленнее, и **обязателен `--weights f32`** — без него CPU-путь
теряет точность, потому что ggml на CPU округляет и активации. Для полноразмерной песни
таймингов CPU-NAR автор не публикует; экстраполяция даёт часы.

### Cited Findings

- «Short golden (N = 130) on the Arc: 0.341 s/step, total 11.2 s. CPU (`--weights f32`): **3.30 s/step, 110.8 s**; torch CPU f32 for the same thing was …» — [src/STATUS_NAR.md](https://github.com/engival/yue2.cpp/blob/master/src/STATUS_NAR.md)
- `--weights f32` обязателен именно на CPU: «Widen F16 weights at load. **Needed only on `--device cpu`**, where ggml's F16 `mul_mat` rounds the activations too.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Причина оформлена как отклонение от спеки: «**SPEC §4.3's "F16 stored, F32 activations" is not what ggml does on CPU**» (deviation 4) и «CPU bar is unreachable with F16 weights on CPU» — [src/STATUS_NAR.md](https://github.com/engival/yue2.cpp/blob/master/src/STATUS_NAR.md)
- Все приёмочные CPU-прогоны автора идут именно так: `--steps 32 --weights f32 … --device cpu` — [src/STATUS_NAR.md §8](https://github.com/engival/yue2.cpp/blob/master/src/STATUS_NAR.md)
- CPU-путь точен и воспроизводим: CPU VAE «is **bit-exact** with the torch reference (tiling included)»; «CPU is unchanged and still exact (48-frame golden **121.95 dB**)» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md); [docs/vulkan_burst_investigation.md](https://github.com/engival/yue2.cpp/blob/master/docs/vulkan_burst_investigation.md)
- Для сравнения, CPU-VAE на целой песне измерен: «164 s song: Vulkan 7900 XTX 7.5 s, Intel Arc B70 15 s, **CPU (i9-11900K) 157 s**. torch + MIOpen on the same AMD card: ~194 s.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Рекомендованный автором режим CPU-прогона, если иначе никак: «CPU model runs only if unavoidable: `--threads 4`, `nice -n 19`, q8_0, **a few hundred frames**, one at a time» — [SPEC_KEEP.md §6](https://github.com/engival/yue2.cpp/blob/master/SPEC_KEEP.md)
- «cpu path, default flags» — на CPU `pick_nar_flags` не подбирает ничего и сразу возвращается — [src/stage_song.cpp:238-243](https://github.com/engival/yue2.cpp/blob/master/src/stage_song.cpp)

### Inferences

- **Память на CPU растёт, а не падает.** `--weights f32` расширяет NAR-веса 2803 → ~5607 МиБ, и KV на CPU-пути f32 (224 КиБ/токен). Для 161-секундной песни (S = 10228) это ~2237 МиБ KV. Итого ~10–11 ГБ **системного** ОЗУ. Это и есть смысл CPU-пути: он переносит проблему из 8 ГБ VRAM в 32 ГБ RAM. **Оценка по формулам из §4.5 SPEC_NAR.**
- **Оценка времени (явно экстраполяция, не измерение).** Единственная точка — N = 130, где CPU в ~9.9× медленнее Arc. Arc на полной 164-секундной песне: 251.8 с (точный путь). Наивно 164-секундная песня на CPU ≈ **40–45 минут** при `--steps 32`, или ~20 минут при `--steps 16`. Но масштабирование почти наверняка хуже линейного: внимание O(N·S) растёт с N² , а у CPU нет той пропускной способности памяти; реалистичнее **1–3 часа**. Любая из этих цифр — **оценка**, автор полноразмерный CPU-NAR не замерял.
- Относительно GPU-прогона на RX 580 (702.7 с на 161 с звука) CPU-NAR будет **в разы медленнее**, т.е. CPU — это аварийный путь для случаев, когда песня физически не влезает в VRAM ни при каком `--context`, а не способ «сэкономить».
- Гибрид выглядит разумнее всего: AR на GPU (он дёшев по памяти, 1.0–1.5 ГиБ KV) → NAR на CPU → VAE на GPU (253 МиБ весов, 13× быстрее реального времени). Стадии вызываются отдельными подкомандами, так что это просто три команды. **Вывод, не цитата**; совместимость подтверждается тем, что `pesnya2b.sh` уже делал `nar` + `vae` отдельно.

### Gaps

- **Нет ни одного измерения CPU-NAR на полноразмерной песне** ни в README, ни в STATUS_NAR, ни в STATUS_NAR_PERF. Это главный пробел по этому вопросу.
- Неизвестно, какое число потоков оптимально и каков дефолт `--threads`.
- Неизвестно, работает ли CPU-NAR в режиме `yue2 song --cpu` целиком (строка `nar: cpu path, default flags` намекает, что да), но тогда и AR, и VAE уйдут на CPU, что по времени почти наверняка неприемлемо.

---

## 5. Длинные песни на маленькой карте: `--context`, sections, handover, base_take, semantic_keep, batch

### Takeaway

Главное и неожиданное: **`--context` в `yue2 nar` — это и есть штатный механизм порезать
длинную песню на части**, и он единственный, который реально снижает пик VRAM стадии NAR.
Все остальные перечисленные механизмы (`sections`, `handover`, `base_take`, `semantic_keep`,
`batch`) — это **AR-стадия и драматургия**, они **не уменьшают память NAR вообще**. Цена
`--context`: чанки склеиваются **простым `cat` без перекрытия и кроссфейда**, и автор прямо
пишет, что этот путь практически не протестирован.

### Cited Findings

**Механизм чанкинга NAR**
- «`size = min((context - len(prefix) - 3) // 2, CONTEXT)`; `ranges = [(a, min(a + size, T)) for a in range(0, T, size)]`» — [SPEC_NAR.md §1.1](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md). Локально формула подтверждена на всех 4 прогонах: `chunks: 1, size 11202 (prefix 2169, …)` = `(24576−2169−3)//2`; и так же 11848 при prefix 876, 11959 при prefix 654, 11277 при prefix 2018.
- Швы: «**No overlap. No crossfade. No carry-over of latents between chunks.** The ranges tile `[0, T)` with stride `size`; the last one is short.» и «Every chunk gets **the same text prefix** and **only its own codec slice**, followed by a single `MUSIC_END`. **Chunk `k > 0` does not see chunk `k−1`'s codec tokens or latents at all.**» — [SPEC_NAR.md §1.1](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- Склейка: «Stitching (`nar.py:261`) is `torch.cat(outputs, dim=0)` — **plain concatenation along the frame axis**.» — [там же](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- Шум не вносит различий: «The noise is drawn **once for the whole song** and then sliced. That is why a song that happens to fit in one chunk and the same song re-chunked produce different results **only through the AR context**, never through the noise.» — [там же](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- Степень протестированности: «The multi-chunk path is therefore **untested by the primary song** — the C++ agent must construct a synthetic small-`context` run (`--context 1200`, see §5) to exercise it.» и «Note that the latent for frames `[470, 512)` in this run will *not* match the single-chunk …» — [SPEC_NAR.md §1.1, §6](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- Единственный тест чанкинга — синтетический: «`context=1200`. That gives `size = (1200 − 256 − 3)//2 = 470` and two chunks … It is the **only** test that covers chunking; it is not optional.» — [SPEC_NAR.md §3.5/§6](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- Автор прямо называет `--context` крайней мерой: «Levers if a card is tighter: `--query-chunk 256`, `--ar yue2-ar-q8_0.gguf`, and **a smaller `--context` (which changes the *result*, so it is a last resort and must be recorded)**.» — [SPEC_NAR.md §4.5](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- Границы и валидация: `1 ≤ context ≤ 24576`; при слишком длинном префиксе — ошибка `prefix of %lld tokens leaves no acoustic context at --context %lld` — [src/stage_nar.cpp:829, 1019](https://github.com/engival/yue2.cpp/blob/master/src/stage_nar.cpp)
- Между чанками веса остаются загруженными, KV освобождается: «**Chunk loop**: for each `(a, b)` from `chunk_ranges`, build `ar_tokens`, run Phase A, run `2·steps` Phase-B evaluations, append `[b−a, 64]` to the output, **free the chunk's KV. Weights stay loaded across chunks.**» — [SPEC_NAR.md §4.4](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)
- Жёсткий лимит модели: «`CachedNAR.__init__` additionally enforces **`ar_length + nar_length ≤ 24576`**» — [SPEC_NAR.md §1.1](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md); `max_latent_frames 24576`, `max_position_embeddings 24576` — [SPEC_NAR.md §1](https://github.com/engival/yue2.cpp/blob/master/SPEC_NAR.md)

**`sections` — смена стиля внутри одной песни (AR-стадия)**
- Запись: `{ "section": "verse", "nth": 2, "style": "…" }`, плюс `lead_frames` и `against` — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- «`lead_frames` (default 35, `0..250`) moves the semantic swap that many frames *before* the section's bar line: the render runs ahead of the score clock by about a second, and the swap wants to land **in the breath before the phrase**.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- «a label the score never writes is **reported, not an error**: `sections.json` … records each entry with `reached`, its line number in `score.abc`, its bar, that bar's start in seconds and the frame it became» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- «Frames per bar come from the score's `M:` and `Q:` (**25 Hz**, so 4/4 at `Q:1/4=120` is 50 frames a bar)» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Ключевое ограничение по качеству: «**in the semantic phase the score decides who sings.** A vocal line moved an octave down … brought in a male singer at that bar on every seed tried, even with "female vocal" still in the tags … **Match the voice tag to the register the score actually writes**» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Дешёвый вариант без ветвления: «Left out, the entry is a plain swap: the new prefix is prefilled, the old sequence is dropped, and **the song still owns one KV stream** — so a plain-swap request decodes beside others at `--parallel > 1`, where `guidance` and an `against` do not.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Несовместимости: «`abc_template`, `cot: "off"`, a `guidance` block and a `cfg_scale` other than 1 are all errors beside it.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)

**`handover` + `base_take` — смена жанра через стыковку разных дублей**
- «What works every time is to render **one full take per style from the same score** and hand the song from one take to the next at a cut» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- «At each cut the incoming style's renderer is run over a forced history — **its own take up to a few seconds before the cut, then the last few seconds of the song so far** — and samples on from there. … **it recovers into its own style within a bar or two. Chains work (A→B→C→D→A).**» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- «`"seconds"` (default 5) is how much of the song so far the incoming renderer is shown. **5 s is a gradual blend** — the band changes first, the singer at the next natural entry. **1 s on a section boundary is a hard cut.** The range is **0.2–30**.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Расположение разреза: «`section` + `nth` … , `"frame": N` in the base take's own timeline, or `"at"` — … `78.6`, `"78.6"`, `"1:18.6"` or `"1:18"` (**25 frames = 1 s**, and no lead is subtracted). One of the three per entry … **Cuts must be strictly increasing**» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Рассинхрон дублей: «**Two takes of one score do not run at the same pace** — one leads the other by up to a couple of seconds, and the lead drifts over the song … `"offset"` is how many frames it runs ahead at the cut; the default `"auto"` measures it from the tokens (at the right lag two takes of one score share **2–3 % identical tokens over a 30 s window** and next to none at every other lag). When no lag stands out the measurement is not used: the leg is handed over at **offset 0** with a warning, and `handover.json` records `confident: false`» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- `base_take`: «`"base_take": "dir"` uses an earlier render as the base instead of rendering it, and supplies the score when the request has no `"abc"`. **Without it the engine renders the base take first, as `take_0`.**» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md). Без `handover` он ошибка: «`"base_take"` is the take a `"handover"` hands over from; without one there …» — [src/stage_ar.cpp:3659](https://github.com/engival/yue2.cpp/blob/master/src/stage_ar.cpp)
- Дубли переиспользуемы по отдельности: «`--artifacts DIR` saves every take the engine renders as an ordinary artifacts directory `DIR/take_<k>/`, so it can be **auditioned with `yue2 nar` + `yue2 vae` and reused later through `take`**.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Несовместимости `handover`: «Cannot be combined with `guidance`, `sections`, or `semantic_keep`, and **cannot run in a multi-song batch**.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md) (сводка README; ограничение подтверждается кодом `stage_ar.cpp:8172`)
- Требование к дублю через `take`: «its `score.abc` must be **byte-identical** to the base score, and its tags are read from its `request.json`» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)

**`semantic_keep` — продолжить понравившийся дубль с кадра N**
- «`"semantic_keep": { "file": "earlier/semantic.npy", "frames": 3400 }`»; «`frames`: N, the number of leading codes to keep. `1 <= N <= len(file)`. **Omitted = request error (no implicit "all")**.» — [SPEC_KEEP.md §2](https://github.com/engival/yue2.cpp/blob/master/SPEC_KEEP.md)
- Смысл: «"this render is the one I like; keep it up to the cut, change it from there". The semantic codes of the earlier render are **forced as history** instead of being sampled.» — [SPEC_KEEP.md §1](https://github.com/engival/yue2.cpp/blob/master/SPEC_KEEP.md)
- «Steps `0 .. N-1` are **not sampled**. The primary sequence is prefilled with `prefix + kept codes` (**chunked by the batch size like any long prefix**), `step = N`, and the first sampled token is step N.» — [SPEC_KEEP.md §3](https://github.com/engival/yue2.cpp/blob/master/SPEC_KEEP.md)
- Важно для памяти NAR: «`semantic.npy` written by the run = **kept codes + sampled codes**, so the artifact is complete and **the NAR needs nothing new**.» — [SPEC_KEEP.md §3](https://github.com/engival/yue2.cpp/blob/master/SPEC_KEEP.md)
- Обязателен `"abc"`: ошибка при «`semantic_keep` without `"abc"` (the codes belong to one score; a freshly written score would not match them)» — [SPEC_KEEP.md §2](https://github.com/engival/yue2.cpp/blob/master/SPEC_KEEP.md)
- Комбинируется с `sections`: «It combines with `semantic_keep` — "keep this take up to the second chorus, change the band from there" — and **an entry that lands inside the kept frames is a request error**» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)

**`yue2 batch`**
- «Only the AR stage is batched, and that is where the time is … The NAR and the VAE are already compute-bound, so **they run per song, in file order, after the whole AR is done and its context is freed** — **peak VRAM is `max(AR batch, one NAR)`, not the sum**.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- «`--parallel` costs KV cache: **112 KiB per token per sequence** … about **1.5 GiB per slot** at a full-length song's ~13.8k context, printed before anything is allocated. **4 is the default** because that is roughly where the AR batch stops being cheaper than the NAR peak.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Формат файла заданий: `[{ "request": "a/request.json", "out": "a.flac", "artifacts": "out/a", "seed": 831001 }, …]`; «`request` and `out` are required … **Paths are relative to the working directory, not to the JSON file.** Two jobs may not share an `out` or an `artifacts` path.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)

**Что пользователь уже сделал на практике (локально)**
- Упав на 320-секундном кавере, пользователь (а) попробовал `nar --query-chunk 512 --prefill-block 128 --kv-f16` отдельной подкомандой — **не помогло, упало на velocity graph**; (б) затем **сократил партитуру до ~60 с/~200 с** (`2b_kaver_60s.json`, `2c_kaver_60s_short.json`), и это сработало. Комментарий в скрипте: «Кавер по укороченной до ~60 с партитуре: меньше кадров -> меньше кэш -> влезает в 8 ГБ VRAM» — `pesnya{2b,3}.sh`, `pesnya2b.log`
- Доработка с места падения возможна, потому что AR-артефакты переиспользуются: `nar --artifacts art2` читает готовые `prefix.npy` + `semantic.npy` — `pesnya2b.sh`; «Reads `prefix.npy` + `semantic.npy` from the `yue2-ar` artifacts dir and writes `latent.npy`, exactly what `yue2-vae -i` takes.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)

### Inferences

- **`sections`, `handover`, `base_take`, `semantic_keep`, `batch` НЕ решают задачу памяти.** Все они живут в AR-стадии и в итоге производят **один** `semantic.npy` на всю песню, который NAR затем прогоняет целиком. Для `semantic_keep` это сказано прямо («the NAR needs nothing new»). `handover` даже **увеличивает** работу: он рендерит по полному дублю на каждый стиль. `batch` помогает только пропускной способности (пик = `max(AR batch, one NAR)`), а NAR-пик у него тот же.
- **Рабочий рецепт для песни длиннее ~4 минут на 8 ГБ** (вывод, собранный из цитат выше; на RX 580 не проверялся):
  1. `yue2 ar … --artifacts DIR` — AR дёшев (KV 1.0–1.5 ГиБ), целая песня проходит.
  2. `yue2 nar --artifacts DIR --context C …` — `C` напрямую задаёт пик: поскольку `S ≈ prefix + 2·size + 3 ≈ C`, получаем `kv ≈ 0.109·C МиБ` и `velocity ≈ 0.0859·(C−prefix)/2 МиБ`. Пример для упавшего прогона (7995 кадров, prefix 2018) при **`--context 12000`**: `size = (12000−2018−3)//2 = 4989` → 2 чанка; у первого `ar_length = 7008`, `N = 4991`, `S = 11999` → `kv ≈ 1312 МиБ + маска`, `velocity = 429 МиБ`, итого **≈ 6.8 ГиБ** — то есть примерно как успешный 204-секундный прогон. **Расчёт по проверенным формулам, не измерение.**
  3. `yue2 vae -i DIR/latent.npy -o out.flac` — 253 МиБ весов, памяти не проблема.
- **Шов будет, и он не кроссфейдится.** Чанк `k>0` не видит ни кодов, ни латентов предыдущего, склейка — голый `cat`. Что смягчает: (а) шум нарезается из одного общего розыгрыша, так что по шуму разрыва нет; (б) оба чанка получают **один и тот же текстовый префикс**, т.е. стиль/тембр заданы одинаково; (в) семантические коды от AR непрерывны через границу — рвётся только акустический контекст NAR. Поэтому разрыв скорее «смена пространства/реверберации», чем щелчок. **Это предсказание по механизму; ни одного прослушивания многочанковой склейки в репозитории нет.**
- **Ставить границу чанка осмысленно.** `size` считается из `context` и `prefix`, а не задаётся в кадрах, но его можно подогнать: при известном `prefix` взять `C = 2·желаемый_size + prefix + 3`. Выбрав `size` так, чтобы граница легла на границу секции (её точный кадр печатается в `sections.json` — «its bar, that bar's start in seconds and the frame it became»), шов попадёт в естественную паузу. **Вывод, не документировано.**
- **Альтернатива «склеить две независимые песни».** `handover` + `base_take` + `take` позволяют отрендерить дубли по отдельности (каждый — короткий, влезает) и переиспользовать их, но стык там делается **в AR-стадии** (forced history), после чего NAR всё равно гонит итоговую песню одним куском. Так что для памяти это не выход; зато это **единственный** документированный способ получить бесшовный стык на слух («recovers into its own style within a bar or two»).
- **Полностью внешняя склейка** (отрендерить две короткие песни и соединить в редакторе) в репозитории не описана и не поддержана: ни `--frames` (он режет только с начала), ни `nar` не умеют «кадры с X по Y». Технически нарезка `semantic.npy` вручную дала бы ровно то же, что `--context`, но без общего розыгрыша шума — то есть хуже. **Вывод.**

### Gaps

- **Нет ни одного отчёта о прослушивании многочанкового NAR-рендера** (`--context` < 24576 на реальной песне). Автор сам говорит, что путь покрыт одним синтетическим тестом на 2 чанка по 470 кадров. Насколько слышен шов — неизвестно, и это главный риск рецепта выше.
- Не нашёл способа задать границы чанков напрямую в кадрах или по секциям — только косвенно через `--context`.
- `yue2 song` не принимает `--context`, так что многочанковый рендер требует ручного разбиения на три подкоманды; документированного «одной командой» варианта для слабой карты нет.
- Нет данных, сколько именно теряется (в дБ или на слух) при `--steps 8` вместо 16 или 32 — автор говорит только «the NAR's time scales with it».

---

## 6. YuE2 / llama.cpp Vulkan на AMD Polaris (gfx803, RX 570/580)

### Takeaway

Автор yue2.cpp на Polaris **не тестировал и не заявляет поддержку**: протестированы только
RX 7900 XTX (RADV) и Intel Arc Pro B70 (ANV). При этом локальные логи пользователя доказывают,
что **на RX 580 8 ГБ под Windows (MSYS2 MinGW64 + проприетарный драйвер AMD) оно работает
и выдаёт готовые FLAC** — это, судя по отсутствию публичных упоминаний, первый такой случай.
Единственное, что реально ломается, — нехватка VRAM на длинных песнях.

### Cited Findings

**Что заявляет автор**
- Протестированное окружение: «Slackware64-current with an AMD Radeon RX 7900 XTX (RADV) and an Intel Arc Pro B70 (ANV), both through Vulkan»; не тестировано: «NVIDIA, Windows, macOS, or non-Vulkan backends» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Выбор флагов — по **имени** устройства, с фоллбэком: «`--gpu 0|1` picks the Vulkan device and with it the NAR's flags (AMD `--flash-attn`, Intel one untiled query chunk — **by device *name***, and falling back to the default tiling on songs whose score buffer would not fit)» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md). В коде это `card.find("Intel") != npos` → иначе `flash_attn = true` — [src/stage_song.cpp:235-274](https://github.com/engival/yue2.cpp/blob/master/src/stage_song.cpp). То есть **Polaris получает профиль 7900 XTX просто потому, что он не Intel.**
- Первый запуск дорогой: «The first Vulkan run of the 3B spends **~16 min compiling RADV pipelines**; later runs start in under a second.» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Фоллбэка на CPU нет: «never falls back to the CPU … a missing Vulkan device is an error» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)
- Эталон скорости на поддерживаемом железе: «Arc B70 renders 340 s of audio in 200 s; the 7900 XTX is about 1.7× as fast» — [README.md](https://github.com/engival/yue2.cpp/blob/master/README.md)

**Что реально происходит на RX 580 (измерено локально)**
- Устройство опознаётся, бэкенд поднимается: `ggml_vulkan: Found 1 Vulkan devices: 0 = Radeon RX 580 Series (AMD proprietary driver) | uma: 0 | fp16: 0 | bf16: 0 | fp4: 0 | warp size: 64 | shared memory: 32768 | int dot: 0 | matrix cores: none` — `pesnya2b.log`
- Все три стадии работают, 3 песни из 4 дорендерены до FLAC (48.5 с, 161.1 с, 204.3 с) — `pesnya{1,3,4}.log`
- Единственный отказ — OOM, и он диагностичен: `ggml_vulkan: Device memory allocation of size 720625664 failed. / vk::Device::allocateMemory: ErrorOutOfDeviceMemory / ggml_gallocr_reserve_n_impl: failed to allocate Vulkan0 buffer of size 720625664 / error: failed to allocate the velocity graph` — `pesnya2b.log`
- Сборка: Windows / MSYS2 MinGW64, Vulkan SDK 1.3.296.0, `cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON`, с явным `-DSPIRV-Headers_DIR="$SDK/Lib/cmake"`, т.к. «SPIRV-Headers лежит в Vulkan SDK (Lib/cmake), но CMake его сам не находит» — `sborka.sh`
- Безвредное предупреждение на каждом запуске: `load: control-looking token: 128247 '</s>' was not control-type; this is probably a bug in the model. its type will be overridden` — `pesnya{1,3,4}.log`

**Общие сообщества о llama.cpp/Vulkan на gfx803** (не про YuE2)
- Vulkan — рабочий путь там, где ROCm не поддержан: ROCm официально не поддерживает gfx803 (RX 580), а Vulkan-бэкенд работает — [RX 580 Local AI — Complete Stack](https://huggingface.co/aivisionslab/ai-local-rx580-stack)
- Замер ускорения: Gemma-3n-E4B (6.9B) на RX 580 8 ГБ, Ubuntu 22.04.5 — 188.47 с на CPU → **44.74 с на Vulkan (4.21×)** — [RX 580 Local AI — Complete Stack](https://huggingface.co/aivisionslab/ai-local-rx580-stack)
- Сообщается о **24.56 ток/с** в январе 2025 как о первой валидации LLM через Vulkan на RX 580 (первоисточник — пост на Medium; **открыть и проверить постановку теста не удалось**) — [VulkanIlm](https://pypi.org/project/vulkan-ilm/)
- Накладные расходы Vulkan против нативного бэкенда оцениваются в 10–20 % (не специфично для RX 580) — [руководство по сборке llama.cpp с Vulkan](https://bestllmfor.com/guide/compiler-llama-cpp-vulkan/)
- 8 ГБ на этой карте упираются в потолок быстро: докер-конфигурация сообщает о потреблении **8104 МиБ из 8147 МиБ** — [RX 580 Local AI — Complete Stack](https://huggingface.co/aivisionslab/ai-local-rx580-stack)
- Есть отдельный форк специально под эту карту — [llama-cpp-rx580](https://github.com/peterjdolan/llama-cpp-rx580); и обёртка над Vulkan-путём — [VulkanIlm](https://gh.nn.ci/Talnz007/VulkanIlm)
- Vulkan-путь подтверждён и на Mesa RADV (Ubuntu 22.04, встроенный amdgpu) — [руководство по развёртыванию](https://gitcode.csdn.net/69cdc5980a2f6a37c59c6c2b.html)

### Inferences

- **Профиль флагов для Polaris выбран не по возможностям, а по отсутствию строки «Intel» в имени.** `pick_nar_flags` ставит `--flash-attn` и `--vk-f16-matmul` всем не-Intel устройствам. Для 7900 XTX это измеренный оптимум; для карты с `fp16: 0, matrix cores: none` это выбор наугад. Это **конкретное место, где стоит сделать ручной A/B** (`nar --flash-attn` vs `nar --query-chunk 1024/8192`) — автоподбор здесь ничего не знает о Polaris.
- RX 580 примерно **в 7 раз медленнее 7900 XTX на AR** (28 vs ~200 ток/с) и примерно **в 13 раз медленнее на NAR** (21.1 vs 1.59 с/шаг при 16 шагах против 0.79 с/eval у XTX — сопоставляя с/eval: 21.1 vs 0.79 ≈ 27×, но у XTX было 32 шага; при сопоставимых условиях разрыв порядка 13–27×). **Оценка**, разные конфигурации шагов делают сравнение приблизительным.
- Стоит ожидать те самые ~16 минут компиляции пайплайнов на первом запуске (автор измерял на RADV; на проприетарном драйвере AMD под Windows величина неизвестна). В локальных логах эта фаза не видна отдельной строкой — вероятно, уже была прогрета до `pesnya1`. **Оценка.**
- Отсутствие fp16/coopmat/int-dot означает, что **все «быстрые» ветки ggml-vulkan на этой карте недоступны**, и по качеству мы бесплатно получаем точный путь (раздел 2/3), а по скорости — худший случай. Это внутренне согласованная картина: 4.4× медленнее реального времени на NAR при «точной» арифметике неплохо согласуется с 252 с (точный путь Arc) × фактор железа.

### Gaps

- **Ни одного публичного отчёта о YuE2 или yue2.cpp на RX 580/Polaris найти не удалось** — ни в issues/releases репозитория (0 звёзд, обсуждений нет), ни в вебе. Локальные логи пользователя — единственный известный мне источник данных.
- **Нет сообществных отчётов о YuE2 на 8-гигабайтных картах вообще** (ни на Polaris, ни на RDNA, ни на NVIDIA): поиск по сообществу дал только llama.cpp-материалы про LLM, не про YuE2.
- Нет сравнения RADV vs проприетарного драйвера AMD для gfx803 под современным llama.cpp — в найденных источниках это отмечено как пробел.
- Нет данных, работает ли `ggml_flash_attn_ext` на Polaris корректно и быстро (у автора измерения только для устройств с coopmat).
