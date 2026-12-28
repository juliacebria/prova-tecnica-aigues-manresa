from odoo import fields, models


class AiguaKpiConnectivity(models.Model):
    """KPI 1 — Connectivitat IoT per sensor (últims 30 dies).
    Mateixa lògica validada de la consulta Q2 (hores distintes)."""
    _name = 'aigua.kpi.connectivity'
    _description = 'KPI: connectivitat IoT per sensor'
    _auto = False
    _order = 'pct_connexio ASC'

    sensor_code = fields.Char('Sensor')
    type = fields.Char('Tipus')
    zone_name = fields.Char('Zona')
    status = fields.Char('Estat')
    rebudes = fields.Integer('Rebudes')
    esperades = fields.Integer('Esperades')
    pct_connexio = fields.Float('% Connectivitat', aggregator='avg')

    def init(self):
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW aigua_kpi_connectivity AS
            WITH param AS (SELECT max(ts) AS fi FROM aigua.readings),
            finestra AS (
                SELECT s.id, s.sensor_code, s.type, s.status, z.name AS zone_name, p.fi,
                       GREATEST(s.installed_date::timestamp, p.fi - interval '30 days') AS desde
                FROM aigua.sensors s
                JOIN aigua.zones z ON z.id = s.zone_id
                CROSS JOIN param p
            ),
            per_sensor AS (
                SELECT f.sensor_code, f.type, f.zone_name, f.status,
                       count(DISTINCT r.ts)                                      AS rebudes,
                       (extract(epoch FROM (f.fi - f.desde)) / 3600 + 1)::int    AS esperades
                FROM finestra f
                LEFT JOIN aigua.readings r
                       ON r.sensor_id = f.id AND r.ts >= f.desde AND r.ts <= f.fi
                GROUP BY f.sensor_code, f.type, f.zone_name, f.status, f.desde, f.fi
            )
            SELECT row_number() OVER () AS id,
                   sensor_code, type, zone_name, status, rebudes, esperades,
                   round(100.0 * rebudes / esperades, 1) AS pct_connexio
            FROM per_sensor
        """)


class AiguaKpiNoFacturada(models.Model):
    """KPI 2 — % d'aigua no facturada per zona i mes complet (oct-nov).
    Mateixa lògica validada de la consulta Q5."""
    _name = 'aigua.kpi.no_facturada'
    _description = 'KPI: aigua no facturada per zona i mes'
    _auto = False
    _order = 'zone_name, mes'

    zone_name = fields.Char('Zona')
    mes = fields.Date('Mes')
    subministrat_m3 = fields.Float('Subministrat (m³)')
    facturat_m3 = fields.Float('Facturat (m³)')
    pct_no_facturada = fields.Float('% No facturada', aggregator='avg')

    def init(self):
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW aigua_kpi_no_facturada AS
            WITH param AS (SELECT max(ts) AS fi FROM aigua.readings),
            lectures AS (
                SELECT DISTINCT ON (r.sensor_id, r.ts) r.sensor_id, r.ts, r.value, s.zone_id
                FROM aigua.readings r
                JOIN aigua.sensors s ON s.id = r.sensor_id
                WHERE s.type = 'flow' AND r.unit = 'lps'
                  AND r.value >= 0
                  AND r.quality IN ('ok', 'suspect')
            ),
            subministrament AS (
                SELECT zone_id, date_trunc('month', ts) AS mes,
                       sum(value) * 3.6 AS m3
                FROM lectures
                GROUP BY zone_id, date_trunc('month', ts)
            ),
            facturat AS (
                SELECT s.zone_id, i.period AS mes, sum(i.consumption_m3) AS m3
                FROM aigua.invoices i
                JOIN aigua.subscribers s ON s.id = i.subscriber_id
                GROUP BY s.zone_id, i.period
            )
            SELECT row_number() OVER () AS id,
                   z.name AS zone_name,
                   m.mes::date AS mes,
                   round(COALESCE(sub.m3, 0))::int AS subministrat_m3,
                   round(COALESCE(fac.m3, 0))::int AS facturat_m3,
                   round(100.0 * (COALESCE(sub.m3, 0) - COALESCE(fac.m3, 0))
                         / NULLIF(sub.m3, 0), 1) AS pct_no_facturada
            FROM aigua.zones z
            CROSS JOIN (SELECT date '2026-10-01' AS mes
                        UNION ALL SELECT date '2026-11-01') m   -- mesos complets
            LEFT JOIN subministrament sub ON sub.zone_id = z.id AND sub.mes = m.mes
            LEFT JOIN facturat fac ON fac.zone_id = z.id AND fac.mes = m.mes
        """)


class AiguaKpiMargin(models.Model):
    """KPI 3 — Marge mensual (ingressos − despeses) i tendència.
    Mateixa lògica validada de la consulta Q6."""
    _name = 'aigua.kpi.margin'
    _description = 'KPI: marge mensual'
    _auto = False
    _order = 'mes'

    mes = fields.Date('Mes')
    ingressos = fields.Float('Ingressos (€)')
    despeses = fields.Float('Despeses (€)')
    marge = fields.Float('Marge (€)')
    variacio_vs_previ = fields.Float('Variació vs mes anterior (€)')

    def init(self):
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW aigua_kpi_margin AS
            WITH ingressos AS (
                SELECT date_trunc('month', i.period) AS mes, sum(i.amount_eur) AS import
                FROM aigua.invoices i
                WHERE i.period >= '2026-10-01'
                GROUP BY 1
            ),
            despeses AS (
                SELECT date_trunc('month', p.purchase_date) AS mes, sum(p.amount_eur) AS import
                FROM aigua.purchases p
                WHERE p.purchase_date >= '2026-10-01'
                GROUP BY 1
                UNION ALL
                SELECT date_trunc('month', t.opened_date), sum(t.cost_eur)
                FROM aigua.maintenance_tickets t
                WHERE t.opened_date >= '2026-10-01'
                GROUP BY 1
            ),
            marge AS (
                SELECT i.mes, i.import AS ingressos, COALESCE(sum(d.import), 0) AS despeses
                FROM ingressos i
                LEFT JOIN despeses d ON d.mes = i.mes
                GROUP BY i.mes, i.import
            )
            SELECT mes::date AS mes,
                   round(ingressos)::int  AS ingressos,
                   round(despeses)::int   AS despeses,
                   round(ingressos - despeses)::int AS marge,
                   round((ingressos - despeses)
                     - lag(ingressos - despeses) OVER (ORDER BY mes))::int AS variacio_vs_previ
            FROM marge
        """)
