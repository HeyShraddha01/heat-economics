-- Survey-weighted ratio estimates with Taylor-linearised SEs (with-replacement PSU
-- approximation within strata). Reference implementation: analysis/survey.py.
-- PSUs in a domain's strata with no domain members contribute a zero score.
with persons as (
    select * from {{ ref('clean_plfs_person') }} where age >= 15
),

obs as (
    select stratum, psu, weight, st, sector, sex,
           'lfpr' as indicator, 'ps_ss' as basis, in_lf_us as y, 1 as x from persons
    union all
    select stratum, psu, weight, st, sector, sex, 'wpr', 'ps_ss', employed_us, 1 from persons
    union all
    select stratum, psu, weight, st, sector, sex, 'lfpr', 'cws', in_lf_cws, 1 from persons
    union all
    select stratum, psu, weight, st, sector, sex, 'wpr', 'cws', employed_cws, 1 from persons
    union all
    select stratum, psu, weight, st, sector, sex, 'unpaid_helper_share', 'ps_ss',
           case when status_group = 'unpaid_helper' then 1 else 0 end, employed_us
    from persons
    union all
    select stratum, psu, weight, st, sector, sex, 'outdoor_share', 'ps_ss',
           outdoor_work, employed_us
    from persons
),

obs_dom as (
    select
        o.stratum, o.psu, o.weight, o.y, o.x, o.sex, o.indicator, o.basis,
        g.geo_level,
        case when g.geo_level = 'state' then cast(o.st as varchar) else 'IN' end as geo_id,
        s.sector_grp
    from obs as o
    cross join (values ('state'), ('national')) as g (geo_level)
    cross join (values ('rural'), ('urban'), ('total')) as s (sector_grp)
    where s.sector_grp = 'total'
        or (s.sector_grp = 'rural' and o.sector = 1)
        or (s.sector_grp = 'urban' and o.sector = 2)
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
        sum(weight * y) as num_total,
        sum(weight * x) as den_total,
        sum(case when x > 0 then 1 else 0 end) as n_unweighted
    from keyed
    group by domain_id, geo_level, geo_id, sector_grp, sex, indicator, basis
    having sum(weight * x) > 0
),

scores as (
    select k.domain_id, k.stratum, k.psu,
           sum(k.weight * (k.y - t.num_total / t.den_total * k.x)) as z
    from keyed as k
    inner join totals as t on k.domain_id = t.domain_id
    group by k.domain_id, k.stratum, k.psu
),

design as (
    select distinct stratum, psu from {{ ref('clean_plfs_person') }}
),

n_h as (
    select stratum, count(*) as n_psu from design group by stratum
),

filled as (
    select ds.domain_id, d.stratum, d.psu, coalesce(sc.z, 0) as z
    from (select distinct domain_id, stratum from scores) as ds
    inner join design as d on ds.stratum = d.stratum
    left join scores as sc
        on ds.domain_id = sc.domain_id and d.stratum = sc.stratum and d.psu = sc.psu
),

dev as (
    select domain_id, stratum, z - avg(z) over (partition by domain_id, stratum) as dz
    from filled
),

variance as (
    select
        dev.domain_id,
        sum(case when n_h.n_psu > 1 then n_h.n_psu * 1.0 / (n_h.n_psu - 1) * dz * dz else 0 end)
            as var_num
    from dev
    inner join n_h on dev.stratum = n_h.stratum
    group by dev.domain_id
),

est as (
    select
        t.geo_level, t.geo_id, t.sector_grp, t.sex, t.indicator, t.basis,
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
