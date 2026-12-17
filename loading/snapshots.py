
from database.connection import get_connection


def capture_daily_snapshot():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        # Confirm that the current warehouse contains data
        cursor.execute("""
            SELECT COUNT(*)
            FROM dbo.Current_PlantingSchedule;
        """)

        current_records = cursor.fetchone()[0]

        if current_records == 0:
            raise Exception("Current warehouse is empty. Snapshot cancelled.")

        # Remove today's earlier snapshot, if one exists
        cursor.execute("""
            DELETE FROM dbo.Fact_AreaSnapshots
            WHERE SnapshotDate = CAST(GETDATE() AS DATE);
        """)

        # Capture the latest warehouse state
        cursor.execute("""
            INSERT INTO dbo.Fact_AreaSnapshots
            (
                SnapshotDate,
                bedId,
                farm,
                blockName,
                product,
                variety,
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
                variety,
                status,
                plantingDate,
                areaMt2,
                greenhouseBedArea
            FROM dbo.Current_PlantingSchedule;
        """)

        inserted_records = cursor.rowcount

        if inserted_records != current_records:
            raise Exception(
                f"Snapshot count mismatch. "
                f"Expected {current_records}, inserted {inserted_records}."
            )

        connection.commit()

        print("\nDAILY AREA SNAPSHOT SUCCESSFUL")
        print("--------------------------------")
        print("Previous snapshot replaced for today.")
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
