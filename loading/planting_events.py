
from database.connection import get_connection



def detect_new_planting_events(
    excluded_bed_ids=None,
    replacement_bed_ids=None
):
    """
    Detect new planting events by comparing the latest two
    daily area snapshots.

    excluded_bed_ids:
        Completely excluded from planting event detection.

    replacement_bed_ids:
        Excluded only on first appearance. Future planting
        date, product, or variety changes remain eligible.
    """

    connection = None
    cursor = None

    excluded_ids = sorted(set(excluded_bed_ids or []))
    replacement_ids = sorted(set(replacement_bed_ids or []))

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        print("\nPLANTING EVENT DETECTION")
        print("=" * 45)

        # 1. Get latest snapshot date
        cursor.execute("""
            SELECT MAX(SnapshotDate)
            FROM dbo.Fact_AreaSnapshots;
        """)

        latest_date = cursor.fetchone()[0]

        if latest_date is None:
            raise Exception("No area snapshots found.")

        # 2. Get previous snapshot date
        cursor.execute("""
            SELECT MAX(SnapshotDate)
            FROM dbo.Fact_AreaSnapshots
            WHERE SnapshotDate < ?;
        """, latest_date)

        previous_date = cursor.fetchone()[0]

        if previous_date is None:
            connection.rollback()
            print("No previous snapshot available.")
            return

        print(f"Latest snapshot: {latest_date}")
        print(f"Previous snapshot: {previous_date}")

        # 3. Prepare exclusion clauses
        exclusion_clauses = []

        parameters = [
            previous_date,
            latest_date
        ]

        # Completely exclude date-correction IDs
        if excluded_ids:
            placeholders = ", ".join(
                "?" for _ in excluded_ids
            )

            exclusion_clauses.append(
                f"current_snapshot.bedId NOT IN ({placeholders})"
            )

            parameters.extend(excluded_ids)

            print(
                "Completely excluded IDs:",
                len(excluded_ids)
            )

        # Exclude reconstruction IDs only on first appearance
        if replacement_ids:
            placeholders = ", ".join(
                "?" for _ in replacement_ids
            )

            exclusion_clauses.append(f"""
                (
                    current_snapshot.bedId NOT IN ({placeholders})
                    OR previous_snapshot.bedId IS NOT NULL
                )
            """)

            parameters.extend(replacement_ids)

            print(
                "Replacement IDs protected from first appearance:",
                len(replacement_ids)
            )

        exclusion_clause = ""

        if exclusion_clauses:
            exclusion_clause = (
                " AND " + " AND ".join(exclusion_clauses)
            )

        # 4. Detect new planting events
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
                  previous_snapshot.bedId IS NULL

                  OR ISNULL(current_snapshot.plantingDate, '19000101')
                     <> ISNULL(previous_snapshot.plantingDate, '19000101')

                  OR ISNULL(current_snapshot.product, '')
                     <> ISNULL(previous_snapshot.product, '')

                  OR ISNULL(current_snapshot.variety, '')
                     <> ISNULL(previous_snapshot.variety, '')
              )

              {exclusion_clause}

              AND NOT EXISTS
              (
                  SELECT 1
                  FROM dbo.Fact_PlantingEvents existing_event
                  WHERE existing_event.bedId =
                        current_snapshot.bedId

                    AND existing_event.PlantingDate =
                        current_snapshot.plantingDate

                    AND ISNULL(existing_event.product, '')
                        = ISNULL(current_snapshot.product, '')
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
