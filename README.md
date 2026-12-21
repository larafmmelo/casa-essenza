# casa-essenza

Plataforma full stack de assinatura de vinhos e cafés especiais com curadoria personalizada e recomendações inteligentes.

> **Status:** Etapa 4 (assinaturas e cobrança). Há planos, simulador de cupom com PDF, ciclo de vida da assinatura e cobrança simulada com idempotência e webhook assinado. Todos os pagamentos e valores são **simulados e fictícios**. Boxes e entregas ainda não foram implementadas.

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
python -m scripts.seed_catalog   # carrega o catálogo de demonstração, com dados fictícios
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

### Endpoints de catálogo e Palate Matrix

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/api/products` | público | Produtos ativos, com filtro `product_type` e paginação |
| GET | `/api/products/{id}` | público | Detalhe de um produto ativo |
| POST / PATCH / DELETE | `/api/products` | ADMIN | Cadastro, alteração parcial e desativação |
| GET / POST | `/api/producers`, `/api/regions` | público / ADMIN | Listagem e cadastro |
| GET / PUT | `/api/palate-profile` | autenticado | Perfil sensorial do assinante |
| GET | `/api/palate-profile/matches` | autenticado | Produtos com percentual de compatibilidade |

As regras de compatibilidade estão em [docs/regras-de-compatibilidade.md](docs/regras-de-compatibilidade.md).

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

### Endpoints de assinatura e cobrança

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/api/simulator/quote` | público | Cupom com produtos, desconto, frete e total do ciclo |
| POST | `/api/subscriptions` | autenticado | Cria a assinatura (uma aberta por assinante) |
| GET | `/api/subscriptions` | autenticado | Assinaturas do próprio assinante |
| GET | `/api/subscriptions/{id}` | dono ou ADMIN | Detalhe da assinatura |
| POST | `/api/subscriptions/{id}/pause`, `/resume`, `/cancel` | dono ou ADMIN | Muda o status, com transições validadas |
| GET | `/api/subscriptions/{id}/status-history` | dono ou ADMIN | Histórico de mudanças de status |
| GET | `/api/subscriptions/{id}/summary.pdf` | dono ou ADMIN | Resumo da assinatura em PDF |
| GET | `/api/subscriptions/{id}/charges` | dono ou ADMIN | Histórico de tentativas de cobrança |
| POST | `/api/subscriptions/{id}/charges` | ADMIN | Cobrança simulada (`APROVADO`, `FALHA` ou `RETRY`), com cabeçalho `Idempotency-Key` |
| POST | `/api/subscriptions/{id}/charges/retry` | ADMIN | Nova tentativa para uma cobrança pendente (`RETRY`), limitada a 3 por período |
| POST | `/api/webhooks/payments` | assinatura HMAC | Evento simulado do provedor, aceito uma única vez por `event_id` |
| POST | `/api/subscriptions/{id}/boxes` | ADMIN | Monta a caixa da próxima edição com o melhor percentual por tipo |
| GET | `/api/subscriptions/{id}/boxes` | dono ou ADMIN | Caixas da assinatura |
| GET | `/api/boxes/{id}` | dono ou ADMIN | Detalhe da caixa, com `swap_open` |
| POST | `/api/boxes/{id}/items/{item_id}/swap` | dono | Troca um item dentro de 48 horas (compatibilidade mínima de 60%) |
| POST | `/api/boxes/{id}/status` | ADMIN | Avança o tracker: MONTADA, EM_TRANSITO, ENTREGUE |
| GET | `/api/boxes/{id}/status-history` | dono ou ADMIN | Histórico do tracker de entrega |
| GET / POST | `/api/tasting-notes` | autenticado | Diário de degustação (só produtos recebidos em caixa entregue) |
| GET / PATCH / DELETE | `/api/tasting-notes/{id}` | dono | Leitura, edição e exclusão do registro |
| POST / GET | `/api/tasting-notes/{id}/photo` | dono | Foto JPEG, PNG ou WEBP de até 3 MB |
| GET | `/api/pairing/recommendations` | público | Vinho e café para ocasião, prato, momento e sabor |
| GET | `/api/products/{id}/brew-recipe` | público | Receita de extração do café |
| GET | `/api/playlist/tracks` | público | Faixas de demonstração, com filtro `occasion` |
| POST | `/api/sommelier/ask` | autenticado | Pergunta ao Sommelier (RAG textual, modo demonstrativo) |
| GET | `/api/admin/metrics` | ADMIN | Assinantes ativos e pausados, taxa de troca, caixas montadas |
| GET | `/api/admin/metrics/product-ratings` | ADMIN | Média de avaliações por produto (lote) |
| GET | `/api/admin/churn-risk` | ADMIN | Risco de cancelamento por regra transparente (`docs/regras-de-churn.md`) |
| GET | `/api/admin/subscriptions` | ADMIN | Assinaturas com filtro `status` e paginação |

Os valores de demonstração estão em `app/services/pricing.py`. O webhook exige o cabeçalho `X-Webhook-Signature`, com HMAC-SHA256 do corpo usando `PAYMENT_WEBHOOK_SECRET`.
