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

## Etapa 3: catálogo e curadoria (Palate Matrix)

### Compatibilidade como média linear, com pesos iguais
- **Motivo:** cada dimensão contribui com `1 - |preferência - atributo| / 100`, e o match é a média arredondada. É fácil de explicar em entrevista e de testar com exemplos calculados à mão.
- **Alternativas:** pesos por dimensão ou distância euclidiana. São mais precisas, mas mais difíceis de justificar sem dados reais de análise sensorial.
- **Documentação e testes:** a regra está em `docs/regras-de-compatibilidade.md` e é coberta por `tests/test_palate_match.py`.

### Cálculo no backend
- **Motivo:** o documento do projeto exige que o percentual seja calculado no servidor. A interface apenas mostra o resultado.

### Dimensões com escala 0-100 e restrições no banco
- **Motivo:** o `CHECK` impede valores fora da faixa mesmo que uma regra de validação seja contornada. O teste `test_database_rejects_score_out_of_range` cobre isso.

### Produto desativado em vez de apagado
- **Motivo:** produtos que já foram entregues a assinantes precisam manter o histórico. A rota `DELETE` apenas marca `is_active = false`, e o catálogo público deixa de mostrar o produto.

### Leitura pública e escrita restrita ao administrador
- **Motivo:** o catálogo é a vitrine do produto. Só o administrador cadastra e altera itens, com o mesmo `require_role` da Etapa 2.

### Perfil com um registro por usuário e upsert
- **Motivo:** `PUT /api/palate-profile` cria ou atualiza com uma única operação. `user_id` tem índice único, e a exclusão do usuário apaga o perfil em cascata.

### Seed de catálogo com dados fictícios
- **Motivo:** permite testar o match com dados coerentes. Os produtores são inventados e os valores sensoriais são ilustrativos, não análises reais. Regiões são regiões geográficas reais.

### Swap de produtos adiado para a Etapa 5
- **Motivo:** a troca de itens depende da box mensal, que só existe nas etapas 4 e 5. Implementar a troca agora exigiria uma box provisória que seria refeita depois.
- **Decisão:** a regra das 48 horas e a verificação de compatibilidade dos substitutos entram junto com a box.

### Palate Matrix sem interface nesta etapa
- **Motivo:** os sliders e o gráfico de radar dependem do frontend, que está previsto para a Etapa 7. O backend já expõe tudo o que a interface precisa.

## Etapa 4: assinaturas e cobrança

### Cobrança simulada sem integração de pagamento
- **Motivo:** o documento do projeto proíbe pagamentos reais e dados de cartão. O resultado da cobrança (`APROVADO`, `FALHA` ou `RETRY`) é informado pelo administrador, o que mostra o fluxo sem fingir um gateway.
- **Alternativa:** um gateway de teste externo. Ficaria dependente de terceiros e de chaves de API para algo que precisa ser demonstrável offline.

### Idempotência pela chave do cliente, com o pedido guardado na tentativa
- **Motivo:** o cabeçalho `Idempotency-Key` é único por tentativa. Repetir a mesma chave com o mesmo pedido devolve a tentativa existente, sem cobrar de novo. Com outro pedido, responde 409.
- **Detalhe:** a coluna `requested_outcome` guarda o resultado pedido, porque o `status` muda depois (um `RETRY` vira `FALHA` quando há nova tentativa).

### Bloqueio de cobrança duplicada no banco
- **Motivo:** um índice único parcial impede duas cobranças `APROVADO` na mesma assinatura e no mesmo período, mesmo com chaves diferentes ou requisições simultâneas.
- **Teste:** `test_database_blocks_two_approved_charges_for_same_period`.

### Nova tentativa limitada a três por período
- **Motivo:** evita cobranças infinitas. Cada nova tentativa encerra a anterior como `FALHA`, sem apagar o histórico. Ao atingir o limite, a cobrança é encerrada como falha e a API responde 409.
- **Alternativa:** tentativas com intervalo de tempo (backoff). Exigiria um agendador, que só faz sentido com um processo em segundo plano.

### Uma assinatura aberta por assinante
- **Motivo:** um índice único parcial (`status != CANCELADA`) garante a regra. A checagem no serviço só melhora a mensagem de erro.
- **Após cancelar**, o assinante pode assinar de novo, porque a assinatura cancelada sai do índice.

### Transições de status em uma tabela
- **Motivo:** `ALLOWED_TRANSITIONS` deixa explícito o que é permitido. `CANCELADA` é final. Cada mudança é gravada em `subscription_status_changes`.

### Pausa não altera a data de cobrança
- **Motivo:** a regra de negócio não especifica o contrário. Ao retomar, a próxima cobrança segue a data original, e uma assinatura pausada não é cobrada.
- **Pendência:** se o negócio quiser estender o período pausado, isso entra como ajuste na Etapa 5.

### Webhook com HMAC-SHA256 sobre o corpo bruto
- **Motivo:** a assinatura é conferida antes de qualquer interpretação do JSON, com `hmac.compare_digest` para evitar ataques de tempo.
- **Deduplicação:** `event_id` é único. Um evento repetido responde `duplicado` e não é processado de novo.
- **Sem segredo configurado**, o endpoint responde 503, para não aceitar eventos sem verificação.

### Cupom e preços em centavos inteiros
- **Motivo:** evita erros de arredondamento com ponto flutuante. O desconto é arredondado para baixo, em centavos.
- **Valores fictícios** em `app/services/pricing.py`, documentados como tal.

### PDF com ReportLab e fontes padrão
- **Motivo:** o documento do projeto indica ReportLab. As fontes padrão (Helvetica) não exigem arquivos externos, o que mantém o PDF reproduzível.
- **Verificação:** o texto do PDF foi extraído e conferido, incluindo os cálculos do cupom.

### Pendências da Etapa 4
- **Interface de assinatura e cupom em tempo real:** fica para a Etapa 7.
- **Webhook é síncrono:** a rota é `async` para ler o corpo bruto, mas o acesso ao banco é síncrono. Para o volume de um projeto de portfólio isso basta; em produção, o processamento iria para uma fila.
- **Cobrança automática por agenda:** a cobrança é disparada pelo administrador. Um agendador real fica fora do escopo.

## Etapa 5: experiência do assinante

### Curadoria automática pelo melhor percentual
A caixa leva, para cada tipo do plano, o produto ativo com maior compatibilidade com o perfil de
paladar. Empates saem pelo nome, então o resultado é estável. A curadoria exige assinatura ativa e perfil
configurado, e só o ADMIN a dispara.

### Janela de troca de 48 horas enforçada no servidor
A janela começa na curadoria e a troca é recusada depois dela. O limite é inclusivo: trocar exatamente
48 horas depois ainda é permitido. O servidor calcula o instante com o próprio relógio; o cliente não
envia data. O campo `swap_open` na resposta é só informativo.

### Datas em UTC com SQLite
O SQLite devolve datetimes sem fuso. O serviço trata esses valores como UTC, que é como são gravados.
Em PostgreSQL, a coluna já volta com fuso. Isso é uma limitação do banco de desenvolvimento e está
registrada aqui para não ser esquecida.

### Troca só com compatibilidade mínima de 60%
Um substituto abaixo de 60% de compatibilidade com o perfil do assinante é recusado. O substituto
também precisa ser ativo, do mesmo tipo e ainda não estar na caixa. Só o dono troca; administrador
e outros assinantes recebem 404.

### Tracker de entrega com avanço só para frente
A caixa passa por CURADA, MONTADA, EM_TRANSITO e ENTREGUE, nessa ordem, sem pular etapas. Cada
mudança fica no histórico. Assinante não altera o status.

### Diário só para produtos recebidos
Um registro de degustação só pode ser criado para produto que o assinante já recebeu em caixa
entregue. Isso impede avaliar algo que nunca chegou. A nota vai de 1 a 5, com CHECK também no banco.

### Foto validada pelo conteúdo
O tipo da foto é detectado pela assinatura do arquivo (JPEG, PNG ou WEBP), não pelo nome nem pelo
cabeçalho enviado pelo cliente. O limite é 3 MB, e a leitura para no limite + 1 byte. As fotos ficam
em `uploads/`, fora do Git, e são apagadas junto com o registro. Só o dono lê a foto.

### Harmonização por regras explícitas
O Pairing Studio usa regras aditivas documentadas em `docs/regras-de-harmonizacao.md`, com limite de
0 a 100. Não é um modelo de IA. Isso permite explicar cada sugestão com frases de justificativa.

### Migração com valor padrão para coluna nova
`harmonization_suggestion` é NOT NULL, então a migração define `server_default=''`. Sem isso, o
upgrade falharia em bancos com produtos já cadastrados. Isso foi verificado com uma linha existente.

### Receitas de extração e playlist de demonstração
As receitas (V60 e prensa francesa) ficam no banco, com uma por café. A playlist tem apenas faixas
fictícias de demonstração, sem áudio e sem link, marcadas com `is_demonstration`. Nenhuma música
sem autorização é usada.

### Pendências da Etapa 5
- Brew Timer e player de playlist são interface e ficam para a Etapa 7.
- Não há endpoint público de histórico de trocas de caixa; o modelo já guarda os registros.
- Fotos são gravadas em disco local (`UPLOAD_DIR`). Armazenamento externo fica fora do escopo.
- Migração e seed verificados em SQLite. A verificação em PostgreSQL não foi feita nesta etapa.

## Etapa 6: Sommelier, RAG e painel administrativo

### RAG por busca textual, sem modelo de linguagem
A recuperação compara termos normalizados (sem acento, minúsculas) das fichas com a pergunta. Tipo
(vinho ou café) filtra e reforça. Termos sensoriais como "doce" ou "leve" pontuam só quando o valor
cadastrado é claramente alto (70 ou mais) ou baixo (30 ou menos). A busca vetorial fica como evolução.

### Modo demonstrativo identificado
Nenhuma chamada a LLM existe nesta versão. A resposta é montada a partir dos campos cadastrados e
sempre declara o modo demonstrativo. A integração real com um modelo de linguagem é pendência.

### Critérios sem dado são declarados
O catálogo não registra amargor. Se a pergunta cita amargor, a resposta diz que a ficha não registra o
critério, em vez de inventar uma característica.

### Churn como regra transparente
A regra soma pontos por sinais explícitos, documentada em `docs/regras-de-churn.md`. Não é apresentada
como machine learning.

### Métricas com fórmula escrita
Taxa de troca, médias por lote e contagens têm fórmulas explícitas, documentadas no mesmo arquivo.

### Painel como API nesta etapa
O painel administrativo é exposto como endpoints `ADMIN` (`/api/admin/metrics`, `/churn-risk`,
`/subscriptions`, `/metrics/product-ratings`). A interface visual fica para a Etapa 7.

### Datas com SQLite
A regra de churn compara datas gravadas em UTC. No SQLite, a comparação usa datas sem fuso. Em
PostgreSQL, a comparação com `timestamptz` precisa ser revista antes de publicar.

### Pendências da Etapa 6
- Integração real com LLM: não implementada. O modo demonstrativo é o único existente.
- Busca vetorial: não implementada, só busca textual.
- Painel visual e gerenciamento de lotes em tela: Etapa 7. Lotes ainda são o campo `lot_or_vintage`.
- Pesos do churn não calibrados com dados reais.

## Etapa 7: frontend e refinamento

### Dependências adicionadas
React Router (rotas), Recharts (radar do perfil), Lucide (ícones), Vitest com jsdom e Testing Library (testes). Não há outros frameworks de interface.

### Estado global só para a sessão e o cronômetro
Sessão e cronômetro ficam em provedores no topo da aplicação. O resto usa estado local e o hook `useAsync`, que cancela requisições obsoletas ao trocar filtros.

### Cronômetro que sobrevive à navegação
O estado do Brew Timer fica no provedor acima das rotas. O tempo é calculado com `Date.now()`, então não depende de a tela estar montada. Um teste automatizado troca de tela com o cronômetro rodando e confere que a contagem continua. Um banner no topo mostra a extração em andamento.

### Regras de negócio continuam no servidor
A janela de 48 horas, a compatibilidade mínima de troca, a ordem do tracker e a permissão de avaliar produtos são decididas pela API. A interface só mostra o que a API informa e exibe as mensagens de erro.

### Modo demonstrativo declarado na tela
O Sommelier mostra "Modo demonstrativo · sem modelo de linguagem". A playlist mostra "sem áudio". Não há nada que pareça uma integração real que não existe.

### Padrões de interface
Estados de carregamento, erro, ausência de dados e sucesso aparecem com o mesmo componente. Erros de API usam `role="alert"` e avisos de estado usam `role="status"`. Formulários validam antes de enviar e associam mensagens aos campos.

### Pendências da Etapa 7
- Upload de foto no diário ainda não tem tela; o endpoint existe desde a Etapa 5.
- Painel admin mostra indicadores, mas o gerenciamento visual de produtos, produtores e regiões ainda não foi feito.
- Dois avisos do oxlint sobre `setState` dentro de efeito permanecem de propósito: um sincroniza o cronômetro com o tempo, o outro sincroniza o hook de carregamento com a requisição.
- Não foi feita verificação em navegadores diferentes do Chrome headless, nem testes de acessibilidade automatizados.
- Responsividade foi verificada só em largura de desktop com capturas; celulares ainda precisam de conferência manual.

## Etapa 8: qualidade, segurança e publicação

### Revisão de segurança feita nesta etapa
- Varredura do código por `print`, `console.log`, `except:` genérico, segredos literais e arquivos sensíveis rastreados. Nada foi encontrado. O único `except` silencioso (ao apagar foto já removida) ganhou comentário explicando o motivo.
- A configuração não tem segredos padrão. `JWT_SECRET_KEY` é obrigatória e a aplicação não sobe sem ela.
- A imagem Docker passou a rodar com usuário sem privilégios e a gravar só em `/app/data` e `/app/uploads`, que são volumes.
- O `.dockerignore` agora exclui também `data/` e `uploads/`, para que bancos e fotos nunca entrem na imagem.

### Docker: revisado, mas não verificado com build
O registro de imagens do Docker estava bloqueado pelo proxy do ambiente, então o `docker build` não foi executado. Em vez disso, simulei o layout da imagem numa pasta temporária: usuário não-root, `alembic upgrade head`, seed do administrador, servidor e o próprio comando do healthcheck. Tudo passou. Isso não substitui o build real, e a seção Docker do README deixa essa pendência explícita.

### Migrações e seed na imagem
Migrações, seeds e `alembic.ini` entraram na imagem, para que `docker compose run` consiga criar o banco e o administrador. Sem isso, o contêiner só serviria para uma base já pronta.

### Cobertura de testes conferida contra a lista obrigatória
Compatibilidade, cadastro e autenticação, RBAC, regras de assinatura, janela de 48 horas, idempotência de cobrança, transições de status e risco de churn têm testes próprios. Nenhum teste novo foi necessário para fechar a lista.

### Limitações conhecidas e não corrigidas
- Limitador de login em memória: 5 falhas por e-mail em 15 minutos, depois HTTP 429. Não é compartilhado entre processos. Sem renovação de token.
- Token no `localStorage` do navegador. Em produção, o esperado é cookie HttpOnly.
- Banco SQLite. A migração e o seed não foram verificados em PostgreSQL.
- Aviso de depreciação do Starlette ainda pendente de decisão.
- O pyflakes acusa `app.models` não usado em `migrations/env.py`. O import é intencional: registra os modelos no metadata do Alembic.

### Demonstração
Capturas reais foram feitas em Chrome headless com o backend e o catálogo de demonstração: início, catálogo, harmonização, cronômetro e playlist. A captura do Swagger ficou em branco, porque o CDN dele estava bloqueado, e foi removida. O `demo.gif` ainda não foi gravado.

### Pendências finais desta etapa

**Limitador de login.** Escolhi um contador em memória por e-mail normalizado: 5 falhas em uma janela de 15 minutos. Alternativas: limitar por IP (falha atrás de proxy, onde todos os usuários parecem ter o mesmo IP) ou usar Redis (adiciona um serviço só para isso). Em memória basta para uma instância SQLite e os testes cobrem o bloqueio e a expiração da janela.

**Upload de foto no diário.** A foto é enviada por `multipart/form-data` com o token no cabeçalho. A página busca a imagem como blob e cria uma URL local, que é revogada ao sair da tela. Alternativa: `<img src>` direto na API, que não envia o cabeçalho `Authorization` e exigiria cookie ou URL assinada.

**Catálogo no painel.** O formulário de produto reaproveita as mesmas faixas de 0 a 100 do cadastro da API. Edição de produto existente (PATCH) não tem tela nesta etapa.

**Capturas.** As telas logadas foram geradas com Chrome headless e puppeteer-core, com dados de demonstração. A foto do diário é uma imagem gerada, não uma foto real.
