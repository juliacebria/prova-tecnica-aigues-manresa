# Diccionari de dades — esquema `aigua`

Dades sintètiques de l'operadora fictícia **Aigües del Vallès SL** (cicle integral
de l'aigua). Finestra temporal: **90 dies** terminant el dia de generació (les
dades acaben el **2026-12-16 23:00**; vegeu la «Referència temporal» a `ENUNCIAT.md`).
Totes les taules viuen a l'esquema PostgreSQL `aigua` (lectura per als aspirants).

> Nota: les dades provenen de sistemes diferents (telemetria, facturació, compres,
> manteniment) i **no necessàriament quadren entre sí**. Els imports i consumos són
> coherents internament dins de cada sistema, però les fonts no s'han conciliat.

## `zones` — zones de distribució (6 files)

| Columna | Tip | Descripció |
|---|---|---|
| id | serial | PK |
| name | text | Centre, Nord, Sur, Fluvial, Muntanya, Industrial |
| population | int | població atesa (6.400–24.000) |

## `sensors` — dispositius IoT (200 files)

| Columna | Tip | Descripció |
|---|---|---|
| id | serial | PK |
| sensor_code | text unique | `SM-*` comptadors intel·ligents · `FL-*` cabalímetres · `PR-*` pressió · `PH-*` pH · `TU-*` turbides |
| type | text | `smart_meter` \| `flow` \| `pressure` \| `ph` \| `turbidity` |
| zone_id | int FK | → `zones` |
| installed_date | date | data d'instal·lació |
| status | text | `active` \| `maintenance` \| `retired` |

## `readings` — sèrie temporal (≈430.000 files)

Granularitat: **1 lectura/sensor/hora**. `ts` és un `TIMESTAMP` **sense zona**
(hora local de la xarxa).

| Columna | Tip | Descripció |
|---|---|---|
| id | bigserial | PK |
| sensor_id | int FK | → `sensors` |
| ts | timestamp | moment de la lectura |
| value | numeric(12,3) | valor de la lectura |
| unit | text | unitat segons el tipus de sensor: `m3` (smart_meter, consum horari), `lps` (flow, cabal instantani), `bar` (pressure), `ph`, `ntu` (turbidity) |
| quality | text | `ok` \| `suspect` \| `bad` \| `NULL` |

Indexos: `(sensor_id, ts)` i `(ts)`.

## `subscribers` — abonats (2.000 files)

| Columna | Tip | Descripció |
|---|---|---|
| id | serial | PK |
| subscriber_code | text unique | `SB-00001` … `SB-02000` |
| type | text | `residential` (~1.700) \| `industrial` (~220) \| `municipal` (~80) |
| zone_id | int FK | → `zones` |
| contract_date | date | inici de contracte |
| status | text | `active` \| `suspended` |

## `invoices` — facturació mensual (~5.800 files)

Un registre per abonat actiu i període; **3 períodes naturals** (els 3 mesos tancats
abans de la generació). `period` = primer dia del mes.

| Columna | Tip | Descripció |
|---|---|---|
| id | serial | PK |
| subscriber_id | int FK | → `subscribers` |
| period | date | primer dia del mes facturat |
| consumption_m3 | numeric(12,2) | consum facturat del mes |
| amount_eur | numeric(12,2) | import (consum × tarifa + quote fixa segons tipus) |
| status | text | `paid` \| `pending` \| `overdue` |
| days_late | int | dies de retard (0 si no és `overdue`) |

## `suppliers` — proveïdors (30 files)

| Columna | Tip | Descripció |
|---|---|---|
| id | serial | PK |
| name | text | nom comercial |
| category | text | `chemicals` \| `spare_parts` \| `services` \| `logistics` \| `energy` |
| rating | numeric(3,1) | valoració 3.2–4.9 |

## `purchases` — compres (~480 files)

| Columna | Tip | Descripció |
|---|---|---|
| id | serial | PK |
| supplier_id | int FK | → `suppliers` |
| purchase_date | date | data de la compra |
| category | text | mateix domini que `suppliers.category` |
| asset_id | int FK nullable | → `assets` (només ~35% de les compres hi estan lligades) |
| amount_eur | numeric(12,2) | import |

## `assets` — actius de xarxa (800 files)

| Columna | Tip | Descripció |
|---|---|---|
| id | serial | PK |
| asset_code | text unique | `PMP-*` bombs · `VLV-*` vàlvules · `MTR-*` comptadors · `PIP-*` canonades |
| type | text | `pump` (120) \| `valve` (300) \| `meter` (250) \| `pipeline` (130) |
| zone_id | int FK | → `zones` |
| install_date | date | data d'alta |
| criticality | text | `low` \| `medium` \| `high` |
| status | text | `in_service` \| `under_maintenance` \| `retired` |

## `maintenance_tickets` — tiquets de manteniment (~340 files)

| Columna | Tip | Descripció |
|---|---|---|
| id | serial | PK |
| asset_id | int FK | → `assets` |
| opened_date | date | obertura |
| closed_date | date nullable | tancament (`NULL` si `status = 'open'`) |
| cost_eur | numeric(12,2) | cost del manteniment |
| downtime_hours | numeric(8,2) | hores de servei afectat |
| priority | text | `low` \| `medium` \| `high` \| `critical` |
| status | text | `open` \| `closed` |
| description | text | descripció curta |

## Relacions principals

```
zones 1—N sensors 1—N readings
zones 1—N subscribers 1—N invoices
zones 1—N assets
suppliers 1—N purchases N—1 assets (opcional)
assets 1—N maintenance_tickets
```

## Consells per explorar

```bash
psql "host=127.0.0.1 dbname=odoov20ce user=aspirantN"
\a \d+ aigua.readings
SELECT type, unit, count(*) FROM aigua.readings r
  JOIN aigua.sensors s ON s.id = r.sensor_id GROUP BY 1,2;
```