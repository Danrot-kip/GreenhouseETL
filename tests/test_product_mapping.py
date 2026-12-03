
from collections import Counter

from extraction.greenhouse_api import get_physical_planting_schedule
from transformation.mapping import (
    map_records,
    PRODUCT_MAPPING,
    STATE_MAPPING
)


# ==========================================
# 1. EXTRACT SOURCE RECORDS
# ==========================================

records = get_physical_planting_schedule()


# ==========================================
# 2. APPLY MAPPINGS
# ==========================================

mapped_records = map_records(records)


# ==========================================
# 3. PRODUCT MAPPING VALIDATION
# ==========================================

original_products = Counter(
    (record.get("product") or "").strip().upper()
    for record in records
)

mapped_products = Counter(
    record.get("product")
    for record in mapped_records
)

print("\nPRODUCT STANDARDIZATION REPORT")
print("=" * 70)

print(f"Total API records: {len(records)}")
print(f"Original products: {len(original_products)}")
print(f"Standardized products: {len(mapped_products)}")

print("\nORIGINAL -> STANDARDIZED")
print("-" * 70)

for original, count in sorted(original_products.items()):

    standardized = PRODUCT_MAPPING.get(original, original)

    print(
        f"{original:<30} -> "
        f"{standardized:<25} {count:>6}"
    )


print("\nSTANDARDIZED PRODUCT TOTALS")
print("-" * 70)

for product, count in sorted(mapped_products.items()):
    print(f"{product:<35} {count:>6}")


unmapped_products = [
    product
    for product in original_products
    if product not in PRODUCT_MAPPING
]

print("\nUNMAPPED PRODUCTS")
print("-" * 70)

for product in sorted(unmapped_products):
    print(f"{product:<35} {original_products[product]:>6}")

print(f"\nTotal unmapped product names: {len(unmapped_products)}")


# ==========================================
# 4. STATE MAPPING VALIDATION
# ==========================================

original_states = Counter(
    (record.get("status") or "").strip().upper()
    for record in records
)

mapped_states = Counter(
    record.get("status")
    for record in mapped_records
)

print("\n\nSTATE STANDARDIZATION REPORT")
print("=" * 70)

print(f"Total API records: {len(records)}")
print(f"Original states: {len(original_states)}")
print(f"Standardized states: {len(mapped_states)}")

print("\nORIGINAL -> STANDARDIZED")
print("-" * 70)

for original, count in sorted(original_states.items()):

    standardized = STATE_MAPPING.get(original, original)

    print(
        f"{original:<20} -> "
        f"{standardized:<25} {count:>6}"
    )


print("\nSTANDARDIZED STATE TOTALS")
print("-" * 70)

for state, count in sorted(mapped_states.items()):
    print(f"{state:<35} {count:>6}")


unmapped_states = [
    state
    for state in original_states
    if state not in STATE_MAPPING
]

print("\nUNMAPPED STATES")
print("-" * 70)

for state in sorted(unmapped_states):
    print(f"{state:<35} {original_states[state]:>6}")

print(f"\nTotal unmapped state names: {len(unmapped_states)}")


# ==========================================
# 5. FINAL VALIDATION
# ==========================================

print("\n\nMAPPING VALIDATION SUMMARY")
print("=" * 70)

print(f"Total records processed: {len(mapped_records)}")
print(f"Unmapped products: {len(unmapped_products)}")
print(f"Unmapped states: {len(unmapped_states)}")

print("\nMAPPING VALIDATION COMPLETED")
