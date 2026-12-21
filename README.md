# casa-essenza

Plataforma full stack de assinatura de vinhos e cafés especiais com curadoria personalizada e recomendações inteligentes.

> **Status:** Etapa 1 (arquitetura e setup inicial). A aplicação já sobe em desenvolvimento, com uma rota de saúde integrada ao frontend. As funcionalidades de negócio ainda não foram implementadas.

## Estrutura

```
backend/    API em FastAPI
  app/core/     configuração por ambiente
  app/api/      rotas
  app/schemas/  contratos de entrada e saída (Pydantic)
  tests/        testes com Pytest e HTTPX
frontend/   interface em React, TypeScript e Vite
  src/components/  componentes visuais
  src/services/    comunicação com a API
  src/styles/      tokens de design (cores, fontes, espaçamentos)
```

## Como executar em desenvolvimento

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

A documentação Swagger fica em http://127.0.0.1:8000/docs.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Acesse http://127.0.0.1:5173. As chamadas para `/api` são encaminhadas ao backend na porta 8000.

## Como executar os testes

```bash
cd backend && pytest
cd frontend && npm run build && npm run lint
```
