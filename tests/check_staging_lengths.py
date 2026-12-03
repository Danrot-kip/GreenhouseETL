
from extraction.greenhouse_api import get_physical_planting_schedule
import json

records = get_physical_planting_schedule()

COLUMN_LIMITS = {
    "farm": 100,
    "product": 100,
    "block": 50,
    "blockName": 100,
    "greenhouse": 50,
    "bed": 50,
    "suffix": 20,
    "variety": 100,
    "color": 100,
    "status": 1,
    "section": 50
}

print("\nSTAGING TEXT LENGTH VALIDATION")
print("=" * 55)

for field, limit in COLUMN_LIMITS.items():

    maximum = max(
        (len(str(r[field])) for r in records if r.get(field) is not None),
        default=0
    )

    oversized = [
        (r.get("bedId"), r.get(field))
        for r in records
        if r.get(field) is not None
        and len(str(r[field])) > limit
    ]

    print(
        f"{field:<20} "
        f"Max length: {maximum:<5} "
        f"SQL limit: {limit}"
    )

    if oversized:
        print("  VALUES EXCEEDING LIMIT:")
        for bed_id, value in oversized[:5]:
            print(f"  Bed ID: {bed_id}, Value: {value}")

print("\nMAXIMUM RAW JSON LENGTH")

max_json = max(
    len(json.dumps(r, ensure_ascii=False))
    for r in records
)

print(f"Longest JSON record: {max_json} characters")

