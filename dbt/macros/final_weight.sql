{# PLFS README final-weight convention. Mirrors ingest.plfs.final_weight. #}
{% macro final_weight(mult) -%}
  ({{ mult }} / 100.0)
{%- endmacro %}
