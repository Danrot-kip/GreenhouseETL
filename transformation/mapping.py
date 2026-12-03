
# ==========================================
# 1. PRODUCT MAPPING
# ==========================================

PRODUCT_MAPPING = {
    "MINICARNATION": "CARNATIONS",
    "ASTER": "ASTERS",
    "STOCK": "MATHIOLA",
    "CREMON": "CHRYSANTHEMUMS",
    "MINI GERBERAS": "GREEN",
    "DIANTHUS": "GREEN",
    "SANTINI": "CHRYSANTHEMUMS",
    "BUTTON": "CHRYSANTHEMUMS",
    "CUSHION": "CHRYSANTHEMUMS",
    "DAISY": "CHRYSANTHEMUMS",
    "LEPIDIUM VIRGINICUM": "LEPIDIUM",
    "ASPARAGUS MERIO": "GREEN",
    "LEATHER FERN": "GREEN",
    "DEFAULT": "NOT PLANTED",
    "ROSELILY": "ROSES"
}


# ==========================================
# 2. STATE MAPPING
# ==========================================

STATE_MAPPING = {
    "V": "VEGETATIVE",
    "P": "PRODUCTIVE",
    "E": "ERADICATED"
}


# ==========================================
# 3. PRODUCT MAPPING FUNCTION
# ==========================================

def map_product_name(product_name):

    if product_name is None:
        return None

    original_name = str(product_name).strip().upper()

    return PRODUCT_MAPPING.get(
        original_name,
        original_name
    )


# ==========================================
# 4. STATE MAPPING FUNCTION
# ==========================================

def map_state(state):

    if state is None:
        return None

    original_state = str(state).strip().upper()

    return STATE_MAPPING.get(
        original_state,
        original_state
    )


# ==========================================
# 5. MAP ONE RECORD
# ==========================================

def map_record(record):

    mapped_record = record.copy()

    mapped_record["product"] = map_product_name(
        mapped_record.get("product")
    )

    mapped_record["status"] = map_state(
        mapped_record.get("status")
    )

    return mapped_record


# ==========================================
# 6. MAP MULTIPLE RECORDS
# ==========================================

def map_records(records):

    return [
        map_record(record)
        for record in records
    ]
