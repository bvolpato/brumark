#!/bin/bash
# BruMark - Model Benchmark Script
# Run evals for selected models

echo "BruMark - Model Benchmark Script"
echo "================================="
echo ""

# List of models to benchmark
models=(
    "xai/grok-4.7:high"
    "openai/gpt-6-luna:high"
    "anthropic/sonnet-5.5:high"
    
    # Free models
    # "nvidia/nemotron-3-super-120b-a12b:free"
    # "poolside/laguna-m.1:free"
    # "openai/gpt-oss-120b:free"
    # "z-ai/glm-4.5-air:free"
)

success_count=0
fail_count=0
skipped_models=()

# Run benchmark for each model
# Using bounded parallelism and retry delays
for model in "${models[@]}"; do
    echo "=========================================="
    echo "Running benchmark for: $model"
    echo "=========================================="
    
    if timeout 7200 uv run ./run_benchmark.py --model "$model" --temperature 0.1 --timeout 120 --retries 3 --retry-delay 10 --max-workers 8; then
        ((success_count++))
        echo "✓ Completed: $model"
    else
        exit_code=$?
        ((fail_count++))
        skipped_models+=("$model (exit $exit_code)")
        echo "✗ Failed: $model (exit code: $exit_code)"
        echo "  Continuing with next model..."
    fi
    echo ""
done

echo "=========================================="
echo "BENCHMARK RUN COMPLETE"
echo "=========================================="
echo "  Successful: $success_count"
echo "  Failed: $fail_count"

if [ ${#skipped_models[@]} -gt 0 ]; then
    echo ""
    echo "  Failed models:"
    for m in "${skipped_models[@]}"; do
        echo "    - $m"
    done
fi

echo ""
echo "View results with:"
echo "  uv run ./view_results.py ranking   # Sorted ranking table"
echo "  uv run ./view_results.py compare   # Detailed comparison"
