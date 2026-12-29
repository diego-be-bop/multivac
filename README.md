# Multivac

How useful can a small language model be on an ordinary laptop, offline, with 8 GB of RAM and no GPU?

Multivac is my attempt to answer with measurements. It contains a benchmark of 60 Python exercises, tests of four
quantised models (three small dense ones and Bienenelfe Mini, a mixture of experts that turned out too large for 8 GB of RAM), and **Gold**: an engine and a desktop app that run the winner locally and check its code before showing it.

Work in progress.

## What I found

Best configuration per model, one attempt per exercise, Q4_K_M quantisation, CPU only (Ryzen 5):

| Model | Solved | Median time per answer |
|---|---|---|
| Qwen3.5-4B | 20/60 | 54 s |
| MiniCPM5-2B | 16/60 | 15–18 s |

(Granite 4.2 3B stopped at the first 24 exercises: 10/24, like MiniCPM5, but slower.)

I chose the smaller, faster model and spent the saved time on more attempts: up to 8 answers within 3 minutes, keeping the first
one that passes the examples written in the question.

| MiniCPM5-2B | 30 visible | 30 held-out | Total |
|---|---|---|---|
| One attempt | 10 | 6 | 16/60 |
| Up to 8 attempts + check on the examples | 14 | 8 | **22/60** |

**How to read this.** I had fixed a threshold of +3 on the held-out exercises before running them, and the gain was +2. So the
improvement is not proven by my own rule. I kept the method because it never lost an exercise and costs only time.

### Other results

- **The checker is the bottleneck, not the number of attempts.** Of the attempts that passed the examples, 38% (visible) and
  60% (held-out) were still wrong.
- **Longer reasoning made it worse here**: 4/30 instead of 10/30, because half of the answers fell into loops.
- **The integrated GPU was slower than the CPU** (6.5 against 10.1 tokens/s, with Granite).
- **`llama-server`'s prompt cache changed the answers** at equal seed, depending on the previous questions. It is now off.
- MiniCPM5-2B also runs on an iPhone XS, in a separate app: about 15 tokens/s reading and 7.5 writing.
- In real use most questions contain no examples, so the extra attempts rarely start. This is the main open problem.

With 60 exercises, differences of a few points are weak evidence. Full tables: [`models/benchmarks.md`](models/benchmarks.md).

## How Gold works

```
question -> code or text? -> examples in the question? -> up to 8 attempts, each one executed -> answer + label
```

Every answer says how far it was checked: "passes 2 examples", "loads without errors, no example to check", "not verified".
Generated code runs in a separate process with a timeout, a memory limit (Windows Job Object) and a filter for risky
operations. This prevents accidents; **it is not a sandbox**.

## Running it

Windows and Python 3.12. Model weights and llama.cpp are not included.

1. Create `.venv` and install the requirements:
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -r evals\requirements.txt -r app\requirements.txt
   ```
2. Put the Windows CPU build of [llama.cpp](https://github.com/ggml-org/llama.cpp/releases) (I used b13468) in `tools\llama-cpu\`.
3. Put `MiniCPM5-2B-Q4_K_M.gguf` (1.56 GB, from [openbmb/MiniCPM5-2B-GGUF](https://huggingface.co/openbmb/MiniCPM5-2B-GGUF)) in `models\weights\`.

| Command | What it does |
|---|---|
| `.venv\Scripts\python gold.py "question"` | one question from the terminal |
| `.venv\Scripts\pythonw gold_app.pyw` | the desktop app |
| `.venv\Scripts\python -m unittest discover -s tests` | the tests (no model needed) |
| `.venv\Scripts\python scripts\run_eval.py --self-check` | checks the 60 exercises against their reference solutions |

## Repository

`gold/` engine · `app/` desktop app (pywebview) · `evals/` exercises and raw results · `scripts/` measurement scripts ·
`models/` protocols and results · `docs/` specifications.

Code comments and internal documents are in Italian. They sometimes mention material that is not published here, such as the
set of real questions, the reviews and the papers. The model was called "Cutie" until 22 December 2026.

## AI assistance

Built with Claude Code.

## Licence

[PolyForm Noncommercial 1.0.0](LICENSE): you may read, run, change and share this code for noncommercial purposes.
For commercial use, ask me first. The bundled fonts keep their SIL Open Font License (`app/web/fonts/`).
