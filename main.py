
from extraction.greenhouse_api import get_physical_planting_schedule
from transformation.transform import transform_records
from loading.staging import load_staging_records
from loading.warehouse import refresh_warehouse
from loading.snapshots import capture_daily_snapshot
from loading.planting_events import detect_new_planting_events
from loading.status_history import detect_bed_status_changes


def main():

    print("\nGREENHOUSE ETL FULL REFRESH")
    print("=" * 45)

    # 1. Extract latest approved API records
    print("\nSTEP 1: API EXTRACTION")

    records = get_physical_planting_schedule()

    if not records:
        raise ValueError("API returned no records. Refresh cancelled.")

    # 2. Transform and validate
    print("\nSTEP 2: TRANSFORMATION")

    transformed_records = transform_records(records)

    if len(transformed_records) != len(records):
        raise ValueError("Transformation count mismatch.")

    bed_ids = [record.get("bedId") for record in transformed_records]

    if None in bed_ids or len(bed_ids) != len(set(bed_ids)):
        raise ValueError("Invalid or duplicate bed IDs.")

    print(f"Records transformed: {len(transformed_records)}")

    # 3. Load original API records to staging
    print("\nSTEP 3: STAGING LOAD")

    batch_id = load_staging_records(records)

    print(f"Staging batch: {batch_id}")

    # 4. Refresh current warehouse
    print("\nSTEP 4: WAREHOUSE FULL REFRESH")

    result = refresh_warehouse(transformed_records, batch_id)

    print(result)

    # 5. Capture daily area snapshot
    print("\nSTEP 5: DAILY AREA SNAPSHOT")

    capture_daily_snapshot()

   # 6. Detect bed status changes

    print("\nSTEP 6: BED STATUS HISTORY")

    detect_bed_status_changes()

    # 7. Detect new planting events
    print("\nSTEP 6: PLANTING EVENT DETECTION")

    detect_new_planting_events()

    print("\nETL COMPLETED SUCCESSFULLY")
    print("=" * 45)


if __name__ == "__main__":
    main()
