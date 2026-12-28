from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Callable

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.enums import RoleName



# Выручка по услугам за период
def report_service_gain(session: Session, date_from: date,
                              date_to: date) -> tuple[list[str], list[tuple]]:
    sql = text("""
        SELECT s.name AS service_name,
               SUM(ri.quantity) AS total_quantity,
               SUM(ri.quantity * ri.price) AS total_gain
        FROM receipt_item ri
        JOIN receipt r ON r.id = ri.receipt_id
        JOIN visit v ON v.id = r.visit_id
        JOIN service s ON s.id = ri.service_id
        WHERE v.visit_datetime >= :date_from
            AND v.visit_datetime < :date_to + INTERVAL '1 day'
            AND ri.service_id IS NOT NULL
        GROUP BY s.name
        ORDER BY total_gain DESC
    """).bindparams(date_from=date_from, date_to=date_to)
    rows = [tuple(r) for r in session.execute(sql).all()]
    return ["Услуга", "Кол-во", "Выручка, руб"], rows


# Топ N диагнозов по видам животных
def report_diagnosis_by_species(session: Session, date_from: date,
                                   date_to: date, top_n: int = 10
                                   ) -> tuple[list[str], list[tuple]]:
    sql = text("""
        SELECT d.name AS diagnosis_name,
               sp.name AS species_name,
               COUNT(*) AS visit_count
        FROM visit v
        JOIN diagnosis d ON d.id = v.diagnosis_id
        JOIN pet p ON p.id = v.pet_id
        JOIN species sp ON sp.id = p.species_id
        WHERE v.visit_datetime >= :date_from
            AND v.visit_datetime < :date_to + INTERVAL '1 day'
            AND v.diagnosis_id IS NOT NULL
        GROUP BY d.name, sp.name
        ORDER BY visit_count DESC, d.name
        LIMIT :top_n
    """).bindparams(date_from=date_from, date_to=date_to, top_n=top_n)
    rows = [tuple(r) for r in session.execute(sql).all()]
    return ["Диагноз", "Вид животного", "Приёмов"], rows


# Загрузка ветеринаров за период
def report_vet_workload(session: Session, date_from: date,
                           date_to: date) -> tuple[list[str], list[tuple]]:
    sql = text("""
        SELECT vt.full_name AS vet_name,
               COUNT(DISTINCT v.id) AS visit_count,
               COALESCE(SUM(ri.quantity * ri.price), 0) AS total_gain
        FROM vet vt
        JOIN visit v ON v.vet_id = vt.id
        JOIN receipt r ON r.visit_id = v.id
        JOIN receipt_item ri ON ri.receipt_id = r.id
        WHERE v.visit_datetime >= :date_from
            AND v.visit_datetime < :date_to + INTERVAL '1 day'
        GROUP BY vt.full_name
        ORDER BY visit_count DESC, vt.full_name
    """).bindparams(date_from=date_from, date_to=date_to)
    rows = [tuple(r) for r in session.execute(sql).all()]
    return ["Ветеринар", "Приёмов", "Выручка, руб"], rows


# Продажи лекарств за период
def report_medicine_sales(session: Session, date_from: date,
                             date_to: date) -> tuple[list[str], list[tuple]]:
    sql = text("""
        SELECT m.name AS medicine_name,
               m.form AS form,
               SUM(ri.quantity) AS total_quantity,
               SUM(ri.quantity * ri.price) AS total_gain
        FROM receipt_item ri
        JOIN receipt r ON r.id = ri.receipt_id
        JOIN visit v ON v.id = r.visit_id
        JOIN medicine m ON m.id = ri.medicine_id
        WHERE v.visit_datetime >= :date_from
            AND v.visit_datetime < :date_to + INTERVAL '1 day'
            AND ri.medicine_id IS NOT NULL
        GROUP BY m.name, m.form
        ORDER BY total_gain DESC
    """).bindparams(date_from=date_from, date_to=date_to)
    rows = [tuple(r) for r in session.execute(sql).all()]
    return ["Лекарство", "Форма", "Кол-во", "Выручка, руб"], rows



# Отмены и неявки по ветеринарам
def report_vet_cancellations(session: Session, date_from: date,
                                date_to: date) -> tuple[list[str], list[tuple]]:
    sql = text("""
        SELECT vt.full_name AS vet_name,
               COUNT(*) FILTER (WHERE a.status = 'отменена') AS cancelled,
               COUNT(*) FILTER (WHERE a.status = 'неявка')   AS no_show
        FROM appointment a
        JOIN vet vt ON vt.id = a.vet_id
       WHERE a.scheduled_at  >= :date_from
            AND a.scheduled_at < :date_to + INTERVAL '1 day'
            AND a.status IN ('отменена', 'неявка')
        GROUP BY vt.full_name
        ORDER BY (COUNT(*) FILTER (WHERE a.status = 'отменена')
                + COUNT(*) FILTER (WHERE a.status = 'неявка')) DESC,
                 vt.full_name
    """).bindparams(date_from=date_from, date_to=date_to)
    rows = [tuple(r) for r in session.execute(sql).all()]
    return ["Ветеринар", "Отменено", "Неявок"], rows


# Реестр отчётов
@dataclass
class ReportDef:
    key: str
    title: str
    function: Callable
    roles: tuple[str, ...]
    uses_top_n: bool = False
    default_top_n: int = 10


REPORTS: list[ReportDef] = [
    ReportDef(
        "r1", "Выручка по услугам за период",
        report_service_gain,
        roles=(RoleName.ADMIN.value,),
    ),
    ReportDef(
        "r2", "Топ N диагнозов по видам животных",
        report_diagnosis_by_species,
        roles=(RoleName.ADMIN.value, RoleName.REGISTRAR.value),
        uses_top_n=True,
        default_top_n=10,
    ),
    ReportDef(
        "r3", "Загруженность ветеринаров за период",
        report_vet_workload,
        roles=(RoleName.ADMIN.value,),
    ),
    ReportDef(
        "r4", "Продажи лекарств за период",
        report_medicine_sales,
        roles=(RoleName.ADMIN.value,),
    ),
    ReportDef(
        "r5", "Отмены и неявки по записям ветеринаров",
        report_vet_cancellations,
        roles=(RoleName.ADMIN.value, RoleName.REGISTRAR.value),
    ),
]


def available_reports(role_name: str | None) -> list[ReportDef]:
    return [r for r in REPORTS if role_name in r.roles]