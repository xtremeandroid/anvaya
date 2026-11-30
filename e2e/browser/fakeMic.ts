import type { Page } from "@playwright/test";
import { readFileSync } from "fs";
import { join } from "path";

/** Replace the microphone with a WebAudio stream the test can "speak" recorded WAVs into. */
export async function installFakeMic(page: Page) {
  // surface the speech detector's decisions in the test output
  page.on("console", (m) => { if (m.text().startsWith("[vad]")) console.log(`    ${m.text()}`); });
  await page.addInitScript(() => {
    const w = window as any;
    w.__anvayaDebug = true;
    let ctx: AudioContext | null = null;
    let dest: MediaStreamAudioDestinationNode | null = null;
    const ensure = () => {
      if (!ctx) {
        ctx = new AudioContext();
        dest = ctx.createMediaStreamDestination();
      }
      return { ctx: ctx!, dest: dest! };
    };
    navigator.mediaDevices.getUserMedia = async () => ensure().dest.stream;
    w.__say = async (b64: string) => {
      const { ctx, dest } = ensure();
      await ctx.resume();
      const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
      const buf = await ctx.decodeAudioData(bytes.buffer);
      const src = ctx.createBufferSource();
      const gain = ctx.createGain();
      gain.gain.value = 1.6;
      src.buffer = buf;
      src.connect(gain).connect(dest);
      src.start();
      await new Promise((r) => (src.onended = r));
    };
  });
}

/** Wait until Anvaya is listening, then speak a fixture. */
export async function speak(page: Page, fixture: string) {
  await page.waitForFunction(() => (window as any).__anvayaListening === true, null, { timeout: 60_000 });
  await page.waitForTimeout(300);
  const b64 = readFileSync(join(__dirname, "..", "fixtures", `${fixture}.wav`)).toString("base64");
  await page.evaluate((d) => (window as any).__say(d), b64);
}
