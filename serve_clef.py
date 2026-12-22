#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12,<3.14"
# dependencies = [
#     "torch==2.13.0",
#     "torchvision==0.28.0",
#     "transformers==5.14.1",
#     "bitsandbytes==0.49.2",
#     "accelerate==1.14.0",
#     "huggingface-hub==1.26.0",
#     "safetensors==0.8.0",
#     "pillow>=12",
#     "flask>=3.1.3",
# ]
# ///
"""Serve pinned Cloudflare decision weights with their native SystemOne head."""

import argparse
import importlib.util
import re
import threading
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("clef", "clef-flash"), default="clef-flash")
    parser.add_argument(
        "--revision", required=True, help="Immutable Hugging Face commit"
    )
    parser.add_argument("--quantization", choices=("nf4", "bf16"), default="nf4")
    parser.add_argument("--port", type=int, default=8768)
    parser.add_argument("--max-length", type=int, default=16384)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.revision):
        parser.error("--revision must be a full 40-character commit hash")
    if not 1 <= args.max_length <= 16384 or not 1 <= args.port <= 65535:
        parser.error("Use an input limit of 1 to 16384 tokens and a valid port")

    import torch
    import transformers
    from flask import Flask, jsonify, request
    from huggingface_hub import snapshot_download
    from transformers import BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise SystemExit("A CUDA GPU is required")
    torch.set_num_threads(2)
    model_id = f"Cloudflare/{args.model}"
    path = Path(snapshot_download(model_id, revision=args.revision))
    spec = importlib.util.spec_from_file_location(
        "clef_release", path / "joint_schema_model.py"
    )
    module = importlib.util.module_from_spec(spec)
    import sys

    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    kwargs = {}
    if args.quantization == "nf4":
        # The decision head indexes token rows in lm_head; keep those in BF16.
        kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16,
            llm_int8_skip_modules=["lm_head"],
        )
    print(f"Loading {model_id}@{args.revision} ({args.quantization})", flush=True)
    model, processor = module.load_release_model(
        path, device="cuda", dtype=torch.bfloat16, **kwargs
    )
    if args.quantization == "nf4" and not getattr(
        model.language_model, "is_loaded_in_4bit", False
    ):
        raise SystemExit("The requested four-bit backbone was not loaded")
    if model.language_model.get_output_embeddings().weight.dtype != torch.bfloat16:
        raise SystemExit("The lexical output embeddings must remain BF16")
    identity = {
        "status": "ok",
        "model": model_id,
        "revision": args.revision,
        "quantization": args.quantization,
        "max_length": args.max_length,
        "gpu": torch.cuda.get_device_name(0),
        "compute_capability": list(torch.cuda.get_device_capability(0)),
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
        "cuda_version": torch.version.cuda,
        "runtime": {
            "backend": "transformers-bitsandbytes",
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "cuda": torch.version.cuda,
        },
        "backbone_weight_memory_bytes": model.language_model.get_memory_footprint(),
        "joint_head_weight_memory_bytes": sum(
            tensor.numel() * tensor.element_size()
            for tensor in (*model.head.parameters(), *model.head.buffers())
        ),
        "quantization_scope": (
            "Backbone linear layers excluding lm_head; joint head and output embeddings BF16"
            if args.quantization == "nf4"
            else "All weights BF16"
        ),
    }
    lock = threading.Lock()
    app = Flask(__name__)

    @app.get("/health")
    def health():
        return jsonify(
            **identity,
            gpu_allocated_bytes=torch.cuda.memory_allocated(),
            gpu_process_peak_allocated_bytes=torch.cuda.max_memory_allocated(),
        )

    @app.post("/v1/systemone")
    def systemone():
        body = request.get_json()
        if not isinstance(body, dict) or body.get("model") != model_id:
            return jsonify(error="Request model does not match the loaded weights"), 400
        if "state" not in body or not isinstance(body.get("questions"), dict):
            return jsonify(error="state and questions are required"), 400
        if body.get("images") or body.get("videos"):
            return jsonify(
                error="This benchmark server accepts text and JSON state"
            ), 400
        try:
            with lock, torch.inference_mode():
                # The reference encoder truncates state, so reject oversized
                # requests before passing them to the native inference function.
                encoded = module.encode_record(
                    processor.tokenizer,
                    body,
                    max_length=1_000_000,
                    processor=processor,
                )
                if len(encoded.input_ids) > args.max_length:
                    return jsonify(error="Input exceeds the pinned context limit"), 413
                answer = module.systemone(
                    model, processor, body, max_length=args.max_length
                )
                answer["inference"] = {
                    "revision": args.revision,
                    "quantization": args.quantization,
                    "input_truncated": False,
                }
                return jsonify(answer)
        except (ValueError, KeyError, TypeError) as error:
            return jsonify(error=str(error)), 422
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            return jsonify(error="CUDA memory exhausted"), 413

    print(identity, flush=True)
    app.run(host="127.0.0.1", port=args.port, threaded=True)


if __name__ == "__main__":
    main()
