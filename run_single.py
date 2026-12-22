#!/usr/bin/env python3
"""Script to run a single problem across multiple models for debugging."""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.results_store import default_extra_problems_dirs
from src.runner import BenchmarkRunner


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Run a single problem across multiple models")
    parser.add_argument(
        '--problem',
        type=str,
        required=True,
        help='Name of the problem to run (exact match)'
    )
    parser.add_argument(
        '--models',
        type=str,
        required=True,
        help='Comma-separated list of models to test'
    )
    parser.add_argument(
        '--problems-dir',
        type=str,
        default='problems',
        help='Directory containing problem files (default: problems)'
    )
    parser.add_argument(
        '--extra-problems-dir',
        action='append',
        default=[],
        help='Additional drop-in problems directory (repeatable)'
    )
    
    args = parser.parse_args()
    
    models = [m.strip() for m in args.models.split(',') if m.strip()]
    extra_problems_dirs = [*default_extra_problems_dirs(), *args.extra_problems_dir]
    
    print(f"Loading problems from {args.problems_dir}...")
    
    # Create a temporary runner just to load the problem
    dummy_runner = BenchmarkRunner(
        db_path=":memory:",
        problems_dir=args.problems_dir,
        extra_problems_dirs=extra_problems_dirs,
    )
    all_problems = dummy_runner.loader.load_all_problems()
    
    target_problem = None
    for p in all_problems:
        if p.name == args.problem:
            target_problem = p
            break
            
    if not target_problem:
        print(f"Error: Problem '{args.problem}' not found!")
        sys.exit(1)
        
    print(f"Found problem: {target_problem.name} ({target_problem.type})")
    
    for model in models:
        print(f"\n{'='*60}")
        print(f"Running on model: {model}")
        print(f"{'='*60}")
        
        runner = BenchmarkRunner(
            model=model,
            db_path=":memory:", # dry-run: don't save to the real DB
            problems_dir=args.problems_dir,
            extra_problems_dirs=extra_problems_dirs,
            max_workers=1
        )
        
        try:
            # We bypass the normal run_benchmark to run just this one problem without creating a real run entry
            evaluator = runner.evaluators.get(target_problem.type)
            if not evaluator:
                print(f"No evaluator found for type {target_problem.type}")
                continue
                
            system_prompt = evaluator.get_system_prompt(target_problem) if target_problem.type != 'tools' else "You are an AI assistant that uses tools."
            
            if target_problem.type == 'tools':
                res = runner._run_tools_problem(target_problem, evaluator, system_prompt, 0, True)
            else:
                # Basic mock needed for other types
                res = runner._run_problem(target_problem, verbose=True)
                
            print(f"\nPassed: {res['passed']}")
            print(f"Score: {res['score']}")
            if res.get('error_message'):
                print(f"Error: {res['error_message']}")
            print(f"Tokens: {res['total_tokens']}")
            print("\nConversation/Output:")
            print("-" * 40)
            print(res['response'])
            print("-" * 40)
            
        except Exception as e:
            print(f"Failed to run model {model}: {e}")
        finally:
            # Clean up processes/threads
            if hasattr(runner, 'close'):
                runner.close()

if __name__ == '__main__':
    main()
