# Australian Government Procurement Audit Analytics

Audit analytics tests (Benford's Law, duplicate detection and threshold splitting) applied to a full financial year of Australian Government contracts: **59,688 contracts worth $52.1 billion** published on AusTender in FY2024-25.

![Audit dashboard](images/dashboard.png)

> **A flag is not proof of fraud or error.** It is a reason to look closer. Most flags have innocent explanations, and part of the work below is finding them.

## Summary of findings

| Test | Result |
| --- | --- |
| Contracts flagged | about 11,000 contracts (18%) worth $732M (1.4% of total value) |
| Exact duplicates | 538 contracts in 254 groups ($48.3M, both copies counted) |
| Near duplicates (same agency, supplier and amount within 30 days) | 1,385 contracts ($329.6M) |
| Just below the $80k open-tender threshold | 1.5x as many contracts at $75k-$79,999 (1,125) as at $80k-$84,999 (737) |
| Possible split purchases | 1,992 groups (9,426 contracts, $327.9M) |
| Benford's Law | Overall MAD 0.0199 (nonconformity), largely explained by the $10k reporting threshold |

## Key findings

**1. The largest flagged items are near-duplicate pairs.** The biggest is two contracts with Cloudera for exactly $37,913,250.00, signed four days apart (13 and 17 December 2024), with the supplier name entered two slightly different ways ("CLOUDERA INC" and "CLOUDERA INC."). Other identical pairs include $10,554,087.80 (Ryan's Recovery Partners, 14 days apart) and $7,807,043.20 (L3Harris IMSA Systems Australia, 21 days apart). An auditor would pull these contract notices to confirm whether they are one contract reported twice or two genuine purchases.

**2. Exact duplicates look like double reporting, not double buying.** Most exact-duplicate pairs have consecutive contract IDs and the same signing time down to the second (for example CN4109409 and CN4109410). One agency, the Aged Care Quality and Safety Commission, appears repeatedly with Labour Hire contracts, which points to a reporting process issue.

**3. There is a pile-up just below the $80,000 threshold.** Under the Commonwealth Procurement Rules, most agencies must run an open tender at $80,000 or more. The $78k-$80k band is the busiest in the $60k-$100k range, and counts drop straight after $80k. A similar spike at $98k-$100k shows people also favour round numbers, so this is a lens for choosing what to review, not proof of avoidance.

**4. Benford's Law flagged Veterans' Affairs, and the drill-down explained it.** Contract values start with "1" 37.5% of the time vs 30.1% expected, mostly because only contracts of $10,000 or more are reported, so every contract from $10,000 to $19,999 starts with a 1. Veterans' Affairs was the biggest outlier (digit 5 at +37 points). Drilling in found about 1,500 contracts at a standard ~$50,000 value for "Delivery of Counselling Services", which is a pricing arrangement rather than an anomaly. Benford is used here to rank agencies, not to flag single contracts.

**5. Spending peaks at both ends of the budget year.** July had the most contracts (7,679) as new budgets began, and June was 26% above an average month (6,064 vs 4,812) as agencies spent before 30 June.

**6. Data quality issues found along the way.**
- Matching suppliers by ABN cut 22,598 supplier names down to 16,298 real suppliers, so raw names overstate the supplier count by 39%.
- The same service description is spelled several ways (e.g. "Delivery of Counselling Services", "...Services." and "...services").
- 57% of contracts (34,261) were awarded by limited tender rather than open tender.

## What I'd check next
1. Pull the contract notices for the largest near-duplicate pairs and confirm whether they are duplicates or separate purchases
2. Ask the agencies with repeated exact duplicates how contracts are reported to AusTender
3. Request the business reasons for the largest possible split purchases, especially those awarded by limited tender
4. Use the amendments data (23,020 changes) to find contracts whose value grew sharply after signing

## Data
- **Source:** [AusTender OCDS API](https://github.com/austender/austender-ocds-api), Department of Finance. Licensed CC BY 3.0 AU.
- **Period:** contract notices published 1 July 2024 to 30 June 2025
- **Coverage:** 48 days returned no records from the API. All were weekends or public holidays (Christmas shutdown, Australia Day, Easter), so the gaps are genuine.

## Method
1. **Download** - `scripts/download_contracts.py` pulls each day from the API, follows paged results, skips days with no records, and flattens the OCDS JSON into `contracts.csv` and `amendments.csv`
2. **Clean** - numeric values and dates, plus a supplier key based on ABN (or a cleaned-up name where the ABN is missing)
3. **Tests** - `notebooks/01_audit_tests.ipynb`:
   - **Benford's Law:** first-digit distribution, measured with MAD against Nigrini's thresholds (chi-square is too sensitive at 60,000 rows), overall and per agency (300+ contracts)
   - **Duplicates:** exact (same agency, supplier, value and signing date) and near (same agency, supplier and value within 30 days)
   - **Threshold:** distribution around $80,000, and split-purchase groups (same agency and supplier, 2+ contracts under $80k within 30 days of the first, totalling $80k or more)
4. **Dashboard** - Power BI (`dashboard/audit_dashboard.pbix`) with an agency slicer, Benford chart (DAX), flags by type, monthly trend and the largest flagged contracts

## Limitations
- The $80,000 threshold applies to most non-corporate agencies; some corporate entities use $400,000
- Contract values are the values reported to AusTender, which may change through amendments
- Matching by supplier name is approximate where the ABN is missing

## Run it yourself
```bash
pip install -r requirements.txt
python scripts/download_contracts.py
```
Then run `notebooks/01_audit_tests.ipynb` and open `dashboard/audit_dashboard.pbix` in Power BI Desktop.

## Tech
Python (pandas, NumPy, requests) · Power BI (Power Query, DAX, data modelling) · REST API / JSON · Git
