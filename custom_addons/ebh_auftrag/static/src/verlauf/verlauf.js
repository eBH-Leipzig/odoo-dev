// Copyright 2026 eBike-Haus.de GmbH
// License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl).
import { browser } from "@web/core/browser/browser";
import { patch } from "@web/core/utils/patch";
import { Chatter } from "@mail/chatter/web_portal_project/chatter";
import { Thread } from "@mail/core/common/thread";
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

patch(Chatter.prototype, {
    get ebhVerlaufZeigen() {
        return ebhVerlauf.zeigen;
    },
    ebhVerlaufUmschalten() {
        ebhVerlaufUmschalten();
    },
});
