// Copyright 2026 eBike-Haus.de GmbH
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
import { patch } from "@web/core/utils/patch";
import { StatusBarField } from "@web/views/fields/statusbar/statusbar_field";

/**
 * Werkstatt-Status auf „Abholbereit“ gesetzt → speichern und fragen, ob der
 * Kunde informiert werden soll (SMS, Mail, WhatsApp oder nicht jetzt).
 */
patch(StatusBarField.prototype, {
    async selectItem(item) {
        const { name, record } = this.props;
        const vorher = record.data[name];
        await super.selectItem(...arguments);
        if (
            record.resModel !== "sale.order" ||
            name !== "ebh_werkstatt_status" ||
            item.value !== "abholbereit" ||
            vorher === "abholbereit"
        ) {
            return;
        }
        const gespeichert = await record.save();
        if (gespeichert === false || !record.resId) {
            return;
        }
        const aktion = await this.env.services.orm.call(
            "sale.order",
            "ebh_fertig_melden_dialog",
            [[record.resId]]
        );
        await this.env.services.action.doAction(aktion, {
            onClose: () => record.load(),
        });
    },
});
