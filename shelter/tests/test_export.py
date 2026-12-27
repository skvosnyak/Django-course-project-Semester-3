"""Проверка содержимого XLSX, скачанного из админки."""

from io import BytesIO, StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from ..models import Pet


class PetExportTests(TestCase):
    """Выгрузка каталога с фильтрами и без них."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.staff = get_user_model().objects.get(username="demo_staff")
        cls.url = reverse("admin:shelter_pet_export")

    def setUp(self):
        self.client.force_login(self.staff)

    def download_rows(self, params):
        """Прочитать ответ Excel и проверить заголовки даже при пустом отборе."""
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        self.assertIn(".xlsx", response["Content-Disposition"])
        book = load_workbook(BytesIO(response.content))
        self.addCleanup(book.close)
        headers, *rows = book.active.values
        self.assertEqual(headers, (
            "ID", "Кличка", "Приют", "Вид", "Возраст, мес.", "Привит", "Приём заявок",
        ))
        return rows

    def test_catalog_and_filters(self):
        """Сравнить все ячейки с БД для каталога и двух задач сотрудника."""
        pets = Pet.objects.select_related("shelter").order_by("shelter__name", "name", "id")
        species = {"cat": "Кошка", "dog": "Собака", "rabbit": "Кролик"}
        for params, selection, count in (
            ({}, pets, 11),
            ({"accepting_requests__exact": "1"}, pets.filter(accepting_requests=True), 8),
            ({"vaccinated__exact": "0"}, pets.filter(vaccinated=False), 4),
        ):
            with self.subTest(params=params):
                rows = self.download_rows(params)
                self.assertEqual(len(rows), count)
                self.assertEqual(rows, [
                    (pet.pk, pet.name, pet.shelter.name, species[pet.species],
                     pet.age_months, "Да" if pet.vaccinated else "Нет",
                     "Открыт" if pet.accepting_requests else "Закрыт")
                    for pet in selection
                ])

    def test_export_link_includes_filter(self):
        """Кнопка в списке передаёт фильтр выгрузке."""
        url = reverse("admin:shelter_pet_changelist")
        response = self.client.get(url, {"vaccinated__exact": "0"})
        self.assertContains(response, f'href="{self.url}?vaccinated__exact=0"')

    def test_empty_search(self):
        """При пустой выборке остаётся строка заголовков."""
        self.assertEqual(self.download_rows({"q": "НетТакойКлички"}), [])

    def test_text_is_not_a_formula(self):
        """Кличка с начальным знаком равенства остаётся текстом."""
        pet = Pet.objects.get(name="Рекс")
        pet.name = "=1+1"
        pet.save()
        rows = self.download_rows({"q": pet.name})
        self.assertEqual(rows[0][1], "'=1+1")

    def test_export_requires_pet_access(self):
        """Сотруднику без доступа к питомцам закрыта и прямая ссылка."""
        self.staff.user_permissions.clear()
        self.assertEqual(self.client.get(self.url).status_code, 403)
