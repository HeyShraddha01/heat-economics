# Unresolved mapping register

Crosswalk records that are preserved but unresolved/ambiguous. None are force-matched;
fuzzy candidates are for manual review only. Populated from the crosswalk audit.

## PLFS → LGD unresolved (71 of 771)

Preserved by `(st, dc)` code with their MoSPI district name; no LGD match at the exact
level and no safe fuzzy candidate ≥ 88. These are primarily districts where the PLFS
`(st, dc)` code maps to a name that differs from the LGD spelling, or split/renamed
districts. They are retained in the crosswalk output with `match_status = 'unresolved'`.

## MGNREGA → LGD unresolved (59 of 555)

NREGA state/district codes with no exact LGD match; retained with provenance.

## Known name collisions (documented, not silently dropped)

- Bijapur (Chhattisgarh vs Karnataka) — rename rewrites both to Karnataka (see
  `geographic_coverage_report.md`); the ~250k Chhattisgarh error is documented.
- Bilaspur, Balrampur, Pratapgarh, Hamirpur, Aurangabad — exact-match collisions across
  states, each small.

## Status

None of the unresolved records are dropped or imputed; they flow through the pipeline
with `match_status` flags so downstream consumers can see exactly which districts lack a
validated mapping. A geometry-based disambiguation (district centroid vs state
boundaries) is the documented next step to resolve the collisions precisely.
