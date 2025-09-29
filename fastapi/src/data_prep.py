import pandas as pd
import numpy as np
from rapidfuzz.distance import Levenshtein
# from schema_mapping import map_columns
# from train import train_model

# --------- Schema mapping ---------
schema_dict = {
    "category": ["productcategory","productcategoryname","productcategorytype","category"],
    "date": ["date","day","time","orderdate"],
    "quantity_sales": ["ยอดขาย","qtysold","quantitysold","จำนวน","จำนวนขาย","sold","sales","จํานวนขาย",
                       "productsales","quantitysales","qtysales","salesamount","soldamount"],
    "product_id": ["รหัสสินค้า","itemcode","sku","product","productid"],
    "price_each": ["ราคารวม","costeach","priceamount","pricetotal","priceeach","costtotal"],
    "quantity_ordered": ["quantityordered"],
    "order_id": ["orderid"]
}


def normalize_string(s: str):
    return s.lower().replace(" ", "").replace("_", "").replace("-", "")

def normalized_distance(a, b):
    a_norm = normalize_string(a)
    b_norm = normalize_string(b)
    dist = Levenshtein.distance(a_norm, b_norm)
    return dist / max(len(a_norm), len(b_norm))

def find_best_match(input_str, threshold=0.4):
    best_schema, best_word, min_dist = None, None, float('inf')
    for schema, synonyms in schema_dict.items():
        for word in synonyms:
            dist = normalized_distance(input_str, word)
            if dist < min_dist:
                min_dist, best_schema, best_word = dist, schema, word
    return best_schema if min_dist <= threshold else None

# --------- Data prep ---------
def prepare_weekly_data(df, mode="train"):
    COL_PRODUCT, COL_DATE = "product_id", "date"
    COL_QTY_SALES, COL_QTY_ORDERED = "quantity_sales", "quantity_ordered"

    df = df.copy()

    # ✅ รองรับหลาย format วันที่
    df[COL_DATE] = pd.to_datetime(
        df[COL_DATE], 
        format="mixed",     # ให้ pandas เดา format เอง
        dayfirst=True,      # ถ้าเป็น "07-06-2019" → แปลว่า 7 มิ.ย. ไม่ใช่ 6 ก.ค.
        errors="coerce"     # ถ้าแปลงไม่ได้จะกลายเป็น NaT
    )

    # --- ส่วนที่เหลือเหมือนเดิม ---
    df["week_start"] = df[COL_DATE] - pd.to_timedelta(df[COL_DATE].dt.weekday, unit="d")
    df["week_start"] = df["week_start"].dt.normalize()

    weekly = df.groupby([COL_PRODUCT, "week_start"], as_index=False).agg(
        weekly_quantity_sales=(COL_QTY_SALES, "sum"),
        weekly_quantity_ordered=(COL_QTY_ORDERED, "sum")
    )

    global_weeks = pd.date_range(weekly["week_start"].min(), weekly["week_start"].max(), freq="W-MON")
    all_idx = pd.MultiIndex.from_product(
        [weekly[COL_PRODUCT].unique(), global_weeks],
        names=[COL_PRODUCT, "week_start"]
    ).to_frame(index=False)

    weekly_full = (
        all_idx.merge(weekly, on=[COL_PRODUCT, "week_start"], how="left")
        .sort_values([COL_PRODUCT, "week_start"])
        .fillna({"weekly_quantity_sales": 0, "weekly_quantity_ordered": 0})
        .reset_index(drop=True)
    )

    g = weekly_full.groupby(COL_PRODUCT, group_keys=False)
    weekly_full["lag1_sales"] = g["weekly_quantity_sales"].shift(1)
    weekly_full["lag2_sales"] = g["weekly_quantity_sales"].shift(2)
    weekly_full["lag3_sales"] = g["weekly_quantity_sales"].shift(3)

    weekly_full["lag1_ordered"] = g["weekly_quantity_ordered"].shift(1)
    weekly_full["lag2_ordered"] = g["weekly_quantity_ordered"].shift(2)
    weekly_full["lag3_ordered"] = g["weekly_quantity_ordered"].shift(3)

    weekly_full["ma4_sales"] = g["weekly_quantity_sales"].transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
    weekly_full["ma8_sales"] = g["weekly_quantity_sales"].transform(lambda s: s.shift(1).rolling(8, min_periods=1).mean())
    weekly_full["std4_sales"] = g["weekly_quantity_sales"].transform(lambda s: s.shift(1).rolling(4, min_periods=2).std())

    weekly_full["target_order_next_week"] = g["weekly_quantity_ordered"].shift(-1)
    weekly_full["month"] = weekly_full["week_start"].dt.month
    weekly_full["weekofyear"] = weekly_full["week_start"].dt.isocalendar().week.astype(int)
    weekly_full["target_order_log1p"] = np.log1p(weekly_full["target_order_next_week"])

    if mode == "train":
        

        feature_cols = [
            "lag1_sales","lag2_sales","lag3_sales",
            "lag1_ordered","lag2_ordered","lag3_ordered",
            "ma4_sales","ma8_sales","std4_sales",
            "month","weekofyear"
        ]
        model_df = weekly_full.dropna(subset=feature_cols + ["target_order_next_week","target_order_log1p"]).copy()
        model_df["week_end"] = model_df["week_start"] + pd.Timedelta(days=6)
        model_df["predict_at"] = model_df["week_start"] + pd.Timedelta(days=7)
        # print(model_df["weekofyear"].tail(600))

    elif mode == "predict":
        feature_cols = [
            "lag1_sales","lag2_sales","lag3_sales",
            "lag1_ordered","lag2_ordered","lag3_ordered",
            "ma4_sales","ma8_sales","std4_sales",
            "month","weekofyear"
        ]
        weekly_full = weekly_full.dropna(subset=feature_cols).copy()
        latest_week = weekly_full["week_start"].max()
        model_df = weekly_full[weekly_full["week_start"] == latest_week].reset_index(drop=True)
        model_df["week_end"] = model_df["week_start"] + pd.Timedelta(days=6)
        model_df["predict_at"] = model_df["week_start"] + pd.Timedelta(days=7)

    return weekly_full, model_df

    COL_PRODUCT, COL_DATE = "product_id", "date"
    COL_QTY_SALES, COL_QTY_ORDERED = "quantity_sales", "quantity_ordered"

    df = df.copy()
    df[COL_DATE] = pd.to_datetime(df[COL_DATE])
    df["week_start"] = df[COL_DATE] - pd.to_timedelta(df[COL_DATE].dt.weekday, unit="d")
    df["week_start"] = df["week_start"].dt.normalize()

    weekly = df.groupby([COL_PRODUCT, "week_start"], as_index=False).agg(
        weekly_quantity_sales=(COL_QTY_SALES, "sum"),
        weekly_quantity_ordered=(COL_QTY_ORDERED, "sum")
    )

    global_weeks = pd.date_range(weekly["week_start"].min(), weekly["week_start"].max(), freq="W-MON")
    all_idx = pd.MultiIndex.from_product(
        [weekly[COL_PRODUCT].unique(), global_weeks],
        names=[COL_PRODUCT, "week_start"]
    ).to_frame(index=False)

    weekly_full = (
        all_idx.merge(weekly, on=[COL_PRODUCT, "week_start"], how="left")
        .sort_values([COL_PRODUCT, "week_start"])
        .fillna({"weekly_quantity_sales": 0, "weekly_quantity_ordered": 0})
        .reset_index(drop=True)
    )

    g = weekly_full.groupby(COL_PRODUCT, group_keys=False)
    weekly_full["lag1_sales"] = g["weekly_quantity_sales"].shift(1)
    weekly_full["lag2_sales"] = g["weekly_quantity_sales"].shift(2)
    weekly_full["lag3_sales"] = g["weekly_quantity_sales"].shift(3)

    weekly_full["lag1_ordered"] = g["weekly_quantity_ordered"].shift(1)
    weekly_full["lag2_ordered"] = g["weekly_quantity_ordered"].shift(2)
    weekly_full["lag3_ordered"] = g["weekly_quantity_ordered"].shift(3)

    weekly_full["ma4_sales"] = g["weekly_quantity_sales"].transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
    weekly_full["ma8_sales"] = g["weekly_quantity_sales"].transform(lambda s: s.shift(1).rolling(8, min_periods=1).mean())
    weekly_full["std4_sales"] = g["weekly_quantity_sales"].transform(lambda s: s.shift(1).rolling(4, min_periods=2).std())

    weekly_full["target_order_next_week"] = g["weekly_quantity_ordered"].shift(-1)
    weekly_full["month"] = weekly_full["week_start"].dt.month
    weekly_full["weekofyear"] = weekly_full["week_start"].dt.isocalendar().week.astype(int)
    weekly_full["target_order_log1p"] = np.log1p(weekly_full["target_order_next_week"])

    if mode == "train":
        # ✅ สร้าง target ตอนเทรน
        weekly_full["target_order_next_week"] = g["weekly_quantity_ordered"].shift(-1)
        weekly_full["target_order_log1p"] = np.log1p(weekly_full["target_order_next_week"])

        feature_cols = [
            "lag1_sales","lag2_sales","lag3_sales",
            "lag1_ordered","lag2_ordered","lag3_ordered",
            "ma4_sales","ma8_sales","std4_sales",
            "month","weekofyear"
        ]
        model_df = weekly_full.dropna(subset=feature_cols + ["target_order_next_week","target_order_log1p"]).copy()

    elif mode == "predict":
        # ✅ ไม่สร้าง target ตอน predict → เอาเฉพาะสัปดาห์ล่าสุดทั้งหมด
        feature_cols = [
            "lag1_sales","lag2_sales","lag3_sales",
            "lag1_ordered","lag2_ordered","lag3_ordered",
            "ma4_sales","ma8_sales","std4_sales",
            "month","weekofyear"
        ]
        
        weekly_full = weekly_full.dropna(subset=feature_cols).copy()
        # print(weekly_full.tail(50))
        # หาวันที่สัปดาห์ล่าสุด
        latest_week = weekly_full["week_start"].max()

        # เลือกทุก product ที่อยู่ในสัปดาห์ล่าสุด
        model_df = weekly_full[weekly_full["week_start"] == latest_week].reset_index(drop=True)

    return weekly_full, model_df


# df = pd.read_csv("../data/Sales Data Analysis.csv")
# df = map_columns(df)
# weekly_full, model_df = prepare_weekly_data(df)
# print(model_df.columns.tolist(), "model df")
# metrics, _ = train_model(model_df)
