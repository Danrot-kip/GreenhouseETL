
from extraction.greenhouse_api import get_physical_planting_schedule
from loading.staging import load_staging_records


def main():

    print("STARTING GREENHOUSE STAGING ETL")
    print("=" * 45)

    # Step 1: Extract original API records
    records = get_physical_planting_schedule()

    # Step 2: Load original records into SQL staging
    batch_id = load_staging_records(records)

    if batch_id:
        print("\nETL STAGING COMPLETED")
        print(f"Batch ID: {batch_id}")


if __name__ == "__main__":
    main()

