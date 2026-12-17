# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
from odoo import api, fields, models
from odoo.fields import Domain


def rollen_lesen(text):
    """„12:Kunde|34:Leasing“ → {12: "Kunde", 34: "Leasing"} (Reihenfolge bleibt)."""
    rollen = {}
    for teil in (text or "").split("|"):
        pid, _sep, rolle = teil.partition(":")
        if pid.strip().isdigit():
            rollen[int(pid)] = rolle.strip()
    return rollen


class ResPartner(models.Model):
    _inherit = "res.partner"

    ebh_rechnung_an_id = fields.Many2one(
        "res.partner",
        string="Rechnungen gehen an",
        help="Wenn die Rechnungen an eine andere Firma gehen als an diesen "
        "Partner (z. B. eurorad → AGL Active Service GmbH).",
    )
    ebh_abrechnung = fields.Text(
        string="So rechnen wir ab",
        help="Kurz: Portal, Mail, Token, Besonderheiten. Details stehen im "
        "Partner-Handbuch.",
    )

    @api.depends_context("ebh_rollen")
    def _compute_display_name(self):
        super()._compute_display_name()
        rollen = rollen_lesen(self.env.context.get("ebh_rollen"))
        if not rollen:
            return
        for partner in self:
            rolle = rollen.get(partner.id)
            if rolle:
                partner.display_name = f"{partner.display_name} · {rolle}"

    @api.model
    def name_search(self, name="", domain=None, operator="ilike", limit=100):
        """Vorgeschlagene Rechnungsempfänger (Kontext ``ebh_rollen``) zuerst.

        ``ebh_rollen`` ist ein Text „ID:Rolle|ID:Rolle“ (Kontextwerte müssen
        für Odoo hashbar sein, deshalb kein Dict).
        """
        rollen = rollen_lesen(self.env.context.get("ebh_rollen"))
        if not rollen:
            return super().name_search(name, domain, operator, limit)
        vorschlag_ids = list(rollen)
        such = Domain("display_name", operator, name) if name else Domain.TRUE
        such &= Domain(domain or Domain.TRUE)
        oben = self.search(such & Domain("id", "in", vorschlag_ids))
        oben = oben.sorted(key=lambda p: vorschlag_ids.index(p.id))
        rest = super().name_search(
            name,
            list(Domain(domain or Domain.TRUE) & Domain("id", "not in", oben.ids)),
            operator,
            max(limit - len(oben), 0) if limit else limit,
        )
        return [(p.id, p.display_name) for p in oben.sudo()] + rest
