# <img src="custom_components/eurotherm_smart365/brand/icon.png" width="48" align="absmiddle" alt=""> Eurotherm Smart365 per Home Assistant

**Italiano** | [English](https://github.com/metcrl/ha-eurotherm-smart365/blob/main/README.en.md)

Porta in Home Assistant l'impianto Eurotherm SmartComfort 365: riscaldamento e raffrescamento a pavimento, ricambio aria (VMC) e deumidificatori. Ogni stanza diventa un termostato che vedi e comandi da Home Assistant. Si collega al pannello nella rete di casa, senza cloud e senza l'app.

## Cosa serve

- **Home Assistant 2026.11** o successivo (lo vedi in Impostazioni → Informazioni).
- Il pannello SmartComfort 365 con il **Modbus TCP attivo** (menu avanzato del pannello) e collegato alla stessa rete di Home Assistant.
- Per VMC e deumidificatori: software del pannello **1.14** o successivo. Con un software più vecchio funziona tutto il resto.

## Installazione

1. In Home Assistant apri **Impostazioni → Marketplace** (con HACS: menu ⋮ → **Repository personalizzati**, tipo **Integrazione**) e aggiungi questo indirizzo: `https://github.com/metcrl/ha-eurotherm-smart365`
2. Cerca **Eurotherm Smart365**, premi **Installa** e riavvia Home Assistant.
3. Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Eurotherm Smart365**.
4. Scrivi l'indirizzo IP del pannello (sul pannello: Impostazioni → Rete). Il resto lascialo com'è.

Le stanze compaiono come "Modulo 1 stanza 1", "Modulo 1 stanza 2"… Confronta le temperature con l'app Smart365 e dai a ognuna il suo nome.

**Non si collega?** Controlla che il Modbus sia attivo sul pannello e la porta (di solito 502). Conviene dare al pannello un indirizzo IP fisso dal router.

**Usi già l'integrazione originale di [`pls70`](https://github.com/pls70/ha-eurotherm-smart365)?** Rimuovila prima di installare questa: automazioni e dashboard continuano a funzionare.

## Cosa trovi

- **Stanze**: termostato (Automatico segue il programma del pannello, Riscaldamento/Raffrescamento tiene la temperatura che scegli, Spento), temperatura, umidità, batteria e avvisi di guasto o condensa.
- **Zone**: modalità (A casa, Fuori casa, Spento) e stagione (riscaldamento o raffrescamento).
- **Pannello e moduli**: temperatura esterna, temperatura dell'acqua di mandata, errori dei sensori.
- **VMC e deumidificatori** (software 1.14): accensione di ricambio aria, deumidificazione, integrazione e sanificazione, velocità, temperature e allarmi.

**Spento** su una stanza: il pannello non ha uno spento per la singola stanza, quindi l'integrazione la mette in manuale a 10 °C in riscaldamento, come fa il pannello con le stanze spente, e a 35 °C in raffrescamento. Quando la riaccendi riprende la temperatura che aveva, anche dopo un riavvio di Home Assistant; se non la conosce, ti chiede di impostarla.

Dopo aver aggiunto stanze o aggiornato il pannello, premi **Riscopri zone e stanze** sul dispositivo del pannello.

## Problemi e segnalazioni

Apri una [segnalazione](https://github.com/metcrl/ha-eurotherm-smart365/issues/new/choose) e allega i **dati diagnostici**: Impostazioni → Dispositivi e servizi → Eurotherm Smart365 → menu ⋮ → **Scarica dati diagnostici**. Il file non contiene l'indirizzo IP né il numero di serie del pannello.

Sono utili soprattutto i dati di chi ha **4 o più zone**: nessun impianto vero di quelle dimensioni è ancora stato provato.

Le novità di ogni versione sono nel [registro delle modifiche](CHANGELOG.md).

---

Nata dall'integrazione originale di [`pls70`](https://github.com/pls70/ha-eurotherm-smart365). Usa l'ultima versione del protocollo Modbus pubblicato da Eurotherm (Rev.09). Progetto non affiliato a Eurotherm.
