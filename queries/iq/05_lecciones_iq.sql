-- IQ · Lecciones por usuario (IQS, IQP, IQ512): una fila por usuario × área × componente académico
-- Alimenta: pestaña «IQ_lecciones» del Google Sheet de IQ -> utils/iq_data.load_iq_lecciones() -> página IQ (pages/2_IQ.py).
-- Se pega el resultado COMPLETO reemplazando el contenido anterior de la pestaña.
-- Copia textual de la consulta usada (dic-2026). Ver queries/iq/README.md.

WITH LECCIONES_RAW AS (
  WITH DATOS_QS AS (
  SELECT *,
    COALESCE(description_academic_resource_category,'No especificado') AS Recurso,
    ROUND(completed_status_log_view, 2) AS Status_consumo_recurso,
    ROUND((time_view_log_view/3600), 2) AS Horas_uso,
    CASE
      WHEN description_pensum_level IS NULL THEN TRIM(ARRAY_REVERSE(SPLIT(name_area_conocimiento, '-'))[SAFE_OFFSET(0)])
      ELSE description_pensum_level
    END AS nivel_temporal,
    EXTRACT(YEAR FROM created_at_log_view) AS `Año`,
    DATE(created_at_log_view) AS `Fecha`
  FROM `potent-poetry-284019.DVQS_SIS.VQS10_resourses`
),
FINAL_RECURSOS_QS AS (
  SELECT
    id_log_view,
    user_log_view,
    `Año`,
    Fecha,
    Recurso,
    Status_consumo_recurso,
    Horas_uso,
    CASE
      WHEN nivel_temporal = '1°' THEN '1° Grado'
      WHEN nivel_temporal = '2°' THEN '2° Grado'
      WHEN nivel_temporal = '3°' THEN '3° Grado'
      WHEN nivel_temporal = '4°' THEN '4° Grado'
      WHEN nivel_temporal = '5°' THEN '5° Grado'
      WHEN nivel_temporal = '6°' THEN '6° Grado'
      ELSE 'Sin información'
    END AS Grado,
    COALESCE(
      TRIM(SPLIT(name_area_conocimiento,'-')[SAFE_OFFSET(0)]),
      'Sin información') AS Area_Conocimiento,
    COALESCE(name_academic_component, 'Sin información') AS Componente_academico,
    E100812._ID AS TIPO,
    E100812.DESCRIPTION AS DESCRIPCION
  FROM DATOS_QS AS DATOS
  LEFT JOIN `potent-poetry-284019.DSGE_SIS.EGE100812_academic_component_category` E100812
    ON DATOS.id_academic_component_category = E100812._ID
),
INFO_USUARIO_QS AS (
  SELECT
    E100010._ID user_id,
    E100010.INCREMENTAL_USER_CODE incremental,
    concat(E100010.PROFILE_FIRST_NAME , " " , E100010.PROFILE_LAST_NAME) full_name,
    E100010.USERNAME email
  FROM `potent-poetry-284019.DSQS_SIS.EQS100010_user` E100010
),

DATOS_QP AS (
  SELECT *,
    COALESCE(description_academic_resource_category,'No especificado') AS Recurso,
    ROUND(completed_status_log_view, 2) AS Status_consumo_recurso,
    ROUND((time_view_log_view/3600), 2) AS Horas_uso,
    CASE
      WHEN description_pensum_level IS NULL THEN TRIM(ARRAY_REVERSE(SPLIT(name_area_conocimiento, '-'))[SAFE_OFFSET(1)])
      ELSE description_pensum_level
    END AS nivel_temporal,
    EXTRACT(YEAR FROM created_at_log_view) AS `Año`,
    DATE(created_at_log_view) AS `Fecha`
  FROM `potent-poetry-284019.DVQP_SIS.VQP10_resourses`
),
FINAL_RECURSOS_QP AS (
  SELECT
    id_log_view,
    user_log_view,
    `Año`,
    Fecha,
    Recurso,
    Status_consumo_recurso,
    Horas_uso,
    CASE
      WHEN nivel_temporal = '1' THEN '1° Grado'
      WHEN nivel_temporal = '2' THEN '2° Grado'
      WHEN nivel_temporal = '3' THEN '3° Grado'
      WHEN nivel_temporal = '4' THEN '4° Grado'
      WHEN nivel_temporal = '5' THEN '5° Grado'
      WHEN nivel_temporal = '6' THEN '6° Grado'
      WHEN nivel_temporal = '1er grado' THEN '1° Grado'
      WHEN nivel_temporal = '2do grado' THEN '2° Grado'
      WHEN nivel_temporal = '3er grado' THEN '3° Grado'
      WHEN nivel_temporal = '4to grado' THEN '4° Grado'
      WHEN nivel_temporal = '5to grado' THEN '5° Grado'
      WHEN nivel_temporal = '6to grado' THEN '6° Grado'
      ELSE 'Sin información'
    END AS Grado,
    COALESCE(
      TRIM(SPLIT(name_area_conocimiento,'-')[SAFE_OFFSET(0)]),
      'Sin información') AS Area_Conocimiento,
    COALESCE(name_academic_component, 'Sin información') AS Componente_academico,
    E100812._ID AS TIPO,
    E100812.DESCRIPTION AS DESCRIPCION
  FROM DATOS_QP AS DATOS
  LEFT JOIN `potent-poetry-284019.DSGE_SIS.EGE100812_academic_component_category` E100812
    ON DATOS.id_academic_component_category = E100812._ID
),
INFO_USUARIO_QP AS (
  SELECT
    E100010._ID user_id,
    E100010.INCREMENTAL_USER_CODE incremental,
    concat(E100010.PROFILE_FIRST_NAME , " " , E100010.PROFILE_LAST_NAME) full_name,
    E100010.USERNAME email
  FROM `potent-poetry-284019.DSQP_SIS.EQP100010_user` E100010
),

DATOS_QD AS (
  SELECT *,
    COALESCE(description_academic_resource_category,'No especificado') AS Recurso,
    ROUND(completed_status_log_view, 2) AS Status_consumo_recurso,
    ROUND((time_view_log_view/3600), 2) AS Horas_uso,
    CASE
      WHEN description_pensum_level IS NULL THEN TRIM(ARRAY_REVERSE(SPLIT(name_area_conocimiento, '-'))[SAFE_OFFSET(0)])
      ELSE description_pensum_level
    END AS nivel_temporal,
    EXTRACT(YEAR FROM created_at_log_view) AS `Año`,
    DATE(created_at_log_view) AS `Fecha`
  FROM `potent-poetry-284019.DVQD_SIS.VQD10_resourses`
),
FINAL_RECURSOS_QD AS (
  SELECT
    id_log_view,
    user_log_view,
    `Año`,
    Fecha,
    Recurso,
    Status_consumo_recurso,
    Horas_uso,
    nivel_temporal AS Grado,
    COALESCE(
      TRIM(SPLIT(name_area_conocimiento,'-')[SAFE_OFFSET(0)]),
      'Sin información') AS Area_Conocimiento,
    COALESCE(name_academic_component, 'Sin información') AS Componente_academico,
    E100812._ID AS TIPO,
    E100812.DESCRIPTION AS DESCRIPCION
  FROM DATOS_QD AS DATOS
  LEFT JOIN `potent-poetry-284019.DSGE_SIS.EGE100812_academic_component_category` E100812
    ON DATOS.id_academic_component_category = E100812._ID
),
INFO_USUARIO_QD AS (
  SELECT
    E100010._ID user_id,
    E100010.INCREMENTAL_USER_CODE incremental,
    concat(E100010.PROFILE_FIRST_NAME , " " , E100010.PROFILE_LAST_NAME) full_name,
    E100010.USERNAME email
  FROM `potent-poetry-284019.DSQD_SIS.EQD100010_user` E100010
)

SELECT
  'IQS' AS Program,
  F.*,
  IU.email as Correo,
  IU.incremental as ID_SIS,
  IU.FULL_NAME AS Nombre
FROM FINAL_RECURSOS_QS AS F
LEFT JOIN INFO_USUARIO_QS AS IU
  ON IU.user_id = F.user_log_view
WHERE REGEXP_CONTAINS(LOWER(DESCRIPCION), 'lecci')

UNION ALL

SELECT
  'IQP' AS Program,
  F.*,
  IU.email as Correo,
  IU.incremental as ID_SIS,
  IU.FULL_NAME AS Nombre
FROM FINAL_RECURSOS_QP AS F
LEFT JOIN INFO_USUARIO_QP AS IU
  ON IU.user_id = F.user_log_view
WHERE REGEXP_CONTAINS(LOWER(DESCRIPCION), 'lecci')

UNION ALL

SELECT
  'IQD' AS Program,
  F.*,
  IU.email as Correo,
  IU.incremental as ID_SIS,
  IU.FULL_NAME AS Nombre
FROM FINAL_RECURSOS_QD AS F
LEFT JOIN INFO_USUARIO_QD AS IU
  ON IU.user_id = F.user_log_view
WHERE REGEXP_CONTAINS(LOWER(DESCRIPCION), 'lecci')
),

NORMALIZADA AS (
  SELECT
    IF(Program = 'IQD', 'IQ512', Program) AS Programa,
    id_log_view,
    user_log_view,
    `Año` AS Anio,
    DATE(Fecha) AS Fecha,
    IF(SAFE_CAST(Status_consumo_recurso AS FLOAT64) BETWEEN 0 AND 100,
       SAFE_CAST(Status_consumo_recurso AS FLOAT64), NULL) AS Status_pct,
    Horas_uso AS Horas_uso_raw,
    LEAST(Horas_uso, 4) AS Horas_uso_ajustada,
    CASE
      WHEN Program = 'IQP' AND REGEXP_CONTAINS(Componente_academico, r'(?i)^G[1-6][_ -]')
        THEN CONCAT(REGEXP_EXTRACT(Componente_academico, r'(?i)^G([1-6])[_ -]'), '° Grado')
      WHEN Program = 'IQS' AND Area_Conocimiento = 'Sin información'
        THEN 'Sin información'
      ELSE Grado
    END                                                 AS Nivel,
    IF(Program = 'IQD', 'Curso/edición', 'Grado')       AS Tipo_nivel,
    Area_Conocimiento,
    Componente_academico,
    ID_SIS,
    REGEXP_CONTAINS(LOWER(IFNULL(Correo, '')), r'@(iqsecundaria|iqprimaria|kuepa)') AS Es_interno
  FROM LECCIONES_RAW
)

SELECT *
FROM NORMALIZADA
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY Programa, user_log_view, Area_Conocimiento, Componente_academico
  ORDER BY Horas_uso_raw DESC NULLS LAST, Fecha DESC, id_log_view
) = 1
ORDER BY Programa, user_log_view
