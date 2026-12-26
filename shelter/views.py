from rest_framework.permissions import AllowAny
from rest_framework.viewsets import ReadOnlyModelViewSet

from .models import Pet
from .serializers import PetSerializer


class PetViewSet(ReadOnlyModelViewSet):
    queryset = Pet.objects.select_related("shelter").order_by("name", "id")

    serializer_class = PetSerializer
    permission_classes = [AllowAny]
