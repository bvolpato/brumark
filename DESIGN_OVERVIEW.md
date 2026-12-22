# BruMark Design Overview

## 1. Introduction

BruMark is a modern, comprehensive benchmarking system designed to evaluate Large Language Models (LLMs) across a diverse range of problem types. It aims to provide a reliable, comparable, and cost-effective way to assess model performance in coding, question answering, reasoning, and other domains. The system includes a robust execution engine, a flexible evaluator framework, and a user-friendly web dashboard for analysis.

## 2. System Architecture

The system follows a split architecture with a Python-based backend for heavy lifting (benchmarking, evaluation, database management) and a modern React-based frontend for data visualization and interaction.

### High-Level Components

1.  **Benchmark Engine (Python)**: Handles model interaction, problem loading, execution, and evaluation.
2.  **API Layer (Flask)**: Exposes benchmark results and metadata to the frontend.
3.  **Result Storage (JSON + SQLite)**: Commits JSON snapshots, uses in-memory host adapters, and hydrates a container-local serving cache.
4.  **Frontend (React)**: Provides the user interface for viewing rankings, details, and comparisons.

## 3. Project Structure & Legacy Migration

The project is currently undergoing a structural migration to better separate concerns.

-   **`src/` (Legacy Core)**: Contains the original implementation of runners, evaluators, and database logic. These modules are currently used by the CLI tools (`run_benchmark.py`).
-   **`backend/` (New Architecture)**: Represents the future structure of the backend, modularized into `api`, `database`, `evaluators`, `llm`, etc. The Flask API (`backend/api/routes.py`) utilizes this structure (specifically `backend.database`) but some CLI tools still reference `src`.
-   **`frontend/`**: Contains the React application code.

## 4. Key Components

### 4.1 Benchmark Runner
-   **Concurrency**: Supports parallel execution of problems using `concurrent.futures` to maximize throughput.
-   **Resilience**: Implements retry logic with exponential backoff for API calls to handle transient failures.
-   **Sandboxing**: Executes generated code in a controlled environment (though currently runs locally, future versions may enhance isolation).

### 4.2 Evaluators
The evaluation logic is modular, allowing for specialized handling of different problem types:
-   **Coding Evaluator**: Executes generated code against defined test cases. Checks for correctness, syntax errors, and execution timeouts.
-   **QA Evaluator**: Uses fuzzy matching (Levenshtein distance) and template matching (regex-based with numeric tolerance) to validate answers.
-   **Writing/Analysis Evaluators**: employ more complex verification strategies, potentially using LLM-as-a-judge (verifier) approaches.

### 4.3 Data Storage (JSON + SQLite)
Data is persisted as model-owned JSON snapshots under `~/.brumark/results/models/<provider>/<model>/` by default (overridable via `BRUMARK_RESULTS_DIR`, `BRUMARK_DATA_DIR`, or `--results-dir`). Each model directory contains `run.json` and bounded result chunks with latest active result per question. Export compacts retry and invalidation history. Host commands hydrate an in-memory SQLite adapter. Container startup hydrates `/app/benchmark_results.db` as a disposable serving cache; no host `.db` is created.
-   **`runs` Table**: Stores high-level summary of a benchmark session (Model name, timestamps, total score, cost).
-   **`results` Table**: Stores detailed outcome for each problem (Prompt, response, expected output, pass/fail status, execution time, tokens, cost).

### 4.4 Web Interface
A modern dashboard built with React 19 and Tailwind CSS 4.
-   **Leaderboard**: Podium-style ranking of models based on average scores and cost-efficiency.
-   **Run Details**: Deep dive into specific runs, filtering by problem type or status.
-   **Comparison View**: Side-by-side diff of two runs to identify regressions or improvements.
-   **Visualizations**: Charts and stats for category breakdown.

## 5. Functional Requirements

1.  **Model Benchmarking**:
    -   Route allowed benchmark models through direct OpenAI Responses API calls.
    -   Configurable parameters (temperature, max tokens).
    -   Track token usage and calculate costs.

2.  **Problem Execution**:
    -   Load problems from Markdown files with YAML front-matter.
    -   Support multiple problem types: `coding`, `bugfix`, `qa`, `reasoning`, `spelling`, `conversions`, `datetime`, `extraction`, `writing`, `exact`, `datadog_query`.
    -   Handle "unordered" output comparison for sets/lists.

3.  **Result Management**:
    -   Persist latest active result per question to committed JSON snapshots.
    -   Allow deleting runs.
    -   Support manual result updates (correcting false negatives).

4.  **Analysis & Reporting**:
    -   View aggregated rankings.
    -   Inspect individual failures with full prompt/response context.
    -   Compare performance between models or versions of the same model.

## 6. Non-Functional Requirements

1.  **Performance**:
    -   Efficient concurrent execution of benchmarks.
    -   Fast UI loading times using optimized queries and React Query caching.

2.  **Reliability**:
    -   Graceful handling of API rate limits and timeouts.
    -   Deterministic JSON snapshot export and SQLite cache hydration.

3.  **Usability**:
    -   Clean, dark-themed UI.
    -   Intuitive navigation and filtering.
    -   Clear error reporting for failed tests.

4.  **Extensibility**:
    -   Easy addition of new problem types via new Evaluator classes.
    -   Simple Markdown format for adding new problems.

## 7. Technology Stack

### Backend
-   **Language**: Python 3.11+
-   **Package Manager**: uv
-   **Web Framework**: Flask (with flask-cors)
-   **Result Storage**: JSON snapshots with in-memory host adapters and a container-local SQLite serving cache
-   **LLM Provider**: OpenRouter API
-   **Testing**: pytest

### Frontend
-   **Framework**: React 19
-   **Build Tool**: Vite 7
-   **Styling**: Tailwind CSS v4
-   **State/Data Fetching**: TanStack Query v5
-   **Routing**: React Router v7
-   **Language**: TypeScript

## 8. Future Roadmap

1.  **Architecture Consolidation**: Fully migrate all CLI tools (`run_benchmark.py`) to use the `backend/` package structure and remove `src/`.
2.  **Enhanced Sandboxing**: Implement Docker-based or stronger isolation for running untrusted code generated by models.
3.  **Live Updates**: Implement WebSockets or polling for real-time benchmark progress in the UI.
4.  **CSV Export**: Ability to export selected result reports as CSV.
