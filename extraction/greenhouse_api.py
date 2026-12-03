
import os
import requests

from dotenv import load_dotenv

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
    "FarmId": "197",
    # "BlockId": "2787"
}

    response = requests.post(
        API_URL,
        headers=headers,
        json=payload,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    records = data.get("listResult")

    if records is None:
        raise ValueError("API response does not contain listResult")

    print("API EXTRACTION SUCCESSFUL")
    print("--------------------------")
    print(f"Total registered: {data.get('totalRegister')}")
    print(f"Records extracted: {len(records)}")

    return records
