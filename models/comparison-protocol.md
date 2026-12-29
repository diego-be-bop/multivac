# Protocollo di confronto locale per Cutie (bozza, da usare in M2/M3)

Obiettivo: scegliere il modello di Cutie sui numeri misurati su questa macchina, non sui
benchmark delle model card (autodichiarati e non confrontabili).

## Candidati e file (tutti Q4_K_M, stessa quantizzazione)
Qwen3.5-4B (2.74 GB), Granite 4.2 3B (2.24 GB), opzionale K2-Horizon-3.7B (3.16 GB).
Annotare per ogni file: repo, nome, SHA256, build di llama.cpp (K2 richiede >= b11454).

## Esercizi
- 24 esercizi Python (intervallo ammesso 20–30), scritti ex novo o presi da problemi pubblicati
  dopo il cutoff di tutti i candidati, per evitare contaminazione.
- Ogni esercizio ha una funzione da implementare e test automatici (pytest).
- Divisione: 12 **visibili** (si possono usare per tarare prompt e parametri) e 12 **held-out**
  (usati una volta sola per la decisione; non si guardano durante la taratura).
- Copertura suggerita: algoritmi e strutture dati (6), manipolazione di stringhe e file (4),
  pandas/numpy (6), debug di codice con bug (4), lettura e spiegazione di codice con domande a
  risposta verificabile (2), uso di librerie standard (2).
- **Realizzato (2026-12-19)**, adattato all'uso deciso dall'utente (stile LeetCode, solo libreria
  standard): in `evals/python/visible/` e `evals/python/heldout/`, 12 + 12 esercizi originali.
  Per gruppo: algoritmi 6 (visibili) / 6 (held-out), stringhe 2/2, debug 2/2, libreria standard 2/2.
  Molti test confrontano la soluzione con una versione "forza bruta" su input casuali e
  includono un input grande che boccia le soluzioni troppo lente (timeout 20 s).
  `python scripts/run_eval.py --self-check` verifica che ogni riferimento passi e che una
  soluzione vuota fallisca.
- **Allargato (2026-12-19), 60 esercizi: 30 visibili + 30 held-out.** Aggiunti v13–v30 e h13–h30.
  Composizione di ciascun gruppo: algoritmi 11, stringhe 5, debug 5, libreria standard 4,
  **data 5** (numpy, pandas, scipy, scikit-learn). Gli esercizi "data" dichiarano `LIBS` e il
  prompt di sistema elenca librerie e versioni installate (pandas 3 differisce da pandas 2); per
  gli altri il prompt resta identico al primo confronto, quindi i 24 esercizi originali restano
  confrontabili. Le soluzioni girano nell'ambiente `.venv` del progetto (versioni fissate in
  `evals/requirements.txt`), timeout 30 s per esercizio (l'import di pandas/sklearn costa ~4 s).
  Controlli fatti: riferimenti passano, soluzione vuota fallisce, il codice con i bug degli
  esercizi di debug viene bocciato, riferimento più lento 3.2 s. Tre esempi del prompt sbagliati
  (v18, v26, h14 ambiguo) sono stati trovati dal self-check e corretti prima di ogni uso.
- Report per categoria: il riepilogo dei risultati ha ora `by_category`; i confronti vanno letti
  anche separando "data" dal resto (uso LeetCode = tutte le categorie tranne data).

## Configurazioni
1. **A: thinking spento**, max 1 024 token di output.
2. **B: thinking con budget limitato**, max **1 400** token totali (ragionamento incluso): con
   ~8 tok/s è il massimo compatibile con la soglia di 3 minuti decisa dall'utente (2 048 token
   avrebbero richiesto ~4 minuti). Una risposta troncata prima del codice conta come fallita.
Stessi parametri di campionamento per tutti (temperatura 0.2, top_p 0.95, min_p 0.05: bassa variabilità,
adatta al codice; scelta nostra, non quella delle card); seed fissato; un solo tentativo (pass@1).
Implementazione: `scripts/run_eval.py --config A|B`.
Per ridurre il rumore, ripetere 3 volte e riportare la media se il tempo lo permette.
Il punteggio di un test = passa/non passa eseguendo il codice (verificatore esterno).

## Misure per ogni modello e configurazione
- pass@1 sui visibili e sugli held-out, separati.
- Tempo totale per risposta (token di ragionamento inclusi), mediana e massimo.
- Token/s di prompt (prefill) e di generazione, da llama-bench o dai log di llama-server.
- RAM di picco (Gestione attività o contatore di processo) a context 8k.
- Tempo di caricamento a freddo e a caldo.
- Facoltativo: confronto backend CPU contro Vulkan.

## Decisione
- Si scartano i modelli che superano il budget RAM o con tempo mediano per risposta oltre una
  soglia fissata dall'utente prima di misurare (proposta: 3 minuti in config. A).
- Fra i rimasti vince il pass@1 sugli held-out; a parità (differenza entro il rumore, ~1 esercizio
  su 12) vince il più veloce.
- I risultati vanno in una tabella in `models/` e la scelta in "Decisioni" delle note di progetto.
- Easy rivede il protocollo e i risultati.
