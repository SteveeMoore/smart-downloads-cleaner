# Smart Downloads Cleaner (sdc)

CLI-утилита для уборки папки Downloads:
- сортирует файлы по типам
- архивирует старые элементы
- находит дубликаты файлов по содержимому
- сохраняет отчёт

## Важное правило (безопасность)
**Папки в корне Downloads считаются “проектами”.**
Инструмент:
- НЕ заходит внутрь этих папок для сортировки
- НЕ дедуплицирует папки (никогда)
- может архивировать папки целиком (опционально)

Архивы (.zip/.rar/.7z/…) рассматриваются как обычные файлы — содержимое не анализируется.

---

## Установка

```bash
git clone https://github.com/<you>/smart-downloads-cleaner.git
cd smart-downloads-cleaner
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Быстрый старт
### Запуск с конфигом
```bash
python -m sdc.cli --config sample_config.yaml
```
### Dry-run (ничего не менять)
```bash
python -m sdc.cli --config sample_config.yaml --dry-run
```

---

## Режимы
### Только сортировка файлов (top-level)
```bash
python -m sdc.cli --config sample_config.yaml --mode organize
```
### Только архивация старого
```bash
python -m sdc.cli --config sample_config.yaml --mode archive --older-than-days 14
```
### Архивировать файлы, но НЕ архивировать папки-проекты
```bash
python -m sdc.cli --config sample_config.yaml --mode archive --no-archive-dirs
```
### Только поиск дубликатов (по содержимому)
```bash
# По умолчанию: переносит ВСЁ из групп дублей
python -m sdc.cli --config sample_config.yaml --mode dedupe

# Оставить newest, остальные в Duplicates
python -m sdc.cli --config sample_config.yaml --mode dedupe --keep-strategy newest

# Оставить oldest
python -m sdc.cli --config sample_config.yaml --mode dedupe --keep-strategy oldest

```
По умолчанию **все файлы из группы дубликатов** переносятся в `Duplicates/`.\
Ни один файл из группы не остаётся в исходной папке.

### Удалять дубликаты вместо переноса (ВНИМАНИЕ!)
Сначала всегда пробуйте `--dry-run`.
```bash
python -m sdc.cli --config sample_config.yaml --mode dedupe --duplicates-action delete --dry-run
```

---

## Отчёт
После выполнения создаётся отчёт в:\
`Downloads/Reports/report_YYYYMMDD_HHMMSS.md`

Можно поменять формат на `json` в `sample_config.yaml`.

---

## Автозапуск раз в неделю
### Linux/macOS (cron)
```bash
crontab -e
0 10 * * 0 /path/to/.venv/bin/python -m sdc.cli --config /path/to/config.yaml >> /path/to/sdc.log 2>&1
```
### Windows (Task Scheduler)
- Create Basic Task → Weekly
- Action: Start a program
- Program: python.exe
- Arguments: -m sdc.cli --config C:/path/config.yaml