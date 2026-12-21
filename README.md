# Sentinela CAP — Sistema de Alertas Epidemiológicos

Plataforma de interoperabilidade para vigilância em saúde pública, inspirada no modelo do *Defesa Civil Alerta*:
dados epidemiológicos reais → motor de regras → alerta padronizado **CAP v1.2 (category = Health)**.

## O problema
Avisos sobre surtos (dengue, chikungunya, zika) chegam à população e a outros sistemas de forma **fragmentada**: boletins em PDF,
painéis isolados, planilhas, mensagens manuais por município. Cada ente usa um formato diferente, o que impede que operadoras,
aplicativos e painéis municipais consumam o mesmo aviso de forma automática e confiável.

## Como o Sentinela resolve
| Camada | O que faz |
|---|---|
| **Dados** — [InfoDengue](https://info.dengue.mat.br) (Fiocruz/FGV) | Consulta real à API `alertcity` (qualquer geocode IBGE de 7 dígitos), com nível oficial 1–4, `Rt`, casos estimados e clima. |
| **Regras próprias** | Gestor define limites: `Rt` acima de X, ou crescimento > Y% por N semanas seguidas ⇒ eleva o nível (+1, máx. Vermelho). |
| **Padrão CAP v1.2** | Nível ≥ Laranja gera automaticamente um alerta OASIS CAP (`category: Health`) em **JSON** e **XML**, pronto para integração. |
| **Resiliência** | Dados salvos em DuckDB. Se o InfoDengue falhar: último cache → seed realista. A UI informa **"Dados ao vivo (InfoDengue)"** ou **"Modo cache/contingência"**. |

Interface: seletor de município/agravo, KPIs, gráfico com faixas de nível, prévia de celular com o alerta, inspetor CAP (copiar/baixar) e **Simular Pico (Demo)**
(gera alerta Vermelho com `status=Exercise`, sem risco de confusão com alerta real).

## Rodar local
```bash
# backend (Python 3.12)
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn app.asgi:app --port 8000          # docs: http://localhost:8000/docs
.venv/bin/python -m pytest -q                        # testes

# frontend (Node 22)
cd frontend && npm install && npm run typecheck && npm run build
BACKEND_URL=http://localhost:8000 npm run dev        # http://localhost:3000  (/api é proxied)
```

## Deploy na VPS HostGator (Docker + HTTPS automático)
Pré-requisito: VPS Linux com Docker + plugin Compose e **portas 80 e 443 abertas**.
```bash
git clone <repo> sentinela && cd sentinela      # ou envie a pasta via scp/rsync
cp .env.example .env
```
1. **Domínio/HTTPS:** edite `APP_DOMAIN` no `.env`. Sem domínio? Use o IP da VPS com traços + `.sslip.io`:
   IP `203.0.113.10` → `APP_DOMAIN=203-0-113-10.sslip.io`. O Caddy emite o certificado Let's Encrypt sozinho.
2. **Chaves Web Push (VAPID):**
   ```bash
   docker compose build backend
   docker compose run --rm backend python scripts/generate_vapid.py seu@email.com
   ```
   Cole as 3 linhas impressas (`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_CLAIM_EMAIL`) no `.env`.
3. **Subir:** `docker compose up -d --build` e abra `https://SEU-DOMINIO`. Teste: `curl https://SEU-DOMINIO/api/health`.

- Caddy expõe 80/443; `/api/*` → backend, o resto → frontend. Backend e frontend não ficam públicos.
- Certificados persistem nos volumes `caddy_data`/`caddy_config`; dados em `sentinela-data` (`/data/sentinela.duckdb`).
- O build do frontend baixa fontes do Google (precisa de internet na VPS durante o build).
- **Backend roda com 1 worker de propósito** (DuckDB usa lock de arquivo).
- Local/teste: `APP_DOMAIN=localhost` (certificado interno do Caddy; o navegador avisará) — ou use `HTTP_PORT`/`HTTPS_PORT` se 80/443 estiverem ocupadas.

## Web Push (alertas no dispositivo)
Botão **"Ativar alertas no meu dispositivo"** no cabeçalho: pede permissão, registra o Service Worker (`/sw.js`) e inscreve o aparelho.
O backend envia push (VAPID, via `pywebpush`, sem serviço pago) ao **Simular Pico** e quando um novo alerta Laranja/Vermelho é gerado no sync,
com `headline` + `instruction` do CAP (simulações levam `[EXERCÍCIO]`). Inscrições expiradas (404/410) são removidas automaticamente.
Exige HTTPS (ou `localhost`). **iPhone:** Compartilhar → Adicionar à Tela de Início (iOS 16.4+).
Endpoints: `GET /api/push/public-key` (503 se VAPID ausente), `POST /api/push/subscribe`, `POST /api/push/test`.

## API (resumo — contrato completo em [docs/API_CONTRATO.md](docs/API_CONTRATO.md))
`GET /api/health` · `GET /api/municipalities` · `POST /api/sync/{geocode}` · `GET /api/timeseries/{geocode}?disease=` ·
`GET /api/alerts` · `GET /api/alerts/{id}/cap?format=json|xml` · `GET|PUT /api/rules` · `POST /api/simulate/{geocode}` · `/api/push/*`

## Limitações conhecidas (ver [ESCOPO.md](ESCOPO.md))
- **Sem autenticação**: `PUT /api/rules`, `POST /api/sync` `POST /api/simulate` e `POST /api/push/test` são abertos. Restrinja por firewall/Basic Auth no Caddy (`basic_auth`) antes de expor publicamente.
- Nenhum SMS/Cell Broadcast é enviado: o sistema **produz** o CAP; a distribuição é de quem consome.
- Dados do InfoDengue são estimativas por nowcasting; a semana mais recente pode ser revisada.
- O JSON CAP é um espelho do XML oficial (o CAP v1.2 normativo é XML).
