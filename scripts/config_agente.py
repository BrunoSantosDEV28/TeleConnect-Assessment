
import asyncio
import os

from dotenv import load_dotenv
from openai import AsyncOpenAI

from agents import (
    Agent,
    Runner,
    SQLiteSession,
    OpenAIChatCompletionsModel,
    set_tracing_disabled,
)


# ==========================================================
# 1. CONFIGURACAO DO AMBIENTE
# ==========================================================

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY nao encontrada. Verifique o arquivo .env."
    )


# ==========================================================
# 2. CONFIGURACAO DO PROVEDOR GROQ
# ==========================================================

cliente_groq = AsyncOpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

# Desabilita o envio de traces para a OpenAI.
set_tracing_disabled(True)

modelo = OpenAIChatCompletionsModel(
    model="openai/gpt-oss-20b",
    openai_client=cliente_groq
)


# ==========================================================
# 3. POLITICA DE CANCELAMENTO TELECONNECT
# ==========================================================

politica_cancelamento = """
POLITICA DE CANCELAMENTO DA TELECONNECT

1. CANAIS:
O cancelamento pode ser solicitado pelo aplicativo,
pelo site ou pela central de atendimento.
O cliente recebe um protocolo imediatamente.

2. CONTRATO MENSAL:
Contratos Month-to-month podem ser cancelados
a qualquer momento, sem multa.

3. CONTRATOS ANUAL E BIENAL:
Contratos One year e Two year cancelados antes
do fim do prazo geram multa de 20% sobre o valor
das mensalidades restantes.

4. DIREITO DE ARREPENDIMENTO:
Cancelamentos realizados em até 7 dias após
a contratação não possuem multa, independentemente
do tipo de contrato.

5. VIGENCIA E COBRANCA:
O cancelamento passa a valer no fim do ciclo
de faturamento em curso.
Não existe reembolso proporcional da mensalidade vigente.
O débito automático é encerrado junto com o contrato.

6. RETENCAO:
Antes de concluir o cancelamento, o atendente pode
oferecer desconto de até 20% por 3 meses ou migração
para outro tipo de contrato.
O cliente não é obrigado a aceitar.

7. DEBITOS PENDENTES:
Débitos pendentes não impedem o cancelamento,
mas continuam sendo devidos.
"""


# ==========================================================
# 4. CRIACAO DO AGENTE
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

    Quando o usuario fornecer dados de um cliente e solicitar
    uma analise de risco de churn, utilize obrigatoriamente
    a ferramenta calcular_risco_churn.

    Nao invente resultados da ferramenta.

    Explique que a pontuacao e uma simulacao heuristica,
    nao uma previsao produzida por um modelo treinado.

    Para perguntas comuns sobre cancelamento, responda
    utilizando a politica e nao utilize a ferramenta
    de churn sem necessidade.

    FORMATO DA RESPOSTA:

    Ao terminar, retorne somente um JSON valido, sem
    markdown ou blocos de codigo, contendo:

    {
        "resposta": "Resposta ao cliente",
        "tema": "outro",
        "multa_aplicavel": null,
        "justificativa": "Explicacao da analise",
        "politica_cobre_pergunta": true
    }

    Utilize os valores permitidos para o campo tema.
    Nao invente informacoes.
    """,

    model=modelo,

    tools=[calcular_risco_churn],
)


# ==========================================================
# 5. EXECUCAO COM MEMORIA DE CURTO PRAZO
# ==========================================================

async def main():

    # Sessao compartilhada entre as duas perguntas
    sessao = SQLiteSession("teleconnect_exercicio_09")

    print("\n===== EXERCICIO 09 - TELECONNECT =====")

    # PRIMEIRA PERGUNTA
    pergunta_1 = (
        "Tenho um contrato anual e quero cancelar "
        "antes do fim do prazo. Qual multa se aplica?"
    )

    print("\nCLIENTE:", pergunta_1)

    resposta_1 = await Runner.run(
        agente_cancelamento,
        pergunta_1,
        session=sessao
    )

    print("\nAGENTE:", resposta_1.final_output)

    # SEGUNDA PERGUNTA: DEPENDE DO CONTEXTO ANTERIOR
    pergunta_2 = (
        "E se eu tivesse contratado há apenas 5 dias? "
        "Ainda teria que pagar essa multa?"
    )

    print("\nCLIENTE:", pergunta_2)

    resposta_2 = await Runner.run(
        agente_cancelamento,
        pergunta_2,
        session=sessao
    )

    print("\nAGENTE:", resposta_2.final_output)

    print("\n===== FIM DA DEMONSTRACAO =====")


if __name__ == "__main__":
    asyncio.run(main())
