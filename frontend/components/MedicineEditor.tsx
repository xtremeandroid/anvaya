"use client";
import { useState } from "react";
import { addMedicine, deleteMedicine, patchMedicine, patchPatient, type Medicine, type Patient } from "@/lib/api";

const EMPTY: Partial<Medicine> = { brand: "", generic: "", purpose: "", dose: "", look_en: "", times: ["morning"], stock: 30, aliases: [] };

export default function MedicineEditor({ patient, onClose }: { patient: Patient; onClose: (changed: boolean) => void }) {
  const lookKey = `look_${patient.language}` as keyof Medicine;
  const [meds, setMeds] = useState<Partial<Medicine>[]>(patient.medicines.map((m) => ({ ...m })));
  const [times, setTimes] = useState(patient.call_times);
  const [limits, setLimits] = useState(patient.limits);
  const [saving, setSaving] = useState(false);
  const [removed, setRemoved] = useState<number[]>([]);

  const upd = (i: number, k: keyof Medicine, v: unknown) => setMeds((ms) => ms.map((m, j) => (j === i ? { ...m, [k]: v } : m)));

  const save = async () => {
    setSaving(true);
    try {
      await patchPatient(patient.id, { call_times: times, limits });
      for (const id of removed) await deleteMedicine(id);
      for (const m of meds) {
        const body = { ...m, aliases: typeof m.aliases === "string" ? (m.aliases as string).split(",").map((s) => s.trim()).filter(Boolean) : m.aliases };
        if (m.id) await patchMedicine(m.id, body); else if (m.brand) await addMedicine(patient.id, body);
      }
      onClose(true);
    } finally { setSaving(false); }
  };

  const input = "w-full rounded-md border border-stone-300 px-2 py-1 text-sm";
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/40 p-4">
      <div className="w-full max-w-4xl rounded-2xl bg-white p-6 shadow-2xl">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold">Schedule & medicines — {patient.name}</h2>
          <button onClick={() => onClose(false)} className="text-2xl text-stone-400 hover:text-stone-700">×</button>
        </div>
        <p className="mt-1 text-sm text-stone-500">Update after each doctor visit. Anvaya asks about each medicine by name and how it looks.</p>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <fieldset className="rounded-xl border border-stone-200 p-3">
            <legend className="px-1 text-sm font-semibold">Call times</legend>
            <label className="mt-1 flex items-center gap-2 text-sm">Morning <input type="time" className={input} value={times.morning} onChange={(e) => setTimes({ ...times, morning: e.target.value })} /></label>
            <label className="mt-2 flex items-center gap-2 text-sm">Evening <input type="time" className={input} value={times.evening} onChange={(e) => setTimes({ ...times, evening: e.target.value })} /></label>
          </fieldset>
          <fieldset className="rounded-xl border border-stone-200 p-3">
            <legend className="px-1 text-sm font-semibold">Alert limits (spoken readings)</legend>
            <div className="grid grid-cols-2 gap-2 text-sm">
              {(["sugar_min", "sugar_max", "bp_sys_min", "bp_sys_max"] as const).map((k) => (
                <label key={k} className="flex items-center gap-1">{k.replace("_sys", "").replace("_", " ")}
                  <input type="number" className={input} value={limits[k] ?? ""} onChange={(e) => setLimits({ ...limits, [k]: Number(e.target.value) })} />
                </label>
              ))}
            </div>
          </fieldset>
        </div>

        <table className="mt-5 w-full text-left text-sm">
          <thead className="text-stone-500">
            <tr><th>Name</th><th>Dose</th><th>For</th><th>Looks like ({patient.language})</th><th>Looks like (en)</th><th>Times</th><th>Stock</th><th /></tr>
          </thead>
          <tbody>
            {meds.map((m, i) => (
              <tr key={m.id ?? `new${i}`} className="align-top">
                <td className="py-1 pr-1"><input className={input} value={m.brand || ""} onChange={(e) => upd(i, "brand", e.target.value)} /></td>
                <td className="py-1 pr-1"><input className={input} value={m.dose || ""} onChange={(e) => upd(i, "dose", e.target.value)} /></td>
                <td className="py-1 pr-1"><input className={input} value={m.purpose || ""} onChange={(e) => upd(i, "purpose", e.target.value)} /></td>
                <td className="py-1 pr-1"><input className={input} value={(m[lookKey] as string) || ""} onChange={(e) => upd(i, lookKey, e.target.value)} /></td>
                <td className="py-1 pr-1"><input className={input} value={m.look_en || ""} onChange={(e) => upd(i, "look_en", e.target.value)} /></td>
                <td className="py-1 pr-1 whitespace-nowrap">
                  {["morning", "evening"].map((t) => (
                    <label key={t} className="mr-2 text-xs">
                      <input type="checkbox" checked={m.times?.includes(t)} onChange={(e) =>
                        upd(i, "times", e.target.checked ? [...(m.times || []), t] : (m.times || []).filter((x) => x !== t))} /> {t}
                    </label>
                  ))}
                </td>
                <td className="py-1 pr-1"><input type="number" className={`${input} w-20`} value={m.stock ?? 0} onChange={(e) => upd(i, "stock", Number(e.target.value))} /></td>
                <td className="py-1"><button className="text-red-600 hover:underline" onClick={() => { if (m.id) setRemoved((r) => [...r, m.id!]); setMeds((ms) => ms.filter((_, j) => j !== i)); }}>Remove</button></td>
              </tr>
            ))}
          </tbody>
        </table>
        <button className="mt-2 text-sm text-teal-700 hover:underline" onClick={() => setMeds((ms) => [...ms, { ...EMPTY }])}>+ Add medicine</button>

        <div className="mt-6 flex justify-end gap-3">
          <button onClick={() => onClose(false)} className="rounded-lg border border-stone-300 px-4 py-2">Cancel</button>
          <button onClick={save} disabled={saving} className="rounded-lg bg-teal-700 px-5 py-2 font-semibold text-white hover:bg-teal-600 disabled:opacity-50">
            {saving ? "Saving…" : "Save"}
          </button>
        </div>
      </div>
    </div>
  );
}
