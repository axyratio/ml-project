import datetime
import os
from typing import List, Union
from fastapi import Body, FastAPI, Request, UploadFile, File
from fastapi.responses import HTMLResponse
import pandas as pd
from fastapi.templating import Jinja2Templates

from pydantic import BaseModel


from src.data_prep import prepare_weekly_data
from src.train import train_model
from src.predict import load_model, predict
from src.schema_mapping import map_columns   # ✅ ใช้ mapping

app = FastAPI()

templates = Jinja2Templates(directory="src/templates")

DATA_FILE = "./data/sales_in_quantity.csv"
# DATA_FILE = "./data/Sales Data Analysis.csv"



# db_config = {
#     "host": "db",              # ถ้าใช้ Docker network
#     "user": "user",
#     "password": "root",
#     "database": "forecastdb"
# }

# db_config = {
#     "host": "127.0.0.1",   # หรือ "localhost"
#     "port": 3306,          # ถ้า map port ออกมาคนละเลข เช่น 3307 ก็ใส่ตรงนี้
#     "user": "root",        # username ที่ตั้งไว้
#     "password": "root",  # password ที่ตั้งไว้
#     "database": "forecastdb"
# }

# class Record(BaseModel):
#     date: str
#     product_id: str
#     quantity_sales: int
#     quantity_ordered: int
@app.get("/", response_class=HTMLResponse)
async def form_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request})

@app.post("/upload_csv")
async def upload_csv(request: Request, file: UploadFile = File(...)):
    # อ่านไฟล์ใหม่
    df_new = pd.read_csv(file.file)

    # ถ้ามีไฟล์เก่าอยู่แล้ว โหลดมารวม
    if os.path.isfile(DATA_FILE):
        df_old = pd.read_csv(DATA_FILE)

        # หา column ที่ชื่อเหมือนกัน
        common_cols = df_old.columns.intersection(df_new.columns)

        # รวมเฉพาะ column ที่เหมือนกัน
        df_combined = pd.concat([df_old[common_cols], df_new[common_cols]], ignore_index=True)
    else:
        df_combined = df_new

    # บันทึกกลับไปที่ records.csv
    df_combined.to_csv(DATA_FILE, index=False)

    return templates.TemplateResponse(
        "success.html",
        {"request": request, "rows": len(df_new), "total": len(df_combined)}
    )

@app.post("/train")
async def train_endpoint():
    if not os.path.isfile(DATA_FILE):
        return {"error": "DATA_FILE not found. Please upload CSV first."}

    df = pd.read_csv(DATA_FILE)
    df = map_columns(df)

    weekly_full, model_df = prepare_weekly_data(df)
    metrics, _ = train_model(model_df, holdout_weeks=8)
    print("เทรนโมเดลเสร็จแล้ว")

    return {"status": "trained", "metrics": metrics}


# ------------------ Prediction ------------------
@app.post("/predict")
async def predict_endpoint():
    if not os.path.isfile(DATA_FILE):
        return {"error": "DATA_FILE not found. Please upload CSV first."}

    df = pd.read_csv(DATA_FILE)
    df = map_columns(df)

    if "date" not in df.columns:
        return {"error": "CSV missing date column (cannot map to schema)"}

    weekly_full, model_df = prepare_weekly_data(df, mode="predict")
    
    model = load_model()

    X = model_df.drop(columns=["target_order_next_week","target_order_log1p"], errors="ignore")
    preds = predict(model, X)

    result = model_df.copy()
    result["predicted_order"] = preds
    print(result.columns.tolist())

    print("ทำนายค่า 7 วันข้างหน้าให้แล้ว")

    return result[["product_id","week_start", "week_end", "predict_at", "predicted_order"]].to_dict(orient="records")
