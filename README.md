# Eurotherm Smart365 per Home Assistant

Porta in Home Assistant l'impianto radiante Eurotherm SmartComfort 365: ogni stanza diventa un termostato. Funziona in rete locale, senza cloud e senza l'account dell'app.

**Richiede Home Assistant 2026.11 o successivo.** La tua versione è in Impostazioni → Informazioni.

## Installazione

1. In HACS apri il menu ⋮ → **Repository personalizzati**, incolla `https://github.com/pls70/ha-eurotherm-smart365` e scegli il tipo **Integrazione**.
2. Cerca "Eurotherm Smart365", scaricala e riavvia Home Assistant.
3. Vai in Impostazioni → Dispositivi e servizi → **Aggiungi integrazione** → Eurotherm Smart365.
4. Inserisci l'indirizzo IP del pannello (sul pannello: Impostazioni → Rete). Lascia porta e ID unità come sono.

Le stanze compaiono come "Stanza 1", "Stanza 2"… Confronta le temperature con l'app Smart365 e rinominale.

Se non si collega: il Modbus va attivato nel menu avanzato del pannello, e lì controlla anche la porta (di solito 502). Conviene dare al pannello un IP fisso dal router.

## Cosa trovi

- Un termostato per stanza: Automatico segue il programma del pannello, Riscaldamento o Raffrescamento tiene la temperatura che scegli, Spento la spegne.
- Per ogni zona: modalità (A casa, Spento, Fuori casa), stagione e boost aria.
- Sensori di temperatura, umidità, batteria, guasti e condensa.

Il pannello non permette di spegnere una singola stanza, quindi Spento la mette in manuale a 5 °C (35 °C d'estate). La vacanza si imposta solo dal pannello o dall'app.

Le novità rispetto alla versione originale sono in [CHANGELOG.md](CHANGELOG.md).

Basata sul protocollo Modbus Eurotherm Rev.06, condiviso nella [discussione del forum inDomus](https://github.com/indomus/forum/discussions/1439). Progetto non affiliato a Eurotherm.
