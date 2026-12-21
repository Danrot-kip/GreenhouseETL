
import json

from config.settings import DB_SERVER, DB_NAME
from database.connection import get_connection
from transformation.transform import transform_records
from loading.warehouse import refresh_warehouse
from main import apply_restructuring_correction


# =============================================
# TEST CONFIGURATION
# =============================================

BATCH_ID = "98ae726e-ffc1-4761-8dba-b9b533a96258"
EXPECTED_RECORDS = 30394


def main():

    print("\nEXISTING STAGING BATCH - WAREHOUSE DRY RUN")
    print("=" * 55)

    # -----------------------------------------
    # STEP 1: VERIFY DATABASE
    # -----------------------------------------

    print(f"\nServer: {DB_SERVER}")
    print(f"Database: {DB_NAME}")

    if DB_NAME.lower() != "fdim":
        raise ValueError(
            f"Unexpected database: {DB_NAME}. Expected fdim."
        )

    # -----------------------------------------
    # STEP 2: READ EXISTING STAGING BATCH
    # -----------------------------------------

    print("\nSTEP 1: READING EXISTING STAGING BATCH")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT RawJson
            FROM dbo.Stg_PlantingSchedule
            WHERE BatchID = ?
            ORDER BY StagingID
        """, (BATCH_ID,))

        rows = cursor.fetchall()

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

    if len(rows) != EXPECTED_RECORDS:
        raise ValueError(
            f"Expected {EXPECTED_RECORDS:,} staging records, "
            f"but found {len(rows):,}. Test cancelled."
        )

    records = []

    for row in rows:

        if not row[0]:
            raise ValueError("A staging record has empty RawJson.")

        records.append(json.loads(row[0]))

    print(f"Existing batch: {BATCH_ID}")
    print(f"Records recovered: {len(records):,}")

    # -----------------------------------------
    # STEP 3: TRANSFORM RECORDS
    # -----------------------------------------

    print("\nSTEP 2: TRANSFORMING RECORDS")

    transformed_records = transform_records(records)

    if len(transformed_records) != len(records):
        raise ValueError("Transformation count mismatch.")

    bed_ids = [
        record.get("bedId")
        for record in transformed_records
    ]

    if None in bed_ids or len(bed_ids) != len(set(bed_ids)):
        raise ValueError("Missing or duplicate bed IDs detected.")

    print(f"Records transformed: {len(transformed_records):,}")

    # -----------------------------------------
    # STEP 4: APPLY RESTRUCTURING CORRECTION
    # -----------------------------------------

    print("\nSTEP 3: APPLYING RESTRUCTURING CORRECTION")

    apply_restructuring_correction(transformed_records)

    # -----------------------------------------
    # STEP 5: WAREHOUSE DRY RUN
    # -----------------------------------------

    print("\nSTEP 4: WAREHOUSE DRY RUN")

    result = refresh_warehouse(
        transformed_records,
        BATCH_ID,
        dry_run=True
    )

    # -----------------------------------------
    # STEP 6: REPORT
    # -----------------------------------------

    print("\nWAREHOUSE DRY RUN SUMMARY")
    print("=" * 55)

    for key, value in result.items():
        print(f"{key}: {value}")

    print("\nTEST FINISHED")
    print("No warehouse changes should have been committed.")


if __name__ == "__main__":
    main()
