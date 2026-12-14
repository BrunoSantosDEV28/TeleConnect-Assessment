# TeleConnect-Assessment

## Machine Learning e Agentes de IA --- previsão e retenção de clientes

Projeto acadêmico baseado no dataset público **Telco Customer Churn**,
cobrindo preparação de dados, classificação de churn, API HTTP, agente
de IA e memória persistente.

> **Nota de precisão:** este documento registra apenas resultados
> apresentados e confirmados durante o desenvolvimento. Métricas
> numéricas completas dos exercícios 3--7, parâmetros finais do
> `GridSearchCV` e capturas de tela não foram consolidados no histórico
> disponível; consulte o notebook executado e não complete esses valores
> por estimativa.

## Objetivos

-   Estudar fundamentos de Machine Learning e bias/variância.
-   Preparar dados sem vazamento entre treino e teste.
-   Treinar e persistir um pipeline de churn.
-   Avaliar classificadores por matriz de confusão, thresholds, ROC/AUC,
    regressão logística e SVM.
-   Expor o pipeline via FastAPI.
-   Criar agente com ferramentas tipadas, saída Pydantic e execução
    assíncrona.
-   Persistir sessões e memória de longo prazo com SQLite.
-   Integrar as camadas em um sistema de apoio à retenção.

## Tecnologias e ambiente

  Tecnologia                   Uso
  ---------------------------- ---------------------------------------
  Python 3.13.17               Linguagem
  pandas 3.1.2 / NumPy 2.5.5   Manipulação e operações numéricas
  scikit-learn 1.10.0          Pré-processamento, modelos e métricas
  Jupyter Notebook             Exercícios 1--7
  FastAPI / Uvicorn            API HTTP
  Pydantic                     Validação de dados e respostas
  Requests                     Comunicação HTTP
  OpenAI Agents SDK            Agent, Runner, ferramentas e sessões
  Groq API                     Provedor do modelo de linguagem
  SQLite                       Memória persistente
  joblib                       Serialização do pipeline

As versões exatas de dependências não listadas acima devem ser
verificadas no ambiente final com `python -m pip freeze`.

## Dataset

Fonte: [Telco Customer Churn ---
Kaggle](https://www.kaggle.com/datasets/blastchar/telco-customer-churn)

Arquivo: `data/WA_Fn-UseC_-Telco-Customer-Churn.csv`

-   7.043 registros e 21 colunas.
-   Alvo `Churn` (`Yes`/`No`): 5.174 `No` e 1.869 `Yes`.
-   `TotalCharges` chega como texto; após conversão numérica foram
    identificados 11 valores ausentes.
-   Divisão estratificada observada: 5.634 amostras de treino e 1.409 de
    teste.
-   O pré-processamento deve ser ajustado apenas em treino, dentro do
    `ColumnTransformer`/`Pipeline`; a divisão usa `random_state=42` onde
    aplicável.

## Exercícios 1--7 --- Machine Learning

Entrega principal: `modelagem_churn.ipynb`. Script de treinamento:
`scripts/pipeline_class_churn.py`. Modelo serializado:
`pipeline.joblib`.

  -----------------------------------------------------------------------
  Exercício                           Conteúdo
  ----------------------------------- -----------------------------------
  1                                   Tipos de aprendizado e diagnóstico
                                      de bias/variância

  2                                   Conversão de `TotalCharges`,
                                      ausentes, divisão estratificada e
                                      `ColumnTransformer`

  3                                   `Pipeline`, `GridSearchCV` e
                                      persistência do modelo

  4                                   Matriz de confusão, precisão,
                                      recall e thresholds

  5                                   Curva ROC e AUC-ROC

  6                                   Regressão logística, sigmoid,
                                      softmax/multiclasse e regularização
                                      Ridge

  7                                   SVM linear, parâmetro `C` e kernel
                                      RBF
  -----------------------------------------------------------------------

Diagnóstico conceitual do Exercício 1: - Protótipo A: F1 treino 0,97 e
teste 0,58 --- compatível com alta variância/overfitting; direção
recomendada: aumentar regularização. - Protótipo B: F1 treino 0,46 e
teste 0,44 --- compatível com alto bias/underfitting; direção
recomendada: reduzir regularização ou aumentar capacidade.

Os valores de `best_params_`, `best_score_`, métricas por threshold,
AUC-ROC, curvas de aprendizado e comparações SVM devem ser copiados do
notebook executado, não estimados.

## Exercícios 8--14 --- Agentes de IA

### Exercício 8 --- Arquitetura

Ciclo perceber--raciocinar--agir aplicado à retenção: interpretar a
solicitação, decidir se precisa de histórico ou ferramenta, consultar
dados e produzir resposta fundamentada. Diferencia-se de um chatbot
puramente conversacional e de um script determinístico por selecionar
ferramentas conforme a intenção.

### Exercício 9 --- Primeiro agente

Arquivo: `scripts/config_agente.py`. Credenciais carregadas por variável
de ambiente (`GROQ_API_KEY`), cliente assíncrono compatível com a
interface OpenAI e modelo `openai/gpt-oss-20b`. O agente responde sobre
a política de cancelamento fornecida no enunciado.

### Exercício 10 --- Saída estruturada e execução assíncrona

Arquivo: `scripts/saida_estruturada_assincrona.py`. Pydantic define e
valida a estrutura da resposta; execução assíncrona prepara o agente
para solicitações concorrentes.

### Exercício 11 --- Ferramenta customizada

Arquivo: `scripts/tool_campos_entrada.py`. Ferramenta `@function_tool`
com entrada Pydantic. A primeira versão usa simulação heurística,
explicitamente diferente de uma previsão estatística produzida pelo
modelo treinado.

### Exercício 12 --- API HTTP

Arquivos: `scripts/api_http.py` e `scripts/agente_api.py`. - FastAPI
carrega `pipeline.joblib`. - `GET /health` verifica disponibilidade e
carregamento. - `POST /predict` recebe atributos do cliente e retorna
classe e probabilidade. - A ferramenta `consultar_modelo_churn` usa
`requests` para chamar a API por HTTP. - Execução observada: ferramenta
executada; `previsao=1`; `probabilidade_churn=0.8828` (88,28%).

Perfil de teste utilizado: `gender=Female`, `SeniorCitizen=0`,
`Partner=Yes`, `Dependents=No`, `tenure=12`, `PhoneService=Yes`,
`MultipleLines=No`, `InternetService=Fiber optic`, `OnlineSecurity=No`,
`OnlineBackup=No`, `DeviceProtection=No`, `TechSupport=No`,
`StreamingTV=Yes`, `StreamingMovies=Yes`, `Contract=Month-to-month`,
`PaperlessBilling=Yes`, `PaymentMethod=Electronic check`,
`MonthlyCharges=95.50`, `TotalCharges=1146.00`.

A previsão é estatística. Características observadas não devem ser
apresentadas como causas comprovadas sem uma análise explicativa
apropriada.

### Exercício 13 --- Memória SQLite

Arquivo: `scripts/memoria.py`; banco: `data/teleconnect_memoria.db`. -
`SQLiteSession` para histórico de sessão. - Tabela de longo prazo
associada ao `cliente_id`. - Recuperação das cinco interações mais
recentes do mesmo cliente (`LIMITE_MEMORIA=5`). - Normalização de
identificadores para reduzir divergências por prefixos, espaços e
caixa. - Foi demonstrada a recuperação de explicação anterior sobre
multa de 20% para contratos anuais/bienais e exceção de arrependimento
em até 7 dias.

### Exercício 14 --- Sistema ponta a ponta

Arquivo: `scripts/sistema_agente_churn.py`. O orquestrador importa os
módulos anteriores, recupera memória, classifica a intenção, seleciona
contexto, executa `Runner.run`, valida resposta Pydantic e salva a
interação.

Estados: - `sucesso`: análise válida; previsão e probabilidade
correspondentes ao resultado. - `pendente`: faltam atributos; previsão e
probabilidade nulas. - `erro`: falha de execução/validação; previsão e
probabilidade nulas.

O sistema diferencia análise histórica de nova previsão. Resultado
antigo pode contextualizar retenção, mas não pode ser apresentado como
nova consulta à API.

## Testes confirmados

-   `/health`: HTTP 200 e modelo carregado.
-   Ferramenta HTTP executada pelo agente.
-   Para o perfil de teste: classe 1 e probabilidade 0,8828.
-   `memoria.py` e `sistema_agente_churn.py` passaram em `py_compile`.
-   Para `cliente_teste_003`, foram recuperadas cinco interações; o
    filtro selecionou uma análise válida com `status_analise=sucesso`,
    previsão 1 e probabilidade 0,8828.
-   Solicitação histórica de retenção: agente retornou sucesso,
    identificou o resultado como histórico e recomendou contato
    proativo, investigação de insatisfação, avaliação do plano e
    benefícios de fidelização.
-   Nova solicitação de previsão sem os 19 atributos: retornou
    `pendente`, `previsao=null`, `probabilidade_churn=null` e solicitou
    os atributos obrigatórios.
-   Contagem do banco de teste: 12 → 13 → 14 interações nas execuções
    apresentadas; não foi observada duplicação.

## Limitações de evidência

-   O teste controlado com a API desligada não foi demonstrado na
    execução final, embora a implementação contemple tratamento de
    exceções/estado `erro`.
-   Uma nova previsão bem-sucedida iniciada pelo Exercício 14 com os 19
    atributos nessa execução não foi demonstrada; a integração
    bem-sucedida foi demonstrada no Exercício 12.
-   Capturas originais e métricas completas dos exercícios 3--7 devem
    ser conferidas/anexadas.

## Como executar

Na raiz do projeto:

``` powershell
cd "$HOME\OneDrive\Área de Trabalho\TeleConnect-Assessment"
python -m pip install -r requirements.txt
```

Configure `GROQ_API_KEY` em `.env` local. Não inclua `.env` no ZIP.

Terminal 1 --- API:

``` powershell
python -m uvicorn scripts.api_http:app --host 127.0.0.1 --port 8000
```

Terminal 2 --- sistema:

``` powershell
python -m scripts.sistema_agente_churn
```

Compilação:

``` powershell
python -m py_compile scripts/*.py
```

Swagger: `http://127.0.0.1:8000/docs`

## Estrutura esperada

``` text
TeleConnect-Assessment/
├── data/
│   ├── WA_Fn-UseC_-Telco-Customer-Churn.csv
│   └── teleconnect_memoria.db
├── evidencias/
│   ├── exercicio_12/
│   ├── exercicio_13/
│   └── exercicio_14/
├── scripts/
│   ├── config_agente.py
│   ├── saida_estruturada_assincrona.py
│   ├── tool_campos_entrada.py
│   ├── pipeline_class_churn.py
│   ├── api_http.py
│   ├── agente_api.py
│   ├── memoria.py
│   └── sistema_agente_churn.py
├── modelagem_churn.ipynb
├── pipeline.joblib
├── README.md
├── relatorio.pdf
└── requirements.txt
```

Ajuste a árvore à pasta real. Não inclua `.env`, caches, ambientes
virtuais ou arquivos temporários.

## Entrega e segurança

Incluir notebook, scripts, `pipeline.joblib`, README, relatório e
evidências no ZIP. O vídeo de até 5 minutos deve ser gravado pelo aluno,
demonstrando o sistema e explicando as decisões técnicas, e
compartilhado conforme o enunciado. Não incluir `.env` ou chaves.

## Referências

-   Kaggle --- Telco Customer Churn:
    https://www.kaggle.com/datasets/blastchar/telco-customer-churn
-   Scikit-learn: https://scikit-learn.org/stable/user_guide.html
-   FastAPI: https://fastapi.tiangolo.com/
-   Pydantic: https://docs.pydantic.dev/
-   OpenAI Agents SDK: https://openai.github.io/openai-agents-python/
-   Python sqlite3: https://docs.python.org/3/library/sqlite3.html
-   OpenAI. ChatGPT (GPT-6). Apoio a conceitos, depuração e documentação
    em 13/12/2026; execuções verificadas pelo aluno no ambiente local.
