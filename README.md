# BruMark

BruMark is an open-source LLM benchmark harness, curated question corpus, and interactive web dashboard for evaluating public models across coding, debugging, Q&A, exact reasoning, data analysis, writing, tool use, query authoring, and structured decision tasks.

Results are stored locally on your machine under `~/.brumark/results` by default and are not tracked in git.

## Suites

- **V1 (`v1`, default):** 306 multi-category problems under `problems/` covering Q&A, coding, bugfix, exact matching, analysis, writing, tool use, and Datadog query authoring.
- **Decisions V1 (`decisions_v1`):** 211 frozen single-question probabilistic decision cases under `problems/decisions_v1/` (100 software engineering cases plus 111 public JevBench hard cases) evaluated with native decision APIs (`run_decisions.py`) or local models (`run_local_decisions.py`). See [docs/decisions-v1.md](docs/decisions-v1.md).

## Quick Start

### 1. Install dependencies

```bash
uv sync
cd frontend && pnpm install && pnpm run build && cd ..
```

### 2. Configure provider API keys

Export the API key for the provider you want to evaluate:

```bash
# xAI API (direct https://api.x.ai/v1/responses)
export XAI_API_KEY="..."

# Other supported direct providers
export OPENAI_API_KEY="..."
export ANTHROPIC_API_KEY="..."
export GEMINI_API_KEY="..."
export OPENROUTER_API_KEY="..."
```

### 3. Run a benchmark

By default, results are written to `~/.brumark/results` (overridable with `BRUMARK_RESULTS_DIR`, `BRUMARK_DATA_DIR`, or `--results-dir`):

```bash
# Quick smoke run on xAI Grok 4.7 (high reasoning)
uv run ./run_benchmark.py --model xai/grok-4.7:high --limit 5

# Full V1 run on xAI Grok 4.7
uv run ./run_benchmark.py --model xai/grok-4.7:high

# Resume / repair an interrupted or partial run without consuming a fresh-run slot
uv run ./run_benchmark.py --model xai/grok-4.7:high --continue

# Run other public models
uv run ./run_benchmark.py --model openai/gpt-6.2-astra:high
uv run ./run_benchmark.py --model anthropic/opus-5.5:high
uv run ./run_benchmark.py --model google/gemini-4-neon:high
```

You can also run a single problem interactively without saving to disk:

```bash
uv run ./run_single.py --problem "Your Problem Name" --models xai/grok-4.7:high,openai/gpt-6-luna:high
```

### 4. View results and start the dashboard

```bash
# CLI summaries (reads ~/.brumark/results by default)
uv run ./view_results.py ranking
uv run ./view_results.py list
uv run ./view_results.py compare

# Start the web UI on http://127.0.0.1:5000
uv run ./view_results.py web --no-browser
```

To merge multiple result stores (for example across machines), pass `--additional-results-dir` (repeatable; later sources win by model):

```bash
uv run ./view_results.py \
  --results-dir ~/.brumark/results \
  --additional-results-dir /path/to/other-machine/results \
  web --no-browser
```

## Drop-in Custom Prompts & Portability

BruMark makes it easy to keep private or machine-specific prompts outside the repository and run them anywhere:

1. **Drop-in folder (`~/.brumark/problems/`):** Place Markdown problem files in subdirectories matching the corpus layout (for example `~/.brumark/problems/qa/my_case.md`, `~/.brumark/problems/coding/my_task.md`, `~/.brumark/problems/exact/my_check.md`). They are automatically loaded alongside the built-in `problems/` directory.
2. **Environment variable (`BRUMARK_PROBLEMS_DIR`):** Set one or more colon-separated directories to load automatically.
3. **CLI flag (`--extra-problems-dir`):** Pass repeatable `--extra-problems-dir /path/to/prompts` to `run_benchmark.py` or `run_single.py`. If a drop-in problem has the same name as a built-in problem, the later directory overrides the earlier one.
4. **Custom pricing overlay (`~/.brumark/model_pricing.json`):** Optionally override or extend `src/model_pricing.json` locally without modifying tracked files.

### Local State Layout (`~/.brumark`)

```text
~/.brumark/
├── results/              # Default JSON snapshot store (BRUMARK_RESULTS_DIR)
├── problems/             # Optional drop-in custom problems (BRUMARK_PROBLEMS_DIR)
└── model_pricing.json    # Optional local pricing overlay
```

Set `BRUMARK_DATA_DIR` to relocate the entire state directory.

## xAI Direct API Support

BruMark connects directly to the xAI Responses API (`https://api.x.ai/v1/responses`, overridable via `XAI_BASE_URL`) using `XAI_API_KEY`:

- `xai/grok-4.7` and `xai/grok-4.7:{low,medium,high,xhigh}`
- `xai/grok-4.6` and `xai/grok-4.6:{low,medium,high,xhigh}`
- `xai/grok-4.5` and `xai/grok-4.5:{minimal,low,medium,high,xhigh,max}`
- `xai/grok-4.20`, `xai/grok-4.3`

Token usage, cached input tokens, reasoning tokens, and cost estimates are recorded directly from xAI API responses.

## Architecture & Development

See [USAGE.md](USAGE.md) for CLI options and [DESIGN_OVERVIEW.md](DESIGN_OVERVIEW.md) for architecture details.

### Running Tests

```bash
# Python backend and harness tests
uv run --locked pytest -v

# Frontend lint, tests, and production build
cd frontend
pnpm install --frozen-lockfile
pnpm run lint
pnpm test
pnpm run build
```

## License

MIT
