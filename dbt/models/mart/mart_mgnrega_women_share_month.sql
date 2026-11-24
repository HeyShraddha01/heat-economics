-- Descriptive programme participation only; this is not total women's employment or heat exposure.
select
    state_code,
    state_name,
    district_code,
    district_name_latest,
    fin_year,
    month_name,
    month_num,
    month_start,
    fytd_persondays,
    fytd_women_persondays,
    persondays_in_month_derived as persondays_in_month,
    women_persondays_in_month_derived as women_persondays_in_month,
    women_persondays_in_month_derived
        / nullif(persondays_in_month_derived, 0) as women_share_of_month_persondays,
    flag_fytd_decrease_vs_prev_month,
    flag_single_snapshot,
    flag_pct_payments_invalid,
    flag_district_name_normalized,
    'NREGA state_code + district_code' as source_key,
    'Partial coverage: 30 states/UTs and 555 districts; not nationwide. Andhra Pradesh excluded (available file is FY 2019-20); Chhattisgarh unavailable; Madhya Pradesh and Uttar Pradesh not downloaded.'
        as coverage_note
from {{ ref('clean_mgnrega_district_month') }}
