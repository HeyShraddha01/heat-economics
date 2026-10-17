-- Published (non-suppressed) estimates must meet the sample-size and precision rules.
select * from {{ ref('mart_plfs_estimates') }}
where flag <> 'suppressed'
  and (n_unweighted < {{ var('suppress_min_n') }} or rse > {{ var('suppress_max_rse') }})
