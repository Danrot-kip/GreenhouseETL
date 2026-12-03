
from datetime import datetime


# ==========================================
# 1. DATE PLACEHOLDERS
# ==========================================

PLACEHOLDER_DATES = {
    "1900-01-01"
}

ERADICATION_PLACEHOLDER_DATES = {
    "1900-01-01",
    "1999-01-01"
}


# ==========================================
# 2. GENERAL DATE CLEANING
# ==========================================

def clean_date(value):
    """
    Convert date values into datetime objects.

    Return None for missing values and 1900-01-01.
    Preserve all other dates.
    """

    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        date_value = value

    else:
        try:
            date_value = datetime.fromisoformat(str(value).strip())
        except ValueError as error:
            raise ValueError(
                f"Invalid date value: {value}"
            ) from error

    if date_value.date().isoformat() in PLACEHOLDER_DATES:
        return None

    return date_value


# ==========================================
# 3. ERADICATION DATE CLEANING
# ==========================================

def clean_eradication_date(value, state):
    """
    Clean eradication dates based on the current state.

    E = Eradicated
    P = Productive
    V = Vegetative

    Only eradicated beds should retain actual
    eradication dates.
    """

    if value is None or value == "":
        return None

    state = str(state).strip().upper()

    # Productive and vegetative beds have
    # no actual eradication date.
    if state in ("P", "V"):
        return None

    # Parse the date.
    if isinstance(value, datetime):
        date_value = value
    else:
        try:
            date_value = datetime.fromisoformat(str(value).strip())
        except ValueError as error:
            raise ValueError(
                f"Invalid eradication date: {value}"
            ) from error

    # Remove known eradication placeholders.
    if (
        date_value.date().isoformat()
        in ERADICATION_PLACEHOLDER_DATES
    ):
        return None

    return date_value


# ==========================================
# 4. RECORD CLEANING
# ==========================================

def clean_record(record):
    """
    Clean one greenhouse planting schedule record.
    """

    cleaned = record.copy()

    # --------------------------------------
    # Clean general date fields
    # --------------------------------------

    date_fields = [
        "plantingDate",
        "graftingDate",
        "productionDate",
        "pruningDate"
    ]

    for field in date_fields:
        cleaned[field] = clean_date(
            cleaned.get(field)
        )

    # --------------------------------------
    # Clean eradication date separately
    # --------------------------------------

    cleaned["eradicationDate"] = clean_eradication_date(
        cleaned.get("eradicationDate"),
        cleaned.get("status")
    )

    # --------------------------------------
    # Trim text fields
    # --------------------------------------

    for key, value in cleaned.items():

        if isinstance(value, str):
            cleaned[key] = value.strip()

    return cleaned


# ==========================================
# 5. CLEAN MULTIPLE RECORDS
# ==========================================

def clean_records(records):
    """
    Clean a list of greenhouse schedule records.
    """

    return [
        clean_record(record)
        for record in records
    ]
