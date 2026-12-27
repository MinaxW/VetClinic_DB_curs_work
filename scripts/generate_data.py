from __future__ import annotations

import random
import re
from datetime import datetime, timedelta

from faker import Faker
from sqlalchemy import text

from app.models.enums import AppointmentStatus, PetGender, VetStatus
from app.models.appointment import Appointment
from app.models.visit import Visit
from app.models.owner import Owner
from app.models.pet import Pet
from app.models.vet import Specialization, Vet, VetSpecialization

from app.core.config import DATABASE_ADMIN_URL

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Генерация данных работает под ролью админа в СУБД
admin_engine = create_engine(DATABASE_ADMIN_URL, pool_pre_ping=True, echo=False)
AdminSession = sessionmaker(bind=admin_engine, expire_on_commit=False)

fake = Faker("ru_RU")

# зерно для воспроизводимости данных
Faker.seed(42)
random.seed(42)

#Справочные словари

SPECIES_BREEDS = {
    "кошка": ["британская", "сфинкс", "мейн-кун", "шотландская", "персидская",
              "сиамская", "русская голубая", "бенгальская"],
    "собака": ["лабрадор", "овчарка", "хаски", "мопс", "терьер", "спаниель",
               "дог", "пудель", "шпиц"],
    "кролик": ["карликовый", "английский", "фландр"],
    "хомяк": ["сирийский", "джунгарский"],
    "морская свинка": ["американская", "перуанская"],
    "попугай": ["волнистый", "корелла", "неразлучник"],
    "крыса": ["декоративная", "пасюк"],
    "черепаха": ["красноухая", "сухопутная"],
    "хорёк": ["фрирет"],
    "канарейка": ["немецкая", "бельгийская"],
}

MALE_NAMES = [
    "Барсик", "Шарик", "Рекс", "Бобик", "Тузик", "Макс", "Рыжик",
    "Пушок", "Джек", "Лорд", "Кеша", "Гоша", "Тимоша", "Марсик",
    "Симба", "Бублик", "Том", "Тишка", "Степан", "Феликс", "Чарли",
    "Юджин", "Яша", "Багира", "Каспер", "Кексик", "Боня",
]

FEMALE_NAMES = [
    "Мурка", "Лайка", "Клёпа", "Кристи", "Люся", "Мася", "Соня",
    "Варя", "Герда", "Джесси", "Майя", "Ника", "Рокси", "Ася",
    "Белка", "Дымка", "Зефир", "Ириска", "Луна", "Мия", "Нора",
    "Маруся", "Лада", "Ева", "Дина", "Жуля", "Злата",
]

COMPLAINT_TO_DIAGNOSES = {
    "отказ от еды": [
        "ОРВИ", "гастрит", "стоматит", "панлейкопения", "чумка",
        "парвовирусный энтерит", "отравление", "глистная инвазия",
        "энтероколит", "гепатит",
    ],
    "вялость, апатия": [
        "ОРВИ", "пироплазмоз", "анемия", "гипертиреоз", "сахарный диабет",
        "пиелонефрит", "гепатит", "отравление", "дирофиляриоз",
    ],
    "рвота": [
        "гастрит", "отравление", "панлейкопения", "парвовирусный энтерит",
        "энтероколит", "глистная инвазия", "эзофагит", "токсокароз",
    ],
    "диарея": [
        "энтероколит", "колит", "гастрит", "глистная инвазия",
        "парвовирусный энтерит", "токсокароз", "отравление", "панлейкопения",
    ],
    "зуд": [
        "дерматит", "аллергический дерматит", "блохи", "микроспория",
        "лишай", "пиодермия", "экзема", "чесотка",
    ],
    "выпадение шерсти": [
        "дерматит", "лишай", "микроспория", "гипертиреоз", "блохи",
        "аллергический дерматит", "авитаминоз", "эндокринное нарушение",
    ],
    "кашель": [
        "острый бронхит", "пневмония", "ОРВИ", "ринит", "фарингит",
        "тонзиллит", "дирофиляриоз", "трахеит",
    ],
    "чихание": [
        "ринит", "ОРВИ", "фарингит", "тонзиллит", "конъюнктивит",
        "аллергический ринит", "полип носа",
    ],
    "выделения из глаз": [
        "конъюнктивит", "кератит", "увеит", "ОРВИ", "эпифора",
        "блефарит", "демодекоз",
    ],
    "выделения из ушей": [
        "отит", "экзема ушной раковины", "грибковый отит", "саркоптоз",
    ],
    "хромота": [
        "перелом", "растяжение связок", "дисплазия суставов", "артроз",
        "тендовагинит", "остеодистрофия", "вывих", "панартрит",
    ],
    "боли при движении": [
        "дисплазия суставов", "артроз", "растяжение связок", "перелом",
        "тендовагинит", "рахит", "панартрит", "остеомиелит",
    ],
    "нарушение координации": [
        "эпилепсия", "неврит", "черепно-мозговая травма", "отравление",
        "болезнь межпозвонковых дисков", "гипокальциемия",
    ],
    "жажда, частое мочеиспускание": [
        "цистит", "уретрит", "пиелонефрит", "сахарный диабет",
        "гипертиреоз", "мочекаменная болезнь", "простатит",
        "несахарный диабет", "хроническая почечная недостаточность",
    ],
    "беспокойство, агрессия": [
        "болевой синдром", "эпилепсия", "отравление", "черепно-мозговая травма",
        "гипертиреоз", "бешенство",
    ],
    "затруднённое дыхание": [
        "пневмония", "острый бронхит", "отёк лёгких", "астма",
        "плеврит", "дирофиляриоз", "сердечная недостаточность",
    ],
    "припухлость": [
        "абсцесс", "гематома", "опухоль", "мастит", "лимфаденит",
        "гематома ушной раковины", "панартрит",
    ],
    "кровоточивость": [
        "пироплазмоз", "отравление", "нарушение свёртываемости",
        "гингивит", "стоматит", "язва желудка", "гемофилия",
    ],
    "судороги": [
        "эпилепсия", "отравление", "гипокальциемия", "черепно-мозговая травма",
        "эклампсия", "гипогликемия",
    ],
    "тремор": [
        "отравление", "гипокальциемия", "эпилепсия", "гипогликемия",
        "болезнь межпозвонковых дисков", "неврит",
    ],
}

SPECIALIZATIONS = [
    "Терапия", "Хирургия", "Офтальмология", "Стоматология", "Дерматология",
    "Кардиология", "Неврология", "Онкология", "Урология", "Акушерство",
    "Ортопедия", "Токсикология", "Паразитология", "Гастроэнтерология",
    "Пульмонология",
]

_used_phones: set[str] = set()
_used_emails: set[str] = set()


def make_phone() -> str:
    for _ in range(200):
        digits = re.sub(r"\D", "", fake.phone_number())
        if digits.startswith("8"):
            digits = "7" + digits[1:]
        elif len(digits) == 10:
            digits = "7" + digits
        if len(digits) != 11 or not digits.startswith("7"):
            digits = "7" + "".join(random.choices("0123456789", k=10))
        phone = "+" + digits
        if phone not in _used_phones:
            _used_phones.add(phone)
            return phone
    raise RuntimeError("не удалось подобрать уникальный телефон")


def make_email(prefix: str) -> str:
    for _ in range(200):
        email = f"{prefix}_{fake.user_name()}{random.randint(0, 99999)}@{fake.free_email_domain()}"
        if email not in _used_emails:
            _used_emails.add(email)
            return email
    raise RuntimeError("не удалось подобрать уникальный email")


def rand_dt(start: datetime, end: datetime) -> datetime:
    delta = (end - start).total_seconds()
    return (start + timedelta(seconds=random.uniform(0, delta))).replace(microsecond=0)


def generate() -> None:
    now = datetime.now()
    two_years_ago = now - timedelta(days=730)
    one_month_ahead = now + timedelta(days=30)

    with AdminSession() as session:
        # Очистка для перегенерации (не трогает users и role)
        session.execute(text(
            "TRUNCATE TABLE visit, appointment, pet, owner, "
            "vet_specialization, vet, specialization "
            "RESTART IDENTITY CASCADE"
        ))

        # 1. Специализации
        specs = [Specialization(name=s) for s in SPECIALIZATIONS]
        session.add_all(specs)
        session.flush()

        # 2. Ветеринары
        vets = []
        for _ in range(28):
            status = random.choices(
                [VetStatus.WORKING.value, VetStatus.VACATION.value,
                 VetStatus.SICK_LEAVE.value, VetStatus.FIRED.value],
                weights=[90, 5, 3, 2],
            )[0]
            vets.append(Vet(
                full_name=fake.name(),
                phone=make_phone(),
                email=make_email("vet"),
                status=status,
            ))
        session.add_all(vets)
        session.flush()

        # 3. Ветеринар <-> Специализация (1-2 на врача)
        vs = []
        for vet in vets:
            for s in random.sample(specs, random.randint(1, 2)):
                vs.append(VetSpecialization(vet_id=vet.id, specialization_id=s.id))
        session.add_all(vs)

        # 4. Хозяева
        owners = []
        for _ in range(1000):
            owners.append(Owner(
                full_name=fake.name(),
                phone=make_phone(),
                email=make_email("owner") if random.random() < 0.85 else None,
                address=fake.address().replace("\n", ", ") if random.random() < 0.9 else None,
            ))
        session.add_all(owners)
        session.flush()

        # 5. Питомцы
        pets = []

        # 5.1. Гарантированно по одному питомцу каждому хозяину
        for owner in owners:
            species = random.choice(list(SPECIES_BREEDS.keys()))
            breed = random.choice(SPECIES_BREEDS[species]) if random.random() < 0.9 else None
            gender = random.choice([PetGender.MALE.value, PetGender.FEMALE.value])
            age = random.choices(range(0, 21), weights=[3, 8, 10, 10, 9, 8, 7, 6, 5, 5,
                                                        4, 3, 3, 2, 2, 2, 1, 1, 1, 1, 1])[0] \
                if random.random() < 0.95 else None
            pets.append(Pet(
                owner_id=owner.id,
                name=random.choice(MALE_NAMES if gender == PetGender.MALE.value else FEMALE_NAMES),
                species=species,
                breed=breed,
                gender=gender,
                age=age,
            ))

        # 5.2. Оставшиеся — случайным хозяевам
        for _ in range(500):
            owner = random.choice(owners)
            species = random.choice(list(SPECIES_BREEDS.keys()))
            breed = random.choice(SPECIES_BREEDS[species]) if random.random() < 0.9 else None
            gender = random.choice([PetGender.MALE.value, PetGender.FEMALE.value])
            age = random.choices(range(0, 21), weights=[3, 8, 10, 10, 9, 8, 7, 6, 5, 5,
                                                        4, 3, 3, 2, 2, 2, 1, 1, 1, 1, 1])[0] \
                if random.random() < 0.95 else None
            pets.append(Pet(
                owner_id=owner.id,
                name=random.choice(MALE_NAMES if gender == PetGender.MALE.value else FEMALE_NAMES),
                species=species,
                breed=breed,
                gender=gender,
                age=age,
            ))

        session.add_all(pets)
        session.flush()

        # 6. Записи на приём
        active_vets = [v for v in vets if v.status == VetStatus.WORKING.value]

        appts = []
        for _ in range(1600):
            r = random.random()
            if r < 0.70:
                status = AppointmentStatus.COMPLETED.value
                dt = rand_dt(two_years_ago, now - timedelta(days=1))
                # прошлое: любой ветеринар
                vet = random.choice(vets)
            elif r < 0.85:
                status = AppointmentStatus.CANCELLED.value
                dt = rand_dt(two_years_ago, now)
                vet = random.choice(vets)
            elif r < 0.90:
                status = AppointmentStatus.NO_SHOW.value
                dt = rand_dt(two_years_ago, now)
                vet = random.choice(vets)
            else:
                status = AppointmentStatus.SCHEDULED.value
                dt = rand_dt(now, one_month_ahead)
                # будущее: только те, кто сейчас работает
                vet = random.choice(active_vets)
            appts.append(Appointment(
                pet_id=random.choice(pets).id,
                vet_id=vet.id,
                scheduled_at=dt,
                status=status,
            ))
        session.add_all(appts)
        session.flush()

        # 7. Приёмы: по завершённым записям + без записи
        visits = []
        for appt in appts:
            if appt.status == AppointmentStatus.COMPLETED.value:
                complaint = random.choice(list(COMPLAINT_TO_DIAGNOSES.keys())) if random.random() < 0.8 else None

                if complaint is not None:
                    diagnosis = random.choice(COMPLAINT_TO_DIAGNOSES[complaint]) if random.random() < 0.95 else None

                visits.append(Visit(
                    appointment_id=appt.id,
                    pet_id=appt.pet_id,
                    vet_id=appt.vet_id,
                    visit_datetime=appt.scheduled_at,
                    complaints=complaint,
                    diagnosis=diagnosis,
                ))
        # без записи
        for _ in range(200):
            complaint = random.choice(list(COMPLAINT_TO_DIAGNOSES.keys())) if random.random() < 0.8 else None

            if complaint is not None:
                diagnosis = random.choice(COMPLAINT_TO_DIAGNOSES[complaint]) if random.random() < 0.95 else None

            visits.append(Visit(
                appointment_id=None,
                pet_id=random.choice(pets).id,
                vet_id=random.choice(active_vets).id,
                visit_datetime=rand_dt(two_years_ago, now - timedelta(days=1)),
                complaints=complaint,
                diagnosis=diagnosis,
            ))
        session.add_all(visits)
        session.commit()


if __name__ == "__main__":
    generate()