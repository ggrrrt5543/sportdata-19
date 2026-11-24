# -*- coding: utf-8 -*-
"""Сверка моих трёх файлов с тем, что собрал агент проекта (п.3 задания).

Кладёт файлы агента в папку from_agent:
    load-priority.csv, not-seen.csv, sofa-only.csv

Запуск:
    python compare_agent_files.py --agent-dir from_agent

Сравнивает набор id и номера приоритетов; печатает расхождения.
"""
from __future__ import annotations

import argparse
import os

import common as C

FILES = {
    "load-priority.csv": ("tournament_id", "priority"),
    "not-seen.csv": ("tournament_id", None),
    "sofa-only.csv": ("tournament_id", "priority"),
}


def read_ids(path: str, prio_col: str | None) -> tuple[dict[str, str], list[str]]:
    """→ {id: приоритет}, [предупреждения]"""
    header, rows = C.read_table(path)
    col_id = C.pick_column(header, "tournament_id", "id")
    problems: list[str] = []
    if not col_id:
        return {}, [f"{os.path.basename(path)}: нет колонки tournament_id, колонки={header}"]

    col_prio = C.pick_column(header, prio_col) if prio_col else None
    if prio_col and not col_prio:
        problems.append(f"{os.path.basename(path)}: нет колонки {prio_col}")

    out: dict[str, str] = {}
    for row in rows:
        key = C.as_id(row.get(col_id))
        if not key:
            continue
        out[key] = str(C.as_number(row.get(col_prio))) if col_prio else ""
    return out, problems


def main() -> int:
    C.setup_console()
    parser = argparse.ArgumentParser(description="Сверка файлов агента с моим расчётом")
    parser.add_argument("--agent-dir", default=os.path.join(C.BASE_DIR, "from_agent"))
    parser.add_argument("--mine", default=C.OUT_DIR)
    args = parser.parse_args()

    if not os.path.isdir(args.agent_dir):
        print(f"Нет папки с файлами агента: {args.agent_dir}")
        print("Создай её и положи туда load-priority.csv, not-seen.csv, sofa-only.csv")
        return 1

    total_problems = 0
    verdicts: list[str] = []

    for name, (id_col, prio_col) in FILES.items():
        mine_path = os.path.join(args.mine, name)
        their_path = os.path.join(args.agent_dir, name)
        if not os.path.isfile(their_path):
            print(f"--- {name}: файла агента нет, пропускаю")
            verdicts.append(f"{name}: не сверялся (нет файла)")
            continue
        if not os.path.isfile(mine_path):
            print(f"--- {name}: нет моего файла {mine_path}")
            verdicts.append(f"{name}: не сверялся (нет моего файла)")
            continue

        mine, mine_problems = read_ids(mine_path, prio_col)
        theirs, their_problems = read_ids(their_path, prio_col)
        problems = mine_problems + their_problems
        total_problems += len(problems)

        only_mine = sorted(set(mine) - set(theirs))
        only_theirs = sorted(set(theirs) - set(mine))
        diff_prio = [(key, mine[key], theirs[key]) for key in sorted(set(mine) & set(theirs))
                     if prio_col and mine[key] != theirs[key]]

        print(f"--- {name}: у меня {len(mine)} строк, у агента {len(theirs)}")
        for problem in problems:
            print("    !", problem)
        if only_mine:
            print(f"    только у меня ({len(only_mine)}): {', '.join(only_mine[:12])}"
                  + (" ..." if len(only_mine) > 12 else ""))
        if only_theirs:
            print(f"    только у агента ({len(only_theirs)}): {', '.join(only_theirs[:12])}"
                  + (" ..." if len(only_theirs) > 12 else ""))
        if diff_prio:
            print(f"    разные номера ({len(diff_prio)}):")
            for key, mine_prio, their_prio in diff_prio[:12]:
                print(f"      id={key}: у меня {mine_prio}, у агента {their_prio}")

        if not (only_mine or only_theirs or diff_prio or problems):
            print("    СОВПАДАЕТ полностью")
            verdicts.append(f"{name}: совпадает")
        else:
            verdicts.append(f"{name}: есть расхождения")

    print()
    print("ИТОГ:")
    for line in verdicts:
        print("  -", line)
    if all("совпадает" in line for line in verdicts):
        print()
        print("П.3 закрыт: у агента те же три файла, что и у меня.")
        return 0
    print()
    print("Расхождения выше - их надо разобрать, прежде чем сдавать.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
