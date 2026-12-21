import { BatteryFull, ChevronRight, ShieldAlert, ShieldCheck, Signal, Wifi } from "lucide-react";
import { fmtDate, fmtTime, lvl } from "@/lib/levels";
import type { AlertItem } from "@/lib/types";

const SEV: Record<string, string> = { Extreme: "ALERTA EXTREMO", Severe: "ALERTA SEVERO", Minor: "INFORMATIVO" };

interface Props { alert: AlertItem | null; cityName: string; cityLevel: number }

export default function PhoneMockup({ alert, cityName, cityLevel }: Props) {
  const nivel = alert ? alert.nivel : cityLevel;
  const l = lvl(nivel);
  const when = alert?.sent ?? null;
  return (
    <section className="rounded-panel bg-graphite p-5 text-white" aria-label="Prévia do alerta no celular">
      <div className="mb-4 flex items-baseline justify-between">
        <div>
          <div className="eyebrow !text-white/50">Prévia ao cidadão</div>
          <h2 className="font-display text-[20px] font-medium leading-tight">Tela de bloqueio</h2>
        </div>
        <span className="num text-[11px] text-white/50">CAP → Cell Broadcast</span>
      </div>

      <div className="mx-auto w-[272px] rounded-[42px] border border-white/15 bg-[#0C0D0F] p-[9px] shadow-[0_24px_60px_-20px_rgba(0,0,0,.7)]">
        <div className="relative h-[520px] overflow-hidden rounded-[34px]"
          style={{ background: `radial-gradient(120% 70% at 50% 0%, ${l.hex}55 0%, transparent 60%), linear-gradient(180deg,#1B1E23 0%,#0F1114 100%)` }}>
          <div className="absolute left-1/2 top-2.5 h-[22px] w-[78px] -translate-x-1/2 rounded-full bg-black" />
          <div className="flex items-center justify-between px-6 pt-3 text-[10.5px] font-semibold text-white/85">
            <span className="num">{when ? fmtTime(when) : "—"}</span>
            <span className="flex items-center gap-1"><Signal size={11} /><Wifi size={11} /><BatteryFull size={13} /></span>
          </div>
          <div className="mt-7 text-center">
            <div className="num text-[56px] font-light leading-none tracking-tight">{when ? fmtTime(when) : "--:--"}</div>
            <div className="mt-1 text-[12px] capitalize text-white/65">
              {when ? fmtDate(when, { weekday: "long", day: "numeric", month: "long" }) : "Sem alerta ativo"}
            </div>
          </div>

          <div className="absolute inset-x-2.5 top-[168px]">
            {alert ? (
              <div className={`overflow-hidden rounded-[18px] bg-white text-ink shadow-xl ${nivel >= 3 ? "buzz" : ""}`} key={alert.id}>
                <div className="flex items-center gap-2 px-3 py-2 text-white" style={{ background: l.hex }}>
                  <ShieldAlert size={16} strokeWidth={2.4} className={nivel >= 4 ? "pulse rounded-full" : ""}
                    style={{ ["--ring" as string]: "rgba(255,255,255,.5)" }} />
                  <span className="text-[10.5px] font-bold tracking-[0.1em]">{SEV[alert.severity] ?? alert.severity.toUpperCase()}</span>
                  <span className="num ml-auto text-[10px] opacity-85">agora</span>
                </div>
                <div className="px-3.5 pb-3.5 pt-3">
                  <div className="eyebrow !text-[9.5px]">Alerta de saúde · Sentinela CAP</div>
                  <p className="mt-1 text-[13.5px] font-bold leading-snug">{alert.headline}</p>
                  <p className="mt-1.5 text-[11.5px] leading-[1.45] text-[#3b3935]">{alert.mensagem}</p>
                  <button className="mt-3 flex w-full items-center justify-between rounded-[10px] px-3 py-2.5 text-[12.5px] font-bold text-white"
                    style={{ background: l.hex }}>
                    Ver orientações de saúde <ChevronRight size={15} />
                  </button>
                  {alert.simulado && <p className="mt-2 text-center text-[10px] font-semibold uppercase tracking-wider text-mute">Exercício · não é um alerta real</p>}
                </div>
              </div>
            ) : (
              <div className="rounded-[18px] bg-white/10 p-4 text-center backdrop-blur" data-testid="phone-empty">
                <ShieldCheck size={26} className="mx-auto" style={{ color: l.hex === "#15803D" ? "#4ADE80" : "#FACC15" }} />
                <p className="mt-2 text-[13px] font-semibold">{cityName}</p>
                <p className="mt-1 text-[11.5px] leading-snug text-white/65">
                  Nível {l.cor.toLowerCase()} — abaixo do limiar de disparo (Laranja). Nenhum alerta CAP emitido.
                </p>
              </div>
            )}
          </div>
          <div className="absolute inset-x-0 bottom-2 mx-auto h-1 w-24 rounded-full bg-white/40" />
        </div>
      </div>
    </section>
  );
}
