from django_filters import rest_framework as filters

from .models import Pet


class PetFilter(filters.FilterSet):
    age_max = filters.NumberFilter(
        field_name="age_months",
        lookup_expr="lte",
    )

    class Meta:
        model = Pet
        fields = (
            "shelter",
            "species",
            "vaccinated",
            "accepting_requests",
        )
