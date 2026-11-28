# База 260 треков для независимой проверки (компактная версия, 28.11.2026)

Начать с `ZADANIE_DLYA_PROVERYAYUSHCHEGO.md` — описание данных, приборов, известных ошибок и задачи проверки.

- `kartochki_260_kompakt_chast1.jsonl`, `kartochki_260_kompakt_chast2.jsonl` — карточки треков, по строке на трек (файл разбит на две части по целым трекам из-за ограничения GitHub на размер; вместе = `kartochki_260_kompakt.jsonl` из архива).
- `kontekst/` — отчёты, описание вкуса, код приборов, промпты и партитуры островов.
- `zhurnal_obshchij.jsonl`, `prompty_bez_treka.jsonl`, `dublikaty.json`, `pokrytie.tsv`, `skripty/`.
- `baza_260_kompakt.zip` — то же самое одним архивом.

## Полная база SQLite (977 МБ)
`polnaya_baza/` — `baza_260.sqlite`, сжатая в zip и разрезанная на две части (`.part1`, `.part2`, по 61.5 МБ).
Как склеить, проверить и открыть — `polnaya_baza/KAK_SOEDINIT.md`.
