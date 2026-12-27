"""Проверки админки на демонстрационных данных."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse

from ..models import AdoptionRequest, Pet, Shelter


class AdminTests(TestCase):
    """Рабочие сценарии сотрудника без прав суперпользователя."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.staff = get_user_model().objects.get(username="demo_staff")

    def setUp(self):
        self.client.force_login(self.staff)

    def test_staff_login_and_permissions(self):
        """Сотрудник входит по паролю и не может удалить питомца."""
        self.staff.set_password("test-only")
        self.staff.save()
        self.client.logout()
        response = self.client.post(reverse("admin:login"), {
            "username": "demo_staff", "password": "test-only", "next": "/admin/",
        })
        self.assertRedirects(response, "/admin/")
        self.assertFalse(self.staff.is_superuser)
        self.assertFalse(self.staff.has_perm("auth.change_user"))
        url = reverse("admin:shelter_pet_delete", args=[Pet.objects.first().pk])
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_shelter_count_and_inline(self):
        """Количество и список питомцев совпадают."""
        shelter = Shelter.objects.get(name="Добрые лапы")
        response = self.client.get(reverse("admin:shelter_shelter_changelist"))
        self.assertContains(response, "Питомцев")
        self.assertContains(response, ">6<")
        url = reverse("admin:shelter_shelter_change", args=[shelter.pk])
        self.assertContains(self.client.get(url), "Рекс")

    def test_search_and_filter(self):
        """Поиск и фильтрация по открытому приёму."""
        url = reverse("admin:shelter_pet_changelist")
        response = self.client.get(url, {"q": "Барс"})
        self.assertEqual(response.context["cl"].result_count, 2)
        response = self.client.get(url, {"q": "Барс", "accepting_requests__exact": "1"})
        self.assertEqual(response.context["cl"].result_count, 1)
        self.assertNotContains(response, "Барсик")

    def test_close_requests(self):
        """Сотрудник закрывает приём, прежние заявки остаются."""
        pet = Pet.objects.get(name="Рекс")
        url = reverse("admin:shelter_pet_change", args=[pet.pk])
        self.assertContains(self.client.get(url), "Вакцинация и знакомство")
        response = self.client.post(url, {
            "name": pet.name, "shelter": pet.shelter_id, "species": pet.species,
            "age_months": pet.age_months, "vaccinated": "on", "_save": "1",
        })
        self.assertEqual(response.status_code, 302)
        pet.refresh_from_db()
        self.assertFalse(pet.accepting_requests)
        self.assertEqual(pet.adoption_requests.count(), 2)

    def test_pet_age_history(self):
        """История Рекса показывает оба возраста и автора изменения."""
        pet = Pet.objects.get(name="Рекс")
        url = reverse("admin:shelter_pet_change", args=[pet.pk])
        response = self.client.post(url, {
            "name": pet.name, "shelter": pet.shelter_id, "species": pet.species,
            "age_months": 25, "vaccinated": "on", "accepting_requests": "on",
            "_save": "1",
        })
        self.assertEqual(response.status_code, 302)
        old, new = pet.history.order_by("history_id")
        self.assertEqual((old.age_months, new.age_months), (24, 25))
        self.assertEqual(new.history_user, self.staff)

        url = reverse("admin:shelter_pet_history", args=[pet.pk])
        response = self.client.get(url)
        self.assertContains(response, "<td>24</td>", html=True)
        self.assertContains(response, "<td>25</td>", html=True)
        self.assertContains(response, "demo_staff")

    def test_find_request(self):
        """Сотрудник читает заявки, но не изменяет их."""
        url = reverse("admin:shelter_adoptionrequest_changelist")
        response = self.client.get(url, {"q": "demo_anna"})
        self.assertContains(response, "Хочу познакомиться с Рексом.")
        self.assertNotContains(response, "demo_boris")
        self.assertFalse(self.staff.has_perm("shelter.change_adoptionrequest"))

    def test_seed_twice(self):
        """Повторный запуск сохраняет правки и не создаёт дубликатов."""
        Pet.objects.filter(name="Рекс").update(accepting_requests=False)
        call_command("seed_demo", stdout=StringIO())
        self.assertFalse(Pet.objects.get(name="Рекс").accepting_requests)
        self.assertEqual(Pet.objects.count(), 11)
        self.assertEqual(AdoptionRequest.objects.count(), 2)

    def test_seed_conflict(self):
        """Не выдаём права существующему пользователю."""
        self.staff.delete()
        user = get_user_model().objects.create_user("demo_staff")
        get_user_model().objects.get(username="demo_anna").delete()
        with self.assertRaises(CommandError):
            call_command("seed_demo")
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
