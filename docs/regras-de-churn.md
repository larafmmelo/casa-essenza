# Risco de cancelamento (churn): regra transparente

**Esta não é um modelo de machine learning.** É uma soma de pontos com sinais conhecidos. Cada ponto
tem uma causa escrita, que o administrador vê junto com o resultado. Não há treino nem previsão estatística.

## Sinais e pontos

| Sinal | Condição | Pontos |
|---|---|---|
| Pausa prolongada | assinatura PAUSADA há 30 dias ou mais (usa a última mudança para PAUSADA) | 2 |
| Avaliações negativas | 2 ou mais avaliações com nota 1 ou 2 nos últimos 90 dias | 2 |
| Avaliação negativa isolada | exatamente 1 avaliação com nota 1 ou 2 nos últimos 90 dias | 1 |

Só assinaturas ATIVA ou PAUSADA entram. Assinaturas com zero pontos não aparecem.

## Níveis

| Pontos | Nível |
|---|---|
| 0 a 1 | BAIXO |
| 2 a 3 | MEDIO |
| 4 ou mais | ALTO |

## Limites

- Os pesos (2, 2, 1) e os limites (30 dias, 90 dias, nota ≤ 2) foram escolhidos por julgamento, não
  calibrados com dados reais de cancelamento. Devem ser revistos quando houver histórico suficiente.
- O sinal de pausa usa o momento da última pausa. Se a assinatura foi pausada, retomada e pausada de
  novo, conta a pausa mais recente.
- A regra não considera cobranças recusadas, trocas recusadas ou frequência de acesso, porque esses dados
  não são coletados nesta versão.

## Métricas do painel

- **Assinantes ativos e pausados:** contagem direta pelo status atual.
- **Taxa de troca:** trocas registradas divididas pelos itens montados em todas as caixas, em percentual.
  Sem itens montados, a taxa é zero.
- **Média de avaliações por produto (lote):** média das notas de degustação de cada produto. Produtos com
  menos avaliações que o mínimo pedido (`min_entries`) não entram na lista.
