# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
{
    "name": "eBH Aufträge",
    "summary": "Rad am Auftrag, Rechnungsempfänger je Position, Kasse",
    "version": "20.0.1.18.1",
    "category": "Sales",
    "author": "eBike-Haus.de GmbH",
    "website": "https://ebike-haus.de",
    "license": "LGPL-3",
    "depends": [
        "ebh_fahrrad",
        "sms",
        "sale_management",
        "pos_sale",
        "hr",
        "contacts",
    ],
    "data": [
        "security/ir.access.csv",
        "views/kunde_views.xml",
        "views/res_partner_views.xml",
        "views/fahrrad_marke_views.xml",
        "views/sale_order_views.xml",
        "views/werkstatt_views.xml",
        "views/product_views.xml",
        "views/account_move_views.xml",
        "report/werkstattzettel.xml",
        "views/mail_layout.xml",
        "views/belege.xml",
        "wizard/fertig_melden_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "ebh_auftrag/static/src/**/*",
        ],
        "web.report_assets_common": [
            "ebh_auftrag/static/report/belege.scss",
        ],
    },
}
