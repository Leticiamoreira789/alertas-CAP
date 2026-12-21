import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";
import { lvl, REGRAS_LABEL, seLabel } from "@/lib/levels";
import type { RuleConfig, Status } from "@/lib/types";
import LevelChip from "./LevelChip";

export default function KpiCards({ st, rules }: { st: Status | null; rules: RuleConfig | null }) {
  if (!st) return <div className="panel h-[132px] animate-pulse" />;
  const l = lvl(st.nivel_final);
  const elevated = st.nivel_final !== st.nivel_oficial;
  const v = st.variacao_pct;
  const VIcon = v === null || v === 0 ? Minus : v > 0 ? ArrowUpRight : ArrowDownRight;
  const rtOver = !!rules && st.rt !== null && st.rt > rules.rt_limite;
  const rtHot = rtOver && st.casos_est >= (rules?.min_casos ?? 0);
  return (
    <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
      <Card label="Nível atual" accent={l.hex}>
        <LevelChip n={st.nivel_final} />
        <p className="mt-2 text-[12px] leading-snug text-mute">
          {elevated ? (
            <>Oficial <b style={{ color: lvl(st.nivel_oficial).hex }}>{lvl(st.nivel_oficial).cor}</b> → elevado por regra
              {st.regras[0] ? <> · {REGRAS_LABEL[st.regras[0]] ?? st.regras[0]}</> : null}</>
          ) : (
            <>Nível oficial InfoDengue · <span className="num">{seLabel(st.se)}</span></>
          )}
        </p>
      </Card>
      <Card label="Taxa de transmissão (Rt)" accent={rtHot ? "#B91C1C" : "#15803D"}>
        <div className="num text-[34px] font-medium leading-none tracking-tight">{st.rt === null ? "—" : st.rt.toFixed(2)}</div>
        <p className="mt-2 text-[12px] text-mute">
          Limite do gestor: <span className="num">{rules?.rt_limite.toFixed(2) ?? "—"}</span>
          {rtHot ? <b className="ml-1 text-n4">· excedido</b> : rtOver ? <span className="ml-1">· ignorado (poucos casos)</span> : null}
        </p>
      </Card>
      <Card label="Casos estimados · última semana" accent="#22252A">
        <div className="num text-[34px] font-medium leading-none tracking-tight">{Math.round(st.casos_est).toLocaleString("pt-BR")}</div>
        <p className="mt-2 text-[12px] text-mute">Estimativa nowcasting InfoDengue</p>
      </Card>
      <Card label="Variação semanal" accent={v === null ? "#6B685F" : v > 0 ? "#B91C1C" : "#15803D"}>
        <div className="flex items-center gap-1.5">
          <VIcon size={26} strokeWidth={2.2} className={v === null || v === 0 ? "text-mute" : v > 0 ? "text-n4" : "text-n1"} />
          <span className="num text-[34px] font-medium leading-none tracking-tight">
            {v === null ? "—" : `${v > 0 ? "+" : ""}${v.toFixed(1)}%`}
          </span>
        </div>
        <p className="mt-2 text-[12px] text-mute">vs. semana anterior</p>
      </Card>
    </div>
  );
}

function Card({ label, accent, children }: { label: string; accent: string; children: React.ReactNode }) {
  return (
    <div className="panel relative overflow-hidden p-4 pl-5">
      <span className="absolute inset-y-0 left-0 w-[3px]" style={{ background: accent }} />
      <div className="eyebrow mb-3">{label}</div>
      {children}
    </div>
  );
}
