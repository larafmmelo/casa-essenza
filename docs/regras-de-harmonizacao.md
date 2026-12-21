# Regras de harmonização (Pairing Studio)

O Pairing Studio sugere um vinho e um café para uma combinação de ocasião, prato, momento do dia e
preferência de sabor. As regras são fixas, pequenas e explícitas, para que qualquer resposta possa
ser explicada passo a passo. Não há modelo de IA aqui.

## Como a sugestão é calculada

1. **Perfil alvo de partida.** A preferência de sabor escolhe um perfil base com as cinco dimensões
   da Palate Matrix (acidez, corpo, doçura, intensidade, complexidade), cada uma de 0 a 100.
2. **Ajustes aditivos.** Ocasião, prato e momento do dia somam deltas a essas dimensões. Cada regra
   aplicada gera uma frase de justificativa.
3. **Limite 0 a 100.** Depois de cada soma, o valor é limitado ao intervalo 0 a 100.
4. **Comparação com o catálogo.** Só produtos ativos entram. Para cada tipo (vinho e café), vence o de
   maior compatibilidade com o perfil alvo, usando o mesmo cálculo da Palate Matrix
   (`docs/regras-de-compatibilidade.md`). Empates são resolvidos pelo `id` menor.

## Perfis base por preferência de sabor

| Preferência | Acidez | Corpo | Doçura | Intensidade | Complexidade |
|---|---|---|---|---|---|
| LEVE | 75 | 30 | 30 | 25 | 50 |
| EQUILIBRADO | 60 | 55 | 35 | 50 | 60 |
| INTENSO | 45 | 85 | 30 | 80 | 70 |

## Ajustes por ocasião

| Ocasião | Ajuste | Justificativa |
|---|---|---|
| JANTAR_SEXTA | corpo +10, complexidade +10 | Jantar de sexta-feira pede mais corpo e complexidade. |
| DOMINGO_CHUVOSO | doçura +10, acidez −5 | Domingo chuvoso combina com doçura e acidez mais suave. |
| TRABALHO_FOCADO | complexidade −15, intensidade +5 | Trabalho focado pede sabor direto, sem muita complexidade. |
| CAFE_MANHA_ESPECIAL | acidez +10, doçura +5 | Café da manhã especial pede frescor e um toque doce. |

## Ajustes por prato

| Prato | Ajuste | Justificativa |
|---|---|---|
| MASSA | acidez +10, corpo +5 | Massas pedem acidez para equilibrar molhos. |
| RISOTO_LIMAO | acidez +20, corpo −10 | Risoto de limão siciliano pede acidez alta e corpo leve. |
| CARNE_VERMELHA | corpo +20, intensidade +15 | Carne vermelha pede corpo e estrutura. |
| PEIXE | acidez +15, corpo −15 | Peixe pede acidez e corpo leve. |
| SOBREMESA | doçura +20 | Sobremesas pedem doçura. |

## Ajustes por momento do dia

| Momento | Ajuste | Justificativa |
|---|---|---|
| MANHA | acidez +5, intensidade −5 | Pela manhã, sabores mais leves e frescos. |
| TARDE | nenhum | (sem frase extra) |
| NOITE | complexidade +10, intensidade +5 | À noite, sabores mais complexos. |

## Exemplo calculado à mão

Preferência LEVE, ocasião TRABALHO_FOCADO, prato PEIXE, momento TARDE:

- Base LEVE: acidez 75, corpo 30, doçura 30, intensidade 25, complexidade 50.
- TRABALHO_FOCADO: complexidade 50 − 15 = 35; intensidade 25 + 5 = 30.
- PEIXE: acidez 75 + 15 = 90; corpo 30 − 15 = 15.
- TARDE: sem ajuste.

Alvo final: acidez 90, corpo 15, doçura 30, intensidade 30, complexidade 35. Um vinho com exatamente
esses valores tem 100% de compatibilidade. Esse caso está coberto por teste automatizado
(`test_pairing_picks_the_product_closest_to_the_target`).

## Limites da regra

- As regras são uma aproximação de harmonização, não uma regra de sommelier. O Sommelier com IA
  (Etapa 6) vai responder perguntas abertas com base no catálogo, sem substituir estas regras.
- Os produtos são fictícios. As sugestões de harmonização do catálogo também são de demonstração.
