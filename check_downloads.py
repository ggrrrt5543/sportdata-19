# -*- coding: utf-8 -*-
"""Что уже скачано, что битое и какой адрес открывать следующим.

Запуск:  python check_downloads.py
         python check_downloads.py --json-dir D:\\куда\\качаю --next 5
"""
from __future__ import annotations

import argparse
import json
import os

import common as C


def looks_like_sofascore(path: str) -> bool:
    """Похож ли файл на ответ SofaScore (а не на чужой json из Загрузок)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            head = handle.read(4096)
    except OSError:
        return False
    return '"scheduled"' in head or '"hasNextPage"' in head


def inspect(path: str) -> dict:
    """Проверяет один файл: настоящий ли это JSON SofaScore."""
    result = {"ok": False, "rows": 0, "positive": 0, "has_next": False, "error": ""}
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError as exc:
        result["error"] = f"не читается: {exc}"
        return result

    body = text.strip()
    if not body:
        result["error"] = "пустой файл"
        return result
    if not body.startswith("{"):
        if "forbidden" in body.lower():
            result["error"] = "Forbidden - сайт не пустил (нужен прогрев на sofascore.com)"
        else:
            result["error"] = "это не JSON: " + body[:70].replace("\n", " ")
        return result
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        result["error"] = f"битый JSON: {exc.msg} (строка {exc.lineno})"
        return result
    if not isinstance(data, dict) or not isinstance(data.get("scheduled"), list):
        result["error"] = "нет массива scheduled"
        return result

    positive = 0
    for item in data["scheduled"]:
        if not isinstance(item, dict):
            continue
        tournament = item.get("tournament") or {}
        if C.as_number(tournament.get("priority")) > 0:
            positive += 1

    result.update(ok=True, rows=len(data["scheduled"]), positive=positive,
                  has_next=bool(data.get("hasNextPage")))
    return result


def main() -> int:
    C.setup_console()
    parser = argparse.ArgumentParser(description="Проверка скачанных JSON по SPORTDATA-19")
    parser.add_argument("--json-dir", default=C.JSON_DIR, help="папка с JSON-файлами")
    parser.add_argument("--next", type=int, default=3, help="сколько следующих адресов показать")
    args = parser.parse_args()

    dates = C.target_dates()
    files = C.json_files(args.json_dir)

    unknown: list[str] = []
    foreign: int = 0
    if os.path.isdir(args.json_dir):
        known = {os.path.abspath(path) for _, _, path in files}
        for name in sorted(os.listdir(args.json_dir)):
            if not name.lower().endswith(".json"):
                continue
            full = os.path.abspath(os.path.join(args.json_dir, name))
            if full in known:
                continue
            if looks_like_sofascore(full):
                unknown.append(name)
            else:
                foreign += 1

    by_day: dict = {}
    for day, page, path in files:
        by_day.setdefault(day, {})[page] = inspect(path)

    print(f"Задача: {C.TASK} ({C.SPORT_RU}, слово вида спорта: {C.SPORT})")
    print(f"Папка с JSON: {args.json_dir}")
    print(f"Файлов найдено: {len(files)}   дат в плане: {len(dates)}")
    print()

    done: list = []
    waiting: list = []
    not_started: list = []
    broken: list = []
    queue: list = []

    for day in dates:
        pages = by_day.get(day)
        if not pages:
            not_started.append(day)
            queue.append((day, 1, "первая страница"))
            continue

        for page, info in sorted(pages.items()):
            if not info["ok"]:
                broken.append((day, page, info["error"]))

        good = sorted(page for page, info in pages.items() if info["ok"])
        if not good:
            not_started.append(day)
            queue.append((day, 1, "первая страница (прошлый файл битый)"))
            continue

        for page in range(1, max(good)):
            if page not in good:
                broken.append((day, page, "страница пропущена: файла нет, а следующая есть"))

        last = max(good)
        info = pages[last]
        if info["positive"] > 0 and info["has_next"] and last < C.MAX_PAGE:
            waiting.append((day, last, info["positive"]))
            queue.append((day, last + 1, f"на page/{last} ещё есть ненулевые номера"))
        else:
            done.append((day, last, info["rows"], info["positive"]))

    print(f"  закрыто дат .................. {len(done)} из {len(dates)}")
    print(f"  ждут следующую страницу ..... {len(waiting)}")
    print(f"  ещё не начаты ............... {len(not_started)}")
    print(f"  битых / подозрительных ...... {len(broken)}")
    if foreign:
        print(f"  посторонних .json проигнорировано: {foreign}")
    print()

    if broken:
        print("Что не так с файлами:")
        for day, page, error in broken[:20]:
            print(f"  - {C.json_name(day, page)}: {error}")
        if len(broken) > 20:
            print(f"  ... и ещё {len(broken) - 20}")
        print("  Эти файлы надо перекачать (удалить и открыть адрес заново).")
        print()

    if unknown:
        print("Файлы, которые скрипт не понял (в имени нет даты):")
        for name in unknown[:10]:
            print(f"  - {name}")
        if len(unknown) > 10:
            print(f"  ... и ещё {len(unknown) - 10}")
        print("  Браузер часто сохраняет как '1.json' или 'scheduled-tournaments 2025-12-06.json'.")
        print("  Переименуй по шаблону: ice-hockey-ГГГГ-ММ-ДД-page-N.json")
        print()

    queue.sort(key=lambda item: (item[0], item[1]))
    if queue:
        print("Следующие адреса (открывать по одному, с паузой 2 секунды):")
        for day, page, why in queue[: max(1, args.next)]:
            print(f"  [{why}]")
            print(f"  {C.day_url(day, page)}")
            print(f"  сохранить как: {C.json_name(day, page)}")
            print()
        print(f"Всего осталось открыть: {len(queue)} адрес(ов).")
    else:
        print("ВСЁ СКАЧАНО. Первая волна закрыта - можно собирать sofa.csv")
        print("(запусти: python build_sofa.py)")
        print()
        print("Дальше по плану: отдать db.csv + sofa.csv агенту (шаг 4),")
        print("затем вторая волна по not-seen.csv (шаг 5).")

    if len(done) == len(dates):
        print()
        print("Подсказка: если какие-то даты дали 0 лиг или всё нули - это нормально,")
        print("в этот день просто не было матчей нужного уровня.")
    print()
    print("Напоминание: перед открытием адресов прогревай браузер - "
          "открой https://www.sofascore.com/ и дождись загрузки.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
