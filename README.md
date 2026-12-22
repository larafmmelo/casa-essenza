# CASA ESSENZA

Plataforma full stack de assinatura de vinhos e cafés especiais, com curadoria personalizada por perfil sensorial.

> **Aviso:** todos os produtos, preços, cobranças, pagamentos, faixas de áudio e avaliações são **fictícios e simulados**. Nenhum pagamento real é processado e nenhum dado pessoal é usado.

## 1. Identidade

CASA ESSENZA é uma assinatura fictícia de vinhos e cafés. O assinante descreve o próprio paladar em cinco eixos (acidez, corpo, doçura, intensidade e complexidade) e recebe uma caixa montada com os produtos mais compatíveis. A identidade visual usa tons de bordô, creme e espresso, e a playlist de harmonização tem estética cromada.

## 2. Problema que resolve

Quem assina vinhos ou cafés costuma receber produtos que não combinam com o gosto. Este projeto mostra como um catálogo estruturado, um perfil sensorial e regras transparentes podem orientar a curadoria, permitir trocas dentro de um prazo e registrar as impressões do assinante.

## 3. Funcionalidades

- **Autenticação e permissões:** cadastro e login com JWT, senhas com Argon2 e dois papéis (assinante e administrador).
- **Catálogo:** produtos de vinho e café, com produtor, região, notas de prova, preparo e harmonização. Administradores cadastram e desativam produtos.
- **Palate Matrix:** perfil sensorial em cinco eixos e compatibilidade por produto, com fórmula documentada.
- **Assinaturas:** planos (vinhos, cafés ou duo), periodicidade com desconto, ciclo de vida (ativa, pausada, cancelada) e resumo em PDF.
- **Cobrança simulada:** resultados `APROVADO`, `FALHA` e `RETRY`, com idempotência por `Idempotency-Key` e limite de tentativas por período.
- **Webhook assinado:** eventos de pagamento verificados por HMAC-SHA256 e aceitos uma única vez.
- **Caixa e troca:** curadoria automática da caixa, troca de item em até 48 horas (decidida no servidor), tracker de entrega que só avança.
- **Diário de degustação:** registros só para produtos recebidos em caixa entregue, com fotos validadas pelo conteúdo do arquivo.
- **Pairing Studio:** sugestão de vinho e café por ocasião, prato, momento e preferência, com justificativas.
- **Sommelier:** perguntas sobre as fichas do catálogo, em modo demonstrativo.
- **Brew Timer:** cronômetro de extração com as etapas da receita, que continua rodando ao navegar entre telas.
- **Playlist de demonstração:** mini-player com faixas fictícias, sem áudio.
- **Painel administrativo:** indicadores, média de avaliações por lote, risco de cancelamento e tracker de entrega.

## 4. Tecnologias

**Backend:** Python 3.13, FastAPI, Pydantic, SQLAlchemy 2, Alembic, Argon2 (argon2-cffi), PyJWT (HS256), ReportLab (PDF), Pytest e HTTPX.

**Frontend:** React 19, TypeScript, Vite, React Router, Recharts, Lucide e Vitest com Testing Library.

**Infraestrutura:** SQLite no desenvolvimento, Docker e Docker Compose, GitHub Actions para CI.

## 5. Arquitetura

```
Navegador ──► Vite (dev, porta 5173) ──proxy /api──► FastAPI (porta 8000)
                                                         │
                                  rotas (app/api)  ──►  serviços (app/services)  ──►  SQLAlchemy ──► SQLite
                                  validação (schemas)    regras de negócio             modelos (app/models)
```

- **Rotas** tratam HTTP, validação e permissões. Não contêm regras de negócio.
- **Serviços** concentram as regras (compatibilidade, janela de troca, idempotência, churn) e não conhecem HTTP.
- **Erros de negócio** são exceções do domínio, convertidas em respostas HTTP por um único manipulador.
- **Frontend** separa serviços de API, contextos globais (sessão e cronômetro) e telas.

## 6. Estrutura do repositório

```
backend/
  app/core/        configuração, banco, segurança (hash e JWT), relógio e exceções
  app/models/      modelos SQLAlchemy
  app/schemas/     contratos de entrada e saída (Pydantic)
  app/services/    regras de negócio, sem acesso a HTTP
  app/api/         rotas e dependências de autenticação
  migrations/      migrações do Alembic
  scripts/         seeds (administrador e catálogo de demonstração)
  tests/           testes com Pytest e HTTPX
frontend/
  src/pages/       telas
  src/components/  componentes visuais compartilhados
  src/context/     sessão e cronômetro (estado global)
  src/hooks/       hooks de carregamento e acesso aos contextos
  src/services/    comunicação com a API, uma pasta por domínio
  src/features/    lógica pura (cronômetro de extração)
  src/styles/      tokens de design
docs/              decisões técnicas e regras de negócio
docs/assets/       capturas de tela usadas neste README
.github/workflows/ CI (Pytest e frontend)
```

## 7. Como executar localmente

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env             # ajuste JWT_SECRET_KEY e a senha do administrador
alembic upgrade head             # cria as tabelas
python -m scripts.seed_admin     # cria o administrador inicial (pode repetir sem efeito)
python -m scripts.seed_catalog   # carrega o catálogo de demonstração (dados fictícios)
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Acesse http://127.0.0.1:5173. As chamadas para `/api` são encaminhadas ao backend na porta 8000.

## 8. Como executar com Docker

> **Status:** o `Dockerfile` e o `docker-compose.yml` foram revisados e o layout da imagem foi simulado localmente com usuário não-root, migração, seed, servidor e healthcheck. **O `docker build` ainda não foi executado neste ambiente**, porque o registro de imagens não estava acessível. Esta seção deve ser validada antes de ser considerada concluída.

```bash
cp backend/.env.example backend/.env      # obrigatório: defina JWT_SECRET_KEY
docker compose up --build -d
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m scripts.seed_admin
```

A API fica em http://127.0.0.1:8000. O banco e as fotos ficam em volumes nomeados. O contêiner roda com um usuário sem privilégios e tem healthcheck em `/api/health`.

## 9. Como executar os testes

```bash
cd backend && pytest             # 143 testes: compatibilidade, autenticação, RBAC, assinaturas, cobrança, webhook, churn e mais
cd frontend && npm test          # 18 testes: cronômetro, cliente de API, login e navegação do cronômetro
cd frontend && npm run lint && npm run build
```

Os testes do backend usam SQLite em memória e não precisam de configuração adicional. O CI executa os mesmos comandos a cada push e pull request.

## 10. Documentação da API

Com a API rodando, a documentação interativa fica em http://127.0.0.1:8000/docs (Swagger UI) e o esquema OpenAPI em `/openapi.json`.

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


### Endpoints de assinatura, caixa, diário e painel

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

## 11. Variáveis de ambiente

Todas as variáveis ficam documentadas em `backend/.env.example`. O arquivo `.env` nunca é versionado.

| Variável | Obrigatória | Descrição |
|---|---|---|
| `JWT_SECRET_KEY` | sim | Segredo do JWT, com pelo menos 32 caracteres. Sem ele a aplicação não inicia. |
| `DATABASE_URL` | não | Banco SQLAlchemy. Padrão: SQLite local. |
| `CORS_ORIGINS` | não | Lista JSON de origens permitidas, como `["http://localhost:5173"]`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | não | Validade do token. Padrão: 60. |
| `PAYMENT_WEBHOOK_SECRET` | para webhooks | Segredo HMAC dos eventos simulados, com pelo menos 32 caracteres. Sem ele o endpoint recusa eventos. |
| `UPLOAD_DIR` | não | Pasta das fotos do diário. Padrão: `uploads`, fora do Git. |
| `ADMIN_SEED_NAME`, `ADMIN_SEED_EMAIL`, `ADMIN_SEED_PASSWORD` | só para o seed | Dados do administrador inicial. |

Gere um segredo com: `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

## 12. Decisões técnicas

O detalhe de cada decisão está em [docs/decisoes-tecnicas.md](docs/decisoes-tecnicas.md). Resumo:

- **Arquitetura:** rotas finas, regras em serviços sem HTTP, erros de domínio convertidos em respostas em um único lugar. Assim as regras são testáveis sem subir a API.
- **Persistência:** SQLAlchemy com migrações do Alembic. Restrições como intervalos de notas, uma assinatura aberta por assinante e uma cobrança aprovada por período ficam no próprio banco, não só no código.
- **Autenticação:** JWT HS256 com `sub` e `exp`. O papel é lido do banco a cada requisição, então rebaixar um administrador vale imediatamente. Senhas com Argon2. O login compara com um hash fictício quando o e-mail não existe, para não revelar cadastros pelo tempo de resposta.
- **Idempotência:** cobranças exigem `Idempotency-Key`. Repetir a mesma chave devolve o mesmo resultado. Um pedido com a mesma chave e outro resultado é recusado. Webhooks são aceitos uma única vez por `event_id`.
- **Regras no servidor:** a janela de 48 horas, a compatibilidade mínima de troca e a ordem do tracker são decididas pela API. O frontend só exibe o resultado.
- **Microinterações:** o cronômetro usa `Date.now()` e fica num provedor acima das rotas, então não se perde ao navegar. Sliders atualizam o radar em tempo real. Estados de carregamento, erro e vazio são uniformes em todas as telas.

## 13. Limitações e funcionalidades demonstrativas

- **Pagamentos:** toda cobrança é simulada. Não há integração com provedor real de pagamento.
- **Sommelier:** não há modelo de linguagem nem busca vetorial. A resposta é montada a partir das fichas e se identifica como modo demonstrativo.
- **Churn:** é uma regra de pontos transparente, não machine learning. Os pesos não foram calibrados com dados reais.
- **Playlist:** faixas fictícias, sem áudio e sem links. Nenhuma música protegida é usada.
- **Banco:** SQLite em desenvolvimento. A migração e o seed foram verificados só em SQLite.
- **Fotos:** gravadas em disco local, sem armazenamento externo.
- **Login:** há limite de 5 falhas por e-mail em 15 minutos, depois disso a API responde HTTP 429. O contador fica em memória: reinicia com o processo e não é compartilhado entre réplicas. Não há renovação de token.
- **Frontend:** o token fica no `localStorage`, o que expõe a sessão a scripts injetados na página. Para produção, o esperado é cookie HttpOnly.
- **Docker:** o build ainda não foi executado; ver seção 8.
- **Telas:** o diário aceita foto (JPEG, PNG ou WEBP, até 3 MB) e o painel cadastra produtos, produtores e regiões e desativa produtos. Ainda não há tela para editar um produto existente.
- **Verificação visual:** capturas feitas em Chrome headless, em largura de desktop. Celular e outros navegadores não foram conferidos.

## 14. Dados e cobranças fictícios

Produtos, produtores, regiões, preços, frete, descontos, cobranças, faixas musicais e avaliações são fictícios e servem para demonstração. Nenhum deles representa uma oferta real. O projeto não coleta dados pessoais reais.

## Demonstração

### Capturas de tela

| Tela | Arquivo |
|---|---|
| Início e estado da API | `docs/assets/tela-inicio.png` |
| Catálogo com filtros | `docs/assets/tela-catalogo.png` |
| Harmonização (Pairing Studio) | `docs/assets/tela-harmonizacao.png` |
| Brew Timer com etapas da receita | `docs/assets/tela-cronometro.png` |
| Playlist de demonstração | `docs/assets/tela-playlist.png` |
| Diário de degustação com foto | `docs/assets/tela-diario.png` |
| Painel administrativo | `docs/assets/tela-admin.png` |

![Catálogo](docs/assets/tela-catalogo.png)

![Brew Timer](docs/assets/tela-cronometro.png)

### Pendências de demonstração

- **`docs/assets/swagger.png`:** a captura do Swagger UI ainda não foi feita. O Swagger carrega recursos de um CDN, que estava bloqueado no ambiente de captura.
- **`docs/assets/demo.gif`:** ainda não foi gravado. Roteiro sugerido, nesta ordem: cadastro e login; perfil de paladar com radar; catálogo com filtro; assinatura e caixa com troca dentro de 48 horas; diário de degustação; harmonização; Brew Timer navegando para outra tela e voltando; painel administrativo com indicadores e risco de churn.
- **Telas logadas:** diário e painel já estão em `docs/assets`. Assinatura, paladar e Sommelier foram capturadas em desktop, mas ainda não foram incluídas no repositório.

## Licença

Projeto de portfólio. Uso livre para estudo e avaliação.
