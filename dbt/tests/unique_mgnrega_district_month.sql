select state_code, district_code, fin_year, month_num
from {{ ref('clean_mgnrega_district_month') }}
group by state_code, district_code, fin_year, month_num
having count(*) > 1
