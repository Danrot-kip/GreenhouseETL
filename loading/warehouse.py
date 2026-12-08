
import json
from datetime import datetime
from decimal import Decimal, InvalidOperation

from database.connection import get_connection
from transformation.transform import transform_records


# ==========================================
# WAREHOUSE FIELD DEFINITIONS
# ==========================================

DATA_FIELDS = [
    "productId",
    "blockId",
    "greenhouseId",
    "bedId",
    "varietyId",
    "sectionId",
    "farm",
    "product",
    "block",
    "blockName",
    "greenhouse",
    "bed",
    "suffix",
    "plantQuantity",
    "initialPlantQuantity",
    "variety",
    "color",
    "plantingYear",
    "week",
    "plantingDate",
    "graftingDate",
    "productionDate",
    "eradicationDate",
    "status",
    "areaMt2",
    "section",
    "greenhouseBedArea",
    "uprootingYear",
    "scheduledUprootingWeek",
    "scheduledUprootingYear",
    "pruningDate"
]

BED_KEY = "bedId"


# ==========================================
# VALUE COMPARISON
# ==========================================

def values_equal(old_value, new_value):
    """
    Compare database and API values safely.

    Handles Decimal versus float differences
    without incorrectly identifying equal
    numeric values as changes.
    """

    if old_value is None and new_value is None:
        return True

    if old_value is None or new_value is None:
        return False

    numeric_types = (int, float, Decimal)

    if (
        isinstance(old_value, numeric_types)
        and not isinstance(old_value, bool)
        and isinstance(new_value, numeric_types)
        and not isinstance(new_value, bool)
    ):
        try:
            return (
                Decimal(str(old_value))
                == Decimal(str(new_value))
            )
        except (InvalidOperation, ValueError):
            pass

    return old_value == new_value


# ==========================================
# DAILY INCREMENTAL WAREHOUSE LOAD
# ==========================================

def load_warehouse(records, batch_id):

    if not records:
        raise ValueError("No transformed records supplied.")

    if not batch_id:
        raise ValueError("Batch ID is required.")

    # Check incoming bed IDs.
    incoming_ids = [record.get(BED_KEY) for record in records]

    if None in incoming_ids:
        raise ValueError("A record has a missing bedId.")

    if len(incoming_ids) != len(set(incoming_ids)):
        raise ValueError("Duplicate bedId values in incoming records.")

    connection = None
    cursor = None

    inserted = 0
    updated = 0
    unchanged = 0

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        now = datetime.now()

        select_sql = f"""
            SELECT {", ".join(DATA_FIELDS)},
                   SourceBatchID,
                   FirstLoadedAt,
                   LastUpdatedAt
            FROM dbo.Current_PlantingSchedule
            WHERE bedId = ?
        """

        insert_sql = f"""
            INSERT INTO dbo.Current_PlantingSchedule
            ({", ".join(DATA_FIELDS)}, SourceBatchID)
            VALUES ({", ".join(["?"] * (len(DATA_FIELDS) + 1))})
        """

        update_fields = [
            field for field in DATA_FIELDS
            if field != BED_KEY
        ]

        update_sql = f"""
            UPDATE dbo.Current_PlantingSchedule
            SET {", ".join(f"{field} = ?" for field in update_fields)},
                SourceBatchID = ?,
                LastUpdatedAt = ?
            WHERE bedId = ?
        """

        history_fields = DATA_FIELDS + [
            "SourceBatchID",
            "ValidFrom",
            "ValidTo",
            "ChangeType"
        ]

        history_sql = f"""
            INSERT INTO dbo.History_PlantingSchedule
            ({", ".join(history_fields)})
            VALUES ({", ".join(["?"] * len(history_fields))})
        """

        for record in records:

            bed_id = record[BED_KEY]

            new_values = [
                record.get(field)
                for field in DATA_FIELDS
            ]

            cursor.execute(select_sql, bed_id)
            old_row = cursor.fetchone()

            # ==================================
            # NEW BED
            # ==================================

            if old_row is None:

                cursor.execute(
                    insert_sql,
                    new_values + [batch_id]
                )

                inserted += 1
                continue

            old_values = list(old_row[:len(DATA_FIELDS)])

            changed = any(
                not values_equal(old_values[i], new_values[i])
                for i in range(len(DATA_FIELDS))
            )

            # ==================================
            # UNCHANGED BED
            # ==================================

            if not changed:
                unchanged += 1
                continue

            # ==================================
            # ARCHIVE PREVIOUS VERSION
            # ==================================

            old_batch_id = old_row[len(DATA_FIELDS)]
            first_loaded_at = old_row[len(DATA_FIELDS) + 1]
            last_updated_at = old_row[len(DATA_FIELDS) + 2]

            valid_from = last_updated_at or first_loaded_at

            history_values = (
                old_values
                + [
                    old_batch_id,
                    valid_from,
                    now,
                    "UPDATED"
                ]
            )

            cursor.execute(history_sql, history_values)

            # ==================================
            # UPDATE CURRENT BED
            # ==================================

            update_values = [
                record.get(field)
                for field in update_fields
            ]

            update_values.extend([
                batch_id,
                now,
                bed_id
            ])

            cursor.execute(update_sql, update_values)

            updated += 1

        connection.commit()

        print("\nWAREHOUSE LOAD SUCCESSFUL")
        print("=" * 40)
        print(f"Batch ID: {batch_id}")
        print(f"New beds inserted: {inserted}")
        print(f"Existing beds updated: {updated}")
        print(f"Unchanged beds: {unchanged}")
        print(f"Total processed: {len(records)}")

        return {
            "inserted": inserted,
            "updated": updated,
            "unchanged": unchanged,
            "total": len(records)
        }

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nWAREHOUSE LOAD FAILED")
        print("----------------------")
        print(f"Error: {error}")

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# INITIAL LOAD FROM EXISTING STAGING BATCH
# ==========================================

def initial_load_from_staging(batch_id):

    if not batch_id:
        raise ValueError("Batch ID is required.")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        # Ensure this is an initial load into an empty table.
        cursor.execute("""
            SELECT COUNT(*)
            FROM dbo.Current_PlantingSchedule
        """)

        if cursor.fetchone()[0] != 0:
            raise ValueError(
                "Current_PlantingSchedule is not empty. "
                "Initial load cancelled."
            )

        # Read the selected raw staging batch.
        cursor.execute("""
            SELECT RawJson
            FROM dbo.Stg_PlantingSchedule
            WHERE BatchID = ?
            ORDER BY StagingID
        """, batch_id)

        rows = cursor.fetchall()

        if not rows:
            raise ValueError("No staging records found.")

        # Convert raw JSON into Python records.
        raw_records = [
            json.loads(row[0])
            for row in rows
        ]

        # Apply existing cleaning and mapping.
        transformed_records = transform_records(raw_records)

        if len(transformed_records) != len(raw_records):
            raise ValueError("Transformation record count mismatch.")

        # Validate unique bed IDs.
        bed_ids = [
            record.get(BED_KEY)
            for record in transformed_records
        ]

        if None in bed_ids or len(bed_ids) != len(set(bed_ids)):
            raise ValueError("Missing or duplicate bed IDs.")

        # Prepare insert statement.
        columns = DATA_FIELDS + ["SourceBatchID"]

        insert_sql = f"""
            INSERT INTO dbo.Current_PlantingSchedule
            ({", ".join(columns)})
            VALUES ({", ".join(["?"] * len(columns))})
        """

        values = [
            tuple(record.get(field) for field in DATA_FIELDS)
            + (batch_id,)
            for record in transformed_records
        ]

        cursor.executemany(insert_sql, values)

        connection.commit()

        print("\nINITIAL WAREHOUSE LOAD SUCCESSFUL")
        print("---------------------------------")
        print(f"Batch ID: {batch_id}")
        print(f"Records inserted: {len(values)}")

        return len(values)

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nINITIAL WAREHOUSE LOAD FAILED")
        print(f"Error: {error}")

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# FULL WAREHOUSE REFRESH
# ==========================================

def refresh_warehouse(records, batch_id):

    if not records:
        raise ValueError("No records supplied. Refresh cancelled.")

    if not batch_id:
        raise ValueError("Batch ID is required.")

    # Validate bed IDs before deleting anything.
    bed_ids = [record.get("bedId") for record in records]

    if None in bed_ids:
        raise ValueError("Missing bedId. Refresh cancelled.")

    if len(bed_ids) != len(set(bed_ids)):
        raise ValueError("Duplicate bedId values. Refresh cancelled.")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        # Prepare records for insertion.
        columns = DATA_FIELDS + ["SourceBatchID"]

        insert_sql = f"""
            INSERT INTO dbo.Current_PlantingSchedule
            ({", ".join(columns)})
            VALUES ({", ".join(["?"] * len(columns))})
        """

        values = [
            tuple(record.get(field) for field in DATA_FIELDS)
            + (batch_id,)
            for record in records
        ]

        # Clear old warehouse data.
        cursor.execute("DELETE FROM dbo.History_PlantingSchedule")
        cursor.execute("DELETE FROM dbo.Current_PlantingSchedule")

        # Insert the latest approved snapshot.
        cursor.executemany(insert_sql, values)

        connection.commit()

        print("\nWAREHOUSE FULL REFRESH SUCCESSFUL")
        print("=" * 45)
        print(f"Batch ID: {batch_id}")
        print(f"Current records loaded: {len(values)}")
        print("History records: 0")

        return len(values)

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nWAREHOUSE FULL REFRESH FAILED")
        print(f"Error: {error}")

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()
