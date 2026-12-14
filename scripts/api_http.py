
import joblib
import pandas as pd

from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal


# ==========================================================
# 1. CONFIGURACAO DA API
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
CAMINHO_MODELO = BASE_DIR / "pipeline.joblib"

app = FastAPI(
    title="TeleConnect - API de Previsao de Churn",
    description="API HTTP para previsao de cancelamento de clientes.",
    version="1.0.0"
)


# ==========================================================
# 2. CARREGAMENTO DO MODELO
# ==========================================================

try:
    modelo = joblib.load(CAMINHO_MODELO)
    print("[OK] Modelo de Machine Learning carregado.")

except Exception as erro:
    raise RuntimeError(
        f"Erro ao carregar o modelo: {erro}"
    )


# ==========================================================
# 3. MODELO DE ENTRADA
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
    ]

    TechSupport: Literal[
        "Yes", "No", "No internet service"
    ]

    StreamingTV: Literal[
        "Yes", "No", "No internet service"
    ]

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

    class Config:
        extra = "forbid"


# ==========================================================
# 4. ENDPOINT DE SAUDE
# ==========================================================

@app.get("/health")
def verificar_saude():

    return {
        "status": "online",
        "modelo_carregado": modelo is not None,
        "servico": "TeleConnect Churn API"
    }


# ==========================================================
# 5. ENDPOINT DE PREVISAO
# ==========================================================

@app.post("/predict")
def prever_churn(dados: DadosCliente):

    try:
        dados_cliente = pd.DataFrame(
            [dados.model_dump()]
        )

        # Mantém a ordem original das features
        dados_cliente = dados_cliente[
            modelo.feature_names_in_
        ]

        previsao = int(
            modelo.predict(dados_cliente)[0]
        )

        probabilidades = modelo.predict_proba(
            dados_cliente
        )[0]

        indice_churn = list(modelo.classes_).index(1)

        probabilidade_churn = float(
            probabilidades[indice_churn]
        )

        resultado = (
            "Cliente com risco de churn"
            if previsao == 1
            else "Cliente sem indicacao de churn"
        )

        return {
            "previsao": previsao,
            "resultado": resultado,
            "probabilidade_churn": round(
                probabilidade_churn, 4
            ),
            "probabilidade_percentual": round(
                probabilidade_churn * 100, 2
            )
        }

    except Exception as erro:

        raise HTTPException(
            status_code=500,
            detail=f"Erro durante a previsao: {str(erro)}"
        )