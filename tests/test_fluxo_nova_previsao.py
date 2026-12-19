import json
from types import SimpleNamespace

import pytest
from agents import SQLiteSession

from scripts import agente_api, memoria
from scripts import sistema_agente_churn as sistema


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


@pytest.mark.anyio
async def test_nova_previsao_executa_ferramenta_e_persiste_resultado(
    tmp_path,
    monkeypatch,
):
    banco = tmp_path / "teleconnect_nova_previsao.db"

    monkeypatch.setattr(memoria, "DB_PATH", banco)
    monkeypatch.setattr(sistema, "DB_PATH", banco)

    sistema.inicializar_banco()

    cliente_id = "cliente_nova_previsao"

    pergunta = "Faça uma nova previsão de churn para este cliente."

    entradas = iter([
        cliente_id,
        pergunta,
        json.dumps(DADOS_VALIDOS),
    ])

    monkeypatch.setattr(
        "builtins.input",
        lambda _mensagem="": next(entradas),
    )

    # Simula a resposta da API FastAPI.
    resposta_http = {
        "previsao": 1,
        "probabilidade_churn": 0.91,
    }

    chamadas_http = {}

    class RespostaHTTP:
        status_code = 200
        text = json.dumps(resposta_http)

        def raise_for_status(self):
            pass

        def json(self):
            return resposta_http

    def post_falso(url, json, timeout):
        chamadas_http["url"] = url
        chamadas_http["dados"] = json
        chamadas_http["timeout"] = timeout
        return RespostaHTTP()

    monkeypatch.setattr(
        agente_api.requests,
        "post",
        post_falso,
    )

    chamadas_runner = {}

    class AgenteFalso:
        def clone(self, *, model_settings):
            chamadas_runner["model_settings"] = model_settings
            return self

    monkeypatch.setattr(
        sistema,
        "obter_agente",
        lambda: AgenteFalso(),
    )

    async def runner_falso(
        cls,
        agente,
        *,
        input,
        session,
    ):
        chamadas_runner["input"] = input
        chamadas_runner["session"] = session
        chamadas_runner["agente"] = agente

        # Recupera os dados validados e executa a função
        # original encapsulada pela ferramenta customizada.
        ferramenta = agente_api.consultar_modelo_churn
        funcao_original = (
            ferramenta.on_invoke_tool._get_wrapped_callable()
        )

        dados = agente_api.DadosCliente.model_validate(DADOS_VALIDOS)

        retorno_ferramenta = funcao_original(dados)
        resultado_api = json.loads(retorno_ferramenta)

        assert "erro" not in resultado_api

        saida = {
            "resposta": "Nova previsão concluída com sucesso.",
            "status_analise": "sucesso",
            "previsao": resultado_api["previsao"],
            "probabilidade_churn": resultado_api[
                "probabilidade_churn"
            ],
            "justificativa": (
                "Resultado recebido da ferramenta customizada "
                "com dados validados."
            ),
        }

        return SimpleNamespace(
            final_output=json.dumps(saida)
        )

    monkeypatch.setattr(
        sistema.Runner,
        "run",
        classmethod(runner_falso),
    )

    await sistema.executar_sistema()

    # Confirma que a ferramenta foi chamada com os 19 atributos.
    assert chamadas_http["url"] == "http://127.0.0.1:8000/predict"
    assert chamadas_http["dados"] == DADOS_VALIDOS
    assert chamadas_http["timeout"] == 30

    # Confirma a configuração obrigatória de ferramenta.
    assert chamadas_runner["model_settings"].tool_choice == "required"

    # Confirma que a sessão do Agents SDK foi utilizada.
    assert isinstance(chamadas_runner["session"], SQLiteSession)

    # Confirma persistência da previsão.
    historico = memoria.recuperar_memoria(cliente_id, limite=5)

    assert len(historico) == 1

    resposta_salva = json.loads(historico[0]["resposta"])

    assert resposta_salva["status_analise"] == "sucesso"
    assert resposta_salva["previsao"] == 1
    assert resposta_salva["probabilidade_churn"] == 0.91

    assert memoria.contar_interacoes(cliente_id) == 1
