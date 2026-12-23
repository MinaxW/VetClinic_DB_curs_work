from enum import Enum


class PetGender(str, Enum):
    MALE = "М"
    FEMALE = "Ж"


class VetStatus(str, Enum):
    WORKING = "работает"
    FIRED = "уволен"
    VACATION = "отпуск"
    SICK_LEAVE = "больничный"


class AppointmentStatus(str, Enum):
    SCHEDULED = "запланирована"
    CANCELLED = "отменена"
    COMPLETED = "завершена"
    NO_SHOW = "неявка"