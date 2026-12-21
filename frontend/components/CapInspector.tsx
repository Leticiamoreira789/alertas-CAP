"use client";
import { Check, Copy, Download } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { DISEASES, fmtStamp, lvl, seLabel } from "@/lib/levels";
import type { AlertItem } from "@/lib/types";
import LevelChip from "./LevelChip";

export default function CapInspector({ alerts, current, onPick }: { alerts: AlertItem[]; current: AlertItem | null; onPick: (id: string) => void }) {
  const [json, setJson] = useState("");
  const [xml, setXml] = useState("");
  const [err, setErr] = useState("");

  useEffect(() => {
    setJson(""); setXml(""); setErr("");
    if (!current) return;
    let live = true;
    Promise.all([api.capText(current.id, "json"), api.capText(current.id, "xml")])
      .then(([j, x]) => { if (live) { setJson(j); setXml(x); } })
      .catch((e) => live && setErr(String(e.message ?? e)));
    return () => { live = false; };
  }, [current?.id]);

  return (
    <section className="panel p-4">
      <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="eyebrow">Interoperabilidade</div>
          <h2 className="font-display text-[20px] font-medium leading-tight">Inspetor CAP v1.2 <span className="text-mute">· category = Health</span></h2>
        </div>
        {alerts.length > 0 && (
          <label className="flex items-center gap-2 text-[12px] text-mute">
            Alerta
            <select className="field max-w-[360px] !py-1.5 num text-[12px]" value={current?.id ?? ""} onChange={(e) => onPick(e.target.value)}>
              {alerts.map((a) => (
                <option key={a.id} value={a.id}>{a.simulado ? "[SIM] " : ""}{a.municipio} · {DISEASES.find((d) => d.id === a.disease)?.label} · {lvl(a.nivel).cor}</option>
              ))}
            </select>
          </label>
        )}
      </div>

      {!current ? (
        <div className="rounded-panel border border-dashed border-line bg-paper p-8 text-center text-[13px] text-mute">
          Nenhum alerta CAP ativo para esta seleção. Alertas são gerados automaticamente em nível Laranja/Vermelho —
          ou clique em <b>Simular Pico (Demo)</b>.
        </div>
      ) : (
        <>
          <div className="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-[12px] text-mute">
            <LevelChip n={current.nivel} size="sm" />
            <span className="num">{current.id}</span>
            <span>{seLabel(current.se)}</span>
            <span className="num">{fmtStamp(current.sent)}</span>
            <span>origem: <b className="text-ink">{current.origem}</b></span>
            {current.simulado && <span className="rounded-full bg-n4/10 px-2 py-0.5 text-[11px] font-semibold text-n4">status = Exercise</span>}
          </div>
          {err ? <p className="text-[13px] text-n4">{err}</p> : (
            <div className="grid gap-3 lg:grid-cols-2">
              <Code title="JSON" ext="json" mime="application/json" text={json} name={current.id} />
              <Code title="XML (OASIS CAP 1.2)" ext="xml" mime="application/cap+xml" text={xml} name={current.id} />
            </div>
          )}
        </>
      )}
    </section>
  );
}

function Code({ title, ext, mime, text, name }: { title: string; ext: string; mime: string; text: string; name: string }) {
  const [ok, setOk] = useState(false);
  const copy = async () => {
    try { await navigator.clipboard.writeText(text); }
    catch {
      const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
      document.execCommand("copy"); ta.remove();
    }
    setOk(true); setTimeout(() => setOk(false), 1400);
  };
  const download = () => {
    const url = URL.createObjectURL(new Blob([text], { type: mime }));
    const a = document.createElement("a"); a.href = url; a.download = `${name}.${ext}`; a.click(); URL.revokeObjectURL(url);
  };
  return (
    <div className="overflow-hidden rounded-panel border border-graphite bg-graphite">
      <div className="flex items-center justify-between border-b border-white/10 px-3 py-2">
        <span className="num text-[11.5px] font-medium text-white/80">{title}</span>
        <div className="flex gap-1.5">
          <button onClick={copy} disabled={!text} className="inline-flex items-center gap-1.5 rounded-[4px] border border-white/15 px-2 py-1 text-[11px] font-semibold text-white/85 hover:bg-white/10 disabled:opacity-40">
            {ok ? <Check size={12} /> : <Copy size={12} />}{ok ? "Copiado" : "Copiar"}
          </button>
          <button onClick={download} disabled={!text} className="inline-flex items-center gap-1.5 rounded-[4px] border border-white/15 px-2 py-1 text-[11px] font-semibold text-white/85 hover:bg-white/10 disabled:opacity-40">
            <Download size={12} />Baixar .{ext}
          </button>
        </div>
      </div>
      <pre className="num max-h-[360px] overflow-auto p-3 text-[11.5px] leading-[1.55] text-[#E8E6DF]" data-testid={`cap-${ext}`}>{text || "Carregando…"}</pre>
    </div>
  );
}
