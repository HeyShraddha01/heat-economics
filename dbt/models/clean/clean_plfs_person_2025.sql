-- Official PLFS 2025 person CSV -> clean classification + design keys.
-- Reference implementation: ingest/plfs_official.py (prepare_official_persons).
-- The variance-relevant design fields are var_stratum (stratum x sub-stratum x SSS),
-- psu (FSU) and nsc (FSUs surveyed); zst/caph/smallh are folded into MULT already.
with src as (
    select * from {{ source('raw', 'plfs_person_2025_csv') }}
),

coded as (
    select
        cast(nullif(trim(sec), '') as integer) as sec,
        trim(st) as st,
        trim(dc) as dc,
        trim(nss_reg) as nss_reg,
        trim(bstrm) as bstrm,
        trim(strm) as strm,
        trim(grp) as grp,
        trim(sstrm) as sstrm,
        trim(mfsu) as psu,
        trim(sss) as sss,
        cast(nullif(trim(sex), '') as integer) as sex,
        cast(nullif(trim(age), '') as integer) as age,
        cast(nullif(trim(pas), '') as integer) as ps,
        cast(nullif(trim(sas), '') as integer) as ss,
        cast(nullif(trim(acws), '') as integer) as cws,
        trim(ind_pas) as ind_pas,
        trim(ind_sas) as ind_sas,
        cast(nullif(trim(nsc), '') as integer) as nsc,
        cast(nullif(trim(mult), '') as double) / 100.0 as weight
    from src
),

with_work as (
    select
        *,
        case
            when ps in (11, 12, 21, 31, 41, 51) then ps
            when ps between 81 and 99 and ss in (11, 12, 21, 31, 41, 51) then ss
        end as work_code
    from coded
)

select
    sec,
    st,
    dc,
    nss_reg,
    bstrm,
    psu,
    sex,
    age,
    ps,
    ss,
    cws,
    weight,
    nsc,
    case when work_code is not null then 1 else 0 end as employed_us,
    case when work_code is not null or ps = 81 then 1 else 0 end as in_lf_us,
    case when cws in (11, 12, 21, 31, 41, 42, 51, 61, 62, 71, 72) then 1 else 0 end
        as employed_cws,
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
    -- outdoor/informal proxy: agriculture (NIC 01) or construction (NIC 41-43) or casual
    case
        when work_code is not null
            and (
                work_code in (41, 51)
                or case
                    when ps in (11, 12, 21, 31, 41, 51) then substr(ind_pas, 1, 2)
                    else substr(ind_sas, 1, 2)
                end in ('01', '41', '42', '43')
            ) then 1
        else 0
    end as outdoor_work,
    cast(sec as varchar) || '|' || st || '|' || strm || '|' || grp
        || '|' || sstrm || '|' || sss as var_stratum
from with_work
