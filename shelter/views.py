from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet, ReadOnlyModelViewSet

from .filters import PetFilter
from .models import AdoptionRequest, Pet
from .serializers import (
    AdoptionRequestSerializer,
    PetAdoptionRequestSerializer,
    PetSerializer,
)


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

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "available":
            return queryset.filter(accepting_requests=True)
        return queryset

    @action(detail=False, methods=["get"])
    def available(self, request):
        """Питомцы с открытым приёмом заявок."""
        return self.list(request)

    @action(
        detail=True,
        methods=["post"],
        url_path="create-adoption-requests",
        authentication_classes=[SessionAuthentication],
        permission_classes=[IsAuthenticated],
        serializer_class=PetAdoptionRequestSerializer,
        filter_backends=[],
    )
    def create_adoption_requests(self, request, pk=None):
        """Подать заявку на знакомство с питомцем из адреса запроса."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = serializer.save()
        return Response(
            AdoptionRequestSerializer(application).data,
            status=status.HTTP_201_CREATED,
        )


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
