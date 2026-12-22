# BruMark Usage Guide

BruMark is a modular, state-of-the-art LLM benchmark system that evaluates language models across various tasks.

## Quick Start

### 1. Install Dependencies

```bash
uv sync
```

### 2. Set API Key

Set an API key for the provider you want to run (for example xAI, OpenAI, Anthropic, Google Gemini, or OpenRouter):

```bash
export XAI_API_KEY="your-xai-api-key"
export OPENAI_API_KEY="your-openai-api-key"
```

### 3. Run Benchmark

Run the benchmark with default settings (`xai/grok-4.7:high`, saving results locally to `~/.brumark/results`):

```bash
uv run ./run_benchmark.py --limit 5
```

Or pick another allowed public model:

```bash
uv run ./run_benchmark.py --model openai/gpt-6-luna:high
```

## Command Line Options

### Running Benchmarks

```bash
uv run ./run_benchmark.py [options]

Options:
  --model MODEL                  Allowed model (default: xai/grok-4.7:high)
  --api-key-file PATH            Benchmark model key file; does not replace judge credentials
  --problems-dir DIR             Built-in problems directory (default: problems)
  --extra-problems-dir DIR       Additional drop-in problems directory (repeatable)
  --results-dir DIR              JSON snapshot directory (default: ~/.brumark/results)
  --types TYPE [TYPE ...]        Problem types to run: qa, coding, analysis, writing, tools, exact, datadog_query
  --categories CAT [CAT ...]     Categories to filter
  --limit N                      Maximum number of problems to run
  --temperature T                Sampling temperature (default: 0.0)
  --max-tokens N                 Maximum tokens (default: 131072)
  --quiet                        Suppress verbose output
```

### Drop-in Custom Problems

Drop additional Markdown problem files into `~/.brumark/problems/` (organized in subdirectories matching the built-in layout such as `qa/`, `coding/`, `exact/`, `tools/`, `analysis/`, `writing/`), set `BRUMARK_PROBLEMS_DIR`, or pass `--extra-problems-dir /path/to/prompts`. Later directories override built-in problems of the same name.

### Examples

Run only Q&A problems:
```bash
uv run ./run_benchmark.py --types qa
```

Run only coding problems from a specific category:
```bash
uv run ./run_benchmark.py --types coding --categories math
```

Test with a limited set:
```bash
uv run ./run_benchmark.py --limit 5
```

Run with another allowed model:
```bash
uv run ./run_benchmark.py --model openai/gpt-6-luna:high
```

Benchmark execution supports public models across xAI (`xai/grok-4.7`, `xai/grok-4.6`, `xai/grok-4.5`), OpenAI (`gpt-6.2-*`, `gpt-6.1-*`, `gpt-6-*`, `gpt-5.6-*`, `gpt-5.5`, `gpt-5.4-*`, `gpt-5-mini`), Anthropic (`opus-5.5`, `sonnet-5.5`, `haiku-5.5`, `opus-5`, `sonnet-5`, `mythos-5.2`, `fable-5.2`, `haiku-4.5`), Google Gemini (`gemini-4-*`, `gemini-3.1-pro-preview`, `gemini-2.5-pro`), DeepSeek, Meta, Fireworks, Cerebras, Baseten, and OpenRouter. Run one model at a time with bounded within-model parallelism (`--max-workers`). Incomplete output retains parseable partial answers and token usage, receives partial credit, and remains retryable with `--continue`. Only one snapshot mutation process can run at a time. Each model can run fresh benchmark executions at most 10 times; use `--continue` after interruption to repair the current canonical run without consuming a fresh-run slot. Result metadata stores a semantic problem-content hash, so `--continue` reruns changed problems while weight-only changes are rescored without another model call. Judge-enabled QA and writing use local ground-truth matching first and call the LLM judge only when local matching fails. Default LLM judge is `openai/gpt-6-luna:low`, with `openrouter/openai/gpt-6-luna:low` fallback. New V1 executions stamp corpus version `v10`.

## Viewing Results

### List All Runs

```bash
./view_results.py list
```

### View Run Details

```bash
./view_results.py details <run_id>
```

### View Failed Tests

```bash
./view_results.py failed <run_id>
```

### Compare Models

```bash
./view_results.py compare
```

## Adding New Problems

Problems are stored as markdown files in the `problems/` directory, organized by category.

### Problem Format

```markdown
---
name: Problem Name
description: Short description of the problem
type: qa | coding | analysis
function_name: function_name  # Only for coding problems
---

# Problem

[Problem description/prompt here]

# Solution

[Expected answer or solution description]

# Test Cases

## Test Case Name
### Input
[Input specification]

### Expected Output
[Expected output]
```

### Example Q&A Problem (Single Test)

```markdown
---
name: Simple Math
description: Basic addition test
type: qa
---

# Problem

What is 2 + 2?

# Solution

- 4
- four
```

### Example Q&A Problem (Multi-Test)

Q&A problems can include multiple test cases in a single file:

```markdown
---
name: Common Misspellings
description: Correct common spelling mistakes
type: qa
metadata:
  scoring: levenshtein  # Optional, for spell-checking
---

# Problem

Correct the spelling of the following words:

# Test Cases

## case_1
recieve --> receive

## case_2
definately --> definitely

## case_3
occured --> occurred
```

**Benefits:**
- Group related questions together
- More efficient (one API call for all tests)
- Automatic partial credit
- Better organization

### Example Coding Problem

```markdown
---
name: Add Function
description: Write a function to add two numbers
type: coding
function_name: add
---

# Problem

Write a function add(x, y) that returns the sum of two numbers.

# Solution

Returns x + y

# Test Cases

```python
(2, 3) --> 5

(5, 10) --> 15

(-3, 3) --> 0
```

For longer inputs/outputs, use multiline format:

```python
([1, 2, 3], [4, 5, 6])
-->
[1, 2, 3, 4, 5, 6]

(other_input,) --> result
```
```

## Project Structure

```
brumark/
├── src/
│   ├── __init__.py
│   ├── database.py          # SQLite runtime cache management
│   ├── results_store.py     # JSON snapshot export and hydration
│   ├── problem_loader.py    # Markdown problem parser
│   ├── llm_client.py        # OpenRouter API client
│   ├── runner.py            # Main benchmark runner
│   ├── scoring.py           # Scoring utilities
│   └── evaluators/
│       ├── __init__.py
│       ├── qa_evaluator.py       # Q&A evaluation
│       ├── coding_evaluator.py   # Code execution & testing
│       └── analysis_evaluator.py # Analysis evaluation
├── problems/                # Problem files organized by category
│   ├── math/
│   ├── geography/
│   ├── coding/
│   └── animals/
├── run_benchmark.py         # Main entry point
├── view_results.py          # Results viewer
└── benchmark_results/       # Committed JSON snapshots grouped by model
```

## Problem Types

### 1. Q&A (Question & Answer)
Tests factual knowledge, reasoning, and comprehension. The model's response is compared against expected answers with fuzzy matching.

### 2. Coding
Tests code generation capabilities. The generated code is executed against test cases to verify correctness.

### 3. Analysis
Tests data analysis and reasoning capabilities. Responses are evaluated for key concepts and patterns.

## Result Storage

Local JSON snapshots under `~/.brumark/results/models/<provider>/<model>/` (or the directory passed to `--results-dir` / `BRUMARK_RESULTS_DIR`) are the source of truth. Each model owns its `run.json` and bounded result chunks. Snapshots retain only the latest active result per question; export compacts retry and invalidation history. Host commands hydrate an in-memory SQLite adapter and export JSON snapshots after mutations. Results are stored locally outside the git repository by default.

After corpus migration, annotate models already rerun against current `v10` corpus:

```bash
uv run ./scripts/annotate_benchmark_versions.py \
  --current-model openai/gpt-6-luna:high
```

To migrate a legacy SQLite database once:

```bash
uv run ./scripts/migrate_results.py --db /path/to/legacy-results.db export
```

The JSON snapshots mirror two adapter tables:

### runs
- `id`: Run identifier
- `model_name`: Model being tested
- `started_at`: Start timestamp
- `completed_at`: Completion timestamp
- `total_problems`: Number of problems
- `total_passed`: Number passed
- `total_failed`: Number failed
- `score`: Overall percentage score
- `metadata`: JSON metadata including benchmark corpus version

### results
- `id`: Result identifier
- `run_id`: Associated run
- `problem_name`: Problem name
- `problem_type`: Type (qa/coding/analysis)
- `category`: Problem category
- `prompt`: Prompt sent to model
- `response`: Model's response
- `expected`: Expected answer
- `passed`: Boolean pass/fail
- `error_message`: Error details if failed
- `execution_time`: Time taken
- `metadata`: JSON metadata

## Extending the System

### Adding New Evaluators

Create a new evaluator in `src/evaluators/`:

```python
class MyEvaluator:
    def get_system_prompt(self) -> str:
        return "System prompt for this type"
    
    def evaluate(self, problem: Problem, response: str) -> Tuple[bool, Optional[str]]:
        # Evaluation logic
        return (passed, error_message)
```

Register it in `src/runner.py`:

```python
self.evaluators = {
    'qa': QAEvaluator(),
    'coding': CodingEvaluator(),
    'analysis': AnalysisEvaluator(),
    'mynewtype': MyEvaluator(),
}
```

### Allowed Benchmark Models

Benchmark execution supports public models across xAI, OpenAI, Anthropic, Google Gemini, DeepSeek, Meta, Fireworks, Cerebras, Baseten, and OpenRouter:

```bash
uv run ./run_benchmark.py --model xai/grok-4.7:high
uv run ./run_benchmark.py --model openai/gpt-6-sol:low
uv run ./run_benchmark.py --model openai/gpt-6-luna:low
uv run ./run_benchmark.py --model anthropic/sonnet-5.5:high
uv run ./run_benchmark.py --model google/gemini-4-neon:high
```

## Tips

1. **Start Small**: Test with `--limit 5` when trying new models
2. **Run Budget**: Each allowed model has at most 10 fresh runs; use `--continue` to repair current run without consuming a slot
3. **Temperature**: Keep temperature at `0.0` for reproducible results
4. **Retries**: The system automatically retries failed API calls with exponential backoff
5. **Progress**: Use tqdm progress bars to track long-running benchmarks
6. **Storage**: Results save locally to `~/.brumark/results` by default (override with `BRUMARK_RESULTS_DIR` or `--results-dir`)

## Troubleshooting

### API Key Issues
```bash
# Make sure the key is exported
echo $OPENROUTER_API_KEY

# Or set it inline
OPENROUTER_API_KEY=your-key ./run_benchmark.py
```

### Rate Limits
If you hit rate limits, reduce concurrency or add delays between requests.

### Failed Tests
Use `./view_results.py failed <run_id>` to see detailed error messages and model responses.
