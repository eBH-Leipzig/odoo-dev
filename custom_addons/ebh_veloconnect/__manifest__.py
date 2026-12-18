# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
{
    "name": "eBH Veloconnect",
    "summary": "Artikel per Veloconnect vom Großhändler holen (Auftrag und Bestellung)",
    "version": "20.0.1.2.0",
    "category": "Purchase",
    "author": "eBike-Haus.de GmbH",
    "website": "https://ebike-haus.de",
    "license": "LGPL-3",
    "depends": ["sale_stock", "purchase_stock", "ebh_fahrrad"],
    "data": [
        "security/ir.access.csv",
        "views/res_partner_views.xml",
        "wizard/vc_artikel_views.xml",
        "views/order_views.xml",
    ],
    "installable": True,
    "application": False,
}
