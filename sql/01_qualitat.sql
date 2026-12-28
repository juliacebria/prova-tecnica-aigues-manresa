-- Q1 — Qualitat de dades (aigua.readings)
-- Quantifica duplicats exactes, negatius i lectures 'bad'/sense quality;
-- llista el top 5 de sensors. Supòsits i decisions: README §3.

WITH inc AS (
  SELECT sensor_id,
         count(*) FILTER (WHERE value < 0)          AS negatius,
         count(*) FILTER (WHERE quality = 'bad')    AS bad,
         count(*) FILTER (WHERE quality IS NULL)    AS sense_q
  FROM aigua.readings
  GROUP BY sensor_id
),
dup AS (  -- files sobrants per sensor: mateixa empremta (sensor, ts, valor...)
  SELECT sensor_id, sum(n - 1) AS dups        -- n-1: la 1a còpia és la lectura legítima
  FROM (SELECT sensor_id, count(*) AS n
        FROM aigua.readings
        GROUP BY sensor_id, ts, value, unit, quality
        HAVING count(*) > 1) x
  GROUP BY sensor_id
),
detall AS (  -- top 5 sensors per incidències totals
  SELECT s.sensor_code, s.type,
         COALESCE(d.dups, 0) AS duplicats,
         i.negatius, i.bad, i.sense_q,
         COALESCE(d.dups, 0) + i.negatius + i.bad + i.sense_q AS total
  FROM inc i
  JOIN aigua.sensors s ON s.id = i.sensor_id
  LEFT JOIN dup d ON d.sensor_id = i.sensor_id   -- LEFT: un sensor sense duplicats no desapareix
  ORDER BY total DESC, sensor_code
  LIMIT 5
)
SELECT 'TOTAL SISTEMA' AS ambit,
       NULL::text AS sensor_code, NULL::text AS tipus,
       (SELECT sum(dups) FROM dup)                      AS duplicats,
       (SELECT sum(negatius) FROM inc)                  AS negatius,
       (SELECT sum(bad) FROM inc)                       AS bad,
       (SELECT sum(sense_q) FROM inc)                   AS sense_qualitat,
       (SELECT COALESCE(sum(dups), 0) FROM dup)
         + (SELECT sum(negatius + bad + sense_q) FROM inc) AS total_incidencies
FROM (SELECT 1) dummy
UNION ALL
SELECT 'TOP 5 PITJORS', sensor_code, type, duplicats, negatius, bad, sense_q, total
FROM detall
ORDER BY total_incidencies DESC;
