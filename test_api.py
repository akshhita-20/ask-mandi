"""Find out which API request works from your computer. Prints no keys."""
from dotenv import load_dotenv

load_dotenv()

import os
from datetime import date, timedelta

import requests

URL = "https://api.data.gov.in/resource/35985678-0d79-46b4-9ed6-6f13308a1d24"
KEY = os.getenv("DATA_GOV_API_KEY")
BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"}
day = date.today() - timedelta(days=1)

STATE = {"filters[State]": "Madhya Pradesh"}
INDORE = {**STATE, "filters[District]": "Indore"}
TESTS = [
    ("no filters, normal request", {}, {}),
    ("no filters, browser-style request", {}, BROWSER),
    ("state only", STATE, BROWSER),
    ("state + district", INDORE, BROWSER),
    (f"state + district + date {day:%d/%m/%Y}", {**INDORE, "filters[Arrival_Date]": f"{day:%d/%m/%Y}"}, BROWSER),
    (f"state + district + date {day:%d-%m-%Y}", {**INDORE, "filters[Arrival_Date]": f"{day:%d-%m-%Y}"}, BROWSER),
    (f"state + district + date {day:%Y-%m-%d}", {**INDORE, "filters[Arrival_Date]": f"{day:%Y-%m-%d}"}, BROWSER),
]

print("Key found in .env:", bool(KEY))
for name, extra, headers in TESTS:
    params = {"api-key": KEY, "format": "json", "limit": 3, **extra}
    try:
        r = requests.get(URL, params=params, headers=headers, timeout=90)
        records = r.json().get("records", []) if r.ok else []
        sample = f"  (date in a record: {records[0].get('Arrival_Date')})" if records else ""
        print(f"{name}: HTTP {r.status_code}, {len(records)} rows{sample}")
    except Exception as error:
        print(f"{name}: failed ({type(error).__name__})")