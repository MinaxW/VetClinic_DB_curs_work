from __future__ import annotations

import random

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import DATABASE_ADMIN_URL
from app.models.enums import MedicineStatus, ServiceStatus
from app.models.visit import Visit
from app.models.conclusion import VetConclusion
from app.models.medicine import Medicine
from app.models.sales import Receipt, ReceiptItem
from app.models.service import Service

# Генерация данных работает под ролью админа в СУБД
admin_engine = create_engine(DATABASE_ADMIN_URL, pool_pre_ping=True, echo=False)
AdminSession = sessionmaker(bind=admin_engine, expire_on_commit=False)

random.seed(42)

MEDICINES = [
    ("Амоксициллин", "таблетки", "Синтез", 250),
    ("Амоксициллин", "суспензия", "Синтез", 380),
    ("Байтрил", "раствор", "Bayer", 650),
    ("Энрофлокс", "раствор", "KRKA", 540),
    ("Цефтриаксон", "порошок", "Синтез", 320),
    ("Метронидазол", "таблетки", "Озон", 110),
    ("Тилан", "порошок", "Elanco", 890),
    ("Гамавит", "раствор", "Микро-плюс", 280),
    ("Фоспренил", "раствор", "Микро-плюс", 410),
    ("Анандин", "капли", "Микро-плюс", 230),
    ("Ивермек", "раствор", "Нита-фарм", 360),
    ("Празител", "таблетки", "KRKA", 290),
    ("Мильбемакс", "таблетки", "Elanco", 720),
    ("Дронтал", "таблетки", "Bayer", 480),
    ("Стронгхолд", "капли", "Zoetis", 620),
    ("Барс", "капли", "Агроветзащита", 190),
    ("Бравекто", "таблетки", "MSD", 1500),
    ("Симпарика", "таблетки", "Zoetis", 2100),
    ("Нобивак", "вакцина", "MSD", 340),
    ("Мультикан", "вакцина", "Нарвак", 290),
    ("Рабикан", "вакцина", "Щелково-Агро", 180),
    ("Фуросемид", "таблетки", "Озон", 90),
    ("Энап", "таблетки", "KRKA", 210),
    ("Римадил", "таблетки", "Zoetis", 1450),
    ("Мелоксикам", "раствор", "KRKA", 420),
    ("Карпрофен", "таблетки", "Zoetis", 680),
    ("Хлоргексидин", "раствор", "Озон", 60),
    ("Мирамистин", "раствор", "Инфамед", 140),
    ("Левомеколь", "мазь", "Нижфарм", 95),
    ("Пантенол", "спрей", "Озон", 210),
    ("Травматин", "раствор", "Микро-плюс", 390),
    ("Эспумизан", "капсулы", "Berlin-Chemie", 320),
    ("Энтеросгель", "паста", "Силма", 290),
    ("Смекта", "порошок", "Бофур", 250),
]

SERVICES = [
    ("Первичный приём", 800),
    ("Повторный приём", 500),
    ("Вакцинация", 600),
    ("Стерилизация кошки", 4500),
    ("Стерилизация собаки", 6000),
    ("Кастрация кота", 2500),
    ("Кастрация пса", 3500),
    ("Общий анализ крови", 900),
    ("Биохимия крови", 1800),
    ("Анализ мочи", 500),
    ("УЗИ брюшной полости", 2200),
    ("Рентген", 1500),
    ("Стрижка когтей", 300),
    ("Чистка ушей", 400),
    ("Чистка зубов", 1200),
    ("ЭКГ", 1400),
    ("Капельница", 700),
    ("Инъекция", 250),
    ("Перевязка", 450),
    ("Снятие швов", 350),
    ("Удаление клеща", 400),
    ("Микросбор образца", 600),
]

CONCLUSION_TEMPLATES = [
    "Состояние удовлетворительное. Рекомендован повторный осмотр через 7 дней.",
    "Состояние средней тяжести. Назначено лечение, контроль через 3 дня.",
    "Состояние тяжёлое. Требуется госпитализация и круглосуточное наблюдение.",
    "Животное здорово. Проведена плановая вакцинация, реакция без осложнений.",
    "Рекомендовано продолжить лечение в домашних условиях, осмотр через 5 дней.",
    "Проведена хирургическая операция, прогноз благоприятный. Швы снять через 10 дней.",
    "Назначен курс антибиотиков на 7 дней, контрольная явка через 3 дня.",
    "Состояние улучшилось по сравнению с предыдущим осмотром. Продолжать терапию.",
    "Выявлена пищевая аллергия. Рекомендована смена диеты.",
    "Признаков острой патологии не выявлено. Рекомендован осмотр в плановом порядке.",
]


def random_medicine_status() -> str:
    return random.choices(
        [
            MedicineStatus.IN_STOCK.value,
            MedicineStatus.OUT_OF_STOCK.value,
            MedicineStatus.DISCONTINUED.value,
        ],
        weights=[80, 15, 5],
    )[0]


def random_service_status() -> str:
    return random.choices(
        [
            ServiceStatus.ACTIVE.value,
            ServiceStatus.INACTIVE.value,
        ],
        weights=[90, 10],
    )[0]


def generate() -> None:
    with AdminSession() as session:
        session.execute(text(
            "TRUNCATE TABLE receipt_item, receipt, vet_conclusion, "
            "medicine, service RESTART IDENTITY CASCADE"
        ))

        # 1. Лекарства (со случайным статусом)
        medicines = [
            Medicine(
                name=n, form=f, manufacturer=m, price=p,
                status=random_medicine_status(),
            )
            for n, f, m, p in MEDICINES
        ]
        session.add_all(medicines)
        session.flush()

        # 2. Услуги (со случайным статусом)
        services = [
            Service(name=n, price=p, status=random_service_status())
            for n, p in SERVICES
        ]
        session.add_all(services)
        session.flush()

        # Только доступные лекарства и активные услуги попадают в чеки
        available_medicines = [
            m for m in medicines
            if m.status == MedicineStatus.IN_STOCK.value
        ]
        active_services = [
            s for s in services
            if s.status == ServiceStatus.ACTIVE.value
        ]

        # 3. Все приёмы
        visits = session.query(Visit).all()

        conclusions = []
        receipt_items = []

        for visit in visits:
            # Заключение у 90% приёмов
            if random.random() < 0.90:
                conclusions.append(VetConclusion(
                    visit_id=visit.id,
                    text=random.choice(CONCLUSION_TEMPLATES),
                ))

            # Чек у 100% приёмов (бизнес-правило: бесплатных приёмов не бывает)
            receipt = Receipt(visit_id=visit.id)
            session.add(receipt)
            session.flush()

            # Позиции — 1–4 на чек
            n_items = random.randint(1, 4)
            for _ in range(n_items):
                # 55% — услуга, 45% — лекарство
                if random.random() < 0.55:
                    svc = random.choice(active_services)
                    receipt_items.append(ReceiptItem(
                        receipt_id=receipt.id,
                        service_id=svc.id,
                        medicine_id=None,
                        quantity=1,
                        price=svc.price,
                    ))
                else:
                    med = random.choice(available_medicines)
                    receipt_items.append(ReceiptItem(
                        receipt_id=receipt.id,
                        service_id=None,
                        medicine_id=med.id,
                        quantity=random.randint(1, 5),
                        price=med.price,
                    ))

        session.add_all(conclusions)
        session.add_all(receipt_items)
        session.commit()

if __name__ == "__main__":
    generate()