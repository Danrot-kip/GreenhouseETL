
# ============================================
# PRODUCT NAME STANDARDIZATION
# ============================================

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
    "DEFAULT": "NOT PLANTED"
}


# ============================================
# MAP PRODUCT NAME
# ============================================

def map_product_name(product_name):

    if product_name is None:
        return None

    original_name = str(product_name).strip().upper()

    return PRODUCT_MAPPING.get(
        original_name,
        original_name
    )


# ============================================
# MAP COMPLETE RECORD
# ============================================

def map_record(record):

    mapped_record = record.copy()

    mapped_record["product"] = map_product_name(
        mapped_record.get("product")
    )

    return mapped_record


# ============================================
# MAP MULTIPLE RECORDS
# ============================================

def map_records(records):

    return [
        map_record(record)
        for record in records
    ]


# ============================================
# TEST MAPPING
# ============================================

if __name__ == "__main__":

    print("PRODUCT MAPPING VALIDATION")
    print("=" * 50)

    for current, desired in PRODUCT_MAPPING.items():

        result = map_product_name(current)

        print(f"{current:<25} -> {result}")

    print("\nTotal mappings:", len(PRODUCT_MAPPING))
