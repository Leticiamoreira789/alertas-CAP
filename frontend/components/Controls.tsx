"use client";
import { Loader2, RefreshCw, Siren, Search } from "lucide-react";
import { useState } from "react";
import { DISEASES } from "@/lib/levels";
import type { Disease, MunicipioResumo } from "@/lib/types";

interface Props {
  municipios: MunicipioResumo[];
  geocode: string;
  disease: Disease;
  busy: "sync" | "sim" | null;
  onGeocode: (g: string) => void;
  onDisease: (d: Disease) => void;
  onSync: () => void;
  onSimulate: () => void;
  onCustom: (g: string) => void;
}

export default function Controls(p: Props) {
  const [custom, setCustom] = useState("");
  const valid = /^\d{7}$/.test(custom);
  return (
    <section className="panel flex flex-wrap items-end gap-x-6 gap-y-4 p-4">
      <label className="flex min-w-[220px] flex-col gap-1.5">
        <span className="eyebrow">Município monitorado</span>
        <select className="field" value={p.geocode} onChange={(e) => p.onGeocode(e.target.value)} aria-label="Município">
          {p.municipios.map((m) => (
            <option key={m.geocode} value={m.geocode}>
              {m.nome}{m.uf ? ` — ${m.uf}` : ""} · {m.geocode}
            </option>
          ))}
        </select>
      </label>

      <div className="flex flex-col gap-1.5">
        <span className="eyebrow">Agravo</span>
        <div className="inline-flex rounded-panel border border-line bg-paper p-0.5" role="tablist">
          {DISEASES.map((d) => (
            <button
              key={d.id}
              role="tab"
              aria-selected={p.disease === d.id}
              onClick={() => p.onDisease(d.id)}
              className={`rounded-[4px] px-3 py-1.5 text-[13px] font-semibold transition-colors ${
                p.disease === d.id ? "bg-graphite text-white" : "text-mute hover:text-ink"
              }`}
            >
              {d.label}
            </button>
          ))}
        </div>
      </div>

      <form
        className="flex flex-col gap-1.5"
        onSubmit={(e) => {
          e.preventDefault();
          if (valid) { p.onCustom(custom); setCustom(""); }
        }}
      >
        <span className="eyebrow">Outro código IBGE</span>
        <div className="flex gap-1.5">
          <input
            className="field num w-[118px]"
            inputMode="numeric"
            maxLength={7}
            placeholder="3170206"
            value={custom}
            onChange={(e) => setCustom(e.target.value.replace(/\D/g, ""))}
            aria-label="Código IBGE"
          />
          <button className="btn btn-ghost px-2.5" disabled={!valid || !!p.busy} title="Consultar e monitorar">
            <Search size={15} />
          </button>
        </div>
      </form>

      <div className="ml-auto flex flex-wrap gap-2">
        <button className="btn btn-ghost" onClick={p.onSimulate} disabled={!!p.busy}>
          {p.busy === "sim" ? <Loader2 size={15} className="animate-spin" /> : <Siren size={15} className="text-n4" />}
          Simular Pico (Demo)
        </button>
        <button className="btn btn-dark" onClick={p.onSync} disabled={!!p.busy}>
          {p.busy === "sync" ? <Loader2 size={15} className="animate-spin" /> : <RefreshCw size={15} />}
          Sincronizar InfoDengue
        </button>
      </div>
    </section>
  );
}
