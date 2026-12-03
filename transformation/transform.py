
from transformation.cleaning import clean_records
from transformation.mapping import map_records


# ==========================================
# MAIN TRANSFORMATION FUNCTION
# ==========================================

def transform_records(records):
    """
    Apply cleaning and mapping to greenhouse records.

    Steps:
    1. Clean dates and text.
    2. Standardize product names.
    3. Standardize state values.

    Raw source records remain unchanged.
    """

    if not records:
        return []

    # Step 1: Clean records
    cleaned_records = clean_records(records)

    # Step 2: Apply product and state mappings
    transformed_records = map_records(cleaned_records)

    return transformed_records

