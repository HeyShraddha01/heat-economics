-- Typed view of the supplied consolidated table. NREGA codes remain text and names are labels.
with src as (
    select * from {{ source('raw', 'mgnrega_district_month') }}
),

typed as (
    select
        cast(state_code as varchar) as state_code,
        cast(state_name as varchar) as state_name,
        cast(district_code as varchar) as district_code,
        cast(district_name_latest as varchar) as district_name_latest,
        cast(fin_year as varchar) as fin_year,
        cast(month as varchar) as month_name,
        cast(month_num as integer) as month_num,
        cast(month_start as date) as month_start,
        cast(n_snapshots as integer) as n_snapshots,
        cast(persondays_in_month_derived as double) as persondays_in_month_derived,
        cast(Persondays_of_Central_Liability_so_far as double) as fytd_persondays,
        cast(Women_Persondays as double) as fytd_women_persondays,
        cast(Total_Households_Worked as double) as fytd_households_worked,
        cast(flag_fytd_decrease_vs_prev_month as boolean) as flag_fytd_decrease_vs_prev_month,
        cast(flag_single_snapshot as boolean) as flag_single_snapshot,
        cast(flag_pct_payments_invalid as boolean) as flag_pct_payments_invalid,
        cast(flag_district_name_normalized as boolean) as flag_district_name_normalized
    from src
),

with_previous as (
    select
        *,
        lag(fytd_women_persondays) over (
            partition by state_code, district_code, fin_year order by month_num
        ) as previous_month_fytd_women_persondays
    from typed
)

select
    state_code,
    state_name,
    district_code,
    district_name_latest,
    fin_year,
    month_name,
    month_num,
    month_start,
    n_snapshots,
    persondays_in_month_derived,
    fytd_persondays,
    fytd_women_persondays,
    case
        when month_num = 1 then fytd_women_persondays
        else fytd_women_persondays - previous_month_fytd_women_persondays
    end as women_persondays_in_month_derived,
    fytd_households_worked,
    flag_fytd_decrease_vs_prev_month,
    flag_single_snapshot,
    flag_pct_payments_invalid,
    flag_district_name_normalized
from with_previous
