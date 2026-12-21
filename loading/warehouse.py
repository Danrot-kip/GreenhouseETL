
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



def refresh_warehouse(records, batch_id, dry_run=True):

    if not records:
        raise ValueError("No records supplied. Refresh cancelled.")

    if not batch_id:
        raise ValueError("Batch ID is required.")

    bed_ids = [record.get(BED_KEY) for record in records]

    if None in bed_ids:
        raise ValueError("Missing bedId. Refresh cancelled.")

    if len(bed_ids) != len(set(bed_ids)):
        raise ValueError("Duplicate bedId values. Refresh cancelled.")

    connection = None
    cursor = None

    inserted = 0
    updated = 0
    unchanged = 0
    removed = 0

    updated_details = []

    try:
        connection = get_connection()
        connection.autocommit = False
        cursor = connection.cursor()

        now = datetime.now()

        # --------------------------------------
        # AUTOMATIC PHYSICAL BED RECONCILIATION
        # --------------------------------------

        physical_beds = {}
        incoming_physical_beds = {}

        # Collect distinct physical beds from incoming records.
        # Suffix is deliberately excluded from the physical bed key.

        for record in records:

            try:
                block_name = str(record.get("blockName") or "").strip()
                block = int(record.get("block"))
                greenhouse = int(record.get("greenhouse"))
                bed = int(record.get("bed"))

                if not block_name:
                    raise ValueError("Missing blockName")

                physical_key = (
                    block_name,
                    greenhouse,
                    bed
                )

                incoming_physical_beds[physical_key] = block

            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Invalid physical bed identifiers for "
                    f"bedId {record.get(BED_KEY)}: {error}"
                )

        new_physical_beds = 0

        # Register missing physical beds.
        # UPDLOCK + HOLDLOCK protects against concurrent duplicate inserts.

        for physical_key, block in incoming_physical_beds.items():

            block_name, greenhouse, bed = physical_key

            cursor.execute("""
                SELECT PhysicalBedKey
                FROM dbo.Dim_PhysicalBed WITH (UPDLOCK, HOLDLOCK)
                WHERE BlockName = ?
                  AND Greenhouse = ?
                  AND Bed = ?
            """, (
                block_name,
                greenhouse,
                bed
            ))

            row = cursor.fetchone()

            if row is None:

                cursor.execute("""
                    INSERT INTO dbo.Dim_PhysicalBed
                    (
                        BlockName,
                        Block,
                        Greenhouse,
                        Bed
                    )
                    OUTPUT INSERTED.PhysicalBedKey
                    VALUES (?, ?, ?, ?)
                """, (
                    block_name,
                    block,
                    greenhouse,
                    bed
                ))

                row = cursor.fetchone()

                if row is None:
                    raise RuntimeError(
                        f"Failed to register physical bed: "
                        f"{physical_key}"
                    )

                new_physical_beds += 1

            physical_beds[physical_key] = row[0]

        print("\nPHYSICAL BED RECONCILIATION")
        print("--------------------------------")
        print(
            f"Physical beds checked: "
            f"{len(incoming_physical_beds)}"
        )
        print(
            f"New physical beds registered: "
            f"{new_physical_beds}"
        )
        print(
            f"Existing physical beds reused: "
            f"{len(incoming_physical_beds) - new_physical_beds}"
        )

        # --------------------------------------
        # LOAD EXISTING CURRENT RECORDS
        # --------------------------------------

        cursor.execute(f"""
            SELECT {", ".join(DATA_FIELDS)},
                   SourceBatchID,
                   FirstLoadedAt,
                   LastUpdatedAt,
                   PhysicalBedKey
            FROM dbo.Current_PlantingSchedule
        """)

        existing_records = {}

        for row in cursor.fetchall():
            existing_records[row[DATA_FIELDS.index(BED_KEY)]] = row

        # --------------------------------------
        # PREPARE SQL STATEMENTS
        # --------------------------------------

        current_columns = DATA_FIELDS + [
            "SourceBatchID",
            "FirstLoadedAt",
            "LastUpdatedAt",
            "PhysicalBedKey"
        ]

        insert_sql = f"""
            INSERT INTO dbo.Current_PlantingSchedule
            ({", ".join(current_columns)})
            VALUES ({", ".join(["?"] * len(current_columns))})
        """

        update_fields = [
            field for field in DATA_FIELDS
            if field != BED_KEY
        ]

        update_sql = f"""
            UPDATE dbo.Current_PlantingSchedule
            SET {", ".join(f"{field} = ?" for field in update_fields)},
                PhysicalBedKey = ?,
                SourceBatchID = ?,
                LastUpdatedAt = ?
            WHERE bedId = ?
        """

        history_columns = DATA_FIELDS + [
            "SourceBatchID",
            "ValidFrom",
            "ValidTo",
            "ChangeType",
            "ArchivedAt",
            "PhysicalBedKey"
        ]

        history_sql = f"""
            INSERT INTO dbo.History_PlantingSchedule
            ({", ".join(history_columns)})
            VALUES ({", ".join(["?"] * len(history_columns))})
        """

        # --------------------------------------
        # PROCESS INCOMING RECORDS
        # --------------------------------------

        incoming_ids = set()

        for record in records:

            bed_id = record[BED_KEY]
            incoming_ids.add(bed_id)

            # Resolve physical bed key.
            try:
                physical_key = (
                    str(record.get("blockName") or "").strip(),
                    int(record.get("greenhouse")),
                    int(record.get("bed"))
                )

            except (TypeError, ValueError):
                raise ValueError(
                    f"Invalid physical bed identifiers for bedId {bed_id}"
                )

            physical_bed_key = physical_beds.get(physical_key)

            if physical_bed_key is None:
                raise ValueError(
                    f"Physical bed not found in Dim_PhysicalBed: "
                    f"{physical_key}, bedId {bed_id}"
                )

            new_values = [
                record.get(field)
                for field in DATA_FIELDS
            ]

            old_row = existing_records.get(bed_id)

            # ----------------------------------
            # NEW RECORD
            # ----------------------------------

            if old_row is None:

                insert_values = (
                    new_values
                    + [batch_id, now, now, physical_bed_key]
                )

                cursor.execute(insert_sql, insert_values)

                inserted += 1
                continue

            old_values = list(old_row[:len(DATA_FIELDS)])

            old_batch_id = old_row[len(DATA_FIELDS)]
            first_loaded_at = old_row[len(DATA_FIELDS) + 1]
            last_updated_at = old_row[len(DATA_FIELDS) + 2]
            old_physical_key = old_row[len(DATA_FIELDS) + 3]

            # ----------------------------------
            # PRESERVE EXISTING VARIETY
            # WHEN API VALUE IS BLANK
            # ----------------------------------

            variety_index = DATA_FIELDS.index("variety")

            incoming_variety = new_values[variety_index]

            if incoming_variety is None or (
                isinstance(incoming_variety, str)
                and not incoming_variety.strip()
            ):
                new_values[variety_index] = old_values[variety_index]

            # ----------------------------------
            # CHECK FOR CHANGES
            # ----------------------------------

            changed_fields = {
                field: {
                    "old": old_values[i],
                    "new": new_values[i]
                }
                for i, field in enumerate(DATA_FIELDS)
                if not values_equal(old_values[i], new_values[i])
            }

            changed = bool(changed_fields)

            # ----------------------------------
            # ARCHIVE PREVIOUS VERSION IF CHANGED
            # ----------------------------------

            if changed:

                updated_details.append({
                    "bedId": bed_id,
                    "blockName": record.get("blockName"),
                    "greenhouse": record.get("greenhouse"),
                    "bed": record.get("bed"),
                    "suffix": record.get("suffix"),
                    "changed_fields": changed_fields
                })

                valid_from = last_updated_at or first_loaded_at

                history_values = (
                    old_values
                    + [
                        old_batch_id,
                        valid_from,
                        now,
                        "UPDATED",
                        now,
                        old_physical_key
                    ]
                )

                cursor.execute(history_sql, history_values)

                update_values = [
                    new_values[DATA_FIELDS.index(field)]
                    for field in update_fields
                ]

                update_values.extend([
                    physical_bed_key,
                    batch_id,
                    now,
                    bed_id
                ])

                cursor.execute(update_sql, update_values)

                updated += 1

            else:

                # Update source batch and repair key if necessary.
                cursor.execute("""
                    UPDATE dbo.Current_PlantingSchedule
                    SET SourceBatchID = ?,
                        PhysicalBedKey = ?
                    WHERE bedId = ?
                """, (
                    batch_id,
                    physical_bed_key,
                    bed_id
                ))

                unchanged += 1

        # --------------------------------------
        # ARCHIVE RECORDS MISSING FROM API
        # --------------------------------------

        missing_ids = set(existing_records) - incoming_ids

        for bed_id in missing_ids:

            old_row = existing_records[bed_id]

            old_values = list(old_row[:len(DATA_FIELDS)])

            old_batch_id = old_row[len(DATA_FIELDS)]
            first_loaded_at = old_row[len(DATA_FIELDS) + 1]
            last_updated_at = old_row[len(DATA_FIELDS) + 2]
            old_physical_key = old_row[len(DATA_FIELDS) + 3]

            valid_from = last_updated_at or first_loaded_at

            history_values = (
                old_values
                + [
                    old_batch_id,
                    valid_from,
                    now,
                    "REMOVED_FROM_SOURCE",
                    now,
                    old_physical_key
                ]
            )

            cursor.execute(history_sql, history_values)

            cursor.execute("""
                DELETE FROM dbo.Current_PlantingSchedule
                WHERE bedId = ?
            """, bed_id)

            removed += 1

        # --------------------------------------
        # COMMIT OR ROLLBACK
        # --------------------------------------

        if dry_run:
            connection.rollback()
            run_status = "DRY RUN - NO DATABASE CHANGES COMMITTED"
        else:
            connection.commit()
            run_status = "WAREHOUSE RECONCILIATION COMMITTED"

        print("\nWAREHOUSE RECONCILIATION")
        print("=" * 45)
        print(f"Mode: {run_status}")
        print(f"Batch ID: {batch_id}")
        print(f"New records inserted: {inserted}")
        print(f"Existing records updated: {updated}")
        print(f"Unchanged records: {unchanged}")
        print(f"Removed records archived: {removed}")
        print(f"New physical beds registered: {new_physical_beds}")
        print(f"Total incoming records: {len(records)}")
        print(f"Total archived this run: {updated + removed}")
        print("\nUPDATED RECORD DETAILS")
        print("=" * 60)

        for item in updated_details:
            print(
                f"\nBed ID: {item['bedId']} | "
                f"{item['blockName']} | "
                f"GH {item['greenhouse']} | "
                f"Bed {item['bed']} | "
                f"Section {item['suffix']}"
            )

            for field, values in item["changed_fields"].items():
                print(
                    f"  {field}: "
                    f"{values['old']!r} -> {values['new']!r}"
                )

        return {
            "status": run_status,
            "inserted": inserted,
            "updated": updated,
            "unchanged": unchanged,
            "removed": removed,
            "total": len(records),
            "new_physical_beds": new_physical_beds
        }

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nWAREHOUSE RECONCILIATION FAILED")
        print("--------------------------------")
        print(f"Error: {error}")

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()
