
from datetime import datetime


PLACEHOLDER_DATE = datetime(1900, 1, 1)


def clean_date(value):

    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        date_value = value
    else:
        date_value = datetime.fromisoformat(value)

    if date_value.date() == PLACEHOLDER_DATE.date():
        return None

    return date_value


def clean_record(record):

    cleaned = record.copy()

    date_fields = [
        "plantingDate",
        "graftingDate",
        "productionDate",
        "eradicationDate",
        "pruningDate"
    ]

    for field in date_fields:
        cleaned[field] = clean_date(cleaned.get(field))

    # Remove unwanted leading/trailing spaces from text
    for key, value in cleaned.items():
        if isinstance(value, str):
            cleaned[key] = value.strip()

    return cleaned
