
from extraction.greenhouse_api import get_physical_planting_schedule
from loading.staging import load_staging_records
from loading.warehouse import load_warehouse
from transformation.transform import transform_records


def main():

    print("\nGREENHOUSE PLANTING SCHEDULE ETL")
    print("=" * 50)

    # 1. Extract
    print("\nSTEP 1: API EXTRACTION")

    records = get_physical_planting_schedule()

    if not records:
        print("No records received. ETL stopped.")
        return

    # 2. Transform
    print("\nSTEP 2: DATA TRANSFORMATION")

    transformed_records = transform_records(records)

    if len(transformed_records) != len(records):
        raise ValueError("Transformation record count mismatch.")

    print(f"Records transformed: {len(transformed_records)}")

    # 3. Stage original API records
    print("\nSTEP 3: RAW STAGING LOAD")

    batch_id = load_staging_records(records)

    if not batch_id:
        raise RuntimeError("Staging load failed.")

    # 4. Load transformed records into warehouse
    print("\nSTEP 4: WAREHOUSE LOAD")

    warehouse_result = load_warehouse(
        transformed_records,
        batch_id
    )

    print("\nETL PIPELINE COMPLETED")
    print("=" * 50)
    print(f"Batch ID: {batch_id}")
    print(f"Extracted: {len(records)}")
    print(f"Transformed: {len(transformed_records)}")
    print(f"Inserted: {warehouse_result['inserted']}")
    print(f"Updated: {warehouse_result['updated']}")
    print(f"Unchanged: {warehouse_result['unchanged']}")


if __name__ == "__main__":
    main()
