# Exercício 08 — Arquitetura de Agentes de IA

## 1. Objetivo

Descrever o funcionamento de um agente de Inteligência Artificial aplicado ao cenário de análise de churn da TeleConnect, apresentando o ciclo perceber–raciocinar–agir e diferenciando essa arquitetura de um chatbot tradicional e de um script determinístico.

## 2. Ciclo perceber–raciocinar–agir

### 2.1. Perceber

O agente recebe uma solicitação em linguagem natural do analista de retenção, identifica a intenção da pergunta e verifica quais informações sobre o cliente estão disponíveis.

Exemplo: identificar por que determinado cliente apresenta risco de cancelamento.

### 2.2. Raciocinar

Após interpretar a solicitação, o agente avalia quais informações precisa consultar, seleciona as ferramentas adequadas e interpreta os resultados fornecidos pelo modelo de Machine Learning responsável pela previsão de churn.

O agente também deve reconhecer quando os dados são insuficientes, evitando produzir conclusões sem fundamentação.

### 2.3. Agir

Com base nas informações obtidas, o agente apresenta uma resposta estruturada contendo a classificação de risco, os indicadores considerados e uma recomendação para o time de retenção.

Entre as possíveis recomendações estão o contato preventivo, o acompanhamento do cliente e a investigação de possíveis problemas no serviço.

## 3. Comparação arquitetural

| Característica | Agente de IA | Chatbot tradicional | Script determinístico |
|---|---|---|---|
| Entrada | Linguagem natural | Perguntas e respostas | Dados predefinidos |
| Decisão | Adaptativa | Fluxos geralmente limitados | Regras programadas |
| Ferramentas | Pode selecionar e utilizar ferramentas | Geralmente limitadas | Executa funções determinadas |
| Flexibilidade | Alta | Média ou baixa | Baixa |
| Objetivo | Resolver tarefas com contexto | Responder perguntas | Executar processos específicos |

## 4. Justificativa técnica

O componente proposto para a TeleConnect será um agente de IA capaz de interpretar solicitações do time de retenção, identificar informações relevantes, consultar ferramentas e produzir recomendações fundamentadas.

Diferentemente de um chatbot tradicional, o agente pode decidir quais ferramentas utilizar e adaptar seu fluxo de execução conforme a solicitação. Já um script determinístico executa uma sequência fixa de instruções e regras, sem interpretar autonomamente objetivos apresentados em linguagem natural.

Portanto, a principal diferença do agente está na capacidade de interpretar objetivos, selecionar ferramentas, avaliar resultados e decidir os próximos passos.

Essa autonomia deve ser acompanhada de controles, validação das informações e supervisão humana para ações que possam afetar os clientes.

## 5. Conclusão

A arquitetura de agentes de IA oferece maior flexibilidade para o cenário da TeleConnect, pois permite combinar interpretação de linguagem natural, ferramentas externas e modelos de Machine Learning em um único fluxo de trabalho.

Essa abordagem possibilita que o time de retenção obtenha análises contextualizadas e recomendações fundamentadas, indo além de uma simples previsão numérica de cancelamento.

**Evidência:** exercício conceitual, sem execução de código. A demonstração prática da arquitetura será desenvolvida nos exercícios seguintes.