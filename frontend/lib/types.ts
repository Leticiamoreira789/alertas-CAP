export type Disease = "dengue" | "chikungunya" | "zika";
export type Modo = "live" | "cache" | "contingencia" | null;

export interface Status {
  se: number;
  data_ini: string | null;
  nivel_oficial: number;
  nivel_final: number;
  rt: number | null;
  casos_est: number;
  variacao_pct: number | null;
  regras: string[];
}
export interface MunicipioResumo {
  geocode: string;
  nome: string;
  uf: string;
  populacao: number;
  modo: Modo;
  atualizado_em: string | null;
  status: Status | null;
}
export interface Ponto {
  se: number;
  data_ini: string | null;
  casos_est: number;
  casos: number;
  rt: number | null;
  tempmed: number | null;
  umidmed: number | null;
  nivel: number;
  nivel_final: number;
  regras: string[];
}
export interface RuleConfig {
  rt_limite: number;
  crescimento_pct: number;
  semanas_consecutivas: number;
  min_casos: number;
  elevacao: number;
  ativa: boolean;
}
export interface Timeseries {
  municipio: { geocode: string; nome: string; uf: string; populacao: number };
  disease: Disease;
  modo: Modo;
  atualizado_em: string | null;
  regras: RuleConfig;
  status: Status | null;
  series: Ponto[];
}
export interface AlertItem {
  id: string;
  geocode: string;
  municipio: string;
  uf: string;
  disease: Disease;
  se: number;
  nivel: number;
  severity: string;
  origem: string;
  simulado: boolean;
  ativo: boolean;
  sent: string;
  headline: string;
  mensagem: string;
}
export interface SyncResult {
  modo: Modo;
  mensagem: string;
  semanas: number;
  atualizado_em: string | null;
  alertas_ativos: string[];
}
