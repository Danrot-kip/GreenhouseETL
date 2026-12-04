
from extraction.greenhouse_api import get_physical_planting_schedule
from database.connection import get_connection


def main():

    print("\nCOMPARING API WITH CURRENT WAREHOUSE")
    print("=" * 50)

    # Extract API records without loading them.
    api_records = get_physical_planting_schedule()

    api_ids = {
        record.get("bedId")
        for record in api_records
    }

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT bedId
            FROM dbo.Current_PlantingSchedule
        """)

        warehouse_ids = {
            row[0]
            for row in cursor.fetchall()
        }

    finally:
        cursor.close()
        connection.close()

    # Compare the two sets.
    new_ids = api_ids - warehouse_ids
    missing_ids = warehouse_ids - api_ids

    print("\nCOMPARISON RESULTS")
    print("-" * 50)
    print(f"API records: {len(api_ids)}")
    print(f"Warehouse records: {len(warehouse_ids)}")
    print(f"New bed IDs in API: {len(new_ids)}")
    print(f"Warehouse IDs missing from API: {len(missing_ids)}")

    print("\nNEW BED IDs")
    print("-" * 50)

    for bed_id in sorted(new_ids):
        print(bed_id)

    print("\nWAREHOUSE IDs MISSING FROM API")
    print("-" * 50)

    for bed_id in sorted(missing_ids):
        print(bed_id)


if __name__ == "__main__":
    main()
