<div align="center">
  <img src="assets/banner.svg" alt="SPORTDATA-19 - хоккей, приоритезация турниров" width="100%">
</div>

<p align="center">
  <img alt="task" src="https://img.shields.io/badge/task-SPORTDATA--19-2F5597?style=for-the-badge">
  <img alt="sport" src="https://img.shields.io/badge/sport-hockey-0b6e99?style=for-the-badge">
  <img alt="source" src="https://img.shields.io/badge/data-SofaScore%20API-EF3E42?style=for-the-badge">
  <img alt="status" src="https://img.shields.io/badge/status-in%20review-yellow?style=for-the-badge">
</p>

<p align="center">
  <img alt="python" src="https://img.shields.io/badge/python-3.9%2B-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54">
  <img alt="csv" src="https://img.shields.io/badge/output-CSV-2b6cb0?style=for-the-badge&logo=files&logoColor=white">
  <img alt="xlsx" src="https://img.shields.io/badge/output-XLSX-1d6f42?style=for-the-badge&logo=microsoftexcel&logoColor=white">
  <img alt="git" src="https://img.shields.io/badge/git-ready-F05032?style=for-the-badge&logo=git&logoColor=white">
</p>

<p align="center">
  <img alt="rows" src="https://img.shields.io/badge/rows%20in%20file-81-brightgreen?style=flat-square">
  <img alt="matched" src="https://img.shields.io/badge/matched-81%2F83%20(97.6%25)-blue?style=flat-square">
  <img alt="zero" src="https://img.shields.io/badge/zero%20priority-72-lightgrey?style=flat-square">
  <img alt="requests" src="https://img.shields.io/badge/api%20requests-62-blueviolet?style=flat-square">
  <img alt="not found" src="https://img.shields.io/badge/not%20found-2-orange?style=flat-square">
</p>

> [!NOTE]
> **Коротко.** Моя работа по задаче **SPORTDATA-19** в трекере. Собрал таблицу, по которой
> в базу заливают номера приоритетов хоккейных лиг - что грузить первым, что последним.
> Базу **не менял**, только читал. Ниже - что получилось, как считал и где накосячил.

## Содержание
- [Статус работы](#статус-работы)
- [Что получилось](#что-получилось)
- [Как выглядят номера](#как-выглядят-номера)
- [Путь данных](#путь-данных)
- [Как я это делал](#как-я-это-делал)
- [Грабли](#грабли)
- [Структура](#структура)
- [Запуск](#запуск)
- [Что осталось](#что-осталось)
- [FAQ](#faq)

## Статус работы
| Что | Состояние |
|---|---|
| Задача в трекере | **На ревью** - сдал 27.11.2026 |
| Файл `sportdata-19.xlsx` | приложен к карточке |
| Комментарий с итогом | опубликован 27.11.2026 |
| Данные собраны | 62 запроса: 51 дата сетки + 11 отдельных дат |
| Расчёт | 81 из 83 id сопоставлено (97,6%) |
| Сверка с агентом проекта | сошлось построчно |
| Открытые вопросы к базе | ЧМ (id 3), две строки-стадии, дубли строк |
**Где сейчас:** расчёт закончен, файл загрузки готов, задача висит на ревью.
Всё, что осталось - не правки в расчёте, а вопросы к наполнению справочника:

1. **Чемпионат мира** (`IIHF World Championship`, id 3, номер **2**) в файл не попал:
   в SofaScore он есть и номер снят, но в выгрузке базы для него нет строки. Пока лежит
   в [`out/sofa-only.csv`](out/sofa-only.csv). Как только строку добавят - турнир
   войдёт в расчёт сам, без пересборки.
2. **Две строки-стадии** (`Olympic Games, Group B`, `Salei Cup, Knockout Stage`) -
   по исходным матчам это стадии внутри 272 и 17091, ждут решения: заводить отдельно
   или нет.
3. **Дубли в базе** - одна строка с id, вторая без. В своём расчёте я их убрал,
   в самой базе они остались.

_Состояние на 27.11.2026, после сдачи задачи._

## Что получилось
**Файл для загрузки - [`out/load-priority.csv`](out/load-priority.csv)**: 81 строка,
колонки `sport, tournament_id, name_en, priority, priority_source` - ровно как в задании.
Рядом [`out/sportdata-19.xlsx`](out/sportdata-19.xlsx) - то же плюс листы со сводкой.

| Номер | Лига | id |
|---:|---|---:|
| **30** | Olympic Games | 272 |
| **26** | Olympic Games Women | 273 |
| **20** | NHL | 234 |
| **17** | KHL | 268 |
| **15** | DEL | 225 |
| **12** | SHL | 261 |
| **9** | Liiga | 134 |
| **7** | Extraliga | 237 |
| **3** | NHL Preseason | 957 |
<details>
<summary><strong>Все цифры (развернуть)</strong></summary>

| Показатель | Значение |
|---|---|
| Запросов к SofaScore | 62 (51 дата сетки + 11 отдельных дат) |
| Записей в JSON | 1776, битых файлов 0 |
| Лиг собрано из API | 94 |
| Уникальных `tournament_id` в базе | 83 |
| Сопоставлено с API | **81 (97,6%)** |
| Из них с номером > 0 | 9 |
| Не нашлись вообще | 2 - Hokiliiga (29650), IHL (28886) → 0 |
| Есть в API, нет в базе | 13 (в загрузку не идут) |
| Строк без id в базе | 2 (это стадии, не турниры) |
</details>

## Как выглядят номера
<div align="center">
  <img src="assets/chart-priorities.svg" alt="График приоритетов" width="100%">
</div>

Шкала короткая (максимум 30) - это нормально, у хоккея она своя. Шкала 1-800 из
футбольного файла сюда не применяется, там номеров было у 121 лиги из 4656.

## Путь данных
<div align="center">
  <img src="assets/pipeline.svg" alt="Путь данных: API → JSON → sofa.csv → join → load-priority" width="100%">
</div>

<details>
<summary><strong>Почему id вообще сравнимы с базой</strong></summary>

`uniqueTournament.id` в SofaScore = `tournament_id` нашего поставщика. Поэтому склейка
идёт по id, а не по названиям.

Осторожно: в объекте `tournament` есть ещё `tournament.id` - это внутренний id записи
(у AHL это 2768 при `uniqueTournament.id` = 844). Если взять его, с базой не сойдётся
ничего.

</details>

<details>
<summary><strong>Как считается priority_seen</strong></summary>

Номер у лиги может меняться по дням (NHL 20 и 19, KHL 17 и 16). По инструкции беру
**больший**, а остальные пишу в `priority_seen` через запятую.

Нули туда не пишу - иначе получается `0,0,0,0`. Только ненулевые альтернативы.

</details>

## Как я это делал
1. **Попросил выгрузку базы.** Агент проекта сделал csv по хоккею
   (`sport, tournament_id, name_en, name_ru`) - 98 строк.
2. **Скачал JSON из SofaScore.** Только через API, страницы сайта не обходил: там тот же
   список, только медленнее. Тут и начались приключения - см. грабли.
3. **Даты.** Первая суббота, первое воскресенье, первый вторник и первая среда каждого
   месяца с декабря 2025 по ноябрь 2026, плюс третья суббота июня-августа. Ровно 51 дата.
4. **Догрёб пропуски.** Сетка «первых выходных месяца» не видит короткие турниры:
   Олимпиаду (февраль), чемпионат мира (середина мая) и три дивизиона U20.
   Их докачивал отдельными датами, которые подсказал агент.
5. **Собрал [`out/sofa.csv`](out/sofa.csv).** Одна строка на id.
6. **Сверка с агентом.** Он собрал те же три файла у себя - совпало построчно
   (78 / 5 / 13). После докачки U20 стало 81 / 2 / 13.

## Грабли
| Проблема | Как решил |
|---|---|
| `403 challenge` при заходе на `/api/...` | Сначала открыть сам сайт и дать ему прогреться, потом запрашивать адреса |
| `403 Forbidden` после серии запросов | Пауза 2 с между запросами, перерыв 10 минут после 40 файлов, на 403 - стоп до завтра |
| В выгрузке базы дубли: одна строка с id, вторая без | Убрал дубли в своём расчёте, в базе они остались (отдельная задача) |
| `source_tournaments` неполный - 7 записей | id остальных лежат в матчах (`source_events`), оттуда привязал 14 турниров |
| Номер лиги меняется по дням | Беру максимум, остальные - в `priority_seen` |
| В задаче лежит `диапазоны-приоритета-футбол.md` | К хоккею не применяю: в файле прямо сказано, что он только про футбол |
| Браузер сохранил файл как `1.json` | Переименовываю по шаблону `ice-hockey-ГГГГ-ММ-ДД-page-N.json` |
| `bash make-commits.sh` падал | На этой машине `bash` - это WSL, а не Git Bash |
## Структура
```
db.csv                    выгрузка базы, как её дал агент (не менял)
db_v2.csv                 рабочая: дубли убраны, id привязаны
common.py                 даты, адреса, чтение csv/xlsx
build_sofa.py             JSON -> out/sofa.csv
join_db.py                база + sofa -> три файла + xlsx
check_downloads.py        что скачано / что качать дальше
merge_provider_ids.py     вливает id от агента в копию базы
suggest_ids.py            подсказки id по названиям
compare_agent_files.py    сверка моих файлов с файлами агента
dates.txt, urls.txt       51 дата и готовые адреса
browser-fetch-*.js        5 сниппетов для консоли браузера
run_*.cmd                 то же самое в один клик
assets/                   баннер, график, схема
docs/                     два файла из задачи
out/                      результаты: csv, xlsx, сводка
samples/                  демо-данные для проверки скриптов
```

## Запуск
```bash
pip install -r requirements.txt
```

```bash
python check_downloads.py                                  # что скачано и что дальше
python build_sofa.py                                       # JSON -> out/sofa.csv
python join_db.py --db db_v2.csv --sofa out/sofa.csv        # три файла + xlsx
```

Скачивание - **руками в браузере**, скриптом не получится (403). Открыть
`sofascore.com` → `F12` → консоль → вставить содержимое
[`browser-fetch-first-wave.js`](browser-fetch-first-wave.js) → Enter. Файлы падают
в «Загрузки», потом положить их в `json/`.

<details>
<summary><strong>Проверка на демо-данных</strong></summary>

```bash
python check_downloads.py --json-dir samples/json
python build_sofa.py --json-dir samples/json --out-dir samples/_out
python join_db.py --db samples/db.csv --sofa samples/_out/sofa.csv --out-dir samples/_out
```

Должно выйти: `KHL 620` (в `priority_seen` 613 и 615), `NHL 700`, `SHL 540`,
`Liiga 500`; `Mestis` уходит в `not-seen`, битый файл помечается как `Forbidden`.

</details>

## Что осталось
- [ ] **Чемпионат мира** (`IIHF World Championship`, id 3, номер 2) - в API он есть,
      я его нашёл и номер снял, но в выгрузке базы для него нет строки. Пока лежит
      в [`out/sofa-only.csv`](out/sofa-only.csv). Нужно добавить строку в справочник -
      тогда турнир войдёт в файл сам.
- [ ] **Две строки без id** - `Olympic Games, Group B` и `Salei Cup, Knockout Stage`.
      По исходным матчам это стадии внутри Olympic Games (272) и Salei Cup (17091).
- [x] ~~Три дивизиона U20 не находились~~ → нашлись на дате `2026-01-24`, номер 0.
- [x] ~~Расхождение с агентом (78/5/13)~~ → это была старая выгрузка базы, сошлось.

## FAQ
<details>
<summary><strong>Почему у большинства лиг номер 0?</strong></summary>

Так устроен SofaScore: номер получают только верхние лиги. В футбольной выгрузке
из 4656 лиг номер был у 121. У хоккея - у 9 из 83. Это не ошибка расчёта.

</details>

<details>
<summary><strong>Почему в файле 81 строка, а турниров в базе 83?</strong></summary>

Две строки - `Olympic Games, Group B` и `Salei Cup, Knockout Stage` - это стадии,
у них нет своего `tournament_id`, сопоставлять нечего. Плюс два турнира (Hokiliiga
и IHL) в API не нашлись, им по правилу 0.

</details>

<details>
<summary><strong>Почему нельзя было скачать скриптом?</strong></summary>

SofaScore режет запросы без браузерной сессии: сначала `403 challenge`, потом
`403 Forbidden`. Поэтому качал через консоль браузера - она ходит с теми же cookies,
что и сам сайт. Паузы и перерывы - чтобы не получить блокировку по IP.

</details>

<details>
<summary><strong>Что делать, если надо повторить для другого вида спорта?</strong></summary>

Поменять `SPORT` в [`common.py`](common.py) на нужное слово (`football`, `tennis`,
`basketball`, `volleyball`, `table-tennis`, `esports`) и прогнать те же три команды.
Даты сетки те же.

</details>

---

<p align="center">
  <sub>Делал ночью, пока не закрылся трекер · Python + браузер + паузы по 2 секунды · 62 запроса</sub>
</p>

<p align="center">
  <a href="out/load-priority.csv"><img alt="download" src="https://img.shields.io/badge/%D1%81%D0%BA%D0%B0%D1%87%D0%B0%D1%82%D1%8C-load--priority.csv-brightgreen?style=for-the-badge"></a>
</p>
