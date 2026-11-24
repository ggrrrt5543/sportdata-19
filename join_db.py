# -*- coding: utf-8 -*-
"""Склейка: db.csv (турниры из базы) + sofa.csv (номера SofaScore) -> три файла.

  load-priority.csv  - совпавшие по tournament_id (единственный файл для записи в базу)
  not-seen.csv       - турниры базы, которых не было в собранных датах
  sofa-only.csv      - лиги SofaScore, которых нет в базе

Плюс summary.txt и (если есть openpyxl) sportdata-19.xlsx.

Запуск:  python join_db.py --db db.csv --sofa out\\sofa.csv
"""
from __future__ import annotations

import argparse
import os

import common as C


def load_db(path: str) -> tuple[list[dict], list[dict], list[str]]:
    """Читает выгрузку базы и приводит колонки к sport/tournament_id/name_en/name_ru."""
    header, rows = C.read_table(path)
    col_id = C.pick_column(header, "tournament_id", "tournament id", "id", "external_id")
    col_en = C.pick_column(header, "name_en", "name en", "english_name", "en")
    col_ru = C.pick_column(header, "name_ru", "name ru", "russian_name", "ru")
    col_sport = C.pick_column(header, "sport", "sport_slug")

    problems: list[str] = []
    if not col_id:
        problems.append(f"в db.csv нет колонки с id турнира. Колонки: {header}")
        return [], [], problems
    if not col_en and not col_ru:
        problems.append(f"в db.csv нет ни name_en, ни name_ru. Колонки: {header}")

    out: list[dict] = []
    no_id: list[dict] = []
    seen: dict[str, int] = {}
    for row in rows:
        sport = (str(row.get(col_sport)).strip() if col_sport else "") or C.SPORT
        name_en = str(row.get(col_en) or "").strip() if col_en else ""
        name_ru = str(row.get(col_ru) or "").strip() if col_ru else ""

        tournament_id = C.as_id(row.get(col_id))
        if not tournament_id:
            no_id.append({"sport": sport, "name_en": name_en, "name_ru": name_ru})
            continue
        if tournament_id in seen:
            seen[tournament_id] += 1
            continue
        seen[tournament_id] = 1
        out.append({"sport": sport, "tournament_id": tournament_id,
                    "name_en": name_en, "name_ru": name_ru})

    duplicates = {key: amount for key, amount in seen.items() if amount > 1}
    if duplicates:
        problems.append(f"в db.csv {len(duplicates)} id повторяются (взял первое вхождение)")
    if no_id:
        problems.append(
            f"в db.csv {len(no_id)} строк без tournament_id - их нельзя сопоставить с SofaScore")
    return out, no_id, problems


def load_sofa(path: str) -> tuple[dict, list[str]]:
    header, rows = C.read_table(path)
    col_id = C.pick_column(header, "tournament_id", "id")
    col_name = C.pick_column(header, "name", "name_en")
    col_prio = C.pick_column(header, "priority")
    col_seen = C.pick_column(header, "priority_seen")
    col_ru = C.pick_column(header, "name_ru_sofa", "name_ru")
    problems: list[str] = []
    if not col_id or not col_prio:
        problems.append(f"в sofa.csv нет колонок tournament_id/priority. Колонки: {header}")
        return {}, problems

    out: dict[str, dict] = {}
    for row in rows:
        tournament_id = C.as_id(row.get(col_id))
        if not tournament_id:
            continue
        out[tournament_id] = {
            "name": str(row.get(col_name) or "").strip() if col_name else "",
            "name_ru": str(row.get(col_ru) or "").strip() if col_ru else "",
            "priority": C.as_number(row.get(col_prio)),
            "seen": str(row.get(col_seen) or "").strip() if col_seen else "",
        }
    return out, problems


def write_xlsx(path: str, load_rows: list[list], not_seen: list[list],
               sofa_only: list[list], final_rows: list[list],
               summary: list[tuple[str, str]]) -> bool:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        return False

    head_font = Font(bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="2F5597")
    zero_fill = PatternFill("solid", fgColor="FFF2CC")

    book = Workbook()

    sheet = book.active
    sheet.title = "Сводка"
    sheet.append(["Показатель", "Значение"])
    for key, value in summary:
        sheet.append([key, value])
    for cell in sheet[1]:
        cell.font = head_font
        cell.fill = head_fill
    sheet.column_dimensions["A"].width = 46
    sheet.column_dimensions["B"].width = 30

    def fill_sheet(title: str, header: list[str], rows: list[list],
                   highlight_zero: bool = False) -> None:
        page = book.create_sheet(title)
        page.append(header)
        for row in rows:
            page.append(row)
        for cell in page[1]:
            cell.font = head_font
            cell.fill = head_fill
            cell.alignment = Alignment(vertical="center")
        if highlight_zero:
            for row in page.iter_rows(min_row=2, max_row=page.max_row):
                if row[3].value in (0, "0"):
                    for cell in row:
                        cell.fill = zero_fill
        page.freeze_panes = "A2"
        page.auto_filter.ref = page.dimensions
        for index, _ in enumerate(header, start=1):
            page.column_dimensions[get_column_letter(index)].width = 22

    fill_sheet("load-priority",
               ["sport", "tournament_id", "name_en", "priority", "priority_source"],
               load_rows, highlight_zero=True)
    fill_sheet("not-seen", ["sport", "tournament_id", "name_en", "name_ru"], not_seen)
    fill_sheet("Итоговая таблица",
               ["sport", "tournament_id", "name_en", "name_ru", "priority", "priority_source"],
               final_rows, highlight_zero=True)
    fill_sheet("sofa-only",
               ["sport", "tournament_id", "name", "priority", "priority_seen"], sofa_only)

    C.ensure_dir(os.path.dirname(path) or ".")
    book.save(path)
    return True


def main() -> int:
    C.setup_console()
    parser = argparse.ArgumentParser(description="db.csv + sofa.csv -> три файла для задачи")
    parser.add_argument("--db", default=os.path.join(C.BASE_DIR, "db.csv"),
                        help="выгрузка базы (csv или xlsx)")
    parser.add_argument("--sofa", default=os.path.join(C.OUT_DIR, "sofa.csv"))
    parser.add_argument("--out-dir", default=C.OUT_DIR)
    args = parser.parse_args()

    print(f"Задача: {C.TASK} ({C.SPORT_RU})")
    if not os.path.isfile(args.db):
        print(f"Нет файла базы: {args.db}")
        print("Положи db.csv рядом (или укажи --db путь). См. README, шаг 1.")
        return 1
    if not os.path.isfile(args.sofa):
        print(f"Нет файла приоритетов: {args.sofa}")
        print("Сначала собери его: python build_sofa.py")
        return 1

    db_rows, db_no_id, db_problems = load_db(args.db)
    sofa, sofa_problems = load_sofa(args.sofa)
    if not db_rows:
        print("Из базы не прочитано ни одной строки.")
        for problem in db_problems:
            print("  !", problem)
        return 1

    load_rows: list[list] = []
    not_seen: list[list] = []
    final_rows: list[list] = []
    for row in db_rows:
        matched = sofa.get(row["tournament_id"])
        if matched is None:
            not_seen.append([row["sport"], row["tournament_id"], row["name_en"], row["name_ru"]])
            final_rows.append([row["sport"], row["tournament_id"], row["name_en"],
                               row["name_ru"], 0, "не найдено (0)"])
        else:
            load_rows.append([row["sport"], row["tournament_id"], row["name_en"],
                              matched["priority"], "sofascore"])
            final_rows.append([row["sport"], row["tournament_id"], row["name_en"],
                               row["name_ru"] or matched.get("name_ru", ""),
                               matched["priority"], "sofascore"])

    db_ids = {row["tournament_id"] for row in db_rows}
    sofa_only = [[C.SPORT, tournament_id, info["name"], info["priority"], info["seen"]]
                 for tournament_id, info in sorted(
                     sofa.items(), key=lambda pair: (-pair[1]["priority"], pair[0]))
                 if tournament_id not in db_ids]

    out_dir = C.ensure_dir(args.out_dir)
    load_path = os.path.join(out_dir, "load-priority.csv")
    not_seen_path = os.path.join(out_dir, "not-seen.csv")
    sofa_only_path = os.path.join(out_dir, "sofa-only.csv")

    C.write_csv(load_path, ["sport", "tournament_id", "name_en", "priority", "priority_source"],
                load_rows)
    C.write_csv(not_seen_path, ["sport", "tournament_id", "name_en", "name_ru"], not_seen)
    C.write_csv(sofa_only_path, ["sport", "tournament_id", "name", "priority", "priority_seen"],
                sofa_only)

    no_id_path = os.path.join(out_dir, "no-id.csv")
    C.write_csv(no_id_path, ["sport", "name_en", "name_ru"],
                [[row["sport"], row["name_en"], row["name_ru"]] for row in db_no_id])

    final_path = os.path.join(out_dir, "final-priorities.csv")
    C.write_csv(final_path,
                ["sport", "tournament_id", "name_en", "name_ru", "priority", "priority_source"],
                final_rows)

    zero_in_load = sum(1 for row in load_rows if row[3] == 0)
    summary = [
        ("Задача", C.TASK),
        ("Вид спорта", f"{C.SPORT_RU} ({C.SPORT})"),
        ("Строк в базе (уникальных id)", str(len(db_rows))),
        ("Строк без id (нельзя сопоставить)", str(len(db_no_id))),
        ("Лиг SofaScore собрано", str(len(sofa))),
        ("Совпало (load-priority)", str(len(load_rows))),
        ("Из них с номером 0", str(zero_in_load)),
        ("Не найдено в собранных датах (not-seen)", str(len(not_seen))),
        ("Нет в базе (sofa-only)", str(len(sofa_only))),
        ("Строк в итоговой таблице", str(len(final_rows))),
        ("Из них с номером > 0", str(sum(1 for row in final_rows if row[4] > 0))),
        ("Процент покрытия базы", f"{100 * len(load_rows) / max(1, len(db_rows)):.1f}%"),
    ]

    summary_path = os.path.join(out_dir, "summary.txt")
    with open(summary_path, "w", encoding="utf-8-sig") as handle:
        for key, value in summary:
            handle.write(f"{key}: {value}\n")
        for problem in db_problems + sofa_problems:
            handle.write(f"ПРОВЕРКА: {problem}\n")

    xlsx_path = os.path.join(out_dir, "sportdata-19.xlsx")
    made_xlsx = write_xlsx(xlsx_path, load_rows, not_seen, sofa_only, final_rows, summary)

    print()
    for key, value in summary:
        print(f"  {key}: {value}")
    print()
    for problem in db_problems + sofa_problems:
        print("  ! проверка:", problem)
    if db_no_id:
        names = ", ".join(item["name_en"] for item in db_no_id[:8] if item["name_en"])
        print()
        print(f"ВНИМАНИЕ: {len(db_no_id)} турниров в базе без tournament_id.")
        print(f"  Это: {names}{' ...' if len(db_no_id) > 8 else ''}")
        print("  Их нельзя сопоставить с SofaScore - попроси агента дозалить id")
        print(f"  (список сохранён в {no_id_path}).")
    print("Файлы:")
    print(f"  {load_path}")
    print(f"  {not_seen_path}")
    print(f"  {sofa_only_path}")
    print(f"  {final_path}   <- итоговая таблица: вся база с приоритетами")
    if db_no_id:
        print(f"  {no_id_path}")
    print(f"  {summary_path}")
    if made_xlsx:
        print(f"  {xlsx_path}")
    else:
        print("  (xlsx не сделан: нет openpyxl - csv всё равно готовы)")

    if not load_rows:
        print()
        print("ВНИМАНИЕ: ни одна лига не совпала. Это почти всегда значит, что")
        print("в базе другой формат id (текст вместо числа) или выбран не тот вид спорта.")
        return 2
    if len(not_seen) > 0.5 * len(db_rows):
        print()
        print("ВНИМАНИЕ: больше половины базы не нашлось - похоже, скачаны не все")
        print("даты/страницы. Проверь: python check_downloads.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
