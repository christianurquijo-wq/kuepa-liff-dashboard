-- IQ en vivo · Tipos de recurso · IQ SECUNDARIA (lo lee utils/iq_vivo.py).
-- Igual a 03_tipos_recurso_iqs.sql salvo: ROLES sin duplicados, Alianza 'IQ Secundaria' en RCP, fecha desde @desde y solo las columnas que usa
-- scripts/build_tipos_recurso.py (NOMBRE, CORREO, centro y distrito no salen de BigQuery). {proyecto} lo pone el código.
SELECT user_id, fecha, status, academic_component_id, resource_name, roles_string, REGION, Alliance, origen, GRADO, knowledge_area_name, score, Tipo_recurso, Leccion_asociada
FROM (
WITH VIEW_IQ AS (
  SELECT
    user_id,
    date_attempt,
    time_view,
    log_view_id,
    score,
    status,
    academic_resource_id,
    resource_name,
    academic_resource_config_category,
    knowledge_area_name,
    academic_resource_category_id,
    academic_resource_config_id,
    alliance_id,
  FROM `{proyecto}.DVQS_SIS.VQS10_academic_resource_attempt_time_view`
),

E100010 AS (
  SELECT
    _ID AS user_id,
    INCREMENTAL_USER_CODE AS incremental,
    CONCAT(PROFILE_FIRST_NAME , " " , PROFILE_LAST_NAME) AS full_name,
    PROFILE_EMAIL AS email,
    PROFILE_HEADQUARTER
  FROM `{proyecto}.DSQS_SIS.EQS100010_user`
),

INFO_USUARIO AS (
  SELECT DISTINCT
    E100010.user_id,
    E100010.incremental,
    E100010.full_name,
    E100010.email,
    E100010.PROFILE_HEADQUARTER,
    headquarter_sis.name AS CENTRO_EDUCATIVO,
    REGEXP_REPLACE(headquarter_sis.localization.regional, r'^\d+\s*-\s*', '') AS REGION,
    headquarter_sis.localization.regional AS CODIGO_REGION,
    headquarter_sis.localization.district AS DISTRITO
  FROM E100010
  LEFT JOIN `{proyecto}.DVQS_SIS.headquarters_sis` AS headquarter_sis
    ON E100010.PROFILE_HEADQUARTER = headquarter_sis._id
),

ROLES AS (
  -- CORREGIDO (dic-2026): una sola combinación rol/grado por usuario (la más reciente). Antes era DISTINCT y un
  -- usuario con varias combinaciones duplicaba sus filas (y sus horas) en el LEFT JOIN.
  SELECT user, roles_string, level_string
  FROM (
    SELECT user, roles_string, level_string, MAX(created_at) AS ultimo, COUNT(*) AS n
    FROM `{proyecto}.DVIQ_SIS.VIQ10_active_usage_hours`
    GROUP BY user, roles_string, level_string
  )
  QUALIFY ROW_NUMBER() OVER (PARTITION BY user ORDER BY ultimo DESC, n DESC) = 1
),

COMPONENTES_TOTALES AS (
  SELECT
    V.user_id,
    V.date_attempt,
    ROUND((V.time_view/3600), 3) AS time_view,
    NULL AS progress,
    V.score,
    V.status,
    V.academic_resource_id,
    V.resource_name,
    V.academic_resource_config_category,
    V.knowledge_area_name,
    'No Aplica' AS group_id,
    V.log_view_id,
    V.academic_resource_category_id,
    V.academic_resource_config_id,
    CASE
      WHEN V.alliance_id = '6303ed6b3138387a1669d8da' THEN 'IQ Secundaria'
      WHEN V.alliance_id = '5fc1417018d8cca721c0b9fc' THEN 'IQ Primaria'
      WHEN V.alliance_id = '5fc1417018d8cca721c0ba02' THEN '512'
      ELSE NULL
    END AS Alliance,
    IU.full_name AS NOMBRE,
    IU.email AS CORREO,
    IU.CENTRO_EDUCATIVO,
    IU.REGION,
    IU.CODIGO_REGION,
    IU.DISTRITO,
    R.roles_string,
    CASE
      WHEN REGEXP_CONTAINS(R.level_string, r'^1') THEN '1er grado'
      WHEN REGEXP_CONTAINS(R.level_string, r'^2') THEN '2do grado'
      WHEN REGEXP_CONTAINS(R.level_string, r'^3') THEN '3er grado'
      WHEN REGEXP_CONTAINS(R.level_string, r'^4') THEN '4to grado'
      WHEN REGEXP_CONTAINS(R.level_string, r'^5') THEN '5to grado'
      WHEN REGEXP_CONTAINS(R.level_string, r'^6') THEN '6to grado'
      WHEN R.level_string IS NULL THEN 'No especificado'
      ELSE NULL
    END AS Grado
  FROM VIEW_IQ V
  LEFT JOIN INFO_USUARIO IU ON V.user_id = IU.user_id
  LEFT JOIN ROLES R ON R.user = V.user_id
),

RCP AS (
  SELECT
    user_id,
    created_at_log,
    time_view,
    progress,
    academic_componet_id,
    resource_name,
    knowledge_area_name,
    group_id,
    log_id,
    academic_resource_category_id,
    'IQ Secundaria' AS Alliance  -- CORREGIDO (dic-2026): antes decía 'IQ Primaria'
  FROM `{proyecto}.DVQS_SIS.VQS10_academic_resource_course_progress`
),

RECURSOS AS (
  SELECT
    RCP.user_id,
    RCP.created_at_log as fecha,
    ROUND((RCP.time_view/3600), 3) AS time_view,
    COALESCE(RCP.progress, 0) AS progress,
    NULL AS score,
    'No Aplica' AS status,
    RCP.academic_componet_id AS academic_component_id,
    RCP.resource_name,
    'Componente académico' AS academic_resource_config_category,
    RCP.knowledge_area_name,
    RCP.group_id,
    RCP.log_id,
    RCP.academic_resource_category_id,
    'No Aplica' AS academic_resource_config_id,
    R.roles_string,
    IU.full_name AS NOMBRE,
    IU.email AS CORREO,
    IU.CENTRO_EDUCATIVO,
    IU.REGION,
    IU.CODIGO_REGION,
    IU.DISTRITO,
    RCP.Alliance
  FROM RCP
  LEFT JOIN ROLES R on R.user = RCP.user_id
  LEFT JOIN INFO_USUARIO IU ON IU.user_id = RCP.user_id
),

FINAL AS (
  SELECT
    user_id, fecha, time_view, progress, score, status, academic_component_id, resource_name,
    academic_resource_config_category, knowledge_area_name, group_id, log_id, academic_resource_category_id, academic_resource_config_id,
    roles_string, NOMBRE, CORREO, CENTRO_EDUCATIVO, REGION, CODIGO_REGION, DISTRITO, Alliance,
    'academic_component' AS origen
  FROM RECURSOS

  UNION ALL

  SELECT
    user_id, date_attempt as fecha, time_view, progress, score, status, academic_resource_id AS academic_component_id, resource_name,
    academic_resource_config_category, knowledge_area_name, group_id, log_view_id as log_id, academic_resource_category_id, academic_resource_config_id,
    roles_string, NOMBRE, CORREO, CENTRO_EDUCATIVO, REGION, CODIGO_REGION, DISTRITO, Alliance,
    'attempts' AS origen
  FROM COMPONENTES_TOTALES
),

CURRENT_LEVEL AS (
  SELECT __USER, CURRENT_LEVEL FROM `{proyecto}.DSQS_SIS.EQS100012_programs`
),

PENSUM_LEVEL AS (
  SELECT _ID, NAME FROM `{proyecto}.DSQS_SIS.EQS100405_pensum_level`
),

COMPONENTES_BASE AS (
  SELECT _ID, PARENT, NAME, CONFIG_CONTENT, CREATED_AT, UPDATED_AT, false AS CONFIG_IS_DIAGNOSTIC FROM `{proyecto}.DSQS_SIS.EQS100150_academic_component`
  UNION ALL SELECT _ID, 'NO APLICA' AS PARENT, NAME, CONFIG_CONTENT, CREATED_AT, UPDATED_AT, CONFIG_IS_DIAGNOSTIC FROM `{proyecto}.DSQS_SIS.EQS100198_simulacrum`
  UNION ALL SELECT _ID, 'NO APLICA' AS PARENT, NAME, CONFIG_CONTENT, CREATED_AT, UPDATED_AT, false AS CONFIG_IS_DIAGNOSTIC  FROM `{proyecto}.DSQS_SIS.EQS100197_diagnostic`
),

LESSON_PROGRESS_B AS (
  SELECT user_id, academic_componet_id, ROUND(COALESCE(progress, 0), 1) AS Progreso_leccion
  FROM `{proyecto}.DVQS_SIS.VQS10_academic_component_progress`
  WHERE academic_component_category_name = 'lesson'
  QUALIFY ROW_NUMBER() OVER(PARTITION BY user_id, academic_componet_id ORDER BY progress DESC) = 1
),

PREVIA AS (
  SELECT F.*,
    REGEXP_EXTRACT(knowledge_area_name, r'[1-6]') AS level_component,
    REGEXP_EXTRACT(C.NAME, r'[1-6]') AS level_grade,
    C.NAME AS GRADO,
    EXTRACT(MONTH FROM fecha) AS MES,
    EXTRACT(YEAR FROM fecha) AS ANIO
  FROM FINAL F
  LEFT JOIN CURRENT_LEVEL B ON F.user_id = B.__USER
  LEFT JOIN PENSUM_LEVEL C ON B.CURRENT_LEVEL = C._ID
)

SELECT DISTINCT P.* EXCEPT (score, knowledge_area_name),
  CASE
    WHEN knowledge_area_name IS NOT NULL THEN knowledge_area_name
    WHEN REGEXP_CONTAINS(LOWER(resource_name), r'ciencias|natur') THEN 'Ciencias de la Naturaleza'
    WHEN REGEXP_CONTAINS(LOWER(resource_name), r'ciencias|socia') THEN 'Ciencias Sociales'
    WHEN REGEXP_CONTAINS(LOWER(resource_name), r'matem') THEN 'Matemáticas'
    WHEN REGEXP_CONTAINS(LOWER(resource_name), r'lengua') THEN 'Lengua Española'
    ELSE 'Sin información'
  END AS knowledge_area_name,
  C_CHILD_ATT.CONFIG_IS_DIAGNOSTIC,
  CASE
    WHEN P.origen = 'attempts' THEN COALESCE(MAX(P.score) OVER (PARTITION BY P.user_id, P.academic_component_id), 0)
    WHEN P.origen = 'academic_component' THEN NULL
  END AS score,

  COALESCE(R.DESCRIPTION, 'No especificado') AS Tipo_recurso,
  COALESCE(C_PARENT_AC.NAME, C_PARENT_ATT.NAME, C_CHILD_AC.NAME, C_CHILD_ATT.NAME) AS Leccion_asociada,
  COALESCE(C_PARENT_AC.CREATED_AT, C_PARENT_ATT.CREATED_AT, C_CHILD_AC.CREATED_AT, C_CHILD_ATT.CREATED_AT) AS Fecha_catalogacion,
  COALESCE(C_PARENT_AC.UPDATED_AT, C_PARENT_ATT.UPDATED_AT, C_CHILD_AC.UPDATED_AT, C_CHILD_ATT.UPDATED_AT) AS Fecha_recatalogacion,
  COALESCE(C_PARENT_AC._ID, C_PARENT_ATT._ID, C_CHILD_AC._ID, C_CHILD_ATT._ID) AS ID_Leccion,
  COALESCE(PL_AC.Progreso_leccion, PL_ATT.Progreso_leccion, 0) AS Progreso_leccion,
  CASE
    WHEN Alliance = 'IQ Primaria' AND academic_resource_config_category = 'Simulacros' THEN 'Diagnósticos'
    WHEN Alliance = 'IQ Primaria' AND academic_resource_config_category = 'Componente académico' THEN 'Mi Programa'
    ELSE academic_resource_config_category
  END AS TIPO_CONTENIDO
FROM PREVIA P
  LEFT JOIN `{proyecto}.DSGE_SIS.EGE100811_academic_resource_category` R
    ON R._ID = P.academic_resource_category_id

  LEFT JOIN COMPONENTES_BASE C_CHILD_AC
    ON P.origen = 'academic_component'
    AND P.academic_component_id = C_CHILD_AC._ID

  LEFT JOIN COMPONENTES_BASE C_CHILD_ATT
    ON P.origen = 'attempts'
    AND P.academic_resource_config_id = C_CHILD_ATT.CONFIG_CONTENT
    AND R.DESCRIPTION IS NOT NULL

  LEFT JOIN COMPONENTES_BASE C_PARENT_AC
    ON C_CHILD_AC.PARENT = C_PARENT_AC._ID

  LEFT JOIN COMPONENTES_BASE C_PARENT_ATT
    ON C_CHILD_ATT.PARENT = C_PARENT_ATT._ID

  LEFT JOIN LESSON_PROGRESS_B PL_AC
    ON PL_AC.user_id = P.user_id
    AND C_PARENT_AC._ID = PL_AC.academic_componet_id

  LEFT JOIN LESSON_PROGRESS_B PL_ATT
    ON PL_ATT.user_id = P.user_id
    AND C_PARENT_ATT._ID = PL_ATT.academic_componet_id
  WHERE DATE(P.fecha) >= @desde
)
