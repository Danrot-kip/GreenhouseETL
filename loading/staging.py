
import json
import uuid
from datetime import datetime
from decimal import Decimal

from database.connection import get_connection


# =============================================
# SOURCE API FIELDS
# =============================================

DATA_FIELDS = (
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
)

DATE_FIELDS = {
    "plantingDate",
    "graftingDate",
    "productionDate",
    "eradicationDate",
    "pruningDate"
}

DECIMAL_FIELDS = {
    "areaMt2",
    "greenhouseBedArea"
}


# =============================================
# VALUE CONVERSION
# Preserve source values; do not clean them.
# =============================================

def convert_value(field, value):

    if value is None:
        return None

    if field in DATE_FIELDS:
        if isinstance(value, datetime):
            return value

        return datetime.fromisoformat(value)

    if field in DECIMAL_FIELDS:
        return Decimal(str(value))

    return value


# =============================================
# LOAD RAW STAGING RECORDS
# =============================================

def load_staging_records(records):

    if not records:
        print("No records received. Nothing to load.")
        return None

    batch_id = str(uuid.uuid4())

    columns = ", ".join(
        ["BatchID"] + list(DATA_FIELDS) + ["RawJson"]
    )

    placeholders = ", ".join(
        ["?"] * (len(DATA_FIELDS) + 2)
    )

    insert_sql = f"""
        INSERT INTO dbo.Stg_PlantingSchedule
        ({columns})
        VALUES ({placeholders})
    """

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.fast_executemany =   False

        values = []

        for record in records:

            row = [batch_id]

            for field in DATA_FIELDS:
                value = convert_value(
                    field,
                    record.get(field)
                )
                row.append(value)

            raw_json = json.dumps(
                record,
                ensure_ascii=False,
                separators=(",", ":")
            )

            row.append(raw_json)

            values.append(tuple(row))

        cursor.executemany(insert_sql, values)

        connection.commit()

        print("\nSTAGING LOAD SUCCESSFUL")
        print("-----------------------")
        print(f"Batch ID: {batch_id}")
        print(f"Records loaded: {len(values)}")

        return batch_id

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nSTAGING LOAD FAILED")
        print("-------------------")
        print(f"Error: {error}")

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()
