{# PLFS weight: MULT / (NO_QTR * 100) when NSS = NSC, else MULT / (NO_QTR * 200).
   Mirrors ingest.plfs.final_weight. #}
{% macro final_weight(mult, nss, nsc, no_qtr) -%}
  ({{ mult }} / ({{ no_qtr }} * case when {{ nss }} = {{ nsc }} then 100.0 else 200.0 end))
{%- endmacro %}
