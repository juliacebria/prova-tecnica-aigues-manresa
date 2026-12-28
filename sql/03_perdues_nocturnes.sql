-- Q3 — Pèrdues nocturnes: ràtio cabal nit/dia per zona
-- Nit = 02:00–04:59, dia = 10:00–12:59, últims 30 dies acabats a l'última
-- lectura. Cabal = sensors type='flow' (unitat lps). Llindar fuita: ràtio > 0.6.
-- Supòsits i el perquè de vigilar a nivell sensor: README §3 i §4.
-- No es filtra quality: el ràtio nit/dia és relatiu, el biaix es cancel·la
-- entre franges (a diferència de Q5, que compta volum absolut).

WITH param AS (
  SELECT max(ts) AS fi FROM aigua.readings          -- 2026-12-16 23:00
),
flux AS (
  SELECT r.ts, r.value, s.zone_id
  FROM aigua.readings r
  JOIN aigua.sensors s ON s.id = r.sensor_id
  CROSS JOIN param p
  WHERE s.type = 'flow' AND r.unit = 'lps'          -- només cabalímetres: parlen de volum
    AND r.ts >= p.fi - interval '30 days'
),
franges AS (
  SELECT zone_id,
         avg(value) FILTER (WHERE extract(hour FROM ts) IN (2, 3, 4))     AS nit_mitjana,
         avg(value) FILTER (WHERE extract(hour FROM ts) IN (10, 11, 12))  AS dia_mitjana
  FROM flux
  GROUP BY zone_id
)
SELECT z.name AS zona,
       round(f.nit_mitjana, 2) AS cabal_nit_lps,
       round(f.dia_mitjana, 2) AS cabal_dia_lps,
       round(f.nit_mitjana / f.dia_mitjana, 2) AS ratio_nit_dia,
       CASE WHEN f.nit_mitjana / f.dia_mitjana > 0.6
            THEN 'SOSPITOSA DE FUITA' ELSE 'ok' END AS verdict
FROM franges f
JOIN aigua.zones z ON z.id = f.zone_id
ORDER BY ratio_nit_dia DESC;
