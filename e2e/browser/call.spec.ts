import { expect, test } from "@playwright/test";
import { installFakeMic, speak } from "./fakeMic";

const API = process.env.ANVAYA_API || "http://localhost:8000";

async function patientId(request: any, name: string) {
  const ps = await (await request.get(`${API}/patients`)).json();
  return ps.find((p: any) => p.name === name).id as number;
}

test.beforeEach(async ({ request }) => {
  // reset Kamla's stock so the low-stock path is deterministic
  const ps = await (await request.get(`${API}/patients`)).json();
  const k = ps.find((p: any) => p.name === "Kamla Sharma");
  for (const m of k.medicines) {
    const stock = { Metformin: 40, Amlodipine: 4, Thyroxine: 60 }[m.brand as string];
    if (stock !== undefined) await request.patch(`${API}/medicines/${m.id}`, { data: { stock, active: true } });
  }
});

test("B1 landing page lists patients and links", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Kamla Sharma")).toBeVisible();
  await expect(page.getByText("Lakshmi Iyer")).toBeVisible();
  await expect(page.getByText("Caregiver dashboard")).toBeVisible();
  await page.screenshot({ path: "screens/landing.png", fullPage: true });
});

test("B2 caregiver rings → patient accepts → Hindi voice conversation → dashboard updates", async ({ page, context, request }) => {
  const kamla = await patientId(request, "Kamla Sharma");
  await page.goto("/dashboard");
  await expect(page.getByText("Family dashboard")).toBeVisible();
  await page.screenshot({ path: "screens/dashboard.png", fullPage: true });
  // Ring the *morning* call explicitly: "Ring now" picks the slot from the clock, and only the
  // morning slot has Amlodipine, which this script expects.
  expect((await request.post(`${API}/patients/${kamla}/ring?slot=morning`)).ok()).toBeTruthy();

  const phone = await context.newPage();
  await installFakeMic(phone);
  await phone.goto(`/call/${kamla}`);
  await expect(phone.getByText("Anvaya is calling…")).toBeVisible({ timeout: 15_000 });
  await phone.screenshot({ path: "screens/incoming.png" });
  await phone.getByRole("button", { name: "Accept" }).click();
  await expect(phone.getByText(/Namaste Sharma ji, main Anvaya/).first()).toBeVisible();

  await speak(phone, "hi_haan_bolo");
  await expect(phone.getByText("Metformin, safed gol goli, le li?").first()).toBeVisible();
  await phone.screenshot({ path: "screens/call-in-progress.png" });
  await speak(phone, "hi_le_li");
  await expect(phone.getByText("Amlodipine, chhoti peeli goli, le li?").first()).toBeVisible();
  await speak(phone, "hi_nahi_li");
  await expect(phone.getByText("Koi baat nahi. Kyun reh gayi?").first()).toBeVisible();
  await speak(phone, "hi_chakkar");
  await expect(phone.getByText("Kab se?").first()).toBeVisible();
  await phone.screenshot({ path: "screens/call-kab-se.png" });
  await phone.getByRole("button", { name: "End call" }).click();
  await expect(phone.getByText("Call ended")).toBeVisible();

  await page.bringToFront();
  await page.reload();
  await expect(page.getByText(/reports dizziness/).first()).toBeVisible({ timeout: 15_000 });
  const today = (await (await request.get(`${API}/patients/${kamla}`)).json()).today;
  const am = today.find((t: any) => t.brand === "Amlodipine" && t.slot === "morning" || t.brand === "Amlodipine");
  expect(am.status).toBe("missed");
  expect(am.reason).toBe("side_effect");
  await expect(page.getByText(/side effect/).first()).toBeVisible();
  await page.screenshot({ path: "screens/dashboard-after-call.png", fullPage: true });
});

test("B3 patient calls Anvaya in Tamil with a red flag → urgent alert on dashboard", async ({ page, context, request }) => {
  const lakshmi = await patientId(request, "Lakshmi Iyer");
  const phone = await context.newPage();
  await installFakeMic(phone);
  await phone.goto(`/call/${lakshmi}`);
  await phone.getByRole("button", { name: "Call Anvaya" }).click();
  await expect(phone.getByText(/வணக்கம்/).first()).toBeVisible();
  await speak(phone, "ta_breathless");
  await expect(phone.getByText(/108/).first()).toBeVisible();
  await expect(phone.getByText("Call ended")).toBeVisible();
  await phone.screenshot({ path: "screens/red-flag.png" });

  await page.goto("/dashboard");
  await expect(page.getByText(/breathlessness/i).first()).toBeVisible();
  await expect(page.getByText(/Urgent/).first()).toBeVisible();
  await page.screenshot({ path: "screens/dashboard-urgent.png", fullPage: true });
  await page.getByRole("button", { name: "Acknowledge" }).first().click();
});

test("B4 silence → 'Aap sun rahe hain?'", async ({ context, request }) => {
  const kamla = await patientId(request, "Kamla Sharma");
  const phone = await context.newPage();
  await installFakeMic(phone);
  await phone.goto(`/call/${kamla}`);
  await phone.getByRole("button", { name: "Call Anvaya" }).click();
  await expect(phone.getByText(/Boliye, kya baat hai/).first()).toBeVisible();
  await expect(phone.getByText(/Aap sun rahe hain\?/).first()).toBeVisible({ timeout: 40_000 });
  await phone.getByRole("button", { name: "End call" }).click();
});

test("B5 inbound concern in Hindi is recorded", async ({ context, request }) => {
  const kamla = await patientId(request, "Kamla Sharma");
  const phone = await context.newPage();
  await installFakeMic(phone);
  await phone.goto(`/call/${kamla}`);
  await phone.getByRole("button", { name: "Call Anvaya" }).click();
  await speak(phone, "hi_knee");
  await expect(phone.getByText(/Aur kuch batana hai\?/).first()).toBeVisible();
  await speak(phone, "hi_bas");
  await expect(phone.getByText("Call ended")).toBeVisible();
});

test("B6 schedule & medicine editor saves stock", async ({ page }) => {
  await page.goto("/dashboard");
  await page.getByRole("button", { name: "Schedule & medicines" }).first().click();
  const stockInputs = page.locator('input[type="number"]');
  await expect(stockInputs.first()).toBeVisible();
  await page.screenshot({ path: "screens/editor.png" });
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("button", { name: "Save" })).toHaveCount(0);
});

test("B7 doctor report renders", async ({ page, request }) => {
  const kamla = await patientId(request, "Kamla Sharma");
  await page.goto(`/report/${kamla}`);
  await expect(page.getByText(/Amlodipine/).first()).toBeVisible();
  await expect(page.getByText("Print / Save PDF")).toBeVisible();
  await page.screenshot({ path: "screens/report.png", fullPage: true });
  await page.emulateMedia({ media: "print" });
  await page.pdf({ path: "screens/report.pdf", format: "A4", printBackground: true });
});

test("B8 background noise (fan, knocks) is ignored; real speech still works", async ({ context, request }) => {
  const kamla = await patientId(request, "Kamla Sharma");
  const phone = await context.newPage();
  await installFakeMic(phone);
  let turnsSent = 0;
  // count only turns that carry recorded audio (the 8 s "silence" event is fine)
  phone.on("request", (r) => {
    if (r.method() === "POST" && /\/calls\/\d+\/turn$/.test(r.url()) && (r.postDataBuffer()?.toString("latin1") || "").includes('name="audio"')) turnsSent++;
  });
  await phone.goto(`/call/${kamla}`);
  await phone.getByRole("button", { name: "Call Anvaya" }).click();
  await expect(phone.getByText(/Boliye, kya baat hai/).first()).toBeVisible();
  await phone.waitForFunction(() => (window as any).__anvayaVad === true, null, { timeout: 30_000 });
  await speak(phone, "noise_fan");
  await phone.waitForTimeout(3_100);
  await phone.evaluate((d) => (window as any).__say(d), (await import("node:fs")).readFileSync(
    (await import("node:path")).join(__dirname, "..", "fixtures", "noise_knocks.wav")).toString("base64"));
  await phone.waitForTimeout(3_300);
  expect(turnsSent, "noise must not be sent as an answer").toBe(0);
  await expect(phone.getByText(/Sirf haan ya na/)).toHaveCount(0);
  await speak(phone, "hi_knee");
  await expect(phone.getByText(/Likh liya/).first()).toBeVisible({ timeout: 30_000 });
  await phone.getByRole("button", { name: "End call" }).click();
});

test("B9 single-word answers ('haan', 'nahi', 'bhool gayi') are each heard first time", async ({ context, request }) => {
  const kamla = await patientId(request, "Kamla Sharma");
  expect((await request.post(`${API}/patients/${kamla}/ring?slot=morning`)).ok()).toBeTruthy();
  const phone = await context.newPage();
  await installFakeMic(phone);
  await phone.goto(`/call/${kamla}`);
  await phone.getByRole("button", { name: "Accept" }).click();
  await expect(phone.getByText(/Namaste Sharma ji/).first()).toBeVisible();
  await phone.waitForFunction(() => (window as any).__anvayaVad === true, null, { timeout: 30_000 });
  await speak(phone, "hi_word_haan");
  await expect(phone.getByText("Metformin, safed gol goli, le li?").first()).toBeVisible({ timeout: 20_000 });
  await speak(phone, "hi_word_nahi");
  await expect(phone.getByText(/Kyun reh gayi/).first()).toBeVisible({ timeout: 20_000 });
  await speak(phone, "hi_word_bhool");
  await expect(phone.getByText(/Amlodipine, chhoti peeli goli/).first()).toBeVisible({ timeout: 20_000 });
  // every word got through on the first try: no re-asks, no "are you there?"
  await expect(phone.getByText(/Sirf haan ya na|Aap sun rahe hain/)).toHaveCount(0);
  await phone.getByRole("button", { name: "End call" }).click();
});
