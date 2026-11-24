# -*- coding: utf-8 -*-
"""Собирает sofa.csv из скачанных JSON: одна строка на лигу.

Правило: номер приоритета - максимальный из встреченных,
остальные значения уходят в priority_seen через запятую.

Запуск:  python build_sofa.py
"""
from __future__ import annotations

import argparse
import json
import os

import common as C

HEADER = [
    "sport", "tournament_id", "name", "priority", "priority_seen",
    "days_seen", "first_seen", "last_seen", "categories", "name_ru_sofa",
]


def main() -> int:
    C.setup_console()
    parser = argparse.ArgumentParser(description="JSON SofaScore -> sofa.csv")
    parser.add_argument("--json-dir", default=C.JSON_DIR)
    parser.add_argument("--out-dir", default=C.OUT_DIR)
    args = parser.parse_args()

    files = C.json_files(args.json_dir)
    print(f"Задача: {C.TASK} ({C.SPORT_RU})")
    print(f"Читаю JSON из: {args.json_dir}")
    print(f"Файлов: {len(files)}")
    if not files:
        print("Файлов нет - сначала скачай JSON (см. README, шаг 2).")
        return 1

    leagues: dict[str, dict] = {}
    used = 0
    skipped: list[tuple[str, str]] = []

    for day, page, path in files:
        name = os.path.basename(path)
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                data = json.load(handle)
        except Exception as exc:  # noqa: BLE001 - хотим продолжить на любых битых
            skipped.append((name, f"не читается как JSON: {exc}"))
            continue
        if not isinstance(data, dict) or not isinstance(data.get("scheduled"), list):
            skipped.append((name, "нет массива scheduled"))
            continue

        used += 1
        for item in data["scheduled"]:
            if not isinstance(item, dict):
                continue
            tournament = item.get("tournament") or {}
            unique = tournament.get("uniqueTournament") or {}
            tournament_id = C.as_id(unique.get("id") or tournament.get("id"))
            if not tournament_id:
                continue
            priority = C.as_number(tournament.get("priority"))

            record = leagues.get(tournament_id)
            if record is None:
                record = leagues[tournament_id] = {
                    "names": set(), "names_ru": set(), "priority": 0, "seen": set(),
                    "days": set(), "categories": set(), "best_day": None,
                }

            league_name = (unique.get("name") or tournament.get("name") or "").strip()
            if league_name:
                record["names"].add(league_name)
            translations = (unique.get("fieldTranslations") or {}).get("nameTranslation") or {}
            name_ru = (translations.get("ru") or "").strip()
            if name_ru:
                record["names_ru"].add(name_ru)
            category = ((tournament.get("category") or {}).get("name") or "").strip()
            if category:
                record["categories"].add(category)
            record["days"].add(day)

            if priority > record["priority"]:
                if record["priority"] > 0:
                    record["seen"].add(record["priority"])
                record["priority"] = priority
                record["best_day"] = day
            elif priority > 0 and priority != record["priority"]:
                record["seen"].add(priority)

    if not leagues:
        print("Ни одной лиги не собрано. Проверь, что файлы - ответы SofaScore.")
        return 1

    def display_name(record: dict) -> str:
        if not record["names"]:
            return ""
        return sorted(record["names"], key=lambda text: (-len(text), text))[0]

    rows = []
    for tournament_id, record in sorted(
        leagues.items(), key=lambda pair: (-pair[1]["priority"], pair[0])
    ):
        days = sorted(record["days"])
        rows.append([
            C.SPORT,
            tournament_id,
            display_name(record),
            record["priority"],
            ",".join(str(value) for value in sorted(record["seen"])),
            len(days),
            days[0].isoformat() if days else "",
            days[-1].isoformat() if days else "",
            "|".join(sorted(record["categories"])),
            "|".join(sorted(record["names_ru"], key=lambda text: (-len(text), text)))[:120],
        ])

    out_dir = C.ensure_dir(args.out_dir)
    csv_path = os.path.join(out_dir, "sofa.csv")
    C.write_csv(csv_path, HEADER, rows)

    conflicts = [row for row in rows if row[4]]
    conflicts_path = os.path.join(out_dir, "sofa-conflicts.csv")
    C.write_csv(conflicts_path,
                ["tournament_id", "name", "priority", "priority_seen", "days_seen"],
                [[row[1], row[2], row[3], row[4], row[5]] for row in conflicts])

    non_zero = [row for row in rows if row[3] > 0]
    zero = [row for row in rows if row[3] == 0]
    print()
    print(f"Использовано файлов: {used}   пропущено: {len(skipped)}")
    for name, reason in skipped[:10]:
        print(f"  - {name}: {reason}")
    if len(skipped) > 10:
        print(f"  ... и ещё {len(skipped) - 10}")
    print(f"Лиг собрано: {len(rows)}   с номером > 0: {len(non_zero)}   с нулём: {len(zero)}")
    print(f"Лиг, у которых номер менялся по дням: {len(conflicts)}")
    print()
    print("Файлы:")
    print(f"  {csv_path}")
    print(f"  {conflicts_path}  (где номера различались - глазами глянуть полезно)")
    print()

    if non_zero:
        print("Топ-15 по приоритету:")
        for row in non_zero[:15]:
            print(f"  {row[3]:>5}  {row[0]:<11} {row[1]:>8}  {row[2]}")
        print()

    missing = []
    lowered = {row[2].lower() for row in non_zero}
    for expected in C.SANITY_NAMES:
        if not any(expected.lower() in name for name in lowered):
            missing.append(expected)
    if used < 10:
        print("Проверка «ожидаемые лиги на месте» отложена: файлов пока мало.")
    elif missing:
        print("ВНИМАНИЕ, не нашлись ожидаемые лиги: " + ", ".join(missing))
        print("Если их нет - скорее всего скачаны не те даты или мало страниц.")
    else:
        print("Проверка «ожидаемые лиги на месте»: ОК.")
    print()
    print("Дальше: нужно получить db.csv у агента (шаг 1/4),")
    print("потом склеить: python join_db.py --db db.csv --sofa out\\sofa.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
