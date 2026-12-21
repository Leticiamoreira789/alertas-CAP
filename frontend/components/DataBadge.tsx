import { Radio, DatabaseZap } from "lucide-react";
import type { Modo } from "@/lib/types";
import { fmtStamp } from "@/lib/levels";

export default function DataBadge({ modo, at, dark = false }: { modo: Modo; at: string | null; dark?: boolean }) {
  const live = modo === "live";
  const label = modo === null ? "Sem dados" : live ? "Dados ao vivo (InfoDengue)" : "Modo cache/contingência";
  const tone = live
    ? dark ? "border-emerald-400/40 text-emerald-300" : "border-n1/30 bg-n1/10 text-n1"
    : dark ? "border-amber-400/40 text-amber-300" : "border-n2/40 bg-n2/10 text-[#8A6103]";
  const Icon = live ? Radio : DatabaseZap;
  return (
    <div className="flex items-center gap-2.5" data-testid="data-badge">
      <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11.5px] font-semibold ${tone}`}>
        <Icon size={13} strokeWidth={2.4} className={live ? "animate-pulse" : ""} />
        {label}
      </span>
      <span className={`num text-[11px] ${dark ? "text-white/50" : "text-mute"}`}>{at ? fmtStamp(at) : ""}</span>
    </div>
  );
}
