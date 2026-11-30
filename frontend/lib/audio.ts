// Browser voice I/O: mic with noise suppression, neural speech detection (Silero VAD, so fans,
// clicks and coughs are ignored) with an energy fallback, barge-in, 16 kHz WAV encoding, and
// playback of server TTS (or browser speechSynthesis when the server has no voice).
import { BCP47 } from "./api";

export type ListenResult = { kind: "speech"; wav: Blob; ms: number } | { kind: "silence" } | { kind: "noisy" };

const FRAME_MS = 50;
const START_MS = 150;        // speech must last this long to count
const END_MS = 900;          // trailing quiet that ends an utterance (elders pause; <800 cuts them off)
const SILENCE_MS = 8000;     // nobody spoke
const MAX_UTTER_MS = 15000;  // hard cap; never-ending sound = noisy room
const BARGE_MS = 400;        // real speech needed to interrupt Anvaya (noise never does)
// Silero speech probability: start above SPEECH_ON, end only after it stays below SPEECH_OFF
const SPEECH_ON = 0.6;
const SPEECH_ON_WHILE_SPEAKING = 0.85; // stricter while Anvaya talks (speaker echo)
const SPEECH_OFF = 0.35;
const PREROLL_MS = 800;       // audio kept from before speech is confirmed (Silero confirms ~200-300 ms late)

export class VoiceIO {
  private ctx!: AudioContext;
  private stream!: MediaStream;
  private analyser!: AnalyserNode;
  private proc!: ScriptProcessorNode;
  private buf = new Float32Array(2048);
  private floor = 0.008;
  private recording = false;
  private chunks: Float32Array[] = [];
  private preroll: Float32Array[] = [];
  private audioEl: HTMLAudioElement | null = null;
  private speaking = false;
  private bargedIn = false;
  private levelCb: ((l: number) => void) | null = null;
  private timer: ReturnType<typeof setInterval> | null = null;
  private onFrame: ((rms: number) => void) | null = null;
  private vad: { destroy?: () => void; pause?: () => void } | null = null;
  private vadReady = false;
  private prob = 0; // latest Silero speech probability (0..1)
  level = 0;

  async init() {
    this.stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
    });
    this.ctx = new AudioContext();
    const src = this.ctx.createMediaStreamSource(this.stream);
    this.analyser = this.ctx.createAnalyser();
    this.analyser.fftSize = 2048;
    src.connect(this.analyser);
    this.proc = this.ctx.createScriptProcessor(4096, 1, 1);
    src.connect(this.proc);
    this.proc.connect(this.ctx.destination);
    const prerollFrames = Math.ceil((PREROLL_MS / 1000) * this.ctx.sampleRate / 4096);
    this.proc.onaudioprocess = (e) => {
      const d = new Float32Array(e.inputBuffer.getChannelData(0));
      if (this.recording) this.chunks.push(d);
      else {
        this.preroll.push(d);
        if (this.preroll.length > prerollFrames) this.preroll.shift();
      }
      e.outputBuffer.getChannelData(0).fill(0);
    };
    this.timer = setInterval(() => this.tick(), FRAME_MS);
    this.initVad(); // loads in the background; energy detection covers the first moments
  }

  /** Silero VAD on the same mic stream. If it can't load, we keep the energy detector. */
  private async initVad() {
    try {
      const { MicVAD } = await import("@ricky0123/vad-web");
      const vad = await MicVAD.new({
        model: "v5",
        baseAssetPath: "/vad/",
        onnxWASMBasePath: "/vad/",
        getStream: async () => this.stream,
        pauseStream: async () => {},
        resumeStream: async (st: MediaStream) => st,
        startOnLoad: true,
        onFrameProcessed: (p: { isSpeech: number }) => { this.prob = p.isSpeech; },
      });
      if (!this.stream?.active) { vad.destroy?.(); return; }
      this.vad = vad;
      this.vadReady = true;
      (window as unknown as { __anvayaVad?: boolean }).__anvayaVad = true; // test hook
    } catch (e) {
      console.warn("Silero VAD unavailable, using energy detection", e);
    }
  }

  /** Is this frame someone talking? Silero decides when loaded; loudness alone otherwise. */
  private voiced(rms: number) {
    const loud = rms > this.threshold();
    if (!this.vadReady) return loud;
    return loud && this.prob >= (this.speaking ? SPEECH_ON_WHILE_SPEAKING : SPEECH_ON);
  }

  /** Has the talking stopped? (hysteresis: a short dip inside a word doesn't end it) */
  private unvoiced(rms: number) {
    if (!this.vadReady) return rms <= this.threshold();
    return this.prob < SPEECH_OFF || rms <= this.floor * 2;
  }

  onLevel(cb: (l: number) => void) { this.levelCb = cb; }

  private threshold() {
    const base = Math.max(this.floor * 3, 0.015);
    return this.speaking ? base * 2.5 : base; // stricter while Anvaya talks (speaker echo)
  }

  private tick() {
    this.analyser.getFloatTimeDomainData(this.buf);
    let s = 0;
    for (let i = 0; i < this.buf.length; i++) s += this.buf[i] * this.buf[i];
    const rms = Math.sqrt(s / this.buf.length);
    this.level = rms;
    if (rms < this.threshold() && !this.recording) this.floor = this.floor * 0.97 + rms * 0.03;
    this.levelCb?.(Math.min(1, rms / (this.threshold() * 3)));
    this.onFrame?.(rms);
  }

  /** Play Anvaya's line. Resolves exactly once: when finished, or when the patient barges in.
   *  Barge-in only for server audio: browser speechSynthesis bypasses echo cancellation, so the
   *  mic would hear Anvaya herself. */
  play(audioB64: string | null, text: string, lang: string, opts: { bargeIn?: boolean } = {}): Promise<{ bargedIn: boolean }> {
    const allowBarge = opts.bargeIn !== false; // short acks ("Achha.") never start a recording
    this.bargedIn = false;
    this.speaking = true;
    let above = 0;
    let settled = false;
    return new Promise((resolve) => {
      const handler = (rms: number) => {
        if (this.voiced(rms)) above += FRAME_MS; else above = 0;
        if (above >= BARGE_MS && !this.bargedIn) {
          this.bargedIn = true;
          this.startRecording();
          done();
          this.stopPlayback();
        }
      };
      const done = () => {
        if (settled) return; // late onerror/onend/AbortError after barge-in must not touch listen()
        settled = true;
        this.speaking = false;
        if (this.onFrame === handler) this.onFrame = null;
        resolve({ bargedIn: this.bargedIn });
      };
      if (audioB64) {
        if (allowBarge) this.onFrame = handler;
        const a = new Audio("data:audio/wav;base64," + audioB64);
        this.audioEl = a;
        a.onended = done;
        a.onerror = done;
        a.play().catch(done);
      } else if ("speechSynthesis" in window) {
        const u = new SpeechSynthesisUtterance(text);
        u.lang = BCP47[lang] || "hi-IN";
        const voices = speechSynthesis.getVoices();
        const v = voices.find((x) => x.lang === u.lang) || voices.find((x) => x.lang.startsWith(lang));
        if (v) u.voice = v;
        u.rate = 0.92;
        u.onend = done;
        u.onerror = done;
        speechSynthesis.cancel();
        speechSynthesis.speak(u);
        // Safety net: some voices never fire onend
        setTimeout(done, Math.max(4000, text.length * 120));
      } else done();
    });
  }

  stopPlayback() {
    if (this.audioEl) { this.audioEl.pause(); this.audioEl = null; }
    if (typeof window !== "undefined" && "speechSynthesis" in window) speechSynthesis.cancel();
  }

  private startRecording() {
    this.chunks = [...this.preroll];
    this.preroll = [];
    this.recording = true;
  }

  /** Wait for one utterance. If the patient barged in, recording already started. */
  listen(): Promise<ListenResult> {
    return new Promise((resolve) => {
      let waited = 0, above = 0, quiet = 0, utter = 0;
      let inSpeech = this.recording; // barge-in carried over
      if (!inSpeech) { this.preroll = []; }
      const w = window as unknown as { __anvayaListening?: boolean };
      w.__anvayaListening = true; // test hook: E2E waits on this before "speaking"
      const finish = (r: ListenResult) => { w.__anvayaListening = false; this.onFrame = null; this.recording = false; resolve(r); };
      this.onFrame = (rms) => {
        if (!inSpeech) {
          waited += FRAME_MS;
          above = this.voiced(rms) ? above + FRAME_MS : 0;
          if (above >= START_MS) { inSpeech = true; this.startRecording(); }
          else if (waited >= SILENCE_MS) finish({ kind: "silence" });
          return;
        }
        utter += FRAME_MS;
        quiet = this.unvoiced(rms) ? quiet + FRAME_MS : 0;
        if (quiet >= END_MS) finish({ kind: "speech", wav: this.encodeWav(), ms: utter - quiet });
        else if (utter >= MAX_UTTER_MS) finish({ kind: "noisy" });
      };
    });
  }

  cancelListen() { this.onFrame = null; this.recording = false; }

  private encodeWav(): Blob {
    const total = this.chunks.reduce((n, c) => n + c.length, 0);
    const pcm = new Float32Array(total);
    let o = 0;
    for (const c of this.chunks) { pcm.set(c, o); o += c.length; }
    this.chunks = [];
    const ratio = this.ctx.sampleRate / 16000;
    const outLen = Math.floor(pcm.length / ratio);
    const view = new DataView(new ArrayBuffer(44 + outLen * 2));
    const w = (off: number, s: string) => { for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i)); };
    w(0, "RIFF"); view.setUint32(4, 36 + outLen * 2, true); w(8, "WAVE"); w(12, "fmt ");
    view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
    view.setUint32(24, 16000, true); view.setUint32(28, 32000, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
    w(36, "data"); view.setUint32(40, outLen * 2, true);
    for (let i = 0; i < outLen; i++) {
      const start = Math.floor(i * ratio), end = Math.min(pcm.length, Math.floor((i + 1) * ratio));
      let acc = 0;
      for (let k = start; k < end; k++) acc += pcm[k];
      const v = Math.max(-1, Math.min(1, acc / Math.max(1, end - start)));
      view.setInt16(44 + i * 2, v < 0 ? v * 0x8000 : v * 0x7fff, true);
    }
    return new Blob([view], { type: "audio/wav" });
  }

  close() {
    this.stopPlayback();
    this.cancelListen();
    if (this.timer) clearInterval(this.timer);
    try { this.vad?.destroy?.(); } catch { /* already gone */ }
    this.vad = null; this.vadReady = false;
    this.stream?.getTracks().forEach((t) => t.stop());
    this.ctx?.close().catch(() => {});
  }
}
