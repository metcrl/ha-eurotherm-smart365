# Eurotherm Smart365 per Home Assistant

Collega a Home Assistant il riscaldamento e raffrescamento radiante Eurotherm SmartComfort 365. Ogni stanza diventa un termostato che puoi usare dalla dashboard, dalle automazioni e dagli assistenti vocali.

L'integrazione parla direttamente con il pannello touch dentro casa, attraverso la rete locale (protocollo Modbus TCP). Non usa il cloud e non chiede le credenziali dell'app Smart365.

## Prima di iniziare

Ti servono:

- **Home Assistant 2026.11 o successivo.** Le versioni precedenti non sono supportate. Trovi la tua versione in Impostazioni → Informazioni; se è più vecchia, aggiorna prima Home Assistant.
- HACS, il negozio delle integrazioni non ufficiali. Se non lo hai, segui la guida su [hacs.xyz](https://hacs.xyz/docs/use/).
- Il pannello SmartComfort 365 collegato alla stessa rete di Home Assistant, con il Modbus attivo. Il Modbus si attiva nel menu avanzato del pannello; se non sai come fare, chiedi all'installatore.
- L'indirizzo IP del pannello. Lo trovi sul pannello in Impostazioni → Rete. Conviene renderlo fisso con una riserva DHCP sul router, altrimenti dopo un riavvio del router il pannello può cambiare indirizzo e Home Assistant non lo trova più.

## Installazione

1. Apri HACS, premi il menu ⋮ in alto a destra e scegli **Repository personalizzati**.
2. Incolla `https://github.com/pls70/ha-eurotherm-smart365`, scegli il tipo **Integrazione** e premi Aggiungi.
3. Cerca "Eurotherm Smart365" in HACS, premi Scarica e poi riavvia Home Assistant.
4. Vai in Impostazioni → Dispositivi e servizi, premi **Aggiungi integrazione** e cerca "Eurotherm Smart365".
5. Scrivi l'indirizzo IP del pannello. Lascia la porta a 502 e l'ID unità a 1, a meno che qualcuno li abbia cambiati sul pannello.

Dopo pochi secondi l'integrazione trova da sola zone, moduli e stanze.

Senza HACS puoi copiare a mano la cartella `custom_components/eurotherm_smart365` nella cartella `custom_components` della configurazione di Home Assistant, riavviare e proseguire dal punto 4.

### Dare il nome alle stanze

Il pannello non comunica i nomi delle stanze, quindi le trovi come "Stanza 1", "Stanza 2" e così via. Per capire quale è quale, confronta le temperature con quelle dell'app Smart365, poi rinomina ogni stanza dalla sua pagina in Impostazioni → Dispositivi e servizi.

## Cosa trovi in Home Assistant

### Un termostato per ogni stanza

Mostra temperatura attuale, temperatura obiettivo e umidità, se il sensore la misura. Ha tre modalità:

- **Automatico** segue il programma settimanale impostato sul pannello.
- **Riscaldamento** o **Raffrescamento**, secondo la stagione, è la modalità manuale: la stanza tiene la temperatura che scegli. Se cambi la temperatura mentre la stanza è in automatico, passa da sola in manuale. Per tornare al programma scegli di nuovo Automatico.
- **Spento** spegne la stanza (vedi i limiti più sotto per come funziona).

### Per ogni zona

- **Modalità**: A casa, Spento, Fuori casa. Vacanza si vede ma si imposta solo dal pannello o dall'app.
- **Stagione**: Riscaldamento o Raffrescamento.
- **Boost ricambio aria**, disattivato di default: serve solo se hai un'unità di trattamento aria.

### Sensori

- Temperatura esterna.
- Per ogni stanza: temperatura obiettivo, punto di rugiada, batteria scarica, guasto sensore e condensa.
- Per ogni modulo: temperatura e setpoint di mandata (se il modulo ha la sonda) ed errore di comunicazione dei sensori, con l'elenco dei sensori che non rispondono.

### Comandi in più

- **Riscopri zone e stanze**: premilo dopo aver aggiunto stanze o moduli all'impianto.
- **Ingresso temperatura esterna**, disattivato di default: manda al pannello una temperatura esterna presa da Home Assistant, per esempio da una stazione meteo. Il pannello la usa per un'ora e poi torna alla sua, quindi va reinviata almeno ogni ora con un'automazione.

## Se qualcosa non va

**Non riesco a collegarmi al pannello.** Controlla che l'IP sia giusto. Controlla che il Modbus sia attivo nel menu avanzato del pannello e quale porta usa: di solito è 502, ma sul forum c'è almeno un pannello configurato sulla 599.

**Una stanza o una zona risulta non disponibile.** Il pannello non ha risposto per quella parte dell'impianto. Le altre stanze continuano a funzionare. Se dura, controlla nel registro di Home Assistant (Impostazioni → Sistema → Registri) i messaggi di Eurotherm Smart365.

**Compare un errore quando cambio qualcosa.** Il pannello non ha risposto, oppure ha ricevuto il comando ma non l'ha applicato. Succede, per esempio, con il boost aria dopo l'aggiornamento 2024 dell'app. Prova a fare la stessa modifica dal pannello: se non funziona nemmeno lì, il limite è del pannello.

**Ho aggiunto una stanza e non la vedo.** Premi Riscopri zone e stanze.

## Limiti noti

- Lo spegnimento di una singola stanza è simulato. Il pannello permette di spegnere solo un'intera zona, quindi Spento mette la stanza in manuale a 5 °C in riscaldamento o a 35 °C in raffrescamento. Quando la riaccendi torna l'ultima temperatura manuale, oppure 20 °C o 25 °C se Home Assistant è stato riavviato nel frattempo. Se la stagione cambia, le stanze spente restano spente; un cambio di stagione fatto mentre Home Assistant era spento però non viene visto.
- Il pannello non dice se una stanza sta chiamando calore in quel momento.
- L'orologio del pannello non è gestito: il manuale non spiega come è scritto l'anno.
- La modalità vacanza si imposta solo dal pannello o dall'app.
- Le zone 4 e 5 non sono state provate su un impianto vero. Il manuale le mette a indirizzi diversi da quelli che darebbe la sua formula; l'integrazione usa la formula e scrive un avviso nel registro se non coincide.

Le novità rispetto alla versione originale sono in [CHANGELOG.md](CHANGELOG.md).

## Per sviluppatori

Mappa dei registri: *SmartComfort 365 – Modbus interface for home automation*, Rev.06 del 29/08/2023 (Eurotherm). Gli indirizzi usati sono gli stessi della Rev.05.

I test girano con il pacchetto ufficiale [`pytest-homeassistant`](https://github.com/home-assistant/core/tree/dev/packages/pytest-homeassistant) su Linux con Python 3.14:

```
pip install pytest-homeassistant
pytest
```

I test usano un pannello simulato costruito leggendo il manuale. Per provarli sui registri del tuo impianto:

```
python tests/dump_panel.py <IP del pannello>
```

Il comando salva i registri in `tests/fixtures/real_panel.json` e il test `test_real_panel_dump` li usa. Il file contiene il numero di serie del pannello: controllalo prima di pubblicarlo.

Progetto non affiliato a Eurotherm.
