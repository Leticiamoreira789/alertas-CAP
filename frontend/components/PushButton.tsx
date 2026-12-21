"use client";
import { Bell, BellOff, BellRing, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { currentState, enablePush, PushState, sendTest } from "@/lib/push";

export default function PushButton() {
  const [state, setState] = useState<PushState | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => { currentState().then(setState).catch(() => setState("unsupported")); }, []);

  const activate = async () => {
    setBusy(true); setErr("");
    try { setState(await enablePush()); }
    catch (e) { setErr((e as Error).message); }
    finally { setBusy(false); }
  };
  const test = async () => {
    setBusy(true); setErr("");
    try { await sendTest(); } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };

  if (state === null) return <div className="h-[38px] w-[250px]" />;

  const base = "inline-flex items-center gap-2 rounded-panel border px-3.5 py-2 text-[13px] font-semibold transition-colors disabled:opacity-60";
  return (
    <div className="flex flex-col items-end gap-1.5" data-testid="push-control">
      {state === "on" ? (
        <div className="flex items-center gap-2">
          <span className={`${base} border-emerald-400/40 text-emerald-300`}><BellRing size={15} /> Alertas ativados</span>
          <button onClick={test} disabled={busy} className="text-[12px] font-semibold text-white/70 underline underline-offset-2 hover:text-white">
            Enviar teste
          </button>
        </div>
      ) : state === "denied" ? (
        <span className={`${base} border-n4/50 text-red-300`}><BellOff size={15} /> Permissão bloqueada</span>
      ) : state === "off" ? (
        <button onClick={activate} disabled={busy} className={`${base} border-white bg-white text-graphite hover:bg-paper`}>
          {busy ? <Loader2 size={15} className="animate-spin" /> : <Bell size={15} />} Ativar alertas no meu dispositivo
        </button>
      ) : null}

      {state === "denied" && <p className="max-w-[300px] text-right text-[11px] text-white/55">Libere as notificações nas configurações do site e recarregue.</p>}
      {state === "ios-install" && (
        <p className="max-w-[320px] text-right text-[11px] text-white/60">No iPhone, use Compartilhar → Adicionar à Tela de Início para ativar.</p>
      )}
      {state === "unsupported" && <p className="max-w-[300px] text-right text-[11px] text-white/55">Este navegador não suporta notificações push.</p>}
      {state === "unconfigured" && <p className="max-w-[300px] text-right text-[11px] text-amber-300">Web Push não configurado no servidor (VAPID).</p>}
      {err && <p className="max-w-[300px] text-right text-[11px] text-red-300">{err}</p>}
    </div>
  );
}
