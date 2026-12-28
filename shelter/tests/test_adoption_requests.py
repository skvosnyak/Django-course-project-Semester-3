"""Проверки подачи заявок на знакомство через API."""

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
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

    def post_both(self):
        """Отправить одинаковое сообщение через оба адреса создания заявки."""
        url = reverse("pet-create-adoption-requests", args=[self.pet.pk])
        return (
            self.client.post(self.url, self.payload, format="json"),
            self.client.post(url, {"message": self.payload["message"]}, format="json"),
        )

    def test_create_from_pet(self):
        """Для подачи из карточки достаточно сообщения."""
        self.client.force_login(self.user)
        url = reverse("pet-create-adoption-requests", args=[self.pet.pk])
        response = self.client.post(url, {"message": self.payload["message"]}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        application = AdoptionRequest.objects.get()
        self.assertEqual(application.pet, self.pet)
        self.assertEqual(application.owner, self.user)
        self.assertEqual(response.data, {"id": application.pk, **self.payload})

    def test_url_and_session_override_body(self):
        """Подмена владельца и питомца в JSON не влияет на запись."""
        other = Pet.objects.create(
            name="Барс", shelter=self.shelter, species="cat", age_months=12
        )
        self.client.force_login(self.user)
        url = reverse("pet-create-adoption-requests", args=[self.pet.pk])
        data = {**self.payload, "owner": self.other_user.pk, "pet": other.pk}
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        application = AdoptionRequest.objects.get()
        self.assertEqual(application.pet, self.pet)
        self.assertEqual(application.owner, self.user)

    def test_both_routes_require_login(self):
        """Гостю отказано на обоих адресах."""
        for response in self.post_both():
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(AdoptionRequest.objects.exists())

    def test_both_routes_reject_closed_pet(self):
        """Оба адреса возвращают одинаковое объяснение при закрытом приёме."""
        self.client.force_login(self.user)
        self.pet.accepting_requests = False
        self.pet.save(update_fields=["accepting_requests"])
        for response in self.post_both():
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertEqual(response.data, {"pet": ["Приём заявок закрыт."]})
        self.assertFalse(AdoptionRequest.objects.exists())

    def test_duplicate_across_routes(self):
        """Повторная подача через любой адрес сохраняет исходную заявку."""
        self.client.force_login(self.user)
        created = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.payload["message"] = "Повторная заявка"
        for duplicate in self.post_both():
            self.assertEqual(duplicate.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertEqual(duplicate.data, {
                "non_field_errors": ["Вы уже подали заявку на этого питомца."],
            })
        application = AdoptionRequest.objects.get()
        self.assertEqual(application.pk, created.data["id"])
        self.assertEqual(application.owner, self.user)
        self.assertEqual(application.pet, self.pet)
        self.assertEqual(application.message, created.data["message"])

    def test_database_rejects_duplicate(self):
        """Ограничение пары действует и при прямой записи через ORM."""
        original = AdoptionRequest.objects.create(
            owner=self.user, pet=self.pet, message="Первая заявка",
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            AdoptionRequest.objects.create(owner=self.user, pet=self.pet, message="Дубль")
        self.assertEqual(AdoptionRequest.objects.get(), original)

    def test_unknown_pet(self):
        """При неизвестном ID питомца в адресе заявка не создаётся."""
        self.client.force_login(self.user)
        url = reverse("pet-create-adoption-requests", args=[self.pet.pk + 1])
        response = self.client.post(url, {"message": "Привет"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(AdoptionRequest.objects.exists())
