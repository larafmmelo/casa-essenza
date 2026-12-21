# Regras de compatibilidade (Palate Matrix)

O percentual de match mostra o quanto um produto combina com o perfil sensorial de um assinante. O cálculo é feito no backend, em `app/services/palate_service.py`, e é coberto por testes unitários.

## Dimensões

Cada perfil e cada produto têm cinco valores inteiros de 0 a 100:

| Dimensão | Significado em vinhos | Significado em cafés |
|---|---|---|
| `acidity` | acidez | acidez |
| `body` | corpo | corpo |
| `sweetness` | doçura | doçura |
| `intensity` | tanino | nível de torra |
| `complexity` | complexidade aromática | complexidade aromática |

## Fórmula

Para cada dimensão `d`, com preferência `p` do assinante e atributo `a` do produto:

```
similaridade(d) = 1 - |p - a| / 100
```

O percentual é a média das cinco similaridades, arredondada para o inteiro mais próximo:

```
match = round(100 × média(similaridade(d)))
```

Todas as dimensões têm o mesmo peso. Pesos diferentes seriam mais precisos, mas também mais difíceis de explicar e de defender em entrevista.

## Exemplos

- Perfil com todas as dimensões em 50 e produto com todas em 50: match de **100%**.
- Perfil com todas em 0 e produto com todas em 100: match de **0%**.
- Perfil `acidity=80, body=60, sweetness=20, intensity=40, complexity=70` e produto `acidity=60, body=60, sweetness=40, intensity=40, complexity=50`:
  similaridades 0,8 · 1,0 · 0,8 · 1,0 · 0,8 → média 0,88 → **88%**.

## Ordenação

Produtos inativos ficam fora do cálculo. A lista sai do maior para o menor percentual. Em caso de empate, a ordem é alfabética pelo nome, para que o resultado seja sempre o mesmo.

## Limitações

- O modelo é uma média linear e não captura interações entre dimensões (por exemplo, acidez alta com doçura alta). É uma escolha de simplicidade, registrada aqui para que a limitação seja conhecida.
- Os valores dos produtos são fictícios e servem para demonstração. Não representam análises sensoriais reais.
