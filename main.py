
from datetime import datetime

from extraction.greenhouse_api import get_physical_planting_schedule
from transformation.transform import transform_records
from loading.staging import load_staging_records
from loading.warehouse import refresh_warehouse
from loading.snapshots import capture_daily_snapshot
from loading.planting_events import detect_new_planting_events
from loading.status_history import detect_bed_status_changes


# ==================================================
# ONE-TIME BED RESTRUCTURING CORRECTION
# ==================================================

# 14 replacement IDs created when BL 009B was
# restructured into BL 009.

RESTRUCTURED_BED_IDS = frozenset(range(877194, 877208))

# Date reported by the source when the new records
# were created. This is not the actual planting date.

SOURCE_REPORTED_DATE = datetime(2026, 12, 6)

# Actual planting date confirmed by the user.

ACTUAL_PLANTING_DATE = datetime(2025, 8, 22)

ACTUAL_PLANTING_YEAR = 2025
ACTUAL_PLANTING_WEEK = 34


# ==================================================
# APPLY RESTRUCTURING CORRECTION
# ==================================================
def apply_restructuring_correction(records):
    """
    Correct the 14 BL 009 replacement records.

    Apply the historical date only while the source
    still reports 6 December 2026.

    Preserve any different date reported by the source
    in future runs, allowing genuine replanting to
    be detected.
    """

    records_by_id = {
        record.get("bedId"): record
        for record in records
    }

    found_ids = set(records_by_id)

    missing_ids = sorted(
        RESTRUCTURED_BED_IDS - found_ids
    )

    if missing_ids:
        raise ValueError(
            f"Missing replacement IDs: {missing_ids}"
        )

    corrected_count = 0
    preserved_count = 0

    for bed_id in sorted(RESTRUCTURED_BED_IDS):

        record = records_by_id[bed_id]

        if record.get("blockName") != "BL 009":
            raise ValueError(
                f"Unexpected block for bed {bed_id}"
            )

        if record.get("product") != "ROSES":
            raise ValueError(
                f"Unexpected product for bed {bed_id}"
            )

        source_date = record.get("plantingDate")

        if not isinstance(source_date, datetime):
            raise ValueError(
                f"Invalid planting date for bed {bed_id}"
            )

        # Apply historical correction only to the
        # original administrative date.
        if source_date.date() == SOURCE_REPORTED_DATE.date():

            record["plantingDate"] = ACTUAL_PLANTING_DATE
            record["plantingYear"] = ACTUAL_PLANTING_YEAR
            record["week"] = ACTUAL_PLANTING_WEEK

            corrected_count += 1

        else:
            # Preserve a different source date.
            # This allows future genuine replanting.
            preserved_count += 1

    print("\nBED RESTRUCTURING RECONCILIATION")
    print("=" * 45)
    print(f"Historical dates corrected: {corrected_count}")
    print(f"Other source dates preserved: {preserved_count}")
# def apply_restructuring_correction(records):
#     """
#     Correct the 14 replacement bed records.
#
#     The source cannot backdate the new bed IDs.
#     It therefore reports 6 December 2026.
#
#     The actual planting date was confirmed as
#     22 August 2025.
#
#     Original API records remain unchanged.
#     The raw source response is retained in staging.
#     """
#
#     records_by_id = {
#         record.get("bedId"): record
#         for record in records
#     }
#
#     found_ids = set(records_by_id)
#
#     missing_ids = sorted(
#         RESTRUCTURED_BED_IDS - found_ids
#     )
#
#     if missing_ids:
#         raise ValueError(
#             "Restructuring validation failed. "
#             f"Missing replacement IDs: {missing_ids}"
#         )
#
#     corrected_count = 0
#
#     for bed_id in sorted(RESTRUCTURED_BED_IDS):
#
#         record = records_by_id[bed_id]
#
#         # Validate the expected new block.
#         if record.get("blockName") != "BL 009":
#             raise ValueError(
#                 f"Unexpected block for bed {bed_id}: "
#                 f"{record.get('blockName')}"
#             )
#
#         # Validate the expected product.
#         if record.get("product") != "ROSES":
#             raise ValueError(
#                 f"Unexpected product for bed {bed_id}: "
#                 f"{record.get('product')}"
#             )
#
#         # Confirm that the source still reports
#         # the expected administrative date.
#         source_date = record.get("plantingDate")
#
#         if (
#             source_date is None
#             or source_date.date() != SOURCE_REPORTED_DATE.date()
#         ):
#             raise ValueError(
#                 f"Unexpected source planting date for bed {bed_id}: "
#                 f"{source_date}"
#             )
#
#         # Apply the confirmed actual planting details.
#         record["plantingDate"] = ACTUAL_PLANTING_DATE
#         record["plantingYear"] = ACTUAL_PLANTING_YEAR
#         record["week"] = ACTUAL_PLANTING_WEEK
#
#         corrected_count += 1
#
#     if corrected_count != 14:
#         raise ValueError(
#             f"Expected 14 corrected records, "
#             f"but corrected {corrected_count}."
#         )
#
#     print("\nBED RESTRUCTURING CORRECTION")
#     print("=" * 45)
#     print(f"Replacement beds:       {corrected_count}")
#     print("New block:              BL 009")
#     print("Actual planting date:   22 August 2025")
#     print("Source reported date:   6 December 2026")
#     print("Correction successful.")
#
#     return corrected_count


# ==================================================
# MAIN ETL PROCESS
# ==================================================

def main():

    print("\nGREENHOUSE ETL FULL REFRESH")
    print("=" * 50)

    # ----------------------------------------------
    # STEP 1: API EXTRACTION
    # ----------------------------------------------

    print("\nSTEP 1: API EXTRACTION")
    print("-" * 45)

    records = get_physical_planting_schedule()

    if not records:
        raise ValueError(
            "API returned no records. Refresh cancelled."
        )

    print(f"API records extracted: {len(records):,}")

    # ----------------------------------------------
    # STEP 2: TRANSFORMATION
    # ----------------------------------------------

    print("\nSTEP 2: TRANSFORMATION")
    print("-" * 45)

    transformed_records = transform_records(records)

    if len(transformed_records) != len(records):
        raise ValueError(
            "Transformation count mismatch. Refresh cancelled."
        )

    # Validate bed IDs.
    bed_ids = [
        record.get("bedId")
        for record in transformed_records
    ]

    if None in bed_ids:
        raise ValueError(
            "A transformed record has a missing bedId."
        )

    if len(bed_ids) != len(set(bed_ids)):
        raise ValueError(
            "Duplicate bed IDs detected. Refresh cancelled."
        )

    # ----------------------------------------------
    # STEP 3: APPLY RESTRUCTURING CORRECTION
    # ----------------------------------------------

    print("\nSTEP 3: BED RESTRUCTURING RECONCILIATION")
    print("-" * 45)

    apply_restructuring_correction(transformed_records)

    print(
        f"Records ready for warehouse: "
        f"{len(transformed_records):,}"
    )

    # ----------------------------------------------
    # STEP 4: STAGING LOAD
    # ----------------------------------------------

    print("\nSTEP 4: STAGING LOAD")
    print("-" * 45)

    # Important:
    # Load the original API records, not the corrected
    # transformed records. This preserves the source
    # response for audit and reconciliation.

    batch_id = load_staging_records(records)

    print(f"Staging batch: {batch_id}")

    # ----------------------------------------------
    # STEP 5: WAREHOUSE FULL REFRESH
    # ----------------------------------------------

    print("\nSTEP 5: WAREHOUSE FULL REFRESH")
    print("-" * 45)

    result = refresh_warehouse(
        transformed_records,
        batch_id,
        dry_run=True
    )

    print(f"Warehouse records loaded: {result:,}")

    # ----------------------------------------------
    # STEP 6: DAILY AREA SNAPSHOT
    # ----------------------------------------------

    print("\nSTEP 6: DAILY AREA SNAPSHOT")
    print("-" * 45)

    capture_daily_snapshot()

    # ----------------------------------------------
    # STEP 7: BED STATUS HISTORY
    # ----------------------------------------------

    print("\nSTEP 7: BED STATUS HISTORY")
    print("-" * 45)

    detect_bed_status_changes()

    # ----------------------------------------------
    # STEP 8: PLANTING EVENT DETECTION
    # ----------------------------------------------

    print("\nSTEP 8: PLANTING EVENT DETECTION")
    print("-" * 45)

    detect_new_planting_events(
        excluded_bed_ids=RESTRUCTURED_BED_IDS
    )

    # ----------------------------------------------
    # COMPLETION
    # ----------------------------------------------

    print("\nGREENHOUSE ETL COMPLETED SUCCESSFULLY")
    print("=" * 50)

    print(f"API records: {len(records):,}")
    print(f"Warehouse records: {result:,}")
    print("Restructured beds corrected: 14")
    print("Daily snapshot captured.")
    print("Bed status history checked.")
    print("Planting events checked.")


# ==================================================
# RUN ETL
# ==================================================

if __name__ == "__main__":
    main()
