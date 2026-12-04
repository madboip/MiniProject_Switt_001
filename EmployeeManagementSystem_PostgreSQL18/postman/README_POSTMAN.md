# วิธีทดสอบ API ด้วย Postman
1. เปิด Postman แล้วกด Import
2. เลือกไฟล์ `EmployeeManagementSystem.postman_collection.json`
3. เริ่ม Flask API ที่ `http://127.0.0.1:5000`
4. กดส่ง `01 - Health Check` เพื่อตรวจสอบการเชื่อมต่อ
5. กดส่ง `02 - Login` ก่อน ระบบจะเก็บ JWT token ลง collection variable `token` อัตโนมัติ
6. จากนั้นทดสอบรายการ `03` ถึง `09` ได้เลย โดยคำขอจะส่ง Bearer Token ให้อัตโนมัติ

หมายเหตุ: คำขอ Update และ Delete ใน Collection ใช้ employee ID 1 เป็นตัวอย่าง ควรเปลี่ยน ID ให้ตรงกับข้อมูลที่ต้องการทดสอบ
