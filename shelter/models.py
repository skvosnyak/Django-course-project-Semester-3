from django.db import models
from django.conf import settings

class Shelter(models.Model):
    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name 

class Pet(models.Model):
    name = models.CharField(max_length=100)

    shelter = models.ForeignKey(
        Shelter,
        on_delete=models.PROTECT,
        related_name='pets',
    )

    accepting_requests = models.BooleanField(default=True)
    age_months = models.PositiveIntegerField()
    species = models.CharField(max_length=50)
    vaccinated = models.BooleanField(default=False)

    def __str__(self):
        return self.name

class AdoptionRequest(models.Model):
    pet = models.ForeignKey(
        Pet,
        on_delete=models.PROTECT,
        related_name='adoption_requests',
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='adoption_requests',
    )

    message = models.TextField()

    class Meta:
        constraints = [ 
            models.UniqueConstraint(
                fields=["owner", "pet"],
                name="unique_owner_pet_request",
            )
        ]

    def __str__(self):
        return self.message
