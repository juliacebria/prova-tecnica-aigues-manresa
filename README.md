# Prova tècnica — Aigües del Vallès SL (Odoo 20 CE + PostgreSQL)

Integració de dades legacy (esquema PostgreSQL `aigua`) amb Odoo 20 Community:
6 consultes SQL d'anàlisi + mòdul Odoo (sel1_hidro) amb detecció de fuites i dashboard.

**Candidata:** Júlia Cebrià · **Estat:** ✅ **mòdul instal·lat i funcionant a la instància compartida (28/12/2026)**

## 1. Estructura

| Carpeta | Contingut |
|---|---|
| `sql/` | 6 consultes (una per pregunta), executables amb psql, comentades |
| `odoo/sel1_hidro/` | mòdul Odoo: 2 dominis com a vistes SQL + funcionalitat de fuites + dashboard |
| `docs/` | diccionari de dades oficial |

## 2. Instal·lació

1. Clonar aquest repositori al servidor: `git clone https://github.com/juliacebria/prova-tecnica-aigues-manresa.git ~/repo`
2. Enllaçar el mòdul a la carpeta d'aspirant: `sudo ln -s ~/repo/odoo/sel1_hidro /opt/odoo20/custom-addons/candidates/aspirant1/sel1_hidro`
3. `sudo systemctl restart odoo20.service`
4. Odoo (mode desenvolupador): *Apps → Update Apps List* → "Detecció de fuites" → Install

**Estat real: instal·lat i funcionant a la instància compartida ✅** — el cron de fuites va detectar les 2 fuites del sistema en la seva posada en marxa (FL-0007 i FL-0019, 28/12/2026).

Les consultes: `psql "host=100.64.182.69 dbname=odoov20ce user=prova" -f sql/01_qualitat.sql`

## 3. El mòdul: `sel1_hidro` (Tasca B)

- **Nom tècnic**: `sel1_hidro` · **Nom visible**: "Detecció de fuites"
- **Funcionalitat triada**: **a) Detecció de fuites** — un cron diari calcula el ràtio cabal nit/dia **de cada cabalímetre** (últims 30 dies, lectures netes) i genera alertes amb seguiment d'estat (Nova → En tractament → Resolta) i responsable assignat. Al posar-se en marxa va detectar 2 fuites reals (FL-0007, FL-0019).
- **Per què aquesta opció**: la consulta Q3 a nivell de zona no detecta fuites localitzades (la mitjana les dilueix); a nivell de sensor sí. Vigilar per sensor té valor de negoci directe.
- **Els 2 dominis** (vistes SQL, `_auto = False` — finestres en directe sobre `aigua`, sense còpies):
  - `aigua.sensor` — telemetria: `aigua.sensors` + `zones`
  - `aigua.invoice` — facturació: `aigua.invoices` + `subscribers`
- **Seguretat**: lectura per a usuaris; gestió d'alertes per a administradors (`ir.access` v20); regla de registre: cada usuari veu les seves alertes o les sense assignar.

## 4. Decisions clau

| Decisió | Per què |
|---|---|
| Dominis com a **vistes SQL** (`_auto = False`) | dades només-lectura i grans (430k files); les agregacions les fa millor PostgreSQL que l'ORM — finestres en directe sobre `aigua`, sense còpies |
| Funcionalitat **a) fuites a nivell SENSOR** | la mitjana de zona amaga fuites localitzades (vegeu insight 1) |
| Seguretat en format **`ir.access`** (v20) | `ir.model.access` ja no existeix a Odoo 20: permisos per operació (`r`/`cud`), model per nom al CSV |
| **`ir.rule`**: usuaris veuen les seves alertes o les sense assignar; gestors tot | seguiment assignat per tècnic (patró CRM) — regla per grup + accés total per a gestors |
| **Dashboard: 4 KPIs com a vistes SQL natives** (`aigua.kpi.*`) | reutilitzen EXACTAMENT la lògica de Q2/Q5/Q6 → el tauler i les consultes no poden desentendre's; percentatges amb `aggregator='avg'` |

## 5. Resultats (revalidats amb dades reals)

| Q | Troballa principal |
|---|---|
| 1 Qualitat | 600 duplicats · 209 negatius · 13.228 bad · 8.656 sense qualitat (22.693 incidències); pitjors sensors: SM-0041 (142), PR-0031 (140), SM-0044 (140), SM-0063 (136), TU-0007 (135) |
| 2 Connectivitat | mitjana del sistema **99,87%** (144.008/144.200 hores); pitjors: FL-0003 i SM-0088 (90,0%), TU-0004 (93,3%) |
| 3 Pèrdues | cap zona supera el llindar (ràtios 0,35–0,42); **per sensor sí que n'hi ha 2**: FL-0007 (Centre, 0,75) i FL-0019 (Muntanya, 0,74) |
| 4 Anomalia | **SB-01234** (industrial, zona Industrial): 370,54 → 1.069,27 m³ d'un període al següent — **ràtio 2,89** (únic cas per sobre de 2×; ni baixant el llindar a 1,5× n'hi ha més) |
| 5 No facturada | **75–93% per zona** — no creïble (sector: 15–30%): telemetria i facturació no estan conciliades; l'absolut no val, el relatiu orienta |
| 6 Marges | marge oct **27.192 €** → nov **47.035 €** (+73%); top despeses: manteniment de bombes (60.695 €), energia (58.689 €), químics (44.333 €) |

## 6. Insights per a direcció

**1. Fuites que la mitjana amaga — i que el mòdul ha caçat** 🚨
- *Observeu:* cap zona supera el llindar de fuita, però a nivell de sensor n'hi ha 2 clares: FL-0007 (Centre, 0,75) i FL-0019 (Muntanya, 0,74) — aigua corrent de nit quan la ciutat dorm. **El cron del mòdul les va detectar automàticament en posar-se en marxa (28/12).**
- *Importa:* ~15 l/s continus són més de 1.000 m³/dia d'aigua ja tractada que es perd.
- *Recomanem:* inspecció immediata d'aquests 2 punts i mantenir el monitoratge per sensor (no per zona).

**2. Les dades podrides mengen els consums** 💧
- *Observeu:* les lectures `bad`/sense qualitat dels comptadors tenen valor mig un 20% superior (3,36 vs 2,81 m³/h).
- *Importa:* facturació i càlcul de pèrdues sense filtrar-les queden sobrestimats.
- *Recomanem:* regla automàtica de qualitat abans de facturar i revisió de SM-0041, SM-0044, SM-0063.

**3. Alertes de turbidesa al calaix** 🩺
- *Observeu:* el 7% de lectures queden `suspect` sense que ningú les revisi; en turbidesa doblen el valor mitjà (1,08 vs 0,59 NTU) — possibles events reals de qualitat de l'aigua.
- *Importa:* risc sanitari i regulatori.
- *Recomanem:* circuit operatiu de revisió de sospitoses de turbidesa per zona.

**4. Connectivitat excel·lent, excepte 3 sensors** 📡
- *Observeu:* transmissió del 99,87%; FL-0003 i SM-0088 perden 1 hora de cada 10.
- *Importa:* un forat de 3 dies en un cabalímetre pot amagar una fuita sencera.
- *Recomanem:* manteniment preventiu d'aquests 3 dispositius i alarma sota el 95%.

**5. El marge millora sense vendre més — la palanca és la despesa** 💶
- *Observeu:* ingressos estables (~139.500 €/mes); marge de 27.192 € (oct) a 47.035 € (nov), +73%; top despeses: manteniment de bombes, energia i químics.
- *Importa:* no cal créixer en ingressos per millorar el resultat — governar la despesa basta.
- *Recomanem:* manteniment predictiu de bombes i revisió de contractes energètics.

### 6.1 Limitacions de la Q5 (exigides per l'enunciat)

El % calculat (75–93%) és físicament implausible: una operadora real en perd 15–30%. Per què:

- **Telemetria i facturació no conciliades**: els cabalímetres compten ~1.013.000 m³/mes però les factures reflecteixen ~137.000 m³. El diccionari ho admet → abans de decidir res, auditar la metrologia.
- **Sanitat del número**: 1.013.000 m³ ÷ 93.100 hab ÷ 31 dies ≈ 351 l/hab/dia — el doble del raonable (150–180).
- **Les zones no són hermètiques**: el subministrament s'atribueix a la zona del cabalímetre i el consum a la de l'abonat; l'aigua travessa fronteres.
- **Calendari de facturació**: assumim que la factura de `period` cobra el mes natural.
- **Usos legítims no facturats**: llavats de xarxa, bombers, proves.
- **Què sí que val**: l'absolut no és creïble; la comparació relativa entre zones i mesos (mateix mètode per a totes) orienta prioritats.

## 7. Supòsits tècnics

- **Duplicat exacte** = mateixa empremta (sensor_id, ts, value, unit, quality); es compten **files sobrants** (n−1) — la primera còpia és la lectura legítima.
- **`bad` i sense `quality`** es mostren separats però tots dos són incidència (l'enunciat diu "bad o sense quality": cobrim les dues lectures).
- **Lectures `suspect`** (~7%) no compten com a incidència (l'enunciat no les demana) i es mantenen als càlculs.
- **Finestra temporal**: "darrers 30 dies" = acabats a l'última lectura (2026-12-16 23:00), mai des de `now()`.
- **Connectivitat per hores distintes** (`count(DISTINCT ts)`): els duplicats inflarien el % per sobre del 100%.
- **Sensors `retired`** amb la finestra completa: FL-0006 (retired) transmet al 100% — segueixen transmetent.
- **Q3 franges**: nit = 02:00–04:59, dia = 10:00–12:59; només cabalímetres (`flow`, lps).
- **Q4 darrer període** = nov-2026: desembre encara no està facturat. Mitjana dels 2 anteriors amb `ROWS BETWEEN 2 PRECEDING AND 1 PRECEDING`.
- **Q5 mesos complets** (oct, nov): setembre (dades des del dia 18) i desembre distorsionarien el %. Integració: X l/s × 3,6 = m³/h.
- **Q6 manteniment sense categoria** → classificat pel tipus d'actiu; només oct-nov.

## 8. Declaració d'ús d'eines d'IA

- **IA utilitzada**: OpenCode (model GLM).

