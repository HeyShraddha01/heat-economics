# Electricity validation report

## CEA state-level CSV (`energy_requirement_availability_2019_2023.csv`)

- **Date range: 2020-01 → 2023-06** (1,579 rows). The filename says "2019_2023" but the
  data starts 2020-01.
- **34 distinct CEA state codes** (2..38) plus **two non-state entities**: `DVC`
  (Damodar Valley Corp., 1,931 MU) and `UTs of J&K and Ladakh` (combined). These are
  kept and flagged `entity_type = 'non_state'` in the clean model.
- Missing state codes 01 (J&K), 25, 26 (Daman & DNH) and 37 (Ladakh) are folded into the
  combined `UTs of J&K and Ladakh` row rather than reported separately.
- The name `Andaman- Nicobar` (source) does not exactly match `Andaman and Nicobar
  Islands` (LGD/PLFS), so Andaman does not join to the index — a documented coverage gap.
- `state_code` is stored as a float; NaN marks the non-state entities.

## CEA vs Grid-India reconciliation (region-level PSP)

- 20 complete region-months eligible (Jan–Apr 2025, 5 regions); **17/20 within ±2%**.
- The **3 mismatches are all Western Region** (WR Jan +2.19%, Feb +2.23%, Mar +2.60%),
  a systematic Grid "Energy Met" > CEA "Energy Supplied" definitional/transfer-accounting
  difference — not random error.
- **19 Grid-India report dates have no local file** (external acquisition still open);
  `2025-11-10` is PDF-only. May 2025 onward is incomplete (not eligible for the monthly
  test).

## Electricity availability ≠ cooling access

The CEA requirement-vs-availability and Grid-India "not supplied" fields measure **grid
adequacy** — whether scheduled supply met demand — **not cooling access**. They say
nothing about whether households can afford or reliably run cooling equipment. The
provisional index uses the CEA state shortfall % as an Adaptive-Capacity **proxy**,
labelled "provisional proxy, not cooling access", with provenance `to_be_confirmed`.

## State vs region shortfall — two different constructs (verified 2026-11-11)

- Region-level **actual** energy-not-supplied (`raw.cea_power_supply_monthly`,
  time_basis='month'): NR 0.97%, ER 1.07%, NER 0.85%, WR 0.04%, SR 0.04% — tiny and
  near-uniform.
- State-level CEA CSV shortfall (requirement − availability): 0–25% (much larger).
- **Spearman correlation between the two = 0.142 (n=32)** — essentially uncorrelated,
  because the state CSV is the *anticipated* requirement-vs-availability gap, while the
  region PSP is the *actual* not-supplied. Neither is a discriminating state-level
  reliability signal; both reinforce the D4 conclusion that electricity is a weak
  adaptive-capacity proxy and cooling access (NFHS) is the appropriate alternative.

## Status

Electricity inputs are extracted and reconciled; the CSV is integrated with
`provenance_status: to_be_confirmed` and used only as a provisional proxy. No
interpolation or imputation; missing states/dates are documented, not filled.
