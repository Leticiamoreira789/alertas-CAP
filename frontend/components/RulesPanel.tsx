"use client";
import { Loader2, SlidersHorizontal } from "lucide-react";
import { useEffect, useState } from "react";
import type { RuleConfig } from "@/lib/types";

const FIELDS: { k: keyof RuleConfig; label: string; step: number; hint: string }[] = [
  { k: "rt_limite", label: "Rt acima de", step: 0.05, hint: "eleva o nível" },
  { k: "crescimento_pct", label: "Crescimento (%)", step: 5, hint: "semana a semana" },
  { k: "semanas_consecutivas", label: "Semanas seguidas", step: 1, hint: "p/ crescimento" },
  { k: "min_casos", label: "Piso de casos", step: 1, hint: "ignora ruído" },
  { k: "elevacao", label: "Elevar em (níveis)", step: 1, hint: "máx. Vermelho" },
];

export default function RulesPanel({ rules, onSave }: { rules: RuleConfig | null; onSave: (c: RuleConfig) => Promise<void> }) {
  const [draft, setDraft] = useState<RuleConfig | null>(rules);
  const [busy, setBusy] = useState(false);
  useEffect(() => setDraft(rules), [rules]);
  if (!draft) return <div className="panel h-40 animate-pulse" />;
  const dirty = JSON.stringify(draft) !== JSON.stringify(rules);
  return (
    <section className="panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <div className="eyebrow">Motor de regras híbrido</div>
          <h2 className="font-display text-[20px] font-medium leading-tight">Regras do gestor</h2>
        </div>
        <SlidersHorizontal size={18} className="text-mute" />
      </div>
      <p className="mb-3 text-[12px] leading-snug text-mute">
        Nível final = nível oficial do InfoDengue, elevado quando uma regra dispara. Alertas CAP são emitidos a partir do Laranja.
      </p>
      <div className="grid grid-cols-2 gap-x-3 gap-y-3 sm:grid-cols-3">
        {FIELDS.map((f) => (
          <label key={f.k} className="flex flex-col gap-1">
            <span className="text-[11.5px] font-semibold">{f.label}</span>
            <input type="number" step={f.step} className="field num" value={draft[f.k] as number}
              onChange={(e) => setDraft({ ...draft, [f.k]: Number(e.target.value) })} />
            <span className="text-[10.5px] text-mute">{f.hint}</span>
          </label>
        ))}
        <label className="flex items-center gap-2 self-center text-[12.5px] font-semibold">
          <input type="checkbox" className="h-4 w-4 accent-[#22252A]" checked={draft.ativa} onChange={(e) => setDraft({ ...draft, ativa: e.target.checked })} />
          Regras ativas
        </label>
      </div>
      <button className="btn btn-dark mt-4" disabled={!dirty || busy}
        onClick={async () => { setBusy(true); try { await onSave(draft); } finally { setBusy(false); } }}>
        {busy && <Loader2 size={14} className="animate-spin" />} Aplicar e recalcular alertas
      </button>
    </section>
  );
}
