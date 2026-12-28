# Prova tècnica — Aigües del Vallès SL (Odoo 20 CE + PostgreSQL)

Integració de dades legacy (esquema PostgreSQL `aigua`) amb Odoo 20 Community.
*En desenvolupament — aquest README creix amb el projecte.*

## Resultats

| Q | Troballa principal |
|---|---|
| 1 Qualitat | 600 duplicats · 209 negatius · 13.228 bad · 8.656 sense qualitat (22.693 incidències); pitjors sensors: SM-0041 (142), PR-0031 (140), SM-0044 (140), SM-0063 (136), TU-0007 (135) |

## Supòsits

- **Duplicat exacte** = mateixa empremta (sensor_id, ts, value, unit, quality); es compten les **files sobrants** (n−1 per grup) — la primera còpia és la lectura legítima.
- **`bad` i sense `quality`** es mostren separats però tots dos compten com a incidència (l'enunciat diu "bad o sense quality": cobrim les dues lectures).
- **Lectures `suspect`** (~7%) no compten com a incidència (l'enunciat no les demana) i es mantenen als càlculs posteriors — les seves mitjanes no difereixen d'`ok` excepte en turbidesa (vegeu nota a `sql/01_qualitat.sql`).
