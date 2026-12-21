import { lvl } from "@/lib/levels";
import type { MunicipioResumo } from "@/lib/types";
import LevelChip from "./LevelChip";

export default function CityTable({ items, selected, onPick }: { items: MunicipioResumo[]; selected: string; onPick: (g: string) => void }) {
  return (
    <section className="panel overflow-hidden">
      <div className="p-4 pb-2">
        <div className="eyebrow">Panorama</div>
        <h2 className="font-display text-[20px] font-medium leading-tight">Municípios monitorados</h2>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-[12.5px]">
          <thead>
            <tr className="border-y border-line text-left">
              {["Município", "IBGE", "Nível", "Rt", "Casos est.", "Var.", "Fonte"].map((h) => (
                <th key={h} className="eyebrow whitespace-nowrap px-4 py-2 !text-[10px]">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((m) => (
              <tr key={m.geocode} onClick={() => onPick(m.geocode)} tabIndex={0}
                onKeyDown={(e) => e.key === "Enter" && onPick(m.geocode)}
                className={`cursor-pointer border-b border-line/70 last:border-0 hover:bg-paper ${m.geocode === selected ? "bg-paper" : ""}`}
                style={m.geocode === selected ? { boxShadow: `inset 3px 0 0 ${lvl(m.status?.nivel_final).hex}` } : undefined}>
                <td className="px-4 py-2.5 font-semibold">{m.nome}<span className="ml-1 font-normal text-mute">{m.uf}</span></td>
                <td className="num px-4 py-2.5 text-mute">{m.geocode}</td>
                <td className="px-4 py-2.5">{m.status ? <LevelChip n={m.status.nivel_final} size="sm" /> : "—"}</td>
                <td className="num px-4 py-2.5">{m.status?.rt?.toFixed(2) ?? "—"}</td>
                <td className="num px-4 py-2.5">{m.status ? Math.round(m.status.casos_est).toLocaleString("pt-BR") : "—"}</td>
                <td className="num px-4 py-2.5">{m.status?.variacao_pct != null ? `${m.status.variacao_pct > 0 ? "+" : ""}${m.status.variacao_pct.toFixed(0)}%` : "—"}</td>
                <td className="px-4 py-2.5">
                  <span className={`text-[11px] font-semibold ${m.modo === "live" ? "text-n1" : "text-[#8A6103]"}`}>
                    {m.modo === "live" ? "ao vivo" : m.modo === "cache" ? "cache" : "seed"}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
