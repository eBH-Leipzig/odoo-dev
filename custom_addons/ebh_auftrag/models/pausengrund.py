# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import fields, models


class EbhPausengrund(models.Model):
    """Warum ein Werkstattauftrag pausiert (gepflegte Liste in der Datenbank).

    Später lassen sich an einzelne Gründe Automatiken hängen, z. B. bei
    „Teile warten“ die Lieferung überwachen.
    """

    _name = "ebh.pausengrund"
    _description = "Pausengrund Werkstatt"
    _order = "sequence, name"

    name = fields.Char(string="Pausengrund", required=True, translate=False)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
