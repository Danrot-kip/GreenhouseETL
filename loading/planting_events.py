
from database.connection import get_connection


def detect_new_planting_events():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        print("\nPLANTING EVENT DETECTION")
        print("=" * 45)

        # 1. Get the latest snapshot date
        cursor.execute("""
            SELECT MAX(SnapshotDate)
            FROM dbo.Fact_AreaSnapshots;
        """)

        latest_date = cursor.fetchone()[0]

        if latest_date is None:
            raise Exception("No area snapshots found.")

        # 2. Get the previous snapshot date
        cursor.execute("""
            SELECT MAX(SnapshotDate)
            FROM dbo.Fact_AreaSnapshots
            WHERE SnapshotDate < ?;
        """, latest_date)

        previous_date = cursor.fetchone()[0]

        if previous_date is None:
            connection.rollback()
            print("No previous snapshot available.")
            print("Event detection will begin after")
            print("the next daily snapshot.")
            return

        print(f"Latest snapshot: {latest_date}")
        print(f"Previous snapshot: {previous_date}")

        # 3. Detect new planting events
        cursor.execute("""
            INSERT INTO dbo.Fact_PlantingEvents
            (
                bedId,
                PlantingDate,
                farm,
                blockName,
                product,
                SourceBatchID
            )
            SELECT
                current_snapshot.bedId,
                current_snapshot.plantingDate,
                current_snapshot.farm,
                current_snapshot.blockName,
                current_snapshot.product,
                current_schedule.SourceBatchID

            FROM dbo.Fact_AreaSnapshots current_snapshot

            LEFT JOIN dbo.Fact_AreaSnapshots previous_snapshot
                ON current_snapshot.bedId = previous_snapshot.bedId
                AND previous_snapshot.SnapshotDate = ?

            INNER JOIN dbo.Current_PlantingSchedule current_schedule
                ON current_snapshot.bedId = current_schedule.bedId

            WHERE current_snapshot.SnapshotDate = ?
              AND current_snapshot.plantingDate IS NOT NULL

              AND
              (
                  -- Bed appearing for the first time
                  previous_snapshot.bedId IS NULL

                  OR

                  -- Planting date has changed
                  ISNULL(current_snapshot.plantingDate, '19000101')
                    <> ISNULL(previous_snapshot.plantingDate, '19000101')

                  OR

                  -- Product has changed
                  ISNULL(current_snapshot.product, '')
                    <> ISNULL(previous_snapshot.product, '')
              )

              -- Prevent duplicate planting events
              AND NOT EXISTS
              (
                  SELECT 1
                  FROM dbo.Fact_PlantingEvents existing_event
                  WHERE existing_event.bedId = current_snapshot.bedId
                    AND existing_event.PlantingDate =
                        current_snapshot.plantingDate
                    AND ISNULL(existing_event.product, '')
                        = ISNULL(current_snapshot.product, '')
              );
        """, previous_date, latest_date)

        inserted_records = cursor.rowcount

        connection.commit()

        print("\nPLANTING EVENT DETECTION SUCCESSFUL")
        print("-----------------------------------")
        print(f"New planting events: {inserted_records}")

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nPLANTING EVENT DETECTION FAILED")
        print(f"Error: {error}")

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()
