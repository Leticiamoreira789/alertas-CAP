export const LEVELS: Record<number, { cor: string; rotulo: string; hex: string; soft: string; text: string }> = {
  1: { cor: "Verde", rotulo: "Baixo", hex: "#15803D", soft: "rgba(21,128,61,0.13)", text: "text-n1" },
  2: { cor: "Amarelo", rotulo: "Atenção", hex: "#CA8A04", soft: "rgba(202,138,4,0.16)", text: "text-n2" },
  3: { cor: "Laranja", rotulo: "Alerta", hex: "#EA580C", soft: "rgba(234,88,12,0.15)", text: "text-n3" },
  4: { cor: "Vermelho", rotulo: "Emergência", hex: "#B91C1C", soft: "rgba(185,28,28,0.15)", text: "text-n4" },
};
export const lvl = (n: number | null | undefined) => LEVELS[n && LEVELS[n] ? n : 1];

export const DISEASES = [
  { id: "dengue", label: "Dengue" },
  { id: "chikungunya", label: "Chikungunya" },
  { id: "zika", label: "Zika" },
] as const;

export const REGRAS_LABEL: Record<string, string> = {
  RT_ACIMA_LIMITE: "Rt acima do limite",
  CRESCIMENTO_ACELERADO: "Crescimento acelerado",
  SIMULACAO: "Simulação",
};

export const seLabel = (se: number) => `SE ${String(se).slice(4)}/${String(se).slice(0, 4)}`;
export const seShort = (se: number) => `S${String(se).slice(4)}`;

export const fmtDate = (iso: string | null, opts: Intl.DateTimeFormatOptions = { day: "2-digit", month: "short" }) =>
  iso ? new Date(iso.length === 10 ? iso + "T12:00:00" : iso).toLocaleDateString("pt-BR", { timeZone: "America/Sao_Paulo", ...opts }) : "—";

export const fmtTime = (iso: string | null) =>
  iso ? new Date(iso).toLocaleTimeString("pt-BR", { timeZone: "America/Sao_Paulo", hour: "2-digit", minute: "2-digit" }) : "—";

export const fmtStamp = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("pt-BR", { timeZone: "America/Sao_Paulo", dateStyle: "short", timeStyle: "short" }) : "—";
