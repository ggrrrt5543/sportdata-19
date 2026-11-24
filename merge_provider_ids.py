# -*- coding: utf-8 -*-
"""Дополняет db.csv id поставщика из ответа агента (provider_ids.csv).

Создаёт НОВЫЙ файл db_enriched.csv - исходную базу не трогает.
Сопоставление по названию (name_en), без учёта регистра и знаков.
Пустые id у агента пропускаются; уже заполненные id не перезаписываются.

Запуск:
  python merge_provider_ids.py --db db.csv --ids provider_ids.csv
"""
from __future__ import annotations

import argparse
import os
import re

import common as C


def norm(text: str) -> str:
    text = (text or "").lower().replace("ё", "е")
    text = re.sub(r"[^0-9a-zа-я]+", " ", text)
    return " ".join(text.split())


def main() -> int:
    C.setup_console()
    parser = argparse.ArgumentParser(description="Дополнить db.csv id из provider_ids.csv")
    parser.add_argument("--db", default=os.path.join(C.BASE_DIR, "db.csv"))
    parser.add_argument("--ids", default=os.path.join(C.BASE_DIR, "provider_ids.csv"))
    parser.add_argument("--out", default=os.path.join(C.BASE_DIR, "db_enriched.csv"))
    args = parser.parse_args()

    if not os.path.isfile(args.ids):
        print(f"Нет файла с id: {args.ids}")
        return 1

    db_header, db_rows = C.read_table(args.db)
    ids_header, ids_rows = C.read_table(args.ids)

    col_id = C.pick_column(db_header, "tournament_id", "id")
    col_en = C.pick_column(db_header, "name_en", "name en", "en")
    col_ru = C.pick_column(db_header, "name_ru", "name ru", "ru")
    col_sport = C.pick_column(db_header, "sport")
    if not col_id or not col_en:
        print(f"Не разобрать db.csv: {db_header}")
        return 1

    ids_id = C.pick_column(ids_header, "tournament_id", "id")
    ids_en = C.pick_column(ids_header, "name_en", "name")
    if not ids_id or not ids_en:
        print(f"Не разобрать provider_ids.csv: {ids_header}")
        return 1

    given: dict[str, str] = {}
    empty_given: list[str] = []
    for row in ids_rows:
        name = str(row.get(ids_en) or "").strip()
        value = C.as_id(row.get(ids_id))
        if not name:
            continue
        if value:
            given[norm(name)] = value
        else:
            empty_given.append(name)

    filled = 0
    conflicts: list[str] = []
    out_rows: list[dict] = []
    for row in db_rows:
        name_en = str(row.get(col_en) or "").strip()
        name_ru = str(row.get(col_ru) or "").strip() if col_ru else ""
        current = C.as_id(row.get(col_id))
        suggested = given.get(norm(name_en))

        if not current and suggested:
            current = suggested
            filled += 1
        elif current and suggested and current != suggested:
            conflicts.append(f"{name_en}: в базе {current}, у агента {suggested} - оставил {current}")

        out_rows.append({
            "sport": (str(row.get(col_sport)).strip() if col_sport else "") or C.SPORT,
            "tournament_id": current or "",
            "name_en": name_en,
            "name_ru": name_ru,
        })

    # дубли id после заполнения: оставляем первую строку
    seen: dict[str, int] = {}
    deduped: list[dict] = []
    duplicates: list[str] = []
    for row in out_rows:
        key = row["tournament_id"]
        if not key:
            deduped.append(row)
            continue
        if key in seen:
            duplicates.append(f"{key} - {row['name_en']} (оставил строку с этим id первой)")
            continue
        seen[key] = 1
        deduped.append(row)

    C.write_csv(args.out, ["sport", "tournament_id", "name_en", "name_ru"],
                [[r["sport"], r["tournament_id"], r["name_en"], r["name_ru"]] for r in deduped])

    still_empty = [row for row in deduped if not row["tournament_id"]]
    unused = set(given.values()) - {row["tournament_id"] for row in deduped if row["tournament_id"]}

    print(f"База: {args.db} ({len(db_rows)} строк)")
    print(f"Ответ агента: {args.ids} (с id: {len(given)}, без id: {len(empty_given)})")
    print(f"Заполнено id: {filled}")
    print(f"Строк без id осталось: {len(still_empty)}")
    if duplicates:
        print(f"Дублей по id убрано: {len(duplicates)}")
        for item in duplicates[:6]:
            print("   -", item)
    if conflicts:
        print("Расхождения с базой:")
        for item in conflicts:
            print("   -", item)
    if unused:
        print(f"id из ответа, которые не пригодились: {len(unused)} ({', '.join(sorted(unused))})")
    print(f"\nЗаписан новый файл: {args.out}")
    if still_empty:
        print("\nОстались без id (в отчёт пойдут как «id не подтверждён»):")
        for row in still_empty:
            print("   -", row["name_en"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
