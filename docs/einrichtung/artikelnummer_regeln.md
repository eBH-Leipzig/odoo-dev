# Automatisierungsregeln Artikelnummer

Nummernkreis „Artikelnummer“ (`ebh.artikelnummer`, ohne Präfix, Start 57000, ohne Lücken).
Zwei Regeln, Auslöser „Beim Anlegen“, Aktion „Code ausführen“.
Odoo 20 erlaubt im Code kein `rec.feld = …`, deshalb `rec.write({...})`.

## Artikelnummer automatisch vergeben (Artikel) – Modell `product.template`

```python
# Artikelnummer: Artikel mit genau einer Variante ohne Interne Referenz bekommen die nächste Nummer
for rec in records:
    if not rec.default_code and rec.product_variant_count <= 1:
        rec.write({'default_code': env['ir.sequence'].next_by_code('ebh.artikelnummer')})
```

## Artikelnummer automatisch vergeben (Varianten) – Modell `product.product`

```python
# Artikelnummer: bei Artikeln mit mehreren Varianten bekommt jede Variante ohne Interne Referenz eine eigene Nummer
for rec in records:
    if not rec.default_code and rec.product_tmpl_id.product_variant_count > 1:
        rec.write({'default_code': env['ir.sequence'].next_by_code('ebh.artikelnummer')})
```
