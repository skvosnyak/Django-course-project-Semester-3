from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet, ReadOnlyModelViewSet

from .filters import PetFilter
from .models import AdoptionRequest, Pet, Shelter
from .serializers import (
    AdoptionRequestSerializer,
    PetAdoptionRequestSerializer,
    PetAgeFilterSerializer,
    PetAgeSerializer,
    PetSerializer,
)


class PetPagination(PageNumberPagination):
    page_size = 10


class CanChangePetAge(BasePermission):
    """Доступ к редактированию возраста для сотрудников каталога."""

    def has_permission(self, request, view):
        return request.user.is_staff and request.user.has_perm("shelter.change_pet")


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
        if "shelter_id" in self.kwargs:
            shelter = get_object_or_404(Shelter, pk=self.kwargs["shelter_id"])
            queryset = queryset.filter(shelter=shelter)
        if self.action == "available":
            queryset = queryset.filter(accepting_requests=True)
        if self.action in ("list", "available") and "age_min" in self.request.query_params:
            params = PetAgeFilterSerializer(data=self.request.query_params)
            params.is_valid(raise_exception=True)
            queryset = queryset.filter(age_months__gte=params.validated_data["age_min"])
        return queryset

    @action(detail=False, methods=["get"])
    def available(self, request):
        """Питомцы с открытым приёмом заявок."""
        return self.list(request)

    @action(
        detail=True,
        methods=["get", "put"],
        authentication_classes=[SessionAuthentication],
        permission_classes=[CanChangePetAge],
        serializer_class=PetAgeSerializer,
        filter_backends=[],
    )
    def age(self, request, pk=None):
        """Просмотреть или изменить возраст в месяцах."""
        pet = self.get_object()
        if request.method == "PUT":
            serializer = self.get_serializer(pet, data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)
        return Response(self.get_serializer(pet).data)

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
