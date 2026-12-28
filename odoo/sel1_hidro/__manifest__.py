{
    'name': 'Detecció de fuites',
    'version': '20.0.1.2.0',
    'category': 'Custom',
    'summary': 'Dades legacy del schema aigua exposades com a models Odoo',
    'author': 'Júlia Cebrià',
    'description': """
Mòdul sel1_hidro:
- Domini 1 (telemetria): aigua.sensor — vista SQL sobre aigua.sensors + zones
- Domini 2 (facturació): aigua.invoice — vista SQL sobre aigua.invoices + subscribers
- Funcionalitat a): detecció de fuites — cron diari que genera alertes
  (aigua.leak.alert) quan el ràtio cabal nit/dia d'un cabalímetre > 0.6
- Dashboard: 4 KPIs (connectivitat, no facturada, marge, alertes) amb vistes natives
- Seguretat: lectura per usuaris; gestió per administradors;
  regla de registre: cadascú veu les seves alertes o les sense assignar
""",
    'depends': ['base'],
    'data': [
        'security/ir.access.csv',
        'security/aigua_rules.xml',
        'views/aigua_views.xml',
        'views/aigua_leak_views.xml',
        'views/aigua_dashboard_views.xml',
        'data/aigua_cron.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
}
