# StageFlow Radar

Coletor e filtro automático de vagas de estágio em tecnologia (Python pure-stdlib + GitHub Actions), integrado diretamente à API REST autenticada por JWT do **[StageFlow](https://github.com/Daniel-Bretzke/stageflow)**.

## Arquitetura (2 projetos integrados)

1. **`stageflow-radar` (este repositório):** consulta fontes públicas com API oficial (issues de vagas tech BR no GitHub + API pública da Remotive), filtra por estágio, modalidade (`Remoto` / `Curitiba`), stack e compatibilidade de horário (bloqueando vagas restritas ao turno da manhã), deduplica em `data/seen.json` e envia as vagas novas via REST API (JWT) para a coluna `Salvas` do StageFlow + relatório diário `VAGAS_RECENTES.md` (e Discord Webhook opcional).
2. **`stageflow`:** aplicação Full-Stack em React + TypeScript + Express + Prisma onde você gerencia o Kanban, métricas e follow-ups das vagas capturadas.

## Como rodar localmente

```bash
# 1. Rodar os testes unitários (zero dependências externas)
python -m unittest discover -s tests -v

# 2. Testar coleta em modo simulação (dry-run)
python run_radar.py --dry-run

# 3. Coletar e enviar direto para o StageFlow rodando localmente (localhost:3333)
cp .env.example .env
python run_radar.py --push-stageflow
```
