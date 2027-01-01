import csv

from django.http import HttpResponse


def spreadsheet_text(value: str) -> str:
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def build_event_registrations_csv_response(event, registrations):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="event-{event.pk}-registrations.csv"'

    writer = csv.writer(response)
    writer.writerow(["Имя", "Фамилия", "Email", "Тип билета", "Дата регистрации"])
    for reg in registrations:
        writer.writerow(
            [
                spreadsheet_text(reg.first_name),
                spreadsheet_text(reg.last_name),
                spreadsheet_text(reg.email),
                reg.get_ticket_type_display(),
                reg.created_at.isoformat(),
            ]
        )

    return response
