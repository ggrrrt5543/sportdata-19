# -*- coding: utf-8 -*-
"""Предлагает tournament_id для строк базы, где id пустой.

Сопоставляет названия из db.csv (без id) с названиями из sofa.csv
(там id есть) - сначала точным совпадением, потом похожестью.

Результат: out\\suggested-ids.csv - для подтверждения агентом/Валентиной.
Ничего не изменяет и никуда не пишет, кроме этого файла.

Запуск:  python suggest_ids.py
"""
from __future__ import annotations

import argparse
import difflib
import os
import re

import common as C


def norm(text: str) -> str:
    text = (text or "").lower().replace("ё", "е")
    text = re.sub(r"[^0-9a-zа-я]+", " ", text)
    return " ".join(text.split())


MARK = re.compile(r"\b(u\s?\d+|div\s?(?:[ivx]+|\d+)|group\s?[a-z0-9]+)\b")

# Известные переименования (спонсорские названия). Всё равно требует подтверждения.
ALIASES = {
    "superisligaen": "metal ligaen",   # высшая лига Дании: Superisligaen = Metal Ligaen
}


def markers(text: str) -> frozenset:
    """Значимые метки: дивизион, группа, возрастная категория (U20, Div II, Group B)."""
    found = set()
    for match in MARK.finditer(norm(text)):
        token = re.sub(r"\s+", "", match.group(1))
        found.add(token)
    return frozenset(found)


def same_division(left: str, right: str) -> bool:
    """Не даём склеить разные дивизионы/группы одного и того же турнира."""
    a, b = markers(left), markers(right)
    if not a or not b:
        return True
    return a == b


def main() -> int:
    C.setup_console()
    parser = argparse.ArgumentParser(description="Подсказки id для строк базы без tournament_id")
    parser.add_argument("--db", default=os.path.join(C.BASE_DIR, "db.csv"))
    parser.add_argument("--sofa", default=os.path.join(C.OUT_DIR, "sofa.csv"))
    parser.add_argument("--out-dir", default=C.OUT_DIR)
    parser.add_argument("--threshold", type=float, default=0.86,
                        help="минимальная похожесть названий (0..1)")
    args = parser.parse_args()

    if not os.path.isfile(args.sofa):
        print(f"Нет файла {args.sofa}. Сначала: python build_sofa.py")
        return 1

    header, db_rows = C.read_table(args.db)
    col_id = C.pick_column(header, "tournament_id", "id")
    col_en = C.pick_column(header, "name_en", "name en", "en")
    col_ru = C.pick_column(header, "name_ru", "name ru", "ru")
    if not col_id or not col_en:
        print(f"Не разобрать колонки db.csv: {header}")
        return 1

    sofa_header, sofa_rows = C.read_table(args.sofa)
    sofa_id = C.pick_column(sofa_header, "tournament_id", "id")
    sofa_name = C.pick_column(sofa_header, "name", "name_en")
    if not sofa_id or not sofa_name:
        print(f"Не разобрать колонки sofa.csv: {sofa_header}")
        return 1

    by_norm: dict[str, tuple[str, str, int]] = {}
    col_prio = C.pick_column(sofa_header, "priority")
    for row in sofa_rows:
        league_id = C.as_id(row.get(sofa_id))
        league_name = str(row.get(sofa_name) or "").strip()
        if not league_id or not league_name:
            continue
        priority = C.as_number(row.get(col_prio)) if col_prio else 0
        by_norm.setdefault(norm(league_name), (league_id, league_name, priority))

    candidates = [row for row in db_rows if not C.as_id(row.get(col_id))]
    if not candidates:
        print("Строк без id в базе нет - подсказки не нужны.")
        return 0

    results: list[list] = []
    for row in candidates:
        name_en = str(row.get(col_en) or "").strip()
        name_ru = str(row.get(col_ru) or "").strip() if col_ru else ""
        key = norm(name_en)
        proposed_id = ""
        proposed_name = ""
        proposed_priority = ""
        method = "не найдено"

        if key and key in by_norm:
            proposed_id, proposed_name, prio = by_norm[key]
            proposed_priority = prio
            method = "точное совпадение"
        elif key in ALIASES and ALIASES[key] in by_norm:
            proposed_id, proposed_name, prio = by_norm[ALIASES[key]]
            proposed_priority = prio
            method = "синоним названия (требует подтверждения)"
        elif key:
            close = difflib.get_close_matches(key, list(by_norm.keys()), n=1, cutoff=args.threshold)
            if close:
                candidate_id, candidate_name, prio = by_norm[close[0]]
                if same_division(name_en, candidate_name):
                    proposed_id, proposed_name, proposed_priority = candidate_id, candidate_name, prio
                    ratio = difflib.SequenceMatcher(None, key, close[0]).ratio()
                    method = f"похоже ({ratio:.0%})"
                else:
                    method = f"отклонено: другой дивизион/группа (похоже на «{candidate_name}»)"

        results.append([name_en, name_ru, proposed_id, proposed_name, proposed_priority, method])

    out_path = os.path.join(C.ensure_dir(args.out_dir), "needs-confirmation.csv")
    C.write_csv(out_path, ["db_name_en", "db_name_ru", "proposed_tournament_id",
                           "sofascore_name", "priority_if_confirmed", "how_matched"], results)

    found = [row for row in results if row[2]]
    exact = [row for row in results if row[5] == "точное совпадение"]
    print(f"Строк без id в базе: {len(candidates)}")
    print(f"Удалось предложить id: {len(found)}  (из них точных совпадений: {len(exact)})")
    print(f"Файл: {out_path}")
    print()
    for row in results:
        mark = "+" if row[2] else "-"
        print(f"  {mark} {row[0][:44]:<44} -> {row[2] or '?':<8} приоритет {row[4] if row[4] != '' else '-':<4} {row[5]}")
    print()
    print("Это ПРЕДЛОЖЕНИЕ, а не факт: отправь файл агенту/Валентине на подтверждение.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
