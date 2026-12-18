# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
{
    "name": "eBH Fahrräder",
    "summary": "Rad-Akte je Kunde, Marken und Modelle für das eBike-Haus Leipzig",
    "version": "20.0.1.10.0",
    "category": "Sales",
    "author": "eBike-Haus.de GmbH",
    "website": "https://ebike-haus.de",
    "license": "LGPL-3",
    "depends": [
        "mail",
        "contacts",
        "sale_stock",
        "purchase_stock",
    ],
    "data": [
        "security/ir.access.csv",
        "views/fahrrad_marke_views.xml",
        "views/fahrrad_modell_views.xml",
        "views/fahrrad_views.xml",
        "views/res_partner_views.xml",
        "views/product_category_views.xml",
        "views/menus.xml",
        "views/raeder_bestand_views.xml",
        "views/stock_picking_views.xml",
        "views/einkauf_views.xml",
    ],
    "application": True,
}
