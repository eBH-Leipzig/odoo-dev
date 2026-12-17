// Copyright 2026 eBike-Haus.de GmbH
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";
import { Component, onWillStart, proxy, useProps } from "@odoo/owl";
import { ebhAmpel, ebhTagText } from "../tagesleiste/tagesleiste";

const { DateTime } = luxon;

/** Board der Werkstatt: oben „Einplanen“, darunter die Tage von oben nach unten. */
export class EbhWerkstattplan extends Component {
    static template = "ebh_auftrag.Werkstattplan";
    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({
            start: DateTime.now().startOf("day"),
            plan: { spalten: [], einplanen: [], tage: [] },
            ziel: false,
        });
        this.gezogen = false;
        onWillStart(() => this.laden());
    }

    async laden() {
        this.state.plan = await this.orm.call("ebh.werkstattplan", "ebh_plan", [
            this.state.start.toISODate(),
            7,
        ]);
    }

    tagText(iso) {
        return ebhTagText(iso);
    }

    istHeute(iso) {
        return iso === DateTime.now().toISODate();
    }

    ampelTag(tag) {
        return ebhAmpel({ ...tag, puffer: 0 }, 0);
    }

    ampelZelle(zelle) {
        return ebhAmpel({ ...zelle, offen: true }, 0);
    }

    get zeitraum() {
        const ende = this.state.start.plus({ days: 6 });
        return `${this.state.start.toFormat("dd.LL.")} – ${ende.toFormat("dd.LL.yyyy")}`;
    }

    async blaettern(tage) {
        this.state.start = tage
            ? this.state.start.plus({ days: tage })
            : DateTime.now().startOf("day");
        await this.laden();
    }

    oeffnen(karte) {
        this.action.doAction(
            {
                type: "ir.actions.act_window",
                res_model: "sale.order",
                res_id: karte.id,
                views: [[false, "form"]],
            },
            { onClose: () => this.laden() }
        );
    }

    async weiter(karte) {
        await this.orm.call("sale.order", "ebh_weiter", [[karte.id]]);
        await this.laden();
    }

    // --- Ziehen und Ablegen ------------------------------------------------

    ziehen(ev, karte) {
        this.gezogen = karte;
        ev.dataTransfer.effectAllowed = "move";
        ev.dataTransfer.setData("text/plain", String(karte.id));
    }

    ueber(ev, schluessel) {
        if (this.gezogen) {
            ev.preventDefault();
            this.state.ziel = schluessel;
        }
    }

    async ablegen(ev, datum, mechanikerId) {
        ev.preventDefault();
        const karte = this.gezogen;
        this.gezogen = false;
        this.state.ziel = false;
        if (!karte) {
            return;
        }
        if (datum) {
            await this.orm.call("sale.order", "ebh_einplanen", [
                [karte.id],
                datum,
                mechanikerId,
            ]);
        } else {
            await this.orm.write("sale.order", [karte.id], { ebh_werkstatt_tag: false });
        }
        await this.laden();
    }

    async neu() {
        await this.action.doAction(
            {
                type: "ir.actions.act_window",
                res_model: "sale.order",
                views: [[false, "form"]],
                context: { default_ebh_ist_werkstatt: true },
            },
            { onClose: () => this.laden() }
        );
    }
}

registry.category("actions").add("ebh_werkstattplan", EbhWerkstattplan);
