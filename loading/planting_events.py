
from database.connection import get_connection


def detect_new_planting_events(excluded_bed_ids=None):
    """
    Detect new planting events by comparing the
    latest two daily area snapshots.

    Excluded IDs are ignored on their first appearance.
    They remain eligible for future planting events when
    their planting date, product, or variety changes.
    """

    connection = None
    cursor = None

    excluded_ids = sorted(set(excluded_bed_ids or []))

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        print("\nPLANTING EVENT DETECTION")
        print("=" * 45)

        # --------------------------------------
        # 1. Get the latest snapshot date
        # --------------------------------------

        cursor.execute("""
            SELECT MAX(SnapshotDate)
            FROM dbo.Fact_AreaSnapshots;
        """)

        latest_date = cursor.fetchone()[0]

        if latest_date is None:
            raise Exception("No area snapshots found.")

        # --------------------------------------
        # 2. Get the previous snapshot date
        # --------------------------------------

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

        # --------------------------------------
        # 3. Prepare replacement ID exclusion
        # --------------------------------------

        exclusion_clause = ""

        parameters = [
            previous_date,
            latest_date
        ]

        if excluded_ids:

            placeholders = ", ".join(
                "?" for _ in excluded_ids
            )

            exclusion_clause = f"""
                AND
                (
                    current_snapshot.bedId NOT IN ({placeholders})
                    OR previous_snapshot.bedId IS NOT NULL
                )
            """

            parameters.extend(excluded_ids)

            print(
                "Replacement IDs protected from "
                f"first-appearance events: {len(excluded_ids)}"
            )

        # --------------------------------------
        # 4. Detect new planting events
        # --------------------------------------

        event_sql = f"""
            INSERT INTO dbo.Fact_PlantingEvents
            (
                bedId,
                PlantingDate,
                farm,
                blockName,
                product,
                plantQuantity,
                variety,
                SourceBatchID
            )
            SELECT
                current_snapshot.bedId,
                current_snapshot.plantingDate,
                current_snapshot.farm,
                current_snapshot.blockName,
                current_snapshot.product,
                current_schedule.plantQuantity,
                current_schedule.variety,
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

                  OR

                  -- Variety has changed
                  ISNULL(current_snapshot.variety, '')
                    <> ISNULL(previous_snapshot.variety, '')
              )

              {exclusion_clause}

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

                    AND ISNULL(existing_event.variety, '')
                        = ISNULL(current_schedule.variety, '')
              );
        """

        cursor.execute(event_sql, *parameters)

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
