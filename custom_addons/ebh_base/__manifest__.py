# Copyright 2026 eBike-Haus.de GmbH
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
{
    "name": "eBH Basis-Einrichtung",
    "summary": "Basis-Apps und Einrichtungs-Prüfung für das eBike-Haus Leipzig",
    "version": "20.0.1.1.0",
    "category": "Hidden/Tools",
    "author": "eBike-Haus.de GmbH",
    "website": "https://ebike-haus.de",
    "license": "LGPL-3",
    "depends": [
        # Kunden & Kontakte
        "contacts",
        # Verkauf (Angebote, Aufträge)
        "sale_management",
        # Einkauf (Bestellungen bei Lieferanten)
        "purchase",
        # Lager / Warenwirtschaft
        "stock",
        "sale_stock",
        "purchase_stock",
        # Kasse
        "point_of_sale",
        # Rechnungsstellung
        "account",
        # Deutsche Lokalisierung (Kontenrahmen SKR03/SKR04, Steuern)
        "l10n_de",
    ],
    "assets": {
        "web._assets_primary_variables": [
            (
                "before",
                "web/static/src/scss/primary_variables.scss",
                "ebh_base/static/theme/primary_variables.scss",
            ),
        ],
        "web.assets_backend": ["ebh_base/static/src/ebh_theme.scss"],
    },
}
