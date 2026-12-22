// Measure native token limits before scoring. This does not run model inference.
import { open, readFile, writeFile } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { homedir } from 'node:os';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const root = resolve(import.meta.dirname, '..');
const engineDir = resolve(process.argv[2] || `${homedir()}/githubworkspace/kevala`);
const { parseSegments } = await import(pathToFileURL(`${engineDir}/js/src/wasm.js`));
const { parseKevBatch } = await import(pathToFileURL(`${engineDir}/js/src/gpu-kev.js`));
const { kevGpuLayouts } = await import(pathToFileURL(`${engineDir}/js/src/kev-layout.js`));
const cacheDir = `${homedir()}/.cache/brumark/decisions/models`;
const manifest = JSON.parse(await readFile(`${root}/src/decisions/local_models.json`, 'utf8'));
const requests = JSON.parse(execFileSync('uv', ['run', 'python', '-c',
  'import json; from src.decisions.adapters import DecisionAdapter; from src.decisions.corpus import load_decision_cases; a=DecisionAdapter("typesafe",api_key="unused"); print(json.dumps([a.payload(c) for c in load_decision_cases()]))',
], { cwd: root, encoding: 'utf8' }));

async function audit(name) {
  const file = await open(`${cacheDir}/${name}-q8.kevala`, 'r');
  const prefix = Buffer.alloc(16);
  await file.read(prefix, 0, 16, 0);
  const headerBytes = 16 + prefix.readUInt32LE(8);
  const json = Buffer.alloc(headerBytes - 16);
  await file.read(json, 0, json.length, 16);
  const header = JSON.parse(json.toString());
  const { instance } = await WebAssembly.instantiate(await readFile(`${engineDir}/js/src/kevala-relaxed.wasm`), {});
  const x = instance.exports;
  const enc = new TextEncoder();
  const dec = new TextDecoder();
  const mem = () => new Uint8Array(x.memory.buffer);
  const error = () => dec.decode(mem().subarray(x.kevala_error_ptr() >>> 0, (x.kevala_error_ptr() >>> 0) + x.kevala_error_len()));
  const output = () => mem().subarray(x.kevala_out_ptr() >>> 0, (x.kevala_out_ptr() >>> 0) + x.kevala_out_len()).slice();
  function input(text, operation) {
    const value = enc.encode(text);
    const ptr = x.kevala_alloc(value.length) >>> 0;
    mem().set(value, ptr);
    try { if (operation(ptr, value.length)) throw new Error(error()); return output(); }
    finally { x.kevala_free(ptr, value.length); }
  }
  x.kevala_init();
  // The WebGPU coordinator split keeps large model trunks outside wasm32.
  const layout = name === 'laya' ? null : kevGpuLayouts(header, headerBytes)[0];
  const total = layout ? layout.total : (await file.stat()).size;
  const ptr = x.kevala_alloc(total) >>> 0;
  if (layout) mem().set(layout.prefix, ptr);
  const pieces = layout ? layout.pieces : [0, 0, total, 1, 0];
  try {
    for (let i = 0; i < pieces.length; i += 5) {
      const [source, destination, size, rows, stride] = pieces.slice(i, i + 5);
      if (rows !== 1 || stride !== 0) throw new Error('Expected whole coordinator tensors');
      for (let at = 0; at < size;) {
        const n = Math.min(4 * 1024 * 1024, size - at);
        const { bytesRead } = await file.read(mem().subarray(ptr + destination + at, ptr + destination + at + n), 0, n, source + at);
        if (!bytesRead) throw new Error('Truncated model pack');
        at += bytesRead;
      }
    }
  } finally { await file.close(); }
  if (x.kevala_engine_load(ptr, total)) throw new Error(error());
  const count = text => JSON.parse(dec.decode(input(text, x.kevala_tokenize))).length;
  const cfg = header.config;
  const cases = requests.map(({ state, questions }) => {
    const [id, q] = Object.entries(questions)[0];
    const stateTokens = count(state);
    let row = { id, primitive: q.type, full_state_tokens: stateTokens };
    if (name === 'laya') {
      const options = q.type === 'choice' ? Object.entries(q.criteria).map(([k, v]) => `${k}: ${v}`)
        : q.type === 'score' ? q.criteria.map((v, i) => `level ${i}: ${v}`)
          : ['false: no, the statement does not hold', 'true: yes, the statement holds'];
      const fullOptions = options.map(text => 1 + count(` ${text}`));
      let keptOptions = fullOptions.map(n => Math.min(n, 49));
      if (cfg.head_max_len - keptOptions.reduce((a, b) => a + b, 0) < 16) {
        const per = Math.max(4, Math.floor((cfg.head_max_len - 16) / options.length));
        keptOptions = keptOptions.map(n => Math.min(n, per));
      }
      const optionSum = keptOptions.reduce((a, b) => a + b, 0);
      const fullInstructions = count(`${q.type} question: ${q.instructions}`);
      const keptInstructions = Math.min(fullInstructions, Math.max(8, cfg.head_max_len - optionSum));
      const room = Math.max(0, cfg.max_len - optionSum - keptInstructions - 4);
      const prepared = parseSegments(new Uint32Array(input(JSON.stringify({ requests: [{ state, questions }] }), x.kevala_prepare).buffer));
      row = { ...row, native_input_tokens: prepared.tokens,
        kept_state_tokens: Math.min(room, stateTokens), state_truncated: stateTokens > room,
        full_instruction_tokens: fullInstructions, kept_instruction_tokens: keptInstructions,
        instruction_truncated: fullInstructions > keptInstructions,
        full_option_tokens: fullOptions, kept_option_tokens: keptOptions,
        options_truncated: fullOptions.some((n, i) => n > keptOptions[i]),
      };
      if (row.native_input_tokens !== optionSum + keptInstructions + row.kept_state_tokens + 4) throw new Error(`${id}: tokenizer audit does not match native preparation`);
    } else {
      const batch = parseKevBatch(new Uint32Array(input(JSON.stringify({ requests: [{ state, questions }] }), x.kevala_kev_prepare).buffer));
      row = { ...row, native_input_tokens: batch.T1 + batch.T2, kept_state_tokens: name.startsWith('kev-') ? Math.min(stateTokens, (cfg.max_state ?? 8192) - 1) : stateTokens,
        state_truncated: name.startsWith('kev-') && stateTokens > (cfg.max_state ?? 8192) - 1,
        instruction_truncated: false, options_truncated: false };
    }
    row.any_truncated = row.state_truncated || row.instruction_truncated || row.options_truncated;
    return row;
  });
  const summary = Object.fromEntries(['state_truncated', 'instruction_truncated', 'options_truncated', 'any_truncated'].map(key => [key, cases.filter(c => c[key]).length]));
  summary.max_native_input_tokens = Math.max(...cases.map(c => c.native_input_tokens));
  summary.case_count = cases.length;
  console.log(name, summary);
  return { config: cfg, pack_sha256: manifest.models[name].packSha256, summary, cases };
}

const identity = JSON.parse(execFileSync('uv', ['run', 'python', '-c',
  'import json; from src.benchmark_suite import SUITES; from src.decisions.corpus import load_decision_cases; from src.decisions.runner import corpus_digest; print(json.dumps({"revision":SUITES["decisions_v1"]["corpus_revision"],"corpus_sha256":corpus_digest(load_decision_cases())}))',
], { cwd: root, encoding: 'utf8' }));
const result = { ...identity, engine_commit: manifest.engine_commit, method: 'Native Kevala tokenizer and preparation exports; no inference or fitted prompt changes', models: {} };
for (const name of Object.keys(manifest.models)) {
  result.models[name] = await audit(name);
  global.gc?.();
}
await writeFile(`${root}/reports/decisions_v1_local_context.json`, `${JSON.stringify(result, null, 2)}\n`);
