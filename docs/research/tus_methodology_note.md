# TUS 2024 — methodology note

## Data status

**Unit microdata is NOT present in this checkout.** The only TUS artifact is
`dbt/seeds/tus_2024_published.csv` (666 rows): the published State/UT + All-India tables
**6.1 (per participant)** and **7.1 (per person)**, age 6+ , with page/table/row
provenance. The contract (`docs/contracts/tus_2024_published.yaml`) records
`microdata_present: false`. Unit files (`tus106HH`/`tus106PER`) require the
microdata.gov.in "Get Microdata" download, which is gated.

## Sample design (from SampleDesign_EstimationProcedure_TUS_2024.pdf / NADA)

- Stratified two-stage: Stage 1 FSUs (village / UFS block / sub-unit), ultimate stage
  unit = household. Reference period Jan–Dec 2024.
- Rural: villages ≥1000 population divided into sub-units; urban: UFS blocks ≥250
  households divided into sub-units.
- Stratification: rural = NSS state regions; urban = NSS state region × town size class.
- Allocation: FSUs proportional to Census-2011 population, min 16 FSUs/State, 1.5× urban
  weightage, min 4 FSUs each sector/State. Total **10,024 FSUs**.

## Estimation / weighting

Both files carry `NSC` and `MULT`. The local `README_TUS_2024.docx` states verbatim:
`NSC` = number of first-stage units surveyed within a stratum × substratum for each
state × sector; `MULT` = weight/multiplier (two decimal places) within a stratum ×
substratum for state × sector, with all records of an FSU sharing the same weight; and
**`Final Weight = MULT/100`** — the same convention as PLFS (verified from the local
file, 2026-11-11).

## Indicator construction plan (once unit data is available)

- Paid work: activity rows with `Unpaid_Paid_Status` ∈ 13–18 (for payment).
- Unpaid domestic work: division 3; unpaid caregiving: division 4; total work burden:
  divisions 1–5; all from `Activity_Code_3Digit` first digit.
- Female–male and rural–urban: group by `Gender` (1/2) and `Sector` (1/2).
- Duration: per the published rule, credit the full slot minutes to each activity in the
  slot (simultaneous activities each receive full minutes); report per-participant and
  per-person variants to match Statements 6.1/7.1.
- District estimates: **not supported** — the design allocates to State/UT (min 4 FSUs
  per sector), not district; use State/All-India only.

## To do before building

1. Read `Instructions_TUS_2024.pdf`, `README_TUS_2024.docx`, `Note_for_data_user_TUS_2024.docx`
   (local, not yet extracted) for the canvassing instruction and the exact `MULT` formula.
2. Obtain the gated unit microdata.
