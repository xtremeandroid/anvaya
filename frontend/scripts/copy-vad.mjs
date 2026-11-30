// Copy the Silero VAD model, its audio worklet and the onnxruntime wasm into public/vad so the
// speech detector is served by our own app (works offline / in docker, no third-party CDN).
import { copyFileSync, mkdirSync } from "node:fs";
const out = "public/vad";
mkdirSync(out, { recursive: true });
const files = [
  ["node_modules/@ricky0123/vad-web/dist/silero_vad_v5.onnx", "silero_vad_v5.onnx"],
  ["node_modules/@ricky0123/vad-web/dist/vad.worklet.bundle.min.js", "vad.worklet.bundle.min.js"],
  ["node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.wasm", "ort-wasm-simd-threaded.wasm"],
  ["node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.mjs"],
];
for (const [from, to] of files) copyFileSync(from, `${out}/${to}`);
console.log(`copied ${files.length} VAD assets to ${out}`);
