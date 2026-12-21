<img src="custom_components/eurotherm_smart365/brand/icon.png" width="96" align="right" alt="">

# Eurotherm Smart365 per Home Assistant

Porta in Home Assistant l'impianto radiante Eurotherm SmartComfort 365: ogni stanza diventa un termostato, e con il software del pannello 1.14 o successivo anche ricambio aria (VMC) e deumidificatori. Funziona in rete locale, senza cloud e senza l'account dell'app.

## Requisiti

| | Minimo | Dove lo vedi |
|---|---|---|
| **Home Assistant** | **2026.11** | Impostazioni → Informazioni |
| **Pannello SmartComfort 365** | qualsiasi software, con il **Modbus TCP attivo** | menu avanzato del pannello |
| **Unità aria e funzioni segnate *(1.14)*** | software del pannello **1.14.0** | dati diagnostici dell'integrazione: `rev09: true` |

- Con un software del pannello precedente al 1.14 funziona tutto il resto: stanze, zone, moduli, sensori.
- Per installarla serve il **Marketplace** di Home Assistant (dalla 2026.12) oppure **HACS** (con la 2026.11).
- Home Assistant e il pannello devono stare sulla stessa rete locale.

Con Home Assistant più vecchio della 2026.11 non si installa: resta sulla 0.1.1 dell'integrazione originale di [`pls70`](https://github.com/pls70/ha-eurotherm-smart365), da cui questa è nata.

Se usi l'integrazione originale, questa la sostituisce: rimuovi prima quella (dal Marketplace o da HACS), poi segui i passi qui sotto. Gli ID delle entità restano gli stessi, quindi automazioni e dashboard continuano a funzionare.

## Installazione

1. Aggiungi il repository `https://github.com/metcrl/ha-eurotherm-smart365`:
   - **con il Marketplace** (Impostazioni → Marketplace, presente in Home Assistant 2026.12): premi **Aggiungi dal collegamento** in alto a destra, incolla l'indirizzo e conferma;
   - **con HACS**: menu ⋮ → **Repository personalizzati**, incolla l'indirizzo e scegli il tipo **Integrazione**.
2. Cerca "Eurotherm Smart365", aprila e premi **Installa** (in HACS **Scarica**). Se Home Assistant chiede di riavviare, riavvialo.
3. Vai in Impostazioni → Dispositivi e servizi → **Aggiungi integrazione** → Eurotherm Smart365. Con il Marketplace, se non serve il riavvio, la configurazione si apre da sola subito dopo l'installazione.
4. Inserisci l'indirizzo IP del pannello (sul pannello: Impostazioni → Rete). Lascia porta e ID unità come sono.

Le stanze compaiono come "Modulo 1 stanza 1", "Modulo 1 stanza 2"…, numerate dentro ogni modulo. Confronta le temperature con l'app Smart365 e rinominale.

Con più pannelli, rinomina ciascuna voce dell'integrazione (per esempio "Smart365 piano terra"): il dispositivo del pannello prende quel nome al riavvio successivo.

Se non si collega: il Modbus va attivato nel menu avanzato del pannello, e lì controlla anche la porta (di solito 502). Conviene dare al pannello un IP fisso dal router.

## Software del pannello 1.14 e manuale Modbus Rev.09

Eurotherm ha pubblicato ad agosto 2026 la revisione 09 del manuale Modbus, valida per il software del pannello **1.14.0 o successivo**. Rispetto alle revisioni precedenti espone le **unità aria** (ricambio aria, deumidificazione, integrazione, sanificazione) e alcune impostazioni nuove di zona, modulo e stanza.

Non devi configurare niente: all'avvio l'integrazione controlla se il pannello risponde ai registri nuovi.

- **Software 1.14 o successivo:** compaiono le entità segnate qui sotto con *(1.14)*. Il boost ricambio aria di zona non c'è più, perché il manuale l'ha tolto: al suo posto si comandano direttamente le unità aria.
- **Software precedente:** l'integrazione funziona come prima. Al posto delle entità *(1.14)* c'è il boost ricambio aria di zona.

Per sapere cosa ha trovato l'integrazione, scarica i dati diagnostici (vedi in fondo): `rev09: true` vuol dire che usa i registri 1.14, `air_units` elenca le unità aria trovate.

Se dopo un aggiornamento del pannello le entità nuove non compaiono, premi **Riscopri zone e stanze** sul dispositivo del pannello.

## Cosa trovi

### Pannello
- **Temperatura esterna** usata dal pannello.
- **Ingresso temperatura esterna** (disattivato di default): passa al pannello una temperatura presa da Home Assistant, per esempio da una stazione meteo. Ogni valore vale un'ora, poi il pannello torna al suo valore predefinito: ripetilo da un'automazione almeno ogni ora.
- **Riscopri zone e stanze**: da premere dopo aver aggiunto stanze, moduli o unità aria, o dopo un aggiornamento del pannello.
- Per ogni modulo (collettore): **temperatura e setpoint di mandata**, **tipo di modulo** (con o senza valvola miscelatrice), **errore di comunicazione sensori** con l'elenco dei sensori che non rispondono, e *(1.14)* **richiesta energia**, cioè se il modulo sta chiamando caldaia o pompa di calore (uscita A13).

### Zona
- **Modalità** (A casa, Spento, Fuori casa; Vacanza si imposta solo dal pannello o dall'app) e **stagione** (riscaldamento o raffrescamento).
- *(1.14)* **Sospensione**: mette in pausa la zona e ne mostra lo stato.
- *(1.14)* **Soglia deumidificazione** (5-90 %): oltre questa umidità, in raffrescamento, la zona chiede di deumidificare.
- *(1.14)* **Offset integrazione riscaldamento e raffrescamento** (0-7 °C): lo scarto dalla temperatura voluta oltre il quale le unità aria intervengono in integrazione. Il manuale dà solo il nome del registro, quindi questo significato è dedotto. Soglia e offset sono attivi solo se c'è almeno un'unità aria.
- Software precedente al 1.14: **boost ricambio aria** (disattivato di default), che avvia le unità aria della zona per il tempo impostato nel menu Preferenze del pannello. Alcuni pannelli lo ignorano; in quel caso Home Assistant mostra un errore.

### Stanza
- Un **termostato**: Automatico segue il programma del pannello, Riscaldamento o Raffrescamento tiene la temperatura che scegli (da 5,5 a 34,5 °C), Spento la spegne.
- **Temperatura**, **temperatura obiettivo**, **umidità** e **punto di rugiada** (se il sensore misura l'umidità).
- **Modalità stanza**: quella attiva sul pannello, comprese Party, Early bird, Buonanotte e Manuale temporaneo, che si impostano solo dal pannello o dall'app.
- **Batteria**, **guasto sensore**, **condensa** e **umidità alta, raffrescamento bloccato**, che spiega perché d'estate una stanza non raffresca.
- *(1.14)* **Stanza più sfavorita** (diagnostico, disattivato di default): il registro "Worst room" che il pannello espone per ogni stanza. Eurotherm non ne documenta il significato: sugli impianti dei tester è acceso su al massimo una stanza per modulo, spesso non la più fredda e a volte su una stanza spenta.

Il pannello non permette di spegnere una singola stanza via Modbus, quindi Spento la mette in manuale a 5 °C in riscaldamento o a 35 °C in raffrescamento. Quando cambia la stagione, da Home Assistant, dal pannello o dall'app, le stanze spente restano spente. Quando le riaccendi in Riscaldamento o Raffrescamento torna la temperatura manuale che il pannello ricorda (anche per le stanze spente dal pannello) o l'ultima impostata; se nessuna è nota, 20 °C in riscaldamento e 25 °C in raffrescamento.

### Unità aria *(1.14)*
Ogni unità aria installata (VMC, deumidificatore, fino a 8) diventa un dispositivo "Unità aria N":

- Interruttori **ricambio aria**, **deumidificazione**, **integrazione** (caldo o freddo dall'aria) e **sanificazione**.
- **Velocità ventilatore** da 1 a 3.
- Temperature **ingresso acqua**, **uscita aria**, **aria esterna** e **aria di mandata**.
- **Stagione** in cui lavora l'unità.
- **Errore di comunicazione**: si accende se il pannello non sente più l'unità. Tra gli attributi, `served_rooms` elenca le stanze servite, con i nomi che hanno in Home Assistant.
- **Allarme**: si accende se l'unità segnala un allarme. I nove codici grezzi sono negli attributi; il loro significato è nel manuale dell'unità aria, non in quello del pannello.

Compaiono solo le funzioni e le sonde che l'unità ha davvero. Gli interruttori mostrano lo stato riportato dall'unità, non il comando inviato: dopo un comando lo stato può metterci fino a 30 secondi ad aggiornarsi.

## Segnalazioni

Le zone dalla 4 in poi non sono ancora state provate su un impianto vero: i riscontri di chi ha 4 o più zone sono i più utili. Anche "funziona tutto, ho 3 zone e 9 stanze" serve.

**Dati diagnostici** (i più utili): Impostazioni → Dispositivi e servizi → Eurotherm Smart365 → menu ⋮ → **Scarica dati diagnostici**. Contengono quello che l'integrazione ha trovato e i valori grezzi dei registri del pannello. L'indirizzo IP e il numero di serie vengono tolti in automatico.

**Log** (solo se qualcosa non va): nella stessa pagina, menu ⋮ → **Abilita registrazione di debug**, ripeti l'operazione che non funziona, poi **Disabilita registrazione di debug**: il browser scarica il file.

Poi apri una [segnalazione](https://github.com/metcrl/ha-eurotherm-smart365/issues/new/choose) e allega i file.

Il manuale dà due indirizzi diversi per le zone dalla 4 in poi: l'integrazione li prova entrambi. Se una zona non risponde a nessuno dei due, in Impostazioni → Riparazioni compare un avviso che chiede di mandare i dati diagnostici.

Le novità di ogni versione sono in [CHANGELOG.md](CHANGELOG.md); le versioni pubblicate sono nelle [release](https://github.com/metcrl/ha-eurotherm-smart365/releases).

Basata sul protocollo Modbus Eurotherm Rev.06 (2023) e Rev.09 (agosto 2026); la Rev.06 è condivisa nella [discussione del forum inDomus](https://github.com/indomus/forum/discussions/1439). Progetto non affiliato a Eurotherm.
