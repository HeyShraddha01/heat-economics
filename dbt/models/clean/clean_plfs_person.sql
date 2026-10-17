-- PLFS persons with final weight and labour-status flags (0/1 integers, portable).
-- Reference implementation: ingest/plfs.py (prepare_persons).
with src as (
    select * from {{ source('raw', 'plfs_person') }}
),

coded as (
    select
        *,
        case
            when ps in (11, 12, 21, 31, 41, 51) then ps
            when ps between 81 and 99 and ss in (11, 12, 21, 31, 41, 51) then ss
        end as work_code
    from src
)

select
    st,
    dist,
    sector,
    st * 1000 + dist * 10 + sector as stratum,
    fsu as psu,
    hhno,
    persno,
    sex,
    age,
    ps,
    ss,
    cws,
    nic,
    {{ final_weight('mult', 'nss', 'nsc', 'no_qtr') }} as weight,
    case when work_code is not null then 1 else 0 end as employed_us,
    case when work_code is not null or ps = 81 then 1 else 0 end as in_lf_us,
    case when cws in (11, 12, 21, 31, 41, 42, 51, 61, 62, 71, 72) then 1 else 0 end as employed_cws,
    case when cws in (11, 12, 21, 31, 41, 42, 51, 61, 62, 71, 72, 81, 82) then 1 else 0 end
        as in_lf_cws,
    case work_code
        when 11 then 'own_account'
        when 12 then 'employer'
        when 21 then 'unpaid_helper'
        when 31 then 'regular'
        when 41 then 'casual'
        when 51 then 'casual'
    end as status_group,
    -- outdoor/informal proxy: agriculture or construction (NIC 01, 41-43) or casual labour
    case
        when work_code is not null
            and (nic in ('01', '41', '42', '43') or work_code in (41, 51)) then 1
        else 0
    end as outdoor_work
from coded
