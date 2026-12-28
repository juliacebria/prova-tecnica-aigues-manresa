# Prova tècnica — Aigües del Vallès SL (Odoo 20 CE + PostgreSQL)

Integració de dades legacy (esquema PostgreSQL `aigua`) amb Odoo 20 Community.
*En desenvolupament — aquest README creix amb el projecte.*

## Resultats

| Q | Troballa principal |
|---|---|
| 1 Qualitat | 600 duplicats · 209 negatius · 13.228 bad · 8.656 sense qualitat (22.693 incidències); pitjors sensors: SM-0041 (142), PR-0031 (140), SM-0044 (140), SM-0063 (136), TU-0007 (135) |
| 2 Connectivitat | mitjana del sistema **99,87%** (144.008/144.200 hores); pitjors: FL-0003 i SM-0088 (90,0%), TU-0004 (93,3%) |
| 3 Pèrdues | cap zona supera el llindar (ràtios 0,35–0,42); **per sensor sí que n'hi ha 2**: FL-0007 (Centre, 0,75) i FL-0019 (Muntanya, 0,74) — la mitjana de zona les dilueix |
| 4 Anomalia | **SB-01234** (industrial, zona Industrial): 370,54 → 1.069,27 m³ d'un període al següent — **ràtio 2,89** (únic cas per sobre de 2×; ni baixant el llindar a 1,5× n'hi ha més) |
| 5 No facturada | **75–93% per zona** — no creïble (sector: 15–30%): telemetria i facturació no estan conciliades; l'absolut no val, el relatiu orienta (detall a limitacions) |
| 6 Marges | marge oct **27.192 €** → nov **47.035 €** (+73%); top despeses: manteniment de bombes (60.695 €), energia (58.689 €), químics (44.333 €) |

## Supòsits

- **Duplicat exacte** = mateixa empremta (sensor_id, ts, value, unit, quality); es compten les **files sobrants** (n−1 per grup) — la primera còpia és la lectura legítima.
- **`bad` i sense `quality`** es mostren separats però tots dos compten com a incidència (l'enunciat diu "bad o sense quality": cobrim les dues lectures).
- **Lectures `suspect`** (~7%) no compten com a incidència (l'enunciat no les demana) i es mantenen als càlculs posteriors.
- **Finestra temporal** ("darrers 30 dies"): acabada a l'última lectura (2026-12-16 23:00), mai des de `now()`.
- **Connectivitat per hores distintes** (`count(DISTINCT ts)`): els duplicats de Q1 inflarien el % per sobre del 100%.
- **Sensors `retired`** comptats amb la finestra completa: no hi ha data de baixa i FL-0006 (retired) transmet al 100%.
- **Q3 franges**: nit = 02:00–04:59, dia = 10:00–12:59; només cabalímetres (`flow`, lps). ⚠️ Limitació trobada: la mitjana de zona amaga fuites puntuals — a nivell de sensor s'hi detecten 2 (FL-0007, FL-0019).
- **Q4 darrer període** = nov-2026: hi ha 3 períodes (sep/oct/nov) i desembre encara no està facturat (dades fins al 16/12). La mitjana dels 2 anteriors usa la finestra `ROWS BETWEEN 2 PRECEDING AND 1 PRECEDING` (no inclou el període actual). 
- **Q5 mesos complets** (oct, nov): setembre (dades des del dia 18) i desembre (fins al 16) distorsionarien el % — l'enunciat no especifica mesos, la tria està documentada.
- **Q5 integració**: cada lectura horària de X l/s = X × 3,6 m³; lectures dedupliades i netes (sense negatius ni `bad`/NULL). Limitació: telemetria (~1M m³/mes) vs facturació (~137k) no conciliades — el % absolut no és creïble.
- **Q6 manteniment sense categoria** → es classifica pel tipus d'actiu (`manteniment_pump`, ...); només oct-nov (setembre tindria despeses parcials).

## Mòdul Odoo (Tasca B)

- **Nom tècnic**: `sel1_hidro` · **Nom visible**: "Detecció de fuites"
- **Funcionalitat triada**: **a) Detecció de fuites** — *implementació en curs* (proper commit): cron diari que calcularà el ràtio cabal nit/dia **de cada cabalímetre** i generarà alertes amb seguiment d'estat (Nova → En tractament → Resolta) i responsable assignat.
- **Per què aquesta opció**: la consulta Q3 a nivell de zona no detecta fuites localitzades (la mitjana les dilueix); a nivell de sensor sí — n'hem trobat 2 reals (FL-0007, FL-0019). Vigilar per sensor té, doncs, valor de negoci directe.
- **Com agafa les dades**: els dominis són vistes SQL (`_auto = False`) sobre l'esquema `aigua` — finestres en directe sobre `aigua.sensors`/`aigua.invoices`, sense còpies de dades.
