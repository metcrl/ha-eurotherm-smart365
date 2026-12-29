# Modifiche

**Italiano** | [English](CHANGELOG.en.md)

## 0.2.7 (29 dicembre 2026)

- Non compare più una stanza inesistente, con temperatura a 0 °C, quando il pannello lascia un tipo di sensore in un posto vuoto del modulo. In quel caso potevano risultare sbagliate anche le stanze servite dalle unità aria. Se hai già una stanza così, dopo l'aggiornamento puoi eliminare il suo dispositivo da Home Assistant. Segnalato da un tester con un pannello vero.
- Precisazione sulla 0.2.6: passando ad Automatico, alcuni pannelli impostano da soli la temperatura manuale a 20 °C. In quel caso non resta quella di prima, ma nemmeno i 10 °C dello spento.

## 0.2.6 (29 dicembre 2026)

- Riportando in Automatico una stanza spenta da Home Assistant, il pannello riprende anche la temperatura manuale di prima. Prima gli restavano i 10 °C dello spento, e scegliendo poi Manuale dal pannello la stanza si raffreddava.
- Se cambi la temperatura dal pannello e subito dopo spegni la stanza da Home Assistant, alla riaccensione torna quella nuova. Prima poteva tornare quella vecchia.
- **Spenta da** dice Home Assistant solo per le stanze spente davvero da lì. Una stanza messa a 10 °C dal pannello risulta spenta dal pannello. Le stanze spente da Home Assistant prima della 0.2.5 risultano spente dal pannello finché non le riaccendi.
- Il modello dei dispositivi è in inglese (Zone, Room, Air unit) per tutte le lingue. I nomi non cambiano.

## 0.2.5 (29 dicembre 2026)

- Al cambio di stagione l'integrazione sposta solo le stanze spente da Home Assistant. Prima spostava qualsiasi stanza in manuale a 10 o 35 °C, anche se quella temperatura l'avevi scelta tu dal pannello o dall'app.
- La temperatura che una stanza aveva prima dello spento resta memorizzata anche se Home Assistant si riavvia, ed è quella che torna quando la riaccendi. Vale anche per le stanze che seguivano il programma.
- Se quella temperatura non si conosce, Home Assistant chiede di impostarne una invece di mettere 20 °C (25 °C in raffrescamento).
- **Per chi aggiorna con stanze già spente da Home Assistant**: restano spente, ma la prima volta vanno riaccese scegliendo una temperatura. Se la stagione cambia prima, controllale a mano.

## 0.2.4 (22 dicembre 2026)

- Se il pannello non risponde per un solo ciclo (30 secondi), le entità restano con gli ultimi valori invece di diventare non disponibili. Diventano non disponibili solo se fallisce anche il ciclo dopo. Un pannello di un tester lo faceva una ventina di volte a settimana, di sera e di notte.
- Il termostato di ogni stanza ha un nuovo attributo, **Spenta da**: dice se la stanza è spenta perché è spenta la sua zona, perché l'hai spenta dal pannello o perché l'hai spenta da Home Assistant. Serve per distinguere i casi nelle automazioni.
- Riaccendendo in Riscaldamento o Raffrescamento una stanza spenta da Home Assistant, torna la temperatura manuale che aveva prima, anche se era stata scelta dal pannello. Prima in quel caso tornava a 20 °C (25 °C in raffrescamento). Dopo un riavvio di Home Assistant valgono ancora 20 e 25 °C.
- La temperatura manuale ricordata è separata per stagione: i 27 °C scelti d'estate non vengono più proposti d'inverno.
- Se il pannello cambia porta o ID Modbus, basta aggiungerlo di nuovo con i dati nuovi: la voce esistente si aggiorna. Prima si aggiornava solo l'indirizzo IP.
- Un indirizzo IP scritto male (per esempio con due punti di fila) dà "impossibile collegarsi" invece di un errore sconosciuto.
- Ricaricando l'integrazione durante una lettura non può più restare aperta una seconda connessione verso il pannello.
- Meno lavoro per Home Assistant: se nessun valore è cambiato, le entità non vengono ricalcolate.

## 0.2.3 (21 dicembre 2026)

- **Spento** su una stanza non funzionava in riscaldamento: l'integrazione scriveva 5 °C, il pannello li rifiuta e tiene 10 °C, e Home Assistant dava errore lasciando la stanza in manuale. Ora lo spento è a 10 °C, la temperatura che il pannello stesso usa per le stanze spente. Il termostato accetta da 10,5 a 34,5 °C. Segnalato da un tester con un pannello vero.
- Quando una stanza passa in manuale, Home Assistant mostra subito la temperatura scelta, invece della vecchia per circa 30 secondi.

## 0.2.2 (21 dicembre 2026)

- Con Home Assistant in inglese, la finestra di configurazione chiama il primo campo "IP address" invece di "Host", come in italiano.
- README più breve e semplice, con VMC e deumidificatori nella descrizione.
- Il repository non è più un fork dell'integrazione originale: compare nella ricerca di GitHub. L'indirizzo non cambia.

## 0.2.1 (21 dicembre 2026)

- Le stanze si chiamano "Modulo 1 stanza 1", "Modulo 2 stanza 1"… invece di "Stanza 1", "Stanza 9"…: la numerazione riparte da 1 in ogni modulo, senza buchi. Le stanze già rinominate e gli ID delle entità esistenti non cambiano.
- Il dispositivo del pannello prende il nome della voce dell'integrazione: con due pannelli basta rinominare le voci per distinguerli.
- La temperatura di uscita aria delle unità aria risulta sconosciuta quando il pannello manda 0: le unità senza quella sonda mandano 0 invece del valore "non disponibile".
- Unità aria: corretto l'elenco `served_rooms` delle stanze servite. I pannelli reali mettono tutte le stanze nella seconda mappa, non dividono le stanze tra le due mappe come lasciava intendere il manuale. Ora l'elenco riporta i nomi delle stanze in Home Assistant (per esempio "Modulo 2 stanza 1", o il nome che le hai dato) invece del numero progressivo del pannello, che non corrispondeva ai nomi.
- Offset di integrazione riscaldamento e raffrescamento: il limite passa da 0,7 a 7 °C. Il manuale si poteva leggere come 0-0,7 °C, ma tutti i pannelli dei tester hanno 7,0 °C in riscaldamento, che prima risultava fuori scala e non si poteva reimpostare.
- Una stanza spenta dal pannello, riaccesa da Home Assistant in Riscaldamento, prendeva come temperatura manuale i 10 °C che il pannello usa per le stanze spente, quindi restava di fatto spenta. Ora riprende la temperatura manuale che il pannello ricorda.
- Corretta la descrizione di "Stanza più sfavorita": non è la stanza più lontana dal comfort. Il manuale Modbus non dice cosa indichi e sugli impianti dei tester è acceso su al massimo una stanza per modulo, spesso non la più fredda e a volte su una stanza spenta.

## 0.2.0 (14 dicembre 2026)

Questa versione richiede **Home Assistant 2026.11** o successivo; la 0.1.1 funzionava dalla 2025.1. Funziona con qualsiasi software del pannello; le unità aria e le altre funzioni della Rev.09 richiedono il software del pannello **1.14.0** o successivo.

### Cosa cambia per chi la usa

- Il pulsante "Scarica dati diagnostici" della pagina dell'integrazione restituisce la configurazione trovata e i valori grezzi dei registri del pannello, senza l'indirizzo IP e il numero di serie. Serve per segnalare problemi.
- Le stanze si possono spegnere da Home Assistant. Il pannello non permette di spegnere una singola stanza via Modbus, quindi `Spento` mette la stanza in manuale a 5 °C in riscaldamento o a 35 °C in raffrescamento. Quando la riaccendi torna l'ultima temperatura manuale; se non è nota, 20 °C in riscaldamento e 25 °C in raffrescamento.
- Quando cambia la stagione, le stanze spente restano spente: la temperatura passa da 5 °C a 35 °C, o il contrario. Funziona se la stagione cambia da Home Assistant, dal pannello o dall'app, anche mentre Home Assistant è spento.
- Se il pannello ignora una modifica, Home Assistant mostra un errore invece di far finta che sia andata a buon fine. Gli utenti lo hanno segnalato per lo spegnimento di zona e per il boost aria dopo l'aggiornamento 2024 dell'app.
- Accendere una stanza mentre la sua zona è spenta dà un errore che lo spiega, invece di non fare niente.
- Dopo ogni comando l'integrazione rilegge subito il pannello, così un comando dato subito dopo un altro (accendere la zona, poi la stanza) vede l'effetto del primo. Un comando su più stanze insieme, come "spegni tutto", fa una sola rilettura per tutte.
- Con Home Assistant in un'altra lingua i dispositivi si chiamano Zone, Room e Air unit invece di Zona, Stanza e Unità aria. In italiano non cambia niente, e gli ID delle entità già create restano quelli.
- Il manuale dà due indirizzi diversi per le zone dalla 4 in poi: l'integrazione li prova entrambi e usa quello in cui il registro Zone ID coincide. Se una zona non risponde a nessuno dei due, in Impostazioni → Riparazioni compare un avviso che chiede di mandare i dati diagnostici.
- Se una zona, un modulo o una stanza non risponde, diventa non disponibile solo quella. Prima si bloccava l'intera integrazione.
- I dispositivi di stanze o zone che il pannello non ha più si possono eliminare da Home Assistant.
- Se il pannello manda una risposta Modbus incompleta, l'integrazione riapre la connessione e ripete la richiesta. Prima la connessione poteva restare sfasata.

### Entità nuove

- Errore comunicazione sensori, uno per modulo, con l'elenco dei sensori che non rispondono.
- Ingresso temperatura esterna, disattivato di default: passa al pannello una temperatura esterna presa da Home Assistant. Scrive nel registro 57 e mostra il 58, la temperatura che il pannello sta usando. Nella beta 0.2.0b2 scriveva per errore nel 58, che è in sola lettura.
- Pulsante Riscopri zone e stanze: ricarica l'integrazione dopo aver aggiunto stanze o moduli.
- Umidità alta, raffrescamento bloccato, per ogni stanza con sensore di umidità: spiega perché d'estate una stanza non raffresca.
- Modalità stanza, per ogni stanza: la modalità attiva sul pannello, comprese Party, Early bird, Buonanotte e Manuale temporaneo, che si impostano solo dal pannello o dall'app. Prima era solo un attributo del termostato.
- Tipo modulo, diagnostico: dice se il modulo ha la valvola miscelatrice.
- Icone per modalità zona, stagione, boost aria e sensori di mandata e rugiada.

### Unità aria e software del pannello 1.14

La Rev.09 del manuale (1 agosto 2026, software del pannello 1.14.0 o successivo) espone le unità aria. All'avvio l'integrazione controlla se il pannello ha i registri nuovi; i pannelli con software precedente restano come prima.

- Un dispositivo per ogni unità aria (VMC, deumidificatore), fino a 8: interruttori ricambio aria, deumidificazione, integrazione e sanificazione, selettore velocità ventilatore (1-3), temperature ingresso acqua, uscita aria, aria esterna e aria di mandata, stagione, errore di comunicazione e allarme. Lo stato viene dal registro di ritorno dell'unità, il comando va al registro di comando. Le funzioni e le sonde che l'unità non ha (valore 32767) non creano entità.
- Per ogni zona: interruttore Sospensione, soglia di deumidificazione in raffrescamento (5-90 %), offset di integrazione in riscaldamento e raffrescamento (0-0,7 °C). Soglia e offset sono attivi solo se c'è almeno un'unità aria.
- Per ogni modulo: Richiesta energia, cioè l'uscita A13 che chiama caldaia o pompa di calore.
- Per ogni stanza: Stanza più sfavorita, diagnostico e disattivato di default.
- Il boost ricambio aria di zona non esiste più nella Rev.09: sui pannelli 1.14 lo sostituiscono i comandi delle unità aria.

### Correzioni

- Il termostato accetta temperature da 5,5 a 34,5 °C. 5 e 35 °C sono le temperature usate per lo spegnimento: chi le impostava a mano si ritrovava la stanza spenta al primo aggiornamento.
- Un blocco di registri che non risponde (una zona, un'unità aria spenta) viene segnalato nel log una sola volta, non ogni 30 secondi.
- I registri della Rev.09 si usano solo se rispondono quelli di zona, modulo e stanza: un software del pannello che ne avesse solo una parte non rende più non disponibili tutte le stanze.

### Configurazione

- L'integrazione ha un'icona, che compare nella pagina delle integrazioni e nel Marketplace.
- Il README spiega l'installazione sia con il Marketplace di Home Assistant (presente nella 2026.12) sia con HACS.
- Il campo Porta spiega cosa controllare se 502 non funziona: sul forum c'è un pannello configurato sulla 599.

### Protocollo

- L'integrazione segue la Rev.06 e la Rev.09 (1/08/2026, vedi sopra) del manuale Eurotherm *SmartComfort 365 Modbus interface for home automation* (29/08/2023), condivisa nella [discussione del forum inDomus](https://github.com/indomus/forum/discussions/1439). La 0.1.1 era scritta sulla Rev.05 (21/02/2022).
- Tra la Rev.05 e la Rev.06, tutti i registri usati hanno lo stesso indirizzo e lo stesso significato. La Rev.06 aggiunge una tabella per ogni zona e per ogni modulo, dove la Rev.05 dava solo la regola dell'offset.
- Quelle tabelle, dalla zona 4 alla 8, non rispettano l'offset di 130 (480, 510, 640, 770, 900 invece di 490, 620, 750, 880, 1010). Anche la Rev.09 ripete sia le tabelle sia la regola. All'avvio l'integrazione prova prima l'offset, poi la tabella, e tiene l'indirizzo in cui il registro Zone ID coincide con la zona.
- La Rev.09 (1/08/2026) conferma il seriale nei registri 50 e 51 e dichiara gli indirizzi a base zero. Porta il massimo a 6 zone e 6 moduli e aggiunge i registri descritti sopra.

### Per sviluppatori

- Il codice usa solo le API di Home Assistant 2026.11: proprietà `native_*` del termostato e `via_device_id` per collegare i dispositivi. Le vecchie verranno rimosse in 2027.8 e 2027.11.
- I test usano il pacchetto ufficiale `pytest-homeassistant`, che ha sostituito `pytest-homeassistant-custom-component`. La CI li esegue con Python 3.14 sulla versione minima (2026.11.0) e sull'ultima.
- I test falliscono se Home Assistant segnala che l'integrazione usa un'API deprecata: HA lo scrive solo nel log, quindi prima passavano lo stesso. La CI pubblica il riepilogo di pytest e la versione di HA come annotazione.
- I dati diagnostici scaricabili da Home Assistant contengono i registri del pannello, comprese le tabelle zona della Rev.06, le unità aria e i registri nuovi della Rev.09. Se si salva la parte `registers` in `tests/fixtures/real_panel.json`, i test girano sui dati di un pannello vero.
- `tests/test_full_panel.py` simula un pannello completo costruito dalla mappa registri della Rev.09: 6 zone (con entrambi gli indirizzi possibili), 48 stanze e 8 posti per unità aria. Come un pannello vero rifiuta le scritture sui registri in sola lettura e i valori fuori dai limiti del manuale, e i registri di stato seguono i comandi.

## 0.1.1

Versione originale di [pls70](https://github.com/pls70/ha-eurotherm-smart365).
