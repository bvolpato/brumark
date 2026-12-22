#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["huggingface-hub"]
# ///
"""Build and verify decision packs from pinned upstream checkpoints."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "src/decisions/local_models.json").read_text())


def verify(path, spec):
    if not path.exists() or path.stat().st_size != spec["pack"]:
        return False
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest() == spec["packSha256"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model",
        required=True,
        choices=[name for name, spec in MANIFEST["models"].items() if "build" in spec],
    )
    parser.add_argument(
        "--converter-dir", type=Path, default=Path.home() / "githubworkspace/kevala"
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=Path.home() / ".cache/brumark/decisions/models",
    )
    args = parser.parse_args()
    spec = MANIFEST["models"][args.model]
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    output = args.cache_dir / f"{args.model}-q8.kevala"
    if verify(output, spec):
        print(f"{args.model}: verified cached pack", flush=True)
        return
    converter = args.converter_dir.resolve()
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=converter, text=True
    ).strip()
    changes = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        cwd=converter,
        text=True,
    ).strip()
    if revision != MANIFEST["converter_commit"] or changes:
        raise ValueError(
            "Use a clean Kevala checkout at the manifest's converter commit"
        )
    cargo = Path.home() / ".cargo/bin/cargo"
    cargo = str(cargo) if cargo.exists() else shutil.which("cargo")
    if cargo is None:
        raise RuntimeError("Install Rust before building decision packs")
    subprocess.run(
        [cargo, "build", "--release", "-p", "kevala-cli", "--jobs", "2"],
        cwd=converter,
        check=True,
    )
    checkpoint = snapshot_download(
        spec["repo"],
        revision=spec["revision"],
        max_workers=1,
        allow_patterns=[
            "*.json",
            "*.safetensors",
            "*.jinja",
            "LICENSE*",
            "merges.txt",
            "vocab.json",
        ],
    )
    temporary = output.with_suffix(".partial")
    subprocess.run(
        [
            str(converter / "target/release/kevala"),
            "convert",
            checkpoint,
            "--readout",
            "direct-options",
            "--name",
            args.model,
            "--source",
            spec["repo"],
            "--revision",
            spec["revision"],
            "--base-source",
            spec["repo"],
            "--base-revision",
            spec["revision"],
            "--license",
            spec["license"],
            "--method-revision",
            spec["build"]["method_revision"],
            "-o",
            str(temporary),
        ],
        cwd=converter,
        check=True,
    )
    if not verify(temporary, spec):
        raise ValueError(
            f"{args.model}: built pack size or SHA-256 does not match the manifest"
        )
    temporary.replace(output)
    print(f"{args.model}: built pack and verified SHA-256", flush=True)


if __name__ == "__main__":
    main()
