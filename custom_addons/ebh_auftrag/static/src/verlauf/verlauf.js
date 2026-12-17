// Copyright 2026 eBike-Haus.de GmbH
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
import { browser } from "@web/core/browser/browser";
import { patch } from "@web/core/utils/patch";
import { Chatter } from "@mail/chatter/web_portal_project/chatter";
import { Thread } from "@mail/core/common/thread";
import { Message } from "@mail/core/common/message";
import { deserializeDateTime, formatDateTime } from "@web/core/l10n/dates";
import { proxy } from "@odoo/owl";

/**
 * Rechter Bereich (Chatter): Feldänderungen („Status: Angenommen → Abholbereit“)
 * und Systemhinweise sind standardmäßig ausgeblendet, damit Nachrichten und
 * Notizen übersichtlich bleiben. Der Knopf „Verlauf“ blendet sie ein; die Wahl
 * gilt für alle Datensätze und bleibt im Browser gespeichert.
 */
const SCHLUESSEL = "ebh_verlauf_zeigen";
const AUSBLENDEN = ["tracking", "notification"];

function gespeichert() {
    try {
        return browser.localStorage.getItem(SCHLUESSEL) === "1";
    } catch {
        return false;
    }
}

export const ebhVerlauf = proxy({ zeigen: gespeichert() });

export function ebhVerlaufUmschalten() {
    ebhVerlauf.zeigen = !ebhVerlauf.zeigen;
    try {
        browser.localStorage.setItem(SCHLUESSEL, ebhVerlauf.zeigen ? "1" : "0");
    } catch {
        // Speicher nicht verfügbar: gilt dann nur bis zum Neuladen
    }
}

/** Nur der rechte Bereich an Datensätzen, nicht Diskussionskanäle */
export function ebhIstChatter(thread) {
    return Boolean(thread && thread.model && thread.model !== "discuss.channel");
}

export function ebhSichtbar(messages, zeigen) {
    if (zeigen) {
        return messages;
    }
    return messages.filter((m) => !AUSBLENDEN.includes(m.message_type));
}

patch(Thread.prototype, {
    get orderedMessages() {
        const messages = super.orderedMessages;
        if (!ebhIstChatter(this.props.thread)) {
            return messages;
        }
        return ebhSichtbar(messages, ebhVerlauf.zeigen);
    },
});

/** Kasten „Was steht an“ (von ClaudIA geschrieben) nur an Werkstattaufträgen */
const KI_MODELLE = ["sale.order"];

patch(Chatter.prototype, {
    setup() {
        super.setup(...arguments);
        this.ebhKi = proxy({ text: "", zeit: "", schritt: "" });
    },
    changeThread(threadModel, threadId) {
        const res = super.changeThread(...arguments);
        this.ebhKiLaden(threadModel, threadId);
        return res;
    },
    async ebhKiLaden(model, id) {
        this.ebhKi.text = "";
        if (!KI_MODELLE.includes(model) || !id) {
            return;
        }
        try {
            const [daten] = await this.env.services.orm.read(
                model,
                [id],
                ["ebh_was_steht_an", "ebh_was_steht_an_zeit", "ebh_naechster_schritt"]
            );
            if (!daten || this.threadId() !== id) {
                return;
            }
            this.ebhKi.text = daten.ebh_was_steht_an || "";
            this.ebhKi.schritt = daten.ebh_naechster_schritt || "";
            this.ebhKi.zeit = daten.ebh_was_steht_an_zeit
                ? formatDateTime(deserializeDateTime(daten.ebh_was_steht_an_zeit), {
                      format: "dd.MM. HH:mm",
                  })
                : "";
        } catch {
            // Feld fehlt oder keine Rechte: Kasten bleibt weg
        }
    },
    get ebhVerlaufZeigen() {
        return ebhVerlauf.zeigen;
    },
    ebhVerlaufUmschalten() {
        ebhVerlaufUmschalten();
    },
});

/** Name des Schreibers farbig wie im Gruppenchat (Farbe fest je Person) */
patch(Message.prototype, {
    getAuthorAttClass() {
        const klassen = super.getAuthorAttClass(...arguments);
        if (ebhIstChatter(this.props.thread)) {
            const id = this.message.author_id?.id || 0;
            klassen[`o_ebh_farbe_${id % 8}`] = true;
        }
        return klassen;
    },
});
