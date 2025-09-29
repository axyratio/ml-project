# ====== BASELINE FORECASTING (with data_prep) ======
import os, json
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from src.schema_mapping import map_columns
from src.data_prep import prepare_weekly_data   # ✅ ใช้ฟังก์ชันเตรียมข้อมูลที่คุณทำไว้

# ---------- LOAD RAW DATA ----------
RAW_FILE = "data/Sales Data Analysis.csv"   # <- ใส่ไฟล์ raw ของคุณ
df = pd.read_csv(RAW_FILE)

# เตรียม weekly dataset
df = map_columns(df)
weekly_full, model_df = prepare_weekly_data(df)

COL_PRODUCT, DATE_COL, TARGET_RAW = "product_id", "week_start", "target_order_next_week"
HOLDOUT_WEEKS = 8

# ---------- SPLIT TRAIN/TEST ----------
unique_weeks = np.sort(model_df[DATE_COL].unique())
cutoff = unique_weeks[-HOLDOUT_WEEKS]

train_df = model_df[model_df[DATE_COL] < cutoff].copy()
test_df  = model_df[model_df[DATE_COL] >= cutoff].copy()

y_test = test_df[TARGET_RAW].values

# ---------- METRIC HELPERS ----------
def mape(y_true, y_pred):
    eps = 1e-9
    return float(np.mean(np.abs((y_true - y_pred) / np.maximum(np.abs(y_true), eps))) * 100)

def wape(y_true, y_pred):
    return float(np.sum(np.abs(y_true - y_pred)) / (np.sum(np.abs(y_true)) + 1e-9) * 100)

def evaluate(y_true, y_pred):
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "MAPE_percent": mape(y_true, y_pred),
        "WAPE_percent": wape(y_true, y_pred),
        "Bias": float(np.mean(y_pred - y_true)),
        "R2": float(r2_score(y_true, y_pred))
    }

# ---------- BASELINES ----------
results = {}

# 1) Naive
test_df["pred_naive"] = test_df.groupby(COL_PRODUCT)[TARGET_RAW].shift(1)
results["Naive"] = evaluate(test_df[TARGET_RAW], test_df["pred_naive"].fillna(0))

# 2) Seasonal Naive (52 สัปดาห์)
test_df["pred_seasonal_naive"] = test_df.groupby(COL_PRODUCT)[TARGET_RAW].shift(52)
results["SeasonalNaive"] = evaluate(test_df[TARGET_RAW], test_df["pred_seasonal_naive"].fillna(test_df["pred_naive"]))

# 3) Mean
mean_per_product = train_df.groupby(COL_PRODUCT)[TARGET_RAW].mean()
test_df["pred_mean"] = test_df[COL_PRODUCT].map(mean_per_product)
results["Mean"] = evaluate(test_df[TARGET_RAW], test_df["pred_mean"])

# 4) Median
median_per_product = train_df.groupby(COL_PRODUCT)[TARGET_RAW].median()
test_df["pred_median"] = test_df[COL_PRODUCT].map(median_per_product)
results["Median"] = evaluate(test_df[TARGET_RAW], test_df["pred_median"])

# ---------- SAVE RESULTS ----------
os.makedirs("artifacts", exist_ok=True)
with open("artifacts/baseline_metrics.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print("Baseline metrics saved -> artifacts/baseline_metrics.json")
print(json.dumps(results, indent=2))
