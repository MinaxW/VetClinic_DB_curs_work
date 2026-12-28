import csv
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font


def _fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def _metadata(report_title: str, params_text: str, user_label: str) -> list[str]:
    return [
        f"Отчёт: {report_title}",
        f"Параметры: {params_text}",
        f"Сформировал: {user_label}",
        f"Дата и время формирования: {datetime.now():%Y-%m-%d %H:%M:%S}",
    ]


def export_csv(path: str, report_title: str, params_text: str,
               user_label: str, headers: list[str],
               rows: list[tuple]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        for line in _metadata(report_title, params_text, user_label):
            w.writerow([line])
        w.writerow([])
        w.writerow(headers)
        for row in rows:
            w.writerow([_fmt(v) for v in row])


def export_xlsx(path: str, report_title: str, params_text: str,
                user_label: str, headers: list[str],
                rows: list[tuple]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Отчёт"

    for line in _metadata(report_title, params_text, user_label):
        ws.append([line])
    ws.append([])
    ws.append(headers)
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)

    for row in rows:
        ws.append([_fmt(v) for v in row])

    for col in ws.columns:
        max_len = max((len(str(c.value)) if c.value is not None else 0)
                      for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 50)

    wb.save(path)