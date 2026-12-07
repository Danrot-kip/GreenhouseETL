
from database.connection import get_connection


def capture_daily_snapshot():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        # Check whether today's snapshot already exists
        cursor.execute("""
            SELECT COUNT(*)
            FROM dbo.Fact_AreaSnapshots
            WHERE SnapshotDate = CAST(GETDATE() AS DATE);
        """)

        existing_records = cursor.fetchone()[0]

        if existing_records > 0:
            connection.rollback()

            print("DAILY SNAPSHOT ALREADY EXISTS")
            print(f"Existing records: {existing_records}")
            print("No duplicate snapshot created.")

            return

        # Capture the current warehouse data
        cursor.execute("""
            INSERT INTO dbo.Fact_AreaSnapshots
            (
                SnapshotDate,
                bedId,
                farm,
                blockName,
                product,
                status,
                plantingDate,
                areaMt2,
                greenhouseBedArea
            )
            SELECT
                CAST(GETDATE() AS DATE),
                bedId,
                farm,
                blockName,
                product,
                status,
                plantingDate,
                areaMt2,
                greenhouseBedArea
            FROM dbo.Current_PlantingSchedule;
        """)

        inserted_records = cursor.rowcount

        if inserted_records <= 0:
            raise Exception("No records were captured.")

        connection.commit()

        print("\nDAILY AREA SNAPSHOT SUCCESSFUL")
        print("--------------------------------")
        print(f"Records captured: {inserted_records}")

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nDAILY SNAPSHOT FAILED")
        print(f"Error: {error}")

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()
