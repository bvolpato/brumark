import { Kevala } from "/runtime/index.js";

const manifest = await (await fetch("/manifest")).json();
const status = document.querySelector("#status");
let engine = null;
let model = null;
const show = (message) => { status.textContent = message; };
window.decisionWorker = { model: null, error: null, completed: 0 };

async function load(name) {
  if (engine && model === name) return;
  engine?.dispose();
  engine = null;
  model = null;
  show(`Loading ${name}...`);
  const spec = manifest.models[name];
  engine = await Kevala.load({
    model: { ...spec, name, hosted: `${location.origin}/models/${name}.kevala` },
    from: "pack",
    backend: "webgpu",
    cache: false,
    stateCache: false,
    onProgress: (progress) => show(`${name}: ${progress.message || progress.phase}`),
  });
  if (engine.info.backend !== "webgpu") throw new Error("A hardware WebGPU backend is required");
  model = name;
  window.decisionWorker.model = name;
  show(`Ready: ${name}\n${JSON.stringify(engine.info, null, 2)}`);
}

async function loop() {
  show("Ready. Waiting for a model request.");
  while (true) {
    const next = await fetch("/worker/next");
    if (next.status === 204) continue;
    if (!next.ok) throw new Error(`Worker queue HTTP ${next.status}`);
    const job = await next.json();
    let result;
    try {
      await load(job.model);
      if (job.operation === "load") {
        result = { model: job.model, runtime: engine.info };
      } else {
        const start = performance.now();
        const answer = await engine.decide(job.state, job.questions);
        result = {
          ...answer,
          model: job.model,
          native_model: answer.model,
          runtime: engine.info,
          runtime_timing: engine.lastTiming,
          inference_seconds: (performance.now() - start) / 1000,
        };
        window.decisionWorker.completed += 1;
      }
      window.decisionWorker.error = null;
    } catch (error) {
      result = { error: String(error), model: job.model, runtime: engine?.info };
      window.decisionWorker.error = String(error);
    }
    const completed = await fetch(`/worker/result/${job.id}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(result),
    });
    show(JSON.stringify({ model, completed: window.decisionWorker.completed, error: window.decisionWorker.error, lastResultAccepted: completed.status }, null, 2));
  }
}

loop().catch((error) => {
  window.decisionWorker.error = String(error);
  show(`Worker stopped: ${error}`);
});
