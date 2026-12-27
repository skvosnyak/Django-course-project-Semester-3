from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins
from rest_framework.authentication import SessionAuthentication
from rest_framework.filters import SearchFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.viewsets import GenericViewSet, ReadOnlyModelViewSet

from .filters import PetFilter
from .models import AdoptionRequest, Pet
from .serializers import AdoptionRequestSerializer, PetSerializer


class PetPagination(PageNumberPagination):
    page_size = 10


class PetViewSet(ReadOnlyModelViewSet):
    queryset = Pet.objects.select_related("shelter").order_by("name", "id")

    serializer_class = PetSerializer
    permission_classes = [AllowAny]
    pagination_class = PetPagination
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_class = PetFilter
    search_fields = ("name",)


class AdoptionRequestViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    serializer_class = AdoptionRequestSerializer
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return AdoptionRequest.objects.filter(owner=self.request.user).order_by("id")
