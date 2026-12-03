
from extraction.greenhouse_api import get_physical_planting_schedule
from transformation.transform import transform_records


# ==========================================
# 1. EXTRACT API RECORDS
# ==========================================

records = get_physical_planting_schedule()


# ==========================================
# 2. TRANSFORM RECORDS
# ==========================================

transformed_records = transform_records(records)


# ==========================================
# 3. DISPLAY TRANSFORMATION RESULTS
# ==========================================

print("\nGREENHOUSE TRANSFORMATION REPORT")
print("=" * 60)

print(f"Original records: {len(records)}")
print(f"Transformed records: {len(transformed_records)}")


# ==========================================
# 4. DISPLAY SAMPLE RECORD
# ==========================================

print("\nSAMPLE ORIGINAL RECORD")
print("-" * 60)

print(records[0])


print("\nSAMPLE TRANSFORMED RECORD")
print("-" * 60)

print(transformed_records[0])


# ==========================================
# 5. VALIDATE RECORD COUNTS
# ==========================================

assert len(records) == len(transformed_records)

print("\nRECORD COUNT VALIDATION: PASSED")


# ==========================================
# 6. VALIDATE ORIGINAL DATA PRESERVED
# ==========================================

assert records[0] is not transformed_records[0]

print("RAW RECORD PRESERVATION: PASSED")


print("\nTRANSFORMATION COMPLETED SUCCESSFULLY")

