# ESCOPO — Sentinela CAP (entrega 21/12/2026)

## Dentro (P0)
- Integração real com InfoDengue `/api/alertcity` (dengue, chikungunya, zika), qualquer geocode IBGE de 7 dígitos.
- Cache em DuckDB (`sentinela.duckdb`) + fallback: último dado em cache → seed realista. UI mostra a origem.
- Motor de regras híbrido: nível oficial + regras do gestor (Rt > limite; crescimento > X% em N semanas seguidas). Regras editáveis via API/UI.
- Gerador CAP v1.2 (JSON + XML), `category = Health`, alerta automático para nível ≥ 3.
- Endpoints: `/api/health`, `/api/municipalities`, `/api/sync/{geocode}`, `/api/timeseries/{geocode}`, `/api/alerts`, `/api/alerts/{id}/cap`, mais `/api/rules` (GET/PUT) e `/api/simulate/{geocode}` (demo).
- Frontend: seletor, KPIs, gráfico com faixas de nível, mockup de celular, inspetor CAP, "Simular Pico".
- Testes pytest + `tsc --noEmit` + `next build`. Docker Compose + Caddy (HTTPS). Web Push (VAPID). README.

## Fora de escopo hoje
- Envio real de SMS / Cell Broadcast (Web Push entrou na v1.1).
- Login, autenticação, multiusuário, RBAC (a API de regras e simulação fica aberta — ver riscos no README).
- Ingestão de CSVs do OpenDataSUS/SINAN.
- Polígonos geográficos (`area.polygon`) — usamos `areaDesc` + geocode IBGE.
- Agendamento periódico de sincronização (sync é manual + best-effort no boot).
- HTTPS automático (colocar Cloudflare/Certbot depois).

## Poder de simplificação (Agente 0)
Se uma lib quebrar o build: trocar por alternativa mais simples (ex.: sem `next/font`, SVG manual no lugar de Recharts) sem pedir aprovação.

## Regras de decisão
- Elevação por regra: +1 nível (máx. 4), não acumulativa entre regras.
- Simulação usa `status=Exercise` no CAP (nunca confundir com alerta real).
