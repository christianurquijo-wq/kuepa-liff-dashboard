-- IQ · Active usage hours (horas de uso por evento, LMS + app móvil)
-- Alimenta: data/iq/usage_hours/crudo/ -> scripts/build_usage_hours.py -> Análisis dinámico, Detalle de consumo, Cobertura.
-- Ojo: build_usage_hours.py exige el AÑO COMPLETO (desde el 1 de enero) del año que se recalcula.
-- Copia textual de la consulta usada (dic-2026). Ver queries/iq/README.md.

SELECT *,
FORMAT_TIMESTAMP('%B', created_at) AS MES,
EXTRACT(YEAR FROM created_at) AS ANIO,
CASE
  WHEN alliance_id = '6303ed6b3138387a1669d8da' THEN 'IQ Secundaria'
  WHEN alliance_id = '5fc1417018d8cca721c0b9fc' THEN 'IQ Primaria'
  WHEN alliance_id = '5fc1417018d8cca721c0ba02' THEN '512'
  ELSE NULL
END AS Alliance,
CASE
  WHEN level_string IN ('1er grado', '1°', '1') THEN '1er grado'
  WHEN level_string IN ('2do grado', '2°', '2') THEN '2do grado'
  WHEN level_string IN ('3er grado', '3°', '3') THEN '3er grado'
  WHEN level_string IN ('4to grado', '4°', '4') THEN '4to grado'
  WHEN level_string IN ('5to grado', '5°', '5') THEN '5to grado'
  WHEN level_string IN ('6to grado', '6°', '6') THEN '6to grado'
  WHEN level_string IS NULL THEN 'No especificado'
  ELSE NULL
END AS Grado
FROM `potent-poetry-284019.DVIQ_SIS.VIQ10_active_usage_hours`
WHERE app IN ('lms', 'app')
    AND created_at >= '2026-09-01' --AND created_at < '2026-09-01'
