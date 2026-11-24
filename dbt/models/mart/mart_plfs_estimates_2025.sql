-- Survey-weighted ratio estimates for the official PLFS 2025 design.
-- Reference implementation: analysis/survey.py (ratio_estimate with n_column='nsc').
-- The variance is the SRSWR ratio-MSE at the FSU level within each design cell
-- (var_stratum = stratum x sub-stratum x SSS), with FPC nsc/(nsc-1). Domains that
-- cut across cells are handled by zero-filling FSU scores. District estimates carry
-- a design-validity flag: district is the basic stratum only where bstrm starts 'D'.
with persons as (
    select * from {{ ref('clean_plfs_person_2025') }} where age >= 15
),

obs as (
    select var_stratum, psu, weight, sec, st, dc, nss_reg, bstrm, sex,
           'lfpr' as indicator, 'ps_ss' as basis, in_lf_us as y, 1 as x from persons
    union all
    select var_stratum, psu, weight, sec, st, dc, nss_reg, bstrm, sex,
           'wpr', 'ps_ss', employed_us, 1 from persons
    union all
    select var_stratum, psu, weight, sec, st, dc, nss_reg, bstrm, sex,
           'lfpr', 'cws', in_lf_cws, 1 from persons
    union all
    select var_stratum, psu, weight, sec, st, dc, nss_reg, bstrm, sex,
           'wpr', 'cws', employed_cws, 1 from persons
    union all
    select var_stratum, psu, weight, sec, st, dc, nss_reg, bstrm, sex,
           'unpaid_helper_share', 'ps_ss',
           case when status_group = 'unpaid_helper' then 1 else 0 end, employed_us
    from persons
    union all
    select var_stratum, psu, weight, sec, st, dc, nss_reg, bstrm, sex,
           'outdoor_share', 'ps_ss', outdoor_work, employed_us
    from persons
),

obs_dom as (
    select
        o.var_stratum, o.psu, o.weight, o.y, o.x, o.sex, o.indicator, o.basis,
        g.geo_level,
        case g.geo_level
            when 'district' then o.st || o.dc
            when 'nss_region' then o.nss_reg
            when 'state' then o.st
            else 'IN'
        end as geo_id,
        s.sector_grp,
        case
            when g.geo_level = 'district' and substr(o.bstrm, 1, 1) = 'D' then 1
            when g.geo_level = 'district' then 0
        end as district_design_valid
    from obs as o
    cross join (values ('district'), ('nss_region'), ('state'), ('national')) as g (geo_level)
    cross join (values ('rural'), ('urban'), ('total')) as s (sector_grp)
    where s.sector_grp = 'total'
        or (s.sector_grp = 'rural' and o.sec = 1)
        or (s.sector_grp = 'urban' and o.sec = 2)
),

keyed as (
    select
        *,
        concat_ws('|', geo_level, geo_id, sector_grp, cast(sex as varchar), indicator, basis)
            as domain_id
    from obs_dom
),

totals as (
    select
        domain_id, geo_level, geo_id, sector_grp, sex, indicator, basis,
        max(district_design_valid) as district_design_valid,
        sum(weight * y) as num_total,
        sum(weight * x) as den_total,
        sum(case when x > 0 then 1 else 0 end) as n_unweighted
    from keyed
    group by domain_id, geo_level, geo_id, sector_grp, sex, indicator, basis
    having sum(weight * x) > 0
),

scores as (
    select k.domain_id, k.var_stratum, k.psu,
           sum(k.weight * (k.y - t.num_total / t.den_total * k.x)) as z
    from keyed as k
    inner join totals as t on k.domain_id = t.domain_id
    group by k.domain_id, k.var_stratum, k.psu
),

design as (
    select distinct var_stratum, psu from {{ ref('clean_plfs_person_2025') }}
),

n_h as (
    select var_stratum, max(nsc) as n_fsu
    from {{ ref('clean_plfs_person_2025') }}
    group by var_stratum
),

filled as (
    select ds.domain_id, d.var_stratum, d.psu, coalesce(sc.z, 0) as z
    from (select distinct domain_id, var_stratum from scores) as ds
    inner join design as d on ds.var_stratum = d.var_stratum
    left join scores as sc
        on ds.domain_id = sc.domain_id and d.var_stratum = sc.var_stratum and d.psu = sc.psu
),

dev as (
    select domain_id, var_stratum, z - avg(z) over (partition by domain_id, var_stratum) as dz
    from filled
),

variance as (
    select
        dev.domain_id,
        sum(case when n_h.n_fsu > 1 then n_h.n_fsu * 1.0 / (n_h.n_fsu - 1) * dz * dz else 0 end)
            as var_num
    from dev
    inner join n_h on dev.var_stratum = n_h.var_stratum
    group by dev.domain_id
),

est as (
    select
        t.geo_level, t.geo_id, t.sector_grp, t.sex, t.indicator, t.basis,
        t.district_design_valid,
        t.num_total / t.den_total as estimate,
        sqrt(v.var_num) / t.den_total as se,
        t.n_unweighted, t.num_total, t.den_total
    from totals as t
    inner join variance as v on t.domain_id = v.domain_id
)

select
    *,
    case when estimate > 0 then se / estimate end as rse,
    case
        when n_unweighted < {{ var('suppress_min_n') }}
            or estimate = 0
            or se / estimate > {{ var('suppress_max_rse') }} then 'suppressed'
        when se / estimate > {{ var('caution_rse') }} then 'caution'
        else 'ok'
    end as flag
from est
