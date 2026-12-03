
from collections import Counter

from extraction.greenhouse_api import get_physical_planting_schedule
from transformation.mapping import map_records, PRODUCT_MAPPING


# Extract source records
records = get_physical_planting_schedule()

# Count original product names
original_counts = Counter(
    (record.get("product") or "").strip().upper()
    for record in records
)

# Apply mappings
mapped_records = map_records(records)

# Count standardized product names
mapped_counts = Counter(
    record.get("product")
    for record in mapped_records
)

print("\nPRODUCT STANDARDIZATION REPORT")
print("=" * 65)

print(f"Total API records: {len(records)}")
print(f"Distinct original products: {len(original_counts)}")
print(f"Distinct standardized products: {len(mapped_counts)}")

print("\nORIGINAL -> STANDARDIZED")
print("-" * 65)

for original, count in sorted(original_counts.items()):
    standardized = PRODUCT_MAPPING.get(original, original)

    print(
        f"{original:<30} -> "
        f"{standardized:<25} {count:>6}"
    )

print("\nSTANDARDIZED PRODUCT TOTALS")
print("-" * 65)

for product, count in sorted(mapped_counts.items()):
    print(f"{product:<35} {count:>6}")

print("\nUNMAPPED PRODUCTS")
print("-" * 65)

unmapped = [
    product
    for product in original_counts
    if product not in PRODUCT_MAPPING
]

for product in sorted(unmapped):
    print(f"{product:<35} {original_counts[product]:>6}")

print(f"\nTotal unmapped product names: {len(unmapped)}")

