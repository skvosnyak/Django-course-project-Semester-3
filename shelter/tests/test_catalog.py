"""Проверки публичного каталога на демонстрационных данных."""

from io import StringIO

from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from shelter.models import Pet, Shelter


class PetCatalogTests(APITestCase):
    """Фильтрация, поиск и разбиение каталога на страницы без входа."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.url = reverse("pet-list")
        cls.shelter = Shelter.objects.get(name="Второй дом")

    def get_page(self, **params):
        """Получить страницу каталога и проверить статус ответа."""
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data

    def assert_names(self, expected, **params):
        """Сравнить состав выборки, включая повторяющиеся клички."""
        page = self.get_page(**params)
        self.assertEqual(page["count"], len(expected))
        self.assertCountEqual([pet["name"] for pet in page["results"]], expected)

    def test_pagination(self):
        """Обе Луны имеют разные ID, при переходе между страницами записей не теряем."""
        first = self.get_page()
        second = self.get_page(page=2)
        self.assertEqual(first["count"], 11)
        self.assertEqual(len(first["results"]), 10)
        self.assertEqual(len(second["results"]), 1)
        ids = [pet["id"] for pet in first["results"] + second["results"]]
        expected = Pet.objects.order_by("name", "id").values_list("id", flat=True)
        self.assertEqual(ids, list(expected))

    def test_shelter(self):
        """В выборке остаются питомцы только из указанного приюта."""
        page = self.get_page(shelter=self.shelter.pk)
        self.assertEqual(page["count"], 5)
        self.assertEqual(len(page["results"]), 5)
        for pet in page["results"]:
            self.assertEqual(pet["shelter"], self.shelter.pk)

    def test_age_max(self):
        """Возраст 12 месяцев входит в выборку, 13 месяцев уже нет."""
        page = self.get_page(age_max=12)
        self.assertEqual(page["count"], 6)
        self.assertCountEqual(
            [pet["age_months"] for pet in page["results"]], [0, 6, 8, 9, 12, 12]
        )

    def test_species(self):
        """Фильтр вида оставляет только кошек."""
        self.assert_names(["Барс", "Луна", "Тиша", "Барсик", "Марта"], species="cat")

    def test_vaccinated(self):
        """Проверить оба значения признака вакцинации."""
        self.assert_names(
            ["Рекс", "Барс", "Дружок", "Барсик", "Луна", "Пушок", "Гром"],
            vaccinated="true",
        )
        self.assert_names(["Луна", "Бим", "Тиша", "Марта"], vaccinated="false")

    def test_accepting_requests(self):
        """Показать питомцев с открытым приёмом в обоих приютах."""
        self.assert_names(
            ["Рекс", "Барс", "Луна", "Бим", "Луна", "Пушок", "Марта", "Гром"],
            accepting_requests="true",
        )

    def test_combined_filters(self):
        """Все условия должны выполняться одновременно."""
        self.assert_names(["Барс", "Барсик"], species="cat", vaccinated="true")

    def test_empty_results(self):
        """Пустая выборка возвращает 200 и пустой список."""
        page = self.get_page(species="bird")
        self.assertEqual(page["count"], 0)
        self.assertEqual(page["results"], [])

    def test_search_by_name(self):
        """Поиск по части клички учитывает фильтры и игнорирует регистр."""
        self.assert_names(["Барс", "Барсик"], search="барс")
        self.assert_names(["Барс"], search="барс", accepting_requests="true")

    def test_available(self):
        """Гость видит только доступных питомцев, включая обеих Лун."""
        response = self.client.get(reverse("pet-available"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 8)
        self.assertCountEqual(
            [pet["name"] for pet in response.data["results"]],
            ["Рекс", "Барс", "Луна", "Бим", "Луна", "Пушок", "Марта", "Гром"],
        )
        self.assertTrue(all(pet["accepting_requests"] for pet in response.data["results"]))

    def test_available_with_search_and_filters(self):
        """Условия каталога не открывают доступ к закрытым карточкам в подборке."""
        url = reverse("pet-available")
        response = self.client.get(url, {"search": "барс", "species": "cat"})
        self.assertEqual([pet["name"] for pet in response.data["results"]], ["Барс"])
        response = self.client.get(url, {"accepting_requests": "false"})
        self.assertEqual(response.data["results"], [])
