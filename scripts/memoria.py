
import asyncio
import json
import re
import sqlite3
import unicodedata
from contextlib import closing

from pathlib import Path
from datetime import datetime

from agents import Runner, SQLiteSession



# ==========================================================
# 1. CONFIGURACAO DO BANCO DE DADOS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "teleconnect_memoria.db"

LIMITE_MEMORIA = 5


# ==========================================================
# 2. NORMALIZACAO DO IDENTIFICADOR DO CLIENTE
# ==========================================================

def normalizar_cliente_id(cliente_id):

    cliente_id = str(cliente_id).strip()

    if cliente_id.lower().startswith("cliente:"):
        cliente_id = cliente_id.split(":", 1)[1].strip()

    cliente_id = re.sub(r"\s+", " ", cliente_id)

    return cliente_id.lower()


# ==========================================================
# 3. NORMALIZACAO DE TEXTO
# ==========================================================

def normalizar_texto(texto):

    texto = str(texto).lower()

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caractere
        for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )

    return texto


# ==========================================================
# 4. CRIACAO E MIGRACAO DA TABELA DE MEMORIA
# ==========================================================

def inicializar_banco():

    with closing(sqlite3.connect(DB_PATH)) as conexao:

        conexao.execute("""
            CREATE TABLE IF NOT EXISTS memoria_clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id TEXT NOT NULL,
                mensagem TEXT NOT NULL,
                resposta TEXT NOT NULL,
                tema TEXT,
                data_hora TEXT NOT NULL
            )
        """)

        conexao.execute("""
            CREATE INDEX IF NOT EXISTS idx_memoria_cliente
            ON memoria_clientes(cliente_id, id DESC)
        """)

        # Normaliza identificadores antigos sem apagar registros.

        registros = conexao.execute("""
            SELECT id, cliente_id
            FROM memoria_clientes
        """).fetchall()

        for registro_id, cliente_antigo in registros:

            cliente_novo = normalizar_cliente_id(
                cliente_antigo
            )

            if cliente_antigo != cliente_novo:

                conexao.execute("""
                    UPDATE memoria_clientes
                    SET cliente_id = ?
                    WHERE id = ?
                """, (cliente_novo, registro_id))

        conexao.commit()

    print("[OK] Banco de memoria inicializado.")
    print("[OK] Identificadores antigos verificados e normalizados.")


# ==========================================================
# 5. SALVAR INTERACAO NA MEMORIA DE LONGO PRAZO
# ==========================================================

def salvar_interacao(cliente_id, mensagem, resposta):

    cliente_id = normalizar_cliente_id(cliente_id)

    tema = "outro"

    try:

        dados = json.loads(resposta)

        if isinstance(dados, dict):
            tema = dados.get("tema", "outro")

    except (json.JSONDecodeError, TypeError):

        pass

    data_hora = datetime.now().isoformat(
        timespec="seconds"
    )

    with closing(sqlite3.connect(DB_PATH)) as conexao:

        conexao.execute("""
            INSERT INTO memoria_clientes (
                cliente_id,
                mensagem,
                resposta,
                tema,
                data_hora
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            cliente_id,
            mensagem,
            resposta,
            tema,
            data_hora
        ))

        conexao.commit()

    print("[OK] Interacao salva na memoria de longo prazo.")


# ==========================================================
# 6. RECUPERAR CONTEXTO DO CLIENTE
# ==========================================================

def recuperar_memoria(cliente_id, limite=LIMITE_MEMORIA):

    cliente_id = normalizar_cliente_id(cliente_id)

    with closing(sqlite3.connect(DB_PATH)) as conexao:

        conexao.row_factory = sqlite3.Row

        registros = conexao.execute("""
            SELECT mensagem, resposta, tema, data_hora
            FROM memoria_clientes
            WHERE cliente_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (cliente_id, limite)).fetchall()

    # Apresenta as interacoes em ordem cronologica.

    registros = list(reversed(registros))

    return [
        dict(registro)
        for registro in registros
    ]


# ==========================================================
# 7. CONTAR TODAS AS INTERACOES DO CLIENTE
# ==========================================================

def contar_interacoes(cliente_id):

    cliente_id = normalizar_cliente_id(cliente_id)

    with closing(sqlite3.connect(DB_PATH)) as conexao:

        resultado = conexao.execute("""
            SELECT COUNT(*)
            FROM memoria_clientes
            WHERE cliente_id = ?
        """, (cliente_id,)).fetchone()

    return resultado[0]


# ==========================================================
# 8. FORMATAR CONTEXTO RECUPERADO
# ==========================================================

def formatar_contexto(interacoes):

    if not interacoes:

        return "Nenhuma interacao anterior encontrada."

    contexto = []

    for item in interacoes:

        contexto.append(
            f"""
Data: {item['data_hora']}
Tema: {item['tema']}
Cliente: {item['mensagem']}
Agente: {item['resposta']}
"""
        )

    return "\n".join(contexto)


# ==========================================================
# 9. IDENTIFICAR PERGUNTAS SOBRE HISTORICO
# ==========================================================

def pergunta_sobre_historico(pergunta):

    pergunta_normalizada = normalizar_texto(pergunta)

    termos_historico = [

        "historico",
        "com base no historico",
        "baseado no historico",
        "considerando o historico",
        "historico deste cliente",
        "historico do cliente",
        "historico anterior",
        "historico de interacoes",

        "anteriormente",
        "conversa anterior",
        "conversamos antes",
        "ja conversamos",

        "analises anteriores",
        "analise anterior",
        "resultados anteriores",
        "previsao anterior",
        "risco anterior",

        "voce me explicou",
        "voce tinha explicado",
        "o que voce me disse",
        "qual foi a multa que voce me explicou",
        "na nossa ultima conversa",
        "na conversa passada",
        "como voce explicou antes",
        "o que voce explicou antes"
    ]

    return any(
        termo in pergunta_normalizada
        for termo in termos_historico
    )


# ==========================================================
# 10. IDENTIFICAR RELEVANCIA DO HISTORICO
# ==========================================================

def extrair_termos_assunto(pergunta):

    pergunta_normalizada = normalizar_texto(pergunta)

    palavras = re.findall(
        r"[a-z0-9]+",
        pergunta_normalizada
    )

    palavras_genericas = {

        "a", "o", "as", "os", "um", "uma",
        "de", "do", "da", "dos", "das",
        "que", "qual", "quais", "foi",
        "me", "voce", "eu", "meu", "minha",
        "sobre", "para", "por", "com",
        "explicou", "explicar", "disse",
        "anteriormente", "antes", "anterior",
        "conversa", "conversamos", "conversar",
        "tinha", "ja", "na", "no", "e",
        "com", "base", "deste", "dessa",
        "dessa", "deste", "uma", "este",
        "esta", "seu", "sua", "quero",
        "preciso", "pode", "ser", "dos"
    }

    return {
        palavra
        for palavra in palavras
        if palavra not in palavras_genericas
        and len(palavra) > 2
    }


# ==========================================================
# 11. IDENTIFICAR INTERACOES RELEVANTES
# ==========================================================

def filtrar_interacoes_relevantes(pergunta, interacoes):

    if not interacoes:
        return []

    termos_assunto = extrair_termos_assunto(pergunta)

    termos_churn = {
        "churn",
        "cancelamento",
        "cancelar",
        "retencao",
        "risco",
        "previsao",
        "probabilidade",
        "cliente",
        "contrato",
        "fidelizacao"
    }

    consulta_churn = bool(
        termos_assunto.intersection(termos_churn)
    )

    relevantes = []

    for item in interacoes:

        texto_historico = normalizar_texto(
            f"""
            {item['mensagem']}
            {item['resposta']}
            {item['tema']}
            """
        )

        palavras_historico = set(
            re.findall(r"[a-z0-9]+", texto_historico)
        )

        if consulta_churn:

            if palavras_historico.intersection(termos_churn):
                relevantes.append(item)

        elif not termos_assunto:

            relevantes.append(item)

        elif termos_assunto.intersection(palavras_historico):

            relevantes.append(item)

    if not relevantes:
        return []

    # Para consultas de churn, prioriza previsoes
    # que foram efetivamente calculadas com sucesso.

    if consulta_churn:

        interacoes_sucesso = []

        for item in relevantes:

            try:

                dados = json.loads(item["resposta"])

                if (
                    isinstance(dados, dict)
                    and dados.get("status_analise") == "sucesso"
                    and dados.get("previsao") is not None
                    and dados.get("probabilidade_churn") is not None
                ):

                    interacoes_sucesso.append(item)

            except (json.JSONDecodeError, TypeError):

                continue

        if interacoes_sucesso:
            return interacoes_sucesso

    return relevantes


# ==========================================================
# 12. EXECUCAO DO AGENTE COM MEMORIA
# ==========================================================

async def main():

    inicializar_banco()

    print("\n===== EXERCICIO 13 - TELECONNECT =====")

    # Identificacao do cliente.

    cliente_id_original = input(
        "\nInforme o identificador do cliente: "
    )

    cliente_id = normalizar_cliente_id(
        cliente_id_original
    )

    if not cliente_id:

        print("[ERRO] O identificador do cliente e obrigatorio.")
        return

    print(f"\nCliente identificado: {cliente_id}")

    # ------------------------------------------------------
    # SESSAO DE MEMORIA DE CURTO PRAZO
    # ------------------------------------------------------

    sessao = SQLiteSession(
        f"teleconnect_exercicio_09_{cliente_id}",
        str(DB_PATH)
    )

    # ------------------------------------------------------
    # RECUPERAR MEMORIA DE LONGO PRAZO
    # ------------------------------------------------------

    print("\nRecuperando memoria anterior...")

    interacoes = recuperar_memoria(cliente_id)

    contexto = formatar_contexto(interacoes)

    print("\n===== CONTEXTO RECUPERADO =====")
    print(contexto)

    # ------------------------------------------------------
    # RECEBER NOVA PERGUNTA
    # ------------------------------------------------------

    print("\n===== NOVA CONSULTA =====")

    pergunta = input(
        "\nDigite a pergunta do cliente: "
    ).strip()

    if not pergunta:

        print("[ERRO] A pergunta nao pode estar vazia.")
        return

    # ------------------------------------------------------
    # IDENTIFICAR CONSULTA SOBRE HISTORICO
    # ------------------------------------------------------

    consulta_historico = pergunta_sobre_historico(
        pergunta
    )

    interacoes_relevantes = filtrar_interacoes_relevantes(
        pergunta,
        interacoes
    )

    # ------------------------------------------------------
    # VERIFICAR HISTORICO
    # ------------------------------------------------------

    if consulta_historico and not interacoes_relevantes:

        resposta = json.dumps({

            "resposta": (
                "Nao encontrei uma interacao anterior relevante "
                "para este cliente."
            ),

            "tema": "historico_inexistente",

            "justificativa": (
                "A memoria de longo prazo nao possui registros "
                "relacionados ao assunto solicitado."
            )

        }, ensure_ascii=False)

        registrar_resposta = False

        print(
            "\n[AVISO] Nao existe historico anterior relevante "
            "para esta consulta."
        )

    else:

        # --------------------------------------------------
        # SELECIONAR CONTEXTO
        # --------------------------------------------------

        if consulta_historico:

            contexto_agente = formatar_contexto(
                interacoes_relevantes
            )

        else:

            contexto_agente = contexto

        # --------------------------------------------------
        # MONTAR INSTRUCOES DE MEMORIA
        # --------------------------------------------------

        entrada_agente = f"""
CONTEXTO DE INTERACOES ANTERIORES DO CLIENTE:

{contexto_agente}

REGRAS OBRIGATORIAS DE MEMORIA:

1. O historico apresentado pertence exclusivamente ao cliente identificado.
2. Utilize as interacoes recuperadas quando forem relevantes.
3. Nunca invente informacoes ou conversas anteriores.
4. Diferencie informacoes historicas de novas orientacoes.
5. Nunca utilize informacoes de outros clientes.
6. O contexto recuperado e a fonte de referencia para afirmacoes historicas.
7. Quando houver uma previsao anterior com status_analise igual a sucesso,
   utilize os valores efetivamente registrados.
8. Uma previsao anterior valida pode ser utilizada para explicar o risco
   de churn sem solicitar novamente os 19 atributos.
9. Nao invente uma nova previsao nem altere a probabilidade registrada.
10. Somente solicite os 19 atributos quando uma NOVA previsao for necessaria.
11. Se a pergunta solicitar uma estrategia de retencao, utilize os resultados
    anteriores relevantes para formular recomendacoes.
12. Nao apresente hipoteses sobre o comportamento do cliente como fatos comprovados.
13. Informe quando os dados historicos forem insuficientes para determinada conclusao.

NOVA PERGUNTA DO CLIENTE:

{pergunta}
"""

        # --------------------------------------------------
        # EXECUTAR AGENTE
        # --------------------------------------------------

        print("\nExecutando agente com memoria...")

        # Mantem o comportamento do exercicio e cria o agente
        # somente quando a execucao com LLM for realmente necessaria.
        from scripts.agente_api import obter_agente

        agente_exercicio = obter_agente()

        resultado = await Runner.run(
            agente_exercicio,
            input=entrada_agente,
            session=sessao
        )

        resposta = resultado.final_output

        registrar_resposta = True

    # ------------------------------------------------------
    # EXIBIR RESPOSTA
    # ------------------------------------------------------

    print("\n===== RESPOSTA DO AGENTE =====")
    print(resposta)

    # ------------------------------------------------------
    # SALVAR INTERACAO
    # ------------------------------------------------------

    if registrar_resposta:

        salvar_interacao(
            cliente_id,
            pergunta,
            resposta
        )

    else:

        print(
            "\n[AVISO] Consulta sem historico relevante. "
            "Resposta nao registrada."
        )

    # ------------------------------------------------------
    # EXIBIR ESTADO DA MEMORIA
    # ------------------------------------------------------

    print("\n===== MEMORIA ATUALIZADA =====")

    total = contar_interacoes(cliente_id)

    atualizadas = recuperar_memoria(cliente_id)

    print(
        f"Total de interacoes armazenadas: {total}"
    )

    print(
        f"Interacoes recuperadas para contexto: {len(atualizadas)}"
    )

    print("\n===== FIM DO EXERCICIO 13 =====")


# ==========================================================
# 13. PONTO DE ENTRADA
# ==========================================================

if __name__ == "__main__":

    asyncio.run(main())
