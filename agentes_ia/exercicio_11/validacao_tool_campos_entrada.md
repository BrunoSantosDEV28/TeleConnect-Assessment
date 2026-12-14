# Exercício 11 — Ferramentas Personalizadas com Campos de Entrada

## 1. Objetivo

O objetivo deste exercício foi implementar uma ferramenta personalizada (*Custom Tool*) utilizando o OpenAI Agents SDK, permitindo que o agente receba informações estruturadas de um cliente, processe esses dados e realize uma análise simulada de risco de cancelamento (*Churn*).

A implementação utiliza Pydantic para validar os campos de entrada e garantir que os dados recebidos respeitem os tipos e limites definidos.

## 2. Tecnologias utilizadas

- Python 3.13
- OpenAI Agents SDK
- Groq API
- Modelo `openai/gpt-oss-20b`
- Pydantic
- AsyncOpenAI
- JSON

## 3. Estrutura dos dados de entrada

Foi criada a classe `DadosClienteChurn`, utilizando o Pydantic `BaseModel`, para definir e validar os dados necessários para a análise.

Os campos implementados foram:

| Campo | Tipo | Validação |
|---|---|---|
| `tempo_cliente_meses` | Inteiro | Entre 0 e 120 |
| `valor_mensal` | Decimal/float | Entre 0 e 10.000 |
| `tipo_contrato` | Literal | Mensal, anual ou bienal |
| `chamados_suporte` | Inteiro | Entre 0 e 100 |
| `faturas_atrasadas` | Booleano | Verdadeiro ou falso |

Essa estrutura permite que a ferramenta receba informações organizadas e impede a utilização de valores fora dos limites estabelecidos.

## 4. Implementação da ferramenta personalizada

Foi desenvolvida a função `calcular_risco_churn`, registrada com o decorador `@function_tool`, disponibilizando sua funcionalidade para o agente.

A ferramenta calcula uma pontuação heurística com base nas características do cliente.

### 4.1 Regras de pontuação

| Critério | Condição | Pontuação |
|---|---|---:|
| Tempo de relacionamento | Até 6 meses | +25 |
| Tempo de relacionamento | Até 12 meses | +15 |
| Contrato | Mensal | +20 |
| Contrato | Anual | +10 |
| Contrato | Bienal | +5 |
| Valor mensal | Igual ou superior a R$ 150 | +15 |
| Valor mensal | Igual ou superior a R$ 100 | +8 |
| Chamados de suporte | 5 ou mais | +20 |
| Chamados de suporte | 3 ou 4 | +12 |
| Chamados de suporte | 1 ou 2 | +5 |
| Faturas atrasadas | Sim | +20 |

A pontuação é limitada ao valor máximo de 100 pontos.

### 4.2 Classificação do risco

A classificação é realizada conforme a pontuação calculada:

| Pontuação | Classificação |
|---|---|
| Abaixo de 30 | Baixo |
| De 30 até 59 | Médio |
| 60 ou mais | Alto |

A ferramenta retorna os seguintes dados em formato JSON:

- Pontuação calculada.
- Classificação do risco.
- Fatores identificados.
- Identificação de que a análise utiliza uma simulação heurística, e não um modelo treinado.

## 5. Integração com o agente

A ferramenta foi disponibilizada ao agente por meio do parâmetro `tools`:

`tools=[calcular_risco_churn]`

Dessa forma, o agente pode identificar quando uma solicitação exige a análise de risco e acionar a função personalizada.

Também foi utilizado um modelo Pydantic para estruturar e validar a resposta final do agente, com os seguintes campos:

- `resposta`
- `tema`
- `multa_aplicavel`
- `justificativa`
- `politica_cobre_pergunta`

Para este exercício, o tema `analise_churn` foi incluído entre as categorias permitidas.

## 6. Teste de execução

Foi realizado um teste com o seguinte cenário:

**Dados do cliente analisado:**

| Informação | Valor |
|---|---|
| Tempo de relacionamento | 4 meses |
| Valor mensal | R$ 179,90 |
| Tipo de contrato | Mensal |
| Chamados de suporte | 5 |
| Possui faturas atrasadas | Sim |

A solicitação enviada ao agente foi:

> Analise o risco de churn deste cliente. Utilize a ferramenta de análise de risco e explique os fatores identificados.

## 7. Resultado obtido

Durante a execução, o terminal apresentou a confirmação:

`[FERRAMENTA EXECUTADA] calcular_risco_churn`

Esse registro demonstra que a função personalizada foi efetivamente acionada durante o processamento da solicitação.

A resposta final retornada pelo agente foi:

```json
{
    "resposta": "O cliente apresenta risco alto de churn.",
    "tema": "analise_churn",
    "multa_aplicavel": null,
    "justificativa": "A pontuação foi calculada pela ferramenta e indica risco alto devido ao pouco tempo de relacionamento (4 meses), a existência de faturas atrasadas, a alta quantidade de chamados de suporte (5), a mensalidade relativamente alta (R$179,90) e o fato de possuir um contrato mensal.",
    "politica_cobre_pergunta": false
}
```

## 8. Validação da pontuação

Com base nas regras implementadas, o cliente recebeu a seguinte pontuação:

| Fator | Pontos |
|---|---:|
| Relacionamento de 4 meses | 25 |
| Contrato mensal | 20 |
| Mensalidade de R$ 179,90 | 15 |
| 5 chamados de suporte | 20 |
| Faturas atrasadas | 20 |
| **Total** | **100** |

**Classificação final: Risco alto.**

O resultado está de acordo com os critérios definidos na função personalizada.

## 9. Conclusão

O Exercício 11 foi concluído com sucesso.

A implementação demonstrou a utilização de ferramentas personalizadas no OpenAI Agents SDK, permitindo que o agente receba informações estruturadas, acione uma função específica e utilize os resultados para elaborar uma resposta ao usuário.

O Pydantic foi utilizado para validar os campos de entrada e a estrutura da resposta final. A execução também confirmou o acionamento da ferramenta personalizada por meio do registro apresentado no terminal.

É importante destacar que a análise de risco desenvolvida utiliza regras heurísticas definidas no código. Portanto, trata-se de uma simulação didática de classificação de risco de churn, não de uma previsão baseada em um modelo de Machine Learning treinado.