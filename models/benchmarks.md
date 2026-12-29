# Misure su questa macchina

Strumento: `scripts/smoke.py` (un prompt Python, thinking spento, temperatura 0.2, context 8192,
max 600 token). llama.cpp build b13468. Una sola esecuzione per riga: sono indicazioni, non
medie. Le misure serie del confronto seguono `models/comparison-protocol.md`.

## 2026-12-19 — prima prova (prompt `top_k_words`)

| Modello | Backend | Caricamento | Prefill | Generazione | Tempo risposta | Picco RAM processo | Codice corretto? |
|---|---|---|---|---|---|---|---|
| Granite 4.2 3B Q4_K_M | CPU | 6.2 s | 34.2 tok/s | **10.1 tok/s** | 43 s (414 tok) | 4.25 GB | **no**: restituisce solo le parole, non (parola, conteggio); un esempio doctest sbagliato |
| Qwen3.5-4B Q4_K_M | CPU | 11.3 s | 26.6 tok/s | 8.3 tok/s | 42 s (326 tok) | 4.01 GB | **sì** la funzione; un esempio doctest con l'ordine sbagliato |
| Granite 4.2 3B Q4_K_M | Vulkan (iGPU, `-ngl 99`) | 18.7 s | 15.1 tok/s | 6.5 tok/s | 71 s (427 tok) | 2.79 GB* | — |

\* Con Vulkan parte della memoria è attribuita al driver grafico (memoria condivisa), quindi
il picco del processo non è confrontabile con quello su CPU.

## Cosa impariamo
- La stima di Daneel (6–10 tok/s) era giusta: 8–10 tok/s su CPU per modelli da 3–4B in Q4_K_M.
- **Sulla GPU integrata Vulkan è più lento della CPU** (6.5 contro 10.1 tok/s): CPU e iGPU
  condividono la stessa banda di memoria, e la CPU la usa meglio. Per ora: backend CPU.
- Una risposta di ~400 token richiede ~45 s: accettabile per una chat senza thinking.
  Con il thinking acceso (migliaia di token) si passerebbe a diversi minuti.
- Un solo prompt non basta per decidere: Granite è più veloce ma qui ha sbagliato il tipo di
  ritorno, Qwen ha scritto la funzione corretta. Entrambi hanno sbagliato un esempio.
  Servono i 24 esercizi con test del protocollo (M4).

## 2026-12-19 — confronto completo (24 esercizi, `scripts/run_eval.py`)

Protocollo: `models/comparison-protocol.md`. Tutti Q4_K_M, backend CPU, temperatura 0.2,
seed 42, un tentativo per esercizio. A = thinking spento, max 1024 token; B = thinking
acceso, max 1400 token. Risultati grezzi: `evals/results/set24/` (set di 24 esercizi).

| Modello | Visibili A | Held-out A | **Totale A** | Mediana A | Max A | Visibili B | Held-out B | Gen. | Caricamento | Picco RAM |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3.5-4B | 7/12 | 5/12 | **12/24** | 40–44 s | 139 s | 6/12 | 3/12 | ~8 tok/s | 7–11 s | 4.5 GB |
| Granite 4.2 3B | 6/12 | 4/12 | **10/24** | 28–46 s | 113 s | 2/12 | 3/12 | ~10 tok/s | ~6 s | 4.3 GB |
| MiniCPM5-2B | 6/12 | 4/12 | **10/24** | **10–12 s** | 78 s | 0/12 | 1/12 | **~19 tok/s** | **~3 s** | **2.8 GB** |

Nessuna risposta oltre la soglia di 3 minuti.

### Cosa impariamo
- **La configurazione B fallisce per troncamento, non per incapacità.** Il ragionamento esaurisce i
  1400 token prima del codice (`finish_reason = length`): 13/24 risposte per Qwen, 19/24 per Granite,
  23/24 per MiniCPM5 ("nessun codice nella risposta"). Quando il ragionamento finisce in tempo, il
  codice è quasi sempre giusto: Qwen 9/11, Granite 5/5, MiniCPM5 1/1. Con la soglia di 3 minuti il
  thinking ha senso solo per un modello veloce: a 19 tok/s MiniCPM5 avrebbe circa 3000 token
  in 3 minuti.
- **Con 12 esercizi per gruppo, 1 esercizio = 8 punti percentuali.** La differenza di 2 esercizi
  tra Qwen e gli altri due è un indizio, non una prova.
- **I modelli sbagliano esercizi diversi** (config A): Qwen e MiniCPM5 ne risolvono 6 in comune,
  ma insieme coprono 16/24 esercizi; tutti e tre insieme 19/24. Più tentativi verificati con i test (principio BES) potrebbero rendere
  più di un modello più grande.
- Nessuno ha risolto v05 (schedule_tasks), v11 (log_level_counts), h04 (divisible_subarrays),
  h07 (roman_strict). Controllato: sono esercizi corretti, solo difficili (casi limite e
  validazione stretta).
- MiniCPM5 dà risposte brevi (mediana 206 token contro ~340): parte della sua velocità viene
  da qui, oltre che dalle dimensioni.

## 2026-12-19/20 — confronto sui 60 esercizi (config A)

Stesso protocollo (Q4_K_M, CPU, temp 0.2, seed 42, un tentativo, thinking spento, max 1024
token). Set allargato: 30 visibili + 30 held-out, categorie algo 11, strings 5, debug 5, stdlib 4,
data 5 (numpy/pandas/scipy/scikit-learn). "LeetCode" = tutte le categorie tranne data (50
esercizi). Risultati grezzi: `evals/results/2026-12-19_*_A.json`, `2026-12-20_Qwen*_visible_A.json`.
Granite non è stato rifatto: sui 24 esercizi non superava MiniCPM5 ed era più lento (scelta
dell'utente).

| Modello | Visibili | Held-out | **Totale** | LeetCode (50) | Data (10) | Mediana | Max | Gen. |
|---|---|---|---|---|---|---|---|---|
| Qwen3.5-4B | 13/30 | 7/30 | **20/60** | 18/50 | 2/10 | 54 s* | 136 s* | ~9 tok/s |
| MiniCPM5-2B | 10/30 | 6/30 | **16/60** | 15/50 | 1/10 | 15–18 s | 62 s | ~20 tok/s |

\* Misurati sui visibili, a macchina scarica. Durante gli held-out di Qwen il PC ha avuto un
rallentamento esterno (gen. scesa da ~9 a 1–4 tok/s su h15–h19, poi ripresa): mediana 76 s e 4
risposte oltre soglia, ma il punteggio non cambia perché il limite è in token, non in tempo.

Per categoria (visibili + held-out): Qwen algo 9/22, strings 3/10, debug 4/10, stdlib 2/8,
data 2/10 · MiniCPM5 algo 9/22, strings 1/10, debug 2/10, stdlib 3/8, data 1/10.

### Cosa impariamo
- **4 esercizi su 60 sono un indizio, non una prova** (1 esercizio ≈ 1.7 punti; errore standard
  ≈ 6 punti). Qwen tende a essere migliore su stringhe e debug, alla pari sugli algoritmi.
- **Complementarità confermata**: in comune 9 esercizi, insieme 27/60. Più tentativi verificati
  (o due modelli in cascata) restano la leva più promettente.
- **Qwen tronca**: 8/30 risposte visibili finite per `length` a 1024 token; MiniCPM5 è più
  conciso.
- **Riproducibilità**: il rilancio di Qwen sui visibili (dopo un blocco a v20) ha dato esiti
  identici sui primi 19 esercizi: con seed fisso l'esito dipende dal modello, non dal caso.
- Il set nuovo è più difficile: dei 36 esercizi nuovi MiniCPM5 ne risolve 6, Qwen 8.
- Decisione invariata: Cutie = MiniCPM5 (velocità ~4×), Qwen di riserva.
- `run_eval.py` ora registra come fallimento una richiesta che scade invece di interrompere la
  serie.

## 2026-12-20 — MiniCPM5 con ragionamento lungo (config B a 3600 token, visibili)
Richiesta da Easy (giro 2) per un confronto equo con Bienenelfe: budget = 180 s × 20 tok/s.
File: `evals/results/2026-12-20_MiniCPM5-2B-Q4_K_M_visible_B3600.json`.

| Config | Visibili | Troncate (`length`) | Loop | Mediana | Oltre 3 min | Gen. |
|---|---|---|---|---|---|---|
| A (1024, thinking off) | **10/30** | — | — | 15 s | 0 | ~20 tok/s |
| B (3600, thinking on) | 4/30 | 26/30 | **15/30** | 289 s | 29/30 | ~12 tok/s |

- **Quando il ragionamento finisce, il codice è giusto (4/4)**, come sui 24 esercizi; ma finisce
  solo 4 volte su 30.
- **Metà delle risposte degenera in ripetizioni** (n-gramma di 20 parole ripetuto ≥ 3 volte):
  a temperatura 0.2 il ragionamento di MiniCPM5 entra in loop.
- **Con risposte lunghe la velocità scende da ~20 a ~11–12 tok/s** (il costo dell'attenzione cresce
  con il contesto, su CPU). Il budget "180 s × velocità su risposte brevi" è ottimistico: a 3600 token
  quasi tutte le risposte superano i 3 minuti. Vale anche per la stima di Bienenelfe da `llama-bench`
  con 128 token.
- Config migliore di MiniCPM5 entro 3 minuti: **A (10/30)**. È il riferimento per la Tappa 0.

## 2026-12-20 — tentativi multipli con verifica sugli esempi (MiniCPM5, visibili)
Protocollo: `models/attempts-protocol.md` (S0–S4). Script: `scripts/run_attempts.py`. Config A
(thinking off, 1024 token), CPU, budget 180 s per esercizio. 8 tentativi freschi per esercizio
(tentativo 1 = protocollo, temp 0.2 seed 42; poi temp 0.8 seed 43–49); correzioni a temp 0.2.
Scelte e correzioni usano **solo** gli esempi del prompt (`EXAMPLES`) e gli errori di esecuzione;
i test nascosti servono solo a misurare. 290 generazioni, 1.8 h, picco RAM 2.8 GB, ~19 tok/s.
File: `evals/results/attempts/2026-12-20_MiniCPM5-2B-Q4_K_M_visible.json`.

| Strategia | Risolti /30 | LeetCode /25 | Mediana | Max | Oltre 180 s | Chiamate (tot / max) | Falsi pos. | Falsi neg. |
|---|---|---|---|---|---|---|---|---|
| S0 un tentativo | 10 | 9 | 16 s | 80 s | 0 | 30 / 1 | 7 | 0 |
| S1 oracolo pass@8 (tetto) | 17 | 15 | 59 s | 558 s | 9 | 142 / 8 | — | — |
| **S2 best-of-8 + esempi** | **14** | **13** | 30 s | 229 s | 6 | 74 / 8 | 10 | 0 |
| S3 auto-correzione | 14 | 12 | 28 s | 209 s | 5 | 66 / 9 | 11 | 0 |
| S4 correzione + ripartenza | 14 | 12 | 28 s | 209 s | 5 | 74 / 13 | 11 | 0 |

Falso positivo = la strategia si ferma perché il codice passa gli esempi, ma fallisce i test
nascosti; falso negativo = codice finale che fallisce gli esempi ma passa i nascosti. Per S0 la
colonna dice solo quante prime risposte passano gli esempi pur essendo sbagliate.
S0 riproduce esattamente il 10/30 del protocollo. Curva pass@k (S1): 10, 12, 12, 14, 16, 17, 17, 17
per k = 1…8.

### Cosa impariamo
- **+4 esercizi (10 → 14) entro i 3 minuti, con tutte e tre le strategie realistiche**: S2 guadagna
  v02, v03, v07, v14; S3 v02, v07, v14, v28; S4 v02, v03, v14, v28. Fra loro la differenza è nel
  rumore (1 esercizio). Nessun esercizio risolto supera i 180 s (max 60 s per S2, 110 s per S3/S4):
  gli sforamenti sono tutti su esercizi falliti, quando il budget si esaurisce.
- **Gli esempi del prompt non bocciano mai codice giusto** (0 falsi negativi su 290 generazioni):
  il timore di esempi ambigui non si è verificato.
- **Ma sono un filtro debole**: dei 133 passi che superano gli esempi, 50 (38%) sono sbagliati.
  Quasi tutti gli esercizi hanno un solo esempio. È il limite principale: S2 si ferma su un falso
  positivo in 10 esercizi, e in 3 di questi (v09, v13, v27) un tentativo successivo sarebbe
  stato giusto. Tre esercizi senza esempi (v08, v09, v22) degenerano in "si carica = passa".
- **La distanza dal tetto è piccola**: S1 = 17, S2 = 14. Le perdite vengono quasi tutte dai falsi
  positivi, non dal budget di tempo.
- **6 esercizi restano irrisolti con tutto** (v16, v18, v20, v24, v25 e v05 con le correzioni):
  nessuno degli 8 tentativi li passa. Lì serve un modello più capace (cascata con Qwen), non più
  campioni.
- **L'auto-correzione funziona quando l'errore è esplicito** (v05, v28: traceback chiaro → corretto
  al primo giro), ma su v03 una correzione "aggiusta" l'esempio senza risolvere il problema
  (passa gli esempi, fallisce i nascosti): correggere su un solo esempio invita a ritagliarsi il
  codice sull'esempio.

### Proposta per la verifica held-out
Eseguire **S2 (best-of-8 con filtro sugli esempi, stop a 180 s)** una volta sui 30 held-out,
contro la base S0 = 6/30 (soglia: ≥ 9/30). Motivi: a pari risolti è la migliore sulla parte
LeetCode (13/25), è la più semplice (tentativi indipendenti, niente conversazione, facile da
parallelizzare o da spostare su un altro modello) e non ha il rischio di "ritagliare" il codice
sull'esempio. S3 è l'alternativa ragionevole se si vuole verificare il ciclo di correzione di M5.
Comando (da lanciare solo dopo la decisione dell'utente):
`.venv/Scripts/python.exe -u scripts/run_attempts.py --model models/weights/MiniCPM5-2B-Q4_K_M.gguf --split heldout --final`
(calcola comunque tutte le strategie; conta solo quella scelta prima).

### Verifica held-out di S2 (una volta, 2026-12-20)
Strategia scelta prima sui visibili: S2 (best-of-8 con filtro sugli esempi, stop a 180 s).
Comando: `run_attempts.py --split heldout --final --strategy S2` (calcola solo S0 e S2, così le
altre strategie sugli held-out non si vedono). 80 generazioni, 45 min. File:
`evals/results/attempts/2026-12-20_MiniCPM5-2B-Q4_K_M_heldout_S2.json`.

| Strategia | Risolti /30 | Mediana | Max | Oltre 180 s | Chiamate (tot / max) | Falsi pos. | Falsi neg. |
|---|---|---|---|---|---|---|---|
| S0 un tentativo | 6 | 26 s | 102 s | 0 | 30 / 1 | 9 | 0 |
| S2 best-of-8 + esempi | **8** | 42 s | 237 s | 9 | 80 / 8 | 12 | 0 |

- **+2 esercizi (h09, h12), sotto la soglia fissata prima (≥ +3)**: per la regola del protocollo
  S2 non diventa automaticamente il modo d'uso standard. La decisione resta all'utente.
- S0 riproduce il 6/30 del confronto sui 60 esercizi. S2 non perde nessun esercizio rispetto a S0
  (non può: gli esempi non hanno mai bocciato codice giusto, 0 falsi negativi anche qui).
- **Sugli held-out gli esempi filtrano ancora peggio**: dei 20 passi che li superano, 12 sono
  sbagliati (60%, contro il 38% sui visibili). Gli esercizi più difficili hanno più modi di
  passare un esempio senza essere giusti; 5 dei falsi positivi sono esercizi senza esempi
  (h08, h21, h22, h23, h30: "si carica" = passa).
- I 9 sforamenti dei 180 s sono tutti su esercizi falliti. Gli esercizi risolti finiscono entro
  105 s.
- Nessun guadagno su data (0/5) e strings (0/5): lì serve un modello più capace, non più tentativi.
- Lettura complessiva (visibili + held-out): +6 esercizi su 60 (16 → 22) a costo di circa il
  doppio del tempo mediano. Il guadagno è reale ma modesto, e il collo di bottiglia è la
  **forza del verificatore**, non il numero di tentativi: verificatori più forti degli esempi
  (oracoli, controlli numerici) sono la direzione naturale per M5.

### Temperatura dei tentativi successivi: 0.4 contro 0.8 (visibili, 2026-12-21)
Domanda dell'utente: abbassare la temperatura dei tentativi 2–8 da 0.8 a 0.4 riduce gli errori?
Comando: `run_attempts.py --split visible --strategy S1,S2 --fresh-temp 0.4`. **Corsa interrotta
dopo 26 esercizi su 30** (decisione dell'utente: il risultato era già chiaro); il confronto usa
gli stessi 26 esercizi della corsa a 0.8. Il primo tentativo resta a 0.2, seed 42, in entrambe.
File: `evals/results/attempts/2026-12-21_MiniCPM5-2B-Q4_K_M_visible_t0.4_S1S2.json`. I tempi dei
primi esercizi (v02–v03) possono essere leggermente gonfiati da un'autoverifica lanciata in
parallelo.

| 26 visibili | 0.8 | 0.4 |
|---|---|---|
| S0 (identico per costruzione) | 9 | 9 |
| S1 oracolo pass@8 | 15 | 14 |
| S2 best-of-8 + esempi | 13 | 12 |
| S2 mediana / max / oltre 180 s | 30 s / 229 s / 5 | 28 s / 217 s / 6 |
| S2 chiamate / falsi positivi | 63 / 8 | 62 / 7 |
| Tentativi a2–a8 giusti (nascosti) | 63 / 182 | 63 / 182 |
| Tentativi a2–a8 che passano gli esempi / di cui sbagliati | 99 / 36 | 104 / 41 |
| Curva pass@k, k = 1…8 | 9 11 11 12 14 15 15 15 | 9 12 13 13 14 14 14 14 |

- **La temperatura più bassa non riduce gli errori**: i tentativi giusti sono esattamente gli
  stessi (63 su 182) e i falsi positivi sugli esempi crescono un poco (41 contro 36). Le
  "allucinazioni" di questo modello sono errori di logica che si ripetono, non scelte strane
  dovute al campionamento.
- **Cambia la forma della curva**: a 0.4 sale più in fretta all'inizio (13 a k=3 contro 11) ma
  si ferma a 14; a 0.8 sale più piano e arriva a 15. Meno varietà = meno esercizi raggiungibili
  con più tentativi. Esempio: in v22 gli 8 tentativi a 0.4 sono varianti dello stesso codice
  sbagliato.
- Gli esercizi risolti cambiano (0.8: v02, v07, v13; 0.4: v11, v16): differenze di 1 esercizio
  sono nel rumore.
- **Conclusione**: nessun motivo per cambiare; i tentativi successivi restano a 0.8. Se un giorno
  si usassero solo 2–3 tentativi (budget più stretto), 0.4 potrebbe convenire, ma la differenza
  misurata (1–2 esercizi) non basta per dirlo.

## 2026-12-21 — domande reali (MiniCPM5, primo giro)
23 domande nello stile d'uso vero (`evals/real/`: 11 scritte dall'utente, 12 sintetiche), una
risposta ciascuna, config A (thinking spento, 1024 token, temperatura 0.2), system prompt neutro.
Comando: `run_real.py --model models/weights/MiniCPM5-2B-Q4_K_M.gguf`. File:
`evals/results/real/2026-12-21_MiniCPM5-2B-Q4_K_M.{json,md}`; giudizi in
`..._giudizi.json` (verifica automatica dove c'è, altrimenti giudizio dell'utente su proposta
di Claude, domanda per domanda). Tempo: 10.5 min in tutto, mediana 23 s, massimo 60 s: nessuna
risposta vicina alla soglia dei 3 minuti.

| Tipo di domanda | Giuste | Parziali | Sbagliate |
|---|---|---|---|
| Scrivere / correggere codice (s01–s05, s09–s11, u01–u04, u10) | 7 | 2 | 4 |
| Spiegare codice (u05, u06, u11) | 0 | 1 | 2 |
| Conoscenza e premesse (s06–s08, u08, u09) | 1 | 2 | 2 |
| **Totale (21 giudicate)** | **8** | **5** | **8** |

u07 (d2l) e s12 (app Flask, troncata a 1024 token) hanno solo il controllo di sintassi: non
giudicate.

- **Dove va bene**: il caso d'uso principale. Debug e piccoli esercizi tipo LeetCode passano la
  verifica (s01, s02, s03, u02, u04), e le risposte brevi a domande brevi sono giuste (s11, u09).
- **Dove sbaglia**:
  - **Spiegazioni di codice lungo** (0 su 3): elenca etichette senza spiegare il meccanismo
    (u05), sbaglia l'interpretazione (u06), oppure, davanti a un prompt di ~1000 token,
    restituisce una parafrasi della docstring dentro una funzione (u11).
  - **Allucinazioni sicure**: inventa `smart_merge` con parametri e consigli di prestazioni
    (s07); afferma O(log n) e si corregge solo in fondo (s08); gradiente ed hessiana della
    logistica sbagliati in una risposta lunga e ordinata (u10).
  - **Ambiguità mai dichiarate**: sceglie un'interpretazione in silenzio (u03).
- **Verificatori**: i controlli rigidi hanno sbagliato in 3 casi (s10, s11, u03: interpretazioni
  legittime), da qui il giudizio umano. Corretti due difetti: `run_tests` non raccoglieva i test
  dentro classi `Test*`; `run_real.py` mostrava il motivo d'errore del blocco concatenato invece
  di quello principale.
- **Per `gold.py`**: Cutie va usata per scrivere e correggere codice breve, dove un
  verificatore (esempi, esecuzione) può controllarla; le spiegazioni di codice lungo e le
  domande su API vanno prese con cautela. Possibili leve da misurare sugli stessi 23 prompt: un
  system prompt che chieda di dichiarare le ambiguità e di dire "non esiste / non lo so",
  la modalità thinking solo per le spiegazioni, o il modello di riserva (Qwen3.5-4B) per queste.

## 2026-12-21 — motore `gold.py` v0.1 (MiniCPM5, S2, soglia sulla fine)
Specifica e criteri: `docs/gold-engine.md` (§12, con lo stato dell'implementazione). Il
motore sceglie il ramo (codice/testo), estrae gli esempi dalla domanda, fa S2 con verifica
protetta (Job Object, filtro AST) e mette un'etichetta di verifica su ogni risposta.

**Controlli sulle generazioni salvate** (gratis, deterministici; `scripts/replay_attempts.py`):
- impostazioni delle misure: 370 passi identici, S2 14/30 visibili e 8/30 held-out;
- impostazioni del motore: nessun esito cambiato; la soglia sulla fine porta il caso peggiore da
  237 a 177 s senza perdere esercizi risolti (condizione della decisione del 2026-12-21);
- esempi estratti al posto di quelli scritti a mano: 0 falsi negativi nuovi; 24 falsi positivi
  nuovi, tutti su esercizi senza esempi estraibili (resta la sola esecuzione).
Estrattore: 27/27 visibili, 27/28 held-out (l'escluso è in prosa), 18/18 su domande LeetCode
(non cieca), 0 sbagliati. Smistamento: 0 errori su 23 + 60 + 10 (non cieca). Filtro AST: 0
rifiuti su 598 codici salvati.

**Prova dal vivo** (`scripts/run_engine_eval.py`, file in `evals/results/engine/`):

| Insieme | Risultato | Soglia | Esito |
|---|---|---|---|
| 30 visibili | **16/30**, mediana 22 s, massimo 170 s, nessuna oltre 180 s | ≥ 12/30 | superata |
| 23 domande reali | 8 giuste / 4 parziali / 9 sbagliate (prima 8 / 5 / 8) | nessuna giusta diventa sbagliata | **non superata** (u02) |

- Visibili: 16 contro i 14 di `run_attempts.py`, nel rumore (prompt del ramo codice con le
  librerie installate, tentativi a 0.8 non deterministici). Le etichette "✗" sono tutte su
  esercizi falliti; 5 "✓" sono falsi positivi degli esempi (v05, v11, v15, v19, v29).
- Domande reali, giudizi dell'utente su proposta di Claude
  (`..._real_giudizi.json`): migliorano s09 (test che scoprono i mutanti), s10 (restituisce le
  medie); peggiorano **u02** (giusta → sbagliata: senza esempi la verifica è solo
  l'esecuzione, e S2 non può scartare il codice sbagliato), **s02** (giusta → parziale: il
  prompt "exactly one code block" toglie ogni spiegazione, come previsto da Easy) e s06
  (parziale → sbagliata: risposta testuale diversa a parità di seed, non determinismo di
  llama.cpp tra un avvio e l'altro del server).
- **Conclusione**: il motore funziona e il ramo codice regge sugli esercizi con esempi; nell'uso
  vero le due leve già previste sono il secondo giro sul prompt (ammettere una o due frasi di
  spiegazione, dichiarare le ambiguità, dire "non esiste") e l'oracolo sul codice dell'utente
  (v1.1), che coprirebbe proprio u02.

## 2026-12-21 — secondo giro sul prompt (protocollo, scritto prima delle corse)
Motivo: nel motore v0.1 il ramo codice non spiega più niente (s02) e il ramo testo inventa API
(s07) o si contraddice (s06, s08). Le 23 domande reali sono il set di sviluppo; gli held-out
restano sigillati. Cambia solo il system prompt dei due rami (`gold/engine.py`, `PROMPTS["v2"]`);
modello, S2, soglia di tempo ed estrattore restano quelli della v0.1.

- **Ramo codice v2**: da una a tre frasi prima del codice (interpretazione scelta se la richiesta
  è ambigua, causa del problema se l'utente chiede perché qualcosa non va), poi un solo blocco
  ```python con funzioni che restituiscono i risultati invece di stamparli; dire se una funzione o
  libreria richiesta non esiste.
- **Ramo testo v2**: correggere prima le premesse false; dire chiaramente se una funzione,
  metodo o libreria non esiste e proporre l'alternativa vera; ragionare prima di dare un
  risultato (es. una complessità) e chiudere con la conclusione sola; dire se non si è sicuri.

Soglie fissate ora, confronto con il motore v0.1 (16/30; reali 8 giuste / 4 parziali / 9 sbagliate):
1. **visibili ≥ 14/30** (il prompt non deve peggiorare il codice: 16 meno circa un errore
   standard);
2. **reali: nessuna domanda giusta nella v0.1 diventa sbagliata**;
3. **reali: (giuste − sbagliate) migliora di almeno 2** rispetto alla v0.1 (oggi −1).
Si adotta la v2 solo se valgono tutte e tre. Giudizi: proposta di Claude, conferma dell'utente,
stesso criterio dei giri precedenti.

### Prima corsa della v2 (2026-12-21, cache del prompt accesa)
Visibili 16/30, come la v1: perde v08 e v09, guadagna v11 e v15. Etichetta "✓" giusta 13 volte su
15 (v1: 11 su 16). Le domande reali sono state rifatte, per il motivo qui sotto.

### La cache del prompt cambia le risposte (2026-12-22)
`llama-server` riusa per default il prefisso già elaborato (`cache_prompt`). A parità di seed e
temperatura, la stessa domanda dava una risposta diversa a seconda di che cosa era stato chiesto
prima. Prova su s06 (130 token), nello stesso server: con la cache la seconda risposta cambia;
senza cache tre risposte identiche. Con la cache spenta, 8 risposte su 8 restano identiche anche
riavviando il server e cambiando l'ordine delle domande. Spiegazione probabile: il prefill diviso
in blocchi diversi arrotonda in modo diverso, e basta una probabilità quasi pari per cambiare un
token e tutto il seguito.
- **Correzione**: `gold/server.py` manda `cache_prompt: false`, per il motore e per gli script.
  Costa il prefill intero a ogni tentativo.
- **Conseguenza**: le risposte delle misure precedenti sono valide come campioni, ma dipendono
  dall'ordine delle domande. Il "non determinismo tra un avvio e l'altro" annotato per s06 è
  spiegabile così. Gli esercizi visibili e held-out non sono stati rifatti senza cache.
- Riproducibile non vuol dire senza rumore: un seed resta un solo campione.

### Domande reali v1 contro v2, senza cache (2026-12-22)
`run_engine_eval.py --set real --prompt v1|v2`. Giudizi **proposti da Claude, da confermare**, in
`evals/results/engine/2026-12-22_*_giudizi.json` (21 domande giudicate su 23).

| Prompt | Giuste | Parziali | Sbagliate | Giuste − sbagliate |
|---|---|---|---|---|
| v1 | 8 | 5 | 8 | 0 |
| v2 | 8 | 7 | 6 | +2 |

1. Visibili ≥ 14/30: **superata** (16/30, con la cache).
2. Nessuna giusta diventa sbagliata: **non superata**. s10 legge il CSV una volta per colonna, ma
   il file è già consumato dopo la prima: la verifica automatica fallisce.
3. Giuste − sbagliate +2: **superata di misura**, sia sulla v1 rifatta sia, più largamente, sulla
   v0.1 (−1).

**Esito: la v2 non si adotta, resta la v1.** Il ramo testo però migliora in 4 domande su 8 (s06,
s07, s08, u11) e peggiora in una (u09, da giusta a parziale). Adottare solo quello sarebbe una scelta
fatta dopo aver visto i dati: va confermata su domande di testo nuove, per esempio quelle della
settimana d'uso.

### Quanto lavora S2 nell'uso vero, e la cascata con Qwen (2026-12-22)
- Delle 23 domande reali 15 vanno al ramo codice e **una sola contiene esempi**: con la v1 nessuna
  fa un secondo tentativo. Il guadagno di S2 vale per gli esercizi con esempi.
- Sui dati salvati S2 dichiara falliti 16 esercizi (6 visibili, 10 held-out): **Qwen ne risolve 0**. I
  7 che Qwen aggiungerebbe sono falsi positivi, in cui MiniCPM5 passa gli esempi. Una cascata che
  parte dal fallimento dichiarato non renderebbe: serve un verificatore più forte.
