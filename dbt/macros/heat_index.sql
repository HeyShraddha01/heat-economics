{# NWS heat index in °C from air temperature (°C) and relative humidity (%).
   Mirrors analysis.heat.heat_index_c; portable CASE/GREATEST/SQRT only. #}
{% macro heat_index_c(t_c, rh) -%}
  {%- set t = "(" ~ t_c ~ " * 9.0 / 5.0 + 32.0)" -%}
  {%- set r = "(" ~ rh ~ ")" -%}
  {%- set simple = "(0.5 * (" ~ t ~ " + 61.0 + (" ~ t ~ " - 68.0) * 1.2 + " ~ r ~ " * 0.094))" -%}
  {%- set roth -%}
    (-42.379 + 2.04901523 * {{ t }} + 10.14333127 * {{ r }} - 0.22475541 * {{ t }} * {{ r }}
     - 0.00683783 * {{ t }} * {{ t }} - 0.05481717 * {{ r }} * {{ r }}
     + 0.00122874 * {{ t }} * {{ t }} * {{ r }} + 0.00085282 * {{ t }} * {{ r }} * {{ r }}
     - 0.00000199 * {{ t }} * {{ t }} * {{ r }} * {{ r }})
  {%- endset -%}
  {%- set adj -%}
    (case
       when {{ r }} < 13 and {{ t }} >= 80 and {{ t }} <= 112
         then -((13 - {{ r }}) / 4.0) * sqrt(greatest((17 - abs({{ t }} - 95.0)) / 17.0, 0))
       when {{ r }} > 85 and {{ t }} >= 80 and {{ t }} <= 87
         then (({{ r }} - 85) / 10.0) * ((87 - {{ t }}) / 5.0)
       else 0 end)
  {%- endset -%}
  (case
     when {{ t_c }} is null or {{ rh }} is null then null
     when ({{ simple }} + {{ t }}) / 2.0 >= 80 then ({{ roth }} + {{ adj }} - 32.0) * 5.0 / 9.0
     else ({{ simple }} - 32.0) * 5.0 / 9.0
   end)
{%- endmacro %}
