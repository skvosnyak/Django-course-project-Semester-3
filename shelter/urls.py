from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import AdoptionRequestViewSet, PetViewSet

router = DefaultRouter()
router.register("pets", PetViewSet)

router.register(
    "adoption-requests",
    AdoptionRequestViewSet,
    basename="adoption-request",
)

urlpatterns = [
    path(
        "shelters/<int:shelter_id>/pets/",
        PetViewSet.as_view({"get": "list"}),
        name="shelter-pets",
    ),
    *router.urls,
]
