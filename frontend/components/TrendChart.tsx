"use client";
import {
  Bar, CartesianGrid, ComposedChart, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { fmtDate, lvl, LEVELS, REGRAS_LABEL, seLabel, seShort } from "@/lib/levels";
import type { Ponto, RuleConfig } from "@/lib/types";

export default function TrendChart({ series, rules }: { series: Ponto[]; rules: RuleConfig | null }) {
  const data = series.slice(-30).map((p) => ({ ...p, band: 1, label: seShort(p.se) }));
  return (
    <section className="panel p-4">
      <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <div className="eyebrow">Evolução semanal</div>
          <h2 className="font-display text-[20px] font-medium leading-tight">Casos estimados e nível de alerta</h2>
        </div>
        <ul className="flex flex-wrap items-center gap-3 text-[11.5px] text-mute">
          {Object.entries(LEVELS).map(([k, l]) => (
            <li key={k} className="flex items-center gap-1.5">
              <span className="h-2.5 w-4 rounded-[2px]" style={{ background: l.soft, outline: `1px solid ${l.hex}55` }} />
              {l.cor}
            </li>
          ))}
          <li className="flex items-center gap-1.5"><span className="h-0 w-4 border-t-2 border-dashed border-ink" />Rt</li>
        </ul>
      </div>
      <div className="h-[300px] w-full">
        <ResponsiveContainer>
          <ComposedChart data={data} margin={{ top: 6, right: 4, left: -14, bottom: 0 }} barCategoryGap={0}>
            <CartesianGrid vertical={false} stroke="#E2E0D8" />
            <XAxis dataKey="label" tick={{ fontSize: 10.5, fill: "#6B685F", fontFamily: "var(--font-mono)" }} tickLine={false}
              axisLine={{ stroke: "#CFCCC1" }} interval="preserveStartEnd" minTickGap={14} />
            <YAxis yAxisId="c" allowDecimals={false} tick={{ fontSize: 10.5, fill: "#6B685F", fontFamily: "var(--font-mono)" }} tickLine={false} axisLine={false} />
            <YAxis yAxisId="rt" orientation="right" domain={[0, 3]} allowDataOverflow
              tick={{ fontSize: 10.5, fill: "#6B685F", fontFamily: "var(--font-mono)" }} tickLine={false} axisLine={false} />
            <Bar yAxisId="c" dataKey="casos_est" name="Casos estimados" isAnimationActive={false}
              background={{ fill: "transparent" }} shape={<LevelBar />} />
            {rules && <ReferenceLine yAxisId="rt" y={rules.rt_limite} stroke="#22252A" strokeOpacity={0.35} strokeDasharray="2 4" />}
            <Line yAxisId="rt" dataKey="rt" name="Rt" stroke="#1D1C1A" strokeWidth={1.6} strokeDasharray="5 3" dot={false}
              isAnimationActive={false} connectNulls />
            <Tooltip content={<Tip />} cursor={{ stroke: "#22252A", strokeOpacity: 0.25 }} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}

/* eslint-disable @typescript-eslint/no-explicit-any */
function LevelBar(props: any) {
  const { x, y, width, height, payload, background } = props;
  const l = lvl(payload?.nivel_final);
  return (
    <g>
      {background && <rect x={background.x} y={background.y} width={background.width} height={background.height} fill={l.hex} fillOpacity={0.13} />}
      <rect x={x + width / 2 - 4.5} y={y} width={9} height={Math.max(height, 0)} fill={l.hex} rx={1.5} />
    </g>
  );
}

function Tip({ active, payload }: { active?: boolean; payload?: { payload: Ponto }[] }) {
  if (!active || !payload?.length) return null;
  const p = payload[0].payload;
  const l = lvl(p.nivel_final);
  return (
    <div className="rounded-panel border border-line bg-surface p-3 text-[12px] shadow-sm">
      <div className="num mb-1 font-medium">{seLabel(p.se)} · {fmtDate(p.data_ini)}</div>
      <div className="mb-1.5 flex items-center gap-1.5 font-semibold" style={{ color: l.hex }}>
        <span className="h-2 w-2 rounded-full" style={{ background: l.hex }} />{l.cor}
        {p.nivel !== p.nivel_final && <span className="font-normal text-mute">(oficial {lvl(p.nivel).cor})</span>}
      </div>
      <div className="num text-mute">Casos est.: <b className="text-ink">{Math.round(p.casos_est)}</b></div>
      <div className="num text-mute">Rt: <b className="text-ink">{p.rt === null ? "—" : p.rt.toFixed(2)}</b></div>
      {p.tempmed !== null && <div className="num text-mute">Temp. média: {p.tempmed.toFixed(1)} °C</div>}
      {p.regras.length > 0 && <div className="mt-1 text-n3">{p.regras.map((r) => REGRAS_LABEL[r] ?? r).join(" · ")}</div>}
    </div>
  );
}
