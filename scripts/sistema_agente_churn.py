
import asyncio
import json
import re
import unicodedata

from pydantic import ValidationError


from agents import Runner, SQLiteSession, ModelSettings

from scripts.agente_api import obter_agente, RespostaChurn, DadosCliente

from scripts.memoria import (
    DB_PATH,
    LIMITE_MEMORIA,
    inicializar_banco,
    normalizar_cliente_id,
    recuperar_memoria,
    formatar_contexto,
    pergunta_sobre_historico,
    filtrar_interacoes_relevantes,
    salvar_interacao,
    contar_interacoes,
)


# ==========================================================
# 1. CONFIGURACAO DO SISTEMA
# ==========================================================

NOME_SESSAO = "teleconnect_exercicio_14"


# ==========================================================
# 2. IDENTIFICACAO DA INTENCAO
# ==========================================================

def normalizar_pergunta(texto):
    """
    Normaliza o texto para facilitar a identificacao
    da intencao, independentemente de acentos e caixa.
    """

    texto = unicodedata.normalize("NFD", texto.lower())

    texto = "".join(
        caractere
        for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )

    return re.sub(r"\s+", " ", texto).strip()


def solicita_estrategia_retencao(pergunta):
    """
    Identifica solicitacoes que pedem recomendacoes
    de retencao ou reducao do risco de cancelamento.
    """

    texto = normalizar_pergunta(pergunta)

    termos_retencao = (
        "retencao",
        "estrategia de retencao",
        "estrategias de retencao",
        "evitar cancelamento",
        "reduzir cancelamento",
        "reduzir churn",
        "diminuir churn",
        "risco de cancelamento",
        "recomende uma estrategia",
        "recomendar uma estrategia",
        "plano de acao",
        "fidelizacao",
        "como reter",
        "como evitar a perda",
        "como evitar o cancelamento",
    )

    return any(
        termo in texto
        for termo in termos_retencao
    )
def solicita_nova_previsao(pergunta):
    """
    Identifica solicitacoes explicitas de uma nova
    previsao de churn.
    """

    texto = normalizar_pergunta(pergunta)

    termos_previsao = (
        "nova previsao",
        "fazer uma previsao",
        "realizar uma previsao",
        "gerar uma previsao",
        "previsao de churn",
        "previsao de cancelamento",
        "prever churn",
        "prever cancelamento",
        "calcular risco de churn",
        "calcular probabilidade de churn",
        "probabilidade de churn",
        "probabilidade de cancelamento",
        "estimar churn",
        "estimar cancelamento",
        "executar modelo de previsao",
        "executar o modelo de previsao",
        "execute o modelo de previsao",
        "rodar modelo de previsao",
        "rodar o modelo de previsao",
        "rode o modelo de previsao",
        "analisar risco de churn",
    )

    return any(
        termo in texto
        for termo in termos_previsao
    )


# ==========================================================
# 3. RESPOSTAS PADRAO
# ==========================================================

def criar_resposta_erro(mensagem, justificativa):

    return RespostaChurn(
        resposta=mensagem,
        status_analise="erro",
        previsao=None,
        probabilidade_churn=None,
        justificativa=justificativa
    )


def criar_resposta_pendente(mensagem, justificativa):

    return RespostaChurn(
        resposta=mensagem,
        status_analise="pendente",
        previsao=None,
        probabilidade_churn=None,
        justificativa=justificativa
    )


# ==========================================================
# 4. VALIDACAO DA RESPOSTA DO AGENTE
# ==========================================================

def validar_resposta(resultado):

    resposta = RespostaChurn.model_validate_json(resultado)

    if resposta.status_analise in ("erro", "pendente"):

        resposta.previsao = None
        resposta.probabilidade_churn = None

    elif resposta.status_analise == "sucesso":

        if (
            resposta.previsao not in (0, 1)
            or resposta.probabilidade_churn is None
            or not 0 <= resposta.probabilidade_churn <= 1
        ):

            raise ValueError(
                "Resposta de sucesso sem previsao valida "
                "ou probabilidade entre 0 e 1."
            )

    else:

        raise ValueError(
            f"Status de analise invalido: {resposta.status_analise}"
        )

    return resposta
def preparar_entrada_agente(
    cliente_id,
    pergunta,
    contexto,
    modo_historico=False
):

    if modo_historico:

        instrucoes_modo = """
MODO DE OPERACAO: ANALISE HISTORICA E RETENCAO.

Existe historico relevante para este cliente.

REGRAS ESPECIFICAS:

1. Utilize os registros historicos fornecidos para
   responder a solicitacao.

2. Se existir uma previsao anterior com status_analise
   "sucesso", utilize os valores registrados para
   contextualizar o risco do cliente.

3. Informe claramente a data da analise anterior,
   quando essa informacao estiver disponivel.

4. Nunca apresente uma previsao historica como se
   fosse uma nova consulta ao modelo.

5. Nao solicite novamente os 19 atributos quando
   a solicitacao for somente uma avaliacao historica
   ou uma recomendacao de retencao.

6. Nao execute a ferramenta consultar_modelo_churn
   para simplesmente recuperar ou explicar uma
   previsao que ja consta no historico.

7. Se houver uma analise historica valida, o resultado
   pode ser apresentado como uma analise historica
   concluida. Os campos previsao e probabilidade_churn
   devem representar os valores historicos efetivamente
   registrados.

8. Deixe explicito na resposta que os valores sao
   historicos e nao representam uma nova consulta.

9. Ao recomendar uma estrategia de retencao, considere
   somente informacoes realmente presentes no historico.

10. Diferencie fatores observados de hipoteses.
    Nao afirme que uma caracteristica causou o churn.

11. Se nao houver uma previsao historica valida,
    nao invente resultados. Explique a limitacao.

12. Nao invente dados, datas, valores ou caracteristicas
    que nao estejam registrados.
"""

    else:

        instrucoes_modo = """
MODO DE OPERACAO: NOVA ANALISE.

REGRAS ESPECIFICAS:

1. Para uma nova previsao, utilize obrigatoriamente
   a ferramenta consultar_modelo_churn somente quando
   todos os 19 atributos obrigatorios estiverem
   disponiveis.

2. Nunca utilize uma previsao antiga como resultado
   de uma nova consulta.

3. Nunca considere o identificador do cliente como
   substituto dos atributos necessarios ao modelo.

4. Nunca invente ou deduza valores ausentes.

5. Se faltarem atributos, retorne status_analise
   "pendente" e informe quais dados precisam
   ser fornecidos.

6. Se a ferramenta retornar um campo "erro",
   retorne status_analise "erro".

7. Utilize exclusivamente os resultados da API
   para apresentar uma nova previsao.
"""

    return f"""
Voce esta atendendo o time de retencao da TeleConnect.

IDENTIFICADOR DO CLIENTE:
{cliente_id}

HISTORICO DE INTERACOES:
{contexto}

NOVA SOLICITACAO:
{pergunta}

{instrucoes_modo}

REGRAS GERAIS OBRIGATORIAS:

1. previsao = 1 significa indicacao de churn.
   previsao = 0 significa ausencia de indicacao de churn.

2. A probabilidade deve permanecer entre 0 e 1.

3. Em caso de erro, previsao e probabilidade_churn
   devem ser null.

4. Em caso de pendencia, previsao e probabilidade_churn
   tambem devem ser null.

5. Nunca invente informacoes sobre o historico.

6. Responda de maneira clara e profissional.

7. Quando recomendar uma estrategia de retencao,
   considere medidas praticas, como contato proativo,
   investigacao da insatisfacao, avaliacao de beneficios,
   fidelizacao e acompanhamento do cliente.

8. Nao prometa descontos ou beneficios sem considerar
   a viabilidade comercial.

FORMATO OBRIGATORIO:

Retorne exclusivamente um JSON valido com os campos:

{{
    "resposta": "mensagem para o time de retencao",
    "status_analise": "sucesso, erro ou pendente",
    "previsao": null,
    "probabilidade_churn": null,
    "justificativa": "explicacao do resultado"
}}

Quando utilizar uma previsao historica valida,
mantenha os valores historicos nos campos previsao
e probabilidade_churn e deixe explicito na resposta
que se trata de um resultado anterior.

Quando realizar uma nova previsao, utilize somente
os valores efetivamente retornados pela API.

Em caso de pendencia ou erro, ambos os campos
devem ser null.
"""


# ==========================================================
# 6. EXECUCAO DO SISTEMA
# ==========================================================

async def executar_sistema():

    print("\n==========================================")
    print(" TELECONNECT - AGENTE DE DECISAO DE CHURN")
    print(" EXERCICIO 14")
    print("==========================================")

    # ------------------------------------------------------
    # INICIALIZAR BANCO
    # ------------------------------------------------------

    inicializar_banco()

    # ------------------------------------------------------
    # IDENTIFICAR CLIENTE
    # ------------------------------------------------------

    cliente_id_original = input(
        "\nInforme o identificador do cliente: "
    )

    cliente_id = normalizar_cliente_id(
        cliente_id_original
    )

    if not cliente_id:

        print("[ERRO] Identificador do cliente obrigatorio.")
        return

    print(f"\nCliente identificado: {cliente_id}")

    # ------------------------------------------------------
    # CRIAR SESSAO DE CURTO PRAZO
    # ------------------------------------------------------

    sessao = SQLiteSession(
        f"{NOME_SESSAO}_{cliente_id}",
        str(DB_PATH)
    )

    try:
        # ------------------------------------------------------
        # RECUPERAR MEMORIA DE LONGO PRAZO
        # ------------------------------------------------------

        print("\nRecuperando historico do cliente...")

        interacoes = recuperar_memoria(
            cliente_id,
            limite=LIMITE_MEMORIA
        )

        contexto = formatar_contexto(interacoes)

        print("\n===== HISTORICO RECUPERADO =====")

        print(contexto)

        # ------------------------------------------------------
        # RECEBER SOLICITACAO
        # ------------------------------------------------------

        pergunta = input(
            "\nDigite a solicitacao do time de retencao: "
        ).strip()

        if not pergunta:

            print("[ERRO] A pergunta nao pode estar vazia.")
            return

        # ------------------------------------------------------
        # IDENTIFICAR INTENCAO
        # ------------------------------------------------------

        consulta_historico = pergunta_sobre_historico(
            pergunta
        )

        estrategia_retencao = solicita_estrategia_retencao(
            pergunta
        )

        interacoes_relevantes = filtrar_interacoes_relevantes(
            pergunta,
            interacoes
        )

        # O contexto historico sera utilizado quando:
        # - a pergunta mencionar explicitamente o historico; OU
        # - houver uma solicitacao de estrategia de retencao;
        # - e existirem interacoes relevantes.

        nova_previsao = solicita_nova_previsao(pergunta)

        usar_historico = (
            not nova_previsao
            and bool(interacoes_relevantes)
            and (
                consulta_historico
                or estrategia_retencao
            )
        )

        registrar_resposta = True
        falha_tecnica = False

        print("\n===== CLASSIFICACAO DA SOLICITACAO =====")

        print(f"Consulta historica: {consulta_historico}")
        print(f"Estrategia de retencao: {estrategia_retencao}")
        print(f"Nova previsao: {nova_previsao}")
        print(f"Interacoes relevantes: {len(interacoes_relevantes)}")
        print(f"Utilizar historico: {usar_historico}")

        dados_cliente = None
        erro_dados = None

        if nova_previsao:

            print("\n===== DADOS PARA NOVA PREVISAO =====")
            print("Informe os 19 atributos em um unico JSON.")

            json_bruto = input("\nCole o JSON: ").strip()

            try:

                dados_cliente = DadosCliente.model_validate(
                    json.loads(json_bruto)
                )

                print("[OK] Os 19 atributos foram validados.")

            except json.JSONDecodeError as erro:

                erro_dados = (
                    f"JSON invalido: {erro.msg} "
                    f"(linha {erro.lineno}, coluna {erro.colno})."
                )

            except ValidationError as erro:

                detalhes = "\n".join(
                    (
                        f"- {'.'.join(str(parte) for parte in item['loc'])}: "
                        f"{item['msg']}"
                    )
                    for item in erro.errors()
                )

                erro_dados = (
                    "Os dados do cliente nao atendem ao contrato "
                    "de validacao dos 19 atributos:\n"
                    f"{detalhes}"
                )

            except (TypeError, ValueError) as erro:

                erro_dados = (
                    f"Dados invalidos: {type(erro).__name__}: {erro}"
                )

            if erro_dados:
                print("\n[ERRO DE VALIDACAO]")
                print(erro_dados)

        # ------------------------------------------------------
        # VERIFICAR CONSULTA HISTORICA SEM REGISTRO
        # ------------------------------------------------------

        if (
            consulta_historico
            and not nova_previsao
            and not interacoes_relevantes
        ):

            resposta = criar_resposta_erro(
                "Nao encontrei uma analise anterior relevante "
                "para este cliente.",
                (
                    "A memoria de longo prazo nao possui registros "
                    "relacionados ao assunto solicitado."
                )
            )

            registrar_resposta = False

        elif nova_previsao and erro_dados:

            resposta = criar_resposta_pendente(
                "Nao foi possivel iniciar a previsao. "
                "Corrija os dados informados e tente novamente.",
                erro_dados
            )

            print(
                "\n[AVISO] Runner.run() nao sera executado "
                "porque os dados nao passaram pela validacao."
            )

        else:

            # --------------------------------------------------
            # SELECIONAR CONTEXTO
            # --------------------------------------------------

            if usar_historico:

                contexto_agente = formatar_contexto(
                    interacoes_relevantes
                )

                print("\n[OK] Utilizando historico relevante do cliente.")

            else:

                contexto_agente = (
                    "Nenhum historico relevante foi selecionado "
                    "para esta solicitacao. Para uma nova previsao, "
                    "os atributos obrigatorios devem ser fornecidos."
                )

                print(
                    "\n[INFO] Solicitacao sera tratada como "
                    "uma nova analise."
                )

            # --------------------------------------------------
            # PREPARAR ENTRADA
            # --------------------------------------------------

            pergunta_agente = pergunta

            if nova_previsao:

                dados_json = dados_cliente.model_dump_json()

                pergunta_agente = (
                    f"{pergunta}\n\n"
                    "DADOS DO CLIENTE VALIDADOS PELO PYDANTIC "
                    "(19 ATRIBUTOS):\n"
                    f"{dados_json}\n\n"
                    "Utilize exatamente estes dados na ferramenta "
                    "consultar_modelo_churn. Nao altere nem complete "
                    "nenhum atributo."
                )

            entrada_agente = preparar_entrada_agente(
                cliente_id,
                pergunta_agente,
                contexto_agente,
                modo_historico=usar_historico
            )

            # --------------------------------------------------
            # EXECUTAR AGENTE
            # --------------------------------------------------

            print("\nExecutando agente de decisao de churn...")

            try:

                agente = obter_agente()
                agente_execucao = agente

                if nova_previsao:
                    agente_execucao = agente.clone(
                        model_settings=ModelSettings(
                            tool_choice="required"
                        )
                    )

                resultado = await Runner.run(
                    agente_execucao,
                    input=entrada_agente,
                    session=sessao
                )

                print("\n===== RESPOSTA ORIGINAL DO AGENTE =====")

                print(resultado.final_output)

                resposta = validar_resposta(
                    resultado.final_output
                )

            except Exception as erro:

                resposta = criar_resposta_erro(
                    (
                        "Nao foi possivel concluir a analise "
                        "de churn neste momento. Verifique a "
                        "disponibilidade dos servicos e tente novamente."
                    ),
                    (
                        "Falha durante a execucao do agente: "
                        f"{type(erro).__name__}: {erro}"
                    )
                )

                falha_tecnica = True
                registrar_resposta = False

        # ------------------------------------------------------
        # EXIBIR RESULTADO
        # ------------------------------------------------------

        print("\n===== RESULTADO DA ANALISE =====")

        print(
            resposta.model_dump_json(
                indent=4
            )
        )

        # ------------------------------------------------------
        # SALVAR INTERACAO
        # ------------------------------------------------------

        if registrar_resposta:

            salvar_interacao(
                cliente_id,
                pergunta,
                resposta.model_dump_json()
            )

        elif falha_tecnica:

            print(
                "\n[AVISO] Falha tecnica: "
                "a interacao nao foi salva na memoria."
            )

        else:

            print(
                "\n[AVISO] Consulta historica sem registro "
                "relevante. Interacao nao armazenada."
            )

        # ------------------------------------------------------
        # EXIBIR ESTADO DA MEMORIA
        # ------------------------------------------------------

        total = contar_interacoes(cliente_id)

        memoria_atualizada = recuperar_memoria(
            cliente_id,
            limite=LIMITE_MEMORIA
        )

        print("\n===== ESTADO DA MEMORIA =====")

        print(f"Cliente: {cliente_id}")
        print(f"Total de interacoes: {total}")

        print(
            f"Interacoes recuperadas: "
            f"{len(memoria_atualizada)}"
        )

        print("\n===== FIM DO EXERCICIO 14 =====")

    finally:
        sessao.close()


# ==========================================================
# 7. PONTO DE ENTRADA
# ==========================================================

if __name__ == "__main__":

    asyncio.run(executar_sistema())
