"""Проверки изменения возраста питомца сотрудником."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from shelter.models import Pet


class PetAgeTests(APITestCase):
    """Возраст меняется только при корректном вводе и наличии прав."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", stdout=StringIO())
        cls.staff = get_user_model().objects.get(username="demo_staff")
        cls.pet = Pet.objects.get(name="Рекс")
        cls.url = reverse("pet-age", args=[cls.pet.pk])

    def test_zero_allowed_negative_rejected(self):
        """Ноль допустим, отказ не меняет ни карточку, ни её историю."""
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).data, {"age_months": 24})
        response = self.client.put(
            self.url, {"age_months": 0, "accepting_requests": False}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {"age_months": 0})
        self.pet.refresh_from_db()
        self.assertEqual(self.pet.age_months, 0)
        self.assertTrue(self.pet.accepting_requests)
        self.assertEqual(self.pet.history.first().history_user, self.staff)
        versions = self.pet.history.count()

        response = self.client.put(self.url, {"age_months": -1}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data, {
            "age_months": ["Возраст не может быть отрицательным."],
        })
        self.pet.refresh_from_db()
        self.assertEqual(self.pet.age_months, 0)
        self.assertEqual(self.pet.history.count(), versions)

    def test_age_requires_staff_and_permission(self):
        """Гость, обычный пользователь и сотрудник без права изменения получают 403."""
        self.staff.user_permissions.clear()
        visitor = get_user_model().objects.get(username="demo_anna")
        for user in (None, visitor, self.staff):
            with self.subTest(user=user):
                if user:
                    self.client.force_login(user)
                response = self.client.put(self.url, {"age_months": 5}, format="json")
                self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.pet.refresh_from_db()
        self.assertEqual(self.pet.age_months, 24)
