"""Проверки подачи заявок на знакомство через API."""

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from shelter.models import AdoptionRequest, Pet, Shelter


class AdoptionRequestAPITests(APITestCase):
    """Подача заявок и доступ к личному списку."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user = User.objects.create_user(username="anna")
        cls.other_user = User.objects.create_user(username="boris")
        cls.shelter = Shelter.objects.create(name="Добрые лапы")
        cls.pet = Pet.objects.create(
            name="Рекс",
            shelter=cls.shelter,
            species="dog",
            age_months=24,
            vaccinated=True,
            accepting_requests=True,
        )

    def setUp(self):
        self.url = reverse("adoption-request-list")
        self.payload = {
            "pet": self.pet.pk,
            "message": "Хочу познакомиться",
        }

    def test_create_adoption_request(self):
        """Сервер записывает текущего пользователя владельцем заявки."""
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(AdoptionRequest.objects.count(), 1)
        adoption_request = AdoptionRequest.objects.get()
        self.assertEqual(adoption_request.owner, self.user)
        self.assertEqual(adoption_request.pet, self.pet)
        self.assertEqual(adoption_request.message, self.payload["message"])

    def test_create_after_closing(self):
        """Приём закрыли, пока Анна заполняла форму. Заявка Бориса остаётся."""
        self.client.force_authenticate(user=self.other_user)
        response_boris = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response_boris.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.user)
        pet_url = reverse("pet-detail", kwargs={"pk": self.pet.pk})
        response_pet = self.client.get(pet_url)
        self.assertEqual(response_pet.status_code, status.HTTP_200_OK)
        self.assertTrue(response_pet.data["accepting_requests"])

        self.pet.accepting_requests = False
        self.pet.save(update_fields=["accepting_requests"])

        response_anna = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response_anna.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Приём заявок закрыт.", response_anna.data["pet"])

        self.assertEqual(AdoptionRequest.objects.count(), 1)
        adoption_request = AdoptionRequest.objects.get()
        self.assertEqual(adoption_request.pk, response_boris.data["id"])
        self.assertEqual(adoption_request.owner, self.other_user)

        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [response_boris.data])

    def test_create_adoption_request_unauthenticated(self):
        """Гость не может подать заявку."""
        response = self.client.post(self.url, self.payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(AdoptionRequest.objects.count(), 0)

    def test_get_only_users_requests(self):
        """Анна видит только свою заявку, а в базе остаются обе."""
        self.client.force_authenticate(user=self.user)
        response_anna = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response_anna.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.other_user)
        response_boris = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(response_boris.status_code, status.HTTP_201_CREATED)

        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], response_anna.data["id"])
        self.assertEqual(AdoptionRequest.objects.count(), 2)
