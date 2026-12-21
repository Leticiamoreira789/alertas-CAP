import type { AlertItem, Disease, MunicipioResumo, RuleConfig, SyncResult, Timeseries } from "./types";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api${path}`, { cache: "no-store", ...init });
  if (!r.ok) {
    let msg = `Erro ${r.status}`;
    try {
      const j = await r.json();
      if (typeof j.detail === "string") msg = j.detail;
    } catch {}
    throw new Error(msg);
  }
  return r.json() as Promise<T>;
}

export const api = {
  municipalities: (d: Disease) => req<MunicipioResumo[]>(`/municipalities?disease=${d}`),
  timeseries: (g: string, d: Disease) => req<Timeseries>(`/timeseries/${g}?disease=${d}`),
  sync: (g: string, d: Disease) => req<SyncResult>(`/sync/${g}?disease=${d}`, { method: "POST" }),
  alerts: () => req<AlertItem[]>(`/alerts`),
  simulate: (g: string, d: Disease) => req<AlertItem>(`/simulate/${g}?disease=${d}`, { method: "POST" }),
  saveRules: (c: RuleConfig) =>
    req<RuleConfig>(`/rules`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(c) }),
  capText: async (id: string, format: "json" | "xml") => {
    const r = await fetch(`/api/alerts/${encodeURIComponent(id)}/cap?format=${format}`, { cache: "no-store" });
    if (!r.ok) throw new Error(`CAP ${r.status}`);
    const t = await r.text();
    return format === "json" ? JSON.stringify(JSON.parse(t), null, 2) : t;
  },
};
