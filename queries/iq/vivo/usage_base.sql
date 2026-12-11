-- IQ en vivo · base de horas de uso a grano usuario × mes × dimensiones (lo lee utils/iq_vivo.py).
-- Mismas reglas que 01_active_usage_hours.sql + scripts/build_usage_hours.py: app lms/app, sin duplicados por _id,
-- fecha = created_at (UTC). Se agrega por usuario para que Python cuente usuarios únicos exactos en cualquier grano
-- (mes, trimestre, semestre, año) sin traer cada evento. {proyecto} y @desde los pone el código.
WITH base AS (
  SELECT
    _id, app, user, time_view, created_at, roles_string, regional_name,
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
  FROM `{proyecto}.DVIQ_SIS.VIQ10_active_usage_hours`
  WHERE app IN ('lms', 'app')
    AND created_at >= TIMESTAMP(@desde)
  QUALIFY ROW_NUMBER() OVER (PARTITION BY _id ORDER BY created_at) = 1
)
SELECT
  user,
  EXTRACT(YEAR FROM created_at) AS Anio,
  EXTRACT(MONTH FROM created_at) AS Mes,
  Alliance, app, roles_string, Grado, regional_name,
  SUM(IFNULL(SAFE_CAST(time_view AS FLOAT64), 0)) AS seg,
  COUNT(*) AS registros,
  MAX(created_at) AS ultimo
FROM base
GROUP BY user, Anio, Mes, Alliance, app, roles_string, Grado, regional_name
