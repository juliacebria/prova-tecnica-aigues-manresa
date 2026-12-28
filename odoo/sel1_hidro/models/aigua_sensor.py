from odoo import fields, models


class AiguaSensor(models.Model):
    """Domini 1 — Telemetria.

    Model de només lectura sobre vista SQL: exposa els sensors del
    sistema legacy (schema aigua) com si fossin registres d'Odoo.
    """
    _name = 'aigua.sensor'
    _description = 'Sensor de xarxa (legacy aigua)'
    _auto = False  # no creïs cap taula: ja existeix la vista SQL
    _order = 'sensor_code'

    sensor_code = fields.Char('Codi')
    type = fields.Char('Tipus')
    zone_name = fields.Char('Zona')
    installed_date = fields.Date('Instal·lat el')
    status = fields.Char('Estat')

    def init(self):
        """Odoo ho crida en instal·lar/actualitzar el mòdul."""
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW aigua_sensor AS (
                SELECT s.id,
                       s.sensor_code,
                       s.type,
                       z.name AS zone_name,
                       s.installed_date,
                       s.status
                FROM aigua.sensors s
                LEFT JOIN aigua.zones z ON z.id = s.zone_id
            )
        """)
