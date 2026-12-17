// Copyright 2026 eBike-Haus.de GmbH
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
import { registry } from "@web/core/registry";
import { IntegerField, integerField } from "@web/views/fields/integer/integer_field";

/** Ganzzahl, die bei 0 leer bleibt (z. B. Kilometerstand: 0 heißt „nicht erfasst“). */
export class EbhZahlLeerField extends IntegerField {
    get formattedValue() {
        if (!this.value) {
            return "";
        }
        return super.formattedValue;
    }
}

registry.category("fields").add("ebh_zahl_leer", {
    ...integerField,
    component: EbhZahlLeerField,
});
