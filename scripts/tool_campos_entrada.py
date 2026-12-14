
import asyncio
import json
import os
from typing import Literal

from dotenv import load_dotenv
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from agents import (
    Agent,
    Runner,
    OpenAIChatCompletionsModel,
    function_tool,
    set_tracing_disabled,
)


# ==========================================================
# 1. CONFIGURACAO DA GROQ
# ==========================================================

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY nao encontrada no arquivo .env")

cliente_groq = AsyncOpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1",
)

modelo = OpenAIChatCompletionsModel(
    model="openai/gpt-oss-20b",
    openai_client=cliente_groq,
)

set_tracing_disabled(True)


# ==========================================================
# 2. MODELO PYDANTIC DOS DADOS DO CLIENTE
# ==========================================================

class DadosClienteChurn(BaseModel):
    tempo_cliente_meses: int = Field(
        ge=0,
        le=120,
        description="Tempo de relacionamento do cliente em meses."
    )

    valor_mensal: float = Field(
        ge=0,
        le=10000,
        description="Valor mensal pago pelo cliente em reais."
    )

    tipo_contrato: Literal["mensal", "anual", "bienal"] = Field(
        description="Modalidade do contrato do cliente."
    )

    chamados_suporte: int = Field(
        ge=0,
        le=100,
        description="Quantidade de chamados de suporte recentes."
    )

    faturas_atrasadas: bool = Field(
        description="Indica se o cliente possui faturas atrasadas."
    )


# ==========================================================
# 3. FERRAMENTA PERSONALIZADA
# ==========================================================

@function_tool
def calcular_risco_churn(dados: DadosClienteChurn) -> str:
    """
    Calcula uma pontuacao simulada de risco de cancelamento.

    Args:
        dados: Informacoes estruturadas do cliente.
    """
    print("\n[FERRAMENTA EXECUTADA] calcular_risco_churn")

    pontuacao = 0
    fatores = []

    # Tempo de relacionamento
    if dados.tempo_cliente_meses <= 6:
        pontuacao += 25
        fatores.append("Pouco tempo de relacionamento")

    elif dados.tempo_cliente_meses <= 12:
        pontuacao += 15
        fatores.append("Tempo de relacionamento relativamente curto")

    # Tipo de contrato
    if dados.tipo_contrato == "mensal":
        pontuacao += 20
        fatores.append("Contrato mensal")

    elif dados.tipo_contrato == "anual":
        pontuacao += 10
        fatores.append("Contrato anual")

    else:
        pontuacao += 5
        fatores.append("Contrato bienal")

    # Valor mensal
    if dados.valor_mensal >= 150:
        pontuacao += 15
        fatores.append("Mensalidade elevada")

    elif dados.valor_mensal >= 100:
        pontuacao += 8
        fatores.append("Mensalidade intermediaria")

    # Chamados de suporte
    if dados.chamados_suporte >= 5:
        pontuacao += 20
        fatores.append("Quantidade elevada de chamados")

    elif dados.chamados_suporte >= 3:
        pontuacao += 12
        fatores.append("Quantidade moderada de chamados")

    elif dados.chamados_suporte >= 1:
        pontuacao += 5
        fatores.append("Existencia de chamados de suporte")

    # Atraso de pagamento
    if dados.faturas_atrasadas:
        pontuacao += 20
        fatores.append("Existencia de faturas atrasadas")

    pontuacao = min(pontuacao, 100)

    if pontuacao < 30:
        classificacao = "baixo"

    elif pontuacao < 60:
        classificacao = "medio"

    else:
        classificacao = "alto"

    resultado = {
        "pontuacao": pontuacao,
        "classificacao": classificacao,
        "fatores_identificados": fatores,
        "tipo_analise": "simulacao heuristica, nao modelo treinado"
    }

    return json.dumps(resultado, ensure_ascii=False, indent=4)


# ==========================================================
# 4. MODELO DE SAIDA DO AGENTE
# ==========================================================


class RespostaTeleConnect(BaseModel):

    resposta: str

    tema: Literal[
        "cancelamento",
        "multa_contratual",
        "arrependimento",
        "cobranca",
        "retencao",
        "debitos_pendentes",
        "analise_churn",
        "outro"
    ]

    multa_aplicavel: bool | None

    justificativa: str

    politica_cobre_pergunta: bool



# ==========================================================
# 5. DEFINICAO DO AGENTE
# ==========================================================

agente = Agent(
    name="Agente TeleConnect",

    instructions="""
    Voce e um agente de atendimento da TeleConnect.

    Sua funcao e responder perguntas sobre cancelamento e
    analisar o risco simulado de churn dos clientes.

    POLITICA DE CANCELAMENTO:

    1. O cancelamento pode ser solicitado pelo aplicativo,
       site ou central de atendimento.
    2. Contratos mensais podem ser cancelados sem multa.
    3. Contratos anuais e bienais possuem multa de 20%
       sobre as mensalidades restantes quando cancelados
       antes do termino.
    4. Cancelamentos realizados em ate 7 dias da contratacao
       nao possuem multa.
    5. O cancelamento ocorre ao fim do ciclo atual.
    6. A retencao pode oferecer desconto de ate 20% por
       tres meses ou migracao de plano.
    7. Debitos pendentes continuam devidos.

    USO DA FERRAMENTA:

Quando o usuario solicitar uma analise de risco de churn,
utilize obrigatoriamente calcular_risco_churn.

Nao invente pontuacoes ou resultados.

Explique que a pontuacao e uma simulacao heuristica,
nao uma previsao produzida por um modelo treinado.

FORMATO DA RESPOSTA:

Retorne exclusivamente um JSON valido.

Respeite rigorosamente os seguintes tipos:

- resposta: string
- tema: string, utilize "analise_churn" para analise de risco
- multa_aplicavel: boolean ou null
- justificativa: string
- politica_cobre_pergunta: boolean

Para uma analise de churn:
- tema deve ser "analise_churn".
- multa_aplicavel deve ser null.
- politica_cobre_pergunta deve ser false.
- justificativa deve explicar os fatores de risco encontrados.

Exemplo de formato:

{
    "resposta": "O cliente apresenta risco alto de churn.",
    "tema": "analise_churn",
    "multa_aplicavel": null,
    "justificativa": "A pontuacao foi calculada pela ferramenta.",
    "politica_cobre_pergunta": false
}

Nao adicione comentarios ou texto fora do JSON.
    """,

   model=modelo,

tools=[calcular_risco_churn],

)



# ==========================================================
# 6. EXECUCAO DO AGENTE
# ==========================================================

async def main():

    print("\n===== EXERCICIO 11 - TELECONNECT =====")

    pergunta = """
    Analise o risco de churn deste cliente:

    - Tempo de relacionamento: 4 meses
    - Valor mensal: R$ 179,90
    - Tipo de contrato: mensal
    - Chamados de suporte: 5
    - Possui faturas atrasadas: sim

    Utilize a ferramenta de analise de risco e explique
    os fatores identificados.
    """

    print("\n===== SOLICITACAO DO CLIENTE =====")
    print(pergunta)

    # Executa o agente
    resultado = await Runner.run(
        agente,
        input=pergunta
    )

    print("\n===== RESPOSTA ESTRUTURADA =====")

    # Recebe a resposta do agente
    resposta_bruta = resultado.final_output

    # Valida a resposta utilizando Pydantic
    resposta = RespostaTeleConnect.model_validate_json(
        resposta_bruta
    )

    # Exibe o resultado validado
    print(
        resposta.model_dump_json(indent=4)
    )

    print("\n===== FIM DO EXERCICIO 11 =====")


if __name__ == "__main__":
    asyncio.run(main())
