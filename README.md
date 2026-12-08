# Australian Government Procurement Audit Analytics

Audit analytics tests (Benford's Law, duplicate detection and threshold splitting) applied to a full financial year of Australian Government contracts from AusTender.

> Work in progress.

## Data
AusTender contract notices for FY2024-25, from the Department of Finance's public OCDS API. Licensed CC BY 3.0 AU.

## Plan
1. Download and clean the data - `scripts/download_contracts.py`
2. Audit tests - `notebooks/01_audit_tests.ipynb`
3. Power BI dashboard of flagged contracts
4. Audit findings summary
