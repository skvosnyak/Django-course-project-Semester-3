"""Рабочие формы для сотрудников приютов."""

from django.contrib import admin
from django.db.models import Count
from import_export.admin import ExportMixin
from import_export.formats.base_formats import XLSX
from simple_history.admin import SimpleHistoryAdmin

from .models import AdoptionRequest, Pet, Shelter
from .resources import PetResource


class PetInline(admin.TabularInline):
    """Карточки питомцев в форме приюта."""

    model = Pet
    fields = ("name", "species", "age_months", "vaccinated", "accepting_requests")
    extra = 0
    show_change_link = True


@admin.register(Shelter)
class ShelterAdmin(admin.ModelAdmin):
    """Поиск приюта и просмотр его питомцев."""

    list_display = ("name", "pet_count")
    search_fields = ("name",)
    inlines = (PetInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(total_pets=Count("pets"))

    @admin.display(description="Питомцев", ordering="total_pets")
    def pet_count(self, obj):
        """Количество питомцев в приюте."""
        return obj.total_pets


@admin.register(Pet)
class PetAdmin(ExportMixin, SimpleHistoryAdmin):
    """Поиск, редактирование и выгрузка карточек питомцев."""

    resource_classes = (PetResource,)
    export_formats = (XLSX,)
    skip_export_form = True

    list_display = ("name", "shelter", "species", "age_months", "vaccinated",
                    "accepting_requests")
    list_select_related = ("shelter",)
    history_list_display = ("age_months", "accepting_requests")
    list_filter = ("shelter", "species", "vaccinated", "accepting_requests")
    search_fields = ("name", "shelter__name")
    ordering = ("name", "id")
    fieldsets = (
        ("Карточка питомца", {"fields": ("name", "shelter", "species", "age_months")}),
        ("Вакцинация и знакомство", {"fields": ("vaccinated", "accepting_requests")}),
    )

    def has_export_permission(self, request):
        """Для экспорта требуется доступ к просмотру питомцев."""
        return self.has_view_permission(request)

    def get_export_queryset(self, request):
        """Сохранить отбор в админке и сгруппировать строки по приютам."""
        return super().get_export_queryset(request).order_by("shelter__name", "name", "id")


@admin.register(AdoptionRequest)
class AdoptionRequestAdmin(admin.ModelAdmin):
    """Поиск заявок по питомцу или заявителю."""

    list_display = ("pet", "owner", "message")
    list_select_related = ("pet__shelter", "owner")
    search_fields = ("pet__name", "owner__username", "message")
    list_filter = ("pet__shelter",)
