
# ==========================================================
# TELECONNECT - EXERCICIO 02
# Divisao estratificada e pre-processamento heterogeneo
# ==========================================================

import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# 1. CARREGAMENTO DOS DADOS

CAMINHO_DATASET = (
    "data/WA_Fn-UseC_-Telco-Customer-Churn.csv"
)

df = pd.read_csv(CAMINHO_DATASET)

print("DIMENSOES ORIGINAIS:", df.shape)


# 2. CONVERSAO DE TOTALCHARGES

df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"],
    errors="coerce"
)

print("\nVALORES AUSENTES APOS CONVERSAO:")
print(df["TotalCharges"].isna().sum())


# 3. SEPARACAO ENTRE FEATURES E TARGET

X = df.drop(
    columns=["customerID", "Churn"]
)

y = df["Churn"].map({
    "No": 0,
    "Yes": 1
})

assert y.notna().all(), (
    "Existem valores nao reconhecidos em Churn."
)


# 4. IDENTIFICACAO DAS COLUNAS

numeric_features = X.select_dtypes(
    include=["number"]
).columns.tolist()

categorical_features = X.select_dtypes(
    exclude=["number"]
).columns.tolist()

print("\nCOLUNAS NUMERICAS:")
print(numeric_features)

print("\nCOLUNAS CATEGORICAS:")
print(categorical_features)


# 5. DIVISAO ESTRATIFICADA
# Nenhum transformador foi ajustado antes desta etapa.

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)


# 6. PIPELINE NUMERICO

numeric_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="median")
        ),
        (
            "scaler",
            StandardScaler()
        )
    ]
)


# 7. PIPELINE CATEGORICO

categorical_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="most_frequent")
        ),
        (
            "onehot",
            OneHotEncoder(
                handle_unknown="ignore"
            )
        )
    ]
)


# 8. COLUMN TRANSFORMER

preprocessor = ColumnTransformer(
    transformers=[
        (
            "num",
            numeric_transformer,
            numeric_features
        ),
        (
            "cat",
            categorical_transformer,
            categorical_features
        )
    ]
)


# 9. VALIDACAO DA DIVISAO

print("\n===== DIMENSOES =====")

print("Treino:", X_train.shape)
print("Teste:", X_test.shape)

print("\n===== DISTRIBUICAO DE CHURN =====")

print(
    "Base completa:\n",
    y.value_counts(normalize=True)
)

print(
    "\nTreino:\n",
    y_train.value_counts(normalize=True)
)

print(
    "\nTeste:\n",
    y_test.value_counts(normalize=True)
)


# 10. VALIDACAO DE AUSENCIA DE AJUSTE PREVIO

assert not hasattr(
    preprocessor,
    "transformers_"
), "O pre-processador ja foi ajustado!"

print(
    "\nVALIDACAO: pre-processador ainda nao ajustado."
)

print(
    "Nenhuma etapa de fit foi executada antes "
    "da divisao dos dados."
)


# 11. VERIFICACAO DOS DADOS AUSENTES

print("\n===== AUSENTES NO TREINO =====")
print(X_train.isna().sum())

print("\n===== AUSENTES NO TESTE =====")
print(X_test.isna().sum())


# 12. RESULTADO FINAL

print("\nEXERCICIO 02 PREPARADO COM SUCESSO!")
