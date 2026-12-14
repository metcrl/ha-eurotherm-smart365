<img src="https://raw.githubusercontent.com/metcrl/ha-eurotherm-smart365/feat/v0.2-ha-2026.11/custom_components/eurotherm_smart365/brand/icon.png" width="96" align="right" alt="">

# Eurotherm Smart365 per Home Assistant

Integrazione per l'impianto radiante **Eurotherm SmartComfort 365**: ogni stanza diventa un termostato in Home Assistant e, con il software del pannello 1.14 o successivo, anche ricambio aria (VMC) e deumidificatori. Funziona in rete locale (Modbus TCP), senza cloud e senza l'account dell'app.

**Versione attuale: [0.2.0](https://github.com/metcrl/ha-eurotherm-smart365/releases/tag/v0.2.0)**, la prima stabile della serie 0.2. Aggiorna l'integrazione originale di [`pls70`](https://github.com/pls70/ha-eurotherm-smart365) per Home Assistant 2026.11 e successivi, con molte correzioni e funzioni nuove: tutte le modifiche nel [CHANGELOG](https://github.com/metcrl/ha-eurotherm-smart365/blob/v0.2.0/CHANGELOG.md), l'elenco completo delle entità nel [README della versione](https://github.com/metcrl/ha-eurotherm-smart365/blob/v0.2.0/README.md#cosa-trovi).

## Requisiti

| | Minimo | Dove lo vedi |
|---|---|---|
| **Home Assistant** | **2026.11** | Impostazioni → Informazioni |
| **Pannello SmartComfort 365** | qualsiasi software, con il **Modbus TCP attivo** | menu avanzato del pannello (porta di solito 502) |
| **Unità aria e funzioni della Rev.09** | software del pannello **1.14.0** | dati diagnostici dell'integrazione: `rev09: true` |

- Con un software del pannello precedente al 1.14 funziona tutto il resto: stanze, zone, moduli, sensori.
- Per installarla serve il **Marketplace** di Home Assistant (dalla 2026.12) oppure [HACS](https://hacs.xyz) (con la 2026.11).
- Home Assistant e il pannello devono stare sulla stessa rete locale. Conviene dare al pannello un IP fisso dal router.

Con Home Assistant più vecchio della 2026.11 la 0.2.0 non si installa: resta sulla 0.1.1 dell'integrazione originale.

Se usi l'integrazione originale di `pls70`, questa la sostituisce: rimuovila prima (dal Marketplace o da HACS), poi segui i passi qui sotto. Gli ID delle entità restano gli stessi, quindi automazioni e dashboard continuano a funzionare.

## Installazione

**Con il Marketplace** (Impostazioni → Marketplace):

1. Premi **Aggiungi dal collegamento** in alto a destra, incolla `https://github.com/metcrl/ha-eurotherm-smart365` e conferma.
2. Cerca "Eurotherm Smart365", aprila e premi **Installa** (versione 0.2.0). Se Home Assistant chiede di riavviare, premi **Riavvia Home Assistant**; altrimenti si apre subito la configurazione: vai al passo 2 di "Configurazione".
3. Se hai già una versione precedente, il Marketplace propone l'aggiornamento: premi **Aggiorna** e poi **Riavvia Home Assistant**.

**Con HACS:**

1. Menu ⋮ in alto a destra → **Repository personalizzati**.
2. Incolla `https://github.com/metcrl/ha-eurotherm-smart365`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca "Eurotherm Smart365", aprila e premi **Scarica** (versione 0.2.0; se hai già una versione precedente, HACS propone l'aggiornamento).
4. Riavvia Home Assistant.

## Configurazione

1. Impostazioni → Dispositivi e servizi → **Aggiungi integrazione** → Eurotherm Smart365.
2. Inserisci l'indirizzo IP del pannello (sul pannello: Impostazioni → Rete). Lascia porta e ID unità come sono.
3. Le stanze compaiono come "Stanza 1", "Stanza 2"… Confronta le temperature con l'app Smart365 per capire qual è quale, e rinominale.

Se non si collega: controlla che il Modbus sia attivo nel menu avanzato del pannello e che la porta sia quella indicata lì.

## Segnalazioni

Le unità aria e le zone dalla 4 in poi sono state provate su un pannello simulato costruito dal manuale, non ancora su impianti veri: i riscontri di chi ha 4 o più zone, o unità aria e il software 1.14, sono i più utili. Anche "funziona tutto, ho 3 zone e 9 stanze" serve.

**Dati diagnostici** (i più utili): Impostazioni → Dispositivi e servizi → Eurotherm Smart365 → menu ⋮ accanto al pannello → **Scarica dati diagnostici**. È un file di testo con la configurazione trovata e i valori grezzi dei registri del pannello; l'indirizzo IP e il numero di serie vengono tolti in automatico.

**Log** (solo se qualcosa non va): nella stessa pagina, menu ⋮ → **Abilita registrazione di debug**, ripeti l'operazione che non funziona, poi **Disabilita registrazione di debug**: il browser scarica il file di log.

Poi apri una [segnalazione](https://github.com/metcrl/ha-eurotherm-smart365/issues/new/choose) e allega i file, oppure scrivimi in privato su Facebook.

## Per chi sviluppa

Il codice è nel branch [`feat/v0.2-ha-2026.11`](https://github.com/metcrl/ha-eurotherm-smart365/tree/feat/v0.2-ha-2026.11), lo stesso proposto all'originale; le versioni pubblicate sono i tag `vX.Y.Z`. Questo branch `main` serve solo per questa pagina e per i controlli automatici settimanali.

Basata sul protocollo Modbus Eurotherm Rev.06 e Rev.09 (agosto 2026); la Rev.06 è condivisa nella [discussione del forum inDomus](https://github.com/indomus/forum/discussions/1439). Progetto non affiliato a Eurotherm.
