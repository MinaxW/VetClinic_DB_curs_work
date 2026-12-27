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

class RoleName(str, Enum):
    ADMIN = "admin"
    REGISTRAR = "registrar"
    VET = "vet"

# Русские подписи для UI
ROLE_LABELS = {
    RoleName.ADMIN.value: "Администратор",
    RoleName.REGISTRAR.value: "Регистратор",
    RoleName.VET.value: "Ветеринар",
}

class MedicineStatus(str, Enum):
    IN_STOCK = "в наличии"
    OUT_OF_STOCK = "нет в наличии"
    DISCONTINUED = "снято"


class ServiceStatus(str, Enum):
    ACTIVE = "доступна"
    INACTIVE = "не предоставляется"