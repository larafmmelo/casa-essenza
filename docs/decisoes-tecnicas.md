# Decisões técnicas

Registro das decisões tomadas em cada etapa, com o motivo e as alternativas consideradas.

## Etapa 1: arquitetura e setup

### Configuração com pydantic-settings
- **Motivo:** valida tipos das variáveis de ambiente e faz parte da família Pydantic já usada nos schemas.
- **Alternativas:** `os.environ` com conversões manuais (mais código, sem validação) e `python-dotenv` (mais uma dependência sem validação de tipos).

### Fábrica `create_app()` em vez de um `app` global
- **Motivo:** cada teste cria a aplicação do seu jeito, sem estado compartilhado.
- **Alternativa:** instância global, mais curta, mas mais difícil de testar isoladamente.

### Proxy do Vite em desenvolvimento
- **Motivo:** o navegador enxerga uma única origem, então não há chamadas cross-origin em desenvolvimento.
- **Alternativa:** depender só de CORS. O CORS continua configurado para o caso de frontend e API ficarem em origens diferentes.

### Tokens de design em variáveis CSS
- **Motivo:** atende a "CSS organizado por componentes com tokens" sem adicionar biblioteca de estilos.
- **Alternativa:** CSS-in-JS, que adicionaria dependência e complexidade de runtime sem necessidade nesta etapa.

### Dependências adiadas
- React Router, Lucide e Recharts entram nas etapas em que forem usados, para não adicionar dependências sem uso.

### Docker com um único serviço
- **Motivo:** a API é o único processo que precisa de contêiner agora. O frontend ainda roda com o servidor de desenvolvimento do Vite.
- **Pendência:** o frontend em produção (imagem com servidor estático e proxy reverso) fica para a Etapa 8.

### Workflow de CI com dois jobs independentes
- **Motivo:** backend (Pytest) e frontend (lint e build) falham de forma independente e ficam fáceis de ler no GitHub Actions.
- **Pendência:** a CI só é considerada válida depois de uma execução verde no GitHub Actions.

## Etapa 2: banco de dados e autenticação

### Argon2 para senhas (argon2-cffi)
- **Motivo:** é um algoritmo projetado para resistir a ataques com GPU e ASIC, e a biblioteca usa parâmetros padrão. O OWASP recomenda o Argon2id para novos sistemas.
- **Alternativa:** bcrypt, também aceito pelo documento do projeto.

### Verificação de senha com hash fictício quando o e-mail não existe
- **Motivo:** sem isso, a resposta do login seria mais rápida para e-mails inexistentes, e um atacante descobriria quais contas existem.
- **Alternativa:** retornar imediatamente. Mais simples, mas vaza informação.

### JWT com PyJWT e perfil lido do banco
- **Motivo:** o token carrega só o `sub` (id do usuário) e a expiração. O perfil é consultado no banco a cada requisição, então uma mudança de perfil ou a remoção de um usuário vale imediatamente.
- **Alternativa:** colocar o perfil no token. Evita uma consulta, mas um perfil revogado continuaria valendo até o token expirar.
- **Biblioteca:** PyJWT, uma biblioteca pequena e focada só em JWT. A alternativa é `python-jose`, que faz mais coisas e tem uma superfície maior.

### Cadastro sempre cria ASSINANTE
- **Motivo:** o schema de cadastro não aceita o campo `role`. Um administrador só é criado pelo seed, o que evita escalada de privilégio pela API pública.
- **Teste:** `test_register_ignores_role_sent_by_client`.

### Erros de negócio centralizados
- **Motivo:** `AppError` e um único handler no `main.py` transformam as exceções de domínio em respostas JSON. Os serviços não conhecem HTTP.
- **Alternativa:** `HTTPException` dentro dos serviços, que acoplaria a regra de negócio à camada HTTP.

### Índice único no banco para e-mail
- **Motivo:** a checagem no código não impede dois cadastros simultâneos com o mesmo e-mail. O índice único é a barreira final, e o serviço trata a violação como e-mail já cadastrado.
- **Normalização:** e-mails são salvos em minúsculas, para que `Ana@x.com` e `ana@x.com` não virem duas contas.

### Paginação na listagem de administradores
- **Motivo:** a listagem cresce com o número de assinantes. `limit` tem máximo de 100 para proteger o servidor.

### SQLite em desenvolvimento, Alembic para migrações
- **Motivo:** SQLite não exige serviço externo, e o SQLAlchemy 2 mantém a compatibilidade com PostgreSQL planejada.
- **Alembic:** migrações versionadas em vez de `create_all`. Em `migrations/env.py` a URL vem de `DATABASE_URL`, e o modo `render_as_batch` cuida das limitações do SQLite.
- **Teste:** `test_upgrade_head_creates_users_table_with_unique_email` aplica as migrações em um banco temporário.

### Seed do administrador a partir de variáveis de ambiente
- **Motivo:** a senha do administrador não fica no código. O seed é idempotente: se o administrador já existir, nada é alterado.
- **Alternativa:** comando de criação interativo. Mais trabalhoso e não serve para automação.

### Pendências da Etapa 2
- **Timestamps no SQLite** saem sem fuso horário. No PostgreSQL, com `timestamptz`, a resposta já sai com o fuso.
- **Sem recuperação de senha:** fica para o módulo de recuperação simulada, se houver tempo para implementá-lo com segurança.
- **Sem telas de login e cadastro:** a interface entra na Etapa 7.
