# Eurotherm Smart365 per Home Assistant

Integrazione custom (installabile da HACS) per il sistema radiante **Eurotherm SmartComfort 365**.
Comunica **in locale** con il pannello touch tramite **Modbus TCP** (porta 502): niente cloud, niente credenziali dell'app.

## Cosa crea

- **Un termostato per ogni stanza**, trovata in automatico: temperatura attuale, umidità (se il sensore la misura) e temperatura obiettivo.
  - `Automatico` segue il programma settimanale del pannello.
  - `Riscaldamento`/`Raffrescamento` corrisponde alla modalità **manuale**: cambiando la temperatura da Home Assistant la stanza passa in manuale. Per tornare al programma scegli di nuovo `Automatico`.
- **Per ogni zona**: modalità (A casa / Spento / Fuori casa; Vacanza è solo in lettura), stagione (Riscaldamento / Raffrescamento) e boost ricambio aria (disattivato di default, serve solo con unità aria).
- **Sensori**: temperatura esterna, temperatura e setpoint di mandata dei moduli, temperatura obiettivo, punto di rugiada, batteria scarica, guasto sensore, condensa, errore di comunicazione dei sensori di ogni modulo (con l'elenco dei sensori coinvolti).
- **Ingresso temperatura esterna** (numero, disattivato di default): scrive il registro 58. Il pannello usa il valore per 1 ora, poi torna al default: ripeti la scrittura da un'automazione almeno ogni ora.
- **Pulsante «Riscopri zone e stanze»**: ricarica l'integrazione dopo aver aggiunto stanze o moduli.

Le stanze si chiamano "Stanza 1", "Stanza 2"… nell'ordine del modulo: rinominale dalla pagina del dispositivo in Home Assistant confrontando le temperature con l'app Smart365.

## Installazione

Richiede **Home Assistant 2026.11** o successivo.

1. In HACS: menu ⋮ → **Repository personalizzati** → URL `https://github.com/pls70/ha-eurotherm-smart365`, tipo **Integrazione**.
2. Cerca "Eurotherm Smart365", installa e riavvia Home Assistant.
3. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Eurotherm Smart365** e inserisci l'IP del pannello (lo trovi sul pannello in Impostazioni → Rete).

Consiglio: assegna al pannello un IP fisso (riserva DHCP sul router).

## Limiti noti

- Il protocollo Modbus non espone se una stanza sta "chiamando calore".
- Lo spegnimento vero è per zona (selettore *Modalità*). Per la singola stanza `Spento` è **emulato**: modalità manuale a 5 °C (riscaldamento) o 35 °C (raffrescamento). Uscendo da `Spento` torna l'ultima temperatura manuale (20/25 °C se non è nota, ad esempio dopo un riavvio). Quando cambia la stagione (da Home Assistant, dal pannello o dall'app) le stanze spente vengono portate al nuovo valore; un cambio avvenuto mentre Home Assistant era spento non viene visto.
- Se il pannello ignora una scrittura (segnalato dagli utenti per lo spegnimento di zona e per il boost aria dopo l'aggiornamento 2024 dell'app) Home Assistant mostra un errore invece di far finta di niente.
- L'orologio del pannello (registri 53–57) non è gestito: il manuale non spiega la codifica dell'anno.
- Le zone 4 e 5 sono a 480 e 510 nella tabella Rev.06 ma l'offset di 130 darebbe 490 e 620: l'integrazione usa la formula e scrive un avviso nel log se il registro «Zone ID» non coincide.
- La modalità vacanza si imposta solo dal pannello o dall'app.

Mappa registri: *SmartComfort 365 – Modbus interface for home automation*, Rev.06 del 29/08/2023 (Eurotherm). Gli indirizzi usati sono identici nella Rev.05.
Progetto non affiliato a Eurotherm.

## Verificare gli indirizzi su un pannello reale

I test usano un pannello simulato costruito leggendo il manuale. Per controllarli con il tuo impianto:

```
python tests/dump_panel.py <IP del pannello>
```

Il comando salva i registri in `tests/fixtures/real_panel.json` e da lì il test `test_real_panel_dump` li usa. Il file contiene il numero di serie del pannello: controllalo prima di pubblicarlo.

