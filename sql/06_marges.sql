-- Q6 — Costos i marges: ingressos vs despeses per mes i categoria
-- Marge = ingressos (invoices) − despeses (purchases + maintenance_tickets).
-- Tendència: variació del marge vs mes anterior (window function LAG).
-- Mesos complets: oct-nov (setembre tindria despeses parcials). Supòsits: README §3.

WITH ingressos AS (
  SELECT date_trunc('month', i.period) AS mes, sum(i.amount_eur) AS import
  FROM aigua.invoices i
  WHERE i.period >= '2026-10-01'
  GROUP BY 1
),
despeses AS (
  -- compres: amb la seva categoria pròpia
  SELECT date_trunc('month', p.purchase_date) AS mes,
         p.category AS categoria, sum(p.amount_eur) AS import
  FROM aigua.purchases p
  WHERE p.purchase_date >= '2026-10-01'
  GROUP BY 1, 2
  UNION ALL
  -- manteniment: sense categoria pròpia → es classifica pel tipus d'actiu
  SELECT date_trunc('month', t.opened_date),
         'manteniment_' || a.type, sum(t.cost_eur)
  FROM aigua.maintenance_tickets t
  JOIN aigua.assets a ON a.id = t.asset_id
  WHERE t.opened_date >= '2026-10-01'
  GROUP BY 1, 2
),
marge AS (
  SELECT i.mes, i.import AS ingressos, COALESCE(sum(d.import), 0) AS despeses
  FROM ingressos i
  LEFT JOIN despeses d ON d.mes = i.mes
  GROUP BY i.mes, i.import
),
tendencia AS (
  SELECT mes, ingressos, despeses, ingressos - despeses AS marge,
         (ingressos - despeses)
           - lag(ingressos - despeses) OVER (ORDER BY mes) AS variacio_vs_previ
  FROM marge
),
categories AS (  -- les 3 categories que més menjen marge
  SELECT categoria, sum(import) AS total_despesa
  FROM despeses
  GROUP BY categoria
  ORDER BY total_despesa DESC
  LIMIT 3
)
SELECT 'MARGE MENSUAL' AS ambit, mes::date AS mes, NULL::text AS categoria,
       round(ingressos)  AS ingressos_eur,
       round(despeses)   AS despeses_eur,
       round(marge)      AS marge_eur,
       round(variacio_vs_previ) AS variacio_vs_previ
FROM tendencia
UNION ALL
SELECT 'TOP 3 EROSIONEN', NULL::date, categoria,
       NULL::numeric, round(total_despesa), NULL::numeric, NULL::numeric
FROM categories
ORDER BY ambit, mes;
