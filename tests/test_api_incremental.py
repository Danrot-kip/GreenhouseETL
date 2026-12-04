
from extraction.greenhouse_api import get_physical_planting_schedule


def main():

    print("\nTESTING API RESPONSE")
    print("=" * 45)

    records = get_physical_planting_schedule()

    if not records:
        print("\nAPI returned zero records.")
        return

    print("\nSAMPLE RECORD")
    print("-" * 45)
    print(records[0])

    print("\nBED ID CHECK")
    print("-" * 45)

    bed_ids = [
        record.get("bedId")
        for record in records
    ]

    print(f"Total records: {len(records)}")
    print(f"Unique bed IDs: {len(set(bed_ids))}")
    print(f"Missing bed IDs: {bed_ids.count(None)}")


if __name__ == "__main__":
    main()
