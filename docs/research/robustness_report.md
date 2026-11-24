# Index robustness report

**Interpretation update (2026-11-24):** this report records statistical rank stability for the specifications tested. The D4/D5/D7 choices have since been retained by the user for this version; they are no longer pending approvals. Rank stability does not validate the CEA proxy, resolve its provenance, or eliminate the documented labour-indicator overlap. See [`decision_log.md`](decision_log.md) for current choices and [`remaining_work.md`](remaining_work.md) for open validation.

States: 33 (provisional 33-state index). Seed: 0. Draws: 1000.

## Method

- Baseline composite = cube root of E × S × (1 − AC), with the final score floored at 0.01.

- Dirichlet(1,1,1) draws over the three components; per-state rank distribution.

- Leave-one-component-out specifications; Spearman rank correlation vs baseline.

- AC sensitivity: drop adaptive capacity (E x S only).


## Ranking distributions (median rank, 90% interval, quartile stability)

| State | Median rank | 90% interval | Quartile stability |
|---|---|---|---|
| Jharkhand | 1 | 1–4 | 100% |
| Rajasthan | 2 | 1–3 | 100% |
| Bihar | 3 | 2–6 | 100% |
| Uttar Pradesh | 4 | 3–9 | 94% |
| Madhya Pradesh | 6 | 4–12 | 72% |
| Gujarat | 8 | 5–12 | 66% |
| Assam | 9 | 5–18 | 43% |
| Nagaland | 9 | 2–20 | 28% |
| Andhra Pradesh | 9 | 6–14 | 60% |
| Chhattisgarh | 10 | 3–19 | 48% |
| Maharashtra | 11 | 9–15 | 96% |
| Mizoram | 13 | 6–21 | 46% |
| Odisha | 13 | 5–26 | 36% |
| Haryana | 14 | 9–22 | 67% |
| Karnataka | 15 | 14–18 | 74% |
| Telangana | 16 | 11–24 | 52% |
| Uttarakhand | 16 | 6–25 | 31% |
| West Bengal | 18 | 10–27 | 44% |
| Tamil Nadu | 18 | 12–22 | 63% |
| The Dadra And Nagar Haveli And Daman And Diu | 20 | 16–24 | 81% |
| Kerala | 20 | 17–24 | 99% |
| Punjab | 20 | 14–27 | 55% |
| Meghalaya | 20 | 4–24 | 60% |
| Goa | 24 | 20–25 | 77% |
| Lakshadweep | 25 | 22–27 | 85% |
| Manipur | 26 | 20–27 | 69% |
| Himachal Pradesh | 26 | 8–30 | 58% |
| Delhi | 28 | 26–31 | 98% |
| Chandigarh | 30 | 28–31 | 100% |
| Tripura | 31 | 30–32 | 100% |
| Sikkim | 31 | 30–32 | 100% |
| Arunachal Pradesh | 31 | 30–32 | 100% |
| Puducherry | 31 | 30–32 | 100% |

## Top-quartile membership (share of draws in the top quartile)

- Jharkhand: 100%
- Rajasthan: 100%
- Bihar: 100%
- Uttar Pradesh: 94%
- Madhya Pradesh: 72%
- Gujarat: 66%
- Nagaland: 49%
- Assam: 45%
- Andhra Pradesh: 40%
- Chhattisgarh: 37%

## Leave-one-out and AC sensitivity (Spearman vs baseline)

- drop_0: Spearman ρ = 0.655
- drop_1: Spearman ρ = 0.913
- drop_2: Spearman ρ = 0.806
- no adaptive capacity (E x S): Spearman ρ = 0.806

## States with the widest rank interval (most sensitive)

- Himachal Pradesh
- Odisha
- Meghalaya
- Uttarakhand
- Nagaland

## Interpretation

Statistical stability (rank persistence under weight uncertainty) is reported; it is not evidence of methodological validity. The provisional AC proxy and retained labour-indicator placement have known limitations; see decision_log.md D4-D7.
