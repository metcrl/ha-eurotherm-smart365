# Eurotherm Smart365 per Home Assistant — versione in prova

Integrazione per l'impianto radiante **Eurotherm SmartComfort 365**: ogni stanza diventa un termostato in Home Assistant. Funziona in rete locale (Modbus TCP), senza cloud e senza l'account dell'app.

Questa fork aggiorna l'integrazione originale di [pls70](https://github.com/pls70/ha-eurotherm-smart365) per Home Assistant 2026.11 e successivi, con molte correzioni (vedi il [CHANGELOG](https://github.com/metcrl/ha-eurotherm-smart365/blob/feat/v0.2-ha-2026.11/CHANGELOG.md)). Le modifiche sono proposte anche all'originale, ma nel frattempo cerco chi ha un SmartComfort 365 e può provarla: i test automatici girano su un pannello simulato, e alcune cose si verificano solo su impianti veri (in particolare quelli con 5 o più zone).

## Cosa serve

- Home Assistant **2026.11 o successivo** (Impostazioni → Informazioni).
- [HACS](https://hacs.xyz) installato.
- Il Modbus attivo sul pannello: menu avanzato del pannello, porta di solito 502. Conviene dare al pannello un IP fisso dal router.

Se usi già l'integrazione originale, questa la sostituisce: rimuovi prima l'altra da HACS, poi segui i passi qui sotto.

## Installazione

1. In HACS apri il menu ⋮ in alto a destra → **Repository personalizzati**.
2. Incolla `https://github.com/metcrl/ha-eurotherm-smart365`, tipo **Integrazione**, poi **Aggiungi**.
3. Cerca "Eurotherm Smart365", aprila e premi **Scarica** (versione 0.2.0b1 o più recente).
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
- Se ti va: cambia la modalità di una zona (A casa / Fuori casa / Spento) e torna indietro.

## Come mandarmi i dati

**Dati diagnostici** (i più utili): Impostazioni → Dispositivi e servizi → Eurotherm Smart365 → menu ⋮ accanto al pannello → **Scarica dati diagnostici** (in inglese *Download diagnostics*). È un file di testo con la configurazione trovata e i valori grezzi dei registri del pannello. L'indirizzo IP viene tolto in automatico; contiene il numero di serie del pannello.

**Log** (solo se qualcosa non va): nella stessa pagina, menu ⋮ → **Abilita registrazione di debug** (*Enable debug logging*), ripeti l'operazione che non funziona, poi **Disabilita registrazione di debug**: il browser scarica il file di log.

Poi:

- se hai un account GitHub, apri una [segnalazione](https://github.com/metcrl/ha-eurotherm-smart365/issues/new/choose) e allega i file;
- altrimenti scrivimi in privato su Facebook o nella [discussione inDomus](https://github.com/indomus/forum/discussions/1439), e ci accordiamo per i file.

Anche "funziona tutto, ho 3 zone e 9 stanze" è una segnalazione utile.

## Per chi sviluppa

Il codice aggiornato è nel branch [`feat/v0.2-ha-2026.11`](https://github.com/metcrl/ha-eurotherm-smart365/tree/feat/v0.2-ha-2026.11); questo branch `main` contiene ancora la versione originale e serve solo per la pagina e i controlli automatici settimanali.

Basata sul protocollo Modbus Eurotherm Rev.06, condiviso nella [discussione del forum inDomus](https://github.com/indomus/forum/discussions/1439). Progetto non affiliato a Eurotherm.
