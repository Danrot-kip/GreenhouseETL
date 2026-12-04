
from extraction.greenhouse_api import get_physical_planting_schedule
from transformation.transform import transform_records
from database.connection import get_connection
from loading.warehouse import DATA_FIELDS, BED_KEY, values_equal


def main():

    print("\nCHECKING CHANGED BED RECORDS")
    print("=" * 45)

    api_records = get_physical_planting_schedule()
    transformed_records = transform_records(api_records)

    api_by_id = {
        record[BED_KEY]: record
        for record in transformed_records
    }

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
        row[DATA_FIELDS.index(BED_KEY)]: dict(zip(DATA_FIELDS, row))
        for row in warehouse_records
    }

    new_ids = set(api_by_id) - set(warehouse_by_id)
    missing_ids = set(warehouse_by_id) - set(api_by_id)

    changed_ids = []
    unchanged = 0

    for bed_id in set(api_by_id) & set(warehouse_by_id):

        new_record = api_by_id[bed_id]
        old_record = warehouse_by_id[bed_id]

        changed = any(
            not values_equal(old_record[field], new_record.get(field))
            for field in DATA_FIELDS
        )

        if changed:
            changed_ids.append(bed_id)
        else:
            unchanged += 1

    print("\nFULL COMPARISON SUMMARY")
    print("=" * 45)
    print(f"API records:              {len(api_by_id):,}")
    print(f"Warehouse records:        {len(warehouse_by_id):,}")
    print(f"New beds:                 {len(new_ids):,}")
    print(f"Changed existing beds:    {len(changed_ids):,}")
    print(f"Unchanged existing beds:  {unchanged:,}")
    print(f"Missing from API:         {len(missing_ids):,}")

    print("\nCOMPARISON COMPLETED")
    print("=" * 45)


if __name__ == "__main__":
    main()
