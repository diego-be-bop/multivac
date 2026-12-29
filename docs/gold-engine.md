# gold.py — il motore di Gold (specifica, bozza 2)

_2026-12-21. Rivista da Easy in due giri (`reviews/2026-12-21-gold-engine.md`): giro 1 DA
RIVEDERE, giro 2 APPROVATO a condizione delle correzioni C1–C3, applicate (§12.1, §6.1 + §7,
§8), insieme alle raccomandazioni del giro 2. Approvata dall'utente il 2026-12-21, compreso §6.3._

## 1. Scopo
`gold.py` è lo strato tra l'utente (oggi il terminale, domani l'interfaccia M6) e
`llama-server`. Riceve una domanda e restituisce una risposta **controllata quando un controllo
è possibile**, dicendo sempre quanto è stata controllata.

La stessa logica oggi è sparsa negli script di valutazione (`run_eval.py`, `run_attempts.py`,
`run_real.py`). Il motore la riunisce; gli script di misura restano e importano dal motore ciò
che è comune (server, esecuzione, confronto, ciclo S2), così ciò che si misura è ciò che si usa.

Decisioni già prese che il motore applica (note di progetto): Gold = MiniCPM5-2B Q4_K_M, config A
(thinking spento, 1024 token), CPU; modo d'uso **S2** (fino a 8 tentativi, primo a 0.2 e
successivi a 0.8, si tiene il primo che passa la verifica); soglia di attesa 3 minuti; offline;
un modello alla volta.

## 2. Cosa ci insegnano le misure
| Misura | Conseguenza per il motore |
|---|---|
| S2: visibili 10 → 14, held-out 6 → 8, 0 falsi negativi | filtrare sugli esempi non scarta mai codice giusto: S2 costa solo tempo |
| 38% (visibili) e 60% (held-out) dei tentativi che passano gli esempi sono sbagliati | "passa gli esempi" non è "corretto": l'etichetta (§7) deve dirlo |
| **Nessuna delle 11 domande scritte dall'utente contiene esempi in forma leggibile**; lo stile `f(x) -> y` esiste solo nel nostro benchmark | nell'uso vero la verifica sarà spesso la sola esecuzione. Il motore deve **chiedere un esempio** (§8) e l'estrattore deve puntare sullo stile LeetCode (§5.1) |
| domande reali: bene su codice breve, 0/3 sulle spiegazioni di codice lungo, API inventate | lo smistamento (§4) non sprechi tentativi dove non c'è nulla da verificare; prompt migliorato in un giro misurato a parte (§9) |
| il codice dell'utente da velocizzare è un oracolo, ma su 4 domande "oracolo" funzionerebbe davvero solo su u02 | oracolo **rimandato alla v1.1** (§13), con le trappole già note annotate |

## 3. Flusso di una domanda
```
domanda ──► smistamento ──► "codice" ──► esempi estratti? ──► ciclo S2 ──► risposta + etichetta
                   │                      (se no: invito a       │
                   │                       incollarne uno)       └─ stato in diretta su stderr
                   └──────► "testo"  ──► un tentativo (0.2) ─────────► risposta + "non verificata"
                                                 tutto ──► registro JSONL (§10)
```

## 4. Smistamento
Regole semplici, senza un secondo modello (non c'è RAM per due).
- **codice** se la domanda chiede di scrivere, implementare, correggere, velocizzare o
  vettorizzare del codice, oppure contiene esempi riconosciuti (§5.1);
- **testo** altrimenti (spiega, cos'è, quale libreria, complessità, confronti).
- Opzioni che scavalcano le regole: `--once` (un tentativo con il prompt del ramo scelto,
  senza verifica), `--verify` (forza S2).
- Lo smistamento sbagliato su "codice" **non è gratis**: una risposta in prosa o con librerie non
  installate fallirebbe l'esecuzione a ogni tentativo. Per questo il ciclo S2 (§6) si ferma
  subito sui fallimenti che un nuovo tentativo non cura (§6.2).

**Misura** (regole scritte dopo le domande di prova, non prima):
- ramo atteso scritto per tutte le 23 domande reali (tabella in appendice A) e per i 60
  esercizi (tutti "codice");
- 8–10 domande di prova nuove, scritte **prima** delle regole e non usate per tararle;
- obiettivo: nessuna domanda con esempi smistata su "testo"; errori sulle altre elencati.

## 5. Verifica
### 5.1 Esempi presenti nella domanda
Un estrattore legge **solo il testo dell'utente**, in quest'ordine di priorità:
1. **stile LeetCode**: `Input: a = [1,2], k = 3` / `Output: 4`, su due righe o sulla stessa riga;
   argomenti per nome abbinati ai parametri della funzione generata (per posizione se i nomi non
   corrispondono); `true/false/null` tradotti;
2. doctest: `>>> nome(...)` seguito dalla riga del risultato;
3. `nome(args) -> risultato` e `nome(args) == risultato` (lo stile del benchmark);
4. `nome(args) -> raises Errore` / "raises ValueError" → esempio che si aspetta l'eccezione.

Regole di lettura:
- valori con `ast.literal_eval` (mai `eval`); un esempio non leggibile si scarta e si registra;
- esempi con `...` scartati; risultati iteratori/generatori convertiti con `list()`;
- float scritti nel testo confrontati con una tolleranza pari alle cifre scritte (`0.33` vale
  per 0.3333…);
- confronto con `same()` di `run_eval.py` (tuple ≡ liste, NaN = NaN, bool rigidi); nessun
  confronto di DataFrame nella v1 (lì resta la sola esecuzione);
- la funzione da chiamare è quella nominata negli esempi; per lo stile LeetCode la funzione
  pubblica (o il metodo di `Solution`) definita dall'ultimo blocco che la contiene.

**Misura dell'estrattore**, tutte con soglie fissate qui:
- (a) **ripasso delle generazioni salvate**: le ~370 generazioni dei JSON di
  `evals/results/attempts/` si rivalutano con gli esempi estratti al posto di quelli scritti a
  mano. Gratis e deterministico. Soglia: **0 falsi negativi nuovi** (nessun tentativo giusto
  bocciato);
- (b) **confronto con gli `EXAMPLES` scritti a mano**, contato solo sugli esempi in sintassi
  formale. Esclusi, con motivo: h07 (esempi presi dalla prosa), v24 (risultato iteratore,
  confronto "list"), v26 e simili (`...`), v27/v28/h27/h28 (DataFrame), v30/h20/h24 (confronti
  su misura). Soglia: **0 esempi sbagliati, ≥ 90% ritrovati**;
- (c) **8–10 domande stile LeetCode** scritte prima dell'estrattore e non usate per tararlo;
  stessa soglia di (b).

### 5.2 Sola esecuzione
Il codice si carica senza errori e definisce almeno una funzione. Filtro debole ma gratuito:
scarta tentativi troncati, con errori di sintassi o import inesistenti.

### 5.3 Cosa NON è una fonte
Esempi o test scritti dal modello stesso: il consenso del modello con sé stesso non è una
verifica (2612.29446). Possibile esperimento futuro, non nella v1.

## 6. Ciclo S2 ed esecuzione
### 6.1 Ciclo
Come `Runner.s2` di `run_attempts.py`: tentativo i con seed 42+i−1, temperatura 0.2 per il primo
e 0.8 dopo, al massimo 8. Differenze dichiarate:
- se nessun tentativo passa, si mostra il **primo** (a 0.2; `Runner.s2` tiene l'ultimo). Non
  cambia le misure: con 0 falsi negativi, un tentativo che non passa gli esempi non è mai giusto
  nei dati che abbiamo;
- **con esempi**, il codice da verificare è **l'ultimo blocco che definisce la funzione
  cercata** (non il più lungo, che può essere un esempio d'uso o codice dell'utente ricopiato);
  **senza esempi** la funzione cercata non esiste: si eseguono **tutti i blocchi concatenati**
  (come il ripiego di `run_real.py`; con il solo ultimo blocco, in s09 si eseguirebbero solo i
  test). In entrambi i casi con il preludio `from typing import *`;
- **Ctrl+C** interrompe e mostra il miglior tentativo trovato fin lì.

### 6.2 Quando non riprovare
Il ciclo si ferma al primo tentativo se il fallimento non dipende dal campionamento:
- la risposta non contiene nessun blocco con `def` (prosa: la domanda era da "testo");
- l'import fallisce per un modulo **non installato** nel `.venv` (torch, flask, d2l...): un
  nuovo tentativo non lo installa. Etichetta: "non eseguibile qui: manca il modulo X".

### 6.3 Tempo (approvato dall'utente il 2026-12-21)
Oggi la soglia vale per l'**inizio** dell'ultimo tentativo: un fallimento può arrivare a ~4 min
(237 s negli held-out) e nessun esercizio risolto supera 105 s. Proposta:
- un nuovo tentativo parte solo se `trascorso + durata stimata ≤ 180 s` (durata stimata = media
  dei tentativi già fatti per questa domanda);
- `max_tokens` del tentativo limitato al tempo rimasto (≈ 19 token/s misurati), mai sopra 1024;
  dal tempo rimasto si toglie anche l'esecuzione degli esempi (fino a 30 s). Con la durata
  stimata come media, è questo limite il tetto vero.
- Verifica sui dati salvati prima di adottarla: **nessun esercizio risolto perso** (visibili e
  held-out). Se se ne perde anche uno, si torna alla regola attuale.

### 6.4 Esecuzione e sicurezza
Processo Python separato (`.venv`, `-I`), cartella temporanea, timeout 30 s, riuso di
`EXAMPLES_HARNESS` con queste aggiunte:
- `stdin=DEVNULL` (un `input()` nel codice oggi può bloccare l'esecuzione), ambiente ripulito
  (solo le variabili necessarie), `PYTHONHASHSEED=0`;
- **Job Object** di Windows via `ctypes`, applicato dall'harness a sé stesso prima di caricare il
  codice: limite di memoria (1 GB: llama-server ne occupa ~2.8 su 8; soglia di riserva 2 GB se
  pandas + scikit-learn non ci stanno), nessun processo figlio, chiusura di tutto alla fine. Non
  richiede l'amministratore. Test obbligatorio: `.venv\Scripts\python.exe` è un lanciatore che
  avvia l'interprete vero come figlio; il timeout deve terminare l'interprete, non solo il
  lanciatore;
- **filtro AST anti-incidenti** (non sicurezza: si aggira con poco): rifiuta `shutil`,
  `subprocess`, `socket`, `os.remove`/`rmdir`/`system`, `open` in scrittura, `eval`/`exec`.
  Si adotta solo se sulle generazioni salvate fa **0 rifiuti a torto**;
- `--no-exec` disattiva l'esecuzione.
Detto chiaramente: **non è una sandbox**. Il codice gira con i permessi dell'utente; le misure
sopra evitano gli incidenti (memoria esaurita, processi orfani, attese infinite, cancellazioni
per sbaglio), non un codice ostile. Passi successivi possibili, senza amministratore: token a
integrità bassa, poi AppContainer. Esclusi: Windows Sandbox (non c'è su Home) e WSL (richiede
l'amministratore per l'installazione).

## 7. Etichetta di verifica (sempre visibile)
| Etichetta | Significato |
|---|---|
| `✓ passes N examples from the question` | esempi superati |
| `· loads without errors, no example to check` | il codice si carica, la funzione non viene chiamata |
| `· not run (risky operations: …)` | rifiutata dal filtro AST |
| `· cannot run here: missing module X` | §6.2 |
| `· no function to run` | §6.2: risposta senza `def` (es. una riga sola come in s11, o prosa) |
| `✗ failed verification` | tentativi o tempo esauriti; si mostra l'esempio che fallisce |
| `· text answer, not verified` | ramo "testo" |
| `· code not verified (--once)` | ramo "codice" con `--once` |
| `✗ stopped before passing verification`, `✗ stopped` | domanda interrotta, con o senza un tentativo da mostrare |

Sotto `✓` una nota fissa: "verified on these cases only". Dal 2026-12-22 le etichette sono in inglese; i
risultati salvati prima in `evals/results/engine/` hanno quelle italiane.

## 8. Interfaccia
- **CLI**: `python gold.py "domanda"` (avvia e chiude il server, ~3 s di caricamento) e
  `python gold.py` senza argomenti per una chat nel terminale con il server acceso.
- **Invito agli esempi**: se la domanda è "codice" e non contiene esempi, la CLI lo dice prima
  di generare ("nessun esempio: la risposta sarà solo eseguita. Incollane uno nello stile
  `Input: … Output: …` per farla verificare") e in chat permette di aggiungerlo e riprovare.
- **Codice su più righe** (7 domande reali su 23 ne contengono): passarlo come argomento in
  PowerShell non funziona (il backtick è il carattere di escape) e `input()` legge una riga alla
  volta. Quindi: `gold.py -` legge la domanda da stdin (si incolla e si chiude con Ctrl+Z,
  Invio), e nella chat un messaggio finisce con una riga che contiene solo `.` (o con Ctrl+Z).
- Ogni domanda è indipendente (niente storia), come in tutte le misure fatte finora.
- L'app desktop usa il motore direttamente, con eventi e annullamento (`docs/app.md`).
- Rimandati: lettura da file.

## 9. Prompt
- Ramo **codice**: il system prompt di `run_eval.py` (`system_prompt(libs)`) con l'elenco delle
  librerie davvero installate nel `.venv` (numpy, pandas, scipy, scikit-learn) e l'invito a
  usare la libreria standard quando basta. Nota: nei benchmark la lista cambiava per esercizio,
  quindi la prova dal vivo (§12.3) non riproduce esattamente le condizioni di 14/30.
  Il prompt chiede "exactly one code block": resta così nella v1 per restare confrontabili, anche
  se può togliere la spiegazione in domande come s02, u01, u02. Al rigiudizio (§12.4) una
  spiegazione mancante con codice giusto conta "parziale", non "sbagliata"; ammettere una o due
  frasi prima del blocco è il primo candidato del secondo giro sul prompt.
- Ramo **testo**: il system prompt neutro di `run_real.py`.
- Il miglioramento del prompt (dichiarare le ambiguità, dire "non esiste", restituire invece di
  stampare) è un **secondo giro**, misurato sulle 23 domande reali (set di sviluppo) e
  controllato sui 30 visibili. Held-out sigillati.

## 10. Registro
Una riga per domanda in `data/gold-log/<AAAA-MM>.jsonl`: domanda, ramo, esempi estratti, ogni
tentativo (testo, seed, temperatura, token, tempi, esito), risposta mostrata, etichetta,
versioni di motore e modello. Per l'archivio (M9) e come materiale futuro (M8). Cartella in
`.gitignore` (domande personali); `--no-log` per non registrare.

## 11. Codice
- Pacchetto `gold/`: `server.py`, `route.py`, `extract.py`, `verify.py`, `engine.py`,
  `log.py`, `cli.py`; `gold.py` come punto d'ingresso. Parametri come costanti in un solo
  modulo (`gold/config.py`); un file `gold.toml` solo se servirà.
- `run_eval.py`, `run_attempts.py`, `run_real.py` importano server, esecuzione, confronto e
  ciclo S2 dal pacchetto invece di averne copie.
- Test con `unittest` della libreria standard (nessuna dipendenza da installare; scelta fatta in
  implementazione al posto di pytest) per estrattore, smistamento, filtro AST, esecuzione e Job
  Object; nessuno richiede il modello: `python -m unittest discover -s tests`.

### Stato dell'implementazione (2026-12-21)
| Criterio | Esito |
|---|---|
| §12.1 (i) regressione, impostazioni del benchmark | 370 passi identici; S2 14/30 e 8/30 con gli stessi percorsi |
| §12.1 (ii) impostazioni nuove, esempi a mano | 0 FN e 0 FP nuovi; S2 14/30 e 8/30; la soglia sulla fine cambia solo esercizi falliti (massimo 237 → 177 s) |
| §5.1 (a) ripasso con esempi estratti | 0 FN nuovi; 24 FP nuovi, tutti su esercizi senza esempi estraibili (DataFrame, iteratori, `...`, prosa), dove resta la sola esecuzione |
| §5.1 (b) confronto con gli EXAMPLES | visibili 27/27, held-out 27/28 (l'escluso è in prosa), 0 sbagliati |
| §5.1 (c) domande stile LeetCode | 18/18, 0 sbagliati. **Non cieca**: scritte dopo l'estrattore |
| §4 smistamento | 0 errori su 23 reali, 60 esercizi, 10 nuove. **Non cieca**: le nuove erano note mentre si scrivevano le regole (es. "which is faster") |
| §6.4 filtro AST | 0 rifiuti su 598 codici salvati: adottato |
| §6.4 Job Object | test: memoria (3 GB rifiutati), niente processi figli, `input()` non blocca, il timeout chiude l'interprete e non solo il lanciatore |
| §11 codice comune | **in parte**: server, harness ed esecuzione stanno in `gold/` e `run_eval.py` li importa (autoverifica 60/60 invariata). Il ciclo S2 invece no: `run_attempts.py` tiene il suo (serve anche a S1/S3/S4) e il motore ha il proprio, con la soglia sulla fine; la coerenza tra i due è controllata dal ripasso (§12.1). `run_real.py` tiene il suo harness per i `check()` liberi |

## 12. Fatto quando (soglie fissate ora)
1. **Riproduzione sulle generazioni salvate**, in due passi (protocollo che vale anche per §5.1a):
   - (i) **regressione con le impostazioni del benchmark** (blocco più lungo, niente preludio
     `typing`, niente Job Object né filtro AST, soglia di tempo sull'inizio, `time_s` salvati) e
     gli `EXAMPLES` scritti a mano: **14/30 visibili e 8/30 held-out identici, tentativo per
     tentativo**. Misura che il refactoring non ha rotto niente;
   - (ii) **impostazioni nuove** (§6.1, §6.3, §6.4) e poi esempi estratti: si riportano tutte le
     decisioni che cambiano. "Falso negativo nuovo" = qualunque tentativo che passava e ora non
     passa (non solo quelli giusti sui test nascosti); si riportano anche i "falsi positivi
     nuovi" (tentativi che ora passano perché un esempio è andato perso). Soglia: **0 falsi
     negativi nuovi**;
   - negli held-out sono salvati solo gli 80 tentativi usati da S2: se una decisione cambiata
     richiede un tentativo mai generato, il caso si conta come **non riproducibile**, non si
     ricostruisce.
2. **Estrattore**: le tre misure di §5.1 superate (0 falsi negativi nuovi; 0 sbagliati e ≥ 90%
   ritrovati). L'estrattore si tara **solo sui prompt dei visibili**; gli held-out servono solo
   alla misura (b).
3. **Prova dal vivo sui 30 visibili**, dal prompt alla risposta finale con l'estrattore:
   **≥ 12/30**. La soglia tiene conto del rumore (errore standard ≈ 2.7 esercizi a 0.8) e del
   prompt diverso (§9).
4. **Domande reali**: le 23 passano dal motore senza errori; si rigiudicano solo le risposte
   cambiate rispetto al primo giro, con lo stesso criterio per domanda; nessuna domanda giusta
   diventa sbagliata.
5. Smistamento (§4) e filtro AST (§6.4) con le loro misure fatte e riportate.
6. Uso vero dell'utente: almeno 15 domande o una settimana, poi l'elenco dei difetti.

## 13. Fuori dalla v1
- **Oracolo sul codice dell'utente (v1.1)**. Trappole già note, da risolvere prima: preludio
  `typing`; metodi di `Solution`; argomenti modificati sul posto (copia a ogni chiamata);
  ordine dei set (`PYTHONHASHSEED=0`); dominio degli input generati dai type hint; funzione
  dell'utente lenta (output calcolati una volta per domanda, timeout per chiamata); "velocizza"
  non verifica la velocità (rifiutare codice identico all'originale, mostrare il guadagno di
  tempo); "correggi un crash o una lentezza" ⇒ oracolo, "correggi un risultato sbagliato" ⇒
  niente oracolo. Entra solo se copre almeno 2 delle 4 domande "oracolo" (u02, s01, s04, u10).
- Storia della conversazione · lettura da file · API e interfaccia (M6) · prompt migliorato ·
  Qwen come riserva automatica · RAG (M7) · router Dave · fine-tuning (M8) · sandbox vera ·
  esempi scritti dal modello.

## 14. Decisioni proposte all'utente
1. Verifica della v1: esempi della domanda + sola esecuzione; oracolo nella v1.1.
2. Prima la CLI, con l'invito a incollare un esempio; poi l'interfaccia.
3. Prompt dei benchmark nella v1, migliorato in un giro misurato a parte.
4. Job Object + filtro AST anti-incidenti al posto di una sandbox vera, per ora.
5. Registro locale delle domande, fuori da git.
6. **Soglia dei 3 minuti sulla fine dell'ultimo tentativo** (§6.3), se i dati salvati
   confermano che non si perde nessun esercizio risolto.

## 15. Rischi
- **Estrattore troppo generoso** → esempi sbagliati → codice giusto scartato. Mitigazione: si
  estrae solo ciò che si legge con certezza; soglia "zero sbagliati" e ripasso delle generazioni.
- **Verifica rara nell'uso vero** (le domande dell'utente non hanno esempi): l'invito a
  incollarne uno è la leva; se non basta, l'oracolo della v1.1.
- **Smistamento sbagliato** → tentativi sprecati o verifica persa. Mitigazione: §6.2 e misura.
- **Divergenza motore/benchmark**: evitata importando il codice comune dal motore (§11) e con la
  riproduzione esatta (§12.1).

## Appendice A — ramo atteso per le 23 domande reali
| Domanda | Ramo | Esempi estraibili |
|---|---|---|
| u01 subarray ranges | codice | no |
| u02 min moves speedup | codice | no (oracolo v1.1) |
| u03 pandas filter | codice | no |
| u04 interleave lists | codice | no (esempio in prosa) |
| u05 explain palindrome path | testo | — |
| u06 explain dp snippet | testo | — |
| u07 d2l train epoch | codice | no (d2l non installato: §6.2) |
| u08 jax or torch | testo | — |
| u09 permute rows | testo | — |
| u10 logistic risk/grad/hess | codice | no |
| u11 explain line search | testo | — |
| s01 debug recursion islands | codice | no |
| s02 debug two sum | codice | no (esempio in prosa: "per `[2, 7, 11, 15], 9` dovrebbe dare `[0, 1]`") |
| s03 two distinct window | codice | sì (Input/Output su una riga) |
| s04 vectorize smooth | codice | no (oracolo v1.1) |
| s05 dedupe ambiguous | codice | no |
| s06 false premise sort | testo | — |
| s07 nonexistent api | testo | — |
| s08 complexity | testo | — |
| s09 write tests | codice | no |
| s10 csv means | codice | no |
| s11 sort dict | codice | no |
| s12 flask app | codice | no (flask non installato: §6.2) |
