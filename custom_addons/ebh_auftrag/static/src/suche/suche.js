// Copyright 2026 eBike-Haus.de GmbH
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
// Eine Suche für alles, oben in der Leiste (Agenda Punkt 14, „Suche wie in Cycly“).
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useDebounced } from "@web/core/utils/timing";
import { Component, proxy, signal } from "@odoo/owl";

const LEER = { kunden: [], auftraege: [], raeder: [], artikel: [] };

export class EbhSuche extends Component {
    static template = "ebh_auftrag.Suche";

    eingabe = signal.ref();

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({ text: "", offen: false, laedt: false, aktiv: -1, ergebnis: LEER });
        this.anfrage = 0;
        this.sucheVerzoegert = useDebounced(() => this.suchen(), 250);
    }

    /** Alle anklickbaren Zeilen in Reihenfolge der Anzeige (für Pfeiltasten). */
    get zeilen() {
        const e = this.state.ergebnis;
        const liste = [];
        for (const kunde of e.kunden) {
            liste.push({ modell: "res.partner", id: kunde.id });
            for (const auftrag of kunde.auftraege) {
                liste.push({ modell: "sale.order", id: auftrag.id });
            }
            if (kunde.weitere) {
                liste.push({ modell: "weitere", id: kunde.id, name: kunde.name });
            }
        }
        for (const a of e.auftraege) {
            liste.push({ modell: "sale.order", id: a.id });
        }
        for (const r of e.raeder) {
            liste.push({ modell: "ebh.fahrrad", id: r.id });
        }
        for (const a of e.artikel) {
            liste.push({ modell: "product.product", id: a.id });
        }
        return liste;
    }

    get nichtsGefunden() {
        const e = this.state.ergebnis;
        return (
            this.state.text.trim().length >= 2 &&
            !this.state.laedt &&
            !e.kunden.length &&
            !e.auftraege.length &&
            !e.raeder.length &&
            !e.artikel.length
        );
    }

    istAktiv(modell, id) {
        const z = this.zeilen[this.state.aktiv];
        return Boolean(z && z.modell === modell && z.id === id);
    }

    beiEingabe(ev) {
        this.state.text = ev.target.value;
        this.state.offen = true;
        this.state.laedt = true;
        this.sucheVerzoegert();
    }

    async suchen() {
        const text = this.state.text;
        const nummer = ++this.anfrage;
        if (text.trim().length < 2) {
            this.state.ergebnis = LEER;
            this.state.laedt = false;
            return;
        }
        const ergebnis = await this.orm.call("ebh.suche", "ebh_suchen", [text]);
        // Nur die Antwort auf die letzte Eingabe zählt
        if (nummer === this.anfrage) {
            this.state.ergebnis = ergebnis;
            this.state.aktiv = -1;
            this.state.laedt = false;
        }
    }

    beiTaste(ev) {
        const anzahl = this.zeilen.length;
        if (ev.key === "ArrowDown" && anzahl) {
            ev.preventDefault();
            this.state.offen = true;
            this.state.aktiv = (this.state.aktiv + 1) % anzahl;
        } else if (ev.key === "ArrowUp" && anzahl) {
            ev.preventDefault();
            this.state.aktiv = this.state.aktiv <= 0 ? anzahl - 1 : this.state.aktiv - 1;
        } else if (ev.key === "Enter" && anzahl) {
            ev.preventDefault();
            const z = this.zeilen[Math.max(this.state.aktiv, 0)];
            if (z.modell === "weitere") {
                this.alleAuftraege(z);
            } else {
                this.oeffnen(z.modell, z.id);
            }
        } else if (ev.key === "Escape") {
            if (this.state.offen) {
                this.state.offen = false;
            } else {
                this.leeren();
            }
        }
    }

    beiFokus() {
        if (this.state.text.trim().length >= 2) {
            this.state.offen = true;
        }
    }

    beiFokusWeg() {
        // Klick in die Liste soll noch ankommen
        setTimeout(() => {
            this.state.offen = false;
        }, 200);
    }

    leeren() {
        this.state.text = "";
        this.state.ergebnis = LEER;
        this.state.offen = false;
        this.state.aktiv = -1;
        const feld = this.eingabe();
        if (feld) {
            feld.value = "";
        }
    }

    async oeffnen(modell, id) {
        this.state.offen = false;
        await this.action.doAction({
            type: "ir.actions.act_window",
            res_model: modell,
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    async alleAuftraege(kunde) {
        this.state.offen = false;
        await this.action.doAction({
            type: "ir.actions.act_window",
            name: `Aufträge – ${kunde.name}`,
            res_model: "sale.order",
            domain: [["partner_id", "child_of", kunde.id]],
            views: [
                [false, "list"],
                [false, "form"],
            ],
            target: "current",
        });
    }
}

registry.category("systray").add("ebh_suche", { Component: EbhSuche }, { sequence: 200 });
