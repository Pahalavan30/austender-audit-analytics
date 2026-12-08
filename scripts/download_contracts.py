"""
Download one financial year of Australian Government contract notices
from the AusTender OCDS API, and flatten them into two CSV files:

  data/raw/contracts.csv   one row per contract notice (the original contract)
  data/raw/amendments.csv  one row per later change to a contract's value

Run from the repo folder:  python scripts/download_contracts.py
It downloads one day at a time and can be stopped and re-run: days already
saved in data/raw/days/ are skipped.
"""
import json
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

# Financial year 2024-25 (1 July 2024 to 30 June 2025)
START = date(2024, 7, 1)
END = date(2025, 6, 30)

API = "https://api.tenders.gov.au/ocds/findByDates/contractPublished/{start}/{end}"
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DAYS = RAW / "days"
DAYS.mkdir(parents=True, exist_ok=True)


def get_json(url: str) -> dict:
    """GET a URL, retrying a few times if the server is slow or busy."""
    for attempt in range(4):
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 200:
                return r.json()
            print(f"   HTTP {r.status_code}, retrying...")
        except requests.RequestException as e:
            print(f"   {type(e).__name__}, retrying...")
        time.sleep(2 * (attempt + 1))
    raise SystemExit(f"Could not download {url}")


def download_day(day: date) -> list:
    """All releases published on one day, following 'next' pages if there are any."""
    url = API.format(start=f"{day}T00:00:00Z", end=f"{day}T23:59:59Z")
    releases = []
    while url:
        page = get_json(url)
        releases += page.get("releases", [])
        url = (page.get("links") or {}).get("next")
    return releases


def party(release: dict, role: str) -> dict:
    """First party in a release with the given role, e.g. 'supplier' or 'procuringEntity'."""
    for p in release.get("parties") or []:
        if role in (p.get("roles") or []):
            return p
    return {}


def abn(org: dict):
    """The organisation's ABN, if it has one."""
    ids = [org.get("identifier") or {}] + (org.get("additionalIdentifiers") or [])
    for i in ids:
        if "ABN" in str(i.get("scheme", "")).upper():
            return i.get("id")
    return None


def flatten(release: dict):
    """Turn one OCDS release into a contract row or an amendment row."""
    contract = (release.get("contracts") or [{}])[0]
    tag = (release.get("tag") or [""])[0]
    supplier = party(release, "supplier")
    buyer = party(release, "procuringEntity") or release.get("buyer") or {}

    if tag == "contract":
        tender = release.get("tender") or {}
        items = contract.get("items") or [{}]
        return "contract", {
            "cn_id": contract.get("id"),
            "agency": buyer.get("name"),
            "supplier": supplier.get("name"),
            "supplier_abn": abn(supplier),
            "value": (contract.get("value") or {}).get("amount"),
            "date_signed": contract.get("dateSigned"),
            "date_published": release.get("date"),
            "start_date": (contract.get("period") or {}).get("startDate"),
            "end_date": (contract.get("period") or {}).get("endDate"),
            "description": contract.get("description"),
            "category_code": (items[0].get("classification") or {}).get("id"),
            "category": (items[0].get("classification") or {}).get("description"),
            "procurement_method": tender.get("procurementMethod"),
            "procurement_method_details": tender.get("procurementMethodDetails"),
            "limited_tender_reason": contract.get("LtReason"),
        }

    amendment = (contract.get("amendments") or [{}])[0]
    return "amendment", {
        "cn_id": contract.get("id"),
        "amendment_date": amendment.get("date") or release.get("date"),
        "amended_value": amendment.get("amendedValue") or (contract.get("value") or {}).get("amount"),
        "original_value": amendment.get("originalValue"),
        "rationale": amendment.get("rationale") or amendment.get("description"),
    }


# 1. Download each day (skip days already saved)
day = START
while day <= END:
    out = DAYS / f"{day}.json"
    if not out.exists():
        releases = download_day(day)
        out.write_text(json.dumps(releases))
        print(f"{day}: {len(releases)} releases")
        time.sleep(0.5)  # be polite to the government server
    day += timedelta(days=1)

# 2. Flatten every saved day into two tables
contracts, amendments = [], []
for f in sorted(DAYS.glob("*.json")):
    for release in json.loads(f.read_text()):
        kind, row = flatten(release)
        (contracts if kind == "contract" else amendments).append(row)

cn = pd.DataFrame(contracts).drop_duplicates("cn_id")
am = pd.DataFrame(amendments)
cn.to_csv(RAW / "contracts.csv", index=False)
am.to_csv(RAW / "amendments.csv", index=False)

# 3. Quick check - you should be able to explain every number here
print(f"\nContracts: {len(cn):,} | Amendments: {len(am):,}")
print(f"Total value: ${pd.to_numeric(cn['value'], errors='coerce').sum() / 1e9:,.1f} billion")
print(f"Agencies: {cn['agency'].nunique():,} | Suppliers: {cn['supplier'].nunique():,}")
print("\nMissing values per column:")
print(cn.isna().sum())
