
import json
import os
from typing import Literal

import requests
from dotenv import load_dotenv
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from agents import (
    Agent,
    OpenAIChatCompletionsModel,
    function_tool,
    set_tracing_disabled,
)


# ==========================================================
# 1. CONFIGURACAO DO AMBIENTE GROQ

# O agente somente sera criado quando uma execucao realmente
# precisar do modelo. Importar schemas e ferramentas nao exige
# GROQ_API_KEY.

_agente_cache = None


# 2. MODELO DOS DADOS DO CLIENTE
# ==========================================================

class DadosCliente(BaseModel):

    gender: Literal["Male", "Female"]

    SeniorCitizen: int = Field(ge=0, le=1)

    Partner: Literal["Yes", "No"]

    Dependents: Literal["Yes", "No"]

    tenure: int = Field(ge=0, le=100)

    PhoneService: Literal["Yes", "No"]

    MultipleLines: Literal[
        "Yes", "No", "No phone service"
    ]

    InternetService: Literal[
        "DSL", "Fiber optic", "No"
    ]

    OnlineSecurity: Literal[
        "Yes", "No", "No internet service"
    ]

    OnlineBackup: Literal[
        "Yes", "No", "No internet service"
    ]

    DeviceProtection: Literal[
        "Yes", "No", "No internet service"
    ] = Field(title="DeviceProtection")

    TechSupport: Literal[
        "Yes", "No", "No internet service"
    ]

    StreamingTV: Literal[
        "Yes", "No", "No internet service"
    ] = Field(title="StreamingTV")

    StreamingMovies: Literal[
        "Yes", "No", "No internet service"
    ]

    Contract: Literal[
        "Month-to-month", "One year", "Two year"
    ]

    PaperlessBilling: Literal["Yes", "No"]

    PaymentMethod: Literal[
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)"
    ]

    MonthlyCharges: float = Field(ge=0)

    TotalCharges: float = Field(ge=0)

    model_config = {
        "extra": "forbid"
    }


# ==========================================================
# 3. ESQUEMA DE SAIDA ESTRUTURADA
# ==========================================================

class RespostaChurn(BaseModel):

    resposta: str = Field(
        description="Mensagem apresentada ao time de retencao."
    )

    status_analise: Literal[
        "sucesso", "erro", "pendente"
    ] = Field(
        description="Resultado da tentativa de analise."
    )

    previsao: Literal[0, 1] | None = Field(
        default=None,
        description=(
            "0 para nao cancelamento, 1 para churn; "
            "null em caso de erro ou pendencia."
        )
    )

    probabilidade_churn: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description=(
            "Probabilidade de churn retornada pela API, "
            "entre 0 e 1."
        )
    )

    justificativa: str = Field(
        description="Justificativa fundamentada no retorno da API."
    )


# ==========================================================
# 4. FERRAMENTA DE COMUNICACAO HTTP
# ==========================================================

@function_tool
def consultar_modelo_churn(dados: DadosCliente) -> str:
    """
    Envia os dados do cliente para a API FastAPI
    e retorna a previsao produzida pelo modelo treinado.
    """

    print("\n[FERRAMENTA EXECUTADA] consultar_modelo_churn")

    url = "http://127.0.0.1:8000/predict"

    try:

        resposta = requests.post(
            url,
            json=dados.model_dump(),
            timeout=30
        )

        resposta.raise_for_status()

        resultado = resposta.json()

        return json.dumps(
            resultado,
            ensure_ascii=False
        )

    except requests.exceptions.ConnectionError:

        return json.dumps({
            "erro": "Nao foi possivel conectar a API FastAPI."
        })

    except requests.exceptions.Timeout:

        return json.dumps({
            "erro": "Tempo limite de conexao com a API."
        })

    except requests.exceptions.HTTPError:

        return json.dumps({
            "erro": "A API retornou um erro HTTP.",
            "status_code": resposta.status_code,
            "detalhes": resposta.text
        })

    except requests.exceptions.RequestException as erro:

        return json.dumps({
            "erro": str(erro)
        })

    except ValueError:

        return json.dumps({
            "erro": "A API retornou uma resposta JSON invalida."
        })


# ==========================================================


# ==========================================================
# 5. INICIALIZACAO SOB DEMANDA DO AGENTE
# ==========================================================

def obter_agente():
    global _agente_cache

    if _agente_cache is not None:
        return _agente_cache

    load_dotenv()

    chave = os.getenv("GROQ_API_KEY")

    if not chave:
        raise RuntimeError(
            "GROQ_API_KEY nao encontrada. Configure a chave no arquivo .env."
        )

    cliente_groq = AsyncOpenAI(
        api_key=chave,
        base_url="https://api.groq.com/openai/v1",
    )

    set_tracing_disabled(True)

    modelo = OpenAIChatCompletionsModel(
        model="openai/gpt-oss-20b",
        openai_client=cliente_groq,
    )

    _agente_cache = Agent(
        name="Agente TeleConnect - Machine Learning",
        instructions="""
    Voce e um agente de decisao de churn da TeleConnect.

    Sua funcao e analisar o risco de cancelamento de clientes
    utilizando exclusivamente o modelo de Machine Learning
    disponibilizado pela API FastAPI.

    REGRAS DE UTILIZACAO:

    1. Quando receber os 19 atributos obrigatorios de um cliente,
       utilize obrigatoriamente a ferramenta consultar_modelo_churn.

    2. Nunca invente dados, previsoes ou probabilidades.

    3. Utilize exclusivamente os resultados retornados pela API.

    4. previsao = 1 significa cliente com indicacao de churn.
       previsao = 0 significa cliente sem indicacao de churn.

    5. A probabilidade deve ser apresentada como estimativa,
       nunca como certeza de cancelamento.

    TRATAMENTO DE ERROS:

    6. Se a ferramenta retornar um campo "erro", informe
       que nao foi possivel realizar a analise.

    7. Nesse caso, status_analise deve ser "erro".

    8. Em caso de erro, previsao e probabilidade_churn
       devem ser null.

    9. Oriente o time de retencao a tentar novamente
       quando a API estiver indisponivel.

    10. Nunca utilize uma analise heuristica como substituta
        do modelo de Machine Learning.

    11. Se a API retornar status HTTP de erro ou dados invalidos,
        nao apresente uma previsao como se fosse valida.

    12. Se os dados necessarios para a previsao estiverem incompletos,
        nao execute a ferramenta.

    13. Nesse caso, status_analise deve ser "pendente".

    14. previsao e probabilidade_churn devem ser null.

    15. Informe exatamente quais dados estao faltando
        para realizar a previsao.

    16. Nunca considere o identificador do cliente como
        substituto dos atributos necessarios ao modelo.

    FORMATO:

    Retorne exclusivamente um objeto JSON valido, sem Markdown,
    sem blocos de codigo e sem texto antes ou depois do JSON.

    O JSON deve possuir exatamente os seguintes campos:

    {
        "resposta": "mensagem para o time de retencao",
        "status_analise": "sucesso, erro ou pendente",
        "previsao": 0,
        "probabilidade_churn": 0.85,
        "justificativa": "justificativa baseada no retorno da API"
    }

    Quando ocorrer erro ou pendencia:
    - status_analise deve ser "erro" ou "pendente", conforme o caso.
    - previsao deve ser null.
    - probabilidade_churn deve ser null.

    Nunca invente previsoes ou probabilidades.
    """,
        model=modelo,
        tools=[consultar_modelo_churn],
    )

    return _agente_cache
