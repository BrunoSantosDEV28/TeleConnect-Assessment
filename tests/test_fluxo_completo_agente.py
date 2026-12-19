import json
from types import SimpleNamespace

import pytest
from agents import SQLiteSession

from scripts import memoria
from scripts import sistema_agente_churn as sistema


@pytest.mark.anyio
async def test_fluxo_historico_executa_agente_e_persiste_resposta(
    tmp_path,
    monkeypatch,
):
    banco = tmp_path / "teleconnect_teste.db"

    # Isola tanto a memória longa quanto a sessão do Agents SDK.
    monkeypatch.setattr(memoria, "DB_PATH", banco)
    monkeypatch.setattr(sistema, "DB_PATH", banco)

    sistema.inicializar_banco()

    cliente_id = "cliente_teste_001"

    # Prepara uma análise anterior real no banco temporário.
    analise_anterior = {
        "tema": "churn",
        "status_analise": "sucesso",
        "previsao": 1,
        "probabilidade_churn": 0.82,
        "resposta": "Análise anterior indicou risco de churn.",
        "justificativa": "Registro histórico usado pelo teste.",
    }

    memoria.salvar_interacao(
        cliente_id,
        "Analisar risco de churn",
        json.dumps(analise_anterior),
    )

    pergunta = (
        "Com base no histórico de churn, "
        "recomende uma estratégia de retenção para este cliente."
    )

    entradas = iter([cliente_id, pergunta])

    monkeypatch.setattr(
        "builtins.input",
        lambda _mensagem="": next(entradas),
    )

    resposta_agente = {
        "resposta": (
            "A análise histórica indicou risco de churn. "
            "Recomenda-se contato proativo e investigação "
            "da insatisfação do cliente."
        ),
        "status_analise": "sucesso",
        "previsao": 1,
        "probabilidade_churn": 0.82,
        "justificativa": (
            "Resultado baseado na análise histórica registrada."
        ),
    }

    chamadas = {}

    class AgenteFalso:
        pass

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
        chamadas["agente"] = agente
        chamadas["input"] = input
        chamadas["session"] = session

        return SimpleNamespace(
            final_output=json.dumps(resposta_agente)
        )

    monkeypatch.setattr(
        sistema.Runner,
        "run",
        classmethod(runner_falso),
    )

    # Executa o fluxo real, mantendo apenas o modelo simulado.
    await sistema.executar_sistema()

    # 1. Confirma que o Runner foi executado.
    assert "session" in chamadas
    assert isinstance(chamadas["session"], SQLiteSession)

    # 2. Confirma que o contexto histórico chegou ao agente.
    entrada = chamadas["input"]

    assert cliente_id in entrada
    assert "0.82" in entrada
    assert "histórico" in entrada.lower()
    assert "retenção" in entrada.lower()

    # 3. Confirma que a resposta foi validada e persistida.
    historico_atualizado = memoria.recuperar_memoria(
        cliente_id,
        limite=5,
    )

    assert len(historico_atualizado) == 2

    ultima_interacao = historico_atualizado[-1]

    resposta_salva = json.loads(ultima_interacao["resposta"])

    assert resposta_salva["status_analise"] == "sucesso"
    assert resposta_salva["previsao"] == 1
    assert resposta_salva["probabilidade_churn"] == 0.82

    # 4. Confirma que o fluxo registrou a interação.
    assert memoria.contar_interacoes(cliente_id) == 2
