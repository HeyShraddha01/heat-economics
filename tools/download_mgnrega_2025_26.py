import json
import os
import time
from pathlib import Path

import requests

RESOURCE_URL = "https://api.data.gov.in/resource/ee03643a-ee4c-48c2-ac30-9f2ff26ab722"

FIN_YEAR = "2025-2026"
PAGE_SIZE = 1000

OUTPUT_DIR = Path("Data_PLFS/MGNREGA")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

API_KEY = os.getenv("DATAGOV_API_KEY")

if not API_KEY:
    raise RuntimeError(
        "DATAGOV_API_KEY is not set. Set it in your terminal before running this script."
    )


def fetch_page(offset: int) -> dict:
    params = {
        "api-key": API_KEY,
        "format": "json",
        "offset": offset,
        "limit": PAGE_SIZE,
        "filters[fin_year]": FIN_YEAR,
    }

    for attempt in range(5):
        try:
            response = requests.get(
                RESOURCE_URL,
                params=params,
                timeout=(15, 180),
            )
            response.raise_for_status()
            return response.json()

        except requests.RequestException as exc:
            if attempt == 4:
                raise

            wait = 2**attempt
            print(f"Request failed (attempt {attempt + 1}/5): {exc}")
            print(f"Retrying in {wait} seconds...")
            time.sleep(wait)


def main() -> None:
    first_page = fetch_page(0)

    total = int(first_page["total"])
    records = first_page.get("records", [])

    print(f"Financial year: {FIN_YEAR}")
    print(f"Total records reported by API: {total}")
    print(f"First page records: {len(records)}")

    all_records = records
    offset = len(records)

    while offset < total:
        print(f"Downloading records {offset + 1:,}–{min(offset + PAGE_SIZE, total):,}...")

        page = fetch_page(offset)
        page_records = page.get("records", [])

        if not page_records:
            raise RuntimeError(
                f"API returned no records at offset {offset} before reaching total {total}."
            )

        all_records.extend(page_records)
        offset += len(page_records)

        time.sleep(0.2)

    output_file = OUTPUT_DIR / "mgnrega_2025_26_raw.json"

    with output_file.open("w", encoding="utf-8") as f:
        json.dump(all_records, f, ensure_ascii=False)

    print()
    print("Download complete.")
    print(f"Records saved: {len(all_records):,}")
    print(f"Output: {output_file}")

    if len(all_records) != total:
        raise RuntimeError(
            f"Record count mismatch: downloaded {len(all_records)}, API reported {total}."
        )


if __name__ == "__main__":
    main()
