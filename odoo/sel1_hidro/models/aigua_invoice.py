from odoo import fields, models


class AiguaInvoice(models.Model):
    """Domini 2 — Facturació.

    Vista SQL sobre les factures del sistema legacy, enriquida amb
    el codi d'abonat i la zona (JOIN).
    """
    _name = 'aigua.invoice'
    _description = 'Factura legacy (aigua)'
    _auto = False
    _order = 'period desc'

    subscriber_code = fields.Char('Abonat')
    zone_name = fields.Char('Zona')
    period = fields.Date('Període')
    consumption_m3 = fields.Float('Consum (m³)')
    amount_eur = fields.Float('Import (€)')
    status = fields.Char('Estat')
    days_late = fields.Integer('Dies de retard')

    def init(self):
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW aigua_invoice AS (
                SELECT i.id,
                       s.subscriber_code,
                       z.name AS zone_name,
                       i.period,
                       i.consumption_m3,
                       i.amount_eur,
                       i.status,
                       i.days_late
                FROM aigua.invoices i
                JOIN aigua.subscribers s ON s.id = i.subscriber_id
                LEFT JOIN aigua.zones z ON z.id = s.zone_id
            )
        """)
