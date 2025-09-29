FROM python:3.11-slim
# ทำให้ stdout/err ไม่บัฟเฟอร์ (เห็น log ทันที)
ENV PYTHONUNBUFFERED=1
WORKDIR /app
# ติดตั้ง dependency
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# คัดลอกโค้ดแอป
COPY api.py .
COPY src ./src
COPY data/sales_in_quantity.csv ./data/sales_in_quantity.csv
COPY models ./models

EXPOSE 8001
# รันด้วย uvicorn (bind 0.0.0.0)
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8001"]
