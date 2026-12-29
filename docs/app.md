# L'app desktop di Gold

Si apre con il collegamento **Gold** sul desktop, oppure con `.venv\Scripts\pythonw.exe gold_app.pyw`.
Per (ri)creare il collegamento: `powershell -ExecutionPolicy Bypass -File scripts\install_shortcut.ps1`.
Dipendenza: `.venv\Scripts\python.exe -m pip install -r app\requirements.txt`. A regime funziona senza rete.

L'interfaccia, le etichette e il terminale sono in inglese. Gold capisce anche domande in italiano: le
regole di smistamento riconoscono entrambe le lingue.

## Com'è fatta
```
pagina (app/web: HTML, CSS, JS)  --api.ask()-->  app/bridge.py  -->  gold/engine.py  -->  llama-server
                                 <--fromGold()--  (un thread, una domanda alla volta)
```
- **Finestra**: `pywebview`, cioè WebView2 (il motore di Edge, già in Windows 11) comandato da Python.
- **Perché non Tauri**: il motore è in Python. Con Tauri servirebbero Rust, Node e gli strumenti C++ di
  Microsoft, più comunque un processo Python accanto. La pagina web resterebbe la stessa: se un giorno
  servirà un eseguibile unico da distribuire, si può ancora passare.
- **Il motore comanda, la pagina disegna**: ramo, esempi letti, tentativi ed esito arrivano da Python.
  Se WebGL2 manca, la creatura non si vede ma tutto il resto funziona.
- **Interrompere**: la pagina chiude il socket verso `llama-server`, che smette subito di generare.
- **Memoria**: il modello si carica all'apertura e si scarica dopo 10 minuti senza domande; si ricarica
  appena si ricomincia a scrivere. L'app sta in un Job Object: se si blocca, Windows chiude anche
  `llama-server`. Una sola istanza alla volta.
- **Dati**: archivio in `data/archive.db` (SQLite), registro del motore in `data/gold-log/`. Entrambi
  fuori da git. Le risposte non salvate della sessione si ritrovano nell'Archivio finché l'app è aperta.

## Misure (2026-12-22, modello vero)
| Cosa | Valore |
|---|---|
| RAM residente: llama-server / WebView2 / Python | 2.7 GB / 0.42 GB / 0.11 GB |
| velocità su una risposta di 319 token | 15.8 tok/s, lettura della domanda compresa |
| domanda facile con un esempio | ~7 s |

Il motore calcola i token rimasti assumendo 19 tok/s (`TOK_PER_S`): se nell'app la velocità resta vicina
a 15, un ultimo tentativo lungo può superare di qualche secondo i 180 s. Da ricontrollare nell'uso.

## Prove
`python -m unittest tests.test_app tests.test_engine`: etichette, ponte, interruzione, archivio, senza modello.
