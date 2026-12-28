from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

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


class PetAgeFilterSerializer(serializers.Serializer):
    """Нижняя граница возраста в параметрах каталога."""

    age_min = serializers.IntegerField(min_value=0)


class PetAgeSerializer(serializers.ModelSerializer):
    """Возраст питомца в полных месяцах."""

    class Meta:
        model = Pet
        fields = ("age_months",)
        extra_kwargs = {
            "age_months": {
                "min_value": 0,
                "error_messages": {"min_value": "Возраст не может быть отрицательным."},
            },
        }

    def update(self, instance, validated_data):
        instance.age_months = validated_data["age_months"]
        instance.save(update_fields=["age_months"])
        return instance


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
        validators = [
            UniqueTogetherValidator(
                queryset=AdoptionRequest.objects.all(),
                fields=("owner", "pet"),
                message="Вы уже подали заявку на этого питомца.",
            ),
        ]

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
