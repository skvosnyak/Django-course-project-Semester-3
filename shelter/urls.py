from rest_framework.routers import DefaultRouter

from .views import AdoptionRequestViewSet, PetViewSet

router = DefaultRouter()
router.register("pets", PetViewSet)

router.register(
    "adoption-requests",
    AdoptionRequestViewSet,
    basename="adoption-request",
)

urlpatterns = router.urls
