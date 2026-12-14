
# ==========================================================
# TELECONNECT - EXERCICIO 03
# Pipeline de classificacao e busca de hiperparametros
# ==========================================================

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    roc_auc_score
)
from sklearn.model_selection import (
    GridSearchCV,
    StratifiedKFold,
    train_test_split
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# 1. CARREGAMENTO DOS DADOS

CAMINHO_DATASET = (
    "data/WA_Fn-UseC_-Telco-Customer-Churn.csv"
)

df = pd.read_csv(CAMINHO_DATASET)

df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"],
    errors="coerce"
)


# 2. SEPARACAO ENTRE FEATURES E TARGET

X = df.drop(
    columns=["customerID", "Churn"]
)

y = df["Churn"].map({
    "No": 0,
    "Yes": 1
})

if y.isna().any():
    raise ValueError("Existem valores invalidos na coluna Churn.")


# 3. IDENTIFICACAO DAS COLUNAS

numeric_features = X.select_dtypes(
    include=["number"]
).columns.tolist()

categorical_features = X.select_dtypes(
    exclude=["number"]
).columns.tolist()


# 4. DIVISAO ESTRATIFICADA

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)


# 5. PRE-PROCESSAMENTO NUMERICO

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


# 6. PRE-PROCESSAMENTO CATEGORICO

categorical_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(strategy="most_frequent")
        ),
        (
            "onehot",
            OneHotEncoder(handle_unknown="ignore")
        )
    ]
)


# 7. COLUMN TRANSFORMER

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


# 8. PIPELINE COMPLETO

pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        (
            "classifier",
            LogisticRegression(
                max_iter=2000,
                random_state=42
            )
        )
    ]
)


# 9. CONFIGURACAO DA VALIDACAO CRUZADA

cv = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)


# 10. ESPACO DE HIPERPARAMETROS

param_grid = {
    "classifier__C": [
        100, 10, 1, 0.1, 0.01
    ],
    "classifier__class_weight": [
        None,
        "balanced"
    ]
}


# 11. GRID SEARCH

grid_search = GridSearchCV(
    estimator=pipeline,
    param_grid=param_grid,
    scoring="f1",
    cv=cv,
    n_jobs=-1,
    verbose=1
)

print("Iniciando busca de hiperparametros...")

grid_search.fit(X_train, y_train)


# 12. MELHOR MODELO

best_pipeline = grid_search.best_estimator_

print("\n===== RESULTADO DA BUSCA =====")

print("Melhores parametros:")
print(grid_search.best_params_)

print("\nMelhor F1 medio na validacao cruzada:")
print(round(grid_search.best_score_, 4))


# 13. AVALIACAO NO CONJUNTO DE TESTE

y_pred = best_pipeline.predict(X_test)

y_prob = best_pipeline.predict_proba(X_test)[:, 1]

print("\n===== AVALIACAO NO TESTE =====")

print(
    "Acuracia:",
    round(accuracy_score(y_test, y_pred), 4)
)

print(
    "F1-score:",
    round(f1_score(y_test, y_pred), 4)
)

print(
    "ROC-AUC:",
    round(roc_auc_score(y_test, y_prob), 4)
)

print("\nRelatorio de classificacao:")
print(
    classification_report(
        y_test,
        y_pred,
        target_names=["Nao cancelou", "Cancelou"]
    )
)

print("\nMatriz de confusao:")
print(confusion_matrix(y_test, y_pred))


# 14. SALVAMENTO DO MODELO

CAMINHO_MODELO = "pipeline.joblib"

joblib.dump(
    best_pipeline,
    CAMINHO_MODELO
)

print("\nModelo salvo em:", CAMINHO_MODELO)
print("EXERCICIO 03 CONCLUIDO!")
