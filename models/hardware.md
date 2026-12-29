# Profilo hardware (rilevato il 2026-12-19)

| Componente | Valore |
|---|---|
| Macchina | Microsoft Surface Laptop 4 |
| CPU | AMD Ryzen 5 (Surface Edition), 6 core / 12 thread |
| GPU | AMD Radeon integrata (memoria condivisa con la RAM, nessuna VRAM dedicata) |
| RAM | 8 GB (7.5 GB utilizzabili) |
| Disco libero | ~84 GB su C: |
| OS | Windows 11 Home |
| Software | Python 3.12, Git. llama.cpp b13468 in `tools/` (installato il 2026-12-19, vedi `models/catalog.md`) |

## Cosa significa per i modelli

Windows con un browser aperto usa già 3–4 GB: per il modello restano realisticamente
**3.5–4.5 GB**.

Regola di calcolo: dimensione file ≈ parametri × bit per peso / 8; in esecuzione si
aggiungono KV-cache (cresce con il context) e runtime, ~0.5–1.5 GB.

| Taglia | Q4_K_M (~4.8 bit) | Esito atteso su questa macchina |
|---|---|---|
| 0.5–1.5 B | 0.4–1.1 GB | fluido, utile per routing e compiti semplici |
| 3–4 B | 2.0–2.6 GB | **zona ideale**: buona qualità, velocità usabile |
| 7–9 B | 4.4–5.5 GB | al limite: possibile chiudendo tutto, context corto, lento |
| ≥ 12 B | > 7 GB | non eseguibile; si può solo **archiviare** su disco |

- Un modello alla volta **in memoria**: sul disco ce ne possono stare molti, e le
  specializzazioni si alternano (qualche secondo di caricamento per cambiare).
- La velocità su questa CPU è limitata dalla banda della RAM: ordine di grandezza di pochi
  token/s per un 7B e una decina o più per un 3B. Misurati in Q4_K_M: ~19 tok/s per un 2.5B,
  8–10 per un 3–4B (`models/benchmarks.md`).
- La GPU integrata con Vulkan è più lenta della CPU (6.5 contro 10.1 tok/s): si usa la CPU.
- Fine-tuning: su questa macchina solo esperimenti didattici (LoRA su modelli ~0.5–0.8B, ad
  es. Qwen3.5-0.8B, CPU, ore di calcolo; la GPU AMD integrata non è utilizzabile per
  l'addestramento su Windows). Per un fine-tuning utile (LoRA/QLoRA su 2–4B) si usano GPU
  gratuite: Kaggle Notebooks o Google Colab (T4, 16 GB). Attenzione: la T4 non ha bf16 nativo
  (si usa fp16) e per la famiglia Qwen3.5 Unsloth sconsiglia il QLoRA 4-bit (serve LoRA,
  ~10 GB per il 4B). Il risultato si porta in locale come GGUF. Vedi M8 in `docs/ROADMAP.md`.
