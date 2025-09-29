# import os
# import pandas as pd
# from fastapi import FastAPI, Request, UploadFile, File
# from fastapi.responses import HTMLResponse
# from fastapi.templating import Jinja2Templates

# app = FastAPI()

# templates = Jinja2Templates(directory="templates")
# DATA_FILE = "./data/Sales Data Analysis.csv"


# # 1. หน้าเว็บฟอร์มให้อัปโหลดไฟล์ CSV
# @app.get("/", response_class=HTMLResponse)
# async def upload_form(request: Request):
#     return templates.TemplateResponse("upload.html", {"request": request})


# # 2. รับไฟล์ CSV แล้วอัปเดต/รวมกับไฟล์ records.csv
# @app.post("/upload_csv")
# async def upload_csv(request: Request, file: UploadFile = File(...)):
#     # อ่านไฟล์ใหม่
#     df_new = pd.read_csv(file.file)

#     # ถ้ามีไฟล์เก่าอยู่แล้ว โหลดมารวม
#     if os.path.isfile(DATA_FILE):
#         df_old = pd.read_csv(DATA_FILE)
#         df_combined = pd.concat([df_old, df_new], ignore_index=True)
#     else:
#         df_combined = df_new

#     # บันทึกกลับไปที่ records.csv
#     df_combined.to_csv(DATA_FILE, index=False)

#     return templates.TemplateResponse(
#         "success.html",
#         {"request": request, "rows": len(df_new), "total": len(df_combined)}
#     )