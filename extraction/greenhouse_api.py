
import os
import time
import requests

from dotenv import load_dotenv
from requests.exceptions import (
    ConnectionError,
    Timeout,
    ChunkedEncodingError
)

load_dotenv(override=True)

API_URL = os.getenv("PLANTING_API_URL")
API_TOKEN = os.getenv("API_TOKEN")


def get_physical_planting_schedule():

    if not API_URL:
        raise ValueError("PLANTING_API_URL is missing")

    if not API_TOKEN:
        raise ValueError("API_TOKEN is missing")

    headers = {
        "authorizationToken": API_TOKEN.strip(),
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    payload = {
        "FarmId": "197"
    }

    max_attempts = 4

    for attempt in range(1, max_attempts + 1):

        try:
            print(
                f"\nConnecting to planting API "
                f"(attempt {attempt}/{max_attempts})..."
            )

            response = requests.post(
                API_URL,
                headers=headers,
                json=payload,
                timeout=(30, 300)
            )
            if not response.ok:
                print(f"API HTTP Status: {response.status_code}")
                print(f"API Error Response: {response.text[:4000]}")
                print(f"Request URL: {response.url}")
                print(f"Request Method: {response.request.method}")

            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                raise ValueError("Unexpected API response format.")

            records = data.get("listResult")

            if not isinstance(records, list):
                raise ValueError("API listResult is missing or invalid.")

            if not records:
                raise ValueError("API returned no records. Refresh cancelled.")

            # Verify that the API returned the complete snapshot.
            total_registered = data.get("totalRegister")

            if total_registered is None:
                raise ValueError(
                    "API response has no totalRegister. "
                    "Cannot verify snapshot completeness."
                )

            try:
                expected_count = int(total_registered)
            except (TypeError, ValueError):
                raise ValueError("API totalRegister is not a valid number.")

            if expected_count != len(records):
                raise ValueError(
                    f"Incomplete API snapshot: expected {expected_count}, "
                    f"received {len(records)}. Refresh cancelled."
                )

            print("\nAPI EXTRACTION SUCCESSFUL")
            print("--------------------------")
            print(f"Total registered: {expected_count}")
            print(f"Records extracted: {len(records)}")

            print("\nCHECKING BED 74 - BL 120")
            for record in records:
                if (
                        str(record.get("blockName", "")).strip().upper() == "BL 120"
                        and str(record.get("bed", "")).strip() == "74"
                ):
                    print({
                        "bedId": record.get("bedId"),
                        "blockName": record.get("blockName"),
                        "greenhouse": record.get("greenhouse"),
                        "bed": record.get("bed"),
                        "suffix": record.get("suffix"),
                        "product": record.get("product"),
                        "status": record.get("status")
                    })

            return records

        except (
            ConnectionError,
            Timeout,
            ChunkedEncodingError
        ) as error:

            print(f"\nAPI connection interrupted: {error}")

            if attempt == max_attempts:
                raise RuntimeError(
                    "API extraction failed after 4 attempts. "
                    "Warehouse refresh was not started."
                ) from error

            wait_seconds = attempt * 15

            print(f"Retrying in {wait_seconds} seconds...")
            time.sleep(wait_seconds)
