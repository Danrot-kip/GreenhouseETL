import os
import requests
from dotenv import load_dotenv

load_dotenv(override=True)

API_URL = os.getenv("PLANTING_API_URL")
API_TOKEN = os.getenv("API_TOKEN")

headers = {
    "authorizationToken": API_TOKEN.strip(),
    "Content-Type": "application/json",
    "Accept": "application/json"
}

# Replace with the actual API-required fields
payload = {
    "FarmId": "197",
    "BlockId": "2787"
}

try:
    response = requests.post(
        API_URL,
        headers=headers,
        json=payload,
        timeout=60
    )

    print("Status Code:", response.status_code)
    print("Response:", response.text[:3000])

except requests.exceptions.RequestException as e:
    print("API Error:", e)