from rest_framework import serializers

from .models import AdoptionRequest, Pet


class PetSerializer(serializers.ModelSerializer):
    shelter_name = serializers.CharField(
        source="shelter.name",
        read_only=True,
    )

    class Meta:
        model = Pet
        fields = (
            "id",
            "name",
            "shelter",
            "shelter_name",
            "species",
            "age_months",
            "vaccinated",
            "accepting_requests",
        )


class AdoptionRequestSerializer(serializers.ModelSerializer):
    owner = serializers.HiddenField(
        default=serializers.CurrentUserDefault(),
    )

    class Meta:
        model = AdoptionRequest
        fields = (
            "id",
            "pet",
            "owner",
            "message",
        )

    def validate_pet(self, pet):
        if not pet.accepting_requests:
            raise serializers.ValidationError("Приём заявок закрыт.")
        return pet


class CurrentPetDefault:
    """Выбрать питомца по адресу до проверки доступности и уникальности."""

    requires_context = True

    def __call__(self, serializer_field):
        return serializer_field.context["view"].get_object()


class PetAdoptionRequestSerializer(AdoptionRequestSerializer):
    """В форме на странице питомца пользователь вводит только сообщение."""

    pet = serializers.HiddenField(default=CurrentPetDefault())
