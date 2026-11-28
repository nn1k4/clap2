# Как собрать полную базу baza_260.sqlite из двух частей

Полная база (977 МБ) сжата в `baza_260.sqlite.zip` (123 МБ) и разрезана побайтно на две части по 61.5 МБ:
`baza_260.sqlite.zip.part1` и `baza_260.sqlite.zip.part2`. Части нужно склеить **строго по порядку: сначала part1, потом part2**, затем распаковать zip.

## Linux / macOS
```bash
cat baza_260.sqlite.zip.part1 baza_260.sqlite.zip.part2 > baza_260.sqlite.zip
sha256sum -c SHA256SUMS.txt --ignore-missing   # macOS: shasum -a 256 -c SHA256SUMS.txt
unzip baza_260.sqlite.zip                      # → baza_260.sqlite
```

## Windows (cmd)
```bat
copy /b baza_260.sqlite.zip.part1 + baza_260.sqlite.zip.part2 baza_260.sqlite.zip
certutil -hashfile baza_260.sqlite.zip SHA256
tar -xf baza_260.sqlite.zip
```
(PowerShell: `Expand-Archive baza_260.sqlite.zip .`)

## Python (любая система)
```python
import hashlib, zipfile
with open('baza_260.sqlite.zip', 'wb') as out:
    for p in ('baza_260.sqlite.zip.part1', 'baza_260.sqlite.zip.part2'):
        out.write(open(p, 'rb').read())
print(hashlib.sha256(open('baza_260.sqlite.zip', 'rb').read()).hexdigest())
zipfile.ZipFile('baza_260.sqlite.zip').extractall('.')
```

## Проверка
Контрольные суммы SHA-256 — в `SHA256SUMS.txt`:
- склеенный `baza_260.sqlite.zip` → `0ec0838f53277f6735ea58381f8e645b37490721de03e9443b9e7645a9face93`
- распакованный `baza_260.sqlite` → `fad6c1cf4777520907e9e7fe4831fc1404124945be664ee0f7980b448229c8eb`

Если сумма не совпадает — часть скачалась не полностью или склеена в неверном порядке.

## Открыть
```python
import sqlite3
con = sqlite3.connect('baza_260.sqlite')
print(con.execute("select name from sqlite_master where type='table'").fetchall())
print(con.execute("select text from readme").fetchone()[0][:2000])   # описание схемы и задания
```
Таблицы: treki, fajly, priznaki, noty, midi_slogi, slova, zhurnal, zhurnal_treki, prompty, zamechaniya_laimis, kontekst, dublikaty, clap_okna, readme.
Схема и примеры запросов — в `ZADANIE_DLYA_PROVERYAYUSHCHEGO.md` (корень репозитория) и в таблице `readme`.
