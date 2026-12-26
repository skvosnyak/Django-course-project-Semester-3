from rest_framework import serializers

from .models import Pet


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
