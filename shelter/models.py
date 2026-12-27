"""Приюты, питомцы и заявки на знакомство."""

from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class Shelter(models.Model):
    """Приют, в котором находятся питомцы."""

    name = models.CharField("название", max_length=255)

    class Meta:
        verbose_name = "приют"
        verbose_name_plural = "приюты"

    def __str__(self):
        return self.name


class Pet(models.Model):
    """Карточка питомца в каталоге приюта."""

    name = models.CharField("кличка", max_length=100)
    shelter = models.ForeignKey(
        Shelter,
        on_delete=models.PROTECT,
        related_name="pets",
        verbose_name="приют",
    )
    accepting_requests = models.BooleanField("приём заявок открыт", default=True)
    age_months = models.PositiveIntegerField("возраст в месяцах")
    species = models.CharField("вид", max_length=50)
    vaccinated = models.BooleanField("привит", default=False)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "питомец"
        verbose_name_plural = "питомцы"

    def __str__(self):
        return f"{self.name} ({self.shelter})"


class AdoptionRequest(models.Model):
    """Заявка пользователя на знакомство с питомцем."""

    pet = models.ForeignKey(
        Pet,
        on_delete=models.PROTECT,
        related_name="adoption_requests",
        verbose_name="питомец",
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="adoption_requests",
        verbose_name="заявитель",
    )
    message = models.TextField("сообщение")

    class Meta:
        verbose_name = "заявка на знакомство"
        verbose_name_plural = "заявки на знакомство"
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "pet"],
                name="unique_owner_pet_request",
            )
        ]

    def __str__(self):
        return f"{self.owner} — {self.pet}"
