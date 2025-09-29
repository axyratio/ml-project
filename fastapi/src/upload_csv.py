from fastapi import FastAPI, UploadFile, File
import pandas as pd
import mysql.connector
from pydantic import BaseModel

app = FastAPI()

# Database config (ปรับตาม docker-compose.yml ของคุณ)
db_config = {
    "host": "localhost",              # ถ้าอยู่ใน docker network ใช้ service name "db"
    "user": "forecastuser",    # user จาก docker-compose.yml
    "password": "forecastpass",
    "database": "forecastdb"
}



    
@app.post("/upload-csv/")
async def upload_csv(file: UploadFile = File(...)):
    # อ่านไฟล์ CSV เข้าสู่ Pandas DataFrame
    contents = await file.read()
    df = pd.read_csv(pd.io.common.BytesIO(contents))

    # connect DB
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor()

    # สร้างตารางตัวอย่าง (products)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(255),
            price DECIMAL(10,2),
            quantity INT
        )
    """)

    # insert ข้อมูลทีละแถว
    for _, row in df.iterrows():
        cursor.execute(
            "INSERT INTO products (name, price, quantity) VALUES (%s, %s, %s)",
            (row["name"], row["price"], row["quantity"])
        )

    conn.commit()
    cursor.close()
    conn.close()

    return {"message": f"Uploaded {len(df)} rows successfully"}
