#!/usr/bin/env -S uv run
"""Download the pinned Kevala decision packs and verify their exact bytes."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess

import requests

MANIFEST = Path(__file__).parent / "src/decisions/local_models.json"
DEFAULT_CACHE = Path.home() / ".cache/brumark/decisions/models"


def verify(path, spec):
    if not path.exists() or path.stat().st_size != spec["pack"]:
        return False
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    return digest == spec["packSha256"]


def download(name, spec, directory):
    path = directory / f"{name}-q8.kevala"
    if verify(path, spec):
        print(f"{name}: verified cached pack", flush=True)
        return path
    if "hosted" not in spec:
        subprocess.run(
            [
                "uv",
                "run",
                str(MANIFEST.parents[2] / "build_decision_models.py"),
                "--model",
                name,
                "--cache-dir",
                str(directory),
            ],
            check=True,
        )
        if not verify(path, spec):
            raise ValueError(f"{name}: built pack size or SHA-256 does not match")
        return path
    temporary = path.with_suffix(".partial")
    print(f"{name}: downloading {spec['pack']:,} bytes", flush=True)
    with requests.get(spec["hosted"], stream=True, timeout=(30, 120)) as response:
        response.raise_for_status()
        with temporary.open("wb") as target:
            for chunk in response.iter_content(4 * 1024 * 1024):
                target.write(chunk)
    if not verify(temporary, spec):
        raise ValueError(f"{name}: downloaded pack size or SHA-256 does not match")
    temporary.replace(path)
    print(f"{name}: SHA-256 verified", flush=True)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE)
    parser.add_argument(
        "--model",
        choices=("all", *json.loads(MANIFEST.read_text())["models"]),
        default="all",
    )
    args = parser.parse_args()
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    models = json.loads(MANIFEST.read_text())["models"]
    if args.model != "all":
        models = {args.model: models[args.model]}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [
            pool.submit(download, name, spec, args.cache_dir)
            for name, spec in models.items()
        ]
        for future in futures:
            future.result()


if __name__ == "__main__":
    main()
