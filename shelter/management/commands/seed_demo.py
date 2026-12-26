"""Демонстрационные записи для проверки админки."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from shelter.models import AdoptionRequest, Pet, Shelter

SHELTERS = ("Добрые лапы", "Второй дом")
# Приют, кличка, вид, возраст в месяцах, привит, приём открыт.
PETS = (
    (0, "Рекс", "dog", 24, True, True),
    (0, "Барс", "cat", 12, True, True),
    (0, "Луна", "cat", 6, False, True),
    (0, "Дружок", "dog", 48, True, False),
    (0, "Бим", "dog", 8, False, True),
    (0, "Тиша", "cat", 0, False, False),
    (1, "Барсик", "cat", 13, True, False),
    (1, "Луна", "dog", 36, True, True),
    (1, "Пушок", "rabbit", 9, True, True),
    (1, "Марта", "cat", 18, False, True),
    (1, "Гром", "dog", 12, True, True),
)


class Command(BaseCommand):
    """Создать демоданные один раз, сохраняя последующие правки сотрудника."""

    help = "Загрузить два приюта, 11 питомцев, пользователей и заявки."

    @transaction.atomic
    def handle(self, *args, **options):
        users = get_user_model().objects
        names = ("demo_staff", "demo_anna", "demo_boris")
        existing = users.filter(username__in=names).count()
        if existing == len(names) and Shelter.objects.filter(name__in=SHELTERS).count() == 2:
            self.stdout.write("Демоданные уже существуют. Изменений нет.")
            return
        if existing or Shelter.objects.filter(name__in=SHELTERS).exists():
            raise CommandError("Имена демопользователей или приютов заняты. Загрузка отменена.")

        staff = users.create_user("demo_staff", is_staff=True)
        staff.user_permissions.add(*Permission.objects.filter(
            content_type__app_label="shelter",
            codename__in=("view_shelter", "view_pet", "change_pet", "view_adoptionrequest"),
        ))
        anna = users.create_user("demo_anna")
        boris = users.create_user("demo_boris")
        shelters = [Shelter.objects.create(name=name) for name in SHELTERS]
        for index, name, species, age, vaccinated, accepting in PETS:
            Pet.objects.create(
                shelter=shelters[index], name=name, species=species, age_months=age,
                vaccinated=vaccinated, accepting_requests=accepting,
            )
        rex = shelters[0].pets.get(name="Рекс")
        AdoptionRequest.objects.create(pet=rex, owner=anna, message="Хочу познакомиться с Рексом.")
        AdoptionRequest.objects.create(pet=rex, owner=boris, message="Можно прийти в субботу?")
        self.stdout.write("Созданы 2 приюта, 11 питомцев, 2 заявки и 3 пользователя.")
