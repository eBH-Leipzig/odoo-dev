// Copyright 2026 eBike-Haus.de GmbH
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { KanbanRenderer } from "@web/views/kanban/kanban_renderer";
import { onMounted, onPatched, proxy } from "@odoo/owl";
import { ebhTagText } from "../tagesleiste/tagesleiste";

/**
 * Werkstatt-Tafel: Spalten nach Status (bei „Angenommen“ je Mechaniker),
 * in jeder Spalte die Aufträge nach Werkstatttag mit Tagesüberschrift.
 * In den Mechaniker-Spalten zeigt die Überschrift die Belegung des Tages.
 */
export class EbhWerkstattKanbanRenderer extends KanbanRenderer {
    static template = "ebh_auftrag.WerkstattKanbanRenderer";

    setup() {
        super.setup(...arguments);
        this.orm = useService("orm");
        this.ebh = proxy({ belegung: {} });
        this.ebhSignatur = null;
        // Nach jedem Zeichnen prüfen, ob sich Tage oder Punkte geändert haben
        onMounted(() => this.ebhBelegungLaden());
        onPatched(() => this.ebhBelegungLaden());
    }

    ebhTag(record) {
        const tag = record.data.ebh_werkstatt_tag;
        return tag ? tag.toISODate() : "";
    }

    ebhMechaniker(group) {
        const wert = String(group.serverValue ?? group.value ?? "");
        const treffer = wert.match(/^angenommen_(\d+)$/);
        return treffer ? Number(treffer[1]) : false;
    }

    ebhNeuerTag(group, index) {
        const records = group.list.records;
        return index === 0 || this.ebhTag(records[index]) !== this.ebhTag(records[index - 1]);
    }

    ebhKopf(group, record) {
        const tag = this.ebhTag(record);
        if (!tag) {
            return { text: "Ohne Termin", stand: "", klasse: "" };
        }
        const mechaniker = this.ebhMechaniker(group);
        const b = mechaniker && this.ebh.belegung[mechaniker]?.[tag];
        if (!b) {
            return { text: ebhTagText(tag), stand: "", klasse: "" };
        }
        let klasse = "o_ebh_frei";
        if (b.belegt > b.kapazitaet) {
            klasse = "o_ebh_voll";
        } else if (b.belegt > b.kapazitaet - b.puffer) {
            klasse = "o_ebh_puffer";
        }
        let stand = b.offen ? `${b.belegt}/${b.kapazitaet}` : `zu · ${b.belegt}`;
        if (b.offen && !b.laden_offen) {
            stand += " · Laden zu";
        }
        return { text: ebhTagText(tag), stand, klasse };
    }

    async ebhBelegungLaden() {
        const list = this.props.list;
        if (!list.isGrouped) {
            return;
        }
        const signatur = JSON.stringify(
            list.groups.map((g) => [
                String(g.serverValue ?? g.value),
                g.isFolded,
                g.list.records.map((r) => [r.resId, this.ebhTag(r), r.data.ebh_punkte]),
            ])
        );
        if (signatur === this.ebhSignatur) {
            return;
        }
        this.ebhSignatur = signatur;
        const belegung = {};
        for (const group of list.groups) {
            const mechaniker = this.ebhMechaniker(group);
            if (!mechaniker || group.isFolded) {
                continue;
            }
            const daten = [...new Set(group.list.records.map((r) => this.ebhTag(r)))].filter(
                Boolean
            );
            if (daten.length) {
                belegung[mechaniker] = await this.orm.call("ebh.werkstattplan", "ebh_tage", [
                    daten,
                    mechaniker,
                ]);
            }
        }
        this.ebh.belegung = belegung;
    }
}

registry.category("views").add("ebh_werkstatt_kanban", {
    ...kanbanView,
    Renderer: EbhWerkstattKanbanRenderer,
});
