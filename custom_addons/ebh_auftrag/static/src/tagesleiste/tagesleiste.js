// Copyright 2026 eBike-Haus.de GmbH
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useRecordObserver } from "@web/model/relational_model/utils";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { Component, proxy, useProps } from "@odoo/owl";

const { DateTime } = luxon;

/** Kurzer Tagesname wie „Di 05.01.“ */
export function ebhTagText(iso) {
    const tag = DateTime.fromISO(iso).setLocale("de");
    return `${tag.toFormat("ccc").replace(".", "")} ${tag.toFormat("dd.LL.")}`;
}

/**
 * Ampel für einen Tag: passt der Auftrag noch rein?
 * frei = passt ohne Puffer, puffer = nur mit Puffer, voll = passt nicht.
 * Tage ohne Kundenverkehr (Laden zu) sind nie „frei“, sondern „ausnahme“:
 * belegbar, aber nicht planmäßig.
 */
export function ebhAmpel(tag, punkte) {
    const danach = tag.belegt + punkte;
    if (danach > tag.kapazitaet) {
        return "voll";
    }
    if (tag.laden_offen === false) {
        return "ausnahme";
    }
    return danach <= tag.kapazitaet - tag.puffer ? "frei" : "puffer";
}

export class EbhTagesleiste extends Component {
    static template = "ebh_auftrag.Tagesleiste";
    props = useProps(standardWidgetProps);

    setup() {
        this.orm = useService("orm");
        this.state = proxy({ tage: [], start: DateTime.now().startOf("day") });
        this.schluessel = "";
        useRecordObserver(async (record) => {
            const schluessel = [
                record.resId,
                record.data.ebh_mechaniker_id?.id,
                this.state.start.toISODate(),
            ].join("|");
            if (schluessel !== this.schluessel) {
                this.schluessel = schluessel;
                await this.laden(record);
            }
        });
    }

    async laden(record = this.props.record) {
        this.state.tage = await this.orm.call("ebh.werkstattplan", "ebh_auslastung", [
            this.state.start.toISODate(),
            14,
            record.data.ebh_mechaniker_id?.id || false,
            record.resId || false,
        ]);
    }

    get punkte() {
        return this.props.record.data.ebh_punkte || 1;
    }

    get gewaehlt() {
        const tag = this.props.record.data.ebh_werkstatt_tag;
        return tag ? tag.toISODate() : false;
    }

    tagText(iso) {
        return ebhTagText(iso);
    }

    ampel(tag) {
        return ebhAmpel(tag, this.punkte);
    }

    breite(tag) {
        if (!tag.kapazitaet) {
            return 0;
        }
        return Math.min(100, Math.round((tag.belegt / tag.kapazitaet) * 100));
    }

    waehlen(tag) {
        // Auch geschlossene Tage lassen sich buchen (Ausnahme, gilt als überbucht)
        if (this.props.readonly) {
            return;
        }
        this.props.record.update({ ebh_werkstatt_tag: DateTime.fromISO(tag.datum) });
    }

    async blaettern(tage) {
        const neu = this.state.start.plus({ days: tage });
        const heute = DateTime.now().startOf("day");
        this.state.start = neu < heute ? heute : neu;
        this.schluessel = "";
        await this.laden();
    }
}

registry.category("view_widgets").add("ebh_tagesleiste", {
    component: EbhTagesleiste,
    fieldDependencies: [
        { name: "ebh_werkstatt_tag", type: "date" },
        { name: "ebh_mechaniker_id", type: "many2one" },
        { name: "ebh_punkte", type: "integer" },
    ],
});
