"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, Activity } from "lucide-react";
import { api } from "@/lib/api";
import { lvl } from "@/lib/levels";
import type { AlertItem, Disease, MunicipioResumo, RuleConfig, Timeseries } from "@/lib/types";
import CapInspector from "@/components/CapInspector";
import CityTable from "@/components/CityTable";
import Controls from "@/components/Controls";
import DataBadge from "@/components/DataBadge";
import KpiCards from "@/components/KpiCards";
import PushButton from "@/components/PushButton";
import PhoneMockup from "@/components/PhoneMockup";
import RulesPanel from "@/components/RulesPanel";
import TrendChart from "@/components/TrendChart";

export default function Home() {
  const [municipios, setMunicipios] = useState<MunicipioResumo[]>([]);
  const [geocode, setGeocode] = useState("3151800");
  const [disease, setDisease] = useState<Disease>("dengue");
  const [ts, setTs] = useState<Timeseries | null>(null);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [pick, setPick] = useState<string | null>(null);
  const [busy, setBusy] = useState<"sync" | "sim" | null>(null);
  const [msg, setMsg] = useState<{ t: string; err?: boolean } | null>(null);

  const loadList = useCallback(async (d: Disease) => {
    const [m, a] = await Promise.all([api.municipalities(d), api.alerts()]);
    setMunicipios(m);
    setAlerts(a);
  }, []);

  const loadTs = useCallback(async (g: string, d: Disease) => {
    try { setTs(await api.timeseries(g, d)); }
    catch (e) { setTs(null); setMsg({ t: (e as Error).message, err: true }); }
  }, []);

  useEffect(() => { loadList(disease).catch((e) => setMsg({ t: String(e.message), err: true })); }, [disease, loadList]);
  useEffect(() => { setPick(null); loadTs(geocode, disease); }, [geocode, disease, loadTs]);

  const refreshAll = async () => { await Promise.all([loadList(disease), loadTs(geocode, disease)]); };

  const run = async (kind: "sync" | "sim", g: string, d: Disease) => {
    setBusy(kind); setMsg(null);
    try {
      if (kind === "sync") {
        const r = await api.sync(g, d);
        setMsg({ t: r.mensagem });
      } else {
        const a = await api.simulate(g, d);
        setPick(a.id);
        setMsg({ t: `Pico simulado: ${a.headline}` });
      }
      setGeocode(g);
      const [m, al, t] = await Promise.all([api.municipalities(d), api.alerts(), api.timeseries(g, d)]);
      setMunicipios(m); setAlerts(al); setTs(t);
    } catch (e) {
      setMsg({ t: (e as Error).message, err: true });
    } finally { setBusy(null); }
  };

  const saveRules = async (c: RuleConfig) => {
    try { await api.saveRules(c); await refreshAll(); setMsg({ t: "Regras aplicadas; alertas recalculados." }); }
    catch (e) { setMsg({ t: (e as Error).message, err: true }); }
  };

  const cityAlerts = useMemo(() => alerts.filter((a) => a.geocode === geocode && a.disease === disease), [alerts, geocode, disease]);
  const current = useMemo(
    () => alerts.find((a) => a.id === pick) ?? cityAlerts.find((a) => !a.simulado) ?? cityAlerts[0] ?? null,
    [alerts, pick, cityAlerts],
  );
  const st = ts?.status ?? null;
  const nivel = st?.nivel_final ?? 1;

  return (
    <main>
      <header className="bg-graphite text-white">
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-end justify-between gap-4 px-5 pb-5 pt-6">
          <div>
            <div className="mb-1.5 flex items-center gap-2 text-[10.5px] font-semibold uppercase tracking-[0.18em] text-white/55">
              <Activity size={13} /> Sala de situação epidemiológica
            </div>
            <h1 className="font-display text-[38px] font-medium leading-none tracking-tight">
              Sentinela <span className="italic text-white/70">CAP</span>
            </h1>
            <p className="mt-2 max-w-xl text-[13px] leading-snug text-white/60">
              InfoDengue (Fiocruz/FGV) + regras do gestor + Common Alerting Protocol v1.2 · interoperabilidade para a saúde pública.
            </p>
          </div>
          <div className="flex flex-col items-end gap-3">
            <DataBadge modo={ts?.modo ?? null} at={ts?.atualizado_em ?? null} dark />
            <PushButton />
          </div>
        </div>
        <div className="flex h-1.5" aria-hidden>
          {[1, 2, 3, 4].map((n) => <span key={n} className="flex-1" style={{ background: lvl(n).hex }} />)}
        </div>
      </header>

      <div className="mx-auto max-w-[1320px] space-y-4 px-5 py-5">
        <Controls municipios={municipios} geocode={geocode} disease={disease} busy={busy}
          onGeocode={setGeocode} onDisease={setDisease}
          onSync={() => run("sync", geocode, disease)} onSimulate={() => run("sim", geocode, disease)}
          onCustom={(g) => run("sync", g, disease)} />

        {msg && (
          <div role="status" className={`flex items-center gap-2 rounded-panel border px-3.5 py-2 text-[12.5px] ${msg.err ? "border-n4/30 bg-n4/5 text-n4" : "border-line bg-surface text-mute"}`}>
            {msg.err && <AlertTriangle size={14} />}{msg.t}
          </div>
        )}

        <div className="grid items-start gap-4 xl:grid-cols-[1fr_340px]">
          <div className="min-w-0 space-y-4">
            <div className="flex items-baseline gap-3">
              <h2 className="font-display text-[28px] font-medium leading-none">{ts?.municipio.nome ?? "…"}</h2>
              <span className="num text-[12px] text-mute">IBGE {geocode}{ts?.municipio.populacao ? ` · ${ts.municipio.populacao.toLocaleString("pt-BR")} hab.` : ""}</span>
            </div>
            <KpiCards st={st} rules={ts?.regras ?? null} />
            <TrendChart series={ts?.series ?? []} rules={ts?.regras ?? null} />
          </div>
          <div className="xl:sticky xl:top-4">
            <PhoneMockup alert={current} cityName={ts?.municipio.nome ?? ""} cityLevel={nivel} />
          </div>
        </div>

        <CapInspector alerts={alerts} current={current} onPick={setPick} />

        <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
          <CityTable items={municipios} selected={geocode} onPick={setGeocode} />
          <RulesPanel rules={ts?.regras ?? null} onSave={saveRules} />
        </div>

        <footer className="pb-6 pt-2 text-[11.5px] leading-relaxed text-mute">
          Dados: InfoDengue/Fiocruz-FGV (estimativas por nowcasting, sujeitas a revisão). Alertas simulados usam <span className="num">status=Exercise</span>.
          Nenhum SMS/Cell Broadcast é enviado por esta plataforma — a mensagem acima é uma prévia.
        </footer>
      </div>
    </main>
  );
}
