
import asyncio
import json
import os
import time
from typing import Literal

from dotenv import load_dotenv
from openai import AsyncOpenAI
from pydantic import BaseModel, Field

from agents import (
    Agent,
    Runner,
    OpenAIChatCompletionsModel,
    set_tracing_disabled,
)


# ==========================================================
# EXERCICIO 10 - SAIDA ESTRUTURADA E EXECUCAO ASSINCRONA
# TELECONNECT
# ==========================================================


# 1. CONFIGURACAO DO AMBIENTE

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY nao encontrada. Verifique o arquivo .env."
    )

set_tracing_disabled(True)


# 2. CONFIGURACAO DO PROVEDOR GROQ

cliente_groq = AsyncOpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

modelo_groq = OpenAIChatCompletionsModel(
    model="openai/gpt-oss-20b",
    openai_client=cliente_groq
)


# 3. ESQUEMA DE SAIDA COM PYDANTIC

class RespostaTeleConnect(BaseModel):

    resposta: str = Field(
        description="Resposta apresentada ao cliente."
    )

    tema: Literal[
        "cancelamento",
        "multa_contratual",
        "arrependimento",
        "cobranca",
        "retencao",
        "debitos_pendentes",
        "outro"
    ] = Field(
        description="Tema principal da solicitacao."
    )

    multa_aplicavel: bool | None = Field(
        description=(
            "Indica se existe multa aplicavel. "
            "Utilize null quando a politica nao permitir determinar."
        )
    )

    justificativa: str = Field(
        description="Justificativa baseada na politica de cancelamento."
    )

    politica_cobre_pergunta: bool = Field(
        description=(
            "Indica se a politica fornecida contempla "
            "a pergunta realizada."
        )
    )


# 4. CRIACAO DO AGENTE

agente = Agent(
    name="Agente de Retencao TeleConnect",

    instructions="""
    Voce e um agente de atendimento da TeleConnect.

    Responda exclusivamente com base na politica abaixo.

    POLITICA DE CANCELAMENTO:

    1. O cancelamento pode ser solicitado pelo aplicativo,
       site ou central de atendimento. O protocolo e emitido
       imediatamente.

    2. Contratos mensais podem ser cancelados a qualquer
       momento, sem multa.

    3. Contratos anuais e bienais cancelados antes do termino
       possuem multa de 20% sobre as mensalidades restantes.

    4. Cancelamentos realizados em ate 7 dias da contratacao
       nao possuem multa, independentemente do contrato.

    5. O cancelamento ocorre ao final do ciclo de faturamento.
       Nao existe reembolso proporcional da mensalidade vigente.
       O debito automatico e encerrado junto com o contrato.

    6. O atendente pode oferecer desconto de ate 20% por
       3 meses ou migracao de contrato. O cliente nao e
       obrigado a aceitar.

    7. Debitos pendentes nao impedem o cancelamento,
       mas continuam devidos.

    REGRAS:

    - Nunca invente informacoes.
    - Se a politica nao cobrir a pergunta, informe isso.
    - Utilize multa_aplicavel como null quando nao for
      possivel determinar a aplicabilidade.
    - Diferencie a multa contratual do direito de
      arrependimento.
    - Preencha todos os campos do esquema Pydantic.
    - Seja claro e objetivo.
    """,

    model=modelo_groq,

    output_type=RespostaTeleConnect
)


# 5. EXECUCAO ASSINCRONA

async def consultar_agente(pergunta):

    resultado = await Runner.run(
        agente,
        pergunta
    )

    return resultado.final_output


# 6. EXECUCAO DE SOLICITACOES CONCORRENTES

async def main():

    perguntas = [
        (
            "Cliente A: tenho contrato anual e quero cancelar "
            "antes do fim do prazo. Qual multa se aplica?"
        ),

        (
            "Cliente B: contratei o servico ha apenas 5 dias. "
            "Preciso pagar multa para cancelar?"
        ),

        (
            "Cliente C: tenho contrato mensal e quero cancelar. "
            "Existe alguma multa?"
        )
    ]

    print("\n===== EXERCICIO 10 - TELECONNECT =====")

    inicio = time.perf_counter()

    resultados = await asyncio.gather(
        *[
            consultar_agente(pergunta)
            for pergunta in perguntas
        ],
        return_exceptions=True
    )

    tempo_total = time.perf_counter() - inicio

    print("\n===== RESULTADOS DAS CONSULTAS =====")

    for indice, resultado in enumerate(resultados, start=1):

        print(f"\n--- CLIENTE {indice} ---")

        if isinstance(resultado, Exception):
            print("ERRO NA CONSULTA:")
            print(f"{type(resultado).__name__}: {resultado}")
            continue

        if not isinstance(resultado, RespostaTeleConnect):
            print("ERRO: resposta fora do esquema esperado.")
            continue

        print(
            json.dumps(
                resultado.model_dump(),
                indent=4,
                ensure_ascii=False
            )
        )

    print("\n===== VALIDACAO =====")

    validos = sum(
        isinstance(resultado, RespostaTeleConnect)
        for resultado in resultados
    )

    print(f"Solicitacoes realizadas: {len(perguntas)}")
    print(f"Respostas validas: {validos}")
    print(f"Respostas com erro: {len(perguntas) - validos}")

    print(f"Tempo total: {tempo_total:.2f} segundos")

    print("\n===== FIM DO EXERCICIO 10 =====")


if __name__ == "__main__":
    asyncio.run(main())
