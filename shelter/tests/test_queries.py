"""Проверка двух составных условий на демонстрационном каталоге."""

from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from ..models import Shelter
from ..queries import available_cats_or_young, available_vaccinated_cats_and_dogs


class PetQueryTests(TestCase):
    """Проверяем состав выборок, различая питомцев с одинаковой кличкой."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())

    def test_selected_shelter_and_open_requests(self):
        """Тиша подходит по виду и возрасту, но приём закрыт."""
        shelter = Shelter.objects.get(name="Добрые лапы")
        pets = available_cats_or_young(shelter)
        self.assertCountEqual(
            pets.values_list("name", "shelter_id"),
            [("Барс", shelter.pk), ("Бим", shelter.pk), ("Луна", shelter.pk)],
        )

    def test_age_boundary_and_adult_cat(self):
        """Грому ровно 12 месяцев, Марта старше, Пушок — молодой кролик."""
        shelter = Shelter.objects.get(name="Второй дом")
        pets = available_cats_or_young(shelter)
        self.assertCountEqual(
            pets.values_list("name", "age_months"),
            [("Гром", 12), ("Марта", 18), ("Пушок", 9)],
        )

    def test_vaccinated_cats_and_dogs(self):
        """Исключены непривитая Марта, закрытый Барсик и кролик Пушок."""
        pets = available_vaccinated_cats_and_dogs()
        self.assertCountEqual(
            pets.values_list("name", "shelter__name"),
            [
                ("Барс", "Добрые лапы"),
                ("Гром", "Второй дом"),
                ("Луна", "Второй дом"),
                ("Рекс", "Добрые лапы"),
            ],
        )
