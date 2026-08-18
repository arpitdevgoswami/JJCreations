import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

BASE = os.environ.get("APP_URL", "http://127.0.0.1:5000")
url = f"{BASE}/api/enquiry"

payload = {
    "name": "Test User",
    "phone": "+911234567890",
    "email": "testuser@example.com",
    "event_type": "Wedding",
    "event_date": "2026-12-31",
    "message": "This is a test enquiry from automated test."
}

print(f"Posting to {url} with payload:\n{json.dumps(payload, indent=2)}")
resp = requests.post(url, json=payload)
print("Status:", resp.status_code)
try:
    print("Response:", resp.json())
except Exception:
    print("Response text:", resp.text)
