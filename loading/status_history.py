
from database.connection import get_connection


def detect_bed_status_changes():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        print("\nBED STATUS HISTORY DETECTION")
        print("=" * 45)

        # 1. Get the two latest snapshot dates
        cursor.execute("""
            SELECT DISTINCT TOP 2 SnapshotDate
            FROM dbo.Fact_AreaSnapshots
            ORDER BY SnapshotDate DESC;
        """)

        dates = [row[0] for row in cursor.fetchall()]

        if len(dates) < 2:
            print("Two snapshots are required.")
            connection.rollback()
            return

        latest_date = dates[0]
        previous_date = dates[1]

        print(f"Latest snapshot: {latest_date}")
        print(f"Previous snapshot: {previous_date}")

        # 2. Detect status, product and variety changes
        cursor.execute("""
            INSERT INTO dbo.Fact_BedStatusHistory
            (
                bedId,
                PreviousStatus,
                NewStatus,
                PreviousProduct,
                NewProduct,
                PreviousVariety,
                NewVariety,
                blockName,
                StatusChangeDate,
                EradicationDate,
                ChangeType,
                SourceBatchID
            )
            SELECT
                current_snapshot.bedId,
                previous_snapshot.status,
                current_snapshot.status,
                previous_snapshot.product,
                current_snapshot.product,
                previous_snapshot.variety,
                current_snapshot.variety,
                current_snapshot.blockName,
                current_snapshot.SnapshotDate,
                TRY_CONVERT(
                    DATE,
                    current_schedule.eradicationDate
                ),
                'DETECTED_CHANGE',
                current_schedule.SourceBatchID

            FROM dbo.Fact_AreaSnapshots current_snapshot

            INNER JOIN dbo.Fact_AreaSnapshots previous_snapshot
                ON current_snapshot.bedId = previous_snapshot.bedId
                AND previous_snapshot.SnapshotDate = ?

            INNER JOIN dbo.Current_PlantingSchedule current_schedule
                ON current_snapshot.bedId = current_schedule.bedId

            WHERE current_snapshot.SnapshotDate = ?

              AND
              (
                  ISNULL(current_snapshot.status, '')
                    <> ISNULL(previous_snapshot.status, '')

                  OR

                  ISNULL(current_snapshot.product, '')
                    <> ISNULL(previous_snapshot.product, '')

                  OR

                  ISNULL(current_snapshot.variety, '')
                    <> ISNULL(previous_snapshot.variety, '')
              )

              AND NOT EXISTS
              (
                  SELECT 1
                  FROM dbo.Fact_BedStatusHistory history
                  WHERE history.bedId = current_snapshot.bedId
                    AND history.StatusChangeDate =
                        current_snapshot.SnapshotDate
              );
        """, previous_date, latest_date)

        inserted = cursor.rowcount

        connection.commit()

        print("\nSTATUS HISTORY UPDATED")
        print("----------------------")
        print(f"New changes recorded: {inserted}")

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nSTATUS HISTORY FAILED")
        print(f"Error: {error}")

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()
