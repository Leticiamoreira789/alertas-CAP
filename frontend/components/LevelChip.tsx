import { lvl } from "@/lib/levels";

export default function LevelChip({ n, size = "md" }: { n: number; size?: "sm" | "md" }) {
  const l = lvl(n);
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-semibold ${size === "sm" ? "px-2 py-0.5 text-[11px]" : "px-2.5 py-1 text-[12px]"}`}
      style={{ background: l.soft, color: l.hex }}
    >
      <span className="h-2 w-2 rounded-full" style={{ background: l.hex }} />
      {l.cor}
    </span>
  );
}
