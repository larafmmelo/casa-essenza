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
- SQLAlchemy, Alembic, JWT, React Router, Lucide e Recharts entram nas etapas em que forem usados, para não adicionar dependências sem uso.

### Docker com um único serviço
- **Motivo:** a API é o único processo que precisa de contêiner agora. O frontend ainda roda com o servidor de desenvolvimento do Vite.
- **Pendência:** o frontend em produção (imagem com servidor estático e proxy reverso) fica para a Etapa 8.

### Workflow de CI com dois jobs independentes
- **Motivo:** backend (Pytest) e frontend (lint e build) falham de forma independente e ficam fáceis de ler no GitHub Actions.
- **Pendência:** a CI só é considerada válida depois de uma execução verde no GitHub Actions.
