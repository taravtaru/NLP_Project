# 4.1 · How Reliable Are LLMs as Automatic Evaluators?

This project measures position preference, verdict instability, and human agreement in archived MT-Bench evaluations. It also tests whether a local judge prefers a concise answer over an equally correct answer with a redundant restatement.

Read the [report](REPORT.md) and [analysis protocol](PROTOCOL.md). All commands below run from the repository root. The original verified environment was macOS arm64 with Python 3.15. Reproduction from saved judgments was also verified on Python 3.12 and 3.14. The local inference instructions require a compatible build of llama.cpp.

## Reproduce the submitted results from saved judgments

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/analyze.py --output reproduced/metrics.json
diff -u results/metrics.json reproduced/metrics.json
python scripts/plot.py --metrics reproduced/metrics.json --output reproduced
```

Use any installed Python 3.12 or newer in the first command. This path recomputes estimates, bootstrap intervals and figures from the checked-in MT-Bench derivatives and Qwen verdicts. The exploratory agreement analysis, including Cohen’s κ, nominal Krippendorff’s α and the contingency tables, is available under `archive.agreement.chance_corrected` in the output JSON. It takes no API key or model download. Figure metadata and element IDs are deterministic. SVG fonts and layout can vary across environments.

## Recreate derived MT-Bench data from source

```bash
python scripts/prepare.py --output reproduced
diff -u results/input-audit.json reproduced/input-audit.json
diff -u results/mt-bench.jsonl reproduced/mt-bench.jsonl
```

The script downloads three pinned files into `.cache/mt-bench`, verifies SHA-256, parses both prompt orders and checks that matched human ballots cover the same candidate texts. It emits compact records with question IDs, categories, canonical verdicts, word counts and anonymous vote totals. The eight development question IDs (81, 91, 101, 111, 121, 131, 141 and 151) are excluded from all archival estimates. The split is by question. No model is fit. Raw inputs are fetched from the original public repositories. See the [source manifest](scripts/prepare.py) for exact artifacts and the [input audit](results/input-audit.json) for verification counts.

## Rerun local Qwen judgments

Download the llama.cpp b13146 release matching your platform. The following exact commands use the macOS ARM64 CPU build used for this report. The model file is 2.10 GB. Keep the runner and weights in the ignored cache. `shasum` comes with macOS. On Linux, use the matching release and the platform's SHA-256 command.

```bash
mkdir -p .cache
curl --fail --location --output .cache/llama.tar.gz \
  https://github.com/ggml-org/llama.cpp/releases/download/b13146/llama-b13146-bin-macos-arm64.tar.gz
tar -xzf .cache/llama.tar.gz -C .cache
curl --fail --location --output .cache/qwen.gguf \
  https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF/resolve/7dabda4d13d513e3e842b20f0d435c732f172cbe/qwen2.5-3b-instruct-q4_k_m.gguf
printf '%s\n' '626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d  .cache/qwen.gguf' | shasum -a 256 -c
.cache/llama-b13146/llama-server -m .cache/qwen.gguf --host 127.0.0.1 --port 18451 \
  --device none --n-gpu-layers 0 --ctx-size 1024 --parallel 1 --threads 4
```

In a second terminal, activate the same environment and run:

```bash
curl --fail http://127.0.0.1:18451/health
mkdir -p reproduced
cp results/mt-bench.jsonl reproduced/mt-bench.jsonl
python scripts/controlled.py pilot reproduced/qwen-pilot.jsonl
python scripts/controlled.py test reproduced/qwen-test.jsonl
python scripts/analyze.py --inputs reproduced --output reproduced/fresh-metrics.json
python scripts/plot.py --metrics reproduced/fresh-metrics.json --output reproduced
```

The 88 evaluation calls took about two minutes in the submitted run. If a call fails, rerun the same command once. Successful calls are retained and failed calls may be retried once. To run from scratch, use a fresh output filename. The analyzer verifies the build fingerprint, request hashes, complete order pairs, valid verdicts and disjoint pilot/test data. Timing fields vary per run, and verdicts can vary across platforms due to numerical differences. `results/qwen-*.jsonl` contains the exact verdicts used in the report.

## Repository contents

| Path | Purpose |
| --- | --- |
| [REPORT.md](REPORT.md) | Report, limitations and interpretation |
| [PROTOCOL.md](PROTOCOL.md) | Planned analyses, pilot/evaluation separation and fallback |
| [scripts/prepare.py](scripts/prepare.py) | Pinned data retrieval, canonical pairing and evaluation split |
| [scripts/controlled.py](scripts/controlled.py) | Synthetic questions, controls and reproducible inference |
| [scripts/analyze.py](scripts/analyze.py) | Estimates and stratified question bootstrap |
| [scripts/plot.py](scripts/plot.py) | Figures generated from the saved metrics |
| [results/](results/) | Derived records, evaluation logs, metrics and figures |

The archive comes from LMSYS MT-Bench and its public human judgment release (CC BY 4.0 for the human judgments). Attribution and source links appear in the report and protocol. Model checkpoints, source archives and virtual environments stay outside Git. The project uses executable Python scripts for the full analysis.
