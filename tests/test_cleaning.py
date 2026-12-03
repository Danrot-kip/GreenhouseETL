
from datetime import datetime

from transformation.cleaning import (
    clean_date,
    clean_eradication_date,
    clean_record,
    clean_records
)


# ==========================================
# TEST 1: GENERAL DATE CLEANING
# ==========================================

def test_clean_date():

    assert clean_date("1900-01-01") is None

    assert clean_date("2026-12-02") == datetime(2026, 12, 2)

    assert clean_date(None) is None

    print("PASS: General date cleaning")


# ==========================================
# TEST 2: ERADICATION DATE CLEANING
# ==========================================

def test_eradication_date():

    assert clean_eradication_date(
        "2026-11-28", "E"
    ) == datetime(2026, 11, 28)

    assert clean_eradication_date(
        "1900-01-01", "E"
    ) is None

    assert clean_eradication_date(
        "1999-01-01", "P"
    ) is None

    assert clean_eradication_date(
        "1900-01-01", "V"
    ) is None

    assert clean_eradication_date(
        "2026-11-28", "P"
    ) is None

    print("PASS: Eradication date cleaning")


# ==========================================
# TEST 3: RECORD CLEANING
# ==========================================

def test_clean_record():

    record = {
        "status": "E",
        "product": " ROSES ",
        "plantingDate": "1900-01-01",
        "eradicationDate": "2026-11-28",
        "graftingDate": "1900-01-01",
        "productionDate": "2026-01-15",
        "pruningDate": None
    }

    cleaned = clean_record(record)

    assert cleaned["plantingDate"] is None
    assert cleaned["graftingDate"] is None

    assert cleaned["eradicationDate"] == datetime(2026, 11, 28)

    assert cleaned["productionDate"] == datetime(2026, 1, 15)

    assert cleaned["product"] == "ROSES"

    print("PASS: Record cleaning")


# ==========================================
# TEST 4: MULTIPLE RECORDS
# ==========================================

def test_clean_records():

    records = [
        {
            "status": "E",
            "plantingDate": "1900-01-01",
            "eradicationDate": "2026-11-28"
        },
        {
            "status": "P",
            "plantingDate": "2026-12-02",
            "eradicationDate": "1999-01-01"
        }
    ]

    cleaned = clean_records(records)

    assert len(cleaned) == 2
    assert cleaned[0]["plantingDate"] is None
    assert cleaned[1]["eradicationDate"] is None

    print("PASS: Multiple record cleaning")


# ==========================================
# RUN ALL TESTS
# ==========================================

if __name__ == "__main__":

    test_clean_date()
    test_eradication_date()
    test_clean_record()
    test_clean_records()

    print("\nALL CLEANING TESTS PASSED")
