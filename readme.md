<!-- เริ่มมารัน Ngrok -->

<!-- ถ้าแก้ไข image docker compose build -->

<!-- เชื่อม ngrok กับ n8n ใหม่ -->

<!-- เชื่อม network -->


<!-- เทรนโมเดลก่อน -->
docker exec -it forecast-db mysql -u root -p 
<!-- เพื่อเปิด sql on docker -->


docker ps --format "table {{.Names}}\t{{.Networks}}"

docker network connect fastapi_appnet my-n8n



“ในระบบจริง โมดูลนี้จะตั้งเวลาให้ Train อัตโนมัติทุก 7 วันตอนตี 1 ของวันอาทิตย์
แต่ในการสาธิตวันนี้ ผมจะเปลี่ยนค่า Schedule Trigger ให้รันทุก 1 นาที เพื่อให้ทุกคนเห็น workflow ทำงานจริง ๆ
พอถึงเวลา trigger มันจะเรียก API /train หรือ /predict แล้วส่งผลลัพธ์เป็นแจ้งเตือนเข้า LINE ดังที่เห็นบนหน้าจอครับ”