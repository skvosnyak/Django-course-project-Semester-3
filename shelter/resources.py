"""Колонки каталога питомцев для Excel."""

from import_export import fields, resources, widgets


class PetResource(resources.Resource):
    """Одна строка на питомца, с числовыми ID и возрастом."""

    pet_id = fields.Field(
        attribute="pk", column_name="ID", widget=widgets.IntegerWidget(coerce_to_string=False),
    )
    name = fields.Field(attribute="name", column_name="Кличка")
    shelter = fields.Field(attribute="shelter__name", column_name="Приют")
    species = fields.Field(column_name="Вид")
    age_months = fields.Field(
        attribute="age_months", column_name="Возраст, мес.",
        widget=widgets.IntegerWidget(coerce_to_string=False),
    )
    vaccinated = fields.Field(column_name="Привит")
    accepting_requests = fields.Field(column_name="Приём заявок")

    def dehydrate_species(self, pet):
        """Сохранить исходное значение для видов без перевода."""
        names = {"cat": "Кошка", "dog": "Собака", "rabbit": "Кролик"}
        return names.get(pet.species, pet.species)

    def dehydrate_vaccinated(self, pet):
        """Показать отметку о прививке."""
        return "Да" if pet.vaccinated else "Нет"

    def dehydrate_accepting_requests(self, pet):
        """Показать статус приёма заявок."""
        return "Открыт" if pet.accepting_requests else "Закрыт"

    def export_field(self, field, instance, **kwargs):
        """Не давать Excel интерпретировать текст карточки как формулу."""
        value = super().export_field(field, instance, **kwargs)
        if isinstance(value, str) and value.startswith("="):
            return "'" + value
        return value
