# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
"""Kontaktart für bestehende Kontakte setzen (neu in 20.0.1.17.0)."""

from odoo import SUPERUSER_ID, api

PARTNER_SCHLAGWOERTER = ("Hersteller", "Versicherer", "Leasinggesellschaft")


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    Partner = env["res.partner"].with_context(active_test=False)
    partner = Partner.search(
        [
            "|",
            ("category_id.name", "in", PARTNER_SCHLAGWOERTER),
            ("supplier_rank", ">", 0),
        ]
    )
    partner.write({"ebh_kontaktart": "partner"})
    env.companies.partner_id.write({"ebh_kontaktart": "sonstige"})
