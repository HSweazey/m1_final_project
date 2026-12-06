"""The five price models the app lets users pick from, fit on the final data.

Every model is rebuilt here with the same settings as its notebook, then fit
on the training shows of the shared split from 09 and scored once on the test
shows. Fitting takes a couple of seconds, so the app does it at start-up
instead of loading saved .joblib files (saved files break when someone's
scikit-learn version differs).

    Model            Notebook            Settings
    Linear (OLS)     11_linear           one-hot (drop first), standardized
    Lasso            10B_enet_selected    alpha 0.001
    Ridge            10B_enet_selected    alpha 0.003
    Elastic net      10B_enet_selected    l1_ratio 0.75, alpha 0.001
    KNN regression   12_knn              Gower distance, w_cat 0.1, k 25

Data: app_data/model_table_selected.csv, a copy of data/model_table_selected.csv
(rebuild with build_app_data.py). Run this file to print the scores and check
them against the notebooks:

    python app2/price_models.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import ElasticNet, LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import cross_validate
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, StandardScaler

DATA_FILE = Path(__file__).resolve().parent / "app_data" / "model_table_selected.csv"

ID_COLS = ["event_id", "name", "artist_key", "artist_name", "venue_key", "venue",
           "city", "state", "start_local", "price_median"]
TARGET = "log_price"
CATEGORICAL = ["genre", "region", "weekday", "time_of_day", "month"]
BINARY = ["is_weekend", "is_vegas", "on_tour", "sg_unmatched"]

DEFAULT_MODEL = "KNN regression"
MODEL_NAMES = ["KNN regression", "Linear (OLS)", "Lasso", "Ridge", "Elastic net"]
MODEL_NOTES = {
    "KNN regression": "Averages the 25 most similar training shows (Gower distance, 12_knn)",
    "Linear (OLS)": "One straight-line effect per feature (11_linear)",
    "Lasso": "Linear, with a penalty that can drop features (alpha 0.001, 10B_enet_selected)",
    "Ridge": "Linear, with a penalty that shrinks every coefficient (alpha 0.003, 10B_enet_selected)",
    "Elastic net": "Mix of lasso and ridge (l1_ratio 0.75, alpha 0.001, 10B_enet_selected)",
}

# ---------------------------------------------------------------------------
# Data
data = pd.read_csv(DATA_FILE)
FEATURES = [c for c in data.columns if c not in ID_COLS + [TARGET, "split", "fold"]]
CAT_COLS = [c for c in FEATURES if c in CATEGORICAL]
NUM_COLS = [c for c in FEATURES if c not in CAT_COLS]

train = data[data["split"] == "train"].reset_index(drop=True)
test = data[data["split"] == "test"].reset_index(drop=True)
X_train, y_train = train[FEATURES], train[TARGET]
X_test, y_test = test[FEATURES], test[TARGET]
CV_FOLDS = [(np.where(train["fold"] != k)[0], np.where(train["fold"] == k)[0])
            for k in range(1, 6)]


# ---------------------------------------------------------------------------
# Models, built the same way as in the notebooks
def linear_prep(drop_first):
    """Impute + standardize numeric columns, one-hot encode categories."""
    return ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                              StandardScaler()), NUM_COLS),
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=50,
                              drop="first" if drop_first else None), CAT_COLS),
    ])


def gower_knn(k=25, w_cat=0.1):
    """KNN with Gower distance, as in 12_knn: Manhattan distance on numeric
    columns scaled to 0-1 and one-hot columns times 0.5. Categorical and
    yes/no features get weight w_cat (transformer_weights does the multiplying)."""
    parts, weights = [], {}
    for f in FEATURES:
        if f in CATEGORICAL:
            parts.append((f, OneHotEncoder(sparse_output=False, handle_unknown="ignore"), [f]))
            weights[f] = 0.5 * w_cat
        else:
            parts.append((f, MinMaxScaler(), [f]))
            weights[f] = w_cat if f in BINARY else 1.0
    return Pipeline([
        ("gower", ColumnTransformer(parts, transformer_weights=weights)),
        ("model", KNeighborsRegressor(n_neighbors=k, metric="manhattan")),
    ])


def penalized(alpha, l1_ratio):
    return Pipeline([("prep", linear_prep(drop_first=False)),
                     ("model", ElasticNet(alpha=alpha, l1_ratio=l1_ratio, max_iter=5000))])


def build_models():
    return {
        "KNN regression": gower_knn(k=25, w_cat=0.1),
        "Linear (OLS)": make_pipeline(linear_prep(drop_first=True), LinearRegression()),
        "Lasso": penalized(alpha=0.001, l1_ratio=1.0),
        "Ridge": penalized(alpha=0.003, l1_ratio=0.0),
        "Elastic net": penalized(alpha=0.001, l1_ratio=0.75),
    }


MODELS = {name: m.fit(X_train, y_train) for name, m in build_models().items()}


# ---------------------------------------------------------------------------
# Scores (test set scored once; CV on the saved artist-grouped folds)
def _scores():
    rows = []
    base = np.full(len(y_test), y_train.mean())
    rows.append({"Model": "Baseline (predict the average)",
                 "CV RMSE (log)": np.nan,
                 "Test RMSE (log)": root_mean_squared_error(y_test, base),
                 "Test R²": r2_score(y_test, base),
                 "Test MAE ($)": mean_absolute_error(test["price_median"], np.exp(base))})
    for name, model in MODELS.items():
        cv = cross_validate(build_models()[name], X_train, y_train, cv=CV_FOLDS,
                            scoring="neg_root_mean_squared_error")
        pred = model.predict(X_test)
        rows.append({"Model": name,
                     "CV RMSE (log)": -cv["test_score"].mean(),
                     "Test RMSE (log)": root_mean_squared_error(y_test, pred),
                     "Test R²": r2_score(y_test, pred),
                     "Test MAE ($)": mean_absolute_error(test["price_median"], np.exp(pred))})
    return pd.DataFrame(rows)


SCORES = _scores()
TEST_LOG_RMSE = SCORES.set_index("Model")["Test RMSE (log)"].to_dict()

# Test-set predictions for every model (Over/Underpriced page)
TEST_PREDICTIONS = test[["event_id", "name", "venue", "city", "state", "price_median"]].copy()
for name, model in MODELS.items():
    TEST_PREDICTIONS[name] = np.exp(model.predict(X_test))


def predict(model_name, rows):
    """Typical price in dollars for one or more shows (a DataFrame with FEATURES)."""
    model = MODELS.get(model_name, MODELS[DEFAULT_MODEL])
    return np.exp(model.predict(rows[FEATURES]))


if __name__ == "__main__":
    print(f"{len(train):,} train / {len(test):,} test shows, features: {FEATURES}")
    print(SCORES.round(4).to_string(index=False))
