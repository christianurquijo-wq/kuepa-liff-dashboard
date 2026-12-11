# Consultas de BigQuery de IQ (copia de referencia, dic-2026)

Todas corren en el proyecto `potent-poetry-284019` con un usuario que tenga lectura sobre los datasets listados.
Son **copias textuales** de las consultas que se usan hoy para alimentar el dashboard; si cambias una en la consola de
BigQuery, actualiza también el archivo aquí.

| # | Archivo | Qué produce | A dónde va | Datos personales |
|---|---|---|---|---|
| 1 | `01_active_usage_hours.sql` | Un registro por evento de uso (LMS + app) con Alianza y Grado normalizados | Exporte xlsx a `data/iq/usage_hours/crudo/` → `python scripts/build_usage_hours.py` → Análisis dinámico, Detalle de consumo, Cobertura | IDs de usuario y centro (el crudo no se sube) |
| 2 | `02_tipos_recurso_iqp.sql` | Intentos y componentes de IQ Primaria con tipo de recurso y lección asociada | Exporte `Tipos de recurso IQP-*.xlsx` a `data/iq/tipos_recursos/` → `python scripts/build_tipos_recurso.py` → Tipos de recurso | **Sí: NOMBRE, CORREO** (el xlsx no se sube) |
| 3 | `03_tipos_recurso_iqs.sql` | Lo mismo para IQ Secundaria | Exporte `Tipos de recurso IQS-*.xlsx` (mismo flujo) | **Sí: NOMBRE, CORREO** |
| 4 | `04_logs_iq_usuarios.sql` | Una fila por usuario de IQP, IQS e IQ512 con tiempo total, registros y recencia | Pestaña **IQ_usuarios** del Sheet de IQ (se reemplaza todo) → página IQ | ID de usuario e ID SIS |
| 5 | `05_lecciones_iq.sql` | Una fila por usuario × área × componente (lecciones), horas ajustadas a máx. 4 h | Pestaña **IQ_lecciones** del Sheet de IQ (se reemplaza todo) → página IQ | ID SIS; usa el correo solo para marcar `Es_interno` |

## Versión en vivo (`queries/iq/vivo/`)
La app consulta BigQuery con estas variantes (ver `utils/iq_vivo.py`): `{proyecto}` y `@desde` los pone el código.
- `usuarios.sql`, `lecciones.sql`: iguales a 04 y 05.
- `usage_base.sql`: la lógica de 01 + `build_usage_hours.py`, agregada por usuario × mes (no trae cada evento).
- `tipos_recurso_iqp.sql`, `tipos_recurso_iqs.sql`: 02 y 03 con dos correcciones (observaciones 1 y 3 de abajo) y
  sin columnas personales en la salida.

## Fechas de corte dentro de las consultas
- `01`: `created_at >= '2026-09-01'`. **Para `build_usage_hours.py` el año debe venir completo** (desde el 1 de
  enero): cambia el filtro a `'2026-01-01'` o exporta en partes que juntas cubran el año.
- `02`: `P.fecha >= '2026-09-01'` · `03`: `P.fecha >= '2026-11-17'` (exportes incrementales: cada exporte nuevo
  empieza donde terminó el anterior).
- `04` y `05`: sin filtro de fecha (histórico completo). `DAYS_SINCE_ACCESS` usa `CURRENT_DATE()` en UTC.

## Datasets que usan
`DVIQ_SIS` (VIQ10_active_usage_hours) · `DVQP_SIS`, `DVQS_SIS`, `DVQD_SIS` (vistas de recursos, intentos, progreso,
sedes) · `DSQP_SIS`, `DSQS_SIS`, `DSQD_SIS` (usuarios, logs, programas, pensum, componentes) · `DSGE_SIS` (categorías
de recurso y de componente).

Alianzas (`alliance_id`): `6303ed6b3138387a1669d8da` = IQ Secundaria · `5fc1417018d8cca721c0b9fc` = IQ Primaria ·
`5fc1417018d8cca721c0ba02` = 512.

## Observaciones al revisarlas (dic-2026; la 1 y la 3 están corregidas en `vivo/`, no en las copias originales)
1. **03 (IQS):** el bloque `RCP` marca los componentes académicos como `'IQ Primaria'`. Es el origen de que IQS-12
   traiga vistas de Secundaria como «IQ Primaria»; hoy `build_tipos_recurso.py` lo compensa tomando el programa del
   nombre del archivo.
2. **02 y 03:** en el `CASE` de `knowledge_area_name`, `r'ciencias|natur'` va antes que `r'ciencias|socia'`, así que un
   recurso «Ciencias Sociales» sin área cae en «Ciencias de la Naturaleza».
3. **02 y 03:** `ROLES` es `DISTINCT user, roles_string, level_string`; si un usuario tiene más de una combinación,
   el `LEFT JOIN` duplica sus filas (y sus horas). El `SELECT DISTINCT` final no las elimina porque difieren en el rol.
4. **01 vs 02/03:** el grado se normaliza distinto (lista exacta en 01, expresión regular en 02/03); valores como
   «1ro» quedan NULL en 01.
5. La alianza 512 se llama `'512'` en 01–03 e `IQ512` en 04–05.
