# Climate validation report

## Heat-index formula — VERIFIED

`analysis/heat.py` implements the official NWS Rothfusz regression with the low-RH and
high-RH adjustments and the simple Steadman form below 80 °F. Constants match the
official equation (verified against wpc.ncep.noaa.gov and the worked example
100 °F/55 % → 124 °F). Unit tests cover six NWS-chart points.

## Input pairing — caveat (not a bug)

The heat index is computed from **Tmax (daily maximum)** and **RH2M (daily-mean relative
humidity)**. Because humidity is lowest at the daily temperature maximum, `HI(Tmax,
RH_mean)` overstates the afternoon heat index. The heat-day counts are therefore an
**upper bound**, not a validated heat-day intensity. The provisional index uses them as
such, with the caveat stated in the snapshot and index docs.

## Warm-night baseline — limitation

The warm-night metric is the **25 °C sensitivity variant**, not the 1991–2020
climatological 90th percentile. NASA POWER covers 2010–2026, so the 1991–2020 baseline
cannot be computed from it; IMD gridded data is required and is absent.

## Coverage / missingness

- `raw.power_daily_cell`: 21,665,034 cell-days, 3,651 cells, 5,934 dates (2010-01-01 →
  2026-03-31). Ten `-999` missing values are in RH2M only (Tmax/Tmin complete);
  `-999 → NULL` is applied in the clean layer.
- `mart.heat_state_year`: state × year heat/warm-night indicators for the 36 states,
  2015–2025 (area-weighted population).

## Status

Heat-index formula **VERIFIED**; the heat-day metric is a **proxy** (Tmax + mean-RH),
clearly labelled. Warm nights are the sensitivity variant, not the climatological
baseline. No interpolation/imputation is performed; missing values stay NULL.
