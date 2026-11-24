-- NASA POWER daily values per cell; -999 -> null; NWS heat index from Tmax and mean RH.
with src as (
    select
        cell_id,
        obs_date,
        source_tile_ids,
        case when t2m_max = -999 then null else t2m_max end as tmax_c,
        case when t2m_min = -999 then null else t2m_min end as tmin_c,
        case when rh2m = -999 then null else rh2m end as rh_pct
    from {{ source('raw', 'power_daily_cell') }}
)

select
    *,
    {{ heat_index_c('tmax_c', 'rh_pct') }} as heat_index_c
from src
