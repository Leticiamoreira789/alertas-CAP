# Contrato da API (v1) — base `/api`

Níveis: 1 Verde, 2 Amarelo, 3 Laranja, 4 Vermelho. `disease` ∈ `dengue|chikungunya|zika`. `geocode` = 7 dígitos IBGE.
`modo` ∈ `live` ("Dados ao vivo (InfoDengue)") | `cache` | `contingencia` (seed). UI trata `cache`/`contingencia` como "Modo cache/contingência".

| Método | Rota | Resposta |
|---|---|---|
| GET | `/health` | `{status, db, version, time}` |
| GET | `/municipalities?disease=dengue` | `[{geocode,nome,uf,populacao,disease,modo,atualizado_em,status:{se,data_ini,nivel_oficial,nivel_final,rt,casos_est,variacao_pct,regras[]}|null}]` |
| POST | `/sync/{geocode}?disease=dengue` | `{geocode,disease,modo,fonte,semanas,atualizado_em,mensagem,alertas_ativos[],status}` — 404 se geocode inexistente no InfoDengue; 502 se API fora e sem cache/seed |
| GET | `/timeseries/{geocode}?disease=dengue` | `{municipio:{geocode,nome,uf,populacao},disease,modo,atualizado_em,regras:{...},status,series:[{se,data_ini,casos_est,casos,rt,tempmed,umidmed,nivel,nivel_final,regras[]}]}` |
| GET | `/alerts?ativos=true` | `[{id,geocode,municipio,uf,disease,se,nivel,severity,origem,simulado,ativo,sent,headline,mensagem}]` |
| GET | `/alerts/{id}/cap?format=json\|xml` | CAP v1.2 (`application/json` ou `application/cap+xml`) |
| GET/PUT | `/rules` | `{rt_limite,crescimento_pct,semanas_consecutivas,min_casos,elevacao,ativa}` (PUT recalcula alertas) |
| POST | `/simulate/{geocode}?disease=dengue` | alerta simulado (nível 4, CAP `status=Exercise`), mesmo formato de item de `/alerts` |
| GET | `/push/public-key` | `{publicKey}` — 503 se VAPID não configurado |
| POST | `/push/subscribe` | body `{endpoint,keys:{p256dh,auth},geocode?}` → `{ok,inscritos}` (upsert por endpoint) |
| POST | `/push/test` | `{enviados,removidos,falhas}` |

`/simulate` e `/sync` (quando criam alerta novo) incluem `push:{enviados,removidos,falhas}`; `/sync` inclui `alertas_novos[]`.

CAP JSON: espelho do XML — `{"alert":{identifier,sender,sent,status,msgType,scope,info:[{language,category:"Health",event,responseType,urgency,severity,certainty,effective,expires,senderName,headline,description,instruction,web,parameter[],area[{areaDesc,geocode[{valueName,value}]}]}]}}`.
