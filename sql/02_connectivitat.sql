-- Q2 — Connectivitat: lectures rebudes vs esperades (1/hora)
-- Últims 30 dies acabats a l'últim instant amb dades (no des de now()).
-- Fila resum del sistema + pitjors 10 sensors. Supòsits: README §3.

WITH param AS (
  SELECT max(ts) AS fi FROM aigua.readings          -- 2026-12-16 23:00
),
finestra AS (
  SELECT s.id, s.sensor_code, s.type, s.status, p.fi,
         -- GREATEST: un sensor instal·lat a mig període no hereta forats previs
         GREATEST(s.installed_date::timestamp, p.fi - interval '30 days') AS desde
  FROM aigua.sensors s
  CROSS JOIN param p
),
per_sensor AS (
  SELECT f.sensor_code, f.type, f.status,
         -- hores DISTINCT: els duplicats de Q1 inflarien el comptatge (pct > 100%)
         count(DISTINCT r.ts)                                     AS rebudes,
         (extract(epoch FROM (f.fi - f.desde)) / 3600 + 1)::int   AS esperades
  FROM finestra f
  LEFT JOIN aigua.readings r
         ON r.sensor_id = f.id AND r.ts >= f.desde AND r.ts <= f.fi
  GROUP BY f.sensor_code, f.type, f.status, f.desde, f.fi
)
SELECT 'MITJANA SISTEMA (200 sensors)' AS ambit,
       NULL::text AS sensor_code, NULL::text AS tipus, NULL::text AS estat,
       sum(rebudes) AS rebudes, sum(esperades) AS esperades,
       round(100.0 * sum(rebudes) / sum(esperades), 2) AS pct_connexio
FROM per_sensor
UNION ALL
SELECT 'PITJORS 10', sensor_code, type, status, rebudes, esperades,
       round(100.0 * rebudes / esperades, 1)
FROM per_sensor
ORDER BY ambit, pct_connexio ASC, sensor_code
LIMIT 11;
