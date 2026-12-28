-- Q4 — Anomalia de consum: darrer període > 2× mitjana dels 2 anteriors
-- Hi ha 3 períodes (Sep/Oct/Nov 2026): el darrer és el 2026-11-01
-- (desembre encara no està facturat: les dades acaben el 2026-12-16).
-- La mitjana dels 2 anteriors es fa amb window function (sense col·lapsar files).
-- Supòsits: README §3.

WITH consums AS (
  SELECT subscriber_id, period, consumption_m3,
         avg(consumption_m3) OVER (
           PARTITION BY subscriber_id
           ORDER BY period
           ROWS BETWEEN 2 PRECEDING AND 1 PRECEDING
         ) AS mitjana_2_ant
  FROM aigua.invoices
),
anomalies AS (
  SELECT c.subscriber_id, c.consumption_m3, c.mitjana_2_ant,
         c.consumption_m3 / c.mitjana_2_ant AS ratio
  FROM consums c
  WHERE c.period = (SELECT max(period) FROM aigua.invoices)  -- darrer període: 2026-11-01
    AND c.mitjana_2_ant > 0
    AND c.consumption_m3 > 2 * c.mitjana_2_ant
)
SELECT s.subscriber_code, s.type AS tipus, z.name AS zona,
       round(a.mitjana_2_ant, 2) AS consum_habitual_m3,
       round(a.consumption_m3, 2) AS consum_darrer_m3,
       round(a.ratio, 2) AS ratio
FROM anomalies a
JOIN aigua.subscribers s ON s.id = a.subscriber_id
LEFT JOIN aigua.zones z ON z.id = s.zone_id
ORDER BY a.ratio DESC
LIMIT 10;
