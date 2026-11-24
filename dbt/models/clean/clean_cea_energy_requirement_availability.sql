-- State-level CEA energy requirement vs availability; standardised state code,
-- entity flag, and derived energy shortfall (requirement minus availability).
with src as (
    select
        source_row_id,
        period_month,
        state_name,
        state_code,
        energy_requirement_mu,
        energy_availability_mu
    from {{ source('raw', 'cea_energy_requirement_availability') }}
)

select
    source_row_id,
    period_month,
    state_name,
    case
        when state_code is null then null
        else lpad(cast(cast(state_code as integer) as varchar), 2, '0')
    end as state_code_2d,
    case when state_code is null then 'non_state' else 'state' end as entity_type,
    energy_requirement_mu,
    energy_availability_mu,
    energy_requirement_mu - energy_availability_mu as shortfall_mu,
    case
        when energy_requirement_mu > 0
            then (energy_requirement_mu - energy_availability_mu) / energy_requirement_mu * 100
        else null
    end as shortfall_pct
from src
