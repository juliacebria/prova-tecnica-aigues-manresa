import logging

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

RATIO_LLISTA = 0.6        # llindar de l'enunciat (nit/dia > 0.6)
DIES_FINESTRA = 30
HORES_NIT = (2, 3, 4)
HORES_DIA = (10, 11, 12)


class AiguaLeakAlert(models.Model):
    """Alerta de fuita: la taula que omple el cron quan un cabalímetre
    té ràtio nit/dia sospitós. Es genera un cop per sensor (sense
    duplicar alertes obertes) i es segueix amb estat."""

    _name = 'aigua.leak.alert'
    _description = 'Alerta de fuita (ràtio cabal nit/dia per sensor)'
    _order = 'ratio DESC, detection_date DESC'

    sensor_id = fields.Many2one('aigua.sensor', string='Sensor', readonly=True)
    sensor_code = fields.Char(related='sensor_id.sensor_code')
    zone_name = fields.Char(related='sensor_id.zone_name')
    responsible_id = fields.Many2one(
        'res.users', string='Responsable',
        default=lambda self: self.env.user,
        help='Tècnic que porta el seguiment de l\'alerta')
    night_avg = fields.Float('Cabal nocturn mitjà (l/s)', readonly=True)
    day_avg = fields.Float('Cabal diürn mitjà (l/s)', readonly=True)
    ratio = fields.Float('Ràtio nit/dia', readonly=True)
    detection_date = fields.Date('Detectada el', default=fields.Date.context_today, readonly=True)
    state = fields.Selection(
        [('new', 'Nova'), ('in_progress', 'En tractament'), ('resolved', 'Resolta')],
        default='new', required=True)
    notes = fields.Text('Notes de seguiment')

    @api.model
    def cron_detectar_fuites(self):
        """Cron: ràtio nit/dia per cabalímetre (últims 30 dies, dades netes).
        La lògica SQL és la mateixa de la Q3 a nivell sensor."""
        self.env.cr.execute(
            """
            WITH param AS (SELECT max(ts) AS fi FROM aigua.readings),
            flux AS (
                SELECT r.ts, r.value, r.sensor_id
                FROM aigua.readings r
                JOIN aigua.sensors s ON s.id = r.sensor_id
                CROSS JOIN param p
                WHERE s.type = 'flow' AND r.unit = 'lps'
                  AND r.value >= 0
                  AND r.quality IN ('ok', 'suspect')
                  AND r.ts >= p.fi - interval '%s days'
            ),
            ratios AS (
                SELECT sensor_id,
                       avg(value) FILTER (WHERE extract(hour FROM ts) IN %s) AS nit,
                       avg(value) FILTER (WHERE extract(hour FROM ts) IN %s) AS dia
                FROM flux
                GROUP BY sensor_id
            )
            SELECT sensor_id, nit, dia FROM ratios
            WHERE dia > 0 AND nit / dia > %s
            """,
            (DIES_FINESTRA, HORES_NIT, HORES_DIA, RATIO_LLISTA),
        )
        noves = 0
        for sensor_id, nit, dia in self.env.cr.fetchall():
            ja_oberta = self.search_count(
                [('sensor_id', '=', sensor_id), ('state', '!=', 'resolved')])
            if not ja_oberta:
                self.create({
                    'sensor_id': sensor_id,
                    'night_avg': nit,
                    'day_avg': dia,
                    'ratio': round(nit / dia, 2),
                })
                noves += 1
        _logger.info('aigua: cron de fuites — %s alertes noves generades', noves)
        return True

    def action_detect_now(self):
        """Botó manual per executar la detecció sense esperar el cron.
        Retorna una acció de finestra per recarregar la llista amb dades fresques."""
        self.cron_detectar_fuites()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Alertes de fuita',
            'res_model': 'aigua.leak.alert',
            'view_mode': 'list,form',
            'target': 'current',
        }

    def action_in_progress(self):
        self.write({'state': 'in_progress'})

    def action_resolve(self):
        self.write({'state': 'resolved'})
