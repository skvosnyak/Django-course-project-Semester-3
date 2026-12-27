"""Подборки питомцев для знакомства."""

from django.db.models import Q

from .models import Pet

YOUNG_MAX_MONTHS = 12


def available_cats_or_young(shelter):
    """Кошки любого возраста и молодые питомцы выбранного приюта."""
    return Pet.objects.filter(
        Q(shelter=shelter)
        & (Q(species="cat") | Q(age_months__lte=YOUNG_MAX_MONTHS))
        & ~Q(accepting_requests=False)
    ).order_by("name", "id")


def available_vaccinated_cats_and_dogs():
    """Привитые кошки и собаки с открытым приёмом во всех приютах."""
    return Pet.objects.filter(
        (Q(species="cat") | Q(species="dog"))
        & Q(accepting_requests=True)
        & ~Q(vaccinated=False)
    ).order_by("name", "id")
