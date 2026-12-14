<img src="https://raw.githubusercontent.com/metcrl/ha-eurotherm-smart365/feat/v0.2-ha-2026.11/custom_components/eurotherm_smart365/brand/icon.png" width="96" align="right" alt="">

# Eurotherm Smart365 per Home Assistant — versione in prova

Integrazione per l'impianto radiante **Eurotherm SmartComfort 365**: ogni stanza diventa un termostato in Home Assistant e, con il software del pannello 1.14 o successivo, anche ricambio aria (VMC) e deumidificatori. Funziona in rete locale (Modbus TCP), senza cloud e senza l'account dell'app.

Questa fork aggiorna l'integrazione originale di [pls70](https://github.com/pls70/ha-eurotherm-smart365) per Home Assistant 2026.11 e successivi, con molte correzioni e funzioni nuove (vedi il [CHANGELOG](https://github.com/metcrl/ha-eurotherm-smart365/blob/feat/v0.2-ha-2026.11/CHANGELOG.md) e l'[elenco completo delle entità](https://github.com/metcrl/ha-eurotherm-smart365/blob/feat/v0.2-ha-2026.11/README.md#cosa-trovi)). Le modifiche sono proposte anche all'originale, ma nel frattempo cerco chi ha un SmartComfort 365 e può provarla: i test automatici girano su un pannello simulato, e alcune cose si verificano solo su impianti veri (in particolare quelli con 4 o più zone, e quelli con unità aria e software 1.14).

## Novità della 0.2.0b6

Correzioni trovate rivedendo tutto il codice e provando la versione su Home Assistant 2026.12 con un pannello simulato completo (6 zone, 48 stanze, 2 unità aria):

- Accendere una stanza mentre la sua **zona è spenta** dà un errore che lo spiega, invece di non fare niente.
- I **dati diagnostici** non contengono più il numero di serie del pannello, oltre all'indirizzo IP.
- Con Home Assistant in un'altra lingua i dispositivi si chiamano Zone, Room e Air unit. In italiano non cambia niente.
- Eliminare un dispositivo vecchio mentre il pannello non risponde non dà più un errore generico.
- Se il pannello non risponde in tempo, il messaggio d'errore lo dice chiaramente.

## Unità aria e software del pannello 1.14 (dalla 0.2.0b3)

Ad agosto 2026 Eurotherm ha pubblicato la revisione 09 del manuale Modbus, per il software del pannello **1.14.0 o successivo**. Questa versione la usa:

- **Unità aria** (VMC, deumidificatori): ognuna diventa un dispositivo con interruttori per ricambio aria, deumidificazione, integrazione e sanificazione, velocità del ventilatore (1-3), temperature dell'aria e dell'acqua, errore di comunicazione e allarme.
- **Zone**: sospensione, soglia di deumidificazione e offset di integrazione.
- **Moduli**: richiesta energia (se il modulo sta chiamando caldaia o pompa di calore).
- **Stanze**: stanza più sfavorita (diagnostico, disattivato di default).

L'integrazione capisce da sola se il pannello ha il software 1.14. Se non ce l'ha, funziona come prima e al posto di queste entità c'è il boost ricambio aria di zona.

## Cosa serve

- Home Assistant **2026.11 o successivo** (Impostazioni → Informazioni).
- Il **Marketplace** di Home Assistant (Impostazioni → Marketplace, per esempio nella 2026.12) oppure [HACS](https://hacs.xyz).
- Il Modbus attivo sul pannello: menu avanzato del pannello, porta di solito 502. Conviene dare al pannello un IP fisso dal router.

Se usi già l'integrazione originale, questa la sostituisce: rimuovi prima l'altra (dal Marketplace o da HACS), poi segui i passi qui sotto.

## Installazione

**Con il Marketplace** (Impostazioni → Marketplace):

1. Premi **Aggiungi dal collegamento** in alto a destra, incolla `https://github.com/metcrl/ha-eurotherm-smart365` e conferma.
2. Cerca "Eurotherm Smart365", aprila e premi **Installa** (versione 0.2.0b6 o più recente). Se Home Assistant chiede di riavviare, premi **Riavvia Home Assistant**; altrimenti si apre subito la configurazione: vai al passo 2 di "Configurazione".
3. Se hai già una beta, il Marketplace propone l'aggiornamento: premi **Aggiorna** e poi **Riavvia Home Assistant**.

**Con HACS:**

1. Menu ⋮ in alto a destra → **Repository personalizzati**.
2. Incolla `https://github.com/metcrl/ha-eurotherm-smart365`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca "Eurotherm Smart365", aprila e premi **Scarica** (versione 0.2.0b6 o più recente; se hai già una beta, HACS propone l'aggiornamento).
4. Riavvia Home Assistant.

## Configurazione

1. Impostazioni → Dispositivi e servizi → **Aggiungi integrazione** → Eurotherm Smart365.
2. Inserisci l'indirizzo IP del pannello (sul pannello: Impostazioni → Rete). Lascia porta e ID unità come sono.
3. Le stanze compaiono come "Stanza 1", "Stanza 2"… Confronta le temperature con l'app Smart365 per capire qual è quale.

## Cosa provare

Bastano dieci minuti, e anche solo il primo punto è già utile:

- Il numero di zone, moduli e stanze trovati corrisponde al tuo impianto? Le temperature sono uguali a quelle dell'app?
- Cambia la temperatura di una stanza e passa da Automatico a Riscaldamento/Raffrescamento: il pannello obbedisce?
- Spegni una stanza (Spento la mette in manuale a 5 °C, 35 °C d'estate) e riaccendila.
- Se ti va: cambia la modalità di una zona (A casa / Fuori casa / Spento) e torna indietro. Con la zona spenta, prova ad accendere una sua stanza: deve comparire un messaggio che dice di accendere prima la zona.

Se hai unità aria (VMC, deumidificatori) e il software del pannello 1.14 o successivo:

- Compare un dispositivo "Unità aria" per ogni unità? Le funzioni mostrate sono quelle che la tua unità ha davvero?
- Accendi e spegni il ricambio aria o la deumidificazione, e cambia la velocità: l'unità obbedisce? L'interruttore resta nella posizione giusta dopo 30 secondi, o compare un errore "il pannello ha rifiutato la modifica"?
- Le temperature dell'aria somigliano a quelle dell'app? D'inverno, l'aria esterna sotto zero è mostrata giusta?
- Nell'entità "Errore di comunicazione" dell'unità, l'attributo `served_rooms` corrisponde alle stanze che l'unità serve davvero?

Se le unità aria non compaiono ma il pannello ha il software 1.14, i dati diagnostici dicono perché: mandameli.

## Come mandarmi i dati

**Dati diagnostici** (i più utili): Impostazioni → Dispositivi e servizi → Eurotherm Smart365 → menu ⋮ accanto al pannello → **Scarica dati diagnostici** (in inglese *Download diagnostics*). È un file di testo con la configurazione trovata (anche `rev09`, cioè se usa i registri del software 1.14, e le unità aria trovate) e i valori grezzi dei registri del pannello. L'indirizzo IP e il numero di serie del pannello vengono tolti in automatico.

**Log** (solo se qualcosa non va): nella stessa pagina, menu ⋮ → **Abilita registrazione di debug** (*Enable debug logging*), ripeti l'operazione che non funziona, poi **Disabilita registrazione di debug**: il browser scarica il file di log.

Poi:

- se hai un account GitHub, apri una [segnalazione](https://github.com/metcrl/ha-eurotherm-smart365/issues/new/choose) e allega i file;
- altrimenti scrivimi in privato su Facebook, e ci accordiamo per i file.

Anche "funziona tutto, ho 3 zone e 9 stanze" è una segnalazione utile.

## Per chi sviluppa

Il codice è nel branch [`feat/v0.2-ha-2026.11`](https://github.com/metcrl/ha-eurotherm-smart365/tree/feat/v0.2-ha-2026.11), lo stesso proposto all'originale; le versioni in prova sono i tag `v0.2.0bN`. Questo branch `main` contiene ancora la versione originale e serve solo per la pagina e i controlli automatici settimanali.

Basata sul protocollo Modbus Eurotherm Rev.06 e Rev.09 (agosto 2026); la Rev.06 è condivisa nella [discussione del forum inDomus](https://github.com/indomus/forum/discussions/1439). Progetto non affiliato a Eurotherm.
