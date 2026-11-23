# -*- coding: utf-8 -*-
"""Общие вещи для работы по SPORTDATA-19 (хоккей): даты, адреса, чтение файлов.

Ничего не скачивает и никуда не ходит по сети - только локальные вычисления.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import os
import sys

# --- что обрабатываем -------------------------------------------------------
TASK = "SPORTDATA-19"
SPORT = "ice-hockey"          # слово вида спорта в адресах SofaScore
SPORT_RU = "хоккей"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_DIR = os.path.join(BASE_DIR, "json")
OUT_DIR = os.path.join(BASE_DIR, "out")

# --- окно дат из инструкции ------------------------------------------------
WINDOW_START = (2025, 12)     # декабрь 2025
WINDOW_MONTHS = 12            # ... по ноябрь 2026
EXTRA_MONTHS = (6, 7, 8)      # июнь-август: добавляем третью субботу

# weekday(): понедельник=0
MONDAY, TUESDAY, WEDNESDAY, SATURDAY, SUNDAY = 0, 1, 2, 5, 6
WEEKDAYS = (SATURDAY, SUNDAY, TUESDAY, WEDNESDAY)

MAX_PAGE = 40                 # страховка от бесконечного листания

# Названия лиг, которые обязаны найтись с ненулевым номером.
# Это не проверка знаний, а «датчик»: если их нет - почти наверняка скачаны не те даты.
SANITY_NAMES = (
    "KHL", "NHL", "SHL", "Liiga", "DEL", "AHL", "Mestis",
    "Champions Hockey League", "World Championship", "Olympics",
)


def setup_console() -> None:
    """Чтобы русский текст не падал в консоли Windows."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


# --- даты ------------------------------------------------------------------
def first_weekday(year: int, month: int, weekday: int) -> dt.date:
    """Первое число месяца с нужным днём недели."""
    day = dt.date(year, month, 1)
    while day.weekday() != weekday:
        day += dt.timedelta(days=1)
    return day


def target_dates() -> list[dt.date]:
    """Те самые ~51 даты: сб/вс/вт/ср первой недели + 3-я суббота летом."""
    year, month = WINDOW_START
    dates: list[dt.date] = []
    for _ in range(WINDOW_MONTHS):
        for weekday in WEEKDAYS:
            dates.append(first_weekday(year, month, weekday))
        if month in EXTRA_MONTHS:
            dates.append(first_weekday(year, month, SATURDAY) + dt.timedelta(days=14))
        month += 1
        if month > 12:
            month = 1
            year += 1
    return sorted(dates)


# --- адреса и имена файлов -------------------------------------------------
def _as_date(day) -> str:
    return day.isoformat() if isinstance(day, dt.date) else str(day)


def day_url(day, page: int = 1) -> str:
    return (f"https://www.sofascore.com/api/v1/sport/{SPORT}"
            f"/scheduled-tournaments/{_as_date(day)}/page/{page}")


def json_name(day, page: int) -> str:
    return f"{SPORT}-{_as_date(day)}-page-{page}.json"


def json_files(json_dir: str) -> list[tuple[dt.date, int, str]]:
    """Все честно названные файлы ice-hockey-ГГГГ-ММ-ДД-page-N.json."""
    found: list[tuple[dt.date, int, str]] = []
    if not os.path.isdir(json_dir):
        return found
    for name in sorted(os.listdir(json_dir)):
        if not name.lower().endswith(".json"):
            continue
        parts = name[:-5].split("-page-")
        if len(parts) != 2:
            continue
        head, page_txt = parts
        try:
            page = int(page_txt)
        except ValueError:
            continue
        stamp = head[len(SPORT) + 1:] if head.startswith(SPORT + "-") else head
        try:
            day = dt.date.fromisoformat(stamp)
        except ValueError:
            continue
        found.append((day, page, os.path.join(json_dir, name)))
    return sorted(found)


# --- приведение значений ---------------------------------------------------
def as_id(value) -> str | None:
    """id турнира как строка без хвостов (1234.0 -> 1234)."""
    if value is None:
        return None
    text = str(value).strip().replace("\u00a0", "").replace(" ", "")
    if not text:
        return None
    if text.endswith(".0") and text[:-2].replace("-", "").isdigit():
        text = text[:-2]
    return text or None


def as_number(value) -> int:
    """Приоритет как целое; мусор -> 0."""
    try:
        return int(float(str(value).strip().replace(",", ".").replace("\u00a0", "")))
    except Exception:
        return 0


# --- файлы -----------------------------------------------------------------
def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def write_csv(path: str, header: list[str], rows: list[list], delimiter: str = ";") -> None:
    ensure_dir(os.path.dirname(path) or ".")
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=delimiter)
        writer.writerow(header)
        writer.writerows(rows)


def read_table(path: str) -> tuple[list[str], list[dict]]:
    """CSV (; или ,) либо XLSX -> (шапка, строки-словари)."""
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        book = load_workbook(path, data_only=True, read_only=True)
        sheet = book[book.sheetnames[0]]
        raw_rows = list(sheet.iter_rows(values_only=True))
        book.close()
        if not raw_rows:
            return [], []
        header = [str(cell).strip() if cell is not None else "" for cell in raw_rows[0]]
        out: list[dict] = []
        for row in raw_rows[1:]:
            if row is None or all(cell is None or str(cell).strip() == "" for cell in row):
                continue
            out.append({header[i]: row[i] for i in range(min(len(header), len(row)))})
        return header, out

    with open(path, "rb") as handle:
        text = handle.read().decode("utf-8-sig", errors="replace")
    sample = text[:4096]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    return list(reader.fieldnames or []), list(reader)


def pick_column(header: list[str], *variants: str) -> str | None:
    """Ищет колонку по нескольким возможным именам (без регистра)."""
    lowered = {str(name).strip().lower(): name for name in header if name}
    for variant in variants:
        if variant.lower() in lowered:
            return lowered[variant.lower()]
    return None
