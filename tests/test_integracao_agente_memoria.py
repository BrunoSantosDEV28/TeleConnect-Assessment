import asyncio
import json

import pytest

from scripts import agente_api, memoria
from agents import SQLiteSession


DADOS_VALIDOS = {
    "gender": "Male",
    "SeniorCitizen": 0,
    "Partner": "Yes",
    "Dependents": "No",
    "tenure": 12,
    "PhoneService": "Yes",
    "MultipleLines": "No",
    "InternetService": "Fiber optic",
    "OnlineSecurity": "No",
    "OnlineBackup": "Yes",
    "DeviceProtection": "No",
    "TechSupport": "No",
    "StreamingTV": "Yes",
    "StreamingMovies": "No",
    "Contract": "Month-to-month",
    "PaperlessBilling": "Yes",
    "PaymentMethod": "Electronic check",
    "MonthlyCharges": 85.50,
    "TotalCharges": 1026.00,
}


def executar_ferramenta(dados):
    ferramenta = agente_api.consultar_modelo_churn
    original = ferramenta.on_invoke_tool._get_wrapped_callable()
    return original(dados)


def test_ferramenta_envia_dados_e_retorna_previsao(monkeypatch):
    dados = agente_api.DadosCliente.model_validate(DADOS_VALIDOS)

    chamada = {}

    class RespostaSimulada:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {
                "status_analise": "sucesso",
                "previsao": 1,
                "probabilidade_churn": 0.87,
            }

    def post_simulado(url, json, timeout):
        chamada["url"] = url
        chamada["json"] = json
        chamada["timeout"] = timeout
        return RespostaSimulada()

    monkeypatch.setattr(agente_api.requests, "post", post_simulado)

    resultado = json.loads(executar_ferramenta(dados))

    assert chamada["url"] == "http://127.0.0.1:8000/predict"
    assert chamada["json"] == dados.model_dump()
    assert chamada["timeout"] == 30

    assert resultado["status_analise"] == "sucesso"
    assert resultado["previsao"] == 1
    assert resultado["probabilidade_churn"] == 0.87


def test_ferramenta_trata_falha_de_conexao(monkeypatch):
    dados = agente_api.DadosCliente.model_validate(DADOS_VALIDOS)

    def falha_conexao(*args, **kwargs):
        raise agente_api.requests.exceptions.ConnectionError()

    monkeypatch.setattr(agente_api.requests, "post", falha_conexao)

    resultado = json.loads(executar_ferramenta(dados))

    assert "erro" in resultado
    assert "conectar" in resultado["erro"].lower()


def test_memoria_persiste_e_recupera_interacoes(tmp_path, monkeypatch):
    banco = tmp_path / "memoria_teste.db"

    monkeypatch.setattr(memoria, "DB_PATH", banco)

    memoria.inicializar_banco()

    memoria.salvar_interacao(
        "Cliente: Bruno",
        "Qual meu risco de churn?",
        json.dumps({
            "status_analise": "sucesso",
            "previsao": 1,
            "probabilidade_churn": 0.87,
            "tema": "churn",
        }),
    )

    registros = memoria.recuperar_memoria("bruno")

    assert len(registros) == 1
    assert registros[0]["tema"] == "churn"

    resposta = json.loads(registros[0]["resposta"])

    assert resposta["previsao"] == 1
    assert resposta["probabilidade_churn"] == 0.87
    assert memoria.contar_interacoes("bruno") == 1


def test_memoria_isola_clientes(tmp_path, monkeypatch):
    banco = tmp_path / "memoria_isolamento.db"

    monkeypatch.setattr(memoria, "DB_PATH", banco)

    memoria.inicializar_banco()

    memoria.salvar_interacao(
        "cliente_a",
        "Pergunta do cliente A",
        '{"tema": "churn"}',
    )

    memoria.salvar_interacao(
        "cliente_b",
        "Pergunta do cliente B",
        '{"tema": "retencao"}',
    )

    registros_a = memoria.recuperar_memoria("cliente_a")
    registros_b = memoria.recuperar_memoria("cliente_b")

    assert len(registros_a) == 1
    assert len(registros_b) == 1

    assert registros_a[0]["mensagem"] == "Pergunta do cliente A"
    assert registros_b[0]["mensagem"] == "Pergunta do cliente B"


def test_memoria_respeita_limite_e_ordem_cronologica(tmp_path, monkeypatch):
    banco = tmp_path / "memoria_limite.db"

    monkeypatch.setattr(memoria, "DB_PATH", banco)

    memoria.inicializar_banco()

    for numero in range(1, 8):
        memoria.salvar_interacao(
            "cliente_limite",
            f"Pergunta {numero}",
            f"Resposta {numero}",
        )

    registros = memoria.recuperar_memoria(
        "cliente_limite",
        limite=3,
    )

    assert len(registros) == 3
    assert registros[0]["mensagem"] == "Pergunta 5"
    assert registros[1]["mensagem"] == "Pergunta 6"
    assert registros[2]["mensagem"] == "Pergunta 7"


def test_sqlite_session_persiste_historico(tmp_path):
    banco = tmp_path / "sessao_teste.db"

    async def executar():
        primeira = SQLiteSession("cliente_teste", str(banco))

        await primeira.add_items([
            {
                "role": "user",
                "content": "Quero consultar meu historico.",
            }
        ])

        primeira.close()

        segunda = SQLiteSession("cliente_teste", str(banco))

        try:
            itens = await segunda.get_items()

            assert len(itens) == 1
            assert itens[0]["content"] == "Quero consultar meu historico."

        finally:
            segunda.close()

    asyncio.run(executar())


def test_sessoes_sqlite_isolam_clientes(tmp_path):
    banco = tmp_path / "sessoes_isoladas.db"

    async def executar():
        cliente_a = SQLiteSession("cliente_a", str(banco))
        cliente_b = SQLiteSession("cliente_b", str(banco))

        try:
            await cliente_a.add_items([
                {"role": "user", "content": "Historico A"}
            ])

            await cliente_b.add_items([
                {"role": "user", "content": "Historico B"}
            ])

            historico_a = await cliente_a.get_items()
            historico_b = await cliente_b.get_items()

            assert len(historico_a) == 1
            assert len(historico_b) == 1

            assert historico_a[0]["content"] == "Historico A"
            assert historico_b[0]["content"] == "Historico B"

        finally:
            cliente_a.close()
            cliente_b.close()

    asyncio.run(executar())
