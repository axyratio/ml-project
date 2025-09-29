import os, json, joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from src.utils import wape, mape

def train_model(model_df, holdout_weeks=8, model_path="models/model_orders.joblib"):
    COL_PRODUCT, DATE_COL = "product_id", "week_start"
    TARGET_RAW, TARGET_LOG = "target_order_next_week", "target_order_log1p"

    numeric_features = [
        "lag1_sales","lag2_sales","lag3_sales",
        "lag1_ordered","lag2_ordered","lag3_ordered",
        "ma4_sales","ma8_sales","std4_sales",
        "month","weekofyear"
    ]
    categorical_features = [COL_PRODUCT]

    unique_weeks = np.sort(model_df[DATE_COL].unique())
    cutoff = unique_weeks[-holdout_weeks]

    train_df = model_df[model_df[DATE_COL] < cutoff].copy()
    test_df = model_df[model_df[DATE_COL] >= cutoff].copy()

    X_train, y_train = train_df[categorical_features+numeric_features], train_df[TARGET_LOG]
    X_test, y_test_raw = test_df[categorical_features+numeric_features], test_df[TARGET_RAW]

    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features),
        ("num", "passthrough", numeric_features)
    ])

    model = HistGradientBoostingRegressor(max_iter=500, learning_rate=0.06, random_state=42)
    pipe = Pipeline([("pre", pre), ("model", model)])
    pipe.fit(X_train, y_train)

    pred_raw = np.expm1(pipe.predict(X_test))

    mae = mean_absolute_error(y_test_raw, pred_raw)
    rmse = np.sqrt(mean_squared_error(y_test_raw, pred_raw))
    metrics = {
        "MAE": float(mae),
        "RMSE": float(rmse),
        "MAPE_percent": mape(y_test_raw, pred_raw),
        "WAPE_percent": wape(y_test_raw, pred_raw),
        "Bias": float(np.mean(pred_raw - y_test_raw)),
        "R2": float(r2_score(y_test_raw, pred_raw))
    }

    os.makedirs("models", exist_ok=True)
    joblib.dump(pipe, model_path)

    return metrics, pipe
