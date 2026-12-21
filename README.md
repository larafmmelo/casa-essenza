# casa-essenza

Plataforma full stack de assinatura de vinhos e cafés especiais com curadoria personalizada e recomendações inteligentes.

> **Status:** Etapa 2 (banco de dados e autenticação). Há cadastro, login com JWT, perfis `ASSINANTE` e `ADMIN` e uma rota administrativa protegida. As funcionalidades de assinatura, curadoria e entregas ainda não foram implementadas.

## Estrutura

```
backend/    API em FastAPI
  app/core/     configuração, banco, segurança (hash e JWT) e exceções
  app/models/   modelos SQLAlchemy
  app/schemas/  contratos de entrada e saída (Pydantic)
  app/services/ regras de negócio, sem acesso a HTTP
  app/api/      rotas e dependências de autenticação
  migrations/   migrações do Alembic
  scripts/      comandos auxiliares (seed do administrador)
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
cp .env.example .env             # ajuste JWT_SECRET_KEY e a senha do administrador
alembic upgrade head             # cria as tabelas
python -m scripts.seed_admin     # cria o administrador inicial (pode repetir sem efeito)
uvicorn app.main:app --reload
```

A documentação Swagger fica em http://127.0.0.1:8000/docs.

### Endpoints de autenticação

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| POST | `/api/auth/register` | público | Cadastro de assinante |
| POST | `/api/auth/login` | público | Retorna o token JWT |
| GET | `/api/auth/me` | autenticado | Dados do usuário do token |
| GET | `/api/admin/users` | ADMIN | Lista usuários com `limit` e `offset` |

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
