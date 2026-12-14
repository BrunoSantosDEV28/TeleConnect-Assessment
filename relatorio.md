# RelatÃ³rio TÃ©cnico --- TeleConnect

## ExercÃ­cios 8 a 14 \| Arquitetura, agentes de IA, API e memÃ³ria

**Projeto:** TeleConnect-Assessment\
**Data de consolidaÃ§Ã£o:** 13 de dezembro de 2026

## Resumo executivo

O projeto integra um pipeline de Machine Learning para classificaÃ§Ã£o de
churn com uma API HTTP e um agente de IA capaz de consultar o modelo por
ferramenta, produzir respostas estruturadas e utilizar memÃ³ria
persistente. A soluÃ§Ã£o separa modelo, serviÃ§o HTTP e agente.

Nos testes apresentados, a API respondeu ao health check com HTTP 200 e
modelo carregado. A ferramenta `consultar_modelo_churn` retornou classe
prevista 1 e probabilidade 0,8828 (88,28%) para o perfil de teste. A
memÃ³ria SQLite recuperou o resultado anterior e o agente o utilizou para
recomendar aÃ§Ãµes de retenÃ§Ã£o. Em uma solicitaÃ§Ã£o separada de nova
previsÃ£o sem os 19 atributos, o sistema retornou `pendente`, sem
reutilizar a previsÃ£o antiga.

> **LimitaÃ§Ãµes de evidÃªncia:** o teste controlado com a API indisponÃ­vel
> nÃ£o foi demonstrado; capturas originais devem ser anexadas; mÃ©tricas
> completas dos exercÃ­cios 3--7 devem ser consultadas no notebook
> executado, sem estimativas.

## 1. Objetivo e escopo

Construir uma soluÃ§Ã£o para apoiar o time de retenÃ§Ã£o: receber uma
solicitaÃ§Ã£o em linguagem natural, identificar a intenÃ§Ã£o, consultar o
modelo quando houver os atributos obrigatÃ³rios, interpretar o resultado
e responder em formato estruturado. Este relatÃ³rio cobre os exercÃ­cios
8--14; os exercÃ­cios 1--7 estÃ£o consolidados em `modelagem_churn.ipynb`.

## 2. Arquitetura da soluÃ§Ã£o

A arquitetura separa responsabilidades em trÃªs camadas:

1.  **Modelo:** `pipeline_class_churn.py` treina e salva o pipeline
    scikit-learn em `pipeline.joblib`.
2.  **API de serviÃ§o:** `api_http.py` carrega o pipeline e expÃµe
    `/health` e `/predict`.
3.  **Agente:** `agente_api.py` contÃ©m a ferramenta HTTP;
    `sistema_agente_churn.py` orquestra conversa, memÃ³ria e resposta.

A separaÃ§Ã£o evita que o agente carregue ou execute diretamente o modelo.
A comunicaÃ§Ã£o ocorre por HTTP usando `requests`.

### Fluxo de execuÃ§Ã£o

1.  O operador informa o identificador do cliente.
2.  O sistema normaliza o identificador e recupera as interaÃ§Ãµes
    recentes.
3.  O operador envia uma solicitaÃ§Ã£o em linguagem natural.
4.  O sistema identifica consulta histÃ³rica/estratÃ©gia de retenÃ§Ã£o ou
    nova previsÃ£o.
5.  O contexto histÃ³rico relevante Ã© enviado ao agente quando aplicÃ¡vel.
6.  Para nova previsÃ£o, sÃ£o exigidos os 19 atributos e a ferramenta
    consulta a API.
7.  A resposta Ã© validada com Pydantic.
8.  A interaÃ§Ã£o Ã© registrada na memÃ³ria de longo prazo.

## 3. ExercÃ­cio 8 --- Arquitetura de agentes

O ciclo perceber--raciocinar--agir foi aplicado ao processo de
retenÃ§Ã£o: - **Perceber:** receber a solicitaÃ§Ã£o, identificador e
contexto. - **Raciocinar:** decidir se precisa de polÃ­tica, histÃ³rico,
recomendaÃ§Ã£o ou nova previsÃ£o. - **Agir:** recuperar memÃ³ria, selecionar
ferramenta, consultar API e produzir resposta.

Um chatbot tradicional tende a responder a partir do contexto textual.
Um script determinÃ­stico executa sequÃªncia fixa. O agente combina
interpretaÃ§Ã£o de linguagem, seleÃ§Ã£o de ferramentas e composiÃ§Ã£o de
resposta, sob regras para nÃ£o inventar previsÃµes.

## 4. ExercÃ­cio 9 --- Primeiro agente funcional

**Arquivo:** `scripts/config_agente.py`.

Credenciais sÃ£o carregadas por variÃ¡vel de ambiente (`GROQ_API_KEY`),
sem chave no cÃ³digo-fonte. O cliente assÃ­ncrono compatÃ­vel com a
interface OpenAI foi configurado para Groq e modelo
`openai/gpt-oss-20b`. O agente responde sobre a polÃ­tica de
cancelamento: canais, tipos de contrato, multa, arrependimento em atÃ©
sete dias, ciclo de faturamento, retenÃ§Ã£o e dÃ©bitos pendentes.

## 5. ExercÃ­cio 10 --- SaÃ­da estruturada e execuÃ§Ã£o assÃ­ncrona

**Arquivo:** `scripts/saida_estruturada_assincrona.py`.

Pydantic define e valida o formato de resposta. A execuÃ§Ã£o assÃ­ncrona
permite aguardar respostas sem bloquear o fluxo e prepara o agente para
solicitaÃ§Ãµes concorrentes.

## 6. ExercÃ­cio 11 --- Ferramenta customizada com entradas tipadas

**Arquivo:** `scripts/tool_campos_entrada.py`.

Foi criada ferramenta com `@function_tool` e entradas tipadas por
Pydantic. A primeira versÃ£o utiliza simulaÃ§Ã£o heurÃ­stica para demonstrar
chamada de ferramenta. Sua pontuaÃ§Ã£o nÃ£o Ã© probabilidade estatÃ­stica nem
previsÃ£o do modelo treinado.

## 7. ExercÃ­cio 12 --- API HTTP e chamada remota do modelo

**Arquivos:** `scripts/api_http.py` e `scripts/agente_api.py`.

FastAPI carrega `pipeline.joblib`. `GET /health` verifica serviÃ§o/modelo
e `POST /predict` recebe dados JSON e retorna classe e probabilidade. A
ferramenta `consultar_modelo_churn` usa `requests` para chamar a API por
rede, mantendo separaÃ§Ã£o entre agente e modelo.

Resultado observado no terminal:

``` text
[FERRAMENTA EXECUTADA] consultar_modelo_churn
```

Resposta observada:

``` json
{
  "previsao": 1,
  "probabilidade_churn": 0.8828
}
```

A probabilidade foi **88,28%** naquela execuÃ§Ã£o especÃ­fica. Ã‰ uma
previsÃ£o estatÃ­stica; atributos do perfil sÃ£o observaÃ§Ãµes e nÃ£o causas
comprovadas.

### Perfil de teste

  Atributo                         Valor
  -------------------------------- ------------------
  gender                           Female
  SeniorCitizen                    0
  Partner / Dependents             Yes / No
  tenure                           12
  PhoneService / MultipleLines     Yes / No
  InternetService                  Fiber optic
  OnlineSecurity / OnlineBackup    No / No
  DeviceProtection / TechSupport   No / No
  StreamingTV / StreamingMovies    Yes / Yes
  Contract                         Month-to-month
  PaperlessBilling                 Yes
  PaymentMethod                    Electronic check
  MonthlyCharges                   95.50
  TotalCharges                     1146.00

## 8. ExercÃ­cio 13 --- MemÃ³ria de curto e longo prazo

**Arquivo:** `scripts/memoria.py`\
**Banco:** `data/teleconnect_memoria.db`

A memÃ³ria curta usa `SQLiteSession`; a memÃ³ria longa associa mensagem,
resposta, tema e data/hora ao `cliente_id`. O critÃ©rio recupera as cinco
interaÃ§Ãµes mais recentes do mesmo cliente (`LIMITE_MEMORIA=5`). Os
identificadores sÃ£o normalizados para reduzir divergÃªncias de prefixo,
espaÃ§os e caixa.

Foi demonstrada a recuperaÃ§Ã£o de uma explicaÃ§Ã£o anterior sobre multa de
20% para contratos anuais/bienais e a exceÃ§Ã£o de arrependimento em atÃ©
sete dias. O banco deve ser preservado entre execuÃ§Ãµes.

## 9. ExercÃ­cio 14 --- Sistema ponta a ponta

**Arquivo:** `scripts/sistema_agente_churn.py`.

O orquestrador importa os mÃ³dulos anteriores, recebe e normaliza o
cliente, recupera a memÃ³ria, classifica a intenÃ§Ã£o, seleciona contexto,
executa `Runner.run`, valida a saÃ­da Pydantic e salva a interaÃ§Ã£o.

### Estados estruturados

  ------------------------------------------------------------------------
  Estado                  Significado             PrevisÃ£o/probabilidade
  ----------------------- ----------------------- ------------------------
  `sucesso`               AnÃ¡lise concluÃ­da ou    Valores correspondentes
                          histÃ³rica vÃ¡lida        ao resultado

  `pendente`              Faltam atributos para   `null` / `null`
                          nova previsÃ£o

  `erro`                  Falha de execuÃ§Ã£o ou    `null` / `null`
                          validaÃ§Ã£o
  ------------------------------------------------------------------------

### Teste A --- EstratÃ©gia baseada no histÃ³rico

SolicitaÃ§Ã£o: avaliar risco de cancelamento com base no histÃ³rico,
explicar fatores e recomendar retenÃ§Ã£o.

Resultado observado: - Consulta histÃ³rica: `True`. - EstratÃ©gia de
retenÃ§Ã£o: `True`. - InteraÃ§Ãµes relevantes: `1`. - HistÃ³rico utilizado:
`True`. - Resposta: `status_analise=sucesso`, `previsao=1`,
`probabilidade_churn=0.8828`.

O agente identificou a anÃ¡lise anterior e recomendou contato proativo,
investigaÃ§Ã£o de insatisfaÃ§Ã£o, avaliaÃ§Ã£o do plano e benefÃ­cios de
fidelizaÃ§Ã£o sem prometer desconto sem anÃ¡lise comercial.

### Teste B --- Nova previsÃ£o sem os 19 atributos

SolicitaÃ§Ã£o: realizar nova previsÃ£o usando a API, sem fornecer
atributos.

Resultado observado: - Consulta histÃ³rica: `False`. - EstratÃ©gia de
retenÃ§Ã£o: `False`. - HistÃ³rico utilizado: `False`. -
`status_analise=pendente`. - `previsao=null`. -
`probabilidade_churn=null`.

O agente solicitou os 19 atributos: `Contract`, `Dependents`,
`DeviceProtection`, `InternetService`, `MonthlyCharges`,
`MultipleLines`, `OnlineBackup`, `OnlineSecurity`, `PaperlessBilling`,
`Partner`, `PaymentMethod`, `PhoneService`, `SeniorCitizen`,
`StreamingMovies`, `StreamingTV`, `TechSupport`, `TotalCharges`,
`gender` e `tenure`.

O teste comprovou que 88,28% nÃ£o foi reutilizado como uma nova previsÃ£o.

### PersistÃªncia observada

  Momento                          Total
  ------------------------------ -------
  Antes do teste de estratÃ©gia        12
  ApÃ³s estratÃ©gia histÃ³rica           13
  ApÃ³s nova previsÃ£o pendente         14

Contagem do banco local de teste para `cliente_teste_003`; nÃ£o Ã©
quantidade esperada para outros clientes. Nas duas execuÃ§Ãµes
apresentadas, foi observada uma gravaÃ§Ã£o por execuÃ§Ã£o, sem duplicaÃ§Ã£o.

## 10. Tratamento de indisponibilidade da API

O requisito prevÃª comunicaÃ§Ã£o explÃ­cita de indisponibilidade, sem
travamento, exceÃ§Ã£o nÃ£o tratada ou previsÃ£o inventada. A camada de
execuÃ§Ã£o contempla tratamento de exceÃ§Ãµes e a resposta estruturada prevÃª
o estado `erro`, com previsÃ£o e probabilidade nulas.

**Status da evidÃªncia:** nÃ£o foi apresentado teste controlado final com
a API desligada. O tratamento estÃ¡ previsto, mas sua comprovaÃ§Ã£o em
execuÃ§Ã£o deve ser anexada caso exigida pelo avaliador.

## 11. ValidaÃ§Ãµes realizadas

  ValidaÃ§Ã£o                                  Resultado
  ------------------------------------------ ----------------------------------
  `py_compile` em `memoria.py`               Sem erro
  `py_compile` em sistema e memÃ³ria          Sem erro
  Reconhecimento de consulta histÃ³rica       `True`
  Reconhecimento de estratÃ©gia de retenÃ§Ã£o   `True`
  Filtro de histÃ³rico                        1 interaÃ§Ã£o relevante
  Health check da API                        HTTP 200; modelo carregado
  Ferramenta HTTP                            Executada
  Resposta histÃ³rica                         Sucesso, previsÃ£o 1, 0,8828
  Nova previsÃ£o sem dados                    Pendente, campos numÃ©ricos nulos

## 12. EvidÃªncias visuais a anexar

Inserir capturas originais do ambiente local; nenhuma imagem de terminal
foi simulada neste relatÃ³rio.

  ----------------------------------------------------------------------------------
  Arquivo sugerido                               ConteÃºdo
  ---------------------------------------------- -----------------------------------
  `exercicio_12/01-swagger-documentacao.png`     Swagger com `/health` e `/predict`

  `exercicio_12/02-health-api.png`               HTTP 200 e modelo carregado

  `exercicio_12/03-previsao-churn.png`           RequisiÃ§Ã£o e resposta reais

  `exercicio_12/04-agente-integrado.png`         Ferramenta e resposta estruturada

  `exercicio_13/01-memoria-persistente.png`      RecuperaÃ§Ã£o de conversa anterior

  `exercicio_14/01-estrategia-historico.png`     Resposta histÃ³rica com 88,28%

  `exercicio_14/02-nova-previsao-pendente.png`   Nova previsÃ£o sem atributos
  ----------------------------------------------------------------------------------

## 13. ConclusÃ£o

Os testes demonstram integraÃ§Ã£o entre pipeline, API, ferramenta do
agente, saÃ­da estruturada e memÃ³ria SQLite. O sistema utilizou previsÃ£o
anterior vÃ¡lida para orientar retenÃ§Ã£o e, em outro cenÃ¡rio, exigiu os
dados obrigatÃ³rios para uma nova previsÃ£o. Para completar a comprovaÃ§Ã£o,
devem ser anexadas as capturas originais, confirmadas as mÃ©tricas dos
exercÃ­cios 3--7 no notebook e executado o teste controlado de
indisponibilidade da API.

## 14. ReferÃªncias e uso de IA

-   Kaggle --- Telco Customer Churn:
    https://www.kaggle.com/datasets/blastchar/telco-customer-churn
-   Scikit-learn: https://scikit-learn.org/stable/user_guide.html
-   FastAPI: https://fastapi.tiangolo.com/
-   Pydantic: https://docs.pydantic.dev/
-   OpenAI Agents SDK: https://openai.github.io/openai-agents-python/
-   Python sqlite3: https://docs.python.org/3/library/sqlite3.html
-   OpenAI. ChatGPT (GPT-6). Apoio a conceitos, depuraÃ§Ã£o e documentaÃ§Ã£o
    em 13/12/2026; execuÃ§Ãµes verificadas pelo aluno no ambiente local.
