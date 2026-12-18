# Einrichtung einer Odoo-20-Datenbank für das eBike-Haus Leipzig.
#
# Bildet docs/EINRICHTUNG.md nach, damit PROD (oder eine neue DEV) nicht von Hand
# eingerichtet werden muss. Läuft in der Odoo-Shell, Aufruf über ops/einrichten.sh.
# Darf beliebig oft laufen: Vorhandenes wird gefunden und angeglichen, nichts doppelt
# angelegt, nichts gelöscht (Ausnahme: von Odoo selbst angelegte Feiertage, die sich mit
# unseren überschneiden, werden umbenannt bzw. verschoben).
#
# Phasen (Umgebungsvariable EBH_PHASE):
#   vor   – Sprache, Firma (Land/Bundesland), damit Odoo beim Installieren DE erkennt
#   nach  – alles andere, nachdem die Apps installiert sind
#
# Keine Geheimnisse im Repo: IBAN kommt aus EBH_IBAN (optional), Passwörter und
# API-Schlüssel setzen die Leute selbst.
# ruff: noqa
# flake8: noqa
import json
import os
from datetime import date, datetime, time

from odoo import Command

REPO = os.environ.get("EBH_REPO", "/mnt/repo")
PHASE = os.environ.get("EBH_PHASE", "nach")
meldungen = []


def melde(text):
    meldungen.append(text)
    print("  " + text)


def lade_json(name):
    with open(os.path.join(REPO, "docs", "einrichtung", name), encoding="utf-8") as f:
        return json.load(f)


def suche_oder_lege_an(model, domain, werte, name=None):
    """Datensatz per domain finden, sonst anlegen; vorhandenen auf werte angleichen."""
    rec = env[model].with_context(active_test=False).search(domain, limit=1)
    if rec:
        aendern = {}
        for k, v in werte.items():
            feld = rec._fields[k]
            alt = rec[k]
            if feld.type == "many2one":
                alt = alt.id
            if feld.type in ("one2many", "many2many"):
                aendern[k] = v
            elif alt != v:
                aendern[k] = v
        if aendern:
            rec.write(aendern)
    else:
        rec = env[model].create(werte)
        melde(f"angelegt: {model} {name or rec.display_name}")
    return rec


firma = env.company


# ---------------------------------------------------------------- Phase vor
def phase_vor():
    print("== Sprache Deutsch")
    env["res.lang"]._activate_lang("de_DE")
    print("== Firma")
    de = env.ref("base.de")
    sachsen = env["res.country.state"].search([("country_id", "=", de.id), ("code", "in", ["SN", "DE-SN"])], limit=1)
    firma.write({
        "name": "eBike-Haus.de GmbH",
        "street": "Johannisplatz 21",
        "zip": "04103",
        "city": "Leipzig",
        "country_id": de.id,
        "state_id": sachsen.id,
        "phone": "+49 341 97854310",
        "email": "leipzig@ebike-haus.de",
        "website": "https://ebike-haus.de",
        "vat": "DE340468638",
    })
    admin = env.ref("base.user_admin")
    admin.write({"lang": "de_DE", "tz": "Europe/Berlin"})


# ---------------------------------------------------------------- Phase nach
def firma_und_buchhaltung():
    print("== Firma, Kontenrahmen, Steuern")
    werte = {
        # Spalte 2 der Beleg-Fußzeile (Layout „eBike-Haus“); nur USt-IdNr., keine St.-Nr.
        "report_footer": "<p>Geschäftsführung<br/>S. Selle &amp; W. Schlicht<br/>"
        "Amtsgericht Leipzig HRB 38554<br/>USt-IdNr. DE340468638</p>",
        "phone": "0341 97854310",
        "invoice_terms": "<p>Das Rechnungsdatum entspricht dem Leistungsdatum.</p>",
    }
    if "l10n_de_stnr" in firma._fields:
        werte["l10n_de_stnr"] = "231/108/18165"
    if "terms_type" in firma._fields:
        werte["terms_type"] = "plain"
    firma.write(werte)
    env["ir.config_parameter"].sudo().set_str("account.use_invoice_terms", "True")

    if firma.chart_template != "de_skr04":
        if env["account.move.line"].search_count([("company_id", "=", firma.id)]):
            melde("ACHTUNG: Kontenrahmen ist nicht SKR04 und es gibt schon Buchungen – von Hand klären!")
        else:
            env["account.chart.template"].try_loading("de_skr04", firma, install_demo=False)
            melde("Kontenrahmen auf SKR04 umgestellt")

    # Einkauf netto, Verkauf brutto
    if "account_price_include" in firma._fields:
        firma.account_price_include = "tax_included"
    einkauf = env["account.tax"].search([("company_id", "=", firma.id), ("type_tax_use", "=", "purchase")])
    einkauf.filtered(lambda t: t.price_include_override != "tax_excluded").write(
        {"price_include_override": "tax_excluded"}
    )
    eu = env["account.fiscal.position"].search(
        [("company_id", "=", firma.id), ("name", "ilike", "EU"), ("name", "ilike", "USt-ID")], limit=1
    )
    if eu and not eu.vat_required:
        eu.vat_required = True
    if eu and "note" in eu._fields and not eu.note:
        eu.note = "Steuerfreie innergemeinschaftliche Lieferung (§ 4 Nr. 1b i. V. m. § 6a UStG)."
    if not eu:
        melde("Steuerzuordnung „Geschäftspartner EU (mit USt-ID)“ nicht gefunden – von Hand prüfen")


def konto(code, name, typ=None):
    acc = env["account.account"].search([("code", "=", code), ("company_ids", "in", firma.id)], limit=1)
    if not acc:
        # chart_template_load: sonst legt Odoo zu jedem Geldkonto selbst ein Bank-Journal an
        acc = env["account.account"].with_context(chart_template_load=True).create({
            "code": code, "name": name, "account_type": typ or "asset_current",
            "company_ids": [Command.link(firma.id)],
        })
        melde(f"Konto {code} {name} angelegt")
    elif acc.name != name:
        acc.name = name
    return acc


def journal(code, name, typ, kontocode, kontoname):
    j = env["account.journal"].search([("company_id", "=", firma.id), ("code", "=", code)], limit=1)
    acc = konto(kontocode, kontoname, "asset_cash")
    if not j:
        j = env["account.journal"].create({
            "name": name, "code": code, "type": typ, "company_id": firma.id,
            "default_account_id": acc.id,
        })
        melde(f"Journal {name} angelegt")
    else:
        j.write({"name": name})
        if j.default_account_id != acc and not env["account.move.line"].search_count([("journal_id", "=", j.id)]):
            j.default_account_id = acc
    return j


def finanzen():
    print("== Konten, Journale")
    # Bank-Journal von Odoo → Postbank 1801
    bank = env["account.journal"].search([("company_id", "=", firma.id), ("type", "=", "bank")], order="id", limit=1)
    pb = env["account.journal"].search([("company_id", "=", firma.id), ("code", "=", "PB")], limit=1) or bank
    acc = konto("1801", "Postbank", "asset_cash")
    pb.write({"name": "Postbank", "code": "PB"})
    if pb.default_account_id != acc and not env["account.move.line"].search_count([("journal_id", "=", pb.id)]):
        pb.default_account_id = acc
    iban = os.environ.get("EBH_IBAN")
    if iban and not pb.bank_account_id:
        pb.bank_acc_number = iban
    elif not pb.bank_account_id:
        melde("IBAN der Postbank fehlt (EBH_IBAN) – am Journal „Postbank“ von Hand eintragen")

    # Kasse Laden 1600: Odoo legt ein Bargeld-Journal an, das wird zur Kasse Laden
    kas = env["account.journal"].search([("company_id", "=", firma.id), ("code", "=", "KAS")], limit=1)
    if not kas:
        kas = env["account.journal"].search(
            [("company_id", "=", firma.id), ("type", "=", "cash"), ("code", "not in", ["KBUE"])], order="id", limit=1
        )
        if kas:
            kas.code = "KAS"
    kas_acc = env["account.account"].search([("code", "=", "1600"), ("company_ids", "in", firma.id)], limit=1)
    if not kas_acc and kas and kas.default_account_id:
        kas_acc = kas.default_account_id
        kas_acc.code = "1600"
    journal("KAS", "Kasse Laden", "cash", "1600", "Kasse Laden")
    journal("KBUE", "Kasse Büro", "cash", "1601", "Kasse Büro")
    journal("PP", "PayPal", "bank", "1811", "PayPal")
    transit = konto("3610", "Transit Kartenzahlung", "asset_current")
    if transit.account_type != "asset_current":
        transit.account_type = "asset_current"
    ec = env["account.journal"].search([("company_id", "=", firma.id), ("code", "=", "EC")], limit=1)
    if not ec:
        ec = env["account.journal"].create({
            "name": "Kartenzahlung (Terminal)", "code": "EC", "type": "bank", "company_id": firma.id,
            "default_account_id": transit.id,
        })
        melde("Journal Kartenzahlung (Terminal) angelegt")
    konto("4401", "Erlöse 19 % USt Vermietung", "income")
    return env["account.journal"].search([("company_id", "=", firma.id), ("code", "=", "KAS")], limit=1), ec


def einstellungen():
    print("== Einstellungen")
    # Neue Kontakte auf Deutsch (Odoo setzt sonst en_US als Vorgabe)
    env["ir.default"].set("res.partner", "lang", "de_DE")
    s = env["res.config.settings"].create({})
    werte = {
        "group_product_variant": True,
        "group_stock_production_lot": True,
        "group_stock_multi_locations": True,
        "group_lot_on_invoice": True,
    }
    if "sale_invoice_policy" in firma._fields:
        firma.sale_invoice_policy = "order"
    if "incoterm_id" in s._fields:
        werte["incoterm_id"] = False
    s.write({k: v for k, v in werte.items() if k in s._fields})
    s.execute()


def preisliste():
    eur = env.ref("base.EUR")
    return suche_oder_lege_an(
        "product.pricelist", [("name", "=", "Standard"), ("company_id", "in", [firma.id, False])],
        {"name": "Standard", "currency_id": eur.id}, "Preisliste Standard",
    )


def lager():
    print("== Lager")
    W = env["stock.warehouse"]
    wh = W.search([("company_id", "=", firma.id), ("code", "=", "WH")], limit=1)
    wh.name = "Laden Leipzig"
    aus = W.search([("company_id", "=", firma.id), ("code", "=", "AUS")], limit=1)
    if not aus:
        aus = W.create({"name": "Außenlager", "code": "AUS", "company_id": firma.id})
        melde("Lager Außenlager angelegt")
    if aus not in wh.resupply_wh_ids:
        wh.resupply_wh_ids = [Command.link(aus.id)]
    for w in wh | aus:
        typen = w.out_type_id | w.pos_type_id if "pos_type_id" in w._fields else w.out_type_id
        typen.filtered(lambda t: t.reservation_method != "manual").write({"reservation_method": "manual"})
        werte = {"use_create_lots": True}
        if "auto_print_lot_labels" in w.in_type_id._fields:
            werte["auto_print_lot_labels"] = True
        w.in_type_id.write(werte)


def nummernkreise():
    print("== Nummernkreise")
    suche_oder_lege_an("ir.sequence", [("code", "=", "ebh.fahrrad")], {
        "name": "Fahrradnummer", "code": "ebh.fahrrad", "prefix": "EBH-", "padding": 4, "company_id": False,
    })
    seq = env["ir.sequence"].search([("code", "=", "ebh.artikelnummer")], limit=1)
    if not seq:
        env["ir.sequence"].create({
            "name": "Artikelnummer", "code": "ebh.artikelnummer", "padding": 0,
            "number_next": 57000, "implementation": "no_gap", "company_id": False,
        })
        melde("Nummernkreis Artikelnummer ab 57000 angelegt")
    # Partnernummer: Cycly-Kunden behalten ihre Nummer (bis ~9.600), neue ab 10000
    if not env["ir.sequence"].search([("code", "=", "ebh.partner")], limit=1):
        env["ir.sequence"].create({
            "name": "Partnernummer", "code": "ebh.partner", "padding": 0,
            "number_next": 10000, "implementation": "no_gap", "company_id": False,
        })
        melde("Nummernkreis Partnernummer ab 10000 angelegt (vor Übernahme an Cycly anpassen)")


REGEL_ARTIKEL = """# Artikelnummer: Artikel mit genau einer Variante ohne Interne Referenz bekommen die nächste Nummer
for rec in records:
    if not rec.default_code and rec.product_variant_count <= 1:
        rec.write({'default_code': env['ir.sequence'].next_by_code('ebh.artikelnummer')})
"""
REGEL_VARIANTE = """# Artikelnummer: bei Artikeln mit mehreren Varianten bekommt jede Variante ohne Interne Referenz eine eigene Nummer
for rec in records:
    if not rec.default_code and rec.product_tmpl_id.product_variant_count > 1:
        rec.write({'default_code': env['ir.sequence'].next_by_code('ebh.artikelnummer')})
"""


def automatisierung():
    print("== Automatisierungsregeln")
    for name, model, code in (
        ("Artikelnummer automatisch vergeben (Artikel)", "product.template", REGEL_ARTIKEL),
        ("Artikelnummer automatisch vergeben (Varianten)", "product.product", REGEL_VARIANTE),
    ):
        m = env["ir.model"]._get(model)
        regel = env["base.automation"].with_context(active_test=False).search([("name", "=", name)], limit=1)
        if regel:
            regel.action_server_ids.filtered(lambda a: a.state == "code").write({"code": code})
            continue
        regel = env["base.automation"].create({"name": name, "model_id": m.id, "trigger": "on_create"})
        env["ir.actions.server"].create({
            "name": name, "model_id": m.id, "state": "code", "code": code,
            "base_automation_id": regel.id, "usage": "base_automation",
        })
        melde(f"Regel „{name}“ angelegt")


KATEGORIEN = {
    "eBikes": ["eCargo", "eCitybike", "eGravelbike", "eKlapprad & Kompaktrad", "eMountainbike", "eSUV", "eTrekkingbike"],
    "Zubehör": ["Akku", "Bremsen", "Elektronik & Display", "Gepäckträger & Schutzbleche", "Helme",
                "Kette & Tretlager", "Laufräder", "Lenker & Vorbau", "Licht", "Motor", "Pumpen",
                "Reifen & Schläuche", "Sattel & Sattelstütze", "Schaltung", "Schlösser", "Sonstiges",
                "Ständer", "Taschen & Körbe"],
    "Werkstatt": ["Services & Inspektionen", "VanMoof-Teile"],
}


def artikel():
    print("== Kategorien, Attribute, Datenblatt, Freiposition")
    C = env["product.category"]
    kat = {}
    for haupt, unter in KATEGORIEN.items():
        h = suche_oder_lege_an("product.category", [("name", "=", haupt), ("parent_id", "=", False)], {"name": haupt})
        kat[haupt] = h
        for u in unter:
            kat[f"{haupt} / {u}"] = suche_oder_lege_an(
                "product.category", [("name", "=", u), ("parent_id", "=", h.id)], {"name": u, "parent_id": h.id}
            )
    if "ebh_fahrrad" in C._fields:
        kat["eBikes"].ebh_fahrrad = True
    datenblatt = lade_json("datenblatt_ebikes.json")
    ebikes = kat["eBikes"] | C.search([("parent_id", "=", kat["eBikes"].id)])
    for c in ebikes:
        vorhanden = {p["name"] for p in (c.product_properties_definition or [])}
        if {p["name"] for p in datenblatt} - vorhanden:
            c.product_properties_definition = datenblatt
    if "pos.category" in env:
        suche_oder_lege_an("pos.category", [("name", "=", "Fahrräder")], {"name": "Fahrräder"})
    for name, anzeige in (("Farbe", "color"), ("Rahmengröße", "select")):
        suche_oder_lege_an("product.attribute", [("name", "=", name)],
                           {"name": name, "display_type": anzeige, "create_variant": "always"})
    steuer = env["account.tax"].search([
        ("company_id", "=", firma.id), ("type_tax_use", "=", "sale"), ("amount", "=", 19),
        ("amount_type", "=", "percent"), ("price_include", "=", True),
    ], limit=1) or env["account.tax"].search([
        ("company_id", "=", firma.id), ("type_tax_use", "=", "sale"), ("amount", "=", 19), ("amount_type", "=", "percent"),
    ], limit=1)
    werte = {
        "name": "Freiposition", "default_code": "FREI", "type": "consu", "list_price": 0.0,
        "categ_id": kat["Zubehör / Sonstiges"].id, "taxes_id": [Command.set(steuer.ids)],
    }
    if "is_storable" in env["product.template"]._fields:
        werte["is_storable"] = False
    if "available_in_pos" in env["product.template"]._fields:
        werte["available_in_pos"] = True
    suche_oder_lege_an("product.template", [("default_code", "=", "FREI")], werte, "Freiposition")
    pos_ersatz = env.ref("point_of_sale.product_product_consumable", raise_if_not_found=False)
    if pos_ersatz:
        pos_ersatz.product_tmpl_id.name = "Freie Zeile (aus Auftrag)"


def nachbestellen():
    """Nachbestellen bei Auftrag: aus dem Lager nehmen, sonst Anfrage beim Lieferanten.

    Route „Replenish on Order (MTO)“ aktiv, Regeln auf „Take From Stock, if
    unavailable, Trigger Another Rule“, Route an allen Hauptkategorien. Anfragen je
    Lieferant immer bündeln. Artikel ohne Lieferant: es wird nichts bestellt.
    """
    print("== Nachbestellen bei Auftrag")
    route = env.ref("stock.route_warehouse0_mto").with_context(active_test=False)
    if not route.active:
        route.active = True
        melde("Route „Nachbestellen bei Auftrag“ aktiviert")
    route.product_categ_selectable = True
    regeln = route.rule_ids.filtered(lambda r: r.company_id in (firma, env["res.company"]))
    regeln.filtered(lambda r: not r.active).write({"active": True})
    regeln.filtered(lambda r: r.procure_method != "mts_else_mto").write({"procure_method": "mts_else_mto"})
    for kat in env["product.category"].search([("parent_id", "=", False)]):
        if route not in kat.route_ids:
            kat.route_ids = [Command.link(route.id)]
    # Ablage für schnell angelegte Artikel (Veloconnect): ungeprüft, in der
    # Artikelauswahl ausgeblendet; ins Sortiment kommen sie von Hand (Wolfgang 19.12.)
    if "ebh_neue_artikel" in env["product.category"]._fields:
        ablage = env["product.category"].search([("ebh_neue_artikel", "=", True)], limit=1)
        if not ablage:
            ablage = env["product.category"].search(
                [("name", "=", "Neue Artikel"), ("parent_id", "=", False)], limit=1
            ) or env["product.category"].create({"name": "Neue Artikel"})
            melde("Kategorie „Neue Artikel“ angelegt")
        ablage.write({"ebh_neue_artikel": True, "ebh_in_suche_ausblenden": True})
        if route not in ablage.route_ids:
            ablage.route_ids = [Command.link(route.id)]
    if "group_rfq" in env["res.partner"]._fields:
        env["res.partner"].with_context(active_test=False).search([("group_rfq", "!=", "all")]).write(
            {"group_rfq": "all"}
        )


APP_REIHENFOLGE = [
    # Wolfgang 18.12.2026: erst Kunden, dann Aufträge, Werkstatt, Einkauf, dann der Rest
    "contacts.menu_contacts",
    "sale.sale_menu_root",
    "ebh_auftrag.ebh_werkstatt_menu_root",
    "ebh_fahrrad.ebh_fahrrad_menu_root",
    "purchase.menu_purchase_root",
    "stock.menu_stock_root",
    "point_of_sale.menu_point_root",
    "account.menu_finance",
    "mail.menu_root_discuss",
    "project_todo.menu_todo_todos",
    "calendar.mail_menu_calendar",
    "project.menu_main_pm",
    "hr.menu_hr_root",
    "hr_holidays.menu_hr_holidays_root",
    "spreadsheet_dashboard.spreadsheet_dashboard_menu_root",
    "utm.menu_link_tracker_root",
]


def app_reihenfolge():
    """Reihenfolge der Apps auf der Startseite (Apps/Einstellungen bleiben hinten).

    Hinweis: Ein Update eines Odoo-Moduls (-u sale usw.) kann seine Reihenfolge
    zurücksetzen – dann dieses Skript erneut laufen lassen.
    """
    print("== App-Reihenfolge")
    for i, xmlid in enumerate(APP_REIHENFOLGE, start=1):
        menue = env.ref(xmlid, raise_if_not_found=False)
        if menue and menue.sequence != i * 10:
            menue.sequence = i * 10


def werbesperre():
    """Alte Werbesperre (Felder x_keine_werbung …) in die Modul-Felder übernehmen.

    Seit ebh_auftrag 20.0.1.13.0 gibt es Werbung mit Einwilligung je Kanal und
    Sperre im Modul. Auf einer neuen Datenbank gibt es die alten Felder nicht.
    """
    print("== Werbesperre (Übernahme alter Felder)")
    P = env["res.partner"].with_context(active_test=False)
    if "x_keine_werbung" in P._fields and "ebh_keine_werbung" in P._fields:
        for p in P.search([("x_keine_werbung", "=", True)]):
            p.write({"ebh_keine_werbung": True, "ebh_keine_werbung_grund": p.x_keine_werbung_grund or "intern"})
            melde(f"Werbesperre übernommen: {p.display_name}")
    alt = env["ir.ui.view"].search([("name", "=", "res.partner.form.ebh.werbesperre")])
    if alt.active:
        alt.active = False
        melde("alte Ansicht Werbesperre ausgeschaltet")


def rechnungsversand():
    """Kunden: Rechnung per Mail mit ZUGFeRD (in Odoo kostenlos), SEPA-QR-Code."""
    print("== Rechnungsversand")
    D = env["ir.default"]
    if "invoice_sending_method" in env["res.partner"]._fields:
        D.set("res.partner", "invoice_sending_method", "email", company_id=firma.id)
    if "invoice_edi_format_store" in env["res.partner"]._fields:
        D.set("res.partner", "invoice_edi_format_store", "zugferd", company_id=firma.id)
    if "qr_code" in firma._fields and not firma.qr_code:
        firma.qr_code = True
        melde("SEPA-QR-Code auf Rechnungen eingeschaltet")


def kasse(kas, ec, standard):
    print("== Kasse")
    PM = env["pos.payment.method"]
    bar = suche_oder_lege_an("pos.payment.method", [("name", "=", "Bar"), ("company_id", "=", firma.id)],
                             {"name": "Bar", "journal_id": kas.id, "type": "cash", "company_id": firma.id})
    karte = suche_oder_lege_an("pos.payment.method",
                               [("name", "=", "Karte (Terminal separat)"), ("company_id", "=", firma.id)],
                               {"name": "Karte (Terminal separat)", "journal_id": ec.id, "type": "bank",
                                "company_id": firma.id})
    werte = {"name": "Laden Leipzig", "payment_method_ids": [Command.set((bar | karte).ids)],
             "pricelist_id": standard.id, "available_pricelist_ids": [Command.set(standard.ids)]}
    cfg = env["pos.config"].search([("company_id", "=", firma.id)], order="id", limit=1)
    if cfg:
        if not env["pos.session"].search_count([("config_id", "=", cfg.id)]):
            cfg.write(werte)
    else:
        env["pos.config"].create(werte)
        melde("Kasse Laden Leipzig angelegt")


def partner():
    print("== Stichwörter, Leasing, Versicherer, Hersteller")
    T = {}
    for name in ("Privatkunde", "Geschäftskunde", "Leasinggesellschaft", "Versicherer", "Hersteller"):
        T[name] = suche_oder_lege_an("res.partner.category", [("name", "=", name)], {"name": name})
    daten = lade_json("partner.json")
    angelegt = {}
    for d in daten:
        werte = {"name": d["name"], "is_company": True}
        if "ebh_kontaktart" in env["res.partner"]._fields:
            werte["ebh_kontaktart"] = "partner"
        for k in ("street", "zip", "city", "phone", "email", "ref", "comment", "ebh_abrechnung"):
            if k in d and k in env["res.partner"]._fields:
                werte[k] = d[k]
        if d.get("country"):
            werte["country_id"] = env.ref("base." + d["country"].lower()).id
        if d.get("tag"):
            werte["category_id"] = [Command.link(T[d["tag"]].id)]
        p = env["res.partner"].search([("name", "=", d["name"]), ("parent_id", "=", False)], limit=1)
        if p:
            # Vorhandenes nicht überschreiben, nur fehlende Angaben ergänzen
            p.write({k: v for k, v in werte.items() if k in ("category_id", "ebh_kontaktart") or not p[k]})
        else:
            p = env["res.partner"].create(werte)
            melde(f"Partner {d['name']} angelegt")
        angelegt[d["name"]] = p
    for d in daten:
        if d.get("ebh_rechnung_an") and "ebh_rechnung_an_id" in env["res.partner"]._fields:
            p = angelegt[d["name"]]
            if not p.ebh_rechnung_an_id:
                p.ebh_rechnung_an_id = angelegt[d["ebh_rechnung_an"]]


# ---------------------------------------------------------------- Werkstatt
WINTER_ENDE = date(2027, 2, 28)
SOMMER_START = date(2027, 3, 2)  # Platzhalter, Sommerbeginn noch offen
SOMMER_ENDE = date(2027, 11, 10)
LADEN = ("Laden Leipzig – Öffnungszeiten", [
    (date(2026, 11, 11), WINTER_ENDE, [2, 3, 4]),  # Winter Mi–Fr
    (SOMMER_START, SOMMER_ENDE, [1, 2, 3, 4, 5]),  # Sommer Di–Sa
])
WERKSTATT = ("Werkstatt (Winter Mo–Fr, Sommer Di–Sa)", [
    (date(2026, 11, 9), WINTER_ENDE, [0, 1, 2, 3, 4]),
    (SOMMER_START, SOMMER_ENDE, [1, 2, 3, 4, 5]),
])
FEIERTAGE = [  # (Name, erster Tag, letzter Tag) – Sachsen; jedes Jahr ergänzen
    ("Weihnachtspause", date(2026, 12, 24), date(2027, 1, 2)),
    ("Karfreitag", date(2027, 3, 26), date(2027, 3, 26)),
    ("Ostermontag", date(2027, 3, 29), date(2027, 3, 29)),
    ("Tag der Arbeit", date(2027, 5, 1), date(2027, 5, 1)),
    ("Christi Himmelfahrt", date(2027, 5, 6), date(2027, 5, 6)),
    ("Pfingstmontag", date(2027, 5, 17), date(2027, 5, 17)),
    ("Tag der Deutschen Einheit", date(2027, 10, 3), date(2027, 10, 3)),
    ("Reformationstag", date(2027, 10, 31), date(2027, 10, 31)),
    ("Buß- und Bettag", date(2027, 11, 17), date(2027, 11, 17)),
    ("1. und 2. Weihnachtsfeiertag", date(2027, 12, 25), date(2027, 12, 26)),
]


def kalender(name, perioden):
    cal = env["resource.calendar"].search([("name", "=", name), ("company_id", "in", [firma.id, False])], limit=1)
    if cal and cal.attendance_ids and cal.calendar_type == "variable":
        return cal  # schon eingerichtet; Änderungen (z. B. Sommerbeginn) von Hand
    if not cal:
        cal = env["resource.calendar"].create({"name": name, "company_id": firma.id})
        melde(f"Arbeitszeit „{name}“ angelegt")
    cal.write({"calendar_type": "variable"})
    cal.attendance_ids.unlink()
    zeilen = []
    for start, ende, tage in perioden:
        for wt in tage:
            tag = start + __import__("datetime").timedelta(days=(wt - start.weekday()) % 7)
            zeilen.append(Command.create({
                "date": tag, "dayofweek": str(wt), "hour_from": 10.0, "hour_to": 18.0,
                "recurrency": True, "recurrency_type": "weeks", "recurrency_interval": 1,
                "recurrency_end_type": "date", "recurrency_until": ende,
            }))
    cal.attendance_ids = zeilen
    return cal


def feiertage():
    import pytz

    tz = pytz.timezone("Europe/Berlin")
    L = env["resource.calendar.leaves"]
    for name, von, bis in FEIERTAGE:
        start = tz.localize(datetime.combine(von, time.min)).astimezone(pytz.utc).replace(tzinfo=None)
        ende = tz.localize(datetime.combine(bis, time(23, 59, 59))).astimezone(pytz.utc).replace(tzinfo=None)
        ueberschneidend = L.search([
            ("calendar_id", "=", False), ("resource_id", "=", False), ("company_id", "=", firma.id),
            ("date_from", "<=", ende), ("date_to", ">=", start),
        ], order="date_from")
        eigener = ueberschneidend.filtered(lambda x: x.name == name)
        andere = ueberschneidend - eigener
        if andere:
            # von Odoo selbst angelegte (englische) Feiertage: im Zeitraum aufgehen lassen
            if not eigener:
                eigener, andere = andere[0], andere[1:]
            andere.unlink()
        werte = {"name": name, "date_from": start, "date_to": ende}
        if eigener:
            eigener.write(werte)
        else:
            L.create(dict(werte, company_id=firma.id))
            melde(f"Feiertag {name} angelegt")


MECHANIKER = [  # Name, Benutzer-Login, Mitarbeiter, Punkte, Puffer, vorbelegt
    ("Jan", "jan", "Jan Müller", 10, 2, True),
    ("Karl", "karl", "Karl Pfeiffer", 6, 1, False),
]


def werkstatt(benutzer):
    print("== Werkstatt: Pausengründe, Arbeitszeiten, Feiertage, Mechaniker")
    for i, name in enumerate(["Teile warten", "Garantiefreigabe warten", "Kundenfreigabe warten",
                              "Versicherungsfreigabe warten", "Fahrrad warten"], 1):
        suche_oder_lege_an("ebh.pausengrund", [("name", "=", name)], {"name": name, "sequence": i * 10})
    laden = kalender(*LADEN)
    firma.resource_calendar_id = laden
    werk = kalender(*WERKSTATT)
    feiertage()
    for i, (name, login, mitarbeiter, punkte, puffer, vorbelegt) in enumerate(MECHANIKER, 1):
        user = benutzer.get(login)
        emp = suche_oder_lege_an("hr.employee", [("name", "=", mitarbeiter)], {
            "name": mitarbeiter, "user_id": user.id if user else False, "resource_calendar_id": werk.id,
            "company_id": firma.id,
        })
        mech = env["ebh.mechaniker"].with_context(active_test=False).search([("name", "=", name)], limit=1)
        werte = {"name": name, "user_id": user.id if user else False, "employee_id": emp.id, "sequence": i * 10}
        if not mech:
            werte.update(punkte_pro_tag=punkte, puffer_punkte=puffer, vorbelegt=vorbelegt)
            env["ebh.mechaniker"].create(werte)
            melde(f"Mechaniker {name} angelegt")
        else:
            mech.write(werte)  # Punkte nicht überschreiben, die werden nach Erfahrung angepasst


# ---------------------------------------------------------------- Benutzer
ADMIN_GRUPPEN = ["base.group_system", "sales_team.group_sale_manager", "purchase.group_purchase_manager",
                 "stock.group_stock_manager", "point_of_sale.group_pos_manager", "account.group_account_manager",
                 "project.group_project_manager", "product.group_product_manager",
                 "hr_holidays.group_hr_holidays_user"]
MITARBEITER_GRUPPEN = ["sales_team.group_sale_salesman_all_leads", "purchase.group_purchase_user",
                       "stock.group_stock_user", "point_of_sale.group_pos_user", "account.group_account_invoice",
                       "project.group_project_user", "hr_holidays.group_hr_holidays_employee"]
KI_GRUPPEN = ["sales_team.group_sale_salesman_all_leads", "stock.group_stock_user",
              "point_of_sale.group_pos_user", "account.group_account_invoice", "project.group_project_user",
              "hr_holidays.group_hr_holidays_employee"]
BENUTZER = [  # Login, Name, Gruppen
    ("wolfgang", "Wolfgang Schlicht", ADMIN_GRUPPEN),
    ("sandra", "Sandra Selle", ADMIN_GRUPPEN),
    ("karl", "Karl Pfeiffer", MITARBEITER_GRUPPEN),
    ("jan", "Jan Müller", MITARBEITER_GRUPPEN),
    ("ki@eBike-Haus.de", "ClaudIA Silbermeier", KI_GRUPPEN),
]


def gruppen(xmlids):
    ids = []
    for x in xmlids:
        g = env.ref(x, raise_if_not_found=False)
        if g:
            ids.append(g.id)
        else:
            melde(f"Gruppe {x} fehlt")
    return ids


def benutzer_anlegen():
    print("== Benutzer (ohne Passwort, ohne Einladungsmail)")
    U = env["res.users"].with_context(no_reset_password=True, active_test=False)
    ergebnis = {}
    for login, name, gr in BENUTZER:
        u = U.search([("login", "=ilike", login)], limit=1)
        werte = {"lang": "de_DE", "tz": "Europe/Berlin"}
        if "notification_type" in U._fields:
            werte["notification_type"] = "inbox"
        if not u:
            u = U.create(dict(werte, login=login, name=name, group_ids=[Command.set(gruppen(["base.group_user"]))]))
            melde(f"Benutzer {name} ({login}) angelegt")
        else:
            u.write(werte)
        u.group_ids = [Command.link(g) for g in gruppen(gr)]
        ergebnis[login] = u
    admin = env.ref("base.user_admin")
    if "notification_type" in admin._fields:
        admin.notification_type = "inbox"
    # Mitarbeiter gehören nicht in die Kundenliste
    if "ebh_kontaktart" in env["res.partner"]._fields:
        U.search([]).partner_id.write({"ebh_kontaktart": "sonstige"})
    return ergebnis


def belege():
    print("== Belege: Layout eBike-Haus, Open Sans")
    layout = env.ref("ebh_auftrag.external_layout_ebh", raise_if_not_found=False)
    if layout:
        firma.external_report_layout_id = layout
    format_ = env.ref("ebh_auftrag.paperformat_belege", raise_if_not_found=False)
    if format_:
        firma.paperformat_id = format_
    if "font" in firma._fields:
        firma.font = "Open_Sans"


def mail_und_sms():
    print("== Mail-Postausgang (leipzig@ über Strato), Kommunikation")
    werte = {
        "name": "Strato leipzig@ebike-haus.de",
        "smtp_host": "smtp.strato.de",
        "smtp_port": 465,
        "smtp_encryption": "ssl_strict",
        "smtp_user": "leipzig@ebike-haus.de",
        # nur leipzig@ als Absender; Mails von Jan, Sandra … gehen als „Name“ <leipzig@…> raus
        "from_filter": "leipzig@ebike-haus.de",
    }
    server = env["ir.mail_server"].search([("smtp_user", "=", "leipzig@ebike-haus.de")], limit=1)
    if server:
        server.write(werte)
    else:
        env["ir.mail_server"].create(werte)
        melde("Postausgang Strato angelegt – Passwort von leipzig@ von Hand eintragen "
              "(Einstellungen › Technisch › Ausgehende Mailserver)")
    param = env["ir.config_parameter"].sudo()
    param.set_str("mail.default.from", "leipzig")
    param.set_str("mail.catchall.domain", "ebike-haus.de")
    param.set_str("mail.catchall.alias", "leipzig")
    # Odoo 17+: Absender kommt aus der Alias-Domain (ebh_mail setzt sonst „kd“)
    for domain in env["mail.alias.domain"].search([]):
        domain.write({"default_from": "leipzig", "catchall_alias": "leipzig"})
    # Nur PROD schreibt echte Kunden an; sonst Umleitung an leipzig@ und SMS nur vermerkt
    live = "1" if os.environ.get("EBH_LIVE") == "1" else ""
    param.set_str("ebh.kommunikation_live", live)
    melde("Kundenkommunikation " + ("LIVE" if live else "im Testmodus (Umleitung an leipzig@)"))


def phase_nach():
    firma_und_buchhaltung()
    kas, ec = finanzen()
    einstellungen()
    standard = preisliste()
    lager()
    nummernkreise()
    automatisierung()
    artikel()
    nachbestellen()
    app_reihenfolge()
    werbesperre()
    rechnungsversand()
    kasse(kas, ec, standard)
    partner()
    benutzer = benutzer_anlegen()
    werkstatt(benutzer)
    mail_und_sms()
    belege()
    status = firma.ebh_get_setup_status() if hasattr(firma, "ebh_get_setup_status") else {"ok": True, "issues": []}
    for t in status["issues"]:
        melde("Prüfung: " + t)


env = env(context=dict(env.context, lang="de_DE"))
firma = env.company
print(f"== eBH-Einrichtung, Phase {PHASE}, Datenbank {env.cr.dbname}")
if PHASE == "vor":
    phase_vor()
else:
    phase_nach()
env.cr.commit()
print("== fertig" + ("" if not meldungen else f", {len(meldungen)} Meldungen"))
