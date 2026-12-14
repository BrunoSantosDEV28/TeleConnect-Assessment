# Exercício 10 — Saída Estruturada e Execução Assíncrona

## 1. Objetivo

Desenvolver um agente de Inteligência Artificial capaz de gerar respostas estruturadas utilizando Pydantic e executar múltiplas consultas simultaneamente por meio de programação assíncrona com `asyncio`.

O objetivo é garantir que as respostas do agente sigam um formato padronizado, com campos definidos e informações consistentes com a política de cancelamento da TeleConnect.

## 2. Tecnologias utilizadas

- Python 3.13
- OpenAI Agents SDK
- Groq API
- Pydantic
- asyncio
- JSON
- python-dotenv

## 3. Implementação

Foi desenvolvido o script `saida_estruturada_assincrona.py`, responsável por executar três consultas independentes ao agente.

Para padronizar as respostas, foi utilizada uma classe Pydantic chamada `RespostaTeleConnect`, contendo os seguintes campos:

- `resposta`: resposta apresentada ao cliente.
- `tema`: classificação do assunto da solicitação.
- `multa_aplicavel`: indica se existe multa, não existe ou se não é possível determinar.
- `justificativa`: explicação baseada na política da empresa.
- `politica_cobre_pergunta`: indica se a política contempla a solicitação.

A execução das consultas foi realizada utilizando `asyncio.gather()`, permitindo processar múltiplas solicitações de forma assíncrona.

## 4. Cenários testados

**Cliente 1 — Contrato anual**

Solicitação: cliente deseja cancelar um contrato anual antes do término.

Resultado: o agente identificou que existe previsão de multa de 20% sobre as mensalidades restantes, mas reconheceu que precisava saber se o cliente estava dentro do prazo de arrependimento de sete dias. Por isso, retornou `null` no campo `multa_aplicavel`.

**Cliente 2 — Direito de arrependimento**

Solicitação: cliente informa que contratou o serviço há apenas cinco dias e deseja cancelar.

Resultado: o agente identificou corretamente o direito de arrependimento e informou que não há cobrança de multa.

**Cliente 3 — Contrato mensal**

Solicitação: cliente deseja cancelar um contrato mensal.

Resultado: o agente informou corretamente que contratos mensais podem ser cancelados a qualquer momento, sem cobrança de multa.

## 5. Resultados da execução

| Indicador | Resultado |
|---|---:|
| Solicitações realizadas | 3 |
| Respostas válidas | 3 |
| Respostas com erro | 0 |
| Tempo total | 1,47 segundo |

## 6. Validação técnica

A execução foi concluída sem erros.

Foi possível verificar que:

- As respostas foram geradas no formato estruturado definido pelo Pydantic.
- Os campos obrigatórios foram preenchidos corretamente.
- O agente classificou os assuntos das solicitações.
- As justificativas respeitaram as regras da política de cancelamento.
- O agente reconheceu quando não havia informações suficientes para determinar a aplicação de uma multa.
- As três consultas foram processadas utilizando execução assíncrona.

## 7. Conclusão

O Exercício 10 demonstrou a aplicação de respostas estruturadas com Pydantic e execução assíncrona com `asyncio.gather()` em agentes de Inteligência Artificial.

A implementação permitiu padronizar as respostas, facilitar a validação dos dados e processar múltiplas solicitações de clientes sem a necessidade de executar cada consulta individualmente.

Os testes foram concluídos com três respostas válidas, nenhum erro e tempo total de execução de 1,47 segundo.