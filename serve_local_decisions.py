#!/usr/bin/env -S uv run
"""Serve verified decision packs through one resident Kevala WebGPU worker."""

import argparse
from dataclasses import dataclass, field
import hashlib
import json
import logging
from pathlib import Path
import platform
import queue
import subprocess
import threading
import time
import uuid

from flask import Flask, jsonify, request, send_from_directory

from download_decision_models import DEFAULT_CACHE, MANIFEST, verify


@dataclass
class Job:
    payload: dict
    event: threading.Event = field(default_factory=threading.Event)
    result: dict | None = None


class WorkerQueue:
    def __init__(self, provenance, timeout=600):
        self.provenance = provenance
        self.timeout = timeout
        self.jobs = {}
        self.pending = queue.Queue(maxsize=8)
        self.lock = threading.Lock()
        self.last_seen = None
        self.active_model = None
        self.info = None

    def submit(self, payload):
        identifier = uuid.uuid4().hex
        job = Job(payload)
        with self.lock:
            self.jobs[identifier] = job
        try:
            self.pending.put_nowait(identifier)
        except queue.Full:
            with self.lock:
                self.jobs.pop(identifier, None)
            return {"error": "The local worker queue is full"}, 503
        completed = job.event.wait(self.timeout)
        with self.lock:
            self.jobs.pop(identifier, None)
        if not completed:
            return {
                "error": "The local worker timed out. Check the worker page before another request."
            }, 504
        return job.result, 500 if job.result.get("error") else 200

    def next_job(self):
        self.last_seen = time.time()
        while True:
            try:
                identifier = self.pending.get(timeout=20)
            except queue.Empty:
                return None
            with self.lock:
                job = self.jobs.get(identifier)
            if job is not None:
                return {"id": identifier, **job.payload}

    def finish(self, identifier, result):
        self.last_seen = time.time()
        with self.lock:
            job = self.jobs.get(identifier)
            if job is None:
                return False
            self.info = result.get("runtime", self.info)
            if not result.get("error"):
                self.active_model = job.payload["model"]
            job.result = result
            job.event.set()
        return True


def create_app(engine_dir, cache_dir, *, timeout=600):
    manifest = json.loads(MANIFEST.read_text())
    commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=engine_dir, text=True
    ).strip()
    dirty = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        cwd=engine_dir,
        text=True,
    ).strip()
    if commit != manifest["engine_commit"] or dirty:
        raise ValueError("Use a clean Kevala checkout at the pinned engine commit")
    for name, spec in manifest["models"].items():
        if not verify(cache_dir / f"{name}-q8.kevala", spec):
            raise ValueError(
                f"Missing or invalid pack: {name}. Run download_decision_models.py."
            )
    files = {}
    for path in sorted((engine_dir / "js/src").rglob("*")):
        if path.is_file():
            with path.open("rb") as source:
                files[str(path.relative_to(engine_dir))] = hashlib.file_digest(
                    source, "sha256"
                ).hexdigest()
    provenance = {
        **manifest,
        "engine_files_sha256": files,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "quantization": "int8, block size 32",
        "cross_request_state_cache": False,
    }
    worker = WorkerQueue(provenance, timeout)
    app = Flask(__name__)
    # Option order is part of the native readout contract, especially for SemIf.
    app.json.sort_keys = False
    app.extensions["decision_worker"] = worker

    @app.get("/health")
    def health():
        return jsonify(
            active_model=worker.active_model,
            worker_last_seen=worker.last_seen,
            runtime=worker.info,
            pending=len(worker.jobs),
        )

    @app.get("/manifest")
    def get_manifest():
        return jsonify(provenance)

    @app.get("/runtime/<path:filename>")
    def runtime(filename):
        return send_from_directory(engine_dir / "js/src", filename)

    @app.get("/models/<name>.kevala")
    def model_pack(name):
        if name not in manifest["models"]:
            return jsonify(error="Unknown model"), 404
        return send_from_directory(cache_dir, f"{name}-q8.kevala", conditional=True)

    @app.get("/")
    def worker_page():
        return '<!doctype html><meta charset="utf-8"><title>BruMark local decision worker</title><h1>Local decision worker</h1><pre id="status">Starting...</pre><script type="module" src="/worker.js"></script>'

    @app.get("/worker.js")
    def worker_script():
        return send_from_directory(
            Path(__file__).parent / "src/decisions", "local_worker.js"
        )

    @app.get("/worker/next")
    def next_job():
        item = worker.next_job()
        return jsonify(item) if item else ("", 204)

    @app.post("/worker/result/<identifier>")
    def result(identifier):
        return ("", 204) if worker.finish(identifier, request.get_json()) else ("", 410)

    @app.post("/v1/models/<name>/load")
    def load(name):
        if name not in manifest["models"]:
            return jsonify(error="Unknown model"), 400
        result, status = worker.submit({"operation": "load", "model": name})
        return jsonify(result), status

    @app.post("/v1/decisions")
    def decide():
        payload = request.get_json()
        if not isinstance(payload, dict) or set(payload) != {
            "model",
            "state",
            "questions",
        }:
            return jsonify(error="Supply only model, state, and typed questions"), 400
        if payload["model"] not in manifest["models"] or not isinstance(
            payload["questions"], dict
        ):
            return jsonify(error="Unknown model or invalid questions"), 400
        result, status = worker.submit({"operation": "decide", **payload})
        return jsonify(result), status

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine-dir", type=Path, default=Path.home() / "githubworkspace/kevala"
    )
    parser.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    app = create_app(args.engine_dir.resolve(), args.cache_dir.resolve())
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    print(
        f"Open http://127.0.0.1:{args.port}/ in the shared agent Chrome. Keep the worker page open.",
        flush=True,
    )
    app.run(host="127.0.0.1", port=args.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
