-- Q5 — Aigua no facturada: subministrament (flow lps→m3) vs facturat
-- % per zona i mes COMPLET (oct-nov; desembre es descarta: dades fins al 16).
-- Supòsits i limitacions: README §3 (integració lps→m3, dedup, zones tancades).

WITH param AS (
  SELECT max(ts) AS fi FROM aigua.readings
),
lectures AS (  -- 1 lectura per sensor i hora + filtres físics (sense negatius ni 'bad'/NULL)
  SELECT DISTINCT ON (r.sensor_id, r.ts) r.sensor_id, r.ts, r.value, s.zone_id
  FROM aigua.readings r
  JOIN aigua.sensors s ON s.id = r.sensor_id
  WHERE s.type = 'flow' AND r.unit = 'lps'
    AND r.value >= 0
    AND r.quality IN ('ok', 'suspect')
),
subministrament AS (
  SELECT zone_id, date_trunc('month', ts) AS mes,
         sum(value) * 3.6 AS m3          -- X l/s durant 1 h = X × 3,6 m³
  FROM lectures
  GROUP BY zone_id, date_trunc('month', ts)
),
facturat AS (
  SELECT s.zone_id, i.period AS mes, sum(i.consumption_m3) AS m3
  FROM aigua.invoices i
  JOIN aigua.subscribers s ON s.id = i.subscriber_id
  GROUP BY s.zone_id, i.period
),
mesos AS (  -- només mesos COMPLETS: setembre comença el dia 18 i desembre acaba el 16
  SELECT DISTINCT date_trunc('month', ts) AS mes
  FROM aigua.readings
  WHERE date_trunc('month', ts) >= '2026-10-01'
    AND date_trunc('month', ts) < '2026-12-01'
)
SELECT z.name AS zona, m.mes::date AS mes,
       round(COALESCE(sub.m3, 0))::int AS subministrat_m3,
       round(COALESCE(fac.m3, 0))::int  AS facturat_m3,
       round(100.0 * (COALESCE(sub.m3, 0) - COALESCE(fac.m3, 0)) / NULLIF(sub.m3, 0), 1) AS pct_no_facturada
FROM aigua.zones z
CROSS JOIN mesos m
LEFT JOIN subministrament sub ON sub.zone_id = z.id AND sub.mes = m.mes
LEFT JOIN facturat fac ON fac.zone_id = z.id AND fac.mes = m.mes
ORDER BY z.name, m.mes;
