
from collections import defaultdict

from extraction.greenhouse_api import get_physical_planting_schedule
from transformation.transform import transform_records
from database.connection import get_connection
from loading.warehouse import DATA_FIELDS, BED_KEY, values_equal

# Reuse the exact restructuring correction from main.py.
from main import (
    apply_restructuring_correction,
    RESTRUCTURED_BED_IDS
)


# ==================================================
# REPORTING PERIOD
# ==================================================

WEEK_START = "2026-11-30"
WEEK_END = "2026-12-07"


# ==================================================
# MAIN COMPARISON
# ==================================================

def main():

    print("\nCHECKING CHANGED BED RECORDS")
    print("=" * 50)

    # ----------------------------------------------
    # 1. API EXTRACTION
    # ----------------------------------------------

    api_records = get_physical_planting_schedule()

    if not api_records:
        raise ValueError("API returned no records.")

    print(f"API records extracted: {len(api_records):,}")

    # ----------------------------------------------
    # 2. TRANSFORMATION
    # ----------------------------------------------

    transformed_records = transform_records(api_records)

    if len(transformed_records) != len(api_records):
        raise ValueError("Transformation count mismatch.")

    # ----------------------------------------------
    # 3. APPLY KNOWN RESTRUCTURING CORRECTION
    # ----------------------------------------------

    apply_restructuring_correction(transformed_records)

    api_by_id = {
        record[BED_KEY]: record
        for record in transformed_records
    }

    # ----------------------------------------------
    # 4. READ CURRENT WAREHOUSE
    # ----------------------------------------------

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(f"""
            SELECT {", ".join(DATA_FIELDS)}
            FROM dbo.Current_PlantingSchedule
        """)

        warehouse_records = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    warehouse_by_id = {
        row[DATA_FIELDS.index(BED_KEY)]:
            dict(zip(DATA_FIELDS, row))
        for row in warehouse_records
    }

    # ----------------------------------------------
    # 5. IDENTIFY NEW AND MISSING BEDS
    # ----------------------------------------------

    api_ids = set(api_by_id)
    warehouse_ids = set(warehouse_by_id)

    new_ids = api_ids - warehouse_ids
    missing_ids = warehouse_ids - api_ids
    common_ids = api_ids & warehouse_ids

    replacement_new_ids = (
        RESTRUCTURED_BED_IDS & new_ids
    )

    other_new_ids = (
        new_ids - RESTRUCTURED_BED_IDS
    )

    # ----------------------------------------------
    # 6. COMPARE EXISTING BED RECORDS BY FIELD
    # ----------------------------------------------

    changed_ids = []
    unchanged = 0

    changed_field_counts = {
        field: 0 for field in DATA_FIELDS
    }

    changed_samples = []

    for bed_id in sorted(common_ids):

        new_record = api_by_id[bed_id]
        old_record = warehouse_by_id[bed_id]

        differences = {}

        for field in DATA_FIELDS:

            old_value = old_record.get(field)
            new_value = new_record.get(field)

            if not values_equal(old_value, new_value):

                changed_field_counts[field] += 1

                differences[field] = (
                    old_value,
                    new_value
                )

        if differences:

            changed_ids.append(bed_id)

            if len(changed_samples) < 10:
                changed_samples.append(
                    (bed_id, new_record.get("blockName"), differences)
                )

        else:
            unchanged += 1

    # ----------------------------------------------
    # 7. FULL COMPARISON SUMMARY
    # ----------------------------------------------

    print("\nFULL COMPARISON SUMMARY")
    print("=" * 50)

    print(f"API records:                  {len(api_by_id):,}")
    print(f"Warehouse records:            {len(warehouse_by_id):,}")
    print(f"New bed IDs:                  {len(new_ids):,}")
    print(f"  Replacement IDs:            {len(replacement_new_ids):,}")
    print(f"  Other new IDs:              {len(other_new_ids):,}")
    print(f"Changed existing beds:        {len(changed_ids):,}")
    print(f"Unchanged existing beds:      {unchanged:,}")
    print(f"Missing from API:             {len(missing_ids):,}")

    # ----------------------------------------------
    # 8. CHANGED FIELD BREAKDOWN
    # ----------------------------------------------

    print("\nCHANGED FIELD BREAKDOWN")
    print("=" * 50)

    print("Field counts represent beds changed in each field.")
    print("A bed may appear in more than one field count.\n")

    sorted_fields = sorted(
        changed_field_counts.items(),
        key=lambda item: item[1],
        reverse=True
    )

    for field, count in sorted_fields:

        if count > 0:
            print(f"{field:28} {count:,}")

    # ----------------------------------------------
    # 9. SHOW SAMPLE CHANGED RECORDS
    # ----------------------------------------------

    print("\nSAMPLE OF CHANGED RECORDS")
    print("=" * 50)

    for bed_id, block_name, differences in changed_samples:

        print(f"\nBed ID: {bed_id} | Block: {block_name}")

        for field, values in differences.items():

            old_value, new_value = values

            print(
                f"  {field}: "
                f"{old_value!r} -> {new_value!r}"
            )

    # ----------------------------------------------
    # 10. GET ALREADY RECORDED PLANTING EVENTS
    # ----------------------------------------------

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT bedId, PlantingDateOnly
            FROM dbo.Fact_PlantingEvents
            WHERE PlantingDateOnly >= ?
              AND PlantingDateOnly < ?
        """, WEEK_START, WEEK_END)

        recorded_events = {
            (row[0], row[1].strftime("%Y-%m-%d"))
            for row in cursor.fetchall()
        }

    finally:
        cursor.close()
        connection.close()

    # ----------------------------------------------
    # 11. IDENTIFY CURRENT API PLANTINGS
    # ----------------------------------------------

    api_recent_plantings = []

    for record in transformed_records:

        planting_date = record.get("plantingDate")
        status = record.get("status")

        if planting_date is None:
            continue

        planting_date = planting_date.strftime("%Y-%m-%d")

        if (
            WEEK_START <= planting_date < WEEK_END
            and status in ("PRODUCTIVE", "VEGETATIVE")
        ):

            api_recent_plantings.append({
                "bedId": record[BED_KEY],
                "plantingDate": planting_date,
                "blockName": record.get("blockName"),
                "product": record.get("product"),
                "status": status
            })

    # ----------------------------------------------
    # 12. FIND POTENTIALLY MISSED EVENTS
    # ----------------------------------------------

    missed_events = [
        record
        for record in api_recent_plantings
        if (
            record["bedId"],
            record["plantingDate"]
        ) not in recorded_events
    ]

    already_recorded = (
        len(api_recent_plantings) - len(missed_events)
    )

    print("\nWEEKLY PLANTING EVENT RECONCILIATION")
    print("=" * 50)

    print(f"Period:                    {WEEK_START} to {WEEK_END}")
    print(f"API plantings:              {len(api_recent_plantings):,}")
    print(f"Already recorded:           {already_recorded:,}")
    print(f"Potentially missed:         {len(missed_events):,}")

    # ----------------------------------------------
    # 13. GROUP POTENTIAL MISSES
    # ----------------------------------------------

    grouped_misses = defaultdict(int)

    for record in missed_events:

        key = (
            record["plantingDate"],
            record["blockName"],
            record["product"]
        )

        grouped_misses[key] += 1

    print("\nPOTENTIAL MISSES BY DATE, BLOCK AND PRODUCT")
    print("=" * 65)

    for key, count in sorted(grouped_misses.items()):

        planting_date, block_name, product = key

        print(
            f"{planting_date} | "
            f"{block_name:12} | "
            f"{product:20} | "
            f"{count:4} beds"
        )

    # ----------------------------------------------
    # 14. SHOW CANDIDATE BED IDS
    # ----------------------------------------------

    print("\nPOTENTIALLY MISSED BED IDs")
    print("=" * 50)

    for record in missed_events:

        print(
            f"{record['bedId']} | "
            f"{record['plantingDate']} | "
            f"{record['blockName']} | "
            f"{record['product']} | "
            f"{record['status']}"
        )

    # ----------------------------------------------
    # 15. OLD BED RECORDS MISSING FROM API
    # ----------------------------------------------

    print("\nALL NEW BED RECORDS")
    print("=" * 55)

    for bed_id in sorted(new_ids):
        record = api_by_id[bed_id]

        print(
            f"Bed ID: {bed_id} | "
            f"Block: {record.get('blockName')} | "
            f"Bed: {record.get('bed')} | "
            f"Product: {record.get('product')} | "
            f"Status: {record.get('status')} | "
            f"Planting Date: {record.get('plantingDate')} | "
            f"Net Area: {record.get('areaMt2')} | "
            f"Gross Area: {record.get('greenhouseBedArea')}"
        )
    print("\nOLD BED RECORDS MISSING FROM API")
    print("=" * 50)

    for bed_id in sorted(missing_ids):

        record = warehouse_by_id[bed_id]

        print(
            f"{bed_id} | "
            f"{record.get('blockName')} | "
            f"Bed {record.get('bed')} | "
            f"{record.get('product')} | "
            f"{record.get('plantingDate')}"
        )

    # ----------------------------------------------
    # 16. REPLACEMENT BED VALIDATION
    # ----------------------------------------------

    print("\nBL 009 RESTRUCTURING VALIDATION")
    print("=" * 50)

    for bed_id in sorted(RESTRUCTURED_BED_IDS):

        record = api_by_id[bed_id]

        print(
            f"{bed_id} | "
            f"{record.get('blockName')} | "
            f"{record.get('product')} | "
            f"{record.get('plantingDate')}"
        )

    # ----------------------------------------------
    # 17. COMPLETION
    # ----------------------------------------------

    print("\nCOMPARISON COMPLETED")
    print("=" * 50)

    print("No warehouse records were modified.")


# ==================================================
# EXECUTION
# ==================================================

if __name__ == "__main__":
    main()
