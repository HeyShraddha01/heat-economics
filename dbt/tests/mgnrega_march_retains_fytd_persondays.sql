select
    mart.state_code,
    mart.district_code,
    mart.fin_year
from {{ ref('mart_mgnrega_women_share_month') }} as mart
inner join {{ source('raw', 'mgnrega_district_month') }} as src
    on mart.state_code = cast(src.state_code as varchar)
    and mart.district_code = cast(src.district_code as varchar)
    and mart.fin_year = cast(src.fin_year as varchar)
    and mart.month_num = cast(src.month_num as integer)
where mart.month_num = 12
    and mart.fytd_persondays <> cast(src.Persondays_of_Central_Liability_so_far as double)
