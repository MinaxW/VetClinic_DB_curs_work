from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.db import Session as SessionLocal
from app.models.enums import PetGender
from app.models.import_log import ImportLog
from app.models.owner import Owner
from app.models.pet import Breed, Pet, Species
from app.services.phone_normalize import normalize_phone

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

CSV_COLUMNS = [
    "телефон_хозяина",
    "фио_хозяина",
    "email_хозяина",
    "адрес_хозяина",
    "кличка",
    "вид",
    "порода",
    "пол",
    "возраст",
]


# Ошибка валидации одной строки
class RowError(Exception):
    pass

@dataclass
class RejectedRow:
    row_number: int
    raw: str
    error: str


@dataclass
class ImportResult:
    status: str = "success"
    total_rows: int = 0
    imported_rows: int = 0
    rejected_rows: int = 0
    error_text: str | None = None
    protocol_path: str | None = None
    rejected: list[RejectedRow] = field(default_factory=list)
    log_id: int | None = None


def _read_csv(path: Path) -> tuple[list[tuple[int, dict[str, str]]], str | None]:
    try:
        with open(path, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, delimiter=";")
            try:
                header = [h.strip() for h in next(reader)]
            except StopIteration:
                return [], "Файл пуст"

            missing = [c for c in CSV_COLUMNS if c not in header]
            if missing:
                return [], (
                    "Неверная структура файла. Отсутствуют колонки: "
                    + ", ".join(missing)
                )

            rows: list[tuple[int, dict[str, str]]] = []
            for i, raw in enumerate(reader, start=2):
                if not any(cell.strip() for cell in raw):
                    continue
                row = {header[j]: (raw[j].strip() if j < len(raw) else "")
                       for j in range(len(header))}
                rows.append((i, row))
            return rows, None
    except UnicodeDecodeError as e:
        return [], f"Ошибка кодировки файла: {e}"
    except Exception as e:
        return [], f"Ошибка чтения файла: {e}"


def _validate_owner(row: dict, owner_cache: dict[str, Owner]) -> Owner:
    phone_raw = row["телефон_хозяина"].strip()
    if not phone_raw:
        raise RowError("Не указан телефон хозяина")
    try:
        phone = normalize_phone(phone_raw)
    except ValueError as e:
        raise RowError(f"Телефон хозяина: {e}")

    full_name = row["фио_хозяина"].strip()
    if not full_name:
        raise RowError("Не указано ФИО хозяина")

    email = row["email_хозяина"].strip()
    if email and not EMAIL_RE.match(email):
        raise RowError("Некорректный email хозяина")

    address = row["адрес_хозяина"].strip() or None

    existing = owner_cache.get(phone)
    if existing is not None:
        if existing.full_name != full_name:
            raise RowError(
                f"Хозяин с телефоном {phone} уже есть в БД, "
                f"но ФИО не совпадает "
                f"(в БД: «{existing.full_name}», в файле: «{full_name}»)"
            )
        return existing

    return Owner(full_name=full_name, phone=phone,
                 email=email or None, address=address)


def _validate_pet(row: dict, species_cache: dict[str, Species],
                  breed_cache: dict[tuple[int, str], Breed]) -> dict:
    name = row["кличка"].strip()
    if not name:
        raise RowError("Не указана кличка питомца")

    species_name = row["вид"].strip()
    if not species_name:
        raise RowError("Не указан вид питомца")
    species = species_cache.get(species_name)
    if species is None:
        raise RowError(f"Вид «{species_name}» не найден в справочнике видов")

    breed_id: int | None = None
    breed_name = row["порода"].strip()
    if breed_name:
        breed = breed_cache.get((species.id, breed_name))
        if breed is None:
            raise RowError(
                f"Порода «{breed_name}» не найдена для вида «{species_name}»"
            )
        breed_id = breed.id

    gender = row["пол"].strip()
    if gender not in (PetGender.MALE.value, PetGender.FEMALE.value):
        raise RowError(
            f"Недопустимое значение пола: «{gender}» (ожидается М или Ж)"
        )

    age_raw = row["возраст"].strip()
    age: int | None = None
    if age_raw:
        try:
            age = int(age_raw)
        except ValueError:
            raise RowError(f"Возраст «{age_raw}» — не целое число")
        if age < 0:
            raise RowError("Возраст не может быть отрицательным")

    return {
        "name": name,
        "species_id": species.id,
        "breed_id": breed_id,
        "gender": gender,
        "age": age,
    }


def _write_protocol(source_path: Path, rejected: list[RejectedRow]) -> Path:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    protocol_path = source_path.parent / f"import_protocol_{ts}.csv"
    with open(protocol_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Номер строки", "Введённые данные", "Причина отклонения"])
        for r in rejected:
            w.writerow([r.row_number, r.raw, r.error])
    return protocol_path


def validate_and_import(path: str | Path) -> ImportResult:
    path = Path(path)
    result = ImportResult()

    # Структура файла
    rows, error = _read_csv(path)
    if error:
        result.status = "failed"
        result.error_text = error
        with SessionLocal() as session, session.begin():
            log = ImportLog(
                filename=path.name,
                status="failed",
                started_at=datetime.now(),
                finished_at=datetime.now(),
                error_text=error[:4000],
            )
            session.add(log)
            session.flush()
            result.log_id = log.id
        return result

    result.total_rows = len(rows)

    # Создание записи журнала
    with SessionLocal() as session, session.begin():
        log = ImportLog(
            filename=path.name,
            status="running",
            started_at=datetime.now(),
        )
        session.add(log)
        session.flush()
        result.log_id = log.id

    # Загрузка в транзакции
    try:
        with SessionLocal() as session, session.begin():
            species_cache = {s.name: s for s in session.query(Species).all()}
            breed_cache = {
                (b.species_id, b.name): b for b in session.query(Breed).all()
            }
            owner_cache = {o.phone: o for o in session.query(Owner).all()}

            for row_number, row in rows:
                raw_text = ";".join(row.get(c, "") for c in CSV_COLUMNS)
                try:
                    owner = _validate_owner(row, owner_cache)
                    pet_data = _validate_pet(row, species_cache, breed_cache)
                except RowError as e:
                    result.rejected.append(RejectedRow(
                        row_number=row_number,
                        raw=raw_text,
                        error=str(e),
                    ))
                    continue

                # Новый Owner — добавить в сессию, получить id
                if owner.id is None:
                    session.add(owner)
                    session.flush()
                    owner_cache[owner.phone] = owner

                session.add(Pet(
                    owner_id=owner.id,
                    name=pet_data["name"],
                    species_id=pet_data["species_id"],
                    breed_id=pet_data["breed_id"],
                    gender=pet_data["gender"],
                    age=pet_data["age"],
                ))
                result.imported_rows += 1

        result.status = "success" if not result.rejected else "partial"
    except Exception as e:
        result.status = "failed"
        result.error_text = f"{type(e).__name__}: {e}"

    result.rejected_rows = len(result.rejected)

    # Протокол
    if result.rejected:
        try:
            result.protocol_path = str(_write_protocol(path, result.rejected))
        except Exception:
            pass

    # Обновление журнала
    with SessionLocal() as session, session.begin():
        log = session.get(ImportLog, result.log_id)
        log.finished_at = datetime.now()
        log.status = result.status
        log.total_rows = result.total_rows
        log.imported_rows = result.imported_rows
        log.rejected_rows = result.rejected_rows
        log.error_text = (result.error_text or "")[:4000] or None
        log.protocol_path = result.protocol_path

    return result