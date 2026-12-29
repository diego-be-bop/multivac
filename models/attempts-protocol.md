# Protocollo: tentativi multipli con verifica (Cutie = MiniCPM5-2B)

Bozza del 2026-12-20. Chiude M4 e apre M5. Le regole vanno fissate **prima** di misurare.

## Perché
- MiniCPM5 config A risolve 10/30 visibili (6/30 held-out) in ~15 s a risposta. In 3 minuti
  stanno ~8 tentativi.
- I modelli sbagliano esercizi diversi: Qwen ∪ MiniCPM5 = 17/30 visibili. Una parte degli errori
  è quindi "sfortuna di campionamento", non incapacità.
- Il ragionamento lungo non aiuta: config B a 3600 token dà 4/30, con 15 loop e 29 risposte oltre i
  3 minuti (`models/benchmarks.md`).
- Principi (note di progetto): più tentativi + verifica esterna (BES); il consenso non è verifica
  (2612.29446); visibili per scegliere, held-out una volta (Recurva).

## Regola d'oro: niente test nascosti nella selezione
I `check()` degli esercizi rappresentano la realtà sconosciuta: si usano **solo per misurare**.
Per scegliere o correggere i tentativi Cutie può usare solo ciò che avrebbe anche nell'uso reale:
- gli **esempi scritti nel testo** dell'esercizio;
- l'esecuzione del proprio codice (errori, eccezioni, timeout).

### Campo `EXAMPLES` negli esercizi
- Ogni esercizio (visibili e held-out) riceve `EXAMPLES = [((args...), atteso), ...]`, ricavato
  **solo** dagli esempi già presenti nel `PROMPT`, senza informazioni nuove. Il `PROMPT` non si
  tocca: i risultati precedenti restano confrontabili.
- Se servono confronti speciali (float, DataFrame, ordine indifferente), il campo facoltativo
  `EXAMPLE_CMP` indica come confrontare (es. `"approx"`, `"frame"`, `"sorted"`).
- Se il prompt non ha esempi, `EXAMPLES = []`: la selezione si limita a "il codice si importa e
  non solleva eccezioni sugli input degli esempi". Va annotato quanti esercizi sono in questa
  situazione.
- Controllo: la `REFERENCE` deve passare i propri `EXAMPLES` (da aggiungere a `--self-check`).

## Strategie da confrontare (sui 30 visibili, MiniCPM5)
Campionamento: il **tentativo 1 è quello del protocollo** (temp 0.2, seed 42), quindi la base
resta 10/30. Dal tentativo 2 in poi serve diversità: temp **0.8**, seed 43, 44, …, stessi
top_p/min_p. Config A (thinking spento, 1024 token).

| Sigla | Strategia | Cosa misura |
|---|---|---|
| S0 | 1 tentativo (esistente) | base: 10/30 |
| S1 | **oracolo pass@k**, k = 8: almeno uno degli 8 tentativi passa i test nascosti | tetto teorico, non realizzabile |
| S2 | **best-of-k con filtro sugli esempi**: tentativi in sequenza, si tiene il primo che passa gli `EXAMPLES` (altrimenti l'ultimo); stop a 180 s | strategia realistica |
| S3 | **auto-correzione**: se il tentativo fallisce gli esempi, si rimanda al modello il codice con l'errore (traceback o "input → atteso / ottenuto") e si chiede la correzione; fino a 180 s | il ciclo di M5 |
| S4 | S3, ma ogni 2 correzioni fallite si riparte da un tentativo nuovo | combinazione |

S1 e S2 si ricavano dagli **stessi** 8 tentativi: si generano una volta, poi si analizzano.

### Metriche per strategia
Risolti/30 sui test nascosti, tempo totale per esercizio (mediana, massimo, oltre 180 s), tentativi
usati, **falsi positivi** (passa gli esempi, fallisce i test nascosti) e **falsi negativi** (fallisce
gli esempi ma passa i nascosti: esempi del prompt ambigui?).

## Verifica (una volta, held-out)
La strategia migliore entro 180 s, scelta sui visibili, si esegue **una volta** sui 30 held-out e si
confronta con la base S0 = 6/30. Se migliora di ≥ 3 esercizi diventa il modo d'uso standard di Cutie
(e la specifica di M5).

## Implementazione prevista
- `scripts/run_attempts.py`, che importa le funzioni di `scripts/run_eval.py` (avvio del server,
  `ask`, estrazione ed esecuzione del codice) per non duplicarle. Salva per ogni esercizio tutti i
  tentativi con l'esito "esempi" e l'esito "nascosti", così S1 e S2 si calcolano a posteriori.
- `run_eval.py --self-check` esteso: la `REFERENCE` passa gli `EXAMPLES`.
- Durata stimata: generazione degli 8 tentativi ~30 × 8 × 15 s ≈ 1 h; S3/S4 ≤ 30 × 180 s = 1.5 h
  ciascuna, nel caso peggiore.

## Implementazione (2026-12-20)
- **EXAMPLES** aggiunti in coda ai 60 esercizi, `PROMPT` invariati. Convenzioni: `args` può essere
  una funzione senza argomenti che costruisce la tupla (DataFrame, dataset iris: niente import
  pesanti al caricamento dell'esercizio); `atteso` può essere una classe di eccezione (es.
  `ValueError` per gli input malformati elencati nel prompt di v18 e h07); `EXAMPLE_CMP` vale
  `"approx"` (v26, v29, h29: tolleranza 1e-3, i prompt mostrano valori troncati), `"frame"` (v27,
  v28, h27, h28: colonne, indice e valori), `"list"` (v24 restituisce un iteratore) oppure una
  funzione: v30 ("uno dei candidati, accuratezza > 0.9"), h20 ("qualsiasi script minimo") e h24
  (datetime). Confronto di default: liste e tuple equivalenti, float a 1e-9.
- Dove il prompt non dà un dato necessario si è scelto un valore neutro, annotato nel file: data
  in v28 e h28, `qty` in h28. v23 codifica la frase "[1, 2] e [2, 5] diventano [1, 5]; [1, 2] e
  [3, 4] restano separati".
- **8 esercizi senza esempi** (`EXAMPLES = []`): visibili v08, v09, v22 (debug); held-out h08,
  h21, h22, h23 (debug) e h30 (descrive il dataset senza dati). Per loro la verifica si riduce a
  "il codice si carica e definisce la funzione".
- `run_eval.py --self-check` controlla anche che la `REFERENCE` passi i propri esempi: 60/60.
  Gli stub vuoti falliscono gli esempi in tutti i 52 esercizi che ne hanno.
- `scripts/run_attempts.py`: correzioni a temperatura 0.2 con seed 1000 + 100·catena + numero;
  il messaggio di correzione contiene solo il codice precedente (la risposta del modello) e il
  feedback (chiamata, atteso, ottenuto, traceback ridotto ai frame della soluzione), non tutta la
  storia, così il contesto resta limitato. Un passo nuovo parte solo se il tempo accumulato è
  < 180 s: il totale può quindi superare di poco la soglia, e lo si conta in "oltre 180 s".

## Estensioni possibili (dopo)
- Cascata con Qwen di riserva per gli esercizi che MiniCPM5 non risolve (costo: ricaricare il modello).
- Test generati dal modello stesso: deboli per il principio "il consenso non è verifica".
